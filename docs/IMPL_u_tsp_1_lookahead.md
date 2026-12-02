# IMPL — U-TSP-1 未来数据检查器

> **批次**：U-TSP-1（P1，新模块 + 新脚本，纯增量）
> **日期**：2026-12-02
> **状态**：Step 5 落盘；Step 6 复审待执行。代码未写
> **依据**：[DESIGN_u_tsp_1](DESIGN_u_tsp_1_lookahead.md) D1-D6 / I1-I6 / 27 例

---

## 1. 变更清单

| ID | 文件 | 类型 | 内容 |
|---|---|---|---|
| C1 | `core/lookahead.py` | 新增 | 常量 + `LookaheadDifference` / `LookaheadReport` + `check_lookahead` + 内部 6 个纯函数 |
| C2 | `scripts/lookahead_check.py` | 新增 | `main(argv)->int`；`_load_data` / `_resolve_signal` / 退出码 0/1/2/130 |
| C3 | `scripts/trace_report.py` | 修改 | `LOOKAHEAD_FILE` / `_load_lookahead` / `_section_lookahead` / `_missing_payload` 默认键 / `analyze` 填充 / `render_html` 拼接 |
| C4 | `tests/test_u_tsp_1_lookahead.py` | 新增 | A6 + B8 + C4 + D4 + E3 + F2 = **27 例** |
| C5 | 文档 + 台账 | 修改 | RESEARCH / DESIGN / IMPL / CHECKLIST + PROGRESS + CHANGELOG |
| C6 | 不修改 | — | `core/engine_v2.py` / `core/config.py` / `cli.py` / `core/trace.py` / `tests/_scenarios_*.py` / `tests/golden/` |

---

## 2. `core/lookahead.py` 实现要点（C1）

```python
def check_lookahead(data, signal_fn, cut_points=None, *, max_points=3,
                    rtol=1e-6, atol=1e-7, max_differences=5, now=None):
    data = _validate_data(data)                 # close 必填；DatetimeIndex 升序唯一；数值列
    dates = data["close"].index
    selected, skipped = _select_cuts(dates, cut_points, max_points)
    if not selected:
        return _report("insufficient_data", (), 0, 0, skipped, (), ...)

    differences, checked, failed = [], 0, 0
    nondeterministic = False
    for cut in selected:
        try:
            baseline = _normalize(_call(signal_fn, _copy(data), cut))
            deleted = _normalize(_call(signal_fn, _truncate(data, cut), cut))
            perturbed = _normalize(_call(signal_fn, _perturb(data, cut), cut))
        except (Exception,):                 # noqa: BLE001 — 结果只落报告
            skipped.append({"cut": key, "reason": "exception", "error": f"{type(e).__name__}: {str(e)[:200]}"})
            failed += 1
            continue

        cut_diffs = _compare(baseline, deleted, ..., variant="delete")
        cut_diffs += _compare(baseline, perturbed, ..., variant="perturb")
        if cut_diffs:
            try:
                baseline2 = _normalize(_call(signal_fn, _copy(data), cut))
            except Exception as exc:
                skipped.append({"cut": key, "reason": "exception", "error": ...})
                failed += 1
                continue
            if not _outputs_equal(baseline, baseline2, rtol, atol):
                nondeterministic = True
                skipped.append({"cut": key, "reason": "nondeterministic"})
            else:
                differences.extend(cut_diffs)
        checked += 1

    status = _decide_status(nondeterministic, differences, checked, failed)
    return _report(status, selected, checked, failed, skipped, differences, ...)
```

