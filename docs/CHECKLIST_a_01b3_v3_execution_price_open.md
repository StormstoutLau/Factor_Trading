# CHECKLIST — A-01b3 V3 成交价 `execution_price="open"`（Step 7 验收清单）

> **批次**：A-01b3
> **日期**：2026-12-05
> **状态**：**批次关闭**——提交 `cc282b4`，CI run `47510107947` 四 job 全绿；门禁全绿、文档回填完毕、D8/X7 已勾选。Step 8 复审 0 P1 / 6 P2 / 9 P3 已回写（§10）。
> **上游**：[RESEARCH](RESEARCH_a_01b3_v3_execution_price_open.md) / [DESIGN](DESIGN_a_01b3_v3_execution_price_open.md) / [IMPL](IMPL_a_01b3_v3_execution_price_open.md)
> **基线**：`e78e581`；collect 1748；全量 1747 passed + 1 skipped；golden 22 用例零重录；mypy 167 files 0；black 351 unchanged。

---

## 1. DoR（进入 Step 8 前置）

- [x] **R1** 三文档齐全且互相引用：RESEARCH（K1-K8 / U-1..7 / O-1..5）、DESIGN（D1-D12 / T-01..16）、IMPL（C1-C8 / S0-S7）。
- [x] **R2** RESEARCH Step 2 复审记录已回填（首轮 FAIL → 次轮 PASS-WITH-COMMENTS；P1 二维表已修）。
- [x] **R3** DESIGN Step 4 复审记录已回填（0 P1 / 7 P2 / 9 P3，全部回写）。
- [x] **R4** IMPL Step 6 复审记录已回填（0 P1 / 2 P2 / 9 P3，全部回写）。
- [x] **R5** 无未决 P1；未决项 U-A01b3-1..7 均有“做/不做/何时做”的明确处置。
- [x] **R6** 基线读数已记录（collect 1748 / a01a 11 / a01b 50 / a01b2 37 / golden 22 / mypy 167 / black 351）。
- [x] **R7** 代码基线 `e78e581`，工作树在 S1 前 clean。

---

## 2. DoD（批次关闭条件）

- [x] **D1** 默认路径（`execution_price="close"`）数值零漂移：golden 零重录、`tests/golden/` 零 diff、cross-engine 5 例不变。
- [x] **D2** `execution_price="open"` 可用：成交价、成本、守卫、整手全部使用 open 数组；估值仍用 close。
- [x] **D3** 非法配置/前视组合/缺 open 数据全部 fail-fast（`ValueError`），无静默回退。
- [x] **D4** `limitations` schema 1.3 = 15 键；`execution_price` 与 `execution_timing` 随配置派生。
- [x] **D5** P-015 `SPEC_VERSION="1.3"`；meta 读写；`_simulate`/`load_meta` 对非 close fail-fast；B1-B5 读数不变。
- [x] **D6** 内核 `_rebalance_kernel`、`_trade_cost`、`ref_rebalance_kernel` **零改动**；既有调用点零迁移。
- [x] **D7** 全门禁绿（见 §5）；红→绿两读数入档（见 §6）。
- [x] **D8** 8 份文档与代码同提交（见 §7）；CHANGELOG 明示“默认声明由 same_close 更正为 next_close，数值不变”。

---

## 3. 代码改动验收（C1-C9；C9=零改动核对）

