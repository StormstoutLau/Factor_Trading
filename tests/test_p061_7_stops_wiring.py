"""U-P061-7 止损接入回测主链（31 例）。

覆盖：配置面 / 状态机 / 订单与双簿 / trace 闭集 / 默认零行为 / 范围守卫。
所有价格夹具为闭式构造，禁录制。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from _synth_fixture import write_factor, write_price_fixture

DATES = pd.bdate_range("2024-01-02", periods=6)
CODE = "000001"


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------


def _write(root: Path, *, close=None, open_=None, high=None, low=None) -> None:
    close = np.full((len(DATES), 1), 10.0) if close is None else close
    write_price_fixture(
        root,
        DATES,
        [CODE],
        close,
        open_prices=open_,
        high_prices=high,
        low_prices=low,
    )
    write_factor(root, "factor_value", np.ones((len(DATES), 1)), DATES, [CODE])


def _make_config(
    root: Path,
    *,
    stops=None,
    frequency: str = "daily",
    audit_trace_dir: Path | None = None,
    write_manifest: bool = False,
    enable_pending_orders: bool = False,
    futures_symbols=None,
    allow_negative: bool = False,
):
    from core.config import (
        BacktestConfig,
        CostConfig,
        FactorConfig,
        OptimizerConfig,
        RebalanceConfig,
        UniverseConfig,
    )

    return BacktestConfig(
        data_dir=root,
        output_dir=root / "out",
        factor_files=["factor_value.pkl"],
        cost=CostConfig(
            commission_rate=0.0, commission_min=0.0, stamp_tax_rate=0.0, slippage_pct=0.0
        ),
        factor=FactorConfig(
            winsorize_method="none",
            standardize_method="none",
            fill_method="none",
            neutralize=False,
        ),
        optimizer=OptimizerConfig(
            method="equal_weight",
            target_count=1,
            max_weight=1.0,
            round_lot=True,
            select_top=True,
        ),
        rebalance=RebalanceConfig(method="fixed", frequency=frequency, n_days=999),
        universe=UniverseConfig(
            exclude_na_factors=False,
            exclude_suspended=False,
            exclude_st=False,
            exclude_limit_up=True,
            exclude_limit_down=True,
        ),
        initial_capital=100_000.0,
        enable_pending_orders=enable_pending_orders,
        write_manifest=write_manifest,
        day_error_mode="raise",
        audit_trace_dir=audit_trace_dir,
        stops=stops,
        futures_symbols=futures_symbols or [],
        allow_negative_stock_positions=allow_negative,
    )


def _engine(root: Path, **kwargs):
    from core.engine_v2 import BacktestEngineV2

    engine = BacktestEngineV2(_make_config(root, **kwargs))
    engine.setup()
    return engine


def _run_days(engine, n: int) -> None:
    """从上次停下的位置连续推进 n 个交易日（同一引擎可多次调用）。"""
    dates = engine.dm.trade_dates
    start = int(getattr(engine, "_u7_cursor", 0))
    end = min(start + n, len(dates))
    for index in range(start, end):
        engine._process_trading_day(dates[index], index)
    engine._u7_cursor = end


def _next_day_orders(engine):
    return getattr(engine, "_next_day_orders", [])


def _trades(engine):
    return engine.executor.trade_log.get_trades()


def _stop_loss(**overrides):
    from core.stops import StopConfig

    payload = {"stop_loss_pct": 0.10}
    payload.update(overrides)
    return StopConfig(**payload)


# ---------------------------------------------------------------------------
# A 配置（6）
# ---------------------------------------------------------------------------


def test_a1_default_stops_none():
    from core.config import BacktestConfig

    assert BacktestConfig().stops is None


def test_a2_create_from_dict_builds_stop_config():
    from core.config import BacktestConfig
    from core.stops import StopConfig

    cfg = BacktestConfig.create_from_dict({"stops": {"stop_loss_pct": 0.1, "time_stop_days": 5}})
    assert isinstance(cfg.stops, StopConfig)
    assert cfg.stops.stop_loss_pct == pytest.approx(0.1)
    assert cfg.stops.time_stop_days == 5


def test_a3_create_from_dict_rejects_invalid_threshold():
    from core.config import BacktestConfig

    with pytest.raises(ValueError):
        BacktestConfig.create_from_dict({"stops": {"stop_loss_pct": 0.0}})


def test_a4_cli_flags_build_stop_config(monkeypatch):
    import argparse

    import cli

    args = argparse.Namespace(
        stop_loss=0.1,
        trailing_stop=None,
        take_profit=None,
        time_stop_days=20,
        trailing_activate=None,
    )
    stops = cli._build_stops(args)
    assert stops is not None
    assert stops.stop_loss_pct == pytest.approx(0.1)
    assert stops.time_stop_days == 20
    empty = argparse.Namespace(
        stop_loss=None,
        trailing_stop=None,
        take_profit=None,
        time_stop_days=None,
        trailing_activate=None,
    )
    assert cli._build_stops(empty) is None


def test_a5_manifest_serializes_stops(tmp_path):
    import json

    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    engine = _engine(root, stops=_stop_loss(), write_manifest=True)
    engine.run()
    manifest = json.loads((root / "out" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["config"]["stops"]["stop_loss_pct"] == pytest.approx(0.10)


def test_a6_v3_rejects_stops():
    from core.engine_v3_vector import VectorBacktestEngine

    with pytest.raises(ValueError, match="stops"):
        VectorBacktestEngine({"stops": {"stop_loss_pct": 0.1}})


# ---------------------------------------------------------------------------
# B 状态机（8）
# ---------------------------------------------------------------------------


def test_b1_entry_state_uses_avg_cost(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    engine = _engine(root, stops=_stop_loss())
    _run_days(engine, 2)  # day0 下单 → day1 开盘成交 → day1 收盘建状态
    state = engine._stop_states[CODE]
    assert state.entry_price == pytest.approx(10.0)
    assert state.peak_price >= state.entry_price
    assert state.bar_count == 1
    assert state.entry_date == DATES[1].strftime("%Y-%m-%d")


def test_b2_stop_loss_intraday(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss())
    _run_days(engine, 3)
    assert engine._stop_exit_reason[CODE] == "stop_loss"
    assert len(_next_day_orders(engine)) == 1


def test_b3_stop_loss_gap_open(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    open_ = np.full((len(DATES), 1), 10.0)
    open_[2, 0] = 8.5
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.5
    _write(root, open_=open_, low=low)
    engine = _engine(root, stops=_stop_loss())
    _run_days(engine, 3)
    assert engine._stop_exit_reason[CODE] == "stop_loss"


def test_b4_take_profit(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    high = np.full((len(DATES), 1), 10.0)
    high[2, 0] = 12.5
    _write(root, high=high)
    engine = _engine(root, stops=_loss_or_profit(take_profit_pct=0.20))
    _run_days(engine, 3)
    assert engine._stop_exit_reason[CODE] == "take_profit"


def _loss_or_profit(**kwargs):
    from core.stops import StopConfig

    return StopConfig(**kwargs)


def test_b5_trailing_stop(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    high = np.full((len(DATES), 1), 10.0)
    high[2, 0] = 12.0
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 11.5  # 峰值日不触发（回撤线 11.04）
    low[3, 0] = 10.9
    _write(root, high=high, low=low)
    engine = _engine(root, stops=_loss_or_profit(trailing_stop_pct=0.08))
    _run_days(engine, 4)
    assert engine._stop_exit_reason[CODE] == "trailing_stop"


def test_b6_time_stop(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    engine = _engine(root, stops=_loss_or_profit(time_stop_days=2))
    _run_days(engine, 3)
    assert engine._stop_exit_reason[CODE] == "time_stop"


def test_b7_priority_stop_loss_over_take_profit(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    high = np.full((len(DATES), 1), 10.0)
    high[2, 0] = 12.5
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, high=high, low=low)
    engine = _engine(root, stops=_loss_or_profit(stop_loss_pct=0.10, take_profit_pct=0.20))
    _run_days(engine, 3)
    assert engine._stop_exit_reason[CODE] == "stop_loss"


def test_b8_entry_day_immunity(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[1, 0] = 8.0  # 建仓日（day1）盘中跌破
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss())
    _run_days(engine, 2)
    assert CODE not in engine._stop_exit_reason


# ---------------------------------------------------------------------------
# C 订单（8）
# ---------------------------------------------------------------------------


def test_c1_rebalance_day_zeroes_weight(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="daily")
    _run_days(engine, 3)  # day2 触发；day3 的再平衡尚未运行
    assert engine._last_targets[CODE].weight == pytest.approx(0.0)
    orders = _next_day_orders(engine)
    assert len(orders) == 1
    assert orders[0]["order"].side.name == "SELL"
    assert orders[0]["order"].create_date == DATES[2]


def test_c2_non_rebalance_day_only_sells_triggered(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="N_days")  # n_days=999 → 仅 day0
    _run_days(engine, 4)
    trades = _trades(engine)
    assert [trade.side.name for trade in trades] == ["BUY", "SELL"]
    assert trades[1].date == DATES[3]
    assert trades[1].quantity == trades[0].quantity


def test_c3_dedup_existing_inflight_sell(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), enable_pending_orders=True)
    _run_days(engine, 3)
    assert len(_next_day_orders(engine)) == 0
    before = len(engine.pending_queue.get_pending_orders(CODE))
    engine._submit_stop_exits(DATES[2], 2, {CODE: "stop_loss"}, is_rebalance_day=False)
    assert len(engine.pending_queue.get_pending_orders(CODE)) == before


def test_c4_limit_up_still_sellable(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    open_ = np.full((len(DATES), 1), 10.0)
    open_[2, 0] = 11.0  # 涨停开盘 → buyable=False
    high = np.full((len(DATES), 1), 10.0)
    high[2, 0] = 11.5
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, open_=open_, high=high, low=low)
    engine = _engine(root, stops=_stop_loss())
    _run_days(engine, 3)
    assert CODE in engine._stop_exit_reason
    assert len(_next_day_orders(engine)) == 1


def test_c5_limit_down_defers_then_retries(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    open_ = np.full((len(DATES), 1), 10.0)
    open_[2, 0] = 9.0  # 跌停 → sellable=False
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.9
    low[3, 0] = 8.9
    _write(root, open_=open_, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="N_days")
    _run_days(engine, 3)
    assert CODE not in engine._stop_exit_reason
    assert len(_next_day_orders(engine)) == 0
    _run_days(engine, 1)
    assert engine._stop_exit_reason[CODE] == "stop_loss"
    assert len(_next_day_orders(engine)) == 1


def test_c6_no_same_day_rebuild(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="daily")
    _run_days(engine, 4)
    sides = [trade.side.name for trade in _trades(engine)]
    assert sides == ["BUY", "SELL"]


def test_c7_cancelled_order_retriggers(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    low[3, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="N_days")
    _run_days(engine, 3)
    assert len(_next_day_orders(engine)) == 1
    engine._next_day_orders.clear()  # 模拟被再平衡撤销
    _run_days(engine, 1)
    assert len(_next_day_orders(engine)) == 1
    assert engine._stop_exit_reason[CODE] == "stop_loss"


def test_c8_full_liquidation_quantity(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="N_days")
    _run_days(engine, 4)
    buy, sell = _trades(engine)
    assert sell.quantity == buy.quantity


# ---------------------------------------------------------------------------
# D trace（4）
# ---------------------------------------------------------------------------


def test_d1_close_reason_stop_on_fill_day(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="N_days", audit_trace_dir=root / "audit")
    engine.run()
    day = pd.read_csv(root / "audit" / "trace_day.csv", encoding="utf-8-sig", dtype={"stock": str})
    matched = day[(day["stock"] == CODE) & (day["close_reason"] == "stop_loss")]
    assert len(matched) == 1
    assert matched["date"].iloc[0] == DATES[3].strftime("%Y-%m-%d")


def test_d2_close_reason_rebalance(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    engine = _engine(
        root,
        stops=_loss_or_profit(stop_loss_pct=0.99),  # 永不触发
        audit_trace_dir=root / "audit",
    )
    signal = pd.DataFrame({CODE: [1.0, 1.0, 0.0, 0.0, 0.0, 0.0]}, index=DATES)
    engine.set_signal(signal, mode="weights")
    engine.run()
    day = pd.read_csv(root / "audit" / "trace_day.csv", encoding="utf-8-sig", dtype={"stock": str})
    matched = day[(day["stock"] == CODE) & (day["close_reason"] == "rebalance")]
    assert len(matched) == 1


def test_d3_close_reasons_closed_set():
    from core.trace import CLOSE_REASONS

    assert CLOSE_REASONS == {
        "rebalance",
        "stop_loss",
        "trailing_stop",
        "take_profit",
        "time_stop",
        "final_liquidation",
        "delisted",
        "unknown",
    }


def test_d4_non_rebalance_day_target_row(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    low = np.full((len(DATES), 1), 10.0)
    low[2, 0] = 8.8
    _write(root, low=low)
    engine = _engine(root, stops=_stop_loss(), frequency="N_days", audit_trace_dir=root / "audit")
    engine.run()
    day = pd.read_csv(root / "audit" / "trace_day.csv", encoding="utf-8-sig", dtype={"stock": str})
    row = day[(day["stock"] == CODE) & (day["date"] == DATES[2].strftime("%Y-%m-%d"))]
    assert len(row) == 1
    assert bool(row["is_exit"].iloc[0]) is True
    assert float(row["target_weight"].iloc[0]) == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# E 零行为（3）
# ---------------------------------------------------------------------------


def test_e1_default_none_deterministic(tmp_path):
    outputs = []
    for suffix in ("a", "b"):
        root = tmp_path / suffix
        root.mkdir()
        _write(root)
        engine = _engine(root)
        engine.run()
        outputs.append(
            (
                engine.executor.trade_log.get_trades_df(),
                engine.tracker.get_snapshots_df(),
            )
        )
    pd.testing.assert_frame_equal(outputs[0][0], outputs[1][0])
    pd.testing.assert_frame_equal(outputs[0][1], outputs[1][1])


def test_e2_trace_disabled_zero_io(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    engine = _engine(root)
    engine.run()
    assert list(root.rglob("trace_*.csv")) == []


def test_e3_no_stop_state_without_config(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    engine = _engine(root)
    engine.run()
    assert engine._stop_engine is None
    assert engine._stop_states == {}
    assert engine._stop_exit_reason == {}


# ---------------------------------------------------------------------------
# F 范围（2）
# ---------------------------------------------------------------------------


def test_f1_futures_with_stops_rejected(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    with pytest.raises(ValueError, match="期货"):
        _engine(root, stops=_stop_loss(), futures_symbols=["IF2401"])


def test_f2_negative_positions_with_stops_rejected(tmp_path):
    root = tmp_path / "run"
    root.mkdir()
    _write(root)
    with pytest.raises(ValueError, match="allow_negative_stock_positions"):
        _engine(root, stops=_stop_loss(), allow_negative=True)
