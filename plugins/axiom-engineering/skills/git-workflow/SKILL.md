---
name: git-workflow
description: Generic git workflow patterns for branching, commits, and PRs. Project-specific patterns may override these.
---

# Git Workflow Skill

This skill provides guidance on git workflow patterns.

## Branch Naming

Standard branch naming patterns:

- **Feature branches:** `feature/{description}` or `{story-id}-{description}`
- **Bug fix branches:** `bugfix/{description}` or `fix/{description}`
- **Hotfix branches:** `hotfix/{description}`
- **Release branches:** `release/{version}`
- **Development branch:** `develop` or `dev`
- **Production branch:** `main` or `master`

### Slug Generation
- Use lowercase letters and hyphens
- Keep it concise but descriptive (2-4 words typical)
- Example: `feature/add-user-auth` not `feature/add_user_authentication_system`

## Commit Conventions

### Message Format
```
{action} {what} ({reference})

{optional body with why, not what}
```

### Action Verbs (Imperative Mood)
- `Add` — new feature or file
- `Update` — enhancement to existing feature
- `Fix` — bug fix
- `Refactor` — code reorganization without behavior change
- `Remove` — delete code or files
- `Document` — documentation only
- `Test` — test additions or fixes
- `Maintain` — maintenance, config, dependencies

### Examples
```
Add user authentication endpoint (#1234)

Implements OAuth2 flow with PKCE.

---

Fix race condition in cache invalidation (#1235)

The previous implementation didn't lock properly,
allowing multiple threads to invalidate simultaneously.
Now using atomic compare-and-swap.

---

Refactor payment service to use Pydantic models

No behavior change, but improves type safety.
```

### Guidelines
- First line: 50 chars or less when possible
- Use imperative mood ("Add" not "Added", "Adds")
- Explain *why*, not *what* (the diff shows what)
- Reference work items/issues in the commit message
- Keep commits atomic — one logical change per commit

## Pull Request Workflow

### Creating a PR
1. Create feature branch from stable branch (e.g., `main` or `develop`)
2. Make commits following conventions above
3. Push branch to remote
4. Create PR with clear title and description
5. Link related work items or issues
6. Assign reviewers

### PR Description
```markdown
## Description
Brief summary of what this PR does.

## Changes
- Item 1
- Item 2

## Related Issues
Fixes #123, relates to #456

## Testing
How to test these changes.
```

### Code Review
- Address all blocking feedback before merging
- Request changes if needed
- Approve when ready

## Typical Git Commands

```bash
# Create and switch to new branch
git checkout -b feature/my-feature

# Make changes, stage, commit
git add <files>
git commit -m "Add new feature"

# Push to remote
git push -u origin feature/my-feature

# Update branch with latest main
git fetch origin
git rebase origin/main

# After a rebase of a branch that is already pushed, a plain push is rejected.
# Do not run `git pull` (it merges the old commits back in) or a bare `--force`.
git push --force-with-lease

# View commit history
git log --oneline -10

# View current status
git status

# View changes
git diff

# After PR approval, complete the PR in Azure DevOps (never merge locally and push main)
az repos pr update --id <id> --status completed

# Then update local main
git checkout main
git pull
```

## Project-Specific Overrides

Check your project's CLAUDE.md or `.teamwork/workflows/` for customizations such as:
- Specific branch naming patterns
- Required commit message format
- PR approval requirements
- Branch protection rules
- Integration with work tracking system (Jira, Azure DevOps, GitHub Projects, etc.)
- Automated checks (linting, tests, builds)

The patterns above are defaults; project-specific rules take precedence.
