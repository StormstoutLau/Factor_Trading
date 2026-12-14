# CHECKLIST — A-06：`stream_pending` 精确计数 + 积压阈值告警（Step 7-10）

> **批次**：A-06（P3；审计整改 A-01..A-23 最后一项）｜**创建**：2026-12-13
> **状态**：**Step 10 完成，批次关闭**（清单创建：**66 项**＝验收 54（D8+C7+INV8+T10+G8+T-R5+R4+DOC4）+ 未决 5 + 观察 7（O-7 = Step 10 ADD 审计 3-1 登记即闭合）；Step 9 实测：S1 **8 failed + 2 passed** → S2 **10 passed** → 全量 **1929 passed + 1 skipped** → G1-G8 达标；Step 10：门禁独立重跑全同值 + RULE-5 复审 0 P1/0 P2/2 P3 落回 + ADD 四阶段 0 P1/0 P2/6 P3（O-A06-7 登记）+ **feat `48eb0e6`** + **CI run `49324080518` 六 job 全绿**；验收统计 **65/66**（唯一开放 O-3 无 Redis 缺口声明））。
> **上游**：[DESIGN §2 D-A06-1..8 / §5 INV×8 / §6 T×10 / §7 R×4](DESIGN_a_06_stream_pending_count.md)｜[IMPL §1 C-A06-1..7 / §2 S0-S4 / §7 T-R / §8 G1-G8](IMPL_a_06_stream_pending_count.md)｜[RESEARCH §3-§7 + §10.1](RESEARCH_a_06_stream_pending_count.md)
> **基线**：`beb7564`；collect **1920** / 全量 **1919 passed + 1 skipped** / mypy **170 files 0** / black **366** / lint **3 kept, 0 broken** / lock exit 0 / coverage **90.35%**。
> **禁止**：任何 ✅ 必须有 Step 9 或 Step 10 的实测读数（命令 + 输出）背书；无证据一律留 `[ ]`。

---

## §1 文档与流程项（D）

| # | 项 | DoR | DoD | 状态 |
|---|---|---|---|---|
| **D1** | RESEARCH 存在且含 E3/E2/T1 三层证据 | Step 1 授权 | §3.1 十二条 F + §3.2 探针 + §3.3 三 T1 源 + §8 来源清单 | [x] |
| **D2** | RESEARCH Step 2 复审 PASS 且发现落回 | D1 | §10 复审记录 + §10.1 自主订正（F-A06-07） | [x] |
| **D3** | DESIGN 含决策表（拒绝方案+理由+代价） | D2 | D-A06-1..8 八条全含三要素 | [x] |
| **D4** | DESIGN 过 ADR-0010 三问 | D3 | §3 三问全答 | [x] |
| **D5** | DESIGN Step 4 反方复审 PASS 且 2 P2 + 7 P3 落回 | D3 | §11 复审记录 + 两点维持一点修订 | [x] |
| **D6** | IMPL 含§接口/§回退点/低效排除表 | D5 | §3 四文件源码块 + §4 R-A06-1..4 + §6 八条 | [x] |
| **D7** | IMPL Step 6 复审 PASS 且 2 P2 + 4 P3 落回 | D6 | §11 复审记录（红态订正 8+2 / golden 实跑定数） | [x] |
| **D8** | 门禁 G1-G8 达目标读数；DOC1-DOC2 同步；CI 六 job 全绿 | S4 | §4 全 ✅ + CHANGELOG/CODE_WIKI + CI run 记录 | [x] §5 G1-G8 全达标 + Step 10 独立重跑全同值 + DOC1/DOC2 落文 + **CI run `49324080518` 六 job 全绿**（quality 6m21s / test 3.11 5m19s / test 3.12 4m9s / lock-check 8s / arch-check 12s / install-check 56s） |

## §2 代码变更验收（C，逐文件）

