# CHECKLIST — A-14 + A-18 + A-19：死配置清理 / 运行产物路径环境化 / Redis 键前缀环境化

> **批次**：A-14 + A-18 + A-19（P3×3 合批；终审整改顺序的「P3 配置组」）
> **日期**：2026-12-09
> **状态**：**Step 7-10 审查验收完成**（Step 8 一致性复审全落回见 §10；Step 9 TDD 落码红→绿见 §4-§6；Step 10 门禁独立重跑全绿 + RULE-5 **PASS-WITH-COMMENTS** 0 P1/0 P2/3 P3 全落回 + ADD 四阶段 PASS + 取证矩阵回填，见 §11-§12）→ **提交就绪**（83/86，剩 D10/C9/DOC4 属 docs 关闭提交）。
> **上游**：[RESEARCH](RESEARCH_a_14_a_18_a_19_config_and_namespace.md)（Step 2 复审 **PASS-WITH-COMMENTS** 0 P1/2 P2/3 P3 全落回，F4 8/8）/ [DESIGN](DESIGN_a_14_a_18_a_19_config_and_namespace.md)（Step 4 两轮闭环：第 1 轮 PASS-WITH-COMMENTS 0 P1/1 P2/4 P3 + 第 2 轮单点 PASS；§12.4 承接 Step 6 机制更正）/ [IMPL](IMPL_a_14_a_18_a_19_config_and_namespace.md)（Step 5 方案 + Step 6 两轮：第 1 轮 **FAIL** 1 P1/5 P3 → `mode="before"` 重写 → 第 2 轮 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回，§10.1）
> **基线（`c8fdfbd`，2026-12-09 实测）**：collect **1874**；全量 **1873 passed + 1 skipped**；mypy **169 files 0**；black **362**；lint-imports **3 kept**；`uv lock --check` exit 0；回归子集基线：a05 文件 **8** / p060b_trading_worker **5** / p055_runtime **8** / a02_thread_resilience **14** / `-k golden` **25**。
> **目标终态**：collect **1892**（+18）；全量 **1891 passed + 1 skipped**；mypy **169·0**；black **363**；lint 3 kept；lock exit 0；本批 **18/18**。

---

## 1. DoR（进入 Step 7 前置）

- [x] **R1** 四文档链齐全且引用链完整：RESEARCH（§2 C-* 21 条 / §3 E2 / §4 T1×7+T2×1 / §5 M / §6 D / §8 U-O）→ DESIGN（D1-D7 / I-1..I-8 / INV-1..INV-8 / 18 例）→ IMPL（C1-C9 / I-1..I-15 / S0-S4 / G1-G7 / §12 低效排除）→ CHECKLIST（本文件回链三文档）。**证据**：四文件存在 + 表头三链接 + RESEARCH/DESIGN/IMPL 头部互引。
- [x] **R2** RESEARCH Step 2 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 3 P3 + 1 登记）→ 全落回；引用核验 8/8 实抓命中；锚点 19/19 hit；机械判据 3/3 清零。**证据**：RESEARCH §10。
- [x] **R3** DESIGN Step 4 两轮闭环：第 1 轮 **PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 4 P3）→ getattr 防御方案落定 → 第 2 轮单点 **PASS**；归因扭曲未发现；红态 18/18 成立。**证据**：DESIGN §12.1-12.3。
- [x] **R4** Step 6 两轮闭环：第 1 轮 **FAIL**（**1 P1** / 5 P3——`mode="after"`+`model_copy` 在 pydantic 2.13.4 实测不生效）→ 改 **`mode="before"`** 输入 dict 派生 + 全链同步 → 第 2 轮 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 4 P3）→ 放行；P3-d None 守卫已落。**证据**：IMPL §10.1、DESIGN §12.4。
- [x] **R5** 无未决 P1/P2；U-1..U-4 已裁决（D1-D4）；O-1..O-9 均登记（不扩围/延后）。**证据**：DESIGN §2/§9、IMPL §9。
- [x] **R6** 基线读数与 E2 探针入档：collect **1874** 实测（2026-12-09）；E2 探针 **19/19 OK / exit 0**（`%TEMP%\a14_a18_a19_probe\probe.py`）；回归子集精确计数（a05 8 / p060b 5 / p055 8 / a02 14 / golden 25）实测。**证据**：本文件表头、RESEARCH §3。
- [x] **R7** 落码前基线与改动面：`c8fdfbd`；生产 7 文件（core/config、services/config、trading_worker、outbox_relay、api_worker、market_gateway + tests/_scenarios_builder 属测试面）；测试 3 文件（1 新增 + 2 适配）；文档 C9；无其他生产文件。**证据**：IMPL §2.2。
- [x] **R8** 新测试文件 `tests/test_a14_a18_a19_config_namespace.py` 命名无冲突（grep = 0）；新增符号全部在测试文件内，不污染生产命名空间。**证据**：`Grep`（2026-12-09）= 0。
- [x] **R9** S1 红态 18/18 预测逐用例成立（Step 4 复审实证无意外 PASS；T-A19-04 先断言合法值防 `extra_forbidden` 误绿）；S2 原子落码顺序：C3（config.py）先于 C4-C7（消费属性），IMPL §5 已写明。**证据**：IMPL §5、DESIGN §5。

