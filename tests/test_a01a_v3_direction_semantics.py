"""A-01a V3 方向选股 / tie-break / 结果限制块回归（T-A01a-01..09）。"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "external_benchmark"))

from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine, _rebalance_kernel
from _reference_impl import ref_rebalance_kernel
from _spec import select_top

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

# A-01b2：默认账务参数（guard/lot_size/lot_rounding/model/五费率）
DEFAULT_COST_ARGS = (False, 100, False, 0, 0.0003, 5.0, 0.0005, 0.00001, 0.001)


def _kernel_positions(
    signal: np.ndarray,
    top_n: int,
    positions: np.ndarray | None = None,
    cash: float = 1_000_000.0,
    last_pv: float = 1_000_000.0,
) -> np.ndarray:
    """在全是可买/可卖、价格 10.0 的夹具下调用内核，返回新持仓。"""
    signal = np.asarray(signal, dtype=np.float64)
    n_stocks = len(signal)
    if positions is None:
        positions = np.zeros(n_stocks)
    new_positions, _ = _rebalance_kernel(
        positions.copy(),
        cash,
        last_pv,
        signal,
        np.full(n_stocks, 10.0),
        np.ones(n_stocks, dtype=bool),
        np.ones(n_stocks, dtype=bool),
        top_n,
        0.0,
        *DEFAULT_COST_ARGS,
    )
    return new_positions


def _ref_positions(signal: np.ndarray, top_n: int) -> np.ndarray:
    signal = np.asarray(signal, dtype=np.float64)
    n_stocks = len(signal)
    new_positions, _ = ref_rebalance_kernel(
        np.zeros(n_stocks),
        1_000_000.0,
        1_000_000.0,
        signal,
        np.full(n_stocks, 10.0),
        np.ones(n_stocks, dtype=bool),
        np.ones(n_stocks, dtype=bool),
        top_n,
        0.0,
        *DEFAULT_COST_ARGS,
    )
    return new_positions


def _run_engine(factor_rows, top_n, buyable=None, sellable=None, mask_policy=None):
    factor = np.asarray(factor_rows, dtype=np.float64)
    n_dates, n_stocks = factor.shape
    codes = [f"S{i}" for i in range(n_stocks)]
    dates = pd.date_range("2024-01-02", periods=n_dates, freq="B").strftime("%Y-%m-%d")
    close_df = pd.DataFrame(np.full((n_dates, n_stocks), 10.0), index=dates, columns=codes)
    factor_df = pd.DataFrame(factor, index=dates, columns=codes)
    dl = DataLoaderV3.from_pandas_dataframes(
        close=close_df,
        factor_dict={"factor": factor_df},
        buyable=buyable,
        sellable=sellable,
    )
    cfg = {
        "initial_capital": 10_000.0,
        "rebalance_freq": 1,
        "top_n": top_n,
        "cost_rate": 0.0,
    }
    if mask_policy is not None:
        cfg["mask_policy"] = mask_policy
    engine = VectorBacktestEngine(cfg)
    engine.setup(dl)
    results = engine.run()
    return engine, results


def test_t01_negative_signal_not_bought_kernel():
    new_positions = _kernel_positions(np.array([2.0, -3.0, 1.0, 0.5]), 2)
    assert new_positions[0] > 0.0
    assert new_positions[1] == 0.0
    assert new_positions[2] > 0.0
    assert new_positions[3] == 0.0


def test_t02_tie_exact_top_n_kernel():
    new_positions = _kernel_positions(np.ones(4), 2)
    assert new_positions[0] > 0.0
    assert new_positions[1] > 0.0
    assert new_positions[2] == 0.0
    assert new_positions[3] == 0.0
    assert int(np.sum(new_positions > 0)) == 2


def test_t03_engine_direction_and_tie():
    row = [2.0, -3.0, 1.0, 0.5]
    engine, _ = _run_engine([row, row, row], top_n=2, mask_policy="allow_missing")
    positions = engine.get_positions()
    assert positions is not None
    for day in range(1, 3):
        assert positions[day, 1] == 0.0
        assert positions[day, 0] > 0.0
        assert positions[day, 2] > 0.0
        assert positions[day, 3] == 0.0
        assert int(np.sum(positions[day] > 0)) == 2


def test_t04_limitations_schema_no_masks():
    row = [2.0, -3.0, 1.0, 0.5]
    engine, results = _run_engine([row, row, row], top_n=2, mask_policy="allow_missing")
    limitations = results["limitations"]
    assert set(limitations) == LIMITATION_KEYS
    assert limitations["schema_version"] == "1.5"
    assert limitations["purpose"] == engine.purpose
    assert limitations["unsupported_features"] == engine.unsupported_features
    assert limitations["unsupported_features"] is not engine.unsupported_features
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
        "buyable": False,
        "sellable": False,
        "policy": "allow_missing",
    }
    assert set(results["metrics_method"]) == METRICS_METHOD_KEYS


def test_t05_masks_applied_partial_and_no_backfill():
    factor = np.tile(np.array([4.0, 3.0, 2.0, 1.0]), (3, 1))
    n_dates, n_stocks = factor.shape
    codes = [f"S{i}" for i in range(n_stocks)]
    dates = pd.date_range("2024-01-02", periods=n_dates, freq="B").strftime("%Y-%m-%d")
    buyable = pd.DataFrame(np.ones((n_dates, n_stocks), dtype=bool), index=dates, columns=codes)
    buyable.loc[:, "S0"] = False

    engine, results = _run_engine(factor, top_n=2, buyable=buyable, mask_policy="allow_missing")
    assert results["limitations"]["masks_applied"] == {
        "buyable": True,
        "sellable": False,
        "policy": "allow_missing",
    }
    positions = engine.get_positions()
    assert positions is not None
    for day in range(1, n_dates):
        assert positions[day, 0] == 0.0
        assert positions[day, 1] > 0.0
        assert positions[day, 2] == 0.0
        assert positions[day, 3] == 0.0

    sellable = pd.DataFrame(np.ones((n_dates, n_stocks), dtype=bool), index=dates, columns=codes)
    _, results_both = _run_engine(
        factor, top_n=2, buyable=buyable, sellable=sellable, mask_policy="allow_missing"
    )
    assert results_both["limitations"]["masks_applied"] == {
        "buyable": True,
        "sellable": True,
        "policy": "allow_missing",
    }


def test_t06_non_abs_branch_unchanged():
    new_positions = _kernel_positions(np.array([1.0, -1.0]), 2)
    assert new_positions[0] > 0.0
    assert new_positions[1] == 0.0


def test_t07_top_n_nonpositive_holds_existing():
    positions = np.array([1.0, 2.0, 3.0, 4.0])
    signal = np.array([1.0, 2.0, 3.0, 4.0])
    for sig in (signal, -signal):
        new_positions = _kernel_positions(sig, 0, positions=positions, cash=100.0, last_pv=500.0)
        assert np.array_equal(new_positions, positions)
    _, new_cash = _rebalance_kernel(
        positions.copy(),
        100.0,
        500.0,
        signal,
        np.full(4, 10.0),
        np.ones(4, dtype=bool),
        np.ones(4, dtype=bool),
        0,
        0.0,
        *DEFAULT_COST_ARGS,
    )
    assert new_cash == 100.0


_T08_GROUPS = [
    ([2.0, -3.0, 1.0, 0.5], 2, [True, False, True, False]),
    ([1.0, 1.0, 1.0, 1.0], 2, [True, True, False, False]),
    ([-1.0, -2.0, -3.0, -4.0], 2, [False, False, False, False]),
    ([0.0, 0.0, 0.0, 0.0], 2, [False, False, False, False]),
    ([np.nan, 2.0, -1.0, 3.0], 2, [False, True, False, True]),
    ([1.0, -1.0], 2, [True, False]),
    ([1.0, 2.0, 3.0, 4.0], 0, [False, False, False, False]),
]


def test_t08_mirror_parity():
    for signal, top_n, expected in _T08_GROUPS:
        signal_arr = np.asarray(signal, dtype=np.float64)
        expected_mask = np.asarray(expected, dtype=bool)
        kernel_mask = _kernel_positions(signal_arr, top_n) > 0
        ref_mask = _ref_positions(signal_arr, top_n) > 0
        spec_mask = np.asarray(select_top(signal_arr, top_n), dtype=bool)
        assert np.array_equal(kernel_mask, expected_mask), (signal, top_n, kernel_mask)
        assert np.array_equal(ref_mask, expected_mask), (signal, top_n, ref_mask)
        assert np.array_equal(spec_mask, expected_mask), (signal, top_n, spec_mask)
        assert np.array_equal(kernel_mask, ref_mask)
        assert np.array_equal(kernel_mask, spec_mask)


def test_t09_spec_select_top_semantics():
    assert np.array_equal(
        select_top(np.array([2.0, -3.0, 1.0, 0.5]), 2),
        np.array([True, False, True, False]),
    )
    assert np.array_equal(
        select_top(np.array([1.0, 1.0, 1.0, 1.0]), 2),
        np.array([True, True, False, False]),
    )
