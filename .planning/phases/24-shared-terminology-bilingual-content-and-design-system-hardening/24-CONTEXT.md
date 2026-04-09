# Phase 24: Shared terminology, bilingual content, and design-system hardening - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Normalize the language and visual patterns shared by the homepage and operator workspace so both routes read as one product system with consistent English/Japanese terminology and reusable UI contracts.

</domain>

<decisions>
## Implementation Decisions

### Bilingual model
- Use English as the primary product-language frame and Japanese as the paired operator/workbook domain layer.
- Keep the same product concepts across both routes instead of translating terms into different models.
- Prefer visible paired terminology over hidden or inconsistent translation behavior.

### Design-system scope
- Harden the existing static surface with shared token usage, repeated component patterns, and explicit documentation of those patterns.
- Record terminology and component contracts under `docs/` so later work can reuse them intentionally.

### Claude's Discretion
- Exact paired term list
- Exact component patterns to document
- Whether bilingual content is shown as dual labels, subtitles, or inline support text

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `product-surface/index.html` and `product-surface/app/index.html` now share one stylesheet and script.
- `product-surface/styles.css` already defines the initial token layer used by both routes.
- `docs/product-surface-ia.md` defines the shared content model the terminology must respect.

### Established Patterns
- The product surface is framework-free and intentionally lightweight.
- The editorial visual language should stay intact while becoming more systematic.

### Integration Points
- Phase 25 will use the shared language and token system for final polish, docs alignment, and rollout guidance.

</code_context>

<specifics>
## Specific Ideas

- Introduce paired labels such as `Workflow / ワークフロー` and `Review / 確認`.
- Document the token palette, component patterns, and copy rules.
- Keep raw JSON artifact names secondary to user-facing labels.

</specifics>

<deferred>
## Deferred Ideas

- Full runtime localization system
- Live backend data binding
- Broader multi-language expansion beyond the product's current English/Japanese pairing

</deferred>
