# REVIEW RECHECK：对《框架级架构与正确性审计》的独立复核（2026-12-04）

> **复核对象**: [REVIEW_framework_audit_2026-12-04](REVIEW_framework_audit_2026-12-04.md)（初版：4 P1 / 9 P2 / 6 P3，19 项）
> **复核人**: 独立只读复核（与原取证 agent、原主审分离；不复用初版级别标签）
> **基线**: HEAD `916825a`（工作区含初版报告与 PROGRESS 立项，未提交）
> **结论**: **PASS-WITH-COMMENTS**——初版结构完整、强项判断成立、绝大多数证据可复现；但存在 **3 处事实/证据不精确**、**3 项级别偏高**、**2 项漏检**。修订后 **3 P1 / 9 P2 / 9 P3（21 项）**。
> **效力**: 初版保留为审计底稿；整改与立项以本复核 + [PROGRESS §1.4.1](PROGRESS.md) 为准。
> **终审（2026-12-04）**: 见 [REVIEW_framework_audit_final_2026-12-04](REVIEW_framework_audit_final_2026-12-04.md)。终审确认 20 项、修正 A-01「覆盖」措辞（分支被单测执行但无方向断言）、新增 **A-22**（指纹含绝对路径，E2 已证）与 **A-23**（卖出无持仓校验）→ **3 P1 / 10 P2 / 10 P3（23 项）**。以下 21 项口径保留为复核结论。

---

## 0. 复核摘要

| 类别 | 数量 | 明细 |
|---|---|---|
| 维持原级别 | 13 | A-01 / A-02 / A-03 / A-05 / A-07 / A-08 / A-09 / A-11 / A-12 / A-14 / A-15 / A-18 / A-19 |
| 降级 | 3 | A-04（P1→P2）、A-06（P2→P3）、A-13（P2→P3） |
| 事实/证据修正（级别不变） | 3 | A-10（默认密钥长度）、A-16（“三条路径”）、A-17（CI 缺口口径） |
| 新增漏项 | 2 | A-20（快照持仓忽略公司行为，P2）、A-21（manifest 环境缺优化器依赖，P3） |
| **修订后合计** | **21** | **3 P1 / 9 P2 / 9 P3** |

**核心判断**：

1. 初版把「真实运行时缺陷」（V3 语义、线程静默死亡、安装态破损）与「发布卫生/监控读数/已披露能力边界」混在 P1/P2，导致阻断项数量偏多；修订后 P1 收敛为 3 项。
2. 初版有两处**事实不准确**必须纠正：A-10 的「admin 默认 15 位」实为 **17 位**；A-16 的「三条数据路径」实为 **两套栈**（`DataManager` 已委托 `PklDataProvider`）。
3. 初版漏掉一条**会直接导致只读持仓错误**的问题：WS/API 快照重建持仓时只统计 `kind=="fill"`，忽略 `corporate_action` 的股数变动（拆分/送转/配股后持仓失真）。已立 A-20（P2）。
4. 初版对 V3 的判断**成立但需加限定**：V3 非默认引擎（`create_default_engine` 返回 V2），且 G4/G5 golden 只覆盖 `n_stocks <= top_n` 分支，`abs` 选股分支没有任何 golden/测试；因此修 `abs` 分支不触发 golden 重录，但结果层必须补免责声明。

---

## 1. 复核方法

- 独立只读，不修改代码；逐条重读初版引用的源码行号，并补充初版未引用的路径（`core/factory.py`、`tests/_golden_cases.py`、`live/ledger.py`、`services/api.py`）。
- 命令/读码动作：
  - `Read core/engine_v3_vector.py` L60-180 / L190-480
  - `Read core/factory.py` L275-290
  - `Read tests/_golden_cases.py` L152-195 / L280-300
  - `Read core/data.py` L31-130
  - `Read core/manifest.py` L33-125
  - `Read core/metrics.py` 全文
  - `Read live/ledger.py` 全文
  - `Read live/gateway.py` L180-360
  - `Read services/api.py` L108-128 / L164-187 / L267-274
  - `Read services/ws_hub.py` L119-166
  - `Read services/outbox_relay.py` L69-154
  - `Read services/trading_worker.py` L64-83 / L147-190 / L240-255
  - `Read services/bus.py` L99-198
  - `Read services/api_worker.py` L50-73
  - `Read live/ledger_store.py` L157-200 / L484-494
  - `Read pyproject.toml` 全文
  - `Read .github/workflows/tests.yml` 全文
  - `Grep "tushare|akshare|celery|sqlalchemy|pymysql|psycopg2"` 全仓 `.py`
  - `Grep "corporate_action"` `services/`
  - `Grep "kind == \"fill\""` `services/`
  - `PowerShell "reader-key-000000".Length / "admin-key-0000000".Length`
