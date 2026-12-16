# DESIGN — P-064b：嵌套 walk-forward 增量（purge/embargo + 三类证据行 + 稳健分 + 五项发布门槛）（Step 3）

> **批次**：P-064b（P-064 三批拆分之第二批；U-1 用户裁决 2026-12-16 = B1c）
> **日期**：2026-12-16
> **状态**：**Step 3-4 完成**（2026-12-16），放行 Step 5。**Step 4 反方复审 PASS-WITH-COMMENTS（0 P1 / 6 P2 / 8 P3 全落回，见 §12）**。D-1..D-14 / INV-1..INV-12 / T-1..T-20 / L1..L10 / R-1..R-8 / N-1..N-8 / O-1..O-5 定稿；承接 Step 2 复审输入与 RESEARCH_p064b §11 放行清单。**下游已完成**：IMPL Step 6 复验 PASS → Step 9 落码 20 passed/终态门禁 collect 2014 · 全量 2013+1 skipped · mypy 176·0 · black 380 · lint 3 kept · lock 0 · golden 25 · 新模块覆盖 98% → CHECKLIST Step 7-10 完成；Step 10 独立审计 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3 全落回）**；DV-3 修正见 §3.5/§7（尾部至多 1 条末日重复快照）；**已提交 `0097f7a` 并推送 `origin/master`（`eefb781..0097f7a`，2026-12-16 用户授权）**；工作区干净。
> **上游**：[RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)（Step 1-2 **PASS-WITH-COMMENTS** 0 P1 / 0 P2 / 4 P3 全落回，§11）；[RESEARCH_p064](RESEARCH_p064_selection_bias_mechanisms.md)（§1.4 子批边界 / §7 B2-B5 / §8 U-2..U-4,U-11,U-12）；[DESIGN_p064a §9](DESIGN_p064a_selection_bias_fixed_n.md)（U-P064a-1 接口衔接）
> **下游**：[IMPL_p064b](IMPL_p064b_nested_walk_forward.md)（Step 5-10 完成）→ [CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)（Step 7-10 完成；Step 10 审计 PASS-WITH-COMMENTS 0 P1/0 P2/5 P3 全落回）
> **基线**：`eefb781`（feat(p064a) 后干净树，2026-12-16）；collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175 files 0** / black **377 unchanged** / lint **3 kept** / `uv lock --check` exit 0 / golden **25**
> **档案位**：T1（Layer-1：新 `core/nested_walk_forward.py` + `core/oos.py` 加法 `run_engine_with_trades` + 新测试 2 文件）
> **目标终态**：collect **2014**（+20）；全量 **2013 passed + 1 skipped**；mypy **176 files 0**；black **380 unchanged**（377+3 新 `.py`）；lint **3 kept**；lock exit 0；本批 **20/20**；T-R 全绿；golden **25** 零重录。
> **契约**：SPEC_PROCESS L133（每个关键决策写被拒绝替代方案 + 拒绝理由 + 代价）｜F1-F5｜**许可红线**：TSP Tivelo 为 PolyForm Noncommercial 1.0.0 → 只学设计思想不复制代码；TSP 数字（purge 30 / 稳健权重 0.6-0.4 / 五门槛）仅 **T3 参考**（K-7），全部参数化。

---

## 1. 范围与设计输入

### 1.1 本批范围（P-064b）

- 新 `core/nested_walk_forward.py`：
  - `PurgedWalkForwardSplitter` + `PurgedWalkForwardWindow`（rolling、真实交易日历切片、purge_gap + embargo、折间无重叠、尾部显式状态）；
  - `EvidenceKind` / `FoldEvidence` / `NestedReport` / `robust_score`（三类证据行、稳健分、缺失 `null`）；
  - `run_nested_walk_forward`（内/外层嵌套编排、inner 选择、outer 仅一次、`selected`/`cross`/`benchmark`、跳过原因）；
  - `BacktestFoldEvaluator`（复用 `BacktestAdapter` + `run_engine_with_trades` 的默认候选评估器）；
  - `ReleaseGateInput` / `ReleaseGateCriteria` / `ReleaseDecision` / `evaluate_release_gate`（五项发布门槛、纯函数、参数化）。
- `core/oos.py` **加法式**：新增 `run_engine_with_trades`；旧 `run_engine` 委托共享内部执行，返回类型/行为/签名逐字不变；`evaluate_strategy` 零改。
- 新测试 2 文件 20 例（`tests/test_p064b_nested_walk_forward.py` + `tests/test_p064b_release_gate.py`）。
- 文档：IMPL / CHECKLIST / CHANGELOG / CODE_WIKI / PROGRESS（Step 5-10）。

### 1.2 明确不在范围

- **P-064c**：M4 `N_eff` / M5 MCS·SPA / M6 anytime-valid / M8 组织门禁；PBO/CSCV；DSR 重写；逐 trial 收益序列落盘（O-P062-5）。
- **P-064a 重开**：`core/selection.py` 零改；`core/negative_control.py` 零改；`M1/M2/M3/M7` 行为零改。
- **既有核心行为零改**：`core/walk_forward.py`、`core/walk_forward_engine.py`、`core/lifecycle.py`、`core/validation.py`、`core/trials.py`、`core/engine_v2.py`、`core/lookahead.py`、`core/metrics.py`、`core/strategy.py`、`core/trial_ledger.py`、`core/selection.py`、`core/negative_control.py`、`batch_backtest/` 零 diff；`core/oos.py` 仅加法 `run_engine_with_trades` + 内部委托（旧 `run_engine`/`evaluate_strategy`/`to_evidence` 行为不变）。**B-1a 执行器落点保留；`core/oos.py` 加法出口属 D-9 例外（旧 API 行为零改）**。
- **声明层/水印**（U-P064b-8，B-7a）：不改 `core/validation.py`；`out_of_sample.used_in_this_run` 保持 False，在 DESIGN §10 O-5 登记。
- **P-064a M2 接线**（U-P064a-1，D-14）：本批**不**接 `ConfirmationLedger.consume`；理由 = nested outer test 属研究内层重采样，不是 unseen 确认集评估；U-P064a-1 继续 pending，触发条件收窄为「首个确认集/holdout 评估入口」。
- **不支持的 splitter 语义**：新 splitter v1 仅 `rolling`；`expanding` 传参显式拒绝（旧 `WalkForwardSplitter` 保持原 expanding 语义不变，零改）；后续如需 expanding 另议。
- **TSP 代码/许可红线**：零 TSP 代码复制；TSP 特有默认数字不照抄为不可变常量（D-11）。
- 其他挂起项：P-046d、U-VR-4、U-UI-2..4、P-060c + G-P060-13、O-OA13-1..6、O-P062-1..4 / 6..9、U-TSP-2/3、U-P051b-12..14。

### 1.3 承接 Step 2 放行输入

1. 倾向方案 B-1a（新模块）/ B-2a（新 splitter）/ B-3a（通用候选协议）/ B-4a（证据模型 + robust_score）/ B-5a（独立 ReleaseGate）/ B-6a（skipped + null）/ B-7a（不改声明层）/ B-9a（参数化、T3 仅参考）；B-8（U-P064a-1 接线）在 D-10 显式裁决为延后。
2. U-P064b-1..11 全部裁决：见 §4 决策表（D-1..D-14）。
3. 契约锁 L1-L10 零改；新类型独立命名 + 独立测试；基线记账 1994 / 175·0 / 377 / golden 25。
4. R-1..R-4 已在 RESEARCH_p064b §11 落回；DESIGN 不再保留旧编号矛盾。

---

## 2. 架构与模块拓扑

```
core/nested_walk_forward.py (新, 唯一新模块)
├── NestedWalkForwardError(ValueError)
├── PurgedWalkForwardWindow / PurgedWalkForwardSplitter
├── EvidenceKind / FoldEvidence / FoldSkip
├── robust_score(values, weights)
├── NestedReport（evidences / aggregate / robust_score / total_trades / skipped_folds）
├── ReleaseGateInput / ReleaseGateCriteria / ReleaseDecision / evaluate_release_gate
├── FoldEvaluation / run_nested_walk_forward(...)
└── BacktestFoldEvaluator（默认评估器；复用 core.oos.run_engine_with_trades）

core/oos.py（加法式）
└── run_engine_with_trades(dm, weights, *, initial_capital=...) -> (pd.Series, pd.DataFrame)
    └── 与 run_engine 共享内部执行（旧签名/行为/返回逐字不变）

依赖方向（单向，无环）：
nested_walk_forward → core.oos（run_engine_with_trades）
                    → core.metrics（MetricsResult / compute_metrics）
                    → core.strategy（BacktestAdapter / Strategy）[仅 BacktestFoldEvaluator]
                    → core.interfaces（IDataManager，TYPE_CHECKING）
                    → stdlib + numpy + pandas
不 import：batch_backtest / core.lifecycle / core.validation / core.trials / core.engine_v2（直接）/ core.selection
```

- `core/oos.py` 原有公开 API（`OOSReport` 9 字段 / `WindowOutcome` / `run_engine` / `evaluate_strategy` / `to_evidence`）零改；`run_engine_with_trades` 为加法出口，供需要交易统计的调用方（P-064b 默认评估器）使用。
- `core/walk_forward.py` 的 `WalkForwardSplitter` 保持旧语义及 6 例回归；新 splitter 独立，不复用旧类的 `freq="B"` 日期重建。
- `NestedReport` 为唯一聚合形态；不修改 `StageEvidence` / `ReadinessCriteria` / `evaluate_gate`（L3），`ReleaseGate` 与 lifecycle gate 并存（文档说明：lifecycle 管阶段流转，ReleaseGate 管发布五项门槛）。

---

## 3. 详细设计

### 3.1 切分：`PurgedWalkForwardSplitter`

