-- 0002 — Content, prompts, knowledge, webpages (spec §3, second schema block).
-- These live in the SAME database as that domain's items (0001).
-- Every intranet tab reads and writes these through the Worker API — never
-- directly, and never from hard-coded page content.

CREATE TABLE IF NOT EXISTS documents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,      -- stable address, e.g. api-content
  title TEXT NOT NULL,
  body TEXT,                      -- the document itself (Markdown or HTML)
  version INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'published',  -- draft | published
  created_at INTEGER NOT NULL,    -- epoch ms
  updated_at INTEGER NOT NULL     -- epoch ms
);

CREATE TABLE IF NOT EXISTS imagery (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  key TEXT UNIQUE NOT NULL,       -- stable short code for the image
  label TEXT NOT NULL,            -- what the image is
  caption TEXT,                   -- the fact the picture alone does not say
  file_ref TEXT NOT NULL,         -- where the file lives: site path, or R2 key once moved
  source TEXT,                    -- generated | uploaded | screenshot | edited
  prompt_key TEXT,                -- the prompt-database handle it was made from, if any
  width INTEGER, height INTEGER,
  where_used TEXT,                -- pages / documents that use it
  created_at INTEGER NOT NULL     -- epoch ms
);

CREATE TABLE IF NOT EXISTS prompts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  key TEXT UNIQUE NOT NULL,       -- stable handle, e.g. design.core
  title TEXT,
  category TEXT,                  -- owner-defined, e.g. a two-letter category code
  live_version INTEGER NOT NULL DEFAULT 0,    -- the published version; 0 = nothing live yet
  latest_version INTEGER NOT NULL DEFAULT 0,
  revision INTEGER NOT NULL DEFAULT 0,        -- bumped on every publish; the optimistic-lock token
  updated_at INTEGER NOT NULL     -- epoch ms
);

CREATE TABLE IF NOT EXISTS prompt_versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  prompt_id INTEGER NOT NULL REFERENCES prompts(id),
  version INTEGER NOT NULL,       -- 1, 2, 3 ... per prompt
  body TEXT NOT NULL,             -- the prompt text of this version
  base_version INTEGER NOT NULL,  -- the latest version this one was started from
  actor TEXT, note TEXT,
  created_at INTEGER NOT NULL,    -- epoch ms
  UNIQUE(prompt_id, version)
);

CREATE TABLE IF NOT EXISTS knowledge (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  body TEXT,
  source TEXT,                    -- where this knowledge came from
  updated_at INTEGER NOT NULL     -- epoch ms
);
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(title, body, content='knowledge', content_rowid='id');

CREATE TABLE IF NOT EXISTS webpages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,
  kind TEXT NOT NULL,             -- portal | sample | page (exactly one)
  title TEXT NOT NULL,
  body_ref TEXT,                  -- the page body (HTML) or a file/R2 reference for large pages
  version INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'published',
  updated_at INTEGER NOT NULL     -- epoch ms
);
