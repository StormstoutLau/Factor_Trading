# CHECKLIST — A-05 服务配置贯通（bus / loop / settings）

> **批次**：A-05（架构审计 P2）
> **日期**：2026-12-06
> **状态**：**批次关闭**——Step 10 完成 + D7/X8 闭环（commit `f2e6a9b` 推送，CI run `47676111461` 四 job 全绿）；验收统计 62/62 全通过。
> **上游**：[RESEARCH](RESEARCH_a_05_service_config_wiring.md) / [DESIGN](DESIGN_a_05_service_config_wiring.md) / [IMPL](IMPL_a_05_service_config_wiring.md)
> **基线**：`6a4e197`；collect **1812**；service 子集 **25 passed**；全量 **1811 passed + 1 skipped**（A-02 收口）；mypy 168 files 0；black 355；lint-imports 3 kept。
> **目标终态**：collect 约 **1820**；mypy **168 files 0**；black **356**；p060b **38** / HM **8** / golden **25** 不变；lint-imports **3 kept**；`uv lock --check` exit 0；NUMBA 子集 **80**；`-k a05` **11**。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且互相引用（双向）：RESEARCH（C-A05/K/U/O）、DESIGN（D1-D10 / T-A05-01..08）、IMPL（C1-C7 / S0-S6）、CHECKLIST（本文件）。
- [x] **R2** RESEARCH Step 2 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R3** DESIGN Step 4 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R4** IMPL Step 6 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R5** 无未决 P1；U-A05-1..8 均有设计处置，O-A05-1..5 已登记。
- [x] **R6** 基线读数已记录（§1 表头）；E2 探针 5 读数已入 RESEARCH §2.5。
- [x] **R7** 代码基线 `6a4e197`；S1 前工作树仅有 A-05 文档与 PROGRESS 状态行，无生产代码改动。
- [x] **R8** Step 8 三对文档一致性复审完成（两轮 PASS-WITH-COMMENTS，P1/P2 清零；机械读数入档 §10）。

---

## 2. DoD（批次关闭条件）

- [x] **D1** `orders_stream_key` / `consumer_group` / `consumer_name` / `autoclaim_idle_ms` 被实际读取，改 settings 即改变 bus/consumer 行为（T-A05-01/02）。
- [x] **D2** `orders_channel` / `market_channel` / `market_tick_hz` / `market_symbols` 生效（T-A05-02/06）。
- [x] **D3** `trading_worker.main` 用 `LoopSettings.from_env()`，无 `P054_API_KEY` 可启动（T-A05-08）。
- [x] **D4** 默认路径零漂移：不设 env/不传 settings 时 7 类参数与基线逐个相等（T-A05-07；p060b 38 / p054 子集）。
- [x] **D5** `ServiceSettings` 公开字段与 env 名逐字不变；既有构造点全部兼容（T-A05-08）。
- [x] **D6** 全门禁绿（§5）；红→绿读数入档（§6）。
- [x] **D7** 四文档 + PROGRESS/CHANGELOG 同提交（§7）。读数：commit `f2e6a9b` 13 文件同提交；CI run `47676111461` 四 job 全绿。
- [x] **D8** 无新第三方依赖；mypy 168 files 0；lint-imports 3 kept。
- [x] **D9** 回退点（IMPL §6）完整可逆、接口-回退绑定齐全；默认值未变、无数据迁移。
- [x] **D10** 未决项/观察项处置与 DESIGN §10 一致；无未登记派生需求。

---

## 3. 代码改动验收（C1-C7）

- [x] **C1** `services/config.py`：`LoopSettings`（无鉴权基类）+ `ServiceSettings(LoopSettings)`；`from_env` 基类 `Self`；validators 留子类；字段/env 名不变。
- [x] **C2** `services/bus.py`：`SyncRedisBus(stream_key, group)`；`_group_ready: set[str]` + `_ensure_group(stream)`；7 处引用替换；`stream_read` stream 可选；显式 stream 优先。
- [x] **C3** `services/outbox_relay.py`：`ConsumerLoop.autoclaim_idle_ms` 构造参数；`run_once` 读取实例值（默认 60_000）。
- [x] **C4** `services/trading_worker.py`：`assemble(batch/poll_interval: None 哨兵, settings)`；`bus=None` 用 settings stream 回退；`main` 用 `LoopSettings.from_env()` 装配 bus/loop/heartbeat/market；删除 `_env_i`。
- [x] **C5** `services/market_gateway.py`：`_build_from_env(settings=...)`；`run_embedded(health, settings)` 透传；空 symbols 回退 `("600000.SH",)`；独立 main 不变。
- [x] **C6** `tests/test_a05_service_config_wiring.py`：T-A05-01..08 全覆盖。
- [x] **C7** `tests/test_p060b_trading_worker.py`：`_embedded(stop_event, **kwargs)`（唯一既有测试改动，断言不变）。

