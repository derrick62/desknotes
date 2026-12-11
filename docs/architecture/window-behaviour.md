# Window behaviour (GTK 3 on X11)

Notes sit on the desktop layer: above wallpaper and icons, below open windows. GTK 3 sets all hints directly; no separate X11 code.

| Behaviour | GTK 3 call |
|---|---|
| Behind normal windows | `set_keep_below(True)` |
| Rises while in use | on click/create `set_keep_below(False)`; on focus-out `set_keep_below(True)` |
| No title bar | `set_decorated(False)` |
| Hidden from taskbar | `set_skip_taskbar_hint(True)` |
| Hidden from Alt+Tab/pager | `set_skip_pager_hint(True)` |
| Every workspace | `stick()` |
| Placement | `move(x, y)` |
| Pin on top | `set_keep_above(True)` |
| Multi-monitor | `Gdk.Display.get_monitor_at_point()`; clamp to work area |
| Rounded corners | `set_visual(screen.get_rgba_visual())` when compositing is on |

## Week-one spike
Test whether Xfce Show Desktop (`Ctrl+Alt+D`) hides keep-below notes. If it does, switch notes to the
utility window type hint. Record the result in a new ADR.

## Why GTK 3, not GTK 4
GTK 4 removed the window placement, keep-below and stick controls this app depends on (ADR 0004).
