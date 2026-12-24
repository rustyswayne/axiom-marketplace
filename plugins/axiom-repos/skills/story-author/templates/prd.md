---
type: prd
title_pattern: "^(?!\\[).+"
title_hint: "Feature or epic title; no bracketed prefix"
required_sections:
  - Summary
  - Problem Statement
  - Goals
tags:
  - prd
requires_acceptance_criteria: true
acceptance_criteria_template: |
  - [ ] {ac_1}
  - [ ] {ac_2}
  - [ ] {ac_3}
ado:
  work_item_type: "Feature"
github:
  issue_type: "Feature"
---
## Summary

{summary}

## Problem Statement

{problem}

## Goals

- {goal_1}
- {goal_2}
- {goal_3}

## Non-Goals / Out of Scope

- {non_goal_1}
- {non_goal_2}

## User Stories

| # | As a... | I want to... | So that... |
|---|---------|-------------|-----------|
| 1 | {role_1} | {action_1} | {benefit_1} |
| 2 | {role_2} | {action_2} | {benefit_2} |

## Design

### Architecture

{architecture}

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| {decision_1} | {choice_1} | {rationale_1} |

## Dependencies

- {dependency_1}
- {dependency_2}

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| {risk_1} | {l_1} | {i_1} | {mitigation_1} |

## Success Metrics

- {metric_1}
- {metric_2}
