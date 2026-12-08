# CHECKLIST — A-08 + A-09 + A-12：服务层静默降级

> **批次**：A-08 + A-09 + A-12（P2×3 合批，「静默降级三连」；终审 §6 整改顺序完成后 P2 残差首组）
> **日期**：2026-12-08
> **状态**：**批次关闭（Step 1-10 完成）**：feat `bedda40`（11 files +1626/−14）+ CI run `48031860247` 五 job 全绿 + docs 关闭提交；验收定稿 **71/71**；复审链五轮全闭环（RESEARCH 1 P1 / DESIGN 2 P1+5 P2 / 落码 / 一致性 2 P2 / RULE-5，P1/P2 全程清零）。
> **上游**：[RESEARCH](RESEARCH_a_08_a_09_a_12_silent_degradation.md)（Step 2 两轮闭环：0 P2/1 P1/7 P3 → 全落回 → 第 2 轮 PASS）/ [DESIGN](DESIGN_a_08_a_09_a_12_silent_degradation.md)（Step 4 两轮闭环：第 1 轮 FAIL 2 P1/5 P2/6 P3 → 全落回 → 第 2 轮 PASS-WITH-COMMENTS）/ [IMPL](IMPL_a_08_a_09_a_12_silent_degradation.md)（Step 6 两轮闭环：PASS 0 P1/0 P2/3 P3 → PASS-WITH-COMMENTS P3-4 已处置）
> **基线**：`0f8774c`；collect **1849**；全量 **1848 passed + 1 skipped**；mypy **169 files 0**；black **360**；lint-imports **3 kept**；`uv lock --check` exit 0。
> **目标终态**：collect **1863**（+14）；全量 **1862 passed + 1 skipped**；mypy **169·0**；black **361**；lint/lock 不变；目标测试文件 **14/14**。

---

## 1. DoR（进入 Step 7 前置）

- [x] **R1** 四文档链齐全且引用链完整：RESEARCH（C-A08-01..06 / C-A09-01..04 / C-A12-01..05 / P1a-d/P2/P3a-c / R1-R5）→ DESIGN（D1-D7 / INV-A08-1..7 / I-1..I-9 / §6 14 例）→ IMPL（C1-C5 / §3 落码 / S0-S4 / F-1..F-7）→ CHECKLIST（本文件回链三文档）。**证据**：四文件存在 + 链式互引 + 本文件表头三链接。
- [x] **R2** RESEARCH Step 2 复审闭环：第 1 轮 PASS-WITH-COMMENTS（0 P2/**1 P1**/7 P3）→ 第 2 轮落位核验 PASS（0/0/0）。**证据**：RESEARCH §10。
- [x] **R3** DESIGN Step 4 复审闭环：第 1 轮 **FAIL**（**2 P1**/5 P2/6 P3）→ 全部落回 → 第 2 轮 **PASS-WITH-COMMENTS**（0 P1/0 P2/2 P3 连带项已处置）。**证据**：DESIGN §11。
- [x] **R4** IMPL/落码 Step 6 复审闭环：第 1 轮 **PASS**（0 P1/0 P2/3 P3）→ 第 2 轮 **PASS-WITH-COMMENTS**（0 P1/0 P2/1 P3，P3-4 已即时同步）。**证据**：IMPL §10。
- [x] **R5** 无未决 P1/P2；U-1..U-4 已在 DESIGN §10 定稿（D1/D2/D6/D5 裁决）；O-1..O-6 均登记（不扩围/延后）。**证据**：DESIGN §10、IMPL §9。
- [x] **R6** 基线读数与 E2 探针已入档：基线见表头；E2 P1a-d/P2/P3a-c 读数见 RESEARCH §3（8/8 复现，Step 2 复审重放一致）。**证据**：RESEARCH §3/§10。
- [x] **R7** 落码前代码基线 `0f8774c`；改动面 = 三生产文件 + 新测试文件 + 四 docs，无其他生产文件。**证据**：`git status --short`（2026-12-08）。
- [x] **R8** 新测试文件 `tests/test_a08_a09_a12_silent_degradation.py` 命名无冲突；新增符号 `_SnapshotStore` / `_ReadyStore` / `_RecordingBus` / `_RecordingPublisher` / `_reader` 均在测试文件内（不污染生产命名空间）。**证据**：文件读码 + `git status`。
- [x] **R9** Step 6 落码 TDD 红→绿证据完整：S1 **12 failed / 2 passed**（逐用例命中 IMPL §5）→ S2 **14 passed**。**证据**：IMPL §10 / 本文件 §6。

