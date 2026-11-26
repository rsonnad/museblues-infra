# Database migrations

The whole database structure of a setup built from this repo, as numbered
SQL migration files — the same schemas the configuration spec describes in
its §3, ready to run. An agent setting up a new instance applies these
instead of inventing a schema.

| File | Goes into | Creates |
|---|---|---|
| [0001_items_queue.sql](0001_items_queue.sql) | an items database | `items`, `item_log` — the items queue |
| [0002_content_prompts_knowledge.sql](0002_content_prompts_knowledge.sql) | the same items database | `documents`, `imagery`, `prompts`, `prompt_versions`, `knowledge` (+ its full-text index), `webpages` |
| [0003_logs_models_settings.sql](0003_logs_models_settings.sql) | the same items database | `perf_log`, `models`, `model_tasks`, `settings` |
| [0004_config_site.sql](0004_config_site.sql) | the config site's own database | `config_users`, `config_user_events`, `config_feature_picks` |

One items database per domain of work: product work and personal work get
separate databases in the same format (0001–0003 applied to each), never
one mixed database.

## Applying them

With this repo's tool (reads `instance.json`, records what it applied in a
`schema_migrations` table inside the target database, safe to re-run):

```bash
python3 tools/apply_migrations.py                # items database: 0001-0003
python3 tools/apply_migrations.py --config-site  # config database: 0004
```

Or by hand with Wrangler:

```bash
wrangler d1 execute <database-name> --remote --file migrations/0001_items_queue.sql
```

Every statement is `IF NOT EXISTS`, so re-applying a file is harmless.
New tables are added as new numbered files — never edit a migration that
has already been applied anywhere.
