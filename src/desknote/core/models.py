# SPDX-License-Identifier: GPL-3.0-or-later
"""Note dataclass and NoteColor enum. Standard library only."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class NoteColor(str, Enum):
    YELLOW = "yellow"
    PINK = "pink"
    GREEN = "green"
    BLUE = "blue"
    PURPLE = "purple"
    ORANGE = "orange"


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Note:
    content: str = ""
    color: NoteColor = NoteColor.YELLOW
    x: int = 0
    y: int = 0
    width: int = 250
    height: int = 250
    monitor: str = ""
    rolled_up: bool = False
    on_top: bool = False
    blurred: bool = False
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=utcnow)
    updated_at: str = field(default_factory=utcnow)
    deleted_at: str | None = None

    @property
    def is_trashed(self) -> bool:
        return self.deleted_at is not None
