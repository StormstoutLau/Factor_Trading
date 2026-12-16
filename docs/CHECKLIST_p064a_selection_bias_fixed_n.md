# CHECKLIST — P-064a：选择偏差固定 N 最小集（M1→M3→M7→M2）（Step 7）

> **批次**：P-064a（U-1 裁决 B1c 第一批）
> **日期**：2026-12-16
> **状态**：**Step 7-10 完成**（2026-12-16；Step 9 TDD 落码 19 passed，Step 10 独立审计 PASS-WITH-COMMENTS 0 P1 / 2 P2 / 10 P3 全落回；代码未提交，待用户显式授权）。实测列按 RULE-1 禁预填：源码/测试/门禁项在 Step 7 均为 `✅（见 §10）`，文档项在 Step 10 收口后均 ✅。
> **上游**：[DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)（Step 4 PASS 0/0/0）／[IMPL_p064a](IMPL_p064a_selection_bias_fixed_n.md)（Step 6 PASS-WITH-COMMENTS 0 P1/1 P2/6 P3 全落回）
> **基线（`f6eb4b0`；2026-12-16 实测）**：collect **1975** / 全量 **1974 passed + 1 skipped** / mypy **173 files 0** / black **373 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit **0** / `-k golden` **25** / 覆盖率基线 90.52%
> **目标终态**：collect **1994**（+19）；全量 **1993 passed + 1 skipped**；mypy **175 files 0**；black **377 unchanged**（373 + 4 新 `.py`）；lint 3 kept；lock exit 0；覆盖全量 ≥85% 且 `core/selection.py` / `core/negative_control.py` 各 ≥90%；本批 **19/19**；T-R 全绿；golden **25** 零重录。

---

## 1. 就绪检查（DoR，Step 7 现场）

| # | 检查 | 读数 | 结果 |
|---|---|---|---|
| **R1** | 上游三文档（RESEARCH / DESIGN / IMPL）均完成复审并放行 | Step 2 PASS-WITH-COMMENTS；Step 4 PASS；Step 6 PASS-WITH-COMMENTS | ✅ |
| **R2** | 基线可复现 | collect **1975**（`pytest tests/ --collect-only -q -p no:cacheprovider`，2026-12-16 实测） | ✅ |
| **R3** | 基线回归面例数 | p062 **16** / batch **6** / u_p051b_8 **16** / p051c_oos **11** / lookahead **27** / golden **25** / validation **4** + a13 **10** / walk_forward **6** + engine **6** | ✅ |
| **R4** | 无新依赖 / 无新环境变量 / 无网络 | `pyproject.toml` / `uv.lock` 零改动；零新依赖 | ✅ |
| **R5** | 接口签名与落点可核对 | IMPL §4 13 行 + §3 代码块，Step 6 沙箱编译/mypy 通过 | ✅ |
| **R6** | 范围守卫已知 | N-1..N-8 命令化（IMPL §10） | ✅ |
| **R7** | 文档链齐备 | 四文档（RESEARCH_p064 / DESIGN_p064a / IMPL_p064a / 本文件）互相引用 | ✅ |

---

## 2. 实施项验收（C-1..C-5）

| # | 验收项（DoD） | 证据出口 | 实测（Step 9 回填） |
|---|---|---|---|
| **C-1** | `core/selection.py` 新建：M1 4 类 + M2 4 类 + `ConfirmationLedger` + 异常 + 常量；仅 stdlib+numpy；无 import batch/engine_v2/manifest/trial_ledger | 文件存在 / grep import / T-1..T-10 / T-14 | ✅（见 §10） |
| **C-2** | `core/negative_control.py` 新建：`run_leakage_oracle` + `run_placebo_audit` + 报告类；复用 `check_lookahead` / `deflated_sharpe_ratio` / `per_period_sharpe`；零 I/O | 文件存在 / T-15..T-19 | ✅（见 §10） |
| **C-3** | `core/trial_ledger.py` 加法：`SearchProvenance`；`SearchOptions` +2；`TrialRecord` +6；`append` 省略 None 新键；CSV 9 列 / summary 9 键不变 | diff / T-11 / T-12 / T-R1 | ✅（见 §10） |
| **C-4** | `batch_backtest/engine.py` opt-in：`_run_search(..., *, kind="grid")`；预注册加载→候选/窗口校验→预检→ledger→写 prereg.json；`provenance_active` 门控；per-trial data_fp cache；失败 trial 带 provenance | diff / T-3/T-4/T-6/T-8/T-12(d)/T-13/T-14 | ✅（见 §10） |
| **C-5** | 新测试 2 文件 19 例（14+5）全绿 | `pytest tests/test_p064a_fixed_n_selection.py tests/test_p064a_negative_control.py -q -p no:cacheprovider` | ✅（见 §10） |