---

## 4. 测试验收（T-A05-01..08 + 兼容）

- [x] **T-A05-01** bus 参数化：默认路径 `s2/g2`；`stream_add("s")`/`stream_read("s3")` 在目标流建组并按目标流读写；`ack/autoclaim/pending` 用 `s2/g2`。
- [x] **T-A05-02** consumer：`autoclaim=True` → `idle_ms=1234`；publish 到 `ch2`；`_stream/_consumer` 正确。
- [x] **T-A05-03** `assemble(settings=...)`：relay batch=7；consumer 三字段来自 settings；`consumer._stream == bus._stream == s2`。
- [x] **T-A05-04** None 哨兵：显式 `batch=100` / `batch=3` 均覆盖 settings=7。
- [x] **T-A05-05** main 等价接线：`custom:stream` 消息 `run_once=1`（与 E2 的 0 相反）；`SyncRedisBus._stream/_group` 来自同一 settings。
- [x] **T-A05-06** market：settings 的 channel/hz/symbols 生效；空 symbols → `("600000.SH",)`。
- [x] **T-A05-07** 默认回归：`("p054:orders","trading-1",60_000,100)`；默认构造无 settings 时与基线一致。
- [x] **T-A05-08** 配置分层：无 `P054_API_KEY` 时 `LoopSettings.from_env()` 成功、`ServiceSettings.from_env()` `ValidationError`。
- [x] **T-C1** `-k p060b` **38** 全绿（含修改后的 b10a）。
- [x] **T-C2** HM 健康测试 **8** 全绿；p055 runtime 既有用例全绿。
- [x] **T-C3** 新文件无 `skip`/`xfail`；`-k a05` **11** 项全绿（8 新增 + 3 既有同名匹配：p060a `a05a`/`a05b` + p061 `t_a05`）。
- [x] **T-C4** `ServiceSettings(...)` 既有 5 处关键字构造不变；`evaluate_readiness` 不动。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令 | 目标 | 实测（Step 9 回填） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | 新增全绿；无回归；1 skipped | **1819 passed + 1 skipped**（终态复跑 162.57s） |
| G2 | `python -m pytest tests/test_a05_service_config_wiring.py -q` | **8 passed** | **8 passed** |
| G3 | `python -m pytest -q --collect-only` | 约 **1820** | **1820 collected** |
| G4 | `python -m pytest -q -k a05` | **11** | **11 passed** |
| G5 | `python -m pytest -q -k p060b` | **38** | **38 passed** |
| G6 | `python -m pytest tests/test_p054_health_metrics.py -q` | **8** | **8 passed** |
| G7 | `python -m pytest -q -k golden` | **25** | **25 passed** |
| G8 | `git status --short tests/golden` | 空输出 | **空输出** |
| G9 | mypy（CI 同款目标，含 services） | **168 files, 0 errors** | **168 files, 0 errors** |
| G10 | `python -m black --check .` | **356 unchanged** | **356 unchanged**（首检 2 文件待格式化，已格式化） |
| G11 | `lint-imports` | **3 kept / 0 broken** | **3 kept / 0 broken** |
| G12 | `uv lock --check` | exit 0 | **exit 0**（Resolved 139 packages） |
| G13 | `NUMBA_DISABLE_JIT=1` reference + a01a + a01b + a01b3 + a01c | **80 passed** | **80 passed** |
| G14 | P-015 B1-B5 export/run/verify | 28+1 读数不变 | **28 断言 0 失败 + 1 豁免**；B4 `G2.qty max\|Δ\|=5.821e-11`、`I5 offset=-10000.000000` 与 APPENDIX §2 一致 |
| G15 | `python -c "import services.config, services.bus, services.outbox_relay, services.trading_worker, services.market_gateway, services.api_worker, services.api"` | exit 0 | **exit 0**（import-smoke-ok） |
| G16 | `python -m pytest tests/test_p054_relay_consumer.py tests/test_p060b_bus_protocol.py tests/test_p054_end_to_end.py -q` | **25 passed** | **25 passed** |

