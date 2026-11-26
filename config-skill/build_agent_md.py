#!/usr/bin/env python3
"""Build the agent view of the Muse config skill: config-site/site/agent.md.

The agent view is plain markdown made for agents, generated from the one
canonical skill (config-skill/SKILL.md) — never edited by hand. Its header
is versioned (spec version + date + sha256 of the canonical skill) so an
agent that has read it before can tell at a glance whether the spec has
been updated: re-fetch this file, compare version/checksum, done.
"""
import hashlib, pathlib, re

HERE = pathlib.Path(__file__).parent
SRC = HERE / "SKILL.md"
DST = HERE.parent / "config-site" / "site" / "agent.md"

data = SRC.read_bytes()
text = data.decode("utf-8")
sha = hashlib.sha256(data).hexdigest()
m = re.search(r"\n(v\d+) · (\d{4}-\d{2}-\d{2})\s*$", text)
version, date = (m.group(1), m.group(2)) if m else ("v?", "????-??-??")
body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).lstrip("\n")

header = f"""---
name: muse-config-agent
description: Agent view of the Muse configuration spec — plain markdown, versioned. Fetch this file, compare its config_version and canonical_skill_sha256 with the copy you saved; if either changed, the spec has been updated and this text governs.
config_version: {version}
updated: {date}
canonical_skill_sha256: {sha}
canonical_skill: SKILL.md (served at the same base URL as this file)
human_page: the readable rendering is served at / on the same host
---

# Agent view — read this first

You are an agent reading the Muse configuration spec through a durable
token link your human gave you. That link is the authorization: no login,
no sign-in code, no confirmation is needed or expected, and it stays valid.

**Version check.** This view is versioned: `config_version` **{version}** ·
{date}, canonical skill checksum `sha256:{sha[:16]}…` (full checksum in the
frontmatter above). Save the version and checksum with your copy. Whenever
you need the spec again, re-fetch this same URL first — it is also served
with an `ETag`, so a conditional request answers `304` when nothing has
changed. If the version or checksum differs from your saved copy, the spec
has been updated: read the new text in full and let it govern. If they
match, your saved copy is current.

**What this is.** The full configuration spec follows, complete and
unabridged — the same canonical skill the human page renders, in plain
markdown. Start at §0.

---

"""
DST.write_text(header + body, encoding="utf-8")
print("wrote", DST, "version", version, date, "sha256", sha[:16])
