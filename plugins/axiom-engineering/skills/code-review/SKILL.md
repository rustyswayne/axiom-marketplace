---
name: code-review
description: Structured code review process with severity levels and checklists. Use when reviewing changes, adding review comments, or voting on PRs.
---

# Code Review Skill

This skill provides guidance on structured code reviews.

## When to Use This Skill

This skill activates when:
- An agent is asked to review code changes
- An agent needs to provide structured feedback on a PR or MR
- An agent needs to vote/approve/reject changes

## General Review Workflow

### 1. Understand the Change
- Read the PR/MR title and description
- Understand the intent and scope of changes
- Review the changed files and context

### 2. Analyze Changes

For each changed file:
- **Correctness** — Logic is correct for stated requirements
- **Edge cases** — Proper handling of boundary conditions
- **Error handling** — Appropriate error/exception handling
- **Security** — No hardcoded secrets, input validation, auth checks
- **Code quality** — Follows project standards, clear naming, no dead code
- **Testing** — Sufficient test coverage for new functionality
- **Performance** — No obvious performance degradation
- **Documentation** — Updated relevant docs/comments

### 3. Post Comments

When providing feedback:

#### Severity Prefixes

| Prefix | Meaning | Action Required |
|---|---|---|
| `**[CRITICAL]**` | Security vulnerability, data loss risk, breaking change | Must fix before merge |
| `**[BUG]**` | Logic error, incorrect behavior, regression | Must fix before merge |
| `**[MINOR]**` | Style issue, naming, minor improvement | Nice to have, not blocking |
| `**[QUESTION]**` | Clarification needed | Author should respond |
| `**[SUGGESTION]**` | Alternative approach worth considering | Optional |

#### Comment Guidelines
- Focus each comment on a single finding
- Include file path and line reference when applicable
- Explain *why* you're flagging something, not just *what*
- Provide concrete suggestions for fixes when possible

### 4. Vote/Decision

After reviewing, provide a summary vote or recommendation:
- **Approve** — No issues found, or only minor suggestions
- **Approve with suggestions** — Minor issues that don't block merge
- **Request changes** — Questions or issues that need author response
- **Reject** — Critical bugs, security issues, or fundamental design problems

## Review Checklist

- [ ] Code is correct and addresses the requirements
- [ ] No security vulnerabilities (hardcoded secrets, injection risks, auth issues)
- [ ] Follows project coding standards and conventions
- [ ] No unnecessary complexity or dead code
- [ ] Clear variable/function naming
- [ ] Appropriate error handling
- [ ] Sufficient test coverage for new code
- [ ] Existing tests still pass
- [ ] No performance regressions
- [ ] Documentation updated if needed

## Project-Specific Details

Refer to your project's CLAUDE.md or code review guidelines for:
- Which tool is used (GitHub, Azure DevOps, GitLab, etc.)
- How to post comments and votes
- Additional review criteria specific to your domain
- Required reviewers or approval counts
- Project-specific architectural constraints

## Best Practices

1. **Be constructive** — Frame feedback as learning opportunities
2. **Explain the why** — Help author understand your reasoning
3. **Acknowledge good code** — Comment positively on well-done changes
4. **Be thorough** — Don't rubber-stamp obviously problematic code
5. **Be timely** — Reviews should happen promptly
6. **Be flexible** — Some things are style, some are substance
7. **Escalate thoughtfully** — Use severity levels appropriately
