# RESEARCH — O-A13-1：基准数据链路（benchmark）

> **批次**：O-A13-1（观察项承接；A-13 关闭时登记为「基准数据链路独立批次」）｜**创建**：2026-12-15
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 1-2 结论（E3 事实 **16** 条 + E2 探针 **7/7 OK**（P06 首次失败→修正后通过，见 §3.2）+ 外部来源 **14 条表行**（独立外部一手 **12**：AC-1 与 T1-5 同文献、OS-3 属仓内锚点，见 §4.3 F4 表）；Step 2 独立复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 12 P3 全部落回 §10）**：E3 16/16 逐条核验通过、E2 探针零差异重放、F4 引用验证表 14 行全绑解析记录（crossref / PyPI sdist / 官方域）、**AC-4 Grinold 1989 经 crossref 升格补全（JPM 15(3):30-37，DOI `10.3905/jpm.1989.409211`）**、OS-2 `calc_tracking_error` 经 sdist 反向确证**不存在**）已被下游 DESIGN / IMPL / CHECKLIST 全部承接；Step 9 落码 + Step 10 审计（两轮 0 P1）关闭，feat `5d69221` + CI run `49369312373` 六 job 全绿。本文件正文为 Step 1-2 时点记录，Step 10 落回项见 [CHECKLIST §12](CHECKLIST_o_a13_1_benchmark_link.md)。
> **基线**：`d88646a`（A-06 关闭、审计整改 A-01..A-23 全收口后的干净树）。
> **上游**：[DESIGN_a_13 §7](DESIGN_a_13_research_watermark.md)（O-A13-1 承接口径）/ [CHECKLIST_a_13 §9](CHECKLIST_a_13_research_watermark.md) / PROGRESS §1.4 L210（pending 行）。
> **下游**：[DESIGN_o_a13_1_benchmark_link.md](DESIGN_o_a13_1_benchmark_link.md)（Step 3-4）→ [IMPL_o_a13_1_benchmark_link.md](IMPL_o_a13_1_benchmark_link.md)（Step 5-6）→ [CHECKLIST_o_a13_1_benchmark_link.md](CHECKLIST_o_a13_1_benchmark_link.md)（Step 7-10；Step 8 一致性校验 S8-1 补链）。
> **契约**：SPEC_PROCESS L131（Step 1：关键结论 ≥2 独立来源且 ≥1 T1；每条来源标 Layer + 日期 + 版本；检索失败写降级链）｜F1 日期 / F2 版本 / F3 降级链。

---

## 1. 批次范围与既有裁决

| 项 | 内容 |
|---|---|
| 触发 | A-13 关闭时 `BENCHMARK_SUPPORTED=False` 与 `MULTIPLE_TESTING_SUPPORTED=False` 双假，报告强制水印；本批只解**基准**一侧（多重检验归 U-P051b-8 独立批） |
| 用户裁决（2026-12-15） | 批范围 = 基准数据链路；**不夹带上批遗留**（O-A06-7 留后续测试批） |
| 在范围 | 基准源（universe 等权/加权 + 指数接口预留）、日期对齐语义、超额收益、`BENCHMARK_SUPPORTED` 真值化、`validation_declaration.benchmark.comparable`、水印 reasons 减项、报告/指标接线 |
| 不在范围 | 多重检验校正 / trials ledger（U-P051b-8）；P-046d 换手 L1 与跟踪误差（仅解锁前置）；外部指数数据采购；V3 报告产物（O-A13-3 已登记 V3 无水印载体） |

---

## 2. E3 本仓事实（静态读码，绑定 `d88646a`）

