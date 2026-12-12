---
name: ui-discussion
description:
  Review a complex web, native or MCP interface one problem at a time. Inspect
  layout, user journeys and perceptible results, compare designs and preserve
  decisions. Use for focused UX questions or full app audits.
---

# UI discussion

Lead with the most consequential question a user can judge from the evidence.
For example, “Can you tell how many tabs will move before you drop them?”
Show the drag preview with the selection and destination in context.

Deliver one annotated report. **Review** opens the first unresolved finding.
**UI map** and **UX journeys** let the reader inspect its context and challenge
the interpretation. Use the [review surface](references/review-surface.md)
for the schema, interactions and readiness checks. Establish names and inspect
the actual product before proposing a change.

## Recover context and scope

Read current source/design owners, vocabulary and any still-active review
bundle. Read `user/practices/ui-ux.md` in repo-kit, or the installed
`$CODEX_HOME/practices/ui-ux.md` elsewhere; follow the target repository's UI
guide when it has its own binding. For MCP apps also read the applicable host
guide. Keep the app's domain terms; propose clearer names only when current
terms confuse.

Choose the investigation from the request. State the boundary briefly.

| Request | Inspect |
| --- | --- |
| One problem or perceptual effect | The relevant state, its neighbors, trigger, visible result and recovery |
| Review a change | The affected journey, shared controls and adjacent states that could regress |
| Redesign | Current difficulties, agreed constraints and comparable options for the same goal |
| General app review | The whole named app, including hidden surfaces and all primary journeys |

Expand a focused review when the same cause crosses boundaries. Map the included
states exhaustively. For large audits, stage coverage and keep remaining surfaces
explicitly pending. Put coverage, omissions and build provenance in Coverage.
A source-only map is provisional. Identify fixture, test host or live evidence.
Use safe inputs and open menus, overlays and conditional controls safely.

Use the repository's temporary artifact home, otherwise
`.artifacts/ui-discussion/<app>/<date>-<topic>/`, excluded from Git. Resume the
same bundle for feedback on the same baseline. Keep only revisions needed for an
open decision; the bundle links current source/design owners. Dates use the
user's timezone. Create the bundle with:

```sh
python3 /path/to/ui-discussion/scripts/scaffold.py \
  --repo /absolute/repository --app app-name --date YYYY-MM-DD --topic anatomy
```

The scaffold starts empty. Populate it from the current product; keep one
resting overview and contextual inspection rather than repeated whole-window
states. Use host browser annotations for feedback; the report needs no comment
system. For native reviews, capture with the available computer-use API and open
this report in the in-app browser. A separate full-width screenshot wrapper adds
no value when a component-focused detail view already makes the pixels readable.
For an MCP App, add `--mcp` and read
[the integration supplement](references/mcp-integration.md). It adds a linked
page for every registered tool, server-operation mapping, exact conversation
fixtures, ordered data flows, logs and standalone behavior. Use the `mcp-app`
skill when implementation or integration repair is part of the request.

## 1. Map the scoped UI

Preserve the current layout's positions, grouping and hierarchy in a faithful
HTML reconstruction or a captured screen with clickable overlays. Put stable IDs
on the actual components, linked to the integrated navigator and detail pane.
Keep review controls visually outside the product. A list of descriptions beside
an unrelated mockup cannot substitute for this map.

Inventory every distinct visual component in the scoped states: containers,
navigation, controls, labels/values, status indicators, content, contextual
tools, hover/popover content, dialogs and footer utilities. Containers do not
account for their children. Group repeated instances only when they share
purpose and behavior; record count/location and exceptions. Give distinct
controls separate ROIs; expose short info cards on hover/focus and the same
details by selection. Decorative pixels need no separate entry.

For each component record ID, shared name, parent/location, visible
content/facts, actions, purpose, visibility/reveal condition, source owner and
observed states. Use the same IDs in labels, inventory, journey steps, findings
and feedback. Name unknown parts descriptively and mark uncertain meaning; do
not invent purpose.

Sweep each screen from top to bottom and through its hidden surfaces. Reconcile
visible components with the inventory. Record mapped, uninspected and excluded
parts; automated counts are only a consistency check, not proof of completeness.
The developer must be able to point to any scoped visual component and name it.
Use this map immediately to identify spatial duplication under the UI/UX guide;
carry those findings into the combined audit after tracing journeys.

**Spatial map ready:** all scoped visual components are accounted for, or
specific coverage gaps are visible; the actual arrangement and shared vocabulary
can be reviewed before redesign. Continue to journeys without a mandatory
approval stop.

