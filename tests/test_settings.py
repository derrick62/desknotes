# SPDX-License-Identifier: GPL-3.0-or-later
import os

from desknote.core.models import NoteColor
from desknote.core.settings import MAX_FONT_SIZE, MIN_FONT_SIZE, AppSettings
from desknote.data.settings_store import load_settings, save_settings


def test_settings_clamping():
    s = AppSettings(theme_style="bogus", default_color="blue", font_family="invalid", font_size=99, blur_reveal_mode="nope")
    assert s.theme_style == "paper"
    assert s.default_color == NoteColor.BLUE
    assert s.font_family == "sans"
    assert s.font_size == MAX_FONT_SIZE
    assert s.blur_reveal_mode == "hover"

    s2 = AppSettings(theme_style="glass", font_size=2)
    assert s2.theme_style == "glass"
    assert s2.font_size == MIN_FONT_SIZE


def test_settings_round_trip_and_mode_600(tmp_path):
    p = tmp_path / "settings.json"
    orig = AppSettings(
        theme_style="classic",
        default_color=NoteColor.GREEN,
        font_family="mono",
        font_size=13.0,
        blur_reveal_mode="click",
    )
    save_settings(p, orig)
    assert (os.stat(p).st_mode & 0o777) == 0o600
    loaded = load_settings(p)
    assert loaded == orig
