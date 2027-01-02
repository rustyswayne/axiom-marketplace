---
name: change
description: "Write and build a change in a schema v2 design vault: the tasks that merge as one pull request, as a note in 55-changes/{slug}/ with one note per task in tasks/. Size a change by its outcome and propose two when a request has two, name the notes it alters (or none), plan the tasks with the tasks each one needs, and while building say which tasks can start, mark a task done only with its commit, and write a note for any new task before starting it. Say where the change stands in one line after each commit. Use when: someone asks for a change, wants to plan or start work in the vault, asks where the work stands, finds new work while building, or a review finding needs a task. Activates for change, new change, implementation plan, break down the design, plan the tasks, task board, where are we, next task, which tasks can start, tasks in parallel, blocked task, found a task, review finding, epic, start C1, work of a design, 55-changes, vault.py tasks, vault.py work. Not for designs in 50-designs (axiom-design:design-docs) or capabilities (axiom-design:capability)."
---

# Change

A change is the tasks that merge as one pull request. It says what will differ and why; the capability says what is true now. The aim is less to hold in the head: anyone, the agent too, can tell where a change stands from one line, without reading it.

## 1. Find the vault, and read the rules

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" schema
```

- It must print `layout: v2`, and the schema must list `change` in `55-changes/` and `task`. A vault on an older schema needs `axiom-design:vault-update` first: say so and stop.
- On exit 3 or 4, offer `axiom-design:vault-init`. Exit 2: show the message.
- Read `<vault>/_meta/schema.md` once per session.

## 2. The shape

```text
55-changes/missing-objects/
  missing-objects.md                         the change
  tasks/missing-objects.t1-report-schema.md  order: 1, status: done, commit: a1b2c3, origin: plan
  tasks/missing-objects.t2-ui-panel.md       order: 2, status: doing, origin: plan
  missing-objects-release.md                 the release note, written by the close
```

- Write the change from `<vault>/_meta/templates/change.md` and each task from `task.md`.
- **Two lists on the change.** `changes` names the notes it will alter: a capability part when what its user sees will differ, even if its code does not, and also a requirement (non-functional too), a principle, or a design part. A change that alters none, such as a spelling fix, leaves it empty. `depends_on` names the notes that must keep holding.
- **Sections.** TL;DR (the outcome in one sentence, why, what is open), Evidence, Delta (one heading per note in `changes`: what it will say after the merge, or "None."), Relies on, Why this way, Acceptance (checks that can be run or repeated), Tasks, Close. Link a part; never restate how the product works today.
- **Statuses.** `proposed` (written), `ready` (a person agreed), `in-progress` (a branch exists), `closed`, `dropped`. Only a person sets `ready` or `dropped`. Never set `closed`: `axiom-design:vault-close` does that.
- **Its design and its place.** `parent` names the change's design, or is empty for a small fix with none. `order` is its place among the design's changes, so a person can say `C3`; its tasks then print as `T3.5`. Say a short name beside the note's name, never alone: "C3 missing-objects".
- **Its epic.** `epic` names the epic it is a step toward, or is empty: a change may stand alone. See section 5.
- **Its repo.** `repo` is the one repo it merges in, by its name in `_meta/vault.json`, never a list. A task has none of its own. `pr` is the full address of the pull request. Work in two repos is two changes; the second names the first in `depends_on` when the order matters.
- A change with no code sets `closes_by: approval`: its tasks need no commit, and the owners of the notes it names approve in the note.
- A task's statuses are `todo`, `doing`, `done`, `deferred`, `dropped`. Its `origin` is `plan`, `review`, `found`, or `revision`. Its body holds the intent, the tasks it needs, the files it changes, and the test that proves it. `depends_on` lists the tasks it needs.

## 3. Write a change

1. **Find the outcome.** Say what the change delivers in one sentence. It passes when the outcome fits one sentence, `main` deploys whole after it merges, and every task serves the outcome.
2. **Two outcomes are two changes.** When a request holds two outcomes that could each merge alone, propose two changes, each with its own outcome, and say why. Split by outcome, not by size or reach: one change may alter many parts in many capabilities. Two outcomes that cannot merge apart are one change, with one sentence that covers both.
3. **Name what it alters.** List each note it alters in `changes`, or none (a spelling fix, a refactor), and the notes it relies on in `depends_on`. When a capability part it needs is not written, offer `axiom-design:capability` to start a stub; do not link a note that does not exist. Run `vault.py "<vault>" impact <note>` for each: another open change on the same note is a collision to name in the TL;DR.
4. **Check what it builds on.** For each note in `decided_by` and `depends_on` marked `reviewed: partial`, say so and ask whether to build on it as is or review it first.
5. **Place it in its design.** Set `parent` to the design it comes from, if any, and `order` to the next number among that design's changes: `vault.py "<vault>" work <design>` lists them, and `work --project <name>` lists the open changes of one project. A closed change keeps its number. On a change that already has tasks, `order` renames them (`T5` becomes `T3.5`): write its Tasks table again from `vault.py "<vault>" tasks <change> --table`. When the design already has changes toward the same goal, offer to group them under an epic (section 5).
6. **Name its repo.** Run this from the working folder:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" repo
   ```

   It finds the folder's git `origin` in the vault's settings, and prints the `repo` and its project. Write that repo in the change's `repo`, unless the person names another, or the outcome belongs to another project: then ask. On exit 3 it found no match: ask which repo the change is for, and list the ones it prints. Never guess. When it prints `repo: -`, the settings list no repo, so leave `repo` empty.
