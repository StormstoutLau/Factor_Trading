"""P-064a：M7 负对照 / 泄漏审计测试（5 例，T-15..T-19）。

口径锚点：DESIGN_p064a §3.2 / §5；IMPL_p064a §3.2 / §5。
- 泄漏 oracle：复用 core.lookahead.check_lookahead（默认 ramp → passed；全 0 → fail-closed；
  非零常数 10.0 经 perturb ×1.5 仍 detected）。
- 安慰剂搜索：零漂移正态收益 → 选最优 + DSR；DSR≥1−α 为假阳性；n_finite 守退化。
"""

from __future__ import annotations

import itertools
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import core.negative_control as nc
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.trial_ledger import SearchOptions
from batch_backtest.engine import BatchBacktestEngine

from _synth_fixture import write_factor, write_price_fixture


def _frames(values: np.ndarray | float, *, periods: int = 12) -> dict[str, pd.DataFrame]:
    dates = pd.bdate_range("2024-01-02", periods=periods)
    codes = ["000001", "000002"]
    if np.isscalar(values):
        close = np.full((periods, len(codes)), float(values))
    else:
        close = values
    return {"close": pd.DataFrame(close, index=dates, columns=codes)}


# ---------------------------------------------------------------- T-15
def test_t15_leakage_oracle_default() -> None:
    """T-15 M7 泄漏 oracle 默认：leaky=detected / safe=no_difference / passed True / 5 键。"""
    report = nc.run_leakage_oracle()
    assert report.passed is True
    assert report.leaky_status == "detected"
    assert report.safe_status == "no_difference"
    assert report.leaky_report.checked > 0
    assert "抽样检查" in report.leaky_report.boundary
    payload = report.to_dict()
    assert set(payload) == {"passed", "leaky_status", "safe_status", "leaky", "safe"}
    assert json.loads(json.dumps(payload))["passed"] is True


# ---------------------------------------------------------------- T-16
def test_t16_leakage_oracle_degenerate_and_custom() -> None:
    """T-16 M7 oracle 边界：全 0 → passed False；全 10.0 → detected；now/cut_points 确定。"""
    zeros = nc.run_leakage_oracle(_frames(0.0))
    assert zeros.leaky_status == "no_difference"
    assert zeros.safe_status == "no_difference"
    assert zeros.passed is False

    constant = nc.run_leakage_oracle(_frames(10.0))
    assert constant.leaky_status == "detected"
    assert constant.passed is True

    nan_frames = nc.run_leakage_oracle(_frames(float("nan")))
    assert nan_frames.leaky_status == "no_difference"
    assert nan_frames.safe_status == "no_difference"
    assert nan_frames.passed is False

    dates = pd.bdate_range("2024-01-02", periods=20)
    rows = np.arange(20, dtype=float)[:, None]
    cols = np.arange(2, dtype=float)[None, :]
    ramp = _frames(10.0 + rows + 0.1 * cols, periods=20)
    fixed_now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    report = nc.run_leakage_oracle(ramp, cut_points=[dates[3]], now=fixed_now)
    assert report.passed is True
    assert report.leaky_report.recomputed_at == "2026-12-16T00:00:00+00:00"


