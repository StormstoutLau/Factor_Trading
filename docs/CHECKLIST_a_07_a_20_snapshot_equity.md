# CHECKLIST — A-07 + A-20：只读快照权益估值与公司行为

> **批次**：A-07 + A-20（P2，合批；终审 §6 整改顺序第 5 位）
> **日期**：2026-12-08
> **状态**：Step 9 完成（TDD 红→绿 + 门禁全绿，见 §5/§6）；**Step 10 完成**——IMPL 读数回填（DOC3）+ RULE-5 提交前异构复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3 全处置，见 §12）+ ADD 矩阵定稿（§11）；feat 提交即代码+文档同提交（X10 的 docs 侧闭环随 CI 后批次关闭提交）；**代码未提交，CI 待回填**。
> **上游**：[RESEARCH](RESEARCH_a_07_a_20_snapshot_equity.md)（Step 2 两轮 PASS）/ [DESIGN](DESIGN_a_07_a_20_snapshot_equity.md)（Step 4 两轮 PASS）/ [IMPL](IMPL_a_07_a_20_snapshot_equity.md)（Step 6 两轮复审闭环，第二轮 P3 已处置）
> **基线**：`3263de3`；collect **1830**；全量 **1829 passed + 1 skipped**；mypy **168 files 0**；black **357**；lint-imports **3 kept**；`uv lock --check` exit 0。
> **目标终态**：collect **1840**（+10）；全量 **1839 passed + 1 skipped**；mypy **169·0**；black **359**；lint/lock 不变；目标测试文件 **10/10**。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且引用链完整：RESEARCH（C-A07-01..08 / C-A20-01..06 / L1-L3/W1-W3/A1-A3/M1 / R1-R4）→ DESIGN（D1-D9 / §4 落码 / §8 T- 设计）→ IMPL（C1-C7 / I-1..I-9 / S0-S6 / DR-1..3）→ CHECKLIST（本文件回链三文档）。**证据**：四文件存在 + 链式互引 + 本文件表头三链接。
- [x] **R2** RESEARCH Step 2 复审已闭环：第一轮 PASS-WITH-COMMENTS（0 P1/0 P2/3 P3）→ 第二轮 PASS（0 P1/0 P2/0 P3），§10 已回填。**证据**：RESEARCH §10。
- [x] **R3** DESIGN Step 4 复审已闭环：第一轮 PASS-WITH-COMMENTS（0 P1/1 P2/7 P3）→ 第二轮 PASS（0 P1/0 P2/0 P3），§11 已回填。**证据**：DESIGN §11。
- [x] **R4** IMPL Step 6 复审已闭环：第一轮 PASS-WITH-COMMENTS（0 P1/0 P2/4 P3）→ 第二轮 PASS-WITH-COMMENTS（0 P1/0 P2/1 P3，已处置），§10 已回填；DR-3 已登记。**证据**：IMPL §10/§9。
- [x] **R5** 无未决 P1/P2；U-A07-1..5 / O-A07-1..3 / O-A20-1..2 均在 DESIGN §10 有处置（不实现/观察/文档声明）。**证据**：DESIGN §10 表。
- [x] **R6** 基线读数已记录（本文件表头）；E2 探针读数已入 RESEARCH §3（拆分 200 vs 100、equity 99000 vs 101400、现金分红 99050）。**证据**：RESEARCH §3。
- [x] **R7** 代码基线 `3263de3`；当前工作树仅本批 4 份文档 + `M docs/PROGRESS.md`，零生产代码/测试改动。**证据**：`git status --short`（2026-12-08）。
- [x] **R8** 目标测试文件 `tests/test_a07_a20_snapshot_equity.py` 尚不存在；新增模块 `services/account_snapshot.py` 尚不存在，无命名冲突。**证据**：`Glob` 空结果（2026-12-08）。
- [x] **R9** Step 8 四文档一致性复审完成（两轮闭环：第一轮 PASS-WITH-COMMENTS 5 P3 → 处置 → 第二轮 resume 复核落位全过 + 新发现 5 P3 表述层 → 处置；P1/P2 清零，10 P3 全部处置无未决）。**证据**：本文件 §10。

---

## 2. DoD（批次关闭条件）