---

## 2. DoD（批次关闭条件）

- [x] **D1** A-08①：满队列丢弃时记录连接级 gap 区间（min/max 合并），下一个可写时机先于 delta 补发 `{"type":"gap","from_seq","to_seq"}`。DoR：C1a/C1c；DoD：T-A08-01/02/03 通过。
- [x] **D2** A-08②：`ConnectionHub.dropped_orders` 逐连接逐丢弃 +1；既有队列内容与 `last_seq` 不受影响。DoR：C1b/C1c；DoD：T-A08-01/06 通过。
- [x] **D3** A-08③：超时路径逐字节保持（`slow_since` → `closed` → `close_code=1013` → `slow_consumer` 帧 → `continue`）。DoR：C1c；DoD：T-A08-04 通过 + T-R1 零回归。
- [x] **D4** A-09①：`publisher=None` 且 `market_hub` 非空 → 本地 `set_paused` 生效；响应 `effective=="local"`。DoR：C2a；DoD：T-A09-01/02 通过。
- [x] **D5** A-09②：有 publisher 时 publish 载荷保持 `{"paused": bool}` 精确形状并同时本地同步；`effective=="published"`。DoR：C2a；DoD：T-A09-03 通过 + T-R3（f4）零回归。
- [x] **D6** A-12①：`_fresh` 非时间戳负载 `return False`（fail-closed）；数字 ts 语义与 `ready_staleness_seconds` 不变。DoR：C3；DoD：T-A12-01/02 通过。
- [x] **D7** A-12②：`heartbeat_parse_errors` 进程内累计（Redis 异常分支不清零）；readiness body 仅 >0 输出。DoR：C2b/C2c/C3；DoD：T-A12-03/04/05 通过。
- [x] **D8** 门禁不回归：collect **1863**、全量 **1862+1**、mypy **169·0**、black **361**、lint **3 kept**、`uv lock --check` exit 0（G1-G8 见 §5）。
- [x] **D9** 回退点完整可逆（IMPL §4）：三文件 `git checkout 0f8774c -- services/{ws_hub,api,api_worker}.py` + 删除新测试文件即回基线；无依赖/数据/持久化变更。
- [x] **D10** 文档同步（Step 9/10）：CHANGELOG 一条 + `DESIGN_p054` §3.6/L422/L430/D13 原位回写（零行号漂移）+ PROGRESS 收口，读数与实测一致（DOC1-DOC4 全勾）。**证据**：DOC1-DOC4 + RULE-5 文档一致性抽查。

---

## 3. 接口/改动验收（C1-C5）

- [x] **C1a** `services/ws_hub.py` `ConnectionState` +`gap_from`/`gap_to`（`int | None = None`）。**DoR**：IMPL §3.1 C1-a；**DoD**：读回一致（L23-L24）。
- [x] **C1b** `ConnectionHub.__init__` +`self.dropped_orders = 0`（紧随 `_latest` 之后）。**DoR**：IMPL C1-b；**DoD**：L53 落位正确。
- [x] **C1c** `broadcast_orders` 分支顺序（closed→去重→满队列[slow_since→计数→min/max→超时四要素→continue]→gap 前置→last_seq→delta→delivered）与 IMPL 伪代码逐行一致。**DoR**：IMPL C1-c / DESIGN INV-A08-1..7；**DoD**：§5 G7 + Step 6 复审必查项 2（7/7 通过）。
- [x] **C2a** `api_broadcast_pause` 三路径（published/local/none）+ 本地同步。**DoR**：IMPL C2-a；**DoD**：L353-L369 读回一致，T-A09 三例通过。
- [x] **C2b** `_readiness_body` +`parse_errors`（仅 >0 输出）。**DoR**：IMPL C2-b；**DoD**：T-A12-03 双向断言通过。
- [x] **C2c** `evaluate_readiness` +`parse_errors: int = 0` 且**三处** `_readiness_body` 调用全部透传（含 store-None 提前返回）。**DoR**：IMPL C2-c / F-6；**DoD**：Grep 实测 4 行（1 定义 + 3 调用），T-A12-03 通过。
- [x] **C2d** `health_ready` isinstance 守卫透传。**DoR**：IMPL C2-d；**DoD**：T-A12-04 端到端 503 通过。
- [x] **C3** `services/api_worker.py`：`import logging` 落 stdlib 块 + `_log`（L11 后）；`_fresh(raw, key)` fail-closed + 计数 + warning；reader 返回体 +键（异常分支返回累计值）。**DoR**：IMPL C3-a/C3-b；**DoD**：T-A12-01/05 通过。
- [x] **C4** `tests/test_a08_a09_a12_silent_degradation.py` 14 例，ID/断言/夹具与 IMPL §3.4 一致（命名微差已按 P3-2/P3-4 同步）。**DoR**：IMPL C4；**DoD**：14/14 通过。
- [x] **C5** 文档三件（CHANGELOG / DESIGN_p054 / PROGRESS）回写。**证据**：feat `bedda40`（CHANGELOG / DESIGN_p054 / PROGRESS §3.153）+ docs 关闭提交（§1.4.1 三行翻 done + 批次关闭）。

