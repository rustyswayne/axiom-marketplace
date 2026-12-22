# Stage 3: Content inventory

**Decides:** every piece of content or data anyone has asked for, what each one is for, and whether it's on the default view. Most of the process's simplification happens here.

**Template:** `ux-flow-3-content-template.md`

## Build the inventory wide, then cut

1. **Collect everything:**
   - what's on today's screen, if there is one (read the prototype source or the screenshots)
   - every item on the feature list
   - what stakeholders have asked for
   - what the shell or chrome puts around the page

   Leaving an item out of the inventory hides a cut. Putting it in and marking it Removed shows the cut.
2. **Use one row per item** that a person would notice separately. Split a list into its row parts (title, consequence, action) when the parts could be kept or cut independently. That's how "keep the list, drop its dates" becomes visible.
3. **Link each item to the task or tasks it serves** (Serves) and the roles who need it (Needed by). If it serves nothing, leave Serves empty and list it under Not linked to a task.
4. **Apply the cutting rule to set Default view:**
   - **Visible:** serves a primary-role task that is frequent or critical.
   - **Secondary: <where>:** serves only secondary roles, or only rare and low-criticality primary tasks, or helps decide *how* to act but not *what* to act on.
   - **Merged: C#:** its information survives inside another item (a column per status becomes one list of what's open). Name the item it went into.
   - **Removed:** serves no task, or duplicates another item on the same view, or exists only for a demo or prototype.
5. **Break ties with a principle.** When two items serve tasks of the same weight and only one should stay, check `UX/UX Principles.md` (in a schema v2 vault, the principle notes in `40-principles/`, cited by name). If a principle decides it, cite it in the reason (`[[UX Principles#P1\|P1]]`). If none does, say the cut is a judgment call, so the reviewer looks at it. Don't write a new principle to justify a cut; see `principles.md`.
6. **Fill in Removed / deferred** for every item that isn't Visible, with a reason and a "revisit if".
7. **Mark Change** when there's a screen today: `New`, `Changed` or `Existing`, per `conventions.md`. It's what tells a reviewer whether the redesign changes things or only moves them.
8. **Fill in the Simplification counts.** Note how many of the Visible items are parts of one element, or unchanged shell. "14 visible" reads differently from "14 visible, 8 of them parts of one list".

## Patterns worth cutting

These usually come out in this stage:

- **Duplicates on one view:** a banner, a tile, a card and a list item that all say the same thing. Keep the one that leads to action.
- **Summary strips and counts** that restate a list in the data model's order (systems → tables → products).
- **Whole-population matrices and maps** (every X at every Y) on a landing page whose job is "what needs me". They answer an occasional question. Move them to a view of their own.
- **Primary buttons for rare tasks** (register, create, import) in a page header.
- **Metadata that decides how to fix, not what to fix:** rows affected, dates opened, IDs. Move it to the item's own page.
- **Prototype notes, demo controls, and explanations aimed at a session audience.**
- **Features that came with a navigation pattern but serve no named task:** watch lists, favorites, recent items. Ask for the task. If nobody names one, cut.

## Question bank

- Which item on today's page would someone fight to keep, and which task is it for?
- Is anything on the page only there for demos or sessions?
- Does anything appear twice on the same view (a banner and a list item, a tile and a list)?
- Which items help someone decide *what* to do, and which help them decide *how*?
- Must any verdict, number or status show its basis on the default view, or is one click away enough?
- Has anyone used this item in a session? (If nobody knows, it's an assumption, with Low confidence.)
- These two items serve tasks of the same weight: which principle decides between them?

## When a cut is disputed

Ask what task the item serves:

- **If it's a real task already in stage 2:** re-check the item's Default view against that task's frequency and criticality.
- **If the task isn't in stage 2:** reopen stage 2 and add it. Then stages 2 and 3 both go back to Proposed.
- **If nobody can name a task:** the cut stands, with "Revisit if" saying what evidence would bring the item back.

## Gate

The reviewer checks:

- every item is linked to a task, or has a decision under Not linked to a task
- every Visible item serves a frequent or critical primary-role task
- every non-Visible item has a reason
- the reviewer would defend the Removed list to whoever asked for those items
