---
name: design-plan
description: "Turn an accepted design in a schema v2 design vault into an implementation plan: its own note, broken into features and tasks by logical scope, with no size or time estimates. A feature is one unit of work with a stated scope that deploys alone (one work item, one branch, one PR); a task is one commit; a design that needs several features is an epic, which lives only in the vault. Checks the plan with a bundled script and creates one ADO work item per feature. Use when: a design is accepted and needs a plan, deciding whether a design is one feature or an epic, breaking work into deployable pieces or commits, a feature has grown past its scope, or a plan needs checking. Activates for implementation plan, plan the work, break down the design, features and tasks, epic, scope creep, what goes in this PR."
---

# Design plan

Write the implementation plan for a design as its own note: `50-designs/{slug}/{slug}.plan.md`. The plan says what will be built as which unit of work. It never says how long anything takes.

| Level | What it is | Where it lives |
|---|---|---|
| Epic | A group of related features under one design | The vault only. Never an ADO work item |
| Feature | One logical unit of work with a stated scope. It deploys alone | The plan, plus one ADO work item, one branch, one PR |
| Task | One logical step inside a feature: one commit | The plan, plus a checklist line in the feature's work item |

**Why it works this way.** A plan inside the design made designs too long to read, and features grew during the build until a PR no longer deployed on its own. Counting files or lines does not fix that. A scope that is written down before the work starts does, because anything outside it is visibly a new feature.

## 1. Find the vault and the design

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"   # add --start "<folder>" when the user names the vault folder
```

- **`layout: v2`:** carry on. `<vault>` is the `vault:` folder.
- **`layout: v1`:** a legacy vault keeps the plan inside the design document. Say so and stop.
- **Exit 3 or 4:** offer `axiom-design:vault-init`.
- **Exit 2:** `.teamwork/project.json` has a `vault` entry that cannot be used. Show the message; keep only `name` (and `setting`) there.

The design should be `accepted`. A plan for a design that is still `proposed` is a draft for the design review, and you say so.

## 2. Read cheaply

1. The design's summaries and TL;DRs, in one call:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" brief --note "{slug},{slug}.{part},..." --level 1
   ```

2. Each part's `## Acceptance` section, and the requirements the hub lists under `implements`. These are what the features must cover.
3. Open a whole part only when its acceptance criteria are not enough to scope the work.

## 3. Read the code

A task names the files it changes, so find them before you write it. Search the repo for the modules, tests, and config the design touches. A file that does not exist yet is written `new: path/to/file`. Never guess a path.

## 4. One feature, or an epic?

Decide this before writing any task. It is the plan's main decision, and the cheapest place to make it. Read `references/scoping.md` first.

A unit of work is one feature when all four are true:

1. Its outcome fits one sentence: what a user or operator can do once it is deployed.
2. After it merges, `main` deploys with nothing half-wired.
3. It depends only on features that come before it.
4. Every task serves its stated scope.

If the design needs more than one such unit, it is an epic. List the features in the order they can ship. The first is the thinnest path that works end to end; later ones widen it.

## 5. Write the plan

Use the template `<skill-dir>/../../assets/vault/managed/_meta/templates/plan.md`. The note is a part: `parent` links the design hub, and its name is `{slug}.plan`.

For each feature, a `## F1` section with these fields, each on one line:

| Field | Write |
|---|---|
| **Outcome:** | One sentence. Not a list of changes |
| **In scope:** | What this feature changes |
| **Out of scope:** | What it leaves alone, especially what a reader would expect it to include |
| **Deployable check:** | Why `main` is safe to deploy after the merge: complete behavior, a flag that is off, or a backward-compatible change |
| **Verify:** | The command or test that proves the outcome |
| **Covers:** | Links to the design parts or requirements this feature delivers |

Then the tasks, one row each: its ID (`T1.1`), the commit intent, the part of the scope it serves, the files, and the test that proves it (or `none:` and the reason). A task is one logical step that leaves the tests passing.

Also add a row for `[[{slug}.plan]]` to the design hub's Parts table, and one row to the design's log.

The plan holds no dates, no estimates, and no progress. ADO holds the state of the work.

## 6. Check it

```bash
uv run "<skill-dir>/../../scripts/plan_check.py" "<vault>/50-designs/{slug}/{slug}.plan.md"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<vault>/50-designs/{slug}/{slug}.plan.md"
```

`plan_check.py` exits 1 on an error: a missing field, a feature with no tasks, a task that names no files or no test or serves nothing, or a feature that depends on a later one. It warns when a design part with acceptance criteria, or a requirement the design implements, is covered by no feature. Fix every error. For each warning, either cover the item or put it in a feature's **Out of scope** with the reason.

## 7. Propose it, and settle the open points

Show the features in order with each one's outcome and deployable check. Ask at most three questions in a round, each with your default: usually what is out of scope, and anything the deployable check depends on. Set the plan to `proposed`. A person accepts it.

## 8. Create the work items, after approval

One ADO work item per feature, through `axiom-ado:story-author`. Nothing is created for an epic or for a task.

- **Title:** the feature's outcome, shortened.
- **Description:** the outcome, in scope, out of scope, deployable check, and a link back to the plan note by name.
- **Acceptance criteria:** the verify step, and the acceptance criteria of the parts the feature covers.
- **Tasks:** a checklist, one line per task, in order.

Then write each work item's ID into the plan's Features table and the plan's `ado` property. The branch for a feature comes from `axiom-ado:git-branching` with that ID.

## During the build: keep the scope

- **Work that is out of scope** becomes a new feature in the plan (the next `F` number), or a change through `axiom-design:change` when it changes the design. It is never added to the feature in flight. Say this when someone asks to "just add" something.
- **A feature that cannot deploy alone** was cut wrong. Re-cut it in the plan, rerun the check, and say which work items change.
- **Each task is one commit.** If a task turns out to be two logical steps, split it in the plan first.

## Files in this skill

- `references/scoping.md`: how to tell one feature from an epic, ways to split, and how to write scope and tasks
- `<skill-dir>/../../scripts/plan_check.py`: the structure check for a plan note
- `<skill-dir>/../../assets/vault/managed/_meta/templates/plan.md`: the plan template
- `<skill-dir>/../../scripts/vault.py`, `find_vault.py`, `check_md_format.py`: shared with the other `axiom-design` skills