**数据类** `PurgedWalkForwardWindow`（frozen）：
- 字段：`window_index: int`、`train_start: pd.Timestamp`、`train_end: pd.Timestamp`、`test_start: pd.Timestamp`、`test_end: pd.Timestamp`、`train_dates: pd.DatetimeIndex`、`test_dates: pd.DatetimeIndex`。
- `train_dates`/`test_dates` 是**输入 `dates` 的实际切片**（不是 `freq="B"` 重建）；保留 `train_start/train_end/test_start/test_end` 便于报告与断言。
- 可选 `to_dict()`（日期 ISO 字符串）用于证据序列化；不要求 JSON 往返（`NestedReport` 用字符串起止）。

**类** `PurgedWalkForwardSplitter`：
- 构造签名：
```python
PurgedWalkForwardSplitter(
    dates: pd.DatetimeIndex,
    train_size: int = 252,
    test_size: int = 63,
    purge_gap: int = 5,
    embargo: int = 5,
    step_size: int | None = None,
    method: str = "rolling",
)
```
- **默认值（仓内裁决）**：`train_size=252` / `test_size=63` / `purge_gap=5` 沿用旧 `WalkForwardSplitter` 默认；`embargo=5` 为仓内经验默认（与 `purge_gap` 对称，非 TSP T3 的 30 日；T3 30 不采纳为不可变默认，D-11）。
- **校验**（失败 → `NestedWalkForwardError`，`ValueError` 子类）：
  - `dates` 转 `pd.DatetimeIndex`；必须单调递增且无重复（空日历允许，返回 0 窗）；
  - `train_size` / `test_size` 为正整数（拒绝 bool / 非 int）；`purge_gap >= 0`、`embargo >= 0` 整数；`step_size` 若给必须为正整数；
  - `method` 仅接受 `"rolling"`（`"expanding"` / 其他 → 报错「P-064b 新 splitter 仅支持 rolling」）。
- **几何（索引步，基于传入交易日历）**：
  - 令 `min_step = train_size + purge_gap + test_size + embargo`；`step = step_size or min_step`；若 `step < min_step` → 报错（防折间 train 与前一折 test/embargo 重叠；拒绝旧默认 `step=test_size` 导致的重叠）。
  - 循环：`train_start_idx = current_idx`；`train_end_idx = train_start_idx + train_size - 1`；`test_start_idx = train_end_idx + 1 + purge_gap`；`test_end_idx = test_start_idx + test_size - 1`；`test_end_idx >= n_dates` 即停止；否则构造窗口（train/test 日期直接切片 `dates[train_start_idx:train_end_idx+1]` / `dates[test_start_idx:test_end_idx+1]`），`current_idx += step`。
  - 不变式：对任意 i，`window[i].test_dates` 与 `window[j].train_dates`（j>i）不相交；`window[i].test_dates` 与 `window[j].test_dates` 不相交；`next.train_start_idx >= prev.test_end_idx + 1 + embargo`（由 `step >= min_step` 保证）；同窗内 `test_start_idx - train_end_idx - 1 = purge_gap`。
- **尾部显式状态**（G-2/G-14）：
  - `split() -> Iterator[PurgedWalkForwardWindow]`；`windows() -> tuple[...]` 便捷（可选）；`get_n_splits() -> int`；`get_window(index)`（越界 `IndexError`）。
  - `skipped_tail_count` property：最后一窗 `test_end` **之后**（索引 `> last_test_end_idx`）未覆盖的日历点数（0 窗时为 `len(dates)`；**包含**末折 test 后的 embargo 余量，因其后已无后续折可训练/测试，统一计为尾部未使用）。
  - `tail_skip_reason` property：0 窗且 `len(dates)>0` → `"insufficient_dates"`；有窗且 `skipped_tail_count>0` → `"tail_too_short"`；其余（`skipped_tail_count==0` 或空日历）→ `""`。
  - 精确示例（train=60,test=20,purge=5,embargo=5，min_step=90）：`n=84` → 0 窗，`tail=84`，`"insufficient_dates"`；`n=85`（=60+5+20，刚好到 test_end）→ 1 窗，`tail=0`，`""`；`n=90` → 1 窗，`tail=5`，`"tail_too_short"`。
  - 尾部日期**不**被静默忽略：splitter 属性可读；`NestedReport.skipped_folds` 汇总折级/全局跳过；`run_nested_walk_forward` 在 outer 无窗口时把 `"insufficient_outer_windows"` 记入 `global_skips` 并出现在 `skipped_folds`。

### 3.2 证据模型与稳健分

**枚举** `EvidenceKind(str, Enum)`：`SELECTED = "selected"`、`CROSS = "cross"`、`BENCHMARK = "benchmark"`。

**`FoldEvidence`**（frozen dataclass）：
```python
FoldEvidence(
    kind: EvidenceKind,
    fold_index: int,
    candidate_id: str,
    metrics: Optional[MetricsResult] = None,
    trades: Optional[int] = None,
    skipped_reason: str = "",
    test_start: str = "",
    test_end: str = "",
)
```
- 校验：`kind` 可转 `EvidenceKind`；`fold_index` 非负 int；`candidate_id` str（`metrics` 非 None 时必须非空；跳过且未选出时允许 `""`）；`metrics` 为 None 或 `MetricsResult`；`skipped_reason` str；`test_start`/`test_end` str；**跨字段约束**：`(metrics is None) == (skipped_reason != "")`，且 `metrics is None` 时 `trades` 必须为 `None`；`trades` 若给须非负 int（拒绝 bool）。
- `to_dict()`：固定 8 键 `kind/fold_index/candidate_id/metrics/trades/skipped_reason/test_start/test_end`；`metrics` 为 None 时保持 `None`（**不是 0**），否则先经 `_metrics_finite` 校验（任一字段非有限 → `NestedWalkForwardError`，fail loud）再 `asdict(metrics)`（8 个既有字段）。
- `__post_init__` 中 `kind` 归一必须用 `object.__setattr__(self, "kind", EvidenceKind(self.kind))`（frozen dataclass 普通赋值抛 `FrozenInstanceError`）；`(ValueError, TypeError)` 包装为 `NestedWalkForwardError`。

**`FoldSkip`**（frozen dataclass）：`fold_index: Optional[int]`、`reason: str`（非空）；用于外层 fold 无法进入选择/评估的全局跳过（含 `fold_index=None` 的 `insufficient_outer_windows`）；`to_dict()` 返回 `{"fold_index": ..., "reason": ...}`。

**`robust_score(values, *, weights=(0.6, 0.4)) -> Optional[float]`**：
- `values`：可迭代有限实数（**越高越好**方向；回撤等反向指标由调用方取负后传入）；非有限（NaN/inf）→ `NestedWalkForwardError`；空 → `None`。
- `weights`：长度 2 的 `(w_median, w_worst)`；均有限、非负、`abs(sum-1) <= 1e-9`；否则 `NestedWalkForwardError`。
- 公式：`w_median * median(values) + w_worst * min(values)`（中位数用 `statistics.median` 口径：奇数取中项、偶数取中间两数均值；worst = 最小值；返回 float）。
- 默认 `(0.6, 0.4)` 为候选默认（T3/协议参数，参数化可覆盖；D-11）。

**`NestedReport`**（frozen dataclass）：
```python
NestedReport(
    evidences: tuple[FoldEvidence, ...],
    aggregate: Optional[MetricsResult],
    robust_score: Optional[float],
    robust_weights: tuple[float, float],
    total_trades: Optional[int],
    global_skips: tuple[FoldSkip, ...] = (),
)
```
> 字段语义：`evidences` 为唯一证据事实源；`aggregate`/`robust_score`/`total_trades` 为 **orchestrator 计算出的快照字段**（`NestedReport` 不承诺从 `evidences` 自动重算；直接构造须由调用方提供一致值）；`global_skips` 仅收全局跳过（如 outer 无窗口的 `FoldSkip(None, "insufficient_outer_windows")`）；折级跳过由 selected 跳过行表达。模块函数 `robust_score(...)` 与实例字段 `robust_score` 分属模块/实例命名空间（无冲突，文档注记）。
- 生成规则（`run_nested_walk_forward`，§3.3）：
  - **selected**：每个 outer fold 恰一行（`kind=SELECTED`，`fold_index=j`）；有有效 outer 测试指标时 `candidate_id=winner`、`metrics`/`trades` 为计算值、`skipped_reason=""`；跳过时 `metrics=None`、`trades=None`、`skipped_reason` 非空（未选出候选时 `candidate_id=""`）。
  - **cross**：对每个 outer fold j，对其他 fold 的胜出候选（`winners[i]`，i≠j，去重、按候选声明顺序；排除与 `winners[j]` 相同的候选——其已由 selected 行覆盖）在 fold j 的 outer test 上补评一行（`kind=CROSS`，`fold_index=j`，`candidate_id=该胜出候选`）；跳过时同样 `metrics=None` + 原因；**不参与** inner 选择、valid_folds、aggregate、robust_score、total_trades、ReleaseGate。
  - **benchmark**：提供 `benchmark_id` 时，每个 outer fold 独立评估一行（`kind=BENCHMARK`，`candidate_id=benchmark_id`）；不占候选名额，不参与选择/valid_folds/aggregate/robust_score/total_trades/ReleaseGate。
- 派生属性（均由 `evidences` 计算，不单独存储）：
  - `selected_evidences`：`kind == SELECTED` 按 `fold_index` 排序；
  - `valid_folds`：selected 中 `metrics is not None` 的折数（有效折）；
  - `positive_folds`：selected 有效折中 `metrics.total_return > 0` 的折数（不是 sharpe>0；口径在测试中显式分离）；
  - `positive_fold_ratio`：`positive_folds / valid_folds`，`valid_folds == 0` 时为 `None`；
  - `skipped_folds`：selected 跳过行映射为 `FoldSkip(fold_index, skipped_reason)`（按 fold 升序）+ `global_skips`（单真相：不额外存储折级 FoldSkip 字段）。
