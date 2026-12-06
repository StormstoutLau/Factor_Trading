# CHECKLIST — A-01c V3 执行价格有效性与价格矩阵契约（Step 7 验收清单）

> **批次**：A-01c
> **日期**：2026-12-06
> **状态**：**批次关闭**（门禁全绿、ADD 矩阵已回填；commit `2323241`；CI run `47621654504` 四 job 全绿）。
> **上游**：[RESEARCH](RESEARCH_a_01c_v3_price_validity.md) / [DESIGN](DESIGN_a_01c_v3_price_validity.md) / [IMPL](IMPL_a_01c_v3_price_validity.md)
> **基线**：`39fd02e`；collect 1776；全量 1775 + 1 skipped；golden 24；mypy 167 files 0；black 352。
> **终态（2026-12-06）**：collect **1798**；全量 **1797 passed + 1 skipped**（221.44s）；golden **25 passed** 零 diff；mypy **167 files 0**；black **353**；lint-imports **3 kept**；`uv lock --check` exit 0；P-015 **28+1**。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且互相引用：RESEARCH（C/K/U/O）、DESIGN（D1-D12 / T-01..T-17）、IMPL（C1-C7 / S0-S7）。
- [x] **R2** RESEARCH Step 2 复审记录已回填（首轮 FAIL → 次轮 PASS）。
- [x] **R3** DESIGN Step 4 复审记录已回填（首轮 PASS-WITH-COMMENTS → 次轮 PASS）。
- [x] **R4** IMPL Step 6 复审记录已回填（首轮 PASS-WITH-COMMENTS → 次轮 PASS）。
- [x] **R5** 无未决 P1；U-A01c-1..7 均有处置。
- [x] **R6** 基线读数已记录（collect 1776 / a01b 78 / a01c 22 / golden 24 / mypy 167 / black 352）。
- [x] **R7** 代码基线 `39fd02e`，工作树在 S1 前 clean。

---

## 2. DoD（批次关闭条件）

- [x] **D1** 有效数据默认路径数值零漂移：golden 零重录、`tests/golden/` 零 diff、cross-engine 5 例不变。
- [x] **D2** 无效执行价（NaN/±inf/≤0）逐标的不可交易：买入不建仓、卖出保留、无 NaN/inf 现金/仓位。
- [x] **D3** 形状/索引/列契约在 DataLoader 构造、`load()`、引擎 `setup()` 三入口 fail-fast。
- [x] **D4** `limitations` schema 1.4 恰 16 键；`price_guard` 4 字段；4 个既有测试同步。
- [x] **D5** 内核 `_trade_cost`/`_rebalance_kernel` 与 `ref_rebalance_kernel` 语义镜像；T-13 差分通过。
- [x] **D6** P-015 保持 1.3，B1-B5 读数不变，`verify_p015` 28+1。
- [x] **D7** 全门禁绿（见 §5）；红→绿两读数入档（见 §6）。
- [x] **D8** 8 份文档同提交（见 §7）；CHANGELOG 明示 schema 1.4 与无效价语义。

---

## 3. 代码改动验收（C1-C7）

- [x] **C1** `data_v3.py`：`_validate_frames` 覆盖 close/open/high/low/volume/factor/mask；`validate_arrays()` 以 close.shape 为真相源；`load()` 调用。
- [x] **C2** `engine.setup()`：调用 `validate_arrays()`；open 存在性检查保留。
- [x] **C3** `_trade_cost`：无效价 `continue`；保留 `amount==0` 跳过；有效路径算术不变。
- [x] **C4** `_rebalance_kernel`：`valid_prices = (prices>0) & isfinite`；无效持仓保持；sellable/lot 加 valid；cash_guard 三处 + 无 guard 的 `np.where`。
- [x] **C5** schema 1.4 + `price_guard` + 4 常量；docstring 1.4。
- [x] **C6** `ref_rebalance_kernel`/`_ref_trade_cost` 镜像；签名不变。
- [x] **C7** 新测试 17 函数；4 个既有文件键集/schema 同步（SPEC_VERSION 保持 1.3）。

---

## 4. 测试验收（T-01..T-17 + T-S1..S4）

