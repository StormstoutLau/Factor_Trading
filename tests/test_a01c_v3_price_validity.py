"""A-01c V3 执行价格有效性与价格矩阵契约回归（T-A01c-01..17）。

覆盖：无效执行价（NaN/±inf/≤0）逐标的不可交易、卖侧保留、权重稀释、
cash_guard/lot/components 交互、DataLoader/load/setup 形状契约、
limitations schema 1.4、内核↔参考实现差分、golden 零漂移。
"""

from __future__ import annotations

import importlib
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "external_benchmark"))

from _golden_cases import _run_v3, _volatile_prices
from _reference_impl import ref_rebalance_kernel
from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine, _rebalance_kernel

CAPITAL = 1000.0
PRICE = 10.0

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

PRICE_GUARD_KEYS = {
    "validity_rule",
    "invalid_policy",
    "shape_validation",
    "close_value_policy",
}


def _df(values, start: str = "2024-01-02") -> pd.DataFrame:
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    dates = pd.date_range(start, periods=arr.shape[0], freq="B").strftime("%Y-%m-%d")
    codes = [f"S{i}" for i in range(arr.shape[1])]
    return pd.DataFrame(arr, index=dates, columns=codes)


def _mask(dates, codes, false_cols=()) -> pd.DataFrame:
    frame = pd.DataFrame(True, index=dates, columns=codes)
    for col in false_cols:
        frame[col] = False
    return frame


def _loader(close, factor, open_=None, buyable=None, sellable=None):
    idx, codes = close.index, close.columns
    return DataLoaderV3.from_pandas_dataframes(
        close=close,
        open=open_,
        factor_dict={"factor": factor},
        buyable=buyable if buyable is not None else _mask(idx, codes),
        sellable=sellable if sellable is not None else _mask(idx, codes),
    )


def _run(close, factor, open_, **overrides):
    cfg = {
        "initial_capital": CAPITAL,
        "rebalance_freq": 1,
        "top_n": len(close.columns),
        "cost_rate": 0.0,
        "execution_price": "open",
        "signal_lag": 1,
    }
    cfg.update(overrides)
    engine = VectorBacktestEngine(cfg)
    engine.setup(_loader(close, factor, open_))
    return engine, engine.run()


def _finite_result(engine, results) -> None:
    positions = engine.get_positions()
    assert positions is not None
    assert np.all(np.isfinite(positions))
    assert np.all(np.isfinite(engine._cash))
    assert np.all(np.isfinite(engine.get_portfolio_value()))
    assert np.isfinite(results["final_value"])


# ---------------------------------------------------------------- T01-T03 买入侧


def _invalid_buy_case(bad_price):
    close = _df([[PRICE, PRICE]] * 3)
    open_ = _df([[PRICE, PRICE], [bad_price, PRICE], [PRICE, PRICE]])
    factor = _df([[1.0, 2.0]] * 3)
    engine, results = _run(close, factor, open_, top_n=2)
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == 0.0
    assert positions[1, 1] == (CAPITAL / 2.0) / PRICE
    assert engine._cash[1] == CAPITAL / 2.0
    # 稀释恒等式：有效标的投入 = capital × k_valid / n_selected
    assert positions[1, 1] * PRICE == CAPITAL * 1.0 / 2.0
    _finite_result(engine, results)


def test_t01_nan_buy_is_not_traded_and_weight_is_diluted():
    _invalid_buy_case(np.nan)


@pytest.mark.parametrize("bad_price", [0.0, -5.0, -np.inf])
def test_t02_zero_negative_and_neg_inf_buy(bad_price):
    _invalid_buy_case(bad_price)


def test_t03_pos_inf_buy():
    _invalid_buy_case(np.inf)


# ---------------------------------------------------------------- T04-T05 卖侧保留


def test_t04_invalid_open_blocks_sell_and_keeps_position():
    close = _df([[PRICE, PRICE]] * 3)
    open_ = _df([[PRICE, PRICE], [PRICE, PRICE], [np.nan, PRICE]])
    factor = _df([[2.0, 1.0], [0.0, 2.0], [0.0, 2.0]])
    engine, results = _run(close, factor, open_, top_n=1, cash_guard=True)
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == CAPITAL / PRICE
    assert positions[2, 0] == CAPITAL / PRICE
    assert positions[2, 1] == 0.0
    assert engine._cash[2] >= 0.0
    _finite_result(engine, results)