- 证据级别：E3 静态读码 + E1 既有门禁读数；**未新增 E2 探针**（与初版边界一致）。

---

## 2. 逐条复核

### A-01 V3 成交语义 —— 维持 P1（条件性）

| 项 | 复核结果 |
|---|---|
| 初版结论 | P1；abs 选股、无整手、单费率、同 bar、掩码缺省全 True |
| 复核证据 | L112-121（abs 选股）、L133-135（连续股数）、L146-151（单费率/现金可穿负）、L296-299（默认动量信号）、L378-391（同 bar close）、L380-388（掩码缺省全 True）、L213-220（声明不支持 universe_filter）均属实 |
| 新增证据 | ① `_generate_results`（L412-440）只返回收益/指标，**不含** `purpose` / `unsupported_features`，调用方看不到“预筛选器”免责声明；② `core/factory.py` L275-290 `create_default_engine` 返回 `BacktestEngineV2`，V3 非默认；③ `tests/_golden_cases.py` G4/G5 使用 `top_n=n_codes`（L167-173、L288-293），只覆盖 `n_stocks <= top_n` 的 `signal > 0` 分支，**`abs` 分支无 golden/测试** |
| 复核结论 | **维持 P1**，但限定为「V3 结果被当作绩效结论使用时」。修 `abs` 分支不触发 golden 重录；若改 `signal > 0` 分支或目标仓位语义，才需按 I1 走 golden 裁决。整改应拆：A-01a 结果免责声明 + abs 分支修正（低风险）；A-01b 若统一选股方向，另立 golden 裁决。**终审修正**：该分支**被单测执行**（`tests/test_engine_v3.py` L24-58 / L169-192；`tests/test_numba_jit_performance.py` L72 / L127 含负信号）但**无方向断言**，golden 未覆盖 → 缺陷当前不会被任何测试捕获，修复后无回归保护（见终审 §3.1） |

### A-02 守护线程容错 —— 维持 P1

| 项 | 复核结果 |
|---|---|
| 初版结论 | P1；relay/consumer/market 线程遇瞬时异常退出，readiness 仍可能健康 |
| 复核证据 | `outbox_relay.py` L69-77（只捕获 `PublisherFailure`）、L140-154（`stream_pending`/`set_key` 在 try 外）；`market_gateway.py` L85-89（serve 无 try）；`trading_worker.py` L79-80（心跳独立线程）、L147-160（join 不校验）；`api_worker.py` L67-73（ready 只读心跳 key） |
| 复核结论 | **维持 P1**。补充：`RelayLoop.run` 在 `PublisherFailure` 后会 `continue`，但 store 异常不在捕获范围；`ConsumerLoop.run` 的 try 只包 `run_once`，心跳写在 try 外。建议把 `threads_alive` 纳入 readiness，并加「kill relay 线程后 ready 转红」集成测试 |

### A-03 打包声明 —— 维持 P1

| 项 | 复核结果 |
|---|---|
| 初版结论 | P1；`packages` 只含根包与 core，安装后 live/services/... 不可导入 |
| 复核证据 | `pyproject.toml` L87-98：`packages = ["Factor_Trading_v3_0", "Factor_Trading_v3_0.core"]`；L55-56 `factor-trading = "cli:main"`；根目录 `cli.py` 未被任何 `py-modules`/`package` 覆盖 |
| 复核结论 | **维持 P1**，并强化：不仅 `import live/services/...` 失败，**console script `factor-trading` 本身也因 `cli` 模块未打包而不可用**。建议 `packages.find` + 安装态 CI（临时目录运行 CLI + import 全子包） |

### A-04 依赖分层 —— 降级 P2

