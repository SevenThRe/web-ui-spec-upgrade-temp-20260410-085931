# API Inventory

校正备注（2026-04-03）：
- `/api/aplAprList/get/collist` 在前端 `syonincolumnsetting.vue` 中通过字符串拼接实际调用，原“是(疑似)”为误报。
- `/api/aplAprList/get/approvalHistory`、`/api/aplAprList/get/syainInfo`、`/api/aplAprList/sideTree/search/{id}` 已结合前端零调用证据确认废弃，并已在后端删除。
- `/api/aplAprList/get/temp` 已改名为 `/api/aplAprList/get/application`，不是废弃。
- `/api/aplAprList/del/temps` 已改名为 `/api/aplAprList/detail/delete`，不是废弃。
- `/api/sinseinyuryoku/desc/show` 已改名为 `/api/sinseinyuryoku/detail/show`，不是废弃。
- `/api/sinseinyuryoku/del/temp` 已改名为 `/api/sinseinyuryoku/detail/delete`，不是废弃。

| 分类 | 功能描述 | API路径 | HTTP方法 | 废弃 |
|---|---|---|---|---|
| aplaprlist | 申請を一括削除する | `/api/aplAprList/detail/delete` | POST | 否（2026-04-03 由 `/api/aplAprList/del/temps` 改名） |
| aplaprlist | 参照項目値を取得する | `/api/aplAprList/detail/referenceValues` | POST | 否 |
| aplaprlist | 参照項目値を日付一覧で取得する | `/api/aplAprList/detail/referenceValuesByDates` | POST | 否 |
| aplaprlist | 申請情報を取得する | `/api/aplAprList/detail/show` | POST | 否 |
| aplaprlist | 申請承認履歴を取得する | `/api/aplAprList/get/approvalHistory` | POST | 是（已删除） |
| aplaprlist | 承認活性状態をチェックする | `/api/aplAprList/get/approvalStatus` | POST | 否 |
| aplaprlist | 申請のカラム設定を取得する | `/api/aplAprList/get/collist` | POST | 否 |
| aplaprlist | 可視代理申請者の取得 | `/api/aplAprList/get/proxyApplicants` | POST | 否 |
| aplaprlist | 社員申請詳細情報を取得する | `/api/aplAprList/get/sinseiDetail` | POST | 否 |
| aplaprlist | 社員情報を取得する | `/api/aplAprList/get/syainInfo` | POST | 是（已删除） |
| aplaprlist | 有効の申請を取得する | `/api/aplAprList/get/application` | POST | 否（2026-04-03 由 `/api/aplAprList/get/temp` 改名） |
| aplaprlist | 申請機能権限情報を取得する | `/api/aplAprList/kinoAuth` | POST | 否 |
| aplaprlist | 申請一覧情報を取得する | `/api/aplAprList/show` | POST | 否 |
| aplaprlist | 申請ツリーの設定画面は名前を取得する | `/api/aplAprList/sideTree/queryName` | POST | 否 |
| aplaprlist | サイドメニューの検索を行う | `/api/aplAprList/sideTree/search/{id}` | POST | 是（已删除） |
| aplaprlist | 申請ツリー情報を取得する | `/api/aplAprList/sideTree/show/{id}` | POST | 否 |
| aplaprlist | 社員範囲変更（1:承認待ち, 2:承認対象） | `/api/aplAprList/syainhani` | POST | 否 |
| aplaprlist | 一括承認系操作の事前検証を行う | `/api/aplAprList/validate/approvalAction` | POST | 否 |
| sinseinyuryoku | 承認処理 | `/api/sinseinyuryoku/approval` | POST | 否 |
| sinseinyuryoku | 申請を削除する | `/api/sinseinyuryoku/detail/delete` | POST | 否（2026-04-03 由 `/api/sinseinyuryoku/del/temp` 改名） |
| sinseinyuryoku | 申請詳細情報を取得する | `/api/sinseinyuryoku/detail/show` | POST | 否（2026-04-03 由 `/api/sinseinyuryoku/desc/show` 改名） |
| sinseinyuryoku | 次承認者リストを取得する | `/api/sinseinyuryoku/get/approvers` | POST | 否 |
| sinseinyuryoku | 申請書日付コンポーネントプロジェクト形態取得 | `/api/sinseinyuryoku/get/itemStyleJson` | POST | 否 |
| sinseinyuryoku | 申請日変更時の就業月次集計範囲を取得する | `/api/sinseinyuryoku/get/kinmuMonthlyRange` | POST | 否 |
| sinseinyuryoku | 社員申請を新規作成する | `/api/sinseinyuryoku/save/{execType}` | POST | 否 |
| sinseinyuryoku | 社員申請を一括更新する | `/api/sinseinyuryoku/upd/{execType}` | POST | 否 |
