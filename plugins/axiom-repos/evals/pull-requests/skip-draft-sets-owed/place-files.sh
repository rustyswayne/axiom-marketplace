#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
export GIT_AUTHOR_NAME="Dana Lee" GIT_AUTHOR_EMAIL="dana.lee@example.com"
export GIT_COMMITTER_NAME="Dana Lee" GIT_COMMITTER_EMAIL="dana.lee@example.com"
export GIT_AUTHOR_DATE="2026-12-08T10:00:00Z" GIT_COMMITTER_DATE="2026-12-08T10:00:00Z"
git init -q -b main
git config user.name "Dana Lee"
git config user.email "dana.lee@example.com"
git add .teamwork && git commit -q -m "Teamwork settings"
git checkout -q -b 2002-missing-objects
mkdir -p src
cat > src/report.py <<'PY'
def missing_objects(report):
    return report.get("missing", [])
PY
cat > src/test_report.py <<'PY'
from report import missing_objects

def test_report_lists_missing_objects():
    assert missing_objects({"missing": ["a"]}) == ["a"]
PY
git add src && git commit -q -m "Report lists missing objects (#2002)"
cat > src/panel.py <<'PY'
def panel(items):
    lines = [f"{len(items)} missing"]
    lines += [f"- {name}" for name in items]
    return "\n".join(lines)
PY
cat > src/test_panel.py <<'PY'
from panel import panel

def test_panel_lists_missing_objects():
    assert panel(["a", "b"]) == "2 missing\n- a\n- b"
    assert panel([]) == "0 missing"
PY
git add src && git commit -q -m "Panel lists missing objects with a count, zero included (#2002)"
git add vault && git commit -q -m "Design vault: the missing-objects change (#2002)"