---

## 6. 红→绿证据（F5，Step 9 回填）

- [x] **F5-S1** 仅写测试 + C7：新文件红（`LoopSettings` 不存在 / `assemble` 不接受 `settings` / `ConsumerLoop` 无 `autoclaim_idle_ms`）；既有 service 子集绿。读数：**1 error**（`ImportError: cannot import name 'LoopSettings'`，collect 即红）；既有 service 子集 **30 passed**（p060b trading_worker 5 + relay_consumer 12 + bus 7 + e2e 6）。
- [x] **F5-S2** C1 config 后：T-A05-08 转绿。读数：**1 passed**（`-k a05_08`）。
- [x] **F5-S3** C2 bus 后：T-A05-01 转绿。读数：**1 passed**（`-k a05_01`）；p060b bus 协议 **7 passed**。
- [x] **F5-S4** C3+C4 后：T-A05-02/03/04/05/07 转绿。读数：首跑 **7 passed / 1 failed**（失败为测试自身误用 `components.bus._stream`，`InMemoryBusAdapter` 实为 `.stream`）；修正断言后对应用例全绿。
- [x] **F5-S5** C4 main 等价 / C5 market 后：T-A05-05/06 转绿，新文件 8 项全绿。读数：**8 passed**；`-k a05` **11 passed**。
- [x] **F5-S6** 全量终态：G1-G16 读数入档。读数：**1819 passed + 1 skipped**；collect **1820**；其余见 §5。

---

## 7. 文档同步验收（Step 10 同提交）

- [x] **DOC1** `docs/RESEARCH_a_05_service_config_wiring.md`（含 Step 2 两轮复审）。
- [x] **DOC2** `docs/DESIGN_a_05_service_config_wiring.md`（含 Step 4 两轮复审）。
- [x] **DOC3** `docs/IMPL_a_05_service_config_wiring.md`（含 Step 6 两轮复审 + Step 9 读数回填）。
- [x] **DOC4** 本 CHECKLIST（Step 8/9/10 勾选与 ADD 矩阵回填）。
- [x] **DOC5** `docs/PROGRESS.md`：§1.1/§1.2 快照 + §1.4.1 A-05 行 + §3.148 批次记录。
- [x] **DOC6** `CHANGELOG.md`：Added（LoopSettings/配置分层）与 Changed（配置生效、env 校验 fail-fast）各一条。
- [x] **DOC7** 代码注释/docstring 与新行为一致；无「配置不生效」过期注释。
- 以上 7 文档与代码同提交：commit `f2e6a9b`（13 文件，+1884/−90）。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 目标 settings 字段全部有真实读取点，不存在「有字段无读取」的死配置（T-A05-01/02/03/05/06）。
- [x] **X2** 默认路径零漂移：默认构造与基线逐字段相等（T-A05-07；p060b 38 / p054 子集 25）。
- [x] **X3** `P054_API_KEY` 对 trading 非必需；API 侧仍必填（T-A05-08）。
- [x] **X4** 既有 env 名不变（`P054_ORDERS_STREAM_KEY` 等）；`ServiceSettings` 字段全集不变。
- [x] **X5** bus 的 (stream, group) 参数在 **7 处引用**一致（6 处 `p054:orders` stream + 1 处 `p054-relay` group，即原 bus.py L118/141/147/152/163/173/183），无残留字面量（T-A05-01 静态 + 行为断言）。
- [x] **X6** `stream_add`/`stream_read` 显式 stream 优先（p060b b06a + T-A05-01）。
- [x] **X7** 无新第三方依赖；`typing.Self` 在 requires-python ≥3.11 可用；lint-imports 3 kept。
- [x] **X8** 文档与代码同提交；CHANGELOG 明示配置生效与 fail-fast 行为变更。读数：commit `f2e6a9b` 13 文件同提交（CHANGELOG Added/Changed 各一条明示配置生效 + 非法 env fail-fast）；CI run `47676111461` 四 job 全绿（test 3.12 4m45s / test 3.11 3m38s / lock-check 9s / arch-check 53s）。
- [x] **X9** 无未取证的 ✅；红→绿两读数真实入档（§6）。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批状态 |
|---|---|---|
| U-A05-1 | trading 无 API key 加载配置 | `LoopSettings` 基类 |
| U-A05-2 | `market_source="none"` | 不接线；O-A05-2 归口待定 |
| U-A05-3 | `autoclaim_every` 配置化 | 保持 30s 默认（O-A05-1） |
| U-A05-4 | 心跳 key 参数化 | 不参数化（D9，随 A-19） |
| U-A05-5 | `market_symbols` 空值 | 回退 `("600000.SH",)` |
| U-A05-6 | InMemory group | 不新增（无消费组语义） |
| U-A05-7 | `P054_HEARTBEAT_*` 来源 | 走 settings，env 名不变 |
| U-A05-8 | market 心跳 TTL env | 保持独立 env（O-A05-3） |
| O-A05-1..5 | autoclaim 周期 / market_source / market TTL / 心跳 key / 非模型 env | 记录，不实现 |

