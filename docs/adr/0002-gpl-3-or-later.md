# 0002. Licence: GPL-3.0-or-later
- Status: Accepted
- Date: 2026-12-11

## Context
Most Kali/Debian tools are GPL. GTK is LGPL, so the stack does not force a choice. MIT would only help if closed-source reuse were a goal, which it is not.

## Decision
GPL-3.0-or-later. Source files carry `SPDX-License-Identifier: GPL-3.0-or-later`.

## Consequences
Forks that redistribute must stay open. Fits Debian packaging expectations (`debian/copyright`).
