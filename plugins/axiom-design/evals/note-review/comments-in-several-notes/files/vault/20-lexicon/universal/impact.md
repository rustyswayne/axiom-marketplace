---
type: term
schema: "2.5.0"
status: accepted
summary: The set of notes that must be reviewed when one note changes. Found by `vault.py impact`.
scope: universal
context: 
aliases: ["impact set"]
avoid: ["blast radius", "ripple"]
created: 2026-11-19
---

# impact

**Means:** The set of notes that must be reviewed when one note changes. Found by `vault.py impact`.

**Not:** Every linked note. Only strong links carry impact.

**Example:** A new UX principle impacts designs that `implements` it.

%% QUESTION: Does this include cost? %%
