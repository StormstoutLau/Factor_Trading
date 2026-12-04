# CHECKLIST — A-01b1 V3 信号时点与掩码拒绝（signal_lag / mask_policy / limitations 1.1）

> **批次**：A-01b1（A-01b 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：**Step 9-10 完成，批次关闭**（Step 10 验收 **通过 100/0/0**——初判 98/0/2，提交 `a798c71` 后 CI run 47377932247 四 job 全绿，条件项 2026-12-05 闭环，见 §14）。
> **依据**：[DESIGN_a_01b](DESIGN_a_01b_v3_execution_semantics.md)（§16 Step 4 复审）/ [IMPL_a_01b](IMPL_a_01b_v3_execution_semantics.md)（§16 Step 6 复审）/ [RESEARCH_a_01b](RESEARCH_a_01b_v3_execution_semantics.md)（§13 Step 2 复审）
> **统计口径**：RULE-2——Step 10 的验收统计只能来自本文件逐项核对，不得从 pytest 总数推算。
> **计划项数**：**100 项**（A8 / B7 / C12 / D12 / X10 / F7 / G6 / H12 / I7 / J10 / K4 / L5）；Step 10 以逐项勾选为准。

---

## 0. 判据约定

- **DoR（Definition of Ready）**：该项可开始验收的前提（代码/测试/命令/文档已存在）。
- **DoD（Definition of Done）**：该项通过的**可机械核验**条件（命令、退出码、计数、键集、行号）。
- **状态词**：`待Step8` / `待Step9` / `待Step10`；**Step 7 不预填“通过”**。
- **证据等级**：E1 可重放命令 / E2 运行时脚本（场景自选）/ E3 静态读码（绑 commit）/ E4 盲区扫描或 grep；E5 推测不进入结论。
- **不预填原则**：所有“实测”列在 Step 9/10 之前保持空或写“待Step”；禁止无证据的通过标记。
- **基线**：代码 `16e3d1a`；A-01a 门禁读数 collect 1699 / 全量 1698+1 / golden 22 / `-k a01a` 10 / mypy 167·0 / black 349 / lint-imports 3 / uv lock 0。

---

## 1. 范围与变更面（A 组 8 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **A1** | `signal_lag` 配置 + 默认 1 + 索引生效 | C1 §4.1.3/§4.1.4 落码 | 再平衡日 `i` 用 `signal[i-1]`；`signal_lag=0` 用 `signal[i]`；默认配置即 lag=1 | T-A01b-04/05；E2 | ✅ |
| **A2** | `i - signal_lag < 0` 不调仓 | C1 §4.1.4 早退 | `signal_lag=2, i=1` → 持仓/现金不变；`i=2` 才建仓 | T-A01b-06；E2 | ✅ |
| **A3** | `mask_policy` 默认 `"reject"` | C1 §4.1.3/§4.1.4 落码 | `buyable`/`sellable` 任一缺失 → `ValueError`，消息含缺失键 + `allow_missing` 提示 | T-A01b-01/02；E2 | ✅ |
| **A4** | `"allow_missing"` 逃生口 | C1 §4.1.4 落码 | 缺掩码可运行；全 True；warning 恰一次；`masks_applied.policy=="allow_missing"` | T-A01b-03/11；E2 | ✅ |
| **A5** | `limitations` schema 1.1 | C1 §4.1.2/§4.1.5 落码 | 非空结果 12 键；`schema_version=="1.1"`；`signal_lag`/`masks_applied.policy` 存在 | T-A01b-07；E2 | ✅ |
| **A6** | P-015 规格升 1.1 + lag | C2 落码 | `SPEC_VERSION=="1.1"`；`CaseSpec.signal_lag==1`；`_simulate` 用 `factor[i-lag]`；`meta.json` 含 `signal_lag` | T-A01b-12；E2 | ✅ |
| **A7** | `export_case` 掩码 + lag 透传 | C3 落码 | loader 含 `buyable`/`sellable` 全 True；engine 配置含 `signal_lag` | E3 读码；E1 生成 | ✅ |
| **A8** | 行为变更登记 | C7 CHANGELOG/PROGRESS | 含默认 lag=1、mask reject、schema 1.1、P-015 1.1 四项 | E3/E4 | ✅ |

---

## 2. 接口（B 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **B1** | `VectorBacktestEngine.__init__` 签名不变 | C1 落码 | `(self, config: Optional[dict] = None)`；无新增位置参数 | `inspect.signature`；E1 | ✅ |
| **B2** | `_rebalance_vectorized` 签名不变 | C1 落码 | `(self, date_idx: int, top_n: int) -> None` | `inspect.signature`；E1 | ✅ |
| **B3** | `_generate_results` 签名不变 | C1 落码 | `(self) -> dict[str, Any]`；仅结果键变化 | `inspect.signature`；E1 | ✅ |
| **B4** | `_rebalance_kernel` 签名不变 | C1 **不改** | 9 参数/返回 `(ndarray, float)` 与基线逐参一致 | `inspect.signature`；E1 | ✅ |
| **B5** | `ref_rebalance_kernel` 签名不变 | C8 **不改** | 9 参数与内核同构；不 import 被测实现 | `inspect.signature` + grep；E1/E3 | ✅ |
| **B6** | `select_top` 签名不变 | C8 **不改** | `(signal_row: np.ndarray, top_n: int) -> np.ndarray` | `inspect.signature`；E1 | ✅ |
| **B7** | 无新增公开 API/依赖 | C1-C3 | 除两个 cfg 键与 `signal_lag`/`masks_applied.policy` 结果字段外无新公开面；`pyproject.toml` 零 diff | `git diff` + grep；E1/E4 | ✅ |

---

