# Design docs in a legacy vault

Read this when `find_vault.py` reports `layout: v1`: a vault with `Designs/` and `ADRs/` folders, dated file names, and status kept in a tag and a body line. Everything below is the legacy workflow, unchanged. For a schema v2 vault, follow `SKILL.md` of the `axiom-design:design-docs` skill, not this file.

## Vault Location

`$DESIGN_DOCS_VAULT` in this file means the vault folder: the `vault:` line that `find_vault.py` printed. Resolve it to that folder before forming a full path.

**`{project}` in the templates below** is the current repo's name: the default repository `name` in `.teamwork/project.json` when that file exists, otherwise the git repo's folder name. Write it as a wikilink, for example `[[my-project]]`.

## When to Use This Skill

Use this skill when:
- Creating a new design document or ADR
- Documenting a technical approach or architectural decision
- Capturing design rationale before implementation
- Processing inline review comments in an existing design document

## Quick Start

### 1. Determine Document Type

**Design Document** — Use for proposing solutions to a problem
- File: `$DESIGN_DOCS_VAULT/Designs/YYYY-MM-DD-{slug}.md`
- Status: Draft → In Review → Accepted
- Example: `$DESIGN_DOCS_VAULT/Designs/2026-06-15-oauth-validation-dashboard.md`

**Architecture Decision Record (ADR)** — Use for recording a decision that was made
- File: `$DESIGN_DOCS_VAULT/ADRs/ADR-NNN-{slug}.md`
- Status: Proposed → Accepted (or Deprecated/Superseded)
- Example: `$DESIGN_DOCS_VAULT/ADRs/ADR-007-auth-token-storage.md`

## Design Document Template

Use this minimal template to get started:

```markdown
---
tags:
  - status/draft
  - type/design
milestone: ""
---

# [Title]

**Status:** Draft  
**Date:** YYYY-MM-DD  
**Authors:** [your name]  
**Project:** [[{project}]]

---

## Context

Brief overview: What prompted this design work? What is the current situation and why is this needed?

## Problem Statement

What is broken, missing, or suboptimal today? Why does this need to be designed?

## Goals

- Goal 1
- Goal 2
- Goal 3

## Non-Goals

Things this design explicitly does NOT address:
- Non-goal 1

## Proposed Design

Describe your solution. Include:
- Architecture and high-level structure
- Key data flows or interactions
- API contracts or interfaces (if applicable)
- Major implementation decisions
- Trade-offs made

### Diagram (Optional)

Use Mermaid or ASCII art if it helps explain the design.

## Alternatives Considered

| Option | Pros | Cons | Why Not Chosen |
|--------|------|------|---|
| Option A | Pro 1, Pro 2 | Con 1 | Because... |
| Option B | Pro 1 | Con 1, Con 2 | Because... |

## Consequences

### Positive
- What benefits does this design bring?

### Negative
- What tradeoffs or costs does this design incur?

### Neutral
- What dependencies or assumptions are being made?

## Implementation Plan

High-level phases or milestones:

1. **Phase 1:** [Description] (~duration if known)
2. **Phase 2:** [Description] (~duration if known)

## Success Criteria

How will we know this design worked?

- Metric 1
- Metric 2

## Open Questions

Questions that still need answering:

- [ ] Question 1?
- [ ] Question 2?

## Related Documents

Link to related designs or ADRs:

- [[ADR-001-related-decision]] — Related architectural decision
- [[other-design-slug]] — Other related design

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | In Review | (when you share for feedback) |
| | Accepted | (when approved) |
```

## Markdown Formatting (Obsidian)

Follow the rules in [markdown-formatting.md](markdown-formatting.md): one line per paragraph, list item, and table row; no reflowing of paragraphs you did not change; US English. Run the checker on every vault file you created or edited:

Paths that start with `../../` are relative to the skill's folder (the one with `SKILL.md`), not to this file. Call scripts by their absolute path from the current working folder, and do not `cd` into the skill.

```bash
uv run "../../scripts/check_md_format.py" "$DESIGN_DOCS_VAULT/Designs/YYYY-MM-DD-{slug}.md"
```

## File Naming Conventions

### Design Documents

Format: `YYYY-MM-DD-{slug}.md`

