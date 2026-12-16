# RESEARCH — P-064b：嵌套 walk-forward 增量（purge/embargo + 三类证据行 + 稳健分 + 五项发布门槛）（Step 1）

> **批次**：P-064b（P-064 三批拆分之第二批；U-1 用户裁决 2026-12-16 = B1c；承接 U-P051b-11）
> **日期**：2026-12-16
> **状态**：**Step 1-2 完成**（2026-12-16），放行 Step 3。Step 2 独立复审 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 4 P3：R-1..R-4 全落回，见 §11；E3 24/24 命中、E2 P01-P05 逐项复现零差异、F4 10/10 已验证）。**下游已完成**：DESIGN Step 3-4（PASS-WITH-COMMENTS 0 P1/6 P2/8 P3）→ IMPL Step 5-6（首轮 FAIL 1 P1/9 P2/P3 → 第 2 轮 PASS）→ CHECKLIST Step 7-10 完成（Step 9 落码 **20 passed**；终态 collect **2014** / 全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / lock exit 0 / golden **25** / 新模块覆盖 **98%**）；Step 10 独立审计 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3 全落回）**；**已提交 `0097f7a` 并推送 `origin/master`（`eefb781..0097f7a`，2026-12-16 用户授权）**；工作区干净。
> **上游**：[RESEARCH_p064 §1.4 / §2 / §3 / §7 B2-B5 / §8 U-2..U-4,U-11,U-12](RESEARCH_p064_selection_bias_mechanisms.md)（P-064 Step 1-2 PASS-WITH-COMMENTS）；[RESEARCH_p064 §2 / §3 G-9/G-10/G-11/G-14](RESEARCH_p064_selection_bias_mechanisms.md)；[APPENDIX_tsp_reuse_analysis P1-C](APPENDIX_tsp_reuse_analysis.md)（TSP 嵌套/证据行/门槛，T3 转引）；[PROGRESS §1.4 U-P051b-11](PROGRESS.md)；[PROGRESS §1.4 U-P064a-1](PROGRESS.md) / [DESIGN_p064a §9](DESIGN_p064a_selection_bias_fixed_n.md)（确认集接入 holdout 触发条件；建行源 [CHECKLIST_p064a §12.1](CHECKLIST_p064a_selection_bias_fixed_n.md)）
> **下游**：[DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)（Step 3-4 完成；Step 4 PASS-WITH-COMMENTS 0 P1/6 P2/8 P3 全落回）→ [IMPL_p064b](IMPL_p064b_nested_walk_forward.md)（Step 5-10 完成；Step 6 首轮 FAIL → 第 2 轮复验 PASS 0 P1/0 P2）→ [CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)（Step 7-10 完成；Step 10 审计 PASS-WITH-COMMENTS 0 P1/0 P2/5 P3 全落回）
> **基线**：`eefb781`（feat(p064a) 后干净树，2026-12-16）；collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175 files 0** / black **377 unchanged** / lint **3 kept** / `uv lock --check` exit 0 / golden **25**。
> **契约**：SPEC_PROCESS v1.8.1（Step 1 取证：E1-E5；F1 来源日期 / F2 来源版本 / F3 降级链；**关键结论 ≥2 独立来源且 ≥1 T1**；**许可红线**：TSP 主体 MIT 但 Tivelo 自有实现为 PolyForm Noncommercial 1.0.0 → 只学思想不复制代码；TSP `docs/mining.md` 不在仓内，S10 为 T3 转引，U-P062-1）｜新面过 ADR-0010 三问｜不改 P-064c 范围。

---

## 1. 立项与范围

### 1.1 问题陈述

P-064a 已关闭固定 N 最小集（M1 有界假设类 + M3 provenance + M7 负对照 + M2 预注册/确认集，@`eefb781`）。P-064 调研遗留 P1 缺口仍开放：

- **G-9** 无嵌套 walk-forward：`evaluate_strategy` 只调用 `run_engine` 一次后按窗切段（非逐折重训/重选），`WalkForwardEngine` 为空壳；
- **G-10** purge/embargo 语义不足：仅 train→test 单向 purge（默认 5），无 test 后 embargo，滚动折 `train` 覆盖前一折 `test`，`purge_gap` 按索引步计，尾部静默丢弃；
- **G-11** 无 `selected` / `cross` / `benchmark` 三类证据行、无稳健分、无五项发布门槛、无 fold 级证据；
- **G-14** fold 缺数据只记 label（无原因），指标缺失未统一 `null` 语义（P-064 §7 备注）。

同时 P-064a 关闭时留下待接口：**U-P064a-1**（`ConfirmationLedger.consume` 尚未接入生产 holdout 评估入口，触发条件 = P-064b 或首个 holdout 评估入口）、**O-P064a-3**（混型域 canonical 互异但 `_param_id` 撞键）与 Step 10 异构复审 F2/F3/F4（`DESIGN_p064a §9 O-4..O-6`，P-064b 需决定是否承接或保持观察）。

P-064b 的目标是把「选择过程」与「最终评估」在时间与流程上分开：inner 折用于候选选择，outer test 只评估一次；在 train/test 之间与折间做 purge/embargo；输出 fold 级三类证据行、稳健分与五项发布门槛；缺失指标保持 `null` 而非 0。

### 1.2 在范围内（P-064b 交付面）

1. **嵌套执行器**：outer 折（train/test）+ inner 折（train/validation）嵌套；inner 在 outer train 内完成候选评估/选择，outer train 重训/重拟合（或等价重放），**outer test 仅评估胜出候选一次**；禁止 inner/outer 折互相看到未来数据。
2. **purge / embargo**：新切分语义与旧 `WalkForwardSplitter` 解耦（或加法），支持 train→test purge、test 后 embargo、折间互斥、尾部 `skipped` + 原因；单位与默认值在 Step 3 裁决（U-P064b-2）。
3. **三类证据行**：`selected`（本折胜出）、`cross`（其他折胜出后在本折补评）、`benchmark`（对照策略独立评估，不占候选名额）；每折/每候选一行可序列化证据，含 fold 索引与指标/跳过原因。
4. **稳健分**：`0.6 × median + 0.4 × worst`（权重参数化、可配置）纯函数；定义方向、缺失/跳过处理与偶数中位口径（Step 3 细化）。
5. **五项发布门槛**：≥2 有效折 / 正收益折 ≥2/3 / OOS Sharpe ≥0.5 / OOS MDD ≥−25%（即 max_drawdown ≤0.25）/ 交易数 ≥60；**参数化可配置**、独立 `ReleaseGate` 风格纯函数与 verdict；不直接改 `ReadinessCriteria`（保 L3）。
6. **fold 级缺失/跳过语义**：`skipped` + 原因枚举；指标缺失 `null`（序列化与对象层 Optional），不把缺失显示为 0。
7. 复用既有基建：`core/oos.py` 的 `run_engine` / `BacktestAdapter` / `compute_metrics`、`core/selection.py` 的 `ParamDomain` / `HypothesisSpec`（候选枚举）/ 可选 `Preregistration` / `ConfirmationLedger`；`core/trials.py` 的 DSR 不变；`core/lookahead.py` 复用边界不变。

### 1.3 明确不在范围

- **P-064c**：M4 `N_eff`（含逐 trial 收益序列落盘，G-4 / O-P062-5）、M5（MCS / no-regret 集成 / SPA 三路线）、M6（anytime-valid / e-process / online FDR）、M8（组织门禁其余流程）；PBO/CSCV 实现（`core/validation.py:29` 仍声明未覆盖）；DSR 公式重写。
- **不重开 P-064a**：M1/M2/M3/M7 机制不重写；`core/selection.py` 仅按需消费/加法扩展，不改既有测试契约（P-064a `test_p064a_fixed_n_selection` 14 例 + `test_p064a_negative_control` 5 例须保持）。
- **其他挂起项**：P-046d、U-VR-4、U-UI-2..4、P-060c + G-P060-13、O-OA13-1..6、O-P062-1..4 / 6..9（O-P062-5 属 M4/P-064c）；U-TSP-2、U-TSP-3、U-P051b-12..14。
- **不改既有核心语义文件**（除 Step 3 明确裁决的加法接口）：`core/engine_v2.py`、`core/oos.py`、`core/lifecycle.py`、`core/walk_forward.py`、`core/trials.py`、`core/validation.py`、`core/lookahead.py`；若必须加法式修改，须同步契约锁测试并在 DESIGN 记录拒绝替代方案的代价。
- **零新依赖 / 无网络 / 无 TSP 代码复制**；不改 golden 面（嵌套固定测试夹具，不进主回测 golden）。

