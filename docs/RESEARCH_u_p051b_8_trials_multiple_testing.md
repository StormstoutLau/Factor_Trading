# RESEARCH — U-P051b-8：trials 登记 + 多重检验校正（Step 1）

> **批次**：U-P051b-8（观察项承接；P-051b 关闭时登记的「trial 登记（`n_trials`）归属 = 独立批次」）
> **日期**：2026-12-15
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 1：E3 事实 **16** 条 @`5cbb11d` + E2 探针 **2/2** + 外部来源 **12** 行；Step 2：独立 agent 只读复审 **PASS-WITH-COMMENTS**（**0 阻断 / 2 P1 / 3 P2 / 5 P3**，引用 **12/12** 可解析）→ 全部落回 §5-§10。Step 3-9 承接见下游三文档；**Step 10 审查验收完成**（ADD 四阶段全 PASS + RULE-5 定点复审 0 P1 / 5 P2 / 2 P3 全落回 + 取证矩阵 E1-E5），feat `d350cd7` → **CI run `49507814274` 六 job 全绿**（读数见 [CHECKLIST §12](CHECKLIST_u_p051b_8_trials_multiple_testing.md)）。
> **基线**：`5cbb11d`（O-A13-1 批次关闭后的干净树）；collect **1943**（`pytest tests/ --collect-only -q -p no:cacheprovider` → `1943 tests collected in 11.24s`，E1，读取日 2026-12-15）
> **上游**：[PROGRESS §1.4 L203](PROGRESS.md)（pending 行）／[RESEARCH_p051b §8](RESEARCH_p051b_strategy_templates.md)（U-P051b-8 裁决 = 独立批次；L2/L3 生成式搜索的硬前置）／[CHECKLIST_o_a13_1 §10](CHECKLIST_o_a13_1_benchmark_link.md)（O-A13-1 关闭后水印仅剩一个原因）
> **下游**：[DESIGN](DESIGN_u_p051b_8_trials_multiple_testing.md)（Step 3-4）→ [IMPL](IMPL_u_p051b_8_trials_multiple_testing.md)（Step 5-6）→ [CHECKLIST](CHECKLIST_u_p051b_8_trials_multiple_testing.md)（Step 7-10）
> **契约**：SPEC_PROCESS L131（关键结论 **≥2 独立来源且 ≥1 个 T1**；每条来源标 **Layer + 日期 + 版本**；检索失败必须写**降级链**）｜F1 来源日期（ISO + 读取日/发布日）｜F2 来源版本（内部文件写 commit + 行号区间）｜F3 降级链（见 §9）

---

## 1. 立项与范围

### 1.1 问题陈述

O-A13-1 关闭后，研究内参水印的原因从两条降为一条：

```
core/validation.py:105-109   reasons = []
                            if not BENCHMARK_SUPPORTED: reasons.append("benchmark_unsupported")
                            if not MULTIPLE_TESTING_SUPPORTED: reasons.append("multiple_testing_unsupported")
```

当前 `BENCHMARK_SUPPORTED = True`（L18）、`MULTIPLE_TESTING_SUPPORTED = False`（L17），故 `reasons == ["multiple_testing_unsupported"]`。本批要回答的问题是：**在什么证据条件下，`MULTIPLE_TESTING_SUPPORTED` 可以被诚实地翻成 True**。

### 1.2 范围内（拟定）

- trial 登记载体（ledger）与 `n_trials` 的取数口径；
- 一套可审计的多重检验校正方法（本仓可零新增依赖实现）；
- `validation_declaration.multiple_testing` 与研究水印的 **per-run** 化（仿 O-A13-1 `benchmark_applied` 范式）；
- `KNOWN_LIMITATIONS` 与既有契约锁的连带处置。

### 1.3 明确不在范围

PBO / CSCV（约 700-900 行量级）、生成式策略搜索 L2/L3 本体、DSR 之外的复合校正方法、P-046d 换手/TE、U-P051b-11 嵌套 walk-forward。

---

## 2. 本仓事实（E3 静态读码，绑定 `5cbb11d`）

