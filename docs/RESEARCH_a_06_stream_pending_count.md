# RESEARCH — A-06：`stream_pending` 精确计数（Step 1）

> **批次**：A-06（P3；审计整改 A-01..A-23 最后一项）
> **日期**：2026-12-09
> **状态**：**Step 2 完成**（Step 1：E3 事实 12 条 + E2 探针 P01 OK / P02 降级（无本地 Redis，F3 三段式）+ T1 三源：Redis XPENDING / XINFO CONSUMERS 官方文档 + redis-py 8.0.0 本地源码；Step 2：独立 agent 只读复审 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 1 P3 已落回 §7）**，见 §10；**Step 3 前置自主订正 F-A06-07 类归属（P1，Step 2 漏检）**，见 §10.1）；**已进 Step 3-9**（Step 9 实现与门禁见 IMPL/CHECKLIST；行为面 P03-P13 仍无真实 Redis，O-A06-3 保持开放）。
> **上游**：[初版审计 §3 L92-97](REVIEW_framework_audit_2026-12-04.md)（P2：`stream_pending` 上限 10 000，积压超限后心跳/指标封顶失真；建议「用 `xpending` 汇总或分页累加 + 阈值告警」）→ [独立复核 §A-06 L103-107](REVIEW_framework_audit_recheck_2026-12-04.md)（**降级 P3**：仅监控读数）→ [终审 L44](REVIEW_framework_audit_final_2026-12-04.md)（「确认」：`bus.py` L181-185 上限仅影响监控读数）；PROGRESS §1.4.1 A-06 行（pending，前置 A-05 done）。
> **基线**：`beb7564`（A-13 关闭 + O-A13-1 补登记，工作树干净）；collect **1920**；全量 **1919 passed + 1 skipped**；mypy **170 files 0**；black **366**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；覆盖率 **90.35%**。
> **档案位**：T1（Layer-1：`services/` 运行时行为 + `tests/`）。
> **本批范围**：① `SyncRedisBus.stream_pending` 精确计数（去 1 万封顶）；② 阈值告警（形态待 DESIGN 裁决）；③ 台账订正（PROGRESS §1.4.1 总行 `A-2026-12-04` 状态 + U-VR-1 过期注记，随批关闭）。**不在范围**：`InMemoryBus` / `AsyncRedisBus` 实现 / `OrderStream` Protocol / 新依赖。

---

## 1. 调研目标

1. `stream_pending` 的 1 万封顶是否为确定行为、影响面在哪、P3 定级是否成立？
2. 取「每消费者 PEL 精确计数」的最优 Redis 原语是哪个（准确性 / 复杂度 / 版本兼容 / 客户端支持）？
3. 阈值告警的落点与形态应如何设计才不改变默认行为、不扩张公共契约？

## 2. 调研方法

| 通道 | 用途 | 查询 / 范围 |
|---|---|---|
| 本仓检索（E3） | 静态读码，绑定 `beb7564` | `services/bus.py` / `services/outbox_relay.py` / `services/api_worker.py` / `services/contracts.py` / `services/config.py` / `services/metrics.py` / `tests/test_a05_service_config_wiring.py`；`grep "10_000|xpending|xinfo"`（services） |
| E2 探针 | API 面 + 行为面 | `%TEMP%\a06_probe\probe.py`（P01-P13；结果见 §3.2） |
| 官方文档（T1） | Redis 命令语义 | <https://redis.io/docs/latest/commands/xpending/>、<https://redis.io/docs/latest/commands/xinfo-consumers/>（读取日 2026-12-09） |
| 源码（T1） | 客户端返回形态 | `.venv/Lib/site-packages/redis` 8.0.0（`commands/core.py` / `_parsers/helpers.py` / `_parsers/response_callbacks.py`） |

## 3. 调研发现

### 3.1 E3 仓内事实（`beb7564`）

