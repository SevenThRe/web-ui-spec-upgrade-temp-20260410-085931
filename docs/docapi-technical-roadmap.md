# DocAPI 技术路线图与底层实现总览

本文面向“现在这个仓库里实际运行的 DocAPI”，不是抽象愿景图。目标是让你在一次阅读内看清三件事：

1. `docapi` 这个项目现在到底是什么
2. 它从输入到 `.xlsx` 产物的底层执行链路是什么
3. 当前技术路线已经走到哪一层，下一层该往哪里演进

---

## 1. 一句话先看懂

DocAPI 不是单一脚本，而是一个“以产物目录为中心”的文档生成系统：

- 外部有两套操作面：`CLI` 与 `Portal`
- 内部只有一套核心生成链路：扫描 -> 分析 -> 构建 `api_config` -> 导出 Excel -> 校验/门禁
- 所有阶段都围绕一个 `run_dir` 持久化，后续 review、repair、gate、baseline、feedback 都基于同一批运行产物继续工作

这也是为什么仓库把它定义成 canonical product source，而不是“几个散落脚本”。

---

## 2. 当前产品拓扑

### 2.1 用户可见的两层入口

- `docapi` CLI
- `docapi server` Portal

两者共用同一套后端生成逻辑，不能各跑各的。仓库 README 已明确这一点。

### 2.2 当前代码分层

可以把项目拆成 6 层：

1. 入口层
   - `scripts/docapi_cli.py`
   - `scripts/docapi_portal.py`
2. 编排层
   - `scripts/docapi_service_layer.py`
3. 扫描 / 分析层
   - `scripts/extract_api_inventory.py`
   - `scripts/analyze_code.py`
4. 配置构建层
   - `scripts/build_api_config_from_analysis.py`
   - `scripts/api_quality_gate.py`
5. Excel 导出与校验层
   - `scripts/generate_api_spec.py`
   - `scripts/export_api_spec.py`
   - `scripts/validate_api_workbook.py`
6. 运行闭环层
   - `scripts/api_gate.py`
   - `scripts/review_api_run.py`
   - `scripts/repair_api_run.py`
   - baseline / learning / feedback / batch 相关模块

底层思想很统一：不要直接在 Excel 上“手工修”，而是先把中间事实沉淀成 JSON，再由生成器渲染，再由校验和 gate 反向验证。

---

## 3. 最核心的运行主线

### 3.1 CLI 主线

```mermaid
flowchart LR
    A["docapi run / generate"] --> B["scan: extract_api_inventory"]
    B --> C["analysis: analyze_code"]
    C --> D["draft: build_api_config_from_analysis"]
    D --> E["quality gate: api_quality_gate"]
    E --> F["export: generate_api_spec / export_api_spec"]
    F --> G["validate: validate_api_workbook"]
    G --> H["manifest + run artifacts"]
    H --> I["approve / postcheck / review / repair / accepted-compare"]
```

### 3.2 Portal 主线

```mermaid
flowchart LR
    A["Portal API create task"] --> B["PortalStore(SQLite) enqueue"]
    B --> C["PortalRuntime worker"]
    C --> D["scan task -> discover_scan_candidates"]
    D --> E["generate task -> run_generate_pipeline"]
    E --> F["artifacts persisted"]
    F --> G["download / review / repair / feedback"]
```

### 3.3 一个关键事实

Portal 并没有偷偷实现第二套生成器。它只是把“任务入队 + 状态展示 + 文件下载”包在前面，真正的生成仍然落回：

- `discover_scan_candidates()`
- `run_generate_pipeline()`

也就是说：

- CLI 是“同步命令式入口”
- Portal 是“异步任务式入口”
- Service Layer 才是实际业务编排核心

---

## 4. 底层实现逻辑，按阶段拆开看

## 4.1 阶段 0：目标归一化

入口先把用户输入归一化成三种目标模式之一：

- `api`
- `package`
- `path`

对应逻辑在 `scripts/docapi_cli.py`：

- `resolve_target_spec()`
- `infer_target_mode()`

这么做的意义是：后续所有阶段不再关心“用户到底是输了一条 URL、一个 Java 包名，还是一个文件路径”，只关心标准化后的 target。

---

## 4.2 阶段 1：Scan，找出候选 API

这一阶段的目标不是生成文档，而是先解决“我要生成哪个接口”。

核心模块：

- `scripts/extract_api_inventory.py`
- `scripts.docapi_service_layer.discover_scan_candidates()`

它做的事情是：

