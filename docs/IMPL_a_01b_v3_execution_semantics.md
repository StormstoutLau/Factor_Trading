# IMPL — A-01b1 V3 信号时点与掩码拒绝（signal_lag / mask_policy / limitations 1.1）

> **批次**：A-01b1（A-01b 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：**Step 5 完成；Step 6 独立复审 PASS-WITH-COMMENTS**（1 P1 / 2 P2 / 4 P3，已回写，见 §16）——**可进 Step 7**。未写代码、未改 fixture、未提交。
> **依据**：[DESIGN_a_01b](DESIGN_a_01b_v3_execution_semantics.md)（D1-D12 / I1-I12 / M1-M12 / T-A01b-01..12 / §12 B1-B6 / §16 Step 4 复审）
> **上游**：[RESEARCH_a_01b](RESEARCH_a_01b_v3_execution_semantics.md)（§13 Step 2 复审）；[REVIEW_framework_audit_final §3.1](REVIEW_framework_audit_final_2026-12-04.md)；[PROGRESS §1.4.1 A-01](PROGRESS.md)
> **基线**：代码 `16e3d1a`；本文行号均为基线，Step 9 落码后回填实际行号
> **档位**：T1（Layer-1 运行时行为 + 结果契约 + P-015 规格镜像）

---

## 1. 实施概述

A-01b1 只改 V3 的**时点**与**掩码**，并同步 P-015 规格镜像：

1. **时点**（`core/engine_v3_vector.py::_rebalance_vectorized`）：新增 `signal_lag`（默认 1）；再平衡日 `i` 用 `signal[i-lag]`、`close[i]` 成交；`i-lag < 0` 不调仓。
2. **掩码**（同文件）：新增 `mask_policy`（默认 `"reject"`）；`buyable`/`sellable` 任一缺失即 `ValueError`；`"allow_missing"` 为逃生口（全 True + 一次性 warning）。
3. **结果**（`_generate_results`）：`limitations` 升 schema `1.1`（12 键），新增 `signal_lag`、`masks_applied.policy`；`signal_timing` 随 lag 变 `"same_close"`/`"lagged_close"`。
4. **规格镜像**（`scripts/external_benchmark/_spec.py`）：`SPEC_VERSION="1.1"`；`CaseSpec.signal_lag=1`；`_simulate` 用 `factor[i-lag]`；`write_meta`/`load_meta` 读写 `signal_lag`。
5. **校准脚本**（`export_case.py`）：显式补全 True 掩码；V3 配置传 `signal_lag`。
6. **调用点迁移**：20 处 `from_pandas_dataframes` 补全 True 掩码（数值等价；其中 test_data_v3_compatibility 5 处纯 loader 零改动，test_a01a 走 allow_missing——Step 8 F-4 限定）。
7. **文档**：口径表、APPENDIX P-015、CHANGELOG、PROGRESS、engine docstring。

**不做**：`_rebalance_kernel` 签名变更、`_reference_impl` 改动、A-01b2 的 cash/lot/cost、`execution_price="open"`、V2/config/CLI 改动。

---

## 2. 变更清单（C1-C8）

| ID | 文件 | 类型 | 内容 |
|---|---|---|---|
| **C1** | `core/engine_v3_vector.py` | 修改 | 模块 docstring 增“时点与掩码 (A-01b1)”；常量 schema 1.1 + lagged 常量；`__init__` 校验 `signal_lag`/`mask_policy`；`_rebalance_vectorized` lag 索引 + 掩码策略；`_generate_results` 12 键 |
| **C2** | `scripts/external_benchmark/_spec.py` | 修改 | `SPEC_VERSION="1.1"`；`CaseSpec.signal_lag=1`；`_simulate` 用 `factor[i-lag]`；`write_meta`/`load_meta` |
| **C3** | `scripts/external_benchmark/export_case.py` | 修改 | loader 补 True 掩码；V3 配置传 `signal_lag` |
| **C4** | `tests/test_a01b_v3_execution_semantics.py` | 新增 | 12 例（T-A01b-01..12） |
| **C5** | `tests/test_a01a_v3_direction_semantics.py` | 修改 | `LIMITATION_KEYS` 12 键；T04/T05 改 `mask_policy="allow_missing"`；schema 1.1 |
| **C6** | 现有 V3 调用点 | 修改 | golden/cross-engine/engine_v3/integration/metrics/p2/benchmark 补 True 掩码；`test_data_v3_compatibility` 零改动 |
| **C7** | 文档 5 份 | 修改 | `BACKTEST_CALIBER_MAPPING`、`APPENDIX_p015_external_calibration`、`CHANGELOG`、`PROGRESS`、engine docstring |
| **C8** | 不修改 | — | `tests/_reference_impl.py` / `tests/test_reference_diff.py` / `core/engine_v2.py` / `core/config.py` / `core/config_v2.py` / `core/data_v3.py` / `core/factory.py` / `cli.py` / `tests/golden/*.json` / `tests/test_validation_declaration.py` / `scripts/external_benchmark/verify_p015.py` |

---

## 3. 技术栈与版本

