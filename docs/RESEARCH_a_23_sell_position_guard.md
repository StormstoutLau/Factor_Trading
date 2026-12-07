# RESEARCH — A-23：卖出持仓校验（Step 1-2）

> **批次**：A-23（P2 卖出无持仓校验，终审新增）
> **日期**：2026-12-07
> **状态**：Step 1-2 完成（复审见 §10）；未写任何代码、未提交。
> **下游**：[DESIGN](DESIGN_a_23_sell_position_guard.md)（Step 3-4 完成）← 本文件
> **基线**：`3fa32f7`（A-03+A-04 关闭提交）；全量 1819 passed + 1 skipped；collect 1820；mypy 168 files 0；black 356；lint-imports 3 kept；`uv lock --check` exit 0。
> **档案位**：T1（实盘交易写路径 + 账本契约，强制完整十步 + 两轮异构复审 + TDD 红绿）。

---

## 0. 结论（先行）

1. **缺陷已 E2 全链实证**：`SELL > 持仓` 在 gateway 被原样受理（`accepted=True, reasons=[]`），fill 入账后持仓变 **-50**、`equity` 虚增 **150**（`_apply_lot` 对多卖的 50 股照计 realized_pnl）；非法 fill **已持久化**（store 含 `fill:s1 -150`），`Ledger.resume` 崩溃恢复同样复现负持仓（§3 G1-G3）。
2. **三层防线皆缺失**（终审口径逐条复核成立）：`gateway.submit` 无 SELL 持仓预检（C-A23-01）；Guard 层 11 个 Guard 无一读 `GuardContext.current_positions`，且 `_refresh_ctx` 只刷新计数不刷新持仓（C-A23-02/03）；`Ledger.apply_fill` SELL 分支无不变量，`_apply_lot` 允许负数量（C-A23-04）。
3. **监管与券商层面本应拦截该类委托**（R1：证监会令 204 号「证券账户内的证券不足的，不得接受其卖出委托」；R3：中证协委托代理协议必备条款第十四条券商审查义务；R4：深交所标准拒单代码 20062/20063）——但 `mock`/`terminal` 适配器与崩溃恢复回放不受券商风控约束，账本契约必须自带硬不变量。
4. **生产面收敛**：`gateway.submit` 无生产调用方（订单经 Terminal CSV 外部进入，C-A23-10）；`gateway.poll()` 是唯一生产回报路径，且 trading_worker 主循环**无 try/except**（C-A23-09）→ 账本硬守卫必须在 store append **之前**（store-first 保证非法 fill 不落库），fail-closed 后果形态为 D4 裁决。
5. **推荐路线 M-A（双层防线）**（§5）：`gateway.submit` SELL 预检（权威持仓源取 `ledger.snapshot()`，D2）+ `Ledger.apply_fill` 硬不变量（`LedgerError`，store append 之前，D3）；否决 M-B（仅 Guard 层）/ M-C（仅 ledger 单层）/ M-D（实盘夹紧）。
6. **后测侧已有对照防线**（P-031 D3 `_clamp_sell_quantity` trim + tracker 负持仓一致性错误，C-A23-07）；实盘 fail-closed 拒绝与后测 trim 的语义差异须 DESIGN 显式声明。在途卖单占用与 T+1 可卖口径（R2）超出本批最小修复，登记 O（§9）。
7. **裁决点收敛 D1-D8**（§6），D1（修复路线）/ D2（权威持仓源）/ D3（硬不变量形态）/ D4（fail-closed 后果）为方案级分叉，Step 3 显式裁决。

---

## 1. 背景与范围

