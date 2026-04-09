from __future__ import annotations

from pathlib import Path

from scripts.extract_project_glossary import build_glossary_payload


def test_extract_project_glossary_collects_ddl_java_and_frontend_labels(tmp_path: Path) -> None:
    project_root = tmp_path / "back"
    java_root = project_root / "src" / "main" / "java"
    db_root = project_root / "db" / "createtable"
    front_root = tmp_path / "front"

    db_root.mkdir(parents=True)
    front_root.mkdir(parents=True)
    model_dir = java_root / "jp" / "co" / "example" / "model"
    model_dir.mkdir(parents=True)

    (db_root / "Crt_role_groups.sql").write_text(
        "/*\n TableName: 権限グループ\n*/\n"
        "CREATE TABLE `role_groups` (\n"
        "  `groupid` bigint NOT NULL COMMENT '権限グループID',\n"
        "  `name` varchar(255) COMMENT 'グループ名'\n"
        ") COMMENT = '権限グループ';\n",
        encoding="utf-8",
    )
    (model_dir / "SampleModel.java").write_text(
        "package jp.co.example.model;\n"
        "public class SampleModel {\n"
        "  /** 体系項目一覧 */\n"
        "  private java.util.List<String> taikeiItemList;\n"
        "  /** 機能ID */\n"
        "  private String functionId;\n"
        "}\n",
        encoding="utf-8",
    )
    (front_root / "types.ts").write_text(
        "export interface sample {\n"
        "  /** 支給年月一覧 */\n"
        "  paymentNengetsuList?: string[];\n"
        "}\n",
        encoding="utf-8",
    )

    glossary = build_glossary_payload(back_root=java_root, front_root=front_root)

    assert glossary["tables"]["role_groups"]["label"] == "権限グループ"
    assert glossary["columns"]["role_groups.groupid"]["label"] == "権限グループID"
    assert glossary["fields"]["taikeiItemList"]["label"] == "体系項目一覧"
    assert glossary["fields"]["functionId"]["label"] == "機能ID"
    assert glossary["fields"]["paymentNengetsuList"]["label"] == "支給年月一覧"
    assert glossary["lookup"]["fields"]["taikeiitemlist"] == "体系項目一覧"
