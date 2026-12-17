"""P-064c M4：收益 sidecar + ``N_eff`` 估计器 + DSR 有效试验数 + engine opt-in（14 例，T-1..T-14）。

红→绿（F5）：S1 仅落本文件 → collection error（``core.calibration`` 不存在）；
S2 落 C-1/C-3/C-4 → S3 绿 14 passed；不参数化（循环在单测试内）以保持 collect 精确 +14。

口径锚点（DESIGN §3 / IMPL §3）：
- ``deflated_sharpe_ratio_effective`` 在 ``n_eff == n_trials`` 时与旧
  ``core.trials.deflated_sharpe_ratio`` 逐位相等（同公式同序调用）；
- 谱夹具：``Z = DCT-II 基第 1..K 行``（零均值正交），``X = U diag(sqrt(lambda)) U^T Z``
  使 ``corr(X) == C`` 精确恢复（无随机源）；
- sidecar：``returns.npz`` 恰 5 键（int64 0-d / Unicode / datetime64[ns] / float64），
  ``allow_pickle=False`` 可读，tmp+replace 原子写，仅有效 trial；
- engine 默认 ``persist_returns=False`` 零行为；opt-in 失败包装 ``RuntimeError`` 固定前缀。
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import batch_backtest.engine as batch_engine
from batch_backtest.engine import BatchBacktestEngine
from core.calibration import (
    NEFF_METHODS,
    RETURNS_SCHEMA_VERSION,
    RETURNS_SIDECAR,
    CalibrationError,
    NeffEstimate,
    TrialReturns,
    compare_neff_estimators,
    deflated_sharpe_ratio_effective,
    estimate_neff,
    read_trial_returns,
    trial_returns_from_series,
    write_trial_returns,
)
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.trial_ledger import LEDGER_CSV, LEDGER_JSONL, LEDGER_SUMMARY, SearchOptions, SearchSummary
from core.trials import (
    deflated_sharpe_ratio,
    expected_max_sharpe_ratio,
    probabilistic_sharpe_ratio,
)

from _synth_fixture import write_factor, write_price_fixture

REPO = Path(__file__).resolve().parents[1]
DATES = pd.bdate_range("2024-01-02", periods=20)
CODES = [f"00000{i}" for i in range(1, 5)]
SIDECAR_KEYS = {"schema_version", "search_id", "param_ids", "dates", "values"}
JSONL_KEYS = {
    "search_id",
    "param_id",
    "params",
    "status",
    "sharpe",
    "error_kind",
    "error_message",
    "param_applied",
    "param_fingerprint",
    "output_dir",
    "started_at",
    "finished_at",
}
CSV_FIELDS = [
    "param_id",
    "status",
    "sharpe",
    "error_kind",
    "param_applied",
    "param_fingerprint",
    "output_dir",
    "started_at",
    "finished_at",
]
SUMMARY_KEYS = {
    "search_id",
    "n_attempts",
    "n_trials",
    "n_success_but_invalid",
    "trial_sharpe_ratio_mean",
    "trial_sharpe_ratio_std",
    "status",
    "backfill",
    "created_at",
}
ADDITIONAL_TRIALS_KEYS = {
    "search_id",
    "n_attempts",
    "n_trials",
    "sr0",
    "dsr",
    "method",
    "corrected",
}
RESULTS_KEYS = {
    "portfolio_value",
    "performance_metrics",
    "charts",
    "reports",
    "additional_info",
    "unclosed_positions",
}
SEARCH_SUMMARY_FIELDS = [
    "search_id",
    "n_attempts",
    "n_trials",
    "n_success_but_invalid",
    "mean",
    "std",
    "status",
    "ledger_dir",
    "summary_path",
]
SIDECAR_FAIL_PREFIX = "trial returns sidecar 写入失败（登记即承诺，中止）"


def _spectral_returns(corr: np.ndarray, *, t: int | None = None) -> np.ndarray:
    """谱夹具：``corr(X) == corr``（DCT-II 第 1..K 行正交基；T >= K+1；无随机源）。"""
    k = corr.shape[0]
    t = k + 1 if t is None else t
    lam, u = np.linalg.eigh(corr)
    lam = np.clip(lam, 0.0, None)
    a = u @ np.diag(np.sqrt(lam)) @ u.T
    j = np.arange(1, k + 1)[:, None]
    tt = np.arange(t)[None, :]
    e = np.cos(np.pi * j * (tt + 0.5) / t) * np.sqrt(2.0 / t)
    return np.asarray(a @ e, dtype=np.float64)


def _sample_returns() -> TrialReturns:
    dates = pd.DatetimeIndex(["2024-01-02 00:00:00", "2024-01-03 09:30:00", "2024-01-04 15:00:00"])
    values = np.array([[0.01, -0.02, 0.03], [-0.01, 0.02, 0.0]], dtype=np.float64)
    return TrialReturns("sid-roundtrip", ("p1", "p2"), dates, values)


def _write_fixture(root: Path) -> None:
    rng = np.random.default_rng(20261215)
    prices = 10.0 * np.cumprod(1.0 + rng.normal(0.0, 0.01, (len(DATES), len(CODES))), axis=0)
    write_price_fixture(root, DATES, CODES, prices)
    write_factor(root, "factor_value", prices.tolist(), DATES, CODES)


def _cfg(root: Path, *, out: str = "out") -> BacktestConfig:
    return BacktestConfig(
        data_dir=root,
        output_dir=root / out,
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
    )


def _summary(ledger_dir: Path) -> dict:
    return json.loads((ledger_dir / LEDGER_SUMMARY).read_text(encoding="utf-8"))


def _records(ledger_dir: Path) -> list[dict]:
    lines = (ledger_dir / LEDGER_JSONL).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


# ---------------------------------------------------------------- T-1
def test_t01_dsr_effective_matches_legacy_bitwise() -> None:
    """T-1 DSR effective 对拍：n_eff=n_trials=n 逐位相等；SR0/PSR 同序同参；rf 传入正确。"""
    rng = np.random.default_rng(20261216)
    returns = rng.normal(0.0005, 0.01, size=60)
    sigma = 0.02
    for n in (1, 2, 5, 10):
        for rf in (0.0, 0.03, 252.0):
            new = deflated_sharpe_ratio_effective(
                returns,
                n_eff=float(n),
                n_trials=n,
                trial_sharpe_ratio_std=sigma,
                risk_free_rate=rf,
            )
            old = deflated_sharpe_ratio(
                returns, n_trials=float(n), trial_sharpe_ratio_std=sigma, risk_free_rate=rf
            )
            assert new == old  # 逐位相等

    # 浮点 n_eff：SR0 与 PSR 显式复算一致
    sr0 = expected_max_sharpe_ratio(5.5, sigma, 0.0)
    expected = probabilistic_sharpe_ratio(returns, benchmark_sharpe_ratio=sr0, risk_free_rate=0.0)
    assert (
        deflated_sharpe_ratio_effective(
            returns, n_eff=5.5, n_trials=10, trial_sharpe_ratio_std=sigma
        )
        == expected
    )
    # n_eff=1 行为与旧 n_trials=1 一致（SR0=mu=0）
    new_one = deflated_sharpe_ratio_effective(
        returns, n_eff=1.0, n_trials=5, trial_sharpe_ratio_std=sigma
    )
    old_one = deflated_sharpe_ratio(returns, n_trials=1, trial_sharpe_ratio_std=sigma)
    assert new_one == old_one
    assert 0.0 <= new_one <= 1.0
    # risk_free_rate 确实传入 PSR（不同 rf → 不同结果）
    rf_zero = deflated_sharpe_ratio_effective(
        returns, n_eff=5.0, n_trials=5, trial_sharpe_ratio_std=sigma, risk_free_rate=0.0
    )
    rf_high = deflated_sharpe_ratio_effective(
        returns, n_eff=5.0, n_trials=5, trial_sharpe_ratio_std=sigma, risk_free_rate=0.5
    )
    assert rf_zero != rf_high


# ---------------------------------------------------------------- T-2
def test_t02_dsr_effective_validation_and_nan() -> None:
    """T-2 DSR effective 校验/边界：参数非法 → CalibrationError；短样本/常数 → NaN（不抛）。"""
    rng = np.random.default_rng(3)
    returns = rng.normal(size=30)
    bad_cases = [
        dict(n_eff=0.5, n_trials=3, trial_sharpe_ratio_std=0.1),
        dict(n_eff=3.5, n_trials=3, trial_sharpe_ratio_std=0.1),
        dict(n_eff=float("nan"), n_trials=3, trial_sharpe_ratio_std=0.1),
        dict(n_eff=float("inf"), n_trials=3, trial_sharpe_ratio_std=0.1),
        dict(n_eff=True, n_trials=3, trial_sharpe_ratio_std=0.1),
        dict(n_eff="2", n_trials=3, trial_sharpe_ratio_std=0.1),
        dict(n_eff=2.0, n_trials=0, trial_sharpe_ratio_std=0.1),
        dict(n_eff=2.0, n_trials=2.5, trial_sharpe_ratio_std=0.1),
        dict(n_eff=1.0, n_trials=True, trial_sharpe_ratio_std=0.1),
        dict(n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=-0.1),
        dict(n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=float("nan")),
        dict(n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=float("inf")),
        dict(n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=0.0, risk_free_rate=float("nan")),
        dict(n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=0.0, risk_free_rate=float("inf")),
        dict(n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=0.0, risk_free_rate=True),
    ]
    for case in bad_cases:
        with pytest.raises(CalibrationError):
            deflated_sharpe_ratio_effective(returns, **case)

    # 短样本 (<3) / 常数序列 → NaN（不抛，与旧 DSR 一致）
    short = [0.01, 0.02]
    assert math.isnan(
        deflated_sharpe_ratio_effective(short, n_eff=2.0, n_trials=3, trial_sharpe_ratio_std=0.1)
    )
    assert math.isnan(deflated_sharpe_ratio(short, n_trials=3, trial_sharpe_ratio_std=0.1))
    const = [0.01] * 10
    assert math.isnan(
        deflated_sharpe_ratio_effective(const, n_eff=2.0, n_trials=3, trial_sharpe_ratio_std=0.1)
    )
    assert math.isnan(deflated_sharpe_ratio(const, n_trials=3, trial_sharpe_ratio_std=0.1))

    # 合法最小边界：n_trials=1, n_eff=1, std=0 → 有限
    ok = deflated_sharpe_ratio_effective(returns, n_eff=1.0, n_trials=1, trial_sharpe_ratio_std=0.0)
    assert math.isfinite(ok)


# ---------------------------------------------------------------- T-3
def test_t03_estimate_neff_li_ji_spectral() -> None:
    """T-3 li_ji 谱夹具：单位阵 → K；全同 → 1；K=4 ρ=0.9 → 1.7+3*0.1（approx 容差内）。"""
    k = 4
    assert NEFF_METHODS == ("li_ji", "participation_ratio", "onc")

    est_ident = estimate_neff(_spectral_returns(np.eye(k), t=8), method="li_ji")
    assert est_ident.method == "li_ji"
    assert est_ident.n_trials == k
    assert est_ident.parameters == {}
    assert est_ident.n_eff == pytest.approx(float(k), abs=1e-9)
    assert 1.0 <= est_ident.n_eff <= float(k)

    # 全同相关（λ=K,0…）→ 1.0：跨 T 稳定（Step 10 P2-2：整数左侧舍入噪声须被吸附回整数）
    for t_len in (8, 20, 60):
        est_one = estimate_neff(_spectral_returns(np.ones((k, k)), t=t_len), method="li_ji")
        assert est_one.n_eff == pytest.approx(1.0, abs=1e-9), t_len
        assert 1.0 <= est_one.n_eff <= float(k)
    # 完全共线（逐行相同）同样稳定为 1.0
    collinear = np.tile(_spectral_returns(np.ones((k, k)), t=8)[0], (k, 1))
    est_collinear = estimate_neff(collinear, method="li_ji")
    assert est_collinear.n_eff == pytest.approx(1.0, abs=1e-9)

    rho = 0.9
    equi = (1.0 - rho) * np.eye(k) + rho * np.ones((k, k))
    est_eq = estimate_neff(_spectral_returns(equi, t=8), method="li_ji")
    # λ=[3.7,0.1,0.1,0.1] → f(3.7)+3*f(0.1) = 1.7 + 0.3 = 2.0（浮点下 1.9999999999999991）
    assert est_eq.n_eff == pytest.approx(1.7 + 3 * 0.1, rel=1e-9, abs=1e-9)
    assert 1.0 <= est_eq.n_eff <= float(k)


# ---------------------------------------------------------------- T-4
def test_t04_estimate_neff_participation_ratio_spectral() -> None:
    """T-4 participation_ratio 谱夹具：单位阵 → K；全同 → 1；K=4 ρ=0.9 → 16/13.72（approx）。"""
    k = 4
    est_ident = estimate_neff(_spectral_returns(np.eye(k), t=8), method="participation_ratio")
    assert est_ident.method == "participation_ratio"
    assert est_ident.n_trials == k
    assert est_ident.parameters == {}
    assert est_ident.n_eff == pytest.approx(float(k), abs=1e-9)
    assert 1.0 <= est_ident.n_eff <= float(k)

    est_one = estimate_neff(_spectral_returns(np.ones((k, k)), t=8), method="participation_ratio")
    assert est_one.n_eff == pytest.approx(1.0, abs=1e-9)
    assert 1.0 <= est_one.n_eff <= float(k)

    rho = 0.9
    equi = (1.0 - rho) * np.eye(k) + rho * np.ones((k, k))
    est_eq = estimate_neff(_spectral_returns(equi, t=8), method="participation_ratio")
    # λ=[3.7,0.1,0.1,0.1] → 16/(3.7^2 + 3*0.1^2) = 16/13.72
    assert est_eq.n_eff == pytest.approx(16.0 / 13.72, rel=1e-9)
    assert 1.0 <= est_eq.n_eff <= float(k)


# ---------------------------------------------------------------- T-5
def test_t05_estimate_neff_onc_base_clustering(monkeypatch) -> None:
    """T-5 onc 两块夹具（K=6，3+3，块内 0.8/块间 0.1）：digits 合法。"""
    k = 6
    corr = np.full((k, k), 0.1)
    corr[:3, :3] = 0.8
    corr[3:, 3:] = 0.8
    np.fill_diagonal(corr, 1.0)
    returns = _spectral_returns(corr, t=12)

    est = estimate_neff(returns, method="onc", repeat=5, seed=42)
    # 固定夹具 + 固定 seed 的预期值（Step 9 实测校准锁定；不跨 seed 硬断言，DV-3/O-5）
    assert est.n_eff == pytest.approx(2.0, abs=1e-9)
    assert float(est.n_eff).is_integer()
    assert 2.0 <= est.n_eff <= float(k - 1)
    assert est.method == "onc"
    assert est.n_trials == k
    assert est.parameters == {"repeat": 5, "seed": 42}
    assert json.dumps(est.to_dict(), allow_nan=False)

    # 同 seed 再调逐位一致（确定性）
    est_again = estimate_neff(returns, method="onc", repeat=5, seed=42)
    assert est_again == est

    # 不同 seed 合法返回（不锁具体 k；parameters 记录 seed）
    est_s0 = estimate_neff(returns, method="onc", repeat=2, seed=0)
    assert float(est_s0.n_eff).is_integer()
    assert 2.0 <= est_s0.n_eff <= float(k - 1)
    assert est_s0.parameters == {"repeat": 2, "seed": 0}

    # random_state 公式独立复算（Step 10 P3-5）：KMeans 入参须等于 (seed*7919+k*1009+r*13)%(2**32-1)
    import sklearn.cluster as sk_cluster

    recorded: list[tuple[int, int]] = []
    real_kmeans = sk_cluster.KMeans

    class _SpyKMeans(real_kmeans):  # type: ignore[misc,valid-type]
        def __init__(self, n_clusters=8, *, random_state=None, **kwargs):
            recorded.append((int(n_clusters), int(random_state)))
            super().__init__(n_clusters=n_clusters, random_state=random_state, **kwargs)

    monkeypatch.setattr(sk_cluster, "KMeans", _SpyKMeans)
    estimate_neff(returns, method="onc", repeat=2, seed=7)
    monkeypatch.undo()
    expected = [
        (n_clusters, (7 * 7919 + n_clusters * 1009 + r * 13) % (2**32 - 1))
        for n_clusters in range(2, k)
        for r in range(2)
    ]
    assert recorded == expected

    # 退化输入（完全共线 → 单簇，silhouette 返回零）不抛且合法（覆盖 _silhouette 单簇分支）
    est_degenerate = estimate_neff(
        _spectral_returns(np.ones((k, k)), t=12), method="onc", repeat=1, seed=0
    )
    assert float(est_degenerate.n_eff).is_integer()
    assert 2.0 <= est_degenerate.n_eff <= float(k - 1)


# ---------------------------------------------------------------- T-6
def test_t06_estimate_neff_validation_and_neff_estimate() -> None:
    """T-6 estimate_neff 校验 + NeffEstimate 构造校验/to_dict JSON-safe/参数深拷贝。"""
    rng = np.random.default_rng(7)
    good = rng.normal(size=(3, 10))

    with pytest.raises(CalibrationError):
        estimate_neff(good[0], method="li_ji")
    with pytest.raises(CalibrationError):
        estimate_neff(good[:1], method="li_ji")
    with pytest.raises(CalibrationError):
        estimate_neff(good[:, :2], method="li_ji")
    bad = good.copy()
    bad[0, 0] = np.nan
    with pytest.raises(CalibrationError):
        estimate_neff(bad, method="li_ji")
    bad[0, 0] = np.inf
    with pytest.raises(CalibrationError):
        estimate_neff(bad, method="li_ji")
    flat = good.copy()
    flat[1, :] = 0.5
    with pytest.raises(CalibrationError):
        estimate_neff(flat, method="li_ji")
    with pytest.raises(CalibrationError):
        estimate_neff(good, method="bogus")
    with pytest.raises(TypeError):
        estimate_neff(good)  # type: ignore[call-arg]
    for kwargs in (
        {"repeat": True},
        {"repeat": 0},
        {"seed": -1},
        {"seed": True},
        {"seed": 2**32 - 1},
        {"seed": 2.5},
    ):
        with pytest.raises(CalibrationError):
            estimate_neff(good, method="li_ji", **kwargs)
    # 非 onc 也校验 repeat/seed（不静默忽略）
    with pytest.raises(CalibrationError):
        estimate_neff(good, method="participation_ratio", repeat=0)
    # 合法上界 seed
    est_edge = estimate_neff(good, method="li_ji", repeat=1, seed=2**32 - 2)
    assert est_edge.method == "li_ji"
    assert 1.0 <= est_edge.n_eff <= 3.0

    # NeffEstimate 构造校验
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=0.5, method="li_ji", n_trials=3)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=4.0, method="li_ji", n_trials=3)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=float("nan"), method="li_ji", n_trials=3)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=True, method="li_ji", n_trials=3)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=2.0, method="unknown", n_trials=3)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=2.0, method="li_ji", n_trials=1)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=2.0, method="li_ji", n_trials=True)
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=2.0, method="li_ji", n_trials=3, parameters={"bad": float("nan")})
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=2.0, method="li_ji", n_trials=3, parameters={"x": np.array([1.0])})
    with pytest.raises(CalibrationError):
        NeffEstimate(n_eff=2.0, method="li_ji", n_trials=3, parameters=[1, 2])  # type: ignore[arg-type]

    params = {"nested": {"k": [1, 2.5, None, True, "s"]}, "tuple": (1, 2)}
    ne = NeffEstimate(n_eff=2.0, method="li_ji", n_trials=3, parameters=params)
    payload = ne.to_dict()
    assert set(payload) == {"method", "n_eff", "n_trials", "parameters"}
    assert payload["method"] == "li_ji"
    assert payload["n_eff"] == 2.0 and isinstance(payload["n_eff"], float)
    assert payload["n_trials"] == 3 and isinstance(payload["n_trials"], int)
    assert payload["parameters"]["nested"]["k"] == [1, 2.5, None, True, "s"]
    assert payload["parameters"]["tuple"] == [1, 2]
    assert json.dumps(payload, allow_nan=False)
    # 参数深拷贝：外部改入参不改内部
    params["nested"]["k"].append(99)
    assert ne.to_dict()["parameters"]["nested"]["k"] == [1, 2.5, None, True, "s"]


# ---------------------------------------------------------------- T-7
def test_t07_compare_neff_estimators() -> None:
    """T-7 compare_neff_estimators：顺序/等于单独调用/空重复未知报错/JSON-safe。"""
    rng = np.random.default_rng(20261216)
    data = rng.normal(size=(4, 30))
    estimates = compare_neff_estimators(data, methods=("li_ji", "participation_ratio"))
    assert isinstance(estimates, tuple) and len(estimates) == 2
    assert [e.method for e in estimates] == ["li_ji", "participation_ratio"]
    assert estimates[0] == estimate_neff(data, method="li_ji")
    assert estimates[1] == estimate_neff(data, method="participation_ratio")

    rev = compare_neff_estimators(data, methods=["participation_ratio", "li_ji"])
    assert [e.method for e in rev] == ["participation_ratio", "li_ji"]
    assert rev[0] == estimates[1]
    assert rev[1] == estimates[0]

    for bad in ([], (), ["li_ji", "li_ji"], ["nope"], ["li_ji", 3], "li_ji"):
        with pytest.raises(CalibrationError):
            compare_neff_estimators(data, methods=bad)  # type: ignore[arg-type]
    with pytest.raises(CalibrationError):
        compare_neff_estimators(data, methods=("li_ji",), repeat=0)
    with pytest.raises(CalibrationError):
        compare_neff_estimators(data, methods=("li_ji",), seed=-1)

    json.dumps([e.to_dict() for e in estimates], allow_nan=False)


# ---------------------------------------------------------------- T-8
def test_t08_trial_returns_validation_and_readonly() -> None:
    """T-8 TrialReturns 校验与只读：合法构造/只读副本/param_ids/dates/values/search_id 拒绝。"""
    k, t = 3, 4
    dates = pd.bdate_range("2024-01-02", periods=t)
    values = np.arange(k * t, dtype=np.float64).reshape(k, t)
    tr = TrialReturns("sid-1", ("a", "b", "c"), dates, values)
    assert tr.search_id == "sid-1"
    assert tr.param_ids == ("a", "b", "c")
    assert tr.dates.equals(dates)
    assert tr.values.shape == (k, t)
    assert tr.values.dtype == np.float64
    assert tr.values.flags.writeable is False
    assert tr.values.flags.c_contiguous
    with pytest.raises(ValueError):
        tr.values[0, 0] = 1.0
    values[0, 0] = 999.0  # 外部改原数组不影响内部副本
    assert tr.values[0, 0] == 0.0

    # 合法边界：K=1, T=2；日期列表可转 DatetimeIndex 并归一
    tr_min = TrialReturns("s", ["a"], ["2024-01-02", "2024-01-03"], [[0.1, 0.2]])
    assert tr_min.values.shape == (1, 2)
    assert isinstance(tr_min.dates, pd.DatetimeIndex)

    # search_id
    for bad_sid in ("", "   ", 123, None):
        with pytest.raises(CalibrationError):
            TrialReturns(bad_sid, ("a",), dates[:2], [[0.1, 0.2]])  # type: ignore[arg-type]
    # param_ids
    for bad_pids in ("ab", [], ("a", "a"), ("a", ""), ("a", 1), ("a", "  ")):
        with pytest.raises(CalibrationError):
            TrialReturns("s", bad_pids, dates[:2], [[0.1, 0.2]])  # type: ignore[arg-type]
    # dates
    tz_dates = pd.DatetimeIndex(["2024-01-02", "2024-01-03"]).tz_localize("UTC")
    for bad_dates in (
        ["not-a-date", "2024-01-03"],
        pd.DatetimeIndex(["2024-01-02", "2024-01-02"]),
        pd.DatetimeIndex(["2024-01-03", "2024-01-02"]),
        tz_dates,
        pd.DatetimeIndex([pd.NaT, "2024-01-03"]),
        pd.DatetimeIndex(["2024-01-02"]),
        # Step 10 P2-1：数值/布尔索引不得静默解释为 epoch ns（含 object 容器内数值/布尔，Step 10 复核补漏）
        [1, 2],
        [1.0, 2.0],
        pd.RangeIndex(2),
        pd.Index([1, 2]),
        [True, False],
        np.array([1, 2], dtype=object),
        pd.Index([1, 2], dtype=object),
        np.array([True, False], dtype=object),
    ):
        with pytest.raises(CalibrationError):
            TrialReturns("s", ("a", "b"), bad_dates, [[0.1, 0.2], [0.3, 0.4]])
    # values
    for bad_values in (
        np.zeros((2, 4)),
        np.zeros((3,)),
        np.zeros((1, 2)),
        [[0.1, np.nan], [0.2, 0.3]],
        [[0.1, np.inf], [0.2, 0.3]],
        [["a", "b"], ["c", "d"]],
        # Step 10 P3-2：bool 逐元素拒绝（混装 / object / 纯 bool）
        [[True, 0.5], [0.1, 0.2]],
        np.array([[True, 0.5], [0.1, 0.2]], dtype=object),
        np.array([[True, False], [False, True]]),
    ):
        with pytest.raises(CalibrationError):
            TrialReturns("s", ("a", "b"), dates[:2], bad_values)


# ---------------------------------------------------------------- T-9
def test_t09_trial_returns_from_series() -> None:
    """T-9 trial_returns_from_series：保序堆叠逐位数值；不一致/非法 → CalibrationError；不补零不截断。"""
    idx = pd.bdate_range("2024-01-02", periods=5)
    s1 = pd.Series([0.01, -0.02, 0.03, 0.0, 0.005], index=idx)
    s2 = pd.Series([-0.01, 0.04, 0.02, -0.03, 0.01], index=idx)
    tr = trial_returns_from_series("sid-a", [("p2", s2), ("p1", s1)])
    assert tr.search_id == "sid-a"
    assert tr.param_ids == ("p2", "p1")
    assert tr.dates.equals(idx)
    assert tr.values.shape == (2, 5)
    assert np.array_equal(tr.values[0], s2.to_numpy(dtype=np.float64))
    assert np.array_equal(tr.values[1], s1.to_numpy(dtype=np.float64))

    # 索引不一致（同日历偏移）→ 不截断/不补零
    s_shift = pd.Series([0.01] * 5, index=pd.bdate_range("2024-01-03", periods=5))
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s1), ("p2", s_shift)])
    # 长度差异
    s_short = pd.Series([0.01, 0.02], index=idx[:2])
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s1), ("p2", s_short)])
    # 非 Series
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", [0.1, 0.2])])  # type: ignore[list-item]
    # 空 items / 非序列
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [])
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", "p1")  # type: ignore[arg-type]
    # 重复 param_id / 非法 param_id
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s1), ("p1", s2)])
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [(" ", s1)])
    # 非有限值
    s_nan = s1.copy()
    s_nan.iloc[0] = np.nan
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s_nan)])
    # tz-aware 索引
    s_tz = pd.Series(
        [0.1, 0.2, 0.3], index=pd.bdate_range("2024-01-02", periods=3).tz_localize("UTC")
    )
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s_tz)])
    # 默认 RangeIndex（最常见调用错误）→ 拒绝，不静默解释为 epoch ns（Step 10 P2-1）
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", pd.Series([0.01, 0.02]))])
    # object dtype 数值索引 → 同样拒绝（Step 10 复核补漏）
    s_obj_idx = pd.Series([0.01, 0.02], index=pd.Index([1, 2], dtype=object))
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s_obj_idx)])
    # bool / object 含 bool 的 Series → 拒绝（Step 10 P3-2 逐元素）
    with pytest.raises(CalibrationError):
        trial_returns_from_series(
            "sid", [("p1", pd.Series([True, False, True, True, False], index=idx))]
        )
    with pytest.raises(CalibrationError):
        trial_returns_from_series(
            "sid",
            [("p1", pd.Series([True, 0.5, 0.1, 0.2, 0.3], index=idx, dtype=object))],
        )
    # 单点 series（len < 2）
    s_one = pd.Series([0.1], index=idx[:1])
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s_one)])
    # search_id 空 → TrialReturns 拒绝
    with pytest.raises(CalibrationError):
        trial_returns_from_series("", [("p1", s1)])
    # 元素非二元组
    with pytest.raises(CalibrationError):
        trial_returns_from_series("sid", [("p1", s1, "extra")])  # type: ignore[list-item]


# ---------------------------------------------------------------- T-10
def test_t10_sidecar_roundtrip(tmp_path: Path, monkeypatch) -> None:
    """T-10 sidecar 写入/回读：5 键/dtypes/时间精度/allow_pickle=False/无 tmp/拒绝覆盖/返回路径。"""
    tr = _sample_returns()
    target = tmp_path / "returns.npz"
    out = write_trial_returns(target, tr)
    assert out == target
    assert target.is_file()
    assert not (tmp_path / "returns.npz.tmp").exists()
    assert not list(tmp_path.glob("*.tmp*"))

    with np.load(target, allow_pickle=False) as data:
        assert set(data.files) == SIDECAR_KEYS
        sv = data["schema_version"]
        assert sv.dtype == np.int64 and sv.ndim == 0
        assert int(sv.item()) == RETURNS_SCHEMA_VERSION == 1
        assert data["search_id"].ndim == 0 and data["search_id"].dtype.kind == "U"
        assert data["param_ids"].dtype.kind == "U" and data["param_ids"].shape == (2,)
        assert data["dates"].dtype == np.dtype("datetime64[ns]")
        assert data["dates"].shape == (3,)
        assert data["values"].dtype == np.float64 and data["values"].shape == (2, 3)
        assert np.array_equal(data["values"], tr.values)

    back = read_trial_returns(target)
    assert isinstance(back, TrialReturns)
    assert back.search_id == tr.search_id
    assert back.param_ids == tr.param_ids
    assert back.dates.equals(tr.dates)
    assert np.array_equal(back.values, tr.values)
    assert back.values.dtype == np.float64
    assert back.values.flags.writeable is False
    # 时间精度保留（非零时刻）
    assert back.dates[1] == pd.Timestamp("2024-01-03 09:30:00")

    # 目标已存在 → 拒绝覆盖
    with pytest.raises(CalibrationError):
        write_trial_returns(target, tr)
    # 非 TrialReturns 拒绝
    other = tmp_path / "other.npz"
    with pytest.raises(CalibrationError):
        write_trial_returns(other, {"x": 1})  # type: ignore[arg-type]
    assert not other.exists()

    # 写入失败 → tmp 清理 + 原异常上抛（OSError 不包装为 CalibrationError；Step 10 P3-5）
    import core.calibration as cal_module

    def _boom(*args, **kwargs):
        raise OSError("disk-full")

    monkeypatch.setattr(cal_module.np, "savez_compressed", _boom)
    fail_target = tmp_path / "fail.npz"
    with pytest.raises(OSError, match="disk-full"):
        write_trial_returns(fail_target, tr)
    monkeypatch.undo()
    assert not fail_target.exists()
    assert not (tmp_path / "fail.npz.tmp").exists()


# ---------------------------------------------------------------- T-11
def test_t11_sidecar_corrupt_errors(tmp_path: Path) -> None:
    """T-11 sidecar 读取/损坏错误：缺文件/缺键/多键/schema/形状/非有限/object → 规定异常。"""
    tr = _sample_returns()
    with pytest.raises(FileNotFoundError):
        read_trial_returns(tmp_path / "missing.npz")

    dates_arr = tr.dates.to_numpy(dtype="datetime64[ns]")
    base = dict(
        schema_version=np.array(1, dtype=np.int64),
        search_id=np.array("sid", dtype=str),
        param_ids=np.array(["p1", "p2"], dtype=str),
        dates=dates_arr,
        values=np.array(tr.values, dtype=np.float64),
    )

    # 缺键
    p_missing = tmp_path / "missing_key.npz"
    partial = {k: v for k, v in base.items() if k != "values"}
    np.savez_compressed(p_missing, **partial)
    with pytest.raises(CalibrationError, match="键集"):
        read_trial_returns(p_missing)

    # 多键
    p_extra = tmp_path / "extra_key.npz"
    np.savez_compressed(p_extra, **base, extra=np.array([1], dtype=np.int64))
    with pytest.raises(CalibrationError, match="键集"):
        read_trial_returns(p_extra)

    # schema_version 错误
    p_schema = tmp_path / "bad_schema.npz"
    bad_schema = dict(base, schema_version=np.array(2, dtype=np.int64))
    np.savez_compressed(p_schema, **bad_schema)
    with pytest.raises(CalibrationError, match="schema_version"):
        read_trial_returns(p_schema)

    # 形状错（param_ids 1 个 vs values 2 行）
    p_shape = tmp_path / "bad_shape.npz"
    bad_shape = dict(base, param_ids=np.array(["p1"], dtype=str))
    np.savez_compressed(p_shape, **bad_shape)
    with pytest.raises(CalibrationError):
        read_trial_returns(p_shape)

    # 非有限 values
    p_nan = tmp_path / "nan_values.npz"
    nan_values = np.array(tr.values, dtype=np.float64)
    nan_values[0, 0] = np.nan
    np.savez_compressed(p_nan, **dict(base, values=nan_values))
    with pytest.raises(CalibrationError):
        read_trial_returns(p_nan)

    # object 数组（allow_pickle=False 报错 → 包装 CalibrationError，消息含路径）
    p_obj = tmp_path / "object.npz"
    obj = np.empty(2, dtype=object)
    obj[0], obj[1] = "p1", "p2"
    np.savez_compressed(p_obj, **dict(base, param_ids=obj))
    with pytest.raises(CalibrationError) as excinfo:
        read_trial_returns(p_obj)
    assert str(p_obj) in str(excinfo.value)

    # 读侧强制存储 dtype（Step 10 P3-1）：非 int64 schema / 非 datetime64[ns] dates / 非 float64 values 拒绝
    for label, override in (
        ("schema_int32", {"schema_version": np.array(1, dtype=np.int32)}),
        ("dates_s", {"dates": tr.dates.to_numpy(dtype="datetime64[s]")}),
        ("values_int64", {"values": np.asarray(tr.values, dtype=np.int64)}),
        ("values_float32", {"values": np.asarray(tr.values, dtype=np.float32)}),
        ("values_bool", {"values": np.asarray(tr.values) > 0}),
    ):
        p_strict = tmp_path / f"strict_{label}.npz"
        np.savez_compressed(p_strict, **dict(base, **override))
        with pytest.raises(CalibrationError):
            read_trial_returns(p_strict)


# ---------------------------------------------------------------- T-12
def test_t12_engine_opt_in_sidecar(tmp_path: Path) -> None:
    """T-12 engine opt-in 集成：sidecar 可读/行=有效 trial/列=期数/旧产物键集不变/默认无 sidecar。"""
    _write_fixture(tmp_path)
    ledger_on = tmp_path / "ledger-on"
    batch = BatchBacktestEngine(_cfg(tmp_path))
    results = batch.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-p064c-on", ledger_dir=ledger_on, persist_returns=True),
    )
    assert batch.last_search.status == "completed"
    assert (batch.last_search.n_attempts, batch.last_search.n_trials) == (2, 2)

    sidecar = ledger_on / RETURNS_SIDECAR
    assert sidecar.is_file()
    payload = read_trial_returns(sidecar)
    assert payload.search_id == "sid-p064c-on"
    assert payload.param_ids == ("target_count=1", "target_count=2")
    assert payload.values.shape == (2, len(DATES) - 1)
    assert payload.values.dtype == np.float64 and np.all(np.isfinite(payload.values))
    assert len(payload.dates) == payload.values.shape[1] == len(DATES) - 1

    # 旧 JSONL 12 键 / CSV 9 列 / summary 9 键不变
    recs = _records(ledger_on)
    assert len(recs) == 2
    for rec in recs:
        assert set(rec) == JSONL_KEYS
        assert rec["status"] == "success"
    with (ledger_on / LEDGER_CSV).open(encoding="utf-8", newline="") as handle:
        header = next(csv.reader(handle))
    assert header == CSV_FIELDS
    summary_payload = _summary(ledger_on)
    assert set(summary_payload) == SUMMARY_KEYS
    assert "returns" not in summary_payload and "sidecar" not in summary_payload
    # results / additional_info["trials"] / last_search 字段不变
    for pid, res in results.items():
        assert set(res) == RESULTS_KEYS
        assert set(res["additional_info"]["trials"]) == ADDITIONAL_TRIALS_KEYS
    assert list(SearchSummary.__dataclass_fields__) == SEARCH_SUMMARY_FIELDS

    # 同夹具默认 SearchOptions()：不写 sidecar 且旧产物一致
    ledger_off = tmp_path / "ledger-off"
    batch_off = BatchBacktestEngine(_cfg(tmp_path))
    batch_off.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-p064c-off", ledger_dir=ledger_off),
    )
    assert not (ledger_off / RETURNS_SIDECAR).exists()
    assert not list(ledger_off.glob("*.npz"))
    recs_off = _records(ledger_off)
    assert [r["param_id"] for r in recs_off] == [r["param_id"] for r in recs]
    assert [set(r) for r in recs_off] == [set(r) for r in recs]
    assert set(_summary(ledger_off)) == SUMMARY_KEYS
    with (ledger_off / LEDGER_CSV).open(encoding="utf-8", newline="") as handle:
        assert next(csv.reader(handle)) == CSV_FIELDS


# ---------------------------------------------------------------- T-13
def test_t13_engine_failed_trial_excluded_and_zero_valid(tmp_path: Path, monkeypatch) -> None:
    """T-13 engine 失败 trial 不进 sidecar；n_trials==0 无 sidecar；persist_returns 非 bool → ValueError。"""
    _write_fixture(tmp_path)
    original_run = BacktestEngineV2.run

    def fake_run(self):
        if self.cfg.optimizer.target_count == 2:
            raise ValueError("boom-t13")
        return original_run(self)

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run)
    ledger_mix = tmp_path / "ledger-mix"
    batch = BatchBacktestEngine(_cfg(tmp_path))
    batch.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-mix", ledger_dir=ledger_mix, persist_returns=True),
    )
    assert (batch.last_search.n_attempts, batch.last_search.n_trials) == (2, 1)
    payload = read_trial_returns(ledger_mix / RETURNS_SIDECAR)
    assert payload.param_ids == ("target_count=1",)
    assert payload.values.shape == (1, len(DATES) - 1)
    recs = {r["param_id"]: r for r in _records(ledger_mix)}
    assert recs["target_count=2"]["status"] == "failed"
    assert recs["target_count=2"]["error_kind"] == "exception"
    assert set(recs["target_count=2"]) == JSONL_KEYS
    monkeypatch.undo()

    # 全部失败 → n_trials == 0 → 不生成 returns.npz，summary skipped_no_valid_trials
    def fake_run_all_fail(self):
        raise RuntimeError("all-fail-t13")

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run_all_fail)
    ledger_zero = tmp_path / "ledger-zero"
    batch_zero = BatchBacktestEngine(_cfg(tmp_path, out="out-zero"))
    batch_zero.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-zero", ledger_dir=ledger_zero, persist_returns=True),
    )
    assert batch_zero.last_search.status == "skipped_no_valid_trials"
    assert batch_zero.last_search.n_trials == 0
    assert not (ledger_zero / RETURNS_SIDECAR).exists()
    assert _summary(ledger_zero)["status"] == "skipped_no_valid_trials"
    monkeypatch.undo()

    # SearchOptions(persist_returns="yes") → ValueError；位置参数兼容（末尾字段）
    with pytest.raises(ValueError, match="persist_returns"):
        SearchOptions(persist_returns="yes")  # type: ignore[arg-type]
    opts_pos = SearchOptions("sid-pos", Path("ledger-pos"), False, "pfx", False, None, None)
    assert opts_pos.search_id == "sid-pos"
    assert opts_pos.ledger_dir == Path("ledger-pos")
    assert opts_pos.isolate_outputs is False
    assert opts_pos.prefix == "pfx"
    assert opts_pos.resume is False
    assert opts_pos.provenance is None and opts_pos.prereg_path is None
    assert opts_pos.persist_returns is False


# ---------------------------------------------------------------- T-14
def test_t14_engine_sidecar_failure_wraps_runtime_error(tmp_path: Path, monkeypatch) -> None:
    """T-14 engine sidecar 失败包装 RuntimeError 固定前缀；无 sidecar/summary，jsonl 残留；默认关闭零分派。"""
    _write_fixture(tmp_path)
    for exc in (OSError("disk-full"), CalibrationError("bad-sidecar")):
        tag = type(exc).__name__
        ledger = tmp_path / f"ledger-{tag}"
        calls = {"n": 0}

        def boom(path, returns, _exc=exc, _calls=calls):
            _calls["n"] += 1
            raise _exc

        monkeypatch.setattr(batch_engine, "write_trial_returns", boom)
        batch = BatchBacktestEngine(_cfg(tmp_path, out=f"out-{tag}"))
        with pytest.raises(RuntimeError) as excinfo:
            batch.run_param_grid(
                {"target_count": [1]},
                search=SearchOptions(
                    search_id=f"sid-{tag}", ledger_dir=ledger, persist_returns=True
                ),
            )
        assert SIDECAR_FAIL_PREFIX in str(excinfo.value)
        assert calls["n"] == 1
        assert not (ledger / RETURNS_SIDECAR).exists()
        assert not (ledger / LEDGER_SUMMARY).exists()
        assert (ledger / LEDGER_JSONL).is_file()
        assert len(_records(ledger)) == 1
        monkeypatch.undo()

    # 默认关闭路径不调用分派
    calls = {"n": 0}

    def never_called(path, returns):
        calls["n"] += 1
        raise AssertionError("默认 persist_returns=False 不应调用 write_trial_returns")

    monkeypatch.setattr(batch_engine, "write_trial_returns", never_called)
    ledger_off = tmp_path / "ledger-off"
    BatchBacktestEngine(_cfg(tmp_path, out="out-off")).run_param_grid(
        {"target_count": [1]},
        search=SearchOptions(search_id="sid-off", ledger_dir=ledger_off),
    )
    assert calls["n"] == 0
    assert not (ledger_off / RETURNS_SIDECAR).exists()
    assert _summary(ledger_off)["status"] == "completed"
