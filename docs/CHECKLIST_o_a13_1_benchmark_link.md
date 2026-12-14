# CHECKLIST — O-A13-1：基准数据链路（benchmark）

> **批次**：O-A13-1（观察项承接；A-13 关闭时登记的「基准数据链路独立批次」）
> **日期**：2026-12-15
> **状态**：**批次关闭（Step 7-10 完成，2026-12-15）**。Step 9 实测（TDD 红→绿两读数见 §7；G1-G8 见 §6）→ Step 10 ADD 四阶段（§12.1）+ 两轮 RULE-5 复审（§12.2）+ 取证矩阵 E1-E5（§12.3）全部完成；feat `5d69221`（10 files +680/−20）→ CI run `49369312373` **六 job 全绿**；docs 关闭提交 = 本提交（PROGRESS L210 done + §3.159 + 四文档状态收口）。DoD D1-D10 全勾（§2）。
> **上游**：[RESEARCH](RESEARCH_o_a13_1_benchmark_link.md)（Step 2 复审 **PASS-WITH-COMMENTS** 0 P1 / 2 P2 / 12 P3 全落回，§10）/ [DESIGN](DESIGN_o_a13_1_benchmark_link.md)（Step 4 复审 **PASS-WITH-COMMENTS** 0 P1 / 0 P2 / 3 P3 全落回，§11）/ [IMPL](IMPL_o_a13_1_benchmark_link.md)（Step 6 复审 **PASS-WITH-COMMENTS** 0 P1 / **1 P2** / 7 P3 全落回，§12）
> **基线（`d88646a`，2026-12-15 实测）**：collect **1930**（4.01s）/ 全量 **1929 passed + 1 skipped** / mypy **170 files 0** / black **367** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0 / 覆盖率 **90.36%** / `-k golden` **25**。
> **目标终态**：collect **1942**（+12）；全量 **1941 passed + 1 skipped**；mypy **171 files 0**；black **369**（S3c 归一化后）；lint 3 kept；lock exit 0；coverage **≥85**；本批 **12/12**；T-R1..T-R6 全绿；CI **6 job**。（Step 7 预注册时点值；Step 10 因 T-OA13-13 修订为 collect **1943** / 全量 **1942 passed + 1 skipped** / 本批 **13/13**，见 §4 与 §6）
> **契约**：SPEC_PROCESS L137（每项写 **DoR / DoD**；**禁止无证据的 ✅**）｜L140（Step 10 取证矩阵 E1-E5）｜L413-417（证据分级表）

---

## 1. DoR（进入 Step 7 前置）

- [x] **R1** 四文档链齐全且互引完整：RESEARCH（F-01..F-16 / K-1..K-4 / U-OA13-1..7）→ DESIGN（D-OA13-1..14 / INV-OA13-1..11 / T-OA13-1..12 / R-OA13-1..9）→ IMPL（C-OA13-1..10 / S0-S4 / T-R1..T-R6 / G1-G8）→ 本 CHECKLIST。**证据（E1）**：三文件存在且表头互引；本节回链三文档（`RESEARCH §10` / `DESIGN §11` / `IMPL §12`）。
- [x] **R2** RESEARCH Step 2 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 12 P3）→ 全落回；2 P2（empyrical 末版年份、0.1.10 版本级锚点错配）与 12 P3 逐条落回。**证据（E3）**：RESEARCH §10.1-10.5（`L1@d88646a` 文档级回链）。
- [x] **R3** DESIGN Step 4 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3）→ 全落回；契约锁 7 处逐处对上、E2 独立复现 9/8/末日重复、反方 5 决策全维持、归因扭曲零发现、U-OA13-4 修订显式登记。**证据（E3）**：DESIGN §11 复审表。
- [x] **R4** IMPL Step 6 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 7 P3）→ 全落回；P2-1（88 列 vs 仓内 100 列）处置为 S3c 归一化 + G5 改写；7 条 P3 全落回。**证据（E3）**：IMPL §12。
- [x] **R5** 无未决 P1/P2；U-OA13-1..7 全裁决（D-OA13-1/4/5/6/7/8/13）；O-OA13-1..4 已登记；PROGRESS L210 原登记「指数 pkl 加载」按用户裁决**范围收窄**并显式披露。**证据（E3）**：DESIGN §8、IMPL §10、本文件 §10。
- [x] **R6** 基线读数入档并实测复核：collect **1930**（4.01s，本文件落笔前实测）；全量 **1929+1**、mypy **170·0**、black **367**、lint **3 kept**、lock **exit 0**、coverage **90.36%**、golden **25/1930**（Step 6 复审实测）。**证据（E1）**：`pytest tests/ --collect-only -q -p no:cacheprovider` → `1930 tests collected in 4.01s`。
- [x] **R7** 落码前现场：HEAD `d88646a`；工作树恰 **3 个未跟踪文档**（RESEARCH / DESIGN / IMPL）；`git diff` 与 `git diff --cached` 为空（零源码改动）。**证据（E1）**：`git log --oneline -1` + `git status --porcelain`（Step 7 实测）。
- [x] **R8** 新测试文件命名无冲突：`tests/test_o_a13_1_benchmark_link.py` 不存在（`NO_CONFLICT`）；命名沿用 `test_u_tsp_1_lookahead.py` 先例。**证据（E1）**：`Test-Path` 实测。
- [x] **R9** 零新增依赖：pyproject `dependencies` / uv.lock 无新增条目；`core/benchmark.py` 落在既有 `core*` 包内，打包发现规则无需改。**证据（E3）**：IMPL §11.4 + §12 版本核验表（numpy 2.4.6 / pandas 3.0.3 / pytest 9.0.3 / black 26.5.1）。

---

## 2. DoD（批次关闭条件；Step 9/10 回填）

