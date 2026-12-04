# DESIGN — A-01b1 V3 信号时点与掩码拒绝（signal_lag / mask_policy / limitations 1.1）

> **批次**：A-01b1（A-01b 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：**Step 3 完成；Step 4 独立复审 PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 4 P3，已回写，见 §16）——**可进 Step 5**。未写代码、未改 fixture、未提交。
> **上游**：[RESEARCH_a_01b §0/§4/§5/§6](RESEARCH_a_01b_v3_execution_semantics.md)；[RESEARCH_a_01b §13 Step 2 复审](RESEARCH_a_01b_v3_execution_semantics.md)；[REVIEW_framework_audit_final §3.1](REVIEW_framework_audit_final_2026-12-04.md)；[PROGRESS §1.4.1 A-01](PROGRESS.md)。
> **基线**：代码事实绑定 `16e3d1a`（A-01a 关闭提交，工作树仅 docs 变更）。
> **范围裁决**：**A-01b 拆为 A-01b1（本设计）与 A-01b2（后续子批）**。A-01b1 只做**时点 + 掩码**两项；A-01b2 再做**现金守卫 + 整手 + 成本成分**。理由见 §2 D1 与 §7 M10。

---

## 0. 结论摘要

A-01b1 的目标不是“把所有账务问题一次修完”，而是先关闭两项**可执行性语义**缺陷，并保持证据链可归因：

1. **时点**：V3 当前 `signal[i]` 与 `close[i]` 同 bar（C-A01b-1..3）。本设计把默认改为 **`signal_lag=1`**：再平衡日 `i` 用 `signal[i-1]` 决策、`close[i]` 成交。它去掉“用当日收盘信息在当日收盘成交”的不可能假设，同时**不引入 open 数据依赖**。
2. **掩码**：V3 当前缺 `buyable`/`sellable` 时默认全 True（C-A01b-7..8）。本设计把默认改为 **`mask_policy="reject"`**：任一掩码缺失即 `ValueError`，并提供 `mask_policy="allow_missing"` 逃生口（全 True + 一次性 warning）。
3. **结果声明**：`limitations` 升 **schema `1.1`**，新增 `signal_lag`，`masks_applied` 增加 `policy`，`signal_timing` 随 lag 变 `"same_close"`/`"lagged_close"`；`cash_guard`/`lot_rounding`/`cost_model` 仍声明 `False`/`False`/`"flat_rate"`（A-01b2 再改）。

**不变的边界**：

- `_rebalance_kernel` **签名不变**；`_reference_impl.ref_rebalance_kernel` **零改动**（lag 是调用层索引，不是内核语义）。
- `metrics_method` 6 键不变。
- A-01b2 的 `cash_guard`/`round_lot`/`cost_model="components"` **本批不实现**，只在 §13 登记。
- `execution_price="open"` **本批不实现**；`execution_timing` 仍 `"same_close"`。理由见 §7 M2。

**预期门禁影响**：

| 门禁 | 预期 |
|---|---|
| golden G4/G5 | **零重录**（因子矩阵逐日恒定；补全 True 掩码数值不变） |
| cross-engine 5 例 | **零变化**（常量因子/常量价/补全 True 掩码） |
| P-015 B1/B2/B3/B5 | 数值不变（因子恒定） |
| P-015 B4 | **翻转日从 i=3 后移到 i=4**（因子在 i=3 翻转，lag=1 用 i-1 信号）；`_spec` 同步后 G1 parity 仍成立，报告需重生成 |
| `test_a01a` T04/T05 | 需改为 schema 1.1 / `mask_policy="allow_missing"` |
| 全量 collect | 新增 1 个测试文件（约 12 例） |

---

## 1. 问题与目标

### 1.1 问题

A-01a 已把选股方向修正为 long-only，并在结果中声明 `signal_timing="same_close"` / `execution_timing="same_close"` / `masks_applied`。但：

- 声明不等于执行：调用方无法把“同日收盘”改成“滞后一日”；
- 默认动量信号用 `close[i]` 计算、又用 `close[i]` 成交（C-A01b-3）；
- 缺失掩码时静默全 True（C-A01b-8），停牌/涨跌停/ST 可能被买入；
- `limitations` 的 `signal_timing` 是模块常量，不随任何配置变化（C-A01b-14/20）。

### 1.2 目标（A-01b1）

| 目标 | 可验证出口 |
|---|---|
| 默认去除同 bar 决策—成交 | `signal_lag=1`；T-A01b-04/05/06 |
| 缺失掩码默认拒绝 | `mask_policy="reject"`；T-A01b-01/02/03 |
| 结果准确声明时点/掩码策略 | schema 1.1；T-A01b-07 |
| 保持旧行为可复现 | `signal_lag=0` + `mask_policy="allow_missing"`；T-A01b-08 |
| 不破坏 goldens/cross-engine/P-015 对拍 | E1 + P-015 手动复跑 |

### 1.3 非目标（A-01b2 或更后）

- 现金守卫 / 融资成本 / 拒单；
- 100 股整手 / `lot_size`；
- 成本成分（佣金下限 / 印花税 / 过户费 / 滑点）；
- `execution_price="open"` / 次日开盘成交；
- `sellable_mask=False` 的“清零 vs 持有”语义（O-A01b-2）；
- 无效价格导致权重稀释（O-A01b-3）；
- `±inf` 输入校验（O-A01b-4）。

---

## 2. 关键决策（D1-D12）

