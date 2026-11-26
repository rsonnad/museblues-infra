#!/usr/bin/env python3
"""Sync the Muse config skill text from its one home to every live copy.

Canonical source: config-skill/SKILL.md (in this repo). Everything else is
a copy and must stay byte-identical:

  - config-skill/muse-config.txt          (plain-text twin, same folder)
  - config-site/site/SKILL.md             (deployed by config-site/deploy.py)
  - config-site/site/muse-config.txt
  - config-site/site/index.html           (rendered by config-skill/build_html.py)
  - the public config repo's SKILL.md + muse-config.txt
      (path from instance.json: public_config_repo — the script updates
       the files; commit + push there is a separate step so the public
       repo's history stays deliberate)

Run after every edit to the canonical skill;
the script exits non-zero if any copy fails verification.
"""
import hashlib, json, os, pathlib, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parent.parent
try:
    _inst = json.loads((REPO / "instance.json").read_text())
except Exception:
    _inst = {}
PUBLIC_REPO = pathlib.Path(os.environ.get("PUBLIC_CONFIG_REPO", _inst.get("public_config_repo", "~/coding-projects/your-config-repo"))).expanduser()
CANON = REPO / "config-skill" / "SKILL.md"
TEXT_TARGETS = [
    REPO / "config-skill" / "muse-config.txt",
    REPO / "config-site" / "site" / "SKILL.md",
    REPO / "config-site" / "site" / "muse-config.txt",
    PUBLIC_REPO / "SKILL.md",
    PUBLIC_REPO / "muse-config.txt",
]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    data = CANON.read_bytes()
    want = hashlib.sha256(data).hexdigest()
    print(f"canonical: {CANON} sha256={want[:16]}… bytes={len(data)}")
    for t in TEXT_TARGETS:
        if not t.parent.exists():
            print(f"SKIP (missing dir): {t}"); continue
        t.write_bytes(data)
        ok = sha(t) == want
        print(f"{'OK  ' if ok else 'FAIL'} {t}")
        if not ok: sys.exit(1)
    r = subprocess.run([sys.executable, str(REPO / "config-skill" / "build_html.py")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("build_html.py failed:\n", r.stdout, r.stderr); sys.exit(1)
    print(f"OK   rendered {REPO / 'config-site' / 'site' / 'index.html'}")
    r = subprocess.run([sys.executable, str(REPO / "config-skill" / "build_agent_md.py")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("build_agent_md.py failed:\n", r.stdout, r.stderr); sys.exit(1)
    print(f"OK   rendered {REPO / 'config-site' / 'site' / 'agent.md'}")
    print("All skill copies in sync. Remember: commit in this repo, and separately in the public config repo.")

if __name__ == "__main__":
    main()
