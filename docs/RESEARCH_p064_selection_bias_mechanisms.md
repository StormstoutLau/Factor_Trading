# RESEARCH — P-064：选择偏差机制（§14 M1-M8）+ 嵌套 walk-forward 增量（Step 1）

> **批次**：P-064（承接 U-P051b-11「选择偏差机制（§14 M1-M8）落地批次」；任务来源 = [RESEARCH_p051b §14](RESEARCH_p051b_strategy_templates.md) + [APPENDIX_tsp_reuse_analysis P1-C](APPENDIX_tsp_reuse_analysis.md)）
> **日期**：2026-12-16
> **状态**：**Step 1-2 完成**（2026-12-16），放行 Step 3（范围 = P-064a 固定 N 最小集）。Step 1：E3 事实 **25** 条 @`f6eb4b0` + E2 探针 **4 组**（P01-P04）+ 外部来源 **11** 行（**10 T1** + 1 T3）；Step 2：独立只读子代理复审 **PASS-WITH-COMMENTS**（**0 P1 / 1 P2 / 11 P3**，全落回 §11；E3 25/25 命中、E2 P01/P02/P04 逐项一致、P03 结构一致、引用 11/11 命中）。
> **用户裁决（2026-12-16）**：**U-1 = B1c（三批）**——**P-064a** 固定 N 最小集（M1→M3 补齐→M7→M2，**先处理**）→ **P-064b** 嵌套 walk-forward + 证据行 / 稳健分 / 五项门槛 → **P-064c** 校正深化（M4/M5/M6/M8）；子批范围见 §1.4。
> **基线**：`f6eb4b0`（P-063 文档收口后的干净树）；collect **1975**（`pytest tests/ --collect-only -q -p no:cacheprovider` → `1975 tests collected in 30.28s`，E1，读取日 2026-12-16）
> **上游**：[PROGRESS §1.4 L204](PROGRESS.md)（U-P051b-11）／[RESEARCH_p051b §14](RESEARCH_p051b_strategy_templates.md)（M1-M8；§14.6 推荐最小集 M1→M3→M7→M2；§14.8 三条硬结论）／[APPENDIX_tsp_reuse_analysis P1-C](APPENDIX_tsp_reuse_analysis.md)（嵌套 walk-forward / purge / embargo / 三类证据行 / 稳健分 / 五项发布门槛）／[RESEARCH_u_p051b_8](RESEARCH_u_p051b_8_trials_multiple_testing.md)（既有 DSR 边界）／[DESIGN_p051c](DESIGN_p051c_strategy_lifecycle.md)（OOS 产出器 + 晋级门）
> **下游**：P-064a → [DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)（Step 3-4 完成）→ [IMPL_p064a](IMPL_p064a_selection_bias_fixed_n.md)（Step 5-6 完成）→ [CHECKLIST_p064a](CHECKLIST_p064a_selection_bias_fixed_n.md)（Step 7-10 完成，已提交 `eefb781`）→ P-064b → [RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)（Step 1-2）→ [DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)（Step 3-4）→ [IMPL_p064b](IMPL_p064b_nested_walk_forward.md)（Step 5-10 完成）→ [CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)（Step 7-10 完成；Step 10 审计 0 P1/0 P2/5 P3 全落回）；P-064c → [RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)（Step 1-2 完成；§8 补充调研 [RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md) 完成；U-P064c-1..9 已裁决）→ [DESIGN_p064c](DESIGN_p064c_calibration_deepening.md)（Step 3-4 完成；Step 4 反方复审 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回，放行 Step 5；零代码）→ [IMPL_p064c](IMPL_p064c_calibration_deepening.md)（Step 5-6 完成；Step 6 实施复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回，放行 Step 7；零代码）→ [CHECKLIST_p064c](CHECKLIST_p064c_calibration_deepening.md)（Step 7-10 完成；Step 8 PASS 0 P1/0 P2/3 P3 全落回，§11；Step 9 落码完成 24 passed / collect 2038 / 全量 2037+1 skipped / T-R 137 / golden 25，§10；Step 10 独立审查验收 PASS-WITH-COMMENTS 0 P1/2 P2/8 P3，§12；修复后复跑 §10.1）；契约回写 DESIGN §14 / IMPL §13；未提交）
> **契约**：SPEC_PROCESS L131（关键结论 **≥2 独立来源且 ≥1 T1**；每条来源标 **Layer + 日期 + 版本**；检索失败必须写**降级链**）｜F1 来源日期（ISO + 发布日/读取日）｜F2 来源版本（内部文件写 commit + 行号区间）｜F3 降级链（见 §9）｜**许可红线**：TSP 主体 MIT，但 Tivelo 自有实现为 **PolyForm Noncommercial 1.0.0**（商用需授权）→ **只学设计思想，不复制代码**。

---

## 1. 立项与范围

### 1.1 问题陈述

U-P051b-11 自 2026-11-23 建行、2026-11-27 因 TSP 参考落地路径明确上调 P2，登记两项互补诉求：

1. **选择偏差机制（§14 M1-M8）**：搜索越多、越自适应（尤其 LLM 闭环），"跑 N 个候选只报最好"产生的虚高越严重；§14.6 推荐先做固定 N 最小集（M1 有界假设类 → M3 试验账本 → M7 负对照 → M2 预注册与确认集），M4/M5/M6 在必须选冠军或改自适应搜索时再补；§14.5 估算全量 ~1130 行 + 60-80 测试（含 M4-M6 统计件）。
2. **TSP P1-C 嵌套 walk-forward 增量**：inner train 学/搜 → inner test 选候选 → outer train 重训 → outer test **仅一次**；purge（TSP 声明默认 30 交易日）+ embargo；逐折证据分 `selected` / `cross` / `benchmark` 三类；稳健分 `0.6×中位 + 0.4×最差`；发布门槛五项（≥2 有效折 / 正收益折 ≥2/3 / OOS Sharpe ≥0.5 / MDD 不劣于 −25% / 交易数 ≥60）；缺数据 fold 记 `skipped` + 原因、指标缺失返回 `null` 不显示为 0。TSP 参考为 **T3 文档声明级**（上游 `docs/mining.md` 不在仓内 → U-P062-1），不得作硬依据。

本仓既有能力与缺口（全部 E3/E2 取证见 §2/§3）：

- **已有**：DSR/PSR/SR0（`core/trials.py`，U-P051b-8）、search 登记 + 逐条 ledger（`core/trial_ledger.py` + `batch_backtest` 三入口 opt-in，P-062）、单层 walk-forward 切窗（`core/walk_forward.py`）、单次连续回测切段的 OOS 产出器（`core/oos.py`）、晋级门（`core/lifecycle.py`）、前视检测器 `core/lookahead.py`（U-TSP-1）。
- **缺**：无有界假设类（`param_schema` 仅现值，网格无上限）；无预注册/确认集；ledger 缺 provenance 字段（模型/prompt/code hash/data slice）；`evaluate_trials` 直接消费 `n_trials`（无 `N_eff`）；无 M5/M6 统计件；无 M7 负对照（P03：纯噪声数据仍得 `corrected=True` 且水印移除）；**无嵌套 walk-forward 执行器**（`WalkForwardEngine` 为空壳，`evaluate_strategy` 只切段不重训/不重选）；**滚动折 train 会覆盖前一折 test**（P01 实测重叠 15 日，无 embargo / 无折间隔离）；无三类证据行 / 稳健分 / 五项发布门槛；`validation.py` 的 `out_of_sample.used_in_this_run` 恒 False。

### 1.2 范围内（拟定，Step 3 裁决拆批）

- **机制层候选**：M1 有界假设类（`param_schema` 离散域 + 轮数/候选上限入 manifest）；M2 预注册 + 确认集保管（哈希、一次性）；M3 试验账本补齐（provenance 字段）；M4 有效试验数 `N_eff`；M5 不取最大（MCS / no-regret 集成 / DSR+SPA+winner's curse）；M6 自适应搜索 anytime-valid（e-process / online FDR）；M7 负对照 / 泄漏审计（泄漏 oracle + 安慰剂搜索 + 未来扰动）；M8 组织门禁（提议者≠评估者、人审、模型/prompt 钉死落盘）。
- **嵌套 walk-forward 增量**：inner/outer 嵌套语义；purge / embargo；`selected` / `cross` / `benchmark` 三类证据行；稳健分 `0.6×中位 + 0.4×最差`（权重可配置）；五项发布门槛；fold 缺数据 `skipped` + 原因、指标缺失 `null` 不显示为 0。
- **接线边界**：与既有 DSR（U-P051b-8）、ledger（P-062）、OOS 报告 / lifecycle 门（P-051c）、validation 声明（`core/validation.py`）、`core/lookahead.py`（U-TSP-1）的复用与零破坏面。

### 1.3 明确不在范围

P-046d（换手/TE）；U-VR-4（GATES.md）；U-UI-2..4；P-060c + G-P060-13；O-OA13-1..6；O-P062-1..4 / O-P062-6..9（**O-P062-5「有效独立试验数」与 M4 同源**，是否随本批承接留 Type-3 裁决，见 U-8）；PBO/CSCV 实现（U-P051b-8 已排除、`core/validation.py:29` 仍声明未覆盖，本批不因 §14 恢复）；DSR 公式重写；U-TSP-2 便携快照；U-TSP-3 时序断言；U-P051b-12..14。

### 1.4 子批拆分（U-1 用户裁决，2026-12-16：B1c 三批）

