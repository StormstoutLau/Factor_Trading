# DESIGN — P-064c：校正深化（M4 收益 sidecar + `N_eff` + M5 路线②不取最大；M6/M8 延后或流程）（Step 3）

> **批次**：P-064c（P-064 三批拆分之第三批；U-1 用户裁决 2026-12-16 = B1c；承接 U-P051b-11）
> **日期**：2026-12-16
> **状态**：**Step 3-4 完成（2026-12-16）；下游 Step 8 一致性校验 PASS（0 P1 / 0 P2 / 3 P3 全落回，CHECKLIST §11）；下游 Step 9 TDD 落码完成（CHECKLIST §10：24 passed / collect 2038 / 全量 2037+1 skipped / mypy 178·0 / black 384 / T-R 137 / golden 25）；下游 Step 10 独立审查验收完成（独立只读子代理 ADD 审计 **PASS-WITH-COMMENTS**：0 P1 / 2 P2 / 8 P3；P2-1/P2-2 与 P3-1..P3-5 落回、P3-6..P3-8 文档化处置；修复后复跑见 CHECKLIST §10.1；契约回写见本文 §14；2026-12-17 复核补丁 R-1/R-2 见 §14 与 CHECKLIST §12.7）**。Step 4 反方独立复审 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3 全落回，§13；探针 `%TEMP%\p064c_step4\`，同会话同基座非异构如实披露）**，**放行 Step 5 IMPL**。承接 [RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md) Step 1-2（PASS-WITH-COMMENTS，§11）、[RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（S18-S30 / Q1-Q3 / K-8..K-11）与 [RESEARCH_p064c §8.2 裁决](RESEARCH_p064c_calibration_deepening.md)（U-P064c-1..9 采纳补充调研修订建议；U-P064c-10/11 按设计约束承接并于 2026-12-17 用户指令关闭，§15）。D-1..D-14 / INV-1..INV-12 / 接口 18 项 / T-1..T-24（2 文件）/ L1..L10 / R-1..R-8 / N-1..N-8 / O-1..O-8 定稿（含 §13 P3 落回修订）。设计步零代码 / 零测试改动 / 未提交（Step 9 落码见 CHECKLIST §10）。
> **上游**：[RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)（§2 F-01..F-25、§3 P01-P06、§7 B-1..B-9、§8 U-P064c-1..11、§8.2 裁决、§11.4 放行清单）；[RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（§5/§6 修订建议、§3 本仓约束、§4 Q1-Q3）；[RESEARCH_p064 §1.4/§7/§8](RESEARCH_p064_selection_bias_mechanisms.md)
> **下游**：[IMPL_p064c_calibration_deepening.md](IMPL_p064c_calibration_deepening.md)（Step 5-6 完成；Step 6 实施复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回，放行 Step 7）；[CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)（Step 7-9 完成；Step 8 一致性校验 PASS 0 P1/0 P2/3 P3 全落回，§11；Step 9 落码完成，§10；Step 10 独立审查验收完成，§12）；Step 4 反方复审已完成（§13，放行 Step 5）。
> **基线**：`25c4ab2`（代码与 `0097f7a` 相同；工作树当前仅 4 个文档项：`M docs/PROGRESS.md`、`M docs/RESEARCH_p064_selection_bias_mechanisms.md`、`?? docs/RESEARCH_p064c_calibration_deepening.md`、`?? docs/RESEARCH_p064c_step3_supplement.md`；本文件为第 5 项）；读数沿用 P-064b 终态（纯文档步）：collect **2014** / 全量 **2013 passed + 1 skipped** / mypy **176 files 0** / black **380 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / `-k golden` **25**。
> **档案位**：T1（Layer-1：新 `core/calibration.py` + 新 `agents/calibration_adapter.py` + `core/trial_ledger.py` 加法字段 + `batch_backtest/engine.py` opt-in hook + 新测试 2 文件）
> **目标终态**（若按本设计落码）：collect **2038**（+24）；全量 **2037 passed + 1 skipped**；mypy **178 files 0**（+2 新 `.py`：`core/calibration.py`、`agents/calibration_adapter.py`）；black **384 unchanged**（380+4 新 `.py`：2 源码 + 2 测试文件）；lint-imports **3 kept**；`uv lock --check` exit 0；本批 **24/24**；新模块覆盖率 ≥90%；golden **25** 零重录。
> **契约**：SPEC_PROCESS v1.8.1｜每关键决策写被拒绝替代 + 拒绝理由 + 代价｜F1-F5｜关键结论已核 T1｜**零新依赖 / 零网络 / TSP 零代码复制 / 不重开 P-064a/b 既有语义 / 不改既有 L1-L8 契约锁**。

---

## 0. ADR-0010 三问（新增面准入）

| 问 | 答 |
|---|---|
| **① 放哪层？** | **Layer-1**：新增 `core/calibration.py`（M4 `TrialReturns` / sidecar I/O / `N_eff` 估计器 / `deflated_sharpe_ratio_effective`；M5 路线② `NoRegretPolicy` Protocol / `NoRegretEnsembleResult` / `run_no_regret_ensemble`）；新增 `agents/calibration_adapter.py`（`StrategyAllocatorPolicy` 适配既有 `StrategyAllocationManager`；**依赖方向 agents → core**，`core/` 不 import `agents`）；`core/trial_ledger.py` 仅加法 `SearchOptions.persist_returns: bool = False`（末尾字段）+ 校验；`batch_backtest/engine.py` 仅 opt-in 捕获 `returns` 写 sidecar。不改 `core/trials.py` / `core/validation.py` / `core/selection.py` / `core/nested_walk_forward.py` / `core/oos.py` / `core/registry.py` / `core/strategy.py` / `core/engine_v2.py` / `core/analytics.py`。 |
| **② 激活条件？** | M4 sidecar：调用方显式 `SearchOptions(persist_returns=True)`（默认 `False`，零行为）；`estimate_neff` / `compare_neff_estimators` / `deflated_sharpe_ratio_effective` / `write_trial_returns` / `read_trial_returns`：显式调用；M5 路线②：显式构造 `StrategyAllocatorPolicy` 并调用 `run_no_regret_ensemble`。**无触发即不实现**：`search=None` / `SearchOptions()` 旧路径零新文件、零新键、零额外 I/O；M6/M8 零代码（见 §3.9）。 |
| **③ 未激活副作用 = 0？** | 文件系统：默认搜索不写 `returns.npz`；不建新目录；行为：旧 `trials.jsonl`/`trials.csv`/`summary.json`、`additional_info["trials"]` 7 键、声明/水印、`evaluate_trials` 数值零改；性能：默认路径仅 `SearchOptions` 多一个 `False` 字段；`core/calibration.py` 模块级仅 import stdlib/numpy/pandas/scipy（**`sklearn` 仅在 `estimate_neff(method="onc")` 内懒加载**），import 无 I/O、无全局状态、无网络；`agents/calibration_adapter.py` 仅在显式 import 时加载既有 `agents.strategy_allocator`。 |

---

## 1. 范围与设计输入

### 1.1 本批范围（B-8b；对应 U-P064c-1 裁决）

1. **M4 逐 trial 收益 sidecar**：新 `core/calibration.py` 定义 `TrialReturns` / `trial_returns_from_series` / `write_trial_returns` / `read_trial_returns`；`SearchOptions.persist_returns: bool = False` opt-in；`batch_backtest/engine.py` `_run_search` 复用 `batch_backtest/engine.py:440` 已有 `returns = snapshot_returns(...)` 捕获**有效 trial**（有限 Sharpe，与 `n_trials` 同集）写 `ledger_dir / returns.npz`（compressed、显式 dtype、`allow_pickle=False`、原子写；**不补零、不静默对齐**）。
2. **M4 `N_eff` 估计器**：`estimate_neff(returns, *, method, repeat=5, seed=42)` 支持 `li_ji`（Li & Ji 2005 特征值法）/ `participation_ratio`（谱参与率）/ `onc`（ONC 风格基聚类，按 S20 文档自实现、无高层再聚类）；`compare_neff_estimators(returns, *, methods, ...)` 显式多估计器敏感性披露；`NeffEstimate` 记录 `method`/`parameters`；**method 必填、无暗默认、无静默回退**。
3. **M4 DSR 有效试验数接口**：`deflated_sharpe_ratio_effective(returns, *, n_eff, n_trials, trial_sharpe_ratio_std, risk_free_rate=0.0) -> float`——独立新纯函数；校验 `1 ≤ n_eff ≤ n_trials`（fail-loud）；复用现有 `expected_max_sharpe_ratio` + `probabilistic_sharpe_ratio` 公式；旧 `TrialsContext` / `evaluate_trials` / `TrialsResult` / `TRIALS_METHOD` 零改。
4. **M5 路线② no-regret 集成（接口优先）**：`core/calibration.py` 定义 `NoRegretPolicy` Protocol、`NoRegretEnsembleResult`、`run_no_regret_ensemble`（输入 `TrialReturns`，无前视权重时序，输出权重历史 + 组合收益 + 最终权重 + 策略元数据）；`agents/calibration_adapter.py` 定义 `StrategyAllocatorPolicy` 适配既有 `StrategyAllocationManager`（确定性 allowlist；显式拒绝 `thompson` 与未知类型）。
5. **M5 路线①/③ 仅预留**：本批**不落码**；在 §3.8 固定 `MCSInput`/`MCSResult`、`SPAInput`/`SPAVerdict` 预留契约与触发条件（O-1），不创建空壳函数。
6. **非本批**：M6（B-5a 延后）、M8（B-6a 文档/流程）、声明/水印（B-7a 不动）、P-064a/b 契约、PBO/CSCV、DSR 公式重写、CLI/CI 新 job、CSV/parquet sidecar、`ThompsonSamplingAllocator` RNG 改造。

### 1.2 明确不在范围（见 §9 范围守卫）

- **M6**：e-value / e-process / online FDR（LOND/LORD/SAFFRON 等）、`HypothesisSpec.max_rounds` 多轮、alpha 预算（U-P064c-7 = B-5a）。
- **M8**：`core/registry.py` / `StrategyMeta` 审核态/审批字段、独立审计 sidecar、MLflow/TF 集成（U-P064c-8 = B-6a；仅文档/流程约定）。
- **声明/水印**：`core/validation.py` / `core/engine_v2.py:2521-2533` / `additional_info["trials"]` 7 键 / `TRIALS_METHOD` 9 键 / `multiple_testing` 6 键 / `KNOWN_LIMITATIONS` 5 条 / 水印 4 键零改（U-P064c-9 = B-7a；公开 `n_eff` 时后续走 B-7b）。
- **P-064a/b**：`core/selection.py`、`core/negative_control.py`、`core/nested_walk_forward.py`、`core/oos.py`、`core/trials.py`、`core/trial_ledger.py` 旧字段/旧文件格式/旧键零改（仅 `SearchOptions` 末尾字段 + 校验）；旧观察项 U-P064a-1 / O-P064a-3 / O-P064b-1..5 继续留观察。
- **M5 路线①/③实现**：MCS bootstrap、SPA/StepM/winner's curse、benchmark 流读取/生成均不在本批；不引入 `arch` / R `MCS` / 任何新依赖。
- **其他**：PBO/CSCV（`U-P051b-8` 仍排除）；CSV/JSONL/parquet 作为主 sidecar（CSV 仅可读导出、parquet 需非核心依赖）；sidecar 裁剪/对齐/插值；search resume；并发 ledger 锁（O-P062-2）；CLI/报告接线；P-046d、U-VR-4、U-UI-2..4、P-060c、O-OA13-1..6、O-P062-1..9、U-TSP-2/3、U-P051b-12..14。

### 1.3 承接裁决与 Step 2/补充调研放行输入

| 输入 | 本设计落点 |
|---|---|
| U-P064c-1 = **B-8b**（M4+M5 核心；M6 延后；M8 文档/流程） | §1.1 / D-1 / D-9 / D-13 |
| U-P064c-2 = **独立新纯函数（显式 `n_eff`），旧接口零改动** | §3.3 / D-3 / INV-1 / INV-3 |
| U-P064c-3 = **opt-in sidecar `.npz` compressed + 显式 dtype + `allow_pickle=False`；仅有效 trial 不补零；parquet 排除；旧 JSONL/CSV/summary 不动** | §3.4 / §3.5 / D-2 / D-10 / D-11 / INV-4 / INV-5 |
| U-P064c-4 = **显式 `n_eff∈[1,n_valid]` fail-loud + 可插拔估计器（Li-Ji/PR/ONC 风格）记录 method/参数/seed + 敏感性披露** | §3.2 / §3.3 / D-4 / D-5 / INV-2 / INV-6 |
| U-P064c-5 = **路线②优先（core 协议+agents/调用层适配，core 不 import agents；Thompson 注入或排除）+ ①/③仅接口预留** | §3.6 / §3.7 / §3.8 / D-6 / D-7 / D-8 / INV-9 |
| U-P064c-6 = **新独立纯函数/结果类型；不改 NestedReport/ReleaseGate；共享 M4 收益入口；独立测试** | §3.6 / D-8 / T-15..T-24 |
| U-P064c-7 = **M6 维持延后 B-5a** | §3.9 / D-9 / O-3 |
| U-P064c-8 = **M8 维持 B-6a 文档/流程（SR 26-2 锚点）；不改 registry/StrategyMeta** | §3.9 / D-9 / O-2 |
| U-P064c-9 = **声明/水印默认 B-7a 不动；公开 `n_eff` 时 B-7b 加法式** | §3.9 / D-9 / O-7 |
| U-P064c-10（依赖/性能/门禁）与 U-P064c-11（P-064a/b 接线）在 Step 3 设计阶段为设计约束承接（**2026-12-17 用户指令关闭，见 §15 / RESEARCH §8.3**） | §7 / §8 / §9 / D-12 / D-13 / D-14 |
| 补充调研放行输入：Q1（`N_eff` 估计器敏感性）、Q2（npz vs CSV/JSONL/parquet）、Q3（核心依赖无 arch/pyarrow/fastparquet）、S18-S30 | §3.2-§3.5 / D-2 / D-4 / D-5 / D-12 |

---

## 2. 架构与模块拓扑

| 文件 | 动作 | 预估规模 | 说明 |
|---|---|---|---|
| `core/calibration.py` | **新建** | ≈ 430 行 | M4：`CalibrationError`、`TrialReturns`、`trial_returns_from_series`、`write_trial_returns`/`read_trial_returns`、`NeffEstimate`、`estimate_neff`、`compare_neff_estimators`、`deflated_sharpe_ratio_effective`；M5：`NoRegretPolicy`、`NoRegretEnsembleResult`、`run_no_regret_ensemble` |
| `agents/calibration_adapter.py` | **新建** | ≈ 90 行 | `ALLOWED_ALLOCATOR_TYPES`、`StrategyAllocatorPolicy`（包装 `agents.strategy_allocator.StrategyAllocationManager`；确定性 allowlist） |
| `core/trial_ledger.py` | 改（加法） | +~12 / −0 | `SearchOptions.persist_returns: bool = False`（末尾字段）+ `__post_init__` 校验 bool；旧字段/JSONL/CSV/summary 零改 |
| `batch_backtest/engine.py` | 改（opt-in） | +~25 / −2 | `_run_search` 捕获有效 trial 的 `returns`；在最终化前调用 `trial_returns_from_series` + `write_trial_returns`；默认 `persist_returns=False` 零行为 |
| `tests/test_p064c_calibration.py` | **新建** | ≈ 520 行 / 14 例 | T-1..T-14（M4 估计器/DSR/sidecar/engine 接线） |
| `tests/test_p064c_ensemble.py` | **新建** | ≈ 330 行 / 10 例 | T-15..T-24（M5 core 驱动/结果/适配器/端到端/静态方向） |
| `docs/IMPL_p064c_*.md` / `docs/CHECKLIST_p064c_*.md` / `CHANGELOG.md` / `docs/CODE_WIKI.md` | 未创建/未改 | — | Step 5-10 产出；本步不写 |

> **Step 10 实测规模注记（2026-12-16，落码终态；2026-12-17 复核补丁后）**：上表「预估规模」为设计步估算；实测 `core/calibration.py` **771 行**、`agents/calibration_adapter.py` **154 行**、`tests/test_p064c_calibration.py` **919 行 / 14 例**、`tests/test_p064c_ensemble.py` **867 行 / 10 例**、`core/trial_ledger.py` **+7 / −0**、`batch_backtest/engine.py` **+18 / −0**。偏差主因：设计步低估 fail-loud 校验分支与测试夹具/断言密度；**接口 18 项 / 契约锁 L1-L10 / 语义零变更**（DV-5 口径，Step 10 P3-8）。

**依赖方向（单向，无环）**：

```
batch_backtest/engine.py
  ├─→ core.trial_ledger（SearchOptions.persist_returns；旧接口不变）
  ├─→ core.trials（既有 snapshot_returns / per_period_sharpe）
  └─→ core.calibration（TrialReturns / trial_returns_from_series / write_trial_returns / RETURNS_SIDECAR）

