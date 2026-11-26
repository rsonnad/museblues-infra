# museblues-infra

The reusable infrastructure code behind a Muse agent setup — the config
site, the intranet generator, the deploy tools and the skill build tools —
scrubbed generic, so another person's agent can clone this repo and build
their own instance of the setup from it.

This repo is the **code**. The configuration text it serves lives in
[the companion config repo](https://github.com/rsonnad/museblues-config),
and the original instance built from this code is running at
[the Muse Blues config site](https://config.museblues.com/).

## Start here

- [The structure guide](STRUCTURE.md) — what every folder is, how the
  pieces fit together, and what was deliberately left out.
- [The example instance file](instance.example.json) — copy it to
  `instance.json`, fill in your own brand, domain, Cloudflare ids and
  email addresses, and every tool in the repo picks its parameters up
  from there. Your real `instance.json` is gitignored; no real value is
  ever committed.

## Give this to your agent

> Clone [museblues-infra on GitHub](https://github.com/rsonnad/museblues-infra)
> and build my instance of the Muse setup from it, following
> [the structure guide](STRUCTURE.md). Start with the instance file: ask
> me for my brand, my domain and my accounts, and fill in my own values —
> every account, OAuth client, API token and key stays with me and is
> pasted only into its destination or my vault, never into chat or into
> the repo. Then read the configuration itself in
> [the companion config repo](https://github.com/rsonnad/museblues-config)
> and start at its §0 interview before building anything.

## What a clone gets

- A public config site whose human page sits behind a one-time email
  login — and which then hands the human a prompt containing a durable
  link to a versioned, agent-only markdown view, so their agent can read
  the configuration at any time with no login at all.
- An intranet generator producing the full section-and-tab structure,
  deployed behind a login, with an items queue as the one home for work.
- Deploy and sync tools that mint short-lived, narrowly-scoped tokens per
  job instead of holding broad credentials.

Nothing in this repo is specific to the original owner: no names, no
email addresses, no account ids, no tokens. If a step seems to need a
value from the original system, it doesn't — it needs yours.
