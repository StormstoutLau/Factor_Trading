"""A-01b2 V3 账务与成本边界回归（T-A01b2-01..16）。

覆盖：现金守卫（只缩买入）、100 股整手、成本成分（佣金下限/印花税单边/过户费/滑点）、
limitations schema 1.4（16 键）、P-015 规格 1.3、内核↔参考实现 18 参数一致。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "external_benchmark"))

from _golden_cases import _run_v3, _volatile_prices
from _reference_impl import ref_rebalance_kernel
from _spec import INIT_CASH, SPEC_VERSION, CaseSpec, build_data, get_case, simulate_v3_spec
from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine, _rebalance_kernel, _trade_cost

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


def _frames(n_dates: int, n_stocks: int, base: float = 10.0):
    codes = [f"S{i}" for i in range(n_stocks)]
    dates = pd.date_range("2024-01-02", periods=n_dates, freq="B").strftime("%Y-%m-%d")
    close = pd.DataFrame(np.full((n_dates, n_stocks), base), index=dates, columns=codes)
    factor = pd.DataFrame(
        np.tile(np.arange(1.0, n_stocks + 1), (n_dates, 1)), index=dates, columns=codes
    )
    return close, factor


def _make_loader(close: pd.DataFrame, factor: pd.DataFrame) -> DataLoaderV3:
    return DataLoaderV3.from_pandas_dataframes(
        close=close,
        factor_dict={"factor": factor},
        buyable=pd.DataFrame(True, index=close.index, columns=close.columns),
        sellable=pd.DataFrame(True, index=close.index, columns=close.columns),
    )


def _run(close: pd.DataFrame, factor: pd.DataFrame, **overrides):
    cfg = {
        "initial_capital": 1_000_000.0,
        "rebalance_freq": 1,
        "top_n": len(close.columns),
        "cost_rate": 0.0,
    }
    cfg.update(overrides)
    engine = VectorBacktestEngine(cfg)
    engine.setup(_make_loader(close, factor))
    return engine, engine.run()


# ---------------------------------------------------------------- T01-T05 守卫/整手


def test_t01_cash_guard_prevents_negative_cash_first_rebalance():
    close = pd.DataFrame(np.tile([10.0, 25.0], (3, 1)))
    factor = pd.DataFrame(np.tile([1.0, 2.0], (3, 1)))

    engine_off, _ = _run(close, factor, top_n=2, cost_rate=0.001)
    engine_on, _ = _run(close, factor, top_n=2, cost_rate=0.001, cash_guard=True)

    assert engine_off._cash[1] < 0.0
    assert np.all(engine_on._cash[1:] >= 0.0)


def test_t02_cash_guard_scales_buys_not_sells():
    # 3 股两日：日 1 选 A，日 2 选 B；A 被整仓卖出（卖出不缩），B 买入被缩
    factor = pd.DataFrame([[3.0, 2.0, 1.0], [1.0, 3.0, 2.0], [1.0, 3.0, 2.0]])
    close = pd.DataFrame(np.full((3, 3), 10.0))

    engine_off, _ = _run(close, factor, top_n=1, cost_rate=0.001)
    engine_on, _ = _run(close, factor, top_n=1, cost_rate=0.001, cash_guard=True)

    pos_off = engine_off.get_positions()
    pos_on = engine_on.get_positions()
    assert pos_off is not None and pos_on is not None

    # 卖出不缩：两路径均把 A 整仓清空
    assert pos_off[1, 0] > 0.0 and pos_on[1, 0] > 0.0
    assert pos_off[2, 0] == 0.0
    assert pos_on[2, 0] == 0.0

    # 买入被缩：日 1 的 A 与日 2 的 B 均小于无守卫
    assert pos_on[1, 0] < pos_off[1, 0]
    assert pos_on[2, 1] < pos_off[2, 1]


def test_t03_cash_guard_price_drop_repurchase():
    close = pd.DataFrame([[10.0, 25.0], [10.0, 25.0], [9.0, 22.5], [9.0, 22.5]])
    factor = pd.DataFrame(np.tile([1.0, 2.0], (4, 1)))

    engine_off, _ = _run(close, factor, top_n=2, cost_rate=0.001)
    engine_on, _ = _run(close, factor, top_n=2, cost_rate=0.001, cash_guard=True)

    assert engine_off._cash[2] < 0.0
    assert np.all(engine_on._cash[1:] >= 0.0)


def test_t04_lot_rounding_floors_long_target():
    close = pd.DataFrame(np.full((3, 1), 12.34))
    factor = pd.DataFrame(np.ones((3, 1)))

    engine, _ = _run(close, factor, top_n=1, lot_rounding=True)
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] == 81_000.0
    assert positions[1, 0] % 100 == 0


def test_t05_lot_rounding_off_by_default():
    close = pd.DataFrame(np.full((3, 1), 12.34))
    factor = pd.DataFrame(np.ones((3, 1)))

    engine, results = _run(close, factor, top_n=1)
    positions = engine.get_positions()
    assert positions is not None
    assert positions[1, 0] != 81_000.0
    assert positions[1, 0] % 100 != 0
    assert engine._lot_rounding is False
    assert results["limitations"]["lot_rounding"] is False


# ---------------------------------------------------------------- T06/T15 配置校验


@pytest.mark.parametrize("bad", [0, -1, True, 1.5])
def test_t06_lot_size_validation(bad):
    with pytest.raises(ValueError):
        VectorBacktestEngine({"lot_size": bad})


def test_t06_lot_size_numpy_int_accepted():
    engine = VectorBacktestEngine({"lot_size": np.int64(100)})
    assert engine._lot_size == 100
    assert type(engine._lot_size) is int


@pytest.mark.parametrize(
    "cfg",
    [
        {"cash_guard": 1},
        {"lot_rounding": 1},
        {"cost_model": "flat"},
        {"cost_components": {"foo": 1}},
        {"cost_components": {"commission_rate": -0.1}},
        {"cost_components": {"commission_rate": float("nan")}},
        {"cost_components": []},
        {"cost_components": 0},
        {"cost_components": {"commission_rate": True}},
    ],
)
def test_t15_invalid_cost_config_rejected(cfg):
    with pytest.raises(ValueError):
        VectorBacktestEngine(cfg)


# ---------------------------------------------------------------- T07-T09 成本成分


def _components_cost(trade_positions: np.ndarray, prices: np.ndarray) -> float:
    return float(
        _trade_cost(
            trade_positions,
            prices,
            1,
            0.001,
            DEFAULT_COMPONENTS["commission_rate"],
            DEFAULT_COMPONENTS["commission_min"],
            DEFAULT_COMPONENTS["stamp_tax_rate"],
            DEFAULT_COMPONENTS["transfer_fee_rate"],
            DEFAULT_COMPONENTS["slippage_pct"],
        )
    )


def test_t07_components_commission_min():
    # 金额 100 × 10 = 1,000 → 佣金 max(0.3, 5) = 5
    cost = _components_cost(np.array([100.0]), np.array([10.0]))
    assert cost == pytest.approx(5.0 + 1_000.0 * 0.00001 + 1_000.0 * 0.001)


def test_t08_components_stamp_tax_sell_only():
    buy = _components_cost(np.array([100.0]), np.array([10.0]))
    sell = _components_cost(np.array([-100.0]), np.array([10.0]))
    assert sell - buy == pytest.approx(1_000.0 * 0.0005)


def test_t09_components_transfer_and_slippage():
    amount = 100_000.0
    cost = _components_cost(np.array([10_000.0]), np.array([10.0]))
    expected = max(amount * 0.0003, 5.0) + amount * 0.00001 + amount * 0.001
    assert cost == pytest.approx(expected)


def test_t09b_transfer_and_slippage_are_bilateral():
    """F-2 处置：两费率同侧同线性、互换不可观测；改测「双边性」——
    非默认费率下买入/卖出成本差仍只等于印花税，证明二者在卖出侧同样计费。"""
    amount = 100_000.0
    prices = np.array([10.0])
    kwargs = (
        1,
        0.001,
        DEFAULT_COMPONENTS["commission_rate"],
        DEFAULT_COMPONENTS["commission_min"],
        DEFAULT_COMPONENTS["stamp_tax_rate"],
        0.001,  # transfer_fee_rate 放大
        0.00001,  # slippage_pct 缩小
    )
    buy = float(_trade_cost(np.array([10_000.0]), prices, *kwargs))
    sell = float(_trade_cost(np.array([-10_000.0]), prices, *kwargs))
    assert sell - buy == pytest.approx(amount * DEFAULT_COMPONENTS["stamp_tax_rate"])
    # 双边项合计（佣金 30 + 过户 100 + 滑点 1），卖出仅多印花税 50
    assert buy == pytest.approx(30.0 + 100.0 + 1.0)


# ---------------------------------------------------------------- T10 flat 逐位 + golden


def test_t10_flat_rate_bitwise_unchanged():
    delta = np.array([-33.3, 0.0, 12.345])
    prices = np.array([10.1, 7.7, 33.33])
    rate = 0.001

    expected = 0.0
    for i in range(len(delta)):
        amount = abs(delta[i]) * prices[i]
        if amount == 0.0:
            continue
        expected += amount * rate

    actual = _trade_cost(
        delta,
        prices,
        0,
        rate,
        DEFAULT_COMPONENTS["commission_rate"],
        DEFAULT_COMPONENTS["commission_min"],
        DEFAULT_COMPONENTS["stamp_tax_rate"],
        DEFAULT_COMPONENTS["transfer_fee_rate"],
        DEFAULT_COMPONENTS["slippage_pct"],
    )
    assert actual == expected


def test_t10_golden_g5_final_value_unchanged():
    golden = json.loads((Path(__file__).parent / "golden" / "G5.json").read_text(encoding="utf-8"))
    close, open_ = _volatile_prices(20, 3)
    run = _run_v3(n_dates=20, n_codes=3, close=close, open_=open_, cost_rate=0.001)
    assert run["metrics"]["final_value"] == pytest.approx(
        golden["metrics"]["final_value"], rel=1e-9
    )


# ---------------------------------------------------------------- T11-T12 limitations


def test_t11_limitations_schema_1_3():
    close, factor = _frames(3, 2)
    _, results = _run(close, factor, top_n=2, cost_rate=0.001)
    limitations = results["limitations"]

    assert set(limitations) == LIMITATION_KEYS
    assert limitations["schema_version"] == "1.5"
    assert limitations["cost_model"] == "flat_rate"
    assert limitations["cost_components"] == {"mode": "flat_rate", "rate": 0.001}
    assert limitations["lot_size"] == 100
    assert limitations["lot_rounding"] is False
    assert limitations["cash_guard"] is False
    assert limitations["signal_timing"] == "lagged_close"


def test_t12_limitations_reflect_runtime_config():
    close, factor = _frames(3, 2)
    _, results = _run(
        close,
        factor,
        top_n=2,
        cost_rate=0.001,
        cash_guard=True,
        lot_rounding=True,
        lot_size=50,
        cost_model="components",
    )
    limitations = results["limitations"]

    assert limitations["cash_guard"] is True
    assert limitations["lot_rounding"] is True
    assert limitations["lot_size"] == 50
    assert limitations["cost_model"] == "components"
    assert limitations["cost_components"]["mode"] == "components"
    for key, value in DEFAULT_COMPONENTS.items():
        assert limitations["cost_components"][key] == value


# ---------------------------------------------------------------- T13 守卫 + 整手


def test_t13_cash_guard_with_lot_rounding():
    close = pd.DataFrame(np.tile([10.0, 25.0], (3, 1)))
    factor = pd.DataFrame(np.tile([1.0, 2.0], (3, 1)))

    engine, _ = _run(
        close,
        factor,
        top_n=2,
        cost_rate=0.001,
        cash_guard=True,
        lot_rounding=True,
    )
    positions = engine.get_positions()
    assert positions is not None
    assert np.all(engine._cash[1:] >= 0.0)
    for day in range(1, 3):
        for stock in range(2):
            assert positions[day, stock] % 100 == 0


# ---------------------------------------------------------------- T14 P-015 1.2


def test_t14_spec_defaults_and_version():
    assert SPEC_VERSION == "1.3"

    for case in ("B1", "B2", "B3", "B4", "B5"):
        spec = get_case(case)
        close_df, factor_df, _ = build_data(spec)
        spec_res = simulate_v3_spec(close_df.values, factor_df.values, spec)

        loader = DataLoaderV3.from_pandas_dataframes(
            close=close_df,
            open=close_df,
            high=close_df,
            low=close_df,
            factor_dict={"factor": factor_df},
            buyable=pd.DataFrame(True, index=close_df.index, columns=close_df.columns),
            sellable=pd.DataFrame(True, index=close_df.index, columns=close_df.columns),
        )
        engine = VectorBacktestEngine(
            {
                "initial_capital": INIT_CASH,
                "top_n": spec.top_n,
                "rebalance_freq": spec.reb_freq,
                "cost_rate": spec.cost_rate,
                "signal_lag": spec.signal_lag,
            }
        )
        engine.setup(loader)
        engine.run()

        assert np.allclose(engine.get_positions(), spec_res["qty"], rtol=1e-12, atol=1e-9)
        assert np.allclose(engine._cash, spec_res["cash"], rtol=1e-12, atol=1e-9)
        assert np.allclose(engine.get_portfolio_value(), spec_res["pv"], rtol=1e-12, atol=1e-9)


@pytest.mark.parametrize(
    "override",
    [
        {"cash_guard": True},
        {"lot_rounding": True},
        {"cost_model": "components"},
    ],
)
def test_t14_simulate_fail_fast_on_new_semantics(override):
    close_df, factor_df, _ = build_data(get_case("B1"))
    with pytest.raises(NotImplementedError):
        simulate_v3_spec(
            close_df.values,
            factor_df.values,
            CaseSpec(case="B1", layer="L0", entry_mode="orders", cost_rate=0.0, **override),
        )


# ---------------------------------------------------------------- T16 内核↔参考实现

_T16_CASES = [
    {},
    {"cash_guard": True},
    {"lot_rounding": True, "lot_size": 100},
    {"cost_model": "components"},
    {"cash_guard": True, "lot_rounding": True},
]


def _kernel_args(cfg: dict):
    cash_guard = bool(cfg.get("cash_guard", False))
    lot_rounding = bool(cfg.get("lot_rounding", False))
    lot_size = int(cfg.get("lot_size", 100))
    code = 1 if cfg.get("cost_model") == "components" else 0
    return [
        np.array([100.0, 0.0, 200.0]),
        50_000.0,
        100_000.0,
        np.array([3.0, 2.0, 1.0]),
        np.array([10.0, 25.0, 7.0]),
        np.ones(3, dtype=bool),
        np.ones(3, dtype=bool),
        2,
        0.001,
        cash_guard,
        lot_size,
        lot_rounding,
        code,
        DEFAULT_COMPONENTS["commission_rate"],
        DEFAULT_COMPONENTS["commission_min"],
        DEFAULT_COMPONENTS["stamp_tax_rate"],
        DEFAULT_COMPONENTS["transfer_fee_rate"],
        DEFAULT_COMPONENTS["slippage_pct"],
    ]


def _copy_args(args: list):
    return [a.copy() if isinstance(a, np.ndarray) else a for a in args]


@pytest.mark.parametrize("cfg", _T16_CASES)
def test_t16_kernel_matches_reference_with_new_params(cfg):
    kernel_positions, kernel_cash = _rebalance_kernel(*_copy_args(_kernel_args(cfg)))
    ref_positions, ref_cash = ref_rebalance_kernel(*_copy_args(_kernel_args(cfg)))

    assert np.array_equal(kernel_positions, ref_positions)
    assert np.isclose(kernel_cash, ref_cash, rtol=1e-12, atol=1e-9)