## 3. 不变式（C 组 12 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **C1** | lag 索引 | C1 落码 | `signal_lag=1` → `signal[i-1]`；`0` → `signal[i]` | T-A01b-04/05；E2 | ✅ |
| **C2** | 早退不调仓 | C1 落码 | `i-lag<0` → `positions[i]==positions[i-1]`、`cash[i]==cash[i-1]` | T-A01b-06；E2 | ✅ |
| **C3** | 默认拒绝缺失 | C1 落码 | 任一掩码缺失 + `reject` → `ValueError` | T-A01b-01/02；E2 | ✅ |
| **C4** | allow_missing 一次 warning | C1 落码 | 同一 engine 多日再平衡仅 1 条 warning | T-A01b-03；E2 `caplog` | ✅ |
| **C5** | `masks_applied` 3 键 | C1 落码 | 恒为 `buyable`/`sellable`/`policy` | T-A01b-07/11；E2 | ✅ |
| **C6** | schema 1.1 恰 12 键 | C1 落码 | `set(limitations)` 精确等于 DESIGN §3.4 的 12 键 | T-A01b-07；E2 | ✅ |
| **C7** | `signal_timing` 派生 | C1 落码 | lag=0 → `same_close`；lag>=1 → `lagged_close` | T-A01b-07/08；E2 | ✅ |
| **C8** | `metrics_method` 不变 | C1 不改 metrics | 6 键/值不变 | 既有 `test_metrics_single_source`；E1 | ✅ |
| **C9** | kernel/ref 零改动 | C8 **不改** | `_rebalance_kernel`/`ref_rebalance_kernel` git diff 为空 | `git diff`；E1 | ✅ |
| **C10** | golden/cross 零变化 | C6 补 True 掩码 | golden 22 零重录；cross 5 例不变 | E1 | ✅ |
| **C11** | P-015 G1 parity | C2 同步 | V3↔spec 逐日 qty/cash/pv 全等；B4 翻转日 i=4 | T-A01b-12 + 手动；E2 | ✅ |
| **C12** | legacy 复现 | C1 落码 | `signal_lag=0` + `allow_missing` 的 positions/cash/pv 与 A-01a 逐值一致 | T-A01b-08；E2 | ✅ |

---

## 4. 测试（D 组 12 项）

| ID | 用例 | DoR | DoD（红→绿） | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **D1** | T-A01b-01 双掩码缺失拒绝 | C4 落码 | S1 红：现静默运行；S2 绿：`ValueError` 含 `buyable`/`sellable`/`allow_missing` | pytest T01；E1 | ✅ |
| **D2** | T-A01b-02 仅缺 sellable 拒绝 | C4 | S1 红：现运行；S2 绿：`ValueError` 含 `sellable` | pytest T02；E1 | ✅ |
| **D3** | T-A01b-03 allow_missing 全 True | C4 | S1 红：schema 1.0/2 键；S3 绿：3 键 + warning 1 条 | pytest T03；E1 | ✅ |
| **D4** | T-A01b-04 lag=1 用前日信号 | C4 | S1 红：日 1 选 index 0；S2 绿：日 1 选 index 1、日 2 选 index 0 | pytest T04；E1 | ✅ |
| **D5** | T-A01b-05 lag=0 同 bar | C4 | S1 绿：日 1 选 index 0、日 2 选 index 1 | pytest T05；E1 | ✅ |
| **D6** | T-A01b-06 lag=2 早退 | C4 | S1 红：日 1 建仓；S2 绿：日 1 无持仓、日 2 建仓 | pytest T06；E1 | ✅ |
| **D7** | T-A01b-07 schema 1.1 | C4 | S1 红：11 键/1.0；S3 绿：12 键/1.1/值全对 | pytest T07；E1 | ✅ |
| **D8** | T-A01b-08 legacy 复现 | C4 | S1 绿：positions/cash/pv 与 A-01a 一致；`signal_timing=="same_close"` | pytest T08；E1 | ✅ |
| **D9** | T-A01b-09 非法 signal_lag | C4 | S1 红：无校验；S2 绿：`-1`/`True`/`1.5` 均 `ValueError`；`np.int64(2)` 接受 | pytest T09；E1 | ✅ |
| **D10** | T-A01b-10 非法 mask_policy | C4 | S1 红：无校验；S2 绿：`"warn"` → `ValueError` | pytest T10；E1 | ✅ |
| **D11** | T-A01b-11 部分掩码 + 不补位 | C4 | S1 红：schema/2 键；S3 绿：`{T,F,"allow_missing"}` + 只剩索引 1 | pytest T11；E1 | ✅ |
| **D12** | T-A01b-12 spec lag 镜像 | C4 | S1 红：spec i=3 即翻转；S4 绿：i=4 翻转 + V3↔spec 逐日相等 | pytest T12；E1 | ✅ |

---

