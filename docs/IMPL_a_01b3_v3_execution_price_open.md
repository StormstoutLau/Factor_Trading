# IMPLEMENTATION — A-01b3 V3 成交价 `execution_price="open"`（Step 5 实施）

> **批次**：A-01b3
> **日期**：2026-12-05
> **状态**：**Step 5-6 完成**（Step 6 异构复审 PASS-WITH-COMMENTS——0 P1 / 2 P2 / 9 P3 已回写，见 §8）；可进 **Step 7**。未写代码、未改 fixture、未提交。
> **上游**：[DESIGN_a_01b3](DESIGN_a_01b3_v3_execution_price_open.md)（v1.0，Step 4 PASS-WITH-COMMENTS）、[RESEARCH_a_01b3](RESEARCH_a_01b3_v3_execution_price_open.md)（v1.0）
> **代码基线**：`e78e581`；工作树 clean。

---

## 1. 改动清单（C1-C8）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/engine_v3_vector.py` | 常量区：schema `1.2`→`1.3`；新增 2 个价格常量 + 5 个时点常量；**删除** `V3_EXECUTION_TIMING` | 声明 |
| **C2** | 同上 | 新增模块级纯函数 `_execution_timing(execution_price, signal_lag)` | 新增 |
| **C3** | 同上 | `__init__`：解析/校验 `execution_price`；拒绝 `lag=0 + open` | 校验 |
| **C4** | 同上 | `setup()`：`open` 缺失 fail-fast | 校验 |
| **C5** | 同上 | `_rebalance_vectorized`：价格列选择（close/open） | 行为（opt-in） |
| **C6** | 同上 | `_generate_results`：`execution_timing` 派生 + 新增 `execution_price` 键 | 声明 |
| **C7** | `scripts/external_benchmark/_spec.py`、`export_case.py` | SPEC_VERSION 1.3、CaseSpec +1 字段、meta 读写、`_simulate`/`load_meta` fail-fast、export 透传 | 镜像 |
| **C8** | `tests/test_a01b3_v3_execution_price.py` + 3 个既有测试 | 新增 16 函数；键集/schema/时点断言同步 | 测试 |
| **零改动** | `tests/_reference_impl.py`、`core/engine_v2.py`、`core/data_v3.py`、`core/config.py`、`factory`、CLI、golden JSON | 不编辑 | —— |

---

## 2. 文件级落码

### 2.1 `core/engine_v3_vector.py`

**(a) 模块 docstring（L43-58）——改写既有陈述 + 追加新块**

- L43 “结果 limitations 块携带同日收盘” → “结果 limitations 块携带 `execution_price` 与派生 `execution_timing`（默认 `next_close`）”。
- L50/L57 的 “schema 1.1/1.2” → “schema 1.3”；如保留批次沿革，须标注“1.1/1.2 为历史版本，当前为 1.3”。
- 在 `账务与成本 (A-01b2)` 之后追加：

```text
成交价 (A-01b3):
    - execution_price 默认 "close"：再平衡日 i 用 close[i] 撮合与计费。
    - execution_price="open"：用 open[i] 撮合与计费（信号仍来自 i-signal_lag）。
      要求 signal_lag>=1 且 DataLoaderV3 提供 open；否则 ValueError。
    - 估值始终用 close[i] 盯市（pv = cash + Σpos×close）。
    - limitations schema 1.3 携带 execution_price；
      execution_timing 由 (execution_price, signal_lag) 派生：
      close/0=same_close, close/1=next_close, close/≥2=lagged_close,
      open/1=next_open, open/≥2=lagged_open。
```

**(b) 常量区（L94-105）**

