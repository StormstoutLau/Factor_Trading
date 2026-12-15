# RESEARCH — P-062：search 自动登记 + trial ledger（Step 1）

> **批次**：P-062（承接 U-P051b-8 关闭时登记的 O-1「`batch_backtest` 自动登记 trials」与 O-2「逐条 trial ledger」）
> **日期**：2026-12-15
> **状态**：**Step 1-2 完成**（2026-12-15）。Step 1：E3 事实 **16** 条 @`b10fa63` + E2 探针 **4 组 + 1 微探针** + 外部来源 **7** 行（5 T1）；Step 2：独立复审（**异构基座** GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash）**PASS-WITH-COMMENTS**（**0 P1 / 2 P2 / 4 P3**，全落回 §11；E3 16/16 命中、E2 4/4 独立复现、引用 6/7 完整命中）→ 可放行 Step 3；批次关闭（Step 1-10 完成）：feat `773d1b9` / CI run `49576717858` 六 job 全绿，见 [CHECKLIST §12](CHECKLIST_p062_search_trial_registration.md)。
> **基线**：`b10fa63`（U-P051b-8 批次关闭后的干净树）；collect **1959**（`pytest tests/ --collect-only -q -p no:cacheprovider` → `1959 tests collected in 4.19s`，E1，读取日 2026-12-15）
> **上游**：[CHECKLIST_u_p051b_8 §10](CHECKLIST_u_p051b_8_trials_multiple_testing.md)（O-1 / O-2 登记与「不在本批」处置）／[PROGRESS §3.160](PROGRESS.md)（U-P051b-8 关闭台账：`n_attempts` 自报 fail-open 已披露）／[RESEARCH_u_p051b_8](RESEARCH_u_p051b_8_trials_multiple_testing.md)（DSR 口径与 trials 六键真值源）
> **下游**：[DESIGN](DESIGN_p062_search_trial_registration.md)（Step 3-4）→ [IMPL](IMPL_p062_search_trial_registration.md)（Step 5-6）→ [CHECKLIST](CHECKLIST_p062_search_trial_registration.md)（Step 7-10）
> **契约**：SPEC_PROCESS L131（关键结论 **≥2 独立来源且 ≥1 个 T1**；每条来源标 **Layer + 日期 + 版本**；检索失败必须写**降级链**）｜F1 来源日期（ISO + 读取日/发布日）｜F2 来源版本（内部文件写 commit + 行号区间）｜F3 降级链（见 §9）

---

## 1. 立项与范围

### 1.1 问题陈述

U-P051b-8 已让 DSR 在**单次 run** 内成立，但 DSR 的输入（`n_attempts` / `n_trials` / trial Sharpe 的 μ 与 σ）**只能由调用方手工填**。全仓证据：

- `search_id` 在 `core/trials.py` / `config.py` / `engine_v2.py` / `validation.py` / `analytics.py` 与测试中共 **22 处**，`batch_backtest/` **零命中**（F-15）；
- 参数网格搜索（选择偏差最严重的场景）跑完后每条 run 的 `additional_info` **没有 `trials` 键**，声明退回 6 键默认形态、水印保留（P01）；
- 失败组合只留 `{"error": str(e)}`，既不分类也不落盘（F-07 / P02）。

即：**系统目前无法自己测量「我试了多少次」，只能相信调用方自报**——这正是上一批 RULE-5 复审提出的 fail-open 风险。

### 1.2 范围内（拟定）

- `batch_backtest` 三入口（`run_factors` / `run_all_factors` / `run_param_grid`）的 search 级登记：`search_id` 生成、`n_attempts`（含失败）、`n_trials`（有效）、trial per-period Sharpe 的 μ / σ（ddof=0）；
- **两阶段回填**：搜索结束后汇总统计 → 回填每条 run 的 `TrialsContext` → 刷新声明 / 水印 / 报告 / manifest；
- 新 ledger 载体：逐条 `TrialRecord`（参数指纹 / 状态 / Sharpe / 错误类别 / 时间戳）落盘；
- 失败口径与幂等口径（同一 `search_id` 重复跑、重复计数、续跑）。

### 1.3 明确不在范围

U-P051b-11（嵌套 walk-forward / purge / embargo / 稳健分）；O-3 有效独立试验数（相关性修正）；O-4 p 值族（Holm/BH）；O-5 walk-forward 折登记；O-6 DSR 原文回读；O-7 README 徽章；PBO/CSCV；O-OA13-1..6；P-046d 换手/TE；U-VR-1/2/4；U-UI-2..4。

---

## 2. 本仓事实（E3 静态读码，绑定 `b10fa63`）

