# Vault rules for Claude

1. Read `_meta/schema.md` first. It is the only spec.
2. Find notes cheaply: `uv run _meta/scripts/vault.py . index` prints one line per active note. Add `--all` for closed notes. Open full notes only after that.
3. Before editing a note, run `uv run _meta/scripts/vault.py . impact <note>`. List what else needs review.
4. After writing, run `uv run _meta/scripts/vault.py . lint`. Fix errors.
5. Use words from `20-lexicon/`. Follow the principles in `40-principles/`.
6. Link by note name, never by path. Do not move a note when its status changes.
7. A `%% ... %%` comment and a status change go through the skill `axiom-design:note-review`. `vault.py . comments <note>` and `vault.py . gate <note> --to <status>` list what is open and what is checked. A person decides every status.
8. Do not edit `_meta/schema.md`, `_meta/schema.json`, `_meta/templates/`, `_meta/scripts/`, or `20-lexicon/universal/`, or the views listed as managed in the schema's section 9. An update overwrites them. A view of your own gets a new file name.
