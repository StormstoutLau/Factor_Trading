# RESEARCH — A-08 + A-09 + A-12：服务层静默降级（Step 1）

> **批次**：A-08 + A-09 + A-12（P2×3 合批；终审 §6 整改顺序已全部完成后的 P2 残差首组，「静默降级三连」）
> **日期**：2026-12-08
> **状态**：Step 1-2 完成（E3 + E2 探针 8/8 + T1 取证；Step 2 两轮异构复审闭环：第 1 轮 PASS-WITH-COMMENTS 0 P2/**1 P1**/7 P3 → 全部落回 → 第 2 轮落位核验 **PASS** 0/0/0，见 §10）；未写任何业务代码、未提交；可进 Step 3。
> **下游**：[DESIGN](DESIGN_a_08_a_09_a_12_silent_degradation.md)（Step 3，已创建；D1-D7 定稿）← 本文件
> **基线**：`0f8774c`（A-15+A-21+A-22 关闭提交，工作树干净）；collect **1849**（6.08s）；mypy **169 files 0**；black **360**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；全量取上批 CI run `48002285215` 读数 **1848 passed + 1 skipped**。
> **档案位**：T1（服务层对外契约：WS 背压 / 管理端点语义 / readiness 判定口径）。

---

## 0. 结论（先行）

1. **三缺陷均 E2 复现**（§3，探针 `%TEMP%\a08_probe\probe_degradation.py`，8/8 断言 OK）：
   - **A-08**：订单队列满且未超时 → 新事件被 `continue` 丢弃，`last_seq` 不推进、无 gap 帧、无 dropped 计数（P1a/P1b）；消费者在 ≤5s 内追平后下一条事件正常下发，客户端序列出现 1,2→4 的永久缺口且**服务端零信号**（P1c）；只有超时后才 `close(1013)`（P1d）。
   - **A-09**：`publisher=None` 时 `POST /api/admin/broadcast-pause` 返回 **200**、`app.state.paused=True`，但 `market_hub.paused` 仍为 **False**，已连接客户端照常收到行情（P2）。
   - **A-12**：心跳值 `"ok"` / `"not-a-timestamp"` 均被判 **fresh=True**（P3a），readiness 返回体无解析失败计数（P3b）；数字时间戳语义正常（P3c 对照）。
