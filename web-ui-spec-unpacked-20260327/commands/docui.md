---
description: socia2026 の指定範囲コードから UI設計書（Excel）を生成する
allowed-tools: Read, Write, Bash
argument-hint: [ui_config.json | 機能名 | ファイルパス | API URL]
---

**出力フォルダの設定:**
このコマンドは `${COWORK_OUTPUT_DIR}` プレースホルダーを使用しています。実行時にユーザーのワークスペース（例：`/mnt/coWork/`）に置き換えてください。

Socia2026 向けの UI設計書（Excel形式・6シート構成）を生成する。

このコマンドは **コード優先自動推断** を原則とする。ユーザーへの質問は、scope が不足している場合か、コード証拠が衝突している場合に限る。

## 固定対象

- front root: `E:/WorkSpace/socia2026/front/front`
- back root: `E:/WorkSpace/socia2026/back/back`
- front repo name: `socia2026`
- back repo name: `back`

## 最重要ルール

- **全仓搜索禁止**。ユーザーが指定した scope だけを対象にする。
- scope は以下のいずれか 1 つ以上を必須とする。
  - 機能名
  - ファイルパス
  - API URL
- 機能名・ファイルパス・API URL が複数ある場合も、**ユーザーが明示した範囲だけ**を扱う。
- scope が曖昧なまま UI 要素の詳細ヒアリングに進まない。
- まず `${CLAUDE_PLUGIN_ROOT}/configs/project_config.json` を読む。
- 次に `${CLAUDE_PLUGIN_ROOT}/skills/web-ui-spec/SKILL.md` を読み、Excel 記述ルールを把握する。

## 引数の解釈

- **JSONファイルパスが指定された場合**
  - その JSON を設定として直接使い Excel を生成する。
  - JSON 構造は `${CLAUDE_PLUGIN_ROOT}/skills/web-ui-spec/samples/sample_config.json` を参照する。
- **それ以外**
  - scope-first モードで進める。

## Scope-first モード

ユーザーへの質問は **一度に 1〜2 項目ずつ** 行う。まとめて聞かない。

### Q1. scope の確定

未確定の項目だけを聞く。最低でも次のいずれか 1 つを確定する。

```text
以下のどれで範囲を確定しますか。
・機能名
・対象ファイルパス
・API URL
複数指定してもよいです。
```

### Q2. 足りない情報だけ確認

scope がまだ曖昧なら追加で確認する。

```text
この設計書で含める範囲を狭めたいです。
・front 側の対象ファイル
・back 側の対象ファイル
・対象 API URL
のうち、わかるものを教えてください。
```

### Q3. コード分析の実行

scope が確定したら、必ず先にコード分析を実行する。

```bash
python ${CLAUDE_PLUGIN_ROOT}/scripts/analyze_code.py \
  --engine hybrid \
  --project E:/WorkSpace/socia2026 \
  --front-root E:/WorkSpace/socia2026/front/front \
  --back-root E:/WorkSpace/socia2026/back/back \
  --front-repo-name socia2026 \
  --back-repo-name back \
  --scope-feature "<機能名>" \
  --scope-url "<API URL>" \
  --scope-files "<frontまたはbackの対象ファイル>" \
  --output /tmp/ui_analysis_<timestamp>.json
```

### Q4. 分析結果の確認

分析後は、コードから見つかった front/back ファイルと API の範囲を短く要約する。以下の場合だけ質問してよい。

- front 側候補が 0 件
- back 側候補が 0 件
- scope 外の候補ばかりで確証がない
- 同名機能が複数あり競合している
- 画面 ID や画面種別がコードから決め切れない

質問例:

```text
scope 内で候補を絞り切れませんでした。
対象をこのどちらに寄せますか。
・<候補Aのファイル/URL>
・<候補Bのファイル/URL>
```

### Q5. JSON の自動組み立て

確認が取れたら、コード証拠を優先して設定 JSON を自動生成する。`analysis_result.json` をそのまま人手で編集しない。必ず以下のスクリプトで config を組み立てる。

```bash
python ${CLAUDE_PLUGIN_ROOT}/scripts/build_ui_config_from_analysis.py \
  /tmp/ui_analysis_<timestamp>.json \
  -p ${CLAUDE_PLUGIN_ROOT}/configs/project_config.json \
  -o /tmp/ui_config_<timestamp>.json \
  --function-name "<必要なら上書きする機能名>" \
  --function-id "<必要なら上書きする機能ID>" \
  --screen-name "<必要なら上書きする画面名>"
```

生成された `/tmp/ui_config_<timestamp>.json` を確認対象とし、以下を原則とする。

- `cover.function_name`: ユーザー指定の機能名。未指定ならコード上の機能名候補を採用
- `cover.function_id`: API URL またはコード上の命名から推定
- `overview` / `screens` / `processing`: `ui_analysis_<timestamp>.json` の証拠から組み立てる
- UI要素、API、表示制御、エラー定義はコードに出てくるものを優先する
- コード証拠が足りない項目だけをユーザーに確認する

### Q6. 生成前の最終確認

生成前に以下の形式で短く確認する。

```text
以下の内容で UI設計書を生成します。
・scope: <機能名 / ファイル / URL>
・front 対象: <件数>
・back 対象: <件数>
・推定 API: <件数>
・未確定事項: <あれば列挙>
よろしければ「はい」と入力してください。
```

### Q7. Excel 生成

確認が取れたら JSON を保存して Excel を生成する。

```bash
python ${CLAUDE_PLUGIN_ROOT}/scripts/generate_from_template.py /tmp/ui_config_<timestamp>.json \
  -p ${CLAUDE_PLUGIN_ROOT}/configs/project_config.json \
  -o ${COWORK_OUTPUT_DIR}<機能名>_UI設計書.xlsx
```

## 出力時のルール

- 出力先はユーザーが見つけやすい絶対パスにする。
- 生成後は必ず **実際の絶対パス** を提示する。
- どの front/back ファイルを証拠として使ったかを短く添える。
