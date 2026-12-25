---
name: vault-lint
description: "Check a design vault (schema v2) against its schema with the bundled script, fix the findings that have one right answer, and list the rest for a person to decide. Covers wrong folders, missing or invalid properties, parts with no parent, links that do not resolve, status kept in tags or body lines, dated or misnamed notes, notes over their size budget, words the lexicon says to avoid, and managed files edited by hand. Use when: after writing or editing vault notes, before a design moves to proposed or accepted, when asked to check or clean up the vault, or after a vault update. Activates for lint vault, check vault, vault errors, validate notes, clean up vault. Not for UX flow traceability (axiom-design:ux-flow-trace-check)."
---

# Vault lint

Run the schema check on a v2 vault, fix what is mechanical, and report what needs a decision.

## Run it

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
```

- When the user names the vault folder, pass it: `find_vault.py --start "<folder>"`.
- `find_vault.py` must report `layout: v2`. A legacy vault has no schema to check against; say so and stop. On exit 3 or 4 (no path to a vault on this workstation, or a path to another project's vault), offer `axiom-design:vault-init`. Exit 2 means `.teamwork/project.json` has a `vault` entry that cannot be used: show the message, and keep only `name` (and `setting`) there.
- **Exit 0:** no errors. Warnings may remain.
- **Exit 1:** errors. Each line names the note and the rule.

Run it after every batch of edits, not once at the end.

## Fix these yourself

Each has one right answer. Show the change in your report.

| Finding | Fix |
|---|---|
| `invalid YAML ... unquoted value needs quotes` | Put the value in double quotes |
| `status tag found` | Remove the `status/...` tag. Keep the `status` property |
| `'**Status:**' line` | Delete the line. Set the `status` property if it is empty |
| `status '...' not in [...]` with a legacy word | Map it: implemented to `done`, abandoned to `dropped`, deferred to `parked`, in review to `proposed` |
| `part has no parent` | Set `parent` to the hub of the part's folder |
| `uses a path; link by note name` | Rewrite the link as `[[note-name]]` |
| `tag '...' is not an area` when it is a typo of a listed area | Correct the tag |
| `verified '...' is not a date` | Write the date as `YYYY-MM-DD`, or empty it when the part was never checked |
| `no whole-number 'order'` on a task | Set `order` from its place in the change's task list |
| `tasks_done is N, but the task notes give M` (or `tasks_total`) | Set it to the count from `vault.py tasks <change>` |
| `is X, but its N change(s) are ..., which gives Y` on an epic | Set the epic's `status` to Y. Nobody sets it by hand; it follows its changes |

## Propose these; a person decides

| Finding | What to bring |
|---|---|
| `missing summary` | A draft of 30 words or fewer, for the owner to confirm |
| `... words (budget N); split into parts` | Which sections could become parts, and why |
| `type '...' belongs in ...` | Whether the type or the folder is wrong. Moving a note is fine: links are by name. When many capabilities, changes, tasks, or release notes report it after an update, the vault has not run its migrate step: use `axiom-design:vault-update`, which moves them all, not a move by hand |
| `-> [[...]] not found`, `body link [[...]] not found` | The closest existing note, or that the target was never written |
| `uses '...'; lexicon says use [[...]]` | The sentence with the lexicon word. Leave quoted text as it is |
| `strikethrough` | A log row for the history, and the note text without it |
| `date in the name`, `a part is named ...`, `the hub is named ...` | The new name, and every note that links to the old one |
| `tag '...' is not an area` for a new topic | Add the area to `_meta/vault.json`, or drop the tag |
| `duplicate note name` | Which of the two to rename |
| `a live ... needs 'owner'` | The owner's name, and the role they stand in for. Never guess a name: ask, or move the note back to `draft` |
| `coverage '...' not in [...]` | `partial` while any part is listed in `unwritten`, else `full` |
| `a change has one ADO story` | Which story the change keeps. A second outcome is a second change |
| `names no part in 'changes'` | On a change stamped before 2.9.0 only. Run `axiom-design:vault-update` and its migrate step, which brings an open change to 2.9.0, where a change may name none. Or name the notes it alters |
| `no outcome in the TL;DR`, `no check in Acceptance` | A one-sentence outcome, or a check that can be run, for the owner to confirm |
| `no Delta heading for [[...]]` | What that part will say after the merge, or that the part should leave `changes` |
| `... tasks are doing` | On a change stamped before 2.11.0 only. Which task is really in progress. The others go back to `todo`, unless one waits on a long run. From 2.11.0 two tasks that do not need each other may both be `doing` |
| `needs [[...]], which is not a task of the same change` | The task of this change that was meant, or that the need should go. A need on another change belongs in the change's `depends_on` |
| `needs T..., whose order is not lower` | Which of the two tasks comes first. Change the `order` of one, or drop the need |
| `is doing, but T..., which it needs, is todo` | Whether the task really started early. Set it back to `todo`, finish the needed task first, or drop a need that is not real |
| `the task table differs from the task notes` | The table that `vault.py tasks <change> --table` prints, with each reason kept after its need. On an open change brought forward by migrate, this is the first table it gets |
| `a done task names its commit` | The commit from `git log` on the change's branch. With none, the task goes back to `doing` |
| `names no origin`, `origin '...' not in [...]` | `plan`, `review`, `found`, or `revision`, and the line of why for an added task |
| `a task's parent is its change` | The change the task belongs to |
| `... tasks share order N` | The order the tasks run in, one number each |
| `becomes closed only through its close` | Set the change back to `in-progress`: `migrate` leaves a closed note at its old stamp. Run `axiom-design:vault-update` and approve its migrate step, which restamps the change to 2.7.0. Then close it with `axiom-design:vault-close` |
| `names the parts it altered` | On a change closed under a schema before 2.9.0 only: the parts its Delta altered |
| `verified ..., before closed_on` | Apply the close to that part with `axiom-design:vault-close` |
| `questions under Close have no answer` | An answer to each question from the change and its PR, for the owner to confirm. "Nothing" is an answer |
| `no release note names it as parent` | Run `vault.py close <change> --release` once the three answers are written |
| `no merged_by`, `no approved_by` | The names from the merged PR. A change with no code sets `closes_by: approval` and needs an approving owner |
| `task(s) still open` | Finish, defer, or drop each open task, and say which |
| `approved by its own author` | Another part owner who can approve. The project decides whether to enable `allowSelfApproval` as an approval policy. |
| `a release note names its change` | The change the release records |
| `'What changes for you' is empty` | Who notices the decision, what they lose or see move, and what they must redo, in plain words, for the owner to confirm. "Nothing" is an answer |
| `'parent' names [[...]], a ...; a change or an epic names its design in 'parent'` | The design the change or epic comes from, or empty for a small fix with none |
| `'epic' names [[...]], a ...; it names an epic note` | The epic meant, or empty. A design is never an epic |
| `its epic [[...]] is under [[...]], but the change is under [[...]]` | Which design the change belongs to. Move it to an epic of that design, or empty `epic`; a second goal may be a second design |
| `shares order N with ... under [[...]]` | Which change keeps the number. A closed change keeps its own, so the open one takes the next free number, and its tasks' short names follow |
| `a release note sits in its change's folder` | Move the release note into its change's folder in `55-changes/`. Moving a note keeps its links |
| `names no repo` | The repo the change merges in, from the names the message lists. Ask; never guess |
| `repo '...' is not in _meta/vault.json` | The name as the settings spell it. A new repo is added to its project's `repos` by the engineer |
| `its pull request is in ..., but its repo '...' is ...` | Which one is wrong: the address in `pr`, or the change's `repo` |
| `project '...' is not in _meta/vault.json` | The project meant, or an empty `projects`, which covers every project |
| `the charter of project '...' ... was not found`, `names no charter` | The charter note's name in that project's `charter`. With no charter yet, one to write |
| `'...' at the top is ignored` | Move the setting into its project's entry, then remove it from the top. Say so first when it is `allowSelfApproval: true`: it applies to no project until it is moved |
| Another `_meta/vault.json:` error on `projects` | What the message names: a missing or repeated name, a repo with no usable address, or one repo listed twice, also under two names. A repo in two projects turns self-approval off for its changes until one entry goes |
| `unprocessed review comment(s)` | Which notes have them. `axiom-design:note-review` answers them |
| `answer(s) to check` | Each answer beside its History or log row. `axiom-design:note-review` removes a marker when the person says they checked it |

