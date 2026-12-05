# CHECKLIST — A-01b2 V3 账务与成本边界（cash_guard / lot_size / cost_model / limitations 1.2）

> **批次**：A-01b2（A-01b 第二个子批；A-01b1 已于 `a798c71` 关闭）
> **日期**：2026-12-05
> **状态**：**批次关闭（2026-12-05）**——111 项全部通过（§14.2）；CI run **47487497896** 四 job 全绿闭合 X9/L4；提交 `46be0c1` + 异构代码审查 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3 测试补强建议，留后续）。
> **依据**：[DESIGN_a_01b2](DESIGN_a_01b2_v3_cash_lot_cost.md)（v1.1，§16 Step 4 复审）/ [IMPL_a_01b2](IMPL_a_01b2_v3_cash_lot_cost.md)（v1.1，§14 Step 6 复审）/ [RESEARCH_a_01b2](RESEARCH_a_01b2_v3_cash_lot_cost.md)（v1.1，§13 Step 2 复审）
> **统计口径**：RULE-2——Step 10 的验收统计只能来自本文件逐项核对，不得从 pytest 总数推算。
> **计划项数**：**111 项**（A8 / B8 / C14 / D16 / X11 / F7 / G6 / H14 / I7 / J11 / K4 / L5）；Step 10 以逐项勾选为准。

---

## 0. 判据约定

- **DoR（Definition of Ready）**：该项可开始验收的前提（代码/测试/命令/文档已存在）。
- **DoD（Definition of Done）**：该项通过的**可机械核验**条件（命令、退出码、计数、键集、行号、逐值相等）。
- **状态词**：`待Step9` / `待Step10`；**Step 7 不预填“通过”**。
- **证据等级**：E1 可重放命令 / E2 运行时脚本（场景自选）/ E3 静态读码（绑 commit 或工作区 diff）/ E4 盲区扫描或 grep；E5 推测不进入结论。
- **不预填原则**：所有“实测”列在 Step 9/10 之前保持空或写“待Step”；禁止无证据的通过标记。
- **基线**：代码 `a798c71`（工作树仅 A-01b2 三份 docs + PROGRESS）；A-01b1 门禁读数 collect 1711 / 全量 1710+1 / golden 22 / `-k a01a` 11 / `-k a01b` 13 / p059 63 / mypy 167·0 / black 350 / lint-imports 3 / uv lock 0 / NUMBA reference-diff 30 / verify_p015 28+1。
- **计数口径**：`-k` 按 node id 子串匹配——`-k a01b` 同时命中 A-01b1 与 A-01b2；本批验收以 `-k a01b2` **16** 为准，`-k a01b` 的 29 只作参考读数。
- **本批不做（冻结边界）**：`execution_price="open"`（U-A01b2-11 挂起）、融资成本/强平、`value_buffer`、`sellable_mask=False` 清零语义、V2/config/CLI 改动、golden 重录、默认值翻转、组合级佣金下限、整手作用于卖出。

---

## 1. 范围与变更面（A 组 8 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **A1** | `cash_guard` 配置（默认 False，只缩买入） | C1 §4.1.3 落码 | 默认 False；True 时常规场景 `cash >= 0`；卖出量不因守卫改变；`limitations.cash_guard` 为运行时值 | T-A01b2-01/02/03/13；E2 | ✅ |
| **A2** | `lot_rounding` 配置（默认 False） | C1 §4.1.3 落码 | 默认 False；True 时多头目标与买入增量为 `lot_size` 倍数；False 时连续股数 | T-A01b2-04/05；E2 | ✅ |
| **A3** | `lot_size` 配置（默认 100） | C1 §4.1.3 落码 | 默认 `100`；`50` 可生效；`0/-1/True/1.5` → `ValueError`；`np.int64(100)` 接受并归一为 `int` | T-A01b2-06；E1 | ✅ |
| **A4** | `cost_model` 默认 `"flat_rate"` + `"components"` opt-in | C1 §4.1.3/§4.1.4 落码 | 默认 flat；components 时按五字段逐股票计费；非法值 → `ValueError` | T-A01b2-07/08/09/15；E2 | ✅ |
| **A5** | `cost_components` 五字段默认值 | C1 §4.1.3 落码 | `commission_rate=0.0003` / `commission_min=5.0` / `stamp_tax_rate=0.0005` / `transfer_fee_rate=0.00001` / `slippage_pct=0.001`；部分覆盖时其余取默认 | T-A01b2-12/15；E3+E2 | ✅ |
| **A6** | `limitations` schema 1.2 + 14 键 | C1 §4.1.2/§4.1.8 落码 | `schema_version=="1.2"`；`set(limitations)` 精确 14 键；新增 `lot_size`/`cost_components` | T-A01b2-11；E2 | ✅ |
| **A7** | P-015 规格升 1.2 + 9 字段 + fail-fast + export 透传 | C3/C4 落码 | `SPEC_VERSION=="1.2"`；`CaseSpec` 9 新字段带默认；启用新语义 → `NotImplementedError`；`meta.json` 含 9 键；`export_case` 透传 5 配置 | T-A01b2-14；E3+E1 | ✅ |
| **A8** | 行为变更登记 | C7 文档 | CHANGELOG/PROGRESS 含 6 条：schema 1.2、三项运行时值、守卫、整手、成分成本、P-015 1.2 | E3/E4 | ✅ |

---