- 快照字段（由 orchestrator 计算填充，直接构造时须传入一致值）：
  - `aggregate`：selected 有效折的 `pv` 段按 `fold_index` 顺序用 `_chain_segments` 同口径拼接（锚点 1.0、跳过各段首点，段首归一后连乘；与 `core.oos._chain_segments` 一致）后 `compute_metrics`；结果经有限性校验（非有限 → `NestedWalkForwardError` 或 orchestrator 记 invalid；正常路径必有限）；无有效段或拼接长度 <2 → `None`（不伪造 0）；
  - `robust_score`：selected 有效折的 `metrics.sharpe_ratio` 序列经 `robust_score(..., weights=robust_weights)`；无有效折 → `None`；
  - `total_trades`：selected 有效折 `trades` 全部非 None 时为求和；无有效折或任一 trades 为 None → `None`（fail-closed，不写 0）；
  - `evaluate_release_gate(criteria=None) -> ReleaseDecision`：用 `ReleaseGateInput(valid_folds, positive_folds, aggregate.sharpe_ratio if aggregate else None, aggregate.max_drawdown if aggregate else None, total_trades)` 调用 `evaluate_release_gate`。
- `to_dict()`：JSON 安全（`evidences` 列表、`aggregate` 字典或 `None`、`robust_score` float/None、`robust_weights` 列表、`total_trades` int/None、`skipped_folds` 列表、派生 valid/positive/ratio）；序列化前校验 `aggregate` 各字段与 `robust_score` 均为有限数，否则抛 `NestedWalkForwardError`（fail loud，不输出 NaN）；测试用 `json.dumps(..., allow_nan=False)` 校验。

### 3.3 嵌套编排：`run_nested_walk_forward`

**类型**：
```python
@dataclass(frozen=True)
class FoldEvaluation:
    pv: Optional[pd.Series] = None       # 该折测试/验证窗的组合价值段（evaluator 负责切片）
    trades: Optional[int] = None        # 该折交易笔数；None = 未知（不伪造 0）
    skipped_reason: str = ""            # 非空 = 跳过原因
```
- 校验：`pv` 为 `None` 或 `pd.Series`（非 Series → `NestedWalkForwardError`）；`trades` 为 `None` 或非负 int（拒绝 bool）；`skipped_reason` 为 str。

def run_nested_walk_forward(
    candidates: Sequence[str],
    *,
    outer_splitter: PurgedWalkForwardSplitter,
    inner_splitter_factory: Callable[[pd.DatetimeIndex], PurgedWalkForwardSplitter],
    evaluate: Callable[[str, PurgedWalkForwardWindow], FoldEvaluation],
    benchmark_id: Optional[str] = None,
    selector: str = "sharpe_ratio",
    robust_weights: tuple[float, float] = (0.6, 0.4),
) -> NestedReport:
```
- 参数校验：`candidates` 非空、每项非空 str、无重复；`benchmark_id` 若给须非空 str 且不在 `candidates` 中（独立对照，不占名额）；`selector ∈ {"sharpe_ratio", "total_return"}`；`robust_weights` 走 `robust_score` 校验；`outer_splitter` 须为 `PurgedWalkForwardSplitter`；`inner_splitter_factory` 可调用；`evaluate` 可调用。失败 → `NestedWalkForwardError`。
- **外层循环**（`outer_windows = list(outer_splitter.split())`）：
  - 若无 outer 窗：返回 `NestedReport(evidences=(), aggregate=None, robust_score=None, robust_weights=..., total_trades=None, global_skips=(FoldSkip(None, "insufficient_outer_windows"),))`（不抛异常；调用方按 fail-closed 处理）。
  - 对每个 `outer_window` j（按 `window_index` 升序）：
    1. `inner_dates = outer_window.train_dates`；`inner_windows = list(inner_splitter_factory(inner_dates).split())`；若 factory 返回非 `PurgedWalkForwardSplitter` → `NestedWalkForwardError`；校验每个 inner 窗 `train_dates`/`test_dates` 均 ⊆ `outer_window.train_dates`（不可见 outer test / 未来）否则 `NestedWalkForwardError`（防工厂误用）。
    2. 若 `inner_windows` 为空：append selected 跳过行（`candidate_id=""`、`metrics=None`、`trades=None`、`skipped_reason="insufficient_inner_windows"`、test 起止字符串）；continue（不调用 `evaluate`）。
    3. 对每个候选 c（按声明顺序）：
       - 对每个 inner window k（内层验证折）：取得缓存评估 `ev = _eval_cached(c, ("inner", c, j, k, str(iw.test_start), str(iw.test_end)), iw)`（键必含 candidate_id，防跨候选串用）；解释为 `_interpret(ev)` → `(metrics, trades, skipped_reason)`：
         - `ev.skipped_reason` 非空 → `metrics=None, trades=None`（跳过保留原因）；
         - 否则 `ev.pv` 为 None 或 len<2 → `metrics=None, trades=None, reason="window_too_short"`；
         - `ev.pv` 非 Series（非 None）→ `NestedWalkForwardError`（协议错误，不记 skipped）；
         - 否则 `compute_metrics(ev.pv.to_numpy(dtype=float))`；结果任一字段非有限 → `metrics=None, trades=None, reason="invalid_metrics"`（fail-closed）；
         - 有效时 `metrics=结果`、`trades=ev.trades`（可 None）、`skipped_reason=""`（满足 FoldEvidence 跨字段约束）。
       - 候选内层得分 = 有效 inner 验证折的 `getattr(metrics, selector)` 的算术平均（仅有限值）；无有效折 → 不参与选择。
    4. 选择：在有效候选里取最高分；**平分按 `candidates` 声明顺序**取先者；若全部候选无有效 inner 指标 → selected 跳过行（reason `"no_valid_candidate"`、`candidate_id=""`、`metrics=None`、`trades=None`）；continue。
    5. 记录 `winners[j] = winner`（即使 outer 测试后来被跳过，cross 仍按 inner 胜出者处理）；取得缓存评估 `_eval_cached(winner, ("outer", winner, j), outer_window)`；`_interpret` 得 `(metrics, trades, skipped_reason)`；append selected evidence（`kind=SELECTED`, `fold_index=j`, `candidate_id=winner`, `metrics`, `trades`, `skipped_reason`, test_start/end 字符串）；若 metrics 非 None 则记录该折 pv 段用于 aggregate（跳过不再额外写 FoldSkip，`skipped_folds` 由 selected 跳过行派生）。
- **cross 补评**（外层循环后）：
  - 对每个 outer fold j：计算 `other_winners = [c for c in candidates if c in {winners[i] for i in winners if i != j}]`（去重 + 候选声明顺序）；对每个 c，若 `c == winners.get(j)` 跳过（已在 selected 行）；否则取 `_eval_cached(c, ("outer", c, j), outer_window_j)` → `_interpret` → append `FoldEvidence(kind=CROSS, fold_index=j, candidate_id=c, ...)`（跳过时保留原因与 `metrics=None`）。
  - 单个 outer fold 时无 `other_winners`，无 cross 行。
- **benchmark**（若 `benchmark_id`）：对每个 outer fold j 取 `_eval_cached(benchmark_id, ("outer", benchmark_id, j), outer_window_j)` → `_interpret` → append `FoldEvidence(kind=BENCHMARK, fold_index=j, candidate_id=benchmark_id, ...)`（跳过时原因保留；不影响任何闸门/聚合）。
- **缓存**：`_eval_cached` 键必含 `candidate_id`——inner 为 `("inner", cid, j, k, str(iw.test_start), str(iw.test_end))`；outer/cross 为 `("outer", cid, j)`；benchmark 为 `("outer", benchmark_id, j)`；同一候选同一折只调用一次 evaluator（selected 与 cross 复用）；`evaluate` 返回值必须为 `FoldEvaluation`，否则 `NestedWalkForwardError`；`evaluate` 自身抛异常直接向上传播（不吞错）。
- **汇总**：按 §3.2 构造 `NestedReport`（selected 证据按 fold_index 排序；evidence 顺序：selected 按 fold 升序、cross 按 fold 升序/candidate 声明顺序、benchmark 按 fold 升序；`skipped_folds` 为派生属性 = selected 跳过行按 fold 升序 + `global_skips`）。
- 复杂度：`evaluate` 调用上限 = 候选数 × inner 折数 × outer 折数 + 候选数/基准 × outer 折数（缓存去重）；不并行（O-P062-2）；不新增 I/O（默认评估器内部经 `run_engine_with_trades` 临时目录）。

### 3.4 五项发布门槛：`ReleaseGate`

**类型**：
```python
@dataclass(frozen=True)
class ReleaseGateInput:
    valid_folds: int
    positive_folds: int
    oos_sharpe: Optional[float] = None
    oos_max_drawdown: Optional[float] = None   # 非负量级（0.25 = 25%）
    trades: Optional[int] = None

@dataclass(frozen=True)
class ReleaseGateCriteria:
    min_valid_folds: int = 2
    min_positive_fold_ratio: float = 2 / 3
    min_oos_sharpe: float = 0.5
    max_oos_max_drawdown: float = 0.25
    min_trades: int = 60

@dataclass(frozen=True)
class ReleaseDecision:
    passed: bool
    reasons: tuple[str, ...]
    valid_folds: int
    positive_folds: int
    positive_fold_ratio: Optional[float]
    oos_sharpe: Optional[float]
    oos_max_drawdown: Optional[float]
    trades: Optional[int]
    def to_dict(self) -> dict[str, Any]: ...