---

## 4. 测试/契约验收（14 例 + 4 项回归）

- [x] **T-A08-01** 满队列丢弃：`delivered==0`、队列 `[1,2]`、`last_seq==2`、`dropped_orders==1`、`(gap_from,gap_to)==(3,3)`。**DoD**：通过。
- [x] **T-A08-02** 补发时序：排空后 `broadcast(4)` → `[gap(3,3), delta(4)]` 精确相等、`last_seq==4`、区间清空。**DoD**：通过。
- [x] **T-A08-03** 区间合并：连续丢 3、4 → `(3,4)` 单区间；`dropped_orders==2`。**DoD**：通过。
- [x] **T-A08-04** 超时语义（防回归锁）：`closed`、`close_code==1013`、`slow_consumer` 帧、`delivered==0`。**DoD**：通过（S1 即绿）。
- [x] **T-A08-05** snapshot 交互：`pending==[]`（gap 不进 pending）、队列保留 `[gap,delta]`、新 conn 无残留。**DoD**：通过。
- [x] **T-A08-06** 多连接隔离：B 正常收 delta、A 记 gap/计数、`dropped_orders==1`。**DoD**：通过。
- [x] **T-A09-01** 无 publisher 本地生效：注册连接 → 暂停前 `1` / 暂停后 `0`、`effective=="local"`。**DoD**：通过。
- [x] **T-A09-02** 无 hub：`effective=="none"`、`paused` 回显。**DoD**：通过。
- [x] **T-A09-03** publish 路径：载荷精确 `[("p054:admin",{"paused":True})]`、`effective=="published"`、本地同步 True。**DoD**：通过。
- [x] **T-A12-01** 非时间戳：`trading/consumer is False`、`heartbeat_parse_errors==2`。**DoD**：通过。
- [x] **T-A12-02** 数字 ts（防回归锁）：新鲜 True / 旧 ts False。**DoD**：通过（S1 即绿）。
- [x] **T-A12-03** body 曝光：`parse_errors=3` → body 含 3；`=0` → 不含。**DoD**：通过。
- [x] **T-A12-04** 端到端：`GET /health/ready` **503** + `stale_trading`/`stale_consumer` + 计数 2。**DoD**：通过。
- [x] **T-A12-05** 异常分支不清零：首轮 `1` → Redis 异常后仍 `1`。**DoD**：通过。
- [x] **T-R1** `test_p054_ws_protocol.py`（g8/g9/g16 等）全绿。**DoD**：子集实测通过。
- [x] **T-R2** `test_p055_ws.py::test_slow_consumer_1013`（`slow_seconds=0.0`）+ `test_p060b_ws_api.py::b14b` 全绿。**DoD**：通过。
- [x] **T-R3** `test_p054_api_auth.py`（f3/f4/f8）+ `test_p055_runtime.py` 全绿。**DoD**：通过。
- [x] **T-R4** 全量回归：**1862 passed + 1 skipped**（274.11s），与「基线 1848+1 + 新增 14」精确一致。**DoD**：E1 实测。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 项 | 目标 | 实测（2026-12-08，Step 6 S3） | 状态 |
|---|---|---|---|---|
| **G1** | collect | 1863 | **1863**（4.28s） | ✅ |
| **G2** | 全量 | 1862 passed + 1 skipped | **1862 passed + 1 skipped**（274.11s） | ✅ |
| **G3** | mypy（CI 目标串） | 169 files 0 errors | **169 files, 0 errors** | ✅ |
| **G4** | black | 361 unchanged | **361 files would be left unchanged** | ✅ |
| **G5** | lint-imports | 3 kept, 0 broken | **3 kept, 0 broken** | ✅ |
| **G6** | uv lock | exit 0 | **exit 0**（Resolved 124 packages） | ✅ |
| **G7** | 本批定向 | 14 passed | **14 passed**（0.68s） | ✅ |
| **G8** | 回归子集 | 全绿 | **60 passed + 1 skipped**（ws_protocol+p055_ws+p060b_ws_api+api_auth+p055_runtime+a02，2.58s） | ✅ |

