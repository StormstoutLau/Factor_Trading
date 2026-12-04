# CHECKLIST — A-01a V3 筛选语义修正（long-only 方向选股 + 结果限制块）

> **批次**：A-01a（A-01 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：Step 7 CHECKLIST 落盘；**Step 8 一致性 PASS-WITH-COMMENTS**（主审自查 RULE-4，0 P1/0 P2/3 P3 已回写，见 §15）；**Step 9 TDD 已执行**（S0-S6 红→绿读数见 §13/§13.1；全量 1698+1 / collect 1699 / golden 22 / p059 63）；**Step 10 验收：通过**（88/88——CI run 47321054216 四 job 全绿，X8 收口；见 §14）
> **依据**：[DESIGN_a_01a](DESIGN_a_01a_v3_screening_semantics.md) / [IMPL_a_01a](IMPL_a_01a_v3_screening_semantics.md) / [RESEARCH_a_01a](RESEARCH_a_01a_v3_screening_semantics.md)
> **统计口径**：RULE-2——Step 10 的验收统计只能来自本文件逐项核对，不得从 pytest 总数推算。

---

## 0. 判据约定

- **DoR（Definition of Ready）**：该项可开始验收的前提（代码/测试/命令/文档已存在）。
- **DoD（Definition of Done）**：该项通过的**可机械核验**条件（命令、退出码、计数、键集、行号）。
- **状态词**：`待Step8` / `待Step9` / `待Step10`；Step 7 不预填“通过”。
- **证据等级**：E1 可重放命令 / E2 运行时脚本（场景自选）/ E3 静态读码（绑 commit）/ E4 盲区扫描或 grep；E5 推测不进入结论。
- **不预填原则**：所有“实测”列在 Step 9/10 之前保持空或写“待Step”；禁止无证据的通过标记。

---

## 1. 范围与变更面（A 组 8 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **A1** | `_rebalance_kernel` 改为 long-only 方向选股 | C1 §4.1.3 落码 | `signal=[2,-3,1,0.5], top_n=2` 时负信号列目标为 0；正信号 top2 建仓 | T-A01a-01/03；E2 | ✅ |
| **A2** | 并列精确 `top_n` + 索引升序 | C1 §4.1.3 落码 | `[1,1,1,1], top_n=2` 恰好索引 0/1；`sum(selected)>top_n` 不出现 | T-A01a-02/08；E2 | ✅ |
| **A3** | `n_stocks <= top_n` 分支逐字不变 | C1 不改 L112-113 语义 | 该分支仍 `signal_clean > 0`；golden/cross 不变 | T-A01a-06；E1/E3 | ✅ |
| **A4** | `buyable` 先选后过滤、不补位 | C1 保留 `& buyable_mask` 位置 | 选 0/1 后索引 0 不可买 → 只剩 1，不补到 2 | T-A01a-05；E2 | ✅ |
| **A5** | `top_n <= 0` 不产生新目标 | C1 kernel 早退 | 已有持仓/现金原样返回；不调用 argpartition | T-A01a-07；E2 | ✅ |
| **A6** | 结果新增 `limitations` 块 | C1 §4.1.4 落码 | 非空结果含 11 键；空结果仍 `{}` | T-A01a-04；E2 | ✅ |
| **A7** | `masks_applied` 反映 buyable/sellable | C1 §4.1.4 | 无掩码 `{F,F}`；只 buyable `{T,F}`；两者 `{T,T}` | T-A01a-04/05；E2 | ✅ |
| **A8** | 行为变更在 CHANGELOG 显式登记 | C6 CHANGELOG 条目 | 含负信号/超选/`top_n<=0`/additive 键四项 | E3 读码；E4 grep | ✅ |

---