```
- **默认值来源（D-11）**：`min_valid_folds=2`、`min_positive_fold_ratio=2/3`、`min_oos_sharpe=0.5`、`max_oos_max_drawdown=0.25`、`min_trades=60` 为 P-064b 候选默认（源自 T3 TSP P1-C 与 P-064 RESEARCH §1.4，**全部参数化**；不是普适常数；Step 3 选定为默认值，调用方可覆盖；TSP 30 日 purge 未采纳为默认）。
- **校验**：
  - `ReleaseGateInput.__post_init__`：`valid_folds` 非负 int（非 bool）；`positive_folds` 非负 int 且 `<= valid_folds`；`trades` 若给为非负 int（非 bool）；`oos_sharpe`/`oos_max_drawdown` 若给须为 int/float（非 bool）；不因 NaN/Inf 抛错（让 gate fail-closed）。
  - `ReleaseGateCriteria.__post_init__`：`min_valid_folds` 正整数；`min_positive_fold_ratio` 有限且 `0<= <=1`；`min_oos_sharpe` 有限；`max_oos_max_drawdown` 有限且 `0<= <=1`；`min_trades` 非负整数；失败 → `NestedWalkForwardError`。
- **判定**（`evaluate_release_gate(data, criteria=None) -> ReleaseDecision`；`criteria=None` 用默认）：
  - `ratio = positive_folds / valid_folds if valid_folds > 0 else None`；
  - 依次检查并收集失败原因（固定顺序，便于测试/日志）：
    1. `valid_folds < min_valid_folds` → `"valid_folds"`；
    2. `ratio is None or ratio < min_positive_fold_ratio` → `"positive_fold_ratio"`；
    3. `oos_sharpe is None or not finite or oos_sharpe < min_oos_sharpe` → `"oos_sharpe"`；
    4. `oos_max_drawdown is None or not finite or oos_max_drawdown < 0 or oos_max_drawdown > max_oos_max_drawdown` → `"oos_max_drawdown"`；
    5. `trades is None or trades < min_trades` → `"trades"`；
  - `passed = (len(reasons) == 0)`；比较符含等号（`>=` / `<=`）；`positive_fold_ratio` 用精确浮点除法（`positive/valid`）与阈值比较；缺失/NaN/Inf 一律 fail-closed（不得当 0 通过）。**显式约定**：`valid_folds==0` 时 `ratio=None`，按固定顺序同时产出 `reasons=("valid_folds","positive_fold_ratio")`（若 sharpe/回撤/trades 也缺失则继续追加）；`valid_folds>0, positive_folds==0` 仅 `"positive_fold_ratio"`。
  - 返回 `ReleaseDecision` 快照（含 `ratio`、输入指标、`reasons`、`passed`）；`to_dict()` JSON 安全：`positive_fold_ratio`/`oos_sharpe`/`oos_max_drawdown` 中任何非有限 float 或 None 一律输出 `None`（不输出 NaN/Infinity），`trades` None 保持 None。
- `NestedReport.evaluate_release_gate(criteria=None)` 便捷封装（从 report 派生 `ReleaseGateInput`）；不反向依赖 lifecycle。
- **`ReleaseDecision` 轻量校验（Step 10 P3-3）**：`__post_init__` 校验 `passed` 为 bool、`reasons` 为 str 元组、`valid_folds` 非负 int、`positive_folds` 非负 int 且 `<= valid_folds`、`positive_fold_ratio`/`oos_sharpe`/`oos_max_drawdown` 为 None 或非 bool 数值（允许 NaN/Inf，`to_dict` 归一 None）、`trades` None 或非负 int；失败 → `NestedWalkForwardError`。

### 3.5 默认评估器：`BacktestFoldEvaluator`

```python
class BacktestFoldEvaluator:
    def __init__(
        self,
        dm: IDataManager,
        strategies: Mapping[str, Strategy],
        *,
        min_history: int,
        signal: Optional[pd.DataFrame] = None,
        tradable: Optional[pd.DataFrame] = None,
        initial_capital: float = 10_000_000.0,
    ) -> None: ...

    def __call__(self, candidate_id: str, window: PurgedWalkForwardWindow) -> FoldEvaluation: ...