| 组件 | 版本 / 约束 | 验证状态 |
|---|---|---|
| Python | `requires-python = ">=3.11"`；CI 3.11 / 3.12 | 沿用现状 |
| numpy | `>=1.23.0` | 无新增依赖；新增 `np.integer` 类型判断（D-IMPL-1） |
| numba | 可选；`@njit` + fallback | **内核签名不变**；新逻辑全在 Python 调用层 |
| pandas | `>=2.0.0` | 仅测试夹具；`pd.DataFrame(True, ...)` 补掩码 |
| pytest | `>=7.4.0` | 新增 12 个收集用例 |
| black / mypy | `black~=26.0` / `mypy~=2.4.1` | 新测试文件纳入 black；mypy 命令不含 `tests/` |

> **无新增依赖**：Step 6 只需核验“未引入新库/新版本”。

---

## 4. 文件级实施细节

### 4.1 C1 `core/engine_v3_vector.py`

#### 4.1.1 模块 docstring（“选股语义 (A-01a)”之后追加）

```text
时点与掩码 (A-01b1):
    - signal_lag 默认 1：再平衡日 i 用 signal[i-1] 决策、close[i] 成交；i-lag<0 不调仓。
    - signal_lag=0 复现 A-01a 的同 bar 行为。
    - mask_policy 默认 "reject"：buyable/sellable 任一缺失即 ValueError。
    - mask_policy="allow_missing"：全 True + 一次性 warning（旧行为逃生口）。
    - limitations schema 1.1 携带 signal_lag / signal_timing / masks_applied.policy。
```

#### 4.1.2 模块常量（L80-87）

```python
V3_LIMITATION_SCHEMA_VERSION: str = "1.1"   # 1.0 → 1.1
V3_SELECTION_RULE: str = "long_only_signal_desc_top_n"
V3_TIE_BREAK: str = "signal_desc_index_asc"
V3_EXECUTION_TIMING: str = "same_close"
V3_SIGNAL_TIMING: str = "same_close"        # lag=0
V3_SIGNAL_TIMING_LAGGED: str = "lagged_close"  # 新增；lag>=1
V3_COST_MODEL: str = "flat_rate"
V3_LOT_ROUNDING: bool = False
V3_CASH_GUARD: bool = False
```

#### 4.1.3 `__init__`（L270-305；校验插入位在 unsupported 检查 L279-292 之后、`self.dl = None` L294 之前——Step 6 F-5 勘误）

在 `unsupported` 检查之后、`self.dl = None` 之前插入：

```python
        # A-01b1：时点与掩码配置（默认安全值）
        signal_lag = self.cfg.get("signal_lag", 1)
        if (
            isinstance(signal_lag, bool)
            or not isinstance(signal_lag, (int, np.integer))
            or int(signal_lag) < 0
        ):
            raise ValueError(f"signal_lag 必须为非负整数，当前为 {signal_lag!r}")
        self._signal_lag = int(signal_lag)

        mask_policy = self.cfg.get("mask_policy", "reject")
        if mask_policy not in {"reject", "allow_missing"}:
            raise ValueError(
                "mask_policy 必须为 'reject' 或 'allow_missing'，"
                f"当前为 {mask_policy!r}"
            )
        self._mask_policy = mask_policy
        self._mask_warning_emitted = False
```

> **D-IMPL-1**：接受 `np.integer` 并归一为 `int`，拒绝 `bool`/`float`/负数；比 DESIGN §5 的“`np.integer` 也拒”更宽松，属实施级放宽，Step 6 可裁决。

#### 4.1.4 `_rebalance_vectorized`（L403-458）

**替换 L425-436**（信号与掩码块）：

```python
        # A-01b1：lag 后的信号；不足 lag 则不调仓（run 已复制前日持仓/现金）
        signal_idx = date_idx - self._signal_lag
        if signal_idx < 0:
            return
        signal = signal_matrix[signal_idx].astype(np.float64)

        # A-01b1：掩码缺失默认拒绝；allow_missing 为逃生口
        mask_data = dl.mask_data
        missing_masks = [k for k in ("buyable", "sellable") if k not in mask_data]
        if missing_masks:
            if self._mask_policy == "reject":
                raise ValueError(
                    "V3 缺少可交易掩码: "
                    + ", ".join(missing_masks)
                    + "；请传入 buyable/sellable，或显式设置 "
                    "mask_policy='allow_missing'"
                )
            if not self._mask_warning_emitted:
                logger.warning(
                    "V3 mask_policy='allow_missing'：缺少 %s，按全 True 运行；"
                    "结果的可交易性受限",
                    ", ".join(missing_masks),
                )
                self._mask_warning_emitted = True

        buyable_mask = (
            mask_data["buyable"][date_idx]
            if "buyable" in mask_data
            else np.ones(n_stocks, dtype=bool)
        )
        sellable_mask = (
            mask_data["sellable"][date_idx]
            if "sellable" in mask_data
            else np.ones(n_stocks, dtype=bool)
        )
```

其余（`prices`、`last_pv`、kernel 调用、写回）逐字不变。

> **注意**：`signal_idx < 0` 时直接 `return`；`run()` 的 `positions[i]=positions[i-1]`、`cash[i]=cash[i-1]` 已执行（L383-385），所以安全。

#### 4.1.5 `_generate_results`（L476-491）

**替换 limitations 块**：

