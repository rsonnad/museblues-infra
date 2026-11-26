-- 0003 — Logs, models, settings (spec §3, second schema block, continued).
-- Same database as 0001/0002.

CREATE TABLE IF NOT EXISTS perf_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at INTEGER NOT NULL,            -- epoch ms, the time the entry is about
  kind TEXT NOT NULL,             -- incident | review | health_check | benchmark
  title TEXT NOT NULL,
  body TEXT,
  score REAL,                     -- where the run produces one, else NULL
  item_ref TEXT                   -- the item this entry belongs to, if any
);

CREATE TABLE IF NOT EXISTS models (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  full_name TEXT UNIQUE NOT NULL, -- the proper full name, never just the display name
  codename TEXT,                  -- the short name used in conversation
  tier TEXT NOT NULL,             -- full | light
  purpose TEXT,
  active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS model_tasks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_type TEXT NOT NULL,        -- e.g. main_session | voice | worker | escalation
  model_id INTEGER NOT NULL REFERENCES models(id),
  step INTEGER NOT NULL DEFAULT 1,  -- escalation order within the task type
  note TEXT
);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,           -- the limit / flag / setting's name
  value TEXT,
  description TEXT,               -- what it does
  set_by TEXT,                    -- who set it; a model-set value reads 'proposed'
  reason TEXT, impact TEXT,
  updated_at INTEGER NOT NULL     -- epoch ms
);