| # | 项 | DoR | DoD | 状态 |
|---|---|---|---|---|
| **C-A06-1** | `SyncRedisBus.stream_pending` 改 `xinfo_consumers` 按名取 `pending`，未知消费者返 0 | IMPL §3.1 | T-A06-01..04 全绿 + `grep "10_000" services/bus.py` **0 命中** | [x] G2 **10 passed**（T-01..04 在内）；`bus.py` 的 `10_000` **仅 1 命中 L195 docstring 历史说明**（代码路径 0，`xpending_range` 亦仅存于该 docstring）——判据按「代码无上限常量」成立，读数如实留档 |
| **C-A06-2** | `ConsumerLoop.__init__` 增 `pending_warn_threshold: int = 10_000` | IMPL §3.2 | `inspect.signature` 含该参数且默认 10_000 | [x] 实测 `param_default= 10000` |
| **C-A06-3** | 新增 `_pending_warn_threshold` / `_pending_high` 初始化 | IMPL §3.2 | 源码存在 + T-A06-08 去抖通过 | [x] `outbox_relay.py` **L122-123**；T-08 绿（G2） |
| **C-A06-4** | `run` 内调 `_check_pending_alert` + 新私有方法 | IMPL §3.2 | T-A06-07..10 全绿 | [x] 调用点 **L182**，方法 **L190-206**；T-07..10 绿（G2） |
| **C-A06-5** | `LoopSettings.consumer_pending_warn_threshold: int = 10_000` | IMPL §3.3 | 字段存在且默认 10_000；`from_env` 可覆盖（P054_ 前缀） | [x] `field_default= 10000`；`P054_CONSUMER_PENDING_WARN_THRESHOLD=123` → `env_override= 123` |
| **C-A06-6** | `trading_worker` 装配传参 | IMPL §3.4 | 源码含 `pending_warn_threshold=` 且 None 分支 10_000 | [x] `trading_worker.py` **L81-83**（`settings is not None` 取 settings，否则 `10_000`） |
| **C-A06-7** | 两个 `_FakeRedis` 增 `xinfo_consumers`（保留 `xpending_range` 双支持） | IMPL §5.2 | T-R1 11 passed + T-R2 全 passed（断言 ==1 / ==2 不动） | [x] T-R1 **11 passed**、T-R2 **7 passed**；两 fake 均保留 `xpending_range` |

## §3 不变式（INV → 测试绑定）

| # | 不变式 | DoD（测试） | 状态 |
|---|---|---|---|
| **INV-A06-1** | 返回值 ≥0 且 = 真实 PEL 条数，无上限 | T-A06-01（12 000）+ T-A06-05 | [x] G2 10 passed（T-01 12 000 / T-05 对拍=2） |
| **INV-A06-2** | 未知/未创建消费者 → 0 | T-A06-02 | [x] G2 绿（`name` 不匹配 → `return 0`） |
| **INV-A06-3** | 与 `InMemoryBus` 同语义 | T-A06-05（双实现对拍） | [x] G2 绿（同一状态两实现读数相等） |
| **INV-A06-4** | 单次调用往返 = 1，不走明细接口 | T-A06-06（`xinfo_calls==3` / `xpending_calls==0`） | [x] G2 绿（3 次调用 = 3 次 `XINFO`、0 次 `XPENDING`） |
| **INV-A06-5** | 默认阈值下 `pending < 10_000` → 零告警日志 | T-A06-07 | [x] G2 绿（9 999 无日志） |
| **INV-A06-6** | 心跳格式 `<int>:<int>` 不变 | T-A06-08（`ts:10000`）+ 既有 p054/p060b | [x] G2 绿（`ts:10000`）；T-R2/T-R3 全绿 |
| **INV-A06-7** | 阈值 `≤0` → 零日志且读数精确 | T-A06-10 | [x] G2 绿（阈值 0 + 12 000 读数精确） |
| **INV-A06-8** | 一个 episode 恰好 1 high + 1 recovered | T-A06-08 + T-A06-09 | [x] G2 绿（3 轮超阈 1 条 high；回落 1 条 recovered） |

## §4 测试（T-A06-01..10）

| # | 用例 | DoR | DoD | 状态 |
|---|---|---|---|---|
| **T-01** | 12 000 条 PEL → 读数 12 000 | IMPL §5.1 | S2 绿 + S1 红（`assert 0 == 12_000`） | [x] 红/绿均实测命中 |
| **T-02** | 未知消费者 → 0 | 同上 | S2 绿（S1 **天然通过**，见 IMPL §2 P2-1） | [x] S1 passed / S2 passed |
| **T-03** | 多消费者隔离 5 000 / 3 | 同上 | S2 绿 + S1 红（`assert 0 == 5_000`） | [x] 红/绿均实测命中 |
| **T-04** | 空 PEL → 0 | 同上 | S2 绿（S1 天然通过） | [x] S1 passed / S2 passed |
| **T-05** | 两实现同状态对拍 = 2 | 同上 | S2 绿 + S1 红（`0 == 2`） | [x] 红/绿均实测命中 |
| **T-06** | 3 次调用 → `xinfo_calls==3`、`xpending_calls==0` | 同上 | S2 绿 + S1 红（`0 == 3`） | [x] 红/绿均实测命中 |
| **T-07** | 9 999 < 阈值 → 无 high 日志 | 同上 | S2 绿 + S1 红（TypeError） | [x] 红/绿均实测命中 |
| **T-08** | 连续 3 轮 10 000 → 仅 1 条 high；心跳 `ts:10000` | 同上 | S2 绿 + S1 红（TypeError） | [x] 红/绿均实测命中 |
| **T-09** | 超阈后回落 → 1 条 recovered | 同上 | S2 绿 + S1 红（TypeError） | [x] 红/绿均实测命中 |
| **T-10** | 阈值 0 → 零日志、读数 12 000 | 同上 | S2 绿 + S1 红（TypeError） | [x] 红/绿均实测命中 |