```python
        limitations = {
            "schema_version": V3_LIMITATION_SCHEMA_VERSION,   # "1.1"
            "purpose": self.purpose,
            "unsupported_features": list(self.unsupported_features),
            "selection_rule": V3_SELECTION_RULE,
            "tie_break": V3_TIE_BREAK,
            "execution_timing": V3_EXECUTION_TIMING,          # "same_close"
            "signal_timing": (
                V3_SIGNAL_TIMING
                if self._signal_lag == 0
                else V3_SIGNAL_TIMING_LAGGED
            ),
            "signal_lag": self._signal_lag,
            "cost_model": V3_COST_MODEL,
            "lot_rounding": V3_LOT_ROUNDING,
            "cash_guard": V3_CASH_GUARD,
            "masks_applied": {
                "buyable": "buyable" in dl.mask_data,
                "sellable": "sellable" in dl.mask_data,
                "policy": self._mask_policy,
            },
        }
```

**键数**：12。`signal_timing` 为派生字段（由 `signal_lag` 计算），不缓存、不单独配置。

### 4.2 C2 `scripts/external_benchmark/_spec.py`

#### 4.2.1 版本与 CaseSpec

```python
SPEC_VERSION = "1.1"   # 1.0 → 1.1

@dataclass(frozen=True)
class CaseSpec:
    case: str
    layer: str
    entry_mode: str
    cost_rate: float
    fees_perturb: float = 0.0
    reb_freq: int = 1
    top_n: int = 2
    signal_lag: int = 1   # 新增
```

#### 4.2.2 `_simulate`（L141-145）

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

其余 sizing/cost/trades 逻辑逐字不变。

#### 4.2.3 `write_meta` / `load_meta`

`write_meta` 的 meta dict 增加：

```python
        "signal_lag": spec.signal_lag,
```

`load_meta` 的 `CaseSpec(...)` 增加：

```python
        signal_lag=raw.get("signal_lag", 1),
```

`spec_version` 强校验（L240）保持不变：**1.0 旧 case dir 会被拒绝**，需重新 `export_case`。

> **D-IMPL-5**：`raw.get("signal_lag", 1)` 只是防御式默认；由于 `spec_version` 必须为 1.1，1.0 目录不会走到这里。

### 4.3 C3 `scripts/external_benchmark/export_case.py`

**loader（L37-43）** 补 True 掩码：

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
```

**engine 配置（L44-51）** 增加：

```python
            "signal_lag": spec.signal_lag,
