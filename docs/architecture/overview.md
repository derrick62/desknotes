# Architecture overview

One Python package, four layers plus an app wiring module. Windows and commands call one service;
only that service changes notes.

```
Xfce shortcut ─┐
Terminal ──────┴─> `desknote` 2nd instance ──D-Bus──> Gtk.Application ─┐
Note windows + tray ──> GTK signal handlers ───────────────────────────┴─> NoteService (core)
                                                                              │
                                                                       NoteRepository (data)
                                                                              │
                                                                          notes.db
```
Window hints (keep-below etc.) live in `ui/` beside the views: they control how windows appear, not what notes contain.

## Layer rules (enforced by `tests/test_layering.py`)
| Layer | May import | Rule |
|---|---|---|
| `core` | standard library only | Business rules testable without a display |
| `data` | `core` | Only `data` knows SQL exists |
| `platform` | `core` | Only `platform` touches Xfce settings |
| `ui` | `core`, GTK | Windows show notes; they never write to the database |
| `app.py` | everything | Wires layers together at startup |

## Single instance and commands
`Gtk.Application` with `HANDLES_COMMAND_LINE` over D-Bus. A second `desknote` call forwards its
arguments to the running app and exits. No custom sockets.

## Key components
- `core/note_service.py`: create, edit, trash, restore, delete_forever, purge, set colour/pin/blur/roll-up.
- `core/settings.py` & `data/settings_store.py`: global appearance and blur settings persisted to `settings.json` (mode `600`).
- `core/autosave.py`: 500 ms debounce, injectable clock/scheduler so it is testable without GTK.
- `core/placement.py`: new-note position near pointer, off-screen rescue, per-monitor clamping (pure geometry).
- `data/note_repository.py`: the only SQL. Interface is a `Protocol` in `core`, so v2 encryption replaces/wraps this layer only.
