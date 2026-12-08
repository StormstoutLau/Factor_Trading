# DESIGN — A-08 + A-09 + A-12：服务层静默降级（Step 3）

> **批次**：A-08 + A-09 + A-12（P2×3 合批，「静默降级三连」）
> **日期**：2026-12-08
> **状态**：Step 3-4 完成（两轮异构复审闭环：第 1 轮 **FAIL** 2 P1/5 P2/6 P3 → 全部落回 → 第 2 轮落位核验 **PASS-WITH-COMMENTS** 0 P1/0 P2/2 P3 连带项已处置，见 §11）；未写任何业务代码、未提交；可进 Step 5（IMPL）。
> **上游**：[RESEARCH](RESEARCH_a_08_a_09_a_12_silent_degradation.md)（Step 2 两轮闭环：第 1 轮 PASS-WITH-COMMENTS 0 P2/1 P1/7 P3 → 全部落回 → 第 2 轮落位核验 PASS）
> **下游**：[IMPL](IMPL_a_08_a_09_a_12_silent_degradation.md)（Step 5，已创建）→ CHECKLIST（Step 7）
> **基线**：`0f8774c`；collect **1849**；全量 **1848 passed + 1 skipped**（CI `48002285215`）；mypy **169·0**；black **360**；lint **3 kept**；`uv lock --check` exit 0。
> **档案位**：T1（服务层对外契约：WS 背压帧语义 / 管理端点响应 / readiness 判定口径）。

---

## 1. 决策总览（D1-D7）

| ID | 决策项 | 决定 | 理由 / 对应 |
|---|---|---|---|
| **D1** | A-08 gap 帧 schema 与注入时机 | 新增帧 `{"type":"gap","from_seq":F,"to_seq":T}`；连接级待发区间 `[gap_from, gap_to]`（连续/多次丢弃合并）；在该连接**下一次成功入队前**先入队 gap 帧再入队 delta；**gap 帧不推进 `last_seq`**；超时仍 close(1013) | RESEARCH §5.1 M-A08-A + 复审 P1-1/P3-2/P3-3/P3-4；不选 `error` 帧承载（error 语义为致命，客户端可能直接断开），`QUEUE_OVERFLOW` 保持预留（O-4） |
| **D2** | A-08 丢弃计数落点 | `ConnectionHub` 新增公开属性 `dropped_orders: int`（每次「满队列丢弃」逐连接 +1）；`/metrics` 曝光**不在本批**（O-5） | RESEARCH D2 采纳「hub 内建、零构造签名破坏」；避免 hub→Metrics 依赖与 8 处构造点迁移 |
| **D3** | A-08 超时关闭语义 | 完全保持：`slow_since` 起点、`slow_seconds` 判定、`close_code=1013`、`error:slow_consumer` 帧、`continue` 顺序不变 | g8/g16/b14b 零回归（RESEARCH §2.5） |
| **D4** | A-09 无 publisher 生效语义 | `publisher is None` 且 `market_hub` 非空 → 直调 `market_hub.set_paused(paused)`；响应增 `effective`：`published` / `local` / `none` | RESEARCH §5.2 M-A09-A；R4（200 须表示已成功） |
| **D5** | A-09 有 publisher 时本地同步 | 有 publisher：保持 publish（载荷 `{"paused": bool}` 精确不变）**并**同时本地 `set_paused`（幂等） | 复审 P3-7 倾向；补订阅断连重建窗口（ws_routes `_subscribe` 退避期）鲁棒性；f4 无 market_hub 零副作用 |
| **D6** | A-12 解析失败判定 | `float()` 失败 → `return False`（fail-closed，判 stale）；数字 ts 语义与 `ready_staleness_seconds` 完全不变 | RESEARCH §5.3 M-A12-A；R3（readiness fail-closed）；C-A12-03 无生产写者写 `"ok"` |
| **D7** | A-12 计数与曝光 | reader 返回体新增 `heartbeat_parse_errors: int`（进程内累计；Redis 异常分支**不清零**、返回当前累计值——复审 P2-3）；readiness body **仅 >0** 时输出同名字段；每次解析失败记 warning 日志（含 key 名 + 截断原值——`_fresh` 增 `key` 形参，复审 P2-2） | RESEARCH D7；P3b 缺口闭合；无 body 精确断言（E3 实证） |

**总量核对**：行为变更 = A-08（新增 gap 帧 + 计数）/ A-09（无 publisher 本地生效 + 响应增量）/ A-12（非时间戳心跳转 503）；三者均为**服务层行为修正**，无数值路径影响（不触碰 `core/`、回测/优化/评分链）。

