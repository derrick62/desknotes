# Shortcuts and commands

| Action | Key | Command |
|---|---|---|
| New note | `Super+N` (global, via Xfce) | `desknote new ["text"]` |
| Bring all forward / send back | `Super+Shift+N` (global) or `Esc` | `desknote peek` |
| Restore last deleted note | `Ctrl+Z` | `desknote restore` |
| Delete note | `Ctrl+W` (proposed) | |
| Toggle pin on top | `Ctrl+P` (proposed) | |
| Toggle blur | `Ctrl+B` (proposed) | |
| Roll up / expand | `Ctrl+R` (proposed) | |
| Show trash | | `desknote trash` |
| Open settings / quit | | `desknote settings` / `desknote quit` |

Items marked *proposed* are not in the spec sheet; confirm before implementing.
Global shortcuts are Xfce keyboard shortcuts that run `desknote`; no key-grab code (see ADR 0004).
