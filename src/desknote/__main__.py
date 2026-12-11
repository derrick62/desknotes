# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: `desknote` / `python -m desknote`."""
import os
import sys


def main() -> int:
    # Ensure X11/XWayland backend on Wayland sessions so window placement and keep-below work
    os.environ.setdefault("GDK_BACKEND", "x11")
    from .app import run  # imported lazily so core/data tests never need GTK

    return run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
