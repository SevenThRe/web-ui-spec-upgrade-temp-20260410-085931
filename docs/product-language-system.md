# Product Language and Design System

This document defines the shared terminology and reusable UI patterns for the DocAPI product surface prototype introduced in Phases 21-25.

For this product thread, bilingual means:

- English for the primary product frame
- Japanese for the paired operator/workbook domain language

That pairing is deliberate. The product is positioned in English-like product language while the underlying workbook and enterprise-document workflow remain strongly Japanese in practice.

## Terminology Map

| Product concept | Primary label | Paired label | Usage rule |
|---|---|---|---|
| Workflow | Workflow | ワークフロー | Use on both `/` and `/app` for stage progression |
| Scope | Scope | 対象範囲 | Use when choosing or describing the current target family |
| Queue | Queue | 対応待ち | Use for active work needing operator attention |
| Review | Review | 確認 | Use for human-visible inspection and findings handling |
| Validate | Validate | 検証 | Use for gate or evidence-confirmation steps |
| Deliver | Deliver | 出力共有 | Use when the workbook is ready for handoff |
| Evidence | Evidence | 根拠 | Use for artifacts, findings, validation, and gate support |
| Routing | Next action | 次対応 | Use when the operator decides repair, hardening, or hold |
| Workspace | Workspace | ワークスペース | Use for `/app` as the operator surface |

## Copy Rules

- Lead with the English product term, then pair it with the Japanese term in support UI.
- Do not translate one concept into multiple competing labels across routes.
- Keep artifact filenames secondary to product-facing labels.
- Use Japanese where the domain demands specificity, especially around workbook review and operator follow-up.
- Avoid chat-assistant framing, AI hype wording, and backend-package nouns in primary copy.

## Token System

The current static surface uses a small token layer in `product-surface/styles.css`.

| Token | Role |
|---|---|
| `--paper` / `--paper-deep` | Base canvas and soft card grounds |
| `--ink` / `--ink-soft` | Primary and secondary text |
| `--signal` / `--signal-soft` | Highlighted actions and review emphasis |
| `--leaf` | Passed or stable states |
| `--panel` / `--panel-strong` | Layered content surfaces |
| `--radius-xl` / `--radius-lg` / `--radius-md` | Shared corner system |

Token rules:

- Keep the warm editorial surface and navy/orange contrast intact.
- Use `--signal` for attention or review, not for every accent.
- Keep diagnostic surfaces visually quieter than decision surfaces.

## Shared Components

| Component | Purpose | Reuse rule |
|---|---|---|
| `brand-mark` | Product identity block | Same structure on homepage and workspace |
| `term-pair` | English/Japanese paired language | Use for nav, labels, route names, and stage names |
| `button` with `button__meta` | Primary and secondary action | Use stacked English/Japanese copy where useful |
| `section-label` | Section framing | Keep uppercase signal styling with paired language support |
| `state-pill` | Workflow state visibility | Keep state semantics consistent across routes |
| `queue-card` / `evidence-card` / `route-action` | Operational content modules | Reuse for work items, evidence, and routing choices |

## Interaction Contract

- Homepage motion should emphasize reveal and flow progression.
- Workspace motion should emphasize focus changes and stage switching.
- Interactions must remain lightweight and deterministic.
- Motion should support hierarchy, not distract from critical operator information.
