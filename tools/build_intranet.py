#!/usr/bin/env python3
"""Build your intranet (in.<your-domain>) static site.

The intranet's structure: sections Content / Work / Technology / Design,
Content pages Docs / Imagery / Prompts / Knowledge / API / Webpages, API
sub-tabs Content / Feedback / Brain / Ops / Relay / Intranet / External,
Webpages sub-tabs Portals / Samples / Pages, a Logs tab under Content
holding the agent performance log, a Technology -> Config page generated
from your private config file, and a standalone System page whose body
lives in tools/system_body.html.

This generator builds STRUCTURE: every tab stands with a plain note until
your instance has real content for it. Brand, domain and hosts come from
instance.json at the repo root (see instance.example.json); the strings
__BRAND__, __DOMAIN__, __INTRANET_HOST__ and __CONFIG_HOST__ in the page
templates below are substituted from it at build time.

Re-runnable: regenerates every page and per-page OG image under the
repo's intranet/ folder. Deploy with tools/deploy.py afterwards. Your
instance needs one artwork image for the OG cards and hero (art_file in
instance.json) dropped into intranet/ before the first build."""
import os, pathlib
from PIL import Image, ImageDraw, ImageFont

import json as _json
REPO = pathlib.Path(__file__).resolve().parent.parent
try:
    INSTANCE = _json.loads((REPO / "instance.json").read_text())
except Exception:
    INSTANCE = _json.loads((REPO / "instance.example.json").read_text())
BRAND = INSTANCE.get("brand_name", "Your Brand")
DOMAIN = INSTANCE.get("domain", "yourdomain.com")
INTRANET_HOST = INSTANCE.get("intranet_subdomain", "in") + "." + DOMAIN
CONFIG_HOST = INSTANCE.get("config_subdomain", "config") + "." + DOMAIN
QUEUE_URL = INSTANCE.get("items_queue_url", "https://yourdomain.com/items/")
HOME = REPO
SITE = HOME / "intranet"
ART = SITE / INSTANCE.get("art_file", "art.jpg")
BASE = "https://" + INTRANET_HOST

SECTIONS = [
    ("Content", "content", [
        ("Docs", "content/docs"), ("Imagery", "content/imagery"),
        ("Prompts", "content/prompts"), ("Knowledge", "content/knowledge"),
        ("API", "content/api"), ("Webpages", "content/webpages"),
        ("Logs", "content/logs"),
    ]),
    ("Work", "work", [
        ("Triage", "work/triage"), ("Verification", "work/verification"),
        ("DevOps Steward", "work/steward"), ("Items Monitoring", "work/monitoring"),
        ("Items Tracking", "work/issues"), ("Agent", "work/agent"),
    ]),
    ("Technology", "technology", [
        ("Models", "technology/models"), ("Model tasks", "technology/tasks"),
        ("Budgets", "technology/budgets"), ("Throughput", "technology/throughput"),
        ("Propagation", "technology/propagation"), ("Automation", "technology/automation"),
        ("Backups", "technology/backups"), ("Config", "technology/config"),
        ("Limits", "technology/limits"),
    ]),
    ("Design", "design", [("Guide", "design/guide")]),
]
# Top-nav entries with no sub-navigation, rendered after the sections.
STANDALONE_NAV = [("System", "system")]
API_TABS = [("Content", "content/api"), ("Feedback", "content/api/feedback"),
            ("Brain", "content/api/brain"), ("Ops", "content/api/ops"),
            ("Relay", "content/api/relay"), ("Intranet", "content/api/intranet"),
            ("External", "content/api/external")]
WEB_TABS = [("Portals", "content/webpages/portals"), ("Samples", "content/webpages/samples"),
            ("Pages", "content/webpages")]

