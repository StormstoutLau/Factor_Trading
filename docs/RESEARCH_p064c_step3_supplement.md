# RESEARCH（补充）— P-064c §8 关键未决项：外部案例、学术资料与本仓落点（Step 3 前置）

> **批次**：P-064c（§8 U-P064c-1..U-P064c-11 补充调研；Step 2 独立复审后、Step 3 DESIGN 前）
> **日期**：2026-12-16
> **状态**：**补充调研落盘（2026-12-16）**；**零代码 / 零测试改动 / 未提交**；基线 `25c4ab2`（工作树仅 3 个文档项：`M docs/PROGRESS.md`、`M docs/RESEARCH_p064_selection_bias_mechanisms.md`、`?? docs/RESEARCH_p064c_calibration_deepening.md`，本文件为第 4 项）。**不替代 Step 3 设计**；**U-P064c-1..9 已裁决（2026-12-16）= 采纳本文 §5 修订建议（见 [RESEARCH_p064c §8.2](RESEARCH_p064c_calibration_deepening.md) 与本文 §10）**；U-P064c-10/11 留 Step 3（后于 2026-12-17 用户指令关闭，见 [RESEARCH_p064c §8.3](RESEARCH_p064c_calibration_deepening.md)）；不改写 Step 1-2 已完成的 E3/E2/F4 记录，仅追加外部来源 S18-S30、探针 Q1-Q3、关键结论 K-8..K-11 与 §8.1 修订建议。
> **上游**：[RESEARCH_p064c §8 / §11.4](RESEARCH_p064c_calibration_deepening.md)（U-P064c-1..11 与放行输入）；[RESEARCH_p064 §1.4 / §7 B10 / §8 U-8,U-9](RESEARCH_p064_selection_bias_mechanisms.md)；[RESEARCH_p046c_u7_u9_supplement](RESEARCH_p046c_u7_u9_supplement.md)（补充调研先例格式）
> **契约**：SPEC_PROCESS v1.8.1｜F1 来源日期 / F2 版本 / F3 降级链 / F4 引用验证表｜关键结论 ≥2 独立来源且 ≥1 T1｜T1 一手（出版社/官方文档/官方仓库页）+ 仓内 E3/E2｜零新依赖 / 无网络运行时依赖 / TSP 零代码复制 / 不重开 P-064a/b 既有语义｜探针与输出仅写仓外 `%TEMP%\p064c_supplement\`

---

## 0. 本文定位

用户指令：「**§8 的关键未决项 进行补充调研 充分搜索外部案例 学术资料 结合问题实际**」。本文只做三件事：

1. 补充检索外部案例/学术/官方资料（S18-S30，13 条新来源，全部 T1），填补 Step 1 遗留的软件生态、监管规范、经验研究与存储格式证据；
2. 复核本仓实际约束（依赖声明、接口/测试锁、跨层边界、已有中间量）@`25c4ab2`，并运行仓外数值探针 Q1-Q3；
3. 对 §8 的 U-P064c-1..11 给出可裁决的修订建议（写入 [RESEARCH_p064c §8.1](RESEARCH_p064c_calibration_deepening.md) 与本文件 §5），供 Step 3 DESIGN 承接。

**结论先行（对 §8 的修订建议）**：

1. **U-P064c-1 范围**：维持 **B-8b**——本批核心 = **M4（逐 trial 收益序列 + 显式 `N_eff` 接口）** 与 **M5 路线②接口化**；**M6 延后**（B-5a）；**M8 以文档/流程 + 现有 provenance 为主**（B-6a）。M5 复用须走「`core` 纯协议/结果类型 + `agents/` 或调用层适配器」，`core` **不反向 import `agents`**。
2. **U-P064c-2 DSR 接口**：首选**独立新函数**（显式接收 `n_eff`），`TrialsContext` 6 标量 / `evaluate_trials` 判定表 / `TrialsResult` 7 字段 / `TRIALS_METHOD` 9 键 / `additional_info["trials"]` 7 键**全部零改动**；若增加可选关键字，必须默认 `None` 且旧数值逐位不变，并显式重审 L1 精确集合断言。
3. **U-P064c-3 收益序列落盘**：opt-in **sidecar `.npz`（compressed）** 优先——零新依赖（numpy 已有）、`allow_pickle=False`、日期/候选 id 用**显式定长 Unicode/数值 dtype**（Q2 实测 object dtype 会被 `allow_pickle=False` 拒绝）；既有 JSONL/CSV/summary 9 键锁不动；**parquet 排除出核心方案**（`pyarrow` 仅由可选组 `streamlit` 传递，`pyproject.toml` 核心依赖未声明；`fastparquet` 未安装）。
4. **U-P064c-4 `N_eff` 口径**：最小接口 = **调用方显式 `n_eff`（`1 ≤ n_eff ≤ n_valid`，非法 fail-loud）**；内置估计器（Li-Ji 特征值法 / 谱参与率 / ONC 风格聚类）作为**可插拔 opt-in 估计器**，输出必须记录 `method + 参数 + seed`，禁止静默回退到名义 N。Q1 同一 best 收益序列仅改 `N_eff` 口径：DSR **0.5225（名义 60）→ 0.6691（Li-Ji 20）→ 0.8509（PR 5.04）→ 0.9092（ONC 3）→ 0.9135（avg_corr 2.88）**；外部 S21（ACM 2026）名义 7,776 → DSR 0.995/0.390/0.072 为同向强证据。
5. **U-P064c-5 M5 路线**：路线②优先，但**复用边界需重画**（core 不 import agents；`import-linter` C2 的 `root_packages` 未列 `agents`，属检查盲区而非许可）；`ThompsonSamplingAllocator` 用全局 `np.random`（`agents/strategy_allocator.py:567`）不可复现，接线须注入 rng 或仅用确定性分配器。路线①/③本批**仅接口预留**：Python 参考实现 `arch` 9.0.0（NCSA）已含 MCS/SPA/StepM，但不在仓依赖（不能加）；R `MCS` 0.2.1（GPL-2）亦不可用；且 SPA/StepM 还需 **benchmark 损失流**（本仓搜索链当前不产出）。路线③仅在「必须交付单一冠军」时启用。
6. **U-P064c-6 M5 输入/输出契约**：新独立纯函数/结果类型；输入 `T×K` 收益/损失矩阵（+候选 id/日期；路线③加 benchmark），输出存活集 / 权重序列 / verdict（含方法、参数、`seed`、`reps`、`block_size` 等审计字段）；不改 `NestedReport` / `ReleaseGate`；与 M4 sidecar 共享读取入口。
7. **U-P064c-7 M6**：维持延后（B-5a）。外部生态：`confseq` 0.0.11 自述 early-stage/alpha 且需 C++14+Boost；`onlineFDR` 2.22.0（R/GPL-3）与 `safestats` 0.8.9（R/LGPL-3）均为 R 包；本仓固定网格全枚举 + `max_rounds=1` 无自适应消费方。DESIGN 只登记触发条件与接口预留。
8. **U-P064c-8 M8**：维持 B-6a（文档/流程 + provenance）；对外锚点更新为 **SR 26-2（2026-04-17，已取代 SR 11-7 与 SR 21-8）** 的「effective challenge / 独立客观审查 / 局限披露与持续监控」；MLflow Model Registry（alias/tag/annotation）与 TF Model Card Toolkit（JSON schema）仅作字段模板参照。不改 `PluginEntry`/`StrategyMeta`；若出现可机检需求再做 B-6c 审计 sidecar。
9. **U-P064c-9 声明/水印**：默认 B-7a 不动；若 M4 公开结果携带 `n_eff`/估计方法或 M5 产出新结论，走 **B-7b 加法式**扩展 `multiple_testing`/限制说明并同步 L5/L6 精确集合测试；能力常量、默认 `corrected=False`、golden 零改动。
10. **U-P064c-10 依赖/性能/测试**：零新依赖可行（numpy 2.4.6 / scipy 1.17.1 / scikit-learn 1.9.0 / pandas 3.0.3 已在核心依赖）；Q2：1000 trials × 500 日 compressed npz 3.7 MiB（CSV 10.6 MiB，写 0.17s vs 0.50s）；Q1：ONC 风格 K=60、repeat=2 约 2.4-3.7s/seed（k=2..59），K 上百需披露成本；测试用低规模夹具、独立新文件，基线 collect 2014 / mypy 176·0 / black 380 / golden 25 不变。
11. **U-P064c-11 接线边界**：不改 `NestedReport` / `ConfirmationLedger` / `HypothesisSpec` / P-064a/b 旧语义；`_run_search` 已在 `batch_backtest/engine.py:440` 算出 `returns = snapshot_returns(...)`，可作为 opt-in sidecar 的唯一口径来源（唯一日期 `keep="last"`、`pct_change().dropna()`，见 `core/trials.py:86-98`）；`NestedReport` 仍不携带收益；旧观察项继续留观察。

---

## 1. U-P064c-1..11 决策问题与修订建议总表

| ID | 问题 | Step 1-2 倾向 | 补充调研修订建议（详见 §5） | 新增依据 |
|---|---|---|---|---|
| **U-P064c-1** | 范围与拆批（M4/M5/M6/M8；承接 U-8/U-9） | B-8b：M4+M5 核心；M6 延后；M8 文档/流程 | **维持 B-8b**；核心明确为 M4（收益序列+显式 `N_eff`）+ M5 路线②接口化；M5 适配层不反向依赖 `agents`；M6 延后；M8 文档/流程 | S18-S27、Q1-Q3、§3 |
| **U-P064c-2** | M4 如何接 DSR（新函数/可选 `n_eff` 字段；`TrialsContext` 动否） | 保持 6 标量+旧行为；独立函数/可选字段加法式 | **首选独立新函数（显式 `n_eff`）**；旧 `TrialsContext`/`evaluate_trials`/`TrialsResult`/`TRIALS_METHOD` 零改动；如加可选关键字须默认 `None`、旧数值逐位不变并重审 L1 精确集合锁 | S1/S3/S21、Q1、§3 |
| **U-P064c-3** | 逐 trial 收益序列落盘：位置/格式/键/长度/频率/复权/失败/预算 | sidecar 或 `SearchOptions` 可选字段；零新依赖 | **opt-in sidecar `.npz` compressed**；`allow_pickle=False` + 显式 Unicode/数值 dtype；键含 `search_id/param_id/date`；`snapshot_returns` 唯一口径；仅有效 trial、缺失不补零；**parquet 因非核心依赖排除**；旧 JSONL/CSV/summary 锁不动 | S28/S29、Q2/Q3、§3 |
| **U-P064c-4** | `N_eff` 口径与边界（参与率/聚类/外部输入；范围/常数/缺样本） | 先调用方显式 `n_eff` + 可插拔估计器 | **显式 `n_eff ∈ [1,n_valid]` fail-loud 为最小接口**；内置估计器（Li-Ji / PR / ONC 风格）opt-in 可插拔，记录 method/参数/seed 并做敏感性披露；禁止静默默认或回退名义 N | S3/S20/S21/S30、Q1 |
| **U-P064c-5** | M5 路线：MCS / no-regret / SPA+StepM / 仅接口 | 路线②复用 `agents/strategy_allocator.py` + 接口支持①/③；③仅必须单冠军时 | **路线②优先但用 core 协议+调用层/agents 适配器（core 不 import agents）**；Thompson 全局 RNG 需注入或不用；①/③本批仅接口预留（`arch`/R MCS 非零依赖；SPA/StepM 缺 benchmark 流）；③仅单冠军时 | S18/S19/S6/S7/S8、§3 |
| **U-P064c-6** | M5 输入/输出契约与接线（与 `NestedReport`/`ReleaseGate` 关系） | 新独立纯函数/结果类型；不改 `NestedReport`；与 M4 收益共享 | 维持：**新独立纯函数/结果类型**；输入 `T×K` 收益/损失矩阵（+候选/日期/可选 benchmark）；输出存活集/权重/verdict 伴审计元数据；共享 M4 sidecar 读取；独立测试文件 | S6/S7/S18/S19、P05、§3 |
| **U-P064c-7** | M6 是否纳入（原语 vs 多轮 `HypothesisSpec`） | 当前无自适应 → 延后 B-5a，登记触发条件与接口预留 | **维持延后**：Python `confseq` alpha/C++14+Boost、R `onlineFDR`/`safestats` 非核心可用；无自适应消费方；仅 DESIGN 登记触发条件/预留 | S9-S13、S25-S27、P04 |
| **U-P064c-8** | M8 范围（仅流程/文档+provenance vs registry 审核态/审计字段） | 文档/流程（B-6a）；可机检时 B-6c | **维持 B-6a**；流程锚点更新为 **SR 26-2**（取代 SR 11-7/SR 21-8）的 effective challenge/独立审查/局限披露；MLflow/Model Card 仅作字段参照；不改 registry/`StrategyMeta`；可机检再 B-6c | S22/S23/S24、S14-S16、§3 |
| **U-P064c-9** | 声明/水印联动（`multiple_testing`/限制/`out_of_sample`；L5/L6 同步） | 默认 B-7a；若公开 `n_eff` 则 B-7b 加法式 | **维持 B-7a 默认**；若 M4 公开 `n_eff`/method 或 M5 新结论，走 **B-7b 加法式**并同步 L5/L6 精确集合锁；无 golden 重录、默认 `corrected=False` 不变 | S22/S23/S24、P06、§3 |
| **U-P064c-10** | 依赖/性能/测试门禁（零新依赖；成本；夹具规模；基线） | 零新依赖；新测试独立文件；成本 DESIGN 披露 | **零新依赖确认**（核心 deps 无 `arch`/`pyarrow`/`fastparquet`；`pyarrow` 仅 streamlit 可选组传递）；存储/ONC 成本已量化（Q1/Q2）；测试低规模夹具+独立新文件；基线 2014/176/380/25 不变 | S18/S19/S28/S29、Q1-Q3 |
| **U-P064c-11** | 与 P-064a/b 接线边界（`NestedReport` 收益、旧观察项） | 不改 `NestedReport`/`ConfirmationLedger`；新收益出口/自定义 evaluator；旧观察项留观察 | **维持**：不改 P-064a/b 旧契约；M4 sidecar 由 `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；M5 共享读取；旧观察项继续留观察 | §3、P05、F-16/F-17 |