**S1 红态读数**：**8 failed + 2 passed**（IMPL §2 Step 6 P2-1 订正；**非 collection error**；原始输出 `%TEMP%\a06_step9\s1_red.txt`）。
**S2 绿态读数**：**10 passed**（`pytest -q -p no:cacheprovider tests/test_a06_stream_pending_count.py` → `10 passed in 0.17s`；S3 三文件联跑 25 passed 另存 `s2_green.txt`）。

## §5 门禁（G1-G8）

| # | 门 | 命令 | 目标 | 状态 |
|---|---|---|---|---|
| **G1** | collect | `pytest --collect-only -q` | **1930**（1920+10） | [x] **1930 tests collected in 3.96s** |
| **G2** | 本批 | `pytest -q tests/test_a06_stream_pending_count.py` | **10 passed** | [x] **10 passed in 0.17s** |
| **G3** | 全量 | `pytest -q`（`MPLBACKEND=Agg`） | **1929 passed + 1 skipped** | [x] **1929 passed, 1 skipped, 346 warnings in 213.90s**（`s3_full.txt`） |
| **G4** | mypy | CI 原文（tests.yml L41，15 目标） | **170 files 0** | [x] **Success: no issues found in 170 source files** |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **367 unchanged**（基线 366 + 新增测试文件 1），exit 0 | [x] **367 files would be left unchanged**（首检 2 文件需格式化 → 已格式化后复检） |
| **G6** | lint-imports | `lint-imports` | **3 kept, 0 broken** | [x] **Contracts: 3 kept, 0 broken** |
| **G7** | lock | `uv lock --check` | exit 0 | [x] **Resolved 124 packages in 17ms / EXIT=0** |
| **G8** | coverage | 仓外 `$env:COVERAGE_FILE` + `-p no:cacheprovider` + 既有 deselect | **≥ 85%**（基线 90.35%） | [x] **90.36%**（`TOTAL 13685 / 1319 miss / 90%`；run = **1928 passed + 1 skipped + 1 deselected**，265.73s；`s4_coverage.txt`） |

## §6 回归（T-R1..5）

| # | 命令 | 目标 | 状态 |
|---|---|---|---|
| **T-R1** | `pytest -q -k a05` | **11 passed** | [x] `11 passed, 1919 deselected` |
| **T-R2** | `pytest -q tests/test_p060b_bus_protocol.py` | 全 passed（含 `stream_pending == 2`） | [x] `7 passed in 0.13s` |
| **T-R3** | `pytest -q -k "p054 or p055"` | 全 passed | [x] `140 passed, 1 skipped, 1789 deselected` |
| **T-R4** | 全量 | = G3 | [x] 见 G3（同一 run） |
| **T-R5** | `pytest -q -k golden` | **25 passed**（Step 8 实测 collect 25/1920，1895 deselected） | [x] `25 passed, 1905 deselected` |

## §7 回退点（R-A06-1..4，只验文档存在性）

| # | 回退点 | DoD | 状态 |
|---|---|---|---|
| **R-A06-1** | 读数两行回滚（含 RESP3 备注） | IMPL §4 表存在且操作可执行 | [x] |
| **R-A06-2** | 删告警调用（含死代码说明） | 同上 | [x] |
| **R-A06-3** | 三处配置同删 | 同上 | [x] |
| **R-A06-4** | 两 fake 双支持 | 同上 | [x] |

## §8 文档同步（DOC）

