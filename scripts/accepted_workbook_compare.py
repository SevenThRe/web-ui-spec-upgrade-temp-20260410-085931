from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


DEFAULT_MAX_FINDINGS = 50


@dataclass(frozen=True)
class BaselineComparison:
    baseline_path: str
    status: str
    mismatch_count: int
    structural_issue_count: int
    findings: list[dict[str, Any]]
    candidate_sheet_names: list[str]
    baseline_sheet_names: list[str]


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def resolve_candidate_workbook(run_dir: Path | None, workbook: Path | None) -> Path:
    if workbook:
        return workbook.expanduser().resolve()
    if not run_dir:
        raise ValueError("Either --run-dir or --workbook is required.")

    export_path = run_dir / "export.json"
    if export_path.exists():
        export_payload = load_json(export_path)
        published = export_payload.get("published_output_path") or export_payload.get("output_path")
        if published:
            candidate = Path(str(published)).expanduser().resolve()
            if candidate.exists():
                return candidate

    candidate = (run_dir / "api_spec.xlsx").resolve()
    if candidate.exists():
        return candidate
    raise ValueError(f"Candidate workbook not found under run dir: {run_dir}")


def normalize_cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def list_sheet_names(workbook_path: Path) -> list[str]:
    workbook = load_workbook(workbook_path, data_only=True)
    try:
        return list(workbook.sheetnames)
    finally:
        workbook.close()


def compare_workbooks(candidate_path: Path, baseline_path: Path, *, max_findings: int = DEFAULT_MAX_FINDINGS) -> BaselineComparison:
    findings: list[dict[str, Any]] = []
    mismatch_count = 0
    structural_issue_count = 0

    candidate = load_workbook(candidate_path, data_only=True)
    baseline = load_workbook(baseline_path, data_only=True)
    try:
        candidate_sheets = list(candidate.sheetnames)
        baseline_sheets = list(baseline.sheetnames)

        missing_sheets = [name for name in baseline_sheets if name not in candidate_sheets]
        extra_sheets = [name for name in candidate_sheets if name not in baseline_sheets]

        for sheet_name in missing_sheets:
            structural_issue_count += 1
            if len(findings) < max_findings:
                findings.append(
                    {
                        "severity": "error",
                        "code": "missing_sheet",
                        "sheet": sheet_name,
                        "expected": sheet_name,
                        "actual": None,
                    }
                )
        for sheet_name in extra_sheets:
            if len(findings) < max_findings:
                findings.append(
                    {
                        "severity": "warning",
                        "code": "extra_sheet",
                        "sheet": sheet_name,
                        "expected": None,
                        "actual": sheet_name,
                    }
                )

        for sheet_name in baseline_sheets:
            if sheet_name not in candidate_sheets:
                continue
            baseline_ws = baseline[sheet_name]
            candidate_ws = candidate[sheet_name]

            if candidate_ws.max_row < baseline_ws.max_row or candidate_ws.max_column < baseline_ws.max_column:
                structural_issue_count += 1
                if len(findings) < max_findings:
                    findings.append(
                        {
                            "severity": "error",
                            "code": "sheet_dimension_shrink",
                            "sheet": sheet_name,
                            "expected": f"{baseline_ws.max_row}x{baseline_ws.max_column}",
                            "actual": f"{candidate_ws.max_row}x{candidate_ws.max_column}",
                        }
                    )
            elif candidate_ws.max_row != baseline_ws.max_row or candidate_ws.max_column != baseline_ws.max_column:
                if len(findings) < max_findings:
                    findings.append(
                        {
                            "severity": "warning",
                            "code": "sheet_dimension_drift",
                            "sheet": sheet_name,
                            "expected": f"{baseline_ws.max_row}x{baseline_ws.max_column}",
                            "actual": f"{candidate_ws.max_row}x{candidate_ws.max_column}",
                        }
                    )

            for row in baseline_ws.iter_rows():
                for cell in row:
                    baseline_value = normalize_cell(cell.value)
                    if not baseline_value:
                        continue
                    candidate_value = normalize_cell(candidate_ws[cell.coordinate].value)
                    if candidate_value != baseline_value:
                        mismatch_count += 1
                        if len(findings) < max_findings:
                            findings.append(
                                {
                                    "severity": "warning",
                                    "code": "cell_value_drift",
                                    "sheet": sheet_name,
                                    "cell": cell.coordinate,
                                    "expected": baseline_value,
                                    "actual": candidate_value or None,
                                }
                            )

        if structural_issue_count:
            status = "fail"
        elif mismatch_count:
            status = "review"
        else:
            status = "pass"

        return BaselineComparison(
            baseline_path=str(baseline_path),
            status=status,
            mismatch_count=mismatch_count,
            structural_issue_count=structural_issue_count,
            findings=findings,
            candidate_sheet_names=candidate_sheets,
            baseline_sheet_names=baseline_sheets,
        )
    finally:
        candidate.close()
        baseline.close()