### 1.4 子批边界与接口衔接（P-064a → P-064b，Step 3 已裁决）

| 接口 | 现状（@`eefb781`） | P-064b 候选处置（未决） |
|---|---|---|
| `core/selection.py` M1 `HypothesisSpec` | 已实现，支持有界离散域与确定性候选枚举（L133-213） | 作为 nested 候选源之一（U-P064b-3）；或接受任意候选序列，避免强耦合 |
| `core/selection.py` M2 `ConfirmationLedger` | **生产代码零调用**（仅 `tests/test_p064a_fixed_n_selection.py`）；`consume` 每次读盘、一次性 | **U-P064a-1** 触发条件 = P-064b 或首个 holdout 入口；外层 holdout 评估是否强制/可选接线待裁决（U-P064b-7） |
| `core/trial_ledger.py` | `TrialRecord` 12 + 6 可选字段，无 fold/evidence 字段；`SearchOptions` 无 fold/prereg 之外的新字段 | 是否新增 fold 级 ledger/字段属 Step 3 范围决策（U-P064b-7）；若改契约锁 L7 须版本化并补测试 |
| `core/oos.py` / `run_engine` | 单次全样本回测 + 切段；`run_engine` 只返回 `portfolio_value`（L116-119），交易统计被临时目录丢弃 | 新执行器复用 `run_engine` 或抽出公共单折评估；交易数需显式暴露（U-P064b-6） |
| `core/validation.py` 声明 / 水印 | `out_of_sample.used_in_this_run` 恒 False；无 nested 声明键（L104-107） | U-11 倾向本批不改声明层（L5/L6 锁零风险）；若加法式接入须同步 `tests/test_validation_declaration.py`（U-P064b-8） |
| P-064a Step 10 观察 | O-P064a-3（混型域 `_param_id` 撞键，与 O-P062-8 交互）；O-4 域键未验可应用；O-5 残留 `prereg.json` 混合目录；O-6 `write_preregistration` 竞态窗口 | 交接为后续批次/观察；P-064b 不夹带修复，除非 Step 3 明确纳入（U-P064b-7） |

---

## 2. 本仓事实（E3 静态读码，绑定 `eefb781`）

> 读取时工作树干净（`git status --short` 空；HEAD `eefb781d63fc88d198413f0c0bfae821fbf3737e`）。以下行号均为该提交。

| # | 事实 | 位置 |
|---|---|---|
| **F-01** | `WalkForwardWindow` 5 字段（`train_start`/`train_end`/`test_start`/`test_end`/`window_index`）；`train_dates`/`test_dates` 用 `pd.date_range(..., freq="B")` **按工作日重建**，不读取原交易日历 | `core/walk_forward.py:44-65` |
| **F-02** | `WalkForwardSplitter.__init__` 7 参（`dates`、`train_size=252`、`test_size=63`、`purge_gap=5`、`method="rolling"`、`step_size=None`、`min_train_size=None`）；校验仅正数（`purge_gap>=0`）+ 长度不足 warning；**无 embargo 参数** | `core/walk_forward.py:111-151` |
| **F-03** | `split()` 几何：`test_start_idx = train_end_idx + 1 + purge_gap`（L184）、`test_end_idx = test_start_idx + test_size - 1`（L185）、`test_end_idx >= n_dates` 即 `break`（L188-189，尾部静默丢弃）、`current_idx += step_size`（L205）；**仅 train→test 单向 purge，无 test 后 embargo、无折间互斥、无 inner/outer** | `core/walk_forward.py:153-205` |
| **F-04** | `WalkForwardResult` 仅 `window_results` + `agent_period_failures`；派生 `n_windows`/`total_return`/`avg_return`/`avg_sharpe`/`win_rate`/`to_dict`；**无稳健分/三类证据行/fold 门槛/有效折计数** | `core/walk_forward.py:219-286` |
| **F-05** | `WalkForwardEngine._run_train_period` 仅返回 `{period,start_date,end_date,n_days}`；`_run_test_period` 返回占位 `total_return: 0.0` / `sharpe_ratio: 0.0`（注释「占位」「简化处理」）；**空壳，不可作嵌套执行底座** | `core/walk_forward_engine.py:118-174`（L135-140、L164-171） |
| **F-06** | `OOSReport` 9 字段：`aggregate`/`window_metrics`/`ic_series`/`warmup_days`/`decay`/`decay_reason`/`skipped_windows`/`oos_dates`/`initial_capital`；**无 `robust_score` / `evidence_kind` / nested 元数据 / fold 门槛** | `core/oos.py:52-64` |
| **F-07** | `evaluate_strategy` 只调 `run_engine` **一次**（L199；`views_from_data` 一次 L189-197，全样本权重矩阵 L186-197），随后按窗口切段（L210-233）；标签 `w{i}_test`/`w{i}_train`；默认 splitter `252/63/5`（L201-203）；**无逐折选参/重训、无 outer test 仅一次语义** | `core/oos.py:166-272` |
| **F-08** | `WindowOutcome` dataclass（label/window_index/split/metrics/skipped_reason）**定义但未被 `evaluate_strategy` 使用**；实际跳过只把 label 追加 `skipped_windows`（L218-220、L269），无原因字段；`OOSReport.skipped_windows` 为 `tuple[str,...]` | `core/oos.py:41-49, 210-233, 262-272` |
| **F-09** | `_segment` 左锚前一交易日 `max(searchsorted(start)-1, warmup)`（L122-126）；`_chain_segments` 按段首归一后连乘（L156-163）；`decay` 由配对窗口 train/test Sharpe 均值算（L235-256）；**无 fold 级证据类别与 cross 补评** | `core/oos.py:122-126, 156-163, 235-256` |
| **F-10** | `run_engine` 用临时目录 + `BacktestEngineV2`（`factor_files=[]`，`set_signal(weights, mode="weights")`，L110-115），**仅返回 `portfolio_value` Series**（L116-119）；临时目录退出后 `trades.csv` 等产物销毁，调用方拿不到交易笔数/执行统计 | `core/oos.py:82-119` |
| **F-11** | `MetricsResult` 8 字段（`total_return`/`annual_return`/`annual_volatility`/`sharpe_ratio`/`max_drawdown`/`final_value`/`n_periods`/`risk_free_rate`）；`max_drawdown` 为非负量级；**无 `total_trades`/交易数**；默认 `risk_free_rate=0.03`、`ANNUALIZATION_DAYS=252`；`compute_metrics` 要求 `len>=2`（L84-85） | `core/metrics.py:16-17, 32-47, 57-105` |
| **F-12** | 引擎结果键固定 6 个：`portfolio_value`/`performance_metrics`/`charts`/`reports`/`additional_info`/`unclosed_positions`（L2574-2581）；`additional_info["execution_stats"]` 含 `total_trades`（L2481；`core/execution.py:127-154, 483-501`）；`trades.csv` 单独写盘（L2549-2552），**不回传执行器对象**；`run_engine` 未读取 `additional_info` | `core/engine_v2.py:2481, 2549-2552, 2574-2581` |
| **F-13** | `StageEvidence` 11 字段（`source`/`metrics`/`is_metrics`/`window_metrics`/`ic_series`/`paper_days`/`paper_trades`/`current_drawdown`/`warmup_days`/`is_oos_decay`/`account_total`）；**无 fold 数 / 正收益折占比 / robust_score / OOS 交易数** | `core/lifecycle.py:101-115` |
| **F-14** | `ReadinessCriteria` 7 参默认值：`oos_sharpe_min=0.8`、`oos_max_drawdown_max=0.25`、`is_oos_decay_max=0.5`、`paper_days_min=20`、`paper_trades_min=50`、`ic_min=0.02`、`ic_lookback=60`；与 TSP 声明门槛（Sharpe 0.5 / trades 60）不同 | `core/lifecycle.py:118-138` |
| **F-15** | `evaluate_gate` 顺序：RETIRED→HOLD / PAPER source 门 / metrics None→HOLD / sharpe<0 catastrophic / drawdown>2×max catastrophic；随后累积 `reasons`（sharpe、drawdown、decay/insufficient_signal、IC、论文期、资金），BACKTEST→RECYCLE 或 HOLD；**只用 aggregate 指标，不消费 `selected`/`cross`/`benchmark`，无 fold 级门槛/稳健分** | `core/lifecycle.py:231-296` |
| **F-16** | `build_validation_declaration`：`multiple_testing` 6 键；`out_of_sample.used_in_this_run` **恒 False**（L104-107）；`WALK_FORWARD_AVAILABLE=True`；`KNOWN_LIMITATIONS` 5 条；**无 nested / purge / evidence / release gate 声明字段** | `core/validation.py:19-43, 54-112` |
| **F-17** | P-064a 新模块 `core/selection.py`（518 行）：`ParamDomain`（L91-131）/`HypothesisSpec`（L133-213，`expand_candidates` L183-187）；`ConfirmationSet`/`Preregistration`（L216-312）；`write/load_preregistration`（L321-391）；`validate_candidates_against_prereg`（L394-436）；`ensure_search_before_confirmation`（L439-459）；`ConfirmationLedger`（L462-518）；纯 stdlib+numpy | `core/selection.py:91-518` |
| **F-18** | `SearchOptions`（L161-171）与 `TrialRecord`（L174-196，12+6 字段）**无 fold_index / evidence_kind / robust_score / fold_gate 字段**；`TrialLedger` 仅按 `trials.jsonl`/`summary.json` 存在性拒绝重复（L213-228）；`ConfirmationLedger` 生产零调用（仅测试） | `core/trial_ledger.py:161-228`；`Grep` |
| **F-19** | `run_param_grid`（L189-234）与 `_run_search`（L336-564）对整个 base_config 做全样本搜索，逐 trial 全样本回测；**无 fold 切分 / 内层选择 / outer test 仅一次**；P03 实测记录键 12 个、无 fold/evidence 键 | `batch_backtest/engine.py:189-234, 336-564` |
| **F-20** | `StrategyMeta.param_schema` 为 `dict[str,Any]`（L75-82）；`Strategy` Protocol 仅 `meta` + `generate_signals(view,state)`（L128-135）；`BacktestAdapter.views_from_data` 一次构造全样本视图（L278-331）；**无「按 fold fit/select 候选」协议** | `core/strategy.py:75-82, 128-135, 228-331` |
| **F-21** | `core/`（含 P-064a 新模块）词边界 grep `\bnested\b\|\bembargo\b\|robust_score\|ReleaseGate\|FoldEvidence\|evidence_kind` → **0 命中**；无嵌套/embargo/证据行/稳健分/发布门实现 | `Grep core/ @eefb781` |
| **F-22** | 测试面：`test_walk_forward.py` **6**、`test_walk_forward_engine.py` **6**、`test_p051c_oos.py` **11**、`test_p051c_lifecycle.py` **29**、`test_validation_declaration.py` **4**、`test_a13_research_watermark.py` **10**、`test_p064a_fixed_n_selection.py` **14** + `test_p064a_negative_control.py` **5**；全仓 collect **1994**、`-k golden` **25**；**无 nested/purge/embargo/证据行/ReleaseGate 用例** | E1 2026-12-16 实测 |
| **F-23** | `docs/APPENDIX_tsp_reuse_analysis.md:87-95`（P1-C，**T3 转引**）记 TSP 做法：inner train 学/搜 → inner test 选 → outer train 重训 → outer test 仅一次；purge 默认 30 交易日 + embargo；`selected`/`cross`/`benchmark`；稳健分 `0.6×中位 + 0.4×最差`；五项门槛（≥2 有效折/正收益折≥2/3/OOS Sharpe≥0.5/MDD≥−25%/交易数≥60）；fold `skipped`+原因、缺失 `null` 不显示 0；**上游 `docs/mining.md` 不在仓内（U-P062-1）** | `docs/APPENDIX_tsp_reuse_analysis.md:87-95` |
| **F-24** | 既有契约锁（P-064 §2.1）：L1 `TrialsContext`/DSR；L2 `OOSReport` 9 字段与标签；L3 `StageEvidence`/`ReadinessCriteria`/四值决策；L4 `WalkForwardSplitter` 6 例；L5 `out_of_sample` 声明；L6 水印 8 行真值表；L7 `test_p062_search_trial_registration.py` 16 例 ledger 字段；L8 golden 25；P-064b 新类型应**另立 API**，不改变既有锁语义 | `docs/RESEARCH_p064_selection_bias_mechanisms.md` §2.1；`tests/` |

