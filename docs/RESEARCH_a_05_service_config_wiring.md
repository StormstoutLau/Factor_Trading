# RESEARCH — A-05 服务配置贯通（bus / loop / settings）

> **批次**：A-05（架构审计 P2；来源 [REVIEW_framework_audit_2026-12-04 §A-05](REVIEW_framework_audit_2026-12-04.md#L96) + [终审确认](REVIEW_framework_audit_final_2026-12-04.md#L43)）
> **日期**：2026-12-06
> **基线**：`6a4e197`（A-02 批次关闭）；collect **1812**（本 Step 复跑）；service 子集（relay_consumer + p060b bus + e2e）**25 passed**（本 Step 复跑）；全量 **1811 passed + 1 skipped**（A-02 收口读数）。
> **下游**：[DESIGN](DESIGN_a_05_service_config_wiring.md) / [IMPL](IMPL_a_05_service_config_wiring.md) / [CHECKLIST](CHECKLIST_a_05_service_config_wiring.md)（Step 3 起生成）
> **状态**：Step 1-2 完成（两轮复审见 §10）；Step 3 待启动。

---

## 0. 结论摘要

1. **问题**：`ServiceSettings` 已定义 `orders_stream_key` / `consumer_group` / `consumer_name` / `autoclaim_idle_ms` / `market_channel` / `market_tick_hz` / `market_symbols`，但 **trading 侧全部不读取**——`SyncRedisBus` 把 `p054:orders` / `p054-relay` 写死在 6 处命令调用里，`ConsumerLoop` 的 channel/stream/consumer 走构造默认值、`autoclaim` 固定 `60_000`，`assemble` 不接收 settings，`trading_worker.main` 直读 env；`market_gateway` 也只读自己的 env 名。结果是「配置项形同虚设，改 settings/对应 env 不生效」，多环境共用 Redis 时无法隔离 stream/group。
2. **E2 实证（本 Step 新增）**：设置 `P054_ORDERS_STREAM_KEY=custom:stream` / `P054_CONSUMER_GROUP=custom-group` / `P054_CONSUMER_NAME=custom-consumer` / `P054_AUTOCLAIM_IDLE_MS=1234` / `P054_OUTBOX_BATCH_SIZE=7` 后，`assemble(...)` 产出的 consumer 仍为 `p054:orders` / `trading-1` / `p054:orders:events`，relay batch 仍 **100**；把消息写入 `custom:stream` 后 `consumer.run_once()` 返回 **0**（消息不被消费）。
3. **推荐方案 M-B**：`SyncRedisBus` / `InMemoryBusAdapter` / `ConsumerLoop` 全参数化（构造参数，默认值保持现值）；`assemble(settings=...)` 注入 loop 参数（显式参数优先）；`trading_worker.main` 通过一个**不含鉴权字段**的配置视图加载同一 env 前缀；`market_gateway` 改用 `market_channel/market_tick_hz/market_symbols`。
4. **关键约束**：`api_key` 是 `ServiceSettings` 必填字段，trading worker 现无鉴权依赖（F-A3）——直接 `ServiceSettings.from_env()` 会让 trading 因缺 `P054_API_KEY` 启动失败。故需拆出「无鉴权基类 + 鉴权子类」或等价方案（U-A05-1，Step 3 定稿）。
5. **证据**：代码事实 20 条（C-A05-1..20，E3 + E2），外部 T1 2 条（Redis XAUTOCLAIM / XREADGROUP），仓内 T1 3 条（DESIGN_p054 settings 表、P-060b bus 契约、源码）。

---

## 1. 问题陈述

### 1.1 背景

P-054 的设计里，`ServiceSettings`（`P054_` 前缀，`extra="forbid"`）是服务层唯一配置源，包含 stream/group/channel/autoclaim 等字段（[config.py L40-50](../services/config.py#L40-L50)）。API worker 已按此装配（`settings.orders_channel` / `market_channel` / `admin_channel` / `redis_url` / `sqlite_path`，[api_worker.py L149-174](../services/api_worker.py#L149-L174)、[ws_routes.py L130-136](../services/ws_routes.py#L130-L136)），但 **trading 进程完全绕开 settings**：

- `SyncRedisBus.__init__` 只收 `redis_url`；`p054:orders`、`p054-relay` 写死在 `xgroup_create` / `xreadgroup` / `xack` / `xautoclaim` / `xpending_range` / adapter 方法中。
- `ConsumerLoop` 的 `channel` / `stream` / `consumer` 有默认值，`run_once` 里 `idle_ms=60_000` 硬编码，`run()` 里 `autoclaim_every=30.0`、`heartbeat_key` 也是默认值。
- `assemble` 只接受 `batch/poll_interval`，不接收 settings；`trading_worker.main` 用 `os.environ.get` 直读 `P054_OUTBOX_BATCH_SIZE` 等，且从未调用 `ServiceSettings.from_env()`。
- `market_gateway._build_from_env` 直读 `P054_MARKET_SYMBOLS` / `P054_MARKET_TICK_HZ` / `P054_MARKET_CHANNEL`，与 `settings.market_*` 并存但互不相通。

**后果**：改 `ServiceSettings`（或对应 env）对 trading/market 实际行为零影响；多环境共用一个 Redis 时无法用配置切换 stream/group，只能改代码。

### 1.2 A-05 边界

**本批做**：

- `SyncRedisBus` 的 stream key / consumer group 参数化（构造参数，默认值不变），所有 6 处命令调用统一使用实例字段；`stream_add`/`stream_read` 保留方法级 `stream` 参数且显式优先，`stream_read` 的 `stream` 改为可选（`None` → 实例值）。
- `InMemoryBusAdapter` 的 stream 参数保持可注入（已支持），并与 `SyncRedisBus` 的默认口径一致。
- `ConsumerLoop` 的 `channel` / `stream` / `consumer` / `autoclaim_idle_ms` 参数化；`run()` 的 `autoclaim_every` / `heartbeat_key` 保持可传参（默认不变）。
- `assemble(settings=...)` 注入 loop 参数（batch/poll/channel/stream/consumer/autoclaim，None 哨兵使显式参数优先）；**bus 实例由 `main` 按 settings 构造，`assemble` 不重建 bus**。注意：`ConsumerLoop.stream` 目前只做记录，真正读取的 stream 由 bus 实例决定——Step 3 须定稿一致性策略（D2 备注）。
- `trading_worker.main` 从同一 `P054_` 前缀加载配置（不要求 API key），并贯通到 bus/loop/heartbeat。
- `market_gateway` 改用 `settings.market_channel` / `market_tick_hz` / `market_symbols`（env 名不变）。
- 「改 settings → 实际 stream/group/channel/autoclaim 改变」的回归测试（红→绿）。

**本批不做**：

- Redis 键前缀环境化（`p054:` → 环境 + 部署 ID，含 `p054:ticket:`）——A-19。
- `stream_pending` >10k 封顶修正——A-06。
- 心跳 key 命名（`p054:trading:heartbeat` / `p054:consumer:heartbeat`）参数化——不属现有 settings 字段，随 A-19 统一处理。
- `market_source="none"` 的启动语义接线——涉及 `--with-market` CLI 优先级变更，登记 O-A05-2；归口待定（A-14 仅覆盖 `core/config.py`，不覆盖本字段）。
- 自动重启 / supervisor（A-02 已裁决不重启）。
- 真实 Redis 多环境联调（E2 用内存替身 + fake redis 客户端；Step 9 用 pytest 固化）。

> **范围说明**：`market_gateway` 未在审计 A-05 的证据行中单列，但 `market_channel/market_tick_hz/market_symbols` 属同一「配置定义但无读取点」缺口，且改动仅限 `_build_from_env` 的数据源；不改变独立进程入口与 CLI 语义。若 Step 3 认为越界，可整体后移，不影响 bus/loop 主线。

### 1.3 术语

| 术语 | 定义 |
|---|---|
| stream key | Redis Stream 的 key（现 `p054:orders`），XADD/XREADGROUP/XACK/XAUTOCLAIM 的对象 |
| consumer group | 消费组名（现 `p054-relay`），XGROUP 创建、XREADGROUP/XACK 引用 |
| consumer name | 组内消费者名（现 `trading-1`），XAUTOCLAIM 接管 pending 的身份 |
| autoclaim idle | pending 消息可被接管的**最小空闲毫秒**（现硬编码 `60_000`） |
| 配置贯通 | settings 字段被实际代码路径读取并改变行为，而非仅存在于模型中 |
| 死配置 | 模型里有字段、env 可解析，但无任何读取点 |

---

## 2. 代码事实（C-A05-1..20）

### 2.1 bus.py：stream/group 写死

| ID | 事实 | 证据 |
|---|---|---|
| C-A05-1 | `_ensure_group` 固定 `xgroup_create("p054:orders", "p054-relay", id="0", mkstream=True)`；构造仅收 `redis_url` | [bus.py L102-122](../services/bus.py#L102-L122) |
| C-A05-2 | `stream_read` 固定 `xreadgroup("p054-relay", consumer, {stream: ">"} | ...)` | [bus.py L136-143](../services/bus.py#L136-L143) |
| C-A05-3 | `stream_ack` 固定 `xack("p054:orders", "p054-relay", message_id)`，且丢弃传入的 `consumer` | [bus.py L145-147](../services/bus.py#L145-L147) |
| C-A05-4 | `stream_autoclaim` 固定 `xautoclaim("p054:orders", "p054-relay", consumer, ...)` | [bus.py L149-157](../services/bus.py#L149-L157) |
| C-A05-5 | 全文件 `"p054:orders"` 字面量共 6 处（L118/147/152/163/173/183）；`adapter.add/read/autoclaim` 中 3 处硬编码，`adapter.ack` 委托 `stream_ack` 而非独立硬编码 | [bus.py L161-179](../services/bus.py#L161-L179) |
| C-A05-6 | `stream_pending` 固定 `xpending_range("p054:orders", "p054-relay", ..., count=10_000)` | [bus.py L181-185](../services/bus.py#L181-L185) |
| C-A05-7 | `InMemoryBusAdapter` 的 `stream` 已是构造参数（默认 `p054:orders`），可注入；fake/real 已同构 | [bus.py L221-226](../services/bus.py#L221-L226) |

### 2.2 outbox_relay.py：loop 默认值

| ID | 事实 | 证据 |
|---|---|---|
| C-A05-8 | `ConsumerLoop.__init__` 默认 `channel="p054:orders:events"` / `consumer="trading-1"` / `stream="p054:orders"`，可传参但调用方从不传 | [outbox_relay.py L99-121](../services/outbox_relay.py#L99-L121) |
| C-A05-9 | `run_once(autoclaim=True)` 固定 `idle_ms=60_000`，**完全忽略** `settings.autoclaim_idle_ms` | [outbox_relay.py L123-127](../services/outbox_relay.py#L123-L127) |
| C-A05-10 | `run()` 的参数 `autoclaim_every=30.0` / `heartbeat_key="p054:consumer:heartbeat"` 有默认值，但 `start_threads` 只传 `stop_event`（L84-86），从不传这些参数 | [outbox_relay.py L147-157](../services/outbox_relay.py#L147-L157)、[trading_worker.py L74-102](../services/trading_worker.py#L74-L102) |

### 2.3 trading_worker / config：注入缺口

| ID | 事实 | 证据 |
|---|---|---|
| C-A05-11 | `assemble(*, gateway, store, bus, metrics, batch, poll_interval, health)` 无 settings；`ConsumerLoop` 构造时只传 `store/bus/metrics/health`，`channel/stream/consumer` 全部吃默认 | [trading_worker.py L34-55](../services/trading_worker.py#L34-L55) |
| C-A05-12 | `main` 直读 env：`P054_SQLITE_PATH` / `P054_ORDER_CSV` / `P054_REDIS_URL` / `P054_OUTBOX_*` / `P054_HEARTBEAT_*` / `P054_THREADS_SNAPSHOT_KEY`（L215-253）及 `P054_POLL_SECONDS` / `P054_PATROL_SECONDS`（L276-277）；**从未调用 `ServiceSettings.from_env`** | [trading_worker.py L203-253](../services/trading_worker.py#L203-L253)、[L276-277](../services/trading_worker.py#L276-L277) |
| C-A05-13 | settings 已有 `orders_stream_key` / `orders_channel` / `market_channel` / `admin_channel` / `consumer_group` / `consumer_name` / `autoclaim_idle_ms` / `market_source` / `market_tick_hz` / `market_symbols`；仓库 `grep` 显示前 7 项中仅 3 个 channel 有读取点，其余 7 个字段**零读取** | [config.py L40-50](../services/config.py#L40-L50) |
| C-A05-14 | `api_key: SecretStr` 为**必填**（`_key_length` 仅校验长度）；`ServiceSettings.from_env()` 缺 `P054_API_KEY` 即 ValidationError | [config.py L17](../services/config.py#L17)、[L61-66](../services/config.py#L61-L66)、[L76-88](../services/config.py#L76-L88) |
| C-A05-15 | API 侧已正确消费 settings（redis/sqlite/channel/ws 参数/api_host/port/tls）；可作为「贯通后形态」的仓内先例 | [api_worker.py L149-184](../services/api_worker.py#L149-L184) |
| C-A05-16 | `ws_routes` 从 `settings.orders_channel/market_channel/admin_channel` 订阅，缺 settings 时回退字面量 | [ws_routes.py L130-136](../services/ws_routes.py#L130-L136) |

### 2.4 market / 心跳 / 兼容

| ID | 事实 | 证据 |
|---|---|---|
| C-A05-17 | `_build_from_env` 直读 `P054_MARKET_SYMBOLS` / `P054_MARKET_TICK_HZ` / `P054_MARKET_CHANNEL`；`settings.market_*` 同名同义但无交集；心跳 TTL 用 `P054_MARKET_HEARTBEAT_TTL_SECONDS`（L159/176/190）而 settings 字段是 `heartbeat_ttl_seconds` | [market_gateway.py L103-116](../services/market_gateway.py#L103-L116)、[L159](../services/market_gateway.py#L159)、[L176](../services/market_gateway.py#L176)、[L190](../services/market_gateway.py#L190) |
| C-A05-18 | `market_source` 字段（`Literal["synthetic","none"]`）全仓无读取点；`--with-market` 由 trading CLI 决定（trading_worker L124），market 独立进程仅有 `--once` / `--embedded` | [config.py L48](../services/config.py#L48)、[trading_worker.py L119-126](../services/trading_worker.py#L119-L126) |
| C-A05-19 | 心跳 key 名在两侧各自硬编码：trading `"p054:trading:heartbeat"`（`beat_once` 默认）、consumer `"p054:consumer:heartbeat"`（`run` 默认）；api reader 同样字面量 | [trading_worker.py L333](../services/trading_worker.py#L333)、[outbox_relay.py L153](../services/outbox_relay.py#L153)、[api_worker.py L110-111](../services/api_worker.py#L110-L111) |
| C-A05-20 | 兼容约束：p060b 既有用例断言 `stream_add("s", ...)` 的显式 stream 生效（L110-113）、`stream_read` 参数 `("p054-relay","c",{"p054:orders":">"},2,5)`、xack 三元组、autoclaim **5 元组** `("p054:orders","p054-relay","c",10,2)`；p054 relay 用例直接使用默认 stream/consumer 字面量。默认值与「方法级 stream 参数优先」均不得变 | [test_p060b_bus_protocol.py L98-139](../tests/test_p060b_bus_protocol.py#L98-L139)、[test_p054_relay_consumer.py L95-130](../tests/test_p054_relay_consumer.py#L95-L130) |

### 2.5 E2 探针（2026-12-06，Python 3.12.11 @ `6a4e197`）

**方法**：探针位于仓库外 `C:\Users\Peng\AppData\Local\Temp\a05_step1_probe.py`；在导入前设置 `P054_ORDERS_STREAM_KEY=custom:stream` / `P054_CONSUMER_GROUP=custom-group` / `P054_CONSUMER_NAME=custom-consumer` / `P054_AUTOCLAIM_IDLE_MS=1234` / `P054_OUTBOX_BATCH_SIZE=7`，再用 `InMemoryBus` 调 `assemble(...)` 并读 loop 属性。

```powershell
$env:PYTHONIOENCODING="utf-8"; .\.venv\Scripts\python.exe C:\Users\Peng\AppData\Local\Temp\a05_step1_probe.py
```

| # | 读数 | 判定 |
|---|---|---|
| E2-1 | `consumer_stream= p054:orders` | env 的 `custom:stream` 未生效 |
| E2-2 | `consumer_name= trading-1` | env 的 `custom-consumer` 未生效 |
| E2-3 | `consumer_channel= p054:orders:events` | channel 未参数化 |
| E2-4 | `relay_batch= 100` | `P054_OUTBOX_BATCH_SIZE=7` 未进入 `assemble` 路径（main 才直读） |
| E2-5 | 消息写入 `custom:stream` 后 `consumer.run_once()=0` | 配置指向的 stream 与实际消费 stream 不一致，消息不被消费 |

**证据边界**：E2 是内存替身级注入，不涉及真实 Redis 多实例；真实命令参数（group/stream）由 C-A05-1..6 静态证据 + Step 9 fake redis 用例覆盖。探针脚本不入库。

---

## 3. 外部证据与关键结论映射

### 3.1 来源清单

| ID | 来源 | 层 | 版本/日期 | 用途 |
|---|---|---|---|---|
| S1 | Redis `XAUTOCLAIM` 官方文档 | T1 | 2026-12-06 抓取 | `min-idle-time` 为命令参数（毫秒），决定哪些 pending 可被接管 |
| S2 | Redis `XREADGROUP` 官方文档 | T1 | 2026-12-06 抓取 | `GROUP group consumer` 为命令参数；consumer name 是组内唯一字符串 |
| S3 | 本仓 [DESIGN_p054 §3.8](DESIGN_p054_service_layer.md#L460-L475) settings 字段表 | T1（仓内） | `6a4e197` | stream/group/channel/autoclaim 的设计意图 |
| S4 | 本仓 `services/{bus,outbox_relay,trading_worker,market_gateway,config}.py` | T1（仓内） | `6a4e197` | 实际写死点与调用链 |
| S5 | 本仓 [IMPL_p060b](IMPL_p060b_implementation.md) + bus 契约测试 | T1（仓内） | `69430df` | 默认值与参数形状的兼容边界 |

### 3.2 关键结论 × 来源映射

| 结论 | 内容 | 来源 | 置信度 |
|---|---|---|---|
| K1 | stream key 与 group 是**每条命令的参数**，不是服务端常量；XGROUP/XREADGROUP/XACK/XAUTOCLAIM 必须使用同一 (stream, group) 组合，否则消息写入与消费/确认发生在不同命名空间 | S1、S2、C-A05-1..6 | 高 |
| K2 | `min-idle-time` 是 XAUTOCLAIM 的逐次参数（毫秒）；写死 60s 使「pending 接管时延」无法按环境/负载调整，且 settings 中已有同义字段却无效果 | S1、C-A05-9、C-A05-13 | 高 |
| K3 | consumer name 是组内消费者身份；多实例部署若都叫 `trading-1`，pending 归属无法区分，autoclaim 语义退化 | S2、C-A05-8 | 高 |
| K4 | 「模型有字段 + env 可解析 + 无读取点」= 死配置：用户改配置得到静默无效，属可观测性/可运维性缺陷（审计 A-05 的核心） | S3、S4、C-A05-11..13、E2-1..5 | 高 |
| K5 | 注入必须保持默认值不变：既有契约测试断言了默认 (stream, group, channel, consumer) 与 autoclaim 参数形状，破坏默认值会造成跨批次回归 | S5、C-A05-20 | 高 |
| K6 | `ServiceSettings` 的鉴权字段必填，而 trading 进程无鉴权依赖；配置视图需要分层，不能把 API 的鉴权要求强加给 trading | S4、C-A05-14、F-A3 | 高 |

> **单源声明**：S1/S2 只定义命令参数语义，不规定「多环境必须隔离」。本仓要求配置贯通来自审计 A-05 与 DESIGN_p054 的字段设计意图（K4），属仓内设计选择。

---

## 4. 方案候选与推荐

### 4.1 总体方案

| 方案 | 做法 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| M-A 仅 main 传参 | 只在 `main` 把 settings 值传给 `assemble`，bus 内部仍写死 | 改动最小 | bus 的 6 处命令仍不可配；多环境仍撞键 | 拒绝（不解决审计 5 点） |
| **M-B 构造参数化 + assemble 注入 + 分层配置视图（推荐）** | bus/loop 构造参数化（默认不变）；`assemble(settings=...)`；trading 用无鉴权配置视图；market 走 settings | 覆盖全部写死点；默认兼容；可用 fake redis/内存断言参数 | 触及 5 个生产文件 + 测试；需处理 settings 分层 | **采纳** |
| M-C 模块级全局单例 | `services/config.py` 全局 `SETTINGS = from_env()`，各模块直接引用 | 调用方零改动 | 隐式依赖、测试难隔离、import 即读 env、与 `frozen` 设计冲突 | 拒绝 |
| M-D 改环境变量拼 key | 仅把 `p054` 换成 env 前缀拼接，不参数化命令 | 少改签名 | 仍是隐式全局；无法按 stream/group 单独配置；与 settings 字段脱节 | 拒绝（A-19 再统一前缀） |

**推荐组合**：M-B。配置贯通（本批）与键前缀环境化（A-19）分层：A-05 让 settings 字段真正生效，A-19 再统一改默认前缀来源。

### 4.2 关键子决策（Step 3 逐条定稿）

| ID | 决策 | 推荐 | 被拒绝的替代方案 | 拒绝理由/代价 |
|---|---|---|---|---|
| D1 | bus 参数化形态 | `SyncRedisBus(redis_url, *, stream_key="p054:orders", group="p054-relay")`；`stream_add`/`stream_read` 的**既有方法级 `stream` 参数保持优先**（显式传入即生效；`stream_read` 改为 `stream: str \| None = None`，None 时取实例值），`stream_ack`/`stream_autoclaim`/`stream_pending` 用实例 stream；group 一律用实例字段 | 每个方法新增 `group=` 参数；或忽略方法级 `stream` 参数 | 调用方每处都要传 group，漏一处即不一致；忽略 `stream` 参数会破坏 p060b b06a（C-A05-20） |
| D2 | consumer 参数优先级 | `ConsumerLoop` 构造参数 `autoclaim_idle_ms` + `run()` 可覆盖；`assemble` 用 **None 哨兵**区分「未传」与「显式传默认值」，优先级：显式参数 > settings > 默认。**备注**：真正消费哪条 stream 由 bus 实例决定（`ConsumerLoop.stream` 目前仅记录），Step 3 须二选一：bus 为唯一真值源（推荐，consumer.stream 仅做一致性断言）或给 `read/autoclaim` 增 `stream` 参数 | 用默认值区分显式/未传；或让 `ConsumerLoop.stream` 独立生效 | `batch=100` 与默认 100 不可区分，显式 100 无法压过 `settings=7`（TA-4）；`ConsumerLoop.stream` 独立生效需改 bus 接口，且与 fake/real 双实现易漂移 |
| D3 | trading 配置视图 | 拆 `LoopSettings` = **除 auth/tls/host/port 外的全部服务字段**（含 `redis_url/sqlite_path`、bus/loop、`heartbeat_*`、`threads_snapshot_*`、`outbox_*`、`market_*`）+ `ServiceSettings(LoopSettings)`（追加 auth/tls/api_host/api_port）；`_key_length` / `_tls_consistency` 两个 validator **必须留在子类**（否则基类建类报错） | `api_key` 改可选 + API 侧 fail-fast | 削弱模型级保证，且 A-10 正在收紧默认密钥；分层更明确 |
| D4 | market 接线 | `_build_from_env(settings=...)` 优先读 `settings.market_channel/tick_hz/symbols`；`market_symbols` 为空时保留默认 `("600000.SH",)` | 删除 `_build_from_env` 直接构造 | 独立 market 进程仍走 env，需要保留入口；只改数据源 |
| D5 | autoclaim 周期 | `autoclaim_idle_ms` 走 settings；`autoclaim_every` 保持构造参数默认 30s | 新增 `autoclaim_interval_seconds` 配置字段 | 新增配置面超出审计范围；登记 O-A05-1，若运维需要再补 |
| D6 | 向后兼容 | 所有默认值不变；p060b/p054 既有断言不改；新增「settings 改值 → bus/loop 参数变化」用例 | 改默认值以匹配新 env | 破坏既有契约测试与滚动兼容（K5） |
| D7 | 心跳 key | 本批不动（trading/consumer/api 三处字面量保持） | A-05 顺手参数化 | 非现有 settings 字段；与 A-19 前缀化重叠，避免双改 |

### 4.3 验收测试锚点（Step 7/9 用）

| ID | 场景 | 预期 |
|---|---|---|
| TA-1 | 用 fake redis 构造 `SyncRedisBus(stream_key="s2", group="g2")`，调用 read/ack/autoclaim/pending；另以 `stream_add("s", ...)` / `stream_read("s3", ...)` 显式传 stream | 未显式传 stream 时用 `s2`/`g2`；显式 `"s"`/`"s3"` 优先；默认构造仍为 `p054:orders` / `p054-relay` |
| TA-2 | `ConsumerLoop(stream="s2", consumer="c2", channel="ch2", autoclaim_idle_ms=1234)` 走 autoclaim 路径 | `bus.autoclaim(idle_ms=1234)`；publish 到 `ch2` |
| TA-3 | `assemble(settings=LoopSettings(orders_stream_key="s2", consumer_group="g2", consumer_name="c2", orders_channel="ch2", outbox_batch_size=7))`（bus 由调用方按同一 settings 构造） | relay batch=7；consumer 三字段来自 settings；bus 实例与 consumer.stream 一致 |
| TA-4 | 显式 `batch=100`（等于默认）+ settings `outbox_batch_size=7`；另测显式 `batch=3` | 两次均为显式优先（batch=100 / 3），验证 None 哨兵 |
| TA-5 | 模拟 main 接线：`InMemoryBusAdapter(InMemoryBus(), stream="custom:stream")` + `assemble(settings=...)`，消息写入 `custom:stream` | 与 E2 相反：`run_once()=1`（消息被消费），consumer.stream 与 bus 一致 |
| TA-6 | `market_gateway._build_from_env(settings=...)` | 使用 settings 的 channel/hz/symbols；空 symbols 回退默认 symbol |
| TA-7 | 默认构造（不传任何参数 / 不设 env） | 与基线完全一致：service 子集 **25 passed**（其中 p060b bus 7 项）；新增测试后的 collect 变化不计入本锚点 |
| TA-8 | `ServiceSettings.from_env()` 无 `P054_API_KEY` | 仍 ValidationError（API 侧不变）；`LoopSettings.from_env()` 无鉴权字段可成功 |

---

## 5. 未决项（U-A05-1..8）

| ID | 事项 | 本批处置 | 判据 | 触发条件 | 当前倾向 | 证据 |
|---|---|---|---|---|---|---|
| U-A05-1 | trading 如何加载配置而不要求 API key | **候选：拆 `LoopSettings` 基类**（D3）；Step 3 定稿；两个 validator 留子类，构造点均为关键字传参 | `LoopSettings.from_env()` 无 `P054_API_KEY` 成功；`ServiceSettings.from_env()` 仍失败 | 若拆类影响既有 `ServiceSettings(...)` 调用 | 拆基类 | C-A05-14、K6 |
| U-A05-2 | `market_source="none"` 是否接线 | **本批不接线**，登记 O-A05-2（归口待定） | 现有 `--with-market` 行为不变 | A-14 或新条目裁决 | 不接线 | C-A05-18 |
| U-A05-3 | `autoclaim_every` 是否配置化 | **保持构造参数默认 30s**，登记 O-A05-1 | 无新增配置字段 | 运维要求调整接管周期 | 不加字段 | D5 |
| U-A05-4 | 心跳 key 是否本批参数化 | **不参数化**（D7），随 A-19 | `p054:*:heartbeat` 字面量不变 | A-19 开工 | 不动 | C-A05-19 |
| U-A05-5 | `market_symbols` 空值语义 | **空 = 回退 `("600000.SH",)`**，保持现状 | 未设 env 时行情源仍为 600000.SH | 若改为空即不启动 | 回退默认 | C-A05-17 |
| U-A05-6 | `InMemoryBusAdapter` 是否同步参数化 | **是**（已支持 `stream=`，保持）；默认值对齐 `SyncRedisBus` | fake/real 同 stream 参数断言一致 | — | 参数化 | C-A05-7 |
| U-A05-7 | `trading_worker.main` 的 `P054_HEARTBEAT_*` 与 settings 名是否统一 | **统一走 settings 视图**（env 名已一致） | 改 `P054_HEARTBEAT_TTL_SECONDS` 后心跳 TTL 变化 | 若发现同名不同义 | 走 settings | C-A05-12、C-A05-13 |
| U-A05-8 | `market` 心跳 TTL env 名不一致 | **保持 `P054_MARKET_HEARTBEAT_TTL_SECONDS`**（独立进程入口）；登记 O-A05-3 | 独立 market 进程行为不变 | 若统一为 settings 字段 | 保留 | C-A05-17 |

---

## 6. 影响面

| 文件 | 改动 | 风险 |
|---|---|---|
| `services/bus.py` | `SyncRedisBus` 增 `stream_key`/`group` 字段，替换 6 处字面量；`stream_add`/`stream_read` 方法级 `stream` 参数保持优先（后者改可选）；`stream_ack` 保持既有 `(consumer, message_id)` 签名（XACK 本身无 consumer 参数，consumer 仅用于兼容） | 漏改一处 → 命令参数不一致（ack 到错误 group）；用 TA-1 全命令断言 |
| `services/outbox_relay.py` | `ConsumerLoop` 增 `autoclaim_idle_ms` 等构造参数并使用；`ConsumerLoop.stream` 与 bus 实例的一致性策略见 D2 备注 | 既有单测依赖默认值；保持默认 |
| `services/trading_worker.py` | `assemble(settings=...)`；`main` 加载无鉴权配置视图并贯通 bus/loop/heartbeat | `main` 无测试覆盖（`pragma: no cover`），需抽可测函数避免「接错线」 |
| `services/config.py` | 拆 `LoopSettings` + `ServiceSettings`（D3） | 既有 `ServiceSettings(...)` 调用需保持可用；字段名/env 名不变 |
| `services/market_gateway.py` | `_build_from_env(settings=...)` 优先读 settings | 独立进程 env 兼容；symbols 空回退 |
| `tests/test_a05_service_config_wiring.py`（新） | TA-1..TA-8 | Step 9 先红后绿 |
| `docs/*_a_05_*` + `PROGRESS.md` / `CHANGELOG.md` | 四文档 + 批次记录 | 纯文档 |

---

## 7. 观测项（O-A05-1..5，不纳入本批）

| ID | 观测 | 处置 |
|---|---|---|
| O-A05-1 | `autoclaim_every`（consumer 每 30s 触发一次 autoclaim）不可配 | 记录；D5/U-A05-3；若运维要求再补字段 |
| O-A05-2 | `market_source="none"` 不生效 | 记录；U-A05-2；归口待定（A-14 仅覆盖 `core/config.py` 死配置，不含本字段），不随 A-14 默认并入 |
| O-A05-3 | market 心跳 TTL 用独立 env 名 | 记录；U-A05-8；独立进程入口保留 |
| O-A05-4 | 心跳 key 名硬编码（trading/consumer/reader 三处） | 记录；D7；随 A-19 前缀化统一 |
| O-A05-5 | `P054_WORKERS` 等非模型 env 仍直读 | 记录；不属 A-05（api_worker 进程参数） |

---

## 8. 证据与门禁基线

| 项 | 基线（`6a4e197`） |
|---|---|
| collect | **1812**（本 Step 复跑） |
| service 子集（relay_consumer + p060b bus + e2e） | **25 passed**（本 Step 复跑） |
| 全量 | **1811 passed + 1 skipped**（A-02 收口读数，本 Step 未复跑） |
| mypy | 168 files / 0 errors（A-02 收口读数） |
| black | 355 unchanged（同上） |
| lint-imports | 3 kept / 0 broken（同上） |
| `uv lock --check` | exit 0（同上） |
| `NUMBA_DISABLE_JIT=1` 子集 | 80 passed（同上） |
| E2 探针 | 5 读数（2026-12-06，见 §2.5） |

---

## 9. 文献验证表（Step 2 用）

| 引用 | ID | 验证方式 | 状态 |
|---|---|---|---|
| Redis `XAUTOCLAIM`（`min-idle-time` 语义） | https://redis.io/docs/latest/commands/xautoclaim/（2026-12-06） | WebFetch 原文读取（命令签名 + 参数注释 L236-237） | 已验证（T1 命中） |
| Redis `XREADGROUP`（`GROUP group consumer`） | https://redis.io/docs/latest/commands/xreadgroup/（2026-12-06） | WebFetch 原文读取（L363-365、L405） | 已验证（T1 命中） |
| 仓内 settings 字段设计意图 | [DESIGN_p054 L460-475](DESIGN_p054_service_layer.md#L460-L475) @`6a4e197` | 本地文档逐行核对 | 已验证（T1 仓内） |
| 仓内写死点 | `services/{bus,outbox_relay,trading_worker,market_gateway,config}.py` @`6a4e197` | 本地源码逐行核对 + E2 探针 | 已验证（T1 仓内） |
| 兼容边界 | [test_p060b_bus_protocol.py L98-139](../tests/test_p060b_bus_protocol.py#L98-L139) @`6a4e197` | 本地测试逐行核对 | 已验证（T1 仓内） |

> **降级链**：**无降级**——S1/S2 均一次抓取命中，S3-S5 为本地文件直读，无失败跳转。

---

## 10. Step 2 异构复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 3 P2 / 6 行号或措辞偏差 / 5 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | p060b b06a 显式 `stream_add("s")` 断言方法级 stream 生效；D1「实例字段唯一」会破坏该契约 | D1 改为「方法级 `stream` 参数优先」，TA-1 增显式传参断言，C-A05-20 补 b06a |
| P2-2 | D3 的 `LoopSettings` 未列 heartbeat/threads_snapshot/outbox_poll 字段，与 §1.2「贯通到 heartbeat」冲突 | D3 改为「除 auth/tls/host/port 外全部字段」并明确 validator 留子类 |
| P2-3 | D2「显式参数 > settings」无法区分显式默认值（`batch=100`） | D2 改为 None 哨兵；TA-4 增 `batch=100` + settings=7 用例 |
| 行号-1 | C-A05-10 引 trading_worker L64-83，未覆盖 L84-86 | 改引 L74-102 |
| 行号-2 | C-A05-12 漏 `P054_POLL_SECONDS` / `P054_PATROL_SECONDS`（L276-277） | 补引用与字段 |
| 行号-3 | C-A05-17 的 TTL env 在 L159/176/190，不在 L103-116 | 补三处引用 |
| 行号-4 | C-A05-18 的 `--with-market` 在 trading_worker L124，非 market_gateway | 改引 trading_worker L119-126 |
| 行号-5 | C-A05-20 autoclaim 为 5 元组而非三元组；漏 b06a | 已改，补 b06a L110-113 |
| 行号-6 | C-A05-5「重复 4 处」不准；C-A05-11「零参构造」不准 | 改为 6 处字面量与「channel/stream/consumer 吃默认」 |
| P3-1 | `market_source` 归口 A-14 错误（A-14 仅 core config） | O-A05-2/U-A05-2 改为「归口待定」 |
| P3-2 | §9 未声明降级链 | 补「无降级」 |
| P3-3 | §6 未记 `stream_ack` 签名约束 | 影响面已补 |
| P3-4 | TA-7「p060b 25 项」自相矛盾 | 改为「service 子集 25（p060b bus 7）」 |
| P3-5 | `market_gateway` 纳入本批属轻微越界 | §1.2 增范围说明，Step 3 可整体后移 |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 3 P3；专项核查（D1 与 ack/autoclaim 不冲突、D2 None 哨兵兼容、D3 字段/env 一一对应且 pydantic v2 继承后 `model_fields` 含基类、第一轮 3 P2 与行号 6 项均已修复）通过。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | §1.2 称「assemble 注入 stream/group」，但 bus 在 `main` 构造，assemble 无法改实例；`ConsumerLoop.stream` 仅存不用 | §1.2 改为「bus 由 main 构造；assemble 注入 loop 参数」；D2 增「bus 为真值源」备注；TA-3/TA-5 注明由调用方按同一 settings 构造 bus |
| P3-1 | L51 仍写「随 A-14 裁决」，与 O-A05-2 矛盾 | 改为「归口待定（A-14 不覆盖本字段）」 |
| P3-2 | TA-7「collect 1812 不变」在新增测试后必变 | 仅锚 service 子集 25；collect 变化不计入 |
| P3-3 | TA-1「未传 stream 用 s2」需 `stream_read` 改可选，D1/§6 未声明 | D1 明确 `stream: str \| None = None`；§6 同步 |

**状态**：Step 1-2 完成（两轮均 PASS-WITH-COMMENTS，P1/P2 清零）；可进 Step 3 DESIGN。
