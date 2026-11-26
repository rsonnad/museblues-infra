#!/usr/bin/env python3
"""Deploy the public site + the Access-protected intranet for YOUR instance.

Mints a short-lived token through your minting connector, creates the two
Pages projects if needed, ensures the intranet's pages.dev Access app
(owner-only, 2160h sessions), deploys both sites with wrangler, attaches
the custom domains, and ensures the DNS records in your zone. Access apps
are created BEFORE any DNS record for the intranet, so the intranet host
is never public. Token values are never printed.

One hard-won lesson, kept from the original instance: a Cloudflare Access
application for a CUSTOM domain must be created in the account that owns
the domain's zone, or the post-login callback fails (404 after sign-in).
If your zone and your Pages projects live in different accounts, create
the custom-domain Access apps in the zone owner's account (this script
only ensures the pages.dev app, which is account-local and always safe).
The DNS step uses a DNS-scoped token file of your own (dns_token_file in
instance.json) when zone and resources sit in different accounts; in a
single-account setup, point it at any token with DNS Write on the zone.

All instance values come from instance.json — see instance.example.json.
Live example: the original instance of this setup runs at museblues.com."""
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
ACCT=_cfg("cloudflare_account_id"); ZONE=_cfg("zone_id")
DOMAIN=_cfg("domain","yourdomain.com"); INTRANET_HOST=_cfg("intranet_subdomain","in")+"."+DOMAIN
PUB_PROJECT=_cfg("pages_project_public"); INT_PROJECT=_cfg("pages_project_intranet")
OWNER_EMAILS=[e for e in (_cfg("owner_email"), _cfg("agent_sending_email")) if e]
HOME=str(pathlib.Path(__file__).resolve().parent.parent)
# Permission groups are resolved BY NAME at mint time — no id literals.
PERMISSION_GROUPS=_cfg("token_permission_groups",["Pages Read","Pages Write","Access: Apps and Policies Read","Access: Apps and Policies Write","DNS Write","Zone Read"])
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused")
def raw(method,path,body=None,bearer=None,surrogate=False,base=BASE):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(base+path,data=data,method=method)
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
exp=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
code,p=raw("GET","/user/tokens/permission_groups",surrogate=True)
GIDS=[g["id"] for g in (p.get("result") or []) if g.get("name") in PERMISSION_GROUPS]
code,p=raw("POST","/user/tokens",{"name":"site-deploy","expires_on":exp,"policies":[{"effect":"allow","resources":{"com.cloudflare.api.account.*":"*"},"permission_groups":[{"id":g} for g in GIDS]}]},surrogate=True)
nt=p.get("result") or {}; out["mint"]={"success":p.get("success"),"token_id":nt.get("id"),"errors":p.get("errors")}
if not (p.get("success") and nt.get("value")): print(json.dumps(out,indent=1)); sys.exit(1)
TOKEN=nt["value"]
for i in range(16):
    code,p=raw("GET",f"/accounts/{ACCT}/pages/projects/{PUB_PROJECT}",bearer=TOKEN)
    if p.get("success"): out["propagation_polls"]=i+1; break
    time.sleep(15)
else: out["propagation"]="FAILED"; print(json.dumps(out,indent=1)); sys.exit(1)

# 1) Create Pages projects (tolerate already-exists)
projects={}
for name in [PUB_PROJECT, INT_PROJECT]:
    code,p=raw("POST",f"/accounts/{ACCT}/pages/projects",{"name":name,"production_branch":"main"},bearer=TOKEN)
    code2,p2=raw("GET",f"/accounts/{ACCT}/pages/projects/{name}",bearer=TOKEN)
    r=p2.get("result") or {}
    projects[name]={"create_success":p.get("success"),"create_errors":p.get("errors"),"subdomain":r.get("subdomain"),"domains":r.get("domains")}
out["projects"]=projects
pub_sub=projects[PUB_PROJECT]["subdomain"]; int_sub=projects[INT_PROJECT]["subdomain"]
if not pub_sub or not int_sub: print(json.dumps(out,indent=1)); sys.exit(1)

