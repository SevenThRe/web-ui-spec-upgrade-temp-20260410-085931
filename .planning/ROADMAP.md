# Roadmap: web-ui-spec-upgrade

## Milestones

- 🚧 **v0.4 Promotion & Historical Quality Intelligence** — Phases 16-31 (active)
- ✅ **v0.3 Team Ops & Quality Hardening** — Phases 12-15 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.3-ROADMAP.md`
- ✅ **v0.2 CLI Distribution & Hot Update** — Phases 5-11 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.2-ROADMAP.md`
- ✅ **v0.1 Local Agentic API Docs** — Phases 1-4 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.1-ROADMAP.md`

## Phases

## Current Milestone Summary

- Phases: 16
- Requirements mapped: 18 / 18 current milestone requirements
- Starting phase number: 16

## Milestone Checklist

- [x] **Phase 16: Promote API-spec tooling into the primary package**
- [x] **Phase 17: Operator-facing batch workflow surface**
- [x] **Phase 18: Feedback-driven hardening work item automation**
- [x] **Phase 19: Historical accepted-workbook comparison**
- [x] **Phase 20: Product-grade AI agent team and workflow specification**
- [x] **Phase 21: Product homepage information architecture and positioning** (completed 2026-04-08)
- [x] **Phase 22: Flow-centric landing hero and visual narrative system** (completed 2026-04-08)
- [x] **Phase 23: Operator app information architecture and workflow refactor** (completed 2026-04-08)
- [x] **Phase 24: Shared terminology, bilingual content, and design-system hardening** (completed 2026-04-08)
- [x] **Phase 25: End-to-end product polish, acceptance, and operator rollout** (completed 2026-04-08)
- [x] **Phase 26: Live product homepage implementation in the real frontend** (completed 2026-04-08)
- [x] **Phase 27: Live operator app refactor in the production routes** (completed 2026-04-08)
- [x] **Phase 28: Production design system and bilingual content integration** (completed 2026-04-08)
- [x] **Phase 29: Production acceptance, cutover, and removal of prototype drift** (completed 2026-04-08)
- [x] **Phase 30: Controlled self-learning upgrade surface for docapi** (completed 2026-04-09)
- [ ] **Phase 31: Reference-workbook UI-spec standardization for shared Vue components**

## Plan Progress

| Phase | Plans Complete | Status | Last Updated |
|---|---|---|---|
| 16 | 1 / 1 | Completed | 2026-04-08 |
| 17 | 1 / 1 | Completed | 2026-04-08 |
| 18 | 1 / 1 | Completed | 2026-04-08 |
| 19 | 1 / 1 | Completed | 2026-04-08 |
| 20 | 1 / 1 | Completed | 2026-04-08 |
| 21 | 1 / 1 | Completed | 2026-04-08 |
| 22 | 1 / 1 | Completed | 2026-04-08 |
| 23 | 1 / 1 | Completed | 2026-04-08 |
| 24 | 1 / 1 | Completed | 2026-04-08 |
| 25 | 1 / 1 | Completed | 2026-04-08 |
| 26 | 1 / 1 | Completed | 2026-04-08 |
| 27 | 1 / 1 | Completed | 2026-04-08 |
| 28 | 1 / 1 | Completed | 2026-04-08 |
| 29 | 1 / 1 | Completed | 2026-04-08 |
| 30 | 2/2 | Complete | 2026-04-09 |
| 31 | 0 / 3 | Planned | 2026-04-09 |

## Current Milestone Phases

| # | Phase | Goal | Requirements | Success Criteria |
|---|-------|------|--------------|------------------|
| 16 | Promote API-spec tooling into the primary package | Move proven API-spec generation and quality-hardening capabilities out of the unpacked snapshot into the primary package surface with verification parity | PROM-01 | 3 |
| 17 | Operator-facing batch workflow surface | Replace raw repo-local script invocation with a more operator-friendly workflow surface for batch planning, execution, control-plane refresh, and owner routing | PROM-02 | 3 |
| 18 | Feedback-driven hardening work item automation | Turn classified feedback into deterministic hardening or regression work items that operators can queue and track | QUAL-03 | 3 |
| 19 | Historical accepted-workbook comparison | Compare generated workbooks against historically accepted outputs for the same API family and emit structured drift evidence | QUAL-04 | 3 |
| 20 | Product-grade AI agent team and workflow specification | Define the product-level AI team roles, workflow states, operator surface, and feedback intake contract so the system is specified as a coherent product instead of only a script/tool chain | PROD-05 | 3 |
| 21 | Product homepage information architecture and positioning | Define the homepage as a real product homepage that states what the product is, who it serves, and how the portal relates to the operator workflow | UX-03 | 3 |
| 22 | Flow-centric landing hero and visual narrative system | Build a flow-centric hero and section narrative that communicates route scan, candidate review, validation, and workbook delivery without dashboard clutter | UX-04 | 3 |
| 23 | Operator app information architecture and workflow refactor | Re-architect the operator app around clear workflow stages, lower cognitive load, and a more product-grade operational surface | UX-05 | 3 |
| 24 | Shared terminology, bilingual content, and design-system hardening | Normalize bilingual product terminology, reusable visual patterns, and interaction contracts so the portal and operator app read as one system | UX-06 | 3 |
| 25 | End-to-end product polish, acceptance, and operator rollout | Finish polish, acceptance criteria, docs alignment, and rollout readiness for the productized portal and operator app | UX-07 | 3 |
| 26 | Live product homepage implementation in the real frontend | Ship the real homepage in the production React frontend so `/` becomes the product portal without breaking `/app` | UX-08 | 4 |
| 27 | Live operator app refactor in the production routes | Refactor the live `/app` operator surface around task flow, candidate review, and artifact handling without removing core controls | UX-09 | 4 |
| 28 | Production design system and bilingual content integration | Consolidate the shipped SPA around one bilingual design system, shared copy model, and reusable visual primitives | UX-10 | 4 |
| 29 | Production acceptance, cutover, and removal of prototype drift | Finalize acceptance, documentation, and cleanup so the real SPA replaces the prototype thread cleanly | UX-11 | 4 |
| 30 | Controlled self-learning upgrade surface for docapi | Add a governed local learning control plane for approved writer/gate rule-pack promotion and curated accepted-baseline family memory without making runtime behavior self-modifying | QUAL-05, QUAL-06 | 4 |
| 31 | Reference-workbook UI-spec standardization for shared Vue components | Standardize extraction and generation of shared Vue component UI specs from reference workbooks, including layout objects, prop/event contracts, and example rule blocks | QUAL-07, QUAL-08 | 3 |

## Current Status

Milestone `v0.4 Promotion & Historical Quality Intelligence` now has three completed anchors:

- Phase 16 completed the primary-package API-spec promotion spine without regressing the tuned XLSX generation path.
- Phases 17-19 completed the requested operator workflow window:
  - batch operator commands now live in `docapi`
  - classified feedback now opens durable work items
  - accepted baseline comparison now adds gate evidence
- Phase 20 completed the product-thread correction for the AI team / workflow specification.
- Phases 21-25 completed a static product-surface prototype for `/` and `/app`, plus the supporting IA, language-system, acceptance, and rollout docs.
- Phases 26-29 are now completed in the real `docapi-tools` SPA rather than in the earlier prototype thread.
- The live homepage and operator app were browser-validated through `docapi server`, and the real frontend now acts as the authoritative product surface.
- Phase 30 is now completed and verified against `QUAL-05` and `QUAL-06`.
- Phase 31 is now planned as a three-wave shared-component UI-spec follow-up driven by the `itemBox` reference workbook and the real `itembox.vue` implementation:
  - Plan `31-01` defines the component contract model, analyzer path, canonical sample, and docs
  - Plan `31-02` renders component-mode workbooks from that contract, including deterministic example-block handling
  - Plan `31-03` validates component-mode workbooks and reports workbook-to-code drift explicitly

Next action: review the new Phase 31 plan set, then run `$gsd-execute-phase 31` when ready to implement the shared-component UI-spec standardization track.

### Phase 16: Promote API-spec tooling into the primary package

**Goal:** Move proven API-spec generation and quality-hardening capabilities out of the unpacked snapshot into the primary package surface with verification parity.
**Requirements**: PROM-01
**Depends on:** Phase 15
**Plans:** 1 plan

Plans:
- [x] 16-01: Promote minimal verified API-spec spine into the primary package surface

**Success criteria:**
1. The promoted primary-package surface can run the selected API-spec workflow without depending on `web-ui-spec-unpacked-20260327/` as the execution root.
2. Promotion preserves verified behavior for at least one real or fixture-backed API-spec flow.
3. Snapshot-only assumptions are identified explicitly rather than leaking silently into the promoted surface.

### Phase 17: Operator-facing batch workflow surface

**Goal:** Replace raw repo-local script invocation with a more operator-friendly workflow surface for batch planning, execution, control-plane refresh, and owner routing.
**Requirements**: PROM-02
**Depends on:** Phase 16
**Plans:** 1 plan

Plans:
- [x] 17-01: Promote batch planning, execution, control-plane refresh, and owner routing into the main `docapi` CLI

**Success criteria:**
1. Operators can invoke batch planning, execution, control-plane refresh, and owner routing from a more user-facing command surface.
2. The new surface still preserves the durable JSON artifacts introduced in earlier milestones.
3. Existing repo-local flows remain debuggable and scriptable rather than becoming opaque wrappers.

### Phase 18: Feedback-driven hardening work item automation

**Goal:** Turn classified feedback into deterministic hardening or regression work items that operators can queue and track.
**Requirements**: QUAL-03
**Depends on:** Phase 17
**Plans:** 1 plan

Plans:
- [x] 18-01: Convert classified feedback into durable queued work items for writer/gate/regression follow-up

**Success criteria:**
1. Classified feedback can emit durable work-item artifacts instead of only advisory classification output.
2. Work items distinguish writer hardening, gate hardening, and regression follow-up clearly enough for operators to route them.
3. Operators can inspect pending or completed hardening work without re-reading raw feedback JSON manually.

### Phase 19: Historical accepted-workbook comparison

**Goal:** Compare generated workbooks against historically accepted outputs for the same API family and emit structured drift evidence.
**Requirements**: QUAL-04
**Depends on:** Phase 18
**Plans:** 1 plan

Plans:
- [x] 19-01: Add accepted baseline comparison as machine-readable gate evidence

**Success criteria:**
1. Gates can evaluate a generated workbook against one or more accepted historical family baselines.
2. Drift reports stay machine-readable and distinguish review-level wording/layout drift from harder structural failures.
3. Historical comparison complements rather than replaces the deterministic validation and control-plane artifacts already in place.

### Phase 20: Product-grade AI agent team and workflow specification

**Goal:** Define the product-level AI team roles, workflow states, operator surface, and feedback intake contract so the system is specified as a coherent product instead of only a script/tool chain.
**Requirements**: PROD-05
**Depends on:** Phase 19
**Plans:** 1 plan

Plans:
- [x] 20-01: Freeze the canonical product-grade AI team/workflow contract and align supporting docs

**Success criteria:**
1. The repository contains one canonical product-spec view of the AI agent team, including roles, handoffs, control-plane states, and workflow boundaries.
2. The spec defines where operator actions begin and end, including the current gap that no formal portal feedback intake surface exists yet.
3. The spec clearly separates product workflow concerns from snapshot/runtime implementation details so later phases can implement against a stable contract.

### Phase 21: Product homepage information architecture and positioning

**Goal:** Define the homepage as a real product homepage that states what the product is, who it serves, and how the portal relates to the operator workflow.
**Requirements**: UX-03
**Depends on:** Phase 20
**Plans:** 1/1 plans complete

Plans:
- [x] 21-01: Define the homepage IA, route split, and requirement traceability for the appended product-surface phases

**Success criteria:**
1. The landing page answers what DocAPI is, who it is for, and why `/` and `/app` are separate surfaces.
2. Product framing is clear without relying on internal jargon, mock-looking counters, or backend-centric terminology in the hero.
3. The resulting IA gives later hero and operator-app redesign work a stable content model to implement against.

### Phase 22: Flow-centric landing hero and visual narrative system

**Goal:** Build a flow-centric hero and section narrative that communicates route scan, candidate review, validation, and workbook delivery without dashboard clutter.
**Requirements**: UX-04
**Depends on:** Phase 21
**Plans:** 1/1 plans complete

Plans:
- [x] 22-01: Build the flow-centric homepage hero and shared landing visual system under `product-surface/`

**Success criteria:**
1. The hero visually communicates DocAPI's core workflow as a product flow rather than a card pile or admin dashboard.
2. The visual narrative explains route scan, review, validation, and workbook delivery with minimal explanatory prose.
3. The landing page feels closer to a premium product homepage standard than an internal tool shell.

### Phase 23: Operator app information architecture and workflow refactor

**Goal:** Re-architect the operator app around clear workflow stages, lower cognitive load, and a more product-grade operational surface.
**Requirements**: UX-05
**Depends on:** Phase 22
**Plans:** 1/1 plans complete

Plans:
- [x] 23-01: Implement the `/app` operator workspace around workflow stages, queue state, and evidence review

**Success criteria:**
1. The operator surface is organized around user tasks and workflow stages instead of raw data panes or debug-first layouts.
2. Queue state, candidate review, generation, artifacts, and admin details are separated cleanly enough to reduce scanning cost.
3. The operator app looks and reads like the same product as the homepage rather than a disconnected internal screen.

### Phase 24: Shared terminology, bilingual content, and design-system hardening

**Goal:** Normalize bilingual product terminology, reusable visual patterns, and interaction contracts so the portal and operator app read as one system.
**Requirements**: UX-06
**Depends on:** Phase 23
**Plans:** 1/1 plans complete

Plans:
- [x] 24-01: Normalize shared terminology, bilingual labels, and reusable design-system rules across `/` and `/app`

**Success criteria:**
1. Chinese and English copy use the same product model and avoid internal-only wording drift.
2. Shared components, naming, and state terminology are consistent across landing and operator surfaces.
3. Design and interaction patterns are reusable enough that later product work does not reintroduce page-by-page divergence.

### Phase 25: End-to-end product polish, acceptance, and operator rollout

**Goal:** Finish polish, acceptance criteria, docs alignment, and rollout readiness for the productized portal and operator app.
**Requirements**: UX-07
**Depends on:** Phase 24
**Plans:** 1/1 plans complete

Plans:
- [x] 25-01: Polish the full product surface, add launch docs, and capture acceptance guidance

**Success criteria:**
1. The landing page and operator app both pass a coherent product-grade review for positioning, IA, interaction quality, and visual consistency.
2. README, product docs, and in-app terminology match the shipped experience instead of describing an older tool-centric model.
3. The product is ready for human acceptance review with clear residual gaps, if any, documented explicitly.

### Phase 26: Live product homepage implementation in the real frontend

**Goal:** Ship the real homepage in the production React frontend so `/` becomes the product portal without breaking `/app`.
**Requirements**: UX-08
**Depends on:** Phase 25
**Plans:** 1/1 plans complete

Plans:
- [x] 26-01: Re-anchor planning metadata and refactor the live homepage in `docapi-tools`

**Success criteria:**
1. The live homepage is implemented in the actual `docapi-tools` SPA instead of a sidecar prototype.
2. The homepage explains the product clearly while preserving `/app` as the operator workspace.
3. The hero uses a more meaningful interactive product-stage model instead of placeholder cards or vanity outputs.
4. Planning metadata clearly marks the live-frontend follow-up track so later phases continue in the right repository.

### Phase 27: Live operator app refactor in the production routes

**Goal:** Refactor the live `/app` operator surface around task flow, candidate review, and artifact handling without removing core controls.
**Requirements**: UX-09
**Depends on:** Phase 26
**Plans:** 1/1 plans complete

Plans:
- [x] 27-01: Refactor the live `/app` operator surface around task creation, queue review, candidate confirmation, and artifact delivery

### Phase 28: Production design system and bilingual content integration

**Goal:** Consolidate the shipped SPA around one bilingual design system, shared copy model, and reusable visual primitives.
**Requirements**: UX-10
**Depends on:** Phase 27
**Plans:** 1/1 plans complete

Plans:
- [x] 28-01: Unify bilingual product language, shared UI primitives, and homepage/operator content models in the production SPA

### Phase 29: Production acceptance, cutover, and removal of prototype drift

**Goal:** Finalize acceptance, documentation, and cleanup so the real SPA replaces the prototype thread cleanly.
**Requirements**: UX-11
**Depends on:** Phase 28
**Plans:** 1/1 plans complete

Plans:
- [x] 29-01: Validate the live SPA, update product docs, and close prototype drift in planning state

### Phase 30: Controlled self-learning upgrade surface for docapi

**Goal:** Add a governed local learning control plane for approved writer/gate rule-pack promotion and curated accepted-baseline family memory without making `docapi` self-modifying.
**Requirements**: QUAL-05, QUAL-06
**Depends on:** Phase 29
**Plans:** 2/2 plans complete

Plans:
- [x] 30-01: Govern writer/gate learning proposals, immutable rule-pack promotion, activation, and rollback
- [x] 30-02: Add curated accepted-baseline family adoption and automatic family resolution for compare/gate flows

**Success criteria:**
1. Approved writer/gate learning proposals can move through `proposal -> validate -> approve -> promote -> activate` without silently mutating active runtime packs.
2. Promoted writer/gate packs are stored as immutable local snapshots with explicit active-alias metadata and rollback support.
3. Accepted-baseline family membership is curated into managed local storage with provenance and stable hashes instead of relying on arbitrary historical `output/` paths.
4. `accepted-compare` and `gate` can resolve curated family baselines automatically from managed registry state while preserving explicit baseline-path overrides for debugging.

### Phase 31: Reference-workbook UI-spec standardization for shared Vue components

**Goal:** Define a deterministic extraction and generation standard for shared Vue component UI specs from curated reference workbooks such as `itemBox`, covering layout objects, prop/event contracts, visual rules, and example blocks.
**Requirements**: QUAL-07, QUAL-08
**Depends on:** Phase 30
**Plans:** 3 plans

Plans:
- [ ] 31-01: Define component-mode contract extraction and the canonical `itemBox` sample/config surface
- [ ] 31-02: Render component-mode shared Vue workbooks from the canonical contract
- [ ] 31-03: Validate component-mode workbooks and report workbook-to-code drift

**Success criteria:**
1. The repository defines one component-mode UI-spec standard that covers cover/header linkage, external overview, object-level layout contract, and revision-history scaffolding without treating the component as a full screen or API flow.
2. Generation inputs and extraction rules can derive props, defaults, events, and conditional display/visual rules from Vue component evidence and curated config, with explicit support for example blocks or image placeholders where needed.
3. Source-of-truth mismatches between the workbook and component implementation, such as `repeatDrag` vs `repeatDragFlag`, are surfaced explicitly instead of being silently normalized away.

---
*Roadmap updated on 2026-04-09 after planning Phase 31*
