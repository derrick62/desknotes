# SPDX-License-Identifier: GPL-3.0-or-later
"""The only place notes change. UI, commands and autosave all go through here."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .models import Note, NoteColor, utcnow
from .ports import NoteStore

TRASH_DAYS = 30


class NoteService:
    def __init__(self, store: NoteStore):
        self._store = store
        self._undo: list[str] = []  # ids of trashed notes, newest last (Ctrl+Z)

    def create(self, content: str = "", **geometry) -> Note:
        note = Note(content=content, **geometry)
        self._store.add(note)
        return note

    def edit(self, note_id: str, content: str) -> Note:
        return self._change(note_id, content=content)

    def set_color(self, note_id: str, color: NoteColor) -> Note:
        return self._change(note_id, color=color)

    def set_flag(self, note_id: str, **flags: bool) -> Note:
        """flags: rolled_up, on_top, blurred."""
        allowed = {"rolled_up", "on_top", "blurred"}
        if not set(flags) <= allowed:
            raise ValueError(f"unknown flag(s): {set(flags) - allowed}")
        return self._change(note_id, **flags)

    def move_resize(self, note_id: str, x: int, y: int, width: int, height: int, monitor: str = "") -> Note:
        return self._change(note_id, x=x, y=y, width=width, height=height, monitor=monitor)

    def trash(self, note_id: str) -> Note:
        note = self._change(note_id, deleted_at=utcnow())
        self._undo.append(note_id)
        return note

    def undo_trash(self) -> Note | None:
        while self._undo:
            note = self._store.get(self._undo.pop())
            if note and note.is_trashed:
                return self._change(note.id, deleted_at=None)
        return None

    def restore(self, note_id: str) -> Note:
        return self._change(note_id, deleted_at=None)

    def delete_forever(self, note_id: str) -> None:
        self._store.delete(note_id)

    def purge_expired(self, now: datetime | None = None) -> int:
        now = now or datetime.now(timezone.utc)
        cutoff = (now - timedelta(days=TRASH_DAYS)).isoformat(timespec="seconds")
        return self._store.purge_trashed_before(cutoff)

    def active(self) -> list[Note]:
        return self._store.list_active()

    def trashed(self) -> list[Note]:
        return self._store.list_trashed()

    def _change(self, note_id: str, **changes) -> Note:
        note = self._store.get(note_id)
        if note is None:
            raise KeyError(note_id)
        for k, v in changes.items():
            setattr(note, k, v)
        note.updated_at = utcnow()
        self._store.update(note)
        return note