---

## 6. 红→绿证据（TDD）

| ID | 步骤 | 命令 | 读数 | 状态 |
|---|---|---|---|---|
| **F1** | S1 红（仅 C4，未落 C1-C3） | `pytest tests/test_a08_a09_a12_silent_degradation.py -q` | **12 failed / 2 passed**（T-A08-04 与 T-A12-02 防回归锁基线绿；其余 12 例因计数/区间/gap 帧/effective/parse_errors 未落码而红，逐用例命中 IMPL §5） | ✅ |
| **F2** | S2 绿（落 C1+C2+C3） | 同 F1 | **14 passed** | ✅ |
| **F3** | S3 门禁 | §5 G1-G8 | 全绿 | ✅ |

---

## 7. 文档同步验收（Step 9/10 执行）

- [x] **DOC1** `CHANGELOG.md` 新增一条：gap 帧协议 + `dropped_orders` / `effective` / `heartbeat_parse_errors` 增量 + 两处行为变更（无 publisher 本地生效；非 `<ts>:<int>` 心跳 → 503）+ 门禁读数。**证据**：`[Unreleased]`→`### Changed` 首条（Step 9）。
- [x] **DOC2** `docs/DESIGN_p054_service_layer.md` §3.6 帧契约补 `gap` 帧、L422 readiness 口径、D13 表述修订。**证据**：§3.6 语义行（L412）/ §3.7 readiness 行（L422）/ §3.7 broadcast-pause 行（L430，补 `effective`）/ D13（L508）四处**原位回写，零行号漂移**（历史批次锚点 L398-L430 / L460-475 保持有效）；Step 9。
- [x] **DOC3** `docs/PROGRESS.md` §1.4.1 A-08/A-09/A-12 三行翻 done + §3.153 批次关闭。**证据**：docs 关闭提交（引 feat `bedda40` + CI run `48031860247`）。
- [x] **DOC4** 本 CHECKLIST（Step 8/9/10 勾选与 ADD 矩阵回填）。**证据**：§10/§12/§13 全部回填，验收定稿 **71/71**。
- [x] **DOC5** `docs/IMPL_a_08_a_09_a_12_silent_degradation.md` §10 两轮复审记录 + 门禁汇总。**DoD**：已落盘（Step 6）。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 无 P1/P2 未决：三文档复审链 P1/P2 全部清零（RESEARCH 1 P1、DESIGN 2 P1 + 5 P2 均已处置并复核）。
- [x] **X2** 改动面不越界：仅 `services/ws_hub.py` / `services/api.py` / `services/api_worker.py` + 新测试文件 + docs；无 `services/ws_routes.py` / `contracts.py` / `metrics.py` / `config.py` / `live/**` / `core/**` / `web/**` 改动。
- [x] **X3** 无数值路径影响：改动全在 `services/` 服务层，不触碰回测/优化/评分链；全量 1862+1 与基线 +14 精确一致。
- [x] **X4** 无新增依赖、无数据迁移、无持久化格式破坏：`logging` 为标准库；`manifest`/ledger 格式不变。
- [x] **X5** 行为变更明示（CHANGELOG + DESIGN_p054）：无 publisher 时 pause 本地生效；非 `<ts>:<int>` 心跳 → readiness 503；gap 帧协议新增。**证据**：CHANGELOG 条目 + DESIGN_p054 L412/L422/L430/L508（Step 9）。
- [x] **X6** 提交前 RULE-5 异构复审通过（Step 10 执行，见 §12）。**证据**：§12 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3 全处置）；门禁 7 条实测命中（本批 14 passed / collect 1863 / mypy 169·0 / black 361 / lint 3 kept / lock 0 / 回归子集 7 文件 **68 passed + 1 skipped**）。