CSS = """
:root{--ink:#10131a;--mute:#5b6472;--line:#d8dde6;--hdr:#0b1226;--hdrink:#eef1f8;
--good:#178a4c;--warn:#b8860b;--bad:#c23325;--card:#fff;--bg:#f4f6fa}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--hdr);color:var(--hdrink)}header .wrap{max-width:1180px;margin:0 auto;padding:0 16px}
.brand{display:flex;align-items:center;gap:10px;padding:12px 0 4px}.brand img{width:30px;height:30px;border-radius:50%}
.brand b{font-size:16px;letter-spacing:.2px}.brand span{color:#9fb0d0;font-size:13px}
nav.domains{display:flex;gap:4px;flex-wrap:wrap}nav.domains a{color:var(--hdrink);text-decoration:none;padding:8px 12px;border-radius:8px 8px 0 0;font-weight:600}
nav.domains a.on{background:var(--bg);color:var(--ink)}
nav.sub{background:#fff;border-bottom:1px solid var(--line)}nav.sub .wrap{max-width:1180px;margin:0 auto;padding:0 16px;display:flex;gap:2px;flex-wrap:wrap}
nav.sub a{color:var(--ink);text-decoration:none;padding:9px 11px;font-weight:500;border-bottom:2px solid transparent}
nav.sub a.on{border-bottom-color:var(--ink);font-weight:700}
nav.sub.deep{background:#eceff5}
main{max-width:1180px;margin:0 auto;padding:22px 16px 60px}
h1{font-size:26px;margin:4px 0 6px}h2{font-size:19px;margin:26px 0 8px}h3{font-size:16px;margin:18px 0 6px}
.sub{color:var(--mute)}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.grid a.card{text-decoration:none;color:var(--ink)}.grid a.card:hover{border-color:#9aa7bd}
.grid .t{font-weight:700;font-size:16px}.grid .d{color:var(--mute);font-size:13.5px;margin-top:3px}
.pill{display:inline-block;padding:1px 9px;border-radius:999px;font-size:12.5px;font-weight:700;border:1px solid var(--line)}
.pill.good{color:var(--good);border-color:var(--good)}.pill.warn{color:var(--warn);border-color:var(--warn)}.pill.bad{color:var(--bad);border-color:var(--bad)}
blockquote{margin:8px 0;padding:8px 14px;border-left:3px solid var(--line);background:#fafbfc;color:#232a38}
ul{margin:6px 0 6px 18px;padding:0}li{margin:3px 0}code{background:#eceff5;padding:0 5px;border-radius:5px;font-size:13px}
img.hero{width:100%;border-radius:12px;border:1px solid var(--line)}
.meta{color:var(--mute);font-size:13px}table{border-collapse:collapse}td,th{padding:4px 10px 4px 0;text-align:left;vertical-align:top}
"""

def og_image(slug, title):
    out = SITE / "og" / f"{slug}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(ART).convert("RGB")
    w, h = im.size
    target = 1200 / 630
    if w / h > target:
        nw = int(h * target); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
    else:
        nh = int(w / target); y = (h - nh) // 2; im = im.crop((0, y, w, y + nh))
    im = im.resize((1200, 630))
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, 470, 1200, 630], fill=(4, 11, 36, 190))
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
        fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    except Exception:
        f = ImageFont.load_default(); fs = f
    d.text((48, 498), title, font=f, fill=(255, 255, 255))
    d.text((48, 562), f"{INTRANET_HOST} — {BRAND} intranet", font=fs, fill=(190, 202, 228))
    im.save(out, optimize=True)
    return f"/og/{slug}.png"

