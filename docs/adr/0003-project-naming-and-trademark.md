# 0003. Project name and the Kali trademark
- Status: Accepted (final name open)
- Date: 2026-12-11

## Context
OffSec's trademark policy aims to prevent confusion with Kali Linux/OffSec, prohibits its marks in domain names, and requires written permission outside its scope. "kali-stickies" would look official. Source: https://www.kali.org/docs/policy/trademark/

## Decision
Use an independent name. Placeholder: `desknote` (alternative: `tack`). Describe the app as "built for Kali Linux™" with the attribution in `NOTICE.md`. Before choosing, search apt and GitHub for collisions.

## Consequences
Package, command, paths and desktop entry use the new name; `scripts/rename-project.sh` swaps the placeholder. Asking OffSec for guidance remains an option.
