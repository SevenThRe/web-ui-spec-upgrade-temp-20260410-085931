# API Inventory

判定规则：
- `否`：在 `E:\WorkSpace\socia2026\front\front\src` 中检索到前端调用证据。
- `是(疑似)`：当前前端源码中未检索到调用证据，不等于 100% 已废弃，仍可能被批处理、测试代码、外部系统或预留功能使用。

## 外部导入

| 功能描述 | API路径 | 是否已废弃(无人访问调用) |
|---|---|---|
| 外部导入初期显示 | `/api/gaiBuDataTorikomi/show` | 否 |
| 组织图模式显示 | `/api/gaiBuDataTorikomi/soshikizu/show` | 否 |
| 模板下载 | `/api/gaiBuDataTorikomi/template/download` | 否 |
| 取込条件列表 | `/api/gaiBuDataTorikomi/config/show` | 否 |
| 取込条件详情 | `/api/gaiBuDataTorikomi/config/load` | 否 |
| 取込条件保存 | `/api/gaiBuDataTorikomi/config/save` | 否 |
| 取込项目列表 | `/api/gaiBuDataTorikomi/itemList/show` | 否 |
| 主键项取得 | `/api/gaiBuDataTorikomi/keyItems` | 否 |
| 自动分配 | `/api/gaiBuDataTorikomi/autoAssign` | 否 |
| 申请设定预检 | `/api/gaiBuDataTorikomi/applicationConfig` | 否 |
| 错误检查 | `/api/gaiBuDataTorikomi/errorCheck` | 否 |
| 开始导入 | `/api/gaiBuDataTorikomi/startTorikomi` | 否 |
| 导入进度轮询 | `/api/gaiBuDataTorikomi/progress` | 否 |
| 取消导入 | `/api/gaiBuDataTorikomi/cancelTorikomi` | 否 |
| 导入结果取得 | `/api/gaiBuDataTorikomi/result` | 否 |
| 截止期间候选 | `/api/gaiBuDataTorikomi/shimePeriods` | 否 |
| 云文件操作 | `/api/gaiBuDataTorikomi/cloudfile/action` | 否 |
| 本地文件预览 | `/api/gaiBuDataTorikomi/localfile/preview` | 是(疑似) |
| 云文件预览 | `/api/gaiBuDataTorikomi/cloudfile/preview` | 否 |
| 云文件下载 | `/api/gaiBuDataTorikomi/cloudfile/fetch` | 否 |

## 申请相关

| 功能描述 | API路径 | 是否已废弃(无人访问调用) |
|---|---|---|
| 承认列表权限取得 | `/api/aplAprList/kinoAuth` | 否 |
| 申请一览取得 | `/api/aplAprList/show` | 否 |
| 申请详情取得 | `/api/aplAprList/detail/show` | 否 |
| 参照项值取得 | `/api/aplAprList/detail/referenceValues` | 否 |
| 按日期取得参照项值 | `/api/aplAprList/detail/referenceValuesByDates` | 否 |
| 侧边树显示 | `/api/aplAprList/sideTree/show/{id}` | 否 |
| 侧边树姓名查询 | `/api/aplAprList/sideTree/queryName` | 否 |
| 侧边树搜索 | `/api/aplAprList/sideTree/search/{id}` | 是(疑似) |
| 有效申请模板取得 | `/api/aplAprList/get/temp` | 否 |
| 代理申请者取得 | `/api/aplAprList/get/proxyApplicants` | 否 |
| 列设置取得 | `/api/aplAprList/get/collist` | 否 |
| 承认状态检查 | `/api/aplAprList/get/approvalStatus` | 否 |
| 一括承认前校验 | `/api/aplAprList/validate/approvalAction` | 否 |
| 一括删除申请 | `/api/aplAprList/del/temps` | 否 |
| 社员信息取得 | `/api/aplAprList/get/syainInfo` | 是(疑似) |
| 承认履历取得 | `/api/aplAprList/get/approvalHistory` | 是(疑似) |
| 申请详情元数据取得 | `/api/aplAprList/get/sinseiDetail` | 否 |
| 社员范围切换 | `/api/aplAprList/syainhani` | 否 |
| 申请输入样式JSON | `/api/sinseinyuryoku/get/itemStyleJson` | 否 |
| 下一承认者取得 | `/api/sinseinyuryoku/get/approvers` | 否 |
| 勤务月次范围取得 | `/api/sinseinyuryoku/get/kinmuMonthlyRange` | 否 |
| 申请描述取得 | `/api/sinseinyuryoku/desc/show` | 否 |
| 新规申请保存 | `/api/sinseinyuryoku/save/{execType}` | 否 |
| 申请更新 | `/api/sinseinyuryoku/upd/{execType}` | 否 |
| 临时申请删除 | `/api/sinseinyuryoku/del/temp` | 否 |
| 承认处理执行 | `/api/sinseinyuryoku/approval` | 否 |
| 显示切换期间列表 | `/api/sinseisyugyolinked/periodList` | 否 |
| 月次执行状态图标 | `/api/sinseisyugyolinked/monthlyExec` | 否 |
| 日次执行状态图标 | `/api/sinseisyugyolinked/dailyExec` | 是(疑似) |
| 月次执行履历图标 | `/api/sinseisyugyolinked/monthlyExec/history` | 否 |
| 日次执行履历图标 | `/api/sinseisyugyolinked/dailyExec/history` | 否 |
| 月次自动确认为前确认 | `/api/sinseisyugyolinked/monthlyAutoConfirm` | 否 |
| 月次确认承认执行 | `/api/sinseisyugyolinked/monthlyConfirmApproval` | 是(疑似) |
| 日次自动确认为前确认 | `/api/sinseisyugyolinked/dailyAutoConfirm` | 否 |
| 日次确认承认执行 | `/api/sinseisyugyolinked/dailyConfirmApproval` | 是(疑似) |
| 日次/月次申请组取得 | `/api/sinseisyugyolinked/applicationGroup` | 否 |
| 社保申请处理一览 | `/api/syaho/applicationProcessing/listShow` | 否 |
| 社保申请执行 | `/api/syaho/applicationProcessing/applicationExecute` | 否 |
| 社保申请取消 | `/api/syaho/applicationProcessing/applicationStatus/cancel` | 否 |
| 社保申请初期显示 | `/api/syaho/applicationProcessing/initialShow` | 否 |
| 社保申请状态初期显示 | `/api/syaho/applicationProcessing/applicationStatus/initialShow` | 否 |
| 社保申请认证 | `/api/syaho/applicationProcessing/applicationCertification` | 否 |
