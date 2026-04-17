-- Querify AI — Database Schema
-- Run once to create the database tables.
-- With SQLite: sqlite3 qa_app.db < schema.sql
-- With PostgreSQL: psql -d querify_ai -f schema.sql

-- ── Users ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          TEXT PRIMARY KEY,
    username    TEXT NOT NULL UNIQUE,
    email       TEXT NOT NULL UNIQUE,
    hashed_password TEXT NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_email    ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);

-- ── Uploaded Files ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS uploaded_files (
    id             TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename       TEXT NOT NULL,
    original_name  TEXT NOT NULL,
    file_type      TEXT NOT NULL,         -- 'pdf', 'mp3', 'mp4'
    file_size      INTEGER NOT NULL,
    file_path      TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'pending',  -- pending, processing, ready, failed
    progress       INTEGER DEFAULT 0,
    status_message TEXT,
    summary        TEXT,
    duration       REAL,                  -- seconds (audio/video)
    page_count     INTEGER,               -- PDF only
    uploaded_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at   TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_files_user_id ON uploaded_files(user_id);

-- ── Chat Sessions ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chat_sessions (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    file_ids   TEXT NOT NULL DEFAULT '[]',   -- JSON array of file IDs
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON chat_sessions(user_id);

-- ── Chat Messages ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chat_messages (
    id               TEXT PRIMARY KEY,
    session_id       TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role             TEXT NOT NULL,   -- 'user' or 'assistant'
    content          TEXT NOT NULL,
    source_file_id   TEXT,
    source_file_name TEXT,
    timestamp        REAL,            -- seconds into media (for timestamp playback)
    timestamp_end    REAL,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_messages_session_id ON chat_messages(session_id);

-- ── Activity Logs ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS activity_logs (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type        TEXT NOT NULL,
    description TEXT NOT NULL,
    file_id     TEXT,
    file_name   TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_activity_user_id ON activity_logs(user_id);
