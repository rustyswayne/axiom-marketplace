---
name: story-author
description: "Create or update ADO work items (User Story, Bug, Agent Refinement, Skill Proposal, PRD) with consistent shape and markdown-rendered descriptions. Use when: creating any work item from a conversation, drafting bugs, capturing plans, authoring PRDs, or fixing inconsistent work-item formatting. Activates for create story, create bug, file bug, capture plan, write story, new work item, ADO work item, story-author."
---

# Story-Author Skill

Single source of truth for creating and formatting ADO work items. Work-item **writes** go through the Markdown-capable REST helper at [`scripts/wit_write.py`](scripts/wit_write.py), a standard-library script that needs no package feed. The skill owns the templates and the consistent work-item shape; the helper performs the write with the correct field format.

> **Do not write work-item prose through the `azure-devops` MCP `wit_work_item_write` tool.** Through that server, `System.Description` and `Microsoft.VSTS.Common.AcceptanceCriteria` have been stored as **HTML** regardless of the `format` option, so Markdown renders as literal text (broken headings, lists, checkboxes, code spans). ADO *does* support Markdown for these fields, but only when the PATCH also sets `/multilineFieldsFormat/<field>` to `markdown`, which the helper does. MCP **read** tools (`wit_work_item` `get`, `wit_query` `wiql`, and so on) are fine. `wit_work_item` `get` under-reports the format as an empty `multilineFieldsFormat: {}`, so to confirm a write, GET the item through the REST API at `api-version=7.1` and check that the field shows `markdown`.
>
> The HTML problem is specific to the **Markdown prose fields** (`System.Description`, `Microsoft.VSTS.Common.AcceptanceCriteria`). Changing **non-prose** fields the helper doesn't manage, such as `System.State`, through `wit_work_item_write` `update` is fine, since those values aren't Markdown-rendered.

## When to Use This Skill

This skill activates when the user asks to:

- Create or update any ADO work item from chat
- File a bug ("file a bug", "report a bug")
- Capture the current plan into a story
- Author a PRD's feature and child stories
- Propose a new skill or agent refinement

## Resolve the provider first

Before running this workflow, find the checkout root with `git rev-parse --show-toplevel` and run the provider check from that root. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the working directory at the checkout root.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check exits successfully and prints `ado`. Otherwise report its guidance and stop before contacting a repository service. If the check itself cannot run, report the error and stop.

## Prerequisites

- **`uv`**, which runs the helper. The helper uses only the Python standard library, so it needs no package feed, no feed credential, and no project `.venv`
- **A credential, one of:**
  - **An `az` login** (recommended): the helper runs `az account get-access-token` for Azure DevOps and uses that token. Nothing is stored. Check with `az account show`. When `az`'s default tenant is not the org's tenant, set `tenant` (the tenant ID) at the top level of `.teamwork/project.json`
  - **`ADO_PAT`**, used when there is no `az` login, or once when ADO refuses the `az` token: a PAT with work-item write scope, in the environment or in a git-ignored `.env` at or above the repo root (the helper loads `.env` automatically). Never echo the PAT
  - With neither, the helper stops and names both. Offer `az login` first
- **`.teamwork/project.json`** supplies `organization`, the default `project`, and its `areaPath` (or its `team`, from which the area path is derived as `"{project}\\{team}"`). Do not guess these values.

MCP read tools may be used to fetch and verify work items, but **not** for writes.

## Template Types

| Type | `workItemType` | Use for |
|---|---|---|
| `user-story` | User Story | Standard work; default for capture-plan |
| `bug` | Bug | Defect reports; title must be `[BUG] ...` |
| `agent-refinement` | User Story | Behavior change to an existing agent or skill |
| `skill-proposal` | User Story | New chat skill |
| `prd` | Feature | Feature-level PRD with child stories |
| `epic` | Epic | A design vault's epic: one goal, with each change's story as its child |

## Templates

Templates live alongside this skill in [`templates/`](templates/). Each is a markdown file with YAML frontmatter that drives the work-item shape:

- `title_pattern`: regex the title must match
- `title_hint`: human hint for composing the title
- `work_item_type`: the ADO `workItemType` to create
- `body_field`: the spec key that holds the filled body. Omitted means `description` (`System.Description`). `repro_steps` means `Microsoft.VSTS.TCM.ReproSteps`, which is what a Bug's form shows (the Bug type here has no Acceptance Criteria field)
- `description_template`: markdown for `System.Description` when `body_field` is not `description`. A Bug uses it for a one or two sentence `{summary}`, so the Description is not empty in lists and queries while the full body is in Repro Steps
- `required_sections`: `##` headings that must appear in the body
- `tags`: default tags applied to the work item
- `requires_acceptance_criteria`: when true, AC is mandatory. A type with no Acceptance Criteria field sets it to false and has no `acceptance_criteria_template`
- `acceptance_criteria_template`: bullet skeleton for the AC field
- body: markdown with `{placeholder}` markers to fill

**Solution overrides:** if `.teamwork/templates/{type}.md` exists, use it in place of the bundled `templates/{type}.md`. A solution adds an override only when its work items need a different shape.

## Workflow

### Step 1: Pick a template

Choose the type that matches the work being captured.

### Step 2: Read the template

Read `.teamwork/templates/{type}.md` if present, otherwise `templates/{type}.md` from this skill. Note the `title_pattern`, `required_sections`, `work_item_type`, default `tags`, `requires_acceptance_criteria`, `acceptance_criteria_template`, and every `{placeholder}` in the body.

### Step 3: Assemble the draft