### 2.1 关键结构缺口（相对 P-064b 范围）

- 当前 OOS 是「同一全样本信号序列切段」（F-07/F-20），不是逐折样本外；在嵌套语义下必须让每折只看到该折可见历史。
- 现有 splitter 的滚动折 `train` 会盖住前一折 `test`（F-03；P01/P03 实测），且没有 test 后 embargo、没有折间互斥；直接在其上复用 inner/outer 会把折内泄漏带入选择流程。
- `run_engine` 丢弃交易统计（F-10/F-12），`MetricsResult` 没有交易数（F-11）；五项门槛中的 trades≥60 需要新的指标/结果出口，但不一定要改 `MetricsResult` 既有字段（可加法式新类型或在 evaluator 层记录）。
- `StageEvidence`/`evaluate_gate` 的输入只有 aggregate 指标与 `paper_trades`（仅 PAPER 阶段消费），无法表达 fold 数、正收益折比例、稳健分、OOS 交易数（F-13/F-14/F-15）；需要独立 `ReleaseGate` 风格类型（B5b 倾向），避免破坏 L3。
- `WalkForwardEngine` 是空壳（F-05），不应复活；新执行器基于 `run_engine` / `BacktestAdapter` / `compute_metrics`（P-064 B2c）。

---

## 3. E2 运行时探针（仓外 `%TEMP%\p064b_step1\probe_p064b.py`）

