# Requirements

## Functional (v1 MVP)
| ID | Feature | Behaviour | Done when |
|---|---|---|---|
| F1 | Quick capture | `Super+N` opens a new note near the pointer, in front, cursor ready | Shortcut to typing < 1 s |
| F2 | Terminal capture | `desknote new "text"` creates a note | Works from any terminal |
| F3 | Plain-text editing | Type directly; no title field | No save button exists anywhere |
| F4 | Autosave | Saves 500 ms after typing stops | Kill loses at most the last 500 ms |
| F5 | Front while editing | Note rises on click/create, drops behind windows on focus-out | Clicking away sends it back |
| F6 | Bring forward | `Super+Shift+N` raises all notes; again or `Esc` sends them back; `desknote peek` same | |
| F7 | Pin on top | Per-note toggle keeps note above windows | Visible over a full-screen terminal |
| F8 | Restore on launch | Position, size, colour, state restored | Reboot shows desktop as left |
| F9 | Move and resize | Drag header strip; resize from corner | Geometry survives restart |
| F10 | Colours | yellow (default), pink, green, blue, purple, orange | One-click change from note menu |
| F11 | Roll up | Double-click header shrinks note to first line | State survives restart |
| F12 | Trash | Delete moves to trash; `Ctrl+Z` restores | Kept 30 days, restorable from tray |
| F13 | Tray icon | Menu: new note, bring forward, trash, settings, quit | Visible in Xfce panel |
| F14 | Configurable shortcuts | Settings window changes both shortcuts | First launch never overwrites a used shortcut |
| F15 | Autostart | Starts at login via autostart entry | Notes appear with no action |
| F16 | Off-screen rescue | Off-screen notes pulled back | Unplugging a monitor strands nothing |
| F17 | **Blur toggle** (new, ADR 0001) | Per-note toggle hides text until hover or click | State survives restart |

## Non-functional
| Area | Target |
|---|---|
| Startup | Notes visible within 1.5 s of login |
| Capture latency | Shortcut to typing < 1 s while running |
| Memory | < 80 MB with 20 open notes |
| Idle CPU | Effectively 0% when not typing |
| Data safety | No loss beyond last 500 ms of typing (crash, kill, power cut) |
| Privacy | Fully offline: no network calls, no telemetry |
| Security | Data files mode 600; commands only over the user's own D-Bus session |
| Accessibility | Every action reachable from the keyboard |
| Dependencies | Only Kali repository packages at runtime |
| Code quality | `core` and `data` covered by pytest; `ui` holds no business rules |