| # | 事实 | 位置 |
|---|---|---|
| **F-01** | 能力常量四枚：`PIT_SUPPORTED=False` / `MULTIPLE_TESTING_SUPPORTED=False` / `BENCHMARK_SUPPORTED=True` / `WALK_FORWARD_AVAILABLE=True` | `core/validation.py:16-19` |
| **F-02** | 限制文案 `_LIMITATION_NO_MULTI_TESTING = "未做多重检验校正（无 trials 登记）"`，与水印原因共用同一真值源 | `core/validation.py:23`、`40-43` |
| **F-03** | `KNOWN_LIMITATIONS` 为**静态 5 条列表**，其内容不随能力常量派生 | `core/validation.py:29-35` |
| **F-04** | 声明 `multiple_testing = {"corrected": MULTIPLE_TESTING_SUPPORTED, "n_trials": None}`——`corrected` 直接取全局常量，`n_trials` **恒为 None** | `core/validation.py:69` |
| **F-05** | `benchmark` 子字典**已是 per-run**：`comparable = BENCHMARK_SUPPORTED and benchmark_applied`（O-A13-1 D-OA13-7） | `core/validation.py:75-79` |
| **F-06** | `out_of_sample.used_in_this_run` **恒为 False**（同型 per-run 字段未接线） | `core/validation.py:80-83` |
| **F-07** | 水印判定为**全局能力**：`requires_research_watermark() = not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)`，无 per-run 入参 | `core/validation.py:91-93` |
| **F-08** | `build_research_watermark()` **零入参**，返回固定 4 键 `required/text/reasons/reasons_text` | `core/validation.py:96-115` |
| **F-09** | 水印消费点仅 2 处，且均**无参调用**：`analytics`（`generate_report` 内）+ `engine_v2._generate_results` | `core/analytics.py:25,363,387`；`core/engine_v2.py:85,2447` |
| **F-10** | txt/CSV 生成器已接受 `watermark` 形参（默认 None），`required` 为真才写 banner | `core/analytics.py:374,378,393-407` |
| **F-11** | 引擎侧已具备 per-run 接线范式：`build_validation_declaration(..., benchmark_configured=..., benchmark_applied=...)` | `core/engine_v2.py:2438-2444` |
| **F-12** | 指标面无三/四阶矩：`MetricsResult` 8 字段（total_return / annual_return / annual_volatility / sharpe_ratio / max_drawdown / final_value / n_periods / risk_free_rate），**无 skew / kurtosis** | `core/metrics.py:32-47` |
| **F-13** | Sharpe 口径为**年化**：`SHARPE_METHOD = "annual_return_minus_rf_over_annual_vol"`，`ANNUALIZATION_DAYS = 252`，`METRICS_METHOD` 6 键 | `core/metrics.py:16-29` |
| **F-14** | run 产物已有清单范式：`MANIFEST_SCHEMA_VERSION = "1.1"` / `build_manifest` / `write_manifest`（写 `manifest.json`），引擎把 `input_fingerprint` 挂 `additional_info` | `core/manifest.py:32,193-242,245-255`；`core/engine_v2.py:2543`（`write_manifest` 止于 255，Step 2 复审 P3-1 订正） |
| **F-15** | **trial 生产者已存在但零登记**：`BatchBacktestEngine.run_all_factors` / `run_factors` / `run_param_grid`（笛卡尔积 `product(*param_values)`）/ `compare_results` / `get_best_factor`（`idxmax` 选最好）；失败组合仅记 `{"error": str(e)}` | `batch_backtest/engine.py:72-87,89-115,147-176,178-197,199-230,232-249` |
| **F-16** | batch 层**无执行路径用例**：`tests/test_batch_backtest.py` 共 **6** 例（`test_init` / `test_run_all_factors_no_db` / `test_compare_results_empty` / `test_get_best_factor_empty` / `test_get_best_factor_with_data` / `test_compare_results_with_data`），`run_param_grid` 与 `run_factors` 零覆盖；`batch_backtest` 在 CI mypy 串内 | `tests/test_batch_backtest.py:59-105`（Step 2 复审 P3-1 订正）；`scripts/spec_runner_adapter.py:67` |

### 2.1 契约锁清点（本批潜在影响面）

| 锁 | 位置 | 现状断言 | 本批可能处置 |
|---|---|---|---|
| L1 | `tests/test_validation_declaration.py:48` | 声明键集含 `multiple_testing` | 保持（键不删） |
| L2 | `tests/test_validation_declaration.py:59` | `len(known_limitations) == 5` | **可能破**（5→4 或改写） |
| L3 | `tests/test_validation_declaration.py:80` | `multiple_testing == {"corrected": False, "n_trials": None}` | **必破**（真值化后形态变化） |
| L4 | `tests/test_a13_research_watermark.py:94` | `reasons == ["multiple_testing_unsupported"]` | **必破**（per-run 后形态变化） |
| L5 | `tests/test_a13_research_watermark.py:97-98` | 水印原因文案必须来自 `KNOWN_LIMITATIONS`（单真值源交叉锁） | 需同步维护 |
| L6 | `tests/test_a13_research_watermark.py:101-110,113-122,139-148` | monkeypatch 两常量 → 四键空水印 / 四组合判定 | **必破**（per-run 后判定函数签名或语义变化） |
| L7 | `tests/test_a13_research_watermark.py:175` | `len(known_limitations) == 5` | **可能破** |
| L8 | `tests/test_o_a13_1_benchmark_link.py:227` | 无基准路径 `reasons == ["multiple_testing_unsupported"]` | **必破**（O-A13-1 批次刚立的锁） |
| L9 | `tests/test_golden_baseline.py:23-44` | golden 仅比对固定路径（nav / trades / 5 个 metrics 键） | **安全**：新增 metrics 键不进比对面 |

---

## 3. E2 探针（2026-12-15 实测；脚本 `%TEMP%\up051b8_step1\probe_step1.py`，仓内零写入）

### P01 — best-of-N 在纯噪声下的虚高量级

- **场景理由**：F-15 证明仓内确有「跑 N 个组合再 `idxmax` 选最好」的路径；需量化「不登记 trials 会虚高多少」。构造 N 条**零均值 iid 噪声**策略（真实 Sharpe = 0），用仓内 `core.metrics.compute_metrics` 计算 Sharpe。
- **参数**：`seed=20261215`、`N=200`、`T=756`（3 年日频）、日波动 `σ=0.01`、`risk_free_rate=0.03`。
- **读数**：

```
mean_sharpe=-0.1649  median=-0.2091  std=0.5833
max_sharpe=2.1230    share_gt_1.0=0.0350  share_gt_2.0=0.0050
```

- **结论**：真实 Sharpe 为 0 的 200 次试验里，最好的一条报出 **Sharpe 2.12**（约为试验分布均值上方 3.9σ）；3.5% 的试验 Sharpe > 1.0。**「只报最好一条」在零技能下即可产出看似显著的绩效**，这是登记 trials 的直接必要性证据。（均值略负源于 3% 无风险利率拖累，非口径错误。）**口径注（Step 2 复审 P3-3）**：`std=0.5833` 为 **ddof=1**；同一数据 ddof=0 读数为 **0.5819**（`0.5833 = 0.5819×√(200/199)`），第三方重放须先对齐自由度。

### P02 — 能力常量一翻即产出不成立声明

- **场景理由**：验证「把 `MULTIPLE_TESTING_SUPPORTED` 直接改 True」这一最小改法会产出什么声明形态。
- **读数**：

```
before: supported=False  watermark reasons=['multiple_testing_unsupported']
after : declaration.multiple_testing={'corrected': True, 'n_trials': None}
after : watermark.required=False  reasons=[]
after : known_limitations=5 条
```