> 探针脚本与输出仅写仓外 `%TEMP%\p064b_step1\`（`probe_p064b.py` / `probe_out.txt`），仓内零写入；运行命令：`$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -B "$env:TEMP\p064b_step1\probe_p064b.py"`（exit 0）。探针夹具为合成价格/因子（`tests/_synth_fixture.py` 生成于临时目录），不使用仓内 `data/`；P03 出现「未找到 universe 快照」warning（夹具未生成 `universe/`），不影响窗口/搜索结果读数，已披露。

### P01 — WalkForwardSplitter 窗口几何、purge 单位、尾部与日期重建

- **场景选择理由**：F-02/F-03 只给公式；需实测折间是否重叠、purge 单位（索引步 vs 日历日）、尾部丢弃量，以及 `train_dates`/`test_dates` 工作日重建是否贴合非规则交易日历，判断能否直接承载 inner/outer 隔离。
- **夹具**：`dates = pd.bdate_range("2024-01-02", periods=300)`；`WalkForwardSplitter(train_size=60, test_size=20, purge_gap=5, step_size=20)`；另跑 expanding 与「删去 4 个工作日的非规则日历」变体（`delete([10, 11, 20, 35])`，train=30/test=10/purge=2）。
- **读数**：`n_windows=11`；w0 train `2024-01-02..2024-03-25`、w0 test `2024-04-02..2024-04-29`、w1 train `2024-01-30..2024-04-22`；**w1.train ∩ w0.test = 15 日**；`purge_gap_steps=5`（索引步），`purge_gap_calendar_days=8`；`unused_tail_days=15`；expanding 11 窗（w0 train len 60 → last train len 260，`2024-01-02..2024-12-30`）；非规则日历：实际 train 30 日 vs 重建 33 日，重建多出 `2024-01-16 / 2024-01-17 / 2024-01-30` 三个非原日历工作日。
- **结论**：现有 splitter 只有 train→test 单向 purge，滚动折 train 覆盖前一折 test 15 日、尾部静默丢 15 日、日期用 `freq="B"` 重建不贴合真实交易日历（即使行为上近似，也不可作为嵌套隔离的唯一依据）；嵌套执行器若直接复用会引入折内泄漏（G-2）。

### P02 — evaluate_strategy 单次回测、字段集与交易统计可见性

- **场景选择理由**：F-06/F-07/F-10/F-12 仅静态读码；需运行时验证 `run_engine` 调用次数、权重矩阵构造、`OOSReport` 字段、窗口标签、引擎结果键与交易统计是否进入 OOS 产物。
- **夹具**：120 交易日 × 12 标的趋势价格 + 常量因子（`tests/_synth_fixture.py` 在临时目录生成）；`min_history=9`、splitter 40/20/2（3 窗）；`evaluate_strategy` 外包 `run_engine` 计数与 `BacktestEngineV2.run` 结果捕获（monkeypatch 仅探针内）。
- **读数**：`run_engine_calls=1`；`weights_shape=[120,12]`；引擎结果键 `["additional_info","charts","performance_metrics","portfolio_value","reports","unclosed_positions"]`；`execution_stats_keys` 含 `total_trades` 等 10 键，`total_trades=767`；`OOSReport` 字段 9 个（同 F-06）；`report_has_robust_score=false`、`report_has_evidence_kind=false`；`window_labels=["w0_test","w0_train","w1_test","w1_train","w2_test","w2_train"]`；`skipped_windows=[]`；`aggregate_n_periods=61`。
- **结论**：OOS 流程确实是「一次全样本回测 + 切段」；`execution_stats["total_trades"]` 在引擎内已产生但 `run_engine` 只返回组合价值序列，OOSReport 不暴露交易数、无 robust/evidence 字段（G-1/G-3/G-4/G-10）。

### P03 — 直接复用 splitter 的嵌套泄漏 + 全局搜索无 fold 语义

- **场景选择理由**：验证「outer 折直接套 inner 折」的边界泄漏规模和「把 `run_param_grid` 当嵌套搜索」的语义缺口；为方案 B2/B3 提供量化反例。
- **夹具**：300 交易日；outer `WalkForwardSplitter(120, 30, 5, step=30)`；inner 在 outer w0 train 的 120 日区间上 `WalkForwardSplitter(60, 20, 5)`；另测 `step_size=155`（train+purge+test）的非重叠切法；全局搜索用 80 日 × 4 标的合成因子 `BatchBacktestEngine.run_param_grid({"target_count":[1,2]}, SearchOptions(search_id="probe-p064b", ledger_dir=临时目录))`。
- **读数**：outer 5 窗；**outer w1.train ∩ w0.test = 25 日**；inner 2 窗；**inner w1.train ∩ w0.test = 15 日**；`step_size=155` 非重叠切法仅 **1 窗**；全局搜索 results 键 `target_count=1/2`，ledger 记录键 12 个（`error_kind`…`status`），`has_fold_key=false`、`has_evidence_kind_key=false`、`n_records=2`。
- **结论**：现有 splitter 的默认滚动语义在 outer 与 inner 两层都会让 train 看到前一折 test（25 日 / 15 日）；若强行用非重叠步长则窗数降到 1，不足嵌套所需；现有 search 是全样本 2 trial，无 fold/evidence 维度（G-1/G-2/G-7）。

### P04 — 现有 lifecycle gate 与五项发布门槛的语义差

- **场景选择理由**：验证 `ReadinessCriteria` / `evaluate_gate` 是否能表达「有效折数 / 正收益折占比 / 稳健分 / OOS 交易数」及阈值差异，判断是扩展还是另立 `ReleaseGate`。
- **夹具**：构造 BACKTEST 阶段 `LifecycleRecord`；`StageEvidence(source="walk_forward", metrics=MetricsResult(sharpe=0.9, max_drawdown=0.1, ...), is_oos_decay=0.0, ic_series=0.05×10)`；对照把 `sharpe_ratio` 降为 0.6 的变体。
- **读数**：`StageEvidence` 字段 11 个（无 fold_count/positive_fold_ratio/robust_score/OOS trades）；`ReadinessCriteria` 默认 `oos_sharpe_min=0.8 / oos_max_drawdown_max=0.25 / is_oos_decay_max=0.5 / paper_days_min=20 / paper_trades_min=50 / ic_min=0.02 / ic_lookback=60`；sharpe=0.9 → `action="go", reasons=[], target="paper"`；sharpe=0.6 → `action="recycle", reasons=["oos_sharpe"], target="draft"`。
- **结论**：现有 gate 只看 aggregate 指标（1 折虚构场景也能 GO），无法表达 fold 数/正收益折比例/稳健分/OOS 交易数；默认 Sharpe 0.8 与 TSP 声明 0.5 不同、`paper_trades_min=50` 是论文期口径且非 OOS 交易数；P-064b 应另立独立 `ReleaseGate`（B5b），保 L3（G-4）。

### P05 — P-064a 原语复用可行性（M1/M2 接口）

- **场景选择理由**：确认 P-064b 可复用 P-064a 的候选枚举/预注册/确认集原语，同时确认 `ConfirmationLedger` 目前只是 primitive（无生产调用），为 U-P064a-1 接线范围提供证据。
- **夹具**：`HypothesisSpec("probe-nested", (ParamDomain("a",(1,2)), ParamDomain("b",("x","y"))), max_candidates=4)`；临时目录写读 `Preregistration`；`ConfirmationLedger.consume` 两次。
- **读数**：`candidate_count=4`，候选按声明顺序笛卡尔积 `[{a:1,b:x},{a:1,b:y},{a:2,b:x},{a:2,b:y}]`；`spec_fingerprint="caf1091e8d2aac94"`；`prereg_fingerprint_len=64`；`roundtrip_equal=true`；首次 consume 键 `["actor","at","prereg_hash"]`；第二次抛 `ConfirmationAlreadyUsedError`。
- **结论**：M1 候选枚举与 M2 预注册/确认集可用；`ConfirmationLedger` 尚无生产 holdout 入口消费（U-P064a-1），P-064b 需决定是否在外层评估处接入；混型域 `_param_id` 撞键（O-P064a-3）若用于候选选择需在 Step 3 处理或显式披露。

---

## 4. 外部来源清单（F1 日期 / F2 版本 / F3 降级链）

> S1-S4、S11 复用 P-064 Step 1-2 已核记录（本批 2026-12-16 复核引用；S11 为 P-064 Step 2 补源）；S12-S15 为本批新增抓取。所有外部来源均为 **T1**（论文原文/官方文档/仓内文件），仅 S10 为 **T3 转引**。

| ID | 来源 | Layer | 日期（发布 / 读取） | 版本/标识 | 用途 |
|---|---|---|---|---|---|
| **S1** | Cawley, G. C. & Talbot, N. L. C.，「On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation」，*JMLR* 11(70):2079−2107 | **T1** | 发布 2010（月份未取证）／读取 2026-12-16（P-064 已核） | URL `https://jmlr.csail.mit.edu/papers/v11/cawley10a.html` | K-1（嵌套/非嵌套与选择偏倚） |
| **S2** | scikit-learn 官方示例「Nested versus non-nested cross-validation」 | **T1**（官方文档） | 发布日未取证／读取 2026-12-16（P-064 已核） | `https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html`（stable，页面未标版本） | K-1（佐证；页面明引 S1，不计独立源） |
| **S3** | skfolio 官方文档「Model Selection」（Purging / Embargoing） | **T1**（官方文档） | 发布日未取证／读取 2026-12-16（P-064 已核） | `https://skfolio.org/user_guide/model_selection.html`（stable） | K-2（purge/embargo 概念） |
| **S4** | López de Prado, M.，*Advances in Financial Machine Learning*，Wiley | **T1**（出版社目录级） | 发布 2018-02／读取 2026-12-16（P-064 已核） | ISBN 978-1-119-48208-6；目录命中 7.4 Purged K-Fold CV p.105、7.4.2 Embargo p.107、12.4 CPCV p.163（正文未回读） | K-2（purged k-fold / embargo 方法学） |
| **S10** | TSP `docs/mining.md` 嵌套 walk-forward 声明（转引） | **T3**（二手声明级；上游原文不在仓内，U-P062-1） | 2026-11-27 建档／2026-12-16 复核 | `docs/APPENDIX_tsp_reuse_analysis.md:87-95` | 设计参考（cross/benchmark/稳健分权重/门槛/skipped+null）；**不作硬依据** |
| **S11** | Varma, S. & Simon, R.，「Bias in error estimation when using cross-validation for model selection」，*BMC Bioinformatics* 7:91 | **T1** | 发布 2006-02-23（online）／读取 2026-12-16（P-064 已核） | DOI `10.1186/1471-2105-7-91`；`https://bmcbioinformatics.biomedcentral.com/articles/10.1186/1471-2105-7-91` | K-1（独立 T1：嵌套 CV 近乎无偏） |
| **S12** | Wright, C. S.，「Utility-Weighted Forecasting and Calibration for Risk-Adjusted Decisions under Trading Frictions」 | **T1**（arXiv 预印本） | 提交 2026-01-09／读取 2026-12-16 | `arXiv:2601.07852v1`，DOI `10.48550/arXiv.2601.07852`；摘要 + §6.2 搜索摘要片段（正文节选未完整回读） | K-3（nested walk-forward 三角色：train / validation selection / untouched test） |
| **S13** | Pham, A., Nguyen, B. C. & Nguyen Thi, N.，「AlgoXpert Alpha Research Framework: A Rigorous IS–WFA–OOS Protocol for Mitigating Overfitting in Quantitative Strategies」 | **T1**（arXiv 预印本） | 提交 2026-03-10／读取 2026-12-16 | `arXiv:2603.09219v1`，DOI `10.48550/arXiv.2603.09219`；HTML 抓取 C2/C4/TOC | K-3/K-4/K-5/K-6/K-7（purged rolling WFA、majority-pass + catastrophic veto、trade-count feasibility filter、drawdown cliff） |
| **S14** | Sheppert, A.，「The GT-Score: A Robust Objective Function for Reducing Overfitting in Data-Driven Trading Strategies」 | **T1**（期刊论文） | 提交 2026-01-22／读取 2026-12-16 | `arXiv:2602.00080v1`；*Journal of Risk and Financial Management* 19(1):60，DOI `10.3390/jrfm19010060`（摘要级） | K-4/K-5/K-7（一致性/下行风险/显著性；9 段 walk-forward；目标函数选择会改变排序） |
| **S15** | scikit-learn 官方文档「TimeSeriesSplit」 | **T1**（官方文档） | 发布日未取证／读取 2026-12-16 | `https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html`（stable；`gap` 参数：在 test 前从 train 末尾排除样本） | K-2（time-series split gap/chronology） |

