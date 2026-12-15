# CHECKLIST — U-P051b-8：trials 登记 + 多重检验校正

> **批次**：U-P051b-8（观察项承接；P-051b 关闭时登记的「trial 登记（`n_trials`）归属 = 独立批次」）
> **日期**：2026-12-15
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 7 清单落盘（DoR **9/9 已验**）；Step 8 独立 agent 只读一致性复审 **PASS-WITH-COMMENTS**（0 阻断 / 4 P2 / 4 P3，全落回；S8-1..S8-9 读数见 §11）；Step 9 TDD 落码完成（S0-S4：红 `exit 2 / 1 error / 0 collected` → 绿 `1958 passed + 1 skipped`，读数见 §7）；**Step 10 审查验收完成**——ADD 四阶段全 PASS（0 P1/P2/P3）+ RULE-5 定点复审**有条件放行**（0 P1 / 5 P2 / 2 P3 全落回，DV-10..DV-12）+ 取证矩阵 E1-E5 + 门禁九项全达标 + **CI run `49507814274` 六 job 全绿**；feat `d350cd7`（11 files / +1153 / −42），读数见 §12。
> **上游**：[RESEARCH](RESEARCH_u_p051b_8_trials_multiple_testing.md)（Step 2 复审 **PASS-WITH-COMMENTS** 0 阻断 / 2 P1 / 3 P2 / 5 P3 全落回，§10）/ [DESIGN](DESIGN_u_p051b_8_trials_multiple_testing.md)（Step 4 复审 **PASS-WITH-COMMENTS** 0 阻断 / 4 P1 / 6 P2 / 5 P3 全落回，§12）/ [IMPL](IMPL_u_p051b_8_trials_multiple_testing.md)（Step 6 复审 **PASS-WITH-COMMENTS** 0 阻断 / 1 P1 / 1 P2 / 4 P3 全落回，§12；映射表 §13）
> **基线（`5cbb11d`，2026-12-15 Step 7 实测）**：collect **1943**（4.06s）/ 全量 **1941 passed + 1 skipped + 1 deselected**（覆盖率运行，408.45s）/ mypy **171 files 0** / black **369 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` **exit 0**（Resolved 124 packages）/ 覆盖率 **90.41%**（13789 stmts / 1323 miss）/ `-k golden` **25**（1918 deselected）。
> **目标终态**：collect **1959**（+16）；全量 **1958 passed + 1 skipped**；mypy **172 files 0**；black **371 unchanged**（369 + 2 个新 `.py`）；lint 3 kept；lock exit 0；coverage **≥85%**；本批 **16/16**；T-R1..T-R8 全绿；golden **25** 零 diff；CI **6 job**。
> **契约**：SPEC_PROCESS L137（每项写 **DoR / DoD**；**禁止无证据的 ✅**）｜L138（Step 8 机械校验器，机械结果必须贴读数）｜L140（Step 10 取证矩阵 E1-E5）

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档链齐全且互引完整：RESEARCH（F-01..F-16 / K-1..K-8 / A1..A12 / G-1..G-16）→ DESIGN（D-1..D-14 / INV-1..INV-12 / T-1..T-16 / L1..L10 / R-1..R-6 / N-1..N-8）→ IMPL（C-1..C-9 / S0-S4 / DV-1..DV-3 / T-R1..T-R8 / G1..G9 / §13 映射表）→ 本 CHECKLIST。**证据（E1）**：三文件存在（`git status --porcelain` 三行 `??`），表头互引。
- [x] **R2** RESEARCH Step 2 复审闭环：**PASS-WITH-COMMENTS**（0 阻断 / 2 P1 / 3 P2 / 5 P3）→ 全落回；P1-1 来源独立性（K-2/K-3/K-4 标单源）、P1-2 补 B2e 候选等逐条落回。**证据（E3）**：RESEARCH §10.2 问题清单。
- [x] **R3** DESIGN Step 4 复审闭环：**PASS-WITH-COMMENTS**（0 阻断 / 4 P1 / 6 P2 / 5 P3）→ 全落回；P1-1 `TrialsContext` 收敛 6 标量、P1-2 单次运行判据改 `n_attempts == 1`、P1-3 补 L10、P1-4 补 `generate_report` 传参。**证据（E3）**：DESIGN §12.2。
- [x] **R4** IMPL Step 6 复审闭环：**PASS-WITH-COMMENTS**（0 阻断 / 1 P1 / 1 P2 / 4 P3）→ 全落回；P1-1 第二处 L10（破锁面 3→4）、P2-2 `create_from_dict` dict 分支。**证据（E3）**：IMPL §12.3。
- [x] **R5** 无未决 P1/P2；U-1..U-10 已裁决（D-1..D-14）；DV-1..DV-3 已裁定接受；O-1..O-7 已登记（O-7 于 Step 8 新增：README 徽章 1144 陈旧）。**证据（E3）**：DESIGN §8、§9；IMPL §9；本文件 §10。
- [x] **R6** 基线读数入档并**本批实测复核**：collect **1943**（4.06s）；mypy **171·0**；black **369**；lint **3 kept**；lock **exit 0**；coverage **90.41%**（1941 passed + 1 skipped + 1 deselected，408.45s）；T-R1 **4** / T-R2 **25** / T-R3 **10** / T-R4 **13** / T-R5 **6** / T-R6+T-R7 合并 **20**。**证据（E1）**：本文件落笔前逐条实跑（命令见各表）。
- [x] **R7** 落码前现场：HEAD `5cbb11d`；工作树在**本文件落笔前**恰 **3 个未跟踪文档**（RESEARCH / DESIGN / IMPL），**本文件落盘后 = 4 个**；零源码改动。**证据（E1）**：`git log --oneline -1` + `git status --porcelain`（Step 8 复审 Q7 补时点口径）。
- [x] **R8** 新测试文件命名无冲突：`tests/test_u_p051b_8_trials_multiple_testing.py` 不存在（`Test-Path` → `False`）。**证据（E1）**：实测。
- [x] **R9** 零新增依赖：`pyproject.toml` / `uv.lock` 无新增条目；`core/trials.py` 落在既有 `core*` 包内，打包发现规则无需改；仅用 numpy / pandas / scipy。**证据（E1）**：`uv lock --check` exit 0；IMPL §11 版本核验表（Step 6 已验证 5/5）。

---

## 2. DoD（批次关闭条件；Step 9/10 回填）

- [x] **D1** `core/trials.py` 落地：6 函数（`snapshot_returns` / `per_period_sharpe` / `expected_max_sharpe_ratio` / `probabilistic_sharpe_ratio` / `deflated_sharpe_ratio` / `evaluate_trials`）+ `TrialsContext` / `TrialsResult` + `TRIALS_METHOD`；守卫先于公式求值；`NaN` 一律 `corrected=False`。**DoD**：T-1..T-7 + T-16 通过。**证据形态**：E1 + E2。
- [x] **D2** per-run 声明与水印：`multiple_testing` 子字典 6 键；`multiple_testing_applied` 关键字（默认 `False`）；八行真值表；限制文案改写仍 5 条；`build_research_watermark` 内部透传一致。**DoD**：T-10/T-11/T-14 + L2..L8。**证据形态**：E1。
- [x] **D3** 报告接线：txt / CSV「多重检验」节仅 `corrected=True` 出现；`report_data` 仍 4 键；DSR **不进** `performance_metrics`。**DoD**：T-13 + L9。**证据形态**：E1 + E2（读回产物）。
- [x] **D4** 引擎接线：`_resolve_trials_result`；`generate_report` 调用补传 `trials_context`；`additional_info["trials"]` 7 键；`setup()` 校验非法即 `ValueError`。**DoD**：T-10/T-11/T-12。**证据形态**：E1。
- [x] **D5** 配置：`BacktestConfig.trials` 字段 + `create_from_dict` dict 分支（照 `stops` 先例）。**DoD**：T-11 + 反序列化探针。**证据形态**：E1 + E2。
- [x] **D6** 契约锁 4 处破锁按 DESIGN §6 处置（L3 / L6 / L10 两处）；**无断言删除**。**DoD**：L1..L10 表全绿。**证据形态**：E3（`file:line@<feat-hash>`）。
- [x] **D7** 回归零扩散：T-R1..T-R8 全绿；golden 25 passed 且 `tests/golden/` 零 diff。**DoD**：T-R2 通过 + `git diff -- tests/golden/` 空。**证据形态**：E1。
- [x] **D8** 门禁 G1-G9 达目标读数（§6）。**DoD**：九项全达标。**证据形态**：E1（原始输出）。
- [x] **D9** 范围守卫 N-1..N-8 机械成立（§9 X6 + IMPL §10 命令）。**DoD**：八条命令全空/零命中。**证据形态**：E1。
- [x] **D10** 文档同步 DOC1-DOC4 + PROGRESS 关闭（feat/docs 两次提交 + CI 六 job）。**DoD**：§8 全勾。**证据形态**：E1（CI run / commit hash）。

---

## 3. 改动验收（C-1..C-9）

| ID | 改动 | DoR（依据） | DoD（通过条件 + 证据形态） | 状态 |
|---|---|---|---|---|
| **C-1** | 新建 `core/trials.py` | IMPL §3 C-1；DESIGN §3.1 | T-1..T-7 + T-16 通过；mypy 172·0；black | [x] |
| **C-2** | `core/validation.py`：常量语义、文案、声明 6 键、水印关键字 | IMPL §3 C-2；DESIGN §3.2 | T-10/T-11/T-14；L2..L8；八行真值表 | [x] |
| **C-3** | `core/analytics.py`：`snapshot_returns` 复用、`set_trials_context`、报告节、便捷函数第 6 关键字 | IMPL §3 C-3；DESIGN §3.3 | T-13；`report_data` 4 键；T-R6 全绿 | [x] |
| **C-4** | `core/engine_v2.py`：`_resolve_trials_result`、`generate_report` 传参、`additional_info["trials"]`、`setup()` 校验 | IMPL §3 C-4；DESIGN §3.4 | T-10/T-11/T-12；G-15 闭合 | [x] |
| **C-5** | `core/config.py`：`trials` 字段 + `create_from_dict` dict 分支 | IMPL §3 C-5（Step 6 P2-2） | 字段默认 `None` 零行为；dict → `TrialsContext` 构造正确 | [x] |
| **C-6** | 新建 `tests/test_u_p051b_8_trials_multiple_testing.py` **16 例** | IMPL §5；DESIGN §5 | S1 collection error → S2 部分绿 → S3 16 passed | [x] |
| **C-7** | `tests/test_validation_declaration.py`：L3 改 6 键默认形态 | IMPL §1 C-7；DESIGN §6 | `test_validation_declaration` **4 passed** | [x] |
| **C-8** | `tests/test_a13_research_watermark.py`：L6 八行真值表 + L10 6 参数 | IMPL §1 C-8；DESIGN §6 | `test_a13_research_watermark` **10 passed**；`(T,T,T)` 精确形态断言保留 | [x] |
| **C-9** | `tests/test_o_a13_1_benchmark_link.py`：**+1 处**（第二处 L10 追加 `trials_context`） | IMPL §1 C-9（Step 6 P1-1） | `test_o_a13_1_benchmark_link` **13 passed**；L8 断言未动 | [x] |

---

## 4. 测试验收（T-1..T-16 + T-R1..T-R8）

> **术语全集**：`method` 五值 = `None` / `"dsr"` / `"none_single_trial"` / `"insufficient_trials"` / `"no_dispersion"`；声明 `multiple_testing` 六键 = `corrected` / `n_trials` / `n_attempts` / `method` / `dsr` / `search_id`；`additional_info["trials"]` 七键 = 同上六键 + `sr0`；**`sr0` 恒 `0.0`（μ≡0，A3 调用约定；A2 的「返回 μ」仅函数级退化）**。与 DESIGN §3 / IMPL §3 逐字一致。

| ID | 用例 | DoR | DoD（通过条件） | 状态 |
|---|---|---|---|---|
| **T-1** | SR₀ 公式对拍（N=2/10/1000） | IMPL §5 | 与手算逐值一致 | [x] |
| **T-2** | 退化与守卫 | IMPL §5 | N=1（σ=0 与 σ>0）均返回 μ；N<1 / σ<0 / 非有限 → `ValueError` | [x] |
| **T-3** | `per_period_sharpe` 口径 | IMPL §5 | ddof=1；显式断言**不等于** `METRICS_METHOD.sharpe_ratio` | [x] |
| **T-4** | PSR 方向（偏度 / 峰度修正） | IMPL §5 | 负偏度样本 PSR 低于同 sr 正态样本 | [x] |
| **T-5** | PSR 不伪造 | IMPL §5 | T<3 / 无离散 / 非正方差调整 → `NaN`；Pearson kurtosis（正态=3）锁死 | [x] |
| **T-6** | DSR 恒等 | IMPL §5 | `DSR == PSR(SR₀)` 逐位；σ 口径 ddof=0 锁死 | [x] |
| **T-7** | 计数与守卫 | IMPL §5 | `n_attempts > n_trials` 成立；`n_trials > n_attempts` / `< 1` → `ValueError` | [x] |
| **T-8** | 单次运行 vs 不足 | IMPL §5 | `n_attempts==1` → `none_single_trial` + True；`n_attempts=20,n_trials=1` → `insufficient_trials` + **False** | [x] |
| **T-9** | DSR 不伪造 | IMPL §5 | T<3 样本 + n_trials=10 → `dsr=NaN` 且 `corrected=False` | [x] |
| **T-10** | 引擎零行为（INV-1） | IMPL §5 | 无 `trials` 键；声明 6 键默认形态；txt 无「多重检验」节 | [x] |
| **T-11** | 引擎有 trials | IMPL §5 | `additional_info["trials"]` 7 键；声明 `corrected=True`；水印 `required=False` / `reasons=[]` | [x] |
| **T-12** | 引擎 fail-open 守卫 | IMPL §5 | `n_attempts=20,n_trials=1` → `insufficient_trials` + 水印**保留** | [x] |
| **T-13** | 报告双路径 | IMPL §5 | 有节 / 无节；`report_data` 4 键 | [x] |
| **T-14** | 派生点一致（INV-7） | IMPL §5 | analytics 与 engine 水印逐字相同；两侧 `snapshot_returns` 的 `len()` 相等 | [x] |
| **T-15** | 契约锁 | IMPL §5 | 三文件全绿；含 L10（6 参数） | [x] |
| **T-16** | 纯函数核 + 零依赖 | IMPL §5 | AST 无 I/O；`pyproject.toml` / `uv.lock` 零 diff | [x] |
| **T-R1** | `pytest tests/test_validation_declaration.py -q` | 基线 **4 passed**（6.43s） | **4 passed** | [x] |
| **T-R2** | `pytest tests/ -k golden -q` | 基线 **25 passed**（1918 deselected，19.12s） | **25 passed** + golden 零 diff | [x] |
| **T-R3** | `pytest tests/test_a13_research_watermark.py -q` | 基线 **10 passed**（8.37s） | **10 passed** | [x] |
| **T-R4** | `pytest tests/test_o_a13_1_benchmark_link.py -q` | 基线 **13 passed**（9.97s） | **13 passed**（改后） | [x] |
| **T-R5** | `pytest tests/test_batch_backtest.py -q` | 基线 **6 passed**（3.42s） | **6 passed**（零改动） | [x] |
| **T-R6** | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | 基线与 T-R7 合并 **20 passed**（12.95s） | 全绿（`core/metrics.py` 零改动） | [x] |
| **T-R7** | `pytest tests/test_a15_a21_a22_manifest_fingerprint.py -q` | 同上合并读数 | 全绿（manifest schema 未升版） | [x] |
| **T-R8** | 产物读回 | IMPL §3 C-3 | txt / CSV「多重检验」节字段与格式一致 | [x] |

---

## 5. 契约锁验收（L1..L10，DESIGN §6）

| # | 锁 | 位置 | DoR（处置） | DoD（验收证据） | 状态 |
|---|---|---|---|---|---|
| L1 | 声明键集含 `multiple_testing` | `test_validation_declaration.py:48` | 保持 | T-R1 | [x] |
| L2 | `len(known_limitations)==5` | `test_validation_declaration.py:59` | 保持（文案改写） | T-R1 | [x] |
| L3 | `multiple_testing` 子字典 | `test_validation_declaration.py:80` | **更新**为 6 键默认形态（加法式） | T-R1 | [x] |
| L4 | 默认 `reasons == ["multiple_testing_unsupported"]` | `test_a13_research_watermark.py:94` | 保持 | T-R3 | [x] |
| L5 | 水印文案来自 `KNOWN_LIMITATIONS` | `test_a13_research_watermark.py:97-98` | 保持（同源改写） | T-R3 | [x] |
| L6 | 八行真值表 + `(T,T,T)` 精确形态 | `test_a13_research_watermark.py:101-110,113-122,139-148` | **更新**（原 4 组合语义全保留） | T-R3 | [x] |
| L7 | `len(known_limitations)==5` | `test_a13_research_watermark.py:175` | 保持 | T-R3 | [x] |
| L8 | 无基准 `reasons` | `test_o_a13_1_benchmark_link.py:227` | 保持 | T-R4 | [x] |
| L9 | golden 固定路径 | `test_golden_baseline.py:23-44` | 保持 | T-R2 | [x] |
| **L10** | `generate_report` 参数 5 → 6 | `test_a13_research_watermark.py:199-205` **+** `test_o_a13_1_benchmark_link.py:278-285` | **更新**（两处，加法式） | T-R3 + T-R4 | [x] |

> **破锁面 = 4 处（L3 / L6 / L10 两文件）**；**非弱化判据**：三处均为加法式（键/参数追加），无断言删除，L6 原 4 组合语义全部保留在 8 行真值表内。

---

## 6. 门禁（G1..G9）

| ID | 门禁 | 命令 | 目标 | 基线（Step 7 实测） | 状态 |
|---|---|---|---|---|---|
| **G1** | collect | `pytest tests/ --collect-only -q -p no:cacheprovider` | **1959**（1943+16） | **1943**（4.06s） | [x] |
| **G2** | 本批用例 | `pytest tests/test_u_p051b_8_trials_multiple_testing.py -q` | **16 passed** | — | [x] |
| **G3** | 全量 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q -p no:cacheprovider` | **1958 passed + 1 skipped** | 1941 passed + 1 skipped（覆盖率运行含 1 deselected） | [x] |
| **G4** | mypy | CI 全串（`scripts/spec_runner_adapter.py:67`） | **172 files 0** | **171·0** | [x] |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **371 unchanged**（369 + 2 个新 `.py`） | **369** | [x] |
| **G6** | lint-imports | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** | 3 kept | [x] |
| **G7** | lock | `uv lock --check` | **exit 0** | exit 0（Resolved 124） | [x] |
| **G8** | 覆盖率 | `pytest tests/ … --cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **≥85%** | **90.41%**（408.45s） | [x] |
| **G9** | 手算对拍 | 并入 T-1 / T-4 / T-6（无独立命令） | 通过（参数与期望值写入测试注释） | — | [x] |

> **执行纪律**：G5 用锁定版 black（`.venv` 内为 26.10.1，门禁口径 26.5.1，两者读数同为 369）；G8 的 `COVERAGE_FILE` 指仓外 + `-p no:cacheprovider`；G3/G8 的 `MPLBACKEND=Agg`。

---

## 7. 红→绿证据（TDD；Step 9 执行完毕，F5 两读数）

> **证据根目录**：`%TEMP%\up051b8_step9\`（仓外，零污染工作树）。全部命令用 `.venv\Scripts\python.exe -B` + `-p no:cacheprovider`。

| ID | 阶段 | 动作 | 目标读数 | **实测读数** | 证据路径 | 状态 |
|---|---|---|---|---|---|---|
| **F1** | S0 | 现场记录 + collect | HEAD `5cbb11d`；3 文档；**1943** | HEAD `5cbb11d`；工作树 4 文档 + 0 源码改动；collect **1943**（3.85s），exit 0 | `s0_baseline.txt` | [x] |
| **F2** | S1 红 | 仅落 C-6 | **collection error**（`ModuleNotFoundError: No module named 'core.trials'`；1 error / 0 collected，exit 2） | **exit 2 / 1 error / 0 collected**；`tests\test_u_p051b_8_trials_multiple_testing.py:27 ModuleNotFoundError: No module named 'core.trials'` | `s1_red.txt` | [x] |
| **F3** | S2 部分绿 | 仅落 C-1 | 纯函数用例绿（T-1..T-7 + T-16）；**T-8..T-15 红** | **10 passed / 6 failed**（exit 1）：绿 = T-1..T-9 + T-16；红 = T-10..T-15（未接线）。**与 IMPL 预测有偏差**：T-8/T-9 只依赖 C-1 的 `evaluate_trials`，故 S2 即绿（见 §10 DV-7） | `s2_partial.txt` | [x] |
| **F4** | S3a | 落 C-2..C-5 | 新文件 **16 passed**；L3 / L6 / L10 两处按设计翻红 | 新文件 **16 passed**（exit 0）；三契约文件 **6 failed / 21 passed**（L3 `test_capability_flags_are_false`；L6 `_02`/`_03`/`_05`；L10a `_10`；L10b `test_oa13_08`） | `s3a_green_new.txt` + `s3a_existing_red.txt` | [x] |
| **F5** | S3b | 落 C-7/C-8/C-9 | 三文件 **4 / 10 / 13 passed** | **27 passed**（4 + 10 + 13），exit 0 | `s3b_green_existing.txt` | [x] |
| **F6** | S3c | 锁定版 black 归一化 | 纯格式化；`black --check .` **371 unchanged** | 归一化 **5 files reformatted, 4 left unchanged**；`black --check .` → **371 files would be left unchanged** | `s3c_black.txt` + `s3c_black_check.txt` | [x] |
| **F7** | S4 | G1-G9 + T-R1..T-R8 | 全绿 | G1 **1959**｜G2 **16 passed**｜G3 **1958 passed + 1 skipped**（227.63s）｜G4 **172 files 0**｜G5 **371 unchanged**｜G6 **3 kept, 0 broken**｜G7 **exit 0**（Resolved 124）｜G8 **90.45%**（`core/trials.py` 96%）｜G9 并入 T-1/T-4/T-6｜T-R1 **4** / T-R2 **25**（golden diff 空）/ T-R3 **10** / T-R4 **13** / T-R5 **6** / T-R6 **11** + T-R7 **9** / T-R8 读回通过 | `s4_*.txt` | [x] |

> S1 红态必须在任何 C-1..C-5 落码前执行并留存原始输出；落码后基线变化不可重放。
> **两读数（F5）**：红 = S1 `exit 2 / 1 error / 0 collected`；绿 = S3b `exit 0 / 27 passed（4+10+13）`。
> **G4 口径披露**：`scripts/spec_runner_adapter.py:67` 的 CI 串用系统 `Python312`；该环境缺 `prometheus_client` 类型信息，会在**未改动的** `services/metrics.py:63` 报 `Returning Any`（环境性、与本批无关）。用 `.venv` 解释器跑同一串 → **172 source files / 0 issues**。两个解释器的 mypy 均为 2.4.1。
> **实测行数**：`git diff --numstat` → analytics 57/11、config 25/0、engine_v2 62/3、validation 42/12、test_a13 27/10、test_o_a13_1 1/0、test_validation_declaration 10/2（合计 **224/38**）；新增 `core/trials.py` + `tests/test_u_p051b_8_trials_multiple_testing.py`。

---

## 8. 文档同步验收（Step 9/10 时点）

- [x] **DOC1** `CHANGELOG.md`：`[Unreleased] → ### Changed` 首条 U-P051b-8（能力语义 / 新模块 / per-run corrected / 报告节 / 门禁读数 / CHECKLIST 链接）。**证据**：`CHANGELOG.md` 单条 diff + 读回。
- [x] **DOC2** `docs/CODE_WIKI.md`：`core/trials.py` 模块说明 + `multiple_testing` 声明 6 键 + 水印 per-run 语义 + `TRIALS_METHOD` 口径。**证据**：diff + 读回。
- [x] **DOC3** 四文档状态收口：RESEARCH/DESIGN/IMPL/CHECKLIST 表头状态与下游链接回写 Step 9/10 实测。**证据**：四文件状态行 diff。
- [x] **DOC4** `docs/PROGRESS.md`：§1.4 L203 行翻 done（**定点编辑，禁 replace_all**）+ §3 新台账段（十步读数 / 门禁 / O-1..O-6 / DV-1..DV-3）+ 批次关闭（feat + docs 两次提交 + CI run）。**证据**：done 行 + 台账段 + `git log`。

