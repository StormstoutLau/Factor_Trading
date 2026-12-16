"""P-064b 测试文件 A：嵌套 walk-forward 增量（T-1..T-16）。

对应 docs/IMPL_p064b_nested_walk_forward.md §5 / docs/DESIGN_p064b_nested_walk_forward.md §7。
所有夹具均使用 tmp_path / 内存合成数据，不读仓内 ``data/``。
"""

from __future__ import annotations

import json
import math
import statistics
from types import SimpleNamespace
from typing import Any

import numpy as np
import pandas as pd
import pytest

import core.nested_walk_forward as nwf
from core.metrics import MetricsResult, compute_metrics
from core.nested_walk_forward import (
    DEFAULT_ROBUST_WEIGHTS,
    BacktestFoldEvaluator,
    EvidenceKind,
    FoldEvaluation,
    FoldEvidence,
    FoldSkip,
    NestedReport,
    NestedWalkForwardError,
    PurgedWalkForwardSplitter,
    PurgedWalkForwardWindow,
    ReleaseDecision,
    ReleaseGateCriteria,
    ReleaseGateInput,
    evaluate_release_gate,
    robust_score,
    run_nested_walk_forward,
)
from core.oos import run_engine, run_engine_with_trades
from core.strategy import StrategyMeta

from _synth_fixture import write_factor, write_price_fixture

STEADY_UP = [0.01, 0.002] * 30
VOLATILE_UP = [0.02, -0.01] * 30
HIGH_TOTAL_LOW_SHARPE = [0.04, -0.02] * 30
POSITIVE_TOTAL_NEG_SHARPE = [0.05, -0.0475] * 30
BIG_LOSS = [0.002, -0.015] * 30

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


# ---------------------------------------------------------------------------
# 合成物料与辅助
# ---------------------------------------------------------------------------


def _metrics(
    total_return: float = 0.1,
    sharpe_ratio: float = 1.0,
    max_drawdown: float = 0.05,
) -> MetricsResult:
    return MetricsResult(
        total_return=total_return,
        annual_return=0.2,
        annual_volatility=0.15,
        sharpe_ratio=sharpe_ratio,
        max_drawdown=max_drawdown,
        final_value=1_100_000.0,
        n_periods=20,
        risk_free_rate=0.03,
    )


def _pv_from_returns(returns: list[float], start: float = 100.0) -> pd.Series:
    values = [start]
    for item in returns:
        values.append(values[-1] * (1.0 + item))
    return pd.Series(values, dtype=float)


def _key(cid: str, window: PurgedWalkForwardWindow) -> tuple[str, pd.Timestamp, pd.Timestamp]:
    return (cid, window.test_start, window.test_end)


def _trades_df(dates: list[pd.Timestamp]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": dates,
            "stock": ["A"] * len(dates),
            "side": ["BUY"] * len(dates),
            "quantity": [100] * len(dates),
            "price": [10.0] * len(dates),
            "amount": [1000.0] * len(dates),
            "cost": [1.0] * len(dates),
            "net_amount": [999.0] * len(dates),
        }
    )


def _irregular_dates(n: int, start: str = "2022-01-03") -> pd.DatetimeIndex:
    gaps = [1, 1, 2, 1, 3, 1, 2, 4]
    stamps = [pd.Timestamp(start)]
    for i in range(1, n):
        stamps.append(stamps[-1] + pd.Timedelta(days=gaps[(i - 1) % len(gaps)]))
    return pd.DatetimeIndex(stamps)


class _FakeDM:
    """T-13 用最小 dm 替身（覆盖 views_from_data 所需属性）。"""

    def __init__(self, dates: pd.DatetimeIndex, codes: list[str], close: pd.DataFrame):
        self.trade_dates = pd.DatetimeIndex(dates)
        self.stock_codes = list(codes)
        self._close = close
        self.returns = close.pct_change().fillna(0.0)

    def get_adj_price(self, field: str, adj: str = "raw") -> pd.DataFrame:
        return self._close

    def get_data_info(self) -> dict[str, Any]:
        return {}


class _TradableEqualStrategy:
    """按 view.tradable 掩码等权（不消费 history）。"""

    def __init__(self, strategy_id: str = "tradable_equal") -> None:
        self._meta = StrategyMeta(
            strategy_id=strategy_id, version="1.0.0", param_schema={}, code_hash="testing"
        )

    @property
    def meta(self) -> StrategyMeta:
        return self._meta

    def generate_signals(self, view: Any, state: Any) -> pd.Series:
        codes = [str(code) for code in view.tradable.index if bool(view.tradable.loc[code])]
        if not codes:
            return pd.Series(dtype=float)
        weight = 1.0 / len(codes)
        return pd.Series({code: weight for code in codes}, dtype=float)


class _FixedUniverseStrategy:
    """对给定代码集合等权。"""

    def __init__(self, codes: list[str], strategy_id: str = "fixed_universe") -> None:
        self._codes = [str(code) for code in codes]
        self._meta = StrategyMeta(
            strategy_id=strategy_id, version="1.0.0", param_schema={}, code_hash="testing"
        )

    @property
    def meta(self) -> StrategyMeta:
        return self._meta

    def generate_signals(self, view: Any, state: Any) -> pd.Series:
        codes = [str(code) for code in view.signal.index if str(code) in self._codes]
        if not codes:
            return pd.Series(dtype=float)
        weight = 1.0 / len(codes)
        return pd.Series({code: weight for code in codes}, dtype=float)


class _FixedSplitter(PurgedWalkForwardSplitter):
    """T-11 用：返回预设 window 列表（含越界/泄漏窗口）。"""

    def __init__(
        self,
        dates: pd.DatetimeIndex,
        fixed_windows: list[PurgedWalkForwardWindow],
    ) -> None:
        super().__init__(dates, train_size=1, test_size=1, purge_gap=0, embargo=0)
        self._fixed_windows = tuple(fixed_windows)

    def split(self) -> Any:
        return iter(self._fixed_windows)


def _build_engine_dm(
    root: Any,
    dates: pd.DatetimeIndex,
    codes: list[str],
    close: np.ndarray,
) -> Any:
    """用合成夹具构造真实合成 dm（不读仓内 data/）。"""
    from core.config import (
        BacktestConfig,
        CostConfig,
        FactorConfig,
        OptimizerConfig,
        RebalanceConfig,
        UniverseConfig,
    )
    from core.engine_v2 import BacktestEngineV2

    write_price_fixture(
        root, dates, codes, close, high_prices=close * 1.02, low_prices=close * 0.98
    )
    write_factor(root, "factor_value", np.ones((len(dates), len(codes))), dates, codes)
    (root / "out").mkdir(exist_ok=True)
    cfg = BacktestConfig(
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
        optimizer=OptimizerConfig(method="equal_weight", target_count=len(codes), max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="daily"),
        universe=UniverseConfig(
            exclude_na_factors=False, exclude_suspended=False, exclude_limit_up=False
        ),
        initial_capital=10_000_000.0,
        enable_pending_orders=False,
        write_manifest=False,
    )
    engine = BacktestEngineV2(cfg)
    engine.setup()
    return engine.dm


# ---------------------------------------------------------------------------
# T-1..T-6：splitter / robust_score / 证据 / 报告
# ---------------------------------------------------------------------------


def test_t1_splitter_geometry():
    dates = pd.bdate_range("2020-01-01", periods=300)
    splitter = PurgedWalkForwardSplitter(dates, train_size=60, test_size=20, purge_gap=5, embargo=5)
    windows = list(splitter.split())
    assert [w.window_index for w in windows] == [0, 1, 2]
    assert splitter.get_n_splits() == 3

    first = windows[0]
    assert first.train_start == dates[0]
    assert first.train_end == dates[59]
    assert first.test_start == dates[65]
    assert first.test_end == dates[84]
    assert list(first.train_dates) == list(dates[0:60])
    assert list(first.test_dates) == list(dates[65:85])

    for window in windows:
        train_end_idx = int(dates.get_loc(window.train_end))
        test_start_idx = int(dates.get_loc(window.test_start))
        assert test_start_idx - train_end_idx - 1 == 5
        assert len(window.train_dates) == 60
        assert len(window.test_dates) == 20

    for i, window in enumerate(windows):
        end_idx = int(dates.get_loc(window.test_end))
        for j, other in enumerate(windows):
            if i == j:
                continue
            assert set(window.test_dates).isdisjoint(set(other.train_dates))
            assert set(window.test_dates).isdisjoint(set(other.test_dates))
            if j == i + 1:
                next_start_idx = int(dates.get_loc(other.train_start))
                assert next_start_idx >= end_idx + 1 + 5

    got = splitter.get_window(1)
    assert got.window_index == 1
    assert list(got.test_dates) == list(windows[1].test_dates)