## 2. Define primary user journeys

For reusable app/map views with Journey, Exploration and proposal Comparison,
use the [behavior atlas authoring workflow](references/behavior-atlas.md).
The agent authors a source-backed IR; the reusable renderer owns layout and cues.
Keep app guards and effects in a separate adapter.

Identify the user's primary goals from the request and product evidence. State
actor, starting context and success condition, then map the main journeys onto
the component IDs. Separate a user goal from a menu category or feature list.

For each step show what is visible **before**, the cue that suggests the next
intentional action, the component acted on, what changes or is revealed
**after**, what stays deferred, and the next action or recovery. Show the
corresponding layout state and highlight the participating IDs. Include
consequential alternate, error, back/cancel and interrupted states; label
simulated transitions honestly. Record observed action counts when comparing
routes; do not invent click savings.

**Journey map ready:** each primary goal has a start-to-success path through the
spatial map, with discoverable next actions and explicit state transitions.

## 3. Test the user’s experience

Apply the UI/UX guide to the mapped evidence. Link each finding to element IDs,
state and journey step, with a concrete effect and a possible improvement. For
each exercised check, name the state, action and observed result. Use the
guide's concrete checks after mapping; mark untested runtime behavior
unverified. Group repeated symptoms by their shared cause and rank by user
impact.

- Compare facts and actions across regions and states. Flag duplicate
  information, duplicate feature entry points and ambiguous terms. Distinguish
  purposeful alternate access or essential context from redundancy; record the
  reason.
- Follow the task across the layout. Identify scattered related functions, hard
  navigation, context switches, dead ends and avoidable steps. Compare a simpler
  route while preserving necessary review, recovery and user control.
- Test progressive disclosure at each transition: enough visible cues to show
  what the user can do, detail revealed by deliberate advancement, and retained
  context to understand where they are. Hiding everything is not simplification.
  Hover previews need keyboard/touch access; consequential actions remain
  deliberate.
- Check perception. What should the user notice, where and when? Exercise the
  default state at the intended size. Separate a wired control, a measured change
  and a difference a person can recognize. Record uncertainty where human
  judgment is still needed.

Choose evidence for that question.

| Question | Evidence |
| --- | --- |
| Does the control compete with nearby actions? | A contextual crop and the whole screen available in the map |
| Is the outcome predictable? | The cue immediately before commitment, the result and recovery in sequence |
| Can I see the effect? | Matched A/B views of the same subject at default settings, with a specific visual target |
| Does timing matter? | A short replay or safe interactive example with a static fallback and a description of the change |
| Which design helps? | A default recommendation and materially different alternatives for the same starting state and goal |

Hold unrelated inputs fixed, including data, viewport, camera, lighting and
time where relevant. If the pair differs, state what it can establish. Recapture
before claiming an isolated improvement. A pixel delta alone cannot establish
perceptibility.

## 4. Discuss and revise

Order open findings by impact. Put up to three distinct problems first.
One finding owns the observation, consequence, recommendation, material
trade-off and visual evidence for one decision. Give it a short, specific
title. Link the actual journey step when behavior matters. A demonstrated
problem can stand on its current capture alone. Avoid filling a quota.

Show the strongest case immediately. Keep wider context available through
the map and journeys. For an open choice compare alternatives in that case.
Preserve accepted constraints and unchanged controls. Carry IDs across
revisions and explain splits or merges. After a change, repeat the original
task under comparable conditions and record the result and remaining limits.

Resolve host annotations against the report revision, current/proposed view,
element, state and journey step where applicable. Reconcile feedback into
accepted, revised with reason, declined or open decisions. Ask only unsettled
choices; clear acceptance stays locked. A discussion-only request ends with a
reviewable proposal. An authorized implementation continues through the existing
code owners and required verification. Installation and live-host acceptance are
separate from prototype/source checks.

Close with the leading finding, a link to the review and material limits.
Keep the full inventory and dispositions in the report. Code, tests and tokens
own implemented behavior. Existing design and glossary owners hold accepted
intent and terms. A defect does not
rewrite intent. Promote accepted decisions and unresolved work to existing
owners, then delete spent review bundles under the repository's artifact rules.
A requested final review may remain one bundle for its named use; there is no
permanent round archive. Future reviews start from current owners and code.

Before handing off a populated capture-based round, run the readiness diagnostic
command in
[the review-surface contract](references/review-surface.md#ready-to-show). Clear
blocking diagnostics, disclose named coverage gaps, then inspect the render. Use
the structural stage while the spatial map is still being authored. A passing
check verifies recorded requirements, not usability or human acceptance.