---

## 3. 不变式验收（INV-1..INV-12）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **INV-1** | 默认零行为：`search=None` 不变；旧 `SearchOptions()` JSONL 12 键、CSV 9 列、summary 9 键 | T-12(a)(d) / T-R1 / T-R2 | ✅（见 §10） |
| **INV-2** | P-062 契约保持：record 默认往返相等；CSV 9 列；summary 9 键；backfill 6 键 | T-R1 / T-12 | ✅（见 §10） |
| **INV-3** | M1 确定性：枚举顺序/计数/指纹；超限展开前拒绝；`max_rounds=1` | T-1 / T-2 | ✅（见 §10） |
| **INV-4** | 执行前 fail-fast：加载/候选/禁键/窗口/预检/因子批 → `TrialLedger` 前抛错 | T-4 / T-6 / T-8 | ✅（见 §10） |
| **INV-5** | 预注册不可篡改：不可覆盖；`content_hash` 覆盖全部字段；`load` 重算校验 | T-6 / T-7 | ✅（见 §10） |
| **INV-6** | 确认集一次性：二次同 hash 抛错且日志不追加；不同 hash 独立；只追加 | T-9 / T-10 | ✅（见 §10） |
| **INV-7** | 搜索窗口与确认集不重叠：`end_date` 必填严格 ISO；`start_date` 可 None；`end_date < confirm_set.start`；禁窗口键 | T-4 / T-8 | ✅（见 §10） |
| **INV-8** | provenance 诚实：`provenance_active` 门控；未提供 None；`data_slice` per-trial cfg + 缓存；失败 trial 有值 | T-12 / T-13 / T-14 | ✅（见 §10） |
| **INV-9** | 旧 JSONL 行回读兼容（新字段默认 None） | T-12(a) / T-R1 | ✅（见 §10） |
| **INV-10** | 泄漏 oracle：默认 ramp → passed True；全 0/NaN → passed False；非零常数 10.0 → passed True（perturb） | T-15 / T-16 | ✅（见 §10） |
| **INV-11** | 安慰剂：确定性；`n_finite==n_experiments` 且 rate ≤ max_rate；假阳性=DSR≥1−α；0<α≤0.5 | T-17 / T-18 | ✅（见 §10） |
| **INV-12** | 零新依赖；禁改核心文件零 diff；`trial_ledger` 不 import `selection` | git diff / grep | ✅（见 §10） |

---

## 4. 测试验收（T-1..T-19）