| ID | 位置 | 事实 | 影响 |
|---|---|---|---|
| **F-A06-01** | [bus.py L192-196](../services/bus.py#L192-L196) | `SyncRedisBus.stream_pending` = `xpending_range(..., count=10_000, consumername=consumer)` 后 `len(rows)` | **封顶确定**：PEL > 10 000 时读数恒为 10 000 |
| **F-A06-02** | [bus.py L99-113](../services/bus.py#L99-L113) | `SyncRedisBus.__init__(redis_url, *, stream_key, group)`；client 由 `redis.Redis.from_url(decode_responses=True)` 创建 | 修复面在实例方法，不动构造 |
| **F-A06-03** | [outbox_relay.py L148-150](../services/outbox_relay.py#L148-L150) | `run_once` 用 `getattr(bus, "stream_pending", lambda _c: 0)` 兜底后写 `metrics.consumer_pending` Gauge | 调用点 ①：Prometheus 指标 `p054_consumer_pending`（[metrics.py L51](../services/metrics.py#L51)） |
| **F-A06-04** | [outbox_relay.py L174-178](../services/outbox_relay.py#L174-L178) | `run` 每轮直接 `self._bus.stream_pending(self._consumer)` → `set_key(heartbeat, f"{int(time.time())}:{pending}", ttl=10)` | 调用点 ②：心跳负载 `<ts>:<pending>`；**频率 = 每轮**（poll 0.2s 或批处理后） |
| **F-A06-05** | [api_worker.py L100-112](../services/api_worker.py#L100-L112)、[L80-90](../services/api_worker.py#L80-L90) | 心跳读取方仅对 `<ts>` 做新鲜度判定（A-12 fail-closed）；`_parse_unsent` 只解析 **trading** 心跳的 `last_unsent` | **消费心跳的 pending 值当前无程序读取点** → 影响面 = 指标 + 运维直读；P3 定级成立 |
| **F-A06-06** | [bus.py L75-77](../services/bus.py#L75-L77) | `InMemoryBus.stream_pending` = `len(self._pending[consumer])`，本就精确 | 零改动面 |
| **F-A06-07** | [bus.py L232-263](../services/bus.py#L232-L263)、[L212-229](../services/bus.py#L212-L229) | `InMemoryBusAdapter.stream_pending`（L262-263）纯委托 `self.bus.stream_pending`（精确）；`AsyncRedisBus`（L212-229）仅有 `publish/subscribe/close`，**无 `stream_pending`** | 异步路径不消费订单流（API/WS 仅 Pub/Sub），故**无第二实现需修**；单点修复面仅 `SyncRedisBus` |
| **F-A06-08** | [contracts.py L41-50](../services/contracts.py#L41-L50) | `OrderStream` Protocol 只有 `add/read/ack/autoclaim`，**无 `stream_pending`** | 非契约面：签名可保持 `(consumer: str) -> int` 不变，零 Protocol 变更 |
| **F-A06-09** | `grep "10_000\|10000\|xpending\|xinfo" services/` | 全 `services/` 仅 bus.py L193-194 一处 `10_000` | 无第二处同型封顶 |
| **F-A06-10** | [test_a05_service_config_wiring.py L63-65](../tests/test_a05_service_config_wiring.py#L63-L65)、[L160-161](../tests/test_a05_service_config_wiring.py#L160-L161)；**Step 4 P2-1 补登**：[test_p060b_bus_protocol.py L59-61](../tests/test_p060b_bus_protocol.py#L59-L61)、[L138-139](../tests/test_p060b_bus_protocol.py#L138-L139) | 两个 `_FakeRedis.xpending_range` fake（test_a05 断言 `stream_pending("c") == 1`；test_p060b 断言 `stream_pending("c") == 2`） | 改实现须同步扩展**两个** fake（仅测试面，可按 TDD 红→绿） |
| **F-A06-11** | [config.py L136](../services/config.py#L136)、[L43](../services/config.py#L43)、[metrics.py L40-42](../services/metrics.py#L40-L42) | 已有阈值型先例：`ws_slow_consumer_seconds=5.0` + `ws_slow_consumers` Counter；`ready_staleness_seconds=3.0` | 阈值告警可沿用「配置默认值 + 计数器/日志」仓内模式，无需新机制 |
| **F-A06-12**（分析性推断，未实测） | [bus.py L192-196](../services/bus.py#L192-L196) + [outbox_relay.py L174-178](../services/outbox_relay.py#L174-L178) | 现实现每次调用回传至多 1 万条明细（4 字段/条）；调用频率为每轮 | **现实现成本随积压线性放大**（O(1) 结论源自 T1-1 复杂度段，Step 4 P3-3 标注）；精确方案（O(1)）反而降本——修复同时消除性能坏味道 |

### 3.2 E2 探针（`%TEMP%\a06_probe\probe.py`，2026-12-09）

| ID | 状态 | 读数 / 说明 |
|---|---|---|
| P01 | **OK** | `redis=8.0.0`；`xinfo_consumers(name, groupname) -> list[dict]`；`xpending(name, groupname) -> dict`；`xpending_range(name, groupname, min, max, count: int, consumername=None, idle=None)` |
| P02 | **FAIL（降级）** | `redis://127.0.0.1:6379/15` 与 `/0` 均 `Timeout connecting to server`；Docker `com.docker.service` = **Stopped**（不主动启动桌面应用）；`fakeredis` 未安装 |
| P03-P13 | **未执行** | 行为面（12 000 条 PEL 复现封顶 / 三原语读数对比 / 消费者隔离 / 延迟对比 / `SyncRedisBus` 直连）设计已固化在探针脚本，**留 Step 9/10 具备真实 Redis 时补跑**（沿用 P-055 `P054_TEST_REDIS_URL` 先例） |

**降级链（F3 三段式）**：本地 Redis 通道失败（timeout）→ Docker 通道失败（daemon Stopped）→ 实际通道：redis-py 8.0.0 API 面 E2（P01）+ 仓内源码 E3 + Redis 官方文档 T1。**未取证**：行为面读数（封顶复现、延迟对比）。

### 3.3 T1 外部取证

**T1-1｜Redis XPENDING 官方文档**（源 A，读取日 2026-12-09，适用范围 Redis Open Source 5.0.0+）

- 「With no optional arguments, `XPENDING` returns a summary. Providing `start`, `end`, and `count` returns the extended (detailed) form.」
- `count`：「The maximum number of messages to return.」→ **封顶根因**：`count=10_000` 即「最多返回 1 万条」，`len()` 因而恒 ≤ 10 000。
- 复杂度：「O(N) with N being the number of elements returned, so asking for a small fixed number of entries per call is O(1). … When the command returns just the summary and the list of consumers is small, it runs in O(1) time; otherwise, an additional O(N) time for iterating every consumer.」
- 汇总形态返回：「the total number of pending messages for this consumer group … and then list every consumer in the consumer group **with at least one pending message**, and the number of pending messages it has.」→ 组级总数 ≠ 单消费者；0 pending 的消费者不出现，**调用方须兜底 0**。

**T1-2｜Redis XINFO CONSUMERS 官方文档**（源 B，读取日 2026-12-09，since 5.0.0，复杂度 O(1)）

- 「This command returns the list of consumers that belong to the `groupname` consumer group of the stream stored at `key`.」
- `pending`：「**the number of entries in the PEL**: pending messages for the consumer, which are messages that were delivered but are yet to be acknowledged」→ 正是 `stream_pending(consumer)` 的语义。
- 其余字段：`name` / `idle` / `inactive`（7.2.0 起 `idle` 改为「上次尝试交互」、新增 `inactive`）。
- 未在列表中的消费者名（从未 `XREADGROUP`/`XCLAIM`）→ 不在返回中，**调用方须兜底 0**。

**T1-3｜redis-py 8.0.0 客户端源码**（源 C；与 A/B 不同实现主体，独立佐证）

- [core.py L7330-7349](file:///f:/Coding/Factor_Trading_v3.0/.venv/Lib/site-packages/redis/commands/core.py#L7330-L7349)：`xinfo_consumers` → `execute_command("XINFO CONSUMERS", name, groupname)`，返回类型 `list[dict[str, Any]]`。
- [response_callbacks.py L271](file:///f:/Coding/Factor_Trading_v3.0/.venv/Lib/site-packages/redis/_parsers/response_callbacks.py#L271)：`"XINFO CONSUMERS": parse_list_of_dicts`（RESP2）；[helpers.py L757-758](file:///f:/Coding/Factor_Trading_v3.0/.venv/Lib/site-packages/redis/_parsers/helpers.py#L757-L758) → `list(map(pairs_to_dict_with_str_keys, response))` → 字典键为服务端字段名（`name` / `pending` / `idle` / `inactive`）。
- [helpers.py L854-863](file:///f:/Coding/Factor_Trading_v3.0/.venv/Lib/site-packages/redis/_parsers/helpers.py#L854-L863)：`parse_xpending` → `{"pending": 组级总数, "min", "max", "consumers": [{"name", "pending"}]}`；L866-868 `parse_xpending_range` → 明细 4 字段。

## 4. 综合分析

### 4.1 关键发现（含置信度）

1. **封顶是确定行为**：代码传 `count=10_000`（E3）且 Redis 文档定义 `count` 为「最大返回条数」（T1-1）→ **[置信度 ★★★★★]**
2. **影响面仅观测**：消费心跳 pending 值无程序读取点（F-A06-05），不参与交易/风控/晋级门 → P3 维持 **[置信度 ★★★★★]**
3. **最优原语 = `XINFO CONSUMERS`**：O(1)、直接给 per-consumer PEL 计数、redis-py 已封装（T1-2/T1-3）→ **[置信度 ★★★★★]**
4. **修复同时降本**：现实现每次最多回传 1 万明细且每轮调用；精确原语单次 O(1)（F-A06-12 + T1-1 复杂度段）→ **[置信度 ★★★★☆]**
5. **阈值告警应落 `ConsumerLoop`**：bus 层只做「读数」，告警需要 metrics/日志上下文与去抖策略；仓内已有阈值+计数器先例（F-A06-11）→ **[置信度 ★★★☆☆]（设计裁决点）**

### 4.2 技术 landscape（三原语对比）

| 原语 | 语义 | 复杂度（Redis 侧） | 版本 | 适用性 |
|---|---|---|---|---|
| `XPENDING key group start end count [consumer]`（现状） | 明细列表 | O(返回条数) | 5.0.0+ | 封顶；高积压时回传成本线性 |
| `XPENDING key group`（汇总） | 组级总数 + 每消费者计数（仅 >0 者） | O(1)（消费者少时） | 5.0.0+ | 可派生 per-consumer，但语义是组级汇总，需遍历 consumers |
| `XINFO CONSUMERS key group` | 每消费者 `pending`（PEL 条数） | **O(1)** | 5.0.0+ | **直接命中 `stream_pending(consumer)` 语义**；需兜底未知消费者 = 0 |

> 审计建议的「`xpending` 汇总或分页累加」两条路径均可实现精确读数；调研结论是第三条更优路径（`XINFO CONSUMERS`）——三者对比见 §5 矩阵，最终裁决留 DESIGN（Step 3）。

### 4.3 本仓空白

- 无任何 pending 积压阈值/告警（`grep` 阈值相关仅有 WS 慢消费者与 readiness 陈旧度）；
- 消费心跳的 pending 字段无读取方——可作为未来观测面（不属本批）。

## 5. 方案矩阵（7 维）

> 维度：D1 准确性 / D2 Redis 侧复杂度 / D3 网络与序列化成本 / D4 版本与客户端兼容 / D5 可测性 / D6 改动面 / D7 风险

| 方案 | 做法 | D1 | D2 | D3 | D4 | D5 | D6 | D7 |
|---|---|---|---|---|---|---|---|---|
| **M-A（推荐）** | `stream_pending` 改 `xinfo_consumers` 后按 `name` 匹配取 `pending` | 精确（per-consumer） | **O(1)** | 每轮 1 次 O(消费者数) 小响应 | Redis 5.0.0+ / redis-py 已封装 | fake 增 `xinfo_consumers` 即全离线可测 | bus.py 1 方法 + 1 测试 fake + 阈值点 | 未知消费者须兜底 0；NOGROUP 语义与现状一致 |
| M-B | 改 `xpending` 汇总，取 `consumers` 中本消费者计数 | 精确（per-consumer） | O(1)（消费者少）/ O(N) 遍历 | 组级汇总响应 | 5.0.0+ | 同上 | bus.py 1 方法 | 语义是组级汇总；多消费者时需过滤；0 pending 不出现 |
| M-C | 分页累加 `xpending_range`（游标循环） | 精确 | O(页数 × 10k) | 高积压时多轮大响应 | 5.0.0+ | 需 fake 支持游标 | 循环逻辑 + 边界（空页/游标推进） | 游标/`(` 前缀边界易错；最慢 |
| M-D | 维持现状 + 文档声明「读数上限 1 万」 | 失真 | — | 线性放大 | — | — | 仅文档 | **不消除缺陷**（审计「确认」项未闭环） |

**倾向**：M-A（D1/D2/D3/D5 全面占优；D7 两项均有明确处置）。

## 6. 结论与建议

1. 缺陷成立且为 P3：仅监控读数失真，无交易语义影响；但「读数会撒谎」与 A-08/A-09/A-12「不静默降级」同族，应修。
2. 技术路线建议 **M-A（`XINFO CONSUMERS`）**；M-B 作为回退候选；M-C/M-D 拒绝理由与代价留 DESIGN §决策表展开。
3. 阈值告警建议落 `ConsumerLoop.run`（读数处），形态候选：配置项 `consumer_pending_warn_threshold`（默认 `None`/关闭）+ 超阈 `_log.warning`（去抖策略待裁决）——**须保证默认行为零改变**。
4. 行为面证据缺口：本机无 Redis，P03-P13 未实测；Step 9/10 若有真实 Redis（`P054_TEST_REDIS_URL`）须补跑并回填 §3.2。

## 7. 未决项登记（交 DESIGN 裁决）

| ID | 事项 | 候选 |
|---|---|---|
| **U-A06-1** | 阈值告警形态（含 3 个子裁决项） | (a) 配置项 + 日志（默认关闭） / (b) 常量 + 计数器 / (c) 不做（仅精确读数）；**子项①落点**：bus 层 vs `ConsumerLoop.run`（读数处，§4.1-5） / **子项②去抖策略**：每轮告警 vs 首次+恢复（§6.3 待裁决） |
| **U-A06-2** | 未知消费者（从未被 `XREADGROUP`）语义 | (a) 返回 0（与 `InMemoryBus` 一致） / (b) 抛错（破坏向后兼容） |
| **U-A06-3** | 多消费者场景的正确性 | (a) 仅按 `consumer` 参数精确匹配（推荐） / (b) 回退组级总数（语义错，拒绝） |
| **U-A06-4** | 心跳负载是否升级为结构化 JSON | (a) 本批不动（保持 `<ts>:<int>`，A-12 已容错） / (b) 改 JSON（破坏面大，拒绝） |
| **U-A06-5** | 观测面补充：把 pending 暴露到 readiness/指标标签 | (a) 不做（超范围） / (b) 单列后续项 |

## 8. 来源清单（F1/F2）

| # | 来源 | Layer | 版本 / ID | 日期 | 读取/发布 |
|---|---|---|---|---|---|
| S1 | [Redis XPENDING 命令文档](https://redis.io/docs/latest/commands/xpending/) | T1 官方文档 | Redis Open Source 5.0.0+；页面标注 since 5.0.0 | 2026-12-09 | 读取日 |
| S2 | [Redis XINFO CONSUMERS 命令文档](https://redis.io/docs/latest/commands/xinfo-consumers/) | T1 官方文档 | Redis Open Source 5.0.0+；7.2.0 变更 idle/inactive | 2026-12-09 | 读取日 |
| S3 | redis-py 源码（本地 `.venv`） | T1 源码 | 8.0.0（`uv.lock` L2625-2626） | 2026-12-09 | 读取日 |
| S4 | [初版审计](REVIEW_framework_audit_2026-12-04.md) / [复核](REVIEW_framework_audit_recheck_2026-12-04.md) / [终审](REVIEW_framework_audit_final_2026-12-04.md) | 仓内文件 | `beb7564` | 2026-12-04 | 发布日 |
| S5 | `services/bus.py` / `outbox_relay.py` / `api_worker.py` / `contracts.py` / `config.py` / `metrics.py` / `tests/test_a05_service_config_wiring.py` | 仓内文件 | `beb7564` | 2026-12-09 | 读取日 |

## 9. 下一 Step

Step 2：调研复审（独立 agent 只读；核验 E3 行号、T1 原文引用、方案矩阵与 U 登记完整性）。

## 10. Step 2 复审记录

> **复审方式**：独立 agent 只读复审（禁预填通过）。三轮链：Explore agent #1（核心 8 项：bus.py L192-196/L75-77/L262-263、outbox_relay L148-150/L174-178、redis core.py、response_callbacks.py——全部相符，并发现 core.py 实际定义在 L7339-7349）→ Explore agent #2（补齐项：uv.lock redis 8.0.0 相符等）→ general-purpose agent（终判定 + 补核验 A1-A6/B/C 全项）。前两轮仅回传证据片段，第三轮采信前两轮片段并完成剩余核验与终判。

**总判定：PASS-WITH-COMMENTS（0 P1 / 0 P2 / 1 P3）**

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | §7 U-A06-1 未显式拆出「落点」「去抖策略」两个子裁决项（信息在 §4.1-5/§6.3 已完整传达，仅登记粒度） | **已落回**：U-A06-1 行补两子项（2026-12-13） |

**文献验证表（契约 F4 形态）**：

| 引用 | ID | 验证方式 | 状态 |
|---|---|---|---|
| S1 Redis XPENDING 文档 | redis.io/docs/latest/commands/xpending/ | 主会话 WebFetch 解析通道（2026-12-09 读取，全文 528 行存档核对） | ✅ 可解析（复验：agent 无网络通道，仅核标注合规——未发现「未验证标 ✅」） |
| S2 Redis XINFO CONSUMERS 文档 | redis.io/docs/latest/commands/xinfo-consumers/ | 主会话 WebFetch 解析通道（2026-12-09 读取） | ✅ 可解析 |
| S3 redis-py 本地源码 | .venv redis 8.0.0（uv.lock L2625-2626） | 复审 agent 独立重放（core.py L7339-7349 / helpers.py L753-754+L757-758+L854-868 / response_callbacks.py L271-272） | ✅ 可解析 |

**核验清单结论**：A1 helpers.py / A2 contracts.py（Protocol 无 stream_pending）/ A3 config.py 阈值先例 / A4 metrics.py / A5 api_worker.py 心跳不读 pending / A6 test_a05 fake——全 PASS；B grep 重放（`10_000|10000` 与 `xpending|xinfo` 均 services/ 仅 bus.py 一处）——PASS；C1 U 登记——PARTIAL（P3-1 已落回）/ C2 断言克制性——PASS / C3 未实测如实登记——PASS。附加旁证：§4.3「无 pending 阈值先例」经 `threshold|staleness|slow` 全 services/ 重放确认属实。

**结论**：文档可进入 Step 3 DESIGN。复审同时确认 RESEARCH §3.3 的 core.py 行号引用为「引用代码行」口径（L7330-7349 覆盖相邻方法区），内容与行号相符，无需订正。

### 10.1 Step 3 前置自主订正（2026-12-13）

**F-A06-07 事实错误订正（Step 2 复审漏检，P1 级）**：原表述「L262-263 `AsyncRedisBus.stream_pending` 纯委托 `self.bus.stream_pending`」**错误**——L262-263 属 `InMemoryBusAdapter`（L232 起）；`AsyncRedisBus`（L212-229）只有 `publish/subscribe/close`，无 `stream_pending`。

- **证据**：`bus.py` L212 `class AsyncRedisBus` → L220/L223/L228 仅三方法；L232 `class InMemoryBusAdapter` → L262-263 `def stream_pending`。
- **影响评估**：不影响结论（M-A 仍为单点修复），但「单点修复覆盖同步/异步两客户端」的**理由错误** → 订正为「异步路径不消费订单流，无第二实现需修」。
- **Step 2 漏检归因**：复审 agent 第 1 轮把 RESEARCH 表述当作待核事实复制回传（片段 5 原文复述），未独立打开 L212-229 验证类归属；终判 agent 采信该片段。**教训**：复审片段必须包含「被核对象的反向证据」（此处应给出 L212-229 的方法清单）。