1. 从 Spring Boot Controller 扫接口库存
2. 拼出 class-level + method-level mapping
3. 尝试结合前端调用证据判断接口使用情况
4. 根据输入 target 找到候选接口列表
5. 生成 `scan.json`

这里的设计非常重要：DocAPI 不是“拿到一个 Controller 就立刻生成 Excel”，而是先做候选确认。这样可以避免在动态路由、多候选路径、模糊 package 输入时直接误生成。

---

## 4.3 阶段 2：Analysis，抽取代码事实

这一阶段是整个系统的“证据层”。

核心模块：

- `scripts/analyze_code.py`
- `scripts.docapi_service_layer.run_analysis_for_candidate()`

它会围绕选中的 API 去追踪：

- 对应 Controller
- 关联 Service
- 可能的 Mapper / MyBatis XML
- 前端调用组件 / composable / service
- 参数来源与响应字段线索
- 可提供给 LLM 或规则层的上下文文件

最终沉淀成 `analysis.json`。

这个文件不是最终交付物，但它是后续一切生成与校验的事实基底。可以把它理解成：

- `scan.json` 解决“选哪个接口”
- `analysis.json` 解决“这个接口在代码里到底干了什么”

---

## 4.4 阶段 3：Draft，构建确定性的 `api_config.json`

这一阶段是系统的“模型转换层”。

核心模块：

- `scripts/build_api_config_from_analysis.py`
- `scripts/api_config_profiles*.py`
- `scripts/api_quality_gate.py`

核心动作是把 `analysis.json` 转成一个稳定的中间配置：

- `cover`
- `api_info`
- `request_params`
- `response_params`
- `sequence`
- `processing_detail`

这一步的本质是：

- 从“代码事实”转成“文档结构”
- 把未来 Excel 渲染需要的字段全部前置确定

这也是项目“确定性”的关键。Excel 不是直接从代码生成，而是先进入 `api_config.json` 这个中间契约层。

这样带来的好处：

- 渲染器可以独立演进
- gate 可以校验配置质量
- repair 可以尽量在配置层修，而不是直接改 Excel
- Portal、CLI、Batch 都能共用这一层

---

## 4.5 阶段 4：Quality Gate，先卡配置再导出

在导出 Excel 之前，DocAPI 先对 `api_config.json` 做质量判定。

核心模块：

- `scripts/api_quality_gate.py`

质量模式支持：

- `off`
- `report`
- `strict`

也就是说，项目不是“先生成再看运气”，而是：

1. 先验证中间结构
2. 再决定是继续、提示 review、还是在严格模式下阻断

这说明当前系统的设计重点已经从“能生成”升级到“能稳定交付”。

---

## 4.6 阶段 5：Provider 只做建议，不改确定性结果

项目支持 `ollama` / `openai` provider，但当前设计非常克制。

在 `scripts/docapi_service_layer.py` 和 `scripts/docapi_cli.py` 里，provider 的定位是：

- 生成 advisory suggestion
- 记录 prompt / response / decision / audit
- 默认不直接修改 `api_config.json`

也就是说：

- LLM 被接入了
- 但它不是主导生成链路
- 它目前属于“审阅建议层”，不是“事实来源层”

这是一个非常明确的架构取舍：项目当前优先保留 deterministic pipeline，而不是把产物质量完全交给模型漂移。

---

## 4.7 阶段 6：Export，把 `api_config` 渲染成 Excel

核心模块：

- `scripts/export_api_spec.py`
- `scripts/generate_api_spec.py`

这里实际完成两件事：

1. 读取模板与项目配置
2. 用 `ApiSpecGenerator` 把结构化配置写入标准日文 Excel 设计书

`generate_api_spec.py` 本质上是一个大而明确的“渲染器”：

- 它不负责找代码
- 不负责推理业务
- 主要负责把既定 config 写到固定 sheet 结构里

这也说明项目在实现上已经形成明显分层：

- 分析层负责“知道写什么”
- 渲染层负责“知道写到哪里”

---

## 4.8 阶段 7：Workbook Validation，反向检查交付物

核心模块：

- `scripts/validate_api_workbook.py`

它检查的不是“代码逻辑对不对”，而是“最终 Excel 是否满足交付形态与关键信号”。

例如：

- 必需 sheet 是否存在
- 请求 / 响应参数 sheet 布局是否齐
- `処理詳細` 是否真的有足够内容
- 如果 analysis 里有 SQL 证据，文档里是否体现了 DB / SQL 信息

所以这一层是“交付物质量回查”，而不是“源码分析”。

---

## 4.9 阶段 8：Manifest，把一次运行变成可追踪对象

