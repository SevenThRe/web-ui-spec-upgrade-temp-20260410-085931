from __future__ import annotations

from pathlib import Path

from scripts.workspace_cleanup import apply_cleanup_plan, build_cleanup_plan


def test_build_cleanup_plan_collects_transient_roots_and_output_runs(tmp_path: Path) -> None:
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "tmp_cfg_home").mkdir()
    (tmp_path / "tmp_scan_probe").mkdir()
    output_root = tmp_path / "output"
    output_root.mkdir()
    (output_root / "20260408-101010_post_api_example_show").mkdir()
    (output_root / "team_demo_show_20260408_1").mkdir()
    (output_root / "team_demo_show_20260408_2").mkdir()

    plan = build_cleanup_plan(
        tmp_path,
        prune_versioned_output_dirs=True,
        keep_latest_versioned=1,
    )
    candidate_paths = {Path(item["path"]).name for item in plan["candidates"]}

    assert "__pycache__" in candidate_paths
    assert "tmp_cfg_home" in candidate_paths
    assert "tmp_scan_probe" in candidate_paths
    assert "20260408-101010_post_api_example_show" in candidate_paths
    assert "team_demo_show_20260408_1" in candidate_paths
    assert "team_demo_show_20260408_2" not in candidate_paths


def test_apply_cleanup_plan_removes_candidates_and_keeps_latest_versioned(tmp_path: Path) -> None:
    (tmp_path / "tmp_cli_home").mkdir()
    output_root = tmp_path / "output"
    output_root.mkdir()
    stale_run = output_root / "20260408-101010_post_api_example_show"
    stale_run.mkdir()
    stale_demo = output_root / "team_demo_configload_20260408_1"
    stale_demo.mkdir()
    latest_demo = output_root / "team_demo_configload_20260408_2"
    latest_demo.mkdir()

    plan = build_cleanup_plan(
        tmp_path,
        prune_versioned_output_dirs=True,
        keep_latest_versioned=1,
    )
    report = apply_cleanup_plan(plan)

    assert report["deleted_count"] >= 3
    assert report["blocked_count"] == 0
    assert not (tmp_path / "tmp_cli_home").exists()
    assert not stale_run.exists()
    assert not stale_demo.exists()
    assert latest_demo.exists()


def test_build_cleanup_plan_can_target_loose_output_files_without_touching_protected_artifacts(tmp_path: Path) -> None:
    output_root = tmp_path / "output"
    output_root.mkdir()
    kept_dir = output_root / "team_demo_show_20260408_2"
    kept_dir.mkdir()

    duplicate_root_workbook = output_root / "API設計書-外部データ取込(社員項目)-表示.xlsx"
    duplicate_root_workbook.write_text("root", encoding="utf-8")
    (kept_dir / duplicate_root_workbook.name).write_text("nested", encoding="utf-8")

    transient_plan = output_root / "batch-plan-inline.json"
    transient_plan.write_text("{}", encoding="utf-8")
    protected_glossary = output_root / "project_glossary_socia2026_v1.json"
    protected_glossary.write_text("{}", encoding="utf-8")
    protected_screenshot = output_root / "phase29-homepage.png"
    protected_screenshot.write_text("png", encoding="utf-8")

    plan = build_cleanup_plan(
        tmp_path,
        include_output_runs=False,
        prune_loose_output_files=True,
    )
    candidate_paths = {Path(item["path"]).name for item in plan["candidates"]}

    assert "API設計書-外部データ取込(社員項目)-表示.xlsx" in candidate_paths
    assert "batch-plan-inline.json" in candidate_paths
    assert "project_glossary_socia2026_v1.json" not in candidate_paths
    assert "phase29-homepage.png" not in candidate_paths
