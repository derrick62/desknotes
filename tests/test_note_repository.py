# SPDX-License-Identifier: GPL-3.0-or-later
import stat

from desknote.core.models import Note, NoteColor
from desknote.data.database import connect
from desknote.data.note_repository import NoteRepository


def test_db_is_wal_and_mode_600(tmp_path):
    p = tmp_path / "notes.db"
    conn = connect(p)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert stat.S_IMODE(p.stat().st_mode) == 0o600


def test_round_trip_all_fields(tmp_path):
    repo = NoteRepository(connect(tmp_path / "n.db"))
    n = Note(content="a", color=NoteColor.PINK, x=5, y=6, width=300, height=120,
             monitor="DELL", rolled_up=True, on_top=True, blurred=True)
    repo.add(n)
    assert repo.get(n.id) == n
