# Requirements: web-ui-spec-upgrade

**Defined:** 2026-04-07
**Core Value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## v1 Requirements

### Pipeline Foundation

- [ ] **PIPE-01**: User can scan a backend package or feature directory and receive a concrete API endpoint list with path, method, and description.
- [ ] **PIPE-02**: User can choose one discovered API and generate `analysis.json` without manually locating controller, service, mapper, or XML files.
- [ ] **PIPE-03**: User can convert `analysis.json` into a baseline `api_config.json` using deterministic rules before any AI enhancement.
- [ ] **PIPE-04**: User can generate an API Excel workbook from the baseline config through a single CLI workflow.

### Local Model Integration

- [ ] **LLM-01**: User can configure a local Ollama-backed provider for draft enhancement, review, and repair without changing the core pipeline code.
- [ ] **LLM-02**: User can run the pipeline in a no-model mode where scan, base draft, and export still work deterministically.
- [ ] **LLM-03**: User can store prompts, responses, and model decisions as local artifacts for auditing and later review.

### Review and Repair

- [ ] **REVIEW-01**: User can run an AI review step that compares generated API config or workbook content against reference template rules and outputs structured findings.
- [ ] **REVIEW-02**: User can run a repair step that updates `api_config.json` from review findings and regenerates the workbook.
- [ ] **REVIEW-03**: User can limit repair to safe config changes rather than direct uncontrolled workbook mutation.

### Template Fidelity

- [ ] **TPL-01**: Generated request and response parameter sheets preserve the internal reference workbook layout.
- [ ] **TPL-02**: Generated `APIシーケンス&DFD` shows concrete DB read/write tables rather than abstract placeholders whenever SQL evidence is available.
- [ ] **TPL-03**: Generated `処理詳細` can express MyBatis XML and SQL in Japanese formatted blocks aligned with internal document style.
- [ ] **TPL-04**: Output filenames can be resolved from the progress workbook so feature numbering and naming stay aligned with project tracking.

## v2 Requirements

### Team Operation

- **TEAM-01**: User can process multiple APIs in a queued or parallel batch workflow with stage-by-stage status tracking.
- **TEAM-02**: User can assign scan, draft, review, and repair stages to different agent workers with shared artifact storage.

### Quality Expansion

- **QUAL-01**: User can run workbook snapshot comparison and structural validation against multiple reference patterns.
- **QUAL-02**: User can automatically infer richer business glossary mappings from code, docs, and prior workbooks.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Full browser-based orchestration console | CLI-first execution is faster to deliver and enough to validate the workflow |
| Mandatory cloud-hosted model support | Security-sensitive environments need a local-first path first |
| Fully autonomous document authoring with no human review | The project still needs controlled iteration and reference-based checks |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| PIPE-01 | Phase 1 | Pending |
| PIPE-02 | Phase 1 | Pending |
| PIPE-03 | Phase 1 | Pending |
| PIPE-04 | Phase 2 | Pending |
| LLM-01 | Phase 2 | Pending |
| LLM-02 | Phase 2 | Pending |
| LLM-03 | Phase 2 | Pending |
| REVIEW-01 | Phase 3 | Pending |
| REVIEW-02 | Phase 3 | Pending |
| REVIEW-03 | Phase 3 | Pending |
| TPL-01 | Phase 4 | Pending |
| TPL-02 | Phase 4 | Pending |
| TPL-03 | Phase 4 | Pending |
| TPL-04 | Phase 4 | Pending |

**Coverage:**
- v1 requirements: 14 total
- Mapped to phases: 14
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-07*
*Last updated: 2026-04-07 after milestone v0.1 definition*
