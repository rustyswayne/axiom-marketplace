---
name: pull-requests
description: "GitHub and ADO pull request lifecycle: push, create, link work items or issues, assign reviewers, answer review comments, merge. Use when: creating PRs, pushing branches, assigning reviewers, fixing review comments on your own PR, merging PRs, or managing the PR workflow. Activates for PR, pull request, push, merge, create PR, reviewers, review comments, fix the review."
---

# Pull Requests Skill

End-to-end pull request lifecycle on GitHub or ADO, from push to merge. On GitHub, the story or work item is an issue.

## When to Use This Skill

This skill activates when:

- Pushing a branch and creating a pull request
- Assigning reviewers or linking work items to a PR
- Fixing what a review of your own pull request found
- Merging a pull request
- User asks to "create a PR", "push and create PR", or "merge"

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds with `ado` or `github` on the first line. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

Only after the check succeeds, and before starting the lifecycle, read the one reference for that provider. Do not read the other or use its calls.

- `ado`: [references/ado.md](references/ado.md)
- `github`: [references/github.md](references/github.md)

That reference holds the prerequisites, the PR calls, the description limit, and the merge and work-item settings.

## PR Lifecycle

### 0. Pre-PR Quality Gate (Required)

Run both checks before pushing. Do not push or create a PR if either fails.

**Code checks.** In a Python repo, run the Pre-Push Checklist in `axiom-engineering:python-quality`. In any other repo, run the checks its own CI runs.

**Version check.** Each solution versions itself in its own way, so the rule lives in the solution repo as `.teamwork/hooks/check_version_bump.py`. Run it with the repo's own interpreter, so it can import the solution's code: the repo's `.venv` Python when there is one (`.\.venv\Scripts\python` on Windows, `./.venv/bin/python` on macOS and Linux), otherwise `uv run`.

Commit first (the hook reads what is committed, not uncommitted edits) and fetch the target branch, because a stale `origin/{target-branch}` pulls already-merged paths into the check:

```bash
git fetch origin {target-branch}
<venv-python> .teamwork/hooks/check_version_bump.py --base origin/{target-branch}
```

- **Exit 0 and an `[OK]` line:** the version check passed. Continue.
- **Exit 1:** the printed lines say which version bump is missing or wrong. Fix them and run the check again. Do not create the PR.
- **Prints "no version policy defined for this solution":** the hook is still the unedited stub. Report that line and continue. A solution with no versioning has nothing to check.
- **The file does not exist:** offer to run `axiom-repos:init-solution`, which adds only the missing files, then continue.

### 1. Push Branch

When the work is a change in a design vault, first check that this is the change's repo. Find the change as step 2 describes, and run this from the working folder. `<vault>` is the folder in the environment variable that `vault.setting` names, or in `DESIGN_DOCS_VAULT` when it names none.

```bash
uv run "<vault>/_meta/scripts/vault.py" "<vault>" repo <change>
```

Exit 0: go on. Exit 4 or 3: push nothing and open no PR. Say which repo the message names, and ask. If the command does not know `repo`, the vault's script is older: compare the change's `repo` with this folder's `origin` yourself.

Then, before this push and every later one, check that the change's task notes match the branch:

```bash
uv run "<vault>/_meta/scripts/vault.py" "<vault>" commit-check <change> --base origin/{target-branch}
```

It lists each commit that no task note names. When it ends with an error, nothing was checked: fix that first, and do not push. Correct the notes before you push: write the commit in its task, or write the task that is missing, as `axiom-design:change` says. If the command does not know `commit-check`, compare `git log --no-merges origin/{target-branch}..HEAD` with the `commit` of each task note yourself.

```bash
git push -u origin {branch-name}
```

### 2. Draft the Close (When the Work Is a Change)

When `.teamwork/project.json` has a `vault` entry, find the change (`type: change`) that this PR builds in that design vault. Look in this order, on both providers, and stop at the first match:

- **The branch is named after an open change's note, with no story ID,** and that change's TL;DR has a "No issue" line: that is the change. Leave its `ado` empty, draft its close, and follow **A change with no issue** below for the rest of the lifecycle
- **A change's `ado` lists the story** (on GitHub, the issue number): draft its close
- **On GitHub only,** an open change has an empty `ado` and no "No issue" line: ask the user whether this PR builds it. If it does, write the issue number in its `ado` and draft its close

With no match, skip to step 3. To draft the close:

