# CHECKLIST — A-16 + A-17：V3 数据栈收敛 / CI 门禁补齐

> **批次**：A-16 + A-17（P3×2 合批；终审整改顺序的「P3 数据与门禁组」）
> **日期**：2026-12-09
> **状态**：**Step 1-10 完成，批次关闭**（Step 8 一致性复审 PASS + Step 9 TDD：S1 红 **18 failed / 0 passed** → S2 绿 **18 passed**；S4 门禁 **G1-G8 全达标**；Step 10 独立重跑 G1-G8 同值 + RULE-5 **PASS-WITH-COMMENTS** 0 P1/0 P2/4 P3 全落回 + ADD 四阶段 PASS；feat `b62eac9` 推送，CI run `48300359670` **六 job 全绿**（quality 4m30s）；验收定稿 **86/86**，见 §10/§11）。
> **上游**：[RESEARCH](RESEARCH_a_16_a_17_data_stack_ci_gates.md)（Step 2 复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/4 P3 全落回，文献 4/4、锚点 15/15、探针重放与覆盖率复算逐值一致）/ [DESIGN](DESIGN_a_16_a_17_data_stack_ci_gates.md)（Step 4 复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/4 P3 全落回，P2-1 锁版本 black 363 unchanged 实证消解）/ [IMPL](IMPL_a_16_a_17_data_stack_ci_gates.md)（Step 6 复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/3 P3 全落回 + 运行时原型五场景实证 hfq 0.0 / raw -0.5）
> **基线（`7f41c81`，2026-12-09）**：collect **1892**（Step 7 复跑 4.58s 同值）；全量 **1891 passed + 1 skipped**；mypy **169 files 0**；black **363**（锁 26.5.1 与本地 26.10.1 同值）；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；覆盖率 TOTAL **90.34%**（12,283/13,596；core 89.55 / live 92.52 / services 92.74 / strategies 93.54）。
> **目标终态**：collect **1910**（+18）；全量 **1909 passed + 1 skipped**；mypy **170 files 0**；black **365**；lint 3 kept；lock exit 0；coverage `--cov-fail-under=85` exit 0；本批 **18/18**；CI **6 job**（+quality）。

---

## 1. DoR（进入 Step 7 前置）

- [x] **R1** 四文档链齐全且引用链完整：RESEARCH（§2 C-A16-01..13/C-A17-01..10 共 23 条 / §3 E2 19/19 / §4 T1×4 / §5 M / §6 D / §8 U-O）→ DESIGN（D-A16-1..6 / D-A17-1..6 / INV-A16-1..6 / INV-A17-1..4 / 18 例 / R-A16-1..5 / R-A17-1..4）→ IMPL（C1-C9 / I-1..I-6 / S0-S4 / F-1..F-8 / T-R1..T-R5 / G1-G8）→ CHECKLIST（本文件回链三文档）。**证据**：四文件存在 + 表头三链接 + 三上游头部互引（RESEARCH §10 → DESIGN §9 → IMPL §11）。
- [x] **R2** RESEARCH Step 2 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 4 P3 + 承接）→ 全落回；文献验证 **4/4** 实抓、锚点 **15/15** hit、探针重放 19/19 OK、覆盖率复算逐值一致。**证据**：RESEARCH §10。
- [x] **R3** DESIGN Step 4 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 4 P3）→ 全落回；P2-1 black 版本漂移经 `uv tool run --from black==26.5.1 black --check .` 隔离实跑 **363 unchanged / exit 0** 同值消解。**证据**：DESIGN §9。
- [x] **R4** Step 6 实施复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3）→ 全落回；运行时原型五场景实证（hfq 拆股 `total_return=0.0` / raw `-0.5` / suspend 排除 / 行业排除 / 辅助全缺不抛错 + legacy 5 键 pickle 兼容）。**证据**：IMPL §11、`%TEMP%\a16_a17_step6\probe.py`。
- [x] **R5** 无未决 P1/P2；U-A16-1/2、U-A17-1/2 已由 D-A16-2/D-A16-5/D-A17-2/D-A17-4 裁决；O-A16-1..4 / O-A17-1..4 登记（不扩围/延后）。**证据**：DESIGN §2/§8、IMPL §8。
- [x] **R6** 基线读数与 E2 探针入档并复核：collect **1892**（Step 7 复跑 4.58s）；E2 探针 **19/19 OK / exit 0**（`%TEMP%\a16_a17_probe\probe.py`）；覆盖率 **90.34%**（JSON 复算 same）。**证据**：本文件表头、RESEARCH §3/§3.2。
- [x] **R7** 落码前基线与改动面：HEAD `7f41c81`；工作树仅 3 个新批次文档 + `docs/PROGRESS.md`（Step 7 实测 `git log -1`/`git status --short`）；生产改动面 = C1 新增 `core/v3_data_adapter.py` + C2 `core/data_v3.py` + C3 `core/engine_v3_vector.py` + C4 文档 + C7 workflow；测试面 C5 新增 + C6 五文件 11 行。**证据**：IMPL §1/§2、git 实测。
- [x] **R8** 新测试文件 `tests/test_a16_a17_data_stack_ci_gates.py` 命名无冲突（Glob `tests/test_a16_a17*` = 0）；新增符号仅在新测试文件 + 新适配模块，不污染既有生产命名空间。**证据**：Glob 实测（2026-12-09）。
- [x] **R9** S1 红态 18/18 逐用例成立预测（T-A16-01..08/12 = `ModuleNotFoundError`；T-A16-09/10 = provenance AttributeError；T-A16-11 = 懒导入首败；T-A17-01..04 = workflow 文本断言失败；T-A17-05/06 先断言失败不跑子进程）；S2 原子落码顺序 C1→C2→C3→C6→C7。**证据**：IMPL §5。

