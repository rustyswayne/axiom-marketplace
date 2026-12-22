# Stage 2: Goals & tasks

**Decides:** what each role is trying to get done, how often, and how much it matters. These tasks are what stage 3 cuts content against, so a task that's missing here means its content gets cut.

**Template:** `ux-flow-2-tasks-template.md`

## What a good stage 2 has

### A top goal per role

The top goal is one sentence and names no screen or feature: "Know what at this client needs me now, and get to where I fix it". Not "use the dashboard to view issues".

If the team thinks in job stories, a goal can be written in that form: "When [situation], I want to [motivation], so I can [outcome]". The `euxlab-outcome-vocabulary` skill covers the format.

### A task table per role

| Task | What they're doing | Frequency | Criticality | Notes |
|---|---|---|---|---|

- **Frequency:** Many times a day / Daily / Weekly / Monthly / Rarely.
- **Criticality:**
  - High: getting it wrong harms a patient, the data, money or trust, or blocks other work
  - Medium: a real cost, but recoverable
  - Low: a convenience
- **Notes** carry the constraints that later stages must honor: "≤2 clicks from landing", "must work during a code", "on landing, no scrolling for the top five". Stage 5 checks flows against them.

### Task headings and top tasks

- Each task gets a `### T1` heading with a `**Task:**` line (verb first), a `**Role:**` link, and a `**Done when:**` line. The done-when is an observable end state, and stage 5's flows end there.
- A `**Top tasks:**` line for the primary role names the two or three tasks the default view is built around. Usually these are the frequent-and-critical ones. The trace check requires this line, and requires a flow for every task on it.
- Secondary roles' tasks are listed too, so that stage 3 can see that some content serves only them.

## Question bank

- When the primary role opens this, what's the first thing they do?
- What do they do most often? What would they do every day if it were easier?
- Which task, done wrong, causes the most harm?
- How fast does the most frequent task need to be? Is there a click or time budget?
- Is there anything people do here only because the tool makes them, which the system could do instead?
- Which requests on the feature list are tasks, and which are wishes ("it would be nice to see…")?

## Common mistakes

- **Tasks that are screens or features:** "View the supply map". Ask what the map lets them get done ("Answer 'is X supplied at Y?'"), and make that the task.
- **System tasks:** "Recompute coverage". If no person does it, cut it.
- **Everything High and Daily.** Push back. If every task is top priority, nothing is, and stage 3 can't cut. Ask the user to rank the top three.
- **Tasks for a role that stage 1 removed.** Cut them, with the reason.

## Gate

The reviewer checks:

- every task has a frequency and a criticality, and links to one role
- the top tasks are named and agreed
- no task names a widget or a screen