- **F1 说明**：S1 等未取证月份按只写年份（2010）；S14 同时给 arXiv 提交日 2026-01-22 与 JRFM 卷期；所有读取日为 2026-12-16。
- **F2 说明**：S12/S13/S14 给 arXiv 版本号与 DOI；S1-S4/S11/S15 给页面/ISBN/DOI/版本状态（stable 或目录级）。
- **F3 降级链**：**无通道失败**（WebSearch 定位 → WebFetch 抓取官方/arXiv 页面均成功；本轮未用 `mcp_paper-search`，非必需）。**抓取深度限制已披露**：S12 §6.2 正文节选未完整回读（仅摘要 + 搜索摘要片段）；S13 HTML 返回部分内容（关键 C2/C4/TOC 段落已读）；S14 摘要级；S4 目录级；S10 T3 转引。Step 2 应对 S12/S13/S14 做 F4 表逐条复核。

---

## 5. 关键结论（K-1..K-7；每条 ≥2 独立来源且 ≥1 T1）

| # | 结论 | 来源（独立性说明） |
|---|---|---|
| **K-1** | 嵌套交叉验证把「模型/参数选择」与「最终泛化评估」放在不同数据层，外层评估近似无偏；非嵌套 CV 在同一个验证集上做选择会产生乐观偏倚。 | S1（T1）+ S11（T1，独立：不同团队/期刊/年份）；S2（T1 官方文档，明引 S1，**不计独立**，仅佐证） |
| **K-2** | 时间序列验证必须遵守时间顺序，并在 train/test 之间留 gap/purge；当标签/特征存在重叠或序列相关时，还需 test 后 embargo 与防止折间相互污染的切分；purged k-fold + embargo 是文献与官方工具的显式机制。 | S4（T1 目录级：Purged K-Fold + Embargo 章节）+ S3（T1 官方文档）+ S15（T1 官方文档：TimeSeriesSplit 的 gap 参数）；三者独立 |
| **K-3** | 金融/ML 的嵌套 walk-forward 协议显式区分三类角色：训练（估计）/ 验证（选择）/ 未触碰的测试流；外层测试只评估一次，且在 OOS 阶段锁定参数不再调优。 | S12（T1 预印本：pre-committed nested walk-forward；§6.2 三角色片段）+ S13（T1 预印本：IS→WFA→OOS 与 OOS strict parameter lock）；辅以 K-1 的 S1/S11 方法学 |
| **K-4** | 部署语义不应只看单一 aggregate Sharpe；WFA 框架采用 fold 级通过判据 + 多数通过（majority-pass）+ 灾难性否决（catastrophic veto，如回撤/约束破坏），并关注一致性/下行风险。 | S13（T1 预印本：C4 / §3.4.5 决策门）+ S14（T1 期刊：performance/significance/consistency/downside risk + 9 段 walk-forward）；独立来源 |
| **K-5** | 稳健性目标/约束（一致性、下行风险、最差折）会显著改变策略排序：仅最大化 Sharpe 与最小化最大回撤可产生排序反转；因此稳健分/门槛需显式设计而不是由单一均值代理。 | S13（T1 预印本摘要：rank reversal when objective changes from Sharpe to max drawdown）+ S14（T1 期刊摘要：复合目标/一致性/下行风险）；独立来源 |
| **K-6** | 交易数/执行可行性是 WFA 部署门槛的一部分（trade-count feasibility filter），且交易笔数来自执行层统计而非组合净值指标；仓内 `execution_stats["total_trades"]` 已算出但 OOS 报告未暴露（F-11/F-12/P02）。 | S13（T1 预印本 TOC §3.3.1 Trade-count feasibility filter / 约束）+ 仓内 E3/E2（F-12、P02 `total_trades=767` 未进 `OOSReport`）；独立来源（外部 + 仓内 T1） |
| **K-7** | purge/embargo 默认值、稳健分权重（0.6/0.4）与五项门槛阈值是**协议/政策参数**，不是普适常数；TSP P1-C 的数字属 T3 参考，不可照搬为硬依据，须参数化并在 Step 3 结合本仓语境裁决。 | S13（T1：协议阈值/规则为 pre-committed 框架选择）+ S14（T1：目标/验证设计选择实质影响结果）；S10（T3 参考，单列不计 T1） |

> 独立性口径：S2↔S1 为引用关系，不计独立；S10 为 T3 转引，不进入任何 K 的「T1 支撑」；S12/S13/S14 为不同作者/不同工作，且与 S1/S11 不同来源。缺口与冲突：S12/S13 为预印本（未同行评审，Layer T1 但需 Step 2 核验其断言与版本）；S4/S14 为目录级/摘要级，正文条款未完整回读（披露）。

---

## 6. 缺口清单（G-1..G-12，按 P-064b 范围映射）

