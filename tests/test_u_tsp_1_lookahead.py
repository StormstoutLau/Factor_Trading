"""U-TSP-1 未来数据检查器测试（27 例）。

覆盖：契约与比较（A6）/ 检测语义与状态机（B8）/ 报告与采样（C4）/
CLI（D4）/ trace_report 第五段（E3）/ P-059 oracle（F2）。
所有夹具为闭式构造，禁录制。
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from _synth_fixture import write_price_fixture

DATES = pd.bdate_range("2024-01-02", periods=12)
CODES = ("000001", "000002")


# ---------------------------------------------------------------------------
# 模块加载（scripts 无 __init__，与 P-061 报告测试同款）
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, _REPO_ROOT / "scripts" / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lookahead_check = _load_script("u_tsp_1_lookahead_check", "lookahead_check.py")
trace_report = _load_script("u_tsp_1_trace_report", "trace_report.py")

from core.lookahead import (  # noqa: E402
    BOUNDARY,
    CONFIDENCE_LEVELS,
    DEFAULT_ATOL,
    DEFAULT_RTOL,
    STATUSES,
    check_lookahead,
)

# ---------------------------------------------------------------------------
# 通用夹具与信号函数
# ---------------------------------------------------------------------------


def _frames(
    close: np.ndarray | None = None,
    *,
    open_: np.ndarray | None = None,
) -> dict[str, pd.DataFrame]:
    if close is None:
        base = np.arange(len(DATES), dtype=float).reshape(-1, 1) + 10.0
        close = np.tile(base, (1, len(CODES)))
    frames = {"close": pd.DataFrame(close, index=DATES, columns=list(CODES))}
    if open_ is not None:
        frames["open"] = pd.DataFrame(open_, index=DATES, columns=list(CODES))
    return frames


def _safe(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    frame = data["close"]
    return frame.loc[frame.index <= cut].tail(3).mean()


def _leaky_last(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    return data["close"].iloc[-1]


def _length_only(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    return pd.Series({"n": float(len(data["close"]))})


def _future_open(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    return data["open"].iloc[-1]


def _raise_fn(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    raise RuntimeError("boom")


def _blocked_at(blocked: pd.Timestamp):
    def signal_fn(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
        if pd.Timestamp(cut) == blocked:
            raise RuntimeError("blocked")
        return _safe(data, cut)

    return signal_fn


def _alternating():
    counter = {"n": 0}

    def signal_fn(data: dict[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
        counter["n"] += 1
        return pd.Series({"000001": float(counter["n"])})

    return signal_fn


# ---------------------------------------------------------------------------
# A 契约与比较（6）
# ---------------------------------------------------------------------------


def test_a1_series_and_mapping_equivalent():
    def as_series(data, cut):
        return pd.Series({"000001": 0.5, "000002": 0.5})

    def as_mapping(data, cut):
        return {"000001": 0.5, "000002": 0.5}

    def as_none(data, cut):
        return None

    assert check_lookahead(_frames(), as_series).status == "no_difference"
    assert check_lookahead(_frames(), as_mapping).status == "no_difference"
    assert check_lookahead(_frames(), as_none).status == "no_difference"


def test_a2_nan_equals_nan_but_value_differs():
    def all_nan(data, cut):
        return pd.Series({code: np.nan for code in data["close"].columns})

    assert check_lookahead(_frames(), all_nan).status == "no_difference"

    close = np.full((len(DATES), 1), 10.0)
    close[4:, 0] = np.nan
    frames = {"close": pd.DataFrame(close, index=DATES, columns=["000001"])}
    report = check_lookahead(frames, _leaky_last, [DATES[3]])
    assert report.status == "detected"
    assert any(item.variant == "delete" for item in report.differences)


def test_a3_tolerance_boundary():
    close = np.full((len(DATES), 1), 10.0)
    close[-1, 0] = 10.0 + 1e-9
    frames = {"close": pd.DataFrame(close, index=DATES, columns=["000001"])}

    def capped(data, cut):
        value = float(data["close"].iloc[-1, 0])
        return pd.Series({"000001": min(value, 10.0 + 1e-9)})

    loose = check_lookahead(frames, capped, [DATES[5]])
    assert loose.status == "no_difference"
    strict = check_lookahead(frames, capped, [DATES[5]], rtol=0.0, atol=0.0)
    assert strict.status == "detected"


def test_a4_index_union_detects_missing_code():
    def shrinking(data, cut):
        columns = list(data["close"].columns)[: 2 if len(data["close"]) > 6 else 1]
        return {code: 1.0 for code in columns}

    report = check_lookahead(_frames(), shrinking, [DATES[5]])
    assert report.status == "detected"
    assert any(item.code == "000002" and item.tampered is None for item in report.differences)


def test_a5_invalid_explicit_cut_marks_insufficient():
    report = check_lookahead(_frames(), _safe, [DATES[-1]])
    assert report.status == "insufficient_data"
    assert report.cut_points == ()
    assert [item["reason"] for item in report.skipped] == ["not_eligible"]


def test_a6_default_cut_selection_deterministic():
    first = check_lookahead(_frames(), _safe)
    second = check_lookahead(_frames(), _safe)
    assert len(first.cut_points) == 3
    assert first.cut_points == second.cut_points
    assert first.cut_points == (
        DATES[0].strftime("%Y-%m-%d"),
        DATES[5].strftime("%Y-%m-%d"),
        DATES[10].strftime("%Y-%m-%d"),
    )
    assert DATES[-1].strftime("%Y-%m-%d") not in first.cut_points


# ---------------------------------------------------------------------------
# B 检测语义（8）
# ---------------------------------------------------------------------------


def test_b1_safe_signal_no_difference():
    report = check_lookahead(_frames(), _safe)
    assert report.status == "no_difference"
    assert report.checked == 3
    assert report.failed == 0
    assert report.differences == ()


def test_b2_leaky_last_row_detected():
    report = check_lookahead(_frames(), _leaky_last)
    assert report.status == "detected"
    assert any(item.variant == "perturb" for item in report.differences)


def test_b3_length_dependence_detected_on_delete():
    report = check_lookahead(_frames(), _length_only)
    assert report.status == "detected"
    assert any(item.variant == "delete" for item in report.differences)


def test_b4_future_other_key_detected():
    open_ = np.arange(len(DATES), dtype=float).reshape(-1, 1) + 100.0
    open_ = np.tile(open_, (1, len(CODES)))
    report = check_lookahead(_frames(open_=open_), _future_open)
    assert report.status == "detected"


def test_b5_all_exceptions_error():
    report = check_lookahead(_frames(), _raise_fn)
    assert report.status == "error"
    assert report.method["error_reason"] == "all_failed"
    assert report.checked == 0
    assert report.failed == 3


def test_b6_partial_when_some_cuts_fail():
    report = check_lookahead(_frames(), _blocked_at(DATES[5]), [DATES[2], DATES[5]])
    assert report.status == "partial"
    assert report.checked == 1
    assert report.failed == 1


def test_b7_single_row_insufficient():
    frames = {"close": pd.DataFrame([[10.0]], index=DATES[:1], columns=["000001"])}
    report = check_lookahead(frames, _safe)
    assert report.status == "insufficient_data"
    assert report.cut_points == ()


def test_b8_nondeterministic_error_not_detected():
    report = check_lookahead(_frames(), _alternating())
    assert report.status == "error"
    assert report.method["error_reason"] == "nondeterministic"
    assert any(item["reason"] == "nondeterministic" for item in report.skipped)


# ---------------------------------------------------------------------------
# C 报告与采样（4）
# ---------------------------------------------------------------------------


def test_c1_report_schema_and_boundary():
    payload = check_lookahead(_frames(), _leaky_last).to_dict()
    assert payload["schema_version"] == "1.0"
    assert payload["status"] in STATUSES
    assert "不是全时点无泄漏证明" in payload["boundary"]
    assert set(payload) >= {
        "status",
        "confidence",
        "calculations",
        "cut_points",
        "checked",
        "failed",
        "skipped",
        "differences",
        "tolerance",
        "method",
        "boundary",
        "recomputed_at",
    }
    assert payload["confidence"] in CONFIDENCE_LEVELS
    assert [step["id"] for step in payload["calculations"]] == ["C0", "C1", "C2", "C3", "C4"]
    assert payload["calculations"][1]["depends_on"] == ["C0"]
    json.dumps(payload)

    assert check_lookahead(_frames(), _safe).confidence == "inferred"
    assert check_lookahead(_frames(), _raise_fn).confidence == "unverified"
    assert check_lookahead(_frames(), _alternating()).confidence == "refuted"


def test_c2_detected_beats_partial():
    def signal_fn(data, cut):
        if pd.Timestamp(cut) == DATES[5]:
            raise RuntimeError("blocked")
        return _leaky_last(data, cut)

    report = check_lookahead(_frames(), signal_fn, [DATES[2], DATES[5]])
    assert report.status == "detected"
    assert report.checked == 1
    assert report.failed == 1


def test_c3_differences_capped():
    columns = [f"C{index:02d}" for index in range(10)]
    close = np.tile(np.arange(len(DATES), dtype=float).reshape(-1, 1) + 10.0, (1, len(columns)))
    frames = {"close": pd.DataFrame(close, index=DATES, columns=columns)}
    report = check_lookahead(frames, _leaky_last, [DATES[5]], max_differences=3)
    assert report.status == "detected"
    per_variant: dict[str, int] = {}
    for item in report.differences:
        per_variant[item.variant] = per_variant.get(item.variant, 0) + 1
    assert per_variant == {"delete": 3, "perturb": 3}


def test_c4_recomputed_at_injected_now():
    now = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
    report = check_lookahead(_frames(), _safe, now=now, rtol=1e-5, atol=1e-8)
    assert report.recomputed_at == "2026-12-02T12:00:00+00:00"
    assert report.tolerance == {"rtol": 1e-5, "atol": 1e-8}
    assert report.tolerance["rtol"] != DEFAULT_RTOL
    assert report.tolerance["atol"] != DEFAULT_ATOL


# ---------------------------------------------------------------------------
# D CLI（4）
# ---------------------------------------------------------------------------

_MODULE_SOURCE = """
import pandas as pd


