# Story Writes on Azure DevOps

The templates, draft, validation, and approval steps are in the skill's `SKILL.md`. The sections below carry out its routing and write steps on Azure DevOps. `<skill-dir>` stands for the story-author skill's folder, the one that holds `SKILL.md`. Replace it with its absolute path, and do not `cd` there.

> **Do not write work-item prose through the `azure-devops` MCP `wit_work_item_write` tool.** Through that server, `System.Description` and `Microsoft.VSTS.Common.AcceptanceCriteria` have been stored as **HTML** regardless of the `format` option, so Markdown renders as literal text (broken headings, lists, checkboxes, code spans). ADO *does* support Markdown for these fields, but only when the PATCH also sets `/multilineFieldsFormat/<field>` to `markdown`, which the helper does. MCP **read** tools (`wit_work_item` `get`, `wit_query` `wiql`, and so on) are fine. `wit_work_item` `get` under-reports the format as an empty `multilineFieldsFormat: {}`, so to confirm a write, GET the item through the REST API at `api-version=7.1` and check that the field shows `markdown`.
>
> The HTML problem is specific to the **Markdown prose fields** (`System.Description`, `Microsoft.VSTS.Common.AcceptanceCriteria`). Changing **non-prose** fields the helper doesn't manage, such as `System.State`, through `wit_work_item_write` `update` is fine, since those values aren't Markdown-rendered.

## Prerequisites

- **`uv`**, which runs the helper. The helper uses only the Python standard library, so it needs no package feed, no feed credential, and no project `.venv`
- **A credential, one of:**
  - **An `az` login** (recommended): the helper runs `az account get-access-token` for Azure DevOps and uses that token. Nothing is stored. Check with `az account show`. When `az`'s default tenant is not the org's tenant, set `tenant` (the tenant ID) at the top level of `.teamwork/project.json`
  - **`ADO_PAT`**, used when there is no `az` login, or once when ADO refuses the `az` token: a PAT with work-item write scope, in the environment or in a git-ignored `.env` at or above the repo root (the helper loads `.env` automatically). Never echo the PAT
  - With neither, the helper stops and names both. Offer `az login` first
- **`.teamwork/project.json`** supplies `organization`, the default `project`, and its `areaPath` (or its `team`, from which the area path is derived as `"{project}\\{team}"`). Do not guess these values.

MCP read tools may be used to fetch and verify work items, but **not** for writes.

## Field Mapping

A template's `ado.work_item_type` is the ADO `workItemType` to create, sent as the spec's `work_item_type`. Its `ado.body_field` is the spec key that holds the filled body. When the template has an `ado.description_template`, the filled summary is the spec's `description`. For `body_field`, omitted means `description` (`System.Description`), and `repro_steps` means `Microsoft.VSTS.TCM.ReproSteps`, which is what a Bug's form shows (the Bug type here has no Acceptance Criteria field). ADO rejects a field the work item type does not have.

## Resolve Routing Metadata (Step 4)

- **Project:** the default project's `name` from `.teamwork/project.json`
- **Area path:** the default project's `areaPath` from `.teamwork/project.json`, or `"{name}\\{team}"` when it has none
- **Assignee (optional):** resolve a short name or display name to an email through `.teamwork/team.json` before setting `System.AssignedTo`

## Write Through the REST Helper (Step 7)

Keep the assembled Markdown **as Markdown**. Do not convert it to HTML. Write it with [`scripts/wit_write.py`](../scripts/wit_write.py), which PATCHes the work item and sets `/multilineFieldsFormat/<field>` to `markdown` so headings, lists, checkboxes, and code spans render correctly.

Build a JSON spec with one or more `operations` and pass it with `--input` (or on stdin):

