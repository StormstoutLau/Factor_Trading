# IMPL：P-060b 集成层实施文档（services/live，T-B01..B19）

> **批次**: **P-060b**（P-060 三批中的第二批；P-060a 已关闭，P-060c 另行出文档）
> **上游**: [DESIGN_p060](DESIGN_p060_module_verification.md)（§5 卡片已冻结 / §7 覆盖率预算 / §8 G1-G10 / §11 I1-I10 / §13 DoD）· [REVIEW_p060_step4](REVIEW_p060_step4.md)（PASS-WITH-COMMENTS，F-11..F-18 已闭合）· [IMPL_p060a](IMPL_p060a_implementation.md)（体例与夹具先例）
> **代码事实绑定**: HEAD `4e813b4`（2026-12-02）；`git diff --stat b1afe29..HEAD -- services live` **空输出** → §5 卡片自设计基线以来未受 P-061/U-TSP-1 影响
> **作者**: DeepSeek-V4.1-Flash（Step 6 必须 reviewer ≠ 作者，RULE-5）
> **状态**: Step 5-9 完成（Step 6 PASS-WITH-COMMENTS / Step 8 一致性 PASS / Step 9 38 例全绿 + 全量 1689 passed + 1 skipped）→ 待 Step 10 验收/台账/提交
> **硬约束**: 零生产改动（DD9）· 零新依赖（S12）· 不新增第五套夹具（DD1）· 不重录 golden（I1）· 不触碰 P-059 资产（I3）

---

## 1. 范围与交付

| 项 | 内容 |
|---|---|
| 交付 | 5 个测试文件、**38 例**（T-B01..B19） |
| 被测模块 | `services/market_gateway.py`、`services/bus.py`、`services/trading_worker.py`、`services/ws_routes.py` / `services/ws_hub.py` / `services/api.py`、`live/adapters/{ctp,broker_api,mock,terminal}.py` |
| 不交付 | 任何生产改动、脚本、覆盖率基线 JSON、模块分类清单（后两者属 P-060c） |
| 门禁 | G1-G10（DESIGN §8）；`-k p060b` = 38，`-k p060` = 92 |

### 1.1 文件与用例分布

| 文件 | 组 | 例数 |
|---|---|---|
| `tests/test_p060b_market_gateway.py` | T-B01..B05 | 13 |
| `tests/test_p060b_bus_protocol.py` | T-B06..B09 | 7 |
| `tests/test_p060b_trading_worker.py` | T-B10..B12 | 5 |
| `tests/test_p060b_ws_api.py` | T-B13..B16 | 6 |
| `tests/test_p060b_adapters_frames.py` | T-B17..B19 | 7 |
| **合计** | — | **38** |

> 命名与 docstring 首行遵循 DESIGN DD2：`T-B01a | oracle=invariant`。所有用例名以 `test_p060b_` 开头，便于 `-k p060` / `-k p060b` 聚合。

---

## 2. 代码事实（C-B01..C-B20，@`4e813b4`）

> E3 静态读码；行号为本文件落盘时的实际行号。Step 6 须逐条对码复核。