def test_t05_unsellable_and_invalid_open_keeps_position():
    close = _df([[PRICE, PRICE]] * 3)
    open_ = _df([[PRICE, PRICE], [PRICE, PRICE], [np.nan, PRICE]])
    factor = _df([[2.0, 1.0], [0.0, 2.0], [0.0, 2.0]])
    sellable = _mask(close.index, close.columns, false_cols=("S0",))
    cfg = {
        "initial_capital": CAPITAL,
        "rebalance_freq": 1,
        "top_n": 1,
        "cost_rate": 0.0,
        "execution_price": "open",
        "signal_lag": 1,
        "cash_guard": True,
    }
    engine = VectorBacktestEngine(cfg)
    engine.setup(_loader(close, factor, open_, sellable=sellable))
    results = engine.run()
    positions = engine.get_positions()
    assert positions is not None
    assert positions[2, 0] == CAPITAL / PRICE
    _finite_result(engine, results)


# ---------------------------------------------------------------- T06 组合语义


@pytest.mark.parametrize("mode", ["guard", "lot", "components"])
def test_t06_invalid_price_with_accounting_modes(mode):
    close = _df([[PRICE, PRICE]] * 3)
    if mode == "guard":
        open_ = _df([[PRICE, PRICE], [PRICE, PRICE], [np.nan, PRICE]])
        factor = _df([[2.0, 1.0], [0.0, 2.0], [0.0, 2.0]])
        engine, results = _run(close, factor, open_, top_n=1, cash_guard=True)
        assert engine.get_positions()[2, 0] == CAPITAL / PRICE
        assert engine._cash[2] >= 0.0
    elif mode == "lot":
        open_ = _df([[PRICE, PRICE], [np.nan, PRICE], [PRICE, PRICE]])
        factor = _df([[1.0, 2.0]] * 3)
        engine, results = _run(close, factor, open_, top_n=2, lot_rounding=True, lot_size=10)
        assert engine.get_positions()[1, 1] == 50.0
        assert engine._cash[1] == CAPITAL / 2.0
    else:
        open_ = _df([[PRICE, PRICE], [np.nan, PRICE], [PRICE, PRICE]])
        factor = _df([[1.0, 2.0]] * 3)
        engine, results = _run(close, factor, open_, top_n=2, cost_model="components")
        assert engine.get_positions()[1, 1] == 50.0
        assert engine._cash[1] == pytest.approx(494.495)
    _finite_result(engine, results)


# ---------------------------------------------------------------- T07-T09 构造契约


def test_t07_open_shape_mismatch_rejected():
    close = _df([[PRICE, PRICE]] * 3)
    bad_open = _df([[PRICE]] * 3)
    with pytest.raises(ValueError):
        DataLoaderV3.from_pandas_dataframes(close=close, open=bad_open)


@pytest.mark.parametrize("kind", ["index", "columns"])
def test_t08_index_or_columns_mismatch_rejected(kind):
    close = _df([[PRICE, PRICE]] * 3)
    if kind == "index":
        open_ = _df([[PRICE, PRICE]] * 3, start="2024-02-01")
    else:
        open_ = _df([[PRICE, PRICE]] * 3).rename(columns={"S0": "X0"})
    with pytest.raises(ValueError):
        DataLoaderV3.from_pandas_dataframes(close=close, open=open_)


def test_t09_factor_mask_and_dtype_contract():
    close = _df([[PRICE, PRICE]] * 3)
    bad_factor = _df([[1.0]] * 3)
    with pytest.raises(ValueError):
        DataLoaderV3.from_pandas_dataframes(close=close, factor_dict={"factor": bad_factor})
    bad_mask = pd.DataFrame(True, index=close.index, columns=["S0"])
    with pytest.raises(ValueError):
        DataLoaderV3.from_pandas_dataframes(close=close, buyable=bad_mask)
    with pytest.raises(ValueError):
        DataLoaderV3.from_pandas_dataframes(close=close.astype(object))


# ---------------------------------------------------------------- T10 setup 复核


def test_t10_manual_loader_shape_mismatch_rejected():
    loader = DataLoaderV3()
    loader.price_data = {
        "close": np.ones((3, 2), dtype=np.float64),
        "open": np.ones((2, 2), dtype=np.float64),
    }
    loader.n_dates, loader.n_stocks = 3, 2
    engine = VectorBacktestEngine({"execution_price": "open"})
    with pytest.raises(ValueError):
        engine.setup(loader)


# ---------------------------------------------------------------- T11 声明


def test_t11_limitations_schema_1_4():
    close = _df([[PRICE, PRICE]] * 3)
    open_ = _df([[PRICE, PRICE]] * 3)
    factor = _df([[1.0, 2.0]] * 3)
    _, results = _run(close, factor, open_)
    limitations = results["limitations"]
    assert set(limitations) == LIMITATION_KEYS
    assert limitations["schema_version"] == "1.5"
    guard = limitations["price_guard"]
    assert set(guard) == PRICE_GUARD_KEYS
    assert guard == {
        "validity_rule": "finite_positive",
        "invalid_policy": "untradable_per_stock",
        "shape_validation": "strict",
        "close_value_policy": "caller_responsible",
    }


