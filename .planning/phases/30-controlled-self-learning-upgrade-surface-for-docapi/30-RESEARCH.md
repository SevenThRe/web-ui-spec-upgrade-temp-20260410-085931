# Phase 30: Controlled self-learning upgrade surface for docapi - Research

**Researched:** 2026-04-09 [VERIFIED: local date]
**Domain:** Controlled feedback-to-promotion governance for DocAPI writer rules, gate rules, and accepted baselines. [VERIFIED: requirements and phase prompt]
**Confidence:** MEDIUM [ASSUMED]

<user_constraints>
## User Constraints

- No phase-specific `30-CONTEXT.md` exists yet. [VERIFIED: `gsd-tools.cjs init phase-op 30`]
- Runtime must remain local-first and enterprise-oriented. [VERIFIED: `docs/ai-team-product-spec.md`; `docs/feedback-learning-loop.md`]
- Portal-native feedback intake does not exist yet, and this phase must not assume it exists. [VERIFIED: `docs/ai-team-product-spec.md`]
- Work-item tracking is currently CLI/file-based. [VERIFIED: `docs/ai-team-product-spec.md`; `scripts/feedback_work_items.py`]
- Accepted-baseline comparison currently depends on explicit baseline workbook selection. [VERIFIED: `docs/ai-team-product-spec.md`; `scripts/accepted_workbook_compare.py`; `scripts/docapi_cli.py`]
- Prior phases already shipped deterministic feedback classification, work-item creation, and accepted-baseline comparison evidence. [VERIFIED: `.planning/STATE.md`; `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`; `scripts/feedback_work_items.py`; `scripts/accepted_workbook_compare.py`]

### Out of Scope For This Phase

- Portal-native feedback intake UI. [VERIFIED: `docs/ai-team-product-spec.md`]
- Browser-first orchestration console. [VERIFIED: `.planning/REQUIREMENTS.md`; `docs/ai-team-product-spec.md`]
- Silent or direct self-modification of active runtime rule packs. [VERIFIED: `docs/ai-team-product-spec.md`; `docs/feedback-learning-loop.md`]
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| QUAL-05 | Feedback-driven hardening can automatically update allowlisted writer or gate rule packs after approval. [VERIFIED: `.planning/REQUIREMENTS.md`] | `## Standard Stack`, `### Pattern 1`, `### Pattern 2`, `## Don't Hand-Roll`, `## Common Pitfalls`, `## Validation Architecture` |
| QUAL-06 | Historical workbook comparison can learn family baselines from more than one accepted output generation. [VERIFIED: `.planning/REQUIREMENTS.md`] | `## Standard Stack`, `### Pattern 3`, `### Pattern 4`, `## Common Pitfalls`, `## Validation Architecture` |
</phase_requirements>

## Summary

DocAPI already has the right deterministic primitives for a safe learning loop: structured feedback ingestion, deterministic classification, durable work-item creation, and accepted-baseline comparison against one or more explicitly supplied workbooks. [VERIFIED: `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py`; `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`; `scripts/feedback_work_items.py`; `scripts/accepted_workbook_compare.py`] What it does not have is a governed upgrade surface: there is no curated registry of accepted baselines, no proposal object that separates “candidate learning” from “active runtime behavior,” and no approval/promotion/activation state machine for writer or gate rule packs. [VERIFIED: repo code search; `docs/ai-team-product-spec.md`]