```
- 校验：`min_history` 正整数；`strategies` 非空 mapping 且键为非空 str（空映射/非法键 → `NestedWalkForwardError`）；`initial_capital` 沿用 `run_engine_with_trades`/`run_engine` 的既有校验（`<1e6` 抛 `LifecycleError`，不在新模块吞掉）。
- 每个候选懒计算一次全样本因果回测并缓存 `(pv, trades_df, trade_dates, warmup)`（`trade_dates` 为一次解析的 `pd.DatetimeIndex`，见下）：
  - `warmup = min_history + 1`；`base_signal = pd.DataFrame(True, index=dm.trade_dates, columns=dm.stock_codes) if signal is None else signal`；`views = BacktestAdapter.views_from_data(dm, base_signal, tradable=tradable, history_window=warmup)`；
  - `adapter = BacktestAdapter(strategy)`；`frame = adapter.signals_frame(views[warmup:])`；头部 `warmup` 行补 0 权重；`full` 索引必须等于 `list(dm.trade_dates)`，否则 `NestedWalkForwardError`；
  - `pv, trades_df = run_engine_with_trades(dm, full, initial_capital=initial_capital)`；校验 `pv.index` 单调递增且前 `len(dates)` 项逐位等于 `dm.trade_dates`；真实引擎在末交易日追加一条重复快照（DV-3，见 CHECKLIST §10），仅允许**至多 1 条**且等于末日的尾部重复项（`pd.DatetimeIndex(pv.index)` 转换失败亦为 `NestedWalkForwardError`），否则 `NestedWalkForwardError`；窗口切片与 `core.oos._segment` 同口径（`searchsorted(..., side="right")`；若 `test_end` 为末日，尾部重复点纳入该段，与既有 OOS 段口径一致）；
  - 样本不足（`len(dm.trade_dates) <= warmup`）→ `NestedWalkForwardError`。
- 对指定 `window`：
  - 按 `core.oos._segment` 同口径切段：`left = max(int(pv.index.searchsorted(window.test_start)) - 1, warmup)`、`right = int(pv.index.searchsorted(window.test_end, side="right"))`；`seg = pv.iloc[left:right]`（空段安全）；
  - 交易笔数：在 `_prepare` 中一次解析并缓存 `trade_dates`：`trades_df` 为空 → `pd.DatetimeIndex([])`（空表无需 `date` 列）；非空取 `date` 列（`pd.to_datetime`）并缓存；若非空 `trades_df` 缺少 `date` 列 → `NestedWalkForwardError`；`__call__` 仅做布尔掩码统计 `window.test_start <= date <= window.test_end` 的行数（只算 test 窗内成交，不计左锚点日）；
  - 返回 `FoldEvaluation(pv=seg, trades=count, skipped_reason="" if len(seg)>=2 else "window_too_short")`；`seg` 长度 <2 时 `trades` 可按计算值保留但 orchestrator `_interpret` 会按跳过统一置 `trades=None` 进证据。
- **边界（诚实披露）**：默认评估器复用「每个候选一次全样本因果回测 + 按折切片」（与 P-051c `evaluate_strategy` 同口径；`Strategy` 协议无 fit，不重训策略状态）；需要逐折重训/拟合/独立资金账户的调用方应传入自定义 `evaluate`；默认评估器不承诺逐折独立资金重置。每折指标由 orchestrator 用 `compute_metrics(seg)` 计算；`trades` 按执行日期过滤。

### 3.6 `core/oos.py` 加法：`run_engine_with_trades`

- 新增公开函数：
```python
def run_engine_with_trades(
    dm: "IDataManager",
    weights: pd.DataFrame,
    *,
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
) -> tuple[pd.Series, pd.DataFrame]:
```
- 与 `run_engine` 共享内部执行 `_execute_engine(dm, weights, *, initial_capital=DEFAULT_INITIAL_CAPITAL, include_trades: bool = False)`：
  - 代码从现有 `run_engine` 原样迁移（相同 `BacktestConfig`/临时目录/`BacktestEngineV2`/`set_signal`/`run`/`portfolio_value` 校验）；
  - `include_trades=False`（旧 `run_engine` 路径）：**不**触碰 `executor/trade_log`、不物化 DataFrame，调用轨迹/异常面与旧实现逐字一致，返回 `(pv, None)`；
  - `include_trades=True`（`run_engine_with_trades`）：返回 `(pv.astype(float).copy(), trades_df)`；`trades_df` 取 `engine.executor.trade_log.get_trades_df()`（空时返回既有空 DataFrame 带 8 列；`engine.executor` 为 None 时返回空 DataFrame 防御）；
  - `run_engine(...)` 改为 `pv, _ = _execute_engine(..., include_trades=False); return pv`（签名/返回/异常与旧实现完全一致；L2 11 例回归）；
  - `evaluate_strategy` / `to_evidence` 零改；`__all__` 增 `"run_engine_with_trades"`；
  - `_extract_trades(engine)`：`engine.executor`/`trade_log` 缺失 → 既有 8 列空 DataFrame；`trade_log.get_trades_df()` 返回非 DataFrame → `LifecycleError`。
- 拒绝替代：在新模块复制 30 行引擎配置（双真值源，配置漂移风险）；改变 `run_engine` 返回类型（破坏 L2 与现有调用方）。

---

## 4. 关键决策（D-1..D-14；含被拒绝替代 + 拒绝理由 + 代价）

| # | 决策 | 被拒绝替代 | 拒绝理由 | 代价 / 风险 |
|---|---|---|---|---|
| **D-1** | 执行器与全部新类型落**单一新模块** `core/nested_walk_forward.py`；`core/walk_forward.py`/`core/oos.py` 既有行为零改 | ① 扩展 `core/oos.py` 新增嵌套函数；② 复活 `WalkForwardEngine`；③ 拆多个新模块 | ① L2 契约风险 + 职责混杂；② 空壳（F-05）无真实执行、历史测试绑占位；③ 文件/接口面膨胀 | 单文件约 500-600 行，需清晰分区；新模块依赖方向需守卫（INV-11） |
| **D-2** | 新 `PurgedWalkForwardSplitter`：rolling-only、真实日期切片、折间无重叠（`step>=train+purge+test+embargo`）、默认 `252/63/5/5`、尾部显式状态 | ① 给旧 `WalkForwardSplitter` 加 `embargo` 参数；② 执行器内部临时切片；③ 默认 `step=test_size` 保留滑动重叠 | ① 破 L4 语义/6 例风险且旧类 `freq="B"` 重建缺陷仍在；② 两套切窗口径分裂；③ 折间重叠（P01 15 日 / P03 25 日）即为 P-064b 要消除的泄漏 | 放弃旧 rolling 重叠切法；`step_size` 小于 min 报错需调用方调参；expanding 不支持（文档披露） |
| **D-3** | 通用评估协议 `evaluate(candidate_id, window) -> FoldEvaluation(pv, trades, skipped_reason)`；orchestrator 纯编排；`inner_splitter_factory` 接收 outer train dates；候选为声明顺序 id 列表 | ① 直接复用 `batch_backtest.run_param_grid`；② 写死策略模板/因子；③ 只接受 Strategy 对象不做协议 | ① 全样本 search 无 fold 语义且耦合 ledger；② 不通用、与模板强耦合；③ 状态/拟合策略无法扩展 | 调用方需提供候选评估器（默认评估器覆盖 stateless Strategy）；协议校验错误需抛错 |
| **D-4** | 选择指标 `selector ∈ {"sharpe_ratio","total_return"}`，按 inner 验证折有效指标均值选最高；平分按候选声明顺序；inner 无窗/无候选 → skipped + 原因，不抛异常 | ① 选 inner 训练指标；② 随机/字典序打破平局；③ 无窗直接抛异常中断 | ① 训练指标不代表验证泛化；② 非确定；③ 违背「fold 缺数据 skipped + 原因」 | 选择指标有限（两指标）；复杂选择（DSR/稳健分选择）留后续；平局规则需文档 |
| **D-5** | `FoldEvidence` 三类 `selected`/`cross`/`benchmark`；`cross` 仅补评其他折胜出候选（同折胜出者不重复），按候选声明顺序去重；`benchmark` 独立不占名额；全部跳过也写 `metrics=None` + 原因 | ① 每折只记录 selected；② cross 全候选笛卡尔补评；③ benchmark 计入候选/门槛 | ① 无法看跨折一致性（TSP cross 语义缺失）；② 调用/成本爆炸；③ 违背「对照策略独立评估、不占候选名额」 | cross/benchmark 增加评估次数（但缓存去重）；report 行数增加；cross/benchmark 不参与 gate 需文档 |
| **D-6** | 稳健分纯函数 `robust_score(values, weights=(0.6,0.4))`：`w0*median + w1*min`，值越高越好；空→None；非有限/权重非法抛 `NestedWalkForwardError`；report 对 selected 有效折 `sharpe_ratio` 计算 | ① 对 total_return 算；② 对跳过折补 0 再算；③ 权重不校验/归一化 | ① P-064 风险调整语义以 Sharpe 为主且与 gate 一致；② 缺失当 0 会歪曲；③ 静默归一隐藏配置错误 | 不覆盖其他指标稳健分（调用方可直接用 `robust_score` 自行算）；方向约定需文档（回撤取负） |
| **D-7** | 聚合 `aggregate` 用 selected 有效折 pv 段按 fold 顺序 `_chain_segments` 同口径拼接后 `compute_metrics`；`total_trades` 仅 selected 有效折全有值才求和否则 None；valid/positive 仅看 selected 有效折 | ① 直接平均各折 Sharpe 当 aggregate；② total_trades 缺失记 0；③ cross/benchmark 计入聚合 | ① 与 P-051c OOS 串联口径不一致、丢失复利；② 把缺失混同 0（违反诚实）；③ 污染策略评估 | 需要 orchestrator 保留 selected pv 段（内存 O(折数)）；aggregate 无有效折为 None |
| **D-8** | 独立 `ReleaseGateCriteria/Input/Decision` + `evaluate_release_gate`，默认 2 / 2/3 / 0.5 / 0.25 / 60；五项 inclusive、缺失/NaN fail-closed、reasons 固定顺序；不碰 lifecycle | ① 扩展 `ReadinessCriteria`/`evaluate_gate`；② 提供二值不解释；③ 用 TSP 默认但不可覆盖 | ① 破 L3（11 字段/7 参/四值序）且阶段语义不同；② 无法定位失败项；③ 照抄 T3 违背 K-7 | 与 lifecycle 两套 gate 并存需文档（R-8）；thresholds 默认值来源需标注 T3/协议 |
| **D-9** | `core/oos.py` 加法 `run_engine_with_trades`；`run_engine` 委托共享 `_execute_engine`，返回类型/异常/数值逐字不变；默认评估器用它取得 trades_df | ① 新模块复制 `run_engine` 30 行引擎配置；② 改 `run_engine` 返回 `(pv, stats)`；③ 不提供 trades（gate 交易数不可用） | ① 双真值源、配置漂移；② 破坏 L2 与既有调用方；③ 五项门槛无法验收/K-6 缺口 | `core/oos.py` 加法 diff（需 new function test + L2 11 例回归）；`trades_df` 内存传递（临时目录内收集） |
| **D-10** | 默认评估器 `BacktestFoldEvaluator` 每候选一次全样本因果回测 + 按折切片 + trade date 过滤计数；不重训策略；自定义 evaluator 可完全替换 | ① 每候选每折重建引擎/数据；② 强制只支持 Strategy 对象；③ 不提供默认评估器 | ① 成本 O(折×候选) 指数上涨且数据 I/O 重；② 状态/拟合策略受限；③ 用户无法开箱用库内策略 | 复用全样本切片与 P-051c OOS 同一边界（非逐折独立资金重置/重训，披露）；per-fold trades 按执行日期过滤 |
| **D-11** | T3/协议默认值全部参数化：splitter `purge_gap=5`/`embargo=5`（非 TSP 30）；robust weights `(0.6,0.4)`；ReleaseGate `2/2/3/0.5/0.25/60` 仅候选默认、可覆盖，来源 T3/协议参数 | ① 照抄 TSP `purge=30`、0.6/0.4、五门槛为不可变常量；② 全部无默认强制必填 | ① TSP 原文不在仓内（T3/U-P062-1）、与仓内既有 5/252/63 口径冲突、制造伪权威；② 使用门槛过高、易错 | 默认值选择需在文档/测试标注来源；若后续研究要校准再调参（非本批） |
| **D-12** | 错误/跳过语义：`NestedWalkForwardError(ValueError)` 统一参数/协议/状态错误；evaluator 自身异常向上传播；`skipped_reason` **约定词表** `insufficient_outer_windows`/`insufficient_inner_windows`/`no_valid_candidate`/`window_too_short`/`invalid_metrics`（非强制枚举；类型校验仅要求 `metrics is None` 时非空 str，自定义 evaluator 原因允许）；缺失指标严格 None | ① 静默 0 占位；② 吞掉 evaluator 异常记 skipped；③ 跳过原因只写 label / 强制枚举拒自定义 | ① 违反 G-5/TSP null 语义；② 隐藏真实 bug；③ 不可诊断 / 过度限制调用方 | 调用方需处理 skipped/None；测试需覆盖词表、跨字段约束与异常传播 |
| **D-13** | 管线/文档落点：新测试 2 文件 20 例（T-1..T-20）；更新 CODE_WIKI §13.5 / PROGRESS §3.x / CHANGELOG Unreleased；不新增 CLI/CI job | ① 只写代码不改文档；② 接入 CLI/新 CI job | ① 违背可追溯与验收；② 扩大范围/非本批验收项 | 文档维护成本；CODE_WIKI/CHANGELOG 需与实现同步（P3-9 类风险） |
| **D-14** | P-064a M2 接线裁决：**不**在本批接入 `ConfirmationLedger.consume`（B-8a）；**不**把 fold/evidence 写入 `core/trial_ledger.py`（L7 零改）；U-P064a-1 继续 pending，触发条件收窄为「首个确认集/holdout 评估入口」；P-064a 观察 O-P064a-3/O-4..O-6 保持观察 | ① 在 nested outer test 强制/可选接 consume；② 顺带修 O-P064a-3；③ 为 fold/evidence 扩展 `TrialRecord` | ① nested outer test 是研究内层重采样，不是 unseen 确认集评估；M2 预注册是搜索级，nested 候选选择与其语义不同；② 范围外扩；③ 破坏 P-062 ledger 契约锁 L7 | U-P064a-1 未关闭（文档明确原因）；未来确认集评估批需接线并测试；fold 级证据仅在 `NestedReport` 内存/调用方序列化 |

**U-P064b-1..11 → 裁决映射**（确保 §1.3「全部裁决」可追溯）：

| 未决 | 裁决落点 |
|---|---|
| U-P064b-1 执行器落点/命名 | D-1（新模块 `core/nested_walk_forward.py`） |
| U-P064b-2 splitter 承载/默认/单位/尾部 | D-2 + D-11 + §3.1（rolling-only、索引步、默认 `5/5`、尾部属性） |
| U-P064b-3 候选选择契约/指标/重训/benchmark | D-3 + D-4 + D-10 + §3.3/§3.5 |
| U-P064b-4 证据产生/稳健分方向/权重/缺失 | D-5 + D-6 + D-7 + §3.2 |
| U-P064b-5 ReleaseGate API/阈值/边界/verdict | D-8 + D-11 + §3.4 |
| U-P064b-6 trades 出口 | D-9 + D-10 + §3.6 |
| U-P064b-7 P-064a 接口/ledger/混型撞键 | D-14（不接 consume、不写 ledger、不修 O-P064a-3） |
| U-P064b-8 声明/水印联动 | §1.2 + §10 O-5（B-7a 不改 `core/validation.py`） |
| U-P064b-9 TSP T3 约束/默认值 | D-11（参数化、T3 仅参考）+ D-2 |
| U-P064b-10 输出/契约锁/测试 | D-1 + D-13 + §8 L1-L10 + §7 T-1..T-20 |
| U-P064b-11 性能/成本 | D-3/D-10 缓存 + §3.3 复杂度 + 风险（不并行，O-P062-2） |

---

## 5. 不变式（INV-1..INV-12）

| # | 不变式 |
|---|---|
| **INV-1** | 新 splitter 折间零重叠：任意 `window[i].test_dates` 与 `window[j].train_dates`（j≠i）不相交；任意两折 test 不相交；窗口 `train_dates/test_dates` 是输入 `dates` 的精确切片（无序/重复日期拒绝） |
| **INV-2** | purge/embargo 精确：窗内 `test_start_idx - train_end_idx - 1 == purge_gap`；下一折 `train_start_idx >= 前一折 test_end_idx + 1 + embargo`；显式 `step_size < min_step` 抛 `NestedWalkForwardError`；`method != "rolling"` 抛错 |
| **INV-3** | 嵌套隔离（**orchestrator 协议边界**）：inner windows 仅基于 `outer_window.train_dates`；每个 inner 窗 train/test 是 outer train 子集（与 outer test 零交集）；orchestrator 传给 evaluator 的 inner window 不包含 outer test/未来日期。**默认评估器边界披露**：`BacktestFoldEvaluator` 复用每候选一次全样本因果回测再按窗切片（与 P-051c OOS 同口径，非物理只读 outer train、非逐折独立资金/重训）；要求严格物理隔离/逐折重训的调用方须传入自定义 evaluator（O-1） |
| **INV-4** | outer test 仅一次：每个 outer fold 的 selected 行只来自所选候选的一次缓存评估；同一候选同一折 evaluate 最多调用 1 次（cache）；cross 仅其他折胜出候选，同折胜出者不重复；benchmark 独立不占名额 |
| **INV-5** | 稳健分：`robust_score` 仅接受有限值与合法权重（len 2、非负、和≈1）；公式 `w_med*median + w_worst*min`（偶数中位均值、worst=min）；空→None；非法→`NestedWalkForwardError` |
| **INV-6** | 证据完整性/诚实：每个 outer fold 必有一条 selected 行；`FoldEvidence` 跨字段约束 `(metrics is None) == (skipped_reason != "")` 且 `metrics is None` 时 `trades` 必须为 None；`_interpret` 在跳过/过短/无效指标时统一 `trades=None`（不写 0）；cross/benchmark 跳过同样保留原因；`to_dict()` 固定 8 键且缺失 metrics 为 `None` |
| **INV-7** | 聚合一致：`aggregate` 仅由 selected 有效折 pv 段串联（段首归一、跳过首点）计算；`valid_folds`=selected 有效折数；`positive_folds`=total_return>0；`total_trades` 仅全部 selected 有效折都有 trades 时求和，否则 None；cross/benchmark 不影响这些字段 |
| **INV-8** | ReleaseGate：五项比较全部 inclusive；`valid_folds==0` 时 ratio None，reasons 精确含 `("valid_folds","positive_fold_ratio")`（顺序在前）并按需追加其余；None/NaN/Inf/负回撤 fail-closed；reason 固定顺序 `valid_folds`→`positive_fold_ratio`→`oos_sharpe`→`oos_max_drawdown`→`trades`；`passed == (reasons==())`；criteria 可覆盖；`ReleaseDecision.to_dict()` 非有限值归一为 None |
| **INV-9** | 旧契约零回归：`core/oos.py` 旧 `run_engine` 签名/返回/异常/数值不变（L2 11 例）；`OOSReport` 9 字段、`StageEvidence` 11 字段、`ReadinessCriteria` 7 参、`WalkForwardSplitter` 6 例、声明/水印、ledger 16 例、golden 25 全保；`core/walk_forward.py`/`lifecycle.py`/`validation.py`/`trials.py`/`engine_v2.py`/`metrics.py`/`strategy.py`/`selection.py` 零 diff |
| **INV-10** | 确定性：候选选择平分按声明顺序；窗口按 `window_index` 升序；evidence 顺序 selected→cross→benchmark，组内 fold 升序/candidate 声明顺序；同输入报告/决策逐位可复现 |
| **INV-11** | 依赖方向/隔离：`core/nested_walk_forward.py` 仅 import stdlib + numpy + pandas + `core.oos`/`core.metrics`/`core.strategy`/`core.interfaces`（TYPE_CHECKING）；不 import `batch_backtest` / `core.lifecycle` / `core.validation` / `core.trials` / `core.engine_v2` 直接；零新依赖/零网络/零仓库 I/O（临时目录由 `run_engine_with_trades` 管理） |
| **INV-12** | 契约锁与范围：`core/oos.py` 仅加法（`run_engine_with_trades` + 内部委托）；不改 `evaluate_strategy`/`to_evidence`；P-064c 语义零混入；TSP 代码零复制；`code_hash` 等 provenance 不在本批 |

---

## 6. 接口清单（供 IMPL 固定降落的签名）

| # | 符号 | 签名/形态 | 说明 |
|---|---|---|---|
| 1 | `NestedWalkForwardError` | `class NestedWalkForwardError(ValueError)` | 新模块统一域错误 |
| 2 | `PurgedWalkForwardWindow` | frozen dataclass（`window_index`, `train_start`, `train_end`, `test_start`, `test_end`, `train_dates: pd.DatetimeIndex`, `test_dates: pd.DatetimeIndex`） | 真实日期切片窗口 |
| 3 | `PurgedWalkForwardSplitter` | `__init__(dates, train_size=252, test_size=63, purge_gap=5, embargo=5, step_size=None, method="rolling")` + `split()`, `get_n_splits()`, `get_window(index)`, `skipped_tail_count`, `tail_skip_reason` | rolling-only 无重叠切分 |
| 4 | `EvidenceKind` | `str, Enum`: `SELECTED/CROSS/BENCHMARK` | 证据类别 |
| 5 | `FoldEvidence` | frozen dataclass（§3.2 字段）+ 跨字段校验 + `to_dict()`（8 键） | 逐折证据行 |
| 6 | `FoldSkip` | frozen dataclass（`fold_index: Optional[int]`, `reason: str`）+ `to_dict()` | 全局/折跳过记录 |
| 7 | `robust_score` | `robust_score(values, *, weights=(0.6, 0.4)) -> Optional[float]` | 稳健分纯函数 |
| 8 | `NestedReport` | frozen dataclass（`evidences`/`aggregate`/`robust_score`/`robust_weights`/`total_trades`/`global_skips`）+ 派生属性 `selected_evidences`/`valid_folds`/`positive_folds`/`positive_fold_ratio`/`skipped_folds` + `evaluate_release_gate(criteria=None)` + `to_dict()` | 唯一聚合输出；快照字段由 orchestrator 填充 |
| 9 | `ReleaseGateInput` | frozen dataclass（`valid_folds`, `positive_folds`, `oos_sharpe=None`, `oos_max_drawdown=None`, `trades=None`） | 五项门槛输入 |
| 10 | `ReleaseGateCriteria` | frozen dataclass（`min_valid_folds=2`, `min_positive_fold_ratio=2/3`, `min_oos_sharpe=0.5`, `max_oos_max_drawdown=0.25`, `min_trades=60`） | 可覆盖默认 |
| 11 | `ReleaseDecision` | frozen dataclass（§3.4 字段）+ `to_dict()` | 门槛判定结果 |
| 12 | `evaluate_release_gate` | `evaluate_release_gate(data: ReleaseGateInput, criteria: ReleaseGateCriteria | None = None) -> ReleaseDecision` | 纯函数 |
| 13 | `FoldEvaluation` | frozen dataclass（`pv: Optional[pd.Series]=None`, `trades: Optional[int]=None`, `skipped_reason: str=""`）+ 校验（pv 须 Series/None、trades 非负 int/None） | evaluator 返回 |
| 14 | `run_nested_walk_forward` | `(candidates, *, outer_splitter, inner_splitter_factory, evaluate, benchmark_id=None, selector="sharpe_ratio", robust_weights=(0.6,0.4)) -> NestedReport` | 嵌套编排 |
| 15 | `BacktestFoldEvaluator` | `__init__(dm, strategies, *, min_history, signal=None, tradable=None, initial_capital=10_000_000.0)` + `__call__(candidate_id, window) -> FoldEvaluation` | 默认评估器 |
| 16 | `run_engine_with_trades` | `(dm, weights, *, initial_capital=10_000_000.0) -> tuple[pd.Series, pd.DataFrame]`（`core/oos.py` 加法） | 交易统计出口 |

---

## 7. 测试设计（T-1..T-20；2 文件 20 例）

**文件 A** `tests/test_p064b_nested_walk_forward.py`（16 例）：
- **T-1** splitter 正常几何：300 交易日、`train=60,test=20,purge=5,embargo=5` → 窗数、首窗起止、`purge_gap` 索引步 5、下一折 train start `prev.test_end+1+embargo`（索引步）、相邻折 train/test 零交集、`train_dates`/`test_dates` 与输入日期切片逐位一致；
- **T-2** splitter 校验：非单调/重复日期、size<=0、purge/embargo 负、bool、method="expanding"、`step_size < min_step` → `NestedWalkForwardError`；
- **T-3** splitter 默认值与尾部：默认 `252/63/5/5`；`train=60,test=20,purge=5,embargo=5` 下精确三组：`n=84`→0 窗、`tail=84`、`insufficient_dates`；`n=85`（刚好到 test_end）→1 窗、`tail=0`、`""`；`n=90`→1 窗、`tail=5`、`tail_too_short`；空日历 0 窗 `""`；`get_n_splits`/`get_window`（越界 `IndexError`）；
- **T-4** `robust_score`：奇数/偶数 median、min worst、公式 0.6/0.4、自定义权重、空→None、非有限值/错误权重（长度/负/和≠1/NaN/bool）→`NestedWalkForwardError`；
- **T-5** `FoldEvidence`/`EvidenceKind`：kind 字符串/枚举归一、非法 kind/fold/trades(bool/负)/metrics → 错误；跨字段约束（metrics None 时 skipped_reason 必须非空且 trades 必须 None；metrics 非 None 时 skipped_reason 必须空、candidate_id 必须非空）；`to_dict()` 固定 8 键、`metrics=None` 保持 None（非 0）、有 metrics 为 8 字段 dict；
- **T-6** `NestedReport` 属性与序列化：构造 selected/cross/benchmark/skip 证据与 `global_skips`，验证 `selected_evidences`、`valid_folds`、`positive_folds`、`positive_fold_ratio`（0 有效→None）、派生 `skipped_folds`（selected 跳过行按 fold 升序 + global_skips，无重复存储）、`to_dict()` 键集与 `skipped_folds` 派生（`FoldSkip` 映射）、非有限 aggregate 序列化抛 `NestedWalkForwardError`、`evaluate_release_gate()` 委托；
- **T-7** orchestrator happy path：2 outer 折 × 2 inner 折 × 2 候选（synthetic evaluator 返回确定性 pv/trades），最佳候选 selected；`selected` 行 metrics/trades、`aggregate` 链式 total_return、`robust_score` 公式、`total_trades` 求和、`valid_folds/positive_folds/ratio`；positive 定义用 `total_return>0` 与 `sharpe>0` 分离夹具；部分 selected 有效折 `trades=None` → `total_trades=None`；无 cross/benchmark；
- **T-8** cross 补评：3 outer 折使折 0/1 胜出不同候选 c1/c2（inner evaluator 控制得分）；验证 cross 行仅对其他折胜出候选、按候选声明顺序、同折胜出者不重复、cross 不影响 aggregate/robust/valid/total_trades；evaluate 调用缓存计数（同候选同折一次；inner/outer 同名折缓存键隔离）；
- **T-9** benchmark：`benchmark_id` 每 outer 折一行 BENCHMARK；不影响 inner 选择、valid/aggregate/robust/total_trades/gate；benchmark 评估跳过时 `metrics=None` + 原因保留；benchmark id 与候选重复被拒；
- **T-10** skipped folds：inner factory 返回无窗 splitter → outer fold selected 跳过行 `insufficient_inner_windows`（`skipped_folds` 派生可见）；所有候选 inner 均跳过 → `no_valid_candidate`；winner outer 评估返回 `skipped_reason`/空 pv → selected 跳过行 `window_too_short`/自定义原因；非有限 pv（NaN）→ `invalid_metrics`；跳过行统一 `trades=None`；report valid=0、aggregate/robust/total_trades None、to_dict 中 metrics None；
- **T-11** orchestrator 校验/确定性：候选空/重复/非 str、selector 非法、evaluate 返回非 FoldEvaluation、evaluator 抛异常向上传播、outer 无窗口 → `insufficient_outer_windows`（`global_skips`/`skipped_folds` 含 `FoldSkip(None, ...)`）、inner 工厂返回窗含 outer test 日期 → 报错、平局按声明顺序、`selector="total_return"` 可用、evaluate 返回非 Series pv → `NestedWalkForwardError`；
- **T-12** 泄漏/透视断言（synthetic）：evaluator 记录每折收到的 `window` 日期集合，断言 inner train/test 均为 outer train 子集、与所有 outer test 零交集；每 outer 折只向 winner 请求 outer 评估（除 cross/benchmark）；`outer_splitter` 日期为不规则交易日历（非 `freq="B"` 重建）时窗口日期严格来自输入；
- **T-13** `BacktestFoldEvaluator` 单元：未知候选报错、空 `strategies`/非法键报错、`min_history` 校验、样本不足报错、自定义 `signal` 被实际使用；用 monkeypatch `run_engine_with_trades` 返回固定 pv + trades_df，验证切片（含左锚点/预热 clamp）、pv 索引不一致报错（允许至多 1 条尾部末日重复快照；非末日额外项/多条重复/非日期索引拒绝，DV-3）、trades 按 test 日期窗口过滤（窗口外不计）、空 trades_df→0、非空缺 date 列报错、每候选只运行一次（缓存）；
- **T-14** 端到端集成（真实合成 dm + 2 个 Strategy 候选）：小型夹具 180 交易日 × 6 标的，outer `50/20/2/2`（2 折）、inner `20/10/2/2`（每外折 1 折）、`min_history=5`（warmup=6，inner test idx 22–31 有效）、2 个简单等权策略；`BacktestFoldEvaluator` + `run_nested_walk_forward`；selected 证据 metrics 有限、trades 非负、aggregate 有限、robust_score 等于公式；`evaluate_release_gate` 跑通；`json.dumps(report.to_dict(), allow_nan=False)` 成功（无 NaN）；真实 `run_engine` 路径未回归；
- **T-15** `run_engine_with_trades` 对拍：同 dm/weights/capital 下 pv 与 `run_engine` 逐位相等（`np.testing.assert_array_equal`）；pv 索引前 `len(dates)` 项与交易日历一致且尾部至多含 1 条末日重复快照（DV-3）；返回 trades_df 含 8 列、行数与引擎 `additional_info["execution_stats"]["total_trades"]` 一致（wrapper 捕获对照）；旧 `run_engine` 返回类型仍 Series 且不触碰 trade df（monkeypatch `_extract_trades` 断言）；非法 capital 仍抛 `LifecycleError`；
- **T-16** 端到端 gate 与报告联动：用 synthetic evaluator 构造 3 折中 2 折有效且 2 折正收益、Sharpe/回撤/trades 边界；验证 `report.evaluate_release_gate()` 在默认/自定义 criteria 下通过/失败、reasons 顺序正确、cross/benchmark 不改变判定；override min_valid_folds=3 后失败。

**文件 B** `tests/test_p064b_release_gate.py`（4 例）：
- **T-17** `ReleaseGateCriteria`/`ReleaseGateInput` 校验：默认值精确（2, 2/3, 0.5, 0.25, 60）；非法 bounds/负值/bool/`trades<0`/positive>valid → `NestedWalkForwardError`；
- **T-18** `evaluate_release_gate` 五项 inclusive 边界：恰好等于阈值通过；低于/高于各失败；`valid_folds=0` → ratio None 且 `reasons` 精确含 `("valid_folds","positive_fold_ratio")`（其余三项给通过值以精确断言）；`valid_folds>0, positive=0` 仅单 reason；reasons 固定顺序；
- **T-19** fail-closed：`oos_sharpe=None/NaN/inf`、`oos_max_drawdown=None/NaN/负/超限`、`trades=None/低于` → 对应失败；`passed == (reasons==())`（负 trades 属构造期错误，归 T-17）；
- **T-20** 自定义 criteria 覆盖 + `ReleaseDecision.to_dict()` JSON 安全：None 保持 None、NaN/Inf 指标归一为 None、`json.dumps(..., allow_nan=False)` 成功。

**测试映射补充**：T-1..T-3 对应 splitter；T-4..T-6 ↔ 证据/稳健分；T-7..T-12 ↔ orchestrator；T-13..T-15 ↔ 默认评估器/oos 加法；T-16..T-20 ↔ gate/集成/序列化。

---

## 8. 契约锁（L1..L10）

| 锁 | 位置 | 现状断言 | P-064b 处置 |
|---|---|---|---|
| **L1** | `tests/test_u_p051b_8_trials_multiple_testing.py`（16） | `TrialsContext` 6 标量 / DSR 判定 / 7 键 | 保持（零改 `core/trials.py`） |
| **L2** | `tests/test_p051c_oos.py`（11） | `OOSReport` 9 字段 / 标签 / `run_engine` / decay | 保持；`core/oos.py` 加法 `run_engine_with_trades` + 内部委托，旧行为测试零改通过 |
| **L3** | `tests/test_p051c_lifecycle.py`（29） | `StageEvidence` 11 字段 / `ReadinessCriteria` 7 参 / 四值决策序 | 保持（零改 `lifecycle.py`；新 `ReleaseGate` 独立） |
| **L4** | `tests/test_walk_forward.py`（6） | rolling / expanding / purge / test 不重叠 | 保持（零改 `walk_forward.py`） |
| **L5** | `tests/test_validation_declaration.py`（4） | `known_limitations` 5 / `multiple_testing` 6 键 / `out_of_sample` 形态 | 保持（B-7a / §10 O-5 不改声明层） |
| **L6** | `tests/test_a13_research_watermark.py`（10） | 水印 8 行真值表 | 保持（零改） |
| **L7** | `tests/test_p062_search_trial_registration.py`（16） | ledger JSONL/CSV/summary 字段 | 保持（零改 `trial_ledger.py`） |
| **L8** | `tests/test_golden_baseline.py`（9）+ `-k golden` 25 | golden 零重录 | 保持（新模块不进 golden 面） |
| **L9** | 既有 `test_walk_forward_engine.py`（6） | 空壳占位行为 | 保持（零改 `walk_forward_engine.py`） |
| **L10** | P-064a 两测试文件（19）+ `core/selection.py` | M1/M2/M3/M7 契约 | 保持（零改 selection/negative_control） |

---

## 9. 范围守卫（N-1..N-8）

| # | 守卫 | 机械检查 |
|---|---|---|
| **N-1** | 不实现 P-064c（M4 N_eff / M5 MCS·SPA / M6 e-process·online FDR / M8 组织门禁 / PBO·CSCV） | 新源码 grep `\bn_eff\b|\bmcs\b|\bspa\b|e-process|online_fdr|\bpbo\b|\bcscv\b` → 0；`core/trials.py` diff 空 |
| **N-2** | 不改既有核心行为 | `git diff --name-only -- core/walk_forward.py core/walk_forward_engine.py core/lifecycle.py core/validation.py core/trials.py core/engine_v2.py core/lookahead.py core/metrics.py core/strategy.py core/selection.py core/negative_control.py core/trial_ledger.py batch_backtest/` → 空；`core/oos.py` diff 限定 `run_engine_with_trades` + 内部 `_execute_engine(..., include_trades=...)` 委托（旧 API 签名/行为零改） |
| **N-3** | 零新依赖/零网络 | `git diff -- pyproject.toml uv.lock .github/workflows/` 空；新源码 grep `\brequests\b|\bhttpx\b|\bopenai\b|\banthropic\b|urllib\.request` → 0 |
| **N-4** | 不复制 TSP 代码 | 新源码无 TSP 标识/无外部代码粘贴（仅仓内复用 `core.oos`/`metrics`/`strategy`） |
| **N-5** | 声明/水印/P-064a 不夹带修复 | `core/validation.py` 零 diff；`core/selection.py` 零 diff；`O-P064a-3`/`O-4..O-6` 未修（仅文档引用） |
| **N-6** | 改动面限定 | `git status --porcelain` 仅 `core/nested_walk_forward.py`、`core/oos.py`、两份新测试、文档（IMPL/CHECKLIST/CHANGELOG/CODE_WIKI/PROGRESS） |
| **N-7** | 旧契约/测试零改 | L1-L10 全部既有测试文件零 diff；`-k golden` 25 零重录 |
| **N-8** | 禁止空壳/占位实现 | 新模块无 `pass` 占位/TODO 主路径；所有公开函数有真实逻辑（Test 覆盖） |

---

## 10. 观察项（O-1..O-4）

| # | 内容 | 处置 |
|---|---|---|
| **O-1** | 默认评估器复用单次全样本因果回测切片，非逐折独立资金重置/策略重训（`Strategy` 协议无 fit） | 观察；需逐折重训/拟合策略用自定义 evaluator；文档披露 |
| **O-2** | `NestedReport`/证据序列化不落盘（无新文件产物）；如需审计持久化由调用方写 `to_dict()` | 观察；后续接 CLI/报告再议 |
| **O-3** | splitter 仅 rolling；expanding 不支持（旧类保留 expanding） | 观察；如需 expanding 另批 |
| **O-4** | 新模块不复用 P-064a `ConfirmationLedger`/M1 `HypothesisSpec`（U-P064a-1 延后，D-14）；混型 `_param_id` 撞键（O-P064a-3）不适用（候选为显式 id） | 观察；U-P064a-1 继续 pending 并收窄触发条件 |
| **O-5** | 声明层/水印不联动（U-P064b-8 / U-11 / B-7a）：`core/validation.py` 不改，`out_of_sample.used_in_this_run` 保持 False、无 nested 声明键；规避 L5/L6 契约漂移 | 观察；未来如需声明 nested 能力另行加法式批并同步 L5/L6 测试 |

---

## 11. 被拒绝方案汇总（R-1..R-8，Step 4 复核输入）

| # | 被拒绝方案 | 拒绝理由（摘要） | 若采纳的代价 |
|---|---|---|---|
| **R-1** | 扩展 `core/oos.py` 既有函数做嵌套 | 破 L2 风险 + 职责混杂 | 需改 OOSReport/契约测试 |
| **R-2** | 复活 `WalkForwardEngine` | 空壳（F-05）、历史测试绑占位 | 重写/兼容成本 |
| **R-3** | 旧 `WalkForwardSplitter` 加 embargo 参数 | 破 L4 语义、旧类 `freq="B"` 重建缺陷依旧、默认零行为分叉 | 6 例回归 + 双重语义 |
| **R-4** | 默认 `step=test_size` 允许折间 train 覆盖前折 test | 保留 P01/P03 泄漏 15/25 日，违背 G-10 | 无法声称无折间泄漏 |
| **R-5** | 直接复用 `batch_backtest.run_param_grid` 当嵌套搜索 | 全样本/无 fold/耦合 ledger | 改造面大、语义不符 |
| **R-6** | 扩展 `ReadinessCriteria`/`evaluate_gate` 做发布门槛 | 破 L3（11 字段/7 参/四值序）且阶段语义混淆 | 大量既有 lifecycle 测试需改 |
| **R-7** | 缺失折补 0 / 缺失 trades 记 0 | 违反「缺失 null 不显示 0」、门槛误判 | 统计失真 |
| **R-8** | 照抄 TSP 30 日/0.6-0.4/五门槛为不可变常量 | TSP 为 T3 转引/原文不在仓内；与仓内口号冲突、伪权威 | 后续校准需改多处代码 |

---

## 12. Step 4 反方复审记录（2026-12-16 执行完毕）

> **复审形态**：独立只读 general-purpose 子代理（同会话同基座非异构，如实披露）；未读作者探针 `%TEMP%\p064b_step1\` / `%TEMP%\p064b_step2\`，自写探针仅落 `%TEMP%\p064b_step4\probe_step4.py`；仓内零修改。
> **结论**：**PASS-WITH-COMMENTS（0 P1 / 6 P2 / 8 P3）** → 全部落回后放行 Step 5。

### 12.1 P2 落回（6/6）

| # | 发现 | 落回 |
|---|---|---|
| **P2-A** | `NestedReport` 同时把 aggregate/robust/total_trades 列为字段与派生属性，语义冲突 | §3.2 明确：`evidences` 为唯一事实源；aggregate/robust_score/total_trades 为 orchestrator 快照字段（不承诺自动重算）；selected/valid/positive/ratio/skipped_folds 为派生属性；注明模块函数与字段命名空间 |
| **P2-B** | `_interpret` 跳过仍保留 trades 与跨字段约束缺失 | §3.2 增 `FoldEvidence` 跨字段约束 `(metrics is None)==(skipped_reason!="")` 且 metrics None 时 trades 必须 None；§3.3 `_interpret` 在跳过/过短/无效指标统一 `trades=None` |
| **P2-C** | `ReleaseDecision` NaN 快照与 `to_dict` JSON 安全冲突；aggregate 缺有限性复核 | §3.4 明确 `ReleaseDecision.to_dict()` 非有限归一为 None；§3.2 明确 aggregate 有限性校验（非有限→报错/不输出 NaN），`to_dict` 前校验 aggregate/robust 有限 |
| **P2-D** | 默认评估器全样本回测与 INV-3「inner 最多读取 outer train」措辞矛盾 | INV-3 限定为 orchestrator 协议边界；§3.5/§10 O-1 显式披露默认评估器「全样本因果回测 + 切片、不重训/不独立资金」；T-12 加协议窗口断言 |
| **P2-E** | D-10/D-14 错引；声明层 U-P064b-8 无落点；L1-L8 vs L1-L10 不一致；U-P064b 映射缺失 | §1.2/§8 L5 改 D-14/B-7a；§10 增 O-5；§4 增 U-P064b-1..11 映射表；全篇统一 L1-L10；§1.3 明确 B-1a 落点保留 + oos 加法属 D-9 例外 |
| **P2-F** | `BacktestFoldEvaluator` 接收 `signal` 却未使用；空 strategies/未知候选行为未列 | §3.5 `base_signal = DataFrame(True...) if signal is None else signal`；明确 non-empty strategies/非空 str 键校验；T-13 增自定义 signal 与非法键用例 |

### 12.2 P3 落回（8/8）

- **P3-1**：§3.1 明确 `skipped_tail_count` 为 last test_end 之后（含末折 embargo 余量）；给精确三组 n=84/85/90 示例；T-3 同步。
- **P3-2**：`skipped_folds` 改为派生属性（selected 跳过行 + `global_skips`），删折级 FoldSkip 重复字段；§3.2/§3.3/T-6/T-10 同步。
- **P3-3**：D-12 明确 skipped_reason 词表为约定集合，类型校验仅要求 metrics None 时非空 str，自定义原因允许。
- **P3-4**：§3.4/INV-8 明确 `valid_folds==0` 时 `reasons` 精确含 `("valid_folds","positive_fold_ratio")`；T-18 精确断言 + `valid>0, positive=0` 单 reason 对照。
- **P3-5**：§3.6 改为 `_execute_engine(..., include_trades: bool=False)`；旧 `run_engine` 路径不触碰 executor/trade_log，调用轨迹/异常面逐字不变；T-15 对拍 pv 与 execution_stats total_trades。
- **P3-6**：测试计划补 `invalid_metrics`、`selector="total_return"`、部分 trades=None→total_trades=None、positive 用 total_return>0 与 sharpe>0 分离、T-5 8 键、T-8 inner/outer 缓存键隔离、T-13 未知候选/空映射。
- **P3-7**：T-14 固定 180 交易日×6 标的、outer 50/20/2/2（2 折）、inner 20/10/2/2（1 折）小夹具；T-15 注明小夹具。
- **P3-8**：§3.3 非 Series pv → `NestedWalkForwardError`；§3.5 校验 `pv.index == dm.trade_dates`、空 trades_df 先返回 0 再要求非空缺 date 列；FoldEvidence `candidate_id` 仅在 metrics None 时允许空。
- 复审额外确认：D-1..D-14 / INV-1..INV-12 / T-1..T-20 / L1..L10 / R-1..R-8 / N-1..N-8 / O-1..O-5 计数自洽；目标终态算术 1994+20=2014 / 2013+1 / 175+1=176 / 377+3=380 / golden 25 正确；`engine.executor.trade_log.get_trades_df()` 与 `Trade.date` 可行性已核实。

### 12.3 放行判定

**PASS-WITH-COMMENTS**（0 P1 / 6 P2 / 8 P3 全落回）→ **放行 Step 5 IMPL**。Step 5 必须承接：本 DESIGN 全部 D/INV/接口/T/L/N/O 与 §3.5 默认评估器边界披露；T-1..T-20 具体断言；基线 1994/175·0/377/golden 25，目标 2014/176·0/380/20/20；零夹带 P-064c/P-064a 修复。