`run_generate_pipeline()` 每次都会生成一个 `run_dir`，并在里面落一套标准产物。

典型核心文件包括：

- `scan.json`
- `analysis.json`
- `api_config.json`
- `quality_report.json`
- `api_spec.xlsx`
- `workbook_validation.json`
- `export.json`
- `manifest.json`
- `pipeline_log.jsonl`

这就是 DocAPI 的真正“底层数据库模型”之一：虽然不是 SQL 表，但 run artifact 目录本身就是工作流真相。

很多后续能力都建立在它之上：

- `docapi runs`
- `docapi gate`
- `review`
- `repair`
- `accepted-compare`
- feedback work items

---

## 5. Portal 为何能成立

Portal 的核心不是页面，而是一个本地任务系统。

## 5.1 Portal Runtime 结构

核心模块：

- `scripts/docapi_portal.py`
- `scripts/docapi_portal_store.py`

其中：

- `PortalStore` 使用 SQLite 持久化
- `PortalRuntime` 使用后台 worker 线程轮询任务
- 任务分两类：
  - `scan`
  - `generate`

数据库里至少维护三类数据：

- `tasks`
- `artifacts`
- `feedback`

这说明 Portal 不是把 CLI 输出“包个页面”，而是已经具备最基础的作业队列和工件索引能力。

## 5.2 Portal 的真实执行方式

Portal 接口只做三件事：

1. 接收用户请求并入队
2. worker 拉取任务并执行
3. 把结果与产物写回 store，供页面读取和下载

也因此 Portal 能支持：

- 扫描后选择 candidate
- 基于 scan task 启动 generate task
- 下载 `api_spec.xlsx`
- 查看 review / repair / validation / feedback

换句话说，Portal 已经不是“演示型页面”，它是“基于任务状态机的 operator surface”。

---

## 6. Gate / Review / Repair / Feedback 形成闭环

DocAPI 当前的技术路线不止停在“生成 Excel”，而是已经进入“生成后闭环治理”。

## 6.1 Gate

核心模块：

- `scripts/api_gate.py`

系统把 gate 拆成两条轴：

- Trust
- Quality

又拆成两个时点：

- approval
- postcheck

所以不是一个简单的 `pass/fail`，而是四份更细粒度的证据：

- `approval_trust.json`
- `approval_quality.json`
- `postcheck_trust.json`
- `postcheck_quality.json`

再汇总成 aggregate gate。

## 6.2 Review / Repair

核心模块：

- `scripts/review_api_run.py`
- `scripts/repair_api_run.py`

顺序是：

1. 先 review，产出 findings
2. 再 repair，尽量做确定性修复
3. 修复后重新做 workbook validation

这里体现出项目很重要的工程原则：

- repair 是 findings 的下游
- repair 不是隐藏在 generate 里的静默篡改

## 6.3 Accepted Baseline Comparison

系统还能把生成结果和历史认可 workbook 做比对：

- `accepted_comparison.json`
- `docapi accepted-compare`
- `docapi gate --accepted-baseline ...`

这意味着它已经进入“有历史回归基线”的阶段，而不是每次产出都孤立判断。

## 6.4 Feedback / Learning

当前反馈面已经存在，但主要是 CLI / file-based：

- feedback record
- classification output
- work item queue

说明项目已具备 learning loop，但 Portal 原生反馈入口还没有完全成为主入口。

---

## 7. 现在真正运行的底层逻辑

如果你只想记住“这个项目今天到底怎么跑”，记下面这一版就够了：

1. 用户从 CLI 或 Portal 指定一个目标
2. 系统先扫描 Controller/前端证据，找候选接口
3. 选中候选后，系统追踪 Controller -> Service -> Mapper/XML -> 前端调用痕迹
4. 系统把代码事实归一化成 `analysis.json`
5. 系统再把 `analysis.json` 转成稳定的 `api_config.json`
6. 系统先做 config 质量门禁，而不是直接导出
7. 通过后由 Excel 渲染器生成 `api_spec.xlsx`
8. 系统再反向验证 workbook 是否符合结构与内容信号
9. 全部结果连同 manifest、日志、warning 一起写入 `run_dir`
10. 后续 approval/postcheck/review/repair/baseline/feedback 都围绕这个 `run_dir` 继续展开

这套逻辑说明项目的底层并不是“脚本调用脚本”，而是：

- 以 `run_dir` 为中心
- 以 `JSON artifacts` 为契约
- 以 `deterministic generation` 为主线
- 以 `gate + feedback + baseline` 做持续硬化

---

## 8. 当前技术路线已经走到哪

