---
type: design
status: draft
summary: The bed board shows one row per bed, grouped by unit, with the next action first.
owner: Dana Whitfield
created: 2026-10-10
tags: [area/board]
implements:
  - "[[REQ-002-board-load-time]]"
---

# Board layout

## TL;DR
- One row per bed, grouped by unit.

## Problem
Nurses scan the board for the next action. Today they read every column first.

%% QUESTION: Does the board need to work on a phone? %%

## Goals
- Show the next action in the first column.

%% REVIEW: Goals are vague. Add a number for how fast a nurse finds a bed. %%

## Design
Rows are grouped by unit. Each row shows bed, patient initials, and next action.

%% PROMPT: Write the Claude Design prompt for this board. The design system is Cashmere. %%

%% ACCEPT %%

## Open questions
- [ ] Who owns the unit order?

## Log
[[board-layout.log]]