- **结论**：翻转常量后系统会**同时**宣称「已校正」且「试验数未知」，并且 `KNOWN_LIMITATIONS`（静态列表，F-03）**仍列出「未做多重检验校正（无 trials 登记）」**——声明自相矛盾且可被机械产出。故 per-run 化 + 限制文案联动是本批的硬需求，而非可选优化。

---

## 4. 外部来源清单（F1 日期 / F2 版本 / Layer）

| # | 来源 | Layer | 日期（发布日 / 读取日） | 版本 / 标识 | 用途 |
|---|---|---|---|---|---|
| **A1** | Bailey, D. H. & López de Prado, M.，「The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality」，*The Journal of Portfolio Management* 40(5):94-107 | **T1**（Crossref 元数据） | 发布 2014-09-30 / 读取 2026-12-15 | DOI `10.3905/jpm.2014.40.5.094`（Crossref 命中：题名 + 作者 + 卷期页 + ISSN） | DSR 方法学原始出处 |
| **A2** | skfolio 官方文档 `skfolio.measures.expected_max_sharpe_ratio` | **T1**（官方文档） | 读取 2026-12-15（发布日未取证） | skfolio **1.15.10**（PyPI 项目页读数） | SR₀ 公式、参数约束、N=1 / 零离散的退化行为 |
| **A3** | skfolio 官方文档 `skfolio.measures.deflated_sharpe_ratio` | **T1**（官方文档） | 读取 2026-12-15 | skfolio 1.15.10 | `DSR = PSR(SR₀)`、`trial_sharpe_ratios` 须含**全部**试验、per-period 口径、95% 门槛 |
| **A4** | skfolio 官方文档 `skfolio.measures.probabilistic_sharpe_ratio` | **T1**（官方文档） | 读取 2026-12-15 | skfolio 1.15.10 | PSR 公式（含 γ₃ 偏度 / γ₄ 峰度）、NaN 规则 |
| **A5** | Bailey, Borwein, López de Prado, Zhu，「Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance」，*Notices of the AMS* 61(5):458 | **T1**（Crossref 元数据） | 发布 2014-05-01 / 读取 2026-12-15 | DOI `10.1090/noti1105` | PBO / CSCV 出处（**本批不实现**，仅界定范围） |
| **A6** | Harvey, Liu, Zhu，「… and the Cross-Section of Expected Returns」，*Review of Financial Studies* 29(1):5-68 | **T1**（Crossref 元数据） | 发布 2015-10-09 / 读取 2026-12-15 | DOI `10.1093/rfs/hhv059` | 因子研究中的多重检验门槛（外部方法学压力） |
| **A7** | Benjamini & Hochberg，「Controlling the False Discovery Rate…」，*JRSS-B* 57(1):289-300 | **T1**（Crossref 元数据） | 发布 1995-01-01 / 读取 2026-12-15 | DOI `10.1111/j.2517-6161.1995.tb02031.x` | p 值族校正（Holm/BH）原始出处 |
| **A8** | 本仓已装 `statsmodels.stats.multitest.multipletests` 源码 | **T1**（本地源码） | 读取 2026-12-15 | statsmodels **0.14.6**；签名 `(pvals, alpha=0.05, method='hs', maxiter=1, is_sorted=False, returnsorted=False)` | Holm/BH 可零新增依赖落地的证据 |
| **A9** | 本仓 `pyproject.toml` 依赖声明 | **T1**（仓内文件） | 读取 2026-12-15 | `pyproject.toml:39` `statsmodels>=0.14.0` | 依赖面现状 |
| **A10** | arXiv 2608.27734v1「What survives honest evaluation?…」（LLM 策略发现评估） | **T1**（预印本全文 HTML） | 读取 2026-12-15（v1；页内日期 2026-08-27） | arXiv `2608.27734v1`，作者 Eray Gençay | abstract + §1 正文（Step 2 复审补读）：trial ledger 记录每次评估、按试验数与 Sharpe 离散度对每个报告臂算 DSR；§4.1 / §4.5 为目录定位 |
| **A11** | statsmodels 官方文档 `multipletests`（stable） | **T2**（官方文档，版本高于本地） | 读取 2026-12-15（文档标注 0.15.0 / 2026-08-27） | 文档标注 statsmodels 0.15.0 | 方法枚举（bonferroni / sidak / holm-sidak / holm / simes-hochberg / fdr_bh / fdr_by / fdr_tsbh / fdr_tsbky / fdr_gbs / lfdr）；**以 A8 本地 0.14.6 为准** |
| **A12** | PyPI `deflated-sharpe` 第三方包 | **T3/T4**（社区包，未安装） | 读取 2026-12-15 | **0.1.0**（Step 2 复审解析） | 仅作线索：存在独立实现；**不作为口径依据** |

> **F1 纪律**：所有行均含 ISO 日期并区分发布日/读取日；A2/A3/A4/A12 发布日**未取证**，如实标注。
> **F2 纪律**：仓内文件写 `文件:行号` + commit `5cbb11d`；外部写版本号 / DOI / arXiv ID。

---

## 5. 关键结论（每条 ≥2 独立来源，≥1 T1；独立性判定见末列）

> **来源独立性口径（Step 2 复审 P1-1 落回）**：A2 / A3 / A4 是 **skfolio 1.15.10 同一实现的三个文档页**——A3 原文写明「SR₀ computed by `expected_max_sharpe_ratio`」，故三者只构成**一次**方法学转述，不得计为两条独立来源。A1 仅有 Crossref 元数据（原文未回读），亦不能充当内容级第二源。A10（arXiv 2608.27734，独立作者/独立项目）可作独立第二源，但只覆盖「trial ledger + 按试验数与 Sharpe 离散度 deflate」这一层，不覆盖公式细节。

