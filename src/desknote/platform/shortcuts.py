# SPDX-License-Identifier: GPL-3.0-or-later
"""Xfce global keyboard shortcuts via xfconf-query."""
from __future__ import annotations

import os
import shutil
import subprocess

CHANNEL = "xfce4-keyboard-shortcuts"
COMMANDS = {
    "new": "desknote new",
    "peek": "desknote peek",
}
DEFAULTS = {
    "new": "<Super>n",
    "peek": "<Super><Shift>n",
}


def normalize_accel(accel: str) -> str:
    """Normalize GTK accelerator strings for consistent xfconf matching."""
    return accel.strip().replace("<Control>", "<Primary>").replace("<Ctrl>", "<Primary>")


def _accel_variants(accel: str) -> tuple[str, ...]:
    norm = normalize_accel(accel)
    variants = [norm]
    if "<Primary>" in norm:
        variants.append(norm.replace("<Primary>", "<Control>"))
    return tuple(dict.fromkeys(variants))


def is_xfce_available() -> bool:
    """Return True when running on Xfce (or unset DE) with xfconf-query installed."""
    if shutil.which("xfconf-query") is None:
        return False
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    return not desktop or "xfce" in desktop


def _xfconf(*args: str) -> subprocess.CompletedProcess[str] | None:
    if shutil.which("xfconf-query") is None:
        return None
    return subprocess.run(
        ["xfconf-query", "-c", CHANNEL, *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _list_custom_bindings() -> dict[str, str]:
    """Return {property_path: command} for /commands/custom."""
    res = _xfconf("-p", "/commands/custom", "-l", "-v")
    if res is None or res.returncode != 0:
        return {}
    bindings: dict[str, str] = {}
    for line in res.stdout.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            bindings[parts[0].strip()] = parts[1].strip()
    return bindings


def get_shortcuts() -> dict[str, str]:
    """Return current accelerator strings for 'new' and 'peek' (empty if unbound)."""
    bindings = _list_custom_bindings()
    result = {"new": "", "peek": ""}
    for prop, cmd in bindings.items():
        accel = prop.rsplit("/", 1)[-1]
        for action, target_cmd in COMMANDS.items():
            if cmd == target_cmd:
                result[action] = accel
    return result


def find_conflict(accel: str, ignore_action: str | None = None) -> str | None:
    """Return the existing command claiming accel (or None if free)."""
    if not accel:
        return None
    ignore_cmd = COMMANDS.get(ignore_action or "")
    for variant in _accel_variants(accel):
        for prefix in ("/commands/custom", "/commands/default"):
            res = _xfconf("-p", f"{prefix}/{variant}")
            if res is not None and res.returncode == 0:
                existing = res.stdout.strip()
                if existing and existing != ignore_cmd:
                    return existing
    return None


def is_shortcut_free(accel: str, ignore_action: str | None = None) -> bool:
    """Return True if accel is not claimed by another command in xfconf."""
    if not accel:
        return False
    return find_conflict(accel, ignore_action=ignore_action) is None


def set_shortcut(action: str, accel: str) -> tuple[bool, str]:
    """Bind action ('new' or 'peek') to accel if free. Returns (ok, message)."""
    if action not in COMMANDS:
        return False, f"Unknown action: {action}"
    norm = normalize_accel(accel)
    if not norm:
        return False, "Shortcut cannot be empty"
    conflict = find_conflict(norm, ignore_action=action)
    if conflict is not None:
        return False, f"Shortcut {norm} is already used by '{conflict}'"

    cmd = COMMANDS[action]
    for prop, existing_cmd in _list_custom_bindings().items():
        if existing_cmd == cmd and prop != f"/commands/custom/{norm}":
            _xfconf("-p", prop, "-r")

    res = _xfconf("-p", f"/commands/custom/{norm}", "-n", "-t", "string", "-s", cmd)
    if res is None:
        return False, "xfconf-query not found"
    if res.returncode != 0:
        return False, res.stderr.strip() or "Failed to update xfconf shortcut"
    return True, "Updated"


def ensure_defaults() -> None:
    """Register default shortcuts on first launch without overwriting existing bindings."""
    current = get_shortcuts()
    for action, default_accel in DEFAULTS.items():
        if not current.get(action) and is_shortcut_free(default_accel, ignore_action=action):
            set_shortcut(action, default_accel)
