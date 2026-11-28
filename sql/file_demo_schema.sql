CREATE TABLE users (
    id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL, role TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 1,
    session_version INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE user_audit (
    audit_id INTEGER PRIMARY KEY, actor_user_id INTEGER, action TEXT NOT NULL,
    target_user_id INTEGER, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE demo_profiles (
    profile_id INTEGER PRIMARY KEY AUTOINCREMENT, source_application_id INTEGER NOT NULL UNIQUE,
    case_label TEXT NOT NULL, assignee TEXT NOT NULL DEFAULT '', assigned_user_id INTEGER,
    review_status TEXT NOT NULL DEFAULT 'new', is_archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE model_versions (
    model_version TEXT PRIMARY KEY, case_id TEXT, model_path TEXT, model_sha256 TEXT,
    policy_sha256 TEXT, feature_n INTEGER, threshold REAL, registered_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE scoring_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id INTEGER NOT NULL, model_version TEXT NOT NULL,
    score REAL NOT NULL, threshold REAL NOT NULL, alert INTEGER NOT NULL, input_sha256 TEXT NOT NULL,
    input_snapshot TEXT NOT NULL, scored_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES demo_profiles(profile_id) ON DELETE RESTRICT
);
CREATE INDEX ix_scoring_profile ON scoring_events(profile_id, model_version, event_id);
CREATE TABLE review_notes (
    note_id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER NOT NULL, author TEXT NOT NULL,
    content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_id) REFERENCES scoring_events(event_id) ON DELETE RESTRICT
);