- [x] **T-01** NaN 买入：无效标的不建仓；`pos_valid×open == capital×k_valid/n_selected`；现金/NAV 有限。
- [x] **T-02** 0 / 负数 / `-inf` 买入：同上。
- [x] **T-03** `+inf` 买入：不建仓、无 inf/NaN。
- [x] **T-04** 持仓 + 未选中 + 无效价（guard）：持仓保留、现金非负。
- [x] **T-05** 持仓 + `sellable=False` + 无效价（guard）：持仓保留。
- [x] **T-06** 无效价 + guard / lot / components：结果有限、无幽灵佣金。
- [x] **T-07** DataLoader `open` shape 不一致 → `ValueError`。
- [x] **T-08** index / columns 不一致 → `ValueError`。
- [x] **T-09** factor/mask shape、object dtype → `ValueError`。
- [x] **T-10** 手工 loader shape 不一致 → `setup()` `ValueError`。
- [x] **T-11** schema 1.4 恰 16 键；`price_guard` 4 字段。
- [x] **T-12** golden G5 默认复跑不变；`tests/golden/` 零 diff。
- [x] **T-13** 内核 ↔ ref 无效价差分逐位一致、有限。
- [x] **T-14** 持仓 + 被选中 + 无效价：保留、不补仓。
- [x] **T-15** 有效数据 `execution_price="open"` 与 A-01b3 回归一致。
- [x] **T-16** a01a/a01b/a01b2/a01b3 键集与 schema 断言同步。
- [x] **T-17** `load()` 反例（缺 close / shape / dtype）→ `ValueError`。
- [x] **T-S1** 4 个既有文件 `LIMITATION_KEYS` 含 `price_guard`，长度 16。
- [x] **T-S2** 4 个既有文件 `schema_version=="1.4"`。
- [x] **T-S3** a01b2/a01b3 `SPEC_VERSION=="1.3"` 未被误改。
- [x] **T-S4** 新文件无 `skip`/`xfail` 掩盖。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令 | 目标 | 实测（2026-12-06） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | 新增全绿；总 passed = 1775 + 新增；1 skipped | **1797 passed + 1 skipped**（221.44s） |
| G2 | `python -m pytest tests/test_a01c_v3_price_validity.py -q` | 17 函数 / 约 24-28 项全绿 | **22 passed**（17 函数展开 22 项） |
| G3 | `python -m pytest -q --collect-only` | collect ≈ 1800-1804 | **1798**（低于预估下限 2；见 IMPL §9 偏差注） |
| G4 | `python -m pytest -q -k a01a` | 11 passed | **11 passed** |
| G5 | `python -m pytest -q -k a01b` | 78 passed（a01c 不匹配子串） | **78 passed** |
| G6 | `python -m pytest -q -k a01b2` | 37 passed | **37 passed** |
| G7 | `python -m pytest -q -k a01c` | 新增项全绿 | **22 passed** |
| G8 | `python -m pytest -q -k golden` | 24 passed | **25 passed**（24 + a01c T-12 例名匹配） |
| G9 | `git status --short tests/golden` | 空输出 | **空输出** |
| G10 | mypy（CI 同款 15 目标） | 167 files, 0 errors | **Success: no issues found in 167 source files** |
| G11 | `python -m black --check .` | 353 files unchanged | **353 files unchanged**（首检 2 reformat 已格式化） |
| G12 | `lint-imports` | 3 kept, 0 broken | **3 kept, 0 broken** |
| G13 | `uv lock --check` | exit 0 | **exit 0** |
| G14 | `NUMBA_DISABLE_JIT=1` reference + a01a + a01b + a01b3 + a01c | 全绿 | **80 passed**（reference-diff 9 + 四文件 71） |
| G15 | P-015 B1-B5 export/run/verify | 28+1，读数不变 | **28 断言 0 失败 + 1 豁免**；§2 归一化逐行一致 |
| G16 | cross-engine 5 例（含于 G1） | 不变 | **5 passed** |
| G17 | `gh run view 47621654504` | 四 job 全绿 | **success**：`test (3.11)` 3m13s / `test (3.12)` 6m4s / `lock-check` 7s / `arch-check` 47s |

---

## 6. 红→绿证据（F5）

