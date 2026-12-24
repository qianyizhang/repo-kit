# External upstream registry

Upstreams provide Candidates, never authority. For each review, fetch into a
temporary directory, record the commit, compare behavior, and classify findings
as `adopt`, `adapt`, `watch`, `reject`, or `already-covered`.

## Domain-modeling terminology review — 2026-12-24

- Source: [Matt Pocock's #1642](https://github.com/mattpocock/skills/pull/1642),
  reviewed merge commit `9ea1c1c10c8cb59cb34d2f9f3c9f20199c144280`.
- **adapt:** the local `domain-modeling` skill already challenges overloaded
  terms but did not distinguish a collision within a context from reuse across
  unambiguous contexts. In [canvas contracts](../../../../plugins/repo-workbench/packages/repo-canvas/src/model/contracts.ts),
  a queued command and a chat exchange both have `status`, with different
  transitions. Qualify their names when discussing both; keep scoped properties
  short. This is terminology guidance, not a schema rename.
- Preserve authorized recording and repository glossary ownership. Update only
  the declared local adaptation and delivered hashes; the selected upstream
  baseline remains pinned. No consumer sync or release.

## Benchmark evidence review — 2026-11-06

- Reviewed [Lauren Tan's pstack](https://github.com/cursor/plugins/tree/c742dd61706fbacc1b95f1a20b7b988cf096ce6c/pstack)
  (MIT) against `d1453c11`.
  **adapt:** the new decision/noise-floor rule from `principle-explain-the-number`,
  with existing completed-work, output/error and repeated-run checks from
  `benchmark-checklist`, into the [delivery guide](../../../../user/practices/github.md#final-verification).
  The guide previously required a bounded benchmark but did not qualify noisy or
  invalid results. No new skill, fixed run quota or profiler requirement was added.
- **already-covered:** scoped evidence-based closeout in `finish-work`.
  **reject:** `interrogate`'s runnable-proof-only finding filter; unsafe or
  unavailable reproduction must not erase a source-supported concern.
  **watch:** statechart/model checking for a concrete state-machine problem;
  existing transition/recovery tests do not yet justify its toolchain.
- Reviewed `mattpocock/skills` at `4ae2317ddb22b046e26455e4f9c9b3aaaf62212d`:
  **watch:** fresh-context wording in the three changed selected files. Separate
  design briefs already exist; no observed context-contamination failure justified
  replacing conditional delegation or refreshing the adapted bundle. The pin and
  local decision, write-scope and host adaptations remain unchanged.
- The scenario review at kit `3292915` covered noisy, incorrect, repeatable,
  ballpark and docs-only cases. Agent performance remains unmeasured.

## Impeccable — 2026-10-29

- Source · [Paul Bakaus's Impeccable 4.8.0](https://github.com/pbakaus/impeccable/tree/5adaee704634e9031ec8943721c4ffa1a3c22221) (Apache-2.0).
- **adapt:** surface purpose and the scope of polish versus redesign into the
  [UI/UX guide](../../../../user/practices/ui-ux.md). The optional detector found
  a rendered placeholder contrast issue in Workbench. A source-only probe missed
  inline TSX defects and unnamed controls. Quality and productivity remain unmeasured.

## Interfaces — 2026-10-26

- Source · [Jakub Krehel's Interfaces skills 1.17.0](https://github.com/jakubkrehel/skills/tree/592aedc44d7d5b3e29740984252902f3e5402a1c) (MIT).
- **adapt** · Hover and focus, rendered contrast, field errors and reflow checks in
  the [UI/UX guide](../../../../user/practices/ui-ux.md). Synthetic Workbench trials
  reproduced tooltip dismissal and control-boundary contrast defects. The Saul
  field-error candidate remains unverified.

## Archify — 2026-10-23

- Source · [tt-a1i/archify](https://github.com/tt-a1i/archify/tree/25cf37080fc8b1dbe758a4efc3935b55f3327083) (MIT).
- **adapt** · Stable diagnostics and readiness checks for [UI reviews](../../../../skills/ui-discussion/references/review-surface.md).
  Separate meaning and geometry in read-only proposal comparisons with frozen
  feedback and explicit coverage limits. [Canvas authoring](../../../../plugins/repo-workbench/docs/canvas-authoring.md)

## Personal practice review — 2026-10-22

- `cursor/plugins/pstack` at `d1453c11d1dde9714d4c313c97d3a68432265c7f`
  (Lauren Tan, MIT, 0.15.29): **adapt** selected type/boundary,
  structural-learning and experience/verification concepts into `user/` and its
  maintenance process. Full orchestration remains outside adoption.
- `mattpocock/skills` at `5beb35b040e3de97e54fa9e386d7e42d15c295c2`:
  **already-covered**; all 18 files in the six selected directories match the
  existing pinned snapshot. No refresh or additional skills were installed.
- Local sources reviewed for the practice synthesis · TB3 `8044b9ac`, game `f3e353d`,
  Saul `1c1645f` and repo-kit `e994319`. Agent compliance remains unmeasured.
  Future additions follow [user instruction maintenance](../../../../docs/user-instructions.md).

## Shared suite adoption — 2026-10-14

Adopted six unchanged Matt skills from `49dd158d1076134a641b33efb035946536778336`:
`retro`, `improve-codebase-architecture`, `codebase-design`, `domain-modeling`,
`grilling`, and `writing-for-agents`. Complete directories and MIT license are
pinned in root `skills-lock.json`; root `skills/` is the shared product.
Review depth: selected skill bodies, dependencies, references and invocation
metadata. This is not adoption of Matt's tracker or ticket orchestration suite.
Local authority preserves accepted decisions and resolves document destinations.
See [suite maintenance](../../../../docs/skill-suite.md).

## Bounded refresh — 2026-09-21

Reviewed mapped behaviors in fresh temporary Git snapshots; earlier adaptation
provenance below remains retained. This was not an audit of every upstream skill
or a refresh of the web essays.

| Source | Reviewed commit | Disposition |
| --- | --- | --- |
| `mattpocock/skills` | `c55ee46073ed923f86ce59a5eb3b6d895095d1b7` | `already-covered`: decision frontiers, task completion, and conditional references. Preserve local decision locks and authorized continuation. |
| `AminBlg/SimpleEnglish` | `79b590fc8596523d92c26b1ea7e33236606ef069` | `adapt`: literal-protection and symlink-alias test scenarios for authoring/bootstrap defects. Implement local scanners and path checks; do not copy the upstream parser or global vocabulary policy. |
| `humanlayer/skills` | `ca7c8088db69e315a8b2deea43820270457f8f3c` | `already-covered`: smallest-useful visual grammar. Preserve local evidence labels, artifact intent, and environment-supported rendering. |

Local owners: `repo_kit/governance/authoring.py`,
`repo_kit/governance/bootstrap.py`, and their regression tests. The defects
were independently reproduced locally; upstream scenarios inform coverage, not
replacement implementations or new skill surfaces.

## mattpocock/skills

- Source: `https://github.com/mattpocock/skills.git`
- Branch: `main`
- Local mappings: `grilling`, `grill-with-docs`, `handoff`, Campaign model,
  skill vocabulary
- Attribution: preserve the existing `mattpocock/skills` note where adapted
  vocabulary or workflow remains.

### Last reviewed snapshot

- Date: 2026-08-17
- Commit: `068b6e0c62393147daf03530149cdce209c93da8`
- Findings:
  - `adapt`: `wayfinder` destination, fog, frontier, and maps-as-indexes into a
    bounded Campaign that links existing authorities.
  - `already-covered`: frontier batching, fact/decision separation, and
    confirmation gates.
  - `watch`: future `wayfinder` behavior that closes a demonstrated local gap.
  - `reject`: a new skill or tracking layer and its one-decision-per-session
    rule; existing work and decision records already own that information.
  - `reject`: `resolving-merge-conflicts`' never-abort rule; unsafe or ambiguous
    authority must be allowed to stop.

## AminBlg/SimpleEnglish

- Source: `https://github.com/AminBlg/SimpleEnglish.git`
- Branch: `main`
- Current owners: [authoring guidance](../../../../template/docs/rules/authoring.md) and
  [packaged checks](../../../../repo_kit/governance/authoring.py). The original review also covered `explain-layman`.
- Attribution: retain this commit and the authoring-doctrine note while adapted
  controlled-language ideas remain.

### Last reviewed snapshot

- Date: 2026-08-17
- Commit: `59bf6702197a5aadc96d197ea17f290d8d50dcd3`
- Findings:
  - `adapt`: one name per concept, explicit actors, simple assertions, ordered
    conditions, and protection of literals.
  - `reject`: its fixed dictionary, compliance claim, and a new skill surface;
    local glossaries, doctrine, checker, and explainer already own the behavior.

## Geoffrey Litt — Understanding is the new bottleneck

- Source: `https://www.geoffreylitt.com/2026/07/02/understanding-is-the-new-bottleneck`
- Reviewed: 2026-08-17
- Local mappings: `show-me`, `explain-layman`
- Findings:
  - `adapt`: background-first explanations, model-first change narratives, and
    interactive micro-worlds where they improve participation.
  - `reject`: a prescribed artifact format or another explainer skill; media are
    replaceable projections.

## humanlayer/skills

- Source: `https://github.com/humanlayer/skills.git`
- Branch: `main`
- Local mappings: `show-me`
- Attribution: keep the upstream MIT license with the managed skill and retain
  the reviewed commit in `SKILL.md`.

### Last reviewed snapshot

- Date: 2026-08-13
- Commit: `4d8d644ca747517973f58d7953f58d7cd07520cd`
- Findings:
  - `adopt`: the smallest-useful-visual grammar.
  - `adapt`: platform-specific opening to active-environment tools.
  - Keep source labels, mark hypothetical shapes, and require user intent before
    creating a durable artifact.


## OpenAI — Rethinking skills and prompts for GPT-6 Astra

- Source: https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra
- Published: 2026-09-11; reviewed: 2026-09-12 (web article, no Git revision).
- Local evidence: Qi `1629c95` supplied the committed concise `next-slice` and
  `show-gap` candidates; kit `c60fb19` already contains decision-acceptance and
  per-decision ADR corrections absent from Qi.
- `adapt`: task-sized completion, conditional reading, scoped verification,
  mode-specific handoff/practice/sync references, and discriminating descriptions.
- `already-covered`: scoped authority, evidence retention, explicit-only interaction
  modes, and the kit's acceptance/ADR corrections.
- Retained: authority and permission boundaries, frozen experiment evidence,
  deterministic checks for real contracts, and mandatory release gates. Shared
  skills remain suitable for multiple models; no model-specific behavior switch.
- Validation: structural and Copier checks plus scenario walkthroughs can assess
  preservation and routing. They do not establish model performance improvements.

## OpenAI — GPT-6.2 prompting guidance

- Source: [Using GPT-6.2](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.2-astra#prompting-best-practices), reviewed 2026-11-19.
- Local evidence: repo-kit `7fca8eb`, `bdbe57d`; Saul `12d0fc5`, `f42b8c6`; med-assets `6be2449`, `d828d8e`, `00b2cbd`.
- `adapt`: lead with intent and completion evidence, leave reversible execution choices to the agent, and keep ordered steps where readers depend on them. [Documentation practice](../../../../user/practices/documentation.md) owns the standard.

## backnotprop/pstack statechart

- Source: https://github.com/backnotprop/pstack/tree/6c75f4e67546c2ddbf9634734c1e3ebbea34861a/skills/statechart
- Reviewed: 2026-11-03; `SKILL.md`, `scripts/ir.ts`, `scripts/pipeline.ts`.
- Local mapping: `ui-discussion` behavior atlas scaffold.
- `adapt`: agent-authored reader labels and grouping, explicit IR, pure deterministic
  projection, coverage and guard boundaries.
- `reject` for this slice: TLA+/TLC, Java and Mermaid toolchain requirements. The
  atlas visualizes a supplied model and does not claim formal verification.
- No upstream source was copied or installed.