---

## 2. 设计依据

### 2.1 RESEARCH 结论 → 设计映射

| RESEARCH 结论 | 设计承载 |
|---|---|
| C-A08-01 满队列未超时静默丢弃（`continue`） | D1：丢弃即记区间 + 计数，下一可写时机补 gap 帧 |
| C-A08-02 超时 close(1013) + slow_consumer | D3：原样保留 |
| C-A08-03 `last_seq` 仅在成功入队推进 | D1：gap 帧不推进（元信息帧），保持客户端缺口算术一致 |
| C-A08-04 `QUEUE_OVERFLOW` 零使用 | D1 不占用（error 帧=致命语义）；登记 O-4 |
| C-A08-05 `ws_slow_consumers` 零自增、hub 无 metrics 依赖 | D2：hub 内建 `dropped_orders`；/metrics 曝光 O-5 |
| C-A09-01/02 无 publisher 分支缺失、`app.state.paused` 零读 | D4：本地兜底 + `effective` 诚实响应 |
| C-A09-03 publisher/bus/hub 三独立 | D4/D5：按组合确定 `effective`（见 §3.2 表） |
| C-A12-01 解析失败 `return True` | D6：改 `return False` |
| C-A12-02 无解析失败计数 | D7：reader/body 增量 |
| C-A12-03 三类写者均写数字 ts、`"ok"` 无生产点 | D6 兼容风险低；CHANGELOG 明示行为变更 |

### 2.2 相关既有契约

