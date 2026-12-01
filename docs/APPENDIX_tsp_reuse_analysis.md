# APPENDIX：TSP（tick-stock-panel）可复用性分析

> **对象**：`shy3130/tick-stock-panel`（TSP / Tick Stock Panel）——自托管 A 股量化工作台
> **核验时间**：2026-11-27（文档级核验：README + `docs/backtest-evidence.md` + `packages/tivelo-backtest/README.md` + `docs/mining.md`；**未读源码**，凡实现细节均标「文档声明级」）
> **用途**：评估对本项目（Factor_Trading_v3.0）的可吸收部分，作为后续批次立项输入。
> **立项状态（2026-11-27）**：已登记台账 **U-TSP-1**（未来数据检查器，**P1** / T1 独立批次）、**U-TSP-2**（便携快照 `available_at`，P2 条件触发）、**U-TSP-3**（时序断言 + 运行期数据变化检查，P3 小批）；嵌套 walk-forward 落地参考已并入 **U-P051b-11**（P2）/ **U-P051b-8**（P3）。台账见 [PROGRESS §1.4](PROGRESS.md)。

---

## 1. 项目画像

| 维度 | 事实 | 来源 |
|------|------|------|
| 定位 | 自托管 · 零运维 · 核心能力开放成接口的可扩展 A 股量化工作台（个人量化中枢：策略 / 回测 / 监控 / 因子挖掘 / AI 助手） | README |
| 作者 / 许可 | shy3130；主体 **MIT**，但 **Tivelo 自有实现为 PolyForm Noncommercial 1.0.0**（商用需单独书面授权） | README「许可与数据」 |
| 规模 | GitHub 约 **4.5k–5.1k stars / 1.0k–1.3k forks**（第三方站点快照，时点不一） | 搜索结果 |
| 后端 | Python 3.11+ · FastAPI · **Polars 1.44**（Rust 列式内核）· DuckDB · Parquet · 可选 Numba JIT | README |
| 前端 | React 18 + TypeScript · TanStack Query · **TradingView Lightweight Charts** · dnd-kit | README |
| 形态 | Docker 单容器 `ghcr.io/shy3130/tick-stock-panel:latest`（端口 3018）· 桌面安装包 · 源码运行 | README |
| 自研引擎 | **Tivelo Data**（采集/校验/版本发布/快照）+ **Tivelo Backtest**（撮合与记账） | README / packages |

**架构一句话**：面板（工作台）负责会话、配置与研究任务编排；Tivelo 两个引擎负责数据版本与回测记账；插件契约层（数据源 YAML/ZIP、策略 JSON/ZIP、图表指标 JSON、Page Pack SDK、后端 `extension.yaml`、签名引擎 ZIP）负责扩展；Open API + MCP + Token 权限网关负责对外暴露。

---

## 2. 与本项目的能力对照

> 本项目侧证据均为库内已冻结能力（批次号可追溯）。TSP 侧为**文档声明**。

