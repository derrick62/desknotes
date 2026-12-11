# Security and threat model

## Protected
- Other local users: DB, backups and settings are mode 600 in the user's home.
- Remote access: none. No network calls, no telemetry. Commands travel only over the user's D-Bus session.
- Runs as normal user; Kali's default account has been non-root since 2020.1.

## Mitigated, not protected
- Shoulder-surfing and screen sharing: per-note **blur** toggle hides text until hover/click. Cosmetic only.

## Not protected (documented in README)
- Theft of the database file or disk image: notes are **unencrypted**. Use full-disk encryption.
- Malware or another process running as the same user.
- Credentials: users are told not to store them in notes.

## Future
Encrypted notes in v2 would change only `data` (and a small unlock UX). See ADR 0001.