| # | 结论 | 支撑来源 | 独立性判定 |
|---|---|---|---|
| **K-1** | 「跑 N 个候选只报最好」会在零技能下产出看似显著的 Sharpe；因此**必须登记试验数**才能诚实声明 | 本仓 E2 **P01**（N=200 → max 2.12）+ **A10** §1 contribution 2（trial ledger + 按试验数 deflate）+ **A1** 元数据（题名含「Correcting for Selection Bias」） | **成立**：A10（外部独立）+ A1（外部 T1 元数据）+ 本仓 E2 三型独立 |
| **K-2** | DSR 的零假设基准 SR₀ 由**试验数 N 与试验 Sharpe 的离散度 σ** 决定：`SR₀ = μ + σ[(1-γ)Z⁻¹(1-1/N) + γZ⁻¹(1-1/(Ne))]`（γ 为 Euler-Mascheroni 常数）；`DSR = PSR(SR₀)`，PSR 含偏度 γ₃ 与峰度 γ₄ 修正 | **A2**（SR₀ 公式与参数约束）+ **A3**（DSR=PSR(SR₀)、95% 门槛）+ **A4**（PSR 公式）+ **A1** + **A10**（「against the search's own trial count and Sharpe dispersion」） | **部分成立**：`SR₀` / `PSR` **公式细节单源（A2/A3/A4 同库）**；「DSR 依赖试验数与离散度」由 A3 + A10 独立支撑。Step 3 若逐字照搬公式，须声明其**外部公式来源为单一实现文档** |
| **K-3** | 校正强度依赖**全部试验**的 Sharpe 分布，而非仅被选中那条；`n_trials ≥ 1`、σ ≥ 0 为硬约束；**N=1 或零离散时无需校正**（skfolio 返回 μ） | **A2** + **A3**（同库两页）+ **A10**（「every distinct strategy evaluation」入 ledger） | **部分成立**：「全部试验入账」由 A3 + A10 独立支撑；**参数约束与 N=1 退化行为为单源（A2）** |
| **K-4** | 试验间正相关（密集参数网格）会使按独立试验计数**失真**：A2 Notes 表述为「会**高估**期望最大值 SR₀」，A3 Notes 表述为「**过度保守**的调整」（Step 2 P3-5 订正措辞归属）；两处均提示可传有效试验数 | **A2** Notes + **A3** Notes | **单源**（同库两页，不计独立）；有效试验数为 skfolio 的建议而非本仓口径 |
| **K-5** | PSR / DSR 全部量为 **per-period（非年化）**，且须与 `returns` 同频；而本仓 Sharpe 为**年化**口径 → 需显式换算或重算 | **A3** / **A4** Notes + 本仓 **F-13** | **部分成立**：外部部分单源（同库两页）；本仓口径事实（F-13）为独立类型证据 |
| **K-6** | 本仓**可零新增依赖**落地 p 值族校正（Holm/BH）：statsmodels 已在依赖内且已安装 | **A8**（本地 0.14.6 源码）+ **A9**（`pyproject.toml:39`）+ **A11**（官方文档 T2） | **不满足「≥2 独立 T1」**：A8/A9 是同一依赖的两份物证，唯一外部旁证 A11 为 **T2**。Step 3 可继续使用，但须按「单源 + T2 旁证」表述 |
| **K-7** | 全局能力常量翻转会产出「已校正但试验数未知 + 限制文案仍宣称未校正」的自相矛盾声明 → 判定必须 per-run | 本仓 E2 **P02** + **F-03** / **F-04** / **F-07** | **`[无外部锚点-自证]`**（Step 2 P2-1）：全为仓内证据，无外部来源；结论作为**本仓实现约束**成立，不作方法学断言 |
| **K-8** | p 值族（Holm/BH）与 Sharpe 族（DSR）是**两套不同方法学**，不可混称「已做多重检验校正」 | **A7**（Crossref 摘要正文含 FDR/FWER 表述）+ **A1** + **A6** + **A10**（把 DSR 与 PBO 分列） | **成立**：A7 摘要正文 + A6 元数据 + A10 正文，外部独立 |

> **使用约束**：标「单源」的结论（K-4、K-6 的外部部分、K-2/K-3 的公式细节）在 Step 3 **不得当作共识**引用；若设计依赖其数值形态，须在 DESIGN 中显式写明「外部公式来源为单一实现文档，未回原文」并列入回退点。

---

## 6. 缺口（G-1..G-16）