## 2. 接口（B 组 8 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **B1** | `VectorBacktestEngine.__init__` 签名不变 | C1 §4.1.3 落码 | `(self, config: Optional[dict] = None)`；无新增位置参数 | `inspect.signature`；E1 | ✅ |
| **B2** | `_trade_cost` 新签名 | C1 §4.1.4 落码 | `(trade_positions, prices, cost_model_code, cost_rate, commission_rate, commission_min, stamp_tax_rate, transfer_fee_rate, slippage_pct) -> float` | `inspect.signature`；E1 | ✅ |
| **B3** | `_rebalance_kernel` 18 参数且前 9 保持原序 | C1 §4.1.5 落码 | 前 9 为 `positions, cash, last_portfolio_value, signal, prices, buyable_mask, sellable_mask, top_n, cost_rate`；后 9 为 guard/lot/model/五费率；无默认参数 | `inspect.signature`；E1 | ✅ |
| **B4** | `_rebalance_vectorized` 签名不变 | C1 §4.1.7 落码 | `(self, date_idx: int, top_n: int) -> None` | `inspect.signature`；E1 | ✅ |
| **B5** | `_generate_results` 签名不变 | C1 §4.1.8 落码 | `(self) -> dict[str, Any]`；仅结果键变化 | `inspect.signature`；E1 | ✅ |
| **B6** | `ref_rebalance_kernel` 18 参数同构 | C2 §4.2.2 落码 | 参数序与内核逐参一致；返回 `tuple[ndarray, float]`；不 import 被测实现 | `inspect.signature` + grep；E1/E3 | ✅ |
| **B7** | `CaseSpec` 9 新字段与默认值 | C3 §4.3.1 落码 | `cash_guard=False` / `lot_rounding=False` / `lot_size=100` / `cost_model="flat_rate"` / 五费率默认；`frozen=True` 保持 | `dataclasses.fields`；E2 | ✅ |
| **B8** | 无新增公开 API / 依赖 | C1-C4 | 除 5 个 cfg 键 + `lot_size`/`cost_components` 结果字段 + `CaseSpec` 9 字段外无新公开面；`pyproject.toml` 零 diff | `git diff` + grep；E1/E4 | ✅ |

---

## 3. 不变式（C 组 14 项，对应 DESIGN I1-I14）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **C1** | I1 `new_cash >= 0` | C1 §4.1.6b 落码 | `cash_guard=True` 时常规场景所有再平衡日 `cash >= 0`（含成本） | T-A01b2-01/03/13；E2 | ✅ |
| **C2** | I2 只缩买入 | C1 §4.1.6b 落码 | 同信号下卖出量/清仓量与 `guard=False` 逐值一致；仅买入被缩放 | T-A01b2-02；E2 | ✅ |
| **C3** | I3 买入增量 lot 倍数 | C1 §4.1.6b + C2 §4.2.2 | 守卫 + 整手同开时买入增量 `% lot_size == 0` | T-A01b2-13；E2 | ✅ |
| **C4** | I4 多头目标 floor 到 lot | C1 §4.1.6a 落码 | `lot_rounding=True` → 多头目标 `% lot_size == 0` 且为向下取整 | T-A01b2-04；E2 | ✅ |
| **C5** | I5 默认连续股数 | C1 短路 | `lot_rounding=False` → 同数据与 A-01b1 逐值一致（非整手） | T-A01b2-05/10；E2 | ✅ |
| **C6** | I6 成分成本规则 | C1 §4.1.4 落码 | 佣金含每笔下限；印花税仅卖出；过户费/滑点双边 | T-A01b2-07/08/09；E2 | ✅ |
| **C7** | I7 flat 逐位一致 | C1 §4.1.4 flat 分支 | 默认配置成本与 `abs(delta)×price×cost_rate` 逐值一致 | T-A01b2-10；E1 | ✅ |
| **C8** | I8 schema 1.2/14 键 | C1 §4.1.8 落码 | 非空结果 `schema_version=="1.2"` 且 `set(limitations)` 恰 14 键 | T-A01b2-11；E2 | ✅ |
| **C9** | I9 运行时值 | C1 实例字段 | 三项 + `lot_size` 反映配置而非模块常量 | T-A01b2-12；E2 | ✅ |
| **C10** | I10 golden/cross 零变化 | 默认关闭 + flat 同序 | golden 22 零重录；cross-engine 5 例数值不变 | E1 | ✅ |
| **C11** | I11 P-015 零变化 | C3 默认字段 | 重导出后 B1-B5 读数与升级前逐条一致 | T-A01b2-14 + `verify_p015`；E2 | ✅ |
| **C12** | I12 内核/ref 逐值一致 | C2 逐字镜像 | 4 种配置（flat / guard / lot / components）下内核与 ref 逐值相等 | T-A01b2-16；E1 | ✅ |
| **C13** | I13 `metrics_method` 不变 | C1 不动 metrics | 6 键/值不变 | 既有 `test_metrics_single_source`；E1 | ✅ |
| **C14** | I14 非法配置 fail-fast | C1 §4.1.3 校验 | 非法值均 `ValueError`；默认配置不触发任何新异常 | T-A01b2-06/15；E1 | ✅ |

---

## 4. 测试（D 组 16 项）