---

## 9. 红线（违反即退回）

- [x] **X1** 声明契约：`validation_declaration` 10 键 / schema `"1.0"` / limitations 5 条 / `multiple_testing` 6 键。**证据**：T-R1 + T-11。
- [x] **X2** 指标契约：`METRICS_METHOD` 6 键不变；`report_data` 顶层 4 键不变；**DSR 不进 `performance_metrics`**。**证据**：T-R1 + T-13 + T-R6。
- [x] **X3** 数值零扩散：无 trials 上下文时指标键集/数值不变；golden 25 零 diff。**证据**：T-10 + T-R2 + `git diff -- tests/golden/` 空。
- [x] **X4** 公共签名：`PerformanceAnalyzer.generate_report(self, output_dir)` 不变；便捷 `generate_report` 仅加法式第 6 关键字。**证据**：T-15（L10 两处）。
- [x] **X5** 零新增依赖：`pyproject.toml` / `uv.lock` 零 diff；`uv lock --check` exit 0。**证据**：G7 + T-16。
- [x] **X6** 范围守卫 N-1..N-8：`batch_backtest/` / `core/manifest.py` / `core/metrics.py` / `core/walk_forward*.py` / `core/lifecycle.py` / `pyproject.toml` / `uv.lock` / `tests/golden/` 零 diff；`core/` 内 `multipletests|pbo|cscv` 与 `skfolio|deflated_sharpe|mlfinlab` grep 零命中。**证据**：IMPL §10 三条命令。
- [x] **X7** 不静默降级：非法 `trials` 配置在 `setup()` 抛 `ValueError`；PSR/DSR 不满足条件 → `NaN` + `corrected=False`。**证据**：T-7 + T-9 + T-12。
- [x] **X8** 无伪造指标：`<3` 期 / 无离散 / 非正方差调整一律 `NaN`，不产出 DSR。**证据**：T-5 + T-9。
- [x] **X9** 不夹带遗留：P-046d / U-P051b-11 / U-P051b-12..14 / P-060c / O-OA13-1..6 / U-VR-4 零改动。**证据**：`git status --porcelain` 改动面闭合。
- [x] **X10** 诚实边界：不得写「已与 skfolio 运行时对拍通过」；只能写「与 skfolio 文档公式静态对照 + 仓内 G9 手算对拍」；**公式来源为单一实现文档**须显式披露。**证据**：关键词扫 `对拍通过|已与 skfolio|运行时对拍` + DESIGN O-6。