| ID | 位置 | 事实 |
|---|---|---|
| C-B01 | `services/market_gateway.py` L26-33 | `SyntheticSource(symbols=("600000.SH",), *, hz=2.0, seed=7)`；空 tuple 回退默认单标的；内部 `random.Random(seed)` + `_prices=10.0` |
| C-B02 | 同 L35-49 | `poll()` 先 `_seq += 1`，逐标的 `gauss(0,0.001)` 几何游走，`max(0.01, ...)`，`last=round(...,4)`，`ts=seq/hz` 或 `float(seq)`（hz 为 0/None），`tick_seq=seq` |
| C-B03 | 同 L58-69 | `MarketGateway.run_once()` 空 ticks 不 publish；载荷键固定 `type/tick_seq/ticks`，tick 子键固定 `symbol/last/ts`；返回 `len(ticks)` |
| C-B04 | 同 L72-89 | `serve()`：`interval = 1/hz if hz>0 else 1.0`；`while not stop_event.is_set()`；每轮 `run_once`；`bus is not None` 时 `set_key(heartbeat_key, f"{time.time():.3f}", heartbeat_ttl)`；`stop_event.wait(interval)` |
| C-B05 | 同 L92-118 | `_build_from_env(channel=None)` 读 `P054_REDIS_URL` / `P054_MARKET_SYMBOLS`（逗号切分、空段过滤）/ `P054_MARKET_TICK_HZ`（float）/ `P054_MARKET_CHANNEL`；`_parse_args` 五参数 `--once/--embedded/--hz/--symbols/--redis-url` |
| C-B06 | `services/bus.py` L13-86 | `InMemoryBus`：subscribe/publish、`stream_add` 返回 `"<n>-0"`、`stream_read` 移入 `_pending[consumer]`、`stream_ack` 从所有 pending 删除、`stream_autoclaim` 取前 count、`stream_pending` 计数、`set_key/get_key` |
| C-B07 | 同 L99-198 | `SyncRedisBus`：懒 `_ensure_group()`（`xgroup_create("p054:orders","p054-relay", id="0", mkstream=True)`，BUSYGROUP 容忍）；`publish` JSON `ensure_ascii=False`；`stream_add` `xadd(..., maxlen=200_000, approximate=True)`；`stream_read` `xreadgroup("p054-relay", consumer, {stream: ">"})`；`stream_ack` 固定 `xack("p054:orders","p054-relay",id)`；`stream_autoclaim` 取 `xautoclaim(...)[1]`；`stream_pending` `xpending_range`；`get_key` 缺失 None；`delete_key/close` |
| C-B08 | 同 L201-218 | `AsyncRedisBus`：`publish` JSON、`subscribe` 返回 pubsub、`close` 调 `aclose()` |
| C-B09 | 同 L221-258 | `InMemoryBusAdapter`：`add/read/ack/autoclaim/stream_pending/set_key/get_key` 委托 `InMemoryBus` |
| C-B10 | `services/trading_worker.py` L31-45 | `assemble` 缺省 bus = `InMemoryBusAdapter(InMemoryBus())`，构造 `RelayLoop` + `ConsumerLoop` |
| C-B11 | 同 L48-60 | `install_stop_handlers` 注册 SIGINT/SIGTERM/SIGBREAK，handler 只置位 |
| C-B12 | 同 L64-83 | `start_threads` 起 relay/consumer 两守护线程，heartbeat 非 None 时第三线程 |
| C-B13 | 同 L100-107 | `_parse_args`：`--bus {redis,fake}` 默认 redis；`--with-market`；`--once` |
| C-B14 | 同 L127-160 | `run_main_loop`：`gateway.poll()`；到点 `_safe_patrol`；`once` 立即返回；`stop_event.wait`；`shutdown` 顺序 = 置位 → 心跳 stop → join(timeout=5) → `gateway.shutdown()` |
| C-B15 | 同 L163-234 | `main`：先 store/event_log/adapter/gateway，`gateway.start()`，bus 按 `--bus` 选 fake/redis，`assemble`，`Heartbeat`，`start_threads`；`--with-market` 时 `from services.market_gateway import run_embedded` 并起线程；`finally: shutdown` |
| C-B16 | 同 L255-277 | `Heartbeat.beat_once(key="p054:trading:heartbeat", value=None)`：value 缺省用 `value_provider()` 或 `f"{int(time.time())}:0"`；`bus.set_key(key, value, ttl)` |
| C-B17 | `services/ws_routes.py` L20-87 | `mount_ws` 注册 `/ws/orders`、`/ws/market`；先 `accept()`，再 `tickets.consume(ticket)`；失败 → error 帧 `auth_failed` + close 4401；`ensure_ready` 失败 → `not_ready` + close 4503 |
| C-B18 | `services/ws_hub.py` L67-115 / L170-178 | `broadcast_orders`：seq 去重、队列满且 `now-slow_since>=slow_seconds` → `closed=True`、`close_code=1013` + error 帧 `slow_consumer`；`broadcast_market`：paused 返回 0、队列满时同 symbol 合并否则丢最旧；`heartbeat`：>30s close 1011、>15s ping |
| C-B19 | `services/api.py` L189-291 | `/health/live`、`/health/ready`、`/api/{snapshot,orders,orders/{coid},positions,account,events}`、`POST /api/ws-ticket`、`POST /api/admin/broadcast-pause`、`/metrics`；鉴权 `X-API-Key`；无全局 exception handler / `event_log` 落账 |
| C-B20 | `live/adapters/ctp.py` L21-123 / `broker_api.py` L16-64 / `mock.py` L26-115 / `terminal.py` L43-134 | ctp `_CTP_STATUS` 48-55 映射、submit 的 `-2/-3 → ChannelUnavailable` 与其它非 0 → `ChannelRejected`、coid↔OrderRef 反查；broker_api 为语义占位（有 transport 仅 connect 成功，其余全 `ChannelUnavailable("broker_api not configured")`）；mock `FakeTransport.next_frame(kind)` 忽略未知 kind、reject 帧 → `ChannelRejected`；terminal 提交写 CSV + audit，缺能力方法抛 `CapabilityError` |