| # | 事实 | 位置 |
|---|---|---|
| **F-01** | `TrialsContext` = frozen dataclass **6 标量**（`search_id` / `n_attempts` / `n_trials` / `trial_sharpe_ratio_mean` / `trial_sharpe_ratio_std` / `annualization_days`） | `core/trials.py:54-70` |
| **F-02** | 上下文守卫允许 `n_trials == 0`（`>= 0`）、`n_attempts >= 1`、`std` 有限且 `>= 0` | `core/trials.py:199-225` |
| **F-03** | 引擎 `setup()` **另立**守卫 `1 <= n_trials <= n_attempts` → `n_trials=0` 被拒（P04 实测 ValueError） | `core/engine_v2.py:355-359` |
| **F-04** | 判定表对 `n_trials == 0` 走 fail-safe（`method=None` / `corrected=False`），与 F-03 的拒绝口径**不一致** | `core/trials.py:243-244` |
| **F-05** | `trials` 唯一注入点 = `BacktestConfig.trials`；`create_from_dict` 支持 dict 且 `trial_sharpe_ratio_std` **必填**（缺失即 `ValueError`） | `core/config.py:528,600-638` |
| **F-06** | batch 三入口**全部串行**（注释「串行执行（数据共享，避免多进程问题）」）；`max_workers` 仅存储、未参与调度 | `batch_backtest/engine.py:53,66,104` |
| **F-07** | 因子批与网格批的失败都只落 `{"error": str(e)}`，**无异常分类、无落盘、无计数** | `batch_backtest/engine.py:110-112,171-173` |
| **F-08** | 网格批 `_run_with_params` 只改参数、**不改 `output_dir`**；因子批则按因子名分目录 | `batch_backtest/engine.py:180-189` vs `:142-143` |
| **F-09** | 参数应用为三级 `hasattr` 回落（`optimizer` → `rebalance` → `config`），未知键**静默跳过**、无 warning | `batch_backtest/engine.py:183-189` |
| **F-10** | `param_id` 只是键值拼接字符串（`"k=v_k=v"`），无参数指纹、无回读核验 | `batch_backtest/engine.py:165` |
| **F-11** | `results` 共 6 键（`portfolio_value` / `performance_metrics` / `charts` / `reports` / `additional_info` / `unclosed_positions`），**不含 snapshots / trades** | `core/engine_v2.py:2547-2554` |
| **F-12** | `_generate_results()` 为**私有**；以 `self.cfg.trials` 为准**同时**刷新报告 + 声明 + `additional_info` + manifest | `core/engine_v2.py:2386-2610`（trials 落点 `:2463-2471`、声明 `:2494-2506`、manifest `:2572-2598`） |
| **F-13** | 报告「多重检验校正」节与 CSV 行仅在 `corrected=True` 时出现 | `core/analytics.py:490-500,579-585` |
| **F-14** | `TrialsContext` 随 `manifest.config` 落盘（`_jsonable` 对 dataclass 递归），第三方可据此重算 SR0 | `core/manifest.py:39-70,222,232` |
| **F-15** | `batch_backtest` 在 CI mypy 串内；`search_id` 全仓 **22 行**（core 16 + tests 6；按出现次数为 27，如 `validation.py:92` 单行 2 次——Step 2 P3-1 口径注），`batch_backtest/` 零命中 | `scripts/spec_runner_adapter.py:67`；`Grep search_id` |
| **F-16** | batch 执行路径**零测试**：6 例仅覆盖 `init` / 无库 / 空结果 / 对比 / 最值；`run_param_grid` / `run_factors` / `_run_with_params` 无覆盖 | `tests/test_batch_backtest.py:59,64,69,75,81,91` |

### 2.1 契约锁清点（本批潜在影响面）

| 锁 | 位置 | 现状断言 | 本批可能处置 |
|---|---|---|---|
| L1 | `tests/test_u_p051b_8_trials_multiple_testing.py:370` | 无 trials 时声明 6 键默认形态 | **保持**（本批默认关闭：不传搜索参数 → 零行为） |
| L2 | 同文件 T-11 / T-12 / T-14 | 引擎接线 7 键 / fail-open 守卫 / 派生点一致 | **保持**（只加回填 seam，不改判定语义） |
| L3 | `tests/test_batch_backtest.py:59-105` | 6 例既有断言 | **保持**（新增用例不删旧断言） |
| L4 | `tests/test_a13_research_watermark.py:107-134,151+` | 八行真值表 + per-run 无 banner | **保持**（`corrected` 语义不变） |
| L5 | `tests/test_validation_declaration.py:59,81` | `known_limitations` 5 条 / `multiple_testing` 6 键 | **保持** |
| L6 | `core/manifest.py:226` | schema `"1.1"` | **建议保持**（ledger 独立文件，不塞 manifest 结构） |
| L7 | `tests/test_golden_baseline.py:23-44` | golden 仅比对 nav/trades/metrics 固定面 | **安全**（batch 不在 golden 面） |
| L8 | 门禁计数 | collect 1959 / black 371 / mypy 172 | **增量可对账** |