```python
V3_LIMITATION_SCHEMA_VERSION: str = "1.3"
V3_SELECTION_RULE: str = "long_only_signal_desc_top_n"
V3_TIE_BREAK: str = "signal_desc_index_asc"
V3_SIGNAL_TIMING: str = "same_close"
V3_SIGNAL_TIMING_LAGGED: str = "lagged_close"
V3_COST_MODEL: str = "flat_rate"
V3_COST_MODEL_COMPONENTS: str = "components"
V3_LOT_ROUNDING: bool = False
V3_CASH_GUARD: bool = False
V3_DEFAULT_LOT_SIZE: int = 100
# A-01b3：成交价（默认 close）
V3_EXECUTION_PRICE_CLOSE: str = "close"
V3_EXECUTION_PRICE_OPEN: str = "open"
V3_EXECUTION_TIMING_SAME_CLOSE: str = "same_close"
V3_EXECUTION_TIMING_NEXT_CLOSE: str = "next_close"
V3_EXECUTION_TIMING_LAGGED_CLOSE: str = "lagged_close"
V3_EXECUTION_TIMING_NEXT_OPEN: str = "next_open"
V3_EXECUTION_TIMING_LAGGED_OPEN: str = "lagged_open"
```

> **删除**原 `V3_EXECUTION_TIMING: str = "same_close"`（L98）。全文检索确认其唯一运行时引用是 `_generate_results`（L757）。

**(c) 纯函数（常量区之后、`# Numba JIT 内核函数` 之前）**

```python
def _execution_timing(execution_price: str, signal_lag: int) -> str:
    """A-01b3：由成交价与信号滞后派生执行时点（相对信号 bar）。"""
    if execution_price == V3_EXECUTION_PRICE_OPEN:
        if signal_lag == 0:
            raise ValueError("execution_price='open' 不允许 signal_lag=0（前视）")
        if signal_lag == 1:
            return V3_EXECUTION_TIMING_NEXT_OPEN
        return V3_EXECUTION_TIMING_LAGGED_OPEN
    if signal_lag == 0:
        return V3_EXECUTION_TIMING_SAME_CLOSE
    if signal_lag == 1:
        return V3_EXECUTION_TIMING_NEXT_CLOSE
    return V3_EXECUTION_TIMING_LAGGED_CLOSE
```

**(d) `__init__`（signal_lag 块 L462-470 之后、mask_policy L472 之前）**

```python
        # A-01b3：成交价（默认 close；open 需 lag>=1）
        execution_price = self.cfg.get("execution_price", V3_EXECUTION_PRICE_CLOSE)
        if not isinstance(execution_price, str) or execution_price not in {
            V3_EXECUTION_PRICE_CLOSE,
            V3_EXECUTION_PRICE_OPEN,
        }:
            raise ValueError(
                "execution_price 必须为 'close' 或 'open'，"
                f"当前为 {execution_price!r}"
            )
        if execution_price == V3_EXECUTION_PRICE_OPEN and self._signal_lag == 0:
            raise ValueError(
                "execution_price='open' 需要 signal_lag>=1；"
                "signal_lag=0 会用当日收盘信号在当日开盘成交（前视）"
            )
        self._execution_price = execution_price
```

**(e) `setup()`（`self.dl = data_loader` 之后、`n_dates, n_stocks = ...` 之前）**

```python
        # A-01b3：open 成交需要 open 价格列，缺失即 fail-fast
        if self._execution_price == V3_EXECUTION_PRICE_OPEN and "open" not in self.dl.price_data:
            raise ValueError(
                "execution_price='open' 需要 DataLoaderV3 提供 open 价格；"
                "请传入 open=... 或改回 execution_price='close'"
            )
```

**(f) `_rebalance_vectorized`（L704-705）**

```python
        # A-01b3：成交价列由配置决定（close 默认 / open opt-in）
        price_key = "open" if self._execution_price == V3_EXECUTION_PRICE_OPEN else "close"
        prices = dl.price_data[price_key][date_idx].astype(np.float64)
```

**(g) `_generate_results`（L751-776）**

```python
            "execution_timing": _execution_timing(self._execution_price, self._signal_lag),
            "execution_price": self._execution_price,
```

> 插在 `"execution_timing"` 之后、`"signal_timing"` 之前；其余 13 键不动，总键数 15。

**(h) `run()` 估值（L634-636）——零改动（D6）**

`position_value = Σ positions[date_idx] × close_prices[date_idx]` 保持原样；**禁止**为“一致性”改用成交价，否则会漏掉 open→close 的日内盈亏并改变默认读数。

