# Azure DevOps setup

## Resolve the repository

Parse `git remote get-url origin` into organization, project, and repository. These forms are valid (the project may be URL-encoded, so decode it):

- `https://{org}@dev.azure.com/{org}/{project}/_git/{repo}`
- `https://dev.azure.com/{org}/{project}/_git/{repo}`
- `git@ssh.dev.azure.com:v3/{org}/{project}/{repo}`

Use saved Azure DevOps organization, project, and repository values when available. If setup needs a value that neither the saved settings nor the remote identifies, ask for it. An `origin` on another host leaves the saved Azure DevOps settings usable. A complete existing project file needs no project lookup to add a hook or vault link.

## Collect missing project settings

The shape is in [`assets/project.json`](../assets/project.json). Use the `azure-devops` MCP server (`mcp__azure-devops__{tool}`) for the rest:

1. **Project GUID:** `core_list_projects` with `projectNameFilter` set to the project name; take the entry whose name matches exactly
2. **Repository GUID:** `repo_repository` `get` with `project` and `repositoryNameOrId`
3. **Team:** `core_list_project_teams` with `mine: true`. If the engineer is on more than one team, ask which. If on none, ask for the team name
4. **Area path:** `work` `get_team_settings` with `project` and `team` returns the team's default area path. Store it as `areaPath`. It is often nested or named differently from `{project}\{team}`, and work items created outside it do not show on the team's board. If the call does not return one, ask the engineer for it. Never build it from the project and team names
5. **Board:** the team's board has the team's name unless the engineer says otherwise
6. **Board column field and in-progress column:** the Kanban column field is a per-board reference name that looks like `WEF_{guid}_Kanban.Column`. Read one work item that is on the board with `wit_work_item` `get` and `expand: "Fields"`, and find the field name that ends in `_Kanban.Column`. If there is not exactly one such field, or no work item to read, ask for it. Ask for the name of the column that means "in progress", and offer `In Progress` as the default
7. Set `default: true` on the project, repository, and board, and `branchPattern` to `{story-id}-{slug}`

The template sets `"provider": "ado"`. For an existing file, collect only the values needed for missing keys under the shared settings rules. Preserve the Azure DevOps shape and defaults.

## Fill a missing roster

[`assets/team.json`](../assets/team.json) is the empty file (`{"members": []}`), and [`assets/team-member.json`](../assets/team-member.json) is the template for one entry in `members`. The server has no tool that lists a team's members, so ask the engineer which people to add, by name or email. For each person, fill a copy of the member template:

1. Call `core_get_identity_ids` with the name or email. Use the identity it returns for `adoId`, `displayName`, and `email`. If it returns more than one match, ask which
2. `shortName` defaults to the lowercase first name. Show it and let the engineer change it. It must be unique in the file
3. `role` is asked per person, because ADO does not hold it. The `axiom-repos:pull-requests` skill prefers the role `Principal Engineer` when it recommends a reviewer

Put each filled entry in `members`. Never write the template's placeholder text into the repo: every field of every entry must hold a real value.

If the engineer would rather start with no members, write [`assets/team.json`](../assets/team.json) as it is. Skills that need a person will then ask for them.

Use `adoId` for the identity. Omit the `githubLogin` placeholder from Azure DevOps entries.