---

## 2. DoD（批次关闭条件）

- [x] **D1** A-16 适配器语义：价格经 `DataManager.get_adj_price`（raw/hfq/qfq 同源 V2）、掩码经 `UniverseFilter.build_masks()` 的 buyable/sellable、因子调用方显式透传。**DoD**：T-A16-01/02/03/08 通过（S2 **18 passed**）。
- [x] **D2** A-16 复权口径：默认 `hfq`；`raw`/`qfq` 显式可选；非法 adjustment（含 None）fail-fast `ValueError`（含允许值提示）。**DoD**：T-A16-01/02/12 通过。
- [x] **D3** A-16 掩码语义：停牌/ST/行业排除生效；辅助数据缺失不抛错、安全默认（掩码全 True + warning）；掩码 reindex 到 close 后缺失 = False，形状与 close 一致。**DoD**：T-A16-03/04/05/06 通过 + INV-A16-3。
- [x] **D4** A-16 provenance 契约：`DataLoaderV3.data_provenance` 3 键（`price_adjustment`/`masks_source`/`industry_cap`）；limitations schema **1.5** + `data_provenance` 插在 `masks_applied` 与 `price_guard` 之间，其余 16 键逐字不变。**DoD**：T-A16-09/11 通过 + C6 五文件契约锁（T-R1 **119 passed**）。
- [x] **D5** A-16 兼容零回归：`from_pandas_dataframes` 默认行为逐字不变（provenance 默认 `caller/caller/unsupported`）；save/load 保留 provenance 且旧 5 键 pickle 可 load。**DoD**：T-A16-09/10 通过 + T-R1 六文件 119 全绿 + T-R2 golden 25 零重录。
- [x] **D6** A-16 文档回写：`BACKTEST_ENGINE_UPGRADE_PLAN.md` L41「复权处理 ✅」改为调用方责任 + A-16 回链。**DoD**：C4 读回 + DOC2（单行 diff 实测）。
- [x] **D7** A-17 quality job：3.11 单版本（无 matrix）依次跑 black + coverage，`--cov-fail-under=85` 恰出现 1 次，覆盖 core/live/services/strategies。**DoD**：T-A17-01/02/04/05/06 通过 + INV-A17-1。
- [x] **D8** A-17 安装统一：test/arch 切 `uv sync --frozen --extra dev --extra services` + `uv run`，删除 pip cache；命令语义不变（测试/类型/依赖方向仅换启动器）。**DoD**：T-A17-03 通过 + INV-A17-4（YAML 解析 5 job OK）。
- [x] **D9** A-17 零新增依赖：`pyproject.toml`/`uv.lock` 零 diff；`uv lock --check` exit 0。**DoD**：X4 机械核验 + G7（exit 0）。
- [x] **D10** 门禁 G1-G8 达目标读数；C8/C9 文档同步完成；CI 首跑 6 job（含 quality）。**DoD**：§5/§7 全勾（Step 9 实测 + Step 10 独立重跑同值 + docs 关闭提交）；CI run `48300359670` **六 job 全绿**（lock-check 8s / install-check 53s / quality 4m30s / arch-check 1m8s / test 3.12 3m57s / test 3.11 3m48s）。

---

## 3. 改动验收（C1-C9）

