# RESEARCH — A-13：研究内参水印硬化（Step 1）

> **批次**：A-13（P3；终审整改最后一项「数据与门禁组」之后的收尾项）
> **日期**：2026-12-09
> **状态**：**Step 1-2 完成**（E3 事实 13 条 + E2 探针 **12/12 OK** + T1×4；Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1/**1 P2**/3 P3 全落回——DOI 3/3 元数据命中（S3 直解析通道失灵经同源 search 通道证实）、锚点 13/13 hit、探针重放 12/12 OK exit 0，见 §9）。**批次关闭（2026-12-09）**：feat `2c06a02` 推送，CI run `48336352419` 六 job 全绿；下游 DESIGN → IMPL → CHECKLIST 全链完成，见 [CHECKLIST](CHECKLIST_a_13_research_watermark.md) 与 [PROGRESS §3.157](PROGRESS.md)。
> **上游**：[REVIEW §3 A-13](REVIEW_framework_audit_2026-12-04.md#L104)（初版 P2：无基准、无多重检验 → 绩效不可对外）→ [复核 §A-13](REVIEW_framework_audit_recheck_2026-12-04.md#L159-L165)（**降级 P3**：已披露能力边界，非隐藏缺陷）→ [终审确认](REVIEW_framework_audit_final_2026-12-04.md#L51)（`validation.py` L16-27 已披露）；PROGRESS §1.4.1 L271（pending，依赖 U-P051b-8 / 基准数据链路）。
> **基线**：`b38364e`（A-16+A-17 关闭提交，工作树干净）；collect **1910**；全量 **1909 passed + 1 skipped**（CI run `48302391919` 六 job 全绿——该 run 为 docs 关闭提交 `b38364e` 自身触发，docs-only；代码态 run = `48300359670`（feat `b62eac9`），两 run 代码面相同，Step 2 P3-1 注记）；mypy **170 files 0**；black **365**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；覆盖率 **90.33%**。
> **档案位**：T1（Layer-1：`core/` 报告运行时 + `tests/`；四文档 + Review 全链）。
> **范围裁决（2026-12-09，用户确认）**：**水印硬化**——报告产物强制「研究内参」水印；基准与多重检验保持 unsupported 并登记排期（U-P051b-8 / 基准数据链路），不在本批实现。

---

## 0. 结论（先行）

1. **A-13 是已披露的能力边界**（复核降级 P3）：`core/validation.py` 三项能力常量 `PIT_SUPPORTED / MULTIPLE_TESTING_SUPPORTED / BENCHMARK_SUPPORTED` 全 `False`，5 条 `KNOWN_LIMITATIONS` 明示「未做多重检验校正」「基准指数未实现」；`additional_info["validation_declaration"]` 已随机结果输出。
2. **缺口在报告产物面**：`performance_report.txt` / `performance_metrics.csv` 无任何「研究内参」标识，报告可脱离 `additional_info.validation_declaration` 上下文被单独导出，审计建议的「强制水印」未落地（E2 探针 12/12 实证）。
3. **本批只做水印硬化**：不实现基准指数数据链路、不实现 trials ledger / 多重检验校正（排期 U-P051b-8，独立批次）；不实现 `attribution.create_benchmark_from_universe` 的接入。
4. **水印条件用能力常量派生**：`not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)` → 当前恒真；未来能力落地后水印自动消失，无需改调用点。
5. **声明 schema 不动**：`validation_declaration` 保持 **10 键 / schema "1.0"**（`test_validation_declaration.py` 键集锁），水印落在报告产物与 `additional_info["research_watermark"]`，避免破坏既有契约。
6. **外部统计边界有 T1 支撑**：4 条 T1 来源（Deflated Sharpe / Reality Check / t>3 门槛 / backtest overfitting）共同支持「未校正多重检验、无基准的绩效结论不得作为对外证据」。

---

## 1. 范围与方法

- **范围**：
  - `core/validation.py`：新增水印文本常量 + 触发条件函数（能力常量派生）。
  - `core/analytics.py`：文本报告首部 + CSV 水印行 + `report_data["research_watermark"]`（签名向后兼容）。
  - `core/engine_v2.py`：报告生成处强制传水印 + `additional_info["research_watermark"]`。
  - `tests/`：新增 A-13 测试文件（水印存在性、条件派生、向后兼容、声明键集不变）。
- **非目标**：
  - 基准指数数据链路（pkl 接入 / 对齐 / 超额收益）——排期独立批次。
  - trials ledger / 多重检验校正（Deflated Sharpe / BH / Reality Check）——U-P051b-8。
  - 修改 `validation_declaration` 键集或 schema 版本。
  - V3 引擎（无 analytics 报告产物，E3 C-A13-11）。
  - golden 重录；任何数值口径改动。
- **方法**：E3 静态读码（HEAD `b38364e`）+ E2 仓外探针（`%TEMP%\a13_probe`，只读）+ T1 学术来源 DOI/URL 验证。
- **检索降级链**：本仓 Grep/Read → 全部命中；CrossRef DOI 解析 → 3/3 命中；AMS 官方 PDF 正文抽取 → **失败**（仅返回版权页）→ 实际通道 = 官方 URL 命中 + 两个独立引用确认卷期页 → 状态标「URL 命中 / 正文未抽取」（见 §4 F3）。

---

## 2. E3 事实（HEAD `b38364e`）

| ID | 事实 | 证据锚点 |
|---|---|---|
| **C-A13-01** | 能力常量：`PIT_SUPPORTED=False` / `MULTIPLE_TESTING_SUPPORTED=False` / `BENCHMARK_SUPPORTED=False  # BacktestConfig.benchmark 仅为占位`；`KNOWN_LIMITATIONS` 5 条（含「未做多重检验校正（无 trials 登记）」「基准指数未实现（benchmark 为占位字段）」） | [validation.py L13-27](../core/validation.py#L13-L27) |
| **C-A13-02** | `build_validation_declaration` 返回恰 **10 键**：`schema_version / multiple_testing{corrected,n_trials} / survivorship{corrected,source} / pit_data / benchmark{configured,comparable} / out_of_sample{walk_forward_available,used_in_this_run} / risk_free_rate / sharpe_method / execution_timing / known_limitations`；`benchmark.comparable` 恒为 `BENCHMARK_SUPPORTED`（即使 configured=True） | [validation.py L30-70](../core/validation.py#L30-L70) |
| **C-A13-03** | 契约锁：测试断言键集**恰 10 键**、`schema_version == "1.0"`、`len(known_limitations) == 5`、`multiple_testing == {"corrected": False, "n_trials": None}`、`benchmark.comparable is False` | [test_validation_declaration.py L41-59](../tests/test_validation_declaration.py#L41-L59)、[L75-84](../tests/test_validation_declaration.py#L75-L84) |
| **C-A13-04** | `benchmark` 为占位字段：`benchmark: str | None = None  # 基准指数（暂留接口）` | [config.py L506](../core/config.py#L506) |
| **C-A13-05** | V2 接线：`additional_info["validation_declaration"] = build_validation_declaration(..., benchmark_configured=self.cfg.benchmark is not None)`；`results["additional_info"]` 随结果返回 | [engine_v2.py L2378-2383](../core/engine_v2.py#L2378-L2383)、[L2424-2431](../core/engine_v2.py#L2424-L2431) |
| **C-A13-06** | `PerformanceAnalyzer.generate_report(output_dir)` 产 4 产物（2 png + txt + csv）；`report_data` 键集 = `{metrics, charts, reports}`，**无 watermark 面** | [analytics.py L330-370](../core/analytics.py#L330-L370) |
| **C-A13-07** | 文本报告首行为「回测性能报告」，全文无「研究内参」/水印标识 | [analytics.py L372-418](../core/analytics.py#L372-L418) |
| **C-A13-08** | CSV 报告表头为「指标名称,数值,备注」（3 列），**无水印行** | [analytics.py L420-462](../core/analytics.py#L420-L462) |
| **C-A13-09** | 便捷函数签名仅 `snapshots / trades_df / output_dir / *risk_free_rate`，**无 watermark 形参** | [analytics.py L465-485](../core/analytics.py#L465-L485) |
| **C-A13-10** | 生产调用唯一：`engine_v2._generate_results` L2326；`examples/full_backtest_demo.py` L814 直调；`agents/multi_strategy_engine.py` L29 导入 + L541-543 实例化 `PerformanceAnalyzer` 并调 `calculate_performance_metrics()`（**未调 `generate_report`、不产报告产物**——Step 2 P3-2 订正原「仅导入未调用」措辞）；`web/streamlit_app/data.py` L29-35 仅以 `performance_metrics.csv` 文件名作 run marker（不解析内容） | [engine_v2.py L2326-2328](../core/engine_v2.py#L2326-L2328)、[full_backtest_demo.py L814](../examples/full_backtest_demo.py#L814)、[multi_strategy_engine.py L541-543](../agents/multi_strategy_engine.py#L541-L543)、[data.py L29-35](../web/streamlit_app/data.py#L29-L35) |
| **C-A13-11** | V3 引擎无 `analytics` / `generate_report` / `performance_report` 引用（Grep 0 命中）→ 水印面仅 V2 | `Grep 'analytics|generate_report|performance_report' core/engine_v3_vector.py` = 0 |
| **C-A13-12** | manifest 仅记录 `benchmark` 字符串（`build_manifest(..., benchmark=self.cfg.benchmark)`），不参与任何报告水印判定 | [manifest.py L202](../core/manifest.py#L202)、[engine_v2.py L2470](../core/engine_v2.py#L2470) |
| **C-A13-13** | `create_benchmark_from_universe(universe_returns, weights=None)` 已存在（等权/加权基准收益序列），但**未接入** `engine_v2` / 报告 → 最小基准可行但超本批范围 | [attribution.py L418-437](../core/attribution.py#L418-L437) |

---

## 3. E2 探针（`%TEMP%\a13_probe\probe.py`，只读，exit 0）

命令：`$env:MPLBACKEND="Agg"; & ".venv\Scripts\python.exe" "$env:TEMP\a13_probe\probe.py"`（合成 80 个交易日快照，仓外输出目录）。

| # | 检查项 | 读数 |
|---|---|---|
| C1 | 文本报告无「研究内参」水印 | 首行 = `回测性能报告`（确认无） |
| C2 | CSV 无「研究内参」水印 | 首行 = `指标名称,数值,备注`（确认无） |
| C3 | `report_data` 无 `research_watermark` 键 | 键集 = `['charts', 'metrics', 'reports']` |
| C4 | `generate_report` 无 watermark 形参 | 签名 = `(snapshots, trades_df, output_dir, *, risk_free_rate=0.03)` |
| C5 | `report_data.reports` 两产物齐备 | `{text_report, csv_report}` |
| C6 | `multiple_testing.corrected=False` | `{'corrected': False, 'n_trials': None}` |
| C7 | 未配置基准 → `configured=False, comparable=False` | 同左 |
| C8 | 配置基准仍 `comparable=False` | `{'configured': True, 'comparable': False}` |
| C9 | 能力常量双 False → 水印条件恒真 | `BENCHMARK_SUPPORTED=False / MULTIPLE_TESTING_SUPPORTED=False` |
| C10 | 声明键集恰 10 键（现存契约锁） | 10 键 |
| C11 | 文本报告首行 = `回测性能报告` | 同左 |
| C12 | CSV 表头 = `指标名称,数值,备注` | 同左 |

**合计 12/12 OK**；报告产物 = `monthly_returns_heatmap.png` / `performance_chart.png` / `performance_metrics.csv` / `performance_report.txt`。

---

## 4. T1 来源（统计边界：「未校正多重检验 / 无基准 → 不可对外」）

| # | 来源 | ID | Layer | 版本 | 发布日 | 读取日 | 验证方式 | 状态 |
|---|---|---|---|---|---|---|---|---|
| S1 | Bailey, Borwein, López de Prado, Zhu, *Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance*, **Notices of the AMS** 61(5): 458-471 | 官方 PDF `ams.org/notices/201405/rnoti-p458.pdf` | T1 | Notices Vol.61 No.5 | 2014-05 | 2026-12-09 | WebFetch 官方 URL（HTTP 命中；PDF 正文未抽取）+ 两个独立引用确认卷期页（zbw 工作论文副本 / 两篇 CDAR 讲稿引用） | **URL 命中 / 正文未抽取** |
| S2 | Bailey & López de Prado, *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality*, **JPM** 40(5): 94-107 | DOI `10.3905/jpm.2014.40.5.094` | T1 | JPM Vol.40 No.5 | 2014-09-30 | 2026-12-09 | CrossRef DOI 解析：标题/作者/卷期页/发布日全命中 | 已验证（T1 元数据） |
| S3 | White, *A Reality Check for Data Snooping*, **Econometrica** 68(5): 1097-1126 | DOI `10.1111/1468-0262.00152` | T1 | Econometrica Vol.68 No.5 | 2000-09-01 | 2026-12-09 | CrossRef 解析：Step 1 直解析 DOI 命中；Step 2 复审重验时直解析通道两次返回空 `{}`，经同源 search 通道**全字段命中**（标题/作者/期刊/68(5)/1097-1126/2000-09-01 一致）——元数据无误，系解析通道可用性波动（Step 2 P2-1，重验日期 2026-12-09） | 已验证（T1 元数据；通道注记） |
| S4 | Harvey, Liu, Zhu, *…and the Cross-Section of Expected Returns*, **RFS** 29(1): 5-68 | DOI `10.1093/rfs/hhv059` | T1 | RFS Vol.29 No.1 | 2015-10-09（online） | 2026-12-09 | CrossRef DOI 解析：标题/作者/卷期页全命中 | 已验证（T1 元数据） |

**结论映射**：S1 证明「大量策略搜索下的 in-sample 最优不可外推」；S2 给出多重检验/选择偏差的校正方法（本仓未实现 → 不可声称已校正）；S3 提供数据窥探的 Reality Check 检验（未实现）；S4 给出多重检验下的显著性门槛（t>3 而非 2，未实现）。四条共同支撑「缺 trials 登记与基准时，绩效结论仅限研究内参」。

**F3 降级链（本批唯一）**：AMS 官方 PDF 正文抽取（WebFetch 返回版权页）→ 实际通道 = 官方 URL 命中 + 独立引用核对卷期页 → 已取证：卷期/页码/作者/年份；**未取证：正文逐字内容**（不作为逐字引文依据）。

---

## 5. 方案对比

| 方案 | 内容 | 代价 | 裁决 |
|---|---|---|---|
| **M-A 报告产物水印（选定）** | 能力常量派生水印条件；文本报告首部 + CSV 水印行 + `report_data` / `additional_info` 结构化字段；声明 schema 不动 | 3 个 core 文件 + 1 新测试文件；无新依赖 | **采纳**：与审计建议逐字对应（「缺 benchmark/trials 时报告强制水印」），P3 档位匹配 |
| M-B fail-fast 阻断 | 缺基准/trials 时拒绝生成报告或结果 | 破坏全部现有开发/示例流程；CI 大面积红 | 拒绝：P3 不应引入运行阻断；审计只要求「水印」 |
| M-C 最小基准接入 | 接入 `create_benchmark_from_universe` 等权基准 + 超额收益 | 需定义基准口径、`BENCHMARK_SUPPORTED` 分档、golden 影响面 | 拒绝（本批）：超 P3 范围；登记排期（O-A13-1） |
| M-D 仅文档说明 | 只加 `KNOWN_LIMITATIONS` 文案 | 零代码 | 拒绝：报告仍可脱离上下文导出，审计建议未落地 |

---

## 6. 决策（D-A13-1..6）

| ID | 决策 | 理由 | 被拒绝的替代 |
|---|---|---|---|
| **D-A13-1** | 本批范围 = 水印硬化；基准/多重检验不实现，排期 U-P051b-8 + 基准数据链路 | 复核已降级为已披露边界；审计建议原文即「水印 + 排期」 | M-C 最小基准（超 P3） |
| **D-A13-2** | 水印文本常量置于 `core/validation.py`（`RESEARCH_WATERMARK_TEXT`），禁止调用处硬编码 | 对齐该模块既有原则「字段全部来自运行时状态或能力常量；禁止在报告里就地硬编码」 | 在 analytics/engine 各写一份字面量（双真值源） |
| **D-A13-3** | 触发条件 = `not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)`（函数 `requires_research_watermark()`） | 派生式：能力落地后水印自动消失，调用点零改动 | 硬编码 `True`（能力升级后需再改） |
| **D-A13-4** | 载体 = 文本报告首部 + CSV 水印行 + `report_data["research_watermark"]` + `additional_info["research_watermark"]`；**不改** `validation_declaration` 键集/schema | 声明 10 键是既有契约锁（C-A13-03），改键即破坏下游；水印属报告产物面 | 在 declaration 增 `research_use_only` 键（破坏 10 键锁 + schema 版本） |
| **D-A13-5** | `generate_report(..., research_watermark: str | None = None)` 关键字参数默认 `None`，旧调用零行为变化；引擎侧强制传值 | 兼容 examples / agents / 外部调用；水印强制发生在引擎生产路径 | 改必填参数（破坏所有旧调用） |
| **D-A13-6** | 不新增依赖、不重录 golden、不动 V3；水印文本为中文、不含时间戳/commit（保持产物可复现 diff） | 与既有产物/门禁纪律一致 | 水印含生成时间（破坏 golden/对拍可复现性） |

---

## 7. 未决与承接登记

| ID | 状态 | 说明 |
|---|---|---|
| **U-A13-1** | 已裁决（D-A13-4） | 水印不进 `validation_declaration`，保持 10 键 / schema "1.0" |
| **U-A13-2** | 已裁决（D-A13-3） | 触发条件由能力常量派生，当前恒真 |
| **U-A13-3** | 待 DESIGN | CSV 水印行的具体位置（表头后首行 vs 末行）与文案格式 |
| **U-A13-4** | 待 DESIGN | 水印文本是否含「原因清单」动态拼接（benchmark/trials 分别缺失） |
| **U-A13-5** | 待 DESIGN（Step 2 P3-3 新增） | examples 直调 `generate_report`（`full_backtest_demo.py` L814）在 D-A13-5 默认 `None` 下不强制水印，与审计原文「报告**强制**水印」存在豁免面——DESIGN 须显式裁决：① examples 豁免面声明，或 ② 便捷函数默认改按能力常量派生（非 None） |
| **O-A13-1** | 登记 | 基准数据链路（指数 pkl + 对齐 + 超额）排期独立批次；`create_benchmark_from_universe` 已存在但未接入（C-A13-13） |
| **O-A13-2** | 登记 | trials ledger / 多重检验校正沿 U-P051b-8 独立批次；本批只披露 |
| **O-A13-3** | 登记 | V3 无报告产物，水印不覆盖 V3；V3 边界由 `limitations` 披露 |
| **O-A13-4** | 登记 | 水印为工程控制，非监管/合规声明；对外发布仍需另行评估 |

---

## 8. 来源清单（F1/F2 形态）

| 来源 | Layer | 版本 | 日期（发布 / 读取） | 用途 |
|---|---|---|---|---|
| 仓内 `core/validation.py` / `core/analytics.py` / `core/engine_v2.py` / `core/config.py` / `core/manifest.py` / `core/attribution.py` / `tests/test_validation_declaration.py` | T1（仓内源码） | commit `b38364e` + 行号区间（§2） | — / 2026-12-09 | E3 事实 |
| 仓内审计三文档（初版 / 复核 / 终审） | T1（仓内文件） | 2026-12-04 版 | 2026-12-04 / 2026-12-09 | 立项与降级依据 |
| S1-S4（§4） | T1 | 见 §4 | 见 §4 | 统计边界 |

**无降级通道的项**：本仓检索、CrossRef 3/3、E2 探针均一次成功；唯一降级见 §4 F3（AMS PDF 正文）。
**未使用**：T2/T3/T4 来源；本批无社区问答/博客依赖。

---

## 9. Step 2 复审记录（独立 agent 只读，2026-12-09）

- **判定**：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 3 P3；全部落回后放行 Step 3）。复审基座异构（与作者不同模型）。
- **六主线读数**：
  - **git 现场**：HEAD `b38364e`；`git status --short` 仅 `?? docs/RESEARCH_a_13_research_watermark.md`——与文档声明一致。✅
  - **引用解析（解析通道实测，LLM 不自任验证器）**：S2 `10.3905/jpm.2014.40.5.094` / S4 `10.1093/rfs/hhv059` DOI 直解析**全字段命中**；S3 `10.1111/1468-0262.00152` 直解析两次返回 `{}`，同源 search 通道全字段命中（P2-1）；S1 WebFetch 实测返回 AMS 版权页——文档如实标「URL 命中 / 正文未抽取」而非 ✅。✅（S3 通道注记）
  - **E3 锚点**：13/13 hit（含 `engine_v3_vector.py` Grep 0 命中复跑、`attribution.py` L418-437 存在且 engine_v2 0 引用）；C-A13-10 措辞不精确（P3-2）已订正。✅
  - **E2 探针重放**：探针源码确认只读仓库（输出仅落 `%TEMP%\a13_probe\out`）；重放 **12/12 OK，exit 0**，C1-C12 逐值与 §3 一致。✅
  - **方法对齐**：初版审计 L104 原文「缺 benchmark/trials 时报告强制『研究内参』水印；把 U-P051b-8 与基准数据链路排期」、复核 L159-165 降级 P3、终审 L51 确认——与 §0 结论 3/4、§5 M-A 逐字对应；非目标无越界。✅
  - **形态 F1-F4 与内部一致性**：F1 日期双标（发布/读取）/ F2 版本+行号区间 / F3 三段式降级链（S1）/ F4 引用表五要素齐备；计数自洽（13 E3 + 12 探针 + D×6 + U/O 登记数）。✅
- **发现与落回（4 条全收口）**：
  - **P2-1** S3 DOI 直解析通道本次重验返回 `{}`（两次），元数据经同源 search 通道证实无误 → §4 S3 行加「通道注记 + 重验日期」（已修，§4）。
  - **P3-1** CI run ID 双值并存未注明（头部 `48302391919` vs HEAD commit message `48300359670`）→ 基线行加注：前者为 docs 关闭提交自身 run，后者为代码态 run，两 run 代码面相同（已修，表头）。
  - **P3-2** C-A13-10「agents 仅导入未调用」字面不精确（L541-543 实例化并调 `calculate_performance_metrics`）→ 措辞订正为「未调 `generate_report`、不产报告产物」并补锚点（已修，§2）。
  - **P3-3** D-A13-5 默认 `None` 使 examples 直调路径不强制水印（`full_backtest_demo.py` L814），与审计「强制水印」有豁免面 → 新增 **U-A13-5 待 DESIGN**（已修，§7）。
- **复审诚实边界**（复审员自报）：S1 的两个二级佐证（zbw 副本 / CDAR 讲稿）未逐一独立复核，仅以 URL 结构自洽（`201405`/`rnoti-p458` ↔ 61(5):458-471）佐证；受只读约束未跑 pytest 全量/golden；未联网验证 GitHub Actions run ID 真实性。
