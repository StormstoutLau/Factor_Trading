# DESIGN — A-06：`stream_pending` 精确计数 + 积压阈值告警（Step 3）

> **批次**：A-06（P3；审计整改 A-01..A-23 最后一项）｜**日期**：2026-12-13
> **状态**：**Step 3-4 完成**（D-A06-1..8 决策表 + ADR-0010 三问 + INV×8 + T×10 + R×6 + U/O 收口；Step 4 反方复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 7 P3 全部落回）**：两点维持一点修订，见 §11）；**Step 9 已按本设计实现并过门禁**（4 文件改动 + 10 例新测试；S1 红 **8 failed + 2 passed** → S2 绿 **10 passed**；全量 **1929 passed + 1 skipped**）；可进 Step 10。
> **上游**：[RESEARCH §3-§7](RESEARCH_a_06_stream_pending_count.md)（M-A 推荐 + U-A06-1..5）＋ [§10.1 自主订正](RESEARCH_a_06_stream_pending_count.md)（F-A06-07 类归属订正：`AsyncRedisBus` 无 `stream_pending`）。
> **基线**：`beb7564`（工作树仅 RESEARCH 1 个未跟踪文件 + 本轮新增本文件）；collect **1920** / 全量 **1919 passed + 1 skipped** / mypy **170 files 0** / black **366** / lint **3 kept** / lock exit 0 / coverage **90.35%**。
> **档案位**：T1（Layer-1：`services/` 行为 + `tests/`）。

---

## 1. 设计目标与范围

**目标**：① 消除 `stream_pending` 的 1 万封顶，使读数恒等于真实 PEL 条数；② 把「静默截断」反转为「显式阈值告警」（不静默降级，与 A-08/A-09/A-12 同族）；③ 随批订正 2 处台账失真。

**在范围**：`services/bus.py` 的 `SyncRedisBus.stream_pending`；`services/outbox_relay.py` 的 `ConsumerLoop`（构造参数 + run 告警状态机）；`services/config.py` `LoopSettings` 新增 1 字段；`services/trading_worker.py` 接线；`tests/test_a05_service_config_wiring.py` 的 `_FakeRedis` 扩展 + 新增测试文件。

**不在范围**：`InMemoryBus` / `InMemoryBusAdapter` / `AsyncRedisBus`（无该方法）；`OrderStream` Protocol；心跳负载格式；`run_once` 指标写入方式；新 Counter 指标；迟滞抑制。

## 2. 决策表（每条含被拒绝替代方案 + 拒绝理由 + 代价）

