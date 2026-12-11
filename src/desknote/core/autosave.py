# SPDX-License-Identifier: GPL-3.0-or-later
"""500 ms debounce. The scheduler is injected so tests need no GTK main loop."""
from __future__ import annotations

from typing import Callable, Protocol

DEBOUNCE_MS = 500


class Scheduler(Protocol):
    def call_later(self, ms: int, fn: Callable[[], None]) -> object: ...
    def cancel(self, handle: object) -> None: ...


class Debouncer:
    def __init__(self, scheduler: Scheduler, action: Callable[[], None], delay_ms: int = DEBOUNCE_MS):
        self._s, self._action, self._delay = scheduler, action, delay_ms
        self._handle: object | None = None

    def poke(self) -> None:
        """Call on every edit; the action runs once, delay_ms after the last poke."""
        if self._handle is not None:
            self._s.cancel(self._handle)
        self._handle = self._s.call_later(self._delay, self._fire)

    def flush(self) -> None:
        """Run any pending action now (call on focus-out and quit)."""
        if self._handle is not None:
            self._s.cancel(self._handle)
            self._fire()

    def cancel(self) -> None:
        """Cancel any pending action without running it."""
        if self._handle is not None:
            self._s.cancel(self._handle)
            self._handle = None

    def _fire(self) -> None:
        self._handle = None
        self._action()
