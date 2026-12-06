# RESEARCH — A-02 服务层守护线程容错、存活监控与 readiness

> **批次**：A-02（架构审计 P1；来源 [REVIEW_framework_audit_2026-12-04 §A-02](REVIEW_framework_audit_2026-12-04.md#L57-L69)）
> **日期**：2026-12-06
> **基线**：`c0920e3`；collect **1798**；全量 **1797 passed + 1 skipped**（A-01c 收口读数，本 Step 仅复跑 collect）；`-k p060b` **38**；mypy 167 / black 353 / lint-imports 3 kept / `uv lock --check` exit 0。
> **下游**：[DESIGN](DESIGN_a_02_service_thread_resilience.md) / [IMPL](IMPL_a_02_service_thread_resilience.md) / [CHECKLIST](CHECKLIST_a_02_service_thread_resilience.md)
> **状态**：Step 1-2 完成（两轮 PASS-WITH-COMMENTS，P1/P2 清零）；Step 3 起见 DESIGN。

---

## 0. 结论摘要

1. **问题**：relay / consumer / market 三守护线程的循环体只有局部 `try`，store 或 Redis 的瞬时异常会直接终止线程；trading 心跳由独立线程写，relay 死后心跳仍新鲜，`/health/ready` 继续 200；`shutdown` 只 `join(timeout=5)` 不校验；`main` 无线程存活监控。
2. **E2 实证（本 Step 新增）**：7 类注入全部在 2s 内使目标线程 `is_alive=False`（relay 的 `pending_outbox`/`mark_sent`、consumer 的 `stream_pending`/`set_key`、market 的 `run_once`/`set_key`、heartbeat 的 `set_key`）；relay 死后 trading 心跳仍新鲜且 `evaluate_readiness` 返回 **200 ok**；market 死且心跳 key 缺失时仍 **200 ok**；卡死线程 `is_alive=True` 时 `shutdown` 仍正常返回 `None` 且从不调用 `is_alive`。
3. **推荐方案 M-B**：三处循环统一「每轮异常隔离 + 指数退避 + 连续失败计数 + 结构化日志」；新增**线程存活快照**（独立 Redis key，JSON + TTL，由心跳线程写入）；readiness 增加 `thread_dead:<name>` / `thread_stalled:<name>` / `threads_unavailable` 原因（持续 30s 无成功即 stalled）并暴露 `relay_last_unsent`（仅观测，不设阈值）；`shutdown` 校验 `is_alive` 并返回卡死线程列表，`main` 以非零码退出；主循环巡检线程存活，发现死亡即 fail-fast。
4. **边界**：不引入自动重启线程或进程内 supervisor；不改变既有心跳 key 格式（`<ts>:<int>`）；不解决 A-12（非时间戳心跳判新鲜）；market 仅在 `--with-market` 实际启动时登记，避免单机模式误红。
5. **证据**：代码事实 22 条（C-A02-1..22，E3 + E2）+ 外部 T1 3 条（Python 3.12 threading、Kubernetes probes、Redis EXPIRE/SET）+ 仓内 T1 1 条（P-060b IMPL）。

---

## 1. 问题陈述

### 1.1 背景

P-054/P-060b 的实时装配为：`trading_worker.main` 启动 relay、consumer、heartbeat 三个守护线程（`--with-market` 再起 market），主线程跑 `run_main_loop`；API worker 通过 Redis 心跳判断 `/health/ready`。当前容错只在局部：

- relay 只把**发布失败**转成 `PublisherFailure` 并退避；SQLite 读写失败没有兜底。
- consumer 只把 **`run_once`** 包进 `try`；心跳写入在 `try` 外。
- market 循环、heartbeat 循环完全没有 `try`。
- 心跳线程与 relay/consumer 解耦，导致「心跳新鲜」不等于「业务线程存活」。
- 关停只 `join(timeout=5)`，不确认线程是否真退出；`main` 不检查线程状态、不返回退出码。

### 1.2 A-02 边界

**本批做**：

- relay / consumer / market / heartbeat 四类循环的异常隔离与退避（线程不因瞬时异常退出）。
- 线程存活状态的进程内注册 + 跨进程暴露（Redis 快照 key）；readiness 纳入线程存活（`thread_dead:<name>` / `thread_stalled:<name>`），`relay_last_unsent` 仅 body 回显。
- `shutdown` 的 join 结果校验与非零退出；主循环对守护线程的存活巡检（fail-fast）。
- 「relay 线程被 kill 后 readiness 转红」的集成测试与其它回归测试。

**本批不做**：

- 自动重启已死线程、线程池化、进程内 supervisor 或主从切换（登记 O-A02-1）。
- 引入 asyncio / 重写事件循环（登记 O-A02-2）。
- 改变既有心跳 key 名称或 `<ts>:<int>` 值格式；A-12 的「非时间戳负载判新鲜」不在本批。
- A-05 的 bus/loop/settings 全量参数化（但新增参数须可被 A-05 接管，见 U-A02-6）。
- 真实 Redis / 真实 SQLite 锁竞争的端到端故障演练（E2 用同接口替身注入，Step 9 用真实线程 + InMemoryBus）。

### 1.3 术语

| 术语 | 定义 |
|---|---|
| 守护线程 | `daemon=True` 的线程；解释器退出时被强制终止，资源可能不释放（S1） |
| 守卫循环 | 每轮迭代整体包在 `try/except Exception` 内、失败后退避并继续的循环 |
| 存活快照 | 心跳线程周期性写入 Redis 的 JSON：每个已启动线程的 `alive` / `last_ok` / `failures` / `last_error` |
| readiness | `/health/ready` 的判定：进程是否具备「继续接流量/继续扇出」的能力 |
| 假绿 | 业务线程已死但 readiness 仍返回 200 |
| fail-fast | 主循环检测到守护线程死亡后，置位 stop_event 并以非零码退出，交由外层 supervisor 重启 |
| 退避 | 连续失败后按 1/2/4/8/16/30s 递增等待，成功一轮后归零 |

---

## 2. 代码事实（C-A02-1..22）

### 2.1 守护循环与异常边界

| ID | 事实 | 证据 |
|---|---|---|
| C-A02-1 | `RelayLoop.run` 只捕获 `PublisherFailure`；`run_once` 抛出的其它异常（`pending_outbox` / `mark_sent` 的 SQLite 错误）直接终止 relay 线程 | [outbox_relay.py L69-77](../services/outbox_relay.py#L69-L77) |
| C-A02-2 | `RelayLoop.run_once` 中 `pending_outbox`（L41）与 `mark_sent`（L57）无保护；仅 `publisher.add`（L50-56）被捕获，失败时先 `sleep(backoff)` 再抛 `PublisherFailure` | [outbox_relay.py L40-63](../services/outbox_relay.py#L40-L63) |
| C-A02-3 | `ConsumerLoop.run` 只把 `run_once` 包进 `try`；`last_autoclaim` 更新、`stream_pending`、`set_key` 在 `try` 外（L148-152），Redis 抖动即线程退出 | [outbox_relay.py L127-154](../services/outbox_relay.py#L127-L154) |
| C-A02-4 | `ConsumerLoop.run_once` 的 read/publish/ack 异常会被 `run` 的 `try` 接住并固定 `sleep(1.0)` 重试；consumer 心跳由 consumer 线程自己写（`<ts>:<pending>`） | [outbox_relay.py L103-125](../services/outbox_relay.py#L103-L125)、[L150-152](../services/outbox_relay.py#L150-L152) |
| C-A02-5 | `market_gateway.serve` 循环无 `try`：`gateway.run_once()`（L86）或 `bus.set_key`（L88）任一失败即行情线程死亡 | [market_gateway.py L72-89](../services/market_gateway.py#L72-L89) |
| C-A02-6 | `Heartbeat.run` 无 `try`：`beat_once`（L263-270）的 `bus.set_key` 失败会杀死心跳线程，且不会自动恢复 | [trading_worker.py L272-274](../services/trading_worker.py#L272-L274) |

### 2.2 心跳、存活与 readiness

| ID | 事实 | 证据 |
|---|---|---|
| C-A02-7 | `start_threads` 直接以原始 `run` 为 target 起 2-3 个 daemon 线程，返回线程列表；无线程健康注册、无守卫包装 | [trading_worker.py L64-83](../services/trading_worker.py#L64-L83) |
| C-A02-8 | `main` 的 heartbeat value provider 为 `f"{int(time.time())}:{relay.last_unsent}"`；heartbeat 是独立线程，relay 死后仍继续写 | [trading_worker.py L204-210](../services/trading_worker.py#L204-L210)、[L255-278](../services/trading_worker.py#L255-L278) |
| C-A02-9 | `run_main_loop` 只做 `gateway.poll()` + 周期 `_safe_patrol`；不检查任何守护线程 `is_alive()` | [trading_worker.py L127-144](../services/trading_worker.py#L127-L144) |
| C-A02-10 | `shutdown` 顺序为「置位 → 心跳 stop → `join(timeout=5)` → `gateway.shutdown()`」，不检查 join 后 `is_alive()`，返回 `None`；`main` 无退出码 | [trading_worker.py L147-160](../services/trading_worker.py#L147-L160)、[L219-234](../services/trading_worker.py#L219-L234)、[L280-281](../services/trading_worker.py#L280-L281) |
| C-A02-11 | `build_heartbeat_reader` 只读 `p054:trading:heartbeat` 与 `p054:consumer:heartbeat`；`_fresh` 按 `<ts>` 与 `ready_staleness_seconds` 判定，非时间戳负载直接判 True | [api_worker.py L50-73](../services/api_worker.py#L50-L73) |
| C-A02-12 | `evaluate_readiness` 的原因集只有 `stale_trading` / `stale_consumer` / `db_uninitialized` / `db_unreadable` / `recovery_incomplete` / `recovery_failed`；无线程存活信息 | [api.py L35-57](../services/api.py#L35-L57) |
| C-A02-13 | `/health/ready` 只消费 `app.state.heartbeat_reader` 与 store；reader 为 `None` 时只做 store/recovery 检查 | [api.py L193-201](../services/api.py#L193-L201) |
| C-A02-14 | market 心跳 key 默认 `p054:market:heartbeat`（L78）并在 L88 写入，但**全仓 `*.py` 无读取点**；行情线程死亡不会被任何健康检查发现 | [market_gateway.py L78](../services/market_gateway.py#L78)、[L84-89](../services/market_gateway.py#L84-L89) |
| C-A02-15 | `--with-market` 把 market 线程追加到 `threads`，与 relay/consumer/heartbeat 共用 stop_event；无独立健康登记 | [trading_worker.py L211-218](../services/trading_worker.py#L211-L218) |

### 2.3 配置、退避与测试设施

| ID | 事实 | 证据 |
|---|---|---|
| C-A02-16 | 配置已有 `heartbeat_interval_seconds=1.0` / `heartbeat_ttl_seconds=10` / `ready_staleness_seconds=3.0` / outbox batch/poll；无线程健康 key、退避、required-threads 配置 | [config.py L29-34](../services/config.py#L29-L34) |
| C-A02-17 | 三处退避口径不一致：relay 为 `(1,2,4,8,16,30)` 且 `_failures` 成功后归零；consumer 固定 `sleep(1.0)`；market 无退避 | [outbox_relay.py L26](../services/outbox_relay.py#L26)、[L54-56](../services/outbox_relay.py#L54-L56)、[L144-146](../services/outbox_relay.py#L144-L146)、[market_gateway.py L84-89](../services/market_gateway.py#L84-L89) |
| C-A02-18 | `_safe_patrol` 已是「局部 try/except + 结构化 `_log`」的仓内先例，可作为守卫循环的形态参考 | [trading_worker.py L120-124](../services/trading_worker.py#L120-L124) |
| C-A02-19 | `last_unsent` 仅在成功批次后赋值；relay 死在 `run_once` 中时保留上一次值（或初值 0），心跳仍会把它当作最新状态上报 | [outbox_relay.py L37](../services/outbox_relay.py#L37)、[L60](../services/outbox_relay.py#L60) |
| C-A02-20 | 健康测试只覆盖「心跳 stale → 503」：`hm2` 只传 `trading=False`，`hm3` 只传 `consumer=False`；没有线程死亡、market、快照缺失场景 | [test_p054_health_metrics.py L38-49](../tests/test_p054_health_metrics.py#L38-L49) |
| C-A02-21 | P-060b 共 **38 例**（market 13 / bus 7 / worker 5 / ws 6 / adapters 7），线程相关替身为 `_FakeThread` / `_Stop` / `_HeartbeatBus`；没有循环容错或存活监控用例 | [IMPL_p060b §1.1](IMPL_p060b_implementation.md#L21-L30)、[test_p060b_market_gateway.py L40-59](../tests/test_p060b_market_gateway.py#L40-L59)、[test_p060b_trading_worker.py L23-45](../tests/test_p060b_trading_worker.py#L23-L45) |
| C-A02-22 | `InMemoryBus` / `InMemoryBusAdapter` 已提供 `set_key` / `get_key` / `stream_pending` / `read` / `add`，可在 Step 9 用真实线程 + 内存替身做集成测试，无需真实 Redis | [bus.py L79-86](../services/bus.py#L79-L86)、[L221-258](../services/bus.py#L221-L258) |

### 2.4 E2 探针（2026-12-06，Python 3.12.11 @ `c0920e3`）

**方法**：探针脚本位于仓库外 `C:\Users\Peng\AppData\Local\Temp\a02_step1_probe.py`；以真实 `threading.Thread` 启动被测循环，store/bus 用同接口替身注入异常，`threading.excepthook` 记录未捕获异常，2s 后读 `is_alive()`。执行命令：

```powershell
$env:PYTHONIOENCODING="utf-8"; .\.venv\Scripts\python.exe C:\Users\Peng\AppData\Local\Temp\a02_step1_probe.py
```

**预置**：E2-2 的 fake store 先返回 1 条 pending 行；E2-8 的 fake store `recovery_state="complete"` 且 `max_outbox_seq()=0`；E2-9 预置 trading/consumer 心跳为健康值。

**线程死亡（7 场景，全部 `thread_alive_after_2s=false`）**：

| # | 注入 | 未捕获异常 | 线程 |
|---|---|---|---|
| E2-1 | `RelayLoop.store.pending_outbox` 抛 `sqlite3.OperationalError("database is locked")` | `OperationalError` | `p054-relay` 同构循环 |
| E2-2 | `RelayLoop.store.mark_sent` 抛 `sqlite3.OperationalError("disk I/O error")` | `OperationalError` | 同上 |
| E2-3 | `ConsumerLoop` 的 `bus.set_key` 抛 `ConnectionError` | `ConnectionError` | `p054-consumer` 同构循环 |
| E2-4 | `ConsumerLoop` 的 `bus.stream_pending` 抛 `ConnectionError` | `ConnectionError` | 同上 |
| E2-5 | `market_gateway.serve` 的 `bus.set_key` 抛 `ConnectionError` | `ConnectionError` | `p054-market` 同构循环 |
| E2-6 | `market_gateway.serve` 的 `gateway.run_once` 抛 `RuntimeError` | `RuntimeError` | 同上 |
| E2-7 | `Heartbeat.beat_once` 的 `bus.set_key` 抛 `ConnectionError` | `ConnectionError` | `p054-heartbeat` 同构循环 |

**假绿与关停（3 场景）**：

| # | 场景 | 读数 |
|---|---|---|
| E2-8 | relay 线程因 `pending_outbox` 异常死亡，同时 heartbeat 线程每 50ms 写 `<ts>:0` | `relay_thread_alive=false`；trading 心跳 `1796543784:0` 且 `fresh=true`；`evaluate_readiness` → **200 `{"status":"ok","degraded":false}`** |
| E2-9 | market 线程因 `run_once` 异常死亡，trading/consumer 心跳保持健康 | `market_thread_alive=false`；`p054:market:heartbeat=null`；`evaluate_readiness` → **200 ok**（reader 不读 market key） |
| E2-10 | 传 `is_alive()` 恒 True 的卡死线程给 `shutdown` | `join(5.0)` 被调用；**`is_alive` 从未被调用**；返回 `None`；随后照常 `gateway.shutdown()` |

**证据边界**：E2 是线程级注入（fake store/bus），不是真实 SQLite 锁竞争或真实 Redis 断连；真实依赖路径由 Step 9 的集成测试与 CI 门禁覆盖。探针脚本不入库（避免仓库污染），Step 9 将把关键场景固化为 pytest 红→绿用例。

---

## 3. 外部证据与关键结论映射

### 3.1 来源清单

| ID | 来源 | 层 | 版本/日期 | 用途 |
|---|---|---|---|---|
| S1 | Python 3.12 `threading` 官方文档 | T1 | 3.12.15（2026-12-06 抓取） | 未捕获异常终止线程但进程存活；`is_alive` / `join`；daemon 线程 abrupt stop |
| S2 | Kubernetes「Configure Liveness, Readiness and Startup Probes」 | T1 | 2026-12-06 抓取 | readiness 成功才接流量、失败即摘流量的语义 |
| S3 | Redis `SET` / `EXPIRE` 官方文档 | T1 | 2026-12-06 抓取 | `SET ... EX seconds`；过期后 key 自动删除 |
| S4 | 本仓 [IMPL_p060b](IMPL_p060b_implementation.md) C-B04/C-B12/C-B14/C-B16 | T1（仓内） | `4e813b4` | 现有循环与关停形态：raw loop、daemon、join 5s |

### 3.2 关键结论 × 来源映射

| 结论 | 内容 | 来源 | 置信度 |
|---|---|---|---|
| K1 | 未捕获异常只终止该线程，进程继续运行；线程转为 not alive，异常交 `threading.excepthook`。因此不能依赖「进程还活着」发现守护线程死亡，必须在线程体内兜底或在主线程巡检 | S1、E2-1..7、C-A02-1/3/5/6 | 高 |
| K2 | daemon 线程在解释器退出时被强制终止，资源（文件、数据库事务等）可能不释放；`join(timeout)` 返回不代表线程已退出，必须再查 `is_alive()` | S1、C-A02-7/10、E2-10 | 高 |
| K3 | readiness 的语义是「能否接流量」：成功才接、失败即摘流量。后台消费者死亡后继续 200，会把流量/重试导向一个不再扇出的实例 | S2、E2-8/9、C-A02-12/13 | 高 |
| K4 | Redis TTL key 到期自动删除，因此「快照/心跳消失」是线程死亡或进程死亡的天然兜底信号；但前提是**有读取方**（market key 当前没有） | S3、C-A02-11/14、E2-9 | 高 |
| K5 | 心跳写者与业务执行者解耦时，「key 新鲜」≠「业务线程存活」；需要独立的每线程存活状态，而不是只看一个聚合心跳 | C-A02-8/11、E2-8 | 高 |
| K6 | 仓内已有局部容错先例（`_safe_patrol`），但三处退避不一致；守卫循环应统一退避口径，同时保留 relay `PublisherFailure` 的既有「先退避再抛」语义，避免二次等待 | C-A02-17/18、E2-1..7 | 高 |
| K7 | consumer 心跳由 consumer 自己写：consumer 死亡后心跳会在 `ready_staleness_seconds`（3s）后转 stale；而 relay 死亡后 trading 心跳由独立线程续写，**永远不会转 stale**。两者的失效模式不对称，正是需要快照的原因 | C-A02-3/8/11、E2-8 | 高 |

> **单源声明**：S2 只提供 readiness 的通用语义，不规定「必须监控哪些线程」；本仓把 relay/consumer/market 纳入 readiness 是设计选择（K3 + 审计建议），不是外部共识。

---

## 4. 方案候选与推荐

### 4.1 总体方案

| 方案 | 做法 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| **M-A 仅加 try/except** | 每个循环外包一层 `except Exception: sleep(1); continue` | 改动最小 | 无计数/告警/退避；readiness 仍假绿；故障时刷屏或忙等 | 拒绝（单独不够） |
| **M-B 守卫循环 + 存活快照 + readiness + 关停校验（推荐）** | 统一守卫与退避；心跳线程写线程快照；readiness 读快照；shutdown 校验；主循环 fail-fast | 完整覆盖审计 5 点；改动集中在 `services/`；可用假件与真实线程测试 | 新增一个 Redis key 与若干签名参数；需保持向后兼容 | **采纳** |
| **M-C 自动重启死线程** | 监控线程发现死亡后重新 `Thread.start()` | 自愈 | 线程状态/重复 start/重启风暴/关停竞态复杂；可能掩盖根因；审计未要求 | 拒绝（登记 O-A02-1） |
| **M-D 改 asyncio / 单事件循环** | 用 async task 替代守护线程 | 根治并发模型 | 跨架构，冲突 A-05/服务拆分，改动面过大 | 拒绝（登记 O-A02-2） |
| **M-E 仅依赖容器/进程 supervisor** | 交给 k8s/systemd 重启 | 不改代码 | 不覆盖单机/`--with-market`；readiness 仍绿导致 supervisor 不重启 | 拒绝作为唯一手段（保留为外层） |

**推荐组合**：M-B + 部署层 supervisor（外层，不在本批）。守卫循环负责「瞬时故障不退出」，快照/readiness 负责「真死了要可见」，主循环 fail-fast 负责「真死了要退出让 supervisor 接管」。

### 4.2 关键子决策（Step 3 需逐条定稿）

| ID | 决策 | 推荐 | 被拒绝的替代方案 | 拒绝理由/代价 |
|---|---|---|---|---|
| D1 | 守卫实现位置 | 新增 `services/runtime.py`：`guarded_loop` / `backoff_delay` / `ThreadHealth` | 各文件重复 10 行；或放进 `outbox_relay.py` 被 market 反向导入 | 重复易漂移；反向导入造成不必要耦合 |
| D2 | 存活信号载体 | 心跳线程写独立 key（如 `p054:threads:trading`，JSON + TTL）；body 仅观测 `relay_last_unsent`，不参与 200/503 判定 | 扩展 trading 心跳 value；每线程独立 key | 扩展 value 会破坏 `<ts>:<int>` 解析（A-12 邻近）；每线程 key 数量多且缺少 `failures/last_error` 聚合 |
| D3 | market 是否纳入 | 快照只列「实际启动」的线程；`--with-market` 才登记 market | 无条件要求 market | 单机/独立 API 模式会永久误红 |
| D4 | 线程真死后的策略 | 主循环检测到 `is_alive=False` → 置位 stop + 非零退出（fail-fast） | 自动重启；静默继续 | 自动重启掩盖根因且状态重建复杂；静默继续就是当前缺陷 |
| D5 | shutdown 卡死处置 | 返回卡死线程名列表；`main` 清理后以非零码退出 | 强制 kill；只记日志 | Python 无安全强杀；只记日志等于现状 |
| D6 | 可观测性 | 结构化日志（`thread_fault` / `daemon_thread_dead`）+ 快照内 `failures`；Prometheus 新指标可选 | 只加 Prometheus 指标；只加日志 | 指标需改 metrics schema 与测试；日志已满足审计「结构化告警」 |

### 4.3 验收测试锚点（Step 7/9 用）

| ID | 场景 | 预期 |
|---|---|---|
| TA-1 | relay 的 `pending_outbox` / `mark_sent` 抛异常 | 循环不退出；失败计数递增；退避被调用；下一轮继续 |
| TA-2 | consumer 的 `stream_pending` / `set_key` 抛异常 | 循环不退出；心跳写失败被计数；恢复后继续 |
| TA-3 | market 的 `run_once` / `set_key` 抛异常 | 循环不退出；失败后可继续出帧/写心跳 |
| TA-4 | heartbeat 的 `set_key` 抛异常 | 心跳线程不退出；Redis 恢复后继续心跳 |
| TA-5 | 用启动后立即退出的 target 模拟 relay 线程死亡（绕开守卫循环），心跳线程继续写快照；另加一条真实 relay 线程抛 `SystemExit`（`BaseException`，守卫只捕 `Exception`）退出的用例 | 快照存在且 `relay.alive=false`（不依赖 `SNAPSHOT_REQUIRED` flag）；`evaluate_readiness` → 503，原因含 `thread_dead:relay` |
| TA-6 | `--with-market` 启动后 market 线程死亡 | 快照存在时 503 含 `thread_dead:market`；未启动 market 时无该原因 |
| TA-7 | `shutdown` 遇到 `is_alive=True` 的线程 | 返回卡死线程名；`main` 退出码非零 |
| TA-8 | 既有 `evaluate_readiness(store, heartbeats=...)` 调用不传新参数 | 行为不变（向后兼容） |
| TA-9 | 快照 key 缺失/过期 | 503 `threads_unavailable`（仅当 reader 启用快照检查） |
| TA-10 | 线程存活但 30s 无成功 | 503 `thread_stalled:<name>`（`heartbeat` 除外） |
| TA-11 | heartbeat 线程 `SystemExit` 真死 | 快照停更 + trading 心跳 stale → 503 |

---

## 5. 未决项（U-A02-1..10）

| ID | 事项 | 本批处置 | 判据 | 触发条件 | 当前倾向 | 证据 |
|---|---|---|---|---|---|---|
| U-A02-1 | 瞬时失败后继续还是退出 | **继续 + 计数 + 退避**；真死由主循环 fail-fast；持续 30s 无成功 → `thread_stalled` 503（设计补强） | 注入异常后线程仍 alive；持续失败 30s 后 ready 转红 | 若出现「持续失败但线程活着」的雪崩 | 继续 + 30s stall | E2、K1 |
| U-A02-2 | 存活信号载体 | **独立快照 key（JSON + TTL）** | relay 死后一个心跳周期内快照 `alive=false` | 若 Redis 写放大成为问题 | 快照 | K5、D2 |
| U-A02-3 | market 是否纳入 readiness | **按启动登记**；未启动不检查 | 单机模式无 `thread_dead:market` | 若 API 与 market 强绑定部署 | 按启动 | K3、D3 |
| U-A02-4 | shutdown 卡死是否强杀 | **不杀**；返回列表 + 非零退出 | 卡死线程被记录且进程退出码非零 | 若出现不可中断阻塞需外部 kill | 不杀 | K2、D5 |
| U-A02-5 | 线程死亡后是否自动重启 | **不重启**；fail-fast 交外层 | 主循环检测后置位 stop | 若部署层无重启能力 | fail-fast | D4、O-A02-1 |
| U-A02-6 | 退避参数是否配置化 | **本批常量统一**；A-05 再接管 | 三处退避读数一致 | 若 A-05 先落地 | 常量 | C-A02-17 |
| U-A02-7 | 心跳 value 是否扩展 | **不扩展**；快照独立 key | 既有 `<ts>:<int>` 测试不变 | 若 A-12 同批修复 | 不扩展 | C-A02-11、K5 |
| U-A02-8 | consumer 心跳写失败是否算故障 | **计入 failures；瞬时失败不红，≥30s 无成功 → `thread_stalled` 503（DESIGN D4 补强）** | 心跳恢复后快照 `last_ok` 前进 | 若 Redis 持续不可用 | 计数 + 30s stall | C-A02-4 |
| U-A02-9 | 快照缺失如何判定 | **默认不要求快照存在**（`P054_THREADS_SNAPSHOT_REQUIRED=0`，仅门控「缺失→503」）；快照存在时 `alive=false` 始终生效；启用后缺失 → 503；滚动升级先 trading 后 api（或 60s 启动宽限） | 旧 worker + 新 api 不因缺快照转红；启用后缺快照 503 | 若滚动升级出现新旧 worker 混跑 | 默认不要求存在/启用后 503 | K4、TA-9 |
| U-A02-10 | 是否新增 Prometheus 指标 | **本批结构化日志 + 快照 failures**；指标登记 **O-A02-8** | 日志字段可解析 | 若运维要求告警规则 | 日志优先 | D6 |

---

## 6. 影响面

| 文件 | 改动 | 风险 |
|---|---|---|
| `services/runtime.py`（新，D1） | 守卫循环、退避、线程健康注册/快照序列化 | 新模块需过架构契约；避免反向依赖 |
| `services/outbox_relay.py` | relay 全量异常隔离；consumer 心跳段纳入 `try`；失败计数 | 需保留 `PublisherFailure` 既有退避语义，避免双 sleep |
| `services/market_gateway.py` | `serve` 加守卫与退避；失败计数 | 不改变正常帧节奏；`hz<=0` 既有语义保持 |
| `services/trading_worker.py` | `Heartbeat` 守卫；快照写入；`start_threads` 注册；`run_main_loop` 巡检；`shutdown` 返回值/退出码 | `main` 签名与测试替身需兼容；`once` 模式行为不变 |
| `services/api_worker.py` | 读取快照 key，返回线程状态 + `relay_last_unsent` | 新旧 worker 混跑时快照缺失（U-A02-9） |
| `services/api.py` | `evaluate_readiness` 增加可选 `threads` 参数并产生 `thread_dead:<name>` / `threads_unavailable` 原因；`relay_last_unsent` 仅 body 回显 | 默认参数必须保持既有调用不变（TA-8） |
| `services/config.py` | 可选：快照 key、退避、required-threads | A-05 会接管；本批避免重复配置 |
| `tests/test_a02_thread_resilience.py`（新） | TA-1..TA-11 | Step 9 先红后绿 |
| `docs/PROGRESS.md` / `CHANGELOG.md` | 批次记录 + A-01 行 `partial`→`done`（T3 文档债） | 纯文档 |

---

## 7. 观测项（O-A02-1..8，不纳入本批）

| ID | 观测 | 处置 |
|---|---|---|
| O-A02-1 | 自动重启已死线程 / 进程内 supervisor | 记录；若 fail-fast + 部署层重启不足再评估 |
| O-A02-2 | asyncio 单事件循环替代守护线程 | 记录；与 A-05/服务拆分一起评估 |
| O-A02-3 | A-12：非时间戳心跳负载被 `_fresh` 判为新鲜 | 独立条目；本批不改 |
| O-A02-4 | 自动重启后的状态重建（consumer group / `last_unsent`） | 记录；依赖 O-A02-1 |
| O-A02-5 | 部署层 liveness/readiness（k8s probe）与进程外 supervisor | 记录；本批只保证进程内信号正确 |
| O-A02-6 | `gateway.poll()` 异常直接终止主进程（当前无 try） | 记录；Step 3 已裁决：维持 fail-fast 语义不包装（DESIGN §4.6 未改动主循环 gateway.poll） |
| O-A02-7 | `relay_last_unsent` 阈值告警（outbox 积压超阈值 → 503/告警） | 记录；依赖 A-06 与 metrics，本批只暴露观测值 |
| O-A02-8 | Prometheus 指标（`thread_fault` 计数 / 快照 failures 暴露为 gauge） | 记录；本批以结构化日志 + 快照 failures 承载，指标随 A-06/metrics 一并评估（U-A02-10） |

---

## 8. 证据与门禁基线

| 项 | 基线（`c0920e3`） |
|---|---|
| collect | **1798**（本 Step 复跑） |
| 全量 | **1797 passed + 1 skipped**（A-01c 收口读数；HEAD 为纯文档提交） |
| `-k p060b` | **38**（本 Step 复跑） |
| mypy | 167 files / 0 errors（A-01c 收口读数，本 Step 未复跑） |
| black | 353 unchanged（同上） |
| lint-imports | 3 kept / 0 broken（同上） |
| `uv lock --check` | exit 0（同上） |
| `NUMBA_DISABLE_JIT=1` 子集 | 80 passed（同上） |
| E2 探针 | 10 场景（7 线程死亡 + 3 假绿/关停），2026-12-06 |

---

## 9. 文献验证表（Step 2 用）

| 引用 | ID | 验证方式 | 状态 |
|---|---|---|---|
| Python `threading` 未捕获异常/is_alive/daemon | https://docs.python.org/3.12/library/threading.html（3.12.15，2026-12-06） | WebFetch 原文逐行读取 | 已验证（T1 命中） |
| Kubernetes readiness 探针语义 | https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/（2026-12-06） | WebFetch 原文读取 | 已验证（T1 命中） |
| Redis `SET ... EX` | https://redis.io/docs/latest/commands/set/（2026-12-06） | WebFetch 原文读取 | 已验证（T1 命中） |
| Redis `EXPIRE` 到期删除 | https://redis.io/docs/latest/commands/expire/（2026-12-06） | WebFetch 原文读取 | 已验证（T1 命中） |
| 仓内 P-060b 循环/关停事实 | [IMPL_p060b](IMPL_p060b_implementation.md) C-B04/C-B12/C-B14/C-B16 @`4e813b4` | 本地源码与文档逐行核对 | 已验证（T1 仓内） |

---

## 10. Step 2 异构复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 2 P2 / 4 行号偏移 / 3 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | U-A02-9 快照缺失即 503，滚动升级会误红 | 改为默认关闭（`P054_THREADS_SNAPSHOT_REQUIRED=0`），启用后缺失 503；升级顺序先 trading 后 api（或 60s 宽限） |
| P2-2 | `relay_last_unsent` 只暴露未设阈值 | 明确为仅观测、不参与判定；阈值告警登记 O-A02-7 |
| 行号-1 | C-A02-4 的 consumer 自写心跳应为 L150-152 | 已改 |
| 行号-2 | C-A02-6 `Heartbeat.run` 应为 L272-274 | 已改，并注明 `beat_once` L263-270 |
| 行号-3 | C-A02-17 relay 退避元组应为 L26 | 已改 |
| 行号-4 | C-A02-21 `_Stop`/`_HeartbeatBus` 位于 market_gateway 测试 | 补 `test_p060b_market_gateway.py L40-59`，修正 trading_worker 引用 |
| P3-1 | TA-5 仅线程级替身 | 增加真实 relay 线程抛 `SystemExit` 的用例 |
| P3-2 | E2 预置未声明 | 补 E2-2/E2-8/E2-9 预置说明 |
| P3-3 | §8 部分基线未标来源 | 统一标注「A-01c 收口读数，本 Step 未复跑」 |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 2 P3（措辞一致性）。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | 「默认关闭快照校验」表述过宽，与 TA-5 期望 503 冲突 | 改为「默认不要求快照存在」；flag 仅门控「缺失→503」，`alive=false` 在快照存在时始终生效；TA-5/TA-6 注明 |
| P3-2 | §1.2/§6 仍把 `relay_last_unsent` 写成 readiness 判定输入 | 改为仅 body 回显；判定只由 `threads` 产生原因 |

**状态**：Step 2 完成（两轮均为 PASS-WITH-COMMENTS，P1/P2 清零）；可进 Step 3 DESIGN。
