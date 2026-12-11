# SPDX-License-Identifier: GPL-3.0-or-later
"""XDG folder resolution."""
import os
from pathlib import Path

APP = "desknote"


def data_dir() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / APP


def config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / APP


def db_path() -> Path:
    return data_dir() / "notes.db"


def backups_dir() -> Path:
    return data_dir() / "backups"


def settings_path() -> Path:
    return config_dir() / "settings.json"


def autostart_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart" / f"{APP}.desktop"
