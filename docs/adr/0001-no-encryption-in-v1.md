# 0001. No encryption in v1; per-note blur instead
- Status: Accepted
- Date: 2026-12-11

## Context
A locked note cannot be read at a glance, and encryption adds passwords, key storage and unlock prompts to an app whose promise is zero friction. Kali users already have full-disk encryption, and the database is mode 600.

## Decision
No encryption in v1. Add a per-note blur toggle (hides text until hover/click) against shoulder-surfing and screen shares. README states notes are unencrypted and not for credentials.

## Consequences
- New `blurred` column and requirement F17.
- Layered design means v2 encryption changes only the `data` layer.
- Blur is cosmetic and must never be described as security.
