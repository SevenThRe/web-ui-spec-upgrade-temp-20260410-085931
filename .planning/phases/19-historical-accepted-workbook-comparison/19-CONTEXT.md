# Phase 19: Historical accepted-workbook comparison - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Add accepted-baseline workbook comparison as additional gate evidence so generated workbooks can be evaluated against historically accepted outputs without replacing deterministic validation or current gate artifacts.

</domain>

<decisions>
## Implementation Decisions

### Comparison strategy
- Compare the generated workbook against one or more explicitly supplied accepted baselines.
- Emit machine-readable drift evidence and select the best matching baseline when several are provided.
- Treat accepted comparison as additive gate evidence, not a replacement for workbook validation or trust/quality gates.

### Surface strategy
- Add a standalone accepted-comparison command.
- Allow `docapi gate` to run accepted comparison in the same operator flow.

### Claude's Discretion
- Exact drift severity rules
- How many findings to retain by default

</decisions>

<specifics>
## Specific Ideas

- `docapi accepted-compare`
- `docapi gate --accepted-baseline ...`
- `accepted_comparison.json`

</specifics>

<deferred>
## Deferred Ideas

- Curated accepted-baseline registry
- Family auto-discovery without explicit baseline input

</deferred>
