from __future__ import annotations

from dataclasses import dataclass


SCAN_ARTIFACT = "scan.json"
ANALYSIS_ARTIFACT = "analysis.json"
API_CONFIG_ARTIFACT = "api_config.json"
QUALITY_ARTIFACT = "quality_report.json"
WORKBOOK_ARTIFACT = "api_spec.xlsx"
EXPORT_ARTIFACT = "export.json"
WORKBOOK_VALIDATION_ARTIFACT = "workbook_validation.json"
REVIEW_ARTIFACT = "review_findings.json"
REPAIR_ARTIFACT = "repair_report.json"
MANIFEST_ARTIFACT = "manifest.json"


@dataclass(frozen=True)
class TargetSpec:
    mode: str
    raw_value: str
    resolved_value: str


@dataclass(frozen=True)
class SelectionResult:
    candidate: dict
    selected_index: int