- [x] **D1** 基准构造三函数落地：等权（mask 感知、复用 `create_benchmark_from_universe`）、市值加权（缺失收益权重重归一）、`compute_active_metrics`（交集 + 双侧 NaN 剔除 + 不 ffill；算术/几何超额；TE/IR）。**DoD**：T-OA13-1/2/3/4/10 通过 + mypy 171·0 + black。**证据形态**：E1（pytest）+ E2（数值探针）。**实测**：T-1/2/3/4/10 passed（`s4_g2_new.txt` 12 passed）；mypy `171 files 0`（`s4_mypy.txt`）；black 369 unchanged（`s3c_black_check.txt`）。
- [x] **D2** 配置语义：`benchmark=None` 不计算；两 token 计算；其他非 None 值 `setup()` 抛 `ValueError`；加权缺 mktcap 抛 `ValueError`。**DoD**：T-OA13-5/6/11 通过。**证据形态**：E1 + E2。**实测**：T-5/6/11 passed（`s4_g2_new.txt`）。
- [x] **D3** 能力真值化与水印减项：`BENCHMARK_SUPPORTED=True`；默认 reasons 恰 `["multiple_testing_unsupported"]`；`KNOWN_LIMITATIONS` 仍 5 条、文案改写。**DoD**：T-OA13-6 + `test_a13` T-01 通过。**证据形态**：E1 + E3。**实测**：`s3b_green_existing.txt`（`test_a13` 10 passed，含 T-01 reasons 单条 + T-08 `len(known_limitations)==5`）。
- [x] **D4** per-run 可比性：`comparable == BENCHMARK_SUPPORTED and benchmark_applied`；`benchmark_applied == (benchmark_periods >= 2)`；声明仍 10 键 / 子字典 2 键。**DoD**：T-OA13-5/6/8/9 通过。**证据形态**：E1。**实测**：T-5/6/8/9 passed（`s4_g2_new.txt`）。
- [x] **D5** 报告接线：txt/CSV 仅在 `benchmark_periods>=2` 时出现「基准与超额指标」节；无基准路径不出现；`report_data` 顶层仍 4 键。**DoD**：T-OA13-7/8 通过。**证据形态**：E1 + E2（读回产物）。**实测**：T-7/8 passed（`s4_g2_new.txt`，双路径读回产物）。
- [x] **D6** 同日重复快照去重：keep last；绝对指标仍消费原始快照列表（`trading_days` 不变）；相对指标按唯一日期计期。**DoD**：T-OA13-12 通过。**证据形态**：E1 + E2。**实测**：T-12 passed（`trading_days==9` / `periods==7` / 守恒，`s4_g2_new.txt`）。
- [x] **D7** 契约锁 7 处按 DESIGN §6 处置（5 保持 / 2 更新）；无删除断言。**DoD**：T-OA13-8 + T-R1 通过。**证据形态**：E3（`file:line@5d69221`）。**实测**：T-R1 4 passed + T-R3 10 passed + T-8 passed；E3 的 hash 绑定 = feat `5d69221`（提交后复核见 §5 注）。
- [x] **D8** 回归零扩散：T-R1..T-R6 全绿；golden 25 passed 且 `tests/golden/` 零 diff。**DoD**：T-R2 通过 + `git diff -- tests/golden/` 空。**证据形态**：E1。**实测**：`s4_tr2_golden.txt`（25 passed）+ `s4_golden_diff.txt`（0 行）；`s4_tr456.txt`（35 passed）。
- [x] **D9** 门禁 G1-G8 达目标读数（§6）。**DoD**：八项全达标。**证据形态**：E1（原始输出）。**实测**：1942 / 12 / 1941+1skip / 171·0 / 369 / 3 kept / exit 0 / 90.37%（§6 表内逐项附文件）。
- [x] **D10** 文档同步 DOC1-DOC4 + PROGRESS 关闭（feat/docs 两次提交 + CI 六 job）。**DoD**：§8 全勾。**证据形态**：E1（CI run URL / commit hash）。**实测**：DOC1-DOC4 全勾（§8）；feat `5d69221` → CI run `49369312373` 六 job 全绿（E1 `gh run view 49369312373 --json status,conclusion,headSha,jobs` → `completed / success`，headSha `5d69221`）；docs 关闭提交 = 本提交（`git show --stat`：四份批次文档 + `docs/PROGRESS.md`，代码面零改动）。docs 提交 push 后的 CI 复绿属**提交后核验**，不在本文件回写（避免自指），见 §12.4。

---

## 3. 改动验收（C-OA13-1..10）

| ID | 改动 | DoR（依据） | DoD（通过条件 + 证据形态） | 状态 |
|---|---|---|---|---|
| **C-OA13-1** | 新建 `core/benchmark.py`（2 token + `SUPPORTED_BENCHMARK_SOURCES` + `BENCHMARK_METHOD` + 3 函数） | IMPL §3.1；DESIGN §3.1 | T-1/2/3/4/10 通过；mypy 171·0；black | [x] |
| **C-OA13-2** | `core/validation.py`：`BENCHMARK_SUPPORTED=True`、文案改写、`benchmark_applied` 关键字、per-run comparable | IMPL §3.2；DESIGN §3.2 | T-6/8 + `test_a13` T-01；声明 10 键/5 条不变 | [x] |
| **C-OA13-3** | `core/analytics.py`：import、属性 + setter、去重 + 相对指标合并、txt/CSV 新节、便捷函数关键字 | IMPL §3.3/§3.7；DESIGN §3.3 | T-7/8/9/12；`report_data` 4 键；签名锁 5 项 | [x] |
| **C-OA13-4** | `core/engine_v2.py`：import、setup 校验、`_resolve_benchmark_returns`、报告接线、`additional_info["benchmark"]`、声明参数 | IMPL §3.4；DESIGN §3.4 | T-5/6/9/11 通过 | [x] |
| **C-OA13-5** | `core/config.py`：benchmark 注释改 token 语义（类型/默认值不变） | IMPL §3.5 | black 369；字段 diff 仅注释 | [x] |
| **C-OA13-6** | 新建 `tests/test_o_a13_1_benchmark_link.py` **13 例**（Step 10 追加 T-OA13-13） | IMPL §5；DESIGN §5 | S1 collection error → S2 5 passed/7 failed → S3 12 passed → Step 10 **13 passed** | [x] |
| **C-OA13-7** | `test_a13_research_watermark.py`：T-01 reasons 1 项；T-10 签名 5 项 | IMPL §3.6；DESIGN §5.2 | `test_a13` **10 passed**；无删除断言 | [x] |
| **C-OA13-8** | `test_validation_declaration.py`：L109-116 改 token + `comparable True`；docstring 订正 | IMPL §3.6；DESIGN §5.2 | `test_validation_declaration` **4 passed** | [x] |
| **C-OA13-9** | `docs/CODE_WIKI.md` + `CHANGELOG.md` | IMPL §3.7 | DOC1/DOC2 读回 | [x] |
| **C-OA13-10** | `docs/PROGRESS.md`：L210 行 done + §3 台账 + 批次关闭 | IMPL §3.7；DESIGN §9（范围收窄） | DOC4 定点 diff（禁 replace_all） | [x] |