- [x] **D1** WS `snapshot` 与 REST `/api/snapshot`、`/api/account` 的 `equity_estimate` 均等于 `equity = cash + market_value`（不再等于现金）；`market_value = Σ(qty×last)`；`/api/positions` 持仓口径同步修正（A-20）。DoR：C1/C3/C5 落码；DoD：T-A07-01/03 通过。
- [x] **D2** 缺价（无 tick / last 非法）时 `market_value=0`、`pricing_degraded=true`、`missing_prices` 列全；顶层 `degraded` 仍仅表示 `recovery_state=="degraded_positions"`。DoR：C1/C3；DoD：T-A07-02 通过。
- [x] **D3** `ConnectionHub` 最新价缓存生效：`latest_ticks()` 返回副本；pause 只停推送、缓存继续更新；WS `/ws/orders` 从 `market_hub` 注入、REST 从 `app.state.market_hub` 注入。DoR：C3/C4/C5；DoD：T-A07-04/05 通过。
- [x] **D4** A-20：拆分/送股后 WS 与 REST 快照持仓 == `LedgerSnapshot.positions`（含 200/150 两形态）。DoR：C1/C3/C5；DoD：T-A20-01/02 通过。
- [x] **D5** 现金分红、`cash_adjust`、`fee` 不改变持仓数量；现金口径与现状逐位一致（99050/98895）。DoR：C1；DoD：T-A20-03/04 通过。
- [x] **D6** 共享投影与 `Ledger.replay` 对混合分录（fill+fee+corporate_action+cash_adjust）的 cash/positions 逐项一致（98895/200）。DoR：C1；DoD：T-A20-05 通过。
- [x] **D7** `market` 映射仅含持仓且价格有效的标的，`{last, ts}`；WS 与 REST `/api/snapshot` 同含。DoR：C1/C2/C3/C5；DoD：T-A07-01/03 通过。
- [x] **D8** `SnapshotDTO.market` 为末尾默认字段，既有位置参数调用（`api.py` L222）与既有快照形状测试零回归。DoR：C2；DoD：T-C5 通过。
- [x] **D9** 门禁不回归：全量 **1839+1**、collect **1840**、mypy **169·0**、black **359**、lint **3 kept**、`uv lock --check` exit 0（G1-G7 实测见 §5）。
- [ ] **D10** 文档同步：CHANGELOG 一条（行为变更）+ PROGRESS §3.151/§1.4.1 + DESIGN_p054 L398-400/L423/L427 口径回写，读数与 Step 9 实测一致（DOC1-DOC7）。**现状**：CHANGELOG/DESIGN_p054/§3.151 已落；§1.4.1 翻 done 随 CI 后 docs 提交（本项与 X10/DOC5 同批闭环）。
- [x] **D11** 回退点完整可逆（IMPL §4）：按 I-6→I-7→I-4/I-3→I-5→I-2/I-1→I-8→I-9 顺序可回退；无依赖变更、无数据迁移、无持久化格式变化。

---

## 3. 接口/改动验收（C1-C7）

- [x] **C1** `services/account_snapshot.py` 新增：`AccountView` 八字段、`build_account_view`、`normalize_tick`、`LedgerEntryLike`。**DoR**：DESIGN §4.1 / IMPL §3.1 骨架；**DoD**：文件存在，代码与 IMPL §3.1 一致，仅 stdlib 导入（无 `live.ledger`），T-A20-05 通过。
- [x] **C2** `services/contracts.py`：`from dataclasses import dataclass, field`；`SnapshotDTO` 末尾 `market: dict = field(default_factory=dict)`。**DoR**：IMPL §3.2；**DoD**：文件读回一致，T-C5（位置参数兼容）通过。
- [x] **C3** `services/ws_hub.py`：`_latest` / `latest_ticks()` / `_remember()`；`broadcast_market` 先记缓存后 pause；`snapshot`/`snapshot_and_stream` 增 `latest_ticks` 参数并调用 `build_account_view`；account 八键。**DoR**：IMPL §3.3；**DoD**：代码与 IMPL 一致，T-A07-01/02/05、T-A20-01..05 通过。
- [x] **C4** `services/ws_routes.py`：`/ws/orders` 取 `market_hub.latest_ticks()`（None→`{}`）并传入 `partial`。**DoR**：IMPL §3.4；**DoD**：代码一致，T-A07-04 通过。
- [x] **C5** `services/api.py`：`_snapshot` 改用共享投影 + `market_hub` 价格；account 八键；`/api/snapshot` 增 `market`。**DoR**：IMPL §3.5；**DoD**：代码一致，T-A07-03 通过。
- [x] **C6** `tests/test_a07_a20_snapshot_equity.py` 新增 10 例，用例名/断言与 IMPL §3.6 一致；顶层不导入新模块（T-A20-05 函数内导入）。**DoR**：IMPL §3.6；**DoD**：文件存在、10 例收集、S1 红态成立。
- [x] **C7** 文档三处：CHANGELOG 一条、PROGRESS §3.151/§1.4.1、DESIGN_p054 L398-400/L423/L427。**DoR**：IMPL §3.7；**DoD**：落盘且读数与实测一致（DOC5-DOC7；§1.4.1 翻 done 留 Step 10）。

