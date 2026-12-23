---
name: ado-project
description: "Interact with Azure DevOps boards, work items, pull requests, iterations, and pipelines. Use when: querying board items, reviewing PRs, checking iteration status, managing work items, creating PRs, or asking about ADO project state. Activates for ADO, board, work items, sprint, iteration, backlog, PR review requests."
---

# ADO Project Skill

Interact with Azure DevOps **boards**, **work items**, **pull requests**, **iterations**, and **pipelines** for any repo that has a `.teamwork/project.json`.

## When to Use This Skill

This skill activates when:

- User asks about ADO board items, stories, insights, risks, or backlog
- User wants to review or list pull requests
- User asks about sprint/iteration status or work items
- User wants to check what's assigned to them
- User mentions ADO, Azure DevOps, board, work items, or PRs

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds with `ado` on the first line. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

## Load the provider reference

Only after the check returns `ado`, read [references/ado.md](references/ado.md) before any operation. It holds the connection details, the 27 operations and their tools, the interactive workflows, the PR vote values, work item search by person, PR comment formatting, and tips.

## Prerequisites

### `.teamwork/project.json`

Each solution repo has a `.teamwork/project.json` with its ADO connection details. **Read this file before making any ADO MCP calls** to resolve organization, project, team, repository, and board values.

The file supports multiple ADO projects, each with multiple repositories and boards. Every level has a `default` flag:

```json
{
  "organization": "myorg",
  "tenant": "00000000-0000-0000-0000-000000000000",
  "projects": [
    {
      "name": "MyProject",
      "guid": "00000000-0000-0000-0000-000000000000",
      "team": "My Team",
      "areaPath": "MyProject\\My Team",
      "default": true,
      "repositories": [
        {
          "name": "my-repo",
          "guid": "00000000-0000-0000-0000-000000000000",
          "default": true,
          "branchPattern": "{story-id}-{slug}"
        },
        {
          "name": "other-repo",
          "guid": "11111111-1111-1111-1111-111111111111",
          "default": false,
          "branchPattern": "user/{member-name}/{story-id}-{slug}"
        }
      ],
      "boards": [
        {
          "name": "My Team",
          "default": true,
          "columnField": "WEF_00000000000000000000000000000000_Kanban.Column",
          "columns": { "inProgress": "In Progress" }
        }
      ]
    }
  ]
}
```

`tenant` is optional: the org's Microsoft Entra tenant ID. `axiom-ado:story-author` passes it to `az` so the token is for the org, even when `az`'s default tenant is another one.

**Resolution rules:**

- Resolve **project** first: use the entry with `"default": true` in `projects[]` unless the user specifies otherwise
- Within the resolved project, use `"default": true` entries for **repository** and **board**
- Always prefer the repository **GUID** for `repositoryId` parameters (name-based lookup requires `project` too, and some tools error without the GUID)
- If the user names a specific project, repo, or board, match it against the arrays by `name`
- When switching projects, all dependent values (team, repo, board, area path) come from the new project entry

### `.teamwork/team.json`

Team roster with members' identities. When the user refers to a person by first name, short name, display name, or email, load their full identity from this file before making API calls. If the file does not exist, offer `axiom-ado:init-solution`.

```json
{
  "members": [
    {
      "shortName": "jane",
      "displayName": "Jane Smith",
      "email": "jane.smith@example.com",
      "adoId": "00000000-0000-0000-0000-000000000000",
      "role": "developer"
    }
  ]
}
```

**Person-resolution rules** (match is case-insensitive; checked in order):

1. `shortName`, for example `"jane"`
2. `email`, for example `"jane.smith@example.com"`
3. `displayName`, for example `"Jane Smith"`
4. `adoId`, a GUID

When no match is found, surface the available `shortName` values so the user can correct the input.

> **Security**: `team.json` holds names and email addresses. It lives only in a solution repo, never in the marketplace.
>
> **Note**: `axiom-ado:story-author` reads this file to resolve an `assigned_to` short name or display name to an email before setting `System.AssignedTo`. Read it yourself only for interactive lookups, such as choosing a PR reviewer.

## When the user specifies a non-default project or repository

If the user names a specific **project** (for example, "show PRs in OtherProject"), match the name against `project.json → projects[]` and use that entry's team, repositories, and boards instead of the default project.

If the user names a specific **repository**, match the name against the current project's `repositories[]` and use that entry's GUID instead of the default.
