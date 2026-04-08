# Roadmap: web-ui-spec-upgrade

## Milestones

- 🚧 **v0.2 CLI Distribution & Hot Update** — Phases 5-11 complete on disk, archive pending
- ✅ **v0.1 Local Agentic API Docs** — Phases 1-4 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.1-ROADMAP.md`

## Phases

## Current Milestone Summary

- Phases: 7
- Requirements mapped: 10 / 10
- Starting phase number: 5

## Milestone Checklist

- [x] **Phase 5: Packaging & Asset Bundling** completed 2026-04-08
- [x] **Phase 6: Self-Update Channel** completed 2026-04-08
- [x] **Phase 7: Release Command & Publish Flow** completed 2026-04-08
- [x] **Phase 8: Clean-Machine Install UX** completed 2026-04-08
- [x] **Phase 9: Wave batch executor and run-state persistence** completed 2026-04-08
- [x] **Phase 10: AI team workflow and role contracts** completed 2026-04-08
- [x] **Phase 11: Feedback learning loop for writer and gate hardening** completed 2026-04-08

## Plan Progress

| Phase | Plans Complete | Status | Last Updated |
|---|---|---|---|
| 5 | 1 / 1 | Complete | 2026-04-08 |
| 6 | 1 / 1 | Complete | 2026-04-08 |
| 7 | 1 / 1 | Complete | 2026-04-08 |
| 8 | 1 / 1 | Complete | 2026-04-08 |
| 9 | 1 / 1 | Complete | 2026-04-08 |
| 10 | 1 / 1 | Complete | 2026-04-08 |
| 11 | 1 / 1 | Complete | 2026-04-08 |

## Current Milestone Phases

| # | Phase | Goal | Requirements | Success Criteria |
|---|-------|------|--------------|------------------|
| 5 | Packaging & Asset Bundling | Turn the current repo-local CLI into an installable package with bundled runtime assets | DIST-01, DIST-02, DIST-03 | 3 |
| 6 | Self-Update Channel | Add version detection and one-command hot update for installed users | UPD-01, UPD-02, UPD-03 | 3 |
| 7 | Release Command & Publish Flow | Give maintainers a one-command path to build and publish versioned install/update artifacts | REL-01, REL-02 | 2 |
| 8 | Clean-Machine Install UX | Validate first-use bootstrap and document a copy-pasteable install/update flow for non-repo users | BOOT-01, BOOT-02 | 2 |
| 9 | Wave batch executor and run-state persistence | Add a deterministic executor that can consume a batch plan, execute docapi waves in order, and persist resumable batch state | TBD | 4 |
| 10 | AI team workflow and role contracts | Define the orchestrator, writer, gate, repair, feedback, and harness roles so future work follows a fixed AI team contract | TBD | 4 |
| 11 | Feedback learning loop for writer and gate hardening | Turn user workbook feedback into structured records that strengthen writer rules, gates, and regressions | TBD | 4 |

### Phase 5: Packaging & Asset Bundling

**Goal:** Turn the current repo-local CLI into an installable package with bundled runtime assets.

**Requirements:** DIST-01, DIST-02, DIST-03

**Plan progress:** `05-01` completed on 2026-04-08.

**Success criteria:**
1. Another machine can install the CLI from a packaged source without cloning the repo layout manually.
2. `docapi --version` and `docapi --help` work after install.
3. Templates/config/runtime assets required by the CLI resolve correctly from the installed package.

### Phase 6: Self-Update Channel

**Goal:** Add version detection and one-command hot update for installed users.

**Requirements:** UPD-01, UPD-02, UPD-03

**Plan progress:** `06-01` completed on 2026-04-08.

**Success criteria:**
1. Installed CLI can report current version and compare it to a published latest version.
2. User can run one command to update the installed CLI.
3. Update flow preserves user-local config and does not destroy generated outputs.

### Phase 7: Release Command & Publish Flow

**Goal:** Give maintainers a one-command path to build and publish versioned install/update artifacts.

**Requirements:** REL-01, REL-02

**Plan progress:** `07-01` completed on 2026-04-08.

**Success criteria:**
1. Maintainer can run one command to build release artifacts.
2. Release output includes version metadata/artifacts that install and update flows can consume.

### Phase 8: Clean-Machine Install UX

**Goal:** Validate first-use bootstrap and document a copy-pasteable install/update flow for non-repo users.

**Requirements:** BOOT-01, BOOT-02

**Plan progress:** `08-01` completed on 2026-04-08.

**Success criteria:**
1. A clean-machine bootstrap or health check confirms the CLI is usable after install.
2. Install/update docs are copy-pasteable for a user who only has the published distribution path.

<details>
<summary>✅ v0.1 Local Agentic API Docs (Phases 1-4) — SHIPPED 2026-04-08</summary>

- [x] **Phase 1: API Scan Entry** — 3/3 plans complete (2026-04-07)
- [x] **Phase 2: Local Draft Pipeline** — 4/4 plans complete (2026-04-08)
- [x] **Phase 3: Review and Repair Loop** — 2/2 plans complete (2026-04-08)
- [x] **Phase 4: Template Quality Hardening** — 2/2 plans complete (2026-04-08)

</details>

## Current Status

Milestone `v0.2 CLI Distribution & Hot Update` is complete on disk across distribution, orchestration, and feedback-hardening follow-up work.

Next action: review `.planning/v0.2-MILESTONE-AUDIT.md` and archive the milestone once the git worktree is safe for archival edits and tagging.

### Phase 9: Wave batch executor and run-state persistence

**Goal:** Add a deterministic executor that can consume a batch plan, execute docapi waves in order, and persist resumable batch state.
**Requirements**: TBD
**Depends on:** Phase 8
**Plans:** 1/1 plans complete

Plans:
- [x] TBD (run /gsd:plan-phase 9 to break down) (completed 2026-04-08)

**Success criteria:**
1. A batch executor can read the planner output JSON and run targets wave-by-wave without manual command rewriting.
2. Execution state is persisted to disk with per-wave and per-target statuses so interrupted runs can be inspected or resumed safely.
3. Batch summaries can consume the persisted execution state together with existing run artifacts.
4. The first implementation stays in the repo-local batch skill layer and does not destabilize the primary `docapi` CLI.

### Phase 10: AI team workflow and role contracts

**Goal:** Define the orchestrator, writer, gate, repair, feedback, and harness roles so future work follows a fixed AI team contract.
**Requirements**: TBD
**Depends on:** Phase 9
**Plans:** 1/1 plans complete

Plans:
- [x] TBD (run /gsd:plan-phase 10 to break down) (completed 2026-04-08)

**Success criteria:**
1. The project has one canonical AI team workflow document that explains how a batch moves from planning to generation, gates, repair, and learning.
2. Each role has explicit inputs, outputs, ownership boundaries, and handoff artifacts.
3. The batch skill references the role contract so later executor and feedback work use the same vocabulary.
4. The contracts reflect the actual repo-local batch tooling rather than generic multi-agent theory.

### Phase 11: Feedback learning loop for writer and gate hardening

**Goal:** Turn user workbook feedback into structured records that strengthen writer rules, gates, and regressions.
**Requirements**: TBD
**Depends on:** Phase 10
**Plans:** 1/1 plans complete

Plans:
- [x] TBD (run /gsd:plan-phase 11 to break down) (completed 2026-04-08)

**Success criteria:**
1. The repository has one canonical feedback-learning document that explains how workbook issues become structured records and follow-up actions.
2. Feedback ingestion preserves run context, workbook location, issue type, severity, scope, and evidence in a durable JSON record.
3. Feedback classification can recommend writer hardening, gate hardening, regression coverage, or point-fix-only handling.
4. A real run-backed example proves the feedback ingest and classify scripts work against current repo artifacts.

---
*Roadmap updated on 2026-04-08 for milestone v0.2*