7. **Write the Delta.** One heading per note in `changes`, named after it, saying what it will say after the merge. A change that names none writes "None."
8. Show the draft. Its TL;DR has a **What changes for you** line: what anyone loses, sees move, or must redo, in plain words, or "nothing". It has one line per decision in `decided_by`, saying in plain words what that decision changes for people, so the owner agrees to it again here and not only where it was decided. Each such loss gets its own yes. Write it as `proposed` after approval.

## 4. Plan the tasks

1. One note per task in `tasks/`, named `{change}.t{n}-{task-slug}`, with `parent` set to the change, `order` set to `n`, and `origin: plan`. Each task has its own `order`.
2. **Each task names the tasks it needs.** List them in `depends_on`, and write one line each under "Needs" with the reason, such as "T2: same file". A task that needs none writes "None". A task needs only tasks with a lower `order`.
3. **A task that edits the same file as another needs it.** Compare the Files lists of the tasks. Give no need where there is none: two tasks that share no file and no result can be built at the same time, and say so.
4. A task is one commit. It names its files and the test that proves it.
5. **Write the table.** Put what `vault.py "<vault>" tasks <change> --table` prints in the change's Tasks section, and add the reason after a need. Write it again when a task is added or a need changes; lint warns when it differs from the task notes.
6. When the person agrees and sets `ready`, write `tasks_planned` and `tasks_total` on the change, and draft its story through `axiom-repos:story-author` for the person to approve. Do it now, not when the work starts. Put its ID, or in a GitHub repo its issue number, in `ado`; a change has one story. When its epic was published, the story's parent is the epic's Epic. In a GitHub repo the story is an issue. When the work already has one, ask for its number and create none.

## 5. Epics

An epic is one goal, and optional. It groups the changes toward that goal, under one design.

```text
55-changes/report-rework/
  report-rework.md      the epic: parent is the design; no tasks/ folder
```

1. Write it from `<vault>/_meta/templates/epic.md`. Its `parent` is the design. Its Changes section is the one list written by hand: the changes in the order they merge. Each change names it in `epic`.
2. **Nobody sets its status by hand.** Whenever one of its changes changes status, write the epic's status from its changes, and say so:

   | Epic status | When |
   |---|---|
   | `proposed` | No change is past `proposed`, or it has no change yet |
   | `ready` | At least one change is `ready`, and none has started |
   | `in-progress` | A change is `in-progress` or `closed`, and work remains |
   | `closed` | Every change is `closed` or `dropped`, and at least one is `closed` |
   | `dropped` | Every change is `dropped` |

   `vault.py work <epic>` prints the status its changes give when the two differ, and lint warns.
3. **A second epic on one design.** Before writing it, ask: "Is this a second design?" Name the design's epic that already exists, and its goal. One goal is one epic, and a second goal is often a second design. Write nothing until the person answers; the request to add the epic is not the answer. Do not refuse: when the person says it belongs here, write it.
4. **Publishing it.** When the person asks, publish the epic through `axiom-repos:story-author` with its `epic` template, and put the Epic's ID in the epic's `ado`. Each change's story is its child: a story written after that gets the Epic as its parent, and a story that already exists is linked to it.
5. The epic note embeds `epic.base`, a board of its changes. The design hub embeds `design-work.base`, its changes grouped by epic. Nobody keeps either table by hand.

## 6. Build

**First, its story or issue.** Before the branch is made, read `ado` on the change. When it is empty, stop: make no branch, and start no task. Say that the change has no story or issue yet, and draft one through `axiom-repos:story-author`, or take the number of one that exists. Write the number in `ado`, then go on.

