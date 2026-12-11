# SPDX-License-Identifier: GPL-3.0-or-later
"""XDG autostart entry management (~/.config/autostart/desknote.desktop)."""
from __future__ import annotations

import os
from pathlib import Path

APP = "desknote"

_DESKTOP_ENTRY = """\
[Desktop Entry]
Type=Application
Name=Desknote
Comment=Sticky notes for the Xfce desktop
Exec=desknote
Icon=desknote
Terminal=false
Categories=Utility;
X-GNOME-Autostart-enabled=true
"""


def autostart_path() -> Path:
    """Return the XDG autostart .desktop path for desknote."""
    cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return cfg / "autostart" / f"{APP}.desktop"


def is_enabled() -> bool:
    """Return True if the autostart desktop entry currently exists."""
    return autostart_path().exists()


def set_enabled(enabled: bool) -> None:
    """Enable or disable login autostart by creating or removing the .desktop file."""
    path = autostart_path()
    if enabled:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_DESKTOP_ENTRY, encoding="utf-8")
    elif path.exists():
        path.unlink()