---

## 2. 外部案例与学术资料（S18-S30，全部 T1）

### 2.1 来源清单（F1 日期 / F2 版本 / F3 见 §9）

> 读取日均为 **2026-12-16**；S1-S17 见原文档 [RESEARCH_p064c §4](RESEARCH_p064c_calibration_deepening.md)；以下为补充轮新增。抓取深度逐项标注（**未把摘要/文档级写成全文级**）。

| ID | 来源 | Layer | 日期（发布 / 读取） | 版本/标识 | 用途 |
|---|---|---|---|---|---|
| **S18** | Sheppard, K.，`arch`（ARCH for Python）：Multiple Comparison Procedures（SPA/RealityCheck、StepM、MCS）参考文档 + PyPI 包页 | **T1**（官方文档 + PyPI 页；文档版本页与 PyPI 不一致已披露，§9） | PyPI 发布 **2026-11-12**／读取 2026-12-16；文档 latest 页标 7.2.0 / devel 9.0.1 | PyPI **9.0.0**；License **NCSA**；Python >=3.10；`https://arch.readthedocs.io/en/latest/multiple-comparison/multiple-comparison-reference.html`；`https://pypi.org/project/arch/` | M5 路线①/③ 的 Python 参考实现与 API/成本对照（MCS 输入 `T×k` 损失、SPA/StepM 需 benchmark；默认 `reps=1000`、`block_size=sqrt(T)`、stationary bootstrap）；**不在仓依赖** |
| **S19** | Catania, L.，`MCS`（Model Confidence Set Procedure，CRAN R 包）+ Bernardi, M. & Catania, L.，「The Model Confidence Set package for R」 | **T1**（CRAN 官方包页 + arXiv 预印本） | CRAN 发布 **2026-10-19**（canonical 页；index 页残留 0.2.0/2026-03-19 已披露，§9）／读取 2026-12-16；arXiv 提交 **2014-10-30** | CRAN **0.2.1**；DOI `10.32614/CRAN.package.MCS`；License **GPL-2**；`arXiv:1410.8504v1` | M5 路线① 的 R 实现对照（Hansen-Lunde-Nason 2011 MCS；bootstrap EPA 检验；任意损失函数）；**R 包/非 Python 依赖** |
| **S20** | OpenQuant 官方文档：`onc`（Optimal Number of Clusters）模块 | **T1**（官方项目文档；页面自述「not yet reviewed by a human」，可复核性注记） | 读取 2026-12-16（页面未标发布日） | `https://open-quant.github.io/openquant/modules/onc/`；实现 López de Prado & Lewis 2019 / *Machine Learning for Asset Managers* Ch4 ONC | M4 `N_eff` 聚类路线：`d_ij=sqrt(0.5(1-ρ_ij))`、k-means++/`KMeans(n_init=1)`、silhouette 选择分 `q=E[S]/sqrt(V[S])`（非校准显著性）；`get_onc_clusters(corr, repeat)` / `_with_seed(..., seed=42)`；注意事项（seed 依赖、`O(N^3)` 或更高、无结构也返回 ≥2 簇、负相关按距离、输入 PSD、partition 非证据、聚类数是建模选择） |
| **S21** | Khanna, S.，「The Grid Is the Alpha: Measuring Effective Multiplicity and Permutation Nulls in LLM Event-Driven Trading」 | **T1**（ACM/Crossref 元数据 + 检索摘要片段级，未通读全文） | 发布 **2026-11-13**／读取 2026-12-16 | DOI `10.1145/3858063.3858869`；*Proceedings of the 7th ACM International Conference on AI in Finance* pp. **339-347** | M4 经验警示：名义 7,776 个配置 → 有效独立试验数按最便宜估计器 20 / 按 measurement 160 → DSR 0.995 → 0.390 → 0.072；证明 `N_eff` 口径对结论影响巨大且无单一 ground truth |
| **S22** | Board of Governors of the Federal Reserve System 等，**SR 26-2**「Revised Guidance on Model Risk Management」 | **T1**（联邦储备委员会官方页 + 附件 PDF 原文） | 发布 **2026-04-17**／读取 2026-12-16 | `https://www.federalreserve.gov/supervisionreg/srletters/sr2602.htm`；**取代 SR 11-7（2011-04-04）与 SR 21-8（2021-04-09）**；PDF `SR2602a1.pdf` | M8 组织门禁外部锚点：effective challenge（客观专家批判性分析/独立性）、validation 评估可靠性与局限、审查 rigor/effectiveness 而非组织结构、即使验证充分仍需披露局限/监控/补充分析 |
| **S23** | MLflow 官方文档：Model Registry | **T1**（官方文档 latest，未钉版本号；读取 2026-12-16） | 读取 2026-12-16 | `https://www.mlflow.org/docs/latest/model-registry/` | M8 行业实践参照：集中模型存储/lineage/version/alias（champion）/tag/annotation；版本 tag 可记录 `pre_deploy_checks: "PASSED"` 等审核态；外部平台，非本仓依赖 |
| **S24** | TensorFlow 官方文档：Model Card Toolkit guide | **T1**（官方文档；页面标注最后更新 2023-10-03 UTC；读取 2026-12-16） | 更新 **2023-10-03**／读取 2026-12-16 | `https://www.tensorflow.org/responsible_ai/model_card_toolkit/guide`；JSON schema `model_card.schema.json` | M8 报告/文档 schema 参照：model card 字段结构化存储（Python API / ML Metadata 填充、HTML 输出）；非本仓依赖 |
| **S25** | Robertson, D. S., Liou, L., Ramdas, A., Karp, N. A. 等，`onlineFDR`（Bioconductor R 包） | **T1**（Bioconductor 官方包页） | Release 3.24 读取 2026-12-16 | 版本 **2.22.0**；DOI `10.18129/B9.bioc.onlineFDR`；License **GPL-3** | M6 外部生态：在线多重假设检验 FDR/FWER（假设流式到达，含 LOND/LORD/LORD++/SAFFRON 等，文档/摘要级）；R 包，非 Python 核心依赖 |
| **S26** | Howard, S. R., Waudby-Smith, I. & Ramdas, A.，`confseq`（PyPI） | **T1**（PyPI 官方页） | 发布 **2023-01-26**／读取 2026-12-16 | 版本 **0.0.11**；License **MIT**；`https://pypi.org/project/confseq/` | M6 外部生态：confidence sequences / uniform boundaries / always-valid p-values；页面明示「**early-stage development and should not be considered stable**」；C++14 + Boost 构建；引用 Howard et al. 2021 AOS 等 |
| **S27** | Ly, A., Turner, R., Wang, Y. 等，`safestats`（CRAN R 包） | **T1**（CRAN 官方包页） | 发布 **2026-10-05**／读取 2026-12-16 | 版本 **0.8.9**；DOI `10.32614/CRAN.package.safestats`；License **LGPL (≥3)**；Depends R (≥4.5) | M6 外部生态：safe anytime-valid tests（safe t-test / two proportions），在 optional stopping / continuation 下有效；R 包，非 Python 核心依赖 |
| **S28** | NumPy 官方文档：`numpy.savez_compressed` / `numpy.load` | **T1**（NumPy 官方文档；本仓 numpy 2.4.6） | 读取 2026-12-16 | `https://numpy.org/doc/stable/reference/generated/numpy.savez_compressed.html` | M4 存储：把多个数组写入单个压缩 `.npz`（zip 内 `.npy`）；`np.load(..., allow_pickle=False)` 安全路径要求非 object 数值/显式 dtype（Q2 实测） |
| **S29** | pandas 官方文档：`DataFrame.to_parquet` | **T1**（pandas 官方文档；本仓 pandas 3.0.3） | 读取 2026-12-16 | `https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_parquet.html` | M4 存储：`engine={'auto','pyarrow','fastparquet'}`，需 `pyarrow` 或 `fastparquet`；本仓核心依赖未声明 → **不适用零新依赖核心方案** |
| **S30** | Li, J. & Ji, L.，「Adjusting multiple testing in multilocus analyses using the eigenvalues of a correlation matrix」 | **T1**（Springer/Nature 官方页 + Crossref API 元数据） | online **2005-08-03**；print 2005-09（月精度）／读取 2026-12-16 | *Heredity* **95(3):221-227**；DOI `10.1038/sj.hdy.6800717` | M4 `N_eff` 特征值法锚点：`Meff = Σ f(|λ_i|)`，`f(x)=I(x≥1)+(x−floor(x))`，`1≤Meff≤M`； genomics/Šidák 场景，非 DSR 校准口径（跨域需披露） |

