# RESEARCH — P-064c：校正深化（M4 `N_eff` + M5 不取最大 + M6 anytime-valid + M8 组织门禁）（Step 1）

> **批次**：P-064c（P-064 三批拆分之第三批；U-1 用户裁决 2026-12-16 = B1c；承接 U-P051b-11）
> **日期**：2026-12-16
> **状态**：**Step 1-2 完成**（2026-12-16），放行 Step 3。Step 2 独立复审 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 7 P3 全落回，§11；E3 25/25 命中、E2 P01-P06 独立重放一致、F4 16/16 命中零错配）**；S17 为落回补源（Berk et al. 2013）。**零代码、未提交**。基线 `25c4ab2`（P-064b 提交后收口文档提交；代码与 `0097f7a` 相同，干净树）；collect **2014**（E1：`pytest tests/ --collect-only -q -p no:cacheprovider` → `2014 tests collected in 15.04s`）/ 全量 **2013 passed + 1 skipped**（416.97s，沿用 P-064b 终态）/ mypy **176 files 0** / black **380 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / `-k golden` **25**。**Step 3 前置补充调研（2026-12-16）**：[RESEARCH_p064c_step3_supplement.md](RESEARCH_p064c_step3_supplement.md)（§8 关键未决项外部案例/学术资料 + Q1-Q3 仓外探针；新增 S18-S30、K-8..K-11；§8.1 修订建议；Step 2 复审结论不变；**U-P064c-1..9 已裁决（2026-12-16）= 采纳补充调研修订建议（§8.2）**；U-P064c-10/11 留 Step 3）。**Step 3 DESIGN 完成（2026-12-16）**：[DESIGN_p064c_calibration_deepening.md](DESIGN_p064c_calibration_deepening.md)（D-1..D-14 / INV-1..INV-12 / 接口 18 / T-1..T-24；**Step 4 反方复审 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回（DESIGN §13），放行 Step 5**；零代码）。**Step 5 IMPL 完成（2026-12-16）**：[IMPL_p064c_calibration_deepening.md](IMPL_p064c_calibration_deepening.md)（C-1..C-5 / S0-S4 / 接口 18 / T-1..T-24 / §11 外部复用；**Step 6 实施复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回（IMPL §12），放行 Step 7**；零代码）。**Step 7 CHECKLIST 完成（2026-12-16）**：[CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)（DoR R1-R8 / C-1..C-5 / INV-1..INV-12 / T-1..T-24 / L1..L10 / T-R1..T-R10 / G1..G9 / N-1..N-8 / §10-§12 待回填；零代码）。**Step 8 一致性校验完成（2026-12-16）**：CHECKLIST §11 **PASS（0 P1 / 0 P2 / 3 P3 全落回；机械校验探针 `%TEMP%\p064c_step8\` 8 节全 PASS、FAILS=0）**——编号完整 / 接口 18 三文档对齐 / 算术 2038·178·384·137·24=14+10 / 17 术语三文档一致 / 互引与断言延续（U-P064c-1..9 已裁决、U-10/11 未关闭）/ RULE-1 零预填；3 P3 落回（F8-1 探针检查串修正、文档零改；F8-2 CHECKLIST 头部补 U-10/11 注记；F8-3 DESIGN T-5 措辞统一「不跨 seed」）；**放行 Step 9**。**Step 9 TDD 落码完成（2026-12-16）**：CHECKLIST §10 实测回填——C-1 `core/calibration.py` 706 行 / C-2 `agents/calibration_adapter.py` 152 行 / C-3 `core/trial_ledger.py` +7/−0（`SearchOptions.persist_returns`）/ C-4 `batch_backtest/engine.py` +18/−0（opt-in sidecar）/ C-5 新测试 2 文件 24 例（14+10，不参数化）；S1 红 **2 errors during collection / exit 2**（`ModuleNotFoundError: core.calibration` / `agents.calibration_adapter`）→ S3 绿 **24 passed**；门禁 **G1 collect 2038 / G2 24 passed / G3 全量 2037 passed + 1 skipped（454.77s）/ G4 mypy 178·0 / G5 black 384 / G6 lint 3 kept / G7 lock exit 0 / G8 新模块覆盖 93%·100% / G9 golden 25**；T-R **137 passed**；N-1..N-8 全过；DV-3 触发（ONC 两块夹具 K=6 块内 0.8/块间 0.1 + repeat=5 seed=42 → `n_eff=2.0` 实测锁定，不跨 seed 硬断言）、DV-5 触发（uv 同步清理本机 numba → 恢复后 collect 2038 / 全量 2037+1 skipped；mypy 按基线无 numba 口径 178·0，既有 `core/engine_v3_vector.py:94` 条件导入 `no-redef` 非本批引入零 diff）；DOC1 CHANGELOG 条目 / DOC2 CODE_WIKI §13.6 已落；未提交（待用户授权）。**Step 10 独立审查验收完成（2026-12-16）**：独立只读子代理 ADD 四阶段 + RULE-5 定点复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**——P2-1 非日期索引静默 epoch ns / P2-2 `li_ji` 整数阶跃放大 `n_eff` 已修（`_validate_ts_index` + `_snap_eigenvalues` 1e-9），P3-1 读侧 dtype 强制 / P3-2 bool 逐元素拒绝 / P3-4 manager 原始 kwargs 落回，P3-3 结果冻结承诺撤回并文档化，P3-5 补 T-3/T-5/T-10/T-11（两项不可达防御分支如实披露），P3-6..P3-8 文档化处置（断言保留为不变式 / skip 归因改正为 `tests/test_p055_runtime.py` / 规模实测回写）；修复后复跑全门禁绿（CHECKLIST §10.1：本批 **24 passed** / 全量 **2037 passed + 1 skipped** 317.94s / T-R **137 passed** / collect **2038** / mypy **178·0**（无 numba 口径）/ black **384** / lint **3 kept** / lock exit 0 / 覆盖 **94%·100%** / golden **25** / 修复探针 **OK=33·BAD=0**）；终态行数 771 / 154 / 919 / 867（2026-12-17 复核补丁后）；**2026-12-17 复核补丁**：订正 P2-2 方向表述（吸附使 `Σf` 单调不增、还原精确公式值，非保守化；`n_eff` 越大 DSR 越低，原噪声放大属过度惩罚 DSR）、补拒 P2-1 残余 `object` 容器数值/布尔日期索引并增 T-8/T-9 用例（复核探针 `probe_rereview.py` OK=11/BAD=0；CHECKLIST §12.7）；契约回写 DESIGN §14 / IMPL §13；**U-P064c-10/11 已关闭（2026-12-17 用户指令，§8.3）；已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）**。
> **上游**：[RESEARCH_p064 §1.4 / §2 / §7 B10 / §8 U-8, U-9](RESEARCH_p064_selection_bias_mechanisms.md)（P-064 Step 1-2 PASS-WITH-COMMENTS；U-1 = B1c 三批）；[RESEARCH_p051b §14](RESEARCH_p051b_strategy_templates.md)（M1-M8 机制定义与 §14.2 M5 工程取舍）；[DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)（M1/M2/M3/M7 已落地；Research 随 P-064）；[RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)（嵌套 walk-forward 已落地）；[PROGRESS §1.4 U-P051b-11](PROGRESS.md)
> **下游**：[DESIGN_p064c_calibration_deepening.md](DESIGN_p064c_calibration_deepening.md)（Step 3-4 完成；Step 4 复审 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回，放行 Step 5）；[IMPL_p064c_calibration_deepening.md](IMPL_p064c_calibration_deepening.md)（Step 5-6 完成；Step 6 复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回，放行 Step 7）；[CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)（Step 7-9 完成；Step 8 PASS 0 P1/0 P2/3 P3 全落回，§11；Step 9 落码完成 24 passed / collect 2038 / 全量 2037+1 skipped / mypy 178·0 / black 384 / T-R 137 / golden 25，§10；Step 10 独立审查验收完成 PASS-WITH-COMMENTS 0 P1/2 P2/8 P3，§12；修复后复跑 §10.1）；契约回写见 DESIGN §14 / IMPL §13。
> **契约**：SPEC_PROCESS v1.8.1（Step 1 取证 E1-E5；F1 来源日期 / F2 来源版本 / F3 降级链；**关键结论 ≥2 独立来源且 ≥1 T1**）｜U-8 / U-9 仍未裁决 → 本批范围保留 M4/M5/M6/M8 候选，逐项纳入与否留 Step 3 用户/设计裁决（U-P064c-1）｜零新依赖 / 无网络依赖 / TSP 红线仅学思想不复制代码｜不重开 P-064a/b 既有语义。

---

## 1. 立项与范围

### 1.1 问题陈述

U-1 用户裁决（2026-12-16）= **B1c 三批**：P-064a 固定 N 最小集（`eefb781`）→ P-064b 嵌套 walk-forward 增量（`0097f7a`）→ **P-064c 校正深化**（M4/M5/M6/M8）[RESEARCH_p064 §1.4](RESEARCH_p064_selection_bias_mechanisms.md)。P-064 调研留下的 M4-M6/M8 缺口仍开放（[RESEARCH_p064 §6 G-4/G-5/G-6/G-8](RESEARCH_p064_selection_bias_mechanisms.md)）：

- **M4 有效试验数 `N_eff`**：`evaluate_trials` 直接以 `TrialsContext.n_trials` 作为独立试验数（`core/trials.py:269`）；ledger 不存逐 trial 收益序列，只有标量 Sharpe（与 `O-P062-5` 同源）→ 相关性折减口径不可算；
- **M5 不取最大**：仓内无 MCS / no-regret 集成接线 / SPA（+ winner's curse）任一实现；`agents/strategy_allocator.py` 存在在线分配器（Hedge/FTRL/UCB/Thompson）但未接 `core/` 主链；
- **M6 anytime-valid**：无 e-process / online FDR；`HypothesisSpec.max_rounds` 硬编码 `1`（错误文案明写「自适应多轮属 P-064c M6」）；
- **M8 组织门禁**：provenance 字段已随 P-064a M3 落地（`code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice` / `prereg_hash`），但「提议者≠评估者 / 人审 / registry 审核态」等流程面未表示。

此外 P-064 §8 的 **U-8**（M4 是否纳入、逐 trial 收益序列落盘口径、与 `O-P062-5` 承接）与 **U-9**（M5/M6/M8 是否延后、M5 三路线选择）尚未裁决，P-064c 立项与 Step 1 需把它们展开为可裁决项，而非擅自定范围。

P-064c 的目标：在**不破坏 P-064a/b 既有契约锁**的前提下，调研 M4/M5/M6/M8 的本仓落点、数据/接口前置、外部方法学依据与代价，输出 Step 3 可裁决的方案与未决项。

### 1.2 在范围内（P-064c 候选交付面）

1. **M4 `N_eff`**：有效独立试验数估计（如相关性聚类 / 相关性矩阵折减 / 调用方提供）与 DSR 的加法式衔接；**逐 trial 收益序列落盘口径**（存储位置/格式/键/预算/失败处理）。
2. **M5 不取最大**：三条候选路线——① MCS 存活集；② no-regret 集成（评估 `agents/strategy_allocator.py` 复用）；③ 必须选冠军时 DSR + SPA/StepM + winner's curse；评估输入（逐 trial 收益/损失流）与输出契约。
3. **M6 anytime-valid**：e-value / e-process / online FDR（alpha-investing / LORD / SAFFRON）原语与 `HypothesisSpec.max_rounds=1` 的扩展边界；是否仅在引入自适应搜索时立项。
4. **M8 组织门禁**：M3 已落地 provenance 之外的流程/审核态/审计字段（registry 审核、提议者/评估者分离等）的本仓可实现部分。
5. **接口与接线边界**：`core/trials.py`、`core/trial_ledger.py`、`core/selection.py`、`core/nested_walk_forward.py`、`core/oos.py`、`core/validation.py`、`batch_backtest/engine.py`、`agents/strategy_allocator.py` 的加法式/零破坏面；零新依赖。

### 1.3 明确不在范围

- **不重开 P-064a/b**：M1/M2/M3/M7 与嵌套 walk-forward 语义不重写；`core/selection.py` / `core/nested_walk_forward.py` 仅按 Step 3 裁决的加法扩展，不改既有测试契约（`test_p064a_*` 14+5、`test_p064b_*` 16+4 保持）。
- **不改既有 DSR 语义/数值**：`TrialsContext` 6 标量、`evaluate_trials` 判定表与 `TrialsResult` 7 字段（L1 锁）不得原地改变；M4 `N_eff` 只能以加法式新接口/新函数/新字段承接；**DSR 公式本体不重写**。
- **PBO/CSCV 实现**：`U-P051b-8` 已排除、`core/validation.py:29` 仍声明未覆盖；本批不因 §14 恢复。
- **其他挂起项**：P-046d（换手/TE）；U-VR-4；U-UI-2..4；P-060c + G-P060-13；O-OA13-1..6；O-P062-1..4 / 6..9（O-P062-5 与 M4 同源，但本批仅覆盖口径与承接评估）；U-TSP-2、U-TSP-3、U-P051b-12..14；P-049 舆情接入。
- **零新依赖 / 无网络 / 无 TSP 代码复制**；不改 golden 面；不宣称「基准/多重检验能力已覆盖 M4-M8」（声明层改动须按 U-P064c-9 单独裁决并同步 L5/L6）。

### 1.4 子批边界与接口衔接（P-064a/b → P-064c，现状 @`25c4ab2`）

| 接口 | 现状（@`25c4ab2`） | P-064c 候选处置（未决） |
|---|---|---|
| `core/trials.py` DSR/`TrialsContext` | 6 标量、`evaluate_trials` 用 `n_trials`（L63-68、L269）；`TRIALS_METHOD` 9 键，`n_trials` 说明「调用方提供；本模块不持有逐条数组」（L41） | M4 是否加法式引入 `n_eff` 字段/新函数（U-P064c-2）；不改 6 标量语义（L1 锁） |
| `core/trial_ledger.py` 逐 trial 记录 | `TrialRecord` 12 + 6 可选（含 provenance/prereg_hash）；`trials.jsonl` 无 returns 字段；`summary.json` 9 键；`trials.csv` 9 列（L174-195、L36-55、L267-277） | M4 逐 trial 收益序列存哪里/什么格式/预算（U-P064c-3）；是否影响 P-062 L7 锁（16 例） |
| `batch_backtest/engine.py` `_run_search` | 每 trial 已算 `snapshot_returns`（L440）与 `per_period_sharpe`（L441-443），但只保留标量 `sharpes`；engine 引用暂时在内存（L450），循环内可取得快照 | 是否复用此出口落盘收益序列；是否扩展 `SearchOptions`/`TrialRecord` 加法字段或独立 sidecar 文件 |
| `core/selection.py` M1/M2 | `HypothesisSpec.max_rounds` 仅允许 1（L153-160，错误文案指向 P-064c M6）；`ConfirmationLedger` 仍无生产调用（P-064b D-14 裁决不接；U-P064a-1 pending） | M6 是否改多轮协议（U-P064c-7）；M2/确认集接线仍不因 P-064c 自动触发（U-P064a-1 触发条件已收窄） |
| `core/nested_walk_forward.py` P-064b 输出 | `FoldEvidence` 8 字段（仅指标/交易数/跳过原因）；`NestedReport` 9 键 `to_dict`（无收益序列）；`FoldEvaluation.pv` 为切片段；`BacktestFoldEvaluator` 仅私有缓存 `(pv, trades_df, trade_dates, warmup)` | M4/M5 若消费嵌套逐折收益，需新出口或自定义 evaluator 记录（U-P064c-3/U-P064c-6） |
| `core/oos.py` 交易/净值出口 | `run_engine_with_trades(dm, weights, ...) -> (pv, trades_df)` 已落地（L171-182），`pv` 逐日可 `pct_change` 得收益序列 | M4 逐 trial 收益序列可取自此路径；缺批量/落盘契约 |
| `core/validation.py` 声明/水印 | `multiple_testing` 6 键（`corrected`/`n_trials`/`n_attempts`/`method`/`dsr`/`search_id`）；`KNOWN_LIMITATIONS` 5 条；`out_of_sample.used_in_this_run=False` | M4/M5/M6/M8 是否联动声明与水印（U-P064c-9；动则同步 L5/L6 测试） |
| `agents/strategy_allocator.py` | 在线分配管理器（Hedge/FTRL/UCB/Thompson/MeanVariance/DLM）；`agents/multi_strategy_engine.py` 引用；`core/` 无引用 | M5 路线②是否复用（U-P064c-5）；跨层接线/依赖方向需 Step 3 裁决 |
| 既有 pending | U-P064a-1（pending，触发收窄）；U-P064a-2；O-P064a-3；O-P064b-1..5 | 交接为后续/观察；P-064c 不夹带修复，除非 Step 3 明确纳入 |

---

## 2. 本仓事实（E3 静态读码，绑定 `25c4ab2`）

> 读取时工作树干净（`git status --porcelain` 空；HEAD `25c4ab239ac12f986b8b2e9bc0a86721979818f6`，2026-12-16）。以下行号均为该提交。基线测试读数：E1 `pytest tests/ --collect-only -q -p no:cacheprovider` → **2014 tests collected in 15.04s**；全量/mypy/black/lint/golden 沿用 P-064b 终态 @`0097f7a`（代码零改）。

| # | 事实 | 位置 |
|---|---|---|
| **F-01** | `core/trials.py` 为纯函数核（无 I/O/全局写/随机源）；全部量 **per-period（非年化）**；DSR 口径来自单一第三方官方文档（单源未回原文）。 | `core/trials.py:1-9` |
| **F-02** | `TRIALS_METHOD` 9 键（`snapshot_returns`/`per_period_risk_free_rate`/`per_period_sharpe`/`trial_sharpe_ratio_std`/`expected_max_sharpe_ratio`/`probabilistic_sharpe_ratio`/`deflated_sharpe_ratio`/`n_trials`/`n_attempts`）；`n_trials` 文案 =「有效试验数（调用方提供；本模块不持有逐条数组）」；`n_attempts` =「审计次数（含失败）；n_trials <= n_attempts」。 | `core/trials.py:26-43`（`:41`、`:42`） |
| **F-03** | `TrialsContext` 为 frozen dataclass，**6 标量**（`search_id`/`n_attempts`/`n_trials`/`trial_sharpe_ratio_mean`/`trial_sharpe_ratio_std`/`annualization_days=252`）；docstring 明示「仅携带汇总统计」：若携带全量试验 Sharpe 数组，N=5000 时 `manifest.config` 膨胀约 72 KB 且写双份。 | `core/trials.py:53-68`（注释 `:57-60`） |
| **F-04** | `TrialsResult` 7 字段（`search_id`/`n_attempts`/`n_trials`/`sr0`/`dsr`/`method`/`corrected`）；`method` 取值域 `"dsr" | "none_single_trial" | "insufficient_trials" | "no_dispersion" | None`（注释）；`corrected` 为 `bool`。 | `core/trials.py:71-83` |
| **F-05** | `snapshot_returns` 由 `date` + `total_value` 建 Series → 唯一日期 `keep="last"` → `pct_change().dropna()`；`per_period_sharpe` 剔除非有限、样本 <2 或极差为 0 → `NaN`；`MIN_PSR_OBSERVATIONS=3`。 | `core/trials.py:86-115`、`:23` |
| **F-06** | `expected_max_sharpe_ratio(n_trials, trial_sharpe_ratio_std, trial_sharpe_ratio_mean=0.0)`：守卫 `n>=1`、`sigma>=0`、`mu` 有限先于公式；`n==1 or sigma==0` → `mu`；否则 `mu + sigma*[(1-γ)Z⁻¹(1-1/N) + γZ⁻¹(1-1/(N·e))]`（`EULER_MASCHERONI` L22、`_EULER_E` L24）。 | `core/trials.py:118-150` |
| **F-07** | `probabilistic_sharpe_ratio` 用样本偏度 `skew(bias=False)`、Pearson 峰度 `kurtosis(fisher=False, bias=False)`、方差调整 `1-g3*sr+(g4-1)/4*sr²`，非正/非有限 → `NaN`；`deflated_sharpe_ratio` = `PSR(SR0)`，`SR0` 恒 `mu=0.0`。 | `core/trials.py:153-196` |
| **F-08** | `_validate_context`：`search_id` 非空 str；`n_attempts`/`n_trials` 非 bool 整数且 `n_attempts>=1`、`0<=n_trials<=n_attempts`；`std` 有限且 >=0；`mean` 有限；`annualization_days>0`。 | `core/trials.py:199-225` |
| **F-09** | `evaluate_trials` 判定表：`context is None` → 全 `None`/`False`（L238-239）；`n_trials==0` fail-safe（L243-244）；`n_attempts==1` → `none_single_trial`（用 PSR，`sr0=0.0`，L246-256）；`n_trials==1` → `insufficient_trials`/`corrected=False`（L258-267）；否则 **`sr0 = expected_max_sharpe_ratio(context.n_trials, ...)`（L269）** → `deflated_sharpe_ratio` 等价 `probabilistic_sharpe_ratio(returns, sr0)`，`method = "no_dispersion" if std == 0 else "dsr"`（L270-282）。**无 `N_eff` / 相关性折减 / 逐 trial 数组入参**。 | `core/trials.py:228-282` |
| **F-10** | `BacktestConfig` 构造/`create_from_dict` 的 trials 分支：仅接受 `TrialsContext`/`None` 或同型 dict；dict 缺少 `trial_sharpe_ratio_std` 直接 `ValueError`（不静默默认 0.0）；字段映射固定 6 键 → `TrialsContext`。 | `core/config.py:612-638` |
| **F-11** | 引擎接线：`_resolve_trials_result` 调 `evaluate_trials`（未登记返回 `evaluate_trials([], None, ...)`）；`refresh_results(*, trials_context=None)` 可覆盖 `cfg.trials` 并重新生成结果（前置 `_generate_results` 成功过）；`_generate_results` 传 `trials_context=self.cfg.trials` 给 `generate_report`；`additional_info["trials"]` **7 键**（`search_id`/`n_attempts`/`n_trials`/`sr0`/`dsr`/`method`/`corrected`）仅登记时出现；`results` 6 顶层键（`portfolio_value`/`performance_metrics`/`charts`/`reports`/`additional_info`/`unclosed_positions`）。 | `core/engine_v2.py:2386-2393`、`:2395-2411`、`:2431-2441`、`:2488-2498`、`:2574-2581` |
| **F-12** | 声明/水印接线：`additional_info["validation_declaration"] = build_validation_declaration(..., multiple_testing_result=trials_result)`；`additional_info["research_watermark"] = build_research_watermark(multiple_testing_applied=trials_result.corrected)`。 | `core/engine_v2.py:2521-2533` |
| **F-13** | `core/analytics.py`：`generate_report` 调 `evaluate_trials(snapshot_returns(self.snapshots), self.trials_context, ...)`；水印由 `trials_result.corrected` 派生；`report_data` 4 键（`metrics`/`charts`/`reports`/`research_watermark`）；txt 报告仅 `corrected` 为真时写「多重检验校正」节（6 行）；CSV 仅 `corrected` 为真时写对应节；模块级 `generate_report(..., trials_context=None)` 第 6 关键字（加法式）。 | `core/analytics.py:371-379`、`:396-404`、`:490-499`、`:579-588`、`:595-623` |
| **F-14** | `core/validation.py`：能力常量 `MULTIPLE_TESTING_SUPPORTED=True`（语义 = 能力具备仅 DSR，per-run `corrected` 承担本 run 是否校正）、`BENCHMARK_SUPPORTED=True`、`WALK_FORWARD_AVAILABLE=True`；`KNOWN_LIMITATIONS` 5 条（首条「仅覆盖 DSR（选择偏差），未覆盖 p 值族 FWER/FDR 与 PBO/CSCV；未登记 trials 的 run 不视为已校正」）；`multiple_testing` 6 键；`out_of_sample = {"walk_forward_available": True, "used_in_this_run": False}`；水印 4 键、reason 键名保持 `multiple_testing_unsupported`。 | `core/validation.py:18-43`、`:54-112`、`:115-145` |
| **F-15** | `core/trial_ledger.py`：`_OPTIONAL_RECORD_KEYS` 6 个（`code_hash`/`model_version`/`prompt_hash`/`temperature`/`data_slice`/`prereg_hash`）；`_CSV_FIELDS` 9 列；`SearchProvenance` 5 字段；`SearchOptions` 7 字段（含 `provenance`/`prereg_path`）；`TrialRecord` 12 + 6 可选 = 18 字段；`append` 将可选 None 键剔除；`records()` 回读为 `TrialRecord`；`finalize` summary 9 键（`search_id`/`n_attempts`/`n_trials`/`n_success_but_invalid`/`trial_sharpe_ratio_mean`/`trial_sharpe_ratio_std`/`status`/`backfill`/`created_at`）+ tmp+replace 原子写。**无 per-trial returns 字段/文件**。 | `core/trial_ledger.py:36-55`、`:137-195`、`:230-290` |
| **F-16** | `batch_backtest/engine.py` `_run_search`：`search.resume` → `NotImplementedError`（L352-353）；prereg 三方校验（L361-372）+ `prereg.json` 写入（L383-387）；`provenance_active = search.provenance is not None or prereg_hash is not None`（L389-397）；逐 trial 循环内 `returns = snapshot_returns(tracker.get_snapshots())`（L440）与 `per_period_sharpe(returns, ...)`（L441-443）只保留有限 `sharpe` 进 `sharpes`；`engines[param_id] = engine` 持有引擎（L450）；构造 `TrialRecord`（L471-490）；`compute_trial_stats(sharpes)`（L497-498）；`TrialsContext(search_id, n_attempts, n_trials, mean, std)`（L512）；`refresh_results(trials_context=ctx)`（L513-515）；`ledger.finalize`（L539-547）；`last_search = SearchSummary`（L553-563）。 | `batch_backtest/engine.py:336-564` |
| **F-17** | `core/nested_walk_forward.py` P-064b 输出：`FoldEvidence` 8 字段（`kind`/`fold_index`/`candidate_id`/`metrics`/`trades`/`skipped_reason`/`test_start`/`test_end`）；`NestedReport` 字段 6 个（`evidences`/`aggregate`/`robust_score`/`robust_weights`/`total_trades`/`global_skips`），`to_dict` 9 键（含派生 `valid_folds`/`positive_folds`/`positive_fold_ratio`/`skipped_folds`）；`FoldEvaluation` 3 字段（`pv` 切片、`trades`、`skipped_reason`）；`run_nested_walk_forward` 默认 `selector="sharpe_ratio"`，内层按候选有效折 `mean(getattr(metrics, selector))` 选择；`BacktestFoldEvaluator._cache` 存 `(pv, trades_df, trade_dates, warmup)`，`__call__` 返回测试窗 `pv` 切片；**报告/证据不含逐折或逐 trial 收益序列**。 | `core/nested_walk_forward.py:226-288`、`:532-647`、`:650-668`、`:749-840`、`:937-1029` |
| **F-18** | `core/oos.py`：`__all__` 增 `run_engine_with_trades`；`_execute_engine(dm, weights, *, initial_capital=..., include_trades=False)` 抽公共执行（旧 `run_engine` 委托且 `include_trades=False` 不触碰 executor/trade_log）；`_extract_trades` 返回 8 列交易表（缺失→空表，非 DataFrame→`LifecycleError`）；`run_engine_with_trades` 返回 `(pv, trades_df)`；`evaluate_strategy` 仍单次 `run_engine` + 切段。 | `core/oos.py:33-40`、`:89-182`、`:229-335` |
| **F-19** | `core/selection.py`：`PREREG_METRICS = ("dsr", "per_period_sharpe", "annualized_sharpe")`；`HypothesisSpec` 字段 4 个（`spec_id`/`domains`/`max_candidates`/`max_rounds=1`）；`max_rounds != 1` 抛 `HypothesisError("P-064a 仅支持 max_rounds=1（自适应多轮属 P-064c M6），当前=...")`；`ParamDomain` / `HypothesisSpec.expand_candidates` 确定性笛卡尔积；`Preregistration` 6 字段；`prereg_fingerprint`/`write_preregistration`/`load_preregistration`；`validate_candidates_against_prereg`；`ensure_search_before_confirmation`；`ConfirmationLedger`（`records`/`used`/`consume`）。 | `core/selection.py:25`、`:90-213`、`:239-459`、`:462-518` |
| **F-20** | `ConfirmationLedger` 仍无生产调用（仅 `core/selection.py` 定义与 `tests/test_p064a_fixed_n_selection.py` 调用）；`batch_backtest/engine.py` 仅消费预注册加载/校验/指纹（`load_preregistration`/`validate_candidates_against_prereg`/`ensure_search_before_confirmation`/`prereg_fingerprint`）；P-064b D-14 决定不接。 | `Grep` @`25c4ab2`；`batch_backtest/engine.py:359-390` |
| **F-21** | `agents/strategy_allocator.py`（859 行）：模块 docstring 列 MAB ε-greedy/UCB/Thompson、Online Learning Hedge/FTRL、Bayesian DLM+Kalman、RL 预留；`AllocationState` 持 `strategy_returns: (T,K)`；`BaseAllocator.allocate(evaluator, current_weights=None) -> np.ndarray`；`HedgeAllocator`（`w ∝ exp(-ηL)`；docstring 写对抗环境遗憾界 `O(sqrt(T·ln K))`）；`FTRLAllocator`（熵正则 `w ∝ exp(η cumulative_reward)`，可约束）；`UCBAllocator`、`ThompsonSamplingAllocator`、`MeanVarianceAllocator`；`MetaPolicy` 规则调参；`StrategyAllocationManager`（`allocator_type` ∈ {`hedge`,`ftrl`,`ucb`,`thompson`,`mean_variance`}，`update(strategy_returns, date=None, adapt_meta=True) -> np.ndarray`，`get_report()` 5 键）。 | `agents/strategy_allocator.py:1-14`、`:55-78`、`:354-655`、`:661-737`、`:745-859` |
| **F-22** | `agents/strategy_allocator.py` 被 `agents/multi_strategy_engine.py:44` 引用（L761、L891 构造 `StrategyAllocationManager`）；`core/` 无任何 `agents` import（唯一词命中为 `core/lifecycle.py:496` docstring「不 import agents」）；`tests/test_strategy_allocator.py` 13 个 test 函数。即路线②有 `agents/` 层现成分配器，但**未接 `core/` 回测/OOS/search 主链**。 | `Grep` @`25c4ab2`；`agents/multi_strategy_engine.py:44,761,891` |
| **F-23** | `core/negative_control.py` M7 安慰剂审计（P-064a）直接调用 `deflated_sharpe_ratio(returns[best_index], n_trials=len(pairs), trial_sharpe_ratio_std=trial_std, ...)`，同样使用 `n_trials` 而非 `N_eff`；`run_leakage_oracle` 复用 `core.lookahead`。 | `core/negative_control.py:131-185`（`:160-165`） |
| **F-24** | `core/metrics.py` `MetricsResult` 8 字段（`total_return`/`annual_return`/`annual_volatility`/`sharpe_ratio`/`max_drawdown`/`final_value`/`n_periods`/`risk_free_rate`；`max_drawdown` 非负量级）；`METRICS_METHOD` 6 键；`ANNUALIZATION_DAYS=252`、`DEFAULT_RISK_FREE_RATE=0.03`；与 `TRIALS_METHOD` 的 per-period 口径不同（F-01/F-05/F-06）。 | `core/metrics.py:16-47`；`core/trials.py:3-4`、`:28-30` |
| **F-25** | 契约锁与测试面：`tests/test_u_p051b_8_trials_multiple_testing.py` **16** 例（L62-70 锁声明 `multiple_testing` 6 键、`additional_info["trials"]` 7 键；T-15 锁 `generate_report` 6 参、`PerformanceAnalyzer.generate_report(self, output_dir)` 2 参、`TRIALS_METHOD` 9 键、声明 10 键、限制 5 条；L511-551）；`tests/test_p062_search_trial_registration.py` **16** 例（T-1 L147-199 锁 JSONL/CSV 9 列/summary 9 键；T-14 L717-741 锁 results 6 键、report_data 4 键、`additional_info` 仅 +`trials`）；`tests/test_validation_declaration.py` **4** 例（L81-88 锁 6 键默认全 None/corrected False）；`tests/test_a13_research_watermark.py` **10** 例；`tests/test_p064a_fixed_n_selection.py` **14** + `test_p064a_negative_control.py` **5**；`tests/test_p064b_nested_walk_forward.py` **16** + `test_p064b_release_gate.py` **4**；`tests/test_strategy_allocator.py` **13**；全仓 collect **2014**、golden **25**。 | `tests/`；E1 2026-12-16 |

### 2.1 关键结构缺口（相对 P-064c 范围）

- DSR 侧只认「调用方给的 `n_trials`」，无 `N_eff` 折减/相关性口径；`TrialsContext` 的 6 标量与 manifest 膨胀约束构成硬接口边界（F-03/F-09/F-25）。
- 逐 trial 收益序列在 `_run_search` 里已由 `snapshot_returns` 算出（F-16），但未落盘、未进入 ledger；`run_engine_with_trades` 可提供单次 `pv` + trades（F-18），但缺批量/持久化契约（F-15/F-17）。
- M5 三路线在 `core/` 全无实现（F-19 以外的 grep 0 命中；见 §3 P05/§2 F-21/F-22 的已有 `agents/` 分配器）；缺少逐候选 loss/return 流供 MCS/SPA 使用（与 M4 的收益序列需求同源）。
- M6 被 `HypothesisSpec.max_rounds=1` 明确挡在门外（F-19）；当前搜索为固定网格全枚举，无自适应停止/alpha 预算语义（F-16）。
- M8 的 provenance 字段已随 P-064a M3 落地（F-15），但 registry/审批/审核态等组织门禁没有代码落点（`core/registry.py` 未触及；本批不假设它存在字段）。
- 声明/水印只描述 DSR 维度的 capability（F-14）；任何 M4/M5/M6/M8 能力若对外声明，需加法式更新声明与 L5/L6 锁并保持默认 `corrected=False`。

---

## 3. E2 运行时探针（仓外 `%TEMP%\p064c_step1\probe_p064c.py`）

> 探针脚本与输出仅写仓外 `%TEMP%\p064c_step1\`（`probe_p064c.py` / `probe_out.txt`），仓内零写入；运行命令：`$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -B "$env:TEMP\p064c_step1\probe_p064c.py"`（exit 0）。夹具为合成 pkl（临时目录写入），不读仓内 `data/`。**警告披露**：P02/P05 夹具未生成 `universe/` → 引擎输出「未找到 universe 快照…survivorship 降级为 uncorrected」；P02 触发若干「BUY 现金不足，整单跳过」；P05 setup 打印「未指定因子文件」——均来自探针夹具，不影响探针读数，如实记录。

### P01 — `evaluate_trials` 只用 `n_trials`、无 `N_eff`

- **场景选择理由**：F-03/F-09 仅静态读码；需实测同一收益序列在 `n_trials=2` vs `n_trials=10` 下的 `sr0`/`dsr`/`corrected` 变化、`TrialsContext` 字段集与 `n_trials=1` 的分支，确认 M4 没有隐藏的 `N_eff` 入口。
- **夹具**：`returns = np.random.default_rng(20261216).normal(0.001, 0.01, 120)`；`TrialsContext("probe-N", N, N, 0.0, 0.05)`；`risk_free_rate_annual=0.03`；另测 `TrialsContext("probe-1", 20, 1, 0.0, 0.02)`。
- **读数**：`TrialsContext_fields = ['search_id','n_attempts','n_trials','trial_sharpe_ratio_mean','trial_sharpe_ratio_std','annualization_days']`；`n_trials=2` → `sr0=0.025987767214`、`dsr=0.618001548129`、`method=dsr`、`corrected=True`、`n_trials_out=2`；`n_trials=10` → `sr0=0.078729915067`、`dsr=0.389667940030`、`method=dsr`、`corrected=True`、`n_trials_out=10`；`sr0_n1=0.0`；`TRIALS_METHOD.n_trials="有效试验数（调用方提供；本模块不持有逐条数组）"`；`n_trials=1`（`n_attempts=20`）→ `insufficient_trials`、`corrected=False`、`sr0=None`、`dsr=None`。
- **结论**：DSR 对试验数的响应完全由调用方传入的 `n_trials` 与 `std` 决定；`evaluate_trials` 无收益矩阵/相关性入参；`TrialsContext` 没有 `N_eff` 字段，也没有任何 per-trial 数组。M4 若不新增接口/口径，现有 DSR 无法区分「10 个独立试验」与「10 个高度相关试验」。

### P02 — ledger 仅存标量 `sharpe`、`_run_search` 丢弃逐 trial 收益

- **场景选择理由**：F-15/F-16 只静态读码；需运行时确认真实 search 产物的 `trials.jsonl`/`trials.csv`/`summary.json` 键集，以及逐 trial 收益序列是否存在任何落盘字段。
- **夹具**：直接 `TrialLedger("probe-search", tmp)` append 一条最小 `TrialRecord` + `finalize`；另有小型真实搜索：`60` 工作日 × 4 代码，价格 `10*cumprod(1+N(0,0.01))`，`factor_random` 同 RNG 正态，`write_manifest=False`，`rebalance=N_days=3`，`run_param_grid({"target_count":[1,2,3]}, SearchOptions(search_id="probe-p064c", ledger_dir=ldir))`。
- **读数**：单条 ledger → `trials.jsonl` 行键 **12**（`error_kind`/`error_message`/`finished_at`/`output_dir`/`param_applied`/`param_fingerprint`/`param_id`/`params`/`search_id`/`sharpe`/`started_at`/`status`），`has_return_key=[]`；`trials.csv` 列 **9**；`summary.json` 键 **9**（`backfill`/`created_at`/`n_attempts`/`n_success_but_invalid`/`n_trials`/`search_id`/`status`/`trial_sharpe_ratio_mean`/`trial_sharpe_ratio_std`）。真实搜索：耗时 **6.27s**，`results_keys=['target_count=1','target_count=2','target_count=3']`，`summary` 9 键，`n_records=3`，记录键 12、`has_per_trial_returns_in_ledger=False`；`additional_info["trials"]` = `{'search_id':'probe-p064c','n_attempts':3,'n_trials':3,'sr0':0.09831498221406304,'dsr':0.0003298843917574762,'method':'dsr','corrected':True}`。
- **结论**：真实搜索路径已具备 `returns = snapshot_returns(tracker.get_snapshots())` 的中间量（F-16 L440），但只把有限 Sharpe 计为标量与 μ/σ 写入 summary；没有任何 per-trial 收益序列落盘或对象暴露（M4 需扩展出口）。

### P03 — M5 路线②已有 `agents/strategy_allocator.py` 运行时可用

- **场景选择理由**：F-21/F-22 是静态读码；需实测四类 allocator（hedge/ftrl/ucb/thompson）经 `StrategyAllocationManager.update` 输出的权重合法性、报告键与算法可用性，评估路线②复用代价。
- **夹具**：`StrategyAllocationManager(["s1","s2","s3"], allocator_type=<at>)`；15 轮 `rng.normal([0.001, 0.0006, -0.0002], 0.01, 3)` 更新。
- **读数**：`hedge` → 权重 `[0.33338, 0.334531, 0.332088]`，sum `1.0`；`ftrl` → `[0.326897, 0.341937, 0.331166]`，sum `1.0`；`ucb` → `[0.333011, 0.332132, 0.334856]`，sum `1.0`；`thompson` → `[0.338045, 0.321625, 0.340329]`，sum `1.0`；四者 `get_report()` 键均 5 个（`current_weights`/`evaluator_report`/`n_updates`/`portfolio_cumulative_return`/`portfolio_sharpe`）。
- **结论**：路线②（在线不取最大 / 集成权重）在 `agents/` 层有可直接运行的现成实现，且输入形态正是逐期策略收益 `(T,K)`；但它当前不是 `core/` 回测/search/OOS 主链的一部分，不能直接产出「不选单一冠军」的公开研究结论；M5 路线②复用需裁决跨层依赖与输出契约（U-P064c-5/U-P064c-6）。
- **夹具注记（Step 2 复审补）**：`ThompsonSamplingAllocator.allocate` 使用进程级全局 `np.random.normal`（`agents/strategy_allocator.py:567`），其权重取决于全局 RNG 消费历史，不可由本文档夹具逐位复算（复审共享 rng(7) 下 hedge/ftrl/ucb 逐位复现、thompson 不同）；thompson 读数为运行时一次采样，结构性结论（权重非负、和为 1、`get_report` 5 键）不受影响。

### P04 — `HypothesisSpec.max_rounds=1` 硬边界（M6 钩子）

- **场景选择理由**：F-19 静态读到限制文案，需运行确认 `max_rounds=2` 被拒及错误文本，作为 M6 的现有接口边界证据。
- **夹具**：`HypothesisSpec("probe", (ParamDomain("a",(1,2)),), max_candidates=2)`；对照 `max_rounds=2`。
- **读数**：字段 `['spec_id','domains','max_candidates','max_rounds']`；`max_rounds=1`、`candidate_count=2`；`max_rounds=2` → `HypothesisError`：`P-064a 仅支持 max_rounds=1（自适应多轮属 P-064c M6），当前=2`。
- **结论**：M6 不仅无 e-process/online-FDR 实现，连多轮候选生成协议也被 P-064a 明确挡住；当前 `batch_backtest` 固定网格搜索没有自适应循环/停止规则，M6 是纯新增前置，而非对现流程的局部补丁。

### P05 — 逐 trial 收益可从 `run_engine_with_trades` 派生，但 `NestedReport` 不含收益

- **场景选择理由**：F-17/F-18 涉及 P-064b 输出与加法出口；需运行时确认单次回测 pv 可 `pct_change` 得收益序列、索引含 DV-3 末日重复、交易表 8 列、嵌套报告 `to_dict` 不含收益/pv 键。
- **夹具**：40 工作日 × 4 代码，`close=(10+rank)*(1+0.002+0.001*rank)^steps*(1+0.02*sin(2π·steps/10))`，`high/low=1.02/0.98`，等权权重，`initial_capital=10_000_000`，零成本 `BacktestEngineV2.setup()` 后 `run_engine_with_trades`；另构造空 `NestedReport((), None, None, (0.6,0.4), None)`。
- **读数**：`pv_len=41`、`trade_dates_len=40`、`returns_len=40`、`finite=True`；`trades_len=154`、`trades_cols=['date','stock','side','quantity','price','amount','cost','net_amount']`；`NestedReport.to_dict()` 键 9 个（`aggregate`/`evidences`/`positive_fold_ratio`/`positive_folds`/`robust_score`/`robust_weights`/`skipped_folds`/`total_trades`/`valid_folds`），`nested_report_has_returns=False`；`FoldEvidence` 字段 8 个（`kind`/`fold_index`/`candidate_id`/`metrics`/`trades`/`skipped_reason`/`test_start`/`test_end`）。
- **结论**：M4/M5 所需的逐 trial 日收益序列在单次引擎出口可得（`pv.pct_change()`），但 P-064b 的 `NestedReport`/`FoldEvidence` 只保存汇总指标/交易数；若按折或按候选存收益，需要新的落盘出口/自定义 evaluator，不能从现有 `NestedReport` 反推。

### P06 — 声明/水印现状与 `TrialsResult` 驱动

- **场景选择理由**：F-13/F-14 涉及声明与水印联动边界；需运行时确认 `build_validation_declaration` 的键集、`multiple_testing` 6 键、水印在 `corrected=True` 时归零、默认 `requires_research_watermark=True`。
- **夹具**：`TrialsResult("s", 10, 5, 0.1, 0.9, "dsr", True)`；`build_validation_declaration(risk_free_rate=0.03, universe_report={}, execution_timing="next_open", multiple_testing_result=tr)`；`build_research_watermark(multiple_testing_applied=True)`。
- **读数**：声明键 **10** 个（`benchmark`/`execution_timing`/`known_limitations`/`multiple_testing`/`out_of_sample`/`pit_data`/`risk_free_rate`/`schema_version`/`sharpe_method`/`survivorship`）；`multiple_testing_keys` 6 个（`corrected`/`dsr`/`method`/`n_attempts`/`n_trials`/`search_id`）；`out_of_sample={'walk_forward_available': True, 'used_in_this_run': False}`；`known_limitations` 5 条；`watermark_applied_required=False`、`reasons=[]`；`requires_research_watermark()` 默认 `True`。
- **结论**：声明/水印只反映 DSR 栈的能力与本 run 的 `corrected`；M4/M5/M6/M8 若要改变对外声明（如 `n_eff`、方法字段、限制文案），必须加法式扩展并同步 L5/L6 测试；不改则公开面仍只声明「仅 DSR」。

---

## 4. 外部来源清单（F1 日期 / F2 版本 / F3 降级链）

> 所有外部来源均为 **T1**（期刊/出版社元数据、arXiv 预印本、官方/作者页），S1/S2 复用 P-064/P-062 已核记录；S3-S16 为本批新检索并核元数据。抓取深度限制逐项标注（摘要/片段/元数据级），**未把摘要级写成全文级**。

| ID | 来源 | Layer | 日期（发布 / 读取） | 版本/标识 | 用途 |
|---|---|---|---|---|---|
| **S1** | Bailey, D. H. & López de Prado, M.，「The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality」，*The Journal of Portfolio Management* 40(5):94−107 | **T1**（期刊/作者 PDF；复用） | 发布 2014-09-30／读取 2026-12-16（P-064/P-062 已核，本批复用） | DOI `10.3905/jpm.2014.40.5.094`；作者 PDF 摘要/正文片段含「N is the number of independent trials」 | K-1（DSR 以独立试验数 N 定义 SR₀）、K-2/K-4（winner's curse） |
| **S2** | Hansen, P. R.，「A Test for Superior Predictive Ability」，*Journal of Business & Economic Statistics* 23(4):365−380 | **T1**（Taylor & Francis 元数据/摘要级；复用） | 发布 2005-10／读取 2026-12-16（P-064 已核，本批复用） | DOI `10.1198/073500105000000063` | K-1/K-4（SPA 数据窥探检验存在性；不引公式） |
| **S3** | López de Prado, M. & Lewis, M. J.，「Detection of false investment strategies using unsupervised learning methods」，*Quantitative Finance* 19(9):1555−1565 | **T1**（期刊/作者 PDF 片段 + Crossref 元数据） | 发布 2019-07-10（online）／读取 2026-12-16 | DOI `10.1080/14697688.2019.1622311`；片段含「number of effectively uncorrelated tests (E[K])」、聚类与 False Strategy theorem | K-1（M4：E[K] 有效独立试验数） |
| **S4** | White, H.，「A Reality Check for Data Snooping」，*Econometrica* 68(5):1097−1126 | **T1**（Econometric Society 元数据级） | 发布 2000-09（月精度）／读取 2026-12-16 | DOI `10.1111/1468-0262.00152` | K-1/K-2/K-4（Reality Check 单步数据窥探检验；与依赖结构感知的 bootstrap） |
| **S5** | Romano, J. P. & Wolf, M.，「Stepwise Multiple Testing as Formalized Data Snooping」，*Econometrica* 73(4):1237−1282 | **T1**（Econometric Society 元数据 + 作者/公开 PDF 片段） | 发布 2005-07（月精度）／读取 2026-12-16 | DOI `10.1111/j.1468-0262.2005.00615.x` | K-2/K-4（StepM：FWE 控制与逐步改进） |
| **S6** | Hansen, P. R., Lunde, A. & Nason, J. M.，「The Model Confidence Set」，*Econometrica* 79(2):453−497 | **T1**（Econometric Society 元数据 + 公开 PDF 片段） | 发布 2011-02-14（online；March 2011 issue）／读取 2026-12-16 | DOI `10.3982/ECTA5771` | K-2（M5 路线①：MCS 存活集与覆盖概率） |
| **S7** | Cover, T. M.，「Universal Portfolios」，*Mathematical Finance* 1(1):1−29 | **T1**（Wiley/Crossref 元数据 + 摘要） | 发布 1991-01（月精度）／读取 2026-12-16 | DOI `10.1111/j.1467-9965.1991.tb00002.x` | K-3（M5 路线②：在线组合渐近匹配事后最优常权重组合） |
| **S8** | Arora, S., Hazan, E. & Kale, S.，「The Multiplicative Weights Update Method: a Meta-Algorithm and Applications」，*Theory of Computing* 8(1):121−164 | **T1**（期刊官方页 + Crossref 元数据） | 发布 2012-05-01／读取 2026-12-16 | DOI `10.4086/toc.2012.v008a006`；`theoryofcomputing.org/articles/v008a006/` | K-3（M5 路线②：MWU 遗憾界与专家集成） |
| **S9** | Ramdas, A., Grünwald, P., Vovk, V. & Shafer, G.，「Game-theoretic statistics and safe anytime-valid inference」，*Statistical Science* 38(4):576−601 | **T1**（Project Euclid 期刊页 + arXiv 预印本） | 发布 2023-11（期刊；arXiv v1 2022-10-04 / v2 2023-06-17）／读取 2026-12-16 | DOI `10.1214/23-STS894`；`arXiv:2210.01948v2` | K-5（M6：SAVI、e-process、任意停时有效性） |
| **S10** | Vovk, V. & Wang, R.，「E-values: Calibration, combination and applications」，*The Annals of Statistics* 49(3):1736−1754 | **T1**（IMS/Crossref 元数据 + 摘要） | 发布 2021-06-01／读取 2026-12-16 | DOI `10.1214/20-AOS2020` | K-5（M6：e-values 校准/合并与多重检验） |
| **S11** | Ramdas, A., Yang, F., Wainwright, M. J. & Jordan, M. I.，「Online control of the false discovery rate with decaying memory」，*NeurIPS 2017* pp. 5655−5664 | **T1**（NeurIPS proceedings + arXiv 预印本） | 发布 2017-12-04（proceedings；arXiv 2017-10-02）／读取 2026-12-16 | `arXiv:1710.00499v1` | K-5（M6：online FDR / mem-FDR、GAI++；proceedings 页码 5655-5664 未独立核验，arXiv 页已证 NIPS 2017 出版） |
| **S12** | Ramdas, A., Zrnic, T., Wainwright, M. & Jordan, M.，「SAFFRON: an adaptive algorithm for online control of the false discovery rate」 | **T1**（arXiv 预印本；ICML 2018） | 提交 2018-02-25 / v2 2019-07-10／读取 2026-12-16 | `arXiv:1802.09098v2` | K-5（M6：在线 FDR、alpha-wealth） |
| **S13** | Javanmard, A. & Montanari, A.，「Online rules for control of false discovery rate and false discovery exceedance」，*The Annals of Statistics* 46(2):526−554 | **T1**（IMS/Crossref 元数据 + 摘要） | 发布 2018-04-01／读取 2026-12-16 | DOI `10.1214/17-AOS1559` | K-5（M6：在线 α-investing / 依赖 p 值 / FDX） |
| **S14** | Kapoor, S. & Narayanan, A.，「Leakage and the reproducibility crisis in machine-learning-based science」，*Patterns* 4(9):100804 | **T1**（Cell/Elsevier 元数据 + 页面片段；WebFetch 遇 captcha，片段来自搜索结果） | 发布印刷 2023-09（Crossref published-print；在线日未单独取证）／读取 2026-12-16 | DOI `10.1016/j.patter.2023.100804` | K-6（M8：model info sheets 21 问、泄漏分类与可复现性） |
| **S15** | Nosek, B. A., Ebersole, C. R., DeHaven, A. C. & Mellor, D. T.，「The preregistration revolution」，*PNAS* 115(11):2600−2606 | **T1**（PNAS/Crossref 元数据 + 摘要） | 发布 online 2018-03-12（print 期次 2018-03-13）／读取 2026-12-16 | DOI `10.1073/pnas.1708274114` | K-6（M8：预注册分离 prediction/postdiction） |
| **S16** | Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D. & Gebru, T.，「Model Cards for Model Reporting」，*FAT\* '19* pp. 220−229 | **T1**（ACM/Crossref 元数据 + arXiv） | 发布 2019-01-29（arXiv 2018-10-05 / v2 2019-01-14）／读取 2026-12-16 | DOI `10.1145/3287560.3287596`；`arXiv:1810.03993v2` | K-6（M8：模型卡与透明报告） |
| **S17** | Berk, R., Brown, L., Buja, A., Zhang, K. & Zhao, L.，「Valid post-selection inference」，*The Annals of Statistics* 41(2):802−837 | **T1**（IMS/Crossref 元数据 + 摘要） | 发布 2013-04（April 2013 issue；月精度）／读取 2026-12-16（**Step 2 落回补源**） | DOI `10.1214/12-AOS1077` | §7 B-3c 被拒代价佐证（post-selection 推断普适保守；B-3c 仅「必须交付单冠军」时启用） |

- **F1 说明**：每行含 ISO 发布日期/读取日期（未取到具体日期者标年份/online 日期/月精度）；所有读取日 = 2026-12-16；S4/S5/S7 原稿日精度为推断，Step 2 P3-6 已订正为月精度。
- **F2 说明**：外部标识给 DOI 或 arXiv 版本号；S8 以期刊官方页 + DOI 为准（Crossref 题名返回空，已用官方页核对）；S9 同时给期刊 DOI 与 arXiv 版本。
- **深度限制（E5 披露）**：S1 为既有全抽出记录 + 作者 PDF 片段；S2/S4 元数据级（S2 摘要级）；S3/S5/S6 正文方法片段级（来自公开 PDF 搜索结果，未逐页通读）；S7/S8/S10/S13/S15/S16 摘要/元数据级；S9/S11/S12 摘要/导言级（arXiv API + 搜索结果片段，未逐节全文）；S14 页面片段级（Cell WebFetch 遇 captcha，以 Crossref + 搜索片段取证）。以上均已在 K/§5 的独立性口径中逐项扣减。

---

## 5. 关键结论（K-1..K-7；每条 ≥2 独立来源且 ≥1 T1）

| # | 结论 | 来源（独立性说明） |
|---|---|---|
| **K-1** | 选择偏差校正的阈值依赖「独立试验数 N」与试验 Sharpe 离散度；相关试验会使名义 N 高估独立信息量，需要用有效独立试验数（如聚类估计 `E[K]`）折减，并与依赖感知的数据窥探检验（Reality Check/SPA）互补。 | S3（T1：López de Prado & Lewis 2019，`E[K]`/聚类与 False Strategy theorem 片段）+ S4（T1：White 2000，Reality Check）+ S2（T1：Hansen 2005，SPA）三者独立（不同团队/工作）；S1（T1：Bailey & López de Prado 2014，DSR 定义 N 为独立试验数）与 S3 共享作者，**不计独立**，仅作公式口径佐证 |
| **K-2** | M5「不取最大」有三条成熟且代价不同的路线：① 报 MCS 存活集（不选单冠军）；② no-regret/在线集成（不选单一策略）；③ 必须选冠军时用 Reality Check/SPA/StepM 等数据窥探检验 + winner's curse 校正。 | ① S6（T1：MCS 定义/覆盖概率）；② S7（T1：Cover 1991）+ S8（T1：Arora et al. 2012）；③ S4（T1：White 2000）+ S2（T1：Hansen 2005）+ S5（T1：Romano & Wolf 2005）+ S1（T1：DSR 的 winner's curse）。跨路线为不同团队/年份 |
| **K-3** | 路线②的「不选而合」有在线学习理论保证：Universal Portfolios 在任意市场序列上渐近匹配事后最优常权重组合；Multiplicative Weights 对最佳专家有次线性遗憾界（界依赖候选数 K 与期数 T）。代价是放弃「单一冠军可解释性」，且需要逐期收益流与权重输出契约。 | S7（T1：arXiv/Wiley 摘要「asymptotically outperforms the best stock / same exponential rate as best constant rebalanced portfolio」）+ S8（T1：Theory of Computing 官方页摘要 + 搜索到的 Theorem 2.1 遗憾界片段）；两文独立团队/期刊 |
| **K-4** | 若必须交付单一冠军，数据窥探检验（Reality Check/SPA/StepM）通过 bootstrap 控制 FWE；其效力依赖对候选统计量相关矩阵/损失流的一致估计（而非 iid 假定），且与 DSR 的极端值校正互补。 | S4（T1）+ S2（T1）+ S5（T1：StepM 摘要/正文片段「asymptotically controls FWE，power improves upon single-step BRC」）+ S1（T1：DSR 期望最大 Sharpe 校正）；多团队独立；S2/S4 为元数据/摘要级（已披露） |
| **K-5** | 自适应/连续监控搜索不能用固定样本 DSR 公式——可选停止/偷看使名义显著性失效；anytime-valid 推断（e-process/confidence sequence 在任意停时有效）与 online FDR 控制（alpha-investing/LORD/SAFFRON 等）是对应工具，代价是必须预先定义 alpha 预算/错误率目标或接受更保守的推断。 | S9（T1：SAVI 摘要「remain valid at all stopping times…optional stopping」）+ S10（T1：e-values 校准/合并）+ S13（T1：Javanmard & Montanari 2018，在线 FDR/FDX）+ S11（T1：mem-FDR）+ S12（T1：SAFFRON）；S9/S11/S12 共享 Ramdas 但 S10/S13 为独立团队，S9 与 S10/S13 之间独立 |
| **K-6** | 组织门禁/文档化与统计校正互补：预注册把预测与事后解释分开；model info sheets/model cards 要求披露假设、数据、代码、模型版本、适用范围与局限；没有这些记录，泄漏和选择性报告不能被统计校正单独发现。 | S14（T1：Kapoor & Narayanan 2023，model info sheets 21 问/泄漏分类）+ S15（T1：Nosek et al. 2018，预注册）+ S16（T1：Mitchell et al. 2019，model cards）；三团队独立 |
| **K-7** | 本仓当前 M4/M5/M6/M8 全部缺实现，且各有前置：① `evaluate_trials` 仅消费 `n_trials`，`TrialsContext` 6 标量为 L1 锁，M4 只能加法式接入且需逐 trial 收益序列持久化（`_run_search` 已算出但丢弃）；② P-064b `NestedReport` 无收益序列，`agents/strategy_allocator.py` 有路线②现成件但未接 `core/`；③ `HypothesisSpec.max_rounds=1` 明确挡 M6 多轮；④ M8 provenance 已随 P-064a 落地，其余为 registry/流程面。 | 仓内 E3（`core/trials.py:53-68,228-282`；`batch_backtest/engine.py:440-450`；`core/nested_walk_forward.py:226-288,532-647`；`core/selection.py:153-160`；`core/trial_ledger.py:36-55,137-195`；`agents/strategy_allocator.py:745-859`）+ E2 P01-P06 + 外部 S1/S3/S6/S7/S9/S14 对照；仓内文件 T1 且多文件独立 |

> **单源/降级使用约束**：S2/S4 为元数据/摘要级，K-1/K-4 仅引其「方法存在/依赖感知」结论，不引具体公式；S3/S5/S6 为方法片段级（公开 PDF 搜索结果，未通读全文）；S8 数值遗憾界仅引官方摘要与搜索片段；S14 页面片段级（Cell captcha 未取全文）→ 只引其「model info sheets / 泄漏分类」存在性，不把细节数字当共识；S9 为期刊 + arXiv 版本，以摘要/导言级为准。

---

## 6. 缺口清单（G-1..G-12，按 P-064c 范围映射）

| # | 缺口 | 证据 | 级别 |
|---|---|---|---|
| **G-1** | M4 无 `N_eff`：`evaluate_trials` 直接用 `context.n_trials` 做 `expected_max_sharpe_ratio`；无相关性/聚类折减口径，`TrialsContext` 无 `n_eff` 字段或收益入参。 | F-02/F-03/F-09；P01；[RESEARCH_p064 G-4](RESEARCH_p064_selection_bias_mechanisms.md) | **P1**（若 M4 纳入；U-8） |
| **G-2** | M4 逐 trial 收益序列无持久化：`_run_search` 已计算 `snapshot_returns` 但只保留标量 `sharpe`；`TrialRecord`/JSONL/CSV/summary 无 returns 字段/文件；P-064b 报告也无收益序列。 | F-15/F-16/F-17；P02/P05；O-P062-5 同源 | **P1**（M4 前置） |
| **G-3** | M4 细节口径未定：收益序列长度/频率/复权/失败/无效 trial/存储预算/对齐 key 未定义；`N_eff` 估计（特征值参与率/聚类 E[K]/外部提供）与边界（N_eff≤N、至少 1、常数/相关为 0 等）未定；与 `TrialsContext`/manifest 的膨胀约束（F-03）冲突可能。 | F-03/F-15/F-16；P01/P02；S1/S3 | P2 |
| **G-4** | M4 契约兼容：`TrialsContext` 6 标量、`evaluate_trials` 判定表/`TrialsResult` 7 字段、`additional_info["trials"]` 7 键为 L1 锁；任何 `n_eff` 加法均须保持旧数值/默认行为不变，并同步 `tests/test_u_p051b_8_trials_multiple_testing.py` 16 例；`O-P064a-3` 混型撞键不影响本项（候选 id 显式）。 | F-03/F-04/F-09/F-25；K-7 | P2 |
| **G-5** | M5 三路线均无实现：`core/` 无 MCS/SPA/StepM/winner's curse/no-regret 集成；`agents/strategy_allocator.py` 虽有在线分配器（P03 可用），但不是 `core/` 回测/search 主链组件，也未输出 `不选冠军` 的研究报告形态。 | F-21/F-22；P03；[RESEARCH_p064 G-5](RESEARCH_p064_selection_bias_mechanisms.md) | P2 |
| **G-6** | M5 输入缺口：MCS/SPA/StepM 需要逐候选损失/收益流（或预测误差）与相关性结构；仓内只有逐 trial 标量 `sharpe`、逐折 `MetricsResult` 与逐日 pv 私有缓存，无统一候选 × 时间收益矩阵出口。 | F-15/F-16/F-17；P02/P05；S4/S5/S6 | P2 |
| **G-7** | M5 契约/裁决缺口：若走路线②，需要决定「集成权重如何进入回测/评估」与「不选冠军」的报告/门禁语义；若走①/③，需要新报告类型/存活集/校正 verdict；与 P-064b `NestedReport`/`ReleaseGate` 的接口未定义。 | F-17/F-21；P03/P05；S6/S7/S8 | P2 |
| **G-8** | M6 缺口：无 e-value/e-process/online FDR 原语；`HypothesisSpec.max_rounds=1` 硬拒绝多轮（错误文案指向 P-064c M6）；`run_param_grid` 全枚举无自适应停止/alpha 预算/轮次 alpha 分配。 | F-16/F-19；P04；[RESEARCH_p064 G-6](RESEARCH_p064_selection_bias_mechanisms.md) | P2（自适应搜索前置） |
| **G-9** | M8 缺口：provenance 字段（6 个可选）已落地，但无 `StrategyMeta`/registry 审核态（提议者/评估者/人审/approved 等）；`Preregistration` 只记录假设类与确认集，不含审批/角色分离；组织流程约定无法用现有字段表达。 | F-15/F-19；[RESEARCH_p064 G-8](RESEARCH_p064_selection_bias_mechanisms.md) | P3（多数为流程） |
| **G-10** | 声明/水印不联动：`multiple_testing` 6 键与 `KNOWN_LIMITATIONS` 5 条只反映 DSR；`out_of_sample.used_in_this_run=False`；若引入 M4/M5/M6/M8 能力/字段而不更新声明，报告公开面会低估/误述实际方法（或保持「未覆盖」保守声明）；改动会触 L5/L6 锁。 | F-14；P06；K-7 | P2 |
| **G-11** | 测试面零覆盖：无 M4/M5/M6/M8 测试；P-064c 若落码需新增测试文件并保 L1（16 例）/L5（4）/L6（10）/L7（16）/L8（25 golden）及 P-064a/b 用例全绿；新基线 collect 2014 / mypy 176·0 / black 380 / golden 25。 | F-25；E1 collect 2014 | P2 |
| **G-12** | 成本/性能未量化：逐 trial 收益序列 T×K 存储；N_eff 相关矩阵/聚类 O(K²T)/O(K³)；MCS/SPA/StepM 的 bootstrap（B 次重抽样）成本；M6 序列检验在线开销；是否需对测试夹具限规模/预算披露未定。 | F-16；P02（3 trial 6.27s）；S4/S6/S8 | P3 |

---

## 7. 方案对比（B-1..B-9；Step 3 裁决输入，此处为候选与调研倾向）

> 每个关键方案给出 ≥2 外部 T1 锚点（S1-S16）覆盖至少 3 个维度；**七维口径**：成本 / 收益 / 兼容 / 维护 / 升级潜力 / 短期 / 长期。Step 3 裁决时须明确选定方案、被拒方案代价与未决项。

| 方案 | 内容与七维要点（成本/收益/兼容/维护/升级/短/长） | 被拒替代 / 代价 | 调研倾向 |
|---|---|---|---|
| **B-1 M4 范围与收益序列持久化** | **B-1a** 纳入 M4 + 新逐 trial 收益落盘（sidecar 文件/加法字段，按候选 id + 交易日对齐）；成本=存储 T×K + 新 I/O，收益=可复算 `N_eff`/可用作 M5 输入，兼容=不改 L1 原字段/可选关闭，维护=需新契约测试，升级=支持后续任何 DSR/相关性研究，短期=新文件+函数，长期=数据资产。**B-1b** 仅保留接口、不落盘/延后。**B-1c** 仅落盘序列但不改 DSR。 | B-1b 代价=无法计算本仓 `N_eff`、O-P062-5 继续 pending；B-1c 代价=存而不用、成本无回报；B-1a/1c 锚点：S1（DSR 依赖 N；成本/收益）、S3（E[K] 需候选相关性/收益矩阵；成本/收益/长期）、S4/S2（依赖感知检验需损失流；兼容/维护） | **B-1a 待 U-P064c-1/3 裁决**；若范围收缩则 B-1b（先不落盘） |
| **B-2 M4 `N_eff` 估计口径** | **B-2a** 相关矩阵特征值参与率/有效维度（如 `(Σλ)²/Σλ²` 类，待 Step 3 定义）；成本低（O(K²T)），收益可解释但依赖谱结构，兼容=仅新函数，维护=边界需写明，短期快，长期可换。**B-2b** 相关性聚类 `E[K]`（López de Prado & Lewis 风格，ONC/聚类数）；成本中高（聚类+调参），收益处理分层相关，兼容=新函数/数据结构，维护=聚类参数敏感，长期研究向。**B-2c** 调用方显式提供 `n_eff`（纯加法字段，不做内置估计）。 | B-2c 依赖调用方正确性；B-2a 假设线性相关/近似；B-2b 增加复杂性与参数选择；锚点：S3（聚类 E[K]；成本/收益/长期）、S1（N 定义与保守方向；兼容/维护）、S4/S2（依赖结构；兼容/长期） | **B-2c 作为最小接口 + B-2a/2b 可插拔估计器**（留 Step 3 定默认） |
| **B-3 M5 路线选择** | **B-3a** MCS 存活集（纯函数/报告新类型）；成本中（bootstrap 重抽样 + 新统计件），收益强（不选冠军）、兼容=新类型不改旧、维护=需输入损失矩阵、升级=可后续组合、短期中、长期强。**B-3b** no-regret 集成（复用 `agents/strategy_allocator.py`）；成本低（已有分配器），收益=不选单一策略、兼容=需决定跨层依赖/权重接线、维护=两处代码合同、升级=可多分配器、短期快、长期=需评估组合表现。**B-3c** 必须选冠军时的 SPA/StepM/winner's curse（新统计件）；成本高（bootstrap/相关矩阵），收益=保留单一冠军叙事、兼容=新函数、维护高、长期依赖假设。**B-3d** 仅保留接口/文档。 | B-3a 代价=放弃单一冠军；B-3b 代价=放弃「最好」叙事且需要逐期收益流；B-3c 代价=复杂统计与假设（S17：Berk et al. 提醒 post-selection 推断普适保守）；B-3d 代价=能力空缺延续；锚点：S6（MCS；收益/成本/长期）、S7+S8（ultra portfolio/MWU；收益/兼容/长期）、S4+S2+S5（Reality Check/SPA/StepM；成本/维护/长期）、S1（winner's curse；收益/短期） | **先 B-3b 评估复用（成本最低）+ B-3a 作为研究向路线；B-3c 仅「必须交付单冠军」时启用**（延 U-P064c-5） |
| **B-4 M5 输入/输出契约与接线** | **B-4a** 新独立纯函数模块（如 `core/calibration*.py` 或 `core/selection` 加法）产出 `不选冠军` 结果（存活集/权重/校正 verdict），不改 `NestedReport` 旧字段；**B-4b** 扩展 `NestedReport`/`ReleaseGate` 加法字段；**B-4c** 仅在 `agents/`/报告层实现，不进 `core/`。 | B-4b 触及 P-064b 契约/测试面；B-4c 不可复用/难作为 release 证据；B-4a 代价=新类型协议；锚点：S6（存活集需新结果形态；收益/兼容）、S7/S8（权重/组合输出；兼容/维护）、S4/S5（逐候选损失流；成本/兼容） | **B-4a**（新独立 API；不改 P-064a/b 契约） |
| **B-5 M6 时机与形态** | **B-5a** 本批不实现，仅在 DESIGN 登记接口与前提（当前固定网格搜）；**B-5b** 增加 e-value/e-process/online FDR 纯函数原语（无自适应环路）；**B-5c** 扩展 `HypothesisSpec` 支持多轮 + alpha 预算/在线 FDR 接线。 | B-5c 触及 M1 契约/测试与搜索循环（成本高）；B-5b 原语若无消费方易空转；B-5a 代价=自适应搜索无防护（但本仓当前无此场景）；锚点：S9（SAVI/anytime-valid；收益/长期/成本）、S10（e-value 组合；兼容/维护）、S12/S13（online FDR；升级/长期） | **B-5a 延后（除非确认引入自适应搜索）；若纳入则 B-5b 起步**（延 U-P064c-7） |
| **B-6 M8 组织门禁范围** | **B-6a** 仅文档/流程约定 + 现有 provenance（零代码）；**B-6b** `core/registry.py`/`StrategyMeta` 加法审核态/审批字段（需契约测试）；**B-6c** 新增最小审计记录（proposer/evaluator/review_status 等，落 sidecar/台账）。 | B-6b 触及 registry/策略注册契约；B-6c 新文件/字段但与现有流程无消费；B-6a 零成本但无机械约束；锚点：S14（model info sheets；收益/长期）、S15（预注册；维护/兼容）、S16（model cards；升级/长期） | **B-6a 立即；若用户要求可机检则 B-6c**（U-P064c-8） |
| **B-7 声明/水印联动** | **B-7a** 本批不改 `core/validation.py`（保 L5/L6；在 DESIGN 登记方法/限制）；**B-7b** 加法式新增 `n_eff`/`calibration_method` 等声明字段并同步测试（旧默认形态不变）；**B-7c** 改能力常量/水印口径（风险高）。 | B-7b 改动测试锁且需版本化；B-7c 牵连 golden/水印 8 行真值表；B-7a 代价=公开声明仍只写 DSR（文档披露）；锚点：S1/S3（n_eff 语义需在结果/声明中可审计；兼容/维护）、S14（透明披露；收益/长期）、S16（报告字段；升级/长期） | **B-7a 默认；若 M4 上线且对外声明需要，再走 B-7b 加法式**（U-P064c-9） |
| **B-8 批次切分** | **B-8a** M4+M5+M6+M8 全量一批；**B-8b** 拆：先 M4 数据/接口 + M5 集成（核心统计），再把 M6/M8 作为条件触发后续；**B-8c** 只做 M4 或只做 M5。 | B-8a 风险集中（多个契约锁/新统计件）；B-8c 留下另一半缺口；B-8b 代价=多次十步流程；锚点：S3/S1（M4 收益矩阵依赖；成本/短期）、S6/S7/S9/S14（M5/M6/M8 各自前提；长期/维护） | **B-8b**（按依赖与成本拆；具体取舍 U-P064c-1） |
| **B-9 外部参考/参数化约束** | **B-9a** 所有阈值/权重/alpha 预算/聚类参数均参数化并在 DESIGN 写来源分层（不把某篇论文默认值当普适常数）；**B-9b** 直接采用文献默认值。 | B-9b 忽略本仓数据频率/样本量/成本，且 S3/S6/S10 等假设各异；B-9a 代价=DESIGN 需说明默认来源；锚点：S1/S3（N/N_eff 定义依赖试验数与离散度；维护/兼容）、S9/S10（alpha/时间预算；成本/长期）、S14/S15（流程参数；升级/长期） | **B-9a**（全部参数化；T3/T1 来源分层） |

---

## 8. 未决项（U-P064c-1..U-P064c-11；四元块，Step 3 裁决输入）

> **补充调研修订（2026-12-16）**：§8 的逐项补充证据与修订建议见 [RESEARCH_p064c_step3_supplement.md](RESEARCH_p064c_step3_supplement.md)（S18-S30 / Q1-Q3 / §5）；下表保留 Step 1-2 原始四元块，§8.1 给出回写摘要。

| # | 未决问题 | 判据（如何判定已解决） | 触发条件 | 当前倾向 | 证据等级 |
|---|---|---|---|---|---|
| **U-P064c-1** | 本批范围：M4/M5/M6/M8 哪些纳入、是否拆子批（承接 P-064 U-8/U-9） | Step 3 用户/设计裁决落回本文档/ DESIGN；范围与 §1.2 一致 | 进入 Step 3 前（用户裁决） | 建议按依赖优先：M4（含收益序列存储）与 M5（先路线②/接口）核心；M6 延后；M8 以文档/流程为主（B-8b） | E3/E2（本文档）+ S1/S3/S6/S7/S9/S14 |
| **U-P064c-2** | M4 如何接 DSR：加法式新函数/新字段（如 `n_eff`）还是仅独立函数；`TrialsContext` 6 标量是否保持不动 | Step 3 设计文档定义接口；L1 测试 16 例零回归（旧路径数值不变） | Step 3 | 保持 `TrialsContext` 6 标量 + `evaluate_trials` 旧行为；以独立函数/可选字段承接 `n_eff`（加法式） | E3 F-03/F-09/F-25；S1 |
| **U-P064c-3** | M4 逐 trial 收益序列落盘：位置/格式/键/长度/频率/复权/失败/预算 | Step 3 定义 schema 与测试断言；ledger 既有 L7 16 例兼容或版本化 | Step 3（若 M4 纳入） | 以 sidecar 收益文件或 `SearchOptions` 可选字段落盘，键含 `search_id/param_id/date`，保持 JSONL/CSV/summary 旧键不破；零新依赖（numpy/csv/npz 等；格式 Step 3 定） | E3 F-15/F-16；E2 P02；S1/S3 |
| **U-P064c-4** | `N_eff` 估计口径与边界（参与率/聚类 E[K]/外部输入；N_eff∈[1,N]；常数/缺样本处理） | Step 3 给出公式、默认、边界与测试向量；默认输出可复算 | Step 3 | 先提供「调用方显式 `n_eff`」+ 可插拔估计器（先简单相关/参与率或聚类之一，具体待设计）；不得静默降级 | S1/S3/S4；E3 F-09 |
| **U-P064c-5** | M5 路线：MCS / no-regret 集成 / SPA+StepM+winner's curse / 仅接口 | Step 3 选定路线并写被拒代价；接口与测试映射落 IMPL | Step 3 | 优先评估路线②复用 `agents/strategy_allocator.py`（成本最低）+ 接口支持路线①/③；路线③仅在必须交付单一冠军时 | S6/S7/S8/S4/S2/S5；E3 F-21/F-22；E2 P03 |
| **U-P064c-6** | M5 输入/输出契约：逐 trial 收益/损失流；输出为存活集/权重/verdict；与 `NestedReport`/`ReleaseGate`/报告关系 | Step 3 定义输入矩阵与输出类型；独立测试文件；不破 P-064b 锁 | Step 3 | 新独立纯函数/结果类型；不原地改 `NestedReport`；与 M4 收益序列共享入口 | S6/S7/S4/S5；E3 F-17/F-18；E2 P05 |
| **U-P064c-7** | M6 是否纳入：当前固定网格无自适应；若纳入是仅原语还是改 `HypothesisSpec.max_rounds`/多轮+alpha 预算 | Step 3 裁决；如改 `HypothesisSpec` 须同步 P-064a 测试并版本化 | Step 3（用户裁决） | 当前无自适应搜索 → 本批延后（B-5a），仅在 DESIGN 登记触发条件与接口预留 | S9/S10/S12/S13；E3 F-19；E2 P04；P-064 §1.4 M6 |
| **U-P064c-8** | M8 范围：仅流程约定 + 现有 provenance，还是 registry 审核态/审计字段 | Step 3 裁决；若改 `StrategyMeta`/`core/registry.py` 须过 ADR-0010 三问 + 契约测试 | Step 3 | 本批以文档/流程约定（B-6a）；可机检需求出现再做 B-6c | S14/S15/S16；E3 F-15/F-19 |
| **U-P064c-9** | 声明/水印联动：是否加法式扩展 `multiple_testing`（`n_eff`/`method`/`calibration`）、`KNOWN_LIMITATIONS`、`out_of_sample`；L5/L6 测试同步 | Step 3 裁决；旧默认形态不变 + 测试同步；无 golden 重录 | Step 3（若 M4/M5 对外声明需要） | 默认 B-7a 不动；若上线 M4 且公开结果含 `n_eff`，则加法式扩展并同步 L5/L6（B-7b） | E3 F-13/F-14/F-25；E2 P06；S1/S14 |
| **U-P064c-10** | 依赖/性能/测试门禁：零新依赖；N_eff/聚类/SPA/MCS 成本；测试夹具规模；基线记账 collect 2014 / mypy 176 / black 380 / golden 25 | Step 3 成本表 + IMPL 低效排除；Step 9 门禁全绿 | Step 3/5 | 零新依赖（numpy/scipy 已有）；新测试独立文件；复用合成夹具；成本在 DESIGN 披露，不承诺优化 | E3 F-16/F-25；E2 P02；S4/S6/S8 |
| **U-P064c-11** | 与 P-064b/P-064a 的接线边界：是否用 `NestedReport` 的逐折 `pv`；是否影响 U-P064a-1/O-P064a-3/O-P064b-1..5 | Step 3 明确不改 P-064a/b 既有契约与观察项；必要时加法式互操作 | Step 3 | 不改 `NestedReport`/`ConfirmationLedger`；M4/M5 以 M4 新收益出口或自定义 evaluator 对接；所有旧观察项继续留观察 | E3 F-17/F-19/F-25；E2 P05；PROGRESS §1.4 |

### 8.1 补充调研回写（2026-12-16；详见 supplement §5）

| # | Step 1-2 倾向 | 修订建议（摘要） | 依据（新增） |
|---|---|---|---|
| **U-P064c-1** | B-8b：M4+M5 核心；M6 延后；M8 文档/流程 | 维持 B-8b；M4=收益 sidecar+显式 `n_eff` 接口；M5=路线② core 协议+调用层/agents 适配；M6 延后；M8 流程 | S18-S27、Q1-Q3 |
| **U-P064c-2** | 独立函数/可选字段加法式 | 首选独立新纯函数（显式 `n_eff`）；旧 `TrialsContext`/`evaluate_trials`/`TrialsResult`/`TRIALS_METHOD` 零改动；可选关键字须默认 `None` 并重审 L1 精确集合锁 | S1/S3/S21、Q1 |
| **U-P064c-3** | sidecar 或 `SearchOptions` 可选字段；零新依赖 | opt-in sidecar `.npz` compressed + 显式 dtype + `allow_pickle=False`；仅有效 trial/不补零；旧 JSONL/CSV/summary 锁不动；**parquet 排除**（pyarrow 仅 streamlit 可选组传递） | S28/S29、Q2/Q3 |
| **U-P064c-4** | 调用方显式 `n_eff` + 可插拔估计器 | 显式 `n_eff∈[1,n_valid]` fail-loud 为最小契约；Li-Ji/PR/ONC 风格 opt-in 且记录 method/参数/seed + 敏感性披露；禁止静默默认/回退 | S20/S21/S30、Q1 |
| **U-P064c-5** | 路线②复用 `agents/strategy_allocator.py` + 接口①/③；③仅必须单冠军时 | 路线②用 core 协议 + agents/调用层适配（**core 不 import agents**；Thompson 全局 RNG 需注入/排除）；①/③仅接口预留（`arch`/R MCS 非零依赖；SPA/StepM 缺 benchmark 流） | S18/S19、§3 |
| **U-P064c-6** | 新独立纯函数/结果类型；不改 NestedReport；共享收益 | 维持；输入 `T×K` 矩阵（+候选/日期/可选 benchmark）；输出存活集/权重/verdict 伴审计元数据；独立测试 | S6/S7/S18/S19、P05 |
| **U-P064c-7** | 延后 B-5a，登记触发条件/预留 | 维持延后（`confseq` alpha/C++、成熟实现为 R `onlineFDR`/`safestats`；无自适应消费方） | S9-S13、S25-S27、P04 |
| **U-P064c-8** | B-6a 文档/流程；可机检再 B-6c | 维持 B-6a；锚点更新 **SR 26-2**（2026-04-17，取代 SR 11-7/SR 21-8）effective challenge/独立审查/局限披露；MLflow/Model Card 仅字段参照 | S22/S23/S24 |
| **U-P064c-9** | 默认 B-7a；公开 `n_eff` 则 B-7b 加法式 | 维持 B-7a；若公开 `n_eff`/method 或 M5 新结论走 B-7b 并同步 L5/L6；无 golden 重录/默认 `corrected=False` 不变 | S22/S23/S24、P06 |
| **U-P064c-10** | 零新依赖；新测试独立；成本披露 | 零新依赖确认（核心 deps 无 arch/pyarrow/fastparquet）；Q1/Q2 成本量化；低规模夹具+独立测试文件；基线不变 | Q1-Q3、S18/S19/S28/S29 |
| **U-P064c-11** | 不改 `NestedReport`/`ConfirmationLedger`；新收益出口/自定义 evaluator | 维持；M4 sidecar 从 `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；旧观察项留观察 | §3、P05、F-16/F-17 |

