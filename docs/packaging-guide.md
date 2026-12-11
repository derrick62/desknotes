# Packaging Guide for Contributors

This guide walks you through building, testing, and installing a `.deb` package after making changes to **desknote**.

---

## Quick Start (TL;DR)

If you already have the build tools installed and just want to package your changes:

```bash
pytest -v                                  # 1. Make sure all tests & layer rules pass
dpkg-buildpackage -us -uc -b               # 2. Build ../desknote_<version>_all.deb
sudo apt install ../desknote_0.1.0-1_all.deb  # 3. Install & test locally
fakeroot debian/rules clean                # 4. Clean build artifacts before committing
```

---

## 1. One-Time Setup

Install the Debian Python build helpers:

```bash
sudo apt update
sudo apt install debhelper dh-python pybuild-plugin-pyproject python3-all lintian
```

---

## 2. Checklist After Making Changes

Before building a new `.deb`, check if your changes touch any of these:

| What you changed | What to update |
|---|---|
| **Any Python code** | Run `pytest -v` to verify unit tests and `tests/test_layering.py`. |
| **New non-`.py` files** (CSS, SQL migrations, icons) | Add them under `[tool.setuptools.package-data]` in [pyproject.toml](file:///home/derick/Desktop/desknote/pyproject.toml) (or [debian/install](file:///home/derick/Desktop/desknote/debian/install) for system files like `.desktop`/icons). |
| **New runtime dependencies** | Never rely on PyPI at runtime. Add the Debian/Kali `apt` package name to `Depends:` (or `Recommends:`) in [debian/control](file:///home/derick/Desktop/desknote/debian/control). |
| **New version / release** | 1. Bump `version` in [pyproject.toml](file:///home/derick/Desktop/desknote/pyproject.toml)<br>2. Add a new top entry in [debian/changelog](file:///home/derick/Desktop/desknote/debian/changelog)<br>3. Document changes in [CHANGELOG.md](file:///home/derick/Desktop/desknote/CHANGELOG.md) |

> [!TIP]
> You can use `dch -v 0.2.0-1 "Describe your change"` (from `devscripts`) to add a properly formatted entry to `debian/changelog` automatically.

---

## 3. Build the `.deb`

From the repository root:

```bash
dpkg-buildpackage -us -uc -b
```

* `-us -uc`: skips GPG signing (use this for local builds and GitHub Releases).
* `-b`: binary-only build (`desknote` is pure Python, `Architecture: all`).
* Output is placed in the **parent directory**: `../desknote_<version>_all.deb`.

---

## 4. Inspect & Verify

Before sharing or installing, verify the package contents and metadata:

```bash
dpkg -c ../desknote_0.1.0-1_all.deb   # Verify all .py, .css, .sql, .desktop, and .svg files are present
dpkg -I ../desknote_0.1.0-1_all.deb   # Verify Version, Maintainer, Depends, and Recommends
lintian ../desknote_0.1.0-1_all.deb   # Check for Debian packaging errors (aim for 0 errors)
```

Install and smoke-test the packaged app:

```bash
sudo apt install --reinstall ../desknote_0.1.0-1_all.deb
desknote                              # Launches app + tray icon
desknote new "packaged smoke test"    # Tests D-Bus CLI + GTK window
desknote quit
```

---

## 5. Clean Up Before Committing

`dpkg-buildpackage` creates `build/`, `.pybuild/`, `debian/desknote/`, and `src/*.egg-info/`. Always clean them before `git add`:

```bash
fakeroot debian/rules clean
```

The `.deb`, `.buildinfo`, and `.changes` files sit in `../` (outside the repo), so they won't clutter `git status`.

---

## Troubleshooting

* **`perl: warning: Setting locale failed` during build:** Harmless; prefix with `LC_ALL=C dpkg-buildpackage -us -uc -b` to silence it.
* **New CSS or SQL file missing from `.deb`:** Check `[tool.setuptools.package-data]` in [pyproject.toml](file:///home/derick/Desktop/desknote/pyproject.toml) and re-run `dpkg -c` after rebuilding.
* **Cairo errors on minimal Debian installs:** Ensure `python3-gi-cairo` remains in `Depends:` in [debian/control](file:///home/derick/Desktop/desknote/debian/control).
