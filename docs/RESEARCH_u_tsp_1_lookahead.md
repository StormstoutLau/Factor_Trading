# RESEARCH — U-TSP-1 未来数据检查器（look-ahead 检测）Step 1 调研

> **批次**：U-TSP-1（P1，新模块 + 新脚本，纯增量）
> **日期**：2026-12-02
> **状态**：Step 1 调研完成；**Step 2 异构复审 PASS-WITH-COMMENTS（2026-12-02，独立 agent）**——C1-C17 全命中、0 阻断；6 项（2 P2 级 + 4 P3 级）已回写（见 §10）。**未写代码**
> **触发**：用户 2026-12-02「继续 U-TSP-1 前视检查器 P1」
> **上游**：[APPENDIX_tsp_reuse_analysis §3 P1-A](APPENDIX_tsp_reuse_analysis.md#L55-L73)；[PROGRESS §1.4 U-TSP-1](PROGRESS.md#L226)；P-061 trace 报告；P-059 场景库；P-051b M7 / P-051c O11

---

## 1. 问题陈述

当前仓库对「策略是否偷看未来数据」只有**声明式**与**单点实证**，没有通用机械化检测：

1. `core/validation.py` 的 `pit_data=False` 与 `known_limitations` 只是**能力声明**，不执行任何检查；
2. P-051b 的 `test_m7_no_lookahead_reads_history_only`（[tests/test_p051b_ts_momentum.py L89-105](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p051b_ts_momentum.py#L89-L105)）只验证 `TSMomentumStrategy` 一个策略「改 t−1 → 结果变、改价格 → 结果不变」；
3. P-051c 的 `test_o11_no_lookahead_on_future_prices`（[tests/test_p051c_oos.py L307-336](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p051c_oos.py#L307-L336)）只验证 `evaluate_strategy` 一个评估链路对 future rows 的扰动不敏感；
4. 用户自定义策略 / 自定义因子函数 / 外部接入的信号函数**没有任何自动检查**——前视泄漏只能靠人工审阅。

TSP 的做法（APPENDIX §3 P1-A）是「固定快照 → 选最多 3 个交易时点 → 删除截点后行情 + 扰动截点后数值 → 重算并比较截点及之前的历史特征/候选/信号/评分 → 六态结论」。本批目标：把这套方法落成**通用、可复现、可挂报告**的检测器，且明确声明能力边界（不是全时点无泄漏证明）。

---

## 2. 代码事实（C1-C17）

| ID | 事实 | 证据 |
|---|---|---|
| C1 | `core/validation.py` 仅有能力常量与 `known_limitations`（`PIT_SUPPORTED=False`），无执行器、无扫描函数 | [validation.py L16-27](file:///f:/Coding/Factor_Trading_v3.0/core/validation.py#L16-L27) |
| C2 | 前视检查仅两处单点实证：`test_m7_no_lookahead_reads_history_only`（策略层）与 `test_o11_no_lookahead_on_future_prices`（OOS 评估层），均不构成通用检测器 | [test_p051b_ts_momentum.py L89-105](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p051b_ts_momentum.py#L89-L105)；[test_p051c_oos.py L307-336](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p051c_oos.py#L307-L336) |
| C3 | **代码层**无 `core/lookahead.py`、无 `scripts/lookahead_check.py`、无任何模块读写 `lookahead.json`（grep 2026-12-02；`docs/APPENDIX_tsp_reuse_analysis.md` 仅**提议**该产物命名，不是已实现事实） | grep `lookahead\|look-ahead\|前视` 在 `.py` 中仅命中注释与 C2 两测试 |
| C4 | `marketview` 契约：`MarketView(date, signal, tradable, prices, returns, history)`；`history` 为截至**前一日**的 `close/high/low` 窗口（`[t-W, t-1]`，不含当日） | [strategy.py L111-125](file:///f:/Coding/Factor_Trading_v3.0/core/strategy.py#L111-L125) |
| C5 | `BacktestAdapter.views_from_data(dm, signal, tradable, returns_window, history_window)` 可从 `IDataManager` 组装逐日视图；`signals_frame` 逐日调用策略并物化目标权重矩阵 | [strategy.py L240-320](file:///f:/Coding/Factor_Trading_v3.0/core/strategy.py#L240-L320) |
| C6 | `IDataManager` 提供 `trade_dates` / `stock_codes` / `returns` / `get_adj_price(kind, adjustment_type)`；V2 成交口径为 `raw`（`legacy_adjustment` 除外） | [interfaces.py L27-120](file:///f:/Coding/Factor_Trading_v3.0/core/interfaces.py#L27-L120)；[engine_v2.py L832-836](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L832-L836) |
| C7 | P-059 场景库可直接作为 oracle：`build_scenario(spec)` 写 tmp 夹具、构造引擎并返回 `ScenarioRun`，其中 `root`/`engine`/`trade_dates` 可供检测器读取数据；`SCENARIOS` 共 18 条（S01-S14 + E01-E03） | [_scenarios_builder.py L206-260](file:///f:/Coding/Factor_Trading_v3.0/tests/_scenarios_builder.py#L206-L260)；[_scenarios_cases.py L726-732](file:///f:/Coding/Factor_Trading_v3.0/tests/_scenarios_cases.py#L726-L732) |
| C8 | `scripts/trace_report.py` 现有四段渲染（摘要 / 热力 / 日视图 / 单票时间轴），`render_html` 为纯同步字符串拼接；报告硬约束：只读、无网络、无时间戳、字节确定 | [trace_report.py L441-466](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L441-L466)；[test_p061_trace_report.py L347-354](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p061_trace_report.py#L347-L354) |
| C9 | `trace_report.analyze(run_dir)` 两级产物语义：核心四文件缺失 → `exit 1`；辅助产物缺失只进 `missing[]` / `degraded`，`exit 0`；`--check` 只输出 JSON 不写 HTML | [trace_report.py L138-228](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L138-L228)、[L469-509](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L469-L509) |
| C10 | `AUX_FILES` 固定四件（`manifest.json` / `portfolio_snapshots.csv` / `trades.csv` / `pending_order_events.csv`）；`_scan_aux` 会把缺失项写入 `missing[]`，并给特定项追加 `degraded`（`run_identity` 等） | [trace_report.py L47-52](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L47-L52)、[L85-100](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L85-L100) |
| C11 | `core/change_report.py` 的残差容差为 `RESIDUAL_TOL = 1e-8`（P-061 对齐口径）；本批 TSP 口径为 `rtol=1e-6, atol=1e-7`，两者用途不同（对齐残差 vs 前视重算比较），不得混用常量 | [change_report.py L18](file:///f:/Coding/Factor_Trading_v3.0/core/change_report.py#L18)；APPENDIX §3 P1-A 第 5 条 |
| C12 | 项目内脚本 CLI 风格：`REPO_ROOT` 插入 `sys.path`、`main(argv: Sequence[str] \| None = None) -> int`、`sys.exit(main())`；`verify_scenario.py` 用 `return 2` 表示输入/执行错误 | [verify_scenario.py L29-33](file:///f:/Coding/Factor_Trading_v3.0/scripts/verify_scenario.py#L29-L33)、[L109-165](file:///f:/Coding/Factor_Trading_v3.0/scripts/verify_scenario.py#L109-L165) |
| C13 | importlinter 契约：`core` 是最底层，**不得**依赖 `strategies` / `live` / `services`；新模块放 `core/` 只能依赖标准库/numpy/pandas | [pyproject.toml L104-132](file:///f:/Coding/Factor_Trading_v3.0/pyproject.toml#L104-L132) |
| C14 | 数据夹具基建 `tests/_synth_fixture.write_price_fixture` 可直接生成 `close/open/high/low` pkl（tmp 目录），供检测器 CLI/测试构造数据；`DataManager` 从 `data_dir` 读取同一套文件 | [_synth_fixture.py L38-85](file:///f:/Coding/Factor_Trading_v3.0/tests/_synth_fixture.py#L38-L85)；[data.py](file:///f:/Coding/Factor_Trading_v3.0/core/data.py) |
| C15 | `manifest.input_fingerprint` 明确声明「不是全量行情备份，不能恢复旧数据或自动重放」；因此检测器只能基于调用方传入的当前数据做**同进程内**对比 | [manifest.py L1-8](file:///f:/Coding/Factor_Trading_v3.0/core/manifest.py#L1-L8)；PROGRESS U-TSP-2 |
| C16 | HTML 确定性测试会两次运行并比较 `trace.html` **逐字节**相等；因此第五段若渲染 `recomputed_at`/当前时间会破坏确定性 | [test_p061_trace_report.py L347-354](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p061_trace_report.py#L347-L354) |
| C17 | `scripts/trace_report.py` 的 `analyze()` 返回 `(payload, frames, core_ok)`，payload 键集被 `--check` 与 `missing.json` 复用；新增 lookahead 字段必须在「核心缺失」早退路径上也可缺省 | [trace_report.py L138-162](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L138-L162) |

---

## 3. 缺口清单（G-UT1-1..10）

| ID | 缺口 | 影响 | 严重度 |
|---|---|---|---|
| **G-UT1-1** | 无通用前视检测器（仅两处单策略/单链路实证） | 自定义策略/因子函数的前视泄漏只能人工发现 | **P1（本批主目标）** |
| G-UT1-2 | 策略层已有 `MarketView` 只读契约，但**无**「数据 dict + 数值信号函数」的通用契约：外部因子/信号函数无法在不构造完整 `IDataManager` 的情况下接入检测器 | 检测器无法复用现有策略/因子代码 | P1 |
| G-UT1-3 | 无六态结论、差异采样上限、浮点容差与 NaN 语义 | 结论口径不统一；微小浮点差异误报/漏报 | P2 |
| G-UT1-4 | 无「同输入复算」区分前视依赖与非确定性/有状态函数 | 把随机策略误判为前视 | P2 |
| G-UT1-5 | 无「不记为通过」语义（缺字段/重算异常/无可切分时点） | 检查失败被误当通过，制造过度承诺 | P2 |
| G-UT1-6 | 无报告产物与可视化（`lookahead.json` + trace_report 第五段） | 检查结果不可审计、不可复核 | P2 |
| G-UT1-7 | 无 CLI 入口（数据目录 → 检查 → 报告/退出码） | 无法在 CI/人工复核中执行 | P2 |
| G-UT1-8 | 无能力边界声明（「不是全时点无泄漏证明」） | 消费者可能把抽样检查当安全证明 | P2 |
| G-UT1-9 | 与 P-059 oracle 未接线 | 检测器自身正确性无独立锚点 | P2 |
| G-UT1-10 | 运行期数据变化检查（U-TSP-3）不在本批 | 检测器只覆盖策略/信号函数，不覆盖数据被替换 | 本批范围外（登记） |

---

## 4. 方案选项

| 方案 | 做法 | 优点 | 致命问题 | 结论 |
|---|---|---|---|---|
| **M-A 纯函数检测器 + 独立 CLI + 报告第五段（推荐）** | 新增 `core/lookahead.py`（无 I/O 纯函数）；新增 `scripts/lookahead_check.py`（加载数据 → 调用检测器 → 写 `lookahead.json` + 退出码）；`scripts/trace_report.py` 读取可选 `lookahead.json` 渲染第五段 | 零引擎改动、零默认行为变化；可被库内测试/第三方脚本直接调用；报告可审计 | 需要冻结输入契约与状态机 | **推荐** |
| M-B 仅模块（无 CLI/报告） | 只交付 `core/lookahead.py` + 测试 | 最小 | 无法在真实数据/CI 中执行，报告不可见；U-TSP-1 缺口未闭合 | 否决（不满足「可复核」目标） |
| M-C 引擎内建自动检查 | 每次 `engine.run()` 自动对策略做前视检测 | 全自动 | 需要引擎持有信号函数与数据快照，改变 run 语义/耗时；`scores` 模式引擎内部无策略对象；默认行为变化 | 否决（超出本批，且与 P-061 只读 seam 设计冲突） |

---

## 5. 关键裁决项（U-UT1-1..14，建议值待 Step 3 定案）

| ID | 问题 | 建议 |
|---|---|---|
| U-UT1-1 | 检测器输入契约 | `check_lookahead(data: Mapping[str, pd.DataFrame], signal_fn: Callable[[Mapping[str, pd.DataFrame], pd.Timestamp], SeriesLike], cut_points, *, rtol=1e-6, atol=1e-7, max_differences=5) -> LookaheadReport`；`data` 至少含 `close`（键不限，函数自行取用） |
| U-UT1-2 | `signal_fn` 语义 | 返回截点当日的可比对象（`pd.Series` / `Mapping[str, float]` / `None`）；只允许依赖入参（绕过入参直接读盘的函数不在覆盖范围，写入边界声明） |
| U-UT1-3 | 两种扰动变体（**始终都跑**） | **delete**：截断 `index > cut` 的行；**perturb**：`index > cut` 中**有限且非零**的数值乘固定乘子 `1.5`（确定性，无随机）；`0` / `NaN` / `±inf` 保持原值（删除变体仍覆盖长度/索引依赖） |
| U-UT1-4 | 截点选择 | 默认最多 **3** 个；显式 `cut_points` 升序去重并校验在 `data` 索引内；未显式时在「至少 1 个未来行」的日期中等距取（`numpy.linspace` 索引），确定性 |
| U-UT1-5 | 比较口径 | 索引并集对齐；`NaN==NaN`；`rtol/atol` 独立常量；一个 NaN 一个数值 → 差异；差异最多留 5 条/截点（TSP 口径） |
| U-UT1-6 | 六态结论**与「不记为通过」语义** | `no_difference` / `detected` / `insufficient_data` / `error` / `partial` / `cancelled`；**只有 `no_difference` 记为通过**；缺字段、重算异常、无可用截点、取消均不通过；CLI 对非 `no_difference` 一律非零退出 |
| U-UT1-7 | 非确定性区分 | 任一截点出现差异时，用**完全相同输入**重算 baseline；若两次 baseline 不等 → `error`（`reason="nondeterministic"`），不计 `detected` |
| U-UT1-8 | 状态优先级 | `detected` > `partial` > `error` > `insufficient_data` > `no_difference`；`cancelled` 仅由 `KeyboardInterrupt` 产生（CLI 捕获） |
| U-UT1-9 | 报告 schema | `schema_version` / `status` / `boundary` / `tolerance` / `cut_points` / `checked` / `failed` / `skipped[]` / `differences[]` / `recomputed_at` / `method`；JSON 可序列化 |
| U-UT1-10 | 产物位置 | `lookahead.json` 与 `alignment.json` 同级，但**不加入** `AUX_FILES` / `CORE_FILES`：缺失不进 `missing[]`、不影响 `exit_code`；`analyze()` payload 增 `lookahead: dict \| None`（核心缺失早退路径也置 `None`） |
| U-UT1-11 | CLI | `python scripts/lookahead_check.py --data-dir DIR --signal "module:fn" [--cut DATE ...] [--max-points 3] [--out DIR] [--json]`；`module:fn` 为**单个 argv token**（PowerShell 加引号）；退出码：`0` no_difference / `1` detected / `2` 其余非通过 / `130` cancelled |
| U-UT1-12 | 第五段渲染 | 只读 `lookahead.json`；**不渲染 `recomputed_at`**（该字段仅留在 JSON 供审计）；不渲染运行时间；HTML 仍离线、无 `http(s)://`、无 `<script src>`，保持字节确定性 |
| U-UT1-13 | 零行为 | 不修改 `core/engine_v2.py` / `core/config.py` / CLI 主命令；新增模块与脚本；`trace_report.py` 在无 `lookahead.json` 时仅多一段「未采集」说明 |
| U-UT1-14 | 测试与 oracle | 单元：契约/比较/状态机/CLI；oracle：P-059 S01 夹具 + 安全函数 → `no_difference`、泄漏函数 → `detected`；不修改 P-059 场景声明 |

---

## 6. 影响面与兼容性

| 面 | 影响 | 保护 |
|---|---|---|
| 引擎/回测行为 | 零改动（不 import 引擎） | 不触碰 `core/engine_v2.py` |
| 默认 CLI | 无新增参数到既有 `cli.py` | 只新增独立脚本 |
| trace_report | 无 `lookahead.json` 时多一段「未采集」；`--check` JSON 增 `lookahead` 键（`null`） | 既有测试断言均为「包含式」，不断言精确键集；`exit_code` 语义不变 |
| HTML | 第五段为纯文本表格；无时间戳/无外链 | 字节确定性测试（T-C08）续跑 |
| 依赖 | 仅 pandas/numpy/标准库 | 零新增依赖 |
| importlinter | `core/lookahead.py` 只依赖标准库/numpy/pandas | C2 契约 |
| golden/p059 | 零重录 | 未触碰引擎与场景 |

---

## 7. 门禁基线（2026-12-02，HEAD `de64cf7`）

| 门禁 | 当前读数 |
|---|---|
| pytest collect | **1625** |
| 全量 | **1624 passed + 1 skipped**（`MPLBACKEND=Agg`） |
| mypy（CI 同口径 14 目录） | **165 files, 0 errors** |
| golden | **22** |
| `-k p059` | **63** |
| black | **340** |
| lint-imports | **3 kept / 0 broken** |
| `uv lock --check` | exit 0（139 packages） |

> 预估变更后：collect **+27 例**（DESIGN 冻结 27 → 1652）、mypy **+2 files**（`core/lookahead.py` + `scripts/lookahead_check.py` → 167）、black **+3**（模块 / CLI / 测试 → 343）。

---

## 8. 下一步

1. Step 2：调研文档**异构复审**（独立 agent，逐条核对 C1-C17 / G / M / U）；
2. Step 3：DESIGN —— 冻结输入契约、状态机、报告 schema、CLI 退出码、trace_report 第五段与测试映射；
3. 未写代码、未提交。

---

## 9. 观测项（非本批范围，登记备查）

| # | 观察 | 来源 |
|---|---|---|
| O-UT1-1 | `core/strategy.MarketView.history` 只到 t−1，但策略可持有外部 `dm` 引用绕过视图直接读未来数据；检测器只能覆盖「函数依赖入参」的场景 | C4/C5 |
| O-UT1-2 | `trace_report --check` 的 `exit_code` 只由 alignment residual/counts 决定；前视检测结果不应静默混入该退出码（避免改变 P-061 CI 语义） | C9 |
| O-UT1-3 | TSP 的「取消」态在本项目 CLI 中只有 `KeyboardInterrupt` 一种来源；库函数调用不提供取消回调 | U-UT1-8 |
| O-UT1-4 | P-059 S01 为 5 日短夹具，截点只能取中间日；不影响 oracle 判定，但差异样本上限 5 条需在测试中恰界验证 | C7 |
| O-UT1-5 | 运行期数据变化检查（`manifest` 首尾指纹）归 U-TSP-3，本批不实现 | PROGRESS U-TSP-3 |

---

## 10. Step 2 异构复审记录（2026-12-02）

- **方式**：独立 agent（未参与 Step 1 撰写），只读核对 C1-C17 / G / M / U。
- **结论**：**PASS-WITH-COMMENTS**，0 阻断；C1-C17 全部命中代码事实。6 项回写：
  1. P1（表述）C3「全仓无引用」易与 APPENDIX 提议混淆 → 改为「**代码层**无实现；APPENDIX 仅为提议命名」。
  2. P1（表述）G-UT1-2 称「无契约」过宽 → 改为「策略层已有 `MarketView`，但无数据 dict + 数值信号函数的通用契约」。
  3. P2 U-UT1-3 补充 `perturb` 对 `0/NaN/±inf` 的边界：保持原值，仅对有限非零值 ×1.5；两种变体始终都跑。
  4. P2 U-UT1-10 明确 `lookahead.json` 不加入 `AUX_FILES`/`CORE_FILES`，缺失不进 `missing[]`；payload 增 `lookahead: null` 且核心缺失早退路径同样置空。
  5. P2 U-UT1-11 明确 `module:fn` 为单个 argv token（PowerShell 加引号），避免冒号解析歧义。
  6. P3 联动修正：U-UT1-6 增「只有 `no_difference` 记为通过」；U-UT1-12 禁止在 HTML 渲染 `recomputed_at`，该字段只留 JSON；C16/C17 的确定性约束在 U-UT1-12 显式承接。
- **补充确认**：`trace_report.analyze()` 的核心缺失早退路径（[L138-151](file:///f:/Coding/Factor_Trading_v3.0/scripts/trace_report.py#L138-L151)）只需在 `_missing_payload()` 增加默认键即可兼容；P-059 S01（5 日）默认 3 截点可行（至少 1 个未来行的日期有 4 个）。
- **下一步**：Step 3 DESIGN 冻结契约/状态机/schema/CLI/测试映射。