### 8.2 裁决落回（2026-12-16）：U-P064c-1..9 采纳补充调研修订建议

| # | 裁决 | 关键约束 / 落点 |
|---|---|---|
| **U-P064c-1** | **B-8b**：本批核心 = M4（收益 sidecar + 显式 `n_eff` 接口）+ M5（路线②接口化，①/③仅接口预留）；M6 延后（B-5a）；M8 文档/流程（B-6a） | M5 适配层不反向依赖 `agents`；范围以 §8.2 为准 |
| **U-P064c-2** | **独立新纯函数（显式 `n_eff`）**；旧 `TrialsContext` 6 标量 / `evaluate_trials` / `TrialsResult` 7 字段 / `TRIALS_METHOD` 9 键 / `additional_info["trials"]` 7 键零改动 | 如确需可选关键字：默认 `None`、旧数值逐位不变、同步 L1 精确集合锁 |
| **U-P064c-3** | **opt-in sidecar `.npz` compressed + 显式 dtype + `allow_pickle=False`**；`snapshot_returns` 唯一口径；仅有效 trial、不补零；旧 JSONL 12 键 / CSV 9 列 / summary 9 键锁不动；**parquet 排除** | `SearchOptions` 可选字段默认关闭/None；不静默截断/对齐；长度不一致 fail-loud 或变长存储 |
| **U-P064c-4** | **显式 `n_eff ∈ [1, n_valid]` fail-loud 最小契约 + 可插拔 opt-in 估计器（Li-Ji 特征值 / 谱参与率 / ONC 风格）**；必须记录 `method`/参数/`seed` 并做敏感性披露；禁止暗设默认、静默回退 `n_trials` 或越界 clamp | 仅基于对齐的有效 trial 收益；常数/零方差/缺样本/秩亏/负相关边界在 DESIGN 写明 |
| **U-P064c-5** | **路线②优先**：core 纯协议/结果类型 + `agents/` 或调用层适配器（**core 不 import agents**；Thompson 全局 RNG 须注入或排除）；路线①/③本批仅接口/类型预留（不引入 `arch`/R MCS；路线③仅「必须交付单一冠军」时启用且需 benchmark 损失流） | 不利用 import-linter C2 未列 `agents` 的盲区 |
| **U-P064c-6** | **新独立纯函数/结果类型**；输入 `T×K` 收益/损失矩阵（+候选 id/日期；路线③加 benchmark）；输出存活集 / 权重序列 / verdict 伴审计元数据；不改 `NestedReport` / `ReleaseGate`；与 M4 sidecar 共享读取；独立测试文件 | 输出须含 `method`/`alpha`/`size`/`reps`/`block_size`/`seed` 等参数 |
| **U-P064c-7** | **B-5a 延后**：本批不实现 M6；仅在 DESIGN 登记触发条件与接口预留；不改 `HypothesisSpec.max_rounds=1` | 出现自适应候选生成/多轮/连续监控时再立项（B-5b 起步） |
| **U-P064c-8** | **B-6a**：文档/流程约定 + 现有 provenance；流程锚点 **SR 26-2**（2026-04-17，取代 SR 11-7/SR 21-8）；MLflow/Model Card Toolkit 仅作字段模板参照；不改 `PluginEntry`/`StrategyMeta`；可机检需求出现再做 B-6c | 不引入 MLflow/TF 依赖；B-6b 须另过 ADR-0010 三问 |
| **U-P064c-9** | **B-7a 默认不动**；若 M4 公开 `n_eff`/method 或 M5 新结论，则 **B-7b 加法式**并同步 L5/L6 精确集合锁 | 能力常量 / 默认 `corrected=False` / 水印语义 / golden 零改动 |