**关键实现约束**：
1. `_validate_data`：`"close"` 必须存在且为 `pd.DataFrame`、`DatetimeIndex` 升序无重复、全部列为数值 dtype；否则 `ValueError`（CLI 捕获取 2）。
2. 每次调用 `signal_fn` 前构造**独立副本**（`_copy` / `_truncate` / `_perturb` 均返回新 dict）。
3. `_perturb`：仅 `index > cut` 且 `np.isfinite(x) & (x != 0)` 的单元格 ×1.5；其余原值。
4. `_normalize`：`None` → 空 `Series(dtype=float)`；`Mapping` → `Series`；`Series` → 索引 `str`、`.astype(float)`；其他 → `TypeError`（归入 `exception`）。
5. `_compare`：索引并集排序；`np.isclose(..., rtol, atol, equal_nan=True)`；缺失 code 视为 NaN；每（截点×变体）截断到 `max_differences`；`abs_diff` 非有限 → `None`。
6. `_decide_status`：`nondeterministic → error` > `differences → detected` > `checked==0 & failed>0 → error` > `checked==0 → insufficient_data` > `failed>0 → partial` > `no_difference`。
7. `_report` 统一构造 `LookaheadReport`；`method` 含 `variants/perturb_factor/max_points/max_differences`，`error` 时追加 `error_reason`；`recomputed_at` 用 `now` 或 `datetime.now(timezone.utc).isoformat(timespec="seconds")`；`confidence` 按 DESIGN D4 映射；`calculations` 固定 C0-C4 DAG。
8. `to_dict`：`dataclasses.asdict`；`float('nan')` → `None`（`differences` 字段在构造时已归一）；输出含 `confidence` 与 `calculations`。

---

## 3. `scripts/lookahead_check.py` 实现要点（C2）

```python
REPO_ROOT = Path(__file__).resolve().parents[1]
for path in (REPO_ROOT, Path.cwd()):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

def main(argv=None):
    args = parser.parse_args(argv)
    try:
        data = _load_data(Path(args.data_dir))          # close 必需
        signal_fn = _resolve_signal(args.signal)        # "module:fn"
        cuts = [pd.Timestamp(value) for value in args.cut] if args.cut else None
    except (OSError, ValueError, TypeError, ImportError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        report = check_lookahead(data, signal_fn, cuts, max_points=args.max_points)
    except KeyboardInterrupt:
        report = _cancelled_report()
        _write(report, args.out)
        return 130

    payload = report.to_dict()
    if args.out:
        out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
        (out / "lookahead.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"lookahead: {report.status} cuts={len(report.cut_points)} checked={report.checked} failed={report.failed}")
    return {"no_difference": 0, "detected": 1}.get(report.status, 2)
```

- `_load_data`：读取五个可选 pkl；`close` 缺失 → `FileNotFoundError`。
- `_resolve_signal`：`partition(":")`；导入/取值/可调用三检查。
- `--cut` 可重复；解析失败由 `pd.Timestamp` 抛 `ValueError` → 2。
- `--json` + `--out` 可并存（既写也打印）。

---

## 4. `scripts/trace_report.py` 修改要点（C3）

1. 常量：`LOOKAHEAD_FILE = "lookahead.json"`（**不**加入 `CORE_FILES` / `AUX_FILES`）。
2. `_missing_payload()` 增 `"lookahead": None`。
3. `_load_lookahead(run_dir, payload)`：
   - 文件不存在 → `None`；
   - `json.loads` 失败或非 dict → `{"status": "error", "reason": "invalid_json"}` + `payload["degraded"].append("lookahead")`。
4. `analyze()` 成功路径：`payload["lookahead"] = _load_lookahead(run_dir, payload)`；核心缺失早退路径保持 `None`。
5. `_section_lookahead(lookahead)`：
   - `None` → `<h2>5. 未来数据检查</h2><p class="source">未采集（运行 scripts/lookahead_check.py 生成 lookahead.json）</p>`；
   - dict → 键值表（状态 / 截点数 / checked / failed / tolerance）+ 差异表（≤20 行，超出注明「已截断」）+ `boundary` 原文；
   - 所有文本 `html.escape`；**不渲染 `recomputed_at`**；无外链/脚本。
6. `render_html`：`body = 四段 + _section_lookahead(payload.get("lookahead"))`。
7. 既有 `exit_code` 计算**零改动**。

---

## 5. 测试落盘顺序（C4）

1. A1-A6（契约/比较/截点）→ 红；
2. B1-B8（检测语义/状态机）→ 红转绿；
3. C1-C4（报告/采样）；
4. D1-D4（CLI，tmp 模块 + `sys.path` 注入 + `importlib.invalidate_caches()` + `finally` 清理 `sys.modules`）；
5. E1-E3（trace_report 第五段；复用 `importlib.util.spec_from_file_location` 加载脚本）；
6. F1-F2（P-059 S01 oracle：`build_scenario(SCENARIOS["S01"], trace_enabled=False)` → `engine.dm.get_adj_price(...)`）。