---

## 3. E2 探针（2026-12-15 实测；脚本 `%TEMP%\p062_step1\probe_step1.py` + `probe_p03b.py`，仓内零写入）

### P01 — 网格搜索现状：零登记 + 产物互相覆盖

- **场景理由**：F-08 / F-15 只能证明「代码里没接线」，不能证明「产物里确实没有 trials」以及「多组合是否共用目录」。构造 2 条组合（`target_count=[2,3]`）真实跑 `run_param_grid`。
- **读数**：`param_ids=['target_count=2','target_count=3']`；每条 result 6 键；`has_trials_per_run=[False,False]`；`watermark_required=[True,True]`；`multiple_testing={"corrected": false, "dsr": null, "method": null, "n_attempts": null, "n_trials": null, "search_id": null}`；输出目录仅 **1 套 8 文件**；`manifest.config.trials=None`；`manifest.config.optimizer.target_count=3`（**最后一组覆盖前组**）。
- **结论**：网格跑完既无 DSR、也无逐 trial 产物；「哪条组合产出了哪份报告」在磁盘上不可区分。

### P02 — 失败组合只留字符串

- **场景理由**：F-07 的 `except Exception` 需要实跑触发，才能给出「计数口径」证据（失败是否可被数清、错误是否可分类）。
- **读数**：注入一次 `RuntimeError` → `param_ids=['target_count=2','target_count=4']`；`target_count=4` 条目 = `{"error": "probe-induced failure for target_count=4"}`；成功条目仍有 `performance_metrics`；`attempts_total=2`（含失败）；`manifest.config.trials=None`。
- **结论**：失败**可被数清**（循环次数），但异常类型被抹平为字符串、且不落盘 → 无法做 `error_kind` 归类与回放。

### P03 — 两阶段回填可行性（核心）

- **场景理由**：DSR 的 μ/σ 只能在**全部组合跑完**后成立，而每条 run 在 `run()` 内已写完报告。若「跑完再回填」不可行，本批只能改成两遍跑或预登记。静态读码无法区分「理论上可重算」与「产物真的会更新」，故实跑。
- **读数**：两条 trial 的 per-period Sharpe = **-0.021916519787465748** / **-0.18617614733720667**（`n_returns=19`）；μ = **-0.10404633356233621**；σ(ddof=0) = **0.08212981377487046**（ddof=1 = 0.11614909651559845）；把 `cfg.trials` 设为该上下文并重调 `_generate_results()` 后：
  - `additional_info["trials"]` = 7 键（`corrected: true` / `method: "dsr"` / `sr0: 0.042687409634258856` / `dsr: 0.37322388664493966` / `n_attempts: 2` / `n_trials: 2` / `search_id: "probe-search-01"`）；
  - `research_watermark` = `{"required": false, "text": null, "reasons": [], "reasons_text": []}`；
  - 声明 `multiple_testing` = 6 键（同值）；
  - txt 含「多重检验校正」节；CSV 含 `probe-search-01`；
  - `manifest.config.trials` = 6 键（含 μ / σ）。
- **结论**：**两阶段回填在产物层完全可行**；但 `results` 不含 snapshots（F-11），batch 必须保留引擎（或快照）才能回填；且当前入口是**私有** `_generate_results`（F-12）。
- **自纠披露**：首版 P03 在 `base_config()` 里把 `target_count` 固定为 2、`target` 变量未生效 → 两条 trial 退化为同一配置（σ=0、`method="no_dispersion"`）；修正后重跑才得到上表分散读数。

### P04 — 全失败（`n_trials=0`）时引擎守卫

- **场景理由**：网格可能全失败（数据缺失、约束不可行）。此时 `evaluate_trials` 与引擎守卫口径是否一致，决定 DESIGN 的降级分支。
- **读数**：`BacktestEngineV2.setup()` → `ValueError: cfg.trials 必须满足 1 <= n_trials <= n_attempts，当前 n_trials=0, n_attempts=3`；同一上下文直接调 `evaluate_trials` → `TrialsResult(..., n_trials=0, sr0=None, dsr=None, method=None, corrected=False)`（fail-safe）。
- **结论**：两处口径不一致（F-03 vs F-04）——全失败搜索要么**跳过注入**（保留水印），要么**统一口径**，需 Step 3 裁决。