# 2) Access app for the intranet BEFORE deploy/DNS (owner-only, 2160h)
def ensure_access(domain, app_name):
    code,p=raw("GET",f"/accounts/{ACCT}/access/apps?per_page=50",bearer=TOKEN)
    for a in p.get("result") or []:
        if a.get("domain")==domain:
            return {"exists":True,"id":a.get("id"),"name":a.get("name")}
    code,p=raw("POST",f"/accounts/{ACCT}/access/apps",{"name":app_name,"domain":domain,"type":"self_hosted","session_duration":"2160h","app_launcher_visible":True,"destinations":[{"type":"public","uri":domain}]},bearer=TOKEN)
    app=p.get("result") or {}
    res={"created":p.get("success"),"id":app.get("id"),"errors":p.get("errors")}
    if app.get("id"):
        code2,p2=raw("POST",f"/accounts/{ACCT}/access/apps/{app['id']}/policies",{"name":"Owner only","decision":"allow","precedence":1,"include":[{"email":{"email":e}} for e in OWNER_EMAILS]},bearer=TOKEN)
        res["policy"]={"success":p2.get("success"),"id":(p2.get("result") or {}).get("id"),"errors":p2.get("errors")}
    return res
out["access_in_pagesdev"] = ensure_access(int_sub,_cfg("brand_name","Your Brand")+" Intranet (Pages)")
# NOTE: no custom-domain Access app is created here — see the docstring:
# custom-domain apps belong in the zone-owner account.

# 3) Wrangler deploy both sites
env=dict(os.environ); env["CLOUDFLARE_API_TOKEN"]=TOKEN; env["CLOUDFLARE_ACCOUNT_ID"]=ACCT; env["WRANGLER_SEND_METRICS"]="false"
for proj,site in [(PUB_PROJECT,f"{HOME}/site"),(INT_PROJECT,f"{HOME}/intranet")]:
    proc=subprocess.run(["npx","-y","wrangler@4","pages","deploy",site,"--project-name",proj,"--branch","main","--commit-dirty=true"],capture_output=True,text=True,timeout=600,env=env,cwd=f"{HOME}/tools")
    tail=(proc.stdout+"\n"+proc.stderr).replace(TOKEN,"<redacted>")
    out[f"wrangler_{proj}"]={"exit":proc.returncode,"output_tail":tail[-1200:]}
time.sleep(8)
for proj in [PUB_PROJECT, INT_PROJECT]:
    code,p=raw("GET",f"/accounts/{ACCT}/pages/projects/{proj}/deployments?per_page=1",bearer=TOKEN)
    deps=p.get("result") or []
    if deps: out[f"deployment_{proj}"]={"id":deps[0].get("id"),"url":deps[0].get("url"),"stage":(deps[0].get("latest_stage") or {}).get("status")}

# 4) Attach custom domains
def attach(proj,domain):
    code,p=raw("GET",f"/accounts/{ACCT}/pages/projects/{proj}/domains",bearer=TOKEN)
    for d in p.get("result") or []:
        if d.get("name")==domain: return {"exists":True,"id":d.get("id"),"status":d.get("status"),"verification":(d.get("verification_data") or {}).get("status"),"validation":(d.get("validation_data") or {}).get("status")}
    code,p=raw("POST",f"/accounts/{ACCT}/pages/projects/{proj}/domains",{"name":domain},bearer=TOKEN)
    d=p.get("result") or {}
    return {"created":p.get("success"),"id":d.get("id"),"status":d.get("status"),"errors":p.get("errors")}
out[f"attach_{DOMAIN}"]=attach(PUB_PROJECT,DOMAIN)
out[f"attach_{INTRANET_HOST}"]=attach(INT_PROJECT,INTRANET_HOST)

# 5) DNS in your zone via your own DNS token file (value never printed)
dns_token=pathlib.Path(_cfg("dns_token_file","~/.config/cloudflare-dns/token")).expanduser().read_text().strip()
def dns_ensure(name,content):
    code,p=raw("GET",f"/zones/{ZONE}/dns_records?name={name}",bearer=dns_token)
    for r in p.get("result") or []:
        if r.get("type")=="CNAME" and r.get("content")==content: return {"exists":True,"id":r.get("id")}
    code,p=raw("POST",f"/zones/{ZONE}/dns_records",{"type":"CNAME","name":name,"content":content,"proxied":True,"ttl":1},bearer=dns_token)
    r=p.get("result") or {}
    return {"created":p.get("success"),"id":r.get("id"),"errors":p.get("errors")}
out["dns_root"]=dns_ensure(DOMAIN,pub_sub)
out["dns_in"]=dns_ensure(INTRANET_HOST,int_sub)
print(json.dumps(out,indent=1))
