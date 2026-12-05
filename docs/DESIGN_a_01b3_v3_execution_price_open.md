# DESIGN — A-01b3 V3 成交价 `execution_price="open"`（Step 3 设计）

> **批次**：A-01b3（A-01b 第三子批；A-01b1/A-01b2 已关闭）
> **日期**：2026-12-05
> **状态**：**Step 3-4 完成**（Step 4 异构复审 PASS-WITH-COMMENTS——0 P1 / 7 P2 / 9 P3 已回写，见 §9）；可进 **Step 5**。未写代码、未改 fixture、未提交。
> **上游**：[RESEARCH_a_01b3](RESEARCH_a_01b3_v3_execution_price_open.md)（v1.0，Step 2 PASS-WITH-COMMENTS）、[RESEARCH_a_01b §5 U-A01b-2](RESEARCH_a_01b_v3_execution_semantics.md)、[DESIGN_a_01a](DESIGN_a_01a_v3_screening_semantics.md)、[DESIGN_a_01b §3.5](DESIGN_a_01b_v3_execution_semantics.md)
> **基线**：代码 `e78e581`；工作树 clean。
> **范围**：新增 `execution_price ∈ {"close","open"}`（默认 `close`）、运行时 `limitations` schema `1.3`、P-015 `SPEC_VERSION="1.3"` 声明；**内核/参考实现零改动**。

---

## 1. 设计目标与边界

### 1.1 目标

1. 让 V3 能以 **T+1 开盘价** 成交（`signal[i-1]` 决策 → `open[i]` 成交），**时点语义**与 V2 `NEXT_OPEN` 对齐；数量/缓冲残差见 U-A01b3-6，不作等值承诺。
2. 默认路径（`execution_price="close"`）**数值零漂移**：golden G4/G5、cross-engine 5 例、P-015 B1-B5 全部不变。
3. `limitations` 如实声明运行时的成交价与时点；schema 升 `1.3`。
4. 封堵前视组合：`signal_lag=0 + execution_price="open"` 直接拒绝。
5. P-015 规格自描述：meta 记录 `execution_price`，`_simulate` 对 `"open"` fail-fast。

### 1.2 非目标（职责外 / 能力边界）

- 翻转默认值为 `open`（需 golden/P-015 重录裁决，另立批）。
- 无效 `open` 值（NaN / ≤0 / 非有限）的逐标的稀释、停牌处理 → A-01c。
- 滑点/冲击/盘口/成交量约束、日内执行、订单生命周期。
- V2 / `core/config.py` / CLI / `factory` 的任何改动。
- 组合级成本、融资成本、强平、`value_buffer`。

---

## 2. 决策表（D1-D12）

