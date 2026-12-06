# CHECKLIST — A-02 服务层守护线程容错、存活监控与 readiness（Step 7 验收清单）

> **批次**：A-02（架构审计 P1）
> **日期**：2026-12-06
> **状态**：**批次关闭**——Step 10 完成 + D8/X8 闭环（commit `69430df` 推送，CI run `47651776661` 四 job 全绿）；验收统计 63/63 全通过。
> **上游**：[RESEARCH](RESEARCH_a_02_service_thread_resilience.md) / [DESIGN](DESIGN_a_02_service_thread_resilience.md) / [IMPL](IMPL_a_02_service_thread_resilience.md)
> **基线**：`c0920e3`；collect 1798；`-k p060b` 38；全量 1797 passed + 1 skipped（A-01c 收口）；mypy 167 files 0；black 353；lint-imports 3 kept。
> **目标终态**：collect 约 **1812-1816**；mypy **168 files 0**；black 约 **355**；p060b **38** / HM **8** / golden **25** 不变；lint-imports **3 kept**；`uv lock --check` exit 0；NUMBA 子集 **80**。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且互相引用（双向）：RESEARCH（C-A02/K/U/O-A02-1..8）、DESIGN（D1-D12 / T-A02-01..14 / §4.4 派生需求）、IMPL（C1-C8 / S0-S7）、CHECKLIST（本文件）。
- [x] **R2** RESEARCH Step 2 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R3** DESIGN Step 4 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R4** IMPL Step 6 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R5** 无未决 P1；U-A02-1..10 均有设计处置，O-A02-1..8 已登记。
- [x] **R6** 基线读数已记录（§5 / §1 表头）；E2 探针 10 场景已入 RESEARCH §2.4。
- [x] **R7** 代码基线 `c0920e3`；S1 前工作树仅有 A-02 文档未跟踪，无代码改动。
- [x] **R8** Step 8 三对文档一致性复审完成（两轮 PASS-WITH-COMMENTS，P1/P2 清零；机械读数入档 §10）。

---

## 2. DoD（批次关闭条件）

- [x] **D1** relay / consumer / market / heartbeat 在 store/Redis 瞬时异常下不退出，退避 + 计数 + `thread_fault` 日志生效。
- [x] **D2** relay/consumer/market 真死 → 快照 `alive=false` → `/health/ready` 503 `thread_dead:<name>`（无假绿）。
- [x] **D3** 线程存活但 ≥30s 无成功 → 503 `thread_stalled:<name>`；`heartbeat` 不参与 stall 判定。
- [x] **D4** 快照缺失默认不改变 readiness；`threads_snapshot_required=True` 时 503 `threads_unavailable`。
- [x] **D5** `shutdown` 返回卡死线程名；`main` 卡死/关停异常时退出码 1；`run_main_loop` 巡检 fail-fast。
- [x] **D6** 既有心跳 `<ts>:<int>` 格式、p055 8 例、p060b 38 例、HM 8 例全部兼容；无新依赖。
- [x] **D7** 全门禁绿（§5）；红→绿两读数入档（§6）。
- [x] **D8** 四文档 + PROGRESS/CHANGELOG 同提交（§7）；A-01 行 `partial`→`done` 文档债同时处理。读数：commit `69430df`（15 文件，+2989/−63）同提交；CI run `47651776661` 四 job 全绿。
- [x] **D9** 新增 `services/runtime.py` 仅 stdlib；lint-imports 3 kept；mypy 168 files 0。
- [x] **D10** 派生需求已登记（DESIGN §4.4 六项）且随 T-A02 验收；回退点（IMPL §6）完整可逆、接口-回退绑定齐全。

---

## 3. 代码改动验收（C1-C8）

