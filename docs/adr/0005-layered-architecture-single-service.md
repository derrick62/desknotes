# 0005. Layered architecture with one NoteService
- Status: Accepted
- Date: 2026-12-11

## Decision
Layers `core`, `data`, `platform`, `ui`, wired by `app.py`; every path to a note goes through `NoteService`; layer import rules are tested.

## Consequences
Business rules run without a display; storage (and later encryption) is swappable; UI stays thin.