> **Step 9 回填（2026-12-15）**：C-OA13-1..8 全绿，证据 = `s4_g2_new.txt`（本批 12 passed）/ `s3b_green_existing.txt`（既有契约 14 passed）/ `s4_full.txt`（全量 1941 passed + 1 skipped）/ `s3c_black_check.txt`（369 unchanged）/ `s4_mypy.txt`（171·0）。**Step 10 回填**：C-OA13-9 已落笔（`CHANGELOG.md:13` + `docs/CODE_WIKI.md:763-784`，随 feat `5d69221` 提交）；C-OA13-10 随 docs 关闭提交落笔（`docs/PROGRESS.md:210` done 行 + `:4267-4275` §3.159 台账）→ 翻 `[x]`。

---

## 4. 测试验收（T-OA13-1..12 + T-R1..T-R6）

> **术语全集（Step 8 S8-4 补链）**：token 两值 = `universe_equal_weight` / `universe_mktcap_weight`；相对指标九键 = `benchmark_total_return` / `portfolio_aligned_total_return` / `excess_return_arithmetic` / `excess_return_geometric` / `active_return_annual` / `tracking_error` / `information_ratio` / `benchmark_periods` / `benchmark_excluded_periods`；status 两值 = `applied` / `insufficient_overlap`。与 DESIGN §3 / IMPL §3 逐字一致。

| ID | 用例 | DoR | DoD（通过条件） | 状态 |
|---|---|---|---|---|
| **T-OA13-1** | 等权 + mask + 复用一致性 + 输入只读 | IMPL §5 | 手算值一致；与 `create_benchmark_from_universe` 一致 | [x] |
| **T-OA13-2** | 市值加权 + 缺失收益重归一 + 输入只读 | IMPL §5 | `[20/600, 6/300, 10/600]` | [x] |
| **T-OA13-3** | 源校验 5 分支 | IMPL §5 | None/两 token 通过；两 ValueError | [x] |
| **T-OA13-4** | 主动指标手算 + 守恒 + 不足期 | IMPL §5 | TE/IR/算术/几何一致；不足期只回计数 | [x] |
| **T-OA13-5** | 引擎等权集成 | IMPL §5 | applied/status/periods/method/comparable 全断言 | [x] |
| **T-OA13-6** | 引擎无基准 | IMPL §5 | 无 benchmark 键；reasons 1 项；comparable False | [x] |
| **T-OA13-7** | 报告双路径 | IMPL §5 | 有基准两节出现；无基准不出现 | [x] |
| **T-OA13-8** | 契约锁 | IMPL §5 | 10 键/5 条/6 键/4 键/两签名 | [x] |
| **T-OA13-9** | 对齐不足 + 缺 buyable | IMPL §5 | analytics periods 1；引擎 status/comparable；RuntimeError | [x] |
| **T-OA13-10** | OS-1/OS-2 公式对拍 | IMPL §5 | TE/IR 公式恒等（非运行时库） | [x] |
| **T-OA13-11** | setup 拒绝 | IMPL §5 | 两 ValueError（官方指数 / mktcap_file） | [x] |
| **T-OA13-12** | 同日快照去重 | IMPL §5 | `trading_days==9`、`periods==7`、守恒 | [x] |
| **T-OA13-13** | **Step 10 追加**：退化 TE → IR 0.0（精确 0 / 浮点近零 / 非退化三态） | DESIGN D-OA13-6 + R-OA13-6（Step 10 P2-2 落回） | `information_ratio == 0.0` 且 `tracking_error <= IR_TE_EPSILON`；非退化仍 `mean*252/TE` | [x] |
| **T-R1** | `pytest tests/test_validation_declaration.py -q` | DESIGN §6/§5.2 | **4 passed** | [x] |
| **T-R2** | `pytest tests/ -k golden -q` | DESIGN INV-9 | **25 passed** + golden 零 diff | [x] |
| **T-R3** | `pytest tests/test_a13_research_watermark.py -q` | IMPL §3.6 | **10 passed** | [x] |
| **T-R4** | `pytest tests/test_attribution.py -q` | DESIGN INV-10 | 全绿（复用不改签名/行为） | [x] |
| **T-R5** | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | DESIGN INV-2 | 全绿 | [x] |
| **T-R6** | `pytest tests/test_config_v2.py tests/test_compatibility.py -q` | DESIGN §3.6 旁路 | 全绿 | [x] |

> **Step 9 实测（2026-12-15）**：T-OA13-1..12 = `s4_g2_new.txt`（**12 passed**，S1 红 → S2 5/7 → S3 全绿，§7 F2/F3/F4）；T-R1/T-R3 = `s3b_green_existing.txt`（**4 passed** / **10 passed**）；T-R2 = `s4_tr2_golden.txt`（**25 passed, 1917 deselected**）+ `s4_golden_diff.txt`（**0 行**）；T-R4/T-R5/T-R6 合并跑 = `s4_tr456.txt`（**35 passed**）。
> **Step 10 追加（2026-12-15）**：T-OA13-13 落码后本批 **13 passed**（`g2_new_after_fix.txt`）；**目标计数随之修订**：G1 1942 → **1943**、G2 12 → **13**、G3 1941+1 → **1942 passed + 1 skipped**（修订理由 = 审计 P2-2 修复，非计划外扩张）。

---

## 5. 契约锁验收（7 处，DESIGN §6）

| # | 锁 | 位置 | DoR（DESIGN §6 处置） | DoD（验收证据） | 状态 |
|---|---|---|---|---|---|
| 1 | `len(known_limitations)==5` | `test_validation_declaration.py` L59 | 保持 | T-R1 | [x] |
| 2 | `len(known_limitations)==5` | `test_a13_research_watermark.py` L175（基线 L178） | 保持 | T-R3 | [x] |
| 3 | 无基准 `comparable is False` | `test_validation_declaration.py` L81 | 保持 | T-R1 | [x] |
| 4 | `{"configured": True, "comparable": False}` | `test_validation_declaration.py` L116 | **更新**（token + True） | T-R1 + T-11 | [x] |
| 5 | `set(METRICS_METHOD)=={6 键}` | `test_validation_declaration.py` L63-70 | 保持 | T-R1 + T-8 | [x] |
| 6 | `set(report_data)=={4 键}` | `test_a13_research_watermark.py` L164（基线 L167） | 保持 | T-R3 + T-8 | [x] |
| 7 | `generate_report` 参数 4 项 | `test_a13_research_watermark.py` L199-205（基线 L202-206） | **更新**为 5 项（加法式） | T-R3 + T-8 | [x] |

