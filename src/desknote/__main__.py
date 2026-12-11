# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: `desknote` / `python -m desknote`."""
import sys


def main() -> int:
    from .app import run  # imported lazily so core/data tests never need GTK
    return run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
