# クイックスタートガイド

## 30秒で始める

### 1. JSONファイルを準備

最小限の設定ファイル（config.json）：

```json
{
  "cover": {
    "company": "会社名",
    "project": "プロジェクト名",
    "system": "システム名",
    "function_name": "機能名",
    "function_id": "functionId",
    "author": "作成者名",
    "create_date": "2026-02-25",
    "update_date": "2026-02-25",
    "update_author": "更新者名"
  },
  "overview": {
    "content": "この機能は、～を行う機能です。"
  },
  "screens": [
    {
      "name": "画面1",
      "objects": [
        {
          "no": 1,
          "name": "オブジェクト1",
          "type": "ラベル",
          "attributes": [],
          "actions": ["何か動作"],
          "display_controls": [],
          "error_definitions": []
        }
      ]
    }
  ],
  "processing": {
    "apis": [
      {
        "component_name": "機能名（functionId）",
        "action_type": "初期表示",
        "name": "API名",
        "id": "functionId/action",
        "request_params": [],
        "response_description": "説明",
        "display_mode": "■ブロック表示",
        "response_params": []
      }
    ]
  }
}
```

### 2. 生成実行

```bash
python scripts/generate_from_template.py config.json -o output.xlsx
```

**完了!** → `output.xlsx` が生成されました

### 3. 検証（オプション）

```bash
python scripts/validate_spec.py output.xlsx
```

---

## よく使うコマンド

| コマンド | 用途 |
|--------|------|
| `python scripts/generate_from_template.py config.json` | 基本生成 |
| `python scripts/generate_from_template.py config.json -o out.xlsx` | 出力ファイル指定 |
| `python scripts/validate_spec.py output.xlsx` | 品質検証 |
| `python scripts/validate_spec.py output.xlsx \| grep ERROR` | エラーのみ表示 |
| `python scripts/analyze_code.py --component-file tests/fixtures/components/itembox.vue --component-id itemBox -o tmp_component_itembox_analysis.json` | 共有Vueコンポーネント契約の抽出 |

---

## 設定ファイルの主要セクション

### cover（表紙）- 必須

| フィールド | 値の例 | 説明 |
|----------|--------|------|
| company | 株式会社◎◎ | ユーザー企業名 |
| project | Project2026 | プロジェクト名 |
| system | システム名 | システム名 |
| function_name | (共通)現職エリア | 機能の日本語名 |
| function_id | gensyokuArea | 機能ID（英字camelCase） |
| author | ISI李 | 作成者名 |
| create_date | 2026-02-25 | 作成日（YYYY-MM-DD） |
| update_date | 2026-02-25 | 更新日 |
| update_author | ISI孫 | 更新者名 |

### overview（概要）- 必須

```json
"overview": {
  "content": "この機能は、～～を行う機能です。複数行の説明も可能。\n改行は\\nで。"
}
```

### screens（画面） - 必須

```json
"screens": [
  {
    "name": "画面1の名前",
    "objects": [
      {
        "no": 1,                    // オブジェクト番号（画面内で連番）
        "name": "オブジェクト名",
        "type": "ラベル",           // ボタン、テキスト入力、など
        "attributes": ["属性1", "属性2"],
        "actions": ["動作の説明"],
        "display_controls": ["表示制御"],
        "error_definitions": [      // エラーは以下の形式
          {
            "condition": "エラー条件",
            "message_id": "MSG_00001",
            "object_no": "1"
          }
        ]
      }
    ]
  }
]
```

### processing（処理詳細） - 必須

```json
"processing": {
  "apis": [
    {
      "component_name": "機能名（functionId）",     // B列
      "action_type": "初期表示",                     // C列（通常は「初期表示」）
      "name": "API名",                             // E列
      "id": "functionId/actionName",               // 参考用
      "request_params": [
        {
          "name": "パラメーター名（keyName）",
          "description": "何のパラメーターか説明"
        }
      ],
      "response_description": "レスポンスの処理説明",
      "display_mode": "■ブロック表示",            // または「■一覧表示」など
      "response_params": [
        {
          "screen_item": "画面項目名",
          "response_param": "APIのレスポンスフィールド名",
          "note": "補足条件（省略可）"
        }
      ]
    }
  ]
}
```

---

## サンプルファイルを利用

既にサンプルが用意されています：

```bash
# 包括的なサンプルを使用
python scripts/generate_from_template.py samples/comprehensive_sample.json -o test_output.xlsx

# 共有コンポーネント itemBox のサンプルを使用
python scripts/generate_from_template.py web-ui-spec/samples/component_itembox_sample.json -o tmp_component_itembox.xlsx

# 検証
python scripts/validate_spec.py test_output.xlsx
```

共有コンポーネントの自動テストは repo-local fixture `tests/fixtures/components/itembox.vue` を使う。実運用の手動確認では、引き続き Socia2026 側の live component を参照元として扱う。

---

## Excel形式での確認

生成されたファイルは**Excel形式**なので、Excel（またはLibreOffice、Google Sheets等）で直接編集可能です。

生成後の編集流れ：
1. `output.xlsx` をExcelで開く
2. 各シートを編集
3. 保存

**注意**: 再度生成すると上書きされます。必要に応じてファイル名を変更してください。

---

## 困ったときは

### エラーメッセージが出た

1. **JSON形式エラー**
   - JSONをオンラインバリデーター（jsonlint.com）で確認
   - ダブルクォーテーション、カンマの確認

2. **ファイルが見つからない**
   - パスが正しいか確認
   - 相対パスではなく絶対パスを使用

3. **生成はできたが警告がある**
   ```bash
   python scripts/validate_spec.py output.xlsx | grep WARNING
   ```
   - WARNING は修正が必須ではない
   - ERROR のみ修正が必要

### もっと詳しく知りたい

詳細なドキュメント：
- **TEMPLATE_GENERATOR_GUIDE.md** - 詳細マニュアル
- **IMPLEMENTATION_SUMMARY.md** - 技術詳細
- **SKILL.md** - 設計書全体について
- **samples/comprehensive_sample.json** - 完全なサンプル設定

---

## 次のステップ

✓ JSONファイルで基本設定
↓
✓ generate_from_template.py で生成
↓
✓ Excelで詳細な説明文を追加
↓
✓ validate_spec.py で品質チェック
↓
✓ 完了！

---

**作成**: 2026-02-25
**対応バージョン**: Python 3.8+、openpyxl 3.0+
