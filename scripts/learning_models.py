from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, Literal

from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, model_validator


SCHEMA_ROOT = Path(__file__).resolve().parents[1] / "schemas" / "learning"
PROPOSAL_SCHEMA_PATH = SCHEMA_ROOT / "proposal-envelope.schema.json"
RULE_PACK_VERSION_SCHEMA_PATH = SCHEMA_ROOT / "rule-pack-version.schema.json"
TARGET_KIND_CHOICES = ("writer_rule_pack", "gate_rule_pack")
TARGET_SCOPE_CHOICES = ("family", "global")


def _base_model_config() -> ConfigDict:
    return ConfigDict(extra="forbid", frozen=True)


class LearningProposalBase(BaseModel):
    model_config = _base_model_config()

    proposal_id: str = Field(min_length=1)
    target_kind: Literal["writer_rule_pack", "gate_rule_pack"]
    source_feedback_ids: tuple[str, ...] = Field(default_factory=tuple)
    source_work_item_ids: tuple[str, ...] = Field(default_factory=tuple)
    current_active_revision: int | None = Field(default=None, ge=1)
    proposed_rules: dict[str, Any]
    submitted_by: str = Field(min_length=1)
    operator_note: str = Field(min_length=1)

    @model_validator(mode="after")
    def require_supporting_sources(self) -> "LearningProposalBase":
        if not self.source_feedback_ids and not self.source_work_item_ids:
            raise ValueError("At least one supporting feedback or work-item reference is required.")
        if not self.proposed_rules:
            raise ValueError("proposed_rules cannot be empty.")
        return self


class FamilyLearningProposalEnvelope(LearningProposalBase):
    target_scope: Literal["family"]
    family_id: str = Field(min_length=1)
    global_rationale: None = None


class GlobalLearningProposalEnvelope(LearningProposalBase):
    target_scope: Literal["global"]
    family_id: None = None
    global_rationale: str = Field(min_length=1)

    @model_validator(mode="after")
    def require_global_evidence(self) -> "GlobalLearningProposalEnvelope":
        evidence_count = len(self.source_feedback_ids) + len(self.source_work_item_ids)
        if evidence_count < 2:
            raise ValueError("Global proposals require at least two supporting references.")
        return self


LearningProposalEnvelope = Annotated[
    FamilyLearningProposalEnvelope | GlobalLearningProposalEnvelope,
    Field(discriminator="target_scope"),
]

LEARNING_PROPOSAL_ADAPTER = TypeAdapter(LearningProposalEnvelope)


class RulePackVersion(BaseModel):
    model_config = _base_model_config()

    revision: int = Field(ge=1)
    target_kind: Literal["writer_rule_pack", "gate_rule_pack"]
    target_scope: Literal["family", "global"]
    scope_key: str = Field(min_length=1)
    family_id: str | None = None
    proposal_id: str = Field(min_length=1)
    promoted_at: str = Field(min_length=1)
    promoted_by: str = Field(min_length=1)
    proposed_rules: dict[str, Any]
    proposal: LearningProposalEnvelope


RULE_PACK_VERSION_ADAPTER = TypeAdapter(RulePackVersion)


def proposal_scope_key(*, target_scope: str, family_id: str | None) -> str:
    if target_scope == "global":
        return "global"
    if not family_id:
        raise ValueError("family_id is required for family-scoped proposals.")
    return f"family:{family_id}"


def model_dump_json_ready(model: BaseModel) -> dict[str, Any]:
    return json.loads(model.model_dump_json())


def validate_json_schema(payload: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(payload)


def validate_learning_proposal_payload(payload: dict[str, Any]) -> FamilyLearningProposalEnvelope | GlobalLearningProposalEnvelope:
    try:
        model = LEARNING_PROPOSAL_ADAPTER.validate_python(payload)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
    validate_json_schema(model_dump_json_ready(model), PROPOSAL_SCHEMA_PATH)
    return model


def validate_rule_pack_version_payload(payload: dict[str, Any]) -> RulePackVersion:
    try:
        model = RULE_PACK_VERSION_ADAPTER.validate_python(payload)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
    validate_json_schema(model_dump_json_ready(model), RULE_PACK_VERSION_SCHEMA_PATH)
    return model


def load_learning_proposal_path(path: Path) -> FamilyLearningProposalEnvelope | GlobalLearningProposalEnvelope:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Proposal payload must be a JSON object: {path}")
    return validate_learning_proposal_payload(payload)


def write_learning_schema_files() -> dict[str, Path]:
    SCHEMA_ROOT.mkdir(parents=True, exist_ok=True)

    proposal_schema = LEARNING_PROPOSAL_ADAPTER.json_schema(mode="validation")
    proposal_schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    proposal_schema["title"] = "LearningProposalEnvelope"

    rule_pack_schema = RULE_PACK_VERSION_ADAPTER.json_schema(mode="validation")
    rule_pack_schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    rule_pack_schema["title"] = "RulePackVersion"

    PROPOSAL_SCHEMA_PATH.write_text(
        json.dumps(proposal_schema, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    RULE_PACK_VERSION_SCHEMA_PATH.write_text(
        json.dumps(rule_pack_schema, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "proposal": PROPOSAL_SCHEMA_PATH,
        "rule_pack_version": RULE_PACK_VERSION_SCHEMA_PATH,
    }