| ID | 用例 | DoR | DoD（红→绿） | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **D1** | T-A01b2-01 守卫阻止首日负现金 | C5 落码 | S1 红：`cash≈−10k`；S2b 绿：所有日 `cash >= 0`，且 `guard=False` 同日为负 | pytest T01；E1 | ✅ |
| **D2** | T-A01b2-02 只缩买入不缩卖出 | C5 落码 | S1 红：买入未缩；S2b 绿：A 清仓量与 guard=False 相同，B/C 买入被缩 | pytest T02；E1 | ✅ |
| **D3** | T-A01b2-03 价格下跌补仓守卫 | C5 落码 | S1 红：`cash≈−1.001M`；S2b 绿：`cash >= 0` | pytest T03；E1 | ✅ |
| **D4** | T-A01b2-04 多头目标 floor | C5 落码 | S1 红：`81,037.28`；S2b 绿：`81,000` 且 `%100==0` | pytest T04；E1 | ✅ |
| **D5** | T-A01b2-05 默认不整手 | C5 落码 | S1 绿（守卫例）：持仓非 100 倍数；`limitations.lot_rounding is False` | pytest T05；E1 | ✅ |
| **D6** | T-A01b2-06 `lot_size` 校验 | C5 落码 | S1 红：现无校验；S2a 绿：`0/-1/True/1.5` → `ValueError`；`np.int64(100)` 接受 | pytest T06；E1 | ✅ |
| **D7** | T-A01b2-07 佣金下限 | C5 落码 | S1 红：flat 1.0；S2a 绿：金额 1,000 佣金 5.0 | pytest T07；E1 | ✅ |
| **D8** | T-A01b2-08 印花税仅卖出 | C5 落码 | S1 红：买卖同价；S2a 绿：卖比买多 `amount×0.0005` | pytest T08；E1 | ✅ |
| **D9** | T-A01b2-09 过户费/滑点双边 | C5 落码 | S1 红：无该项；S2a 绿：买卖均含 `amount×0.00001` 与 `amount×0.001` | pytest T09；E1 | ✅ |
| **D10** | T-A01b2-10 flat 逐位不变 | C5 落码 | S1 绿（守卫例）；S2 后仍绿：`final_value` 与 `tests/golden/G5.json` 一致 | pytest T10；E1 | ✅ |
| **D11** | T-A01b2-11 schema 1.2 | C5 落码 | S1 红：1.1/12 键；S3 绿：14 键 + 默认值断言 | pytest T11；E1 | ✅ |
| **D12** | T-A01b2-12 运行时值 | C5 落码 | S1 红：模块常量；S3 绿：四项反映配置，`cost_components.mode=="components"` 含 5 费率 | pytest T12；E1 | ✅ |
| **D13** | T-A01b2-13 守卫 + 整手 | C5 落码 | S1 红；S2b 绿：`cash >= 0` 且买入增量 `%lot==0` | pytest T13；E1 | ✅ |
| **D14** | T-A01b2-14 spec 1.2/默认/拒绝 | C5 落码 | S1 红：spec 1.1 无字段；S5 绿：`SPEC_VERSION=="1.2"`、B1-B5 与 engine 逐值、`lot_rounding=True` → `NotImplementedError` | pytest T14；E1 | ✅ |
| **D15** | T-A01b2-15 非法成本配置 | C5 落码 | S1 红：无校验；S2a 绿：`cost_model="flat"`/未知键/负值/NaN → `ValueError` | pytest T15；E1 | ✅ |
| **D16** | T-A01b2-16 内核 = ref | C5 落码 | S1 红：ref 仍 9 参数；S4 绿：4 配置逐值一致 | pytest T16；E1 | ✅ |

---

## 5. 兼容性（X 组 11 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **X1** | golden G4/G5 零重录 | C1 默认关闭 + flat 同序 | `-k golden` = 22；`tests/golden/` 零 diff | E1 | ✅ |
| **X2** | cross-engine 5 例零变化 | 默认关闭 | `test_cross_engine_equivalence.py` 全绿；数值零变化 | E1 | ✅ |
| **X3** | P-015 B1-B5 数值零变化 | C3 默认字段 | 重导出后 B1-B5 与升级前逐值一致 | E2 手动；E1 | ✅ |
| **X4** | P-015 旧 1.1/1.0 case dir 拒绝 | C3 `spec_version` 强校验 | 旧 meta → `ValueError: spec_version 不匹配`；B1-B5 已重录 1.2 | E2 | ✅ |
| **X5** | reference-diff JIT 路径 | C2/C6 迁移 | `test_reference_diff.py` 全绿 | E1 | ✅ |
| **X6** | reference-diff 无 JIT 路径 | C2/C6 迁移 | `NUMBA_DISABLE_JIT=1` 下 **30 passed** | E1 | ✅ |
| **X7** | `metrics_method` 6 键不变 | C1 不改 | 既有精确键集断言通过 | E1 | ✅ |
| **X8** | 结果消费者兼容 | C1/C6 additive | a01a/a01b 升 1.2 后全绿；其他消费者仅读子集；无表外严格键集 | E3/E4 | ✅ |
| **X9** | 无新增依赖 / Python 兼容 | C1-C4 | `git diff pyproject.toml` 为空 ✅；CI run 47487497896 `test (3.11)`+`test (3.12)` 全绿（2026-12-05） | E1 | ✅ |
| **X10** | a01a/a01b 精确键集升 1.2 | C6 迁移 | 两文件 `LIMITATION_KEYS` 均 14 键；T04/T05/T07（a01a）与 T07/T08（a01b）值断言升 1.2 | E3 + pytest；E1 | ✅ |
| **X11** | 12 调用点全量迁移 | C6 迁移 | 内核 7 处（engine L500 / a01a L56·L214 / numba L82·L135·L143 / ref_diff L112 helper）+ ref 5 处（a01a L73 / ref_diff L128·L149·L167·L188 经 helper）全部 18 参数；`rg` 无残留 9 参调用 | E4 grep + E1 | ✅ |

---

## 6. 结果 schema（F 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **F1** | 14 键精确键集 | C1 §4.1.8 | 与 DESIGN §3.6 完全一致，无多/少键 | T-A01b2-11；E2 | ✅ |
| **F2** | 默认字段值正确 | C1 §4.1.8 | `"1.2"` / `flat_rate` / `False` / `False` / `100` / `{"mode":"flat_rate","rate":<cost_rate>}` | T-A01b2-11；E2 | ✅ |
| **F3** | flat 下 `cost_components` 恰 2 键 | C1 §4.1.8 | 仅 `mode` + `rate`；`rate` 等于 `cost_rate` | T-A01b2-11；E2 | ✅ |
| **F4** | components 下 `cost_components` 6 键 | C1 §4.1.8 | `mode` + 五费率，值为归一后 float | T-A01b2-12；E2 | ✅ |
| **F5** | 三项为运行时值 | C1 实例字段 | `cash_guard`/`lot_rounding`/`cost_model` 随配置变化，不由模块常量直写 | T-A01b2-12；E2 | ✅ |
| **F6** | 均 JSON 基础类型 + 空结果 `{}` | C1 | 仅 str/int/bool/float/list/dict；`_portfolio_value` 为空时返回 `{}` 不含 limitations | E3 读码 + `json.dumps`；E2 | ✅ |
| **F7** | schema 版本单一真相源 | C1 §4.1.2 | `V3_LIMITATION_SCHEMA_VERSION = "1.2"` 为唯一字面量来源 | E3 读码 | ✅ |

