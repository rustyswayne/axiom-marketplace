---
name: design-docs
description: "Write and revise design documents and architecture decision records (ADRs) in the team's design vault. In a schema v2 vault a design is a short hub note plus part notes and a log, linked to the requirements, principles, and decisions it depends on; in a legacy vault it is one dated document. Use when: creating a design doc or an ADR, documenting a technical approach or an architectural decision, splitting a long design into parts, processing inline review comments (%% ... %%) in a design, changing a design's status, or checking a plan against existing ADRs. Activates for design doc, design document, ADR, architecture decision, write a design, review comments, promote to ADR, supersede a decision."
---

# Design docs

Write designs and decisions in the team's design vault. The vault has one of two layouts, and the layout decides everything else, so find it first.

## 1. Find the vault and its layout

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/find_vault.py" --start "<folder>"   # when the user names the vault folder
```

| Result | Do |
|---|---|
| `layout: v2` | Follow this file |
| `layout: v1` | Read [references/legacy-layout.md](references/legacy-layout.md) and follow it in place of everything below. Do not mix the two layouts |
| Exit 2 | `.teamwork/project.json` has a `vault` entry that cannot be used. Show the message; the fix is to keep only `name` (and `setting`) there |
| Exit 3 or 4 | This workstation has no path to a vault, or the path points at another project's vault or at a legacy vault the repo does not use. Offer `axiom-design:vault-init` |

The rest of this file is for a schema v2 vault. `<vault>` is the `vault:` folder that was printed.

## 2. Read cheaply before you write

1. Read `<skill-dir>/../../assets/vault/managed/_meta/schema.md` once per session. It is the only spec. The lists the scripts enforce (note types, folders, statuses, word budgets) are in `_meta/schema.json` beside it, and `vault.py schema` prints them.
2. Read the index, not the notes:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --type requirement,principle,decision,design
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --type term
   ```

   One line per active note: name, type, status, summary. A term's line also lists the words to avoid. Add `--all` to see closed notes.
3. Open a full note only when its summary shows you need it, and then read its `## TL;DR` first.

Never open a note to learn what it is.

## 3. What to write

| You are writing | Note type | Where | Template |
|---|---|---|---|
| A proposal for solving a problem | `design` (the hub) | `50-designs/{slug}/{slug}.md` | `design.md` |
| One topic of a design, in depth | `part` | `50-designs/{slug}/{slug}.{part-slug}.md` | `part.md` |
| The history of a design | `log` | `50-designs/{slug}/{slug}.log.md` | `log.md` |
| A choice that binds later work | `decision` | `60-decisions/ADR-nnn-{slug}.md` | `decision.md` |

Templates come from this plugin: `<skill-dir>/../../assets/vault/managed/_meta/templates/`. Replace `{{title}}` with the note's name, `{{date}}` with today's date, and `design-slug` with the hub's name.

**Names.** A slug is two to four words, lowercase, with hyphens. No dates in names: `created` holds the date. Names are unique across the vault, so check the index (`--all`) before choosing one.

**Properties every note needs:** `type`, `status`, `summary`, `owner`, `created`, `tags`.

- `summary`: one sentence, 30 words or fewer, plain words. Put it in double quotes when it contains a colon.
- `tags`: only areas listed in `<vault>/_meta/vault.json`, written `area/{name}`.
- Leave `owner` empty when nobody was named. Do not guess a person.

## 4. A new design

1. **Agree the slug and the one-sentence summary** with the engineer before writing.
2. **Create the folder** `50-designs/{slug}/` with the hub and the log. The folder holds only the hub, its parts, and its log.
3. **Write the hub.** It is the map, not the detail: TL;DR (five bullets or fewer), problem, goals and non-goals, the parts table, the Work section, open questions. It stays under 1,500 words. The Work section embeds `design-work.base`, which shows the changes that name the design in `parent`, grouped by epic. Nobody keeps a table of changes by hand; `vault.py "<vault>" work <slug>` prints the same outside Obsidian.
4. **Split out parts.** A section that has its own acceptance criteria, or that one person could own alone, is a part. A part has `parent: "[[{slug}]]"`, its own TL;DR, the design, and acceptance checkboxes, and stays under 3,000 words. List each part in the hub's Parts table.
5. **Propose the typed links** from the index, and show them before writing. These links are what make impact checks work:

   | Property | Put here |
   |---|---|
   | `implements` | The requirements and principles this note satisfies |
   | `depends_on` | Notes this one is only valid alongside |
   | `decided_by` | The decisions it follows |
   | `related` | See also. Carries no impact |

   Link by note name (`"[[REQ-004-fast-search]]"`), never by path. Link only to notes that exist. A need with no requirement note is an open question, or a new `requirement` note the engineer approves.
6. **Use the lexicon.** Use the vault's terms, and none of the words a term lists under `avoid`. Link a term the first time a note uses it.
7. **Add the first log row:** ID `R01`, the date, what was written, why, and who asked.
8. **Check** (section 9).

**A design holds no implementation plan,** in the hub or in a part. Once the design is accepted, the work is changes: each names the design in `parent` and its place in `order`, holds its own tasks, and may group with others toward one goal under an epic. Hand over to `axiom-design:change`.

## 5. Status

Status lives in the `status` property and nowhere else: no status tag, no `**Status:**` line, no status table. A note never moves when its status changes; the views in `90-views/` and the index hide closed notes.

`draft` → `proposed` → `accepted` → `done`, plus `parked`, `dropped`, and `superseded`. The list comes from the schema file, and `uv run "<skill-dir>/../../scripts/vault.py" "<vault>" schema` prints it.

