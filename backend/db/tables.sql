CREATE TABLE IF NOT EXISTS sessions (
    session_key   INTEGER PRIMARY KEY,
    session_name  TEXT    NOT NULL,
    circuit_name  TEXT    NOT NULL,
    country_name  TEXT,
    date_start    TEXT,
    year          INTEGER,
    total_laps    INTEGER,
    ingested_at   TEXT
);

CREATE TABLE IF NOT EXISTS replay_events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    session_key    INTEGER NOT NULL REFERENCES sessions(session_key),
    event_offset_ms INTEGER NOT NULL,
    event_type     TEXT    NOT NULL,
    driver_number  INTEGER,
    payload        TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_replay_session ON replay_events(session_key, event_offset_ms);
