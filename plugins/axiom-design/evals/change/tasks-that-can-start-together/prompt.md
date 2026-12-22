---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Plan the tasks for the export-missing-objects change in our design vault, and write the task notes. Three commits: the export query in `api/export_query.py`, the CSV writer in `api/csv_writer.py`, and the endpoint in `api/routes.py` that calls both. Then tell me which tasks can start now. The vault is in vault/.

Input files: vault/
