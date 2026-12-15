# CHECKLIST — P-062：search 自动登记 + trial ledger

> **批次**：P-062（承接 U-P051b-8 的 O-1 / O-2）
> **日期**：2026-12-15
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 7：本清单落盘（DoR **R1..R11 全部实测**）；Step 8 一致性校验 **PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 1 P3 当轮落盘：DESIGN §9 补列 O-9 真值源；读数见 §11）；Step 9 TDD 落码（S0-S4 红 `exit 2 / 1 error / 0 collected` → 绿 **16 passed**，读数见 §7）；**Step 10 批次关闭**（ADD 四阶段全 PASS / RULE-5 **0 P1 / 2 P2 / 5 P3** 当轮落盘 + 验证轮 S10-F1/S10-F2 修复后 **16 passed / 1974+1 / 173·0 / 373** 终态复跑；feat `773d1b9` → CI run `49576717858` 六 job 全绿；读数见 §12）。
> **上游**：[RESEARCH](RESEARCH_p062_search_trial_registration.md)（Step 2 **PASS-WITH-COMMENTS** 0 P1 / 2 P2 / 4 P3 全落回，§11）/ [DESIGN](DESIGN_p062_search_trial_registration.md)（Step 4 **反方复审 PASS-WITH-COMMENTS** 0 P1 / 6 P2 / 6 P3 全落回，§12）/ [IMPL](IMPL_p062_search_trial_registration.md)（Step 6 **PASS-WITH-COMMENTS** 0 P1 / 3 P2 / 4 P3 当轮落盘，§12）
> **基线（`b10fa63`；Step 7 现场实测）**：collect **1959**（4.50s）/ mypy **172 files 0** / black **371 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` **exit 0**（Resolved 124）/ `-k golden` **25 passed**（1934 deselected，18.01s）/ 全量 **1958 passed + 1 skipped**（批次基线）/ 覆盖率 **90.42%**（批次基线）
> **目标终态**：collect **1975**（+16）；全量 **1974 passed + 1 skipped**；mypy **173 files 0**；black **373 unchanged**（371 + 2 新 `.py`）；lint 3 kept；lock exit 0；coverage **≥85%** 且 `core/trial_ledger.py` **≥95%**；本批 **16/16**；T-R1..T-R8 全绿；golden **25** 零 diff；CI **6 job**。
> **契约**：SPEC_PROCESS L137（每项写 **DoR / DoD**；**禁止无证据的 ✅**）｜L138（Step 8 机械校验器，读数必须贴）｜L140（Step 10 取证矩阵 E1-E5）

---

## 1. DoR（进入 Step 9 前置）

> 本节 11 项在**本文件落笔前逐条实跑**，读数即时贴入；不依赖上一步的转述。

- [x] **R1** 四文档链齐全且互引完整：RESEARCH（E3 **16** 条 / E2 探针 P01..P04+P03b / S1..S7 / K-1..K-6 / G-1..G-10 / B1..B6 / U-1..U-8）→ DESIGN（D-1..D-14 / INV-1..INV-12 / T-1..T-16 / L1..L10 / R-1..R-6 / N-1..N-8 / O-1..O-8）→ IMPL（C-1..C-7 / S0-S4 / T-R1..T-R8 / G1..G9 / DV-1..DV-4 / 低效排除 **12 行** / §13 映射 **52 项**）→ 本 CHECKLIST。**证据（E1）**：`git status --porcelain` = 1 `M`（PROGRESS）+ 3 `??`（RESEARCH / DESIGN / IMPL），本文件落盘后 4 `??`；四表头互引成立。
- [x] **R2** RESEARCH Step 2 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 4 P3）全落回 §11；P2-1（TSP 原文 `docs/mining.md` 不在仓内 → S7 由 T1 降 T3、K-5 降级）与 P2-2（manifest `run_id` 漂移 → D-10）均已改判。**证据（E3）**：RESEARCH §11 问题清单与落回状态。
- [x] **R3** DESIGN Step 4 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 6 P2 / 6 P3）全落回 §12.1（C-1 内存预算 / C-4 sanitize / C-5 schema 统一 / C-6 `n_success_but_invalid` / C-7 错误归类 / C-9 factors 路径绝对重设 + 6 项 P3）；覆盖缺口 10 项并入既有 16 例；归因扭曲 0。**证据（E3）**：DESIGN §12.1 / §12.2。
- [x] **R4** IMPL Step 6 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 3 P2 / 4 P3）当轮落盘（F-1 backfill 扁平 schema / F-2 失败 attempt 占行 / F-3 R 编号跨映射 + F-4 import 补齐 / F-5 L 行映射 / F-6 映射计数 52 / F-7 措辞备查）。**证据（E3）**：IMPL §12.2。
- [x] **R5** 无未决 P1/P2：U-1..U-8 全部裁决为 D-1..D-14（RESEARCH §8 → DESIGN §8）；DV-1..DV-4 已预登记（IMPL §9）；**O-1..O-9 已登记**（O-9 系 IMPL §8 增补编号，Step 8 已补列 DESIGN §9 真值源，见 §11 F-S8-1）。**证据（E3）**：DESIGN §8/§9；IMPL §8/§9。
- [x] **R6** 基线读数**本批实测复核**（2026-12-15，Step 7 现场）：collect **1959**（4.50s）/ mypy **172 files 0** / black **371 unchanged** / lint **3 kept, 0 broken** / lock **exit 0**（Resolved 124，11ms）/ golden **25 passed**（1934 deselected，18.01s）/ T-R1 **6 passed**（3.12s）/ T-R2 **16 passed**（10.61s）/ T-R3 **10 passed**（9.24s）/ T-R4 **13 passed**（11.49s）/ T-R5 **4 passed**（6.47s）/ T-R6 **11 passed**（12.04s）/ T-R7 **9 passed**（1.90s）/ T-R8 **9 passed**（5.91s）。**证据（E1）**：本节读数逐条来自落笔前命令输出；全量 1958+1 与覆盖率 90.42% 取批次关闭（`b10fa63`）读数，本批未重跑（成本理由明示）。
- [x] **R7** 落码前现场：HEAD **`b10fa63`**；工作树 = 1 `M`（`docs/PROGRESS.md`）+ 3 `??` 文档，**零源码改动**；本文件落盘后 = 4 `??`。**证据（E1）**：`git log --oneline -1` + `git status --porcelain`。
- [x] **R8** 落码目标文件不存在（无覆盖风险）：`tests/test_p062_search_trial_registration.py` → **False**；`core/trial_ledger.py` → **False**。**证据（E1）**：`Test-Path` 实测。
- [x] **R9** 零新增依赖：`pyproject.toml` / `uv.lock` 零 diff 计划；`uv lock --check` **exit 0**；IMPL §11 版本核验表 13 项 API（`np.std(ddof=0)` / `np.isfinite` / `np.generic` / `np.ptp` / `dataclasses.fields` / `csv.DictWriter` / `hashlib` / `json` / `re` / `datetime.fromisoformat` 往返 / `Path.replace` / `timezone.utc` / `itertools.product`）Step 6 实测全部存在，**3.11 下限无违规**。**证据（E1）**：命令输出 + IMPL §12.1 版本探针行。
- [x] **R10** 接口签名 + 回退点齐备：IMPL §4 共 **11 行**（三入口 / `_run_search` / `refresh_results` / `build_manifest` / `TrialLedger` 四方法 / `compute_trial_stats` / `data_fingerprint` / `param_fingerprint` / `sanitize_token`），每行含回退动作；§3 另列 R-1..R-8；低效排除表 **12 行非空**。**证据（E1）**：IMPL §4 / §8 计数（7 C / 11 R 行 / 8 T-R / 9 G / 4 DV / 12 排除）。
- [x] **R11** 契约锁处置已裁决且**破锁面 = 0**：L1..L10 全部「保持」；本批**不改任何既有测试文件**（C-1..C-7 中仅 C-5 为新增测试，C-6/C-7 为文档）。与 U-P051b-8（4 处破锁）不同，本批无断言改动面。**证据（E3）**：IMPL §1 改动清单 + DESIGN §6 L 表处置列。

---

## 2. DoD（批次关闭条件；Step 9/10 回填）

- [x] **D1** `core/trial_ledger.py` 落地：四个状态常量（`SEARCH_STATUS` / `TRIAL_STATUS` / `ERROR_KINDS` / `BACKFILL_STATUS`）+ 三文件常量 + `utc_now_iso` / `sanitize_token` / `_sha256_file` / `_normalize` / `data_fingerprint` / `param_fingerprint` / `compute_trial_stats` + `SearchOptions` / `TrialRecord` / `SearchSummary` + `TrialLedger`（重复检测 / `append` / `records` / `finalize` 原子写 / `_write_csv`）。**DoD**：T-1..T-5 + T-16 通过；`core/trial_ledger.py` 覆盖率 **≥95%**。**证据形态**：E1 + E2。
- [x] **D2** 两阶段搜索编排：三入口 `search` 关键字（默认 `None` 零行为）+ `_run_search`（指纹 → search_id → 首遍执行 → 汇总 → 回填 → finalize）+ `_apply_params`（返回未命中键）+ `_prepare_trial_config`（绝对重设 output_dir）+ `_manifest_snapshot` + `last_search`。**DoD**：T-6..T-10 / T-13 / T-15 通过；T-R1 **6 passed** 零改动。**证据形态**：E1。
- [x] **D3** 引擎回填 seam：`refresh_results(*, trials_context=None)` 公开方法 + manifest 三元组（`_manifest_run_id` / `_manifest_started_at` / `_manifest_finished_at`）保存复用，`run()` 开头重置。**DoD**：T-11 / T-12 通过；T-R3 **10** / T-R4 **13** 全绿。**证据形态**：E1。
- [x] **D4** `core/manifest.py` 加法式 `run_id: str | None = None`（默认 `uuid4()` 不变）。**DoD**：T-R7 **9** / T-R8 **9** 全绿（含 `test_manifest.py:134` 默认唯一锁）。**证据形态**：E1。
- [x] **D5** 新测试文件 16 例落地且红→绿两读数在案。**DoD**：S1 红（`ModuleNotFoundError` / exit 2）→ S3 **16 passed**。**证据形态**：E1 + F5。
- [x] **D6** 契约锁零破锁：L1..L10 全保持、既有测试文件零断言改动。**DoD**：§5 全绿 + T-R1..T-R8 全绿 + `git diff --name-only b10fa63 -- tests/` 仅含新测试文件。**证据形态**：E3。
- [x] **D7** 回归零扩散：T-R1..T-R8 全绿；golden **25 passed** 且 `tests/golden/` 零 diff。**DoD**：§4 T-R 表全绿 + `git diff -- tests/golden/` 空。**证据形态**：E1。
- [x] **D8** 门禁 G1..G9 达目标读数（§6）。**DoD**：九项全达标。**证据形态**：E1（原始输出）。
- [x] **D9** 范围守卫 N-1..N-8 机械成立（IMPL §10 命令）。**DoD**：命令全空 / 零命中。**证据形态**：E1。
- [x] **D10** 文档同步 DOC1..DOC4 + PROGRESS 关闭 + CI 六 job 全绿。**DoD**：§8 全勾。**证据形态**：E1（commit hash / CI run id）。**证据（E1）**：feat `773d1b9` + run `49576717858` 六 job success（§12.4）。

---

## 3. 改动验收（C-1..C-7）

| ID | 改动 | DoR（依据） | DoD（通过条件 + 证据形态） | 状态 |
|---|---|---|---|---|
| **C-1** | **新建** `core/trial_ledger.py`（≈300 行） | IMPL §3.1；DESIGN §3.1 | T-1..T-5 + T-16；模块覆盖率 ≥95%；mypy 173·0；black | [x] |
| **C-2** | `batch_backtest/engine.py`：`search` 关键字 + `_run_search` + `_apply_params` + `_prepare_trial_config` + `_manifest_snapshot` + `last_search`（+175 / −18） | IMPL §3.2；DESIGN §3.2 | T-6..T-10 / T-13 / T-15；T-R1 **6 passed**（非 search 路径逐字不变） | [x] |
| **C-3** | `core/engine_v2.py`：`refresh_results` 公开 seam + manifest 三元组保存复用（+45 / −6） | IMPL §3.3；DESIGN §3.3 | T-11 / T-12；T-R3 **10** + T-R4 **13** 全绿 | [x] |
| **C-4** | `core/manifest.py`：`build_manifest(..., run_id=None)` 加法式（+3 / −1） | IMPL §3.4；DESIGN §3.4 | T-R7 **9** + T-R8 **9** 全绿；`run_id` 默认唯一锁不破 | [x] |
| **C-5** | **新建** `tests/test_p062_search_trial_registration.py`（16 例，≈580 行） | IMPL §5；DESIGN §5 | S1 红 → S2 部分绿 → S3 **16 passed** | [x] |
| **C-6** | `CHANGELOG.md` / `docs/CODE_WIKI.md`（DOC1 / DOC2） | IMPL §1 C-6 | §8 DOC1/DOC2 全勾 | [x] |
| **C-7** | `docs/PROGRESS.md`（台账行 + §3 段，DOC3 / DOC4） | IMPL §1 C-7 | §8 DOC3/DOC4 全勾 | [x] |

---

## 4. 测试验收（T-1..T-16 + T-R1..T-R8）

> **fixture**（IMPL §5）：`tests/_synth_fixture.py` 的 `write_price_fixture` / `write_factor` 造 20 交易日 × 4 标的；`BacktestConfig(data_dir=tmp, output_dir=tmp/"out", factor_files=["factor_value.pkl"], optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0), rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3), initial_capital=1e6)`；**真实引擎**（非 MagicMock）。

| ID | 用例 | DoR | DoD（通过条件） | 状态 |
|---|---|---|---|---|
| **T-1** | ledger 落盘与回读 | IMPL §5 | `append` 后 jsonl 一行；`records()` 逐字段相等；`finalize` 产 CSV 头 + summary **9 键** | [x] |
| **T-2** | 默认零行为（INV-1） | IMPL §5 | `search=None`：无 `trials.jsonl`/`summary.json`；产物仍在 `base`；声明 6 键默认；水印 `required=True` | [x] |
| **T-3** | 统计口径（INV-3） | IMPL §5 | 3 值（含 NaN）→ μ/σ 只按 2 个有限值；σ 与 `np.std(ddof=0)` **逐位相等** | [x] |
| **T-4** | 指纹（D-6） | IMPL §5 | 同参同数据同指纹；改参数 / 改数据内容 → 变；**缺失文件 → `<missing>` 参与 hash 不抛** | [x] |
| **T-5** | `search_id` 生成/覆盖/重复 | IMPL §5 | 自动 id 形态；显式 id 原样；重复（jsonl 或 summary 存在）→ `ValueError`；`resume=True` → `NotImplementedError` | [x] |
| **T-6** | 成功路径（N≥2，INV-4） | IMPL §5 | 2/2、7 键、`method="dsr"`、`corrected=True`、水印灭；**非法字符参数 → 目录安全 + results 键原始**；`run_all_factors` 薄委托 | [x] |
| **T-7** | 失败口径（INV-4） | IMPL §5 | 2/1；失败行 `error_kind="exception"`；`no_snapshots` 归类；`param_applied=False`；`summary.backfill` **两条**（失败 `failed` + 成功 `applied`，5 键逐键） | [x] |
| **T-8** | 不足/全失败/混合（INV-5/6） | IMPL §5 | `n_trials=1` → `insufficient_trials` + 水印留；全失败 → 无 trials 键 + `skipped_no_valid_trials`；混合 → `n_success_but_invalid=1` + `n_trials=0` + backfill `skipped` | [x] |
| **T-9** | 回填失败降级（INV-11） | IMPL §5 | `refresh_results` 抛错 → 原产物保留 + backfill `failed`；ledger 目录预置 jsonl → `ValueError`；未跑过 → `RuntimeError` | [x] |
| **T-10** | 产物隔离（INV-9） | IMPL §5 | `base/<sid>/<pid>/manifest.json` 各自参数正确；`isolate_outputs=False` → 产物在 base + ledger 同路径 | [x] |
| **T-11** | 回填保真（INV-7） | IMPL §5 | 回填前后 `run_id` / `timestamps` 逐字相同；两代 fingerprint 记录；`write_manifest=False` → 四字段 `None` | [x] |
| **T-12** | 幂等（INV-12） | IMPL §5 | 两次 refresh → trials 段 / 水印 / txt / manifest.trials 逐字相同；PNG **只断言存在**（内容豁免） | [x] |
| **T-13** | 单组合搜索（INV-6） | IMPL §5 | `n_attempts=1` → `none_single_trial` + `corrected=True` + 水印灭 | [x] |
| **T-14** | 契约锁回归（INV-8） | IMPL §5 | 五文件全绿；`report_data` 4 键；`additional_info` 除 `trials` 外键集不变 | [x] |
| **T-15** | 因子批登记 | IMPL §5 | `run_factors([...], search=...)` 2 条 record；产物 `base/<sid>/<factor>` | [x] |
| **T-16** | 零依赖 + 依赖方向（INV-10） | IMPL §5 | `pyproject` / `uv.lock` 零 diff；`trial_ledger` AST 无 `engine_v2` / `analytics` / `batch_backtest` import | [x] |
| **T-R1** | `pytest tests/test_batch_backtest.py -q` | 基线 **6 passed**（3.12s） | **6 passed**（零改动） | [x] |
| **T-R2** | `pytest tests/test_u_p051b_8_trials_multiple_testing.py -q` | 基线 **16 passed**（10.61s） | **16 passed** | [x] |
| **T-R3** | `pytest tests/test_a13_research_watermark.py -q` | 基线 **10 passed**（9.24s） | **10 passed** | [x] |
| **T-R4** | `pytest tests/test_o_a13_1_benchmark_link.py -q` | 基线 **13 passed**（11.49s） | **13 passed** | [x] |
| **T-R5** | `pytest tests/test_validation_declaration.py -q` | 基线 **4 passed**（6.47s） | **4 passed** | [x] |
| **T-R6** | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | 基线 **11 passed**（12.04s） | **11 passed** | [x] |
| **T-R7** | `pytest tests/test_a15_a21_a22_manifest_fingerprint.py -q` | 基线 **9 passed**（1.90s） | **9 passed**（`run_id` 关键字默认不变） | [x] |
| **T-R8** | `pytest tests/test_manifest.py -q` | 基线 **9 passed**（5.91s） | **9 passed**（`run_id` 默认唯一锁） | [x] |

---

## 5. 契约锁验收（L1..L10，DESIGN §6）

| # | 锁 | 位置 | DoR（处置） | DoD（验收证据） | 状态 |
|---|---|---|---|---|---|
| L1 | batch 6 例 | `tests/test_batch_backtest.py:59-105` | **保持**（`search` 默认 `None`） | T-R1 6 passed | [x] |
| L2 | 引擎 16 例 | `tests/test_u_p051b_8_trials_multiple_testing.py` | **保持**（判定 / 声明 / 报告语义不动） | T-R2 16 passed | [x] |
| L3 | 八行真值表 + per-run 无 banner | `tests/test_a13_research_watermark.py:107-134,151+` | **保持**（`corrected` 语义未变） | T-R3 10 passed | [x] |
| L4 | 基准链路 13 例 | `tests/test_o_a13_1_benchmark_link.py` | **保持**（零改动面） | T-R4 13 passed | [x] |
| L5 | 声明 10 键 / 6 键子字典 / 5 条限制 | `tests/test_validation_declaration.py:48,59,81` | **保持**（`core/validation.py` 零 diff） | T-R5 4 passed | [x] |
| L6 | manifest schema `"1.1"` + 键集 + run_id 默认唯一 | `tests/test_manifest.py:77-79,127-134,141`；`tests/test_a15_a21_a22_manifest_fingerprint.py` | **保持**（仅加法式关键字，默认仍 `uuid4()`） | T-R7 9 + T-R8 9 | [x] |
| L7 | `generate_report` 6 参数 | `tests/test_a13_research_watermark.py:215-222`；`tests/test_o_a13_1_benchmark_link.py:278-286` | **保持**（回填走 `_generate_results`） | T-R3 + T-R4 | [x] |
| L8 | `PerformanceAnalyzer.generate_report(self, output_dir)` | 同上两处 | **保持**（不改分析器签名） | T-R3 + T-R4 | [x] |
| L9 | golden `_MONEY_PATHS` | `tests/test_golden_baseline.py:23-44` | **保持**（batch / ledger 不在 golden 面） | G9 25 passed | [x] |
| L10 | collect / black / mypy 计数 | IMPL §7 | **增量可对账**（+16 例 / +2 文件 / +1 mypy 文件） | G1 / G4 / G5 | [x] |

> **破锁面 = 0 处**：本批不修改任何既有测试文件；L1..L10 全部「保持」，验收即回归（R11）。

---

## 6. 门禁（G1..G9）

| ID | 门禁 | 命令 | 目标 | 基线（Step 7 实测） | 状态 |
|---|---|---|---|---|---|
| **G1** | collect | `pytest tests/ --collect-only -q -p no:cacheprovider` | **1975**（1959+16） | **1959**（4.50s） | [x] |
| **G2** | 本批用例 | `pytest tests/test_p062_search_trial_registration.py -q` | **16 passed** | —（文件未建） | [x] |
| **G3** | 全量 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q -p no:cacheprovider` | **1974 passed + 1 skipped** | 1958 passed + 1 skipped | [x] |
| **G4** | mypy | CI 全串（`scripts/spec_runner_adapter.py:67`，`.venv` 解释器） | **173 files 0** | **172 files 0** | [x] |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **373 unchanged**（371 + 2 新 `.py`） | **371 unchanged** | [x] |
| **G6** | lint-imports | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** | **3 kept, 0 broken** | [x] |
| **G7** | lock | `uv lock --check` | **exit 0** | **exit 0**（Resolved 124） | [x] |
| **G8** | 覆盖率 | 仓外 `COVERAGE_FILE` + `--cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **≥85%**；`core/trial_ledger.py` **≥95%** | 90.42%（批次基线） | [x] |
| **G9** | golden | `pytest tests/ -k golden -q` | **25 passed**，`tests/golden/` 零 diff | **25 passed**（1934 deselected，18.01s） | [x] |

> **执行纪律**：G5 用锁定版 black（`.venv` 内 26.10.1，门禁口径 26.5.1，读数同口径）；G8 的 `COVERAGE_FILE` 指仓外 + `-p no:cacheprovider`；G3/G8 需 `MPLBACKEND=Agg`；G4 必须用与 CI 相同的 22 个路径参数（不得裁剪面）。

---

## 7. 红→绿证据（TDD；Step 9 执行，F5 两读数）

> **本节点 Step 7 不预填**（RULE-1）。Step 9 落码时按下表逐行回填命令 + 原始读数，证据根目录：`%TEMP%\p062_step9\`（仓外，零污染工作树）。

| 阶段 | 动作 | 目标读数 | 实测（2026-12-15） |
|---|---|---|---|
| **S0** | 现场记录：HEAD / 工作树 / collect | HEAD `b10fa63`；4 文档 + 0 源码；collect **1959** | HEAD `b10fa63`；1 `M`（PROGRESS）+ 4 `??` 文档；collect **1959**（4.75s） |
| **S1 红** | **仅落 C-5**（新测试文件） | `collection error`：`ModuleNotFoundError: No module named 'core.trial_ledger'`（1 error / 0 collected，exit 2） | **1 error / 0 collected / exit 2**：`ModuleNotFoundError: No module named 'core.trial_ledger'`（4.19s） |
| **S2 部分绿** | **仅落 C-1**（ledger 纯函数 + 类） | T-1..T-5 转绿；T-6..T-16 仍红 | **4 passed / 12 failed**（T-1 / T-3 / T-4 / T-16 绿；T-2 与引擎接线 11 例红，9.94s） |
| **S3a** | 落 C-2 / C-3 / C-4 | 新文件 **16 passed** | 首发 15 passed / 1 failed（T-8(b) 断言 `backfill == {}` 与 F-2 冲突，改「2 条 failed」后绿）→ **16 passed**（71.20s）；black 归一后复跑 **16 passed**（75.48s） |
| **S3b** | 回归五文件（L1..L10 锁） | 6 / 16 / 10 / 13 / 4 全绿 | **6 / 16 / 10 / 13 / 4 全绿**（45 passed 26.01s + 33 passed 22.21s；单独复跑 T-R1 6 passed 4.09s / T-R2 16 passed 13.15s） |
| **S3c** | 锁定版 black 归一化 | **373 unchanged** | 归一前 `1 file would be reformatted, 372 unchanged`（新测试文件）→ `black tests/test_p062_...py` 后 **373 files would be left unchanged** |
| **S4** | G1..G9 + T-R1..T-R8 | 目标见 §6 / §4 | **G1 1975 / G2 16 passed / G3 1974 passed + 1 skipped（327.04s）/ G4 173 files 0 / G5 373 unchanged / G6 3 kept, 0 broken / G7 exit 0 / G8 90.52% + trial_ledger 95%（1973 passed + 1 skipped + 1 deselected，396.41s）/ G9 25 passed（1950 deselected，20.79s）** |

---

## 8. 文档同步验收（DOC1..DOC4；Step 9/10 时点）

| # | 文档 | 内容要求 | 证据形态 | 状态 |
|---|---|---|---|---|
| **DOC1** | `CHANGELOG.md` | 新增 P-062 段落：`core/trial_ledger.py` / 三入口 `search` / `refresh_results` / `build_manifest` 关键字；默认零行为声明 | E1（文件 diff） | [x] |
| **DOC2** | `docs/CODE_WIKI.md` | `core/trial_ledger.py` 模块条目 + 三入口调用示例 + 与 `core/trials.py` 的层次关系（ledger 测量 → ctx 注入 → DSR 校正） | E1（文件 diff） | [x] |
| **DOC3** | `docs/PROGRESS.md` 台账行 | P-062 行状态 → done；计数 / 门禁 / commit / CI 读数 | E1（PROGRESS L230） | [x] |
| **DOC4** | `docs/PROGRESS.md` §3 段 | 批次详情段（改动面 / 读数 / 偏差 / 遗留） | E1（PROGRESS §3.161） | [x] |

---

## 9. 红线（违反即退回）

- **X1** 禁止无证据的 ✅：§2-§8 任一勾选必须绑 E1（命令原始输出）/ E2（产物读回）/ E3（`file:line@hash`）之一。
- **X2** 零改动面（N-1..N-5）：`core/trials.py` / `core/validation.py` / `core/metrics.py` / `core/walk_forward*.py` / `core/lifecycle.py` / `tests/golden/` 任一 diff 即退回。
- **X3** 依赖面（N-3）：`pyproject.toml` / `uv.lock` 零 diff。
- **X4** 非 search 路径零行为（INV-1）：`search=None` 时产物路径 / 声明 / 水印 / `results` 键集逐字不变。
- **X5** 既有测试零断言改动（R11）：`git diff --name-only b10fa63 -- tests/` 只允许出现新测试文件。
- **X6** 不夹带遗留：P-046d / P-060c / U-P051b-11..14 / U-VR-1/2/4 / U-UI-2..4 / O-OA13-1..6 零改动。
- **X7** 不静默降级：ledger 写失败必须抛（D-9）；回填失败必须显式登记（D-9）；`n_trials=0` 必须 `skipped_no_valid_trials`（D-4）。
- **X8** 不越界实现：O-1..O-5（resume / 并发 / 指纹缓存 / 轻量刷新 / 相关性修正）本批一律不做。
- **X9** 不预填结论：Step 8 / Step 10 章节在本节点保持空白占位。

---

## 10. 未决与承接登记

| # | 内容 | 处置 / 承接 |
|---|---|---|
| **O-1** | search resume / 断点续跑 | 本批拒绝（D-7）；后续批次（需幂等语义 + 崩溃恢复设计） |
| **O-2** | 并发写 ledger（`max_workers` 现为串行） | 不接线；将来并行需文件锁 |
| **O-3** | `data_fingerprint` 大 pkl 启动成本 | 每次 search 一次；未缓存 |
| **O-4** | 回填重绘 charts 的 O(N) 成本 | 接受（D-11）；大网格后续可做轻量刷新 |
| **O-5** | 有效独立试验数（相关性修正） | 不在本批 |
| **O-6** | `isolate_outputs=False` 时覆盖风险（G-5 复现） | 已知残余，T-10 显式断言 |
| **O-7** | 内存 O(N)：无 `shared_dm` 时 N × 数据集 | 不强制；docstring 警告 + 本表登记 |
| **O-8** | 网格重复参数值 → `param_id` 撞键（results 覆盖 + ledger 双记） | 不去重（D-3）；调用方契约自负 |
| **O-9** | `_create_factor_config` 的 `factor_data` 参数未使用 | IMPL §8 增补编号；Step 8 已补列 **DESIGN §9** 真值源（F-S8-1）；本批不修（既有事实、与登记面无关），承接下批或独立 P3 行 |
| **DV-1** | 骨架 `backfill` 的 `pre_*` 为占位，实装须循环内保存 `pre_snapshots[pid]` | 以「循环内保存 pre」为准（IMPL §9 + 骨架注记） |
| **DV-2** | 非 search 路径零改动 → `test_batch_backtest` 6 例应逐字通过 | 若红 = 误动旧路径，回退 |
| **DV-3** | `refresh_results` 复用 `_generate_results` → charts 重绘（PNG 不保证逐字节一致） | T-12 已豁免 PNG 内容，只断言存在 |
| **DV-4** | 因子批 `_search_factor_config` 不改 `output_dir` → 与 `_create_factor_config` 行为分叉 | 若需保留 per-factor 子目录 → 改 `base/<sid>/<factor>`（与 C-9 一致） |
| **DV-5**（Step 9 新增） | 骨架 `run_factors` 的 `params={"factor": name}` 经 `_apply_params` 命中 `BacktestConfig.factor`（FactorConfig dataclass 字段）→ 覆写为字符串令 `setup()` 崩 | 改 `params={}`（因子名只入 `param_id`）；IMPL §3.2(b) 已订正（T-15 兼容） |
| **DV-6**（Step 9 新增） | IMPL §10 N-7 grep 命令在批次基线即命中 `core/walk_forward*.py` / `core/oos.py` 的 `purge` 字样（既有能力，非本批引入） | 守卫正确口径 = **改动文件 / 新增行** 0 命中（实测 0）；命令口径偏差已登记 |
| **DV-7**（Step 9 新增） | `ledger_dir` 默认 = `cfg.output_dir` → 同 base 第二次 search 因已有 `summary.json` 被 D-7 拒绝 | DESIGN §3.1 / D-7 既有语义，非缺陷；使用契约：同 base 多次 search 须显式 `search.ledger_dir`（测试均显式） |
| **U-P062-1** | Step 2 记录的 TSP `docs/mining.md` 不在仓内（S7 降 T3） | 本批不重开调研；若后续需 T1 支撑，回 Step 1 补源 |

> **排期处理（2026-12-16，[P-063](PROGRESS.md) / T3 轻批）**：O-1..O-9 及 U-P062-1 已逐项落为 [PROGRESS §1.4](PROGRESS.md) 行 **O-P062-1..O-P062-9** + **U-P062-1**（现状锚点 @`df2b75c` 与触发条件见各行，详见 [PROGRESS §3.162](PROGRESS.md)）；处置维持本表——O-1 / O-3 / O-4 / O-5 / O-9 为 pending（5 项），O-2 条件触发（接线 `max_workers` 并行时须落文件锁），O-6 / O-7 / O-8 已接受残余不立项，U-P062-1 观察；零代码 / 零测试。

---

## 11. Step 8 一致性校验（2026-12-15 执行完毕）

> **执行形态（如实披露）**：执行者 GLM-5.3-Flash ≠ Step 5/7 作者 DeepSeek-V4.1-Flash（批次粒度跨基座成立）；只读子代理（Explore）两轮尝试均只返回片段索引、未产出判定，本节读数改为**执行者逐项机械核验**（grep 级检查 + 逐编号对读）；延续上下文、无共享上下文对抗弱于 Step 4/6，以逐编号对读补强并在此登记。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 1 P2 / 1 P3**，当轮落盘；放行 Step 9）。

| 对 | 检查项 | 机械方式 | 读数 |
|---|---|---|---|
| RESEARCH → DESIGN | U-1..U-8 → D-1 / D-2 / D-4 / D-8 / D-5 / D-7 / D-9 / §1.3 全部有裁决；B1..B6 → D-1（B1a 采纳 + B1b/c/d 显式拒绝）/ D-2 / D-3（B3「指纹唯一」子句显式不采纳，C-10）/ D-5 / D-6+D-7 / D-13+O-2；G-1..G-10 → D-6 / D-3 / §3.2 首遍采集 / ERROR_KINDS / D-5+O-6 / D-2 / D-1 / D-4 / D-8 / D-11+O-4 全覆盖；K-1..K-6 → D-1..D-8 对应落点 | 逐编号对读（RESEARCH §5-§8 ↔ DESIGN §1.3/§8/§9） | **编号全覆盖，0 悬空**（O-9 除外 → F-S8-1）；**断言延续成立**：K-5 内 S7「T3 二手转引不得作硬依据」的 Step 2 订正在 DESIGN 承接语境保留；RESEARCH B3 子句被拒有显式裁决（D-3 / C-10） |
| DESIGN → IMPL | D-1..D-14 / INV-1..INV-12 / T-1..T-16 / L1..L10 / R-1..R-6 / N-1..N-8 是否有落点 | IMPL §13 映射表（28 行 / 52 项）+ 正文 | **全覆盖**（Step 6 已核：52 项 / 28 行；R 编号跨映射已显式化——IMPL §13 R 行） |
| IMPL → CHECKLIST | C-1..C-7 / T-1..T-16 / T-R1..T-R8 / L1..L10 / G1..G9 / DV-1..DV-4 / O-1..O-9 是否均有验收项 | 本文件 §3（C7）/ §4（T24）/ §5（L10）/ §6（G9）/ §10（DV4 + O9） | **全覆盖，0 缺项** |
| 四文档互引 | 头部上游/下游正反向 + ADR | grep 链接 | **互逆成立**：RESEARCH 下游行 → DESIGN → IMPL → CHECKLIST；三者头部均回引 RESEARCH；IMPL ↔ CHECKLIST 双向。**ADR-0010 存在可解析**：`F:\Spec_Workflow\adr\ADR-0010-lazy-loading-architecture-gate.md`（v1.4 / accepted，2026-09-08），DESIGN §0 三问与其门禁口径一致；其「相关文档」节为流程级清单、不逐批回引使用批次 → 反向缺失判**不适用**（F-S8-2 备案） |
| 术语一致 | `n_attempts`（含失败的尝试数）/ `n_trials`（成功且 Sharpe 有限）/ `n_success_but_invalid`（成功但 Sharpe 非有限的计数，DESIGN §3.1 定义）/ `backfill`（**扁平** `backfill[param_id]` 5 键，Step 6 F-1 统一）/ `search_id`（`<prefix>-<UTC>-<8hex>`，短哈希 = param+data 指纹） | 四文档定义处逐字对比 | **逐字一致**；旁证：summary **9 键** / ERROR_KINDS **4 值** / SEARCH_STATUS **3 值** / T-16 断言 / T-7「backfill 两条」，四文档同值 |
| 基线读数 | 基线：collect 1959 / 全量 1958+1 / mypy 172·0 / black 371 / lint 3 kept / lock 0 / coverage 90.42% / golden 25；目标：1975 / 1974+1 / 173 / 373 / ≥85% / 16 / 25 | 四文档头部逐字比对（RESEARCH L6 / DESIGN L8 / IMPL L8 / 本文件 L7-8） | **全部逐字一致** |

**发现项与处置（当轮落盘）**：

| # | 级别 | 发现 | 处置 |
|---|---|---|---|
| F-S8-1 | P2 | **O-9 编号悬空**：IMPL §8 第 11 行与本文件 R5/§10 引用 O-9，但真值源 DESIGN §9 只列 O-1..O-8（原以「DESIGN 未列」声明规避，属登记而非修复） | **DESIGN §9 已补列 O-9 行**（`_create_factor_config` 的 `factor_data` 未使用，本批不修、承接下批）+ DESIGN 状态行注记；本文件 R5 / §10 措辞同步更新 |
| F-S8-2 | P3 | ADR-0010 反向引用缺失（DESIGN §0 → ADR-0010 单向） | 判**不适用**：流程级共享门禁 ADR 不逐批回引（与 U-P051b-8 等历史批次口径一致）；备案不整改 |
| F-S8-3 | P3 | 执行形态披露：子代理两轮未产出判定，读数由执行者机械核验兜底 | 本节头部已登记；跨基座异构成立 |

**派生需求核查（v1.2 条款）**：实施文档产生的未声明决策 = **0**——Step 6 F-2（失败 attempt 占 backfill 行）系 DESIGN T-7 既有期望（「summary.backfill 含两条」）的对齐修复而非新需求；O-9 为观察项登记非需求；`sanitize_token` 的 `~<8hex>` 防碰撞、`compute_trial_stats` 空/单样本退化、`_normalize` repr 兜底、`utc_now_iso` 秒级 ISO 均在 DESIGN §3.1 显式定义。

---

## 12. Step 10 审查验收（ADD 四阶段 + RULE-5 + 取证矩阵 + CI；2026-12-15 执行完毕）

> **现场（feat 落盘前）**：HEAD `b10fa63`；工作树 = 源码 3 `M` + 2 新 `py` + 2 `M`（CHANGELOG / CODE_WIKI）+ 文档 1 `M`（PROGRESS）+ 4 `??`（RESEARCH / DESIGN / IMPL / 本文件）。**证据（E1）**：`git status --porcelain` / `git log --oneline -1`。
> **门禁 Step 10 重跑（RULE-5 修复后终态）**：G2 **16 passed**（59.99s；含 T-8 场景 (d) 与 T-9 空 units 新路径）｜G3 **1974 passed + 1 skipped**（270.19s）｜G4 **Success: no issues found in 173 source files**｜G5 **373 files would be left unchanged**。G1 / G6 / G7 / G9 沿用 Step 9 S4 读数（1975 / 3 kept, 0 broken / exit 0 / 25 passed）——本轮改动仅 `append` 归一 + docstring + 测试断言/undo，零 collect / import 图 / 锁 / golden 面。**证据（E1）**：命令原始输出（§12.3 E1）。

### 12.1 ADD 四阶段结论（全 PASS）

- [x] **A** 架构：改动面闭合 **7 文件（feat 提交口径）**（`core/trial_ledger.py` 新建 + `batch_backtest/engine.py` / `core/engine_v2.py` / `core/manifest.py` 3 `M` + 新测试 `tests/test_p062_search_trial_registration.py` + `CHANGELOG.md` + `docs/CODE_WIKI.md`），零越界——N-1..N-8 定向 diff / grep 全空（DV-6 口径：改动文件与新增行 `purge|embargo|cscv|pbo|holm|fdr_bh|correlation_adjust` **0 命中**）。**证据（E1）**：`git diff --name-only b10fa63`（hash 见 §12.4）。
- [x] **D** 设计：D-1..D-14 / INV-1..INV-12 / T-1..T-16 / L1..L10 全部落地（§3-§5 全勾）；无静默偏离——RULE-5 发现项 F-R5-1..F-R5-7 当轮落盘（DESIGN §9 O-8 补披露 + IMPL §9 DV-8 + 源码/测试 7 处修复，见 §12.2）。**证据（E3）**：锚点见 §12.3 E3。
- [x] **D** 依赖：零新增——`pyproject.toml` / `uv.lock` 零 diff、`uv lock --check` **exit 0**（Resolved 124）；`core/trial_ledger.py` 仅标准库 + numpy。**证据（E1）**：G7 + N-3 定向 diff 空。
- [x] **A** 文档：DOC1 `CHANGELOG.md` Unreleased/Changed 首条 P-062 段（门禁读数 + DV-5/7 + 诚实边界）；DOC2 `docs/CODE_WIKI.md` 目录 +13.3 行 + §13.3 新节（符号表 / 调用示例 / 与 `core/trials.py` 层次：ledger 测量 → ctx 注入 → DSR 校正）；DOC3/DOC4 PROGRESS（§12.4 docs 关闭提交落）。**证据（E1）**：feat diff + §8。

### 12.2 RULE-5 复审记录（定点复审 + 验证轮）

- [x] **反方定点复审**：独立 general-purpose 子代理（无共享上下文 / 无写权 / 自带 4 组 `%TEMP%` 探针实证）逐条挑战 → **有条件放行：0 P1 / 2 P2 / 5 P3**，逐条裁定当轮落盘：
  - **P2 F-R5-1「`param_id` 撞键时隔离承诺失效」= 披露不足** → **不改码、加固披露**：DESIGN §9 O-8 补「隔离承诺同步失效」后果（同 `param_id` 两 trial 落同一隔离目录、首跑产物被毁、engines/results/backfill/声明面只收末条）+ IMPL §9 **DV-8**（D-3 不去重裁决维持，ledger 仍如实双记 N 行）。
  - **P2 F-R5-2「invalid trial 在 n_trials≥1 时被注入且 backfill=applied 零测试覆盖」** → **补 T-8 场景 (d)**：三数据目录混合（`d_ok` 有效 / `d_flat` 常数价→`invalid_returns` / `d_missing` 缺 close.pkl→failed）→ 断言 `(n_attempts, n_trials, n_success_but_invalid) == (3,1,1)` + `insufficient_trials` 注入含 invalid trial + backfill `applied/applied/failed`。
  - **P3 ×5**：F-R5-3 `refresh_results` 守卫两边界未披露 → docstring 补（`write_manifest=False` 跳过校验；首跑 manifest 写盘 OSError 被吞 → refresh 拒绝）；F-R5-4 T-11 timestamps 判别力弱 → 加判别力注释；F-R5-5 `run_factors` 空 units 未定义 → `_run_search` 首行加 `ValueError("搜索单元为空：无参数组合可执行")` 守卫 + T-9 断言；F-R5-6 T-6/T-15 未标注 O-9 既有事实 → 加注释；F-R5-7 T-16 AST 对 `from core import x` 免疫 → 补 alias 检查。
- [x] **验证轮新发现（Step 10 复跑 T-8 场景 (d) 新路径；修复后 16 passed）**：
  - **S10-F1（P2）**：`TrialLedger.append` 直接 `json.dumps(asdict(record))` 未走 `_normalize` → params 含 `Path`（真实可达：`data_dir` 网格，`BacktestConfig.data_dir` 本就接受 Path）即 `TypeError`，与 `param_fingerprint` 的 D-14 归一口径不一致 → **修生产侧**：append 对 `params` 走 `_normalize`（`core/trial_ledger.py:189-193`）+ T-8 补断言 `params["data_dir"] == str(dir_ok)`。
  - **S10-F2（P3）**：T-8 场景 (c) 漏 `monkeypatch.undo()` → `factor_value.pkl` 注入条件在场景 (d) 命中、三 trial 全失败 `(3,0,0)` → **修测试侧**：(c) 尾补 undo（场景 (d) 须真实运行）。
- [x] **异质性如实披露**：复审臂 = **general-purpose 子代理**（独立上下文 / 无写权 / 报告返回主会话落盘；基座与执行会话同源 GLM-5.3-Flash）；批次作者链 = Step 1-4 DeepSeek-V4.1-Flash / Step 5-10 GLM-5.3-Flash → **跨基座异构成立**；「独立」= 无共享上下文 + 无写权 + 独立取证，真异构独立性待人工判定。（执行形态：Step 8 两轮 Explore 子代理仅返回片段索引未出判定，Step 10 改用 general-purpose 成功——探索型 vs 分析型差异，如实登记。）

### 12.3 取证矩阵（E1-E5）

- [x] **E1 可重放命令**：G2 `16 passed`（59.99s）｜G3 `1974 passed, 1 skipped`（270.19s）｜G4 `Success: no issues found in 173 source files`｜G5 `373 files would be left unchanged`｜N-1..N-8 定向 diff / grep 0｜feat `git show --stat <hash>`（hash 见 §12.4）。原始输出落 `%TEMP%\p062_step10\`（仓外，零污染工作树）。**场景理由**：门禁须可被第三方在任意时点重放。
- [x] **E2 运行时读回**：T-8 场景 (d) 真实三 trial——`_records()` 读回 jsonl 三行（failed / success+`invalid_returns` / success）+ summary `(3,1,1)` + backfill 三条 status + `params["data_dir"]` 归一为 str；探针实证（作者 + 复审臂各 4 组）：NaN 因子 → 零离散 NAV → per-period Sharpe=NaN（`invalid_returns` 构造法）；两 trial ctx → `method="dsr" / corrected=True`；`target_count 1/2/3` × `n_days 3/5/6` 均产出离散 Sharpe。**场景理由**：判定表（insufficient_trials / skipped / invalid_returns）是运行时语义，静态读码不可证明。
- [x] **E3 静态读码（绑 feat hash，见 §12.4）**：F-R5-1 披露 `DESIGN §9 O-8 行` + `IMPL §9 DV-8 行`；空 units 守卫 `batch_backtest/engine.py` `_run_search` 首行；`append` 归一 `core/trial_ledger.py:189-193`；`refresh_results` 边界 docstring `core/engine_v2.py`；T-8 场景 (d) `tests/test_p062_search_trial_registration.py:493-533`；T-16 AST alias 补强同文件 T-16 段。
- [x] **E4 盲区扫描（未登记消费点 0）**：① 新符号面（`TrialLedger / TrialRecord / SearchOptions / param_fingerprint / compute_trial_stats / sanitize_token / trial_ledger`）**70 处 / 3 文件**（batch engine 19 / trial_ledger 17 / test_p062 34），全落改动面；② `data_fingerprint` 改动面内 9 处（engine 2 / trial_ledger 2 / test_p062 5），**非改动面命中 8 处 / 3 文件**（`core/data.py:646` 方法定义 + `tests/test_p042_data_contract.py:180` 协议成员字符串断言 + `tests/test_p042_fingerprint.py` 6 行调用），全为 **P-042 既有** `DataManager.data_fingerprint()` 同名方法与协议断言，与本批模块级函数无调用关系；③ `refresh_results` 新 seam **12 处 / 3 文件**（batch 1 / engine_v2 3 / test_p062 8），全落改动面 → **零未登记消费点**。**证据（E4）**：Grep count / content 读数如上。
- [x] **E5 未覆盖清单（仅登记，禁止进入结论）**：① G1 / G6 / G7 / G9 未在 Step 10 重跑（零 collect / import 图 / 锁 / golden 面，沿用 S4 读数）；② G8 覆盖率未重跑（`append` 归一一行已被 T-8 场景 (d) 覆盖，总量门禁 ≥85% 余量充足，`trial_ledger` ≥95% S4 已达标）；③ O-1 resume / O-2 并发 / O-3 指纹缓存 / O-5 相关性修正本批不做（§10 登记）；④ DV-8 撞键隔离失效无专门测试（披露面；构造需同 param_id 双 trial，防护归调用方契约）。

### 12.4 CI 与关闭（docs 关闭提交回填）

- [x] **feat 提交 → CI 六 job 全绿**：`773d1b9` `feat(p062): search 自动登记 + trial ledger（两阶段回填 + 逐条 TrialRecord，opt-in）`（**7 files / +1406 / −9**，新增 `core/trial_ledger.py` 246 行 + `tests/test_p062_search_trial_registration.py` 796 行 / 16 例）→ push `b10fa63..773d1b9` → **run `49576717858`**：`quality` 6m36s / `test (3.11)` 5m10s / `test (3.12)` 5m17s / `install-check` 59s / `lock-check` 9s / `arch-check` 12s，**6/6 success**。**证据（E1）**：`gh run view 49576717858 --json jobs`。
- [x] **docs 关闭提交**：PROGRESS §1.4 P-062 行翻 done（**定点编辑**）+ §3.161 台账段 + 本文件状态行 / §12 回填 / D10 / DOC3-DOC4 + RESEARCH / DESIGN / IMPL 表头收口 → push → CI 复跑（**仅 `.md` 变更，零代码面**；docs 提交 hash 无法自指，以 feat `773d1b9` + run `49576717858` 为准）。
- [x] **本文件状态行**改为「**批次关闭（Step 1-10 完成）**」并填 feat hash + CI run（见头部）。
