"""O-A13-1：基准数据链路（universe 代理基准 + 相对指标）。

覆盖：
1. 基准构造（等权 / 市值加权 / mask / NaN 重归一）；
2. 主动指标（对齐、算术+几何超额、TE/IR、同日重复快照去重）；
3. 能力真值化与 per-run comparable、报告双路径、契约锁保持。
"""

from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pytest

from _synth_fixture import write_factor, write_price_fixture
from core.analytics import PerformanceAnalyzer, generate_report
from core.attribution import create_benchmark_from_universe
from core.benchmark import (
    BENCHMARK_METHOD,
    BENCHMARK_UNIVERSE_EQUAL,
    BENCHMARK_UNIVERSE_MKTCAP,
    IR_TE_EPSILON,
    build_benchmark_returns,
    compute_active_metrics,
    validate_benchmark_source,
)
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.metrics import ANNUALIZATION_DAYS, METRICS_METHOD
from core.tracker import PortfolioSnapshot
from core.validation import build_validation_declaration

DATES = pd.bdate_range("2024-01-02", periods=8)
CODES = [f"00000{i}" for i in range(1, 5)]
TRADE_COLUMNS = [
    "date",
    "stock",
    "side",
    "quantity",
    "price",
    "amount",
    "cost",
    "net_amount",
]


def _make_config(tmp_path, *, benchmark=None) -> BacktestConfig:
    return BacktestConfig(
        data_dir=tmp_path,
        output_dir=tmp_path / "out",
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
        benchmark=benchmark,
    )


def _write_fixture(tmp_path) -> None:
    rng = np.random.default_rng(20261110)
    prices = 10.0 * np.cumprod(1.0 + rng.normal(0.0, 0.01, (len(DATES), len(CODES))), axis=0)
    write_price_fixture(tmp_path, DATES, CODES, prices)
    write_factor(tmp_path, "factor_value", prices.tolist(), DATES, CODES)


def _build_engine(tmp_path, *, benchmark=None) -> BacktestEngineV2:
    _write_fixture(tmp_path)
    engine = BacktestEngineV2(_make_config(tmp_path, benchmark=benchmark))
    engine.setup()
    return engine


def _run_engine(tmp_path, *, benchmark=None):
    return _build_engine(tmp_path, benchmark=benchmark).run()


def _snapshots(n: int = 60) -> list[PortfolioSnapshot]:
    dates = pd.bdate_range("2024-01-02", periods=n)
    values = [1_000_000.0]
    for i in range(1, n):
        values.append(values[-1] * (1.0 + (0.003 if i % 4 else -0.001)))
    return [
        PortfolioSnapshot(
            date=date,
            cash=value,
            total_value=value,
            positions={},
            daily_return=(0.0 if i == 0 else values[i] / values[i - 1] - 1),
            cumulative_return=value / values[0] - 1,
        )
        for i, (date, value) in enumerate(zip(dates, values))
    ]


def _empty_trades() -> pd.DataFrame:
    return pd.DataFrame(columns=TRADE_COLUMNS)


def test_oa13_01_equal_weight_benchmark_with_mask():
    dates = pd.bdate_range("2024-01-02", periods=3)
    returns = pd.DataFrame(
        {
            "A": [0.01, -0.02, 0.03],
            "B": [0.03, 0.02, 0.01],
            "C": [0.05, 0.04, 0.02],
        },
        index=dates,
    )
    buyable = pd.DataFrame(True, index=dates, columns=["A", "B", "C"])
    buyable.loc[dates[0], "C"] = False
    returns_before = returns.copy(deep=True)

    benchmark = build_benchmark_returns(BENCHMARK_UNIVERSE_EQUAL, returns, buyable=buyable)

    expected = pd.Series([0.02, 0.04 / 3.0, 0.02], index=dates)
    np.testing.assert_allclose(benchmark.to_numpy(), expected.to_numpy())
    reused = create_benchmark_from_universe(returns.where(buyable))
    np.testing.assert_allclose(benchmark.to_numpy(), reused.to_numpy())
    pd.testing.assert_frame_equal(returns, returns_before)


