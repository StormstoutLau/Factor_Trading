"""U-P051b-8：trials 登记 + 多重检验校正（16 例，T-1..T-16）。

红→绿（F5）：S1 仅落本文件 → collection error（``core.trials`` 不存在）；
S2 落 ``core/trials.py`` → 纯函数用例绿；S3a 落 C-2..C-5 → 16 passed。

口径锚点（DESIGN §3.1 / IMPL §3 C-1）：
- 全部量为 **per-period（非年化）**，与 ``METRICS_METHOD.sharpe_ratio`` 同名不同量级；
- 试验 σ 用 **ddof=0**（试验集合为穷举），``per_period_sharpe`` 内部用 ddof=1；
- 峰度 = **Pearson**（``fisher=False``，正态 = 3）；
- ``SR0`` 在 DSR 调用级恒用 ``mu = 0.0``；
- ``n_attempts == 1``（真无搜索）才免水印；``n_attempts >= 2`` 且 ``n_trials == 1`` → 保留水印。
"""

from __future__ import annotations

import ast
import inspect
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest
from scipy.stats import kurtosis, norm, skew

from core.trials import (
    EULER_MASCHERONI,
    MIN_PSR_OBSERVATIONS,
    TRIALS_METHOD,
    TrialsContext,
    TrialsResult,
    deflated_sharpe_ratio,
    evaluate_trials,
    expected_max_sharpe_ratio,
    per_period_sharpe,
    probabilistic_sharpe_ratio,
    snapshot_returns,
)

import core.trials as trials_mod
from _synth_fixture import write_factor, write_price_fixture
from core.analytics import PerformanceAnalyzer, generate_report
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.metrics import METRICS_METHOD, compute_metrics
from core.tracker import PortfolioSnapshot
from core.validation import build_validation_declaration

ENGINE_DATES = pd.bdate_range("2024-01-02", periods=20)
ENGINE_CODES = [f"00000{i}" for i in range(1, 5)]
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
DECLARATION_MULTIPLE_TESTING_KEYS = {
    "corrected",
    "n_trials",
    "n_attempts",
    "method",
    "dsr",
    "search_id",
}
ADDITIONAL_TRIALS_KEYS = DECLARATION_MULTIPLE_TESTING_KEYS | {"sr0"}

# G9 手算对拍锚点（独立计算路径：statistics.NormalDist.inv_cdf，非 scipy）：
#   N=2,    sigma=0.05 -> 0.025987767214029695
#   N=10,   sigma=0.05 -> 0.0787299150672875
#   N=1000, sigma=0.05 -> 0.16275607568263617
SR0_ANCHORS = {
    2: 0.025987767214029695,
    10: 0.0787299150672875,
    1000: 0.16275607568263617,
}
# per-period 与年化 Sharpe 的量级差锚点（同一组日收益）：
PER_PERIOD_SHARPE_ANCHOR = 0.16054720588498508
ANNUAL_SHARPE_ANCHOR = 2.9810843151649085
# 方差调整为非正的闭式小样本（var_adj = -0.04231525530063034）
NON_POSITIVE_VARIANCE_SAMPLE = [27.0941920801759, 0.781443053885405, 0.8311844526649818]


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


def _returns(seed: int = 20261215, n: int = 120, mean: float = 0.001) -> np.ndarray:
    return np.random.default_rng(seed).normal(mean, 0.01, n)


def _write_engine_fixture(tmp_path) -> None:
    rng = np.random.default_rng(20261215)
    prices = 10.0 * np.cumprod(
        1.0 + rng.normal(0.0, 0.01, (len(ENGINE_DATES), len(ENGINE_CODES))), axis=0
    )
    write_price_fixture(tmp_path, ENGINE_DATES, ENGINE_CODES, prices)
    write_factor(tmp_path, "factor_value", prices.tolist(), ENGINE_DATES, ENGINE_CODES)


def _engine_config(tmp_path, **extra) -> BacktestConfig:
    return BacktestConfig(
        data_dir=tmp_path,
        output_dir=tmp_path / "out",
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
        **extra,
    )


def _run_engine(tmp_path, **extra):
    _write_engine_fixture(tmp_path)
    engine = BacktestEngineV2(_engine_config(tmp_path, **extra))
    engine.setup()
    return engine, engine.run()