- [x] **C1** `services/runtime.py`：`DEFAULT_BACKOFF` / `THREAD_STALL_SECONDS` / `log_event` / `ThreadHealth`（register 不覆盖已有状态、snapshot 6 字段、clock 注入）/ `LoopGuard`（退避、失败计数、health 登记、`delay=0` 覆盖）。
- [x] **C2** `outbox_relay.py`：relay 捕 `PublisherFailure`（不二次等待）+ 全量 `Exception`；consumer 心跳段纳入 `try`；`health/backoff` 构造参数可选。
- [x] **C3** `market_gateway.py`：`serve` 守卫 + 可选 `health`；`run_embedded(health=...)` 透传；独立 `main` 不受影响。
- [x] **C4** `trading_worker.py`：`WorkerComponents.health` 默认 None；`assemble` 创建/透传；`start_threads` 注册 relay/consumer/heartbeat；`Heartbeat` 先快照后 trading + 守卫；`run_main_loop(threads=...)` 巡检；`shutdown -> list[str]`；`main` `finally` 异常不掩盖 + 非零退出。
- [x] **C5** `api_worker.py`：reader 增量返回 `threads` / `relay_last_unsent` / `threads_required`；`getattr` 兼容 `SimpleNamespace`；Redis GET 异常返回全 stale。
- [x] **C6** `api.py`：`evaluate_readiness` 新增 `threads/relay_last_unsent/threads_required`；`thread_dead` / `thread_stalled` / `threads_unavailable`；200 保留 `degraded`、503 保留 `reasons`；坏快照不 500。
- [x] **C7** `config.py`：`threads_snapshot_key="p054:threads:trading"`、`threads_snapshot_required=False`；`from_env` 可解析。
- [x] **C8** 测试：新增 `tests/test_a02_thread_resilience.py` T-A02-01..14；p060b `_FakeThread` 支持 `kwargs`（`kwargs or {}`）。

---

## 4. 测试验收（T-A02-01..14 + 兼容）

