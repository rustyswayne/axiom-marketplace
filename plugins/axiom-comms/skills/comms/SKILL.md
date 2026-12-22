---
name: comms
description: "Rewrite or review text so it follows the team's communication rules: the answer first, one idea per line, short common words, lists of five or fewer, numbers over adjectives, choices ranked with a recommendation, and questions that offer a default. Use when: asked to tighten, shorten, simplify, or rewrite a message, summary, PR description, design note, or status update; writing for executives or a mixed audience; a draft is long, vague, or buries its point; preparing options for a decision; or preparing questions for a person. Activates for rewrite this, tighten, shorten, plain language, too long, summarize for execs, communication style, make this clearer, options for a decision."
---

# Comms

Rewrite or review text to the team's communication rules. The short form of the rules is already in every session through this plugin's hook. This skill is for the longer job: a whole document, a decision write-up, or a set of questions.

## The rules

**Shape**

1. The first line is the answer or the ask.
2. One idea per line. Sentences of 20 words or fewer.
3. Lists of five items or fewer, never more than seven. More than that: group them.
4. Numbers beat adjectives.

**Words**

5. Short, common words: "use", not "leverage".
6. Use the project's lexicon words. Never swap in a synonym for one.
7. No preamble, no recap of the question, no stacked hedges.

**Order**

8. Rank by urgency, then impact, then relevance. Label the groups **Now**, **Next**, **Later**.

**Choices**

9. Three options at most, the recommended one first and marked.
10. Each option gives its impact, its risk, and its evidence: a file, a number, a run, a quote.
11. Say what happens if nobody decides.

**Depth**

12. End with "More: X, Y". Do not include the detail unless asked.

A project can have its own version of these rules as a principle note in its design vault (`40-principles/`). When it does, that note wins over this list.

**Something else states a different policy: that wins.** A skill's output format, a template's sections, a commit message convention, a code review's findings format, and anything the user asks for are followed as they are. These rules shape the wording inside them. For example, rule 12 ("More: X, Y") is not added to a vault note, a PR description, or a commit message.

## Rewrite a text

1. **Find the point.** Write the one sentence the reader must take away. If you cannot, ask what the text is for before rewriting anything.
2. **Put that sentence first.** Then the two or three facts that support it.
3. **Cut.** Remove the preamble, the recap, the hedges that repeat, and anything the reader does not need to act. Keep every number, name, date, and file path.
4. **Split.** One idea per line. Break a sentence that has more than 20 words. Turn a run of parallel items into a list, and group a list of more than five.
5. **Swap the words.** Short words for long ones. Lexicon words for their synonyms. A number for each "fast", "large", or "soon" the source can support. If the source has no number, say that a number is missing; do not invent one.
6. **Check it** against the list below.

Do not change what the text claims. If the rewrite needs a fact the source does not have, list it as a question.

## Write for more than one audience

Write once, in layers, so each reader can stop when they have enough:

| Layer | Holds | Reader |
|---|---|---|
| The first line | The answer or the ask | Everyone |
| The next five lines or fewer | What changed, what it costs, what is needed from the reader | Managers, triage |
| The body | The detail, in sections a reader can skip | The people who do the work |

## Write up a decision

- The ask first: what must be decided, and by when.
- At most three options. The one you recommend is first and says so.
- For each: its impact, its risk, and its evidence.
- What happens if nobody decides.
- "More: ..." for anything else.

## Ask questions

1. Read what exists first. Never ask what a document already answers.
2. Three questions a round at most, ranked by how much the answer changes.
3. Each question says why it matters, gives the options, and gives your default, so the reader can answer "yes".
4. A vague answer ("fast", "simple", "later") gets one follow-up that asks for the number, the example, or the date.
5. When an answer conflicts with a decision or a principle, name the conflict and ask which wins.
6. Stop when every decision is made, or is parked with an owner.

## Check

A reviewer should be able to:

- find the answer in the first line
- count five items or fewer in every list
- point to the evidence for each option
- find no sentence over 20 words
- find every number, name, date, and path from the source

Report what you changed in a few lines: what you cut, what you moved up, and any fact that was missing.

## Files in this plugin

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

- `<skill-dir>/../../assets/comms-rules.md`: the short form of the rules that the session hook adds to every session
- `<skill-dir>/../../hooks/hooks.json` and `<skill-dir>/../../scripts/comms_context.py`: the hook. Set `AXIOM_COMMS=off` in the environment to turn it off