- [x] **F5-S1** 仅写测试：新文件与 4 个既有文件按预期转红——**21 failed / 87 passed**（5 文件；baseline `39fd02e` worktree 复跑，与 S1 会话读数一致）。
- [x] **F5-S2** C1+C2 后：T-07..T-10/T-17 转绿（终态逐例 PASS）。
- [x] **F5-S3** C3+C4 后：T-01..T-06/T-14/T-15 转绿（终态逐例 PASS）。
- [x] **F5-S4** C5 后：T-11/T-16 转绿；C6 后 T-13 转绿（终态逐例 PASS）。
- [x] **F5-S5** 三读数入档：**S1 红 21F/87P → 相关 5 文件 108 passed → 全量 1797 passed + 1 skipped**；逐例映射见 §4/§5。中间态（S2-S6）逐例计数未单独落盘（会话上下文丢失），以终态逐例全绿 + S1 红态复跑为证，不做补写。

---

## 7. 文档同步验收（同提交）

- [x] **DOC1** `docs/RESEARCH_a_01c_v3_price_validity.md`（含两轮复审）。
- [x] **DOC2** `docs/DESIGN_a_01c_v3_price_validity.md`（含 Step 4 记录）。
- [x] **DOC3** `docs/IMPL_a_01c_v3_price_validity.md`（Step 9 回填）。
- [x] **DOC4** 本 CHECKLIST（Step 9/10 勾选 + §11 ADD 矩阵）。
- [x] **DOC5** `docs/BACKTEST_CALIBER_MAPPING.md`：价格有效性/形状契约行；V3 语义注。
- [x] **DOC6** `docs/APPENDIX_p015_external_calibration.md`：A-01c 无 P-015 改动、B1-B5 复跑读数不变。
- [x] **DOC7** `docs/PROGRESS.md`：§1.1/§1.2 快照 + §3.14x 批次记录。
- [x] **DOC8** `CHANGELOG.md`：Added/Changed 各 1 条（schema 1.4 / 无效价语义）。
- [x] **DOC9** 引擎 docstring 与 4 个测试模块头 1.4 同步；`price_guard` 常量单一真相源。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 有效数据零漂移：golden 零重录、`tests/golden/` 零 diff、cross-engine 5 例不变。
- [x] **X2** 无效执行价不产生 NaN/inf：现金、仓位、NAV（close 有效时）有限。
- [x] **X3** 不静默回退：无效价不 fallback close/前值；不补位。
- [x] **X4** 形状契约三入口 fail-fast；无静默 reshape/截断。
- [x] **X5** 声明真实：schema 1.4/`price_guard` 与实际语义一致。
- [x] **X6** P-015 保持 1.3，读数不变。
- [x] **X7** 内核与参考实现镜像；T-13 差分通过。
- [x] **X8** 文档与代码同提交；CHANGELOG 明示行为变更。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批状态 |
|---|---|---|
| U-A01c-1 | 全局中止 vs 逐标的 | 逐标的 |
| U-A01c-2 | 卖侧保留 vs 强平 | 保留（延迟） |
| U-A01c-3 | 无效 close 估值 | 不做（O-A01c-1） |
| U-A01c-4 | 校验层位置 | 三入口：构造 / load / setup |
| U-A01c-5 | 掩码 dtype | 不强制 |
| U-A01c-6 | schema 1.4 | 升版 |
| U-A01c-7 | P-015 升版 | 不升 |
| O-A01c-1..5 | close 值/卖侧延迟/high-low-volume/重复索引/稀释 | 记录，不实现 |

---

## 10. Step 8 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**0 P1 / 1 P2 / 5 P3**，不判 PASS。P2 为 T-13 红→绿时序矛盾（内核↔ref 差分须等 C6）；P3 为"两层/三层"措辞、尺寸真相源未回写 DESIGN、RESEARCH 摘要未限定 close 有效、引用链缺下游/IMPL §9、O-A01c-4 未承接。全部回写。

**第二轮（同日，同一审查 agent 复核）**：**PASS**——P1/P2 清零；仅 1 处 P3 措辞（CHECKLIST §9 "两层"）已改为"三入口"。

---

## 11. Step 10 ADD 取证矩阵