core/calibration.py
  ├─→ stdlib（dataclasses / json / math / datetime / pathlib / typing）
  ├─→ numpy / pandas / scipy（顶层；**scipy 仅 `spatial.distance.cdist`**（onc）；特征值用 `numpy.linalg.eigvalsh`，**不经 scipy**（Step 4 P3-2））
  ├─→ core.trials（expected_max_sharpe_ratio / probabilistic_sharpe_ratio；零改）
  └─→ sklearn.cluster.KMeans（仅 estimate_neff(method="onc") 内懒加载；既有核心依赖，非新依赖）
  不 import：agents / batch_backtest / core.engine_v2 / core.validation / core.selection /
           core.nested_walk_forward / core.oos / core.lifecycle / core.registry / live / services / strategies

agents/calibration_adapter.py
  ├─→ core.calibration（CalibrationError / 权重校验所需；仅单向 core ← agents）
  ├─→ agents.strategy_allocator.StrategyAllocationManager（既有；零改）
  └─→ stdlib + numpy
```

**数据流（M4 → M5）**：

```
[opt-in 搜索] run_param_grid / run_factors(search=SearchOptions(persist_returns=True))
  └─ _run_search 循环：returns = snapshot_returns(tracker.get_snapshots())  # engine.py:440
       └─ 若 np.isfinite(per_period_sharpe(...))：收集 (param_id, returns.copy())
  └─ 循环后 / finalize 前：
       trial_returns_from_series(search_id, collected)
         └─ 校验 param_ids 唯一 / 日期索引完全一致（fail-loud）/ 值有限
         └─ TrialReturns(K×T values, param_ids, dates)
       write_trial_returns(ledger_dir / "returns.npz", trial_returns)   # compressed npz, 原子写
  └─ ledger.finalize（旧 JSONL/CSV/summary 9 键不变；默认 persist_returns=False 不写 sidecar）

[显式调用]
read_trial_returns(path) → TrialReturns
  ├─ estimate_neff(trial_returns, method="li_ji" | "participation_ratio" | "onc", ...)
  │    └─ NeffEstimate(n_eff, method, n_trials, parameters)   # 可 compare_neff_estimators 敏感性并列
  ├─ deflated_sharpe_ratio_effective(returns_1d, n_eff=..., n_trials=len(param_ids), ...)
  └─ run_no_regret_ensemble(trial_returns, policy=StrategyAllocatorPolicy(...))
       └─ NoRegretEnsembleResult(weights_history, portfolio_returns, final_weights, policy_name, parameters)
