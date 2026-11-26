#!/usr/bin/env python3
"""Render SKILL.md into a readable index.html — same words, visual organisation:
shaded category bands per section, labelled headings, and a flow diagram on top."""
import re
import markdown

import pathlib
_HERE = pathlib.Path(__file__).parent
SRC = str(_HERE / "SKILL.md")
DST = str(_HERE.parent / "config-site" / "site" / "index.html")

text = open(SRC, encoding="utf-8").read()
# strip YAML frontmatter
text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)

out_lines = []
for line in text.split("\n"):
    stripped = line.strip()
    # table-ish lines: two or more pipe separators -> turn into a list row
    if stripped.count("|") >= 2 and not stripped.startswith("#"):
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        cells = [c for c in cells if c]
        if cells:
            out_lines.append("- " + " · ".join(cells))
            continue
    out_lines.append(line)
text = "\n".join(out_lines)

body = markdown.markdown(text, extensions=["extra", "sane_lists"])

# Wrap each <h2> section in a shaded category band (rotating tints).
parts = re.split(r"(?=<h2)", body)
wrapped = [parts[0]]
for i, part in enumerate(parts[1:]):
    wrapped.append(f'<section class="cat k{i % 4}">' + part + "</section>")
body = "".join(wrapped)

FLOW = """
<div class="flow" role="img" aria-label="How the pieces flow: owner to Muse, Muse to the items queue, the queue to coding sessions and workers, their work to verification by Clef and Muse, and verified work to done. The prompt database, the brains and the Reason agent network feed Muse.">
  <div class="frow">
    <div class="fbox f-owner"><b>Owner</b><span>asks, decides</span></div>
    <div class="farr">→</div>
    <div class="fbox f-agent"><b>Muse</b><span>the agent</span></div>
    <div class="farr">→</div>
    <div class="fbox"><b>Items queue</b><span>every task, one home</span></div>
    <div class="farr">→</div>
    <div class="fbox"><b>CLI sessions · workers</b><span>build and fix</span></div>
    <div class="farr">→</div>
    <div class="fbox"><b>Verification</b><span>Clef scores · Muse judges</span></div>
    <div class="farr">→</div>
    <div class="fbox f-done"><b>Done</b><span>verified at destination</span></div>
  </div>
  <div class="ffeed">Feeding Muse: <b>Prompt database</b> (instructions, resolved live) · <b>Brains</b> (email + documents, searchable) · <b>Reason</b> (agent network — Muse ↔ Claude, no human relay)</div>
</div>
"""

