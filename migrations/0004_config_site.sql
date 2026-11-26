-- 0004 — Config-site tables.
-- These go in the CONFIG SITE's own database (the small D1 bound to the
-- config Pages project), NOT in an items database: they record who signed
-- in to read the configuration, and the feature picks from the features
-- page. Apply to that database only.

CREATE TABLE IF NOT EXISTS config_users (
  email TEXT PRIMARY KEY,
  first_seen_at TEXT,             -- ISO timestamp
  last_seen_at TEXT,              -- ISO timestamp
  seen_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS config_user_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT,
  event TEXT,                     -- signin
  at TEXT                         -- ISO timestamp
);
CREATE INDEX IF NOT EXISTS idx_config_user_events_email ON config_user_events(email, at);

-- Feature picks from the config site's /features page: the features a
-- signed-in human ticked, keyed by their sign-in email ("agent-link" for
-- picks saved through the agent token link). The prompt the page builds
-- is what the agent uses; this table is only the page's memory.
CREATE TABLE IF NOT EXISTS config_feature_picks (
  email TEXT PRIMARY KEY,
  picks TEXT,                     -- JSON array of feature ids
  updated_at TEXT                 -- ISO timestamp
);
