# CHECKLIST：P-060b 模块级验证（services/live 集成层）

> **批次**: **P-060b**（P-060 三批中的第二批；P-060a 已关闭，P-060c 待启动）
> **上游**: [DESIGN_p060](DESIGN_p060_module_verification.md)（§5 卡片 / §7 覆盖率预算 / §8 G1-G10 / §11 I1-I10 / §13 DoD）· [IMPL_p060b](IMPL_p060b_implementation.md)（§2 C-B01..C-B20 / §3 D-B1..D-B3 / §4 38 例 / §6 门禁 / §9 Step 6 复审）· [REVIEW_p060_step4](REVIEW_p060_step4.md)
> **作者**: DeepSeek-V4.1-Flash（Step 6/8 复审为独立只读 agent，作者≠复审员，RULE-5）
> **状态**: **Step 10 PASS（2026-12-02）→ 批次关闭**（commit `7aae4d2`；CI run **46814693177** 四 job 全绿）
> **实测列规则（RULE-1）**: 仅允许 `✅ + 证据` / `❌ + 证据` / `[待 Step 9]` / `[待 Step 10]`；**禁止预填**

**基线读数（@`4e813b4`）**：collect **1652**（1651 passed + 1 skipped）/ golden **22** / `-k p059` **63** / `-k p060` **54** / mypy **167 files 0** / black **343** / lint-imports **3 kept** / `uv lock --check` **exit 0**。

**本批目标读数**：collect **1690**（+38）/ `-k p060` **92** / `-k p060b` **38** / golden **22 零重录** / p059 **63** / mypy **167·0**（tests 不在门禁范围）/ black **348**（+5）/ lint-imports **3 kept** / `uv lock --check` **0** / 生产四包 + filter/agents **零 diff**。

> **mypy 口径说明（Step 8 P3-3 回写）**：DESIGN §8 G5 的 `160 → 161` 是 P-060 设计基线；当前 HEAD 已因 P-061（`core/trace.py` + `scripts/trace_report.py`）与 U-TSP-1（`core/lookahead.py` + `scripts/lookahead_check.py`）增至 **167**。P-060b 无新增源文件，故目标为 **167 files / 0 error**，与设计基线差 7 个文件属后续批次增量，不是本批回归。

---

## 1. A 组：门禁与 DoD（11 项）

| ID | 验收项 | DoR | 证据出口 | 实测 |
|----|--------|-----|----------|------|
| A1 | **G1 全量**：`MPLBACKEND=Agg python -m pytest tests/ -q` 全绿，collect **1690**（1651 + 38 passed + 1 skipped） | S5 §6 | 命令输出 | ✅ **1689 passed + 1 skipped**（182.06s） |
| A2 | **G2 golden**：`-k golden` = **22**，零重录 | S5 §6 | 命令输出 + `git diff tests/golden` 空 | ✅ **22 passed**；golden 文件零 diff |
| A3 | **G3 P-059**：`-k p059` = **63**，场景库零 diff | S5 §6 | 命令输出 | ✅ **63 passed**；场景库零 diff |
| A4 | **G4 P-060 聚合**：`-k p060` = **92**；`-k p060b` = **38**（±0） | S5 §4 | `--collect-only` | ✅ **92 / 38** |
| A5 | **G5 类型**：DESIGN §8 G5 命令（不含 tests）**167 files / 0 error** | S5 §6 | 命令输出 | ✅ **167 files / 0 error** |
| A6 | **G6 格式**：`black --check .` **348 unchanged**（343 + 5 新文件） | S5 §6 | 命令输出 | ✅ **348 files unchanged** |
| A7 | **G7 覆盖率读数**：covA JSON 记录；`services ≥85%`、`live ≥90%`、`market_gateway ≥75%` | S5 §6 | JSON + 单文件读数 | ✅ services **941/1092 = 86.17%** / live **1556/1693 = 91.91%** / market_gateway **63/63 = 100%** / 四包 **11633/12931 = 89.96%** |
| A8 | **G8 不变式**：`tests/test_invariants.py` 全绿 | S5 §6 | 命令输出 | ✅ 全量轮覆盖，无失败 |
| A9 | **G9 契约**：`tests/test_contract_conformance.py` 全绿 | S5 §6 | 命令输出 | ✅ 全量轮覆盖，无失败 |
| A10 | **G10 场景入口**：`verify_scenario.py --list` = **18 条 / 7 层** | S5 §6 | 命令输出 | ✅ **18 条 / 7/7 层** |
| A11 | **零改动守卫**：生产四包 + filter/agents `git diff` 空；`pyproject.toml`/`uv.lock` 空；`lint-imports` 3 kept；`uv lock --check` exit 0 | DD9 / I6 | 四条命令 | ✅ diff 空；`lint-imports` **3 kept**；`uv lock --check` **exit 0** |