## 5. 兼容性（X 组 10 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **X1** | golden G4/G5 零重录 | C6 补 True 掩码 | `-k golden` = 22；`tests/golden/` 零 diff | E1 | ✅ |
| **X2** | cross-engine 5 例不变 | C6 补 True 掩码 | `test_cross_engine_equivalence.py` 5 passed；数值零变化 | E1 | ✅ |
| **X3** | P-015 B1/B2/B3/B5 不变 | C2 同步 | 四例输出与 A-01a 基线逐值一致 | E2 手动 | ✅ |
| **X4** | P-015 B4 翻转日后移 + G1 | C2 同步 | B4 翻转日 i=4；G1 V3↔spec 全等；报告已重生成 | E2 手动；E1 | ✅ |
| **X5** | reference-diff JIT 路径 | C8 不改 | `test_reference_diff.py` 全绿（含 tie case） | E1 | ✅ |
| **X6** | reference-diff 无 JIT 路径 | C8 不改 | `NUMBA_DISABLE_JIT=1` 下全绿 | E1 | ✅ |
| **X7** | `metrics_method` 6 键不变 | C1 不改 | 既有精确键集断言通过 | E1 | ✅ |
| **X8** | 结果消费者兼容 | C1 additive | A-01a 测试升 1.1 后通过；其他消费者仅读子集；无表外严格键集 | E3/E4 | ✅ |
| **X9** | 无新增依赖 / Python 兼容 | C1-C3 | `git diff pyproject.toml` 为空；Python 3.11/3.12 CI 绿 | E1 | ✅（CI run 47377932247 回填） |
| **X10** | 旧 1.0 case dir 拒绝 + 迁移 | C2 版本强校验 | 旧 meta `spec_version=1.0` → `ValueError`；B1-B5 已重新生成 1.1 | E2/E1 | ✅ |

---

## 6. 结果 schema（F 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **F1** | 12 键精确键集 | C1 §4.1.5 | 与 DESIGN §3.4 完全一致，无多/少键 | T-A01b-07；E2 | ✅ |
| **F2** | 字段值正确 | C1 常量 | `"1.1"`/`same_close`/`lagged_close`/`1`/`flat_rate`/`False`/`False` | T-A01b-07；E2 | ✅ |
| **F3** | `masks_applied` 3 键 | C1 | `buyable`/`sellable` bool + `policy` 等于配置值 | T-A01b-07/11；E2 | ✅ |
| **F4** | `signal_timing` 派生 | C1 | lag=0/1 两分支分别 `same_close`/`lagged_close`；不由配置直接写 | T-A01b-07/08；E2 | ✅ |
| **F5** | `limitations` 均 JSON 基础类型 | C1 | 仅 str/int/bool/list/dict；无 ndarray/自定义对象 | E3 读码 | ✅ |
| **F6** | 空结果仍 `{}` | C1 早退 | `_portfolio_value` 为空时不出现 `limitations` | 既有空结果测试；E1 | ✅ |
| **F7** | schema 版本化 | C1 | `"1.1"`；A-01b2 若改 cash/lot/cost 语义须升 1.2 | E3 读码 | ✅ |

---

## 7. 文档（G 组 6 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **G1** | `BACKTEST_CALIBER_MAPPING` 更新 | C7 | §2.1 写明“默认 lag 1 日 + 同日收盘成交”“掩码默认拒绝缺失”“limitations 1.1” | E3/E4 | ✅ |
| **G2** | `APPENDIX_p015_external_calibration` 更新 | C7 | `spec_version=1.1`；B4 表重生成；翻转日后移注记 | E3 | ✅ |
| **G3** | CHANGELOG 行为变更 | C7 | Changed（lag=1/mask reject）+ Added（`signal_lag`/`mask_policy`/schema 1.1）+ P-015 1.1 | E3 | ✅ |
| **G4** | PROGRESS 台账 | C7 | §3.131 Step 7 + Step 9/10 后续条目 | E3 | ✅ |
| **G5** | engine docstring | C1 §4.1.1 | “时点与掩码 (A-01b1)”段存在，且不与 §3.4 矛盾 | E3 | ✅ |
| **G6** | 活文档无 “same_close 同 bar” 矛盾 | C7 | grep 不再把 V3 描述为“信号与执行同一 bar”；历史文档有注记 | E4 | ✅ |

---

## 8. 门禁（H 组 12 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **H1** | pytest collect | S6 | **1711**（A-01a 1699 + 12；以 `--collect-only -q` 实测为准） | E1 | ✅ |
| **H2** | 全量 | S6 | **1710 passed + 1 skipped**（`MPLBACKEND=Agg`；以实测为准） | E1 | ✅ |
| **H3** | `-k a01b` | S6 | **12** | E1 | ✅ |
| **H4** | `-k a01a` | S6 | **10**（改 1.1 后仍 10） | E1 | ✅ |
| **H5** | golden | S6 | **22 零重录** | E1 | ✅ |
| **H6** | `-k p059` | S6 | **63** | E1 | ✅ |
| **H7** | mypy 14 目录 | S6 | **167 files, 0 errors** | E1 | ✅ |
| **H8** | black | S6 | **350**（+1 新测试文件；以实测为准） | E1 | ✅ |
| **H9** | lint-imports | S6 | **3 kept / 0 broken** | E1 | ✅ |
| **H10** | `uv lock --check` | S6 | **exit 0** | E1 | ✅ |
| **H11** | `verify_p015` 手动 | S6 | B1-B5 全 PASS；B4 翻转日 i=4；G1 parity | E2 | ✅ |
| **H12** | C8 不修改清单零 diff | S6 | `_reference_impl`/`test_reference_diff`/V2/config/data_v3/factory/cli/golden JSON/`verify_p015` `git diff` 为空 | E1 | ✅ |

---

