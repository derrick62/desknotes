# Shortcuts and commands

| Action | Key | Command |
|---|---|---|
| New note | `Super+N` (global, via Xfce) or `Ctrl+N` (in note) | `desknote new ["text"]` |
| Bring all forward / send back | `Super+Shift+N` (global) or `Esc` | `desknote peek` |
| Restore last deleted note | `Ctrl+Z` | `desknote restore` |
| Change note colour | `Ctrl+1`…`Ctrl+6` (in note) | |
| Delete note (move to trash) | `Ctrl+W` (in note) | |
| Toggle pin on top | `Ctrl+P` (in note) | |
| Toggle blur | `Ctrl+B` (in note) | |
| Roll up / expand | `Ctrl+R` (in note) | |
| Bold / Italic | `Ctrl+Shift+B` / `Ctrl+I` (in note) | |
| Toggle checklist / check | `Ctrl+Shift+L` / `Ctrl+Enter` (in note) | |
| Show trash | | `desknote trash` |
| Open settings / quit | | `desknote settings` / `desknote quit` |

Global shortcuts are Xfce keyboard shortcuts that run `desknote`; no key-grab code (see ADR 0004).
On non-Xfce desktops, bind `desknote new` and `desknote peek` in your desktop environment's shortcut settings.