## 2. 接口（B 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **B1** | `_rebalance_kernel` 签名不变 | C1 落码 | 9 参数/返回 `(ndarray, float)` 与 DESIGN §7.1 逐参一致 | `inspect.signature`；E1 | ✅ |
| **B2** | `_generate_results` 签名不变 | C1 落码 | `(self) -> dict[str, Any]`；仅新增 `limitations` 键 | `inspect.signature`；E1 | ✅ |
| **B3** | `ref_rebalance_kernel` 签名不变 | C2 落码 | 9 参数与内核同构；不 import 被测实现 | `inspect.signature` + grep；E1/E3 | ✅ |
| **B4** | `select_top` 签名不变 | C3 落码 | `(signal_row: np.ndarray, top_n: int) -> np.ndarray` | `inspect.signature`；E1 | ✅ |
| **B5** | 8 个模块常量齐备 | C1 §4.1.2 | 名称/值/类型与 DESIGN D5 逐项一致 | E3 读码 | ✅ |
| **B6** | 无新增公开 API | C1-C5 | 除 `limitations` 键外无新公开函数/类/配置/CLI | `git diff` + grep；E1/E4 | ✅ |
| **B7** | `limitations` 为 additive 键 | C1 §4.1.4 | 原有 11 个结果键逐字不变；新键不覆盖旧键 | T-A01a-04；E2 | ✅ |

---

## 3. 不变式（C 组 12 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **C1** | 选中 ⇒ `signal_clean > 0` | C1 落码 | 负/零/ NaN 信号无目标仓位 | T-A01a-01/03/08；E2 | ✅ |
| **C2** | 选股数 = `min(top_n, positive_count)` | C1 落码 | 三分支逐一验证；含 `positive_count` 0/≤/> | T-A01a-02/08；E2 | ✅ |
| **C3** | tie 按股票索引升序 | C1 落码 | 并列处保留最小索引；同输入确定 | T-A01a-02/08；E2 | ✅ |
| **C4** | 非 abs 分支逐字一致 | C1 落码 | `n_stocks<=top_n` 比较符/顺序不变 | T-A01a-06；E3 | ✅ |
| **C5** | 无负目标仓位 | C1 落码 | 负信号列 `positions==0`；目标公式不变 | T-A01a-01/03；E2 | ✅ |
| **C6** | `n_selected==0` 原样返回 | 既有逻辑 | 全 NaN/全负/过滤后空 → 持仓/现金不变 | 既有 all-NaN/零价 + T-A01a-07；E2 | ✅ |
| **C7** | `top_n<=0` 原样返回 | C1 早退 | 不产生新目标；现金不变 | T-A01a-07；E2 | ✅ |
| **C8** | 先选后过滤、不补位 | C1 落码 | `sum(selected & buyable) <= top_n`；不补位 | T-A01a-05；E2 | ✅ |
| **C9** | `limitations` 11 键 | C1 落码 | `set(limitations)` 精确等于 11 键 | T-A01a-04；E2 | ✅ |
| **C10** | `metrics_method` 不变 | C1 不改表达式 | 键集/值不变 | 既有 `test_metrics_single_source`；E1 | ✅ |
| **C11** | golden/cross 零变化 | C1 非 abs 分支不变 | golden 22 零重录；cross 5 例不变 | E1 | ✅ |
| **C12** | 5000 股再平衡 `<10ms` | C1 落码 | 既有性能测试通过 | `test_numba_jit_performance`；E1 | ✅ |

---

## 4. 测试（D 组 9 项）

| ID | 用例 | DoR | DoD（红→绿） | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **D1** | T-A01a-01 负信号不买（kernel） | C5 测试落码 | S1 红：索引 1 仓位>0；S3 绿：索引 1==0 | pytest T01；E1 | ✅ |
| **D2** | T-A01a-02 并列精确 top_n | C5 | S1 红：4 只；S3 绿：2 只（0/1） | pytest T02；E1 | ✅ |
| **D3** | T-A01a-03 引擎方向/tie | C5 | S1 红：负信号列>0；S3 绿：全 0 且持仓==2 | pytest T03；E1 | ✅ |
| **D4** | T-A01a-04 limitations schema | C5 | S1 红：KeyError；S4 绿：11 键 + 值 | pytest T04；E1 | ✅ |
| **D5** | T-A01a-05 masks/不补位 | C5 | S1 红：KeyError（红源非“不补位”）；S4 绿：`{T,F}`/`{T,T}` + 只剩索引 1 | pytest T05；E1 | ✅ |
| **D6** | T-A01a-06 非 abs 守卫 | C5 | S1-S6 均绿：`[1,-1]` → 索引 0>0、1==0 | pytest T06；E1 | ✅ |
| **D7** | T-A01a-07 top_n<=0 | C5 | S1 红：旧全选覆盖持仓；S3 绿：原样返回 | pytest T07；E1 | ✅ |
| **D8** | T-A01a-08 镜像 parity + 期望 mask | C5 | S1 红：期望 mask 不满足；S2/S3/S5 期间 parity 续红；S5 绿 | pytest T08；E1 | ✅ |
| **D9** | T-A01a-09 spec 语义 | C5 | S1 红：旧 `[T,T,F,F]`；S5 绿：新 `[T,F,T,F]`/`[T,T,F,F]` | pytest T09；E1 | ✅ |