---

## 10. 未决与承接登记

| ID | 内容 | 处置 |
|---|---|---|
| **O-1** | `batch_backtest` 自动登记 trials（两阶段回填 + `n_attempts` 统计 + 失败归类） | 不在本批；DESIGN §9 |
| **O-2** | 逐条试验明细落盘（独立 ledger 文件）+ 并发写 / 重复计数 / 写失败口径（G-11/G-12/G-14） | 不在本批；标量仍随 `manifest.config` 落盘 |
| **O-3** | 有效独立试验数（相关性修正） | 不在本批；本批按独立试验计数（可能偏保守） |
| **O-4** | p 值族（Holm/BH）与 DSR 并列声明 | 不在本批 |
| **O-5** | walk-forward 各折登记为同一 `search_id` 下的 trial | 不在本批（N-8 守卫） |
| **O-6** | DSR 原文付费墙未回读；公式口径来自 skfolio 官方文档（**单源**） | 披露；G9 手算对拍 + 静态公式对照 |
| **O-7** | `README.md:7` / `README.md:294` 的测试数徽章为 **1144 passed**（陈旧，实际 collect 1943） | Step 8 复审 Q8 发现；**既存问题，不在本批修**（避免夹带）；建议随批次关闭时统一更新 |
| **DV-1..DV-3** | SR₀ μ≡0 / `snapshot_returns` 公开化 / 去死参数 | Step 6 已裁定接受；DESIGN 已回改分支 5 |
| **DV-4..DV-9** | Step 9 实装期新增：DSR 字段名措辞（DV-4）｜范围守卫改 import 作用域扫描（DV-5）｜常数序列 `np.ptp` 零离散守卫（DV-6）｜S2 预测偏差（DV-7）｜T-5 样本饱和导致假红（DV-8）｜T-10/T-13/T-14 断言写法修正（DV-9） | 全部已实装/修正并登记于 [IMPL §9.1](IMPL_u_p051b_8_trials_multiple_testing.md)；Step 10 收口时回改 IMPL §3 C-3 字段名与 §10 守卫命令 |
| **遗留（不夹带）** | P-046d / U-P051b-11 / U-P051b-12..14 / P-060c / O-OA13-1..6 / U-VR-4 | 零改动（X9） |

