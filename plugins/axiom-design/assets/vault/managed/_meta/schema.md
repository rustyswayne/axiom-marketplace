---
schema_version: 2.14.0
---

# Vault schema v2

The one spec for every vault. Skills and `vault.py lint` enforce it. Change it only by a decision (`60-decisions/`) and a version bump.

The scripts read the note types, folders, statuses, and word budgets from `_meta/schema.json`, and `vault.py schema` prints them. This page explains them. A test in the plugin fails when the two disagree.

## 1. Folders = note type

Folders never vary by project. Topics go in tags, not folders. Every vault has every folder below from the start, even while it is empty. `45-capabilities/` and `55-changes/` came with 2.8.0; until then capabilities, changes, and release notes lived in `1-product/`, `2-work/`, and `3-record/`, and `migrate` moves them.

| Folder               | `type`                      | Holds                                                       | Main reader         |
| -------------------- | --------------------------- | ----------------------------------------------------------- | ------------------- |
| `00-inbox/`          | `inbox`                     | Raw capture. Triage weekly.                                 | Anyone              |
| `10-project/`        | `project`, `risk`           | Charter, stakeholders, risks                                | PM, execs           |
| `20-lexicon/`        | `term`                      | One note per word. `universal/` is managed; root is project | Everyone, Claude    |
| `30-requirements/`   | `requirement`               | `REQ-nnn` functional and non-functional needs               | PM, devs, ops       |
| `40-principles/`     | `principle`                 | Cross-cutting rules (UX, eng, visual, comms)                | UX, design, devs    |
| `45-capabilities/{name}/` | `capability`, `part`   | One folder per capability: hub and parts. What the product does today | Everyone, Claude |
| `50-designs/{slug}/` | `design`, `part`, `log`     | One folder per design: hub, parts, log                      | Devs, UX            |
| `55-changes/{slug}/` | `change`, `task`, `release`, `epic` | One folder per change: the change, its tasks in `tasks/`, and its release note, written at the close. An epic has a folder of its own, with no tasks. Flat: a finished change stays where it is | Devs, Claude |
| `60-decisions/`      | `decision`                  | `ADR-nnn` records                                           | Devs, architects    |
| `70-research/`       | `research`                  | Evidence: audits, interviews, spikes, data                  | UX, PM              |
| `80-operations/`     | `runbook`                   | Runbooks, support guides, known issues                      | Ops, support        |
| `90-views/`          | (`.base` files)             | Generated lists. Never hand-written indexes                 | Everyone            |
| `_meta/`             | (none)                      | Schema, config, templates, scripts                          | Claude, maintainers |

No `_archive/`. Files never move when status changes. The views of designs, decisions, requirements, and risks in `90-views/` each have **Active**, **Closed**, and **All** tabs (decisions also has **In force**), and `home.md` at the vault root shows active work only. The lexicon, review-queue, and ux-flow views have their own tabs. Closed means `done`, `dropped`, or `superseded`; for a change or an epic, `closed` or `dropped`; a release note is `recorded`.

## 2. Names

| Kind | Pattern | Example |
|---|---|---|
| Numbered types (`decision`, `requirement`, `risk`) | `{ID}-{slug}` | `ADR-004-vault-location.md` |
| Design hub | `{slug}` (folder of the same name) | `vault-v2/vault-v2.md` |
| Part | `{design-slug}.{part-slug}` | `vault-v2.lexicon.md` |
| Capability hub, and its parts | `{name}` (folder of the same name), `{name}.{part}` | `validate/validate.md`, `validate.rules.md` |
| Change, and its tasks | `{slug}` (folder of the same name), `tasks/{slug}.t{n}-{task-slug}` | `missing-objects/missing-objects.md`, `tasks/missing-objects.t1-report-schema.md` |
| Epic | `{slug}` (folder of the same name) | `report-rework/report-rework.md` |
| Release note | `{change}-release` | `missing-objects-release.md` |
| Log | `{design-slug}.log` | `vault-v2.log.md` |
| UX flow (parts of the design) | `{design-slug}.ux` for the UX hub, `{design-slug}.ux-{n}-{stage}` for a stage note | `vault-v2.ux-3-content.md` |
| Term | the word; context in parentheses if needed | `stage (ux flow).md` |
| Everything else | `{slug}` | `communication-style.md` |

