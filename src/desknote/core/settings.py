# SPDX-License-Identifier: GPL-3.0-or-later
"""Global application settings model (stdlib only)."""
from __future__ import annotations

from dataclasses import dataclass

from .models import NoteColor

FONT_FAMILIES = ("sans", "mono")
BLUR_REVEAL_MODES = ("hover", "click")
THEME_STYLES = ("paper", "classic", "glass")
MIN_FONT_SIZE = 10.0
MAX_FONT_SIZE = 16.0


@dataclass
class AppSettings:
    theme_style: str = "paper"
    default_color: NoteColor = NoteColor.YELLOW
    font_family: str = "sans"
    font_size: float = 11.5
    blur_reveal_mode: str = "hover"

    def __post_init__(self) -> None:
        if self.theme_style not in THEME_STYLES:
            self.theme_style = "paper"
        if not isinstance(self.default_color, NoteColor):
            self.default_color = NoteColor(self.default_color)
        if self.font_family not in FONT_FAMILIES:
            self.font_family = "sans"
        self.font_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, float(self.font_size)))
        if self.blur_reveal_mode not in BLUR_REVEAL_MODES:
            self.blur_reveal_mode = "hover"