## 9. Step 8 一致性（I 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **I1** | DESIGN D1-D12 ↔ IMPL C1-C8 | 四文档落盘 | 每个 D 有 C 落点；无 D 悬空、无 C 越界 | E3 交叉表 | 通过（2026-12-04） |
| **I2** | DESIGN I1-I12 ↔ CHECKLIST C1-C12 | 四文档落盘 | 一一对应，判据可机械核验 | E3 | 通过（2026-12-04） |
| **I3** | DESIGN T-A01b-01..12 ↔ CHECKLIST D1-D12 | 四文档落盘 | 12 例逐项对应；红→绿预期一致 | E3 | 通过（2026-12-04） |
| **I4** | schema 1.1 键集三处一致 | DESIGN/IMPL/CHECKLIST | 12 键名称/顺序/值三处逐字一致 | E3 | 通过（2026-12-04） |
| **I5** | P-015 1.1 迁移三处一致 | DESIGN §3.5 / IMPL §4.2 / CHECKLIST A6/X3/X4 | `SPEC_VERSION`/`signal_lag`/B4 翻转日一致 | E3 | 通过（2026-12-04） |
| **I6** | 调用点计数一致 | RESEARCH C-A01b-10 / IMPL §4.6 / CHECKLIST | 20 处 / 11 文件 + test_data_v3_compatibility 零改动 | E3/E4 | 通过（2026-12-04） |
| **I7** | “kernel 不变”无矛盾 | DESIGN/IMPL/CHECKLIST | 三处均声明 `_rebalance_kernel`/`ref` 签名不变且 C8 不改 | E3/E4 | 通过（2026-12-04） |

---

## 10. 错误处理（J 组 10 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **J1** | `signal_lag` bool/float/负数拒绝 | C1 §4.1.3 | 三种输入均 `ValueError`，消息含当前值 | T-A01b-09；E1 | ✅ |
| **J2** | `np.integer` 接受并归一 | C1 §4.1.3（D-IMPL-1） | `np.int64(2)` 可用；`limitations.signal_lag` 为 Python `int`（`json.dumps` 可序列化） | T-A01b-09；E2 | ✅ |
| **J3** | 非法 `mask_policy` 拒绝 | C1 §4.1.3 | `"warn"` → `ValueError`，消息含合法值 | T-A01b-10；E1 | ✅ |
| **J4** | 缺 `buyable` + reject | C1 §4.1.4 | 首个再平衡日 `ValueError`，消息含 `buyable` + `allow_missing` | T-A01b-01；E2 | ✅ |
| **J5** | 缺 `sellable` + reject | C1 §4.1.4 | 同上，消息含 `sellable` | T-A01b-02；E2 | ✅ |
| **J6** | allow_missing warning 一次 | C1 §4.1.4 | 多日再平衡仅 1 条 warning；`policy` 如实记录 | T-A01b-03；E2 | ✅ |
| **J7** | `i-lag<0` 不调仓 | C1 §4.1.4 | 无异常；持仓/现金维持 | T-A01b-06；E2 | ✅ |
| **J8** | `top_n<=0` 早退 | C8 内核不变 | 持仓/现金原样返回 | 既有；E1 | ✅ |
| **J9** | `n_selected==0` 早退 | C8 内核不变 | 全 NaN/全负/过滤后空 → 原样返回 | 既有 + T-A01b-11；E1 | ✅ |
| **J10** | 空结果 `{}` | C1 早退 | 空 `_portfolio_value` 不出现 `limitations` | 既有；E1 | ✅ |

---

## 11. 性能（K 组 4 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **K1** | 5000 股再平衡 `<10ms` | C1 落码 | 既有性能测试通过；kernel 签名不变 | `test_numba_jit_performance`；E1 | ✅ |
| **K2** | lag 为整数减法、掩码 O(1) | C1 落码 | 无逐日矩阵复制/扫描；仅 dict 成员检查 | E3 读码 | ✅ |
| **K3** | warning 不逐日刷屏 | C1 落码 | 每引擎最多 1 条 | T-A01b-03；E2 | ✅ |
| **K4** | limitations 单次构造 | C1 落码 | 只在 `_generate_results` 构造一次 | E3 读码 | ✅ |

---

## 12. Step 10 ADD（L 组 5 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **L1** | 无伪进度 | Step 10 | 每条 ✅ 有证据出口；无“大概/应该” | E1-E5 审计 | ✅ |
| **L2** | 取证矩阵 E1-E5 | Step 10 | 100 项逐项绑证据等级；E5 不进入结论 | 取证矩阵 | ✅ |
| **L3** | RULE-2 统计 | Step 10 | 验收统计来自逐项勾选，非 pytest 总数 | 统计表 | ✅ |
| **L4** | X9 收口 | Step 10 | CI 3.11/3.12 四 job 全绿；`pyproject.toml` 零 diff | CI run | ✅（run 47377932247 回填） |
| **L5** | C8 零 diff / 无越界 | Step 10 | 不修改清单 `git diff` 为空；无 A-01b2 代码混入 | `git diff`；E1 | ✅ |

---

## 13. Step 9 红→绿记录（F5，2026-12-04 实测）

> Step 9 执行记录：先红后绿；红读数通过 `git stash push -- core/engine_v3_vector.py` 取证（避免「先改实现后跑测试」导致无红读数）。**Step 7 未预填。**

| 步骤 | 动作 | 红读数 | 转绿读数 |
|---|---|---|---|
| S0 | 基线 | — | collect **1711** / golden **22** / `-k a01a` **11**（含 p060a 子串命中 1） |
| S1 | 写 12 例 | **10 failed, 2 passed**（T05/T08 守卫例先行通过；失败项均为 `DataLoaderV3` 缺掩码触发旧默认不拒绝 / lag 未生效） | — |
| S2 | C1 配置 + lag + 掩码 | — | **11 passed + T12 failed**（T12 暴露 `_simulate` 仍用 `factor[i]`） |
| S3 | C1 limitations + C5 测试 | — | `-k a01a` **11 passed**（schema 1.1 / `lagged_close` / policy 断言） |
| S4 | C2 spec + C3 export | T12 failed（红） | **12 passed**（`SPEC_VERSION=1.1`、`src=i-lag`） |
| S5 | C6 调用点迁移 | — | 目标子集 **89 passed**（golden/a01a/a01b/cross_engine/engine_v3/integration/metrics/p2/numba） |
| S6 | C7 文档 + 全门禁 | — | 见 §13.1，全部命中 |

