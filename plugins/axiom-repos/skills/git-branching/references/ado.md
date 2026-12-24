# Git Branching on Azure DevOps

The branch rules are in the skill's `SKILL.md` and apply here too.

## Resolve Branch Pattern

1. Read `.teamwork/project.json`.
2. Find the repository matching the current workspace (the `origin` remote's repo name)
3. Use the `branchPattern` field from that repository entry
4. If `branchPattern` is not set, default to `{story-id}-{slug}`

`{story-id}` is the ADO work item ID, and `{slug}` comes from that story's title.

## Branch Lookup

Fill the resolved `branchPattern` with the story ID and a `*` for the slug, and list local and remote branches that match:

```bash
git fetch origin
git branch -a --list "{story-id}-*" "origin/{story-id}-*"
```

For a pattern with a prefix such as `user/{member-name}/{story-id}-{slug}`, put the same prefix in both globs (`"user/jane/{story-id}-*"` and `"origin/user/jane/{story-id}-*"`).
