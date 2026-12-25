---
name: note-review
description: "Answer the review comments in any note of a schema v2 design vault, and move a note's status after its checks. Works on requirements, principles, terms, risks, research, runbooks, charters, designs and their parts, and decisions. Records each answer and each status change in one row, and marks every answer until a person has checked it. Use when: a note holds %% ... %% comments, someone asks to answer or process the comments, says an answer is right, or wants to propose, accept, park, drop, or reopen a note. Activates for review comments, answer the comments, process the review, %% QUESTION, %% REVIEW, %% CODE, %% PROMPT, ANSWERED, answers to check, accept this note, propose it, change the status, mark as read in full, reviewed partial. Not for the status of a change, an epic, or a task (axiom-design:change), a release note (axiom-design:vault-close), a capability (axiom-design:capability), or a UX stage (axiom-design:ux-flow), and not for a legacy vault (axiom-design:design-docs)."
---

# Note review

A person comments on a note and decides its status. This skill answers, checks, writes, and records. It never decides a status, and never says for a person that an answer is right.

## 1. Find the vault

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/find_vault.py" --start "<folder>"   # when the user names the vault folder
```

`<vault>` is the `vault:` folder that was printed. On `layout: v1`, stop and use `axiom-design:design-docs`, which has the steps for a legacy vault. On exit 2, show the message. On exit 3 or 4, offer `axiom-design:vault-init`.

When no note is named, run `vault.py "<vault>" lint` as below, and work through the notes with an "unprocessed review comment" warning one at a time.

## 2. Answer the comments

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" comments <note>
```

It prints each open comment with its line and section, the answers still to check, where to record an answer, and a **version** of the note's text. No open comments: say so and change nothing.

1. **Stop on a managed note.** When it prints `managed`, change no file. Say that an update would overwrite the answer, and offer a project term of its own (`axiom-design:lexicon`) or a pull request to the plugin.
2. **Stop on `unclosed`.** Show the line, and ask where the comment ends.
3. **Check what depends on it.** When an answer changes what the note means, run `vault.py "<vault>" impact <note>` first, and list the notes to check in your report.
4. **Work out every edit,** using the table below. Touch only the paragraphs the comments are about.
5. **Check the version again.** Run `comments` once more just before you write. When the version differs, someone saved the note in the meantime: write nothing, say so, and offer to run the pass again. When it is the same, write all the edits to the note in one go.
6. **Record each answer** (section 3), then check (section 5).

