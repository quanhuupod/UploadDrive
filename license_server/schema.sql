-- Danh sách máy: mỗi máy là 1 key vĩnh viễn gắn với mã máy.
CREATE TABLE IF NOT EXISTS machines (
  machine_id   TEXT PRIMARY KEY,
  status       TEXT NOT NULL DEFAULT 'pending',   -- pending (chờ kích hoạt) | active | blocked
  note         TEXT NOT NULL DEFAULT '',
  created_at   INTEGER NOT NULL,
  activated_at INTEGER,
  last_seen    INTEGER,
  last_ip      TEXT,
  country      TEXT,
  region       TEXT,
  city         TEXT,
  app_version  TEXT,
  hostname     TEXT
);

-- Cấu hình dùng chung, vd. selectors (cách tool tìm nút trên Google Flow).
CREATE TABLE IF NOT EXISTS config (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