| 项 | 复核结果 |
|---|---|
| 初版结论 | P1；运行依赖过重、与 `services > live > ...` 契约方向相反 |
| 复核证据 | `pyproject.toml` L27-53 必装依赖；L58-80 extras；`Grep "tushare|akshare|celery|sqlalchemy|pymysql|psycopg2"` 全仓 `.py`：**celery / sqlalchemy / pymysql / psycopg2 零导入**；tushare/akshare 仅 `scripts/fetch_universe.py` 内延迟导入；redis 由 `services.bus` 使用；matplotlib/seaborn/plotly 由 analytics 使用 |
| 复核结论 | **降级 P2**。这是发布卫生与安装体积问题，不是运行时正确性缺陷；但四个依赖完全未使用，属于可立即删除的死依赖。建议与 A-03 合批：收敛 `dependencies` + 拆 extras + 重生成 lock |

### A-05 服务配置贯通 —— 维持 P2

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；stream/group/channel 硬编码绕过 `ServiceSettings` |
| 复核证据 | `bus.py` L118/L147/L152/L169/L183 固定 `p054:orders` / `p054-relay`；`ServiceSettings` L38-44 定义 `orders_stream_key/consumer_group/...` 但 `trading_worker.assemble` L43-44 不传 settings；`outbox_relay.ConsumerLoop` 默认 channel；`autoclaim idle_ms=60_000` 固定（L105） |
| 复核结论 | **维持 P2**。补充 `RedisTicketStore` 前缀 `p054:ticket:` 也是硬编码（A-19 一并处理） |

### A-06 `stream_pending` 上限 —— 降级 P3

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；积压超 10 000 后心跳/指标封顶 |
| 复核证据 | `bus.py` L181-185 `xpending_range(..., count=10_000)` + `len(rows)` |
| 复核结论 | **降级 P3**。只影响监控读数/心跳值，不影响订单处理；保留建议（分页累加或 `xpending` 汇总 + 阈值告警） |

### A-07 只读权益估值 —— 维持 P2，拆分 A-20

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；`equity_estimate` 只等于现金、`reserved_cash` 恒 0 |
| 复核证据 | `ws_hub.snapshot` L124-153：`equity_estimate = cash`、`reserved_cash=0`；`api._snapshot` L164-187 同；**但现金重建公式本身正确**：fill 的 `amount` 有符号（买正卖负）、`fee` 单列，`cash -= amount + fee` 对买卖/费用/公司行为均成立 |
| 复核结论 | **维持 P2**（权益字段误导）。初版未区分「现金正确、持仓错误」；持仓问题拆到新增 A-20 |

### A-08 订单广播丢事件 —— 维持 P2

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；慢消费者窗口内静默丢订单事件 |
| 复核证据 | `ws_hub.broadcast_orders` L75-87：队列满且未超时时 `continue`，不推进 `last_seq` 也不记 dropped；超时后 close 1013 + error 帧；`snapshot_and_stream` L155-166 已支持 `resume_last_seq` 重放 |
| 复核结论 | **维持 P2**。建议满队列即计 dropped + 下发 gap 帧，或直接断开让客户端重连重放 |

### A-09 `broadcast-pause` 空操作 —— 维持 P2

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；无 publisher 时返回 200 但行情照推；`app.state.paused` 无读取点 |
| 复核证据 | `api.py` L267-274 写 `app.state.paused`；`Grep "paused"` 仅在 `api.py` 写、`ws_hub.py` 读自身 `paused`、`ws_routes.py` L155-159 通过 admin 订阅设置 hub；无 publisher 时不会发布 admin 事件 |
| 复核结论 | **维持 P2**。建议无 publisher 时直接调用本进程 `market_hub.set_paused`，或返回 503 明示未生效 |

### A-10 默认密钥 —— 维持 P2，修正长度

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；默认密钥公开，`admin` 默认仅 15 位、低于 16 位校验 |
| 复核证据 | `api.py` L112-126：`reader-key-000000`、`admin-key-0000000`；PowerShell 实测长度均为 **17**；`ServiceSettings._key_length` L59-64 只校验显式 settings，`create_app` 默认值不经过该校验 |
| 复核结论 | **维持 P2**，但**修正事实**：不是 15 位/低于校验，而是**两个 17 位公开常量绕过 settings 校验**。建议非测试路径 `settings=None` fail-fast，或改为必填注入 |