- [x] **C1** 新建 `core/v3_data_adapter.py`（全文见 IMPL §3.1）：`build_v3_loader(dm, cfg, *, adjustment="hfq", factor=None, factor_name="factor", masks=True, include_open=False) -> DataLoaderV3`；`_validate_factor`（index/columns 与 close 不一致 fail-fast）+ `_ALLOWED_ADJUSTMENTS`（非法值 fail-fast）；`include_open=True` 且 open 缺失 fail-fast；provenance 写入。**DoR**：IMPL §3.1、DESIGN §3.1；**DoD**：T-A16-01..08/12 + mypy **170 files 0** + black。
- [x] **C2a** `core/data_v3.py`：模块常量 `DEFAULT_DATA_PROVENANCE = {"price_adjustment": "caller", "masks_source": "caller", "industry_cap": "unsupported"}`；`__init__` 增 `self.data_provenance`。**DoR**：IMPL §3.2；**DoD**：T-A16-09/10。
- [x] **C2b** `core/data_v3.py` `save()`：pickle dict 增第 6 键 `data_provenance`。**DoR**：IMPL §3.2；**DoD**：T-A16-10 往返。
- [x] **C2c** `core/data_v3.py` `load()`：`save_dict.get("data_provenance", DEFAULT_DATA_PROVENANCE)` 兼容旧 5 键 pickle。**DoR**：IMPL §3.2；**DoD**：T-A16-10 legacy 分支。
- [x] **C3a** `core/engine_v3_vector.py`：`V3_LIMITATION_SCHEMA_VERSION` **"1.4"→"1.5"**；模块 docstring L74 同步。**DoR**：IMPL §3.3；**DoD**：T-A16-11 + C6 schema 断言。
- [x] **C3b** `core/engine_v3_vector.py` limitations：`data_provenance`（取自 `dl.data_provenance`）插在 `masks_applied` 与 `price_guard` 之间。**DoR**：IMPL §3.3；**DoD**：T-A16-11（17 键 + 相邻次序）。
- [x] **C4** `docs/BACKTEST_ENGINE_UPGRADE_PLAN.md` L41：新文案（调用方提供复权价；A-16 适配器可复用 V2 复权 + 回链）。**DoR**：IMPL §3.4；**DoD**：读回 + DOC2（单行 diff 实测）。
- [x] **C5** 新建 `tests/test_a16_a17_data_stack_ci_gates.py` **18 例**（T-A16-01..12 / T-A17-01..06，全文见 IMPL §3.5）。**DoR**：IMPL §3.5、DESIGN §5；**DoD**：S1 红 **18 failed / 0 passed** → S2/S4 绿 **18 passed**。
- [x] **C6a** 5 个 A-01 测试文件 `LIMITATION_KEYS` 增 `data_provenance`（a01a L35 / a01b L40 / a01b2 L50 / a01b3 L63 / a01c L48）。**DoR**：IMPL §3.6；**DoD**：T-R1 **119 passed**。
- [x] **C6b** 5 个 A-01 测试文件 schema 断言 1.4→1.5（a01a L158 / a01b L207 / a01b2 L297 / a01b3 L264 / a01c L266）。**DoR**：IMPL §3.6；**DoD**：同 C6a。
- [x] **C6c** `test_a01c` L371 `assert len(module.LIMITATION_KEYS) == 16` → **17**（跨 4 模块循环断言，DESIGN Step 4 P3-1）。**DoR**：IMPL §3.6；**DoD**：同 C6a；diff 实测 5 文件恰 **11 行**。
- [x] **C7a** `.github/workflows/tests.yml`：test job（hunk 1）切 setup-uv 0.11.14 + `uv sync --frozen --extra dev --extra services` + `uv run` 三条命令，删除 pip cache。**DoR**：IMPL §3.7 hunk 1；**DoD**：T-A17-03 + workflow diff。
- [x] **C7b** 新增 `quality` job（hunk 2，插在 test 与 lock-check 之间）：3.11 单版本 + `MPLBACKEND: Agg` + `uv run black --check .` + coverage 命令含 `--cov-fail-under=85`。**DoR**：IMPL §3.7 hunk 2；**DoD**：T-A17-01/02/04（YAML 解析 jobs = test/quality/lock-check/arch-check/install-check）。
- [x] **C7c** arch-check（hunk 3）切 uv sync + `uv run lint-imports`；`lock-check` 与 `install-check` **逐字保留**。**DoR**：IMPL §3.7 hunk 3 + 注；**DoD**：T-A17-03 + INV-A17-2 + X5。
- [x] **C8** `CHANGELOG.md` 一条：A-16 适配器 + schema 1.5 + `data_provenance` + 默认 hfq/raw 可选/行业上限仍 unsupported；A-17 quality job + 阈值 85 + uv sync --frozen + lock/install 保留；门禁读数 + CHECKLIST 链接。**DoR**：IMPL §3.8；**DoD**：DOC1（`[Unreleased] → ### Changed` 首条已写入）。
- [x] **C9** `docs/PROGRESS.md`：§1.4.1 两行（定点编辑）+ §3.156 Step 7-10 台账 + 批次关闭。**DoR**：IMPL §3.8；**DoD**：DOC4（§1.4.1 A-16/A-17 两行翻 done + §3.156 标题「Step 1-10 完成，批次关闭」+ Step 10 审查验收/批次关闭段已写入）。

---

## 4. 测试/契约验收（18 例 + 5 回归）