| # | 缺口 | 证据 | 级别 |
|---|---|---|---|
| **G-1** | 任何层都**没有 trial 登记载体**；`n_trials` 恒 None | F-04；全仓 grep `n_trials` 仅命中 `core/validation.py:69` 与 `tests/test_validation_declaration.py:80`；`trial` 一词的其余命中（`core/engine_v3_vector.py:327-404`、`tests/_reference_impl.py:150-182`）为下单试算的局部变量，与试验登记无关 | **P1** |
| **G-2** | batch 层是天然 trial 生产者但**零计数、零落盘**，且 `run_param_grid` / `run_factors` 无用例 | F-15、F-16 | **P1** |
| **G-3** | 声明与水印为**全局能力判定**，per-run 语义缺失（翻转即虚报） | F-07、F-08、P02 | **P1** |
| **G-4** | 无 skew / kurtosis 输出 → PSR/DSR 的输入不可得 | F-12 | P2 |
| **G-5** | 口径错配：本仓 Sharpe 年化 vs PSR/DSR per-period | F-13、K-5 | P2 |
| **G-6** | `KNOWN_LIMITATIONS` 静态列表不随能力派生 → 翻转后自相矛盾 | F-03、P02 | P2 |
| **G-7** | 无「本次 run 属于哪次搜索」的身份（search_id / trial_id）→ 无法跨 run 聚合试验数 | F-14（manifest 无该字段）+ F-15 | P2 |
| **G-8** | 失败 trial（`{"error": ...}`）是否计入 N 未定义 | F-15（`engine.py:110-112,171-173`） | P2 |
| **G-9** | batch 层未接 CLI 入口，ledger 接线点未定 | **Step 2 复审 P3-2 订正**：`BatchBacktestEngine` 在**生产代码零调用**（仅 `batch_backtest/` 包内导出 + `tests/test_batch_backtest.py`），但文档面有残留——`README.md:354,356,444`、`docs/ARCHITECTURE.md:137`、`docs/architecture_upgrade_plan.md:351-378,1116,1128,1221`、`CHANGELOG.md:67-69` | P3 |
| **G-10** | `out_of_sample.used_in_this_run` 恒 False（同型 per-run 字段未接线，旁证） | F-06 | P3 |
| **G-11** | **并发写无锁**：`BatchBacktestEngine(max_workers=4)` 默认 4 但当前 `run_factors` 为串行注释（`engine.py:104-105`）；一旦并行化或同一 `output_dir` 被两进程写，append-only `trials.jsonl` 无锁即行交错 | Step 2 复审 F3(a)；`batch_backtest/engine.py:53,104-105` | P2 |
| **G-12** | **跨 run 重复计数**：同一 `search_id` 下的失败重试 run 会重复累加 → N 单调虚高（校正偏保守但声明不实）；`search_id` 语义未定（与 G-7 / U-2 同源） | Step 2 复审 F3(b)；F-15 | P2 |
| **G-13** | **失败 trial 口径与 DSR 输入冲突**：A3 要求 `trial_sharpe_ratios` 每个 trial 一条 Sharpe、`n_trials` 取非 NaN 数；失败 trial 无 Sharpe → 「失败计入 N」与「N = 数组长度」不可同时成立，须拆 `n_attempts` / `n_trials` | Step 2 复审 P2-2；A3 原文 | P2 |
| **G-14** | **ledger 写失败口径缺失**：`manifest` 已有静默降级先例（`engine_v2.py:2540-2541` 仅 warning）；若 ledger 照抄，会产出「声明 `n_trials=N` 但无 ledger 文件」的不自证 run | Step 2 复审 F3(d)；`core/engine_v2.py:2540-2541` | P2 |
| **G-15** | **水印双派生点**：`analytics.py:363` 与 `engine_v2.py:2447` 两条独立生成路径，per-run 参数须两处都传；漏传即出现「同 run 的 txt banner 与 `additional_info` 水印不一致」（当前靠零入参天然一致） | Step 2 复审 F2(a)；F-09 | **P1（per-run 化的首要风险）** |
| **G-16** | **默认值方向**：`benchmark_applied=False` 是 fail-safe（漏传保留水印）；若 trials 参数默认语义写成「无试验 = 无需校正」即 fail-open，水印会静默消失 | Step 2 复审 F2(b)；F-05 | **P1** |

---

## 7. 方案矩阵（Step 3 裁决输入；此处仅列候选与调研倾向，**非裁决**）

### B1 trial ledger 形态

| 候选 | 描述 | 代价 / 风险 |
|---|---|---|
| **B1a**（倾向） | run 目录落 `trials.jsonl`（append-only），与 `manifest.json` 同目录；`search_id` 串起同一次搜索的多个 run | **Step 2 P2-3 补**：`manifest` 需 **schema 升版**（现 `"1.1"`，`core/manifest.py:32`）+ 新增 `search_id` 字段（键集 225-242 无该位）+ 旧消费方兼容面（`web/streamlit_app/data.py:223`、`scripts/trace_report.py:102` 均读 manifest）；另需并发写口径（G-11）与重复计数口径（G-12） |
| B1b | 仓内累计账本文件（全局单一真值） | 与 run 目录解耦，但易污染、难复现、破坏「每个输出目录自证」原则（F-14） |
| B1c | 纯内存对象由调用方传入引擎 | 零持久化 → 报告无法自证 |
| B1d | 写入 `FactorDatabase` | 引入存储依赖与迁移面，超出本批 |
| **B1e**（Step 2 复审 P1-2 补） | **扩展现有 manifest**：在 `manifest.json` 内加 `trials` 段（复用 `write_manifest` 多目录写管线 `core/manifest.py:245-255`），不新开文件 | **破坏面最小**（无新文件类型、无新 I/O 路径），代价 = manifest 体积随 trial 数线性增长 + schema 仍要升版（`"1.1"`→`"1.2"`）+ 细粒度 append 需重写整份 JSON；大规模搜索（N 数千）时不适合 |

### B2 校正方法

| 候选 | 描述 | 代价 / 风险 |
|---|---|---|
| **B2a**（倾向） | 仅 DSR（Sharpe 族），自实现 + 与 skfolio 公式逐项对拍 | 需补 skew/kurtosis 与 per-period 换算；不覆盖 p 值族 |
| B2b | 仅 Holm/BH（p 值族，statsmodels 现成） | 需把 Sharpe/绩效转成 p 值，引入额外分布假设；与「Sharpe 虚高」问题不同族 |
| B2c | DSR + Holm/BH 双方法 | 范围膨胀、声明语义需二选一 |
| B2d | 只登记不校正 | **无法诚实翻常量**，水印仍在，等于不做 |
| **B2e**（Step 2 复审 P1-2 补） | **引入第三方 DSR 实现**：`skfolio`（1.15.10，BSD-3-Clause，已逐页核验公式）或 `deflated-sharpe`（0.1.0，社区包） | **被拒理由（拟）**：① 与本仓既有原则冲突——P-046b 已确立「核心自研、第三方仅对拍」（`docs/UPGRADE_MASTER_PLAN.md:262`）；② 新增**运行时依赖面**（`skfolio` 连带引入其 sklearn/优化器栈；`deflated-sharpe` 为 0.1.0 社区包，许可证与维护度需另核）；③ 本仓仅需两个纯函数（期望最大 Sharpe + PSR），自实现约 40 行且可逐项对拍。**代价**：与第三方版本的数值一致性须靠对拍测试保持，第三方升级不自动受益 |

