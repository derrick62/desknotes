# SPDX-License-Identifier: GPL-3.0-or-later
"""Trash window (system theme): 420x480, Esc closes, Restore (Enter) & Delete forever (Shift+Delete)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk, Pango  # noqa: E402

from ..core.models import Note  # noqa: E402
from ..core.note_service import TRASH_DAYS, NoteService  # noqa: E402


def _age_and_remaining(note: Note) -> tuple[int, int]:
    if not note.deleted_at:
        return 0, TRASH_DAYS
    deleted = datetime.fromisoformat(note.deleted_at)
    elapsed = max(0, (datetime.now(timezone.utc) - deleted).days)
    return elapsed, max(0, TRASH_DAYS - elapsed)


class TrashWindow(Gtk.Window):
    """Lists trashed notes with age, days remaining, Restore, and Delete forever."""

    def __init__(
        self,
        service: NoteService,
        on_restored: Callable[[Note], None],
        on_changed: Callable[[], None] | None = None,
    ):
        super().__init__(title="Desknote — Trash")
        self._service = service
        self._on_restored = on_restored
        self._on_changed = on_changed
        self._row_notes: dict[Gtk.ListBoxRow, Note] = {}

        self.set_default_size(420, 480)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("delete-event", lambda w, _e: w.hide() or True)
        self.connect("key-press-event", self._on_key_press)

        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._listbox.set_activate_on_single_click(False)
        self._listbox.connect("row-activated", self._on_row_activated)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self._listbox)
        self.add(scroll)

        self.refresh()

    def refresh(self) -> None:
        """Reload trashed notes from NoteService."""
        for child in self._listbox.get_children():
            self._listbox.remove(child)
        self._row_notes.clear()

        trashed = self._service.trashed()
        if not trashed:
            empty = Gtk.Label(label="Trash is empty. Deleted notes stay here for 30 days.")
            empty.set_margin_top(36)
            empty.set_margin_bottom(36)
            empty.set_margin_start(16)
            empty.set_margin_end(16)
            empty.set_line_wrap(True)
            empty.get_style_context().add_class("dim-label")
            self._listbox.add(empty)
        else:
            for note in trashed:
                row = self._build_row(note)
                self._row_notes[row] = note
                self._listbox.add(row)
        self._listbox.show_all()

    def _build_row(self, note: Note) -> Gtk.ListBoxRow:
        row = Gtk.ListBoxRow()
        ebox = Gtk.EventBox()
        ebox.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        box.set_margin_start(12)
        box.set_margin_end(12)
        box.set_margin_top(8)
        box.set_margin_bottom(8)

        # Coloured dot
        dot = Gtk.Box()
        dot.set_size_request(14, 14)
        dot.set_valign(Gtk.Align.CENTER)
        dot.get_style_context().add_class("color-swatch")
        dot.get_style_context().add_class(f"swatch-{note.color.value}")
        box.pack_start(dot, False, False, 0)

        preview_text = note.content.strip() or "(empty note)"
        masked_text = "●●●●●●●●●●●● (blurred — hover to reveal)"
        title_lbl = Gtk.Label(
            label=masked_text if note.blurred else preview_text,
            xalign=0,
        )
        title_lbl.set_lines(2)
        title_lbl.set_line_wrap(True)
        title_lbl.set_ellipsize(Pango.EllipsizeMode.END)

        if note.blurred:
            ebox.connect("enter-notify-event", lambda *_: title_lbl.set_text(preview_text) or False)
            ebox.connect("leave-notify-event", lambda *_: title_lbl.set_text(masked_text) or False)

        elapsed, remaining = _age_and_remaining(note)
        age_str = "deleted today" if elapsed == 0 else f"deleted {elapsed} day(s) ago"
        rem_str = f"purges in {remaining} day(s)"

        sub_lbl = Gtk.Label(xalign=0)
        if remaining <= 3:
            sub_lbl.set_markup(
                f"{age_str} · <span foreground='#ff6b6b' weight='bold'>EXPIRING SOON: {rem_str}</span>"
            )
        else:
            sub_lbl.set_text(f"{age_str} · {rem_str}")
            sub_lbl.get_style_context().add_class("dim-label")

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        info.pack_start(title_lbl, False, False, 0)
        info.pack_start(sub_lbl, False, False, 0)
        box.pack_start(info, True, True, 0)

        restore_btn = Gtk.Button(label="Restore")
        restore_btn.set_tooltip_text("Restore note to desktop (Enter)")
        restore_btn.connect("clicked", self._on_restore_clicked, note.id)
        box.pack_start(restore_btn, False, False, 0)

        del_btn = Gtk.Button(label="Delete forever")
        del_btn.set_tooltip_text("Permanently delete — cannot be undone (Shift+Delete)")
        del_btn.connect("clicked", self._on_delete_clicked, note.id)
        box.pack_start(del_btn, False, False, 0)

        ebox.add(box)
        row.add(ebox)
        return row

    def _on_row_activated(self, _listbox: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        note = self._row_notes.get(row)
        if note is not None:
            self._restore_note(note.id)

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        row = self._listbox.get_selected_row()
        note = self._row_notes.get(row) if row is not None else None
        if note is None:
            return False
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self._restore_note(note.id)
            return True
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if shift and event.keyval == Gdk.KEY_Delete:
            self._delete_note(note.id)
            return True
        return False

    def _restore_note(self, note_id: str) -> None:
        note = self._service.restore(note_id)
        self._on_restored(note)
        self.refresh()
        if self._on_changed:
            self._on_changed()

    def _delete_note(self, note_id: str) -> None:
        self._service.delete_forever(note_id)
        self.refresh()
        if self._on_changed:
            self._on_changed()

    def _on_restore_clicked(self, _btn: Gtk.Button, note_id: str) -> None:
        self._restore_note(note_id)

    def _on_delete_clicked(self, _btn: Gtk.Button, note_id: str) -> None:
        self._delete_note(note_id)