### 2.2 `scripts/external_benchmark/_spec.py`

| 位置 | 改动 |
|---|---|
| 模块 docstring（L1-11） | 追加“A-01b3 起 `execution_price` 声明；规格只支持 `"close"`，非 close fail-fast” |
| L23 | `SPEC_VERSION = "1.3"` |
| `CaseSpec`（L31-50） | 在 `signal_lag` 后新增 `execution_price: str = "close"` |
| `_simulate`（L147-151） | 条件改为 `if spec.cash_guard or spec.lot_rounding or spec.cost_model != "flat_rate" or spec.execution_price != "close":`；消息追加 `execution_price` |
| `write_meta`（L246 后） | 新增 `"execution_price": spec.execution_price,`（放在 `"signal_lag"` 之后） |
| `load_meta`（L274-292） | 构造 `CaseSpec` 时加 `execution_price=raw.get("execution_price", "close"),`；在**版本校验之后、构造之前**加：`if raw.get("execution_price", "close") != "close": raise NotImplementedError("P-015 规格仅支持 execution_price='close'")`（旧 1.2 meta 仍先抛 `ValueError`） |

### 2.3 `scripts/external_benchmark/export_case.py`

在引擎配置（L52 `signal_lag` 之后）新增：

```python
            "execution_price": spec.execution_price,
```

> 非 close 时 `export()` 在写文件前调用 `simulate_v3_spec`（L84），由 `_simulate` fail-fast；无需额外守卫。

### 2.4 测试

**新文件 `tests/test_a01b3_v3_execution_price.py`**

- 头部：`sys.path` 插入仓库根与 `scripts/external_benchmark`；导入 `VectorBacktestEngine`、`DataLoaderV3`、`_reference_impl.ref_rebalance_kernel`、`_spec` 相关符号；`import core.engine_v3_vector as engine_mod`（供 T-13 在运行期访问新函数，保证 S1 红是运行期失败而非收集错误）。
- 辅助：`_frames(close, open_)`、`_make_loader(close, open_)`、`_run(..., execution_price=None, ...)`；`CAPITAL = 1_000_000.0`。
- T-16 复用 `tests/_golden_cases._run_v3` 与 `_volatile_prices`（头部导入）。
- 16 个测试函数按 DESIGN §3.6 T-01..T-16 落地；参数化：
  - T-05：参数化 `cost_model` = `flat_rate` / `components`；
  - T-10：6 个非法值；
  - T-12：5 个合法组合；
  - T-14：B1-B5 循环 + open fail-fast + meta roundtrip；
  - T-15：默认 / `cash_guard=True` 两个参数。
- T-16 命名为 `test_t16_golden_g5_default_unchanged`，使 `-k golden` 计入（22+1）。
- T-14 的 open-meta 路径**必须**用 `write_meta` 落盘一个 `execution_price="open"`、`spec_version=1.3` 的 `CaseSpec`，再 `load_meta` → 断言 `NotImplementedError`（避免手写 1.2 meta 先撞 `ValueError`）。
- 断言优先级：数值用 `==`（可精确手算的 T-02/T-04/T-05），浮点累计用 `pytest.approx(rel=1e-12, abs=1e-9)`。

**既有测试同步**

| 文件 | 改动 |
|---|---|
| `tests/test_a01a_v3_direction_semantics.py` | `LIMITATION_KEYS` 加 `execution_price`（L19-34）；L156 `"1.2"`→`"1.3"`；L162 `same_close`→`next_close` |
| `tests/test_a01b_v3_execution_semantics.py` | 同上（键集 L24-39；L205；L210）；L4 模块头 “schema 1.1” → “schema 1.3” |
| `tests/test_a01b2_v3_cash_lot_cost.py` | 键集 L34-49 加键；L295 schema→1.3；L354 `SPEC_VERSION`→1.3；L4 模块头 “1.2（14 键）/P-015 1.2” → “1.3（15 键）/P-015 1.3”；`test_t11_limitations_schema_1_2` 更名 `_1_3` |

