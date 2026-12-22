---
type: epic
work_item_type: "Epic"
title_pattern: "^(?!\\[).+"
title_hint: "The epic's goal, as its vault note names it; no bracketed prefix"
required_sections:
  - Goal
  - Changes
tags:
  - epic
requires_acceptance_criteria: false
---
## Goal

{goal}

## Why

{why}

## Changes

The changes toward this goal, in the order they merge. Each change's story is a child of this Epic.

{changes}

## Design

{design}