Slugs: lowercase, hyphens, 2–4 words. No dates in names; `created` holds the date. Names are unique vault-wide.

## 3. Properties

Every note except `inbox` and `log`:

```yaml
type: design            # from the table above
status: draft           # see 4
summary: One sentence, max 30 words, plain words. Execs read only this.
owner: "[[stakeholders#Alex]]"
created: 2026-11-19
tags: [area/validation] # areas only; list lives in _meta/vault.json
```

Relationships (wikilinks). These eight link notes, and five of them drive impact analysis:

| Property | Meaning | Impact rule |
|---|---|---|
| `parent` | This part belongs to that hub; a change or an epic names its design | Hub change → review parts; part change → re-check hub summary |
| `depends_on` | This is only valid while that holds | That changes → review this |
| `implements` | This satisfies that requirement or principle | That changes → review this |
| `decided_by` | This follows that decision | That changes → review this |
| `changes` | This change will alter that note: a capability part, a requirement, a principle, or a design part. A change that alters none, such as a spelling fix, leaves it empty | The note lists every open change that names it |
| `epic` | This change is one step toward that epic's goal | None: the epic's status follows its changes |
| `supersedes` | This replaces that | None (history) |
| `related` | See also | None |

Every note except `inbox` also has `schema`, the version of the template it was made from. Its template writes it, and `vault.py migrate` updates it.

Type extras: `coverage` (`full` or `partial`) and `unwritten` (the parts not yet written) on a `capability`, `verified` (the date a part was last checked against the code; empty means never) on a `part`, `id` (numbered types), `kind` and `quality` (`requirement`), `domain` (`principle`), `likelihood` and `impact` (`risk`), `scope`, `context`, `aliases`, and `avoid` (`term`), `ado` (work-item IDs; a change holds one). A `change` adds `parent` (its design, or empty: a small fix has none), `order` (its place among its design's changes, so a person can say `C3`), `epic` (its epic, or empty), `pr`, `blocked`, `closes_by` (`approval` for a change with no code: its tasks need no commit, and the owners of the notes it names approve in the note), and the counts `tasks_done`, `tasks_total`, and `tasks_planned`, which its skill writes. Lint warns when `tasks_done` or `tasks_total` differs from the task notes; `tasks_planned` is fixed when the change becomes `ready`. The close writes `closed_on`, `merged_by`, `approved_by` (the PR's reviewers), and `confirmed_by` (who agreed in a session to a change made after the merge); `close_draft` is `owed` when a PR opened with no draft close. An `epic` names its design in `parent`, and lists its changes in order in its body. A `release` names its change in `parent`. A `task` adds `order`, `origin` (`plan`, `review`, `found`, or `revision`), `commit`, `built_with` (optional: the model and thinking level that built it, such as `"gpt-6.2-sol, medium"`), and `depends_on` (the tasks of the same change it needs). `legacy: true` marks a note copied from a legacy vault: lint warns, and does not fail, on its missing `summary`, until an owner writes one and removes the property. A `design`, `part`, or `decision` may carry `reviewed` (`full` or `partial`): `partial` marks one accepted without a line-by-line review, and the review queue lists it until someone reads it and removes the property or sets `full`. The parts of a UX flow add `stage`, `stage_name`, `current_stage`, `primary_role`, `approved_by`, and `approved_on`.

**Repo and projects.** A `change` names its `repo`: the one repo it merges in, by its name in `_meta/vault.json`, never a list. Its `pr` is the full address of the pull request. A task has no repo of its own: it uses its change's. A `requirement`, `principle`, `design`, or `decision` may name in `projects` the projects it covers; empty means every project in the vault.

## 4. Status (one place only)

`draft → proposed → accepted → done`, plus `parked`, `dropped`, `superseded`.

A `capability` and its parts have their own list: `draft → live → retired`. A `part` takes the list, and the folder, of its parent. A `live` capability or part needs an `owner`.

A `change` has its own list: `proposed → ready → in-progress → closed`, plus `dropped`.

An `epic` has its own list: `proposed → ready → in-progress → closed`, plus `dropped`. Nobody sets it by hand: it follows the statuses of its changes, and the change skill writes it when one moves.

