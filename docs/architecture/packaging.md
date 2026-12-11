# Packaging

One architecture-independent `.deb` (pure Python; x64 and ARM64).

```
Depends: python3 (>= 3.11), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0,
         gir1.2-ayatanaappindicator3-0.1
Recommends: xfconf
```
Build: debhelper + pybuild.
```bash
sudo apt install debhelper dh-python pybuild-plugin-pyproject python3-all
dpkg-buildpackage -us -uc -b
sudo apt install ./desknote_0.1.0_all.deb
```
Installs: package, `desknote` command, `.desktop` menu entry, icon.

## First launch, not installer
Shortcuts and autostart are configured per user on first launch. The installer runs as root and cannot write to users' Xfce settings; first launch can also confirm `Super+N` is free before claiming it (`platform/shortcuts.py` via `xfconf-query`).

## Distribution
GitHub Releases first; signed apt repository later if adoption grows.