| # | 验收项 | 断言要点（详见 IMPL §5） | 实测（Step 9） |
|---|---|---|---|
| **T-1** | M1 校验与枚举 | 枚举顺序/计数；重复/空/上限/`max_rounds` → `HypothesisError`；不物化 | ✅（见 §10） |
| **T-2** | M1 往返与指纹 | 往返/16 hex/敏感性/归一/拒绝非标量/1·1.0·True 互异 | ✅（见 §10） |
| **T-3** | M1+M2 绑定 happy path | 2 trial；prereg.json/相等；prereg_hash；data_slice；`rec.get("code_hash") is None`；summary 9 键 | ✅（见 §10） |
| **T-4** | M1/M2 绑定拒绝 | 候选多/少；窗口键；因子批（run_factors 含空列表 / run_all_factors）→ `PreregViolationError`；零副作用 | ✅（见 §10） |
| **T-5** | M2 预注册校验 | metric/n_budget/区间/日期非法 → `PreregError`；n_budget>候选数允许 | ✅（见 §10） |
| **T-6** | M2 写读与不可覆盖 | 含 schema/content_hash；二次写拒绝；预先存在 ledger_dir/prereg.json → `PreregError` 且无 trials | ✅（见 §10） |
| **T-7** | M2 篡改/损坏拒绝 | 篡改/删键/加键/坏 JSON/缺文件/未知 schema → `PreregError` | ✅（见 §10） |
| **T-8** | M2 窗口守卫 | `end_date` None/非法/等于/晚于 → 拒绝；`start_date=None` 允许；`start>end` 拒绝；ledger 未建 | ✅（见 §10） |
| **T-9** | M2 确认集一次性 | 首次记录；二次/新实例二次 → `ConfirmationAlreadyUsedError`；不同 hash；非法参数 → `PreregError` | ✅（见 §10） |
| **T-10** | M2 账本回读与边界 | 缺文件空；自动建目录；坏行/缺键/非 dict → `PreregError`；不自动生成 | ✅（见 §10） |
| **T-11** | M3 `SearchProvenance` | 默认 None；非法字符串/温度/bool → `ValueError`；frozen；SearchOptions 默认 None | ✅（见 §10） |
| **T-12** | M3 JSONL 加法与契约 | (a) 旧 12 键；(b) 新字段保留；(c) CSV 9 列/summary 9 键；(d) 引擎旧路径 12 键 | ✅（见 §10） |
| **T-13** | M3 引擎 provenance | 显式字段；factor grid 两 data_fp；显式 data_slice；失败 trial；run_factors | ✅（见 §10） |
| **T-14** | M1-M3 端到端 | prereg+provenance 全产物；summary 9 键；records 字段；last_search | ✅（见 §10） |
| **T-15** | M7 泄漏 oracle 默认 | passed True；detected/no_difference；checked>0；boundary；to_dict 5 键 | ✅（见 §10） |
| **T-16** | M7 oracle 边界 | 全 0 → passed False；全 10.0 → detected True；now/cut_points 确定；自定义 ramp | ✅（见 §10） |
| **T-17** | M7 placebo 默认与判别力 | 确定性；passed True；n_finite==n；公式；monkeypatch 0.99/NaN/边界 | ✅（见 §10） |
| **T-18** | M7 placebo 参数与复现 | 非法参数 → ValueError；seed 可复现 passed True | ✅（见 §10） |
| **T-19** | M7 端到端噪声 | dsr 有限 <0.95；corrected True；水印 False（P03 参数，axis=0） | ✅（见 §10） |

---

## 5. 契约锁验收（L1..L10）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **L1** | P-062 16 例全绿（record/CSV/summary/默认零行为/7 键/隔离） | T-R1 | ✅（见 §10） |
| **L2** | U-P051b-8 16 例（`core/trials.py` 零改） | T-R3 | ✅（见 §10） |
| **L3** | P-051c 四测试文件零改（`oos.py`/`lifecycle.py` 零改） | T-R4 + git diff | ✅（见 §10） |
| **L4** | walk_forward 6 + engine 6（零改） | T-R8 | ✅（见 §10） |
| **L5** | validation 4（零改） | T-R7 | ✅（见 §10） |
| **L6** | watermark 10（零改） | T-R7 | ✅（见 §10） |
| **L7** | lookahead 27（零改；只读复用） | T-R5 | ✅（见 §10） |
| **L8** | golden 25 零重录 | T-R6 / G9 | ✅（见 §10） |
| **L9** | 门禁计数增量对账 1975→1994 / 173→175 / 373→377 | G1/G4/G5 | ✅（见 §10） |
| **L10** | batch 6 例 + 旧路径 12 键 | T-R2 + T-12(d) | ✅（见 §10） |

---

## 6. 回归与门禁（T-R / G）

