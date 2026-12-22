---
type: bug
work_item_type: "Bug"
title_pattern: "^\\[BUG\\] .+"
title_hint: "Prefix with [BUG]; describe the defect"
body_field: repro_steps
description_template: |
  {summary}
required_sections:
  - Repro Steps
  - Expected Behavior
  - Actual Behavior
  - Fix Verification
tags:
  - bug
requires_acceptance_criteria: false
---
## Repro Steps

1. {step_1}
2. {step_2}
3. {step_3}

## Expected Behavior

{expected}

## Actual Behavior

{actual}

## Environment

- Branch: {branch}
- Component: {component}

## Severity

{severity}

## Additional Context

{context}

## Fix Verification

- [ ] Defect no longer reproducible following the repro steps
- [ ] Regression test added to prevent recurrence