**深度限制（E5 披露）**：S18/S19 为官方包页 + 文档/参考页级（未下载源码，API 签名以官方参考文档为准）；S20 为官方项目文档页（**页面自述未经人工审阅**，且其实现为 López de Prado & Lewis 2019 的 ONC，与本仓 S3 同源，不重复计独立来源）；S21 为 Crossref 元数据 + 检索摘要片段级（未通读全文，数字取自摘要/片段，未独立复现其数据）；S22 为官方 HTML + PDF 原文摘录级（引文已按 PDF 文本核对）；S23/S24/S28/S29 为官方文档级；S25 为 Bioconductor 包页级；S26 为 PyPI 页级；S27 为 CRAN 包页级；S30 为 Crossref 元数据 + 出版商页面片段级（公式来自官方 PDF 片段/摘要）。

### 2.2 主题证据小结

- **M4 (`N_eff`)**：S21 给出量化冲击（名义 7,776 → 有效 20/160 → DSR 0.995/0.390/0.072），说明 `N_eff` 既不是常数也不是免费估计；S20 给出 ONC 工程注意事项（seed 依赖、`O(N^3)`、无结构仍 ≥2 簇、partition 非证据、需做窗口/表示/seed 敏感性检查）；S30 给出特征值 `Meff` 的成熟公式（有界 `[1,M]`，但属 genomics/Šidák 语境，不能直接当 DSR 的独立试验数）；S3（López de Prado & Lewis 2019，`E[K]` 聚类）与 S1（DSR 以独立试验数 N 定义）维持原 K-1。**结论：`N_eff` 必须作为显式、可审计的建模选择，不能藏默认值。**
- **M5 路线**：S18 表明 Python 生态已有成熟实现（`arch`：SPA/RealityCheck、StepM、MCS；MCS 输入 `T×k` 损失矩阵且默认 `reps=1000`、`block_size=sqrt(T)`、stationary bootstrap；SPA/StepM 需 benchmark 损失流），但 `arch` 9.0.0（NCSA）**不在本仓核心依赖、也不能新增依赖**；S19 表明 R 侧有 `MCS` 0.2.1（GPL-2，bootstrap EPA、任意损失），同样不是 Python 核心可用项；仓内已有 `agents/strategy_allocator.py`（Hedge/FTRL/UCB/Thompson/MeanVariance/DLM）与 P03 可用读数，因此**零新依赖/最小改动**下路线②（适配复用）成本最低，路线①/③仅接口预留、待明确许可/依赖裁决或「必须单一冠军」时再实现。
- **M6**：S25/S26/S27 + 原 S9-S13 表明方法学与实现都已存在，但 **Python 可用项 `confseq` 为 alpha 级（自述不稳定、C++14/Boost 构建）**，成熟实现集中在 R（`onlineFDR`、`safestats`）；而本仓当前无自适应搜索（固定网格全枚举、`HypothesisSpec.max_rounds=1`，P04），没有消费方。**延后与外部成熟度/本仓实际一致。**
- **M8**：S22（SR 26-2）把「验证 = 评估可靠性与局限」「effective challenge = 具备适当专业与独立性的客观批判」「审查 rigor/effectiveness 重于组织结构」「验证后仍需披露局限/监控/补充分析」写入现行监管指引（并已取代 SR 11-7 / SR 21-8）；S23（MLflow registry：alias/tag/annotation，可标记 `pre_deploy_checks`）与 S24（Model Card Toolkit JSON schema）显示行业以**结构化元数据/版本标签/模板字段**承载审核态与披露；S14-S16（原 K-6）维持。**在本仓无审核字段/无审核流程引擎的前提下，B-6a 文档与流程约定 + 已有 provenance 是合理落点；B-6c 审计 sidecar 可作为按需加法项。**
- **存储/依赖**：S28/S29 + Q2/Q3 表明：parquet 需 `pyarrow`/`fastparquet`，核心依赖未声明（本地 `pyarrow 26.0.1` 仅由可选 `web` 组 `streamlit 1.67.0` 传递引入；pandas 3.0.3 的 `pyarrow` 依赖仅在 extras `pyarrow/parquet/feather/all`）；compressed npz 是零新依赖的唯一紧凑二进制选项，但 `allow_pickle=False` 对 dtype 严格（Q2 实测 object dates 报 `ValueError: Object arrays cannot be loaded...`）。

### 2.3 补充关键结论（K-8..K-11；每条 ≥2 独立来源且 ≥1 T1）

| # | 结论 | 来源（独立性说明） |
|---|---|---|
| **K-8** | `N_eff` 无单一“正确”估计：同一收益/方差下，不同口径可将 DSR 从保守推向接近 1；因此必须要求调用方显式给出或显式选择估计器/参数/seed，并在结果中披露估计方法与敏感性，禁止静默默认或回退名义 N。 | S21（T1：ACM 2026 经验冲击 0.995→0.390→0.072）+ S30（T1：Li & Ji 2005 特征值 Meff，独立团队/领域）+ S20（T1：OpenQuant ONC 注意事项，独立项目；与 S3 同作者谱系不计独立）+ Q1（仓外数值：同一收益 DSR 0.5225→0.9135）；S3/S1 为既有口径佐证 |
| **K-9** | MCS/SPA/StepM 的工程实现存在但不在本仓核心依赖：Python `arch`（NCSA）与 R `MCS`（GPL-2）均无法在零新依赖/纯 Python 核心方案中直接消费；路线①/③若无新依赖则需自研 bootstrap 且需 `T×K` 损失流（SPA/StepM 还需 benchmark 流），成本显著高于路线②（复用现有 `agents/` 在线分配器，但需适配层处理跨层边界与 RNG）。 | S18（T1：arch 参考文档 + PyPI）+ S19（T1：CRAN MCS + arXiv:1410.8504，独立团队）+ S6/S4/S2/S5（原方法学）+ §3/§5 仓内 E3（`agents/strategy_allocator.py`；`pyproject.toml`；import-linter） |
| **K-10** | 本仓当前阶段延后 M6 与外部生态成熟度一致：Python `confseq` 仍为 alpha/需 C++ 构建，成熟 anytime-valid/online-FDR 实现主要是 R 包（`onlineFDR` 2.22.0、`safestats` 0.8.9）；且仓内无自适应多轮搜索消费者（`max_rounds=1`）。 | S25（T1：Bioconductor onlineFDR，GPL-3）+ S27（T1：CRAN safestats，LGPL-3，Ly/Grunwald 团队）+ S26（T1：PyPI confseq，自述 early-stage，与 S25 共享 Ramdas 不计独立）；S9-S13 原 K-5；E3 F-19 + P04 |
| **K-11** | 组织门禁的当前外部基线是流程/审查/披露而非某个字段：SR 26-2（已取代 SR 11-7/SR 21-8）要求 effective challenge、独立客观审查、局限沟通与持续监控；行业平台（MLflow registry）与报告工具（TF Model Card Toolkit）以 alias/tag/annotation 与 JSON schema 承载版本、审核状态与模型卡披露，可作为本仓文档/流程模板参照，但不构成本仓必须引入的代码字段。 | S22（T1：Fed SR 26-2 官方页/PDF）+ S23（T1：MLflow 官方文档）+ S24（T1：TensorFlow 官方文档）+ S14-S16（原 K-6，ACM/PNAS/Patterns 不同团队） |

---

## 3. 结合本仓实际（@`25c4ab2`；代码零改，工作树仅文档项）

> 复核方式：读取 `pyproject.toml`、`uv.lock`（`pyarrow` 条目）、`core/trials.py`、`core/trial_ledger.py`、`core/selection.py`、`core/registry.py`、`core/validation.py`、`core/nested_walk_forward.py`（行号沿用 Step 1 E3 的 F-01..F-25）、`agents/strategy_allocator.py` 与 L1/L5/L6/L7 测试断言；另以 Q3 运行时核对环境依赖。