| # | 项 | 目标 | 实测（Step 9） |
|---|---|---|---|
| **T-R1** | `test_p062_search_trial_registration.py` | 16 passed | ✅（见 §10） |
| **T-R2** | `test_batch_backtest.py` | 6 passed | ✅（见 §10） |
| **T-R3** | `test_u_p051b_8_trials_multiple_testing.py` | 16 passed | ✅（见 §10） |
| **T-R4** | `test_p051c_oos.py` | 11 passed | ✅（见 §10） |
| **T-R5** | `test_u_tsp_1_lookahead.py` | 27 passed | ✅（见 §10） |
| **T-R6** | `-k golden` | 25 passed 零重录 | ✅（见 §10） |
| **T-R7** | validation 4 + watermark 10 | 14 passed | ✅（见 §10） |
| **T-R8** | walk_forward 6 + walk_forward_engine 6 | 12 passed | ✅（见 §10） |
| **G1** | collect | **1994**（1975+19） | ✅（见 §10） |
| **G2** | 本批两测试文件 | **19 passed** | ✅（见 §10） |
| **G3** | 全量 pytest | **1993 passed + 1 skipped** | ✅（见 §10） |
| **G4** | mypy CI 全串 | **175 files 0** | ✅（见 §10） |
| **G5** | black --check .（26.5.1） | **377 unchanged** | ✅（见 §10） |
| **G6** | lint-imports | **3 kept, 0 broken** | ✅（见 §10） |
| **G7** | uv lock --check | **exit 0** | ✅（见 §10） |
| **G8** | 覆盖率 | 全量 ≥85%；`selection.py` / `negative_control.py` ≥90% | ✅（见 §10） |
| **G9** | golden | **25** 零重录 | ✅（见 §10） |

---

## 7. 范围守卫（N-1..N-8）

| # | 验收项 | 命令 | 实测 |
|---|---|---|---|
| **N-1** | 无 P-064b 语义 | 新源码（含 untracked）词边界 grep `\bnested\b|\bpurge\b|\bembargo\b|robust_score|ReleaseGate` → 0 | ✅（见 §10） |
| **N-2** | 无 P-064c 语义 | `core/trials.py` diff 空；grep `\bn_eff\b|\bmcs\b|\bspa\b|e-process|online_fdr` → 0 | ✅（见 §10） |
| **N-3** | 禁改核心文件 | `git diff -- core/engine_v2.py core/oos.py core/lifecycle.py core/walk_forward.py core/walk_forward_engine.py core/validation.py core/trials.py core/lookahead.py` 空 | ✅（见 §10） |
| **N-4** | 旧路径零行为 | T-R1/T-R2 + T-12(a)(d) | ✅（见 §10） |
| **N-5** | 零依赖/CI/脚本 | `git diff -- pyproject.toml uv.lock .github/workflows/` 空；`git status --porcelain -- scripts/` 空 | ✅（见 §10） |
| **N-6** | 改动面限定 | `git status --porcelain` + `git diff --stat` 仅 §1 清单 + docs | ✅（见 §10） |
| **N-7** | CSV/summary 契约 | T-12(c) + T-R1 | ✅（见 §10） |
| **N-8** | 无 LLM/网络 | 新源码 grep `\brequests\b|\bhttpx\b|\bopenai\b|\banthropic\b|urllib.request` → 0 | ✅（见 §10） |

---

## 8. 文档与提交（DOC）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **DOC1** | `CHANGELOG.md` 追加 P-064a 条目 | diff | ✅ |
| **DOC2** | `docs/CODE_WIKI.md` 增补 `core/selection.py` / `core/negative_control.py` / `SearchProvenance` 等条目 | diff | ✅ |
| **DOC3** | PROGRESS §1.4 P-064a 行翻 done + §3.x 记录 | diff | ✅ |
| **DOC4** | 四文档头部状态收口 | diff | ✅ |

---

## 9. 实施偏差预登记（DV）

| # | 预测 | 触发 / 处置 |
|---|---|---|
| **DV-1** | S1 红态可能是 2 collection errors 或 1 error + 空收集 | 以实际输出记录，不改预期 |
| **DV-2** | T-13 `factor_files` 网格长 `param_id` 经 sanitize_token | 若 Windows 路径问题改短参数场景并记 DV；Step 6 沙箱实测目录可行 |
| **DV-3** | T-17/T-19 数值细节（随机数流） | 断言用公式/上限而非固定 `false_positives`（除实测为 0）；Step 6 沙箱已测 T-19 与 DESIGN 一致 |

---

## 10. 实测记录（2026-12-16 Step 9-10 回填）

