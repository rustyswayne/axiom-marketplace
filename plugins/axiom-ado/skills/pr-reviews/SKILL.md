---
name: pr-reviews
description: "Structured pull request code review process for Azure DevOps: severity levels, checklists, and vote patterns. Use when: reviewing PRs, adding review comments, voting on PRs, conducting code reviews. Activates for review PR, code review, PR feedback, approve, reject."
---

# PR Reviews Skill

Structured code review process for Azure DevOps pull requests. The general review method (what to look for, how to word findings) is `axiom-engineering:code-review`; this skill adds the ADO mechanics and the checklists below.

## When to Use This Skill

This skill activates when:

- Asked to review a pull request
- Adding review comments with structured feedback
- Voting (approve, reject, etc.) on a PR

## Resolve the provider first

Run the provider check from the current working directory so it can find the nearest solution settings. `<skill-dir>` stands for this skill's folder. Replace it with its absolute path and keep the current working directory.

```bash
uv run "<skill-dir>/../../scripts/resolve_provider.py"
```

Continue only if the check succeeds with `ado` on the first line. Read the settings file at the path on the next line. Where the workflow uses a roster, look for `team.json` beside that file. On failure, report the guidance or error and stop before contacting a repository service.

## Review Workflow

### 1. Read the PR

1. Read `.teamwork/project.json` and resolve `{repoGuid}` and `{project}`.
2. Call `repo_pull_request` `get` with `includeChangedFiles: true` and `includeWorkItemRefs: true` for the metadata (title, description, author), the changed files, and the linked story
3. Call `repo_pull_request_thread` `list` for the existing comments

The tools are on the `azure-devops` MCP server (`mcp__azure-devops__{tool}`). The full table is in `axiom-ado:ado-project`.

### 2. Load Quality Standards

Before analyzing any changes, load the written rules, so the review verifies the **actual rules**, not general intuition:

1. Read the repo's own instructions: `CLAUDE.md`, and any files under `.claude/instructions/` (universal guard rails such as no secrets and error checking)
2. For Python changes, apply `axiom-engineering:python-quality`, plus any Python testing instructions the repo has
3. Check `.claude/instructions/` for other scoped files whose `applyTo` frontmatter matches the changed paths, and load those too

**Explicit verification is required:** for each changed file, confirm each applicable rule is followed. Do not approve on a general impression that the code "looks conventional." When flagging a violation, cite the specific rule and its source file in the comment.

### 3. Analyze Changes

For each changed file:

- **Correctness**: logic is correct for the stated requirements; edge cases handled
- **Security**: no hardcoded secrets; input validation at boundaries; no OWASP Top 10 risks
- **Code quality**: explicitly verify each applicable rule from the loaded instructions (see the Code Quality checklist); cite the rule when flagging
- **Testing**: new code has tests; existing tests still pass; the testing rules in `axiom-engineering:python-quality` are followed

### 4. Post Comments

Call `repo_pull_request_thread_write` with `action: "create"` for each finding. For a comment on a file, pass `filePath` and the right-file line and offset fields. If the PR's changed-file data includes a `changeTrackingId` for the file, pass it as well. If it does not, post the comment without a file anchor and name the file and line in the text.

#### Severity Prefixes

| Prefix | Meaning | Action Required |
|---|---|---|
| `**[CRITICAL]**` | Security vulnerability, data loss risk, breaking change | Must fix before merge |
| `**[BUG]**` | Logic error, incorrect behavior, regression | Must fix before merge |
| `**[MINOR]**` | Style issue, naming, minor improvement | Nice to have, not blocking |
| `**[QUESTION]**` | Clarification needed on intent or approach | Author should respond |
| `**[SUGGESTION]**` | Alternative approach worth considering | Optional |

#### Comment Formatting Rules

- Use **actual newlines** in the `content` parameter. Do NOT use `\n` escape sequences: they render as a literal backslash-n in ADO
- Markdown formatting works: bold, inline code (backticks), fenced code blocks
- Keep each comment focused on a single finding
- Include the file path and line reference when applicable

### 5. Vote

After reviewing all changes, call `repo_pull_request_write` with `action: "vote"` and the appropriate `vote`:

| `vote` value | When to use |
|---|---|
| `Approved` | No issues, or only minor suggestions |
| `ApprovedWithSuggestions` | Minor issues that don't block merge |
| `WaitingForAuthor` | Questions or minor bugs needing a response |
| `Rejected` | Critical bugs, security issues, fundamental design problems |

## Review Checklist

### Correctness

- [ ] Logic is correct for stated requirements
- [ ] Edge cases are handled
- [ ] Error handling is appropriate
- [ ] No regressions to existing functionality

### Security

- [ ] No hardcoded secrets or credentials
- [ ] Input validation at system boundaries
- [ ] Authentication/authorization checks where needed
- [ ] No SQL injection, XSS, or other OWASP Top 10 risks

### Code Quality

Verify each item against the loaded instructions, and cite the rule and its source when flagging a violation.

Universal (the repo's own guard rails):

- [ ] No emoji or decorative Unicode in source code, scripts, comments, log messages, or file names
- [ ] No unnecessary complexity
- [ ] Clear naming and intent; files named by functional purpose
- [ ] No dead code or commented-out blocks

Python (`axiom-engineering:python-quality`):

- [ ] `from __future__ import annotations` at the top of every new or modified `.py` file
- [ ] No more than 1 level of conditional nesting: early returns or extracted helpers instead
- [ ] `__init__.py` contains re-exports only, never implementation code
- [ ] Value objects use one family (Pydantic or dataclass) per library, never intermixed
- [ ] All function signatures fully type-annotated; no avoidable `Any`
- [ ] Docstrings on public APIs only, none on `_protected` or `__private` members
- [ ] Modules don't mix classes and standalone functions
- [ ] Author ran the Pre-Push Checklist (ruff check, ruff format --check, flake8, pyright, pytest --cov). Lint, format, or type errors in the diff mean it was skipped

### Testing

- [ ] New code has tests or a test recommendation
- [ ] Existing tests still pass
- [ ] Edge cases covered in tests
- [ ] Mocks only at boundaries (external systems and the project's own interfaces in front of them), never the class under test or its internal collaborators
- [ ] Tests grouped in `Test{Subject}` classes; AAA structure; assertion messages with context
- [ ] Coverage meets the 75% minimum (`--cov-fail-under=75`)

## Defaults and Project-Specific Checks

These checks apply to every repo:

- [ ] Changes align with the linked story's acceptance criteria
- [ ] No project-specific configuration values are hardcoded
- [ ] New files follow project naming conventions
- [ ] Documentation updated if behavior changed

**Approval rules:**

- Minimum 1 approval required
- Author cannot self-approve
- Re-review required after a force-push

If `.teamwork/workflows/git/review-pr.md` exists, apply its criteria on top of these. It is optional, and a solution adds it for domain-specific checks, such as table schemas or bundle config.