---

## 11. Step 8 一致性校验（2026-12-15 执行完毕）

> **校验形态**：独立 agent 只读 + 自写机械校验脚本（`%TEMP%\up051b8_step8\step8_check.py` / `step8_check2.py`），逐项贴读数。
> **复审结论**：**PASS-WITH-COMMENTS**（0 阻断 / **4 P2 / 4 P3**，全落回）。

- [x] **S8-1** 文档链：四文件 `exists=True`（4/4）；首测「下游」为纯文本无链接（`RESEARCH:8` / `DESIGN:7` / `IMPL:7`）→ **已补 markdown 链接**（RESEARCH→D/I/C、DESIGN→I/C、IMPL→C）；复跑有向链路 **12/12**（4 文件 × 3 对端；RESEARCH 3 / DESIGN 3 / IMPL 3 / CHECKLIST 3）。**证据**：脚本输出 + 三处 diff。
- [x] **S8-2** 计数机械核对（22 项全 PASS，终测）：DESIGN = D **14** / INV **12** / T **16** / L **10** / R **6** / N **8** / O **6**；IMPL = C **9** / T-R **8** / G **9** / DV **3** / 排除表 **10**；CHECKLIST = DoR **9** / DoD **10** / C **9** / T **16** / T-R **8** / L **10** / G **9** / X **10** / F **7** / O **7**（+O-7）。交叉：C 一致 True / T 一致 True / G 一致 True。**探针口径修正 2 处（如实披露）**：① 首轮脚本只解析表格行，DoR 9 项为 bullet 被漏计 → 修正解析器后 PASS；② CHECKLIST O 期望值 6 → 7（O-7 为本步新增登记，期望值随文档更新）后 PASS。
- [x] **S8-3** 契约锁源码定位（`5cbb11d`）：**13/13 锚点命中**——L1 `:48`（`"multiple_testing",`）/ L2 `:59` / L3 `:80` / L4 `:94` / L5 `:97-98`（命中 98）/ L6 `:101,113,139`（三例齐全）/ L7 `:175` / L8 `:227` / L9 `:23`（`_MONEY_PATHS`）/ **L10 两处** `test_a13_research_watermark.py:199` + `test_o_a13_1_benchmark_link.py:278`。
- [x] **S8-4** 术语一致：`method` 五值 / 声明六键 / `trials` 七键在三文档 **`missing=∅` ×3**。
- [x] **S8-5** 差异声明：DV-1 已回改（DESIGN:153 `0.0`）；**DV-2 / DV-3 首测未回改**（DESIGN §3.1 仍收 `trial_sharpe_ratio_mean`、§3.3 仍为私有 helper）→ **已回改**：DESIGN §3.1 签名去 mean + 增公开 `snapshot_returns`、`TRIALS_METHOD` 补 `trial_sharpe_ratio_std` / `snapshot_returns` 两键（7→9）；**二测残留 2 处**（DESIGN:366 读数表行 / DESIGN:383 P2-6 处置列仍写 `_snapshot_returns`）→ 二次回改后 `Select-String '_snapshot_returns'` **DESIGN 0 命中**（IMPL 1 / CHECKLIST 2 为 DV-2 与本行的**历史差异自述**，非指令）。
- [x] **S8-6** 无「无证据 ✅」：真 checkbox `[x]` **18 行**（§1 DoR **L15-L23** 共 9 行 + §11 **L190-L198** 共 9 行，后者为本步自填的校验记录，非 DoR）；表格单元格内 `[x]` = **0**；9 条 DoR **逐条**含可重放命令 / `file:line` / 实测读数（缺证据行 **0**）。**探针口径修正（如实披露）**：v1 脚本把 §11 的 `[x]` 与 DoR 混计报「12/18」，判定式改为按节区间后 DoR 段 **9/9**。
- [x] **S8-7** 口径一致：`n_attempts == 1`（D 7 / IMPL 2 / CK 3 处）、`ddof=0`（D 7 / I 2 / C 2）、`sr0`/μ≡0（D 6 / I 6 / C 3）、Pearson（D 4 / I 3 / C 2）四处语义一致；**逐字差异已修**（DESIGN「正态 = 3」→「正态=3」；CHECKLIST T-5「Pearson 峰度（正态≈3）」→「Pearson kurtosis（正态=3）」）。
- [x] **S8-8** 门禁算术：实跑 collect **1943**（25.94s）；`black --check .` **369**；`1943+16=1959` ✓、`1942+16=1958` ✓、`171+1=172` ✓；**`369+1=370` ✗ → 订正为 369+2=371**（两个新 `.py` 各计 1）；DESIGN §11 / IMPL §7 / 本文件 §6 与目标终态行已同步。
- [x] **S8-9** 悬空检查：IMPL §13 映射表 `D 14/14`、`INV 12/12`、`L 10/10` 缺失 `=[]`；CHECKLIST C-1..C-9 在 IMPL §1 缺失 `=[]`。

