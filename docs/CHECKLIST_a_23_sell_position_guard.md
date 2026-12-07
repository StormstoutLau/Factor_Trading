# CHECKLIST — A-23：卖出持仓校验

> **批次**：A-23（P2 现金账户卖出无持仓校验）
> **日期**：2026-12-07
> **状态**：**批次关闭**——Step 10 完成 + X8 闭环（commit `9b70e40` 推送，CI run `47842382333` 五 job 全绿）；验收统计 **56/56** 全通过。
> **上游**：[RESEARCH](RESEARCH_a_23_sell_position_guard.md) / [DESIGN](DESIGN_a_23_sell_position_guard.md) / [IMPL](IMPL_a_23_sell_position_guard.md)
> **基线**：`3fa32f7`；collect **1820**；全量 **1819 passed + 1 skipped**；mypy **168 files 0**；black **356**；lint-imports **3 kept**；`uv lock --check` exit 0。
> **目标终态**：collect **1830**（+10）；全量 **1829 passed + 1 skipped**；black **357**；mypy/lint/lock 不变；目标测试文件 **10/10**。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且互相引用（双向）：RESEARCH（C-A23-01..11 / L1-L2/G1-G3 / R1-R4）、DESIGN（D1-D8 / §4 落码 / §8 T-A23-01..10）、IMPL（C1-C4 / I-1..I-5 / S0-S6）、CHECKLIST（本文件）。
- [x] **R2** RESEARCH Step 2 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零，§10）。
- [x] **R3** DESIGN Step 4 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零，§11）。
- [x] **R4** IMPL Step 6 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零；含 DR-1 DESIGN 红态修正，§10）。
- [x] **R5** 无未决 P1；U-A23-1..6 / O-A23-1..5 均在 DESIGN §10 有处置。
- [x] **R6** 基线读数已记录（本文件表头）；E2 探针 L1/L2/G1/G2/G3 已入 RESEARCH §3。
- [x] **R7** 代码基线 `3fa32f7`；当前工作树仅有本批 4 份文档（RESEARCH/DESIGN/IMPL/CHECKLIST），零生产代码改动。
- [x] **R8** Step 8 四文档一致性复审完成（两轮：PASS-WITH-COMMENTS → PASS，P1/P2/P3 清零；机械读数与 5 P3 处置入档 §10）。

---

## 2. DoD（批次关闭条件）

- [x] **D1** `submit(SELL)` 超卖 → `accepted=False`、`state=REJECTED`、`reasons=("position_insufficient",)`，adapter 零调用、零订单/零 outbox 落库，审计含 `available/requested`（T-A23-04/09）。
- [x] **D2** `Ledger.apply_fill` SELL 超卖 → `LedgerError`，且失败时现金/持仓/分录/`_seen` 均不变（T-A23-01）。
- [x] **D3** 非法 fill 三入口全部 fail-closed：`poll()` / `ingest_fills()` / `start()` 回放均抛 `LedgerError` 且不落库（T-A23-06/07/10）。
- [x] **D4** 合法卖出零误杀：精确平仓、容差 `+1e-10`、部分成交累积（T-A23-02/05/08/09）。
- [x] **D5** 重复 fill 幂等不回归：同 key 二次回放返回 `False`、不抛错、分录不增（T-A23-03）。
- [x] **D6** 门禁不回归：全量 **1829+1**、collect **1830**、mypy 168·0、black 357、lint 3 kept、`uv lock --check` exit 0（G1-G7）。
- [x] **D7** 文档同步：CHANGELOG 一条（A-23）+ PROGRESS §3.x/§1.4.1 状态翻转，读数与 Step 9 实测一致（DOC5/DOC6）。
- [x] **D8** 回退点完整可逆（IMPL §4）：删除 C1/C2 两处增补即回退；无依赖变更、无数据迁移、无持久化格式变化。
- [x] **D9** 行为变更与运维约束明示：CHANGELOG/IMPL §7/DESIGN U-A23-4 记录「超卖 fill → 进程级 fail-closed」与 fresh-DB 空仓起跑约束。

---

## 3. 接口/改动验收（C1-C4）

