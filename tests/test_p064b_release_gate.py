"""P-064b 测试文件 B：五项发布门槛（T-17..T-20）。

对应 docs/IMPL_p064b_nested_walk_forward.md §5 / docs/DESIGN_p064b_nested_walk_forward.md §7。
"""

from __future__ import annotations

import json

import pytest

from core.nested_walk_forward import (
    NestedWalkForwardError,
    ReleaseDecision,
    ReleaseGateCriteria,
    ReleaseGateInput,
    evaluate_release_gate,
)


def test_t17_release_gate_criteria_and_input_validation():
    criteria = ReleaseGateCriteria()
    assert criteria.min_valid_folds == 2
    assert criteria.min_positive_fold_ratio == pytest.approx(2 / 3)
    assert criteria.min_oos_sharpe == 0.5
    assert criteria.max_oos_max_drawdown == 0.25
    assert criteria.min_trades == 60

    # 合法边界
    assert ReleaseGateCriteria(
        min_valid_folds=1,
        min_positive_fold_ratio=0.0,
        min_oos_sharpe=-1.0,
        max_oos_max_drawdown=0.0,
        min_trades=0,
    )
    assert ReleaseGateCriteria(min_positive_fold_ratio=1.0, max_oos_max_drawdown=1.0)

    bad_criteria_kwargs = [
        {"min_valid_folds": 0},
        {"min_valid_folds": -1},
        {"min_valid_folds": True},
        {"min_valid_folds": 1.5},
        {"min_positive_fold_ratio": -0.1},
        {"min_positive_fold_ratio": 1.1},
        {"min_positive_fold_ratio": float("nan")},
        {"min_positive_fold_ratio": float("inf")},
        {"min_positive_fold_ratio": True},
        {"min_oos_sharpe": float("nan")},
        {"min_oos_sharpe": float("inf")},
        {"min_oos_sharpe": True},
        {"min_oos_sharpe": "0.5"},
        {"max_oos_max_drawdown": -0.01},
        {"max_oos_max_drawdown": 1.01},
        {"max_oos_max_drawdown": float("nan")},
        {"max_oos_max_drawdown": True},
        {"min_trades": -1},
        {"min_trades": True},
        {"min_trades": 1.5},
    ]
    for kwargs in bad_criteria_kwargs:
        with pytest.raises(NestedWalkForwardError):
            ReleaseGateCriteria(**kwargs)

    ok = ReleaseGateInput(
        valid_folds=2, positive_folds=2, oos_sharpe=0.5, oos_max_drawdown=0.25, trades=60
    )
    assert ok.trades == 60
    # NaN/Inf 不在构造期抛错（留给 gate fail-closed）
    nan_input = ReleaseGateInput(
        valid_folds=2,
        positive_folds=2,
        oos_sharpe=float("nan"),
        oos_max_drawdown=float("inf"),
        trades=None,
    )
    assert nan_input.oos_max_drawdown == float("inf")
    assert ReleaseGateInput(valid_folds=0, positive_folds=0).trades is None

    bad_input_kwargs = [
        {"valid_folds": -1, "positive_folds": 0},
        {"valid_folds": True, "positive_folds": 0},
        {"valid_folds": 1.5, "positive_folds": 0},
        {"valid_folds": 2, "positive_folds": -1},
        {"valid_folds": 2, "positive_folds": 3},
        {"valid_folds": 2, "positive_folds": True},
        {"valid_folds": 2, "positive_folds": 2, "trades": -1},
        {"valid_folds": 2, "positive_folds": 2, "trades": True},
        {"valid_folds": 2, "positive_folds": 2, "trades": 1.5},
        {"valid_folds": 2, "positive_folds": 2, "oos_sharpe": True},
        {"valid_folds": 2, "positive_folds": 2, "oos_sharpe": "x"},
        {"valid_folds": 2, "positive_folds": 2, "oos_max_drawdown": True},
        {"valid_folds": 2, "positive_folds": 2, "oos_max_drawdown": "x"},
    ]
    for kwargs in bad_input_kwargs:
        with pytest.raises(NestedWalkForwardError):
            ReleaseGateInput(**kwargs)

    with pytest.raises(NestedWalkForwardError):
        evaluate_release_gate("not-input")  # type: ignore[arg-type]
    with pytest.raises(NestedWalkForwardError):
        evaluate_release_gate(ok, criteria="not-criteria")  # type: ignore[arg-type]


