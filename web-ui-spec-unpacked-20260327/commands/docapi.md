---
description: API設計書（Excel）を生成する。ディレクトリ指定で並列バッチ処理。
allowed-tools: Read, Write, Bash, Task
argument-hint: [api_config.json | /path/to/dir/]
---

**出力フォルダの設定:**
このコマンドは `${COWORK_OUTPUT_DIR}` プレースホルダーを使用しています。実行時にユーザーのワークスペース（例：`/mnt/coWork/`）に置き換えてください。

API設計書（Excel形式・7シート構成）を生成する。

## 引数の解釈

引数の種類によって3つのモードで動作する：

| 引数の形式 | 動作モード |
|-----------|-----------|
| **ディレクトリパス**（例: `kaisyasettei/`） | **バッチモード** — ディレクトリ内の全APIを並列処理 |
| **JSONファイルパス**（例: `showCompany.json`） | **単体モード** — 1件を直接生成 |
| **引数なし** | **ヒアリングモード** — 質問に答えてJSONを自動生成してから1件生成 |

---

## バッチモード（ディレクトリが指定された場合）★チームモード

**引数がディレクトリパスのとき**このモードを実行する。

### Phase 1: スキャン（スキャンエージェント）

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/batch_api_spec.py scan <ディレクトリパス> \
  --output-dir ${COWORK_OUTPUT_DIR}<ディレクトリ名>/
```

スキャン結果のJSONを `/tmp/batch_scan_<timestamp>.json` に保存する。

スキャン結果を確認してユーザーに報告する：
```
kaisyasettei/ に X 件のAPI設定ファイルを検出しました：
  1. showCompany.json       → 会社設定取得
  2. updateCompany.json     → 会社設定更新
  3. getHolidayList.json    → 休日一覧取得
  ...（スキップされたファイルがあれば）
  ⚠ other.json  → スキップ（api_name/api_idなし）

このまま全件生成しますか？
```

ユーザーが確認したら Phase 2 に進む。

### Phase 2: 並列ワーカー起動

スキャン結果の `tasks` 配列を読み込み、**全タスクを同時に Task として起動する**（1メッセージで全 Task を並列実行すること）。

各 Task のプロンプトは以下のテンプレートを使う：

```
以下のAPI設計書を生成してください。

PLUGIN_ROOT: ${CLAUDE_PLUGIN_ROOT}
CONFIG_PATH: <tasks[i].config_path>
OUTPUT_PATH: <tasks[i].output_path>

手順:
1. CONFIG_PATH の JSON を読み込む
2. python3 ${CLAUDE_PLUGIN_ROOT}/scripts/generate_api_spec.py <CONFIG_PATH> \
     -p ${CLAUDE_PLUGIN_ROOT}/configs/project_config.json \
     -o <OUTPUT_PATH>
   を実行する
3. 成功なら以下の形式で1行だけ出力する：
   OK: <OUTPUT_PATH> [api_name: <API名>, api_id: <APIID>]
   失敗なら：
   ERROR: generation failed: <CONFIG_PATH> — <エラーメッセージ1行>
```

各 Task は `subagent_type: "Bash"` で起動する。

全 Task の結果（各 Taskの最終出力行）を収集して `/tmp/batch_results_<timestamp>.txt` に保存する（1行=1結果）。

### Phase 3: サマリー報告

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/batch_api_spec.py summary /tmp/batch_results_<timestamp>.txt
```

結果をユーザーにわかりやすく報告する：

```
✅ API設計書バッチ生成が完了しました
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
成功: X 件 / 全 X 件

✓ kaisyasettei_showCompany_API設計書.xlsx
✓ kaisyasettei_updateCompany_API設計書.xlsx
✓ kaisyasettei_getHolidayList_API設計書.xlsx
...

❌ エラー: X 件
✗ brokenConfig.json — JSONパースエラー

出力フォルダ: [フォルダを開く](computer://${COWORK_OUTPUT_DIR}kaisyasettei/)
```

成功したファイルは個別に `computer://` リンクを付けずに、フォルダリンク1つで提示する（ファイル数が多い場合）。
5件以下の場合は各ファイルを個別リンクで提示する。