---

## 3. 与 DESIGN §5 的偏差（Step 6 须裁决）

> 三条均为「卡片措辞与当前代码不符」，不是生产缺陷；处置原则 = DD9 零生产改动 + 如实登记。

| ID | DESIGN 卡片 | 代码事实 | 本批处置 | 级别 |
|---|---|---|---|---|
| **D-B1** | T-B16「异常 → 500 且 `event_log` 落账」 | `services/api.py` 无 exception handler，也未注入 `event_log`（C-B19） | 本批只断言 FastAPI 默认 500（`raise_server_exceptions=False`）；`event_log` 落账**不测、不改生产**；登记 **U-P060b-1**（是否补 API 异常审计，P3 决策） | P3 |
| **D-B2** | T-B18「`broker_api` 未知帧忽略 + 错误帧 → 诊断」 | `broker_api.py` 无帧解析；帧过滤/拒单在 `live/adapters/mock.py`（C-B20） | T-B18a 测 `mock.FakeTransport` 未知帧忽略 + reject 帧诊断；T-B18b 测 `broker_api` 占位降级（有 transport 仅 connect 成功，其余明确异常） | P3 |
| **D-B3** | T-B11「缺 config / 非法 args → 明确异常 + 非零退出」 | `trading_worker.main` 无独立配置校验；`ServiceSettings` 才做字段校验（C-B15） | T-B11a 用非法 `--bus` → argparse `SystemExit(2)`；T-B11b 用不可用 `P054_SQLITE_PATH`（目录）→ `sqlite3.OperationalError` 透传（不静默） | P3 |

> **不登记为缺陷**：D-B1/D-B2 是 P-060 设计卡对 P-054/P-053 实现的过度假设；不影响运行正确性。U-P060b-1 仅作决策项。

---

## 4. 用例映射（38 例）

> 每例首行 docstring 固定 `T-Bxx | oracle=...`；`oracle` 取 DESIGN DD2 词表。

### 4.1 `test_p060b_market_gateway.py`（13 例）