- [x] **T-A16-01** adapter hfq 拆股：close `[10,10,5,5]` + adj `[1,1,2,2]` → `total_return ≈ 0`（闭式 oracle）。**DoD**：S2 通过。
- [x] **T-A16-02** adapter raw 拆股：同夹具 `adjustment="raw"` → `total_return ≈ -0.50`（闭式 oracle）。**DoD**：S2 通过。
- [x] **T-A16-03** 停牌掩码：suspend=1 → `mask_data["buyable"][:, AAA]` 全 False、BBB 全 True。**DoD**：S2 通过。
- [x] **T-A16-04** ST 掩码：st=1 → ST 股不可买；provenance `masks_source="data_manager"`。**DoD**：S2 通过。
- [x] **T-A16-05** 行业排除：`exclude_industries=True` + `excluded_industries=["X"]` → X 行业股不可买。**DoD**：S2 通过。
- [x] **T-A16-06** 辅助数据缺失：无 suspend/st/industry 文件 → 不抛错、掩码安全默认（全 True + warning）、provenance 披露。**DoD**：S2 通过。
- [x] **T-A16-07** 形状/对齐 fail-fast：factor index/columns 与 close 不一致 → `ValueError`（match「factor 的 columns 与 close 不一致」）。**DoD**：S2 通过。
- [x] **T-A16-08** 因子透传：`loader.factor_data[factor_name]` 逐值等于传入因子。**DoD**：S2 通过。
- [x] **T-A16-09** 默认入口零行为：`from_pandas_dataframes` provenance 默认 `caller/caller/unsupported` + 引擎 limitations 默认。**DoD**：S2 通过。
- [x] **T-A16-10** pickle 兼容：save/load 保留 provenance；legacy 5 键 dict load → 默认 provenance。**DoD**：S2 通过。
- [x] **T-A16-11** limitations provenance：schema `"1.5"`；`data_provenance` 3 键值正确；其余 16 键在（共 17 键）。**DoD**：S2 通过。
- [x] **T-A16-12** 非法 adjustment：`"adj"`/`None` → `ValueError`（含允许值提示）。**DoD**：S2 通过。
- [x] **T-A17-01** workflow black：`black --check .` 命中 ≥1。**DoD**：S2 通过。
- [x] **T-A17-02** workflow coverage：`--cov-fail-under=85` 且 `--cov=core/live/services/strategies` 齐全。**DoD**：S2 通过。
- [x] **T-A17-03** 安装统一：test/arch 含 `uv sync --frozen --extra dev --extra services`；lock-check/install-check 仍在。**DoD**：S2 通过。
- [x] **T-A17-04** 单版本门禁：`quality` job 存在且块内无 matrix；`--cov-fail-under` 恰出现 1 次（job 块判定，Step 4 P3-3 口径）。**DoD**：S2 通过。
- [x] **T-A17-05** black 门禁本地复跑：`black --check .` exit 0（目标 365 unchanged）。**DoD**：S2 通过（先断言 workflow 含 black，不跑子进程）。
- [x] **T-A17-06** coverage 门禁本地复跑：嵌套 `pytest --cov-fail-under=1` exit 0（`COVERAGE_FILE=tmp_path/.coverage` + `-p no:cacheprovider`，F-8）。**DoD**：S2 通过（先断言 workflow 含 `--cov-fail-under=85`）。
- [x] **T-R1** `test_a01a/a01b/a01b2/a01b3/a01c` + `test_p2_v3_alignment.py`：基线 **119 collected**（9/12/37/28/22/11，Step 7 实测）→ C6 适配后全绿。**DoD**：S3 实测 **119 passed**（25.68s）。
- [x] **T-R2** `-k golden` **25 passed**（基线 25/1892 collected，Step 7 实测；零重录）。**DoD**：S3 实测 **25 passed**（22.67s，零重录）。
- [x] **T-R3** `tests/test_a05_service_config_wiring.py` **8 passed**（文件口径，Step 7 实测 = 8；注：`-k a05` 选择器口径实测 11 collected，两者不同，目标以文件口径 8 为准）。**DoD**：S3 实测 **8 passed**（0.27s）。
- [x] **T-R4** `test_p060b_trading_worker.py` **5** + `test_p060b_bus_protocol.py` **7** + `test_p055_runtime.py` **8** + `test_a02_thread_resilience.py` **14** = **34 collected → 33 passed + 1 skipped**（Step 7 实跑 1.80s；skip 为 `test_p055_runtime.py:211` 需 `P054_TEST_REDIS_URL` 的真实 Redis 集成测试，非 numba；IMPL T-R4 原记「34 passed + 1 skipped」为 collected/passed 混用，Step 8 对齐）。**DoD**：S3 实测 **33 passed + 1 skipped**（1.45s）。
- [x] **T-R5** 全量：**1909 passed + 1 skipped**（基线 1891+1）。**DoD**：S4 实测 **1909 passed + 1 skipped**（254.73s，exit 0）。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 项 | 命令（E1） | 目标 | 基线（`7f41c81`，2026-12-09 实测） | 实测（Step 9/10 回填） | 状态 |
|---|---|---|---|---|---|---|
| **G1** | collect | `pytest --collect-only -q` | **1910**（+18） | **1892**（Step 7 复跑 4.58s） | **1910**（4.18s，S4 实测） | ✅ |
| **G2** | 本批定向 | `pytest tests/test_a16_a17_data_stack_ci_gates.py -q` | **18 passed** | 文件不存在（0） | **18 passed**（S2 20.73s；S4 复跑 19.10s） | ✅ |
| **G3** | 全量 | `pytest tests/ --tb=short -q` | **1909 passed + 1 skipped** | **1891 + 1**（A-14 关闭实测；`7f41c81` 代码树同） | **1909 passed + 1 skipped**（254.73s，exit 0，S4 实测） | ✅ |
| **G4** | mypy（CI 目标串） | `python -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services` | **170 files 0** | **169 files, 0 errors** | **Success: no issues found in 170 source files** | ✅ |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **365 unchanged** | **363 unchanged**（锁 26.5.1 / 本地 26.10.1 同值） | **365 unchanged**（exit 0，S3 实测） | ✅ |
| **G6** | lint-imports | `lint-imports` | **3 kept, 0 broken** | **3 kept, 0 broken** | **3 kept, 0 broken** | ✅ |
| **G7** | `uv lock --check` | `uv lock --check` | **exit 0** | **exit 0** | **exit 0**（Resolved 124 packages） | ✅ |
| **G8** | 覆盖率门禁 | `pytest tests/ --tb=short -q --cov=core --cov=live --cov=services --cov=strategies --cov-report=term-missing --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **exit 0（≥85%）** | **TOTAL 90.34%**（12,283/13,596） | **TOTAL 90.33%**（13,641 stmts / 1,319 miss）；「Required test coverage of 85% reached」；**1908 passed + 1 skipped + 1 deselected**（303.63s，exit 0） | ✅ |

> **G8 deselect 说明（Step 9 实测新增，O-A17-5）**：首轮 G8 覆盖率本身达标（**90.33%** ≥ 85，报告原文「Required test coverage of 85% reached」）但 exit 1——`test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` 为 trace 开销 <10% 计时 micro-benchmark，coverage 插桩对 trace 路径额外拖慢（baseline 1.060s / enabled 1.222s，+15.3%）致失真；该用例在普通全量（G3）通过。故 coverage 门禁显式 deselect（普通 test matrix 仍运行，性能守护不丢）；CI `quality` job 同步该参数（C7b/DESIGN §3.3/IMPL §3.7 已回写）。

> **G5 执行纪律**：本地必须用 `uv tool run --from black==26.5.1`（隔离）或 `.venv` 直跑；**禁用 `uv run`**（会 prune 本地 `.venv` 的 web extra，IMPL F-6）。G5 目标 365 = 363 + 2 个新 py 文件（`core/v3_data_adapter.py` + 新测试文件）。
> **G8 执行纪律**：CI 内为 `uv run python -m pytest …`；本地复跑加 `COVERAGE_FILE`（仓外/tmp）+ `-p no:cacheprovider`（IMPL F-8），避免写仓库 `.coverage`。全量耗时参考 435-558s。

> **Step 10 独立重跑（2026-12-09，主会话 E1）**：G1-G8 全部同值确认——collect **1910**（6.91s）/ 本批 **18 passed**（19.00s）/ 全量 **1909 passed + 1 skipped**（252.75s，exit 0）/ mypy **170 files 0** / black **365 unchanged**（锁 26.5.1 隔离）/ lint **3 kept, 0 broken** / lock **exit 0**（Resolved 124 packages）/ coverage **90.33% ≥ 85**（1908 passed + 1 skipped + 1 deselected，352.96s，exit 0）。回归子集：T-R1 **119**（26.24s）/ golden **25**（21.43s）/ a05 **8**（0.34s）/ T-R4 **33+1**（1.72s）。RULE-5 复审员独立小重跑同值（18 / 119 / 25 / 8 / 33+1）。

---

## 6. 红→绿证据（TDD；Step 9 执行）

| ID | 步骤 | 命令 | 目标读数 | 状态 |
|---|---|---|---|---|
| **F1** | S1 红（仅落 C5，未落 C1-C4/C6/C7） | `pytest tests/test_a16_a17_data_stack_ci_gates.py -q` | **18 failed / 0 passed**（逐例红因见 IMPL §5） | ✅ **18 failed / 0 passed**（exit 1，1.03s；红因逐例一致：A-16 懒导入 ModuleNotFoundError / T-A16-09/10 AttributeError / T-A17 文本断言；原始记录 `%TEMP%\a16_a17_step9\s1_red.txt`） |
| **F2** | S2 绿（C1→C2→C3→C6→C7） | 同 F1 | **18 passed** | ✅ **18 passed**（20.73s，exit 0；S4 复跑 18 passed 19.10s） |
| **F3** | S3 回归 + black | T-R1..T-R4 六文件/子集 + `uv tool run --from black==26.5.1 black --check .` | 全绿 + 119 / golden 25 / a05 8 / 33+1 + black 365 unchanged | ✅ T-R1 **119 passed**（25.68s）/ golden **25 passed** / a05 **8 passed** / T-R4 **33 passed + 1 skipped**（1.45s）/ black **365 unchanged**（exit 0） |
| **F4** | S4 门禁 | §5 G1-G8 | 全达标 | ✅ **G1-G8 全绿**（1910 / 18 / 1909+1 / 170·0 / 365 / 3 / exit 0 / 90.33% exit 0） |

> S1 红态必须**先于**任何 C1-C7 落码执行并留存原始读数；落码后基线变化不可重放，以原始记录为准（不可降级）。

---

## 7. 文档同步验收（Step 9/10 时点）

- [x] **DOC1** `CHANGELOG.md` 新增一条：A-16 适配器 + schema **1.5** + `data_provenance`（默认 hfq / raw 可选 / 行业上限 unsupported）；A-17 quality job（black + coverage 阈值 85）+ `uv sync --frozen` + lock-check/install-check 保留；门禁读数 + CHECKLIST 链接。**证据**：`[Unreleased] → ### Changed` 首条（2026-12-09，读数与 §5/§6 同值）。
- [x] **DOC2** `docs/BACKTEST_ENGINE_UPGRADE_PLAN.md` L41 原位回写（C4）：调用方责任 + A-16 适配器回链，其余行不动。**证据**：单行 diff 实测（`git diff` 恰 1 行）。
- [x] **DOC3** 批次四文档状态收口：RESEARCH/DESIGN/IMPL 表头状态与下游链接、本 CHECKLIST 状态行，全部回写至 Step 10 批次关闭态。**证据**：四文件状态行 diff（docs 关闭提交）。
- [x] **DOC4** `docs/PROGRESS.md`：§1.4.1 A-16/A-17 两行翻 done（**定点编辑，禁 replace_all**）+ §3.156 Step 7-10 记录 + 批次关闭（feat `b62eac9` + CI run `48300359670` 六 job 全绿）。**证据**：两行 done + §3.156 关闭段（已写入）。