A `release` has its own list: `recorded`, plus `superseded`.

A `task` has its own list: `todo → doing → done`, plus `deferred` and `dropped`. Each has its own `order`, and a `done` task names its commit. A task names the tasks it needs in `depends_on`, and may start when each of them is `done`, so two tasks that do not need each other may be `doing` together.

Status lives in the `status` property. Not in tags. Not in a `**Status:**` line.

## 5. Layers (write once, read at any depth)

Each note is written so a reader can stop at any depth. Read from the top: the summary first, the parts last.

| Layer | Where | Size | Audience |
|---|---|---|---|
| Summary | `summary` property | ≤ 30 words | Execs, Claude's index |
| TL;DR | `## TL;DR` section, first in body | ≤ 5 bullets | Managers, triage |
| Body | The rest of the note | Type budget (below) | Practitioners |
| Parts | Parts, snippets, research | Own budgets | Deep work |

## 6. Size budgets (body words)

`term` 200 · `requirement` 300 · `principle` 400 · `capability` hub 800 · `decision` 1000 · `design` hub 1500 · `part` 3000 · `research` 2000 · `risk` 200 · `change` hub 1500 · `epic` 500 · `task` 300 · `release` 400 · `runbook` 1500 · `project` 1000 · `log` 5000. Over budget → split into parts. Lint warns. Fenced code blocks are not counted, so a pasted prompt or snippet in a fence does not use the budget. Words under a `## History` heading are not counted either.

## 7. Writing rules

- Current state only. No strikethrough history. History has one place: the `log` of a design, for its hub and its parts, or a `## History` section, last in the note, for every other type. That section is a table, `ID | Date | Change | Why | Who`, with the IDs `H01`, `H02`, and so on, and one row per answered comment.
- Use lexicon words. Lint flags words a term lists in `avoid`.
- Link a term the first time a note uses it.
- A reviewer's `%% ... %%` comment is processed and removed. Lint warns on one still in a note, except in a `log` or `inbox` note and inside code.
- `%% ANSWERED: H01 %%` marks an answer that a person has not checked yet, and names its row in the History section or the log. It is not an open comment: lint counts it apart, as an answer to check. Only the person who checked the answer removes it, or asks for that.
- Link by note name only (`[[note]]`), never by path. No property holds a path. An embed of a `90-views/` file is the one exception, by path or by its file name (`![[change-tasks.base]]`).
- Follow the vault's communication-style principle, if it has one.

## 8. Work

All work is a `change` in `55-changes/`: the tasks that merge as one pull request, each task its own note under `tasks/`, in `order`, naming the tasks it needs. `vault.py tasks <change>` prints where it stands. A change names its design in `parent` and its place among the design's changes in `order`. Changes toward one goal may name an **epic**, a note that lives in `55-changes/` and lists them in order. A design holds no implementation plan, in its hub or in a part.

## 9. Managed and seeded files

| Kind | Files | On `vault-update` |
|---|---|---|
| Managed | `_meta/schema.md`, `_meta/schema.json`, `_meta/templates/`, `_meta/scripts/vault.py`, `20-lexicon/universal/`, the managed views | Overwritten. Do not edit them; send a PR to the plugin |
| Seeded | `CLAUDE.md`, `README.md`, `home.md`, `.obsidian/templates.json`, `_meta/vault.json` | Added when missing. Never overwritten |
| Project | Every other file, including any `.base` file you add to `90-views/` | Never touched |

**Managed views.** These sixteen `.base` files in `90-views/` are managed: `capabilities`, `change-tasks`, `closes-waiting`, `decisions`, `design-work`, `designs`, `epic`, `inbox`, `lexicon`, `partial-capabilities`, `requirements`, `review-queue`, `risks`, `tasks`, `ux-flow`, `work`. The task board is a Kanban tab that needs Obsidian 1.14 or later; it shows open tasks only (to do and doing), and the **By change** and **All** tabs beside it list done tasks too and work in any version. A change made to one is lost on the next update. The view of one change's tasks is embedded in the change note, and shows that change's tasks only. `design-work` is embedded in a design hub and shows the changes that name it in `parent`, grouped by epic; `epic` is embedded in an epic note and shows its changes as a board. `work` is the board of every open change, grouped by `status`, with **By repo** (the same changes, grouped by the repo they merge in), **In review** (a PR open, not merged) and **Blocked** tabs. A `.base` file that is not on this list is the project's own, and update never touches it; to vary a managed view, copy it under a new name. Keep each tab's name stable, because `home.md` embeds the tabs by name.

