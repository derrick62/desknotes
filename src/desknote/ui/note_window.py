# SPDX-License-Identifier: GPL-3.0-or-later
"""Sticky-note GTK 3 window. Holds no business rules; delegates all mutations to NoteService."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from ..core.autosave import Debouncer  # noqa: E402
from ..core.models import Note, NoteColor  # noqa: E402
from ..core.note_service import NoteService  # noqa: E402
from ..core.settings import AppSettings  # noqa: E402

ROLLED_UP_HEIGHT = 52
DEFAULT_WIDTH = 420
DEFAULT_HEIGHT = 400
MIN_WIDTH = 180
MIN_HEIGHT = 110
EDGE_MARGIN = 7

_NOTE_CSS_PROVIDER: Gtk.CssProvider | None = None


class GLibScheduler:
    """Debouncer scheduler backed by GLib.timeout_add / source_remove."""

    def call_later(self, ms: int, fn: Callable[[], None]) -> int:
        def _once() -> bool:
            fn()
            return False

        return GLib.timeout_add(ms, _once)

    def cancel(self, handle: object) -> None:
        if isinstance(handle, int) and handle > 0:
            GLib.source_remove(handle)


def _animations_enabled() -> bool:
    settings = Gtk.Settings.get_default()
    if settings is None:
        return True
    return bool(settings.get_property("gtk-enable-animations"))


def _note_css_provider() -> Gtk.CssProvider:
    global _NOTE_CSS_PROVIDER
    if _NOTE_CSS_PROVIDER is None:
        _NOTE_CSS_PROVIDER = Gtk.CssProvider()
        _NOTE_CSS_PROVIDER.load_from_path(str(Path(__file__).with_name("style.css")))
    return _NOTE_CSS_PROVIDER


def _apply_provider_recursive(widget: Gtk.Widget, provider: Gtk.StyleProvider) -> None:
    """Attach a scoped CSS provider to note widgets without affecting popovers/menus."""
    widget.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            _apply_provider_recursive(child, provider)


def load_swatch_css() -> None:
    """Load swatch classes globally for popovers/dialogs while keeping note styles isolated."""
    provider = Gtk.CssProvider()
    provider.load_from_data(
        b"""
        .color-swatch { min-width: 24px; min-height: 24px; padding: 0; border-radius: 12px;
                        border: 1px solid rgba(0,0,0,0.22); background-image: none;
                        box-shadow: none; color: #1e1e1e; font-weight: bold; }
        .color-swatch.swatch-active { border: 2px solid #1e1e1e; }
        .swatch-yellow { background-color: #FFF3A3; }
        .swatch-pink   { background-color: #FFC8DD; }
        .swatch-green  { background-color: #C8EFC5; }
        .swatch-blue   { background-color: #C4E0FF; }
        .swatch-purple { background-color: #DCCBFF; }
        .swatch-orange { background-color: #FFD6A5; }
        """
    )
    screen = Gdk.Screen.get_default()
    if screen is not None:
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )


class NoteWindow(Gtk.Window):
    """Borderless desktop sticky-note window isolated from system dark themes."""

    def __init__(
        self,
        note: Note,
        service: NoteService,
        settings: AppSettings,
        on_new: Callable[[], None],
        on_peek: Callable[[], None],
        on_settings: Callable[[], None],
        on_quit: Callable[[], None],
        on_delete: Callable[[str], None],
        on_unpeek: Callable[[], None],
    ):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.note = note
        self._service = service
        self._settings = settings
        self._on_new = on_new
        self._on_peek = on_peek
        self._on_settings = on_settings
        self._on_quit = on_quit
        self._on_delete = on_delete
        self._on_unpeek = on_unpeek
        self._drag_origin: tuple[float, float, int] | None = None
        self._undo_stack: list[tuple[str, int]] = []
        self._redo_stack: list[tuple[str, int]] = []
        self._last_snapshot: tuple[str, int] = (note.content, len(note.content))
        self._undoing = False

        self._peeking = False
        self._hovered = False
        self._menu_open = False
        self._trashing = False
        self._revealed = not note.blurred
        self._syncing = False
        self._composited = False

        self._hide_controls_id: int = 0
        self._reveal_timer_id: int = 0
        self._conceal_timer_id: int = 0

        self._font_provider = Gtk.CssProvider()
        self._save_debouncer = Debouncer(GLibScheduler(), self._save_content)
        self._geom_debouncer = Debouncer(GLibScheduler(), self._save_geometry, delay_ms=250)

        self._configure_window()
        self._build_ui()
        _apply_provider_recursive(self, _note_css_provider())
        _apply_provider_recursive(self, self._font_provider)

        self.apply_settings(settings)
        self._apply_color(note.color)
        self._apply_blur_state()
        self._apply_rolled_state()
        self._apply_stacking()
        self._apply_geometry()

    def _configure_window(self) -> None:
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.stick()
        self.set_size_request(MIN_WIDTH, ROLLED_UP_HEIGHT if self.note.rolled_up else MIN_HEIGHT)

        screen = self.get_screen()
        if screen is not None and screen.is_composited():
            rgba = screen.get_rgba_visual()
            if rgba is not None:
                self.set_visual(rgba)
                self._composited = True

        ctx = self.get_style_context()
        ctx.add_class("desknote-note")
        if self._composited:
            ctx.add_class("composited")

        self.add_events(
            Gdk.EventMask.ENTER_NOTIFY_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.FOCUS_CHANGE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
        )
        self.connect("focus-in-event", self._on_focus_in)
        self.connect("focus-out-event", self._on_focus_out)
        self.connect("enter-notify-event", self._on_enter)
        self.connect("leave-notify-event", self._on_leave)
        self.connect("motion-notify-event", self._on_window_motion)
        self.connect("button-press-event", self._on_window_press)
        self.connect("configure-event", self._on_configure)
        self.connect("key-press-event", self._on_key_press)
        self.connect("destroy", self._on_destroy)
        self.connect("delete-event", lambda *_: True)

    def _build_ui(self) -> None:
        self._root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._root.get_style_context().add_class("note-paper")
        self.add(self._root)

        # Header strip (24px)
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        header_box.set_size_request(-1, 24)
        header_box.get_style_context().add_class("note-header")

        # Left controls: Colour picker
        self._left_revealer = Gtk.Revealer()
        self._left_revealer.set_transition_type(Gtk.RevealerTransitionType.CROSSFADE)
        self._left_revealer.set_transition_duration(120 if _animations_enabled() else 0)
        left_controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)

        # Colour picker button (filled dot in note's colour)
        color_btn = Gtk.MenuButton()
        color_btn.set_tooltip_text("Colour (Ctrl+1…6)")
        color_btn.get_accessible().set_name("Colour")
        dot = Gtk.Box()
        dot.set_size_request(14, 14)
        dot.set_halign(Gtk.Align.CENTER)
        dot.set_valign(Gtk.Align.CENTER)
        dot.get_style_context().add_class("note-color-dot")
        color_btn.add(dot)
        self._build_color_popover(color_btn)
        left_controls.pack_start(color_btn, False, False, 0)

        self._left_revealer.add(left_controls)
        header_box.pack_start(self._left_revealer, False, False, 0)

        # Drag handle (center)
        self._drag_area = Gtk.EventBox()
        self._drag_area.set_hexpand(True)
        self._drag_area.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
        )
        self._drag_area.connect("button-press-event", self._on_header_press)
        self._drag_area.connect("button-release-event", self._on_header_release)
        header_box.pack_start(self._drag_area, True, True, 0)

        # Always-visible state markers (shown when controls are hidden)
        self._markers_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self._markers_box.set_valign(Gtk.Align.CENTER)
        self._pin_marker = Gtk.Image.new_from_icon_name("view-pin-symbolic", Gtk.IconSize.MENU)
        self._pin_marker.set_pixel_size(12)
        self._pin_marker.set_tooltip_text("Pinned on top")
        self._pin_marker.get_style_context().add_class("state-marker")
        self._pin_marker.set_no_show_all(True)

        self._blur_marker = Gtk.Image.new_from_icon_name("view-conceal-symbolic", Gtk.IconSize.MENU)
        self._blur_marker.set_pixel_size(12)
        self._blur_marker.set_tooltip_text("Blurred")
        self._blur_marker.get_style_context().add_class("state-marker")
        self._blur_marker.set_no_show_all(True)

        self._markers_box.pack_start(self._pin_marker, False, False, 0)
        self._markers_box.pack_start(self._blur_marker, False, False, 0)
        header_box.pack_end(self._markers_box, False, False, 2)

        # Right controls: Pin, Blur, Delete grouped together
        self._right_revealer = Gtk.Revealer()
        self._right_revealer.set_transition_type(Gtk.RevealerTransitionType.CROSSFADE)
        self._right_revealer.set_transition_duration(120 if _animations_enabled() else 0)
        right_controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)

        self._pin_btn = Gtk.ToggleButton()
        self._pin_btn.set_image(Gtk.Image.new_from_icon_name("view-pin-symbolic", Gtk.IconSize.MENU))
        self._pin_btn.set_tooltip_text("Pin on top (Ctrl+P)")
        self._pin_btn.get_accessible().set_name("Pin on top")
        self._pin_btn.set_active(self.note.on_top)
        self._pin_btn.connect("toggled", self._on_pin_toggled)
        right_controls.pack_start(self._pin_btn, False, False, 0)

        self._blur_btn = Gtk.ToggleButton()
        self._blur_icon = Gtk.Image.new_from_icon_name("view-reveal-symbolic", Gtk.IconSize.MENU)
        self._blur_btn.set_image(self._blur_icon)
        self._blur_btn.set_tooltip_text(
            "Hides text from onlookers and screen shares. Not encryption. (Ctrl+B)"
        )
        self._blur_btn.get_accessible().set_name("Blur")
        self._blur_btn.set_active(self.note.blurred)
        self._blur_btn.connect("toggled", self._on_blur_toggled)
        right_controls.pack_start(self._blur_btn, False, False, 0)

        del_btn = Gtk.Button()
        del_btn.set_image(Gtk.Image.new_from_icon_name("edit-delete-symbolic", Gtk.IconSize.MENU))
        del_btn.set_tooltip_text("Delete (Ctrl+W)")
        del_btn.get_accessible().set_name("Delete")
        del_btn.connect("clicked", lambda *_: self._trash_self())
        right_controls.pack_start(del_btn, False, False, 0)

        self._right_revealer.add(right_controls)
        header_box.pack_end(self._right_revealer, False, False, 0)

        self._root.pack_start(header_box, False, False, 0)

        # Rolled-up single-line preview
        self._rollup_label = Gtk.Label(xalign=0)
        self._rollup_label.get_style_context().add_class("note-rollup-label")
        self._rollup_label.set_ellipsize(Pango.EllipsizeMode.END)
        self._rollup_label.set_single_line_mode(True)
        self._rollup_label.set_margin_start(12)
        self._rollup_label.set_margin_end(12)
        self._rollup_label.set_margin_top(4)
        self._rollup_label.set_margin_bottom(4)
        self._rollup_label.set_no_show_all(True)

        # Body: ScrolledWindow + TextView + Placeholder + Blur Mask Overlay
        self._body_overlay = Gtk.Overlay()
        self._body_overlay.set_vexpand(True)

        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroll.set_overlay_scrolling(True)
        self._scroll.set_vexpand(True)

        self._textview = Gtk.TextView()
        self._textview.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self._textview.set_pixels_above_lines(3)
        self._textview.set_pixels_below_lines(3)
        self._textview.set_pixels_inside_wrap(2)
        self._textview.set_left_margin(12)
        self._textview.set_right_margin(12)
        self._textview.set_top_margin(8)
        self._textview.set_bottom_margin(12)
        self._textview.get_style_context().add_class("note-textview")
        self._textview.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self._textview.connect("button-press-event", self._on_body_click)
        self._textview.connect("motion-notify-event", self._on_body_motion)
        self._textview.connect("button-release-event", self._on_body_release)
        self._textview.connect("key-press-event", self._on_body_key_press)

        buf = self._textview.get_buffer()
        self._init_text_tags(buf)
        self._syncing = True
        buf.set_text(self.note.content)
        self._apply_markdown_tags()
        self._syncing = False
        buf.connect("changed", self._on_text_changed)

        self._scroll.add(self._textview)
        self._body_overlay.add(self._scroll)

        self._placeholder = Gtk.Label(label="Type a reminder…", xalign=0, yalign=0)
        self._placeholder.get_style_context().add_class("note-placeholder")
        self._placeholder.set_margin_start(12)
        self._placeholder.set_margin_top(8)
        self._placeholder.set_no_show_all(True)
        self._body_overlay.add_overlay(self._placeholder)
        self._body_overlay.set_overlay_pass_through(self._placeholder, True)

        self._blur_mask = Gtk.DrawingArea()
        self._blur_mask.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self._blur_mask.connect("draw", self._on_draw_blur_mask)
        self._blur_mask.connect("button-press-event", self._on_body_click)
        self._blur_mask.set_no_show_all(True)
        self._body_overlay.add_overlay(self._blur_mask)

        # Wrapper for body or rolled-up label
        self._content_stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._content_stack.set_vexpand(True)
        self._content_stack.pack_start(self._body_overlay, True, True, 0)
        self._content_stack.pack_start(self._rollup_label, False, False, 0)

        # Also support blur mask over rolled-up label
        self._rollup_mask = Gtk.DrawingArea()
        self._rollup_mask.set_size_request(-1, 20)
        self._rollup_mask.connect("draw", self._on_draw_blur_mask)
        self._rollup_mask.set_no_show_all(True)
        self._content_stack.pack_start(self._rollup_mask, False, False, 0)

        self._root.pack_start(self._content_stack, True, True, 0)

        # Bottom bar: non-intrusive + and ⋮ menu (left) and resize grip (right)
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        add_btn = Gtk.Button()
        add_btn.set_image(Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.MENU))
        add_btn.set_tooltip_text("New note (Ctrl+N)")
        add_btn.get_accessible().set_name("New note")
        add_btn.get_style_context().add_class("note-add-fab")
        add_btn.connect("clicked", lambda *_: self._on_new())
        footer.pack_start(add_btn, False, False, 0)

        more_btn = Gtk.MenuButton()
        more_btn.set_image(Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.MENU))
        more_btn.set_tooltip_text("Note menu, formatting, Trash & Settings")
        more_btn.get_accessible().set_name("More actions")
        more_btn.get_style_context().add_class("note-add-fab")
        tools_menu = self._build_tools_menu()
        tools_menu.connect("show", lambda *_: setattr(self, "_menu_open", True))
        tools_menu.connect("deactivate", self._on_menu_deactivated)
        more_btn.set_popup(tools_menu)
        footer.pack_start(more_btn, False, False, 0)

        footer_drag = Gtk.EventBox()
        footer_drag.set_hexpand(True)
        footer_drag.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        footer_drag.connect("button-press-event", self._on_anywhere_drag_press)
        footer.pack_start(footer_drag, True, True, 0)

        grip = Gtk.EventBox()
        grip_area = Gtk.DrawingArea()
        grip_area.set_size_request(18, 18)
        grip_area.connect("draw", self._on_draw_grip)
        grip.add(grip_area)
        grip.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        grip.connect("button-press-event", self._on_resize_press)
        grip.connect("realize", self._on_grip_realize)
        footer.pack_end(grip, False, False, 2)
        self._footer = footer
        self._root.pack_end(footer, False, False, 0)

    def _build_color_popover(self, color_btn: Gtk.MenuButton) -> None:
        self._color_popover = Gtk.Popover.new(color_btn)
        self._color_popover.connect("closed", self._on_popover_closed)
        self._color_popover.connect("key-press-event", self._on_popover_key)
        color_btn.connect("toggled", self._on_popover_toggled)

        grid = Gtk.Grid(column_spacing=8, row_spacing=8)
        grid.set_margin_start(10)
        grid.set_margin_end(10)
        grid.set_margin_top(10)
        grid.set_margin_bottom(10)

        self._swatch_buttons: dict[NoteColor, Gtk.Button] = {}
        for idx, c in enumerate(NoteColor):
            btn = Gtk.Button(label="✓" if c == self.note.color else "")
            btn.set_tooltip_text(f"{c.value.capitalize()} (Ctrl+{idx + 1})")
            btn.get_accessible().set_name(c.value.capitalize())
            ctx = btn.get_style_context()
            ctx.add_class("color-swatch")
            ctx.add_class(f"swatch-{c.value}")
            if c == self.note.color:
                ctx.add_class("swatch-active")
            btn.connect("clicked", self._on_color_selected, c)
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
            self._swatch_buttons[c] = btn

        grid.show_all()
        self._color_popover.add(grid)
        color_btn.set_popover(self._color_popover)

    def apply_settings(self, settings: AppSettings) -> None:
        """Apply global theme style, typography, and blur reveal settings."""
        self._settings = settings
        ctx = self.get_style_context()
        ctx.remove_class("style-paper")
        ctx.remove_class("style-classic")
        ctx.remove_class("style-glass")
        ctx.add_class(f"style-{settings.theme_style}")
        ctx.remove_class("font-sans")
        ctx.remove_class("font-mono")
        ctx.add_class(f"font-{settings.font_family}")
        self._font_provider.load_from_data(
            f".desknote-note .note-textview, .desknote-note .note-rollup-label {{ font-size: {settings.font_size:.1f}pt; }}".encode()
        )
        dur = 120 if _animations_enabled() else 0
        self._left_revealer.set_transition_duration(dur)
        self._right_revealer.set_transition_duration(dur)
        if settings.theme_style == "classic":
            self._set_controls_visible(True)
        elif not self._hovered and not self.has_toplevel_focus() and not self._menu_open:
            self._set_controls_visible(False)
        self._apply_blur_state()

    def _on_grip_realize(self, widget: Gtk.Widget) -> None:
        win = widget.get_window()
        if win is not None:
            win.set_cursor(Gdk.Cursor.new_from_name(widget.get_display(), "se-resize"))

    def _on_draw_grip(self, _widget: Gtk.Widget, cr) -> bool:
        cr.set_source_rgba(0.29, 0.29, 0.29, 0.5)
        cr.set_line_width(1.2)
        for offset in (4, 9, 14):
            cr.move_to(17, offset)
            cr.line_to(offset, 17)
        cr.stroke()
        return False

    def _edge_at(self, x: float, y: float) -> Gdk.WindowEdge | None:
        if self.note.rolled_up:
            return None
        w, h = self.get_size()
        left = x <= EDGE_MARGIN
        right = x >= w - EDGE_MARGIN
        top = y <= EDGE_MARGIN
        bottom = y >= h - EDGE_MARGIN
        if bottom and right:
            return Gdk.WindowEdge.SOUTH_EAST
        if bottom and left:
            return Gdk.WindowEdge.SOUTH_WEST
        if top and right:
            return Gdk.WindowEdge.NORTH_EAST
        if top and left:
            return Gdk.WindowEdge.NORTH_WEST
        if right:
            return Gdk.WindowEdge.EAST
        if left:
            return Gdk.WindowEdge.WEST
        if bottom:
            return Gdk.WindowEdge.SOUTH
        return None

    def _on_window_motion(self, _widget: Gtk.Widget, event: Gdk.EventMotion) -> bool:
        win = self.get_window()
        if win is None:
            return False
        edge = self._edge_at(event.x, event.y)
        cursor_map = {
            Gdk.WindowEdge.EAST: "ew-resize",
            Gdk.WindowEdge.WEST: "ew-resize",
            Gdk.WindowEdge.SOUTH: "ns-resize",
            Gdk.WindowEdge.SOUTH_EAST: "nwse-resize",
            Gdk.WindowEdge.NORTH_WEST: "nwse-resize",
            Gdk.WindowEdge.SOUTH_WEST: "nesw-resize",
            Gdk.WindowEdge.NORTH_EAST: "nesw-resize",
        }
        if edge is not None:
            win.set_cursor(Gdk.Cursor.new_from_name(self.get_display(), cursor_map[edge]))
        else:
            win.set_cursor(None)
        return False

    def _on_window_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 1:
            edge = self._edge_at(event.x, event.y)
            if edge is not None:
                self.begin_resize_drag(
                    edge, event.button, int(event.x_root), int(event.y_root), event.time
                )
                return True
        return False

    def _on_draw_blur_mask(self, widget: Gtk.Widget, cr) -> bool:
        alloc = widget.get_allocation()
        if self._settings.theme_style == "glass":
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.14)
            cr.rectangle(0, 0, alloc.width, alloc.height)
            cr.fill()
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.28)
        else:
            paper_rgb = {
                NoteColor.YELLOW: (1.0, 0.953, 0.639),
                NoteColor.PINK: (1.0, 0.784, 0.867),
                NoteColor.GREEN: (0.784, 0.937, 0.773),
                NoteColor.BLUE: (0.769, 0.878, 1.0),
                NoteColor.PURPLE: (0.863, 0.796, 1.0),
                NoteColor.ORANGE: (1.0, 0.839, 0.647),
            }[self.note.color]
            cr.set_source_rgb(*paper_rgb)
            cr.rectangle(0, 0, alloc.width, alloc.height)
            cr.fill()
            cr.set_source_rgba(0.12, 0.12, 0.12, 0.22)

        y = 12
        idx = 0
        widths = (0.78, 0.62, 0.84, 0.50)
        while y + 10 < alloc.height:
            bar_w = max(24, int((alloc.width - 24) * widths[idx % len(widths)]))
            cr.rectangle(12, y, bar_w, 9)
            cr.fill()
            y += 18
            idx += 1
        return True

    def _update_placeholder(self) -> None:
        buf = self._textview.get_buffer()
        empty = buf.get_char_count() == 0
        concealed = self.note.blurred and not self._revealed
        self._placeholder.set_visible(empty and not concealed and not self.note.rolled_up)

    def _update_markers(self) -> None:
        controls_visible = self._left_revealer.get_reveal_child()
        self._markers_box.set_visible(not controls_visible)
        self._pin_marker.set_visible(self.note.on_top)
        self._blur_marker.set_visible(self.note.blurred)

    def _set_controls_visible(self, visible: bool) -> None:
        if self._hide_controls_id:
            GLib.source_remove(self._hide_controls_id)
            self._hide_controls_id = 0
        self._left_revealer.set_reveal_child(visible)
        self._right_revealer.set_reveal_child(visible)
        self._update_markers()

    def _schedule_hide_controls(self) -> None:
        if self._settings.theme_style == "classic":
            return
        if self._hide_controls_id:
            GLib.source_remove(self._hide_controls_id)

        def _hide() -> bool:
            self._hide_controls_id = 0
            if not self._hovered and not self.has_toplevel_focus() and not self._menu_open:
                self._set_controls_visible(False)
            return False

        self._hide_controls_id = GLib.timeout_add(400, _hide)

    def _apply_geometry(self) -> None:
        self.move(self.note.x, self.note.y)
        height = ROLLED_UP_HEIGHT if self.note.rolled_up else max(MIN_HEIGHT, self.note.height)
        self.resize(max(MIN_WIDTH, self.note.width), height)

    def _apply_color(self, color: NoteColor) -> None:
        ctx = self.get_style_context()
        for c in NoteColor:
            ctx.remove_class(f"note-{c.value}")
        ctx.add_class(f"note-{color.value}")
        for c, btn in self._swatch_buttons.items():
            btn.set_label("✓" if c == color else "")
            bctx = btn.get_style_context()
            if c == color:
                bctx.add_class("swatch-active")
            else:
                bctx.remove_class("swatch-active")
        self._blur_mask.queue_draw()
        self._rollup_mask.queue_draw()

    def _apply_blur_state(self) -> None:
        concealed = self.note.blurred and not self._revealed
        self._blur_icon.set_from_icon_name(
            "view-conceal-symbolic" if self.note.blurred else "view-reveal-symbolic",
            Gtk.IconSize.MENU,
        )
        self._textview.set_editable(not concealed and not self.note.rolled_up)
        ctx = self.get_style_context()
        if self._settings.theme_style == "classic":
            ctx.remove_class("note-concealed")
            if concealed:
                ctx.add_class("note-blurred")
            else:
                ctx.remove_class("note-blurred")
            self._blur_mask.set_visible(False)
            self._rollup_mask.set_visible(False)
            if self.note.rolled_up:
                self._rollup_label.set_visible(True)
        else:
            ctx.remove_class("note-blurred")
            if concealed:
                ctx.add_class("note-concealed")
            else:
                ctx.remove_class("note-concealed")
            self._blur_mask.set_visible(concealed and not self.note.rolled_up)
            self._rollup_mask.set_visible(concealed and self.note.rolled_up)
            if self.note.rolled_up:
                self._rollup_label.set_visible(not concealed)
        self._update_placeholder()
        self._update_markers()

    def _apply_rolled_state(self) -> None:
        rolled = self.note.rolled_up
        self.set_size_request(MIN_WIDTH, ROLLED_UP_HEIGHT if rolled else MIN_HEIGHT)
        self._body_overlay.set_visible(not rolled)
        self._footer.set_visible(not rolled)
        if rolled:
            first_line = (self.note.content.strip().splitlines() or ["(empty)"])[0]
            self._rollup_label.set_text(first_line)
        self._rollup_label.set_visible(rolled and not (self.note.blurred and not self._revealed))
        self._rollup_mask.set_visible(rolled and (self.note.blurred and not self._revealed))
        self._textview.set_editable(not rolled and not (self.note.blurred and not self._revealed))
        self._update_placeholder()

    def _apply_stacking(self) -> None:
        ctx = self.get_style_context()
        self.set_keep_below(False)
        if self.note.on_top:
            ctx.add_class("note-pinned")
            self.set_keep_above(True)
        else:
            ctx.remove_class("note-pinned")
            self.set_keep_above(False)

        if self.has_toplevel_focus():
            ctx.add_class("note-active")
        else:
            ctx.remove_class("note-active")

        if self._peeking:
            ctx.add_class("note-peek")
        else:
            ctx.remove_class("note-peek")
        self._update_markers()

    def set_peek(self, peeking: bool) -> None:
        """Raise note above normal windows during peek without stealing focus."""
        self._peeking = peeking
        self._apply_stacking()
        win = self.get_window()
        if win is not None:
            if peeking:
                win.raise_()
            elif not self.note.on_top:
                win.lower()

    def focus_editor(self) -> None:
        """Bring note forward and place cursor in the text editor."""
        if not self.note.on_top:
            self.set_keep_below(False)
        self.present()
        if self.note.blurred and not self._revealed:
            self._revealed = True
            self._apply_blur_state()
        if not self.note.rolled_up:
            self._textview.grab_focus()

    def animate_move(self, target_x: int, target_y: int) -> None:
        """Slide note back inside work area over 200 ms (or instant if animations off)."""
        start_x, start_y = self.get_position()
        if not _animations_enabled() or (start_x, start_y) == (target_x, target_y):
            self.move(target_x, target_y)
            return
        steps = 10
        step = [0]

        def _tick() -> bool:
            if self._trashing or not self.get_visible():
                return False
            step[0] += 1
            t = step[0] / steps
            ease = 1 - (1 - t) * (1 - t)
            nx = int(start_x + (target_x - start_x) * ease)
            ny = int(start_y + (target_y - start_y) * ease)
            self.move(nx, ny)
            return step[0] < steps

        GLib.timeout_add(20, _tick)

    def flush(self) -> None:
        """Flush any pending autosave or geometry update immediately."""
        self._save_debouncer.flush()
        self._geom_debouncer.flush()

    def _on_menu_deactivated(self, *_args) -> None:
        self._menu_open = False
        if not self._hovered and not self.has_toplevel_focus():
            self._schedule_hide_controls()

    def _on_destroy(self, *_args) -> None:
        if self._hide_controls_id:
            GLib.source_remove(self._hide_controls_id)
            self._hide_controls_id = 0
        self._cancel_blur_timers()
        self._save_debouncer.cancel()
        self._geom_debouncer.cancel()

    def _on_popover_toggled(self, btn: Gtk.ToggleButton) -> None:
        self._menu_open = btn.get_active()
        if self._menu_open:
            self._set_controls_visible(True)

    def _on_popover_closed(self, _popover: Gtk.Popover) -> None:
        self._menu_open = False
        if not self._hovered and not self.has_toplevel_focus():
            self._schedule_hide_controls()

    def _on_popover_key(self, _popover: Gtk.Popover, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self._color_popover.popdown()
            return True
        if Gdk.KEY_1 <= event.keyval <= Gdk.KEY_6:
            idx = event.keyval - Gdk.KEY_1
            colors = list(NoteColor)
            if idx < len(colors):
                self._on_color_selected(self._color_popover, colors[idx])
                return True
        return False

    def _on_header_press(self, widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 3:
            self._show_context_menu(event)
            return True
        if event.button != 1:
            return False
        if event.type == Gdk.EventType._2BUTTON_PRESS:
            self._toggle_rollup()
            return True
        win = widget.get_window()
        if win is not None:
            win.set_cursor(Gdk.Cursor.new_from_name(widget.get_display(), "grabbing"))
        self.begin_move_drag(event.button, int(event.x_root), int(event.y_root), event.time)
        return True

    def _on_header_release(self, widget: Gtk.Widget, _event: Gdk.EventButton) -> bool:
        win = widget.get_window()
        if win is not None:
            win.set_cursor(None)
        return False

    def _build_tools_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()
        items = [
            ("New note (Ctrl+N)", self._on_new),
            ("Bring all forward (Super+Shift+N)", self._on_peek),
            (None, None),
            ("Undo (Ctrl+Z)", self.undo_text),
            ("Redo (Ctrl+Shift+Z)", self.redo_text),
            (None, None),
            ("Bold (Ctrl+Shift+B)", lambda: self._wrap_selection("**")),
            ("Italic (Ctrl+I)", lambda: self._wrap_selection("*")),
            ("Bullet list (Ctrl+Shift+U)", self._toggle_bullet_line),
            ("Checklist item (Ctrl+Shift+L)", self._toggle_checklist_line),
            (None, None),
            ("Settings…", self._on_settings),
            (None, None),
            ("Quit", self._on_quit),
        ]
        for label, cb in items:
            if label is None:
                menu.append(Gtk.SeparatorMenuItem())
            else:
                item = Gtk.MenuItem(label=label)
                if cb is not None:
                    item.connect("activate", lambda _w, fn=cb: fn())
                menu.append(item)
        menu.show_all()
        return menu

    def _init_text_tags(self, buf: Gtk.TextBuffer) -> None:
        buf.create_tag("bold", weight=Pango.Weight.BOLD)
        buf.create_tag("italic", style=Pango.Style.ITALIC)
        buf.create_tag("code", family="monospace", background_rgba=Gdk.RGBA(0, 0, 0, 0.08))
        buf.create_tag("done", strikethrough=True, foreground_rgba=Gdk.RGBA(0.29, 0.29, 0.29, 0.75))

    def _apply_markdown_tags(self) -> None:
        buf = self._textview.get_buffer()
        start, end = buf.get_bounds()
        for name in ("bold", "italic", "code", "done"):
            buf.remove_tag_by_name(name, start, end)
        text = buf.get_text(start, end, True)
        for m in re.finditer(r"\*\*(.+?)\*\*", text):
            buf.apply_tag_by_name("bold", buf.get_iter_at_offset(m.start(1)), buf.get_iter_at_offset(m.end(1)))
        for m in re.finditer(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", text):
            buf.apply_tag_by_name("italic", buf.get_iter_at_offset(m.start(1)), buf.get_iter_at_offset(m.end(1)))
        for m in re.finditer(r"`([^`\n]+)`", text):
            buf.apply_tag_by_name("code", buf.get_iter_at_offset(m.start(1)), buf.get_iter_at_offset(m.end(1)))
        for m in re.finditer(r"(?m)^[ \t]*(?:[-*] )?\[[xX]\] (.+)$", text):
            buf.apply_tag_by_name("done", buf.get_iter_at_offset(m.start(1)), buf.get_iter_at_offset(m.end(1)))

    def _wrap_selection(self, marker: str) -> None:
        buf = self._textview.get_buffer()
        if not buf.get_has_selection():
            buf.insert_at_cursor(marker * 2)
            it = buf.get_iter_at_mark(buf.get_insert())
            it.backward_chars(len(marker))
            buf.place_cursor(it)
            self._textview.grab_focus()
            return
        s, e = buf.get_selection_bounds()
        selected = buf.get_text(s, e, True)
        if selected.startswith(marker) and selected.endswith(marker) and len(selected) >= 2 * len(marker):
            replacement = selected[len(marker):-len(marker)]
        else:
            replacement = f"{marker}{selected}{marker}"
        buf.begin_user_action()
        buf.delete(s, e)
        buf.insert(s, replacement)
        buf.end_user_action()
        self._textview.grab_focus()

    def _toggle_bullet_line(self) -> None:
        buf = self._textview.get_buffer()
        it = buf.get_iter_at_mark(buf.get_insert())
        line_start = buf.get_iter_at_line(it.get_line())
        line_end = line_start.copy()
        if not line_end.ends_line():
            line_end.forward_to_line_end()
        line = buf.get_text(line_start, line_end, True)
        buf.begin_user_action()
        m = re.match(r"^([ \t]*)• (.*)$", line)
        if m:
            new_line = f"{m.group(1)}{m.group(2)}"
        else:
            new_line = f"• {line}"
        buf.delete(line_start, line_end)
        buf.insert(line_start, new_line)
        buf.end_user_action()
        self._textview.grab_focus()

    def _toggle_checklist_line(self) -> None:
        buf = self._textview.get_buffer()
        it = buf.get_iter_at_mark(buf.get_insert())
        line_start = buf.get_iter_at_line(it.get_line())
        line_end = line_start.copy()
        if not line_end.ends_line():
            line_end.forward_to_line_end()
        line = buf.get_text(line_start, line_end, True)
        buf.begin_user_action()
        m = re.match(r"^([ \t]*(?:[-*] )?)\[([ xX])\]( ?)(.*)$", line)
        if m:
            new_state = "x" if m.group(2) == " " else " "
            new_line = f"{m.group(1)}[{new_state}]{m.group(3)}{m.group(4)}"
        else:
            new_line = f"- [ ] {line}"
        buf.delete(line_start, line_end)
        buf.insert(line_start, new_line)
        buf.end_user_action()
        self._textview.grab_focus()

    def _show_context_menu(self, event: Gdk.EventButton) -> None:
        menu = Gtk.Menu()
        self._menu_open = True
        menu.connect("deactivate", self._on_menu_deactivated)

        new_item = Gtk.MenuItem(label="New note (Ctrl+N)")
        new_item.connect("activate", lambda *_: self._on_new())
        menu.append(new_item)

        peek_item = Gtk.MenuItem(label="Bring all forward (Super+Shift+N)")
        peek_item.connect("activate", lambda *_: self._on_peek())
        menu.append(peek_item)

        menu.append(Gtk.SeparatorMenuItem())

        color_item = Gtk.MenuItem(label="Colour")
        sub = Gtk.Menu()
        for idx, c in enumerate(NoteColor):
            ci = Gtk.MenuItem(label=f"{c.value.capitalize()} (Ctrl+{idx + 1})")
            ci.connect("activate", self._on_color_selected, c)
            sub.append(ci)
        color_item.set_submenu(sub)
        menu.append(color_item)

        pin_item = Gtk.CheckMenuItem(label="Pin on top (Ctrl+P)")
        pin_item.set_active(self.note.on_top)
        pin_item.connect("toggled", lambda w: self._pin_btn.set_active(w.get_active()))
        menu.append(pin_item)

        blur_item = Gtk.CheckMenuItem(label="Blur (Ctrl+B)")
        blur_item.set_active(self.note.blurred)
        blur_item.connect("toggled", lambda w: self._blur_btn.set_active(w.get_active()))
        menu.append(blur_item)

        roll_item = Gtk.MenuItem(label="Expand (Ctrl+R)" if self.note.rolled_up else "Roll up (Ctrl+R)")
        roll_item.connect("activate", lambda *_: self._toggle_rollup())
        menu.append(roll_item)

        menu.append(Gtk.SeparatorMenuItem())
        settings_item = Gtk.MenuItem(label="Settings…")
        settings_item.connect("activate", lambda *_: self._on_settings())
        menu.append(settings_item)

        menu.append(Gtk.SeparatorMenuItem())
        del_item = Gtk.MenuItem(label="Delete permanently (Ctrl+W)")
        del_item.connect("activate", lambda *_: self._trash_self())
        menu.append(del_item)

        menu.show_all()
        menu.popup_at_pointer(event)

    def _toggle_rollup(self) -> None:
        self.flush()
        rolled = not self.note.rolled_up
        self.note = self._service.set_flag(self.note.id, rolled_up=rolled)
        self._apply_rolled_state()
        self._apply_geometry()

    def _on_resize_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 1 and not self.note.rolled_up:
            self.begin_resize_drag(
                Gdk.WindowEdge.SOUTH_EAST,
                event.button,
                int(event.x_root),
                int(event.y_root),
                event.time,
            )
            return True
        return False

    def _on_color_selected(self, _widget: Gtk.Widget, color: NoteColor) -> None:
        self.note = self._service.set_color(self.note.id, color)
        self._apply_color(color)
        self._color_popover.popdown()

    def _on_pin_toggled(self, btn: Gtk.ToggleButton) -> None:
        self.note = self._service.set_flag(self.note.id, on_top=btn.get_active())
        self._apply_stacking()

    def _on_blur_toggled(self, btn: Gtk.ToggleButton) -> None:
        blurred = btn.get_active()
        self.note = self._service.set_flag(self.note.id, blurred=blurred)
        self._revealed = not blurred
        self._apply_blur_state()

    def _cancel_blur_timers(self) -> None:
        if self._reveal_timer_id:
            GLib.source_remove(self._reveal_timer_id)
            self._reveal_timer_id = 0
        if self._conceal_timer_id:
            GLib.source_remove(self._conceal_timer_id)
            self._conceal_timer_id = 0

    def _on_anywhere_drag_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 1:
            self.begin_move_drag(event.button, int(event.x_root), int(event.y_root), event.time)
            return True
        return False

    def _on_body_click(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if self.note.blurred and not self._revealed:
            self._cancel_blur_timers()
            self._revealed = True
            self._apply_blur_state()
            self._textview.grab_focus()
            return False
        if event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
            # Check if user clicked directly on a [ ] / [x] checkbox token
            bx, by = self._textview.window_to_buffer_coords(
                Gtk.TextWindowType.WIDGET, int(event.x), int(event.y)
            )
            ok, it = self._textview.get_iter_at_location(bx, by)
            if ok:
                buf = self._textview.get_buffer()
                ls = buf.get_iter_at_line(it.get_line())
                le = ls.copy()
                if not le.ends_line():
                    le.forward_to_line_end()
                line = buf.get_text(ls, le, True)
                m = re.match(r"^([ \t]*(?:[-*] )?)\[([ xX])\]", line)
                if m and m.start(2) - 1 <= it.get_line_offset() <= m.end(2) + 1:
                    new_state = "x" if m.group(2) == " " else " "
                    buf.begin_user_action()
                    s_box = buf.get_iter_at_line_offset(it.get_line(), m.start(2))
                    e_box = buf.get_iter_at_line_offset(it.get_line(), m.end(2))
                    buf.delete(s_box, e_box)
                    buf.insert(s_box, new_state)
                    buf.end_user_action()
                    return True
            if not (event.state & Gdk.ModifierType.SHIFT_MASK):
                self._drag_origin = (event.x_root, event.y_root, event.time)
        return False

    def _on_body_motion(self, _widget: Gtk.Widget, event: Gdk.EventMotion) -> bool:
        if (
            self._drag_origin is not None
            and (event.state & Gdk.ModifierType.BUTTON1_MASK)
            and not (event.state & Gdk.ModifierType.SHIFT_MASK)
        ):
            ox, oy, t = self._drag_origin
            if abs(event.x_root - ox) >= 6 or abs(event.y_root - oy) >= 6:
                self._drag_origin = None
                if Gtk.grab_get_current() is self._textview:
                    Gtk.grab_remove(self._textview)
                buf = self._textview.get_buffer()
                buf.place_cursor(buf.get_iter_at_mark(buf.get_insert()))
                self.begin_move_drag(1, int(ox), int(oy), t)
                return True
        return False

    def _on_body_release(self, _widget: Gtk.Widget, _event: Gdk.EventButton) -> bool:
        self._drag_origin = None
        return False

    def _on_body_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if ctrl and shift and event.keyval in (Gdk.KEY_B, Gdk.KEY_b):
            self._wrap_selection("**")
            return True
        if ctrl and not shift and event.keyval in (Gdk.KEY_i, Gdk.KEY_I):
            self._wrap_selection("*")
            return True
        if ctrl and shift and event.keyval in (Gdk.KEY_U, Gdk.KEY_u):
            self._toggle_bullet_line()
            return True
        if ctrl and shift and event.keyval in (Gdk.KEY_L, Gdk.KEY_l):
            self._toggle_checklist_line()
            return True
        if ctrl and event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self._toggle_checklist_line()
            return True
        if not ctrl and event.keyval == Gdk.KEY_space:
            buf = self._textview.get_buffer()
            it = buf.get_iter_at_mark(buf.get_insert())
            ls = buf.get_iter_at_line(it.get_line())
            before = buf.get_text(ls, it, True)
            if re.match(r"^[ \t]*[-*]$", before):
                marker_pos = ls.copy()
                marker_pos.forward_chars(len(before) - 1)
                buf.begin_user_action()
                buf.delete(marker_pos, it)
                buf.insert(marker_pos, "• ")
                buf.end_user_action()
                return True
        if not ctrl and event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            buf = self._textview.get_buffer()
            it = buf.get_iter_at_mark(buf.get_insert())
            ls = buf.get_iter_at_line(it.get_line())
            le = ls.copy()
            if not le.ends_line():
                le.forward_to_line_end()
            line = buf.get_text(ls, le, True)
            m = re.match(r"^([ \t]*(?:[-*] \[[ xX]\] |\[[ xX]\] |• |[-*] ))(.*)$", line)
            if m and it.get_line_offset() == len(line):
                prefix, rest = m.group(1), m.group(2)
                buf.begin_user_action()
                if not rest.strip():
                    buf.delete(ls, le)
                else:
                    next_prefix = re.sub(r"\[[xX]\]", "[ ]", prefix)
                    if next_prefix.lstrip() in ("- ", "* "):
                        next_prefix = re.sub(r"[-*] $", "• ", next_prefix)
                    buf.insert_at_cursor(f"\n{next_prefix}")
                buf.end_user_action()
                return True
        return False

    def _on_enter(self, _widget: Gtk.Widget, _event: Gdk.EventCrossing) -> bool:
        self._hovered = True
        self._set_controls_visible(True)
        if self.note.blurred and not self._revealed and self._settings.blur_reveal_mode == "hover":
            self._cancel_blur_timers()

            def _reveal() -> bool:
                self._reveal_timer_id = 0
                if self._hovered and self.note.blurred:
                    self._revealed = True
                    self._apply_blur_state()
                return False

            self._reveal_timer_id = GLib.timeout_add(300, _reveal)
        return False

    def _on_leave(self, _widget: Gtk.Widget, event: Gdk.EventCrossing) -> bool:
        if event.detail == Gdk.NotifyType.INFERIOR:
            return False
        self._hovered = False
        if not self.has_toplevel_focus() and not self._menu_open:
            self._schedule_hide_controls()
        if self.note.blurred and self._revealed and not self.has_toplevel_focus():
            self._cancel_blur_timers()

            def _conceal() -> bool:
                self._conceal_timer_id = 0
                if not self._hovered and not self.has_toplevel_focus() and self.note.blurred:
                    self._revealed = False
                    self._apply_blur_state()
                return False

            self._conceal_timer_id = GLib.timeout_add(800, _conceal)
        return False

    def _on_focus_in(self, *_args) -> bool:
        self._set_controls_visible(True)
        self._apply_stacking()
        return False

    def _on_focus_out(self, *_args) -> bool:
        self.flush()
        self._cancel_blur_timers()
        if self.note.blurred:
            self._revealed = False
            self._apply_blur_state()
        if not self._hovered and not self._menu_open:
            self._schedule_hide_controls()
        self._apply_stacking()
        return False

    def _apply_snapshot(self, text: str, cursor_offset: int) -> None:
        buf = self._textview.get_buffer()
        self._undoing = True
        buf.set_text(text)
        it = buf.get_iter_at_offset(min(cursor_offset, buf.get_char_count()))
        buf.place_cursor(it)
        self._apply_markdown_tags()
        self._update_placeholder()
        self._undoing = False
        self._last_snapshot = (text, cursor_offset)
        self._save_debouncer.poke()

    def undo_text(self) -> None:
        """Undo last text edit inside this note."""
        if not self._undo_stack:
            return
        self._redo_stack.append(self._last_snapshot)
        text, pos = self._undo_stack.pop()
        self._apply_snapshot(text, pos)

    def redo_text(self) -> None:
        """Redo last undone text edit inside this note."""
        if not self._redo_stack:
            return
        self._undo_stack.append(self._last_snapshot)
        text, pos = self._redo_stack.pop()
        self._apply_snapshot(text, pos)

    def _on_text_changed(self, buf: Gtk.TextBuffer) -> None:
        self._update_placeholder()
        self._apply_markdown_tags()
        if not self._syncing and not self._undoing:
            text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
            pos = buf.get_iter_at_mark(buf.get_insert()).get_offset()
            if text != self._last_snapshot[0]:
                self._undo_stack.append(self._last_snapshot)
                if len(self._undo_stack) > 100:
                    self._undo_stack.pop(0)
                self._redo_stack.clear()
                self._last_snapshot = (text, pos)
            self._save_debouncer.poke()

    def _save_content(self) -> None:
        buf = self._textview.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        if text != self.note.content:
            self.note = self._service.edit(self.note.id, text)

    def _on_configure(self, _widget: Gtk.Widget, _event: Gdk.EventConfigure) -> bool:
        if not self.get_visible():
            return False
        x, y = self.get_position()
        w, h = self.get_size()
        target_h = self.note.height if self.note.rolled_up else h
        if (x, y, w, target_h) != (self.note.x, self.note.y, self.note.width, self.note.height):
            self._geom_debouncer.poke()
        return False

    def _save_geometry(self) -> None:
        if not self.get_visible():
            return
        x, y = self.get_position()
        w, h = self.get_size()
        height = self.note.height if self.note.rolled_up else h
        monitor = ""
        display = self.get_display()
        if display is not None:
            mon = display.get_monitor_at_point(x + w // 2, y + h // 2)
            if mon is not None:
                monitor = mon.get_model() or ""
        if (x, y, w, height, monitor) != (
            self.note.x,
            self.note.y,
            self.note.width,
            self.note.height,
            self.note.monitor,
        ):
            self.note = self._service.move_resize(self.note.id, x, y, w, height, monitor)

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        if event.keyval == Gdk.KEY_Escape and self._peeking:
            self._on_unpeek()
            return True
        if not ctrl:
            return False
        if Gdk.KEY_1 <= event.keyval <= Gdk.KEY_6:
            colors = list(NoteColor)
            idx = event.keyval - Gdk.KEY_1
            if idx < len(colors):
                self._on_color_selected(self, colors[idx])
                return True
        if event.keyval in (Gdk.KEY_n, Gdk.KEY_N):
            self._on_new()
            return True
        if event.keyval in (Gdk.KEY_p, Gdk.KEY_P):
            self._pin_btn.set_active(not self._pin_btn.get_active())
            return True
        if event.keyval in (Gdk.KEY_b, Gdk.KEY_B):
            self._blur_btn.set_active(not self._blur_btn.get_active())
            return True
        if event.keyval in (Gdk.KEY_r, Gdk.KEY_R):
            self._toggle_rollup()
            return True
        if event.keyval in (Gdk.KEY_w, Gdk.KEY_W):
            self._trash_self()
            return True
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if event.keyval in (Gdk.KEY_z, Gdk.KEY_Z):
            if shift:
                self.redo_text()
            else:
                self.undo_text()
            return True
        if event.keyval in (Gdk.KEY_y, Gdk.KEY_Y):
            self.redo_text()
            return True
        return False

    def _trash_self(self) -> None:
        if self._trashing:
            return
        self._trashing = True
        self.flush()
        self._cancel_blur_timers()
        if not _animations_enabled():
            self._on_delete(self.note.id)
            return
        step = [0]

        def _fade() -> bool:
            if not self.get_visible():
                return False
            step[0] += 1
            self.set_opacity(max(0.0, 1.0 - step[0] / 6.0))
            if step[0] >= 6:
                self._on_delete(self.note.id)
                return False
            return True

        GLib.timeout_add(25, _fade)