def _hand_sr0(n_trials: float, sigma: float, mu: float = 0.0) -> float:
    nd = NormalDist()
    return mu + sigma * (
        (1 - EULER_MASCHERONI) * nd.inv_cdf(1 - 1 / n_trials)
        + EULER_MASCHERONI * nd.inv_cdf(1 - 1 / (n_trials * math.e))
    )


def _hand_psr(returns, *, benchmark: float = 0.0, rf: float = 0.0, fisher: bool = False) -> float:
    arr = np.asarray(returns, dtype=float)
    arr = arr[np.isfinite(arr)]
    sd = float(np.std(arr, ddof=1))
    sr = (float(np.mean(arr)) - rf) / sd
    g3 = float(skew(arr, bias=False))
    g4 = float(kurtosis(arr, fisher=fisher, bias=False))
    var_adj = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr * sr
    if not np.isfinite(var_adj) or var_adj <= 0:
        return float("nan")
    return float(norm.cdf((sr - benchmark) * math.sqrt(arr.size - 1) / math.sqrt(var_adj)))


def test_t01_expected_max_sharpe_ratio_matches_hand_formula():
    """SR0 = mu + sigma*[(1-g)*Zinv(1-1/N) + g*Zinv(1-1/(N*e))]（T-1 / G9）。"""
    for n_trials, anchor in SR0_ANCHORS.items():
        assert expected_max_sharpe_ratio(n_trials, 0.05) == pytest.approx(
            _hand_sr0(n_trials, 0.05), rel=1e-12
        )
        assert expected_max_sharpe_ratio(n_trials, 0.05) == pytest.approx(anchor, rel=1e-12)

    # 有效试验数可为小数（A2）
    assert expected_max_sharpe_ratio(2.5, 0.05) == pytest.approx(_hand_sr0(2.5, 0.05), rel=1e-12)
    # mu 参与 SR0（DSR 调用级恒传 0.0，见 T-6）
    assert expected_max_sharpe_ratio(10, 0.05, 0.01) == pytest.approx(
        _hand_sr0(10, 0.05, 0.01), rel=1e-12
    )


