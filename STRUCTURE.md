# museblues-infra — structure

The reusable infrastructure code behind a Muse agent setup: the config
site, the intranet generator, the deploy tools and the skill build tools,
scrubbed generic so another person's agent can clone this repo and build
their own instance from it.

The configuration *text* is not here — it lives in the public config repo
(the SKILL.md skill). This repo is the *code*. Live example: the original
instance built from this code runs at
[the Muse Blues config site](https://config.museblues.com/).

## First: your instance file

Copy `instance.example.json` to `instance.json` and fill in your own
values — brand name, domain, Cloudflare account and zone ids, D1 id,
Pages project names, your email addresses, connector names. Every tool
below reads its parameters from that file (or from `INSTANCE_*`
environment variables); no real value is committed, and `instance.json`
is gitignored. Permission groups for minted tokens are resolved by name
at run time, so no Cloudflare id literals live in the code at all.

## What's here

- `config-skill/` — the canonical config skill and its renderers.
  `SKILL.md` is the one source; `muse-config.txt` is its byte-identical
  twin; `build_html.py` renders the readable config page (including the
  "Give this to your agent" prompt box, with your config host filled in
  from the instance file); `build_agent_md.py` renders the versioned
  agent view.
- `migrations/` — the database structure as numbered SQL migrations:
  0001 the items queue, 0002 content/prompts/knowledge, 0003
  logs/models/settings, 0004 the config-site tables. See
  `migrations/README.md`.
- `config-site/site/` — the config site as deployed: the rendered page,
  the features picker page (`features.html`),
  the skill files, the generated agent view (`agent.md`), and
  `functions/_middleware.js`, the Pages middleware that serves only those
  files and checks the durable agent token on the `/a/<token>/` paths.
- `config-site/deploy.py` — deploys the config site to your Pages
  project, then verifies the deployment, the gated host, and that the
  agent path serves nothing without the token.
- `tools/build_intranet.py` — the intranet generator: the full
  section/tab structure, per-page OG cards, the Technology → Config page
  generated from your private config file, and the System page. It
  builds structure and templates; your instance's real content is yours.
- `tools/system_body.html` — the System page body the generator ships:
  the generic map of the setup, ready to adopt and edit.
- `tools/deploy.py` — deploys your public site and intranet, ensures the
  intranet's Access app before any DNS record exists, attaches domains
  and DNS. Its header carries the zone-owner lesson for Access apps.
- `tools/sync_skill.py` — syncs the canonical skill to every live copy,
  including your public config repo.
- `tools/sync_config_users.py` — syncs config-site sign-ins from the
  Access audit log into your D1 sign-in tables.
- `tools/apply_migrations.py` — applies the numbered SQL migrations in
  `migrations/` to a D1 database (items database by default, the config
  site's database with `--config-site`), recording each in a
  `schema_migrations` table; safe to re-run.
- `tools/probe_access.py` — a read-only listing of your Access apps,
  policies and Pages projects, for diagnosis.
- `site/` — a minimal public-site template: a placeholder homepage for
  your brand, the agent-access instructions page, and `llms.txt` notes
  for visiting agents, all with your domain templated in.
- `instance.example.json` — every parameter the code needs, with
  placeholder values.

## The agent link, in brief

Your config site sits behind a one-time email login for humans. Once a
human has signed in, the page hands them a prompt containing a durable
token URL for the agent view — the auth is in the link, so their agent
never relays a sign-in code. To set it up on your instance: generate a
long random token, store it only as the `AGENT_TOKEN` secret on your
config Pages project, and create a path-specific Access application for
`config.<your-domain>/a` with a bypass-everyone policy (the middleware
checks the token and answers 404 to anything wrong, so the bypass alone
exposes nothing). Revoke by rotating the secret and redeploying.

## What was excluded, and why

- The private full spec and inventory documents — owner-specific by
  design; the public skill is this port's spec.
- The DNS record book of the original instance — a record of one owner's
  zone, not a template.
- All generated intranet pages and the original's site content, imagery
  and media — instance content; the port takes the generators and
  structure, never the content. Generated output is gitignored here.
- Historical one-off scripts — superseded working notes, not reusable
  code.
- The original repo's history — this repo starts fresh; nothing was
  imported from it.