def test_t2_splitter_rejects_invalid_params():
    dates = pd.bdate_range("2024-01-01", periods=40)
    reversed_dates = dates[::-1]
    duplicated = pd.DatetimeIndex([dates[0], dates[1], dates[1], dates[2], dates[3]])

    with pytest.raises(NestedWalkForwardError):
        PurgedWalkForwardSplitter(reversed_dates, train_size=10, test_size=5)
    with pytest.raises(NestedWalkForwardError):
        PurgedWalkForwardSplitter(duplicated, train_size=1, test_size=1, purge_gap=0, embargo=0)

    for kwargs in (
        {"train_size": 0},
        {"train_size": -1},
        {"train_size": True},
        {"test_size": 0},
        {"test_size": -2},
        {"test_size": True},
        {"purge_gap": -1},
        {"purge_gap": True},
        {"embargo": -1},
        {"embargo": True},
        {"step_size": 0},
        {"step_size": True},
    ):
        params = {"train_size": 10, "test_size": 5, "purge_gap": 2, "embargo": 2}
        params.update(kwargs)
        with pytest.raises(NestedWalkForwardError):
            PurgedWalkForwardSplitter(dates, **params)

    with pytest.raises(NestedWalkForwardError):
        PurgedWalkForwardSplitter(
            dates, train_size=10, test_size=5, purge_gap=2, embargo=2, method="expanding"
        )
    with pytest.raises(NestedWalkForwardError):
        PurgedWalkForwardSplitter(
            dates, train_size=10, test_size=5, purge_gap=2, embargo=2, step_size=18
        )


def test_t3_splitter_defaults_tail_and_accessors():
    # 默认 252/63/5/5 → min_step = 325；400 日 → 1 窗
    long_dates = pd.bdate_range("2020-01-01", periods=400)
    default_splitter = PurgedWalkForwardSplitter(long_dates)
    default_windows = list(default_splitter.split())
    assert len(default_windows) == 1
    assert list(default_windows[0].train_dates) == list(long_dates[0:252])
    assert list(default_windows[0].test_dates) == list(long_dates[257:320])
    assert default_splitter.skipped_tail_count == 400 - 1 - 319
    assert default_splitter.tail_skip_reason == "tail_too_short"

    # 精确三组 n=84/85/90（train=60,test=20,purge=5,embargo=5，min_step=90）
    def make(n: int) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            pd.bdate_range("2023-01-02", periods=n),
            train_size=60,
            test_size=20,
            purge_gap=5,
            embargo=5,
        )

    s84 = make(84)
    assert len(list(s84.split())) == 0
    assert s84.get_n_splits() == 0
    assert s84.skipped_tail_count == 84
    assert s84.tail_skip_reason == "insufficient_dates"

    s85 = make(85)
    assert len(list(s85.split())) == 1
    assert s85.skipped_tail_count == 0
    assert s85.tail_skip_reason == ""

    s90 = make(90)
    assert len(list(s90.split())) == 1
    assert s90.skipped_tail_count == 5
    assert s90.tail_skip_reason == "tail_too_short"

    # 空日历
    empty = PurgedWalkForwardSplitter(pd.DatetimeIndex([]))
    assert list(empty.split()) == []
    assert empty.get_n_splits() == 0
    assert empty.skipped_tail_count == 0
    assert empty.tail_skip_reason == ""

    # get_window 越界（含负索引）
    assert s90.get_window(0).window_index == 0
    with pytest.raises(IndexError):
        s90.get_window(1)
    with pytest.raises(IndexError):
        s90.get_window(-1)
    with pytest.raises(IndexError):
        s84.get_window(0)


def test_t4_robust_score_formula_and_validation():
    assert DEFAULT_ROBUST_WEIGHTS == (0.6, 0.4)
    assert robust_score([1.0, 2.0, 3.0]) == pytest.approx(0.6 * 2.0 + 0.4 * 1.0)
    assert robust_score([1.0, 2.0, 3.0, 4.0]) == pytest.approx(0.6 * 2.5 + 0.4 * 1.0)
    assert robust_score([1.0, 3.0], weights=(0.5, 0.5)) == pytest.approx(1.5)
    assert robust_score([2.0]) == pytest.approx(2.0)
    assert robust_score([]) is None

    for bad_values in (
        [1.0, float("nan")],
        [float("inf")],
        [float("-inf")],
        [True, 1.0],
        ["1.0"],
    ):
        with pytest.raises(NestedWalkForwardError):
            robust_score(bad_values)  # type: ignore[arg-type]
    with pytest.raises(NestedWalkForwardError):
        robust_score(5)  # type: ignore[arg-type]

    for bad_weights in (
        (0.5,),
        (0.5, 0.5, 0.0),
        (-0.1, 1.1),
        (0.5, 0.6),
        (float("nan"), 1.0),
        (float("inf"), 1.0),
        (True, 0.0),
    ):
        with pytest.raises(NestedWalkForwardError):
            robust_score([1.0, 2.0], weights=bad_weights)  # type: ignore[arg-type]


def test_t5_fold_evidence_and_fold_skip_validation_and_serialization():
    evidence = FoldEvidence("selected", 0, "c1", _metrics(), 3, "", "2024-01-01", "2024-01-10")
    assert evidence.kind is EvidenceKind.SELECTED
    payload = evidence.to_dict()
    assert list(payload) == [
        "kind",
        "fold_index",
        "candidate_id",
        "metrics",
        "trades",
        "skipped_reason",
        "test_start",
        "test_end",
    ]
    assert payload["kind"] == "selected"
    assert payload["metrics"] is not None
    assert set(payload["metrics"]) == {
        "total_return",
        "annual_return",
        "annual_volatility",
        "sharpe_ratio",
        "max_drawdown",
        "final_value",
        "n_periods",
        "risk_free_rate",
    }
    assert payload["trades"] == 3

    skipped = FoldEvidence(
        EvidenceKind.CROSS,
        1,
        "c2",
        None,
        None,
        "window_too_short",
        "2024-02-01",
        "2024-02-10",
    )
    skipped_payload = skipped.to_dict()
    assert skipped_payload["kind"] == "cross"
    assert skipped_payload["metrics"] is None
    assert skipped_payload["trades"] is None
    assert skipped_payload["skipped_reason"] == "window_too_short"

    with pytest.raises(NestedWalkForwardError):
        FoldEvidence("bogus", 0, "c1")
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, -1, "c1", _metrics())
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, True, "c1", _metrics())  # type: ignore[arg-type]
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, 123, _metrics())  # type: ignore[arg-type]
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, "c1", "bad")  # type: ignore[arg-type]
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, "c1", _metrics(), -1)
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, "c1", _metrics(), True)
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, "c1", _metrics(), 1, "unexpected")
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, "c1", None, None, "")
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.CROSS, 0, "c2", None, 5, "window_too_short")
    with pytest.raises(NestedWalkForwardError):
        FoldEvidence(EvidenceKind.SELECTED, 0, "", _metrics())

    skip = FoldSkip(None, "insufficient_outer_windows")
    assert skip.to_dict() == {"fold_index": None, "reason": "insufficient_outer_windows"}
    assert FoldSkip(2, "window_too_short").to_dict() == {
        "fold_index": 2,
        "reason": "window_too_short",
    }
    with pytest.raises(NestedWalkForwardError):
        FoldSkip(-1, "x")
    with pytest.raises(NestedWalkForwardError):
        FoldSkip(0, "")
    with pytest.raises(NestedWalkForwardError):
        FoldSkip(0, 3)  # type: ignore[arg-type]


