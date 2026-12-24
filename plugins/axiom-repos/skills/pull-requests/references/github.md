# Pull Requests on GitHub

The lifecycle steps and shared rules are in the skill's `SKILL.md`. The sections below carry out its steps on GitHub. `{story-id}` is the issue number. For **A change with no issue** (step 2 of the skill), leave out each part marked "with an issue".

## Prerequisites

- Read `github.owner`, `github.repo`, and `github.branchPattern` from the settings file. Pass `--repo github.com/{owner}/{repo}` to every `gh pr` and `gh issue` command
- Read the default branch from GitHub. It is not stored in the settings:

  ```bash
  gh repo view github.com/{owner}/{repo} --json defaultBranchRef --jq .defaultBranchRef.name
  ```

- The base branch is the default branch, unless the user names another. If the default branch cannot be read, use only a base the user named, and say that the default branch and the issue link are unverified
- Read `team.json` beside the settings file when assigning reviewers, to resolve `githubLogin`

## Permission Errors (403)

On a 403, or "Resource not accessible by personal access token", from `gh` or `git push`: name the permission the token lacks, and stop. Do not retry, switch accounts, sign in again, or change `GH_TOKEN` or `GITHUB_TOKEN`.

| Failed step | Fine-grained token permission |
|---|---|
| Push | Contents: write |
| Create or edit a PR, request a reviewer | Pull requests: write |
| Read the linked issue | Issues: read |
| Read checks | Actions: read and Commit statuses: read |
| Merge | Contents: write and Pull requests: write |

A classic token needs the `repo` scope. If the error names a different permission, report that one.

GitHub offers no "Checks" permission for fine-grained tokens, so reading check runs on a private repository can fail with one even when it has every permission above. Say so, and that a classic token or a `gh auth login` sign-in is needed. Do not merge without reading the checks.

## Create Pull Request (Step 3)

Write the description with the file tool to a new temporary file **outside the repository** (the operating system's temporary folder), so quotes and line breaks survive in every shell and the file is never committed.

```bash
gh pr create --repo github.com/{owner}/{repo} --base {base-branch} --head {branch-name} --title "{title}" --body-file "{body-file}"
```

- `{title}` is `[#{story-id}] {descriptive title}` with an issue, and `{descriptive title}` without one
- Add `--draft` for work in progress, with `[WIP]` at the start of the title
- Delete the temporary file after the command succeeds
- With an issue: there is no work-item transition to turn on. When the PR opens, tell the user that merging into the default branch is expected to close issue `#{story-id}`. For another base, say that the issue **will not be linked or closed**

## Link Work Item (Step 4, with an issue)

- The link is the `Resolves #{story-id}` line in the description. GitHub reads it only when the PR targets the default branch
- **Verify the link** on a default-branch PR, and check that the issue number is listed:

  ```bash
  gh pr view {pr-number} --repo github.com/{owner}/{repo} --json baseRefName,closingIssuesReferences
  ```

- If it is not listed, check that the description has the line and that `gh issue view {story-id} --repo github.com/{owner}/{repo}` finds an issue, then read the PR again. If it is still missing, tell the user the issue is not linked
- On another base, do not expect a link. Say that the issue will not be linked or closed

## Assign Reviewers (Step 5)

1. To find the PR author of an open PR, read `gh pr view {pr-number} --repo github.com/{owner}/{repo} --json author --jq .author.login` and match it against `githubLogin`, ignoring case. Only when there is no PR yet, the author is the active login, from `gh api --hostname github.com user --jq .login`; if that finds no member, match `git config user.email` against `email`, which a public repo's roster may omit. If nothing matches, ask who the author is in the roster
2. After the user confirms the reviewer, request the review with that member's `githubLogin`:

   ```bash
   gh pr edit {pr-number} --repo github.com/{owner}/{repo} --add-reviewer {githubLogin}
   ```

3. Verify with `gh pr view {pr-number} --repo github.com/{owner}/{repo} --json reviewRequests,latestReviews`
4. If a member or note owner has no `githubLogin`, ask for it. Never guess a login

### Working Alone

When the roster has nobody but the author, ask who should review. Only if the user says nobody, add the line "Merged without an independent review." to the description. This replaces the independent reviewer that the skill otherwise requires, and it does not approve the merge.

For an open PR, read its current description (`gh pr view {pr-number} --repo github.com/{owner}/{repo} --json body --jq .body`), write it with the added line to a temporary file outside the repository, and run `gh pr edit {pr-number} --repo github.com/{owner}/{repo} --body-file "{body-file}"`. Delete the file afterward.

## Merge (Step 6)

1. Note the head commit before reading the checks: `gh pr view {pr-number} --repo github.com/{owner}/{repo} --json headRefOid`
2. Wait for the checks to finish and pass:

   ```bash
   gh pr checks {pr-number} --repo github.com/{owner}/{repo} --watch
   ```

   Do not merge while a check is pending (exit code 8), failed, or canceled. If `gh` reports no checks, they may not have started: wait briefly and run it again. If there are still none and the repo's workflows should run on this PR, stop and tell the user. Otherwise say that no checks ran
3. Read the PR again: `gh pr view {pr-number} --repo github.com/{owner}/{repo} --json headRefOid,isDraft,reviewDecision,reviews,author,body`. If `headRefOid` differs from step 1, someone pushed: go back to step 1. A draft cannot be merged
4. Require an independent approval, whether or not the repo's branch protection does. Each reviewer's verdict is their latest review in `reviews` whose state is `APPROVED`, `CHANGES_REQUESTED`, or `DISMISSED`; a later comment review does not replace it. Do not use `latestReviews`, where it does. All of these must hold:
   - Someone other than the author has an `APPROVED` verdict whose `commit.oid` equals `headRefOid`. An approval of an older commit does not count: say that commits were pushed after it, and ask for a new review
   - No reviewer's verdict is `CHANGES_REQUESTED`
   - `reviewDecision` is neither `CHANGES_REQUESTED` nor `REVIEW_REQUIRED`

   A requested reviewer or a comment review, including a self-review, is not approval. The only exception is the solo path under **Working Alone**, which needs its line in the description. Otherwise stop and say what is missing
5. Show the PR number, base branch, check results, and review state, and ask the user to approve the merge. **Never merge without that explicit approval.** A request to create or prepare the PR is not approval
6. Merge the commit whose checks you showed:

   ```bash
   gh pr merge {pr-number} --repo github.com/{owner}/{repo} --merge --delete-branch --match-head-commit {headRefOid}
   ```

   Never use `--auto` or `--admin`. With nothing blocking the merge, `--auto` can merge at once without waiting for checks

   A base branch with a merge queue rejects `--delete-branch`: `gh` says it cannot use it "when merge queue enabled", and nothing is queued. Then run the same command without `--delete-branch`, tell the user the PR goes to the queue, and leave the branch until the PR is merged
7. Confirm that `gh pr view {pr-number} --repo github.com/{owner}/{repo} --json state` reports `MERGED`. If the base uses a merge queue and the PR is only queued, say so and do not hand over the close yet
8. With an issue: on a default-branch PR, read `gh issue view {story-id} --repo github.com/{owner}/{repo} --json state` and report whether the issue closed. Do not close it by hand. On another base, say that the issue was not linked or closed

With `--repo`, `gh` leaves the local branch in place.