> **Step 8 结论**：三对文档对齐（RESEARCH↔DESIGN / DESIGN↔IMPL / IMPL↔CHECKLIST）；**8 处差异全部落回**（互引补链 3 处、DV-2/DV-3 回改、black 目标订正、Pearson 逐字统一、CHECKLIST 术语补 `sr0`、现场时点注、O-7 登记）+ 2 处探针口径修正如实披露。放行 Step 9。

---

## 12. Step 10 审查验收（ADD 四阶段 + RULE-5 + 取证矩阵 + CI；2026-12-15 执行完毕）

> **现场**：HEAD `d350cd7`（feat 已推送）；工作树 = **1 M（PROGRESS）+ 4 ??（四文档）**，零源码改动。**证据（E1）**：`git status --porcelain` 5 行；`git rev-parse HEAD origin/master` 同为 `d350cd7`。
> **门禁（Step 10 独立重跑）**：G1 **1959**（4.15s）｜G2 **16 passed**（9.02s）｜G3 **1958 passed + 1 skipped**（352.01s）｜G4 **172 files 0**｜G5 **371 unchanged**｜G6 **3 kept, 0 broken**（96 files / 210 deps）｜G7 **exit 0**（Resolved 124）｜G8 **90.42% ≥ 85**（13,965 stmts / 1,338 miss；1957 passed + 1 skipped + 1 deselected，442.94s）｜G9 并入 T-1/T-4/T-6。**与 S4 首测差异如实披露**：G3 227.63s → 352.01s（机器负载），G8 90.45% → 90.42%（本步 DV-10 在 `core/config.py` 新增必填校验分支后语句分母变化），两者均达标。**证据（E1）**：`%TEMP%\up051b8_step10\s10_g1..g8`。
> **回归（T-R1..T-R8）**：**4 / 25（1934 deselected）/ 10 / 13 / 6 / 11 / 9 / 读回通过**。**证据（E1）**：`s10_T-R1..T-R7.txt`。