- **To `proposed`:** every open question has an owner.
- **To `accepted`:** check every claim the design relies on against documentation, source, or a quick test, especially platform and API behavior. This step is mandatory. Then settle with the engineer whether the design is one change or several, and whether several share one goal (an epic), because that is cheapest to decide here.
- **Say when it was not read line by line.** A note accepted without a line-by-line review, such as one in a batch, gets `reviewed: partial`. The review queue lists it until someone reads it and sets `full` or removes the property.
- **Breaking items get their own yes.** Before a status change, list each note that supersedes another, or moves, removes, or retires something people see. Say in plain words what changes for them: what they lose, see move, or must redo. Ask for a yes on each one. Notes that only add may be accepted together.
- **Every status change** gets one log row.

## 6. Editing an existing note

1. Run `axiom-design:vault-impact` on the note first when the edit changes its meaning. List what else needs review.
2. Write the current state only. No strikethrough, no "previously". History is a log row: the change, why, and who, with no copy of the old text.
3. Touch only the paragraphs you are changing.
4. If a part's change alters what the design does, update the hub's summary and TL;DR too.

## 7. Inline review comments

A reviewer leaves `%% ... %%` comments in a note (Obsidian hides them in reading view). Find them first: lint warns on every note that still has one. Process them in one pass:

| Marker | Do |
|---|---|
| `%% QUESTION: ... %%` | Answer it in the text. If there is no answer yet, add it to the hub's open questions with an owner |
| `%% REVIEW: ... %%` | Revise the nearest section to address it |
| `%% CODE: ... %%` | Add a conceptual, non-working snippet to the part `{slug}.snippets.md` (create it from `part.md` if needed), under a new `## S{n}` heading, and link it from the sentence: `[[{slug}.snippets#S3\|S3]]` |
| `%% PROMPT: ... %%` | Replace the marker with a fenced `prompt` block under the paragraph. Write a Claude Design planning prompt from the text around the marker: the assignment, what to keep, the elements top to bottom with real example content, the states, the do-not-show list, and the design system by name |

Leave `%% ANSWERED: ... %%` where it is. It marks an answer that a person has not checked yet, not a new comment; lint counts it apart. Remove one only when the person says they checked it. A marker with no type is a `REVIEW`. A marker inside a code fence is code, not a comment. A marker `ACCEPT`, `REJECT`, or `DECISION` is no longer a type: change neither the text nor the status, log the comment like any other, and say it is no longer a marker. Tell the engineer that a status change must be asked for, and for `DECISION` offer the ADR step in section 8. No markers found: say so and change nothing.

**Prompts live in the text** where the comment was, in a fence tagged `prompt`, so the engineer can copy it into Claude Design. Fenced blocks do not count toward the word budget. Do not move prompts to another note. Write what the engineer should paste, and nothing else, inside the fence.

**One log row per comment.** Put the change in Change, the quoted comment and the section it was on in Why, and the reviewer in Who. Quote the comment as written, without its `%%` marks, so lint does not see it as an open comment. When the section was a guess, write `(section inferred)` and confirm it with the engineer.

| Situation | Do |
|---|---|
| No heading above the comment | Infer the section from keywords, mark it `(section inferred)`, and confirm |
| The comment asks for a link to a note that does not exist | Link only notes that exist. Add the need to the hub's open questions |
| A `QUESTION` is answered later | Tick the open question and link its log row: `[[{slug}.log#R07\|R07]]` |
| A `CODE` marker, no snippets part yet | Create `{slug}.snippets.md`, add it to the hub's Parts table, then add `S1` |
| A `PROMPT` marker, the text is too thin to write from | Ask one question, or leave the marker and say what is missing |

Changing a status is not a marker. The engineer asks for it, and the checks in section 5 apply. A decision that binds later work is handled in section 8, not by a marker.

## 8. Decisions (ADRs)

- **Number:** the next free `ADR-nnn`, from `index --type decision --all`.
- **Summary:** "We will X, instead of Y." The body follows `decision.md`: TL;DR, what changes for you (who notices, what they lose or see move, what they must redo, in plain words), context, decision, consequences, options considered.
- **From a design:** when an accepted design makes a choice that binds later work, write the ADR and add it to the design's `decided_by`.
- **Replacing one:** the new ADR lists the old one in `supersedes`, and the old one gets `status: superseded`. Nothing moves and nothing is deleted.
- **Only in the vault:** an ADR is never copied into a repo. The vault is the one place to read it; a copy would drift.

**Conflict check.** Before a plan changes something a decision covers (model choice, shared patterns, dependencies, error handling, interfaces between packages), read the vault's decision index (`index --type decision`). If the plan conflicts with a decision: stop, name the ADR, say what it requires and what the plan does, and ask the engineer to choose between a superseding ADR and a changed plan. Do not go on until they choose.

## 9. Check before you report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you created or edited>"
```

Fix every lint error, and every warning on the notes you wrote. `axiom-design:vault-lint` explains each finding. The formatting rules are in [references/markdown-formatting.md](references/markdown-formatting.md): one line per paragraph, list item, and table row, and US English.

Then report the notes written, the typed links you set, the log rows added, and any open question with its owner.

## Files in this skill

- [references/legacy-layout.md](references/legacy-layout.md): the whole workflow for a legacy vault (`Designs/`, `ADRs/`, dated names). Read it only for `layout: v1`
- [references/markdown-formatting.md](references/markdown-formatting.md): the formatting rules for both layouts
- `<skill-dir>/../../assets/vault/managed/_meta/`: the schema and the note templates
- `<skill-dir>/../../scripts/vault.py`, `find_vault.py`, `check_md_format.py`: shared with the other `axiom-design` skills