---

## 8. 红线（违反即退回）

- [x] **X1** V3 数值内核零改动：`_rebalance_kernel` / `_trade_cost` / 盯市与选股逻辑 `git diff` = 0（INV-A16-5）。**证据**：`git diff` 实测 `core/engine_v3_vector.py` 仅 docstring/常量/limitations 三处（+5 行）。
- [x] **X2** 默认入口零行为：`from_pandas_dataframes` 签名与行为逐字不变；provenance 默认 `caller/caller/unsupported`（INV-A16-1）。**证据**：T-A16-09 通过 + `git diff` 仅新增行。
- [x] **X3** limitations 16 键逐字不变（除 `schema_version` 与新增 `data_provenance`）（INV-A16-6）。**证据**：T-A16-11 通过（17 键集）+ 5 个 A-01 契约锁 + T-R1 **119 passed**；Step 10 RULE-5 复审员将对照 `git show 7f41c81`。
- [x] **X4** 零新增依赖：`pyproject.toml` / `uv.lock` 零 diff（INV-A17-3）；`uv lock --check` exit 0。**证据**：`git diff --stat` 实测两文件空 + G7 exit 0。
- [x] **X5** `lock-check` 与 `install-check` 逐字保留、语义不变（INV-A17-2）。**证据**：workflow diff 仅 3 处 hunk + 删除 `Cache pip`；lock/install 关键行无 +/- 命中（实测）。
- [x] **X6** 不改 `core/config.py` / `core/data.py` / `filter/` / `services/` / `live/`；零数据迁移；golden 零重录（R-A16-1 契约已核 C2 不含 filter）。**证据**：`git diff --stat` 七路径空（含 `tests/golden`）+ T-R2 golden **25 passed** 零重录。