- [x] **C1** 常量区：`V3_LIMITATION_SCHEMA_VERSION="1.3"`；新增 2 价格常量 + 5 时点常量；旧 `V3_EXECUTION_TIMING` **已删除**（全仓零引用）。
- [x] **C2** `_execution_timing(execution_price, signal_lag)`：5 合法组合正确；`open/0` 抛 `ValueError`；为普通函数、不在 `@njit` 区。
- [x] **C3** `__init__`：先 `isinstance(str)` 再判枚举；拒绝 `open+lag=0`；`self._execution_price` 已赋值。
- [x] **C4** `setup()`：`open` 缺失时 `ValueError`，消息含 `open` 与 `execution_price`，且早于信号/仓位初始化。
- [x] **C5** `_rebalance_vectorized`：`price_key` 二选一；同一 `prices` 驱动目标/现金/成本/守卫/整手。
- [x] **C6** `_generate_results`：`execution_timing` 用派生值；新增 `execution_price`；总键数 15；JSON 可序列化。
- [x] **C7** `_spec.py` + `export_case.py`：`SPEC_VERSION="1.3"`；`CaseSpec.execution_price="close"`；`_simulate` 条件含 `execution_price != "close"`；`write_meta`/`load_meta` 读写；`load_meta` 在版本校验后对非 close 抛 `NotImplementedError`；export 透传（非 close 由 `_simulate` 在写盘前 fail-fast）。
- [x] **C8** 新测试文件 16 函数 + 3 个既有测试键集/schema/`execution_timing`/`SPEC_VERSION`/头注释同步。
- [x] **C9（零改动）** `tests/_reference_impl.py` / `core/engine_v2.py` / `core/data_v3.py` / `core/config.py` / `factory` / CLI / `tests/golden/*.json` 零 diff。

---

## 4. 测试验收（T-01..T-16 新文件 + T-S1..S4 既有同步）

- [x] **T-01** 默认：`execution_price=="close"`、`execution_timing=="next_close"`；持仓/现金/NAV 与 A-01b2 基线容差一致。
- [x] **T-02** open 生效（`top_n=1`、`cost_rate=0`、`rebalance_freq=1`）：`positions[1]=capital/open[1]`，且 ≠ `capital/close[1]`。
- [x] **T-03** 收盘盯市：`pv[1]=cash[1]+Σpos[1]×close[1]`；日内盈亏计入。
- [x] **T-04** 卖出用 open：日 2 清仓回款按 `open[2]`。
- [x] **T-05** 成本用 open（参数化 flat / components）：成本按 open 计，现金手算一致。
- [x] **T-06** `open + cash_guard`：`cash[1:] >= 0`；缩买后的数量/现金与 open 计价一致（非仅非负）。
- [x] **T-07** `open + lot_rounding`：`positions % 100 == 0` **且** `positions[1] == floor((capital/open[1])/100)*100`（用 open 派生量断言，避免 close 路径也成立）。
- [x] **T-08** open 缺失 → `setup()` `ValueError`（消息含 `open`/`execution_price`）。
- [x] **T-09** `lag=0 + open` → `__init__` `ValueError`。
- [x] **T-10** 非法值 6 项（`True`/`1`/`"CLOSE"`/`"vwap"`/`None`/`[]`）→ `ValueError`。
- [x] **T-11** schema 1.3 键集恰 15；`execution_price`/`execution_timing` 随配置；cost/lot/cash 键保持。
- [x] **T-12** 5 个合法组合逐一断言。
- [x] **T-13** `_execution_timing` 纯函数 5 合法 + `open/0` 抛错。
- [x] **T-14** P-015 1.3：版本；B1-B5 对拍；open `CaseSpec` → `NotImplementedError`；open meta（由 `write_meta` 写 1.3）→ `load_meta` `NotImplementedError`；close meta roundtrip。
- [x] **T-15** 引擎集成差分：open 逐日 positions/cash 与 ref 手工递推一致（默认 + `cash_guard=True`）。
- [x] **T-16** golden G5 默认复跑容差内不变；`tests/golden/` 零 diff。
- [x] **T-S1** `tests/test_a01a...`：键集 15；schema 1.3；`execution_timing=="next_close"`。
- [x] **T-S2** `tests/test_a01b...`：同上；模块头注释 1.3。
- [x] **T-S3** `tests/test_a01b2...`：键集 15；schema 1.3；`SPEC_VERSION` 1.3；`test_t11..._1_3` 更名；模块头注释 1.3。
- [x] **T-S4** 新文件完整性：16 函数全部落地，无 `skip`/`xfail` 掩盖。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令 | 目标 | 实测（E1，2026-12-05） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | 新增全绿；总 passed = 1747 + 新增项；1 skipped | **1775 passed + 1 skipped**（166.21s） |
| G2 | `python -m pytest tests/test_a01b3_v3_execution_price.py -q` | 16 函数 / 约 26 项全绿 | **28 passed** |
| G3 | `python -m pytest -q --collect-only` | collect ≈ 1774 | **1776 collected** |
| G4 | `python -m pytest -q -k a01a` | 11 passed | **11 passed** |
| G5 | `python -m pytest -q -k a01b` | 50 + 新增项（约 76） | **78 passed**（50 + 28） |
| G6 | `python -m pytest -q -k a01b2` | 37 passed | **37 passed** |
| G7 | `python -m pytest -q -k golden` | 22 基线 + 子串 → 23 | **24 passed**（22 + 2 子串） |
| G8 | `git status --short tests/golden` | 空输出（零重录） | **空输出** |
| G9 | `python -m mypy --explicit-package-bases --check-untyped-defs ...（15 目标）` | 167 files, 0 errors | **167 files, 0 errors** |
| G10 | `python -m black --check .` | 352 files unchanged | **352 unchanged** |
| G11 | `lint-imports` | 3 kept, 0 broken | **3 kept, 0 broken** |
| G12 | `uv lock --check` | exit 0 | **exit 0**（Resolved 139 packages） |
| G13 | `$env:NUMBA_DISABLE_JIT="1"; pytest reference+a01a+a01b+a01b3` | 全绿 | **58 passed** |
| G14 | B1-B5 `export_case.py` | exit 0；meta `spec_version=1.3` | **B1-B5 exit 0；meta 1.3** |
| G15 | B1-B5 `run_vectorbt.py` | exit 0；数值不变 | **B1-B5 exit 0；读数不变** |
| G16 | `verify_p015.py ... --report docs/APPENDIX_p015_external_calibration.md` | 28+1，零失败 | **28 断言 0 失败 + 1 豁免**；`.generated.md` §2 逐行一致后删除 |
| G17 | 远端 CI（push `cc282b4`） | 四 job 全绿 | run **47510107947**：`test (3.11)` 4m24s / `test (3.12)` 6m9s / `lock-check` 10s / `arch-check` 47s |