- [x] **T-A02-01** `LoopGuard` 退避/归零：1/2/4/8/16/30/30；`record_ok` 后 failures=0；`delay=0` 不等待。
- [x] **T-A02-02** relay store 异常：`pending_outbox`/`mark_sent` 各失败一次后成功；线程存活；继续发件。
- [x] **T-A02-03** relay `PublisherFailure`：只睡 1 次；guard 不二次等待；线程存活。
- [x] **T-A02-04** consumer `stream_pending`/`set_key` 异常：线程存活；心跳恢复；失败计数先增后归零。
- [x] **T-A02-05** market `run_once`/`set_key` 异常：线程存活；恢复后继续出帧/心跳。
- [x] **T-A02-06** heartbeat 失败与 fail-closed：snapshot 写失败时 trading key 不写；恢复后两 key 均写；线程存活。
- [x] **T-A02-07** `ThreadHealth.snapshot` / Heartbeat 信封：未启动 `alive=false`、启动后 true；内层 6 字段；`{ts,threads}` 信封。
- [x] **T-A02-08** relay 线程死亡 → readiness：503 `thread_dead:relay`；`relay_last_unsent` 回显；真实线程 + `SystemExit` 两路径。
- [x] **T-A02-09** market 启动/未启动：启动后死亡 → `thread_dead:market`；未启动无该原因。
- [x] **T-A02-10** 快照缺失 + required：默认 False → 200；True → 503 `threads_unavailable`。
- [x] **T-A02-11** `shutdown` / main 退出码：卡死 fake 返回名字；无 `is_alive` 的 p055 `_Thread` 不算卡死；`shutdown→["p054-relay"]` → `SystemExit(1)`；`RuntimeError` 路径不被 SystemExit 掩盖。
- [x] **T-A02-12** `run_main_loop` 巡检：死线程 → `stop_event` 置位 + `RuntimeError`；`threads=None` 不巡检。
- [x] **T-A02-13** 线程存活但停滞：`last_ok_age_s=31` → `thread_stalled:relay`；heartbeat 不报；`uptime_s` 兜底。
- [x] **T-A02-14** heartbeat 真死 / 快照老化：`now=ts+4` → 快照 None；required → 503；trading stale → 503。
- [x] **T-C1** `-k p060b` **38** 全绿（含 `_FakeThread` kwargs 微调后 b10a 目标身份断言）。
- [x] **T-C2** HM 健康测试 **8** 全绿；p055 runtime **8** 全绿。
- [x] **T-C3** 新文件无 `skip`/`xfail` 掩盖；`-k a02` **18** 项全绿（14 新增 + 4 既有同名匹配：p060a `a02a/b/c` 3 项 + p061 `t_a02` 1 项）。
- [x] **T-C4** `evaluate_readiness` 既有调用（不传新参数）行为不变。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令 | 目标 | 实测（Step 9 回填） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | 新增全绿；无回归；1 skipped | **1811 passed + 1 skipped**（216.08s） |
| G2 | `python -m pytest tests/test_a02_thread_resilience.py -q` | 14 函数 / 约 14-18 项全绿 | **14 passed** |
| G3 | `python -m pytest -q --collect-only` | 约 1812-1816 | **1812 collected** |
| G4 | `python -m pytest -q -k a02` | 约 14 | **18 passed**（14 新增 + 4 同名匹配，见 T-C3） |
| G5 | `python -m pytest -q -k p060b` | 38 | **38 passed** |
| G6 | `python -m pytest tests/test_p054_health_metrics.py -q` | 8 | **8 passed** |
| G7 | `python -m pytest -q -k golden` | 25 | **25 passed** |
| G8 | `git status --short tests/golden` | 空输出 | **空输出** |
| G9 | mypy（CI 同款 15 目标，含 services） | **168 files, 0 errors** | **168 files, 0 errors** |
| G10 | `python -m black --check .` | 约 355 unchanged | **355 files unchanged** |
| G11 | `lint-imports` | 3 kept / 0 broken | **3 kept / 0 broken** |
| G12 | `uv lock --check` | exit 0 | **exit 0**（Resolved 139 packages） |
| G13 | `NUMBA_DISABLE_JIT=1` reference + a01a + a01b + a01b3 + a01c | 80 passed 不变 | **80 passed**（3.03s） |
| G14 | P-015 B1-B5 export/run/verify | 28+1 读数不变 | **28 断言 0 失败 + 1 豁免**，exit 0；读数与 APPENDIX §2 一致（B4 G1.qty max\|Δ\|=5.821e-11、I5 offset=-10000.000000） |
| G15 | `python -c "import services.runtime, services.outbox_relay, services.market_gateway, services.trading_worker, services.api_worker, services.api"` | exit 0 | **exit 0**（import-smoke-ok） |

---

## 6. 红→绿证据（F5，Step 9 回填）

- [x] **F5-S1** 仅写测试（C8）：新文件红（`services.runtime` 不存在/断言失败），既有兼容测试绿。读数：**14 failed**（`ModuleNotFoundError: services.runtime`；`evaluate_readiness()`/`run_main_loop()` 不识别 `threads`；`shutdown` 返回 None；`_parse_snapshot` ImportError）；同阶段 `-k p060b` 抽跑 **5 passed**。
- [x] **F5-S2** C1+C7 后：T-A02-01 转绿（`ThreadHealth`/`LoopGuard` 纯函数路径）。读数：**1 passed**；T-A02-07 的 Heartbeat 信封部分随 C4 转绿。
- [x] **F5-S3** C2 后：T-A02-02/03/04 转绿。读数：**3 passed**（首跑暴露测试未注册 health 导致 `KeyError: 'relay'`；补 `health.register` + try/finally 停线程后复跑 3 passed）。
- [x] **F5-S4** C3+C4（market/Heartbeat/lifecycle）后：T-A02-05/06/07/11/12 转绿。读数：**5 passed**（main/shutdown 巡检与 C4 同批，原 F5-S6 合并至此）。
- [x] **F5-S5** C5+C6 后：T-A02-08/09/10/13/14 转绿。读数：新文件 **14 passed**（全绿）。
- [x] **F5-S6** 原计划 C4 独立阶段的 T-A02-11/12：已并入 F5-S4 同批实现并转绿，无独立红→绿读数；C4 的 `main` 两条退出路径由 T-A02-11 覆盖。
- [x] **F5-S7** 全量终态：G1-G15 读数入档。读数：**1811 passed + 1 skipped**；collect **1812**；其余见 §5。