| ID | 决策 | 选择 | 理由 | 拒绝的替代 |
|---|---|---|---|---|
| **D1** | 批次切分 | **A-01b1 = 时点 + 掩码；A-01b2 = 现金 + 整手 + 成本** | 两项默认变更可做到 golden 零重录；现金/整手会改 G5/P-015 数值，混在一起红→绿不可归因（I1） | M10（一次做完） |
| **D2** | `signal_lag` 默认值 | **默认 `1`**；`0` 为 opt-out | 去掉同 bar  leakage；默认动量信号不再“用今日收盘算、今日收盘买”；当前 golden 因子恒定 → 零重录 | M1（默认 0） |
| **D3** | lag 语义 | 再平衡日 `i` 用 `signal[i-lag]`，仍以 `close[i]` 成交；`i-lag < 0` 时**不调仓**（持仓/现金维持） | 不需要 open；可执行（昨日收盘后决策，今日收盘成交）；实现只在调用层 | M6（改内核签名）、M2（next open） |
| **D4** | `signal_timing` 声明 | lag=0 → `"same_close"`；lag>=1 → `"lagged_close"`；另加整数键 `signal_lag` | 机器可读；保留旧字符串兼容 lag=0 | M11（lag=1 仍写 same_close） |
| **D5** | `mask_policy` 默认值 | **默认 `"reject"`**；合法值 `"reject"`/`"allow_missing"` | 审计明确“掩码缺失拒绝运行”；逃生口保留旧行为 | M3（默认 allow_missing）、M5（bool 开关） |
| **D6** | reject 判定范围 | `buyable` 或 `sellable` **任一缺失**即拒绝 | 两者都影响可交易性；只要求 buyable 会留下 sellable 全 True 的隐性假设 | M4（只要求 buyable） |
| **D7** | `masks_applied` 形态 | `{"buyable": bool, "sellable": bool, "policy": mask_policy}` | 记录“是否传入”与“缺失时怎么处理”，可审计 | M9（保持 2 键） |
| **D8** | schema 版本 | **`1.1`**，非空结果恰 12 键 | 新增 `signal_lag`、`masks_applied.policy`；additive 但形状变，必须升版 | 不升版（消费者无法区分） |
| **D9** | 内核签名 | **不变**；lag/mask 全在 `_rebalance_vectorized` | 避免 numba 签名变更波及 ref/spec/perf；ref 无需改 | M6 |
| **D10** | P-015 规格 | `SPEC_VERSION="1.1"`；`CaseSpec.signal_lag=1`；`_simulate` 用 `factor[i-lag]`；`meta.json` 写 `signal_lag` | 规格是 V3 的声明镜像，必须同步；否则 G1 红 | 不改 spec（G1 必红） |
| **D11** | 调用点迁移 | 20 处 `from_pandas_dataframes` 补全 True 掩码（其中 test_data_v3_compatibility 5 处纯 loader 零改动、test_a01a 走 allow_missing——Step 8 F-4 限定）；golden/cross-engine/benchmark/export_case 同步 | 默认 reject 后必须显式声明；全 True 数值等价 | 保持默认 allow_missing（不满足审计） |
| **D12** | A-01b2 接口预留 | 本批**不加** `cash_guard`/`round_lot`/`lot_size`/`cost_model` 配置；`limitations` 保持 `False/False/"flat_rate"` | 避免“加了配置但未实现”的假声明；A-01b2 独立升 schema 1.2 | 本批加空配置（误导） |

---

## 3. 设计细节

### 3.1 配置面（V3 裸 dict）