def test_t6_nested_report_derived_properties_and_serialization():
    evidences = (
        FoldEvidence(EvidenceKind.SELECTED, 0, "c1", _metrics(0.10, 1.5, 0.05), 10, "", "a", "b"),
        FoldEvidence(EvidenceKind.CROSS, 0, "c2", _metrics(0.02, 0.5, 0.10), 4, "", "a", "b"),
        FoldEvidence(EvidenceKind.SELECTED, 1, "c1", _metrics(0.05, 0.8, 0.04), 5, "", "c", "d"),
        FoldEvidence(EvidenceKind.SELECTED, 2, "c1", None, None, "window_too_short", "e", "f"),
        FoldEvidence(
            EvidenceKind.BENCHMARK, 0, "bench", _metrics(0.01, 0.2, 0.20), 1, "", "a", "b"
        ),
    )
    # 故意打乱 evidences 顺序验证 selected_evidences 排序
    report = NestedReport(
        evidences=(evidences[2], evidences[0], evidences[4], evidences[1], evidences[3]),
        aggregate=_metrics(0.15, 1.0, 0.08),
        robust_score=1.2,
        robust_weights=DEFAULT_ROBUST_WEIGHTS,
        total_trades=15,
        global_skips=(FoldSkip(None, "insufficient_outer_windows"),),
    )
    assert [e.fold_index for e in report.selected_evidences] == [0, 1, 2]
    assert report.valid_folds == 2
    assert report.positive_folds == 2
    assert report.positive_fold_ratio == pytest.approx(1.0)
    assert report.skipped_folds == (
        FoldSkip(2, "window_too_short"),
        FoldSkip(None, "insufficient_outer_windows"),
    )
    assert report.robust_weights == (0.6, 0.4)

    payload = report.to_dict()
    assert set(payload) == {
        "evidences",
        "aggregate",
        "robust_score",
        "robust_weights",
        "total_trades",
        "valid_folds",
        "positive_folds",
        "positive_fold_ratio",
        "skipped_folds",
    }
    assert payload["valid_folds"] == 2
    assert payload["positive_folds"] == 2
    assert payload["positive_fold_ratio"] == pytest.approx(1.0)
    assert payload["skipped_folds"] == [
        {"fold_index": 2, "reason": "window_too_short"},
        {"fold_index": None, "reason": "insufficient_outer_windows"},
    ]
    skipped_dicts = [e for e in payload["evidences"] if e["metrics"] is None]
    assert len(skipped_dicts) == 1
    assert skipped_dicts[0]["metrics"] is None
    assert skipped_dicts[0]["trades"] is None
    assert json.loads(json.dumps(payload, allow_nan=False)) == payload

    # gate 委托：默认 criteria min_trades=60 失败，仅 trades；自定义 min_trades=5 通过
    decision = report.evaluate_release_gate()
    assert decision.passed is False
    assert decision.reasons == ("trades",)
    custom = report.evaluate_release_gate(ReleaseGateCriteria(min_trades=5))
    assert custom.passed is True
    assert custom.reasons == ()

    # 空报告：valid=0 → ratio None；gate fail-closed
    empty_report = NestedReport(
        evidences=(),
        aggregate=None,
        robust_score=None,
        robust_weights=DEFAULT_ROBUST_WEIGHTS,
        total_trades=None,
    )
    assert empty_report.valid_folds == 0
    assert empty_report.positive_folds == 0
    assert empty_report.positive_fold_ratio is None
    assert empty_report.skipped_folds == ()
    empty_payload = empty_report.to_dict()
    assert empty_payload["positive_fold_ratio"] is None
    assert empty_payload["aggregate"] is None
    assert json.loads(json.dumps(empty_payload, allow_nan=False)) == empty_payload
    empty_decision = empty_report.evaluate_release_gate()
    assert empty_decision.passed is False
    assert empty_decision.reasons[:2] == ("valid_folds", "positive_fold_ratio")

    # 非有限 aggregate / robust_score：序列化与构造 fail loud
    bad_aggregate = NestedReport(
        evidences=(),
        aggregate=_metrics(float("nan"), 1.0, 0.05),
        robust_score=None,
        robust_weights=DEFAULT_ROBUST_WEIGHTS,
        total_trades=None,
    )
    with pytest.raises(NestedWalkForwardError):
        bad_aggregate.to_dict()
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=(),
            aggregate=None,
            robust_score=float("nan"),
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=None,
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=(),
            aggregate=None,
            robust_score=None,
            robust_weights=(0.5, 0.6),
            total_trades=None,
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=(),
            aggregate=None,
            robust_score=None,
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=-1,
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=[],  # type: ignore[arg-type]
            aggregate=None,
            robust_score=None,
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=None,
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=(),
            aggregate="bad",  # type: ignore[arg-type]
            robust_score=None,
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=None,
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=(),
            aggregate=None,
            robust_score=None,
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=True,
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=(),
            aggregate=None,
            robust_score=None,
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=None,
            global_skips=[FoldSkip(None, "x")],  # type: ignore[arg-type]
        )
    with pytest.raises(NestedWalkForwardError):
        NestedReport(
            evidences=("not-evidence",),  # type: ignore[arg-type]
            aggregate=None,
            robust_score=None,
            robust_weights=DEFAULT_ROBUST_WEIGHTS,
            total_trades=None,
        )
    finite_evidence = FoldEvidence(EvidenceKind.SELECTED, 0, "c1", _metrics(), 1, "", "a", "b")
    bad_metric_dict = FoldEvidence.__new__(FoldEvidence)
    object.__setattr__(bad_metric_dict, "kind", EvidenceKind.SELECTED)
    object.__setattr__(bad_metric_dict, "fold_index", 0)
    object.__setattr__(bad_metric_dict, "candidate_id", "c1")
    object.__setattr__(bad_metric_dict, "metrics", _metrics(float("inf"), 1.0, 0.05))
    object.__setattr__(bad_metric_dict, "trades", 1)
    object.__setattr__(bad_metric_dict, "skipped_reason", "")
    object.__setattr__(bad_metric_dict, "test_start", "a")
    object.__setattr__(bad_metric_dict, "test_end", "b")
    with pytest.raises(NestedWalkForwardError):
        bad_metric_dict.to_dict()
    assert finite_evidence.to_dict()["metrics"] is not None


# ---------------------------------------------------------------------------
# T-7..T-12：orchestrator
# ---------------------------------------------------------------------------


