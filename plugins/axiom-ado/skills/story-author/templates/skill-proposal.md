---
type: skill-proposal
title_pattern: "^\\[SKILL\\] .+"
title_hint: "Prefix with [SKILL]; name and one-line purpose"
required_sections:
  - Skill Name
  - Purpose
  - Activation Triggers
tags:
  - skill-proposal
requires_acceptance_criteria: true
acceptance_criteria_template: |
  - [ ] `SKILL.md` created with frontmatter, description, and workflow
  - [ ] Skill activates on listed trigger keywords
  - [ ] Consuming agents produce correct output using the skill
  - [ ] Project override mechanism documented (if applicable)
ado:
  work_item_type: "User Story"
github:
  issue_type: "Task"
---
## Skill Name

{skill_name}

## Purpose

{purpose}

## Activation Triggers

{triggers}

## Consumed By

{consumers}

## Key Capabilities

- {capability_1}
- {capability_2}
- {capability_3}

## Project-Specific Overrides

{overrides}

## Dependencies

- MCP tools required: {mcp_tools}
- Other skills: {other_skills}