### P03b — 微探针：参数是否真的改变 run

- **场景理由**：若某参数是空转，`n_attempts` 会高估「独立尝试」，trial 统计也会被零信息样本稀释。需要确认探针所用参数确实生效。
- **读数**：`EqualWeightOptimizer` 对 `target_count=2/3/4` 分别给 2 / 3 / 4 只权重（0.5+0.5 / 1/3×3 / 0.25×4）；引擎末快照持仓为空（收盘强平），须用 `Position.quantity` 判持仓。
- **自纠披露**：首版 P03b 把 `snapshot.positions` 的**键集**当持仓列表，误判「引擎忽略 `target_count`」；改用 `Position.quantity` 后推翻该推断。**该错误推断未写入任何结论。**

---

## 4. 外部来源清单（F1 日期 / F2 版本 / Layer）

| # | 来源 | Layer | 日期（发布 / 读取） | 版本 | 用于 |
|---|---|---|---|---|---|
| **S1** | Bailey & López de Prado，*The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality*（作者公开版 PDF；JPM forthcoming 2014） | **T1** | 首版 2014-04-15／本版 **2014-07-31**／读取 **2026-12-15** | 2014-07-31 版 | K-1 / K-2 / K-6（N 与 Var(SR) 的定义、`getExpMaxSR` 代码） |
| **S2** | Harvey & Liu，*Backtesting*（Journal of Portfolio Management；Duke 公开 PDF） | **T1** | 发布 2015（JPM 42(1)，**卷期未验**——PDF 抽取文本未含版权行，Step 2 P3-2）／读取 **2026-12-15** | 出版版（卷期待补佐证） | K-1 / K-2 / K-6（haircut 随测试数增加） |
| **S3** | Optuna 官方文档 `optuna.trial.TrialState` | **T1** | 读取 **2026-12-15** | stable（4.5.0 参考） | K-1 / K-4（`RUNNING/WAITING/COMPLETE/PRUNED/FAIL` 五态） |
| **S4** | Optuna 官方文档 `optuna.study.Study` | **T1** | 读取 **2026-12-15** | stable（4.5.0 参考） | K-1 / K-5（`trials` / `get_trials(states=…)` / `add_trial` / `best_trial`） |
| **S5** | MLflow Tracking 官方文档（Runs / Experiments / Artifacts；嵌套 run per trial） | **T1** | 读取 **2026-12-15** | latest（页面未标版本 → 记 `latest`） | K-3 / K-4 / K-5（每 run 独立产物空间与参数/指标元数据） |
| **S6** | skfolio DSR 实现文档（上批单源，本批沿用） | T2（实现文档） | 读取 2026-12-15（上批） | 与上批一致 | K-6（μ/σ 进入 SR0 的形式） |
| **S7** | TSP claim 幂等范式（**转引链订正，Step 2 P2-1**）：「周度 claim 幂等」见 [APPENDIX_tsp_reuse_analysis :43,:101](APPENDIX_tsp_reuse_analysis.md)；细节「**同 ISO 周只触发一次，失败/跳过也占 claim**」仅见于 [PROGRESS L203](PROGRESS.md) 的转引句，其上游 TSP 原文 `docs/mining.md` **不在仓内、未回读** | **T3**（二手转引，细节待证） | 2026-11-27（转引建档）／订正 **2026-12-15** | 未回读原文 | K-5（**仅作范式参考**；「失败占位」细节不得作 DESIGN 硬依据，见 §5 K-5 降级注） |

---

## 5. 关键结论（每条 ≥2 独立来源，≥1 T1）