---

## 7. 文档同步验收（Step 10 同提交）

- [x] **DOC1** `docs/RESEARCH_a_02_service_thread_resilience.md`（含 Step 2 两轮复审）。
- [x] **DOC2** `docs/DESIGN_a_02_service_thread_resilience.md`（含 Step 4 两轮复审）。
- [x] **DOC3** `docs/IMPL_a_02_service_thread_resilience.md`（含 Step 6 两轮复审 + Step 9 读数回填）。
- [x] **DOC4** 本 CHECKLIST（Step 8/9/10 勾选与 ADD 矩阵回填）。
- [x] **DOC5** `docs/PROGRESS.md`：§1.1/§1.2 快照 + §1.4.1 A-02 行 + §3.147 批次记录；**A-01 行 `partial`→`done`** 已完成。
- [x] **DOC6** `CHANGELOG.md`：Added（runtime/快照/readiness 增量字段）与 Changed（shutdown 退出码、consumer 心跳容错、readiness 行为变更）各一条。
- [x] **DOC7** 代码注释/模块 docstring 与新行为一致：`runtime.py` 模块 docstring、`shutdown`/`run_main_loop`/`serve`/`beat_once` docstring 均描述新行为；`outbox_relay.py` L78「Step 10 实跑修正」注释为 P-054 批次既有（diff 无新增），行为与 DESIGN §4.3 一致。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 瞬时 store/Redis 异常不再杀 relay/consumer/market/heartbeat 线程（T-A02-02..06）。
- [x] **X2** relay/consumer/market 真死或 ≥30s 无成功 → readiness 503，无假绿（T-A02-08/09/13/14）。
- [x] **X3** market 未启动不产生 `thread_dead:market`；`--with-market` 死亡可见（T-A02-09）。
- [x] **X4** 心跳 `<ts>:<int>` 格式不变；旧 reader/旧 worker 兼容（T-C2/G5/G6）。
- [x] **X5** `shutdown` 校验 `is_alive` 并返回卡死；`main` 非零退出（T-A02-11）。
- [x] **X6** `threads_snapshot_required` 默认 False；滚动升级不误红（T-A02-10）。
- [x] **X7** 无新第三方依赖；`services/runtime.py` 仅 stdlib；lint-imports 3 kept（G11）。
- [x] **X8** 文档与代码同提交；CHANGELOG 明示行为变更；A-01 状态债关闭（§7）。读数：commit `69430df` 15 文件同提交（CHANGELOG Added/Changed 各一条明示 readiness 503/退出码行为变更；PROGRESS §1.4.1 A-01 → done）；CI run `47651776661` 四 job 全绿。
- [x] **X9** 无未取证的 ✅；Step 9 红→绿两读数真实入档（§6）。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批状态 |
|---|---|---|
| U-A02-1 | 瞬时失败继续 vs 退出 | 继续 + 30s stall → 503 |
| U-A02-2 | 存活信号载体 | 独立快照 key |
| U-A02-3 | market 是否纳入 | 按启动登记 |
| U-A02-4 | shutdown 卡死 | 不杀，返回列表 + 非零 |
| U-A02-5 | 线程死亡策略 | fail-fast，不自动重启 |
| U-A02-6 | 退避配置化 | 本批常量，A-05 接管 |
| U-A02-7 | 心跳 value 扩展 | 不扩展 |
| U-A02-8 | consumer 心跳失败 | 计数；≥30s → stalled |
| U-A02-9 | 快照缺失 | 默认不要求；required 时 503 |
| U-A02-10 | Prometheus 指标 | 本批日志/快照，指标留 O-A02-8 |
| O-A02-1..8 | 自动重启/asyncio/A-12/状态重建/部署探针/gateway.poll/积压阈值/Prometheus | 记录，不实现 |

