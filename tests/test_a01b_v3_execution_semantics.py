"""A-01b1 V3 时点与掩码回归（T-A01b-01..12）。

覆盖：signal_lag（默认 1 / opt-out 0 / 早退）、mask_policy（reject / allow_missing）、
limitations schema 1.4、P-015 规格 lag 镜像。
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "external_benchmark"))

from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine
from _spec import CaseSpec, build_data, simulate_v3_spec

LIMITATION_KEYS = {
    "schema_version",
    "purpose",
    "unsupported_features",
    "selection_rule",
    "tie_break",
    "execution_timing",
    "execution_price",
    "signal_timing",
    "signal_lag",
    "cost_model",
    "cost_components",
    "lot_rounding",
    "lot_size",
    "cash_guard",
    "masks_applied",
    "price_guard",
    "data_provenance",
}

METRICS_METHOD_KEYS = {
    "annualization_days",
    "risk_free_rate",
    "annual_return",
    "annual_volatility",
    "sharpe_ratio",
    "max_drawdown",
}


def _frames(factor_rows, close_rows=None):
    factor = np.asarray(factor_rows, dtype=np.float64)
    n_dates, n_stocks = factor.shape
    if close_rows is None:
        close = np.full((n_dates, n_stocks), 10.0)
    else:
        close = np.asarray(close_rows, dtype=np.float64)
    codes = [f"S{i}" for i in range(n_stocks)]
    dates = pd.date_range("2024-01-02", periods=n_dates, freq="B").strftime("%Y-%m-%d")
    close_df = pd.DataFrame(close, index=dates, columns=codes)
    factor_df = pd.DataFrame(factor, index=dates, columns=codes)
    return close_df, factor_df, dates, codes


def _mask(dates, codes, false_cols=()):
    mask = pd.DataFrame(True, index=dates, columns=codes)
    for col in false_cols:
        mask[col] = False
    return mask


def _make_loader(factor_rows, close_rows=None, buyable=None, sellable=None):
    close_df, factor_df, _, _ = _frames(factor_rows, close_rows)
    return DataLoaderV3.from_pandas_dataframes(
        close=close_df,
        factor_dict={"factor": factor_df},
        buyable=buyable,
        sellable=sellable,
    )


def _run(
    factor_rows,
    top_n=1,
    lag=1,
    mask_policy=None,
    buyable=None,
    sellable=None,
    close_rows=None,
    capital=10_000.0,
    rebalance_freq=1,
):
    dl = _make_loader(factor_rows, close_rows=close_rows, buyable=buyable, sellable=sellable)
    cfg = {
        "initial_capital": capital,
        "rebalance_freq": rebalance_freq,
        "top_n": top_n,
        "cost_rate": 0.0,
        "signal_lag": lag,
    }
    if mask_policy is not None:
        cfg["mask_policy"] = mask_policy
    engine = VectorBacktestEngine(cfg)
    engine.setup(dl)
    return engine, engine.run()


def test_t01_missing_both_masks_rejected():
    with pytest.raises(ValueError) as exc:
        _run([[1.0, 2.0], [1.0, 2.0]], top_n=1)
    msg = str(exc.value)
    assert "buyable" in msg
    assert "sellable" in msg
    assert "allow_missing" in msg


def test_t02_missing_sellable_rejected():
    _, _, dates, codes = _frames([[1.0, 2.0], [1.0, 2.0]])
    buyable = _mask(dates, codes)
    with pytest.raises(ValueError) as exc:
        _run([[1.0, 2.0], [1.0, 2.0]], top_n=1, buyable=buyable)
    assert "sellable" in str(exc.value)


def test_t03_allow_missing_runs_all_true(caplog):
    with caplog.at_level(logging.WARNING, logger="core.engine_v3_vector"):
        _, results = _run(
            [[1.0, 2.0], [1.0, 2.0], [1.0, 2.0]], top_n=1, mask_policy="allow_missing"
        )
    assert results["limitations"]["masks_applied"] == {
        "buyable": False,
        "sellable": False,
        "policy": "allow_missing",
    }
    warnings = [r for r in caplog.records if "allow_missing" in r.getMessage()]
    assert len(warnings) == 1


def test_t04_signal_lag_uses_previous_day():
    _, _, dates, codes = _frames([[1.0, 2.0], [2.0, 1.0], [1.0, 2.0]])
    buyable = _mask(dates, codes)
    sellable = _mask(dates, codes)
    engine, _ = _run(
        [[1.0, 2.0], [2.0, 1.0], [1.0, 2.0]],
        top_n=1,
        lag=1,
        buyable=buyable,
        sellable=sellable,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == 0.0 and positions[1, 1] > 0.0
    assert positions[2, 0] > 0.0 and positions[2, 1] == 0.0


def test_t05_signal_lag_zero_is_same_bar():
    _, _, dates, codes = _frames([[1.0, 2.0], [2.0, 1.0], [1.0, 2.0]])
    buyable = _mask(dates, codes)
    sellable = _mask(dates, codes)
    engine, _ = _run(
        [[1.0, 2.0], [2.0, 1.0], [1.0, 2.0]],
        top_n=1,
        lag=0,
        buyable=buyable,
        sellable=sellable,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] > 0.0 and positions[1, 1] == 0.0
    assert positions[2, 0] == 0.0 and positions[2, 1] > 0.0


def test_t06_signal_lag_skips_early_rebalance():
    _, _, dates, codes = _frames([[1.0, 2.0]] * 3)
    buyable = _mask(dates, codes)
    sellable = _mask(dates, codes)
    engine, _ = _run(
        [[1.0, 2.0]] * 3,
        top_n=1,
        lag=2,
        buyable=buyable,
        sellable=sellable,
        capital=10_000.0,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert np.all(positions[1] == 0.0)
    assert engine._cash is not None and engine._cash[1] == 10_000.0
    assert positions[2, 1] > 0.0


def test_t07_limitations_schema_1_1():
    _, _, dates, codes = _frames([[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]])
    buyable = _mask(dates, codes)
    sellable = _mask(dates, codes)
    engine, results = _run(
        [[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]],
        top_n=2,
        lag=1,
        buyable=buyable,
        sellable=sellable,
    )
    limitations = results["limitations"]
    assert set(limitations) == LIMITATION_KEYS
    assert limitations["schema_version"] == "1.5"
    assert limitations["purpose"] == engine.purpose
    assert limitations["unsupported_features"] == engine.unsupported_features
    assert limitations["selection_rule"] == "long_only_signal_desc_top_n"
    assert limitations["tie_break"] == "signal_desc_index_asc"
    assert limitations["execution_timing"] == "next_close"
    assert limitations["signal_timing"] == "lagged_close"
    assert limitations["signal_lag"] == 1
    assert limitations["cost_model"] == "flat_rate"
    assert limitations["cost_components"] == {"mode": "flat_rate", "rate": 0.0}
    assert limitations["lot_rounding"] is False
    assert limitations["lot_size"] == 100
    assert limitations["cash_guard"] is False
    assert limitations["masks_applied"] == {
        "buyable": True,
        "sellable": True,
        "policy": "reject",
    }
    assert set(results["metrics_method"]) == METRICS_METHOD_KEYS


def test_t08_legacy_mode_reproduces_a01a():
    row = [2.0, -3.0, 1.0, 0.5]
    engine, results = _run([row, row, row], top_n=2, lag=0, mask_policy="allow_missing")
    positions = engine.get_positions()
    assert positions is not None
    for day in range(1, 3):
        assert positions[day, 0] > 0.0
        assert positions[day, 1] == 0.0
        assert positions[day, 2] > 0.0
        assert positions[day, 3] == 0.0
        assert int(np.sum(positions[day] > 0)) == 2
    assert results["limitations"]["signal_timing"] == "same_close"


def test_t09_invalid_signal_lag_rejected():
    for bad in (-1, True, 1.5):
        with pytest.raises(ValueError):
            VectorBacktestEngine({"signal_lag": bad})
    engine = VectorBacktestEngine({"signal_lag": np.int64(2)})
    assert engine._signal_lag == 2
    assert type(engine._signal_lag) is int


def test_t10_invalid_mask_policy_rejected():
    with pytest.raises(ValueError):
        VectorBacktestEngine({"mask_policy": "warn"})


def test_t11_masks_applied_partial_allow():
    factor = np.tile(np.array([4.0, 3.0, 2.0, 1.0]), (3, 1))
    _, _, dates, codes = _frames(factor)
    buyable = _mask(dates, codes, false_cols=("S0",))
    engine, results = _run(factor, top_n=2, lag=1, mask_policy="allow_missing", buyable=buyable)
    assert results["limitations"]["masks_applied"] == {
        "buyable": True,
        "sellable": False,
        "policy": "allow_missing",
    }
    positions = engine.get_positions()
    assert positions is not None
    for day in range(1, 3):
        assert positions[day, 0] == 0.0
        assert positions[day, 1] > 0.0
        assert positions[day, 2] == 0.0
        assert positions[day, 3] == 0.0


def test_t12_spec_signal_lag_mirror():
    close_df, factor_df, _ = build_data(
        CaseSpec(case="B4", layer="L3", entry_mode="orders", cost_rate=0.0, top_n=2)
    )
    spec = CaseSpec(case="B4", layer="L3", entry_mode="orders", cost_rate=0.0, top_n=2)
    spec_res = simulate_v3_spec(close_df.values, factor_df.values, spec)

    # lag=1：i=3 仍用 factor[2]（旧序），i=4 才用 factor[3]（新序）
    assert spec_res["qty"][3, 2] > 0.0 and spec_res["qty"][3, 3] > 0.0
    assert spec_res["qty"][3, 0] == 0.0 and spec_res["qty"][3, 1] == 0.0
    assert spec_res["qty"][4, 0] > 0.0 and spec_res["qty"][4, 1] > 0.0
    assert spec_res["qty"][4, 2] == 0.0 and spec_res["qty"][4, 3] == 0.0

    _, _, dates, codes = _frames(factor_df.values, close_rows=close_df.values)
    buyable = _mask(dates, codes)
    sellable = _mask(dates, codes)
    engine, _ = _run(
        factor_df.values,
        top_n=2,
        lag=1,
        buyable=buyable,
        sellable=sellable,
        close_rows=close_df.values,
        capital=10_000_000.0,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert np.allclose(positions, spec_res["qty"], rtol=1e-9, atol=1e-6)
    assert np.allclose(engine._portfolio_value, spec_res["pv"], rtol=1e-9, atol=1e-6)
