# SPDX-License-Identifier: GPL-3.0-or-later
from desknote.core.placement import Rect, clamp_to_area, new_note_position

AREA = Rect(0, 0, 1920, 1080)


def test_offscreen_note_pulled_back():
    x, y = clamp_to_area(3000, -500, 250, 250, AREA)
    assert 0 <= x < 1920 and 0 <= y < 1080


def test_visible_note_untouched():
    assert clamp_to_area(100, 100, 250, 250, AREA) == (100, 100)


def test_new_note_stays_inside():
    x, y = new_note_position(1900, 1070, 250, 250, AREA)
    assert x + 250 <= 1920 and y + 250 <= 1080