---

## 単体モード（JSONファイルが指定された場合）

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/generate_api_spec.py <CONFIG_PATH> \
  -p ${CLAUDE_PLUGIN_ROOT}/configs/project_config.json \
  -o ${COWORK_OUTPUT_DIR}<ファイル名>_API設計書.xlsx
```

生成成功後は `computer://` リンクでファイルを提示する。

---

## ヒアリングモード（引数なしの場合）

まず `${CLAUDE_PLUGIN_ROOT}/configs/project_config.json` を読んでデフォルト値を把握する。
ユーザーへの質問は**一度に1〜2項目ずつ**行う。

### 質問フロー

**Q1. API基本情報**
```
以下を教えてください：
・API名（日本語）　例：「承認申請一覧取得」
・APIID　　　　　　例：「api/aplAprList/show」
・HTTPメソッド　　　GET / POST / PUT / DELETE
・エンドポイントURL（わからなければスキップ可）
```

**Q2. リクエストパラメーター**
```
リクエストに渡すパラメーターを教えてください。
形式：パラメーター名 / 型（String・Integer等）/ 必須○任意△ / 説明
例：「syainId / String / ○ / 対象社員のID」
複数ある場合は行を分けて。なければ「なし」と入力。
```

**Q3. レスポンスパラメーター**
```
APIが返すデータ項目を教えてください。
形式：項目名 / 型 / 必須○任意△ / 説明
例：「aplList / Array / ○ / 申請一覧データ」
入れ子は「aplList[].aplId / String / ○ / 申請ID」のように表現してください。
```

**Q4. 処理の流れ**
```
このAPIが行う処理を簡単に教えてください。
例：「①リクエストの社員IDでDBを検索 → ②権限チェック → ③申請一覧を取得してレスポンス返却」
```

**Q5. 作成者・日付**（project_config にデフォルト値があればスキップ）

### ヒアリング後の処理

ヒアリング内容から以下の構造でJSONを生成して `/tmp/api_config_<timestamp>.json` に保存し、確認後に単体モードと同様に生成する：

```json
{
  "cover": {
    "api_name": "<Q1>",
    "api_id": "<Q1>",
    "company": "<project_configの値>",
    "project": "<project_configの値>",
    "system": "<project_configの値>",
    "author": "<Q5、なければproject_configの値>",
    "create_date": "<今日の日付>",
    "update_date": "<今日の日付>"
  },
  "api_info": {
    "method": "<Q1>",
    "url": "<Q1>",
    "description": "<Q4の1行要約>"
  },
  "request_params": [
    {
      "item_name": "<パラメーター名>",
      "required": "<○または△>",
      "data_type": "<型>",
      "data_length": "-",
      "description": "<説明>",
      "example": "",
      "depth": 0
    }
  ],
  "response_params": [
    {
      "item_name": "<項目名>",
      "required": "<○または△>",
      "data_type": "<型>",
      "data_length": "-",
      "description": "<説明>",
      "example": "",
      "depth": 0
    }
  ],
  "overview": {
    "summary": "<Q4の処理概要>",
    "flow_steps": [
      {"label": "開始", "type": "terminal"},
      {"label": "<処理ステップ1>", "type": "process"},
      {"label": "<処理ステップ2>", "type": "process"},
      {"label": "終了", "type": "terminal"}
    ]
  },
  "sequence": {
    "client_component": "画面",
    "steps": [
      {"type": "frontend", "trigger": "初期表示", "url": "<URL>", "params": []},
      {"type": "backend", "description": "<主要処理>", "db_op": "SELECT", "db_table": ""},
      {"type": "response", "status": "HTTPステータスコード:200", "description": "レスポンス返却", "params": []}
    ]
  },
  "processing_detail": {
    "steps": [
      {
        "number": "1",
        "title": "<処理ステップ1>",
        "content": [{"type": "text", "text": "<詳細説明>"}]
      }
    ]
  }
}
```

入れ子パラメーター（例: `aplList[].aplId`）は `depth: 1` として親の直後に配置する。
