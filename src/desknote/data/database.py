# SPDX-License-Identifier: GPL-3.0-or-later
"""Connection, WAL mode, mode-600 files, numbered migrations (PRAGMA user_version)."""
from __future__ import annotations

import os
import re
import sqlite3
from importlib import resources
from pathlib import Path


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    existed = path.exists()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    if not existed:
        os.chmod(path, 0o600)
    migrate(conn)
    for suffix in ("-wal", "-shm"):  # sidecar files must be private too
        side = Path(str(path) + suffix)
        if side.exists():
            os.chmod(side, 0o600)
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    files = sorted(
        (f for f in resources.files("desknote.data.migrations").iterdir() if re.match(r"\d{3}_.*\.sql$", f.name)),
        key=lambda f: f.name,
    )
    for f in files:
        version = int(f.name[:3])
        if version > current:
            conn.executescript(f.read_text())
            conn.execute(f"PRAGMA user_version={version}")
            conn.commit()
