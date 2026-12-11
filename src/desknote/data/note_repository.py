# SPDX-License-Identifier: GPL-3.0-or-later
"""The only module that writes SQL."""
from __future__ import annotations

import sqlite3

from ..core.models import Note, NoteColor

_COLS = ("id content color x y width height monitor rolled_up on_top blurred "
         "created_at updated_at deleted_at").split()


def _row_to_note(r: sqlite3.Row) -> Note:
    d = dict(r)
    d["color"] = NoteColor(d["color"])
    for k in ("rolled_up", "on_top", "blurred"):
        d[k] = bool(d[k])
    return Note(**d)


def _note_to_params(n: Note) -> dict:
    d = {c: getattr(n, c) for c in _COLS}
    d["color"] = n.color.value
    for k in ("rolled_up", "on_top", "blurred"):
        d[k] = int(d[k])
    return d


class NoteRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._c = conn

    def add(self, note: Note) -> None:
        self._c.execute(
            f"INSERT INTO notes ({','.join(_COLS)}) VALUES ({','.join(':' + c for c in _COLS)})",
            _note_to_params(note))
        self._c.commit()

    def update(self, note: Note) -> None:
        sets = ",".join(f"{c}=:{c}" for c in _COLS if c != "id")
        self._c.execute(f"UPDATE notes SET {sets} WHERE id=:id", _note_to_params(note))
        self._c.commit()

    def get(self, note_id: str) -> Note | None:
        r = self._c.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        return _row_to_note(r) if r else None

    def list_active(self) -> list[Note]:
        rows = self._c.execute("SELECT * FROM notes WHERE deleted_at IS NULL ORDER BY created_at").fetchall()
        return [_row_to_note(r) for r in rows]

    def list_trashed(self) -> list[Note]:
        rows = self._c.execute("SELECT * FROM notes WHERE deleted_at IS NOT NULL ORDER BY deleted_at DESC").fetchall()
        return [_row_to_note(r) for r in rows]

    def delete(self, note_id: str) -> None:
        self._c.execute("DELETE FROM notes WHERE id=?", (note_id,))
        self._c.commit()

    def purge_trashed_before(self, iso_cutoff: str) -> int:
        cur = self._c.execute("DELETE FROM notes WHERE deleted_at IS NOT NULL AND deleted_at < ?", (iso_cutoff,))
        self._c.commit()
        return cur.rowcount
