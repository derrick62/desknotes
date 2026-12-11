# SPDX-License-Identifier: GPL-3.0-or-later
"""Daily backups (keep last 7), mode 600, via the SQLite online backup API.

TODO: backup_if_due(conn, backups_dir, today) -> Path | None; prune to 7 files.
"""
