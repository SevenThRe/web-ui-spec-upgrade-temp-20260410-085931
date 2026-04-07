# web-ui-spec-upgrade

## What This Is

This project generates Japanese-style UI and API design workbooks for the SociaX codebase, with a strong focus on Excel output that matches internal enterprise templates. It currently combines deterministic code scanning, config-driven workbook generation, and reference-driven formatting so documentation can be reproduced from source code instead of handwritten from scratch.

## Core Value

Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## Current Milestone: v0.1 Local Agentic API Docs

**Goal:** Establish a local-first, enterprise-ready API documentation pipeline that can scan code, draft configs, use local AI agents for review and refinement, and export template-aligned Excel design books.

**Target features:**
- One-click API discovery and selection from a backend package or feature directory
- Script-first draft generation for API config and Excel output
- Ollama-compatible local AI review and repair loop for template alignment

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

- ✓ Generate API Excel workbooks from config JSON with reference-style request/response sheets — pre-milestone baseline
- ✓ Translate MyBatis SQL into Japanese-oriented processing detail blocks with concrete DB table visibility — pre-milestone baseline
- ✓ Name output workbooks from the progress workbook mapping when a matching feature is found — pre-milestone baseline

### Active

<!-- Current scope. Building toward these. -->

- [ ] Provide a CLI entrypoint that lets a user scan a backend directory, list APIs, choose one, and generate API documentation without manual JSON authoring
- [ ] Standardize intermediate artifacts so scan, draft, review, repair, and export stages can run independently and be audited
- [ ] Add local-model-compatible agent orchestration so review and rewrite can run through Ollama or other on-prem inference backends

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- Full UI for orchestration and document review — CLI-first is enough for this milestone and keeps the architecture focused
- Cloud-only LLM dependency — rejected because the project needs a secure local-first path
- Automatic zero-touch perfection for all legacy APIs — quality will improve iteratively through review and repair loops

## Context

The repository already contains working scripts for backend code analysis, API inventory extraction, and Excel workbook generation under `web-ui-spec-unpacked-20260327/scripts/`. Recent work improved request/response layout cloning from reference books, MyBatis SQL translation, progress-workbook-based naming, and API sequence DB table extraction. The next step is to formalize this into an enterprise pipeline where deterministic extraction stays in scripts and semantic review/refinement is delegated to local AI agents.

## Constraints

- **Security**: Local-first model execution is preferred — source code and generated documentation should not require cloud upload by default
- **Template fidelity**: Output must stay close to internal SociaX reference Excel documents — users compare generated workbooks directly against those references
- **Auditability**: Intermediate artifacts must be retained as JSON or markdown — document changes need to be explainable and reproducible
- **Brownfield compatibility**: The pipeline must work against existing Socia2026 backend package structures and MyBatis XML patterns — no greenfield assumptions
- **Operational simplicity**: CLI usage must remain practical for engineers — manual preparation should be minimal

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Keep scan and base draft deterministic | Endpoint discovery, parameter extraction, and mapper tracing are more reliable in scripts than in LLM inference | ✓ Good |
| Use AI for review and repair instead of raw extraction | Template alignment, prose quality, and iterative correction are the highest-value AI tasks | ✓ Good |
| Prioritize Ollama-compatible provider abstraction | Local inference is necessary for security-sensitive source code handling | — Pending |
| Use JSON artifacts between pipeline stages | This supports auditing, retries, and modular agent orchestration | ✓ Good |

---
*Last updated: 2026-04-07 after milestone v0.1 initialization*
