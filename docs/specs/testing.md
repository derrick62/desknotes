# Testing

## Strategy
- **pytest** for `core` and `data` (no display needed). `ui` holds no rules, so it gets thin smoke tests under `xvfb-run`.
- `tests/test_layering.py` fails if a layer imports something its rule forbids.
- Data tests use temp dirs and real SQLite; assert mode 600 and WAL.
- Autosave uses a fake scheduler to assert the 500 ms debounce deterministically.

## Acceptance (manual, from the spec's "done when")
| Feature | Check |
|---|---|
| Capture | Stopwatch from `Super+N` to typing < 1 s |
| Autosave | `kill -9` mid-typing; relaunch loses ≤ 500 ms |
| Restore | Move/resize/colour/roll-up/blur, reboot, desktop identical |
| Pin | Pinned note visible over a full-screen terminal |
| Trash | Delete, `Ctrl+Z` restores; 30-day purge on startup (fake clock) |
| Off-screen | Unplug monitor; notes pulled on screen |
| Shortcuts | First launch with `Super+N` already bound leaves it untouched |
| Show Desktop | `Ctrl+Alt+D` behaviour recorded (week-one spike) |
| Performance | < 80 MB with 20 notes; ~0% idle CPU; visible < 1.5 s after login |
| Privacy | No sockets opened to the network (`ss`/strace check) |
