# SPDX-License-Identifier: GPL-3.0-or-later
"""Gtk.Application: single instance over D-Bus, command handling, layer wiring."""
from __future__ import annotations

import signal
import sqlite3

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from .core.models import Note  # noqa: E402
from .core.note_service import NoteService  # noqa: E402
from .core.placement import Rect, clamp_to_area, new_note_position  # noqa: E402
from .core.settings import AppSettings  # noqa: E402
from .data.database import connect  # noqa: E402
from .data.note_repository import NoteRepository  # noqa: E402
from .data.paths import db_path, settings_path  # noqa: E402
from .data.settings_store import load_settings, save_settings  # noqa: E402
from .platform import autostart, shortcuts  # noqa: E402
from .ui.note_window import DEFAULT_HEIGHT, DEFAULT_WIDTH, NoteWindow, load_swatch_css  # noqa: E402
from .ui.settings_window import SettingsWindow  # noqa: E402
from .ui.trash_window import TrashWindow  # noqa: E402
from .ui.tray import TrayIcon  # noqa: E402

APP_ID = "org.desknote.Desknote"


def _work_area_at(px: int, py: int) -> Rect:
    display = Gdk.Display.get_default()
    if display is not None:
        mon = display.get_monitor_at_point(px, py)
        if mon is not None:
            wa = mon.get_workarea()
            return Rect(wa.x, wa.y, wa.width, wa.height)
    return Rect(0, 0, 1920, 1080)


def _pointer_pos() -> tuple[int, int]:
    display = Gdk.Display.get_default()
    if display is not None:
        seat = display.get_default_seat()
        if seat is not None:
            ptr = seat.get_pointer()
            if ptr is not None:
                _, x, y = ptr.get_position()
                return int(x), int(y)
    return 100, 100