| # | 能力面 | TSP | 本项目 | 差距判定 |
|---|--------|-----|--------|---------|
| 1 | **未来数据检查（截点重算）** | 固定快照 + 最多 3 个实际交易时点；删除截点后行情、扰动截点后数值，重算后比较历史特征/候选/信号/评分；六态结论（抽样未发现差异 / 检测到变化 / 数据不足 / 检查错误 / 部分未完成 / 取消）；浮点容差 `rtol=1e-6, atol=1e-7`；每次重算最多留 5 条差异示例 | `core/validation.py` 为**声明式**能力常量 + `known_limitations`；P-051b I12 为**局部实证**（M7/V7 前视检查）；**无通用机械化检测器** | ⭐ **实质缺口** |
| 2 | **信号-成交时序核对** | 单独核对已完成交易：信号日不得晚于成交日；次日开盘口径下「成交必须晚于信号日」；异常在页面与报告单独标出，不修改成交结果 | P-061 `trace_order.create_date` / `execute_date` 已有字段，T-D01 仅断言「五问可答」，**无时序断言门禁** | ⭐ 可低成本补齐 |
| 3 | **回测证据报告**（`backtest_runs/<run_id>.json`） | 逐项记录：本地标准化数据 SHA-256 + 字段指纹 + 行数 + 时间范围（区分股票/ETF）、辅助数据（股本/公告/环境/基准）、过滤条件与过滤数据版本、策略/叠加子策略/定义目录内容指纹、有效运行配置 + 独立参数指纹、应用/核心代码/Python/Polars/NumPy 版本 + 组合指纹、运行期间是否变化 | `core/manifest.py` 已有 git commit/dirty + config 全字段 + 数据 sha256 + 环境 + `input_fingerprint`；`core/change_report.py` 有两轮差分归因（residual < 1e-8） | 结构相近；**缺「运行期间变化」检查与「组合指纹」** |
| 4 | **便携快照（可重放）** | `PortableSnapshotReader`：清单引用 + 内容寻址路径 + 文件摘要 + 行数 + UTC/十进制物理类型 + 必填空值 + 来源/价格基准校验；**按 `available_at` 选择可知的最新修订**，检查冲突后再处理有效期/取消/未完成；`prepare()` 共享只读缓冲；拒绝符号链接；查询期文件变更即失败 | `input_fingerprint` 明确声明「**不是全量行情备份**，不能凭指纹恢复旧数据或自动重放」（P-011 边界）；P-042 有 `data_fingerprint()` | ⭐ **最大结构缺口** |
| 5 | **PIT（point-in-time）修订模型** | `available_at` 可知时间 + 历史修订选择 + 有效期；财务因子严格「公告次一交易日起生效」，无数据一律空值并剔除、绝不填 0、全无数据返回明确错误 | P-039 修 adj_factor 覆盖（`reindex→ffill→reindex`）；P-012 有复权三口径 / 掩码时点；PIT 为**声明式**（`known_limitations`），无修订选择层 | 缺口，但需外部数据源支持 |
| 6 | **声明式策略（受控 JSON 程序）** | `compile_daily_signals`：≤256 个日线定义 × ≤8 条 AND 条件；固定因子目录预编译；`warmup_bars` 推导；严格准入（拒重复 ID/覆盖输入列/非整数偏移/未知字段/未排序主键）；「语法限制不等于安全沙箱」明确声明 | P-044 `Strategy` Protocol（Python 类）+ `code_hash`；P-051b 四模板为 Python 类 | 路线差异；我们偏「可信 Python」，TSP 偏「受控声明式」 |
| 7 | **嵌套 walk-forward + 晋级门槛** | inner 训练折学方向/统计/去重/搜索 → inner test 选候选 → outer train 重训 → **outer test 仅一次**；purge 30 交易日 + embargo；`selected`/`cross`/`benchmark` 三类证据行；发布门槛（≥2 有效折 / 正收益折 ≥2/3 / OOS Sharpe ≥0.5 / MDD 不劣于 −25% / 交易数 ≥60）；稳健分 `0.6×中位 + 0.4×最差` | P-051c 已有 walk-forward + 晋级门（`core/lifecycle.py` / `core/oos.py`）+ 三段式（IS/OOS/segmented）；**无 inner/outer 嵌套、无 purge/embargo、无 cross 补评、无稳健分** | ⭐ **强互补**（直接对应我方两个 pending 台账项） |
| 8 | **参数网格共享行情面板** | 15 组参数 A/B：逐组独立准备 **19.47s** vs 共享面板 + 矩阵编码 **6.19s**（**−68%**），逐笔成交与统计一致；矩阵只读、可多次试验 | `estimate_cov` 单次 Σ 复用（P-046a）；无参数网格批跑层 | 性能工程可借鉴 |
| 9 | **策略封存 + 版本引用** | `seal` / `seal-legacy-*`：策略落为独立定义（ID + version + 摘要 + 参数默认值）；组合策略用 `DefinitionBundle.reference()` 记子策略 ID/版本/摘要/固定参数 | P-044 `code_hash`（源码 sha256 前 12 hex）；无「组合 → 子策略」版本化引用结构 | 缺口（多策略组合时才需要） |
| 10 | **兼容层三分** | `legacy`（`legacy.tsp.v1` 口径，冻结）/ `account`（新精确账户内核）/ `daily`（严格日线参考入口）；新严格研究走快照 + 归档 | 我们直接演进 `core/execution.py` / `core/tracker.py`（P-050）+ golden 受控重录 | 路线差异；我们靠 golden 锁口径 |
| 11 | **扩展契约体系** | 数据源 HTTP YAML / Provider ZIP；扩展数据表；策略/信号/因子 JSON+ZIP；图表指标 JSON；Page Pack SDK；后端 `extension.yaml`；签名引擎 ZIP；「设置 → 导入与备份」预览确认 | P-042 `DataProvider` 端口（内部 DI，非插件）；P-054 services；P-055 模块化单体 | 缺口（若做「平台化」才需要） |
| 12 | **任务隔离与单飞** | 挖掘走 `spawn` 子进程，不在请求/回调线程；共享重任务限流容量 2；**明确「多 worker Uvicorn 不支持」**，需 OS 文件锁或外部协调器；周度 claim 幂等 | P-054「单 writer + N reader」；P-055 部署化模块化单体 + 运行时约束 | 口径高度一致，**互为印证** |
| 13 | **性能/内存门槛** | 挖掘：峰值 RSS ≤1.5 GiB + 统计增强耗时 ≤30%；变体不写共享缓存、报告不进缓存键 | P-061 T-D04：trace 增量 <10%（3 轮取最小值） | 思路一致 |
| 14 | **撮合与多资产** | 文档自述「**并非完整多市场规则执行器**」；`legacy` 保留旧撮合；A 股 T+1 / 涨跌停 / 费用 / 滑点 | P-050 期货保证金 / 逐日无负债结算 / 强平 / 换月 + 股票负持仓；P-053 `ledger` + `reconcile` | **我方更深** |
| 15 | **组合优化** | 文档仅见「因子排名 + 权重精调网格（≤64 变体）」；无 BL/HRP/ERC/约束投影 | P-046a/b/c：MVO / BL（Woodbury）/ HRP / ERC（凸回退）/ Kelly / MaxSharpe + 行业上限投影 + 约束不变量 | **我方更深** |
| 16 | **实盘安全** | 模拟盘（`paper_execution`）+ 监控告警 | P-052 五 Guard + kill switch + 账户熔断 + 合规报告（含 20 年记录保存口径） | **我方更深** |
| 17 | **测试体系** | 文档口径「后端全量 876 passed, 24 warnings；挖掘相关 145 项；前端 TS + 生产构建」 | P-059 场景库（18 条 / L1-L7 / 10 断言原语 / 变质关系）+ golden 22 + P-060a 模块级 + P-061 trace；collect **1594** | **我方更体系化** |
| 18 | **可视化** | React + **TradingView Lightweight Charts** + TanStack Query；Page Pack SDK | P-061 单文件离线 HTML（内联 SVG）；Streamlit 5 页为 demo（G-09）；**U-P061-10 已裁决不引入 Lightweight Charts** | 路线差异；如需升级可复议 |

