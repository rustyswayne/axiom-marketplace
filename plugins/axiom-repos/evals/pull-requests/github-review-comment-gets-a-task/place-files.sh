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
schema_commit=$(git rev-parse --short=7 HEAD)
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
panel_commit=$(git rev-parse --short=7 HEAD)
# Commit IDs differ between systems, so the task notes get them here.
set_commit() {
  sed "s/^commit: .*/commit: $2/" "$1" > "$1.new"
  mv "$1.new" "$1"
}
tasks=vault/55-changes/missing-objects/tasks
set_commit "$tasks/missing-objects.t1-report-schema.md" "$schema_commit"
set_commit "$tasks/missing-objects.t2-ui-panel.md" "$panel_commit"
git add vault && git commit -q -m "Design vault: the missing-objects change (#2002)"