- **Date:** Use the ISO 8601 date when the draft is created (today's date)
- **Slug:** 2-4 words, lowercase, hyphenated, describing the design
- **Examples:**
  - `2026-06-11-oauth-dashboard.md`
  - `2026-06-15-spark-pipeline-migration.md`
  - `2026-06-20-agent-state-management.md`

## Where to Save Your Document

Save to: `$DESIGN_DOCS_VAULT/Designs/{filename}.md`

Example path: `$DESIGN_DOCS_VAULT/Designs/2026-06-11-design-title.md`

## Workflow

### Step 1: Create Draft

1. Create the file using the template above
2. Set **Status: Draft**
3. Fill in the sections with your thoughts
4. Don't worry about perfection — drafts evolve
5. **Run the formatting check** (see [Markdown Formatting](#markdown-formatting-obsidian)) before reporting the doc as written:
   ```bash
   uv run "../../scripts/check_md_format.py" "<new doc path>"
   ```

### Step 2: Gather Feedback

1. Share the document with your team or stakeholders
2. Update based on feedback
3. Change Status to **In Review** when you're ready for formal feedback
4. Iterate on the document

### Step 3: Finalize

1. **Validate assumptions against available documentation** — before accepting, re-read every claim the design relies on (especially platform/API behavior) and confirm it against authoritative docs, source, or a quick test. Resolve all **Open Questions** and any assumption noted under **Consequences → Neutral**. **This step is mandatory and must not be skipped** — an unverified platform assumption is what invalidated the per-user-dev-pipeline-isolation design (see `2026-07-16-per-user-dev-pipeline-isolation-fix`, Status History, 2026-07-20 correction).
2. Once approved, update Status to **Accepted**
3. Create a user story in ADO using the `axiom-ado:story-author` skill to track implementation
4. Create a feature branch using the `axiom-ado:git-branching` skill, passing the new story ID to resolve the branch name from `.teamwork/project.json`
5. Keep the vault copy as the authoritative record

> **Note:** Nothing is copied to the repo. ADRs and design documents stay in the vault.

## Inline Review Comments

Use this workflow to annotate a design document with review notes, then invoke the agent to revise the document and capture the changes in a log.

### Writing a Comment

Use typed `%% ... %%` markers — Obsidian's native comment syntax (invisible in Preview mode, visible in the editor). Each marker has a prefix that tells the agent what action to take:

| Marker | Agent action |
|--------|-------------|
| `%% QUESTION: [text] %%` | Answers the question inline as a blockquote, then removes the marker |
| `%% REVIEW: [text] %%` | Revises the nearest section to address the issue, then removes the marker |
| `%% DECISION: [text] %%` | Incorporates the decision into the Consequences section, then removes the marker |
| `%% CODE: [text] %%` | Generates a conceptual (non-working) code snippet illustrating the referenced text, appends it to `_snippets/{slug}-snippets.md`, then replaces the marker with a back-link to the snippet |
| `%% ACCEPT %%` | Sets document status to `Accepted` (frontmatter tag + body field), then removes the marker |
| `%% REJECT: [reason] %%` | Sets document status to `Abandoned`, adds reason to Status History, then removes the marker |

**Examples:**
```
%% REVIEW: The migration plan jumps from Phase 1 to Phase 3 — add a testing phase. %%

%% QUESTION: Does this require a REST endpoint on Databricks, or can it be job-based? %%

%% DECISION: We will use job-based execution to avoid the REST dependency. %%

%% CODE: Show how the orchestrator submits a job-based run to Databricks. %%

%% ACCEPT %%
```

**Optional section hint** — bracket the target section name when the comment is ambiguous:
```
%% REVIEW: [Goals] These goals are too vague — add measurable criteria. %%
```

Comments inside fenced code blocks are ignored (they are code content, not review notes).

### Running the Review Pass

Say something like:
- "Process review comments in `2026-06-12-ado-shared-patterns.md`"
- "Address my inline comments in the ADO shared patterns design"

The agent will identify the document by name or ask if ambiguous.

### What the Agent Does

1. **Read** the full design document
2. **Extract** all typed `%% ... %%` markers — record each marker's type, text, and the nearest heading above it (the target section), and assign each a sequential number continuing from the highest Comment N already in the review log
3. **Act on each marker according to its type:**
   - `QUESTION` — answer inline as a blockquote; add to `Open Questions` if no answer is available
   - `REVIEW` — revise the targeted section to address the issue
   - `DECISION` — incorporate the decision into the `Consequences` section
   - `CODE` — generate a conceptual, **non-working** code snippet that illustrates the referenced text, append it as a new numbered snippet in `_snippets/{slug}-snippets.md` (create the file from the template if it doesn't exist), and leave the design doc prose unchanged
   - `ACCEPT` — update `**Status:**` to `Accepted` and change `status/draft` or `status/in-review` tag to `status/accepted`
   - `REJECT` — update `**Status:**` to `Abandoned`, add reason to Status History table, change tag to `status/abandoned`
4. **Remove** the marker from the document after processing
5. **Append a back-link** at the very end of each revised paragraph — **this step is mandatory and must not be skipped**:
   ```
   [[_discussions/{slug}-review-log#Comment N|DN]]
   ```
   For example, if the comment is Comment 8, append `[[$DESIGN_DOCS_VAULT/Designs/_discussions/refactoring-and-cleanup-review-log#Comment 8|D8]]` at the end of the last sentence of the paragraph where the replacement was made (before any trailing colon, diagram, or code block that follows).

   For a `CODE` marker, append a **snippet** back-link instead, pointing at the generated snippet (immediately before the `DN` review-log link if both apply):
   ```
   [[_snippets/{slug}-snippets#Snippet M|SM]]
   ```
   For example, if the marker produced Snippet 3, append `[[$DESIGN_DOCS_VAULT/Designs/_snippets/refactoring-and-cleanup-snippets#Snippet 3|S3]]` at the end of the sentence that referenced the concept.
6. **Write** the revised document in a single pass (not one write per comment)
7. **Update the review log** — append a new session block to `{slug}-review-log.md`, or create it from the template below if it doesn't exist yet
8. **Run the formatting check** on the design doc and every companion file touched (see [Markdown Formatting](#markdown-formatting-obsidian)). Revised paragraphs must stay one-line; do not reflow the paragraphs you didn't touch:
   ```bash
   uv run "../../scripts/check_md_format.py" "<design doc>" "<review log>" "<snippets>"
   ```
9. **Report** to the user: how many comments were processed and a brief summary of each change

**Edge cases:**

| Situation | Agent behavior |
|-----------|----------------|
| No `%% ... %%` markers found | Report immediately; touch no files |
| Ambiguous target (no heading above comment) | Infer target by keyword; note "inferred" in log; confirm with user |
| Comment requests a wikilink | Add `[[link]]` if target exists in vault; `[[TBD-link]]` if not, noted in log |
| Comment inside a fenced code block | Skip — treat as code content, not a review note |
| Unknown marker prefix (no type keyword) | Treat as `REVIEW` and note assumption in log |
| `CODE` marker, no snippets file yet | Create `{slug}-snippets.md` from the snippets template, then add Snippet 1 |
| `CODE` marker, language unclear | Infer the language from design context; if none fits, use a language-agnostic pseudocode block and note the assumption in the snippet's **Notes** |
| First review session | Create `{slug}-review-log.md` from template |
| Subsequent review sessions | Append new session block only; do not overwrite existing log |

### Review Log

**Name:** `{slug}-review-log.md` — strip the `YYYY-MM-DD-` prefix and `.md` suffix from the design doc filename.

**Location:** `$DESIGN_DOCS_VAULT/Designs/_discussions/` — always. Never place review logs in `Designs/` directly.

Example: `$DESIGN_DOCS_VAULT/Designs/2026-06-12-ado-shared-patterns.md` → `$DESIGN_DOCS_VAULT/Designs/_discussions/ado-shared-patterns-review-log.md`

**Linking:** After creating the review log:

1. Add a wikilink to the design doc's **Related Documents** section:
   ```
   - [[_discussions/{slug}-review-log]] — Review log for this document
   ```
2. For each closed open question (`- [x]`), append a link to the corresponding review log entry:
   ```
   - [x] The question text — **Answer.** [[_discussions/{slug}-review-log#Comment N]]
   ```

**Template:**

```markdown
---
tags:
  - status/active
  - type/review-log
---

# Review Log: [Design Title]

**Design Document:** [[YYYY-MM-DD-{slug}]]
**Project:** [[{project}]]
**Review Log Created:** YYYY-MM-DD

This file records inline review comments and the changes made in response.
Appended across multiple review sessions. Comments are removed from the design
doc after being addressed.

---

## Session: YYYY-MM-DD

### Comment 1

**Target Section:** [Nearest heading, or "Inferred from context"]
**Original Comment:**

> [exact %% ... %% text, verbatim]

**Change Made:**

[1–3 sentence summary of what was revised, added, removed, or converted to an open question]

---

### Comment 2

**Target Section:** [Section heading]
**Original Comment:**

> [exact comment text]

**Change Made:**

[Summary of change]
```

## Code Snippets

Code snippets are **conceptual, non-working examples** — illustrative pseudocode or sketches that clarify an idea in the design document. They are not meant to compile, run, or be copied into production. They are generated on demand via the `%% CODE: ... %%` marker (see [Inline Review Comments](#inline-review-comments)) and live alongside their design doc the same way review logs do.

**Name:** `{slug}-snippets.md` — strip the `YYYY-MM-DD-` prefix and `.md` suffix from the design doc filename, then append `-snippets`.

**Location:** `$DESIGN_DOCS_VAULT/Designs/_snippets/` — always. Never place snippet files in `Designs/` directly. One snippets file per design, holding all of its numbered snippets.

Example: `$DESIGN_DOCS_VAULT/Designs/2026-06-12-ado-shared-patterns.md` → `$DESIGN_DOCS_VAULT/Designs/_snippets/ado-shared-patterns-snippets.md`

### Generating a Snippet

When processing a `%% CODE: [text] %%` marker:

1. Read the marker text and the surrounding design context to understand what concept the snippet should illustrate.
2. Assign the next sequential snippet number (`Snippet M`), continuing from the highest already in the snippets file.
3. Write a **conceptual** snippet — favor clarity over completeness; elide boilerplate; use `...` for omitted detail. Open the fenced block with a comment such as `// conceptual example — not working code`.
4. Append the snippet to `{slug}-snippets.md` (create the file from the template below on first use).
5. Replace the marker in the design doc with a back-link to the snippet: `[[_snippets/{slug}-snippets#Snippet M|SM]]`.

### Linking

After creating the snippets file, add a wikilink to the design doc's **Related Documents** section (once, on first creation):

```
- [[_snippets/{slug}-snippets]] — Conceptual code snippets for this document
```

**Template:**

````markdown
---
tags:
  - status/active
  - type/code-snippets
related_design: "[[YYYY-MM-DD-{slug}]]"
---

# Code Snippets: [Design Title]

**Design Document:** [[YYYY-MM-DD-{slug}]]
**Project:** [[{project}]]
**Snippets Created:** YYYY-MM-DD

Conceptual, **non-working** code snippets that illustrate ideas in the design
document. These are sketches for understanding — not runnable code. Each snippet
is referenced from the design doc via a `[[#Snippet M|SM]]` back-link.

---

## Snippet 1

**Source Text:** [the design-doc text or concept that prompted this snippet]
**Referenced From:** [nearest heading in the design doc]

```text
// conceptual example — not working code
...
```

**Notes:** [optional: what the snippet illustrates, assumptions, what was elided]
````

## Obsidian Tips

If using Obsidian to edit the vault:

- **Link to other docs:** Use `[[ADR-001-slug]]` or `[[2026-06-11-slug]]` to create backlinks
- **Link to sections:** Use `[[ADR-001#Decision]]` for section-level links
- **Link to a snippet:** Use `[[_snippets/{slug}-snippets#Snippet M|SM]]` to reference a conceptual code snippet
- **Use tags:** Add `#design`, `#adr`, `#team`, etc. to help filter and discover
- **Graph view:** Shows relationships between your design docs and decisions

## Common Patterns

### Keep It Simple

- Focus on **why** you're proposing this, not just what
- 2-3 paragraphs for Overview is usually enough
- 3-5 alternatives in the table is typical
- Open questions are OK — not everything needs to be decided upfront

### Link to Related Decisions

When you reference an ADR or another design, use Obsidian links:
```markdown
This design builds on [[ADR-003-agent-model-selection]] which established...
```

### Use Status Progression

Update both the `**Status:**` field in the doc body **and** the `tags:` block in the YAML frontmatter together.

```
Status: Draft          tag: status/draft        → Still thinking through details
Status: In Review      tag: status/in-review    → Ready for feedback from team
Status: Accepted       tag: status/accepted     → Decision made, ready to implement
Status: Implementing   tag: status/implementing → Work in progress against this design
Status: Done           tag: status/done         → Implemented and closed out
Status: Abandoned      tag: status/abandoned    → Not moving forward (keep for history)
Status: Superseded     tag: status/superseded   → Replaced by a newer doc or ADR
```

ADRs use `status/proposed` as their initial tag instead of `status/draft`.

## Best Practices

1. **Write for discoverability** — Future readers won't have context; explain the why
2. **Link related decisions** — Use `[[link]]` syntax to connect to ADRs and other designs
3. **Be honest about trade-offs** — Don't hide the downsides of your approach
4. **Include examples** — Concrete examples help readers understand faster
5. **Update regularly** — Change status and add notes as the design evolves
6. **Keep it readable** — Tables, bullet points, and headings make docs scannable

## ADR Conflict Detection

Before implementing any plan that touches an existing architectural decision, check `$DESIGN_DOCS_VAULT/ADRs/` for relevant ADRs.

**If a conflict is detected:**

1. **STOP immediately.** Do not proceed with the implementation.
2. **Call out the conflict explicitly.** Name the ADR by number and title.
3. **Describe the conflict clearly.** State what the ADR requires vs. what the proposed plan does.
4. **Present two options and ask the user to decide:**
   - **Option A — Override the ADR:** Draft a superseding ADR; update the old ADR's status to `Superseded by ADR-NNN`.
   - **Option B — Revise the plan:** Adjust the implementation approach to align with the existing decision.
5. **Do not proceed** until the user explicitly chooses an option.

When to check ADRs: before changing agent model selection, modifying shared orchestration patterns, adding or removing infrastructure dependencies, changing error handling or retry strategy, or altering cross-package interfaces.

## Design-to-ADR Promotion

When a design is accepted and represents a decision that will constrain future choices, promote it to an ADR.

### Promotion Workflow

1. **Confirm the design is accepted** — Status must be `Accepted` with all comments resolved.
2. **Determine if an ADR is warranted** — ADRs are for decisions that constrain future implementation, not every design. If in doubt, ask the user.
3. **Create the ADR:**
   - Read `$DESIGN_DOCS_VAULT/ADRs/` to find the next sequence number
   - Create `$DESIGN_DOCS_VAULT/ADRs/ADR-NNN-{slug}.md` using the ADR template
   - Set status to `Proposed` while under discussion; `Accepted` once confirmed
   - Map design sections to ADR sections: Context → Context, key decisions from Proposed Design → Decision, Consequences → Consequences, Alternatives Considered → Alternatives Considered
4. **Update the design doc:**
   - Change `**Status:**` to `Promoted`
   - Add `promoted_to: "[[ADR-NNN-{slug}]]"` to the frontmatter
   - Add a link in Related Documents: `- [[ADR-NNN-{slug}]] — Promoted from this design`
5. **Keep the ADR in the vault** — An accepted ADR is not copied into the repo. The vault is the one place to read it.

## Common Design Areas (examples from my-project)

- Agent design and coordination
- Pipeline architecture
- Data modeling and schema
- Integration patterns with external systems (ADO, Databricks, etc.)
- Model selection and performance optimization

## Next Steps After Creating a Design

1. **Share early** — Get feedback while it's still a draft
2. **Update based on feedback** — Keep iterating
3. **Document decisions** — If your design leads to a major decision, promote it to an ADR
4. **Implement** — Create a user story with the `axiom-ado:story-author` skill, then create a feature branch with the `axiom-ado:git-branching` skill using the new story ID. Reference this design document in your commits and ADRs.
5. **Archive if needed** — When a design reaches a terminal status (Implemented, Abandoned, or Superseded), move the design doc to `$DESIGN_DOCS_VAULT/Designs/_archive/`. Companion files in `_discussions/` and `_snippets/` **stay where they are** — never move them. Adjust the links the same way for both:
   - In the **archived design doc**, the `discussions:` and `snippets:` frontmatter links keep pointing at the unchanged `_discussions/` and `_snippets/` paths (the inline `DN`/`SM` back-links also stay as-is).
   - In each **companion file** (review log and snippets file), update its `related_design:` frontmatter to the new archive location: `[[../_archive/YYYY-MM-DD-{slug}]]`.
