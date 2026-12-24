---
name: story-author
description: "Create or update work items (User Story, Bug, Agent Refinement, Skill Proposal, PRD), as Azure DevOps work items or GitHub issues, with consistent shape and markdown-rendered descriptions. Use when: creating any work item from a conversation, drafting bugs, capturing plans, authoring PRDs, or fixing inconsistent work-item formatting. Activates for create story, create bug, file bug, capture plan, write story, new work item, ADO work item, GitHub issue, create issue, story-author."
---

# Story-Author Skill

Single source of truth for creating and formatting work items: ADO work items, or GitHub issues. The skill owns the templates, the consistent work-item shape, the draft, and the approval; the provider reference holds the field mapping and the write. **Never** write a work item before reading that reference.

## When to Use This Skill

This skill activates when the user asks to:

- Create or update any work item or GitHub issue from chat
- File a bug ("file a bug", "report a bug")
- Capture the current plan into a story
- Author a PRD's feature and child stories
- Propose a new skill or agent refinement

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds. The first line is the provider, `ado` or `github`. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

Only after the check succeeds, read the one reference for that provider before drafting: [references/ado.md](references/ado.md) or [references/github.md](references/github.md). It holds the prerequisites, the field mapping, the routing metadata, and the write, update, and verify steps.

## Template Types

| Type | `workItemType` | Use for |
|---|---|---|
| `user-story` | User Story | Standard work; default for capture-plan |
| `bug` | Bug | Defect reports; title must be `[BUG] ...` |
| `agent-refinement` | User Story | Behavior change to an existing agent or skill |
| `skill-proposal` | User Story | New chat skill |
| `prd` | Feature | Feature-level PRD with child stories |
| `epic` | Epic | A design vault's epic: one goal, with each change's story as its child |

The `workItemType` column is for ADO. A GitHub issue takes the template's `github` block.

## Templates

Templates live alongside this skill in [`templates/`](templates/). Each is a markdown file with one body and YAML frontmatter that drives the work-item shape. These fields apply to every provider:

- `title_pattern`: regex the title must match
- `title_hint`: human hint for composing the title
- `required_sections`: `##` headings that must appear in the body
- `tags`: default tags applied to the work item
- `requires_acceptance_criteria`: when true, AC is mandatory. A type with no Acceptance Criteria field sets it to false and has no `acceptance_criteria_template`
- `acceptance_criteria_template`: bullet skeleton for the AC field
- body: markdown with `{placeholder}` markers to fill

The `ado` and `github` blocks say where the content goes on each provider. Read the block for this repository's provider; its reference says what each field means.

- `ado.work_item_type`: the type of work item to create
- `ado.body_field`: the spec key that holds the filled body. Omitted means `description`
- `ado.description_template`: the short summary of a template whose body goes elsewhere. A bug uses it for a one or two sentence `{summary}`. Every provider writes this summary
- `github.issue_type`: the issue type. Omitted means no type

**Solution overrides:** if `.teamwork/templates/{type}.md` exists, use it in place of the bundled `templates/{type}.md`. A solution adds an override only when its work items need a different shape. An override may use the older flat format: read a top-level `work_item_type`, `body_field`, or `description_template` as if it were inside `ado`.

## Workflow

### Step 1: Pick a template

Choose the type that matches the work being captured.

### Step 2: Read the template

Read `.teamwork/templates/{type}.md` if present, otherwise `templates/{type}.md` from this skill. Note the `title_pattern`, `required_sections`, the provider's block, default `tags`, `requires_acceptance_criteria`, `acceptance_criteria_template`, and every `{placeholder}` in the body.

### Step 3: Assemble the draft

Fill every `{placeholder}` in the body to produce the **body markdown** When the template has an `ado.description_template`, fill it to produce the **summary**. When it has an `acceptance_criteria_template`, fill it to produce the **acceptance-criteria markdown**. Compose a title that satisfies `title_pattern` (for example `[BUG] ...` for bugs, no bracket prefix for user-story and prd).

Merge tags: template `tags` plus any extra tags the user requests, de-duplicated.

### Step 4: Resolve routing metadata

Resolve where the item goes (on ADO the project and area), the optional assignee, and any parent, as the provider reference describes.

### Step 5: Validate

Before showing the draft, check:

- Title matches `title_pattern`
- Every `required_sections` heading is present in the body
- When `requires_acceptance_criteria` is true, the AC is non-empty. When it is false, do not send `acceptance_criteria`
- No unfilled `{placeholder}` markers remain anywhere, including in the summary

Fix any failure before proceeding.

### Step 6: Confirm with the user

Present the assembled draft (title, filled body, and AC) inline in chat before any write:

```text
### Draft work item

**Type**: <the provider's type>
**Title**: Add /healthz metrics endpoint

**Description**:
## Summary
...
## Acceptance Criteria
- [ ] ...
```

Ask the user to **Approve**, **Edit**, or **Cancel**. Never write a work item without explicit approval in the same turn.

### Step 7: Write

Keep the assembled Markdown **as Markdown**. Write it as the provider reference describes.

### Step 8: Update an existing work item

Update only the fields that change, as the provider reference describes.

### Step 9: Verify and surface the result

Verify the write and give the user the item's URL, as the provider reference describes.

## Output Standards

- **Always** present the rendered draft and get explicit approval before writing
- Honor solution template overrides at `.teamwork/templates/{type}.md`

## Live Writes: Run from the Top-Level Agent Only

**Never delegate a work-item write to a subagent**: subagents may report fabricated IDs, titles, or URLs. Write from the top-level agent and read the real id and url from the output.

## Reference

- Templates: [`templates/`](templates/) (this skill); solution overrides at `.teamwork/templates/`
- Write helper: [`scripts/wit_write.py`](scripts/wit_write.py)
- Provider operations: [references/ado.md](references/ado.md), [references/github.md](references/github.md)