### B3 判定粒度

| 候选 | 描述 | 代价 / 风险 |
|---|---|---|
| **B3a**（倾向） | per-run：`corrected` 由本 run 的 ledger + 校正结果派生；能力常量只表达「能力具备」 | 需改 `requires_research_watermark` / `build_research_watermark` 签名（两处无参调用点 F-09） |
| B3b | 维持全局常量 | 已被 P02 证伪（虚报） |
| B3c | per-run + 全局双字段并存 | 语义冗余，易漂移 |

### B4 试验计数口径

B4a 每次 `engine.run()` 记 1 trial（含失败）｜B4b 仅成功｜B4c 参数组合数（= 网格点数）｜B4d 有效独立试验数（相关性修正，**超范围**）。

### B5 指标落点

B5a 仅 `additional_info["multiple_testing"]`（不进 `performance_metrics`，零 golden 风险）｜B5b 进 `performance_metrics` 新键（L9 证明 golden 安全）｜B5c 独立 `trials_report.json`。

---

## 8. 未决项（U-1..U-10，Step 3 裁决输入）

| # | 未决 | 调研倾向 | Step 2 复审提示 / 依据 |
|---|---|---|---|
| **U-1** | 校正方法：DSR 单方法 / Holm-BH / 双方法 | B2a（DSR 单方法，p 值族另批） | 措辞须限定为「基于 DSR 的选择偏差校正，不覆盖 p 值族 FWER/FDR」（复审 F1）；否则构成命名虚报 |
| **U-2** | ledger 形态与跨 run 聚合（`search_id` 语义） | B1a（备选 B1e） | B1a 代价补 manifest schema 升版与兼容面（P2-3）；B1e 破坏面最小但大规模搜索不适 |
| **U-3** | 失败 trial 是否计入 N | **改为：审计次数 `n_attempts` 与有效 SR 试验数 `n_trials` 分离**（失败计入 attempts、不进 trials） | **反例（P2-2）**：A3 要求 `trial_sharpe_ratios` 每 trial 一条 Sharpe 且 `n_trials` 取非 NaN 数，与「失败计入 N」不可同时成立；故必须拆两字段（G-13） |
| **U-4** | 单 trial（无搜索）是否免水印 | 倾向免，判据 = `n_trials == 1` 显式记录 | **可直接由 A2 裁决**：A2 Notes「single trial or without dispersion → 返回 `trial_sharpe_ratio_mean`」，即 N=1 无需校正；须在 DESIGN 写为「单 trial 显式登记后才可免水印」，不得默认免 |
| **U-5** | `MULTIPLE_TESTING_SUPPORTED` 是否翻 True、语义是否改为「能力具备」 | 翻 True，但真值改由 per-run `corrected` 承担 | 复审 F1：常量名是统计学通名，声明字段须限定族别；翻常量后必须同步 `KNOWN_LIMITATIONS` 文案（G-6） |
| **U-6** | `KNOWN_LIMITATIONS` 处置：删条（5→4）还是改写 | 倾向改写为「多重检验校正仅覆盖 DSR（选择偏差），不支持 p 值族 / PBO / CSCV」 | 复审 F1 同意改写；改写可保留 5 条计数 → **两处 `len==5` 锁不必破**（降低 L2/L7 风险） |
| **U-7** | per-period 换算：年化 Sharpe ÷ √252，还是按日收益重算 | **按日收益重算**（复审 P-裁决） | A4 / A3 Notes：PSR 需 γ₃ / γ₄ 与样本数 T，年化 Sharpe 无法供给高阶矩（F-12 无 skew/kurt）；÷√252 仅能得点估计、不能得 PSR 概率 |
| **U-8** | walk-forward 各折是否登记为 trial（P-051c 已有 walk-forward） | 倾向登记为同一 `search_id` 下的 trial | 需先定 `search_id` 语义（U-2），否则多折会与参数网格混淆 |
| **U-9** | 范围守卫：显式禁止 PBO/CSCV、生成式搜索、p 值族进入本批 | **写死为红线**（复审同意，可直接落 DESIGN §范围守卫） | A5（PBO 出处）仅用于界定边界，不实现 |
| **U-10**（新增） | 是否引入第三方 DSR 实现作**对拍**（非运行时依赖） | 允许**测试期**可选对拍（skfolio 未安装，需另装），但**不得**进 `pyproject` 运行时依赖 | B2e 代价与理由；A12 `deflated-sharpe` 0.1.0 存在但未核实现质量 |

---

## 9. 检索通道与降级链（F3）