### A-11 写者 `.lock` 残留 —— 维持 P2

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；崩溃后 `.lock` 残留，重启 `FileExistsError` |
| 复核证据 | `ledger_store.py` L179 `os.open(..., O_CREAT | O_EXCL | O_WRONLY)`；L484-494 close 时关闭并 unlink；无 stale 检测；`read_only=True` 不拿锁（L158） |
| 复核结论 | **维持 P2**。建议锁文件写 PID+启动时间，stale 检测后告警接管；或改用 OS 文件锁 |

### A-12 心跳解析容错 —— 维持 P2

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；非时间戳负载判为新鲜，ready 可能恒健康 |
| 复核证据 | `api_worker._fresh` L56-65：`float(head)` 失败 → `return True`；无解析失败计数 |
| 复核结论 | **维持 P2**。建议解析失败按 stale + `heartbeat_parse_errors` 计数 |

### A-13 基准/多重检验 —— 降级 P3

| 项 | 复核结果 |
|---|---|
| 初版结论 | P2；无基准、无多重检验校正 → 绩效不可对外 |
| 复核证据 | `validation.py` L16-27 明确三能力 false + 五条 `KNOWN_LIMITATIONS`；`config.py` L506 `benchmark` 仅占位 |
| 复核结论 | **降级 P3**。这是**已披露的能力边界**，不是隐藏缺陷；保留建议（缺 benchmark/trials 时报告加水印 + 排期 U-P051b-8/基准链路），但不应与真实缺陷同档 |

### A-14 死配置 —— 维持 P3

| 项 | 复核结果 |
|---|---|
| 初版结论 | P3；`enable_parallel/max_workers/cache_size_mb` 无消费点 |
| 复核证据 | `Grep` 全仓：core 仅 `data.py` L51 使用 `enable_cache`；`enable_parallel/max_workers/cache_size_mb` 仅在 `config.py` / `config_v2.py` / `batch_backtest` 自身字段出现 |
| 复核结论 | **维持 P3**。建议删除或接线，并在文档标注未生效 |

### A-15 指纹稳定性 —— 维持 P3，扩展

| 项 | 复核结果 |
|---|---|
| 初版结论 | P3；callable 统一 `<callable>`、未知对象 `repr` 不稳定 |
| 复核证据 | `manifest.py` L49-56 callable → `"<callable>"`；L55-56 未知 → `repr`；`_fingerprint` L119-125 只含 `git_commit/data/config`；`build_manifest` L156-162 只传 `git.get("commit")`，**不含 `git.dirty`** |
| 复核结论 | **维持 P3**，扩展为三项：① callable 碰撞；② 未知对象 repr 不稳定；③ **dirty 工作区未入指纹**——同一 commit 下改代码仍得到同一 fingerprint，与“同一输入”承诺不符。建议 callable 记模块+限定名+源码 hash，dirty 纳入指纹或强制 fingerprint 标记 `dirty=True` |

### A-16 数据栈 —— 维持 P3，修正事实

| 项 | 复核结果 |
|---|---|
| 初版结论 | P3；V2 走 `DataManager`、V3 走 `DataLoaderV3`、`PklDataProvider` 是第三条路径 |
| 复核证据 | `data.py` L47：`self._provider = provider if ... else self._build_provider(config)`；L82-102 `_build_provider` 返回 `PklDataProvider`；V2 已通过 `DataManager → PklDataProvider` 使用同一端口；V3 `engine_v3_vector.py` L67/L205 直接 `DataLoaderV3.from_pandas_dataframes` |
| 复核结论 | **维持 P3**，但**修正事实**：是**两套栈**（V2 已走 Provider 端口，V3 绕开），不是三条独立路径。建议 V3 复用 `DataProvider` 或至少补齐复权/停牌/ST/行业语义 |

### A-17 CI 门禁 —— 维持 P3，修正口径