def test_t18_release_gate_inclusive_boundaries():
    base = {
        "valid_folds": 2,
        "positive_folds": 2,
        "oos_sharpe": 0.5,
        "oos_max_drawdown": 0.25,
        "trades": 60,
    }
    decision = evaluate_release_gate(ReleaseGateInput(**base))
    assert decision.passed is True
    assert decision.reasons == ()
    assert decision.valid_folds == 2
    assert decision.positive_folds == 2
    assert decision.positive_fold_ratio == pytest.approx(1.0)
    assert decision.oos_sharpe == 0.5
    assert decision.oos_max_drawdown == 0.25
    assert decision.trades == 60

    # ratio 恰为 2/3（3 折 2 正）→ inclusive 通过
    ratio_edge = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=3, positive_folds=2, oos_sharpe=0.5, oos_max_drawdown=0.25, trades=60
        )
    )
    assert ratio_edge.passed is True
    assert ratio_edge.reasons == ()

    # 逐项低于/高于阈值 → 仅对应 reason
    below_valid = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=1, positive_folds=1, oos_sharpe=0.5, oos_max_drawdown=0.25, trades=60
        )
    )
    assert below_valid.reasons == ("valid_folds",)
    below_ratio = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=3, positive_folds=1, oos_sharpe=0.5, oos_max_drawdown=0.25, trades=60
        )
    )
    assert below_ratio.reasons == ("positive_fold_ratio",)
    below_sharpe = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=2, positive_folds=2, oos_sharpe=0.4999, oos_max_drawdown=0.25, trades=60
        )
    )
    assert below_sharpe.reasons == ("oos_sharpe",)
    above_dd = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=2, positive_folds=2, oos_sharpe=0.5, oos_max_drawdown=0.2501, trades=60
        )
    )
    assert above_dd.reasons == ("oos_max_drawdown",)
    below_trades = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=2, positive_folds=2, oos_sharpe=0.5, oos_max_drawdown=0.25, trades=59
        )
    )
    assert below_trades.reasons == ("trades",)

    # valid_folds=0 → 精确 ("valid_folds","positive_fold_ratio")（其余三项给通过值）
    zero_valid = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=0, positive_folds=0, oos_sharpe=1.0, oos_max_drawdown=0.1, trades=100
        )
    )
    assert zero_valid.reasons == ("valid_folds", "positive_fold_ratio")
    assert zero_valid.positive_fold_ratio is None
    assert zero_valid.passed is False

    # valid>0, positive=0 → 仅单 reason
    zero_positive = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=2, positive_folds=0, oos_sharpe=1.0, oos_max_drawdown=0.1, trades=100
        )
    )
    assert zero_positive.reasons == ("positive_fold_ratio",)

    # 全失败 → 固定顺序
    all_fail = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=1, positive_folds=0, oos_sharpe=-1.0, oos_max_drawdown=0.5, trades=10
        )
    )
    assert all_fail.reasons == (
        "valid_folds",
        "positive_fold_ratio",
        "oos_sharpe",
        "oos_max_drawdown",
        "trades",
    )


def test_t19_release_gate_fail_closed():
    def decide(**overrides: object) -> ReleaseDecision:
        base: dict[str, object] = {
            "valid_folds": 2,
            "positive_folds": 2,
            "oos_sharpe": 1.0,
            "oos_max_drawdown": 0.1,
            "trades": 100,
        }
        base.update(overrides)
        return evaluate_release_gate(ReleaseGateInput(**base))  # type: ignore[arg-type]

    passing = decide()
    assert passing.passed is True
    assert passing.reasons == ()

    for bad_sharpe in (None, float("nan"), float("inf"), float("-inf"), -0.1):
        decision = decide(oos_sharpe=bad_sharpe)
        assert decision.reasons == ("oos_sharpe",)
        assert decision.passed is False

    for bad_dd in (None, float("nan"), float("inf"), float("-inf"), -0.01, 0.26):
        decision = decide(oos_max_drawdown=bad_dd)
        assert decision.reasons == ("oos_max_drawdown",)
        assert decision.passed is False

    for bad_trades in (None, 0, 59):
        decision = decide(trades=bad_trades)
        assert decision.reasons == ("trades",)
        assert decision.passed is False

    multi = decide(oos_sharpe=float("nan"), oos_max_drawdown=float("nan"))
    assert multi.reasons == ("oos_sharpe", "oos_max_drawdown")
    assert multi.passed is False

    scenarios = [
        passing,
        multi,
        decide(oos_sharpe=None),
        decide(trades=None),
        decide(valid_folds=0, positive_folds=0),
        decide(oos_max_drawdown=0.26),
        decide(valid_folds=3, positive_folds=2),
    ]
    for decision in scenarios:
        assert decision.passed == (decision.reasons == ())


