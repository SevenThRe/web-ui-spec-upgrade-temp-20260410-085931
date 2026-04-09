# Product Surface Information Architecture

This document is the canonical information architecture and positioning contract for the DocAPI product surface introduced in Phases 21-25.

Use it to define:

- what the homepage at `/` must communicate
- what the operator workspace at `/app` must own
- how the two surfaces relate without collapsing into one confused screen
- what content and interaction primitives later implementation phases may build on

## Product Positioning

DocAPI is a local-first document orchestration product for teams that must turn real enterprise code into reviewable Excel-based API and UI design workbooks.

The product is for:

- operators who run batches, inspect evidence, and route follow-up work
- engineering leads who need trustworthy workbook delivery without manual spreadsheet drafting
- reviewers who must compare generated workbooks against internal quality expectations

The product is not:

- a generic AI dashboard
- a chat-first assistant shell
- a backend observability console
- a fake analytics landing page with vanity counters and empty status cards

Positioning rule:

- The homepage must explain the product in outcome language first.
- The operator workspace must expose the workflow in task language first.
- Neither surface should require the user to understand internal script names before they can orient themselves.

## Route Model

The product intentionally uses two primary surfaces:

| Route | Surface | Primary user question | Primary job |
|---|---|---|---|
| `/` | Homepage | "What is this product, and why does it exist?" | Explain product value, workflow, trust model, and route users to the right next step |
| `/app` | Operator workspace | "What do I need to do next?" | Run, inspect, review, and route document-generation workflow stages |

Separation rule:

- `/` is narrative and orientation-first.
- `/app` is workflow and action-first.
- `/` may preview workflow states, but it must not impersonate the operator console.
- `/app` may reinforce product language, but it must not become a marketing page.

## Audience Hierarchy

The homepage and operator workspace serve overlapping but different user moments.

### Homepage priority order

1. New evaluator or internal buyer
2. Existing operator returning after a gap
3. Technical stakeholder validating product credibility

### Operator workspace priority order

1. Active operator managing batch work
2. Reviewer checking evidence and workbook readiness
3. Technical lead investigating workflow state or follow-up direction

Implication:

- The homepage should front-load clarity and trust.
- The operator workspace should front-load queue state and stage transitions.

## Homepage Information Architecture

The homepage content model is ordered deliberately.

| Section | Purpose | Must answer |
|---|---|---|
| Global header | Establish product identity and route split | What is DocAPI, and where do I go next? |
| Hero | State product promise and workflow shape | What does the product actually do? |
| Workflow narrative | Show scan → review → validate → deliver flow | How does the system move from code to workbook? |
| Proof / trust layer | Explain why the output is trustworthy | Why should I trust this process in an enterprise setting? |
| Surface split | Explain `/` vs `/app` | Why are there two routes instead of one dashboard? |
| Operator outcomes | Show what operators gain | How does this reduce manual spreadsheet work and review debt? |
| Footer / action rail | Route to `/app` and docs | What should I do next? |

Homepage copy rules:

- Lead with "generate reviewable Excel design documents from real code" before implementation detail.
- Mention local-first, reviewable, and evidence-backed behavior before model/provider details.
- Avoid raw internal nouns such as `batch-control-plane.json` in the hero or primary narrative.
- Show the portal/operator relationship explicitly instead of assuming the user understands it.

Homepage anti-patterns:

- KPI tiles with invented numbers
- faux-admin dashboards used as the hero
- backend-package terminology in the first screen
- dense CLI snippets before the product value is established

## Operator Workspace Information Architecture

The operator workspace should be structured around workflow stages instead of implementation subsystems.

| Zone | Purpose | Typical content |
|---|---|---|
| Workflow rail | Show where the current work sits | queued, running, review, passed, failed states |
| Intake / scope panel | Define or inspect target scope | target families, batch scope, current selection |
| Active queue | Show what requires attention now | items needing review, repair, rerun, or approval |
| Run evidence | Expose artifacts and gate status | workbook, findings, validation, artifact links |
| Follow-up routing | Clarify ownership | writer, gate, regression, operator actions |
| Admin / debug shelf | Keep lower-priority technical details available but separated | raw artifact links, diagnostics, execution notes |

Operator workspace rules:

- Organize the screen by user task: choose scope, watch progress, review evidence, route next action.
- Keep raw technical artifacts accessible, but secondary.
- Use the same product vocabulary as the homepage for workflow states and stage names.
- Make "what needs attention now" visually stronger than passive metadata.

Operator workspace anti-patterns:

- leading with debug panes
- mixing marketing prose into task-critical panels
- presenting every JSON artifact at equal visual priority
- using separate naming for the same workflow state across surfaces

## Shared Content Model

The two routes must share one product model even though they emphasize different jobs.

| Shared concept | Homepage wording | Operator wording |
|---|---|---|
| Scope | choose what to document | target scope |
| Generate | turn code into workbook evidence | run generation |
| Review | inspect workbook and findings | review queue |
| Validate | confirm trust and quality | gates and validation |
| Deliver | publish the workbook with evidence | passed / ready for handoff |
| Learn | capture defects and route hardening | feedback and follow-up |

Shared language rules:

- Prefer "workflow", "evidence", "review", and "delivery" over internal-only implementation nouns.
- Keep route names literal: homepage, operator workspace.
- Reserve low-level artifact names for secondary help text and drill-down surfaces.

## Visual and Narrative Constraints for Later Phases

Phase 22 and later implementation work must respect these constraints:

- The homepage should feel like a product story, not a dashboard collage.
- The first screen should visualize movement through a workflow rather than static metric cards.
- The operator workspace should feel like the operational counterpart of the same brand, not a separate internal tool.
- Visual hierarchy must separate primary actions from diagnostic detail.
- Bilingual terminology may appear later, but the structural content model should stay stable.

## Deferred Items

These items are intentionally not solved by this IA phase:

- final hero art direction
- detailed operator interactions and controls
- bilingual copy switch behavior
- full design-token inventory
- acceptance checklist and rollout packaging

Those belong to Phases 22-25.