def safe(data, cut):
    frame = data["close"]
    return frame.loc[frame.index <= cut].tail(3).mean()


def leaky(data, cut):
    return data["close"].iloc[-1]


NOT_CALLABLE = 1
"""


def _write_signal_module(root: Path) -> str:
    (root / "probe_lookahead_sig.py").write_text(_MODULE_SOURCE, encoding="utf-8")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    importlib.invalidate_caches()
    sys.modules.pop("probe_lookahead_sig", None)
    return "probe_lookahead_sig"


def _cleanup_signal_module(root: Path) -> None:
    sys.modules.pop("probe_lookahead_sig", None)
    if str(root) in sys.path:
        sys.path.remove(str(root))


def _write_data(root: Path) -> Path:
    base = np.arange(len(DATES), dtype=float).reshape(-1, 1) + 10.0
    close = np.tile(base, (1, len(CODES)))
    write_price_fixture(root, DATES, list(CODES), close)
    return root


def test_d1_cli_writes_json_and_exit_zero(tmp_path: Path):
    data_dir = _write_data(tmp_path / "data")
    module = _write_signal_module(tmp_path)
    out = tmp_path / "out"
    try:
        code = lookahead_check.main(
            ["--data-dir", str(data_dir), "--signal", f"{module}:safe", "--out", str(out)]
        )
    finally:
        _cleanup_signal_module(tmp_path)
    assert code == 0
    payload = json.loads((out / "lookahead.json").read_text(encoding="utf-8"))
    assert payload["status"] == "no_difference"


def test_d2_cli_detected_exit_one(tmp_path: Path):
    data_dir = _write_data(tmp_path / "data")
    module = _write_signal_module(tmp_path)
    try:
        code = lookahead_check.main(["--data-dir", str(data_dir), "--signal", f"{module}:leaky"])
    finally:
        _cleanup_signal_module(tmp_path)
    assert code == 1


def test_d3_cli_bad_signal_exit_two(tmp_path: Path):
    module = _write_signal_module(tmp_path)
    data_dir = _write_data(tmp_path / "data")
    empty = tmp_path / "empty"
    empty.mkdir()
    try:
        assert (
            lookahead_check.main(["--data-dir", str(data_dir), "--signal", "no_such_module_xyz:fn"])
            == 2
        )
        assert (
            lookahead_check.main(
                ["--data-dir", str(data_dir), "--signal", f"{module}:NOT_CALLABLE"]
            )
            == 2
        )
        assert lookahead_check.main(["--data-dir", str(empty), "--signal", f"{module}:safe"]) == 2
    finally:
        _cleanup_signal_module(tmp_path)


def test_d4_cli_json_stdout_without_out(tmp_path: Path, capsys: Any):
    data_dir = _write_data(tmp_path / "data")
    module = _write_signal_module(tmp_path)
    try:
        code = lookahead_check.main(
            ["--data-dir", str(data_dir), "--signal", f"{module}:safe", "--json"]
        )
    finally:
        _cleanup_signal_module(tmp_path)
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "no_difference"
    assert not (data_dir / "lookahead.json").exists()


# ---------------------------------------------------------------------------
# E trace_report 第五段（3）
# ---------------------------------------------------------------------------


def _trace_rows(columns: tuple[str, ...], values: dict[str, str]) -> dict[str, str]:
    return {column: values.get(column, "") for column in columns}


def _write_trace_run(root: Path, lookahead: dict[str, Any] | None = None) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    day = _trace_rows(
        trace_report.TRACE_DAY_COLUMNS,
        {
            "date": "2024-01-02",
            "stock": "000001",
            "trace_id": "2024-01-02|000001",
            "signal": "1.0",
            "target_weight": "1.0",
            "target_qty": "100",
            "current_qty": "0",
            "is_exit": "False",
            "tradable": "True",
            "buyable": "True",
            "sellable": "True",
            "position_qty": "100",
            "position_value": "1000",
            "close_reason": "",
            "nav": "1004",
        },
    )
    order = _trace_rows(
        trace_report.TRACE_ORDER_COLUMNS,
        {
            "order_ref": "2024-01-02|000001|BUY|00001",
            "trace_id": "2024-01-02|000001",
            "date": "2024-01-02",
            "stock": "000001",
            "side": "BUY",
            "qty": "100",
            "filled_qty": "100",
            "status": "filled",
            "create_date": "2024-01-02",
            "execute_date": "2024-01-02",
            "execute_price": "10.0",
        },
    )
    fill = _trace_rows(
        trace_report.TRACE_FILL_COLUMNS,
        {
            "fill_ref": "2024-01-02|000001|BUY|00001|1",
            "order_ref": "2024-01-02|000001|BUY|00001",
            "date": "2024-01-02",
            "stock": "000001",
            "side": "BUY",
            "qty": "100",
            "price": "10.0",
            "amount": "1000.0",
            "cost": "0.0",
            "net_amount": "-1000.0",
            "multiplier": "1.0",
        },
    )
    pd.DataFrame([day]).to_csv(root / "trace_day.csv", index=False)
    pd.DataFrame([order]).to_csv(root / "trace_order.csv", index=False)
    pd.DataFrame([fill]).to_csv(root / "trace_fill.csv", index=False)
    alignment = {
        "schema_version": "1.0",
        "counts": {"orders": 1, "fills": 1},
        "reconcile": {"amount_sum": 1000.0, "residual": 0.0},
    }
    (root / "alignment.json").write_text(json.dumps(alignment), encoding="utf-8")
    if lookahead is not None:
        (root / "lookahead.json").write_text(
            json.dumps(lookahead, ensure_ascii=False), encoding="utf-8"
        )
    return root


def _lookahead_payload(status: str = "no_difference") -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "status": status,
        "boundary": BOUNDARY,
        "tolerance": {"rtol": DEFAULT_RTOL, "atol": DEFAULT_ATOL},
        "cut_points": ["2024-01-05"],
        "checked": 1,
        "failed": 0,
        "skipped": [],
        "differences": (
            [
                {
                    "cut": "2024-01-05",
                    "variant": "perturb",
                    "code": "000001",
                    "baseline": 1.0,
                    "tampered": 1.5,
                    "abs_diff": 0.5,
                }
            ]
            if status == "detected"
            else []
        ),
        "recomputed_at": "2026-12-02T12:00:00+00:00",
    }


def test_e1_html_renders_fifth_section(tmp_path: Path):
    root = _write_trace_run(tmp_path / "run", _lookahead_payload())
    assert trace_report.main(["--run-dir", str(root)]) == 0
    text = (root / "trace.html").read_text(encoding="utf-8")
    assert "5. 未来数据检查" in text
    assert "no_difference" in text
    assert "不是全时点无泄漏证明" in text
    assert "http://" not in text and "https://" not in text


def test_e2_missing_lookahead_shows_not_collected(tmp_path: Path):
    root = _write_trace_run(tmp_path / "run")
    assert trace_report.main(["--run-dir", str(root)]) == 0
    text = (root / "trace.html").read_text(encoding="utf-8")
    assert "5. 未来数据检查" in text
    assert "未采集" in text
    payload = json.loads((root / "missing.json").read_text(encoding="utf-8"))
    assert payload["lookahead"] is None

    corrupted = _write_trace_run(tmp_path / "corrupted")
    (corrupted / "lookahead.json").write_text("{invalid json", encoding="utf-8")
    assert trace_report.main(["--run-dir", str(corrupted)]) == 0
    broken = json.loads((corrupted / "missing.json").read_text(encoding="utf-8"))
    assert broken["lookahead"] == {"status": "error", "reason": "invalid_json"}
    assert "lookahead" in broken["degraded"]


def test_e3_lookahead_does_not_change_exit_code_and_html_deterministic(tmp_path: Path):
    root = _write_trace_run(tmp_path / "run", _lookahead_payload("detected"))
    assert trace_report.main(["--run-dir", str(root)]) == 0
    first = (root / "trace.html").read_bytes()
    assert trace_report.main(["--run-dir", str(root)]) == 0
    assert (root / "trace.html").read_bytes() == first
    assert "detected" in first.decode("utf-8")


# ---------------------------------------------------------------------------
# F P-059 oracle（2）
# ---------------------------------------------------------------------------


def _s01_frames() -> dict[str, pd.DataFrame]:
    from _scenarios_builder import build_scenario
    from _scenarios_cases import SCENARIOS

    run = build_scenario(SCENARIOS["S01"], trace_enabled=False)
    dm = run.engine.dm
    return {"close": dm.get_adj_price("close", "raw")}


def test_f1_scenario_oracle_safe_signal_no_difference():
    def safe(data, cut):
        frame = data["close"]
        return frame.loc[frame.index <= cut].tail(2).mean()

    report = check_lookahead(_s01_frames(), safe)
    assert report.status == "no_difference"


def test_f2_scenario_oracle_leaky_signal_detected():
    report = check_lookahead(_s01_frames(), _leaky_last)
    assert report.status == "detected"
