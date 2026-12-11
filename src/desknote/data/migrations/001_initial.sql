CREATE TABLE notes (
    id          TEXT PRIMARY KEY,
    content     TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL DEFAULT 'yellow'
                CHECK (color IN ('yellow','pink','green','blue','purple','orange')),
    x           INTEGER NOT NULL DEFAULT 0,
    y           INTEGER NOT NULL DEFAULT 0,
    width       INTEGER NOT NULL DEFAULT 250,
    height      INTEGER NOT NULL DEFAULT 250,
    monitor     TEXT NOT NULL DEFAULT '',
    rolled_up   INTEGER NOT NULL DEFAULT 0,
    on_top      INTEGER NOT NULL DEFAULT 0,
    blurred     INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    deleted_at  TEXT
);
CREATE INDEX idx_notes_deleted_at ON notes(deleted_at);
