# Changelog
All notable changes follow [Keep a Changelog](https://keepachangelog.com/) and [SemVer](https://semver.org/).

## [0.1.0] - 2026-12-11
### Added
- Core domain, SQLite repository (WAL mode, mode `600`), 500 ms autosave debouncer, and off-screen rescue placement.
- Single-instance `Gtk.Application` (`desknote`) with D-Bus CLI commands (`new`, `peek`, `restore`, `trash`, `settings`, `quit`) and XWayland fallback (`GDK_BACKEND=x11`).
- Three note styles under Settings → Appearance: **Paper** (default), **Classic**, and **Glass** (pure GTK 3 translucent tinted glass).
- Sticky-note window with 6 colours (`Ctrl+1…6`), pin on top (`Ctrl+P`), blur toggle (`Ctrl+B`), roll-up (`Ctrl+R` / double-click header), edge/corner resizing, and bottom-left `+` button (`Ctrl+N`).
- `AyatanaAppIndicator3` system tray menu (with `Gtk.StatusIcon` fallback) and live `Trash (n)` count.
- 30-day Trash window (`Enter` restore, `Shift+Delete` permanent delete, `Ctrl+Z` undo) and immediate-apply Settings window.
- Xfce global shortcut integration (`xfconf-query`) and XDG login autostart.
- Debian packaging (`desknote_0.1.0-1_all.deb`) and contributor packaging guide (`docs/packaging-guide.md`).
