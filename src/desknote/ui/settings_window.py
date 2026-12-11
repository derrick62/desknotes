# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings window (system theme): 440px single page, immediate apply, no Save button."""
from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from ..core.models import NoteColor  # noqa: E402
from ..core.settings import MAX_FONT_SIZE, MIN_FONT_SIZE, AppSettings  # noqa: E402
from .note_window import _apply_provider_recursive, _note_css_provider  # noqa: E402


def _accel_from_event(event: Gdk.EventKey) -> str | None:
    if event.keyval in (
        Gdk.KEY_Shift_L, Gdk.KEY_Shift_R,
        Gdk.KEY_Control_L, Gdk.KEY_Control_R,
        Gdk.KEY_Alt_L, Gdk.KEY_Alt_R,
        Gdk.KEY_Super_L, Gdk.KEY_Super_R,
        Gdk.KEY_Meta_L, Gdk.KEY_Meta_R,
    ):
        return None
    mods = event.state & Gtk.accelerator_get_default_mod_mask()
    name = Gtk.accelerator_name(event.keyval, mods)
    return name or None


class SettingsWindow(Gtk.Window):
    """Single-page settings window with immediate apply."""

    def __init__(
        self,
        settings: AppSettings,
        on_settings_changed: Callable[[AppSettings], None],
        get_shortcuts: Callable[[], dict[str, str]],
        set_shortcut: Callable[[str, str], tuple[bool, str]],
        get_autostart: Callable[[], bool],
        set_autostart: Callable[[bool], None],
        xfce_shortcuts_supported: bool = True,
    ):
        super().__init__(title="Desknote — Settings")
        self._settings = settings
        self._on_settings_changed = on_settings_changed
        self._get_shortcuts = get_shortcuts
        self._set_shortcut = set_shortcut
        self._get_autostart = get_autostart
        self._set_autostart = set_autostart
        self._xfce_supported = xfce_shortcuts_supported
        self._capturing: str | None = None
        self._syncing = False

        self.set_default_size(440, -1)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("delete-event", lambda w, _e: w.hide() or True)
        self.connect("key-press-event", self._on_key_press)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_start(18)
        root.set_margin_end(18)
        root.set_margin_top(16)
        root.set_margin_bottom(16)
        self.add(root)

        self._build_shortcuts_group(root)
        self._build_appearance_group(root)
        self._build_blur_group(root)
        self._build_startup_group(root)
        self._build_about_group(root)

        self.refresh()

    def _section_label(self, text: str) -> Gtk.Label:
        lbl = Gtk.Label(xalign=0)
        lbl.set_markup(f"<b>{text}</b>")
        return lbl

    def _build_shortcuts_group(self, root: Gtk.Box) -> None:
        root.pack_start(self._section_label("Shortcuts"), False, False, 0)
        grid = Gtk.Grid(column_spacing=12, row_spacing=8)

        grid.attach(Gtk.Label(label="New note:", xalign=0), 0, 0, 1, 1)
        self._new_btn = Gtk.Button(label="")
        self._new_btn.set_hexpand(True)
        self._new_btn.connect("clicked", lambda *_: self._start_capture("new"))
        grid.attach(self._new_btn, 1, 0, 1, 1)

        grid.attach(Gtk.Label(label="Bring forward:", xalign=0), 0, 1, 1, 1)
        self._peek_btn = Gtk.Button(label="")
        self._peek_btn.set_hexpand(True)
        self._peek_btn.connect("clicked", lambda *_: self._start_capture("peek"))
        grid.attach(self._peek_btn, 1, 1, 1, 1)

        self._shortcut_status = Gtk.Label(label="", xalign=0)
        self._shortcut_status.set_line_wrap(True)
        grid.attach(self._shortcut_status, 0, 2, 2, 1)
        root.pack_start(grid, False, False, 0)

    def _build_appearance_group(self, root: Gtk.Box) -> None:
        root.pack_start(self._section_label("Appearance"), False, False, 0)
        grid = Gtk.Grid(column_spacing=12, row_spacing=8)

        # Note style (Paper vs Classic vs Glass)
        grid.attach(Gtk.Label(label="Note style:", xalign=0), 0, 0, 1, 1)
        style_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._paper_radio = Gtk.RadioButton.new_with_label_from_widget(None, "Paper")
        self._classic_radio = Gtk.RadioButton.new_with_label_from_widget(self._paper_radio, "Classic")
        self._glass_radio = Gtk.RadioButton.new_with_label_from_widget(self._paper_radio, "Glass")
        self._paper_radio.set_tooltip_text("Warm paper colours, auto-hiding controls, bar-mask blur")
        self._classic_radio.set_tooltip_text("Classic pastels, always-visible controls, soft text blur")
        self._glass_radio.set_tooltip_text("Translucent tinted glass with specular highlight (requires compositing)")
        self._paper_radio.connect("toggled", self._on_style_toggled)
        self._classic_radio.connect("toggled", self._on_style_toggled)
        self._glass_radio.connect("toggled", self._on_style_toggled)
        style_box.pack_start(self._paper_radio, False, False, 0)
        style_box.pack_start(self._classic_radio, False, False, 0)
        style_box.pack_start(self._glass_radio, False, False, 0)
        grid.attach(style_box, 1, 0, 1, 1)

        # Default colour swatches
        grid.attach(Gtk.Label(label="Default colour:", xalign=0), 0, 1, 1, 1)
        swatches = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._color_btns: dict[NoteColor, Gtk.Button] = {}
        for c in NoteColor:
            b = Gtk.Button()
            b.set_tooltip_text(c.value.capitalize())
            b.get_accessible().set_name(c.value.capitalize())
            b.get_style_context().add_class("color-swatch")
            b.get_style_context().add_class(f"swatch-{c.value}")
            b.connect("clicked", self._on_default_color, c)
            swatches.pack_start(b, False, False, 0)
            self._color_btns[c] = b
        grid.attach(swatches, 1, 1, 1, 1)

        # Font family
        grid.attach(Gtk.Label(label="Font:", xalign=0), 0, 2, 1, 1)
        font_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._sans_radio = Gtk.RadioButton.new_with_label_from_widget(None, "Sans")
        self._mono_radio = Gtk.RadioButton.new_with_label_from_widget(self._sans_radio, "Mono")
        self._sans_radio.connect("toggled", self._on_font_toggled)
        font_box.pack_start(self._sans_radio, False, False, 0)
        font_box.pack_start(self._mono_radio, False, False, 0)
        grid.attach(font_box, 1, 2, 1, 1)

        # Text size
        grid.attach(Gtk.Label(label="Text size (pt):", xalign=0), 0, 3, 1, 1)
        adj = Gtk.Adjustment(value=self._settings.font_size, lower=MIN_FONT_SIZE, upper=MAX_FONT_SIZE, step_increment=0.5)
        self._size_spin = Gtk.SpinButton(adjustment=adj, digits=1)
        self._size_spin.connect("value-changed", self._on_size_changed)
        grid.attach(self._size_spin, 1, 3, 1, 1)
        root.pack_start(grid, False, False, 0)

        # Live preview note
        self._preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._preview_box.get_style_context().add_class("desknote-note")
        self._preview_box.get_style_context().add_class("composited")
        self._preview_lbl = Gtk.Label(
            label="Preview: check nmap results on 10.0.0.5",
            xalign=0,
        )
        self._preview_lbl.set_margin_start(12)
        self._preview_lbl.set_margin_end(12)
        self._preview_lbl.set_margin_top(8)
        self._preview_lbl.set_margin_bottom(8)
        self._preview_lbl.get_style_context().add_class("note-rollup-label")
        self._preview_box.add(self._preview_lbl)
        self._preview_font_provider = Gtk.CssProvider()
        _apply_provider_recursive(self._preview_box, _note_css_provider())
        _apply_provider_recursive(self._preview_box, self._preview_font_provider)
        root.pack_start(self._preview_box, False, False, 0)

    def _build_blur_group(self, root: Gtk.Box) -> None:
        root.pack_start(self._section_label("Blur"), False, False, 0)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self._blur_hover = Gtk.RadioButton.new_with_label_from_widget(None, "Reveal on hover (300 ms)")
        self._blur_click = Gtk.RadioButton.new_with_label_from_widget(self._blur_hover, "Reveal on click only")
        self._blur_hover.connect("toggled", self._on_blur_mode_toggled)
        box.pack_start(self._blur_hover, False, False, 0)
        box.pack_start(self._blur_click, False, False, 0)
        root.pack_start(box, False, False, 0)

    def _build_startup_group(self, root: Gtk.Box) -> None:
        root.pack_start(self._section_label("Startup"), False, False, 0)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.pack_start(Gtk.Label(label="Start automatically at login", xalign=0), True, True, 0)
        self._autostart_sw = Gtk.Switch()
        self._autostart_sw.connect("notify::active", self._on_autostart_switched)
        row.pack_end(self._autostart_sw, False, False, 0)
        root.pack_start(row, False, False, 0)

    def _build_about_group(self, root: Gtk.Box) -> None:
        root.pack_start(self._section_label("About"), False, False, 0)
        about = Gtk.Label(xalign=0)
        about.set_line_wrap(True)
        about.set_markup(
            "Desknote 0.1.0 · GPL-3.0-or-later\n"
            "Maintainer: Derick &lt;derickbwalya50@gmail.com&gt;\n"
            "Notes are stored unencrypted (SQLite mode 600).\n"
            "<span size='small'>Kali Linux™ is a trademark of OffSec.</span>"
        )
        about.get_style_context().add_class("dim-label")
        root.pack_start(about, False, False, 0)

    def refresh(self) -> None:
        """Reload current state into all controls."""
        self._syncing = True
        shortcuts = self._get_shortcuts()
        self._new_btn.set_label(shortcuts.get("new") or "(unbound — click to set)")
        self._peek_btn.set_label(shortcuts.get("peek") or "(unbound — click to set)")
        self._new_btn.set_sensitive(self._xfce_supported)
        self._peek_btn.set_sensitive(self._xfce_supported)
        if not self._xfce_supported:
            self._shortcut_status.set_text(
                "Global shortcuts auto-configure on Xfce; on this desktop, bind "
                "'desknote new' and 'desknote peek' in your system shortcut settings."
            )
            self._shortcut_status.get_style_context().add_class("dim-label")
        else:
            self._shortcut_status.set_text("")
            self._shortcut_status.get_style_context().remove_class("dim-label")
        self._autostart_sw.set_active(self._get_autostart())
        self._paper_radio.set_active(self._settings.theme_style == "paper")
        self._classic_radio.set_active(self._settings.theme_style == "classic")
        self._glass_radio.set_active(self._settings.theme_style == "glass")
        self._sans_radio.set_active(self._settings.font_family == "sans")
        self._mono_radio.set_active(self._settings.font_family == "mono")
        self._size_spin.set_value(self._settings.font_size)
        self._blur_hover.set_active(self._settings.blur_reveal_mode == "hover")
        self._blur_click.set_active(self._settings.blur_reveal_mode == "click")
        self._update_preview()
        self._syncing = False

    def _update_preview(self) -> None:
        ctx = self._preview_box.get_style_context()
        ctx.remove_class("style-paper")
        ctx.remove_class("style-classic")
        ctx.remove_class("style-glass")
        ctx.add_class(f"style-{self._settings.theme_style}")
        for c in NoteColor:
            ctx.remove_class(f"note-{c.value}")
        ctx.add_class(f"note-{self._settings.default_color.value}")
        ctx.remove_class("font-sans")
        ctx.remove_class("font-mono")
        ctx.add_class(f"font-{self._settings.font_family}")
        self._preview_font_provider.load_from_data(
            f".desknote-note .note-rollup-label {{ font-size: {self._settings.font_size:.1f}pt; }}".encode()
        )
        for c, btn in self._color_btns.items():
            btn.set_label("✓" if c == self._settings.default_color else "")
            bctx = btn.get_style_context()
            if c == self._settings.default_color:
                bctx.add_class("swatch-active")
            else:
                bctx.remove_class("swatch-active")

    def _emit_settings(self) -> None:
        if self._syncing:
            return
        self._update_preview()
        self._on_settings_changed(self._settings)

    def _start_capture(self, action: str) -> None:
        self._capturing = action
        btn = self._new_btn if action == "new" else self._peek_btn
        btn.set_label("Press a key combination… (Esc to cancel)")
        self._shortcut_status.set_text("")

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if self._capturing is not None:
            if event.keyval == Gdk.KEY_Escape:
                self._capturing = None
                self.refresh()
                return True
            accel = _accel_from_event(event)
            if accel is None:
                return True
            action = self._capturing
            self._capturing = None
            ok, msg = self._set_shortcut(action, accel)
            self.refresh()
            if not ok:
                self._shortcut_status.set_markup(f"<span foreground='#ff6b6b'>{msg}</span>")
            else:
                self._shortcut_status.set_text(f"Updated {action} shortcut to {accel}.")
            return True
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def _on_style_toggled(self, btn: Gtk.RadioButton) -> None:
        if not btn.get_active():
            return
        if self._paper_radio.get_active():
            self._settings.theme_style = "paper"
        elif self._classic_radio.get_active():
            self._settings.theme_style = "classic"
        else:
            self._settings.theme_style = "glass"
        self._emit_settings()

    def _on_default_color(self, _btn: Gtk.Button, color: NoteColor) -> None:
        self._settings.default_color = color
        self._emit_settings()

    def _on_font_toggled(self, _btn: Gtk.RadioButton) -> None:
        self._settings.font_family = "sans" if self._sans_radio.get_active() else "mono"
        self._emit_settings()

    def _on_size_changed(self, spin: Gtk.SpinButton) -> None:
        self._settings.font_size = round(spin.get_value(), 1)
        self._emit_settings()

    def _on_blur_mode_toggled(self, _btn: Gtk.RadioButton) -> None:
        self._settings.blur_reveal_mode = "hover" if self._blur_hover.get_active() else "click"
        self._emit_settings()

    def _on_autostart_switched(self, sw: Gtk.Switch, _pspec) -> None:
        if not self._syncing:
            self._set_autostart(sw.get_active())
