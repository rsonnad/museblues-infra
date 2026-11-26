#!/usr/bin/env python3
"""Read-only probe: list your Access apps (with policies) and Pages projects.
Mints a short-lived token through your minting connector. Instance values
come from instance.json — see instance.example.json."""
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
BASE="https://api.cloudflare.com/client/v4"; CONN=_cfg("minter_connector","custom.cloudflare"); ACCT=_cfg("cloudflare_account_id")
PERMISSION_GROUPS=["Access: Apps and Policies Read","Pages Read"]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused")
def raw(method,path,body=None,bearer=None,surrogate=False):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(BASE+path,data=data,method=method)
    if data: req.add_header("Content-Type","application/json")
    if bearer: req.add_header("Authorization","Bearer "+bearer)
    elif surrogate: add_surrogate_to_request(req,CONN,allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=90) as r:
            b=r.read().decode("utf-8","replace")
            try: return r.status,json.loads(b)
            except Exception: return r.status,{"raw":b[:800]}
    except urllib.error.HTTPError as e:
        rb=e.read().decode("utf-8","replace")[:2000]
        try: return e.code,json.loads(rb)
        except Exception: return e.code,{"raw":rb}
exp=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
code,p=raw("GET","/user/tokens/permission_groups",surrogate=True)
GIDS=[g["id"] for g in (p.get("result") or []) if g.get("name") in PERMISSION_GROUPS]
code,p=raw("POST","/user/tokens",{"name":"access-probe","expires_on":exp,"policies":[{"effect":"allow","resources":{"com.cloudflare.api.account.*":"*"},"permission_groups":[{"id":g} for g in GIDS]}]},surrogate=True)
nt=p.get("result") or {}
if not nt.get("value"): print(json.dumps({"mint":p},indent=1)); sys.exit(1)
TOKEN=nt["value"]
for i in range(12):
    code,p=raw("GET",f"/accounts/{ACCT}/access/apps?per_page=50",bearer=TOKEN)
    if p.get("success"): break
    time.sleep(15)
out={"apps":[]}
for a in p.get("result") or []:
    out["apps"].append({k:a.get(k) for k in ("id","name","domain","type","session_duration","app_launcher_visible","destinations")})
    code2,p2=raw("GET",f"/accounts/{ACCT}/access/apps/{a['id']}/policies?per_page=50",bearer=TOKEN)
    out["apps"][-1]["policies"]=[{k:pol.get(k) for k in ("id","name","decision","include","precedence")} for pol in (p2.get("result") or [])]
code,p=raw("GET",f"/accounts/{ACCT}/pages/projects?per_page=50",bearer=TOKEN)
out["pages_projects"]=[{k:pr.get(k) for k in ("name","subdomain","domains")} for pr in (p.get("result") or [])]
print(json.dumps(out,indent=1))