### 13.1 Step 9 门禁实测汇总（E1）

| 门禁 | 预期 | 实测 |
|---|---|---|
| collect | 1711 | **1711** ✅ |
| 全量 | 1710+1 | **1710 passed, 1 skipped**（174.46s） ✅ |
| `-k a01b` | 12 | **13 passed**（12 = 新文件；+1 = 既有 `test_p060a_a01b_rate_wins_above_floor` 子串命中，非新增） ✅ |
| `-k a01a` | 10 | **11 passed**（9 = A-01a 文件；+1 = 既有 `test_p060a_a01a_commission_floor_applies`；+1 = 新 T08 名称含 `a01a`） ✅ |
| golden | 22 零重录 | **22 passed**；`tests/golden/` 零 diff ✅ |
| `-k p059` | 63 | **63 passed** ✅ |
| mypy | 167·0 | **Success: no issues found in 167 source files** ✅ |
| black | 350 | 首检 **4 would reformat** → 格式化后 **350 unchanged** ✅ |
| lint-imports | 3 kept | **Contracts: 3 kept, 0 broken**（91 files / 188 deps） ✅ |
| uv lock | 0 | **exit 0**（Resolved 139 packages） ✅ |
| verify_p015 | 全 PASS | **28 项断言 0 失败 + 1 豁免**；B1-B5 重录后读数与升级前一致 ✅ |
| NUMBA_DISABLE_JIT reference-diff | 全通过 | **30 passed**（reference_diff + a01a + a01b） ✅ |

> **计数口径说明（RULE-2）**：`-k` 按 node id 子串匹配，既有 p060a 用例名含 `a01a`/`a01b` 会造成 +1/+2 命中；验收以「新增 12 例全绿 + 既有用例零失败」为准，不以 `-k` 总数反推。

---

## 14. Step 10 验收统计与取证矩阵（待填）

### 14.1 计划项数（Step 7 计划，不是验收读数）

| 组 | A | B | C | D | X | F | G | H | I | J | K | L | **合计** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 计划 | 8 | 7 | 12 | 12 | 10 | 7 | 6 | 12 | 7 | 10 | 4 | 5 | **100** |

### 14.2 验收统计（2026-12-04 实测，RULE-2 逐项核对）

> 来源：§14.3 取证矩阵逐项勾选汇总；**不从 pytest 总数推算**。

| 组 | 计划 | 通过 | 条件挂起 | 不通过 | 备注 |
|---|---|---|---|---|---|
| A 范围与变更面 | 8 | 8 | 0 | 0 | T04-T12 + 文档 grep |
| B 接口 | 7 | 7 | 0 | 0 | `inspect.signature` 实测 + git diff |
| C 不变式 | 12 | 12 | 0 | 0 | C9 以 hunk 行号精确取证 |
| D 测试 | 12 | 12 | 0 | 0 | T-A01b-01..12 红→绿 |
| X 兼容性 | 10 | 10 | 0 | 0 | X9：pyproject 零 diff + CI run 47377932247 全绿（2026-12-05 回填） |
| F 结果 schema | 7 | 7 | 0 | 0 | T07 断言 + E3 读码 + json.dumps 实测 |
| G 文档 | 6 | 6 | 0 | 0 | S6 已回写 |
| H 门禁 | 12 | 12 | 0 | 0 | §13.1 实测；H3/H4 带 `-k` 子串注记 |
| I Step 8 一致性 | 7 | 7 | 0 | 0 | Step 8 已关闭 |
| J 错误处理 | 10 | 10 | 0 | 0 | T01-T11 + 空结果读码 |
| K 性能 | 4 | 4 | 0 | 0 | numba 性能子集 + E3 |
| L ADD | 5 | 5 | 0 | 0 | L4：CI run 47377932247 四 job 全绿（2026-12-05 回填） |
| **合计** | **100** | **100** | **0** | **0** | 条件项已于提交后关闭 |

### 14.3 取证矩阵（2026-12-04，100 项逐项绑定）

> 证据等级：E1 可重放命令 / E2 运行时脚本 / E3 静态读码（绑工作区 diff）/ E4 盲区扫描；E5 不进入结论（本批 0 项使用 E5）。

**A 组（8 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| A1 | ✅ | E2 | T04（lag=1 用 `signal[i-1]`）+ T05（lag=0 同 bar）12 例全绿 |
| A2 | ✅ | E2 | T06：lag=2 时日 1 持仓/现金与前日逐值相等 |
| A3 | ✅ | E2 | T01/T02：缺掩码 `ValueError` 含缺失键 + `allow_missing` 提示 |
| A4 | ✅ | E2 | T03：全 True + warning 恰 1 条 + `policy=="allow_missing"`；T11 部分掩码 |
| A5 | ✅ | E2 | T07：`schema_version=="1.1"`、恰 12 键、含 `signal_lag`/`masks_applied.policy` |
| A6 | ✅ | E2 | T12 镜像 + `_spec.py:23` `SPEC_VERSION="1.1"` + meta 读写 `signal_lag` |
| A7 | ✅ | E3+E1 | `export_case.py:43-44` 掩码入参、`:52` 透传 `signal_lag`；B1-B5 重录成功 |
| A8 | ✅ | E3 | CHANGELOG Changed 段 + PROGRESS §3.132 含 lag=1/mask reject/schema 1.1/P-015 1.1 四项 |