| # | 用例 | oracle | 断言要点 |
|---|---|---|---|
| 1 | `test_p060b_b01a_same_seed_identical` | invariant | 同 seed 两实例各 poll 3 次 → `(symbol,last,ts,tick_seq)` 列表逐值相等 |
| 2 | `test_p060b_b01b_tick_seq_strictly_increasing` | invariant | 5 次 poll → seq == 1..5；双标的同帧共用同一 seq |
| 3 | `test_p060b_b01c_price_floor_and_default_symbols` | boundary | 注入 `gauss=-1e6` 的 RNG → last == 0.01；`SyntheticSource(())` → 1 个 `600000.SH` tick |
| 4 | `test_p060b_b02a_ts_hz_positive` | closed-form | hz=2 → 两次 poll 的 ts == 0.5 / 1.0 |
| 5 | `test_p060b_b02b_ts_hz_zero` | closed-form | hz=0 → ts == 1.0 / 2.0（float(seq)） |
| 6 | `test_p060b_b02c_ts_default_hz` | closed-form | 不传 hz → 首帧 ts == 0.5 |
| 7 | `test_p060b_b03a_payload_contract` | contract | 双标的：publish 一次；顶层键集合 == `{type,tick_seq,ticks}`；子键集合 == `{symbol,last,ts}`；返回 2 |
| 8 | `test_p060b_b03b_empty_ticks_no_publish` | boundary | 空 ticks → publish 0 次、返回 0 |
| 9 | `test_p060b_b04a_interval_hz_zero` | closed-form | hz=0 → `stop_event.wait` 收到 1.0；gateway 跑 1 轮 |
| 10 | `test_p060b_b04b_stop_event_preset_zero_rounds` | boundary | 预置 stop → `run_once` 0 次、wait 0 次 |
| 11 | `test_p060b_b04c_heartbeat_optional` | contract | bus=None → 不调 `set_key`；bus 有 → `set_key(key, value, ttl)` 各一 |
| 12 | `test_p060b_b05a_env_overrides` | contract | env symbols `"A, ,B"` → `("A","B")`；hz=4.5；channel 覆盖；`_build_from_env` 用 monkeypatch 的 fake `SyncRedisBus` |
| 13 | `test_p060b_b05b_parse_args` | contract | 五参数全给 → namespace 值正确；默认 `once/embedded=False`、`hz/symbols/redis_url=None` |

### 4.2 `test_p060b_bus_protocol.py`（7 例）

| # | 用例 | oracle | 断言要点 |
|---|---|---|---|
| 14 | `test_p060b_b06a_publish_json_and_stream_fields` | contract | fake Redis：publish 载荷 `json.loads` 往返一致且中文不转义；`xadd` 收到 4 字段 + `maxlen=200_000` + `approximate=True`；返回 id |
| 15 | `test_p060b_b06b_stream_roundtrip` | contract | `xreadgroup` 行 → `StreamMessage` 字段逐值；`xack` 参数；`xautoclaim` 取 `result[1]`；`xpending_range` 计数 |
| 16 | `test_p060b_b07a_memory_vs_redis_parity` | cross-check | 同一 `StreamMessage` 分别走 `InMemoryBusAdapter` 与 `SyncRedisBus`(fake) → 读回五字段一致（message_id 由 fake 固定为 `"1-0"`） |
| 17 | `test_p060b_b08a_memory_adapter_delegation` | contract | add → read → pending=1 → ack → pending=0；`set_key/get_key` 往返 |
| 18 | `test_p060b_b08b_async_bus_delegation` | contract | monkeypatch `redis.asyncio.from_url` → publish JSON、subscribe 委托、close 调 `aclose` |
| 19 | `test_p060b_b09a_get_missing_and_idempotent` | boundary | `get_key` 缺失 → None；`delete_key` 转发；`close` 连续两次不抛 |
| 20 | `test_p060b_b09b_connection_error_not_swallowed` | contract | fake `publish` 抛 `redis.exceptions.ConnectionError("connection refused")` → 原类型抛出且消息含 `refused` |

### 4.3 `test_p060b_trading_worker.py`（5 例）