| ID | 决策 | 被拒绝的替代方案 | 拒绝理由 / 代价 |
|---|---|---|---|
| **D1** | 配置键 `execution_price`，只接受 str `"close"` / `"open"`，默认 `"close"` | ① 默认 `"open"`；② 允许 `"vwap"` / `"mid"` | ① 爆炸半径不可归因（RESEARCH M-C）；② 无数据列与语义定义，属过度设计 |
| **D2** | 非 str / bool / 其它字符串一律 `ValueError`（`__init__`，先 `isinstance(execution_price, str)` 再判枚举） | 静默回退 `close` | 静默回退会把拼写错误伪装成默认口径；直接做集合成员判定会对 list/dict 抛 `TypeError` 而非 `ValueError`，故先做类型判定 |
| **D3** | `signal_lag=0 + "open"` → `ValueError`（`__init__`） | 允许并写 warning | `factor[i]` 依赖 `close[i]`，在 `open[i]` 成交是明确前视（RESEARCH K3、S1/S2）；warning 会被忽略 |
| **D4** | `open` 缺失 → `ValueError`（`setup()`，拿到 `DataLoaderV3` 后） | ① 回退 `close`；② `run()` 时 KeyError | ① 静默改变口径；② 错误过晚且信息弱。`setup()` 是唯一能同时看到配置与数据的时点 |
| **D5** | 成交价选择：`prices = dl.price_data[key][date_idx]`，`key = "open" if ... else "close"` | 在内核里加价格选择分支 | 内核已以 `prices` 为入参；引擎层单点分支即可，内核零改动（RESEARCH K4） |
| **D6** | 估值固定 `close[i]`：`pv[i] = cash[i] + Σpos[i]×close[i]` | 用成交价估值 | 收盘盯市是 V3/V2 既有口径；用 open 估值会漏掉日内盈亏 |
| **D7** | `limitations` 升 schema `1.3`，新增 `execution_price`，`execution_timing` 按二维表派生 | ① 保持 1.2、只改 `execution_timing` 值；② 用布尔 `execution_at_open` | ① 消费者无法从键集判断字段语义，且默认值需更正；② 与既有字符串枚举风格不一致 |
| **D8** | `execution_timing` 二维表：close/0→`same_close`；close/1→`next_close`；close/≥2→`lagged_close`；open/1→`next_open`；open/≥2→`lagged_open` | 保持 close 恒为 `same_close`、open 恒为 `next_open` | 参考系混乱（一个 bar 相对、一个信号相对）；与 V2 `next_open` 不可比（Step 2 P1） |
| **D9** | 默认 `execution_timing` 由 `same_close` **更正**为 `next_close` | 保留 `same_close` 以免改动 | 默认实际是 `signal[i-1] → close[i]`，即 next-close；保留旧值会让 schema 1.3 继续失真 |
| **D10** | P-015 `SPEC_VERSION="1.3"`；`CaseSpec.execution_price="close"`；meta 读写；`_simulate` 与 `load_meta` 对非 close fail-fast | ① P-015 不动；② `_simulate` 实现 open | ① 外部记录无法自描述；② 未验证语义不得进入对拍规格（同 A-01b2 原则）；`load_meta` 拒绝可覆盖 `run_vectorbt` 的静默 close 风险 |
| **D11** | 内核 `_rebalance_kernel`、`_trade_cost`、`ref_rebalance_kernel` **零改动** | 双价格入参 / 内核分支 | 18→20 参数扩签与全量调用点迁移，本批无收益（RESEARCH M-D） |
| **D12** | 新增测试文件 `tests/test_a01b3_v3_execution_price.py`（T-01..T-16）；同步 3 个既有键集与 P-015 版本断言 | 只改既有测试 | 既有测试按批分文件，新增行为应有独立回归面；键集同步是接口变更的强制项 |

---

## 3. 详细设计

### 3.1 配置面与校验

**新常量**（`core/engine_v3_vector.py` 常量区，与 A-01b1/A-01b2 并列）：

```python
V3_LIMITATION_SCHEMA_VERSION = "1.3"
V3_EXECUTION_PRICE_CLOSE = "close"
V3_EXECUTION_PRICE_OPEN = "open"
V3_EXECUTION_TIMING_SAME_CLOSE = "same_close"
V3_EXECUTION_TIMING_NEXT_CLOSE = "next_close"
V3_EXECUTION_TIMING_LAGGED_CLOSE = "lagged_close"
V3_EXECUTION_TIMING_NEXT_OPEN = "next_open"
V3_EXECUTION_TIMING_LAGGED_OPEN = "lagged_open"
```

> **删除旧常量**：既有 `V3_EXECUTION_TIMING = "same_close"`（L98）在本批移除，其唯一引用（L757）改由 `_execution_timing(...)` 派生，避免“模块常量 + 派生值”双真相源。

**`__init__` 校验顺序**（放在 `signal_lag` 校验之后、`mask_policy` 之前）：

```python
execution_price = self.cfg.get("execution_price", V3_EXECUTION_PRICE_CLOSE)
if not isinstance(execution_price, str) or execution_price not in {
    V3_EXECUTION_PRICE_CLOSE,
    V3_EXECUTION_PRICE_OPEN,
}:
    raise ValueError(
        "execution_price 必须为 'close' 或 'open'，"
        f"当前为 {execution_price!r}"
    )
self._execution_price = execution_price

if self._execution_price == V3_EXECUTION_PRICE_OPEN and self._signal_lag == 0:
    raise ValueError(
        "execution_price='open' 需要 signal_lag>=1；"
        "signal_lag=0 会用当日收盘信号在当日开盘成交（前视）"
    )
```