---

## 2. DoD（批次关闭条件）

- [x] **D1** A-14：`BacktestConfig` 三字段删除、`enable_cache` 保留；kwargs 构造 `TypeError`；`create_from_dict` 对已删键静默忽略。**DoD**：T-A14-01/02 通过（S2 实测）。
- [x] **D2** A-18：三 Path 字段默认逐字（`events.jsonl`/`orders.csv`/`safety_state.json`）；`P054_EVENT_LOG_PATH`/`P054_SAFETY_STATE_PATH`/`P054_ORDERS_CSV_PATH` 生效。**DoD**：T-A18-01/02 通过。
- [x] **D3** A-18 旧 `P054_ORDER_CSV` 兼容：新 env > 旧 env > 默认；空串视为未设。**DoD**：T-A18-03/04 通过。
- [x] **D4** A-18 装配：`trading_worker.main` 三处改 settings；`_build_gate(event_log, *, settings)` 读 `safety_state_path`。**DoD**：T-A18-05/06 通过。
- [x] **D5** A-19 默认逐字：`namespace="p054"` 时六键 + 四属性与基线字符串完全一致。**DoD**：T-A19-01 通过 + A-05 回归 8 passed（Step 10 复跑同值）。
- [x] **D6** A-19 派生：`namespace != "p054"` 时六键派生（含 `stage:dep01` 多段）；显式覆盖优先（含 legacy 等值边界）。**DoD**：T-A19-02/03/04 通过。
- [x] **D7** A-19 非法值 fail-fast：空串/空白/首尾冒号/双冒号/None → `ValidationError`；`ServiceSettings` 派生与 TLS/密钥校验共存。**DoD**：T-A19-04 通过。
- [x] **D8** A-19 接线：ticket prefix、heartbeat reader、`Heartbeat`、`ConsumerLoop`、market channel 全部经 settings/property；显式 `beat_once(key=)`/`run(heartbeat_key=)` 兼容。**DoD**：T-A19-05..10 通过 + T-B12a 回归。
- [x] **D9** 兼容不回归：A-05 默认锁零改动、鸭子 fixture 零改动（getattr 防御）、2 处 monkeypatch 仅签名适配。**DoD**：T-R1..T-R4 全绿（Step 10 复跑 34+1 / golden 25）。
- [ ] **D10** 门禁 G1-G7 达目标读数；C9 文档同步完成。**DoD**：§5/§7 全勾。（G1-G7 已达，剩 DOC4/C9 收口——docs 关闭提交时勾选）

---

## 3. 改动验收（C1-C9）