---

## 10. Step 8 一致性复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 5 P3。结论：双向引用全部可点且锚点命中；`LoopSettings` 21 字段（基类实际字段数；当时记录 22 为笔误，Step 9 逐字段复核更正）DESIGN/IMPL/源码一致；决策链 D1-D10 无悬空；TA↔T-A05↔§4 一一对应；IMPL §5 与 G1-G15 逐行一致；`-k a05`=11 经 grep 实证；`ServiceSettings(` 5 处构造实证；§13 统计 62 逐行无误。**可进 Step 9。**

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | DESIGN §5 ConsumerLoop 签名展示为 stream→…序，与源码实际参数序（channel→consumer→stream→autoclaim_idle_ms）不一致 | 已改 DESIGN §5（L243-247）为 channel→consumer→stream 序；IMPL §2.3 本就正确，无需改 |
| P3-2 | IMPL §2.6 T-A05-02 骨架缺 `published[-1][0]=="ch2"` 与 `(loop._stream, loop._consumer)==("s2","c2")` 断言，验收覆盖不足 | 已在 IMPL T-A05-02 骨架补 2 条断言 |
| P3-3 | CHECKLIST §5 门禁表缺 service 子集（25 passed）行，基线口径不完整 | 已新增 **G16** 行（service 子集 25 passed） |
| P3-4 | §8 X5 未注明「7 处引用」具体口径（6 stream + 1 group 及原行号） | 已在 X5 注明「7 处引用（6 stream + 1 group，即原 bus.py L118/141/147/152/163/173/183）」 |
| P3-5 | §11 ADD 矩阵缺 X4 专行（env/字段名不变证据） | 已补 X4 行：「`ServiceSettings(` 5 处构造全绿 + config diff 逐字核对」，等级 E1/E2 |

**第二轮（2026-12-06，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 1 P3。第一轮 5 项 P3 全部核实落回（DESIGN §5 与源码 L104-110 逐参一致；IMPL 断言 L359-360；G16 编号连续且 IMPL §5 有对应行；X5 口径经 bus.py 实测核对；X4 行等级恰当）；§10 处置描述与四文档相符；RESEARCH §10 / DESIGN §11 / IMPL §8 与 R2-R4 无串号。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-6 | DESIGN §4.4 L135-137 ConsumerLoop 签名示意仍为 channel→stream→consumer 序且漏 `clock`，与已修订的 §5/IMPL §2.3/源码序不一致（keyword-only，无功能影响，展示残留） | 已改 §4.4 为 channel→consumer→stream→autoclaim_idle_ms→metrics→clock→health→backoff，三处口径一致 |

**Step 8 结论：两轮 PASS-WITH-COMMENTS，P1/P2 清零，机械读数入档（本 §）。可进 Step 9。**

---

## 11. Step 10 ADD 取证矩阵（Step 9 预填，Step 10 定稿）

| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 / D1 bus 参数化 | G2（T-A05-01） | **8 passed**（含 T-A05-01） | `tests/test_a05_service_config_wiring.py` | E1 |
| X1 / D2 loop 注入 | G2（T-A05-02/03） | **8 passed** | 同上 + `services/trading_worker.py` | E1 |
| X2 / D4 默认不变 | G2（T-A05-07）+ G5 | **8 passed** + **38 passed** | 同上 + p060b | E1 |
| X3 / D3 无 key 启动 | G2（T-A05-08） | **8 passed** | 同上 | E1 |
| X4 env/字段名不变 | `ServiceSettings(` 5 处构造全绿 + config diff 逐字核对 | **5 处全绿**（`test_p054_api_auth` 3 + `test_p054_health_metrics` 1 + `test_p055_ws` 1；全量 1819 佐证）；config diff 字段/env 名逐字未变 | test_p054_api_auth 等 + 本次 diff | E1/E2 |
| X1 / D2 market 接线 | G2（T-A05-06） | **8 passed** | `services/market_gateway.py` | E1 |
| X5 无残留字面量 | grep `p054:orders|p054-relay` in bus.py | 命令内字面量 **0 处**；构造默认参数保留 `stream_key="p054:orders"` / `group="p054-relay"`（`SyncRedisBus`）与既有 `InMemoryBusAdapter(stream="p054:orders")` 默认（本批未动，不在 7 处口径内） | 本次 diff | E2 |
| X6 显式流优先 | G5 b06a + T-A05-01 | **38 passed** + **8 passed** | p060b | E1 |
| D6 / D8 门禁 | G1-G16 | 全绿（读数见 §5） | §5 | E1 |
| C1-C7 | git diff + G2 | 5 生产 + 2 测试文件；G2 **8 passed** | 本次 diff | E1/E2 |
| DOC1-DOC7 | 人工核对 | 7 文档随代码同提交（commit `f2e6a9b`，13 文件 +1884/−90）；DOC1-4 复审记录齐、DOC5（PROGRESS §1.1/§1.2/§1.4.1/§3.148）/ DOC6（CHANGELOG 两条）/ DOC7（grep 无过期注释 + docstring 已更新）全部落盘 | `git show --stat f2e6a9b` | E1 |
| 红→绿 | §6 | 6 段读数入档（S1 红 → S5 全绿） | §6 | E1 |

---

## 12. 提交前异构复审记录（RULE-5）

**（2026-12-07，独立 agent 只读重放，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 1 P3。

- **E1 门禁重放（11 项全复现一致）**：test_a05 **8 passed** / `-k a05` **11** / `-k p060b` **38** / HM **8** / golden **25 + git status 空** / black **356 unchanged** / lint-imports **3 kept / 0 broken** / mypy CI 口径 **168 files 0** / collect **1820** / import smoke exit 0 / 全量重放 **1819 passed + 1 skipped**（164.25s）。
- **E3 静态对照**：bus 命令路径零字面量 + 显式流优先；main 单一 settings 同源构造 bus 与 assemble，`_env_i` 已删、三处直读保留；market 双分支 + 空 symbols 回退 + 独立 main 不传 settings；config 21/39 字段与旧版逐字段相等（extra 为空，validators 留子类）；CHECKLIST §5/§13、CHANGELOG 两条、PROGRESS §1.2/§1.4.1 读数一致；行为收紧三项实证（fail-fast / market_source 零消费 / stream_pending 10k 未动）。
- **P3-1**：CHECKLIST §11 X5 行 grep 口径列举漏 `InMemoryBusAdapter(stream="p054:orders")` 既有构造默认（本批未动）——已补注（展示级，无功能影响）。

---

## 13. 验收统计（Step 9 预填，Step 10 定稿）

> 统计口径（RULE-2）：按本文件逐项核对填写；每行 `总数 = 通过 + 失败 + 待办`，总计列求和；禁止事后推算。计数基：文档一致性=R1-R8+DOC1-DOC7；功能=D1-D10；接口=C1-C7；不变式=X1-X9；错误处理=F5-S1..S6；兼容性=T-C1..T-C4；ADD 审计=§11 矩阵 11 行。

| 类别 | 总数 | 通过 | 失败 | 待办 |
|---|---|---|---|---|
| 文档一致性 | 15 | 15 | 0 | 0 |
| 功能 | 10 | 10 | 0 | 0 |
| 接口 | 7 | 7 | 0 | 0 |
| 不变式 | 9 | 9 | 0 | 0 |
| 错误处理 | 6 | 6 | 0 | 0 |
| 性能 | 0 | 0 | 0 | 0 |
| 兼容性 | 4 | 4 | 0 | 0 |
| ADD 审计 | 11 | 11 | 0 | 0 |
| **总计** | **62** | **62** | **0** | **0** |

> **定稿注（2026-12-07）**：ADD 审计 11 行依据 = §11 矩阵读数（Step 9/10 回填）+ 四阶段审计通过（§12 复审确认）；文档一致性余 7 项（DOC1-7）随 commit `f2e6a9b` 同提交验证闭合；D7/X8 随 CI run `47676111461` 四 job 全绿闭合。
