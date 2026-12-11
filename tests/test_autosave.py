# SPDX-License-Identifier: GPL-3.0-or-later
from desknote.core.autosave import Debouncer


class FakeScheduler:
    def __init__(self):
        self.pending = None

    def call_later(self, ms, fn):
        self.pending = fn
        return fn

    def cancel(self, handle):
        if self.pending is handle:
            self.pending = None


def test_only_last_poke_fires():
    s, calls = FakeScheduler(), []
    d = Debouncer(s, lambda: calls.append(1))
    d.poke(); d.poke(); d.poke()
    s.pending()
    assert calls == [1]


def test_flush_runs_pending_now():
    s, calls = FakeScheduler(), []
    d = Debouncer(s, lambda: calls.append(1))
    d.poke(); d.flush()
    assert calls == [1] and s.pending is None


def test_cancel_prevents_pending():
    s, calls = FakeScheduler(), []
    d = Debouncer(s, lambda: calls.append(1))
    d.poke(); d.cancel()
    assert calls == [] and s.pending is None