---

## 4. 测试/契约验收（T-A07-01..05 / T-A20-01..05 + 兼容）

- [x] **T-A07-01** WS 投影（BUY 100@10 + tick last=12）：`positions qty=100`、`market_value=1200`、`equity=100200`、`equity_estimate==equity`、`pricing_degraded=false`、`missing_prices=[]`、`market={"AAA":{"last":12,"ts":2.5}}`。**DoR**：C1/C3；**DoD**：断言全通过（S3 后）。
- [x] **T-A07-02** 缺价（BUY 100、无 tick；再推 last=0.0）：`market_value=0`、`equity=cash=99000`、`pricing_degraded=true`、`missing_prices=["AAA"]`、`market={}`、顶层 `degraded=false`、非法 tick 不入缓存。**DoR**：C1/C3；**DoD**：断言全通过。
- [x] **T-A07-03** REST 三端点（BUY 100 → SPLIT 2:1 + tick）：`/api/snapshot` 与 `/api/account` 账户同值；`/api/positions` 持仓同 `/api/snapshot`；`market` 含 AAA、持仓 200、`market_value=2400`、`equity=101400`。**DoR**：C1/C2/C5；**DoD**：断言全通过。
- [x] **T-A07-04** WS 路由接线（BUY 100 → SPLIT 2:1 + market_hub tick）：首帧 snapshot 持仓 200、`market_value=2400`、`equity=101400`、`market` 非空。**DoR**：C1/C3/C4；**DoD**：断言全通过。
- [x] **T-A07-05** pause 与缓存：注册连接；`set_paused(True)` 后 `broadcast_market(valid)` 返回 0、队列不增、`latest_ticks()` 更新；快照 `market_value=1100`、`equity=100100`。**DoR**：C3；**DoD**：断言全通过。
- [x] **T-A20-01** 拆分 2:1：WS 快照 `qty=200` == `LedgerSnapshot.positions`；`cash=99000`。**DoR**：C1/C3；**DoD**：断言全通过。
- [x] **T-A20-02** 送股 0.5：快照 `qty=150` == 账本。**DoR**：C1/C3；**DoD**：断言全通过。
- [x] **T-A20-03** 现金分红 0.5：快照 `cash=99050`、`positions qty=100`（仅既有键）。**DoR**：C1/C3；**DoD**：断言全通过（S1 防回归锁）。
- [x] **T-A20-04** `cash_adjust`/`fee`：BUY 100(fee=5) → `cash_adjust(asset="AAA", delta=-100, ref="adj1", ts=3.0)`：`cash=98895`、`qty=100`。**DoR**：C1/C3；**DoD**：断言全通过（S1 防回归锁）。
- [x] **T-A20-05** 混合分录等价性：`build_account_view` 与 `Ledger.replay` 的 cash/positions 逐项一致（98895/200）。**DoR**：C1；**DoD**：断言全通过。
- [x] **T-C1** 子集不变：`-k a05` **11** / `-k p060b` **38** / HM **8** / golden **25 零 diff**。
- [x] **T-C2** `NUMBA_DISABLE_JIT=1` 子集 **80 passed** 不变。
- [x] **T-C3** P-015 B1-B5 复放 **28 断言 + 1 豁免** 不变。
- [x] **T-C4** p053/p054 子集（`test_p053_ledger.py` / `test_p053_end_to_end.py` / `test_p054_*`）全绿、S0 基线计数不变（**26 passed**）。
- [x] **T-C5** 既有快照形状测试零回归：`test_p054_ws_protocol.py` G1/G2/G7/G10/G11、`test_p054_end_to_end.py` J2/J4、`test_p055_ws.py` 全绿（含于全量 1839）；`SnapshotDTO` 位置参数兼容。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令（Windows 本地；CI 同款语义） | 目标 | 实测（Step 9，禁止预填） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | **1839 passed + 1 skipped** | **1839 passed + 1 skipped**（219.67s） |
| G2 | `python -m pytest -q --collect-only` | **1840** | **1840 collected**（5.08s） |
| G3 | `python -m pytest tests/test_a07_a20_snapshot_equity.py -q` | **10 passed** | **10 passed**（1.15s，black 格式化后复跑） |
| G4 | mypy（CI 同款目标，含 `services`） | **169 files, 0 errors** | **169 files, 0 errors**（Success: no issues found in 169 source files） |
| G5 | `python -m black --check .` | **359 files**（357 + 2 新文件） | **359 files unchanged**（新测试文件首次检查 would reformat，`black` 格式化 1 次后复检 359） |
| G6 | `lint-imports` | **3 kept / 0 broken** | **3 kept / 0 broken** |
| G7 | `uv lock --check` | exit 0（无依赖变更） | **exit 0**（Resolved 124 packages） |
| G8 | `-k a05` / `-k p060b` / HM / `-k golden` + `git status --short tests/golden` | **11 / 38 / 8 / 25** + 空输出 | **11 / 38 / 8 / 25**；golden 零 diff（`git status` 空） |
| G9 | `NUMBA_DISABLE_JIT=1` 子集 | **80 passed** | **80 passed**（reference+a01a+a01b+a01b3+a01c 五文件，4.72s） |
| G10 | P-015 B1-B5 export/run/verify | **28 断言 + 1 豁免** 不变 | **28 断言 0 失败 + 1 豁免**，exit 0；B4 `G2.qty max\|Δ\|=5.821e-11`、`I5 offset=-10000.000000` 与 APPENDIX §2 一致 |
| G11 | p053/p054 子集 | S0 基线计数不变（全 passed） | **26 passed**（`test_p053_ledger` / `test_p053_end_to_end` / `test_p054_end_to_end`，1.12s） |
| G12 | `git diff --stat` / import 面核验 | 仅 C1-C7 预期文件；`account_snapshot.py` 无 `live.ledger` 导入 | 代码 **4 文件 +63/−34**（api +29、ws_hub 62、contracts 3、ws_routes 3）+ 新增 `account_snapshot.py`/测试文件；`account_snapshot.py` 无 `live.` 导入（grep 空）；`api.py` 既有 `live.ledger_store` 懒导入未变 |

