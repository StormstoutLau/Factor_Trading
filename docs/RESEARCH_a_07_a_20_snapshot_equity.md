# RESEARCH — A-07 + A-20：只读快照权益估值与公司行为（Step 1）

> **批次**：A-07 + A-20（P2，合批；终审 §6 整改顺序第 5 位）
> **日期**：2026-12-07
> **状态**：Step 1-2 完成（E3 静态取证 + E2 运行时探针 + Step 2 两轮异构复审闭环）；未写任何业务代码、未提交。
> **下游**：[DESIGN](DESIGN_a_07_a_20_snapshot_equity.md)（Step 3-4，已创建）← 本文件
> **基线**：`3263de3`（A-23 关闭提交，工作树干净）；collect **1830**；全量 **1829 passed + 1 skipped**；mypy **168 files 0**；black **357**；lint-imports **3 kept**；`uv lock --check` exit 0。
> **档案位**：T1（services 生产读路径 + 只读 API/WS 契约行为变更，强制完整十步 + 两轮异构复审 + TDD 红绿）。

---

## 0. 结论（先行）

1. **A-20 已 E2 全链实证**：BUY 100 → SPLIT 2:1 后，账本 `Ledger.snapshot()` 持仓 **200**、store 持久化 `corporate_action +100`，而 WS 快照与 `/api/snapshot`、`/api/positions` 均只显示 **100**（仅统计 `kind=="fill"`）。现金分红场景现金重建正确（99050），证明缺陷仅在**持仓数量**，不在现金（§3 L1/L2/L3/W1/A1/A3）。
2. **A-07 已 E2 实证**：同样持仓下 `equity_estimate` 恒等于现金 **99000**，`market_value` 字段不存在，`market` 恒为 `{}`；向 `market_hub` 推送 `last=12.0` 后快照仍无任何变化。按 `cash + Σ(qty×last)` 应为 **101400**（§3 W2/M1/EXPECTED）。
3. **价格缺失被伪装成正常**：持有 100 股且无任何行情时，`degraded=false`、`equity_estimate=99000`，前端无法区分「无持仓」与「有持仓但无价」（§3 W1）。
4. **根因是两份重复重建逻辑**：`ws_hub.snapshot` 与 `api._snapshot` 各维护一份现金/持仓重建；A-20 同时命中两处，A-07 的权益缺失也同时存在于两处（C-A07-01/02、C-A20-02）。仅补两处字面量可止血，但不消除漂移根因。
5. **最新价真值源当前不存在**：`ConnectionHub` 无最新价缓存，只有每连接 `market_q`；且 `orders_hub` 与 `market_hub` 是**两个独立实例**。行情 tick 经 Redis Pub/Sub 进入 `market_hub`，其 tick 字典仅 `{symbol,last,ts}`（帧级 `tick_seq` 未下发到 tick）（C-A07-04/05）。
6. **契约存在冲突需 DESIGN 裁决**：[DESIGN_p054 L427](DESIGN_p054_service_layer.md#L427) 声明 `/api/account` 为「成本口径，非市值」，而终审 A-07 建议 `equity = cash + Σ(qty×last)`；[DESIGN_p054 L398-400](DESIGN_p054_service_layer.md#L398-L400) 又声明 WS 快照应带 `market` 最新价映射（当前实现为空）。本批须显式定义字段语义与兼容口径（D4/D5）。
7. **推荐路线 M-A**（§5）：抽出**单一共享投影函数**（services 层、零第三方依赖）供 WS 与 REST 共用；行情侧在 `ConnectionHub` 增最新价缓存并由调用方注入；持仓聚合纳入 `corporate_action`；账号字段增量式补 `market_value`/`equity` 与缺价标记。否决 M-B（两处字面量补丁）/ M-C（直接复用 `live.ledger`）/ M-D（客户端自算）。
8. **裁决点收敛 D1-D9**（§6），其中 D1（修复路线）/ D2（价格源）/ D3（缺价语义）/ D4（`equity_estimate` 口径）为方案级分叉，Step 3 显式裁决。

---

## 1. 背景与范围

- **来源**：[终审 §2 确认表](REVIEW_framework_audit_final_2026-12-04.md#L45-L58)（A-07/A-20 均 P2 确认）；A-07 详情见[复核 §2](REVIEW_framework_audit_recheck_2026-12-04.md#L111-L117)，A-20 详情见[复核 §3](REVIEW_framework_audit_recheck_2026-12-04.md#L219-L229)；[PROGRESS §1.4.1](PROGRESS.md#L265-L278) 立项 `A-07 | P2 | —`、`A-20 | P2 | A-07`；终审 §6 第 5 位「A-07 + A-20（快照估值与公司行为，合批）」。
- **立项约束**：[PROGRESS L255](PROGRESS.md#L255)「A-20 修复前须补 E2 复现」→ 本文件 §3 已补；A-07 同步做了运行时实证（审计未强制但本批取证更完整）。
- **A-07 范围**：WS `snapshot` 与 REST `/api/snapshot`、`/api/account`、`/api/positions` 的账户权益/市值/最新价映射；缺价标记；WS/REST 读数一致性。
- **A-20 范围**：只读快照持仓重建纳入 `corporate_action` 的股数增量（拆分/送转/配股/反向拆分），并保证与账本 `LedgerSnapshot.positions` 一致。
- **非目标**：`reserved_cash` 持久化（写进程内存预留、只读进程不可见，U-A07-1）；行情陈旧阈值与价格质量分级（U-A07-2）；tick 协议新增 `tick_seq`（D5 裁决，可能登记 O）；期货/融券负持仓语义（A-23 已限定现金账户，不在本批）；`recovery_state` 语义本身不改。
- **证据级别标注**：缺陷事实为 **E3 静态读码**（行号绑定 `3263de3`）+ 本批 **E2 探针**（§3）；外部事实 R1-R4 为 **T1 官方一手**（§4）。

---

## 2. 代码事实（E3，行号基于 HEAD `3263de3`）

### 2.1 A-07 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A07-01** | `ConnectionHub.snapshot` 的现金重建公式正确（`cash -= entry.amount + entry.fee`，对 fill/fee/corporate_action/cash_adjust 均成立），但 `equity_estimate` 直接赋值为 `cash`，无任何持仓市值项；`market` 恒为 `{}`；`degraded` 仅由 `recovery_state == "degraded_positions"` 决定 | [ws_hub.py L119-L153](../services/ws_hub.py#L119-L153)（`equity_estimate` L149、`market` L152） |
| **C-A07-02** | REST `_snapshot` 独立实现同一套重建，`equity_estimate = cash`、`reserved_cash = 0.0`；`/api/snapshot`、`/api/positions`、`/api/account` 三个端点全部代理该函数 | [api.py L219-L242](../services/api.py#L219-L242)、[L273-L283](../services/api.py#L273-L283)、[L306-L312](../services/api.py#L306-L312) |
| **C-A07-03** | DTO 契约：`SnapshotDTO.account` 为无类型 dict，增量字段不破坏 dataclass 形状；WS 快照为普通 dict，同样为增量字段 | [contracts.py L26-L33](../services/contracts.py#L26-L33) |
| **C-A07-04** | `ConnectionHub` 构造与状态中**没有任何最新价缓存**；`broadcast_market` 只把 tick 写入每个连接的 `market_q`（有合并/丢旧），不维护全局 latest。`orders_hub` 与 `market_hub` 在 API 进程中为两个独立实例 | [ws_hub.py L33-L59](../services/ws_hub.py#L33-L59)、[L95-L115](../services/ws_hub.py#L95-L115)、[api_worker.py L154-L172](../services/api_worker.py#L154-L172) |
| **C-A07-05** | 行情 tick 载荷为 `{"symbol","last","ts"}`；`market_subscriber` 逐 tick 调 `broadcast_market(tick)`，帧级 `tick_seq` 未进入 tick；`synthetic` 源保证 `last ≥ 0.01`，但 hub 自身不校验价格 | [market_gateway.py L63-L74](../services/market_gateway.py#L63-L74)、[ws_routes.py L147-L152](../services/ws_routes.py#L147-L152)、[ws_hub.py L95-L115](../services/ws_hub.py#L95-L115) |
| **C-A07-06** | 上游设计契约：WS `snapshot` 应包含 `market: {"600000.SH":{"last":10.5,"ts":...,"tick_seq":88}}`；`/api/account` 标注「成本口径，非市值」 | [DESIGN_p054 L398-L400](DESIGN_p054_service_layer.md#L398-L400)、[L427](DESIGN_p054_service_layer.md#L427) |
| **C-A07-07** | `reserved_cash` 不可从 store 重建：`Ledger.reserve` 从内存 `_cash` 扣减并记入 `_reserves`，但**不写任何 ledger entry**；只读进程从 entries 重建的 `cash` 实际等于 `LedgerSnapshot.cash + reserved_cash`（总现金），`reserved_cash` 无法还原 → 恒 0 是**能力边界**。`equity = cash(总) + Σ市值` 仍成立，但 `cash`/`reserved_cash` 分项语义须在 DESIGN 显式声明 | [ledger.py L66-L72](../live/ledger.py#L66-L72)、[L42-L51](../live/ledger.py#L42-L51)、[ledger_store.py L113-L117](../live/ledger_store.py#L113-L117) |
| **C-A07-08** | 既有测试只断言快照形状/现金水位，不断言市值/权益：G1 只查键集合；J4 **账户侧**只断言 `cash=100000`（orders 侧另断言数量与 coid 前缀，L131-132，与账户字段无关）；P-055 只断言 snapshot 首帧与 market 包装 | [test_p054_ws_protocol.py L34-L40](../tests/test_p054_ws_protocol.py#L34-L40)、[test_p054_end_to_end.py L124-L135](../tests/test_p054_end_to_end.py#L124-L135)、[test_p055_ws.py L140-L148](../tests/test_p055_ws.py#L140-L148) |

### 2.2 A-20 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A20-01** | `LedgerEntry.kind` 取值含 `fill / fee / corporate_action / cash_adjust`；`apply_corporate_action` 写入 `quantity = new_qty - lot.qty`、`amount = -cash_delta`，对拆分/送转产生非零股数增量，对现金分红 quantity=0 | [ledger.py L29-L39](../live/ledger.py#L29-L39)、[L185-L207](../live/ledger.py#L185-L207) |
| **C-A20-02** | store 持久化包含公司行为分录；但 WS 快照与 REST `_snapshot` 的持仓聚合均只统计 `kind == "fill"`，直接丢弃 `corporate_action.quantity` | [ws_hub.py L128-L137](../services/ws_hub.py#L128-L137)、[api.py L228-L234](../services/api.py#L228-L234)、[ledger_store.py L445-L464](../live/ledger_store.py#L445-L464) |
| **C-A20-03** | 账本侧已有**正确语义**：`Ledger.replay` 对 `corporate_action` 的 quantity 增量与 avg_cost 反推均已实现（与 `adjust_position` 等价）；`LedgerSnapshot.positions` 是权威持仓 | [ledger.py L262-L295](../live/ledger.py#L262-L295)、[L233-L239](../live/ledger.py#L233-L239) |
| **C-A20-04** | 架构契约 C3 明确禁止 `services.api / api_worker / ws_routes / ws_hub / market_gateway` **直接导入** `live.ledger`（允许 `live.ledger_store`）→ 不能简单在 services 中调用 `Ledger.replay`，需要共享投影函数或调整分层（本批不弱化契约） | [pyproject.toml L123-L136](../pyproject.toml#L123-L136) |
| **C-A20-05** | 既有公司行为测试只覆盖 `adjust_position` 纯函数与账本分录，**无任何「快照持仓 == 账本持仓」测试**；`Grep "corporate_action" tests/` 仅命中 `test_p053_ledger.py` / `test_p053_corporate_actions.py` | [test_p053_corporate_actions.py L35-L54](../tests/test_p053_corporate_actions.py#L35-L54)、[test_p053_ledger.py L151-L165](../tests/test_p053_ledger.py#L151-L165)；grep（2026-12-07，`3263de3`） |
| **C-A20-06** | 现金重建对公司行为正确（复核结论成立）：`corporate_action.amount = -cash_delta`，快照 `cash -= amount` 即 `cash += cash_delta`；E2 L3 现金分红 99050 实证 | [ledger.py L196-L200](../live/ledger.py#L196-L200)、本文件 §3 L3 |

---

## 3. E2 探针（A-07 + A-20 全链实证，2026-12-07，基线 `3263de3`）

探针脚本：`%TEMP%\a07_probe\probe_a07.py`（仓库外，工作区零污染），`.venv\Scripts\python.exe` + `PYTHONPATH` 运行 **exit 0**。场景：`initial_cash=100000` → `BUY 100@10` → `SPLIT share_ratio=1.0`（2:1 拆分）/ `CASH_DIVIDEND 0.5/股`。

| # | 操作 | 读数 |
|---|---|---|
| **L1** | 账本层（拆分场景）`Ledger.snapshot()` | `cash=99000.0`；`positions=[("AAA",200.0,avg_cost=5.0)]`；`equity_cost_basis=100000.0`（即 `LedgerSnapshot.equity`，成本口径 = cash + Σ(qty×avg_cost) = 99000 + 200×5）→ **账本持仓正确为 200** |
| **L2** | `store.snapshot().entries` | `fill:f1 kind=fill qty=+100 amount=1000 fee=0`；`ca:ca1:AAA kind=corporate_action qty=+100 amount=0 fee=0` → 公司行为**已持久化** |
| **L3** | 账本层（现金分红场景，100 股 × 0.5） | `cash=99050.0`；`positions qty=100 avg_cost=10` → 现金重建路径正确，数量不变 |
| **W1** | `ConnectionHub().snapshot(store)`（拆分后、无行情） | `positions=[{"asset":"AAA","quantity":100.0}]`（**应为 200**）；`account={cash:99000, reserved_cash:0, equity_estimate:99000, as_of:2.0}`；`market={}`；`degraded=false`（**持有 100/200 股却无价，仍报正常**） |
| **M1** | `market_hub.register()` + `market_hub.broadcast_market({"symbol":"AAA","last":12.0,"ts":2.5})` | 连接队列收到 `[{"symbol":"AAA","last":12.0,"ts":2.5}]`；hub 无全局 latest 缓存 |
| **W2** | 推送 tick 后再调 `snapshot` | 持仓仍 **100**；`equity_estimate` 仍 **99000**；`market` 仍 `{}` → 行情与快照**完全未接线** |
| **A1** | `GET /api/snapshot`（`X-API-Key: reader-key-000000`） | `positions qty=100`；`account.equity_estimate=99000`；`degraded=false` → REST 与 WS 同缺陷 |
| **A2** | `GET /api/account` | `{cash:99000, reserved_cash:0, equity_estimate:99000, as_of:2.0}` → 无市值字段 |
| **A3** | `GET /api/positions` | `positions qty=100`（**应为 200**） |
| **W3** | 现金分红场景 `ConnectionHub().snapshot(store2)` | `positions qty=100`（正确）；`cash=99050`（正确）→ A-20 仅影响股数，不影响现金 |
| **EXPECTED** | 两缺陷修复后（`last=12.0`） | `positions_qty=200`；`market_value=2400.0`；`equity=101400.0`；`market={"AAA":{"last":12.0,"ts":2.5}}`；无缺价时 `degraded=false` |

> 与终审 E3 互证：复核 §2「现金重建正确、权益缺市值」与 §3「快照只统计 fill」逐条成立；本探针补足 A-20 立项要求的运行时实证，并覆盖「拆分 + 现金分红」两类公司行为。
> **场景选择理由（E2 合规）**：拆分（quantity 增量正例）覆盖 A-20 主缺陷；现金分红（quantity=0 的公司行为）覆盖「不得误计股数」反例边界；无行情持仓覆盖 A-07 缺价降级边界；`last=12.0` 有行情覆盖权益/市值正例。

---

## 4. 外部事实（来源三层阶梯 + 引用核验）

### 4.1 来源分层

| 来源 | 层级 | 用途 |
|---|---|---|
| Alpaca Trading API — Get Account（官方文档） | T1 官方一手 | 账户权益定义：`equity = cash + long_market_value + short_market_value`（R1） |
| SEC Investor.gov — Stock Split（官方投资者教育） | T1 官方一手 | 拆分使股数增加、股东权益不变（R2） |
| 上海证券交易所《交易规则（2026 年修订）》（上证发〔2026〕41 号） | T1 官方一手 | 权益分派/公积金转增/配股触发除权除息与流通股份变动比例（R3） |
| Interactive Brokers TWS API — EWrapper 参考 | T1 官方一手 | `NetLiquidation` = 总现金 + 股票市值 + 期权/债券市值（R4） |
| 本仓代码/测试/设计文档 + 终审/复核/PROGRESS | T2 仓内实测 | 现状基线与契约（§2） |

### 4.2 引用验证表（F4，≥3 条）

| # | 引用主张 | ID / URL | 验证方式 | 状态 |
|---|---|---|---|---|
| R1 | 账户 `equity` 的官方定义为「Cash + long_market_value + short_market_value」；`portfolio_value` 为「cash + holding positions」 | https://docs.alpaca.markets/us/reference/getaccount-1.md（updatedAt 2026-05-27） | WebFetch 正文（2026-12-07）命中 schema 描述 | ✅ 已验证（T1 命中） |
| R2 | 2:1 拆股后 100 股变 200 股、每股价格减半，股东权益不变 | https://www.investor.gov/introduction-investing/investing-basics/glossary/stock-split | WebFetch 正文（2026-12-07）逐字命中示例 | ✅ 已验证（T1 命中） |
| R3 | 上市证券发生权益分派、公积金转增股本、配股时，交易所于权益登记日次一交易日作除权除息处理；参考价公式含「流通股份变动比例」 | https://www.sse.com.cn/lawandrules/sselawsrules2025/stocks/exchange/c/c_20260424_10816482.shtml（上证发〔2026〕41 号，发布 2026-04-24，生效 2026-07-06） | WebSearch 命中官方页面 §4.3.1/§4.3.2 摘要；WebFetch 仅取到通知页，规则正文在附件 docx 未逐字解析（F3 降级链已记） | ✅ 已验证（T1 官方页面/摘要命中；附件未逐字） |
| R4 | `NetLiquidation`（净清算价值）为总现金 + 股票市值 + 期权市值 + 债券市值 | https://interactivebrokers.github.io/tws-api/interfaceIBApi_1_1EWrapper.html（TWS API v9.72+） | WebSearch 命中官方接口页字段描述 | ✅ 已验证（T1 命中） |

> **F1 来源日期**：读取日统一 2026-12-07；发布日期：R1 `updatedAt 2026-05-27`、R3 发布 2026-04-24 / 生效 2026-07-06、R2/R4 页面未标版本日期（写「无版本日期」）。
> **F2 来源版本**：R3 为 2026 年修订版（上证发〔2026〕41 号）；R4 为 TWS API v9.72+；R1/R2 为官方在线文档（无显式版本号）。
> **F3 降级链**：主通道 WebSearch → 备用 WebFetch；SSE 规则正文位于 docx 附件、WebFetch 未解析 ⇒ 以官方搜索摘要出具，**未回原文逐字**；其余三条均命中正文。无静默跳过。
> **F5 先失败记录**：N/A（Step 1 零代码；Step 9 按 TDD 出具红→绿两读数）。

---

## 5. 方案候选（M-A / M-B / M-C / M-D）

### M-A：共享只读投影函数 + 行情 latest 注入（**推荐**）

- **投影层**：在 services 层新增一个**纯函数**（建议 `services/contracts.py` 或新 `services/account_snapshot.py`，仅 stdlib）：
  - 输入：`entries`（StoreSnapshot.entries）、`initial_cash`、`prices: Mapping[str, float]`（可空）；
  - 输出：`cash`、`positions`（含 `kind in {"fill","corporate_action"}` 的 quantity 聚合）、`market_value`、`equity`、`missing_prices`、`market` 映射；
  - WS `snapshot` 与 REST `_snapshot` 共用该函数，消除双份实现（A-20 的共同根因）。
- **行情层**：`ConnectionHub` 增 `latest: dict[str, dict]`，在 `broadcast_market` 内更新（建议置于 `paused` 短路**之前**：pause 只停推送，不停估值数据摄入，D6）；提供 `latest_prices()` / `latest_ticks()` 只读快照（复制，避免跨线程迭代竞态）。
- **接线层**：`/ws/orders` 从 `app.state.market_hub.latest_prices()` 取价传入 `snapshot_and_stream(..., prices=...)`；REST `_snapshot` 从 `app.state.market_hub` 取价；无 hub/无行情时传空映射（走缺价降级）。
- **A-20**：投影函数按 `kind` 白名单聚合 `fill + corporate_action`；`cash_adjust.quantity` 恒 0 无需特殊分支；`fee` 只影响现金。
- **兼容性**：增量字段（`market_value`/`equity`/`missing_prices`/`market`）；既有 `equity_estimate` 保留但语义按 D4 裁决（建议改为 `cash + market_value`，缺价时数值为已知部分并置标记）。
- **代价**：新增一个纯函数模块 + Hub 缓存 + 两处接线 + 测试；需与 `Ledger.replay` 做等价性测试防语义漂移（C-A20-03 vs C-A20-04 的折中）。**类型引用约束**：分录/持仓类型注解须以 duck-typing 或本地 Protocol 表达，**不得 `import live.ledger` 做类型注解**（C3 禁令覆盖类型导入，arch-check 机械可拦）；Step 3 DESIGN 显式写明该约束。

### M-B：两处字面量补丁（最小改动）

- 在 `ws_hub.snapshot` 与 `api._snapshot` 各自把持仓过滤改为 `kind in {"fill","corporate_action"}`，并各自加 `market_value/equity` 计算与价格参数。
- **否决理由**：A-20 之所以同时命中两处，正是因为两份重建逻辑并存；继续双写会让下一处规则（如 `cash_adjust`、反向拆分、费用口径）再次漂移。测试只能锁当下行为，锁不住「新增第三种分录时两边都忘改」。
- **遗产**：可作为紧急止血的备选，不作为本批设计。

### M-C：直接复用 `Ledger.replay`（语义单源，但违反 C3）

- 让 `snapshot` 调 `Ledger.replay(entries, initial_cash)`，直接拿到账本权威 cash/positions，再叠加市值。
- **否决理由**：C3 契约（[pyproject.toml L123-L136](../pyproject.toml#L123-L136)）禁止 `services.api / ws_hub / ws_routes` **直接导入** `live.ledger`；本批为 P2 修复，不应弱化既有架构门禁。若强行引入，需另立 ADR 并改 import-linter，改动面与风险不成比例。
- **保留价值**：`Ledger.replay` 是投影语义的权威参照；M-A 的共享函数须用等价性测试对齐它（允许间接依赖，不允许直接导入）。

### M-D：客户端自算权益

- 后端保持现状，由前端/监控用 `positions` + `market` 自行计算。
- **否决理由**：① 当前 `market` 恒空，客户端拿不到价；② WS 与 REST 至少两个客户端，重复实现同一会计恒等式；③ `equity_estimate` 是 [DESIGN_p054 L398-400/L427](DESIGN_p054_service_layer.md#L398-L400) 对外契约字段，其消费方为**契约外部**（前端/监控；仓内零直接读取点，全仓 grep 仅两处生产点 L149/L239），口径变更须服务端先行修正而非由外部各自实现；④ 审计明确要求服务端快照给出正确权益。

---

## 6. 候选决策（D1-D9，供 DESIGN 裁决）

| ID | 决策点 | 候选 | 调研倾向 |
|---|---|---|---|
| **D1** | 修复路线 | M-A / M-B / M-C / M-D | **M-A**（共享投影消除双写根因；M-C 触 C3 门禁） |
| **D2** | 最新价真值源 | (a) `ConnectionHub.latest` 缓存，由 `market_hub` 注入（**倾向 a**）；(b) 每次快照从 Redis `GET` 最新行情（引入外部依赖、无键约定）；(c) 由 market gateway 单独持久化（新增写路径与生命周期） | a |
| **D3** | 缺价语义 | (a) 顶层 `degraded` 复用（与 `recovery_state` 混义）；(b) `account.pricing_degraded` + `account.missing_prices` 增量字段，顶层 `degraded` 保持 recovery 语义（**倾向 b**）；(c) `equity`/`equity_estimate` 返回 `None`（破坏数值型消费方） | b |
| **D4** | `equity_estimate` 口径 | (a) 改为市值权益 `cash + Σ(qty×last)`（**倾向 a**，对齐审计与 R1/R4）；(b) 保持成本口径 `cash + Σ(qty×avg_cost)`（对齐 DESIGN_p054 L427）；(c) 保留现值语义（=cash，仅新增 `market_value`，不改旧字段） | a + 新增 `market_value`/`equity`；`equity_estimate` 作为 `equity` 的兼容别名并在 DESIGN 记录口径变更 |
| **D5** | `market` 映射契约 | (a) `{symbol: {last, ts}}`（tick 载荷现状，**倾向 a**）；(b) 追加帧级 `tick_seq` 到 tick（改 market_gateway/subscriber 协议 + 现有断言）；(c) 不实现 `market`（维持 `{}`，与 DESIGN_p054 L398-400 冲突） | a；`tick_seq` 缺口登记 O-A07-2 |
| **D6** | pause 与 latest 缓存 | (a) latest 缓存更新在 `paused` 短路之前（pause 只停推送，**倾向 a**）；(b) 在短路之后（暂停即冻结估值） | a |
| **D7** | A-20 分录白名单 | (a) 显式 `kind in {"fill","corporate_action"}`（**倾向 a**）；(b) 聚合所有非 fee 分录的 quantity（未来新 kind 可能误计） | a |
| **D8** | 共享投影位置与等价性 | (a) `services/contracts.py` 纯函数 + 与 `Ledger.replay` 的混合分录等价性测试（**倾向 a**）；(b) 新 `services/account_snapshot.py`；(c) 新 `live/` 模块并由 services 导入（需评估 C3 意图） | a 或 b（Step 3 定；均须零第三方依赖 + 可被 api/ws_hub 直接导入） |
| **D9** | 文档与契约同步 | CHANGELOG 一条（读路径权益/市值与公司行为）；PROGRESS §3.151 + §1.4.1 状态；DESIGN_p054 L427「成本口径」措辞按 D4 裁定回写；`equity_estimate` 语义变更是否需 ADR 由 Step 3/10 按档案位判定 | 直通 |

---

## 7. 锚点（TA）与测试候选（T-）

### 7.1 改动锚点

| ID | 锚点 | 类型 |
|---|---|---|
| TA-1 | [ws_hub.py L95-L153](../services/ws_hub.py#L95-L153)：`ConnectionHub` 增 latest 缓存；`snapshot` / `snapshot_and_stream` 增 `prices` 参数并调用共享投影 | 修改 |
| TA-2 | [ws_routes.py L45-L58](../services/ws_routes.py#L45-L58)：`/ws/orders` 从 `app.state.market_hub` 注入最新价 | 修改 |
| TA-3 | [api.py L219-L242](../services/api.py#L219-L242)：`_snapshot` 改用共享投影 + `app.state.market_hub` 价格 | 修改 |
| TA-4 | [contracts.py](../services/contracts.py) 或新 `services/account_snapshot.py`：共享投影纯函数（fill + corporate_action；市值/缺价） | 新增/修改 |
| TA-5 | `tests/test_a07_a20_snapshot_equity.py`（新增）：A-07/A-20 红绿用例 | 新增 |
| TA-6 | [DESIGN_p054_service_layer.md L398-L400/L427](DESIGN_p054_service_layer.md#L398-L400)：快照 `market` 与 `/api/account` 口径的契约回写（D4/D5） | 修改 |

### 7.2 测试候选

- **T-A07-01**（E2，红→绿）：WS 快照在有持仓 + 有行情时 `market_value = Σ(qty×last)`、`equity = cash + market_value`、`market` 映射非空。
- **T-A07-02**（E2）：无行情但持仓非空 → `pricing_degraded=true` / `missing_prices` 含该标的；`equity` 为已定价部分或现金口径（按 D3/D4 裁决），不得静默报正常。
- **T-A07-03**（E2）：REST `/api/snapshot`、`/api/account` 与 WS 快照同源同值（含缺价标记）。
- **T-A07-04**（E2）：`market_hub` 未注入 / 空行情 → 不抛异常，走降级路径。
- **T-A07-05**（E2）：`paused=true` 时 tick 不推送给连接，但 latest 缓存仍更新（按 D6 裁决）。
- **T-A20-01**（E1/E2，红→绿）：SPLIT 2:1 后 WS 快照持仓 == `Ledger.snapshot().positions` == 200；REST 同。
- **T-A20-02**（E1）：STOCK_DIVIDEND（share_ratio=0.5）后持仓 150，快照一致。
- **T-A20-03**（E1）：CASH_DIVIDEND 后现金 +50、持仓数量不变（回归锁）。
- **T-A20-04**（E1）：`cash_adjust` / `fee` 分录不产生持仓数量（防白名单误扩）。
- **T-A20-05**（E1）：混合分录（fill + fee + corporate_action + cash_adjust + 反向拆分）下，共享投影结果与 `Ledger.replay` 的 cash/positions 逐项一致（防语义漂移）。

---

## 8. 门禁基线（Step 9 前提，HEAD `3263de3`）

| 门禁 | 基线读数 | 本批预期 |
|---|---|---|
| collect | **1830**（2026-12-07 实测 4.11s） | 1830 + N |
| 全量 pytest（MPLBACKEND=Agg） | **1829 passed + 1 skipped** | 不回归；+N |
| mypy（CI 同款目标） | **168 files 0** | 不变 |
| black | **357 unchanged** | 不变或 +新文件 |
| lint-imports | **3 kept / 0 broken** | 不变（新增 services 纯函数不触 C1/C3） |
| `uv lock --check` | exit 0（124 packages） | 不变（无依赖变更） |
| golden / HM / p060b / a05 子集 | 25 / 8 / 38 / 11 | 不变 |
| NUMBA_DISABLE_JIT 子集 | 80 | 不变 |
| P-015 复放 | 28 断言 + 1 豁免 | 不变 |
| p053/p054 子集 | （Step 9 现场读数） | 不回归 |

---

## 9. 未决（U）与观察（O）

| ID | 事项 | 倾向 |
|---|---|---|
| U-A07-1 | `reserved_cash` 持久化（写进程内存预留、只读 API 不可见） | 本批不实现；登记为能力边界，DESIGN 显式声明 `reserved_cash=0` 的已知含义 |
| U-A07-2 | 行情陈旧阈值（last 有价但 ts 过旧是否仍计入权益） | 本批只做「有/无价」二元降级；陈旧分级登记后续 |
| U-A07-3 | 持仓资产与行情 symbol 命名不一致（如 `600000` vs `600000.SH`） | 依赖既有 symbol 契约；缺价即降级，不做模糊匹配 |
| U-A07-4 | 部分持仓缺价时 `equity` 的数值口径（已知部分 vs 现金下界） | DESIGN 按 D3/D4 明确定义，并在 `missing_prices` 中列全 |
| U-A07-5 | `as_of` 是否需同时给出 `pricing_as_of` | 可增量提供；不改变既有 `as_of` 语义 |
| O-A07-1 | 每持仓 `last` / `market_value` 字段（当前仅账户级） | 登记不实现 |
| O-A07-2 | `market` 映射缺帧级 `tick_seq`（C-A07-05） | 本批不扩 tick 协议；登记观察 |
| O-A07-3 | `/api/account` 与 WS 快照权益字段长期一致性校验 | 由共享投影 + 同一测试覆盖；不新增运行时校验 |
| O-A20-1 | 反向拆分（负 quantity 增量）与零持仓公司行为 | 白名单聚合天然覆盖；测试补边界 |

---

## 10. Step 2 复审记录

**第一轮（2026-12-07，独立 agent，未参与写作，只读复审，反证式核验）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 3 P3。核验结论：基线 HEAD `3263de3` 确认；C-A07-01..08 / C-A20-01..06 逐条打开源文件核对全部成立（含 `degraded` L143 仅由 recovery_state 决定、C3 `allow_indirect_imports=true`「直接导入」措辞准确、grep `corporate_action` tests/ 两文件复证）；E2 探针独立重放 **exit 0**，11 项读数与 §3 表逐条一致、数学自洽（99000/200/5.0/2400/101400/99050）；F1/F2/F3/F5 形态齐备、R3 降级链如实、无「已验证无解析记录」行；编号连续、§0↔§5/§6/§9 交叉引用一致、全部文档锚点可达；§8 门禁读数与 PROGRESS L4117/L4129 逐项一致；§10 未预填通过。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | C-A07-08「J4 只断言 `cash=100000`」字面不完整：J4 还断言 orders 数量与 coid 前缀（L131-132） | 已改：限定为「**账户侧**只断言 cash（orders 侧另断言数量与 coid 前缀，与账户字段无关）」；核心主张（不断言市值/权益）不变 |
| P3-2 | M-D 否决理由③「既有消费方无法自动修正」缺仓内证据：全仓 grep `equity_estimate` 仅两处生产点、零读取点 | 已改：改为「`equity_estimate` 是 DESIGN_p054 对外契约字段，消费方为**契约外部**（仓内零直接读取点，grep 仅 L149/L239 两处生产点），口径变更须服务端先行修正」；M-D 否决结论不变 |
| P3-3 | M-A 共享投影未显式说明对分录类型的引用方式：不得 `import live.ledger` 做类型注解（C3 覆盖类型导入，arch-check 可拦） | 已改：M-A 代价段补「类型引用约束」（duck-typing / 本地 Protocol，禁类型导入），并指向 Step 3 DESIGN 显式写明 |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS**——0 P1 / 0 P2 / 0 P3。第一轮 3 项 P3 逐条判定**全部落回**：C-A07-08「账户侧」限定准确（L131-132 实证）且「不断言市值/权益」核心主张未削弱；M-D ③ 契约外部消费方表述与 grep 实测（两处生产点、零读取点）一致；M-A 类型引用约束技术依据准确（import-linter AST 扫描对 `TYPE_CHECKING` 守卫内导入同样可拦，「C3 覆盖类型导入」成立；arch-check 为 CI job 名指称一致）。§10 第一轮记录与处置表忠实无夸大；其余九节逐行比对无误改，编号/锚点/门禁读数全部维持，代码行号锚点仍绑定 HEAD `3263de3` 有效。1 项附带观察（不列缺陷）：C-A07-08 原括注「（无持仓场景）」随修订消失，属信息微减、锚点 L124-135 仍可达，不构成失实。

**Step 2 闭环：两轮复审 P1/P2 清零，可进 Step 3（DESIGN）。**