---

## 5. 兼容性（X 组 8 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **X1** | golden G4/G5 零重录 | C1 非 abs 分支不变 | `-k golden` = 22；`tests/golden/` 零 diff | E1 | ✅ |
| **X2** | cross-engine 5 例不变 | C1 非 abs 分支不变 | `test_cross_engine_equivalence.py` 5 passed | E1 | ✅ |
| **X3** | P-015 B1-B5 输出不变 | C3 同步 | `verify_p015.py` 28 断言 + 1 豁免 exit 0 | E2 手动；E1 | ✅ |
| **X4** | reference-diff JIT 路径 | C2 同步 | `test_reference_diff.py` 全绿（含 tie case） | E1 | ✅ |
| **X5** | reference-diff 无 JIT 路径 | C2 同步 | `NUMBA_DISABLE_JIT=1` 下全绿 | E1 | ✅ |
| **X6** | `metrics_method` 6 键不变 | C1 不改表达式 | 既有精确键集断言通过 | E1 | ✅ |
| **X7** | 结果消费者兼容 | C1 additive | §13.2 九项均为子集/`metrics_method` 精确键集；无表外严格键集 | E3/E4 | ✅ |
| **X8** | 无新增依赖 / Python 兼容 | C1-C5 | `git diff pyproject.toml` 为空 ✅（E1）；Python 3.11/3.12 CI 绿 ✅（run 47321054216 四 job success） | E1 | ✅ |

---

## 6. 结果 schema（F 组 6 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **F1** | 11 键精确键集 | C1 §4.1.4 | 与 DESIGN D5 完全一致，无多/少键 | T-A01a-04；E2 | ✅ |
| **F2** | 字段值正确 | C1 常量 | `same_close`/`flat_rate`/`False`/`False`/`long_only_signal_desc_top_n`/`signal_desc_index_asc`/`"1.0"` | T-A01a-04；E2 | ✅ |
| **F3** | `masks_applied` dict | C1 | 两键 bool；只 buyable/两者组合正确 | T-A01a-05；E2 | ✅ |
| **F4** | `purpose`/`unsupported_features` 复制 | C1 | 值相等；`unsupported_features` 为 list 副本（非共享对象） | T-A01a-04；E2 | ✅ |
| **F5** | `limitations` 字段均为 JSON 基础类型 | C1 | 仅含 str/list/bool/dict；无 ndarray/自定义对象（静态核验） | E3 读码 | ✅ |
| **F6** | `schema_version` 版本化 | C1 | `"1.0"`；未来字段变更须升版 | E3 读码 | ✅ |

---

## 7. 文档（G 组 6 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **G1** | `BACKTEST_CALIBER_MAPPING` 更新 | C6 | 新增“选股方向”行；选股并列/输出/掩码行更新；V3 锚点回填 | E3/E4 | ✅ |
| **G2** | 3 份历史文档注记 | C6 | DESIGN_p015 L46/L96/L162、IMPL_backtest L283、CHECKLIST_p015 L166 均有 superseded 注记 | E3 | ✅ |
| **G3** | 复权行 `from_data_manager` 更正 | C6 | 改为 `from_pandas_dataframes` + “调用方传入、不做复权转换” | E3 | ✅ |
| **G4** | CHANGELOG 行为变更 | C6 | Fixed/Added/Changed 三条覆盖负信号/limitations/选股语义 | E3 | ✅ |
| **G5** | PROGRESS 台账 | C6 | §3.123 Step 5 + §3.124 Step 7 + Step 9/10 后续条目（Step 9 后） | E3 | ✅ |
| **G6** | 活文档无 abs 矛盾 | C6 | `BACKTEST_CALIBER_MAPPING`/模块 docstring 不再声称 abs；历史文档均有注记 | E4 grep | ✅ |

---