- **K-1 试验数 N 的口径是「尝试过的配置数」，必须含失败**。S1 明确 DSR 的 N 是「number of independent trials」且「不控制试验数会系统性高估」；S2 的 haircut 随测试次数增加；S3 把 `FAIL` 列为与 `COMPLETE` 并列的独立状态（失败被记录、可计数）。→ `n_attempts` 含失败，`n_trials` 只含有效。
- **K-2 N 与 σ(SR) 必须由系统测量，不能自报**。S1 要求 `N` 与 `Var(SR)` 同时进入 SR0；S2 的矫正强度依赖测试数；本仓上一批已披露「`n_attempts` 自报、引擎无法内部核验」（PROGRESS §3.160）。→ 搜索登记必须由执行层产出。
- **K-3 每条 trial 必须有独立产物空间**。S5 规定每个 run 拥有独立 artifacts（且可嵌套归类）；P01 实测本仓网格组合**共用同一 `output_dir`**、最后一条覆盖前一条。→ 需 per-trial 子目录，否则 ledger 指向的产物不可回读。
- **K-4 失败必须可分类、可回放**。S3 区分 `PRUNED`（主动剪枝）与 `FAIL`（未捕获异常）；S5 的 run 元数据包含状态/参数/指标。→ ledger 需 `status` + `error_kind`，不能只有字符串。
- **K-5 搜索标识必须幂等/可续跑**。S5 的 experiment/run 组织（同一实验下多次 run）支撑「搜索标识 + 去重」方向；S7 仅提供「周度 claim 幂等」**范式参考**（其「失败/跳过也占 claim」细节为 T3 二手转引、原文未回读——Step 2 P2-1 订正，**不得作为 DESIGN 硬依据**，幂等语义须在 Step 3 以仓内需求自行定义）。→ `search_id` + trial 指纹去重；具体幂等规则以本仓语义定案。
- **K-6 统计只能两阶段回填**。S1 的 SR0 依赖全体 trials 的 `Var(SR)`；S2 的 haircut 依赖测试总数——两者在单条 run 跑完时都不可得；P03 证明「结束后回填」在产物层可行（声明 / 水印 / 报告 / manifest 全部刷新）。→ 先跑后算、再回填。

---

## 6. 缺口（G-1..G-10）

| # | 缺口 | 证据 |
|---|---|---|
| **G-1** | 无 search 概念：无 `search_id` 生成、无 search 级聚合 | F-15 / P01 |
| **G-2** | 无 `n_attempts` / `n_trials` 计数（失败与有效未分账） | F-07 / P02 |
| **G-3** | 无 trial 级 Sharpe 采集（`results` 无 per-period Sharpe，需由 snapshots 重算） | F-11 / P03 |
| **G-4** | 失败只留字符串，无 `error_kind`、无落盘 | F-07 / P02 |
| **G-5** | 网格组合共用 `output_dir` → 产物互相覆盖 | F-08 / P01 |
| **G-6** | 无 ledger 载体（`core/` 无 trial/search 模块；manifest 只有 6 标量） | F-14 / F-16 |
| **G-7** | 无公开回填 seam（入口为私有 `_generate_results`） | F-12 / P03 |
| **G-8** | `n_trials=0` 口径不一致（引擎拒绝 vs 判定表 fail-safe） | F-03 / F-04 / P04 |
| **G-9** | 参数可静默跳过（三级 `hasattr` 回落），trial 可能与参数不对应 | F-09 / F-10 |
| **G-10** | 回填成本 O(N) 次报告重写（若选「二次生成报告」），大网格需评估 | F-12 / P03 |

---

## 7. 方案矩阵（Step 3 裁决输入；此处仅列候选与调研倾向，**非裁决**）

### B1 回填机制

| 方案 | 内容 | 代价 / 风险 | 调研倾向 |
|---|---|---|---|
| **B1a** | 保留引擎/快照 → 结束后 `cfg.trials = ctx` → 二次生成结果（需公开 seam） | O(N) 次报告重写；需持有 N 个引擎（内存）或快照快照化；**manifest 版本漂移**（Step 2 P2-2：`build_manifest` 每次新建 `run_id=uuid4()` 并刷新 `finished_at`，回填后旧 run_id / 时间戳变化 → 第三方引用链断裂，实测 `%TEMP%\p062_step2`）→ 需约束「回填保留原 run_id」或 ledger 记两代 run_id + 前后产物哈希；**审计语义**（Step 2 额外发现）：回填把 `research_watermark` 从 True 就地翻 False 并重写 txt/CSV/manifest，已发布的产物被原地改写 → 并入 U-7 处置 | **可行（P03 已证 + Step 2 独立复现）**，倾向 |
| B1b | 只重生成报告（`generate_report(..., trials_context)`）+ 事后补 manifest / `additional_info` | 四处产物易不一致；manifest 回写需新代码 | 备选 |
| B1c | 预登记（调用方先给 μ/σ） | 现状，未解决 fail-open | 否决（无增益） |
| B1d | 两遍跑（先统计后重跑） | 计算翻倍，长回测不可接受 | 否决 |

### B2 ledger 形态

JSONL（append-only，逐条追加）vs 单 JSON（整体重写）vs CSV（可读性好、并发差）。倾向 **JSONL 主档 + CSV 视图**，但需裁决是否双写。

### B3 计数口径