> **非弱化判据**：第 4 处由「配置恒不可比」升级为「配置即承诺计算 + 非法 token 抛错」；第 7 处为可选关键字（默认 None），断言未删除。两处均在 DESIGN §6 登记理由与代价。
> **Step 9 实测**：7 处锁所在测试文件合计 **14 passed**（`s3b_green_existing.txt`），其中 #4 由 `False` → `{"configured": True, "comparable": True}`、#7 由 4 项 → 5 项（`benchmark_returns`）按 DESIGN §6 落地；#1/#2/#3/#5/#6 断言逐字未动。**行号漂移说明（Step 10 P3-3 订正）**：`git diff --numstat tests/test_a13_research_watermark.py` = **+3/−5**（T-01 hunk 净 −3、T-10 hunk 净 +1，文件净 −2）；锁 #2（L178→L175）、#6（L167→L164）左移 3 行成立，锁 #7 起点 L199 成立、区间含 T-10 新增行至 L205（DESIGN §6 记录的是基线 `d88646a` 位置，语义锁不变）。**E3 hash 绑定（feat 后复核，2026-12-15）**：`file:line@5d69221` 逐处复核 **7/7 命中**——#1 `test_validation_declaration.py:59`、#3 `:81`、#4 `:116`（`{"configured": True, "comparable": True}`）、#5 `:62-63`（`additional_info["metrics_method"]` → `set(method)` 6 键）、#2 `test_a13_research_watermark.py:175`、#6 `:164`（`set(report_data)` 4 键）、#7 `:199-204`（签名列表含 `benchmark_returns`）；复核方式 = E1 `Grep -n` 读工作树（代码面自 feat 提交后零改动）。未做提交后的全文逐行重读（见 §12.3 E5 ⑦）。

---

## 6. 门禁（G1-G8；Step 9 实测 / Step 10 独立重跑）

| ID | 门禁 | 命令 | 目标 | 基线 | 状态 |
|---|---|---|---|---|---|
| **G1** | collect | `pytest tests/ --collect-only -q -p no:cacheprovider` | **1943**（1930+13；Step 9 预注册 1942，Step 10 因 T-OA13-13 修订） | **1930**（4.01s） | [x] |
| **G2** | 本批用例 | `pytest tests/test_o_a13_1_benchmark_link.py -q` | **13 passed**（Step 9 为 12） | — | [x] |
| **G3** | 全量 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q -p no:cacheprovider` | **1942 passed + 1 skipped**（Step 9 为 1941+1） | 1929+1 | [x] |
| **G4** | mypy | 既有 CI 全串 | **171 files 0**（170 + `core/benchmark.py`） | 170·0 | [x] |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **369 unchanged**（S3c 归一化后） | 367 | [x] |
| **G6** | lint-imports | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** | 3 kept | [x] |
| **G7** | lock | `uv lock --check` | **exit 0** | exit 0 | [x] |
| **G8** | 覆盖率 | `pytest tests/ … --cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **≥85%** | 90.36% | [x] |

> **Step 9 实测（2026-12-15）**：G1 `1942 tests collected in 4.06s`（`s4_g1_collect.txt`）｜G2 `12 passed`（`s4_g2_new.txt`）｜G3 `1941 passed, 1 skipped in 197.34s`（`s4_full.txt`）｜G4 `Success: no issues found in 171 source files`（`s4_mypy.txt`）｜G5 `369 files would be left unchanged`（`s3c_black_check.txt`）｜G6 `Contracts: 3 kept, 0 broken`（`s4_lint_imports.txt`）｜G7 `Resolved 124 packages in 7ms` exit 0（`s4_lock_check.txt`）｜G8 `Total coverage: 90.37%`（`s4_coverage.txt`，1940 passed + 1 skipped + 1 deselected）。八项全达标。
> **Step 10 独立重跑（P2-2 修复后，`%TEMP%\oa13_1_step10\`）**：G1 `1943 tests collected in 3.65s`（`g1_collect_after_fix.txt`）｜G2 `13 passed`（`g2_new_after_fix.txt`）｜G3 `1942 passed, 1 skipped in 191.63s` exit 0（`g3_full_after_fix.txt`）｜G4 `171 source files, 0 issues`（`g4_mypy_after_fix.txt`）｜G5 `369 unchanged`（`g5_black_after_fix.txt`）｜G6 `3 kept, 0 broken`（`g6_lint_after_fix.txt`）｜G7 `exit 0`（`g7_lock_after_fix.txt`）｜G8 `Total coverage: 90.41%`（`g8_coverage_after_fix.txt`，1941 passed + 1 skipped + 1 deselected，261.00s，exit 0）。**八项全达标**（G1/G2/G3 因 T-OA13-13 各 +1，与 §4 修订目标一致）。

> **执行纪律**：G5 用锁定版 black 隔离运行，**禁用 `uv run`**（会 prune 本地 web extra）；G8 的 `COVERAGE_FILE` 指仓外 + `-p no:cacheprovider`；G3/G8 的 `MPLBACKEND=Agg`。
> **DoR / DoD**：G1-G8 是 **D9** 的 DoD 工具集；其 DoR 依据 = IMPL §8（目标读数 / 基线 / 执行纪律）。

---

## 7. 红→绿证据（TDD；Step 9 执行，F5 两读数）

| ID | 阶段 | 动作 | 目标读数 | 证据路径（待填） | 状态 |
|---|---|---|---|---|---|
| **F1** | S0 | 现场记录 + collect | HEAD `d88646a`；3 文档；**1930** | `%TEMP%\oa13_1_step9\s0_baseline.txt` | [x] |
| **F2** | S1 红 | 仅落 C-OA13-6 | **collection error**（`ModuleNotFoundError: No module named 'core.benchmark'`；1 error / 0 collected） | `s1_red.txt` | [x] |
| **F3** | S2 绿 | 仅落 C-OA13-1 | **5 passed / 7 failed**（T-1/2/3/4/10 绿） | `s2_partial.txt` | [x] |
| **F4** | S3a | 落 C-OA13-2..5 | 新文件 **12 passed**；三处契约锁预期红 | `s3a_green_new.txt` + `s3a_existing_red.txt` | [x] |
| **F5** | S3b | 落 C-OA13-7/8 | `test_a13` 10 passed；`test_validation_declaration` 4 passed | `s3b_green_existing.txt`（**14 passed**） | [x] |
| **F6** | S3c | 锁定版 black 归一化 | 纯格式化；`black --check .` **369 unchanged** | `s3c_black.txt`（4 reformatted）+ `s3c_black_check.txt`（369） | [x] |
| **F7** | S4 | G1-G8 + T-R1..T-R6 | 全绿 | `s4_g1_collect.txt` / `s4_g2_new.txt` / `s4_full.txt` / `s4_mypy.txt` / `s4_lint_imports.txt` / `s4_lock_check.txt` / `s4_coverage.txt` / `s4_tr2_golden.txt` / `s4_tr456.txt` / `s4_golden_diff.txt` | [x] |

> S1 红态必须在任何 C-OA13-1..5 落码前执行并留存原始输出；落码后基线变化不可重放。
> **两读数（F5）**：红 = S1 `exit 2 / 1 error / 0 collected`；绿 = S3b `exit 0 / 14 passed`。S3c 后 G2/G3/G8 均在格式化后重跑，读数不变（`s4_*`）。

---

## 8. 文档同步验收（Step 9/10 时点）

- [x] **DOC1** `CHANGELOG.md`：`[Unreleased] → ### Changed` 首条 O-A13-1（token 语义 / 新模块 / 水印减项 / per-run comparable / 报告节 / 门禁读数 / CHECKLIST 链接）。**证据**：`CHANGELOG.md:13` 单条 diff + 读回（含 Step 10 回填的 `13 例` / `collect 1930 → 1943` / `1942 passed + 1 skipped` / `coverage 90.41%` / 退化 TE 判据）。
- [x] **DOC2** `docs/CODE_WIKI.md`：报告产物表补「基准与超额指标」行；`generate_report` 签名补 `risk_free_rate` / `benchmark_returns`；补 token / per-run / `additional_info["benchmark"]` 键集 / 退化 TE 保护说明。**证据**：`docs/CODE_WIKI.md:763-784` diff + 读回。
- [x] **DOC3** 四文档状态收口：RESEARCH/DESIGN/IMPL/CHECKLIST 表头状态与下游链接回写 Step 9/10 实测。**证据**：`RESEARCH:4` / `DESIGN:9` / `IMPL:8` / 本文件 `:5` 四条状态行均改「批次关闭（Step 1-10 完成，2026-12-15）」并附 feat `5d69221` + CI run `49369312373` 读数（随 docs 关闭提交落笔）。
- [x] **DOC4** `docs/PROGRESS.md`：§1.4 L210 行翻 done（**定点编辑，禁 replace_all**）+ §3 新台账段（十步读数 / 门禁 / O-OA13-1..6 / 范围收窄声明）+ 批次关闭（feat + docs 两次提交 + CI run）。**证据**：`docs/PROGRESS.md:210` O-A13-1 行翻「✅ 已关闭（2026-12-15，§3.159）」+ `docs/PROGRESS.md:4267-4275` 新增 §3.159 七条台账（定点 Edit，未用 replace_all）+ `git log`（feat `5d69221`；docs = 本提交）。