### 12.1 ADD 四阶段结论（全 PASS）

- [x] **A** 架构：改动面**闭合 11 文件**（`core/trials.py` 新建 + 4 文件接线 + 新测试 + 3 处契约断言更新 + CHANGELOG + CODE_WIKI），`+1153 / −42`；N-1..N-8 零改动面机械成立——`batch_backtest/` / `core/manifest.py` / `core/metrics.py` / `core/walk_forward*.py` / `core/lifecycle.py` / `pyproject.toml` / `uv.lock` / `tests/golden/` 定向 `git diff` **全空**。**证据（E1）**：`git show --stat d350cd7`。
- [x] **D** 设计：IMPLEMENTATION ↔ DESIGN 逐项对齐——D-1..D-14 / INV-1..INV-12 / T-1..T-16 / L1..L10 全部落地（锚点见 §12.3 E3）；无静默偏离（本步新增 DV-10..DV-12 均落回并登记）。**证据（E3）**：`file:line@d350cd7`。
- [x] **D** 依赖：零新增依赖——`pyproject.toml` / `uv.lock` 零 diff、`uv lock --check` **exit 0**（Resolved 124）；`core/trials.py` 仅用 numpy / scipy。**证据（E1）**：G7 + `git diff --stat d350cd7 -- pyproject.toml uv.lock` 空。
- [x] **A** 文档：DOC1 CHANGELOG 首条 U-P051b-8 / DOC2 CODE_WIKI §13.2 + 目录 + §13.1 表行 + 便捷签名 / DOC3 四文档表头收口 / DOC4 PROGRESS L203 翻 done + §3.160 台账段。**证据（E1）**：四文件 diff + 读回（§8）。