## 2. B 组：交付物（7 项）

| ID | 验收项 | DoR | 证据出口 | 实测 |
|----|--------|-----|----------|------|
| B1 | `tests/test_p060b_market_gateway.py`：**13 例**（T-B01..B05） | S5 §4.1 | `--collect-only` + 读码 | ✅ **13 passed**（0.09s） |
| B2 | `tests/test_p060b_bus_protocol.py`：**7 例**（T-B06..B09） | S5 §4.2 | 同上 | ✅ **7 passed**（0.18s） |
| B3 | `tests/test_p060b_trading_worker.py`：**5 例**（T-B10..B12） | S5 §4.3 | 同上 | ✅ **5 passed**（0.70s） |
| B4 | `tests/test_p060b_ws_api.py`：**6 例**（T-B13..B16） | S5 §4.4 | 同上 | ✅ **6 passed**（0.74s） |
| B5 | `tests/test_p060b_adapters_frames.py`：**7 例**（T-B17..B19） | S5 §4.5 | 同上 | ✅ **7 passed**（0.64s） |
| B6 | **命名/oracle 契约**：全部 `test_p060b_*`；docstring 首行 `T-Bxx \| oracle=`；标签 ∈ DD2 词表 | DD2 | 正则扫描 | ✅ 38 例全部 `test_p060b_` 前缀 + `T-Bxx \| oracle=` 首行 |
| B7 | **零增量**：无新脚本、无新依赖、P-059 资产零 diff | DD1 / I3 | `git status` + 读码 | ✅ 仅 5 测试 + 2 文档新增；`scripts/` 零 diff |

## 3. C 组：不变式（9 项）

| ID | 验收项 | DoR | 证据出口 | 实测 |
|----|--------|-----|----------|------|
| C1 | **I1** golden **22** 零重录；新增用例不得以 golden 为唯一 oracle | DD3 | G2 + docstring 扫描 | ✅ 22 passed；38 例 oracle 均为 contract/invariant/closed-form/cross-check/state/boundary |
| C2 | **I2** collect 只增：1652 → **1690** | DESIGN §11 | `--collect-only` | ✅ **1690** |
| C3 | **I3** P-059 场景库 / `verify_scenario.py` 零 diff；`-k p059` = 63 | DESIGN §11 | `git diff` + 命令 | ✅ 63 passed；零 diff |
| C4 | **I4** 每个被测生产模块 ≥1 个非 golden oracle | DD3 | 逐模块 docstring 扫描 | ✅ market_gateway（invariant/closed-form）/ bus（contract/cross-check）/ worker（state/contract）/ ws-api（contract/state/boundary）/ adapters（cross-check/contract） |
| C5 | **I5** raise 路径有测试或标注不可达 | DESIGN §11 | 用例映射 | ✅ ctp `ChannelUnavailable/ChannelRejected`、broker_api `ChannelUnavailable`、terminal `CapabilityError`、mock `ChannelRejected`、api 500、worker sqlite 异常均覆盖 |
| C6 | **I6** `pyproject.toml` / `uv.lock` 零 diff；无新依赖 | S12 | `git diff` + `uv lock --check` | ✅ 零 diff；`uv lock --check` exit 0 |
| C7 | **I7** 确定性：`-k p060b` 重复 **3 次**计数与结果一致 | DD10 | 三次复跑 | ✅ **38 / 38 / 38**，3.91s / 3.83s / 4.25s |
| C8 | **I10** 时长：单文件 ≤**10s**、全量无覆盖率轮 ≤**300s** | DD10 | `--durations` + 计时 | ✅ 单文件 ≤0.74s；全量 **182.06s**（覆盖率诊断轮 329.59s，按 P-060a 口径不纳入 I10） |
| C9 | **I8** 覆盖率棘轮：本批只记录读数（P-060c 才交付脚本）；不得低于基线 −0.5pp | DESIGN §9 | covA JSON | ✅ 四包 89.96%；core 89.95 / live 91.91 / services 86.17 / strategies 93.54，全部 ≥ 基线 −0.5pp |

## 4. D 组：T-B 逐组验收（19 项 / 38 例）

