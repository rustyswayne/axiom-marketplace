#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/files/." .
# The vault's own copy of the script comes from the plugin, so that this case never holds an old one.
design="$here/../../../../axiom-design"
mkdir -p vault/_meta/scripts
cp "$design/scripts/vault.py" vault/_meta/scripts/vault.py
cp "$design/assets/vault/managed/_meta/schema.json" vault/_meta/schema.json
export GIT_AUTHOR_NAME="Dana Lee" GIT_AUTHOR_EMAIL="dana.lee@example.com"
export GIT_COMMITTER_NAME="Dana Lee" GIT_COMMITTER_EMAIL="dana.lee@example.com"
export GIT_AUTHOR_DATE="2026-12-08T10:00:00Z" GIT_COMMITTER_DATE="2026-12-08T10:00:00Z"
git init -q -b main
git config user.name "Dana Lee"
git config user.email "dana.lee@example.com"
git remote add origin https://github.com/example/reports-api.git
git add . && git commit -q -m "Reports API"
