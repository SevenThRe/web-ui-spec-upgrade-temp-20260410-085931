# Phase 15: Glossary intelligence expansion - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Add a repo-local glossary enrichment layer that merges the existing project glossary with additional evidence from docs and prior workbook outputs, while preserving a single normalized lookup contract that both Writer and Gate flows can consume.

</domain>

<decisions>
## Implementation Decisions

### Enrichment scope
- Keep the existing `project_glossary.json` structure as the compatibility baseline.
- Add a repo-local enrichment script under `skills/docapi-batch-runner/` instead of rewriting the packaged extractor in this milestone.
- Support at least three evidence families: base glossary JSON, structured docs, and generated workbook outputs.

### Merge model
- Preserve one canonical merged `lookup` section so Writer and Gate logic do not need separate mapping rules.
- Keep source lineage and confidence on each merged entry so enriched labels remain auditable.
- Prefer additive enrichment and alias capture over destructive replacement of the base glossary.

### Claude's Discretion
- Exact doc-term parsing heuristics
- Which workbook sheets and columns count as glossary-bearing evidence
- Confidence ordering between source families when labels disagree

</decisions>

<specifics>
## Specific Ideas

- Reuse a run-local `project_glossary.json` from the Phase 9 batch as the base glossary input.
- Extract field labels from generated request/response workbook sheets so accepted output terminology can reinforce future writer and gate behavior.
- Accept a lightweight markdown source for curated terms when operators want to pin terminology explicitly.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing glossary path
- `web-ui-spec-unpacked-20260327/scripts/extract_project_glossary.py`
- `web-ui-spec-unpacked-20260327/scripts/project_glossary.py`
- `web-ui-spec-unpacked-20260327/tests/test_extract_project_glossary.py`
- `tmp_cli_runs/phase9/20260408-072855_post_api_aplaprlist_show/project_glossary.json`

### Feedback and workflow alignment
- `docs/feedback-learning-loop.md`
- `skills/docapi-batch-runner/references/feedback-loop.md`
- `docs/ai-team-workflow.md`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `extract_project_glossary.py` already merges DDL, Java comments, and frontend comments into a normalized glossary shape.
- run-local workbooks and manifests now exist for generated API specs, so prior output terminology can be mined without opening Excel manually.
- feedback and gate flows already depend on normalized terminology decisions, but they currently do not share one enriched glossary artifact.

### Established Patterns
- Glossary outputs should remain deterministic JSON.
- Repo-local orchestration/enrichment belongs in `skills/docapi-batch-runner/`.
- The merged artifact should preserve lookup compatibility for downstream consumers.

### Integration Points
- Add a repo-local glossary enrichment script under `skills/docapi-batch-runner/scripts/`
- Add a compact reference under `skills/docapi-batch-runner/references/`
- Update `skills/docapi-batch-runner/SKILL.md` to point operators at the enrichment flow

</code_context>

<deferred>
## Deferred Ideas

- Auto-promoting enriched glossary output into default `docapi` run settings
- Learning terminology directly from classified user feedback
- Adding a persistent glossary review/approval queue

</deferred>

---

*Phase: 15-glossary-intelligence-expansion*
*Context gathered: 2026-04-08*