> 类型说明：先 `isinstance(..., str)` 再判枚举，保证 list/dict/ndarray 等不可哈希输入也抛 `ValueError`（而非 `TypeError`）；`True`/`1` 也因非 `str` 被拒绝。

**`setup()` 校验**（在 `self.dl = data_loader` 之后、初始化仓位之前）：

```python
if self._execution_price == V3_EXECUTION_PRICE_OPEN and "open" not in self.dl.price_data:
    raise ValueError(
        "execution_price='open' 需要 DataLoaderV3 提供 open 价格；"
        "请传入 open=... 或改回 execution_price='close'"
    )
```

### 3.2 价格选择与数据流

`_rebalance_vectorized`（仅一行语义变化）：

```python
price_key = "open" if self._execution_price == V3_EXECUTION_PRICE_OPEN else "close"
prices = dl.price_data[price_key][date_idx].astype(np.float64)
```

其余不变：

- `positions[date_idx]`、`cash[date_idx]` 仍由内核返回；
- `pv[i]` 仍用 `close[i]` 盯市（D6）；
- 成本、守卫试算、整手取整全部使用同一 `prices`（open 或 close），不存在“买入用 open、成本用 close”的混用。

**数据流**：

```
signal[i-lag] ──┐
                ├─→ _rebalance_kernel(prices = price_data[key][i]) → new_positions/new_cash
masks[i] ───────┘
                                      │
                                      └─→ pv[i] = cash[i] + Σ positions[i] × close[i]
```

### 3.3 limitations schema 1.3

15 键（在 1.2 的 14 键上新增 `execution_price`）：

```text
schema_version, purpose, unsupported_features, selection_rule, tie_break,
execution_timing, execution_price, signal_timing, signal_lag,
cost_model, cost_components, lot_rounding, lot_size, cash_guard, masks_applied
```

**派生函数**（模块级，纯函数）：

```python
def _execution_timing(execution_price: str, signal_lag: int) -> str:
    if execution_price == V3_EXECUTION_PRICE_OPEN:
        if signal_lag == 0:
            raise ValueError("execution_price='open' 不允许 signal_lag=0（前视）")
        return (V3_EXECUTION_TIMING_NEXT_OPEN if signal_lag == 1
                else V3_EXECUTION_TIMING_LAGGED_OPEN)
    if signal_lag == 0:
        return V3_EXECUTION_TIMING_SAME_CLOSE
    if signal_lag == 1:
        return V3_EXECUTION_TIMING_NEXT_CLOSE
    return V3_EXECUTION_TIMING_LAGGED_CLOSE
```

> `open + lag=0` 已在 `__init__` 拒绝；函数内仍显式 `raise`，使纯函数在非法输入下不返回误导值（T-13 覆盖）。

**行为变化声明**：默认配置（`close` + `lag=1`）的 `execution_timing` 由 `same_close` 变为 `next_close`。数值路径不变；schema 升版提供版本化契约。

### 3.4 P-015 规格 1.3

| 面 | 设计 |
|---|---|
| `SPEC_VERSION` | `"1.2"` → `"1.3"` |
| `CaseSpec` | 新增 `execution_price: str = "close"`（放在 `signal_lag` 之后） |
| `_simulate` | 在现有 `cash_guard/lot_rounding/cost_model` 早退检查中加入 `or spec.execution_price != "close"`，消息追加“成交价口径” |
| `write_meta` | 写 `"execution_price": spec.execution_price` |
| `load_meta` | 读取 `execution_price=raw.get("execution_price", "close")`；**非 `"close"` 直接 `NotImplementedError`**（覆盖 `run_vectorbt` 只经 `load_meta` 的静默 close 路径）；版本不匹配仍 `ValueError` |
| `get_case` | 不改（全部默认 close） |
| `export_case` | 构造 `VectorBacktestEngine` 时透传 `"execution_price": spec.execution_price`；不另加不可达守卫——`export()` 在写文件前调用 `simulate_v3_spec`（L84），非 close 已由 `_simulate` fail-fast |
| 重导出 | B1-B5 重新导出到 `.tmp_p015_cases/B1..B5`；`v3_results.csv` 数值不变；`meta.json` 版本与键变化 |
| `verify_p015` | 28+1 断言读数不变 |