| 项 | 复核结果 |
|---|---|
| 初版结论 | P3；无 black、无 golden/p059 专项、无覆盖率；pip 安装与 uv 锁双路径 |
| 复核证据 | `tests.yml` L42-46 全量 `pytest tests/` 已包含 golden/p059 用例；无 `black --check`、无 `--cov`；L34-37 `pip install ".[dev,services]"`，lock-check L58-59 单独 `uv lock --check` |
| 复核结论 | **维持 P3**，但**修正**：golden/p059 并非“缺失”，而是由全量 pytest 覆盖；真正缺口是 **black 与覆盖率**，以及 **pip/uv 双安装路径**。建议补 `black --check` 与覆盖率 artifact，统一 `uv sync --frozen` |

### A-18 产物路径 —— 维持 P3

| 项 | 复核结果 |
|---|---|
| 初版结论 | P3；sqlite/events/orders/safety_state 写死 CWD |
| 复核证据 | `trading_worker.py` L175-182（`P054_SQLITE_PATH` 默认 `live_ledger.db`、`EventLog("events.jsonl")`、`P054_ORDER_CSV` 默认 `orders.csv`）、L248 `SafetyStateStore(Path("safety_state.json"))` |
| 复核结论 | **维持 P3**。建议统一从 `ServiceSettings` 取路径并支持容器卷 |

### A-19 Redis 前缀 —— 维持 P3

| 项 | 复核结果 |
|---|---|
| 初版结论 | P3；`p054` 前缀固定，跨环境撞键 |
| 复核证据 | `bus.py` L118/L147/L152/L169/L183；`RedisTicketStore` L100-109 前缀 `p054:ticket:`；`ServiceSettings` 未提供前缀字段 |
| 复核结论 | **维持 P3**。建议前缀含环境 + 部署 ID，由 settings 注入（与 A-05 合批） |

---

## 3. 新增漏项

### A-20 只读快照持仓重建忽略公司行为（P2）

**事实**：

- `ws_hub.snapshot` L119-153 重建 positions 时只统计 `entry.kind == "fill"`（L131）。
- `api._snapshot` L164-187 同样只统计 `kind == "fill"`（L176-177）。
- `LedgerEntry` 的 `kind` 还包括 `corporate_action` / `cash_adjust`（`live/ledger.py` L30-39）；`apply_corporate_action` 会产生 `quantity = new_qty - old_qty` 的股数变动（L179-201）。

**影响**：拆分、送转、配股后，账本 `LedgerSnapshot.positions` 正确，但 WS/API 只读快照仍按旧股数展示；前端/监控据此计算市值与权益会失真。这是初版 A-07 未拆出的独立缺陷。

**建议**：在快照重建中同时处理 `kind == "corporate_action"` 的 `quantity` 增量（`cash_adjust` 的 `quantity` 为 0，无需处理）；加「拆分后快照持仓 = 账本持仓」测试。

### A-21 manifest 环境缺优化器依赖版本（P3）

**事实**：`manifest._environment` L99-112 仅记录 `python/platform/numpy/pandas/numba`；未记录 `scipy / scikit-learn / cvxpy`。

**影响**：组合优化（`estimate_cov` 的 LedoitWolf、`cvxpy` 求解、`scipy` 数值）跨机器可能产生不同权重，但 manifest 无法归因；与 `input_fingerprint` 的“可复现”承诺存在缺口。

**建议**：环境块补 `scipy/sklearn/cvxpy` 版本（及 `cvxpy` solver 名称），并在结果层或 manifest 标注求解器。

---

## 4. 强项复核

初版 §1 五条强项**全部成立**，复核无异议：

1. 偏差声明显式化（`validation.py` 三 false + 五 limitation）——成立。
2. 前视治理（`next_day_tradable_mode` 默认 `ignored`，oracle 才 `shift(-1)`）——成立；全仓 `shift(-1)` 仅 `universe_filter_clean.py:291`（受 L494-495 守卫）与 `core/oos.py:258`（次日收益，预期）。
3. 费用口径统一（V2 两条买入路径共用 `estimate_buy_cash`）——成立。
4. 可复现证据链（manifest/golden/场景/lookahead/trace）——成立；但 A-21 表明环境块不完整，属可改进项，不否定整体。
5. 架构契约机械可验（import-linter 3 kept + mypy 17 目录 + arch-check）——成立。

另复核了两项初版未列但可能被误判的点：