- [x] **C1** `core/config.py`：L509/L510/L512 三行删除；L508 注释改写为「仅保留有消费点的缓存开关」；`enable_cache` 保留。**DoR**：IMPL §3.1；**DoD**：T-A14-01 + 读回。
- [x] **C2** `tests/_scenarios_builder.py`：L119 `enable_parallel=False,` 删除；`enable_cache=False` 保留。**DoR**：IMPL §1 C2；**DoD**：T-A14-02 + 场景构建回归。
- [x] **C3a** `services/config.py` import：+`re`、`typing` 行 +`Any`（普通 import 先于 from-import）。**DoR**：IMPL §3.2 I-1；**DoD**：mypy/black。
- [x] **C3b** 四字段新增：`event_log_path`/`orders_csv_path`/`safety_state_path`/`namespace`，默认逐字。**DoR**：IMPL I-3；**DoD**：T-A18-01、T-A19-01。
- [x] **C3c** 校验与派生：`_NAMESPACE_PATTERN`/`_LEGACY_KEY_DEFAULTS`；`_validate_namespace`；`_apply_namespace(mode="before")`（含 `isinstance(namespace, str)` None 守卫、`{**updates, **data}` 显式优先）。**DoR**：IMPL I-4；**DoD**：T-A19-02/03/04。
- [x] **C3d** 四属性 + `from_env` fallback：`ticket_prefix`/三类心跳键；`orders_csv_path` 旧 env fallback（空串跳过）。**DoR**：IMPL I-5/I-6；**DoD**：T-A19-01/06、T-A18-03/04。
- [x] **C4a** `trading_worker.main`：`EventLog(log_path=settings.event_log_path)`、`TerminalChannelAdapter(settings.orders_csv_path)`、`_build_gate(event_log, settings=settings)`、`Heartbeat(heartbeat_key=...)` 四处接线。**DoR**：IMPL I-7；**DoD**：T-A18-06。
- [x] **C4b** `assemble` 向 `ConsumerLoop` 传 `heartbeat_key`（settings is None 分支字面量逐字）。**DoR**：IMPL I-8；**DoD**：T-A19-09 + 读回。
- [x] **C4c** `_build_gate(event_log, *, settings: LoopSettings)` 签名 + `SafetyStateStore(settings.safety_state_path)`。**DoR**：IMPL I-9；**DoD**：T-A18-05。
- [x] **C4d** `Heartbeat.__init__` +`heartbeat_key`（默认 `p054:trading:heartbeat`）；`beat_once(key: str | None = None)` 实例键解析、显式覆盖生效。**DoR**：IMPL I-10；**DoD**：T-A19-08 + T-B12a。
- [x] **C5** `ConsumerLoop.__init__` +`heartbeat_key`；`run(heartbeat_key=None)` resolved 解析。**DoR**：IMPL I-11；**DoD**：T-A19-09 + T-R3。
- [x] **C6a** `api_worker`：`RedisTicketStore(..., prefix=settings.ticket_prefix)`。**DoR**：IMPL I-12；**DoD**：T-A19-06。
- [x] **C6b** `api_worker` 心跳三行 `getattr` 防御（fallback 与属性输出逐字一致）。**DoR**：IMPL I-13；**DoD**：T-A19-07 + T-R3。
- [x] **C7a** `market_gateway.main` 构造 `LoopSettings.from_env()` 并下传 `_build_from_env(settings=...)`/`run_embedded(settings=...)`。**DoR**：IMPL I-14；**DoD**：T-A19-10 + 读回。
- [x] **C7b** `run_embedded` 两处 `serve` 传 `heartbeat_key`（settings None 时字面量 fallback）。**DoR**：IMPL I-15；**DoD**：读回 + T-R2。
- [x] **C8a** 新增 `tests/test_a14_a18_a19_config_namespace.py` **18 例**（T-A14×2 / T-A18×6 / T-A19×10）。**DoR**：IMPL §3.8；**DoD**：S2 18 passed。
- [x] **C8b** 2 处既有 monkeypatch 签名适配：`test_a02 L493` / `test_p060b L96` → `lambda event_log, **kwargs: object()`。**DoR**：IMPL §3.7；**DoD**：两文件全绿。
- [ ] **C9** 文档同步：CHANGELOG 一条；`DESIGN_p054` §3.8 补 4 字段 + namespace；PROGRESS 台账。**DoR**：IMPL C9；**DoD**：§7 DOC1-DOC4。（DOC1-DOC3 完成，DOC4 待 docs 关闭提交）

---

## 4. 测试/契约验收（18 例 + 4 回归）