> 红态基线（S1）：目标文件 **8 failed / 2 passed**（T-A20-03/04 防回归锁通过；T-A07-01 `TypeError`、T-A07-02 `KeyError`、T-A07-03/04 首错 `AssertionError`、T-A07-05 `AttributeError`、T-A20-01/02 断言失败、T-A20-05 `ImportError`）。

---

## 6. 红→绿证据（F5，Step 9 实测）

- [x] **F5-S0** 基线：`git status --short` 仅 4 份文档 + PROGRESS；collect **1830**；目标测试文件不存在。
- [x] **F5-S1（红）** 仅落 C6 测试文件：**8 failed / 2 passed**；失败形态按 §5 红态基线记录（不得以全量结果替代）。
- [x] **F5-S2（投影+Hub 绿）** 落 C1+C3：**8 passed / 2 failed**（T-A07-03/04 因 REST/WS 路由未接线仍红）。
- [x] **F5-S3（REST+路由绿）** 落 C2+C4+C5：**10/10 passed**。
- [x] **F5-S4（全量）** G1-G12 全表读数入档：**1839+1 / 1840 / 169·0 / 359 / 3 kept / lock 0 / 11·38·8·25·80 / 28+1**。
- [x] **F5-S5（文档）** C7 落盘：CHANGELOG A-07+A-20 一条 + PROGRESS §1.4.1/§3.151 + DESIGN_p054 三处口径回写。
- [x] **F5-S6（收尾）** `git status --short` 核对仅预期文件；记录最终 diff 规模与新增行数；无构建残留/临时文件。

---

## 7. 文档同步验收（Step 10 同提交）