---

## 9. 未决与承接登记

| ID | 状态 | 说明 |
|---|---|---|
| **U-A16-1** | 已裁决（D-A16-2） | 默认 `hfq`，`raw`/`qfq` 显式可选 |
| **U-A16-2** | 已裁决（D-A16-5） | 行业语义 = 排除掩码；行业上限 unsupported |
| **U-A17-1** | 已裁决（D-A17-2） | 覆盖率阈值 85（实测 90.34% 留 5.34pp） |
| **U-A17-2** | 已裁决（D-A17-4） | test/arch 切 `uv sync --frozen` |
| **O-A16-1** | 登记 | V3 非生产默认引擎，CLI 不接线适配器（显式激活才生效） |
| **O-A16-2** | 登记 | 行业上限仍 unsupported（provenance 披露 `industry_cap`） |
| **O-A16-3** | 登记 | pickle 向后兼容（`load` `.get` 默认 provenance） |
| **O-A16-4** | 登记 | 因子预处理（FactorPipeline）不纳入适配器，调用方显式传入 |
| **O-A17-1** | 登记 | coverage 仅 3.11 单版本 |
| **O-A17-2** | 登记 | install-check 保留 pip 装 wheel（安装态验证） |
| **O-A17-3** | 登记 | 阈值首跑后回读实测，逐步上调（85 → 实测下限侧） |
| **O-A17-4** | 登记 | 不上传 coverage artifact（可选后续） |
| **O-A17-5** | 登记（Step 9 新增） | quality/G8 排除计时 micro-benchmark（coverage 插桩使 trace 路径增量失真 +15.3%；普通 test matrix 仍运行，性能守护不丢） |

---

## 10. 占位（Step 8/10 执行）

- [x] **S8-1** 判定 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **4 P3**）→ 4 条 P3 当场落回 → 机械判据复验达标，放行 Step 9。六主线读数（独立 agent 只读，2026-12-09）：
  - **A 编号连续**：RESEARCH C-A16-01..13 / C-A17-01..10 / U×4 / O×5 连续；DESIGN D×12 / INV×10 / R×9 / 18 例；IMPL C9 / I6 / S5 / F8 / T-R5 / G8；CHECKLIST 逐节 **9+10+16+23+8+4+4+6=80** + U/O 12 + 占位 6 = **98 算术成立**（grep 实测 [x]=9 / [ ]=65，G8+F4+U/O 12 为表格行）；跨文档引用 R2→RESEARCH §10 / R3→DESIGN §9 / R4→IMPL §11 全存在。✅（O 范围差异→P3-1）
  - **B 读数同值**：HEAD `7f41c81` / collect 1892 / 全量 1891+1 / mypy 169 / black 363 / lint 3 / lock 0 / 90.34% / 目标 1910·1909+1·170·365·3·0·85·6 job / 18 例 / C6 11 行 / schema 1.5 / provenance 3 键 / T-R1 119 / golden 25 / a05 8 / T-R4 34 collected→33+1（Redis skip）——四文档 + PROGRESS 全同值；Step 7 订正后旧口径（「34 passed」「99 条」「-k a05」混用）grep **0 实际残留**；DESIGN §7 = IMPL §7 = CHECKLIST §5 逐格一致。✅
  - **C 时序无超前**：状态链 RESEARCH 1-2 / DESIGN 3-4 / IMPL 5-6 / CHECKLIST 7；「已落码」grep 全链 **0**；CHECKLIST [x] 仅 §1 DoR 9 + §9 U 裁决 4，其余 65 条全 [ ]，§5 实测列空 + ⏳、§6 ⏳、§10 [ ]；表头滞后 2 处（P3-2）已回写。✅
  - **D 锚点抽查**：**26/26 hit，0 miss 0 漂移**（data_v3 schema 仍 "1.4" / save 仍 5 键 / 入口恰 8 参数；engine L74/L111/L858-862 无 data_provenance；tests.yml 无 quality job + pip 三段 + lock/install 逐字；a01 五文件 11 行锚点逐字含 a01c L371 `==16`；data.py L28/L501-548；filter L61-90/L96/L620/L627；pyproject C2 契约）——「未落码」E3 现场与声明一致。✅
  - **E 链接**：**17 条 / 目标 7 文件，broken = 0**（含 2 个 REVIEW 审计文档 Glob 实存）。✅
  - **F E3 事实回归**：collect 复跑 **1892**（5.36s）/ 新测试文件与适配模块均不存在 / T-R1 六文件 **9/12/37/28/22/11=119** / golden 25 / a05 8 / T-R4 34 collected / `git status` = M PROGRESS + 4 ?? / HEAD `7f41c81`。✅
