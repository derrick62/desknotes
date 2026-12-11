# Changelog
All notable changes follow [Keep a Changelog](https://keepachangelog.com/) and [SemVer](https://semver.org/).

## [0.2.0] - 2026-12-11
### Added
- Live Markdown-lite formatting (`**bold**` via `Ctrl+Shift+B`, `*italic*` via `Ctrl+I`, `` `code` ``, `[x]` strikethrough) while keeping SQLite storage plain text.
- Clickable `[ ]` / `[x]` checklists (`Ctrl+Shift+L` / `Ctrl+Enter`) and `Enter` auto-continuation for bullet and checklist items.
- Bottom-left `⋮` tools menu (and expanded header context menu) for one-click access to Formatting, Bring all forward, Trash, Settings, and Quit.
- Drag-anywhere support (click-drag `>= 6px` from inside the note body; `Shift+Drag` or double-click to select text).

### Fixed
- Added `Debouncer.cancel()` and `destroy` signal cleanup to cancel GLib timers and debouncers when a note is closed/trashed.
- Released `TextView` GTK grab before `begin_move_drag` to prevent stuck text selection after dragging.
- Synchronized `_menu_open` state on the `⋮` tools menu and flushed pending edits before rolling up a note.

## [0.1.0] - 2026-12-11
### Added
- Core domain, SQLite repository (WAL mode, mode `600`), 500 ms autosave debouncer, and off-screen rescue placement.
- Single-instance `Gtk.Application` (`desknote`) with D-Bus CLI commands (`new`, `peek`, `restore`, `trash`, `settings`, `quit`) and XWayland fallback (`GDK_BACKEND=x11`).
- Three note styles under Settings → Appearance: **Paper** (default), **Classic**, and **Glass** (pure GTK 3 translucent tinted glass).
- Sticky-note window with 6 colours (`Ctrl+1…6`), pin on top (`Ctrl+P`), blur toggle (`Ctrl+B`), roll-up (`Ctrl+R` / double-click header), edge/corner resizing, drag-anywhere (`Shift+Drag` to select text), bottom-left `+` and `⋮` tools menu, and live Markdown-lite formatting (`**bold**`, `*italic*`, `` `code` ``, clickable `[ ]`/`[x]` checklists, list auto-continuation).
- `AyatanaAppIndicator3` system tray menu (with `Gtk.StatusIcon` fallback) and live `Trash (n)` count.
- 30-day Trash window (`Enter` restore, `Shift+Delete` permanent delete, `Ctrl+Z` undo) and immediate-apply Settings window.
- Xfce global shortcut integration (`xfconf-query`) and XDG login autostart.
- Debian packaging (`desknote_0.1.0-1_all.deb`) and contributor packaging guide (`docs/packaging-guide.md`).