**B 组（7 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| B1 | ✅ | E1 | `(self, config: Optional[dict] = None)` 实测 |
| B2 | ✅ | E1 | `(self, date_idx: int, top_n: int) -> None` 实测 |
| B3 | ✅ | E1 | `(self) -> dict[str, Any]` 实测 |
| B4 | ✅ | E1 | 9 参数序 `(positions, cash, last_portfolio_value, signal, prices, buyable_mask, sellable_mask, top_n, cost_rate)` 实测 |
| B5 | ✅ | E1 | ref 9 参数与内核同构 + 返回 `tuple[ndarray, float]` 实测 |
| B6 | ✅ | E1 | `_spec.select_top(signal_row, top_n) -> ndarray` 实测 |
| B7 | ✅ | E1+E4 | `pyproject.toml` 零 diff；新公开面仅 `signal_lag`/`mask_policy` 两 cfg 键 + `signal_lag`/`masks_applied.policy` 结果字段 |

**C 组（12 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| C1 | ✅ | E2 | T04/T05 两分支索引正确 |
| C2 | ✅ | E2 | T06：`positions[i]==positions[i-1]`、`cash[i]==cash[i-1]` |
| C3 | ✅ | E2 | T01（双缺）/T02（缺 sellable）均 `ValueError` |
| C4 | ✅ | E2 | T03 `caplog` 计数 == 1 |
| C5 | ✅ | E2 | T07/T11：`masks_applied` 恒 3 键 `{buyable, sellable, policy}` |
| C6 | ✅ | E2 | T07：`set(limitations) == LIMITATION_KEYS`（12 键精确） |
| C7 | ✅ | E2 | T07（lag=1→`lagged_close`）+ T08（lag=0→`same_close`） |
| C8 | ✅ | E1 | `metrics_single_source` 子集通过；`metrics_method` 6 键断言 |
| C9 | ✅ | E1 | `git diff -U0` 全部 hunk 位于新行 44-50/86-87/92/261-270/308-325/457-491/538-541/548；`_rebalance_kernel`（新行 104-212）与 `_metrics_kernel`（213-251）零 hunk；`ref_rebalance_kernel` 文件零 diff |
| C10 | ✅ | E1 | golden 22 passed 且 `tests/golden/` 零 diff；cross_engine 子集通过 |
| C11 | ✅ | E2 | verify_p015 全 case G1.qty/cash/pv PASS（B4 max\|Δ\|=5.821e-11）；T12 断言 i=4 翻转 |
| C12 | ✅ | E2 | T08：lag=0 + allow_missing 与 A-01a 逐值一致 + `signal_timing=="same_close"` |

**D 组（12 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| D1 | ✅ | E1 | T01 绿（红读数：静默运行） |
| D2 | ✅ | E1 | T02 绿 |
| D3 | ✅ | E1 | T03 绿（红读数：schema 1.0/2 键） |
| D4 | ✅ | E1 | T04 绿（红读数：日 1 选 index 0） |
| D5 | ✅ | E1 | T05 绿（S1 守卫例先行通过，符合 DoD「S1 绿」） |
| D6 | ✅ | E1 | T06 绿 |
| D7 | ✅ | E1 | T07 绿 |
| D8 | ✅ | E1 | T08 绿（S1 守卫例，符合 DoD「S1 绿」） |
| D9 | ✅ | E1 | T09 绿：`-1`/`True`/`1.5` 拒绝；`np.int64(2)` 接受 |
| D10 | ✅ | E1 | T10 绿 |
| D11 | ✅ | E1 | T11 绿：`{T,F,"allow_missing"}` + 只剩索引 1 不补位 |
| D12 | ✅ | E1 | T12 绿（红读数：spec i=3 即翻转） |

**X 组（10 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| X1 | ✅ | E1 | `-k golden` 22 passed；`git diff --name-only` 无 `tests/golden/` |
| X2 | ✅ | E1 | cross_engine 5 例通过（S5 子集 89 passed 含 cross_engine） |
| X3 | ✅ | E2 | verify §2 B1/B2/B3/B5 G1 读数与升级前逐条一致（B1 全零 / B2·B3 1.7e-10 级 / B5 全零） |
| X4 | ✅ | E2 | B4 翻转日 i=4（T12）；verify G1.qty/cash/pv PASS；报告已重生成 |
| X5 | ✅ | E1 | 全量 1710 含 `test_reference_diff.py` 全绿（JIT 路径） |
| X6 | ✅ | E1 | `NUMBA_DISABLE_JIT=1` 下 reference_diff + a01a + a01b **30 passed** |
| X7 | ✅ | E1 | `test_metrics_single_source` 精确键集断言通过 |
| X8 | ✅ | E4 | 全仓 grep：`LIMITATION_KEYS` 严格键集仅存在于 a01a（已升 1.1）与 a01b 两文件；其余消费者只读子集/无表外断言 |
| X9 | ✅ | E1+E4 | `pyproject.toml` 零 diff；CI run **47377932247** test(3.11)/test(3.12)/lock-check/arch-check 四 job 全绿（2026-12-05 回填，L4 同源） |
| X10 | ✅ | E2 | 伪造 1.0 meta → `ValueError: spec_version 不匹配: 1.0 != 1.1`；现行 B1 meta `1.1/signal_lag=1` 可载入；B1-B5 已重录 1.1 |

**F 组（7 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| F1 | ✅ | E2 | T07：12 键精确等于 DESIGN §3.4 |
| F2 | ✅ | E2 | T07：`"1.1"`/`same_close`/`lagged_close`/`1`/`flat_rate`/False/False |
| F3 | ✅ | E2 | T07/T11：`policy` 等于配置值；buyable/sellable 为 bool |
| F4 | ✅ | E2 | T07/T08 两分支；字段由 `self._signal_lag` 派生（engine `:548` 三元式），非配置直写 |
| F5 | ✅ | E3+E2 | `_generate_results` 仅 str/int/bool/dict 字面量构造；E2 `json.dumps(lim)` 成功 |
| F6 | ✅ | E3 | engine `:517-518`：`_portfolio_value` 为 None/空 → `return {}`（不含 limitations） |
| F7 | ✅ | E3 | `V3_LIMITATION_SCHEMA_VERSION = "1.1"` 模块常量单一真相源 |