---

## 9. 红线（违反即退回）

- [x] **X1** 声明契约：`validation_declaration` 10 键 / schema `"1.0"` / limitations 5 条 / `benchmark` 2 键逐字保持。**证据**：T-R1 + T-8（`s3b_green_existing.txt` 14 passed / `s4_g2_new.txt` 12 passed）。
- [x] **X2** 指标契约：`METRICS_METHOD` 6 键逐字不变；`report_data` 顶层 4 键不变。**证据**：T-R1 + T-8 + T-R3（同上两文件）。
- [x] **X3** 数值零扩散：无 benchmark 路径指标键集/数值不变；golden 25 零 diff。**证据**：T-6 + T-R2 + `git diff -- tests/golden/` 空（`s4_tr2_golden.txt` 25 passed / `s4_golden_diff.txt` 0 行）。
- [x] **X4** 公共签名：`PerformanceAnalyzer.generate_report` 参数表不变；`generate_report` 仅加法式关键字（默认 None）。**证据**：T-8（签名锁 5 项，`s4_g2_new.txt`）。
- [x] **X5** 零新增依赖：`pyproject.toml` / `uv.lock` 零 diff；`uv lock --check` exit 0。**证据**：`git diff --stat` 两文件空（`s4_git_diffstat.txt` 仅 6 文件）+ G7（`s4_lock_check.txt`）。
- [x] **X6** 不实现官方指数点位 / 不改 V3：`core/data.py`、`core/engine_v3_vector.py`、`filter/`、`services/`、`live/` 零 diff；官方指数仅注册表 seam。**证据**：`git status --porcelain` 五路径为空（`s4_git_status.txt`）。
- [x] **X7** 不静默降级：未支持 token / 缺 mktcap 在 setup 期抛错；对齐不足显式 `insufficient_overlap`。**证据**：T-9 + T-11（`s4_g2_new.txt`）。
- [x] **X8** 无 ffill / 无伪造指标：`<2` 期只回计数，不产出 TE/IR。**证据**：T-4 + T-9（`s4_g2_new.txt`）。
- [x] **X9** 不夹带遗留：U-P051b-8（trials ledger）、P-046d（换手 L1/TE 实现）、P-060c、U-VR-4 零改动。**证据**：改动面闭合为 2 新 + 6 改 + 4 文档（`s4_git_status.txt`），相关路径零 diff。
- [x] **X10** 诚实边界：不得写「已与 empyrical/ffn 对拍通过」；只能写「公式级对拍」。**证据（E3 + E4）**：扫描范围 = `CHANGELOG.md:13`（O-A13-1 条目）+ `docs/CODE_WIKI.md` 基准节 + 四份批次文档关键词扫（`对拍通过|已与 empyrical|运行时对拍|公式级`）；**发现 0 处**「已与 empyrical/ffn 对拍通过」式表述——CHANGELOG 写「公式级对拍（非与 empyrical/ffn 的运行时对拍）」，其余命中均为禁令或限定语（独立审计第一轮 §5 + 第二轮 E 项复核）。

---

## 10. 未决与承接登记

| ID | 内容 | 处置 |
|---|---|---|
| **U-OA13-1..7** | 基准源 / 对齐 / 超额口径 / 能力常量 / 文案 / V3 / TE-IR | 全部已裁决（DESIGN §8 D-OA13-1/4/5/6/7/8/13） |
| **O-OA13-1** | 图表叠加基准曲线（展示层） | 不在本批；IMPL §10 登记 |
| **O-OA13-2** | 官方指数 pkl 数据接入与 token | 不在本批；PROGRESS L210 原登记「指数 pkl 加载」**范围收窄**，显式披露于 DESIGN §9 / IMPL §10 |
| **O-OA13-3** | 自定义固定权重基准 | 不在本批；需新配置字段与校验面 |
| **O-OA13-4** | per-run「无基准」水印原因 | 不在本批；当前由 `declaration.benchmark.configured=False` 表达 |
| **O-OA13-5** | **Step 10 新登记**：`core/metrics.py` `sharpe_ratio` 的 `annual_volatility <= 0` 精确判零与本批 IR 的 `IR_TE_EPSILON` 退化判据不同族——`sharpe_ratio` 遇浮点近零波动同样会产出天文数字 | 不在本批（改 `sharpe_ratio` 会触 golden 与 `METRICS_METHOD` 口径）；需另立批次统一「退化波动」判据 |
| **O-OA13-6** | **Step 10 新登记**：引擎层 `universe_mktcap_weight` 真实装配路径（`dm.mktcap` 加载/对齐）无用例绑定——T-2 只覆盖纯函数、T-11 只覆盖 `setup()` 缺 mktcap 拒绝 | 本批以 E2 探针覆盖（`%TEMP%\oa13_1_step10\e2_mktcap_engine.py`，三场景 `failures=0`）；后续测试批补用例绑定 |
| **遗留（不夹带）** | U-P051b-8 / P-046d / P-060c / U-VR-4 | 零改动（X9） |

