---
name: capability
description: "Write and check capability notes in a schema v2 design vault: a capability is a need the product meets, said without how, as a hub and up to five parts (purpose, rules, experience, build, operate) in 45-capabilities/. Start one as a stub from a change, rebuild one from existing notes with its conflicts listed, or check one against the code and set its verified date. Use when: a change needs a capability that is not written, someone asks what a feature does today, old notes should become one current description, or a capability should be checked against the code. Activates for capability, start a capability, stub, rebuild from notes, check against the code, verified, coverage partial, 45-capabilities. Not for updating a part after a merge (that is the close) and not for designs (axiom-design:design-docs)."
---

# Capability

A capability says what the product does today. It is state: it is edited in place, it never finishes, and it holds no proposal. A design or a change says what will change; a capability says what is true now.

## 1. Find the vault, and read the rules

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" schema
```

- It must print `layout: v2`, and the schema must list `capability`. A vault on an older schema needs `axiom-design:vault-update` first: say so and stop.
- On exit 3 or 4, offer `axiom-design:vault-init`. Exit 2: show the message.
- Read `<vault>/_meta/schema.md` once per session.

## 2. The shape

A capability is a folder, `45-capabilities/{name}/`, with a hub named `{name}` and parts named `{name}.{part}`. Each part has the hub as its `parent`.

| Part | Answers | Side | Owner for now |
|---|---|---|---|
| purpose | Who uses it, and what they need to decide | What | Architect, for product |
| rules | What the product promises and decides | What | Architect, for product |
| experience | What a user sees and does | What | Architect, for UX |
| build | How it works inside | How | Engineer |
| operate | How it is released, set up, run, and fixed | How | Engineer, for operations |

- The three "what" parts say nothing about how.
- A capability may add a part. It may not rename the five.
- Statuses: `draft`, `live`, `retired`. A part takes its parent's list. `live` means the owner says "this reads right to me". Only the owner sets it; never set it yourself.
- `owner` holds a name, and may add the role: `Alex (architect, for product)`. A role alone is not an owner. Lint fails a `live` note with no owner. Never guess a name: ask, or leave it empty and the note `draft`.
- `coverage` on the hub is `partial` while any part is not written, and `unwritten` lists those parts. A note may not link to a part that is not written: lint fails the link.
- `verified` on a part is the date it was last checked against the code. Empty means never.
- Write from the templates: `<vault>/_meta/templates/capability.md` for the hub, `part.md` for each part, with `parent` set to the hub.

## 3. Start a stub from a change

Use this when a change, a design, or a request needs a capability that is not written.

1. Choose a name for what the product does, and check it is free: `vault.py "<vault>" index --all`. Names are unique across the vault, so a capability never takes the name of the design or change it came from.
2. Read the change. Take only what it states as **true today**: how the product works now, what users do now. A line the source states as proposed, planned, or "will" is not today: leave it out, even when it is likely to ship.
3. Write the hub, and the parts those statements fill. Each seeded line ends with its source, as `(from [[note-name]])`.
4. List every part with no statements in `unwritten`, and set `coverage: partial`. Do not write an empty part.
5. Show the hub and parts as a draft before writing, and write after approval.

## 4. Rebuild from notes

Use this when old notes (designs, runbooks, research) should become one current description.

1. List the notes the engineer names, or find them with `vault.py index` and `vault.py brief --level 1`. Open only those that matter.
2. Take the statements about today, as in step 3. Each line names its source.
3. When two notes disagree, do not choose. Write the question into one extra part, `{name}.unsettled`: the question, what each note says, and who can settle it. The part should empty, then be deleted.
4. Write all five parts that have statements; list the rest in `unwritten`.
5. Show the draft and write after approval.

## 5. Check against the code

Use this when asked to verify a capability, or before a part is set `live`.

1. For each line in a part that cites a test ("Proved by `test_name`"), run the test, scoped to that test only.
2. For each line with no test, check that each file, job, table, or setting it names exists in the repo.
3. When every line passes, set the part's `verified` to today. When one fails, clear `verified`, and list the line and what the code says instead. Do not edit the line to match the code: the owner decides which is wrong.

## 6. Check before you report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you wrote>"
```

Report the notes written, what is still `unwritten`, any `unsettled` question with who can answer it, and any part whose check failed.

## Not this skill's job

- Updating a part after a change merges. That is the close, designed in `vault-v3`, and it ships with change 3.
- Approving a part. The owner sets `live`.

## Files in this skill

- `<skill-dir>/../../scripts/vault.py`: `schema`, `index`, `brief`, `lint`
- `<skill-dir>/../../scripts/find_vault.py`, `check_md_format.py`: shared with the other `axiom-design` skills
- `<skill-dir>/../../assets/vault/managed/_meta/templates/capability.md` and `part.md`: the templates
