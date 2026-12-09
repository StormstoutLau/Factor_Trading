"""A-01b3 V3 成交价 execution_price=open 回归（T-A01b3-01..16）。

覆盖：默认 close 零变化、open 成交（买/卖/成本/守卫/整手）、估值仍用 close、
非法配置与前视组合拒绝、limitations schema 1.4、P-015 规格 1.3、引擎↔参考实现差分。
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "external_benchmark"))

import core.engine_v3_vector as engine_mod
from _golden_cases import _run_v3, _volatile_prices
from _reference_impl import ref_rebalance_kernel
from _spec import (
    INIT_CASH,
    SPEC_VERSION,
    CaseSpec,
    build_data,
    get_case,
    load_meta,
    simulate_v3_spec,
    write_meta,
)
from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine

CAPITAL = 1_000_000.0

DEFAULT_COMPONENTS = {
    "commission_rate": 0.0003,
    "commission_min": 5.0,
    "stamp_tax_rate": 0.0005,
    "transfer_fee_rate": 0.00001,
    "slippage_pct": 0.001,
}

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


def _df(values, start: str = "2024-01-02") -> pd.DataFrame:
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    dates = pd.date_range(start, periods=arr.shape[0], freq="B").strftime("%Y-%m-%d")
    codes = [f"S{i}" for i in range(arr.shape[1])]
    return pd.DataFrame(arr, index=dates, columns=codes)


def _loader(close: pd.DataFrame, factor: pd.DataFrame, open_: pd.DataFrame | None = None):
    idx = close.index
    return DataLoaderV3.from_pandas_dataframes(
        close=close,
        open=open_,
        factor_dict={"factor": factor},
        buyable=pd.DataFrame(True, index=idx, columns=close.columns),
        sellable=pd.DataFrame(True, index=idx, columns=close.columns),
    )


def _run(close: pd.DataFrame, factor: pd.DataFrame, open_: pd.DataFrame | None = None, **overrides):
    cfg = {
        "initial_capital": CAPITAL,
        "rebalance_freq": 1,
        "top_n": len(close.columns),
        "cost_rate": 0.0,
    }
    cfg.update(overrides)
    engine = VectorBacktestEngine(cfg)
    engine.setup(_loader(close, factor, open_))
    return engine, engine.run()


# ---------------------------------------------------------------- T01 默认零变化


def test_t01_default_is_close_and_timing_next_close():
    close = _df([[10.0, 20.0]] * 3)
    factor = _df([[1.0, 2.0]] * 3)

    engine_default, results = _run(close, factor, top_n=1)
    engine_explicit, _ = _run(close, factor, top_n=1, execution_price="close")

    limitations = results["limitations"]
    assert limitations["execution_price"] == "close"
    assert limitations["execution_timing"] == "next_close"
    assert np.array_equal(engine_default.get_positions(), engine_explicit.get_positions())
    assert np.array_equal(engine_default._cash, engine_explicit._cash)


# ---------------------------------------------------------------- T02-T03 open 成交/盯市


def test_t02_open_price_used_for_target():
    close = _df([[10.0, 20.0]] * 3)
    open_ = _df([[10.0, 20.0], [8.0, 20.0], [8.0, 20.0]])
    factor = _df([[2.0, 1.0]] * 3)

    engine, _ = _run(close, factor, open_=open_, top_n=1, execution_price="open")
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == CAPITAL / 8.0
    assert positions[1, 0] != CAPITAL / 10.0


def test_t03_valuation_still_uses_close():
    close = _df([[10.0, 20.0]] * 3)
    open_ = _df([[10.0, 20.0], [8.0, 20.0], [8.0, 20.0]])
    factor = _df([[2.0, 1.0]] * 3)

    engine, _ = _run(close, factor, open_=open_, top_n=1, execution_price="open")
    positions = engine.get_positions()
    pv = engine.get_portfolio_value()
    assert positions is not None and pv is not None
    expected = engine._cash[1] + positions[1, 0] * 10.0
    assert pv[1] == pytest.approx(expected, rel=1e-12, abs=1e-9)
    assert pv[1] == pytest.approx(CAPITAL * 10.0 / 8.0, rel=1e-12, abs=1e-9)


# ---------------------------------------------------------------- T04 卖出用 open


def test_t04_sell_uses_open_price():
    close = _df([[10.0, 10.0], [10.0, 10.0], [25.0, 25.0]])
    open_ = _df([[10.0, 10.0], [10.0, 10.0], [20.0, 20.0]])
    factor = _df([[2.0, 1.0], [1.0, 2.0], [1.0, 2.0]])

    engine, _ = _run(
        close,
        factor,
        open_=open_,
        top_n=1,
        execution_price="open",
        initial_capital=1000.0,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert positions[2, 0] == 0.0
    assert positions[2, 1] == pytest.approx(50.0, rel=1e-12, abs=1e-9)
    assert engine._cash[2] == pytest.approx(1000.0, rel=1e-12, abs=1e-9)


# ---------------------------------------------------------------- T05 成本用 open


@pytest.mark.parametrize(
    "cost_model, expected_cost",
    [("flat_rate", 1.0), ("components", 6.01)],
)
def test_t05_trade_cost_uses_open(cost_model, expected_cost):
    close = _df([[10.0]] * 3)
    open_ = _df([[10.0], [8.0], [8.0]])
    factor = _df([[1.0]] * 3)

    kwargs = {"cost_model": cost_model, "initial_capital": 1000.0}
    if cost_model == "flat_rate":
        kwargs["cost_rate"] = 0.001
    engine, _ = _run(close, factor, open_=open_, top_n=1, execution_price="open", **kwargs)

    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == 125.0
    assert engine._cash[1] == pytest.approx(-expected_cost, rel=1e-12, abs=1e-9)


# ---------------------------------------------------------------- T06-T07 守卫/整手


def test_t06_cash_guard_with_open_prices():
    close = _df([[10.0, 25.0]] * 3)
    open_ = _df([[10.0, 25.0], [8.0, 25.0], [8.0, 25.0]])
    factor = _df([[1.0, 2.0]] * 3)

    engine, _ = _run(
        close,
        factor,
        open_=open_,
        top_n=2,
        cost_rate=0.001,
        cash_guard=True,
        execution_price="open",
        initial_capital=1000.0,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert np.all(engine._cash[1:] >= 0.0)
    # open=8 的目标约 62.5 股（close=10 仅 50 股），守卫缩买后仍应 > 60
    assert positions[1, 0] > 60.0


def test_t07_lot_rounding_with_open_price():
    close = _df([[10.0]] * 3)
    open_ = _df([[12.34]] * 3)
    factor = _df([[1.0]] * 3)

    engine, _ = _run(close, factor, open_=open_, top_n=1, execution_price="open", lot_rounding=True)
    positions = engine.get_positions()
    assert positions is not None
    expected = math.floor((CAPITAL / 12.34) / 100) * 100
    assert positions[1, 0] == expected
    assert positions[1, 0] % 100 == 0
    assert expected == 81_000


# ---------------------------------------------------------------- T08-T10 校验


def test_t08_missing_open_fails_fast_in_setup():
    close = _df([[10.0]] * 3)
    factor = _df([[1.0]] * 3)
    engine = VectorBacktestEngine({"execution_price": "open"})
    with pytest.raises(ValueError, match="open"):
        engine.setup(_loader(close, factor))


def test_t09_lag_zero_with_open_rejected():
    with pytest.raises(ValueError, match="signal_lag"):
        VectorBacktestEngine({"execution_price": "open", "signal_lag": 0})


@pytest.mark.parametrize("bad", [True, 1, "CLOSE", "vwap", None, []])
def test_t10_invalid_execution_price_rejected(bad):
    with pytest.raises(ValueError):
        VectorBacktestEngine({"execution_price": bad})


# ---------------------------------------------------------------- T11-T12 limitations


def test_t11_limitations_schema_1_3():
    close = _df([[10.0, 20.0]] * 3)
    factor = _df([[1.0, 2.0]] * 3)

    _, results = _run(close, factor, top_n=2, cost_rate=0.001)
    limitations = results["limitations"]

    assert set(limitations) == LIMITATION_KEYS
    assert limitations["schema_version"] == "1.5"
    assert limitations["execution_price"] == "close"
    assert limitations["execution_timing"] == "next_close"
    assert limitations["signal_timing"] == "lagged_close"
    assert limitations["cost_model"] == "flat_rate"
    assert limitations["cost_components"] == {"mode": "flat_rate", "rate": 0.001}


@pytest.mark.parametrize(
    "execution_price, signal_lag, expected",
    [
        ("close", 0, "same_close"),
        ("close", 1, "next_close"),
        ("close", 2, "lagged_close"),
        ("open", 1, "next_open"),
        ("open", 2, "lagged_open"),
    ],
)
def test_t12_execution_timing_matrix(execution_price, signal_lag, expected):
    close = _df([[10.0, 20.0]] * 5)
    open_ = _df([[10.0, 20.0]] * 5)
    factor = _df([[1.0, 2.0]] * 5)

    _, results = _run(
        close,
        factor,
        open_=open_,
        top_n=1,
        execution_price=execution_price,
        signal_lag=signal_lag,
    )
    limitations = results["limitations"]
    assert limitations["execution_price"] == execution_price
    assert limitations["execution_timing"] == expected


# ---------------------------------------------------------------- T13 纯函数


def test_t13_execution_timing_function():
    fn = engine_mod._execution_timing
    assert fn("close", 0) == "same_close"
    assert fn("close", 1) == "next_close"
    assert fn("close", 2) == "lagged_close"
    assert fn("open", 1) == "next_open"
    assert fn("open", 2) == "lagged_open"
    with pytest.raises(ValueError):
        fn("open", 0)


# ---------------------------------------------------------------- T14 P-015 1.3


def test_t14_spec_defaults_and_version(tmp_path):
    assert SPEC_VERSION == "1.3"

    for case in ("B1", "B2", "B3", "B4", "B5"):
        spec = get_case(case)
        close_df, factor_df, reb_days = build_data(spec)
        spec_res = simulate_v3_spec(close_df.values, factor_df.values, spec)

        engine = VectorBacktestEngine(
            {
                "initial_capital": INIT_CASH,
                "top_n": spec.top_n,
                "rebalance_freq": spec.reb_freq,
                "cost_rate": spec.cost_rate,
                "signal_lag": spec.signal_lag,
            }
        )
        engine.setup(
            DataLoaderV3.from_pandas_dataframes(
                close=close_df,
                open=close_df,
                factor_dict={"factor": factor_df},
                buyable=pd.DataFrame(True, index=close_df.index, columns=close_df.columns),
                sellable=pd.DataFrame(True, index=close_df.index, columns=close_df.columns),
            )
        )
        engine.run()

        assert np.allclose(engine.get_positions(), spec_res["qty"], rtol=1e-12, atol=1e-9)
        assert np.allclose(engine._cash, spec_res["cash"], rtol=1e-12, atol=1e-9)
        assert np.allclose(engine.get_portfolio_value(), spec_res["pv"], rtol=1e-12, atol=1e-9)

        write_meta(tmp_path, spec, list(close_df.columns), len(close_df), reb_days)
        loaded, _ = load_meta(tmp_path)
        assert loaded.execution_price == "close"


def test_t14_spec_open_fails_fast(tmp_path):
    close_df, factor_df, _ = build_data(get_case("B1"))
    open_spec = CaseSpec(
        case="B1", layer="L0", entry_mode="orders", cost_rate=0.0, execution_price="open"
    )
    with pytest.raises(NotImplementedError):
        simulate_v3_spec(close_df.values, factor_df.values, open_spec)

    write_meta(tmp_path, open_spec, list(close_df.columns), len(close_df), [])
    with pytest.raises(NotImplementedError):
        load_meta(tmp_path)


# ---------------------------------------------------------------- T15 引擎↔参考实现


def _manual_open_path(close, open_, factor, top_n, cost_rate, cash_guard):
    t, n = close.shape
    positions = np.zeros((t, n))
    cash = np.zeros(t)
    pv = np.zeros(t)
    cash[0] = CAPITAL
    pv[0] = CAPITAL
    for i in range(1, t):
        positions[i] = positions[i - 1]
        cash[i] = cash[i - 1]
        signal_idx = i - 1
        positions[i], cash[i] = ref_rebalance_kernel(
            positions[i].copy(),
            float(cash[i]),
            float(pv[i - 1]),
            factor[signal_idx].astype(np.float64),
            open_[i].astype(np.float64),
            np.ones(n, dtype=bool),
            np.ones(n, dtype=bool),
            top_n,
            cost_rate,
            cash_guard,
            100,
            False,
            0,
            DEFAULT_COMPONENTS["commission_rate"],
            DEFAULT_COMPONENTS["commission_min"],
            DEFAULT_COMPONENTS["stamp_tax_rate"],
            DEFAULT_COMPONENTS["transfer_fee_rate"],
            DEFAULT_COMPONENTS["slippage_pct"],
        )
        pv[i] = cash[i] + float(np.sum(positions[i] * close[i]))
    return positions, cash, pv


@pytest.mark.parametrize("cash_guard", [False, True])
def test_t15_engine_matches_reference_with_open(cash_guard):
    close = _df(
        [
            [10.0, 20.0, 5.0],
            [11.0, 19.0, 6.0],
            [13.0, 21.0, 5.0],
            [12.0, 23.0, 7.0],
        ]
    )
    open_ = _df(
        [
            [10.0, 20.0, 5.0],
            [10.0, 20.0, 5.0],
            [12.0, 22.0, 4.0],
            [11.0, 21.0, 6.0],
        ]
    )
    factor = _df([[3.0, 2.0, 1.0]] * 4)

    engine, _ = _run(
        close,
        factor,
        open_=open_,
        top_n=2,
        cost_rate=0.001,
        cash_guard=cash_guard,
        execution_price="open",
    )
    ref_pos, ref_cash, ref_pv = _manual_open_path(
        close.values,
        open_.values,
        factor.values,
        top_n=2,
        cost_rate=0.001,
        cash_guard=cash_guard,
    )

    assert np.array_equal(engine.get_positions(), ref_pos)
    assert np.allclose(engine._cash, ref_cash, rtol=1e-12, atol=1e-9)
    assert np.allclose(engine.get_portfolio_value(), ref_pv, rtol=1e-12, atol=1e-9)


# ---------------------------------------------------------------- T16 golden 默认


def test_t16_golden_g5_default_unchanged():
    golden = json.loads((Path(__file__).parent / "golden" / "G5.json").read_text(encoding="utf-8"))
    close, open_ = _volatile_prices(20, 3)
    run = _run_v3(n_dates=20, n_codes=3, close=close, open_=open_, cost_rate=0.001)
    assert run["metrics"]["final_value"] == pytest.approx(
        golden["metrics"]["final_value"], rel=1e-9
    )