- [x] **T-A14-01** 三字段 `hasattr` False + `enable_cache` True。**DoD**：S2 通过。
- [x] **T-A14-02** `BacktestConfig(enable_parallel=False)` → `TypeError`；`create_from_dict` 已删键静默忽略。**DoD**：S2 通过。
- [x] **T-A18-01** 四路径默认逐字。**DoD**：S2 通过。
- [x] **T-A18-02** 三个新 env 生效。**DoD**：S2 通过。
- [x] **T-A18-03** 旧 `P054_ORDER_CSV` fallback。**DoD**：S2 通过。
- [x] **T-A18-04** 新 env 优先 + 旧 env 空串视为未设。**DoD**：S2 通过。
- [x] **T-A18-05** `_build_gate` 经 settings 取 safety 路径（打桩捕获）。**DoD**：S2 通过。
- [x] **T-A18-06** `main` 装配把路径传给 EventLog/adapter（捕获型 fake，14 项打桩）。**DoD**：S2 通过。
- [x] **T-A19-01** 默认六键 + 四属性逐字。**DoD**：S2 通过。
- [x] **T-A19-02** `namespace="stage"` 六键派生。**DoD**：S2 通过。
- [x] **T-A19-03** 显式覆盖优先 + legacy 等值边界保持。**DoD**：S2 通过。
- [x] **T-A19-04** 多段合法 + 6 组非法（含 None，Step 6 P3-d 边界）`ValidationError` + ServiceSettings 共存。**DoD**：S2 通过。（Step 10 P3-2 订正：落码为 for 循环 6 组，IMPL §3.8 源码块已同步）
- [x] **T-A19-05** `P054_NAMESPACE` 生效 + 显式字段优先。**DoD**：S2 通过。
- [x] **T-A19-06** ticket prefix 注入（`stage:ticket:tok`）。**DoD**：S2 通过。
- [x] **T-A19-07** heartbeat reader 读 stage 三键（含 snapshot）。**DoD**：S2 通过。
- [x] **T-A19-08** `Heartbeat` 写 stage 心跳 + 快照键；显式 `key=` 仍生效。**DoD**：S2 通过。
- [x] **T-A19-09** `ConsumerLoop` 写 stage consumer 心跳（membership 断言）。**DoD**：S2 通过。
- [x] **T-A19-10** `_build_from_env(settings=stage)` → `stage:market`。**DoD**：S2 通过。
- [x] **T-R1** `test_a05_service_config_wiring.py` **8 passed**（默认锁 INV-1）。**DoD**：S3 实测。
- [x] **T-R2** `test_p060b_trading_worker.py` **5 passed**（T-B12a/B10a/B11b）+ `test_p060b_bus_protocol.py`。**DoD**：S3 实测。
- [x] **T-R3** `test_p055_runtime.py` **8** + `test_a02_thread_resilience.py` **14**（鸭子 fixture / Heartbeat 构造兼容）。**DoD**：S3 实测。
- [x] **T-R4** `-k golden` **25**（零 diff）+ `-k p054`。**DoD**：S3/S4 实测。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 项 | 目标 | 基线（`c8fdfbd`，2026-12-09 实测） | 实测（Step 9 回填） | 状态 |
|---|---|---|---|---|---|
| **G1** | collect | **1892**（+18） | 1874（4.17s） | **1892**（4.22s，Step 9 复跑） | ✅ |
| **G2** | 本批定向 | **18 passed** | 文件不存在 | **18 passed / 0 failed**（0.77s） | ✅ |
| **G3** | 全量 | **1891 passed + 1 skipped** | 1873 + 1 skipped | **1891 passed + 1 skipped**（473.84s，exit 0） | ✅ |
| **G4** | mypy（CI 目标串） | **169 files 0** | 169·0 | **169 files, 0 errors** | ✅ |
| **G5** | black | **363 unchanged** | 362 | **363 unchanged**（10 个改动文件格式化后全仓复检） | ✅ |
| **G6** | lint-imports | **3 kept, 0 broken** | 3 kept | **3 kept, 0 broken** | ✅ |
| **G7** | `uv lock --check` | **exit 0** | exit 0 | **exit 0**（Resolved 124 packages） | ✅ |

> **S3 回归子集（Step 9）**：`test_a05_service_config_wiring.py` 8 + `test_p060b_trading_worker.py` 5 + `test_p055_runtime.py` 8 + `test_a02_thread_resilience.py` 14 = **34 passed + 1 skipped**（numba 模块级 `importorskip`）；`-k golden` **25 passed**（零重录）。
> **Step 10 独立重跑（2026-12-09）**：G1-G7 全部同值确认——18 passed（0.93s）/ 34+1 / golden 25 / collect **1892**（5.80s）/ mypy **169 files, 0 errors** / black **363 unchanged** / lint **3 kept, 0 broken** / lock **exit 0**；全量 **1891 passed + 1 skipped**（557.26s，exit 0）。

---

## 6. 红→绿证据（TDD；Step 9 执行）