---

## 11. Step 8 一致性校验（2026-12-15 执行；机械校验脚本 `%TEMP%\oa13_1_step8_check.py`，仓内零写入）

- [x] **S8-1** 文档链：四文件 `exists=True`；互引 **9/9 True**（RESEARCH→DESIGN / DESIGN→RESEARCH,IMPL / IMPL→RESEARCH,DESIGN,CHECKLIST / CHECKLIST→三文档）。**处置**：首轮 2 处断链（RESEARCH 头缺下游链接、DESIGN 下游无文件名）已补链；复跑 9/9。
- [x] **S8-2** 计数机械核对（正则逐表数行，读数如下）：DESIGN = D **14** / INV **11** / T-OA13 **12** / R **9** / C **10** / U **7** / O **4** / 契约锁 **7**；IMPL = C **10** / T-R **6** / G **8**；CHECKLIST = DoD **10** / C **10** / T-OA13 **12** / T-R **6** / 契约锁 **7** / G **8** / X **10** / S8 **7** / F **7**。ID 全集交叉：`C-OA13-1..10` 三文档 **True×30**；`T-OA13-1..12` 三文档全集 **OK**（首轮 IMPL 缺字面 ID → §5 补 12 条编号映射后复跑 OK）；`T-R1..6` / `G1..8` 双文档无缺失。**探针伪差披露**：契约锁行首跑 6≠7 系正则 `^\| \d+ \| \`` 漏匹配无反引号首列的行#3，两表实际均 7 行（DESIGN L440-446 / CHECKLIST L88-94），修正口径 `^\| [1-7] \|` 后 7/7。
- [x] **S8-3** 契约锁 7 处源码定位（`d88646a`）：#1 L59 / #2 L178（`len(known_limitations)==5`）、#3 L81（`comparable is False`）、#4 L116（`{"configured": True, "comparable": False}`）、#5 L63（`set(method)=={`，经 `additional_info["metrics_method"]` ← engine_v2 L2389-2390 `{**METRICS_METHOD, ...}`）、#6 L167（`set(report_data)` 4 键）、#7 L202-206（`generate_report` 参数列表）——**7/7 与 DESIGN §6 逐行一致**；行5 别名注已补进 DESIGN §6。**探针误报披露**：#5 首跑 FAIL 系条件要求测试体内出现字面 `METRICS_METHOD`，实际经别名中转，语义锁成立。
- [x] **S8-4** 术语一致：token 两值 / 相对指标九键 / status 两值在 DESIGN / IMPL / CHECKLIST **missing=∅×3**（首轮 CHECKLIST 缺 2 token + 5 键名 → §4 补「术语全集」行后复跑归零）。
- [x] **S8-5** 差异声明：IMPL 收敛声明（`_resolve_benchmark_returns`）**True**；`BENCHMARK_METHOD` 两条字符串 DESIGN↔IMPL **逐字一致 True**；无未声明偏差。
- [x] **S8-6** 无「无证据 ✅」：`[x]` 恰 **9** 行（L15-23）全部位于 §1 DoR（§2 起始 L27 之前）且证据标注 **9/9**；`[ ]` 待执行 **39**（DoD / C / T / G / F / DOC / X / §12 零预填）。**Step 9 时点复核**：`[x]` **34** / `[ ]` **14**；新增 25 个 `[x]`（D1-D9 / C-1..8 / T-1..12+R1..R6 / 锁 7 / G1-G8 / F1-F7 / X1-X9 去重后）逐条附证据文件，剩余 14 个全为 Step 10 项（D10 / DOC1-4 / X10 / ADD 四阶段 / RULE-5 / 两次提交）。
- [x] **S8-7** 范围收窄五处口径：DESIGN 含「范围收窄」**True** / IMPL 含 O-OA13-2 + 官方指数 **True** / CHECKLIST 含「范围收窄」**True** / PROGRESS L210 原登记含「指数 pkl」**True** / RESEARCH §1 范围关键词 **True**——五处一致。

> **Step 8 结论**：三对文档对齐（RESEARCH↔DESIGN / DESIGN↔IMPL / IMPL↔CHECKLIST）；**4 处差异全部落回**（S8-1 补链 ×2、S8-2 IMPL 编号映射、S8-4 CHECKLIST 术语全集）+ 2 处探针口径修正如实披露；复跑 **全绿**。放行 Step 9。

---

## 12. Step 10 占位（ADD 四阶段 + 取证矩阵 + RULE-5 复审 + CI）

### 12.1 ADD 四阶段结论（2026-12-15 执行）