> `test_reference_diff.py`、`test_numba_jit_performance.py`、`tests/_reference_impl.py` **不动**（内核签名未变）。

---

## 3. 实施顺序（S0-S7）

| 步 | 动作 | 预期读数 |
|---|---|---|
| **S0** | 记录基线：`pytest --collect-only -q`、`-k golden`、`-k a01a/a01b/a01b2` | collect **1748**；a01a 11 / a01b 50 / a01b2 37 |
| **S1** | 只写 `tests/test_a01b3...`（16 函数）+ 同步 3 个既有测试的**期望值** | 红（按收集项）：a01b3 约 **19-22 failed / 4-7 passed**（T-03/T-07/T-16 等默认路径先绿）；a01a/a01b/a01b2 因期望值先改而额外转红（各 1-2 项）。`_execution_timing` 为 `AttributeError` 运行期失败 |
| **S2a** | C1/C2/C3：常量、纯函数、`__init__` 校验 | T-09/T-10/T-13 转绿 |
| **S2b** | C4/C5/C6：`setup` 校验、价格选择、limitations | T-01..T-08/T-11/T-12/T-15 转绿；既有 a01a/a01b/a01b2 键集同步后转绿 |
| **S3** | C7：`_spec.py` + `export_case.py` | T-14 转绿 |
| **S4** | docstring + 文档：`BACKTEST_CALIBER_MAPPING`（成交时点行 + V2 `execution_price_type` 映射注）、`APPENDIX_p015`（1.3 注；`verify_p015` 写 `.generated.md`，主文件人工合并、保留旧 §2 并 diff）、`CHANGELOG`（Changed/Added 各 1 条）、`PROGRESS`（批次记录占位） | —— |
| **S5** | 重导出 B1-B5 + `verify_p015` | 28+1 读数不变；meta `spec_version=1.3` |
| **S6** | 全量门禁 | 见 §5 |
| **S7** | 回填 IMPL 读数 / CHECKLIST / PROGRESS | —— |

---

## 4. 低效排除

| 潜在低效 | 处置 |
|---|---|
| 在 `@njit` 内核里加价格分支 | **不做**：内核签名零改动，避免 JIT 重编译与 18 参数继续膨胀 |
| 每日循环内做字符串比较选价格列 | 仅在再平衡日执行一次（`n_dates/rebalance_freq` 次），O(1)；不进入逐日路径 |
| 预先复制整块 open 矩阵 | 不做：按行 `[date_idx]` 取一维视图后 `.astype(np.float64)`，与既有 close 路径同构 |
| 为 open 单独维护一套现金/成本逻辑 | 不做：同一 `prices` 数组驱动内核，零重复实现 |
| 在 `limitations` 里放派生表/对象 | 不做：只放 1 个字符串字段，保持 JSON 可序列化 |

---

## 5. 预期门禁（Step 9 目标值）

| 门禁 | 预期 |
|---|---|
| 新文件 | 预期约 **26 passed**（16 函数；精确数以 `--collect-only` 为准） |
| collect | 1748 → 约 1772-1776 |
| 全量 | 新增全绿；既有 1747+1 不回归 |
| `-k a01a` / `-k a01b` / `-k a01b2` | 11 / **50 + a01b3 新增项（约 76）** / 37；a01b 的 50 基线须排除 a01b3 才可比 |
| golden | 22 用例零重录；`tests/golden/` 零 diff |
| `verify_p015` | 28 assertions + 1 waiver，读数不变 |
| mypy / black / lint-imports / uv | **167 files 0**（CI 同款 **15 目标**、排除 `tests`；`_spec.py` 在 `--check-untyped-defs` 范围内）/ **352 unchanged**（+1 新测试文件）/ 3 kept / exit 0 |
| `NUMBA_DISABLE_JIT=1` | reference-diff + a01a + a01b + a01b3 全绿 |

---

## 6. 回退点