def test_t20_custom_criteria_and_decision_json_safety():
    custom = ReleaseGateCriteria(
        min_valid_folds=1,
        min_positive_fold_ratio=0.25,
        min_oos_sharpe=-1.0,
        max_oos_max_drawdown=0.5,
        min_trades=0,
    )
    data = ReleaseGateInput(
        valid_folds=1, positive_folds=1, oos_sharpe=-0.5, oos_max_drawdown=0.4, trades=0
    )
    custom_decision = evaluate_release_gate(data, custom)
    assert custom_decision.passed is True
    assert custom_decision.reasons == ()
    default_decision = evaluate_release_gate(data)
    assert default_decision.passed is False
    assert default_decision.reasons == (
        "valid_folds",
        "oos_sharpe",
        "oos_max_drawdown",
        "trades",
    )

    nan_decision = evaluate_release_gate(
        ReleaseGateInput(
            valid_folds=0,
            positive_folds=0,
            oos_sharpe=float("nan"),
            oos_max_drawdown=float("inf"),
            trades=None,
        )
    )
    assert nan_decision.reasons == (
        "valid_folds",
        "positive_fold_ratio",
        "oos_sharpe",
        "oos_max_drawdown",
        "trades",
    )
    payload = nan_decision.to_dict()
    assert set(payload) == {
        "passed",
        "reasons",
        "valid_folds",
        "positive_folds",
        "positive_fold_ratio",
        "oos_sharpe",
        "oos_max_drawdown",
        "trades",
    }
    assert payload["passed"] is False
    assert payload["reasons"] == [
        "valid_folds",
        "positive_fold_ratio",
        "oos_sharpe",
        "oos_max_drawdown",
        "trades",
    ]
    assert payload["positive_fold_ratio"] is None
    assert payload["oos_sharpe"] is None
    assert payload["oos_max_drawdown"] is None
    assert payload["trades"] is None
    encoded = json.dumps(payload, allow_nan=False)
    assert json.loads(encoded) == payload

    # 直接构造含 NaN/Inf 的 ReleaseDecision 也归一 None
    direct = ReleaseDecision(
        passed=False,
        reasons=("oos_sharpe",),
        valid_folds=1,
        positive_folds=1,
        positive_fold_ratio=float("nan"),
        oos_sharpe=float("inf"),
        oos_max_drawdown=float("-inf"),
        trades=None,
    )
    direct_payload = direct.to_dict()
    assert direct_payload["positive_fold_ratio"] is None
    assert direct_payload["oos_sharpe"] is None
    assert direct_payload["oos_max_drawdown"] is None
    assert direct_payload["trades"] is None
    json.dumps(direct_payload, allow_nan=False)

    finite = custom_decision.to_dict()
    assert finite["passed"] is True
    assert finite["reasons"] == []
    assert finite["valid_folds"] == 1
    assert finite["positive_folds"] == 1
    assert finite["positive_fold_ratio"] == pytest.approx(1.0)
    assert finite["oos_sharpe"] == pytest.approx(-0.5)
    assert finite["oos_max_drawdown"] == pytest.approx(0.4)
    assert finite["trades"] == 0
    json.dumps(finite, allow_nan=False)

    bad_decisions = [
        {
            "passed": "yes",
            "reasons": (),
            "valid_folds": 0,
            "positive_folds": 0,
            "positive_fold_ratio": None,
            "oos_sharpe": None,
            "oos_max_drawdown": None,
            "trades": None,
        },
        {
            "passed": False,
            "reasons": ["x"],
            "valid_folds": 0,
            "positive_folds": 0,
            "positive_fold_ratio": None,
            "oos_sharpe": None,
            "oos_max_drawdown": None,
            "trades": None,
        },
        {
            "passed": False,
            "reasons": (),
            "valid_folds": 1,
            "positive_folds": 2,
            "positive_fold_ratio": None,
            "oos_sharpe": None,
            "oos_max_drawdown": None,
            "trades": None,
        },
        {
            "passed": False,
            "reasons": (),
            "valid_folds": 0,
            "positive_folds": 0,
            "positive_fold_ratio": True,
            "oos_sharpe": None,
            "oos_max_drawdown": None,
            "trades": None,
        },
        {
            "passed": False,
            "reasons": (),
            "valid_folds": 0,
            "positive_folds": 0,
            "positive_fold_ratio": None,
            "oos_sharpe": None,
            "oos_max_drawdown": None,
            "trades": -1,
        },
    ]
    for kwargs in bad_decisions:
        with pytest.raises(NestedWalkForwardError):
            ReleaseDecision(**kwargs)  # type: ignore[arg-type]