2. **A-08 违反的是既有设计契约而非可选增强**：[DESIGN_p054 D13](DESIGN_p054_service_layer.md#L508) 明文「订单队列满 → 等待 ≤5s → `error:slow_consumer` + `close(1013)`（**绝不静默丢**）」；`ErrorCode.QUEUE_OVERFLOW`（[contracts.py L13](../services/contracts.py#L13)）与 `Metrics.ws_slow_consumers`（[metrics.py L40-L42](../services/metrics.py#L40-L42)）均已声明但**全仓零使用/零自增**——预留接口从未接线。
3. **A-09 是「写后无读」的孤儿状态**：`app.state.paused` 全仓仅 2 处写（[api.py L345](../services/api.py#L345)、[L362](../services/api.py#L362)）、**0 处读**（E3 grep 实证）；跨进程生效完全依赖 `publisher` 是否存在，无 publisher 时端点语义为空操作却返回 200，与 [MDN 200 OK](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/200)「POST：动作已成功」的语义相悖（R4）。
4. **A-12 是前批显式遗留**：[DESIGN_a_02 §1.2 非目标](DESIGN_a_02_service_thread_resilience.md#L26) 明列「A-12 的『非时间戳心跳负载判新鲜』修复」不在 A-02 范围；[DESIGN_p055 L224](DESIGN_p055_microservices.md#L224) 已记录同一缺陷（F-D5：旧默认值 `"ok"` → `_fresh` 恒 True → staleness 失效），修复只改了**写者**（写 `<ts>:<int>`），**读者**的宽松分支原样保留（[api_worker.py L96-L105](../services/api_worker.py#L96-L105)）。
5. **readiness 还有一处同族 fail-open**：[api.py L270](../services/api.py#L270) `payload.get(key, True)` —— reader 缺键时默认**健康**。当前 reader 恒返回两键，实际影响为零，但属同一「未知当健康」语义，登记 O-1 不在本批扩围。
6. **三缺陷共享同一修复主题「静默降级 → 显式信号」**：A-08 补 gap 帧/计数（客户端与运维可见）；A-09 无 publisher 时本地生效并在响应中标注 `effective`；A-12 解析失败判 stale + 计数。三项改动面均在 `services/`（ws_hub/api/api_worker + 可能 ws_routes/metrics），与上批（A-15+A-21+A-22，纯 core/docs）零文件重合，与当前工作树零冲突。
7. **既有测试护栏可枚举、无隐藏断言**：A-08 受 [test_p054_ws_protocol.py g8/g9/g16](../tests/test_p054_ws_protocol.py#L94-L186) 与 [test_p060b_ws_api.py b14b](../tests/test_p060b_ws_api.py#L99-L109) 约束（保留「队列内既有帧不丢 + 超时 close 1013」语义即可全绿）；A-09 受 [test_p054_api_auth.py f4](../tests/test_p054_api_auth.py#L81-L96) 约束（`paused` 子集 + publish 消息形状**精确**断言 `[("p054:admin", {"paused": True})]`）；A-12 无任何现存用例覆盖非时间戳负载（全仓 grep 实证），新增用例不会与既有断言冲突。
8. **推荐路线**（§5）：A-08 → **M-A08-A**（保留 ≤5s 宽限；丢弃即计数 + 连接级待发 gap 区间，在下一个可写时机补发 `{"type":"gap","from_seq","to_seq"}`；超时仍 close 1013）；A-09 → **M-A09-A**（`publisher=None` 时直调本地 `market_hub.set_paused`，响应增 `effective: local|published|none`，publish 消息形状不变）；A-12 → **M-A12-A**（解析失败 → stale + `heartbeat_parse_errors` 计数进 readiness body，仅 >0 时输出）。否决 A-08 的「首满即断」（破坏 D13 宽限语义）、A-09 的「无 publisher 返 503」（嵌入式单进程为合法部署）、A-12 的「宽松 + 仅计数」（readiness 仍会把未知当健康）。
9. **决策点收敛 D1-D7**（§6），其中 D1（gap 帧形状与注入时机）/ D2（计数与世界面落点）/ D4（响应 schema 增量）/ D6（`"ok"` 兼容窗口取舍）为方案级分叉，Step 3 显式裁决。
10. **门禁影响可预估**：新增 1 个测试文件（约 11-13 例）；collect **1849 → 1860±2**；全量同幅；mypy 仍 **169·0**（改动全在已纳入目标串的 `services/`；新测试不在 mypy 目标）；black **360 → 361**；lint-imports / lock 不变。

---

## 1. 背景与范围

- **来源**：[终审 §2 确认表](REVIEW_framework_audit_final_2026-12-04.md#L46-L50)（A-08/A-09/A-12 均「确认」维持 P2）；复核细节见[复核 §3 A-08..A-12](REVIEW_framework_audit_recheck_2026-12-04.md#L119-L157)（含 A-10 长度修正、A-08 建议 gap 帧或断开重放）；[PROGRESS §1.4.1](PROGRESS.md) 台账 A-08/A-09/A-12 三行立项时均 pending（本批 Step 1 已置 in-progress，见 §3.153）。
- **合批理由**：三缺陷同属「静默降级」语义（丢单不报 / pause 空操作 / 健康检查说谎），改动面集中 `services/` 三文件；单批一次 E2 探针覆盖三态，归因清晰。用户 2026-12-08 选定本组（AskUserQuestion 选项 1）。
- **A-08 范围**：订单广播满队列时的 gap 可见性（gap 帧）与丢弃计数；不改行情丢旧/合并语义（D13 第二半已正确）；不改 `resume_last_seq` 回显/ stale_snapshot 逻辑。
- **A-09 范围**：`broadcast-pause` 在无 publisher（嵌入式/单进程/测试路径）时的生效语义与响应诚实性；不改「只停行情、不触订单」的 D19 语义；不改鉴权（admin 角色）与跨 worker 发布路径。
- **A-12 范围**：`_fresh` 对非时间戳负载的判定（fail-closed）+ 解析失败计数曝光；不改数字时间戳口径（`ready_staleness_seconds=3.0`）；不动 `_parse_snapshot`（线程快照）与 `_parse_unsent`（relay 观测）。
- **非目标**：`/health/ready` 缺键默认 True 的 fail-open（O-1）；`write_heartbeat()` 死代码清理（O-2）；`Metrics.market_dropped` / `ws_slow_consumers` 的历史零自增（O-3，本批只接 A-08 相关计数）；行情 `latest_ticks` 缓存语义（A-07+A-20 已定案）；`P054_WORKERS=1` 约束不变。
- **证据级别标注**：缺陷事实 = **E3 静态读码**（行号绑定 `0f8774c`）+ 本批 **E2 探针**（§3）；外部事实 R1-R5 = **T1 官方一手**（§4，2026-12-08 实抓）。

---

## 2. 代码事实（E3，行号基于 HEAD `0f8774c`）

### 2.1 A-08 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A08-01** | `broadcast_orders` 逐连接：已关闭跳过；`seq <= last_seq` 去重跳过；队列满时仅设 `slow_since`，未超时即 `continue`（**新事件不入队、`last_seq` 不推进、返回值不计、无任何日志/计数/帧**） | [ws_hub.py L70-L94](../services/ws_hub.py#L70-L94) |
| **C-A08-02** | 宽限期（`slow_seconds`，默认 5.0）超时后：`closed=True`、`close_code=1013`、入队 `{"type":"error","code":"slow_consumer"}`，随后 `continue`；该连接此后不再收帧，`_pump` 弹到 close 帧后 `ws.close(1013)` | [ws_hub.py L78-L90](../services/ws_hub.py#L78-L90)、[ws_routes.py L93-L102](../services/ws_routes.py#L93-L102) |
| **C-A08-03** | `last_seq` 仅在成功入队时推进（L91），因此「丢弃窗口内的事件 → 后续事件 seq 跳变」在客户端**可被算术检测**，但服务端不提供显式缺口信号；[DESIGN_p054 L412](DESIGN_p054_service_layer.md#L412) 把缺口检测责任交给客户端（「客户端发现缺口 → 主动重连取 snapshot」） | 同左 |
| **C-A08-04** | `ErrorCode.QUEUE_OVERFLOW = "queue_overflow"` 已定义且被 DESIGN_p054 §3.6 帧契约（L404）列为合法 error code，但**全仓无生产点**（E3 grep：仅 contracts.py 定义 + test_g15 断言常量值） | [contracts.py L9-L14](../services/contracts.py#L9-L14)、[DESIGN_p054 L404](DESIGN_p054_service_layer.md#L404) |
| **C-A08-05** | `Metrics.ws_slow_consumers` Counter 已声明（`p054_ws_slow_consumers_total`）但**全仓零自增**；`ConnectionHub` 构造签名不含 metrics 依赖，`broadcast_orders` 无观测出参（只有 `delivered` 计数，生产调用方忽略） | [metrics.py L40-L42](../services/metrics.py#L40-L42)、[ws_hub.py L36-L50](../services/ws_hub.py#L36-L50)、[ws_routes.py L143-L147](../services/ws_routes.py#L143-L147) |
| **C-A08-06** | 既有测试锁定三条语义：队列内既有帧不丢（g9：`delivered==0` 且队列保持 `[1,2]`）；超时 close 1013 + `slow_consumer` 帧（g8/g16/b14b）；行情丢旧/合并（g10/g11，与本项无关） | [test_p054_ws_protocol.py L94-L186](../tests/test_p054_ws_protocol.py#L94-L186)、[test_p060b_ws_api.py L99-L109](../tests/test_p060b_ws_api.py#L99-L109) |

### 2.2 A-09 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A09-01** | `api_broadcast_pause`：写 `app.state.paused` → 若 `publisher` 非空则 publish `settings.admin_channel`（缺省 `p054:admin`）→ 返回 `{"paused": paused}`；**无 publisher 分支不存在** | [api.py L342-L349](../services/api.py#L342-L349) |
| **C-A09-02** | `app.state.paused` 全仓**只写不读**：两处写（L345 端点、L362 初始化），零读取点；真正生效路径是 `admin_subscriber` → `market_hub.set_paused`（仅当 `bus` 注入且 lifespan 启动订阅任务） | [api.py L344-L362](../services/api.py#L344-L362)、[ws_routes.py L158-L162](../services/ws_routes.py#L158-L162)、[api.py L139-L157](../services/api.py#L139-L157) |
| **C-A09-03** | WS 挂载条件为 `orders_hub and market_hub and bus` 三者齐备（L363-L366）；`publisher` 与 `bus` 相互独立 → 存在「有 publisher 无 bus」（消息发出但本进程无订阅者，依赖其他 worker）与「无 publisher 有 hub 无 bus」（端点纯空操作）两种组合 | [api.py L363-L366](../services/api.py#L363-L366)、[api_worker.py L151-L174](../services/api_worker.py#L151-L174) |
| **C-A09-04** | 既有断言：f3（reader 403）、f4（admin 200 + `paused` 子集 + publish 消息**精确** `[("p054:admin", {"paused": True})]`）、f8（路由存在性）；无「无 publisher 生效语义」用例 | [test_p054_api_auth.py L70-L96](../tests/test_p054_api_auth.py#L70-L96)、[L132-L142](../tests/test_p054_api_auth.py#L132-L142) |

### 2.3 A-12 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A12-01** | `_fresh(raw)`：`None → False`；取 `raw.split(":",1)[0]` 后 `float()`；**`ValueError → return True`**（注释「非时间戳负载（旧 "ok"）→ 以 TTL 存在为准」）；数字则按 `ready_staleness_seconds=3.0` 判鲜 | [api_worker.py L96-L105](../services/api_worker.py#L96-L105)、[config.py L26](../services/config.py#L26) |
| **C-A12-02** | readiness 路由把 reader 的布尔值传入 `evaluate_readiness(heartbeats={trading, consumer})`；reader 返回体固定 5 键（`trading/consumer/threads/relay_last_unsent/threads_required`），**无解析失败计数** | [api.py L252-L275](../services/api.py#L252-L275)、[api_worker.py L107-L130](../services/api_worker.py#L107-L130) |
| **C-A12-03** | 现行三类心跳写者均写 `<ts>:<int>` / `<ts float>`：`Heartbeat.beat_once`（默认 `f"{int(time.time())}:0"`）、`OutboxRelay`（`f"{int(time.time())}:{pending}"`）、`market_gateway.serve`（`f"{time.time():.3f}"`）；**无生产写者写 `"ok"`**（`write_heartbeat()` helper 全仓零调用） | [trading_worker.py L360-L374](../services/trading_worker.py#L360-L374)、[outbox_relay.py L173](../services/outbox_relay.py#L173)、[market_gateway.py L93-L97](../services/market_gateway.py#L93-L97) |
| **C-A12-04** | 同缺陷在 P-055 已记录（F-D5：旧默认值 `"ok"` → `_fresh` 恒 True → staleness 失效），当时只修写者；[DESIGN_a_02 §1.2](DESIGN_a_02_service_thread_resilience.md#L26) 明示 A-12 不在其范围 | [DESIGN_p055 L224](DESIGN_p055_microservices.md#L224)、[DESIGN_a_02 L26](DESIGN_a_02_service_thread_resilience.md#L26) |
| **C-A12-05** | `/health/ready` 对 reader 缺键的防御默认是 **True（健康）**：`payload.get(key, True)`；reader 恒返回两键，当前实际影响为零，属同族 fail-open | [api.py L268-L274](../services/api.py#L268-L274) |

### 2.4 调用/生产/消费链

| 环节 | 事实 | 证据 |
|---|---|---|
| A-08 生产 | 唯一调用方 `orders_subscriber._handle`：`hub.broadcast_orders(int(payload["seq"]), payload["event"])`，**忽略返回值** → 丢弃不可观测 | [ws_routes.py L143-L147](../services/ws_routes.py#L143-L147) |
| A-08 消费 | `_pump` 20ms 轮询 `conn.next_frame()`；`orders_q` 弹帧 → `ws.send_json`；`gap` 帧若新增会原样下发（orders 路径 `wrap_market=False`，`_wrap` 对未知类型仅在 market 路径包裹） | [ws_routes.py L93-L124](../services/ws_routes.py#L93-L124) |
| A-09 生产 | 端点单点；配置面 `admin_channel`（默认 `p054:admin`）、`market_hub`、`publisher` 均由 `api_worker.main` 注入 | [api_worker.py L151-L174](../services/api_worker.py#L151-L174) |
| A-09 消费 | `admin_subscriber` → `hub.set_paused(bool(payload["paused"]))`；`broadcast_market` 早退 `return 0`（缓存仍更新，D6） | [ws_routes.py L158-L162](../services/ws_routes.py#L158-L162)、[ws_hub.py L108-L112](../services/ws_hub.py#L108-L112) |
| A-12 生产 | `build_heartbeat_reader(settings)` 在 `api_worker.main` 装配；单元测试经 `test_p055_runtime` 注入替身 bus | [api_worker.py L90-L132](../services/api_worker.py#L90-L132)、[test_p055_runtime.py L89-L101](../tests/test_p055_runtime.py#L89-L101) |
| A-12 消费 | `evaluate_readiness` → `reasons[]`（`stale_trading` / `stale_consumer`）→ 503 | [api.py L61-L113](../services/api.py#L61-L113) |

### 2.5 测试面影响（新增 vs 既有）

| 项 | 影响 | 依据 |
|---|---|---|
| g8 / g16 / b14b（超时 close 1013 + slow_consumer） | **必须保持绿**；M-A08-A 保留该语义 | §2.1 C-A08-02/C-A08-06 |
| g9（满队列不丢既有帧，`delivered==0`） | 保持绿；gap 帧在**后续可写时机**补发，不改变「满队列当次不入队」 | C-A08-01 |
| f4（publish 消息精确断言） | M-A09-A 不改变 publish 载荷形状，仅新增本地兜底与响应 `effective` 键（子集断言安全） | C-A09-04 |
| p055_runtime（数字 ts 语义） | 保持绿；M-A12-A 只改非数字分支 | C-A12-01 |
| 既有「无 publisher pause」用例 | **不存在**（grep 实证），新增用例无冲突 | C-A09-04 |
| 全仓 golden / 快照涉及三缺陷 | **无**（E3 grep：`queue_overflow` 仅常量断言；`broadcast-pause` 仅 f3/f4/f8） | 同左 |

---

## 3. E2 探针（运行时复现）

- **探针位置**：`%TEMP%\a08_probe\probe_degradation.py`（仓库外，只读运行，不写仓库）。
- **命令**：`$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe %TEMP%\a08_probe\probe_degradation.py`（cwd = 仓库根；HEAD `0f8774c`）。
- **读数**（2026-12-08，全部 `[OK]`，exit 0）：

| ID | 断言 | 实测读数 |
|---|---|---|
| **P1a** | 宽限期内丢事件 | `delivered=0 queue_seq=[1,2] last_seq=2`（新事件未入队且 `last_seq` 不推进） |
| **P1b** | 无 gap 帧 / 无 dropped 计数 | `hub.dropped 存在=False 帧类型=['delta','delta']` |
| **P1c** | 追平后无损假象 | 排空后 `delivered=1 新帧seq=[4] closed=False` → 客户端序列 1,2,4，**seq=3 永久丢失且无提示** |
| **P1d** | 仅超时后 close | `closed=True close_code=1013`（≤5s 窗口内零可观测信号） |
| **P2** | 无 publisher 时 200 但无效果 | `status=200 body={'paused': True} app.state.paused=True market_hub.paused=False 行情推送=1`（已注册连接仍收行情） |
| **P3a** | 非时间戳负载判 fresh | `trading('ok')=True consumer('not-a-timestamp')=True` |
| **P3b** | 无解析失败计数 | readiness 键集 `['consumer','relay_last_unsent','threads','threads_required','trading']` |
| **P3c** | 数字 ts 语义正常（对照） | `当前ts=True 旧ts=False` |

> 探针首跑 P2 曾 NG（`market_hub` 未注册连接导致 `delivered=0`），系探针自身构造缺陷，补 `market_hub.register()` 后复现成立——与缺陷判定无关，如实记录。

---

## 4. 外部取证（T1，2026-12-08 实抓）

| ID | 事实 | 来源 |
|---|---|---|
| **R1** | WebSocket Close Code `1013 = Try Again Later` 为 IANA 注册项（非 RFC 6455 原始 1000-1011 段），语义即「稍后重试」——现行 `close(1013)` 与「慢消费者断开 + 重连」语义一致 | [IANA WebSocket Close Code Number Registry](https://www.iana.org/assignments/websocket/websocket.txt)（`1013 Try Again Later`，2026-11-20 更新） |
| **R2** | SSE/EventSource 在重连时通过 `Last-Event-ID` 请求头把最后事件 ID 报告给服务端，服务端可据此补发缺失事件——即「显式缺口 + 可重放」是标准事件流恢复模式；本项目对应物为 `resume_last_seq` + REST `/api/events?after_seq=` | [WHATWG HTML §9.2.4 The Last-Event-ID header](https://html.spec.whatwg.org/multipage/server-sent-events.html#the-last-event-id-header)（L294/L306） |
| **R3** | Kubernetes readiness 语义：「If the readiness probe fails, the pod will be marked unready and will not receive traffic from any services」——健康判定必须 fail-closed，把未知/不可解析当健康会使该机制失效 | [Kubernetes: Configure Liveness, Readiness and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)（L234） |
| **R4** | HTTP 200 语义：「indicates that a request has succeeded」；POST 语境为「An action succeeded」——动作未生效时返回 200 属语义失真（应为 503 或明确标注未生效） | [MDN 200 OK](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/200) |
| **R5** | Redis `SET` 的 `EX/PX/EXAT/PXAT/KEEPTTL` 均为**可选**参数；go-redis 参数注释「Zero expiration means the key has no expiration time」——非时间戳加载若以 SET 无 TTL 写入将**永久存在**，故「以 TTL 存在为准」的假设不成立 | [Redis SET](https://redis.io/docs/latest/commands/set/)（L211 注释） |

---

## 5. 方案对比

### 5.1 A-08：订单广播 gap 可见性

| 方案 | 内容 | 优点 | 缺点 / 风险 |
|---|---|---|---|
| **M-A08-A（推荐）** | 保留 ≤5s 宽限。宽限期内每次丢弃：hub 级 `dropped_orders` 计数 + 连接级记录待发 gap 区间 `[from_seq, to_seq]`（合并连续/多次丢弃）；在该连接**下一个可写时机**（下一次成功入队前）先入队 `{"type":"gap","from_seq":F,"to_seq":T}` 再入队 delta；超时仍 `close(1013)` + `slow_consumer` 帧 | 客户端显式可见缺口（无需自行算术推断）；运维可计数；完全兼容 g8/g9/g16/b14b；D13「绝不静默丢」达成 | gap 帧占一个队列槽，两个实现子变体各有风险待 Step 3 权衡（复审 P3-3）：①「gap+delta 一次入队」会瞬时软化 `orders_max` 上界（满载时队列可超限至 _pump 排空）；②「gap 先入队」若下一次事件仍满会再丢弃再记 gap（gap 合并语义需定义）。另需定义帧 schema 并同步 DESIGN_p054 §3.6 |
| **M-A08-B** | 首满即断：第一次队列满立刻 `close(1013)` + `slow_consumer`，取消 ≤5s 宽限 | 实现最简；重连即走 snapshot 恢复 | 违反 D13 声明的「等待 ≤5s」；抖动型慢消费者被立即断开，重连风暴风险；需改设计契约 |
| **M-A08-C** | 仅加计数（hub/连接级 + 日志），不补 gap 帧 | 零协议变更、最小改动 | 客户端仍无显式信号；仅运维可见，D13 语义仍未完全达成 |

**M-A08-A 关键约束**（供 Step 3 细化）：
- `last_seq` 推进规则不变（仅在真实 delta 入队时推进）——保证去重与缺口算术一致（C-A08-03）；**gap 帧建议不推进 `last_seq`**（元信息帧非事件帧，丢弃窗口已由帧内 `from_seq/to_seq` 显式声明），该语义随 D1 在 Step 3 定稿（复审 P3-2）。
- gap 帧**不带 seq**：在 `snapshot_and_stream`（[ws_hub.py L183-L184](../services/ws_hub.py#L183-L184)）中 `f.get("seq",0)=0` 不满足 `> snapshot["seq"]`，故**不进入 pending 重发列表**；但 L184 的 `<=` 分支会**将其保留在 `conn.orders_q` 中由 `_pump` 常规下发**（与 §2.4「原样下发」一致——非「淘汰」，复审 P1-1 更正）。真实重连路径（[ws_routes.py L45/L66](../services/ws_routes.py#L45)）使用新 conn（空队列）+ 旧 conn 注销，**待发 gap 区间不跨连接存续（gap 区间生命周期 ≤ 连接生命周期，复审 P3-4）**——重连后状态由 snapshot 覆盖、事件历史走 REST `/api/events`。
- `_pump` 对 orders 路径不包装未知帧类型，gap 帧可原样下发（C-A08-04 链）。
- 计数落点二选一：`ConnectionHub` 内建 `dropped_total`（纯 stdlib、可被 `/metrics` 读取）或 hub 注入 `Metrics`（改构造签名，需评估 b14b 等直接构造点 8 处）——Step 3 裁决。

### 5.2 A-09：broadcast-pause 无 publisher 时的生效语义

| 方案 | 内容 | 优点 | 缺点 / 风险 |
|---|---|---|---|
| **M-A09-A（推荐）** | 拆分生效路径：若 `publisher` 非空 → 保持 publish（消息形状 `{"paused": bool}` 不变）；否则若 `market_hub` 非空 → 直调 `market_hub.set_paused(paused)`；响应增 `effective: "published"\|"local"\|"none"`（`app.state.paused` 保留为观测值） | 嵌入式/单进程语义正确；f4 精确断言不破；响应诚实；零新依赖 | 响应 schema 增量（`effective`）需在 CHANGELOG/DESIGN 明示；「publisher 存在但本进程无订阅者」仍依赖跨 worker（既有语义，不扩围） |
| **M-A09-B** | 无 publisher → 返回 503 `{"detail":"pause not effective: no publisher"}` | 语义最强硬，调用方不会误判 | 嵌入式单进程（合法部署形态）能力被禁用；与 D19「唯一写端点」的管理面可用性冲突；测试/开发路径需额外分支 |
| **M-A09-C** | 无 publisher 时同时本地生效**且**返回 503（双保险） | 行为已生效但状态码告知降级 | 200/503 语义混用更混乱；不推荐 |

**M-A09-A 关键约束**：
- publish 载荷保持 `{"paused": paused}` 精确形状（f4 断言 `published == [("p054:admin", {"paused": True})]`）。
- 有 publisher 时是否**同时**本地 `set_paused`（幂等加速）需 Step 3 裁决（D5）。两方向分析（复审 P3-7）：①「有 publisher 无 bus」组合下 WS 未挂载（[api.py L363](../services/api.py#L363) 挂载需 bus 非空）→ market_hub 无连接，本地 set_paused 无实际效果；②标准部署（api_worker.main）中本进程订阅闭环已覆盖，同时本地的增量收益仅为订阅断连重建窗口（[ws_routes.py L165-L192](../services/ws_routes.py#L165)）内的鲁棒性与 ms 级时序。f4 场景 `market_hub=None` 两方向均无副作用。**复审倾向「同时本地」**（幂等低风险，`effective` 标注反映实际路径）。
- `market_hub` 与 `bus` 均缺（未挂 WS）→ `effective="none"`，仍 200（无 WS 可暂停，属正常空集）。

### 5.3 A-12：心跳解析失败判定

| 方案 | 内容 | 优点 | 缺点 / 风险 |
|---|---|---|---|
| **M-A12-A（推荐）** | `float()` 失败 → `return False`（fail-closed）；同时计数 `parse_errors`（reader 返回体新增 `heartbeat_parse_errors: int`，仅 >0 时写入 readiness body 并记 warning 日志） | readiness 不再把未知当健康（R3）；可诊断（P3b 缺口闭合）；写者侧无 `"ok"` 生产点（C-A12-03），兼容风险低 | 若外部/旧部署仍写 `"ok"` 将转 503 —— 需在 CHANGELOG 与 DESIGN 明示（兼容窗口 D6） |
| **M-A12-B** | 保留 `True`，仅加计数 + 日志 | 零行为变更 | 核心缺陷（未知当健康）未修，与 A-12 立项语义不符 |
| **M-A12-C** | `"ok"` 特判为 True、其他非数字 False | 兼顾「旧 ok」兼容 | `"ok"` 语义本身无法区分新鲜度（R5：无 TTL 即永久健康）；特判保留了不成立的假设 |

**M-A12-A 关键约束**：
- 计数落点：reader 闭包内 `parse_errors` 计数（进程内累计）→ 返回体新增键 → `evaluate_readiness` 新增可选入参透传到 body（仅 >0 输出，避免既有 body 快照断言——E3 确认无 body 精确断言，仅 `status/reasons` 子集断言）。可见性边界（复审 P3-6 显式化）：`P054_WORKERS=1` 强制单 worker（[api_worker.py L146-L148](../services/api_worker.py#L146) `SystemExit`），多 worker 聚合问题不适用；嵌入式多实例各自计数、各自 readiness，无聚合需求。
- 数字 ts 语义（P3c）与 `ready_staleness_seconds` 完全不变；`_parse_snapshot`/`_parse_unsent` 不动。
- `payload.get(key, True)` 的 fail-open（C-A12-05）不在本批扩围（O-1）。

---

## 6. 裁决建议（D1-D7，Step 3 定稿）

| ID | 决策点 | 建议 | 备选 |
|---|---|---|---|
| **D1** | A-08 gap 帧 schema 与注入时机（含 gap 是否推进 `last_seq`） | `{"type":"gap","from_seq":F,"to_seq":T}`，在下一个可写时机补发；gap 不推进 `last_seq`（建议语义，复审 P3-2）（M-A08-A） | 立即断开（M-A08-B）/ 仅计数（M-A08-C） |
| **D2** | A-08 丢弃计数落点 | hub 内建 `dropped_total`（零新依赖、零构造签名破坏）+ 可选 `/metrics` 读值接线 | hub 注入 Metrics（改 8 处构造点） |
| **D3** | A-08 超时关闭语义 | 保持 `close(1013)` + `slow_consumer` 帧不变（g8/g16/b14b 零回归） | — |
| **D4** | A-09 无 publisher 生效 | 本地 `market_hub.set_paused` + 响应 `effective` 增量（M-A09-A） | 503（M-A09-B） |
| **D5** | A-09 publish 载荷与本地同步 | 保持 `{"paused": bool}` 精确形状（f4）；有 publisher 时**同时本地 `set_paused`**（复审 P3-7 倾向：幂等低风险，补订阅重建窗口鲁棒性） | 仅 publish（现状） |
| **D6** | A-12 兼容取舍 | 解析失败 → stale（fail-closed）+ 计数；CHANGELOG 明示「非 `<ts>:<int>` 心跳将导致 503」 | `"ok"` 特判 |
| **D7** | A-12 计数曝光 | readiness body `heartbeat_parse_errors`（仅 >0）+ warning 日志 | 仅日志 |

---

## 7. 测试设计建议（Step 3/5 细化，ID 预留）

| ID | 断言 | 对应 |
|---|---|---|
| **T-A08-01** | 宽限期内丢弃 → 丢弃计数（DESIGN 定名 `dropped_orders`）增长；队列保持既有帧；`last_seq` 不推进 | C-A08-01 |
| **T-A08-02** | 追平后下一个 delta 前出现 `gap` 帧，`from_seq/to_seq` 精确；delta seq 跳变 | P1c / D1 |
| **T-A08-03** | 连续多次丢弃合并为单区间（或按裁决拆多帧）；区间端点正确 | D1 |
| **T-A08-04** | 超时仍 `close(1013)` + `slow_consumer`（g8/g16/b14b 语义锁定） | D3 |
| **T-A08-05** | 同 conn 直调 `snapshot_and_stream`：pending 重发列表不含 gap 帧（不重复补发）；gap 帧保留在 `orders_q` 由 _pump 常规下发；真实重连（新 conn 空队列 + 旧 conn 注销）无残留 gap | §5.1 约束（P1-1 更正后） |
| **T-A09-01** | `publisher=None` + `market_hub` → 200、`market_hub.paused=True`、`effective="local"`、行情 `broadcast_market` 返回 0 | P2 / D4 |
| **T-A09-02** | `publisher=None` + 无 hub → `effective="none"`，200 | D4 |
| **T-A09-03** | `publisher` 存在 → publish 载荷 `{"paused": bool}` 精确；f4 零回归 | D5 |
| **T-A12-01** | `"ok"` / `"not-a-timestamp"` → `trading/consumer=False` | P3a / D6 |
| **T-A12-02** | 数字 ts 新鲜/过期语义不变（P3c 锁定） | D6 |
| **T-A12-03** | `heartbeat_parse_errors` 计数递增并出现在 readiness body（仅 >0） | P3b / D7 |
| **T-A12-04** | `/health/ready` 端到端：非时间戳心跳 → 503 + `stale_trading`/`stale_consumer` | R3 |
| **T-R1..4** | g8/g9/g16/b14b、f3/f4/f8、p055_runtime、全量回归 | §2.5 |

---

## 8. 门禁影响预估

| 项 | 基线（`0f8774c`） | 目标 |
|---|---|---|
| collect | **1849**（6.08s） | **1860±2**（新增 1 测试文件，约 11-13 例） |
| 全量 | **1848 passed + 1 skipped**（CI `48002285215`） | 同幅递增，仍 1 skipped |
| mypy（CI 目标串） | **169 files 0 errors** | **169·0**（改动在 services，已在目标串；新测试不在 mypy 范围） |
| black | **360 unchanged** | **361**（新测试文件） |
| lint-imports | **3 kept, 0 broken** | 不变（services 内部依赖方向不变） |
| `uv lock --check` | exit 0 | 不变（零新依赖） |

> 相关测试子集基线（P3-5 补录）：4 文件（ws_protocol / p060b_ws_api / p055_runtime / a02）**43 passed + 1 skipped**（2.17s）；复审扩至 5 文件（含 api_auth f 组 12 例）**55 passed + 1 skipped**（2.55s），数学自洽。

---

## 9. 未决项与观察

| ID | 内容 | 处置 |
|---|---|---|
| U-1 | gap 帧 schema 需与 DESIGN_p054 §3.6 帧契约对齐 | Step 3 裁决 D1 + Step 9 回写 DESIGN_p054 |
| U-2 | 丢弃计数接线点（hub 内建 vs Metrics 注入）与 `/metrics` 曝光 | Step 3 裁决 D2 |
| U-3 | `"ok"` 兼容窗口：无生产写者（C-A12-03），但外部部署可能存在旧写者 | D6 裁决 + CHANGELOG/DESIGN 明示 |
| U-4 | 有 publisher 时是否同时本地 `set_paused`（幂等加速 vs 双写语义） | Step 3 裁决 D5 |
| O-1 | `/health/ready` `payload.get(key, True)` fail-open | 不扩围，登记备查 |
| O-2 | `write_heartbeat()` helper 全仓零调用（死代码） | 不扩围 |
| O-3 | `Metrics.market_dropped` / `ws_slow_consumers` 历史零自增 | 本批只接 A-08 相关计数；market 侧保持 |

---

## 10. Step 2 异构复审记录（2026-12-08）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（独立 agent，只读） | 八条主线：E3 行号与事实（C- 15 条逐条 + 5 项全仓 grep 断言复核成立）；E2 探针重放（8/8 OK 逐项一致，P2 修正合理性确认）；外部取证抽查（R1 IANA `1013 Try Again Later` / R3 K8s readiness L234 逐字命中）；方案与裁决合理性（含 4a gap 帧过滤关键推演）；测试面零回归推演（g8/g9/g16/b14b/f3/f4/f8/p055_runtime 逐用例）；编号系统与基线（`0f8774c` 一致）；盲区扫描（orders_subscriber 忽略返回值 / hub 计数可达性 / web 无 paused 消费点 / O-1 边界均确认）；定向 pytest（5 文件 55 passed + 1 skipped） | **PASS-WITH-COMMENTS**（**1 P1** / 0 P2 / 7 P3） | **P1-1** §5.1「gap 帧被 snapshot_and_stream 自然淘汰」与代码语义相反（实为：不进 pending 但**保留在 orders_q 由 _pump 常规下发**），且与 §2.4 自相矛盾；T-A08-05 前提不可构造（真实重连用新 conn 空队列 + 旧 conn 注销，gap 区间不跨连接存续）→ §5.1 约束重写 + T-A08-05 重写；**P3-1** §1 台账时点漂移 → 已注「Step 1 前为 pending」；**P3-2** gap 与 `last_seq` 关系未明确 → 建议语义（gap 不推进）写入 §5.1/D1；**P3-3** 两个 gap 入队子变体风险未点明 → 已补；**P3-4** gap 区间生命周期 → 并入 P1-1 修正（≤ 连接生命周期）；**P3-5** §8 缺子集读数 → 已补录；**P3-6** 计数可见性局限 → 已显式化（P054_WORKERS=1 单 worker）；**P3-7** D5 两方向分析 → 已补并倾向「同时本地」 |
| 第 2 轮（同 agent 复核落位） | 9 项落位逐条核验（P1-1 重写三要素 / P3-1..7 语义与行号）+ 交叉检查（§5.1↔§2.4 矛盾消除、T-A08-05 三段断言可测且与 ws_hub L183/L184 行为一致、D1↔§5.1 与 D5↔§5.2 自洽、新增 6 处复审标注与 4 处行号引用全部准确） | **PASS**（0 P1 / 0 P2 / 0 P3；仅 1 条记录级观察：方案表格只述基础路径，D5「同时本地」扩展由 U-4 挂点覆盖，Step 3 合并表述即可） | 全部落位，无新矛盾；RESEARCH 可作为 Step 3 干净输入 |

---

## 11. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-08 | Step 1 初稿：E3 取证（C-A08-01..06 / C-A09-01..04 / C-A12-01..05）+ E2 探针 P1a-d/P2/P3a-c（8/8 复现）+ T1 外部取证 R1-R5 + 方案 M-A08/M-A09/M-A12 三选一 + 裁决建议 D1-D7 + 测试预留 T- 12 例 + 门禁预估 |
| 2026-12-08 | Step 2 复审处置：P1-1（§5.1 gap 帧语义重写 + T-A08-05 重写）+ P3-1..7 全部落回；§10 复审记录回填 |