1. Answer the three questions under the change's `## Close`, one line each, from the change and the branch's commits: what the product can do now, what someone running it must do differently, and who must be told and what must be migrated. "Nothing" is an answer; write it. Write the answers into the change, and show them to the user before you open the PR
2. When `axiom-design` is installed, run the rest of the draft steps of `axiom-design:vault-close`: each part's update under the Delta, and the tests the change touches
3. If the user asks to skip the draft, open the PR anyway. Set `close_draft: owed` on the change, and write "The close is owed." in the description

The draft is kept current through review. After the merge, `axiom-design:vault-close` applies it.

#### A change with no issue

This applies only when the change that this PR builds has a "No issue" line that names the person who said so. Do not ask for a number, and do not create an issue. Everything else in the lifecycle stays as it is, including the reviewers, the checks, and the approval of the merge.

- **Create (step 3):** the title is `{descriptive title}`, with no `[#{story-id}]`. The description has no `Resolves` line, and says that the change has no issue, and who decided it. Send no work-item fields, and leave out what the reference says to tell the user about the story or issue
- **Link (step 4):** skip all of it, the check of the link too
- **Merge (step 6):** skip the work-item transition, and the check that the issue closed

If the repo's own rules refuse a PR with no work item, tell the user what the rule said, and stop. Do not make up a number.

### 3. Create Pull Request

Create it as the provider reference describes, with:

- The target branch `main` on ADO, or the repo's default branch on GitHub, unless the user names another branch
- The title `[#{story-id}] {descriptive title}`
- A description with a summary of changes, testing notes, and `Resolves #{story-id}`, within the provider's limit. For a change, build it from the change: the outcome from its TL;DR, the three Close answers, and its Delta
- A draft for work in progress, with `[WIP]` at the start of the title
- Work-item transition turned on as the reference describes. Tell the user what it says to when the PR opens

### 4. Link Work Item (Required)

Skip this step for **A change with no issue** (step 2). Every other PR must be linked to its parent user story. The `#{story-id}` mention in the description is not enough.

- Resolve the story ID from the branch name (`{story-id}-{slug}` per `project.json`). If the branch does not encode an ID, stop and ask the user before creating the PR
- Link the work item and verify the link as the provider reference describes

### 5. Assign Reviewers

1. Load `.teamwork/team.json`. Take out the PR author, whom you find by matching `git config user.email` against the members' `email` (on GitHub, as the provider reference describes). The author can never be the recommended reviewer, because `axiom-repos:pr-reviews` says an author cannot approve their own PR
2. From the remaining members, recommend one, preferring role `Principal Engineer`. If the author is the only Principal Engineer, recommend another member and say why
3. If no one else is on the roster, say that no independent reviewer is available, and ask the user who should review. Do not recommend the author
4. Present the recommendation first, with the rest of the roster as alternatives
5. Once the user confirms, look up the chosen reviewer's ID and add them, as the provider reference describes
6. For a change, also add the `owner` of each note the change names in `changes` (a change may name none), by matching the owner's name in `.teamwork/team.json`. The author is still left out. An owner who is not on the roster is named in the reply as someone to ask; never guess an ID

At least one independent reviewer must be assigned before merge. The only exception is working alone on GitHub, as its reference describes.

### Review Comments (When a Review Finds Something)

Before you change any code:

1. Read every comment of the review, and decide with the user which ones to fix
2. When the PR builds a change in a design vault, write **one task note for each finding you will fix**, with origin `review`, as `axiom-design:change` says. Do this first, also for a small fix. A finding you will not fix gets an answer on the PR, and no task
3. Set a task `doing`, fix it, commit, and set the task `done` with its commit. Then take the next

When all of them are fixed and tested, run the check from step 1, and push once. Update the close draft (step 2) for what the review changed.

### 6. Merge

Only when the user confirms the merge, merge as the provider reference describes. Never merge locally and push `main` or another target branch. Do not close the story by hand. Then update the local copy of the PR's target branch, the way `axiom-engineering:git-workflow` describes for `main`.

For a change, once the PR has completed, hand over to `axiom-design:vault-close`, which applies the close: the notes the change names, the release note, and `closed`.

## Defaults and Project-Specific Overrides

Defaults, which apply to every repo:

- Title format: `[#{story-id}] {descriptive title}`, or only the title for a change with no issue
- The description includes `Resolves #{story-id}`, unless the change has no issue, with a summary of changes and testing notes
- At least one independent reviewer (not the author) assigned before merge, except an approved solo merge on GitHub
- No-squash merge commit for feature branches, so each fix keeps its own commit
- Draft PRs for work in progress

If `.teamwork/workflows/git/create-pr.md` exists, apply its rules on top of these defaults. It is optional, and a solution adds it only when its rules differ.