`VectorBacktestEngine.__init__`（[engine_v3_vector.py L270-305](../core/engine_v3_vector.py#L270-L305)）新增两个键：

| 键 | 类型 | 默认 | 合法值 | 校验 |
|---|---|---|---|---|
| `signal_lag` | `int` | **1** | `>= 0` | 非 `bool`、非负整数；否则 `ValueError` |
| `mask_policy` | `str` | **`"reject"`** | `"reject"` / `"allow_missing"` | 其他值 `ValueError` |

伪代码：

```python
# __init__ 末尾（unsupported 检查之后）
signal_lag = self.cfg.get("signal_lag", 1)
if isinstance(signal_lag, bool) or not isinstance(signal_lag, int) or signal_lag < 0:
    raise ValueError(f"signal_lag 必须为非负整数，当前为 {signal_lag!r}")

mask_policy = self.cfg.get("mask_policy", "reject")
if mask_policy not in {"reject", "allow_missing"}:
    raise ValueError(
        f"mask_policy 必须为 'reject' 或 'allow_missing'，当前为 {mask_policy!r}"
    )

self._signal_lag = signal_lag
self._mask_policy = mask_policy
self._mask_warning_emitted = False
```

> **不新增配置类**：V3 仍是裸 dict，避免把 V2 `BacktestConfig` 的复杂度引入筛选器。

### 3.2 `_rebalance_vectorized`（[L403-458](../core/engine_v3_vector.py#L403-L458)）

```python
def _rebalance_vectorized(self, date_idx: int, top_n: int) -> None:
    assert self.dl is not None

    # 1) 时点：lag 后取信号；不足 lag 则不调仓
    signal_idx = date_idx - self._signal_lag
    if signal_idx < 0:
        return
    signal = self._signals[signal_idx]

    # 2) 价格：执行仍用当日收盘
    close = self.dl.price_data["close"]
    prices = close[date_idx]

    # 3) 掩码：默认拒绝；allow_missing 时全 True + 一次性 warning
    mask_data = self.dl.mask_data
    missing = [k for k in ("buyable", "sellable") if k not in mask_data]
    if missing:
        if self._mask_policy == "reject":
            raise ValueError(
                "V3 缺少可交易掩码: "
                + ", ".join(missing)
                + "；请传入 buyable/sellable，或显式设置 mask_policy='allow_missing'"
            )
        if not self._mask_warning_emitted:
            logger.warning(
                "V3 mask_policy='allow_missing'：缺少 %s，按全 True 运行；结果不可交易性受限",
                ", ".join(missing),
            )
            self._mask_warning_emitted = True
        buyable = mask_data["buyable"][date_idx] if "buyable" in mask_data else np.ones(
            self.dl.n_stocks, dtype=bool
        )
        sellable = mask_data["sellable"][date_idx] if "sellable" in mask_data else np.ones(
            self.dl.n_stocks, dtype=bool
        )
    else:
        buyable = mask_data["buyable"][date_idx]
        sellable = mask_data["sellable"][date_idx]

    # 4) 其余不变：last_pv / top_n / kernel
    ...
    new_positions, new_cash = _rebalance_kernel(
        positions, cash, last_pv, signal, prices, buyable, sellable, top_n, cost_rate
    )
```

**关键点**：

- `signal` 是 `signal_idx` 行；`prices` 仍是 `date_idx` 行。lag=1 即“昨日信号、今日收盘成交”。
- `i-lag < 0` 时不调仓；`run()` 已在调用前复制 `positions[i]=positions[i-1]`、`cash[i]=cash[i-1]`，所以直接 return 安全（见 [run L352-401](../core/engine_v3_vector.py#L352-L401)）。
- 掩码只检查**键是否存在**；逐日形状/对齐仍由 `DataLoaderV3` 保证（[data_v3.py L117-120](../core/data_v3.py#L117-L120)）。
- `allow_missing` 的 warning 每引擎一次，避免逐日刷屏。

### 3.3 `run()` 交互（[L352-401](../core/engine_v3_vector.py#L352-L401)）

无需改 `run()` 的循环结构，只需确认：

1. `i==0`：估值，不调仓；`signal_idx = -1` 不会被调用。
2. `i>0`：先复制前日持仓/现金；再在 `i % rebalance_freq == 0` 时调 `_rebalance_vectorized(i, top_n)`。
3. `signal_lag=1`、`rebalance_freq=1`：`i=1` 用 `signal[0]`；与旧行为不同，但 golden 因子恒定 → 结果相同。
4. `signal_lag=2`、`rebalance_freq=1`：`i=1` 跳过；`i=2` 用 `signal[0]`；持仓在 `i=1` 维持现金。

### 3.4 `limitations` schema 1.1（[L460-508](../core/engine_v3_vector.py#L460-L508)）

**12 键（顺序固定）**：

```python
limitations = {
    "schema_version": "1.1",
    "purpose": self.purpose,
    "unsupported_features": list(self.unsupported_features),
    "selection_rule": V3_SELECTION_RULE,
    "tie_break": V3_TIE_BREAK,
    "execution_timing": V3_EXECUTION_TIMING,          # "same_close"
    "signal_timing": (
        "same_close" if self._signal_lag == 0 else "lagged_close"
    ),
    "signal_lag": self._signal_lag,                    # 新增
    "cost_model": V3_COST_MODEL,                       # "flat_rate"
    "lot_rounding": V3_LOT_ROUNDING,                   # False（A-01b2）
    "cash_guard": V3_CASH_GUARD,                       # False（A-01b2）
    "masks_applied": {
        "buyable": "buyable" in self.dl.mask_data,
        "sellable": "sellable" in self.dl.mask_data,
        "policy": self._mask_policy,                   # 新增
    },
}
```

**兼容性**：

- 旧键全部保留；`masks_applied` 从 2 键变 3 键，属**形状变更**，schema 必须升 1.1。
- `signal_timing` 在 lag=1 时不再写 `"same_close"`，避免误导；该字段为**派生字段**（由 `signal_lag` 计算），不是独立配置，消费者不得按配置读写（Step 4 F3）。
- **口径澄清**：`execution_timing="same_close"` 只表示“成交价取执行日收盘价”，不再表示“信号与执行同一 bar”；决策滞后由 `signal_lag` / `signal_timing` 表达。这样避免把 lag=1 误读为同日成交。
- `cash_guard` / `lot_rounding` / `cost_model` 本批不变；A-01b2 若改语义，升 1.2。
- 空结果（`_portfolio_value` 为空）仍返回 `{}`，不新增键（沿用 A-01a）。

### 3.5 P-015 规格 1.1（[_spec.py](../scripts/external_benchmark/_spec.py)）

**变更**：

```python
SPEC_VERSION = "1.1"

@dataclass(frozen=True)
class CaseSpec:
    ...
    signal_lag: int = 1
```

`_simulate`（[L128-166](../scripts/external_benchmark/_spec.py#L128-L166)）：

```python
for i in range(1, t):
    qty[i] = qty[i - 1]
    cash[i] = cash[i - 1]
    if i % spec.reb_freq == 0:
        src = i - spec.signal_lag
        if src < 0:
            pv[i] = cash[i] + float(np.sum(qty[i] * close[i]))
            continue
        mask = select_top(factor[src], spec.top_n)
        ...
```

`write_meta` 写 `"signal_lag": spec.signal_lag`（[L213-236](../scripts/external_benchmark/_spec.py#L213-L236)）；`load_meta` 读 `signal_lag`，缺省 1，且 `spec_version` 必须为 `"1.1"`（[L238-243](../scripts/external_benchmark/_spec.py#L238-L243)）。

`export_case.py`（[L44-53](../scripts/external_benchmark/export_case.py#L44-L53)）推荐**显式补全 True 掩码**，不启用 `allow_missing`：

```python
loader = DataLoaderV3.from_pandas_dataframes(
    close=close_df,
    open=close_df,
    high=close_df,
    low=close_df,
    factor_dict={"factor": factor_df},
    buyable=pd.DataFrame(True, index=close_df.index, columns=codes),
    sellable=pd.DataFrame(True, index=close_df.index, columns=codes),
)
engine = VectorBacktestEngine({
    "initial_capital": INIT_CASH,
    "top_n": spec.top_n,
    "rebalance_freq": spec.reb_freq,
    "cost_rate": spec.cost_rate,
    "signal_lag": spec.signal_lag,      # 新增；与 spec 同源
})
```

> `mask_policy="allow_missing"` 虽可跑通，但会在校准脚本产生 warning，且与生产默认不一致；因此 P-015 统一显式传 True 掩码。

**B4 影响**：因子在 `i=3` 从 `[1,2,3,4]` 翻到 `[4,3,2,1]`。旧 spec 在 `i=3` 选新序；lag=1 在 `i=3` 用 `factor[2]`（旧序），`i=4` 才用新序。**翻转日整体后移一天**。G1 仍为 V3↔spec 全等；报告中的 B4 交易/持仓表需重生成。

### 3.6 调用点迁移（20 处 / 11 文件）

| 文件 | 处理 |
|---|---|
| `tests/_golden_cases.py`（[L152-195](../tests/_golden_cases.py#L152-L195)） | 补 `buyable`/`sellable` 全 True；golden JSON 零重录 |
| `tests/test_cross_engine_equivalence.py`（[L75-94](../tests/test_cross_engine_equivalence.py#L75-L94)） | 补全 True 掩码；数值不变 |
| `tests/test_engine_v3.py`（[L45-58](../tests/test_engine_v3.py#L45-L58)） | 补全 True 掩码；`signal_lag` 用默认 1 |
| `tests/test_v3_engine_integration.py` | 补全 True 掩码；核对持仓数断言 |
| `tests/test_metrics_single_source.py` | 补全 True 掩码；`metrics_method` 断言不变 |
| `tests/test_p2_v3_alignment.py` | 补全 True 掩码；结果键子集断言不变 |
| `tests/test_a01a_v3_direction_semantics.py` | T03/T04/T05 改 `mask_policy="allow_missing"`（经 `_run_engine` helper 透传——Step 6 F-1/F-3、Step 8 F-3 同步）；schema 1.1 断言 |
| `tools/benchmark.py`（[L69-77](../tools/benchmark.py#L69-L77)） | 补全 True 掩码 |
| `scripts/external_benchmark/export_case.py` | 补全 True 掩码 + `signal_lag` |
| `scripts/external_benchmark/_spec.py` | 见 §3.5（规格镜像，**非 loader 调用点**——Step 4 F1 标注） |
| `tests/test_numba_jit_performance.py` | 若直接调 kernel 则零改动；若构造引擎则补掩码 |
| `tests/test_data_v3_compatibility.py` | **零改动**（纯 loader 测试，不构造引擎、不 run，reject 不触发——Step 4 F1 补录；5 处调用） |

> **计数口径**：RESEARCH C-A01b-10 的“20 处 / 11 文件”为 grep 命中扣除 `data_v3.py` 定义与 engine docstring 示例后的调用点；Step 5 实施时以 `rg "from_pandas_dataframes\("` 的实际结果为准，并在 IMPL 记录最终清单。

---

## 4. 数据流与控制流

```text
setup(dl)
  └─ _precompute_signals → self._signals（形状不变）

run()
  for i in 0..n_dates-1:
    if i == 0: pv[0] = cash[0]; continue
    positions[i] = positions[i-1]
    cash[i] = cash[i-1]
    if i % rebalance_freq == 0:
      _rebalance_vectorized(i, top_n)
        ├─ signal_idx = i - signal_lag
        ├─ if signal_idx < 0: return
        ├─ signal = self._signals[signal_idx]
        ├─ prices = close[i]
        ├─ masks = mask_data (reject / allow_missing)
        └─ _rebalance_kernel(...) → positions[i], cash[i]
    pv[i] = cash[i] + Σ positions[i] * close[i]

_generate_results()
  └─ limitations(schema 1.1: signal_lag / signal_timing / masks_applied.policy)
```

无新增状态机、无新增 I/O；新增两个实例字段 `_signal_lag` / `_mask_policy` + 一个 warning 标记。

---

## 5. 错误处理与边界

| 场景 | 处理 | 用户可见 |
|---|---|---|
| `signal_lag` 非 int / bool / <0 | `__init__` `ValueError` | 启动即失败，消息含当前值与合法范围；`np.integer` 亦被拒（比现有 `top_n` 无校验更严——Step 4 F4；如需放宽改 `isinstance(x, (int, np.integer))`，Step 5 定） |
| `mask_policy` 非合法值 | `__init__` `ValueError` | 启动即失败，消息含合法值 |
| `buyable` 缺失 + `reject` | `_rebalance_vectorized` `ValueError`（**运行中途 fail-fast**：首个再平衡日抛出，此前日持仓/现金已写入——Step 4 F5；lag=1 时最早 i=1） | 消息含缺失键 + `mask_policy="allow_missing"` 提示 |
| `sellable` 缺失 + `reject` | 同上 | 同上 |
| 两者都缺失 + `allow_missing` | 全 True + 一次 `logger.warning` | 结果 `masks_applied.policy="allow_missing"` |
| `i - signal_lag < 0` | 不调仓，持仓/现金维持 | 无异常；结果 `signal_lag` 如实记录 |
| `top_n <= 0` / `n_selected == 0` | 沿用 A-01a 内核早退 | 不变 |
| 空结果 | `limitations` 不出现；返回 `{}` | 沿用 A-01a |
| `signal_lag=0` + `allow_missing` | 完全复现 A-01a 行为 | 兼容逃生口 |

---

## 6. 不变式（I1-I12）

| ID | 不变式 | 验证 |
|---|---|---|
| I1 | `signal_lag=1` ⇒ 再平衡日 `i` 使用 `signal[i-1]`；`signal_lag=0` 使用 `signal[i]` | T-A01b-04/05 |
| I2 | `i - signal_lag < 0` ⇒ 不调仓，`positions[i]==positions[i-1]`、`cash[i]==cash[i-1]` | T-A01b-06 |
| I3 | 默认 `mask_policy="reject"` ⇒ 任一掩码缺失即 `ValueError` | T-A01b-01/02 |
| I4 | `mask_policy="allow_missing"` ⇒ 全 True 运行，warning 恰一次 | T-A01b-03 |
| I5 | `masks_applied` 恒为 3 键，`policy` 等于配置值 | T-A01b-07 |
| I6 | 非空结果 `schema_version=="1.1"`，`limitations` 恰 12 键 | T-A01b-07 |
| I7 | `signal_timing`：lag=0 → `same_close`；lag>=1 → `lagged_close` | T-A01b-07 |
| I8 | `metrics_method` 6 键与值不变 | 既有 `test_metrics_single_source` |
| I9 | `_rebalance_kernel` 签名不变；`ref_rebalance_kernel` 零改动 | `test_reference_diff` / `test_numba_jit_performance` |
| I10 | golden G4/G5 零重录；cross-engine 5 例零变化 | E1（Step 8 F-2 勘误：原误引 T-A01b-10，该例为非法 mask_policy） |
| I11 | P-015 G1 V3↔spec 仍全等；B4 翻转日后移一天 | 手动 `verify_p015` + T-A01b-12（Step 8 F-2 勘误） |
| I12 | `signal_lag=0` + `allow_missing` 与 A-01a 行为逐值一致 | T-A01b-08 |

---

## 7. 替代方案（拒绝记录）

| 方案 | 描述 | 拒绝理由 | 代价 |
|---|---|---|---|
| **M1 默认 `signal_lag=0`** | 只加配置，默认保持同 bar | A-01b 变成“只加开关”；默认仍不可执行；与审计“成交语义修正”不符 | 省掉 P-015 1.1 迁移，但 P1 语义缺陷保留 |
| **M2 本批改 next-open** | `execution_price="open"` + `signal[i-1]` | 需 open 数据、估值/目标规模/现金路径全变；G5 必重录；P-015 需改更多 | 行为面过大，拆 A-01b2/更后 |
| **M3 默认 `allow_missing`** | 缺掩码仍全 True，只 warning | 不满足审计“掩码缺失拒绝运行”；静默假设仍可能买入停牌/涨跌停 | 零迁移，但缺陷保留 |
| **M4 只要求 buyable** | sellable 缺失仍全 True | sellable 全 True 同样是不安全的可交易假设 | 审计信息不完整 |
| **M5 `allow_missing_masks: bool`** | 用布尔逃生口代替 enum | 未来若加 `"warn"`/`"require_all"` 需再改类型；enum 更可扩展 | 类型迁移一次 |
| **M6 lag 放进 kernel** | 内核多一个 `signal_lag` 参数 | numba 签名变更波及 ref/spec/perf；lag 是索引问题，不是内核语义 | 镜像/性能测试全改 |
| **M7 掩码检查放进 kernel** | 内核内 raise | numba 内异常上下文弱；掩码是调用层职责 | 难诊断 |
| **M8 缺失掩码静默全 True** | 不 warning、不拒绝 | 隐藏假设；用户无法从日志发现 | 审计不可见 |
| **M9 schema 1.1 但 `masks_applied` 保持 2 键** | 只加 `signal_lag` | 无法区分“显式传入”与“缺失后全 True”；policy 丢失 | 审计信息不足 |
| **M10 一次做完现金/整手/成本** | A-01b 全量 | G5/P-015 必重录；红→绿不可归因；与 I1 golden 裁决冲突 | 单批风险过大 |
| **M11 `lag=1` 仍写 `same_close`** | 不改 `signal_timing` | 声明与实际不符，正是 A-01b 要修的问题 | 误导下游 |
| **M12 废弃 V3** | 统一走 V2 | 失去向量化筛选性能与定位 | 删功能，超出 A-01b |

---

## 8. 测试映射

### 8.1 新增 `tests/test_a01b_v3_execution_semantics.py`（约 12 例）

| ID | 用例 | 输入 / 断言 | 预期红/绿 |
|---|---|---|---|
| **T-A01b-01** | `test_missing_both_masks_rejected` | 无掩码、默认 `mask_policy` → `ValueError`，消息含 `buyable`、`sellable`、`allow_missing` | **红**（现静默全 True）→ 绿 |
| **T-A01b-02** | `test_missing_sellable_rejected` | 只传 buyable、默认 → `ValueError`，消息含 `sellable` | **红** → 绿 |
| **T-A01b-03** | `test_allow_missing_runs_all_true` | `mask_policy="allow_missing"`、无掩码 → 可运行；`masks_applied=={"buyable":False,"sellable":False,"policy":"allow_missing"}`；warning 恰一次 | **红**（schema 1.1 键/形状）→ 绿 |
| **T-A01b-04** | `test_signal_lag_uses_previous_day` | 2 股 × 3 日、常量价；factor 日 0 `[1,2]`、日 1 `[2,1]`、日 2 `[1,2]`；`top_n=1`、`rebalance_freq=1`、`signal_lag=1` → 日 1 持仓选 index **1**（日 0 信号），日 2 选 index **0**（日 1 信号） | **红**（现日 1 选 index 0）→ 绿 |
| **T-A01b-05** | `test_signal_lag_zero_is_same_bar` | 同数据、`signal_lag=0` → 日 1 选 index 0、日 2 选 index 1 | 绿（守卫/兼容） |
| **T-A01b-06** | `test_signal_lag_skips_early_rebalance` | `signal_lag=2`、`rebalance_freq=1` → 日 1 无持仓/现金不变；日 2 才建仓 | **红**（现日 1 建仓）→ 绿 |
| **T-A01b-07** | `test_limitations_schema_1_1` | 显式双 True 掩码、`signal_lag=1` → `set(limitations)` 恰 12 键；`schema_version=="1.1"`；`signal_timing=="lagged_close"`；`signal_lag==1`；`masks_applied.policy=="reject"`；`execution_timing=="same_close"`；`lot_rounding is False`；`cash_guard is False`；`cost_model=="flat_rate"` | **红**（现 11 键/1.0）→ 绿 |
| **T-A01b-08** | `test_legacy_mode_reproduces_a01a` | `signal_lag=0` + `mask_policy="allow_missing"` → positions/cash/pv 与 A-01a 同输入逐值一致；`signal_timing=="same_close"`（limitations 仍按 1.1 键集） | 绿（守卫） |
| **T-A01b-09** | `test_invalid_signal_lag_rejected` | `signal_lag=-1` / `True` / `1.5` → `ValueError`；`np.int64(2)` 接受（D-IMPL-1——Step 8 F-3 同步） | **红**（现无校验）→ 绿 |
| **T-A01b-10** | `test_invalid_mask_policy_rejected` | `mask_policy="warn"` → `ValueError` | **红** → 绿 |
| **T-A01b-11** | `test_masks_applied_partial_allow` | 只传 buyable + `allow_missing` → `{True,False,"allow_missing"}`；`signal=[4,3,2,1], top_n=2`、索引 0 不可买 → 选 0/1 后过滤只剩索引 1，不补位 | **红**（schema/policy）→ 绿 |
| **T-A01b-12** | `test_spec_signal_lag_mirror` | B4 数据：`simulate_v3_spec` 在 `i=3` 仍持旧序、`i=4` 才切新序（翻转日后移）；同数据 V3 engine（`signal_lag=1`）逐日 qty/cash/pv 与 spec 相等 | **红**（spec 仍 `factor[i]`，i=3 即翻转）→ 绿 |

### 8.2 既有测试（回归）

| 测试 | 期望 | 说明 |
|---|---|---|
| `tests/test_reference_diff.py` | 绿 | kernel 签名不变；ref 零改动 |
| `tests/test_numba_jit_performance.py` | 绿 | 直接 kernel 调用；性能不变 |
| `tests/test_engine_v3.py` | 绿 | 补全 True 掩码；断言宽（键/形状/正值/持仓变化） |
| `tests/test_v3_engine_integration.py` | 绿 | 补全 True 掩码；核对持仓数/非负断言 |
| `tests/test_metrics_single_source.py` | 绿 | `metrics_method` 不变；补掩码 |
| `tests/test_p2_v3_alignment.py` | 绿 | 结果键子集；补掩码 |
| `tests/test_a01a_v3_direction_semantics.py` | 绿（改 1.1） | T03/T04/T05 改 `allow_missing`（经 `_run_engine` helper 透传——Step 8 F-3 同步）；键集/值断言升 1.1 |
| `tests/test_validation_declaration.py` | 绿 | `KNOWN_LIMITATIONS` 若不动则零影响；若动，`len==5` 同批更新 |
| `tests/_golden_cases.py` G4/G5 | 绿 | 补全 True 掩码；**零重录** |
| `tests/test_cross_engine_equivalence.py` | 绿 | 补全 True 掩码；常量因子/价 → 零变化 |
| `scripts/external_benchmark/verify_p015.py` | 绿（手动） | `SPEC_VERSION=1.1`；B4 翻转日后移；G1 parity 成立 |

### 8.3 TDD 顺序（先红后绿）

1. 写新测试 T-A01b-01..12：01/02/04/06/07/09/10/12 红；03/05/08/11 部分红（schema/policy）或守卫绿。
2. 改 `engine_v3_vector.py`：配置校验 + lag 索引 + mask 拒绝 + limitations 1.1 → 01/02/03/04/05/06/07/08/09/10/11 绿。
3. 改 `_spec.py`（1.1 + lag）+ `export_case.py`（掩码/ lag）+ `meta.json` 迁移 → T12 绿。
4. 迁移调用点（掩码）→ 既有 V3 测试全绿；golden/cross-engine 零变化。
5. 更新 `test_a01a` schema 1.1 → A-01a 测试绿。
6. 重生成 P-015 案例/报告 → 手动 `verify_p015` 绿。
7. 文档/口径表/CHANGELOG/PROGRESS → Step 8 前完成。

---

## 9. 兼容性与影响面

### 9.1 行为影响

| 面 | 影响 | 保护 |
|---|---|---|
| 默认 V3 结果 | `signal_lag=1` → 再平衡使用前一日信号；外部用户结果可能变化 | `signal_lag=0` opt-out；CHANGELOG 明示 |
| 默认掩码 | 缺失即 `ValueError` | `mask_policy="allow_missing"` 逃生；release note |
| `limitations` | schema 1.1；12 键；`masks_applied` 3 键 | 精确键集测试；A-01a 测试同步 |
| golden G4/G5 | 零重录（因子恒定 + 全 True 掩码） | E1 复跑 |
| cross-engine | 零变化（常量因子/价） | E1 复跑 |
| P-015 | spec 1.1；B4 翻转日后移；B1/B2/B3/B5 不变 | `verify_p015` G1；报告重生成 |
| `metrics_method` | 不变 | 既有精确断言 |
| 性能 | lag 为索引减法；掩码检查一次/再平衡；warning 一次 | 现有 5000 股 `<10ms` |

### 9.2 下游消费者核对

| 消费者 | 读取内容 | 影响 |
|---|---|---|
| `tools/benchmark.py` | 4 个指标键 | 无；补掩码后行为按 lag=1 |
| `scripts/external_benchmark/export_case.py` | positions/cash/pv + 自检 | 需补掩码 + `signal_lag`；自检等式不变 |
| `tests/test_metrics_single_source.py` | `metrics_method` 6 键 | 无 |
| `tests/test_a01a_*` | `limitations` 11 键/值 | 改 1.1 |
| 文档/报告 | `limitations`/P-015 数值 | 口径表、APPENDIX、CHANGELOG 同提交 |

### 9.3 文档同一提交

- `docs/BACKTEST_CALIBER_MAPPING.md` §2.1：V3 时点改为“默认 lag 1 日 + 同日收盘成交”；掩码改为“默认拒绝缺失”；limitations 1.1。
- `docs/APPENDIX_p015_external_calibration.md`：B4 重生成；`spec_version=1.1`。
- `CHANGELOG.md` Unreleased：Changed（默认 lag=1、mask reject）、Added（`signal_lag`/`mask_policy`/schema 1.1）。
- `docs/PROGRESS.md`：§3.129 登记 Step 3；Step 9-10 更新状态。
- `core/engine_v3_vector.py` 模块 docstring：`选股语义 (A-01a)` 下补 `时点与掩码 (A-01b1)`。

---

## 10. ADR-0010 三问（自包含口径与迁移最小集）

> 三问：① 是否真被用到（激活条件）？② 放哪层？③ 未激活时副作用是否为 0？

| 新增面 | ① 激活条件 | ② 层级 | ③ 未激活副作用 |
|---|---|---|---|
| `signal_lag` 配置 | 每次构造引擎；默认 1 | Layer-1 代码 | 0：`signal_lag=0` 完全复现旧行为；无 I/O |
| `mask_policy` 配置 | 每次构造引擎；默认 `reject` | Layer-1 代码 | 0：`allow_missing` 复现旧行为；无 I/O |
| `limitations.signal_lag` / `masks_applied.policy` | 每次非空结果 | Layer-1 代码 | 0：不读该键的调用方不变；无 I/O |
| `logger.warning`（allow_missing） | 仅 `allow_missing` 且缺键 | Layer-1 日志 | 0：默认 `reject` 下不触发；每引擎一次 |
| P-015 `SPEC_VERSION=1.1` | 手动校准脚本 | Layer-1 脚本 | 0：不被生产模块 import |
| `meta.json.signal_lag` | 手动校准 | Layer-1 数据 | 0：生产不读 |
| 新增测试文件 | `pytest` 收集 | Layer-1 测试资产 | 0：不被生产 import |
| 文档/口径表/CHANGELOG | 人工阅读 | Layer-0 文档 | 0：无运行时 |

**无新增**：CLI 参数、模块文件、第三方依赖、后台任务、V2 配置类。

---

## 11. 风险与缓解

| 风险 | 缓解 |
|---|---|
| `signal_lag=1` 改变外部用户结果 | CHANGELOG 明示；`signal_lag=0` opt-out；V3 定位为实验性筛选器 |
| `mask_policy="reject"` 破坏现有调用 | 20 处调用同批补全 True 掩码；`allow_missing` 逃生；release note |
| `masks_applied` 形状变更破坏严格消费者 | schema 1.1 + 精确键集测试；A-01a 测试同步；全仓 `assert set(...)` 扫描 |
| P-015 B4 数值漂移 | `_spec` 1.1 同步；G1 parity；报告重生成；APPENDIX 注记 |
| P-015 旧 case dir `spec_version=1.0` 被拒 | 重新 `export_case` 生成；文档标注迁移 |
| golden 意外变化 | 因子恒定 + 全 True 掩码；E1 复跑；若变化，按 I1 裁决 |
| `test_engine_v3` 随机因子断言过紧 | 先补掩码复跑；若个别断言依赖旧时点，改成 `signal_lag=0` 或放宽 |
| 性能回归 | lag 索引减法；掩码每再平衡一次；现有 `<10ms` |
| `signal_lag` bool/浮点误传 | `__init__` 显式校验；T09 |
| `i-lag<0` 首次调仓延后 | T06 明确“不调仓、持仓/现金维持” |

---

## 12. 对 Step 5（实施）的输入

| 阶段 | 任务 | 文件 |
|---|---|---|
| **B1 配置与索引** | `__init__` 校验 `signal_lag`/`mask_policy`；`_rebalance_vectorized` lag 索引 + 缺失掩码拒绝/逃生 | `core/engine_v3_vector.py` |
| **B2 结果声明** | `limitations` 12 键 schema 1.1；`signal_timing`/`signal_lag`/`masks_applied.policy` | `core/engine_v3_vector.py` |
| **B3 规格镜像** | `SPEC_VERSION="1.1"`；`CaseSpec.signal_lag`；`_simulate` lag；`write_meta`/`load_meta`；`export_case` 掩码+lag | `scripts/external_benchmark/_spec.py`、`export_case.py` |
| **B4 测试** | 新增 T-A01b-01..12；迁移 20 处调用；更新 `test_a01a` schema 1.1 | `tests/` |
| **B5 文档** | 口径表、APPENDIX P-015、CHANGELOG、PROGRESS、engine docstring | §9.3 |
| **B6 门禁** | collect / 全量 / golden / p059 / mypy / black / lint-imports / uv lock / `verify_p015` | §8.2 |

**回退点**：

- B1 回退 = 恢复 `signal[i]` + 缺省全 True；新测试回红；`signal_lag=0`/`allow_missing` 可先行灰度。
- B2 回退 = 恢复 11 键 schema 1.0；A-01a 测试回旧断言。
- B3 回退 = `SPEC_VERSION="1.0"`；旧 case dir 可用；P-015 报告回旧值。
- B4 纯测试回退；B5 纯文档回退。

**实施约束**：

1. 先写红测试，再改生产代码；不得先改引擎再补测。
2. 不得改 `_rebalance_kernel` 签名；不得让 `_reference_impl`/`_spec` import 被测实现。
3. 不得改 `metrics_method` 键集。
4. 不得顺手实现 A-01b2 的 cash/lot/cost；不得改 `cash_guard`/`lot_rounding`/`cost_model` 的值。
5. `SPEC_VERSION` 1.1 与 `meta.json` 迁移必须同提交；旧 1.0 case dir 明确拒绝。
6. 口径表/APPENDIX/CHANGELOG/PROGRESS 与代码**同一提交**。
7. `signal_lag=0` + `mask_policy="allow_missing"` 必须逐值复现 A-01a；作为回退/兼容证据。

---

## 13. 未决项登记（四元块）

| ID | 判据 | 触发条件 | 当前倾向 | 证据等级 |
|---|---|---|---|---|
| **U-A01b-4** 现金守卫算法 | 明确缩目标/拒单/融资成本，并给出夹具 | A-01b2 | 缩目标（按可用现金）；默认再裁决 | E3 |
| **U-A01b-5** 整手取整 | 多头 floor、`lot_size=100`，并同步 spec | A-01b2 | floor（与 V2 多头一致） | E3 |
| **U-A01b-6** 成本成分 | 佣金下限/印花税/过户费/滑点字段与默认费率 | A-01b2 | `flat_rate` 默认；`components` opt-in | E3 |
| **U-A01b-8** 是否翻 cash/lot/cost 默认 | golden G5/P-015 重录裁决 | A-01b2 Step 3 | 先保持默认，再单独裁决 | E3 |
| **U-A01b-11** `execution_price="open"` | 是否支持次日开盘；open 缺失回退 | A-01b2 或更后 | 本批不做；保持 `same_close` | E3 |
| **U-A01b-12** P-015 旧 case dir 迁移 | 1.0 → 1.1 重生成范围 | Step 9 | 全量重生成 B1-B5 | E3 |

> 本批**关闭**：U-A01b-1（默认 lag=1）、U-A01b-2（本批 close）、U-A01b-3（mask reject）、U-A01b-7（schema 1.1）、U-A01b-9（镜像同步）、U-A01b-10（拆批）。
> H-A01b-1..3 转 A（T-A01b-04/07/10/11 + E1）；H-A01b-4 转 B（release note）。

---

## 14. Step 4 复审输入

Step 4 由**独立 reviewer**执行（RULE-5），逐条核对：

1. **依据**：D1-D12 是否可追溯到 RESEARCH K/G/U/H；`signal_lag=1` 是否有足够依据（K1/S1/S2），是否过度声称收益影响；`mask_policy="reject"` 是否准确对应审计措辞（锚点 [PROGRESS §1.4.1 A-01 行](PROGRESS.md)“掩码缺失拒绝运行”；终审 §3.1 为覆盖性修正——Step 4 F2 勘误）。
2. **范围**：A-01b1 是否误吞 A-01b2 的 cash/lot/cost；O-A01b-2/3/4 是否被误纳入；`execution_price="open"` 是否被悄悄实现。
3. **时点语义**：`signal[i-1]` + `close[i]` 是否确实可执行；`i-lag<0` 不调仓是否与 `run()` 的复制逻辑一致；`rebalance_freq>1` 时 lag 是否仍正确。
4. **掩码语义**：reject 是否要求两者；`allow_missing` 的 warning 是否恰一次；`masks_applied` 3 键是否必要；T04/T05 迁移是否保留原测试意图。
5. **兼容性**：golden G4/G5 零重录是否成立（因子恒定 + 全 True 掩码）；cross-engine 是否零变化；P-015 B4 翻转日后移是否可接受；`SPEC_VERSION` 1.1 迁移是否完整。
6. **形态**：schema 1.1 是否可机器校验；`signal_timing` 字符串是否够清楚；`signal_lag` 是否应与 `signal_timing` 二选一（避免冗余）。
7. **风险**：外部用户行为变更、旧 case dir 拒绝、`test_engine_v3` 随机因子断言、性能。

> 本文**不预勾选** Step 4 checkbox；复审结论由独立 pass 单独落档。

---

## 15. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 3 DESIGN 初稿：A-01b1 范围（时点+掩码）；D1-D12、I1-I12、M1-M12、T-A01b-01..12、ADR-0010 三问、未决项 U-A01b-4..12；未写代码 |
| 2026-12-04 | v1.1 | Step 4 独立复审回写（F1 P2 + F2-F5 P3）：§3.6 补 test_data_v3_compatibility（纯 loader 零改动）并标注 _spec.py 非调用点；§14.1 补 PROGRESS §1.4.1 措辞锚点；§3.4 明示 signal_timing 派生；§5 注明 np.integer 拒绝与运行中途 fail-fast；新增 §16 |

---

## 16. Step 4 独立复审记录（2026-12-04，独立 agent）

> **复审人**：独立 reviewer（未参与 Step 1-3；RULE-5 异构；输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 1 P2 / 4 P3**；D1-D12 依据可溯、范围无越界、时点/掩码语义读码证实、兼容性论证闭合、形态可机器校验。**可进 Step 5**。
> **基线核实**：HEAD=`16e3d1a`；工作树恰 3 处 docs 变更，行号绑定成立。

### 16.1 判定汇总（§14 七点）

| 点 | 判定 | 要点 |
|---|---|---|
| 1 依据追溯 | 通过 | D1-D12 映射 U-A01b-1/3/7/8/9/10 与 C-A01b-*；lag=1 未声称收益方向；`reject` 逐字对应 PROGRESS §1.4.1“掩码缺失拒绝运行”（F2 勘误锚点） |
| 2 范围边界 | 通过 | 无 cash/lot/cost 配置；O-A01b-2/3/4 列入非目标；无 `execution_price="open"` 实现（§3.5 `open=close_df` 为现有 loader 参数） |
| 3 时点语义 | 通过 | `run()` L383-389 先复制再调仓 → `i-lag<0` return 安全；freq>1 语义正确；G4/G5 因子 np.tile 恒定 + top_n=n_codes → 零重录；cross-engine FACTORS 恒定 → 零变化 |
| 4 掩码语义 | 通过 | D6 成立（内核对不可卖旧持仓强制清零）；warning 一次自洽；T04/T05 因子恒定 → 迁 1.1 意图不变，T05 部分掩码由 T-A01b-11 承接 |
| 5 兼容性 | 通过 | golden/cross-engine 论证闭合；P-015 `_spec`/`verify_p015`/`export_case` 全覆盖；B4 翻转日 i=4 推理正确 |
| 6 形态 | 通过 | 12 键可机器校验；`signal_lag`/`signal_timing` 冗余但 D4/I7 已给派生规则（F3 补注）；§3.1/§3.2 自洽 |
| 7 遗漏与风险 | 通过（1 P2） | rg 独立计数 20 处/11 文件与 RESEARCH 一致；§3.6 表遗漏 test_data_v3_compatibility（F1）；test_engine_v3/integration/numba 断言宽松、lag=1 下成立；"<10ms" 出自 kernel 基准且签名不变 → 有效 |

### 16.2 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **F1（P2）** | §3.6 迁移表遗漏 `tests/test_data_v3_compatibility.py`（L40/56/70/82/101 共 5 处调用）——纯 loader 测试、不构造引擎、不 run，reject 不触发 → 零改动；但表用 `_spec.py`（非调用点）占位，与“11 文件”组成不符 | **已回写**：§3.6 补该文件行（标注零改动），`_spec.py` 行标注“非调用点” |
| F2（P3） | “掩码缺失拒绝运行”溯源应锚定 PROGRESS §1.4.1（A-01 行）而非终审 §3.1（后者为覆盖性修正） | **已回写**：§14.1 补 PROGRESS 锚点 |
| F3（P3） | `signal_timing` 为派生字段，应明示避免被当独立配置 | **已回写**：§3.4 补派生说明 |
| F4（P3） | §3.1 校验拒绝 `np.integer`（`isinstance(np.int64,int)==False`；比现有 `top_n` 无校验更严） | **已回写**：§5 注明；Step 5 实施时决定是否接受 `np.integer` |
| F5（P3） | reject 的 ValueError 在运行中首个再平衡日抛出（非 init/setup 即败），此前日持仓/现金已写入 | **已回写**：§5 标注运行中途 fail-fast；lag=1 最早 i=1，实际影响极小 |

### 16.3 复审边界（诚实声明）

- 本次复审为 E3 静态读码 + 全仓 rg 独立计数；**未跑任何测试/脚本**（pytest、golden、verify_p015 均未执行）。
- “golden 零重录”“P-015 B4 后移”“warning 恰一次”均为静态推演，最终以 Step 9 F5 红→绿与 E1 复跑为准。
- S1-S9 外部来源未重新解析（沿用 RESEARCH §13 复审读数）。