---

## 10. Step 8 一致性复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 3 P2 / 6 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | DESIGN §1.2 引用不存在的 O-A02-10；U-A02-10「指标留 O-A02-7」与 O-A02-7（积压阈值）语义不符 | 新增 **O-A02-8**（Prometheus 指标）；DESIGN §1.2/§10、RESEARCH §5/§7、CHECKLIST §9 同步 |
| P2-2 | DESIGN D12「不修改既有替身」↔ IMPL C8 `_FakeThread` kwargs 微调矛盾 | D12 补唯一例外说明（`kwargs or {}`，断言不变） |
| P2-3 | RESEARCH 头部「Step 2 待独立复审」与 §10「Step 2 完成」矛盾 | 头部改「Step 1-2 完成」+ 显式下游链接 |
| P3-1 | RESEARCH §7 标题 1..6 但表列 7 条 | 改 **1..8**（现 8 条含新增 O-A02-8） |
| P3-2 | RESEARCH U-A02-8 未同步 DESIGN D4 的 stalled 503 | 已补 |
| P3-3 | RESEARCH O-A02-6「由 Step 3 裁决」无裁决记录 | 已补裁决结论 |
| P3-4 | RESEARCH §6 「TA-1..TA-9」应为 TA-1..TA-11 | 已改 |
| P3-5 | 派生决策未登记（market_kwargs / reader GET 兜底 / _parse_unsent / round(3) / readiness isinstance / register 不覆盖 / 日志改名） | 统一登记于 **DESIGN §4.4 派生需求登记**（6 项）；CHECKLIST 新增 **D10** 验收 |
| P3-6 | 双向引用不全；`_is_alive` vs `_thread_alive` 命名漂移；§4.1 stdlib 漏 dataclasses | DESIGN 头补下游、IMPL 头补 CHECKLIST；§4.6 统一 `_thread_alive`；§4.1 补 dataclasses；CHECKLIST R1 改「双向」 |

**机械读数（第一轮，R/D/I/C 四文档出现次数）**：thread_stalled 4/11/2/4；THREAD_STALL_SECONDS 0/5/4/1；thread_dead 7/7/4/6；threads_unavailable 3/5/2/4；LoopGuard 0/9/13/2；ThreadHealth 1/18/19/2；T-A02- 0/25/22/32；DEFAULT_BACKOFF 0/12/9/1。（RESEARCH 为 0 属预期：Step 1-2 用 TA-1..11 锚点，LoopGuard 等为 Step 3 定稿名。）

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 2 P3（收尾级措辞）。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | RESEARCH §7 标题仍 1..7（表已 8 条） | 改「O-A02-1..8」 |
| P3-2 | CHECKLIST R5 仍写 O-A02-1..7 | 改 1..8，与 R1/§9 一致 |

**状态**：Step 8 完成（P1/P2 清零）；**R8 达成**，可进 Step 9 TDD。

---

## 11. Step 10 ADD 取证矩阵（定稿）

> **ADD 四阶段审计结论（2026-12-06，作者侧）**：
> - **Phase 0 Spec 质量门**：PASS——D1-D12 均带被拒方案与代价；派生需求 6 项登记于 DESIGN §4.4；Step 8 两轮复审 P1/P2 清零，无「合理处理」类模糊措辞。
> - **Phase 1 完整性（design → code）**：PASS——D1-D12、§4.3 四循环守卫、§4.4 快照 schema 与 fail-closed 写序、§4.5 判定顺序、§4.6 shutdown/main/巡检、§4.7 配置、§5 接口签名逐条在代码落地（runtime.py 全量 / outbox_relay L72-176 / market_gateway serve+run_embedded / trading_worker Heartbeat+start_threads+run_main_loop+shutdown+main / api_worker _parse_snapshot+_parse_unsent+reader / api.py evaluate_readiness+_readiness_body / config.py L32-33），无缺项。
> - **Phase 2 忠实度（双向）**：PASS——逐段对照无静默偏离：`PublisherFailure` `delay=0, log=False`（D11）、relay 双计数器分离（D11 代价声明）、beat_once 先快照后心跳（§4.3）、register 不覆盖已有状态（§4.4）、heartbeat 排 stall 不排 dead（§4.4/§4.5）、stall age 兜底 `uptime_s`（§4.5）均一致。
> - **Phase 3 必要性（code → design）**：2 项 P3 实施级防御行为登记（O-ADD-1/2，见下），无未受控派生需求；+314/−59 行归属清晰。
> - **Phase 4 语义**：PASS——「瞬时异常不杀线程」「死亡/停滞无假绿（`last_ok_age_s` 兜底 `uptime_s` 覆盖从未成功）」「滚动升级不误红（required 默认 False + 坏快照 → None）」「关停校验不掩盖主异常」四项设计意图全部达成，无机械合规但意图错位。

| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 / D1 循环容错 | G2（T-A02-02..06） | G2 **14 passed**（含 02/03/04/05/06） | `tests/test_a02_thread_resilience.py` | E1 |
| X2 / D2 死亡可见 | G2（T-A02-08/09/14） | G2 **14 passed**（含 08/09/14；503 `thread_dead`） | 同上 + `services/api.py` | E1 |
| X2 / D3 停滞可见 | G2（T-A02-13） | G2 绿（`last_ok_age_s=31` → `thread_stalled:relay`） | 同上 | E1 |
| X6 / D4 快照缺失兼容 | G2（T-A02-10） | G2 绿（默认 200；required 503 `threads_unavailable`） | 同上 | E1 |
| X5 / D5 关停校验 | G2（T-A02-11/12） | G2 绿（stuck 列表 + `SystemExit(1)`；巡检 RuntimeError） | 同上 + `services/trading_worker.py` | E1 |
| X4 / D6 兼容 | G5/G6 | **38 passed** / **8 passed** | p060b/HM | E1 |
| D7 / D9 门禁 | G1-G15 | G1 **1811+1**；G3 **1812**；G7 **25**；G9 **168·0**；G10 **355**；G11 **3 kept**；G12 **0**；G13 **80**；G14 **28+1**；G15 **0** | §5 | E1 |
| C1-C8 | git diff + G2 | 7 个生产文件 + 2 个测试文件改动（见 `git status`）；G2 14 passed | 本次 diff | E1/E2 |
| DOC1-DOC7 | 人工核对 | commit `69430df`（15 文件，+2989/−63）：四文档 + PROGRESS（§1.1/§1.2/§1.4.1 A-01+A-02/§3.147）+ CHANGELOG（Added/Changed 各一条）同提交；CI run `47651776661` 四 job 全绿 | `git show --stat 69430df` | E1 |
| 红→绿 | §6 | S1 **14 failed** → S2 **1** → S3 **3** → S4 **5** → S5 **14 passed** | §6 | E1 |
| O-ADD-1（P3） | 静态读码 | `runtime.py` L107 `tuple(backoff) or DEFAULT_BACKOFF` 空 backoff 兜底为默认序列——实施级防御，设计路径无行为差异，随 T-A02-01 验收 | [runtime.py](../services/runtime.py) | E2 |
| O-ADD-2（P3） | 静态读码 | `api_worker._parse_snapshot` L69-73 逐项校验（name 非 str / state 非 dict → 整体 None）严于 DESIGN §4.5 三层校验声明——实施级加严，走 `threads_unavailable`/默认 200 安全路径，与派生需求 5（`evaluate_readiness` isinstance 兜底）形成双层防御，随 T-A02-07/10 验收 | [api_worker.py](../services/api_worker.py) | E2 |

> **未取证项**：无——全部 63 项取得 E1/E2 读数，无「预期」代替读数。

---

## 12. 提交前异构复审记录（RULE-5，2026-12-06）

**判定：PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3）**——独立复审 agent（未参与写作）只读重放：