## 8. 门禁（H 组 11 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **H1** | pytest collect | S6 | **1699** | `pytest --collect-only -q`；E1 | ✅ |
| **H2** | 全量 | S6 | **1698 passed + 1 skipped**（`MPLBACKEND=Agg`） | pytest；E1 | ✅ |
| **H3** | `-k a01a` | S6 | **10**（9 新增 + 1 既有 `test_p060a_a01a_commission_floor_applies` 名称含 a01a；Step 9 实测更正） | pytest；E1 | ✅ |
| **H4** | golden | S6 | **22 零重录** | pytest `-k golden`；E1 | ✅ |
| **H5** | `-k p059` | S6 | **63** | pytest；E1 | ✅ |
| **H6** | mypy 14 目录 | S6 | **167 files, 0 errors** | mypy；E1 | ✅ |
| **H7** | black | S6 | **349** | black --check；E1 | ✅ |
| **H8** | lint-imports | S6 | **3 kept / 0 broken** | lint-imports；E1 | ✅ |
| **H9** | `uv lock --check` | S6 | **exit 0（139 packages）** | uv；E1 | ✅ |
| **H10** | `verify_p015` 手动 | S6 | **28 断言 + 1 豁免 exit 0** | 手动；E2 | ✅ |
| **H11** | 不修改清单零 diff | S6 | C7 文件 `git diff` 为空 | git diff；E1 | ✅ |

---

## 9. Step 8 一致性（I 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **I1** | RESEARCH ↔ DESIGN 对齐 | 四文档完稿 | D1-D9 可追溯 K/G/U/H；关键发现被使用 | E3 表 | ✅ PASS（§15） |
| **I2** | DESIGN ↔ IMPL 对齐 | 四文档完稿 | D1-D9/I1-I12/T01-09 在 C1-C6 有对应物 | E3 表 | ✅ PASS（§15） |
| **I3** | IMPL ↔ CHECKLIST 对齐 | 本文件完稿 | C1-C7 每个变更点在 A-L 有验收项 | E3 表 | ✅ PASS（§15） |
| **I4** | 术语一致 | 四文档 | long-only/tie-break/limitations/masks_applied/positive_count/n_selected/top_n 用法一致 | E3/E4 | ✅ PASS（§15） |
| **I5** | 双向引用完整 | 四文档 | RESEARCH↔DESIGN↔IMPL↔CHECKLIST + PROGRESS 互引成立 | grep；E4 | ✅ PASS（§15） |
| **I6** | 断言延续 | 四文档 | H-A01a-1..4 / U-A01a-9..12 状态按最新词表标注 | E3 | ✅ PASS（§15） |
| **I7** | 派生需求登记 | 四文档 | D-IMPL-1..5 在 CHECKLIST/IMPL 均有验收/说明 | E3 | ✅ PASS（§15） |

---

## 10. 错误处理（J 组 6 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **J1** | `top_n<=0` | C1 | 无异常；原持仓/现金 | T-A01a-07；E2 | ✅ |
| **J2** | `positive_count==0` | C1 | 全 False；原样返回 | T-A01a-08 组 3/4；E2 | ✅ |
| **J3** | `n_selected==0` | 既有 | 原样返回 | 既有 all-NaN/零价；E2 | ✅ |
| **J4** | 掩码缺失 | C1 | 全 True；`masks_applied` 对应 False | T-A01a-04；E2 | ✅ |
| **J5** | 选中价格 `<=0` | 既有 | 目标 0；不计新交易 | 既有 price filter；E2 | ✅ |
| **J6** | NaN/±inf 边界 | 既有 | NaN→0 不入选；±inf 保持现状（O-A01a-3） | T-A01a-08 组 5；E3 | ✅ |

---

## 11. 性能（K 组 3 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **K1** | 5000 股再平衡 `<10ms` | C1 | `test_numba_jit_performance` 通过 | E1 | ✅ |
| **K2** | O(n)+argpartition，无 argsort | C1 | 代码无 `np.argsort`；tie 扫描 O(n) | E3 读码 | ✅ |
| **K3** | 无新增逐日 I/O/序列化 | C1 | kernel 无 I/O；`limitations` 每 run 一次 | E3 | ✅ |

---

## 12. Step 10 ADD（L 组 5 项）

