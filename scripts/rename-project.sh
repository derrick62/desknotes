#!/usr/bin/env bash
# Usage: scripts/rename-project.sh <newname>   (lowercase letters/digits only, e.g. tack)
set -euo pipefail
new="${1:?usage: $0 <newname>}"; old="desknote"
[[ "$new" =~ ^[a-z][a-z0-9]*$ ]] || { echo "name must match [a-z][a-z0-9]*"; exit 1; }
cd "$(dirname "$0")/.."
grep -rIl --exclude-dir=.git --exclude=rename-project.sh -e "$old" -e "${old^}" . \
  | xargs -r sed -i "s/${old^}/${new^}/g; s/$old/$new/g"
[ -d "src/$old" ] && mv "src/$old" "src/$new"
find . -depth -name "*$old*" -not -path "./.git/*" | while read -r f; do mv "$f" "$(dirname "$f")/$(basename "$f" | sed "s/$old/$new/g")"; done
echo "Renamed to $new. Review with git diff, then run pytest."