def test_oa13_02_mktcap_weight_renormalizes_on_missing_return():
    dates = pd.bdate_range("2024-01-02", periods=3)
    returns = pd.DataFrame(
        {
            "A": [0.01, -0.02, 0.03],
            "B": [0.03, 0.10, 0.01],
            "C": [0.05, 0.04, 0.02],
        },
        index=dates,
    )
    returns.loc[dates[1], "B"] = np.nan
    mktcap = pd.DataFrame({"A": 100.0, "B": 300.0, "C": 200.0}, index=dates)
    returns_before = returns.copy(deep=True)
    mktcap_before = mktcap.copy(deep=True)

    benchmark = build_benchmark_returns(BENCHMARK_UNIVERSE_MKTCAP, returns, mktcap=mktcap)

    expected = pd.Series([20.0 / 600.0, 6.0 / 300.0, 10.0 / 600.0], index=dates)
    np.testing.assert_allclose(benchmark.to_numpy(), expected.to_numpy())
    pd.testing.assert_frame_equal(returns, returns_before)
    pd.testing.assert_frame_equal(mktcap, mktcap_before)


def test_oa13_03_validate_benchmark_source():
    validate_benchmark_source(None, mktcap_available=False)
    validate_benchmark_source(BENCHMARK_UNIVERSE_EQUAL, mktcap_available=False)
    validate_benchmark_source(BENCHMARK_UNIVERSE_MKTCAP, mktcap_available=True)

    with pytest.raises(ValueError, match="官方指数"):
        validate_benchmark_source("000300.SH", mktcap_available=False)
    with pytest.raises(ValueError, match="mktcap_file"):
        validate_benchmark_source(BENCHMARK_UNIVERSE_MKTCAP, mktcap_available=False)


