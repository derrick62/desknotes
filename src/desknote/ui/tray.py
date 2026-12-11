# SPDX-License-Identifier: GPL-3.0-or-later
"""System tray indicator using AyatanaAppIndicator3 (with Gtk.StatusIcon fallback)."""
from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator  # noqa: E402
except (ImportError, ValueError):
    AppIndicator = None  # type: ignore[assignment]


def _menu_item(label: str, shortcut: str | None, cb: Callable[[], None]) -> Gtk.MenuItem:
    item = Gtk.MenuItem()
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
    lbl = Gtk.Label(label=label, xalign=0)
    box.pack_start(lbl, True, True, 0)
    if shortcut:
        sc = Gtk.Label(label=shortcut, xalign=1)
        sc.get_style_context().add_class("dim-label")
        box.pack_end(sc, False, False, 0)
    item.add(box)
    item.connect("activate", lambda _w: cb())
    return item


class TrayIcon:
    """Panel indicator menu: New note, Bring notes forward, Trash (n), Settings…, Quit."""

    def __init__(
        self,
        on_new: Callable[[], None],
        on_peek: Callable[[], None],
        on_trash: Callable[[], None],
        on_settings: Callable[[], None],
        on_quit: Callable[[], None],
    ):
        theme = Gtk.IconTheme.get_default()
        icon_name = "desknote" if theme and theme.has_icon("desknote") else "accessories-text-editor"

        self._menu = Gtk.Menu()
        self._menu.append(_menu_item("New note", "Super+N", on_new))
        self._menu.append(_menu_item("Bring notes forward", "Super+Shift+N", on_peek))
        self._menu.append(Gtk.SeparatorMenuItem())

        self._trash_item = Gtk.MenuItem()
        self._trash_label = Gtk.Label(label="Trash", xalign=0)
        self._trash_item.add(self._trash_label)
        self._trash_item.connect("activate", lambda _w: on_trash())
        self._menu.append(self._trash_item)

        self._menu.append(_menu_item("Settings…", None, on_settings))
        self._menu.append(Gtk.SeparatorMenuItem())
        self._menu.append(_menu_item("Quit", None, on_quit))
        self._menu.show_all()

        self._indicator = None
        self._status_icon = None
        if AppIndicator is not None:
            self._indicator = AppIndicator.Indicator.new(
                "desknote",
                icon_name,
                AppIndicator.IndicatorCategory.APPLICATION_STATUS,
            )
            self._indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
            self._indicator.set_menu(self._menu)
        else:
            self._status_icon = Gtk.StatusIcon()
            self._status_icon.set_from_icon_name(icon_name)
            self._status_icon.set_tooltip_text("Desknote")
            self._status_icon.set_visible(True)
            self._status_icon.connect("popup-menu", self._on_popup)

    def update_trash_count(self, count: int) -> None:
        """Show 'Trash (n)' when count > 0, or 'Trash' when 0."""
        self._trash_label.set_text(f"Trash ({count})" if count > 0 else "Trash")

    def _on_popup(self, _icon: Gtk.StatusIcon, button: int, activate_time: int) -> None:
        self._menu.popup(
            None, None, Gtk.StatusIcon.position_menu, self._status_icon, button, activate_time
        )