| ID | 阶段 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **L1** | Phase 0 Spec 质量门 | 四文档完稿 | 判据可证伪、模块映射、接口契约、拒绝方案齐全 | E3 | ✅ D1-D9/M1-M11/I1-I12/§7 契约齐备（Step 4 复审 §20 背书） |
| **L2** | Phase 1 完整性 | 代码落码 | DESIGN 每个元素在代码有实现 | E1/E3 | ✅ kernel 块/8 常量/limitations/两镜像/9 例全部落码（§13.1） |
| **L3** | Phase 2 忠实度 | 代码落码 | 实现与设计一致；偏差登记 | E1/E3 | ✅ 与 D1-D9 一致（T01-T09 + verify_p015）；偏差 D-IMPL-1..5 + D-S9-1..3 已登记 |
| **L4** | Phase 3 必要性 | 代码落码 | 代码每个行为有设计依据 | E3 | ✅ 选股块←D1、常量/limitations←D5/D6、镜像←D7、tie case←D7/§12.2 |
| **L5** | Phase 4 语义 | 代码落码 | 机械合规且不违背意图（long-only 方向/限制块） | E3/E4 | ✅ 九例 + 28 断言机械合规；语义符合 long-only 筛选器意图 |

---

## 13. Step 9 红→绿记录（F5，已填）

> **Step 9 状态**：已执行（2026-12-04，E1 命令实测）。下表“实测”列已填红/绿读数；门禁实测汇总见 §13.1。

| 步 | 动作 | 预期（来自 IMPL §11） | 实测（Step 9 填） |
|---|---|---|---|
| **S0** | 基线冻结 | collect 1690 / golden 22 / p059 63；工作区仅文档 | collect **1690**；golden **22**；p059 **63**；`git status` 仅 4 份新文档 + PROGRESS |
| **S1** | 写 9 例 + tie case | T01/02/03/04/05/07/08/09 红；T06 绿；reference-diff 旧-旧绿 | **8 failed / 1 passed**（T06 绿）；红源：T01 索引 1=50000、T02 索引 2=25000、T03 列 1=500、T04/T05 `KeyError: 'limitations'`、T07 旧全选 `[12.5]*4`、T08 期望 mask 不符、T09 spec mask 不符；`test_reference_diff` **9 passed** |
| **S2** | 更新参考镜像 | `test_reference_diff` 红（镜像漂移） | **2 failed / 7 passed**（`test_rebalance_kernel_matches_reference` + `..._python_fallback_matches`） |
| **S3** | 更新内核选股 | T01/02/03/06/07 绿；T08 仍红（spec 未改）；T04/05/T09 红；reference-diff 绿 | **5 passed / 4 failed**（T04/T05/T08/T09 红）；`test_reference_diff` + `test_numba_jit_performance` **16 passed**（`np.bool_` JIT 编译通过） |
| **S4** | 加 limitations | T04/05 绿；`metrics_method` 既有测试绿 | **2 failed / 16 passed**（仅 T08/T09 红；含 `test_metrics_single_source` 全绿） |
| **S5** | 更新 P-015 规格 | T08/T09 绿；`verify_p015` exit 0 | **9 passed**；`test_reference_diff` **9 passed**；`verify_p015` → **28 断言（失败 0）+ 豁免 1，exit 0** |
| **S6** | 全量门禁 | collect 1699 / 1698+1 / golden 22 / p059 63 / mypy 167·0 / black 349 / lint 3 / lock 0 | 全部命中（见 §13.1）；`-k a01a` 实测 **10**（偏差 D-S9-1） |

**F5 两读数形态**：

- **红**：`pytest tests/test_a01a_v3_direction_semantics.py -q` 非零退出 + 失败用例名 + 关键断言行；S2 另记 `test_reference_diff` 非零退出。
- **绿**：同一命令 exit 0 + `9 passed`；`test_reference_diff`、golden、p059、全量各自 exit 0 + 计数。

### 13.1 Step 9 门禁实测汇总（E1，2026-12-04）

| 门禁 | 实测 | 判定 |
|---|---|---|
| pytest collect | **1699 tests collected** | ✅（1690 + 9） |
| 全量 | **1698 passed, 1 skipped**（207.03s，`MPLBACKEND=Agg`） | ✅ |
| `-k a01a` | **10** = 9 新增 + 1 既有 `test_p060a_a01a_commission_floor_applies` | ✅（偏差 D-S9-1） |
| golden | **22 passed**；`git status` 无 `tests/golden/` 变更 | ✅ 零重录 |
| `-k p059` | **63 passed** | ✅ |
| mypy（14 目录） | **Success: no issues found in 167 source files** | ✅ |
| black | **349 files would be left unchanged** | ✅ |
| lint-imports | **3 kept, 0 broken** | ✅ |
| `uv lock --check` | **Resolved 139 packages**，exit 0 | ✅ |
| `verify_p015` | **28 项断言（失败 0）+ 豁免登记 1**，exit 0 | ✅ |
| reference-diff（`NUMBA_DISABLE_JIT=1`） | **9 passed** | ✅ |

