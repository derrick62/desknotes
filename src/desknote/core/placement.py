# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure geometry: new-note position and off-screen rescue."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int


def clamp_to_area(x: int, y: int, w: int, h: int, area: Rect, min_visible: int = 40) -> tuple[int, int]:
    """Pull a note back so at least min_visible px of it lies inside the work area."""
    x = max(area.x - w + min_visible, min(x, area.x + area.width - min_visible))
    y = max(area.y, min(y, area.y + area.height - min_visible))
    return x, y


def new_note_position(pointer_x: int, pointer_y: int, w: int, h: int, area: Rect, offset: int = 12) -> tuple[int, int]:
    """Place a new note near the pointer, kept fully inside the work area when it fits."""
    x = min(pointer_x + offset, area.x + area.width - w)
    y = min(pointer_y + offset, area.y + area.height - h)
    return max(x, area.x), max(y, area.y)