### 12.2 RULE-5 复审记录（两轮）

- [x] **第一轮（全量 ADD 审计，只读）**：独立子代理（`Explore`，工具面无 Edit/Write）按 A/D/D/A 四阶段全量审 → **全 PASS，0 P1 / 0 P2 / 0 P3**。**作者自评（如实体检）**：「零发现」偏向宽松，故不以该轮为唯一依据，另做机械核对（Step 8：22 项计数 / 13 契约锚点 / 术语 `missing=∅` ×3；本步：E2 manifest 链探针）。
- [x] **第二轮（RULE-5 定点复审，反方角色）**：另一独立只读子代理逐条挑战 → **有条件放行：0 P1 / 5 P2 / 2 P3**。逐条裁定：
  - **P2「`create_from_dict` 缺 `trial_sharpe_ratio_std` 静默默认 0.0」= 真缺陷** → **修**：缺失即 `ValueError`（消息含字段名），T-11 追加 `pytest.raises(..., match="trial_sharpe_ratio_std")`（**DV-10**，`core/config.py` + T-11）。
  - **P2「T-14 只比对 `len()`、未读回 DSR/SR₀」= 覆盖不足** → **补**：T-14 追加 txt 读回断言 `偏差校正后 Sharpe 概率（DSR）: {dsr:.6f}` 与 SR₀ 同型（**DV-11**）。
  - **P2「`method="none_single_trial"` 命名与 `corrected` 语义易误读」「`n_attempts` 为调用方自报 fail-open」「零离散 `no_dispersion` 与理论等价性」「`corrected=True` 为 per-run 语义而非全局能力」= 已披露但披露不足** → **不改代码、加固披露**：DESIGN §3.1 三条披露段 + §9 O-2 审计链补记、IMPL §9.2（**DV-12**）。
  - **P3「旧文案『未做多重检验校正（无 trials 登记）』残留」**：仅存于**历史**文档（`DESIGN_a_13_research_watermark.md:61` / `IMPL_a_13_research_watermark.md:61` / `DESIGN_backtest_validation.md:356` / RESEARCH 系列）；`tests/ web/ scripts/` **零命中** → 不改写历史文档（登记于 §10 既存项）。
  - **P3「manifest → 报告审计链未取证」**：用 **E2 探针证伪**——真实引擎跑一次后 `manifest.config.trials` 为 6 键 dict、`additional_info["trials"]["sr0"]=0.031491966026915` 与按 manifest 重算 SR₀ **逐位相等**。**证据（E2）**：`s10_manifest_chain.txt`。
