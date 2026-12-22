# Scoping: features, epics, and tasks

How to cut a design into units of work. The cut is by logical relationship and scope. It is never by size: no hours, no points, no file or line counts.

## The question to answer in design review

Before a design is accepted, answer one question with the engineer: **is this one feature, or an epic?**

It is cheapest to answer there. Once the build starts, a feature that turns out to be three is found one "while we're here" at a time, and each one makes the PR harder to deploy on its own.

## Four tests for one feature

| Test | Ask | A sign it fails |
|---|---|---|
| One outcome | Can you say what someone can do after it is deployed, in one sentence? | The sentence needs "and", or it lists changes, not an outcome |
| Deploys alone | If work stopped after this merged, is `main` deployable with nothing half-wired? | A screen with no data behind it; a column nothing reads; a job nobody can turn on |
| Earlier only | Does it need anything that is not merged yet, other than a feature listed before it? | It waits on a later feature, or on work that is in nobody's plan |
| Tasks serve the scope | Can each task point at a line of **In scope**? | A task that "tidies up" or "also fixes" something the scope does not name |

A unit that fails a test is cut again, not argued into passing.

## An epic

When the design needs more than one feature, it is an epic. The epic is the design and its plan: a way to organize notes in the vault. Nothing is created for it in ADO, and nobody tracks it on a board. The board has one work item per feature.

Order the features so each can ship when it is done:

1. **The first feature is the thinnest path that works end to end.** One case, one role, the plain path. It proves the pieces connect.
2. **Each later feature widens that path:** another case, another role, the error handling, the bulk version.
3. **A feature depends only on earlier ones.** If two features need each other, they are one feature, or the cut is wrong.

## Ways to split

Pick the split that leaves each piece useful on its own.

| Split by | Example |
|---|---|
| Step of the workflow | Create first; edit and delete later |
| Kind of data | One source system first; the others later |
| Rule | The common rule first; the exceptions later |
| Path | The plain path first; errors, empty states, and retries later, if the plain path is safe without them |
| Change to stored data | Add the new shape and write both; switch readers; remove the old shape |
| Exposure | Merge behind a flag that is off; turn it on as its own feature |

## Splits that do not work

- **By layer.** "The schema", "the API", "the UI" are not features: none of them gives anyone an outcome, and the first two leave things half-wired. A layer is a feature only when it deploys as a safe change that something already uses.
- **By person.** Who does the work does not change what can ship alone.
- **By size.** "It's getting big" is a reason to look for a second outcome, not to cut at an arbitrary point.

## Writing the scope

- **In scope** names what changes, in terms a reviewer can check against the PR.
- **Out of scope** is the more useful half. Name what a reader would expect to find and will not: the admin screen, the backfill, the second source. Say where each one is: a later feature, a change note, or not planned.
- **Deployable check** is a reason, not a hope. "The job is off until its flag is set." "The new column is nullable and nothing reads it yet." "The old endpoint still answers."

## Scope during the build

New work shows up while building. Each time, ask whether a line of **In scope** covers it.

- **Covered:** it is a task. Add it to the plan if it is a new logical step.
- **Not covered, and the design still stands:** it is a new feature. Add it to the plan with the next number, and create its work item when it is ready to start.
- **Not covered, and it changes the design:** it is a change, written with `axiom-design:change`, and the design's owner decides.

It is never added to the feature in flight. That is how a PR stops being deployable.

## Tasks

A task is one logical step, delivered as one commit.

- **It leaves the tests passing.** A commit that breaks the build until the next one is half a task.
- **It names its files.** Real paths, found in the repo. A new file is `new: path`. This is what keeps a task honest: a task you cannot name files for is not understood yet.
- **It names its test,** or says `none:` and why (a rename, a doc change, covered by another task's test).
- **It says what it serves.** A few words from **In scope**.

Order tasks so that each commit builds on the last, and so a reviewer can read them in order.