The correct architecture for Phase 30 is not “make DocAPI self-editing.” It is “make DocAPI propose upgrades into a deterministic control plane.” [ASSUMED] Feedback classification and baseline comparison should stay deterministic and continue to emit evidence. [VERIFIED: `docs/feedback-learning-loop.md`; `scripts/accepted_workbook_compare.py`] Learning should happen only by producing schema-validated proposal manifests, storing them in a local registry, and promoting immutable rule-pack or baseline-registry snapshots after explicit human approval. [CITED: https://docs.langchain.com/oss/python/langgraph/durable-execution] [CITED: https://docs.langchain.com/oss/python/langgraph/human-in-the-loop] [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/]

For this repo, the smallest buildable Phase 30 scope is: add a local learning registry, add proposal/approval/promotion/activation commands, add immutable writer/gate rule-pack version directories, and add a curated accepted-baseline family registry that copies approved workbooks into managed storage before they can influence future gate runs. [ASSUMED]

**Primary recommendation:** Keep runtime generation and gating deterministic; make only rule-pack contents and accepted-baseline family membership learnable, and only through a proposal -> validate -> approve -> promote -> activate workflow. [ASSUMED]

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `sqlite3` | `3.50.4` installed in this environment. [VERIFIED: local environment] | Local learning registry for proposals, approvals, activations, baseline family membership, and audit events. [ASSUMED] | Python’s `sqlite3` docs recommend explicit `autocommit` control for transaction behavior, and SQLite WAL improves same-host concurrency while remaining single-host only, which matches the project’s local-first constraint. [CITED: https://docs.python.org/3/library/sqlite3.html] [CITED: https://www.sqlite.org/wal.html] |
| `pydantic` | `2.11.7` installed locally; `2.12.5` is current on PyPI and was released on 2025-11-26. [VERIFIED: local environment] [VERIFIED: https://pypi.org/project/pydantic/] | Strict proposal models, immutable approval payloads, and discriminated unions for writer/gate/baseline proposal types. [ASSUMED] | Pydantic supports strict mode, frozen models, discriminated unions, and JSON Schema generation, which fits a proposal-control-plane design. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://docs.pydantic.dev/latest/concepts/config/] [CITED: https://docs.pydantic.dev/latest/concepts/unions/] [CITED: https://docs.pydantic.dev/latest/concepts/json_schema/] |
| `jsonschema` | `4.26.0` installed locally and current on PyPI; released on 2026-01-07. [VERIFIED: local environment] [VERIFIED: https://pypi.org/project/jsonschema/] | Stable external schema contract for proposals and baseline registry entries, validated in CLI and CI. [ASSUMED] | `jsonschema.validate()` verifies the schema itself, `Draft202012Validator` supports Draft 2020-12, and `iter_errors()` can yield the full error set instead of failing one field at a time. [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `git` | `2.45.1.windows.1` installed. [VERIFIED: local environment] | Human-reviewable diffs and immutable snapshot history for promoted rule packs and curated baseline manifests. [ASSUMED] | Use for promoted artifacts and rollback visibility; do not rely on ad hoc text replacement of active rule files. [ASSUMED] |
| `pytest` | `9.0.2` available via `python -m pytest`; the bare `pytest` executable is not on `PATH`. [VERIFIED: local environment] | Phase 30 regression coverage. [ASSUMED] | Use for promotion-state, baseline-registry, and CLI workflow tests; invoke via `python -m pytest`. [VERIFIED: local environment] |
| `semver` | `3.0.4` is current on PyPI and was released on 2025-01-24; it is not currently installed here. [VERIFIED: https://pypi.org/project/semver/] [VERIFIED: local environment] | Optional semantic version comparison if rule-pack versions need `MAJOR.MINOR.PATCH` semantics instead of integer revisions. [ASSUMED] | Use only if the planner wants compatibility-aware dotted versions; otherwise prefer monotonic integer `revision` fields in SQLite plus content hashes. [ASSUMED] [CITED: https://semver.org/] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| stdlib `sqlite3` local registry [ASSUMED] | `SQLAlchemy` `2.0.45`, which is installed locally. [VERIFIED: local environment] | SQLAlchemy adds ORM and migration overhead that is not justified for a single-repo, single-file learning registry unless Phase 30 also introduces more complex query models or multiple storage backends. [ASSUMED] |
| monotonic integer `revision` fields [ASSUMED] | `semver` `3.0.4` + SemVer `MAJOR.MINOR.PATCH`. [VERIFIED: https://pypi.org/project/semver/] [CITED: https://semver.org/] | `semver` is clearer for compatibility-aware release policy; integer revisions are simpler if DocAPI only needs ordered promotion and rollback. [ASSUMED] |
| immutable full-snapshot promotion artifacts [ASSUMED] | RFC 6902 JSON Patch documents for review diffs. [CITED: https://www.rfc-editor.org/rfc/rfc6902.html] | Full snapshots are operationally simpler and safer for activation; JSON Patch is useful only if reviewers need machine-readable fine-grained diff ops. [ASSUMED] |

**Installation:**
```bash
python -m pip install semver
```

**Version verification:**

- `pydantic` current PyPI version: `2.12.5`, released `2025-11-26`. [VERIFIED: https://pypi.org/project/pydantic/]
- `jsonschema` current PyPI version: `4.26.0`, released `2026-01-07`. [VERIFIED: https://pypi.org/project/jsonschema/]
- `semver` current PyPI version: `3.0.4`, released `2025-01-24`. [VERIFIED: https://pypi.org/project/semver/]

## Architecture Patterns

### Recommended Project Structure

```text
schemas/
  learning/
    proposal.schema.json          # external contract for all learning proposals
    baseline-entry.schema.json    # accepted-baseline registry entry contract
scripts/
  learning_models.py              # Pydantic models and schema helpers
  learning_registry.py            # sqlite access + event logging
  learning_promotions.py          # approve/promote/activate/rollback operations
feedback/
  proposals/                      # submitted learning proposals before promotion
rule-packs/
  writer/
    versions/
    active.json
  gate/
    versions/
    active.json
accepted-baselines/
  families/
    <family-id>/
      registry.json
      accepted/
```

This structure keeps learnable content in versioned artifacts and keeps control-plane state in SQLite instead of scattering approval state across mutable JSON files. [ASSUMED]

### Pattern 1: Immutable Runtime, Learnable Proposal Overlay

**What:** Treat active writer rules, active gate rules, and accepted baseline families as immutable runtime inputs. Learning never edits those files in place; it emits a proposal object that references evidence, target scope, intended change set, and the current active version. [ASSUMED]

**When to use:** Always. This is the core safety boundary for QUAL-05 and QUAL-06. [ASSUMED]

**Why:** LangGraph’s durable-execution guidance is explicit that human-in-the-loop workflows should checkpoint state and isolate side effects behind resumable tasks; the same design principle applies here even though DocAPI should stay script-driven rather than becoming a LangGraph app. [CITED: https://docs.langchain.com/oss/python/langgraph/durable-execution] [CITED: https://docs.langchain.com/oss/python/langgraph/human-in-the-loop]

**Example:**
```python
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field


class ProposalBase(BaseModel, frozen=True):
    model_config = ConfigDict(strict=True, extra="forbid")

    proposal_id: str
    family_id: str
    source_feedback_ids: list[str]
    source_run_dirs: list[str]
    current_active_version: str


class WriterRulePackProposal(ProposalBase):
    target_kind: Literal["writer_rule_pack"]
    target_scope: Literal["family", "global"]
    proposed_rule_pack_path: str


class GateRulePackProposal(ProposalBase):
    target_kind: Literal["gate_rule_pack"]
    target_scope: Literal["family", "global"]
    proposed_rule_pack_path: str


class BaselineFamilyProposal(ProposalBase):
    target_kind: Literal["baseline_family"]
    candidate_workbooks: list[str]


LearningProposal = Annotated[
    WriterRulePackProposal | GateRulePackProposal | BaselineFamilyProposal,
    Field(discriminator="target_kind"),
]
```

**Source:** Pydantic strict mode, frozen models, discriminated unions, and JSON Schema generation. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://docs.pydantic.dev/latest/concepts/config/] [CITED: https://docs.pydantic.dev/latest/concepts/unions/] [CITED: https://docs.pydantic.dev/latest/concepts/json_schema/]

### Pattern 2: Proposal -> Validate -> Approve -> Promote -> Activate

**What:** Separate proposal approval from runtime activation. `approve` means the proposal is legitimate. `promote` means a new immutable rule-pack or baseline-registry snapshot is written. `activate` means that snapshot becomes the active runtime alias. [ASSUMED]

**When to use:** Writer-rule updates, gate-rule updates, and accepted-baseline family updates. [ASSUMED]

**Why:** Human-in-the-loop docs show `approve`, `edit`, and `reject` as explicit decision types, and interrupts exist precisely to stop execution before risky side effects. [CITED: https://docs.langchain.com/oss/python/langchain/human-in-the-loop] [CITED: https://docs.langchain.com/oss/python/langgraph/human-in-the-loop]

**Recommended states:**

| State | Meaning |
|-------|---------|
| `drafted` | Proposal exists but has not been schema-validated. [ASSUMED] |
| `validated` | Proposal passed Pydantic and JSON Schema validation. [ASSUMED] |
| `approved` | Human accepted the proposal content and scope. [ASSUMED] |
| `promoted` | Immutable snapshot was written and recorded. [ASSUMED] |
| `active` | Snapshot is the runtime-selected alias. [ASSUMED] |
| `superseded` | A newer snapshot replaced it. [ASSUMED] |
| `rejected` | Proposal was intentionally denied. [ASSUMED] |

**Example:**
```python
import sqlite3


def approve_and_promote(db_path: str, proposal_id: str, version_id: str) -> None:
    with sqlite3.connect(db_path, autocommit=False) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "update proposals set state = 'approved' where proposal_id = ? and state = 'validated'",
            (proposal_id,),
        )
        conn.execute(
            "insert into promoted_versions(version_id, proposal_id, state) values (?, ?, 'promoted')",
            (version_id, proposal_id),
        )
        conn.commit()
```

**Source:** Python `sqlite3` transaction control and SQLite WAL guidance. [CITED: https://docs.python.org/3/library/sqlite3.html] [CITED: https://www.sqlite.org/wal.html]

### Pattern 3: Accepted-Baseline Family Registry, Not Ad Hoc File Lists

**What:** Replace “operator passes a list of baseline paths for this run” with “operator curates a family registry of accepted exemplars.” Each entry should record `family_id`, `baseline_id`, source run dir, copied workbook path, workbook hash, accepted timestamp, accepted-by, acceptance rationale, and whether the workbook came from raw generation or post-repair. [ASSUMED]

**When to use:** QUAL-06. [VERIFIED: `.planning/REQUIREMENTS.md`]

**Why:** The current code already compares a candidate workbook against multiple baselines and picks the best explicit baseline, but it has no curated family registry and therefore no durable memory of what the accepted family should be. [VERIFIED: `scripts/accepted_workbook_compare.py`; `docs/ai-team-product-spec.md`]

**Required curation rules:**

- Only `accepted` workbooks may enter the family registry. [ASSUMED]
- Registry membership must copy the workbook into managed storage; do not trust mutable paths in `output/` as the long-term source of truth. [ASSUMED]
- Repaired workbooks must carry provenance and should be excluded by default unless a human deliberately accepts them as the new exemplar. [ASSUMED]
- Family resolution must be deterministic: same `family_id` + same active rule-pack version + same registry state must yield the same baseline candidate set. [ASSUMED]

### Pattern 4: Deterministic Control Plane, Learnable Content Only

**What stays deterministic:**

| Surface | Rule |
|---------|------|
| Feedback ingest/classify | Keep current deterministic scripts as evidence producers. [VERIFIED: `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py`; `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`] |
| Proposal schema validation | Must fail closed with Pydantic strict validation and Draft 2020-12 JSON Schema checks. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/] |
| Approval state transitions | Must be explicit, auditable, and resumable. [ASSUMED] |
| Activation and rollback | Must be operator-triggered and alias-based, not implicit. [ASSUMED] |
| Gate execution and workbook generation | Must continue reading the currently active pack only. [ASSUMED] |

**What may be learnable:**

| Surface | Rule |
|---------|------|
| Writer rule-pack contents | Learnable after proposal approval. [ASSUMED] |
| Gate allowlists / detection rules | Learnable after proposal approval. [ASSUMED] |
| Accepted-baseline family membership | Learnable after acceptance curation. [ASSUMED] |
| Proposal ranking or recommendation score | Learnable if it does not bypass approval. [ASSUMED] |

### Anti-Patterns to Avoid

- **Direct active-pack mutation:** Do not let `classify_docapi_feedback.py` or `feedback-work` write runtime rules directly. The current product contract explicitly forbids silent rule changes. [VERIFIED: `docs/ai-team-product-spec.md`; `docs/feedback-learning-loop.md`]
- **Automatic baseline intake from every pass:** A generated workbook passing current gates is not the same thing as being a curated family exemplar. [ASSUMED]
- **Using raw `output/` files as long-term baselines:** those files are operational artifacts, not governance-controlled registry entries. [ASSUMED]
- **One-step approve-and-activate:** this removes the operator’s rollback and inspection boundary. [ASSUMED]
- **String comparison for versions:** lexical comparison of dotted version strings is fragile; use integer revisions or a SemVer helper. [ASSUMED] [CITED: https://semver.org/] [VERIFIED: https://pypi.org/project/semver/]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Proposal validation | ad hoc dict traversal and `if key not in payload` checks | `pydantic` + `jsonschema` | Pydantic gives strict runtime models and JSON Schema generation; `jsonschema` gives Draft 2020-12 validation and full error iteration. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://docs.pydantic.dev/latest/concepts/json_schema/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/] |
| Promotion state consistency | mutable JSON files spread across the repo | one local SQLite registry + immutable artifact files | SQLite gives transactional updates, and WAL improves same-host concurrency for local-first workflows. [CITED: https://docs.python.org/3/library/sqlite3.html] [CITED: https://www.sqlite.org/wal.html] |
| Version ordering | custom string split or lexical compare | integer `revision` fields or `semver` if dotted versions are required | This avoids incorrect upgrade ordering and rollback behavior. [ASSUMED] [CITED: https://semver.org/] [VERIFIED: https://pypi.org/project/semver/] |
| Patch semantics for JSON artifacts | regex replacement or text diff parsing | immutable full-snapshot artifacts, and RFC 6902 only if op-level patch review is truly required | JSON Patch already defines standard operations and sequencing rules. [CITED: https://www.rfc-editor.org/rfc/rfc6902.html] |
| Approval/resume control | bespoke pause files with unclear ownership | explicit proposal states plus audit events in SQLite | Human-in-the-loop systems work safely when pause, review, and resume are first-class states rather than side effects. [CITED: https://docs.langchain.com/oss/python/langchain/human-in-the-loop] [CITED: https://docs.langchain.com/oss/python/langgraph/human-in-the-loop] |

**Key insight:** The learnable surface should be data content under governance, not executable control logic under mutation. [ASSUMED]

## Common Pitfalls

### Pitfall 1: Promoting Classification Output Directly

**What goes wrong:** A classification that says `update_writer_rules` is treated as if it were already an approved runtime change. [VERIFIED: current classifier output only emits recommendations and targets; it does not perform promotion. `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`]

**Why it happens:** Teams confuse `recommendation` with `authorized change`. [ASSUMED]

**How to avoid:** Introduce a distinct proposal artifact and require explicit approval before promotion. [ASSUMED]

**Warning signs:** The active rule-pack file changes without a corresponding approved proposal ID, reviewer, and audit event. [ASSUMED]

### Pitfall 2: Baseline Poisoning

**What goes wrong:** A one-off or repaired workbook becomes part of the family baseline set and starts biasing future accepted comparison. [ASSUMED]

**Why it happens:** The system uses “recent output” as a proxy for “accepted exemplar.” [ASSUMED]

**How to avoid:** Copy only curated accepted workbooks into a managed family registry and store provenance for each membership decision. [ASSUMED]

**Warning signs:** `accepted_comparison.json` starts selecting baselines from arbitrary `output/` paths or from runs that were never explicitly accepted. [ASSUMED]

### Pitfall 3: Conflating Writer Defects With Gate Defects

**What goes wrong:** Every repeated complaint hardens both writer and gate rules, which bloats gate logic and hides the actual root cause. [ASSUMED]

**Why it happens:** Teams skip the “likely gate miss” decision and promote everything to every layer. [ASSUMED]

**How to avoid:** Keep rule-pack proposals typed and scoped; do not let one proposal update both packs unless the evidence explicitly supports a shared owner. [ASSUMED]

**Warning signs:** Proposal payloads frequently target both `writer` and `gate` with no separate rationale blocks. [ASSUMED]

### Pitfall 4: Registry State Fragmentation

**What goes wrong:** Proposal state is stored in one JSON file, approval state in another, activation alias somewhere else, and baseline family membership in a different directory with no central audit trail. [ASSUMED]

**Why it happens:** File-based artifacts are easy to start with, so teams keep extending them past the point where coordinated state changes need transactions. [ASSUMED]

**How to avoid:** Use immutable files for content snapshots and SQLite for state transitions and audit events. [ASSUMED]

**Warning signs:** Rollback requires reading several directories manually to determine which version is active. [ASSUMED]

### Pitfall 5: Unsafe Local Storage Assumptions

**What goes wrong:** SQLite WAL is enabled on a network-synced share or multi-host path and behaves unpredictably. [CITED: https://www.sqlite.org/wal.html]

**Why it happens:** Teams remember that WAL improves concurrency but miss the same-host-only caveat. [CITED: https://www.sqlite.org/wal.html]

**How to avoid:** Keep the learning registry on the local machine that runs DocAPI, and copy curated artifacts into repo-managed folders instead of relying on a network filesystem. [ASSUMED]

**Warning signs:** Registry files are stored under a cross-host share or cloud-sync mount, and intermittent locking issues appear during promotion. [ASSUMED]

## Code Examples

Verified patterns from official sources:

### Strict Proposal Validation With Full Error Collection
```python
from pydantic import BaseModel, ConfigDict
from jsonschema import Draft202012Validator


class ProposalEnvelope(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    proposal_id: str
    proposal_type: str
    payload: dict


envelope = ProposalEnvelope.model_validate_json(raw_json)
validator = Draft202012Validator(PROPOSAL_SCHEMA)
errors = sorted(validator.iter_errors(envelope.model_dump()), key=lambda err: list(err.path))
if errors:
    raise ValueError([error.message for error in errors])
```

**Source:** Pydantic strict mode and model validation; jsonschema Draft 2020-12 validation and `iter_errors()`. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/]

### JSON Schema Generation From Proposal Models
```python
from pydantic import BaseModel


class BaselineEntry(BaseModel):
    baseline_id: str
    family_id: str
    workbook_hash: str


schema = BaselineEntry.model_json_schema()
```

**Source:** Pydantic JSON Schema generation. [CITED: https://docs.pydantic.dev/latest/concepts/json_schema/]

### Local Promotion Transaction
```python
import sqlite3


with sqlite3.connect("docapi-learning/registry.db", autocommit=False) as conn:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "update active_versions set superseded_at = CURRENT_TIMESTAMP where pack_kind = ? and family_id = ? and superseded_at is null",
        ("writer", "api/aplAprList/show"),
    )
    conn.execute(
        "insert into active_versions(pack_kind, family_id, version_id, activated_by) values (?, ?, ?, ?)",
        ("writer", "api/aplAprList/show", "writer-0007", "operator"),
    )
    conn.commit()
```

**Source:** Python `sqlite3` transaction handling and SQLite WAL behavior. [CITED: https://docs.python.org/3/library/sqlite3.html] [CITED: https://www.sqlite.org/wal.html]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Agent or workflow actions proceed immediately once proposed. [ASSUMED] | Interrupt-based human review with explicit `approve`, `edit`, and `reject` decisions before risky actions execute. [CITED: https://docs.langchain.com/oss/python/langchain/human-in-the-loop] | Current LangChain/LangGraph docs as of 2026-04-09. [VERIFIED: web research date] | Phase 30 should treat rule-pack promotion like a reviewed action, not a background side effect. [ASSUMED] |
| Untyped, mutable config blobs are updated directly. [ASSUMED] | Strict typed models plus JSON Schema Draft 2020-12 contracts validate data before persistence or activation. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://docs.pydantic.dev/latest/concepts/json_schema/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/] | Matured across Pydantic 2 and current `jsonschema` 4.x docs. [VERIFIED: https://pypi.org/project/pydantic/] [VERIFIED: https://pypi.org/project/jsonschema/] | Proposal validation can fail closed and stay reviewable. [ASSUMED] |
| Single manually supplied baseline paths are enough forever. [VERIFIED: current repo behavior in `scripts/accepted_workbook_compare.py`] | Curated family registries are needed once multiple accepted generations must influence future comparison. [ASSUMED] | Required by `QUAL-06`. [VERIFIED: `.planning/REQUIREMENTS.md`] | Phase 30 must add baseline curation, not just more CLI flags. [ASSUMED] |

**Deprecated/outdated for this repo:**

- Treating classified feedback as the last step in the loop is now outdated because `QUAL-05` explicitly requires approved rule-pack updates. [VERIFIED: `.planning/REQUIREMENTS.md`; `scripts/feedback_work_items.py`]
- Treating explicit `--accepted-baseline` file lists as the only long-term memory mechanism is insufficient for `QUAL-06`. [VERIFIED: `.planning/REQUIREMENTS.md`; `scripts/docapi_cli.py`; `scripts/accepted_workbook_compare.py`]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A single repo-local SQLite registry is the right control-plane store for proposals, approvals, activations, and baseline-family membership. | `## Standard Stack`, `### Pattern 2` | Medium. If the team wants remote multi-host coordination, the storage and locking model changes. |
| A2 | Approved baseline membership should copy workbooks into managed registry storage instead of referencing `output/` files in place. | `### Pattern 3` | Medium. If operators insist on external-path references, extra integrity and drift checks are required. |
| A3 | Approval and activation should be separate commands/states, not one combined step. | `### Pattern 2`, `## Common Pitfalls` | Medium. Combining them reduces operator friction but weakens rollback and inspection safety. |
| A4 | Full-snapshot promotion artifacts are safer than patch-based activation artifacts for the first implementation of Phase 30. | `## Standard Stack`, `## Don't Hand-Roll` | Low. If reviewers need op-level patch review, JSON Patch can be added later without changing the control-plane model. |

## Open Questions (RESOLVED)

1. **Should approval auto-activate by default, or should activation remain a separate operator action?**
Resolved decision: activation remains a separate operator action in Phase 30. [ASSUMED]
Why this phase chooses it: the project contract already forbids silent rule changes, and a separate activation step preserves the review and rollback boundary. [VERIFIED: `docs/ai-team-product-spec.md`]
Phase 30 consequence: `approve` records intent, `promote` writes an immutable snapshot, and only `activate` changes runtime alias metadata. [ASSUMED]

2. **Should accepted-baseline family entries store copied workbook snapshots or only source run references?**
Resolved decision: accepted-baseline family entries store copied workbook snapshots in managed storage, while source run references remain provenance metadata only. [ASSUMED]
Why this phase chooses it: current accepted comparison reads explicit workbook paths, and `output/` is an operational artifact area that cleanup logic already manages. [VERIFIED: `scripts/accepted_workbook_compare.py`; `scripts/workspace_cleanup.py`; `harness/progress.md`]
Phase 30 consequence: curated family membership must copy exemplars into `accepted-baselines/families/<family-id>/accepted/` before they can influence future compare or gate flows. [ASSUMED]

3. **Should writer/gate learning be family-scoped first, or can global packs be promoted immediately?**
Resolved decision: Phase 30 is family-scoped first. Global writer/gate promotions are allowed only as an explicitly gated advanced path with stricter evidence requirements, and they are not the default operator flow. [ASSUMED]
Why this phase chooses it: feedback records already carry `scope` values `single`, `family`, and `global`, but current evidence quality does not justify making global promotion the default path. [VERIFIED: `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py`]
Phase 30 consequence: the first implementation should default lifecycle commands and examples to family scope, and any `global` path must require stronger operator intent plus more than one supporting proposal or work item reference. [ASSUMED]

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | all Phase 30 scripts and tests | ✓ [VERIFIED: local environment] | `3.13.7` [VERIFIED: local environment] | — |
| `sqlite3` stdlib module | local learning registry | ✓ [VERIFIED: local environment] | `3.50.4` [VERIFIED: local environment] | — |
| `git` | human-reviewable snapshot diffs and rollback context | ✓ [VERIFIED: local environment] | `2.45.1.windows.1` [VERIFIED: local environment] | — |
| `pydantic` | proposal and registry models | ✓ [VERIFIED: local environment] | `2.11.7` installed [VERIFIED: local environment] | upgrade to `2.12.5` only if the planner wants latest PyPI parity. [VERIFIED: https://pypi.org/project/pydantic/] |
| `jsonschema` | schema contract validation | ✓ [VERIFIED: local environment] | `4.26.0` [VERIFIED: local environment] | — |
| `pytest` | regression coverage | ✓ [VERIFIED: local environment] | `9.0.2` via `python -m pytest` [VERIFIED: local environment] | use module invocation because the `pytest` executable is not on `PATH`. [VERIFIED: local environment] |
| `semver` | optional semantic version comparison | ✗ [VERIFIED: local environment] | — | install `semver==3.0.4`, or use integer `revision` fields for Phase 30. [VERIFIED: https://pypi.org/project/semver/] [ASSUMED] |

**Missing dependencies with no fallback:**

- None. [VERIFIED: local environment]

**Missing dependencies with fallback:**

- `semver` is missing, but integer revisions are a valid first-phase fallback if compatibility-aware dotted versions are deferred. [VERIFIED: local environment] [ASSUMED]

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | `pytest 9.0.2` via `python -m pytest` [VERIFIED: local environment] |
| Config file | none in repo root; the only detected `pytest` config is in the reference-only snapshot `web-ui-spec-unpacked-20260327/pyproject.toml`. [VERIFIED: repo file search] |
| Quick run command | `python -m pytest tests/test_feedback_work_items.py tests/test_accepted_workbook_compare.py -q` [VERIFIED: repo file search] |
| Full suite command | `python -m pytest tests -q` [VERIFIED: repo file search] |

### Phase Requirements -> Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| QUAL-05 | Approved learning proposals can promote allowlisted writer or gate rule packs without mutating the active pack before activation. [VERIFIED: `.planning/REQUIREMENTS.md`] | unit + integration [ASSUMED] | `python -m pytest tests/test_learning_rule_promotions.py tests/test_docapi_learning_cli.py -q` [ASSUMED] | ❌ Wave 0 |
| QUAL-06 | Accepted family registry can store and resolve more than one curated baseline workbook generation deterministically. [VERIFIED: `.planning/REQUIREMENTS.md`] | unit + integration [ASSUMED] | `python -m pytest tests/test_baseline_family_registry.py tests/test_docapi_learning_cli.py -q` [ASSUMED] | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `python -m pytest tests/test_feedback_work_items.py tests/test_accepted_workbook_compare.py -q` until Phase 30 introduces its own test files, then replace with the new learning-focused quick set. [VERIFIED: repo file search] [ASSUMED]
- **Per wave merge:** `python -m pytest tests -q` [VERIFIED: repo file search]
- **Phase gate:** Full suite green plus explicit CLI smoke for `proposal`, `approve`, `promote`, `activate`, and baseline-family resolution commands before `/gsd-verify-work`. [ASSUMED]

### Wave 0 Gaps

- [ ] `tests/test_learning_rule_promotions.py` — covers QUAL-05 promotion state machine and rollback. [ASSUMED]
- [ ] `tests/test_baseline_family_registry.py` — covers QUAL-06 curated multi-baseline family resolution. [ASSUMED]
- [ ] `tests/test_docapi_learning_cli.py` — covers proposal submission, approval, promotion, activation, and listing surfaces. [ASSUMED]
- [ ] CLI smoke fixture set for approved and rejected proposals — needed to verify audit events and alias switching. [ASSUMED]

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no [ASSUMED] | Local CLI workflow; no new end-user auth surface is required for this phase. [ASSUMED] |
| V3 Session Management | no [ASSUMED] | No browser session or token lifecycle is in scope. [VERIFIED: `docs/ai-team-product-spec.md`] |
| V4 Access Control | yes [ASSUMED] | Approval and activation must be explicit operator actions, and classifier/work-item outputs must not mutate active packs directly. [VERIFIED: `docs/ai-team-product-spec.md`; `docs/feedback-learning-loop.md`] |
| V5 Input Validation | yes [ASSUMED] | `pydantic` strict validation + `jsonschema` Draft 2020-12 validation for proposal payloads and baseline registry entries. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/] |
| V6 Cryptography | no for the first same-host implementation. [ASSUMED] | Use content hashes and immutable snapshots now; defer signing unless packs will be distributed across hosts later. [ASSUMED] |

### Known Threat Patterns for This Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Silent rule mutation | Tampering | Proposal -> approve -> promote -> activate boundary; immutable version snapshots; audit events in SQLite. [ASSUMED] |
| Baseline poisoning | Tampering | Accepted-only family registry with provenance, workbook hash, reviewer, and explicit exclusion of unaccepted outputs. [ASSUMED] |
| Lost update during concurrent promotion | Tampering | SQLite transactions with one active alias update per pack/family. [CITED: https://docs.python.org/3/library/sqlite3.html] [ASSUMED] |
| Path escape or unsafe file adoption | Elevation / Tampering | Resolve absolute paths, constrain adoption to workspace-managed copies, and refuse external mutable paths as active artifacts. [ASSUMED] |
| Proposal schema downgrade or malformed payload | DoS / Tampering | Fail closed with Pydantic strict validation and Draft 2020-12 JSON Schema checks before persistence. [CITED: https://docs.pydantic.dev/latest/concepts/strict_mode/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/] |

## Likely Scope Split

If the planner wants one tight implementation slice, keep Phase 30 focused on these two deliverables only: [ASSUMED]

1. Rule-pack proposal governance for `QUAL-05`: submit, validate, approve, promote, activate, rollback, and list writer/gate pack versions. [ASSUMED]
2. Curated accepted-baseline family registry for `QUAL-06`: add accepted exemplar, list family entries, resolve baseline candidate set automatically, and record provenance. [ASSUMED]

Defer these follow-ups to a later phase if time or risk is tight: [ASSUMED]

- proposal ranking or auto-merging heuristics
- portal-native review surfaces
- automatic code patch generation from approved rule-pack proposals
- cross-host distribution or signing of promoted packs

## Sources

### Primary (HIGH confidence)

- Repo code and phase docs:
  - `.planning/REQUIREMENTS.md`
  - `.planning/STATE.md`
  - `.planning/ROADMAP.md`
  - `docs/ai-team-product-spec.md`
  - `docs/feedback-learning-loop.md`
  - `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-CONTEXT.md`
  - `.planning/phases/20-product-grade-ai-agent-team-and-workflow-specification/20-RESEARCH.md`
  - `scripts/feedback_work_items.py`
  - `scripts/accepted_workbook_compare.py`
  - `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py`
  - `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`
  - `scripts/docapi_cli.py`
- Official docs:
  - https://docs.pydantic.dev/latest/concepts/strict_mode/
  - https://docs.pydantic.dev/latest/concepts/config/
  - https://docs.pydantic.dev/latest/concepts/unions/
  - https://docs.pydantic.dev/latest/concepts/json_schema/
  - https://python-jsonschema.readthedocs.io/en/stable/validate/
  - https://docs.python.org/3/library/sqlite3.html
  - https://www.sqlite.org/wal.html
  - https://semver.org/
  - https://docs.langchain.com/oss/python/langgraph/durable-execution
  - https://docs.langchain.com/oss/python/langgraph/human-in-the-loop
  - https://docs.langchain.com/oss/python/langchain/human-in-the-loop
  - https://www.rfc-editor.org/rfc/rfc6902.html
- Verified package pages:
  - https://pypi.org/project/pydantic/
  - https://pypi.org/project/jsonschema/
  - https://pypi.org/project/semver/

### Secondary (MEDIUM confidence)

- None. Official docs and repo evidence were sufficient. [VERIFIED: research process]

### Tertiary (LOW confidence)

- None. [VERIFIED: research process]

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH - core packages and environment state are verified from official docs, PyPI, and local environment. [VERIFIED: local environment] [CITED: official docs above]
- Architecture: MEDIUM - the control-plane pattern is strongly supported by official HITL/durable-execution guidance and repo constraints, but some repo-specific state-machine decisions are design recommendations rather than existing implementation. [CITED: https://docs.langchain.com/oss/python/langgraph/durable-execution] [CITED: https://docs.langchain.com/oss/python/langchain/human-in-the-loop] [ASSUMED]
- Pitfalls: MEDIUM - the main risks are grounded in current repo behavior and local-first storage constraints, but some warnings are forward-looking implementation risks. [VERIFIED: repo code search] [CITED: https://www.sqlite.org/wal.html] [ASSUMED]

**Research date:** 2026-04-09 [VERIFIED: local date]
**Valid until:** 2026-05-09 for stack/docs verification, or sooner if the team decides to add a cross-host learning service instead of staying local-first. [ASSUMED]

**Context7 availability:** Context7 lookup failed in this session because the configured API key was invalid, so official documentation and repo evidence were used directly instead. [VERIFIED: Context7 tool error]
