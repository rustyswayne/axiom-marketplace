---
name: git-branching
description: "Git branch naming, creation, and checkout patterns for GitHub and Azure DevOps (ADO) repos. Resolves branch patterns from .teamwork/project.json with template variables. Use when: creating branches, checking out branches, resolving branch names for stories or GitHub issues. Activates for branch, checkout, branching, git branch, story branch, issue branch."
---

# Git Branching Skill

Standardized branch naming and creation/checkout patterns for repos configured through `.teamwork/project.json`.

## When to Use This Skill

This skill activates when:

- Creating a new branch for a story or task
- Checking out an existing branch
- Resolving branch naming conventions from an ADO story ID or a GitHub issue number

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds with `ado` or `github` on the first line. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

Only after the check succeeds, read the one reference that matches the first line, and not the other. It resolves the repository's `branchPattern` and looks up existing branches.

| First line | Reference | Never |
|---|---|---|
| `ado` | [references/ado.md](references/ado.md) | Run a `gh` command |
| `github` | [references/github.md](references/github.md) | Call an ADO tool or `az` |

## Template Variables

| Variable | Source | Example |
|---|---|---|
| `{story-id}` | Work item ID on ADO, issue number on GitHub | `12345` |
| `{slug}` | 2–4 words from the story or issue title, lowercase, hyphenated | `add-cost-pipeline` |
| `{member-name}` | Current user's `shortName` from `.teamwork/team.json` | `jane` |

## Create vs Reuse

- If a branch already exists for the work item, check it out instead of creating a new one
- Check before creating, with a pattern anchored at the start of the branch name. Do not search for the story ID as a substring: story `1234` would match `51234-fix-login` and `12345-cost-pipeline`. Run the branch lookup in the provider reference
- Check out only a branch the listing shows. If the same branch appears locally and on `origin`, use the local one

## The right repo comes first

A design vault can serve several repos, and a change is built in one of them. When the branch is for a change (`type: change` in the vault that `.teamwork/project.json` names), run this from the working folder before you create or check out anything. `<vault>` is the folder in the environment variable that `vault.setting` names, or in `DESIGN_DOCS_VAULT` when it names none.

```bash
uv run "<vault>/_meta/scripts/vault.py" "<vault>" repo <change>
```

| Result | Do |
|---|---|
| Exit 0 | Go on |
| Exit 4 | Stop, and make no branch. Say which repo the message names, and offer to go on in a clone of it |
| Exit 3 | Stop, and make no branch. This folder is not one of the vault's repos. Ask which is right, or offer to add this one through `axiom-design:vault-init` |
| `invalid choice: 'repo'` | The vault's script is older. Compare the change's `repo` with this folder's `origin` yourself, and offer `axiom-design:vault-update` |

Never change the `repo` of a change to get past this. The person decides where it is built.

## The work item comes first

Make no branch for a design vault's change until the change has its work item. When the branch is for a change (`type: change` in the vault that `.teamwork/project.json` names), read the change's `ado` before you create it:

- **It holds a number:** use it as `{story-id}`.
- **It is empty:** stop. Say that the change has no story or issue yet, draft one with `axiom-repos:story-author`, or ask for the number of one that exists. Write the number in the change's `ado`, then create the branch.
- **It is empty, and the change's TL;DR has a "No issue" line:** a person said that this change needs none. Name the branch after the change's note, and leave `{story-id}-` out of the pattern. Leave `(#{id})` out of its commit messages.

Only the person can say that a change needs none. Never write that line, or invent a number, on your own.

## Branch Creation

```bash
git checkout -b {resolved-branch-name}
```

### Check the notes at each commit

After you make or check out the branch of a design vault's change, see whether this clone checks the change's task notes at each commit. Git runs the check, so it works in every harness. `<vault>` is as above.

```bash
uv run "<vault>/_meta/scripts/vault.py" "<vault>" commit-check --hook status
```

| It prints | Do |
|---|---|
| `hook: installed`, `hook: kept`, or `hook: declined` | Go on, and do not mention it |
| `hook: missing` | Ask once: "Shall I add a git hook to this clone? After each commit on a change's branch it says which task note to update. It never blocks a commit." On a yes run `--hook install`, on a no `--hook decline`, in place of `--hook status` |
| `hook: outdated` | The hook runs its own copy of the check, and the vault moved or has another version, or the copy cannot run. Ask: "Shall I update the git hook in this clone to the vault's version of the check?" On a yes run `--hook install`, on a no `--hook decline`, which is remembered until there is another version |
| `hook: other` | The clone has hooks of its own. Change nothing, and say that the check runs before each push instead |
| `invalid choice: 'commit-check'` | The vault's script is older. Offer `axiom-design:vault-update`, and go on |

Never add or update the hook without that yes.

**A vault inside this repo:** `--hook install` copies the script of the branch that is checked out, and every worktree then runs that copy. So before you ask about `missing` or `outdated`, compare the vault's `_meta` folder with the default branch:

```bash
git fetch origin {default-branch}
git diff --quiet FETCH_HEAD -- "<vault>/_meta"
git status --porcelain -- "<vault>/_meta"
```

Run them one at a time, and stop at the first that fails. Ask only when all three exit 0 and the third prints nothing. In any other case do not offer the hook, and say why:

- **The fetch failed:** the default branch could not be checked, so the hook waits until it can be. Never compare with an `origin/{default-branch}` from an earlier fetch.
- **There is a difference:** this branch has its own version of the check, and the hook can be added once that version is merged.

## Branch Checkout (existing)

```bash
git checkout {resolved-branch-name}
```

## Defaults and Project-Specific Overrides

Defaults, which apply to every repo:

- `main` is protected: no direct pushes, a PR is required
- Delete feature branches after merge
- Branch names come from `branchPattern` in `project.json`

If `.teamwork/workflows/git/branch-strategy.md` exists, apply its rules on top of these defaults. It is optional, and a solution adds it only when its rules differ, for example branch prefixes or extra protected branches.

## Commit Convention

Reference the work item ID (on GitHub, the issue number) in every commit message as `(#{id})`. The rest of the message format (imperative mood, length, body) is in `axiom-engineering:git-workflow`.

```text
Add regional cost aggregation pipeline (#12345)

Implements bronze-to-silver transformation per acceptance criteria.
```
