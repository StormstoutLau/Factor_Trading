# REVIEW：框架级架构与正确性审计（2026-12-04）

> **类型**: 只读架构审计（非十步批次；本文件不产生代码改动）
> **审计对象**: HEAD `916825a`（P-060b 关闭后）
> **审计范围**: 回测内核正确性 / 架构与工程实现 / 数据层与可复现性
> **方法**: 三维并行只读取证 + 主审独立复核；证据分级 E1-E5；复审员 ≠ 取证 agent（RULE-5 精神）
> **结论**: **初版 4 P1 / 9 P2 / 6 P3**；独立复核后 **3 P1 / 9 P2 / 9 P3（21 项）**，A-01..A-03 为阻断项
> **落档**: 本文 + [PROGRESS §1.4.1 立项明细](PROGRESS.md) + [PROGRESS §3.120 执行记录](PROGRESS.md)
> **独立复核（2026-12-04）**: 见 [REVIEW_framework_audit_recheck_2026-12-04](REVIEW_framework_audit_recheck_2026-12-04.md)。初版 A-04 降 P2、A-06/A-13 降 P3；A-10/A-16/A-17 有事实/证据修正；新增 A-20/A-21。**以下保留初版口径，整改以复核文件与 PROGRESS §1.4.1 为准。**

---

## 0. 摘要

| 维度 | 结论 | 关键证据 |
|---|---|---|
| 回测内核 | V2 的偏差治理、费用口径、账目恒等式明显强于同类开源框架；**V3 向量引擎的成交语义会系统性高估收益**，且与其自身能力声明矛盾 | `core/engine_v3_vector.py` L112-121 / L133-135 / L146-151 / L296-299 / L378-391 / L213-220 |
| 服务层 | 功能闭环完整（outbox→stream→consumer→Pub/Sub、WS 快照/增量、鉴权/ticket、安全闸门）；**守护线程容错、配置贯通、只读估值、广播缺口**有实质问题 | `services/outbox_relay.py` L69-77 / L140-154；`services/bus.py` L118-185；`services/ws_hub.py` L75-87 / L124-153 |
| 工程实现 | 分层契约与类型门禁做得好；**打包声明漏掉 live/services/strategies/filter/agents，依赖分层与契约方向相反** | `pyproject.toml` L27-56 / L87-98 / L108-132；`.github/workflows/tests.yml` L34-46 |
| 数据与复现 | manifest/golden/场景库/前视检查器构成完整证据链；**无 PIT 版本轴、无基准、无多重检验校正**是公开边界而非隐藏缺陷 | `core/manifest.py` L6-7 / L119-125；`core/validation.py` L16-27；`core/config.py` L506 |

**一句话判断**：这是一套「研究纪律强、执行语义与生产运维弱」的框架。V2 可以作为可信回测主链；V3 只能作为因子预筛选；服务层在单机自用场景可用，但尚未达到无人值守实盘标准。

---

## 1. 强项（应保留）