### 3.5 镜像链与零改动面

| 文件 | 本批动作 |
|---|---|
| `core/engine_v3_vector.py` | 常量 + `__init__` 校验 + `setup` 校验 + 价格选择 + `limitations` 派生 + docstring |
| `tests/_reference_impl.py` | **零改动**（以 `prices` 为入参） |
| `core/engine_v2.py` / `core/data_v3.py` / `core/config.py` / `factory` / CLI | **零改动** |
| `scripts/external_benchmark/_spec.py` | 版本/字段/meta/`_simulate`+`load_meta` fail-fast |
| `scripts/external_benchmark/export_case.py` | 透传 `execution_price`（非 close 由 `_simulate` 在写文件前 fail-fast） |
| `tests/test_a01a...` | 键集 14→15；`schema_version` L156 → 1.3；`execution_timing` L162 → `next_close` |
| `tests/test_a01b...` | 键集 14→15；`schema_version` L205 → 1.3；`execution_timing` L210 → `next_close` |
| `tests/test_a01b2...` | 键集 14→15（L34-49）；`schema_version` L295 → 1.3；`SPEC_VERSION` L354 → 1.3；`test_t11_limitations_schema_1_2` 更名 `_1_3`（无 `execution_timing` 值断言） |
| 测试模块头注释 | a01a/a01b/a01b2 头部的 “schema 1.1/1.2” 文字同步为 1.3 |
| golden `tests/golden/*.json` | **零重录** |
| `core/engine_v3_vector.py` docstring | L43-58 的“同日收盘 / close[i] 成交 / schema 1.1/1.2”改为“默认 next_close / 可配 open / schema 1.3” |
| `docs/BACKTEST_CALIBER_MAPPING.md` | 成交时点行补 `execution_price` 配置与 `next_close` 默认；登记 V2 `execution_price_type`（默认 `OPEN`，含 VWAP/CUSTOM）与 V3 词表的映射差异 |
| `docs/APPENDIX_p015_external_calibration.md` | 1.3 重录注；`verify_p015` 写 `.generated.md`，主文件人工合并，保留旧 §2 读数并 diff |
| `docs/PROGRESS.md` / `CHANGELOG.md` | 批次记录 + “声明更正（数值不变）”条目 |

### 3.6 测试设计（T-A01b3-01..16）

| ID | 断言 | 类型 |
|---|---|---|
| T-01 | 默认配置：`execution_price=="close"`、`execution_timing=="next_close"`；持仓/现金/NAV 与 A-01b2 基线容差一致 | 默认零变化 |
| T-02 | `open` 生效（钉死 `top_n=1`、`cost_rate=0`、`rebalance_freq=1`、单标的入选）：`open[1] != close[1]`；`positions[1] = capital/open[1]` 精确成立，且 ≠ `capital/close[1]` | 正例 |
| T-03 | 收盘盯市：`pv[1] = cash[1] + Σpos[1]×close[1]`；intraday 盈亏被计入 | 正例 |
| T-04 | 卖出用 open（`rebalance_freq=1`）：日 1 买入 A，日 2 信号切换清仓；卖出回款按 `open[2]` 计 | 正例 |
| T-05 | 成本用 open（参数化 `cost_model`：flat 与 components）：成本按 open 计；`cash` 与手算一致 | 正例 |
| T-06 | 守卫 + open：`cash[1:] >= 0`；守卫缩买以 open 价格计算 | 组合 |
| T-07 | 整手 + open：`positions % 100 == 0` | 组合 |
| T-08 | `open` 缺失 → `setup()` 抛 `ValueError`，消息含 `open` 与 `execution_price` | 反例 |
| T-09 | `lag=0 + open` → `__init__` 抛 `ValueError` | 反例 |
| T-10 | 非法值参数化：`True` / `1` / `"CLOSE"` / `"vwap"` / `None` / `[]` → `ValueError` | 反例 |
| T-11 | limitations schema 1.3：键集恰 15；`execution_price` / `execution_timing` 随配置；`cost/lot/cash` 键保持 | 接口 |
| T-12 | 二维派生表 5 个合法组合逐一断言（参数化） | 接口 |
| T-13 | `_execution_timing` 纯函数：close/0、close/1、close/2、open/1、open/2；`open/0` 抛 `ValueError` | 单元 |
| T-14 | P-015 1.3：`SPEC_VERSION`；B1-B5 默认对拍（qty/cash/pv）；`CaseSpec(case="B1", layer="L0", entry_mode="orders", cost_rate=0.0, execution_price="open")` → `simulate_v3_spec` `NotImplementedError`；`load_meta` 对 open meta `NotImplementedError`；close meta 读写 roundtrip | 镜像 |
| T-15 | **引擎集成差分**：同一 open/close 双列夹具下，`execution_price="open"` 的逐日 positions/cash 与“手工用 `ref_rebalance_kernel` + open 成交 + close 盯市”的参考路径一致（默认与 `cash_guard=True` 两路径） | 差分 |
| T-16 | golden G5 默认复跑：`final_value` 容差内不变；`tests/golden/` 零 diff | 回归 |