> G5 提醒：`-k a01b` 是子串匹配，新文件 `test_a01b3...` 会被计入，故总数应为 **50 + 新增项**；A-01b1/A-01b2 的 11/50/37 基线只在排除 a01b3 的口径下可比。Step 9 记录两种口径，不以 `-k` 总数反推（RULE-2）。

---

## 6. 红→绿证据（F5）

- [x] **F5-S1** 仅写测试与既有期望值，未改引擎：a01b3 **27 failed / 1 passed**（T-16 默认零漂移先绿）；a01a/a01b/a01b2 **4 failed / 54 passed**；`_execution_timing` 以 `AttributeError` 运行期失败（非收集错误）。
- [x] **F5-S2a** C1-C3 后：T-09/T-10/T-13 转绿（`-k "t09 or t10 or t13"` **8 passed**）。
- [x] **F5-S2b** C4-C6 后：T-01..T-08/T-11/T-12/T-15 + 三个既有文件转绿（新文件 **28 passed**）。
- [x] **F5-S3** C7 后：T-14 转绿（open meta fail-fast / close roundtrip 全绿）。
- [x] **F5-S4** 三读数已记录到 IMPL §9 与本文 §6（S1 红 / S2 中间 / 全绿）。
- [x] **F5-S5** 红→绿差值可归因（S1 仅测试；S2a=C1-C3；S2b=C4-C6；S3=C7），无“一次全绿”。

---

## 7. 文档同步验收（同提交）

