-- 0001 — The items queue (spec §3).
-- One items store per domain of work. Product work and personal work get
-- SEPARATE databases in this same format; never mix them in one database.
-- Apply with tools/apply_migrations.py, or: wrangler d1 execute <database> --file migrations/0001_items_queue.sql

CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref TEXT UNIQUE,                -- human number, e.g. P0001, assigned at filing
  kind TEXT NOT NULL,             -- bug | feature | applet | project | process | request
  title TEXT NOT NULL,
  body TEXT,
  status TEXT NOT NULL DEFAULT 'new',
                                  -- new | seen | in_progress | done | wont_fix | duplicate
  urg TEXT NOT NULL DEFAULT 'medium',
                                  -- low | medium | high | higher
  verify_state TEXT NOT NULL DEFAULT 'none',
                                  -- none | requested | verified | failed
  created_at INTEGER NOT NULL,    -- epoch ms
  updated_at INTEGER NOT NULL     -- epoch ms
);

CREATE TABLE IF NOT EXISTS item_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id INTEGER NOT NULL REFERENCES items(id),
  at INTEGER NOT NULL,            -- epoch ms
  actor TEXT,                     -- owner | agent | system
  action TEXT NOT NULL,           -- filed | status | note | decision | verified | ...
  note TEXT
);

-- Indexes (additions to the spec schema, for the queue's sort orders).
CREATE INDEX IF NOT EXISTS idx_items_status_urg ON items(status, urg);
CREATE INDEX IF NOT EXISTS idx_item_log_item ON item_log(item_id, at);