| 约束/事实 | 证据（@`25c4ab2` / 本轮核对） | 对 §8 的含义 |
|---|---|---|
| **核心依赖零 pyarrow/fastparquet/arch** | `pyproject.toml:27-48` 核心依赖 20 项无三者；`arch` 未安装（Q3 `find_spec=False`）、`fastparquet` 未安装；`pandas 3.0.3` 的 pyarrow 需求仅在 extras `pyarrow/parquet/feather/all`；本地 `pyarrow 26.0.1` 仅由 `web` 可选组 `streamlit 1.67.0`（无条件 `pyarrow!=25.0.0,<27,>=12.0.0`）传递引入；`uv.lock:2196` 有 pyarrow 条目且在 `streamlit` 依赖块 `uv.lock:3170` | **U-P064c-3/10**：parquet 不可作为核心存储格式（仅在装了 `web` extra 的环境偶然可用）；**修正 Step 1「无 pyarrow」表述为「本地有但非核心声明依赖」**；`.npz`/CSV 是零新依赖路径 |
| **DSR 接口锁定** | `core/trials.py:53-68` `TrialsContext` 6 标量（frozen，docstring 明示 manifest 膨胀约束）；`:228-282` `evaluate_trials` 判定表用 `context.n_trials`（`:269`）；`:71-83` `TrialsResult` 7 字段；`:26-43` `TRIALS_METHOD` 9 键；`:185-196` `deflated_sharpe_ratio` 直调 `expected_max_sharpe_ratio(n_trials, std, 0.0)` | **U-P064c-2**：新增独立函数/可选 `n_eff` 不得改 `evaluate_trials` 旧数值；若改 `TRIALS_METHOD` 9 键须同步 `tests/test_u_p051b_8_trials_multiple_testing.py` 精确集合断言（T-15） |
| **精确集合测试锁** | `tests/test_u_p051b_8_trials_multiple_testing.py`：16 例；L62-70 锁 `multiple_testing` 6 键、`additional_info["trials"]` 7 键；L416 精确 `set(info["trials"]) == ADDITIONAL_TRIALS_KEYS`；T-15 锁 `TRIALS_METHOD` 9 键/声明 10 键/限制 5 条；`tests/test_validation_declaration.py` 4 例；`tests/test_a13_research_watermark.py` 10 例；`tests/test_p062_search_trial_registration.py` 16 例（T-1 锁 CSV 9 列/JSONL 12 键/summary 9 键；T-14 锁 results 6 键、report_data 4 键、`additional_info` 仅 +trials）；`test_p064a_fixed_n_selection.py` T-12 锁 legacy JSONL 12 键精确集合 | **U-P064c-2/3/9**：新增 `n_eff`/声明字段/ledger 字段或文件必须默认关闭、旧键集不变；公开面若增键必须显式同步测试并在 Step 3 裁决 |
| **逐 trial 收益中间量已存在但被丢弃** | `batch_backtest/engine.py:440` `returns = snapshot_returns(tracker.get_snapshots())`；`:441-443` `per_period_sharpe`；`:444-449` 仅保留有限 `sharpe` 进 `sharpes`；`:512` 构造 `TrialsContext`；`:513-515` `refresh_results(trials_context=ctx)`；`core/trials.py:86-98` `snapshot_returns` 唯一日期 `keep="last"` + `pct_change().dropna()`；P05 实测真实引擎 `pv_len=41`、交易日 40、`trades_df` 8 列 | **U-P064c-3/11**：sidecar 可在 `_run_search` 循环内无新计算接入（复用 `returns`）；长度与日期对齐以 `snapshot_returns` 为准（非原始 `pv` 行数；末交易日重复快照被 `keep="last"` 合并、首期 NaN 被 dropna）；失败/无效 trial 需与有效 trial 区分，不能补零 |
| **trial 离散度口径** | `core/trial_ledger.py:127-134` `compute_trial_stats` 返回 `(mean, std_ddof0)`；`batch_backtest/engine.py:497-498` 调它生成 `TrialsContext.trial_sharpe_ratio_std` | **U-P064c-4**：任何 `N_eff` 敏感性数值/测试必须用同一 `std(ddof=0)` 与 `trial_sharpe_ratio_mean=0.0` 口径，否则与仓内 DSR 不可比（Q1 已按此口径） |
| **ledger 旧格式锁定** | `core/trial_ledger.py:36-55` `_OPTIONAL_RECORD_KEYS` 6/`_CSV_FIELDS` 9；`:137-195` `SearchOptions` 7 字段、`TrialRecord` 12+6 可选；`:230-290` `finalize` summary 9 键、tmp+replace 原子写；F-15 无 returns 字段/文件 | **U-P064c-3**：sidecar 文件或 `SearchOptions` 可选字段默认关闭，保持 legacy JSONL 12 键/CSV 9 列/summary 9 键；新增文件不应破坏测试对目录内容的假设 |
| **P-064b 输出无收益序列** | `core/nested_walk_forward.py`：`FoldEvidence` 8 字段、`NestedReport.to_dict()` 9 键（P05 实测无收益键）；`FoldEvaluation.pv` 为切片段、`BacktestFoldEvaluator._cache` 私有；`tests/test_p064b_nested_walk_forward.py` 16 例 + `test_p064b_release_gate.py` 4 例 | **U-P064c-6/11**：M5 不依赖 `NestedReport` 反推收益；M4 若需嵌套逐折收益需新出口/自定义 evaluator；不改 P-064b 输出契约 |
| **M6 无消费方** | `core/selection.py:153-160` `HypothesisSpec.max_rounds != 1` 抛 `HypothesisError`（文案指向 P-064c M6）；P04 实测；`batch_backtest/engine.py` 固定网格全枚举、`search.resume` `NotImplementedError`（`:352-353`） | **U-P064c-7**：维持延后；任何 `HypothesisSpec` 改动会触及 P-064a 测试并需版本化，不应夹带 |
| **M8 无审核字段** | `core/registry.py` `PluginEntry` 字段 name/description/factory/config_schema/metadata(dict)/category；`core/strategy.py` `StrategyMeta` 4 字段（strategy_id/version/param_schema/code_hash）；`core/trial_ledger.py:137-195` `SearchProvenance` 5 字段（P-064a M3） | **U-P064c-8**：B-6a 文档/流程可直接落地；B-6b 改 registry/StrategyMeta 需过 ADR-0010 三问与契约测试；B-6c sidecar 是加法选项 |
| **声明/水印只覆盖 DSR** | `core/validation.py:18-43`、`54-112`、`115-145`：`multiple_testing` 6 键、`KNOWN_LIMITATIONS` 5 条、`out_of_sample.used_in_this_run=False`、水印 4 键；`core/engine_v2.py:2521-2533` 接线 | **U-P064c-9**：默认不动；若公开 `n_eff`/M5 结论，需 B-7b 加法式并同步 L5/L6 测试；不能静默改能力常量或默认 `corrected` |
| **跨层边界与 agents 分配器** | `pyproject.toml` `[tool.importlinter]` `root_packages=["core","live","strategies","services"]`（**未列 `agents`**）；C2 仅禁 `core → ["live","services","strategies"]`；`core/` 无任何 `agents` import（`core/lifecycle.py:496` docstring「不 import agents」）；`agents/strategy_allocator.py` 745-859 `StrategyAllocationManager.update(strategy_returns, date=None, adapt_meta=True)`；`:567` Thompson 用全局 `np.random.normal`（P03 注记） | **U-P064c-5/6**：不能把「C2 未列 agents」当作允许 `core→agents`；建议 core 定义纯协议/结果类型，`agents/` 或调用层写适配器；若 core 内置参考分配器须自写确定性纯函数（无全局 RNG）；Thompson 不可复现需注入 rng 或排除在本批默认路径外 |
| **路线③输入缺口** | `batch_backtest/engine.py` `_run_search` 仅保留每 trial `returns`（L440）与 `sharpe`（L444-449），无 benchmark 收益/损失流；`core/oos.py:171-182` `run_engine_with_trades` 返回 `(pv, trades_df)` 单次结果，无基准序列；S18 明确 SPA/StepM 需 benchmark+models 损失流 | **U-P064c-5/6**：M5 路线③若立项，输入契约必须新增 benchmark 损失流（来源/对齐/缺失处理），不能假定 M4 sidecar 单靠 trial 收益即可；路线① MCS 不需 benchmark（`T×k` 损失矩阵即可） |

---

## 4. 新数值证据（Q1-Q3，仓外 `%TEMP%\p064c_supplement\`）

> 探针脚本：`C:\Users\Peng\AppData\Local\Temp\p064c_supplement\probe_p064c_supplement.py`；输出：`probe_out.txt`（同目录）。运行命令：`$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -B "$env:TEMP\p064c_supplement\probe_p064c_supplement.py"`（exit 0）。**仓内零写入**；探针只读导入 `core.trials` / `core.trial_ledger.compute_trial_stats`。环境：Python 3.12.11 / numpy 2.4.6 / pandas 3.0.3 / scikit-learn 1.9.0 / scipy 1.17.1。

### Q1 — `N_eff` 估计器离散度与 DSR 敏感性（合成相关收益矩阵）

**场景 A（分块相关）**：`K=60`（3 块 × 20），`T=250`，`rng=default_rng(20261216)`；日收益 `0.0002 + 0.4·f_common + 0.7·f_group + 0.5·idio`，各因子/噪声为 `N(0, 0.01²)`；相关矩阵非对角均值 `0.3366`（min `0.0215`，max `0.7943`）；特征值 top-6 `[20.9113, 12.2495, 11.0158, 0.5763, 0.5700, 0.5284]`（sum 60）。

| 估计器 | 口径（探针实现，详见脚本） | N_eff | 备注 |
|---|---|---|---|
| 名义 N | `n_trials`（现状 `evaluate_trials` 输入） | **60.0000** | 把 3 块内高度相关（组内 ~0.7+）全当独立 |
| 谱参与率 PR | `(Σλ)²/Σλ²`（有效秩/参与率；**非** Li-Ji 公式） | **5.0411** | 谱结构对 4 个大特征值极敏感 |
| Li & Ji Meff | `Σ f(|λ_i|)`，`f(x)=I(x≥1)+(x−floor x)`（S30） | **20.0000** | genomics/Šidák 口径，非 DSR 校准 |
| 平均相关折减 | `K/(1+(K−1)ρ̄)`（**仅量级对照；未验证 T4 线索，不作 T1 依据**） | **2.8761** | 与 PR/ONC 接近，与 Li-Ji/名义 N 差异大 |
| ONC 风格聚类（基聚类） | 按 S20 文档描述自实现：`d_ij=sqrt(0.5(1-ρ))`、行向量 + `KMeans(n_init=1)`、`q=E[S]/sqrt(V[S])`、`k=2..K−1`、`repeat=2`；**无高层再聚类**，仅探针演示 | **k=3**（seed 0 / 42 / 20261216 均为 3；q=50.6711；mean_sil=0.7112） | 耗时：首次 **7.122s** / 复跑 **11.161s**（3 seeds×repeat=2×k=2..59，约 2.4-3.7s/seed；机器波动） |

**场景 B（单一共同因子/近同质）**：`K=20`，`T=250`，`0.0001 + 0.8·f_common + 0.4·idio`；特征值 top-4 `[16.0570, 0.3357, 0.2970, 0.2949]`。
- PR **1.5461**、Li & Ji **5.0000**、avg_corr **1.2457**、ONC 风格 **k=2（3 seeds 均 2）**，但 q 随 seed 变（1.3222 / 1.0389 / 1.1597；mean_sil 0.0245 / 0.0212 / 0.0194）——弱结构下聚类分数与簇数对 seed 敏感，且 ONC 算法从 k=2 起步**不会返回 1 簇**（与 S20 注意事项一致）。

**DSR 敏感性（同一 best 收益序列，仅改 `n_trials`/`n_eff` 输入；场景 A）**：trial Sharpe（`per_period_sharpe(..., risk_free_rate_per_period=0.03/252)`）`n=60`、mean `0.029393`、**std(ddof=0)** `0.053875`（与 `compute_trial_stats` 一致）、best `0.129903`、`PSR(bench=0)=0.980605`；调用仓内 `expected_max_sharpe_ratio(N_eff, std, 0.0)` 与 `deflated_sharpe_ratio(best, n_trials=N_eff, trial_sharpe_ratio_std=std, risk_free_rate=0.03/252)`：

| 输入口径 | N_eff | sr0 | DSR |
|---|---:|---:|---:|
| 名义 K（现状） | 60.0000 | 0.12635595 | **0.52249904** |
| Li & Ji Meff | 20.0000 | 0.10240136 | **0.66911803** |
| 谱参与率 PR | 5.0411 | 0.06451827 | **0.85085233** |
| 平均相关折减（对照） | 2.8761 | 0.04425579 | **0.91346682** |
| ONC 风格（seed 0/42/20261216） | 3.0000 | 0.04594516 | **0.90915073** |
| 参考：N=2 | 2.0000 | 0.02800201 | 0.94748798 |
| 参考：N=10 | 10.0000 | 0.08483208 | 0.76330015 |