| # | 项 | DoR | DoD | 状态 |
|---|---|---|---|---|
| **DOC1** | `CHANGELOG.md` 记 A-06 | S4 | `### Changed` 首条含读数（collect 1920→1930 / 10 例 / 1929+1 / 170 / black / 覆盖率） | [x] `### Changed` 首条已落（collect 1920→1930 / S1 8+2 → S2 10 / 1929+1 / mypy 170·0 / black 367 / coverage 90.36%） |
| **DOC2** | `docs/CODE_WIKI.md` 报告产物/服务章节 | S4 | `stream_pending` 语义与阈值告警说明落文 | [x] 新增 **§2.4 服务层总线与积压观测**（`XINFO CONSUMERS` 语义 / `pending_warn_threshold` / 去抖两事件 / O-A06-1 缺口） |
| **DOC3** | 四文档状态收口 | S4 | RESEARCH/DESIGN/IMPL/CHECKLIST 表头与下游链接一致 | [x] 四表头均已改写：RESEARCH「已进 Step 3-9」/ DESIGN「Step 9 已实现并过门禁」/ IMPL「Step 9 已实测」/ 本清单「Step 9 完成」 |
| **DOC4** | `PROGRESS.md`：§1.4.1 A-06 行翻 done（**定点编辑，禁 replace_all**）+ §3.158 Step 7-10 台账 + §9 两处台账订正 + 批次关闭 | S4 | done 行 + §3.158 + L245/L237 订正 + 关闭行 | [x] A-06 行翻 done（含 feat `48eb0e6` + CI run `49324080518`）+ §3.158 七段台账 + L245 总行 / L237 U-VR-1 订正（Step 9 已落）+ 批次关闭行 |

## §9 未决/观察项收口（U/O）

| # | 项 | 裁决 | 状态 |
|---|---|---|---|
| **U-A06-1** | 阈值告警形态/落点/去抖 | D-A06-4 + D-A06-5 | [x] |
| **U-A06-2** | 未知消费者语义 | D-A06-2（返 0） | [x] |
| **U-A06-3** | 多消费者正确性 | D-A06-3（精确匹配） | [x] |
| **U-A06-4** | 心跳格式 | D-A06-6（不变） | [x] |
| **U-A06-5** | 观测面补充 | 不做 → O-A06-1 | [x] |
| **O-A06-1** | pending 未进 readiness/标签 | 登记，留后续 | [x] |
| **O-A06-2** | 无告警 Counter | 登记，运维需要再加 | [x] |
| **O-A06-3** | 行为面 P03-P13 未实测 | Step 9/10 有 Redis 时补跑；无则保留缺口声明 | [ ] 批次关闭保留：本机无 Redis（6379 timeout / Docker `com.docker.service` Stopped / fakeredis 未装），缺口声明随批登记（PROGRESS §3.158），有 Redis 环境时补跑 |
| **O-A06-4** | `run_once` getattr 与 `run` 直调不一致 | 登记 | [x] |
| **O-A06-5** | 阈值抖动迟滞未做 | 登记 | [x] |
| **O-A06-6** | 台账订正 2 处 | DOC4 覆盖 | [x] Step 9 已落：PROGRESS L245 总行翻 done + L237 U-VR-1 注记（`core/lookahead.py` 已完成、原合并建议过期）；DOC4 剩余项随 Step 10 |
| **O-A06-7** | 多 episode 重武装测试绑定（ADD Step 10 审计 3-1：T-08/09 均单 episode，状态机「recovered 后不重置」类缺陷可逃逸；配方 `seq [10_000, 9_000, 10_000]` → 2 high + 2 recovered） | 下个测试批（审计评级低） | [x] |

## §10 Step 8 一致性 / Step 9 TDD / Step 10 验收（待填）

### 10.1 Step 8 一致性复审（机械校验）

> 执行方式：只读机械校验（不改工作树）；全部读数来自 2026-12-13 实测命令输出。

