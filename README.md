# desknote

> **Placeholder name.** Run `scripts/rename-project.sh <newname>` once the final name is chosen
> (check apt and GitHub for collisions first). See [ADR 0003](docs/adr/0003-project-naming-and-trademark.md).

Sticky notes that keep reminders in your line of sight. Built for Kali Linux™ (Xfce on X11).

Notes live on the desktop behind your windows, return exactly where you left them after a reboot,
and take under a second to capture. One key brings them all forward.

## Quick start (once packaged)

```bash
sudo apt install ./desknote_0.1.0-1_all.deb
desknote new "check nmap results on 10.0.0.5"
desknote peek          # raise all notes; run again (or Esc) to send them back
```

Default shortcuts: `Super+N` new note, `Super+Shift+N` bring all notes forward.
Full list: [docs/design/shortcuts.md](docs/design/shortcuts.md).

## Notes are stored unencrypted

Notes are plain text in an SQLite file readable only by your user (mode 600).
**They are not encrypted. Do not store passwords, keys or other credentials in them.**
Use full-disk encryption for protection at rest. The per-note **blur** toggle hides text from
shoulder-surfing and screen shares only; it is not a security feature.
Encryption is a v2 candidate: see [ADR 0001](docs/adr/0001-no-encryption-in-v1.md).

## Documentation

| Area | Start here |
|---|---|
| Product | [vision](docs/product/vision.md), [requirements](docs/product/requirements.md), [roadmap](docs/product/roadmap.md) |
| Design | [UX principles](docs/design/ux-principles.md), [UI spec](docs/design/ui-spec.md), [shortcuts](docs/design/shortcuts.md) |
| Architecture | [overview](docs/architecture/overview.md), [data model](docs/architecture/data-model.md), [window behaviour](docs/architecture/window-behaviour.md), [security](docs/architecture/security.md), [packaging](docs/architecture/packaging.md), [packaging guide](docs/packaging-guide.md) |
| Specs | [decisions](docs/specs/decisions.md), [testing](docs/specs/testing.md), [original spec sheet](docs/specs/source/spec-sheet.pdf) |
| ADRs | [docs/adr/](docs/adr/) |

## Development

```bash
python3 -m venv --system-site-packages .venv && . .venv/bin/activate   # system-site-packages: PyGObject comes from apt
pip install pytest
pytest                      # core and data tests need no display
python -m desknote          # run the app
```

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