---

## 3. 可吸收清单（按价值 × 成本排序）

### P1-A：未来数据检查器（look-ahead 检查）→ 建议独立批次

**TSP 做法**（`docs/backtest-evidence.md`「时间检查」）：
1. 固定本次数据快照、策略参数、标的集合、预热起点；
2. 选最多 3 个实际交易时点（分钟策略按日 + 日内截点）；
3. **分别删除截点后的行情 + 扰动截点后的数值**，重算，比较截点及之前的历史特征 / 候选 / 买卖信号 / 评分；
4. 若变化，再用完全相同的输入复算基线 → 区分「未来数据依赖」与「非确定性 / 带状态策略」；
5. 浮点容差 `rtol=1e-6, atol=1e-7`，空值=空值；
6. 六态结论，缺字段 / 重算异常 / 无可切分时点**均不记为通过**；
7. 只标记、不擅自修改用户策略；报告写「这不是全时点无泄漏证明」。

**我方缺口**：`core/validation.py` 只有能力声明，没有执行器；P-051b 的 I12 只是单个场景的实证。

**落地建议**：
- 新模块 `core/lookahead.py`（纯函数）：输入「数据切片器 + 信号函数 + 截点列表」，输出结构化报告（`status` / `differences[]` / `recomputed_at` / `tolerance`）；
- 与 P-061 结合：差异可挂到 `alignment.json` 同级（`lookahead.json`），由 `scripts/trace_report.py` 渲染成第五段；
- 复用 P-059 场景库做 oracle（前视场景应报 `detected`，正常场景应报 `no_difference`）；
- 门禁：新增 2-3 例（红：故意用未来数据 → 必报 detected；绿：正常策略 → no_difference）。
- **注意**：必须照抄 TSP 的能力边界声明（「不是无泄漏证明」），否则会制造新的过度承诺。