- **发现与落回（4 P3 全收口，2026-12-09）**：**P3-1** O 登记跨步扩容未声明（RESEARCH §8 上限 O-A16-3/O-A17-2 vs DESIGN §8 O-A16-1..4/O-A17-1..4；PROGRESS §3.156 产出行旧范围）→ RESEARCH §8 表后加「Step 3 扩容注记」+ PROGRESS 产出行加注（已修）；**P3-2** 表头状态滞后（RESEARCH「可进 Step 3」+ 下游仅至 DESIGN；DESIGN「可进 Step 5」vs 下游已至 CHECKLIST）→ 两文档状态行/下游链回写至 Step 7 完成态（已修）；**P3-3** IMPL §7 T-R1 无基线读数 → 补「119（9/12/37/28/22/11，Step 7/8 实测）」（已修）；**P3-4** PROGRESS §1.4.1 两行缺 CHECKLIST 链接（对照 A-14 done 行四链接格式）→ 补第四链接（已修）。
- [x] **ADD-1** 设计意图 → 落码映射（D-A16-1..6 / D-A17-1..6 ↔ C1-C9）：全落码、无越界（§10.1 Phase 1）。
- [x] **ADD-2** 落码 → 测试覆盖（INV-A16-1..6 / INV-A17-1..4 ↔ 18 例 + T-R）：INV-A16-1→T-A16-09 / INV-A16-2→T-A16-01/02 / INV-A16-3→T-A16-03/07 / INV-A16-4→T-A16-10 / INV-A16-5→X1 机械核验+golden 25 / INV-A16-6→T-A16-11+C6 / INV-A17-1→T-A17-01/04 / INV-A17-2→T-A17-03+X5 / INV-A17-3→X4+G7 / INV-A17-4→T-A17-03+CI 6 job。
- [x] **ADD-3** 测试 → 门禁证据（G1-G8 实测，Step 10 独立重跑同值）：见 §10.2。
- [x] **ADD-4** 偏离与残留登记：O-A17-5（quality/G8 deselect 计时 micro-benchmark，Step 9 新增）；RULE-5 P3-1（IMPL 行数预估→numstat 订正）/ P3-2（§3 源码 black 归一化注记）/ P3-3（RESEARCH 复现命令绝对路径→%TEMP%）/ P3-4（PROGRESS §3.156 标题滞后，docs 关闭时同步）——均文档级，无未登记的实现-设计偏离。
- [x] **RULE-5** 独立 agent 只读异构复审：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **4 P3**，可提交）。读数与处置见 §10.3。

### 10.1 ADD 四阶段结论（RULE-5 复审员独立执行，2026-12-09）

| 阶段 | 结论 | 要点 |
|---|---|---|
| Phase 1 完整性（design→code） | **PASS** | D-A16-1..6→C1 适配器/C2 provenance/C3 schema 1.5/C6 契约锁；D-A17-1..6→C7 quality job（3.11/85/单版本无 artifact/uv sync --frozen/deselect 仅 quality/lock·install 保留）；C4/C8/C9 落码；11 M 全映射 C1-C9，6 ?? = C1/C5+四批次文档；越界改动 **0** |
| Phase 2 忠实度（双向） | **PASS**（P3-1/P3-2 文档级） | 签名/provenance 3 键/save 第 6 键/load `.get`/schema 插入位置（masks_applied idx14→data_provenance idx15→price_guard idx16）/workflow 三逻辑块与 IMPL §3 语义逐字一致；difflib 偏差仅 black 折行/空行/注释（P3-2）；IMPL 行数预估与 numstat 不符（P3-1，已订正） |
| Phase 3 必要性（code→design） | **PASS** | numstat 逐行过目（workflow +45/−18、data_v3 +12/−0、engine +3/−2、C6 +11/−6、UPGRADE_PLAN 1 行、CHANGELOG 1 行、PROGRESS +22/−2），每行对应 D/INV/C，无多余功能行 |
| Phase 4 语义（意图层） | **PASS** | ast 源码段比对 `git show 7f41c81`：engine 14 函数仅 `_generate_results` 有差异，`_rebalance_kernel`/`_trade_cost` 逐字相等；`from_pandas_dataframes` 逐字相等；limitations 16→17 键、既有 16 键值源码变化 0；默认 provenance 实测 `caller/caller/unsupported` |

### 10.2 取证矩阵（RULE-6：证据分级 × 覆盖项 × 诚实结果）

