# SPDX-License-Identifier: GPL-3.0-or-later
"""Enforces docs/architecture/overview.md import rules."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent / "src" / "desknote"
ALLOWED = {  # layer -> internal layers it may import
    "core": set(), "data": {"core"}, "platform": {"core"}, "ui": {"core"},
}
LAYERS = set(ALLOWED)


def imports(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            yield from ((a.name, 0) for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield (node.module or ""), node.level


def test_layer_rules():
    for layer, allowed in ALLOWED.items():
        for f in (ROOT / layer).rglob("*.py"):
            for mod, level in imports(f):
                top = mod.split(".")[0]
                if level >= 2:  # from ..x import
                    assert top in allowed, f"{f}: {layer} must not import {top}"
                if layer == "core":
                    assert level < 2 and top not in {"gi", "sqlite3"}, f"{f}: core imports {mod}"
                    assert top in sys.stdlib_module_names or level == 1, f"{f}: core must be stdlib only ({mod})"
                if layer != "ui":
                    assert top != "gi", f"{f}: only ui may import GTK"
                if layer != "data":
                    assert top != "sqlite3", f"{f}: only data may touch sqlite3"
