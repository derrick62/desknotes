# Data model

One row per note in a single SQLite table, so a note and its position are saved together.
SQLite runs in WAL mode; the database and backups are mode 600.

| Column | Type | Purpose |
|---|---|---|
| id | TEXT (UUID4) | Stable identity |
| content | TEXT | Note text |
| color | TEXT | yellow, pink, green, blue, purple, orange |
| x, y | INTEGER | Top-left position (px) |
| width, height | INTEGER | Size (px) |
| monitor | TEXT | Model name of the note's screen |
| rolled_up | INTEGER 0/1 | Shrunk to header |
| on_top | INTEGER 0/1 | Pinned above windows |
| **blurred** | INTEGER 0/1 | **Added to spec**: text hidden until hover/click (ADR 0001) |
| created_at, updated_at | TEXT ISO 8601 UTC | Sorting, history |
| deleted_at | TEXT nullable | Set when trashed |

Python: `Note` dataclass + `NoteColor` enum in `core/models.py`.

## Paths (XDG)
| Item | Location |
|---|---|
| Database | `~/.local/share/desknote/notes.db` |
| Settings | `~/.config/desknote/settings.json` |
| Daily backups (last 7) | `~/.local/share/desknote/backups/` |
| Autostart entry | `~/.config/autostart/desknote.desktop` |

Respect `XDG_DATA_HOME` / `XDG_CONFIG_HOME`.

## Lifecycle rules
- Trashed notes keep 30 days; purged at startup.
- Daily backup on first start of the day; keep 7; use SQLite online backup API.
- Migrations: numbered SQL files in `data/migrations/`, version tracked with `PRAGMA user_version`.