**偏差登记**：

| ID | 偏差 | 处置 |
|---|---|---|
| **D-S9-1** | `-k a01a` 实测 10 而非静态预估 9：既有 `tests/test_p060a_execution_cost.py::test_p060a_a01a_commission_floor_applies` 名称含 `a01a`，被 `-k` 命中 | 预期值按实测更正为 10；**不**改名既有测试（超出本批范围）；新增 9 例与 collect 1699 不受影响 |
| **D-S9-2** | `_spec.select_top` 首版 `np.where`/`np.partition` 返回 Any → mypy `no-any-return` 1 条 | 已加 `work: np.ndarray` 标注 + `threshold = float(...)`；mypy 复检 167 files 0 |
| **D-S9-3** | Step 6/7 未发现 `-k a01a` 既有名称碰撞（静态推演按模块名匹配） | 归入 D-S9-1，Step 9 实测暴露并收口 |

---

## 14. Step 10 验收统计与取证矩阵（已填）

### 14.1 计划项数（Step 7 计划，不是验收读数）

| 组 | 计划项数 |
|---|---|
| A 功能与语义 | 8 |
| B 接口 | 7 |
| C 不变式 | 12 |
| D 测试 | 9 |
| X 兼容性 | 8 |
| F 结果 schema | 6 |
| G 文档 | 6 |
| H 门禁 | 11 |
| I Step 8 一致性 | 7 |
| J 错误处理 | 6 |
| K 性能 | 3 |
| L Step 10 ADD | 5 |
| **合计** | **88** |

### 14.2 验收统计（Step 10 填）

| 类别 | 总数 | 通过 | 失败 | 待办 |
|---|---|---|---|---|
| A 功能与语义 | 8 | 8 | 0 | 0 |
| B 接口 | 7 | 7 | 0 | 0 |
| C 不变式 | 12 | 12 | 0 | 0 |
| D 测试 | 9 | 9 | 0 | 0 |
| X 兼容性 | 8 | 8 | 0 | 0 |
| F 结果 schema | 6 | 6 | 0 | 0 |
| G 文档 | 6 | 6 | 0 | 0 |
| H 门禁 | 11 | 11 | 0 | 0 |
| I Step 8 一致性 | 7 | 7 | 0 | 0 |
| J 错误处理 | 6 | 6 | 0 | 0 |
| K 性能 | 3 | 3 | 0 | 0 |
| L ADD | 5 | 5 | 0 | 0 |
| **总计** | **88** | 88 | 0 | 0 |

> Step 10 必须把“待填”替换为整数，并满足逐行 `总数 = 通过 + 失败 + 待办` 与总计按列求和；不得从 pytest 总数推算（RULE-2）。

### 14.3 取证矩阵（Step 10 填）

| 取证手段（等级） | 覆盖项 | 结果（Step 10 填） |
|---|---|---|
| 新增 9 例 pytest（E1） | A1-A7 / D1-D9 / J1-J6 | ✅ S1 红 8F/1P → S5 绿 9P（§13） |
| 全量 pytest（E1） | H2/H3 | ✅ 1698 passed + 1 skipped / `-k a01a` 10 |
| golden / p059（E1） | H4/H5 | ✅ 22 零重录 / 63 |
| reference-diff JIT + `NUMBA_DISABLE_JIT=1`（E1） | X4/X5 | ✅ 9 passed / 9 passed |
| mypy/black/lint/uv（E1） | H6-H9 | ✅ 167 files 0 / 349 / 3 kept / exit 0 |
| `git diff` 零变更面（E1） | A3/X1/X2/X8/H11 | ✅ C7 清单 + tests/golden/ + pyproject 零 diff；cross-engine 5 passed |
| `verify_p015` 手动（E2） | X3/H10 | ✅ 28 断言 + 1 豁免 exit 0 |
| 静态读码（E3 @commit） | B1-B7/C4/F2/F6/K2/K3 | ✅ inspect 四签名同构 / 8 常量 / 11 键 / 内核无 argsort |
| grep/盲区扫描（E4） | G6/I4/I5/X7 | ✅ 活文档仅存 A-01a 勘误性 abs 提及 / 互引 41+11 / 无表外严格键集 |