| ID | 步骤 | 命令 | 目标读数 | 状态 |
|---|---|---|---|---|
| **F1** | S1 红（仅 C8a，未落实现） | `pytest tests/test_a14_a18_a19_config_namespace.py -q` | **18 failed / 0 passed**（逐用例红因见 IMPL §5） | ✅ **18 failed / 0 passed**（exit 1，红因与预测一致） |
| **F2** | S2 绿（落 C1-C7） | 同 F1 | **18 passed** | ✅ **18 passed / 0 failed**（exit 0，0.77s） |
| **F3** | S3 既有适配 + black | `pytest` 4 个回归文件 + `black` 7 文件 | 全绿 + black unchanged | ✅ 回归 **34 passed + 1 skipped** + golden **25 passed** + black **363 unchanged** |
| **F4** | S4 门禁 | §5 G1-G7 | 全绿 | ✅ **G1-G7 全达标**（读数见 §5） |

---

## 7. 文档同步验收（Step 9/10 时点）

- [x] **DOC1** `CHANGELOG.md` 新增一条：A-14 字段删除（kwargs TypeError + dict 静默忽略）；A-18 三个新 env + 旧 `P054_ORDER_CSV` 兼容（新优先）；A-19 `P054_NAMESPACE` 派生 + 非法 fail-fast + 切换=换键空间不迁移；门禁读数 + CHECKLIST 链接。**证据**：`[Unreleased] → ### Changed` 首条（2026-12-09）。
- [x] **DOC2** `docs/DESIGN_p054_service_layer.md` §3.8 配置块补 4 字段 + namespace 派生说明（其余既有行不动）。**证据**：配置块 +「A-18/A-19 增量」段各 1 处原位插入。
- [x] **DOC3** 批次四文档状态收口（RESEARCH/DESIGN/IMPL 表头状态与下游链接；DESIGN_p054 如涉及其它口径按实测回写）。**证据**：RESEARCH 下游链 / DESIGN 状态 / IMPL 状态 / 本 CHECKLIST 状态行均回写至 Step 9 实测。
- [ ] **DOC4** `docs/PROGRESS.md`：§1.4.1 三行翻 done（定点编辑，禁 replace_all）+ §3.155 Step 7-10 记录 + 批次关闭。**部分完成**：§1.4.1 三行已更新为 Step 1-9 完成（仍 in-progress）+ §3.155 Step 9 记录已回填；翻 done 与批次关闭待 Step 10。

---

## 8. 红线（违反即退回）

- [x] **X1** 默认逐字不变：`namespace="p054"` 六键 + 四路径 + 票据/心跳键与基线完全一致（INV-1/INV-2）。**证据**：T-A19-01 + a05 回归 8 passed + RULE-5 复审员对照 `git show c8fdfbd` 逐字核对。
- [x] **X2** `core/config_v2.py` 零改动（INV-6，`git diff --stat` = 0）。**证据**：主会话 + RULE-5 复审员双跑 `git diff --stat` 均空。
- [x] **X3** `core/event_log.py` 默认 `data/events.jsonl` 不动（INV-5/O-2）。**证据**：`git diff --stat` 空；弱守护备注（Step 10 P3-3）：EventLog 默认值无直接断言，靠零改动机械核验 + T-A18-01（LoopSettings 半边）兜底。
- [x] **X4** `settings is None` 的 p054 fallback 逐字保留（INV-4：ws_routes/api/trading_worker L52/L77/L79）。**证据**：grep 实测 trading_worker L52/L77/L79 fallback + L82 心跳 fallback 逐字在位；弱守护备注（Step 10 P3-3）：无直接断言，靠零改动 + 回归子集（p060b 5 / p055 8）兜底。
- [x] **X5** 2 处既有测试仅签名适配，不得放宽任何既有断言；其余测试零改动（鸭子 fixture 靠 getattr 防御）。**证据**：`git diff` 两文件各恰 1 行（lambda + `**kwargs`），RULE-5 复审员独立核验。
- [x] **X6** 零新增依赖、零新增生产模块、零数据迁移；`scripts/p055_bench_e2e.py` 不改（O-8）。**证据**：`git diff --stat` pyproject.toml/uv.lock/bench 全空；git status 恰 12 M + 5 ??。

---

## 9. 未决与承接登记