Fill every `{placeholder}` in the body to produce the **body markdown** (the spec's `description`, or the `body_field` the template names). When the template has a `description_template`, fill it to produce the spec's `description`. When it has an `acceptance_criteria_template`, fill it to produce the **acceptance-criteria markdown**. Compose a title that satisfies `title_pattern` (for example `[BUG] ...` for bugs, no bracket prefix for user-story and prd).

Merge tags: template `tags` plus any extra tags the user requests, de-duplicated.

### Step 4: Resolve routing metadata

- **Project:** the default project's `name` from `.teamwork/project.json`
- **Area path:** the default project's `areaPath` from `.teamwork/project.json`, or `"{name}\\{team}"` when it has none
- **Assignee (optional):** resolve a short name or display name to an email through `.teamwork/team.json` before setting `System.AssignedTo`

### Step 5: Validate

Before showing the draft, check:

- Title matches `title_pattern`
- Every `required_sections` heading is present in the body
- When `requires_acceptance_criteria` is true, the AC is non-empty. When it is false, do not send `acceptance_criteria`: ADO rejects a field the work item type does not have
- No unfilled `{placeholder}` markers remain anywhere, including in the `description_template`

Fix any failure before proceeding.

### Step 6: Confirm with the user

Present the assembled draft (title, filled body, and AC) inline in chat before any write:

```text
### Draft work item

**Type**: User Story
**Title**: Add /healthz metrics endpoint

**Description**:
## Summary
...
## Acceptance Criteria
- [ ] ...
```

Ask the user to **Approve**, **Edit**, or **Cancel**. Never write to ADO without explicit approval in the same turn.

### Step 7: Write through the REST helper (Markdown-correct)

Keep the assembled Markdown **as Markdown**. Do not convert it to HTML. Write it with [`scripts/wit_write.py`](scripts/wit_write.py), which PATCHes the work item and sets `/multilineFieldsFormat/<field>` to `markdown` so headings, lists, checkboxes, and code spans render correctly.

Build a JSON spec with one or more `operations` and pass it with `--input` (or on stdin):

```json
{"operations": [
  {"action": "create", "work_item_type": "User Story", "title": "Add /healthz endpoint",
   "description": "## Summary\n…", "acceptance_criteria": "- [ ] …",
   "tags": ["api"], "parent_id": 123456, "assigned_to": "user@example.com"},
  {"action": "update", "id": 123457, "description": "…", "acceptance_criteria": "…"}
]}
```

Then run it from the repo root, so `.teamwork/project.json` and `.env` are found:

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/scripts/wit_write.py" --input spec.json
```

| Spec key | Maps to | Notes |
|---|---|---|
| `title` | `System.Title` | plain text |
| `description` | `System.Description` | **Markdown** (format set automatically) |
| `acceptance_criteria` | `Microsoft.VSTS.Common.AcceptanceCriteria` | **Markdown**; omit when N/A, and never for a Bug |
| `repro_steps` | `Microsoft.VSTS.TCM.ReproSteps` | **Markdown**; the body of a Bug (`body_field: repro_steps`), written by a second request after the item is created or updated. If that request fails, the result carries the item's `id` and an `error` saying so: do not create the Bug again, retry only the `repro_steps` with an `update` |
| `tags` | `System.Tags` | create only; list of strings (joined with `"; "`) |
| `assigned_to` | `System.AssignedTo` | email; omit when none |
| `work_item_type` | the ADO type | create only; from template frontmatter; defaults to `User Story` |
| `parent_id` | parent link | create only; added as `Hierarchy-Reverse`; set on the **child** create |

`System.AreaPath` is the project entry's `areaPath` in `.teamwork/project.json`, or `"{project}\\{team}"` when `areaPath` is not set. Do not set it in the spec. Avoid raw control characters in the JSON. If the Markdown is large or has many quotes and backticks, assemble the spec with a tiny Python builder using triple-quoted strings instead of hand-escaping JSON.

For **parent linkage** (for example a PRD): run the helper once to create the Feature, read its `id` from the JSON output, then run it again with each child's `parent_id` set to that id. One spec cannot do both, because the Feature's id does not exist until the Feature is created.

The helper attempts every operation and always prints the whole `results` array, with an `error` on any operation that failed. After a run, read **every** result. Do not re-run operations that succeeded: they would create duplicates. Re-run only the failed ones.

**An epic from a design vault:** create the Epic with the `epic` template, read its `id`, and put it in the epic note's `ado`. A change's story created after that gets `parent_id` set to the Epic. A story that already exists gets its parent through `wit_work_item_link_write` (link type `parent`), because an `update` cannot set `parent_id` and a link is not a prose field.

### Step 8: Update an existing work item

Use an `update` operation with the work item `id` plus only the fields that change: `title`, `description`, `acceptance_criteria`, `repro_steps`, and `assigned_to`. The helper sends a `replace` for each supplied field and re-asserts `markdown` format, so updates stay Markdown-correct. An update with any other key (`tags`, `parent_id`, `work_item_type`) fails with an `error` naming the key, so nothing is silently dropped. Change tags or state with `wit_work_item_write` `update`, which is fine for non-prose fields.

### Step 9: Verify and surface the result

The helper prints `{"results": [{"action", "id", "web_url"}, …]}`. Surface the `web_url` values to the user. To confirm the format persisted, GET through the REST API at `api-version=7.1` and check that the field shows `markdown`.

## Output Standards

- **Always** write prose fields through `scripts/wit_write.py`, never the MCP `wit_work_item_write` tool
- **Always** present the rendered draft and get explicit approval before writing
- **Markdown for prose fields:** `System.Description` and `Microsoft.VSTS.Common.AcceptanceCriteria` are written as Markdown with `multilineFieldsFormat: markdown`. Keep templates and stored values both in Markdown
- Honor solution template overrides at `.teamwork/templates/{type}.md`

## Live Writes: Run from the Top-Level Agent Only

Work-item creation and updates write to ADO. **Never delegate the write to a subagent**: subagents may report fabricated IDs, titles, or URLs. Run the helper from the top-level agent and read the real id and url from its JSON output.

## Reference

- Templates: [`templates/`](templates/) (this skill); solution overrides at `.teamwork/templates/`
- Write helper: [`scripts/wit_write.py`](scripts/wit_write.py), a Markdown-correct create and update through the ADO REST API (a JSON Patch that sets `multilineFieldsFormat: markdown`)
- MCP tools that are fine to use: the read tools `wit_work_item` (`get`, `get_batch`) and `wit_query` (`wiql`), and `wit_work_item_comment_write` (`add`) to comment on an item. **Avoid** `wit_work_item_write` for prose fields