- [x] **A** 架构（Architecture）：改动面闭合——`core/benchmark.py`（新建）+ `core/{validation,analytics,engine_v2,config}.py` 接线 + `tests/test_o_a13_1_benchmark_link.py`（新建）+ 两个既有契约测试的登记更新；`git status --porcelain` 实测无越界（`core/data.py` / `core/engine_v3_vector.py` / `core/attribution.py` / `core/metrics.py` / `filter/` / `services/` / `live/` / `pyproject.toml` / `uv.lock` / `tests/golden/` 零 diff）。三处收敛（`_resolve_benchmark_returns` 抽取、`benchmark_info` 局部变量 + 条件插入、`assert dm_benchmark is not None`）均在 IMPL §3.4 改动 B/C/D 登记。**证据**：E1 `s4_git_status.txt` / `s4_git_diffstat.txt`。
- [x] **D** 设计（Design）：IMPLEMENTATION ↔ DESIGN 逐项对齐——独立审计 Phase 1 给出 D-OA13-1..14 与 INV-OA13-1..11 **全部有实现**的逐条 `file:line`；Phase 2 未发现静默偏离（等权 mask + 复用 `create_benchmark_from_universe`、市值加权仅在有效成分内归一且不 ffill、交集 + 双侧 dropna、TE/IR 口径、不足期只回计数、同日去重 keep last 六项逐条核验）。**唯一口径修订** = D-OA13-6/R-OA13-6 的退化 TE 判据（精确 0 → `<= IR_TE_EPSILON`），已同步 DESIGN / IMPL / 代码 / 方法字符串 / CODE_WIKI，并新增 T-OA13-13 绑定。**证据**：E3 读码（未绑 hash）+ E1 `g2_new_after_fix.txt`。
- [x] **D** 依赖（Dependency）：零新增依赖（`pyproject.toml` / `uv.lock` 零 diff，`uv lock --check` exit 0）；`core/benchmark.py` 落在既有 `core*` 包内，打包发现规则未变；仅用 numpy / pandas / 既有 `core.attribution` / `core.metrics` 常量；无许可证面变动。**证据**：E1 `g7_lock.txt` / `s4_git_diffstat.txt`。
- [x] **A** 文档（Documentation）：DOC1（CHANGELOG 首条）/ DOC2（CODE_WIKI 产物表 + 注记 + 签名）已落笔并读回；DOC3（四文档状态收口）与 DOC4（PROGRESS L210 + §3.159）在 docs 关闭提交落笔。**审计窗口披露**：DOC1/DOC2 落笔发生在 Step 10 审计窗口内（独立审计 P2-1），本文件 §12.2 显式登记，避免后续复核混读两套状态。**证据**：E1 `git diff -- CHANGELOG.md docs/CODE_WIKI.md`（随 feat `5d69221` 提交；docs 关闭提交绑本提交）。

### 12.2 RULE-5 复审记录（独立 agent，只读 + 反方角色；2026-12-15 两轮）

- [x] **第一轮（全量 ADD 审计）**：**PASS-WITH-COMMENTS（0 P1 / 2 P2 / 3 P3）**。Phase 0 零发现（词表 22 项扫描 DESIGN 全文，唯一命中为「被拒绝方案」描述）；Phase 1 D-OA13-1..14 + INV-OA13-1..11 全部有实现（逐条 `file:line`）；Phase 2 无静默偏离（六项口径逐条核验）；Phase 3 零设计外派生（三处收敛均在 IMPL §3.4 登记）；Phase 4 per-run `comparable` / 水印 reasons / 无基准零扩散成立。契约锁 7 处逐处核验（#4 语义强化、#7 加法式 5 参数，断言未删）。**P2-1** 审计窗口内工作树漂移（DOC1/DOC2 落笔发生在审计中，CHECKLIST 状态未同步）→ §12.1 A-文档项已显式登记；**P2-2** 退化 TE 浮点近零 → IR 4.88e16 → 已修（`IR_TE_EPSILON` + T-OA13-13）；**P3-1/2/3** DESIGN §3.3 注解、IMPL §1 numstat 订正、CHECKLIST §5 行号漂移口径——全部落回。
- [x] **第二轮（定点复验）**：**PASS-WITH-COMMENTS（0 P1 / 1 P2 / 2 P3）**。A 修复正确性 PASS（`BENCHMARK_METHOD` 仍 9 键；`information_ratio` 字符串代码/DESIGN/IMPL 三处逐字一致；自跑探针：近零 TE 5.17e-16 / 2.75e-17 → IR 0.0 且 TE 如实回报；非退化 TE/IR 逐位相等）；B 契约未破 PASS（自跑 **27 passed** = 13+10+4；collect **1943**；契约锁 7 处 `file:line` 复核）；C P3-1/2/3 闭环 PASS（自行重跑 `git diff --numstat` 逐项一致；`core/benchmark.py` 116 行 / 测试 403 行）；D 新增偏离扫描 **发现 0 项**（`core/benchmark.py` 本轮仅 4 处变更，对齐/不足期/其余 8 键逐字未变；`core/metrics.py` / `attribution.py` / golden / pyproject / uv.lock 仍零 diff）；E X10 **发现 0 处**违规表述；F P2-1 实质风险已消解 → **判闭环，残留降 P3**（文档状态行收口）。**新增 P2** = G8 after-fix 未跑完即已标 `[x]` + CHANGELOG 占位符 `COVERAGE_PENDING` → 已按实测收口（G8 `90.41%` / 1941 passed + 1 skipped + 1 deselected，exit 0；CHANGELOG 占位符已替换；§6 增 after-fix 读数行）；**新增 P3** = 绝对阈值量纲未披露 → 已补入 DESIGN R-OA13-6 / IMPL §7。
- **异质性如实披露**：两轮 reviewer 与实现者**同基座（MiniMax-M4）新会话**——只消除记忆污染，未消除同分布盲区；RULE-5 判据「审查者基座/会话独立」中的**真独立性仍待人工判**（SPEC_PROCESS L583「真独立性人工判」）。两轮均全程只读（无 Edit/Write/git 写操作）。
- **审计窗口口径**：第一轮审计期间实现侧落笔 DOC1/DOC2；第二轮复验期间实现侧在跑 G8。两轮 `core/` 与 `tests/` 的 `git diff --numstat` **零变化**（可复核），审计结论以「审计时点读数」为准。**E3 绑定**：两轮读码时 HEAD 仍为 `d88646a`（未绑 hash）；feat 提交 **`5d69221`** 后代码行号已冻结，本节与 §12.3 的 `file:line` 均按该提交复核（docs 关闭提交后本文件自身的行号不参与代码证据）。

### 12.3 取证矩阵（RULE-6：E1-E5 × 覆盖项 × 诚实结果；2026-12-15 已回填）

