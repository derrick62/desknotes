# SPDX-License-Identifier: GPL-3.0-or-later
from datetime import datetime, timedelta, timezone

import pytest

from desknote.core.note_service import NoteService
from desknote.data.database import connect
from desknote.data.note_repository import NoteRepository


@pytest.fixture
def svc(tmp_path):
    return NoteService(NoteRepository(connect(tmp_path / "notes.db")))


def test_create_and_edit(svc):
    n = svc.create("hello")
    svc.edit(n.id, "changed")
    assert svc.active()[0].content == "changed"


def test_blur_flag_persists(svc):
    n = svc.create("secret-ish")
    svc.set_flag(n.id, blurred=True)
    assert svc.active()[0].blurred is True


def test_unknown_flag_rejected(svc):
    n = svc.create()
    with pytest.raises(ValueError):
        svc.set_flag(n.id, bogus=True)


def test_trash_undo(svc):
    n = svc.create("x")
    svc.trash(n.id)
    assert svc.active() == [] and len(svc.trashed()) == 1
    assert svc.undo_trash().id == n.id
    assert len(svc.active()) == 1


def test_purge_after_30_days(svc):
    n = svc.create("old")
    svc.trash(n.id)
    assert svc.purge_expired(datetime.now(timezone.utc) + timedelta(days=29)) == 0
    assert svc.purge_expired(datetime.now(timezone.utc) + timedelta(days=31)) == 1


def test_delete_forever(svc):
    n = svc.create("gone")
    svc.trash(n.id)
    svc.delete_forever(n.id)
    assert svc.trashed() == []
    assert svc.active() == []
