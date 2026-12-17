# CHECKLIST — P-064c：校正深化（M4 收益 sidecar + `N_eff` + M5 路线②不取最大；M6/M8 延后或流程）（Step 7-10）

> **批次**：P-064c（P-064 三批拆分之第三批；U-1 用户裁决 2026-12-16 = B1c）
> **日期**：2026-12-16
> **状态**：**Step 7-10 完成（2026-12-16）**。Step 8 一致性校验 **PASS（0 P1 / 0 P2 / 3 P3 全落回，§11；机械校验探针 `%TEMP%\p064c_step8\` FAILS=0）**，放行 Step 9。**Step 9 TDD 落码完成**（§10）：C-1..C-5 落盘；S1 红（2 collection errors / exit 2）→ S3 绿 **24 passed**；门禁全绿：collect **2038** / 全量 **2037 passed + 1 skipped**（454.77s）/ mypy **178 files 0** / black **384 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / 新模块覆盖 **93% · 100%** / golden **25** 零重录；T-R **137 passed**（DV-5 环境事实如实披露）。**Step 10 独立审查验收完成**（§12）：独立只读子代理 ADD 四阶段审计 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**——P2-1/P2-2 与 P3-1..P3-5 落回（代码 + 测试 + DESIGN §14 / IMPL §13 契约回写），P3-6..P3-8 文档化处置；修复后复跑全门禁见 **§10.1**（落码终态 `core/calibration.py` 771 行、`agents/calibration_adapter.py` 154 行、新测试 919 / 867 行·24 例；2026-12-17 复核补丁 §12.7）。**已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）；U-P064c-10/11 已于 2026-12-17 关闭（§12.8）；收口 T3 见 §12.9**。承接 [DESIGN_p064c](DESIGN_p064c_calibration_deepening.md)（Step 4 反方复审 **PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回**，DESIGN §13）与 [IMPL_p064c](IMPL_p064c_calibration_deepening.md)（Step 6 实施复审 **PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回，放行 Step 7**，IMPL §12）。
> **上游**：[DESIGN_p064c](DESIGN_p064c_calibration_deepening.md)（§3 D-1..D-14 / §5 INV-1..INV-12 / §6 接口 18 项 / §7 T-1..T-24 / §8 L1..L10 / §9 N-1..N-8 / §10 O-1..O-8 / §13 Step 4 复审）；[IMPL_p064c](IMPL_p064c_calibration_deepening.md)（C-1..C-5 / S0-S4 / §4 接口 18 项签名+回退点 / §5 夹具表 / §7 低效 10 行 / §8 DV-1..DV-5 / §9 N-1..N-8 / §10 版本核验 / §11 外部复用五节 / §12 Step 6 复审）；[RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)（Step 1-2 + §8.2 裁决 + §8.3 关闭；**U-P064c-1..9 已裁决采纳修订建议、U-P064c-10/11 已于 2026-12-17 关闭（§12.8）**）；[RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（S18-S30 / Q1-Q3）
> **下游**：`docs/CHECKLIST_p064c` 本文件 → Step 8 一致性校验（**完成，§11**）→ Step 9 TDD 落码（**完成，§10**）→ Step 10 独立审查验收（**完成，§12；修复后复跑 §10.1**）
> **基线**：`25c4ab2`（代码与 `0097f7a` 相同；工作树 7 个文档项：`M docs/PROGRESS.md`、`M docs/RESEARCH_p064_selection_bias_mechanisms.md`、`?? docs/RESEARCH_p064c_calibration_deepening.md`、`?? docs/RESEARCH_p064c_step3_supplement.md`、`?? docs/DESIGN_p064c_calibration_deepening.md`、`?? docs/IMPL_p064c_calibration_deepening.md`、`?? docs/CHECKLIST_p064c_calibration_deepening.md`（本文件））；collect **2014**（本轮复核 5.06s）/ 全量 **2013 passed + 1 skipped** / mypy **176 files 0** / black **380 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / `-k golden` **25**（后五项沿用 P-064b 终态，纯文档步未重跑，E5 披露）。
> **目标终态（若按 IMPL 落码）**：collect **2038**（+24）；全量 **2037 passed + 1 skipped**；mypy **178 files 0**（+2 新 `.py`）；black **384 unchanged**（380+4 新 `.py`）；lint-imports **3 kept**；`uv lock --check` exit 0；本批 **24/24**（14+10）；新模块覆盖率 **≥90%**；T-R 既有回归全绿（137 例 + golden 25）；golden **25** 零重录。
> **档案位**：T1（新 `core/calibration.py` + `agents/calibration_adapter.py` + `core/trial_ledger.py` 加法 + `batch_backtest/engine.py` opt-in 接线 + 新测试 2 文件 24 例；零新依赖 / 零网络 / 零 TSP 代码复制）。

---

## 1. 就绪检查（DoR，Step 7 现场）

| # | 检查（DoR） | 读数 / 证据 | 结果 |
|---|---|---|---|
| **R1** | 上游三文档均完成复审并放行 | RESEARCH_p064c Step 1-2 **PASS-WITH-COMMENTS**（0 P1/0 P2/7 P3 全落回）+ Step 3 前置补充调研（S18-S30 / Q1-Q3）+ §8.2 裁决（U-1..9）；DESIGN_p064c Step 4 **PASS-WITH-COMMENTS**（0 P1/0 P2/4 P3 全落回，DESIGN §13）；IMPL_p064c Step 6 **PASS-WITH-COMMENTS**（0 P1/0 P2/3 P3 全落回，IMPL §12，放行 Step 7） | ✅ |
| **R2** | 基线可复现 | 基线 `25c4ab2`（代码与 `0097f7a` 相同）；2026-12-16 实测 collect **2014**（5.06s）；全量 2013+1 skipped / mypy 176·0 / black 380 / lint 3 kept / lock exit 0 / golden 25 沿用 P-064b 终态（纯文档步未重跑，E5 披露） | ✅ |
| **R3** | 基线回归面例数 | `test_u_p051b_8` **16** / `test_p051c_oos` **11** / `test_p051c_lifecycle` **29** / `test_walk_forward` **6** / `test_p062` **16** / `test_validation_declaration` **4** + `test_a13_research_watermark` **10** / `test_walk_forward_engine` **6** / `test_p064a_fixed_n_selection` **14** + `test_p064a_negative_control` **5** / `test_p064b_nested_walk_forward` **16** + `test_p064b_release_gate` **4** / `-k golden` **25**（L1-L10 合计既有回归 137 + golden 25） | ✅ |
| **R4** | 零新依赖 / 零新环境变量 / 零网络 | `pyproject.toml` / `uv.lock` / `.github/workflows/` 相对 `25c4ab2` 零 diff；所需 sklearn/scipy/numpy 均在既有核心依赖（`pyproject.toml:27-48`） | ✅ |
| **R5** | 接口签名与落点可核对 | IMPL §4 接口 **18 项**（含签名+回退点）与 DESIGN §6 逐字一致；§3 代码设计含 `core/calibration.py` / `agents/calibration_adapter.py` / `core/trial_ledger.py` / `batch_backtest/engine.py` 精确落点与行号锚点；Step 6 复审探针已核实可实现性 | ✅ |
| **R6** | 范围守卫已知且命令化 | N-1..N-8 与 DESIGN §9 语义一致（N-3 `\b` 词边界防误报），见本文件 §7（可直接执行） | ✅ |
| **R7** | 文档链齐备 | 四文档（RESEARCH_p064c / DESIGN_p064c / IMPL_p064c / 本文件）+ RESEARCH_p064_selection_bias_mechanisms（§1.4/下游）+ PROGRESS（§1.4/§3.168）互相引用；补充调研 S18-S30/Q1-Q3 与 §8.2 裁决均已链接 | ✅ |
| **R8** | RULE-1 禁预填 | 本文件 §2-§9 的「实测」列与 §10/§10.1/§11/§12 全部为待回填占位，未预填任何 Step 9/10 读数 | ✅ |

---

## 2. 实施项验收（C-1..C-5 + DOC；DoD）

| # | 验收项（DoD，源自 IMPL §1/§3） | 证据出口 | 实测 |
|---|---|---|---|
| **C-1** | `core/calibration.py` **新建**（预估 ≈430 行）：`CalibrationError`、`RETURNS_SIDECAR`、`RETURNS_SCHEMA_VERSION`、`NEFF_METHODS`、`TrialReturns`、`trial_returns_from_series`、`write_trial_returns`、`read_trial_returns`、`NeffEstimate`、`estimate_neff`（`li_ji`/`participation_ratio`/`onc` 基聚类，sklearn 仅 onc 内懒加载）、`compare_neff_estimators`、`deflated_sharpe_ratio_effective`、`NoRegretPolicy`、`NoRegretEnsembleResult`、`run_no_regret_ensemble`；依赖方向符合 INV-11（不 import agents/batch_backtest/...；仅 core.trials） | 文件存在 / AST grep import / T-1..T-11、T-15..T-18、T-21..T-24 / N-1、N-8 | ✅（见 §10） |
| **C-2** | `agents/calibration_adapter.py` **新建**（预估 ≈90 行）：`ALLOWED_ALLOCATOR_TYPES = ("hedge","ftrl","ucb","mean_variance")`；`StrategyAllocatorPolicy`（构造校验策略名/allowlist/拒绝 thompson 与未知类型/adapt_meta bool/kwargs JSON-safe；`name`/`parameters`；`update` 校验收益/日期/返回权重 simplex）；manager 仅构造一次 | 文件存在 / T-19、T-20、T-21、T-24 / N-1 | ✅（见 §10） |
| **C-3** | `core/trial_ledger.py` **加法**（+~12/−0）：`SearchOptions.persist_returns: bool = False`（末尾字段）+ `__post_init__` bool 校验；旧字段/顺序/常量/JSONL/CSV/summary/TrialLedger 方法零改 | `git diff -- core/trial_ledger.py` 限定 / T-10..T-13 / L7 / N-2、N-4 | ✅（见 §10） |
| **C-4** | `batch_backtest/engine.py` **opt-in**（+~25/−2）：import core.calibration；`_run_search` 循环前 `persisted_returns=[]`；`:444-449` 有限分支追加 `(param_id, returns.copy())` 仅当 `persist_returns`；`:497-498` 后、`n_trials==0`/`refresh_results`/`finalize` 前调用 `trial_returns_from_series` + `write_trial_returns(ledger_dir/RETURNS_SIDECAR)`；失败捕获 `(CalibrationError, OSError)` 包装 `RuntimeError("trial returns sidecar 写入失败（登记即承诺，中止）: ...")`；`n_trials==0` 不写 sidecar；默认 False 零行为 | `git diff -- batch_backtest/engine.py` 限定 / T-12、T-13、T-14 / L7 / N-2、N-4、N-5 | ✅（见 §10） |
| **C-5** | 新测试 2 文件 **24 例**：`tests/test_p064c_calibration.py` 14（T-1..T-14）+ `tests/test_p064c_ensemble.py` 10（T-15..T-24）；不参数化（循环在单测试内），夹具用 `tests/_synth_fixture.py` + `tmp_path` + 谱夹具（DCT-II 第 1..K 行）；不读仓内 `data/` | `pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q -p no:cacheprovider` / G1、G2 | ✅（见 §10） |
| **DOC** | 文档收口：CHECKLIST_p064c（本文件）/ CHANGELOG / CODE_WIKI / PROGRESS / RESEARCH 状态（DOC1..DOC5 见 §8） | diff（§8 DOC1..DOC5） | ✅（见 §10；DOC5 已提交，2026-12-17 用户授权；U-P064c-10/11 已关闭，§12.8） |

---

## 3. 不变式验收（INV-1..INV-12）

| # | 验收项（DoD，源自 DESIGN §5 / IMPL §3） | 证据出口 | 实测 |
|---|---|---|---|
| **INV-1** | 旧契约零回归：`core/trials.py`/`validation.py`/`selection.py`/`negative_control.py`/`nested_walk_forward.py`/`oos.py`/`lifecycle.py`/`engine_v2.py`/`analytics.py`/`registry.py`/`strategy.py`/`metrics.py` 零 diff；`TrialsContext` 6 标量 / `TrialsResult` 7 字段 / `TRIALS_METHOD` 9 键 / `additional_info["trials"]` 7 键 / L1-L10 既有测试零改通过 | T-R1..T-R9 / L1-L10 / N-2 / N-4、N-5 | ✅（见 §10） |
| **INV-2** | 有效试验数边界 fail-loud：`deflated_sharpe_ratio_effective` 要求 `n_trials` 非 bool int ≥1、`n_eff` 有限实数、`1 ≤ n_eff ≤ n_trials`、`std` 有限 ≥0，越界/NaN/Inf/bool 抛 `CalibrationError`，不 clamp/不回退；`estimate_neff` 输出 `1 ≤ n_eff ≤ K`、`K≥2/T≥3`、每行方差>0，非有限/零方差/未知 method/非法 repeat/seed 抛 `CalibrationError` | T-2 / T-3 / T-4 / T-6 / T-7 | ✅（见 §10） |
| **INV-3** | DSR 公式等价：`deflated_sharpe_ratio_effective(returns, n_eff=n, n_trials=n, std=s, rf=rf)` 与 `deflated_sharpe_ratio(returns, n_trials=n, trial_sharpe_ratio_std=s, risk_free_rate=rf)` 逐位相等（`n` 满足 `1≤n≤n_trials`）；短样本/常数序列返回 NaN 行为一致；不改变 `evaluate_trials` 任一分支 | T-1 / T-2 / T-23 | ✅（见 §10） |
| **INV-4** | sidecar schema 确定性：`returns.npz` 恰好五键 `schema_version/search_id/param_ids/dates/values`；`schema_version==1`；字符串显式 Unicode、日期 `datetime64[ns]` tz-naive、values float64 finite；`np.load(..., allow_pickle=False)` 可读（不依赖 pickle）；写入 tmp+replace，成功无 `.tmp` 残留，目标已存在拒绝覆盖 | T-10 / T-11 / N-7 | ✅（见 §10） |
| **INV-5** | sidecar 诚实与隔离：仅收录有效 trial（有限 Sharpe，与 `n_trials` 同集合）；失败/invalid trial 不进矩阵、不补零/不插值/不截断；有效 trial 日期索引逐位一致否则 `CalibrationError`（engine 包装 `RuntimeError`）；默认 `persist_returns=False` 不写文件/零行为；`n_trials==0` 不写 sidecar；旧 JSONL/CSV/summary 键集/列集不变 | T-8 / T-9 / T-10 / T-12 / T-13 / T-14 / L7 | ✅（见 §10） |
| **INV-6** | 估计器确定性与披露：同输入/method/参数/seed 下 `estimate_neff` 确定（ONC random_state 由 `(seed,k,r)` 公式决定）；`NeffEstimate.to_dict()` JSON-safe 且含 method/n_eff/n_trials/parameters；`compare_neff_estimators` 按传入 methods 顺序返回、不去重/不暗选；`li_ji`/`participation_ratio` 公式与 S30/谱参与率一致且 ∈[1,K] | T-3 / T-4 / T-5 / T-6 / T-7 | ✅（见 §10） |
| **INV-7** | M5 无前视与契约：对每个 t：`weights_history[t]=w_t`、`portfolio_returns[t]=w_t·r_t`，`update(r_t)` 仅在观测 r_t 后调用并产出 w_{t+1}；`update` 恰调 T 次、传入当期收益副本与 ISO 日期；`initial_weights=None`→1/K；任何权重非法（shape/NaN/Inf/负/和偏离 1e-6/bool）抛 `CalibrationError`；`policy.update` 自身异常原样传播 | T-15 / T-16 / T-17 / T-21 / T-24 | ✅（见 §10） |
| **INV-8** | M5 结果自洽与 JSON 安全：`NoRegretEnsembleResult` 的 `param_ids/dates` 与输入一致、`weights_history` shape (T,K) 且 index=dates/columns=param_ids、每行和 1±1e-6、`portfolio_returns` len T、`final_weights` len K 和 1±1e-6、数值有限；`to_dict()` 可用 `json.dumps(..., allow_nan=False)`；构造共享副本不暴露可变内部引用 | T-18 / T-22 / T-24 / N-7 | ✅（见 §10） |
| **INV-9** | 跨层与适配器：`core/calibration.py` 无 `agents`/`batch_backtest`/`live`/`services`/`strategies`/`core.engine_v2`/`core.validation`/`core.selection`/`core.nested_walk_forward`/`core.oos` import；`agents/calibration_adapter.py` 单向依赖 `core.calibration` + 既有 `agents.strategy_allocator`；适配器仅允许 `hedge/ftrl/ucb/mean_variance`，显式拒绝 `thompson` 与未知类型；同输入/adapt_meta/日期下权重与 `StrategyAllocationManager.update` 逐位相等 | T-19 / T-20 / T-21 / T-22 / T-24 / N-8 | ✅（见 §10） |
| **INV-10** | 零新依赖/无网络/M6-M8 不越界：`pyproject.toml`/`uv.lock`/`.github/` 零 diff；新源码无 requests/httpx/urllib.request/socket 等网络调用；无 M6/M8/MCS/SPA 可执行符号；不改 `HypothesisSpec.max_rounds`、`PluginEntry`、`StrategyMeta`、声明/水印；`sklearn` 仅 onc 内懒加载 | N-1 / N-3 / N-4 / T-21 / G6 / G7 | ✅（见 §10） |
| **INV-11** | 错误分层：参数/数据/协议/状态失败 → `CalibrationError(ValueError)`（新模块公开函数）；纯 I/O 缺失/失败 → `FileNotFoundError`/`OSError`（`read/write_trial_returns`；目标已存在/重复写入 → `CalibrationError`）；engine sidecar 失败包装 `RuntimeError` 固定前缀「trial returns sidecar 写入失败（登记即承诺，中止）」；不静默吞错、不返回占位值 | T-2 / T-6 / T-8 / T-9 / T-10 / T-11 / T-14 / T-17 / T-20 | ✅（见 §10） |
| **INV-12** | 改动面/范围守卫：生产代码仅 `core/calibration.py`（新）、`agents/calibration_adapter.py`（新）、`core/trial_ledger.py`（加法 SearchOptions 字段+校验）、`batch_backtest/engine.py`（opt-in 接线）；测试仅两个新文件；既有测试零 diff；golden 25 零重录；TSP 零代码复制；旧字段/格式零漂移 | N-1..N-8 / L1-L10 / T-R1..T-R10 / G9 | ✅（见 §10） |

---

## 4. 测试验收（T-1..T-24；2 文件 24 例；不参数化）

**文件 A** `tests/test_p064c_calibration.py`（14 例）：

| # | 验收项 | 断言要点（详见 DESIGN §7 / IMPL §5） | 实测 |
|---|---|---|---|
| **T-1** | `deflated_sharpe_ratio_effective` 对拍 | 与 `core.trials.deflated_sharpe_ratio` 在 `n_eff=n_trials=n`（整数与浮点小数值）逐位相等；`sr0` 与 `expected_max_sharpe_ratio` 一致；`n_eff=1` 行为一致；不同 `risk_free_rate` 正确传入 | ✅（见 §10） |
| **T-2** | DSR effective 校验/边界 | `n_eff<1`、`>n_trials`、NaN/Inf、bool、`n_trials<1`/非 int/bool、`std<0`/NaN/Inf、`risk_free_rate` 非有限 → `CalibrationError`；短收益(<3)/常数序列 → `NaN`（不抛） | ✅（见 §10） |
| **T-3** | `estimate_neff(li_ji)` | 谱夹具：单位阵（λ=1×K）→ `K`；全同相关 → `1.0`；K=4 等组 ρ=0.9（λ=[3.7,0.1,0.1,0.1] → `1.7+3*0.1`）**pytest.approx 容差内精确**（Step 4 P3-4）；输出 ∈[1,K] | ✅（见 §10） |
| **T-4** | `estimate_neff(participation_ratio)` | 单位阵→`K`；全同→`1.0`；K=4 ρ=0.9 → `16/(3.7²+3*0.1²)=16/13.72` 容差内精确；输出 ∈[1,K] | ✅（见 §10） |
| **T-5** | `estimate_neff(onc)` | 6 行两块夹具：`n_eff` 为整数值、∈[2,K-1]；**预期值按固定夹具+固定 seed 在 Step 9 实测校准后锁定，不跨 seed 硬断言**（O-5 / DV-3 / Step 4 P3-1）；同 seed 再调逐位一致；不同 seed 合法返回；`parameters == {"repeat": ..., "seed": ...}`；大 K 不测 | ✅（见 §10） |
| **T-6** | `estimate_neff` 校验 + `NeffEstimate` | 非 2D/K<2/T<3/NaN/Inf/零方差行/未知 method/bool/非法 repeat/seed → `CalibrationError`；`to_dict()` 键集/JSON-safe（`allow_nan=False`）；参数嵌套 JSON-safe；n_eff 越界构造拒绝 | ✅（见 §10） |
| **T-7** | `compare_neff_estimators` | 显式 methods `("li_ji","participation_ratio")` 顺序一致且各自等于单独 `estimate_neff`；空/重复/未知 method → `CalibrationError`；`to_dict` 列表可 JSON 序列化 | ✅（见 §10） |
| **T-8** | `TrialReturns` 校验与只读 | 合法构造（K≥1,T≥2）；param_ids 重复/空/非 str；dates 非 DatetimeIndex/重复/非单调/tz-aware/长度<2；values 形状错/非有限/非数值；内部副本 `writeable=False`；search_id 空拒绝 | ✅（见 §10） |
| **T-9** | `trial_returns_from_series` | 对齐 series 保序堆叠（K×T）逐位数值；索引不一致/长度差异/非 Series/空 items/重复 param_id/非有限值/日期 tz-aware → `CalibrationError`；不补零/不截断 | ✅（见 §10） |
| **T-10** | sidecar 写入/回读 roundtrip | `write_trial_returns` → 文件存在、`np.load(..., allow_pickle=False)` 直接读恰 5 键、dtypes（int64 0-d/U/datetime64[ns]/float64）、时间精度保留；`read_trial_returns` 逐字段等价；无 `.tmp` 残留；目标已存在 → `CalibrationError`；返回路径正确 | ✅（见 §10） |
| **T-11** | sidecar 读取/损坏错误 | 缺文件 `FileNotFoundError`；缺键/多键/`schema_version` 错/形状错/非有限 values/object 数组（`allow_pickle=False` 报错包装）→ `CalibrationError`；错误信息含路径/原因 | ✅（见 §10） |
| **T-12** | engine opt-in 集成 | 真实小夹具 `run_param_grid` + `SearchOptions(persist_returns=True)` → `ledger_dir/returns.npz` 可读；`param_ids` 顺序/集合=有效 trial；`values` 行数=`n_trials`、列数=收益期数；旧 JSONL 12 键/CSV 9 列/summary 9 键不变；`additional_info["trials"]` 7 键不变；`batch.last_search` 字段不变；同夹具默认 `SearchOptions()` 不写 sidecar 且旧产物一致 | ✅（见 §10） |
| **T-13** | engine 聚集/失败 trial 排除 | 含失败 trial（factory 抛异常）与有效 trial：sidecar 仅含有效 param_ids；ledger 仍记录失败行（JSONL 键不变）；`n_trials==0`（全部失败/无效）→ 不生成 `returns.npz`、summary `status="skipped_no_valid_trials"`；`SearchOptions(persist_returns="yes")` → `ValueError` | ✅（见 §10） |
| **T-14** | engine sidecar 失败语义 | monkeypatch `batch_backtest.engine.write_trial_returns` 抛 `OSError`/`CalibrationError` → 搜索抛 `RuntimeError` 且消息含「trial returns sidecar 写入失败（登记即承诺，中止）」；目标 `returns.npz` 不存在、`summary.json` 不存在；jsonl 残留符合失败中止语义；默认关闭路径不调用分派（monkeypatch 断言零调用） | ✅（见 §10） |

**文件 B** `tests/test_p064c_ensemble.py`（10 例）：

| # | 验收项 | 断言要点（详见 DESIGN §7 / IMPL §5） | 实测 |
|---|---|---|---|
| **T-15** | `run_no_regret_ensemble` happy path | 脚本化 fake policy：`weights_history` shape (T,K)/columns=param_ids/index=dates；`portfolio_returns` 逐位等于 `w_t·r_t`；`final_weights`=第 T 次 update 返回值；update 调用恰 T 次且第 t 次传入 `r_t.copy()` 与 ISO 日期；无前视（w_{t+1} 依赖 r_t 验证） | ✅（见 §10） |
| **T-16** | `initial_weights` 与 K=1 | `None`→均匀 1/K；自定义合法权重作第 0 期应用权重；长度错/负/非有限/和偏离 1e-6/bool → `CalibrationError`；K=1 单 trial 全 1 权重合法 | ✅（见 §10） |
| **T-17** | policy 契约校验/异常传播 | 缺 name/parameters/update 或类型错 → `CalibrationError`；空 name/parameters 非 JSON-safe → `CalibrationError`；update 返回错 shape/负/非有限/和偏离/非数值 → `CalibrationError`（含 index/policy 名）；policy.update 自定义异常原样传播；不改调用方 `TrialReturns` | ✅（见 §10） |
| **T-18** | `NoRegretEnsembleResult` 校验与 `to_dict` | 非法构造（形状/列名/index 不等/负权重/和偏离/非有限/NaN parameters）→ `CalibrationError`；`to_dict()` 键集/日期 ISO/嵌套 list/参数深拷贝；`json.dumps(..., allow_nan=False)` 成功；改返回 dict 不影响内部 | ✅（见 §10） |
| **T-19** | 适配器对拍（hedge/ftrl/ucb/mean_variance 循环） | `StrategyAllocatorPolicy` 与直接 `StrategyAllocationManager` 同收益序列（K=3,T=20,固定 seed）每步权重逐位相等；`name` 前缀/`parameters` 含 allocator_type/adapt_meta/kwargs；driver `portfolio_returns` 与 manager 逐位相等；`allocator_kwargs` 透传记录 | ✅（见 §10） |
| **T-20** | 适配器校验/禁用项 | 空/重复/非 str 策略名 → `CalibrationError`；`allocator_type="thompson"` 显式拒绝（全局 RNG/O-4）；未知类型拒绝（不静默回退 FTRL）；adapt_meta 非 bool 拒绝；update 收益错长度/非有限/1D → `CalibrationError`；非法 date 字符串 → `CalibrationError`；`date=None` 与 ISO date 行为不同（manager weight_history 记录 datetime） | ✅（见 §10） |
| **T-21** | 零新依赖/方向静态守卫 | AST：`core/calibration.py` 不 import agents/batch_backtest/live/services/strategies/core.engine_v2/core.validation/core.selection/core.nested_walk_forward/core.oos；仅 `core.trials` 允许内部依赖；`sklearn` 仅函数体懒加载（无模块顶层 import）；`agents/calibration_adapter.py` 顶层允许 `core.calibration` + `agents.strategy_allocator`；`core/` grep 无 agents import；不做 git 调用 | ✅（见 §10） |
| **T-22** | M4→M5 端到端共享入口 | 构造 `TrialReturns` → `write_trial_returns`/`read_trial_returns` → `estimate_neff` + `compare_neff_estimators` + `deflated_sharpe_ratio_effective` + `run_no_regret_ensemble(..., policy=StrategyAllocatorPolicy([...], allocator_type="hedge"))`；全部成功、数值有限、权重和 1、`to_dict` JSON-safe；`portfolio_returns` 与直接 manager 对齐 | ✅（见 §10） |
| **T-23** | 估计器敏感性示例 | 分块相关收益固定 seed；`compare_neff_estimators` 的 li_ji/PR ≠ 名义 K 且分别与单独调用一致；同一 best trial 的 `deflated_sharpe_ratio_effective` 随估计器变化有限且不相同（不锁跨版本绝对数值，或固定 seed 关键值 Step 9 记录） | ✅（见 §10） |
| **T-24** | 适配器+核心组合/边界 | `run_no_regret_ensemble` + `StrategyAllocatorPolicy` + `TrialReturns`（K=2,T=5）→ 结果通过 `NoRegretEnsembleResult` 校验；同输入重复调用（新建适配器同参数）逐位可复现；非 `TrialReturns` → `CalibrationError`；缺 `parameters` 的 fake → `CalibrationError` | ✅（见 §10） |

> **计数**：T-1..T-14=14 + T-15..T-24=10 = **24**；**不参数化**（若 Step 9 为边界采用参数化，须同步更新 DESIGN/IMPL/本文件计数并不得静默漂移）。夹具：谱夹具 `X = U diag(sqrt(λ(T−1))) Z`（DCT-II 第 1..K 行，T≥K+1，corr 精确恢复）；分块合成收益固定 seed；engine 小夹具 `write_price_fixture(tmp_path, DATES, CODES, prices)` + `write_factor`（`_synth_fixture.py:38`；20 交易日×4 标的；不读 `data/`）；临时目录 `tmp_path`。

---

## 5. 契约锁验收（L1..L10）

| # | 验收项（DoD，源自 DESIGN §8） | 证据出口 | 实测 |
|---|---|---|---|
| **L1** | `tests/test_u_p051b_8_trials_multiple_testing.py` **16** 例（`core/trials.py`/`core/validation.py` 零 diff；`TrialsContext` 6 标量 / `TRIALS_METHOD` 9 键 / `additional_info["trials"]` 7 键） | T-R1 / N-2 / N-4 | ✅（见 §10） |
| **L2** | `tests/test_p051c_oos.py` **11** 例（`core/oos.py` 零 diff） | T-R2 / N-2 | ✅（见 §10） |
| **L3** | `tests/test_p051c_lifecycle.py` **29** 例（`core/lifecycle.py` 零 diff；M5 结果不接 lifecycle） | T-R3 / N-2 | ✅（见 §10） |
| **L4** | `tests/test_walk_forward.py` **6** 例（零改） | T-R4 | ✅（见 §10） |
| **L5** | `tests/test_validation_declaration.py` **4** 例（`core/validation.py` 零 diff；B-7a 声明不动） | T-R6 / N-4 | ✅（见 §10） |
| **L6** | `tests/test_a13_research_watermark.py` **10** 例（零改） | T-R6 / N-4 | ✅（见 §10） |
| **L7** | `tests/test_p062_search_trial_registration.py` **16** 例（`persist_returns` 默认 False 不触旧路径；sidecar 独立文件；JSONL 12 键/CSV 9 列/summary 9 键不变；`SearchSummary` 字段不变） | T-R5 / T-12 / T-13 / N-4 | ✅（见 §10） |
| **L8** | `tests/test_golden_baseline.py` 9 + `-k golden` **25**（零重录；新模块不进 golden 面） | T-R10 / G9 | ✅（见 §10） |
| **L9** | `tests/test_walk_forward_engine.py` **6** 例（零改） | T-R7 | ✅（见 §10） |
| **L10** | P-064a 两测试 **14+5=19** + P-064b 两测试 **16+4=20**（共 **39**；`selection`/`negative_control`/`nested_walk_forward`/`ReleaseGate` 零改；legacy JSONL 12 键；旧观察项不修） | T-R8 / T-R9 / N-2 / N-4 / N-5 | ✅（见 §10） |

---

## 6. 回归与门禁（T-R / G）

| # | 项 | 目标 | 实测 |
|---|---|---|---|
| **T-R1** | `test_u_p051b_8_trials_multiple_testing.py` | 16 passed | ✅（见 §10） |
| **T-R2** | `test_p051c_oos.py` | 11 passed | ✅（见 §10） |
| **T-R3** | `test_p051c_lifecycle.py` | 29 passed | ✅（见 §10） |
| **T-R4** | `test_walk_forward.py` | 6 passed | ✅（见 §10） |
| **T-R5** | `test_p062_search_trial_registration.py` | 16 passed | ✅（见 §10） |
| **T-R6** | `test_validation_declaration.py` 4 + `test_a13_research_watermark.py` 10 | 14 passed | ✅（见 §10） |
| **T-R7** | `test_walk_forward_engine.py` | 6 passed | ✅（见 §10） |
| **T-R8** | `test_p064a_fixed_n_selection.py` 14 + `test_p064a_negative_control.py` 5 | 19 passed | ✅（见 §10） |
| **T-R9** | `test_p064b_nested_walk_forward.py` 16 + `test_p064b_release_gate.py` 4 | 20 passed | ✅（见 §10） |
| **T-R10** | `-k golden` | 25 passed 零重录 | ✅（见 §10） |
| **G1** | collect | **2038**（2014+24） | ✅（见 §10） |
| **G2** | 本批两测试文件 | **24 passed**（14+10） | ✅（见 §10） |
| **G3** | 全量 pytest | **2037 passed + 1 skipped** | ✅（见 §10） |
| **G4** | mypy CI 全串（命令见 IMPL §10） | **178 files 0**（176+2 新 `.py`） | ✅（见 §10） |
| **G5** | black `--check .`（锁定 26.5.1） | **384 unchanged**（380+4 新 `.py`：2 源码+2 测试） | ✅（见 §10） |
| **G6** | lint-imports | **3 kept, 0 broken** | ✅（见 §10） |
| **G7** | `uv lock --check` | **exit 0** | ✅（见 §10） |
| **G8** | 覆盖率 | `core/calibration.py` 与 `agents/calibration_adapter.py` 各自 **≥90%**（全量不重采则披露 E5） | ✅（见 §10） |
| **G9** | golden | **25** 零重录 | ✅（见 §10） |

**TDD 红→绿（F5，Step 9 回填）**：S1 先落两测试文件 → 预期 2 collection errors / 0 collected / exit 2（`ModuleNotFoundError`）；S2 落 C-1..C-4；S3 绿 24 passed；S3c black 锁定格式化；S4 全门禁；命令与读数写入 §10（**不得预填**）。既有回归合并目标：T-R1..T-R9 合计 **137 passed** + T-R10 golden **25 passed**（零改/零重录）。

---

## 7. 范围守卫（N-1..N-8；命令与 DESIGN §9 语义一致、IMPL §9 保真）

| # | 验收项 | 命令（机械可检；Step 9-10 回填读数） | 实测 |
|---|---|---|---|
| **N-1** | 不实现 M6/M8/M5 路线①③/PBO | 新源码 grep（分别匹配）`onlineFDR`、`online_fdr`、`e_process`、`e-value`、`e_value`、`\bmcs\b`、`\bspa\b`、`\bstepm\b`、`winner.s.curse`、`HypothesisSpec`、`max_rounds` → 0（`core/calibration.py`/`agents/calibration_adapter.py`）；`core/selection.py`/`core/validation.py`/`core/registry.py`/`core/strategy.py`/`core/nested_walk_forward.py` diff 空 | ✅（见 §10） |
| **N-2** | 不改既有核心行为 | `git diff --name-only -- core/trials.py core/validation.py core/selection.py core/negative_control.py core/nested_walk_forward.py core/oos.py core/lifecycle.py core/engine_v2.py core/analytics.py core/registry.py core/strategy.py core/metrics.py` → 空；允许改动仅 `core/trial_ledger.py`（仅 SearchOptions 加法）与 `batch_backtest/engine.py`（仅 opt-in sidecar 捕获/写入及 import）；`core/calibration.py`/`agents/calibration_adapter.py` 新建 | ✅（见 §10） |
| **N-3** | 零新依赖/零网络/零 TSP | `git diff -- pyproject.toml uv.lock .github/workflows/` → 空；新源码 grep（统一 `\b` 词边界，防 `search_id` 含 arch 误报）：`\brequests\b`、`\bhttpx\b`、`\burllib\.request\b`、`\bsocket\b`、`\bopenai\b`、`\banthropic\b`、`\barch\b`、`\bpyarrow\b`、`\bfastparquet\b` → 0；无 TSP 标识/代码复制 | ✅（见 §10） |
| **N-4** | 声明/水印/P-064a/b 不夹带 | `core/validation.py`/`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py` 零 diff；`core/trials.py` 零 diff；`core/trial_ledger.py` 旧常量/字段/方法零改；`additional_info`/声明/水印/legacy JSONL 12 键零改；不修 U-P064a-1/O-P064a-3/O-P064b-1..5 | ✅（见 §10） |
| **N-5** | 改动面限定 | `git status --porcelain` 仅 `core/calibration.py`、`agents/calibration_adapter.py`、`core/trial_ledger.py`、`batch_backtest/engine.py`、`tests/test_p064c_calibration.py`、`tests/test_p064c_ensemble.py`、`docs/*`（CHANGELOG/CODE_WIKI/PROGRESS/DESIGN/IMPL/CHECKLIST）；无新目录/无 CLI/CI 文件 | ✅（见 §10） |
| **N-6** | 旧测试零改/新测试独立 | L1-L10 对应既有测试文件 `git diff` 空；`-k golden` 25 零重录；新测试仅 `tests/test_p064c_*.py` 两个文件、共 24 函数 | ✅（见 §10） |
| **N-7** | 标准化序列化/无 pickle | sidecar `np.load(..., allow_pickle=False)` 可读；新代码无 `allow_pickle=True` / `pickle` import / `eval`/`exec`；`NeffEstimate`/`NoRegretEnsembleResult.to_dict()` 通过 `json.dumps(..., allow_nan=False)` | ✅（见 §10） |
| **N-8** | 禁止空壳/占位实现 | 新模块无 `pass` 占位/TODO 主路径/`NotImplementedError` 公开函数；路线①③仅设计文档预留（DESIGN §3.8，无代码符号）；所有公开函数有真实逻辑与 T-1..T-24 覆盖；`core/calibration.py` 模块顶层无 `sklearn` 导入（仅 onc 懒加载） | ✅（见 §10） |

---

## 8. 文档与提交（DOC）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **DOC1** | `CHANGELOG.md` 追加 P-064c 条目 | diff | ✅（见 §10） |
| **DOC2** | `docs/CODE_WIKI.md` 增补 `core/calibration.py` / `agents/calibration_adapter.py` / `SearchOptions.persist_returns` 等条目 | diff | ✅（见 §10） |
| **DOC3** | `docs/PROGRESS.md` §1.4 P-064c 行 + §3.168 追加 Step 7-10 记录；`docs/RESEARCH_p064_selection_bias_mechanisms.md` §1.4/下游同步；RESEARCH_p064c/supplement 状态同步 | diff | ✅（见 §10） |
| **DOC4** | 四文档头部状态收口（RESEARCH_p064c / DESIGN_p064c / IMPL_p064c / CHECKLIST_p064c） | diff | ✅（见 §10） |
| **DOC5** | 提交状态：**已提交并推送 origin/master（2026-12-17 用户授权「提交并关闭 U-P064c-10/11」+「推送到远程」；提交 8951e12，0097f7a..8951e12）**；U-P064c-10/11 已关闭（§12.8）；收口 T3 见 §12.9 | `git status` / 对话记录 | ✅ 已提交并推送/已关闭（§12.8） |

---

## 9. 实施偏差预登记（DV）

| # | 预测 | 触发 / 处置 |
|---|---|---|
| **DV-1** | S1 红态可能为 2 collection errors（`core.calibration` 缺失 + 间接 `agents.calibration_adapter` 缺失）或部分模块先可收集 | 按实际输出记录 F5 红读数（不改预期）；S2 落模块后按 TDD 转绿；不预填 |
| **DV-2** | sidecar npz 键 dtype/版本/句柄写入细节与探针差异（`np.savez_compressed(fh)` 不追加后缀、Unicode 宽度、`datetime64[ns]` 往返） | 按 DESIGN §3.4 固定 schema；若 `np.load` 报错/键顺序差异只修实现不改 schema；若需 schema 变更必须回写 DESIGN/DV 并复审，不得静默改 |
| **DV-3** | ONC 聚类对 seed/夹具敏感（**T-5 预期值以 Step 9 实测为准，不沿用 Step 4 探针读数**——Step 6 复审 P3-3） | T-5 不跨 seed 硬断言；固定夹具+固定 seed 的预期值在 Step 9 实测后锁定并记 CHECKLIST；`parameters` 必须记录 repeat/seed；O-5 披露 |
| **DV-4** | engine 集成夹具（`run_param_grid`）实际 `n_trials`/日期长度/收益列数或失败行与假设不同；universe 缺失 warning | 记录实际读数；T-12 断言「sidecar 行数=`n_trials`、列数=首条有效 `snapshot_returns` 长度、param_ids 集合=有效 trial」；失败行进 ledger 不进 sidecar；warning 如实披露不影响断言 |
| **DV-5** | 门禁计数/覆盖率/black/mypy 与目标有差异（mypy 文件计数/新文件格式/覆盖率口径） | 按实际读数回填 §10；不得改门禁命令或放宽测试；任何文件计数差先核对 `pyproject.toml`/CI 命令再记 DV 并同步 DESIGN/IMPL/本文件计数 |

---

## 10. 实测记录（2026-12-16 Step 9 落码实测回填）

> 本节为 Step 9 TDD 落码实测读数（命令与输出关键行，E1 证据）；**Step 10 修复后复跑见 §10.1**（未执行前保持占位）。零外部数据/零网络；环境：`.venv` Python 3.12.11 / pytest 9.0.3 / mypy 2.4.1 / black 26.5.1（`uv tool run --from black==26.5.1`）。

- **S0 基线确认**：`git status --short` → HEAD `25c4ab2`，工作树 7 文档项（2 M + 5 ??）；`pytest tests/ --collect-only -q -p no:cacheprovider` → `2014 tests collected in 4.57s`；既有契约锁基线 `pytest tests/test_p062_search_trial_registration.py tests/test_p064a_fixed_n_selection.py tests/test_p064b_nested_walk_forward.py -q` → `46 passed in 88.27s`；锚点复核：`core/trial_ledger.py` `SearchOptions` L161-172、`batch_backtest/engine.py` `_run_search` L336-564（`returns = snapshot_returns(...)` L440、有限分支 L444-449、`compute_trial_stats` L497-498、`if n_trials == 0:` L499），与 IMPL §3.5–§3.6 一致（改动按锚点文本落点，加性插入）。
- **S1 红态（F5）**：`.venv\Scripts\python.exe -B -m pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q -p no:cacheprovider` → **2 errors during collection / 0 collected / exit 2（3.05s）**：`ModuleNotFoundError: No module named 'core.calibration'`（`tests/test_p064c_calibration.py:29`）与 `ModuleNotFoundError: No module named 'agents.calibration_adapter'`（`tests/test_p064c_ensemble.py:27`）——与 IMPL 预期逐字一致。
- **S2/S3 绿态**：落 C-1 `core/calibration.py` → C-2 `agents/calibration_adapter.py` → C-3 `core/trial_ledger.py`（`SearchOptions.persist_returns` 末尾字段 + `__post_init__`）→ C-4 `batch_backtest/engine.py`（import + `persisted_returns=[]` + 有限分支收集 + sidecar 写入/包装）；首次运行 `pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q -p no:cacheprovider` → **`24 passed, 12 warnings in 28.15s`**（14+10，一次通过，零迭代修复）；后续 T-20 覆盖率加固（新增 fake manager 非法权重/simplex 全分支/kwargs 递归 JSON-safe 断言，不改任何既有断言）后复跑 `24 passed in 24.88s`（`test_p064c_ensemble.py` 单跑 `10 passed in 1.69s`）。
- **DV 实际登记（DV-1..DV-5）**：
  - **DV-1**：触发形态为 2 collection errors（与预期一致）→ 落 C-1..C-4 后转绿 24 passed，无需偏差处置。
  - **DV-2**：未触发；sidecar dtypes 与 schema 一致（`schema_version` int64 0-d、`search_id`/`param_ids` Unicode、`dates` `datetime64[ns]`、`values` float64），T-10 直接 `np.load(..., allow_pickle=False)` 校验 5 键 roundtrip（含非零时刻时间精度 `2024-01-03 09:30:00` 保留）；无 schema 变更。
  - **DV-3**：触发并锁定——ONC 两块夹具（K=6，块内 ρ=0.8 / 块间 ρ=0.1，谱夹具 T=12）+ `repeat=5, seed=42` → **`n_eff == 2.0`**（Step 4 探针因夹具细节不同报 seed=42→k=4；按 Step 6 P3-3 以 Step 9 实测为准）；T-5 在固定夹具+固定 seed 下锁定 `2.0`，不跨 seed 硬断言（另测 `repeat=2, seed=0` 仅断言整数且 ∈[2,K−1]）；`parameters == {"repeat":5,"seed":42}` 记录。
  - **DV-4**：engine 小夹具（20 交易日×4 标的、`target_count` [1,2]、N_days=3）→ `n_trials=2`；T-12：sidecar `param_ids == ("target_count=1","target_count=2")`、`values.shape == (2, 19)`（列数 = `len(DATES)-1 = 19` = `snapshot_returns` 期数）；T-13：1 失败 trial → `param_ids == ("target_count=1",)`、行 1、ledger 仍记录 failed 行；全失败 → `n_trials==0` 无 `returns.npz` 且 `status=skipped_no_valid_trials`；既有 DeprecationWarning/Matplotlib warning 如实披露（不影响断言）。
  - **DV-5**：触发（环境层，如实披露）：`uv run python -m mypy` 触发 `uv` 自动同步，将不在 `uv.lock` 内的本机 `numba/llvmlite` 从 `.venv` 清理 → collect 降为 2031（7 个 numba JIT 测试模块被 `importorskip`）且 `anyio` 落回 4.14.2 前一度出现 `typing_extensions` 不匹配的 7 个 services 模块 collection error；处置：`uv sync --frozen --extra dev --extra services` 恢复并自本机兄弟 venv 复制 `numba 0.68.1`+`llvmlite 0.50.0` 回 `.venv`（Python 3.12 同 ABI）→ collect **2038**、`tests/test_numba_jit_performance.py` **7 passed**、全量 **2037 passed + 1 skipped**、golden **25 passed**；有 numba 时既有 `core/engine_v3_vector.py:94`（`try: from numba import njit / except ImportError: def njit(...)` 既有条件导入模式，**本批零 diff、非本批引入**）触发 mypy `Name "njit" already defined [no-redef]` → 按基线同口径（基线 `mypy 176·0` 即无 numba 环境读数）临时移出 numba/llvmlite 复跑 mypy → **`Success: no issues found in 178 source files`**，随后恢复 numba（import 成功 0.68.1）；门禁计数与目标一致，**无**文件计数差。
- **落码落盘**：`git status --short`（代码面）→ `M batch_backtest/engine.py`、`M core/trial_ledger.py`、`?? agents/calibration_adapter.py`、`?? core/calibration.py`、`?? tests/test_p064c_calibration.py`、`?? tests/test_p064c_ensemble.py`（+ 既有 7 文档项 + 本轮 DOC1/DOC2 两文档 M）；`git diff --stat` → `batch_backtest/engine.py +18 / −0`、`core/trial_ledger.py +7 / −0`（加性，零删除）；行数（`(Get-Content f).Count`）：`core/calibration.py` **706**（预估 ≈430）、`agents/calibration_adapter.py` **152**（≈90）、`tests/test_p064c_calibration.py` **828** / **14** test 函数（≈520）、`tests/test_p064c_ensemble.py` **841** / **10** test 函数（≈330）；`def/class` 计数：24 / 3 / 20 / 14（含辅助）。
- **G1..G9 门禁读数（E1）**：
  - **G1** collect：`pytest tests/ --collect-only -q -p no:cacheprovider` → **`2038 tests collected in 4.45s`**（2014+24）✅
  - **G2** 本批：`pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q` → **`24 passed, 12 warnings in 28.15s`**（覆盖率复跑 24.88s）✅
  - **G3** 全量：`pytest tests/ -q -p no:cacheprovider` → **`2037 passed, 1 skipped, 427 warnings in 454.77s (0:07:34)`**（2037 = 2013 + 24）✅
    - **skip 归因订正（Step 10 P3-7）**：Step 9 原文写「1 skip 为既有 numba `importorskip` 同形」**归因错误**——本环境 numba 在场且 `tests/test_numba_jit_performance.py` **7 passed**；唯一 skip 实为 `tests/test_p055_runtime.py`（需环境变量 `P054_TEST_REDIS_URL`，与本批零关系）。
  - **G4** mypy：`python -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services` → **`Success: no issues found in 178 source files`**（176+2；基线同口径无 numba，见 DV-5）✅
  - **G5** black：`uv tool run --from black==26.5.1 black --check .` → **`384 files would be left unchanged`**（380+4：2 源码 + 2 测试；`black .` 首次格式化 4 新文件后 `--check` 通过）✅
  - **G6** lint：`.venv\Scripts\lint-imports.exe` → `Analyzed 101 files, 217 dependencies. C1 KEPT / C2 KEPT / C3 KEPT；Contracts: 3 kept, 0 broken.` ✅
  - **G7** lock：`uv lock --check` → **exit 0**（Resolved 124 packages，零 diff）✅
  - **G8** 覆盖率：`pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q --cov=core.calibration --cov=agents.calibration_adapter --cov-report=term-missing` → `core/calibration.py` **482 stmts / 33 miss / 93%**；`agents/calibration_adapter.py` **98 stmts / 0 miss / 100%**；TOTAL 580 / 33 / 94%（全量覆盖率未重采，E5 披露；仅两新模块达标 ≥90%）✅
  - **G9** golden：`pytest tests/ -q -p no:cacheprovider -k golden` → **`25 passed, 2013 deselected, 6 warnings in 18.56s`**（`tests/golden/` 零重录/零 diff）✅
- **T-R 回归（E1）**：
  - T-R1 `test_u_p051b_8_trials_multiple_testing.py` **16 passed**（8.63s）✅
  - T-R2 `test_p051c_oos.py` **11 passed**（13.67s）✅
  - T-R3 `test_p051c_lifecycle.py` **29 passed**（0.57s）✅
  - T-R4 `test_walk_forward.py` **6 passed**（0.59s）✅
  - T-R5 `test_p062_search_trial_registration.py` **16 passed**（63.33s）✅
  - T-R6 `test_validation_declaration.py` **4 passed**（5.78s）+ `test_a13_research_watermark.py` **10 passed**（7.89s）= **14 passed** ✅
  - T-R7 `test_walk_forward_engine.py` **6 passed**（2.77s）✅
  - T-R8 `test_p064a_fixed_n_selection.py` **14 passed**（22.08s）+ `test_p064a_negative_control.py` **5 passed**（6.76s）= **19 passed** ✅
  - T-R9 `test_p064b_nested_walk_forward.py` **16 passed**（8.28s）+ `test_p064b_release_gate.py` **4 passed**（2.64s）= **20 passed** ✅
  - **合计 16+11+29+6+16+14+6+19+20 = 137 passed**（逐文件独立进程运行；既有测试文件零 diff）✅
  - T-R10 `-k golden` **25 passed**（同 G9）✅
- **范围守卫 N-1..N-8（E1）**：
  - **N-1**：新源码（`core/calibration.py` / `agents/calibration_adapter.py`）grep `onlineFDR|online_fdr|e_process|e-value|e_value|\bmcs\b|\bspa\b|\bstepm\b|winner.s.curse|HypothesisSpec|max_rounds` → **0 命中**；`core/selection.py`/`validation.py`/`registry.py`/`strategy.py`/`nested_walk_forward.py` diff 空 ✅
  - **N-2**：`git diff --name-only -- core/trials.py core/validation.py core/selection.py core/negative_control.py core/nested_walk_forward.py core/oos.py core/lifecycle.py core/engine_v2.py core/analytics.py core/registry.py core/strategy.py core/metrics.py`（+ `pyproject.toml uv.lock .github/workflows/ tests/`）→ **空（exit 0）**；允许改动仅 `core/trial_ledger.py`（仅 `SearchOptions` 加法 +7/−0）与 `batch_backtest/engine.py`（仅 opt-in 接线及 import +18/−0）✅
  - **N-3**：`git diff -- pyproject.toml uv.lock .github/workflows/` → 空；新源码 grep `\brequests\b|\bhttpx\b|\burllib\.request\b|\bsocket\b|\bopenai\b|\banthropic\b|\barch\b|\bpyarrow\b|\bfastparquet\b` → **0 命中**；无 TSP 标识/代码复制 ✅
  - **N-4**：`core/validation.py`/`selection.py`/`negative_control.py`/`nested_walk_forward.py`/`oos.py`/`trials.py` 零 diff；`core/trial_ledger.py` diff 仅 `SearchOptions`；`additional_info`/声明/水印/legacy JSONL 12 键零改（T-12/T-13 断言 `set(rec) == JSONL_KEYS` 12 键、`SUMMARY_KEYS` 9 键、`CSV_FIELDS` 9 列、`ADDITIONAL_TRIALS_KEYS` 7 键）✅
  - **N-5**：`git status --short` 仅 `M batch_backtest/engine.py`、`M core/trial_ledger.py`、`?? agents/calibration_adapter.py`、`?? core/calibration.py`、`?? tests/test_p064c_calibration.py`、`?? tests/test_p064c_ensemble.py` 与 `docs/*`（7 文档 + `CHANGELOG.md`、`docs/CODE_WIKI.md`）；无新目录/无 CLI/CI 文件 ✅
  - **N-6**：既有测试文件 diff 空；golden 25 零重录；新测试仅 `tests/test_p064c_*.py` 两个文件、**24 函数**（14+10）✅
  - **N-7**：`np.load(..., allow_pickle=False)` 可读（T-10/T-11）；新源码 grep `allow_pickle=True|import pickle|\bpickle\b|\beval\(|\bexec\(` → **0 命中**；`NeffEstimate`/`NoRegretEnsembleResult.to_dict()` 经 `json.dumps(..., allow_nan=False)`（T-5/T-6/T-7/T-18/T-22）✅
  - **N-8**：新源码 grep `TODO|NotImplementedError` → **0 命中**；`\bpass\b` 仅 `core/calibration.py` `write_trial_returns` 的 `except OSError: pass`（tmp 清理分支，非占位实现，属 §3.4 设计行为）；路线①③零代码符号；`core/calibration.py` 模块顶层无 sklearn（AST T-21 断言 sklearn import 仅位于 `_estimate_onc_k` 函数体）✅
- **测试质量/诚实披露**：
  - 非空壳/非自证：T-1 对拍旧 `deflated_sharpe_ratio` 逐位相等（n=1/2/5/10 × rf=0/0.03/252）；T-3/T-4 谱夹具经解析期望（λ=[3.7,0.1,0.1,0.1] → Li-Ji 2.0、PR 16/13.72）以 `pytest.approx` 容差校验；T-10/T-11 以 `np.load(allow_pickle=False)` 校验字节级 dtype/键集/schema；T-19 对拍真实 `StrategyAllocationManager`（四类分配器每步权重逐位相等 + `portfolio_returns` 逐位相等）；T-21 为 AST 级静态守卫生效（顶层 import 允许集 / sklearn 懒加载 / core 全目录无 agents import）。
  - T-20 覆盖补充说明：首跑后 `agents/calibration_adapter.py` 覆盖率 84%（<90%），在 T-20 内补 `monkeypatch` fake `update` 返回非法权重全分支与 `allocator_kwargs` 递归 JSON-safe 断言（不新增测试函数、不改既有断言）→ 100%。
  - E5 未重放项：全量覆盖率（`--cov=core --cov=live ... --cov-fail-under=85`）未重采（仅两新模块单测覆盖率 93%/100% 实测）；其余门禁（collect/全量/mypy/black/lint/lock/golden/T-R）均在本地实际运行。
  - warning 披露：本批 12 warnings（既有 `UniverseFilterConfig` DeprecationWarning + Matplotlib `max_open_warning` RuntimeWarning），全量 427 warnings 均为既有告警面；未见本批新增 warning 类别。
  - 环境事实已在 DV-5 如实披露（uv 同步清理 numba → 恢复；mypy 按基线无 numba 口径复跑；`.venv` 非仓库文件，仓库内零副作用）。
  - 闭合状态：U-P064c-10/11 已于 2026-12-17 关闭（§12.8）；M6/M8/M5 路线①③不落码；Step 10 独立审计已执行（§12）且复核补丁见 §12.7；已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）。

### 10.1 最终复跑（Step 10 修复后；2026-12-16 实测）

> 本小节为 Step 10 修复落回后的**全门禁复跑读数**（E1），结论以本小节为准。环境同 §10（`.venv` Python 3.12.11 / pytest 9.0.3 / mypy 2.4.1 / black 26.5.1）。修复内容见 §12（审计结论）与 DESIGN §14 / IMPL §13（契约 / 实现回写）。

- **修复后本批（2026-12-17 复核补丁后；此前为 23.51s / 覆盖率 27.15s）**：`pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q -p no:cacheprovider` → **`24 passed, 14 warnings in 29.02s`**（14+10；覆盖率复跑 `24 passed, 14 warnings in 36.56s`）✅
- **修复验证探针**（仓外 `%TEMP%\p064c_step10_fix2\probe_fix.py`，`-B` 运行）：P2-1 6 类非日期索引拒绝 + `DatetimeIndex`/日期字符串接受；P2-2 全同相关 `T=8/20/60/120` 与逐行共线 → `1.0`（单位阵 → `4.0`；ρ=0.9 → `2.000000000000001`、ρ=0.5 → `2.9999999999999996`，非整数特征值不受吸附影响）；P3-1 读侧 5 类非法 dtype 拒绝；P3-2 5 类 bool 拒绝；P3-4 manager 收 `('x','y')` tuple 原样 + `parameters` 为归一副本 → **OK=33 / BAD=0** ✅
- **G1** collect：`pytest tests/ --collect-only -q -p no:cacheprovider` → **`2038 tests collected in 3.99s`**（2026-12-17 复核补丁后）✅
- **G2** 本批：见上「修复后本批」**24 passed** ✅
- **G3** 全量：`pytest tests/ -q -p no:cacheprovider` → **`2037 passed, 1 skipped, 429 warnings in 322.28s (0:05:22)`**（2026-12-17 复核补丁后；此前 317.94s；唯一 skip = `tests/test_p055_runtime.py` 需 `P054_TEST_REDIS_URL`；numba 在场且 `tests/test_numba_jit_performance.py` 7 passed）✅
- **G4** mypy：as-is（numba 在场）→ `core/engine_v3_vector.py:94: error: Name "njit" already defined (possibly by an import) [no-redef]` / `Found 1 error in 1 file (checked 178 source files)`（该文件**零 diff、非本批引入**）；按基线同口径（无 numba）复跑 → **`Success: no issues found in 178 source files`**（numba/llvmlite 临时移出 → 复跑 → 已恢复 `numba 0.68.1`）✅
- **G5** black：`uv tool run --from black==26.5.1 black --check .` → **`384 files would be left unchanged`** ✅
- **G6** lint：`.venv\Scripts\lint-imports.exe` → `Analyzed 101 files, 217 dependencies. C1/C2/C3 KEPT；Contracts: 3 kept, 0 broken.` ✅
- **G7** lock：`uv lock --check` → **exit 0**（Resolved 124 packages）✅
- **G8** 覆盖率（2026-12-17 复核补丁后）：`core/calibration.py` **514 stmts / 30 miss / 94%**；`agents/calibration_adapter.py` **98 stmts / 0 miss / 100%**；TOTAL **612 / 30 / 95%**（均 ≥90%；全量覆盖率未重采，E5 披露）✅
- **G9** golden：`pytest tests/ -q -p no:cacheprovider -k golden` → **`25 passed, 2013 deselected, 6 warnings in 17.21s`**（2026-12-17 复核补丁后；`tests/golden/` 零重录 / 零 diff）✅
- **T-R** 合并单进程复跑（12 文件）：**`137 passed, 93 warnings in 105.27s`**（2026-12-17 复核补丁后；16+11+29+6+16+14+6+19+20；既有测试零 diff）✅
- **落码终态**：`core/calibration.py` **771 行**、`agents/calibration_adapter.py` **154 行**、`tests/test_p064c_calibration.py` **919 行 / 14 例**、`tests/test_p064c_ensemble.py` **867 行 / 10 例**（2026-12-17 复核补丁后）；`git diff --numstat` → `core/trial_ledger.py` **+7 / −0**、`batch_backtest/engine.py` **+18 / −0**（Step 10 修复与复核补丁未触及此二文件）✅
- **改动面复核**：`git status --porcelain` 仅 `M CHANGELOG.md`、`M batch_backtest/engine.py`、`M core/trial_ledger.py`、`M docs/CODE_WIKI.md`、`M docs/PROGRESS.md`、`M docs/RESEARCH_p064_selection_bias_mechanisms.md` + 9 个 `??`（2 新源码 + 2 新测试 + 5 份 P-064c 文档）；HEAD `25c4ab2`，**未提交** ✅
- **瞬态观察（如实披露）**：一次本批复跑中 T-12 出现 `RuntimeError: trial ledger 写入失败（登记即承诺，中止）: [Errno 2] No such file or directory: ...\pytest-198\test_t12_engine_opt_in_sidecar0\ledger-on\trials.csv`（Windows 临时目录瞬态 ENOENT）；该用例单跑 `1 passed in 10.06s`、随后两文件复跑 `24 passed`、全量复跑 `2037 passed`——**未改任何代码**，记为环境瞬态，不计入门禁失败。
- **闭合更新**：U-P064c-10 / U-P064c-11 已于 2026-12-17 关闭（§12.8）；M6/M8/M5 路线①③不落码；**已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）**。

---

## 11. Step 8 一致性校验（2026-12-16 执行完毕）

> 执行时点：四份文档（RESEARCH_p064c / DESIGN_p064c / IMPL_p064c / 本文件）全部完稿后独立 pass 执行；机械校验探针 `%TEMP%\p064c_step8\check_consistency.py`（仓外 8 节脚本，工作目录仓内、`-B` 运行）；最终读数 **FAILS=0**。校验范围（Step 8 须核）：

- 四文档交叉一致：RESEARCH（E3 25 / E2 P01-P06 / S1-S30 / K-1..K-11 / G-1..G-12 / B-1..B-9 / U-P064c-1..11 + §8.2 裁决 + §3.168）↔ DESIGN（D-14 / INV-12 / 接口 18 / T-24 / L-10 / N-8 / R-8 / O-8 / 裁决映射）↔ IMPL（C-5 / S0-S4 / 接口 18 / T-24 / 低效 10 / DV-5 / N-8 / 版本核验 / §11 复用五节）↔ CHECKLIST（R8 / C5+DOC / INV12 / T24 / L10 / T-R10 / G9 / N8 / DOC5 / DV5）。
- 机械计数与算术：DESIGN 表行与 T 列表；IMPL 接口 18/低效 10/DV 5/N 8；CHECKLIST 匹配行；2014+24=2038；2013+24=2037（+1 skipped）；176+2=178；380+4=384；24=14+10；golden 25；lint 3 kept；lock exit 0。
- 术语一致（`TrialReturns` / `NeffEstimate` / `estimate_neff` / `compare_neff_estimators` / `deflated_sharpe_ratio_effective` / `NoRegretPolicy` / `NoRegretEnsembleResult` / `run_no_regret_ensemble` / `StrategyAllocatorPolicy` / `persist_returns` / `RETURNS_SIDECAR` 等）。
- 派生需求登记（`_validate_simplex` / `_normalize_json_parameters` / `_validate_kwargs` / 本地适配器辅助等私有辅助是否源自 DESIGN 已声明行为）、双向引用完整、断言延续（U-P064c-1..9 裁决与 U-10/11 未关闭状态）。

### 11.1 机械校验读数（8 节全 PASS）

| # | 检查节 | 读数 | 结果 |
|---|---|---|---|
| **V1** | 编号完整性 | DESIGN D14 / INV12 / L10 / N8 / O8 / R8 / T24 全齐；IMPL C5 / DV5 / N8 / T-1..T-24（行内散文形态）/ §7 低效 10 行 / §4 接口 18 行全齐；本文件 R8 / L10 / C5 / INV12 / T24 / T-R10 / G9 / N8 / DOC5 / DV5 全齐 | ✅ |
| **V2** | 接口 18 项对齐 | DESIGN / IMPL / 本文件三文档接口名逐项齐全；IMPL §4 接口表按节截取计数 18 行 | ✅ |
| **V3** | 目标终态算术 | 2038 / 178 / 384 三文档一致；collect 基线 2014 全部；T-R1..R9 合计 **137**；176+2=178 / 380+4=384 / 2014+24=2038 / 24=14+10 | ✅ |
| **V4** | 术语一致 | 17 个核心术语三文档齐全（`TrialReturns` / `NeffEstimate` / `estimate_neff` / `compare_neff_estimators` / `deflated_sharpe_ratio_effective` / `NoRegretPolicy` / `NoRegretEnsembleResult` / `run_no_regret_ensemble` / `StrategyAllocatorPolicy` / `ALLOWED_ALLOCATOR_TYPES` / `persist_returns` / `RETURNS_SIDECAR` / `CalibrationError` / `li_ji` / `participation_ratio` / `allow_pickle=False` / `snapshot_returns`）；`compute_trial_stats` 仅 RESEARCH/IMPL 出现——本文件以行为口径表述（不改契约名），可接受 | ✅ |
| **V5** | 互引与断言延续 | D/I/C 互引链 + RESEARCH_p064c → D/I/C 三链接 + RESEARCH_p064 §1.4 四文档链 + PROGRESS 四文档+supplement 链；U-P064c-1..9 裁决承接（DESIGN §8.2 + §1.3）；U-10/11 未关闭表述；supplement S18/S30/Q1 被 DESIGN 引用；Step 4 P3 落回承接（approx/不跨 seed）；Step 6 P3 落回承接（tmp_path 首参/语义一致/DV-3） | ✅ |
| **V6** | 派生需求登记 | 13 个私有辅助均 IMPL §3 声明：core 侧 `_validate_simplex` / `_normalize_json_parameters` / `_require_real` / `_require_non_bool_int` / `_validate_ts_index` / `_coerce_return_matrix` / `_validate_return_matrix` / `_validate_neff_args` / `_correlation_matrix` / `_estimate_neff_from_corr` / `_estimate_onc_k` / `_silhouette_from_distance`（12）+ agents 侧 `_validate_kwargs`（1）；另有常量 `_WEIGHT_SUM_TOL=1e-6`、`_SIDECAR_KEYS`；DESIGN 未逐名声明——属 DESIGN 已声明行为的实现细节（派生需求），登记于此 | ✅ |
| **V7** | 预填禁令（RULE-1） | 本文件 §2-§9 零 ✅ 预填、§10/§10.1/§12 占位；IMPL §12 已回填 Step 6（复审确已执行，合法） | ✅ |
| **V8** | 头部目标终态行抽查 | DESIGN「若按本设计落码」/ IMPL「若按本实施落码」/ 本文件「若按 IMPL 落码」标签措辞略异，数值集一致（2038 / 2037+1 / 178 / 384），语义等价非缺陷 | ✅ |

### 11.2 一致性发现与落回（3 项，全 P3 级，已闭环）

| # | 发现 | 甄别 | 落回 | 复验 |
|---|---|---|---|---|
| **F8-1** | 探针 v2 报「U-P064c-1..9 裁决承接」FAIL | **探针字符串错误**（非文档缺陷）：检查串用「裁决落回」，该词仅见于 RESEARCH §8.2；DESIGN §8.2 实际标题为「采纳补充调研修订建议」 | 探针检查串修正为（U-P064c-1..9 / U-P064c-9 / B-8b / 采纳补充调研修订建议）；**文档零改** | 重跑 PASS |
| **F8-2** | 探针 v2 报「U-10/11 未关闭表述」FAIL | **真实缺口**：本文件头部/上游行缺 U-P064c-10/11 状态注记（仅 §11 占位含「未关闭」） | 本文件头部上游行追加「**U-P064c-1..9 已裁决采纳修订建议、U-P064c-10/11 留设计约束承接未关闭**」 | 重跑 PASS |
| **F8-3** | 探针 v2 报「Step 4 P3 落回承接（approx/不跨 seed）」FAIL | **真实措辞不一致**：DESIGN T-5「不作跨 seed 硬断言」vs IMPL/本文件「不跨 seed 硬断言」 | DESIGN T-5 统一为「不跨 seed 硬断言」并附措辞统一注记；DESIGN §13 P3-1 历史记录保留原文不改 | 重跑 PASS |

### 11.3 放行判定

- **Step 8 一致性校验 PASS**：0 P1 / 0 P2 / 3 P3（F8-1..F8-3）全落回闭环；机械校验 8 节全 PASS、FAILS=0。
- **放行 Step 9 TDD 落码**：按 IMPL S0-S4 落 C-1..C-5（T-1..T-24）；G1..G9 与 T-R 实测读数回填 §10（RULE-1）。

---

## 12. Step 10 审查验收（2026-12-16 执行完毕）

> **审计形态**：独立只读 general-purpose 子代理（同会话同基座，**非异构**如实披露）；审计者**只标记、不改实现**，修复由实现者执行后复跑（§10.1）。审计者自写探针仅落 `%TEMP%\p064c_step10\`（`probe_step10.py` / `probe_step10_b.py` / `probe_step10_c.py` / `full_pytest.txt`，仓内零写入）；未读实现者修复前探针目录。**证据留存披露**：该临时目录已被系统临时文件策略清理（现仅存实现者修复探针 `%TEMP%\p064c_step10_fix2\probe_fix.py`），审计者读数已逐项转录于 §12.1 / §12.3，原始脚本不可再复核。
> **结论**：**PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**——P2-1/P2-2 与 P3-1..P3-5 落回（代码 + 测试 + 契约回写），P3-6..P3-8 文档化处置；修复后全门禁复跑绿（§10.1）。

### 12.1 ADD 四阶段结论

| 阶段 | 结论 | 要点 |
|---|---|---|
| **Phase 0** Spec 质量门 | PASS | 四文档（RESEARCH / DESIGN / IMPL / CHECKLIST）结构、编号与目标终态算术自洽；Step 8 机械校验 FAILS=0 可复现 |
| **Phase 1** 完整性 | PASS-WITH-COMMENTS | C-1..C-5 全部落盘、接口 18 项齐、T-1..T-24 齐（14+10）；P3-5 指出设计独有约束缺测试 |
| **Phase 2** 忠实度 | PASS-WITH-COMMENTS | 门禁独立重放全部一致（collect 2038 / 本批 24 / 全量 2037+1 skipped 429.09s / black 384 / lint 3 kept / lock exit 0 / 覆盖 93%·100% / golden 25）；P2-1 / P2-2 为**实现与设计条文不符**（日期索引语义、`li_ji` 整数阶跃） |
| **Phase 3** 必要性 | PASS | 无越界实现（M6/M8/路线①③零符号）；N-1..N-8 改动面守卫全过；P3-4 指出适配器归一化改写了 manager 入参类型 |
| **Phase 4** 语义 | PASS-WITH-COMMENTS | P3-1 / P3-2 / P3-3 为语义边界（读侧 dtype、bool 静默转换、结果可变性承诺）；P3-6..P3-8 为断言形态与文档口径 |

### 12.2 RULE-5 定点复审

- **P2-1 修复方案**：定点复核 `_validate_ts_index` 拒绝范围——修复后探针 6 类（`int list` / `float list` / `RangeIndex` / `Int64Index` / `bool list` / `np.int64 array`）全拒，`DatetimeIndex` 与日期字符串仍接受；**2026-12-17 复核补漏**：`object` 容器内数值/布尔（`np.array([1,2], dtype=object)` / `pd.Index([1,2], dtype=object)` / `np.array([True,False], dtype=object)` / object 索引 Series）此前仍被静默 epoch ns，现已拒绝并增 T-8/T-9 用例（§12.7）。
- **P2-2 修复方案**：定点复核 `_snap_eigenvalues` 容差与方向——退化全同相关 `T=8/20/60/120` 与逐行完全共线均 → `1.0`；单位阵 → `4.0`；ρ=0.9 / ρ=0.5（非整数特征值）不受吸附影响；方向核验（2026-12-17）：吸附使 `Σf` 单调不增（`1.9999999999999998 → 1.0`），是还原精确公式值而非保守化（`n_eff` 越大 DSR 越低，原噪声放大实为过度惩罚 DSR）。
- **P3-3 处置**：独立探针证实 pandas 3.0 CoW 下 `setflags(write=False)` **不阻止** `DataFrame` 写入 → 采纳「撤回只读尝试 + 文档化边界」，不再追求不可达的冻结语义。

### 12.3 取证矩阵（E1–E5）

| 等级 | 内容 |
|---|---|
| **E1** 本地实跑 | 审计者独立重放门禁：collect **2038** / 本批 **24 passed** / 全量 **2037 passed + 1 skipped（429.09s）** / black **384** / lint **3 kept, 0 broken** / `uv lock --check` exit 0 / 覆盖率 **93% · 100%** / golden **25**；实现者修复后复跑见 §10.1（24 passed / 2037+1 skipped 317.94s / T-R 137 / 探针 OK=33·BAD=0） |
| **E2** 外部锚点 | Li & Ji 2005（*Heredity* 95(3):221-227，DOI `10.1038/sj.hdy.6800717`）公式 `Meff = Σ f(|λ|)`、`f(x)=I(x≥1)+(x−floor x)`；pandas 将数值输入 `DatetimeIndex` 解释为 epoch ns 的行为；sklearn `KMeans(n_init=1, random_state=int)` 语义 |
| **E3** 仓内既有事实 | `agents/strategy_allocator.py:752-796`（`allocators.get(..., FTRLAllocator)` 静默回退、`inspect.signature` 过滤 kwargs）、`:567`（thompson 全局 `np.random`）、`:806-839`；`core/trials.py` DSR/PSR/SR0 公式；`core/trial_ledger.py:127-134` ddof=0；`tests/test_p055_runtime.py:209-211` skip 条件 |
| **E4** 静态 / 机械 | AST 静态守卫 T-21；N-1..N-8 grep/diff 读数；`git diff --numstat`（`+7/−0`、`+18/−0`）；black / lint / mypy 机械读数 |
| **E5** 未重放（**禁止进入结论**） | 全量覆盖率（`--cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85`）未重采；外部文献原文付费墙未回读（仅公式层引用）；**异构模型复审未执行**（同会话同基座） |

### 12.4 发现清单与落回（0 P1 / 2 P2 / 8 P3）

| 编号 | 级别 | 发现（独立取证） | 处置 |
|---|---|---|---|
| **P2-1** | P2 | 非日期索引被 pandas 静默解释为 1970 epoch ns（与 DESIGN §3.1「非日期索引 → 报错」自相矛盾） | 代码 `_validate_ts_index`（数值/布尔索引拒绝）+ T-8/T-9 + DESIGN §3.1 消歧 |
| **P2-2** | P2 | `li_ji` 在（近似）整数特征值处阶跃，退化输入 `n_eff` 被静默放大近 1（实测 T=20/60 全同 → `1.9999999999999998`；原 T-3 仅靠 T=8 舍入侥幸通过） | 代码 `_snap_eigenvalues`（容差 `1e-9`，`Σf` 单调不增、还原精确公式值，公式不变）+ T-3 跨 T 加固 + DESIGN §3.2 / IMPL §3.2；**方向表述复核订正见 §12.7** |
| **P3-1** | P3 | 读侧不强制存储 dtype（`int32` / `datetime64[s]` / `float32` 被静默接受） | `read_trial_returns` 强制（`int64` 0-d / `datetime64[ns]` / `float64` 2D）+ T-11 + DESIGN §3.4 / IMPL §3.4 |
| **P3-2** | P3 | bool 混入 / object 含 bool 被静默转数值 | `_reject_bool_elements` 逐元素拒绝 + T-8/T-9 + DESIGN §3.1 |
| **P3-3** | P3 | 结果对象内部可变（冻结承诺不可达） | 撤回只读尝试 + 代码注释与 DESIGN §3.6 文档化边界 |
| **P3-4** | P3 | 适配器向 manager 传 JSON 归一后 kwargs（`tuple`→`list`） | 传**原始 kwargs 深拷贝** + T-20 `__init__` spy + DESIGN §3.7 / IMPL §3.6 |
| **P3-5** | P3 | 设计独有约束缺测试（写失败 tmp 清理 / ONC `random_state` 公式 / 退化单簇 / 读侧 dtype） | 补 T-3 / T-5 / T-10 / T-11；两项**不可达防御分支**如实披露（不造测试） |
| **P3-6** | P3 | 20 处构造性 / 恒真断言 | 保留为不变式文档化断言（不改断言、不弱化） |
| **P3-7** | P3 | §10 G3「1 skip 为既有 numba `importorskip`」归因错误 | 已订正为 `tests/test_p055_runtime.py`（需 `P054_TEST_REDIS_URL`；numba 在场且 7 passed） |
| **P3-8** | P3 | DESIGN §2 / IMPL §1 预估规模与实测偏差未回写 | 已补实测规模注记（771 / 154 / 919 / 867 行；`+7/−0`、`+18/−0`） |

### 12.5 诚实披露

- **非异构**：审计者与实现者同会话同基座；独立性靠「只读 + 独立探针 + 独立门禁重放」保障，**未做异构模型复审**（E5）。
- **不可达防御分支**：`participation_ratio` 分母非正（`corr` 对角恒为 1 ⇒ `Σλ² > 0`）、`run_no_regret_ensemble` 组合收益非有限（simplex 权重 + 有限输入 ⇒ 凸组合有界）——如实披露为不可达，不造测试。
- **P3-3 边界**：结果对象仅承诺**输入隔离**，不承诺自身不可变（pandas 3.0 CoW）。
- **复核补丁（2026-12-17）**：审查意见复核发现原落回中 2 处需订正/补漏——① P2-2 方向表述错误（`n_eff` 越大 DSR 越低，吸附是还原精确公式值、非保守化）；② P2-1 残余 `object` 容器数值/布尔索引仍静默 epoch。已修复并复跑，详见 §12.7。
- **闭合更新**：U-P064c-10 / U-P064c-11 已于 2026-12-17 关闭（§12.8）；**已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）**。

### 12.6 放行判定

**PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3；P2/P3 全落回或文档化处置）+ 修复后全门禁复跑绿（§10.1）→ P-064c 十步流程完结**。后续动作待用户显式授权：提交（DOC5）。复核补丁（§12.7）后上述结论不变。

### 12.7 审查意见复核（2026-12-17）

> 用户指令「复核审查意见」。对 §12 每条审查意见与落回逐项复核（读码 + 仓外探针 `%TEMP%\p064c_step10_fix2\probe_rereview.py`，仓内零临时文件）。**结论：原独立审查意见成立**（0 P1 / 2 P2 / 8 P3 与处置方向正确），但原落回中发现 **2 处需订正/补漏**，已闭环：

| 编号 | 类型 | 复核发现 | 处置 |
|---|---|---|---|
| **R-1** | 方向表述错误（文档 + 代码 docstring） | 原回写称 `li_ji` 噪声放大 `n_eff`「使 DSR 偏不保守」「吸附方向恒为保守侧」——方向说反。探针实测 DSR 随 `n_eff` 增大而减小（`n_eff=1/2/4`、`n_trials=4`、`sigma=0.05`、250 期夹具 → `0.997094 / 0.990726 / 0.973873`）；故噪声抬高 `n_eff` 是**过度惩罚 DSR**；`_snap_eigenvalues` 使 `Σf` 单调不增（`1.9999999999999998 → 1.0`），是还原 Li-Ji 精确公式值，**非保守化** | 订正 `core/calibration.py` `_snap_eigenvalues` docstring、DESIGN §3.2/§14、IMPL §3.2/§13、CHECKLIST §12.2/§12.4、CODE_WIKI §13.6、CHANGELOG、PROGRESS/RESEARCH 状态行；**公式与代码行为零变更** |
| **R-2** | P2-1 残余漏 | `object` dtype 数值/布尔索引（`np.array([1,2,3], dtype=object)` / `pd.Index([1,2,3], dtype=object)` / object 索引 Series）此前未被 `kind in ("i","u","f","b")` 覆盖，仍被 pandas 静默解释为 1970 epoch ns（探针复现 `1970-01-01 00:00:00.000000001`） | `_validate_ts_index` 补：`kind == "O"` 且元素含 `bool`/数值 → `CalibrationError`（数值 kind 并入 `complex`）；T-8 增 3 类 object 用例、T-9 增 object 索引 Series 用例；合法日期（`DatetimeIndex` / 日期字符串 / `datetime.date` 对象）仍接受 |

- **其余审查意见复核无新问题**：P3-1（读侧 `int64`/`datetime64[ns]`/`float64` 强制 + T-11 5 类）、P3-2（`_reject_bool_elements` + T-8/T-9）、P3-3（输入隔离 + 可变边界文档化）、P3-4（manager 原始 kwargs 深拷贝 + T-20 spy）、P3-5（T-3/T-5/T-10/T-11 与两项不可达分支披露）、P3-6..P3-8（断言保留 / skip 归因 / 规模回写）均与代码与探针一致；另实测 `tests/test_p055_runtime.py` → `7 passed, 1 skipped`（skip 位于 `:211`，需 `P054_TEST_REDIS_URL`），**确认 P3-7 归因正确**。
- **复核探针**：`probe_rereview.py` → **OK=11 / BAD=0**（object 容器 5 类拒绝 + 合法日期 3 类接受 + DSR 单调性 + `Σf` 不增 + snapped `n_eff=1.0`）。
- **复核后复跑（E1）**：
  - 本批：`24 passed, 14 warnings in 29.02s`（覆盖率复跑 `24 passed in 36.56s`）✅
  - 覆盖率：`core/calibration.py` **514 stmts / 30 miss / 94%**；`agents/calibration_adapter.py` **98 / 0 / 100%**；TOTAL **612 / 30 / 95%** ✅
  - collect：`2038 tests collected in 3.99s` ✅
  - 全量：`2037 passed, 1 skipped, 429 warnings in 322.28s (0:05:22)`（唯一 skip = `tests/test_p055_runtime.py`，已实测确认；numba 在场且 `tests/test_numba_jit_performance.py` 7 passed）✅
  - golden：`25 passed, 2013 deselected, 6 warnings in 17.21s`；T-R：`137 passed, 93 warnings in 105.27s` ✅
  - mypy：as-is 仅既有 `core/engine_v3_vector.py:94` `no-redef`（零 diff、非本批引入）；无 numba 基线口径 **`Success: no issues found in 178 source files`**（numba 已恢复 0.68.1）✅
  - black **384 files would be left unchanged**、lint **3 kept, 0 broken**、`uv lock --check` exit 0 ✅
- **终态行数**：`core/calibration.py` **771**（+9）、`agents/calibration_adapter.py` **154**、`tests/test_p064c_calibration.py` **919**（+7）、`tests/test_p064c_ensemble.py` **867**；`core/trial_ledger.py` +7/−0、`batch_backtest/engine.py` +18/−0 未变；改动面仍为 6 M + 9 ??（HEAD `25c4ab2`，**未提交**）。
- **结论**：原独立审查意见（PASS-WITH-COMMENTS，0 P1 / 2 P2 / 8 P3）**成立且维持**；复核补丁仅订正回写表述与补 P2-1 残余，不改变契约、接口、测试编号与门禁目标；U-P064c-10/11 已于 2026-12-17 关闭（§12.8）；已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）。

### 12.8 U-P064c-10/11 关闭与提交（2026-12-17，用户指令「提交并关闭 U-P064c-10/11」）

> 本小节记录 U-P064c-10/11 的最终关闭与提交状态；§11/§12 历史记录中的「未关闭/提交待授权」均为当时状态，不复改历史。

| # | 关闭状态 | 关闭依据（终态证据） |
|---|---|---|
| **U-P064c-10** | **已关闭（2026-12-17）** | 零新依赖（`pyproject.toml`/`uv.lock`/`.github/` 零 diff，无 `arch`/`pyarrow`/`fastparquet`）；成本已披露（DESIGN §3.2 Q1/Q2）；新测试独立 2 文件 24 例 + 低规模合成夹具；门禁终态 collect **2038** / 全量 **2037 passed + 1 skipped**（322.28s）/ mypy **178·0**（无 numba 基线口径；as-is 仅既有 `core/engine_v3_vector.py:94`）/ black **384** / lint **3 kept** / lock exit 0 / 覆盖 **94%·100%** / golden **25** 零重录（§10.1/§12.7） |
| **U-P064c-11** | **已关闭（2026-12-17）** | 不改 P-064a/b 既有契约（`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py`/`core/trials.py` 等零 diff；`NestedReport`/`FoldEvidence`/`ReleaseGate`/`ConfirmationLedger`/`HypothesisSpec` 零改）；M4 sidecar 从 `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；M5 共享 `read_trial_returns`/直接矩阵；未使用 `NestedReport` 逐折 `pv`；旧观察项 U-P064a-1/O-P064a-3/O-P064b-1..5 保持原状态（不夹带修复） |

- **提交与推送**：2026-12-17 用户指令「提交并关闭 U-P064c-10/11」授权提交，随后用户指令「推送到远程」授权推送；提交 `8951e12`（`feat(p064c)`，15 files +5524/−2，含 C-1..C-5 + 文档 + 复核补丁 + 关闭记录，HEAD `25c4ab2` 之后），推送 `origin/master`（`0097f7a..8951e12`）。
- **闭合状态**：U-P064c-1..9（2026-12-16 裁决）+ U-P064c-10/11（2026-12-17 关闭）全部闭合；P-064c 十步流程闭环完成。

### 12.9 P-064c 收口 T3（2026-12-17，用户指令「先执行 T3 台账收口」，纯文档）

- **范围**：推送状态回写（提交 `8951e12`，推送 `origin/master` `0097f7a..8951e12`）；`PROGRESS §1.4` 紧跟 P-064c 行新增 **O-P064c-1..8**（均观察/P3，逐项对应 DESIGN §10 O-1..O-8）；伞形项 `U-P051b-11` 与 `P-064` 标记 done（三批 `eefb781`/`0097f7a`/`8951e12` 全部落地并推送）；`O-P062-5` 更新为「pending / 部分承接」（P-064c M4 核心能力已交付，`evaluate_trials`/声明接线待 B-7b）；台账记录见 `PROGRESS §3.169`。
- **边界与证据**：零代码 / 零测试 / 零门禁 / 零依赖（纯文档 9 文件；未跑门禁，E5 披露；锚点 @`8951e12`）。
