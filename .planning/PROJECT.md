# web-ui-spec-upgrade

## What This Is

This project generates Japanese-style UI and API design workbooks for the SociaX codebase, with a strong focus on Excel output that matches internal enterprise templates. It currently combines deterministic code scanning, config-driven workbook generation, and reference-driven formatting so documentation can be reproduced from source code instead of handwritten from scratch.

## Core Value

Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## Current State

**Latest shipped milestone:** `v0.3 Team Ops & Quality Hardening` on 2026-04-08

**Shipped capabilities:**
- One-click API discovery, selection, analysis, draft generation, and workbook export through `docapi`
- Ollama-compatible local provider integration with prompt/response/audit artifacts
- Explicit `review` and `repair` stages with config-only fixes and repaired workbook outputs
- Workbook fidelity validation plus progress-workbook-aware output naming
- Distributable CLI install, self-update, and release workflows
- Deterministic multi-target batch planning and resumable execution-state persistence
- Canonical AI team workflow, role contracts, and feedback-learning loop documentation
- Shared batch control-plane status across planner, executor, and run-local artifacts
- Stage-owned routing for reviewer/repairer and other worker queues
- Multi-pattern workbook validation with profile-level evidence
- Glossary enrichment that merges code-derived glossary data with docs and workbook terminology

## Current Milestone: v0.4 Promotion & Historical Quality Intelligence

**Goal:** Promote proven repo-local API-spec orchestration into a more operator-friendly product surface while turning feedback and accepted-output history into stronger automatic quality intelligence.

**Target features:**
- Promote selected API-spec tooling from `web-ui-spec-unpacked-20260327/` into the primary package without regressing current runs
- Expose batch/team workflows through a more operator-friendly surface than raw script invocation
- Automatically open regression or hardening work items from classified feedback
- Compare current workbook snapshots against historically accepted outputs for the same API family
- Define the AI agent team and workflow as a product-level spec, including the operator journey and the current missing portal feedback intake surface
- Ship a static product-surface prototype for `/` and `/app` that demonstrates the intended homepage narrative, operator workspace IA, shared terminology, and acceptance posture for the later product thread

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

- ✓ Generate API Excel workbooks from config JSON with reference-style request/response sheets — pre-milestone baseline
- ✓ Translate MyBatis SQL into Japanese-oriented processing detail blocks with concrete DB table visibility — pre-milestone baseline
- ✓ Name output workbooks from the progress workbook mapping when a matching feature is found — pre-milestone baseline
- ✓ Provide a CLI entrypoint that lets a user scan a backend directory, list APIs, choose one, and generate API documentation without manual JSON authoring — v0.1
- ✓ Standardize intermediate artifacts so scan, draft, review, repair, and export stages can run independently and be audited — v0.1
- ✓ Add local-model-compatible agent orchestration so review and rewrite can run through Ollama or other on-prem inference backends — v0.1
- ✓ Package the CLI so another user can install it on a different machine with one command — v0.2
- ✓ Add a self-update path so installed users can hot update without recloning or manual file replacement — v0.2
- ✓ Add a one-command maintainer release flow that publishes the artifacts needed for install and update — v0.2
- ✓ Verify first-run bootstrap on a clean machine so install leads to usable CLI behavior, not just files on disk — v0.2

### Active

<!-- Current scope. Building toward these. -->

- [ ] Promote selected API-spec capabilities from `web-ui-spec-unpacked-20260327/` into the primary package without regressing current runs
- [ ] Expose batch/team workflows through a more operator-friendly surface than raw script invocation
- [ ] Automatically open regression or hardening work items from classified feedback
- [ ] Compare current workbook snapshots against historically accepted outputs for the same API family
- [ ] Define the AI agent team and workflow as a product-level specification, including formal operator-facing feedback intake expectations
- [x] Establish a static product-surface prototype for `/` and `/app` with shared IA, language, and acceptance guidance

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- Full UI for orchestration and document review — CLI-first is enough for this milestone and keeps the architecture focused
- Cloud-only LLM dependency — rejected because the project needs a secure local-first path
- Automatic zero-touch perfection for all legacy APIs — quality will improve iteratively through review and repair loops
- Background auto-update daemon — explicit user-invoked update is safer for enterprise CLI environments
- Direct freeform workbook cell surgery as the primary repair mode — deterministic config and gate improvements remain the preferred path

## Context

The repository now has three layers: deterministic doc generation, CLI distribution, and repo-local orchestration contracts. `v0.3` closed the core team-ops gap by adding shared batch state, explicit owner routing, richer validation, and enriched terminology reuse. The next gap is productization and historical quality intelligence: promotion into the primary package, easier operator entrypoints, stronger automatic regression opening, and deeper comparison against accepted workbook families.

## Constraints

- **Security**: Local-first model execution is preferred — source code and generated documentation should not require cloud upload by default
- **Template fidelity**: Output must stay close to internal SociaX reference Excel documents — users compare generated workbooks directly against those references
- **Auditability**: Intermediate artifacts must be retained as JSON or markdown — document changes need to be explainable and reproducible
- **Brownfield compatibility**: The pipeline must work against existing Socia2026 backend package structures and MyBatis XML patterns — no greenfield assumptions
- **Operational simplicity**: CLI usage must remain practical for engineers — manual preparation should be minimal
- **Cross-machine install**: Required templates, config defaults, and runtime assets must ship with the CLI package — install cannot depend on this repo layout existing on the user's machine
- **Update safety**: Hot update must preserve user config and avoid destructive replacement of local artifacts by default
- **Quality gates before polish**: Scale work must tighten validation and trust/quality gates before broadening automation aggressively
- **Shared artifact discipline**: Multi-agent or multi-stage operation must coordinate through durable files, not implicit conversational state

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Keep scan and base draft deterministic | Endpoint discovery, parameter extraction, and mapper tracing are more reliable in scripts than in LLM inference | ✓ Good |
| Use AI for review and repair instead of raw extraction | Template alignment, prose quality, and iterative correction are the highest-value AI tasks | ✓ Good |
| Prioritize Ollama-compatible provider abstraction | Local inference is necessary for security-sensitive source code handling | ✓ Good |
| Use JSON artifacts between pipeline stages | This supports auditing, retries, and modular agent orchestration | ✓ Good |
| Keep repair limited to `api_config.json` changes | Workbook cell mutation is harder to audit and easier to destabilize | ✓ Good |
| Productize as a real installable CLI before adding wider orchestration features | Distribution and update are the next bottlenecks to adoption outside the dev machine | ✓ Good |
| Separate Writer, Gates, Repair, and Feedback as explicit roles | This keeps generation, approval, and learning auditable | ✓ Good |
| Next milestone should focus on team-scale operations and quality hardening | Throughput without stronger quality evidence would just scale review debt | ✓ Good |
| Promote the next wave of capability only after v0.3 batch state and quality-hardening contracts are proven | Shipping more operator surface before shared state and validation maturity would increase workflow drift | ✓ Good |
| v0.4 should focus on promotion and historical quality intelligence before any browser-first orchestration UI | The next bottleneck is packaging and quality leverage, not yet another coordination surface | — Pending |

---
*Last updated: 2026-04-08 after starting milestone v0.4*
