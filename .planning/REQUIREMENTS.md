# Requirements: web-ui-spec-upgrade

**Defined:** 2026-04-08
**Core Value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## v1 Requirements

### Distribution

- [x] **DIST-01**: User can install the CLI on a different machine with one documented command and no manual repo clone.
- [x] **DIST-02**: Installed CLI exposes a runnable `docapi` command on PATH and returns version/help successfully on first run.
- [x] **DIST-03**: Installed CLI package includes the templates, config defaults, and runtime assets required for generation/export workflows.

### Hot Update

- [x] **UPD-01**: Installed CLI can report its current version and detect whether a newer published version exists.
- [x] **UPD-02**: User can update an installed CLI with one command instead of reinstalling from source manually.
- [x] **UPD-03**: Hot update preserves user-local config and does not overwrite generated artifacts by default.

### Release & Deployment

- [x] **REL-01**: Maintainer can run one command to build release artifacts for the CLI.
- [x] **REL-02**: Maintainer can publish version metadata/artifacts that the install and update flow can consume.

### Bootstrap & UX

- [x] **BOOT-01**: User can run a first-use bootstrap or health command on a clean machine to verify the installed CLI is usable.
- [x] **BOOT-02**: The install/update path is documented in a copy-pasteable form for users who do not have the source repo.

## v2 Requirements

### Scale & Operations

- **TEAM-01**: User can process multiple APIs in a queued or parallel batch workflow with stage-by-stage status tracking.
- **TEAM-02**: User can assign scan, draft, review, and repair stages to different agent workers with shared artifact storage.

### Quality Expansion

- **QUAL-01**: User can run workbook snapshot comparison and structural validation against multiple reference patterns.
- **QUAL-02**: User can automatically infer richer business glossary mappings from code, docs, and prior workbooks.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Background auto-update service | Explicit user-triggered updates are safer for enterprise/local CLI deployments |
| Browser-based installer or management UI | CLI-first packaging is the shortest path to cross-machine adoption |
| Cloud-only distribution dependency | The project still needs a local-first and enterprise-friendly install path |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| DIST-01 | Phase 5 | Complete |
| DIST-02 | Phase 5 | Complete |
| DIST-03 | Phase 5 | Complete |
| UPD-01 | Phase 6 | Complete |
| UPD-02 | Phase 6 | Complete |
| UPD-03 | Phase 6 | Complete |
| REL-01 | Phase 7 | Complete |
| REL-02 | Phase 7 | Complete |
| BOOT-01 | Phase 8 | Complete |
| BOOT-02 | Phase 8 | Complete |

**Coverage:**
- v1 requirements: 10 total
- Mapped to phases: 10
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-08*
*Last updated: 2026-04-08 after starting milestone v0.2*
