# SPDX-License-Identifier: GPL-3.0-or-later
from desknote.platform.shortcuts import normalize_accel


def test_normalize_accel():
    assert normalize_accel("<Control>n") == "<Primary>n"
    assert normalize_accel(" <Ctrl><Shift>N ") == "<Primary><Shift>N"
    assert normalize_accel("<Super>n") == "<Super>n"
