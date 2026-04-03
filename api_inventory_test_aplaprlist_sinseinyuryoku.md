# API Inventory

判定规则：
- `否`：在前端源码中检索到调用证据。
- `是(疑似)`：当前前端源码中未检索到调用证据。
- `判定不可`：API 路径不是可解析的字面量（例如常量表达式）。

| 分类 | 功能描述 | API路径 | HTTP方法 | 废弃 |
|---|---|---|---|---|
| components | 承認処理 | `/api/sinseinyuryoku/approval` | POST | 否 |
| components | 申請を削除する | `/api/sinseinyuryoku/del/temp` | POST | 否 |
| components | 申請詳細情報を取得する | `/api/sinseinyuryoku/detail/show` | POST | 否 |
| components | 次承認者リストを取得する | `/api/sinseinyuryoku/get/approvers` | POST | 否 |
| components | 申請書日付コンポーネントプロジェクト形態取得 | `/api/sinseinyuryoku/get/itemStyleJson` | POST | 否 |
| components | 申請日変更時の就業月次集計範囲を取得する | `/api/sinseinyuryoku/get/kinmuMonthlyRange` | POST | 否 |
| components | 社員申請を新規作成する | `/api/sinseinyuryoku/save/{execType}` | POST | 否 |
| components | 社員申請を一括更新する | `/api/sinseinyuryoku/upd/{execType}` | POST | 否 |
| syainkanri | 申請を一括削除する | `/api/aplAprList/detail/delete` | POST | 否 |
| syainkanri | 参照項目値を取得する | `/api/aplAprList/detail/referenceValues` | POST | 否 |
| syainkanri | 参照項目値を日付一覧で取得する | `/api/aplAprList/detail/referenceValuesByDates` | POST | 否 |
| syainkanri | 申請情報を取得する | `/api/aplAprList/detail/show` | POST | 否 |
| syainkanri | 申請承認履歴を取得する | `/api/aplAprList/get/approvalHistory` | POST | 是(疑似) |
| syainkanri | 承認活性状態をチェックする | `/api/aplAprList/get/approvalStatus` | POST | 否 |
| syainkanri | 申請のカラム設定を取得する | `/api/aplAprList/get/collist` | POST | 是(疑似) |
| syainkanri | 可視代理申請者の取得 | `/api/aplAprList/get/proxyApplicants` | POST | 否 |
| syainkanri | 社員申請詳細情報を取得する | `/api/aplAprList/get/sinseiDetail` | POST | 否 |
| syainkanri | 社員情報を取得する | `/api/aplAprList/get/syainInfo` | POST | 是(疑似) |
| syainkanri | 有効の申請を取得する | `/api/aplAprList/get/temp` | POST | 否 |
| syainkanri | 申請機能権限情報を取得する | `/api/aplAprList/kinoAuth` | POST | 否 |
| syainkanri | 申請一覧情報を取得する | `/api/aplAprList/show` | POST | 否 |
| syainkanri | 申請ツリーの設定画面は名前を取得する | `/api/aplAprList/sideTree/queryName` | POST | 否 |
| syainkanri | サイドメニューの検索を行う | `/api/aplAprList/sideTree/search/{id}` | POST | 是(疑似) |
| syainkanri | 申請ツリー情報を取得する | `/api/aplAprList/sideTree/show/{id}` | POST | 否 |
| syainkanri | 社員範囲変更（1:承認待ち, 2:承認対象） | `/api/aplAprList/syainhani` | POST | 否 |
| syainkanri | 一括承認系操作の事前検証を行う | `/api/aplAprList/validate/approvalAction` | POST | 否 |