---

## 7. 文档（G 组 6 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **G1** | `BACKTEST_CALIBER_MAPPING` 更新 | C7 | §2.1 整手/费用行改为“可配置，默认关闭/flat”；含 A-01b2 变更注 + DESIGN §3.5 三条 V2 结构差异声明 | E3/E4 | ✅ |
| **G2** | `APPENDIX_p015_external_calibration` 更新 | C7 | `spec_version=1.2` 重录注；B1-B5 读数不变 | E3 | ✅ |
| **G3** | CHANGELOG 行为变更 | C7 | Added：5 配置键 + schema 1.2 + P-015 1.2；Changed：三项由常量改运行时值 | E3 | ✅ |
| **G4** | PROGRESS 台账 | C7 | §3.136-3.138 + Step 9/10 后续条目 | E3 | ✅ |
| **G5** | engine docstring | C1 §4.1.1 | “账务与成本 (A-01b2)”段存在，且与 DESIGN §3 不矛盾 | E3 | ✅ |
| **G6** | 活文档无口径矛盾 | C7 | grep 不再称 V3“无整手/无现金约束为固定限制”且无 1.1/12 键残留描述；历史文档有注记 | E4 | ✅ |

---

## 8. 门禁（H 组 14 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **H1** | pytest collect | S7 | **1748**（1711 + 37 收集项；16 个测试函数含 T06/T14/T15/T16 参数化；以 `--collect-only -q` 实测为准） | E1 | ✅ |
| **H2** | 全量 | S7 | **1726 passed + 1 skipped**（`MPLBACKEND=Agg`；以实测为准） | E1 | ✅ |
| **H3** | `-k a01b2` | S7 | **37**（17 函数 × 参数化展开；以实测为准） | E1 | ✅ |
| **H4** | `-k a01a` | S7 | **11**（升级 1.2 后仍 11） | E1 | ✅ |
| **H5** | `-k a01b` | S7 | **50**（13 既有 + 37 新例；仅参考读数） | E1 | ✅ |
| **H6** | golden | S7 | **22 零重录**（`-k golden` 实测 23 = 22 + 新例名含 `golden` 子串） | E1 | ✅ |
| **H7** | `-k p059` | S7 | **63** | E1 | ✅ |
| **H8** | mypy 14 目录 | S7 | **167 files, 0 errors** | E1 | ✅ |
| **H9** | black | S7 | **351**（+1 新测试文件；以实测为准） | E1 | ✅ |
| **H10** | lint-imports | S7 | **3 kept / 0 broken** | E1 | ✅ |
| **H11** | `uv lock --check` | S7 | **exit 0** | E1 | ✅ |
| **H12** | NUMBA reference-diff | S7 | `NUMBA_DISABLE_JIT=1` → **30 passed** | E1 | ✅ |
| **H13** | `verify_p015` 手动 | S7 | **28 断言 0 失败 + 1 豁免**；B1-B5 读数与升级前一致 | E2 | ✅ |
| **H14** | C8 不修改清单零 diff | S7 | `engine_v2`/`config`/`config_v2`/`data_v3`/`factory`/`cli`/`tests/golden/*.json`/`test_validation_declaration`/`validation.py`/`verify_p015.py`/`pyproject.toml` `git diff` 为空 | E1 | ✅ |

---

## 9. Step 8 一致性（I 组 7 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **I1** | DESIGN D1-D14 ↔ IMPL C1-C8 | 四文档落盘 | 每个 D 有 C 落点；无 D 悬空、无 C 越界 | E3 交叉表 | 通过（2026-12-05） |
| **I2** | DESIGN I1-I14 ↔ CHECKLIST C1-C14 | 四文档落盘 | 一一对应，判据可机械核验 | E3 | 通过（2026-12-05） |
| **I3** | DESIGN T-A01b2-01..16 ↔ CHECKLIST D1-D16 | 四文档落盘 | 16 例逐项对应；红→绿预期一致 | E3 | 通过（2026-12-05，F-1 回写后） |
| **I4** | schema 1.2 键集三处一致 | DESIGN/IMPL/CHECKLIST | 14 键名称/顺序/值三处逐字一致（含 `cost_components` 按 mode 形状） | E3 | 通过（2026-12-05，F-2 回写后） |
| **I5** | P-015 1.2 三处一致 | DESIGN §3.7 / IMPL §4.3 / CHECKLIST A7/X3/X4 | `SPEC_VERSION` / 9 字段 / fail-fast / 旧版拒绝四处一致 | E3 | 通过（2026-12-05，F-3 回写后） |
| **I6** | 调用点计数一致 | RESEARCH C-A01b2 / IMPL §4.6/§10.1 / CHECKLIST X11 | 内核 7 处 + ref 5 处 = 12；文件归属逐处一致 | E3/E4 | 通过（2026-12-05，grep 实测） |
| **I7** | “默认零变化”无矛盾 | DESIGN/IMPL/CHECKLIST | 三处均声明默认值不翻、golden 零重录、flat 同序 | E3/E4 | 通过（2026-12-05） |

---