> **未在本轮裁决范围**：U-P064c-10（依赖/性能/测试门禁）与 U-P064c-11（与 P-064a/b 接线边界）继续按 Step 3 DESIGN 输入处理，不视为已关闭。本裁决关闭 U-P064c-1..9；Step 3 DESIGN 以本表 + [RESEARCH_p064c_step3_supplement §5/§6](RESEARCH_p064c_step3_supplement.md) 为实现/测试依据。（**后续状态**：U-P064c-10/11 已于 2026-12-17 由用户指令关闭，见 §8.3。）

### 8.3 后续关闭（2026-12-17，用户指令「提交并关闭 U-P064c-10/11」）

> 本小节记录 U-P064c-10/11 的最终关闭与终态证据；不修改 §8/§8.1/§8.2 的原始四元块与 2026-12-16 裁决记录。

| # | 关闭状态 | 关闭依据（终态证据） |
|---|---|---|
| **U-P064c-10** | **已关闭（2026-12-17）** | 按 Step 3 设计约束落地并实测：零新依赖（`pyproject.toml`/`uv.lock`/`.github/` 零 diff，无 `arch`/`pyarrow`/`fastparquet`）；成本已披露（DESIGN §3.2 Q1/Q2）；新测试独立 2 文件 24 例 + 低规模合成夹具；门禁终态 collect **2038** / 全量 **2037 passed + 1 skipped**（322.28s）/ mypy **178 files 0**（无 numba 基线口径；as-is 仅既有 `core/engine_v3_vector.py:94`）/ black **384 unchanged** / lint **3 kept, 0 broken** / `uv lock --check` exit 0 / 新模块覆盖 **94%·100%** / golden **25** 零重录（CHECKLIST §10.1/§12.7） |
| **U-P064c-11** | **已关闭（2026-12-17）** | 按 Step 3 设计约束落地：不改 P-064a/b 既有契约（`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py`/`core/trials.py` 等既无 diff；`NestedReport`/`FoldEvidence`/`ReleaseGate`/`ConfirmationLedger`/`HypothesisSpec` 零改）；M4 sidecar 从 `batch_backtest/engine.py` `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；M5 共享 `read_trial_returns`/直接矩阵；未使用 `NestedReport` 逐折 `pv`；旧观察项 U-P064a-1/O-P064a-3/O-P064b-1..5 保持原状态（不夹带修复） |

- **最终状态**：U-P064c-1..9（2026-12-16 裁决）+ U-P064c-10/11（2026-12-17 用户指令关闭）全部闭合；**已提交并推送 origin/master（提交 8951e12，0097f7a..8951e12；2026-12-17 用户授权）**；O-1..O-8 已在 PROGRESS §1.4 建行（O-P064c-1..8，见 PROGRESS §3.169）。

---

## 9. 检索通道与降级链（F3）

- **补充轮（Step 3 前置，2026-12-16）**：新增 WebFetch 官方文档/PDF（Fed SR 26-2、arch、OpenQuant、MLflow、TF Model Card Toolkit、Bioconductor、PyPI、CRAN、NumPy、pandas）、Crossref `query.bibliographic`（Li & Ji 2005）、PyPI/CRAN/Bioconductor 包页与本地依赖核验（Q3）；新增 **S18-S30（13 条全 T1）** 与 F4 **13/13** 核验；页面/版本差异与未验证线索（arch 文档版本页 7.2.0/9.0.1 vs PyPI 9.0.0；CRAN MCS index 0.2.0 vs canonical 0.2.1；SR 11-7 已被 SR 26-2 取代；OpenQuant 自述未人工审阅；T4 线索 `dsr.marketmaker.cc` 不采用）详见 [RESEARCH_p064c_step3_supplement §9](RESEARCH_p064c_step3_supplement.md)。

- **通用检索（WebSearch）**：用于定位 MCS（Econometrica/Wiley）、Universal Portfolios、Arora et al.、López de Prado & Lewis、SAVI、online FDR/SAFFRON、Kapoor & Narayanan、Nosek、Mitchell、Berk et al.、Romano & Wolf 及 Meucci 等条目；**MCS 的 Crossref 查询返回 `[]`**，改用 WebSearch + Crossref DOI 直查 + 公开 PDF 片段取证。**Step 2 落回补源**：Berk et al. 2013（Valid post-selection inference，DOI `10.1214/12-AOS1077`）在 §7 B-3c 被引但原稿未入表（复审 P3-7）→ 补入 §4 S17（主会话 Crossref API 已核：五作者/41(2):802-837/2013-04）；Meucci（Managing Diversification, Risk 22(5):74-79）仅检索线索、未用于任何结论，不入表。
- **标识符解析（mcp_paper-search Crossref / WebFetch Crossref API / arXiv API）**：对 S1/S3-S16 逐条解析题名/作者/卷期/DOI/日期；**降级记录**：① `mcp_paper-search_search_crossref` 对「Detection of false investment strategies using unsupervised learning methods」返回 `[]` → 用 WebSearch 找到 DOI `10.1080/14697688.2019.1622311` 后再用 `get_crossref_paper_by_doi` 命中；② `get_crossref_paper_by_doi` 对 `10.1016/j.patter.2023.100804` 与 `10.1214/20-aos2020` 返回 `{}`（空响应）→ 对 Kapoor 改用 `WebFetch https://api.crossref.org/works/10.1016/j.patter.2023.100804` 命中（volume 4 / issue 9 / page 100804 / published-print 2023-09），对 Vovk & Wang 采用前一次 Crossref 搜索结果中的完整元数据（Ann Stat 49(3):1736-1754, 2021-06-01）；③ `WebFetch` 访问 Cell 全文页 `https://www.sciencedirect.com/science/article/pii/S2666389923001599` 遇 **captcha**（未获取正文）→ 使用 Crossref 元数据 + WebSearch 的 cell.com 页面片段取证，并在 §4/§5 标注「页面片段级」；④ arXiv API 经 `WebFetch` 返回 4 条 entry（1810.03993v2 / 1710.00499v1 / 2210.01948v2 / 1802.09098v2）全部命中；⑤ SAVI 的期刊版本（Statist. Sci. 38(4):576-601, Nov 2023, DOI 10.1214/23-STS894）由 Project Euclid 搜索与期刊目录页确认。
- **降级跳数**：**来源层级 0 降级**（全部为 T1 期刊/出版社/arXiv/作者 PDF/官方页）；**通道回退若干次**（MCP Crossref 空结果/空响应 → WebSearch / WebFetch Crossref API / Project Euclid；Cell 全文 captcha → Crossref + 搜索片段），均已在上文逐项登记，未静默跳过。
- **未取项（E5）**：S1/S2 之外的期刊正文未逐页通读；S2/S4 元数据/摘要级；S3/S5/S6 公开 PDF 方法片段级；S14 Cell 正文被 captcha 挡住仅页面片段；S8 Crossref 题名回空，以期刊官方页补核；未检索到「TSP 的 M4-M8 实现」参考（TSP 只给嵌套 walk-forward，无 M4-M8；本批不以 TSP 为 M4-M8 依据）。