| 校验 | 方法 | 读数 | 状态 |
|---|---|---|---|
| 三对文档标识符对齐 | `Select-String '^\| \*\*F-A06-\d+'` 等逐类计数 | **F 12 / D 8 / INV 8 / T 10 / C 7 / G(IMPL) 8 / G(CHECKLIST) 8 / T-R 5**——全等 | ✅ |
| 清单算术 | `[x]` / `[ ]` 计数 | `[x]` **20**（D1-D7 + R×4 + U×5 + O×4）；验收 `[ ]` **45**；§10 记录位 12；prose 提及 1 → **65 项 + 12 位**，与 §11 表一致（**Step 8 时点**；Step 9 后计数见 §11 = 62/3） | ✅ |
| 门禁算术 | 基线 collect + 新增用例 | 实测 collect **1920**（36.25s）；+10 = **1930**（G1）；全量 1919+10 = **1929+1**（G3） | ✅ |
| **golden 基线（消解 T-R5 争议）** | `pytest --collect-only -q -k golden` | **25/1920 collected（1895 deselected，3.63s）** → T-R5 = **25**；Step 6 静态推算 **22 错误**，已订正 IMPL §7 / 本清单 §6 | ✅ |
| old_string 精确性 | `Select-String -SimpleMatch` 全文唯一性 | OLD1（L245 总行）**1 命中**；OLD2（L237 U-VR-1 注记）**1 命中** | ✅ |
| 章节号占用 | `Select-String '3\.158'` | **0 命中**；PROGRESS 末节 = §3.157 → A-06 用 §3.158 无冲突 | ✅ |
| 红绿态一致 | IMPL §2 S1（8 failed + 2 passed）↔ 本清单 §4 逐例标注 | 10 例形态一一对应（T-02/T-04 天然通过；T-01/03/05/06 assert；T-07..10 TypeError） | ✅ |
| ID 书写形式 | 本清单 D1/T-01 简写 vs DESIGN `D-A06-1`/`T-A06-01` | 仓内既有约定（A-13 清单同型），表头已声明映射，可解码 | P3 备忘 |

**Step 8 一致性结论**：标识符/算术/old_string/章节号/红绿态五项机械校验全通过；唯一实质订正为 **T-R5 = 25（实测）**，并据此推翻 Step 6 的静态推算 22。

### 10.2 Step 9 TDD 记录

| 步 | 读数 | 状态 |
|---|---|---|
| S0 现场 | `git rev-parse --short HEAD` = **`beb7564`**；工作树 = 6 个已改文件 + 1 个新测试 + 4 个未跟踪文档；`pytest --collect-only -q` = **1920 collected in 31.42s** | [x] |
| S1 红 | **8 failed + 2 passed in 0.36s**（T-02/T-04 天然通过；T-01/03/05/06 形如 `assert 0 == 12000`；T-07..10 `TypeError: ConsumerLoop.__init__() got an unexpected keyword argument 'pending_warn_threshold'`）；原始输出 `%TEMP%\a06_step9\s1_red.txt` | [x] |
| S2 绿 | 新文件 **10 passed**；三文件联跑 **25 passed in 0.45s**（10 新 + a05 8 + p060b 7）；`%TEMP%\a06_step9\s2_green.txt` | [x] |
| S3 回归 | 子集：`-k a05` **11 passed** / `-k "p054 or p055"` **140 passed, 1 skipped** / `-k golden` **25 passed**；全量见 G3；black **367 unchanged**（先格式化 2 文件后复检）；mypy **170 files 0** | [x] |
| S4 门禁 | G1 **1930** / G2 **10 passed** / G3 **1929 passed, 1 skipped, 346 warnings in 213.90s** / G4 **170 files 0** / G5 **367 unchanged** / G6 **3 kept, 0 broken** / G7 **EXIT=0** / G8 **90.36%**（阈值 85；1928 passed + 1 skipped + 1 deselected in 265.73s） | [x] |

### 10.3 Step 10 验收（ADD 四阶段 + 取证矩阵 E1-E5）

> 取证矩阵（SPEC_PROCESS 规则 6 形态；等级：E1 可重放命令 / E2 运行时取证 / E3 静态读码绑 commit / E4 盲区扫描 / E5 推测禁入结论）。