## 10. 错误处理（J 组 11 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **J1** | `cash_guard` 非 bool 拒绝 | C1 §4.1.3 | `1`/`"true"` → `ValueError`，消息含当前值 | T-A01b2-15；E1 | ✅ |
| **J2** | `lot_rounding` 非 bool 拒绝 | C1 §4.1.3 | `1`/`"yes"` → `ValueError` | T-A01b2-15；E1 | ✅ |
| **J3** | `lot_size` 非法拒绝 | C1 §4.1.3 | `0`/`-1`/`True`/`1.5` → `ValueError`；`np.int64` 接受并转 `int` | T-A01b2-06；E1 | ✅ |
| **J4** | `cost_model` 非法拒绝 | C1 §4.1.3 | `"flat"`/`None` → `ValueError`，消息含合法值 | T-A01b2-15；E1 | ✅ |
| **J5** | `cost_components` 非 dict 拒绝 | C1 §4.1.3（D-IMPL-2） | `[]`/`"x"`/`0` → `ValueError`（不被 `or {}` 吞掉） | T-A01b2-15；E1 | ✅ |
| **J6** | `cost_components` 未知键拒绝 | C1 §4.1.3 | `{"foo":1}` → `ValueError` 含未知键名 | T-A01b2-15；E1 | ✅ |
| **J7** | `cost_components` 值非法拒绝 | C1 §4.1.3 | 负值/NaN/inf/bool/str → `ValueError` 含键名 | T-A01b2-15；E1 | ✅ |
| **J8** | 守卫 `_apply(0)` 仍负（已知边界） | C1 §4.1.6b（D-IMPL-6） | 卖出固定费用 > 现金+回款时接受残差，不抛异常；登记为边界 | E3 读码 + E2 构造 | ✅ |
| **J9** | 目标 < 1 手清 0 | C1 §4.1.6a | `floor` 后为 0 → 不买；持仓 0；不补位 | T-A01b2-04 边界；E2 | ✅ |
| **J10** | 卖出零股不整手 | C1 §4.1.6a | 卖出路径不调用 floor；清仓量可为非整手 | T-A01b2-02/04；E2 | ✅ |
| **J11** | `top_n<=0` / `n_selected==0` / 空结果 | 内核早退保留 | 三者行为与 A-01b1 一致；`limitations` 不出现于空结果 | 既有 + E1 | ✅ |

---

## 11. 性能（K 组 4 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **K1** | 5000 股再平衡 `<10ms` | C1 落码 | 既有性能测试通过；默认路径无二分 | `test_numba_jit_performance`；E1 | ✅ |
| **K2** | 默认路径零额外开销 | C1 短路 | `cash_guard=False` 跳过守卫；`lot_rounding=False` 跳过 floor；`_trade_cost` 为 `@njit` | E3 读码 | ✅ |
| **K3** | 守卫内存复用 | C1 §4.1.6b | `buy`/`sell`/`trial` 每次再平衡各分配一次；二分 20 次只复用 `trial` | E3 读码 | ✅ |
| **K4** | limitations 单次构造 | C1 §4.1.8 | 只在 `_generate_results` 构造一次；`cost_components` 不逐日重建 | E3 读码 | ✅ |

---

## 12. Step 10 ADD（L 组 5 项）

| ID | 验收项 | DoR | DoD | 证据出口 | 状态 |
|---|---|---|---|---|---|
| **L1** | 无伪进度 | Step 10 | 每条 ✅ 有证据出口；无“大概/应该” | E1-E5 审计 | ✅ |
| **L2** | 取证矩阵 E1-E5 | Step 10 | 111 项逐项绑证据等级；E5 不进入结论 | 取证矩阵 | ✅ |
| **L3** | RULE-2 统计 | Step 10 | 验收统计来自逐项勾选，非 pytest 总数 | 统计表 | ✅ |
| **L4** | CI 收口 | Step 10 | CI run **47487497896** 四 job 全绿：`test (3.11)` 5m50s / `test (3.12)` 3m55s / `lock-check` 7s / `arch-check` 51s（2026-12-05）；`pyproject.toml` 零 diff ✅ | CI run | ✅ |
| **L5** | C8 零 diff / 无越界 | Step 10 | 不修改清单 `git diff` 为空；无 A-01c/`execution_price` 代码混入 | `git diff`；E1 | ✅ |

---

## 13. Step 9 红→绿记录（F5，2026-12-05 实测）

> 先红后绿：S1 在**未改任何生产代码**时写 16 例并跑，取得红读数；随后按 S2a→S5 落码，逐步复跑。

| 步骤 | 动作 | 红读数 | 转绿读数 |
|---|---|---|---|
| S0 | 记录基线 | — | collect **1711**（基线 `a798c71`） |
| S1 | 写 16 例新测试 | **收集失败**：`ImportError: cannot import name '_trade_cost' from 'core.engine_v3_vector'`（1 error，0 项运行） | — |
| S2a | 常量 + `__init__` 5 键 + `_trade_cost` + 18 参数内核（同批迁移调用点） | — | 16 例可导入；T06/T07/T08/T09/T15 具备转绿条件 |
| S2b | 整手 + 守卫 + `_rebalance_vectorized` 透传 | — | T01/T02/T03/T04/T13 具备转绿条件 |
| S3 | limitations 14 键 + a01a/a01b 升 1.2 | — | T11/T12 转绿；a01a/a01b 键集同步 |
| S4 | ref 18 参数镜像 | — | T16 转绿；`test_reference_diff` 通过 |
| S5 | spec 1.2 + export；重导出 B1-B5 + verify | — | T14 转绿；`verify_p015` 28 断言 0 失败 + 1 豁免 |
| S6 | 文档 5 份 | — | 口径表/APPENDIX/CHANGELOG/PROGRESS/docstring 同步 |
| S7 | 全门禁 + NUMBA 双跑 | — | 见 §13.1，全部命中 |
| S8 | 收尾轻批（异构审查 P3 补强） | — | 17 函数 / 37 收集项；collect **1748**，全量 **1747+1**；F-2 判定不成立并改测双边性（见 §16） |

> **S1 红读数为收集失败而非「14 failed / 2 passed」**：新测试模块在导入期引用尚不存在的 `_trade_cost`，pytest 于收集阶段即中断（0 项运行）。这属 TDD 正常红；S2a 落地后按 §13.1 全量转绿，无「先改后补」。**IMPL §10.2 已按实测回填。**

