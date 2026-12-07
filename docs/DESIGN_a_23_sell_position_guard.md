# DESIGN — A-23：卖出持仓校验（Step 3-4）

> **批次**：A-23（P2 现金账户卖出无持仓校验）
> **日期**：2026-12-07
> **上游**：[RESEARCH](RESEARCH_a_23_sell_position_guard.md)（Step 2 两轮复审 PASS-WITH-COMMENTS，P1/P2 清零）
> **下游**：[IMPL](IMPL_a_23_sell_position_guard.md)（Step 5-6 完成）← 本文件
> **基线**：`3fa32f7`；全量 1819+1 / collect 1820 / mypy 168·0 / black 356 / lint 3 kept / uv lock exit 0
> **状态**：Step 3-4 完成（复审见 §11）；未写代码、未提交。

---

## 1. 目标与非目标

### 1.1 目标

1. **gateway 预检（第一层）**：`submit` 对 `side == "SELL"` 以 `ledger.snapshot()` 为权威持仓源做 fail-closed 校验；超卖返回 `SubmitResult(False, ..., reasons=("position_insufficient",))`，不生成发单、不耗 flow 预算、写 `AUDIT_ORDER action="rejected"` 审计。
2. **ledger 硬不变量（第二层）**：`Ledger.apply_fill` SELL 分支在 store append **之前**校验「卖出量 ≤ 当前持仓」，违反即 `raise LedgerError`；覆盖 `poll` / `ingest_fills` / 启动恢复回放全部入口，非法 fill 永不落库。
3. **回归保护（T1）**：新增 `tests/test_a23_sell_position_guard.py` 10 例（红→绿两读数入 IMPL §9），lock 住双层防线的边界（精确平仓放行、零持仓拒绝、容差、重复 fill 幂等、部分成交累积、两入口传播、启动回放 fail-closed）。
4. **文档同步**：CHANGELOG 一条；PROGRESS §3.x 工作记录 + §1.4.1 A-23 状态翻转。

### 1.2 非目标

- 在途卖单占用台账（O-A23-1）、T+1 可卖数量口径（O-A23-2）、Guard 层 PositionGuard / ctx 契约（O-A23-3）、期货/融券负持仓语义（O-A23-4）。
- 不改 `_apply_lot` 的 realized_pnl/avg_cost 语义（U-A23-5）；不改 `replay`/`resume` 对历史分录的重建行为。
- 不新增依赖、不新增运行时模块、不改 `GuardContext` 字段与 `SafetyGate` 决策链。

---

## 2. 依据与职责边界

