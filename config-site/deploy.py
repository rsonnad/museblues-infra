#!/usr/bin/env python3
"""Deploy the config site (config.<your-domain>) from THIS repo's
config-site/site folder via wrangler, on your own Cloudflare account.
Mints a short-lived token through your minting connector, waits for
propagation, runs the wrangler Pages deploy, then verifies the deployment
and the gated production host. Token values are never printed.
All instance values (account id, project name, connector) come from
instance.json — see instance.example.json at the repo root."""
import json, os, pathlib, subprocess, sys, time, urllib.request, urllib.error, datetime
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
BASE="https://api.cloudflare.com/client/v4"; CONN=_cfg("minter_connector","custom.cloudflare")
ACCT=_cfg("cloudflare_account_id"); PROJECT=_cfg("pages_project_config"); HOST=PROJECT+".pages.dev"
CONFIG_HOST=_cfg("config_subdomain","config")+"."+_cfg("domain","yourdomain.com")
SITE=os.path.join(os.path.dirname(os.path.abspath(__file__)),"site")
# Permission groups are resolved BY NAME at mint time (group ids differ
# in presentation but names are stable), so no id literals live in code.
PERMISSION_GROUPS=_cfg("token_permission_groups",["Pages Read","Pages Write","Access: Apps and Policies Read"])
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
        rb=e.read().decode("utf-8","replace")[:1500]
        try: return e.code,json.loads(rb)
        except Exception: return e.code,{"raw":rb}
out={}
expires=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
code,p=raw("GET","/user/tokens/permission_groups",surrogate=True)
GIDS=[g["id"] for g in (p.get("result") or []) if g.get("name") in PERMISSION_GROUPS]
code,p=raw("POST","/user/tokens",{"name":"config-site-deploy","expires_on":expires,"policies":[{"effect":"allow","resources":{"com.cloudflare.api.account.*":"*"},"permission_groups":[{"id":g} for g in GIDS]}]},surrogate=True)
nt=p.get("result") or {}; out["mint"]={"success":p.get("success"),"token_id":nt.get("id"),"errors":p.get("errors")}
if not (p.get("success") and nt.get("value")): print(json.dumps(out,indent=1)); sys.exit(1)
TOKEN=nt["value"]
for i in range(12):
    code,p=raw("GET",f"/accounts/{ACCT}/pages/projects/{PROJECT}",bearer=TOKEN)
    if p.get("success"): out["propagation_polls"]=i+1; out["project"]={"name":(p.get("result") or {}).get("name"),"subdomain":(p.get("result") or {}).get("subdomain")}; break
    time.sleep(15)
else: out["propagation"]="FAILED"; print(json.dumps(out,indent=1)); sys.exit(1)
env=dict(os.environ); env["CLOUDFLARE_API_TOKEN"]=TOKEN; env["CLOUDFLARE_ACCOUNT_ID"]=ACCT; env["WRANGLER_SEND_METRICS"]="false"
proc=subprocess.run(["npx","-y","wrangler@4","pages","deploy",".","--project-name",PROJECT,"--branch","main","--commit-dirty=true"],capture_output=True,text=True,timeout=600,env=env,cwd=SITE)  # cwd MUST be SITE: wrangler finds functions/ relative to the working directory, not the assets argument — running from elsewhere silently deploys WITHOUT the middleware
tail=(proc.stdout+"\n"+proc.stderr).replace(TOKEN,"<redacted>")
out["wrangler"]={"exit":proc.returncode,"output_tail":tail[-2000:]}
time.sleep(10)
code,p=raw("GET",f"/accounts/{ACCT}/pages/projects/{PROJECT}/deployments?per_page=1",bearer=TOKEN)
deps=p.get("result") or []
if deps: out["deployment"]={"id":deps[0].get("id"),"url":deps[0].get("url"),"stage":(deps[0].get("latest_stage") or {}).get("status"),"created_on":deps[0].get("created_on")}
# verify Access apps covering this host
code,p=raw("GET",f"/accounts/{ACCT}/access/apps?per_page=50",bearer=TOKEN)
apps=p.get("result") or []
out["access_apps_for_host"]=[{"name":a.get("name"),"domain":a.get("domain"),"session_duration":a.get("session_duration"),"type":a.get("type")} for a in apps if HOST in (a.get("domain") or "")]
def fetch(url):
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
        opener=urllib.request.build_opener(NoRedirect())
        with opener.open(req,timeout=40) as r:
            b=r.read().decode("utf-8","replace"); return {"http":r.status,"bytes":len(b),"location":None,"snippet":b[:120]}
    except urllib.error.HTTPError as e:
        return {"http":e.code,"location":e.headers.get("Location"),"www_authenticate":e.headers.get("Www-Authenticate")}
    except RuntimeError:
        return {"http":"redirect-refused"}
    except Exception as e: return {"error":repr(e)[:200]}
if deps and deps[0].get("url"):
    for path in ["/","/SKILL.md","/muse-config.txt","/agent.md"]:
        out[f"verify_deployment{path}"]=fetch(deps[0]["url"].rstrip("/")+path)
for path in ["/","/SKILL.md","/muse-config.txt","/agent.md"]:
    out[f"verify_prod{path}"]=fetch(f"https://{HOST}{path}")
# The custom config host is Access-gated: an unauthenticated fetch must
# bounce to the login (302), and the agent path must NOT serve content
# without the token (the middleware answers 404).
out["verify_config_host_root"]=fetch(f"https://{CONFIG_HOST}/")
out["verify_config_host_agent_no_token"]=fetch(f"https://{CONFIG_HOST}/a/not-the-token/agent.md")
print(json.dumps(out,indent=1))