| # | 用例 | oracle | 断言要点 |
|---|---|---|---|
| 21 | `test_p060b_b10a_with_market_thread_wiring` | state | patch 重依赖 + `threading.Thread` 记录器；`main` 后恰有一条线程 target 为 `services.market_gateway.run_embedded` 且 `start()` 1 次 |
| 22 | `test_p060b_b11a_invalid_bus_choice` | boundary | `main(["--bus","bogus"])` → `SystemExit.code == 2` |
| 23 | `test_p060b_b11b_unusable_sqlite_path` | contract | `P054_SQLITE_PATH=tmp_path`（目录）+ patch `install_stop_handlers` → `sqlite3.OperationalError` 透传 |
| 24 | `test_p060b_b12a_heartbeat_key_value_ttl` | contract | `beat_once(key,value)` → fake bus 记录三元组；缺省 value 走 provider 或 `"<int>:0"` |
| 25 | `test_p060b_b12b_order_relay_to_stream` | state | 一条 outbox → `RelayLoop.run_once()==1` → `InMemoryBusAdapter.read` 得 1 条 → 再读 0；字段与 event 对应 |

### 4.4 `test_p060b_ws_api.py`（6 例）

| # | 用例 | oracle | 断言要点 |
|---|---|---|---|
| 26 | `test_p060b_b13a_mount_ws_routes` | contract | 双 hub + 异步 fake bus → `app.routes` 含 `/ws/orders`、`/ws/market` |
| 27 | `test_p060b_b14a_market_auth_failed_4401` | contract | `/ws/market` 无 ticket → `auth_failed` 帧 + close 4401 |
| 28 | `test_p060b_b14b_slow_consumer_1013` | state | 注入 clock：队满 → 超时 → `closed/close_code=1013` + `slow_consumer` 帧 |
| 29 | `test_p060b_b15a_missing_hub_no_mount` | boundary | hub 全 None / 仅一个 → 均不挂载、不抛；`app.state` 可为 None |
| 30 | `test_p060b_b16a_status_codes` | contract | 无 key → 401；有 key：`limit=999` → 422、`POST /api/snapshot` → 405、`/api/orders/missing` → 404 |
| 31 | `test_p060b_b16b_uncaught_exception_500` | boundary | 测试侧注册 `/boom` 抛错 → `raise_server_exceptions=False` 时 500（不测 event_log，见 D-B1） |

### 4.5 `test_p060b_adapters_frames.py`（7 例）

| # | 用例 | oracle | 断言要点 |
|---|---|---|---|
| 32 | `test_p060b_b17a_ctp_status_mapping` | cross-check | 48-55 逐值映射 + 未知 → `UNKNOWN`；先 submit 建立 ref，再用 `order_ref` 反查 coid |
| 33 | `test_p060b_b17b_ctp_submit_paths` | contract | 成功 → `SubmitAck(PENDING_NEW)`；`-2/-3` → `ChannelUnavailable`；其它非 0 → `ChannelRejected(code,reason)` |
| 34 | `test_p060b_b17c_ctp_queries` | contract | `query_trades` 行 → `FillReport`；`query_positions` → `instrument_id/volume`；无 transport → `ChannelUnavailable` |
| 35 | `test_p060b_b18a_mock_frames` | contract | 未知 kind 被忽略（`next_frame` → None）；reject 帧 → `ChannelRejected("E1","risk")` |
| 36 | `test_p060b_b18b_broker_api_placeholder` | state | 有 transport → connect 成功；submit/cancel/query_* 全 `ChannelUnavailable("not configured")` |
| 37 | `test_p060b_b19a_no_transport_degradation` | contract | ctp 无 transport：connect/submit → `ChannelUnavailable` 且消息含 `transport`；broker_api 无 transport → 含 `not configured` |
| 38 | `test_p060b_b19b_terminal_capability` | contract | 能力位（cancel/query=False）；四方法 → `CapabilityError("missing: ...")`；submit 写 CSV 头 + 行 + audit；`import_fills` 缺列 → `ValueError` |

---

## 5. 替身与注入策略（DD9 / F-13 单轨）