> 参数化会把 16 个函数展开为约 24-28 个收集项；实际数以 `--collect-only` 为准（RULE-2，不用 `-k` 总数反推）。

---

## 4. 接口签名

```python
# 配置（dict，无新增类）
{
    "execution_price": "close" | "open",   # 默认 "close"
}

# 结果（additive）
results["limitations"]["schema_version"] == "1.3"
results["limitations"]["execution_price"] == "close" | "open"
results["limitations"]["execution_timing"] == "same_close" | "next_close" | "lagged_close" | "next_open" | "lagged_open"

# P-015
CaseSpec(..., execution_price: str = "close")
SPEC_VERSION == "1.3"
```

**回退点**：

1. 若 Step 9 发现默认路径数值漂移，回退 `_rebalance_vectorized` 的价格选择为恒定 `close`，**并在 `__init__` 拒绝 `open`（或删除该键）**——不实现即不接受，禁止“接受 open 但按 close 成交”的静默错报；声明更正面（`next_close`）可保留。
2. 若 schema 1.3 引起下游键集测试连锁红，回退 D7/D9（保持 1.2 + `same_close`），仅保留 open 的 `next_open` 声明——但该回退需在 CHECKLIST §10 显式登记为“未采纳”，并说明声明失真仍存在。
3. 若 P-015 1.3 重导出异常，回退 `_spec.py`/`export_case.py` 与 T-14 对应断言，P-015 保持 1.2；引擎面（open 能力）不受影响。

---

## 5. 兼容性与风险

| 风险 | 等级 | 缓解 |
|---|---|---|
| 下游读取 `execution_timing=="same_close"` 的断言变红 | P2 | 同批更新 a01a/a01b 断言；schema 升 1.3；CHANGELOG 明示“声明更正，数值不变” |
| 调用方把 `execution_price` 传成 bool/int/容器 | P3 | `isinstance(str)` + 枚举双重判定；T-10 覆盖 |
| `open` 数据形状/索引与 close 不一致 | P3 | 引擎不交叉校验（与 close 契约同构）；O-A01b3-3 声明 |
| 掩码用当日收盘/涨跌停构造，却用 open 成交 | P2 | 掩码由调用方提供；文档/口径表声明“open 成交应与 open 口径掩码配对”，否则构成前视（K7 只声明一致性收益，不保证调用方构造正确） |
| 外部 P-015 记录仍为 1.2 | P3 | 重导出 B1-B5 + APPENDIX 注记；旧 meta 按 `ValueError` 拒绝；open meta 按 `NotImplementedError` 拒绝 |
| 无效 open 值导致 NaN | P2（已知） | 不在本批；A-01c 统一处理（U-A01b3-2） |

---

## 6. ADR-0010 三问