- [x] **DOC1** `docs/RESEARCH_a_01b3...md`（已存在，含两轮复审记录）。
- [x] **DOC2** `docs/DESIGN_a_01b3...md`（已存在，含 Step 4 记录）。
- [x] **DOC3** `docs/IMPL_a_01b3...md`（已存在，Step 9 回填实测读数）。
- [x] **DOC4** 本 CHECKLIST（Step 9/10 勾选 + §11 ADD 矩阵）。
- [x] **DOC5** `docs/BACKTEST_CALIBER_MAPPING.md`：成交时点行补 `execution_price` 与 `next_close`；登记 V2 `execution_price_type` 映射差异。
- [x] **DOC6** `docs/APPENDIX_p015_external_calibration.md`：1.3 重录注；说明 `verify_p015` 写 `.generated.md`、主文件人工合并、保留旧 §2 并 diff；注明 **open 口径无第三方对拍**（O-A01b3-4）。
- [x] **DOC7** `docs/PROGRESS.md`：§1 快照 + 批次记录（§3.14x）。
- [x] **DOC8** `CHANGELOG.md`：Added（open opt-in）/ Changed（默认 `execution_timing` 更正，数值不变）各 1 条。
- [x] **DOC9** 引擎 docstring L43/L46/L50/L57 与 a01b/a01b2 测试模块头注释同步为 1.3/next_close（a01a 头注释无 schema 文字）。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 默认零漂移：golden 零重录、`tests/golden/` 零 diff、cross-engine 5 例不变。
- [x] **X2** 不实现即不接受：若 open 分支回退，必须同时拒绝 `execution_price="open"`。
- [x] **X3** 不静默回退：非法值/缺数据/前视组合均抛错，无“warn 后按 close”。
- [x] **X4** 内核零改动：`_rebalance_kernel`/`_trade_cost`/`ref_rebalance_kernel` diff 为空。
- [x] **X5** 声明真实：`limitations.execution_price/execution_timing` 与实际成交价一致。
- [x] **X6** P-015 不模拟未验证语义：非 close 全链路 fail-fast。
- [x] **X7** 文档与代码同提交；CHANGELOG 明示声明更正。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批状态 |
|---|---|---|
| U-A01b3-1 | 默认翻 open | 不做 |
| U-A01b3-2 | 无效 open 值 | 不做（A-01c） |
| U-A01b3-3 | `lag=0+open` | 拒绝 |
| U-A01b3-4 | open + 守卫/整手/成分 | 允许（T-06/T-07） |
| U-A01b3-5 | P-015 模拟 open | fail-fast |
| U-A01b3-6 | 跨引擎严格相等 | 不承诺；只承诺时点语义 |
| U-A01b3-7 | `execution_timing` 词表 | 二维表 |
| O-A01b3-1..5 | 跳空/VWAP、cheat-on-open 对照、shape 不校验、P-015 覆盖边界、组合矩阵 | 记录，不实现 |

---

## 10. Step 8 复审记录

**第一轮（2026-12-05，独立 agent，未参与写作）**：结论 **PASS-WITH-COMMENTS**——0 P1 / 6 P2 / 9 P3，可进 Step 9。

| 级别 | 发现 | 回写位置 / 处置 |
|---|---|---|
| P2-1 | `-k a01b` 50 与子串匹配冲突 | DESIGN §8 / IMPL §5 / 本文 G5 统一为“50 + 新增项（约 76）” |
| P2-2 | T-08 依赖 C4，却被排在 S2a | IMPL §3 与本文 §6：T-08 移至 S2b |
| P2-3 | IMPL C7/C8 与本文 C7/C8/C9 映射不一致 | 本文 C7 合并 `_spec`+`export_case`，C8=测试，C9=零改动 |
| P2-4 | mypy “只扫 core/14 目标”不实 | DESIGN/IMPL 统一为“CI 同款 15 目标、排除 tests” |
| P2-5 | 悬空引用：IMPL §9、CHECKLIST §16 | IMPL 新增 §9 实测读数；回退登记改指本文 §10 |
| P2-6 | U-A01b3-4 声明 components+open 但无用例 | T-05 参数化 flat/components；RESEARCH U-4 同步 |
| P3-1..9 | C 事实范围 1..24、T-S4 语义、红读数口径、T-06/07 弱断言、docstring L46、O-4 注记、U-6 取代关系、D12 编号、golden 命名 | 分别回写至 RESEARCH §2/U-6、DESIGN §7/D12、IMPL §2.4、本文 §3/§4/§6/§7 |