class DesknoteApp(Gtk.Application):
    """Single-instance GTK 3 application wiring core, data, platform, and ui."""

    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._conn: sqlite3.Connection | None = None
        self._service: NoteService | None = None
        self._settings: AppSettings = AppSettings()
        self._windows: dict[str, NoteWindow] = {}
        self._tray: TrayIcon | None = None
        self._trash_win: TrashWindow | None = None
        self._settings_win: SettingsWindow | None = None
        self._peeking = False
        self._started = False

    def do_startup(self) -> None:
        Gtk.Application.do_startup(self)
        self.hold()
        load_swatch_css()

        self._settings = load_settings(settings_path())
        self._conn = connect(db_path())
        repo = NoteRepository(self._conn)
        self._service = NoteService(repo)
        self._service.purge_expired()
        shortcuts.ensure_defaults()

        self._tray = TrayIcon(
            on_new=lambda: self._cmd_new(""),
            on_peek=self._cmd_peek,
            on_trash=self._cmd_trash,
            on_settings=self._cmd_settings,
            on_quit=self._cmd_quit,
        )
        self._update_tray_count()

        for note in self._service.active():
            self._rescue_and_open(note)
        for sig in (signal.SIGINT, signal.SIGTERM):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, self._on_unix_signal)
        self._started = True

    def _on_unix_signal(self) -> bool:
        self.quit()
        return False

    def do_activate(self) -> None:
        if not self._started:
            return
        if not self._windows:
            self._cmd_new("")
            return
        for win in self._windows.values():
            win.show_all()

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        args = command_line.get_arguments()[1:]
        if not args:
            self.activate()
            return 0

        cmd = args[0]
        if cmd == "new":
            self._cmd_new(" ".join(args[1:]))
        elif cmd == "peek":
            self._cmd_peek()
        elif cmd == "restore":
            self._cmd_restore()
        elif cmd == "trash":
            self._cmd_trash()
        elif cmd == "settings":
            self._cmd_settings()
        elif cmd == "quit":
            self._cmd_quit()
        else:
            command_line.printerr(f"Unknown command: {cmd}\n")
            return 2
        return 0

    def do_shutdown(self) -> None:
        for win in list(self._windows.values()):
            win.flush()
        if self._conn is not None:
            self._conn.close()
            self._conn = None
        Gtk.Application.do_shutdown(self)

    def _update_tray_count(self) -> None:
        if self._tray is not None and self._service is not None:
            self._tray.update_trash_count(len(self._service.trashed()))

    def _on_settings_changed(self, settings: AppSettings) -> None:
        self._settings = settings
        save_settings(settings_path(), settings)
        for win in self._windows.values():
            win.apply_settings(settings)

    def _rescue_and_open(self, note: Note) -> NoteWindow:
        area = _work_area_at(note.x, note.y)
        cx, cy = clamp_to_area(note.x, note.y, note.width, note.height, area)
        rescued = (cx, cy) != (note.x, note.y)
        win = self._open_note_window(note)
        if rescued and self._service is not None:
            win.note = self._service.move_resize(
                note.id, cx, cy, note.width, note.height, note.monitor
            )
            win.animate_move(cx, cy)
        return win

    def _open_note_window(self, note: Note) -> NoteWindow:
        assert self._service is not None
        if note.id in self._windows:
            win = self._windows[note.id]
            win.show_all()
            return win
        win = NoteWindow(
            note=note,
            service=self._service,
            settings=self._settings,
            on_new=lambda: self._cmd_new(""),
            on_peek=self._cmd_peek,
            on_trash_window=self._cmd_trash,
            on_settings=self._cmd_settings,
            on_quit=self._cmd_quit,
            on_trash=self._handle_trash,
            on_undo_trash=self._cmd_restore,
            on_unpeek=lambda: self._set_peek(False),
        )
        self._windows[note.id] = win
        win.show_all()
        return win

    def _cmd_new(self, text: str = "") -> None:
        assert self._service is not None
        px, py = _pointer_pos()
        area = _work_area_at(px, py)
        x, y = new_note_position(px, py, DEFAULT_WIDTH, DEFAULT_HEIGHT, area)
        existing = {(w.note.x, w.note.y) for w in self._windows.values()}
        while any(abs(x - ex) < 16 and abs(y - ey) < 16 for ex, ey in existing):
            nx, ny = clamp_to_area(x + 28, y + 28, DEFAULT_WIDTH, DEFAULT_HEIGHT, area)
            if (nx, ny) == (x, y):
                break
            x, y = nx, ny
        note = self._service.create(
            content=text,
            color=self._settings.default_color,
            x=x,
            y=y,
            width=DEFAULT_WIDTH,
            height=DEFAULT_HEIGHT,
        )
        win = self._open_note_window(note)
        win.focus_editor()

    def _cmd_peek(self) -> None:
        self._set_peek(not self._peeking)

    def _set_peek(self, peeking: bool) -> None:
        self._peeking = peeking
        for win in self._windows.values():
            win.set_peek(peeking)

    def _handle_trash(self, note_id: str) -> None:
        assert self._service is not None
        self._service.trash(note_id)
        win = self._windows.pop(note_id, None)
        if win is not None:
            win.destroy()
        self._update_tray_count()
        if self._trash_win is not None and self._trash_win.get_visible():
            self._trash_win.refresh()

    def _cmd_restore(self) -> None:
        assert self._service is not None
        note = self._service.undo_trash()
        if note is not None:
            win = self._rescue_and_open(note)
            win.focus_editor()
            self._update_tray_count()
            if self._trash_win is not None and self._trash_win.get_visible():
                self._trash_win.refresh()

    def _on_restored_from_trash(self, note: Note) -> None:
        win = self._rescue_and_open(note)
        win.focus_editor()
        self._update_tray_count()

    def _cmd_trash(self) -> None:
        assert self._service is not None
        if self._trash_win is None:
            self._trash_win = TrashWindow(
                self._service,
                self._on_restored_from_trash,
                on_changed=self._update_tray_count,
            )
        else:
            self._trash_win.refresh()
        self._trash_win.show_all()
        self._trash_win.present()

    def _cmd_settings(self) -> None:
        if self._settings_win is None:
            self._settings_win = SettingsWindow(
                settings=self._settings,
                on_settings_changed=self._on_settings_changed,
                get_shortcuts=shortcuts.get_shortcuts,
                set_shortcut=shortcuts.set_shortcut,
                get_autostart=autostart.is_enabled,
                set_autostart=autostart.set_enabled,
                xfce_shortcuts_supported=shortcuts.is_xfce_available(),
            )
        else:
            self._settings_win.refresh()
        self._settings_win.show_all()
        self._settings_win.present()

    def _cmd_quit(self) -> None:
        self.quit()


def run(argv: list[str]) -> int:
    app = DesknoteApp()
    return app.run(argv)