---

## 9. 未决项与观察（承接 DESIGN §10 / IMPL §9）

| ID | 内容 | 处置 |
|---|---|---|
| U-1 | gap 帧 schema 与 DESIGN_p054 §3.6 对齐 | **已定稿**（D1）；Step 9 回写 DOC2 |
| U-2 | 丢弃计数落点 | **已定稿**（D2 hub 内建）；/metrics 曝光 O-5 |
| U-3 | `"ok"` 兼容窗口 | **已定稿**（D6 不特判）；Step 9 CHANGELOG 明示 |
| U-4 | 有 publisher 时本地同步 | **已定稿**（D5 同时本地） |
| O-1 | `/health/ready` 缺键默认 True fail-open | 不扩围，登记备查 |
| O-2 | `write_heartbeat()` 死代码 | 不扩围 |
| O-3 | `market_dropped` / `ws_slow_consumers` 零自增 | 不扩围（本批只接 `dropped_orders`） |
| O-4 | `QUEUE_OVERFLOW` 仍预留（gap 用非致命帧） | 登记备查 |
| O-5 | `dropped_orders` 的 `/metrics` 曝光 | 后续批次 |
| O-6 | 解析失败 warning 限流 | 后续按需 |
| P3-1（Step 6） | `isinstance(True, int)` bool 边缘 | 记录不处置（与既有 unsent 守卫同构） |
| P3-3（Step 6） | warning caplog 断言未补 | 可选，登记后续 |

---

## 10. Step 8 四文档一致性复审记录

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（独立 agent，只读） | 四批次文档全读 + PROGRESS §1.4.1/§3.153 + `git diff 0f8774c`（三生产文件）+ 新测试文件全读；六主线：①编号系统逐 ID ②读数跨文档同值 ③状态时序 ④落码抽查 ⑤链接锚点（30+ 抽查）⑥E3 事实回归（9 条） | **PASS-WITH-COMMENTS**（0 P1 / **2 P2** / **5 P3**） | **P2-1** IMPL §2.1 pyproject 锚点 L150→L10（实测 L10=`requires-python`，L150 为 mypy `python_version`，仅数值巧合）；**P2-2** PROGRESS §3.153 标题进度时滞→即时改「Step 1-8」（Step 10 DOC3 定稿关闭态）；**P3-1** IMPL §2.1 `evaluate_readiness` 调用面补全（api 2 + a02 9 + p054_health 3 = **14 处**既有调用）+ §4 兼容性行同步；**P3-2** C5 PROGRESS 部分时点拆注 Step 9/10（IMPL C5 行 + CHECKLIST C5 条目，DOC3=Step 10）；**P3-3** IMPL §3.4 `_reader` 夹具示意对齐落码（`redis://unused:6379/0` + `threads_snapshot_key` + `raising=True`）→ CHECKLIST C4「夹具一致」随之成立；**P3-4** DESIGN §9 回退序号 I-1..I-3→**R-I1..R-I3** 与 IMPL §4 对齐（动作列引用 I-1..I-9 保持指向 §3.4）；**P3-5** R/F/D 前缀跨文档重叠（语境可辨）登记惯例、不改 |
| 第 2 轮（落位核验，独立 agent，只读） | 7 项处置逐条落位核验 + 3 条交叉检查（PROGRESS 未提前回填 / §10、§13 占位态 / 第 1 轮抽验锚点 DESIGN_p054#L508、contracts.py#L13、RESEARCH §2 表头未被触碰） | **PASS**（7/7 落位 + 3/3 交叉检查，无新矛盾） | — |