- **S1 红态（先落两测试文件、未落实现）**：`pytest tests/test_p064a_fixed_n_selection.py tests/test_p064a_negative_control.py -q -p no:cacheprovider` → **2 errors / 0 collected / exit 2**（`ModuleNotFoundError: No module named 'core.selection'`；`ModuleNotFoundError: No module named 'core.negative_control'`）。
- **S2/S3a（落码后复跑）**：落 C-1 `core/selection.py` + C-2 `core/negative_control.py` + C-3 `trial_ledger.py` + C-4 `batch_backtest/engine.py` → **19 passed in 34.30s**（首次）；增强测试断言后 **19 passed in 51.84s**；T-10 路径名去歧义（`nested`→`absent_parent`，N-1 用）后单测 **1 passed in 3.37s**。**DV-4（如实）**：未单独运行 S2 部分绿中间态，S1 后一次性落码至全绿（原预测 S2 部分绿；不影响 TDD 红→绿记录）。
- **C-1..C-5 落码落盘**（`git status --porcelain` 新文件行数；Step 10 修复后终态）：`core/selection.py` **518** 行；`core/negative_control.py` **185** 行；`tests/test_p064a_fixed_n_selection.py` **880** 行 / 14 例；`tests/test_p064a_negative_control.py` **190** 行 / 5 例。修改：`core/trial_ledger.py` **+44/−0**；`batch_backtest/engine.py` **+94/−4**（`git diff --numstat`）。
- **门禁读数（E1）**：
  - **G1** collect：`1994 tests collected in 4.55s`（1975+19；Step 10 修复后复测）✅
  - **G2** 本批：**19 passed**（Step 10 修复后复跑：无覆盖 44.96s；带覆盖 60.10s）✅
  - **G3** 全量：首跑 **1993 passed + 1 skipped in 374.24s**（rename 前）；**Step 10 修复后终态复跑 1993 passed, 1 skipped, 410 warnings in 523.86s**（exit 0，见 §10.1）✅
  - **G4** mypy CI 全串：`Success: no issues found in 175 source files` ✅（173+2）
  - **G5** black：`377 files would be left unchanged`（锁定 26.5.1；373+4）✅
  - **G6** lint-imports：`3 kept, 0 broken`（99 files / 212 deps）✅
  - **G7** `uv lock --check`：`Resolved 124 packages` exit 0 ✅
  - **G8** 覆盖率（本批两测试文件 + `--cov=core.selection --cov=core.negative_control`；Step 10 修复后复测）：`core/selection.py` **98%**（324 stmts / 8 miss：71,338-344）；`core/negative_control.py` **98%**（100 stmts / 2 miss：124,157）；合计 **98%**（424 stmts / 10 miss）✅（阈值各 ≥90%；全量覆盖率未重采，E5 披露）
  - **G9** golden：`-k golden` → **25 passed, 1969 deselected**（25.37s；Step 10 修复后复测）✅
- **回归 T-R（E1）**：合并命令 `new 19 + batch 6 + lookahead 27 + validation 4 + a13_watermark 10 + walk_forward 6 + walk_forward_engine 6 + p051c_oos 11 + u_p051b_8 16` → **105 passed in 66.55s**；`test_p062_search_trial_registration.py` 单独 → **16 passed in 67.64s**；`-k golden` → **25 passed in 21.56s**（全部零失败/零改）。
- **范围守卫（E1，含 untracked 源/测文件）**：N-1 词边界 grep → **0**；N-2 → **0**（`core/trials.py` diff 空）；N-3 禁改文件 `git diff --name-only` → **空**；N-5 `pyproject.toml`/`uv.lock`/`.github/workflows/` diff **空**、`git status --porcelain -- scripts/` **空**；N-8 → **0**；N-4/N-7 由 T-R1/T-R2 + T-12(a)(c)(d) 覆盖；N-6 文件清单 = `CHANGELOG.md`、`batch_backtest/engine.py`、`core/trial_ledger.py`、`docs/CODE_WIKI.md`、`docs/PROGRESS.md` + `core/selection.py`、`core/negative_control.py`、两份新测试、四份 P-064 文档（均在允许面内）。
- **测试质量**：19/19 通过；T-17 mutation 判别力（恒 0.99 → passed False、恒 NaN → n_finite=0 & passed False、边界 1−α 计入 / 1−α−1e−12 不计入）通过；T-16 全 0/全 10.0 对照通过；T-13 per-trial `data_fp` 与独立 `data_fingerprint(cfg_i)` 逐位相等；T-12(d) 旧路径 JSONL 恰 12 键。
- **DV 实际登记**：DV-1（S1 红态确为 2 errors/0 collected）；DV-2（`factor_files` 网格 sanitize 后目录可行，T-13 通过）；DV-3（T-17 默认 0/200、T-19 `dsr` 有限且 <0.95、`corrected=True`，断言用上限/公式通过）；**DV-4**（S2 未单独运行，见上）。