`n_attempts` = 入口实际执行次数（含异常）；`n_trials` = 成功且 per-period Sharpe 有限、且参数指纹唯一的条数；NaN/零离散但成功者按「有效 trial」计（σ 字段来自全体有效 trial）。

### B4 产物隔离

`output_dir / <search_id> / <param_id>`（trial 级子目录）vs 保持顶层不变 + ledger 记录路径。前者可回读，后者零迁移；倾向**隔离**，但默认关闭时不得改变现有目录结构。**Step 2 P3-4 披露**：G-5（网格产物覆盖）的修复随 opt-in 生效——未启用登记路径时覆盖行为**保持现状**，残余风险须在 DESIGN §风险 显式声明。

### B5 `search_id` 生成与幂等

自动生成（`<前缀>-<YYYYMMDDTHHMMSS>-<短哈希>`）+ 允许显式覆盖；重复 `search_id` 的行为（追加 / 拒绝 / 续跑）需 Step 3 裁决（U-6）。**Step 2 P3-3**：短哈希的**输入**未定义（参数网格？数据指纹？时间戳？）——DESIGN 须定义（建议含 data 文件指纹，防「同 id 异数据」）。

### B6 并发

当前串行（F-06）。本批**不建议**顺手接线 `max_workers`（会引入并发写 ledger 的锁问题）；登记为观察项。

---

## 8. 未决项（U-1..U-8，Step 3 裁决输入）

| # | 未决 | 倾向 |
|---|---|---|
| **U-1** | 回填机制 B1a vs B1b | B1a（P03 已证；需新增公开 seam 与其回退点） |
| **U-2** | ledger 单写 JSONL 还是 JSONL+CSV 双写 | 双写（CSV 供人读、JSONL 供程序） |
| **U-3** | 全失败（`n_trials=0`）时的处置：跳过注入 vs 放宽引擎守卫 | 跳过注入（保留水印，最小改动） |
| **U-4** | 参数静默跳过是否 fail-fast | 不 fail-fast，但 ledger 记 `param_applied` 与 warning |
| **U-5** | per-trial 目录隔离是否改变非搜索默认行为 | 不改（默认关闭） |
| **U-6** | 重复 `search_id`：追加 / 拒绝 / 续跑 | 待裁决（倾向「拒绝 + 提示续跑参数」） |
| **U-7** | 回填失败（产物写失败）的降级 | 保留原产物 + ledger 标 `backfill_failed`，不静默；**并入 Step 2 额外发现**：回填原地改写已发布产物（水印 True→False + manifest run_id/时间戳漂移）→ ledger 须记 backfill 代次与前后产物哈希 |
| **U-8** | 与 U-P051b-11（嵌套 walk-forward）的边界 | 本批只做 grid/batch，不碰 OOS 折 |

---

## 9. 检索通道与降级链（F3）

- **通用检索**：WebSearch 3 次全部成功（Optuna TrialState / DSR 论文 / MLflow 追踪）。
- **直取页面**：WebFetch 成功 3 次（`optuna.trial.TrialState`、`optuna.study.Study`、MLflow Tracking）；DSR 论文 PDF 直取成功（作者公开版）。
- **降级跳数**：**0 跳**（无需从 T1 降到 T2）。
- **未取项**：JPM 正式出版版（付费墙）未回读 → 以作者公开版（2014-07-31）替代并标 T1；TSP 原文未回读（S7 为转引，标 T3——Step 2 P2-1 订正：原文 `docs/mining.md` 不在仓内，「同 ISO 周 / 失败占位」细节仅见 PROGRESS L203 二手转引句）。
- **未用通道**：商用实现文档（mlfinlab 等）未检索——本批不需要运行时对拍承诺。
- **Step 2 复审补充验证（复审代理独立执行）**：Crossref API 解析 S1 DOI 命中；S1 PDF 全文抽取（19,708 strings / 731,961 chars）逐字命中 `getExpMaxSR` 与 `emc=0.5772156649`；S5 嵌套 run 经 tracking-api 页补证（`nested=True` + `mlflow.parentRunId` tag）；S6 定位为 skfolio 官方 generated 文档页并逐项命中。

---

## 10. Step 1 自检（2026-12-15 执行完毕）

- [x] E3 事实 **16** 条，全部绑定 `b10fa63` 行号；
- [x] E2 探针 **4 组 + 1 微探针**，逐组写场景理由与读数；2 处探针自纠如实披露；
- [x] 外部来源 **7** 行，全部标 Layer + 日期 + 版本；**5 个 T1**；
- [x] 关键结论 **6** 条，每条 ≥2 独立来源且 ≥1 T1（K-5 经 Step 2 P2-1 订正后仍成立：S5 T1 + S7 T3 范式参考，硬语义改由 Step 3 仓内定义）；
- [x] 缺口 **10**、方案 **6**、未决 **8**，与 §1.2 范围一致；
- [x] Step 2 独立复审已完成：F4 验证表 **7** 行（见 §11.1）。