`_meta/vault.json` holds `schemaVersion`, `project` (the vault's name, which each linked repo checks), `areas`, `roles`, `lexicons`, and a `managed` block (the plugin version and a hash per managed file). A vault with one project also holds its `repo`, `ado`, and `allowSelfApproval` there. A vault with more lists them in `projects`. `areas` lists the only tags a note may use, written `area/{name}`. Lint warns when a managed file's hash differs from the block.

**The project list.** `projects` is optional. Without it, the vault has one project, built from the keys at the top, and its charter is the note `charter`. With it, `repo`, `ado`, and `allowSelfApproval` at the top are ignored, and lint warns about each one still there.

```json
"projects": [
  {
    "name": "reports",
    "charter": "reports-charter",
    "repos": [{ "name": "reports-api", "url": "https://github.com/example/reports-api" }],
    "allowSelfApproval": false
  }
]
```

A project's `name` is lowercase with hyphens. `charter` is a note name, never a path. Project names are unique in the vault, repo names are too, and a repo belongs to one project, so its address is listed once. Each repo has a `name` and a full `url`, which lint compares with the address in a change's `pr`. An entry may have its own `ado` block. `modelRules` and `harnessOff` on an entry, and `worktree` on a repo, are for tools that run agents. The axiom skills do not read them, and `update` keeps them as they are.

`allowSelfApproval` is a project Boolean, read from the entry of the project that owns the change's `repo`, or from the top of the file when there is no list. One project's setting never reaches another. It defaults to `false` on new vaults and when missing. Setting it to `true` lets change authors explicitly approve their own changes. Record the approver in `approved_by` and the source of the approval in the change note. Other note owners' approvals and GitHub or Azure DevOps rules still apply.

## 10. Template versions

**Old notes.** An update never edits a project note, so a note keeps the shape of the template that made it. `schema.json` records the version in which each type's template last changed. `vault.py stale` lists the notes below it, and `vault.py migrate --dry-run`, then `vault.py migrate`, brings them forward.

**Finished notes keep their stamp.** `migrate` brings open notes forward. A note in a closed status keeps the stamp it finished under, because it met the rules of its day. Each lint rule in `schema.json` names `since`, the version that added it, and applies only to notes stamped at or above it. A rule may also name `until`, the version from which a later rule replaced it. A note with no stamp is judged as the later of `unstampedVersion` and its type's `since`, the version that added the type: a `change` or `task` made by hand cannot predate 2.6.0. `migrate` prints one line for the finished notes it leaves.

**Folders that moved.** From 2.8.0 a capability lives in `45-capabilities/`, and a change, its tasks, and its release note in `55-changes/{change}/`. `migrate` moves the notes of those types out of `1-product/capabilities/`, `2-work/`, and `3-record/releases/`, a release note into the folder its change lands in, and removes the emptied folders; `migrate --dry-run` lists every move first. It names, and leaves for a person, a note of another type, a release note whose change it cannot find, a file that is not a note beside a release note, and a note whose new place is taken. When that note is a capability or a change, all it holds stays with it: its parts, its tasks, and its release note. A release note from the 2.8.0 template must sit in its change's folder.

**A change can name any note, or none.** From 2.9.0 a change lists in `changes` whatever it alters: a capability part, a requirement (non-functional too), a principle, or a design part. A change that alters none, such as a spelling fix, leaves `changes` empty, and lint neither warns nor fails it. The close updates each note named; only a capability part gets a `verified` date. `migrate` brings an open change forward to 2.9.0, so it closes under these rules.

**A decision says what changes for you.** From 2.10.0 the decision template has a `## What changes for you` section: who notices, what they lose or see move, and what they must redo. "Nothing" is an answer. Lint warns when an accepted decision has the section and leaves it empty. A decision written before 2.10.0 has no section and is not checked.

**Tasks name the tasks they need.** From 2.11.0 the task template has a `depends_on` property and a `## Needs` section: the tasks of the same change this one needs, each with its reason. A task that edits the same file as another needs it. `order` still names a task (`T5`) and sorts the list. Lint fails a need that is not a task of the same change, and a need with the same or a higher `order`, so needs cannot form a circle. Lint warns on a task that is `doing` or `done` while a task it needs is neither `done` nor given up. These rules apply to a task stamped 2.11.0 or later. The warning on a second `doing` task ends for a change stamped 2.11.0 or later; an older change keeps it. A change's stamp says which rule it follows, never a task's `depends_on` key: a change stamped before 2.11.0 runs in `order`, one task at a time, and `vault.py tasks` names no task that can start. `migrate` keeps that order when it brings an open change forward: each open task gets the task before it as its need. Remove a need that is not real, and write the task table again.

**A change holds a written table of its tasks.** From 2.11.0 the Tasks section of a change has a table with a row per task: its ID, a link to the task note, its intent, and the tasks it needs. A reason may follow a need, as in "T3: same file", and needs are separated by commas; lint reads only the ID that starts each one, so a reason may name another task. `vault.py tasks <change> --table` prints the table from the task notes, and lint warns when a row is missing, names a note that is not a task of the change, or lists other needs than the task note. Under it the change embeds `change-tasks.base`, the same tasks with status and commit. An open change brought forward by `migrate` gets the warning until the table is written.

**Epics, and a change's design.** From 2.12.0 a change has `parent` (its design, or empty), `order` (its place among its design's changes), and `epic` (its epic, or empty). A new type, `epic`, holds one goal: its design in `parent`, its changes in order, and a status that follows theirs. It lives in `55-changes/{slug}/`, with no `tasks/` folder. Lint fails a `parent` that is not a design, an `epic` that is not an epic, and an open change that shares its `order` with any change of its design, closed ones included, so a short name such as `C3` never means two changes. It warns when a change and its epic name different designs, and when an epic's status differs from what its changes give: `proposed` while none is past `proposed`, or when it has none; `ready` when one is `ready` and none has started; `in-progress` when one is `in-progress` or `closed` and work remains; `closed` when all are `closed` or `dropped` and one is `closed`; `dropped` when all are `dropped`. These rules apply to a note stamped 2.12.0 or later. `migrate` adds the three properties, empty, to an open change; a closed change keeps its stamp. It adds a `## Work` section that embeds `design-work.base` to an open design hub that has none.