- [x] **C1** `live/gateway.py` 预检插入点 = L258 `replace` 之后、L259 `if request.side == "BUY"` 之前；代码与 IMPL §3.1 逐字一致；`EventType`/`OrderState` 导入与 `SubmitResult` 定义未变。
- [x] **C2** `live/ledger.py` SELL 分支守卫位于 store append（L161-164）之前；代码与 IMPL §3.2 逐字一致；`PositionLot`/`_EPS`/`LedgerError` 同模块引用。
- [x] **C3** `tests/test_a23_sell_position_guard.py` 新增 10 例，用例名/断言与 IMPL §3.3 一致；未修改既有测试文件。
- [x] **C4** `CHANGELOG.md` 一条 + `docs/PROGRESS.md`（§1.4.1 状态 + §3.x 工作记录）落盘；链接路径含 `docs/`。

---

## 4. 测试/契约验收（T-A23-01..10 + 兼容）

- [x] **T-A23-01** ledger：BUY 100 → SELL 150 → `LedgerError`；qty=100、cash=99000、entries=1、store.entries=1；同 key 合法重试成功。
- [x] **T-A23-02** ledger：精确平仓 qty=0/avg_cost=0/realized=100；零持仓 SELL 1 → `LedgerError`。
- [x] **T-A23-03** ledger：重复 fill 幂等（第二次 False、entries 不增）。
- [x] **T-A23-04** gateway：SELL 150 → 拒绝语义 + `transport.sent=[]` + 无订单/无 outbox + 审计四字段 + 账本不变。
- [x] **T-A23-05** gateway：SELL 100 精确 → accepted；fill 后 qty=0、cash=100100。
- [x] **T-A23-06** `poll()` 超卖 fill → `LedgerError`；store.entries 不增、qty=100、cash=99000。
- [x] **T-A23-07** `ingest_fills()` 超卖 fill → `LedgerError`；store 不变。
- [x] **T-A23-08** 部分成交累积：60（qty=40）→ 50（拒，qty=40）→ 40（qty=0）。
- [x] **T-A23-09** gateway 零持仓拒绝 + ledger `SELL 100+1e-10` 放行且终态 qty=0。
- [x] **T-A23-10** 空账本 `start()` 回放 SELL 150 → `LedgerError`；`store.entries()==[]`。
- [x] **T-C1** 子集不变：`-k a05` **11** / `-k p060b` **38** / HM **8** / golden **25 零 diff**。
- [x] **T-C2** `NUMBA_DISABLE_JIT=1` 子集 **80 passed** 不变。
- [x] **T-C3** P-015 B1-B5 复放 **28 断言 + 1 豁免** 不变。
- [x] **T-C4** 既有 live 测试不回归：`test_p053_ledger.py` / `test_p053_end_to_end.py` / `test_p054_end_to_end.py` 全绿（S0 基线计数，Step 9 不变）。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令（Windows 本地；CI 同款语义） | 目标 | 实测（Step 9） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | **1829 passed + 1 skipped** | **1829 passed + 1 skipped**（427.68s） |
| G2 | `python -m pytest -q --collect-only` | **1830** | **1830 collected**（4.34s） |
| G3 | `python -m pytest tests/test_a23_sell_position_guard.py -q` | **10 passed** | **10 passed**（0.88s） |
| G4 | mypy（CI 同款目标） | **168 files, 0 errors** | **168 files, 0 errors** |
| G5 | `python -m black --check .` | **357 files**（356 + 1） | **357 files unchanged** |
| G6 | `lint-imports` | **3 kept / 0 broken** | **3 kept / 0 broken** |
| G7 | `uv lock --check` | exit 0（无依赖变更） | **exit 0**（Resolved 124 packages） |
| G8 | `-k a05` / `-k p060b` / HM / `-k golden` + `git status --short tests/golden` | **11 / 38 / 8 / 25** + 空输出 | **11 / 38 / 8 / 25**；golden 零 diff |
| G9 | `NUMBA_DISABLE_JIT=1` 子集 | **80 passed** | **80 passed**（3.48s） |
| G10 | P-015 B1-B5 export/run/verify | **28 断言 + 1 豁免** 不变 | **28 断言 0 失败 + 1 豁免**，exit 0 |
| G11 | p053/p054 live 三文件 | S0 基线计数不变（全 passed） | **26 passed**（1.11s） |

> 红态基线（S1）：目标文件 **8 failed / 2 passed**（T-A23-03/05 通过；其余 8 条失败）。

---

## 6. 红→绿证据（F5，Step 9 实测）