| 依据 | 用途 |
|---|---|
| [RESEARCH §2](RESEARCH_a_23_sell_position_guard.md) C-A23-01..11 | 三层防线缺失事实、store-first 写序、生产调用面 |
| [RESEARCH §3](RESEARCH_a_23_sell_position_guard.md) L1/L2/G1/G2/G3 | E2 全链实证（负持仓、落库、崩溃恢复复现） |
| [RESEARCH §5/§6](RESEARCH_a_23_sell_position_guard.md) M-A / D1-D8 | 方案与裁决输入 |
| [终审 §A-23](REVIEW_framework_audit_final_2026-12-04.md#L100-L110) | 审计口径与建议（gateway 预检 + ledger 守卫 + 超卖被拒测试） |
| [证监会令 204 号 / 中证协协议条款 / 深交所拒单码](RESEARCH_a_23_sell_position_guard.md) R1/R3/R4 | 「证券不足不得接受卖出委托」的监管定性 |

**职责边界**：只改 `live/gateway.py` 的 `submit` 拒绝路径与 `live/ledger.py` 的 `apply_fill` SELL 分支；测试新增一个文件；文档三处。**不改** `core/ guard_pipeline.py`、`live/safety_gate.py`、`live/orders.py`、`services/` 的任何代码。

---

## 3. 决策（D1-D8）

| ID | 决策 | 采纳 | 被拒绝替代方案 + 理由 + 代价 |
|---|---|---|---|
| **D1** | 修复路线 | **M-A 双层**：gateway 预检（快速拒绝、零发单）+ ledger 硬不变量（全入口兜底） | ① **M-B 仅 Guard 层**：`ctx.current_positions` 为调用方陈旧快照（`_refresh_ctx` 不刷新持仓），且 `ingest_fills`/启动回放直连 ledger 旁路 Guard → 无法覆盖主风险路径；代价=若将来建立 Guard 持仓契约可再补（O-A23-3）<br>② **M-C 仅 ledger**：超卖在「已受理」后才暴露，submit 语义与后测 P-031 D3 前置拦截错位 → 拒绝；代价=无（M-A 已含此层）<br>③ **M-D 实盘夹紧**：静默改单量与 fail-closed 原则冲突（实盘无 `oversell_trimmed` 审计机制）→ 拒绝 |
| **D2** | gateway 权威持仓源 | `self._ledger.snapshot().positions`（账本为实盘唯一真值源；`ctx.current_positions` 仅作参考不参与判定） | ① `ctx.current_positions`：调用方传入、可陈旧（C-A23-02），且与 `OrderIntent.current_quantity` 存在双写不一致风险 → 拒绝；② 双源不一致额外拒绝/告警：与 `reconcile` 职责重叠，告警噪声不可控 → 拒绝（U-A23-1） |
| **D3** | ledger 守卫形态 | `apply_fill` SELL 分支内、store append 之前 `raise LedgerError`（`_seen` 重复检查之后） | ① `_apply_lot` 内守卫：纯函数被 `replay` 复用，历史库回放会二次崩溃且无法区分「写入拒绝」与「回放兼容」→ 拒绝；② `snapshot()` 只读断言：无拦截力 → 拒绝；③ 返回 False 静默丢弃：调用方无法区分「重复」与「非法」，审计缺失 → 拒绝 |
| **D4** | fail-closed 后果 | (a) **传播**：`poll()` / `ingest_fills()` 均不捕获 `LedgerError`；worker 主循环终止（`main` 的 `finally` 执行 `shutdown` 后进程退出）；store-first 保证重启后无非法分录 | ① `poll()` 捕获 → 审计 + `HALT`：需新增通道停机契约、测试面扩大（U-A23-2）→ 本批拒绝；② 捕获降级继续：违反 fail-closed → 拒绝。代价=脏 fill 到达时进程退出，需运维重启（重启后账本干净） |
| **D5** | 预检插入点与拒绝语义 | 插入点：`coid` 生成（步⑤）之后、`BUY reserve`（步⑥）之前；`reasons=("position_insufficient",)`；`AUDIT_ORDER action="rejected"` 带 `reason/available/requested`；不发单、不耗 flow 预算 | ① 插在 `pre_trade_check`（步④）之前：`coid` 未生成，审计 ref 为空或需前移 coid 生成（步序注释全改）→ 拒绝；② 插在步⑥⑦之后：已耗 flow 槽位、语义上「本地拒绝不耗槽」被破坏（P-054 D9）→ 拒绝。代价=风控 rate 槽在步④已记（既有语义：风控准入先于执行前置校验），审计呈现「risk allowed + order rejected」两层语义，DESIGN 显式声明（§4.3） |
| **D6** | 边界与容差 | `qty > held + 1e-9` 拒绝（网关与 `_validate_args` 同款字面量；ledger 用 `_EPS`）；`qty == held` 放行（精确平仓）；`held == 0` 或缺省 → 任意正 SELL 拒绝 | 使用 `>=`：会把精确平仓误杀（合法清零）→ 拒绝；用相对容差（按持仓比例）：无依据、放大误差 → 拒绝 |
| **D7** | 测试载体 | **新增** `tests/test_a23_sell_position_guard.py`（10 例），不改既有测试文件 | ① 追加到 `test_p053_ledger.py` / `test_p053_end_to_end.py`（RESEARCH TA-3/TA-4 原方案）：会改动两组测试 docstring 用例计数、审计批次与 P-053 批次证据链混档 → 拒绝；② 新增 scripts/ 脚本：单测即可覆盖 → 拒绝。**偏离说明**：本决策取代 RESEARCH TA-3/TA-4 的「修改」形态，对齐 A-01/A-02/A-05 批次「独立测试文件」惯例 |
| **D8** | 在途卖单 / T+1 | 本批不实现；gateway 预检取「总持仓」口径作为**下界防线**，第二层 ledger 守卫兜底 | ① `_pending_sell` 台账：需新增生命周期（submit/ack/reject/cancel/fill/recovery）与持久化，本批膨胀 → 登记 O-A23-1；② `PositionReport.available`：Mock/Terminal 不可靠且查询有延迟 → 登记 O-A23-2 |

> **编号映射（对 RESEARCH §6）**：本设计 D1-D6、D8 与 RESEARCH D1-D6、D8 同义；RESEARCH D7（文档同步）已并入本设计 §1.1 目标 4（文档同步），本设计 D7 为新增的「测试载体」决策（对齐 A-01/A-02/A-05 独立测试文件惯例）。

---

## 4. 实施细节

### 4.1 gateway SELL 预检（`live/gateway.py`）

插入位置：[gateway.py L258](../live/gateway.py#L258) `request = replace(request, client_order_id=coid)` 之后、[L259](../live/gateway.py#L259) `if request.side == "BUY":` 之前。

```python
        request = replace(request, client_order_id=coid)
        # A-23：现金账户卖出不得超过账本持仓（fail-closed；D15 无合法负持仓）
        if request.side == "SELL":
            held = {p.asset: p.quantity for p in self._ledger.snapshot().positions}.get(
                request.asset, 0.0
            )
            if request.quantity > held + 1e-9:
                self._audit(
                    EventType.AUDIT_ORDER,
                    coid,
                    "rejected",
                    reason="position_insufficient",
                    available=held,
                    requested=request.quantity,
                    ts=ts,
                )
                return SubmitResult(
                    False,
                    coid,
                    OrderState.REJECTED,
                    reasons=("position_insufficient",),
                )
        if request.side == "BUY":  # ⑥
            base_price = request.price if request.price is not None else ctx.price
            ...
```

要点：

1. **只读快照**：`snapshot()` 返回 `LedgerSnapshot`，其 `.positions` 为 `tuple[PositionLot,...]`（ledger L43-51/L227-233）；构造一次 `asset → qty` 字典后取单标的；无副作用、无预留变更。
2. **零发单**：插入点在 `_reserve_flow`（步⑦）与 `adapter.submit`（步⑧）之前，`transport.sent` 必为空。
3. **不耗 flow 槽**：`_reserve_flow` 未被调用；对齐 P-054 D9「本地拒绝不耗槽」。
4. **审计**：`_audit` 复用 `build_audit_payload`，`client_order_id=coid` 保证可关联；`available/requested` 为数值型证据字段。
5. **不传 `decision`**：`pre_trade_check` 已 allowed，`SubmitResult.decision` 保持 `None`（风控允许 ≠ 执行允许）。

### 4.2 Ledger 硬不变量（`live/ledger.py`）

插入位置：[ledger.py L130](../live/ledger.py#L130) `else:`（SELL 分支）内，现金计算之前。

```python
        else:
            held = self._positions.get(fill.asset, PositionLot(fill.asset, 0.0, 0.0)).quantity
            if fill.quantity > held + _EPS:
                raise LedgerError(
                    f"sell exceeds position {fill.asset}: "
                    f"hold {held:.6f} < sell {fill.quantity:.6f}"
                )
            cash += fill.quantity * fill.price  # 现金变动 = −amount（卖出 amount<0，F-I3）
            cash -= fill.fee
```

要点：

1. **顺序保证（C-A23-05）**：守卫位于计算段，早于 `store.append_entries_with_events`（L161-164）与内存持仓更新（L169-174）——非法 fill 既不落库也不改内存。
2. **幂等优先（C-A23-06）**：`_seen` 重复检查在函数最前（L110-111），同一 fill 重放返回 `False` 而非抛错；守卫不破坏 resume 幂等。
3. **不校验 side/quantity 正负**：`side` 域校验已有（L113-114）；`quantity <= 0` 属数据异常另案（登记 O-A23-5），不在 A-23 范围。
4. **`replay`/`resume` 不设防**：对**已持久化**分录的重建保持现状（D3）；修复后新分录不可再产生负持仓，历史库若已含非法分录不在本批迁移范围（§7 R-4）。
5. **`_apply_lot` 不动**：超卖分支在 `apply_fill` 路径不可达；`replay` 仍按原语义消费（U-A23-5）。

### 4.3 拒绝语义与审计契约

| 层 | 触发 | 行为 | 审计 | 落库 |
|---|---|---|---|---|
| gateway 预检 | `submit(SELL)` 且 `qty > held + 1e-9` | `SubmitResult(accepted=False, state=REJECTED, reasons=("position_insufficient",))`；adapter 零调用 | `AUDIT_ORDER` / `action="rejected"` / `reason="position_insufficient"` / `available` / `requested` | 不写订单（`_orders` 无该 coid）、无 outbox 事件 |
| ledger 守卫 | 任一入口的 SELL fill 超持仓 | `raise LedgerError` | 无（异常路径；由调用方/进程边界处理，D4=a） | 不写分录、不改内存 |

语义声明（D5 代价）：`pre_trade_check` 在步④已记录一次风控 rate 槽并写 `risk_decision allowed=True`；随后执行层拒绝。该「风控准入 → 执行拒绝」两层结构为既有语义（BUY 现金不足在步⑥ `reserve` 抛 `LedgerError` 同样发生在风控准入之后），本批不改变 `SafetyGate` 记账。

### 4.4 边界语义

| 场景 | 行为 |
|---|---|
| `SELL qty == 持仓` | 放行；持仓归零、`avg_cost=0`、realized 按全额计（既有 `_apply_lot`） |
| `SELL` 零持仓 / 未持仓标的 | 拒绝（gateway）或 `LedgerError`（ledger） |
| 浮点尾差 `qty = held + 1e-10` | 放行（`_EPS=1e-9` 容差） |
| 公司行为后卖出 | 以事发后 `snapshot()` 数量为准（`apply_corporate_action` 已更新内存/库） |
| 期货/期权 `asset_type` | 统一按「SELL ≤ 持仓」校验（cash-only 通道，C-A23-08） |
| 重复 fill | `_seen` 先命中返回 `False`，不触发守卫 |
| 并发 submit（在途卖单） | 两层防线不跟踪在途卖单（D8/O-A23-1）；单读者快照 + 单写者前提（U-A23-6），第二层保证账本不脏 |
| 启动恢复回放 SELL 但账本持仓不足（fresh DB/未完整持久化/回报乱序） | **可能失败**（U-A23-4）：`LedgerError` → `start()` 失败。运维约束：启动恢复前账本须已有对应持仓（空仓起跑或先导入建仓分录） |

### 4.5 fail-closed 后果与恢复

```
broker 回报超卖 fill
  → gateway.poll() / ingest_fills()
    → ledger.apply_fill() 守卫 raise LedgerError
      → 非法 fill 未落库（store-first 未执行）、内存未变
        → poll 传播 → run_main_loop 抛出 → main finally: shutdown() → 进程退出（非零）
          → 重启：store 无非法分录，账本恢复到上一合法状态
```

- `services/trading_worker.py` 主循环对 `poll()` 无捕获（C-A23-09），`main` 的 `finally` 执行 `shutdown`（[trading_worker.py L298-318](../services/trading_worker.py#L298-L318)）——进程级 fail-closed，与 `daemon_thread_dead` 同级。
- **不新增** HALT/审计路径（D4=a）；如需「进程存活停机」形态登记 U-A23-2。

---

## 5. 接口与契约

| 契约 | 内容 |
|---|---|
| `TradingGateway.submit` | `SELL` 超卖返回 `accepted=False`、`state=OrderState.REJECTED`、`reasons=("position_insufficient",)`；不调用 adapter；`client_order_id` 为确定性 coid |
| `Ledger.apply_fill` | SELL 超卖 `raise LedgerError`；失败时 `cash`/`positions`/`entries()`/`_seen` 均不变；重复 fill 仍返回 `False` |
| 审计 | `EventType.AUDIT_ORDER` 新增 `action="rejected"` 的 `reason="position_insufficient"` 实例；字段 `available`/`requested` |
| 既有 API | 函数签名、`GuardContext`、`SafetyGate`、`FillReport`、`OrderRequest` 零改动 |
| 错误类型 | 复用 `live.ledger.LedgerError`（无新异常类） |

---

## 6. 数据流

```
外部报单 (orders.csv) ── TerminalChannelAdapter ──┐
                                                  ▼
策略/测试 ──→ gateway.submit(SELL)
               ├─ 步①-④ 既有检查（halt/session/capability/rate/风控）
               ├─ 步⑤ coid 生成
               ├─ [A-23 预检] qty > ledger.snapshot().positions[asset] + 1e-9
               │     └─ 是 → SubmitResult(False, position_insufficient) + AUDIT_ORDER rejected
               ├─ 步⑥⑦⑧（BUY reserve / flow / adapter）  ← 仅合法 SELL 到达
               └─ ack 审计

broker 回报 fill ──→ gateway.poll() / ingest_fills() / start() 回放
                        └─ ledger.apply_fill
                             ├─ _seen 重复 → False
                             ├─ [A-23 守卫] SELL qty > hold + _EPS
                             │     └─ 是 → raise LedgerError（store 未写、内存未改；D4=a 传播）
                             └─ store 单事务 → 内存更新 → True
```

---

## 7. 风险与缓解

| ID | 风险 | 概率 | 缓解 |
|---|---|---|---|
| R-1 | gateway 预检误杀合法卖出（浮点尾差/公司行为后） | 低 | `_EPS` 容差 + 精确平仓用例 T-A23-02/05；容差用例 T-A23-09；公司行为以事发后快照为准 |
| R-2 | ledger 守卫误伤启动恢复回放（fresh DB + 存量持仓 / 当日成交未完整持久化 / SELL 回报先于 BUY） | 中 | §4.4 运维约束显式声明；`start()` 失败为 fail-closed（优于静默负持仓）；T-A23-10 以「账本持仓不足 + SELL 回放」类形态锁定（三种触发变体同路径）；登记 U-A23-4 |
| R-3 | 超卖 fill 导致 worker 进程退出 | 低（券商侧本应拒单，R1/R3/R4） | D4=a 显式接受；store-first 保证重启干净；日志可定位（LedgerError 消息含 asset/hold/sell） |
| R-4 | 历史库已含负持仓分录（修复前写入） | 低（未发布） | `replay/resume` 不改语义；如需清洗另案迁移，本批不处理 |
| R-5 | 预检持仓快照与并发 fill 交错（读到旧快照） | 低 | 单写者前提（U-A23-6）；即使预检放行，第二层 ledger 守卫兜底 |
| R-6 | `_validate_args` 与预检的 side 契约不一致（大小写/别侧） | 低 | `_validate_args` 为 submit 首行且强制 `request.side == intent.action`（L657），预检只逐字比较 `"SELL"`（D5 注） |
| R-7 | black/mypy 回归 | 低 | 新增代码 ≤2 处函数内分支；mypy 目标不含 `tests/`（CI L46）；Step 9 全量门禁复验 |

---

## 8. 测试设计（`tests/test_a23_sell_position_guard.py`，10 例）

测试夹具：复用 `test_p053_end_to_end.py` 的 `_make_gateway` 形态（`EventLog` + `SafetyGate(GuardPipeline([]))` + `SqliteLedgerStore` + `Ledger` + `MockChannelAdapter(FakeTransport)` + `TradingGateway`）。本地 helper：

- `_seed_buy(ledger, qty=100.0, price=10.0)`：`ledger.apply_fill(FillRecord(...BUY...))`（不经 outbox，便于断言空事件）。
- `_sell_intent(qty)`：`OrderIntent(asset="AAA", asset_type="stock", target_quantity=0.0, current_quantity=qty)` → `trade_quantity=-qty`、`action="SELL"`，满足 `_validate_args`。
- `_sell_ctx(qty)`：`GuardContext(action="SELL", symbol="AAA", quantity=qty, price=11.0, order_value=qty*11.0, current_positions={"AAA": qty}, ...)`——`ctx` 持仓仅为「调用方声称值」，判定源为 ledger（D2）。
- `_sell_request(qty)`：`OrderRequest(asset="AAA", side="SELL", quantity=qty, price=11.0, ...)`。

账本落库断言用 `ledger.attach_store(store)` 直连（不调用 `gateway.start()`，避免启动 `reconcile` 对空 `query_positions` 的干扰）；T-A23-10 例外（专门验证 `start()` 回放）。每个用例末尾 `store.close()`（Windows 句柄卫生，沿用既有 live 测试惯例）。

| ID | 用例 | 断言 | 红态读数（Step 9 记录） |
|---|---|---|---|
| **T-A23-01** | ledger：BUY 100 → SELL 150 | `pytest.raises(LedgerError, match="sell exceeds position")`；`cash=99000`、`qty=100`、`entries()` 仅 BUY、`_seen` 不含 sell key；随后 SELL 100 成功（证明无脏状态） | 现状：不抛错，qty=-50、cash=100650 |
| **T-A23-02** | ledger：精确平仓 + 零持仓 | `SELL 100` 后 `qty=0, avg_cost=0, realized=100`；零持仓 `SELL 1` → `LedgerError` | 现状：零持仓卖出得 qty=-1（不抛错） |
| **T-A23-03** | ledger：重复 fill 幂等 | BUY 100 → SELL 100 → 再次同 key SELL 100 返回 `False`、不抛错、`entries()` 不增 | 现状：返回 False（幂等已成立，作为防回归锁） |
| **T-A23-04** | gateway：SELL 150（账本 100） | `accepted is False`、`state is OrderState.REJECTED`、`reasons == ("position_insufficient",)`；`transport.sent == []`；`result.client_order_id not in gateway._orders`；`store.load_orders() == []`、`store.pending_outbox() == []`、`store.entries()` 仅建仓 1 条；`AUDIT_ORDER` 仅 `action="rejected"` 且 `reason="position_insufficient"`、`available=100.0`、`requested=150.0`；账本 `qty=100` 不变 | 现状：accepted=True、transport.sent 长度 1 |
| **T-A23-05** | gateway：SELL 100（精确） | `accepted is True`；注入 fill `SELL 100@11` → `poll()` 入账 1 条，`qty=0`、`cash=100100` | 现状：通过（防过拦锁） |
| **T-A23-06** | `poll()` 超卖 fill | 账本 100，注入 broker `fill SELL 150` → `pytest.raises(LedgerError)`；`store.entries()` 数量不变、`qty=100`、`cash=99000` | 现状：不抛错，qty=-50 落库 |
| **T-A23-07** | `ingest_fills()` 超卖 fill | 直接 `ingest_fills([FillReport SELL 150])` → `pytest.raises(LedgerError)`；store 不变 | 现状：不抛错，qty=-50 落库 |
| **T-A23-08** | ledger：部分成交累积 | BUY 100 → `SELL 60`（qty=40）→ `SELL 50` → `LedgerError`（qty 仍 40）→ `SELL 40`（qty=0） | 现状：`pytest.raises` 未抛错（`DID NOT RAISE`）即中止，此时 qty=-10；SELL 40 不执行 |
| **T-A23-09** | gateway 零持仓 + 容差 | 零持仓 `submit(SELL 1)` → `accepted=False`、`reasons=("position_insufficient",)`；ledger：BUY 100 后 `SELL 100+1e-10` 放行且终态 `qty=0`（`_EPS` 归零） | 现状：gateway 接受零持仓卖单；容差分支本就通过 |
| **T-A23-10** | 启动回放 fail-closed | 空账本 + `adapter.query_trades = lambda *, day: [FillReport(SELL 150)]`（实例级替换，签名含 `day` 关键字）→ `gateway.start()` `pytest.raises(LedgerError)`；`store.entries() == []` | 现状：start 成功且 qty=-150（随后 reconcile 失配） |

> 覆盖说明：公司行为后卖出不单列——gateway 每次读 `snapshot()`、ledger 以 `apply_corporate_action` 更新后的同一持仓为判定源，更新正确性由既有 `test_p053_ledger` 公司行为用例保护。flow 槽不耗为结构性保证（预检位于 `_reserve_flow` 之前），测试以「adapter 零调用 + 零订单/零 outbox 落库」间接锁定。

**红→绿设计（Step 9 TDD）**：

- **S1 红**：先落测试文件 → `pytest tests/test_a23_sell_position_guard.py -q`：预期 **8 failed / 2 passed**（T-A23-03/05 为防回归锁本就通过；T-A23-01/02/04/06/07/08/09/10 失败），记录失败断言原文。
- **S2 绿（ledger）**：落 §4.2 守卫 → T-A23-01/02/03/05/06/07/08/10 绿（8 条；T-A23-04（超卖拒绝）/09（零持仓拒绝）因缺 §4.1 预检仍红 2 条）。
- **S3 绿（gateway）**：落 §4.1 预检 → 10/10 绿。
- **S4 全量**：`1819 + 10 = 1829 passed + 1 skipped`；collect `1820 + 10 = 1830`；black `356 + 1 = 357`（新增测试文件）；mypy 168 files 0 不变（CI 目标不含 `tests/`）；lint-imports 3 kept、`uv lock --check` exit 0 不变。

---

## 9. ADR-0010 三问

1. **放哪层？** 执行层（`live/gateway.py`）+ 账本层（`live/ledger.py`）；不新增模块、不新增依赖、不触碰 Guard/服务层。
2. **激活条件？** 恒定激活：每次 `submit(SELL)` 与每次 SELL `apply_fill` 线性执行一次字典查找/O(持仓数) 快照，无配置开关、无后台线程。
3. **未激活副作用 = 0？** 是。合法 SELL（持仓足额）路径行为逐位不变（仅多一次快照读取）；BUY/公司行为/现金调整路径零改动。

---

## 10. 未决与观察承接

| ID | 事项 | 本批处置 |
|---|---|---|
| U-A23-1 | ctx vs ledger 双源不一致告警 | 不实现（D2=b）；ledger 为唯一判定源 |
| U-A23-2 | `poll()`/`ingest_fills()` 捕获 + HALT 形态 | 不实现（D4=a）；LedgerError 传播 |
| U-A23-3 | 多次部分成交累积正确性 | 已验证：T-A23-08 以「BUY 100 → SELL 60 → SELL 50(拒) → SELL 40」覆盖多笔累积；每笔 fill 独立校验当时快照，归纳成立 |
| U-A23-4 | 账本持仓不足时的启动回放 | 触发面：fresh DB + 存量持仓、当日成交未完整持久化、或 SELL 回报先于 BUY 回报；§4.4 运维约束显式声明（空仓起跑或先导入建仓分录）；`start()` fail-closed（R-2/T-A23-10） |
| U-A23-5 | `_apply_lot` 超卖分支 realized_pnl 收紧 | 不动（D3 边界） |
| U-A23-6 | 并发单写者前提 | 本设计显式声明（§4.4/R-5）；生产面 submit 无调用方 + poll 单线程（C-A23-09/10） |
| O-A23-1 | 在途卖单占用（`_pending_sell`） | 登记不实现（D8） |
| O-A23-2 | T+1 可卖数量（`PositionReport.available`） | 登记不实现（D8） |
| O-A23-3 | Guard 层持仓语义治理 | 登记不实现（D1） |
| O-A23-4 | 期货/融券负持仓语义 | 登记不实现（cash-only 边界） |
| O-A23-5 | `FillRecord.quantity <= 0`（零/负数量 SELL 会绕过正向守卫并反向加仓） | 登记不实现（数据异常另案；A-23 只约束正数量超卖） |

---

## 11. Step 4 复审记录

**第一轮（2026-12-07，独立 agent，未参与写作，只读复审）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 10 P3。核验结论：§4.1/§4.2 插入点、`SubmitResult` 字段、`_audit` 数值字段、`EventType`/`OrderState` 导入、`PositionLot`/`_EPS` 引用与源码一致，代码骨架可直接落地；设计与 RESEARCH D1-D6/D8 一致。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | §4.1 要点 1 称 `snapshot()` 返回 `tuple[PositionLot,...]`，实际返回 `LedgerSnapshot`（`.positions` 才是 tuple） | 已改：注明 `snapshot() → LedgerSnapshot`，`.positions` 为 tuple（ledger L43-51/L227-233） |
| P3-1 | 本设计 D7（测试载体）与 RESEARCH D7（文档同步）编号语义错位，未显式说明 | 已加「编号映射」注：D1-D6/D8 同义；RESEARCH D7 并入 §1.1 目标 4（文档同步），本设计 D7 为新增测试载体决策 |
| P3-2 | §8 S4 称「其余门禁读数不变」，但新增测试文件使 black 356→357 | 已改：black 357（+1 新文件）；mypy 168 不变（CI 目标不含 tests） |
| P3-3 | 测试夹具缺 SELL 场景 `OrderIntent`/`GuardContext` 构造，沿用 BUY 夹具会触发 `_validate_args` ValueError | 已补 `_sell_intent/_sell_ctx/_sell_request` helper 定义（`target=0,current=qty → action=SELL`） |
| P3-4 | U-A23-3 声称部分成交被覆盖，实际无多笔用例 | 已新增 T-A23-08（60+50 拒+40）并同步 U-A23-3 |
| P3-5 | T-A23-04 未断言 `available/requested`、`_orders`、outbox/订单落库与 flow 槽 | 已补审计数值字段、`_orders`、`load_orders/pending_outbox/entries` 断言；flow 槽以结构性保证 + 零发单/零落库间接锁定（§8 覆盖说明） |
| P3-6 | §4.2 引用不存在的 O 编号（quantity≤0） | 已登记 O-A23-5 并回指 |
| P3-7 | §8 S2 绿态集合漏 T-A23-05（本就绿） | 已改：S2 后 8 绿（含 05），仅 04/09 红 |
| P3-8 | 未覆盖 gateway 零持仓、浮点容差、启动回放失败、公司行为后卖出 | 已新增 T-A23-09（零持仓+容差）、T-A23-10（start 回放 fail-closed）；公司行为以既有 T3 用例 + 同一快照判定说明（§8 覆盖说明） |
| P3-9 | U-A23-4 触发面过窄（仅 fresh DB） | 已扩为「fresh DB / 未完整持久化 / 回报乱序」，同步 §4.4 与 R-2 |
| P3-10 | 测试夹具未说明 `store.close()` | 已补：每例末尾 `store.close()`（Windows 句柄卫生） |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 5 P3。第一轮 11 项中 10 项判定落回，1 项落回失准（编号映射误称并入 §10，而 §10 无文档同步行）；10 例测试设计的 S1（8 failed/2 passed）、S2（8 绿/2 红）、S4（1829+1 / collect 1830 / black 357）算术全部自洽；T-A23-10 的 `start()` 回放路径与实例级 monkeypatch 可行。5 项残留 P3 均为交叉引用/签名细节，已全部处置：

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-11 | §3 D7 仍写「7 例」，与全文 10 例不一致 | 已改 D7 为「10 例」 |
| P3-12 | §7 R-1 交叉引用错误：精确平仓应为 T-A23-02/05（04 是超卖拒绝），容差为 T-A23-09 | 已改 R-1 引用 |
| P3-13 | 编号映射与 §11 P3-1 误称 RESEARCH D7 并入 §10（实际无文档同步行） | 已改为「并入 §1.1 目标 4（文档同步）」 |
| P3-14 | T-A23-10 未注明 `query_trades(day=day)` 的调用签名，无参 lambda 会 TypeError | 已补 `lambda *, day: [...]` 实例级替换说明 |
| P3-15 | R-2 称 T-A23-10 覆盖全部三种触发变体，实际只锁「账本持仓不足 + SELL 回放」类形态 | 已改为「类形态锁定（三种触发变体同路径）」并保留 U-A23-4 运维约束 |

**Step 4 闭环：两轮复审 P1/P2 清零，第二轮 5 项 P3 修正后全文交叉引用自查无残留，可进 Step 5（IMPL）。**