### 13.1 Step 9-10 门禁实测汇总（E1，收尾轻批后复核）

| 门禁 | 预期 | 实测 |
|---|---|---|
| collect | 1748 | **1748** ✅（17 函数参数化展开 37 项） |
| 全量 | 1747+1 | **1747 passed, 1 skipped**（165.77s） ✅ |
| `-k a01b2` | 37 | **37 passed** ✅ |
| `-k a01a` | 11 | **11 passed** ✅ |
| `-k a01b` | 50 | **50 passed** ✅（13 既有 + 37 新例） |
| golden | 22 零重录 | **23 passed**（22 + 新例名含 `golden` 子串）；`tests/golden/` 零 diff ✅ |
| `-k p059` | 63 | **63 passed** ✅ |
| mypy | 167·0 | **Success: no issues found in 167 source files** ✅ |
| black | 351 | 首检 2 would reformat → 格式化后 **351 unchanged** ✅ |
| lint-imports | 3 kept | **Contracts: 3 kept, 0 broken** ✅ |
| uv lock | 0 | **exit 0**（Resolved 139 packages） ✅ |
| NUMBA reference-diff | 30 | **30 passed**（reference_diff + a01a + a01b） ✅ |
| verify_p015 | 28+1 | **28 项断言（失败 0）+ 豁免 1**；B1-B5 读数与 1.1 逐行一致 ✅ |

> **计数口径说明（RULE-2）**：本批采用 `pytest.mark.parametrize`（T06 5 项、T14 fail-fast 3 项、T15 9 项、T16 5 项），故 17 个测试函数展开为 37 个收集项；`-k` 子串匹配同样放大 `-k a01b`（50）与 `-k golden`（23）。验收以「新增用例全绿 + 既有用例零失败」为准，不以 `-k` 总数反推。

---

## 14. Step 10 验收统计与取证矩阵（待填）

### 14.1 计划项数（Step 7 计划，不是验收读数）

| 组 | A | B | C | D | X | F | G | H | I | J | K | L | **合计** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 计划 | 8 | 8 | 14 | 16 | 11 | 7 | 6 | 14 | 7 | 11 | 4 | 5 | **111** |

### 14.2 验收统计（2026-12-05，RULE-2：逐项勾选，非 pytest 总数推算）

| 组 | 计划 | 通过 | 条件挂起 | 不通过 | 备注 |
|---|---|---|---|---|---|
| A 范围与变更面 | 8 | 8 | 0 | 0 | A1-A5/A8 由 T01-T15 + CHANGELOG 覆盖 |
| B 接口 | 8 | 8 | 0 | 0 | B1-B7 经 Step 10 核验脚本 `inspect.signature` 实测；B8 `git status` pyproject 零 diff |
| C 不变式 | 14 | 14 | 0 | 0 | I1-I14 ↔ T01-T16/E1 |
| D 测试 | 16 | 16 | 0 | 0 | 31 收集项全绿 |
| X 兼容性 | 11 | 11 | 0 | 0 | X9 CI run 47487497896 双 Python job 绿后闭合 |
| F 结果 schema | 7 | 7 | 0 | 0 | T11/T12 覆盖 |
| G 文档 | 6 | 6 | 0 | 0 | G6 grep 无残留（2026-12-05 实测） |
| H 门禁 | 14 | 14 | 0 | 0 | §13.1 实测全绿 |
| I 一致性 | 7 | 7 | 0 | 0 | Step 8 已判（§15） |
| J 错误处理 | 11 | 11 | 0 | 0 | J8/J9/J10 经 Step 10 核验脚本 E2 实测 |
| K 性能 | 4 | 4 | 0 | 0 | K1 numba 性能测试通过；K2-K4 E3 读码 |
| L ADD | 5 | 5 | 0 | 0 | L4 CI run 47487497896 四 job 绿后闭合 |
| **合计** | **111** | **111** | **0** | **0** | 通过率 111/111 = 100%；挂起项已于 CI run 47487497896 全绿后闭合 |

### 14.3 取证矩阵（2026-12-05）

| 组 | 证据等级 | 关键证据（命令 / 脚本 / 读数） |
|---|---|---|
| A | E1+E2 | T01-T16 全绿（`-k a01b2` 31 passed）；A7 `inspect` + T14（`SPEC_VERSION=="1.2"`、B1-B5 逐值、`NotImplementedError`）；A8 CHANGELOG diff |
| B | E1 | 核验脚本：B1 `['self','config']=None`；B2 9 参数名逐项命中；B3/B6 均 `n=18` 且 first9 原序；B4 `['self','date_idx','top_n']`；B5 `['self']`；B7 CaseSpec 9 字段默认值逐项命中（`1e-05`=transfer_fee_rate） |
| C | E1+E2 | C1-C3/C5/C8-C14 → T01/T02/T03/T05/T11/T12/T13/T14/T15/T16；C4 → T04（81,000）；C6 → T07/T08/T09；C7 → T10 `==` 逐位 + golden G5 |
| D | E1 | S1 红（ImportError，0 项运行）→ S2a-S5 全绿，红→绿见 §13 |
| X | E1+E2+E4 | X1 golden 23（22 零重录 + 命名子串）+ `tests/golden/` 零 diff；X2 cross-engine 全量绿；X3 verify_p015 28+1 读数一致；X4 核验脚本 `ValueError: spec_version 不匹配: 1.1/1.0 != 1.2`；X5/X6/X7 pytest+NUMBA 30；X8/X10 升级后 a01a 11 / a01b 44 全绿；X11 Step 8 grep 12 处 + 全量绿；X9 pyproject 零 diff（CI 挂起） |
| F | E2 | T11（flat 2 键/14 键/默认值）+ T12（components 6 键/运行时值）；F6 空结果 `{}` 由 `_generate_results` 早退分支 + 全量绿 |
| G | E3+E4 | CALIBER_MAPPING/APPENDIX/CHANGELOG/PROGRESS/docstring 均含 A-01b2 段；G6 grep `无整手|无现金约束|不支持整手` → **0 matches** |
| H | E1+E2 | §13.1：collect 1742 / 全量 1741+1（188.25s）/ 31·11·44 / golden 22 零重录 / p059 63 / mypy 167·0 / black 351 / lint 3 / uv 0 / NUMBA 30 / verify 28+1 |
| I | E3 | Step 8 §15 判定（PASS-WITH-COMMENTS 0P1/1P2/4P3 已回写） |
| J | E1+E2 | J1-J7 → T06/T15 参数化 13 项；J8 核验脚本 `new_cash=-2.00453` 无异常（与 RESEARCH 推演逐位一致）；J9 核验脚本 sub-lot 清 0；J10 核验脚本 `[200, 0]`（150 股清仓不取整，买入 250→200 floor）；J11 既有早退 + 全量绿 |
| K | E1+E3 | K1 `test_numba_jit_performance` 绿；K2 短路分支读码；K3 `buy/sell/trial` 每再平衡一次分配、二分复用 `trial`（读码）；K4 limitations 仅 `_generate_results` 构造一次（读码） |
| L | E1-E4 | L1 本审计；L2 本矩阵；L3 §14.2 逐组勾选；L4 本地等价全绿、CI 收口待推送（挂起）；L5 `git status`：C8 清单零 diff、无 `execution_price`/A-01c 混入 |