- [x] **DOC1** `docs/RESEARCH_a_07_a_20_snapshot_equity.md`（Step 2 两轮复审已回填）。
- [x] **DOC2** `docs/DESIGN_a_07_a_20_snapshot_equity.md`（Step 4 两轮复审 + R-11 + D/T 编号映射承接）。
- [x] **DOC3** `docs/IMPL_a_07_a_20_snapshot_equity.md`（Step 6 两轮复审 + Step 9 读数回填（§5/§7） + DR-1..3）。
- [ ] **DOC4** 本 CHECKLIST（Step 8/9/10 勾选与 ADD 矩阵回填）。**现状**：Step 8/9/§11/§12 已回填；D10/X10/DOC5 与 §13 终态（78/78）随 CI 后 docs 提交闭环。
- [ ] **DOC5** `docs/PROGRESS.md`：§1.4.1 A-07/A-20 状态翻转 + §3.151 批次记录（E2/红绿/门禁/复审/DR）。**现状**：§3.151 已落（Step 1-10 记录待 docs 提交补 CI）；§1.4.1 翻 done 随 docs 提交。
- [x] **DOC6** `CHANGELOG.md`：A-07+A-20 一条（Changed），读数与实测一致。
- [x] **DOC7** `docs/DESIGN_p054_service_layer.md`：L398-400（account/market 示例）、L423（同 DTO 含 market）、L427（市值口径 + reserved 边界）。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 权益公式：WS `snapshot` 与 REST `/api/snapshot`、`/api/account` 均为 `equity = cash + market_value`；不存在 `equity_estimate=cash` 的残留路径（T-A07-01/03）。
- [x] **X2** 缺价不得伪装正常：持仓非空且无有效价时 `pricing_degraded=true` + `missing_prices` 非空；顶层 `degraded` 语义未被混用（T-A07-02）。
- [x] **X3** A-20 修复：拆分/送股后快照持仓 == 账本；持仓聚合不得只统计 `kind=="fill"`（T-A20-01/02）。
- [x] **X4** 投影单源：WS 与 REST 均调用 `build_account_view`，不存在两份重建实现（代码读回 + T-A07-03）。
- [x] **X5** 兼容：`SnapshotDTO.market` 为默认字段，`api.py` L222 位置参数与既有快照测试零回归（T-C5）。
- [x] **X6** 无新增依赖、无 `live/`/`core/` 改动、C3 契约未弱化；`account_snapshot.py` 不导入 `live.ledger`（G12 读码：grep 空、3 kept）。
- [x] **X7** pause 语义：暂停不推送但 latest 缓存继续更新（T-A07-05）。
- [x] **X8** 门禁不劣化：全量/collect/mypy/black/lint/lock 符合 §5 目标（G1-G7 实测）。
- [x] **X9** 行为变更明示：`equity_estimate` 口径变更、A-20 持仓修正、REST `/api/snapshot` 增 `market` 在 CHANGELOG/IMPL §7/PROGRESS 明示（DOC5/DOC6；CHANGELOG 已落）。
- [ ] **X10** 文档与代码同提交；无数据迁移、无持久化格式变化；回退点完整（IMPL §4）。**现状**：feat 提交即代码+四文档+CHANGELOG+DESIGN_p054+PROGRESS 同提交；本项随 CI 后 docs 提交（批次关闭）勾选。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批处置 |
|---|---|---|
| U-A07-1 | `reserved_cash` 持久化 | 不实现；`cash` 为总现金、`reserved_cash=0` 为只读边界（DESIGN §4.5） |
| U-A07-2 | 行情陈旧阈值 | 不实现；二元缺价降级 + `market.ts`（O 观察） |
| U-A07-3 | symbol 命名不一致 | 不模糊匹配；缺价列 `missing_prices` |
| U-A07-4 | 部分缺价时 equity 数值口径 | 已知有价部分之和 + `pricing_degraded`（T-A07-02） |
| U-A07-5 | `pricing_as_of` | 不新增；`as_of` 语义不变 |
| O-A07-1 | 每持仓 `last`/`market_value` | 登记不实现 |
| O-A07-2 | `market` 缺 `tick_seq` | 登记不实现；DESIGN_p054 示例去 `tick_seq` |
| O-A07-3 | REST/WS 运行时一致性校验 | 共享投影 + T-A07-03 覆盖，不新增运行时校验 |
| O-A20-1 | 反向拆分（`share_ratio<=0` no-op） | 登记不实现；T-A20-05 不构造 |
| O-A20-2 | `market` 是否含全市场符号 | 本批仅持仓标的；登记观察 |
| DR-1 | REST `/api/snapshot` 增 `market` | 设计内派生，DOC7 回写（Step 8 验收） |
| DR-2 | 非法 tick/ts 边界 | T-A07-02/05 验收 |
| DR-3 | `latest_ticks()` 用 `list()` 快照消除迭代竞态 | 实施级细化，G12/代码读回验收 |

---

## 10. Step 8 一致性复审记录

