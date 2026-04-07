# Roadmap: v0.1 Local Agentic API Docs

**Created:** 2026-04-07
**Milestone Goal:** Establish a local-first, enterprise-ready API documentation pipeline that can scan code, draft configs, use local AI agents for review and refinement, and export template-aligned Excel design books.

## Summary

- Phases: 4
- Requirements mapped: 14 / 14
- Starting phase number: 1
- Research: Skipped for this milestone by default to prioritize pipeline implementation

## Plan Progress

| Phase | Plans Complete | Status | Last Updated |
|---|---|---|---|
| 1 | 3 / 3 | Complete | 2026-04-07 |

## Phases

| # | Phase | Goal | Requirements | Success Criteria |
|---|-------|------|--------------|------------------|
| 1 | API Scan Entry | Turn backend package selection into deterministic API discovery and base analysis artifacts | PIPE-01, PIPE-02, PIPE-03 | 4 |
| 2 | Local Draft Pipeline | Add one-click CLI flow and local-model provider abstraction without breaking deterministic export | PIPE-04, LLM-01, LLM-02, LLM-03 | 4 |
| 3 | Review and Repair Loop | Add structured AI review and controlled config repair loop | REVIEW-01, REVIEW-02, REVIEW-03 | 3 |
| 4 | Template Quality Hardening | Raise template fidelity and naming consistency using validation and reference rules | TPL-01, TPL-02, TPL-03, TPL-04 | 4 |

## Phase Details

### Phase 1: API Scan Entry

**Goal:** Let a user point at a backend package and deterministically obtain selectable APIs plus baseline analysis and config artifacts.

**Requirements:** PIPE-01, PIPE-02, PIPE-03

**Plan progress:** `01-01`, `01-02`, and `01-03` completed on 2026-04-07. Phase 1 is complete and ready to hand off into Phase 2.

**Success criteria:**
1. User can run a single CLI command against a backend package path and receive a numbered API list with method, path, and description.
2. User can select one API from the discovered list and produce `analysis.json` with resolved controller, service, mapper, and XML context.
3. User can generate a baseline `api_config.json` from analysis without calling any AI provider.
4. Intermediate artifacts are written to predictable output locations for later review and reruns.

### Phase 2: Local Draft Pipeline

**Goal:** Add a usable one-click documentation pipeline and pluggable local model support while keeping a deterministic fallback mode.

**Requirements:** PIPE-04, LLM-01, LLM-02, LLM-03

**Success criteria:**
1. User can run one CLI command to go from selected API to generated Excel workbook.
2. User can configure an Ollama-backed local provider through config instead of hardcoding provider logic.
3. User can disable all model usage and still run scan, base draft, and export successfully.
4. Prompt inputs, model outputs, and stage decisions are stored locally in auditable files.

### Phase 3: Review and Repair Loop

**Goal:** Introduce AI-assisted quality improvement through structured review outputs and safe config-level repair.

**Requirements:** REVIEW-01, REVIEW-02, REVIEW-03

**Success criteria:**
1. Review stage outputs a machine-readable finding list tied to template fidelity and document completeness rules.
2. Repair stage updates `api_config.json` rather than editing workbook cells directly.
3. Regeneration after repair can produce a new workbook version with changed artifacts clearly traceable.

### Phase 4: Template Quality Hardening

**Goal:** Make generated workbooks consistently closer to internal reference documents through validation and template-aware rules.

**Requirements:** TPL-01, TPL-02, TPL-03, TPL-04

**Success criteria:**
1. Request and response parameter sheets are validated against reference layout expectations.
2. `APIシーケンス&DFD` uses concrete DB table reads and writes whenever SQL evidence exists.
3. `処理詳細` supports Japanese SQL/XML formatting patterns expected by the reference books.
4. Output naming resolves from the progress workbook when a matching feature/detail entry is available.

---
*Roadmap created: 2026-04-07 after milestone initialization*