### 10.1 最终复跑（Step 10 修复后，2026-12-16）

- **全量**：`pytest tests/ -q -p no:cacheprovider` → **1993 passed, 1 skipped, 410 warnings in 523.86s (0:08:43)**（exit 0；1 skip 为既有 numba `importorskip`）。
- **本批**：19 passed（44.96s）；带覆盖 `--cov=core.selection --cov=core.negative_control` → 19 passed in 60.10s，`core/selection.py` **98%**（324 stmts / 8 miss：71,338-344）、`core/negative_control.py` **98%**（100 stmts / 2 miss：124,157），合计 **98%**（424 stmts / 10 miss）。
- **golden**：`-k golden` → **25 passed, 1969 deselected in 25.37s**（零重录）。
- **门禁复测**：collect **1994**（4.55s）；mypy **175 files 0**；black **377 files unchanged**；lint **3 kept, 0 broken**；`uv lock --check` **exit 0**（Resolved 124 packages）。
- **结论**：Step 10 修复后终态全绿，与 Step 9 首跑通过数一致；G2/G3/G8/G9 终态读数以本小节为准。先前后台复跑（修复前启动）不作为终态依据。

---

## 11. Step 8 一致性校验（2026-12-16 执行完毕）

- **四文档交叉一致**：RESEARCH_p064（§1.4 P-064a 边界）↔ DESIGN_p064a（D/INV/T/L/R/N/O 编号连续）↔ IMPL_p064a（C-1..C-5、S0-S4、13 接口、10 低效排除、DV-1..3、门禁 1994/175/377）↔ 本 CHECKLIST（R1-R7 / C1-C5 / INV12 / T19 / L10 / T-R8 / G1-G9 / N8 / DOC4）。
- **机械检查**：见 Step 9 附表（编号计数、术语一致、门禁数字逐字一致、基线/目标一致）。Step 7 现场实测基线 collect **1975**、T-R 例数 16/6/16/11/27/25/4+10/6+6 全部与 IMPL §6 一致。
- **一致性发现**：0 P1 / 0 P2；Step 8 范围守卫 N-1..N-8 口径与 IMPL §10 逐字对齐；无悬空引用。
- **放行**：Step 8 PASS → 进入 Step 9 TDD。

---

## 12. Step 10 审查验收（2026-12-16 执行完毕；代码未提交）

- **独立审计**：只读 general-purpose 子代理执行 ADD 四阶段审计 + RULE-5 定点复审，结论 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 10 P3）**；主体设计与实现全对齐、无 P1。
- **P2 落回（2/2）**：
  - **P2-1** `_HASH_RE` 用 `$` 锚点允许 64 hex 后尾随换行 → `consume("a" * 64 + "\n")` 可绕过一次性消费；改 `\A[0-9a-f]{64}\Z`（`_DATE_RE` 同步收紧）；T-9 增尾随换行拒绝断言。
  - **P2-2** `load_preregistration` 读非 UTF-8 文件时 `UnicodeDecodeError` 逃逸（非 `PreregError`）；except 捕获 `UnicodeDecodeError` 统一转 `PreregError`；T-7 增坏编码字节用例。
- **P3 落回（10/10）**：
  - P3-1 `ParamDomain` values 仅接受 list/tuple（拒绝 set/dict/str）；P3-2 `Preregistration.metric` 先 `isinstance(str)` 校验；P3-3 `_run_search` 循环变量 `kind` 改名 `error_category`（不覆盖参数）；P3-4 `prereg_path` 非 grid 检查前移至 `if not units` 之前（`run_factors([], prereg)` 抛 `PreregViolationError`），T-4 补空列表断言。
  - P3-5 PROGRESS §1.4 补建 **U-P064a-1 / U-P064a-2 / O-P064a-3** 三行（混型域 canonical 互异但 `_param_id` 可能撞键，与 O-P062-8 交互）。
  - P3-6/7/8 测试断言补强：T-2 容器候选（list/dict/NaN/float/bool）；T-7 坏编码；T-9 尾随换行 hash；T-10 坏 `at` / 空行 / 坏 hash / 非 str actor；T-14 零 `confirm_access.jsonl`；T-16 全 NaN oracle；T-17 placebo `to_dict()` 10 键。
  - P3-9 文档收口：本文件 / [DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md) / [IMPL_p064a](IMPL_p064a_selection_bias_fixed_n.md) 头部下游与规模（`selection.py` 518 行 / `negative_control.py` 185 行）/ [PROGRESS §3.166](PROGRESS.md) / [CODE_WIKI 13.4](CODE_WIKI.md)。
  - P3-10 CODE_WIKI 13.4 `data_slice` 行的 `\|` 转义管道残留改为无管道符表述（`;data_fp=`）。