- **E1 门禁 8 项全复现一致**：a02+HM **22 passed**（14+8）/ `-k p060b` **38** / `-k golden` **25** / `tests/golden` 零 diff / black **355 unchanged** / lint-imports **3 kept** / mypy（CI 原样命令，tests.yml:46）**168 files 0 errors** / `-k a02` **18**、collect **1812**、全量 **1811+1**、p055 **7 passed**。
- **E2 语义四项全过**：① fail-closed 成立（beat_once 先快照 trading_worker.py:340-346 后心跳 :347）；② readiness 分支正确（thread_dead api.py:80-81 / heartbeat 排 stall 不排 dead :83-84 / uptime_s 兜底 :85-87 / threads_unavailable :75-76；坏快照经 `_parse_snapshot` + isinstance 守卫不可能 500）；③ p055 兼容无坑（唯一直调 shutdown 的 `test_shutdown_calls_heartbeat_stop` 无 `is_alive` → `_thread_alive` 兜底 False 不误判 stuck）；④ 回退点 C1-C8 与 IMPL §6 逐项吻合可执行，API→trading 顺序合理。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | `api_worker.py:114-121` reader Redis GET 异常吞掉且无日志（fail-closed → 503 但排障缺 stderr 证据） | 观察级登记：DESIGN §4.4 派生需求 2 已声明该兜底语义；留 A-05/A-11 配置贯通时补日志 |
| P3-2 | `api_worker.py:61-73` + `config.py:33` 坏/缺快照静默 None 且 required 默认 False → readiness 绿且无线程观测（声明的滚动升级 fail-open） | 观察级登记：D4/U-A02-9 裁决声明内行为；生产启用须显式置 `threads_snapshot_required=1` |
| P3-3 | `api.py:80,51` `state.get("alive", True)` fail-open + `_parse_snapshot` 不校验内层字段 schema：手工/半损坏未过期快照（如 `{"relay":{}}`）可单线程误绿 | 观察级登记：与作者侧 O-ADD-2 同域；生产快照由 `ThreadHealth` 生成恒含 6 字段，风险极低，留 A-05 观测增强 |

**E4 盲区扫描**（范围：9 个修改文件完整 diff + 2 个新增文件 + 全树 git status）：**发现 3 项**（即上述 P3）；新 except 均走 `LoopGuard.record_error` 结构化 `thread_fault` 日志（runtime.py:131-138）；无新第三方依赖（pyproject/uv.lock 零改动）；`relay_last_unsent` 仅观测不参与判定，无隐蔽误绿路径。

**状态**：复审通过，可提交；提交后回填 commit/CI 读数关闭批次（D8/X8）。

---

## 13. 验收统计（Step 9 预填，Step 10 定稿）

> 统计口径（RULE-2）：按本文件**逐项核对**填写；每行 `总数 = 通过 + 失败 + 待办`，总计列按列求和；禁止事后推算。计数基：文档一致性=R1-R8+DOC1-DOC7；功能=D1-D10；接口=C1-C8；不变式=X1-X9；错误处理=F5-S1..S7；兼容性=T-C1..T-C4；ADD 审计=§11 矩阵 10 行。待办均为 Step 10 同提交/人工核对项。

| 类别 | 总数 | 通过 | 失败 | 待办 |
|---|---|---|---|---|
| 文档一致性 | 15 | 15 | 0 | 0 |
| 功能 | 10 | 10 | 0 | 0 |
| 接口 | 8 | 8 | 0 | 0 |
| 不变式 | 9 | 9 | 0 | 0 |
| 错误处理 | 7 | 7 | 0 | 0 |
| 性能 | 0 | 0 | 0 | 0 |
| 兼容性 | 4 | 4 | 0 | 0 |
| ADD 审计 | 10 | 10 | 0 | 0 |
| **总计** | **63** | **63** | **0** | **0** |

> 63/63 全通过，0 失败 0 待办（D8/X8 已随 commit `69430df` + CI run `47651776661` 四 job 全绿闭环）。