def test_oa13_04_active_metrics_hand_computed():
    dates = pd.bdate_range("2024-01-02", periods=5)
    portfolio = pd.Series([0.01, 0.02, -0.01, 0.03, 0.00], index=dates)
    benchmark = pd.Series([0.00, 0.01, 0.00, 0.02, 0.01], index=dates)

    result = compute_active_metrics(portfolio, benchmark)
    active = portfolio - benchmark

    assert result["benchmark_periods"] == 5
    assert result["benchmark_excluded_periods"] == 0
    expected_te = float(active.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    assert result["tracking_error"] == pytest.approx(expected_te)
    expected_annual = float(active.mean() * ANNUALIZATION_DAYS)
    assert result["information_ratio"] == pytest.approx(expected_annual / expected_te)
    assert result["excess_return_arithmetic"] == pytest.approx(float(active.sum()))

    benchmark_total = float((1.0 + benchmark).prod() - 1.0)
    portfolio_total = float((1.0 + portfolio).prod() - 1.0)
    assert result["benchmark_total_return"] == pytest.approx(benchmark_total)
    assert result["portfolio_aligned_total_return"] == pytest.approx(portfolio_total)
    assert result["excess_return_geometric"] == pytest.approx(
        (1.0 + portfolio_total) / (1.0 + benchmark_total) - 1.0
    )
    assert result == compute_active_metrics(portfolio, benchmark)

    short_dates = pd.bdate_range("2024-01-02", periods=2)
    insufficient = compute_active_metrics(
        pd.Series([0.01, 0.02], index=short_dates),
        pd.Series([np.nan, 0.01], index=short_dates),
    )
    assert insufficient == {
        "benchmark_periods": 1,
        "benchmark_excluded_periods": 1,
    }


def test_oa13_05_engine_applies_universe_benchmark(tmp_path):
    results = _run_engine(tmp_path, benchmark=BENCHMARK_UNIVERSE_EQUAL)
    additional = results["additional_info"]

    benchmark = additional["benchmark"]
    assert benchmark["configured"] is True
    assert benchmark["source"] == BENCHMARK_UNIVERSE_EQUAL
    assert benchmark["applied"] is True
    assert benchmark["status"] == "applied"
    assert benchmark["periods"] >= 2
    assert benchmark["excluded_periods"] >= 0
    assert benchmark["method"] == BENCHMARK_METHOD

    declaration = additional["validation_declaration"]["benchmark"]
    assert declaration == {"configured": True, "comparable": True}

    metrics = results["performance_metrics"]
    assert metrics["benchmark_periods"] >= 2
    assert "tracking_error" in metrics
    assert "information_ratio" in metrics


def test_oa13_06_engine_without_benchmark_keeps_current_shape(tmp_path):
    results = _run_engine(tmp_path)
    additional = results["additional_info"]

    assert "benchmark" not in additional
    assert additional["validation_declaration"]["benchmark"] == {
        "configured": False,
        "comparable": False,
    }
    metrics = results["performance_metrics"]
    assert "benchmark_total_return" not in metrics
    assert additional["research_watermark"]["reasons"] == ["multiple_testing_unsupported"]


def test_oa13_07_report_sections_only_with_benchmark(tmp_path):
    snapshots = _snapshots()
    benchmark = pd.Series(0.001, index=pd.DatetimeIndex([snapshot.date for snapshot in snapshots]))

    with_dir = tmp_path / "with_benchmark"
    with_dir.mkdir()
    report_data = generate_report(snapshots, _empty_trades(), with_dir, benchmark_returns=benchmark)
    text = (with_dir / "performance_report.txt").read_text(encoding="utf-8")
    csv_text = (with_dir / "performance_metrics.csv").read_text(encoding="utf-8-sig")
    assert "基准与超额指标" in text
    assert "跟踪误差（年化）" in text
    assert "信息比率" in text
    assert "基准与超额指标" in csv_text
    assert "跟踪误差（年化）" in csv_text
    assert report_data["metrics"]["benchmark_periods"] == len(snapshots) - 1

    without_dir = tmp_path / "without_benchmark"
    without_dir.mkdir()
    generate_report(snapshots, _empty_trades(), without_dir)
    plain = (without_dir / "performance_report.txt").read_text(encoding="utf-8")
    assert "基准与超额指标" not in plain


def test_oa13_08_contract_locks_preserved(tmp_path):
    report_data = generate_report(_snapshots(), _empty_trades(), tmp_path)
    assert set(report_data) == {
        "metrics",
        "charts",
        "reports",
        "research_watermark",
    }
    assert set(METRICS_METHOD) == {
        "annualization_days",
        "risk_free_rate",
        "annual_return",
        "annual_volatility",
        "sharpe_ratio",
        "max_drawdown",
    }
    declaration = build_validation_declaration(
        risk_free_rate=0.03,
        universe_report={},
        execution_timing="next_open",
    )
    assert len(declaration) == 10
    assert len(declaration["known_limitations"]) == 5
    assert declaration["benchmark"] == {"configured": False, "comparable": False}

    parameters = list(inspect.signature(generate_report).parameters)
    assert parameters == [
        "snapshots",
        "trades_df",
        "output_dir",
        "risk_free_rate",
        "benchmark_returns",
        "trials_context",
    ]
    analyzer_parameters = list(inspect.signature(PerformanceAnalyzer.generate_report).parameters)
    assert analyzer_parameters == ["self", "output_dir"]


def test_oa13_09_insufficient_overlap_analytics_and_engine(tmp_path):
    dates = pd.bdate_range("2024-01-02", periods=5)
    snapshots = _snapshots(n=5)
    one_point = pd.Series([np.nan, 0.01, np.nan, np.nan, np.nan], index=dates)
    report_data = generate_report(snapshots, _empty_trades(), tmp_path, benchmark_returns=one_point)
    assert report_data["metrics"]["benchmark_periods"] == 1
    assert "benchmark_total_return" not in report_data["metrics"]

    engine_dir = tmp_path / "engine"
    engine_dir.mkdir()
    engine = _build_engine(engine_dir, benchmark=BENCHMARK_UNIVERSE_EQUAL)
    # 前 2 日可买：dm.returns 首行全 NaN（core/data.py L497）→ 有效基准点恰 1 个
    # （dates[1]）；若只设 1 日可买且落在 dates[0]，有效点为 0（Step 6 P3-4 披露）
    mask = pd.DataFrame(False, index=DATES, columns=CODES)
    mask.iloc[:2] = True
    engine.universe._buyable_mask = mask
    results = engine.run()
    benchmark = results["additional_info"]["benchmark"]
    assert benchmark["status"] == "insufficient_overlap"
    assert benchmark["applied"] is False
    assert benchmark["periods"] == 1
    assert results["additional_info"]["validation_declaration"]["benchmark"] == {
        "configured": True,
        "comparable": False,
    }

    engine.universe = object()
    with pytest.raises(RuntimeError, match="buyable"):
        engine._resolve_benchmark_returns()


def test_oa13_10_formula_parity_with_os1_os2():
    """OS-1/OS-2 函数体口径：逐期差 → mean / std(ddof=1)。非运行时库调用。"""
    dates = pd.bdate_range("2024-01-02", periods=6)
    portfolio = pd.Series([0.01, -0.02, 0.03, 0.00, 0.02, -0.01], index=dates)
    benchmark = pd.Series([0.00, -0.01, 0.02, 0.01, 0.00, -0.02], index=dates)

    result = compute_active_metrics(portfolio, benchmark)
    active = portfolio - benchmark
    expected_te = float(active.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    assert result["tracking_error"] == pytest.approx(expected_te)
    assert result["information_ratio"] == pytest.approx(
        float(active.mean() * ANNUALIZATION_DAYS) / expected_te
    )


def test_oa13_11_setup_rejects_unsupported_benchmark(tmp_path):
    with pytest.raises(ValueError, match="官方指数"):
        _build_engine(tmp_path / "index", benchmark="000300.SH")

    with pytest.raises(ValueError, match="mktcap_file"):
        _build_engine(tmp_path / "mktcap", benchmark=BENCHMARK_UNIVERSE_MKTCAP)


def test_oa13_12_duplicate_snapshot_dates_deduplicated(tmp_path):
    dates = pd.bdate_range("2024-01-02", periods=8)
    values = [1_000_000.0]
    for _ in range(1, 8):
        values.append(values[-1] * 1.001)
    snapshots = [
        PortfolioSnapshot(
            date=date,
            cash=value,
            total_value=value,
            positions={},
            daily_return=(0.0 if i == 0 else value / values[i - 1] - 1),
            cumulative_return=value / values[0] - 1,
        )
        for i, (date, value) in enumerate(zip(dates, values))
    ]
    settled = values[-1] * 0.999
    snapshots.append(
        PortfolioSnapshot(
            date=dates[-1],
            cash=settled,
            total_value=settled,
            positions={},
            daily_return=settled / values[-1] - 1,
            cumulative_return=settled / values[0] - 1,
        )
    )
    benchmark = pd.Series(0.0005, index=dates)
    report_data = generate_report(snapshots, _empty_trades(), tmp_path, benchmark_returns=benchmark)
    metrics = report_data["metrics"]
    assert metrics["trading_days"] == 9
    assert metrics["benchmark_periods"] == 7
    assert metrics["benchmark_excluded_periods"] == 0
    assert metrics["benchmark_periods"] + metrics["benchmark_excluded_periods"] == 7


def test_oa13_13_degenerate_tracking_error_returns_zero_ir():
    """退化 TE（精确 0 与浮点近零）→ IR 0.0，不产出天文数字（Step 10 P2-2）。"""
    dates = pd.bdate_range("2024-01-02", periods=6)
    benchmark = pd.Series([0.01, -0.02, 0.03, 0.00, 0.02, -0.01], index=dates)

    identical = compute_active_metrics(benchmark, benchmark)
    assert identical["tracking_error"] == 0.0
    assert identical["information_ratio"] == 0.0

    # 恒定主动收益：数学上 TE=0，浮点残差约 1e-16 → 必须按退化处理
    constant_offset = benchmark + 0.1
    near_zero = compute_active_metrics(constant_offset, benchmark)
    assert near_zero["tracking_error"] <= IR_TE_EPSILON
    assert near_zero["information_ratio"] == 0.0
    assert near_zero["benchmark_periods"] == 6

    # 非退化 TE 不受影响：IR 仍为 mean(active)*252/TE
    portfolio = pd.Series([0.012, -0.018, 0.031, 0.004, 0.017, -0.013], index=dates)
    dispersed = compute_active_metrics(portfolio, benchmark)
    expected_active = portfolio - benchmark
    assert dispersed["tracking_error"] > IR_TE_EPSILON
    assert dispersed["information_ratio"] == pytest.approx(
        float(expected_active.mean() * ANNUALIZATION_DAYS) / dispersed["tracking_error"]
    )