| ID | 决策 | 被拒绝的替代方案 | 拒绝理由 | 代价（接受） |
|---|---|---|---|---|
| **D-A06-1** | 精确计数用 **`XINFO CONSUMERS`**，按 `name` 匹配取 `pending` | **M-B** `XPENDING key group` 汇总 / **M-C** `xpending_range` 分页累加 / **M-D** 维持现状 + 文档声明上限 | M-B：语义是**组级**汇总且仅列「pending > 0」消费者，需二次过滤，语义错位；M-C：高积压时 N 轮、每轮回传至多 1 万条明细（延迟 ×N，游标 `(` 前缀边界易错）；M-D：审计「确认」项不闭环，积压 >1 万时 ops 读数撒谎 | ① 依赖 Redis ≥ 5.0.0 的 `XINFO`（现网客户端 8.0.0，命令自 5.0.0 存在）；② 每次 O(#consumers) 小响应（仓内 1-4 个消费者）；③ 需兜底未知消费者（D-A06-2） |
| **D-A06-2** | 未知 / 未创建消费者 → **返回 0** | 抛错 / 返回 `None` | 抛错：`ConsumerLoop.run` 会吞异常并退避 → **心跳停更 = 假死**；返回 `None`：签名变 `int \| None`，relay 与测试需判空，契约扩散 | 「从未消费」与「PEL 为空」同值——两者语义均为「无待处理消息」，可接受 |
| **D-A06-3** | 仅按 **consumer 名精确匹配**，绝不回退组级总数 | 回退组级 `pending` 总数 | 多消费者（`trading-1`/`trading-2`）时把他人积压计入本消费者 → **误告警 / 掩盖真实积压** | 需遍历 consumers 列表（O(#consumers)，实现 3 行） |
| **D-A06-4** | 阈值告警 = `LoopSettings.consumer_pending_warn_threshold: int = 10_000`（**≤0 关闭**）+ `run()` 内**状态机日志** | 每轮告警 / 新增 Counter 指标 / 不告警 | 每轮告警：poll 0.2s → **5 条/秒日志风暴**；新增 Counter：改动面扩至 metrics + 测试（P3 轻批不划算）；不告警：审计「阈值告警」建议未落地 | ① 新增 1 字段 + 1 构造参数 + ~10 行状态机；② 默认值与旧封顶同值（10 000），语义由「静默截断」反转为「显式告警」；③ 无告警次数计数（登记 O-A06-2） |
| **D-A06-5** | 告警落点 = **`ConsumerLoop.run`**（非 bus 层、非 `run_once`） | ① `SyncRedisBus.stream_pending` 内告警；② `run_once` 内告警 | ① bus 无日志/健康上下文，且 `InMemoryBus` 路径不应打日志 → 层次污染；② 测试大量直调 `run_once` → 日志噪声污染断言 | 告警仅在常驻循环生效；仓内**无** run_once-only 生产使用方（测试除外） |
| **D-A06-6** | 心跳负载格式**不变** `<int ts>:<int pending>` | 升级为 JSON（`{"ts":…,"pending":…}`） | A-12 刚定型「非时间戳头 fail-closed + parse_errors 累计」容错面；改格式需同步改读取方 + 既有测试，破坏面大而收益低 | pending 仍为裸整数（无单位/语义标签，靠文档与指标名表达） |
| **D-A06-7** | `InMemoryBus` / `InMemoryBusAdapter` / `AsyncRedisBus` **零改动** | 为 InMemory 也加告警钩子（对称性） | InMemory 计数本已精确（无缺陷）；`AsyncRedisBus` 无 `stream_pending`（RESEARCH §10.1 订正） | 两条路径日志行为不对称：仅 Redis 常驻路径告警（InMemory 仅测试用） |
| **D-A06-8** | `run_once` 的 `getattr(bus, "stream_pending", …)` 兜底**保留不动** | 统一改为直接调用（与 `run` 一致） | **消歧（Step 4 P3-1）**：「直接调用」仅指 metrics 块内直调——则 test_a05 `_RecordingBus`（metrics=None，L166-174）不破；若无条件直调则必破（该替身无 `stream_pending`，L105-127）。保留兜底二者皆免。注：兜底 lambda 分支当前**无测试走到**（唯一 metrics≠None 的 test_h12 用 InMemoryBusAdapter，test_p054_relay_consumer.py L190-199） | `run_once`（getattr）与 `run`（直接调用）取数方式仍不一致（登记 O-A06-4）；兜底分支无测试覆盖（O-A06-4 附注） |

## 3. ADR-0010 三问

| 问 | 答 |
|---|---|
| **① 放哪层？** | **Layer-1**（`services/` 运行时行为：bus 读数 + consumer 循环告警 + 配置字段）。不新增 Layer-0 文档型能力。 |
| **② 激活条件？** | 无「登记待激活」成分——`stream_pending` 修复**常驻生效**；告警由 `consumer_pending_warn_threshold` 控制：默认 10 000 生效、`≤0` 关闭。触发条件即「pending ≥ 阈值」。 |
| **③ 未激活副作用 = 0？** | 是。阈值 `≤0` 时：零日志、零新增 Redis 调用（读数调用本就存在）；`InMemoryBus` 路径零感知；不 import 新依赖（`redis` 已在 `bus.py` 内延迟 import）；文档层无感知。 |

## 4. 接口与数据流

### 4.1 接口签名（全部向后兼容）

```python
# services/bus.py —— 签名不变，仅方法体替换
class SyncRedisBus:
    def stream_pending(self, consumer: str) -> int: ...

# services/outbox_relay.py —— 新增 1 个关键字参数（默认值 = 现状行为）
class ConsumerLoop:
    def __init__(self, store, bus, *, ..., pending_warn_threshold: int = 10_000) -> None: ...
    def _check_pending_alert(self, pending: int) -> None: ...   # 私有

# services/config.py —— LoopSettings 新增 1 字段
class LoopSettings(BaseModel):
    consumer_pending_warn_threshold: int = 10_000   # ≤0 关闭
```

### 4.2 读数实现（伪码）

```python
def stream_pending(self, consumer: str) -> int:
    consumers = self._client.xinfo_consumers(self._stream, self._group)
    for item in consumers:
        if item.get("name") == consumer:
            return int(item.get("pending", 0))
    return 0
```

- `decode_responses=True`（构造处已有）→ `name` 为 `str`；
- `NOGROUP` 异常语义与现状**一致**（原 `xpending_range` 同样抛），不新增捕获；
- 往返次数恒为 **1**，响应大小与积压无关（消除 F-A06-12 的线性成本）。

### 4.3 告警状态机（`ConsumerLoop.run` 内）

```python
pending = self._bus.stream_pending(self._consumer)
self._bus.set_key(resolved_heartbeat, f"{int(time.time())}:{pending}", heartbeat_ttl)
self._check_pending_alert(pending)
```

```python
def _check_pending_alert(self, pending: int) -> None:
    threshold = self._pending_warn_threshold
    if threshold <= 0:
        return
    if pending >= threshold and not self._pending_high:
        self._pending_high = True
        _log("consumer_pending_high", pending=pending, threshold=threshold)
    elif pending < threshold and self._pending_high:
        self._pending_high = False
        _log("consumer_pending_recovered", pending=pending, threshold=threshold)
```

- `_pending_high: bool = False`（构造时初始化）；单线程 `run` 循环内无并发；
- 一个「超阈 episode」恰好 1 条 `high` +（若恢复）1 条 `recovered`；
- 日志走 `_log`（JSON → stderr，`sort_keys=True`），与 relay 既有事件同形态；
- **异常轮次显式声明（Step 4 P3-2）**：`run_once`/读数/心跳/告警同处 `try` 块（outbox_relay.py L168-182），异常轮次整体跳过 → 持续异常期间告警不触发，瞬时尖峰 episode 可错过；兜底 = `thread_fault` 结构化日志（runtime.py L131-138）+ 心跳停更 → readiness fail-closed（api_worker.py L100-112，A-12 链路）——非静默，与「不静默降级」目标一致。

### 4.4 调用链（不变部分用 ⇒）

```
ConsumerLoop.run
  ⇒ run_once → bus.read → bus.publish → bus.ack → metrics.consumer_pending.set(pending)
  → bus.stream_pending(consumer)          # 精确读数（D-A06-1）
  → bus.set_key(heartbeat, "ts:pending")  # 格式不变（D-A06-6）
  → _check_pending_alert(pending)         # 新增（D-A06-4/5）
```

## 5. 不变式（INV）

| ID | 不变式 | 验证手段 |
|---|---|---|
| **INV-A06-1** | 返回值 ∈ ℤ≥0 且 = 真实 PEL 条数，**无上限** | T-A06-01（12 000）/ T-A06-05 |
| **INV-A06-2** | 未知 / 未创建消费者 → 0 | T-A06-02 |
| **INV-A06-3** | 同状态下与 `InMemoryBus` 语义一致（PEL 条数） | T-A06-05（双实现对拍） |
| **INV-A06-4** | 单次调用 Redis 往返 = 1，响应大小与积压无关 | T-A06-06（fake 调用计数）+ 代码评审 |
| **INV-A06-5** | 默认阈值下 `pending < 10_000` → **零新增日志** | T-A06-07 |
| **INV-A06-6** | 心跳格式保持 `<int>:<int>` | 既有测试（P-054/060b）+ T-A06-08 |
| **INV-A06-7** | 阈值 `≤0` → 永久零日志且不影响读数 | T-A06-10 |
| **INV-A06-8** | 去抖：一个 episode 恰好 1 high + 1 recovered | T-A06-08 / T-A06-09 |

## 6. 测试矩阵（T-A06-01..10）

| ID | 用例 | 预期（绿态） | 红态（改造前） |
|---|---|---|---|
| T-A06-01 | fake `xinfo_consumers` 返回 `pending=12_000` | `stream_pending("c1") == 12_000` | 现状实现返回 10 000（封顶） |
| T-A06-02 | consumers 列表无 `c1` | 返回 `0` | —（新增行为用例，非回归） |
| T-A06-03 | `c1=5_000`、`c2=3` 双消费者 | 各取各值，互不串味 | — |
| T-A06-04 | `pending=0`（消费者在列） | 返回 `0` | — |
| T-A06-05 | `InMemoryBus` 与 `SyncRedisBus` 同状态对拍 | 两实现读数相等 | — |
| T-A06-06 | 计数 fake 的 `xinfo_consumers` 调用次数 | 恰好 1 次/调用 | 现状 1 次 `xpending_range` |
| T-A06-07 | `run` 循环 pending=9_999（阈值 10_000） | stderr 无 `consumer_pending_high` | — |
| T-A06-08 | `run` 循环 pending=10_000 连续 3 轮 | 仅 **1** 条 `consumer_pending_high`；心跳 `ts:10000` | — |
| T-A06-09 | 超阈后降至 9_000 | 1 条 `consumer_pending_recovered` | — |
| T-A06-10 | `pending_warn_threshold=0` | 超阈也零日志，读数仍 12 000 | — |

> 既有测试影响（Step 4 P2-1 订正）：**两个** fake 需扩展——① `tests/test_a05_service_config_wiring.py` L63-65 `_FakeRedis.xpending_range`（T-A05-01 断言不变）；② `tests/test_p060b_bus_protocol.py` L59-61 `_FakeRedis.xpending_range`（L138-139 `stream_pending("c") == 2`，落地后必 AttributeError）。两 fake 均改增 `xinfo_consumers`（R-A06-4 双支持），既有断言不动。
> **Step 10 RULE-5 P3-2 订正（行号陈旧）**：上行号为设计时点（落码前）；落码后实测——test_a05：`xpending_range` :64 / `xinfo_consumers` :68-70 / 注入 :166 / 断言 `==1` :167；test_p060b：`xpending_range` :60 / `xinfo_consumers` :64-66 / 注入 :144 / 断言 `==2` :145（各文件 +6 行导致基线偏移；断言语义不变）。

## 7. 回退点

| 回退点 | 粒度 | 操作 |
|---|---|---|
| R-A06-1 | 读数实现 | `stream_pending` 方法体整体恢复为 `xpending_range(count=10_000)` 两行。备注：RESP3 由客户端自动覆盖（response_callbacks.py L315/L469 双回调），无需处理；部署文档核验时补「pending 读数语义变化（可 >10 000）」提示（Step 4 P3-6/P3-7） |
| R-A06-2 | 告警 | 删除 `_check_pending_alert` 调用一行 → 告警整体失效，读数修复不受影响；**残留死代码**（`_pending_high` 属性、构造参数、config 字段、trading_worker 传参）mypy/black/lint-imports 均不拦——完整回退须连同删字段（Step 4 P3-5） |
| R-A06-3 | 配置面 | `LoopSettings` 字段删除 + `trading_worker` 传参删除 + **`ConsumerLoop` 构造参数删除**（三者同 PR 内联，删除即回到 A-06 前） |
| R-A06-4 | 测试面 | 两个 `_FakeRedis`（test_a05 / test_p060b；设计时点 L63-65 / L59-61，落码后 :64+68-70 / :60+64-66，见 §6 Step 10 P3-2 订正）保留 `xpending_range` 与 `xinfo_consumers` 双支持，回退时无需改测试 |

## 8. 风险与缓解（R）

| ID | 风险 | 缓解 |
|---|---|---|
| **R-A06-1** | 目标 Redis < 5.0.0 无 `XINFO` | 客户端 8.0.0（`uv.lock`）、命令自 5.0.0 存在；Step 6 核验部署文档最低版本；回退点 R-A06-1 兜底 |
| **R-A06-2** | 多消费者时 `xinfo_consumers` 返回全组 | O(#consumers) 可忽略（1-4）；按名精确匹配（D-A06-3） |
| **R-A06-3** | pending 在阈值附近抖动 → high/recovered 反复 | 接受（抖动本身说明逼近阈值）；迟滞抑制登记 O-A06-5 |
| **R-A06-4** | 测试 fake 扩展破坏既有 A-05 用例 | `_FakeRedis` 同时保留两种方法（R-A06-4），既有断言不动 |
| **R-A06-5** | `NOGROUP` 语义变化 | 不变（原实现同样抛）；不新增捕获 |
| **R-A06-6** | 行为面（12k 复现/延迟）无本地 Redis 未实测 | Step 9/10 若具备 Redis（`P054_TEST_REDIS_URL`）补跑并回填 RESEARCH §3.2 |

## 9. U / O 收口

| ID | 来源 | 裁决 / 去向 |
|---|---|---|
| U-A06-1 | RESEARCH §7 | **已裁决** → D-A06-4（形态）+ D-A06-5（落点/去抖）；去抖策略 = 状态机非每轮 |
| U-A06-2 | RESEARCH §7 | **已裁决** → D-A06-2（返 0） |
| U-A06-3 | RESEARCH §7 | **已裁决** → D-A06-3（精确匹配，拒绝组级回退） |
| U-A06-4 | RESEARCH §7 | **已裁决** → D-A06-6（心跳格式不变） |
| U-A06-5 | RESEARCH §7 | **不做** → O-A06-1（登记：pending 进 readiness / 指标标签，超本批） |
| **O-A06-1** | 本设计 | pending 未进 readiness/标签（观测面增强，留后续） |
| **O-A06-2** | 本设计 | 无告警计数器（`p054_consumer_pending_high_total` 若运维需要再加） |
| **O-A06-3** | RESEARCH §3.2 | 行为面 P03-P13 未实测（Step 9/10 有 Redis 时补跑） |
| **O-A06-4** | 本设计 | `run_once`（getattr）与 `run`（直接调用）取数方式不一致 |
| **O-A06-5** | 本设计 | 阈值抖动迟滞未做（R-A06-3） |
| **O-A06-6** | Step 4 P3-4 | 目标③「2 处台账订正」（PROGRESS 总行 + U-VR-1 注记）为文档动作，不进决策表/回退点/测试矩阵；随 Step 9/10 关闭时执行 |

> Step 4 反方三点结论（详见 §11）：B1 消费者消失——**维持**（仓内 0 处 DELCONSUMER；新旧实现该场景读数相等）；B2 异常轮次告警跳过——**修订**（§4.3 显式声明，P3-2 已落）；B3 默认阈值=旧封顶——**维持**（仓内零 dashboard/alert 依赖旧语义；生产 main() 不传 metrics → Gauge 生产入口本就不写，既有事实非本批引入）。

## 10. RESEARCH 对照（F → D 映射）

| RESEARCH | 设计承接 |
|---|---|
| F-A06-01 封顶实现 | D-A06-1（替换原语） |
| F-A06-02 构造/客户端 | 不改构造（D-A06-1 代价②） |
| F-A06-03 指标写点 | D-A06-8（`run_once` 不动） |
| F-A06-04 心跳写点/频率 | D-A06-5（告警落 run）+ D-A06-6（格式不变） |
| F-A06-05 影响面仅观测 | P3 定级依据；INV-A06-5 零日志保证 |
| F-A06-06 InMemory 精确 | D-A06-7（零改动）+ T-A06-05（对拍） |
| F-A06-07（**§10.1 订正**） | D-A06-7：`AsyncRedisBus` 无该方法，无第二实现 |
| F-A06-08 Protocol 无该方法 | 签名不变（§4.1） |
| F-A06-09 唯一 10_000 处 | 单点替换（R-A06-1） |
| F-A06-10 测试 fake | R-A06-4 + T-A06-01 |
| F-A06-11 阈值先例 | D-A06-4（沿用配置+日志模式） |
| F-A06-12 线性成本 | D-A06-1 收益 + INV-A06-4 |

## 11. Step 4 设计复审记录

> **复审方式**：独立 general-purpose agent 只读反方复审（禁预填通过、禁复述原文当证据——吸取 Step 2 教训，要求反向证据）。**总判定：PASS-WITH-COMMENTS（0 P1 / 2 P2 / 7 P3）**。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | 既有测试影响漏项：`tests/test_p060b_bus_protocol.py` L59-61 + L138-139 第二个 `_FakeRedis` 在 D-A06-1 后必 AttributeError；DESIGN §6 注记 / RESEARCH F-A06-10 / R-A06-4 均只覆盖 test_a05 | **已落回**：§6 注记改双 fake + R-A06-4 订正 + RESEARCH F-A06-10 补登（主会话已抽查 L59-61/L138-139 证据属实） |
| P2-2 | INV↔T 引用错位：INV-A06-7 引 T-A06-09（应 T-A06-10）；INV-A06-8 引 T-A06-03/04（应 T-A06-08/09）；T-A06-10 成孤儿 | **已落回**：INV 表引用已改 |
| P3-1 | D-A06-8「直接调用」歧义（metrics 块内直调 vs 无条件直调）+ 兜底分支无测试覆盖 | **已落回**：D-A06-8 消歧 + O-A06-4 附注 |
| P3-2 | 异常轮次 pending/心跳/告警均跳过，瞬时尖峰可错过；有 thread_fault + readiness fail-closed 兜底，非静默 | **已落回**：§4.3 显式声明 |
| P3-3 | F-A06-12「修复同时降本」为 T1 复杂度推断非实测 | **已落回**：RESEARCH F-A06-12 行内标注「分析性推断」 |
| P3-4 | 目标③「2 处台账订正」无决策/回退/矩阵条目 | **已落回**：O-A06-6 登记（文档动作随 Step 9/10 关闭执行） |
| P3-5 | R-A06-2/3 回退后死代码残留，无工具拦截 | **已落回**：R-A06-2/3 补「或同时删字段」 |
| P3-6 | 仓内零 dashboard/alert 依赖旧语义；生产 main() 不传 metrics → Gauge 生产入口本就不写（既有事实）；建议部署文档补读数语义提示 | **已落回**：R-A06-1 备注 + §9 反方三点结论 |
| P3-7 | RESP3 兼容性（response_callbacks.py L315/L469 双回调）设计未提但自动覆盖 | **已落回**：R-A06-1 备注 |

**逐条核验结论**：D-A06-1..8 全部「基于已验证结论」（每条附 agent 亲自打开的文件:行号反向证据，含 test 替身全量清单、`AsyncRedisBus` L212-229 三方法清单、redis-py 回调链 RESP2/RESP3 双协议）。归因扭曲：无 P1/P2 级。矩阵一致性：P2-2 订正后无孤儿。

## 12. Step 5 实施文档记录（待填）