---

## 11. Step 2 复审记录（2026-12-15 执行完毕）

> **复审形态**：独立子代理（general-purpose）**只读**复审——禁改仓内文件、未读作者探针（`%TEMP%\p062_step1\`），自写等价探针落 `%TEMP%\p062_step2\` 独立重放；7 条引用逐条独立解析（Crossref API / PDF 全文抽取 / WebFetch 官方文档页 / 仓内读码）。
> **异质性如实披露**：复审子代理基座 **GLM-5.3-Flash**，Step 1 作者为 **DeepSeek-V4.1-Flash** 会话 → **不同基座、真异构**（独立于模型分布盲区 + 无共享上下文）；RULE-5 意义上的独立性较上批（同基座子代理）更强，仍非人类复核。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 2 P2 / 4 P3**，全部已落回本节与 §2/§4/§5/§7/§8）。E3 **16/16 命中**（零行号漂移）；E2 **4/4 独立复现**；引用 **6/7** 完整命中（S7 转引订正后放行）。

### 10.1 F4 引用验证表（复审者独立解析；禁止「已验证」而无效解析记录）

| 引用 | ID | 验证方式 | 状态 | 命中 / 差异 |
|---|---|---|---|---|
| S1 Bailey & LdP 2014 DSR | DOI `10.3905/jpm.2014.40.5.094` | `api.crossref.org/works/…` + curl 作者 PDF（1,048,118 B）后自写抽取器全文解析 | **已验证（T1 命中）** | Crossref：题名/作者/JPM 40(5)/2014-09-30 一致；PDF 首版 2014-04-15 / 本版 2014-07-31 逐字命中；「disclose: i) The number of independent trials carried out (N); ii) the variance of the backtest results」命中（N 与 Var(SR) 均入校正）；snippet `getExpMaxSR(mu,sigma,numTrials)` 含 `emc=0.5772156649` 逐字命中 |
| S2 Harvey & Liu *Backtesting* | Duke 公开 PDF | curl + 同法抽取 | **已验证（T1 命中；卷期未验）** | 「The t-ratio is generally higher as the number of tests (or X variables) increases」命中（haircut 随测试数增加）；差异（轻微）：JPM 42(1)/2015 卷期未在 PDF 文本确认 → §4 S2 行已标「卷期未验」 |
| S3 Optuna TrialState | stable 文档页 | WebFetch | **已验证（T1 命中）** | RUNNING/WAITING/COMPLETE/PRUNED/FAIL 五态齐全；FAIL 释义「has failed due to an uncaught error」逐字命中 |
| S4 Optuna Study | stable 文档页 | WebFetch | **已验证（T1 命中）** | `get_trials(deepcopy, states)` / `add_trial` / `best_trial` / `trials` 均命中 |
| S5 MLflow Tracking | latest 文档页 | WebFetch overview + tracking-api 两页 | **已验证（T1 命中）** | run/experiment/artifact 概念命中；嵌套 run 命中：`mlflow.start_run(nested=True, run_name=…)` + tag `mlflow.parentRunId` |
| S6 skfolio `expected_max_sharpe_ratio` | 官方 generated 文档页 | WebFetch | **已验证（T1 命中）** | SR₀ 公式逐项命中；守卫命中（n_trials 有限且 ≥1、σ 有限且 ≥0 否则 ValueError）；Notes「With a single trial or without dispersion … `trial_sharpe_ratio_mean` is returned」命中 |
| S7 TSP claim 幂等（转引） | 仓内 APPENDIX `:43`/`:101` + PROGRESS L203 | Read 全篇比对 | **差异（已订正）** | 转引链不精确：APPENDIX 仅载「周度 claim 幂等」；「同 ISO 周」「失败/跳过也占 claim」仅见 PROGRESS L203 转引句，上游 TSP 原文 `docs/mining.md` **不在仓内** → §4 S7 行改 T3「细节待证」、§5 K-5 降级注（不得作 DESIGN 硬依据） |

> **未验证项**：S2 卷期（PDF 抽取未含版权行）——已如实标注，不影响 K-1/K-2/K-6 的 haircut 主张。

### 10.2 E3 抽验与探针重放

- **E3**：**16/16 命中，零行号漂移**。重点复核项：F-03（`engine_v2.py:355-359` 拒 `n_trials=0`）/ F-04（`trials.py:243-244` fail-safe）口径冲突确证；F-06 串行注释（`engine.py:104`，`max_workers` `:53/:66` 仅存储）；F-08 网格不改 `output_dir`；F-12 `_generate_results` 私有；F-16 六例无 `run_param_grid` 覆盖。唯一口径注记：F-15「22 处」按行数成立（27 次出现，P3-1 已注）。
- **E2 独立重放（复审自写探针，未读作者脚本）**：P01 读数与作者**逐位一致**（`has_trials_per_run=[False,False]` / 水印 `[True,True]` / 8 文件单套 / `manifest.config.trials=None` / `target_count=3` 覆盖）；P02 一致（失败条目键集恰 `['error']`）；P03 结构一致（独立种子下 per-period Sharpe `-0.23984051457611033` / `-0.11415535349984762`、μ `-0.17699793403797898`、σ(ddof=0) `0.06284258053813135`；回填后 7 键 / 水印翻 False / txt 节 / CSV / manifest 全部刷新——数值不同系种子差异，属预期）；P04 逐字一致（`ValueError: cfg.trials 必须满足 1 <= n_trials <= n_attempts，当前 n_trials=0, n_attempts=3` + `evaluate_trials` fail-safe）。P03b 未单独重放，由复审 P03 的 target_count=2/3 差异 Sharpe **等效覆盖**（参数真实生效）。
- **复审同样观察到夹具 stderr 警告**「未找到 universe 快照…降级为 uncorrected」——已知夹具降级，不影响读数。

### 10.3 问题清单与落回状态

| 编号 | 级别 | 复审证据 | 处置 | 落回位置 |
|---|---|---|---|---|
| **P2-1** | P2 | S7 转引不精确：「同 ISO 周」「失败/跳过也占 claim」在 APPENDIX 无出处，仅 PROGRESS L203 二手转引，上游 `docs/mining.md` 不在仓内；连带 K-5「失败占位」近似单源 | **已落回**：§4 S7 行改写（T3 细节待证 + 转引链全披露）、§5 K-5 降级注（范式参考，幂等语义由 Step 3 仓内需求定义） | §4 S7、§5 K-5 |
| **P2-2** | P2 | 回填重写 manifest 时 `build_manifest` 新建 `run_id=uuid4()` 并刷新 `finished_at`（`manifest.py:227`）：复审 P03 重放实测回填后 run_id/时间戳变化 → 旧产物引用链断裂；G-10/U-7 未覆盖「manifest 版本漂移」 | **已落回**：B1a 代价补「回填保留原 run_id 或 ledger 记两代 run_id + 前后产物哈希」约束 | §7 B1a、§8 U-7 |
| **P3-1** | P3 | F-15「22 处」按行数成立（22 行）；按出现次数为 27 | **已落回**：F-15 加口径注 | §2 F-15 |
| **P3-2** | P3 | S2 卷期 JPM 42(1)/2015 未在 Duke PDF 文本确认 | **已落回**：§4 S2 标「卷期未验」 | §4 S2 |
| **P3-3** | P3 | B5 短哈希的输入未定义（参数网格？数据指纹？时间戳？） | **已落回**：B5 补「DESIGN 须定义哈希输入（建议含 data 文件指纹，防同 id 异数据）」 | §7 B5 |
| **P3-4** | P3 | U-5「默认关闭不改目录」→ G-5（产物覆盖）在未启用路径持续存在，残余风险未声明 | **已落回**：B4 补披露「G-5 修复为 opt-in，未启用时保持现状，DESIGN §风险 须声明」 | §7 B4 |

### 10.4 复审额外发现（已并入）

| 发现 | 并入 |
|---|---|
| **回填改写已发布产物的审计语义**：回填把水印 True→False 就地翻转并重写 txt/CSV/manifest，已发布产物被原地改写 | **U-7 扩充**（ledger 记 backfill 代次 + 前后产物哈希；与 P2-2 同根） |
| K-1..K-6 / G-1..G-10 / B1..B6 / U-1..U-8 编号链整体成立，无「应做未列」的结构性缺口；§1.3 排除项与 G/U 无矛盾 | 无需动作 |
| 作者两处探针自纠披露与复审重放无冲突 | 无需动作 |

### 10.5 放行判定

**PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 4 P3 全落回）→ **放行 Step 3**。DESIGN 必须承接的复审输入：① 幂等语义仓内自定（P2-1）；② B1a 增 manifest run_id 保持 / 两代记录约束（P2-2 + 额外发现）；③ B5 哈希输入定义（P3-3）；④ §风险 声明 G-5 opt-in 残余（P3-4）。
