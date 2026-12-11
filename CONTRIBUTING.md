# Contributing

1. Read [docs/product/vision.md](docs/product/vision.md). Every feature must make a reminder
   harder to miss or easier to write.
2. Respect the layer rules in [docs/architecture/overview.md](docs/architecture/overview.md); `tests/test_layering.py` enforces them.
3. `core` and `data` changes need pytest coverage. `ui` modules hold no business rules.
4. Runtime dependencies must be Kali/Debian packages. Nothing from PyPI at runtime.
5. Significant decisions get an ADR (copy `docs/adr/template.md`).
6. Sign off commits (`git commit -s`). Contributions are licensed GPL-3.0-or-later.
7. To build and test a `.deb` package after your changes, see [docs/packaging-guide.md](docs/packaging-guide.md).

A Code of Conduct (Contributor Covenant 2.1) should be added as `CODE_OF_CONDUCT.md` before the first public release.