| 子批 | 范围 | 包含机制 / 交付 | 当前状态 |
|---|---|---|---|
| **P-064a** | **固定 N 最小集**（§14.6 推荐顺序 **M1 → M3 补齐 → M7 → M2**） | M1 有界假设类（`param_schema` 离散域 + 轮数/候选上限入 manifest）；M3 试验账本补齐（provenance 字段：`code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice` 等）；M7 负对照 / 泄漏审计（泄漏 oracle + 安慰剂搜索 + 未来扰动）；M2 预注册 + 确认集保管（哈希、一次性访问账本） | **已完成（Step 1-10 + RULE-5 异构复审；@`eefb781`）**；详见 [CHECKLIST_p064a §12](CHECKLIST_p064a_selection_bias_fixed_n.md) |
| **P-064b** | 嵌套 walk-forward 增量（TSP P1-C 思想） | inner/outer 嵌套；purge / embargo；`selected` / `cross` / `benchmark` 三类证据行；稳健分 `0.6×中位 + 0.4×最差`（可配置）；五项发布门槛；fold `skipped` + 原因、缺失 `null` | **已建行；Step 1-10 完成并提交 `0097f7a`（2026-12-16 用户授权）**：[RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)（Step 2 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回）→ [DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)（Step 4 反方复审 PASS-WITH-COMMENTS 0 P1/6 P2/8 P3 全落回）→ [IMPL_p064b](IMPL_p064b_nested_walk_forward.md)（Step 6 实施复审首轮 FAIL 1 P1/9 P2/P3 全落回 → 第 2 轮复验 **PASS 0 P1/0 P2**；P3 全落回）→ [CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)（Step 7-10 完成；Step 8 一致性 PASS；Step 9 TDD 20 passed；Step 10 独立审计 **PASS-WITH-COMMENTS 0 P1/0 P2/5 P3 全落回**）；新 `core/nested_walk_forward.py` 1029 行 + `core/oos.py` 加法 +71/−8 + 两测试 20 例（1960+393 行）；DV-3 真实引擎 `pv` 末尾重复快照处理（至多 1 条末日重复）；门禁终态 collect **2014** / 全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / lock 0 / 新模块覆盖 **98%** / golden **25** / T-R **117 passed**；§3.167；**已提交 `0097f7a` 并推送 `origin/master`（2026-12-16 用户授权）** |
| **P-064c** | 校正深化 | M4 `N_eff`（含逐 trial 收益序列落盘，G-4 / O-P062-5）；M5 不取最大（MCS / no-regret 集成 / SPA，三路线待裁决）；M6 anytime-valid（自适应搜索前置）；M8 组织门禁（provenance 随 M3 落地，其余流程约定） | **已建行；Step 1-2 完成（2026-12-16；Step 2 复审 PASS-WITH-COMMENTS 0 P1/0 P2/7 P3 全落回；零代码）**：[RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)——E3 事实 **25** 条 @`25c4ab2`（复审 25/25）+ E2 探针 **6** 组（复审独立重放一致）+ 外部来源 **17** 行（**17 T1**；S17 落回补源）+ K-1..K-7 + G-1..G-12 + B-1..B-9 + U-P064c-1..U-P064c-11；放行 Step 3；**§8 补充调研完成（2026-12-16）**：[RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（S18-S30 / Q1-Q3；§8.1 修订建议；零代码）；**U-P064c-1..9 已裁决（2026-12-16）= 采纳补充调研修订建议（§8.2）**，U-10/11 留 Step 3；**Step 3 DESIGN 完成（2026-12-16）**：[DESIGN_p064c](DESIGN_p064c_calibration_deepening.md)（D-1..D-14 / INV-1..INV-12 / 接口 18 / T-1..T-24；2 文件 24 例；目标 collect 2038 / mypy 178·0 / black 384；**Step 4 反方复审 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回（DESIGN §13），放行 Step 5**；零代码）；**Step 5 IMPL 完成（2026-12-16）**：[IMPL_p064c](IMPL_p064c_calibration_deepening.md)（C-1..C-5 / S0-S4 / 接口 18 / T-1..T-24 / §11 外部复用；**Step 6 复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回（IMPL §12），放行 Step 7**；零代码）；**Step 7 CHECKLIST 完成（2026-12-16）**：[CHECKLIST_p064c](CHECKLIST_p064c_calibration_deepening.md)（R1-R8/C1-C5/INV12/T24/L10/T-R10/G9/N8；§10-12 待回填；零代码）；**Step 8 一致性校验 PASS（2026-12-16）**（CHECKLIST §11：0 P1/0 P2/3 P3 全落回 F8-1..F8-3；机械校验 FAILS=0；放行 Step 9 TDD 落码）；**Step 9 TDD 落码完成（2026-12-16）**（C-1..C-5 落盘：`core/calibration.py` 706 行 / `agents/calibration_adapter.py` 152 行 / `core/trial_ledger.py` +7 / `batch_backtest/engine.py` +18 / 新测试 2 文件 24 例；S1 红 2 errors/exit 2 → S3 绿 24 passed；collect **2038** / 全量 **2037 passed + 1 skipped** / mypy **178·0** / black **384** / lint **3 kept** / lock exit 0 / 新模块覆盖 **93%·100%** / golden **25** 零重录 / T-R **137 passed**）；**Step 10 独立审查验收完成（2026-12-16）**：独立只读子代理 ADD 四阶段 + RULE-5 定点复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**——P2-1 非日期索引静默 epoch ns / P2-2 `li_ji` 整数阶跃放大 `n_eff` 已修（`_validate_ts_index` + `_snap_eigenvalues` 1e-9），P3-1 读侧 dtype 强制 / P3-2 bool 逐元素拒绝 / P3-4 manager 原始 kwargs 落回，P3-3 结果冻结承诺撤回并文档化，P3-5 补 T-3/T-5/T-10/T-11，P3-6..P3-8 文档化处置；修复后复跑全门禁绿（CHECKLIST §10.1：本批 24 passed / 全量 **2037 passed + 1 skipped** 317.94s / T-R **137** / collect **2038** / mypy **178·0** / black **384** / lint **3 kept** / lock 0 / 覆盖 **94%·100%** / golden **25**）；终态行数 771 / 154 / 919 / 867（2026-12-17 复核补丁后）；契约回写 DESIGN §14 / IMPL §13；U-P064c-10/11 已于 2026-12-17 关闭（RESEARCH_p064c §8.3 / DESIGN §15）；已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）；§3.168 |

> **子批边界**：P-064a 只做上表「P-064a」行；P-064b（嵌套 / purge-embargo / 证据行 / 门槛 / 稳健分）与 P-064c（M4-M6/M8）**不在 P-064a**（不夹带）。P-064a 与既有能力的关系：复用 P-062 `core/trial_ledger.py` / `batch_backtest` search 登记、U-P051b-8 `core/trials.py`（DSR 判定不变）、U-TSP-1 `core/lookahead.py`（oracle 臂候选复用）；不重写 DSR、不改 `core/oos.py` / `core/lifecycle.py` / `core/walk_forward.py` 的既有行为。

---

## 2. 本仓事实（E3 静态读码，绑定 `f6eb4b0`）

| # | 事实 | 位置 |
|---|---|---|
| **F-01** | `WalkForwardWindow` 5 字段（`train_start`/`train_end`/`test_start`/`test_end`/`window_index`）；`train_dates`/`test_dates` 用 `pd.date_range(..., freq="B")` **按工作日重建**，非真实交易日历 | `core/walk_forward.py:45-65` |
| **F-02** | `WalkForwardSplitter.__init__` 7 参（`dates`、`train_size=252`、`test_size=63`、`purge_gap=5`、`method="rolling"`、`step_size=None`、`min_train_size=None`）；校验仅正数（L138-147）+ 长度不足 warning（L149-151） | `core/walk_forward.py:111-151` |
| **F-03** | `split()` 几何：`test_start_idx = train_end_idx + 1 + purge_gap`、`test_end_idx = test_start_idx + test_size - 1`、`test_end_idx >= n_dates` 即 `break`、`current_idx += step_size`（默认 = `test_size`）；**仅 train→test 单向 purge，无 test 后 embargo，无 inner/outer 嵌套循环** | `core/walk_forward.py:153-205`（关键 `:184-188`、`:205`） |
| **F-04** | `WalkForwardResult` 仅 `window_results: list[dict]` + `agent_period_failures: int`；派生 `n_windows` / `total_return` / `avg_return` / `avg_sharpe` / `win_rate` / `to_dict`；**无稳健分、无三类证据行、无有效折数 / 正收益折占比 / 门槛判定** | `core/walk_forward.py:220-286` |
| **F-05** | `WalkForwardEngine` 为**空壳占位**：`_run_train_period` 只返回 `{period,start_date,end_date,n_days}`；`_run_test_period` 返回 `total_return: 0.0` / `sharpe_ratio: 0.0` 占位（注释「占位」「简化处理」）；无真实执行 | `core/walk_forward_engine.py:118-174`（`:169-171`） |
| **F-06** | `OOSReport` 9 字段（`aggregate` / `window_metrics` / `ic_series` / `warmup_days` / `decay` / `decay_reason` / `skipped_windows` / `oos_dates` / `initial_capital`）；`window_metrics` 为 `tuple[(label, MetricsResult)]`；**无 `robust_score` / 无 fold 证据类别 / 无 nested 元数据** | `core/oos.py:53-64` |
| **F-07** | `evaluate_strategy` 只调用 `run_engine` **一次**（L199，单次连续回测），再把同一条净值按窗口**切段**（`_segment` 定义 `core/oos.py:122-126`；调用循环 L210-233），标签 `w{i}_test` / `w{i}_train`；`len(seg) < 2` → 仅把 label 记入 `skipped_windows`（无原因分类字段）；默认 splitter `252/63/5`（L201-203） | `core/oos.py:166-233` |
| **F-08** | `decay` 仅由配对窗口 train/test Sharpe 均值算出（`abs(mean_is) < EPS_SHARPE(0.1)` → `insufficient_signal`）；aggregate = 串联各 test 段（`_chain_segments` 定义 `core/oos.py:156-163`；aggregate / decay 计算段 L235-256）；**无「胜出候选在其他折补评」（cross）路径、无 benchmark 证据行** | `core/oos.py:235-260` |
| **F-09** | `to_evidence` 只做字段搬运 → `StageEvidence(source, metrics, is_metrics=None, window_metrics, ic_series, paper_days, paper_trades, current_drawdown, warmup_days, is_oos_decay, account_total)` | `core/oos.py:275-297` |
| **F-10** | `StageEvidence` 11 字段；`ReadinessCriteria` 7 参（`oos_sharpe_min=0.8`、`oos_max_drawdown_max=0.25`、`is_oos_decay_max=0.5`、`paper_days_min=20`、`paper_trades_min=50`、`ic_min=0.02`、`ic_lookback=60`）；**无折数 / 正收益折占比 / 稳健分 / 交易数发布门槛字段**（且 `oos_sharpe_min` 0.8 vs TSP 声明 0.5、`paper_trades_min` 50 vs 60） | `core/lifecycle.py:102-138` |
| **F-11** | `evaluate_gate` 四值决策：序 0-3 立即返回（RETIRED / PAPER source 门 / metrics `None`→HOLD / sharpe<0→catastrophic / drawdown>2×max→catastrophic，`core/lifecycle.py:241-257`），`is_oos_decay=None` 只向 `reasons` 追加 `insufficient_signal` 而非立即返回（L265-266），最终统一返回（L294-296）；**不消费 `selected`/`cross`/`benchmark` 证据类别，无稳健分，无 fold 级门禁** | `core/lifecycle.py:231-296` |
| **F-12** | `TrialsContext` 6 标量（`search_id`/`n_attempts`/`n_trials`/`trial_sharpe_ratio_mean`/`trial_sharpe_ratio_std`/`annualization_days`）；`evaluate_trials` 直接以 `context.n_trials` 调 `expected_max_sharpe_ratio`（L269）——**无 `N_eff` 修正**；判定表 `n_trials==0` fail-safe（L243-244）、`n_attempts==1` → `none_single_trial`（L246-256）、`n_trials==1` → `insufficient_trials` 保留水印（L258-267） | `core/trials.py:54-68, 228-282`（`:269`） |
| **F-13** | `TrialRecord` 12 字段（`search_id`/`param_id`/`params`/`status`/`sharpe`/`error_kind`/`error_message`/`param_applied`/`param_fingerprint`/`output_dir`/`started_at`/`finished_at`）；`status ∈ {success, failed}`、`error_kind ∈ {exception, no_snapshots, invalid_returns, unknown}`；**无 `code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice` / 确认集标记**（M3 仅部分覆盖；M8 字段缺失） | `core/trial_ledger.py:28-34, 140-155` |
| **F-14** | `SearchOptions` 5 字段（`search_id`/`ledger_dir`/`isolate_outputs=True`/`prefix="search"`/`resume=False`）；`TrialLedger` 拒绝已存在 ledger（重复 / 崩溃残留即抛 `ValueError`，提示「resume 未实现，见 O-1」） | `core/trial_ledger.py:128-137, 172-187` |
| **F-15** | `run_param_grid(..., search=SearchOptions)` 已接 search 登记（P-062）：`product(*param_values)` 全枚举 → `_run_search` 两阶段（逐组合真实跑 → 汇总 μ/σ → `TrialsContext` 回填（L422-446）→ finalize（L448-460）；完整实现 L296-474）；`search.resume=True` → `NotImplementedError`（L307-308）；空 units → `ValueError`（L309-310）；**参数网格无候选数 / 轮数上限，无预注册哈希，无确认集** | `batch_backtest/engine.py:178-223, 296-474`（`:307-310`） |
| **F-16** | `StrategyMeta.param_schema: dict[str, Any]` 仅策略元数据字段；四模板均填 `param_schema=asdict(config)`（**当前配置值快照，不是可枚举离散域 / 上下界 / 轮数声明**） | `core/strategy.py:75-82`；`strategies/grid.py:60`、`strategies/trend.py:47`、`strategies/momentum.py:52`、`strategies/mean_reversion.py:49` |
| **F-17** | `PluginEntry.config_schema: Optional[dict[str, Any]]` 仅作「验证和文档」可选 schema，非「可枚举域」语义；`Strategy` Protocol 仅 `meta` + `generate_signals`，无候选枚举协议 | `core/registry.py:30-44, 60-85`；`core/strategy.py:129-135` |
| **F-18** | `build_validation_declaration`：`multiple_testing` 6 键（`corrected`/`n_trials`/`n_attempts`/`method`/`dsr`/`search_id`，L82-93）；`out_of_sample.used_in_this_run` **恒 False**（L104-107）；`WALK_FORWARD_AVAILABLE=True`（L24）；`KNOWN_LIMITATIONS` 5 条（L28-43，含「仅覆盖 DSR，未覆盖 p 值族 FWER/FDR 与 PBO/CSCV」）；**无声明的嵌套 / walk-forward 执行字段** | `core/validation.py:19-43, 54-112` |
| **F-19** | `core/` 全域词边界 grep `\bn_eff\b|\bpbo\b|\bcscv\b|\bembargo\b|\bplacebo\b|\bnested\b` → 仅 `core/validation.py:29` 限制文案命中（PBO/CSCV）；**无任何实现**；`robust` / 稳健分在 `core/oos.py` 零命中 | `Grep core/` @`f6eb4b0` |
| **F-20** | `evaluate_strategy` 的权重矩阵由 `BacktestAdapter.views_from_data(..., history_window=warmup)` 一次生成（L189-199），窗口只切净值、**不重算信号 / 不重训** → 严格说不是逐折样本外（同一全样本信号序列被各折切段评估） | `core/oos.py:186-233` |
| **F-21** | `tests/test_walk_forward.py` **6 例**（切窗 5 + 期间枚举 1；`TestWalkForwardSplitter` 5 例）只覆盖 rolling / expanding / purge（断言 `(test_dates[0]-train_dates[-1]).days >= 10`）/ 相邻 test 不重叠 / 日期不足空；**无「train 与前一折 test 不重叠」断言**（该重叠在 P01 实测到） | `tests/test_walk_forward.py:29-135` |
| **F-22** | `tests/test_p051c_oos.py` fixture：`PERIODS=120`、`MIN_HISTORY=9`、`WARMUP=10`、`splitter(40/20/2)` → 3 窗 | `tests/test_p051c_oos.py:3, 32-34, 130` |
| **F-23** | `WalkForwardEngine` / `WalkForwardResult` 与 `OOS` / `lifecycle` 的既有测试面：`tests/test_p051c_{oos,lifecycle,end_to_end,virtual_account}.py`、`tests/test_walk_forward_engine.py`（6 例，直接覆盖 F-05 空壳引擎）、`tests/test_golden_baseline.py`（该文件 collect 9 例 = 7 golden + 2 元测试；`-k golden` 全仓选择器计数 25 例，跨文件） | `Glob tests/` @`f6eb4b0` |
| **F-24** | 既有 DSR 纯函数可复用：`EULER_MASCHERONI`（L22）、`MIN_PSR_OBSERVATIONS=3`（L23）、`expected_max_sharpe_ratio`（L118）、`probabilistic_sharpe_ratio`（L153）、`deflated_sharpe_ratio`（L185）、`_validate_context`（L199） | `core/trials.py:22-23, 118-225` |
| **F-25** | `core/lookahead.py` 已存在（U-TSP-1 交付，2026-12-02）；`core/oos.py` 的 `run_engine` 用临时目录 + `write_manifest=False` + `invariant_mode="off"` + `day_error_mode="off"`，`initial_capital < 1e6` 抛 `LifecycleError` | `core/lookahead.py`（存在）；`core/oos.py:74-110` |

### 2.1 契约锁清点（本批潜在影响面）

| 锁 | 位置 | 现状断言 | 本批可能处置 |
|---|---|---|---|
| L1 | `tests/test_u_p051b_8_trials_multiple_testing.py` | `TrialsContext` 6 标量 / 判定表 / 7 键 `additional_info["trials"]` / DSR 数值 | **保持**（若 M4 接 `N_eff`，须加法式新字段或新函数，不改 6 标量语义） |
| L2 | `tests/test_p051c_oos.py`（11 例） | `OOSReport` 9 字段 / 标签 `w{i}_test`/`w{i}_train` / decay / skipped | **保持**（嵌套执行器另立新 API；既有切段路径零改） |
| L3 | `tests/test_p051c_lifecycle.py` | `StageEvidence` 11 字段 / `ReadinessCriteria` 7 参及默认值 / 四值决策序 | **保持或加法**（五项 TSP 门槛建议另立类型，不直接改默认阈值，见 B5） |
| L4 | `tests/test_walk_forward.py`（6 例） | rolling / expanding / purge / test 不重叠 | **保持**（purge/embargo 新语义另立或加法默认不变） |
| L5 | `tests/test_validation_declaration.py` | `known_limitations` 5 条 / `multiple_testing` 6 键 / `out_of_sample` 形态 | **保持或加法**（声明新增字段须同步该测试，U-11） |
| L6 | `tests/test_a13_research_watermark.py` | 水印 8 行真值表 + per-run 无 banner | **保持**（`corrected` 语义不变；负对照是否影响水印口径见 B6/U-11） |
| L7 | `tests/test_p062_search_trial_registration.py`（16 例） | ledger JSONL/CSV/summary 字段、backfill 5 键、T-10 隔离 | **保持或加法**（`TrialRecord` 加 provenance 字段会影响 CSV 列断言，见 B9） |
| L8 | `tests/test_golden_baseline.py` | 文件 9 例；`-k golden` 全仓 25 例固定面 | **安全**（嵌套 / 负对照不进主回测 golden 面） |
| L9 | 门禁计数 | collect **1975** / black 373 / mypy 173 | **增量可对账** |

---

## 3. E2 探针（2026-12-16 实测；脚本 `%TEMP%\p064_step1\probe_p064.py`，仓内零写入）

### P01 — WalkForwardSplitter 窗口几何与 purge 语义

- **场景理由**：F-02 / F-03 只给出公式；需实测窗口几何、尾部丢弃、**折间是否重叠**与 purge 的单位（索引步 vs 日历日），才能判断能否直接承载「内/外折隔离」。
- **夹具**：`dates = pd.bdate_range("2024-01-02", periods=300)`；`train_size=60`、`test_size=20`、`purge_gap=5`。
- **读数**：`n_splits=11`；w0 train idx `(0,59)` test `(65,84)`，中间跳过 idx 60-64 共 **5 个交易日**（索引步差 5；日历天差 8；探针印 `gap_days_between=5`——实际为索引步，Step 2 P3-11 已注）；w1 train `(20,79)` test `(85,104)`；w2 train `(40,99)` test `(105,124)`；`last_test_end_idx=284 of 299`、`unused_tail=15`；`init_params=['self','dates','train_size','test_size','purge_gap','method','step_size','min_train_size']`；`window_fields=['train_start','train_end','test_start','test_end','window_index']`；**`w1.train ∩ w0.test` 重叠日数 = 15**；expanding `n_splits=11`，首/末窗 `train_start` 均为 `2024-01-02`。
- **结论**：现有 splitter 只有「train→test 单向 purge」；`step_size = test_size` 时 **滚动折的 train 会覆盖前一折 test（重叠 15 日）**，无 embargo、无折间互斥；末尾不足一窗的 15 个交易日被 `break` **静默丢弃**（`unused_tail=15`）。嵌套 walk-forward 若直接复用，必须新增折间隔离 / embargo / 尾部策略（G-10）。

### P02 — evaluate_strategy 的 OOS 产出形态与调用次数

- **场景理由**：F-07 断言"单次 `run_engine` + 切段"，还需运行时确认字段集、窗口标签、是否含 nested / robustness 字段，以及 `run_engine` 实际调用次数。
- **夹具**：`dates = pd.bdate_range("2024-01-02", periods=120)`；12 标的（`000001..000012`；`close=(10+rank)*(1+0.0004+0.0004*rank)^steps*(1+0.05*sin(2π·steps/20))`，high/low=1.02/0.98 倍）；`factor_value` 全 1；成本全 0；`min_history=9`；`WalkForwardSplitter(train_size=40, test_size=20, purge_gap=2)`；固定等权重策略；`run_engine` 以 monkeypatch 计数。
- **读数**：`run_engine_calls=1`；`OOSReport_fields=['aggregate','window_metrics','ic_series','warmup_days','decay','decay_reason','skipped_windows','oos_dates','initial_capital']`；`aggregate.sharpe_ratio=4.92238228588419`；`window_metrics_len=6`，labels `['w0_test','w0_train','w1_test','w1_train','w2_test','w2_train']`；`skipped_windows=()`；`decay=0.02013215481686083`；`decay_reason=''`；`len(oos_dates)=60`；**`has_robustness=False`；`has_nested=False`**。
- **结论**：当前 OOS 评估 = **一次全样本回测后按窗切段**，不是逐折重训 / 重选；无 inner/outer、无稳健分、无三类证据行、无 fold 门禁结果。

### P03 — 现有 ledger/trials 字段 + 安慰剂噪声数据读数（核心负对照）

- **场景理由**：M3 / M7 现状需运行时确认；尤其要检验「**纯噪声数据 + 参数网格搜索**」在现行 DSR 接线下的输出——若流程有选择偏差防护，噪声上不应出现「已校正且无水印」的静默放行。
- **夹具**：`rng = np.random.default_rng(20261216)`；`dates = pd.bdate_range("2024-01-02", periods=60)`；4 标的 `000001..000004`；`rets = rng.normal(0.0, 0.01, (60,4))` → `prices = 10 * np.cumprod(1+rets, axis=0)`；随后同一 RNG `factor_random = rng.normal(size=(60,4))`；`BacktestConfig(factor_files=["factor_random.pkl"], optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0), rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3), initial_capital=1_000_000.0, write_manifest=False)`；`run_param_grid({'target_count':[1,2,3]}, search=SearchOptions(search_id='probe-placebo', ledger_dir=...))`。
- **读数**：
  - `TrialRecord_fields` 12 项、`TrialsContext_fields` 6 项（同 F-13 / F-12）；
  - `summary={'search_id':'probe-placebo','n_attempts':3,'n_trials':3,'n_success_but_invalid':0,'status':'completed'}`；
  - 三条 `additional_info["trials"]` 均为 `{'search_id':'probe-placebo','n_attempts':3,'n_trials':3,'sr0':0.09831498221406304,'dsr':…,'method':'dsr','corrected':True}`，`dsr` 分别 `0.0003298843917574762` / `0.0009017831520894387` / `0.020331831912384326`；
  - 三条 `watermark_required` 均为 `False`（`noise_trials_corrected=True`）。
- **结论**：现行流程在**纯噪声**上照常产出 `corrected=True` 并移除水印（DSR 数值接近 0 说明统计上不显著，但 `corrected` 布尔只表"流程已校正"，**系统没有负对照 / 泄漏 oracle / 安慰剂搜索来检验"流程是否会产生假 alpha"**）→ M7 缺位；ledger 字段缺 provenance（G-3 / G-7）。
- **夹具噪声披露**：探针输出含 universe 快照缺失降级 warning 与 BUY 现金不足整单跳过日志（夹具数据所致），不影响上述读数。

### P04 — WalkForwardEngine 空壳运行结果

- **场景理由**：F-05 之外需确认运行结果形态（是否真的全为占位 0.0），以判定能否作为嵌套执行底座。
- **夹具**：`dates = pd.bdate_range("2024-01-02", periods=100)`；`WalkForwardSplitter(train_size=20, test_size=10, purge_gap=0)` → `n_windows=8`；`WalkForwardEngine(base_engine_class=object, splitter=sp, config=object()).run(agents=None)`。
- **读数**：`n_windows=8`；`window_results` 前两条 `{'window_index':0,'total_return':0.0,'sharpe_ratio':0.0}` / `{'window_index':1,'total_return':0.0,'sharpe_ratio':0.0}`；`avg_sharpe=0.0`、`win_rate=0.0`。
- **结论**：`WalkForwardEngine` 为空壳占位，**不可**作为嵌套/逐折执行底座；新执行器须基于 `core/oos.py` 的 `run_engine` 路径另立（B2）。

---

## 4. 外部来源清单（F1 日期 / F2 版本 / Layer）

| # | 来源 | Layer | 日期（发布 / 读取） | 版本 / 标识 | 用于 |
|---|---|---|---|---|---|
| **S1** | Cawley, G. C. & Talbot, N. L. C.，「On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation」，*JMLR* 11(70):2079−2107 | **T1**（JMLR 官方论文页） | 发布 **2010**（月份未取证，页/bib 只给年份）／读取 **2026-12-16** | JMLR v11 (2010)，页面 `jmlr.csail.mit.edu/papers/v11/cawley10a.html` | K-1（模型选择过拟合 + 后续评估选择偏差） |
| **S2** | scikit-learn 官方文档示例「Nested versus non-nested cross-validation」 | **T1**（官方文档） | 发布日未取证／读取 **2026-12-16** | stable（页面未标版本 → 记 `stable`） | K-1（inner 选参 / outer 估计泛化误差；非嵌套 CV 最大化参数产生乐观偏倚） |
| **S3** | skfolio 官方文档「Model Selection」（user guide） | **T1**（官方文档） | 发布日未取证／读取 **2026-12-16** | stable（页面未标版本 → 记 `stable`） | K-2 / K-7（Purge / Embargo 定义；CPCV 多路径） |
| **S4** | López de Prado, M.，*Advances in Financial Machine Learning*，Wiley | **T1**（出版社官方页 / 目录级） | 发布 2018-02／读取 **2026-12-16** | ISBN 978-1-119-48208-6（目录命中：7.4 Purged K-Fold CV p.105 / 7.4.2 Embargo p.107 / 12.4 Combinatorial Purged CV p.163） | K-2 / K-7（purge + embargo 章节、交叉验证回测章） |
| **S5** | Hansen, P. R.，「A Test for Superior Predictive Ability」，*Journal of Business & Economic Statistics* 23(4):365−380 | **T1**（Taylor & Francis 元数据 / 摘要级） | 发布 **2005-10**／读取 **2026-12-16** | DOI `10.1198/073500105000000063` | K-4（SPA 检验出处） |
| **S6** | Bailey, D. H. & López de Prado, M.，「The Deflated Sharpe Ratio…」，*JPM* 40(5):94−107 | **T1**（上批复用；P-062 Step 2 全文抽取已验证） | 发布 2014-09-30／上批读取 2026-12-15，本批复用 **2026-12-16** | DOI `10.3905/jpm.2014.40.5.094` | K-3 / K-4（DSR：按试验数与离散度校正） |
| **S7** | Bailey, Borwein, López de Prado, Zhu，「Pseudo-Mathematics and Financial Charlatanism…」，*Notices of the AMS* 61(5):458 | **T1**（上批复用 Crossref 元数据） | 发布 2014-05-01／上批读取 2026-12-15，本批复用 **2026-12-16** | DOI `10.1090/noti1105` | K-3 / K-4（PBO / 回测过拟合；**仅界定范围，不实现**） |
| **S8** | Harvey, Liu, Zhu，「… and the Cross-Section of Expected Returns」，*RFS* 29(1):5−68 | **T1**（上批复用 Crossref 元数据） | 发布 2015-10-09／上批读取 2026-12-15，本批复用 **2026-12-16** | DOI `10.1093/rfs/hhv059` | K-3 / K-4（多因子搜索的多重检验压力） |
| **S9** | arXiv 2608.27734v1「What survives honest evaluation?…」（LLM 策略发现评估） | **T1**（上批复用，preprint 全文 HTML 读取） | 页内 2026-08-27／上批读取 2026-12-15，本批复用 **2026-12-16** | arXiv `2608.27734v1` | K-5（泄漏 oracle：高 SR 仍通过 DSR/PBO 的警示；trial ledger + deflate） |
| **S10** | TSP `docs/mining.md` 嵌套 walk-forward 声明（**转引**：[APPENDIX_tsp_reuse_analysis §3 P1-C](APPENDIX_tsp_reuse_analysis.md)） | **T3**（二手声明级；上游原文 `docs/mining.md` 不在仓内 → U-P062-1） | 2026-11-27 建档／本批复核 **2026-12-16** | 未回读原文 | 仅作设计参考（K-2 / K-7 的应用参考，不作硬依据） |
| **S11** | Varma, S. & Simon, R.，「Bias in error estimation when using cross-validation for model selection」，*BMC Bioinformatics* 7:91 | **T1**（BMC 官方页 + Crossref 元数据，摘要全文读取） | 发布 2006-02-23（online）/ 印刷 2006-12／读取 **2026-12-16** | DOI `10.1186/1471-2105-7-91` | **K-1**（独立 T1：嵌套 CV 几乎无偏；非嵌套调参后 CV 误差显著偏倚） |

> **F1 纪律**：所有行含 ISO 日期并区分发布日 / 读取日；S1 月份未取证（按证据写年份）、S2/S3 发布日未取证、S4 目录级 / S5 摘要级（原文未逐页回读）、S10 为 T3 转引——均如实标注（Step 2 P3-7 已修）。
> **F2 纪律**：仓内事实写 `文件:行号` + commit `f6eb4b0`；外部写版本号 / DOI / ISBN / arXiv ID。

---

## 5. 关键结论（每条 ≥2 独立来源，≥1 T1）

> **独立性口径（Step 2 P2-1 落回）**：K-1 的「嵌套验证防选择偏差」由 **S1（Cawley & Talbot，同行评审 T1）+ S11（Varma & Simon，BMC 同行评审 T1，独立团队/独立 Journals）** 两条独立一级来源支撑；**S2** 是 scikit-learn 官方示例、内容明引 Cawley & Talbot（`See Cawley and Talbot [1]…`）→ **不计独立来源**，仅作官方文档转述佐证；**S3** 页面全文无 nested/inner/outer 表述 → **只支撑验证方案存在性（WalkForward/CPCV）**，不计 K-1 独立支撑。S4 为出版社目录级命中（章节标题已核，正文细节未回读）。S5 为元数据 / 摘要级。S10 为 T3，仅作参考不作硬依据。

- **K-1 嵌套验证（inner 选模 / outer 评估）是防止「用同一 CV 调参又报告」产生选择偏差的标准做法**。S1 论文标题与摘要即「模型选择过拟合与后续性能评估中的选择偏差」；S11 摘要原文：「The nested CV procedure reduces the bias considerably and gives an estimate of the error that is very close to that obtained on the independent testing set」、结论「A nested CV procedure provides an almost unbiased estimate of the true error」；S2 官方示例原文：「Choosing the parameters that maximize non-nested CV biases the model to the dataset, yielding an overly-optimistic score」；inner loop「the score is approximately maximized by fitting a model to each training set」、outer loop「generalization error is estimated by averaging test set scores over several dataset splits」（S2 为同命题官方文档转述，已披露非独立）。→ 本仓需在评估器中实现 inner 选候选、outer 仅评估一次的嵌套语义（G-9）。
- **K-2 金融时序交叉验证必须 purge（剔除标签时间与测试重叠的观测）+ embargo（剔除测试集之后紧邻观测，防序列相关泄漏）**。S3 原文：Purging「removing from the training set all observations whose labels overlapped in time with those labels included in the testing set」；Embargoing「removing from the training set observations that immediately follow an observation in the testing set, since financial features often incorporate series that exhibit serial correlation (like ARMA processes)」；S4 目录命中 7.4 A Solution: Purged K-Fold CV（p.105）/ 7.4.2 Embargo（p.107）/ 12.4 Combinatorial Purged CV（p.163）。→ 本仓现有 splitter 仅 train→test 单向 purge 且滚动折 train 覆盖前折 test（P01），须新增折间隔离 / embargo 语义（G-10）。
- **K-3 搜索试验数 N 与结果的离散度必须被记账并进入校正；否则「只报最优」系统性高估表现**。S6（DSR：按试验数 N 与试验 Sharpe 离散度计算 SR₀ 再校正）；S8（多因子搜索下多重检验门槛）；S9（trial ledger 逐次记录 + 按试验数与 Sharpe 离散度对每个报告臂 deflate）；S7（回测过拟合使 OOS 表现恶化）。→ ledger 必须可复算 N 且含全部尝试；现行 P-062 ledger 可做基础 N，但缺 provenance（G-3）。
- **K-4 「选但校正」（DSR/SPA）是必要而非充分；替代路线（报全集 / MCS 存活集 / 集成）各有代价，必须显式选路**。S6（DSR 提供单策略校正显著性）；S5（SPA 检验「是否优于基准预测」）；S8（多重检验压力）；S7（即使校正，PBO 仍可量化过拟合概率）。→ M5 的三条路线（MCS / no-regret 集成 / DSR+SPA+winner's curse）须在 Step 3 裁决是否纳入及优先级；本批可先保留接口、不实现统计件。
- **K-5 没有负对照（泄漏 oracle / 安慰剂搜索 / 扰动）就无法证明机制真的生效；高 SR 不能自证无泄漏**。S9（摘要原文：一个故意泄漏的 oracle 以 Sharpe 35「survives Deflated Sharpe and probability-of-backtest-overfitting testing completely」——高 SR 可完全通过 DSR/PBO 检验的警示）；S7（过拟合与选择偏差可用 PBO 量化而不是靠叙事排除）；本仓 E2 **P03**（纯噪声数据 + 网格搜索仍得 `corrected=True` 且水印移除，系统无任何"流程有效性"检测）→ M7 的 oracle + 安慰剂用例是必要交付物（G-7）。
- **K-6 本仓现有 OOS 评估不是嵌套执行、且滚动折存在折间重叠，直接复用会把「折内泄漏」带入选择流程**。S3（embargo 定义，防测试后紧邻观测进入训练）；S4（Purged K-Fold / Embargo 章节）；本仓 E3 F-03 / F-07 / F-20 + E2 **P01**（w1.train 与 w0.test 重叠 15 日）与 **P02**（`run_engine_calls=1`，单次全样本回测切段）→ 「嵌套 + purge/embargo + cross 补评」须作为独立增量设计（G-9 / G-10）。
- **K-7 多折路径的稳健评估（中位 + 最差加权 / 多路径分布）比单一路径 OOS 更稳健，但具体权重与阈值是工程选择，不得把 TSP 声明当硬依据**。S3（CPCV 产生多个 train/test 组合 → multiple testing paths）；S4（目录命中 12 Backtesting through Cross-Validation p.161）；本仓 E3 F-04 / F-06（`WalkForwardResult` 只有均值/胜率，`OOSReport` 只有 aggregate + 逐窗 metrics，无稳健分）+ S10（T3 声明：稳健分 `0.6×中位 + 0.4×最差`、五项门槛，仅参考）。→ 稳健分与门槛落为可配置参数并有仓内自己的默认值，不直接照抄 T3 数字（U-4）。

> **单源/降级使用约束**：S4 为目录级（章节标题命中，正文未回读）→ K-2 / K-7 的"章节存在性"可引，具体条款细节不得当共识引用；S5 为元数据/摘要级 → K-4 只引"SPA 检验存在性"，不引其公式；S10 为 T3 → 只作设计参考，不得作 DESIGN 硬依据。

---

## 6. 缺口（G-1..G-14）

| # | 缺口 | 证据 | 级别（调研判定） |
|---|---|---|---|
| **G-1** | 无有界假设类：`param_schema` 仅当前值、网格无候选数/轮数上限、无「从 manifest 枚举全部候选」能力（§14.6 验收①） | F-15 / F-16 / F-17 | P2 |
| **G-2** | 无预注册 + 确认集保管（M2）：无「假设类 + N 预算 + 指标 + 确认集区间」哈希 manifest，无确认集一次性访问控制/审计 | F-14 / F-15（无字段）；全仓无 prereg 实现 | P2 |
| **G-3** | 账本缺 provenance：`TrialRecord` 12 字段无 `code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice`（M3 部分覆盖、M8 字段缺失） | F-13 | P2 |
| **G-4** | 无 `N_eff`（M4）：`evaluate_trials` 直接用 `n_trials`（`:269`）；ledger 不存逐 trial 收益序列（仅标量 Sharpe）→ 相关性口径不可算（与 O-P062-5 同源，是否随批承接见 U-8） | F-12 / F-13 / `core/trials.py:269` | P2 |
| **G-5** | 无 M5 备选：无 MCS / no-regret 集成接线 / SPA（core 词边界 grep 无实现） | F-19 | P3（可延后） |
| **G-6** | 无 M6 anytime-valid（e-process / online FDR） | F-19；无自适应搜索闭环 | P3（自适应场景前置） |
| **G-7** | 无 M7 负对照 / 泄漏审计 harness；纯噪声数据仍 `corrected=True` 且无水印；`core/lookahead.py`（U-TSP-1）是"数据/信号前视检测器"，非"选择流程有效性负对照"（复用边界见 B6 / U-10） | P03；F-25 | **P1（§14.8 硬结论 3）** |
| **G-8** | 无 M8 组织门禁：无「提议者≠评估者」、无模型/prompt 钉死字段、registry 无审核态 | F-13 / F-17 | P3 |
| **G-9** | 无嵌套 walk-forward：`evaluate_strategy` 单次 run + 切段（不是逐折重训/重选）；`WalkForwardEngine` 空壳；无 inner/outer | F-05 / F-07 / F-20 / P02 / P04 | **P1** |
| **G-10** | purge/embargo 语义不足：仅 train→test 单向 purge（默认 5 交易日 vs TSP 声明 30）；无 test 后 embargo；滚动折 train 覆盖前折 test（P01 重叠 15 日）；`purge_gap` 按索引步计（测试以日历日断言） | F-02 / F-03 / F-21 / P01 | **P1** |
| **G-11** | 无 cross 补评 / 三类证据行 / 稳健分 / 五项发布门槛：`OOSReport` 9 字段、`StageEvidence` 11 字段、`ReadinessCriteria` 7 参、`WalkForwardResult` 均无对应字段 | F-04 / F-06 / F-08 / F-10 / F-11 | **P1** |
| **G-12** | 声明层无嵌套/OOS 执行字段：`out_of_sample.used_in_this_run` 恒 False；无 nested 声明键；改动可能牵连 L5/L6 契约锁 | F-18 | P2 |
| **G-13** | fold 缺数据/指标缺失口径不完整：`skipped_windows` 只有 label、`decay_reason` 2 值；`WalkForwardEngine` 占位 0.0 违反"缺失不显示为 0" | F-05 / F-07 / F-08 / P04 | P2 |
| **G-14** | 尾部数据静默丢弃：P01 `unused_tail=15` 无提示；TSP 语义要求 fold 缺数据记 `skipped` + 原因 | P01 | P3 |

---

## 7. 方案矩阵（Step 3 裁决输入；此处仅列候选与调研倾向，**非裁决**）

### B1 范围与拆批

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B1a** | 单批全量：M1-M8 + 嵌套 walk-forward | 触及 `core/trials.py` / `trial_ledger.py` / `oos.py` / `walk_forward.py` / `lifecycle.py` / `validation.py` / `batch_backtest` / strategies；规模最大（§14.5 估 ~1130 行 + 60-80 测试，且不含嵌套增量）；契约锁面 L1-L7 全线 | 不推荐（风险集中、难以单轮收敛） |
| **B1b** | 拆两批：P-064a 固定 N 最小集（M1+M3 补齐+M7+M2）→ P-064b 嵌套 walk-forward（purge/embargo + 三类证据行 + 稳健分 + 五项门槛）；M4/M5/M6/M8 延后 | 每批可独立闭环；a 的候选枚举/账本是 b 的地基；但 a 仍含 4 机制，b 含执行器重写 | **可行，与 B1c 并列**；顺序先 a 后 b（与 §14.6 同向） |
| **B1c** | 拆三批：P-064a 固定 N 最小集（M1→M3 补齐→M7→M2）→ P-064b 嵌套 walk-forward + 证据行 + 稳健分 + 五门槛 → P-064c 校正深化（M4/M5/M6/M8） | 批次最细、风险最低；批次数多、每批都需完整十步流程 | **倾向（默认建议）** |
| **B1d** | 单批只做固定 N 最小集（§14.6：M1→M3→M7→M2），嵌套不立项 | 最快落地固定 N 风控；U-P051b-11 的核心 TSP 增量（嵌套）被延后 | 备选（若用户优先"先堵选择偏差"） |

> 调研倾向：**B1c（三批）**，但**排序可议**——若用户优先 TSP P1-C 的嵌套评估器，可交换 a/b 顺序（先嵌套后固定 N）；该顺序本身列入 U-1 由 Step 3 裁决。理由：M1（候选可枚举）+ M3（N 可复算）+ M7（机制有效证明）是其他任何机制（含嵌套 fold 内的候选选择）的使能前提；嵌套是评估器增量，与机制层的耦合点恰在候选枚举与账本。
>
> **裁决落回（2026-12-16，用户）**：**U-1 已关闭 = B1c 三批**，按默认顺序执行——**先 P-064a 固定 N 最小集**（M1→M3 补齐→M7→M2），P-064b / P-064c 依次后续；子批边界见 §1.4。

### B2 嵌套执行器落点

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B2a** | 扩展 `core/oos.py` 新增嵌套评估函数（复用 `run_engine` / `BacktestAdapter` / `compute_metrics` / `_segment`），保留 `evaluate_strategy` 零改动 | 复用现有单次回测基建；inner/outer 需多次调用 `run_engine`（成本 O(folds×candidates)），且现有 `run_engine` 走临时目录写文件（I/O 成本需评估） | **可行**（最小改动面） |
| **B2b** | 复用/复活 `WalkForwardEngine` | 现为空壳、agent 体系与 V2 引擎接口陈旧，重写成本高 | 不推荐 |
| **B2c** | 新建 `core/nested_oos.py`（或 `core/selection.py`）独立模块，纯函数 + 薄执行器 | 文件数+1（mypy 面+1）；与 `oos.py` 的 `_segment`/`run_engine` 需公开化或复制 | **倾向**（隔离新语义，零破坏 L2/L4） |

### B3 purge / embargo 语义

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B3a** | 扩展 `WalkForwardSplitter`：加 `embargo=0` 参数 + 折间不重叠约束 | 改既有类可能影响 L4（5 例断言）；行情 `step_size < train_size` 时折间重叠的语义要定义 | 可行但需保默认零漂移 |
| **B3b** | 新建 `PurgedSplitter`（或 nested splitter）独立类，旧类零改 | 新增类/文件；旧类与新的语义差异需文档化 | **倾向**（保 L4） |
| **B3c** | 仅嵌套评估器内部切片时做 purge/embargo，不改任何 splitter | 改动最小；但切窗逻辑与 splitter 语义分裂，易两套口径 | 备选 |

> 注意：**TSP 默认 purge 30 交易日为 T3 声明**（S10），不得直接照抄成默认值；本仓现有默认 5 交易日（F-02）。新默认值须 Step 3 结合本仓数据频率与标签期限裁决（U-3）。

### B4 三类证据行与稳健分

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B4a** | 新数据结构 `FoldEvidence`（`kind ∈ {selected, cross, benchmark}`、`fold_index`、`metrics: Optional[MetricsResult]`、`skipped_reason`）+ 纯函数稳健分 `0.6×median + 0.4×worst`（权重参数化） | 新类型/新函数；需定义 `cross` 补评的触发与去重（胜出候选在其他 outer 折补评一次） | **倾向** |
| **B4b** | 复用现有 `window_metrics` 标签扩展前缀（`selected:...`/`cross:...`） | 修改既有 OOSReport 契约（L2 风险） | 备选 |
| **B4c** | 只在报告层派生，不进数据结构 | 改动最小；不可机检、不可作为 lifecycle 输入 | 不推荐 |

### B5 五项发布门槛接入

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B5a** | 扩展 `ReadinessCriteria`（加法字段：`min_valid_folds` / `profitable_fold_ratio_min` / `min_trades` 等） | 会改变既有 dataclass 字段集合与默认值（L3 风险）；`oos_sharpe_min` 0.8 vs TSP 0.5 的冲突须裁决 | 备选 |
| **B5b** | 新增独立 `ReleaseGate`（criteria + verdict，纯函数），不碰 `ReadinessCriteria`；可选桥接到 lifecycle | 新类型；与 lifecycle 两套门槛并存需文档说明 | **倾向**（保 L3） |
| **B5c** | 仅评估器报告层输出 gate verdict，不进 lifecycle | 轻量；但与晋级门脱节 | 备选 |

### B6 M7 负对照 harness 形态

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B6a** | `tests/` 用例 + 新 `core/audit.py`（oracle 注入、安慰剂数据/标签打乱生成、未来扰动） | 新模块；与 `core/lookahead.py` 有功能邻接需划界 | 备选 |
| **B6b** | **复用 `core/lookahead.py`（U-TSP-1）做前视 oracle 臂** + 新增安慰剂搜索夹具（噪声/打乱标签重跑流程，断言不得产出"有效发现"或必须被门禁拒绝） | 复用已冻结能力；需先核 `core/lookahead.py` 的 API 与六态结论是否满足 oracle 臂（Step 3 核对）；安慰剂"假阳性率 ≈ 名义 α"需要多次重跑（成本） | **倾向** |
| **B6c** | 独立 CLI / CI job | 落地重；非本批必需 | 备选 |

### B7 M1 有界假设类

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B7a** | 扩展 `StrategyMeta.param_schema` 为离散域描述（枚举/上下界/步长） | 改动 `StrategyMeta` 与四模板 `asdict(config)`（F-16）；可能影响既有测试对 `param_schema` 的断言 | 备选 |
| **B7b** | 新增独立 `HypothesisSpec` / `ParamDomain` 描述对象，由 manifest 引用，不改 `StrategyMeta` | 新类型；与策略元数据双轨需文档化 | **倾向** |
| **B7c** | 约定 `run_param_grid` 的 `param_grid` 即离散域 + 候选数上限 guard，并把枚举清单哈希写入 manifest | 最轻；但通用性限于网格入口 | **倾向（与 B7b 组合）** |

### B8 M2 预注册 + 确认集保管

- **B8a（倾向）**：新 `core/prereg.py`——预注册 manifest（假设类 + N 预算 + 指标 + 确认集区间 + 哈希）+ 确认集一次性访问账本（二次访问抛错）。
- **B8b**：扩展 `TrialLedger` 存预注册哈希（少一个新文件，但 M2 的"确认集访问控制"与 ledger 职责耦合）。
- 风险披露：本地仓库的"确认集对 LLM 不可见"只能靠协议/流程约束（不读该区间数据、只给 schema），代码层能做的是**哈希锚定 + 一次性访问账本 + 审计日志**；不得宣称"物理隔离"。

### B9 M3 ledger 扩展

- **B9a（待裁决）**：加法式扩展 `TrialRecord`（`code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice` 等默认可空字段）→ 会影响 `trials.jsonl` 行键集与 `trials.csv` 列头，需同步 `tests/test_p062_search_trial_registration.py`（L7）。
- **B9b**：新建选择偏差专用 ledger，不改 P-062 ledger → 零破坏 L7，但两套账本需对齐 `search_id`。
- **B9c**：先只把新字段放进 `SearchOptions`/预注册 manifest，不改 `TrialRecord` → 最轻，但 M3 "每个候选的 provenance"仍不完整。
- 调研倾向：B9b 或 B9c，避免直接改 P-062 16 例契约（若选 B9a 须明确版本化与兼容测试）。

### B10 M4 / M5 / M6 / M8 候选

- **M4**：依赖"每 trial 收益序列"落盘（当前 ledger 只有标量 Sharpe，G-4）→ 若纳入须先裁决序列存储成本（O-P062-5 同源）。
- **M5**：三条路线（MCS / no-regret 集成 / DSR+SPA+winner's curse）；本仓已有 `agents/strategy_allocator.py`（§14.2 提及）路线②零新算法，但 MCS/SPA 需新统计件；倾向本批不实现、仅保留接口。
- **M6**：仅在"自适应搜索（LLM 闭环 / 边搜边看）"进入范围时必要；本仓当前搜索为固定网格 → 延后。
- **M8**：组织门禁（提议者≠评估者 / 人审 / 模型与 prompt 钉死落盘）中可代码化的部分 = provenance 字段（与 M3 同批），其余是流程约定。

---

## 8. 未决项（U-1..U-12，Step 3 裁决输入）

| # | 未决 | 倾向 |
|---|---|---|
| **U-1** | 范围与拆批：B1a 单批 / B1b 两批 / B1c 三批 / B1d 仅固定 N 最小集；顺序（固定 N 先行 vs 嵌套先行） | **已裁决（2026-12-16，用户）：B1c 三批，先 P-064a 固定 N 最小集（M1→M3 补齐→M7→M2），P-064b 嵌套后行、P-064c 校正深化**（边界见 §1.4） |
| **U-2** | 嵌套执行器落点：扩展 `core/oos.py`（B2a）vs 新建模块（B2c）vs 复活 `WalkForwardEngine`（B2b） | B2c（独立模块），复用 `run_engine` / `BacktestAdapter` / `compute_metrics` |
| **U-3** | purge / embargo 承载位置（B3a/b/c）与默认值（现 5 交易日 vs TSP T3 声明 30）；尾部丢弃处理（G-14） | 独立 splitter 类；默认值仓内自定义，不照抄 T3；尾部记 `skipped` + 原因 |
| **U-4** | 五项发布门槛阈值与稳健分权重是否照搬 TSP 声明（0.6/0.4、≥2 折、≥2/3、Sharpe≥0.5、MDD≥−25%、trades≥60）；是否与既有 `ReadinessCriteria`（0.8 / 0.25 / 50）统一 | 参数化可配置；独立 `ReleaseGate`（B5b）；默认值仓内裁决并在 DESIGN 写明来源分层（T3 仅参考） |
| **U-5** | M1 承载：改 `StrategyMeta.param_schema`（B7a）vs 新 `HypothesisSpec`（B7b）+ 网格候选上限（B7c） | B7b + B7c（不改 `StrategyMeta` 契约） |
| **U-6** | M2 确认集：`core/prereg.py`（B8a）vs ledger 扩展（B8b）；"确认集不可见"在本地仓的落地边界（只能哈希 + 一次性账本，不宣称物理隔离） | B8a；能力边界写入 DESIGN |
| **U-7** | M3 ledger 扩展方式（B9a / B9b / B9c）与 P-062 契约锁 L7 的兼容 | B9b 或 B9c；若改 `TrialRecord` 必须版本化并补契约测试 |
| **U-8** | M4 是否纳入本批/下一批；逐 trial 收益序列落盘口径；与既有 pending 行 O-P062-5 的承接关系 | 延后；若做须先解决收益序列存储（G-4） |
| **U-9** | M5 / M6 / M8 是否延后；若做，M5 走哪条路线（MCS / 集成 / SPA） | 全部延后（M8 的 provenance 字段随 M3 落地） |
| **U-10** | M7 与 `core/lookahead.py`（U-TSP-1）的复用边界：oracle 臂能否直接复用其六态结论；安慰剂搜索的"假阳性率"验收阈值 | B6b 复用 lookahead 做 oracle 臂 + 新增安慰剂夹具；阈值在 DESIGN 定 |
| **U-11** | 与 `core/validation.py` 声明 / 水印的联动：`out_of_sample.used_in_this_run` 恒 False 是否本批接线；新增声明键是否破 L5/L6 锁 | 若动须加法式并同步测试；倾向本批先不改声明层（避免跨批契约漂移），仅在 DESIGN 登记（G-12） |
| **U-12** | TSP 参考的 T3 约束：上游 `docs/mining.md` 不在仓内（U-P062-1）→ 嵌套/门槛/稳健分细节不得作硬依据；若 DESIGN 需 T1 支撑是否回 Step 1 补源 | 现有 S1-S4 已覆盖方法学主链（嵌套 / purge / embargo / 多路径）；TSP 特有数字（30 日 / 0.6/0.4 / 五门槛）按"仓内参数 + T3 参考"处理 |

---

## 9. 检索通道与降级链（F3）

- **通用检索**：WebSearch 用于定位 JMLR 论文页、skfolio Model Selection 文档、scikit-learn 嵌套 CV 示例、Wiley 书页与 Taylor & Francis 元数据页；全部成功。
- **直取页面（WebFetch）**：JMLR `cawley10a.html`（S1）、skfolio `model_selection.html`（S3）、sklearn `plot_nested_cross_validation_iris.html`（S2）、Wiley `advances-in-financial-machine-learning-p-9781119482086`（S4 TOC）、tandfonline Hansen 页（S5）——均已抓取原文句 / 目录条目并核验。**Step 2 P2-1 补源**：S11 经 Crossref API（`api.crossref.org/works/10.1186/1471-2105-7-91`）与 BMC 官方页（`bmcbioinformatics.biomedcentral.com/articles/10.1186/1471-2105-7-91`）抓取题名 / 卷页 / 摘要原文（2026-12-16）。
- **降级记录**：`mcp_paper-search_search_papers` 对 Cawley & Talbot 的检索返回不相关结果（输出落 `c:\Users\Peng\.trae-cn\work\.trae\mcp-output\...`）→ **改用 WebSearch + WebFetch** 获取 JMLR 官方页确认；未变更来源层级。
- **降级跳数**：**来源层级 0 降级**（通道回退 1 次：`mcp_paper-search` → WebSearch + WebFetch，同为 T1；Step 2 P3-8 已改口径）。
- **上批复用（读取日为上批）**：S6 DSR（P-062 Step 2 全文抽取验证，2026-12-15）、S7 PBO / S8 HLZ（上批 Crossref，2026-12-15）、S9 arXiv 2608.27734v1（上批读取，2026-12-15）；本批复用不改其 Layer，仅在 §4 日期列如实标注"上批读取 / 本批复用"。
- **未取项（E5）**：López de Prado 2018 全书正文（仅出版社目录页 TOC 命中，正文条款未回读）；Hansen 2005 正文全文（仅元数据 / 摘要级）；Nosek et al. 2018 PNAS 预注册（§14.7 标记「未本轮核实」→ 本轮亦未取，M2 的外部方法学依据仅以 §14 为参考、不作为 K）；López de Prado & Lewis 2019 ONC（§14.7 未核实，未取）；TSP `docs/mining.md`（不在仓内，S10 为 T3 转引）。
- **未用通道**：付费墙全文（JPM / AMS 等）未回读，沿用公开元数据 / 上批已验证版本。

---

## 10. Step 1 自检（2026-12-16 执行完毕；Step 2 落回后更新）

- [x] E3 事实 **25** 条（F-01..F-25），全部绑定 `f6eb4b0` 行号（`f6eb4b0 = git HEAD`，工作树干净时读取）；
- [x] E2 探针 **4 组**（P01-P04），逐组写场景理由、读数与结论；探针脚本与输出存于仓外 `%TEMP%\p064_step1\`（`probe_p064.py` / `probe_out.txt`），仓内零写入；夹具参数/噪声 warning 已披露（Step 2 P3-10 后补全参数）；
- [x] 外部来源 **11** 行，全部标 Layer + 日期 + 版本 / 标识；**10 个 T1** + 1 个 T3（S10 为转引，按 U-P062-1 约束降级；S11 为 Step 2 P2-1 补源）；
- [x] 关键结论 **7** 条（K-1..K-7），每条 ≥2 独立来源且 ≥1 T1；独立性口径与降级注逐一写明（S2↔S1 转述不计独立、**S1+S11 双独立 T1 支撑 K-1**、S3 仅验证方案存在性、S4 目录级、S5 摘要级、S10 T3）；
- [x] 缺口 **14**（G-1..G-14）、方案 **10**（B1-B10）、未决 **12**（U-1..U-12），与 §1.2 范围一致；
- [x] **U-1 已由用户裁决**（2026-12-16：B1c 三批，先 P-064a 固定 N 最小集 M1→M3→M7→M2）；阈值 / 默认值 / 其余 U 项留 Step 3；
- [x] **Step 2 独立复审已完成**：PASS-WITH-COMMENTS（0 P1 / 1 P2 / 11 P3，全落回，见 §11；F4 表 11 行见 §11.1）。

---

## 11. Step 2 复审记录（2026-12-16 执行完毕）

> **复审形态**：独立 general-purpose 子代理**只读**复审——禁改仓内文件；未读作者探针（`%TEMP%\p064_step1\`），自写等价探针落 `%TEMP%\p064_step2\` 独立重放；11 条外部引用逐条独立解析（WebFetch 官方页 / Crossref API / arXiv abs / 仓内 APPENDIX），未用降级通道。
> **异质性披露（如实）**：复审臂为同会话独立只读子代理（无共享上下文 + 无写权 + 自写探针）；子代理基座由运行环境决定，**未获独立证据证明与作者会话（DeepSeek-V4.1-Flash）基座不同** → 独立性限于上下文隔离与只读约束，非跨基座异构（P-062 Step 2 的 GLM-5.3-Flash 异构性本批不成立）。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 1 P2 / 11 P3**，全部已落回本节与 §2/§3/§4/§5/§9/§10）。E3 **25/25 实质成立**（0 行号指向错误）；E2 P01/P02/P04 逐项一致、P03 结构/结论一致（数值差异因夹具参数欠定，已补全夹具）；引用 **11/11 命中**；放行 Step 3（范围 P-064a 固定 N 最小集）。

### 11.1 F4 引用验证表（复审者独立解析；禁止「已验证」而无效解析记录）

| 引用 | ID | 验证方式 | 状态 | 命中 / 差异 |
|---|---|---|---|---|
| S1 Cawley & Talbot, JMLR 11(70):2079−2107 | URL `jmlr.csail.mit.edu/papers/v11/cawley10a.html` + `.bib` | WebFetch 官方页 + bib | **已验证（T1 命中）** | 题名/作者/`11(70):2079−2107`/2010/摘要「over-fitting in model selection … selection bias in performance evaluation」全命中；差异：发布月 `2010-07` 页面与 bib 仅见年份 `2010`（**已落回 P3-7**：改「发布 2010（月份未取证）」） |
| S2 scikit-learn Nested versus non-nested CV | URL `scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html` | WebFetch 官方页 | **已验证（T1 命中，引文逐字一致）** | 三句引文逐字命中；页面未标版本（文档记 `stable` 已披露）；页面明引 Cawley & Talbot [1]（文档已披露 S2↔S1） |
| S3 skfolio Model Selection | URL `skfolio.org/user_guide/model_selection.html` | WebFetch 官方页 | **已验证（T1 命中，引文逐字一致）** | Purging/Embargoing 两句与 CPCV「multiple testing paths」逐字命中；差异：**无 nested/inner/outer 表述** → **已落回 P2-1**（不计 K-1 独立支撑）；发布日未取证已披露 |
| S4 López de Prado 2018, Wiley | ISBN 978-1-119-48208-6 + 官方页 | WebFetch 出版社页（目录级） | **已验证（T1 命中，目录级）** | ISBN、`February 2018`、7.4 Purged K-Fold CV p.105 / 7.4.2 Embargo p.107 / 12 Backtesting through Cross-Validation p.161 / 12.4 Combinatorial Purged CV p.163 命中；正文未回读已披露 |
| S5 Hansen 2005 SPA | DOI `10.1198/073500105000000063` | Crossref API | **已验证（T1 元数据命中）** | 题名/作者 Peter Reinhard Hansen/JBES 23(4):365-380/**2005-10** 命中；差异：文档日期写 `2005`（**已落回 P3-7**：改 `2005-10`）；「摘要级」本次只抽验 Crossref 元数据，未抽摘要正文 |
| S6 Bailey & López de Prado 2014 DSR | DOI `10.3905/jpm.2014.40.5.094` | Crossref API | **已验证（T1 命中，上批复用如实）** | 题名/作者/JPM 40(5):94-107/2014-09-30 命中；与上批 A1 一致 |
| S7 Bailey et al. 2014 Pseudo-Mathematics | DOI `10.1090/noti1105` | Crossref API | **已验证（T1 命中，上批复用如实）** | 题名/4 作者/Notices AMS 61(5):458/2014-05-01 命中；与上批 A5 一致 |
| S8 Harvey, Liu, Zhu 2015 | DOI `10.1093/rfs/hhv059` | Crossref API | **已验证（T1 命中，上批复用如实）** | 题名/3 作者/RFS 29(1):5-68/published-online 2015-10-09（print 2016-01）命中；与上批 A6 一致 |
| S9 arXiv 2608.27734v1 | arXiv `2608.27734v1` | WebFetch `arxiv.org/abs/2608.27734v1` | **已验证（T1 命中，上批复用如实）** | 题名/Eray Gençay/Submitted 27 Aug 2026 命中；摘要含 leaky oracle「Sharpe ratio of 35 survives DSR and PBO testing completely」+ trial ledger/deflate；差异：K-5「部分校正」措辞弱于原文（**已落回 P3-6**） |
| S10 TSP `docs/mining.md` 转引 | 仓内 `docs/APPENDIX_tsp_reuse_analysis.md:87-95`（P1-C） | 本地读文件逐句比对 | **已验证（T3 转引，披露如实）** | inner/outer 嵌套、outer test 仅一次、purge 30 交易日 + embargo、`selected`/`cross`/`benchmark`、稳健分、五门槛、`skipped`+原因/`null` 不展示为 0 —— 全部命中 APPENDIX；上游 `docs/mining.md` 不在仓内（U-P062-1） |
| **S11** Varma & Simon 2006, BMC Bioinformatics 7:91（**Step 2 P2-1 补源**） | DOI `10.1186/1471-2105-7-91` + BMC 官方页 | Crossref API + WebFetch 官方页 | **已验证（T1 命中，摘要原文）** | 题名「Bias in error estimation when using cross-validation for model selection」/作者 Varma & Simon/卷 7:91/online 2006-02-23 命中；摘要原文「The nested CV procedure reduces the bias considerably…」与结论「A nested CV procedure provides an almost unbiased estimate of the true error」；差异：无（文档已补录） |

> **未验证项**：无阻断项；S1 月份未取证（已按证据写年份）；S4 目录级 / S5 摘要级 / S10 T3 边界已披露。

### 11.2 E3 抽验与 E2 探针重放

- **E3**：**25/25 实质断言成立**，**0 处行号指向错误**（HEAD `f6eb4b0d9defa3ea3ca9b0df3c889cbd76488a73`）；抽验 `core/walk_forward.py`、`core/walk_forward_engine.py`、`core/oos.py`、`core/lifecycle.py`、`core/trials.py`、`core/trial_ledger.py`、`core/validation.py`、`core/strategy.py`、`core/registry.py`、四模板、`batch_backtest/engine.py`、测试面、`core/lookahead.py` 全部命中。**口径/区间偏差 6 项（均 P3，已落回）**：F-21 例数（5→6）、F-23 golden 计数与漏列 `test_walk_forward_engine.py`、F-11「立即返回」措辞、F-07/F-08 定义行 vs 调用行、F-15 区间截断（296-320→296-474）、F-02「purge_gap 允许 0」表述。collect 基线独立复测 **1975**（14.26s，与作者 30.28s 差异为负载）。
- **E2 独立重放（复审自写探针 `%TEMP%\p064_step2\probe_p064_step2.py`，未读作者脚本）**：
  - P01：**完全一致**（11 窗 / w0-w2 索引 / `w1.train ∩ w0.test`=15 / `unused_tail=15` / expanding 首末 `2024-01-02`）；补测索引步 5、日历天差 8。
  - P02：**逐位一致**（`calls=1` / 9 字段 / `sharpe=4.92238228588419` / `decay=0.02013215481686083` / 6 标签 / `len(oos_dates)=60` / 无 robustness·nested）。
  - P03：**结构/结论一致**（summary `(3,3,0,'completed')`、3 条 `method='dsr'`/`corrected=True`、水印全 `False`）；数值不同（复审 `sr0=0.09126203848326833`、`dsr=0.0008338099142974827/0.001481481435589145/0.029889834375037106`）——因夹具参数在原文档欠定（**已落回 P3-10**：补全 σ=0.01、因子分布/顺序、`N_days=3` 等）；「纯噪声仍 corrected=True 且水印移除」独立复现成立。
  - P04：**结论一致**（全占位 0.0）；作者夹具为 100 日 → 8 窗（**已落回 P3-10**：补全日期区间与 20/10/0 参数）。

### 11.3 问题清单与落回状态

| 编号 | 级别 | 复审证据 | 处置 | 落回位置 |
|---|---|---|---|---|
| **P2-1** | P2 | K-1 独立性计数把 S3 计为支撑偏弱：S3（skfolio model_selection）全文 `nested|inner|outer` 零命中，只讲 WalkForward/CPCV/purge-embargo；S2 明引 S1 → 实质独立 T1 只剩 S1 | **已落回**：新增独立 T1 **S11**（Varma & Simon 2006, DOI `10.1186/1471-2105-7-91`，Crossref + BMC 官方页摘要核验）；§5 独立性口径改写（S2 不计独立、S3 仅验证方案存在性、K-1 由 S1+S11 双独立 T1 支撑）；§10 / 头部计数同步 | §4 S11、§5 独立性口径 + K-1、§9、§10、头部 |
| P3-1 | P3 | F-21/L4 写 `tests/test_walk_forward.py` 5 例，实测 6 例（切窗 5 + 期间枚举 1） | **已落回**：F-21 / L4 改 6 例并注明构成 | §2 F-21 / §2.1 L4 |
| P3-2 | P3 | F-23 写 `test_golden_baseline.py`（golden 25 例）失准：文件 9 例、`-k golden` 全仓 25；漏列 `tests/test_walk_forward_engine.py`（6 例） | **已落回**：F-23 与 L8 订正计数口径并补列 `test_walk_forward_engine.py` | §2 F-23 / §2.1 L8 |
| P3-3 | P3 | F-11 称 `is_oos_decay=None` 立即返回；实际只追加 reasons（L265-266），最终统一返回（L294-296） | **已落回**：F-11 改为「序 0-3 立即返回，其余累积 reasons 后统一返回」 | §2 F-11 |
| P3-4 | P3 | F-07/F-08 把调用点区间当成 `_segment` / `_chain_segments` 定义行 | **已落回**：F-07 注定义 `:122-126` / 调用 L210-233；F-08 注定义 `:156-163` / 计算段 L235-256 | §2 F-07 / F-08 |
| P3-5 | P3 | F-15 区间 `296-320` 截断 `_run_search`（实际延至 L474；回填 L422-446、finalize L448-460） | **已落回**：F-15 区间改 `296-474` 并注回填 / finalize 行 | §2 F-15 |
| P3-6 | P3 | K-5 把 S9 摘要「survives DSR and PBO testing completely」写成「通过部分校正」 | **已落回**：K-5 改为「完全通过 DSR/PBO 检验」并引原文 | §5 K-5 |
| P3-7 | P3 | F1 日期：S5 应 `2005-10`；S1 页面/bib 只到年份 `2010` | **已落回**：S1 改「2010（月份未取证）」、S5 改 `2005-10`；F1 注同步 | §4 S1/S5/F1 注 |
| P3-8 | P3 | §9 既记录 MCP 失败→WebSearch/WebFetch 又写「0 跳」易误读 | **已落回**：改「来源层级 0 降级；通道回退 1 次」 | §9 |
| P3-9 | P3 | §10 第 6 项说拆批未裁决，与 U-1 用户裁决矛盾 | **已落回**：改「U-1 已由用户裁决（B1c 三批、先 P-064a）；阈值/默认值/其余 U 项留 Step 3」 | §10 |
| P3-10 | P3 | P03/P04 夹具欠定（σ / 因子分布 / rebalance / P04 区间） | **已落回**：§3 P02/P03/P04 补全夹具参数（P03 σ=0.01、默认 RNG 顺序、`N_days=3`；P04 100 日 20/10/0） | §3 P02/P03/P04 |
| P3-11 | P3 | P01 「gap_days_between=5」易误读为日历天（实为索引步/交易日 5；日历天差 8） | **已落回**：P01 读数注明「索引步差 5；日历天差 8；探针标签为探针命名」 | §3 P01 |

### 11.4 复审额外发现

| 发现 | 并入 |
|---|---|
| collect 基线 1975 独立复测一致（1975 collected, 14.26s） | 无需动作（§2 / §3 基线） |
| P03 数值不同系夹具欠定、不影响「纯噪声仍 `corrected=True` 且水印移除」的负对照结论 | 并入 P3-10 夹具补全 |
| P04 窗数随日期区间变化（作者夹具 100 日 → 8 窗；2020-01-01..2023-12-31 为 12 窗） | 并入 P3-10 夹具补全 |
| U-1 裁决（B1c 三批，先 P-064a 固定 N 最小集）在头部/§1.4/§7/§8 四处一致，且 P-064a 范围未夹带 P-064b 嵌套内容 | 无需动作 |

### 11.5 放行判定

**PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 11 P3 全落回）→ **放行 Step 3**。Step 3 DESIGN 必须承接的复审输入：① K-1 已补独立 T1（S11），Step 3 引用嵌套结论时按 S1 + S11（S2 仅转述）；② E2 夹具参数已在 §3 补全，后续探针按此复现；③ U-1 已裁决，P-064a 范围严格限定为固定 N 最小集（M1→M3 补齐→M7→M2），P-064b/c 不夹带。
