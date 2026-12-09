# RESEARCH — A-14 + A-18 + A-19：死配置清理 / 运行产物路径环境化 / Redis 键前缀环境化（Step 1）

> **批次**：A-14 + A-18 + A-19（P3×3 合批；终审整改顺序的「P3 配置组」）
> **日期**：2026-12-08
> **状态**：**Step 1-2 完成**（E3 21 条 C-* + 调用链 4 条 + E2 探针 **19/19 OK**〔复审落回后重放，exit 0〕+ T1×7 / T2×1；Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1/2 P2/3 P3 全落回，F4 文献验证表 8/8 已验证，见 §10）；未写任何业务代码、未提交；可进 Step 3。
> **上游**：[REVIEW §4 A-14/A-18/A-19](REVIEW_framework_audit_2026-12-04.md#L108-L117)（初版）、[复核 L171-L172](REVIEW_framework_audit_recheck_2026-12-04.md#L171-L172)（A-14 维持 P3）、[复核 L101/L212](REVIEW_framework_audit_recheck_2026-12-04.md#L101)（A-19 补 `p054:ticket:`）、[复核 §4 L279-L280](REVIEW_framework_audit_recheck_2026-12-04.md#L279-L280)（A-18/A-19 维持 P3）、[终审 §6 立项清单](REVIEW_framework_audit_2026-12-04.md#L199-L225)（P3-1/P3-5/P3-6，A-18/A-19 依赖 A-05）；PROGRESS §1.4.1 L272/L276/L277（立项前 pending）。
> **下游**：[DESIGN](DESIGN_a_14_a_18_a_19_config_and_namespace.md)（Step 3-4 完成）→ [IMPL](IMPL_a_14_a_18_a_19_config_and_namespace.md)（Step 5-6 完成）→ [CHECKLIST](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md)（**批次关闭**：feat `915d605` + CI run `48238543556` 五 job 全绿，验收定稿 86/86）。
> **基线**：`c8fdfbd`（A-10+A-11 关闭提交，工作树干净）；collect **1874**；全量 **1873 passed + 1 skipped**（上批 CI run `48065133577` 五 job 全绿）；mypy **169 files 0**；black **362**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0。
> **档案位**：T1（配置真值面 + 运行时产物/键命名面；零并发/事务语义变更）。

---

## 0. 结论（先行）

1. **三缺陷均 E3 确认、E2 复现**（§2/§3；探针 `%TEMP%\a14_a18_a19_probe\probe.py`，**19/19 OK**，其中 P-A14-3 初判据过宽已修正，见 §3.1 注）：
   - **A-14**：`enable_parallel` / `max_workers` / `cache_size_mb` 仅存在于 [config.py L508-L512](../core/config.py#L508-L512) 与冻结模块 [config_v2.py L216-L220](../core/config_v2.py#L216-L220)；`core/` 内属性消费点 **AST 扫描 = 0**。唯一接线的性能开关是 `enable_cache`（[data.py L51](../core/data.py#L51)），`cache_size_mb` 连 `DataManager` 的缓存实现都未读取。`batch_backtest/engine.py` 的 `max_workers` 是独立参数，与 `BacktestConfig` 无关。
   - **A-18**：`trading_worker.main` 中仅 sqlite 已由 settings 提供（[L240](../services/trading_worker.py#L240)，A-05 已接线），`events.jsonl`（[L241](../services/trading_worker.py#L241)）、`orders.csv`（[L243](../services/trading_worker.py#L243)）、`safety_state.json`（[L333](../services/trading_worker.py#L333)）全部相对 **进程 CWD**；`LoopSettings` 无对应三字段，`P054_EVENT_LOG_PATH` / `P054_SAFETY_STATE_PATH` 全仓**无任何读取方**；现行 `P054_ORDER_CSV` 仅被 adapter 裸读、不经 settings（对 `from_env()` 零效果，探针 P-A18-5）。
   - **A-19**：`LoopSettings` 已有 stream/channel 字段，但默认值仍为固定 `p054:*`；**无环境/部署 ID 字段**（探针 P-A19-2）；票前缀 `p054:ticket:` 是 `RedisTicketStore` 构造默认值、`api_worker` 未注入 settings（[auth.py L100](../services/auth.py#L100)、[api_worker.py L161](../services/api_worker.py#L161)）；三类心跳键（trading / consumer / market）仍是函数默认字面量；逐字段 env 覆盖会产生**混合命名空间**（P-A19-8：`P054_ORDERS_STREAM_KEY=stage:orders` 后 channel 仍为 `p054:orders:events`）。
2. **A-14 的事实边界**：对三字段的代码引用仅 3 处——`core/config.py` 定义、`core/config_v2.py` 定义（冻结，[模块头 L12-L17](../core/config_v2.py#L12-L17) 声明零生产引用）、[tests/_scenarios_builder.py L119](../tests/_scenarios_builder.py#L119) 显式 `enable_parallel=False`（纯 dataclass 赋值、无行为）；批量引擎自身 `max_workers` 参数面（[engine.py L53-L66](../batch_backtest/engine.py#L53-L66) + [test_batch_backtest.py L62](../tests/test_batch_backtest.py#L62)）与 `BacktestConfig` 无关。`core/` 无 `ThreadPoolExecutor`/`ProcessPoolExecutor`；`agents/multi_strategy_engine.py` 的 `multiprocessing` 是独立子系统（[L9](../agents/multi_strategy_engine.py#L9)、[L20](../agents/multi_strategy_engine.py#L20)），不消费该配置。
3. **A-18 的暴露面精确定位**：只有 `trading_worker.main` 一个装配点（`EventLog` / `TerminalChannelAdapter` / `SafetyStateStore` 均由 [L228-L254](../services/trading_worker.py#L228-L254) 与 [L323-L338](../services/trading_worker.py#L323-L338) 构造）；`api_worker` 只读 sqlite 且已用 `settings.sqlite_path`（[L159](../services/api_worker.py#L159)）。测试全部显式传 `tmp_path`，零生产断言依赖字面路径 → 改造面收敛于 1 个文件 + settings 字段。审计原文锚点 `L175-L182`/`L248` 在 HEAD `c8fdfbd` 已漂移为 **L239-L243 / L333**（A-05/A-10 批次插入行所致），本文件以实测为准。
4. **A-19 的约束面**：既有测试**锁定**「无 settings/env 时默认 `p054:*`」——[test_a05_service_config_wiring.py L250-L253](../tests/test_a05_service_config_wiring.py#L250-L253)（market 默认）、[L256-L266](../tests/test_a05_service_config_wiring.py#L256-L266)（assemble 默认）、[L269-L275](../tests/test_a05_service_config_wiring.py#L269-L275)（`LoopSettings.from_env()` 默认）。无论采用何种方案，**默认命名空间必须逐字保持 `p054`**，否则本批将被迫修改 A-05 回归锁（扩大改动面）。
5. **外部依据（T1/T2，§4）**：Redis 官方明文「Redis 不提供命名空间，必须自行避免键冲突，社区约定用冒号分段」（R3）；`SELECT` 只适合「同一应用内分隔键」，不适合多应用隔离且 Cluster 仅支持 DB 0（R2）；12-Factor 要求按 deploy（staging/production/dev）变化的配置放环境变量（R1）；Docker 容器默认写入 per-container writable layer，持久化须用卷（R4/R5）；Python 相对路径按 `os.getcwd()` 解析（R6）；dataclass 字段只生成 `__init__` 赋值，无隐式行为（R7）。
6. **推荐路线（§5，Step 3 裁决）**：
   - A-14 → **M-A14-B「删除」**：从 `core/config.py` 删除三字段（保留 `enable_cache`），同步 `tests/_scenarios_builder.py` L119 一行；`config_v2.py` 因冻结纪律**本批不动**，登记 O-1 随后续「配置层统一」立项处理。否决 M-A14-A（接线并行/缓存上限：新增运行时行为 + 无既有接口，P3 不成比例）与 M-A14-C（仅文档标注：审计验收判据「有消费点或被删除」未真正满足）。
   - A-18 → **M-A18-A「三个独立 Path 字段」**：`LoopSettings` 增 `event_log_path` / `orders_csv_path` / `safety_state_path`（默认值与现字面量逐字相同），`trading_worker.main` 三处改用 settings；保留 `P054_ORDER_CSV` 兼容别名（旧 env 继续生效）。否决 M-A18-B（单一 `runtime_dir` 派生：隐式规则多、与既有 `sqlite_path` 双真值源冲突）与 M-A18-C（仅文档）。
   - A-19 → **M-A19-A「单一 namespace 字段 + 派生」**：`LoopSettings` 增 `namespace: str = "p054"`；`namespace != "p054"` 时把「仍等于 legacy 默认值」的键字段改写为 `<namespace>:...`（显式覆盖值不动），并新增 ticket/heartbeat 键属性；所有构造点（ticket store、Heartbeat、ConsumerLoop、MarketGateway、api_worker 心跳读取）改为经 settings/property 取值。默认 `namespace="p054"` 时输出逐字不变（A-05 回归锁零改动）。否决 M-A19-B（逐字段全量注入：~20 个构造点易漏，仍无环境/部署单一真值源）与 M-A19-C（仅文档：不满足验收判据）。
7. **合批理由**：三者同属「配置真值面」且共享 `services/config.py` / `core/config.py` 两个文件；A-18/A-19 均依赖已完成的 A-05 settings 分层，一次 E2 探针即可覆盖「死配置 / 路径 / 键命名」三态；改动零并发/事务语义，风险等级一致（P3）。
8. **门禁影响可预估**：新增 1 个测试文件（约 **13-15 例**）；collect **1874 → 1888±2**；全量同幅；mypy 仍 **169 files 0**（`services/`、`core/` 在 CI 目标串）；black **362 → 363**；lint-imports / `uv lock` 不变；**零新增依赖**（仅 stdlib `pathlib`/`os`）。

---

## 1. 背景与范围

- **来源**：[初版审计 §4](REVIEW_framework_audit_2026-12-04.md#L108-L117)（A-14 死配置 / A-18 产物路径写死 CWD / A-19 键前缀固定 `p054`）；[复核 §4 L279-L280](REVIEW_framework_audit_recheck_2026-12-04.md#L279-L280)（A-18/A-19 维持 P3；`p054:ticket:` 补充见复核 [L101/L212](REVIEW_framework_audit_recheck_2026-12-04.md#L101)）；[终审 §6 L220-L225](REVIEW_framework_audit_2026-12-04.md#L220-L225)（整改目标：A-14「有消费点或删除」；A-18「所有路径来自 settings；容器多实例不互覆盖」；A-19「前缀含环境 + 部署 ID；跨环境不撞键」）。
- **A-14 范围**：`core/config.py` 的 `BacktestConfig` 性能字段真值；不改 `enable_cache` 现有语义、不改 `DataManager` 缓存实现、不新增并行执行能力。
- **A-18 范围**：`services/trading_worker.main` 的运行产物路径来源；不改 `EventLog`/`TerminalChannelAdapter`/`SafetyStateStore` 内部实现、不改 `sqlite_path` 既有字段、不做目录自动清理/轮转。
- **A-19 范围**：Redis 键/channel/group/ticket 前缀的命名空间来源；不改 bus 协议（XADD/XREADGROUP/PubSub）、不改 TTL/心跳语义、不改 `P054_WORKERS=1` 约束、不做 Redis Cluster 迁移。
- **非目标**：不引入 `filelock`/`pydantic-settings` 等第三方依赖；不改 `core/config_v2.py`（冻结，P-002）；不改 `batch_backtest` 的 `max_workers`；不改 `scripts/p055_bench_e2e.py` 的显式临时路径；不覆盖 Web UI / 真实 CTP。
- **证据级别标注**：缺陷事实 = **E3 静态读码**（行号绑定 `c8fdfbd`）+ 本批 **E2 探针**（§3）；外部事实 R1-R7 = **T1 官方一手**、R8 = **T2 官方博客**（§4，2026-12-08 实抓）。

---

## 2. 代码事实（E3，行号基于 HEAD `c8fdfbd`）

### 2.1 A-14 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A14-01** | `BacktestConfig` 性能段（dataclass）定义 `enable_parallel: bool = True` / `max_workers: int = 4` / `enable_cache: bool = True` / `cache_size_mb: int = 1000`，注释「性能优化配置」 | [config.py L508-L512](../core/config.py#L508-L512) |
| **C-A14-02** | `core/` 内唯一消费点：`DataManager.__init__` 读 `config.enable_cache` 赋给 `_cache_enabled`；`cache_size_mb` 未被 `DataManager` 读取（缓存是普通 dict，无容量逻辑） | [data.py L49-L51](../core/data.py#L49-L51)、探针 P-A14-4（§3） |
| **C-A14-03** | 对三字段的代码引用面：`config.py` 定义、`config_v2.py` 定义、`tests/_scenarios_builder.py L119`（`enable_parallel=False` 纯赋值）共 **3 处**；另 `batch_backtest/engine.py L53-L66` 为批量引擎自身参数、`tests/test_batch_backtest.py L62` 断言该参数默认值——均**非** `BacktestConfig` 字段面 | `Grep`（2026-12-08，限 `*.py`）；[engine.py L53-L66](../batch_backtest/engine.py#L53-L66)、[test_batch_backtest.py L62](../tests/test_batch_backtest.py#L62) |
| **C-A14-04** | `core/config_v2.py` 为 **FROZEN**（TD-2，P-002）：「生产代码零引用，仅 `tests/test_config_v2.py` 使用；冻结期间不新增功能，不接入生产路径」；同名字段位于 L217-L220 | [config_v2.py L12-L17](../core/config_v2.py#L12-L17)、[L216-L220](../core/config_v2.py#L216-L220) |
| **C-A14-05** | `core/` 无 `ThreadPoolExecutor` / `ProcessPoolExecutor`；并行执行仅存在于 `agents/multi_strategy_engine.py`（`multiprocessing`，自管池），不读 `BacktestConfig` | `Grep "ThreadPoolExecutor\|ProcessPoolExecutor\|multiprocessing"`；[multi_strategy_engine.py L9](../agents/multi_strategy_engine.py#L9)、[L20](../agents/multi_strategy_engine.py#L20) |
| **C-A14-06** | E2 实证：`BacktestConfig(enable_parallel=False, max_workers=1, cache_size_mb=0)` 构造成功、字段原样回读（dataclass 仅赋值，无校验/副作用）；`core/` AST 属性访问三字段 = **0** | 探针 P-A14-1 / P-A14-2（§3） |

### 2.2 A-18 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A18-01** | `LoopSettings` 现有唯一路径字段 `sqlite_path: Path = Path("live_ledger.db")`，相对默认；`from_env` 支持 `P054_SQLITE_PATH` | [config.py L21-L22](../services/config.py#L21-L22)、[L47-L59](../services/config.py#L47-L59) |
| **C-A18-02** | `trading_worker.main`：`SqliteLedgerStore(str(settings.sqlite_path))`（已接线）→ `EventLog(log_path="events.jsonl")`（字面量）→ `TerminalChannelAdapter(os.environ.get("P054_ORDER_CSV", "orders.csv"), ...)`（裸 env + 字面量 fallback） | [trading_worker.py L239-L246](../services/trading_worker.py#L239-L246) |
| **C-A18-03** | `_build_gate` 内 `SafetyStateStore(Path("safety_state.json"))`（字面量）；`_build_gate` 不接收 settings | [trading_worker.py L323-L338](../services/trading_worker.py#L323-L338) |
| **C-A18-04** | `EventLog` 自身默认 `log_path="data/events.jsonl"`（与 trading_worker 传入的 `"events.jsonl"` 不一致，属既有双口径；本批不改默认值） | [event_log.py L112-L118](../core/event_log.py#L112-L118)；[engine_plugins.py L53](../core/engine_plugins.py#L53)、[L434](../core/engine_plugins.py#L434) |
| **C-A18-05** | `TerminalChannelAdapter.__init__` 接受 `path: str \| Path`，构造时仅 `mkdir(parents=True)`，路径原样保存——路径解析完全取决于调用方传入值与 CWD | [terminal.py L43-L48](../live/adapters/terminal.py#L43-L48) |
| **C-A18-06** | `SafetyStateStore.__init__` 接受 `Path`，`save` 用同目录临时文件 + `os.replace` 原子写——相对路径解析同样取决于 CWD | [safety_store.py L12-L27](../live/safety_store.py#L12-L27) |
| **C-A18-07** | 测试面：`events.jsonl`/`orders.csv`/`safety_state.json` 的测试均显式传 `tmp_path`（如 [test_p053_end_to_end.py L41](../tests/test_p053_end_to_end.py#L41)、[L126-L127](../tests/test_p053_end_to_end.py#L126-L127)）；无生产测试断言依赖 CWD 字面路径 | `Grep` 全 tests（2026-12-08） |
| **C-A18-08** | E2 实证：`LoopSettings().sqlite_path` 非绝对；`SafetyStateStore(Path("safety_state.json")).save(...)` 落在探针 CWD；`EventLog("events.jsonl")` / `TerminalChannelAdapter("orders.csv")` 路径非绝对；设置 `P054_EVENT_LOG_PATH`/`P054_SAFETY_STATE_PATH`/`P054_ORDER_CSV`（现行 env）后 `LoopSettings.from_env()` 无对应字段（零效果） | 探针 P-A18-1..6（§3） |

### 2.3 A-19 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A19-01** | `LoopSettings` 键字段：`threads_snapshot_key="p054:threads:trading"`、`orders_stream_key="p054:orders"`、`orders_channel="p054:orders:events"`、`market_channel="p054:market"`、`admin_channel="p054:admin"`、`consumer_group="p054-relay"`、`consumer_name="trading-1"`；无 `namespace` / `env` / `deployment_id` 字段 | [config.py L27-L41](../services/config.py#L27-L41)；探针 P-A19-1/P-A19-2 |
| **C-A19-02** | 票前缀：`RedisTicketStore.__init__(..., prefix: str = "p054:ticket:")`；`api_worker.main` 构造时**不传 prefix** | [auth.py L97-L109](../services/auth.py#L97-L109)、[api_worker.py L161](../services/api_worker.py#L161) |
| **C-A19-03** | 心跳键三处字面量：trading `beat_once(key="p054:trading:heartbeat")`；consumer `run(heartbeat_key="p054:consumer:heartbeat")`；market `serve(heartbeat_key="p054:market:heartbeat")`；`api_worker.build_heartbeat_reader` 读取 trading/consumer 为字面量、snapshot 走 settings（L119） | [trading_worker.py L360](../services/trading_worker.py#L360)、[outbox_relay.py L157](../services/outbox_relay.py#L157)、[market_gateway.py L83](../services/market_gateway.py#L83)、[api_worker.py L114-L120](../services/api_worker.py#L114-L120) |
| **C-A19-04** | 其余字面量面：`Heartbeat.snapshot_key` 默认（trading_worker L350；main 已传 settings L279）、`ConsumerLoop` channel/stream 默认（outbox_relay L104/L106；assemble 已传 settings L74-L83）、`MarketGateway.channel` 默认与 `P054_MARKET_CHANNEL` 裸读（market_gateway L58/L123）、`SyncRedisBus.stream_key/group` 默认（bus L106）、`InMemoryBusAdapter.stream` 默认（bus L235）、`ws_routes` 三 channel fallback（L133-L135）、`api.py` admin fallback（L365） | 各文件锚点见左；`Grep "p054:" *.py`（2026-12-08） |
| **C-A19-05** | 兼容性硬约束：A-05 回归锁断言「无 settings/env 时默认 `p054:*`」——market 默认、assemble 默认、`from_env()` 默认三组 | [test_a05_service_config_wiring.py L250-L253](../tests/test_a05_service_config_wiring.py#L250-L253)、[L256-L266](../tests/test_a05_service_config_wiring.py#L256-L266)、[L269-L275](../tests/test_a05_service_config_wiring.py#L269-L275) |
| **C-A19-06** | `from_env` 只遍历 `cls.model_fields` 映射 `P054_<FIELD_UPPER>`；逐字段覆盖可行但无统一前缀真值源 → 混合命名空间（P-A19-8 实证：stream 改了、channel 未改） | [config.py L47-L59](../services/config.py#L47-L59)；探针 P-A19-8 |
| **C-A19-07** | 审计补充点 `p054:ticket:` 已在复核中登记，代码事实与复核一致（默认前缀，无 settings 注入） | 复核 L101/L212；C-A19-02 |

### 2.4 调用/生产/消费链

| 环节 | 事实 | 证据 |
|---|---|---|
| A-14 生产 | `BacktestConfig` 由 CLI/测试构造；性能三字段无读取方；`enable_cache` 由 `DataManager` 读取 | C-A14-02/C-A14-03 |
| A-18 生产 | 唯一装配点 `trading_worker.main`；`api_worker` 只读 sqlite（已 settings 化） | C-A18-02/C-A18-03、[api_worker.py L159](../services/api_worker.py#L159) |
| A-19 生产 | settings 构造点：`api_worker.main`（`ServiceSettings.from_env` L158）、`trading_worker.main`（`LoopSettings.from_env` L239）、`market_gateway._build_from_env(settings=...)`（L106-L126）；字面量构造点见 C-A19-02/03/04 | 左列锚点 |
| 消费方 | A-19 键被 `api_worker.build_heartbeat_reader`（读）、`Heartbeat`（写）、`ConsumerLoop`（写心跳 + 读 stream）、`MarketGateway`（发 channel）、`ws_routes`（订阅）；任一漏改即键空间分裂 | C-A19-03/C-A19-04 |

---

## 3. E2 探针（仓库外，只读）

- **位置**：`%TEMP%\a14_a18_a19_probe\probe.py`；运行 CWD = `%TEMP%\a14_a18_a19_probe\run`（空目录）；`PYTHONPATH=f:\Coding\Factor_Trading_v3.0`；`MPLBACKEND=Agg`；venv Python 3.12.11。
- **结果**：**19/19 OK / exit 0**（历史：首轮 18/19 → P-A14-3 判据过宽修正〔§3.1〕→ Step 2 复审 P2-1 指出「修正未回写脚本、读数不可机械重放」→ 已回写脚本并重放 **19/19 OK / exit 0**，2026-12-09）。
- **产物**：探针目录仅 `safety_state.json`（A-18 实证产物），仓内零残留。

| ID | 断言 | 实测 |
|---|---|---|
| P-A14-1 | 三字段可构造并原样回读（无校验/副作用） | OK：`False/1/0` 回读一致 |
| P-A14-2 | `core/` AST 属性访问三字段 = 0 | OK：`consumers=[]` |
| P-A14-3 | `config_v2` 生产引用（**import 级**） = 0 | **OK（判据修正）**：substring 扫描命中 `config_v2.py` 自身 + `portfolio.py L1196` 注释「与 CLI / config_v2 词表对齐」；import 级 `Grep "from core\.config_v2\|import config_v2"` 仅命中 `tests/test_config_v2.py` → 生产 import = 0 |
| P-A14-4 | 对照：`enable_cache` 被 `DataManager` 读取、`cache_size_mb` 不被读取 | OK：`config.enable_cache` in source；`cache_size_mb` 不在 |
| P-A18-1 | `LoopSettings().sqlite_path` 为相对路径 | OK：`live_ledger.db` |
| P-A18-2 | `SafetyStateStore(Path("safety_state.json")).save` 落 CWD | OK：探针 CWD 出现文件 |
| P-A18-3 | `EventLog("events.jsonl")` 路径非绝对 | OK |
| P-A18-4 | `TerminalChannelAdapter("orders.csv")` 路径非绝对 | OK |
| P-A18-5 | 设置 4 个 env（`P054_SQLITE_PATH`/`P054_EVENT_LOG_PATH`/`P054_SAFETY_STATE_PATH`/`P054_ORDER_CSV`）后：仅 sqlite 生效 | OK：`s2.sqlite_path == custom/ledger.db`；`event_log_path`/`safety_state_path`/`orders_csv` 均不在 `model_fields` |
| P-A18-6 | 同 CWD 两实例解析出相同产物名（碰撞面） | OK：均为 `live_ledger.db` |
| P-A19-1 | 六个命名空间字段默认以 `p054` 开头 | OK |
| P-A19-2 | `LoopSettings` 无 `deploy*`/`*_env`/`env` 字段 | OK（21 字段清单见输出） |
| P-A19-3 | 票键 = `p054:ticket:<token>` | OK |
| P-A19-4 | trading 心跳默认字面量 | OK |
| P-A19-5 | consumer 心跳默认字面量 | OK |
| P-A19-6 | market 心跳默认字面量 | OK |
| P-A19-7 | `api_worker` 构造 ticket store 未注入 prefix | OK：源码逐字匹配 |
| P-A19-8 | 单字段覆盖导致混合命名空间 | OK：`stream=stage:orders` 而 `channel=p054:orders:events` |
| P-A19-9 | `ws_routes` fallback 字面量仍存在 | OK |

### 3.1 探针判据修正记录

- **P-A14-3 首轮 FAIL**：判据为「非 tests 的 `*.py` 文本含 `config_v2` = 0」，命中 `core/portfolio.py L1196`。实读该行为注释「`mean_variance` 与 CLI / config_v2 词表对齐（P-025 D6）」，非 import、非消费。该 FAIL 属判据设计问题，不是缺陷事实变化；原始结果如实保留于本节。
- **Step 2 复审 P2-1（2026-12-09）**：复审员实抓 probe.py 磁盘版，指出「判据修正仅落在文档、未回写脚本 → `19/19` 读数无法从声明工件机械重放」（当时脚本仍为 substring 判据，复跑必 18/19）。**落回**：脚本 P-A14-3 已改为 import 级正则判据（`from core.config_v2 import` / `import core.config_v2` / `from core import *config_v2`），重放 **19/19 OK / exit 0**（E1）；复审员独立 grep 复核确认生产 import = 0（仅 `tests/test_config_v2.py` 9 处 import）。

---

## 4. 外部取证（T1/T2，2026-12-08 实抓）

| ID | 来源 | Layer | 读取日 / 发布信息 | 关键原文（摘录） | 支撑结论 |
|---|---|---|---|---|---|
| **R1** | [The Twelve-Factor App — III. Config](https://12factor.net/config) | **T1** 官方规范 | 读取 2026-12-08；页面标注 Last updated 2017 | “An app’s config is everything that is likely to vary between deploys (staging, production, developer environments, etc).” / “The twelve-factor app stores config in environment variables” | A-18/A-19：环境/部署差异必须环境变量化（D-A18/D-A19 依据） |
| **R2** | [Redis docs — SELECT](https://redis.io/docs/latest/commands/select/) | **T1** 官方文档 | 读取 2026-12-08；Redis Open Source ≥1.0.0 | “Selectable Redis databases are a form of namespacing … Use Redis databases to separate keys within the same application when needed. Don’t use them to run multiple unrelated applications in a single Redis instance.” / “When using Redis Cluster, the SELECT command cannot be used, since Redis Cluster only supports database zero.” | A-19：不能靠 DB index 做跨环境隔离；前缀是真值源 |
| **R3** | [Redis docs — Keys and values](https://redis.io/docs/latest/develop/using-commands/keyspace/) | **T1** 官方文档 | 读取 2026-12-08 | “Redis doesn't support namespaces or other categories for keys, so you must take care to avoid name collisions. However, there is a convention for using the colon ‘:’ character to split keys into sections” | A-19：`p054:<env>:<deploy>:...` 冒号分段是官方认可惯例 |
| **R4** | [Docker docs — Storage](https://docs.docker.com/engine/storage/) | **T1** 官方文档 | 读取 2026-12-08 | “By default all files created inside a container are stored on a writable container layer …” / “The writable layer is unique per container. You can't easily extract the data from the writeable layer to the host, or to another container.” | A-18：容器内相对路径产物落在容器层，跨实例不可共享/不可取出 |
| **R5** | [Docker docs — Volumes](https://docs.docker.com/engine/storage/volumes/) | **T1** 官方文档 | 读取 2026-12-08 | “Volumes are persistent data stores for containers, created and managed by Docker.” / “Volumes are the preferred mechanism for persisting data generated by and used by Docker containers.” | A-18：路径须可指向挂载卷（绝对路径/可配置） |
| **R6** | [Python docs — os.path.abspath](https://docs.python.org/3/library/os.path.html#os.path.abspath) | **T1** 官方文档 | 读取 2026-12-08；页面 3.15.2 docs | “On most platforms, this is equivalent to calling the function normpath() as follows: normpath(join(os.getcwd(), path)).” | A-18：相对路径以 CWD 为基准（碰撞根因） |
| **R7** | [Python docs — dataclasses](https://docs.python.org/3/library/dataclasses.html) | **T1** 官方文档 | 读取 2026-12-08；Python 3.7+ | “This function is a decorator that is used to add generated special methods to classes … will add, among other things, a __init__() that looks like: def __init__(...): self.name = name …” | A-14：dataclass 字段仅赋值，无消费方即无行为 |
| **R8** | [Redis blog — Redis Namespace and Other Keys](https://redis.io/blog/5-key-takeaways-for-developing-with-redis/) | **T2** 官方博客 | 读取 2026-12-08；发布 2022-05-18（作者 Itamar Haber；Step 2 复审实抓全文，引文逐字命中正文） | “When you namespace your keys by application or service – the convention is to use the colon (‘:’) character … a Redis namespace best practice.” | A-19：补充工程惯例（非方法学结论） |

- **检索通道**：WebSearch + WebFetch 均成功；**降级链：无降级**。R8 为 T2 官方博客（全文已实抓核验），仅补充工程惯例，不支撑方法学结论。
- **结论-来源映射（≥2 独立来源且 ≥1 T1）**：

| 结论 | 来源 1 | 来源 2 | 满足 |
|---|---|---|---|
| A-14 三字段无消费方 | C-A14-03（仓内 T1，grep） | C-A14-06 / P-A14-2（仓内 T1，AST）+ R7（T1） | ✅ |
| A-18 CWD 相对路径是碰撞根因 | C-A18-02/03（仓内 T1） | R6（T1）+ R4（T1） | ✅ |
| A-18 路径须可配置以挂卷 | R1（T1） | R5（T1）+ C-A18-01（仓内 T1） | ✅ |
| A-19 前缀须含环境/部署 | R3（T1） | R2（T1）+ R1（T1）+ C-A19-01（仓内 T1） | ✅ |
| A-19 默认必须保持 `p054`（兼容） | C-A19-05（仓内 T1，测试锁） | C-A19-06（仓内 T1）+ P-A19-8（E2） | ✅ |

---

## 5. 方案对比与取舍（Step 3 裁决输入）

### 5.1 A-14

| 方案 | 内容 | 代价 / 风险 | 结论 |
|---|---|---|---|
| **M-A14-A 接线** | `enable_parallel`/`max_workers` 接入并行回测执行器；`cache_size_mb` 接入 LRU 缓存容量 | 新增并行运行时行为（线程安全/确定性/golden 影响面大）；`DataManager` 缓存是整块 DataFrame，LRU 需要新语义；无既有接口与测试基础 | **否决**（P3 不成比例） |
| **M-A14-B 删除**（推荐） | 从 `core/config.py` 删除三字段；保留 `enable_cache`；`tests/_scenarios_builder.py L119` 删一行；`config_v2.py` 冻结不动（登记 O-1） | 改动 2 文件 4 行；`config_v2` 与生产配置暂时不一致（冻结模块本就不参与生产） | **推荐** |
| **M-A14-C 仅文档** | 在 `config.py` 注释标注「未生效」 | 审计判据「有消费点或被删除」未满足；后续读者仍会误以为可调 | 否决 |

### 5.2 A-18

| 方案 | 内容 | 代价 / 风险 | 结论 |
|---|---|---|---|
| **M-A18-A 三个 Path 字段**（推荐） | `LoopSettings` 增 `event_log_path`/`orders_csv_path`/`safety_state_path`（默认 `events.jsonl`/`orders.csv`/`safety_state.json`）；`trading_worker.main` 三处改 settings；保留 `P054_ORDER_CSV` 旧 env 兼容 | 3 字段 + 3 处接线；`P054_ORDER_CSV` 与 `P054_ORDERS_CSV_PATH` 双入口需明确优先级（推荐：settings 字段优先、旧 env 作为 from_env 的 fallback） | **推荐** |
| M-A18-B 单一 runtime_dir | 新增 `runtime_dir`，其余路径派生 | 隐式规则多；与既有 `sqlite_path` 形成双真值源；容器挂载只需一个目录但破坏既有字段独立性 | 否决 |
| M-A18-C 仅文档 | 文档写明「必须从固定 CWD 启动」 | 不满足「所有路径来自 settings」验收判据 | 否决 |

### 5.3 A-19

| 方案 | 内容 | 代价 / 风险 | 结论 |
|---|---|---|---|
| **M-A19-A 单一 namespace + 派生**（推荐） | `LoopSettings.namespace: str = "p054"`；`namespace != "p054"` 时把仍等于 legacy 默认值的键字段改写为 `<namespace>:...`（显式覆盖不动）；新增 `ticket_prefix`/`trading_heartbeat_key`/`consumer_heartbeat_key`/`market_heartbeat_key` 属性；所有构造点经 settings 取值 | 需 model_validator 派生规则 + ~6 处接线；默认 `p054` 时输出逐字不变（A-05 锁零改动） | **推荐** |
| M-A19-B 逐字段注入 | 为每个键新增独立字段并在 ~20 个构造点显式传参 | 构造点易漏；无「环境+部署 ID」单一真值源；运维需同时设 8-10 个 env | 否决 |
| M-A19-C 仅文档 | 文档要求运维逐个覆盖 env | 不满足「前缀含环境 + 部署 ID；跨环境不撞键」验收判据 | 否决 |

---

## 6. 建议设计决策（D 建议，供 Step 3 定稿）

- **D-A14-1**：`core/config.py` 删除 `enable_parallel` / `max_workers` / `cache_size_mb` 三字段；`enable_cache` 保留（有消费点）。验收：`grep` 三 token 在 `core/` 生产代码 = 0（除 config_v2 冻结面）。
- **D-A14-2**：`config_v2.py` 不修改（冻结纪律），登记 O-1「配置层统一时同步删除」。
- **D-A18-1**：`LoopSettings` 增三个 `Path` 字段，默认值与现字面量逐字一致；`trading_worker.main` 三处改用 settings；`_build_gate(event_log, settings)` 传入 settings（签名扩展）。
- **D-A18-2**：`P054_ORDER_CSV` 兼容：`from_env` 后若 `orders_csv_path` 仍为默认值且旧 env 存在，则采用旧 env 值；文档标注两代 env 的优先级与弃用计划。
- **D-A19-1**：`LoopSettings.namespace: str = "p054"`；派生规则只在 `namespace != "p054"` 时生效，且仅改写「等于 legacy 默认值」的字段（显式覆盖优先）。
- **D-A19-2**：新增键属性（ticket / 三类心跳）作为唯一构造出口；`api_worker.build_heartbeat_reader` 与 `RedisTicketStore` 构造改用 settings；`market_gateway` 的 `P054_MARKET_CHANNEL` 裸读收敛到 settings（保留旧 env 作为 fallback）。
- **D-A19-3**：`settings is None` 的 `p054` 字面量 fallback 逐字保留（Step 2 P3-3 补充范围：`ws_routes` L133-L135、`api.py` L365、`trading_worker` L52/L77/L79 同型 fallback 同理由适用；测试面兼容，生产恒有 settings）。
- **测试建议**：新建 `tests/test_a14_a18_a19_config_namespace.py`（约 13-15 例）：
  - A-14：三字段不存在（`hasattr` False）+ `enable_cache` 仍在 + `_scenarios_builder` 构建通过 + `-k golden` 零 diff。
  - A-18：默认路径与旧字面量逐字一致；`P054_EVENT_LOG_PATH`/`P054_SAFETY_STATE_PATH`/`P054_ORDERS_CSV_PATH` 生效；旧 `P054_ORDER_CSV` 兼容；`trading_worker` 装配点读 settings（monkeypatch）。
  - A-19：默认 `namespace="p054"` 六字段逐字不变；`P054_NAMESPACE=stage` 时六字段 + ticket + 三心跳全部前缀化；显式字段覆盖不被改写；`RedisTicketStore` 前缀注入；`api_worker` 心跳读取键随 namespace。
  - 回归：`-k a05`、`-k p054`、`-k p055`、`-k p060b`、`-k golden`。

---

## 7. 门禁预估

| 项 | 基线 `c8fdfbd` | 预估终态 | 依据 |
|---|---|---|---|
| collect | 1874 | **1888 ± 2** | 新文件 13-15 例 |
| 全量 | 1873 passed + 1 skipped | 同幅 | — |
| mypy | 169 files 0 | **169 files 0** | 改动均在 CI 目标串内；无新依赖 |
| black | 362 | **363** | +1 新测试文件 |
| lint-imports | 3 kept | **3 kept** | 无新跨层依赖 |
| `uv lock --check` | exit 0 | **exit 0** | 零依赖变更 |

---

## 8. 未决问题与观察项

| ID | 类型 | 内容 | 处置建议 |
|---|---|---|---|
| **U-1** | 未决 | `config_v2.py` 三字段是否随本批删除（冻结纪律 vs 一致性） | Step 3 裁决；默认不删，登记 O-1 |
| **U-2** | 未决 | `P054_ORDER_CSV` 与 `P054_ORDERS_CSV_PATH` 的优先级/弃用窗口 | Step 3 裁决；推荐 settings 优先 + 旧 env fallback |
| **U-3** | 未决 | A-19 派生规则用 `model_validator` 改写默认值，还是仅在构造点用属性拼接 | Step 3 裁决；推荐前者（单一真值源） |
| **U-4** | 未决 | A-18 是否顺带修 `EventLog` 自身默认 `data/events.jsonl` 与 trading_worker `events.jsonl` 的双口径 | 默认不修（不扩围），登记 O-2 |
| **O-1** | 观察 | `config_v2.py` 冻结模块保留同名字段 | 随后续配置层统一立项处理 |
| **O-2** | 观察 | `EventLog` 默认 `data/events.jsonl` vs trading_worker 传入 `events.jsonl` | 本批不改；文档登记 |
| **O-3** | 观察 | `agents/multi_strategy_engine.py` 的 `multiprocessing` 不读 `BacktestConfig.max_workers` | 独立子系统，不属 A-14 |
| **O-4** | 观察 | `market_gateway` 裸读 `P054_MARKET_CHANNEL` 绕过 settings | 纳入 A-19 接线清单 |
| **O-5** | 观察 | 审计原文锚点 L175-L182/L248 已漂移为 L239-L243/L333 | 本文件以 HEAD 实测为准；DESIGN 引用实测行号 |

> **用户裁决确认（2026-12-09，会话内确认）**：**U-1** = 不删 `config_v2.py` 三字段（冻结边界优先，O-1 随后续配置层统一处理）；**U-2** = 新字段优先、旧 `P054_ORDER_CSV` 作 `from_env` fallback（新 env > 旧 env > 默认）、本批不设弃用窗口；**U-3** = `model_validator(mode="after")` 派生 + 新键（ticket / 三类心跳）用属性出口；**U-4** = 不修 `EventLog` 默认值（O-2 登记双口径）。四项待 Step 3 正式定稿为 D 编号。
>
> **复审补充（U-3 实现注意，Step 2 P3 登记）**：`LoopSettings` 为 `ConfigDict(frozen=True)`（[config.py L19](../services/config.py#L19)），`mode="after"` 校验器**不可原地改写**字段——派生须以 `model_copy(update=...)` 返回新实例；Step 3/Step 6 注明该实现路径。

---

## 9. 来源清单（F1-F3 口径）

| 来源 | Layer | 日期（读取日） | 版本 / 标识 |
|---|---|---|---|
| [12factor.net/config](https://12factor.net/config) | T1 | 2026-12-08 | 页面 Last updated 2017 |
| [redis.io/docs/latest/commands/select/](https://redis.io/docs/latest/commands/select/) | T1 | 2026-12-08 | Redis Open Source ≥1.0.0 |
| [redis.io/docs/latest/develop/using-commands/keyspace/](https://redis.io/docs/latest/develop/using-commands/keyspace/) | T1 | 2026-12-08 | 无版本号页面（docs latest 快照） |
| [docs.docker.com/engine/storage/](https://docs.docker.com/engine/storage/) | T1 | 2026-12-08 | 无版本号页面（官方当前版快照） |
| [docs.docker.com/engine/storage/volumes/](https://docs.docker.com/engine/storage/volumes/) | T1 | 2026-12-08 | 无版本号页面（官方当前版快照） |
| [docs.python.org/3/library/os.path.html#os.path.abspath](https://docs.python.org/3/library/os.path.html#os.path.abspath) | T1 | 2026-12-08 | Python 3.15.2 docs |
| [docs.python.org/3/library/dataclasses.html](https://docs.python.org/3/library/dataclasses.html) | T1 | 2026-12-08 | Python 3.7+ |
| [redis.io/blog/5-key-takeaways-for-developing-with-redis/](https://redis.io/blog/5-key-takeaways-for-developing-with-redis/) | T2 | 2026-12-08（发布 2022-05-18） | Itamar Haber，官方博客全文 |
| `core/config.py` / `core/config_v2.py` / `core/data.py` / `services/*.py` / `tests/*.py` | T1（仓内） | 2026-12-08 | HEAD `c8fdfbd` |
| `docs/REVIEW_framework_audit_2026-12-04.md` / `REVIEW_framework_audit_recheck_2026-12-04.md` | T1（仓内） | 2026-12-08 读取 | 2026-12-04 版 |
| `docs/PROGRESS.md` §1.4.1 L272/L276/L277 | T1（仓内） | 2026-12-08 | 本批立项前 pending |

---

## 10. Step 2 复审记录（2026-12-09，独立 agent 只读）

### 10.1 判定与执行摘要

- **判定**：**PASS-WITH-COMMENTS**（**0 P1 / 2 P2 / 3 P3** + 1 项登记；复审员独立复核后确认缺陷事实全部成立、方向无需改变）。
- **引用核验四步**：抽取 **8** 条 → WebFetch 实抓解析成功 **8** 条 → 元数据错配 **0**（仅 R6 一处逗号空格转写，形式级）→ 未验证 **0**。
- **结论-来源映射**：§4 末 5 行全部 ≥2 独立来源且 ≥1 T1，无「单源写成共识」。
- **E3 锚点抽查**：**19 处全 hit、零漂移**（覆盖 §2 全部 C-* 锚点与 O-5 审计漂移声明）。
- **F1/F3**：全行满足；「无降级」成立（探针首轮 FAIL 已在 §3.1 如实披露，无掩盖）；F4 表由本步补入（§10.3）。
- **复审员附加确认**：C-A14-03/C-A14-05/C-A19-02 独立 grep 复跑成立；O-5 审计锚点漂移声明属实；U-1..U-4 四项裁决与代码事实无矛盾。

### 10.2 发现与落回

| ID | 级 | 发现 | 落回（2026-12-09） |
|---|---|---|---|
| P2-1 | P2 | §3.1 声称「判据修正为 import 级」但 probe.py 磁盘版仍为 substring 判据（复跑必 18/19）→「19/19」读数无法从声明工件机械重放 | 脚本 P-A14-3 回写 import 级正则判据 → 重放 **19/19 OK / exit 0**（E1）；§3 头部与 §3.1 同步 |
| P2-2 | P2 | 复核文档锚点错位：L277-L278 实为 A-16/A-17 行；A-18/A-19 汇总行在 **L279-L280**；`p054:ticket:` 补充在 **L101/L212** | 表头上游、§1 来源、C-A19-07 三处锚点更正（作者独立 grep 复核确认） |
| P3-1 | P3 | §0 A-18 段引用幽灵 env 名 `P054_ORDERS_CSV`（全仓 0 命中）；「零效果」仅对 `from_env()` 成立（`P054_ORDER_CSV` 对 adapter 裸读有实际效果） | §0 措辞改为「EVENT_LOG/SAFETY_STATE 两名无任何读取方；`P054_ORDER_CSV` 仅被 adapter 裸读、不经 settings」 |
| P3-2 | P3 | §9 F2 软化：R3「docs latest」、R4/R5「docs current」非版本；R8 缺发布日期 | R8 补作者/发布日 2022-05-18；R3/R4/R5 补「无版本号页面 + 快照日」口径 |
| P3-3 | P3 | D-A19-3 范围漏 `trading_worker` L52/L77/L79 同型 `settings is None` fallback | D-A19-3 范围补全（同理由适用） |
| P3-4 | 登记 | R8 自标「仅摘要级」偏保守（复审实抓为博客全文、引文逐字命中）——方向无害，R8 未参与方法学映射行 | 按复审建议改述为全文命中（并入 R8/P3-2 修正）；T2 不参与方法学结论纪律不变 |
| 补充 | — | U-3 实现注意：`LoopSettings` frozen 下 `mode="after"` 不可原地改写 | §8 裁决注补 `model_copy(update=...)` 实现路径 |

> 复审前自查落回（复审启动前已披露）：① 探针 env 名笔误 `P054_ORDERS_CSV` → `P054_ORDER_CSV`（C-A18-08 / §3 P-A18-5 行）；② C-A14-03 补列 `tests/test_batch_backtest.py L62`（batch 引擎自身参数面，非 `BacktestConfig` 字段）。复审员独立复跑确认无第 5 类漏报。

### 10.3 文献验证表（F4 形态：引用 / ID / 验证方式 / 状态 / 命中或差异）

| 引用 | ID | 验证方式 | 状态 | 命中或差异 |
|---|---|---|---|---|
| R1 12-Factor Config | https://12factor.net/config | WebFetch 实抓（2026-12-09） | 已验证（T1 命中） | 两条引文逐字命中；Last updated 2017 吻合 |
| R2 Redis SELECT | https://redis.io/docs/latest/commands/select/ | 同上 | 已验证（T1 命中） | namespacing / 同应用分隔 / Cluster 仅 DB 0 三段逐字命中；Available since 1.0.0 吻合 |
| R3 Redis Keyspace | https://redis.io/docs/latest/develop/using-commands/keyspace/ | 同上 | 已验证（T1 命中） | 「doesn't support namespaces…colon…」逐字命中 |
| R4 Docker Storage | https://docs.docker.com/engine/storage/ | 同上 | 已验证（T1 命中） | writable layer 两条逐字命中（含原文 writeable 拼写照录） |
| R5 Docker Volumes | https://docs.docker.com/engine/storage/volumes/ | 同上 | 已验证（T1 命中） | persistent data stores / preferred mechanism 逐字命中 |
| R6 os.path.abspath | https://docs.python.org/3/library/os.path.html#os.path.abspath | 同上 | 已验证（T1 命中） | normpath(join(os.getcwd(), path)) 命中；3.15.2 页头吻合；一处逗号空格为转写差异（形式级） |
| R7 dataclasses | https://docs.python.org/3/library/dataclasses.html | 同上 | 已验证（T1 命中） | decorator…`__init__()` + `self.name = name` 命中；Added in 3.7 吻合 |
| R8 Redis blog | https://redis.io/blog/5-key-takeaways-for-developing-with-redis/ | 同上 | 已验证（T2 命中） | 全文实抓，引文逐字命中正文；Itamar Haber / 2022-05-18；未参与方法学结论 |

### 10.4 落位核验（机械判据）

| 判据 | 方法 | 读数 | 状态 |
|---|---|---|---|
| 探针机械重放 | 重跑 `%TEMP%\a14_a18_a19_probe\probe.py`（import 级判据，2026-12-09） | **19/19 OK，exit 0** | ✅ |
| 幽灵 env 名清零 | `grep "P054_ORDERS_CSV"` in RESEARCH | 正文 **0** 处裸名残留（3 处命中均为合法 `P054_ORDERS_CSV_PATH` 新字段名 §5.2/§6/§8-U2；**3 处**为本复审记录的描述行，Step 8 P3-2 计数更正） | ✅ |
| 复核锚点更正 | `grep "L277-L278\|复核 §4 L278"` in RESEARCH | 正文 **0** 处残留（2 处命中均为本复审记录的描述行） | ✅ |