### P1-B：信号-成交时序断言（低成本高收益）

**TSP 做法**：单独核对已完成交易，信号日 ≤ 成交日；次日开盘口径下严格小于。

**我方现状**：P-061 `trace_order.csv` 已有 `create_date` / `execute_date`，但无断言。

**落地建议（极小改动）**：
- `scripts/trace_report.py --check` 增一条机械校验：所有 `status=filled` 的行满足 `execute_date >= create_date`（次日开盘口径为 `>`）；
- 违反即 `exit 1`（与 alignment residual 同级）；
- 在 `tests/test_p061_trace_report.py` 加 1 例（构造 create=execute 的非法样本 → 必失败）。
- 这属于 P-061 的「后续加固」，可并入 P-060c 或单独 P3 批。

### P1-C：嵌套 walk-forward + purge/embargo + 三类证据行

**TSP 做法**（`docs/mining.md`）：
- inner train 学方向/统计/相关去重/组合搜索 → inner test 选候选 → **outer train 重训** → outer test **仅一次**；
- 训练/测试间 **purge 默认 30 交易日** + embargo；
- 每个候选的逐折证据分三类：`selected`（本折胜出）/ `cross`（其他折胜出后在本折补评）/ `benchmark`（对照策略独立评估，不占候选名额）；
- 稳健分 `0.6×中位 + 0.4×最差`；权重精调 stage1（外层测试窗）→ stage2（全窗复验），退化 >20% 即放弃；
- 发布门槛五项（≥2 有效折 / 正收益折 ≥2/3 / OOS Sharpe ≥0.5 / MDD ≥−25% / 交易数 ≥60）；
- 任何 fold 缺数据记 `skipped` + 原因，指标缺失返回 `null` **不显示为 0**。

**我方对位**：P-051c 已有 `core/oos.py`（OOS 绩效产出器）+ `core/lifecycle.py`（晋级门）+ `core/virtual_account.py`。缺：inner/outer 嵌套、purge/embargo、cross 补评、稳健分。

**直接对应的我方台账**：
- **U-P051b-11**（选择偏差机制 §14 M1-M8 落地批次）——TSP 的嵌套结构 + 三类证据行正是 M 系的工程化答案；
- **U-P051b-8**（trial 登记 `n_trials`）——TSP 的「算法版本号升级进数据指纹 + 周度 claim 幂等」提供了一种登记范式。

**落地建议**：立项时把「嵌套 + purge/embargo + cross 补评」作为 P-051c 的**增量批次**（不是重写），并把「稳健分」作为 `core/oos.py` 的新增评分函数（纯函数，易测）。

### P2-A：便携快照 / `available_at` 修订选择（结构最大，成本最高）

**TSP 做法**：内容寻址 + 清单 + 摘要 + 物理类型 + `available_at` 选「可知的最新修订」+ `prepare()` 共享只读缓冲 + 拒绝符号链接。

**我方现状**：`input_fingerprint` 已明确「不可恢复旧数据」。

**判断**：这是**数据平台级**改造，涉及数据层（P-039/P-042 已冻结）、存储格式、golden 夹具。**不建议现在做**。触发条件应设为「需要对外发布可复现研究结论」或「需要第三方复核回测」——与总纲 U-2（DSR/PBO）触发条件同类。

**可以先吸收的最小件**：在 `manifest.json` 增 `data_available_at`（本次实际读取的数据版本时点）与「运行期间数据是否变化」检查（TSP 的「检查报告、核心回测统计及策略定义在运行期间是否发生变化」）。后者只需在 run 首尾各取一次指纹比对，成本极低。

