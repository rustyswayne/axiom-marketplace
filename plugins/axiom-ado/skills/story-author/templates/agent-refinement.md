---
type: agent-refinement
title_pattern: "^\\[REFINEMENT\\] .+"
title_hint: "Prefix with [REFINEMENT]; name the agent/skill"
required_sections:
  - Agent/Skill Affected
  - Current Behavior
  - Desired Behavior
tags:
  - agent-refinement
requires_acceptance_criteria: true
acceptance_criteria_template: |
  - [ ] Agent exhibits the desired behavior when given the reproduction prompt
  - [ ] No regression in existing agent capabilities
  - [ ] Framework documentation updated if behavior is user-facing
ado:
  work_item_type: "User Story"
github:
  issue_type: "Task"
---
## Agent/Skill Affected

{agent_or_skill}

## Current Behavior

{current}

## Desired Behavior

{desired}

## Motivation

{motivation}

## Reproduction

{reproduction}

## Proposed Changes

- [ ] {change_1}
- [ ] {change_2}