| # | 缺口 | 证据 | 级别 |
|---|---|---|---|
| **G-1** | 无嵌套执行器：`evaluate_strategy` 单次 `run_engine` + 切段；无 inner/outer、无逐折选参、无 outer test 仅一次；`WalkForwardEngine` 空壳 | F-05/F-07/F-20；P02；P-064 G-9 | **P1** |
| **G-2** | splitter 泄漏与 embargo 缺失：滚动折 train 覆盖前折 test（P01 15 日；P03 outer 25 日 / inner 15 日）；只有 train→test 单向 purge；无 test 后 embargo；非重叠步长仅 1 窗；尾部静默丢 15 日；`freq="B"` 重建日历不贴合真实交易日 | F-01/F-03；P01/P03；P-064 G-10/G-14 | **P1** |
| **G-3** | 无三类证据行 / 稳健分：`OOSReport`/`window_metrics` 只有 test/train 标签；无 `selected`/`cross`/`benchmark`；无 `0.6×中位+0.4×最差` 稳健分；`WindowOutcome` 未使用；skipped 只有 label 无原因 | F-06/F-08/F-09；P02；P-064 G-11 | **P1** |
| **G-4** | 无五项发布门槛：lifecycle gate 仅消费 aggregate 指标；无有效折数/正收益折占比/稳健分/OOS 交易数；默认 Sharpe 0.8、`paper_trades_min=50` 与 TSP 声明不同口径；`MetricsResult` 无 trades；`run_engine` 丢弃执行统计 | F-10/F-11/F-12/F-13/F-14/F-15；P02/P04；P-064 G-11 | **P1** |
| **G-5** | fold 缺失/跳过语义不完整：`skipped_windows` 仅 label 字符串无原因枚举；`metrics=None` 与 0 的序列化/展示契约未定义；`WindowOutcome` 定义未用 | F-06/F-08；P02；P-064 G-14 | **P2** |
| **G-6** | 声明/水印不联动：`out_of_sample.used_in_this_run` 恒 False，无 nested/purge/evidence/release gate 字段；改动会牵连 L5/L6 契约锁 | F-16；P-064 G-12（U-11） | P2 |
| **G-7** | 无 `cross` 补评/benchmark 路径与 fold 级账本：ledger 仅全局 search 记录（12 键无 fold/evidence），`TrialRecord`/`SearchOptions` 无 fold/evidence 字段；`selected`/`cross`/`benchmark` 在仓内零实现 | F-18/F-19；P03；P-064 G-11 | P2 |
| **G-8** | P-064a 接口未接线：`HypothesisSpec`/`Preregistration`/`ConfirmationLedger` 可用，但 `ConfirmationLedger` 生产零调用（U-P064a-1）；混型域 `_param_id` 撞键（O-P064a-3）；F2 域键未验可应用（O-4）待交接 | F-17/F-18；P05；[PROGRESS §1.4 U-P064a-1](PROGRESS.md) / [DESIGN_p064a §9](DESIGN_p064a_selection_bias_fixed_n.md)（建行源 [CHECKLIST_p064a §12.1](CHECKLIST_p064a_selection_bias_fixed_n.md)） | P2 |
| **G-9** | 无 per-fold 候选选择/拟合协议：`Strategy` Protocol 只有 `generate_signals`，`BacktestAdapter` 全样本构造视图；`StrategyMeta.param_schema` 是现值快照；候选如何按 fold 选择/重训未定义 | F-20；P-064 F-16/F-17/F-20 | P2 |
| **G-10** | 交易数出口缺失：`run_engine` 只返回 pv，`trades.csv` 在临时目录销毁；`execution_stats["total_trades"]` 在 `additional_info` 但未回传；需设计不破坏 `run_engine` 旧契约的交易数获取 | F-10/F-12；P02 | P2 |
| **G-11** | 既有测试面零覆盖：无 nested/purge/embargo/证据行/ReleaseGate 用例；新语义需独立测试并保 L2/L4/L5/L6/L7/L8 零回归 | F-22；P-064 §2.1 | P2 |
| **G-12** | 性能/成本未量化：嵌套 = outer 折 ×（inner 折 × 候选数 + cross 补评 + benchmark）次回测，每次 `run_engine` 建临时引擎；可能与现有全样本搜索成本量级不同，需设计共享/缓存/开销预算（G-? / 风险） | F-10/F-19；P03 观测 | P3 |

---

## 7. 方案对比（B-1..B-9；Step 3 裁决输入）

| 方案 | 内容 | 被拒绝替代 / 代价 | 调研倾向 |
|---|---|---|---|
| **B-1 执行器落点** | **B-1a（倾向）** 新建独立模块 `core/nested_walk_forward.py`（或 `core/nested_oos.py`），复用 `run_engine`/`BacktestAdapter`/`compute_metrics`/`_segment` 公开化或轻量包装；`core/oos.py` 零改（保 L2）**B-1b** 扩展 `core/oos.py` 新增嵌套函数；**B-1c** 复活 `WalkForwardEngine` | B-1b：改既有核心文件语义面，L2 回归风险 + 模块职责混杂；B-1c：空壳（F-05）无真实执行、历史测试绑定其占位行为，代价高 | **B-1a**（与 P-064 B2c 同向；新 API 独立、零破坏 L2/L4） |
| **B-2 splitter 承载** | **B-2a（倾向）** 新独立 `PurgedWalkForwardSplitter`（或嵌套专用类）：显式 `purge_gap` + `embargo`，折间不重叠约束，使用传入真实交易日历切片，尾部返回 skipped 记录；**B-2b** 给旧 `WalkForwardSplitter` 加 `embargo`/`non_overlap` 参数（默认零行为）**B-2c** 执行器内部临时切片、不改任何 splitter | B-2b：旧类 6 例 L4 契约与语义分叉风险；B-2c：切窗逻辑与既有 splitter 两套口径、难共享测试；B-2a 新类 + 旧类零改，代价 = 新类与旧类语义需文档区分 | **B-2a**；purge/embargo 单位（索引步 vs 日历日）与默认值留 U-P064b-2 |
| **B-3 候选选择契约** | **B-3a（倾向）** 新模块定义通用候选评估/选择协议（候选标识/参数 + 可调用评估器或策略工厂；inner 折上评估 → 选胜出；outer test 评估；可消费 `HypothesisSpec.expand_candidates()` 但允许任意候选序列）；**B-3b** 直接复用 `batch_backtest.run_param_grid` 对每折搜索；**B-3c** 写死策略模板/因子 | B-3b：`run_param_grid` 全样本 + ledger/kw 耦合，不能按 inner 折选择/outer test 仅一次，改造成本大；B-3c：不通用、与策略模板强耦合；B-3a 解耦评估器，代价 = 新协议需文档和示例 + 性能（G-12） | **B-3a**（协议轻量、纯函数/薄执行器；选择指标与重训语义留 U-P064b-3） |
| **B-4 证据模型与稳健分** | **B-4a（倾向）** 新 `FoldEvidence`（`kind ∈ {selected,cross,benchmark}`、`fold_index`、`metrics: Optional[MetricsResult]`、`skipped_reason` 等）+ `NestedReport`（fold 证据、稳健分、门槛结果）+ 纯函数 `robust_score`（median/worst 权重参数化；**候选默认** 0.6/0.4，来源 T3/协议参数，待 U-P064b-4 + B-9a 裁决）；**B-4b** 扩展 `OOSReport` 字段；**B-4c** 只加独立函数不建证据类型 | B-4b：破坏 L2 9 字段契约；B-4c：无法表达三类证据/每折/跳过原因；B-4a 独立新类型，代价 = 输出序列化与空值语义需定义 | **B-4a**；median/worst 方向、权重边界与缺失处理留 U-P064b-4 |
| **B-5 发布门槛** | **B-5a（倾向）** 独立 `ReleaseGate`（criteria + verdict 纯函数；五项参数化：**候选默认** `min_valid_folds=2`、`positive_fold_ratio_min=2/3`、`oos_sharpe_min=0.5`、`oos_max_drawdown_max=0.25`、`trades_min=60`，来源 T3/协议参数，待 U-P064b-5 + B-9a 裁决；输入 fold 汇总/稳健分/交易数）；**B-5b** 扩展 `ReadinessCriteria`/`evaluate_gate`；**B-5c** 不提供 gate，仅输出指标 | B-5b：破 L3（11 字段/7 参/四值序）且 lifecycle 阶段语义与发布门槛不同；B-5c：无法验收五项门槛；B-5a 独立，代价 = 与 lifecycle 两套门槛共存需文档说明（见 G-6/U-P064b-8） | **B-5a**（与 P-064 B5b 同向；阈值/边界/verdict 形状留 U-P064b-5） |
| **B-6 跳过/缺失语义** | **B-6a（倾向）** `skipped` 显式记录原因枚举（如 `insufficient_train`/`insufficient_test`/`no_candidate`/`insufficient_windows`），指标 `Optional[MetricsResult]` 序列化为 `null`；**B-6b** 抛异常中断整个评估；**B-6c** 用 0.0 占位 | B-6b：单折数据不足会让整体不可用且违背「fold 缺数据 skipped + 原因」；B-6c：把缺失混同为 0 会误判门槛；B-6a 代价 = 下游必须处理 null | **B-6a**（TSP 语义 + 诚实边界） |
| **B-7 声明/水印联动** | **B-7a（倾向）** 本批不改 `core/validation.py` 声明层，在 DESIGN 登记 G-6/U-11；**B-7b** 加法式加入 nested 声明键并同步 L5/L6 测试 | B-7b：触碰 5 条 known_limitations/6 键/out_of_sample 契约与测试锁，范围扩大且可能跨批；B-7a 代价 = 声明层暂不反映 nested（文档披露） | **B-7a**（保 L5/L6；U-P064b-8 决定后续） |
| **B-8 P-064a M2 接线** | **B-8a** 本批仅消费 `HypothesisSpec`（可选），`ConfirmationLedger` 保持 primitive（记录 U-P064a-1 未关闭）；**B-8b** 在外层 holdout 评估入口可选/强制接线 `consume`；**B-8c** 一并处理 O-P064a-3 混型撞键 | B-8b：改变生产调用面但符合 U-P064a-1 触发；B-8c：范围外扩；需 Step 3 在「闭环 U-P064a-1」与「最小 P-064b」间裁决（U-P064b-7） | 未定（倾向 B-8b 的最小可选钩子或 B-8a 明确延后，Step 3 用户/设计裁决） |
| **B-9 默认值与 T3 约束** | **B-9a（倾向）** 全部参数化；默认值在 Step 3 结合本仓语境裁决并写明来源分层（TSP 数字仅 T3 参考），不照抄 30 日/0.6-0.4/五门槛为不可变默认；**B-9b** 直接照搬 TSP 默认值 | B-9b：TSP 原文不在仓内（U-P062-1/T3），30 日/门槛与仓内 252/63/5 及 ReadinessCriteria 0.8/0.25 不一致，照搬会制造口径冲突与伪权威；B-9a 代价 = Step 3 需给默认值理由与配置文档 | **B-9a**（U-P064b-2/4/5） |