- [x] **异质性如实披露**：两轮复审均由**同一会话内的独立子代理**（`Explore`，只读隔离、无共享推理上下文）执行，基座与本会话同源（DeepSeek-V4.1-Flash），**非同模型异构**；「独立」成立为「无共享上下文 + 无写权 + 独立取证」，**真异构独立性待人工判定**。

### 12.3 取证矩阵（E1-E5）

- [x] **E1 可重放命令**：G1..G8 九条 + T-R1..T-R7 七条，读数见本节表头，原始输出落 `%TEMP%\up051b8_step10\`（仓外）；`git show --stat d350cd7` → 11 files / +1153 / −42；零改动面定向 diff 空。**场景理由**：门禁须可被第三方在任意时点重放，故一律落原始文件而非转述。
- [x] **E2 运行时脚本**（`probe_manifest_chain.py`，仅本步使用）：**场景理由**——「配置 → `setup()` → 引擎 → `manifest.config.trials` → `additional_info["trials"]` → 报告文本」链上的**数值一致性**无法由静态读码证明（P3 主张恰指此链无取证），故真实跑一次完整回测并读回三处产物。**读数**：`manifest_exists=True`；`config_trials` = 6 键 dict（含 `trial_sharpe_ratio_std: 0.02`）；`additional_trials` = 7 键（`corrected: true` / `dsr: 0.8386731941108984` / `method: dsr` / `n_attempts: 20` / `n_trials: 10` / `search_id: audit-chain-01` / `sr0: 0.031491966026915`）；`recomputed_sr0=0.031491966026915` → **equals_additional=True**；`returns_len=19`。**输出**：`s10_manifest_chain.txt`（首跑 `ModuleNotFoundError: _synth_fixture` → 补 `sys.path.insert(...\tests)` 后成功，如实披露）。
- [x] **E3 静态读码（绑 `d350cd7`）**：契约锁 **10/10 定位**——L1 `test_validation_declaration.py:48`｜L2 `:59`｜L3 `:81`｜L4 `test_a13_research_watermark.py:95`｜L5 `:97-99`（文案单源 `_WATERMARK_REASON_TEXT → KNOWN_LIMITATIONS`）｜L6 `:107-112` + `:115-134`（八行真值表）+ `:151+`（per-run 无 banner）｜L7 `:191`｜L8 `test_o_a13_1_benchmark_link.py:227`｜L9 `test_golden_baseline.py:23-44`｜**L10 两处** `test_a13:215-222` + `test_o_a13_1:278-286`（6 参数逐字）。另：`generate_report` 第 6 参数为 **keyword-only**（`core/analytics.py:599-602`），26 处调用点（含 `examples/full_backtest_demo.py:814`、`core/engine_v2.py:2404`）零破坏。
- [x] **E4 盲区扫描（发现 0 项未登记消费点）**：三面——① 全仓 `.py` 关键词 `multiple_testing|MULTIPLE_TESTING|build_research_watermark|requires_research_watermark|trials_context|TrialsContext|evaluate_trials` → **158 处 / 126 行 / 9 文件**，逐文件落点全部在本批改动面内（5 `core/` + 4 `tests/`），**未登记消费点 0**；② 非 `.py` 运行时面（`web/` `scripts/` `services/` 模板）**0 命中**（474 处全在 `docs/` + `CHANGELOG.md`）；③ `generate_report(` 调用点 **26 行**，全部 ≤5 位置参数或纯关键字，新增参数无破坏。**另发现 1 项既存非缺陷**：历史文档 4 文件旧文案（上节 P3-1，登记不改写）。**证据（E4）**：命令与计数如上。
- [x] **E5 未覆盖清单（仅登记，禁止进入结论）**：① O-6 DSR 原文付费墙未回读（公式**单源**）；② O-2 逐条 trial 明细 / 并发写 / 重复计数未做；③ O-3 有效独立试验数（相关性修正）未做；④ O-1 `batch_backtest` 自动登记未做；⑤ O-7 README 测试数徽章陈旧（1144）；⑥ 历史文档旧文案 4 文件；⑦ 本机 G4 用 `.venv` 解释器（CI 用系统 `Python312`，见 §7 披露）；⑧ `n_attempts` 为调用方自报，引擎无法内部核验。

### 12.4 CI 与关闭

- [x] **feat 提交 → CI 六 job 全绿**：`d350cd7` `feat(p051b-8): trials 登记 + DSR 多重检验校正（per-run corrected，未登记保留水印）`（**11 files / +1153 / −42**，新增 `core/trials.py` 与 `tests/test_u_p051b_8_trials_multiple_testing.py`）→ push `5cbb11d..d350cd7` → **run `49507814274`**：`quality` 7m03s / `test (3.11)` 4m05s / `test (3.12)` 3m31s / `install-check` 53s / `lock-check` 9s / `arch-check` 12s，**6/6 success**。**证据（E1）**：`gh run view 49507814274 --json jobs`。
- [x] **docs 关闭提交**：PROGRESS §1.4 L203 翻 done（**定点编辑**）+ §3.160 台账段 + 四文档表头收口 + 本 §12 → push → CI 复跑（**仅 `.md` 变更，零代码面**；docs 提交 hash 无法自指，以 feat `d350cd7` + run `49507814274` 为准）。
- [x] **本文件状态行**改为「**批次关闭（Step 1-10 完成）**」并填 feat hash + CI run。