**Rules have a start.** Each rule names the schema version that added it, and checks only notes stamped at or after it. A finished note keeps the stamp it finished under, so a newer rule never flags it. Do not restamp a finished note to make a finding appear or go away.

## Do not fix these here

- **`schema ... is newer than this vault.py`:** the vault is ahead of this copy of the plugin. Do not run an update. Tell the engineer to update the plugin (`claude plugin update axiom-design@axiom`) and start a new session.
- **`managed file was edited by hand`, `managed file is missing`, `schema ... run vault-update`:** never edit `_meta/schema.md`, `_meta/schema.json`, `_meta/templates/`, `_meta/scripts/`, or `20-lexicon/universal/`. Use `axiom-design:vault-update`.

## Stale notes

Lint checks each note alone. The stale report checks how notes stand against each other: a status that looks wrong given the notes around it. Run it when asked to tidy the vault, or after a batch of work merges.

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" stale
```

Each line is `note | type | status | check | reason | edited N days ago`. The command changes nothing. The age is when the file last changed on this machine, so a fresh clone or sync resets it: use it to sort, never as the note's history. One line may follow the findings: `N note(s) have no schema stamp`. The notes were made before templates were stamped; propose `axiom-design:vault-update`, whose migrate step stamps them.

| Check | What to propose |
|---|---|
| `agreed in practice` | Set the decision to the status its use shows, usually `accepted` |
| `old template` | Run `axiom-design:vault-update`, which runs `vault.py migrate --dry-run` and applies it after approval |
| `work ended` | The status the reason names as likely: `done` when its work merged, `dropped` when every part closed without shipping |
| `no successor` | Add the replacing note's `supersedes`, or say the note was dropped |
| `no implements` | The requirement or principle the design meets, from the index |
| `uncited decision` | The design that follows it, or that it was never used |
| `unused term` | Drop the term, or the note that should use it |
| `no inbound link` | The hub or note that should link it |

1. Show the findings as one table, grouped by check.
2. Propose a change for each. A person decides. The age is for people only: never propose a review for age alone.
3. Apply only what the person approves. Each status change is one row in the design's log when the note belongs to a design.
4. Run `lint` after.

## Before editing a note

Check what depends on it with `axiom-design:vault-impact` when the fix changes its meaning (a summary, a status, a rename). A formatting fix needs no impact check.

## Report

- The counts before and after (`N notes, E errors, W warnings`).
- Each fix made, by note.
- Each finding left for a person, with your proposal and who owns the note.

Then run the formatting check on every note you changed:

```bash
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each changed note>"
```

## Files in this skill

- `<skill-dir>/../../scripts/vault.py`: `lint` (shared with the other vault skills)
- `<skill-dir>/../../scripts/find_vault.py`: finds the vault
- `<skill-dir>/../../scripts/check_md_format.py`: the Markdown formatting check (shared with `axiom-design:design-docs`)
