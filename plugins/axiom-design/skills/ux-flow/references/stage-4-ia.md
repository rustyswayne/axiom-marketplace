# Stage 4: Information architecture

**Decides:** how the kept content is grouped and ordered on the default view, how a person moves between views, and where the content that moved out of the default view lives.

**Template:** `ux-flow-4-ia-template.md`

## Group by task, not by data model

The pull is always toward the data model's shape:

- a section per system, per table, per entity
- an order that follows the pipeline (sources → models → products)

That shape tells people how the platform is built. A task-based shape tells them what to do next.

Write an **Organizing principle** paragraph that states both:

- the task-based logic you chose, usually the order of the primary role's questions ("where am I, what needs me, what am I waiting on")
- the data-model grouping it replaces

The reviewer should be able to see the choice that was made.

## What a good stage 4 has

### Default-view groups

Each group is a `### G1` heading, and the groups appear in the order they'll appear on the page. Each one has these fields:

- **Topic:** the group's name as the person would say it ("What needs you"), not an entity ("Issues").
- **Serves:** its tasks.
- **Holds:** its content IDs. Every Visible item from stage 3 sits in **exactly one** group. Secondary and Removed items sit in none.
- **Order and emphasis:** why it's where it is, and what's most prominent in it. This is where the primary action is named.

Persistent shell elements (navigation, search, a navbar indicator) count as groups too, so their content is placed. If the shell isn't in scope, say so in the group.

### Navigation

Say:

- where the default view sits
- how each secondary view is reached
- how a person gets back
- what's persistent across views

A small Mermaid diagram helps.

### Secondary views

Each is a `### V1` heading with Topic, **Reached from**, Serves and Holds. Every item that stage 3 moved to a secondary view should be held by one of them. A secondary view nobody can find is a removal in disguise.

## Question bank

- When they come back to this view mid-task, what should be where they left it?
- Is the navigation or shell around this view in scope, or settled?
- Where do people expect the moved content to be?
- Do the primary role's questions have a natural order?
- Does the grouping change at scale (many systems, many patients)? If so, at what point?
- Two groupings both fit the tasks: which product principle decides between them? (See `principles.md`. If none does, say it's a judgment call.)

## Common mistakes

- **Tabs or sections named for entities,** where the person's question would do.
- **A group that holds content serving only secondary roles,** on the default view. The trace check catches this.
- **Tiles that open lists,** as a substitute for showing the list. That pattern is for views spanning many populations, such as a fleet view across clients. It rarely suits one person's work queue.
- **Adding new content to make a group feel complete.** Send it back to stage 3.

## Gate

The reviewer checks:

- every Visible item is in exactly one group
- nothing Removed appears in any group
- groups are named for tasks or questions
- every secondary view says where it's reached from
- the top tasks can start from the default view