**G 组（6 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| G1 | ✅ | E3 | BACKTEST_CALIBER_MAPPING §2.1 信号/成交时点两行 + 掩码行 + A-01b1 变更注（§3 差异表同步） |
| G2 | ✅ | E3 | APPENDIX 头部 A-01b1 重录注（spec 1.1/lag=1/B4 i=4/28 断言 PASS） |
| G3 | ✅ | E3 | CHANGELOG `### Changed` 段（lag=1/mask reject/schema 1.1/P-015 1.1） |
| G4 | ✅ | E3 | PROGRESS §3.128-§3.132 五节 |
| G5 | ✅ | E3 | engine 模块 docstring「时点与掩码 (A-01b1)」段 + 类 Example 补掩码/逃生口 |
| G6 | ✅ | E4 | 全仓 `*.md` grep：活文档（CALIBER_MAPPING/CHANGELOG/PROGRESS/engine docstring/A-01b 四文档）无「信号与执行同一 bar」描述；CALIBER_MAPPING L18 讲成交价口径（`execution_timing="same_close"` 语义不变，DESIGN_a_01b §220 澄清）；A-01a 历史档案有「自动 lag 拆 A-01b」前瞻注记 |

**H 组（12 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| H1 | ✅ | E1 | collect **1711** |
| H2 | ✅ | E1 | **1710 passed, 1 skipped**（176.51s，格式化后复跑） |
| H3 | ✅ | E1 | 12 新例全绿；`-k a01b` 实测 13 = 12 + 既有 `test_p060a_a01b_rate_wins_above_floor` 子串命中 |
| H4 | ✅ | E1 | a01a 9 例全绿；`-k a01a` 实测 11 = 9 + p060a 子串 1 + 新 T08 名称含 `a01a` 1 |
| H5 | ✅ | E1 | golden 22 passed 零重录 |
| H6 | ✅ | E1 | `-k p059` 63 passed |
| H7 | ✅ | E1 | mypy **167 files, 0 errors** |
| H8 | ✅ | E1 | 首检 4 would reformat → 格式化后 **350 unchanged** |
| H9 | ✅ | E1 | lint-imports **3 kept, 0 broken**（91 files / 188 deps） |
| H10 | ✅ | E1 | `uv lock --check` **exit 0** |
| H11 | ✅ | E2 | verify_p015 **28 断言 0 失败 + 1 豁免**；B4 G1 全 PASS |
| H12 | ✅ | E1 | `git diff --stat` 对 `_reference_impl`/`test_reference_diff`/`engine_v2`/`config`/`data_v3`/`factory`/`cli`/`golden`/`verify_p015` 空输出 |

**I 组（7 项）**：Step 8 已逐项通过（2026-12-04，见 §15），维持判定。

**J 组（10 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| J1 | ✅ | E1 | T09：bool/float/负数均 `ValueError` |
| J2 | ✅ | E2 | `np.int64(1)` 接受；`limitations.signal_lag` 类型 `int`；`json.dumps` 成功（取证脚本实测） |
| J3 | ✅ | E1 | T10 |
| J4 | ✅ | E2 | T01 |
| J5 | ✅ | E2 | T02 |
| J6 | ✅ | E2 | T03 |
| J7 | ✅ | E2 | T06 |
| J8 | ✅ | E1 | 既有 `test_a01a T07`（`top_n<=0` 原样返回）通过 |
| J9 | ✅ | E1 | 既有 `test_reference_diff.py::test_rebalance_kernel_all_nan_signal`（:154）+ T11 过滤后空 |
| J10 | ✅ | E3 | 同 F6（`:517-518` 空早退 `{}`） |

**K 组（4 项）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| K1 | ✅ | E1 | numba 子集通过（rebalance <10ms / metrics <5ms / 500×500 <10s） |
| K2 | ✅ | E3 | `signal_idx = date_idx - self._signal_lag` 标量减法；缺失掩码为 2 键 dict 成员检查；掩码取单行 `mask_data[k][date_idx]` |
| K3 | ✅ | E2 | T03：`_mask_warning_emitted` 门闩，多日仅 1 条 |
| K4 | ✅ | E3 | limitations 仅 `_generate_results` 内构造一次 |

**L 组（5 项，ADD）**

| ID | 判定 | 等级 | 证据读数 |
|---|---|---|---|
| L1 | ✅ | E1-E4 | 本矩阵 98 ✅ 均绑定上表读数；无 E5；无「大概/应该」表述 |
| L2 | ✅ | E1-E4 | 100 项逐项绑定（本节）；E5 0 项 |
| L3 | ✅ | E1-E4 | §14.2 统计由本矩阵逐项汇总，非 pytest 推算 |
| L4 | ✅ | E1 | CI run **47377932247** 四 job 全绿（arch-check 52s / test 3.11 5m51s / lock-check 8s / test 3.12 6m41s）；`pyproject.toml` 零 diff |
| L5 | ✅ | E1+E4 | C8 清单零 diff（H12）；engine grep `cash_guard` 仅 limitations 声明（`V3_CASH_GUARD=False`）、`round_lot`/`lot_size`/`allow_missing_masks` 零命中——无 A-01b2 语义混入 |

### 14.4 ADD Iron Law（2026-12-04 勾选）