- **Only the person can say a change needs none**, and only for the change they name. Silence, "start building", or a yes to the plan is not that answer. Add a line of its own to the change's TL;DR, beside the lines already there and in place of none: `- **No issue:** {who} said this change needs none, {date}.` `{who}` is the person's name: from the vault's stakeholders note, or `git config user.name`, or ask. Never write "the requester" or "the user". Leave `ado` empty, and go on. The next change is asked again.
- When `axiom-repos` stops because the repo has no provider in its settings, say so and offer `axiom-repos:init-solution`. A missing setting is not a reason to go on without an issue. Neither is `axiom-repos` not being installed: ask the person for the number.

**Then, its repo.** Run `vault.py "<vault>" repo <change>` from the working folder. On exit 4 the change is built in another repo: make no branch, and say which repo it names. On exit 3 this folder is not a repo of the vault: say so, and ask.

When the branch is made (`axiom-repos:git-branching`), set the change `in-progress`. Before the first task, read the TL;DR lines for its decisions back to the owner and ask them to confirm. Then:

**Starting from a design or an epic.** Given "start C1" or "what can start" on a design or an epic, run `vault.py "<vault>" work <design or epic>` first. It lists each change with its short name, status, task counts, and what can start. Find the change it names, then carry on below with that change.

When the change's status moves (to `ready`, `in-progress`, or `dropped`), write its epic's status from the table in section 5.

1. **Say where it stands** at the start of a session and after each commit:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" tasks <change>
   ```

   Repeat its first line to the person, with its "Can start" list. After context is lost, this is how you find your place.
2. **Start a task when the tasks it needs are `done`.** Take the lowest `order` that can start, set it `doing` before its first edit, and work it. Write no code for a task that is still `todo`. Two tasks may be `doing` when neither needs the other, for example when the person hands them to separate agents; each still ends as its own commit. A task whose need is not `done` waits, and you say which task it waits for. A change stamped before 2.11.0 runs in `order`, one task at a time, even when one of its tasks has a `depends_on` property; its first line names no task that can start. When migrate brings it forward, each open task gets the task before it as its need: with the person, remove the needs that are not real, and write the table again.
3. **`done` only with its commit.** When you commit, set the task `done`, its `commit`, and its `built_with`, and set `tasks_done` and `tasks_total` on the change from the first line of `vault.py tasks`. Lint warns when they differ from the task notes, for example after a card was dragged on the board. A task that makes no commit names its evidence in `commit` instead: the PR thread or the run.

   A clone with the commit hook prints what is behind after each commit, on a line that starts with the change's name. Correct the notes before you do anything else. In a clone without it, run `vault.py "<vault>" commit-check` from the working folder after each commit. `axiom-repos:git-branching` adds the hook, after a yes.

   `built_with` is the model that did the work and its thinking level, in quotes, such as `"gpt-6.2-sol, medium"`. Write the exact ID that your tool's status, its settings, or the command that started it shows, and leave out a level you do not know. The name of a family, such as `gpt-6`, is not an ID, even when your instructions call you that. When you cannot see the exact ID, or a person wrote the code by hand, leave it empty. Never guess it: people use it to choose a model for later work.
4. **A new task gets its note before work starts.** Write the note with its origin (`found` while building, `review` from the PR, `revision` for a miss after the merge that fails this change's own acceptance), its next `order`, and one line of why. Tell the person in the same message. Give it its needs, and write the table again. Only then start it, and only when the tasks it needs are `done`.
5. **Another outcome is not a task here.** Work that serves another outcome is a new change, or an inbox note through `axiom-design:vault-inbox`. Say so; do not fold it in.
6. **Reorder only tasks not yet started**, by editing `order`, and say why. A task still needs only tasks with a lower `order`.

## 7. Review and merge

- A review finding is a task with origin `review`, on the same branch. Its note is written before the fix, also for a small one. The change stays `in-progress`.
- A finding that the design or a rule in the change is wrong: edit the change in place (Delta, Acceptance, tasks) and say what review found.
- When the PR opens, the close is drafted (`axiom-repos:pull-requests` runs the draft of `axiom-design:vault-close`). After the merge the change stays `in-progress` until `axiom-design:vault-close` applies the close.

## 8. Check before you report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you wrote>"
```

Report the notes written, the one line from `vault.py tasks`, and any task added since the plan with its origin.

## Not this skill's job

- Closing a change: updating the notes it names, the three answers, and the release note. That is `axiom-design:vault-close`.
- Writing a capability or its parts: `axiom-design:capability`.
- Designs in `50-designs/`: `axiom-design:design-docs`.