**结论（Q1）**：同一收益、同一 `std` 下，仅切换 `N_eff` 口径，DSR 从 **0.5225** 变到 **0.9135**（幅度 0.39），与 S21 的 0.995/0.390/0.072 同向。因此 U-P064c-4 不能把某个估计器暗设为唯一默认值；至少应（i）以调用方显式 `n_eff` 为最小契约；（ii）估计器可插拔并强制记录方法/参数/seed；（iii）在结果/报告中披露估计器敏感性（多估计器并列或至少说明范围）；（iv）边界输入（常数序列、负相关、零方差、样本不足、秩亏、长度不齐）fail-loud 或显式返回无效，不得静默回退 `n_trials`。**披露**：Q1 为合成夹具；ONC 为按文档自写的基聚类简化版（无高层再聚类、`repeat=2`，非 OpenQuant 源码）；q 为选择分非显著性；avg_corr 仅为量级对照（未验证 T4 来源）；运行耗时受机器负载影响。

### Q2 — 逐 trial 收益序列存储格式/预算

合成 float64 收益矩阵（高熵随机数，压缩率上限有限）；标签数组使用**显式定长 Unicode**（`dtype="U10"`）；读取验证 `np.load(..., allow_pickle=False)`：

| 形状（K×T） | 格式 | 文件大小 | 写耗时 | 读耗时 / 备注 |
|---|---|---:|---:|---|
| 100×250（raw 195.3 KiB） | **npz_compressed** | **188.7 KiB** | 0.0103s | 0.0141s，`ok=True`（`allow_pickle=False`） |
| 100×250 | npz_raw | 209.7 KiB | 0.0017s | 未压缩 |
| 100×250 | csv_wide | 532.0 KiB | 0.0367s | 0.1555s，`ok=True`（约为 npz 的 2.8×） |
| 100×250 | jsonl（每 trial 一行数组） | 901.5 KiB | 0.0157s | 约为 npz 的 4.8× |
| 100×250 | parquet（**仅本地**） | 280.8 KiB | 0.9533s | 依赖 pyarrow（非核心依赖，见 Q3） |
| 1000×500（raw 3906.2 KiB） | **npz_compressed** | **3745.5 KiB** | 0.1676s | 0.0302s，`ok=True` |
| 1000×500 | npz_raw | 3965.6 KiB | 0.0049s | — |
| 1000×500 | csv_wide | 10577.5 KiB | 0.4999s | 0.1025s（约为 npz 的 2.8×） |

**关键读数/注意**：
- 高熵 float64 下 `compressed` 只比 raw 小约 5%（1000×500：3745.5 vs 3965.6 KiB），但相对 CSV 仍约 **0.35×**；npz 读取 0.03s，可接受。线性外推 5000 trials×500 日约 **18 MiB** 量级（外推，非实测）。
- **dtype 陷阱（实测）**：`np.array(list_of_str)` / `pd.DatetimeIndex.strftime()` 直接转 `np.array` 会得到 `dtype=object`，`np.load(..., allow_pickle=False)` 读取时抛 `ValueError: Object arrays cannot be loaded when allow_pickle=False` → schema 必须显式 `dtype="U..."`/`datetime64[D]`/int，并在测试中用 `allow_pickle=False` 验证。
- `parquet` 写入 0.95s（100×250）且依赖非核心 → 不建议进入核心方案。

### Q3 — 环境/依赖核验

| 检查 | 读数 | 含义 |
|---|---|---|
| `find_spec("arch")` | **False** | 仓内无 `arch`（S18 仅作外部对照，不可当已装依赖） |
| `find_spec("pyarrow")` | **True**（`pyarrow 26.0.1`） | 本地存在，但 `pandas 3.0.3` 仅在 extras `pyarrow/parquet/feather/all` 要求；实际由 `streamlit 1.67.0`（`project.optional-dependencies.web`）无条件 `pyarrow!=25.0.0,<27,>=12.0.0` 传递引入；`uv.lock:2196` 存在包条目、`:3170` 在 streamlit 依赖块 |
| `find_spec("fastparquet")` | **False** | pandas parquet 另一 engine 不存在 |
| 版本 | Python 3.12.11 / numpy 2.4.6 / pandas 3.0.3 / scikit-learn 1.9.0 / scipy 1.17.1 | 零新依赖下 numpy/scipy/sklearn 可支撑 sidecar 与估计器 |

**结论（Q2/Q3）**：核心可移植方案选 **npz（compressed）+ 显式 dtype + `allow_pickle=False`**；parquet 仅在额外依赖裁决允许时才考虑；JSONL/CSV 体积大但可作为人类可读导出（非唯一存储）。

---

## 5. U-P064c-1..11 逐项建议（Step 3 DESIGN 输入）

1. **U-P064c-1（范围/拆批）**：**维持 B-8b**。建议 DESIGN 明确三块边界：① M4 = 收益 sidecar（opt-in）+ 显式 `n_eff` 接口 + 可插拔估计器（默认不选唯一等式）+ 新独立纯函数接 DSR；② M5 = 路线②接口化优先，路线①/③只预留接口/类型，路线③仅「必须单冠军」时实施；③ M6 延后（仅登记触发条件/预留）；④ M8 = 文档/流程模板 + 现有 provenance（SR 26-2 术语作为流程锚点）。**拒绝**：M4+M5+M6+M8 全量一批（B-8a，契约锁/新统计件风险集中）；仅 M4 或仅 M5（B-8c，留下另一半缺口）。
2. **U-P064c-2（M4→DSR 接口）**：首选**新独立纯函数**（如 `core/trials.py` 加法函数，显式 `n_eff`/`n_trials_effective` 参数，复用 `deflated_sharpe_ratio` 或调 `expected_max_sharpe_ratio` + `probabilistic_sharpe_ratio`）；`TrialsContext` 6 标量、`evaluate_trials`、`TrialsResult` 7 字段、`TRIALS_METHOD` 9 键、`additional_info["trials"]` 7 键**不动**。若产品要求从 `evaluate_trials` 直接消费 `n_eff`：只能加**末尾关键字默认 `None`**，默认路径逐位不变，并在 DESIGN 明示同步 `TRIALS_METHOD`/声明/L1 测试；**拒绝**改 `TrialsContext.n_trials` 语义或无默认字段（会破坏旧位置调用/数值）。注意新函数应接受 `float n_eff >= 1`（Q1 实测 `expected_max_sharpe_ratio` 接受浮点）或统一取整规则，需在 Step 3 定类型与校验（`n_eff ≤ n_valid_trials`、非有限/NaN/≤0 fail-loud）。
3. **U-P064c-3（收益序列落盘）**：推荐 **opt-in sidecar `returns.npz`（compressed）** 或每 search 一个 npz（键如 `returns` 2D float64、`param_ids` U 定长、`dates` U/整数日、`schema_version`/`search_id` 字符串；不含 object dtype），`SearchOptions` 可选字段默认关闭/None；也可退而求其次 CSV（可读但体积 2.8×）。**拒绝 parquet**（核心依赖未声明 pyarrow/fastparquet；Q2/Q3）。口径红线：来源统一 `snapshot_returns`（唯一日期 `keep="last"`、`pct_change().dropna()`，首期无收益）；**只存有效 trial**，失败/invalid 仍由 ledger 记录状态，**不得补零/插值**；若 trial 日期不一致→ fail-loud 或按 trial 存变长（含各自 dates），不得静默截断/对齐；复权/频率沿用回测快照口径并在 schema 记 `frequency`/`price_adjustment`/`length` 元数据；预算披露（Q2：1000×500 ~3.7MiB；5000×500 ~18MiB 外推）；旧 JSONL 12 键 / CSV 9 列 / summary 9 键 / legacy 行锁不动。
4. **U-P064c-4（`N_eff` 口径与边界）**：最小接口 = 调用方显式 `n_eff`（`1 ≤ n_eff ≤ n_valid_trials`，非法值 fail-loud，不静默回退 `n_trials`/不 clamp 到 1 除非显式规则）；内置估计器作为**可插拔 opt-in**：Li & Ji 特征值 `Meff`（S30，需披露 genomics/Šidák 来源）、谱参与率 `(Σλ)²/Σλ²`、ONC 风格聚类（S20：seed、`repeat`、无结构 ≥2 簇、负相关/PSD 注意事项；Q1 显示 K=60 下 ~2.4-3.7s/seed）。估计器结果必须记录 `method`、关键参数（`repeat`/`seed`/窗口等）并支持多估计器敏感性并列；`n_eff` 仅基于有效且有对齐收益的 trial 计算（不能用 `n_attempts`），常数/零方差 trial 处理与缺样本规则需在 DESIGN 写明；**拒绝**把任一估计器（Li-Ji/PR/ONC/avg_corr）作为未披露的默认值，亦不得把聚类 partition 宣称为结构证据。若 Step 3 需要一个“默认”估计器以简化调用，建议要求结果字段必须回填方法+参数+敏感范围，且测试覆盖边界/确定性（固定 seed 可复算）。
5. **U-P064c-5（M5 路线）**：**路线②优先但重画复用面**：`core` 定义纯协议/结果类型/可选最小确定性参考实现（无全局 RNG）；`agents/strategy_allocator.py` 只作为调用层/适配器复用（现有 hedge/ftrl/ucb 确定性，thompson 用全局 `np.random` 不可复现，接线需注入 rng 或排除出默认路径）；**禁止 `core` 反向 import `agents`**（C2 未覆盖 agents 是盲区，不是许可；`core/lifecycle.py:496` 约定）。**路线①（MCS）**：本批只预留接口/类型；若后续实施，可自研平稳 block bootstrap（参考 S18 默认 `reps=1000`、`block_size=sqrt(T)`、stationary bootstrap；S19 R 包设计），但明确成本与不在零依赖核心直接调用 `arch`。**路线③（SPA/StepM/winner's curse）**：仅「必须交付单一冠军」时立项（S17 post-selection 保守代价已在 §7 B-3c 登记），并须新增 benchmark 损失流（当前 `_run_search` 无）；本批不实现。**拒绝**：本批直接引入 `arch`/R 依赖；把 `StrategyAllocationManager` 直接塞进 `core` 或让 `core` 依赖 `agents`。
6. **U-P064c-6（M5 输入/输出契约）**：新独立模块/纯函数 + frozen 结果类型；输入 `T×K` 收益或损失矩阵 + `param_ids` + `dates`（+ 可选 benchmark 列/流给路线③；缺失/非对齐/非有限 fail-loud，不静默填充）；输出按路线：① MCS 存活集 + 被剔除集 + p-values/参数（size/reps/block_size/seed/bootstrap）；② 权重时间序列/最新权重 + 分配器名与参数/报告（记录是否确定性/seed）；③ 校正 verdict + 方法/参数。全部结果携带 `method`, `alpha`/`size`, `n_eff`（若用）, 参数与 `schema_version`，并与 M4 sidecar 共享读取函数（不重复解析/不反向依赖 ledger 内部）。不改 `NestedReport`/`ReleaseGate`；新测试独立文件、低规模夹具。报告/门禁如何消费（是否进 release gate）留 Step 3 用户裁决，默认不自动改既有 gate。
7. **U-P064c-7（M6 时机/形态）**：**维持延后 B-5a**：本仓固定网格无自适应/可选停止，`max_rounds=1` 明确拒绝多轮；外部 Python 实现仅 `confseq` 0.0.11（alpha、C++14+Boost、自述不稳定），成熟实现为 R `onlineFDR` 2.22.0 / `safestats` 0.8.9。DESIGN 仅登记触发条件（引入自适应候选生成/多轮续投/连续监控时）与接口预留（e-value/e-process/online FDR 原语、alpha 预算语义）；**本批不改 `HypothesisSpec`**。若未来纳入，先 B-5b 纯原语（带显式 alpha 预算），再评估 B-5c 改 `max_rounds` 并同步 P-064a 测试/版本化；**拒绝**本批硬引入自适应循环或 R/Python 外部包。
8. **U-P064c-8（M8 范围）**：**维持 B-6a**（文档/流程 + 现有 `SearchProvenance` 5 字段）；把 SR 26-2（2026-04-17，取代 SR 11-7/SR 21-8）的「effective challenge（具备专业与独立性）」「验证评估可靠性与局限」「审查 rigor/effectiveness 而非组织结构」「持续监控与局限披露」写入 DESIGN/流程模板/报告披露清单（可作为生产流程建议，不假称本仓已合规）；参照 S23 的 alias/tag/annotation 与 S24 的 model card JSON schema 设计文档模板字段（提议者/评估者/审查者角色、审查状态、局限/适用范围），**不改** `core/registry.py` `PluginEntry` 或 `StrategyMeta`；若后续需要机检（如 CI 校验 review_status/provenance），再以 B-6c 新增独立审计 sidecar/记录（不动旧契约，过 ADR-0010 三问）；**拒绝**本批改 registry/策略注册契约或引入 MLflow/TF 依赖。
9. **U-P064c-9（声明/水印联动）**：默认 **B-7a** 不改 `core/validation.py`/水印/L5/L6；若 Step 3 决定 M4 对外结果携带 `n_eff`/估计方法或 M5 公开结论改变 `multiple_testing` 语义，则走 **B-7b 加法式**（旧默认形态不变：无 `n_eff` 时键集/值/`corrected=False` 语义逐位不变；新增字段仅在显式提供时出现或默认 None），同步 `tests/test_u_p051b_8_trials_multiple_testing.py`（T-15/精确集合）、`test_validation_declaration.py`、`test_a13_research_watermark.py`，不重录 golden；**禁止**悄悄修改能力常量 `MULTIPLE_TESTING_SUPPORTED` / 水印 reason 键名 / 默认 `corrected`。
10. **U-P064c-10（依赖/性能/测试门禁）**：确认零新依赖方案：numpy/scipy/sklearn 已在核心依赖；`arch`/`fastparquet` 不存在、`pyarrow` 仅 streamlit 可选组传递（不可依赖）。成本表：sidecar 见 Q2（1000×500 3.7MiB / 0.17s 写）；ONC 风格见 Q1（K=60 repeat=2 ~2.4-3.7s/seed；K 上百/上千按 S20 提示不可行，须限规模/采样/披露）；MCS/SPA/StepM 本批不实现（`arch` 默认 reps=1000、block_size=sqrt(T) 成本参考），路线②分配器成本低（P03 毫秒级）。新测试放新文件（不塞进旧 L1/L5/L6/L7 文件），复用合成夹具并控制规模；基线门禁目标不变：collect 2014（+新测试数）/ mypy 176·0 / black 380 / golden 25 / 全量沿用终态；DESIGN 披露资源取舍不承诺优化。
11. **U-P064c-11（与 P-064a/b 接线）**：不改 `NestedReport`/`FoldEvidence`/`ReleaseGate`/`ConfirmationLedger`/`HypothesisSpec`；M4 sidecar 从 `_run_search` `returns = snapshot_returns(...)`（`batch_backtest/engine.py:440`）opt-in 产出，不重算引擎；M5 通过共享 sidecar 读取或调用方直接传矩阵，若需嵌套逐折收益走自定义 evaluator/新出口（不改 P-064b 缓存/报告）；U-P064a-1/O-P064a-3/O-P064b-1..5 继续留观察，P-064c 不夹带修复。