- [x] **F5-S0** 基线：`git status --short` 仅 4 份文档；collect **1820**；目标测试文件不存在。
- [x] **F5-S1（红）** 仅落 C3 测试文件：**8 failed / 2 passed**；失败原文（T-A23-01/02/06/07/08/10 `DID NOT RAISE`；T-A23-04/09 `assert True is False`）。
- [x] **F5-S2（ledger 绿）** 落 C2：**8 passed / 2 failed**（仅 T-A23-04/09 因缺 C1 预检仍红）。
- [x] **F5-S3（gateway 绿）** 落 C1：**10/10 passed**。
- [x] **F5-S4（全量）** G1-G11 全表读数入档：**1829+1 / 1830 / 168·0 / 357 / 3 kept / lock 0 / 11·38·8·25·80 / 26 / 28+1**。
- [x] **F5-S5（文档）** C4 落盘：CHANGELOG A-23 一条 + PROGRESS §1.4.1 行 + §3.150，读数与实测一致。
- [x] **F5-S6（收尾）** `git status --short`：**4 修改 + 5 新增**（修改：CHANGELOG/PROGRESS/gateway/ledger，+43/−1；新增：4 文档 + `tests/test_a23_sell_position_guard.py`）；无构建残留、无临时文件。

---

## 7. 文档同步验收（Step 10 同提交）

- [x] **DOC1** `docs/RESEARCH_a_23_sell_position_guard.md`（含 Step 2 两轮复审）。
- [x] **DOC2** `docs/DESIGN_a_23_sell_position_guard.md`（含 Step 4 两轮复审；§8 T-A23-08 红态已按 DR-1 修正）。
- [x] **DOC3** `docs/IMPL_a_23_sell_position_guard.md`（含 Step 6 两轮复审 + Step 9 读数回填 + DR-2）。
- [x] **DOC4** 本 CHECKLIST（Step 8/9/10 勾选与 ADD 矩阵回填）。
- [x] **DOC5** `docs/PROGRESS.md`：§1.4.1 A-23 行状态翻转 + §3.x 批次记录（E2/红绿/门禁/复审）。
- [x] **DOC6** `CHANGELOG.md`：A-23 一条（Changed），读数与实测一致。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** gateway 超卖零发单：`transport.sent == []`，`_orders` 无该 coid（T-A23-04/09）。
- [x] **X2** ledger 超卖零副作用：现金/持仓/`entries()`/`_seen` 均不变，store 无该 fill（T-A23-01/06/07）。
- [x] **X3** 三入口 fail-closed：`poll` / `ingest_fills` / `start` 回放均抛 `LedgerError`（T-A23-06/07/10）。
- [x] **X4** 合法卖出零回归：精确平仓、容差、部分成交、重复幂等全部通过（T-A23-02/03/05/08/09）。
- [x] **X5** 无新增依赖、无 API 签名变更：`GuardContext`/`SafetyGate`/`FillReport`/`OrderRequest` 零改动；`LedgerError` 复用。
- [x] **X6** store-first 写序未被破坏：守卫在 `append_entries_with_events` 之前，非法 fill 永不落库。
- [x] **X7** 门禁不劣化：全量/collect/mypy/black/lint/lock 读数符合 §5 目标。
- [x] **X8** 文档与代码同提交；行为变更（超卖拒绝 + 进程级 fail-closed + fresh-DB 约束）在 CHANGELOG/IMPL/PROGRESS 明示。读数：commit `9b70e40` 9 文件同提交（+1667/−1；CHANGELOG A-23 条明示行为变更）；CI run `47842382333` 五 job 全绿。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批处置 |
|---|---|---|
| U-A23-1 | ctx vs ledger 双源不一致告警 | 不实现（D2=b）；ledger 为唯一判定源 |
| U-A23-2 | `poll()`/`ingest_fills()` 捕获 + HALT 形态 | 不实现（D4=a）；`LedgerError` 传播 |
| U-A23-3 | 多次部分成交累积正确性 | T-A23-08 覆盖（60/50 拒/40） |
| U-A23-4 | 账本持仓不足时的启动回放 | 运维约束明示（DESIGN §4.4）；T-A23-10 fail-closed |
| U-A23-5 | `_apply_lot` 超卖分支 realized_pnl 收紧 | 不动（守卫后不可达） |
| U-A23-6 | 并发单写者前提 | DESIGN/IMPL 声明；不在测试面展开 |
| O-A23-1 | 在途卖单占用 | 登记不实现（D8） |
| O-A23-2 | T+1 可卖数量（`PositionReport.available`） | 登记不实现（D8） |
| O-A23-3 | Guard 层持仓语义治理 | 登记不实现（D1） |
| O-A23-4 | 期货/融券负持仓语义 | 登记不实现（cash-only 边界） |
| O-A23-5 | `FillRecord.quantity <= 0` 数据异常 | 登记不实现（A-23 只约束正数量超卖） |

