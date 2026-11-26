#!/usr/bin/env python3
"""Sync your config site's sign-ins into your D1 database.
Source: the Cloudflare Access audit log of the account that owns your
zone (custom-domain Access apps live there) — rows for your config host,
allowed=true, with a real email.
Sink: your D1 database — events land in config_user_events (INSERT OR
IGNORE on (email, seen_at), so re-runs never double-count), then
config_users is rebuilt from the events (email, first_seen, last_seen,
sign_in_count). Create those two tables in your database first; their
columns are the ones named in the queries below.
Prints one JSON line: {"new_users": [...], "total_users": N, "new_events": N}.
Mints short-lived tokens via the minter connectors and deletes them
after. Never prints tokens. Instance values come from instance.json."""
import json, pathlib, sys, time, urllib.request, urllib.error, datetime
# --- Instance parameters -------------------------------------------------
# Every instance-specific value (brand, domain, Cloudflare ids, emails,
# connector names) comes from instance.json at the repo root — copy
# instance.example.json to instance.json and fill in your own values.
# INSTANCE_CONFIG env var may point at a different file. No real value is
# ever committed: instance.json is gitignored.
import os as _os
def _load_instance():
    here = pathlib.Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        for name in ("instance.json", "instance.example.json"):
            cand = parent / name
            if cand.exists():
                return json.loads(cand.read_text())
    return {}
INSTANCE = _load_instance()
def _cfg(key, default=""):
    return _os.environ.get("INSTANCE_" + key.upper(), INSTANCE.get(key, default))

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request
BASE="https://api.cloudflare.com/client/v4"
ZONE_ACCT=_cfg("zone_owner_account_id"); MAIN_ACCT=_cfg("cloudflare_account_id"); DB=_cfg("d1_database_id")
CONFIG_HOST=_cfg("config_subdomain","config")+"."+_cfg("domain","yourdomain.com")
ZONE_CONN=_cfg("minter_connector_zone", _cfg("minter_connector","custom.cloudflare"))
MAIN_CONN=_cfg("minter_connector", "custom.cloudflare")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused")
def raw(conn,method,path,body=None,bearer=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(BASE+path,data=data,method=method)
    if data: req.add_header("Content-Type","application/json")
    if bearer: req.add_header("Authorization","Bearer "+bearer)
    else: add_surrogate_to_request(req,conn,allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=90) as r:
            b=r.read().decode("utf-8","replace")
            try: return r.status,json.loads(b)
            except Exception: return r.status,{"raw":b[:300]}
    except urllib.error.HTTPError as e:
        rb=e.read().decode("utf-8","replace")[:600]
        try: return e.code,json.loads(rb)
        except Exception: return e.code,{"raw":rb}
def mint(conn, group_names):
    code,p=raw(conn,"GET","/user/tokens/permission_groups")
    groups=p.get("result") or []
    gids=list({g["id"] for g in groups if g.get("name") in group_names and "com.cloudflare.api.account" in (g.get("scopes") or [])})
    exp=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    code,p=raw(conn,"POST","/user/tokens",{"name":"config-users-sync","expires_on":exp,"policies":[{"effect":"allow","resources":{"com.cloudflare.api.account.*":"*"},"permission_groups":[{"id":g} for g in gids]}]})
    nt=p.get("result") or {}
    return nt.get("id"), nt.get("value")
def wait_ok(conn,fn):
    for i in range(15):
        ok,val=fn()
        if ok: return val
        time.sleep(6)
    return None
wtid=htid=None
try:
    wtid,wtok=mint(ZONE_CONN,["Access: Audit Logs Read"])
    if not wtok: print(json.dumps({"error":"zone-account mint failed"})); sys.exit(1)
    rows=wait_ok(ZONE_CONN,lambda: (lambda c,p:(p.get("success"),p.get("result")))(*raw(ZONE_CONN,"GET",f"/accounts/{ZONE_ACCT}/access/logs/access_requests?limit=500&direction=desc",bearer=wtok)))
    rows=rows or []
    events={}
    for r in rows:
        if r.get("app_domain") != CONFIG_HOST or r.get("allowed") is not True: continue
        em=(r.get("user_email") or "").strip().lower()
        if "@" not in em or em.endswith(".access"): continue
        events[(em,r.get("created_at"))]=(r.get("ip_address"), r.get("app_domain"))
    htid,htok=mint(MAIN_CONN,["D1 Read","D1 Write"])
    if not htok: print(json.dumps({"error":"main-account mint failed"})); sys.exit(1)
    def q(sql,params=None):
        code,p=raw(MAIN_CONN,"POST",f"/accounts/{MAIN_ACCT}/d1/database/{DB}/query",{"sql":sql,"params":params or []},bearer=htok)
        return p
    before=wait_ok(MAIN_CONN,lambda: (lambda p:(p.get("success"),[x["email"] for x in ((p.get("result") or [{}])[0].get("results") or [])]))(q("SELECT email FROM config_users")))
    before=set(before or [])
    q("ALTER TABLE config_user_events ADD COLUMN host TEXT")
    new_events=0
    for (em,ts),(ip,host) in sorted(events.items()):
        if not ts: continue
        p=q("INSERT OR IGNORE INTO config_user_events (email, seen_at, ip, host) VALUES (?,?,?,?)",[em,ts,ip,host])
        ch=(((p.get("result") or [{}])[0].get("meta") or {}).get("changes") or 0)
        new_events+=ch
    q("DELETE FROM config_users")
    q("INSERT INTO config_users (email, first_seen, last_seen, sign_in_count, source) SELECT e.email, MIN(e.seen_at), MAX(e.seen_at), COUNT(*), COALESCE((SELECT e2.host FROM config_user_events e2 WHERE e2.email=e.email AND e2.host IS NOT NULL ORDER BY e2.seen_at DESC LIMIT 1), '" + CONFIG_HOST + "') FROM config_user_events e GROUP BY e.email")
    p=q("SELECT email FROM config_users ORDER BY email")
    after=[x["email"] for x in ((p.get("result") or [{}])[0].get("results") or [])]
    print(json.dumps({"new_users":sorted(set(after)-before),"total_users":len(after),"new_events":new_events,"users":after}))
finally:
    if wtid: raw(ZONE_CONN,"DELETE",f"/user/tokens/{wtid}")
    if htid: raw(MAIN_CONN,"DELETE",f"/user/tokens/{htid}")