def page(path, title, desc, section_label, active_path, body, extra_nav="", extra_css=""):
    slug = path.strip("/").replace("/", "-") or "home"
    og = og_image(slug, title)
    sec_nav = "".join(
        f'<a href="/{s[1]}/"{" class=on" if s[0] == section_label else ""}>{s[0]}</a>' for s in SECTIONS)
    sec_nav += "".join(
        f'<a href="/{p}/"{" class=on" if label == section_label else ""}>{label}</a>' for label, p in STANDALONE_NAV)
    sub = ""
    for s in SECTIONS:
        if s[0] == section_label:
            links = "".join(
                f'<a href="/{p[1]}/"{" class=on" if p[1] == active_path else ""}>{p[0]}</a>' for p in s[2])
            sub = f'<nav class="sub" aria-label="{s[0]}"><div class="wrap">{links}</div></nav>'
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — __INTRANET_HOST__</title>
<meta name="robots" content="noindex, nofollow">
<meta name="description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title} — __BRAND__ intranet">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{BASE}/{path.strip('/') + '/' if path.strip('/') else ''}">
<meta property="og:image" content="{BASE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<link rel="icon" href="https://__DOMAIN__/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="https://__DOMAIN__/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="https://__DOMAIN__/favicon-16.png">
<link rel="apple-touch-icon" sizes="180x180" href="https://__DOMAIN__/apple-touch-icon.png">
<style>{CSS}{extra_css}</style>
</head>
<body>
<header><div class="wrap">
<div class="brand"><img src="https://__DOMAIN__/avatar.jpg" alt=""><b>__BRAND__</b><span>__INTRANET_HOST__</span></div>
<nav class="domains" aria-label="Sections">{sec_nav}</nav>
</div></header>
{sub}{extra_nav}
<main>{body}</main>
</body>
</html>"""
    html = (html.replace("__BRAND__", BRAND).replace("__INTRANET_HOST__", INTRANET_HOST)
            .replace("__CONFIG_HOST__", CONFIG_HOST).replace("__DOMAIN__", DOMAIN))
    dest = SITE / path.strip("/") / "index.html" if path.strip("/") else SITE / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html)
    return dest

def tabs_nav(tabs, active, label):
    links = "".join(f'<a href="/{t[1]}/"{" class=on" if t[1] == active else ""}>{t[0]}</a>' for t in tabs)
    return f'<nav class="sub deep" aria-label="{label}"><div class="wrap">{links}</div></nav>'

TEMPLATE = '<p class="sub">Structure template — no instance content here yet.</p>'
TEMPLATE_EMPTY = ('<p class="sub">Structure template — this tab stands empty '
                  'rather than filled with invented content, until your instance has a real page for it.</p>')

written = []

# ---------- Home (hero artwork kept; section nav added so the areas are reachable) ----------
home_body = """
<img class="hero" src="/art.jpg" alt="">
<div class="grid" style="margin-top:14px">
<a class="card" href="/content/"><div class="t">Content</div><div class="d">Docs, Imagery, Prompts, Knowledge, API, Webpages, Logs</div></a>
<a class="card" href="/work/"><div class="t">Work</div><div class="d">Triage, Verification, DevOps Steward, Items Monitoring, Items Tracking, Agent</div></a>
<a class="card" href="/technology/"><div class="t">Technology</div><div class="d">Models, Model tasks, Budgets, Throughput, Propagation, Automation, Backups, Config, Limits</div></a>
<a class="card" href="/design/"><div class="t">Design</div><div class="d">Guide</div></a>
</div>"""
written.append(page("", "__INTRANET_HOST__", "The __BRAND__ intranet — Content, Work, Technology and Design areas.", "Content", "", home_body))

# ---------- Section landings ----------
for label, base, pages in SECTIONS:
    cards = "".join(f'<a class="card" href="/{p[1]}/"><div class="t">{p[0]}</div></a>' for p in pages)
    body = f"<h1>{label}</h1>{TEMPLATE}<div class=\"grid\">{cards}</div>"
    written.append(page(base, label, f"{label} section of the __BRAND__ intranet.", label, "", body))

# ---------- Content pages ----------
written.append(page("content/docs", "Docs", "Documents area of the __BRAND__ intranet Content section.", "Content", "content/docs",
    f"<h1>Docs</h1>{TEMPLATE}<p>Your content documents list here, served from your content service, as they are created.</p>"))
written.append(page("content/imagery", "Imagery", "Imagery area of the __BRAND__ intranet Content section.", "Content", "content/imagery",
    """<h1>Imagery</h1><p class="sub">Your intranet artwork — the same image as the intranet home page.</p>
<img class="hero" src="/art.jpg" alt="Your intranet artwork">
<p class="meta">art.jpg — your instance artwork. Every image your setup uses is catalogued here as it is created.</p>"""))
written.append(page("content/prompts", "Prompts", "Prompts area of the __BRAND__ intranet Content section.", "Content", "content/prompts",
    f"<h1>Prompts</h1>{TEMPLATE}<p>The prompt database lives here — the versioned library of every reusable prompt your agent works from. No prompts are published here yet.</p>"))
written.append(page("content/knowledge", "Knowledge", "Knowledge area of the __BRAND__ intranet Content section.", "Content", "content/knowledge",
    f"<h1>Knowledge</h1>{TEMPLATE}<p>Search over your knowledge base lives here. No knowledge base is connected here yet.</p>"))

# API page + sub-tabs
api_notes = {
    "content/api": "The Content API: the service behind Docs, Imagery and Webpages (documents, imagery, webpages).",
    "content/api/feedback": "The Feedback API: the feedback/report backend API.",
    "content/api/brain": "The Brain API: knowledge-base search and storage.",
    "content/api/ops": "The Ops API: models and model tasks, triage gates, worker queues, the deploy ledger, propagation, intranet keys and backups.",
    "content/api/relay": "The Relay API: the device relay service API.",
    "content/api/intranet": "The Intranet API: every intranet page's data as JSON, for agents, with scoped keys.",
    "content/api/external": "External APIs: the third-party APIs your setup calls, catalogued in the same shape.",
}
for label, path in API_TABS:
    body = f"<h1>API — {label}</h1>{TEMPLATE_EMPTY}<p>{api_notes[path]}</p>"
    written.append(page(path, f"API — {label}", f"{label} API sub-tab in the __BRAND__ intranet Content section.", "Content", "content/api", body, tabs_nav(API_TABS, path, "API views")))

# Webpages + sub-tabs
web_notes = {
    "content/webpages/portals": ("Portals", "This tab lists all the portals. Your instance has no portals yet."),
    "content/webpages/samples": ("Samples", "This tab holds the review samples and the pitch samples. Your instance has no samples yet."),
    "content/webpages": ("Pages", "This list holds only pages that are neither samples nor portals. Your performance record lives under Content -> Logs -> Agent Performance Log."),
}
for path in ["content/webpages/portals", "content/webpages/samples", "content/webpages"]:
    label, note = web_notes[path]
    body = f"<h1>Webpages — {label}</h1>{TEMPLATE}<p>{note}</p>"
    written.append(page(path, f"Webpages — {label}", f"{label} sub-tab of Webpages in the __BRAND__ intranet Content section.", "Content", "content/webpages", body, tabs_nav(WEB_TABS, path, "Webpages views")))

# ---------- Work / Technology / Design pages (structure port) ----------
for label, base, pages in SECTIONS:
    if label == "Content":
        continue
    for plabel, ppath in pages:
        if ppath == "work/issues":
            body = f"""<h1>Items Tracking — Items Queue</h1>