```json
{"operations": [
  {"action": "create", "work_item_type": "User Story", "title": "Add /healthz endpoint",
   "description": "## Summary\n…", "acceptance_criteria": "- [ ] …",
   "tags": ["api"], "parent_id": 123456, "assigned_to": "user@example.com"},
  {"action": "update", "id": 123457, "description": "…", "acceptance_criteria": "…"}
]}
```

Run it from the same working directory as the provider check so it finds the same settings and can look for `.env` in that directory or its parents.

```bash
uv run "<skill-dir>/scripts/wit_write.py" --input spec.json
```

| Spec key | Maps to | Notes |
|---|---|---|
| `title` | `System.Title` | plain text |
| `description` | `System.Description` | **Markdown** (format set automatically) |
| `acceptance_criteria` | `Microsoft.VSTS.Common.AcceptanceCriteria` | **Markdown**; omit when N/A, and never for a Bug |
| `repro_steps` | `Microsoft.VSTS.TCM.ReproSteps` | **Markdown**; the body of a Bug (`ado.body_field: repro_steps`), written by a second request after the item is created or updated. If that request fails, the result carries the item's `id` and an `error` saying so: do not create the Bug again, retry only the `repro_steps` with an `update` |
| `tags` | `System.Tags` | create only; list of strings (joined with `"; "`) |
| `assigned_to` | `System.AssignedTo` | email; omit when none |
| `work_item_type` | the ADO type | create only; from the template's `ado` block; defaults to `User Story` |
| `parent_id` | parent link | create only; added as `Hierarchy-Reverse`; set on the **child** create |

`System.AreaPath` is the project entry's `areaPath` in `.teamwork/project.json`, or `"{project}\\{team}"` when `areaPath` is not set. Do not set it in the spec. Avoid raw control characters in the JSON. If the Markdown is large or has many quotes and backticks, assemble the spec with a tiny Python builder using triple-quoted strings instead of hand-escaping JSON.

For **parent linkage** (for example a PRD): run the helper once to create the Feature, read its `id` from the JSON output, then run it again with each child's `parent_id` set to that id. One spec cannot do both, because the Feature's id does not exist until the Feature is created.

The helper attempts every operation and always prints the whole `results` array, with an `error` on any operation that failed. After a run, read **every** result. Do not re-run operations that succeeded: they would create duplicates. Re-run only the failed ones.

**An epic from a design vault:** create the Epic with the `epic` template, read its `id`, and put it in the epic note's `ado`. A change's story created after that gets `parent_id` set to the Epic. A story that already exists gets its parent through `wit_work_item_link_write` (link type `parent`), because an `update` cannot set `parent_id` and a link is not a prose field.

## Update an Existing Work Item (Step 8)

Use an `update` operation with the work item `id` plus only the fields that change: `title`, `description`, `acceptance_criteria`, `repro_steps`, and `assigned_to`. The helper sends a `replace` for each supplied field and re-asserts `markdown` format, so updates stay Markdown-correct. An update with any other key (`tags`, `parent_id`, `work_item_type`) fails with an `error` naming the key, so nothing is silently dropped. Change tags or state with `wit_work_item_write` `update`, which is fine for non-prose fields.

## Verify and Surface the Result (Step 9)

The helper prints `{"results": [{"action", "id", "web_url"}, …]}`. Surface the `web_url` values to the user. To confirm the format persisted, GET through the REST API at `api-version=7.1` and check that the field shows `markdown`.

## Output Standards

- **Always** write prose fields through `scripts/wit_write.py`, never the MCP `wit_work_item_write` tool
- **Markdown for prose fields:** `System.Description` and `Microsoft.VSTS.Common.AcceptanceCriteria` are written as Markdown with `multilineFieldsFormat: markdown`. Keep templates and stored values both in Markdown

## MCP Tools

The read tools `wit_work_item` (`get`, `get_batch`) and `wit_query` (`wiql`) are fine to use, and so is `wit_work_item_comment_write` (`add`) to comment on an item. **Avoid** `wit_work_item_write` for prose fields.