- **来源**：[终审](REVIEW_framework_audit_final_2026-12-04.md#L100-L110) §A-23（P2，关联 P2-3）；[PROGRESS §1.4.1](PROGRESS.md#L281) 立项 `A-23 | P2 | — | pending`；终审 §6 建议整改顺序第 4 位「独立小批」。前置：A-03+A-04 已关闭（`3fa32f7`），本批无阻塞依赖。
- **立项约束**：[PROGRESS L255](PROGRESS.md#L255)「A-23 修复前须补 E2 复现」→ §3 探针已补。
- **A-23 范围**：`gateway.submit` SELL 持仓预检 + `Ledger.apply_fill` 负持仓硬不变量 + 对应测试（红绿）。
- **非目标**：在途卖单占用台账（O-A23-1）、T+1 可卖数量口径（O-A23-2）、Guard 层新增 PositionGuard（M-B 路线若被否决则非目标）、期货/融券通道（实盘 `start()` 强制 cash 账户 + 拒 `SELL_SHORT`，C-A23-08，不在范围）。
- **证据级别标注**：缺陷本身终审 E3 静态读码；本批 Step 1 已补 **E2 探针全链实证**（§3，终审硬性要求）；外部规则 R1-R4 为 T1 官方一手（§4）。

---

## 2. 代码事实（E3）

| ID | 事实 | 证据 |
|---|---|---|
| **C-A23-01** | `submit` 前置检查链（①halt → ②calendar → ③capability+rate → ④pre_trade_check → ⑤coid → ⑥reserve → ⑦flow → ⑧adapter）中，③ 仅拒 `SELL_SHORT`/`BUY_TO_COVER`（raise `CapabilityError("cash account cannot short (D15)")`），⑥ 仅 `side == "BUY"` 调 `ledger.reserve`；**SELL 无任何持仓校验** | [gateway.py L227-228](../live/gateway.py#L227-L228)、[L259-266](../live/gateway.py#L259-L266) |
| **C-A23-02** | `pre_trade_check` 顺序 kill → circuit → rate → guard（任一阻断即返回）；`_refresh_ctx` 仅刷新 `daily_order_count`/`daily_cancel_count`，**不刷新持仓字段**——`ctx.current_positions` 为调用方传入的陈旧值，不能作权威真值 | [safety_gate.py L154-184](../live/safety_gate.py#L154-L184)、[L302-308](../live/safety_gate.py#L302-L308) |
| **C-A23-03** | `GuardContext.current_positions` 仅 L40 定义、L592 由回测 helper `create_guard_context_from_engine` 填充；`live/` 下零读取；11 个 Guard（MaxPosition/Cooldown/Drawdown/SymbolWhitelist/Turnover/MinCash/MaxOrderValue/PriceBand/IndustryExposure/OrderRate/SelfTrade）无一使用该字段 | [guard_pipeline.py L40](../core/guard_pipeline.py#L40)、[L592](../core/guard_pipeline.py#L592)；全仓 grep `current_positions`（2026-12-07） |
| **C-A23-04** | `apply_fill` SELL 分支仅 `cash += qty*price; cash -= fee`，无持仓校验；`_apply_lot` 卖出分支 `qty = lot.quantity + signed_qty` 允许负值，realized_pnl 按全部卖出量计算（超卖部分照计盈利） | [ledger.py L130-132](../live/ledger.py#L130-L132)、[L298-308](../live/ledger.py#L298-L308) |
| **C-A23-05** | store-first 写序：`store.append_entries_with_events`（单事务，L161-164）发生在内存 position 更新（L169-174）**之前**→ 负持仓守卫必须前置到 store append 之前，否则非法 fill 先落库再崩，恢复后仍为负 | [ledger.py L161-174](../live/ledger.py#L161-L174) |
| **C-A23-06** | 全部 fill 入口统一收敛 `_apply_fill` → `ledger.apply_fill`：`poll()` / `ingest_fills()` / `start()` 启动恢复 `_run_query(query_trades, replay="trades")`；`_apply_fill` 不捕获 `LedgerError`；重复 fill 由 `_seen`（canonical `fill:{fill_key}`，L110）在最前返回 False | [gateway.py L413-420](../live/gateway.py#L413-L420)、[L171-177](../live/gateway.py#L171-L177)、[ledger.py L110-111](../live/ledger.py#L110-L111) |
| **C-A23-07** | 后测侧已有对照防线：`_clamp_sell_quantity` 按 `max(position,0)` 夹紧卖出量（blocked/trimmed 失败计数，P-031 D3）；`PositionTracker.validate` 对负持仓报一致性错误（`allow_negative_stock=False` 默认，`BacktestConfig.allows_short()` 控制） | [multi_strategy_engine.py L385-394](../agents/multi_strategy_engine.py#L385-L394)、[L455-461](../agents/multi_strategy_engine.py#L455-L461)、[tracker.py L714-715](../core/tracker.py#L714-L715)、[config.py L529](../core/config.py#L529) |
| **C-A23-08** | `gateway.start()` 强制 `account_level == "cash"`（否则 `CapabilityError`），加上 ③ 拒 `SELL_SHORT` → **实盘无合法负持仓场景**，「SELL ≤ 持仓」约束对全部实盘品种成立 | [gateway.py L131-133](../live/gateway.py#L131-L133) |
| **C-A23-09** | 生产回报主循环 `run_main_loop` 对 `gateway.poll()` **无 try/except**（仅 `_safe_patrol` 包 reconcile）→ 账本硬守卫抛 `LedgerError` 将沿 poll 传播终止 worker 进程；配合 store-first（C-A23-05），非法 fill 未落库、重启恢复干净状态，fail-closed 语义自洽但为进程级 | [trading_worker.py L192-204](../services/trading_worker.py#L192-L204)、[L163-167](../services/trading_worker.py#L163-L167) |
| **C-A23-10** | `gateway.submit` 无生产调用方：全仓 grep 仅 `tests/test_p05*.py` 调用；生产 worker 经 `TerminalChannelAdapter`（orders.csv）外部报单，`assemble` 组装的 relay/consumer 不触 submit 路径 | 全仓 grep `gateway.(submit\|poll)\(`（2026-12-07，HEAD `3fa32f7`）：生产命中仅 [trading_worker.py L198](../services/trading_worker.py#L198) 的 `poll()` |
| **C-A23-11** | 既有 live 测试无超卖用例：`test_p053_ledger.py` 三处 SELL（L71/L80/L90，40/100/40+fee）均在持仓内；`test_p05*.py` 其余 `"SELL"` 命中均为 Guard ctx 构造（test_p052）/期货 split_reversal 断言（test_p050）/后测 parity 比较（test_p059）；gateway 层无 SELL 提交测试；修复为纯增量，TDD 红态可干净构造 | [test_p053_ledger.py L71-L90](../tests/test_p053_ledger.py#L71-L90)；grep `"SELL"` tests/test_p05*.py（2026-12-07，HEAD `3fa32f7`） |

---

## 3. E2 探针（超卖负持仓全链实证，2026-12-07，基线 `3fa32f7`）

探针脚本：`%TEMP%\a23_probe\probe_a23.py`（仓库外，工作区零污染），`.venv\Scripts\python.exe` + `PYTHONPATH` 运行 **exit 0**，读数逐条如下。

| # | 操作 | 读数 |
|---|---|---|
| **L1** | Ledger 层：`BUY 100@10` → `SELL 150@11`（initial_cash=100000） | `positions: qty=-50, avg_cost=10, realized=150`（**多计 50 股盈利**）；`cash=100650, equity=100150`（自 100000 虚增 150）；entries：`fill:b1 +100` / `fill:s1 -1650` |
| **L2** | `Ledger.replay(entries, initial_cash=100000)` | 逐位复现：`cash=100650, positions qty=-50` → 回放路径同样产生负持仓 |
| **G1** | Gateway 层：账本预置 100 股（`ingest_fills` BUY 100@10），`ctx.current_positions={"AAA":100}`，`OrderIntent(target=-50,current=100)` → `submit(SELL 150@11)`（探针管线为空 `GuardPipeline([])`） | **`accepted=True, state="A"(PENDING_NEW), reasons=[]`**——pre_trade_check 全放行（11 Guard 无一读持仓为 C-A23-03 静态事实，非本次运行时证据），adapter 未发单前零拦截 |
| **G2** | 注入 `Frame("fill", SELL 150@11)` → `gateway.poll()` | `applied=1`；`positions: qty=-50, realized=150`；`cash=100650, equity=100150` → 生产回报路径真实落负持仓 |
| **G3** | `store.entries()` + `Ledger.resume` | store 持久化 `["fill:b1",100.0], ["fill:s1",-150.0]`；resume 重建 `positions qty=-50, cash=100650` → **非法状态已持久化且崩溃恢复可复现** |

> 与终审 E3 互证：终审三证据（gateway L259-266 / guard L40+L592 / ledger L130-132+L298-308）逐条成立；本探针补足立项要求的**运行时实证**（含持久化与崩溃恢复两形态，此前审计未覆盖）。

---

## 4. 外部事实（来源三层阶梯 + 引用核验）

### 4.1 来源分层

| 来源 | 层级 | 用途 |
|---|---|---|
| 《证券经纪业务管理办法》（证监会令第 204 号，2023，国务院公报） | T1 官方一手 | 卖出委托证券足额义务（R1） |
| 《上海证券交易所交易规则（2026 年修订）》3.1.4（sse.com.cn） | T1 官方一手 | 交收前不得卖出/回转交易例外（R2） |
| 《证券交易委托代理协议必备条款》第十四条（中国证券业协会） | T1 官方一手 | 券商审查与拒单义务（R3） |
| 《深圳证券交易所委托申报拒绝原因代码表》Ver1.02（szse.com.cn） | T1 官方一手 | 持仓超限标准拒单代码（R4） |
| 本仓代码/测试现状 + 终审/立项文档 | T2 仓内实测 | 现状基线 |

### 4.2 引用验证表（F4，≥3 条）

| # | 引用主张 | 验证方式 | 结果 |
|---|---|---|---|
| R1 | 「投资者资金账户内的资金不足的，不得接受其买入委托；**投资者证券账户内的证券不足的，不得接受其卖出委托**」 | WebSearch gov.cn《证券经纪业务管理办法》原文（2026-12-07） | ✅ 公报正文条款命中 |
| R2 | 「投资者买入的证券，在交收前不得卖出，但实行回转交易的除外」→ 持仓 ≠ 可卖（T+1 口径）是交易所规则层的独立约束 | WebSearch sse.com.cn 交易规则 2026 修订 §3.1.4（2026-12-07） | ✅ 条文命中；仅作 O-A23-2 依据，不入本批范围 |
| R3 | 券商对委托「账户内证券是否充足」负有审查义务，不足时按规定拒绝卖出委托 | WebSearch sac.net.cn 必备条款第十四条（2026-12-07） | ✅ 条文命中 |
| R4 | 深交所标准拒单原因码含「持仓超限」（20062/20063） | WebSearch szse.com.cn 代码表 Ver1.02（2026-12-07） | ✅ 表项命中 |

> 四条来源层级均为 T1 官方一手；验证方式为 WebSearch 命中官方站点正文/表格原文，抓取日期统一 2026-12-07。R2 的用途边界已显式声明（仅支撑 O 登记项）。

---

## 5. 方案候选（M-A / M-B / M-C / M-D）

### M-A：双层防线——gateway 预检 + ledger 硬不变量（**推荐**）

- **第一层（submit 预检）**：`gateway.submit` 在 `pre_trade_check` 之后、adapter 发单之前增加 SELL 检查：权威持仓源取 `ledger.snapshot()`（D2），`sell_qty > position_qty + _EPS` 即拒绝 `SubmitResult(False, ..., reasons=("position_insufficient",))` 并写 `AUDIT_ORDER action="rejected"` 审计；fail-fast 不发单、不耗流控预算槽。
- **第二层（ledger 硬不变量）**：`apply_fill` SELL 分支在 store append 之前校验 `position_qty - fill_qty >= -_EPS`，违反即 raise `LedgerError`（D3）；守住全部入口（poll / ingest_fills / 启动恢复回放），非法 fill 永不落库（C-A23-05 写序保证）。
- 兼容性：既有测试 SELL 均在持仓内（C-A23-11）→ 零回归面；`_seen` 重复检查在最前（L110），重复 fill 回放不会误触发守卫。
- 代价：两处改动 + 两层测试；fail-closed 后果（worker 进程级）需 D4 显式声明。

### M-B：仅 Guard 层——新增 PositionGuard 读 `ctx.current_positions`

- **否决理由**：① `ctx.current_positions` 是调用方传入的陈旧快照（C-A23-02 `_refresh_ctx` 不刷新持仓），权威性缺失；② Guard 只覆盖 `submit → pre_trade_check` 单一通道，`ingest_fills` / 启动恢复回放直连 `ledger.apply_fill`（C-A23-06），Guard 完全旁路；③ 11 Guard 均不读该字段的现状本身说明 live 侧 Guard 上下文契约尚未建立，为 A-23 单点新建 Guard 层契约改动面不成比例。
- 遗产：Guard 层持仓语义治理登记 O-A23-3。

### M-C：仅 ledger 单层——只加硬不变量，gateway 不预检

- **否决理由**：拒单延迟到 fill 才发生——订单已受理（accepted=True、已审计 accepted、可能已耗流控槽），超卖在「已受理」状态暴露，审计语义与后测 P-031 D3（提交前夹紧/拦截）错位；submit 侧缺 fail-fast 语义。
- 附注：M-C 单独用仍能守住账本完整性（fill 不落库），可作为 M-A 第二层的独立回归目标。

### M-D：实盘夹紧——SELL 按 `min(qty, position)` trim（对齐后测）

- **否决理由**：实盘 fail-closed 原则（safety_gate D-G2：Guard 异常即阻断）下，**静默修改订单数量**属危险语义——实际成交与委托意图不一致，策略层对账失真；后测 trim 有 `oversell_blocked/trimmed` 显式计数与设计文档背书，实盘无此机制支撑。

---

## 6. 候选决策（D1-D8，供 DESIGN 裁决）

| ID | 决策点 | 候选 | 调研倾向 |
|---|---|---|---|
| **D1** | 修复路线 | M-A / M-B / M-C / M-D | **M-A**（§5：双层防御深度，两层各有独立回归价值） |
| **D2** | gateway 权威持仓源 | (a) `ctx.current_positions`（调用方传入，已证陈旧）；(b) `self._ledger.snapshot()` 权威真值（**倾向 b**：账本是实盘持仓唯一真值源，`_reserves` 仅 BUY 现金无卖占用的口径简单明确）；(c) (b) + 双源不一致时额外拒绝/告警 | b（c 的差异告警与 reconcile 职责重叠，登记观察） |
| **D3** | ledger 硬不变量形态 | (a) `apply_fill` SELL 分支守卫，store append 之前 raise `LedgerError`（**倾向 a**）；(b) `_apply_lot` 内守卫（纯函数，调用方含 `replay`，回放历史非法数据会二次崩）；(c) `snapshot()` 断言（只读层，不改写路径，无拦截力） | a |
| **D4** | fail-closed 后果形态 | (a) 保持传播：`LedgerError` 在 `poll()` 与 `ingest_fills()` 两入口均不捕获——worker 主循环终止（C-A23-09；store-first 保证重启恢复干净，与 `daemon_thread_dead` 同为进程级 fail-closed）；(b) 两入口捕获 → 写审计 + `HALT` 通道（进程存活但停机）；(c) 捕获降级继续 | **a 本批最小**（(b) 需 poll/ingest 层新增通道处置契约，改动面膨胀；登记 U-A23-2） |
| **D5** | 预检拒绝语义与 reason code | reasons=（`"position_insufficient"`，）；审计 `AUDIT_ORDER action="rejected" reason="position_insufficient"`；插桩点在 `pre_trade_check` 之后、`_reserve_flow`/adapter 之前（本地拒绝不耗槽，对齐 P-054 D9 既有原则）；`request.side` 大写契约由 `_validate_args`（submit 首行调用，[L203/L657](../live/gateway.py#L650-L668)）前置强制——预检以 `request.side == "SELL"` 判定继承该契约 | 直通 |
| **D6** | EPS 容差与边界 | `qty > position + _EPS` 拒绝（`_EPS=1e-9` 沿用 ledger 既有）；SELL 精确等于持仓 → 放行（平仓合法）；position=0 或无持仓 → 拒绝 | 直通 |
| **D7** | 文档同步 | CHANGELOG 一条（live 卖出持仓校验）；PROGRESS §3.x 工作记录 + §1.4.1 状态翻转；账本契约变更记入 DECISIONS（是否新开 ADR 由 Step 5/10 按档案位定） | 直通 |
| **D8** | 在途卖单占用 / T+1 可卖口径 | 本批不实现（O-A23-1/O-A23-2）；实盘券商层有第二次拦截（R3/R4），gateway 预检取「总持仓」口径为下界防线 | 直通 |

---

## 7. 锚点（TA）与测试候选（T-）

### 7.1 改动锚点

| ID | 锚点 | 类型 |
|---|---|---|
| TA-1 | [gateway.py](../live/gateway.py#L237-L266) `submit` 步④与步⑤之间插入 SELL 预检（D5 插桩点） | 修改 |
| TA-2 | [ledger.py](../live/ledger.py#L128-L165) `apply_fill` SELL 分支 store append 之前插入硬守卫（D3=a） | 修改 |
| TA-3 | [tests/test_p053_ledger.py](../tests/test_p053_ledger.py) 账本层超卖用例 | 修改 |
| TA-4 | [tests/test_p053_end_to_end.py](../tests/test_p053_end_to_end.py) gateway 预检用例（含审计与 adapter 零调用断言） | 修改 |
| TA-5 | [docs/CHANGELOG.md](CHANGELOG.md) / [docs/PROGRESS.md](PROGRESS.md)（D7） | 修改 |

### 7.2 测试/门禁候选

> **编号映射（Step 3 注）**：DESIGN §8 落地时对候选重排并扩充为 10 例（T-A23-01..10）——本节 T-A23-03（gateway 超卖拒绝）→ DESIGN T-A23-04、T-A23-04（gateway 精确平仓）→ DESIGN T-A23-05、T-A23-05（重复 fill 幂等）→ DESIGN T-A23-03；01/02/06 同号同义。以 DESIGN §8 编号为权威。

- **T-A23-01**（E1，红→绿）：ledger `SELL > 持仓` → `LedgerError`，且 `store.entries()` 不含该 fill（store-first 前置守卫实证）。
- **T-A23-02**（E1）：`SELL == 持仓` 精确平仓 → 允许；position=0 SELL → 拒绝（D6 边界）。
- **T-A23-03**（E2，红→绿）：gateway `submit(SELL > 持仓)` → `accepted=False, reasons=("position_insufficient",)`；`AUDIT_ORDER action="rejected"`；adapter `transport.sent` 为空（零发单）；不耗流控槽。
- **T-A23-04**（E2）：gateway `SELL == 持仓` → `accepted=True` 全链正常（防过拦）。
- **T-A23-05**（E1）：重复 fill 回放幂等不回归（`_seen` 先于守卫，C-A23-06）。
- **T-A23-06**（E2，按 D4 裁决）：`poll()` 收到超卖 fill → `LedgerError` 传播（红态断言 worker 崩溃语义）或捕获处置形态。

---

## 8. 门禁基线（Step 9 前提，HEAD `3fa32f7`）

| 门禁 | 基线读数 | 本批预期 |
|---|---|---|
| 全量 pytest（MPLBACKEND=Agg） | **1819 passed + 1 skipped** | 不回归；+N（T-A23-01..06 新增） |
| collect | **1820** | 1820 + N |
| mypy（CI 同款目标） | **168 files 0** | 不变 |
| black | **356 unchanged** | 不变 |
| lint-imports | **3 kept / 0 broken** | 不变 |
| `uv lock --check` | exit 0 | 不变（无依赖变更） |
| golden / HM / p060b / a05 子集 | 25 / 8 / 38 / 11 | 不变 |
| NUMBA_DISABLE_JIT 子集 | 80 | 不变 |
| P-015 复放 | 28 断言 + 1 豁免 | 不变 |
| p053/p054 live 子集 | （Step 9 现场读数） | 不回归 |

---

## 9. 未决（U）与观察（O）

| ID | 事项 | 倾向 |
|---|---|---|
| U-A23-1 | D2(c) 双源不一致（ctx vs ledger）是否需要显式拒绝/告警 | 与 reconcile 职责重叠，登记不做；DESIGN 论证一句即可 |
| U-A23-2 | D4(b) `poll()`/`ingest_fills()` 两入口捕获 + HALT 通道的运维形态（进程存活停机 vs 进程退出） | 本批 D4=a；如 Step 9 实测崩溃恢复路径受损再升级 |
| U-A23-3 | 部分成交/多次部分卖出下守卫累积正确性（每笔 fill 独立校验当时快照，理论上安全） | DESIGN 以一节论证 + 用例覆盖 |
| U-A23-4 | fresh-DB 边界：store 全新（空 entries）+ 账户已有存量持仓 + 启动恢复回放今日 SELL 成交 → 硬守卫误伤合法 fill | DESIGN 显式裁决（候选：启动种子持仓 / 文档声明 fresh-DB 须空仓起跑） |
| U-A23-5 | `_apply_lot` 超卖分支的 realized_pnl 多计语义在硬守卫落地后不可达，是否顺带收紧纯函数 | 保守不动（M-D 否决同理；`replay` 仍消费该分支语义） |
| U-A23-6 | 并发模型前提：生产面 submit 无调用方（C-A23-10）+ fill 唯一生产入口为 poll 主循环串行（C-A23-09/10）→ 单写者成立；DESIGN 显式声明该前提，测试面并发交错属 O | DESIGN 声明一句 |
| O-A23-1 | 在途卖单占用（available = position − pending_sell；连续两笔超卖单可各自通过预检，由第二层兜底） | 登记不实现 |
| O-A23-2 | T+1 可卖数量口径（R2 交收约束；`PositionReport.available` 字段已存在未消费） | 登记不实现 |
| O-A23-3 | Guard 层持仓语义治理（PositionGuard / ctx 契约建立） | 独立批次候选 |
| O-A23-4 | 期货/融券通道的负持仓合法语义（D15 现金账户边界之外） | 记录不实现 |

---

## 10. Step 2 复审记录

**第一轮（2026-12-07，独立 agent，未参与写作，只读复审）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 3 P3。核验结论：基线 HEAD `3fa32f7` 确认；C-A23-01..11 逐条打开源文件核对全部成立（含 11 Guard 计数与 `live/` 零读取 grep 复证、store-first 写序 L161-174、poll 无 try/except L198）；§3 数学自洽（cash 99000+1650=100650、realized (11−10)×150=150、equity 100650−500=100150 与 snapshot 口径 L49-51 一致）；编号连续、§0↔§5/§6/§9 交叉引用与终审/PROGRESS 锚点对齐。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | §3 G1「11 Guard 全放行」表述过强：探针管线为空 `GuardPipeline([])`，11 Guard 部分是静态推断非运行时证据 | 已改：标注探针空管线，并注明「11 Guard 无一读持仓为 C-A23-03 静态事实，非本次运行时证据」 |
| P3-2 | C-A23-11 证据列 grep 字面量 `side="SELL"`「仅 9 处」不可复现（原 9 处为双 pattern 并集）；「40/100 两例」实为三处 SELL 调用 | 已改：三处 SELL（40/100/40+fee）+ 其余命中归类（ctx 构造/期货断言/parity 比较），grep 范围与日期标注 |
| P3-3 | D4 仅分析 `poll()`：`ingest_fills`（Terminal 回填入口）同样直达 `apply_fill` 未单列处置；并发单写者前提与 `request.side` 大写契约未显式声明 | 已改：D4 补两入口同处置 + U-A23-2 指向；D5 补 side 契约注（`_validate_args` submit 首行前置强制）；§9 新增 U-A23-6 并发前提 |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 1 P3。第一轮 3 项 P3 逐条判定**全部落回**：G1 空管线标注与 C-A23-03 自洽；C-A23-11 三处 SELL 经源码核对成立且 grep 字面量可复现；D4 两入口、D5 side 契约（`_validate_args` L203/L657 经核准确）、U-A23-6 编号连续 U-A23-1..6；§10 记录无夸大；全文重扫 §0/§1/§4/§5/§7/§8 未被误改、表格完整、交叉引用全部存在。1 项残留 P3 已处置：

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-4 | U-A23-2 行仍写「D4(b) `poll()` 捕获」，与 D4(b) 修订后的「两入口捕获」口径不一致 | 已改：U-A23-2 同步为「`poll()`/`ingest_fills()` 两入口捕获 + HALT 通道」 |

**Step 2 闭环：两轮复审 P1/P2 清零，可进 Step 3（DESIGN）。**