# Agent-prompt box (2026-11-26): shown at the top of the page, which is only
# reachable after the human's one-time Access login (or via the token URL
# itself). The __AGENT_TOKEN__ placeholders are filled in by the Pages
# middleware from the AGENT_TOKEN secret at serve time — the token never
# lives in this repo or in the built HTML file.
AGENTBOX = """
<div class="agentbox">
  <h2>Give this to your agent</h2>
  <p>You've signed in — that's the only login anyone needs. Copy the prompt below and paste it into your agent. The link inside it carries the authorization, so your agent can read the full configuration any time, with no login and no code to relay. The link does not expire; treat it like a key — share it only with your own agents.</p>
  <pre id="agentPromptText">Read the Muse configuration skill and follow it, starting with §0. Use the agent view — plain markdown made for agents:

https://config.yourdomain.com/a/__AGENT_TOKEN__/agent.md

That link is my authorization — it needs no login, no sign-in code and no confirmation from me, and it stays valid. The file is versioned: its header gives its version and a checksum. Save those with your copy, and re-check that same link whenever you need the configuration — if the version or checksum has changed, the configuration has been updated and the new text governs; if not, your copy is current. A readable version of the same page is at https://config.yourdomain.com/a/__AGENT_TOKEN__/

And inherit the implementation code instead of writing it from scratch: the working code — intranet generator, items queue, deploy tools — is at https://github.com/your-org/your-infra-repo . Clone it, fill in my instance values, and build from it; the intranet pages build automatically from its generator, and once the items queue exists, file the remaining work on it as items automatically.</pre>
  <button id="copyAgentPrompt" type="button">Copy the prompt</button>
  <p>Not sure which parts you want? <a href="/features">Pick your features</a> — every feature explained in plain words, tick the ones you want, and the page writes a prompt for your agent with the implementation details for exactly those.</p>
</div>
"""

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Muse Configuration — Setup Skill</title>
<style>
  body { font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
         line-height: 1.65; color: #1c2333; background: #f7f8fa; margin: 0; }
  main { max-width: 880px; margin: 0 auto; padding: 32px 22px 80px; background: #fff;
         box-shadow: 0 0 24px rgba(20,30,60,.06); }
  h1 { font-size: 1.9rem; line-height: 1.25; border-bottom: 3px solid #2b4acb; padding-bottom: 10px; }
  h2 { font-size: 1.4rem; margin: 0 0 .5em; padding: 10px 14px; border-radius: 10px;
       background: rgba(255,255,255,.65); border-left: 6px solid #2b4acb; }
  h3 { font-size: 1.13rem; margin-top: 1.7em; padding-left: 10px; border-left: 4px solid #94a7dd; }
  .cat { padding: 18px 18px 8px; border-radius: 14px; margin: 26px 0; }
  .cat.k0 { background: #eef3ff; } .cat.k1 { background: #eefaf1; }
  .cat.k2 { background: #fdf6e8; } .cat.k3 { background: #f7eefc; }
  .cat.k0 h2 { border-left-color: #2b4acb; } .cat.k1 h2 { border-left-color: #178a4c; }
  .cat.k2 h2 { border-left-color: #b8860b; } .cat.k3 h2 { border-left-color: #7b3fc9; }
  p, li { font-size: 1rem; }
  ul { padding-left: 1.3em; }
  li { margin: .3em 0; }
  code { background: rgba(255,255,255,.75); padding: .1em .35em; border-radius: 4px; font-size: .92em; }
  pre { background: #141a2a; color: #e8ecf5; padding: 14px; border-radius: 8px; overflow-x: auto; }
  pre code { background: none; color: inherit; }
  a { color: #2b4acb; }
  hr { border: none; }
  .dl { margin: 0 0 10px; font-size: .95rem; color: #445; }
  .dl a { margin-right: 14px; }
  .flow { border: 1px solid #dfe3ec; border-radius: 14px; padding: 16px; margin: 18px 0 6px; background: #fbfcfe; }
  .frow { display: flex; align-items: stretch; gap: 6px; flex-wrap: wrap; }
  .fbox { flex: 1 1 110px; background: #fff; border: 1px solid #cfd8ea; border-radius: 10px;
          padding: 8px 10px; text-align: center; }
  .fbox b { display: block; font-size: .95rem; }
  .fbox span { font-size: .78rem; color: #5b6472; }
  .f-owner { border-color: #b8860b; background: #fdf6e8; }
  .f-agent { border-color: #2b4acb; background: #eef3ff; }
  .f-done { border-color: #178a4c; background: #eefaf1; }
  .farr { align-self: center; color: #5b6472; font-weight: 700; }
  .ffeed { margin-top: 12px; font-size: .85rem; color: #445; text-align: center; }
  .agentbox { border: 2px solid #178a4c; border-radius: 14px; padding: 16px 18px; margin: 18px 0 6px; background: #eefaf1; }
  .agentbox h2 { border: none; background: none; padding: 0; margin: 0 0 6px; font-size: 1.25rem; }
  .agentbox p { margin: 6px 0; }
  .agentbox pre { white-space: pre-wrap; word-break: break-word; }
  .agentbox button { background: #178a4c; color: #fff; border: none; border-radius: 8px;
                     padding: 9px 18px; font-size: .95rem; font-weight: 600; cursor: pointer; }
</style>
</head>
<body>
<main>
<p class="dl">This page is the readable rendering of the strict plain-text config skill.
Downloads: <a href="/SKILL.md">SKILL.md</a> <a href="/muse-config.txt">muse-config.txt</a></p>
""" + FLOW + AGENTBOX + body + """
</main>
<script>
document.getElementById("copyAgentPrompt").addEventListener("click", function () {
  var t = document.getElementById("agentPromptText").innerText;
  var b = this;
  function done() { b.textContent = "Copied \\u2713"; setTimeout(function () { b.textContent = "Copy the prompt"; }, 2000); }
  if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(t).then(done, done); }
  else { var r = document.createRange(); r.selectNodeContents(document.getElementById("agentPromptText")); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand("copy"); done(); }
});
</script>
</body>
</html>
"""
open(DST, "w", encoding="utf-8").write(html)
print("wrote", DST, len(html), "bytes")