```

不传 `mask_policy`（掩码已显式提供，默认 `reject` 不触发）。

> **D-IMPL-6**：P-015 统一显式 True 掩码，不启用 `allow_missing`，与生产默认一致且无 warning。

### 4.4 C4 `tests/test_a01b_v3_execution_semantics.py`（新增 12 例）

按 DESIGN §8.1 落 12 个测试；要点：

- 统一 helper `_make_loader(factor, close=None, buyable=None, sellable=None)`；缺省不传掩码。
- T01/T02：默认 `mask_policy` → `pytest.raises(ValueError, match="...")`。
- T03：`mask_policy="allow_missing"`；用 `caplog` 断言 warning 恰 1 条（同一 engine 多日再平衡）。
- T04/T05/T06：2 股 × 3 日、常量价 10；factor 日 0 `[1,2]`、日 1 `[2,1]`、日 2 `[1,2]`；`top_n=1`、`rebalance_freq=1`；断言各日持仓索引。
- T07：显式双 True 掩码 + `signal_lag=1`；`set(limitations)==12 键`；逐值断言 schema 1.1。
- T08：`signal_lag=0` + `allow_missing`；positions/cash/pv 与 A-01a 口径逐值一致。
- T09/T10：`pytest.raises(ValueError)`；T09 另补 `np.int64(2)` 接受的正断言（Step 6 F-6）。
- T11：只传 buyable + `allow_missing`；`masks_applied` 3 键；不补位断言。
- T12：B4 数据；spec 在 `i=3` 仍旧序、`i=4` 切新序；V3 engine 与 spec 逐日 qty/cash/pv 相等。

> 完整用例表见 DESIGN §8.1；本文不重复断言细节，避免两处漂移。

### 4.5 C5 `tests/test_a01a_v3_direction_semantics.py`

- `LIMITATION_KEYS`：增加 `"signal_lag"`（11 → 12）。
- `_run_engine` helper（L93-106）：扩展签名透传 `mask_policy`（T03/T04/T05 经它传参——Step 6 F-3 补录；同步登记 §5）。
- T03（L129-139）：**engine 级无掩码用例**，默认 `reject` 下 i=1 即 ValueError → 配置加 `mask_policy="allow_missing"`（方向/tie 断言意图不变——Step 6 F-1 补录，P1）。
- T04：engine 配置加 `mask_policy="allow_missing"`；断言 `schema_version=="1.1"`、`signal_timing=="lagged_close"`、`signal_lag==1`、`masks_applied=={"buyable":False,"sellable":False,"policy":"allow_missing"}`。
- T05：配置加 `mask_policy="allow_missing"`；`masks_applied` 两次断言均加 `"policy":"allow_missing"`；因子恒定，不补位断言不变。
- 其余 T01/T02/T06/T07/T08/T09 不改（kernel/ref/spec 直调、不经引擎——Step 6 F-1 勘误）。

> **D-IMPL-7**：T04/T05 用 `allow_missing` 保留“无/部分掩码”的测试意图；默认 reject 由 T-A01b-01/02 覆盖。

### 4.6 C6 现有 V3 调用点迁移

| 文件 | 处理 | 数值影响 |
|---|---|---|
| `tests/_golden_cases.py`（L160-166） | loader 补 `buyable`/`sellable` 全 True | 零；golden JSON 零重录 |
| `tests/test_cross_engine_equivalence.py`（L78-84） | loader 补全 True 掩码 | 零（FACTORS 恒定、零费用） |
| `tests/test_engine_v3.py`（L45-50、L185 LargeScale——Step 6 F-4 补录） | loader 补全 True 掩码 | 仅 lag=1 的时点位移；断言宽松 |
| `tests/test_v3_engine_integration.py` | loader 补全 True 掩码 | 同上；核对持仓数断言 |
| `tests/test_metrics_single_source.py`（L45-50） | loader 补全 True 掩码 | 因子恒 1.0 → 零 |
| `tests/test_p2_v3_alignment.py` | loader 补全 True 掩码 | 零（键子集/定位断言） |
| `tools/benchmark.py`（L69-77） | loader 补全 True 掩码 | 性能基准；结果按 lag=1 |
| `tests/test_data_v3_compatibility.py` | **零改动**（纯 loader，不 run） | 零 |
| `tests/test_numba_jit_performance.py` | **两类并存**：3 个 kernel 直调零改动；2 处引擎构造（L246-252、L313-319）补全 True 掩码（Step 6 F-2 落定） | kernel 签名不变 |
| `scripts/external_benchmark/export_case.py` | 见 C3 | B4 翻转日后移 |

### 4.7 C7 文档

| 文件 | 改动 |
|---|---|
| `docs/BACKTEST_CALIBER_MAPPING.md` §2.1 | V3 时点：默认 lag 1 日 + 同日收盘成交；掩码默认拒绝缺失；limitations 1.1 |
| `docs/APPENDIX_p015_external_calibration.md` | `spec_version=1.1`；B4 交易/持仓表重生成；翻转日后移注记 |
| `CHANGELOG.md` Unreleased | Changed：默认 `signal_lag=1`、`mask_policy="reject"`；Added：`signal_lag`/`mask_policy`/schema 1.1；P-015 spec 1.1 |
| `docs/PROGRESS.md` | §3.130 登记 Step 5；Step 9-10 更新状态 |
| `core/engine_v3_vector.py` docstring | 见 §4.1.1 |

---

## 5. 接口签名与回退点

| 接口 | 签名 | 实施位置 | 回退点 |
|---|---|---|---|
| `VectorBacktestEngine.__init__` | `(self, config: Optional[dict] = None)` | C1 §4.1.3 | 删除 `_signal_lag`/`_mask_policy`/`_mask_warning_emitted` 与校验；恢复旧 `__init__` |
| `_rebalance_vectorized` | `(self, date_idx: int, top_n: int) -> None` | C1 §4.1.4 | 恢复 `signal_matrix[date_idx]` + 缺省全 True；T01/02/04/06 回红 |
| `_generate_results` | `(self) -> dict[str, Any]` | C1 §4.1.5 | 恢复 11 键 schema 1.0；T07 与 A-01a T04/T05 回红 |
| `_rebalance_kernel` | `(positions, cash, last_portfolio_value, signal, prices, buyable_mask, sellable_mask, top_n, cost_rate)` | **不变** | 无需回退；C8 |
| `ref_rebalance_kernel` | 同上 | **不变** | 无需回退；C8 |
| `select_top` | `(signal_row: np.ndarray, top_n: int) -> np.ndarray` | **不变** | 无需回退；C8 |
| `CaseSpec` | `dataclass(frozen=True)` + `signal_lag: int = 1` | C2 §4.2.1 | 删除字段；`SPEC_VERSION` 回 1.0 |
| `_simulate` | `(close, factor, spec, size_on) -> dict` | C2 §4.2.2 | 恢复 `factor[i]`；T12 回红 |
| `write_meta` | `(case_dir, spec, codes, t, reb_days) -> None` | C2 §4.2.3 | 删除 `signal_lag` 键；`SPEC_VERSION` 回 1.0 |
| `load_meta` | `(case_dir: Path) -> tuple[CaseSpec, dict]` | C2 §4.2.3 | 恢复旧 `CaseSpec(...)`；1.0 目录可读 |
| `export_case.export` | `(case: str, out_dir: Path) -> None` | C3 | 删除 True 掩码与 `signal_lag`；旧行为 |
| 12 个测试函数 | `() -> None` | C4 | 删除新文件；无生产影响 |
| `_run_engine`（A-01a 测试 helper，L93-106） | 测试内部 helper | C5 §4.5 | 恢复硬编码配置；不透传 `mask_policy`（Step 6 F-3 补录） |

**签名一致性**：全部与 DESIGN §3/§12 一致；无新增公开 API；`limitations` 是结果字典 additive 键，但 12 键/`masks_applied` 形状变属 schema 变更。

---

## 6. 低效操作排除表

| 潜在低效 | 排除措施 |
|---|---|
| 每日复制 `signal`/`close` 矩阵 | `signal_matrix[signal_idx]` / `close[date_idx]` 均为视图/单行；不复制全矩阵 |
| 每日扫描掩码判断可交易性 | 只做 `dict` 成员检查（O(1)）；不 `np.any`/`np.all` 扫描 |
| 每日重复 warning | `_mask_warning_emitted` 每引擎一次；`logger.warning` 仅 `allow_missing` 且缺键 |
| lag 引入额外内核参数 | 不改 `_rebalance_kernel` 签名；lag 只在调用层做一次整数减法 |
| 每日重建 `limitations` | 只在 `_generate_results` 构造一次；12 个标量/短字符串 |
| 每日重算 `signal_timing` | 在 `_generate_results` 用一次条件表达式；不缓存、不逐日 |
| 全量 `pd.DataFrame(True)` 在引擎内 | 仅测试/校准脚本构造掩码；生产引擎不生成 DataFrame |
| P-015 spec 复制 `factor` 矩阵 | `factor[src]` 单行视图；`select_top` 内部只构造 `work` |
| 引擎内 JSON 序列化 | 不序列化；`limitations` 只放 dict/list/bool/str |
| 为 lag 引入新数据结构 | 无；只新增 3 个实例标量字段 |

---

## 7. 兼容性

### 7.1 Python / 依赖

- Python `>=3.11`；CI 3.11 / 3.12；无新 stdlib API。
- numpy `>=1.23`：新增 `np.integer` 类型判断；`np.ones`/`np.float64` 均为现有用法。
- numba 可选：内核签名不变；无 numba 时 fallback 不受影响。
- pandas：仅测试/校准脚本用 `pd.DataFrame(True, ...)`；现有版本支持标量广播。

### 7.2 向后兼容

| 面 | 兼容性 |
|---|---|
| `_rebalance_kernel` / `ref_rebalance_kernel` | 签名不变；零改动 |
| `_generate_results` | 签名不变；12 键 schema 1.1（形状变更） |
| `metrics_method` | 6 键/值不变 |
| `signal_lag=0` | 复现 A-01a 同 bar 行为 |
| `mask_policy="allow_missing"` | 复现 A-01a 缺省全 True 行为 |
| golden G4/G5 | 因子恒定 + 全 True 掩码 → 零重录 |
| cross-engine 5 例 | 常量因子/价 + 全 True 掩码 → 零变化 |
| P-015 B1/B2/B3/B5 | 因子恒定 → 数值不变 |
| P-015 B4 | 翻转日 i=3 → i=4；`_spec` 1.1 同步后 G1 parity 成立 |
| P-015 旧 case dir | `spec_version=1.0` 被拒；需重新 `export_case` |
| 结果消费者 | `metrics_method` 不变；`limitations` 12 键需 A-01a 测试同步；其他消费者只读子集 |
| 外部用户 | 默认 lag=1 / mask reject 属行为变更；CHANGELOG + release note；两个逃生口 |

### 7.3 行为变更清单

1. 默认 `signal_lag=1`：再平衡日 `i` 用 `signal[i-1]`，不再同 bar。
2. `i - signal_lag < 0`：不调仓（持仓/现金维持）。
3. 默认 `mask_policy="reject"`：`buyable`/`sellable` 任一缺失即 `ValueError`。
4. `allow_missing`：全 True + 一次性 warning。
5. `limitations` schema 1.1：新增 `signal_lag`；`signal_timing` 可为 `"lagged_close"`；`masks_applied` 增加 `policy`。
6. P-015 `SPEC_VERSION=1.1`：旧 1.0 case dir 被拒；B4 翻转日后移。

---

## 8. 错误处理实施

| 场景 | 实施 | 测试 |
|---|---|---|
| `signal_lag` bool/float/负数 | `__init__` `ValueError`，消息含当前值 | T09 |
| `signal_lag` `np.integer` | 接受并 `int()` 归一（D-IMPL-1） | T09 旁路 |
| `mask_policy` 非合法值 | `__init__` `ValueError`，消息含合法值 | T10 |
| `buyable`/`sellable` 缺失 + `reject` | 首个再平衡日 `ValueError`，消息含缺失键 + `allow_missing` 提示（运行中途 fail-fast） | T01/T02 |
| 缺失 + `allow_missing` | 全 True + 一次 `logger.warning` | T03/T11 |
| `i - signal_lag < 0` | 直接 `return`；`run()` 已复制前日持仓/现金 | T06 |
| `top_n <= 0` | 内核早退（A-01a 不变） | 既有 |
| `n_selected == 0` | 内核早退（A-01a 不变） | 既有 |
| 信号 NaN | `nan_to_num(nan=0.0)`（A-01a 不变） | 既有 |
| `_portfolio_value` 为空 | `_generate_results` 早退 `{}` | 既有 |
| `self.dl is None` | `run()` 既有 `RuntimeError` | 既有 |

---

## 9. 不变式实施

| ID | 实施位置 | 验证 |
|---|---|---|
| I1 lag 索引 | `_rebalance_vectorized` `signal_idx = date_idx - self._signal_lag` | T04/T05 |
| I2 早退不调仓 | `if signal_idx < 0: return` + `run()` 先复制 | T06 |
| I3 默认拒绝缺失 | `missing_masks` + `_mask_policy=="reject"` raise | T01/T02 |
| I4 allow_missing 一次 warning | `_mask_warning_emitted` 初始化/置位 | T03 |
| I5 `masks_applied` 3 键 | `_generate_results` dict 字面量 | T07/T11 |
| I6 schema 1.1 恰 12 键 | `V3_LIMITATION_SCHEMA_VERSION` + 12 键字面量 | T07 |
| I7 `signal_timing` 派生 | `_generate_results` 条件表达式 | T07/T08 |
| I8 `metrics_method` 不变 | 不动 metrics 块 | 既有 `test_metrics_single_source` |
| I9 kernel/ref 不变 | C8 不修改 | `test_reference_diff`/`test_numba_jit_performance` |
| I10 golden/cross-engine 零变化 | 全 True 掩码 + 因子恒定 | E1（Step 8 F-2 勘误：原误引 T-A01b-10/11） |
| I11 P-015 G1 parity | `_spec` 1.1 同步 | T12 + 手动 `verify_p015` |
| I12 legacy 复现 | `signal_lag=0` + `allow_missing` | T08 |

---

## 10. 测试策略与预期门禁

### 10.1 新增/修改测试

| 类型 | 文件 | 数量 |
|---|---|---|
| 新增 | `tests/test_a01b_v3_execution_semantics.py` | 12 例（T-A01b-01..12） |
| 修改 | `tests/test_a01a_v3_direction_semantics.py` | `LIMITATION_KEYS` + `_run_engine` helper + T03/T04/T05 |
| 修改 | `tests/_golden_cases.py`、`test_cross_engine_equivalence.py`、`test_engine_v3.py`、`test_v3_engine_integration.py`、`test_metrics_single_source.py`、`test_p2_v3_alignment.py`、`test_numba_jit_performance.py`（2 处引擎构造） | 补 True 掩码 |
| 修改 | `tools/benchmark.py`、`scripts/external_benchmark/export_case.py` | 补 True 掩码 + lag |
| 零改动 | `tests/test_data_v3_compatibility.py`、`tests/_reference_impl.py`、`tests/test_reference_diff.py`、`tests/golden/*.json` | — |

### 10.2 预期门禁读数（Step 9 实测为准）

| 门禁 | A-01a 基线 | A-01b1 预期 |
|---|---|---|
| pytest collect | 1699 | **1711**（+12） |
| 全量 | 1698 passed + 1 skipped | **1710 passed + 1 skipped** |
| `-k a01b` | — | **12** |
| `-k a01a` | 10 | **10**（改 1.1 后仍 10） |
| golden | 22 零重录 | **22 零重录** |
| `-k p059` | 63 | **63** |
| mypy | 167 files, 0 | **167 files, 0**（不含 tests） |
| black | 349 | **350**（+1 文件，以实测为准） |
| lint-imports | 3 kept | **3 kept** |
| `uv lock --check` | exit 0 | **exit 0** |
| `NUMBA_DISABLE_JIT=1` reference-diff | 9 passed | **9 passed** |
| `verify_p015`（手动） | 全 PASS | **全 PASS**；B4 翻转日后移 |

> 不预填通过；Step 9 以红→绿两读数记录。collect 1711 为推算，实际以 `pytest --collect-only -q` 为准（RULE-2）。

### 10.3 测试命令（Step 9）

```powershell
$env:MPLBACKEND="Agg"
.venv\Scripts\python.exe -m pytest tests/test_a01b_v3_execution_semantics.py -q
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -k golden
.venv\Scripts\python.exe -m pytest -q -k a01a
.venv\Scripts\python.exe -m pytest -q -k p059
.venv\Scripts\python.exe scripts/external_benchmark/export_case.py --case B4 --out-dir .tmp_p015_cases/B4
.venv\Scripts\python.exe scripts/external_benchmark/verify_p015.py --case-dir .tmp_p015_cases/B1 .tmp_p015_cases/B2 .tmp_p015_cases/B3 .tmp_p015_cases/B4 .tmp_p015_cases/B5 --report docs/APPENDIX_p015_external_calibration.md
```

---

## 11. 实施顺序（S0-S6，先红后绿）

| 步 | 动作 | 预期 |
|---|---|---|
| **S0** | 记录基线：collect 1699 / 全量 1698+1 / golden 22 / `-k a01a` 10 / mypy / black 349 / lint / uv | 基线读数落档 |
| **S1** | 写 `tests/test_a01b_v3_execution_semantics.py`（12 例） | T01/02/04/06/07/09/10/12 **红**；T03/05/08/11 部分红/守卫绿 |
| **S2** | 改 C1 `__init__` + `_rebalance_vectorized` | T01/02/04/05/06/09/10 绿；T03/T11 的 schema/policy 断言留待 S3 转绿（Step 8 F-1） |
| **S3** | 改 C1 `_generate_results` + 改 C5 A-01a 测试（含 T03 与 `_run_engine` helper——Step 6 F-1/F-3） | T07 绿；`-k a01a` 10 绿 |
| **S4** | 改 C2 `_spec.py` + C3 `export_case.py`；重生成 B1-B5；复跑 `verify_p015` | T12 绿；G1 parity；B4 后移 |
| **S5** | 迁移 C6 调用点（全 True 掩码） | 全量/golden/cross-engine 绿；golden 零重录 |
| **S6** | 改 C7 文档 + 跑 §10.3 全门禁 | 全绿；记录 E1 |

**红→绿记录要求**：S1 的失败必须保存为“红读数”（测试名 + 失败原因）；S2-S5 每步记录“转绿读数”；不得只记最终全绿。

---

## 12. 派生实施决策（D-IMPL）

| ID | 决策 | 理由 | 影响 |
|---|---|---|---|
| **D-IMPL-1** | `signal_lag` 接受 `np.integer` 并归一 `int`，拒绝 bool/float/负数 | **Step 6 F-6 裁决接受**：bool 先判顺序正确；`int()` 归一必要（np.int64 进 limitations 后 `json.dumps` 会 TypeError）；T09 补 `np.integer` 正断言 | 比 DESIGN §5/§16-F4 略宽；T09 覆盖 |
| **D-IMPL-2** | 不提供 `allow_missing_masks` 别名；只认 `mask_policy` | 单一配置面，避免两套开关漂移 | 旧用户需改 `mask_policy` |
| **D-IMPL-3** | warning 每 engine 一次，用 `_mask_warning_emitted` | 避免逐日刷屏；可测 | T03 `caplog` |
| **D-IMPL-4** | `signal_timing` 在 `_generate_results` 派生，不缓存 | 单一真相源；避免实例字段不同步 | T07 |
| **D-IMPL-5** | `load_meta` 读 `signal_lag` 默认 1，但 `spec_version` 必须 1.1 | 防御式默认；旧 1.0 目录明确拒绝 | U-A01b-12 |
| **D-IMPL-6** | `export_case` 显式 True 掩码，不启用 `allow_missing` | 与生产默认一致；校准脚本无 warning | C3 |
| **D-IMPL-7** | A-01a T04/T05 用 `allow_missing` 保留原意图 | 默认 reject 由新 T01/T02 覆盖 | C5 |
| **D-IMPL-8** | `SPEC_VERSION` 1.1，不兼容 1.0 meta | 版本化语义；避免静默混用 | 旧 case dir 重生成 |
| **D-IMPL-9** | 现有 V3 测试不显式传 `signal_lag`，用默认 1 | 覆盖默认路径；个别断言若过紧再改 | C6 |
| **D-IMPL-10** | `KNOWN_LIMITATIONS` 本批不动 | 避免 `test_validation_declaration` 的 `len==5` 断言 | C8 |

---

## 13. 风险与缓解（实施级）

| 风险 | 缓解 |
|---|---|
| 默认 lag=1 改变外部用户结果 | CHANGELOG/release note；`signal_lag=0` 逃生；V3 实验性定位 |
| 默认 reject 破坏现有调用 | 20 处调用同批补 True 掩码；`allow_missing` 逃生；错误消息含迁移指引 |
| `masks_applied` 3 键破坏严格消费者 | 全仓 `assert set(...)` 扫描；仅 A-01a 测试需改；schema 1.1 |
| P-015 B4 数值漂移 | `_spec` 1.1 同步；G1 parity；报告重生成；APPENDIX 注记 |
| 旧 1.0 case dir 被拒 | 文档明示；Step 9 全量重生成 B1-B5 |
| `test_engine_v3` 随机因子断言过紧 | S5 复跑；若个别失败，改 `signal_lag=0` 或放宽断言（需记录） |
| 性能回归 | lag 为整数减法；掩码 O(1) 成员检查；kernel 不变 |
| `np.integer` 校验放宽 | D-IMPL-1；T09 覆盖 bool/float/负数 |
| 运行中途 fail-fast 难定位 | 错误消息含缺失键 + `mask_policy` 提示；文档 §8 |

---

## 14. Step 6 复审输入

Step 6 由**独立 reviewer**执行（RULE-5），逐条核对：

1. **C1-C8 完整性**：每个 DESIGN D1-D12 是否有落点；C8 不修改清单是否与“kernel/ref 不变、A-01b2 不做”一致。
2. **签名与回退点**：§5 每个接口是否有签名 + 回退点；回退是否真能恢复 A-01a 行为。
3. **代码级正确性**：`__init__` 校验、`_rebalance_vectorized` lag/掩码、`_generate_results` 12 键是否与 DESIGN §3 逐字一致；`signal_idx<0` 与 `run()` 复制顺序是否安全。
4. **镜像与 P-015**：`_spec` 1.1、`CaseSpec.signal_lag`、`_simulate` `factor[src]`、`write_meta`/`load_meta`、`export_case` True 掩码 + lag 是否完整；B4 后移推理是否成立。
5. **测试映射**：T-A01b-01..12 是否覆盖 D/I；C5/C6 迁移是否保留原测试意图；`test_data_v3_compatibility` 零改动是否成立。
6. **低效排除表**：是否非空且覆盖 lag/掩码/warning/limitations/spec 的真实低效点。
7. **兼容性**：golden/cross-engine/P-015/旧 case dir/外部用户/`test_engine_v3` 随机因子是否都有缓解。
8. **门禁**：§10.2 预期读数是否合理；是否明确“不预填通过、Step 9 实测”。

> 本文**不预勾选** Step 6 checkbox；复审结论由独立 pass 单独落档。

---

## 15. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 5 IMPL 初稿：C1-C8、§5 签名+回退、§6 低效排除、§11 S0-S6、D-IMPL-1..10、T-A01b-01..12 映射；未写代码 |
| 2026-12-04 | v1.1 | Step 6 独立复审回写（F-1 P1 + F-2/F-3 P2 + F-4..F-7 P3）：§4.5 补 T03（allow_missing）与 `_run_engine` helper、直调用例勘误；§4.6/§10.1 numba 两类落定与 L185 补录；§4.1.3 行号勘误；§5 补 helper 登记；§11 S3 同步；§12 D-IMPL-1 记 F-6 裁决（T09 补 np.integer 正断言）；新增 §16 |

---

## 16. Step 6 独立复审记录（2026-12-04，独立 agent）

> **复审人**：独立 reviewer（未参与 Step 1-5；RULE-5 异构；输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **1 P1 / 2 P2 / 4 P3**；C1-C8 映射与代码级细节经读码证实，签名/回退、镜像与 P-015、低效排除、兼容性、门禁均通过；**P1 已回写，可进 Step 7**。
> **基线核实**：HEAD=`16e3d1a`；工作树恰 4 处 docs 变更，行号绑定成立。

### 16.1 判定汇总（§14 八点）

| 点 | 判定 | 要点 |
|---|---|---|
| 1 C1-C8 完整性 | 通过（F-1 回写后闭合） | D1-D12 逐条有落点；C8 与“kernel/ref 不变、A-01b2 不做”一致；C7 五份文档与 DESIGN §9.3 一一对应；唯 C5 漏 T03（F-1，已补） |
| 2 签名与回退点 | 通过 | §5 全部接口有签名+回退；`_generate_results` 回退 11 键与基线 L476-491 键序/键名/嵌套逐字一致 |
| 3 代码级正确性 | 通过 | 插入位（L279-292 后、L294 前）✓；`signal_idx<0` 早退安全（run L383-385 先复制）✓；L426 替换完整、kernel 实参 L445-455 衔接 ✓；12 键字面量与 DESIGN §3.4 一致 ✓；`signal_timing` 派生自洽 ✓；schema 1.1 后 test_a01a L147 确红（预期红）✓；mask_data 为 `Dict[str, np.ndarray]`（data_v3.py L41/L118-120），用法与基线一致 ✓ |
| 4 镜像与 P-015 | 通过 | `_spec` L21/L29-37/L145/L213-251 变更点完整；get_case 无需改（dataclass 默认）；verify_p015 仅读 `meta["n_stocks"]`(L212)/`meta.case`(L340)；B4 i=4 推理成立；B1/B2/B3/B5 因子恒定 |
| 5 测试映射 | 通过（F-1/F-2/F-3 回写后） | C6 行号与基线吻合；test_data_v3_compatibility 5 处纯 loader 零改动成立；T-A01b-01..12 全部有 C4 落点 |
| 6 低效排除表 | 通过 | 9 条均对应真实实现点（单行视图/dict O(1)/warning 门控/limitations 单次构造），无虚构 |
| 7 兼容性 | 通过 | §7.3 六条对应 DESIGN §9.1；pandas≥2.0 标量广播成立；golden 零重录由 `_factor_matrix` np.tile 恒定（_golden_cases.py L76-78）+ top_n=n_codes 闭合 |
| 8 门禁 | 通过 | 1699+12=1711 自洽；CI tests.yml L46 证实 mypy 不含 tests/ → 167 不变；black 全仓含 tests → 350 合理；“不预填通过”已明示 |

### 16.2 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **F-1（P1）** | C5 遗漏 T03：`test_t03_engine_direction_and_tie`（L129-139）经 `_run_engine`（L93-98 不传掩码）构造引擎并 run，默认 `reject` 下 i=1 即 ValueError；原“其余 T01/T02/T03…不改”与码不符（唯 T03 是引擎级无掩码用例，T01/02/06/07/08/09 为 kernel/ref/spec 直调） | **已回写**：§4.5 补 T03 加 `mask_policy="allow_missing"`（方向/tie 断言意图不变）并勘误直调用例清单；§11 S3 同步 |
| **F-2（P2）** | test_numba_jit_performance.py 两类并存：3 个 kernel 直调（零改动）+ 2 个引擎构造（L246-252、L313-319，loader 无掩码 + run，默认 reject 必红）；原“若…则”不可执行，S5 会漏迁移 | **已回写**：§4.6 改写为“2 处补掩码、3 处零改动”；§10.1 同步 |
| **F-3（P2）** | C5 未列 `_run_engine` helper 改动（L99-106 硬编码配置，加 `mask_policy` 须扩展签名）；§5 接口表亦未提及 | **已回写**：§4.5 补 helper 行；§5 补登记行 |
| F-4（P3） | test_engine_v3.py 第二处调用点 L185（LargeScale，无掩码 + run）未被行号清单覆盖 | **已回写**：§4.6 行号补 L185 |
| F-5（P3） | 行号小漂移：§4.1.3 `__init__` 标 L287-305 实为 L270-305；（复审另指 CaseSpec L30-38 一项，本文中不存在该标注，属误报） | **已回写**：§4.1.3 勘误；CaseSpec 无需改 |
| F-6（P3） | D-IMPL-1 裁决：**接受** `np.integer`——bool 先判顺序正确；`int()` 归一必要（np.int64 进 limitations 后 `json.dumps` 会 TypeError）；建议 T09 补 np.integer 正断言 | **已回写**：§12 D-IMPL-1 记裁决；§4.4 T09 增补正断言 |
| F-7（P3） | D-IMPL-5 成立：load_meta L240-241 在构造 CaseSpec 前强校验 spec_version，1.0 目录不会走到默认分支 | 维持；无需改动 |

### 16.3 复审边界（诚实声明）

- 本次复审为 E3 静态读码：未修改任何文件、未写代码、未跑 pytest/golden/verify_p015/export_case。
- §10.2 读数与 B4 数值、“golden 22 零重录”均为静态推演，最终以 Step 9 红→绿两读数为准。
- 未重新解析 RESEARCH S1-S9 外部来源（沿用 RESEARCH §13 读数）。