---

## 8. 未决项（U-P064b-1..U-P064b-11；Step 3 裁决输入）

| # | 未决问题 | 现状/证据 | 调研倾向 |
|---|---|---|---|
| **U-P064b-1** | 执行器落点与模块命名：新 `core/nested_walk_forward.py` vs 扩展 `core/oos.py` vs 复活 `WalkForwardEngine` | F-05/F-07；B-1 | B-1a 新模块，保 L2/L4 |
| **U-P064b-2** | splitter 承载与语义/默认值：新类 vs 旧类加法；`purge_gap`/`embargo` 单位（索引步 vs 日历日）、默认值（旧 5 vs TSP T3 30）、折间互斥条件、尾部处理、交易日历来源 | F-01/F-02/F-03；P01；P-064 U-3 | 新类；默认值参数化 + Step 3 明示来源；尾部 skipped + 原因 |
| **U-P064b-3** | 候选选择契约与重训语义：候选来源（`HypothesisSpec` vs 任意列表）、选择指标（inner validation Sharpe/DSR/return）、outer train 重训方式、策略/参数应用接口、benchmark 定义 | F-17/F-20；P05；B-3 | 通用评估协议；`HypothesisSpec` 可选适配；选择指标与 benchmark 在 DESIGN 定义 |
| **U-P064b-4** | `selected`/`cross`/`benchmark` 产生规则与稳健分：cross 补评范围/去重、benchmark 是否每折评估、robust score 的方向（越高越好/越低越好）、worst 定义（min）、偶数中位数、缺失/跳过是否剔除及权重校验 | F-06/F-08；P02；B-4 | 纯函数 `robust_score(values, weights=(0.6,0.4))`；显式方向参数/校验；缺失跳过并披露；详细规则 DESIGN 定 |
| **U-P064b-5** | 五项发布门槛 API/边界：阈值默认（0.5/0.25/60 等）、比较符（≥/≤）、有效折定义、正收益折定义（total_return>0 还是 sharpe>0）、OOS Sharpe 取 aggregate 还是 fold 汇总、verdict 形状、与 `ReadinessCriteria` 并存说明 | F-13/F-14/F-15；P04；P-064 U-4；B-5 | 独立 `ReleaseGate`；默认阈值参数化并在 DESIGN 写来源；不破 L3 |
| **U-P064b-6** | OOS 交易数获取：`run_engine` 返回 pv only 且丢弃临时目录；如何取得每折/汇总交易笔数而不改 `engine_v2` 语义（扩展 `run_engine` 可选返回、用包装引擎读取 `additional_info["execution_stats"]`、或新 evaluator 内部持引擎） | F-10/F-12；P02；G-10 | DESIGN 需给兼容方案（优先不改 `run_engine` 旧签名或加法式可选返回；保 L2/引擎零改） |
| **U-P064b-7** | P-064a 接口接线：是否在外层 holdout 入口接入 `ConfirmationLedger.consume`（关闭 U-P064a-1）、是否将 fold/evidence 写入 ledger（TrialRecord 加法/新文件）、混型 `_param_id` 撞键是否处理 | F-17/F-18；P05；[PROGRESS §1.4 U-P064a-1](PROGRESS.md) / [DESIGN_p064a §9](DESIGN_p064a_selection_bias_fixed_n.md) | 范围敏感；Step 3 明确纳入或延后（倾向最小可选钩子，不扩 TrialRecord 锁） |
| **U-P064b-8** | 声明/水印联动（U-11）：是否改 `core/validation.py` 的 `out_of_sample.used_in_this_run` 或新增 nested 声明键，是否同步 L5/L6 测试 | F-16；P-064 U-11；B-7 | 本批不改，DESIGN 登记；若必须加法式则同步测试并记代价 |
| **U-P064b-9** | TSP T3 约束与默认值：TSP 特有数字（purge 30 / 0.6-0.4 / 五项门槛 / cross / benchmark / skipped+null）如何处理；是否需回 Step 1 补 T1（U-12） | F-23；S10；K-7 | 参数化，不照抄；T1 方法学主链已由 S1-S4/S11-S15 覆盖；TSP 数字仅作 T3 设计参考，Step 3 标注来源 |
| **U-P064b-10** | 输出/契约锁：新类型命名、JSON 序列化（null/字段名）、既有 `OOSReport`/`StageEvidence`/`WalkForwardResult` 零改、新测试文件与门禁读数基线 | F-06/F-13/F-24；P02；G-11 | 新类型独立命名；不改既有字段；新增测试独立文件；基线 1994/175/377 记账 |
| **U-P064b-11** | 性能/成本：nesting 调用次数 = outer ×（inner × candidates + cross + benchmark），是否共享 dm/缓存、是否限定测试 fixture 规模、是否暴露 cost warnings | F-10/F-19；G-12 | 重用调用方传入 dm、按候选/折缓存；测试用小夹具；在 DESIGN 披露成本，不承诺优化工程 |

---

## 9. 检索通道与降级链（F3）

- **通用检索**：WebSearch 定位三个 2026 预印本（2601.07852 / 2603.09219 / 2602.00080）与 scikit-learn `TimeSeriesSplit` 官方页；随后 WebFetch 抓取 arXiv abs/HTML 与 sklearn 官方页。**全部成功，无通道失败**。
- **复用来源**：S1-S4、S11 复用 P-064 Step 1-2 已核记录（2026-12-16 同会话复核引用）；S10 为仓内 APPENDIX 的 T3 转引（上游 `docs/mining.md` 不在仓内，U-P062-1）。
- **抓取深度/未取项（E5 披露）**：S12 §6.2 正文仅摘要 + 搜索片段（HTML 抓取返回内容有限）；S13 HTML 仅读到 C2/C4/TOC 与部分正文（其余条款未完整回读）；S14 摘要级（正文未回读）；S4 目录级；S1-S3/S11/S15 为官方页/摘要级既有核验。未使用付费墙、`mcp_paper-search`（非必需）。
- **降级跳数**：**来源层级 0 降级**；**通道回退 0 次**；抓取完整度限制按上方逐项披露（不把摘要级写成全文级）。

---

## 10. Step 1 自检（2026-12-16 执行完毕）

