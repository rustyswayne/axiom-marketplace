---
name: git-branching
description: "Git branch naming, creation, and checkout patterns for ADO projects. Resolves branch patterns from .teamwork/project.json with template variables. Use when: creating branches, checking out branches, resolving branch names for stories. Activates for branch, checkout, branching, git branch, story branch."
---

# Git Branching Skill

Standardized branch naming and creation/checkout patterns for repos configured through `.teamwork/project.json`.

## When to Use This Skill

This skill activates when:

- Creating a new branch for a story or task
- Checking out an existing branch
- Resolving branch naming conventions from an ADO story ID

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds with `ado` on the first line. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

## Resolve Branch Pattern

1. Read `.teamwork/project.json`.
2. Find the repository matching the current workspace (the `origin` remote's repo name)
3. Use the `branchPattern` field from that repository entry
4. If `branchPattern` is not set, default to `{story-id}-{slug}`

## Template Variables

| Variable | Source | Example |
|---|---|---|
| `{story-id}` | ADO work item ID | `12345` |
| `{slug}` | 2–4 words from the story title, lowercase, hyphenated | `add-cost-pipeline` |
| `{member-name}` | Current user's `shortName` from `.teamwork/team.json` | `jane` |

## Create vs Reuse

- If a branch already exists for the work item, check it out instead of creating a new one
- Check before creating, with a pattern anchored at the start of the branch name. Do not search for the story ID as a substring: story `1234` would match `51234-fix-login` and `12345-cost-pipeline`. Fill the resolved `branchPattern` with the story ID and a `*` for the slug, and list local and remote branches that match:

```bash
git fetch origin
git branch -a --list "{story-id}-*" "origin/{story-id}-*"
```

For a pattern with a prefix such as `user/{member-name}/{story-id}-{slug}`, put the same prefix in both globs (`"user/jane/{story-id}-*"` and `"origin/user/jane/{story-id}-*"`). Check out only a branch the listing shows. If the same branch appears locally and on `origin`, use the local one.

## Branch Creation

```bash
git checkout -b {resolved-branch-name}
```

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

Reference the work item ID in every commit message as `(#{id})`. The rest of the message format (imperative mood, length, body) is in `axiom-engineering:git-workflow`.

```text
Add regional cost aggregation pipeline (#12345)

Implements bronze-to-silver transformation per acceptance criteria.
```