def test_t7_orchestrator_happy_path():
    m_steady = compute_metrics(_pv_from_returns(STEADY_UP).to_numpy())
    m_neg_sharpe = compute_metrics(_pv_from_returns(POSITIVE_TOTAL_NEG_SHARPE).to_numpy())
    m_volatile = compute_metrics(_pv_from_returns(VOLATILE_UP).to_numpy())
    assert m_steady.total_return > 0 and m_steady.sharpe_ratio > 0
    assert m_volatile.sharpe_ratio < m_steady.sharpe_ratio
    assert m_neg_sharpe.total_return > 0 and m_neg_sharpe.sharpe_ratio <= 0

    dates = pd.bdate_range("2024-01-01", periods=100)
    outer = PurgedWalkForwardSplitter(dates, train_size=30, test_size=10, purge_gap=2, embargo=2)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 2

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=8, test_size=4, purge_gap=1, embargo=1
        )

    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    assert all(len(windows) == 2 for windows in inner_windows)

    responses: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    for ow, iw_list in zip(outer_windows, inner_windows):
        for iw in iw_list:
            responses[_key("alpha", iw)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=4)
            responses[_key("beta", iw)] = FoldEvaluation(pv=_pv_from_returns(VOLATILE_UP), trades=2)

    responses[_key("alpha", outer_windows[0])] = FoldEvaluation(
        pv=_pv_from_returns(STEADY_UP), trades=4
    )
    responses[_key("alpha", outer_windows[1])] = FoldEvaluation(
        pv=_pv_from_returns(POSITIVE_TOTAL_NEG_SHARPE), trades=4
    )

    calls: list[tuple[str, pd.Timestamp, pd.Timestamp]] = []

    def evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        key = _key(cid, window)
        calls.append(key)
        return responses[key]

    report = run_nested_walk_forward(
        ["alpha", "beta"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
    )

    assert len(calls) == 10
    assert len(set(calls)) == 10
    selected = [e for e in report.evidences if e.kind is EvidenceKind.SELECTED]
    assert [e.kind for e in report.evidences] == [EvidenceKind.SELECTED] * 2
    assert [e.fold_index for e in selected] == [0, 1]
    assert [e.candidate_id for e in selected] == ["alpha", "alpha"]
    assert selected[0].metrics is not None and selected[1].metrics is not None
    assert selected[0].metrics.sharpe_ratio == pytest.approx(m_steady.sharpe_ratio)
    assert selected[1].metrics.total_return == pytest.approx(m_neg_sharpe.total_return)
    assert selected[0].trades == 4 and selected[1].trades == 4
    assert report.valid_folds == 2
    assert report.positive_folds == 2
    assert report.positive_fold_ratio == pytest.approx(1.0)
    assert report.total_trades == 8

    steady_pv = _pv_from_returns(STEADY_UP)
    neg_pv = _pv_from_returns(POSITIVE_TOTAL_NEG_SHARPE)
    expected_chain = [1.0]
    for seg in (steady_pv, neg_pv):
        norm = seg.to_numpy(dtype=float) / float(seg.iloc[0])
        base = expected_chain[-1]
        expected_chain.extend(float(base * value) for value in norm[1:])
    expected_aggregate = compute_metrics(expected_chain)
    assert report.aggregate is not None
    assert report.aggregate.total_return == pytest.approx(expected_aggregate.total_return)
    assert report.aggregate.sharpe_ratio == pytest.approx(expected_aggregate.sharpe_ratio)
    assert report.aggregate.max_drawdown == pytest.approx(expected_aggregate.max_drawdown)

    sharpes = [m_steady.sharpe_ratio, m_neg_sharpe.sharpe_ratio]
    expected_robust = 0.6 * statistics.median(sharpes) + 0.4 * min(sharpes)
    assert report.robust_score == pytest.approx(expected_robust)

    # 自定义 robust_weights 传播与公式
    report_custom = run_nested_walk_forward(
        ["alpha", "beta"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
        robust_weights=(0.5, 0.5),
    )
    assert report_custom.robust_weights == (0.5, 0.5)
    assert report_custom.robust_score == pytest.approx(
        0.5 * statistics.median(sharpes) + 0.5 * min(sharpes)
    )

    # 部分 selected 有效折 trades=None → total_trades=None
    responses_partial = dict(responses)
    responses_partial[_key("alpha", outer_windows[1])] = FoldEvaluation(
        pv=_pv_from_returns(POSITIVE_TOTAL_NEG_SHARPE), trades=None
    )

    def evaluate_partial(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        return responses_partial[_key(cid, window)]

    report_partial = run_nested_walk_forward(
        ["alpha", "beta"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate_partial,
    )
    assert report_partial.valid_folds == 2
    assert report_partial.total_trades is None
    selected_partial = [e for e in report_partial.evidences if e.kind is EvidenceKind.SELECTED]
    assert selected_partial[0].trades == 4
    assert selected_partial[1].trades is None


def test_t8_cross_evaluation_cache_and_key_isolation():
    dates = pd.bdate_range("2024-02-01", periods=90)
    outer = PurgedWalkForwardSplitter(dates, train_size=20, test_size=6, purge_gap=1, embargo=1)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 3

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=8, test_size=4, purge_gap=1, embargo=1
        )

    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    assert all(len(windows) == 1 for windows in inner_windows)

    responses: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    inner_patterns = {
        0: {"c1": STEADY_UP, "c2": VOLATILE_UP},
        1: {"c1": VOLATILE_UP, "c2": STEADY_UP},
        2: {"c1": STEADY_UP, "c2": VOLATILE_UP},
    }
    for ow, iw_list in zip(outer_windows, inner_windows):
        iw = iw_list[0]
        for cid, pattern in inner_patterns[ow.window_index].items():
            responses[_key(cid, iw)] = FoldEvaluation(pv=_pv_from_returns(pattern), trades=1)

    selected_patterns = {
        (0, "c1"): ([0.004, 0.001] * 30, 11),
        (1, "c2"): ([0.005, 0.001] * 30, 12),
        (2, "c1"): ([0.006, 0.002] * 30, 13),
    }
    cross_patterns = {
        (0, "c2"): ([0.02, -0.015] * 30, 99),
        (1, "c1"): ([0.03, -0.025] * 30, 98),
        (2, "c2"): ([0.025, -0.02] * 30, 97),
    }
    for (j, cid), (pattern, trades) in {**selected_patterns, **cross_patterns}.items():
        responses[_key(cid, outer_windows[j])] = FoldEvaluation(
            pv=_pv_from_returns(pattern), trades=trades
        )

    calls: list[tuple[str, pd.Timestamp, pd.Timestamp]] = []

    def evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        key = _key(cid, window)
        calls.append(key)
        return responses[key]

    report = run_nested_walk_forward(
        ["c1", "c2"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
    )

    assert len(calls) == 12
    assert len(set(calls)) == 12
    inner_call_count = sum(
        1
        for cid, start, end in calls
        if any(
            (start, end) == (iw.test_start, iw.test_end)
            for iw_list in inner_windows
            for iw in iw_list
        )
    )
    assert inner_call_count == 6

    selected = [e for e in report.evidences if e.kind is EvidenceKind.SELECTED]
    cross = [e for e in report.evidences if e.kind is EvidenceKind.CROSS]
    assert [(e.fold_index, e.candidate_id) for e in selected] == [
        (0, "c1"),
        (1, "c2"),
        (2, "c1"),
    ]
    assert [(e.fold_index, e.candidate_id) for e in cross] == [
        (0, "c2"),
        (1, "c1"),
        (2, "c2"),
    ]
    assert [e.kind for e in report.evidences] == [EvidenceKind.SELECTED] * 3 + [
        EvidenceKind.CROSS
    ] * 3
    assert all(e.metrics is not None for e in cross)

    # cross 不影响 valid/aggregate/robust/total_trades
    assert report.valid_folds == 3
    assert report.positive_folds == 3
    assert report.positive_fold_ratio == pytest.approx(1.0)
    assert report.total_trades == 11 + 12 + 13

    selected_pvs = [
        _pv_from_returns(selected_patterns[(j, cid)][0])
        for j, cid in [(0, "c1"), (1, "c2"), (2, "c1")]
    ]
    expected_chain = [1.0]
    for seg in selected_pvs:
        norm = seg.to_numpy(dtype=float) / float(seg.iloc[0])
        base = expected_chain[-1]
        expected_chain.extend(float(base * value) for value in norm[1:])
    expected_agg = compute_metrics(expected_chain)
    assert report.aggregate is not None
    assert report.aggregate.total_return == pytest.approx(expected_agg.total_return)
    assert report.aggregate.sharpe_ratio == pytest.approx(expected_agg.sharpe_ratio)

    sharpes = [compute_metrics(seg.to_numpy()).sharpe_ratio for seg in selected_pvs]
    assert report.robust_score == pytest.approx(
        0.6 * statistics.median(sharpes) + 0.4 * min(sharpes)
    )

    # 多 cross 候选：4 折 × 3 候选，断言 cross 按候选声明顺序（非字母序）
    dates4 = pd.bdate_range("2023-05-01", periods=120)
    outer4 = PurgedWalkForwardSplitter(dates4, train_size=20, test_size=6, purge_gap=1, embargo=1)
    outer4_windows = list(outer4.split())
    assert len(outer4_windows) == 4
    inner4 = [list(inner_factory(ow.train_dates).split()) for ow in outer4_windows]
    assert all(len(windows) == 1 for windows in inner4)
    cands4 = ["c2", "c1", "c3"]
    winners_order = ["c2", "c1", "c3", "c2"]
    rank_patterns = [STEADY_UP, VOLATILE_UP, BIG_LOSS]
    responses4: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    for ow, iw_list, winner in zip(outer4_windows, inner4, winners_order):
        j = ow.window_index
        iw = iw_list[0]
        ordered = [winner] + [cid for cid in cands4 if cid != winner]
        for rank, cid in enumerate(ordered):
            responses4[_key(cid, iw)] = FoldEvaluation(
                pv=_pv_from_returns(rank_patterns[rank]), trades=1
            )
        for idx, cid in enumerate(cands4):
            responses4[_key(cid, ow)] = FoldEvaluation(
                pv=_pv_from_returns([0.004 + 0.001 * idx, 0.001 + 0.0005 * idx] * 30),
                trades=10 * j + idx,
            )
    calls4: list[tuple[str, pd.Timestamp, pd.Timestamp]] = []

    def evaluate4(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        key = _key(cid, window)
        calls4.append(key)
        return responses4[key]

    report4 = run_nested_walk_forward(
        cands4,
        outer_splitter=outer4,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate4,
    )
    assert len(calls4) == 24
    assert len(set(calls4)) == 24
    selected4 = [e for e in report4.evidences if e.kind is EvidenceKind.SELECTED]
    cross4 = [e for e in report4.evidences if e.kind is EvidenceKind.CROSS]
    assert [(e.fold_index, e.candidate_id) for e in selected4] == [
        (0, "c2"),
        (1, "c1"),
        (2, "c3"),
        (3, "c2"),
    ]
    assert [(e.fold_index, e.candidate_id) for e in cross4] == [
        (0, "c1"),
        (0, "c3"),
        (1, "c2"),
        (1, "c3"),
        (2, "c2"),
        (2, "c1"),
        (3, "c1"),
        (3, "c3"),
    ]
    assert [e.kind for e in report4.evidences] == [EvidenceKind.SELECTED] * 4 + [
        EvidenceKind.CROSS
    ] * 8


def test_t9_benchmark_independent_and_skip():
    dates = pd.bdate_range("2024-03-01", periods=90)
    outer = PurgedWalkForwardSplitter(dates, train_size=20, test_size=6, purge_gap=1, embargo=1)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 3

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=8, test_size=4, purge_gap=1, embargo=1
        )

    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    assert all(len(windows) == 1 for windows in inner_windows)

    responses: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    trades_by_fold = {0: 11, 1: 12, 2: 13}
    patterns = {0: STEADY_UP, 1: VOLATILE_UP, 2: [0.006, 0.002] * 30}
    for ow, iw_list in zip(outer_windows, inner_windows):
        j = ow.window_index
        iw = iw_list[0]
        responses[_key("c1", iw)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=1)
        responses[_key("c1", ow)] = FoldEvaluation(
            pv=_pv_from_returns(patterns[j]), trades=trades_by_fold[j]
        )
    responses[_key("bench", outer_windows[0])] = FoldEvaluation(
        pv=_pv_from_returns(VOLATILE_UP), trades=50
    )
    responses[_key("bench", outer_windows[1])] = FoldEvaluation(skipped_reason="bench_missing")
    responses[_key("bench", outer_windows[2])] = FoldEvaluation(pv=None, trades=None)

    calls: list[tuple[str, pd.Timestamp, pd.Timestamp]] = []

    def evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        key = _key(cid, window)
        calls.append(key)
        return responses[key]

    report = run_nested_walk_forward(
        ["c1"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
        benchmark_id="bench",
    )
    report_without = run_nested_walk_forward(
        ["c1"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
        benchmark_id=None,
    )

    selected = [e for e in report.evidences if e.kind is EvidenceKind.SELECTED]
    cross = [e for e in report.evidences if e.kind is EvidenceKind.CROSS]
    bench = [e for e in report.evidences if e.kind is EvidenceKind.BENCHMARK]
    assert len(selected) == 3
    assert cross == []
    assert [e.kind for e in report.evidences] == [EvidenceKind.SELECTED] * 3 + [
        EvidenceKind.BENCHMARK
    ] * 3
    assert [(e.fold_index, e.candidate_id) for e in bench] == [
        (0, "bench"),
        (1, "bench"),
        (2, "bench"),
    ]
    assert bench[0].metrics is not None and bench[0].trades == 50
    assert bench[1].metrics is None and bench[1].trades is None
    assert bench[1].skipped_reason == "bench_missing"
    assert bench[2].metrics is None and bench[2].trades is None
    assert bench[2].skipped_reason == "window_too_short"

    assert report.valid_folds == report_without.valid_folds == 3
    assert report.positive_folds == report_without.positive_folds
    assert report.total_trades == report_without.total_trades == 36
    assert report.aggregate is not None and report_without.aggregate is not None
    assert report.aggregate.total_return == pytest.approx(report_without.aggregate.total_return)
    assert report.aggregate.sharpe_ratio == pytest.approx(report_without.aggregate.sharpe_ratio)
    assert report.robust_score == pytest.approx(report_without.robust_score)  # type: ignore[arg-type]
    assert (
        report.evaluate_release_gate().to_dict() == report_without.evaluate_release_gate().to_dict()
    )

    before = len(calls)
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["c1"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=evaluate,
            benchmark_id="c1",
        )
    assert len(calls) == before
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["c1"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=evaluate,
            benchmark_id="",
        )


def test_t10_skipped_folds_and_reasons():
    dates = pd.bdate_range("2024-04-01", periods=90)
    outer = PurgedWalkForwardSplitter(dates, train_size=20, test_size=6, purge_gap=1, embargo=1)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 3

    # A：inner 无窗 → insufficient_inner_windows
    def empty_inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=60, test_size=20, purge_gap=5, embargo=5
        )

    calls: list[Any] = []

    def evaluate_a(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        calls.append((cid, window))
        return FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=1)

    report_a = run_nested_walk_forward(
        ["c1", "c2"],
        outer_splitter=outer,
        inner_splitter_factory=empty_inner_factory,
        evaluate=evaluate_a,
    )
    assert calls == []
    selected_a = [e for e in report_a.evidences if e.kind is EvidenceKind.SELECTED]
    assert len(selected_a) == 3
    assert all(e.candidate_id == "" for e in selected_a)
    assert all(e.metrics is None and e.trades is None for e in selected_a)
    assert [e.skipped_reason for e in selected_a] == ["insufficient_inner_windows"] * 3
    assert report_a.valid_folds == 0
    assert report_a.positive_fold_ratio is None
    assert report_a.aggregate is None
    assert report_a.robust_score is None
    assert report_a.total_trades is None
    assert report_a.skipped_folds == tuple(
        FoldSkip(j, "insufficient_inner_windows") for j in range(3)
    )
    assert report_a.to_dict()["evidences"][0]["metrics"] is None
    assert json.loads(json.dumps(report_a.to_dict(), allow_nan=False))["valid_folds"] == 0

    # B：所有候选 inner 均无效（pv 过短）→ no_valid_candidate
    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=8, test_size=4, purge_gap=1, embargo=1
        )

    calls_b: list[Any] = []

    def evaluate_b(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        calls_b.append((cid, window))
        return FoldEvaluation(pv=pd.Series([100.0]), trades=2)

    report_b = run_nested_walk_forward(
        ["c1", "c2"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate_b,
    )
    assert len(calls_b) == 3 * 1 * 2
    selected_b = [e for e in report_b.evidences if e.kind is EvidenceKind.SELECTED]
    assert [e.skipped_reason for e in selected_b] == ["no_valid_candidate"] * 3
    assert all(e.candidate_id == "" and e.trades is None for e in selected_b)
    assert report_b.valid_folds == 0
    assert report_b.aggregate is None
    assert report_b.robust_score is None
    assert report_b.total_trades is None
    assert report_b.skipped_folds == tuple(FoldSkip(j, "no_valid_candidate") for j in range(3))

    # C：winner outer 评估 → invalid_metrics / 自定义原因 / window_too_short
    responses_c: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    for ow, iw_list in zip(outer_windows, inner_windows):
        iw = iw_list[0]
        responses_c[_key("c1", iw)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=1)
    responses_c[_key("c1", outer_windows[0])] = FoldEvaluation(
        pv=pd.Series([100.0, 101.0, float("nan")]), trades=3
    )
    responses_c[_key("c1", outer_windows[1])] = FoldEvaluation(
        skipped_reason="custom_skip", trades=7
    )
    responses_c[_key("c1", outer_windows[2])] = FoldEvaluation(pv=None, trades=5)

    calls_c: list[Any] = []

    def evaluate_c(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        key = _key(cid, window)
        calls_c.append(key)
        return responses_c[key]

    report_c = run_nested_walk_forward(
        ["c1"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate_c,
    )
    assert len(calls_c) == 6
    selected_c = [e for e in report_c.evidences if e.kind is EvidenceKind.SELECTED]
    assert [e.fold_index for e in selected_c] == [0, 1, 2]
    assert [e.candidate_id for e in selected_c] == ["c1", "c1", "c1"]
    assert [e.skipped_reason for e in selected_c] == [
        "invalid_metrics",
        "custom_skip",
        "window_too_short",
    ]
    assert all(e.metrics is None and e.trades is None for e in selected_c)
    assert report_c.valid_folds == 0
    assert report_c.positive_folds == 0
    assert report_c.positive_fold_ratio is None
    assert report_c.aggregate is None
    assert report_c.robust_score is None
    assert report_c.total_trades is None
    assert report_c.skipped_folds == (
        FoldSkip(0, "invalid_metrics"),
        FoldSkip(1, "custom_skip"),
        FoldSkip(2, "window_too_short"),
    )
    payload_c = report_c.to_dict()
    assert all(e["metrics"] is None and e["trades"] is None for e in payload_c["evidences"])
    assert json.loads(json.dumps(payload_c, allow_nan=False)) == payload_c


def test_t11_orchestrator_validation_and_determinism():
    dates = pd.bdate_range("2024-05-01", periods=60)
    outer = PurgedWalkForwardSplitter(dates, train_size=20, test_size=6, purge_gap=1, embargo=1)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 2

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=8, test_size=4, purge_gap=1, embargo=1
        )

    calls: list[Any] = []

    def valid_evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        calls.append((cid, window.test_start, window.test_end))
        return FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=1)

    for bad_candidates in ([], ["a", "a"], ["a", ""], ["a", 1], "ab", [1]):
        with pytest.raises(NestedWalkForwardError):
            run_nested_walk_forward(
                bad_candidates,  # type: ignore[arg-type]
                outer_splitter=outer,
                inner_splitter_factory=inner_factory,
                evaluate=valid_evaluate,
            )
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=valid_evaluate,
            selector="bad",
        )
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter="not-a-splitter",  # type: ignore[arg-type]
            inner_splitter_factory=inner_factory,
            evaluate=valid_evaluate,
        )
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory="nope",  # type: ignore[arg-type]
            evaluate=valid_evaluate,
        )
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate="nope",  # type: ignore[arg-type]
        )
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=valid_evaluate,
            robust_weights=(0.5, 0.6),
        )
    assert calls == []

    def bad_return(cid: str, window: PurgedWalkForwardWindow) -> Any:
        return "not-a-fold-evaluation"

    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=bad_return,  # type: ignore[arg-type]
        )

    def boom(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=boom,
        )

    # outer 无窗口 → global_skips / fail-closed（不抛异常、不调用 evaluate）
    calls.clear()
    tiny = PurgedWalkForwardSplitter(
        dates[:10], train_size=60, test_size=20, purge_gap=5, embargo=5
    )
    report_tiny = run_nested_walk_forward(
        ["a"],
        outer_splitter=tiny,
        inner_splitter_factory=inner_factory,
        evaluate=valid_evaluate,
    )
    assert calls == []
    assert report_tiny.evidences == ()
    assert report_tiny.aggregate is None
    assert report_tiny.robust_score is None
    assert report_tiny.total_trades is None
    assert report_tiny.robust_weights == DEFAULT_ROBUST_WEIGHTS
    assert report_tiny.global_skips == (FoldSkip(None, "insufficient_outer_windows"),)
    assert report_tiny.skipped_folds == (FoldSkip(None, "insufficient_outer_windows"),)
    assert report_tiny.valid_folds == 0
    assert report_tiny.positive_fold_ratio is None
    tiny_payload = report_tiny.to_dict()
    assert tiny_payload["skipped_folds"] == [
        {"fold_index": None, "reason": "insufficient_outer_windows"}
    ]
    json.dumps(tiny_payload, allow_nan=False)

    # inner 窗含 outer test 日期 → 报错；factory 返回非 splitter → 报错
    leaked = PurgedWalkForwardWindow(
        window_index=0,
        train_start=outer_windows[0].train_start,
        train_end=outer_windows[0].train_end,
        test_start=outer_windows[0].test_start,
        test_end=outer_windows[0].test_end,
        train_dates=outer_windows[0].train_dates,
        test_dates=outer_windows[0].test_dates,
    )

    def leaky_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return _FixedSplitter(train_dates, [leaked])

    calls.clear()
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=leaky_factory,
            evaluate=valid_evaluate,
        )
    assert calls == []
    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=lambda train_dates: object(),  # type: ignore[arg-type,return-value]
            evaluate=valid_evaluate,
        )

    # 平局按声明顺序（非字母序）
    report_zeta = run_nested_walk_forward(
        ["zeta", "alpha"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=valid_evaluate,
    )
    assert {e.candidate_id for e in report_zeta.evidences if e.kind is EvidenceKind.SELECTED} == {
        "zeta"
    }
    report_alpha = run_nested_walk_forward(
        ["alpha", "zeta"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=valid_evaluate,
    )
    assert {e.candidate_id for e in report_alpha.evidences if e.kind is EvidenceKind.SELECTED} == {
        "alpha"
    }

    # selector="total_return" 与 "sharpe_ratio" 选择反转
    m_steady = compute_metrics(_pv_from_returns(STEADY_UP).to_numpy())
    m_high = compute_metrics(_pv_from_returns(HIGH_TOTAL_LOW_SHARPE).to_numpy())
    assert m_high.total_return > m_steady.total_return
    assert m_steady.sharpe_ratio > m_high.sharpe_ratio

    def selector_evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        pattern = STEADY_UP if cid == "steady" else HIGH_TOTAL_LOW_SHARPE
        return FoldEvaluation(pv=_pv_from_returns(pattern), trades=1)

    report_sharpe = run_nested_walk_forward(
        ["high", "steady"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=selector_evaluate,
    )
    assert {e.candidate_id for e in report_sharpe.evidences if e.kind is EvidenceKind.SELECTED} == {
        "steady"
    }
    report_total = run_nested_walk_forward(
        ["high", "steady"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=selector_evaluate,
        selector="total_return",
    )
    assert {e.candidate_id for e in report_total.evidences if e.kind is EvidenceKind.SELECTED} == {
        "high"
    }

    # evaluate 返回非 Series pv（绕过构造校验）→ 协议错误
    def bad_pv(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        broken = FoldEvaluation(pv=pd.Series([1.0, 2.0]))
        object.__setattr__(broken, "pv", [1.0, 2.0])
        return broken

    with pytest.raises(NestedWalkForwardError):
        run_nested_walk_forward(
            ["a"],
            outer_splitter=outer,
            inner_splitter_factory=inner_factory,
            evaluate=bad_pv,
        )
    with pytest.raises(NestedWalkForwardError):
        FoldEvaluation(pv=[1.0, 2.0])  # type: ignore[arg-type]
    with pytest.raises(NestedWalkForwardError):
        FoldEvaluation(pv=pd.Series([1.0, 2.0]), trades=-1)
    with pytest.raises(NestedWalkForwardError):
        FoldEvaluation(pv=pd.Series([1.0, 2.0]), trades=True)
    with pytest.raises(NestedWalkForwardError):
        FoldEvaluation(pv=pd.Series([1.0, 2.0]), skipped_reason=123)  # type: ignore[arg-type]


def test_t12_window_protocol_leak_assertions():
    dates = _irregular_dates(120)
    assert not dates.equals(pd.bdate_range(dates[0], periods=len(dates)))
    date_set = set(dates)

    outer = PurgedWalkForwardSplitter(dates, train_size=30, test_size=10, purge_gap=2, embargo=2)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 2
    all_outer_test_dates: set[pd.Timestamp] = set()
    for ow in outer_windows:
        all_outer_test_dates.update(ow.test_dates)

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=15, test_size=6, purge_gap=2, embargo=2
        )

    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    assert all(len(windows) == 1 for windows in inner_windows)

    responses: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    for ow, iw_list in zip(outer_windows, inner_windows):
        j = ow.window_index
        iw = iw_list[0]
        responses[_key("alpha", iw)] = FoldEvaluation(
            pv=_pv_from_returns(STEADY_UP if j == 0 else VOLATILE_UP), trades=1
        )
        responses[_key("beta", iw)] = FoldEvaluation(
            pv=_pv_from_returns(VOLATILE_UP if j == 0 else STEADY_UP), trades=2
        )
        responses[_key("gamma", iw)] = FoldEvaluation(pv=_pv_from_returns(BIG_LOSS), trades=3)
        responses[_key("alpha", ow)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=4)
        responses[_key("beta", ow)] = FoldEvaluation(pv=_pv_from_returns(VOLATILE_UP), trades=5)
        responses[_key("bench", ow)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=6)

    recorded: list[tuple[str, PurgedWalkForwardWindow]] = []

    def evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        recorded.append((cid, window))
        return responses[_key(cid, window)]

    report = run_nested_walk_forward(
        ["alpha", "beta", "gamma"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
        benchmark_id="bench",
    )
    assert len(recorded) == 12
    assert len({(cid, w.test_start, w.test_end) for cid, w in recorded}) == 12

    outer_test_pairs = {(ow.test_start, ow.test_end) for ow in outer_windows}
    outer_eval_ids: dict[int, set[str]] = {0: set(), 1: set()}
    inner_entries: list[tuple[str, PurgedWalkForwardWindow]] = []
    for cid, window in recorded:
        pair = (window.test_start, window.test_end)
        if pair in outer_test_pairs:
            for ow in outer_windows:
                if (ow.test_start, ow.test_end) == pair:
                    outer_eval_ids[ow.window_index].add(cid)
        else:
            inner_entries.append((cid, window))

    assert len(inner_entries) == 6
    for cid, window in inner_entries:
        assert set(window.train_dates) <= date_set
        assert set(window.test_dates) <= date_set
        assert set(window.test_dates).isdisjoint(all_outer_test_dates)
        assert set(window.train_dates).isdisjoint(all_outer_test_dates)
        matched = [
            ow
            for ow in outer_windows
            if set(window.train_dates) <= set(ow.train_dates)
            and set(window.test_dates) <= set(ow.train_dates)
        ]
        assert len(matched) == 1
        ow = matched[0]
        assert list(window.train_dates) == list(ow.train_dates[0:15])
        assert list(window.test_dates) == list(ow.train_dates[15 + 2 : 15 + 2 + 6])

    for window in outer_windows:
        assert set(window.train_dates) <= date_set
        assert set(window.test_dates) <= date_set
        assert len(window.train_dates) == 30
        assert len(window.test_dates) == 10

    # 每 outer 折只向 winner / 其他折 winner（cross）/ benchmark 请求 outer 评估
    assert outer_eval_ids[0] == {"alpha", "beta", "bench"}
    assert outer_eval_ids[1] == {"alpha", "beta", "bench"}
    assert "gamma" not in outer_eval_ids[0] | outer_eval_ids[1]

    selected = [e for e in report.evidences if e.kind is EvidenceKind.SELECTED]
    assert [e.candidate_id for e in selected] == ["alpha", "beta"]
    bench_entries = [(cid, w) for cid, w in recorded if cid == "bench"]
    assert len(bench_entries) == 2
    assert all((w.test_start, w.test_end) in outer_test_pairs for _cid, w in bench_entries)


# ---------------------------------------------------------------------------
# T-13：BacktestFoldEvaluator 单元
# ---------------------------------------------------------------------------


def test_t13_backtest_fold_evaluator_unit(monkeypatch):
    dates = pd.bdate_range("2024-01-01", periods=30)
    codes = ["A", "B"]
    close = pd.DataFrame(100.0, index=dates, columns=codes)
    dm = _FakeDM(dates, codes, close)
    strat_all = _TradableEqualStrategy()
    strat_fixed = _FixedUniverseStrategy(["A"])

    with pytest.raises(NestedWalkForwardError):
        BacktestFoldEvaluator(dm, {}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        BacktestFoldEvaluator(dm, {"": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        BacktestFoldEvaluator(dm, {1: strat_all}, min_history=5)  # type: ignore[dict-item]
    for bad_history in (0, -1, True):
        with pytest.raises(NestedWalkForwardError):
            BacktestFoldEvaluator(dm, {"a": strat_all}, min_history=bad_history)  # type: ignore[arg-type]

    short_dm = _FakeDM(dates[:6], codes, close.iloc[:6])
    short_evaluator = BacktestFoldEvaluator(short_dm, {"all": strat_all}, min_history=5)
    window = PurgedWalkForwardWindow(
        window_index=0,
        train_start=dates[0],
        train_end=dates[9],
        test_start=dates[11],
        test_end=dates[14],
        train_dates=dates[:10],
        test_dates=dates[11:15],
    )
    with pytest.raises(NestedWalkForwardError):
        short_evaluator("all", window)

    calls: list[tuple[Any, pd.DataFrame]] = []
    pv_values = pd.Series(np.linspace(100.0, 120.0, len(dates)), index=dates)
    state: dict[str, pd.DataFrame] = {
        "trades": _trades_df([dates[0], dates[10], dates[12], dates[20], dates[25]])
    }

    def fake_run(dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0):
        calls.append((dm_arg, weights))
        return pv_values.copy(), state["trades"].copy()

    monkeypatch.setattr(nwf, "run_engine_with_trades", fake_run)

    evaluator = BacktestFoldEvaluator(dm, {"all": strat_all, "one": strat_fixed}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator("missing", window)
    assert calls == []

    ev = evaluator("all", window)
    assert ev.skipped_reason == ""
    assert ev.pv is not None
    assert list(ev.pv.index) == list(dates[10:15])
    assert np.allclose(ev.pv.to_numpy(), pv_values.iloc[10:15].to_numpy())
    assert ev.trades == 1
    assert len(calls) == 1
    weights = calls[0][1]
    assert list(weights.index) == list(dates)
    assert set(weights.columns) == {"A", "B"}
    assert list(weights.iloc[6].to_numpy()) == pytest.approx([0.5, 0.5])
    assert (weights.iloc[:6].to_numpy() == 0.0).all()

    # 缓存：同候选重复调用不再跑引擎
    ev_again = evaluator("all", window)
    assert len(calls) == 1
    assert ev_again.trades == 1

    # 左锚点 clamp 到 warmup（min_history+1=6）
    clamp_window = PurgedWalkForwardWindow(
        window_index=1,
        train_start=dates[0],
        train_end=dates[5],
        test_start=dates[1],
        test_end=dates[8],
        train_dates=dates[:6],
        test_dates=dates[1:9],
    )
    ev_clamp = evaluator("all", clamp_window)
    assert ev_clamp.pv is not None
    assert list(ev_clamp.pv.index) == list(dates[6:9])
    assert ev_clamp.trades == 0

    # 每候选仅一次引擎运行；固定 A 策略权重列仅 A
    ev_other = evaluator("one", window)
    assert len(calls) == 2
    weights_one = calls[1][1]
    assert set(weights_one.columns) == {"A"}
    assert ev_other.trades == 1

    # 自定义 signal 被实际使用（B 列 NaN → tradable False → 仅 A 有权重）
    signal = pd.DataFrame({"A": True, "B": np.nan}, index=dates)
    calls.clear()
    evaluator_signal = BacktestFoldEvaluator(
        dm, {"tradable": strat_all}, min_history=5, signal=signal
    )
    ev_signal = evaluator_signal("tradable", window)
    assert len(calls) == 1
    weights_signal = calls[0][1]
    assert list(weights_signal.columns) == ["A"]
    assert ev_signal.trades == 1

    # 自定义 tradable 透传（B 不可交易 → 仅 A 有权重）
    tradable = pd.DataFrame({"A": True, "B": False}, index=dates)
    calls.clear()
    evaluator_tradable = BacktestFoldEvaluator(
        dm, {"tradable": strat_all}, min_history=5, tradable=tradable
    )
    evaluator_tradable("tradable", window)
    assert len(calls) == 1
    assert list(calls[0][1].columns) == ["A"]

    # 空 trades_df → 0（无需 date 列）
    state["trades"] = pd.DataFrame()
    calls.clear()
    evaluator_empty = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    ev_empty = evaluator_empty("all", window)
    assert ev_empty.trades == 0
    assert len(calls) == 1

    # 非空 trades_df 缺 date 列 → 报错
    state["trades"] = pd.DataFrame({"stock": ["A"]})
    evaluator_no_date = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator_no_date("all", window)

    # pv 索引不一致 → 报错
    def bad_pv_run(dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0):
        return pv_values.iloc[:-1].copy(), _trades_df([dates[0]])

    monkeypatch.setattr(nwf, "run_engine_with_trades", bad_pv_run)
    evaluator_bad_pv = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator_bad_pv("all", window)

    # DV-3：真实引擎在末交易日追加重复快照 → 前 len(dates) 项一致时接受
    def trailing_duplicate_run(
        dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0
    ):
        tail = pd.Series([pv_values.iloc[-1]], index=[dates[-1]], dtype=float)
        return pd.concat([pv_values, tail]), _trades_df([dates[0], dates[12]])

    monkeypatch.setattr(nwf, "run_engine_with_trades", trailing_duplicate_run)
    evaluator_dup = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    ev_dup = evaluator_dup("all", window)
    assert ev_dup.pv is not None
    assert list(ev_dup.pv.index) == list(dates[10:15])
    assert ev_dup.trades == 1

    # 尾部额外项非末日 → 拒绝
    def non_last_extra_run(
        dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0
    ):
        tail = pd.Series(
            [pv_values.iloc[-1]], index=[dates[-1] + pd.Timedelta(days=1)], dtype=float
        )
        return pd.concat([pv_values, tail]), _trades_df([dates[0]])

    monkeypatch.setattr(nwf, "run_engine_with_trades", non_last_extra_run)
    evaluator_extra = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator_extra("all", window)

    # 多条尾部末日重复（>1）→ 拒绝
    def double_duplicate_run(
        dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0
    ):
        tail = pd.Series(
            [pv_values.iloc[-1], pv_values.iloc[-1]],
            index=[dates[-1], dates[-1]],
            dtype=float,
        )
        return pd.concat([pv_values, tail]), _trades_df([dates[0]])

    monkeypatch.setattr(nwf, "run_engine_with_trades", double_duplicate_run)
    evaluator_double = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator_double("all", window)

    # pv 索引非日期型 → 域错误
    def string_index_run(
        dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0
    ):
        bad_pv = pd.Series([100.0, 101.0], index=["x", "y"], dtype=float)
        return bad_pv, _trades_df([dates[0]])

    monkeypatch.setattr(nwf, "run_engine_with_trades", string_index_run)
    evaluator_str = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator_str("all", window)

    # 非空 trades_df 的 date 列不可解析 → 域错误
    def bad_date_run(dm_arg: Any, weights: pd.DataFrame, *, initial_capital: float = 10_000_000.0):
        return pv_values.copy(), pd.DataFrame({"date": ["not-a-date"], "stock": ["A"]})

    monkeypatch.setattr(nwf, "run_engine_with_trades", bad_date_run)
    evaluator_bad_date = BacktestFoldEvaluator(dm, {"all": strat_all}, min_history=5)
    with pytest.raises(NestedWalkForwardError):
        evaluator_bad_date("all", window)


# ---------------------------------------------------------------------------
# T-14 / T-15：真实集成与 oos 加法对拍
# ---------------------------------------------------------------------------


def test_t14_end_to_end_real_integration(tmp_path):
    dates = pd.bdate_range("2023-01-02", periods=180)
    codes = [f"{i:06d}" for i in range(1, 7)]
    steps = np.arange(len(dates), dtype=float)[:, None]
    rank = np.arange(len(codes), dtype=float)[None, :]
    drift = 0.0002 + 0.0003 * rank
    oscillation = 1.0 + 0.03 * np.sin(2.0 * np.pi * steps / 15.0)
    close = (10.0 + rank) * (1.0 + drift) ** steps * oscillation
    dm = _build_engine_dm(tmp_path, dates, codes, close)

    outer = PurgedWalkForwardSplitter(dates, train_size=50, test_size=20, purge_gap=2, embargo=2)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 2

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=20, test_size=10, purge_gap=2, embargo=2
        )

    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    assert all(len(windows) == 1 for windows in inner_windows)

    strategies = {
        "equal_all": _FixedUniverseStrategy(codes, strategy_id="equal_all"),
        "equal_half": _FixedUniverseStrategy(codes[:3], strategy_id="equal_half"),
    }
    evaluator = BacktestFoldEvaluator(dm, strategies, min_history=5)
    report = run_nested_walk_forward(
        ["equal_all", "equal_half"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluator,
    )

    selected = [e for e in report.evidences if e.kind is EvidenceKind.SELECTED]
    assert len(selected) == 2
    assert all(e.metrics is not None for e in selected)
    for item in selected:
        assert item.metrics is not None
        for value in (
            item.metrics.total_return,
            item.metrics.annual_return,
            item.metrics.annual_volatility,
            item.metrics.sharpe_ratio,
            item.metrics.max_drawdown,
            item.metrics.final_value,
            item.metrics.n_periods,
            item.metrics.risk_free_rate,
        ):
            assert math.isfinite(float(value))
        assert item.trades is not None and item.trades >= 0
    assert report.valid_folds == 2
    assert report.aggregate is not None
    assert math.isfinite(float(report.aggregate.sharpe_ratio))
    assert math.isfinite(float(report.aggregate.max_drawdown))

    sharpes = [item.metrics.sharpe_ratio for item in selected if item.metrics is not None]
    expected_robust = 0.6 * statistics.median(sharpes) + 0.4 * min(sharpes)
    assert report.robust_score == pytest.approx(expected_robust)
    expected_trades = sum(item.trades for item in selected if item.trades is not None)
    assert report.total_trades == expected_trades

    decision = report.evaluate_release_gate()
    assert isinstance(decision, ReleaseDecision)
    assert decision.passed == (decision.reasons == ())
    encoded = json.dumps(report.to_dict(), allow_nan=False)
    assert json.loads(encoded)["valid_folds"] == 2
    assert callable(run_engine)


def test_t15_run_engine_with_trades_parity(tmp_path, monkeypatch):
    dates = pd.bdate_range("2023-03-01", periods=40)
    codes = ["000001", "000002", "000003", "000004"]
    steps = np.arange(len(dates), dtype=float)[:, None]
    rank = np.arange(len(codes), dtype=float)[None, :]
    close = (
        (10.0 + rank)
        * (1.0 + 0.002 + 0.001 * rank) ** steps
        * (1.0 + 0.02 * np.sin(2.0 * np.pi * steps / 10.0))
    )
    dm = _build_engine_dm(tmp_path, dates, codes, close)
    weights = pd.DataFrame(1.0 / len(codes), index=dm.trade_dates, columns=dm.stock_codes)

    import core.oos as oos_module
    from core.engine_v2 import BacktestEngineV2
    from core.lifecycle import LifecycleError

    orig_extract = oos_module._extract_trades
    extract_calls: list[Any] = []

    def spy_extract(engine: Any) -> pd.DataFrame:
        extract_calls.append(engine)
        return orig_extract(engine)

    monkeypatch.setattr(oos_module, "_extract_trades", spy_extract)

    orig_run = BacktestEngineV2.run
    stats_calls: list[int] = []

    def wrapped_run(self: Any, *args: Any, **kwargs: Any) -> Any:
        result = orig_run(self, *args, **kwargs)
        stats_calls.append(int(result["additional_info"]["execution_stats"]["total_trades"]))
        return result

    monkeypatch.setattr(BacktestEngineV2, "run", wrapped_run)

    pv_old = run_engine(dm, weights, initial_capital=10_000_000.0)
    assert isinstance(pv_old, pd.Series)
    assert extract_calls == []

    pv_new, trades_df = run_engine_with_trades(dm, weights, initial_capital=10_000_000.0)
    assert len(extract_calls) == 1
    assert isinstance(trades_df, pd.DataFrame)
    np.testing.assert_array_equal(pv_old.to_numpy(), pv_new.to_numpy())
    assert list(pv_old.index) == list(pv_new.index)
    # DV-3：真实引擎 pv 索引前 len(dates) 项与交易日历一致，尾部可含末日重复快照
    assert list(pv_new.index[: len(dm.trade_dates)]) == list(dm.trade_dates)
    assert pv_new.index.is_monotonic_increasing
    assert all(stamp == dm.trade_dates[-1] for stamp in pv_new.index[len(dm.trade_dates) :])
    assert list(trades_df.columns) == TRADE_COLUMNS
    assert len(trades_df) > 0
    assert stats_calls and stats_calls[-1] == len(trades_df)

    with pytest.raises(LifecycleError):
        run_engine_with_trades(dm, weights, initial_capital=999_999.0)

    empty = orig_extract(SimpleNamespace(executor=None))
    assert list(empty.columns) == TRADE_COLUMNS
    assert len(empty) == 0
    bad_log = SimpleNamespace(get_trades_df=lambda: [1, 2, 3])
    with pytest.raises(LifecycleError):
        orig_extract(SimpleNamespace(executor=SimpleNamespace(trade_log=bad_log)))


# ---------------------------------------------------------------------------
# T-16：gate 与报告联动
# ---------------------------------------------------------------------------


def test_t16_release_gate_and_report_integration():
    dates = pd.bdate_range("2024-06-03", periods=90)
    outer = PurgedWalkForwardSplitter(dates, train_size=20, test_size=6, purge_gap=1, embargo=1)
    outer_windows = list(outer.split())
    assert len(outer_windows) == 3

    def inner_factory(train_dates: pd.DatetimeIndex) -> PurgedWalkForwardSplitter:
        return PurgedWalkForwardSplitter(
            train_dates, train_size=8, test_size=4, purge_gap=1, embargo=1
        )

    inner_windows = [list(inner_factory(ow.train_dates).split()) for ow in outer_windows]
    assert all(len(windows) == 1 for windows in inner_windows)

    responses: dict[tuple[str, pd.Timestamp, pd.Timestamp], FoldEvaluation] = {}
    for ow, iw_list in zip(outer_windows, inner_windows):
        j = ow.window_index
        iw = iw_list[0]
        if j in (0, 1):
            responses[_key("c1", iw)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=1)
            responses[_key("c2", iw)] = FoldEvaluation(pv=_pv_from_returns(VOLATILE_UP), trades=1)
        else:
            responses[_key("c1", iw)] = FoldEvaluation(pv=_pv_from_returns(VOLATILE_UP), trades=1)
            responses[_key("c2", iw)] = FoldEvaluation(pv=_pv_from_returns(STEADY_UP), trades=1)

    responses[_key("c1", outer_windows[0])] = FoldEvaluation(
        pv=_pv_from_returns(STEADY_UP), trades=30
    )
    responses[_key("c1", outer_windows[1])] = FoldEvaluation(
        pv=_pv_from_returns(STEADY_UP), trades=30
    )
    responses[_key("c2", outer_windows[2])] = FoldEvaluation(pv=None, trades=None)
    # cross 响应
    responses[_key("c2", outer_windows[0])] = FoldEvaluation(
        pv=_pv_from_returns(VOLATILE_UP), trades=5
    )
    responses[_key("c2", outer_windows[1])] = FoldEvaluation(
        skipped_reason="cross_no_data", trades=9
    )
    responses[_key("c1", outer_windows[2])] = FoldEvaluation(
        pv=_pv_from_returns(VOLATILE_UP), trades=6
    )
    for ow in outer_windows:
        responses[_key("bench", ow)] = FoldEvaluation(pv=_pv_from_returns(VOLATILE_UP), trades=7)

    def evaluate(cid: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        return responses[_key(cid, window)]

    report = run_nested_walk_forward(
        ["c1", "c2"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
        benchmark_id="bench",
    )

    selected = [e for e in report.evidences if e.kind is EvidenceKind.SELECTED]
    cross = [e for e in report.evidences if e.kind is EvidenceKind.CROSS]
    bench = [e for e in report.evidences if e.kind is EvidenceKind.BENCHMARK]
    assert [(e.fold_index, e.candidate_id) for e in selected] == [
        (0, "c1"),
        (1, "c1"),
        (2, "c2"),
    ]
    assert [(e.fold_index, e.candidate_id) for e in cross] == [
        (0, "c2"),
        (1, "c2"),
        (2, "c1"),
    ]
    assert len(bench) == 3
    assert selected[2].metrics is None
    assert selected[2].skipped_reason == "window_too_short"
    assert cross[1].metrics is None and cross[1].trades is None
    assert cross[1].skipped_reason == "cross_no_data"

    decision = report.evaluate_release_gate()
    assert decision.passed is True
    assert decision.reasons == ()
    assert decision.valid_folds == 2
    assert decision.positive_folds == 2
    assert decision.positive_fold_ratio == pytest.approx(1.0)
    assert decision.trades == 60
    assert report.aggregate is not None
    assert decision.oos_sharpe == pytest.approx(report.aggregate.sharpe_ratio)
    assert decision.oos_max_drawdown == pytest.approx(report.aggregate.max_drawdown)
    assert decision.oos_sharpe is not None and decision.oos_sharpe >= 0.5
    assert decision.oos_max_drawdown is not None and decision.oos_max_drawdown <= 0.25

    stricter_valid = report.evaluate_release_gate(ReleaseGateCriteria(min_valid_folds=3))
    assert stricter_valid.passed is False
    assert stricter_valid.reasons == ("valid_folds",)

    stricter_trades = report.evaluate_release_gate(ReleaseGateCriteria(min_trades=61))
    assert stricter_trades.passed is False
    assert stricter_trades.reasons == ("trades",)

    stricter_both = report.evaluate_release_gate(
        ReleaseGateCriteria(min_valid_folds=3, min_trades=61)
    )
    assert stricter_both.reasons == ("valid_folds", "trades")

    stricter_sharpe = report.evaluate_release_gate(ReleaseGateCriteria(min_oos_sharpe=1e6))
    assert stricter_sharpe.reasons == ("oos_sharpe",)

    # cross/benchmark 不改变判定：去掉 benchmark 后判定与聚合不变
    report_no_bench = run_nested_walk_forward(
        ["c1", "c2"],
        outer_splitter=outer,
        inner_splitter_factory=inner_factory,
        evaluate=evaluate,
        benchmark_id=None,
    )
    assert report_no_bench.evaluate_release_gate().to_dict() == decision.to_dict()
    assert report_no_bench.valid_folds == report.valid_folds
    assert report_no_bench.total_trades == report.total_trades == 60
    assert report_no_bench.aggregate is not None
    assert report_no_bench.aggregate.total_return == pytest.approx(report.aggregate.total_return)
    assert report_no_bench.aggregate.sharpe_ratio == pytest.approx(report.aggregate.sharpe_ratio)
    assert report_no_bench.robust_score == pytest.approx(report.robust_score)  # type: ignore[arg-type]
    assert [e for e in report_no_bench.evidences if e.kind is EvidenceKind.BENCHMARK] == []
    assert len([e for e in report_no_bench.evidences if e.kind is EvidenceKind.CROSS]) == 3