| 取证手段（等级） | 覆盖项 | 结果 |
|---|---|---|
| pytest 本批/回归/golden/collect 独立重跑（E1，主会话 Step 10） | G1/G2 / T-R1..T-R4 / D1-D9 | ✅ 18 passed（19.00s）/ 119（26.24s）/ 25（21.43s）/ 8（0.34s）/ 33+1（1.72s）/ collect 1910（6.91s） |
| pytest 全量（E1，主会话 Step 10 后台） | G3 | ✅ **1909 passed + 1 skipped**（252.75s，exit 0） |
| pytest 覆盖率门禁（E1，主会话 Step 10 后台，deselect t_d04） | G8 | ✅ **90.33% ≥ 85**（1908+1+1 deselected，352.96s，exit 0） |
| mypy CI 全串 / black 锁版本 / lint-imports / uv lock（E1） | G4/G5/G6/G7 | ✅ 170 files 0 / 365 unchanged / 3 kept 0 broken / exit 0（Resolved 124） |
| `git diff 7f41c81` 逐行读码 + numstat（E3 @工作树，RULE-5 复审员） | C1-C9 / D×12 / Phase 1-3 | ✅ 11 M+6 ?? 逐项命中，越界 0；C6 恰 11 行 |
| ast 源码段比对 `git show 7f41c81`（E3，RULE-5 复审员） | X1/X2/X3 / Phase 4 | ✅ 内核逐字相等 / 入口逐字相等 / 16 键值 0 变化 / 默认 provenance 正确 |
| 红线机械核验 `git diff --stat`（E1，主会话 + 复审员双跑） | X4/X5/X6 | ✅ config/data/filter/services/live/pyproject/uv.lock/golden 八路径零 diff；lock/install 逐字保留；Cache pip 1→0 |
| 对抗探针（E2，RULE-5 复审员 %TEMP% 实测） | D-A16-2/3/4/6 边界 | ✅ hfq 0.0 / raw -0.5 / 非法 adjustment ValueError / factor 未对齐 ValueError / legacy pickle 默认 / masks=False caller / include_open 缺 open ValueError |
| S1 红态原始读数（历史 E1，IMPL §5 / 本文件 F1） | R9 / F5 先失败记录 | ✅ 18 failed / 0 passed 逐例命中（不可重放——落码后基线已变，引原始记录非降级） |
| E2 探针（`%TEMP%\a16_a17_probe\probe.py` 19/19 OK） | R6 / C-A16/C-A17 事实面 | ✅ 可重放（Step 1 入档） |
| DOC 回写锚点 + 读数一致（E3） | DOC1-DOC3 | ✅ CHANGELOG 首条读数与 §5/§6 同值；UPGRADE_PLAN L41 单行；IMPL 行数 numstat 订正 |
| 敏感信息/残留物扫描（E4，扫描范围：11 M+6 ?? 全部 diff 新增行 + git status 枚举） | 提交就绪性 | **发现 0 项**（P3-3 绝对 Temp 路径已改 %TEMP%；探针均在仓外；仓内 `.coverage` 为 2026-12-02 陈旧忽略文件，G8 用仓外 COVERAGE_FILE 零污染） |

> 无「高等级可得却绑低等级」静默降级；零发现项均声明扫描范围（RULE-6c）。

### 10.3 RULE-5 异构复审记录（Step 10，独立 agent 只读）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| RULE-5（独立 agent 只读，2026-12-09；基座异质性按平台默认如实登记） | ADD 四阶段（§10.1）+ INV 映射（ADD-2）+ 红线 X1-X6 机械核验 + 对抗探针 + 独立小重跑（18/119/25/8/33+1）+ 提交就绪性（11 M+6 ??、CHANGELOG 读数一致、敏感扫描 0） | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **4 P3**，可提交） | **P3-1** IMPL §1 行数预估（+96/+13−2/+4−2/+330/+37−20）与 numstat 实测（110/+12−0/+3−2/333/+45−18）不符 → 已按 numstat 订正 + PROGRESS Step 9 记录同步；**P3-2** IMPL §3 源码块与落码 black 归一化折行/空行/注释微差（语义全同）→ §1 表后加「源码归一化」注记（以仓内落码为准）；**P3-3** RESEARCH §3.3 复现命令含绝对个人 Temp 路径 → 改 `%TEMP%`（已修）；**P3-4** PROGRESS §3.156 标题「Step 1 完成」滞后 → docs 关闭提交时同步为「Step 1-10 完成，批次关闭」。全量读数 Step 10 重跑 **1909+1（252.75s）** + coverage **90.33%（352.96s）** 确认后提交 |

---

## 11. 统计

- **验收项 80 条**：DoR 9（创建时已验收 9/9）+ DoD 10 + 改动 16（C1 / C2a-c / C3a-b / C4 / C5 / C6a-c / C7a-c / C8 / C9）+ 测试 23（18 例 + T-R1..T-R5）+ 门禁 8 + 红绿 4 + 文档同步 4 + 红线 6。
- **承接登记 13 条**：U-A16-1..2、U-A17-1..2（4，已裁决）+ O-A16-1..4 / O-A17-1..5（9）。
- **占位 6 条**：S8-1 + ADD×4 + RULE-5。
- **合计 99 条**；创建时已验收 **13**（DoR 9 + U 裁决 4），待 Step 8/9/10 **86**（其中验收项 71 + O 登记 9 + 占位 6）。
- **Step 10 关闭定稿 86/86**：80 验收项全勾（DoR 9 + DoD 10 + C 16 + T 23 + G 8 + F 4 + DOC 4 + X 6）+ 占位 6 全勾（S8-1 + ADD×4 + RULE-5）；U/O 13 条登记收口（4 裁决 + 9 承接）。feat `b62eac9` 推送 + CI run `48300359670` 六 job 全绿，批次关闭。
- **算术复核（Step 7 机械 grep + Step 9 增补）**：DoR 9 + DoD 10 + C 16 + T 23 + G 8 + F 4 + DOC 4 + X 6 = **80**；80 + U/O 13 + 占位 6 = **99**。初稿误记「C 17 / 合计 99」已按逐节实测计数订正（差一登记同 A-14 Step 10 复盘类型）；Step 9 新增 O-A17-5（+1）。