1. **价格选择**：恢复 `prices = dl.price_data["close"][date_idx]`，并在 `__init__` 拒绝 `open`（或删键）——禁止“接受 open 却按 close 成交”；同步移除/跳过 T-02/04/05/06/07/09/10/12/13/15 的 open 断言。
2. **schema 1.3**：回退 D7/D9（1.2 + `same_close`），保留 open 的 `next_open` 声明；CHECKLIST §10 登记“未采纳”。
3. **P-015 1.3**：回退 `_spec.py`/`export_case.py`/T-14 断言，并把 `test_a01b2` L354 还原为 `SPEC_VERSION=="1.2"`；P-015 保持 1.2；引擎 open 能力不受影响。
4. **单文件**：以上任一回退均为单提交可逆；不涉及数据迁移。

---

## 7. 未决项承接

见 DESIGN §7；本 IMPL 不新增未决项。

---

## 8. Step 6 复审记录

**第一轮（2026-12-05，独立 agent，未参与写作）**：结论 **PASS-WITH-COMMENTS**——0 P1 / 2 P2 / 9 P3，可进 Step 7。

| 级别 | 发现 | 回写位置 / 处置 |
|---|---|---|
| P2-1 | docstring 只“追加”未改写，L43/L50/L57 与新默认冲突 | §2.1(a) 改为“改写 L43/L50/L57 + 追加新块” |
| P2-2 | T-14 open-meta 若手写 1.2 会先撞 `ValueError` | §2.2/§2.4 钉死：用 `write_meta` 写 1.3 open meta 再 `load_meta`；检查置于版本校验之后 |
| P3-1 | 标题 C1-C7、write_meta L247、a01a 键集 L19-43 | 改为 C1-C8、L246、L19-34 |
| P3-2 | mypy “只扫 core”表述不准 | §5 改为“14 目标、排除 tests；`_spec.py` 在检查范围” |
| P3-3 | “16 passed / 24-28 收集项”矛盾 | §5 改为“约 26 passed（16 函数）” |
| P3-4 | S1 红读数不自洽 | §3 S1 改为按收集项 19-22 红 / 4-7 绿 + 既有测试额外转红 |
| P3-5 | 测试头注释未列 | §2.4 补 a01b L4 / a01b2 L4 |
| P3-6 | T-16 辅助导入、T-02 capital 未定义 | §2.4 补 `_golden_cases` 导入与 `CAPITAL` |
| P3-7 | 文档影响面过粗 | §3 S4 逐文件列动作与 `.generated.md` 合并 |
| P3-8 | 回退未含测试处置 | §6 回退 1/3 补测试处置 |
| P3-9 | D6 无显式落点 | §2.1(h) 新增“`run()` 估值零改动” |

> 复审边界：只读核对 + 行号核验，未执行 pytest/mypy/black。

---

## 9. Step 9 实测读数（2026-12-05 回填）

| 项 | 目标 | 实测 |
|---|---|---|
| S1 红（a01b3） | 约 18-22 failed / 4-8 passed | **27 failed / 1 passed**（T-16 先绿）；既有 a01a/a01b/a01b2 **4 failed / 54 passed** |
| S2a 后 | T-09/T-10/T-13 绿 | `-k "t09 or t10 or t13"` **8 passed** |
| S2b 后 | T-01..T-08/T-11/T-12/T-15 绿 | 新文件 **28 passed** 全绿 |
| S3 后 | T-14 绿 | 含 open meta fail-fast / close roundtrip，全绿 |
| 新文件 | 约 26 收集项全绿 | **28 收集项 / 28 passed**（16 函数） |
| collect / 全量 | ≈1774 / 1747+新增+1 skip | **1776** / **1775 passed + 1 skipped**（166.21s） |
| golden | 23（22+1）/ 零 diff | `-k golden` **24**（22 + 2 子串）/ `tests/golden/` 零 diff |
| mypy / black / lint / uv | 167 / 352 / 3 / exit 0 | **167 files 0** / **352 unchanged** / **3 kept, 0 broken** / `uv lock --check` exit 0 |
| verify_p015 | 28+1 | **28 断言 0 失败 + 1 豁免**（`.generated.md` 已比对删除，§2 逐行一致） |
| NUMBA_DISABLE_JIT | 全绿 | **58 passed**（reference + a01a + a01b + a01b3） |