| 通道 | 结果 | 降级链 |
|---|---|---|
| 学术检索 `mcp_paper-search_get_crossref_paper_by_doi` ×4 | **成功**（A1 / A5 / A6 / A7 全部命中，题名 + 作者 + 卷期页一致） | 无降级 |
| 通用检索 `WebSearch` ×2 | **成功**（定位 skfolio measures 页与 statsmodels 文档） | 无降级 |
| `WebFetch` skfolio 官方文档 ×3（A2/A3/A4） | **成功** | 无降级 |
| `WebFetch` PyPI 项目页（skfolio） | **成功**（读得 1.15.10） | 无降级 |
| `WebFetch` PyPI JSON API `https://pypi.org/pypi/skfolio/json` | **失败**（`local crawler returned empty content`） | 失败通道 = PyPI JSON API → 实际通道 = PyPI 项目页 WebFetch → 读到的事实 = 版本 1.15.10；**发布日期未取证**。Step 2 复审独立重试**同样失败**，失败可复现 |
| DSR 原文全文（A1） | **未取得**（JPM 付费墙） | 失败通道 = 原文全文 → 实际通道 = Crossref 元数据（存在性 T1）+ skfolio 官方文档（公式与参数口径 T1）→ **原文公式未逐字回读**（登记为未回原文项） |
| arXiv 2608.27734v1 HTML（A10） | **成功**（Step 2 复审补读 abstract + §1 正文，取得「trial ledger + 按试验数与 Sharpe 离散度 deflate」原句） | 降级已收敛：原「仅目录定位」→ 现为 abstract / §1 正文级证据；§4.1 / §4.5 **正文仍未逐字读**，仅作章节定位，**不引用其数值** |
| Holm (1979) 原始论文 | **未解析**（无 DOI） | 记为「未验证」；Holm 方法的存在性改由 **A8** 本地 statsmodels 源码 + **A11** 官方文档支撑 |
| 本仓检索（Grep / Read） | **成功**（§2 全部 16 条 + 契约锁 9 条） | 无降级 |
| 本仓探针执行（E2） | 首跑 **失败**（`ModuleNotFoundError: No module named 'core'`） | 失败通道 = 直调 `.venv\Scripts\python.exe` → 实际通道 = 注入 `$env:PYTHONPATH="f:\Coding\Factor_Trading_v3.0"` 后重跑 → 读到的事实 = P01/P02 全部读数；Step 2 复审独立重写脚本并同样注入 PYTHONPATH，复现成功 |

---

## 10. Step 2 复审记录（2026-12-15 执行）

> **复审形态**：独立 agent **只读**复审（无 Edit/Write、无 git 写操作），**未读实现侧探针脚本**（`%TEMP%\up051b8_step1\probe_step1.py`），自写等价探针 `%TEMP%\up051b8_step2\probe_review.py` 独立重放；12 条引用逐条**独立解析**（Crossref API / arXiv abs 与 html / skfolio 官方页 / 本仓 `inspect` 读 statsmodels 源码）。
> **结论**：**PASS-WITH-COMMENTS**（**2 P1 / 3 P2 / 5 P3**，全部已落回本节与 §5-§9）。
> **异质性如实披露**：复审为子代理**新会话**，但与实现侧**同模型基座**——只消除记忆污染，未消除同分布盲区；RULE-5 的「真独立性」仍待人工判。

### 10.1 F4 引用验证表（复审者独立解析；禁止「已验证」而无效解析记录）

| 引用 | ID | 验证方式 | 状态 | 命中 / 差异 |
|---|---|---|---|---|
| A1 Bailey & LdP 2014 | `10.3905/jpm.2014.40.5.094` | `api.crossref.org/works/…` | **已验证（T1 命中）** | 题名 / 作者 Bailey + López de Prado / JPM 40(5) / 94-107 / 2014-09-30 / ISSN 0095-4918 全一致 |
| A2 `expected_max_sharpe_ratio` | skfolio 1.15.10 文档页 | WebFetch 实拉 | **已验证（T1 命中）** | `SR₀ = μ + σ[(1-γ)Z⁻¹(1-1/N) + γZ⁻¹(1-1/(Ne))]`；`n_trials`「finite and at least 1」；σ「non-negative」；Notes「single trial or without dispersion … `trial_sharpe_ratio_mean` is returned」 |
| A3 `deflated_sharpe_ratio` | 同上 | WebFetch 实拉 | **已验证（T1 命中）** | `DSR = PSR(SR₀)`；`trial_sharpe_ratios`「every trial … not only the selected one」；「All quantities are per-period, not annualized」；「$DSR \geq 0.95$」 |
| A4 `probabilistic_sharpe_ratio` | 同上 | WebFetch 实拉 | **已验证（T1 命中）** | 公式含 γ₃ / γ₄；Notes「per-period」「fewer than three observations, with no dispersion … yields NaN」 |
| A5 Bailey et al. Pseudo-Mathematics | `10.1090/noti1105` | `api.crossref.org` | **已验证（T1 命中）** | 题名 / 4 作者 / Notices AMS 61(5) / p.458 / 2014-05-01 一致 |
| A6 Harvey-Liu-Zhu | `10.1093/rfs/hhv059` | `api.crossref.org` | **已验证（T1 命中）** | 题名 / RFS 29(1) / 5-68 / online 2015-10-09（print 2016-01）一致 |
| A7 Benjamini-Hochberg 1995 | `10.1111/j.2517-6161.1995.tb02031.x` | `api.crossref.org` | **已验证（T1 命中）** | 题名 / JRSS-B 57(1) / 289-300 / 1995-01-01；**摘要正文可读**（FDR / FWER 表述） |
| A8 statsmodels 源码 | 本地 **0.14.6** | `inspect.signature/getsource` | **已验证（T1 命中）** | 签名逐字 `(pvals, alpha=0.05, method='hs', maxiter=1, is_sorted=False, returnsorted=False)`；方法含 `holm` / `fdr_bh` |
| A9 pyproject 依赖 | `5cbb11d` | Read | **已验证（T1 命中）** | `pyproject.toml:39` `"statsmodels>=0.14.0"` |
| A10 arXiv 2608.27734v1 | `2608.27734v1` | `arxiv.org/abs` + `/html/v1` 实拉 | **已验证（T1 命中）** | 题名「What survives honest evaluation? Leakage-safe, search-aware assessment…」/ Eray Gençay / 2026-08-27；§1 正文含 trial ledger + DSR 按试验数与离散度 deflate |
| A11 statsmodels `multipletests` 文档 | stable | WebFetch 实拉 | **已验证（T1 命中，T2 定位）** | 页内「Version: 0.15.0 / Date: Aug 27, 2026」；方法枚举含 bonferroni / sidak / holm-sidak / holm / simes-hochberg / fdr_bh / fdr_by / fdr_tsbh / fdr_tsbky / fdr_gbs / lfdr |
| A12 `deflated-sharpe` | PyPI | `pypi.org/project/deflated-sharpe/` | **已验证（存在性；版本 0.1.0）** | 文档原写「版本未取证」→ 复审解析为 **0.1.0**，已升级入 §4 |