# ---------------------------------------------------------------- T12 golden 零漂移


def test_t12_golden_g5_default_unchanged():
    golden = json.loads((Path(__file__).parent / "golden" / "G5.json").read_text(encoding="utf-8"))
    close, open_ = _volatile_prices(20, 3)
    run = _run_v3(n_dates=20, n_codes=3, close=close, open_=open_, cost_rate=0.001)
    assert run["metrics"]["final_value"] == pytest.approx(
        golden["metrics"]["final_value"], rel=1e-9
    )


# ---------------------------------------------------------------- T13 内核↔参考实现


def test_t13_kernel_and_reference_agree_on_invalid_price():
    positions = np.array([100.0, 0.0])
    signal = np.array([2.0, 1.0])
    prices = np.array([np.nan, PRICE])
    buyable = np.ones(2, dtype=np.bool_)
    sellable = np.ones(2, dtype=np.bool_)
    args = (
        positions,
        0.0,
        1000.0,
        signal,
        prices,
        buyable,
        sellable,
        2,
        0.01,
        False,
        100,
        False,
        0,
        0.0003,
        5.0,
        0.0005,
        0.00001,
        0.001,
    )
    k_pos, k_cash = _rebalance_kernel(*args)
    r_pos, r_cash = ref_rebalance_kernel(*args)
    assert np.array_equal(k_pos, r_pos)
    assert k_cash == pytest.approx(r_cash, rel=1e-12, abs=1e-9)
    assert np.all(np.isfinite(k_pos))
    assert np.isfinite(k_cash)
    assert k_pos[0] == 100.0
    assert k_pos[1] == 50.0


# ---------------------------------------------------------------- T14 被选中且持仓


def test_t14_selected_invalid_holding_kept_without_add():
    close = _df([[PRICE, PRICE]] * 3)
    open_ = _df([[PRICE, PRICE], [PRICE, PRICE], [np.nan, PRICE]])
    factor = _df([[2.0, 1.0], [2.0, 0.0], [2.0, 0.0]])
    engine, results = _run(close, factor, open_, top_n=1)
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == CAPITAL / PRICE
    assert positions[2, 0] == CAPITAL / PRICE
    assert engine._cash[2] == 0.0
    _finite_result(engine, results)


# ---------------------------------------------------------------- T15 open 有效回归


def test_t15_valid_open_semantics_unchanged():
    close = _df([[PRICE, PRICE]] * 3)
    open_ = _df([[PRICE, PRICE], [8.0, PRICE], [8.0, PRICE]])
    factor = _df([[2.0, 1.0]] * 3)
    engine, results = _run(close, factor, open_, top_n=1)
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == CAPITAL / 8.0
    assert positions[1, 1] == 0.0
    _finite_result(engine, results)


# ---------------------------------------------------------------- T16 既有文件同步


def test_t16_existing_test_modules_schema_synced():
    modules = [
        "test_a01a_v3_direction_semantics",
        "test_a01b_v3_execution_semantics",
        "test_a01b2_v3_cash_lot_cost",
        "test_a01b3_v3_execution_price",
    ]
    for name in modules:
        module = importlib.import_module(name)
        assert len(module.LIMITATION_KEYS) == 17, name
        assert "price_guard" in module.LIMITATION_KEYS, name


# ---------------------------------------------------------------- T17 load 反例


def test_t17_load_rejects_malformed_arrays(tmp_path):
    close = _df([[PRICE, PRICE]] * 3)
    factor = _df([[1.0, 2.0]] * 3)
    open_ = _df([[PRICE, PRICE]] * 3)
    loader = _loader(close, factor, open_)
    path = tmp_path / "loader.pkl"
    loader.save(path)

    payload = pickle.loads(path.read_bytes())
    payload["price_data"]["open"] = np.ones((2, 2), dtype=np.float64)
    bad_shape = tmp_path / "bad_shape.pkl"
    bad_shape.write_bytes(pickle.dumps(payload))
    with pytest.raises(ValueError):
        DataLoaderV3.load(bad_shape)

    payload = pickle.loads(path.read_bytes())
    payload["price_data"].pop("close")
    missing_close = tmp_path / "missing_close.pkl"
    missing_close.write_bytes(pickle.dumps(payload))
    with pytest.raises(ValueError):
        DataLoaderV3.load(missing_close)