- [x] E3 事实 **24** 条（F-01..F-24），全部绑定 `eefb781` 行号（读取时工作树干净）；
- [x] E2 探针 **5** 组（P01-P05），逐组写场景理由、夹具、读数与结论；探针脚本与输出仅存仓外 `%TEMP%\p064b_step1\`（`probe_p064b.py` / `probe_out.txt`），仓内零写入；P03 universe warning 已披露；
- [x] 外部来源 **10** 行（**9 T1** + 1 T3），全部标 Layer + 日期（发布/读取）+ 版本/标识（F1/F2）；S1-S4/S11 复用已核，S12-S15 本批抓取；
- [x] 关键结论 **7** 条（K-1..K-7），每条 ≥2 独立来源且 ≥1 T1；独立性口径与降级/摘要级限制逐条写明；
- [x] 缺口 **12** 条（G-1..G-12）、方案 **9** 组（B-1..B-9）、未决 **11** 条（U-P064b-1..U-P064b-11），与 §1.2 范围一致；
- [x] 范围边界：P-064a 已完成不重开；P-064c（M4/M5/M6/M8）与 PBO/CSCV 不在范围；TSP 仅学思想/不复制代码；U-P064a-1/O-P064a-3/F2-F4 作为接口衔接列出，未擅自扩范围；
- [x] 无代码/测试改动（纯文档）；基线读数沿用 P-064a 收口 @`eefb781`（collect 1994 / 全量 1993+1 / mypy 175·0 / black 377 / golden 25）；
- [x] **Step 2 独立复审已完成**（PASS-WITH-COMMENTS 0 P1 / 0 P2 / 4 P3 全落回，见 §11）。

---

## 11. Step 2 复审记录（2026-12-16 执行完毕）

> **复审形态**：独立 general-purpose **只读**子代理；禁改仓内文件；未读作者探针目录 `%TEMP%\p064b_step1\`；自写探针落 `%TEMP%\p064b_step2\`（`probe_p064b_step2.py` / `probe_out.txt` / `probe_out_p04_p05.txt`）独立重放；外部引用逐条独立解析（WebFetch / WebSearch / Crossref API / 仓内文件）。
> **异质性披露（如实）**：复审为同会话独立只读子代理（与作者同基座模型），**非异构**；独立性仅靠「不读作者探针 + 自写探针 + 独立读码 + 独立 Web 解析」保障。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 0 P2 / 4 P3**，R-1..R-4 全落回）；E3 **24/24 命中**；E2 P01-P05 **逐项复现零差异**；F4 **10/10 已验证**；放行 Step 3。

### 11.1 F4 引用验证表（复审者独立解析）

| 引用 | ID | 验证方式 | 状态 | 命中 / 差异 |
|---|---|---|---|---|
| Cawley & Talbot, JMLR 11(70):2079−2107 | S1 | WebFetch JMLR 页 | **已验证** | 作者/卷期/页码/2010 全命中；月份未标（文档已披露） |
| sklearn Nested versus non-nested CV | S2 | WebFetch sklearn 示例页 | **已验证** | 页面存在、明引 Cawley and Talbot [1]；无版本标识（已披露）；不计独立 |
| skfolio Model Selection | S3 | WebFetch skfolio 用户指南 | **已验证** | Purging + Embargoing 定义命中（Combinatorial Purged CV 节） |
| López de Prado, AFML, Wiley | S4 | WebSearch Wiley / ISBN | **已验证（ISBN 级）** | ISBN 978-1-119-48208-6、2018-02、400 页命中；**目录页码 7.4/p105、7.4.2/p107、12.4/p163 未独立复核**（文档已披露目录级） |
| TSP `docs/mining.md`（转引） | S10 | Read APPENDIX:87-95；`Test-Path docs/mining.md` | **已验证（T3）** | 6 条做法逐条命中；`docs/mining.md` 不存在（False），T3 标定诚实 |
| Varma & Simon, BMC Bioinformatics 7:91 | S11 | WebFetch Crossref API | **已验证** | 标题/作者/卷 7/文章号 91/online 2006-02-23 全命中 |
| Wright, arXiv:2601.07852v1 | S12 | WebFetch abs + WebSearch §6.2 片段 | **已验证** | 提交 2026-01-09、作者、DOI 命中；§6.2 片段含 three strictly separated roles 与 K-3 一致；仅摘要+片段披露诚实 |
| Pham et al., arXiv:2603.09219v1 | S13 | WebFetch abs + HTML（TOC/C2/C4/§3.4.5/§3.3.1） | **已验证** | 2026-03-10、三作者；C2 purged rolling WFA、C4 majority-pass+catastrophic veto、§3.3.1 Trade-count feasibility filter、§3.3.2 drawdown cliff 命中；部分正文披露诚实 |
| Sheppert, arXiv:2602.00080v1 / JRFM 19(1):60 | S14 | WebFetch abs + Crossref API `10.3390/jrfm19010060` | **已验证（摘要级）** | 2026-01-22、作者、JRFM 19(1):60、DOI 命中；摘要含 consistency/downside risk、9 段 walk-forward；主体未回读已披露 |
| sklearn TimeSeriesSplit | S15 | WebFetch stable API 页 | **已验证** | `gap` = “Number of samples to exclude from the end of each train set before the test set” 命中 |

### 11.2 E3 / E2 抽验与门禁重放

- **E3**：**24/24 逐条读码核对**（`@eefb781`；工作树仅 3 docs 改动 + 1 新文件，代码与基线一致）；除 R-1 行号宽区间外全部命中；`core/` grep 0 命中、`WindowOutcome` 未使用、`ConfirmationLedger` 仅定义+测试；测试计数 6/6/11/29/4/10/14/5、p062 16、collect **1994**、golden **25** 均独立复测一致。
- **E2 重放**（复审自写探针，未读作者脚本）：P01 11 窗 / 重叠 15 日 / purge 5 步=8 日历日 / 尾部 15 / expanding 60→260 / 非规则日历 33 vs 30 多 3 日；P02 `run_engine_calls=1` / 引擎 6 键 / execution_stats 10 键 `total_trades=767` / OOSReport 9 字段无 robust·evidence / 标签 6 / `n_periods=61`；P03 outer 5 窗重叠 25 / inner 2 窗重叠 15 / step155 1 窗 / search 记录 12 键无 fold·evidence；P04 0.9→`go/[]/paper`、0.6→`recycle/['oos_sharpe']/draft`、默认值一致；P05 4 候选有序、spec fp `caf1091e8d2aac94`、prereg fp 64、往返相等、二次 consume 抛 `ConfirmationAlreadyUsedError`——**全部零差异**。
- **未重放（如实）**：全量 pytest、mypy、black、lint、`uv lock --check`（纯文档步）。

### 11.3 问题清单与落回

| 编号 | 级别 | 复审证据 | 处置 |
|---|---|---|---|
| **R-1** | P3 | F-19 位置写 `336-474`，实测 `_run_search` 为 336–564（474 位于 TrialRecord 构造中段） | **已落回**：F-19 位置改 `336-564` |
| **R-2** | P3 | §3 P01-P04 结论括号引用旧 G 编号（G-10/G-03/G-04/G-01/G-02/G-07/G-04），与本文 G-1..G-12 不一致 | **已落回**：改为 G-2 / G-1·G-3·G-4·G-10 / G-1·G-2·G-7 / G-4 |
| **R-3** | P3 | 头部/G-8/U-P064b-7 把 U-P064a-1 触发条件引到 `CHECKLIST_p064a §12.1`（实为 RULE-5 复审记录；触发条件在 `PROGRESS §1.4` + `DESIGN_p064a §9`） | **已落回**：改指 `PROGRESS §1.4 U-P064a-1` / `DESIGN_p064a §9`，保留 CHECKLIST §12.1 作建行来源 |
| **R-4** | P3 | B-4a 写「默认 0.6/0.4」、B-5a 写「五项参数化默认值」与 B-9a「不照抄 T3 默认、Step 3 裁决」有轻微张力；B-5a 残留 `（R-?）` 占位 | **已落回**：B-4a/B-5a 标注「候选默认（来源 T3/协议参数，待 U-P064b-4/5 + B-9a 裁决）」；B-5a 占位改「见 G-6/U-P064b-8」 |

### 11.4 放行判定

**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 4 P3 全落回）→ **放行 Step 3 DESIGN**。Step 3 必须承接：① 倾向方案 B-1a/B-2a/B-3a/B-4a/B-5a/B-6a/B-7a/B-9a 与 B-8 显式裁决（U-P064b-7）；② U-P064b-1..11 全量裁决（重点：purge/embargo 单位与默认、候选选择/重训/benchmark 定义、稳健分方向与缺失处理、门槛比较符与 verdict 形状、交易数出口不改 `run_engine` 旧签名与 `engine_v2` 语义、确认集接线与 ledger 字段边界、声明层保持不动）；③ 契约锁 L1-L8 零改；④ 新类型独立命名 + 独立测试文件；基线记账 1994 / 175·0 / 377 / golden 25；⑤ TSP 数字属 T3 参考、P-064c 不夹带。