| ID | 状态 | 说明 |
|---|---|---|
| **U-1** | 已裁决（D1） | 不删 `config_v2.py` 三字段（冻结边界）；后续配置层统一处理 |
| **U-2** | 已裁决（D3） | 新字段优先 + 旧 `P054_ORDER_CSV` fallback；不设弃用窗口 |
| **U-3** | 已裁决（D4 + Step 6 P1-1） | `mode="before"` 输入 dict 派生 + 属性出口（after/model_copy 实测不可用） |
| **U-4** | 已裁决（D2） | 不修 `EventLog` 默认值；O-2 登记双口径 |
| **O-1** | 登记 | `config_v2.py` 三字段冻结保留 |
| **O-2** | 登记 | `EventLog` 默认 `data/events.jsonl` vs 服务层 `events.jsonl` 双口径 |
| **O-3** | 登记 | `agents/multi_strategy_engine.py` 的 multiprocessing 不属 A-14 |
| **O-4** | 已纳入 C7 | `P054_MARKET_CHANNEL` 裸读收敛到 settings（无 settings 旧 env 分支保留） |
| **O-5** | 登记 | 审计原文锚点漂移，本批引用实测行号 |
| **O-6** | 登记 | `P054_MARKET_HEARTBEAT_TTL_SECONDS` 仍为裸 env（TTL 面） |
| **O-7** | 登记 | `consumer_name` 不随 namespace 派生（组内名称） |
| **O-8** | 登记 | `scripts/p055_bench_e2e.py` 三处键字面量限默认命名空间 |
| **O-9** | 登记 | 新 env 空串 → `Path("")`，与既有 `P054_SQLITE_PATH=""` 同模式 |

> **Step 6 关键修正承接**：P1-1（after→before 机制）已全链落回（IMPL I-4 / DESIGN D4 + §12.4）；P3-d None 守卫（`isinstance(namespace, str)`）已写入 I-4。落码时不得回退为 `mode="after"` + `model_copy`。

---

## 10. Step 8 四文档一致性复审（2026-12-09，独立 agent 只读）

- [x] **S8-1** 判定 **PASS-WITH-COMMENTS**（0 P1 / **3 P2** / 6 P3）→ 全落回 → 机械判据复验达标，放行 Step 9。六主线读数：
  - **A 编号连续**：RESEARCH C-A14×6/C-A18×8/C-A19×7/U×4/O×5/R×8/探针 19；DESIGN D7/INV8/R8/O9/I8/T18；IMPL C9/I15/F8/T-R4/G7；CHECKLIST 79+13+6=**98 算术复核成立**（9+10+17+22+7+4+4+6=79）；跨文档引用（R2→RESEARCH §10 / R3→DESIGN §12 / R4→IMPL §10.1）全部存在相符。✅
  - **B 读数同值**：collect 1874/1892（RESEARCH 1888±2 早期预估差异已披露）、全量 1873+1/1891+1、mypy 169·0、black 362→363、lint 3、lock 0、探针 19/19、测试 18 例、红态 18/18、pydantic 2.13.4 + before 口径——四文档+PROGRESS 同值 ✅。
  - **C 时序无超前**：RESEARCH「1-2」/DESIGN「3-4」/IMPL「5-6」/CHECKLIST「7」成链；「已落码」grep 全链 **0**；CHECKLIST §2-§8 空 checkbox + §5 待回填；U 已裁决三文档一致。✅
  - **D 锚点抽查**：**38/38 hit**（含 DESIGN I-2 vs IMPL I-4 代码块 diff 逐字一致——仅注释措辞形式级差异）。✅
  - **E 链接**：24 个链接目标全存在；行号锚内容吻合抽查 8 处全 hit。✅
  - **F E3 事实回归**：**20/20 成立**（三字段/enable_cache 消费/裸读点/getattr 现状/SafetyGate/type:ignore/consumer_group/SimpleNamespace 缺失面/Heartbeat 7 构造点/RedisTicketStore 唯一构造 grep=1 等）。✅
