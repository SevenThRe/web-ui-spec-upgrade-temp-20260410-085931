from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook

from scripts.baseline_family_registry import adopt_baseline_workbook, resolve_baseline_family_entries


def _write_workbook(path: Path, *, title: str, detail: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "表紙"
    ws["C8"] = title
    detail_ws = wb.create_sheet("処理詳細")
    detail_ws["A1"] = detail
    wb.save(path)
    wb.close()


def test_adopt_baseline_copies_workbook_and_records_provenance(tmp_path: Path) -> None:
    run_dir = tmp_path / "run-1"
    run_dir.mkdir()
    workbook_path = run_dir / "api_spec.xlsx"
    _write_workbook(workbook_path, title="api/aplAprList/show", detail="申請一覧を取得する。")

    entry = adopt_baseline_workbook(
        family_id="api/aplAprList/show",
        learning_root=tmp_path,
        accepted_by="reviewer-a",
        acceptance_reason="known good baseline",
        approved=True,
        run_dir=run_dir,
        accepted_at="2026-04-09T00:00:00Z",
    )

    copied_path = tmp_path / entry["copied_workbook_path"]
    assert copied_path.exists()
    assert entry["sha256"]
    assert entry["source_run_dir"] == str(run_dir)
    assert entry["accepted_by"] == "reviewer-a"
    assert entry["acceptance_reason"] == "known good baseline"


def test_adopt_rejects_workbook_outside_run_dir_or_without_approval(tmp_path: Path) -> None:
    run_dir = tmp_path / "run-1"
    run_dir.mkdir()
    outside_workbook = tmp_path / "outside.xlsx"
    _write_workbook(outside_workbook, title="api/aplAprList/show", detail="申請一覧を取得する。")

    with pytest.raises(ValueError):
        adopt_baseline_workbook(
            family_id="api/aplAprList/show",
            learning_root=tmp_path,
            accepted_by="reviewer-a",
            acceptance_reason="should fail",
            approved=True,
            run_dir=run_dir,
            workbook=outside_workbook,
            accepted_at="2026-04-09T00:00:00Z",
        )

    run_workbook = run_dir / "api_spec.xlsx"
    _write_workbook(run_workbook, title="api/aplAprList/show", detail="申請一覧を取得する。")
    with pytest.raises(ValueError):
        adopt_baseline_workbook(
            family_id="api/aplAprList/show",
            learning_root=tmp_path,
            accepted_by="reviewer-a",
            acceptance_reason="missing approval",
            approved=False,
            run_dir=run_dir,
            accepted_at="2026-04-09T00:00:00Z",
        )


def test_resolve_family_entries_returns_deterministic_managed_paths(tmp_path: Path) -> None:
    for index in (1, 2):
        run_dir = tmp_path / f"run-{index}"
        run_dir.mkdir()
        workbook_path = run_dir / "api_spec.xlsx"
        _write_workbook(workbook_path, title="api/aplAprList/show", detail=f"detail-{index}")
        adopt_baseline_workbook(
            family_id="api/aplAprList/show",
            learning_root=tmp_path,
            accepted_by="reviewer-a",
            acceptance_reason=f"baseline-{index}",
            approved=True,
            run_dir=run_dir,
            accepted_at=f"2026-04-09T00:00:0{index}Z",
        )

    resolved = resolve_baseline_family_entries("api/aplAprList/show", learning_root=tmp_path)
    assert [item["entry_revision"] for item in resolved["entries"]] == [1, 2]
    assert all(Path(item["resolved_workbook_path"]).is_file() for item in resolved["entries"])
    assert all("accepted-baselines" in item["resolved_workbook_path"] for item in resolved["entries"])


def test_resolution_skips_non_curated_entries(tmp_path: Path) -> None:
    run_dir = tmp_path / "run-1"
    run_dir.mkdir()
    workbook_path = run_dir / "api_spec.xlsx"
    _write_workbook(workbook_path, title="api/aplAprList/show", detail="detail-1")

    adopt_baseline_workbook(
        family_id="api/aplAprList/show",
        learning_root=tmp_path,
        accepted_by="reviewer-a",
        acceptance_reason="curated baseline",
        approved=True,
        run_dir=run_dir,
        accepted_at="2026-04-09T00:00:01Z",
        resolution_enabled=False,
    )

    resolved = resolve_baseline_family_entries("api/aplAprList/show", learning_root=tmp_path)
    assert resolved["count"] == 0