def choose_best_baseline(comparisons: list[BaselineComparison]) -> BaselineComparison:
    rank = {"pass": 0, "review": 1, "fail": 2}
    return sorted(
        comparisons,
        key=lambda item: (rank.get(item.status, 9), item.structural_issue_count, item.mismatch_count, item.baseline_path),
    )[0]


def build_report(
    *,
    candidate_workbook: Path,
    baselines: list[Path],
    run_dir: Path | None = None,
    max_findings: int = DEFAULT_MAX_FINDINGS,
    resolution_mode: str = "explicit_paths",
    family_id: str | None = None,
    baseline_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    baseline_records = baseline_records or []
    if not baselines:
        return {
            "status": "missing",
            "run_dir": str(run_dir) if run_dir else None,
            "candidate_workbook": str(candidate_workbook),
            "selected_baseline": None,
            "mismatch_count": 0,
            "structural_issue_count": 0,
            "findings": [],
            "baseline_candidates": [],
            "candidate_sheet_names": list_sheet_names(candidate_workbook),
            "baseline_sheet_names": [],
            "resolution_mode": resolution_mode,
            "family_id": family_id,
            "resolved_baseline_entries": baseline_records,
        }

    comparisons = [compare_workbooks(candidate_workbook, baseline, max_findings=max_findings) for baseline in baselines]
    best = choose_best_baseline(comparisons)
    record_by_path = {
        str(Path(entry.get("resolved_workbook_path") or entry.get("copied_workbook_path") or entry.get("baseline_path") or "").resolve()): entry
        for entry in baseline_records
        if entry
    }

    return {
        "status": best.status,
        "run_dir": str(run_dir) if run_dir else None,
        "candidate_workbook": str(candidate_workbook),
        "selected_baseline": best.baseline_path,
        "mismatch_count": best.mismatch_count,
        "structural_issue_count": best.structural_issue_count,
        "findings": best.findings,
        "baseline_candidates": [
            {
                "baseline_path": item.baseline_path,
                "status": item.status,
                "mismatch_count": item.mismatch_count,
                "structural_issue_count": item.structural_issue_count,
                "provenance": record_by_path.get(str(Path(item.baseline_path).resolve())),
            }
            for item in comparisons
        ],
        "candidate_sheet_names": best.candidate_sheet_names,
        "baseline_sheet_names": best.baseline_sheet_names,
        "resolution_mode": resolution_mode,
        "family_id": family_id,
        "resolved_baseline_entries": baseline_records,
    }


def print_text(report: dict[str, Any]) -> None:
    print(f"status: {report.get('status')}")
    print(f"candidate_workbook: {report.get('candidate_workbook')}")
    print(f"selected_baseline: {report.get('selected_baseline')}")
    print(f"resolution_mode: {report.get('resolution_mode')}")
    print(f"family_id: {report.get('family_id')}")
    print(f"mismatch_count: {report.get('mismatch_count')}")
    print(f"structural_issue_count: {report.get('structural_issue_count')}")
    for finding in report.get("findings", []):
        location = f"{finding.get('sheet')}!{finding.get('cell')}" if finding.get("cell") else finding.get("sheet")
        print(
            f"- [{finding.get('severity')}] {finding.get('code')} "
            f"{location or '(workbook)'} "
            f"expected={finding.get('expected')} actual={finding.get('actual')}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare a generated workbook against accepted historical baselines.")
    parser.add_argument("--run-dir", help="Run directory containing api_spec.xlsx or export.json")
    parser.add_argument("--workbook", help="Explicit candidate workbook path")
    parser.add_argument("--baseline", action="append", default=[], help="Accepted baseline workbook path. Repeatable.")
    parser.add_argument("--output", help="Optional JSON output path")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--max-findings", type=int, default=DEFAULT_MAX_FINDINGS)
    args = parser.parse_args()

    run_dir = Path(args.run_dir).expanduser().resolve() if args.run_dir else None
    workbook = Path(args.workbook).expanduser().resolve() if args.workbook else None
    baselines = [Path(value).expanduser().resolve() for value in args.baseline]
    candidate = resolve_candidate_workbook(run_dir, workbook)
    report = build_report(candidate_workbook=candidate, baselines=baselines, run_dir=run_dir, max_findings=args.max_findings)

    if args.output:
        write_json(Path(args.output).expanduser().resolve(), report)

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_text(report)
    return 0 if report["status"] != "fail" else 1


if __name__ == "__main__":
    raise SystemExit(main())