| 被测对象 | 替身 | 说明 |
|---|---|---|
| `SyntheticSource` RNG | 直接替换实例 `_rng` 为返回固定 gauss 的 stub | 仅测试侧；不改生产签名 |
| `SyncRedisBus` | monkeypatch `redis.Redis.from_url` → `FakeRedisClient` | 覆盖 publish/xadd/xreadgroup/xack/xautoclaim/xpending/set/get/delete/close；不触网 |
| `AsyncRedisBus` | monkeypatch `redis.asyncio.from_url` → `FakeAsyncRedisClient` + `asyncio.run` | 不引入 pytest-asyncio |
| `market_gateway._build_from_env` | monkeypatch `services.bus.SyncRedisBus` | 避免真实 Redis 构造 |
| `trading_worker.main` | patch 重依赖（store/gateway/adapter/EventLog/QueryScheduler/assemble/Heartbeat/start_threads/run_main_loop/shutdown） + `threading` 记录器 | 只测 `--with-market` 分支接线，不测真实交易 |
| `ws_routes` 异步 bus | `FakeAsyncBus`（P-055 先例） | `create_app` 挂载 + TestClient |
| `ConnectionHub` 时钟 | 注入 `clock` | 慢消费者确定性 |
| live adapters | 手写 fake transport | 不 import CTP SDK |

> **禁止**：新增 `_test` 开关、暴露私有属性、`testing=False` 分支。白名单不启用（F-13）。

---

## 6. 门禁与目标读数

| # | 门禁 | 命令 | P-060b 目标 |
|---|---|---|---|
| G1 | 全量 | `MPLBACKEND=Agg python -m pytest tests/ -q` | 全绿；collect **1652 → 1690**（1651 passed + 1 skipped 基线 +38） |
| G2 | golden | `pytest -q -k golden` | **22**，零重录 |
| G3 | P-059 | `pytest -q -k p059` | **63** |
| G4 | P-060 聚合 | `pytest -q -k p060` | **92**（54 + 38）；`-k p060b` **38** |
| G5 | 类型 | DESIGN §8 G5 命令（不含 tests） | **167 files / 0 error**（无新增源文件） |
| G6 | 格式 | `black --check .` | **343 → 348 unchanged**（+5 测试文件） |
| G7 | 覆盖率棘轮 | `scripts/coverage_snapshot.py --check` | P-060c 才交付脚本；本批记录 covA JSON，`services ≥85%` / `live ≥90%` / `market_gateway ≥75%` 为目标，未达按 F-15 登记 |
| G8 | 不变式 | `pytest -q tests/test_invariants.py` | 全绿 |
| G9 | 契约 | `pytest -q tests/test_contract_conformance.py` | 全绿 |
| G10 | 场景入口 | `python scripts/verify_scenario.py --list` | **18 条 / 7 层** |
| 守卫 | 零改动 | `git diff --stat -- core live services strategies filter agents` + `git diff --stat -- pyproject.toml uv.lock` | 空输出 |
| 守卫 | 依赖 | `uv lock --check` | exit 0 |
| 守卫 | 架构 | `lint-imports` | 3 kept |

> 基线口径：collect 1652 / golden 22 / p059 63 / mypy 167 files / black 343（@`4e813b4`）。覆盖率单文件目标来自 DESIGN §7；P-060b 只记录读数，四包 ≥88% 与分支首采属 P-060c。

---

## 7. 风险与回滚

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| `trading_worker.main` patch 过多导致测试脆弱 | 中 | 低 | 仅断言「分支接线」；不改生产；Step 6 复核替身清单 |
| `SyncRedisBus` fake 与真实 Redis 语义漂移 | 中 | 中 | 只覆盖协议字段/参数；真实路径仍由 P-055 `P054_TEST_REDIS_URL` 集成用例守护 |
| `services` 覆盖率未达 85% | 中 | 中 | 按 F-15 登记残余缺口 + PROGRESS 读数，不放宽 |
| 测试时长超 I10 | 低 | 低 | 无网络/无真实 IO；单文件目标 ≤10s |
| 发现 P1/P2 生产缺陷 | 低 | 高 | 按 DD8 独立 commit + 复现用例；若违 DD9 先升级用户裁决 |