- **发现与落回**：**P2-1** U-3 机制表述残留（DESIGN §9 L436 + 表头 L9 旧 after 口径）→ 两处改 before 口径 + §12.4 指针（IMPL §9 经 grep 复核无 U-3 逐条残留，复审指认该处不成立——如实记录）；**P2-2** IMPL T-R1 目标「11 passed」为 `-k a05` 口径与文件命令（8 用例）混用 → 改 **8 passed** 并注口径差异；**P2-3** DESIGN §1 C4/C6 行数预估（+12/−8、+3/−3）与 IMPL（+14/−8、+6/−3）漂移 → 对齐。P3×6：F-5 改写（P3-1）/ RESEARCH §10.4 描述行计数 2→3（P3-2）/ RESEARCH 冻结期 model_copy 表述属预期时序不修（P3-3）/ C1 口径 −3/+1 补注（P3-4）/ golden 25 已由 Step 7 collect-only 实测覆盖（P3-5，闭环）/ PROGRESS §3.155 L4212 时序台账不修（P3-6，链条完整）。
- **机械判据复验（落回后）**：IMPL `grep "11 passed"` = **0**；DESIGN model_copy 残留仅更正记录/技术事实陈述（§9 区域 L436 为更正口径）；DESIGN C4/C6 与 IMPL 同值。三项达标，**放行 Step 9**。

---

## 11. ADD 取证矩阵（Step 10，RULE-5 复审员独立执行）

- [x] **ADD-1** 设计意图 → 落码映射（D1-D7 ↔ C1-C9）：全落码、无越界（§11.1 Phase 1）。
- [x] **ADD-2** 落码 → 测试覆盖（INV-1..INV-8 ↔ 18 例）：INV-1→T-A19-01 / INV-2→T-A18-01 / INV-3→T-A19-03 / INV-4→T-R3（间接）+ X4 机械核验 / INV-5→T-A18-01（LoopSettings 半边）+ X3 机械核验 / INV-6→机械判据 / INV-7→T-R4 / INV-8→G1-G7。
- [x] **ADD-3** 测试 → 门禁证据（G1-G7 实测，Step 10 独立重跑同值）：见 §11.2。
- [x] **ADD-4** 偏离与残留登记：P3-1（IMPL I-2 注释旧口径，已修）/ P3-2（T-A19-04 落码循环 6 组 vs 文档 parametrize 5 组，源码块已同步）/ P3-3（INV-4/INV-5 弱守护备注，§8 注明）；无未登记的实现-设计偏离。

### 11.1 ADD 四阶段结论

| 阶段 | 结论 | 要点 |
|---|---|---|
| Phase 1 完整性（design→code） | **PASS** | D1↔C1（三字段删除 + 注释替换实证）、D2↔I-7..I-9、D3↔I-6（from_env fallback config.py L101-104）、D4↔I-2/I-4/I-5（L12-22/64-87/107-121）、D5↔C4-C7、D6↔校验+默认、D7↔2 行适配；C8 18 例实存、C9 文档 diff 实核；无越界改动 |
| Phase 2 忠实度（双向） | **PASS**（2 P3 已修） | I-4 校验器 / I-5→I-6 fallback / I-12·I-13 api_worker / I-14·I-15 market_gateway 与落码逐字一致；偏离仅 P3-1/P3-2 文档级，已同步 |
| Phase 3 必要性（code→design） | **PASS** | 12 文件 diff 逐行过目，每行均对应 D1-D7 / I-1..I-15 / C8-C9，无设计依据外的行 |
| Phase 4 语义（意图层） | **PASS** | 对照 `git show c8fdfbd` 逐字核对：六键 + 四路径 + Heartbeat/ConsumerLoop 默认与基线完全一致；复审员独立复跑 18+8 passed；`P054_ORDER_CSV` 裸读迁 from_env 生产语义等价（D3 设计内） |

### 11.2 取证矩阵（RULE-6：证据分级 × 覆盖项 × 诚实结果）