1. **放哪层？** Layer-1（运行时配置 + 结果声明 + 测试）；无新服务/依赖。
2. **激活条件？** 调用方显式传 `execution_price="open"`；默认不激活。P-015 侧在 `CaseSpec` 非 close 时 `_simulate` fail-fast，`load_meta` 对 open meta 同样 fail-fast（覆盖 `run_vectorbt` 的静默 close 路径）。
3. **未激活副作用 = 0？** 数值副作用 0；**声明副作用 1**——默认 `execution_timing` 由 `same_close` 更正为 `next_close`。该副作用已在 D9/§5/CHANGELOG 显式登记，并通过 schema `1.3` 版本化，不属于静默变更。

---

## 7. 未决项承接

| 来源 | 项 | 本设计处置 |
|---|---|---|
| U-A01b3-1 | 默认翻 open | 不做（D1） |
| U-A01b3-2 | 无效 open 值 | 不做（§1.2） |
| U-A01b3-3 | lag=0 + open | 拒绝（D3） |
| U-A01b3-4 | open + 守卫/整手/成分 | 允许（T-06/T-07） |
| U-A01b3-5 | P-015 模拟 open | fail-fast（D10） |
| U-A01b3-6 | 跨引擎严格相等 | 不追求；open 口径只承诺“时点语义对齐”，数量/缓冲残差见 U-6；T-15 改为引擎↔参考实现集成差分 |
| U-A01b3-7 | execution_timing 词表 | 二维表（D8） |

---

## 8. 预期门禁（Step 9 目标值，非实测）

| 门禁 | 预期 |
|---|---|
| collect | 1748 → 约 1772-1776（新增 16 函数、参数化后约 24-28 项） |
| 全量 | 新增项全绿；既有 1747+1 不回归 |
| `-k a01b3` | 与 collect 新增项一致 |
| `-k a01a` / `-k a01b` / `-k a01b2` | 11 / **50 + a01b3 新增项（约 76）** / 37；A-01b1/A-01b2 的 50 基线须排除 a01b3 才可比 |
| golden | 22 用例零重录，容差内零漂移 |
| `verify_p015` | 28+1 读数不变（meta 版本 1.3） |
| mypy / black / lint-imports / uv | **167 files 0**（CI 同款 15 目标，排除 `tests`；`_spec.py` 在检查范围）/ **352 unchanged**（+1 新测试文件）/ 3 kept / exit 0 |
| `NUMBA_DISABLE_JIT=1` | reference-diff + a01a + a01b + a01b3 全绿 |

---

## 9. Step 4 复审记录

**第一轮（2026-12-05，独立 agent，未参与写作）**：结论 **PASS-WITH-COMMENTS**——0 P1 / 7 P2 / 9 P3，可进 Step 5；P2-1/P2-3/P2-5 须先回写，其余落 IMPL/CHECKLIST。

| 级别 | 发现 | 回写位置 / 处置 |
|---|---|---|
| P2-1 | 回退点 1 会让 open 被接受却按 close 成交（静默错报） | §4 回退 1 改为“同时拒绝 open 或删键” |
| P2-2 | T-15 只测内核↔参考，未经过引擎取价 | §3.6 T-15 改为引擎集成差分（open 成交 + close 盯市） |
| P2-3 | 测试数 14/16 不一致 | D12 与 §3.6 标题统一为 01..16 |
| P2-4 | 缺文档影响面 | §3.5 新增 docstring/口径表/APPENDIX/PROGRESS/CHANGELOG/测试头注释行 |
| P2-5 | 旧 `V3_EXECUTION_TIMING` 常量未处置（双真相源） | §3.1 明确删除旧常量，L757 改用派生函数 |
| P2-6 | `run_vectorbt` 只经 `load_meta`，open meta 会静默按 close 跑 | D10/§3.4 改为 `load_meta` 对非 close fail-fast |
| P2-7 | “与 V2 同口径”过强 | §1.1 目标 1 改为“时点语义对齐”，残差见 U-6 |
| P3-1..9 | fixture 钉死、非法输入抛错、`isinstance`、CaseSpec 全参、export 不可达守卫、掩码前视、逐文件改动点、verify 写 `.generated.md`、V2 `execution_price_type` 映射 | 分别回写至 §3.6 T-02/04/13/14、§3.1、§3.4、§3.5、§5 |

> 复审边界：文档级只读核对 + 代码行号核验，未执行 pytest；预期门禁为 Step 9 目标值。