**回滚**：5 个新增测试文件可整体删除；生产零改动，回滚无副作用。

---

## 8. Step 6 复审输入

1. **对码**：C-B01..C-B20 逐条与 `@4e813b4` 实际代码核对，行号/键名/语义是否准确。
2. **覆盖映射**：38 例是否覆盖 T-B01..B19 全部卡片；是否有「只测 getter/构造」的注水用例。
3. **oracle 阶梯**：每例是否至少为 contract/invariant/closed-form/cross-check/state/boundary，且不依赖 golden。
4. **偏差裁决**：D-B1/D-B2/D-B3 的处置是否成立；U-P060b-1 是否应登记。
5. **零改动**：替身清单是否会被判为 seam；是否存在必须改生产才能测的缺口（若有，须提 U 项而非擅自改）。
6. **门禁算术**：1652+38=1690 / 54+38=92 / black 343+5=348 是否成立。
7. **确定性**：T-B01/T-B14/T-B12 是否无当前时间/随机/网络依赖（时钟与 RNG 均注入）。

---

## 9. Step 6 IMPL 异构复审记录（2026-12-02）

> **复审员**: 独立只读 agent（Explore，作者 ≠ 复审员，异构成立）
> **结论**: **PASS-WITH-COMMENTS**；**0 P1 / 0 P2 / 3 P3**
> **对码**: C-B01..C-B20 行号、键名、默认值、异常语义与 `services/`、`live/adapters/` 实际代码**未见不符**；38 例覆盖 T-B01..T-B19，oracle 标签属于 DD2 词表；替身策略符合 DD9/F-13。

| # | 级别 | 复审意见 | 处置 | 落点 |
|---|---|---|---|---|
| R-B1 | P3 | D-B1 属实：`services/api.py` 无全局 exception handler / `event_log` 落账 | 维持 D-B1；Step 9 只测默认 500；登记 **U-P060b-1**（P3 决策，本批不实现） | §3 / §4.4 #31 |
| R-B2 | P3 | D-B2 属实：`broker_api.py` 无帧解析，行为由 `mock.py` 覆盖 | 维持 D-B2；T-B18a/b 按替代策略落码 | §3 / §4.5 #35-36 |
| R-B3 | P3 | D-B3 属实：`trading_worker.main` 无独立配置校验 | 维持 D-B3；T-B11a/b 按 argparse + sqlite 透传落码 | §3 / §4.3 #22-23 |

> **放行结论**：无阻断项，可进入 Step 7 CHECKLIST；Step 9 落码时须保持 38 例计数与 §6 门禁目标不变。

---

## 10. Step 8 一致性复审记录（2026-12-02）

> **复审员**: 同一独立只读 agent（作者 ≠ 复审员）
> **结论**: **PASS-WITH-COMMENTS**；**0 P1 / 0 P2 / 3 P3**

| # | 级别 | 意见 | 处置 |
|---|---|---|---|
| C-B8-1 | P3 | IMPL 头部状态仍写「待 Step 6」，落后于 §9 已完成的复审 | 已更新头部状态为 Step 5-9 完成 |
| C-B8-2 | P3 | CHECKLIST 实测列在 Step 8 阶段保持 `[待 Step 9]`，需确认 Step 8 只做一致性、不回填 | 属预期；Step 9 完成后已统一回填 ✅ |
| C-B8-3 | P3 | DESIGN §8 G5 的 mypy 基线 `160 → 161` 与当前 `167` 存在历史差 | 已在 CHECKLIST 头部加口径说明：P-061/U-TSP-1 增量所致，P-060b 目标 167·0 |

> **机械核对**：5 文件 13+7+5+6+7=38；T-B01..B19 全覆盖；门禁算术 1652+38=1690 / 54+38=92 / 343+5=348 三处一致；D-B1..D-B3 已回写 CHECKLIST E 组；RULE-1 无预填；链接可解析。