结合当前仓库状态，DocAPI 的技术路线大致已经走过 5 段。

## 8.1 第一段：从散脚本到统一入口

标志：

- `pyproject.toml`
- `docapi = "scripts.docapi_cli:main"`

这一步解决的是“工具可执行、可打包、可发布”。

## 8.2 第二段：从一次性生成到标准运行产物

标志：

- `manifest.json`
- `scan.json`
- `analysis.json`
- `api_config.json`
- `export.json`

这一步解决的是“每次生成都能追踪、复现、审计”。

## 8.3 第三段：从生成器到交付闭环

标志：

- `api_gate.py`
- `review_findings.json`
- `repair_report.json`
- `accepted_comparison.json`

这一步解决的是“文档生成后如何被判定、被修、被历史基线约束”。

## 8.4 第四段：从 CLI 到 Portal Operator Surface

标志：

- `scripts/docapi_portal.py`
- `scripts/docapi_portal_store.py`
- `portal-web/`

这一步解决的是“如何把 pipeline 变成可见、可排队、可下载的操作界面”。

## 8.5 第五段：从单次交付到学习型系统

标志：

- feedback intake / classification
- work items
- baseline family
- learning promote / activate / rollback

这一步解决的是“坏样本如何回流，变成后续生成能力的硬化输入”。

---

## 9. 当前还没完全做完的层

从代码和文档状态看，当前的主要未完成点不是“能不能生成”，而是“产品化闭环是否已经全部前移到 Portal”。

### 9.1 已经完成得比较实的部分

- CLI 入口已经成熟
- 核心生成链路已经稳定分层
- run artifact 契约已经建立
- gate / repair / baseline / feedback 已经有持久化接口
- Portal 已有 workspace / task / artifact / feedback 基础面

### 9.2 仍然偏“过渡态”的部分

- feedback 主入口仍偏 CLI/file-based
- Portal 原生 work-item / hardening queue 还不是主战场
- 部分 API-spec 逻辑历史上仍带有 snapshot/promotion 背景
- `scripts/docapi_cli.py` 仍然偏大，入口层职责过重

---

## 10. 现阶段最值得继续演进的方向

如果按当前架构继续推进，技术路线最合理的优先级是：

1. 继续收缩 `scripts/docapi_cli.py`，把 CLI 入口进一步拆成命令级模块
2. 让 Portal 原生承接更多 feedback / work-item / batch 路由，而不是继续停留在 CLI 文件协作
3. 保持 provider 仍为 advisory，除非拿到足够稳定的人工标注证据，再考虑提升自动裁决权重
4. 继续强化 accepted baseline family 与 regression coverage，使“历史优秀文档”真正变成一等公民
5. 只在必要时继续把 reference-only 的 snapshot 逻辑有选择地 promote 到 canonical repo

简单说，下一阶段不是“再写一个更复杂的生成器”，而是：

- 继续压实编排层
- 继续压实治理层
- 把 operator surface 做完整

---

## 11. 建议的读码顺序

如果你要自己继续深入代码，建议按这个顺序读：

1. `scripts/docapi_cli.py`
   - 看外部命令面和阶段切分
2. `scripts/docapi_service_layer.py`
   - 看真正的 scan/generate 编排
3. `scripts/extract_api_inventory.py`
   - 看候选接口如何发现
4. `scripts/analyze_code.py`
   - 看代码证据如何追踪
5. `scripts/build_api_config_from_analysis.py`
   - 看中间契约如何形成
6. `scripts/generate_api_spec.py`
   - 看 Excel 是如何被渲染出来的
7. `scripts/validate_api_workbook.py` 与 `scripts/api_gate.py`
   - 看交付后如何校验与裁决
8. `scripts/docapi_portal.py` 与 `scripts/docapi_portal_store.py`
   - 看 Portal 如何把 pipeline 包装成任务系统

---

## 12. 最后的判断

当前 DocAPI 的本质可以概括为：

> 一个以 `run_dir + JSON artifacts` 为核心事实层、以确定性 `api_config` 为中间契约、同时支持 CLI 与 Portal 两套操作面的 Excel API 设计书生成与治理系统。

所以如果你问“它现在运行的底层逻辑是什么”，最准确的答案不是“它会扫描 Java 再生成 Excel”，而是：

> 它先把接口识别、代码分析、文档结构化、Excel 渲染、质量校验、门禁裁决、历史比对、反馈硬化全部拆成可追踪阶段，并把每次运行持久化成一个可继续治理的 run object。

这就是这个项目今天最重要的架构价值。