### P2-B：参数网格共享行情面板（性能工程）

**TSP 实测**：15 组参数 19.47s → 6.19s（−68%）。

**我方现状**：无参数网格批跑层（P-060c 才做覆盖率快照）。

**落地建议**：若后续做「参数敏感性」或「稳健优化」，参考其「矩阵编码只读 + 复用」思路，不必引入 Polars（我方 numpy 矩阵已够）。

### P3：扩展契约体系 / Page Pack SDK

仅在「把本项目做成平台」时才有价值。当前 P-054/P-055 的 services + 模块化单体已满足内部使用，**不建议**引入插件 ZIP / SDK 体系（会显著扩大维护面）。

---

## 4. 不建议吸收

| 项 | 原因 |
|----|------|
| **Tivelo 自有实现代码** | **PolyForm Noncommercial 1.0.0**，商用需书面授权；主体 MIT 不覆盖 Tivelo 部分。**只可吸收公开文档中的设计思想，不可复制其实现。** |
| **Lightweight Charts 前端** | 与 **U-P061-10 已裁决「不引入」** 冲突；单文件离线 HTML 更符合当前定位（无前端构建链）。如需升级应单独立项复议。 |
| **Polars 替换 pandas** | 我方 P-042 数据契约、P-059 场景库、golden 夹具全部基于 pandas；替换成本远超收益，且 TSP 的 −68% 主要来自「共享矩阵」而非 Polars 本身。 |
| **DuckDB 直读** | 与 U-P005-1 裁决一致（条件触发，当前零数据量），无新增理由。 |
| **插件 ZIP 生态** | 见 P3 上述。 |
| **多 worker 部署** | TSP 自述「多 worker Uvicorn 不支持挖掘单飞」——与我方 P-054 单 writer 约束同源，无需借鉴，反证我方选择正确。 |

---

## 5. 结论

**TSP 的价值集中在「研究可复核性」的工程化**，恰好覆盖我方 P-061 之后的三块空白：

1. **前视泄漏的机械化检测**（我方只有声明 + 单场景实证）→ P1-A，独立批次；
2. **嵌套 walk-forward + purge/embargo + 三类证据行**（我方只有单层 walk-forward）→ P1-C，直接落地 **U-P051b-11** 与 **U-P051b-8**；
3. **信号-成交时序校验**（我方有字段无断言）→ P1-B，可并入 P-060c。

**TSP 在交易与组合层面明显弱于本项目**（撮合仅 A 股日线兼容口径、无期货/期权账目、无 BL/HRP/ERC、无实盘安全闸门），因此**不存在「整体迁移」的理由**，只有「设计思想吸收」。

**许可红线**：任何复用必须先分清 MIT 主体与 PolyForm Tivelo 部分；设计思想可学，代码不可复制。

---

## 6. 建议的立项顺序（若用户批准）

| 顺序 | 事项 | 形态 | 关联台账 |
|------|------|------|---------|
| 1 | 信号-成交时序断言 + 「运行期间数据是否变化」检查 | P-061 加固（P3 小批，2 例） | P-061 / P-060c 可合并 |
| 2 | 未来数据检查器 `core/lookahead.py` | 独立批次（T1，RESEARCH→DESIGN→IMPL→CHECKLIST） | 新建 U-TSP-1 |
| 3 | 嵌套 walk-forward + purge/embargo + 稳健分 | 增量批次（P-051c 续） | **U-P051b-11 / U-P051b-8** |
| 4 | 便携快照 / `available_at` 修订模型 | 挂起（条件触发） | 新建 U-TSP-2 |

---

## 附：外部来源

- 仓库：`https://github.com/shy3130/tick-stock-panel`
- 回测证据：`docs/backtest-evidence.md`
- Tivelo Backtest：`packages/tivelo-backtest/README.md`
- 因子与策略挖掘：`docs/mining.md`
- 数据与市场接入：`docs/engine-platform/data-and-market-contracts.md`
- 官网：`https://tsp.shy313.com/`
