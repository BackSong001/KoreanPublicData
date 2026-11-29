CREATE TABLE IF NOT EXISTS documents(id text PRIMARY KEY, body text NOT NULL, raw_payload text NOT NULL, content_hash text NOT NULL, updated text NOT NULL);
CREATE TABLE IF NOT EXISTS ideas(cache_key text PRIMARY KEY, doc_id text NOT NULL REFERENCES documents(id), body text NOT NULL);
CREATE TABLE IF NOT EXISTS saved(owner text NOT NULL, doc_id text NOT NULL REFERENCES documents(id), note text NOT NULL, status text NOT NULL, PRIMARY KEY(owner,doc_id));
CREATE TABLE IF NOT EXISTS jobs(id text PRIMARY KEY, kind text NOT NULL, started text NOT NULL, finished text, status text NOT NULL, detail text NOT NULL);
CREATE INDEX IF NOT EXISTS documents_updated ON documents(updated DESC);
CREATE INDEX IF NOT EXISTS ideas_document ON ideas(doc_id)
;
CREATE TABLE IF NOT EXISTS owner_account(singleton integer PRIMARY KEY CHECK(singleton = 1), user_id text NOT NULL UNIQUE)