> 等级：**E1** = 本机实测（命令 + 读数）；**E2** = 仓库 diff / 文件事实；**E3** = 仅声明/未取证。

| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 / D1 有效数据零漂移 | G1 + G8 + G9 + G16 | 1797+1；golden 25；`tests/golden` 空；cross-engine 5 passed | §5；P-015 §2 一致 | E1 |
| X2 / D2 无效价不产生 NaN/inf | G2（T-01..T-06/T-14） | 22 passed；现金/仓位/NAV 有限断言全绿 | [test_a01c](tests/test_a01c_v3_price_validity.py) | E1 |
| X3 不静默回退 | G2（T-01/T-02/T-03/T-14） | 无效标的不建仓/不补位/不 fallback；卖出持仓保留 | 同上 | E1 |
| X4 / D3 三入口 fail-fast | G2（T-07..T-10/T-17） | 构造 / `load()` / `setup()` 均 `ValueError` | 同上 + [data_v3.py](core/data_v3.py) | E1 |
| X5 / D4 声明真实 | T-11 + T-16 | schema 1.4 恰 16 键；`price_guard` 4 字段；4 个既有文件同步 | 测试 + `_generate_results` | E1 |
| X6 / D6 P-015 保持 1.3 | G15 + `SPEC_VERSION` 断言 | 28 断言 0 失败 + 1 豁免；§2 归一化逐行一致；`SPEC_VERSION=="1.3"` 未改 | `.tmp_p015_cases/*/meta.json`；APPENDIX | E1 |
| X7 / D5 内核↔参考镜像 | T-13 + G2 | 无效价差分逐位一致；22 passed | [test_a01c](tests/test_a01c_v3_price_validity.py) | E1 |
| X8 文档代码同提交 | `git show --stat 2323241` | commit `2323241`：16 文件同提交（生产 3 + 测试 5 + 文档 8） | commit `2323241` | E1 |
| C1-C7 | G1 + G2 + git diff | 21F/87P → 22 passed；改动面 = 规划 3 生产 + 5 测试 | git diff | E1/E2 |
| T-01..T-17 / T-S1..S4 | G2 + 4 个既有文件 | 22 收集项 + 108（5 文件）全绿 | 测试 | E1 |
| DOC1-DOC9 | 人工核对 | 四文档 + CALIBER/APPENDIX/CHANGELOG/PROGRESS 已更新 | 本次 diff | E2 |
| 架构/依赖 | G10-G13 | 167 files 0；353 unchanged；3 kept；lock exit 0 | §5 | E1 |
| 红→绿 | §6 | S1 21F/87P → 108 → 1797+1 | §6 | E1 |

> 未取证项：无。X8 已由 `2323241` 取证；远端 CI run `47621654504` 四 job 全绿（E1，见 G17）。

---

## 12. 提交前异构复审记录（RULE-5，2026-12-06）

**判定：PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3）**——独立复审 agent 只读重放：E1 门禁 8 项全复现（a01c 22 / golden 25 / golden 零 diff / external_benchmark 零 diff / mypy 167·0 / black 353 / lint 3 kept / a01a+a01b2 合并 48）；E2 语义逐分支 file:line 对照（valid_prices、三组合持仓保持、lot、cash_guard 三处 + ref 镜像、三入口调用点、16 键清点）；全量 pytest 与 P-015 verify 复审侧跳过（以 golden + external_benchmark 零 diff + a01c 全绿佐证，作者侧已实测）。X1-X8 全 ✅；E4 无新增吞错/依赖。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | CALIBER「估值」行 `engine_v3_vector.py:392-393` 行号漂移（现 :720-721；既有陈旧引用，非本批引入） | **本批已改**（:720-721） |
| P3-2 | `np.where(valid_prices, d*p, 0.0)` 先乘后掩蔽：纯 numpy 路径遇 `0.0×±inf` 触发 RuntimeWarning（数值正确掩蔽为 0；numba 路径无警告） | 观察级，登记不修 |
| P3-3 | a01b2/a01b3 测试函数名 `test_t11_limitations_schema_1_3` 仍带 `_1_3` 后缀但断言 1.4（docstring 已同步） | 观察级，后续重命名 |