| 契约 | 影响 |
|---|---|
| [DESIGN_p054 D13](DESIGN_p054_service_layer.md#L508)「订单队列满 → 等待 ≤5s → `error:slow_consumer` + `close(1013)`（绝不静默丢）」 | D1 使其真正达成（此前宽限期内静默丢）；Step 9 需在 DESIGN_p054 §3.6 帧契约补 `gap` 帧并修订 D13 表述 |
| [DESIGN_p054 §3.6 L412](DESIGN_p054_service_layer.md#L412)「客户端发现缺口 → 主动重连取 snapshot」 | gap 帧使缺口**显式**，客户端无需算术推断；重连恢复路径不变 |
| [DESIGN_p054 §3.6 L413](DESIGN_p054_service_layer.md#L413)「行情帧允许缺口」 | 本批不引入行情 gap（范围外） |
| [DESIGN_p054 D19](DESIGN_p054_service_layer.md#L514) 唯一写端点 `broadcast-pause` | D4/D5 只改生效路径与响应，不改鉴权/端点集合 |
| [DESIGN_a_02 §1.2](DESIGN_a_02_service_thread_resilience.md#L26) A-12 显式不在其范围 | 本批接管 A-12 |
| `P054_WORKERS=1`（[api_worker.py L146-L148](../services/api_worker.py#L146)） | D7 计数进程内累计的可见性边界（单 worker，无聚合问题） |

### 2.3 职责边界

- **改**：`services/ws_hub.py`（A-08）、`services/api.py`（A-09 路由 + A-12 readiness body 透传）、`services/api_worker.py`（A-12 `_fresh` + reader）。
- **不改**：`services/ws_routes.py`（`_pump` 已能原样下发 gap 帧，见 C-A08-04 链）、`services/contracts.py`、`services/metrics.py`、`services/config.py`、`live/**`、`core/**`、`web/**`、`scripts/**`。
- **非目标**：行情 gap；`/metrics` 新指标；`app.state.paused` 的查询端点；`"ok"` 兼容特判；`payload.get(key, True)` fail-open（O-1）；`write_heartbeat()` 死代码（O-2）；`market_dropped`/`ws_slow_consumers` 历史零自增（O-3）；`P054_WORKERS>1` 支持。

---

## 3. 实施细节

### 3.1 A-08：`services/ws_hub.py`

**3.1.1 数据结构增量**

```python
@dataclass
class ConnectionState:
    ...  # 既有字段不变
    gap_from: int | None = None   # 待补发缺口起点（None = 无待发 gap）
    gap_to: int | None = None     # 待补发缺口终点

class ConnectionHub:
    def __init__(...):
        ...  # 既有字段不变
        self.dropped_orders = 0   # 满队列丢弃计数（逐连接逐事件累计）
```

**3.1.2 `broadcast_orders` 流程（基线 [ws_hub.py L70-L94](../services/ws_hub.py#L70-L94)）**

```python
def broadcast_orders(self, seq, event, *, now=None) -> int:
    current = self._clock() if now is None else now
    delivered = 0
    for conn in self._connections:
        if conn.closed:
            continue
        if seq <= conn.last_seq:
            continue                      # 连接内去重（I11，不变）
        if len(conn.orders_q) >= self.orders_max:
            conn.slow_since = conn.slow_since if conn.slow_since is not None else current
            self.dropped_orders += 1      # D2：丢弃计数
            # D1 + 复审 P2-4：防御式区间合并（生产 seq 单调，min/max 杜绝乱序倒挂）
            conn.gap_from = seq if conn.gap_from is None else min(conn.gap_from, seq)
            conn.gap_to = seq if conn.gap_to is None else max(conn.gap_to, seq)
            if current - conn.slow_since >= self.slow_seconds:
                conn.closed = True         # D3：超时语义原样
                conn.close_code = 1013
                conn.orders_q.append({"type": "error", "code": ErrorCode.SLOW_CONSUMER,
                                      "message": "order consumer too slow"})
            continue
        if conn.gap_from is not None:      # D1：下一个可写时机先补 gap
            conn.orders_q.append({"type": "gap", "from_seq": conn.gap_from, "to_seq": conn.gap_to})
            conn.gap_from = None
            conn.gap_to = None
        conn.last_seq = seq
        conn.orders_q.append({"type": "delta", "seq": seq, "events": [event]})
        delivered += 1
    return delivered
```

**3.1.3 不变式（供 IMPL/测试锁定）**

| ID | 不变式 |
|---|---|
| **INV-A08-1** | 满队列当次：既有队列内容不变、`delivered` 不计、`last_seq` 不推进、`dropped_orders` +1、`gap` 区间扩展 |
| **INV-A08-2** | `gap_from <= gap_to` 且区间覆盖所有被丢弃 seq（连续/多次丢弃合并为单区间）。**前提：seq 单调递增**（[DESIGN_p054 L412](DESIGN_p054_service_layer.md#L412) 契约 + 单 relay→单 consumer→单 Pub/Sub FIFO 拓扑保证）；落码用 min/max 防御式合并，杜绝乱序倒挂（复审 P2-4） |
| **INV-A08-3** | gap 帧仅在队列有空位时入队，且**先于**同一次调用产生的 delta 帧（FIFO 顺序保证） |
| **INV-A08-4** | 队列长度瞬时上界 `orders_max + 2`（复审 P1-2 更正）：① gap+delta 同次入队至 max+1；② 满队列超时分支追加 slow_consumer 错误帧再 +1（基线既有）——`slow_since` 不复位（基线 L79 仅首设）且超时判定仅在满队列分支，两机制可叠加至 max+2；③ `closed` 后循环首行跳过，封顶 |
| **INV-A08-5** | `last_seq` 只由 delta 推进；gap 帧不影响去重与缺口算术 |
| **INV-A08-6** | 超时关闭路径对 `closed/close_code/error 帧/continue` 的顺序与内容与基线逐字节一致 |
| **INV-A08-7** | `snapshot_and_stream`（[L169-L186](../services/ws_hub.py#L169-L186)）行为不变：gap 帧无 `seq` → 不进 pending；`<=` 分支将其保留在 `orders_q`（复审 P1-1 语义） |

**3.1.4 与 `snapshot_and_stream` 的交互（复审 P1-1 定稿语义）**

- `pending = [f for f in conn.orders_q if f.get("seq", 0) > snapshot["seq"]]`：gap 帧 `f.get("seq",0)=0`，不满足 `0 > snapshot.seq` → **不进 pending**（不会被当作事件重发）。
- `conn.orders_q = deque(f for f in conn.orders_q if f.get("seq", 0) <= snapshot["seq"])`：`0 <= snapshot.seq` 恒真 → **gap 帧保留在队列**，由 `_pump` 常规下发。
- 真实重连（[ws_routes.py L45](../services/ws_routes.py#L45) `hub.register()` 新空队列 + [L66](../services/ws_routes.py#L66) `unregister` 旧连接）：待发 gap 区间随旧连接消亡，**不跨连接存续**（gap 区间生命周期 ≤ 连接生命周期）；重连后状态由 snapshot 覆盖、事件历史走 REST `/api/events?after_seq=`。

### 3.2 A-09：`services/api.py`

**3.2.1 路由改造（基线 [api.py L342-L349](../services/api.py#L342-L349)）**

```python
@app.post("/api/admin/broadcast-pause", dependencies=[Depends(admin_dep)])
def api_broadcast_pause(payload: dict) -> dict:
    paused = bool(payload.get("paused", True))
    app.state.paused = paused                      # 保留为观测值
    market_hub = app.state.market_hub
    if app.state.publisher is not None:            # 跨进程路径（不变）
        channel = settings.admin_channel if settings is not None else "p054:admin"
        app.state.publisher.publish(channel, {"paused": paused})
        effective = "published"
        if market_hub is not None:                 # D5：本地同步（幂等）
            market_hub.set_paused(paused)
    elif market_hub is not None:                   # D4：无 publisher 本地兜底
        market_hub.set_paused(paused)
        effective = "local"
    else:
        effective = "none"
    return {"paused": paused, "effective": effective}
```

**3.2.2 `effective` 语义表**

| publisher | market_hub | 行为 | `effective` |
|---|---|---|---|
| 非空 | 任意 | publish（载荷 `{"paused": bool}`）+ 若 hub 非空同步本地 | `published` |
| 空 | 非空 | 本地 `set_paused` | `local` |
| 空 | 空 | 无 WS 可暂停（空集） | `none` |

> publish 抛异常（如 Redis 连接失败）→ 向上传播 500，此时本地 `set_paused` 未执行、仅 `app.state.paused` 已写（观测值）——与基线 [api.py L346-L348](../services/api.py#L346-L348) publish 无 try/except 逐位一致（复审推演 C：先本地后 publish 的替代顺序在 publish 失败时产生「本地已生效、他进程未生效、返回 500」的部分生效状态，不优于现序，维持现序）。

**3.2.3 兼容性**：响应为**增量字段**（既有 `paused` 语义不变）；[f4](../tests/test_p054_api_auth.py#L81-L96) 的 `response.json()["paused"]` 子集断言与 publish 精确断言均不受影响。

### 3.3 A-12：`services/api_worker.py` + `services/api.py`

**3.3.1 `_fresh` 与 reader（基线 [api_worker.py L90-L132](../services/api_worker.py#L90-L132)）**

```python
def build_heartbeat_reader(settings):
    bus = SyncRedisBus(settings.redis_url)
    parse_errors = 0                                  # 进程内累计（D7）

    def _fresh(raw: str | None, key: str) -> bool:
        nonlocal parse_errors
        if raw is None:
            return False
        head = raw.split(":", 1)[0]
        try:
            ts = float(head)
        except ValueError:
            parse_errors += 1                         # D7
            _log.warning(
                "heartbeat_parse_failed key=%s head=%r len=%d", key, head[:16], len(raw)
            )                                         # P2-2：日志含 key 名
            return False                              # D6：fail-closed
        return (time.time() - ts) <= float(settings.ready_staleness_seconds)

    def read():
        required = bool(getattr(settings, "threads_snapshot_required", False))
        snapshot_key = getattr(settings, "threads_snapshot_key", "p054:threads:trading")  # 同基线 L112（P3-B）
        try:
            trading_raw = bus.get_key("p054:trading:heartbeat")
            consumer_raw = bus.get_key("p054:consumer:heartbeat")
            snapshot_raw = bus.get_key(snapshot_key)
        except Exception:  # Redis GET 异常 → 全 stale，readiness 503（P2-3：不清零计数）
            return {
                "trading": False,
                "consumer": False,
                "threads": None,
                "relay_last_unsent": None,
                "threads_required": required,
                "heartbeat_parse_errors": parse_errors,   # 当前累计值
            }
        return {
            "trading": _fresh(trading_raw, "trading"),        # P2-2：传 key
            "consumer": _fresh(consumer_raw, "consumer"),
            "threads": _parse_snapshot(...),
            "relay_last_unsent": _parse_unsent(trading_raw),
            "threads_required": required,
            "heartbeat_parse_errors": parse_errors,   # D7
        }
    return read
```

> `_log = logging.getLogger(__name__)`（api_worker 新增 `import logging`）。`_parse_snapshot` / `_parse_unsent` 零改动。

**3.3.2 readiness body 透传（`services/api.py`）**

```python
def _readiness_body(status, reasons, threads, relay_last_unsent, *, degraded=False,
                    parse_errors: int = 0) -> dict:
    ...
    if parse_errors > 0:
        body["heartbeat_parse_errors"] = parse_errors
    return body

def evaluate_readiness(..., parse_errors: int = 0) -> tuple[int, dict]:
    ...  # 三处 _readiness_body 调用透传 parse_errors

# health_ready（P3-4：isinstance 守卫，与同函数既有风格一致，api.py L272 unsent 同法）：
_raw_errors = payload.get("heartbeat_parse_errors", 0)
status, body = evaluate_readiness(
    ...,
    parse_errors=_raw_errors if isinstance(_raw_errors, int) else 0,
)
```

**3.3.3 判定链**：`"ok"` / `"not-a-timestamp"` → `_fresh=False` → `stale_trading` / `stale_consumer` → 503（R3 fail-closed）；数字 ts 语义（P3c）逐位不变。

### 3.4 落码位置清单（基线 `0f8774c`）

| 序 | 文件 | 位置（基线行） | 变更 |
|---|---|---|---|
| I-1 | `services/ws_hub.py` | L14-L32 `ConnectionState` | +`gap_from` / `gap_to`（默认 `None`） |
| I-2 | `services/ws_hub.py` | L36-L50 `__init__` | +`self.dropped_orders = 0` |
| I-3 | `services/ws_hub.py` | L70-L94 `broadcast_orders` | 满队列分支 +计数/+区间；成功分支先补 gap 帧（§3.1.2） |
| I-4 | `services/api.py` | L342-L349 `api_broadcast_pause` | 三路径 + `effective`（§3.2.1） |
| I-5 | `services/api_worker.py` | L3-L9 导入区（`import logging` 落 stdlib 块；`_log = logging.getLogger(__name__)` 落 L11 `DEFAULT_CIPHERS` 后——复审 P2-1 更正行号） | +`import logging` + `_log` |
| I-6 | `services/api_worker.py` | L90-L132 `build_heartbeat_reader` | `_fresh` fail-closed + 计数 + warning；reader 返回体 +键（§3.3.1） |
| I-7 | `services/api.py` | L37-L58 `_readiness_body` | +`parse_errors` 参数与条件输出 |
| I-8 | `services/api.py` | L61-L113 `evaluate_readiness` | +`parse_errors` 参数并透传三处 |
| I-9 | `services/api.py` | L252-L275 `health_ready` | 从 payload 取计数并传入 |

> 零新增/删除文件（生产代码）；`services/ws_routes.py` 零改动（`_pump` 已原样下发未知帧，`_wrap` 仅在 market 路径包裹）。

---

## 4. 接口与契约变更（对外可见）

| 面 | 变更 | 兼容性 |
|---|---|---|
| WS `/ws/orders` 帧 | 新增 `{"type":"gap","from_seq":int,"to_seq":int}`（连接内 FIFO，出现在下一个 delta 之前） | 增量帧类型；仓内无生产 WS 客户端（仅测试）；外部客户端应按「未知类型忽略」处理（Step 9 写入 DESIGN_p054 §3.6） |
| `POST /api/admin/broadcast-pause` 响应 | +`effective: "published"\|"local"\|"none"` | 增量字段，`paused` 不变（f4 子集断言安全） |
| `GET /health/ready` body | 解析失败时 +`heartbeat_parse_errors: int`（仅 >0） | 增量字段；既有 `status/reasons` 断言（子集）不受影响 |
| 行为 | 非 `<ts>:<int>` 心跳 → readiness 503（原为恒健康） | **行为变更**，CHANGELOG + DESIGN_p054 L422 回写（Step 9） |
| 行为 | 无 publisher 时 pause 本地生效（原为空操作） | **行为变更**，CHANGELOG（Step 9） |
| 观测 | `ConnectionHub.dropped_orders` 公开属性（原无） | 增量属性，无消费方依赖 |
| 文档同步清单（Step 9/10，复审 P3-5 补全） | CHANGELOG 一条（gap 帧协议新增 + `effective`/`heartbeat_parse_errors`/`dropped_orders` 增量 + 两处行为变更）；DESIGN_p054 §3.6/L422/D13 回写；PROGRESS §1.4.1 A-08/A-09/A-12 三行关闭 + §3.153 批次关闭；IMPL/CHECKLIST 常规（文档头已挂点） | 上批 A-07+A-20 同构惯例 |

---

## 5. 时序/数据流

**A-08 丢弃 → gap 补发（单连接）**

```
t0  queue=[delta1, delta2] (max=2)
t1  broadcast(3)  → 满 → dropped_orders=1, gap=3..3, continue（队列不变）
t2  broadcast(4)  → 满 → dropped_orders=2, gap=3..4, continue
    （若 t2-t0 ≥ slow_seconds → closed=1013 + error 帧，区间随之消亡）
t3  consumer 排空 → queue=[]
t4  broadcast(5)  → 有空位 → 先入 gap(3..4)，再入 delta5 → last_seq=5
    _pump 顺序下发 gap → delta5，客户端显式获知 3..4 缺失
```

**A-09 三路径**：publisher 非空 → publish + 本地同步 → `published`；publisher 空 + hub 非空 → 本地 → `local`；均空 → `none`。

**A-12 判定链**：`raw` → `None` → stale；`float(head)` 失败 → `parse_errors+=1` + warning + stale；数字 → `now-ts <= staleness`。

---

## 6. 测试设计（`tests/test_a08_a09_a12_silent_degradation.py`，14 例 + 4 回归）

> 计数更正（复审 P1-1）：RESEARCH §7 预留 12 例，DESIGN 新增 T-A08-06（多连接隔离）与 T-A12-05（Redis 异常分支，P3-1 采纳）后为 **14 例**；§8 门禁按 +14 推导。

| ID | oracle | 断言 |
|---|---|---|
| **T-A08-01** | state | 满队列（`orders_max=2`，队列 [1,2]）：`broadcast(3)` → `delivered==0`、队列仍 `[1,2]`、`last_seq==2`、`hub.dropped_orders==1`、`conn.gap_from==conn.gap_to==3` |
| **T-A08-02** | state | 排空后 `broadcast(4)` → 帧序 `[gap(3,3), delta(4)]`、`last_seq==4`、`delivered==1` |
| **T-A08-03** | state | 连续丢弃 3、4（队列满）→ `gap_from=3, gap_to=4`；排空后 `broadcast(5)` → 单帧 gap(3,4) + delta5（区间合并） |
| **T-A08-04** | contract | 超时路径（`slow_seconds=5`，now=6）→ `closed`、`close_code=1013`、队列含 `slow_consumer` error 帧；`delivered==0`（g8/b14b 语义锁定） |
| **T-A08-05** | boundary | 同 conn 直调 `snapshot_and_stream`：`pending` 不含 gap 帧（不重复补发）、`orders_q` 保留 gap 帧；新 conn（模拟真实重连）无残留 gap |
| **T-A08-06** | state | 多连接隔离：conn A 满、conn B 空 → A 记 gap/计数，B 正常收 delta 且 `last_seq` 推进（互不影响） |
| **T-A09-01** | contract | `publisher=None` + `market_hub`（**先 `market_hub.register()`**，规避 RESEARCH 探针 P2 未注册陷阱——复审 P2-5）→ 暂停前 `broadcast_market(tick)==1`；pause 后 200、`effective=="local"`、`market_hub.paused is True`、`broadcast_market(tick)==0`（前后对照防空断言） |
| **T-A09-02** | boundary | `publisher=None` + `market_hub=None` → 200、`effective=="none"`、`paused` 回显 |
| **T-A09-03** | contract | `publisher` 非空 + `market_hub` → `published==[("p054:admin",{"paused":True})]` 精确、`effective=="published"`、`market_hub.paused is True`（D5 本地同步） |
| **T-A12-01** | state | `"ok"` / `"not-a-timestamp"` → `trading/consumer is False`；`heartbeat_parse_errors==2` |
| **T-A12-02** | state | 数字 ts：当前时间 → True；`1700000000:3` → False（P3c 锁定） |
| **T-A12-03** | contract | `evaluate_readiness(..., parse_errors=3)` → body 含 `heartbeat_parse_errors==3`；`parse_errors=0` → body **不含**该键 |
| **T-A12-04** | contract | `create_app` + heartbeat_reader 返回非时间戳 → `GET /health/ready` = **503** + `reasons` 含 `stale_trading`/`stale_consumer` |
| **T-A12-05** | boundary | monkeypatch `bus.get_key` 抛异常 → reader 返回 `trading/consumer=False`、`threads=None`、`heartbeat_parse_errors` 为**当前累计值**（不清零，P2-3 语义锁定；P3-1 采纳补例） |
| **T-R1** | regression | g8 / g9 / g16（`test_p054_ws_protocol.py`）全绿 |
| **T-R2** | regression | b14b（`test_p060b_ws_api.py`）、`test_p055_ws.py::test_slow_consumer_1013` 全绿 |
| **T-R3** | regression | f3 / f4 / f8（`test_p054_api_auth.py`）+ `test_p055_runtime.py` 全绿 |
| **T-R4** | regression | 全量 **1848+1 → 1862+1**（+14） |

> 测试夹具：直接构造 `ConnectionHub(orders_max=..., slow_seconds=..., clock=lambda: t)`；A-09 用 `TestClient(create_app(...))` + `InMemoryTicketStore`，**须先 `market_hub.register()` 再做 `broadcast_market` 前后对照**（RESEARCH 探针 P2 教训承接，复审 P2-5）；A-12 用内存替身 bus（monkeypatch `services.bus.SyncRedisBus`，与 `test_p055_runtime.py L89-L101` 同法）或直接注入 `heartbeat_reader` 到 `create_app`。

---

## 7. 风险与缓解

| ID | 风险 | 缓解 |
|---|---|---|
| **R-1** | gap 帧被外部客户端当作未知类型报错/断开 | DESIGN_p054 §3.6 明示「客户端应忽略未知帧类型」；仓内无生产 WS 客户端；CHANGELOG 记录 |
| **R-2** | 队列瞬时长度可达 `orders_max+2`（gap+delta 同次入队 max+1；满队列超时 error 帧再 +1——`slow_since` 不复位且超时判定仅在满队列分支，两机制可叠加，复审 P1-2） | 上界已在 INV-A08-4 显式声明；`_pump` 20ms 内排空；error 帧追加为基线既有同类行为 |
| **R-3** | `"ok"` 旧写者部署转 503 | C-A12-03 无生产写者；CHANGELOG 行为变更明示；D6 不做兼容特判（保留错误假设即缺陷未修） |
| **R-4** | D5 本地同步与订阅回调重复 `set_paused` | 幂等赋值（`self.paused = paused`），无状态机；无副作用 |
| **R-5** | 解析失败 warning 日志刷屏 | readiness 探测频率有界（k8s 秒级）；`head[:16]` 截断；后续可加限流（O-6） |
| **R-6** | 既有 `test_p055_ws.py::test_slow_consumer_1013`（`slow_seconds=0.0`）受 gap 记录影响 | 该用例只断言 `slow_consumer` 帧存在与 1013 断开；gap 仅写入连接字段（未入队），零影响（§6 T-R2） |

---

## 8. 门禁影响

| 项 | 基线 | 目标 |
|---|---|---|
| collect | 1849 | **1863**（+14，复审 P1-1 更正） |
| 全量 | 1848+1 | **1862 passed + 1 skipped**（Step 9 实测） |
| mypy（CI 目标串） | 169·0 | **169·0**（改动在 services，已在目标串；新测试不在 mypy 范围） |
| black | 360 | **361**（新测试文件） |
| lint-imports | 3 kept | 不变（无新跨层依赖） |
| `uv lock --check` | exit 0 | 不变（零新依赖） |

---

## 9. 回退点

| 序 | 回退动作 | 恢复到 |
|---|---|---|
| **R-I1** | 还原 `services/ws_hub.py`（I-1..I-3） | A-08 基线行为（静默丢） |
| **R-I2** | 还原 `services/api.py`（I-4/I-7..I-9） | A-09 空操作 + A-12 body 无计数 |
| **R-I3** | 还原 `services/api_worker.py`（I-5/I-6） | A-12 `"ok"` 判新鲜 |
| 整体 | `git checkout 0f8774c -- services/` + 删除新测试文件 | 完整回退，无依赖/数据/持久化变更 |

---

## 10. 未决与观察承接（RESEARCH §9 → 本设计）

| ID | 裁决结果 / 处置 |
|---|---|
| U-1 gap 帧 schema | **定稿**：`{"type":"gap","from_seq","to_seq"}`（D1）；Step 9 回写 DESIGN_p054 §3.6 |
| U-2 计数落点 | **定稿**：hub 内建 `dropped_orders`（D2）；/metrics 曝光 → O-5 |
| U-3 `"ok"` 兼容窗口 | **定稿**：不特判（D6）；CHANGELOG + DESIGN_p054 L422 明示 |
| U-4 有 publisher 本地同步 | **定稿**：同时本地（D5） |
| O-1 | `/health/ready` 缺键默认 True | 不扩围 |
| O-2 | `write_heartbeat()` 死代码 | 不扩围 |
| O-3 | `market_dropped` / `ws_slow_consumers` 零自增 | 不扩围（market 侧另属 A-08 相邻但行情允许丢） |
| **O-4** | `ErrorCode.QUEUE_OVERFLOW` 仍预留（gap 采用非致命 `gap` 帧） | 登记备查 |
| **O-5** | `dropped_orders` 的 `/metrics` 曝光 | 后续批次（避免 hub→Metrics 依赖） |
| **O-6** | 解析失败 warning 限流 | 后续按需 |

---

## 11. Step 4 复审记录（2026-12-08）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（独立 agent，只读） | 十条主线：基线行号比对（I-1..I-9 中 8/9 命中，I-5 ❌）；推演 A（INV-A08-2 乱序 → 单调前提下合并逻辑正确、但「seq 单调」前提全文未显式声明）；推演 B（INV-A08-4 上界 → `slow_since` 不复位 + 超时判定仅在满队列分支使 gap+delta 与 error 帧两机制叠加，**max+2 可达**，原声明 max+1 不完备）；推演 C（publish 异常 → 500 与基线逐位一致，先本地后 publish 产生部分生效状态不优于现序）；`evaluate_readiness` 兼容性（既有 9 处关键字调用零回归）；RESEARCH 承接（D1-D7 忠实、§3.1.4 与 P1-1 更正逐点一致、T-* 无缺漏但新增 T-A08-06 未同步计数）；测试覆盖缺口（T-A09-01 未承接探针 P2 未注册连接陷阱）；文档同步清单（缺 PROGRESS 三行关闭与 gap 帧 CHANGELOG 条目）；编号系统与门禁推导（collect 1861 ❌ 实为 13 例应 +1 再加补例）；定向 pytest 4 文件 **39 passed** 全绿 | **FAIL**（**2 P1** / 5 P2 / 6 P3） | **P1-1** 计数链：§6 实为 13 例（RESEARCH 12 + 新增 T-A08-06）但全文按 12 例推导 → 统一 14 例（+P3-1 采纳补 T-A12-05），§6 标题/§8/T-R4 重算（collect **1863** / 全量 **1862+1**）；**P1-2** INV-A08-4 与 R-2 上界改 `orders_max+2`（三步推演入档）；**P2-1** I-5 行号 L14-L20→L3-L9（`_log` 落 L11 后）；**P2-2** `_fresh` 增 `key` 形参、日志含 key（D7 文本保持）；**P2-3** Redis 异常分支返回当前累计值不清零（D7 文本同步）；**P2-4** INV-A08-2 显式声明 seq 单调前提 + 伪代码 min/max 防御式合并；**P2-5** T-A09-01 补 `register()` + 暂停前后对照断言；**P3-1** 补 T-A12-05（采纳）；**P3-2** warning 日志断言 → 登记 Step 5 细化；**P3-3** gap 帧 `_pump` 端到端断言 → 登记 Step 5 细化；**P3-4** health_ready 防御改 isinstance 风格（采纳）；**P3-5** §4 补文档同步清单行（采纳）；**P3-6** RESEARCH T-A08-01 命名同步 `dropped_orders`（采纳）；推演 C 可选披露 → §3.2.2 补注 |
| 第 2 轮（同 agent 复核落位） | 13 项落位逐条核验（计数链 grep 无活跃残留、INV-A08-4 max+2 可复算、§3.3.1-D7-T-A12-05 三方自洽、新行号逐一命中）+ 跨文件一致性（PROGRESS §3.153 计数同步、三方复审记录一致） | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 2 P3 连带同步项） | **P3-A** PROGRESS Step 3 摘要行 D7 半句未随修订刷新 → 已改为「异常分支返回当前累计值、不清零」；**P3-B** §3.3.1 伪代码 `snapshot_key` 缺定义行 → 已补（注明同基线 L112）。全部处置，设计可进 Step 5 |

---

## 12. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-08 | Step 3 初稿：D1-D7 定稿（gap 帧 schema/计数落点/超时语义/三路径生效/本地同步/fail-closed/计数曝光）+ §3 落码细节（I-1..I-9）+ §4 对外契约变更 6 项 + §6 测试设计 12 例 + 4 回归 + §7 风险 R-1..R-6 + §8 门禁目标 + §9 回退点 |
| 2026-12-08 | Step 4 复审处置：P1-1（计数链统一 14 例，collect 1863 / 全量 1862+1）+ P1-2（INV-A08-4/R-2 上界 max+2）+ P2-1..5（I-5 行号 / _fresh key 形参 / 异常分支不清零 / seq 单调前提 + min/max 防御 / T-A09-01 防空断言）+ P3-1/4/5/6 采纳、P3-2/3 登记 Step 5；§11 复审记录回填；第 2 轮核验 PASS-WITH-COMMENTS（P3-A/P3-B 连带项已处置） |
