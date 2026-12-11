# 0004. Python 3, GTK 3, Xfce on X11
- Status: Accepted
- Date: 2026-12-11

## Context
Notes must be placed, kept below other windows and pinned to all workspaces. GTK 3 provides this on X11; GTK 4 removed these controls. Python is on every Kali install; all dependencies are Kali packages.

## Decision
Python 3.11+, GTK 3 via PyGObject, `Gtk.Application` over D-Bus for single instance, AyatanaAppIndicator3 tray, stdlib `sqlite3`, Xfce keyboard shortcuts that run the command.

## Consequences
No Wayland in v1 (roadmap item). No PyPI runtime dependencies.