```

---

## 3. 详细设计

### 3.1 `core/calibration.py`：异常、常量与 `TrialReturns`

**异常**：`class CalibrationError(ValueError)`——新模块统一域错误（参数/数据/协议/状态；与 P-064b `NestedWalkForwardError` 同构）。

**常量**：
- `RETURNS_SIDECAR = "returns.npz"`（sidecar 文件名，位于 `ledger_dir` 下）
- `RETURNS_SCHEMA_VERSION = 1`
- `NEFF_METHODS = ("li_ji", "participation_ratio", "onc")`
- `ALLOWED_ALLOCATOR_TYPES` 定义于 `agents/calibration_adapter.py`（见 §3.7）

**`TrialReturns`**（frozen dataclass）：
```python
TrialReturns(
    search_id: str,
    param_ids: tuple[str, ...],
    dates: pd.DatetimeIndex,
    values: np.ndarray,   # 形状 (K, T) = (trial 数, 期数)，float64、C-contiguous、finite、只读副本
)
```
- **方向契约**：`values` **行 = trial（与 `param_ids` 顺序一致）**，**列 = 时间（与 `dates` 顺序一致）**；与 `core.trials.snapshot_returns` 的收益族一致（per-period、非年化）。
- **校验（失败 → `CalibrationError`）**：
  - `search_id` 非空 str；`param_ids` 非空序列，逐项非空 str、去重（保序，存为 tuple）；`K = len(param_ids) >= 1`；
  - `dates` 必须为日期索引：**`pd.DatetimeIndex` / `datetime64` / 日期字符串**可接受；**数值或布尔索引（`RangeIndex`/`Int64Index`/`float`/`bool`，含 `object` 容器内数值/布尔元素与 `pd.Series` 默认索引）一律拒绝**——`pd.DatetimeIndex([1,2,3])` 会被 pandas 静默解释为 epoch 纳秒（1970-01-01…），属静默语义错误，故 fail-loud（Step 10 P2-1 消歧；object 容器残余于 2026-12-17 复核补漏）；其余须 tz-naive、`is_monotonic_increasing`、`is_unique` 且 `T = len(dates) >= 2`；
  - `values` 可转 float64 ndarray，必须 2D 且 `shape == (K, T)`；**逐元素拒绝 `bool`**（纯 bool 数组、bool 与数值混装的 object 数组、嵌套 list 含 bool 均报错——`np.asarray([True, 0.5])` 会静默转 1.0/0.5，Step 10 P3-2）；全部有限（NaN/Inf → 报错，**不静默 drop**）；在 `__post_init__` 中复制为 C-contiguous、`writeable=False` 的 `float64` 数组（防外部篡改）；
  - `param_ids` 与 `dates` 以 `object.__setattr__` 归一化存储（frozen dataclass）。
- **口径边界**：`TrialReturns` 不强制每行方差 >0（由估计器另行 fail-loud），也不补零/截断；仅承载**已对齐**的有效 trial 收益。

### 3.2 M4 `N_eff` 估计器

**`NeffEstimate`**（frozen dataclass）：
```python
NeffEstimate(
    n_eff: float,          # 有限、1 <= n_eff <= n_trials
    method: str,           # ∈ NEFF_METHODS
    n_trials: int,         # = K >= 2（非 bool int）
    parameters: dict[str, Any] = field(default_factory=dict),  # JSON-safe 标量/嵌套结构
)
```
- 校验：`n_eff` 为非 bool 数值且有限、`1 <= n_eff <= n_trials`；`method` 已知；`n_trials` 非 bool int >= 2；`parameters` 递归 JSON-safe（dict 键 str；值 str/int/float/bool/None/list/dict/tuple→list；float 必须有限；拒绝 ndarray/对象）。
- `to_dict()` 返回 `{"method": ..., "n_eff": float(...), "n_trials": int(...), "parameters": copy}`，保证 `json.dumps(..., allow_nan=False)` 成功。

**`estimate_neff(returns, *, method, repeat=5, seed=42) -> NeffEstimate`**：
- `returns`：`TrialReturns` 或 2D array-like（`(K, T)` 行 trial/列时间）；统一转 float64；`TrialReturns` 取 `values`。
- `method` **必填** keyword；必须 ∈ `NEFF_METHODS`，否则 `CalibrationError`（**无默认估计器**）。
- 公共校验（失败 → `CalibrationError`）：`K >= 2`；`T >= 3`；全部有限；每行方差（`ddof=1`）> 0（常数/零方差行 → 报错，不排除、不伪造）；`repeat` 非 bool int >= 1；`seed` 非 bool int 且 `0 <= seed <= 2**32 - 2`（仅 `onc` 使用，非 `onc` 也校验，避免参数被静默忽略）。
- **相关矩阵**（内部）：`Z = (X - row_mean) / row_std(ddof=1)`；`corr = clip(Z @ Z.T / (T - 1), -1, 1)`；对角线置 1；`eigvalsh` 取特征值（对称保证）。
- **三种方法（公式固定，可复核）**：
  1. **`li_ji`**（S30）：`λ_i = abs(eigvalsh(corr))`（数值微小负值取绝对值；PSD 理论非负）；**特征值取整吸附（Step 10 P2-2）**：`λ_i` 满足 `|λ_i - round(λ_i)| < 1e-9` 时吸附回整数（容差 `_EIGENVALUE_SNAP_TOL = 1e-9`，仅覆盖浮点舍入噪声，不改变非整数特征值）；`f(x) = I(x >= 1) + (x - floor(x))`；`n_eff = clip(Σ_i f(λ_i), 1.0, float(K))`（数值守卫；理论值 ∈ [1,K]）；`parameters = {}`。**吸附理由**：`f` 在整数左侧有 ≈1 的阶跃（`f(2⁻)=2` vs `f(2)=1`），完全共线等退化输入的特征值仅差舍入噪声（实测 `3.9999999999999996`）时会静默放大 `n_eff` 近 1（偏离精确公式值；且 `n_eff` 越大 `SR0` 越高、DSR 越低，噪声放大实际过度惩罚 DSR）；吸附使 `Σf` 单调不增、还原精确公式值（非保守化）。**跨域披露**：Li & Ji 2005 为 genomics/Šidák 语境，非 DSR 校准口径。
  2. **`participation_ratio`**：`λ_i = clip(eigvalsh(corr), 0, None)`；`n_eff = clip((Σλ)^2 / Σλ^2, 1.0, float(K))`；`parameters = {}`（有效秩/参与率；**不是** Li-Ji 公式）。实现含 `Σλ² <= 0 → CalibrationError` 防御分支；因 `corr` 对角线恒为 1 ⇒ `Σλ = K > 0` ⇒ `Σλ² ≥ K²/K > 0`，该分支**不可达**，仅作 fail-loud 兜底，不另造测试（Step 10 P3-5 诚实披露）。
  3. **`onc`**（ONC 风格**基聚类**，S20 文档描述自实现；**不做高层再聚类**，O-5）：
     - 距离 `D_ij = sqrt(clip(0.5 * (1 - corr_ij), 0.0, 2.0))`，对角线 0；以 `D` 的每一整行为一个观测（`X = D`，K×K），`E = cdist(X, X)` 为观测间欧氏距离；
     - 对 `k in range(2, max(K - 1, 2) + 1)`（K=2 时仅 k=2；K>2 时 k=2..K-1）与 `r in range(repeat)`：
       - `random_state = (seed * 7919 + k * 1009 + r * 13) % (2**32 - 1)`；`labels = KMeans(n_clusters=k, n_init=1, random_state=random_state).fit(X).labels_`（**函数内懒 import** `sklearn.cluster.KMeans`）；
       - 手算 silhouette（singleton 或单簇记 0）：`a_i` = 与同簇其他成员的平均距离；`b_i` = 与最近其他簇成员的平均距离；`S_i = (b_i - a_i) / max(a_i, b_i)`（`max <= 0` 记 0）；
       - `q = mean(S) / sqrt(var(S, ddof=0))`；若 `var <= 1e-12`：`mean > 0 → q = inf`，否则 `q = 0`；
       - 选择键 `(q, mean(S))` 最大者；完全并列保留先遇到者（k 升序、r 升序）→ 确定性；
     - 返回 `n_eff = float(k_best)`，`parameters = {"repeat": repeat, "seed": seed}`；`n_eff` 为整数浮点，天然 ∈ [2, K]（K=2 时 2）。
- **复杂度披露**：`li_ji`/`participation_ratio` 为 `O(K^2 T + K^3)`；`onc` 为 `k=2..K-1 × repeat` 次 KMeans + silhouette，Q1 实测 K=60/repeat=2/3 seeds 约 7.1-11.2s（~2.4-3.7s/seed）；**K 百级以上成本显著（S20 提示）**，本批不承诺优化、不做并行（O-P062-2）。
- **`compare_neff_estimators(returns, *, methods, repeat=5, seed=42) -> tuple[NeffEstimate, ...]`**：
  - `methods` 必填、非空序列、逐项 ∈ `NEFF_METHODS`、无重复（否则 `CalibrationError`）；按传入顺序逐个调用 `estimate_neff` 返回 tuple；
  - 用于**敏感性披露**：同一收益矩阵并列多口径（如 `("li_ji", "participation_ratio", "onc")` 或轻量 `("li_ji", "participation_ratio")`），调用方自行与 `deflated_sharpe_ratio_effective` 组合披露范围；本函数不擅自挑选默认/最优估计器。

### 3.3 M4 DSR 有效试验数接口：`deflated_sharpe_ratio_effective`

```python
def deflated_sharpe_ratio_effective(
    returns: Sequence[float] | np.ndarray,
    *,
    n_eff: float,
    n_trials: int,
    trial_sharpe_ratio_std: float,
    risk_free_rate: float = 0.0,
) -> float:
```
- **语义**：`SR0 = expected_max_sharpe_ratio(n_eff, trial_sharpe_ratio_std, 0.0)`；返回 `probabilistic_sharpe_ratio(returns, benchmark_sharpe_ratio=SR0, risk_free_rate=risk_free_rate)`（**per-period** `risk_free_rate`，与既有 `deflated_sharpe_ratio` 一致；不乘/除年化，不改 DSR 公式）。
- **校验（失败 → `CalibrationError`）**：
  - `n_trials` 非 bool int（含 `np.integer`）且 `>= 1`；
  - `n_eff` 非 bool 实数（`int/float/np.integer/np.floating`）且有限、`>= 1`、`<= n_trials`（**禁止越界 clamp/静默回退**；`n_eff` 允许浮点，如 PR/Li-Ji 输出）；
  - `trial_sharpe_ratio_std` 非 bool 实数、有限、`>= 0`；`risk_free_rate` 非 bool 实数、有限；
  - `returns` 的短样本/常数序列等行为**复用** `probabilistic_sharpe_ratio`：返回 `NaN`（不抛、不伪造；与既有 DSR 一致）。
- **与旧接口关系（INV-1/INV-3）**：不调用、不修改 `evaluate_trials` 判定表；不处理 `n_attempts==1`/`n_trials==1` 分支；`n_trials` 参数**只作上限校验**，`SR0` 唯一使用 `n_eff`。当 `n_trials == n_eff`（整数）时，返回值与 `core.trials.deflated_sharpe_ratio(returns, n_trials=n_eff, trial_sharpe_ratio_std=..., risk_free_rate=...)` **逐位相等**（同函数调用顺序）。
- **为什么不用可选关键字挂到 `evaluate_trials`**：会牵扯判定表分支/`TrialsResult` 字段/`additional_info["trials"]` 7 键与 L1 精确集合断言；独立函数零破坏（D-3）。

### 3.4 M4 收益 sidecar：schema / 构造 / 原子 I/O

**sidecar 位置与文件名**：`ledger_dir / RETURNS_SIDECAR`（`returns.npz`），与 `trials.jsonl` / `trials.csv` / `summary.json` 同目录；**不改变**旧三文件任何键集/列集/9 键 summary。

**schema（compressed `.npz`，`allow_pickle=False` 可读）**：

| 键 | dtype / 形状 | 说明 |
|---|---|---|
| `schema_version` | `int64` 0-d | 值 `1`；读取时严格相等，否则 `CalibrationError` |
| `search_id` | `<U...` 0-d/1-d Unicode | 非空 str（写入用 `np.array(str, dtype=str)` 显式 dtype，**禁止 object dtype**） |
| `param_ids` | `<U...` 1-d（K） | trial id，顺序 = `TrialReturns.param_ids`（显式 Unicode dtype） |
| `dates` | `datetime64[ns]` 1-d（T） | tz-naive 时间戳；保留原时间精度（若引擎为自然日则全为 00:00:00） |
| `values` | `float64` 2-d（K, T） | trial 收益（行 trial / 列时间）；全部有限 |

> **Q2 实测教训**：`np.array(list_of_str)` / `pd.DatetimeIndex.strftime()` 直接转 array 会得到 `dtype=object`，`np.load(..., allow_pickle=False)` 读取报 `ValueError: Object arrays cannot be loaded when allow_pickle=False`；schema 用显式 Unicode/`datetime64[ns]` 从根上避免（§3.4 测试 T-9 直接以 `allow_pickle=False` 断言）。

**`trial_returns_from_series(search_id: str, items: Sequence[tuple[str, pd.Series]]) -> TrialReturns`**：
- `items` 非空序列，逐项 `(param_id, series)`；`param_id` 非空 str 且唯一；`series` 必须为 `pd.Series`、`len >= 2`、索引可转 `pd.DatetimeIndex` 且 tz-naive、单调递增且唯一；值转 float64 全部有限；
- **对齐规则**：所有 series 的索引必须逐位相等（`idx.equals(first_index)`）；不等 → `CalibrationError`（消息含首个不一致 param_id）；**不截断/不取交集/不补零/不插值**；
- 按 `items` 传入顺序 `np.vstack` 构造 `(K, T)` → 返回 `TrialReturns(search_id, param_ids, first_index, values)`。
- 该函数为 engine 与外部调用方共享的纯构造入口（无 I/O）。

**`write_trial_returns(path: Path, returns: TrialReturns) -> Path`**：
- 校验 `returns` 为 `TrialReturns`（否则 `CalibrationError`）；`path` 转 `Path`；若 `path.exists()` → `CalibrationError`（防重复/覆盖残留）；
- 写临时文件 `path.with_name(path.name + ".tmp")`：以二进制句柄 `open(tmp, "wb")` 调 `np.savez_compressed(fh, schema_version=..., search_id=..., param_ids=..., dates=..., values=...)`（**用文件句柄避免 numpy 自动追加 `.npz` 造成 `.tmp.npz`**）；关闭后 `tmp.replace(path)` 原子落盘；
- 任何异常（`OSError` 等）：best-effort 删除 tmp（不吞原异常），向上抛 `OSError`（**I/O 错误不包装为 CalibrationError**；engine 层按 §3.5 包装为 `RuntimeError`）；成功返回 `path`。

**`read_trial_returns(path: Path) -> TrialReturns`**：
- `path` 不存在 → `FileNotFoundError`（标准）；
- `with np.load(path, allow_pickle=False) as data:`；`keys = set(data.files)`；要求 **恰好** `{"schema_version", "search_id", "param_ids", "dates", "values"}`（缺键/额外键 → `CalibrationError`）；
- **存储 dtype 强制（Step 10 P3-1）**：`schema_version` 必须为 **0-d `int64`**、`dates` 必须为 **1D `datetime64[ns]`**、`values` 必须为 **2D `float64`**（读侧不再「宽松转 float64」：`int32` schema / `datetime64[s]` dates / `int64`·`float32`·`bool` values 一律 `CalibrationError`，避免时间与数值精度被静默改写）；`schema_version` 值必须 `== 1`；
- 字符串数组必须为 Unicode dtype（`search_id` 0-d、`param_ids` 1D；非 object；若出现 object `np.load` 已拒绝，包装为 `CalibrationError`）；`dates` 转 `pd.DatetimeIndex`；`param_ids` 转 tuple[str]；`values` 按上条 dtype 强制后交 `TrialReturns` 统一校验（shape/finite/日期单调唯一等）；
- `np.load` 抛 `ValueError`（如 object/pickle 拒绝）或 schema/类型不符 → 包装为 `CalibrationError`（`OSError` 原样传播）。

### 3.5 M4 引擎 opt-in 接线（`SearchOptions` + `_run_search`）

**`core/trial_ledger.py`（加法）**：
- `SearchOptions` 末尾新增字段：`persist_returns: bool = False`（**默认关闭；末尾字段保旧位置参数调用**）；新增 `__post_init__` 仅校验 `persist_returns` 为非 bool 之外的 bool（`not isinstance(..., bool)` → `ValueError`）；旧字段/旧校验/旧文件常量和 `TrialLedger` 方法零改。

**`batch_backtest/engine.py` `_run_search`（opt-in）**：
- 顶部 import：`from core.calibration import CalibrationError, RETURNS_SIDECAR, trial_returns_from_series, write_trial_returns`；
- 循环前初始化 `persisted_returns: list[tuple[str, pd.Series]] = []`；
- 循环内（`engine.py:440-449` 现有分支）：当 `np.isfinite(value)` 成立（该 trial 计入 `sharpes`/`n_trials`，与 P-062/P-064a 有效 trial 集合同口径）且 `search.persist_returns` 为真时，追加 `(param_id, returns.copy())`；**失败/invalid trial 不收集**（`error_kind="invalid_returns"` 或 `status="failed"` 已在 ledger 记录，不进 sidecar）；
- 循环后计算 `mean, std`（`:497-498`）之后、**进入 `if n_trials == 0` / `refresh_results` / `ledger.finalize` 之前**：若 `search.persist_returns` 且 `persisted_returns` 非空：
  ```python
  try:
      payload = trial_returns_from_series(search_id, persisted_returns)
      write_trial_returns(ledger.ledger_dir / RETURNS_SIDECAR, payload)
  except (CalibrationError, OSError) as exc:
      logger.error("trial returns sidecar 写入失败: %s", exc)
      raise RuntimeError(f"trial returns sidecar 写入失败（登记即承诺，中止）: {exc}") from exc
  ```
  - **失败语义**：对齐失败/非有限/写盘失败 → `RuntimeError`（与 ledger 写入失败同构：中止，不静默跳过）；此时 `trials.jsonl` 可能已有记录、`summary.json` 未写、`returns.npz` 不存在（残留由 `TrialLedger` 重复检查拒绝下一次同 `search_id`）；
  - **`n_trials == 0`**：`persisted_returns` 为空 → **不写 sidecar 文件**（不建空文件/不伪造 0×T 数组），ledger 正常走 `skipped_no_valid_trials`（O-6）；
  - **默认 `persist_returns=False`**：`persisted_returns` 始终空，所有分支/文件/结果逐字不变（旧测试 L7/L10 零回归）；
  - `SearchSummary`/`last_search` 字段零改（sidecar 路径由 `ledger_dir / RETURNS_SIDECAR` 确定，不新增字段）；不改变 `additional_info`/声明/水印。

### 3.6 M5 路线② core 契约：`NoRegretPolicy` / `NoRegretEnsembleResult` / `run_no_regret_ensemble`

**Protocol（仅类型契约；duck typing 校验）**：
```python
class NoRegretPolicy(Protocol):
    name: str
    parameters: Mapping[str, Any]
    def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray: ...
```
- `name`：非空 str；`parameters`：JSON-safe Mapping（递归校验同 §3.2）；`update`：可调用，接收当期各 trial 收益一维数组（长度 K，按 `param_ids` 顺序）与 ISO 日期字符串 `"YYYY-MM-DD"`（或 None），返回**下一期**权重一维数组（长度 K）。策略对象状态由调用方/适配器持有；`run_no_regret_ensemble` 不复制/不调用 `get_report`。

**`NoRegretEnsembleResult`**（frozen dataclass）：
```python
NoRegretEnsembleResult(
    param_ids: tuple[str, ...],
    dates: pd.DatetimeIndex,            # len T，tz-naive，单调唯一
    weights_history: pd.DataFrame,      # shape (T, K)，index=dates，columns=list(param_ids)，每行=当期应用权重
    portfolio_returns: pd.Series,       # len T，index=dates，按 weights_history[t] · r_t 计算
    final_weights: tuple[float, ...],   # len K，最后一日 update 后得到的下一期权重（未再应用）
    policy_name: str,                   # 非空 str
    parameters: dict[str, Any],         # JSON-safe 深拷贝
)
```
- 校验（失败 → `CalibrationError`）：`param_ids` 非空唯一 str tuple；`dates` tz-naive 单调唯一且与 `weights_history.index` / `portfolio_returns.index` 逐位相等；`weights_history` 为 `pd.DataFrame`，shape `(T, K)`、列等于 `param_ids`（保序）、值 float64 有限、每项 ≥0 且每行和 ∈ `[1-1e-6, 1+1e-6]`；`portfolio_returns` 为 `pd.Series`、len T、数值有限；`final_weights` len K、每项有限 ≥0、和 ∈ `[1-1e-6, 1+1e-6]`；`policy_name` 非空 str；`parameters` 递归 JSON-safe。
- `to_dict()`：`{"param_ids": [...], "dates": [ISO day strings], "weights_history": [[...]...], "portfolio_returns": [...], "final_weights": [...], "policy_name": ..., "parameters": ...}`；全部有限，保证 `json.dumps(..., allow_nan=False)` 成功。
- **副本与可变性边界（Step 10 P3-3）**：结果对象持有 `weights_history` / `portfolio_returns` / `dates` / `parameters` 的**独立副本**（构造后修改入参不影响结果，T-18 已断言）；但**不承诺结果自身不可变**——pandas 3.0 Copy-on-Write 下底层数组的 `writeable=False` 标记不会阻止 `DataFrame`/`Series` 写入（Step 10 探针实测写入成功），故口径为「**输入隔离 + 调用方不得改写结果**」而非冻结语义（`TrialReturns.values` 的只读 ndarray 不受此限，仍为真只读）。

**`run_no_regret_ensemble(trial_returns: TrialReturns, *, policy: NoRegretPolicy, initial_weights: Sequence[float] | None = None) -> NoRegretEnsembleResult`**：
- 校验 `trial_returns` 为 `TrialReturns`；校验 `policy.name`/`policy.parameters`/`policy.update`（缺失/类型错 → `CalibrationError`）；
- `initial_weights`：`None` → 均匀 `np.full(K, 1.0 / K)`（标准 neutral start，显式可覆写；不是估计器默认）；否则转 float64 一维 len K，非 bool、有限、非负、和 ∈ `[1-1e-6, 1+1e-6]`（不自动归一）；失败 → `CalibrationError`；
- **无前视时序（唯一语义）**：
  1. `w_0 = initial_weights`；
  2. 对 `t = 0 .. T-1`：
     - `weights_history[t] = w_t`；`portfolio_returns[t] = dot(w_t, values[:, t])`（可含任意实数收益；结果有限校验）；
     - `w_{t+1} = policy.update(values[:, t].copy(), date=dates[t].strftime("%Y-%m-%d"))`；
     - 校验 `w_{t+1}`：一维 len K、float64、有限、非负、和 ∈ `[1-1e-6, 1+1e-6]`（不自动归一）；非法 → `CalibrationError`（消息含 `t` 与 `policy.name`）；
     - `w_{t+1}` 仅用于下一期，**不参与**第 t 期收益；
  3. `final_weights = w_T`；构造结果（复制 arrays/DataFrame/Series；不共享 policy 内部状态）。
- **异常传播**：`policy.update` 自身抛出的异常原样向上传播（不吞、不包装成 skipped；与 P-064b evaluator 异常语义一致）；仅 policy 返回值违反契约时抛 `CalibrationError`。
- **复杂度**：`O(T·K)` 现金流 + policy 自身成本；不重新回测引擎、不读盘（由调用方先 `read_trial_returns` 或直接构造 `TrialReturns`）。
- **边界披露**：结果是「按历史收益逐期再分配的权重/收益序列」，不是对原引擎撮合/成本/持仓约束的再回测；不等于可交易净值（不得直接冒充回测 pv；不接 `NestedReport`/`ReleaseGate`/报告，O-8）。

### 3.7 M5 路线② agents 适配器：`agents/calibration_adapter.py`

**`StrategyAllocatorPolicy`**：
```python
ALLOWED_ALLOCATOR_TYPES = ("hedge", "ftrl", "ucb", "mean_variance")