| 取证手段（等级） | 覆盖项 | 结果 |
|---|---|---|
| 门禁独立重跑——快门禁 G1 collect（E1） | G1 | ✅ **1930 tests collected in 4.54s** |
| 门禁独立重跑——本批 10 例（E1） | G2/T-01..10 | ✅ **10 passed in 0.14s** |
| 门禁独立重跑——mypy CI 原文 15 目标（E1） | G4/C-A06-2..6 静态面 | ✅ **Success: no issues found in 170 source files** |
| 门禁独立重跑——black 锁版本 26.5.1（E1） | G5 | ✅ **367 files would be left unchanged** |
| 门禁独立重跑——lint-imports / lock（E1） | G6/G7 | ✅ **3 kept, 0 broken** / **EXIT=0** |
| 门禁独立重跑——全量 pytest（E1，后台 279.46s） | G3/T-R4 | ✅ **1929 passed, 1 skipped**（与 Step 9 同值） |
| 门禁独立重跑——coverage 仓外 COVERAGE_FILE（E1，后台 341.65s） | G8 | ✅ **90.36% ≥ 85**（TOTAL 13,685/1,319 miss；1928+1+1 deselected） |
| 回归子集重放（E1） | T-R1/T-R3/T-R5 | ✅ **11 passed** / **140 passed, 1 skipped** / **25 passed**（RULE-5 与 ADD 双 agent 独立重放三文件 **25 passed** 同值） |
| git diff --name-only + 定向路径 diff 空输出（E1） | 红线越界 | ✅ 恰 9 文件（services 4 + tests 2 + CHANGELOG/CODE_WIKI/PROGRESS）；`core/filter/strategies/live/web/batch_backtest/pyproject.toml/uv.lock/tests/golden` 定向 diff **空输出**（65 insertions / 6 deletions） |
| redis-py 8.x 真实签名 + XINFO 回调四表静态对照（E3 @`beb7564` 工作树） | D-A06-1/INV-A06-1 | ✅ `def xinfo_consumers(self, name, groupname)`（core.py L7339-7349）实参次序正确；RESP2 `parse_list_of_dicts`（L271）/ RESP3（L315/L469）全协议 `list[dict]`+str 键+int pending——fake 形状零差 |
| RULE-5 独立 agent 只读复审（异构会话） | 全部 D/INV/C + 测试 10 例 | ✅ **PASS-WITH-COMMENTS 可提交**（0 P1/0 P2/**2 P3 落回**：P3-1 主张口径 9 M vs 6 M——多出 3 文档为 O-A06-6 声明台账动作、无代码面越界；P3-2 DESIGN 行号陈旧已订正落回）；8 项核查全 PASS；E4 声明：真实 Redis 行为面无法独立复现（O-A06-3） |
| ADD 四阶段审计（独立 agent，Phase 0-4） | D-A06-1..8 / INV×8 / C×7 | ✅ **四阶段全 PASS**（0 P1/0 P2/**6 P3**：3-1 多 episode 重武装 → O-A06-7 登记；3-2/3-5/3-6 提示级登记；3-4 伪码形态差异真值表等价无需修复；3-3 DOC 登记面 → 后续批次纪律）；IMPL §3 源码块与实际文件逐字符一致（Phase 2）；逐 hunk 均有设计依据（Phase 3）；E4 盲区扫描 27 处命中 0 未登记消费点；E5（Redis 服务端错误文案同一性）仅进未覆盖清单 |
| feat 提交 + CI 六 job（E1） | 提交面 | ✅ **feat `48eb0e6`**（14 files +1249/−6）推送 → **CI run `49324080518` 六 job 全绿**（quality 6m21s / test 3.11 5m19s / test 3.12 4m9s / lock-check 8s / arch-check 12s / install-check 56s） |

**Step 10 审计结论**：0 P1 / 0 P2，可提交。遗留 O-A06-3（行为面无真实 Redis）+ O-A06-7（多 episode 测试绑定）随批登记。**批次关闭（2026-12-14）**：feat `48eb0e6` + CI run `49324080518` 六 job 全绿，验收统计 **65/66**（唯一开放 = O-3 缺口声明；O-7 登记即闭合）。

## §11 统计

| 类别 | 数量 | 已勾（关闭时点） | 开放 |
|---|---|---|---|
| 文档流程 D | 8 | 8（D8 收口勾） | 0 |
| 代码变更 C | 7 | 7 | 0 |
| 不变式 INV | 8 | 8 | 0 |
| 测试 T | 10 | 10 | 0 |
| 门禁 G | 8 | 8 | 0 |
| 回归 T-R | 5 | 5 | 0 |
| 回退 R | 4 | 4（文档存在性） | 0 |
| 文档 DOC | 4 | 4（DOC4 收口勾） | 0 |
| 未决 U | 5 | 5（Step 3 已裁决） | 0 |
| 观察 O | 7 | 6（O-1/2/4/5/6/7） | 1（O-3：无真实 Redis，缺口声明随批登记） |
| **合计** | **66** | **65** | **1** |

> 口径：R 类只验文档存在性（Step 7 勾）；U 类在 Step 3 已裁决、清单仅做留痕；O-3 依赖真实 Redis，批次关闭保留缺口声明；O-6 由 DOC4 覆盖；O-7 为 Step 10 ADD 审计新增登记（66 = 验收 54 + U 5 + O 7）。**验收定稿 65/66**（唯一开放 = O-3）。