**机械读数（Step 8 前置，主会话采集）**：四文档互引链接 0 断链（RESEARCH↔DESIGN↔IMPL↔CHECKLIST 双向）；编号对齐六组（D1-D9 / C1-C7 / T-A07-01..05+T-A20-01..05+T-C1..C5 / U-A07-1..5 / O-A07-1..3+O-A20-1..2 / DR-1..3）；数字锚点（`3263de3` / collect 1830→1840 / 全量 1829+1→1839+1 / mypy 168→169 / black 357→359 / lint 3 kept / 10 例）与 11 组数学读数（100200/101400/99000/200/150/99050/98895/100100/1200/2400/1100）四文档逐处一致；源码锚点共 43 处，抽查 42 处全部精确成立、无幻觉锚点。

**第一轮（2026-12-08，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 5 P3。核对结论：双向链接与「未写业务代码、未提交」状态四文档一致且与 `git status`/`git diff --stat HEAD -- ':!docs'`（零输出）实证相符；六组编号对齐、红绿两态计数（S1 8 failed/2 passed → S2 8 passed/2 failed → S3 10 passed）与数学读数全部吻合；落码块（account_snapshot.py / Hub 缓存 / DTO / 三处接线）与 IMPL 逐字一致；C3 契约与 `LedgerEntryLike` Protocol 约束（D8/R-11）三文档一致；复审记录与正文修订对应；源码锚点抽查无幻觉。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | DESIGN §8 T-A07-01 红态列写「S2 后转 KeyError」，与 IMPL §5/CHECKLIST §5「S2 落 C1+C3 后通过（8 passed/2 failed）」矛盾（S2 后该用例已绿） | DESIGN §8 T-A07-01 红态列改为「S1 首错 TypeError（现 snapshot 无 latest_ticks 形参）；S2 落 C1+C3 后通过」 |
| P3-2 | DESIGN §8 T-A07-03/04 红态首错记 KeyError，与 IMPL §5/CHECKLIST §5 记 AssertionError 不一致（首错实为 positions 100≠200 断言先于键缺失） | DESIGN §8 T-A07-03 对齐为「S1 首错 AssertionError；S3 后通过」；T-A07-04 对齐为「S1 首错 AssertionError；S2 后转 market_value=0 断言失败；S3 后通过」 |
| P3-3 | DESIGN §8 覆盖说明未披露 RESEARCH §7.2 的 T-A07-03/04 在 Step 3 被重定义（无编号映射说明） | DESIGN §8 覆盖说明下新增「T 编号映射（对 RESEARCH §7.2）」注：披露重定义事实（RESEARCH T-A07-04 负例并入 T-A07-04 的 market_hub=None→{} 行为），声明以 DESIGN §8 为权威；该降级行为无专测由 §4.4 声明 + S2 红态间接覆盖 |
| P3-4 | DESIGN §4.3 倒数第二条与 §5 接口表将 `/api/account` 与 `/api/positions` 合并表述（似两者均获新账户字段），实际 `/api/positions` 响应仅含 positions 键 | DESIGN §4.3 拆分表述（`/api/account` 代理获得新账户字段；`/api/positions` 为持仓口径修正、不含 account 字段）+ §5 接口表拆为两行 |
| P3-5 | RESEARCH §3 L1 读数名 `equity_cost_basis=100000.0` 仓内无此字段（全仓 grep 零命中；实际字段为 `LedgerSnapshot.equity`，成本口径） | RESEARCH §3 L1 已加括注「即 `LedgerSnapshot.equity`，成本口径 = cash + Σ(qty×avg_cost) = 99000 + 200×5」 |

**第二轮（2026-12-08，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 5 P3，均为表述层、不动摇技术内容与门禁读数）。第一轮 5 项处置逐条判定**全部真实落位、无遗漏无过修**：P3-1 无「S2 后转 KeyError」残句（grep `KeyError` 仅剩合法红态与 §11 历史记录）；P3-2 红态机理三文档一致；P3-3 映射注与 §4.4 实现声明互证；P3-4 与源码 `api.py L306-312` 印证；P3-5 括注落位、数学复算 99000+200×5=100000 成立。§10 处置表与实际落盘对应、无夸大；零代码触碰复证（`git diff --stat HEAD -- ':!docs'` 零输出）。

