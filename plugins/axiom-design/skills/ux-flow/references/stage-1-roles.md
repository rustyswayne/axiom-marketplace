# Stage 1: Roles & personas

**Decides:** who uses the feature, in what context, and which one role the default view is built for.

**Template:** `ux-flow-1-roles-template.md`

## What a good stage 1 has

- **Exactly one primary role.** Not "primary: analysts and managers". If two roles seem equal, ask which one's day is worse when the screen is wrong, or which one the feature exists for. If it really is two jobs with two default views, that's two features, and so two hubs.
- **A concrete context of use** for the primary role:
  - time pressure: what's waiting on them
  - expertise: with the domain, and separately with this tool
  - environment: device, screen size, interruptions, where they are
  - how often they come
  - Clinical example: "charge nurse, between rounds, standing at a workstation on wheels, 30 seconds per look, expert clinically, a casual user of the tool."
- **"What they arrive wanting to know"** in the role's own words. It drives stage 2's top goal and stage 3's cuts.
- **Secondary roles that each say where they're served instead:** a secondary view, a report, a link, another product, or not at all. "Do not optimize the default view for these" is the point of listing them. It gives the team permission to say no to their requests on the landing view.
- **Removed roles,** in Removed / deferred. Common ones:
  - people who evaluate the screen but don't use it (session audiences, executives in a demo)
  - roles served by a different product or view
  - roles that are really the same as another

## Question bank

Pick at most five, and skip any that the inputs already answer.

- Of everyone who can open this, whose day is worst if it's wrong?
- Who uses it most often, and how often is that?
- Who is it *not* for, even though they'll see it?
- What does the primary role arrive wanting to know, in their words?
- How much do they know already: about the domain, and about this tool?
- Where are they, and what else is competing for their attention?
- Does someone approve, sign off, or audit through this screen? How often?
- Is anyone on the list really an evaluator (a demo audience, a buyer) and not a user?

## Common mistakes

- **Naming roles by permission level** ("admin", "viewer") and not by job. Permissions decide what's allowed; jobs decide what's shown.
- **Demographic personas** (age, hobbies). Describe behavior and context only.
- **Making the most senior stakeholder primary** because they asked for the feature.
- **Leaving primary_role empty in frontmatter.** Set it to R1's name.

## Gate

The reviewer checks:

- exactly one primary
- every secondary role says where it's served
- the context of use is concrete
- assumed answers are labeled