> **六主线小结**：①编号系统 ✅（C-A08-01..06/C-A09-01..04/C-A12-01..05、D1-D7、INV-A08-1..7、I-1..I-9、14 例 T-、U-1..U-4、O-1..O-6、G1-G8、S0-S4、C1-C5、R-1..R-6、F-1..F-7 全部连续无缺号/重号/漂移）；②读数同值 ✅（collect 1863 / 全量 1862+1 / mypy 169·0 / black 361 / lint 3 kept / lock 0 / 红 12F2P→绿 14P / E2 8/8 / numstat 23-3、13-4、13-0 逐位一致；RESEARCH 预估 1860±2 被 DESIGN §6 P1-1 计数更正（12→14 例）自然推翻，演进有痕）；③状态时序 ⚠️→✅（P2-2 即时修正；四文档表头链 + 复审记录 + §13 计数验算通过）；④落码抽查 ✅（D1-D7 逐条 diff 命中、INV-A08-1..7 ↔ T-A08-01..05 逐条、I-1..I-9 逐项、14 例一一对应）；⑤链接锚点 ⚠️→✅（除 P2-1 外 30+ 处全命中，基线/落码后行号口径甄别无误）；⑥E3 回归 ✅（9/9 按基线 `0f8774c` 核对成立）。复审闭环后 §13 61→**62/71**。

---

## 11. ADD 取证矩阵

| 缺陷 | 根因（E3，`0f8774c`） | 落码（C1-C3） | 测试（T-） | 门禁（G） | 闭环 |
|---|---|---|---|---|---|
| **A-08** 静默丢单 | `broadcast_orders` 满队列未超时 `continue`（ws_hub L78-L90），无计数/无 gap 帧；`QUEUE_OVERFLOW`/`ws_slow_consumers` 零使用 | C1a/C1b/C1c：gap 区间 + `dropped_orders` + 下一可写时机补发 | T-A08-01..06 | G2/G7 | ✅ |
| **A-09** pause 空操作 | `app.state.paused` 只写不读（api L345/L362），无 publisher 时 200 但无效果 | C2a：三路径 + `effective` + 本地同步 | T-A09-01..03 | G2/G7 | ✅ |
| **A-12** 心跳解析宽松 | `_fresh` `ValueError → return True`（api_worker L100-L103），无解析计数 | C3 + C2b/C2c/C2d：fail-closed + 累计计数 + body 曝光 | T-A12-01..05 | G2/G7 | ✅ |

---

## 12. 提交前异构复审记录（RULE-5，Step 10 执行）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| RULE-5 复审（独立 agent，只读） | 全 diff（三生产文件 +49/−7 + 未跟踪 5 文件全读）+ 门禁 7 条实测 + 文档一致性抽查（CHANGELOG 条目逐字段 / DESIGN_p054 四处回写零漂移 / CHECKLIST 65/71 验算）+ 提交就绪性（工作树恰 6M+5?? / 敏感信息扫描 / commit message 草案审核） | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3，可提交） | **P3-1** Step 10 回填先于提交（已执行：§12 本行回填 + X6 勾选后 feat 提交；DOC3/DOC4/D10/C5 定稿留 docs 关闭提交，与上批 `82bf5ab` 拆分惯例一致）；**P3-2** commit message「文档」行不补 §1.4.1（三行翻 done 属 docs 关闭提交动作，feat 树中不含该改动，写入反而不实）→ 不采纳；**P3-3** 登记：lint-imports 复核用控制台脚本 `.venv\Scripts\lint-imports.exe`（`python -m lint_imports` 无模块入口）、mypy 子串复核需 `--explicit-package-bases` 旗标（CI 同形全目标串 169 files 0 同绿） |

---

## 13. 验收统计（Step 10 定稿）

| 区块 | 条目 | 已验收 | 待执行 |
|---|---|---|---|
| §1 DoR | 9 | 9 | 0 |
| §2 DoD | 10 | 10 | 0 |
| §3 改动验收 | 10 | 10 | 0 |
| §4 测试验收 | 18 | 18 | 0 |
| §5 门禁 | 8 | 8 | 0 |
| §6 红→绿 | 3 | 3 | 0 |
| §7 文档同步 | 5 | 5 | 0 |
| §8 红线 | 6 | 6 | 0 |
| §10 Step 8 | 1 | 1 | 0 |
| §12 RULE-5 | 1 | 1 | 0 |
| **合计** | **71** | **71** | **0** |

> **批次关闭（Step 10 完成，2026-12-08）**：feat `bedda40` + CI run `48031860247` 五 job 全绿（test 3.11 4m31s / test 3.12 6m12s / install-check 45s / lock-check 8s / arch-check 44s）；docs 关闭提交完成 DOC3/DOC4/D10/C5，验收定稿 **71/71**。