### 14.4 ADD Iron Law（Step 10 勾选）

- [x] 断言恒真式已检查（方向/tie 断言非恒真——T01/T02 断言具体列值与数量，旧代码下实测失败 S1）
- [x] 单文件检查盲区已扫描（两镜像 parity T08 + §13.2 消费面九项；全仓 `assert set` 扫描仅 metrics_method 两处——Step 4 §20.2）
- [x] 设计文档独有约束有测试（`limitations` 11 键 T04 / `masks_applied` T05 / tie-break T02+T08）
- [x] 阻断性修正有回归测试（T01/T03 负信号 / T02 并列超选 / reference-diff 确定性并列 case）

### 14.5 验收决定（Step 10 填）

- [ ] 验收通过：所有 P1 项通过，无阻塞性问题
- [x] 有条件通过：本地验收 **87/88 通过、0 失败、1 待办（X8 CI）**；唯一条件 = 提交推送后 CI 四 job 全绿（Python 3.11/3.12）。复审人 = 主审（兼实施者；RULE-4 降级声明：独立 agent 前次两度未产出裁决报告）；建议提交前做一轮独立 code review 补强——**条件已满足**：CI run 47321054216 四 job 全绿（2026-12-04，commit `0e3ea6e`；test 3.11/3.12 + arch-check + lock-check）
- [ ] 验收失败：<原因>

---

## 15. Step 8 一致性复审记录（2026-12-04）

> **复审方式**：主审自查声明（RULE-4）——两次独立 agent 调用（Explore）均仅返回片段索引、未产出 I1-I7 裁决报告（降级如实记录）；主审按 I1-I7 逐项读码核对四文档与 PROGRESS。自查独立性弱于 RULE-5 异构复审，Step 10 验收（L 组）由独立审计补强。
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 0 P2 / 3 P3**（全部回写，见 §15.2）；I1-I7 全过，**可进 Step 9**。

### 15.1 I1-I7 裁决

| ID | 裁决 | 证据锚点 |
|---|---|---|
| **I1** | ✅ PASS | DESIGN §2.1 追溯表 + §2.3 假设处置表；D2/D4/D9 锚点在正文（D2↔U-A01a-7/C14/C16/C17；D4↔M-D 否决；D9↔RESEARCH §1.2 边界表）。关键发现均被使用：第二处 abs 镜像 `tests/_reference_impl.py`→D7/C2；`top_n=0` 旧行为→D1 规则 1；P-015 B4 等价→D7/§12.2 |
| **I2** | ✅ PASS | D1→IMPL §4.1.3；D2→§4.1.3 实施说明（`> 0` 逐字）；D3→§4.1.3 末块+§9 I8；D4→C1 §4.1.1 docstring（long-only 语义，非代码面决策）；D5→§4.1.2+§4.1.4；D6→§4.1.4 `masks_applied`；D7→§4.2+§4.3；D8→§4.6；D9→§1+C7+§8；I1-I12→§9 逐条；T01-09→§4.5 |
| **I3** | ✅ PASS | C1→A1-A7/B5/B7/C1-C9/F1-F6/J1-J4/K1-K3/G6；C2→B3/X4/X5；C3→B4/X3；C4→X4（DoD 明示「含 tie case」）；C5→D1-D9；C6→A8/G1-G6；C7→H11 |
| **I4** | ✅ PASS | 11 键 / 8 常量 / 值（`long_only_signal_desc_top_n`、`signal_desc_index_asc`、`same_close`、`flat_rate`、`"1.0"`、False/False）在 DESIGN §5、IMPL §4.1.2/§4.1.4、CHECKLIST B5/F1-F3 三处逐字一致；RESEARCH U-A01a-3 为 Step 1 旧建议值，已按 P3-3 加「以 DESIGN D5 为准」注记，非现行冲突 |
| **I5** | ✅ PASS | 四文档头部 依据/上游 互引链逐文件读取成立（RESEARCH↔DESIGN↔IMPL↔CHECKLIST）；PROGRESS §3.121-3.124 引用四文档（grep 确认）；P3-1/P3-2 为 PROGRESS 旧词表残留，已勘误 |
| **I6** | ✅ PASS | H-A01a-1..3 转 A（RESEARCH §6.1 处置注 + DESIGN §2.3）、H-A01a-4 转 B；承接 H-1/H-2→A1/A4、H-3→B7（§13.2）、H-4→A8/G4。U-A01a-9..12 四元块在 DESIGN §17；U-9→J6、U-12→A8/G4、U-10/U-11 范围外（D9 表登记 → A-24/A-01b） |
| **I7** | ✅ PASS | IMPL §12 五条均有说明；CHECKLIST 验收映射：D-IMPL-1→D8/H3、D-IMPL-2→A1/K1（JIT 首跑）、D-IMPL-3→K2、D-IMPL-4→K3、D-IMPL-5→X4 |