> **未收录于表内的未解析项**：Holm (1979) 原始论文（无 DOI）——保持「未验证」，方法存在性由 A8 本地源码 + A11 官方文档支撑（§9 已登记）。

### 10.2 问题清单与落回状态

| 编号 | 级别 | 复审证据 | 处置 | 落回位置 |
|---|---|---|---|---|
| **P1-1** | P1 | A2/A3/A4 均属 skfolio 1.15.10，A3 原文「SR₀ computed by `expected_max_sharpe_ratio`」= 同一实现自述；K-2/K-3/K-4 被计为两条独立来源 | **已落回**：§5 增「独立性判定」列，K-2/K-3 标「公式细节单源」、K-4 标「单源」；引 A10 作独立第二源覆盖「试验数 + 离散度」层 | §5 |
| **P1-2** | P1 | §7 B2 只有「自实现 + 对拍」，未给「引入第三方实现」候选与被拒理由（违反 L133） | **已落回**：新增 **B2e**（skfolio / deflated-sharpe）含三条被拒理由与代价；新增 **U-10**（允许测试期对拍、禁入运行时依赖） | §7 B2、§8 U-10 |
| **P2-1** | P2 | K-7 支撑全为仓内证据（P02 + F-03/F-04/F-07），无外部锚点 | **已落回**：K-7 标 **`[无外部锚点-自证]`** 并限定「作为本仓实现约束，不作方法学断言」 | §5 |
| **P2-2** | P2 | A3「`trial_sharpe_ratios` … every trial」+「n_trials 取非 NaN 数」与 U-3「失败计入 N」冲突 | **已落回**：U-3 改为 **`n_attempts` / `n_trials` 分离**；新增缺口 **G-13** | §8 U-3、§6 G-13 |
| **P2-3** | P2 | B1a 代价仅「并发写与跨 run 聚合」，未涉 manifest schema 与兼容面 | **已落回**：B1a 代价补 schema 升版（`"1.1"`→）+ `search_id` 字段 + 两处消费方（`web/streamlit_app/data.py:223`、`scripts/trace_report.py:102`）；新增 **B1e**（扩展 manifest） | §7 B1 |
| **P3-1** | P3 | `test_batch_backtest.py` 实际止于 105 行（6 例在 59-105）；`write_manifest` 实为 245-255 | **已落回**：F-14 / F-16 行号订正 | §2 |
| **P3-2** | P3 | G-9「仅命中包内 + 测试」不实：`README.md:354,356,444`、`ARCHITECTURE.md:137`、`architecture_upgrade_plan.md:351-378,1116,1128,1221`、`CHANGELOG.md:67-69` 均命中 | **已落回**：G-9 改为「生产代码零调用 + 文档面残留」并列出路径 | §6 G-9 |
| **P3-3** | P3 | `std` 读数 0.5819（ddof=0）vs 文档 0.5833（ddof=1） | **已落回**：§3 增自由度口径注（`0.5833 = 0.5819×√(200/199)`） | §3 |
| **P3-4** | P3 | PyPI `deflated-sharpe` 实为 0.1.0 | **已落回**：A12 版本升级为 0.1.0（已解析） | §4 |
| **P3-5** | P3 | A2 Notes 原话「can overestimate the expected maximum」；「overly conservative adjustment」是 A3 Notes 原话 | **已落回**：K-4 措辞按来源分别归属 | §5 K-4 |

### 10.3 复审额外发现（已并入缺口）

| 复审发现 | 并入 |
|---|---|
| **F2(a)** 水印双派生点（`analytics.py:363` / `engine_v2.py:2447`），per-run 参数漏传即不一致 | **G-15（P1）** |
| **F2(b)** 默认值方向：`benchmark_applied=False` 是 fail-safe；trials 若默认「无试验=免校正」即 fail-open | **G-16（P1）** |
| **F2(c)** `BatchBacktestEngine` 实例级 `self.results.update(...)`（`engine.py:114,175`）会吞掉前一 run 的试验数 | **G-12（P2）** |
| **F3(a)** 并发写无锁（`max_workers=4` 但当前串行注释） | **G-11（P2）** |
| **F3(c)** 失败 trial 无 SR → 与 DSR 输入冲突 | **G-13（P2）** |
| **F3(d)** ledger 写失败静默降级（`engine_v2.py:2540-2541` 仅 warning）→ 不自证 run | **G-14（P2）** |
| **F1** 只做 DSR 时 `MULTIPLE_TESTING_SUPPORTED` 属**命名虚报**（除非声明限定族别） | §8 U-1 / U-5 / U-6 的处置要求 |
| **U-7** 可直接裁决：PSR 需 γ₃ / γ₄，年化 Sharpe ÷√252 不供给高阶矩 | §8 U-7 改「按日收益重算」 |
| **U-4** 可直接裁决：A2 Notes 已给 N=1 退化判据 | §8 U-4 补依据 |
| **U-9** 可直接写死红线 | §8 U-9 标「可直接落 DESIGN」 |

### 10.4 放行判定

- E3 的 **16 条事实 + 9 条契约锁**：内容零错误，仅 2 处行号尾部截断（已订正）；
- E2 两探针**可独立复现**：P01 的 mean / median / max / share 完全一致（std 差异经查为 ddof 口径，非种子问题）；P02 五个读数逐字一致；
- 引用 **12/12** 可解析，其中 **11 条 T1 命中 / 1 条 T2 定位**；暂无「未验证」以外的灰区条目（Holm 1979 保持未验证）；
- **放行 Step 3**：2 P1 已按「标单源 + 补 B2e 候选」落回，无需回 Step 1 重做调研。