---

## 10. Step 8 一致性复审记录

**机械读数（Step 8 前置，主会话采集）**：四文档互引链接 8 处全部可达（RESEARCH↔DESIGN↔IMPL↔CHECKLIST 双向）；关键数字锚点（`3fa32f7` / 1819+1→1829+1 / 1820→1830 / 168·0 / 356→357 / 3 kept / 10 例 / gateway +21 / ledger +6）四文档读数一致；U-A23-1..6 两文档集合一致、O-A23-1..5（DESIGN 新增第 5 项有显式来源 §11 P3-6）；T-A23-01..10 三文档集合一致；13 处源码锚点抽查全成立。

**第一轮（2026-12-07，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 5 P3。核对结论：双向链接与「未写代码、未提交」状态四文档一致且与 `git status` 实证相符；编号对齐（D 决策 / C 改动 / T 用例 / U·O 承接）与数字锚点全部吻合；落码块插入主体逐字一致；契约三要素（`position_insufficient` / `available`+`requested` / `sell exceeds position`）三文档一致；复审记录与正文修订对应；13 处源码锚点（gateway L258/L268/L285/L131-133/L173/L203/L650-668/L413-420/L61-67、ledger L14/L17/L21-26/L110-112/L130-132/L161-164/L298-308、trading_worker L198）抽查无幻觉。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | RESEARCH/DESIGN/IMPL 三处「下游」状态行过时（写「未创建」，实际均已创建） | 三处状态行已更新为「Step 3-4/5-6/7 完成」 |
| P3-2 | IMPL §5 S0 写「仅 3 份文档」，CHECKLIST F5-S0 写「仅 4 份」（后者正确） | IMPL S0 已同步为 4 份 |
| P3-3 | DESIGN §4.1 尾行缺 `# ⑥` 注释、§4.2 `held` 行折三行，与 IMPL/源码呈现不一致（主体逐字一致） | DESIGN 两处代码块已对齐 IMPL/源码版本 |
| P3-4 | RESEARCH §7.2 T-A23-03/04/05 与 DESIGN §8 编号错位（03→04、04→05、05→03）无映射说明 | RESEARCH §7.2 已加「编号映射（Step 3 注）」，声明以 DESIGN §8 为权威 |
| P3-5 | CHECKLIST R4 缺结论形态字样（R2/R3 均写 PASS-WITH-COMMENTS） | R4 已补「两轮 PASS-WITH-COMMENTS」 |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS**（0 P1 / 0 P2 / 0 P3）。第一轮 5 项 P3 逐条判定**全部落回**：三处「下游」状态行更新且 grep 复核「未创建」仅剩 §10 历史记述；S0 文档数两文档一致（4 份）；DESIGN 两处代码块与 IMPL/源码（gateway L259 实含 `# ⑥`）逐字一致；RESEARCH 编号映射注落位且原候选行完整；R4 与 R2/R3 格式齐。新一致性核查无新发现：§10 记录与修订逐条对应无夸大、§13 统计自洽、四文档「未写代码、未提交」一致、CHECKLIST 状态行保留。

**Step 8 结论：第一轮 5 P3 全部处置，第二轮 PASS，P1/P2/P3 清零，机械读数入档。可进 Step 9（TDD 红→绿）。**
---

## 11. Step 10 ADD 取证矩阵（Step 9 预填，Step 10 定稿）

| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 / D1 gateway 拒绝 | G3（T-A23-04/09） | **2/2 passed**；`transport.sent=[]`、`_orders` 无 coid、审计四字段 | pytest 断言 | E2 |
| X2 / D2 ledger 零副作用 | G3（T-A23-01） | **passed**；qty=100、cash=99000、entries=1、store.entries=1 | pytest 断言 + store.entries | E1 |
| X3 / D3 三入口 fail-closed | G3（T-A23-06/07/10） | **3/3 passed**；三入口均 `LedgerError`、store 不增 | pytest 断言 | E2 |
| X4 / D4/D5 合法路径零回归 | G3（T-A23-02/03/05/08/09） | **5/5 passed**（精确/幂等/容差/部分成交） | pytest 断言 | E1 |
| X6 / store-first | 代码读回（守卫位置） | 守卫位于 store append 前 6 行块；diff 与 IMPL §3.2 一致 | ledger.py diff | E3 |
| X7 / D6 门禁 | G1-G11 | **1829+1 / 1830 / 168·0 / 357 / 3 kept / lock 0 / 11·38·8·25·80 / 26 / 28+1** | pytest/mypy/black/lint/lock 日志 | E1 |
| C1-C4 改动落盘 | `git diff --stat` + 文件读回 | **4 修改 + 5 新增**：gateway **+21/−0**、ledger **+6/−0**、CHANGELOG **+1**、PROGRESS **+15/−1**；新测试 **10 例 / 270 行**；4 文档 153/235/482/157 行（**非空行口径**，`Measure-Object -Line`；总行口径为 208/302/588/203，IMPL §1 测试「约 310 行」为总行口径） | 本批 diff | E1 |
| DOC1-DOC6 同步 | DOC1-3/5/6 已落盘；DOC4 待 Step 10 定稿 | **5/6 完成** | `git status` / 文件读回 | E1 |
| 红→绿 | §6 F5-S0..S6 | 红 **8 failed/2 passed** → S2 **8 passed/2 failed** → S3 **10 passed** | 两态读数 | E1 |
| 回退点 | IMPL §4：删除 C1/C2 两处增补 | 两处 hunk 独立可逆；无依赖/数据迁移 | diff 可逆性检查 | E3 |

---

## 12. 提交前异构复审记录（RULE-5）

**（2026-12-07，独立 agent 只读重放，未参与写作，未执行 commit）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 4 P3。

- **ADD 四阶段审计全 PASS**：Phase 0 Spec 质量门（D1-D8 含拒绝方案与理由，约束可机械测试）；Phase 1 完整性（D2 权威源 / D3 store 前守卫 / D4 传播 / D5 reason+审计字段 / D6 双侧容差 / D7 独立测试文件 / D8 非目标零越界全部在 diff 落实）；Phase 2 忠实度（gateway diff 21 行 ↔ IMPL §3.1、ledger diff 6 行 ↔ IMPL §3.2 **机械比对 IDENTICAL**；无静默偏离）；Phase 3 必要性（4 hunk + 5 新文件全部映射 C1-C4/DOC，`git status` 恰 9 路径）；Phase 4 语义（现场核对：ledger 守卫 L131-136 位于 store append L167-168 与内存更新 L172-181 之前、`_seen` L110-112 最前；gateway 预检 L259-279 位于步⑥ L280/`_reserve_flow` L289/`adapter.submit` L306 之前）。
- **E1 门禁重放（全复现一致，含全量）**：目标文件 **10 passed**（0.85s）/ collect **1830** / **全量重放 1829 passed + 1 skipped**（254.64s）/ mypy **168 files 0** / black **357 unchanged** / lint-imports **3 kept 0 broken** / `uv lock --check` exit 0（124 packages）/ 子集 **11/38/8/25**（golden 零 diff）/ NUMBA **80 passed** / P-015 **28 断言 + 1 豁免** exit 0 / p053+p054 **26 passed** / numstat gateway 21/0、ledger 6/0、CHANGELOG 1/0、PROGRESS 15/1。S1/S2 红态为顺序 TDD 历史证据（只读复审不可重放），与 DESIGN §8 预测集合自洽，按记录采信。
- **E3 静态对照**：gateway/ledger diff 与 IMPL §3.1/§3.2 逐字一致；测试 10 用例函数名与 T-A23-01..10 一一对应且文件与 IMPL §3.3 逐字一致；CHANGELOG/PROGRESS/CHECKLIST 读数与实测一致；CHECKLIST X8/DOC4/ADD 待办如实标注；C1/C2 两 hunk 独立可 revert。
- **P3 处置（4 项）**：

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | IMPL §3.5 声明 §1.4.1 翻转形态 `done（…<sha> 待回填）`，实际落盘 `in_progress（…待 Step 10 提交）`——未声明偏离 | IMPL §9 登记 **DR-2**（未提交态 `in_progress` 更准确；提交收口时翻转 done 并回填 sha/CI run） |
| P3-2 | §11 文档行数为非空行口径（153/235/482/157），IMPL §1 测试「约 310 行」为总行口径，两口径并存未声明 | §11 已加口径注（非空行 = `Measure-Object -Line`；总行 208/302/588/203） |
| P3-3 | DESIGN D1③/D2/D3/D6/D7/D8 被拒绝项缺显式「代价」字段 | 接受现状（与仓内 A-05 DESIGN 惯例一致：代价仅决策级标注）；记录不阻断，不改 DESIGN |
| P3-4 | PROGRESS §3.150 复审链 DESIGN 计数「11+5 P3」口径混杂（11 含 P2-1） | 已改为「第一轮 0 P1 / 1 P2 / 10 P3 → 第二轮 0 P1 / 0 P2 / 5 P3」 |