### 15.2 发现与处置（P3-1..P3-3，均已回写）

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | 本文件 §14.3 取证矩阵 grep 行残留旧组项号 `E7`（Step 7 尾声 E→X 改名遗漏） | **已回写**：`E7` → `X7` |
| P3-2 | PROGRESS §3.124 分组行「E 兼容性 8」与判据行「（E4/E5）（E1-E3）」为改名前旧词表 | **已回写**：改为「X 兼容性 8 /（X4/X5）/（X1-X3）」并加勘误注 |
| P3-3 | PROGRESS §3.123 D-IMPL-2 行写「用 `bool` 而非 `np.bool_`」，与 Step 6 P2-2 修正后的 IMPL §12 相反；RESEARCH U-A01a-3 旧建议值与 DESIGN D5 冻结值演进不一致 | **已回写**：PROGRESS 加勘误注；RESEARCH U-A01a-3 加「以 DESIGN D5 为准」注 |

### 15.3 附加交叉核对

- 门禁预期 IMPL §10.2 ↔ CHECKLIST H1-H10 逐字一致：1699 / 1698+1 / 9 / 22 / 63 / 167·0 / 349 / 3 kept / lock 0 / 28 断言+1 豁免。
- CHECKLIST §14.1 合计复核：8+7+12+9+8+6+6+11+7+6+3+5 = **88** ✓（与 §14.2 总行一致）。
- 旧组引用 grep：全文档仅 §14.3 一处 `E7` 残留（已回写）；其余 `E1-E5` 均为证据等级合法用法。

---

## 16. 后续行动

| 行动 | 责任人 | 状态 |
|---|---|---|
| Step 8 一致性（I1-I7） | 主审自查（RULE-4） | ✅ 完成（§15） |
| Step 9 TDD（S0-S6 + F5 红→绿） | 实施者 | ✅ 完成（§13/§13.1） |
| Step 10 ADD + 取证矩阵 + 统计 | 主审自查（RULE-4 降级声明） | ✅ 完成（§14；建议提交前独立复核补强） |
| 更新 PROGRESS/CHANGELOG | 实施者 | ✅ 完成（PROGRESS §3.121-3.127 / CHANGELOG 三条） |
| 提交/CI（需用户授权） | 用户/实施者 | ✅ 完成（`0e3ea6e` 已推送；CI run 47321054216 四 job 全绿） |

---

## 17. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 7 CHECKLIST 初稿：A-L 组 88 项，DoR/DoD/证据出口；Step 8/9/10 待执行；未写代码 |
| 2026-12-04 | v1.1 | Step 8 一致性复审（主审自查 RULE-4）：I1-I7 全过，0 P1/0 P2/3 P3；§14.3 `E7`→`X7`、I 组状态置 ✅、新增 §15 复审记录（原 §15/16 顺延为 §16/17） |
| 2026-12-04 | v1.2 | Step 9 TDD 执行（S0-S6）：§13 红→绿实测回填、新增 §13.1 门禁实测汇总与偏差 D-S9-1..D-S9-3；H3 预期按实测更正为 10 |
| 2026-12-04 | v1.3 | Step 10 验收（主审自查 RULE-4）：88 项逐项核对 87 通过/0 失败/1 待办（X8 CI）；§14.2/14.3/14.4/14.5 填毕、L1-L5 ADD 通过、A-K 组状态置 ✅；验收决定 = **有条件通过**（条件：提交后 CI 四 job 全绿） |
| 2026-12-04 | v1.4 | 批次关闭：commit `0e3ea6e` 推送；CI run 47321054216 四 job 全绿（test 3.11/3.12 + arch-check + lock-check）；X8 置 ✅、§14.2/14.5 收口 → **88/88 验收通过** |