| 级别 | 新发现（全文重扫） | 处置 |
|---|---|---|
| P3-① | CHECKLIST 表头 L6 写「IMPL（Step 6 两轮 PASS）」，与 IMPL §10 第二轮结论「PASS-WITH-COMMENTS（1 P3 已处置）」字面不符 | CHECKLIST L6 已改为「Step 6 两轮复审闭环，第二轮 P3 已处置」 |
| P3-② | IMPL §5 S0 写「仅 3 份文档」，Step 9 实测时 CHECKLIST 必在工作树（应为 4 份），与 CHECKLIST §6 F5-S0/R7 矛盾 | IMPL S0 已改为「仅 4 份批次文档（RESEARCH/DESIGN/IMPL/CHECKLIST）+ PROGRESS」 |
| P3-③ | IMPL §3.5 要点「`/api/account`、`/api/positions` …自动获得新字段」合并表述（第一轮 P3-4 同性质残留，处置只改了 DESIGN 未扫到 IMPL） | IMPL §3.5 已拆分：`/api/positions` 响应仅含 positions 键、持仓口径修正、不暴露 account 字段 |
| P3-④ | DESIGN §8 夹具与 IMPL §3.6 落码偏差未登记：`_buy(qty=)` vs `_buy(*, quantity=)`；`_tick()→tick dict` vs `_latest()→latest_ticks 映射` | DESIGN §8 夹具两行已按 IMPL §3.6 对齐（`_buy(*, quantity=…)` + `ts=1.0`；`_latest` 返回映射形态） |
| P3-⑤ | CHECKLIST §7 DOC2 称 DESIGN 含「DR 承接」，DESIGN 全文无 DR- 内容（DR-1..3 在 RESEARCH/IMPL） | DOC2 已改为「D/T 编号映射承接」（对应 DESIGN §3 映射注与 §8 T 编号映射注） |

**Step 8 结论：两轮复审闭环——第一轮 5 P3 + 第二轮 5 P3 共 10 项全部处置落盘（无未决 P1/P2）；第二轮对第一轮处置的落位复核通过；机械读数入档；零代码触碰（`git diff --stat HEAD -- ':!docs'` 零输出）。可进 Step 9（TDD 红→绿）。**

---

## 11. ADD 取证矩阵（Step 9 预填，Step 10 定稿）
| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 / D1/D7 权益与 market | G3（T-A07-01/03） | **2/2 passed**；`equity=100200`/`equity=101400`，`market={"AAA":{"last":12,"ts":2.5}}` | pytest 断言 | E1 |
| X2 / D2 缺价降级 | G3（T-A07-02） | **passed**；`market_value=0`、`pricing_degraded=true`、`missing_prices=["AAA"]`、顶层 `degraded=false`、非法 tick 不入缓存 | pytest 断言 | E2 |
| X3 / D4 A-20 公司行为 | G3（T-A20-01/02） | **2/2 passed**；拆分 qty=200、送股 qty=150，均 == `LedgerSnapshot.positions` | pytest 断言 + ledger 对照 | E1 |
| X4 / D6 投影单源等价 | G3（T-A20-05）+ 代码读回 | **passed**；cash=98895、positions={"AAA":200} 与 `Ledger.replay` 逐项一致；WS/REST 均调用 `build_account_view` | pytest + diff | E2 |
| X5 / D8 DTO 兼容 | G3（T-C5） | **passed**；全量 1839 含既有快照形状测试，`SnapshotDTO(0,(),(),{},"incomplete")` 位置参数兼容 | pytest | E1 |
| X6 / 红线 import 面 | G12 读码 | **grep 空**；`account_snapshot.py` 仅 stdlib 导入；lint-imports 3 kept | `grep "live\." 空` + arch-check | E3 |
| X7 / D3 pause 缓存 | G3（T-A07-05） | **passed**；pause 后 `broadcast_market` 返回 0、队列不增、`latest_ticks` 更新、`equity=100100` | pytest | E2 |
| X8 / D9 门禁 | G1-G11 | **1839+1 / 1840 / 169·0 / 359 / 3 kept / lock 0 / 11·38·8·25 / 80 / 28+1 / 26** | pytest/mypy/black/lint/lock 日志 | E1 |
| C1-C7 落盘 | `git diff --stat` + 文件读回 | **4 修改 + 2 新增**：api **+17/−12**、contracts **+2/−1**、ws_hub **+41/−21**、ws_routes **+3/−0**（合计 **+63/−34**）；新增 `services/account_snapshot.py` **106 行**、`tests/test_a07_a20_snapshot_equity.py` **271 行**（10 例）；C7 文档 3 处 | 本批 diff | E1 |
| DOC1-DOC7 同步 | 文件读回 | **6/7**：DOC1/2/6/7 完成，DOC3/4/5 留 Step 10（§1.4.1 翻转/读数定稿） | `git status` / 文档读回 | E1 |
| 红→绿 | F5-S0..S6 | 红 **8 failed/2 passed** → S2 **8 passed/2 failed** → S3 **10 passed** | 两态读数 | E1 |
| 回退点 | IMPL §4 回退顺序 | 4 个修改文件 hunk 独立可逆 + 2 个新增文件可删；无依赖/数据迁移 | diff 可逆性检查 | E3 |