---

## 15. Step 8 一致性复审记录（2026-12-05，独立 agent）

> **复审人**：独立 reviewer（未参与 Step 1-7；RULE-5 异构；输出只作标记，回写由主审执行）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 1 P2 / 4 P3**；I1-I7 全部通过：映射链闭合、键集/门禁三处一致、调用点 grep 实测 7+5、默认零变化无矛盾。**可进 Step 9**。

### 15.1 判定汇总（I1-I7，机械读数）

| 项 | 判定 | 要点 |
|---|---|---|
| I1 D↔C | 通过 | 14/14 有落点：D1→C1 §4.1.2/§4.1.3；D2/D3/D4→C1 §4.1.6a+b；D5→C1 §4.1.6a；D6/D7/D9→C1 §4.1.3/§4.1.4（+C2 §4.2.1）；D8→C1 §4.1.5+C2 §4.2.2；D10→C1 §4.1.2/§4.1.8；D11→C3 §4.3+C4 §4.4；D12→C6 §4.6；D13→C1 默认分支+C8；D14→IMPL §1 不做清单。无 D 悬空、无 C 越界 |
| I2 I↔C | 通过 | 14/14 一一对应，DoD 判据同义可机械核验；验证测试逐项同（I1→T01/03/13=C1；I6→T07/08/09=C6；I10→E1=C10；I14→T06/15=C14） |
| I3 T↔D | 通过 | 16/16 用例名/红读数/守卫绿例（T05/T10）逐项对应；T11/T12→S3、T14→S5、T16→S4 双处一致；F-1（T07/08/09 落位）回写后闭合 |
| I4 键集三处一致 | 通过 | DESIGN §3.6（14 键）↔ IMPL §4.1.8 逐字逐序一致；相对现状 12 键（engine L531-550 实测）差集恰 `{lot_size, cost_components}`；cost_components 形状（flat 2 键 / components 6 键）三处一致 |
| I5 P-015 三处一致 | 通过 | SPEC_VERSION "1.2"、9 字段+默认值、fail-fast 条件、旧 meta 拒绝四处逐字一致（DESIGN §3.7 / IMPL §4.3 / CHECKLIST A7/X4） |
| I6 调用点计数 | 通过 | Grep+Read 实测：内核 7 处（engine L500 / a01a L56·L214 / numba L82·L135·L143 / ref_diff `_run_kernel` helper L111-122）+ ref 5 处（a01a L73 / ref_diff L128·L149·L167·L188）；helper 参数化同时覆盖内核与 ref 实参位，IMPL §4.6 已覆盖，无遗漏 |
| I7 默认零变化 | 通过 | 默认不翻 / golden 零重录 / flat 红线公式（旧内核 L204 逐字命中）/ P-015 数值零变化 / 三项运行时值 / guard 不承诺逐位——四文档 + RESEARCH 无矛盾 |

### 15.2 发现与处置（已回写）

| ID | 级别 | 位置 | 问题 | 处置 |
|---|---|---|---|---|
| F-1 | **P2** | IMPL §11 S2a/S2b/S3 预期列 | T-A01b2-07/08/09 转绿步骤在 IMPL §11 无落位（CHECKLIST D7-D9 判「S2a 绿」、DESIGN §8.3 含于「01..13/15」，但 IMPL 三步均未列） | ✅ 已回写：S2a 预期补「T06/T07/T08/T09/T15 转绿（T07-T09 经 §4.5 内核直调断言成本）」 |
| F-2 | P3 | CHECKLIST §6 F1 | DoD 引「DESIGN §3.4」，14 键实际在 §3.6 | ✅ 已改 §3.6 |
| F-3 | P3 | CHECKLIST §9 I5 DoR | 引「DESIGN §3.5」，P-015 规格实际在 §3.7 | ✅ 已改 §3.7 |
| F-4 | P3 | RESEARCH §2.4 C-A01b2-24 | 键集断言块行号 L149-160 / L203-213 各偏 1 行（实测 L148-160 / L202-213）；DESIGN/IMPL 已正确，RESEARCH 未同步 | ✅ 已改 L148-160 / L202-213（RESEARCH v1.2） |
| F-5 | P3 | IMPL §14.4 | Step 6 记录「内核 9 处 + ref 5 处 + a01a 3 处」加法口径混乱（9+5+3=17 且重叠）；自洽分解应为内核 7 + ref 5 | ✅ 已改「内核 7 处 + ref 5 处」并补 helper 说明 |

### 15.3 顺带核对（a-e）