| 证据等级 | 取证手段 | 覆盖审计项 | 可重放性 | 诚实结果（2026-12-15 实测） |
|---|---|---|---|---|
| **E1** | `git status --porcelain` / `git diff --stat` / `--collect-only` / `pytest -q` / black / mypy / lint-imports / `uv lock --check` / coverage 原始输出（`%TEMP%\oa13_1_step9\` + `%TEMP%\oa13_1_step10\`） | G1-G8、T-R1..T-R6、X1-X9 | 第三方可原样重放 | **八门禁全达标**：1943 / 13 passed / 1942 passed + 1 skipped / 171 files 0 / 369 unchanged / 3 kept, 0 broken / exit 0 / **90.41%**；T-R1 4、T-R2 25（golden 0 行 diff）、T-R3 10、T-R4-6 合并 35；改动面闭合（2 新 + 6 改 + 文档），`pyproject.toml` / `uv.lock` / `core/data.py` / `engine_v3_vector.py` / `attribution.py` / `metrics.py` / `filter/` / `services/` / `live/` / `tests/golden/` 零 diff |
| **E2** | ① 实现侧 `%TEMP%\oa13_1_step10\e2_mktcap_engine.py`（真实引擎夹具，场景理由 = T-2/T-11 未覆盖引擎 mktcap 装配路径；含 S2 单只成分缺失重归一、S3 全市场缺失两个对抗场景）② 审计侧 `python -B -c` 内联探针 ×6（手算复算 / NaN 不 ffill / disjoint 索引 / TE 近零 / `pct_change` 行为 / 不足期） | T-1/2/4/9/12/13、D1/D5/D6、O-OA13-6 | 可重跑但场景自选（已附场景理由 + 对抗场景） | 引擎 mktcap 三场景 `failures=0`（S1 `7/0`、S2 `7/0` 重归一、S3 `6/1` 排除；9/9 相对键；IR 与几何恒等式成立）；等权 `[0.02, 0.04/3, 0.02]`、加权 `[20/600, 6/300, 10/600]` 与手算逐值一致；基准中间 NaN → `periods 3 / excluded 1`（无 ffill）；disjoint → `periods 0 / excluded 2`；**发现 1 项**（TE 近零 → IR 4.88e16）→ 已修并由 T-OA13-13 绑定 |
| **E3** | 静态读码 `file:line@5d69221`（feat 提交后代码行号冻结，绑定见 §12.4） | 契约锁 7 处、接口签名、import 方向、D-OA13-1..14 / INV-OA13-1..11 逐条定位 | 可核对但随重构腐烂（**审计时点未绑 hash，feat 提交后按提交复核**） | 契约锁 **7/7** 定位（#1 L59 / #2 L175 / #3 L81 / #4 L116 / #5 L63 / #6 L164 / #7 L199-205）；`information_ratio` 方法字符串代码 / DESIGN / IMPL **三处逐字一致**；Phase 1 逐条定位全部命中；**发现 1 项**（DESIGN §3.3 注解不一致）→ 已修；feat 后按 `5d69221` 复核契约锁行号 **7/7 命中**（§5 注） |
| **E4** | 盲区扫描（独立审计第一轮 §5）：tests/ 全目录 `performance_metrics\|additional_info`（63 行）、`performance_report.txt\|performance_metrics.csv`（6 行）、全仓 `benchmark\s*=\s*["']`（13 行）、`tests/_golden_cases.py` 读码；实现侧 X10 关键词扫 | 未覆盖既有断言、golden 影响面、报告读取点、token 爆炸半径、诚实边界 | 不可直接重放（已声明扫描范围） | **发现 0 项**会因新增 metrics 键 / `additional_info["benchmark"]` / txt-CSV 新节而变红的既有断言（命中均为负向断言或按具体键取值）；**发现 0 个**使用失效 token 的配置样例；X10 关键词扫 **发现 0 处**「已与 empyrical/ffn 对拍通过」。零发现均已声明扫描范围（未按 RULE-6(c) 触发降级重扫，因同范围已有 E1 全量回归交叉验证） |
| **E5** | 推测 / 未执行 | — | 无证据 | **禁止进入结论**；仅列未覆盖项（见下） |

> **诚实结果纪律**：「发现 N 项」（N≥1）合法；零发现不得直接判合规，须声明扫描范围或降级重扫（SPEC_PROCESS L289-294）。

**未覆盖项（E5，不进入结论）**：① 真实 mktcap 数据下的市值加权路径（E2 为合成面板）；② `compute_active_metrics(periods≠252)` 时阈值仍按年化 TE 绝对值比较的行为；③ benchmark 侧注入重复日期索引 / 非 DatetimeIndex 的行为（推测可能抛错或静默 0 期，**未取证**）；④ `benchmark` 为不可哈希类型时的 `frozenset` 成员判断（配置类型为 `str | None`，不进入结论）；⑤ empyrical/ffn sdist 函数体未解包复核（沿用 RESEARCH 锚点，X10 只核表述）；⑥ `filter/universe_filter_clean.py` L494-495 的 oracle 模式 buyable 口径未做源码级复核；⑦ 审计时点的 E3 读码未绑 hash（HEAD `d88646a`）——feat 提交后代码行号冻结，契约锁 7 处已按 `5d69221` 复核命中（§5 注，E1 `Grep -n`），但**未做提交后的全文逐行重读**；⑧ 独立审计两轮均未重跑 G3/mypy/black/lint/lock/coverage（读实现侧仓外产物）。

### 12.4 CI 与关闭（2026-12-15 执行）

- [x] feat 提交（代码 + 测试 + CHANGELOG + CODE_WIKI）→ push → CI **6 job** 全绿；记录 run ID。**实测**：feat **`5d69221`**（`feat(oa13-1): universe 代理基准 + 相对指标（TE/IR/算术几何超额）`，10 files **+680/−20**）→ `d88646a..5d69221 master -> master`；**CI run `49369312373`**：`status=completed / conclusion=success`（headSha `5d69221`），六 job 全绿——test (3.12) 19:10:54→19:16:40 / test (3.11) 19:10:55→19:16:26 / quality 19:10:55→19:15:06 / install-check 19:10:54→19:11:53 / lock-check 19:10:55→19:11:03 / arch-check 19:10:54→19:11:06（E1 `gh run view 49369312373 --json status,conclusion,headSha,jobs`）。
- [x] docs 关闭提交落笔（PROGRESS L210 done + §3.159 台账 + 四文档状态收口 + 本节）。**证据**：本提交 `git show --stat` = `docs/RESEARCH_o_a13_1_benchmark_link.md` / `docs/DESIGN_o_a13_1_benchmark_link.md` / `docs/IMPL_o_a13_1_benchmark_link.md` / `docs/CHECKLIST_o_a13_1_benchmark_link.md` / `docs/PROGRESS.md`（代码面零改动）。
- [ ] docs 提交 push 后 CI 复绿核验——**提交后动作**，本提交内无法取证，故不预填 `[x]`（SPEC_PROCESS L137「禁止无证据的 ✅」）；核验命令 = `gh run list --limit 2` / `gh run view <id> --json status,conclusion,jobs`，读数写入 Step 10 批次终报（沿用 A-06 先例：docs 关闭提交只记录 feat CI run）。
- [x] 本 CHECKLIST 状态行改为「批次关闭（Step 7-10 完成）」并填 feat hash + CI run。**证据**：本文件 L5；docs hash = 本提交自身（`git log --oneline -1` 复核）。
