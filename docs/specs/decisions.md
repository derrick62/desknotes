# Decisions

| # | Decision | Status | Record |
|---|---|---|---|
| 1 | Target desktop: default Kali, Xfce on X11 | Settled | ADR 0004 |
| 2 | Window layer: behind windows; one key brings forward | Settled | window-behaviour.md |
| 3 | Timed reminders: v2 | Settled | roadmap.md |
| 4 | Audience: `.deb` for Kali users | Settled | packaging.md |
| 5 | Stack: Python 3 + GTK 3 | Settled | ADR 0004 |
| 6 | Encryption: not in v1; per-note blur + README warning | Settled | ADR 0001 |
| 7 | Licence: GPL-3.0-or-later | Settled | ADR 0002 |
| 8 | Name: not "kali-stickies"; descriptive "built for Kali Linux™" only | Settled; final name **open** | ADR 0003 |

## Deviations from the original spec sheet
- Added `blurred` column and F17 (blur toggle).
- Package, command and paths renamed from `kali-stickies`/`stickies` to the placeholder `desknote`.
- Proposed extra in-note shortcuts (shortcuts.md) need confirmation.