---

## 12. 提交前异构复审记录（RULE-5）

**（2026-12-08，独立 agent 只读重放，未参与写作，未执行 commit）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 3 P3。声明：未修改/新建/删除任何仓库文件，未 git add/commit/push。

**重放读数（7 项门禁全部与 Step 9 入档一致）**：目标测试 **10 passed**（1.06s）/ collect **1840**（5.15s）/ black **359 unchanged** / lint-imports **3 kept 0 broken** / `uv lock --check` **exit 0** / mypy（CI 同款目标串）**169 files 0 errors** / 全量 **1839 passed + 1 skipped**（256.85s）。**E2 探针六边界**（内联 `python -c`，无文件落盘）：bool/NaN last→None、NaN ts→回落 0.0（DR-2）、空 symbol→None、非 Mapping tick→缺价降级、CA 分录计入持仓（10+5=15）、cash_adjust 仅动现金（950）——与 DESIGN §4.6 声明逐条一致，无恒真/假绿。

**核验结论**：代码 diff 逐文件与 IMPL §3.1-3.5 一致（`account_snapshot.py` 全文无 `live.` 导入；`_remember` 在 pause 之前；`latest_ticks` 为 `list()` 快照）；测试 10 例逐例断言一致、顶层不导入新模块；11 组数学读数独立验算成立；CHECKLIST 留空项（D10/X10/DOC3-5/§13）均正确未预填、已勾项证据相称；红态 S1/S2 虽不可重放但三文档一致且失败形态与代码结构自洽（旧 `snapshot` 无 `latest_ticks` 形参 → TypeError；模块新建 → ModuleNotFoundError）；基线/目标读数跨五文档一致；DESIGN_p054 三处回写落位。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | PROGRESS §3.151 标题仍为「（2026-12-07，Step 1-7）」，与节内容（已含 Step 8/9 bullet）不符 | 已改：「（2026-12-07 起，Step 1-9）」 |
| P3-2 | CHECKLIST §13 统计表说明列写「R9（Step 8）待勾选」，与 §1 R9 已勾矛盾（Step 7 旧状态残留） | 已随 §13 定稿消除 |
| P3-3 | IMPL §3.5 要点「`create_app` L163 恒被设置」实为 **L164**（L163 为 `orders_hub`）；IMPL §10 核验记录「api L163」同源 | 已改 §3.5 为「L164（L163 为 orders_hub）」；§10 为历史复审记录保留原样引用不追溯改写 |

**结论：提交前异构复审通过（P1/P2 清零，3 P3 全部处置），批次进入提交。**

---

## 13. 验收统计（feat 提交时点；78/78 于 CI 后 docs 提交定稿）

| 分组 | 项数 | 通过 | 说明 |
|---|---|---|---|
| DoR | 9 | **9** | R9（Step 8 两轮闭环）已勾 |
| DoD | 11 | **10** | D1-D9/D11 已勾；D10 随 docs 提交（§1.4.1 翻 done） |
| C 改动 | 7 | **7** | C1-C7 全落码/落盘 |
| T 测试 | 15 | **15** | T-A07-01..05 / T-A20-01..05 / T-C1..C5 |
| G 门禁 | 12 | **12** | G1-G12 实测（RULE-5 重放复证一致） |
| F5 红绿 | 7 | **7** | S0-S6 |
| DOC 文档 | 7 | **5** | DOC1/2/3/6/7 已勾；DOC4/DOC5 随 docs 提交 |
| X 红线 | 10 | **9** | X1-X9 已勾；X10 随 docs 提交（批次关闭） |
| **合计** | **78** | **74** | 余 4 项（D10/X10/DOC4/DOC5）于 CI 后 docs 提交闭环至 **78/78**；逐项核对表为准，禁止从测试总数推算（RULE-2） |