1. **偏差声明显式化**：[validation.py](../core/validation.py#L16-L27) 把 `PIT_SUPPORTED=False`、`MULTIPLE_TESTING_SUPPORTED=False`、`BENCHMARK_SUPPORTED=False` 与五条 `KNOWN_LIMITATIONS` 写成能力常量，并在每次 run 的声明中输出；不是藏在 README 里。
2. **前视治理到位**：`next_day_tradable_mode` 默认 `ignored`，[universe_filter_clean.py](../filter/universe_filter_clean.py#L494-L495) 仅在 `oracle` 模式才把 `suspend.shift(-1)` 并入 `buyable`；模式本身写进 manifest（[engine_v2.py](../core/engine_v2.py#L2343)）。
3. **费用口径统一**：V2 的队列路径与次日路径共用 `estimate_buy_cash`（[engine_v2.py](../core/engine_v2.py#L1382)、[L2259-L2261](../core/engine_v2.py#L2259-L2261)），避免「两条执行路径费用分裂」这一高频缺陷。
4. **可复现证据链**：[manifest.py](../core/manifest.py#L6-L7) 的 `input_fingerprint` 刻意不含时间戳/run_id；golden 22 条 + P-059 场景库 18 条 + `core/lookahead.py` 前视检查器 + `core/trace.py` 全周期追溯形成四层证据。
5. **架构契约机械可验**：import-linter 三条契约（`services > live > strategies > core`、core 不得依赖上层、API/WS 不得含交易逻辑）+ mypy 17 目录 + 独立 `arch-check` job。

---

## 2. P1：必须修（初版 A-01..A-04；复核后 A-04 降 P2）

### A-01 V3 向量引擎的成交语义会系统性高估收益

**事实（静态读码，E3）**：

1. **按 `abs(signal)` 选 top_n**：[engine_v3_vector.py](../core/engine_v3_vector.py#L112-L121) 在 `n_stocks > top_n` 时用 `abs_signal` 排序并选最大绝对值，**强负信号也会被等权买入**；而 `n_stocks <= top_n` 分支用 `signal_clean > 0`，两个分支选股口径不一致。
2. **无整手取整**：[L133-L135](../core/engine_v3_vector.py#L133-L135) 目标仓位 = 金额 / 价格，得到连续股数；V2 是整数股 + 0.985 现金缓冲。
3. **成本模型过于简化**：[L146-L151](../core/engine_v3_vector.py#L146-L151) 只有单一 `cost_rate`，无 5 元佣金下限、无印花税单边、无滑点；`new_cash` 无下限校验，可穿负。
4. **同 bar 前视**：[L378-L391](../core/engine_v3_vector.py#L378-L391) 用当日 `signal[i]` 与当日 `close[i]` 同 bar 成交；默认信号又是 `close[i]/close[i-1]-1`（[L296-L299](../core/engine_v3_vector.py#L296-L299)），等价于「用当日涨跌幅决定当日买入」。
5. **掩码可选、缺省全 True**：[L380-L388](../core/engine_v3_vector.py#L380-L388) 缺 `buyable/sellable` 时全放行；而 `unsupported_features` 却声明不支持 `universe_filter`（[L213-L220](../core/engine_v3_vector.py#L213-L220)）——声明与实现矛盾。

**影响**：V3 的结果只能用于因子排序的粗筛；一旦被当作收益/回撤结论使用，会同时高估收益（负信号买入、无成本下限、同 bar）并低估风险（无停牌/涨跌停约束、现金可穿负）。

**建议**：

- 选股按 `direction` 取符号：long 用 `signal > 0`，short 用 `signal < 0`，不再用 `abs` 混选。
- 结果层强制写入 `execution_timing="same_close"`、`cost_model="flat_rate"`、`lot_rounding=False`、`cash_guard=False`、`masks_applied=False`；并在 `validation` 声明中输出。
- 掩码缺失改为拒绝运行（或显式 `allow_missing_masks=True` 才放行），不能静默全 True。
- 若要保留 V3，定位改为「因子预筛选器」，与 V2 的回测结论物理隔离（不同结果 schema / 不同目录）。

### A-02 服务层守护线程遇瞬时故障会静默死亡，主进程无感知

**事实（E3）**：

1. [outbox_relay.py](../services/outbox_relay.py#L69-L77) `RelayLoop.run` 只捕获 `PublisherFailure`；`store.pending_outbox` / `mark_sent` 抛出的 SQLite 异常会直接终止 relay 线程。
2. [outbox_relay.py](../services/outbox_relay.py#L140-L154) `ConsumerLoop.run` 的 `stream_pending` / `set_key` 在 `try` 之外；Redis 抖动即线程退出。docstring 的「异常不退出」只覆盖 `run_once`。
3. [market_gateway.py](../services/market_gateway.py#L85-L89) `serve` 循环无 `try`；`bus.set_key` 心跳写失败即行情线程死亡。
4. [trading_worker.py](../services/trading_worker.py#L79-L80) 心跳是独立线程：relay/consumer 死后心跳仍继续写；`/health/ready` 只读心跳 key（[api_worker.py](../services/api_worker.py#L67-L73)），因此**可能仍报健康**。
5. [trading_worker.py](../services/trading_worker.py#L147-L160) `shutdown` 只 `join(timeout=5)`，不校验线程是否真正退出；`main` 无存活监控。

**影响**：订单事件停止扇出而健康检查仍绿，是实盘最危险的失效模式之一；重启后 `.lock`/pending 还可能叠加。

**建议**：每个守护线程外层 `while not stop: try/except → 退避 + 计数 + 结构化告警`；把 `threads_alive` / `relay_last_unsent` 纳入 readiness；`shutdown` 后校验 join 结果并以非零码退出；增加「relay 线程被 kill 后 readiness 转红」的集成测试。

### A-03 打包声明只含根包与 core，安装后其余子包不可导入

**事实（E3）**：[pyproject.toml](../pyproject.toml#L87-L98) 的 `packages` 只声明 `Factor_Trading_v3_0` 与 `Factor_Trading_v3_0.core`，注释明确 `agents/filter/etc.` 未覆盖；但同一文件又提供 `factor-trading = "cli:main"`（[L55-L56](../pyproject.toml#L55-L56)）。

**影响**：`pip install .` 后 `import live / services / strategies / filter / agents` 失败；CI 绿是因为 pytest/mypy 在仓库根按 cwd 导入（[tests.yml](../.github/workflows/tests.yml#L43-L46)），并未验证安装态。

**建议**：改用 `packages.find` 覆盖全部子包（或显式补全）；新增 CI job：`pip install .` 后在临时目录执行 `factor-trading --help` + `python -c "import live, services, strategies, filter, agents"`。

### A-04 依赖分层与架构契约方向相反

**事实（E3）**：契约要求 `services > live > strategies > core`（[pyproject.toml](../pyproject.toml#L108-L132)），但：

- `fastapi / uvicorn / prometheus-client` 只在 `[services]` extra（[L76-L80](../pyproject.toml#L76-L80)）；
- `redis / celery / sqlalchemy / pymysql / psycopg2-binary / tushare / akshare / lxml / beautifulsoup4 / plotly / seaborn / ta / pytest` 全在必装 `dependencies`（[L27-L53](../pyproject.toml#L27-L53)）。

**影响**：只做回测的用户被迫安装数据库驱动、celery、爬虫与绘图库；想用服务层又必须额外装 extra，依赖方向与架构方向相反。

**建议**：`dependencies` 收敛为 `numpy / pandas / scipy`；拆 `[data]`（tushare/akshare/lxml/bs4）、`[plot]`（matplotlib/seaborn/plotly）、`[services]`（fastapi/uvicorn/prometheus/redis）、`[dev]`（pytest/mypy/black/import-linter）；`pytest` 从运行依赖移除。

---

## 3. P2：应修（初版 A-05..A-13；复核后 A-06/A-13 降 P3）

| ID | 问题 | 证据 | 影响 | 建议 |
|---|---|---|---|---|
| A-05 | 服务层硬编码绕过 `ServiceSettings`：stream `p054:orders`、消费组 `p054-relay` 写死；`assemble` 不传 settings；`autoclaim` 固定 60s | [bus.py](../services/bus.py#L118-L185)；[config.py](../services/config.py#L38-L44)；[trading_worker.py](../services/trading_worker.py#L43-L44)；[outbox_relay.py](../services/outbox_relay.py#L105) | 配置项形同虚设，改 settings 不生效；多环境共用 Redis 易撞键 | Bus/Loop 全参数化并在 `assemble` 注入；加「改 settings 后实际 key 改变」测试 |
| A-06 | `stream_pending` 上限 10 000，积压超限后心跳/指标封顶失真 | [bus.py](../services/bus.py#L181-L185) | 消费者积压被低估，可能误判健康 | 用 `xpending` 汇总或分页累加 + 阈值告警 |
| A-07 | 只读快照 `equity_estimate` 只等于现金，不含持仓市值；`reserved_cash` 恒 0 | [ws_hub.py](../services/ws_hub.py#L124-L153)；[api.py](../services/api.py#L164-L187) | 前端/监控看到的权益严重偏低 | 增 `market_value` 与 `equity = cash + Σ(qty×last)`；价格缺失标 `degraded` |
| A-08 | 订单广播在慢消费者窗口内静默丢事件，与「订单不可丢」契约矛盾 | [ws_hub.py](../services/ws_hub.py#L75-L87) | 客户端可能永久错过订单状态 | 满队列即计 dropped 并下发 gap 标记；或断开让客户端用 `resume_last_seq` 重放（能力已有，[L155-L166](../services/ws_hub.py#L155-L166)） |
| A-09 | `broadcast-pause` 在无 publisher 时是静默空操作（返回 200 但行情照推）；`app.state.paused` 全仓无读取点 | [api.py](../services/api.py#L267-L274)；[ws_routes.py](../services/ws_routes.py#L155-L159) | 运维以为已暂停，实际未生效 | publisher 为空时直接作用于本进程 hub；或返回 503 说明未生效 |
| A-10 | `create_app(settings=None)` 使用公开默认密钥（admin 默认仅 15 位，低于 16 位校验） | [api.py](../services/api.py#L112-L126)；[config.py](../services/config.py#L59-L64) | 误部署即弱鉴权 | 非测试路径 settings 缺失即 fail-fast |
| A-11 | 写者 `.lock` 崩溃后残留，重启直接 `FileExistsError`（P-060b 测试中已实际触发） | [ledger_store.py](../live/ledger_store.py#L179)；[close](../live/ledger_store.py#L484-L494) | 崩溃后无法自动恢复 | 锁文件写 PID+启动时间，stale 检测后告警接管；或改用系统文件锁 |
| A-12 | 心跳读取把非时间戳负载判为「新鲜」，ready 可能恒健康 | [api_worker.py](../services/api_worker.py#L56-L65) | 假健康 | 解析失败按 stale 处理并计数，暴露 `heartbeat_parse_errors` |
| A-13 | 无基准、无多重检验校正 → 绩效结论不可对外 | [config.py](../core/config.py#L506)；[validation.py](../core/validation.py#L16-L27) | 对外发布因子结论缺乏可比性与显著性 | 缺 benchmark/trials 时报告强制「研究内参」水印；把 U-P051b-8 与基准数据链路排期 |

---

## 4. P3：建议（初版 A-14..A-19；复核新增 A-20/A-21 见复核文件）

| ID | 问题 | 证据 | 建议 |
|---|---|---|---|
| A-14 | 死配置：`enable_parallel / max_workers / cache_size_mb` 在 core 内无消费点（仅 `enable_cache` 被 [data.py](../core/data.py#L51) 使用），`batch_backtest` 另有自己的 `max_workers` | [config.py](../core/config.py#L509-L512)；[batch_backtest/engine.py](../batch_backtest/engine.py#L53-L66) | 删除或接线；文档标注「未生效」 |
| A-15 | 指纹碰撞：`_jsonable` 把 callable 统一记为 `"<callable>"`，不同执行价回调得到同一 `input_fingerprint`；不可序列化对象退化 `repr`（含内存地址）反而让指纹不稳定 | [manifest.py](../core/manifest.py#L49-L56)；[L119-L125](../core/manifest.py#L119-L125) | callable 记模块+限定名+源码 hash；未知对象改为显式失败或稳定编码 |
| A-16 | 两套数据栈并存：V2 走 `DataManager`，V3 走 `DataLoaderV3`（仅 close/open），`PklDataProvider` 是第三条路径 | [engine_v2.py](../core/engine_v2.py#L22)；[engine_v3_vector.py](../core/engine_v3_vector.py#L67)；[data_provider.py](../core/data_provider.py#L38-L86) | 以 `DataProvider` 为唯一端口收敛；V3 至少补齐复权/停牌/ST/行业语义 |
| A-17 | CI 门禁缺口：无 `black --check`、无 golden/p059 专项、无覆盖率；安装走 pip 而锁校验走 uv | [tests.yml](../.github/workflows/tests.yml#L34-L59) | 补三条门禁；统一 `uv sync --frozen` 安装路径 |
| A-18 | 产物路径写死 CWD：`live_ledger.db` / `events.jsonl` / `orders.csv` / `safety_state.json` | [trading_worker.py](../services/trading_worker.py#L175-L182)、[L248](../services/trading_worker.py#L248) | 统一从 `ServiceSettings` 取路径；容器部署挂载卷 |
| A-19 | Redis 键前缀固定 `p054`：dev/stage/prod 共用实例时易撞键 | [bus.py](../services/bus.py#L118)、[L147](../services/bus.py#L147)、[L152](../services/bus.py#L152)、[L169](../services/bus.py#L169)；[config.py](../services/config.py#L38-L44) | 前缀带环境 + 部署 ID，由 settings 注入 |

---

## 5. 取证过程（含 subagent 原始产出）

### 5.1 方法与角色

- **取证 agent A（回测内核）**：只读 Explore，审查 `core/engine_v2.py`、`core/engine_v3_vector.py`、`core/execution.py`、`core/tracker.py`、`core/futures_accounting.py`、`core/data*.py`、`filter/limit_rules.py` 等，要求按 P1/P2/P3 输出「问题 + 文件:行号 + 修法」。
- **取证 agent B（架构工程）**：只读 Explore，审查 `pyproject.toml`、`services/*`、`live/*`、`core/config.py`、`core/interfaces.py`、`cli.py`。
- **取证 agent C（数据复现）**：只读 Explore，审查 `core/manifest.py`、`core/validation.py`、`core/data_provider.py`、`core/universe_data.py`、`factor_library/`、`batch_backtest/`、`scripts/`、`tests/`、`.github/workflows/tests.yml`。
- **主审（本文件作者）**：对三个 agent 的每一条证据逐条复核；三个 agent 均**未返回问题结论，而返回了代码证据索引**（见 5.2-5.4），因此所有级别判定由主审独立完成，避免把 agent 的级别标签当作结论。

> **证据分级**：E1 可重放命令 / E2 运行时探针 / E3 静态读码 / E4 盲区扫描 / E5 推测。本文除「已跑门禁」为 E1 外，问题本身均为 **E3**；**未做 E2 运行时复现**，修复前须补探针（尤其 A-01/A-02/A-08/A-11）。

### 5.2 Agent A 原始返回（回测内核，7 条）

| # | Agent 原始说法 | Agent 给的证据 | 主审复核 |
|---|---|---|---|
| A1 | V3 向量引擎用当日收盘价计算目标仓位，未显式应用 T+1 开盘/涨跌停/待执行队列 | `core/engine_v3_vector.py:L78-L153` | **成立（P1）**：复核 L112-121 / L133-135 / L146-151 / L296-299 / L378-391，确认同 bar、无整手、单费率、abs 选股 |
| A2 | V2 待执行订单路径用次日开盘价成交，配合 buyable/sellable、价格有效性与现金检查 | `core/engine_v2.py:L1282-L1433` | **不构成缺陷**：这是 V2 的正确实现，且与 `estimate_buy_cash` 同源（L1382 / L2259-2261） |
| A3 | 执行价格有效性守卫与成本计算决定是否成交、成交价是否入账 | `core/execution.py:L213-L382` | **不构成缺陷**：守卫为 NaN/inf/≤0 不成交，属预期；未发现口径错误 |
| A4 | 持仓跟踪器现金与市值口径 | `core/tracker.py:L291-L379` | **未发现缺陷**：静态读码未见违反恒等式；仍需 E2 探针验证期货/负持仓边界 |
| A5 | 期货逐日结算、缺结算价回退、强平与换月 | `core/futures_accounting.py:L108-L249` | **未发现缺陷**：回退与 proxy 已披露；建议补 `settle` 双缺场景探针 |
| A6 | 涨跌停/ST 规则与复权因子处理 | `filter/limit_rules.py:L132-L177` | **不构成缺陷**：`build_limit_prices` 使用除权参考价，规则表有测试与版本 |
| A7 | V3 明确不支持 pending/universe/risk 等能力 | `core/engine_v3_vector.py:L196-L244` | **成立（P1 的一部分）**：声明不支持 universe_filter，但 L380-388 缺省全 True，声明与实现矛盾 |

### 5.3 Agent B 原始返回（架构工程，8 条）

| # | Agent 原始说法 | Agent 给的证据 | 主审复核 |
|---|---|---|---|
| B1 | 核心依赖过重（tushare/akshare/sqlalchemy/pymysql/psycopg2/redis/celery） | `pyproject.toml:L27-L53` | **成立（P1）**：见 A-04 |
| B2 | `packages` 只声明根包与 core，其他子包未覆盖 | `pyproject.toml:L87-L98` | **成立（P1）**：见 A-03 |
| B3 | `CostConfig` 默认值 | `core/config.py:L183-L210` | **不构成缺陷**：默认值有文档，且 golden 锁定 |
| B4 | `IDataManager` 接口面 | `core/interfaces.py:L27-L148` | **事实索引**：非问题；但暴露「两套数据栈」线索（A-16） |
| B5 | `DataManager` 初始化与 pkl 映射 | `core/data.py:L31-L102` | **事实索引**：非问题 |
| B6 | `ServiceSettings` 默认值较多 | `services/config.py:L12-L45` | **部分成立**：默认密钥问题见 A-10；其余为合理默认 |
| B7 | `SyncRedisBus` 硬编码 stream/group | `services/bus.py:L99-L143` | **成立（P2）**：见 A-05 |
| B8 | `ConsumerLoop` 硬编码 consumer/stream/channel | `services/outbox_relay.py:L80-L154` | **成立（P2）**：见 A-05；另有线程容错问题 A-02 |

### 5.4 Agent C 原始返回（数据与复现，8 条）

| # | Agent 原始说法 | Agent 给的证据 | 主审复核 |
|---|---|---|---|
| C1 | `input_fingerprint` 只覆盖 git/数据/配置，不含时间戳/run_id | `core/manifest.py:L6-L7` | **强项**：设计正确 |
| C2 | `_fingerprint` 构造字段与哈希 | `core/manifest.py:L119-L125` | **成立（P3）**：callable 统一 `<callable>` 会碰撞，见 A-15 |
| C3 | `build_manifest` 记录文件/环境/时间戳/输出 | `core/manifest.py:L128-L174` | **强项**：记录完整 |
| C4 | `PklDataProvider` 只读 pkl 目录，缺因子抛错 | `core/data_provider.py:L38-L86` | **事实索引**：单存储形态，见 A-16 |
| C5 | `adj_factor` 缺日 ffill 并记录补齐天数 | `core/data.py:L300-L318` | **已治理**：非静默（有计数）；不构成新问题 |
| C6 | 辅助数据缺失：停牌/ST 默认 0，行业/市值保持 None | `core/data.py:L339-L407` | **已披露**：P-010 的安全默认值；不构成新问题 |
| C7 | `list_date/delist` 缺失降级 `uncorrected` | `core/universe_data.py:L51-L56` | **部分成立（P2/P3）**：PIT 缺失是已知边界，但降级需在报告中更醒目，见 A-13 |
| C8 | `validation.py` 声明无 PIT、无多重检验、无基准 | `core/validation.py:L15-L27` | **强项**：公开边界；对应 A-13 的整改对象 |

### 5.5 主审独立复核（E1/E3）

以下命令/读码由主审执行，用于确认或否定 agent 证据：

| 复核动作 | 结果 |
|---|---|
| `Read core/engine_v3_vector.py` L60-180 / L190-400 | 确认 `abs(signal)` 选股、无整手、单 `cost_rate`、同 bar close、掩码可选、`unsupported_features` 声明 |
| `Read core/engine_v2.py` L1-30 / L1370-1390 / L2250-2270 | 确认 V2 使用 `DataManager`、两条买入路径共用 `estimate_buy_cash` |
| `Grep shift\(-1\)` 全仓 | 仅 `filter/universe_filter_clean.py:291`（oracle 模式受 L494-495 守卫）与 `core/oos.py:258`（次日收益，属预期）→ 无新增前视缺陷 |
| `Grep next_day_tradable_mode` | 默认 `ignored`；模式写入 manifest（`engine_v2.py:2343` / `2458-2459`） |
| `Grep enable_parallel|max_workers|cache_size_mb` | core 仅 `data.py:51` 使用 `enable_cache`；其余为死配置（A-14） |
| `Read services/api.py` L112-126 / L164-187 / L267-274 | 默认密钥、`app.state.paused` 无读取点、`_snapshot` 权益只算现金 |
| `Read services/ws_hub.py` L67-115 / L119-187 | 慢消费者丢单、`equity_estimate`、`snapshot_and_stream` 已有重放能力 |
| `Read services/bus.py` L99-198 | stream/group 硬编码、`stream_pending` 上限 10 000 |
| `Read services/outbox_relay.py` L69-77 / L140-154 | 线程异常退出路径、心跳在 try 外 |
| `Read services/market_gateway.py` L72-89 | `serve` 循环无 try |
| `Read services/trading_worker.py` L64-83 / L147-160 / L175-182 / L248 | 独立心跳线程、join 不校验、CWD 产物路径 |
| `Read live/ledger_store.py` L157-200 / L484-494 | `.lock` 用 `O_CREAT|O_EXCL`；崩溃残留导致重启失败 |
| `Read services/api_worker.py` L50-73 | 非时间戳心跳判新鲜 |
| `Read pyproject.toml` 全文 | packages 仅两包、依赖分层反向、console script |
| `Read .github/workflows/tests.yml` 全文 | 无 black/golden/覆盖率；pip install 与 uv lock 双路径 |
| `Read core/manifest.py` L33-56 / L119-125 | callable `<callable>`、未知对象 `repr` |
| `Read core/validation.py` 全文 | PIT/多重检验/基准三 false 与五条 limitation |
| `Read core/config.py` L447-560 | 40+ 字段、`benchmark` 占位、死配置、`stops/sizing/risk_overlay` 默认 None |

> **未执行**：性能基准、优化器数值精度、`agents/` 行为、Web UI 交互、真实 Redis/CTP 环境复现。上述领域不在本次审计范围。

---

## 6. 立项清单（A-01..A-19）

> **注意**：下表为**初版级别**；复核修订见 §10 与 [复核文件](REVIEW_framework_audit_recheck_2026-12-04.md)。当前有效立项为 21 项（3 P1 / 9 P2 / 9 P3）。

> **命名空间**：`A-`（Architecture Review）独立于 `P-` 批次号与 `U-Pxxx-y` 批内事项；状态与执行记录在 [PROGRESS §1.4.1](PROGRESS.md)。

| ID | 优先级 | 事项 | 关联发现 | 前置/依赖 | 验收要点（摘要） |
|---|---|---|---|---|---|
| A-01 | **P1** | V3 成交语义修正与结果限制标记 | P1-1 | 无（纯 V3 + 结果层） | 选股按方向；结果写入 5 项限制标记；掩码缺失拒绝运行；新增 V3 语义测试 |
| A-02 | **P1** | 守护线程容错 + 存活监控 + readiness | P1-2 | 无 | relay/consumer/market 三层 try/退避/计数；readiness 含 `threads_alive`；kill 线程后转红测试 |
| A-03 | **P1** | 打包声明补全 + 安装态 CI | P1-3 | 无 | `pip install .` 后 `import live/services/strategies/filter/agents` 成功；临时目录 CLI 可运行 |
| A-04 | **P1** | 依赖分层修正 | P1-4 | 与 A-03 同批可合 | `dependencies` 仅 numpy/pandas/scipy；extras 可独立安装；lock 重生成 |
| A-05 | P2 | 服务配置贯通（bus/loop/settings） | P2-1/P2-2 | A-02 | 改 settings 后 stream/group/channel/autoclaim 实际变化；测试锁定 |
| A-06 | P2 | `stream_pending` 计数上限修正 | P2-2 | A-05 | 积压 >10k 时读数准确；阈值告警 |
| A-07 | P2 | 只读快照权益估值 | P2-3 | 无 | `equity = cash + Σ(qty×last)`；价格缺失 `degraded`；前端显示正确 |
| A-08 | P2 | 订单广播 gap 语义 | P2-4 | 无 | 满队列计 dropped + gap 帧；客户端可用 `resume_last_seq` 重放 |
| A-09 | P2 | broadcast-pause 生效语义 | P2-5 | 无 | 无 publisher 时作用于本进程 hub 或返回 503；测试锁定 |
| A-10 | P2 | 默认密钥 fail-fast | P2-6 | 无 | 非测试路径 `settings=None` 拒绝启动；admin 默认密钥删除 |
| A-11 | P2 | 写者 `.lock` stale 恢复 | P2-7 | 无 | 崩溃残留后重启可接管或明确告警；测试模拟 stale |
| A-12 | P2 | 心跳解析容错 | P2-8 | 无 | 非时间戳负载判 stale + 计数；ready 不误报 |
| A-13 | P2 | 基准 + 多重检验 + 研究水印 | P2-9 | 数据链路/ trial ledger | 无 benchmark/trials 时报告带水印；U-P051b-8 联动 |
| A-14 | P3 | 死配置清理或接线 | P3-1 | 无 | `enable_parallel/max_workers/cache_size_mb` 有消费点或被删除 |
| A-15 | P3 | 指纹稳定化 | P3-2 | 无 | callable 记模块+限定名+源码 hash；未知对象不产生不稳定 repr |
| A-16 | P3 | 数据栈收敛到 `DataProvider` | P3-3 | A-04 | V3 至少补齐复权/停牌/ST/行业；单一端口 |
| A-17 | P3 | CI 门禁补齐 | P3-4 | A-03 | 增加 black/golden/p059/覆盖率；统一 uv 安装 |
| A-18 | P3 | 运行产物路径环境化 | P3-5 | A-05 | 所有路径来自 settings；容器多实例不互覆盖 |
| A-19 | P3 | Redis 前缀环境化 | P3-6 | A-05 | 前缀含环境 + 部署 ID；跨环境不撞键 |

---

## 7. 建议实施路线

1. **阶段一（阻断项，A-01..A-04）**：V3 语义修正与限制标记；守护线程容错 + readiness；打包/依赖分层修正 + 安装态 CI。完成后 V2 仍是可信主链，V3 不再产生误导性收益结论，服务层具备无人值守的最低容错。
2. **阶段二（服务正确性，A-05..A-12）**：配置贯通、权益估值、广播 gap、pause 语义、默认密钥、锁恢复、心跳容错。完成后服务层达到「可长时间运行 + 可诊断」。
3. **阶段三（研究可信度，A-13..A-19）**：基准数据链路 + trial ledger（U-P051b-8/11）、数据 PIT 版本轴、CI 门禁补齐、数据栈收敛。完成后对外报告具备可比性与显著性基础。

---

## 8. 边界与未覆盖

- 本审计为**静态读码 + 既有门禁读数**（E3 + E1），未新增运行时探针；A-01/A-02/A-08/A-11 在修复前须补 E2 复现。
- 未覆盖：性能与内存、优化器数值精度、`agents/` 行为、Web UI 交互、真实 Redis/CTP 环境、数据供应商合约。
- 行号均绑定 `916825a`；后续提交可能漂移，修复时以符号名 + 测试锁定为准。

---

## 9. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-04 | 初版：三维取证 + 主审复核；4 P1 / 9 P2 / 6 P3；立项 A-01..A-19 |
| 2026-12-04 | 独立复核：维持 13 / 降级 3 / 修正 3 / 新增 2；修订后 **3 P1 / 9 P2 / 9 P3（21 项）**，详见 [复核文件](REVIEW_framework_audit_recheck_2026-12-04.md) |

---

## 10. 独立复核修订摘要（2026-12-04）

> 完整逐条复核见 [REVIEW_framework_audit_recheck_2026-12-04](REVIEW_framework_audit_recheck_2026-12-04.md)。本节仅列变更，避免读者误用初版级别。

| ID | 初版 | 复核后 | 变更 |
|---|---|---|---|
| A-01 | P1 | **P1** | 维持；补充「结果层无免责声明」「G4/G5 只覆盖非 abs 分支」；修 abs 不触发 golden 重录 |
| A-02 | P1 | **P1** | 维持 |
| A-03 | P1 | **P1** | 维持；强化「console script `cli:main` 也未打包」 |
| A-04 | P1 | **P2** | 降级：死依赖/发布卫生，非运行时正确性 |
| A-05 | P2 | P2 | 维持 |
| A-06 | P2 | **P3** | 降级：仅监控读数 |
| A-07 | P2 | P2 | 维持；现金重建本身正确，持仓问题拆 A-20 |
| A-08 | P2 | P2 | 维持 |
| A-09 | P2 | P2 | 维持 |
| A-10 | P2 | P2 | 维持；修正「15 位」为 **17 位公开常量** |
| A-11 | P2 | P2 | 维持 |
| A-12 | P2 | P2 | 维持 |
| A-13 | P2 | **P3** | 降级：已披露能力边界，非隐藏缺陷 |
| A-14 | P3 | P3 | 维持 |
| A-15 | P3 | P3 | 维持；扩展「dirty 未入指纹」 |
| A-16 | P3 | P3 | 维持；修正「三条路径」为 **两套栈**（V2 已走 `PklDataProvider`） |
| A-17 | P3 | P3 | 维持；修正「golden/p059 缺失」为「由全量 pytest 覆盖；缺 black/覆盖率」 |
| A-18 | P3 | P3 | 维持 |
| A-19 | P3 | P3 | 维持；补 `p054:ticket:` 前缀 |
| A-20 | — | **P2** | 新增：WS/API 快照持仓忽略 `corporate_action` |
| A-21 | — | **P3** | 新增：manifest 环境缺 `scipy/sklearn/cvxpy` |

**修订后计数**：**3 P1 / 9 P2 / 9 P3 = 21 项**。

**终审（2026-12-04）**：确认 20 项、修正 A-01「覆盖」措辞、新增 **A-22**（指纹含绝对路径，P3）与 **A-23**（卖出无持仓校验，P2）→ **3 P1 / 10 P2 / 10 P3 = 23 项**，见 [终审文件](REVIEW_framework_audit_final_2026-12-04.md)。