# ---------------------------------------------------------------- T-17
def test_t17_placebo_default_and_discrimination(monkeypatch) -> None:
    """T-17 M7 placebo 默认：确定性/passed/n_finite/公式 + mutation 判别力。"""
    first = nc.run_placebo_audit()
    second = nc.run_placebo_audit()
    assert first == second
    assert first.passed is True
    assert first.n_experiments == 200 and first.n_finite == first.n_experiments
    assert first.false_positive_rate == first.false_positives / first.n_experiments
    assert first.false_positive_rate <= first.max_rate
    expected_max = min(
        1.0,
        first.alpha
        + nc.Z_CRITICAL_BOUND * math.sqrt(first.alpha * (1.0 - first.alpha) / first.n_experiments),
    )
    assert first.max_rate == pytest.approx(expected_max)
    payload = first.to_dict()
    assert set(payload) == {
        "n_experiments",
        "n_trials",
        "n_days",
        "alpha",
        "seed",
        "false_positives",
        "n_finite",
        "false_positive_rate",
        "max_rate",
        "passed",
    }
    assert json.loads(json.dumps(payload))["passed"] is True

    monkeypatch.setattr(nc, "deflated_sharpe_ratio", lambda *a, **k: 0.99)
    sabotaged = nc.run_placebo_audit(n_experiments=10, n_trials=3, n_days=10, seed=7)
    assert sabotaged.false_positives == 10
    assert sabotaged.n_finite == 10
    assert sabotaged.passed is False

    monkeypatch.setattr(nc, "deflated_sharpe_ratio", lambda *a, **k: float("nan"))
    nan_result = nc.run_placebo_audit(n_experiments=10, n_trials=3, n_days=10, seed=7)
    assert nan_result.n_finite == 0
    assert nan_result.false_positives == 0
    assert nan_result.passed is False

    alpha = 0.05
    values = itertools.cycle([1.0 - alpha, 1.0 - alpha - 1e-12])
    monkeypatch.setattr(nc, "deflated_sharpe_ratio", lambda *a, **k: next(values))
    boundary = nc.run_placebo_audit(n_experiments=4, n_trials=2, n_days=5, seed=3)
    assert boundary.false_positives == 2
    assert boundary.false_positive_rate == 0.5
    assert boundary.passed is False


# ---------------------------------------------------------------- T-18
def test_t18_placebo_parameter_validation_and_reproducibility() -> None:
    """T-18 M7 placebo 参数校验与 seed 可复现。"""
    invalid = (
        {"n_experiments": 0},
        {"n_trials": 1},
        {"n_days": 2},
        {"alpha": 0.0},
        {"alpha": 1.0},
        {"alpha": 0.6},
        {"alpha": float("nan")},
        {"seed": True},
    )
    for kwargs in invalid:
        with pytest.raises(ValueError):
            nc.run_placebo_audit(**kwargs)

    res_a = nc.run_placebo_audit(n_experiments=50, n_trials=5, n_days=120, seed=1)
    res_b = nc.run_placebo_audit(n_experiments=50, n_trials=5, n_days=120, seed=1)
    assert res_a == res_b
    assert res_a.passed is True
    assert res_a.n_finite == res_a.n_experiments
    assert res_a.false_positive_rate <= res_a.max_rate


# ---------------------------------------------------------------- T-19
def test_t19_noise_end_to_end_dsr_not_significant(tmp_path: Path) -> None:
    """T-19 M7 端到端噪声：corrected=True 但 DSR 不过 0.95（不宣布假 alpha）。"""
    rng = np.random.default_rng(20261216)
    dates = pd.bdate_range("2024-01-02", periods=60)
    codes = ["000001", "000002", "000003", "000004"]
    rets = rng.normal(0.0, 0.01, size=(len(dates), len(codes)))
    prices = 10.0 * np.cumprod(1.0 + rets, axis=0)
    factor_random = rng.normal(size=(len(dates), len(codes)))
    write_price_fixture(tmp_path, dates, codes, prices)
    write_factor(tmp_path, "factor_random", factor_random, dates, codes)

    cfg = BacktestConfig(
        data_dir=tmp_path,
        output_dir=tmp_path / "out",
        factor_files=["factor_random.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
        write_manifest=False,
    )
    batch = BatchBacktestEngine(cfg)
    results = batch.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="probe-placebo", ledger_dir=tmp_path / "ledger"),
    )
    assert set(results) == {"target_count=1", "target_count=2"}
    for result in results.values():
        info = result["additional_info"]
        trials = info["trials"]
        assert math.isfinite(float(trials["dsr"]))
        assert float(trials["dsr"]) < 0.95
        assert trials["corrected"] is True
        assert info["research_watermark"]["required"] is False