---

## 6. 决策矩阵汇总

| 裁决 | 推荐 | 备选 | 不推荐 |
|---|---|---|---|
| U-P064c-1 范围 | **B-8b：M4+M5 核心、M6 延后、M8 流程** | B-8c：仅 M4（先拿收益+接口） | B-8a：四项全量一批 |
| U-P064c-2 DSR 接口 | **独立新纯函数（显式 `n_eff`）；旧接口零改动** | `evaluate_trials` 可选关键字默认 None（须同步 L1 精确集合锁） | 直接改 `n_trials` 语义/无默认字段 |
| U-P064c-3 存储 | **opt-in sidecar `.npz` compressed + 显式 dtype + `allow_pickle=False`** | CSV wide（可读，体积 2.8×） | parquet（pyarrow 非核心依赖）；改旧 JSONL/CSV/summary 键集 |
| U-P064c-4 `N_eff` | **显式 `n_eff`（fail-loud）为最小接口 + 可插拔估计器（Li-Ji/PR/ONC-style）且强制记录+敏感性披露** | 只允许调用方显式输入（不做内置估计器） | 暗设单一默认估计器 / 静默回退 `n_trials` / clamp 越界 |
| U-P064c-5 M5 路线 | **路线②适配复用（core 协议 + agents/调用层适配，注入 rng/避 Thompson）+ ①/③ 仅接口预留** | 仅接口/文档（不做路线②）；后续依赖裁决再上 `arch` | 本批引入 `arch`/R；core 反向 import agents；本批实现路线③ |
| U-P064c-6 M5 契约 | **新独立纯函数/结果类型；输入 T×K 矩阵；不改 NestedReport/ReleaseGate** | 仅返回权重/存活集，不接报告 | 原地扩 `NestedReport`/`ReleaseGate` 旧字段 |
| U-P064c-7 M6 | **延后 B-5a（登记触发条件/接口预留）** | B-5b 纯原语（无消费方，易空转） | B-5c 本批改多轮/引入 R/alpha 包 |
| U-P064c-8 M8 | **B-6a 文档/流程 + 现有 provenance（SR 26-2 术语）** | B-6c 审计 sidecar（可机检需求出现时） | B-6b 本批改 registry/StrategyMeta；引入 MLflow/TF 依赖 |
| U-P064c-9 声明/水印 | **B-7a 默认不动** | B-7b 加法式（公开 `n_eff`/method 时）+ 同步 L5/L6 | 改能力常量/水印语义/默认 corrected/重录 golden |
| U-P064c-10 依赖/性能 | **零新依赖；Q2/Q1 成本披露；新测试独立低规模** | 引入可选 `arch` 依赖（另立裁决） | 依赖未声明 pyarrow/sidecar parquet |
| U-P064c-11 接线 | **不改 P-064a/b 旧契约；sidecar 从 `_run_search` 现有 `returns` opt-in 产出；旧观察项留观察** | 自定义 evaluator 取逐折收益（如需） | 改 `NestedReport`/`ConfirmationLedger`/`HypothesisSpec` 语义 |

---

## 7. 对 Step 1-2 结论的修订登记

| ID | 修订 | 依据 |
|---|---|---|
| **F-R3-U3-1** | Step 1 U-P064c-3「零新依赖（numpy/csv/npz 等）」细化为：**npz compressed + 显式 dtype + `allow_pickle=False` 首选**；明确排除 parquet（核心依赖无 pyarrow/fastparquet；本地 pyarrow 仅 streamlit 可选组传递）；补充 dtype=object 读取报错实测 | S28/S29、Q2、Q3、`pyproject.toml:27-48`、`uv.lock:2196/3170` |
| **F-R3-U4-1** | U-P064c-4 从「先显式 `n_eff` + 可插拔估计器（参与率/聚类之一待设计）」细化为：**显式 `n_eff` 为最小 fail-loud 契约；内置估计器 Li-Ji/PR/ONC 风格均 opt-in 且必须记录方法/参数/seed + 敏感性披露；禁止暗默认/静默回退** | S20/S21/S30、Q1 |
| **F-R3-U5-1** | U-P064c-5「优先评估路线②复用 `agents/strategy_allocator.py`」细化为：**core 纯协议/结果类型 + agents/调用层适配；core 不反向 import agents（C2 未列 agents 是盲区）；Thompson 全局 RNG 需注入/排除**；路线①/③仅接口预留（`arch`/R MCS 不可零依赖，SPA/StepM 缺 benchmark 流） | S18/S19、§3、F-21/F-22 |
| **F-R3-U7-1** | U-P064c-7 维持延后，补充外部生态支撑：Python `confseq` alpha/C++、成熟实现 R `onlineFDR`/`safestats` 非核心；固定网格无消费方 | S25/S26/S27、P04 |
| **F-R3-U8-1** | U-P064c-8 流程锚点更新为 **SR 26-2（取代 SR 11-7/SR 21-8）**；补充 MLflow registry/TF Model Card Toolkit 字段参照；维持 B-6a 不改 registry/StrategyMeta | S22/S23/S24、§3 |
| **F-R3-U9-1** | U-P064c-9 明确：默认 B-7a；若公开 `n_eff`/method 或 M5 新结论 → B-7b 加法式并同步 L5/L6；能力常量/默认 corrected/golden 不变 | §3、P06、F-14/F-25 |
| **O-U-1** | `n_eff` 类型/取整语义（float 还是 int？`<1`/NaN/Inf/超界 fail 规则）需 Step 3 明确 | Q1（`expected_max_sharpe_ratio` 接受浮点） |
| **O-U-2** | 收益 sidecar 对齐语义：仅有效 trial、不补零；长度不一致 fail-loud 还是变长存储；`snapshot_returns` 首期 dropna 与末重复快照的键/长度须写入 schema | §3、P05、Q2 |
| **O-U-3** | 路线③ SPA/StepM 需要 benchmark 损失流，当前 `_run_search` 不产出；若未来启用须新增输入契约 | S18、§3 |
| **O-U-4** | 任何 `N_eff` 敏感性/测试须用 `compute_trial_stats` 的 `std(ddof=0)` 与 `trial_sharpe_ratio_mean=0.0`，否则与仓内 DSR 口径不可比 | `core/trial_ledger.py:127-134`、Q1 |
| **O-U-5** | ONC 风格聚类成本/seed 依赖（K=60 repeat=2 约 2.4-3.7s/seed；弱结构 q 随 seed 变、簇数下限 2）须在 DESIGN 参数化并披露（窗口/表示/seed 敏感性） | S20、Q1 |
| **O-U-6** | `pyarrow` 本地存在仅因可选 `web` 组 `streamlit`；核心依赖与仅装核心依赖环境不可假定 parquet 可用 | Q3、`pyproject.toml:53-75`、`uv.lock` |

