---
name: vault-inbox
description: "Capture a raw idea into the inbox of a schema v2 design vault, and triage what is waiting there: propose a type, name, and one-sentence summary for each inbox note, then, after approval, write it as a typed note from the vault's template, merge it into an existing note, or delete it. Use when: someone wants to jot something down for the design vault, the inbox needs its weekly triage, a capture should become a requirement, term, risk, research note, decision, or design, or the inbox has grown. Activates for inbox, capture this, note this down, triage the inbox, process the inbox, turn this into a note, 00-inbox. Not for a legacy vault (it has no inbox) and not for writing a design (axiom-design:design-docs)."
---

# Vault inbox

The inbox, `00-inbox/`, holds raw capture: a thought, a pasted message, a question from a meeting. Nothing there is a finished note, so it needs no summary, status, or owner. Lint checks only that it has `type: inbox`, and its name and links. The rule is that each capture is triaged within a week: it becomes one typed note, joins a note that already exists, or is deleted.

This skill does both halves: it captures, and it triages.

## 1. Find the vault

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"   # add --start "<folder>" when the user names the vault folder
```

It must print `layout: v2`. A legacy vault has no inbox; say so and stop. On exit 3 or 4, offer `axiom-design:vault-init`. Exit 2 means `.teamwork/project.json` has a `vault` entry that cannot be used: show the message, and keep only `name` (and `setting`) there.

`<vault>` is the `vault:` folder that was printed. Read `<skill-dir>/../../assets/vault/managed/_meta/schema.md` once per session.

## 2. Capture

Use this when the user hands you something to keep, and does not ask for triage.

1. **Choose the name.** A slug of two to four words, lowercase, with hyphens, and no date. Names are unique across the vault, so check:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --all
   ```

2. **Write the note** to `<vault>/00-inbox/{slug}.md` from `<skill-dir>/../../assets/vault/managed/_meta/templates/inbox.md`. Replace `{{title}}` with the name and `{{date}}` with today's date.
3. **Put the capture under the heading**, in place of the template's instruction line. Keep the user's words. Do not summarize, tidy, or add to them. When the user says where it came from (a meeting, a person, a link), add one line for that.
4. **Say where it went**, and nothing more. Do not triage unless asked.

One capture is one note. If the user gives several unrelated ideas, make one note for each.

## 3. List what is waiting

The folder is the inbox, not the `type` property. A file dropped into `00-inbox/` by hand, or pasted from another tool, often has no properties at all, and the index would not show it. List the folder:

```bash
ls "<vault>/00-inbox"
```

An empty folder means the inbox is clear: say so and stop. Open each note; most are short. A long one (a pasted guide, a transcript) is still one capture: read its headings first, and split it into rows by idea only when it holds separate ones.

Then read the index of the notes a capture could belong to, without opening them:

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --type requirement,principle,decision,design,risk,change,research,runbook
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --type term
```

## 4. Propose, in batches

For each inbox note, choose one disposition, and show them as a table in batches of about ten. Each row has the inbox note, the disposition, and the reason in a few words.

| Disposition | When | Result |
|---|---|---|
| New note | The capture is one idea that no existing note holds | A typed note (the table below) |
| Join | An existing note already covers it | The capture's content goes into that note, which you name |
| Hand over | It is a term, or a design | The term goes through `axiom-design:lexicon`, the design through `axiom-design:design-docs` |
| Delete | It is noise, a duplicate, or already done | The inbox note is removed |
| Keep | It is not clear enough to classify | It stays in the inbox, with one line on what is missing. If it has no `type: inbox` or `created` property, add them so lint passes |

A capture of several ideas is split: one row per idea.

| The capture is | Type | Folder | Template |
|---|---|---|---|
| A need or constraint on the product | `requirement` (`REQ-nnn`) | `30-requirements/` | `requirement.md` |
| A rule that applies across designs | `principle` | `40-principles/` | `principle.md` |
| A threat to the project | `risk` (`RISK-nnn`) | `10-project/` | `risk.md` |
| Work to do: what should differ, and why | a change (`type: change`) | `55-changes/{slug}/` | (hand over to `axiom-design:change`) |
| Evidence: an interview, a spike, data | `research` | `70-research/` | `research.md` |
| A choice that binds later work | `decision` (`ADR-nnn`) | `60-decisions/` | `decision.md` |
| How to run or support something | `runbook` | `80-operations/` | `runbook.md` |
| A word with two meanings, or a new name | `term` | `20-lexicon/` | (hand over, see above) |
| A proposal to solve a problem | `design` | `50-designs/{slug}/` | (hand over, see above) |

For every "New note" row, also show the proposed name, the one-sentence summary (30 words or fewer, plain words), and the typed links you would set. Link only to notes the index shows. When in doubt between two types, pick the lower-commitment one (`research` before `decision`, `requirement` before `design`) and say why.

Never guess an `owner`, a term's `avoid` words, or a requirement's `quality`. Ask, or leave the property empty.

## 5. Write, after approval

Work only through the rows the engineer approved. For each:

1. **New note.** Use the template from `<skill-dir>/../../assets/vault/managed/_meta/templates/`. Replace `{{title}}` and `{{date}}`.
   - Keep the `status` the template sets: `draft` for most types, `proposed` for `risk` and `decision`. Never set `accepted` or `done`; a person does that.
   - A numbered type takes the next free number from `index --type {type} --all`, and the name is `{ID}-{slug}`. Do not reuse a number.
   - `tags` are only areas listed in `<vault>/_meta/vault.json`, written `area/{name}`.
   - Fill the sections from the capture's own words. Do not add facts it does not hold. What the capture does not say stays as the template's blank, or becomes an open question.
   - Use the vault's lexicon words, and link a term the first time a note uses it.
2. **Join.** Run `axiom-design:vault-impact` on the note first when the content changes its meaning. Touch only the paragraphs that change, write the current state only, and add a row to the design's log when the note is a design or a part.
3. **Hand over.** Start the other skill with the capture as its input. Delete the inbox note only after that skill has written its note.
4. **Delete.** Before removing an inbox note, check that nothing links to it:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" impact "<inbox note>"
   ```

   - **The inbox note is being replaced** (a new note, a join, or a hand over): re-point each link to the note that replaces it.
   - **A plain delete** (noise, a duplicate, or already done) has no replacement. If `impact` finds a link, show the note that holds it and ask the engineer whether to remove the link or keep the inbox note. Never delete a note that something still links to without that answer.

Remove an inbox note only after the note that replaces it exists. Never move an inbox note into another folder: the new note is a new file.

## 6. Check before you report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you created or edited>"
```

Fix every lint error, and every warning on the notes you wrote. `axiom-design:vault-lint` explains each finding.

Then report in this order:

1. How many captures became new notes, joined a note, were handed over, were deleted, and were kept.
2. For each new note: its name, type, and summary.
3. Each capture that stays in the inbox, with what is missing.
4. Any open question, with an owner.

## Files in this skill

- `<skill-dir>/../../assets/vault/managed/_meta/templates/`: the note templates
- `<skill-dir>/../../scripts/vault.py`, `find_vault.py`, `check_md_format.py`: shared with the other `axiom-design` skills