class StrategyAllocatorPolicy:
    def __init__(
        self,
        strategy_names: Sequence[str],
        *,
        allocator_type: str = "hedge",
        adapt_meta: bool = True,
        **allocator_kwargs: Any,
    ) -> None: ...
    # 属性：name: str（= f"strategy_allocator:{allocator_type}"）、parameters: Mapping[str, Any]
    def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray: ...
```
- **构造校验（失败 → `CalibrationError`）**：`strategy_names` 非空 sequence、逐项非空 str、唯一（转 `list[str]` 传给 manager）；`allocator_type ∈ ALLOWED_ALLOCATOR_TYPES`——**显式拒绝 `"thompson"`（消息说明全局 `np.random`，见 `agents/strategy_allocator.py:567`）与未知类型**（防既有 manager `allocators.get(..., FTRLAllocator)` 静默回退，`agents/strategy_allocator.py:788`）；`adapt_meta` 必须 bool；`allocator_kwargs` 仅接受 JSON-safe 值（结果 `parameters` 校验；不改变 manager 既有过滤行为）。
- **内部（Step 10 P3-4 定稿）**：`self._manager = StrategyAllocationManager(list(strategy_names), allocator_type=allocator_type, **copy.deepcopy(dict(allocator_kwargs)))`（既有类零改；`strategy_allocator.py:752-796`）——**manager 收到原始 kwargs 的深拷贝**（保留 `tuple` 等原始类型，不被 JSON 归一改写为 `list`，不改变既有签名过滤行为）；`self._kwargs` 保存 JSON-safe 归一副本，仅用于对外 `parameters`；`self.name = f"strategy_allocator:{allocator_type}"`；`parameters` 为 property，返回 `{"allocator_type": allocator_type, "adapt_meta": adapt_meta, "allocator_kwargs": <归一副本>}` 的**深拷贝**（防外部改内部）。
- **`update`**：
  - `arr = np.asarray(period_returns, dtype=float)`；必须 1D、len K、全部有限（否则 `CalibrationError`）；不修改调用方数组；
  - `date`：`None` 或 str；str 用 `datetime.fromisoformat(date)` 解析（失败 → `CalibrationError`）；传给 manager 的 `date` 为 `datetime | None`；
  - 调用 `weights = self._manager.update(arr, date=dt, adapt_meta=self._adapt_meta)`（`strategy_allocator.py:806-839`）；校验返回 1D len K、有限、非负、和 ∈ `[1-1e-6, 1+1e-6]`（失败 `CalibrationError`）；返回 `np.asarray(weights, dtype=float)`；
  - **确定性口径**：allowlist 仅含确定性分配器；`thompson` 排除（O-4）；`mean_variance` 为解析解（`np.linalg.inv/pinv`）确定性，允许但成本高于 hedge/ftrl/ucb，Design 不在默认中替用户选择（`allocator_type` 必须显式/默认 hedge 仅本适配器构造函数默认，记录入 `parameters`）。
- **与 manager 对拍（T-19/T-22）**：对同一收益序列、同一 `adapt_meta` 与日期，`StrategyAllocatorPolicy.update` 返回权重与 `StrategyAllocationManager.update` 逐位相等；`portfolio_returns` 与 `manager.portfolio_returns` 逐位相等（driver 在 update 前计算 dot(current_weights, r_t)，与 manager `:824` 顺序一致）。
- **跨层边界**：`core/calibration.py` 不 import `agents`；适配器单向 `agents → core`；`agents/calibration_adapter.py` 不进入 `import-linter` `root_packages`（与既有 `agents/` 一致），但不得被 `core/` 反向引用（T-21 静态检查）。

### 3.8 M5 路线①（MCS）与路线③（SPA/StepM + winner's curse）预留契约（**本批不落码**）

> U-P064c-5 裁决：路线①/③本批**仅接口/类型预留**。本批 **不在代码中创建占位函数/空壳**（遵守 N-8）；以下为该 DESIGN 固定的未来契约与触发条件（O-1），供后续批次在对象列/依赖/基准来源就绪后实施。

| 预留符号 | 字段/语义（仅设计契约） | 触发条件 / 前置缺口 |
|---|---|---|
| `MCSInput`（路线①） | `losses: pd.DataFrame`（index=日期，columns=param_ids，T×K 有限损失，越小越好）；`size: float = 0.10`；`reps: int = 1000`；`block_size: int 或 None = None`（None 时实现按参考 S18 `sqrt(T)` 口径，不照抄为不可变常量）；`bootstrap: str = "stationary"`（枚举按 S18；本批不引入 `arch`）；`seed: int 或 None = None` | 需要用户决定是否允许自研平稳 block bootstrap 或引入新依赖；与 M4 `TrialReturns` 共享收益/损失矩阵口径（损失可由调用方从收益构造） |
| `MCSResult`（路线①） | `surviving: tuple[str, ...]`、`excluded: tuple[str, ...]`、`pvalues: Mapping[str, float]`、`method: str = "mcs"`、`parameters: Mapping[str, Any]`（必含 size/reps/block_size/bootstrap/seed）；语义=存活集（不选单冠军），不写 `NestedReport`/`ReleaseGate` | 同路线①；S6/S19 方法学；S18 Python 参考实现（非依赖） |
| `SPAInput`（路线③） | `losses: pd.DataFrame`（T×K，有限）；`benchmark_losses: pd.Series`（长度 T、与 losses.index 对齐；**当前搜索链无 benchmark 收益/损失流 → 必须先新增输入来源**）；`method: str = "spa" 或 "stepm"`；`reps: int = 1000`；`block_size: int 或 None = None`；`bootstrap: str = "stationary"`；`seed: int 或 None = None` | 仅「必须交付单一冠军」时启用（S17 post-selection 保守代价）；依赖 `arch`/自研 bootstrap + benchmark 流（O-1） |
| `SPAVerdict`（路线③） | `method: str`、`pvalue: float`、`rejected: bool`（是否拒绝「无模型优于 benchmark」H0）、`survivors: tuple[str, ...]`（StepM 逐步集，SPA 时可空）、`parameters: Mapping[str, Any]` | 同路线③；与 DSR 互补（K-4）而非替代 |

- **本批边界**：不新增 `mcs_*` / `spa_*` / `stepm_*` 可执行符号；不读取/生成 benchmark 流；不修改 `NestedReport`/`ReleaseGate`（U-P064c-6/11）。
- **与 M4 共享入口**：路线①/③未来若实现，输入矩阵直接约定为 `TrialReturns.values` 同构（或由 `TrialReturns` 构造 `losses` DataFrame），复用 `read_trial_returns` 的读取/校验语义。

### 3.9 M6 / M8 / 声明与 P-064a/b 边界（本批零代码）

- **M6（U-P064c-7 = B-5a）**：本批不实现 e-process / online FDR，不改 `HypothesisSpec.max_rounds=1`（`core/selection.py:153-160` 现状保留），仅在 DESIGN/O-3 登记触发条件与 alpha 预算接口预留；`core/selection.py` 零 diff。
- **M8（U-P064c-8 = B-6a）**：本批不改 `core/registry.py` `PluginEntry`、`core/strategy.py` `StrategyMeta`，不建审核 sidecar/审批字段；文档与流程约定可引用 SR 26-2（2026-04-17，取代 SR 11-7/SR 21-8）的 effective challenge/独立审查/局限披露（S22）作为后续流程模板依据；若出现可机检需求再走 B-6c（O-2）。
- **声明/水印（U-P064c-9 = B-7a）**：`core/validation.py` / `core/engine_v2.py:2521-2533` / 水印零改；`additional_info` 无 `n_eff` 新键；`out_of_sample.used_in_this_run` 保持 `False`；如未来公开 `n_eff`/method 或 M5 结论，按 B-7b 加法式并同步 L5/L6 精确集合锁（O-7）。
- **P-064a/b**：`core/selection.py` / `core/negative_control.py` / `core/nested_walk_forward.py` / `core/oos.py` / `core/trials.py` 零 diff；`ConfirmationLedger` 仍无生产调用（U-P064a-1 留观察）；`NestedReport`/`ReleaseGate` 不被本批修改/替代。

---

## 4. 关键决策（D-1..D-14；含被拒绝替代 + 拒绝理由 + 代价）

| # | 决策 | 被拒绝替代 | 拒绝理由 | 代价 / 风险 |
|---|---|---|---|---|
| **D-1** | 新 `core/calibration.py`（M4 + M5 路线②纯函数/结果/协议）+ 新 `agents/calibration_adapter.py`（适配器）；`core/trial_ledger.py` 仅加法 `SearchOptions.persist_returns`；`batch_backtest/engine.py` 仅 opt-in 捕获/写 sidecar；旧核心模块零改 | ① 扩 `core/trials.py` 加 `n_eff` 函数/字段 + 扩 `core/trial_ledger.py` 全部逻辑；② 把 M5 驱动也放 `agents/`；③ 新模块拆成 3+ 个文件 | ① 触及 L1 精确集合/`TrialsContext` 锁与职责混杂；② `core` 反向 import `agents` 或 M5 不可被 core 层复用；③ 文件/接口面膨胀 | 单新模块约 430 行需分节；新模块依赖方向需静态守卫（T-21/INV-11）；`agents` 新增文件需与既有 14 文件共存 |
| **D-2** | sidecar = `ledger_dir/returns.npz` compressed `.npz`，显式 dtype（`schema_version` int64 / Unicode / `datetime64[ns]` / float64），`allow_pickle=False`，原子 `tmp+replace`，恰好 5 个键；**opt-in 默认关闭**；只从 `snapshot_returns` 唯一口径写入 | ① parquet（pandas `to_parquet`）；② 扩展 `trials.jsonl` 字段/单独 CSV；③ 写 `pv` 原值而非收益；④ 默认开启 | ① 核心依赖未声明 `pyarrow`/`fastparquet`（Q3；本地 pyarrow 仅 `streamlit` 可选组传递）；② 破 L7 JSONL 12 键/CSV 9 列/逐行体积暴涨；③ `pv` 含首日锚点/重复末日快照（P05/DV-3），收益口径不唯一；④ 破坏默认零行为与旧测试 | 生态工具需额外读 npz；行/列方向若误用会错位（文档+T-8 校验）；sidecar 新文件不在旧测试断言内但目录会多一个文件 |
| **D-3** | M4 DSR = 独立新纯函数 `deflated_sharpe_ratio_effective(returns, *, n_eff, n_trials, trial_sharpe_ratio_std, risk_free_rate=0.0)`；`1 <= n_eff <= n_trials` fail-loud；复用 `expected_max_sharpe_ratio` + `probabilistic_sharpe_ratio`；旧 `TrialsContext`/`evaluate_trials`/`TrialsResult`/`TRIALS_METHOD` 零改 | ① 给 `evaluate_trials` 加可选 `n_eff` 关键字；② 给 `TrialsContext` 加 `n_eff` 字段；③ 重写 DSR 公式/把 n_eff 写入 `TRIALS_METHOD` | ① 改判定表分支与返回语义，触 L1 16 例精确集合；② 进 `manifest.config` 膨胀且改 6 标量锁；③ 超出范围且破坏可复现 | 新函数与旧 DSR 双入口需文档说明（非 replace）；调用方需自己持有 `n_eff`/`n_trials` 上下文；不产出 `TrialsResult` 包装 |
| **D-4** | `estimate_neff` **method 必填**（`li_ji` / `participation_ratio` / `onc`），无默认估计器、无静默回退 `n_trials`；`NeffEstimate` 记录 method/参数；`compare_neff_estimators` 显式多口径并列；输出 clamp 仅作数值守卫并保证 `1 <= n_eff <= n_trials` | ① 默认用 Li-Ji/ONC；② 只提供调用方显式 `n_eff` 不做估计器；③ 估计器失败返回 `n_trials` 或 `None` 静默降级 | ① Q1/S21 证明口径变化可将 DSR 0.52→0.91，暗默认制造虚假确定性；② 无法完成 U-P064c-4 裁决的可插拔估计器与 Q1 复算；③ 掩盖零方差/非有限/秩亏数据错误 | 调用方需显式选方法/参数；ONC 成本高；Li-Ji/PR 非 DSR 校准（需跨域披露）；敏感性需调用方自行并列/报告 |
| **D-5** | `li_ji` = `Σ f(abs(λ))`（`f(x)=I(x>=1)+(x-floor x)`）；`participation_ratio` = `(Σλ)^2/Σλ^2`；`onc` = ONC 风格**基聚类**（距离 `sqrt(0.5(1-ρ))`、行向量 KMeans、silhouette `q=E[S]/sqrt(V[S])`、k=2..K-1、`repeat=5`、`seed=42`、固定 random_state 公式；**无高层再聚类**）；`sklearn` 懒加载 | ① 完整实现 S20 的高层再聚类；② 直接用平均相关经验式 `K/(1+(K-1)ρ̄)`（T4 未验证线索）；③ 用 `arch`/OpenQuant 包实现 | ① 增加递归复杂度/运行时间且本批无验证基线；② T4 来源未核实且存在极值口径失配（补充调研 §9）；③ 违反零新依赖 | ONC 为简化版（O-5），seed 依赖/无结构≥2 簇/耗时；Li-Ji 为 genomics 公式；PR 为谱秩；均非唯一真理 |
| **D-6** | M5 路线② core：`NoRegretPolicy` Protocol + `NoRegretEnsembleResult` + `run_no_regret_ensemble(TrialReturns, *, policy, initial_weights=None)`；权重 `w_t` 只用于第 t 期收益、`update(r_t)` 在观测后产出下一期权重；`initial_weights=None` → 均匀 1/K；输出权重和∈[1±1e-6] 等 fail-loud；`policy.update` 异常原样传播 | ① 直接复用 `StrategyAllocationManager` 并 for 循环写在 `core`（core→agents）；② 无 driver 只给 Protocol；③ 把最终权重直接当回测净值/接 ReleaseGate | ① 反向依赖违反分层（`core/lifecycle.py:496` 约定）；② 无共享时序/校验/元数据契约；③ 无撮合/成本/持仓约束，会伪造「回测收益」 | 结果为权重/收益序列，不是引擎回测；不接入报告/门禁；`K=1` 时权重恒 1（无信息但合法）；调用方需读盘/构造 TrialReturns |
| **D-7** | 适配器放 `agents/calibration_adapter.py`（新文件，agents→core 单向）；`StrategyAllocatorPolicy` allowlist = `("hedge","ftrl","ucb","mean_variance")`；**显式拒绝 `thompson` 与未知类型**（不让 manager 默认回退 FTRL）；记录 `parameters`；`update` 校验收益/日期/权重 | ① 在 `core/calibration.py` 内 import agents；② 直接在 `agents/strategy_allocator.py` 改 `StrategyAllocationManager` 支持返回元数据/注入 RNG；③ 允许 thompson 直接跑 | ① 违反分层/导入方向；② 改动既有 859 行模块，影响 multi_strategy_engine 与 13 例既有测试；③ 全局 `np.random` 不可复现（P03 注记） | 新 agents 文件不在 import-linter 监控根包（与既有 agents 同）；thompson 需未来注入 RNG 才可纳入（O-4）；`mean_variance` 解析解成本/数值稳定性需注意 |
| **D-8** | 路线①/③仅在 DESIGN §3.8 固定 `MCSInput/MCSResult`、`SPAInput/SPAVerdict` 字段语义与触发条件（O-1）；**本批不创建占位函数/类型空壳**；不改 `NestedReport`/`ReleaseGate` | ① 本批实现自研 MCS/SPA bootstrap；② 引入 `arch`/R；③ 先建 `NotImplementedError` 占位函数/空壳类型；④ 扩展 `NestedReport` 加存活集/权重字段 | ① 无 `arch`/R 零依赖路径，bootstrap 正确性与成本高、缺 benchmark 流；② 违反零新依赖（S18/S19）；③ 违反 N-8（禁止空壳）且误导调用方；④ 触 P-064b 16+4 契约锁 | 路线①/③能力空缺延续至后续批；SPA/StepM 需先补 benchmark 数据源；M4 sidecar 已为未来损失矩阵提供相邻基础但非完整替代 |
| **D-9** | 非本批语义按裁决锁定：M6 = B-5a 延后（不改 `HypothesisSpec`）；M8 = B-6a 文档/流程（不改 registry/StrategyMeta，SR 26-2 仅文档锚点）；声明/水印 = B-7a 不动（`validation.py`/`additional_info`/`TRIALS_METHOD`/水印零改）；P-064a/b 与旧观察项零改 | ① 顺手加 `n_eff` 到 `TRIALS_METHOD`/声明/水印；② 本批改 `max_rounds` 多轮；③ 给 registry/StrategyMeta 加审核态 | 分别触 L1/L5/L6 精确集合锁、P-064a 测试/版本化、ADR-0010 新增面与范围失控；U-P064c-7/8/9 已显式裁决 | 公开声明仍只写 DSR 能力（需文档披露）；后续若对外暴露 `n_eff` 须开 B-7b 加法批 + 同步测试；M8 仅流程无机械校验 |
| **D-10** | `SearchOptions.persist_returns: bool = False` 末尾字段 + `__post_init__` bool 校验；sidecar 只收**有效 trial**（`np.isfinite(per_period_sharpe)`，与 `n_trials` 同集合）；`trial_returns_from_series` 要求所有有效 trial 索引逐位一致；失败/无效 trial 留在 ledger，不进 sidecar；不向 `SearchSummary` 写入新字段 | ① 为 `persist_returns` 加在 `SearchOptions` 中间破坏位置参数；② 把失败/无效 trial 补零/NaN 进矩阵；③ 取各 trial 日期交集静默对齐；④ 额外改 `TrialLedger` 格式/`SearchSummary` | ① 破旧位置调用；② 静默污染相关矩阵/DSR；③ 静默改变样本长度，不可复现；④ 触 L7 16 例精确键/列锁 | 失败 trial 无法在 sidecar 中审计（仍可查 JSONL）；日期不一致时搜索在 sidecar 步骤中止（RuntimeError，无 summary）；无 `n_trials=0` 空 sidecar |
| **D-11** | 错误/失败语义：`CalibrationError(ValueError)`（数据/参数/协议失败 fail-loud）；sidecar I/O `FileNotFoundError`/`OSError` 原样；engine 在 `finalize` 前写 sidecar，捕获 `(CalibrationError, OSError)` 包装为 `RuntimeError("trial returns sidecar 写入失败（登记即承诺，中止）: ...")`；不静默跳过、不部分写入（tmp+replace）；`n_trials==0` 不写 sidecar | ① sidecar 写失败仅 warning 后继续 finalize；② 先把 summary 写完再写 sidecar；③ `n_trials==0` 写空 npz；④ 校验失败静默取子集 | ① 出现「登记完成但无 sidecar」的隐蔽不一致；② 失败后 summary 存在会被误认为完整；③ 空数组诱发下游除零/伪造；④ 隐藏数据缺口与错误 | 失败中止会留 jsonl 残留（同 ledger 写入失败策略，下一次同 search_id 被拒）；调用方需清理目录/换 search_id；n_trials=0 无 sidecar 需下游处理文件不存在（O-6） |
| **D-12** | 零新依赖/性能：仅用 numpy/pandas/scipy 与既有 scikit-learn（懒加载）；不新增 pyarrow/fastparquet/arch；不引入网络/CLI/CI；ONC 不优化/不并行，成本在文档/结果中披露 | ① 引 `pyarrow` 用 parquet；② 引 `arch` 直接调 MCS/SPA；③ 为提速重写 ONC/向量化 KMeans/并行 | ① 核心依赖未声明（Q3）且破坏可移植；② 不在仓依赖（S18），违反零新依赖；③ 超出范围且失去与 S20 描述的可复核对应 | ONC K 百级耗时高（Q1 K=60 ~2.4-3.7s/seed）；sidecar 文件体积随 K×T 线性增长（Q2：1000×500 ~3.7MiB；5000×500 ~18MiB 外推）；不承诺性能 SLA |
| **D-13** | 测试/文档/目标：新测试 2 文件 **24 例**（`test_p064c_calibration.py` 14 + `test_p064c_ensemble.py` 10）；不修改任何既有测试文件；不新增 CLI/CI job；文档更新归 Step 9/10（CHANGELOG/CODE_WIKI/PROGRESS；本步仅 DESIGN + 状态回写）；目标终态 collect **2038** / 全量 **2037 passed + 1 skipped** / mypy **178·0** / black **384** / lint 3 kept / lock 0 / 本批 24/24 / 新模块覆盖 ≥90% / golden 25 | ① 把新测试塞进既有 L1/L7/L10 文件；② 新增 CLI 子命令/CI 矩阵；③ 只写代码不写设计/测试目标 | ① 破旧测试文件零 diff 守卫且难追溯；② 范围扩大、跨层接线未设计；③ 违背可验收与 RULE-1 | 新测试需自建 synthetic fixture/精确谱夹具；文档维护成本；Step 5/9 需按目标终态复测并回填实测值（不得预填） |
| **D-14** | 未决/遗留边界：Step 3 时 U-P064c-10/11 保持未关闭（设计约束承接；**后续 2026-12-17 用户指令关闭，见 §15**）；旧观察项 U-P064a-1/O-P064a-3/O-P064b-1..5 留观察；search resume 未实现；sidecar 无版本迁移/不支持变长日期；M5 结果不接入报告/门禁/生命周期 | ① 借本批关闭 U-10/11 或顺手修旧观察；② 本批实现 resume/多版本 sidecar schema；③ 把 M5 接入 ReleaseGate/报告 | ① 超裁决范围且混入无关修复；② 范围膨胀；③ 改变 P-064b 契约且语义未定（集成权重非引擎回测） | 若干已知缺口留到后续批；调用方需按 O 项知道能力边界；Step 4 复审需核对这些边界无越界承诺 |

**U-P064c-1..11 → 裁决/设计落点映射**：

| 未决 | 裁决（§8.2） | 设计落点 |
|---|---|---|
| **U-P064c-1** | B-8b | §1.1 / D-1 / D-9 / D-13 |
| **U-P064c-2** | 独立新纯函数（显式 `n_eff`），旧接口零改 | §3.3 / D-3 / INV-1 / INV-3 |
| **U-P064c-3** | opt-in sidecar `.npz` compressed + 显式 dtype + `allow_pickle=False`；仅有效 trial；parquet 排除 | §3.4 / §3.5 / D-2 / D-10 / D-11 / INV-4 / INV-5 |
| **U-P064c-4** | 显式 `n_eff` fail-loud + 可插拔估计器（记录方法/参数/seed+敏感性） | §3.2 / §3.3 / D-4 / D-5 / INV-2 / INV-6 |
| **U-P064c-5** | 路线②优先（core 协议+agents 适配）；①/③仅接口预留 | §3.6 / §3.7 / §3.8 / D-6 / D-7 / D-8 / INV-9 |
| **U-P064c-6** | 新独立纯函数/结果类型；不改 `NestedReport`/`ReleaseGate`；共享 M4 入口 | §3.6 / §3.8 / D-8 / T-15..T-24 |
| **U-P064c-7** | B-5a 延后 | §3.9 / D-9 / O-3 |
| **U-P064c-8** | B-6a 文档/流程 | §3.9 / D-9 / O-2 |
| **U-P064c-9** | B-7a 默认不动 | §3.9 / D-9 / O-7 |
| **U-P064c-10** | Step 3 按设计约束承接；**2026-12-17 用户指令关闭**（RESEARCH §8.3 / 本文 §15） | §7 / §8 / D-12 / D-13 / O-8 |
| **U-P064c-11** | Step 3 按设计约束承接；**2026-12-17 用户指令关闭**（RESEARCH §8.3 / 本文 §15） | §3.9 / D-14 / INV-10 / INV-12 / O-8 |

---

## 5. 不变式（INV-1..INV-12）

| # | 不变式 |
|---|---|
| **INV-1** | 旧契约零回归：`core/trials.py` 零 diff（`TrialsContext` 6 标量 / `TrialsResult` 7 字段 / `TRIALS_METHOD` 9 键 / `evaluate_trials` 判定表与数值 / `additional_info["trials"]` 7 键）；`core/validation.py`、`core/selection.py`、`core/negative_control.py`、`core/nested_walk_forward.py`、`core/oos.py`、`core/registry.py`、`core/strategy.py`、`core/engine_v2.py`、`core/analytics.py` 零 diff；L1/L2/L3/L4/L5/L6/L9/L10 既有测试零改通过 |
| **INV-2** | 有效试验数边界 fail-loud：`deflated_sharpe_ratio_effective` 要求 `n_trials` 非 bool int >=1、`n_eff` 有限实数、`1 <= n_eff <= n_trials`、`std` 有限 >=0；越界/NaN/Inf/bool 抛 `CalibrationError`；不 clamp、不回退 `n_trials`；`estimate_neff` 输出 `1 <= n_eff <= K`、`K>=2/T>=3`、每行方差>0、非有限/零方差/未知 method/非法 repeat/seed 抛 `CalibrationError` |
| **INV-3** | DSR 公式等价：`deflated_sharpe_ratio_effective(returns, n_eff=n, n_trials=n, std=s, risk_free_rate=rf)`（n 为满足 1<=n<=n_trials 的数值）与 `deflated_sharpe_ratio(returns, n_trials=n, trial_sharpe_ratio_std=s, risk_free_rate=rf)` 逐位相等；短样本/常数序列返回 NaN 行为一致；新函数不改变 `evaluate_trials` 任何分支 |
| **INV-4** | sidecar schema 确定性：`returns.npz` 恰好含 `schema_version/search_id/param_ids/dates/values` 五键；`schema_version==1`；字符串为显式 Unicode、日期 `datetime64[ns]` tz-naive、values float64 有限；`np.load(..., allow_pickle=False)` 可读（不依赖 pickle）；写入用 tmp+replace，成功无 `.tmp` 残留，目标已存在时拒绝覆盖 |
| **INV-5** | sidecar 诚实与隔离：仅收录有效 trial（有限 Sharpe，与 `n_trials` 同集合）；失败/invalid trial 不进入矩阵、不补零/不插值/不截断；有效 trial 日期索引逐位一致否则 `CalibrationError`（engine 包装 `RuntimeError`）；默认 `persist_returns=False` 不写文件/零行为变化；`n_trials==0` 不写 sidecar；旧 JSONL/CSV/summary 键集/列集不变 |
| **INV-6** | 估计器确定性与披露：同一输入/method/参数/seed 下 `estimate_neff` 逐位/整数确定（ONC random_state 由 `(seed,k,r)` 公式决定）；`NeffEstimate.to_dict()` JSON-safe 且含 method/n_eff/n_trials/parameters；`compare_neff_estimators` 按传入 methods 顺序返回、不去重/不暗选；`li_ji`/`participation_ratio` 公式与 S30/谱参与率一致并各在 [1,K] |
| **INV-7** | M5 无前视与契约：`run_no_regret_ensemble` 对每个 t：`weights_history[t]=w_t`、`portfolio_returns[t]=w_t·r_t`，`update(r_t)` 仅在观测 r_t 后调用并产出 w_{t+1}；`update` 恰好调用 T 次、传入当期收益副本与 ISO 日期；`initial_weights=None` → 1/K；任何权重非法（shape/NaN/Inf/负/和偏离 1e-6/bool）抛 `CalibrationError`；`policy.update` 自身异常原样传播 |
| **INV-8** | M5 结果自洽与 JSON 安全：`NoRegretEnsembleResult` 的 `param_ids/dates` 与输入一致、`weights_history` shape (T,K) 且 index=dates/columns=param_ids、每行和 1±1e-6、`portfolio_returns` len T、`final_weights` len K 和 1±1e-6、所有数值有限；`to_dict()` 可用 `json.dumps(..., allow_nan=False)` 序列化；构造共享副本不暴露可变内部引用 |
| **INV-9** | 跨层与适配器：`core/calibration.py` 无 `agents`/`batch_backtest`/`live`/`services`/`strategies` import；`agents/calibration_adapter.py` 单向依赖 `core.calibration` + 既有 `agents.strategy_allocator`；适配器仅允许 `hedge/ftrl/ucb/mean_variance`，显式拒绝 `thompson` 与未知类型；同输入/adapt_meta/日期下适配器与 `StrategyAllocationManager.update` 权重逐位相等 |
| **INV-10** | 零新依赖/无网络/M6-M8 不越界：`pyproject.toml`/`uv.lock`/`.github/` 零 diff；新源码无 requests/httpx/urllib.request/socket 等网络调用；无 M6/M8/MCS/SPA/MCSInput 等可执行符号；不修改 `HypothesisSpec.max_rounds`、`PluginEntry`、`StrategyMeta`、声明/水印；`sklearn` 仅 onc 内懒加载 |
| **INV-11** | 错误分层：参数/数据/协议/状态失败 → `CalibrationError(ValueError)`（新模块公开函数）；纯 I/O 缺失/失败 → `FileNotFoundError`/`OSError`（`read/write_trial_returns`；目标已存在/重复写入 → `CalibrationError` 按 §3.4）；engine sidecar 失败包装 `RuntimeError` 前置前缀「trial returns sidecar 写入失败（登记即承诺，中止）」；不静默吞错、不返回占位值/None 伪造成功 |
| **INV-12** | 改动面/范围守卫：生产代码仅 `core/calibration.py`（新）、`agents/calibration_adapter.py`（新）、`core/trial_ledger.py`（加法 SearchOptions 字段+校验）、`batch_backtest/engine.py`（opt-in 接线）；测试仅两个新文件；既有测试文件零 diff；golden 25 零重录；TSP 零代码复制；`core/trials.py`/`core/trial_ledger.py` 旧字段与格式零漂移 |

---

## 6. 接口清单（供 IMPL 固定降落的签名；18 项）

| # | 符号 | 签名/形态 | 说明 |
|---|---|---|---|
| 1 | `CalibrationError` | `class CalibrationError(ValueError)` | `core/calibration.py` 统一域错误 |
| 2 | `RETURNS_SIDECAR` | `str = "returns.npz"` | sidecar 文件名常量 |
| 3 | `RETURNS_SCHEMA_VERSION` | `int = 1` | sidecar schema 版本 |
| 4 | `NEFF_METHODS` | `tuple[str, ...] = ("li_ji", "participation_ratio", "onc")` | 支持的估计器方法（无默认） |
| 5 | `TrialReturns` | frozen dataclass：`search_id: str`、`param_ids: tuple[str,...]`、`dates: pd.DatetimeIndex`、`values: np.ndarray` + §3.1 校验 | 对齐的有效 trial 收益矩阵（K×T） |
| 6 | `trial_returns_from_series` | `(search_id: str, items: Sequence[tuple[str, pd.Series]]) -> TrialReturns` | 纯构造；日期索引必须逐位一致，失败 `CalibrationError` |
| 7 | `write_trial_returns` | `(path: Path, returns: TrialReturns) -> Path` | compressed npz 原子写；拒绝覆盖；`OSError` 上抛 |
| 8 | `read_trial_returns` | `(path: Path) -> TrialReturns` | `allow_pickle=False` 严格读取；schema 问题 `CalibrationError` |
| 9 | `NeffEstimate` | frozen dataclass：`n_eff: float`、`method: str`、`n_trials: int`、`parameters: dict[str, Any]` + `to_dict()` | 估计结果+审计元数据 |
| 10 | `estimate_neff` | `(returns: TrialReturns 或 np.ndarray, *, method: str, repeat: int = 5, seed: int = 42) -> NeffEstimate` | method 必填；三分法（§3.2） |
| 11 | `compare_neff_estimators` | `(returns: TrialReturns 或 np.ndarray, *, methods: Sequence[str], repeat: int = 5, seed: int = 42) -> tuple[NeffEstimate, ...]` | 显式多估计器敏感性并列 |
| 12 | `deflated_sharpe_ratio_effective` | `(returns: Sequence[float] 或 np.ndarray, *, n_eff: float, n_trials: int, trial_sharpe_ratio_std: float, risk_free_rate: float = 0.0) -> float` | 独立 M4 DSR 纯函数（§3.3） |
| 13 | `NoRegretPolicy` | `Protocol`：`name: str`、`parameters: Mapping[str, Any]`、`update(period_returns: np.ndarray, *, date: str 或 None = None) -> np.ndarray` | M5 路线②策略协议（类型契约） |
| 14 | `NoRegretEnsembleResult` | frozen dataclass（§3.6 七字段）+ `to_dict()` | M5 路线②结果（权重/收益/元数据） |
| 15 | `run_no_regret_ensemble` | `(trial_returns: TrialReturns, *, policy: NoRegretPolicy, initial_weights: Sequence[float] 或 None = None) -> NoRegretEnsembleResult` | M5 路线②无前视驱动 |
| 16 | `ALLOWED_ALLOCATOR_TYPES` | `tuple[str, ...] = ("hedge", "ftrl", "ucb", "mean_variance")`（`agents/calibration_adapter.py`） | 确定性 allowlist（thompson 排除） |
| 17 | `StrategyAllocatorPolicy` | `__init__(strategy_names, *, allocator_type="hedge", adapt_meta=True, **allocator_kwargs)` + `name`/`parameters`/`update(period_returns, *, date=None)` | 适配 `StrategyAllocationManager`（§3.7） |
| 18 | `SearchOptions.persist_returns` | `bool = False`（末尾字段，`core/trial_ledger.py`） | M4 sidecar opt-in 开关 |

---

## 7. 测试设计（T-1..T-24；2 文件 24 例；不参数化以保持 collect 精确 +24）

**夹具约定**：除 engine 集成用 `tests/_synth_fixture.py` 风格临时 pkl 外，矩阵类测试用确定性合成收益（`np.random.default_rng(固定 seed)`）；需要**精确相关矩阵**时用谱夹具 `X = U @ diag(sqrt(λ * (T - 1))) @ Z`（`Z` 为 T≥K+1 的零均值正交行向量，行=标准化收益）从而 `corr(X) = U diag(λ) U^T` 可手算期望（Li-Ji/PR）。所有测试不写仓内数据目录、不访问网络、不依赖 `data/`、`pytest` 单例无参数化。

**文件 A** `tests/test_p064c_calibration.py`（14 例）：

- **T-1** `deflated_sharpe_ratio_effective` 对拍：与 `core.trials.deflated_sharpe_ratio` 在 `n_eff=n_trials=n`（整数与浮点小数值）逐位相等；`sr0` 与 `expected_max_sharpe_ratio` 一致；`n_eff=1` 行为一致；不同 `risk_free_rate` 传入正确；
- **T-2** `deflated_sharpe_ratio_effective` 校验/边界：`n_eff<1`、`>n_trials`、NaN/Inf、bool、`n_trials<1`/非 int/bool、`std<0`/NaN/Inf、`risk_free_rate` 非有限 → `CalibrationError`；短收益(<3) / 常数序列 → `NaN`（不抛，与旧 DSR 一致）；
- **T-3** `estimate_neff(li_ji)`：谱夹具下单位阵（λ=1×K）→ `K`；全同相关（λ=K,0…）→ `1.0`；手算 K=4 等组相关 ρ=0.9（λ=[3.7,0.1,0.1,0.1] → `1.7 + 3*0.1 = 2.0`）**pytest.approx 容差内精确**（浮点上 `1.7+3*0.1=2.0000000000000004` 量级，严格相等不可行；Step 4 P3-4）；输出 ∈ [1,K]；
- **T-4** `estimate_neff(participation_ratio)`：单位阵 → `K`；全同 → `1.0`；手算 K=4 ρ=0.9（`16/(3.7²+3*0.1²) = 16/13.72`）容差内精确；输出 ∈ [1,K]；
- **T-5** `estimate_neff(onc)`：6 行两块（块内高相关/块间低相关）谱夹具 → `n_eff` 为整数值、∈ [2,K-1]；**预期值（如 2.0）按固定夹具+固定 seed 在 Step 9 实测校准后锁定**，不跨 seed 硬断言（Step 4 探针：同夹具 seed=0/20261216→k=2、seed=42→k=4，seed 敏感性呼应 O-5；措辞与 IMPL/CHECKLIST 统一为「不跨 seed」，Step 8）；同 seed 再调结果逐位一致；不同 seed 合法返回；`parameters == {"repeat": ..., "seed": ...}`；大 K 不测（成本披露 O-5）；
- **T-6** `estimate_neff` 校验与 `NeffEstimate`：非 2D、K<2、T<3、NaN/Inf、零方差行（常数行）、未知 method、bool/非法 repeat/seed → `CalibrationError`；`NeffEstimate.to_dict()` 键集/JSON-safe（`allow_nan=False`）、参数嵌套 JSON-safe 校验、n_eff 越界构造拒绝；
- **T-7** `compare_neff_estimators`：显式 methods `("li_ji","participation_ratio")` 返回顺序一致且各自等于单独 `estimate_neff`；空/重复/未知 method → `CalibrationError`；`to_dict` 列表可 JSON 序列化；
- **T-8** `TrialReturns` 校验与只读：合法构造（K≥1, T≥2）；`param_ids` 重复/空/非 str；`dates` 非 DatetimeIndex/重复/非单调/tz-aware/长度<2；`values` 形状错/非有限/非数值；`values` 内部副本 `writeable=False`；`search_id` 空拒绝；
- **T-9** `trial_returns_from_series`：对齐 series 保序堆叠 (`K×T`) 与逐位数值；索引不一致/长度差异/非 Series/空 items/重复 param_id/非有限值/日期 tz-aware → `CalibrationError`；不补零/不截断（错误计数/输出长度验证）；
- **T-10** sidecar 写入/回读 roundtrip：`write_trial_returns` → 文件存在、`np.load(..., allow_pickle=False)` 直接读取恰好 5 键、dtypes（int64/U/datetime64[ns]/float64）、日期含时间精度保留；`read_trial_returns` 与原始 `TrialReturns` 逐字段等价；无 `.tmp` 残留；目标已存在 → `CalibrationError`；返回路径正确；
- **T-11** sidecar 读取/损坏错误：缺文件 `FileNotFoundError`；缺键/多键/`schema_version` 错误/形状错/非有限 values/object 数组（`allow_pickle=False` 抛错包装）→ `CalibrationError`；错误信息含路径/原因；
- **T-12** engine opt-in 集成：`SearchOptions(persist_returns=True)` 的真实小夹具 `run_param_grid`（复用 `_write_fixture` 模式）→ `ledger_dir/returns.npz` 存在且可读；`param_ids` 顺序/集合=有效 trial；`values` 行数=`n_trials`、列数=收益期数；旧 `trials.jsonl` 12 键/`trials.csv` 9 列/`summary.json` 9 键不变；`additional_info["trials"]` 7 键不变；`batch.last_search` 字段不变；同夹具 `SearchOptions()`（默认）不写 sidecar 且旧产物一致；
- **T-13** engine 聚集/失败 trial 排除：构造含失败 trial（factory 抛异常）与有效 trial 的搜索，`persist_returns=True` → sidecar 仅含有效 param_ids；ledger 仍记录失败行（JSONL 键不变）；`n_trials==0`（全部失败/无效）→ 不生成 `returns.npz`、summary `status="skipped_no_valid_trials"`；`SearchOptions(persist_returns="yes")` → `ValueError`（`__post_init__`）；
- **T-14** engine sidecar 失败语义：monkeypatch `batch_backtest.engine.write_trial_returns` 抛 `OSError`/`CalibrationError` → 搜索抛 `RuntimeError` 且消息含「trial returns sidecar 写入失败（登记即承诺，中止）」；目标 `returns.npz` 不存在、`summary.json` 不存在（若在 finalize 前）；jsonl 残留符合失败中止语义（不静默继续）；默认关闭路径不调用分派（monkeypatch 断言零调用）。

**文件 B** `tests/test_p064c_ensemble.py`（10 例）：

- **T-15** `run_no_regret_ensemble` happy path：脚本化 fake policy（记录调用参数、返回预设下一期权重的序列）→ `weights_history` shape (T,K)/columns=param_ids/index=dates；`portfolio_returns` 逐位等于 `w_t · r_t`；`final_weights` = 第 T 次 update 返回值；update 调用恰好 T 次且第 t 次传入 `r_t.copy()` 与 `dates[t]` 的 ISO 字符串；无前视（第 t 期权重不含 r_t 之后信息；脚本使 w_{t+1} 依赖 r_t 验证）；
- **T-16** `initial_weights` 与 K=1：`None` → 均匀 1/K；自定义合法权重作为第 0 期应用权重；长度错/负/非有限/和偏离 1e-6/bool → `CalibrationError`；K=1 单 trial 全 1 权重合法且权重历史/收益/最终权重正确；
- **T-17** policy 契约校验/异常传播：缺 name/parameters/update 或类型错 → `CalibrationError`；`name=""`/parameters 非 JSON-safe → `CalibrationError`；update 返回错 shape/负/非有限/和偏离 1e-6/非数值 → `CalibrationError`（含 index/policy 名）；policy.update 抛自定义异常 → 原样传播（`pytest.raises(MyError)` 无包装）；不改调用方 `TrialReturns`；
- **T-18** `NoRegretEnsembleResult` 校验与 `to_dict`：非法构造（形状/列名/index 不等/负权重/和偏离/非有限/NaN parameters）→ `CalibrationError`；合法 `to_dict()` 键集/日期 ISO/嵌套 list/参数深拷贝；`json.dumps(..., allow_nan=False)` 成功；修改 `to_dict()` 返回值不影响结果内部；
- **T-19** 适配器对拍（hedge/ftrl/ucb/mean_variance 循环）：`StrategyAllocatorPolicy(names, allocator_type=..., adapt_meta=True)` 与直接 `StrategyAllocationManager(names, allocator_type=...)` 吃同一确定性收益序列（K=3、T=20、固定 seed）→ 每步权重逐位相等、`name` 前缀/`parameters` 含 allocator_type/adapt_meta/kwargs；`portfolio_returns` 与 manager 的 `portfolio_returns` 逐位相等（在 driver 端到端同口径验证）；`allocator_kwargs` 如 `{"learning_rate": 0.05}` 透传记录；
- **T-20** 适配器校验/禁用项：空/重复/非 str 策略名 → `CalibrationError`；`allocator_type="thompson"` 显式拒绝（消息说明全局 RNG/O-4）；未知类型拒绝（不静默回退 FTRL）；`adapt_meta` 非 bool 拒绝；update 收益错长度/非有限/非 1D → `CalibrationError`；非法 date 字符串 → `CalibrationError`；合法 `date=None` 与 ISO `date` 行为不同（manager `weight_history` 记录 date 为 datetime）；
- **T-21** 零新依赖与方向静态守卫：AST 检查 `core/calibration.py` 不 import `agents`/`batch_backtest`/`live`/`services`/`strategies`/`core.engine_v2`/`core.validation`/`core.selection`/`core.nested_walk_forward`/`core.oos`；仅 `core.trials` 允许的 core 内部依赖；`sklearn` 仅出现在 `estimate_neff` / 懒加载函数体（无模块顶层 `import sklearn`）；`agents/calibration_adapter.py` 顶层允许 `core.calibration` + `agents.strategy_allocator`；`core/` grep 无 `agents` import；锁文件零 diff 由 N-3 门禁核验（本测试不做 git 调用）；
- **T-22** M4→M5 端到端共享入口：构造 `TrialReturns` → `write_trial_returns`/`read_trial_returns` → `estimate_neff(..., method="li_ji")` + `compare_neff_estimators` + `deflated_sharpe_ratio_effective`（用读回后某 trial 收益）+ `run_no_regret_ensemble(..., policy=StrategyAllocatorPolicy(["a","b","c"], allocator_type="hedge"))` → 全部成功、数值有限、权重和 1、`to_dict` JSON-safe；`portfolio_returns` 与直接 manager 对齐；
- **T-23** 估计器敏感性示例（回归 Q1 精神，不依赖外部数据）：构造分块相关收益（固定 seed），`compare_neff_estimators` 返回 `li_ji` / `participation_ratio` 不等于名义 K 且分别与 `estimate_neff` 一致；用同一 best trial 的 `deflated_sharpe_ratio_effective(..., n_eff=est.n_eff, n_trials=K, ...)` 得到随估计器变化的 DSR（有限且不相同；仅断言方向/范围/可复算，不锁绝对数值以免跨版本脆弱，或按固定 seed 锁关键值在 Step 9 记录）；
- **T-24** 适配器与核心结果组合/边界：`run_no_regret_ensemble` 用 `StrategyAllocatorPolicy` 传入 `TrialReturns`（K=2, T=5）→ `weights_history`/`portfolio_returns`/`final_weights` 均通过 `NoRegretEnsembleResult` 校验；同输入重复调用（新建适配器同参数）逐位可复现（无全局 RNG）；`run_no_regret_ensemble` 传入非 `TrialReturns` → `CalibrationError`；`NoRegretPolicy` 鸭子类型缺 `parameters` 的 fake → `CalibrationError`。

> **计数**：T-1..T-14 = 14；T-15..T-24 = 10；共 **24** 例。**collect 目标 = 2014 + 24 = 2038**；全量目标 = 2013+24=**2037 passed + 1 skipped**。不新增参数化用例（若 Step 5 为边界采用参数化，须同步更新本计数与目标终态，不得静默漂移）。

---

## 8. 契约锁（L1..L10）

| 锁 | 位置 | 现状断言 | P-064c 处置 |
|---|---|---|---|
| **L1** | `tests/test_u_p051b_8_trials_multiple_testing.py`（16） | `TrialsContext` 6 标量 / DSR 判定表 / `TrialsResult` 7 字段 / `TRIALS_METHOD` 9 键 / `additional_info["trials"]` 7 键 / 声明 6 键 / 限制 5 条 / 水印 | **保持**：`core/trials.py` / `core/validation.py` 零 diff；M4 新函数在 `core/calibration.py` 独立；无新声明键（B-7a） |
| **L2** | `tests/test_p051c_oos.py`（11） | `OOSReport` 9 字段 / `run_engine` / decay | **保持**：`core/oos.py` 零 diff |
| **L3** | `tests/test_p051c_lifecycle.py`（29） | `StageEvidence` 11 字段 / `ReadinessCriteria` 7 参 / 四值决策序 | **保持**：`core/lifecycle.py` 零 diff；M5 结果不接 lifecycle |
| **L4** | `tests/test_walk_forward.py`（6） | rolling / expanding / purge / test 不重叠 | **保持**（零改） |
| **L5** | `tests/test_validation_declaration.py`（4） | `known_limitations` 5 / `multiple_testing` 6 键 / `out_of_sample` 形态 | **保持**（B-7a / D-9） |
| **L6** | `tests/test_a13_research_watermark.py`（10） | 水印 8 行真值表 | **保持**（零改） |
| **L7** | `tests/test_p062_search_trial_registration.py`（16） | ledger JSONL 12 键/CSV 9 列/summary 9 键、`results` 6 键/report_data 4 键、`additional_info` 仅 +trials | **保持**：`SearchOptions.persist_returns` 默认 False 不触旧路径；sidecar 是独立文件；JSONL/CSV/summary 键集/列集零改；旧 `SearchOptions()` 行为不变 |
| **L8** | `tests/test_golden_baseline.py`（9）+ `-k golden` **25** | golden 零重录 | **保持**（新模块不进 golden 面） |
| **L9** | `tests/test_walk_forward_engine.py`（6） | 空壳占位行为 | **保持**（零改） |
| **L10** | P-064a 两测试（14+5）+ P-064b 两测试（16+4）= **39** | selection/negative_control/nested_walk_forward/ReleaseGate 契约；legacy JSONL 12 键；`NestedReport` 9 键/`FoldEvidence` 8 字段 | **保持**：上述模块零 diff；旧观察项不修；`SearchOptions` 旧字段/legacy 行键不变 |

> 既有测试文件（L1-L10 对应的 10 个文件）在 Step 9 **零 diff**；新增测试只在 T-1..T-24 两个新文件。

---

## 9. 范围守卫（N-1..N-8；机械可检）

| # | 守卫 | 机械检查 |
|---|---|---|
| **N-1** | 不实现 M6/M8/M5 路线①③/PBO：无 e-process/online FDR、`max_rounds` 多轮、MCS/SPA/StepM/winner's curse、registry 审核态 | 新源码 grep（分别匹配）`onlineFDR`、`online_fdr`、`e_process`、`e-value`、`e_value`、`\bmcs\b`、`\bspa\b`、`\bstepm\b`、`winner.s.curse`、`HypothesisSpec`、`max_rounds` → 0（`core/calibration.py`/`agents/calibration_adapter.py`）；`core/selection.py`/`core/validation.py`/`core/registry.py`/`core/strategy.py`/`core/nested_walk_forward.py` diff 空 |
| **N-2** | 不改既有核心行为 | `git diff --name-only -- core/trials.py core/validation.py core/selection.py core/negative_control.py core/nested_walk_forward.py core/oos.py core/lifecycle.py core/engine_v2.py core/analytics.py core/registry.py core/strategy.py core/metrics.py` → 空；允许改动仅 `core/trial_ledger.py`（仅 SearchOptions 加法）与 `batch_backtest/engine.py`（仅 opt-in sidecar 捕获/写入及 import）；`core/calibration.py`/`agents/calibration_adapter.py` 新建 |
| **N-3** | 零新依赖/零网络/零 TSP | `git diff -- pyproject.toml uv.lock .github/workflows/` → 空；新源码 grep（**统一加 `\b` 词边界，防 `search_id` 含 "arch" 子串误报**，Step 4 P3-3）：`\brequests\b`、`\bhttpx\b`、`\burllib\.request\b`、`\bsocket\b`、`\bopenai\b`、`\banthropic\b`、`\barch\b`、`\bpyarrow\b`、`\bfastparquet\b` → 0（文档字符串/注释中的依赖说明不计执行，但建议注释避免关键词以免误报）；无 TSP 标识/代码复制 |
| **N-4** | 声明/水印/P-064a/b 不夹带 | `core/validation.py`/`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py` 零 diff；`core/trials.py` 零 diff；`core/trial_ledger.py` 旧常量/字段/方法零改；`additional_info`/声明/水印/legacy JSONL 12 键零改；不修 U-P064a-1/O-P064a-3/O-P064b-1..5 |
| **N-5** | 改动面限定 | `git status --porcelain` 仅 `core/calibration.py`、`agents/calibration_adapter.py`、`core/trial_ledger.py`、`batch_backtest/engine.py`、`tests/test_p064c_calibration.py`、`tests/test_p064c_ensemble.py`、`docs/*`（CHANGELOG/CODE_WIKI/PROGRESS/DESIGN/IMPL/CHECKLIST）；无新目录/无 CLI/CI 文件 |
| **N-6** | 旧测试零改/新测试独立 | L1-L10 对应既有测试文件 `git diff` 空；`-k golden` 25 零重录；新测试仅 `tests/test_p064c_*.py` 两个文件、共 24 函数 |
| **N-7** | 标准化序列化/无 pickle | sidecar `np.load(..., allow_pickle=False)` 可读；新代码无 `allow_pickle=True` / `pickle` import / `eval`/`exec`；`NeffEstimate`/`NoRegretEnsembleResult.to_dict()` 通过 `json.dumps(..., allow_nan=False)` |
| **N-8** | 禁止空壳/占位实现 | 新模块无 `pass` 占位/TODO 主路径/`NotImplementedError` 公开函数；路线①③仅设计文档预留（§3.8，无代码符号）；所有公开函数均有真实逻辑与 T-1..T-24 覆盖；`core/calibration.py` 模块顶层无 `sklearn` 导入（仅 onc 懒加载） |

---

## 10. 观察项（O-1..O-8）

| # | 内容 | 处置 |
|---|---|---|
| **O-1** | M5 路线①（MCS）与③（SPA/StepM/winner's curse）仅 DESIGN §3.8 预留契约；本批不落码；路线③缺 benchmark 损失流；`arch`（NCSA）/R `MCS`（GPL-2）不可作零依赖核心 | 观察；触发条件：依赖裁决允许引入 `arch` 或用户要求自研 bootstrap、且 benchmark 损失流/输入 schema 经新批设计；`MCSInput/SPAInput` 字段为设计预留，不在代码中占位 |
| **O-2** | M8 本批仅 B-6a 文档/流程（SR 26-2 为流程锚点）；`PluginEntry.metadata` 无审核态、`StrategyMeta` 无 review 字段；无审核 sidecar | 观察；可机检需求出现时另开 B-6c（审计 sidecar；不改旧 registry/StrategyMeta，需过 ADR-0010 三问）；不引入 MLflow/TF |
| **O-3** | M6 维持 B-5a 延后；`HypothesisSpec.max_rounds=1` 仍拒多轮；外部 `confseq` alpha/C++ 构建、`onlineFDR`/`safestats` 为 R 包 | 观察；触发条件：自适应候选生成/多轮续投/连续监控立项时，先 B-5b 纯原语（alpha 预算）再评估 B-5c 改 `max_rounds` 并同步 P-064a 测试；本批零改 |
| **O-4** | `StrategyAllocatorPolicy` allowlist 排除 `thompson`（既有 `ThompsonSamplingAllocator.allocate` 使用全局 `np.random.normal`，`agents/strategy_allocator.py:567`）；未注入 rng | 观察；如后续需要 thompson，先在 agents 适配器/构造器层提供显式 rng（不修改旧类行为）并补可复现测试；未知 allocator_type 不静默回退 FTRL |
| **O-5** | ONC 风格估计器为**基聚类简化版**（无 S20 高层再聚类、`repeat` 固定默认 5、seed 默认 42、`q` 为选择分非显著性；弱结构下可能挑选不稳定；无结构时 k≥2）；Li-Ji 为 genomics/Šidák 口径；PR 为谱秩；三者均非 DSR 校准唯一真理 | 观察；结果必须记录 method/参数/seed；建议报告并列估计器范围（`compare_neff_estimators`）；不宣称聚类 partition 为结构证据；K 百级以上成本显著，后续可采样/异步但本批不承诺 |
| **O-6** | sidecar 仅在 `n_trials >= 1` 时写入（`n_trials==0` 无 `returns.npz`）；不支持变长日期/多 schema 版本迁移/自动裁剪；`SearchSummary` 不含 sidecar 路径字段 | 观察；调用方按 `ledger_dir / RETURNS_SIDECAR` 读取并处理 `FileNotFoundError`；未来 schema 变更须 `schema_version` 升级 + 新批设计；resume 未实现 |
| **O-7** | 声明/水印保持 B-7a（无 `n_eff`/method 声明键）；若未来 M4 公开 `n_eff` 或 M5 结论对外报告，需另开 B-7b 加法批并同步 L5/L6 精确集合测试、无 golden 重录 | 观察；本批文档如实披露局限；不改 `core/validation.py`/`TRIALS_METHOD`/`additional_info["trials"]` 7 键 |
| **O-8** | M5 路线②结果（权重序列/组合收益）不接 `NestedReport`/`ReleaseGate`/报告/CLI；`run_no_regret_ensemble` 不算引擎级撮合/成本/净值，不是可直接发布回测；U-P064c-10/11 已关闭（2026-12-17 用户指令，§15）；旧观察项保持 | 观察；如后续接入报告/门禁，须新设计明确语义（不冒充引擎回测）；U-P064c-10/11 已按设计约束落地并关闭（§15） |

---

## 11. 被拒绝方案汇总（R-1..R-8）与回退点

| # | 被拒绝方案 | 拒绝理由（摘要） | 若采纳的代价 |
|---|---|---|---|
| **R-1** | 给 `TrialsContext` 加 `n_eff` 字段或给 `evaluate_trials` 加 `n_eff` 分支/改 `TRIALS_METHOD` | 触 L1 精确集合/6 标量锁/判定表语义；`manifest.config` 膨胀；旧结果数值可能漂移 | 需改 L1 16 例 + 版本化/兼容层；破坏「旧路径零行为」 |
| **R-2** | 把 `n_eff`/method 直接写入 `additional_info["trials"]`/声明/水印 | L1 T-15 / L5/L6 精确集合锁；U-P064c-9 已裁 B-7a | 需同步改测试与报告；超本批裁决范围 |
| **R-3** | sidecar 用 parquet / CSV / JSONL 扩展行 | pyarrow/fastparquet 非核心依赖（Q3）；CSV/JSONL 体积 2.8×/4.8×（Q2）且扩展 ledger 行破 L7 键集 | 破坏可移植性/测试锁；存储与 I/O 成本上升 |
| **R-4** | 失败/无效/日期不一致 trial 补零、NaN 填充或取日期交集静默对齐 | 静默污染相关矩阵/DSR 输入，隐藏数据缺口，破坏可复现性 | 错误结论不可见；后续难以定位 |
| **R-5** | 估计器暗设默认（如固定 Li-Ji/ONC）或估计失败静默回退 `n_trials` | Q1/S21 证明 `N_eff` 口径可让 DSR 0.52→0.91，暗默认/回退制造虚假确定性；U-P064c-4 裁决禁止 | 研究结论不可审计；敏感性不披露 |
| **R-6** | `core/calibration.py` 直接 import `agents.strategy_allocator` 或把适配逻辑放 core | 分层方向破坏（core 不 import agents；`core/lifecycle.py:496` 约定；C2 未列 agents 是盲区） | 循环依赖风险/测试隔离差/未来重构代价 |
| **R-7** | 本批实现路线①/③（自研 bootstrap MCS/SPA/StepM）或加依赖 `arch`/R | 零新依赖红线；`arch`/R 包不在核心依赖（S18/S19）；缺 benchmark 损失流；bootstrap 正确性/成本未设计 | 范围失控、依赖破坏、无验收基准 |
| **R-8** | 本批改 `HypothesisSpec.max_rounds`、加 registry 审核态、动声明/水印，或顺手修旧观察项 | U-P064c-7/8/9 已裁延后/不动；P-064a/b 测试锁；范围边界 | 大量旧测试需改、跨层污染、违背裁决 |

**回退点（若 Step 4/5 发现不可接受问题）**：
- **RP-1** sidecar：`persist_returns` 默认 `False`；若 sidecar 实现/校验有缺陷，关闭该 opt-in 即回到基线（旧路径零影响）。
- **RP-2** `N_eff` 估计器：可只保留 `deflated_sharpe_ratio_effective` + 调用方显式 `n_eff`；估计器助手可独立回退（不影响旧 DSR）。
- **RP-3** M5 适配器：删除 `agents/calibration_adapter.py` 仍保留 core 协议/driver（调用方可自带 policy）；反向不可让 core 引 agents。
- **RP-4** 任一契约测试（L1-L10）失败即停止合并，按 `25c4ab2` 基线回退，不修改既有测试锁来「修绿」。

---

## 12. 状态与下一步

- **本文件**：Step 3 DESIGN 产出 + Step 4 反方复审完成（2026-12-16）；复审形态与结论见 §13。
- **下一步**：Step 5 IMPL（`docs/IMPL_p064c_*.md`；承接 §13 放行输入 + 全部 D/INV/接口/T/L/N/O 约束；Step 9 落码后回填实测门禁读数）。
- **本步回写范围**：新增本文件 + [RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md) / [补充调研](RESEARCH_p064c_step3_supplement.md) 状态与下游 + [PROGRESS §3.168 / §1.4](PROGRESS.md) + [RESEARCH_p064 §1.4/下游](RESEARCH_p064_selection_bias_mechanisms.md)；零代码/零测试改动/未提交。

---

## 13. Step 4 反方复审记录（2026-12-16 执行完毕）

> **复审形态**：独立 general-purpose **只读**子代理（同会话同基座 GLM-5.3-Flash，**非异构**，如实披露；独立性靠「未读作者探针 `%TEMP%\p064c_supplement\` / `p064c_step1\` / `p064c_step2\`」+「自写探针仅落 `%TEMP%\p064c_step4\`（`probe_step4.py` / `probe_out.txt`，仓内零写入）」+「独立读码 + 独立 collect 重放」保障）。复审清单 A-G（裁决承接 / E3 事实引用 / 可实现性 / 契约锁计数 / 范围守卫 / Step 4 专项 / 内部一致性）逐项执行。
> **结论**：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3）**；4 P3 当轮全落回（见 §13.2）→ **放行 Step 5 IMPL**。

### 13.1 复审确认要点（A-G 全 ✅，E 项 P3-3 修后 ✅）

- **A 裁决承接**：U-P064c-1..9 逐项忠实落地；U-P064c-10/11 保持「未裁决/设计约束承接」表述，未被错误宣告关闭（**历史 Step 4 复审记录；U-P064c-10/11 后续于 2026-12-17 由用户指令关闭，见 §15**）。
- **B E3 事实引用**：逐一核读命中（`engine.py:440/444-449/497-498/499/512/539`；`strategy_allocator.py:567/788/806-839`（`:824` dot 在 evaluator.update 后/allocate 前）；`trial_ledger.py:127-134` ddof=0；`trials.py:185-196` DSR；`lifecycle.py:496` docstring；`pyproject.toml` C2 未列 agents；agents 恰 14 个 `.py`；核心依赖无 arch/pyarrow/fastparquet、pyarrow 仅 streamlit 传递）。
- **C 可实现性（探针 7 组全过）**：P1 npz（句柄写不追加 `.npz`、5 键 roundtrip `allow_pickle=False` 逐位、object dtype 被拒）；P2 `SearchOptions` 末尾字段位置参 3/5/7 参映射不变 + `persist_returns="yes"` ValueError；P3 INV-3 等价性逐位（n=5/10.0/5.5 × rf=0/0.03/252；短样本/常数双双 NaN）；P4 谱夹具 λ=[3.7,0.1,0.1,0.1]/Li-Ji=2.0/PR=16/13.72 精确恢复（DCT-II 正交基构造）；P5 `KMeans(n_init=1, random_state=int)` 合法且 `2**32-2` 不越上限、两块夹具 k=2 可达（seed 敏感性见 P3-1）；P6 适配器对拍 hedge/ftrl/ucb/mean_variance 与 manager `portfolio_returns` **逐位相等**；P7 `setflags(write=False)` 写入被拒。engine 插入点（`:498` 与 `:499` 之间）失败语义自洽（finalize 在 `:539`、jsonl 循环内已留、`TrialLedger:222-227` 重复检查拒下次同 search_id）。
- **D 契约锁与计数**：L1-L10 实测 collect 16/11/29/6/4/10/16/9(+golden 25)/6/39 全一致；2038=2014+24、2037+1、mypy 178=176+2、black 384=380+4 自洽。
- **E 范围守卫**：机械可执行；N-3 `arch` 词边界修正后无误报（P3-3）。
- **F Step 4 专项**：Q1/Q2/Q3/S18-S30 引用无扭曲；T4 未验证线索仅作**拒绝理由**（D-5②）非依据；D-1..D-14 被拒替代均 ≥2 且含理由+代价；§3.6/O-8 明确「M5 权重序列不冒充回测净值、不接 NestedReport/ReleaseGate」。
- **G 内部一致性**：接口恰 18 项；§8.2 裁决表与 §1.3 承接表一致；§3.4 schema 与 T-10/T-11 对齐；目标终态数字三处一致。

### 13.2 P3 问题与落回（4/4 当轮全修）

| 编号 | 级别 | 复审证据 | 落回位置（本文件） |
|---|---|---|---|
| **P3-1** | P3 | T-5 原文「预期 2.0」硬断言；探针实测两块夹具 seed=0/20261216→k=2、**seed=42→k=4**（seed 敏感性） | T-5 改「预期值按固定夹具+固定 seed 在 Step 9 实测校准后锁定，不作跨 seed 硬断言」（呼应 O-5） |
| **P3-2** | P3 | §2 依赖行「scipy 仅 eigvalsh/cdist」——`eigvalsh` 属 `numpy.linalg`（scipy 无此名） | §2 改「scipy 仅 `spatial.distance.cdist`（onc）；特征值用 `numpy.linalg.eigvalsh`，不经 scipy」 |
| **P3-3** | P3 | N-3 词表 `arch` 无词边界——子串匹配下 `search_id` 含 "arch" 必误报 | N-3 词表统一加 `\b` 词边界并注明防误报 |
| **P3-4** | P3 | T-3「精确期望 2.0」——浮点上 `1.7+3*0.1=2.0000000000000004` 量级，严格相等不可行（探针实测 2.0000000000000013） | T-3 改「pytest.approx 容差内精确」并注浮点量级 |

### 13.3 未验证项与诚实披露（复审者如实声明）

- 全量 pytest / mypy / black / lint-imports / `uv lock --check` 未重放（纯文档步；复审仅复现 collect **2014** 与 golden **25**，均一致）。
- engine 集成（T-12/13/14）的 `run_param_grid` 真实跑通性未运行（需落码后可测）；新模块行数预估（430/90/520/330）与「collect 精确 +24」仅做结构与计数层验证。
- supplement Q3 的 pandas 3.0.3 pyarrow-extras 运行时断言未独立重放（静态核对 pyproject/uv.lock）；import-linter 对新 `agents/calibration_adapter.py` 的实际行为按既有 agents 同构推定，未运行 lint-imports。

---

## 14. Step 10 契约回写（2026-12-16；独立审查验收落回）

> 审查形态 / 结论 / 取证矩阵见 [CHECKLIST §12](CHECKLIST_p064c_calibration_deepening.md)；本节只记录**契约文本变更**（实现侧回写见 IMPL §13）。独立只读子代理 ADD 审计结论 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**。

| 编号 | 级别 | 审计发现（独立取证） | 契约回写位置 | 处置 |
|---|---|---|---|---|
| **P2-1** | P2 | 非日期索引被 pandas 静默解释为 1970 epoch ns（与本文件原「非日期索引 → 报错」自相矛盾） | §3.1 `dates` 校验 | 语义消歧：数值/布尔索引（含 `pd.Series` 默认 `RangeIndex` 与 `object` 容器内数值/布尔元素，后者 2026-12-17 复核补漏）一律 `CalibrationError`；`DatetimeIndex`/`datetime64`/日期字符串仍接受 |
| **P2-2** | P2 | `li_ji` 在（近似）整数特征值处阶跃，退化输入 `n_eff` 被静默放大近 1（实测 T=20/60 全同 → `1.9999999999999998`） | §3.2 `li_ji` | 新增特征值取整吸附（`_EIGENVALUE_SNAP_TOL = 1e-9`，`Σf` 单调不增、还原精确公式值；公式不变）；**方向表述订正（2026-12-17 复核）**：此前「恒保守方向」有误——`n_eff` 越大 DSR 越低，原噪声放大是过度惩罚 DSR，吸附是还原精确值而非保守化 |
| **P3-1** | P3 | 读侧不强制存储 dtype（`int32`/`datetime64[s]`/`float32` 被静默接受） | §3.4 读侧 | 存储 dtype 强制（`int64` / `datetime64[ns]` / `float64`） |
| **P3-2** | P3 | bool 混入 / object 含 bool 被静默转数值 | §3.1 `values` | 逐元素拒绝 bool（纯 bool 数组、混装 object、嵌套 list 均拒） |
| **P3-3** | P3 | 结果对象内部可变（冻结承诺不可达） | §3.6 | 文档化为「输入隔离 + 调用方不得改写结果」（pandas 3.0 CoW 下底层只读标记不阻止写入，探针实测） |
| **P3-4** | P3 | 适配器向 manager 传 JSON 归一后 kwargs（`tuple`→`list`） | §3.7 | manager 收**原始 kwargs 深拷贝**；归一副本仅用于对外 `parameters` |
| **P3-5** | P3 | 设计独有约束缺测试 | §3.2 / §3.4 | 已补 T-3 / T-5 / T-10 / T-11；`participation_ratio` 分母非正与「组合收益非有限」如实披露为**不可达防御分支**（不强行造测试） |
| **P3-6..P3-8** | P3 | 恒真/构造性断言、文档 skip 归因错误、规模预估偏差 | §2 规模注记；CHECKLIST §10 / §12 | 断言保留为不变式文档化；skip 归因改正为 `tests/test_p055_runtime.py`；规模实测回写 |

- **2026-12-17 复核补丁（CHECKLIST §12.7）**：R-1 方向表述订正——`_snap_eigenvalues` 使 `Σf` 单调不增、还原精确公式值（非保守化；`n_eff` 越大 DSR 越低，原噪声放大属过度惩罚 DSR）；R-2 P2-1 残余补拒——`object` 容器内数值/布尔索引一律 `CalibrationError`。
- **未变更**：D-1..D-14 / INV-1..INV-12 / 接口 18 项 / T-1..T-24 编号与语义 / L1..L10 契约锁 / R-1..R-8 / N-1..N-8 / O-1..O-8；U-P064c-10/11 已关闭（2026-12-17 用户指令，见 §15）。
- 本节为契约文本回写：**零新增决策、零新增门禁、零范围扩张、零新依赖**。

---

## 15. U-P064c-10/11 关闭（2026-12-17，用户指令「提交并关闭 U-P064c-10/11」）

> 关闭记录与终态证据见 [RESEARCH_p064c §8.3](RESEARCH_p064c_calibration_deepening.md) / [CHECKLIST §12.8](CHECKLIST_p064c_calibration_deepening.md)；本节为设计侧收口。

| # | 关闭状态 | 设计约束承接情况（终态） |
|---|---|---|
| **U-P064c-10** | **已关闭（2026-12-17）** | 零新依赖（`pyproject.toml`/`uv.lock`/`.github/` 零 diff）；成本已披露（§3.2 Q1/Q2）；新测试独立 2 文件 24 例 + 低规模合成夹具；门禁终态 collect **2038** / 全量 **2037 passed + 1 skipped** / mypy **178·0**（无 numba 基线口径）/ black **384** / lint **3 kept** / lock exit 0 / 覆盖 **94%·100%** / golden **25** 零重录（CHECKLIST §10.1/§12.7） |
| **U-P064c-11** | **已关闭（2026-12-17）** | 不改 P-064a/b 既有契约（`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py`/`core/trials.py` 等零 diff；`NestedReport`/`ReleaseGate`/`ConfirmationLedger`/`HypothesisSpec` 零改）；M4 sidecar 从 `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；M5 共享 `read_trial_returns`/直接矩阵；旧观察项 U-P064a-1/O-P064a-3/O-P064b-1..5 保持原状态 |

- **最终状态**：D-1..D-14 / INV-1..INV-12 / 接口 18 项 / T-1..T-24 / L1..L10 / N-1..N-8 / O-1..O-8 不变；U-P064c-1..11 全部闭合；**已提交并推送 origin/master（提交 8951e12，0097f7a..8951e12；2026-12-17 用户授权）**；O-1..O-8 已在 PROGRESS §1.4 建行（O-P064c-1..8，见 PROGRESS §3.169）。
