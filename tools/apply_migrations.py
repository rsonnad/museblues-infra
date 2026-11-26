#!/usr/bin/env python3
"""Apply the numbered SQL migrations in ../migrations to a D1 database.

Reads instance.json at the repo root (falls back to instance.example.json;
INSTANCE_* env vars override). Mints a short-lived Cloudflare token through
the owner's token-minter connector, applies each not-yet-applied migration
in filename order, records it in a schema_migrations table inside the
target database, and verifies by listing the tables afterwards.

Which database: by default the items database (instance key
d1_database_id). Pass --config-site to target the config site's database
(instance key config_d1_database_id) — migration 0004 belongs there; the
runner refuses to apply 0004 to an items database or 0001-0003 to the
config database.

Usage: python3 tools/apply_migrations.py [--config-site] [--dry-run]
"""
import json, os, sys, time, urllib.request, urllib.error, datetime, pathlib
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://api.cloudflare.com/client/v4"

def load_instance():
    p = ROOT / "instance.json"
    if not p.exists():
        p = ROOT / "instance.example.json"
    cfg = json.loads(p.read_text())
    for k, env in (("cloudflare_account_id", "INSTANCE_CLOUDFLARE_ACCOUNT_ID"),
                   ("d1_database_id", "INSTANCE_D1_DATABASE_ID"),
                   ("config_d1_database_id", "INSTANCE_CONFIG_D1_DATABASE_ID"),
                   ("minter_connector", "INSTANCE_MINTER_CONNECTOR")):
        if os.environ.get(env):
            cfg[k] = os.environ[env]
    return cfg

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

def raw(method, path, body=None, bearer=None, connector=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
    if bearer:
        req.add_header("Authorization", "Bearer " + bearer)
    else:
        add_surrogate_to_request(req, connector, allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        rb = e.read().decode("utf-8", "replace")[:800]
        try:
            return e.code, json.loads(rb)
        except Exception:
            return e.code, {"raw": rb}

def main():
    config_site = "--config-site" in sys.argv
    dry = "--dry-run" in sys.argv
    cfg = load_instance()
    account = cfg.get("cloudflare_account_id")
    db = cfg.get("config_d1_database_id") if config_site else cfg.get("d1_database_id")
    connector = cfg.get("minter_connector")
    if not account or not db or not connector:
        print("instance values missing (account / database / minter connector)"); return 2
    files = sorted((ROOT / "migrations").glob("*.sql"))
    wanted = [f for f in files if (f.name.startswith("0004") == config_site)]
    if dry:
        print("would apply to", db, ":", [f.name for f in wanted]); return 0
    # Mint a 1-day D1 token through the owner's minter.
    code, p = raw("GET", "/user/tokens/permission_groups", connector=connector)
    gids = list({g["id"] for g in (p.get("result") or []) if g.get("name") in ("D1 Read", "D1 Write")})
    exp = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    code, p = raw("POST", "/user/tokens", {"name": "apply-migrations", "expires_on": exp,
        "policies": [{"effect": "allow", "resources": {"com.cloudflare.api.account.*": "*"},
                      "permission_groups": [{"id": g} for g in gids]}]}, connector=connector)
    nt = p.get("result") or {}
    tid, tok = nt.get("id"), nt.get("value")
    if not tok:
        print("mint failed:", p.get("errors")); return 1
    def q(sql, params=None):
        code, pp = raw("POST", f"/accounts/{account}/d1/database/{db}/query", {"sql": sql, "params": params or []}, bearer=tok)
        return pp
    try:
        for attempt in range(15):
            pp = q("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TEXT)")
            if pp.get("success"):
                break
            time.sleep(6)
        pp = q("SELECT name FROM schema_migrations")
        done = {r["name"] for r in ((pp.get("result") or [{}])[0].get("results") or [])}
        applied = []
        for f in wanted:
            if f.name in done:
                continue
            pp = q(f.read_text())
            if not pp.get("success"):
                print("FAILED", f.name, pp.get("errors")); return 1
            q("INSERT INTO schema_migrations (name, applied_at) VALUES (?, ?)",
              [f.name, datetime.datetime.now(datetime.timezone.utc).isoformat()])
            applied.append(f.name)
        pp = q("SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name")
        tables = [r["name"] for r in ((pp.get("result") or [{}])[0].get("results") or [])]
        print(json.dumps({"database": db, "applied_now": applied, "already_applied": sorted(done), "tables": tables}, indent=1))
        return 0
    finally:
        if tid:
            raw("DELETE", f"/user/tokens/{tid}", connector=connector)

if __name__ == "__main__":
    sys.exit(main())