<p class="sub">Your items queue: every piece of work is an item in exactly one queue.</p>
<div class="card">
<p><b>Live queue:</b> <a href="{QUEUE_URL}">Your items queue</a></p>
<p>Work items live in your items store (a D1 database on your own account) —
kinds bug / feature / applet / project / process / request, with the full item log.
That page is the queue's one home; this tab is its entry point from the intranet,
so the two never drift apart. Set its address as items_queue_url in instance.json.</p>
<p class="meta">Sign-in there is owner-only, behind the same Access gate as this intranet.</p>
</div>"""
            written.append(page(ppath, plabel, "Items Tracking / items queue page of the __BRAND__ intranet: entry point to your items queue.", label, ppath, body))
            continue
        body = f"<h1>{plabel}</h1>{TEMPLATE_EMPTY}"
        written.append(page(ppath, plabel, f"{plabel} page in the {label} section of the __BRAND__ intranet.", label, ppath, body))

# ---------- Logs (tab under Content: the agent performance log) ----------
written.append(page("content/logs", "Logs", "Logs area of the __BRAND__ intranet Content section: the Agent Performance Log.", "Content", "content/logs",
    """<h1>Logs</h1>
<p class="sub">Logs kept for your setup live here.</p>
<div class="grid">
<a class="card" href="/content/logs/performance/"><div class="t">Agent Performance Log</div><div class="d">Incidents, reviews of those incidents, and every health-check and benchmark run, logged as they happen.</div></a>
</div>"""))

PERF_LOG = """
<h1>Agent Performance Log</h1>
<p class="sub">This log records, in order: performance incidents (what the agent said and did,
and what a reviewing coding session said about it), and the results of every health-check run
and every agent benchmark run, appended as they happen. It starts empty — the first entry is
your first run.</p>
<p>Status colours: <span class="pill good">good</span> <span class="pill warn">moderate / pending</span> <span class="pill bad">bad</span></p>
<div class="card">
<p><span class="pill warn">No runs yet</span></p>
<p>No health-check or benchmark run has been recorded here yet.</p>
</div>
"""
written.append(page("content/logs/performance", "Agent Performance Log", "Performance log for your agent: incidents, reviews, health-check and benchmark results — __BRAND__ intranet, Content -> Logs.", "Content", "content/logs", PERF_LOG))

print(f"built {len(written)} pages")
for w in written:
    print(" ", w.relative_to(SITE))

# ---------- Muse Config page (Technology -> Config) — appended builder ----------
# The Muse config lives on the intranet in an appropriate tab,
# human-readable AND agent-readable. Two tiers: the PRIVATE config
# (internal; its one home is your agent's operating file — this page is a
# generated VIEW of that file, rebuilt on every build, never a hand-kept
# copy) and the PUBLIC config (the subset published on your config site).
import html as _html, json as _json, re as _re, datetime as _dt

def _md_inline(t):
    t = _html.escape(t)
    t = _re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = _re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = _re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)
    return t

def _md_to_html(md):
    out, in_list = [], False
    for raw in md.splitlines():
        line = raw.rstrip()
        m = _re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            if in_list: out.append("</ul>"); in_list = False
            lvl = min(len(m.group(1)) + 1, 4)
            out.append(f"<h{lvl}>{_md_inline(m.group(2))}</h{lvl}>")
        elif _re.match(r"^\s*[-*]\s+", line):
            if not in_list: out.append("<ul>"); in_list = True
            out.append(f"<li>{_md_inline(_re.sub(r'^\s*[-*]\s+', '', line))}</li>")
        elif line.strip() == "":
            if in_list: out.append("</ul>"); in_list = False
        else:
            if in_list: out.append("</ul>"); in_list = False
            out.append(f"<p>{_md_inline(line)}</p>")
    if in_list: out.append("</ul>")
    return "\n".join(out)

def _md_sections(md):
    secs, cur = [], {"heading": "(preamble)", "level": 0, "text": ""}
    for line in md.splitlines():
        m = _re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            secs.append(cur)
            cur = {"heading": m.group(2).strip(), "level": len(m.group(1)), "text": ""}
        else:
            cur["text"] += line + "\n"
    secs.append(cur)
    return secs

_agents_md = pathlib.Path(INSTANCE.get("private_config_file", "~/AGENTS.md")).expanduser().read_text()
_today = _dt.date.today().isoformat()
_cfg_dir = SITE / "technology" / "config"
_cfg_dir.mkdir(parents=True, exist_ok=True)
(_cfg_dir / "config.md").write_text(_agents_md)
(_cfg_dir / "config.json").write_text(_json.dumps({
    "name": "Muse private config",
    "tier": "private",
    "public_subset": "https://" + CONFIG_HOST + "/",
    "source": "the private config file (its one home; this JSON is a generated view)",
    "generated": _today,
    "sections": _md_sections(_agents_md),
}, indent=1))
_cfg_body = f"""<h1>Config — Muse private config</h1>
<p class="sub">v1.0 · {_today} · Technology → Config</p>
<div class="card">
<p><b>Muse private config</b> — the internal configuration. Its one home is the agent's
operating file (AGENTS.md); this page is a generated view of that file, rebuilt whenever the
intranet is rebuilt, so it cannot drift from the source.</p>
<p><b>Muse public config</b> — the subset published openly on
<a href="https://__CONFIG_HOST__/">your config site</a>. Everything in the public
config is also in this private config; the private config holds more.</p>
<p><b>Agent-readable:</b> <a href="/technology/config/config.md">config.md</a> (raw markdown) ·
<a href="/technology/config/config.json">config.json</a> (structured sections).</p>
</div>
{_md_to_html(_agents_md)}"""
written.append(page("technology/config", "Config",
    "Muse private config on the __BRAND__ intranet: the internal configuration, human- and agent-readable; the public subset lives on your config site.",
    "Technology", "technology/config", _cfg_body))
print("config page written: technology/config (+ config.md, config.json)")

# ---------- System (standalone top-nav page; body in tools/system_body.html) ----------
SYSTEM_CSS = """
h2{font-size:19px;margin:0 0 10px}
.cat{border-radius:14px;padding:16px 18px 8px;margin:22px 0}
.cat.found{background:#eef3ff}.cat.sites{background:#eefaf1}.cat.data{background:#fdf6e8}
.cat.mach{background:#f7eefc}.cat.tools{background:#eaf7f7}.cat.gaps{background:#fdeeee}
.cat h2{display:flex;align-items:center;gap:10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:13px 15px}
.card .t{font-weight:700;font-size:15.5px}
.card .d{color:var(--mute);font-size:13.5px;margin-top:3px}
.pill{display:inline-block;padding:0 8px;border-radius:999px;font-size:12px;font-weight:700;border:1px solid var(--line);vertical-align:2px;margin-left:6px}
.flow{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px;margin:14px 0 4px}
.frow{display:flex;align-items:stretch;gap:6px;flex-wrap:wrap}
.fbox{flex:1 1 120px;border:1px solid #cfd8ea;border-radius:10px;padding:8px 10px;text-align:center;background:#fff}
.fbox b{display:block;font-size:14.5px}
.fbox span{font-size:12px;color:var(--mute)}
.f-owner{border-color:var(--warn);background:#fdf6e8}
.f-agent{border-color:#2b4acb;background:#eef3ff}
.f-done{border-color:var(--good);background:#eefaf1}
.farr{align-self:center;color:var(--mute);font-weight:700}
.ffeed{margin-top:12px;font-size:13px;color:#445;text-align:center}
"""
_system_body = (pathlib.Path(__file__).parent / "system_body.html").read_text()
written.append(page("system", "System",
    "The map of your Muse system: every component, how it is used, and what is not yet in place.",
    "System", "system", _system_body, extra_css=SYSTEM_CSS))
print("system page written: system/")