def test_t02_degenerate_cases_and_guards():
    """N=1 / sigma=0 退化返回 mu；守卫必须先于公式求值（T-2 / INV-4）。"""
    assert expected_max_sharpe_ratio(1, 0.0) == 0.0
    assert expected_max_sharpe_ratio(1, 0.5) == 0.0  # 无守卫时 Zinv(0) = -inf
    assert expected_max_sharpe_ratio(1, 0.5, 0.3) == 0.3
    assert expected_max_sharpe_ratio(5, 0.0, 0.2) == 0.2

    for n_trials in (0.5, 0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            expected_max_sharpe_ratio(n_trials, 0.05)
    for sigma in (-1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            expected_max_sharpe_ratio(10, sigma)
    with pytest.raises(ValueError):
        expected_max_sharpe_ratio(10, 0.05, float("nan"))


def test_t03_per_period_sharpe_caliber():
    """ddof=1 的 per-period 口径；与 METRICS_METHOD.sharpe_ratio 显式不等（T-3 / INV-6）。"""
    r = np.random.default_rng(20261215).normal(0.001, 0.01, 252)
    rf_per_period = 0.03 / 252
    expected = (float(np.mean(r)) - rf_per_period) / float(np.std(r, ddof=1))

    got = per_period_sharpe(r, risk_free_rate_per_period=rf_per_period)
    assert got == pytest.approx(expected, rel=1e-12)
    assert got == pytest.approx(PER_PERIOD_SHARPE_ANCHOR, rel=1e-12)

    nav = 1_000_000.0 * np.cumprod(1.0 + r)
    annual = compute_metrics(nav, risk_free_rate=0.03).sharpe_ratio
    assert annual == pytest.approx(ANNUAL_SHARPE_ANCHOR, rel=1e-12)
    assert abs(annual - got) > 1.0  # 同名不同量级：禁止复用年化口径

    assert math.isnan(per_period_sharpe(np.zeros(10), risk_free_rate_per_period=0.0))
    assert math.isnan(per_period_sharpe([0.01], risk_free_rate_per_period=0.0))
    assert math.isnan(per_period_sharpe([0.01, np.nan], risk_free_rate_per_period=0.0))


def test_t04_psr_direction_with_skew_and_kurtosis():
    """同 sr 下负偏度样本的 PSR 低于正态样本（T-4）。"""
    rng = np.random.default_rng(20261215)
    base = rng.normal(0.001, 0.01, 200)
    negative = base.copy()
    negative[0] = -0.12
    negative = (negative - negative.mean()) / negative.std(ddof=1) * base.std(ddof=1) + base.mean()

    sr_base = per_period_sharpe(base, risk_free_rate_per_period=0.0)
    sr_negative = per_period_sharpe(negative, risk_free_rate_per_period=0.0)
    assert sr_base == pytest.approx(sr_negative, rel=1e-12)

    psr_base = probabilistic_sharpe_ratio(base)
    psr_negative = probabilistic_sharpe_ratio(negative)
    assert 0.5 < psr_base <= 1.0
    assert psr_negative < psr_base


def test_t05_psr_no_fabrication_and_pearson_kurtosis():
    """T<3 / 无离散 / 非正方差调整 → NaN；Pearson kurtosis（正态=3）锁死（T-5 / INV-5）。"""
    # 样本均值取 0.0005（sr≈0.148）：sr 过大时 PSR 饱和到 1.0，Pearson / excess 两种
    # 峰度口径的差异会被 Φ 的尾部压到 1e-13 量级而无法区分（Step 9 实测：mean=0.005 时
    # gap 仅 2.59e-13）。
    r = np.random.default_rng(20261215).normal(0.0005, 0.01, 200)
    psr = probabilistic_sharpe_ratio(r)
    assert 0.0 <= psr <= 1.0

    g4 = float(kurtosis(r, fisher=False, bias=False))
    assert abs(g4 - 3.0) < 1.0  # Pearson 口径：正态样本 ≈ 3
    assert psr == pytest.approx(_hand_psr(r, fisher=False), rel=1e-12)
    assert abs(psr - _hand_psr(r, fisher=True)) > 1e-6  # 误用 excess 口径会漂移

    assert MIN_PSR_OBSERVATIONS == 3
    assert math.isfinite(probabilistic_sharpe_ratio([0.01, -0.01, 0.02]))
    assert math.isnan(probabilistic_sharpe_ratio([0.01, -0.01]))
    assert math.isnan(probabilistic_sharpe_ratio([0.01] * 20))
    assert math.isnan(probabilistic_sharpe_ratio(NON_POSITIVE_VARIANCE_SAMPLE))
    assert math.isnan(probabilistic_sharpe_ratio([0.01, np.nan, -0.01, np.inf]))


def test_t06_deflated_sharpe_ratio_identity_and_ddof_sensitivity():
    """DSR == PSR(SR0) 逐位；SR0 对 sigma 的 ddof 口径敏感（T-6）。"""
    r = _returns()
    trials = np.random.default_rng(20261215).normal(0.0, 0.02, 10)
    sigma_ddof0 = float(np.std(trials, ddof=0))
    sigma_ddof1 = float(np.std(trials, ddof=1))
    rf_per_period = 0.03 / 252

    sr0 = expected_max_sharpe_ratio(10, sigma_ddof0, 0.0)
    dsr = deflated_sharpe_ratio(
        r, n_trials=10, trial_sharpe_ratio_std=sigma_ddof0, risk_free_rate=rf_per_period
    )
    assert dsr == probabilistic_sharpe_ratio(
        r, benchmark_sharpe_ratio=sr0, risk_free_rate=rf_per_period
    )
    assert 0.0 <= dsr <= 1.0

    assert expected_max_sharpe_ratio(10, sigma_ddof1, 0.0) != sr0
    assert (
        deflated_sharpe_ratio(
            r, n_trials=10, trial_sharpe_ratio_std=sigma_ddof1, risk_free_rate=rf_per_period
        )
        != dsr
    )

    # 非有限输入 → NaN，不抛
    assert math.isnan(
        deflated_sharpe_ratio([0.01, -0.01], n_trials=10, trial_sharpe_ratio_std=sigma_ddof0)
    )


def test_t07_counts_and_guards():
    """n_attempts（含失败）与 n_trials（有效）分离；非法即 ValueError（T-7 / INV-3 / INV-12）。"""
    r = _returns()

    result = evaluate_trials(r, TrialsContext("s-7", 20, 5, 0.0, 0.02), risk_free_rate_annual=0.03)
    assert isinstance(result, TrialsResult)
    assert (result.n_attempts, result.n_trials) == (20, 5)
    assert result.method == "dsr" and result.corrected is True

    # n_attempts == n_trials 亦合法
    assert evaluate_trials(
        r, TrialsContext("s", 5, 5, 0.0, 0.02), risk_free_rate_annual=0.03
    ).corrected

    with pytest.raises(ValueError):
        evaluate_trials(r, TrialsContext("s", 20, 21, 0.0, 0.02), risk_free_rate_annual=0.03)
    with pytest.raises(ValueError):
        evaluate_trials(r, TrialsContext("s", 20, -1, 0.0, 0.02), risk_free_rate_annual=0.03)
    with pytest.raises(ValueError):
        evaluate_trials(r, TrialsContext("s", 20, 5, 0.0, -0.01), risk_free_rate_annual=0.03)
    with pytest.raises(ValueError):
        evaluate_trials(r, TrialsContext("", 20, 5, 0.0, 0.02), risk_free_rate_annual=0.03)
    with pytest.raises(ValueError):
        evaluate_trials(r, TrialsContext("s", 20, 5, 0.0, 0.02, 0), risk_free_rate_annual=0.03)
    with pytest.raises(ValueError):
        evaluate_trials(r, TrialsContext("s", 0, 0, 0.0, 0.0), risk_free_rate_annual=0.03)

    # 判定表第 6 行：有效试验数为 0 → fail-safe，不抛
    zero = evaluate_trials(r, TrialsContext("s", 20, 0, 0.0, 0.0), risk_free_rate_annual=0.03)
    assert (zero.n_trials, zero.sr0, zero.dsr, zero.method, zero.corrected) == (
        0,
        None,
        None,
        None,
        False,
    )

    # 判定表第 1 行：未登记 → 全 None
    unregistered = evaluate_trials(r, None, risk_free_rate_annual=0.03)
    assert unregistered == TrialsResult(None, None, None, None, None, None, False)


def test_t08_single_run_versus_insufficient_trials():
    """n_attempts == 1 才免水印；n_attempts >= 2 且 n_trials == 1 → 保留水印（T-8 / D-12）。"""
    r = _returns()

    single = evaluate_trials(r, TrialsContext("s-8a", 1, 1, 0.0, 0.0), risk_free_rate_annual=0.03)
    assert single.method == "none_single_trial"
    assert single.corrected is True
    assert single.n_attempts == 1 and single.sr0 == 0.0
    assert math.isfinite(single.dsr)

    insufficient = evaluate_trials(
        r, TrialsContext("s-8b", 20, 1, 0.0, 0.02), risk_free_rate_annual=0.03
    )
    assert insufficient.method == "insufficient_trials"
    assert insufficient.corrected is False
    assert (insufficient.n_trials, insufficient.sr0, insufficient.dsr) == (1, None, None)


def test_t09_deflated_sharpe_ratio_not_fabricated():
    """T<3 样本 + n_trials=10 → dsr 为 NaN 且 corrected=False（T-9 / INV-5 / INV-11）。"""
    result = evaluate_trials(
        [0.01, -0.01], TrialsContext("s-9", 20, 10, 0.0, 0.02), risk_free_rate_annual=0.03
    )
    assert math.isnan(result.dsr)
    assert result.corrected is False
    assert result.method == "dsr"
    assert result.sr0 is not None


def test_t10_engine_without_trials_keeps_baseline(tmp_path):
    """无 trials 上下文 = 零新增行为（T-10 / INV-1）。"""
    _, results = _run_engine(tmp_path)
    additional = results["additional_info"]

    assert "trials" not in additional
    assert additional["validation_declaration"]["multiple_testing"] == {
        "corrected": False,
        "n_trials": None,
        "n_attempts": None,
        "method": None,
        "dsr": None,
        "search_id": None,
    }
    text = (tmp_path / "out" / "performance_report.txt").read_text(encoding="utf-8")
    csv_text = (tmp_path / "out" / "performance_metrics.csv").read_text(encoding="utf-8-sig")
    # 注意：水印 banner 的限制文案本身含「多重检验校正仅覆盖 DSR…」，故按**节标题行 / 字段名**判定
    assert "多重检验校正\n" not in text
    assert "有效试验数" not in text
    assert "多重检验校正," not in csv_text
    assert "有效试验数" not in csv_text


def test_t11_engine_with_trials_reports_correction(tmp_path):
    """登记 trials 的 run：7 键汇总 + 声明 corrected=True + 水印归零（T-11 / INV-2）。"""
    _write_engine_fixture(tmp_path)
    cfg = BacktestConfig.create_from_dict(
        {
            "data_dir": tmp_path,
            "output_dir": tmp_path / "out",
            "factor_files": ["factor_value.pkl"],
            "optimizer": OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
            "rebalance": RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
            "initial_capital": 1_000_000.0,
            "trials": {
                "search_id": "search-11",
                "n_attempts": 50,
                "n_trials": 30,
                "trial_sharpe_ratio_mean": 0.0,
                "trial_sharpe_ratio_std": 0.02,
            },
        }
    )
    assert isinstance(cfg.trials, TrialsContext)  # C-5 create_from_dict 分支

    # Step 10 审计 P2-1：σ 缺失必须显式失败，不得静默默认 0.0（否则落入 no_dispersion
    # 分支并宣称 corrected=True，违反「不静默降级」）
    with pytest.raises(ValueError, match="trial_sharpe_ratio_std"):
        BacktestConfig.create_from_dict(
            {
                "trials": {"search_id": "search-11", "n_attempts": 50, "n_trials": 30},
            }
        )

    engine = BacktestEngineV2(cfg)
    engine.setup()
    additional = engine.run()["additional_info"]

    assert set(additional["trials"]) == ADDITIONAL_TRIALS_KEYS
    assert additional["trials"]["search_id"] == "search-11"
    assert additional["trials"]["method"] == "dsr"
    assert additional["trials"]["corrected"] is True

    declaration = additional["validation_declaration"]["multiple_testing"]
    assert set(declaration) == DECLARATION_MULTIPLE_TESTING_KEYS
    assert declaration["corrected"] is True
    assert declaration["n_trials"] == 30 and declaration["n_attempts"] == 50
    assert declaration["method"] == "dsr" and declaration["search_id"] == "search-11"

    watermark = additional["research_watermark"]
    assert watermark["required"] is False
    assert watermark["reasons"] == []
    assert watermark["text"] is None


def test_t12_engine_fail_open_guard(tmp_path):
    """n_attempts=20 / n_trials=1 → insufficient_trials + 水印保留（T-12 / INV-11）。"""
    _, results = _run_engine(tmp_path, trials=TrialsContext("search-12", 20, 1, 0.0, 0.02))
    additional = results["additional_info"]

    assert additional["trials"]["method"] == "insufficient_trials"
    assert additional["trials"]["corrected"] is False
    assert additional["validation_declaration"]["multiple_testing"]["corrected"] is False

    watermark = additional["research_watermark"]
    assert watermark["required"] is True
    assert watermark["reasons"] == ["multiple_testing_unsupported"]


def test_t13_report_section_only_when_corrected(tmp_path):
    """corrected=True 才出现「多重检验」节；report_data 仍 4 键（T-13 / D-9）。"""
    with_dir = tmp_path / "with_trials"
    with_dir.mkdir()
    report_data = generate_report(
        _snapshots(),
        _empty_trades(),
        with_dir,
        trials_context=TrialsContext("search-13", 20, 10, 0.0, 0.02),
    )
    text = (with_dir / "performance_report.txt").read_text(encoding="utf-8")
    csv_text = (with_dir / "performance_metrics.csv").read_text(encoding="utf-8-sig")
    assert "多重检验校正\n" in text and "search-13" in text
    assert "有效试验数" in text
    assert "多重检验校正," in csv_text and "search-13" in csv_text
    assert "有效试验数" in csv_text
    assert set(report_data) == {"metrics", "charts", "reports", "research_watermark"}
    assert "dsr" not in report_data["metrics"]

    without_dir = tmp_path / "without_trials"
    without_dir.mkdir()
    generate_report(_snapshots(), _empty_trades(), without_dir)
    plain = (without_dir / "performance_report.txt").read_text(encoding="utf-8")
    assert "多重检验校正\n" not in plain
    assert "有效试验数" not in plain


def test_t14_derivation_points_consistent(tmp_path):
    """analytics 与 engine 同 ctx → 水印逐字一致；两侧同一 helper、同 T（T-14 / INV-7）。"""
    context = TrialsContext("search-14", 20, 10, 0.0, 0.02)
    engine, results = _run_engine(tmp_path, trials=context)
    additional = results["additional_info"]

    snapshots = engine.tracker.get_snapshots()
    returns = snapshot_returns(snapshots)
    expected = evaluate_trials(returns, context, risk_free_rate_annual=engine.cfg.risk_free_rate)

    assert additional["trials"]["dsr"] == expected.dsr
    assert additional["trials"]["sr0"] == expected.sr0
    assert additional["trials"]["method"] == expected.method
    # 同日重复快照去重（keep="last"）：引擎 20 个交易日产出 21 条快照 → 20 唯一日 → 19 期收益
    unique_dates = {snapshot.date for snapshot in snapshots}
    assert len(returns) == len(unique_dates) - 1
    assert len(returns) < len(snapshots)

    report_dir = tmp_path / "report"
    report_dir.mkdir()
    report_data = generate_report(
        snapshots,
        _empty_trades(),
        report_dir,
        risk_free_rate=engine.cfg.risk_free_rate,
        trials_context=context,
    )
    assert report_data["research_watermark"] == additional["research_watermark"]
    assert len(snapshot_returns(snapshots)) == len(returns)

    # Step 10 审计 P2-2：不只比 len——报告 txt 的 DSR 数值必须与引擎 additional_info 一致
    # （analytics 与 engine 同快照 → 同一 returns 序列 → 同一 DSR）
    report_text = (report_dir / "performance_report.txt").read_text(encoding="utf-8")
    assert f"偏差校正后 Sharpe 概率（DSR）: {additional['trials']['dsr']:.6f}" in report_text
    assert f"期望最大 Sharpe（SR₀）: {additional['trials']['sr0']:.6f}" in report_text


def test_t15_contract_locks_after_wiring():
    """契约锁：便捷 generate_report 6 参数 / 方法签名不变 / 声明 10 键 / 限制 5 条（T-15）。"""
    assert list(inspect.signature(generate_report).parameters) == [
        "snapshots",
        "trades_df",
        "output_dir",
        "risk_free_rate",
        "benchmark_returns",
        "trials_context",
    ]
    assert list(inspect.signature(PerformanceAnalyzer.generate_report).parameters) == [
        "self",
        "output_dir",
    ]
    assert set(METRICS_METHOD) == {
        "annualization_days",
        "risk_free_rate",
        "annual_return",
        "annual_volatility",
        "sharpe_ratio",
        "max_drawdown",
    }
    assert set(TRIALS_METHOD) == {
        "snapshot_returns",
        "per_period_risk_free_rate",
        "per_period_sharpe",
        "trial_sharpe_ratio_std",
        "expected_max_sharpe_ratio",
        "probabilistic_sharpe_ratio",
        "deflated_sharpe_ratio",
        "n_trials",
        "n_attempts",
    }

    declaration = build_validation_declaration(
        risk_free_rate=0.03, universe_report={}, execution_timing="next_open"
    )
    assert len(declaration) == 10
    assert len(declaration["known_limitations"]) == 5
    assert set(declaration["multiple_testing"]) == DECLARATION_MULTIPLE_TESTING_KEYS


def test_t16_pure_function_core_and_zero_new_dependency():
    """core/trials.py 无 I/O、无全局写、无随机源；import 面不越界（T-16 / INV-9 / INV-10）。"""
    source = Path(trials_mod.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)

    banned_calls = {"open", "eval", "exec", "compile", "input", "__import__"}
    banned_attr_calls = {
        "to_csv",
        "to_pickle",
        "write_text",
        "write_bytes",
        "savefig",
        "read_text",
        "random",
    }
    for node in ast.walk(tree):
        assert not isinstance(node, (ast.Global, ast.Nonlocal, ast.AugAssign))
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                assert node.func.id not in banned_calls
            elif isinstance(node.func, ast.Attribute):
                assert node.func.attr not in banned_attr_calls

    allowed_modules = {
        "__future__",
        "dataclasses",
        "typing",
        "numpy",
        "pandas",
        "scipy.stats",
        "core.metrics",
    }
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    assert imported <= allowed_modules

    for keyword in ("open(", "socket", "requests", "urllib", "subprocess", "shutil"):
        assert keyword not in source