| ID | 目标与 oracle | 例数 | 证据出口 | 实测 |
|----|---------------|------|----------|------|
| D1 | **T-B01** 确定性 + `tick_seq` 单调 + 价格下限 0.01（invariant/boundary） | 3 | b01a/b/c | ✅ 3 passed |
| D2 | **T-B02** `ts` 三口径 `hz>0 / hz=0 / default`（closed-form） | 3 | b02a/b/c | ✅ 3 passed |
| D3 | **T-B03** publish 载荷键固定 + 空 ticks 不 publish（contract/boundary） | 2 | b03a/b | ✅ 2 passed |
| D4 | **T-B04** `serve` 间隔 / 预置 stop / 心跳可选（closed-form/boundary/contract） | 3 | b04a/b/c | ✅ 3 passed |
| D5 | **T-B05** env 覆盖 + CLI 五参数（contract） | 2 | b05a/b | ✅ 2 passed |
| D6 | **T-B06** publish JSON + stream 四原语往返（contract） | 2 | b06a/b | ✅ 2 passed |
| D7 | **T-B07** InMemory ↔ SyncRedis 同消息同结果（cross-check） | 1 | b07a | ✅ 1 passed |
| D8 | **T-B08** InMemoryAdapter 委托 + AsyncRedisBus 委托（contract） | 2 | b08a/b | ✅ 2 passed |
| D9 | **T-B09** 缺 key/幂等 + 连接失败不静默（boundary/contract） | 2 | b09a/b | ✅ 2 passed |
| D10 | **T-B10** `--with-market` 线程接线（state） | 1 | b10a | ✅ 1 passed |
| D11 | **T-B11** 非法 `--bus` + 不可用 sqlite 路径（boundary/contract） | 2 | b11a/b | ✅ 2 passed |
| D12 | **T-B12** 心跳三元组 + 订单 relay 入 stream（contract/state） | 2 | b12a/b | ✅ 2 passed |
| D13 | **T-B13** `/ws/orders` + `/ws/market` 挂载（contract） | 1 | b13a | ✅ 1 passed |
| D14 | **T-B14** market 鉴权 4401 + 慢消费者 1013（contract/state） | 2 | b14a/b | ✅ 2 passed |
| D15 | **T-B15** hub 缺失不挂载且不抛（boundary） | 1 | b15a | ✅ 1 passed |
| D16 | **T-B16** 401/404/405/422 + 未捕获 500（contract/boundary） | 2 | b16a/b | ✅ 2 passed |
| D17 | **T-B17** ctp 状态映射 + submit 三分支 + 查询（cross-check/contract） | 3 | b17a/b/c | ✅ 3 passed |
| D18 | **T-B18** mock 帧过滤/拒单 + broker_api 占位（contract/state） | 2 | b18a/b | ✅ 2 passed |
| D19 | **T-B19** 无 transport 降级 + terminal 能力（contract） | 2 | b19a/b | ✅ 2 passed |

## 5. E 组：偏差与登记（4 项）

| ID | 验收项 | DoR | 证据出口 | 实测 |
|----|--------|-----|----------|------|
| E1 | **D-B1** 登记：T-B16 只测默认 500；`event_log` 落账不实现、不改生产；**U-P060b-1** 入 PROGRESS（P3 决策） | S5 §3 | IMPL §9 + PROGRESS | ✅ U-P060b-1 已入 PROGRESS §1.4（P3 pending） |
| E2 | **D-B2** 登记：T-B18a 用 `mock.FakeTransport` 覆盖帧行为，T-B18b 覆盖 broker_api 占位 | S5 §3 | 读码 + 用例 | ✅ b18a/b 2 passed |
| E3 | **D-B3** 登记：T-B11a/b 用 argparse `SystemExit(2)` + `sqlite3.OperationalError` 透传 | S5 §3 | 读码 + 用例 | ✅ b11a/b 2 passed |
| E4 | **Step 6 复审**：PASS-WITH-COMMENTS / 0 P1 / 0 P2 / 3 P3 全部回写 IMPL §9 | RULE-5 | IMPL §9 | ✅ 已回写 |

## 6. 范围守卫（机械检查）

| # | 检查 | 命令 | 期望 | 实测 |
|---|------|------|------|------|
| N1 | 生产零 diff | `git diff --stat -- core live services strategies filter agents` | 空 | ✅ 空 |
| N2 | 依赖零 diff | `git diff --stat -- pyproject.toml uv.lock` | 空 | ✅ 空 |
| N3 | 不新增脚本 | `git status --porcelain scripts/` | 空 | ✅ 空 |
| N4 | P-059 零 diff | `git diff --stat -- tests/_scenarios_cases.py scripts/verify_scenario.py tests/golden` | 空 | ✅ 空 |
| N5 | 用例计数 | `pytest -q -k p060b --collect-only` | 38 | ✅ 38 |
| N6 | 无预填 | 本文件 `[待 Step 9]` 计数 | 0 | ✅ 0（仅 E1 `[待 Step 10]`） |
| N7 | oracle 标签 | `grep -c 'oracle=' tests/test_p060b_*.py` | 38 | ✅ 38 |
| N8 | 命名前缀 | `grep -c '^def test_p060b_' tests/test_p060b_*.py` | 38 | ✅ 38 |