---

## 8. F4 外部引用验证表（补充调研 S18-S30）

| 引用 | ID | 验证方式 | 状态 | 命中 / 差异 |
|---|---|---|---|---|
| Sheppard `arch` 9.0.0（PyPI + readthedocs multiple-comparison） | S18 | WebFetch PyPI 页 + readthedocs 参考页 | **已验证（T1）**；版本差异披露 | PyPI 9.0.0、Released Nov 12 2026、NCSA、Python >=3.10、Python 3.10-3.15 支持；文档 latest 页标 7.2.0 / devel 9.0.1（与 PyPI 不一致，§9 登记）；API SPA/RealityCheck/StepM/MCS 及默认参数按参考页正文 |
| Catania `MCS` CRAN 0.2.1 + Bernardi & Catania arXiv | S19 | WebFetch CRAN canonical `package/MCS` + `index.html` + arXiv abs | **已验证（T1）**；CRAN 页差异披露 | canonical：0.2.1、Published 2026-10-19、GPL-2、Author/Maintainer Leopoldo Catania、DOI 10.32614/CRAN.package.MCS；`index.html` 残留 0.2.0/2026-03-19（按 canonical 取 0.2.1 并披露）；arXiv:1410.8504v1 submitted 2014-10-30，作者 Mauro Bernardi & Leopoldo Catania，20 pages |
| OpenQuant `onc` 官方文档 | S20 | WebFetch 官方页 | **已验证（T1；页面自述未人工审阅）** | 算法/API/注意事项与页面对照一致；页面明确「Authored: Written against the code; not yet reviewed by a human.」 |
| Khanna ACM 2026（AI in Finance） | S21 | Crossref DOI `10.1145/3858063.3858869` | **已验证（T1；摘要/片段级）** | 题名/DOI/pp.339-347/2026-11-13 命中；经验数字来自摘要/检索片段（未通读全文，未复现其数据，已披露） |
| Fed/OCC/FDIC SR 26-2 | S22 | WebFetch 官方页 + 附件 PDF 文本摘录 | **已验证（T1）** | 发布 2026-04-17；supersedes SR 11-7（2011-04-04）/SR 21-8（2021-04-09）；引文按 PDF 文本核对（「effective challenge」段、「Model validation evaluates… reliability and its limitations」段、「quality of validation… rigor and effectiveness of the review rather than on organizational structure」段、「Even with sound… communicating limitations…」段） |
| MLflow Model Registry 文档 | S23 | WebFetch 官方文档 | **已验证（T1；文档级）** | 概念（store/lineage/version/alias/tag/annotation；`pre_deploy_checks: "PASSED"` 示例）命中；文档 latest 未钉版本号（已披露） |
| TensorFlow Model Card Toolkit guide | S24 | WebFetch 官方指南 | **已验证（T1；文档级）** | 页面 Last updated 2023-10-03 UTC；`model_card.schema.json`/Python API/ML Metadata/HTML 输出 |
| Bioconductor `onlineFDR` 2.22.0 | S25 | WebFetch Bioconductor Release 3.24 页 | **已验证（T1）** | Version 2.22.0、License GPL-3、DOI 10.18129/B9.bioc.onlineFDR、Release 3.24、作者 Robertson/Liou/Ramdas/Karp 等；算法清单来自文档/摘要级 |
| PyPI `confseq` 0.0.11 | S26 | WebFetch PyPI 页 | **已验证（T1）** | Released Jan 26 2023、MIT、Author Steve Howard、3-Alpha 分类、自述 early-stage/not stable、C++14+Boost 要求、pybind11/R 接口 |
| CRAN `safestats` 0.8.9 | S27 | WebFetch CRAN 包页 | **已验证（T1）** | Version 0.8.9、Published 2026-10-05、License LGPL (≥3)、Depends R (≥4.5)、DOI 10.32614/CRAN.package.safestats；anytime-valid/optional stopping+continuation 自述命中 |
| NumPy `savez_compressed` 文档 | S28 | WebFetch 官方文档 + Q2 实测 | **已验证（T1；文档级 + 实测）** | 压缩 npz/多数组关键字保存/load 行为与实测一致；dtype=object 在 `allow_pickle=False` 下报错（Q2 实测） |
| pandas `to_parquet` 文档 | S29 | WebFetch 官方文档 + Q3 依赖核验 | **已验证（T1；文档级 + 实测）** | `engine={'auto','pyarrow','fastparquet'}`、需 pyarrow/fastparquet；本仓核心依赖未声明，本地 pyarrow 26.0.1 仅 streamlit 传递（Q3） |
| Li & Ji 2005（Heredity） | S30 | WebFetch Crossref API (`query.bibliographic`) + 出版商页面片段（WebSearch） | **已验证（T1）** | Crossref：Heredity 95(3):221-227、DOI 10.1038/sj.hdy.6800717、online 2005-08-03、print 2005-09、作者 J Li / L Ji；Meff 公式 `Σ f(|λi|)` 来自出版商 PDF 片段/摘要（未通读全文） |

---

## 9. 检索通道与降级链（F3，补充轮）

- **通道**：通用 WebSearch（定位官方文档/公式/页面片段）；WebFetch 官方页面与 PDF 文本（Federal Reserve SR 26-2、arch readthedocs/PyPI、OpenQuant ONC、MLflow、TF Model Card Toolkit、Bioconductor、PyPI confseq、CRAN MCS/safestats、NumPy、pandas）；Crossref API（`query.bibliographic` 核 Li & Ji 2005；既有 Crossref DOI 核验记录沿用 ACM DOI）；本地依赖/环境运行时核验（Q3）。
- **来源层级**：**0 降级**——S18-S30 全部为 T1（出版社/官方文档/官方包页/官方 PDF）；未用 T2/T3 来源支撑结论。
- **通道回退/页面不一致（已逐项登记）**：
  1. **arch 版本页不一致**：readthedocs latest 页标 7.2.0、devel 标 9.0.1，PyPI 实际 9.0.0（2026-11-12）→ 版本/日期以 PyPI 为准，API 签名以 readthedocs 参考页正文为准，并在 §2.1/S18/F4 披露。
  2. **CRAN MCS 页面不一致**：`cran.r-project.org/web/packages/MCS/index.html` 显示 0.2.0/2026-03-19，canonical `cran.r-project.org/package=MCS` 显示 0.2.1/2026-10-19 → 采用 canonical 0.2.1 并披露 index 残留。
  3. **SR 11-7 已被取代**：原检索到的 SR 11-7 片段不再作为现行依据；改引 SR 26-2（2026-04-17）原文并注明取代关系（S22）。
  4. **OpenQuant 页面自述**：「not yet reviewed by a human」→ 仅用于工程注意事项与方法描述，不作为唯一 T1 结论；与 S3 同作者谱系不计独立。
  5. **S21 摘要/片段级**：未获取全文，经验数字仅作方向/量级证据（已在 §2.1/§4 披露，不声称复现）。
  6. **未验证线索（T4，不入结论）**：搜索线索 `dsr.marketmaker.cc/paper.pdf`（疑似题名 "How Many Backtest Winners Survive Deflation? A Controlled Study of the Deflated Sharpe Ratio and Multiple-Testing Haircuts"，提及 `N_eff^corr = K/(1+(K-1)ρ̄)`）无期刊/DOI/作者核验，且其关于「极值问题与平均相关式子功能失配」的论断未核原文 → **不引用为证据**；Q1 的 avg_corr 列仅作量级对照并明确标注非 T1。Meucci（Managing Diversification）仍仅检索线索、不使用。
- **未取项（E5）**：S18/S19 未下载源码逐行核对；S21 未获全文；S22 仅摘取与 M8 相关段落（非全文通读）；S23/S24/S28/S29/S30 为文档/元数据/片段级；S30 公式来自官方 PDF 片段及摘要转述。探针为合成夹具；未对真实仓内大网格做性能测量。

---

## 10. 状态链与下一步