- **a) 门禁预期**：IMPL §10.2 ↔ CHECKLIST §8/§13.1 13 项逐数一致（1727 / 1726+1 / 16 / 11 / 29 / 22 / 63 / 167·0 / 351 / 3 / 0 / 30 / 28+1）；基线列与 A-01b1 实测一致。
- **b) 回退点**：DESIGN §12 B1-B7 ↔ IMPL §5 回退列逐接口对应；B6/B7 无接口行，语义一致。
- **c) RESEARCH 溯源**：D1-D14 全部可溯（D1←U-1/K5；D2←U-2；D3←U-4；D4←U-3；D5←U-5；D6←U-6；D7←U-7/O-6；D8←U-8/K6；D9←K6/M-B；D10←U-9；D11←U-10；D12←C-26/27；D13←K5/H-1；D14←U-11）；M1-M12 与 RESEARCH 裁决无冲突。
- **d) 行号锚点**：13 组锚点实测 **100% 命中**（engine L86-95/L104-114/L183-207/L284-337/L500-510/L531-550；_reference_impl L15-20/L23-91；_spec L23/L31-40/L131/L137/L220-260；export L46-54；旧内核 L204 flat 公式逐字命中）。
- **e) CHECKLIST 项数**：12 组标题与表内实际行数逐组相符，合计 **111**；§0/§14.1/§14.2 三处一致。

### 15.4 复审边界（诚实声明）

- 本次复审为 E3/E4 静态交叉核对：未运行 pytest/mypy/black/lint-imports/uv lock/verify_p015/NUMBA 双跑；门禁数字为四文档间预期值一致性核对，非实测复跑。
- 未验证 numba `@njit` 18 参数编译可行性与 `<10ms` 性能（文档层评估采纳 Step 4/6 复审结论）。
- 「默认零变化」仅做公式逐字比对；golden G4/G5、cross-engine、P-015 数值零变化留待 Step 9 E1 实测。
- 未核对 C7 五份下游文档现状（BACKTEST_CALIBER_MAPPING / APPENDIX / CHANGELOG / PROGRESS / engine docstring）——属 Step 9 S6 落码后变更。
- RESEARCH S3-S8 外部来源未重新 WebFetch；A-01b1 上游文档行号引用未回原文实测；golden JSON 未打开（依赖 RESEARCH §13.1 G5 全程复算）。

---

## 16. 后续行动

1. ~~提交（需用户确认）~~：已完成——`46be0c1` 已推送，CI run 47487497896 四 job 全绿，X9/L4 已闭合。
2. **后续（已完成，2026-12-05 收尾轻批）**：异构审查 4 项 P3 已处置——
   - F-1：fail-fast 拆为 `test_t14_simulate_fail_fast_on_new_semantics`，三条件各测一次 ✅
   - F-2：**判定不成立**——过户费与滑点同为双边线性，互换在数学上不可观测；改测 `test_t09b_transfer_and_slippage_are_bilateral`（非默认费率下卖出差额仍只等于印花税）✅
   - F-3：`_T16_CASES` 追加 `{cash_guard: True, lot_rounding: True}` ✅
   - F-4：T15 追加 `{commission_rate: True}` 拒绝分支 ✅
   - 结果：17 函数 / 37 收集项；collect 1742→**1748**、全量 1741→**1747+1**、`-k a01b2` 31→**37**、`-k a01b` 44→**50**
3. **挂起项**：`execution_price="open"`（U-A01b2-11）、融资成本/强平、`value_buffer` 均不在本批。

---

## 17. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-05 | v1.0 | Step 7 CHECKLIST 初稿：111 项（A8/B8/C14/D16/X11/F7/G6/H14/I7/J11/K4/L5）；DoR/DoD/证据出口；Step 8/9/10 预留区；未写代码、未预填通过 |
| 2026-12-05 | v1.1 | Step 8 一致性复审回写（0P1/1P2/4P3，见 §15）：§9 I1-I7 判「通过（2026-12-05）」；F-1 IMPL §11 补 T07/08/09 落位；F-2 F1 引 §3.6；F-3 I5 引 §3.7；§15 填复审记录 + 顺带核对 a-e + 边界声明 |
| 2026-12-05 | v1.2 | Step 9 TDD 回填：§13 红→绿记录（S1 红 = `ImportError: _trade_cost`）；§13.1 门禁实测全绿（collect 1742 / 全量 1741+1 / `-k a01b2` 31 / `-k a01b` 44 / golden 22 零重录 / mypy 167·0 / black 351 / NUMBA 30 / verify 28+1）；H1/H3/H5/H6 预期按实测修正（参数化展开）；状态改「Step 9 完成」 |
| 2026-12-05 | v1.3 | Step 10 验收：111 项逐项勾选（§1-§12 状态列）——109 ✅ / 2 ⏸ CI（X9·L4 待推送）/ 0 不通过；§14.2 统计 + §14.3 取证矩阵（含 Step 10 核验脚本实测：B1-B7 签名、J8 残差 −2.00453、J9 sub-lot 清 0、J10 卖出不取整、X4 新旧 meta 拒绝）；§0/§16 更新 |
| 2026-12-05 | v1.4 | 批次关闭：推送 `46be0c1`；提交前异构代码审查 PASS-WITH-COMMENTS（0P1/0P2/4P3 测试补强，红线 7/7 ✅，留后续）；CI run 47487497896 四 job 全绿 → X9/L4 闭合，§14.2 改 **111/111 = 100%**；头部状态改「批次关闭」 |
| 2026-12-05 | v1.5 | 收尾轻批：4 项 P3 处置（F-1 fail-fast 三条件参数化 / F-2 判定不成立→改双向性测试 / F-3 T16 +guard+lot / F-4 T15 +bool 拒绝）；实测 collect **1748**、全量 **1747+1**、`-k a01b2` **37**、`-k a01b` **50**、mypy 167·0、black 351、NUMBA 30；§8/§13/§13.1/§16 同步 |
