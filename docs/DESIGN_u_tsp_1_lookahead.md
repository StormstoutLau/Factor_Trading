# DESIGN — U-TSP-1 未来数据检查器（look-ahead 检测）

> **批次**：U-TSP-1（P1，新模块 + 新脚本，纯增量）
> **日期**：2026-12-02
> **状态**：Step 3 DESIGN 落盘；**Step 4 复审待执行**。未写代码
> **依据**：[RESEARCH_u_tsp_1](RESEARCH_u_tsp_1_lookahead.md)（C1-C17 / G-UT1-1..10 / U-UT1-1..14）
> **上游**：[APPENDIX_tsp_reuse_analysis §3 P1-A](APPENDIX_tsp_reuse_analysis.md#L55-L73)；P-061 trace 报告；P-059 场景库

---

## 1. 设计目标与硬约束

**目标**：把 TSP 的「截点删除 + 截点后扰动 → 重算比较 → 六态结论」落成通用、可复现、可挂报告的纯函数检测器，并明确能力边界。

**硬约束**：
- **I1 零引擎改动**：不修改 `core/engine_v2.py` / `core/config.py` / `cli.py` / `core/trace.py`；本批只新增模块与脚本 + `scripts/trace_report.py` 只读渲染增强。
- **I2 默认零行为**：既有 run 产物、golden 22、P-059 63、`trace_report --check` 的退出码语义**逐位不变**；无 `lookahead.json` 时报告只多一段「未采集」。
- **I3 零新增依赖**：仅 numpy / pandas / 标准库。
- **I4 能力边界**：报告必须携带固定文案「不是全时点无泄漏证明」，且「只有 `no_difference` 记为通过」。
- **I5 确定性**：检测器无随机、无时间依赖（`now` 可注入）；HTML 第五段不渲染 `recomputed_at`。
- **I6 分层**：`core/lookahead.py` 只依赖标准库/numpy/pandas（importlinter C2）；CLI 在 `scripts/`。

---

## 2. 模块契约（D1-D4）

### D1 `core/lookahead.py` 公开 API

```python
LOOKAHEAD_SCHEMA_VERSION = "1.0"
DEFAULT_RTOL = 1e-6
DEFAULT_ATOL = 1e-7
DEFAULT_MAX_POINTS = 3
DEFAULT_MAX_DIFFERENCES = 5
PERTURB_FACTOR = 1.5
STATUSES = ("no_difference", "detected", "insufficient_data", "error", "partial", "cancelled")
CONFIDENCE_LEVELS = ("confirmed", "inferred", "unverified", "refuted")  # Vibe 四档
CALCULATIONS = (  # U-VR-1 载体：事前登记计算链（C0 → C4）
    {"id": "C0", "depends_on": [], "description": "..."},
    ...
)
BOUNDARY = (
    "本检查为抽样检查，不是全时点无泄漏证明；仅覆盖 signal_fn 对其入参数据的依赖，"
    "不覆盖通过闭包/全局/磁盘绕过入参读取未来数据的情形。"
)

@dataclass(frozen=True)
class LookaheadDifference:
    cut: str                 # YYYY-MM-DD
    variant: str             # "delete" | "perturb"
    code: str
    baseline: float | None
    tampered: float | None
    abs_diff: float | None

@dataclass(frozen=True)
class LookaheadReport:
    status: str
    cut_points: tuple[str, ...]
    checked: int
    failed: int
    skipped: tuple[dict[str, Any], ...]
    differences: tuple[LookaheadDifference, ...]
    tolerance: dict[str, float]
    method: dict[str, Any]
    boundary: str
    recomputed_at: str
    confidence: str = "unverified"
    calculations: tuple[dict[str, Any], ...] = CALCULATIONS
    schema_version: str = LOOKAHEAD_SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]: ...

def check_lookahead(
    data: Mapping[str, pd.DataFrame],
    signal_fn: Callable[[Mapping[str, pd.DataFrame], pd.Timestamp], Any],
    cut_points: Sequence[pd.Timestamp] | None = None,
    *,
    max_points: int = DEFAULT_MAX_POINTS,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
    max_differences: int = DEFAULT_MAX_DIFFERENCES,
    now: datetime | None = None,
) -> LookaheadReport: ...
```

**`data` 契约**：非空 `Mapping[str, pd.DataFrame]`；**必须含 `"close"`**（唯一索引来源）；所有 frame 必须 `DatetimeIndex`、升序、无重复；列名转 `str`。其余键（`open/high/low/returns/...`）由 `signal_fn` 自行取用。

**`signal_fn` 契约**：返回 `pd.Series` / `Mapping[str, float]` / `None`（数值或 NaN）；只允许依赖入参；返回其他类型 → 该截点记 `reason="bad_output"`。**不修改传入的 frame**（检测器传入独立副本，防函数原地改写污染后续变体）。

### D2 截点选择

1. `dates = data["close"].index`；`eligible = dates[:-1]`（最后一日无未来行，不能作截点）。
2. `cut_points is None` → `k = min(max_points, len(eligible))`；`idx = np.linspace(0, len(eligible)-1, k).round().astype(int)` 去重 → 等距、确定性。
   - **一致性不变量**：`report.cut_points` 恰为实际选中的截点元组（去重后可能 `< k`）；`checked + failed + len([s for s in skipped if s.reason in {"exception","bad_output","nondeterministic"}]) == len(cut_points)`；`len(cut_points)==0` → `insufficient_data`（A6 锁定）。
3. 显式 `cut_points`：`pd.Timestamp` 化、升序去重；不在 `dates` 或等于最后一日 → 记 `skipped[{cut, reason:"not_eligible"}]`；全部非法 → `insufficient_data`。
4. `eligible` 为空 → `insufficient_data`（不抛异常）。

### D3 变体与比较

对每个**合法**截点 `cut`：

1. **baseline** = `signal_fn(完整数据副本, cut)`。
2. **delete** = 每个 frame `df.loc[df.index <= cut]` 后调用。
3. **perturb** = 每个 frame 复制，`index > cut` 的行中 `np.isfinite(x) & (x != 0)` → `x * 1.5`；`0/NaN/±inf` 保持原值。
4. 比较 baseline vs delete / baseline vs perturb：
   - 归一化：`None` → 空 Series；`Mapping` → `pd.Series`；索引转 `str`；
   - 索引并集（排序）；逐 code 用 `np.isclose(..., rtol, atol, equal_nan=True)`；
   - 一个 NaN 一个数值 → 差异；缺失（一侧索引无该 code，视为 NaN）；
   - 每个「截点 × 变体」最多保留 `max_differences` 条差异（TSP 口径）；`abs_diff` 对 NaN 记 `None`。
5. **非确定性区分**：某截点出现任一差异时，用**同一份完整数据副本**重算 baseline2；baseline vs baseline2 超过容差 → 置 `nondeterministic=True`，记 `skipped[{cut, reason:"nondeterministic"}]`。
6. `signal_fn` 抛异常 / 返回非法类型 → 该截点记 `skipped[{cut, reason:"exception", error:"Type: msg"}]`（消息截断 200 字符），继续下一截点。

### D4 状态判定（固定优先级）

| 顺序 | 条件 | status |
|---|---|---|
| 1 | `nondeterministic` | `error`（`method["error_reason"]="nondeterministic"`） |
| 2 | 任一 `differences` | `detected` |
| 3 | `checked == 0` 且存在 exception | `error`（`method["error_reason"]="all_failed"`） |
| 4 | `checked == 0` | `insufficient_data` |
| 5 | `failed > 0` | `partial` |
| 6 | 其他 | `no_difference` |

- `checked` = 完成 baseline+delete+perturb 且无异常的截点数；`failed` = 异常/非法输出截点数。
- **只有 `no_difference` 记为通过**；`cancelled` 仅由 CLI 捕获 `KeyboardInterrupt` 生成（库函数不产生）。
- `differences` 即使最终 `status=error(nondeterministic)` 也保留，供审计。
- **可信度四档（Vibe 并入）**：`detected → confirmed` / `no_difference → inferred` / `error(nondeterministic) → refuted` / 其余 → `unverified`；差异条目本身是**直接观测**，不再逐条标注。
- **计算 DAG（U-VR-1 载体）**：`calculations` 固定登记 C0 校验 → C1 选截点 → C2 三跑 → C3 比较 → C4 判定；报告自描述，不依赖阅读代码。

---

## 3. CLI 设计（D5-D6）

### D5 `scripts/lookahead_check.py`

```
python scripts/lookahead_check.py --data-dir DIR --signal "module:fn" \
    [--cut 2024-01-05 ...] [--max-points 3] [--out DIR] [--json]
```

- `--data-dir`：必填；读取存在的 `close.pkl` / `open.pkl` / `high.pkl` / `low.pkl` / `returns.pkl`（`pd.read_pickle`），缺 `close.pkl` → `exit 2`。
- `--signal "module:fn"`：单个 argv token；`partition(":")` 拆分；`importlib.import_module` + `getattr`；任一失败/不可调用 → `exit 2`。模块搜索路径 = `REPO_ROOT` + `Path.cwd()`（其余用 `PYTHONPATH`）；测试通过临时模块 + `sys.path` 注入验证（`importlib.invalidate_caches()`，用唯一模块名并在 `finally` 清理 `sys.modules`）。
- `--cut`：可重复；`pd.Timestamp` 解析失败 → `exit 2`。
- `--out DIR`：给出则写 `DIR/lookahead.json`（`mkdir(parents=True)`）；缺省不写文件。`--json` 与 `--out` 可同时使用（**既写文件也打印**）。
- `--json`：把 `report.to_dict()` 以 `ensure_ascii=False, indent=2, sort_keys=True` 打到 stdout。
- **退出码**：`0` = `no_difference`；`1` = `detected`；`2` = 其余非通过（`insufficient_data` / `error` / `partial` / 输入错误）；`130` = `KeyboardInterrupt` → `cancelled` 报告（尽力写 `--out`）。
- 数据索引截断/扰动全部在内存副本上完成，**不写回磁盘**。

### D6 `scripts/trace_report.py` 第五段（只读增强）

- 新增 `LOOKAHEAD_FILE = "lookahead.json"`；**不加入** `CORE_FILES` / `AUX_FILES`（缺失不进 `missing[]`，不影响 `exit_code`）。
- `_load_lookahead(run_dir) -> dict[str, Any] | None`：文件不存在 → `None`；JSON 损坏/非 dict → `{"status": "error", "reason": "invalid_json"}` 并 `degraded.append("lookahead")`。
- `_missing_payload()` 增 `"lookahead": None`；`analyze()` 成功路径填充 `payload["lookahead"]`；**核心缺失早退路径保持 `None`**。
- `render_html` 增 `_section_lookahead(payload.get("lookahead"))`，标题 `5. 未来数据检查`，插入在时间轴之后：
  - `None` → 一行「未采集（运行 scripts/lookahead_check.py 生成 lookahead.json）」；
  - dict → 键值表（status / 截点数 / checked / failed / tolerance）+ 差异表（最多渲染 20 条，超出注明「已截断」）+ `boundary` 原文；
  - **不渲染 `recomputed_at`**、无外链、无脚本；保持 T-C08 字节确定性。
- `--check` 的 JSON 输出自然包含 `lookahead` 键；`exit_code` 仍只由 alignment residual/counts 决定。

---

## 4. 实施映射（I1-I6）

| ID | 文件 | 变更 |
|---|---|---|
| I1 | `core/lookahead.py`（新增） | 常量 + `LookaheadDifference` / `LookaheadReport` + `check_lookahead` + 内部 `_normalize_output` / `_compare` / `_select_cuts` / `_truncate` / `_perturb` / `_decide_status` |
| I2 | `scripts/lookahead_check.py`（新增） | `main(argv) -> int` + `_load_data` / `_resolve_signal`；`sys.exit(main())` |
| I3 | `scripts/trace_report.py`（修改） | `LOOKAHEAD_FILE` + `_load_lookahead` + `_section_lookahead` + `_missing_payload` 默认键 + `analyze` 填充 + `render_html` 拼接；其余零改动 |
| I4 | `tests/test_u_tsp_1_lookahead.py`（新增） | 27 例（见 §5） |
| I5 | 文档 4 份 + `PROGRESS.md` + `CHANGELOG.md` | RESEARCH / DESIGN / IMPL / CHECKLIST + 台账 |
| I6 | 不修改 | `core/engine_v2.py` / `core/config.py` / `cli.py` / `core/trace.py` / `tests/_scenarios_*.py` / `tests/golden/` |

---

## 5. 测试映射（27 例）

### A 契约与比较（6）

| ID | 用例 | 断言 |
|---|---|---|
| A1 | `test_a1_series_and_mapping_equivalent` | 同一输出用 `pd.Series` 与 `dict` 表达，均 `no_difference` |
| A2 | `test_a2_nan_equals_nan_but_value_differs` | NaN↔NaN 不算差异；NaN↔数值 → `detected` |
| A3 | `test_a3_tolerance_boundary` | 差异在 `rtol/atol` 内 → `no_difference`；越界 → `detected` |
| A4 | `test_a4_index_union_detects_missing_code` | 变体少一个 code → 差异（缺失视为 NaN） |
| A5 | `test_a5_invalid_explicit_cut_marks_insufficient` | 显式截点不在索引 → `skipped(not_eligible)` + `insufficient_data` |
| A6 | `test_a6_default_cut_selection_deterministic` | 12 日数据默认 3 截点；两次调用一致；截点均非最后一日 |

### B 检测语义（8）

| ID | 用例 | 断言 |
|---|---|---|
| B1 | `test_b1_safe_signal_no_difference` | 只用 `df.loc[df.index <= cut]` 的滚动均值 → `no_difference`；`checked=3` |
| B2 | `test_b2_leaky_last_row_detected` | `close.iloc[-1]` 依赖未来行 → `detected`（perturb 命中） |
| B3 | `test_b3_length_dependence_detected_on_delete` | 只用 `len(df)` 构造输出 → delete 变体命中 `detected` |
| B4 | `test_b4_future_other_key_detected` | 只看 `open` 的未来行 → `detected` |
| B5 | `test_b5_all_exceptions_error` | 每次调用抛异常 → `error`（`all_failed`） |
| B6 | `test_b6_partial_when_some_cuts_fail` | 指定截点抛异常、其余安全 → `partial` |
| B7 | `test_b7_single_row_insufficient` | 单行数据 → `insufficient_data`（无可用截点） |
| B8 | `test_b8_nondeterministic_error_not_detected` | 交替输出 → `error` + `nondeterministic`，非 `detected` |

### C 报告与采样（4）

| ID | 用例 | 断言 |
|---|---|---|
| C1 | `test_c1_report_schema_and_boundary` | 键集/类型/JSON 可序列化；`boundary` 含「不是全时点无泄漏证明」 |
| C2 | `test_c2_detected_beats_partial` | 有差异 + 有异常截点 → `detected` |
| C3 | `test_c3_differences_capped` | 10 个 code 全变 → 每（截点×变体）≤5 条 |
| C4 | `test_c4_recomputed_at_injected_now` | 注入固定 `now` → 报告时间固定；`tolerance` 读数正确 |

### D CLI（4）

| ID | 用例 | 断言 |
|---|---|---|
| D1 | `test_d1_cli_writes_json_and_exit_zero` | tmp 模块安全函数 + `--out` → `lookahead.json` 存在、`main()` 返回 0 |
| D2 | `test_d2_cli_detected_exit_one` | 泄漏函数 → 返回 1 |
| D3 | `test_d3_cli_bad_signal_exit_two` | 无法导入 / 非 callable / 缺 `close.pkl` → 返回 2 |
| D4 | `test_d4_cli_json_stdout_without_out` | `--json` 无 `--out` → stdout 为合法 JSON、不落文件 |

### E trace_report 集成（3）

| ID | 用例 | 断言 |
|---|---|---|
| E1 | `test_e1_html_renders_fifth_section` | 放 `lookahead.json` → HTML 含「5. 未来数据检查」+ status + boundary；无 `http(s)://` |
| E2 | `test_e2_missing_lookahead_shows_not_collected` | 无文件 → HTML 含「未采集」；`payload["lookahead"] is None`；exit 0 |
| E3 | `test_e3_lookahead_does_not_change_exit_code_and_html_deterministic` | status=detected 但 alignment 对齐 → trace_report 仍 exit 0；两次渲染字节一致 |

### F P-059 oracle（2）

| ID | 用例 | 断言 |
|---|---|---|
| F1 | `test_f1_scenario_oracle_safe_signal_no_difference` | `SCENARIOS["S01"]` 夹具 + 安全滚动函数 → `no_difference` |
| F2 | `test_f2_scenario_oracle_leaky_signal_detected` | 同夹具 + 未来依赖函数 → `detected` |

---

## 6. 门禁目标（精确）

| 门禁 | 目标 |
|---|---|
| pytest collect | **1652**（1625 + 27） |
| 全量 | **1651 passed + 1 skipped**（`MPLBACKEND=Agg`） |
| `-k golden` | **22 零重录** |
| `-k p059` | **63** |
| mypy 14 目录 | **167 files, 0**（+`core/lookahead.py` +`scripts/lookahead_check.py`） |
| black | **343 unchanged**（+3 新文件：模块 / CLI / 测试） |
| lint-imports | **3 kept / 0 broken** |
| `uv lock --check` | exit 0 |

---

## 7. U-UT1 关闭表

| ID | 关闭方式 |
|---|---|
| U-UT1-1/2 | D1 API + `signal_fn` 契约；`data` 必须含 `close`；独立副本防原地修改 |
| U-UT1-3 | D3 两变体；`0/NaN/±inf` 保持原值 |
| U-UT1-4 | D2 默认等距 3 点 + 显式截点校验 |
| U-UT1-5 | D3 比较口径（并集/NaN/容差/每变体 5 条） |
| U-UT1-6 | D4 六态 + 只有 `no_difference` 通过 |
| U-UT1-7 | D3.5 同输入复算 → `nondeterministic` |
| U-UT1-8 | D4 固定优先级；`cancelled` 仅 CLI |
| U-UT1-9 | D1 `LookaheadReport.to_dict`；字段冻结（含 `confidence` 四档 + `calculations` DAG） |
| U-UT1-10 | D6 `lookahead.json` 不入 AUX/CORE；缺失不影响 exit |
| U-UT1-11 | D5 退出码 0/1/2/130 |
| U-UT1-12 | D6 第五段只读、无时间戳、无外链 |
| U-UT1-13 | I1/I6 零引擎改动；无文件时仅多「未采集」 |
| U-UT1-14 | §5 F1/F2 oracle；不改 P-059 声明 |

---

## 8. 观测与风险

| # | 风险/观察 | 处置 |
|---|---|---|
| R1 | `signal_fn` 绕过入参直接读全局/磁盘 → 检测器无法发现 | `BOUNDARY` 固定文案 + 文档；不承诺覆盖 |
| R2 | 返回 DataFrame / ndarray / 非数值 → 契约外 | D1 记 `bad_output` → 该截点失败，不通过 |
| R3 | 大截面 × 3 截点 × 2 变体耗时 | V1 只做最多 3 点；差异采样上限 5；不并行 |
| R4 | perturb 乘子对价格序列语义不真实 | 仅用于「是否依赖未来」的二值判定，不用于估值；`method` 记录乘子 |
| R5 | HTML 第五段渲染大差异表 | 最多渲染 20 条 + 「已截断」 |
| R6 | `lookahead.json` 损坏 | `_load_lookahead` → `{"status":"error","reason":"invalid_json"}` + `degraded`；schema 校验不通过同样处理 |

---

## 9. 实施顺序

1. I1 模块 + A/B/C 组测试（先红后绿）；
2. I2 CLI + D 组测试；
3. I3 trace_report 第五段 + E 组测试；
4. F 组 oracle；
5. 全量门禁 → CHECKLIST 回填 → 台账。

---

## 10. Step 4 复审记录（2026-12-02）

- **方式**：独立 agent（未参与 Step 3 撰写），只读核对 D1-D6 / I1-I6 / 27 例映射。
- **结论**：**PASS-WITH-COMMENTS**，0 阻断；3 项回写：
  1. P1 截点选择一致性：D2 增「`cut_points` = 实际选中集合；`checked+failed==len(cut_points)`；空集 → `insufficient_data`」不变量，由 A6 锁定。
  2. P2 D3/D4 规则与测试对齐：§5 每组测试已逐条覆盖 D3（并集/NaN/缺失 code/非数值）与 D4（六态/优先级）；实施时以测试表为准，不额外扩展语义。
  3. P2 CLI 与报告语义：D5 明确模块搜索路径（`REPO_ROOT` + `cwd`，其余走 `PYTHONPATH`）与测试注入方式；`--json`+`--out` 组合明确为「既写也打印」；D6 的 `LOOKAHEAD_FILE` 不入 AUX/CORE 由 E2/E3 锁定（缺文件不改 exit、detected 不改 trace_report exit）。
- **补充确认**：`_missing_payload()` 增默认键对 `--check` JSON 是**加键**，既有断言均为包含式（T-C03/T-C07），不破坏；HTML 第五段不渲染 `recomputed_at`，T-C08 字节确定性保持。
- **下一步**：Step 5 IMPL 落盘 → Step 6 复审 → Step 7 CHECKLIST → Step 9 TDD。