- **2026-12-16**：P-064c Step 1-2 完成并放行 Step 3（原 [RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md) §11 PASS-WITH-COMMENTS，0 P1/0 P2/7 P3 全落回）。
- **2026-12-16**：**§8 关键未决项补充调研（本文）**——新增外部来源 S18-S30（13 条，全 T1，F4 13/13 核验）、K-8..K-11、Q1-Q3 仓外探针；对 U-P064c-1..11 给出修订建议（§1/§5/§6），登记 F-R3-U3-1/U4-1/U5-1/U7-1/U8-1/U9-1 与观察 O-U-1..6；回写 [RESEARCH_p064c §8.1 / §12](RESEARCH_p064c_calibration_deepening.md)、[PROGRESS §3.168](PROGRESS.md) 与 §1.4 P-064c 行；零代码/零测试改动/未提交。
- **2026-12-16**：**U-P064c-1..9 裁决落回**——逐项采纳本文 §5/§6 修订建议（B-8b / 独立新纯函数 / opt-in npz sidecar / 显式 `n_eff` + 可插拔估计器 / 路线② core 协议+调用层适配 / 新独立输入输出 / M6 延后 / M8 文档流程 / 声明水印默认不动），U-P064c-1..9 关闭；U-P064c-10/11 留 Step 3；详见 [RESEARCH_p064c §8.2](RESEARCH_p064c_calibration_deepening.md)。未做 Step 2b（裁决已落回，直接由 Step 3 承接）。
- **2026-12-16**：**Step 3 DESIGN 完成**——新增 [DESIGN_p064c_calibration_deepening.md](DESIGN_p064c_calibration_deepening.md)（D-1..D-14 / INV-1..INV-12 / 接口 18 项 / T-1..T-24 两文件 24 例 / L1..L10 / N-1..N-8 / R-1..R-8 / O-1..O-8；目标终态 collect 2038 / 全量 2037+1 skipped / mypy 178·0 / black 384 / golden 25；零代码）。**Step 4 反方复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3 全落回，DESIGN §13）→ 放行 Step 5**。
- **2026-12-16**：**Step 5 IMPL 完成**——新增 [IMPL_p064c_calibration_deepening.md](IMPL_p064c_calibration_deepening.md)（C-1..C-5 / S0-S4 / 接口 18 项签名+回退点 / T-1..T-24 / 低效排除 10 行 / DV-1..DV-5 / N-1..N-8 / 版本核验 / §11 外部复用五节；零代码）。**Step 6 实施复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3 全落回，IMPL §12）→ 放行 Step 7**。
- **2026-12-16**：**Step 7 CHECKLIST 完成**——新增 [CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)（DoR R1-R8 / C-1..C-5 / INV-1..INV-12 / T-1..T-24 / L1..L10 / T-R1..T-R10 / G1..G9 / N-1..N-8 / DOC / DV；§10-§12 待 Step 8-10 回填，零代码）。
- **2026-12-16**：**Step 8 一致性校验 PASS**——CHECKLIST §11（0 P1 / 0 P2 / 3 P3 全落回；机械校验探针 `%TEMP%\p064c_step8\` 8 节全 PASS、FAILS=0；F8-1 探针检查串修正文档零改 / F8-2 CHECKLIST 头部补 U-10/11 注记 / F8-3 DESIGN T-5 措辞统一「不跨 seed」）；**放行 Step 9 TDD 落码**（零代码）。
- **2026-12-16**：**Step 9 TDD 落码完成**——C-1..C-5 落盘（`core/calibration.py` 706 行 / `agents/calibration_adapter.py` 152 行 / `core/trial_ledger.py` +7 / `batch_backtest/engine.py` +18 / 新测试 2 文件 24 例）；S1 红（2 collection errors / exit 2）→ S3 绿 **24 passed**；门禁 collect **2038** / 全量 **2037 passed + 1 skipped** / mypy **178·0** / black **384** / lint **3 kept** / lock exit 0 / 新模块覆盖 **93%·100%** / golden **25** 零重录 / T-R **137 passed**；DV-3 ONC 夹具 seed=42 → k=2 实测锁定；DV-5 环境披露（uv 同步清理本机 numba → 恢复）。
- **2026-12-16**：**Step 10 独立审查验收完成**——独立只读子代理 ADD 四阶段 + RULE-5 定点复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**：P2-1 非日期索引静默 epoch ns / P2-2 `li_ji` 整数阶跃放大 `n_eff` 已修（`_validate_ts_index` + `_snap_eigenvalues` 1e-9），P3-1 读侧 dtype 强制 / P3-2 bool 逐元素拒绝 / P3-4 manager 原始 kwargs 落回，P3-3 结果冻结承诺撤回并文档化，P3-5 补 T-3/T-5/T-10/T-11（两项不可达防御分支如实披露），P3-6..P3-8 文档化处置；修复后复跑全门禁绿（CHECKLIST §10.1：本批 24 passed / 全量 2037+1 skipped 317.94s / T-R 137 / collect 2038 / mypy 178·0 / black 384 / lint 3 kept / lock 0 / 覆盖 94%·100% / golden 25 / 探针 OK=33·BAD=0）；终态行数 771 / 154 / 919 / 867（2026-12-17 复核补丁后）；**2026-12-17 复核补丁**：订正 P2-2 方向表述、补拒 P2-1 残余 `object` 容器数值/布尔日期索引（复核探针 `probe_rereview.py` OK=11/BAD=0；CHECKLIST §12.7）；契约回写 DESIGN §14 / IMPL §13；**后续：U-P064c-10/11 已于 2026-12-17 关闭（RESEARCH_p064c §8.3 / DESIGN §15 / CHECKLIST §12.8），已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）**。
- **下一步**：无（十步流程完结；已提交，2026-12-17 用户授权）。

---

## 11. 附：探针原始读数（可重放，`%TEMP%\p064c_supplement\probe_out.txt`）

```
========================================================================
Q3 环境/依赖核验
========================================================================
  find_spec(arch) = False
  find_spec(pyarrow) = True
  find_spec(fastparquet) = False
  pyarrow version = 26.0.1
  numpy=2.4.6 pandas=3.0.3 sklearn=1.9.0
  installed distributions whose requires mention pyarrow (incl. extras):
    altair 6.3.0: pyarrow>=11; extra == 'all'
    altair 6.3.0: pyarrow-stubs; extra == 'dev'
    narwhals 2.22.0: pyarrow-hotfix>=0.7 ; extra == 'ibis'
    narwhals 2.22.0: pyarrow>=13.0.0 ; extra == 'pyarrow'
    pandas 3.0.3: pyarrow>=13.0.0; extra == "pyarrow"
    pandas 3.0.3: pyarrow>=13.0.0; extra == "parquet"
    pandas 3.0.3: pyarrow>=13.0.0; extra == "feather"
    pandas 3.0.3: pyarrow>=13.0.0; extra == "all"
    pillow 12.2.0: pyarrow; extra == "test-arrow"
    plotly 6.8.0: pyarrow; extra == 'dev'
    plotly 6.8.0: pyarrow; extra == 'dev-optional'
    scikit-learn 1.9.0: pyarrow>=13.0.0; extra == "tests"
    streamlit 1.67.0: pyarrow!=25.0.0,<27,>=12.0.0
========================================================================
Q1 N_eff 估计器离散度 + DSR 敏感性
========================================================================
场景A: K=60 (3 块 x 20), T=250, seed=20261216
  corr offdiag: mean=0.3366 min=0.0215 max=0.7943
  eig top-6=[20.9113, 12.2495, 11.0158, 0.5763, 0.57, 0.5284] sum=60.0000
  N_nominal=60  PR=5.041051  LiJi=20.000000  avg_corr=2.876084
  ONC-style (base, repeat=2) total time=11.161s
    seed=0: k=3 q=50.6711 mean_sil=0.7112
    seed=42: k=3 q=50.6711 mean_sil=0.7112
    seed=20261216: k=3 q=50.6711 mean_sil=0.7112

场景B: K=20 单一共同因子, T=250
  eig top-4=[16.057, 0.3357, 0.297, 0.2949] sum=20.0000
  N_nominal=20  PR=1.546099  LiJi=5.000000  avg_corr=1.245726
    ONC-style seed=0: k=2 q=1.3222 mean_sil=0.0245
    ONC-style seed=42: k=2 q=1.0389 mean_sil=0.0212
    ONC-style seed=20261216: k=2 q=1.1597 mean_sil=0.0194

DSR 敏感性（场景A；同一 best 收益序列，仅改 n_trials 输入）
  trial sharpes: n=60 mean=0.029393 std(ddof=0)=0.053875 best=0.129903 psr(bench=0)=0.980605
     nominal_K: N_eff=   60.0000 sr0=0.12635595 dsr=0.52249904
            PR: N_eff=    5.0411 sr0=0.06451827 dsr=0.85085233
          LiJi: N_eff=   20.0000 sr0=0.10240136 dsr=0.66911803
      avg_corr: N_eff=    2.8761 sr0=0.04425579 dsr=0.91346682
     ONC_seed0: N_eff=    3.0000 sr0=0.04594516 dsr=0.90915073
    ONC_seed42: N_eff=    3.0000 sr0=0.04594516 dsr=0.90915073
  ONC_seed20261216: N_eff=    3.0000 sr0=0.04594516 dsr=0.90915073
        ref_N2: N_eff=    2.0000 sr0=0.02800201 dsr=0.94748798
       ref_N10: N_eff=   10.0000 sr0=0.08483208 dsr=0.76330015

========================================================================
Q2 逐 trial 收益序列落盘格式/预算
========================================================================

shape K=100, T=250 raw float64 = 195.3 KiB
  npz_compressed:      188.7 KiB  write=0.0103s read=0.0141s ok=True
  npz_raw       :      209.7 KiB  write=0.0017s
  csv_wide      :      532.0 KiB  write=0.0367s read=0.1555s ok=True
  jsonl         :      901.5 KiB  write=0.0157s
  parquet(local) :      280.8 KiB  write=0.9533s

shape K=1000, T=500 raw float64 = 3906.2 KiB
  npz_compressed:     3745.5 KiB  write=0.1676s read=0.0302s ok=True
  npz_raw       :     3965.6 KiB  write=0.0049s
  csv_wide      :    10577.5 KiB  write=0.4999s read=0.1025s ok=True
DONE
```

> 首次 Q1 探针（修 random_state 溢出前）ONC 部分已跑出同样 estimators（PR 5.041051 / LiJi 20 / avg_corr 2.876084），ONC 耗时 7.122s；上表为修正 `KMeans` 随机种子溢出后完整复跑（ONC 11.161s，耗时波动已披露）。复跑前一次因 object dtype 读取报错（`ValueError: Object arrays cannot be loaded when allow_pickle=False`）已作为 Q2 schema 证据保留（见 §4）。

---

## 12. 自检（补充调研）

- [x] 用户指令聚焦：针对 [RESEARCH_p064c §8](RESEARCH_p064c_calibration_deepening.md) 的 U-P064c-1..11 逐项给出补充证据与修订建议（§1/§5/§6），未擅自替用户裁决。
- [x] 外部资料：新增 **13 行 S18-S30（13 T1）**，含软件生态（arch/R MCS/OpenQuant/onlineFDR/confseq/safestats）、学术/经验（ACM 2026、Li & Ji 2005）、监管/行业实践（SR 26-2、MLflow、TF Model Card Toolkit）、存储（NumPy/pandas）；F1/F2 齐备，**F4 13/13 核验**（S18/S19/S21/S30 差异/深度限制已披露；S20 自述未人工审阅已披露）。
- [x] 关键结论 K-8..K-11 每条 ≥2 独立来源且 ≥1 T1（K-8：S21+S30+S20+Q1；K-9：S18+S19+S6/S4/S2/S5+§3；K-10：S25+S27+S26+E3/P04；K-11：S22+S23+S24+S14-S16）。
- [x] 结合本仓实际：§3 逐项核对核心依赖（含 pyarrow 由可选 web 组 streamlit 传递的更正）、L1/L5/L6/L7 锁、`_run_search` 已有 `snapshot_returns`、`compute_trial_stats` ddof=0、C2 未覆盖 agents、路线③缺 benchmark、registry/StrategyMeta 无审核字段；无「拍脑袋」默认。
- [x] 数值证据：Q1-Q3 仓外探针完整可重放（`%TEMP%\p064c_supplement\probe_p064c_supplement.py` / `probe_out.txt`），仓内零写入；合成夹具、ONC 简化实现、avg_corr T4、耗时波动、dtype 报错均已披露。
- [x] 零代码/零测试改动：本步仅新增本文件 + 回写 [RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)（头部/§8.1/§9/§12）+ [PROGRESS §3.168/§1.4](PROGRESS.md) + [RESEARCH_p064 §1.4/下游](RESEARCH_p064_selection_bias_mechanisms.md) 状态同步；未提交、未推送。
- [x] 未重跑全量测试/门禁（纯文档步，E5 披露；基线读数沿用 `25c4ab2`：collect 2014 / 全量 2013+1 skipped / mypy 176·0 / black 380 / lint 3 kept / golden 25）；Q1-Q3 仅作为补充探针运行。
- [x] **裁决回写（2026-12-16）**：U-P064c-1..9 采纳本文 §5 修订建议，写入 [RESEARCH_p064c §8.2](RESEARCH_p064c_calibration_deepening.md) 与 [PROGRESS §3.168](PROGRESS.md)；U-P064c-10/11 留 Step 3 DESIGN；零代码 / 未提交。
