# SPDX-License-Identifier: GPL-3.0-or-later
"""JSON persistence for global AppSettings (mode 600)."""
from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path

from ..core.settings import AppSettings


def load_settings(path: Path) -> AppSettings:
    """Load AppSettings from JSON, returning defaults if missing or corrupt."""
    if not path.exists():
        return AppSettings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return AppSettings(
            theme_style=raw.get("theme_style", "paper"),
            default_color=raw.get("default_color", "yellow"),
            font_family=raw.get("font_family", "sans"),
            font_size=raw.get("font_size", 11.5),
            blur_reveal_mode=raw.get("blur_reveal_mode", "hover"),
        )
    except (OSError, ValueError, TypeError):
        return AppSettings()


def save_settings(path: Path, settings: AppSettings) -> None:
    """Persist AppSettings to JSON with user-only permissions (0600)."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    data = asdict(settings)
    data["default_color"] = settings.default_color.value
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)