| 取证手段（等级） | 覆盖项 | 结果 |
|---|---|---|
| pytest 本批/回归/golden/collect 独立重跑（E1，主会话 Step 10） | G1/G2 / T-R1..T-R4 / D1-D9 | ✅ 18 passed（0.93s）/ **34 passed + 1 skipped** / 25 passed / **1892 collected**（5.80s） |
| pytest 全量（E1，主会话 Step 10 后台重跑） | G3 | ✅ **1891 passed + 1 skipped**（557.26s，exit 0） |
| mypy CI 全串（E1） | G4 | ✅ 169 files, 0 errors |
| black / lint-imports / uv lock（E1） | G5/G6/G7 | ✅ 363 unchanged / 3 kept, 0 broken / exit 0（Resolved 124 packages） |
| `git diff c8fdfbd` 逐行读码（E3 @工作树，RULE-5 复审员） | I-1..I-15 / D1-D7 / Phase 1-3 | ✅ 12 文件逐项命中，无越界 |
| S1 红态原始读数（历史 E1，IMPL §5 / 本文件 F1） | R9 / F5 先失败记录 | ✅ 18 failed / 0 passed 逐用例命中（不可重放——落码后基线已变，引原始记录非降级） |
| E2 探针（`%TEMP%\a14_a18_a19_probe\probe.py` 19/19 OK，exit 0） | R6 / C-A14/C-A18/C-A19 事实面 | ✅ Test-Path True，可重放 |
| 运行时派生边界最小模型（E2，RULE-5 复审员 python 实测） | D4/D6/D7 对抗抽查 | ✅ 非法 6/6 ValidationError（含 None）；显式 legacy 键 + 非默认 namespace 时显式值保留、余键派生（`{**updates, **data}` 次序正确）；ServiceSettings 子类 before 派生 + after TLS 共存；from_env raw str→Path、旧 env 空串→默认；空 dict 全默认 |
| 红线机械核验 `git diff --stat`（E1，主会话 + 复审员双跑） | X2/X3/X6 / X5 / X4 | ✅ config_v2/event_log/pyproject/uv.lock/bench 五文件零 diff；2 处测试适配仅 lambda 签名；trading_worker settings-None fallback L52/L77/L79 + 心跳默认逐字在位 |
| DOC 回写锚点 + 读数一致（E3） | DOC1-DOC3 | ✅ CHANGELOG 首条读数与 §5/§6 同值；DESIGN_p054 §3.8 两处原位插入；旧口径残留 grep = 0（Step 6 P1-1 订正后） |
| 敏感信息/残留物扫描（E4，扫描范围：12 M + 5 ?? 全部 diff 新增行长字面量 + git status 枚举） | 提交就绪性 | **发现 0 项**（命中均为公开默认键 `p054:*` 字面量，非敏感；探针均在仓外 `%TEMP%`） |

> 无「高等级可得却绑低等级」静默降级；零发现项均声明扫描范围（RULE-6c）。

---

## 12. RULE-5 异构复审（Step 10 执行）

- [x] **RULE-5** 独立 agent 只读复审（P1/P2/P3 清单 + 处置记录）。**读数**：见下表。

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| RULE-5 复审（独立 agent 只读，2026-12-09；复审员独立会话——基座异质性按平台默认如实登记） | ADD 四阶段（§11.1）+ ADD-2 不变量映射 + 门禁 8 条独立复跑（复审员自跑 18+8 例）+ 红线机械核验（`git diff --stat` 五文件零 diff / 2 处适配仅签名）+ 对抗式抽查（派生边界 / 子类继承 / from_env / 显式优先 / 合并次序）+ 提交就绪性（12 M + 5 ??、CHANGELOG 读数一致） | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **3 P3**，可提交） | **P3-1** IMPL §3.2 I-2 注释残留「仍等于 legacy 默认值」旧口径 → 对齐落码「未显式传入」（已修）；**P3-2** IMPL §3.8 T-A19-04 源码块为 parametrize 5 组旧形态、落码为循环 6 组（含 None，Step 6 P3-d）→ 源码块同步 + §4 行订正（已修）；**P3-3** INV-4/INV-5 弱守护备注（fallback 字面量与 EventLog 默认值无直接断言，靠零改动 + 回归子集 + X3/X4 机械核验兜底）→ §8 勾选注明（已注）。全量读数 Step 10 重跑 **1891+1（557.26s）** 确认后提交 |

---

## 13. 统计

- **验收项 79 条**：DoR 9（已验收 9/9）+ DoD 10 + 改动 17 + 测试 22 + 门禁 7 + 红绿 4 + 文档同步 4 + 红线 6。
- **承接登记 13 条**：U-1..U-4（4，已裁决）+ O-1..O-9（9）。

> **Step 10 复盘计数（2026-12-09，feat 提交前）**：§3 实为 **18 行**（C3a-d / C4a-d 细分），原记录 17 为差一登记——checkbox 总数实际 **86**（80 验收 + 6 占位）。Step 10 feat 前已验收 **83/86**（剩 D10 / C9 / DOC4 属 docs 关闭提交），批次关闭定稿 86/86。
- **Step 8-10 占位 6 条**：S8-1 + ADD×4 + RULE-5。
- **合计 98 条**；创建时已验收 **13**（DoR 9 + U 裁决 4），待 Step 8/9/10 **85**（其中验收项 70 + O 登记 9 + 占位 6）。