**Step 10 结论：ADD 四阶段全 PASS + E1 全门禁重放一致 + E3 静态对照一致；4 P3 均为文档口径级并已处置。批次就绪待提交（X8/DOC4 收敛待提交后闭环）。**
---

## 13. 验收统计（Step 9 预填，Step 10 定稿）

> 统计口径（RULE-2）：按本文件逐项核对填写；每行 `总数 = 通过 + 失败 + 待办`，总计列求和；禁止事后推算。计数基：文档一致性 = R1-R8 + DOC1-DOC6；功能 = D1-D9；接口 = C1-C4；不变式 = X1-X8；错误处理 = F5-S0..S6；兼容性 = T-C1..T-C4；ADD 审计 = §11 矩阵 10 行。

| 类别 | 总数 | 通过 | 失败 | 待办 |
|---|---|---|---|---|
| 文档一致性 | 14 | 14 | 0 | 0 |
| 功能 | 9 | 9 | 0 | 0 |
| 接口 | 4 | 4 | 0 | 0 |
| 不变式 | 8 | 8 | 0 | 0 |
| 错误处理 | 7 | 7 | 0 | 0 |
| 性能 | 0 | 0 | 0 | 0 |
| 兼容性 | 4 | 4 | 0 | 0 |
| ADD 审计 | 10 | 10 | 0 | 0 |
| **总计** | **56** | **56** | **0** | **0** |

> **Step 7 预填注**：文档一致性已成立 10 项 = R1-R7（四文档 + 三份复审记录齐备、U/O 有处置、基线已记录、工作树干净）+ DOC1-DOC3（RESEARCH/DESIGN/IMPL 落盘）；待办 4 项 = R8（Step 8 复审）+ DOC4-DOC6（CHECKLIST 定稿 / PROGRESS / CHANGELOG）。其余类别在 Step 9-10 逐项回填，不预填通过。
>
> **Step 8 更新（2026-12-07）**：R8 已成立（两轮复审 PASS-WITH-COMMENTS → PASS，见 §10）→ 文档一致性通过 **11** / 待办 **3**（DOC4-DOC6 随 Step 9-10 同提交闭合）。
>
> **Step 9 更新（2026-12-07）**：D1-D9 / C1-C4 / T-A23-01..10 / T-C1..C4 / F5-S0..S6 全部通过；X1-X7 通过（X8 待提交）；DOC5/DOC6 通过、DOC1-DOC3 已含读数回填，仅 DOC4 待 Step 10 定稿；ADD 审计 10 行读数已入 §11 矩阵，待 Step 10 四阶段审计确认。统计收敛 **44 通过 / 0 失败 / 12 待办**。
>
> **Step 10 定稿注（2026-12-07）**：ADD 四阶段审计 + 提交前异构复审（RULE-5）PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3 已处置，§12；E1 含全量重放 1829+1 / 254.64s）；DOC1-DOC6 全部落盘（DOC4 本次定稿），文档一致性 **14/14**；ADD 审计 10 行依据 = §11 矩阵实测读数 + §12 四阶段审计确认。统计收敛 **55 通过 / 0 失败 / 1 待办**——唯一待办 **X8**（文档与代码同提交），待用户提交指令执行后回填 commit sha 与 CI run 闭环。
>
> **批次关闭注（2026-12-07）**：commit `9b70e40`（9 文件，+1667/−1）推送 `origin/master`（`3fa32f7..9b70e40`）；CI run `47842382333` **五 job 全绿**（lock-check 7s / install-check 53s / arch-check 1m6s / test 3.12 3m21s / test 3.11 4m25s，总 4m29s）；X8 闭环，统计收敛 **56/56**。
