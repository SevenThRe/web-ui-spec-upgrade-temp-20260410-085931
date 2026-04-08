# web-ui-spec-upgrade

## What This Is

This project generates Japanese-style UI and API design workbooks for the SociaX codebase, with a strong focus on Excel output that matches internal enterprise templates. It currently combines deterministic code scanning, config-driven workbook generation, and reference-driven formatting so documentation can be reproduced from source code instead of handwritten from scratch.

## Core Value

Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## Current State

**Latest shipped milestone:** `v0.1 Local Agentic API Docs` on 2026-04-08

**Shipped capabilities:**
- One-click API discovery, selection, analysis, draft generation, and workbook export through `docapi`
- Ollama-compatible local provider integration with prompt/response/audit artifacts
- Explicit `review` and `repair` stages with config-only fixes and repaired workbook outputs
- Workbook fidelity validation plus progress-workbook-aware output naming

## Current Milestone: v0.2 CLI Distribution & Hot Update

**Goal:** Turn the current `docapi` workflow into a distributable CLI that other users can install, update, and use from one command path on their own machines.

**Target features:**
- One-command installation on a clean machine without cloning the repo manually
- Built-in hot update / self-update flow for installed CLI users
- One-command maintainer release/deploy flow that publishes versioned install/update artifacts

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

- ✓ Generate API Excel workbooks from config JSON with reference-style request/response sheets — pre-milestone baseline
- ✓ Translate MyBatis SQL into Japanese-oriented processing detail blocks with concrete DB table visibility — pre-milestone baseline
- ✓ Name output workbooks from the progress workbook mapping when a matching feature is found — pre-milestone baseline
- ✓ Provide a CLI entrypoint that lets a user scan a backend directory, list APIs, choose one, and generate API documentation without manual JSON authoring — v0.1
- ✓ Standardize intermediate artifacts so scan, draft, review, repair, and export stages can run independently and be audited — v0.1
- ✓ Add local-model-compatible agent orchestration so review and rewrite can run through Ollama or other on-prem inference backends — v0.1

### Active

<!-- Current scope. Building toward these. -->

- [ ] Package the CLI so another user can install it on a different machine with one command
- [ ] Add a self-update path so installed users can hot update without recloning or manual file replacement
- [ ] Add a one-command maintainer release flow that publishes the artifacts needed for install and update
- [ ] Verify first-run bootstrap on a clean machine so install leads to usable CLI behavior, not just files on disk

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- Full UI for orchestration and document review — CLI-first is enough for this milestone and keeps the architecture focused
- Cloud-only LLM dependency — rejected because the project needs a secure local-first path
- Automatic zero-touch perfection for all legacy APIs — quality will improve iteratively through review and repair loops
- Background auto-update daemon — explicit user-invoked update is safer for enterprise CLI environments

## Context

The repository now ships a working local-first API documentation pipeline under `web-ui-spec-unpacked-20260327/scripts/`, including scan, analyze, draft, generate, review, repair, and workbook validation stages. The next milestone is about productizing that CLI so it can leave the dev machine: packaging the command, bundling required assets, defining an update channel, and giving maintainers a repeatable release/deploy command instead of ad hoc local setup.

## Constraints

- **Security**: Local-first model execution is preferred — source code and generated documentation should not require cloud upload by default
- **Template fidelity**: Output must stay close to internal SociaX reference Excel documents — users compare generated workbooks directly against those references
- **Auditability**: Intermediate artifacts must be retained as JSON or markdown — document changes need to be explainable and reproducible
- **Brownfield compatibility**: The pipeline must work against existing Socia2026 backend package structures and MyBatis XML patterns — no greenfield assumptions
- **Operational simplicity**: CLI usage must remain practical for engineers — manual preparation should be minimal
- **Cross-machine install**: Required templates, config defaults, and runtime assets must ship with the CLI package — install cannot depend on this repo layout existing on the user's machine
- **Update safety**: Hot update must preserve user config and avoid destructive replacement of local artifacts by default

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Keep scan and base draft deterministic | Endpoint discovery, parameter extraction, and mapper tracing are more reliable in scripts than in LLM inference | ✓ Good |
| Use AI for review and repair instead of raw extraction | Template alignment, prose quality, and iterative correction are the highest-value AI tasks | ✓ Good |
| Prioritize Ollama-compatible provider abstraction | Local inference is necessary for security-sensitive source code handling | ✓ Good |
| Use JSON artifacts between pipeline stages | This supports auditing, retries, and modular agent orchestration | ✓ Good |
| Keep repair limited to `api_config.json` changes | Workbook cell mutation is harder to audit and easier to destabilize | ✓ Good |
| Productize as a real installable CLI before adding wider orchestration features | Distribution and update are the next bottlenecks to adoption outside the dev machine | — Pending |

---
*Last updated: 2026-04-08 after starting milestone v0.2*