---

## 10. Step 1 自检（2026-12-16 执行完毕）

- [x] E3 事实 **25** 条（F-01..F-25），全部绑定 `25c4ab2` 行号（读取时工作树干净；`git status --porcelain` 空）；
- [x] E2 探针 **6** 组（P01-P06），逐组写场景理由、夹具、读数与结论；探针脚本与输出仅存仓外 `%TEMP%\p064c_step1\`（`probe_p064c.py` / `probe_out.txt`），仓内零写入；universe/现金不足/未指定因子文件警告已披露；
- [x] 外部来源 **17** 行（**17 T1**），全部标 Layer + 日期（发布/读取）+ 版本/标识（F1/F2）；S1/S2 复用既有已核记录，S3-S16 本批检索，S17 为 Step 2 落回补源（Berk et al. 2013）；摘要/片段/元数据级限制已在 §4/§5 逐条披露；
- [x] 关键结论 **7** 条（K-1..K-7），每条 ≥2 独立来源且 ≥1 T1；独立性口径与 S1↔S3 同作者扣减、S2/S4 级别限制逐条写明；
- [x] 缺口 **12**（G-1..G-12）、方案 **9** 组（B-1..B-9，均含 ≥2 外部 T1 锚点覆盖 ≥3 维度）、未决 **11**（U-P064c-1..U-P064c-11，四元块字段齐全），与 §1.2 范围一致；
- [x] 范围边界：P-064a/b 已完成不重开；PBO/CSCV、DSR 公式重写不在范围；TSP 仅学思想/零代码复制；U-8/U-9 展开为 U-P064c-1/5/7/8 等待裁决项，未擅自定范围；
- [x] 零代码/测试改动（纯文档）；基线读数 @`25c4ab2`：collect 2014（E1 实测 15.04s）/ 全量 2013+1 skipped（沿用 P-064b 终态 416.97s）/ mypy 176·0 / black 380 / lint 3 kept / golden 25（纯文档步未重跑全量门禁，E5 披露）；
- [x] **Step 2 独立复审已完成**：PASS-WITH-COMMENTS（0 P1 / 0 P2 / 7 P3 全落回，见 §11）；E3 25/25 命中、E2 P01-P06 独立重放一致、F4 16/16 命中（S17 为落回补源，主会话 Crossref 已核）。

---

## 11. Step 2 复审记录（2026-12-16 执行完毕）

> **复审形态**：独立 general-purpose **只读**子代理复审——禁改仓内文件；未读作者探针目录 `%TEMP%\p064c_step1\`；自写探针落 `%TEMP%\p064c_step2\`（`probe_p064c_step2.py` / `probe_out.txt`）独立重放；外部引用逐条独立解析（WebFetch Crossref API 14 条 + theoryofcomputing.org 官方页 + arXiv abs 页 4 条；arXiv 批量 API 被出口代理限流 → 按 F3 换 abs 页，未静默跳过）。
> **异质性披露（如实）**：复审为同会话独立只读子代理（基座 GLM-5.3-Flash 由运行环境决定，与作者采样参数无耦合保证），**非严格异构**；独立性靠「不读作者探针 + 自写探针 + 独立读码 + 独立 Web 解析 + 仓内零写入」保障。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 0 P2 / 7 P3**，全落回，见 §11.3）。E3 **25/25 命中**；E2 P01-P06 **独立重放一致**（P02b `sr0=0.09831498221406304`/`dsr=0.0003298843917574762` **逐位复现**；P03 thompson 夹具欠定已归因并补披露）；F4 **16/16 命中、元数据错配 0**；collect **2014** / `-k golden` **25** 复现一致；全量 pytest/mypy/black/lint 未重放（如实披露，沿用 P-064b 终态口径）。放行 Step 3。

### 11.1 F4 引用验证表（复审者独立解析）

| 引用 | ID | 验证方式 | 状态 | 命中 / 差异 |
|---|---|---|---|---|
| S1 Bailey & López de Prado 2014 | DOI `10.3905/jpm.2014.40.5.094` | Crossref API | **已验证（T1）** | JPM 40(5):94-107、2014-09-30、两作者一致 |
| S2 Hansen 2005 | DOI `10.1198/073500105000000063` | Crossref API | **已验证（T1）** | JBES 23(4):365-380、2005-10、作者一致 |
| S3 López de Prado & Lewis 2019 | DOI `10.1080/14697688.2019.1622311` | Crossref API | **已验证（T1）** | QF 19(9):1555-1565、online 2019-07-10 |
| S4 White 2000 | DOI `10.1111/1468-0262.00152` | Crossref API | **已验证（T1）** | Econometrica 68(5):1097-1126、2000-09；差异：原稿日精度（P3-6 落回改月精度） |
| S5 Romano & Wolf 2005 | DOI `10.1111/j.1468-0262.2005.00615.x` | Crossref API | **已验证（T1）** | Econometrica 73(4):1237-1282、2005-07；日精度同 P3-6 |
| S6 Hansen/Lunde/Nason 2011 | DOI `10.3982/ECTA5771` | Crossref API | **已验证（T1）** | Econometrica 79(2):453-497、created 2011-02-14、issue 2 = March 2011 |
| S7 Cover 1991 | DOI `10.1111/j.1467-9965.1991.tb00002.x` | Crossref API（含摘要） | **已验证（T1）** | Math. Finance 1(1):1-29、1991-01；摘要含「asymptotically outperforms the best stock」「same exponential rate of growth」；日精度同 P3-6 |
| S8 Arora/Hazan/Kale 2012 | DOI `10.4086/toc.2012.v008a006` | Crossref + theoryofcomputing.org | **已验证（T1）** | Crossref title 确为空串（原稿披露属实）；官方页 Vol 8 (2012) Article 6 pp.121-164、Published May 1 2012、三作者一致 |
| S9 Ramdas et al. 2023（SAVI） | DOI `10.1214/23-STS894` + `arXiv:2210.01948` | Crossref + arXiv abs | **已验证（T1）** | Statist. Sci. 38(4):576-601、2023-11；arXiv v1 2022-10-04 / v2 2023-06-17、四作者一致 |
| S10 Vovk & Wang 2021 | DOI `10.1214/20-AOS2020` | Crossref API | **已验证（T1）** | Ann. Statist. 49(3):1736-1754、2021-06 |
| S11 Ramdas et al. 2017 | `arXiv:1710.00499` | arXiv abs 页 | **已验证（T1）** | 题名/四作者/v1 2017-10-02、Comments 明示 NIPS 2017 proceedings；proceedings 页码未独立核验（已落回 §4 注记） |
| S12 SAFFRON | `arXiv:1802.09098` | arXiv abs 页 | **已验证（T1）** | 题名/四作者/v1 2018-02-25 / v2 2019-07-10；「ICML 2018」arXiv 页未标注（PMLR v80 属实，不构成错配） |
| S13 Javanmard & Montanari 2018 | DOI `10.1214/17-AOS1559` | Crossref API | **已验证（T1）** | Ann. Statist. 46(2):526-554、2018-04、题名/作者一致 |
| S14 Kapoor & Narayanan 2023 | DOI `10.1016/j.patter.2023.100804` | Crossref API | **已验证（T1）** | Patterns 4(9):100804、published-print 2023-09、题名/作者一致（未抓 sciencedirect 正文） |
| S15 Nosek et al. 2018 | DOI `10.1073/pnas.1708274114` | Crossref API | **已验证（T1）** | PNAS 115(11):2600-2606；online/issued 2018-03-12、published-print 2018-03-13（P3-5 落回双日期标注） |
| S16 Mitchell et al. 2019 | DOI `10.1145/3287560.3287596` + `arXiv:1810.03993` | Crossref + arXiv abs | **已验证（T1）** | FAT\* '19 pp.220-229、2019-01-29；arXiv v1 2018-10-05 / v2 2019-01-14、9 作者一致 |

> **S17（落回补源，P3-7）**：Berk, Brown, Buja, Zhang, Zhao，「Valid post-selection inference」，*Ann. Statist.* 41(2):802-837，DOI `10.1214/12-AOS1077`——§7 B-3c 被引但原稿未入表；落回补入 §4。**元数据由主会话经 Crossref API 核验命中**（五作者/卷期页/2013-04），未经复审者独立解析，如实标注。

### 11.2 E3 / E2 / E1 抽验与重放

- **E3**：**25/25 逐条命中**（@`25c4ab2`；行号微瑕 3 处见 §11.3 P3-1/P3-2/P3-3，实质断言全部成立）；测试面计数 16/16/14/5/16/4/4/10/13 独立复核一致；`additional_info["trials"]` 7 键 / 声明 6 键 / CSV 9 列 / summary 9 键 / L1-L8 契约锁断言抽查一致。
- **E2 独立重放**（复审自写探针，未读作者脚本）：P01 sr0/dsr **逐位一致**（N=2 → 0.025987767214029695 / 0.6180015481294096；N=10 → 0.0787299150672875 / 0.38966794003045946）；P02a 键集一致（jsonl 12 键/CSV 9 列/summary 9 键、无 returns）；P02b **数值逐位复现**（sr0=0.09831498221406304、dsr=0.0003298843917574762，3 records、`has_per_trial_returns_in_ledger=False`）；P03 hedge/ftrl/ucb 逐位一致，thompson 夹具欠定（全局 `np.random`，`agents/strategy_allocator.py:567`）→ 归因并落回 §3 P03 注记；P04 错误文案逐字一致；P05 全部一致（pv 41 / returns 40 / trades 154×8 / 9 键 / 8 字段）；P06 全部一致（声明 10 键 / `multiple_testing` 6 键 / 水印 / requires 默认 True）。
- **E1**：collect **2014**（复审 3.92s vs 作者 15.04s，耗时波动）；`-k golden` **25**。附加互证：`test_u_p051b_8` L72-80 SR0 手算锚点与 P01 复现值逐位一致。
- **未重放（如实）**：全量 pytest、mypy、black、lint、`uv lock --check`（纯文档步）。

### 11.3 问题清单与落回状态

| 编号 | 级别 | 复审证据 | 处置（落回位置） |
|---|---|---|---|
| P3-1 | P3 | F-16 称 prereg「校验 + 写入（L354-372）」，`write_preregistration` 实际调用在 `batch_backtest/engine.py:383-387` | **已落回**：F-16 改「校验 L361-372；写入 L383-387」 |
| P3-2 | P3 | F-09 称返回段「L270-281」，`evaluate_trials` 返回语句止于 `core/trials.py:282` | **已落回**：F-09 改「L270-282」 |
| P3-3 | P3 | F-21 区间 `:354-579` 不含 `MeanVarianceAllocator`（起于 `:582`） | **已落回**：F-21 区间改 `:354-655` |
| P3-4 | P3 | F-20 称「`tests/test_p064a_*` 调用」，实际仅 `test_p064a_fixed_n_selection.py` 命中 | **已落回**：F-20 改精确文件名 |
| P3-5 | P3 | S15 文档写「2018-03-12」，Crossref published-print=2018-03-13、online/issued=2018-03-12 | **已落回**：S15 改「online 2018-03-12（print 期次 2018-03-13）」 |
| P3-6 | P3 | S4/S5/S7 写日精度（2000-09-01 / 2005-07-01 / 1991-01-01），Crossref 仅月精度 | **已落回**：三行改月精度并注「（月精度）」，F1 说明同步 |
| P3-7 | P3 | §7 B-3c 引 Berk et al. 但未入 §4 表；§9 列其为检索条目 | **已落回**：§4 补 S17 行（Crossref 已核）+ B-3c 引用改「S17」+ §9 补落回说明与 Meucci「未采用」注记 |

> **附加披露（复审非计数注记，已落回）**：S11 proceedings 页码未独立核验 → §4 S11 用途列补注；P03 thompson 夹具欠定 → §3 P03 补夹具注记。

### 11.4 放行判定

**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 7 P3 全落回）→ **放行 Step 3 DESIGN**。Step 3 必须承接的复审输入：

1. 范围裁决输入以 §8 U-P064c-1..11 为准（U-8/U-9 未擅自裁决）；重点：M4 是否纳入 + 收益序列落盘（U-2/U-3/U-4）、M5 路线（U-5/U-6）、M6 时机（U-7）、M8 范围（U-8）、声明/水印（U-9）。
2. `TrialsContext` 6 标量 / `evaluate_trials` 判定表 / `TrialsResult` 7 字段 / `additional_info["trials"]` 7 键为 L1 锁——任何 M4 接入必须加法式且旧路径数值不变（§2 F-03/F-09/F-25 复审确认）。
3. M5 路线②复用面以 §2 F-21/F-22 + §3 P03 为准（`agents/strategy_allocator.py` 可用但未接 `core/`；thompson 依赖全局 RNG 的实现细节在接线时须注意可复现性）。
4. 逐 trial 收益序列出口以 §2 F-15/F-16 + §3 P02/P05 为准（`_run_search` 已算 `snapshot_returns` 但丢弃；`run_engine_with_trades` 可取单次 pv+trades；`NestedReport` 无收益序列）。
5. P-064a/b 既有语义与观察项（U-P064a-1/O-P064a-3/O-P064b-1..5）不因 P-064c 自动触发；TSP 仅思想零代码复制；零新依赖；S17 的方法学约束（post-selection 推断保守）在评估路线③时引用。

---

## 12. Step 3 前置补充调研记录（2026-12-16）

- **触发**：用户指令「§8 的关键未决项 进行补充调研 充分搜索外部案例 学术资料 结合问题实际」。新增 [RESEARCH_p064c_step3_supplement.md](RESEARCH_p064c_step3_supplement.md)：外部来源 **S18-S30（13 条全 T1，F4 13/13 核验）**、补充关键结论 **K-8..K-11**、仓外探针 **Q1-Q3**（`%TEMP%\p064c_supplement\probe_p064c_supplement.py` / `probe_out.txt`，仓内零写入）、U-P064c-1..11 逐项修订建议与 F-R3-* / O-U-* 登记；§8.1 回写本文件；[PROGRESS §3.168 / §1.4](PROGRESS.md) 同步。
- **核心修订摘要**：U-2 独立新函数保 L1；U-3 sidecar `.npz` compressed（`allow_pickle=False` + 显式 dtype；parquet 排除，pyarrow 仅 streamlit 可选组传递）；U-4 显式 `n_eff` 最小契约 + 可插拔估计器且披露敏感性（Q1 同一收益 DSR 0.5225→0.9135；外部 S21 0.995→0.072）；U-5 路线② core 协议+agents/调用层适配（core 不反向 import agents），①/③仅接口预留（`arch`/R MCS 非零依赖；SPA/StepM 缺 benchmark 流）；U-7 维持延后；U-8 以 SR 26-2（取代 SR 11-7/SR 21-8）为流程锚点。
- **边界与状态**：未回改 Step 1-2 的 E3/E2/F4/§11 复审记录；**零代码 / 零测试改动 / 未提交**；未重跑全量门禁（纯文档步，E5 披露；基线沿用 `25c4ab2`）。**裁决（2026-12-16）**：U-P064c-1..9 已裁决为采纳补充调研修订建议（§8.2）；U-P064c-10/11 留 Step 3 DESIGN。
- **Step 3 DESIGN（2026-12-16 完成）**：新增 [DESIGN_p064c_calibration_deepening.md](DESIGN_p064c_calibration_deepening.md)——D-1..D-14 / INV-1..INV-12 / 接口 18 项 / T-1..T-24（2 文件 24 例）/ L1..L10 / N-1..N-8 / R-1..R-8 / O-1..O-8；承接 U-P064c-1..9 裁决与 U-P064c-10/11 设计约束；目标终态 collect **2038** / mypy **178·0** / black **384** / golden **25**（若按设计落码）；零代码/未提交。**Step 4 反方复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3 全落回，DESIGN §13；探针 `%TEMP%\p064c_step4\`；同会话同基座非异构披露）→ 放行 Step 5 IMPL**。
- **Step 5 IMPL（2026-12-16 完成）**：新增 [IMPL_p064c_calibration_deepening.md](IMPL_p064c_calibration_deepening.md)——C-1..C-5 / S0-S4 / 接口 18 项（签名+回退点）/ T-1..T-24 映射与夹具表 / T-R 与 G1..G9 / 低效排除 10 行 / DV-1..DV-5 / N-1..N-8 / 版本核验（基线 `25c4ab2`、collect 2014 实测 5.06s、Python 3.12.11、numpy 2.4.6、pandas 3.0.3、scipy 1.17.1、sklearn 1.9.0、pytest 9.0.3、mypy 2.4.1、black 26.5.1、uv 0.11.14）/ §11 外部复用五节（`决策: Build` ONC 基聚类、`决策: Adopt` 既有依赖 API、`决策: Adapter` 仓内 manager；零新依赖）；**待 Step 6 实施复审**（不得预填通过）；零代码/未提交。
- **Step 6 实施复审（2026-12-16 完成）**：IMPL §12 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3 全落回）**——A-G 清单全过（接口 18 签名逐字一致；探针 9 组全过含 npz roundtrip/DSR 等价逐位/manager 对拍 max_abs_diff=0；版本逐项一致；锚点抽 10 条全命中；S1 红态 2 errors/exit 2 实测确认）；3 P3 落回（P3-1 夹具表补 `tmp_path` 首参、P3-2 §9 改「语义一致」、P3-3 DV-3 改「T-5 预期值以 Step 9 实测为准」）；探针 `%TEMP%\p064c_step6\`；collect 重放 2014 一致；全量未重放（如实披露）→ **放行 Step 7 CHECKLIST**。
- **Step 7 CHECKLIST（2026-12-16 完成）**：新增 [CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)——R1..R8 DoR / C-1..C-5 + DOC / INV-1..INV-12 / T-1..T-24（文件 A 14 + 文件 B 10，不参数化）/ L1..L10 / T-R1..T-R10（既有回归 137 + golden 25）/ G1..G9 / N-1..N-8 命令化 / DOC1..DOC5 / DV-1..DV-5；§10/§10.1/§11/§12 按 RULE-1 全部占位待 Step 8-10 回填（未预填）；**待 Step 8 一致性校验**；零代码/未提交。
- **Step 8 一致性校验（2026-12-16 完成）**：CHECKLIST §11 **PASS（0 P1 / 0 P2 / 3 P3 全落回）**——机械校验探针 `%TEMP%\p064c_step8\check_consistency.py`（仓外 8 节脚本，工作目录仓内 `-B` 运行；v1 初跑 6 项 FAIL 甄别为 regex 形态不符探针笔误后重写 v2 双形态正则+按节截取）。v2 首跑 3 FAIL 全甄别落回：**F8-1** 探针检查串「裁决落回」系探针字符串错误（DESIGN §8.2 实为「采纳补充调研修订建议」；探针修正、文档零改）；**F8-2** CHECKLIST 头部上游行补「U-P064c-1..9 已裁决采纳修订建议、U-P064c-10/11 留设计约束承接未关闭」（真实缺口）；**F8-3** DESIGN T-5 措辞统一为「不跨 seed 硬断言」（与 IMPL/CHECKLIST 一致；§13 P3-1 历史记录保留原文）。修正后重跑 **8 节全 PASS、FAILS=0**：编号完整（DESIGN D14/INV12/L10/N8/O8/R8/T24；IMPL C5/DV5/N8/T24 行内形态/低效 10/接口 18；CHECKLIST R8/L10/C5/INV12/T24/T-R10/G9/N8/DOC5/DV5）、接口 18 三文档对齐、算术 2038/178/384/137/24=14+10、17 术语三文档一致（`compute_trial_stats` 仅 RESEARCH/IMPL，CHECKLIST 行为口径可接受）、互引与断言延续、派生需求登记（13 私有辅助 + 2 常量均 IMPL §3 声明）、RULE-1 零预填、头部目标行数值集一致（标签措辞略异语义等价）。回填 CHECKLIST §11 + 头部状态 Step 7-8；回写 D/I/R/supplement/RESEARCH_p064/PROGRESS 下游；零代码/未提交；**放行 Step 9 TDD 落码**。
- **Step 9 TDD 落码（2026-12-16 完成）**：用户指令「执行 Step 9 TDD 落码」。S0 基线：`git status --short` 7 文档项、collect 2014（4.57s）、L7/L10 契约锁 46 passed（88.27s）、锚点与 IMPL §3.5–§3.6 一致。S1 红态：两测试文件先落 → **2 errors during collection / 0 collected / exit 2**（`ModuleNotFoundError: core.calibration` / `agents.calibration_adapter`，与预期逐字一致）。S2 落 C-1..C-4：`core/calibration.py`（706 行）、`agents/calibration_adapter.py`（152 行）、`core/trial_ledger.py`（`SearchOptions.persist_returns` 末尾字段 + `__post_init__`，+7/−0）、`batch_backtest/engine.py`（opt-in 收集/写入/包装，+18/−0）。S3 绿态：**24 passed**（14+10，首次 28.15s，一次通过）；T-20 覆盖率补强（适配器 84% → 100%，不新增测试函数/不改既有断言）。S3c black 26.5.1 格式化 4 新文件 → `black --check .` **384 unchanged**。S4 门禁：collect **2038** / 本批 **24 passed** / 全量 **2037 passed + 1 skipped**（454.77s）/ mypy **178 files 0**（基线同口径无 numba，见 DV-5）/ black **384 unchanged** / lint-imports **3 kept, 0 broken**（101 files, 217 deps）/ `uv lock --check` exit 0 / 新模块覆盖 **93% · 100%**（全量覆盖率未重采，E5 披露）/ golden **25** 零重录；T-R **137 passed**（16/11/29/6/16/14/6/19/20）；N-1..N-8 全过（新源码敏感词 0 命中、12 核心文件 + pyproject/uv.lock/.github/tests diff 空、无 pickle/eval/exec、无 pass 占位/TODO/NotImplementedError 公开函数、sklearn 仅 onc 懒加载）。DV 实际：DV-1 2 collection errors；DV-2 未触发（schema/dtypes 一致 + allow_pickle=False roundtrip）；DV-3 锁定 ONC 夹具 K=6 块内 0.8/块间 0.1 + repeat=5 seed=42 → `n_eff=2.0`（不跨 seed 硬断言）；DV-4 engine 夹具 n_trials=2、sidecar 行 2 列 19（=len(DATES)−1），失败 trial 不进 sidecar、n_trials=0 无 sidecar；DV-5 环境披露（`uv run` 同步清理不在 lock 的本机 numba → collect 2031、7 个 numba 模块 skip；自本机兄弟 venv 复制 `numba 0.68.1`+`llvmlite 0.50.0` 恢复 → collect 2038、numba JIT 7 passed、全量 2037+1 skipped；有 numba 时既有 `core/engine_v3_vector.py:94` 触发 mypy 既有 `no-redef`，该文件零 diff、非本批引入；按基线无 numba 口径复跑 mypy 178·0 后恢复 numba）。文档：CHECKLIST §10 实测回填 + §2-§9 实测列 ✅ + 头部 Step 7-9；CHANGELOG P-064c 条目（DOC1）；CODE_WIKI §13.6（DOC2）；DESIGN/IMPL/RESEARCH/supplement/PROGRESS/RESEARCH_p064 状态链回写；零外部数据/零网络/零新依赖；**未提交（待用户授权）**；**待 Step 10 独立审查验收**。
- **Step 10 独立审查验收（2026-12-16 完成）**：用户指令「执行 Step 10 独立审查验收」。独立只读 general-purpose 子代理（同会话同基座**非异构**如实披露；只标记不改实现；自写探针仅 `%TEMP%\p064c_step10\`）。**ADD 四阶段**：Phase 0 Spec 质量门 PASS / Phase 1 完整性 PASS-WITH-COMMENTS / Phase 2 忠实度 PASS-WITH-COMMENTS（门禁独立重放全部一致：collect 2038、本批 24、全量 2037+1 skipped 429.09s、black 384、lint 3 kept、lock 0、覆盖 93%·100%、golden 25）/ Phase 3 必要性 PASS / Phase 4 语义 PASS-WITH-COMMENTS。**RULE-5 定点复审**：P2-1 拒绝范围、P2-2 吸附容差与方向（`Σf` 单调不增、还原精确公式值；非保守化）、P3-3 冻结不可达三点独立复核通过。**结论 PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**：P2-1 非日期索引被静默解释为 1970 epoch ns（与 DESIGN §3.1 条文矛盾）→ `_validate_ts_index` 数值/布尔索引拒绝 + T-8/T-9；P2-2 `li_ji` 整数阶跃致退化输入 `n_eff` 翻倍（实测 `1.9999999999999998`）→ `_snap_eigenvalues`（1e-9，公式不变）+ T-3 跨 T 加固；P3-1 读侧强制 `int64`/`datetime64[ns]`/`float64` + T-11；P3-2 `_reject_bool_elements` + T-8/T-9；P3-3 撤回只读尝试并文档化「输入隔离 + 调用方不得改写结果」；P3-4 manager 收原始 kwargs 深拷贝 + T-20 `__init__` spy；P3-5 补 T-3/T-5/T-10/T-11 并披露两项不可达防御分支；P3-6 断言保留为不变式；P3-7 skip 归因改正为 `tests/test_p055_runtime.py`；P3-8 规模实测回写（771 / 154 / 919 / 867 行，2026-12-17 复核补丁后）。**修复后复跑**（CHECKLIST §10.1）：本批 **24 passed**（23.51s）/ 探针 **OK=33·BAD=0** / collect **2038** / 全量 **2037 passed + 1 skipped**（317.94s）/ mypy **178·0**（无 numba 基线口径；as-is 仅既有 `engine_v3_vector.py:94`）/ black **384** / lint **3 kept** / lock exit 0 / 覆盖 **94% · 100%** / golden **25** / T-R **137 passed**；契约回写 DESIGN §14 / IMPL §13；诚实边界：全量覆盖率未重采（E5）、异构模型复审未执行；U-P064c-10/11 已于 2026-12-17 关闭（§8.3）、**已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）**。
- **审查意见复核（2026-12-17）**：订正回写中「恒保守方向」方向表述错误（DSR 随 `n_eff` 增大而减小；吸附使 `Σf` 单调不增、还原精确公式值，非保守化；原噪声放大属过度惩罚 DSR）；补 P2-1 残余——`object` 容器数值/布尔索引（`np.array([1,2], dtype=object)` / `pd.Index([1,2], dtype=object)` / object 索引 Series）此前仍被静默解释为 epoch ns，已拒并增 T-8/T-9 用例；复核探针 `%TEMP%\p064c_step10_fix2\probe_rereview.py` OK=11/BAD=0；终态行数 771 / 154 / 919 / 867；复跑见 CHECKLIST §10.1 / §12.7。
