-- Only declarations are read. The loader never opens a database.
CREATE TABLE IF NOT EXISTS Item (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  ratio REAL NOT NULL DEFAULT 1.0
);
