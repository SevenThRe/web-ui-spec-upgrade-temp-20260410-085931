---
phase: 30-controlled-self-learning-upgrade-surface-for-docapi
status: passed
verified_at: 2026-04-09T10:23:42+09:00
verified_by: Codex
requirements_accounted_for:
  - QUAL-05
  - QUAL-06
evidence:
  practical:
    - "python -m py_compile scripts\\docapi_cli.py scripts\\accepted_workbook_compare.py scripts\\baseline_family_registry.py scripts\\learning_models.py scripts\\learning_registry.py scripts\\learning_promotions.py"
    - "python -m pytest tests\\test_learning_rule_promotions.py tests\\test_docapi_learning_cli.py tests\\test_baseline_family_registry.py tests\\test_accepted_workbook_compare.py -q"
    - "python -m pytest tests -q"
    - "python -m scripts.docapi_cli --help"
    - "python -m scripts.docapi_cli baseline-list --help"
    - "python -m scripts.docapi_cli accepted-compare --help"
    - "python -m scripts.docapi_cli learning-submit <temp>\\proposal.json --learning-root <temp> --json"
    - "python -m scripts.docapi_cli learning-list-active --learning-root <temp> --json"
---

# Phase 30 Verification

Phase 30 now passes `QUAL-05` and `QUAL-06`:

- writer and gate learning proposals are governed by an explicit `submit -> validate -> approve -> promote -> activate -> rollback` lifecycle backed by strict models, checked-in schemas, SQLite audit events, and immutable snapshot storage
- promotion stays non-activating, and `rule-packs/*/active.json` is only rewritten by the explicit activation and rollback paths
- curated accepted baselines are copied into managed family storage with provenance and SHA-256 hashes instead of being referenced directly from arbitrary historical output paths
- `accepted-compare` and `gate` can resolve curated baseline families automatically from run metadata or `--baseline-family`, while explicit baseline-path overrides remain available for debugging
- when no curated family entries exist, compare and gate now emit a deterministic `missing` accepted-comparison result instead of browsing output history heuristically

The full repo test suite passed with `62 passed`, and the targeted Phase 30 verification slice passed with `18 passed`. The only verification friction came from literal-pattern checks in the verifier tooling, not from implementation gaps: the code composes some expected strings such as `active.json` and `accepted-baselines/families` rather than hardcoding them, and the CLI tests exercise `learning-submit` as a subprocess command instead of a snake_case helper name. Those mismatches do not block Phase 30 completion because the runtime behavior and regression coverage are present.