- [x] 每条 ✅ 有证据（§14.3 逐项绑定读数）
- [x] 无 E5 支撑的结论（本批 0 项 E5）
- [x] 统计来自逐项核对（§14.2 ← §14.3，RULE-2）
- [x] C8 零 diff（H12：9 路径 `git diff --stat` 空输出 + C9 hunk 行号取证）
- [x] CI 四 job 全绿（**run 47377932247**：test 3.11 / test 3.12 / lock-check / arch-check，提交 `a798c71` 触发，2026-12-05 回填）

### 14.5 验收决定（2026-12-04 初判；2026-12-05 CI 回绿后关闭）

**通过（100 / 0 / 0），批次关闭**。

- 2026-12-04 初判「有条件通过 98/0/2」：条件挂起 2 项（X9、L4）均仅剩同一条件——提交后 CI 四 job 全绿，代码/依赖面证据（`pyproject.toml` 零 diff）已闭环。
- 提交 `a798c71` 推送后 CI run **47377932247** 四 job 全绿（test 3.11 / test 3.12 / lock-check / arch-check，2026-12-05 实测），条件闭环 → **通过**。
- 遗留登记：A-01b2（cash_guard / round_lot / cost_model 成分 + `limitations` 升 1.2）不在本批；`NUMBA_DISABLE_JIT` reference-diff 已实测 30 passed。

---

## 15. Step 8 一致性复审记录（2026-12-04，独立 agent）

> **复审人**：独立 reviewer（未参与 Step 1-7；RULE-5 异构；输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 0 P2 / 4 P3**；I1-I7 全部通过：映射链闭合、数值三处一致、无范围越界。**可进 Step 9**。
> **附带核对**：S1 文档清单五份一一对应（G1-G5 ↔ C7 ↔ DESIGN §9.3；G4 经 PROGRESS §3.129-131 实证）；S2 门禁预期 H1-H10 逐值一致（1711=1699+12 等）。

### 15.1 判定汇总（I1-I7）

| 项 | 判定 | 要点 |
|---|---|---|
| I1 D↔C | 通过 | D2/D3/D5-D8→C1 §4.1.3-§4.1.5；D4→§4.1.5；D9/D12→C8+§1 不做；D10→C2；D11→C6/C3/C5。无 D 悬空、无 cash/lot/cost 越界 |
| I2 I↔C | 通过 | I1-I12 ↔ C1-C12 同序一一对应；“warning 恰一次”↔C4“仅 1 条”同义可机械核验 |
| I3 T↔D | 通过 | 12 例逐项对应；T05/T08 守卫绿一致；T03/T07/T11 归 S3、T12 归 S4 与 IMPL §11 一致 |
| I4 键集三处一致 | 通过 | 12 键名/顺序 DESIGN §3.4 ↔ IMPL §4.1.5 逐字同序；值与 masks_applied 3 键三处一致 |
| I5 P-015 三处一致 | 通过 | SPEC_VERSION 1.1、signal_lag=1、B4 翻转日 i=4、旧 1.0 目录拒绝四处三文档一致 |
| I6 调用点计数 | 通过 | 20 处/11 文件口径三处一致；IMPL §4.6 已含 Step 6 修正；CHECKLIST I6 按修正后口径，无残留 |
| I7 kernel 不变无矛盾 | 通过 | DESIGN D9/I9、IMPL C8/§5/§6、CHECKLIST B4/B5/C9/H12/X5/X6 均声明 9 参签名不变+零改动 |

### 15.2 发现与处置（均 P3，已回写）

| 级别 | 发现 | 处置 |
|---|---|---|
| F-1（P3） | IMPL §11 S2 行含 T03/T11——其 schema/policy 断言依赖 S3（12 键）才能转绿 | **已回写**：S2 改“T01/02/04/05/06/09/10 绿；T03/T11 留待 S3 转绿” |
| F-2（P3） | DESIGN §6 I10 证据列误引 T-A01b-10（实为非法 mask_policy 用例）、I11 误引 T-A01b-11（实为 T12） | **已回写**：I10 改“E1”、I11 改“T-A01b-12”，均注明勘误 |
| F-3（P3） | DESIGN §8.1 T09 未含 `np.int64(2)` 正断言；§8.2 test_a01a 行未含 T03 与 `_run_engine` helper（Step 6 补录未同步到 DESIGN） | **已回写**：§8.1/§8.2（含 §3.6 行）同步 T03/helper/np.integer |
| F-4（P3） | “20 处补全 True 掩码”总述（DESIGN D11、IMPL §1.6）与明细口径有措辞差（5 处纯 loader 零改动、test_a01a 走 allow_missing） | **已回写**：两处总述加限定语 |

### 15.3 复审边界（诚实声明）

- 本次复审为 E3 静态交叉核对：未修改代码、未跑 pytest/golden/verify_p015/export_case（文档回写由主审执行）。
- 未重新 grep 调用点（沿用 RESEARCH C-A01b-10 与 Step 4 复审独立计数）；未重新解析 RESEARCH S1-S9 外部来源。
- 所有红→绿与门禁读数为静态推演，以 Step 9 实测为准。

---

## 16. 后续行动

1. **Step 8**：独立/主审一致性复审（I1-I7），回写本节。
2. **Step 9**：按 §13 S0-S6 先红后绿；填 §13/§13.1。
3. **Step 10**：逐项勾选 100 项；填 §14.2/§14.3/§14.5；CI 收口。
4. **A-01b2**：现金守卫 + 整手 + 成本成分，另立 DESIGN/IMPL/CHECKLIST；本批不改 `cash_guard`/`lot_rounding`/`cost_model` 值。

---

## 17. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 7 CHECKLIST 初稿：100 项（A8/B7/C12/D12/X10/F7/G6/H12/I7/J10/K4/L5）；DoR/DoD/证据出口；Step 8/9/10 预留区；未写代码、未预填通过 |