| Marker | In a design or its part | In any other note |
|---|---|---|
| `%% QUESTION: ... %%` | Answer it in the text. With no answer yet, add it to the hub's open questions with an owner | Answer it in the text. With no answer, leave the comment where it is, add no row, and say what is missing |
| `%% REVIEW: ... %%` | Revise the nearest section | The same |
| `%% CODE: ... %%` | Add a conceptual, non-working snippet to the part `{slug}.snippets.md` (create it from `part.md` if needed, and list it in the hub's Parts table), under a new `## S{n}` heading, and link it from the sentence: `[[{slug}.snippets#S3\|S3]]` | Add a short fenced example under the paragraph |
| `%% PROMPT: ... %%` | Replace the marker with a fenced `prompt` block under the paragraph | The same |

- **An answer comes from evidence:** the vault, the code, documentation, or what the person said. Never fill a gap with a guess.
- **Remove the comment you answered,** and put `%% ANSWERED: H01 %%` at the end of the paragraph you changed, with the ID of its row. After a fenced block, put it on a line of its own. When a new comment disagrees with an earlier answer, the new marker replaces the old one.
- **A marker with no kind is a `REVIEW`.** So is an old one (`ACCEPT`, `REJECT`, `DECISION`): change neither the text nor the status for it. Record it, and say that it is no longer a marker and that a status change must be asked for. For `DECISION`, offer the ADR step in `axiom-design:design-docs`.
- **A prompt block** holds a Claude Design planning prompt, written from the text around the marker: the assignment, what to keep, the elements top to bottom with real example content, the states, the do-not-show list, and the design system by name. Write only what the person should paste. When the text is too thin to write from, ask one question, or leave the marker and say what is missing.
- **A comment that asks for a link to a note that does not exist:** link only notes that exist. Record the need as an open question in a design, or in your report.
- **No heading above the comment:** infer the section, write `(section inferred)` in the row, and confirm it with the person.

## 3. Record it

`comments` and `gate` both print where the record goes, and the next ID.

| Note | Record |
|---|---|
| A design, or a part of one | The design's log, newest row first |
| A decision that has a `## Decision log` | That section, in the columns it has. Mark the answer with today's date, `%% ANSWERED: 2026-11-19 %%` |
| Every other note | A `## History` section, last in the note, newest row first |

```markdown
## History

| ID | Date | Change | Why | Who |
|---|---|---|---|---|
| H01 | 2026-11-19 | Added a limit of three a month | "What stops many small refunds?" (Rule) | Alex Kim |
```

- Add the section with its first row, never empty.
- One row per answered comment, and one per status change.
- **Change** is one line on what is different now, never the old text. **Why** quotes the comment as written, without its `%%` marks, and names its section. **Who** is the person who commented or decided. When you do not know who, ask, or write `not known`.
- When an open question of a design is answered later, tick it and link its row: `[[{slug}.log#R07\|R07]]`.

**When a person has checked an answer,** remove its marker and nothing else. Only their words count: "the answers look right" covers the ones you showed them. Show each answer beside its row when they ask what is left to check.

## 4. Move the status

A person asks for every move. Run the checks first:

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" gate <note> --to <status>
```

| It prints | Do |
|---|---|
| `error: ... is moved by the skill ...` | Name that skill, and write nothing |
| Another `error:` | Show it, and write nothing |
| `pass` | Nothing |
| `fail` | Change nothing. Say what failed, and offer to fix what you can |
| `ask` | Settle it: read the note, check the facts, and give your reason. A question about what people lose is the person's to answer |

- **A design answers for its parts.** `gate` on a hub counts the open comments and the answers to check in its parts too, and names each part.
- **Going to `draft`, `parked`, or `dropped` has no checks.** Going to `done` has those of `accepted` when the note was never accepted. For `parked` and `dropped`, ask for the reason when none was given.
- **Overruling.** A check marked `may be overruled` can be overruled by a person who says so and gives a reason. Put the check and the reason in the row. The others are mandatory.
- **What people lose gets its own yes.** Say in plain words what they lose, see move, or must redo, and ask for a yes on each. Notes that only add may be moved together. A note that replaces, moves, or removes something is always decided on its own.
- **Read in full, or not.** A note accepted without reading every line gets `reviewed: partial`, and stays in the review queue. When the person did not say, ask once. "Mark it as read in full" sets `reviewed: full`, and gets a row, but is not a status change.
- **A design becoming `accepted`:** settle with the person whether it is one change or several, and whether several share one goal (an epic). It is cheapest to decide here. Then hand over to `axiom-design:change`.
- **A decision that replaces another:** set the old one to `superseded` in the same step, with a row of its own.

`gate` prints the **version** of the note it checked. When the checks are settled, run `gate` once more. When the version differs, someone saved the note in the meantime: write nothing, say so, and check again. When it is the same, write the `status` property, `reviewed` when it applies, and one row with the old and new status, why, and who decided. A note never moves to another folder when its status changes.

## 5. Check before you report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you edited>"
```

Fix every lint error, and every warning on the notes you edited, except `answer(s) to check`: that one is for the person.

Report each comment with what you did, the ones left open and what they need, the answers to check, the status and what was checked, the notes that `impact` listed, and lint's last line.

## Files used

- `<skill-dir>/../../scripts/vault.py`, `find_vault.py`, `check_md_format.py`: shared with the other `axiom-design` skills
- `<vault>/_meta/schema.md`: the note types, statuses, and writing rules