---

## 6. 门禁命令

```
.venv\Scripts\python.exe -m pytest tests/test_u_tsp_1_lookahead.py -q
.venv\Scripts\python.exe -m pytest tests/ -q            # MPLBACKEND=Agg
.venv\Scripts\python.exe -m pytest tests/ -q -k "golden"
.venv\Scripts\python.exe -m pytest tests/ -q -k "p059"
.venv\Scripts\python.exe -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services
.venv\Scripts\python.exe -m black --check .
.venv\Scripts\lint-imports.exe
uv lock --check
```

目标：collect **1652** / 全量 **1651 + 1 skipped** / golden **22** / p059 **63** / mypy **167·0** / black **343** / lint 3 kept / lock exit 0。

---

## 7. Step 6 复审记录（2026-12-02）

- **方式**：独立 agent（未参与实现），只读核对 DESIGN D1-D6 与 4 个代码/测试文件。
- **结论**：**PASS-WITH-COMMENTS**，0 阻断。5 项处置：
  1. P2 `_section_lookahead` 未在复审上下文中定位 → 已核对实现存在且用 `_fmt`（`html.escape`）；`checked/failed` 两处由裸 f-string 改为 `_fmt` 转义；不渲染 `recomputed_at`；不改 `exit_code`。
  2. P2 `_perturb_frames` 赋值告警 → 改为 `copy.loc[future, :] = scaled`。
  3. P2 `None` 输出路径 → `_normalize_output(None)` 为空 Series，A1 增加 `as_none` 断言（`no_difference`）。
  4. P3 `KeyboardInterrupt` 覆盖范围 → `try` 扩为「加载数据 + 解析信号 + 检查」整体，加载期中断同样返回 130 并尽力写报告；argparse 解析阶段中断不产报告（登记为已知边界）。
  5. P3 损坏 `lookahead.json` 无测试 → E2 增加子场景：非法 JSON → `{"status":"error","reason":"invalid_json"}` + `degraded` 含 `lookahead` + `trace_report` 仍 `exit 0`。
- **补测**：执行 `pytest tests/test_u_tsp_1_lookahead.py tests/test_p061_trace_report.py` → **35 passed**；mypy **167 files 0**。
- **下一步**：Step 7 CHECKLIST → Step 9 全量门禁。

## 8. 关闭后异构终审记录（2026-12-02，批次关闭后追加）

- **方式**：全新独立 agent（不携带 Step 2/4/6 任何复审结论），只读复核已合入 `cb8b1a5` 的代码与文档。
- **结论**：**PASS-WITH-COMMENTS**，0 阻断，**无需代码修复**。4 P2 + 2 P3 全部为边界行为/契约明确化：
  1. P2 `_select_cuts` 去重后截点数可能 `< max_points`（[lookahead.py L264-270](file:///f:/Coding/Factor_Trading_v3.0/core/lookahead.py#L264-L270)）→ **既有设计**：DESIGN D2 已登记「选中集可能 < k + 空集 insufficient_data」不变量，A6 锁定确定性，不改。
  2. P2 `Mapping` 含不可转 float 的 value → 异常被捕获记 `exception`（L320-328）→ **既有防线**：行为正确；补测试属契约明确化，登记观察不扩例。
  3. P2 `signal_fn` 输出索引**重复**时 `Series.get` 返回 Series → `_to_float` 转 NaN → 可能漏报（L357-363）→ **契约外输入**（输出索引应为唯一 code）；登记 **O-UT1-6**：实施侧如遇重复索引输出，行为等同 NaN，依赖 `signal_fn` 契约自律。
  4. P2 `inf/-inf/0` 保持原值（L309-315）→ **设计意图**（U-UT1-3 明确声明），不改。
  5. P3 argparse 阶段中断不产 cancelled 报告 → **已知边界**（Step 6 复审第 4 项已登记），不改。
  6. P3 第五段非 dict 判定覆盖 None/非法类型 → 行为正确（缺失显示「未采集」、损坏显示 `invalid_json`），不改。
- **登记**：O-UT1-6（输出索引重复 → 按 NaN 处理，契约外）；其余 5 项均已有设计/测试/文档覆盖。
- **判定**：批次维持关闭，台账/门禁读数不变。