| ID | 事实 | 位置 |
|---|---|---|
| **F-01** | 四能力常量：`PIT_SUPPORTED=False` / `MULTIPLE_TESTING_SUPPORTED=False` / `BENCHMARK_SUPPORTED=False  # BacktestConfig.benchmark 仅为占位` / `WALK_FORWARD_AVAILABLE=True` | [validation.py L16-19](../core/validation.py#L16-L19) |
| **F-02** | `KNOWN_LIMITATIONS` 恰 5 条，基准确切文案 = `_LIMITATION_NO_BENCHMARK = "基准指数未实现（benchmark 为占位字段）"`；`_WATERMARK_REASON_TEXT` 把 `benchmark_unsupported` 映射到同一文案（单真值源） | [validation.py L23-35](../core/validation.py#L23-L35)、[L40-43](../core/validation.py#L40-L43) |
| **F-03** | 声明 `benchmark` 恰 2 键 `{configured, comparable}`；`comparable` **恒取常量** `BENCHMARK_SUPPORTED`（与 `configured` 无关，即使配置也不声称可比） | [validation.py L73-77](../core/validation.py#L73-L77) |
| **F-04** | 水印条件 `requires_research_watermark() = not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)`；`build_research_watermark()` 4 键，reasons 由两常量逐项追加 | [validation.py L89-113](../core/validation.py#L89-L113) |
| **F-05** | `benchmark: str \| None = None  # 基准指数（暂留接口）` —— 纯占位，**无计算类消费**（登记类使用 2 处见 F-06） | [config.py L506](../core/config.py#L506) |
| **F-06** | 引擎全仓仅 **2 处** 使用 `cfg.benchmark`：① `benchmark_configured=` 传入声明（只登记）；② `build_manifest(..., benchmark=...)`（只落字符串）；无任何收益/权重计算 | [engine_v2.py L2382](../core/engine_v2.py#L2382)、[L2473](../core/engine_v2.py#L2473)；E2 P07 实测 `use_lines=[2382, 2473]` |
| **F-07** | `create_benchmark_from_universe(universe_returns, weights=None) -> pd.Series`：`weights is None` → `mean(axis=1)` 等权；否则按 `weights` 列选列后加权求和。**生产零调用**（仅 `tests/test_attribution.py` L18 import、L253/L270 两处调用） | [attribution.py L418-437](../core/attribution.py#L418-L437) |
| **F-08** | 指标层无任何相对收益口径：`MetricsResult` 8 字段（total/annual return、annual_vol、sharpe、max_dd、final_value、n_periods、risk_free_rate）；`METRICS_METHOD` 6 键；E2 P05 实测 `relative_symbols=[]` | [metrics.py L22-47](../core/metrics.py#L22-L47)；P05 |
| **F-09** | 报告产物三载体：`generate_report` 返回 **4 键** `{metrics, charts, reports, research_watermark}`；txt 报告首部 3 行 banner（`[研究内参] …` / `原因：…` / `详见 results.additional_info.validation_declaration`，**L393-395**，Step 2 P3-1 订正）；CSV 表头后首数据行写水印 3 列 | [analytics.py L331-371](../core/analytics.py#L331-L371)、[L393-395](../core/analytics.py#L393-L395)、[L453-455](../core/analytics.py#L453-L455) |
| **F-10** | **契约锁三处（改 `BENCHMARK_SUPPORTED=True` 必红）**：① `len(known_limitations) == 5`；② `declaration["benchmark"]["comparable"] is False`；③ `benchmark="000300.SH"` 时断言 `{"configured": True, "comparable": False}` | [test_validation_declaration.py L59](../tests/test_validation_declaration.py#L59)、[L81](../tests/test_validation_declaration.py#L81)、[L116](../tests/test_validation_declaration.py#L116) |
| **F-11** | 水印**已具备自动消失能力**并已被测试覆盖：monkeypatch 两常量 True → `{required: False, text: None, reasons: [], reasons_text: []}`；四组合真值表 `(F,F)(T,F)(F,T)→True /(T,T)→False` | [test_a13_research_watermark.py L104-125](../tests/test_a13_research_watermark.py#L104-L125) |
| **F-12** | 第二处 `len(known_limitations) == 5` 锁（A-13 批） | [test_a13_research_watermark.py L178](../tests/test_a13_research_watermark.py#L178) |
| **F-13** | golden **16** 个 JSON 文件，`benchmark` / `validation_declaration` / `research_watermark` 关键字命中 **0** → 改能力常量与报告面**不影响 golden** | E2 P04：`golden_files=16 hits=[]` |
| **F-14** | 数据层无指数/基准加载入口：`DataManager` 只加载股票面板（close/open/high/low/volume/adj/suspend/st/industry/mktcap/universe），`load_aux_raw` 仅辅助类型；无 index 分支 | [data.py L185](../core/data.py#L185)、面板 reindex L452-476；P03 |
| **F-15** | 数据目录实测 **16** 个 pkl（`data/test_ashare` 7 个面板 + fixture 副本 + factor），**0 个** index/bench/000300/hs300 命名文件 | E2 P03：`pkl_total=16 index_like=[]` |
| **F-16** | 水印 banner 逐字实测：第 2 行 `[研究内参] 研究内参，仅供内部研究，不可对外发布`，第 3 行 `原因：基准指数未实现（benchmark 为占位字段）；未做多重检验校正（无 trials 登记）`；CSV 首数据行 `研究内参（不可对外发布）,,基准指数未实现（benchmark 为占位字段）；未做多重检验校正（无 trials 登记）` | E2 P06 |

> **E3 口径**：行号为 `d88646a` 工作树读数；`core/` / `services/` / `tests/` 无未提交改动（`git status --porcelain` 仅 `?? docs/RESEARCH_o_a13_1_benchmark_link.md` 本文件自身，Step 2 P3-3 订正）。

---

## 3. E2 运行时探针

### 3.1 场景选择理由

覆盖设计决策直接输入的五类事实：**能力常量与声明数值**（P01）、**基准合成函数可达性与数值正确性**（P02）、**数据可得性**（P03）、**golden 影响面**（P04）、**指标缺口**（P05）、**报告产物落盘形态**（P06）、**引擎接线面**（P07）。不含性能场景（本批无性能诉求）；含边界输入（P02 使用含负收益的 5 日两票矩阵，验证加权与等权差异）。

### 3.2 读数（`%TEMP%\o_a13_1_probe\probe.py`，仓外脚本，只读仓内）

| ID | 结果 | 关键读数 |
|---|---|---|
| **P01** | OK | `BENCHMARK_SUPPORTED=False MULTIPLE_TESTING_SUPPORTED=False`；`decl.benchmark={'configured': True, 'comparable': False}`；`decl.known_limitations=5`；`watermark.required=True reasons=['benchmark_unsupported','multiple_testing_unsupported']` |
| **P02** | OK | 等权 `[0.0, 0.01, 0.005, 0.005, 0.02]`；加权 75/25 `[0.005, 0.015, -0.0025, 0.0025, 0.025]`；`index_is_datetime=True len=5`（与输入日期轴一致） |
| **P03** | OK | `pkl_total=16 index_like=[]` |
| **P04** | OK | `golden_files=16 hits=[]` |
| **P05** | OK | `relative_symbols=[]`；`MetricsResult_fields` 8 项 |
| **P06** | **首次 FAIL → 修正后 OK**（见 F3） | txt 首 4 行 = `====`／`[研究内参] …`／`原因：…`／`详见 results.additional_info.validation_declaration`；`report_keys=['charts','metrics','reports','research_watermark']` |
| **P07** | OK | `cfg_benchmark_use_lines=[2382, 2473]` |

### 3.3 F3 降级链（失败通道 → 实际通道 → 读到的事实）

| 通道 | 内容 |
|---|---|
| **失败通道** | P06 首跑传入 `pd.DataFrame` 作为 snapshots → `ValueError: The truth value of a DataFrame is ambiguous`（`analytics.generate_report` 实参类型为 `list[PortfolioSnapshot]`） |
| **实际通道** | 读 `core/analytics.py L492-512` 签名 + `tests/test_a13_research_watermark.py::_snapshots` 夹具形态 → 以 `PortfolioSnapshot` 列表重建输入，复跑 |
| **读到的事实** | 报告 4 键 + txt/CSV 水印逐字（F-09 / F-16）；**该失败属探针脚本自身缺陷，非仓内缺陷**，不改变任何结论 |
| **检索通道（外部）** | 首轮检索「GIPS 2020 benchmark 2.A.2」返回多为第三方题库/机构样本（高顿题库、Mawer、MFS 报告）→ **降级为官方 PDF URL 直证**（`rpc.cfainstitute.org` 2020 GIPS for Firms）；GIPS **具体条款编号未逐字锚定**，标「条目号未取证」，只引用其「基准须呈报」的规则存在性 |
| **无降级项** | P01/P02/P03/P04/P05/P07 首次即成 |

---

## 4. T1 来源清单（F1 日期 + F2 版本）

| ID | 来源 | Layer | 版本 / 标识 | 日期（性质） |
|---|---|---|---|---|
| **T1-1** | *Global Investment Performance Standards (GIPS®) for Firms 2020*（CFA Institute 官方标准 PDF） | **T1**（行业标准） | GIPS 2020 edition，2020-01-01 生效 | 发布：2020-01-01；读取：2026-12-15 |
| **T1-2** | 《公开募集证券投资基金信息披露内容与格式准则第 2 号——定期报告的内容与格式》第十七条（中国证监会官方 PDF） | **T1**（监管规则） | 修订版，2026-05-01 施行 | 发布：2026-03-13；读取：2026-12-15 |
| **T1-3** | 中证指数有限公司《沪深 300 指数编制方案》（官方 PDF，含除数修正法） | **T1**（官方方法学） | `000300_Index_Methodology_cn.pdf` | 读取：2026-12-15（文档版本未标注 → 「无版本」） |
| **T1-4** | 上海证券交易所《沪深 300 指数编制方法》（官网） | **T1**（官方方法学） | 网页版，含「每半年调整、比例不超过 10%、缓冲区」 | 读取：2026-12-15（页面日期未标注 → 「无版本」） |
| **T1-5** | Goodwin, T. H. (1998). *The Information Ratio*. Financial Analysts Journal, **54(4), 34-43**. DOI `10.2469/faj.v54.n4.2196` | **T1**（同行评议学术） | FAJ Vol.54 No.4 | 发布：1998-07；读取：2026-12-15 |

**检索失败登记**：GIPS 条款号未能逐字取得（见 §3.3）；未找到「指数 pkl 数据格式」的官方标准（各数据商自成体系）→ 该项按 T4（本仓惯例）处理，不声称有外部标准。

### 4.1 开源社区实现锚点（源码 / 官方文档 = **T1 一手**，依 SPEC_PROCESS §来源阶梯 L146）

| ID | 项目 / 版本 | 已核验的函数级锚点 | 对本批的用法 | 证据状态 |
|---|---|---|---|---|
| **OS-1** | `empyrical`（Quantopian；PyPI 21 版，**末版 0.5.5 upload 2020-10-13**，约 6 年无发布——Step 2 P2-1 订正） | **0.1.10（2016-08-29，历史版本，sdist 逐字核验）**：`def information_ratio(returns, factor_returns)`；`FACTOR_STAT_FUNCS = [information_ratio, alpha, beta]`。**版本差异警示（Step 2 P2-2）**：`excess_sharpe` 与 `alpha_beta` 入 FACTOR_STAT_FUNCS 均为 **0.5.5 才有**，0.1.10 无——对拍锚定 0.1.10 须声明为历史版本 | 主动收益 → IR 的**工程口径参照**：IR 输入是「策略日收益 + 基准日收益」两列，而非预先算好的超额序列；0.1.10 函数体实测 `_adjust_returns → np.std(active_return, ddof=1) → np.mean/tracking_error` | PyPI JSON API（HTTP 200）+ sdist `empyrical/stats.py` 逐字命中（Step 2 解析） |
| **OS-2** | `ffn` **v0.3.6 / v1.4.1**（`pmorissette/ffn`） | `calc_information_ratio(returns, benchmark_returns)`（两版本 sdist 均含） | 同上，第二独立实现 → 确认「组合 + 基准」双列入参是社区共同形态；内部入口 `_diff_returns(returns, benchmark_returns)` | 官方 API 文档两版页 + 两版本 sdist 逐字（Step 2 解析）；**`calc_tracking_error` 在两版本源码中均不存在（Step 2 反向确证）**——初判「未取证」被证实为「不存在」 |
| **OS-3** | `vectorbt` **1.2.0**（隔离 venv `.venv-vbt`，P-015 既有） | 本仓 `scripts/external_benchmark/run_vectorbt.py` 已用其做外部对拍 | **对拍通道**候选：基准/超额口径可用同一隔离 venv 复算，不新增生产依赖 | 仓内既有锚点（E3，`scripts/external_benchmark/`） |
| **OS-4** | `QuantStats`（`ranaroussi/quantstats`，作者 Ran Aroussi） | **函数级签名未取证** | 仅登记为「社区存在同名分析库」 | PyPI 发布页命中（读取 2026-12-15）；**不得**据此断言其函数名或口径 |

> **反模式规避（L151）**：OS-1/OS-2 命中的是**官方 API 文档页 + raw 源码**（T1），不是二手博客；OS-4 明确标「未取证、只作线索」，未升格为共识。

### 4.2 学术一手锚点（期刊 / 教科书）

| ID | 文献 | Layer | 版本 / 标识 | 日期（性质） | 用途 |
|---|---|---|---|---|---|
| **AC-1** | Goodwin, T. H. (1998). *The Information Ratio*. **Financial Analysts Journal 54(4), 34-43** | **T1** | DOI `10.2469/faj.v54.n4.2196`；ISSN 0015-198X | 发布 1998-07；读取 2026-12-15 | K-3 的 IR 定义与解释（同 T1-5，此处保留独立编号以便 F4 表引用） |
| **AC-2** | Roll, R. (1992). *A Mean/Variance Analysis of Tracking Error*. **Journal of Portfolio Management 18(4), 13-22** | **T1** | DOI `10.3905/jpm.1992.701922`；UCLA Anderson 全文 PDF 可得 | 发布 **1992-07**（crossref published-print 1992-07-31，Step 2 P3-5 订正）；读取 2026-12-15 | **跟踪误差（TEV）作为绩效判据的形式化来源**：最大收益组合在给定 TE 下的双曲前沿 → 支撑「TE 与超额须成对给出」 |
| **AC-3** | Grinold, R. C. & Kahn, R. N. *Active Portfolio Management: A Quantitative Approach…*, **2nd Edition** | **T2**（教科书，二手权威） | ISBN-13 `978-0071376952` / ISBN-10 `007137695X` | 发布 1999-11（2nd ed.）；读取 2026-12-15 | IR / 主动风险 / 转移系数的**体系化框架**；T2 只用于口径组织，不用作方法学唯一依据 |
| **AC-4** | Grinold, R. C. (1989). *The Fundamental Law of Active Management*. **Journal of Portfolio Management 15(3), 30-37** | **T1**（crossref 直取升格，Step 2 确认） | DOI `10.3905/jpm.1989.409211`；published-print 1989-04-30，作者 Richard C. Grinold | 发布 1989-04；读取 2026-12-15 | `IR ≈ IC × √breadth`：说明 **IR 的分子分母必须同口径**（主动收益 / 主动风险），否则跨策略不可比 |
| **AC-5** | CFA Institute, *Analysis of Active Portfolio Management*（2025 Refresher Reading） | **T1**（官方教学材料） | 2025 版课程页 | 读取 2026-12-15 | 提供 transfer coefficient / information coefficient / active risk 的官方术语定义（AC-3/AC-4 的旁证，不单独承重） |

> **AC-4 的元数据诚实声明**：原始发表的**卷期页码未逐字取证**（仅经三处独立转引确认存在与结论），Step 2 须按 F4 表标「元数据未完整（缺卷期页码）」，不得标「已验证」。
> **AC-3 的层级**：教科书属 T2，按 L147「不能替代 T1 的方法学结论」——本批 IR/TE 公式以 AC-1/AC-2 承重，AC-3 仅用于术语组织。

### 4.3 F4 引用验证表（Step 2 独立复审产出，14 行全绑解析记录；LLM 记忆零承重）

> 解析通道：crossref API（`api.crossref.org/works/<DOI>`）／PyPI JSON API + sdist 解包 grep（`files.pythonhosted.org`）／官方域 url-fetch／web-search。**降级链**：raw.githubusercontent.com、openlibrary.org、googleapis.com 沙箱内 HTTP -1（连接层失败）→ 全部改走 PyPI sdist 直下（HTTP 200）与 web-search 一跳，逐行注明；无一条仅凭「搜索命中页标题」定论。

| 引用 | ID | 验证方式 | 状态 | 命中或差异摘要 |
|---|---|---|---|---|
| GIPS for Firms 2020 | T1-1 | web-search + url-fetch | **文档级已验证；条款号未验证（维持预标）** | 官方域 PDF HTTP 200：标题 / ISBN 978-1-942713-71-5 / © 2019 CFA Institute / 生效日 2020-01-01 原文命中；PDF 文本截断于 Introduction → **基准呈报条款号未取得，未升格** |
| 证监会准则第 2 号 第十七条 | T1-2 | web-search | **已验证（条款级）** | csrc.gov.cn 官方 PDF 命中第十七条原文「净值增长率，及其与同期业绩比较基准收益率的比较」；施行日 2026-05-01 有官方公告转载旁证；**发布日 2026-03-13 未直证**（P3-7） |
| 中证指数沪深 300 编制方案 | T1-3 | web-search | **已验证** | csindex 官方 OSS 命中 `000300_Index_Methodology_cn.pdf`；「除数修正法」原文命中；另份编制方案命中「分级靠档 / 自由流通量 / 每半年审核一次」 |
| 上交所沪深 300 编制方法 | T1-4 | url-fetch | **已验证** | sse.com.cn 官方页全文命中「每半年进行一次调整 / 比例不超过 10% / 缓冲区 240/360」；**页面带日期 2005-04-05**（P3-6：原文「页面日期未标注」不确切） |
| Goodwin 1998 FAJ | T1-5 | crossref-api | **已验证 T1 命中** | HTTP 200：title / **54(4), 34-43** / 1998-07 / Thomas H. Goodwin——全一致 |
| Goodwin 1998（重复编号） | AC-1 | crossref-api | **已验证（与 T1-5 同一记录）** | 同上；**K-3 计数不得作两条独立来源**（D-1） |
| Roll 1992 JPM | AC-2 | crossref-api | **已验证 T1 命中（含月份差异）** | HTTP 200：**18(4), 13-22** / Richard Roll；published-print = **1992-07-31**（P3-5 已订正） |
| Grinold & Kahn APM 2nd ed. | AC-3 | web-search（书目通道） | **已验证（T2 层级不变）** | ISBN 双号多源命中 + CFA 官方 FAJ 书评脚注「2nd ed. (McGraw-Hill, 1999)」+ Apple Books 1999-11-16；openlibrary/googleapis 直连被阻断 → 降级走 web-search |
| Grinold 1989 Fundamental Law | AC-4 | crossref-api（题名查询 → DOI 直取） | **已验证（升格有据）** | 题名查询命中 DOI `10.3905/jpm.1989.409211`，直取 HTTP 200：**JPM 15(3), 30-37, 1989-04-30，Richard C. Grinold**——RESEARCH 预标「卷期页码未取证」属过保守，按「尝试解析后有一手命中」规则升格 |
| CFA 2025 Refresher | AC-5 | web-search | **已验证** | cfainstitute.org 官方 2025 refresher 页命中，transfer coefficient / information coefficient / breadth / benchmark tracking risk 术语原文在案 |
| empyrical | OS-1 | pypi-api + sdist 源码 | **核心锚点已验证；2 处版本级错配（P2-2 已落回）** | PyPI HTTP 200（21 版，末版 **0.5.5** 2020-10-13，0.1.10 upload 2016-08-29）；0.1.10 sdist 逐字命中 `information_ratio(returns, factor_returns)` 与 `FACTOR_STAT_FUNCS = [information_ratio, alpha, beta]`；**0.1.10 无 `excess_sharpe`（0.5.5 引入）、`alpha_beta` 非 0.1.10 成员** |
| ffn 0.3.6 / 1.4.1 | OS-2 | pypi-api + sdist 源码 | **已验证 + 反向确证** | PyPI HTTP 200 两版本均在发布列表；两版本 sdist 均含 `calc_information_ratio`；**`calc_tracking_error` 两版本均不存在** |
| vectorbt 1.2.0 | OS-3 | local-source | **已验证（仓内锚点，非外部一手）** | `scripts/external_benchmark/run_vectorbt.py` + `.venv-vbt` 目录 + requirements 文件实测；**计数口径：此行不计入「外部独立一手 12」**（P3-4） |
| QuantStats | OS-4 | pypi-api | **存在性+作者已验证；函数级未验证（维持预标）** | PyPI HTTP 200：name=quantstats、latest 0.0.86、author Ran Aroussi 命中；函数级签名未取、RESEARCH 未声称 → 维持未验证 |

---

## 5. 关键结论（每条 ≥2 独立来源且 ≥1 T1）

| ID | 结论 | 来源（≥2，含 ≥1 T1） | 实现锚点（T1 源码/文档） |
|---|---|---|---|
| **K-1** | 组合收益必须与**同期**基准收益并列披露；只给组合收益不构成可比业绩 | T1-1（GIPS 基准呈报规则）+ T1-2 第十七条（净值增长率与同期业绩比较基准收益率的比较） | 无（披露规则，非计算口径） |
| **K-2** | 用成分股等权合成「代理基准」与官方指数存在**结构性偏离**：官方指数按自由流通量分级靠档加权、遇样本/股本变动做除数修正、每半年调样（比例 ≤10%、缓冲区）；代理基准无法复现这些机制 | T1-3（除数修正 + 编制规则）+ T1-4（半年调整 / ≤10% / 缓冲区）+ 本仓 F-07（`mean(axis=1)` 等权口径） | 反证：OS-1/OS-2 的基准入参均为**外部给定的基准收益序列**，社区实现同样不自造指数 |
| **K-3** | 主动收益的风险调整应给出跟踪误差与信息比率；**IR = 平均主动收益 / 主动收益标准差**（主动收益 = 组合收益 − 基准收益，逐期） | **独立来源**：AC-1（=T1-5，同一文献双编号，计数时合并）+ AC-2（TEV 形式化）+ AC-4（IR 分子分母同口径）+ T1-1（并列披露使主动收益可算）——4 独立来源 ≥2 且全 T1 | **OS-1** `information_ratio(returns, factor_returns)`（0.1.10 sdist 逐字）+ **OS-2** `calc_information_ratio(returns, benchmark_returns)`（0.3.6/1.4.1 sdist 逐字）—— 两独立实现均为「双列入参、逐期差分」 |
| **K-4** | 无基准时须**显式声明不可比**，不得默认视为可比；有基准时须说明选择原因与测算依据 | T1-1（GIPS：无合规基准须说明理由）+ T1-2（业绩比较基准须披露并对比）；旁证：银行保险资管信披办法第十三条（须说明选择原因与测算依据，域外近似 → 仅作旁证不计入 ≥2 计数） | 无（声明规则）；AC-5 提供 active risk / transfer coefficient 术语，支撑「可比」须有明确口径 |

---

## 6. 缺口清单（G-OA13-1..8）

| ID | 缺口 | 证据 | 等级 |
|---|---|---|---|
| **G-OA13-1** | 无基准数据源：数据层无指数加载入口，仓库内 0 个指数文件 | F-14 / F-15 / P03 | P2 |
| **G-OA13-2** | `create_benchmark_from_universe` 生产零接线（仅测试调用） | F-07 | P2 |
| **G-OA13-3** | 指标层无超额收益 / 跟踪误差 / 信息比率（`MetricsResult` 8 字段） | F-08 / P05 | P2 |
| **G-OA13-4** | `benchmark.comparable` 恒 False（常量派生），配置基准无任何可比性变化 | F-03 / P01 | P1（本批核心） |
| **G-OA13-5** | `KNOWN_LIMITATIONS` 条数被 **2 处测试**锁死为 5；基准能力落地须**改写文案**而非增删条数，否则连带改契约测试 | F-10 ① / F-12 | P1（契约冲突点） |
| **G-OA13-6** | 无日期对齐语义：基准与组合交易日不齐时如何处理未定义（现有 `DataManager` 只对齐股票面板） | F-14 | P2 |
| **G-OA13-7** | 报告产物无基准列（txt/CSV 仅有组合指标 + 水印） | F-09 / F-16 | P2 |
| **G-OA13-8** | 水印 reasons 含 `benchmark_unsupported`，能力落地后须自动减少一项（**机制已具备**，仅需常量真值化） | F-04 / F-11 / P01 | P3（自动闭合） |

---

## 7. 未决项（U-OA13-1..7，待 DESIGN 裁决）

| ID | 未决 | 选项倾向 |
|---|---|---|
| **U-OA13-1** | 基准源选型 | (a) universe 等权/加权（零新数据，可立即落地）；(b) 指数 pkl（需数据 + 格式定义）；(c) 外部指数服务（联网，违反离线可复现）。倾向 (a) 落地 + (b) 接口预留 |
| **U-OA13-2** | 基准缺失日对齐策略 | (a) 求交（丢弃任一侧缺失日）；(b) 显式缺失标记 + 不计算该期超额；(c) 拒绝运行。倾向 (b)，与仓内「不静默降级」一致 |
| **U-OA13-3** | 超额收益口径 | (a) 算术差 `port - bench`；(b) 几何链接 `(1+port)/(1+bench)-1`；(c) 两者并列。倾向 (c) 并按 K-3 给出 TE/IR；**实现锚点**：OS-1/OS-2 均以「逐期差分后取均值与标准差」为口径，与 (a)+(c) 相容 |
| **U-OA13-4** | `BENCHMARK_SUPPORTED` 判定粒度 | (a) 全局常量改 True（能力已具备）；(b) 保持 False + 新增 per-run `benchmark_applied` 字段。倾向 (b)：常量语义是「本仓是否支持」，per-run 反映「本次是否真的用了」 |
| **U-OA13-5** | `KNOWN_LIMITATIONS` 文案改写方式 | (a) 4 条（删除基准文案）+ 同步改 2 处测试；(b) 5 条但改文案为「仅支持 universe 代理基准，不支持官方指数点位」。倾向 (b)（条数锁定不动，语义更精确；K-2 提供依据）。**隐含依赖（Step 2 P3-10）：(b) 前提是 U-OA13-1(a) 先落地**；另 test_a13 L101 单真值源交叉锁 `_WATERMARK_REASON_TEXT[reason] in KNOWN_LIMITATIONS`（Step 2 P3-9 补登）要求改 `_LIMITATION_NO_BENCHMARK` 常量值时同步满足 |
| **U-OA13-6** | V3 是否纳入 | A-13 O-A13-3 已登记 V3 无报告产物 → 倾向不纳入，仅 V2 |
| **U-OA13-7** | TE/IR 是否本批实现 | (a) 本批实现（AC-1/AC-2 提供方法学、OS-1/OS-2 提供双实现口径、并解锁 P-046d 前置）；(b) 仅超额收益，TE/IR 归 P-046d。**倾向 (a) 因外部锚点补强而上调** |

---

## 8. 复用面初判（供 Step 5「外部复用与上游锚点」使用）

| 候选 | 结论倾向 | 理由与代价 |
|---|---|---|
| **Adopt** `empyrical` / `ffn` 作为生产依赖 | **拒绝** | 两库均为纯计算封装，本批只需 3 个公式（逐期差、均值、标准差）；引入依赖 = 为本仓 `core/metrics.py` 制造第二真值源；**`empyrical` 末版 0.5.5（2020-10-13），约 6 年无发布**（Step 2 P2-1 订正：原「0.1.10 为末版」证伪——0.1.10 为 2016-08-29 历史版本） |
| **Adapter**：实现后与 OS-1/OS-2 函数口径对拍 | **采纳** | 沿用 P-015 隔离 venv 先例（`.venv-vbt`）——不新增生产依赖，仅对拍；对拍可写进 Step 9 测试或 `scripts/external_benchmark/` |
| **Fork** 其实现逻辑 | 不必要 | 公式为公开定义（AC-1/AC-2），Fork 会引入许可证与维护负担 |
| **Build**（本仓自建 3 个纯函数） | **采纳** | 与 `core/metrics.py` 单一真值源一致；`METRICS_METHOD` 口径声明可同步扩展 |

## 9. Step 2 复审要点（原预注册，复审已完成，留存）

1. **F-10 三处契约锁**是最大风险面：Step 2 须独立确认「哪些测试必须随批修改」以及修改是否构成契约弱化。
2. **K-2 的推论**须复核：代理基准与官方指数的偏离是否足以支撑「comparable 不得无条件 True」——若 DESIGN 选 (b) 方案（保留常量 False + per-run 字段），则 G-OA13-4 的「修复」口径需重写。
3. **F4 引用验证表（外部引用现已 ≥3 条，必须建表）**：待验证项已预先标注——
   - T1-1 GIPS **条款号未取证**（只能标「未验证（条目号）」）
   - AC-4 Grinold 1989 **卷期页码未取证**（标「元数据未完整」）→ **复审已升格补全，见 §10.1**
   - OS-2 `calc_tracking_error` **未取证**（不得出现在结论）→ **复审反向确证不存在**
   - OS-4 QuantStats **函数级未取证**（只作线索）→ **维持未验证**
4. **F3 降级链**已如实登记；P06 失败属探针缺陷，不构成仓内缺陷证据。
5. **外部复用面**：Step 5 须把 §8 四行写成 `决策: <Adopt|Adapter|Fork|Build>` 形态（v1.8.1 DC6 判据），并给源码级锚点（OS-1/OS-2 的函数签名 + 版本）。

> **证据分级自评**：E3 = 16 条（全部绑 `d88646a` 行号）；E2 = 7 个场景（含 1 次真实失败与修复）；外部来源 = **14 条表行（独立外部一手 12**：AC-1 与 T1-5 同文献、OS-3 属仓内锚点不计入——Step 2 P3-4 计数口径订正）；无 E5 进入结论。

---

## 10. Step 2 复审记录（2026-12-15，独立 agent 只读复审）

> **复审方式**：独立会话 general-purpose agent（非 Step 1 作者会话）；全部只读；探针以 `python -B` 重放保证仓内零写入；外部解析走 crossref-api / PyPI JSON API + sdist 解包 / 官方域 url-fetch / web-search——**LLM 记忆零承重**，每条状态绑定实际解析记录。

### 10.1 复审结论

**PASS-WITH-COMMENTS（0 P1 / 2 P2 / 12 P3）→ 放行 Step 3。**

| 复审面 | 结果 |
|---|---|
| A. E3 事实核对 | **16/16 PASS**（F-09 行号偏差 P3-1、F-05 措辞 P3-2、尾注 P3-3 三处已订正落回 §2） |
| B. E2 探针独立重放 | **7/7 零数值差异**（P02 数值逐项复核：等权=两列均值、加权=0.75A+0.25B 正确） |
| C. F4 引用验证表 | 14 行全绑解析记录（见 §4.3）；四项预标中两项维持未验证（T1-1 条款号、OS-4 函数级）、一项被源码**反向确证不存在**（OS-2 calc_tracking_error）、一项经 crossref **升格补全**（AC-4 → JPM 15(3):30-37, DOI `10.3905/jpm.1989.409211`） |
| D. 批判性审查 | K-1..K-4 来源链全部成立（K-3 独立来源 = Goodwin+Roll+Grinold+GIPS 共 4，AC-1/T1-5 合并计数）；归因扭曲扫描零发现；**契约锁「恰 2 处」独立复核成立**（tests 全目录 grep `== 5` 共 14 处，known_limitations 锁恰 2）；golden 零命中独立复核成立（16 文件两组关键词 0 命中）；U-OA13-1..7 倾向前提全部有据（U-3 的「逐期差分→均值/std」经 OS-1/OS-2 函数体逐字证实） |

### 10.2 P2 落回（两处，均已订正）

| ID | 发现 | 落回 |
|---|---|---|
| **P2-1** | §8 Adopt 行「empyrical 已多年无发布（0.1.10 为末版）」**证伪**：PyPI JSON 21 版，末版 **0.5.5**（2020-10-13），0.1.10 为 2016-08-29 历史版本 | §8 已改写「末版 0.5.5（2020-10-13），约 6 年无发布」；结论方向（拒绝 Adopt）不受影响 |
| **P2-2** | §4.1 OS-1 锚点两处版本级错配：0.1.10 sdist **无 `excess_sharpe`**（0.5.5 才引入）、**`alpha_beta` 非 0.1.10 FACTOR_STAT_FUNCS 成员**（0.1.10 = `[information_ratio, alpha, beta]`） | §4.1 OS-1 行已改写为「0.1.10 历史版本 + 版本差异警示」；核心锚点 `information_ratio(returns, factor_returns)` 在 0.1.10 成立，K-3 不受损 |

### 10.3 P3 落回（12 条全部处理）

| # | 发现 | 处置 |
|---|---|---|
| P3-1 | F-09 txt banner 行号实际 L393-395 | 已订正 §2 F-09 |
| P3-2 | F-05「无消费点」与 F-06 登记点张力 | 已加「无计算类消费」限定 |
| P3-3 | §2 尾注「porcelain 空」与实测不符 | 已改「仅 RESEARCH 自身未跟踪」 |
| P3-4 | 「外部 14 条」为表行数 | 已改「14 表行 / 独立外部一手 12」 |
| P3-5 | AC-2 月份 crossref = 1992-07-31 | 已订正 §4.2 |
| P3-6 | T1-4 页面带日期 2005-04-05 | 已在 §4.3 F4 表注明 |
| P3-7 | T1-2 发布日 2026-03-13 未直证 | 已在 §4.3 F4 表注明（施行日有旁证） |
| P3-8 | golden 16 = 递归口径（顶层 7 + 子目录 9） | §3.2 P04 读数按此理解，F-13 补记 |
| P3-9 | test_a13 L101 单真值源交叉锁未登记 | 已补进 U-OA13-5 行 |
| P3-10 | U-OA13-5(b) 隐含依赖 U-OA13-1(a) | 已显式声明 |
| P3-11 | AC-4 过保守标注 | crossref 升格补全（§4.2 / §4.3） |
| P3-12 | K-2 两文档源同属沪深 300 生态独立性弱 | 判定维持成立（内容一致互补）；DESIGN 选型时注意勿引用为「跨机构独立」 |

### 10.4 E4 盲区扫描声明（复审 agent 实测）

仓内 tests 全目录 grep `== 5` 共 **14 处**（known_limitations 锁恰 2 处）；全仓 grep `cfg.benchmark` 共 **15 处**（代码 2 + docs 13）；全仓 grep `create_benchmark_from_universe` 共 **16 处**（代码 4 + docs 12）；`tests/golden` 递归 **16** 个 JSON 双语关键词 0 命中；`core/metrics.py` 相对收益关键词 0 命中；`core/data.py` 38 处命中全为 pandas Index 用法。**未覆盖**：未运行 pytest（以探针重放为限）；`engine_v3_vector` 内部指标实现未逐行读（`cfg.benchmark` 0 命中已覆盖 V3 无接线侧面）。

### 10.5 E5 未覆盖清单（推测，禁止入结论）

① empyrical 0.5.5 中 `information_ratio` 去向（疑重命名/重构，未查 changelog）；② ffn 内部 std 的 ddof 选择未取到函数体全文（empyrical 0.1.10 用 ddof=1，**对拍时须防口径差异**）；③ T1-2 发布日 2026-03-13 可能为公告日。