- **Step 10 修复后复跑**：本批 **19 passed**（44.96s）；全量 **1993 passed + 1 skipped**（523.86s）；golden **25 passed**；覆盖 **98%/98%**；black **377 unchanged**（锁定 26.5.1）；mypy **175 files 0**；collect **1994**；lint **3 kept, 0 broken**；`uv lock --check` exit 0；读数详见 §10.1。
- **提交状态**：**未提交**（提交与推送需用户显式授权）；P-064b/c 范围外零夹带。
- **放行**：Step 10 通过（0 P1 残留；2 P2 + 10 P3 全落回），P-064a 收口待用户提交指令。

### 12.1 RULE-5 异构独立复审（2026-12-16，用户指令后追加）

- **执行形态**：用户「执行异构独立审查」→ 独立只读 general-purpose 子代理，**未读作者任何探针目录**（`%TEMP%\p064_step1..3`、`p064a_step4/9/10`），自写探针落 `%TEMP%\p064a_review\`（12 组，仓库零写入），全部门禁独立重放。**异质性局限如实披露**：子代理与作者同会话同基座模型，无法自证异构；独立性靠「不读作者探针 + 自写探针 + 独立重放」保障。
- **裁定**：**PASS-WITH-COMMENTS（0 P1 / 1 新 P2 / 3 P3）**；作者 2 P2 修复经独立验证在位；门禁重放与本方读数**逐项一致**（19 passed / collect 1994 / p062 16 / golden 25 / mypy 175·0 / black 377 / lint 3 kept / lock exit 0 / 契约锁 diff 空 / 范围守卫 grep 0）。未重放项（如实）：全量套件、带覆盖重跑、T-R 其余单文件。
- **F1（新 P2，已修复）**：`ConfirmationLedger.records()` 读非 UTF-8 `confirm_access.jsonl` 时 `UnicodeDecodeError` 逃逸（与 Step 10 P2-2 同型；`consume` 经 `records()` 同达）——违反「坏行 → PreregError」契约；修复 `except (OSError, UnicodeDecodeError)`（[selection.py:479](../core/selection.py#L479)），T-10 补坏编码 records + consume 双断言；修复后本批 **19 passed**（36.07s）、mypy **175·0**、collect **1994**、black **377 unchanged** 复测全绿。
- **F2（P3，记观察）**：prereg 绑定网格候选键在 cfg/optimizer/rebalance 不存在时校验全过、搜索 `status=completed`、trial 记 `param_applied=False` 但仍带 `prereg_hash`——「绑定预注册」不校验声明域键可应用，四文档此前未披露 → 落 [DESIGN_p064a §9 O-4](DESIGN_p064a_selection_bias_fixed_n.md)。
- **F3（P3，记观察）**：仅含残留 `prereg.json`（无 trials/summary，prereg 写盘后崩溃残留）的 ledger_dir 可被非 prereg 搜索复用 → 混合状态目录 → 落 [DESIGN_p064a §9 O-5](DESIGN_p064a_selection_bias_fixed_n.md)。
- **F4（P3，记观察）**：`write_preregistration` check-then-`os.replace` 跨进程竞态窗口（单进程假设内成立）→ 落 [DESIGN_p064a §9 O-6](DESIGN_p064a_selection_bias_fixed_n.md)。
- **结论**：异构复审通过；F1 已修复并复跑全绿，F2-F4 转观察行（处置候选触发条件见 DESIGN §9）；P-064a 收口维持「未提交，待用户显式授权」。