- **V3 指标口径**：`_metrics_kernel` 与 `core.metrics` 同为 `ddof=0`、`252/N`、含初始锚点的回撤，**无跨引擎口径分裂**，不构成新缺陷。
- **WS 快照现金**：`cash -= entry.amount + entry.fee` 对 fill/fee/corporate_action/cash_adjust 均正确，**现金不是缺陷**；缺陷仅在持仓（A-20）。

---

## 5. 修订后的汇总（21 项）

| ID | 修订后级别 | 事项 | 相对初版 |
|---|---|---|---|
| A-01 | **P1** | V3 成交语义 + 结果免责声明 | 维持（加限定） |
| A-02 | **P1** | 守护线程容错 + 存活监控 + readiness | 维持 |
| A-03 | **P1** | 打包声明 + 安装态 CI | 维持（强化） |
| A-04 | P2 | 依赖分层 / 死依赖清理 | **降级** |
| A-05 | P2 | 服务配置贯通 | 维持 |
| A-06 | P3 | `stream_pending` 上限 | **降级** |
| A-07 | P2 | 只读权益估值 | 维持（拆分 A-20） |
| A-08 | P2 | 订单广播 gap 语义 | 维持 |
| A-09 | P2 | `broadcast-pause` 生效语义 | 维持 |
| A-10 | P2 | 默认密钥 fail-fast | 维持（修正长度） |
| A-11 | P2 | 写者 `.lock` stale 恢复 | 维持 |
| A-12 | P2 | 心跳解析容错 | 维持 |
| A-13 | P3 | 基准 / 多重检验 / 研究水印 | **降级** |
| A-14 | P3 | 死配置清理 | 维持 |
| A-15 | P3 | 指纹稳定化（含 dirty） | 维持（扩展） |
| A-16 | P3 | 数据栈收敛（两套栈） | 维持（修正事实） |
| A-17 | P3 | CI 门禁补齐（black/覆盖率） | 维持（修正口径） |
| A-18 | P3 | 产物路径环境化 | 维持 |
| A-19 | P3 | Redis 前缀环境化 | 维持 |
| A-20 | P2 | 快照持仓忽略 corporate_action | **新增** |
| A-21 | P3 | manifest 环境缺 scipy/sklearn/cvxpy | **新增** |

**计数**：**3 P1 / 9 P2 / 9 P3 = 21 项**。

> **终审后（2026-12-04）**：**3 P1 / 10 P2 / 10 P3 = 23 项**（新增 A-22/A-23，A-01 措辞修正），见 [终审文件](REVIEW_framework_audit_final_2026-12-04.md)。

---

## 6. 对初版文档的修订建议

1. 头部结论改为「初版 4/9/6；独立复核后 3/9/9（21 项）」，并链接本复核。
2. A-04 从 P1 段移入 P2；A-06/A-13 移入 P3；A-10/A-16/A-17 修正文字。
3. 新增 A-20/A-21；A-07 只保留权益估值，持仓问题指向 A-20。
4. PROGRESS §1.4.1 以本复核的 21 项为准；§3.120 补复核记录。
5. 整改顺序：A-01a + A-02 + A-03 为第一优先；A-04 与 A-03 合批；A-20 与 A-07 合批；A-21 随 manifest 小批。

---

## 7. 复核边界

- 本复核为 **E3 静态读码 + E1 既有门禁读数**；未新增 E2 运行时探针。A-01/A-02/A-08/A-11/A-20 在修复前须补 E2 复现。终审阶段已补 1 条 E2 探针（指纹路径敏感性，见终审 §3.2）。
- 未覆盖：性能与内存、优化器数值精度、`agents/` 行为、Web UI 交互、真实 Redis/CTP 环境、数据供应商合约。
- 行号绑定 `916825a`；后续提交可能漂移。

---

## 8. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-04 | 初版：独立复核 19 条；维持 13 / 降级 3 / 修正 3；新增 A-20/A-21；修订后 3 P1 / 9 P2 / 9 P3 |
| 2026-12-04 | 终审：确认 20 / 修正 1（A-01 覆盖措辞）/ 升级 0 / 新增 A-22、A-23；终审后 3 P1 / 10 P2 / 10 P3（23 项），见 [终审文件](REVIEW_framework_audit_final_2026-12-04.md) |