> 复审边界：只读对照 + 仓库事实核验；未执行 pytest/mypy/black。

---

## 11. Step 10 ADD 取证矩阵

> 等级：**E1** = 本机实测（命令 + 读数）；**E2** = 仓库 diff / 文件事实；**E3** = 仅声明/未取证。命令缩写沿用 §5 的 G1-G16。

| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 默认零漂移 | G1 + G7 + G8 + G16 | 1775+1；golden 24；`tests/golden` 空；P-015 28+1 | §5 / APPENDIX 1.3 注 | E1 |
| X2 不实现即拒绝 | `pytest -k "t02 or t09"` | 28 项全绿；T-09 断言 `ValueError` | [test_a01b3](tests/test_a01b3_v3_execution_price.py) | E1 |
| X3 不静默回退 | `pytest -k "t08 or t10"` | 缺 open / 6 非法值均 `ValueError` | 同上 | E1 |
| X4 内核零改动 | `git diff -U0 core/engine_v3_vector.py` | hunk 仅 43/50/57/94/105/471/560/704/757 区域，**无** `_rebalance_kernel`/`_trade_cost`/`ref_rebalance_kernel` 行 | git diff 输出 | E1/E2 |
| X5 声明真实 | T-11 + T-12 + T-14 | schema 1.3 恰 15 键；5 组合派生正确 | 测试 + `_generate_results` | E1 |
| X6 P-015 不模拟未验证语义 | T-14 + G16 | open CaseSpec/open meta 均 `NotImplementedError`；close 28+1 | 测试 / APPENDIX | E1 |
| X7 文档代码同提交 | `git show --stat cc282b4` | 15 文件同提交（10 改 + 5 新增） | commit `cc282b4` | E1 |
| D1 默认零漂移 | G1 + G8 | 1775+1；golden 零 diff | §5 | E1 |
| D2 open 全链生效 | T-02/T-04/T-05/T-06/T-07 | 28 项全绿 | 测试 | E1 |
| D3 fail-fast | T-08/T-09/T-10 | 见 X3 | 测试 | E1 |
| D4 schema 1.3 | T-11 + T-S1..S3 | 15 键；默认 `next_close` | 测试 | E1 |
| D5 P-015 1.3 | T-14 + G14-G16 | meta 1.3；B1-B5 读数不变 | `.tmp_p015_cases/*/meta.json` | E1 |
| D6 内核零改动 | 见 X4 | 空匹配 | git diff | E1/E2 |
| D7 门禁 + 红绿 | G1-G16 + §6 | 全绿；S1 27 failed / 1 passed → 28 passed | §5 / §6 | E1 |
| C1-C9 | `pytest` + `git status` | C9 目标文件零 diff | git status | E1/E2 |
| T-01..T-16 / T-S1..S4 | G2 + 三个既有文件 | 28 + 既有全绿 | 测试 | E1 |
| DOC1-DOC9 | 人工核对 | 四文档 + APPENDIX/CALIBER/PROGRESS/CHANGELOG 已更新 | 本次 diff | E2 |
| 架构/依赖 | G11 + G12 | 3 kept；lock exit 0 | §5 | E1 |

> 未取证项：无。远端 CI 已补齐——run `47510107947` 四 job 全绿（E1，见 G17）。