**Plans gave way to changes.** From 2.13.0 a design has no implementation plan, and the plan template and the terms `feature (plan)` and `task (plan)` are gone; `task (change)` replaces the second. A `.plan` part written before is an ordinary part: it still passes lint, and `migrate` leaves its text alone. Write the work it still holds as changes, then set the part `superseded`.

**Several projects in one vault.** From 2.14.0 a change names its `repo`, and its project is the one that lists that repo. Lint fails a `repo` or a `projects` value that the settings do not list, a `pr` in another repo than `repo`, and an open change with no `repo` in a vault with more than one repo; in a vault with one repo, an empty `repo` means that one; a closed change with none is a warning. These rules apply to a note stamped 2.14.0 or later. `migrate` adds the new properties to open notes, empty. While the vault has one repo, `migrate` also writes that repo on every change that names none. A finished change gets that one property and nothing else, and keeps its stamp.

**Answers to check, and History.** From 2.14.0 a note of any type may hold an `ANSWERED` marker and a `## History` section. Both apply to every note, whatever its stamp, because neither existed before. A plugin older than this version reads the marker as a new comment, so everyone who shares a vault updates the plugin before the vault.

**A type whose meaning changed.** From 2.6.0 a `change` is the tasks that merge as one pull request. `migrate` moves each v2 change request (`CHG-nnn` in `10-project/`) to `55-changes/{name}/` and maps its status. An open one is rewritten: its ask becomes the outcome, and its text is kept under Evidence. A finished or rejected one keeps its text and its stamp.

## 11. Finding notes

`vault.py index` prints one line per active note. Add `--all` to include closed notes. Read the index before opening any note.
