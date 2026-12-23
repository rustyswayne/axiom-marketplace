---
name: pull-requests
description: "ADO pull request lifecycle: push, create, link work items, assign reviewers, merge. Use when: creating PRs, pushing branches, assigning reviewers, merging PRs, or managing the PR workflow. Activates for PR, pull request, push, merge, create PR, reviewers."
---

# Pull Requests Skill

End-to-end ADO pull request lifecycle, from push to merge.

## When to Use This Skill

This skill activates when:

- Pushing a branch and creating a pull request
- Assigning reviewers or linking work items to a PR
- Merging a pull request
- User asks to "create a PR", "push and create PR", or "merge"

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds with `ado` on the first line. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

## Prerequisites

- Read `.teamwork/project.json` to resolve `{repoGuid}`, `{project}`, the project GUID, and the target branch.
- Read `.teamwork/team.json` when assigning reviewers, to resolve `adoId` from short names
- The tools are on the `azure-devops` MCP server (`mcp__azure-devops__{tool}`). The full table is in `axiom-ado:ado-project`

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
- **The file does not exist:** offer to run `axiom-ado:init-solution`, which adds only the missing files, then continue.

### 1. Push Branch

```bash
git push -u origin {branch-name}
```

### 2. Draft the Close (When the Work Is a Change)

When `.teamwork/project.json` has a `vault` entry, look in that design vault for a change (`type: change`) whose `ado` lists the story. With none, skip to step 3.

1. Answer the three questions under the change's `## Close`, one line each, from the change and the branch's commits: what the product can do now, what someone running it must do differently, and who must be told and what must be migrated. "Nothing" is an answer; write it. Write the answers into the change, and show them to the user before you open the PR
2. When `axiom-design` is installed, run the rest of the draft steps of `axiom-design:vault-close`: each part's update under the Delta, and the tests the change touches
3. If the user asks to skip the draft, open the PR anyway. Set `close_draft: owed` on the change, and write "The close is owed." in the description

The draft is kept current through review. After the merge, `axiom-design:vault-close` applies it.

### 3. Create Pull Request

Call `repo_pull_request_write` with `action: "create"` and:

- `repositoryId`: `{repoGuid}` from `project.json`
- `sourceRefName`: `refs/heads/{branch-name}`
- `targetRefName`: `refs/heads/main`, unless the user names another branch
- `title`: `[#{story-id}] {descriptive title}`
- `description`: summary of changes, testing notes, and the work item written as `Resolves #{story-id}`. When the PR completes, ADO moves the story to `Resolved`; a person moves it to `Closed`. The limit is 4,000 characters. For a change, build it from the change: the outcome from its TL;DR, the three Close answers, and its Delta. When the Delta would pass 4,000 characters, leave it out and post it as the PR's first comment thread
- `workItems`: the story ID, as a space-separated string if more than one
- `isDraft`: `true` for work in progress, with `[WIP]` at the start of the title
- **Work-item transition on.** Only `az repos pr create` turns it on at create: pass `--transition-work-items true`, and check that `completionOptions.transitionWorkItems` is `true` in its output. The MCP `create` action has no such field, and a separate update may not keep completion options without autocomplete, so on the MCP path the PR starts with it off. Either way, setting autocomplete rewrites the completion options: the merge step below sets `transitionWorkItems: true` again, and a person completing in the web page keeps "Complete associated work items" ticked. Say so to the user when the PR opens

### 4. Link Work Item (Required)

Every PR must be linked to its parent ADO user story. The `#{story-id}` mention in the description is not enough.

- Resolve the story ID from the branch name (`{story-id}-{slug}` per `project.json`). If the branch does not encode an ID, ask the user before creating the PR
- Pass `workItems` at create time. ADO creates the link itself
- **Verify the link:** call `repo_pull_request` `get` with `includeWorkItemRefs: true` and check that the work item is listed. A PR made through `az repos pr create` silently ignores `--work-items`, so check there too
- Only if the link is missing, call `wit_work_item_link_write` with `action: "link_to_pull_request"`, `workItemId`, `pullRequestId`, `repositoryId`, and `projectId`. Calling it when the link already exists returns `Relation already exists`; skip it then

### 5. Assign Reviewers

1. Load `.teamwork/team.json`. Take out the PR author, whom you find by matching `git config user.email` against the members' `email`. The author can never be the recommended reviewer, because `axiom-ado:pr-reviews` says an author cannot approve their own PR
2. From the remaining members, recommend one, preferring role `Principal Engineer`. If the author is the only Principal Engineer, recommend another member and say why
3. If no one else is on the roster, say that no independent reviewer is available, and ask the user who should review. Do not recommend the author
4. Present the recommendation first, with the rest of the roster as alternatives
5. Once the user confirms, look up the chosen reviewer's `adoId`
6. Call `repo_pull_request_write` with `action: "update_reviewers"`, `reviewerAction: "add"`, and `reviewerIds`
7. For a change, also add the `owner` of each note the change names in `changes` (a change may name none), by matching the owner's name in `.teamwork/team.json`. The author is still left out. An owner who is not on the roster is named in the reply as someone to ask; never guess an `adoId`

At least one independent reviewer must be assigned before merge.

### 6. Merge

Only when the user confirms the merge, call `repo_pull_request_write` with `action: "update"`, `autoComplete: true`, `mergeStrategy: "NoFastForward"`, `deleteSourceBranch: true`, and `transitionWorkItems: true`. The PR completes as soon as its branch policies pass. Never merge locally and push `main`. Do not close the story: the `Resolves` line moves it to `Resolved`, and a person closes it. Then update local `main` as described in `axiom-engineering:git-workflow`.

For a change, once the PR has completed, hand over to `axiom-design:vault-close`, which applies the close: the notes the change names, the release note, and `closed`.

## Defaults and Project-Specific Overrides

Defaults, which apply to every repo:

- Title format: `[#{story-id}] {descriptive title}`
- The description includes `Resolves #{story-id}`, a summary of changes, and testing notes
- At least one independent reviewer (not the author) assigned before merge
- No-squash merge commit for feature branches, so each fix keeps its own commit
- Draft PRs for work in progress

If `.teamwork/workflows/git/create-pr.md` exists, apply its rules on top of these defaults. It is optional, and a solution adds it only when its rules differ.

## Vote Values

The vote values are in `axiom-ado:ado-project`.
