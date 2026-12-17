"""P-064c M5 路线②：no-regret 集成驱动 + ``StrategyAllocatorPolicy`` 适配器（10 例，T-15..T-24）。

红→绿（F5）：S1 仅落本文件 → collection error（``core.calibration`` / ``agents.calibration_adapter``
不存在）；S2 落 C-1/C-2 → S3 绿 10 passed；不参数化（循环在单测试内）以保持 collect 精确 +10。

口径锚点（DESIGN §3.6/§3.7 / IMPL §3.6/§3.7）：
- 无前视：``weights_history[t] = w_t``、``portfolio_returns[t] = w_t · r_t``、
  ``update(r_t)`` 仅在观测 r_t 后产出 ``w_{t+1}``；update 恰调用 T 次、传入副本与 ISO 日期；
- 权重 simplex 校验：1D len K、有限、非负、和 ∈ [1±1e-6]（不自动归一，失败 CalibrationError）；
- 适配器 allowlist 仅 ``hedge/ftrl/ucb/mean_variance``；显式拒绝 ``thompson`` 与未知类型；
- 依赖方向：core 不 import agents；适配器单向 ``agents -> core``；sklearn 仅 onc 懒加载。
"""

from __future__ import annotations

import ast
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
import pytest

from agents.calibration_adapter import ALLOWED_ALLOCATOR_TYPES, StrategyAllocatorPolicy
from agents.strategy_allocator import StrategyAllocationManager
from core.calibration import (
    CalibrationError,
    NoRegretEnsembleResult,
    NoRegretPolicy,
    TrialReturns,
    compare_neff_estimators,
    deflated_sharpe_ratio_effective,
    estimate_neff,
    read_trial_returns,
    run_no_regret_ensemble,
    write_trial_returns,
)

REPO = Path(__file__).resolve().parents[1]


def _trial_returns(k: int = 3, t: int = 5, *, seed: int = 20261216) -> TrialReturns:
    rng = np.random.default_rng(seed)
    values = rng.normal(0.0, 0.01, size=(k, t))
    dates = pd.bdate_range("2024-01-02", periods=t)
    pids = tuple(f"s{i}" for i in range(k))
    return TrialReturns("sid-ens", pids, dates, values)


class _UniformPolicy:
    """均匀权重假 policy（可带自定义 name/parameters）。"""

    def __init__(
        self, *, name: str = "uniform", parameters: Mapping[str, Any] | None = None
    ) -> None:
        self.name = name
        self.parameters: Mapping[str, Any] = (
            {"kind": "uniform", "nested": {"x": 1}} if parameters is None else parameters
        )

    def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
        n = len(period_returns)
        return np.full(n, 1.0 / n, dtype=np.float64)


def _top_level_modules(tree: ast.Module) -> set[str]:
    mods: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module or "")
    return mods


def _imports_with_scope(tree: ast.Module) -> list[tuple[str, str | None]]:
    """返回 (module, 所在最内层函数名或 None) 列表。"""
    out: list[tuple[str, str | None]] = []

    def visit(node: ast.AST, func: str | None) -> None:
        if isinstance(node, ast.FunctionDef):
            for child in node.body:
                visit(child, node.name)
            return
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.append((alias.name, func))
            return
        if isinstance(node, ast.ImportFrom):
            mod = ("." * node.level) + (node.module or "")
            out.append((mod, func))
            return
        for child in ast.iter_child_nodes(node):
            visit(child, func)

    for stmt in tree.body:
        visit(stmt, None)
    return out


# ---------------------------------------------------------------- T-15
def test_t15_run_no_regret_ensemble_happy_path() -> None:
    """T-15 驱动 happy path：权重/组合收益/final_weights/update 恰 T 次/无前视/参数副本。"""
    tr = _trial_returns(k=3, t=5)
    k, t_len = tr.values.shape

    class _MomentumPolicy:
        name = "momentum-fake"
        parameters = {"rule": "positive_part_normalized", "nested": {"lr": 0.5}}

        def __init__(self) -> None:
            self.calls: list[tuple[np.ndarray, str | None]] = []
            self.returned: list[np.ndarray] = []

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            arr = np.asarray(period_returns, dtype=np.float64)
            self.calls.append((period_returns, date))
            pos = np.maximum(arr, 0.0) + 1e-3
            nxt = pos / pos.sum()
            self.returned.append(nxt.copy())
            return nxt

    policy = _MomentumPolicy()
    result = run_no_regret_ensemble(tr, policy=policy)
    assert isinstance(result, NoRegretEnsembleResult)
    assert result.param_ids == tr.param_ids
    assert result.dates.equals(tr.dates)
    assert list(result.weights_history.columns) == list(tr.param_ids)
    assert result.weights_history.index.equals(tr.dates)
    assert result.weights_history.shape == (t_len, k)
    assert result.portfolio_returns.index.equals(tr.dates)
    assert len(result.portfolio_returns) == t_len
    assert result.policy_name == "momentum-fake"
    assert result.parameters == {"rule": "positive_part_normalized", "nested": {"lr": 0.5}}

    w = result.weights_history.to_numpy(dtype=np.float64)
    port = result.portfolio_returns.to_numpy(dtype=np.float64)
    # portfolio_returns 逐位等于 w_t · r_t
    for t in range(t_len):
        assert port[t] == float(np.dot(w[t], tr.values[:, t]))
    # 第 0 期应用权重 = 均匀 1/K（initial_weights=None）
    assert np.array_equal(w[0], np.full(k, 1.0 / k))
    # update 恰调用 T 次；第 t 次收到 r_t（副本，不与 tr 共享内存）与 ISO 日期
    assert len(policy.calls) == t_len
    for t, (arg, date_str) in enumerate(policy.calls):
        assert isinstance(arg, np.ndarray) and arg.shape == (k,)
        assert np.array_equal(arg, tr.values[:, t])
        assert not np.shares_memory(arg, tr.values)
        assert date_str == tr.dates[t].strftime("%Y-%m-%d")
    # 无前视：weights_history[t+1] 恰为第 t 次 update 返回值（只依赖 r_0..r_t）
    for t in range(1, t_len):
        assert np.array_equal(w[t], policy.returned[t - 1])
    assert result.final_weights == tuple(float(x) for x in policy.returned[t_len - 1])


# ---------------------------------------------------------------- T-16
def test_t16_initial_weights_and_single_trial() -> None:
    """T-16 initial_weights：None→1/K、自定义作第 0 期权重、非法拒绝；K=1 合法。"""
    tr = _trial_returns(k=3, t=4)
    res_none = run_no_regret_ensemble(tr, policy=_UniformPolicy())
    assert np.array_equal(
        res_none.weights_history.to_numpy(dtype=np.float64)[0], np.full(3, 1.0 / 3.0)
    )

    custom = [0.2, 0.3, 0.5]
    res_custom = run_no_regret_ensemble(tr, policy=_UniformPolicy(), initial_weights=custom)
    w = res_custom.weights_history.to_numpy(dtype=np.float64)
    assert np.array_equal(w[0], np.array(custom, dtype=np.float64))
    for t in range(1, 4):
        assert np.array_equal(w[t], np.full(3, 1.0 / 3.0))
    assert res_custom.portfolio_returns.iloc[0] == float(np.dot(custom, tr.values[:, 0]))

    for bad in (
        [0.5, 0.5],
        [0.5, 0.5, 0.5, 0.0],
        [1.1, -0.1, 0.0],
        [0.5, 0.5, np.nan],
        [0.5, 0.5, 1e-3],
        [True, False, False],
    ):
        with pytest.raises(CalibrationError):
            run_no_regret_ensemble(
                tr, policy=_UniformPolicy(), initial_weights=bad  # type: ignore[arg-type]
            )

    # K=1 单 trial：权重恒 1、收益等于唯一 trial、最终权重 (1.0,)
    one = TrialReturns(
        "sid-k1", ("only",), pd.bdate_range("2024-01-02", periods=3), [[0.01, -0.02, 0.03]]
    )
    res_k1 = run_no_regret_ensemble(one, policy=_UniformPolicy())
    assert res_k1.weights_history.shape == (3, 1)
    assert np.array_equal(res_k1.weights_history.to_numpy(dtype=np.float64), np.ones((3, 1)))
    assert np.array_equal(res_k1.portfolio_returns.to_numpy(dtype=np.float64), one.values[0])
    assert res_k1.final_weights == (1.0,)


# ---------------------------------------------------------------- T-17
def test_t17_policy_contract_and_exception_propagation() -> None:
    """T-17 policy 契约校验/异常传播：缺 name/parameters/update、非 JSON-safe、非法返回、异常原样传播。"""
    tr = _trial_returns(k=2, t=3)
    baseline = tr.values.copy()

    class _NoName:
        parameters = {}

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            return np.array([0.5, 0.5])

    with pytest.raises(CalibrationError):
        run_no_regret_ensemble(tr, policy=_NoName())  # type: ignore[arg-type]

    class _EmptyName:
        name = "   "
        parameters = {}

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            return np.array([0.5, 0.5])

    with pytest.raises(CalibrationError):
        run_no_regret_ensemble(tr, policy=_EmptyName())  # type: ignore[arg-type]

    class _NoParams:
        name = "no-params"

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            return np.array([0.5, 0.5])

    with pytest.raises(CalibrationError):
        run_no_regret_ensemble(tr, policy=_NoParams())  # type: ignore[arg-type]

    for bad_params in ({"bad": float("nan")}, {"x": object()}, [1, 2], {"x": np.array([1.0])}):

        class _BadParams:
            name = "bad-params"
            parameters = bad_params

            def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
                return np.array([0.5, 0.5])

        with pytest.raises(CalibrationError):
            run_no_regret_ensemble(tr, policy=_BadParams())  # type: ignore[arg-type]

    class _NoUpdate:
        name = "no-update"
        parameters = {}

    with pytest.raises(CalibrationError):
        run_no_regret_ensemble(tr, policy=_NoUpdate())  # type: ignore[arg-type]

    bad_returns = (
        np.array([0.5]),
        np.array([-0.1, 1.1]),
        np.array([np.nan, 0.5]),
        np.array([0.4, 0.4]),
        np.array(["a", "b"]),
        np.array([True, False]),
    )
    for bad in bad_returns:

        class _BadPolicy:
            name = "bad-return"
            parameters = {}

            def update(
                self, period_returns: np.ndarray, *, date: str | None = None, _bad=bad
            ) -> np.ndarray:
                return _bad

        with pytest.raises(CalibrationError) as excinfo:
            run_no_regret_ensemble(tr, policy=_BadPolicy())  # type: ignore[arg-type]
        msg = str(excinfo.value)
        assert "bad-return" in msg and "t=0" in msg

    class _BoomError(Exception):
        pass

    class _BoomPolicy:
        name = "boom"
        parameters = {}

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            raise _BoomError("policy-boom")

    with pytest.raises(_BoomError, match="policy-boom"):
        run_no_regret_ensemble(tr, policy=_BoomPolicy())  # type: ignore[arg-type]

    # 策略可改自己的入参副本，但不得污染调用方 TrialReturns
    class _MutatingPolicy:
        name = "mutator"
        parameters = {}

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            period_returns[:] = 999.0
            return np.array([0.5, 0.5])

    res = run_no_regret_ensemble(tr, policy=_MutatingPolicy())  # type: ignore[arg-type]
    assert np.array_equal(tr.values, baseline)
    assert res.portfolio_returns.index.equals(tr.dates)


# ---------------------------------------------------------------- T-18
def test_t18_ensemble_result_validation_and_to_dict() -> None:
    """T-18 NoRegretEnsembleResult 构造校验/to_dict JSON-safe/深拷贝隔离。"""
    tr = _trial_returns(k=2, t=3)
    res = run_no_regret_ensemble(tr, policy=_UniformPolicy())
    k, t_len = 2, 3
    pids = tr.param_ids
    dates = tr.dates

    def _kw(**overrides: Any) -> dict[str, Any]:
        base: dict[str, Any] = {
            "param_ids": pids,
            "dates": dates,
            "weights_history": res.weights_history.copy(),
            "portfolio_returns": res.portfolio_returns.copy(),
            "final_weights": res.final_weights,
            "policy_name": res.policy_name,
            "parameters": res.parameters,
        }
        base.update(overrides)
        return base

    # 合法重建（同字段）
    rebuilt = NoRegretEnsembleResult(**_kw())
    assert np.array_equal(
        rebuilt.weights_history.to_numpy(dtype=np.float64),
        res.weights_history.to_numpy(dtype=np.float64),
    )

    w = res.weights_history.copy()
    w_neg = res.weights_history.copy()
    w_neg.iloc[0, 0] = -0.1
    w_neg.iloc[0, 1] = 1.1
    w_sum = res.weights_history.copy()
    w_sum.iloc[0, 0] = w_sum.iloc[0, 0] + 0.5
    w_nan = res.weights_history.copy()
    w_nan.iloc[0, 0] = np.nan
    w_shift_index = res.weights_history.copy()
    w_shift_index.index = pd.bdate_range("2024-02-01", periods=t_len)
    w_cols = res.weights_history.copy()
    w_cols.columns = list(reversed(list(pids)))

    s = res.portfolio_returns.copy()
    s_bad_index = res.portfolio_returns.copy()
    s_bad_index.index = pd.bdate_range("2024-02-01", periods=t_len)
    s_inf = res.portfolio_returns.copy()
    s_inf.iloc[0] = np.inf

    bad_kwargs = (
        _kw(weights_history=w.iloc[:-1]),  # 形状错
        _kw(weights_history=w_cols),  # 列名/顺序错
        _kw(weights_history=w_shift_index),  # index 不等
        _kw(weights_history=w_neg),  # 负权重
        _kw(weights_history=w_sum),  # 行和偏离
        _kw(weights_history=w_nan),  # 非有限
        _kw(weights_history=w.to_numpy()),  # 非 DataFrame
        _kw(
            weights_history=pd.DataFrame(
                np.ones((t_len, k), dtype=bool), index=dates, columns=list(pids)
            )
        ),  # bool dtype
        _kw(portfolio_returns=s.iloc[:-1]),  # 长度错
        _kw(portfolio_returns=s_bad_index),  # index 不等
        _kw(portfolio_returns=s_inf),  # 非有限
        _kw(portfolio_returns=s.to_numpy()),  # 非 Series
        _kw(final_weights=(0.5,)),  # 长度错
        _kw(final_weights=(1.5, -0.5)),  # 负
        _kw(final_weights=(0.5, 0.6)),  # 和偏离
        _kw(final_weights=(float("nan"), 0.5)),  # 非有限
        _kw(policy_name=""),  # 空名
        _kw(parameters={"bad": float("nan")}),  # 非 JSON-safe
        _kw(parameters={"x": np.array([1.0])}),  # 非 JSON-safe
        _kw(parameters=[1, 2]),  # 非 Mapping
        _kw(param_ids=("a", "a")),  # 重复
        _kw(param_ids=("a", "b", "c")),  # 与 values 行数不符
        _kw(dates=dates.tz_localize("UTC")),  # tz-aware
        _kw(dates=pd.DatetimeIndex([dates[1], dates[0], dates[2]])),  # 非单调
    )
    for kwargs in bad_kwargs:
        with pytest.raises(CalibrationError):
            NoRegretEnsembleResult(**kwargs)

    payload = res.to_dict()
    assert set(payload) == {
        "param_ids",
        "dates",
        "weights_history",
        "portfolio_returns",
        "final_weights",
        "policy_name",
        "parameters",
    }
    assert payload["param_ids"] == list(res.param_ids)
    assert payload["dates"] == [d.strftime("%Y-%m-%d") for d in res.dates]
    assert payload["weights_history"] == [
        [float(x) for x in row] for row in res.weights_history.to_numpy(dtype=np.float64)
    ]
    assert payload["portfolio_returns"] == [
        float(x) for x in res.portfolio_returns.to_numpy(dtype=np.float64)
    ]
    assert payload["final_weights"] == [float(x) for x in res.final_weights]
    assert payload["policy_name"] == res.policy_name
    assert payload["parameters"] == {"kind": "uniform", "nested": {"x": 1}}
    assert json.dumps(payload, allow_nan=False)
    # to_dict 深拷贝隔离：改返回 dict 不影响内部
    payload["weights_history"][0][0] = 999.0
    payload["parameters"]["nested"]["x"] = 999
    fresh = res.to_dict()
    assert fresh["weights_history"][0][0] != 999.0
    assert fresh["parameters"]["nested"]["x"] == 1

    # 构造深拷贝隔离：改入参对象不影响结果内部
    params_in = {"nested": {"x": 1}}
    w_in = res.weights_history.copy()
    p_in = res.portfolio_returns.copy()
    result2 = NoRegretEnsembleResult(
        param_ids=pids,
        dates=dates,
        weights_history=w_in,
        portfolio_returns=p_in,
        final_weights=res.final_weights,
        policy_name=res.policy_name,
        parameters=params_in,
    )
    w_in.iloc[0, 0] = 999.0
    p_in.iloc[0] = 999.0
    params_in["nested"]["x"] = 999
    assert result2.weights_history.iloc[0, 0] != 999.0
    assert result2.portfolio_returns.iloc[0] != 999.0
    assert result2.to_dict()["parameters"]["nested"]["x"] == 1


# ---------------------------------------------------------------- T-19
def test_t19_adapter_parity_with_manager() -> None:
    """T-19 适配器对拍：四类 allowlist 分配器每步权重/portfolio_returns 与 manager 逐位相等。"""
    assert ALLOWED_ALLOCATOR_TYPES == ("hedge", "ftrl", "ucb", "mean_variance")
    names = ["a", "b", "c"]
    t_len = 20
    rng = np.random.default_rng(20261216)
    returns = rng.normal(0.0, 0.01, size=(t_len, 3))
    dates = pd.bdate_range("2024-01-02", periods=t_len)
    kwargs_by_type: dict[str, dict[str, Any]] = {
        "hedge": {"learning_rate": 0.07},
        "ftrl": {"learning_rate": 0.05},
        "ucb": {"exploration_coeff": 1.5},
        "mean_variance": {"risk_aversion": 2.0},
    }
    for allocator_type in ALLOWED_ALLOCATOR_TYPES:
        kwargs = kwargs_by_type[allocator_type]
        policy = StrategyAllocatorPolicy(
            names, allocator_type=allocator_type, adapt_meta=True, **kwargs
        )
        manager = StrategyAllocationManager(list(names), allocator_type=allocator_type, **kwargs)
        assert policy.name == f"strategy_allocator:{allocator_type}"
        params = policy.parameters
        assert params["allocator_type"] == allocator_type
        assert params["adapt_meta"] is True
        assert params["allocator_kwargs"] == kwargs
        # parameters 对外返回深拷贝
        params["allocator_kwargs"]["learning_rate"] = 999.0
        assert policy.parameters["allocator_kwargs"] == kwargs
        # 每步权重逐位相等
        for i in range(t_len):
            w_policy = policy.update(
                np.array(returns[i], copy=True), date=dates[i].strftime("%Y-%m-%d")
            )
            w_manager = manager.update(
                np.array(returns[i], copy=True),
                date=dates[i].to_pydatetime(),
                adapt_meta=True,
            )
            assert w_policy.shape == (3,)
            assert np.array_equal(w_policy, np.asarray(w_manager, dtype=np.float64))

        # driver 端到端：portfolio_returns 与 manager 逐位相等；权重历史对齐
        policy2 = StrategyAllocatorPolicy(
            names, allocator_type=allocator_type, adapt_meta=True, **kwargs
        )
        manager2 = StrategyAllocationManager(list(names), allocator_type=allocator_type, **kwargs)
        tr = TrialReturns("sid-t19", tuple(names), dates, returns.T)
        result = run_no_regret_ensemble(tr, policy=policy2)
        for i in range(t_len):
            manager2.update(
                np.array(returns[i], copy=True),
                date=dates[i].to_pydatetime(),
                adapt_meta=True,
            )
        assert np.array_equal(
            result.portfolio_returns.to_numpy(dtype=np.float64),
            np.asarray(manager2.portfolio_returns, dtype=np.float64),
        )
        w_hist = result.weights_history.to_numpy(dtype=np.float64)
        assert len(manager2.weight_history) == t_len
        assert np.array_equal(w_hist[0], np.full(3, 1.0 / 3.0))
        for i in range(t_len - 1):
            assert np.array_equal(w_hist[i + 1], manager2.weight_history[i][1])
        assert np.array_equal(np.array(result.final_weights), manager2.weight_history[t_len - 1][1])


# ---------------------------------------------------------------- T-20
def test_t20_adapter_validation_and_rejections(monkeypatch) -> None:
    """T-20 适配器校验/禁用项：策略名/thompson/未知类型/adapt_meta/kwargs/收益/日期。"""
    for bad_names in ([], (), ["a", "a"], ["a", ""], ["a", "  "], ["a", 3], "ab"):
        with pytest.raises(CalibrationError):
            StrategyAllocatorPolicy(bad_names)  # type: ignore[arg-type]

    with pytest.raises(CalibrationError, match="thompson"):
        StrategyAllocatorPolicy(["a", "b"], allocator_type="thompson")
    with pytest.raises(CalibrationError, match="bogus"):
        StrategyAllocatorPolicy(["a", "b"], allocator_type="bogus")
    with pytest.raises(CalibrationError, match="adapt_meta"):
        StrategyAllocatorPolicy(["a", "b"], adapt_meta="yes")  # type: ignore[arg-type]
    for bad_kwargs in (
        {"learning_rate": np.array([0.1])},
        {"learning_rate": float("nan")},
        {"learning_rate": object()},
        {"extra_dict": {1: "bad-key"}},
    ):
        with pytest.raises(CalibrationError):
            StrategyAllocatorPolicy(["a", "b"], **bad_kwargs)

    # allocator_kwargs 递归 JSON-safe 归一（None/bool/str/int/list/dict 合法并记录；深拷贝隔离）
    rich_policy = StrategyAllocatorPolicy(
        ["a", "b"],
        allocator_type="hedge",
        learning_rate=0.1,
        extra_flag=True,
        extra_none=None,
        extra_text="x",
        extra_int=3,
        extra_list=[1, 2.5, "s"],
        extra_dict={"nested": {"k": [None, True, 4]}},
    )
    rich_params = rich_policy.parameters
    assert rich_params["allocator_kwargs"] == {
        "learning_rate": 0.1,
        "extra_flag": True,
        "extra_none": None,
        "extra_text": "x",
        "extra_int": 3,
        "extra_list": [1, 2.5, "s"],
        "extra_dict": {"nested": {"k": [None, True, 4]}},
    }
    rich_params["allocator_kwargs"]["extra_list"].append(99)
    assert rich_policy.parameters["allocator_kwargs"]["extra_list"] == [1, 2.5, "s"]

    # Step 10 P3-4：manager 收到**原始** kwargs（tuple 等类型不被 JSON 归一改写）；
    # 对外 parameters 仍为 JSON-safe 归一副本
    captured: dict[str, Any] = {}
    original_init = StrategyAllocationManager.__init__

    def spy_init(self, strategy_names, allocator_type="ftrl", **kwargs):
        captured["names"] = strategy_names
        captured["allocator_type"] = allocator_type
        captured["kwargs"] = kwargs
        return original_init(self, strategy_names, allocator_type, **kwargs)

    monkeypatch.setattr(StrategyAllocationManager, "__init__", spy_init)
    spy_policy = StrategyAllocatorPolicy(
        ["a", "b"], allocator_type="hedge", learning_rate=0.07, tags=("x", "y")
    )
    monkeypatch.undo()
    assert captured["allocator_type"] == "hedge"
    assert captured["names"] == ["a", "b"]
    assert captured["kwargs"]["learning_rate"] == 0.07
    assert captured["kwargs"]["tags"] == ("x", "y")  # tuple 原样传入，未被归一为 list
    assert isinstance(captured["kwargs"]["tags"], tuple)
    assert spy_policy.parameters["allocator_kwargs"]["tags"] == ["x", "y"]
    # 传入 manager 的 kwargs 与 policy 内部隔离
    captured["kwargs"]["tags"] = ("changed",)
    assert spy_policy.parameters["allocator_kwargs"]["tags"] == ["x", "y"]

    policy = StrategyAllocatorPolicy(["a", "b", "c"], allocator_type="hedge")
    for bad_returns in (
        np.array([0.1, 0.2]),
        np.array([0.1, np.nan, 0.2]),
        np.array([0.1, np.inf, 0.2]),
        np.zeros((2, 3)),
        np.array([True, False, True]),
        np.array(["x", "y", "z"]),
        [[0.1, 0.2], [0.3]],
    ):
        with pytest.raises(CalibrationError):
            policy.update(bad_returns)  # type: ignore[arg-type]
    with pytest.raises(CalibrationError):
        policy.update(np.array([0.01, -0.02, 0.0]), date="not-a-date")
    with pytest.raises(CalibrationError):
        policy.update(np.array([0.01, -0.02, 0.0]), date=123)  # type: ignore[arg-type]

    # manager.update 返回非法权重 → 适配器 fail-loud（CalibrationError 含固定 label）
    for bad_w in (
        [[1, 2], [3]],
        np.array([0.5]),
        np.array([[0.5, 0.5]]),
        np.array([True, False]),
        np.array(["a", "b"]),
        np.array([np.nan, 0.5]),
        np.array([-0.1, 1.1]),
        np.array([0.4, 0.4]),
    ):

        def fake_update(self, strategy_returns, date=None, adapt_meta=True, _bad=bad_w):
            return _bad

        monkeypatch.setattr(StrategyAllocationManager, "update", fake_update)
        p_bad = StrategyAllocatorPolicy(["a", "b"], allocator_type="hedge")
        with pytest.raises(CalibrationError, match="StrategyAllocatorPolicy.update 返回值"):
            p_bad.update(np.array([0.01, -0.02]))
    monkeypatch.undo()

    # date=None 与 ISO date 均合法且权重一致；差异在 manager 的 weight_history 记录
    p_none = StrategyAllocatorPolicy(["a", "b"], allocator_type="hedge")
    p_iso = StrategyAllocatorPolicy(["a", "b"], allocator_type="hedge")
    for r in ([0.01, -0.02], [-0.01, 0.02]):
        w_none = p_none.update(np.array(r), date=None)
        w_iso = p_iso.update(np.array(r), date="2024-01-02")
        assert np.array_equal(w_none, w_iso)
        assert w_none.shape == (2,)
        assert w_none.sum() == pytest.approx(1.0, abs=1e-9)

    mgr_none = StrategyAllocationManager(["a", "b"], allocator_type="hedge")
    mgr_none.update(np.array([0.01, -0.02]), date=None, adapt_meta=True)
    mgr_none.update(np.array([-0.01, 0.02]), date=None, adapt_meta=True)
    assert mgr_none.weight_history == []
    mgr_dated = StrategyAllocationManager(["a", "b"], allocator_type="hedge")
    mgr_dated.update(np.array([0.01, -0.02]), date=datetime(2024, 1, 2), adapt_meta=True)
    assert len(mgr_dated.weight_history) == 1
    assert mgr_dated.weight_history[0][0] == datetime(2024, 1, 2)
    assert isinstance(mgr_dated.weight_history[0][0], datetime)


# ---------------------------------------------------------------- T-21
def test_t21_static_dependency_guards() -> None:
    """T-21 零新依赖/方向静态守卫：AST 顶层 import 允许集、sklearn 懒加载、core 无 agents import。"""
    cal_path = REPO / "core" / "calibration.py"
    adapt_path = REPO / "agents" / "calibration_adapter.py"
    cal_tree = ast.parse(cal_path.read_text(encoding="utf-8"))
    adapt_tree = ast.parse(adapt_path.read_text(encoding="utf-8"))

    cal_top = _top_level_modules(cal_tree)
    cal_allowed = {
        "__future__",
        "math",
        "dataclasses",
        "pathlib",
        "typing",
        "numpy",
        "pandas",
        "scipy.spatial.distance",
        "core.trials",
    }
    assert cal_top <= cal_allowed, sorted(cal_top - cal_allowed)
    assert "core.trials" in cal_top
    for mod in cal_top:
        for bad in (
            "agents",
            "batch_backtest",
            "live",
            "services",
            "strategies",
            "core.engine_v2",
            "core.validation",
            "core.selection",
            "core.nested_walk_forward",
            "core.oos",
            "core.lifecycle",
            "core.trial_ledger",
        ):
            assert mod != bad and not mod.startswith(bad + "."), mod

    # sklearn 仅 onc 懒加载：任何 sklearn import 必须位于 _estimate_onc_k 函数体内
    cal_imports = _imports_with_scope(cal_tree)
    sklearn_scopes = [
        func for mod, func in cal_imports if mod == "sklearn" or mod.startswith("sklearn.")
    ]
    assert sklearn_scopes, "应存在 onc 懒加载 sklearn import"
    assert all(func == "_estimate_onc_k" for func in sklearn_scopes), sklearn_scopes
    assert all(mod != "sklearn" and not mod.startswith("sklearn.") for mod in cal_top)
    # 无网络/子进程/外部依赖 import
    forbidden_net = ("requests", "httpx", "urllib", "socket", "openai", "anthropic", "subprocess")
    for mod, _func in cal_imports:
        assert not any(mod == f or mod.startswith(f + ".") for f in forbidden_net), mod

    adapt_top = _top_level_modules(adapt_tree)
    adapt_allowed = {
        "__future__",
        "copy",
        "datetime",
        "typing",
        "numpy",
        "core.calibration",
        "agents.strategy_allocator",
    }
    assert adapt_top <= adapt_allowed, sorted(adapt_top - adapt_allowed)
    assert "core.calibration" in adapt_top
    assert "agents.strategy_allocator" in adapt_top

    adapt_imports = _imports_with_scope(adapt_tree)
    for mod, _func in adapt_imports:
        assert not any(mod == f or mod.startswith(f + ".") for f in forbidden_net), mod

    # core/ 全部模块不得 import agents（AST 精确检查）
    core_dir = REPO / "core"
    py_files = sorted(core_dir.glob("*.py"))
    assert py_files
    for path in py_files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for mod, _func in _imports_with_scope(tree):
            assert mod != "agents" and not mod.startswith("agents."), f"{path.name}: {mod}"


# ---------------------------------------------------------------- T-22
def test_t22_end_to_end_m4_to_m5(tmp_path: Path) -> None:
    """T-22 M4→M5 端到端：TrialReturns→sidecar 往返→估计器→DSR→适配器 ensemble→JSON-safe。"""
    rng = np.random.default_rng(20261216)
    k, t_len = 3, 20
    values = rng.normal(0.0, 0.01, size=(k, t_len))
    dates = pd.bdate_range("2024-01-02", periods=t_len)
    tr = TrialReturns("sid-e2e", ("a", "b", "c"), dates, values)

    target = tmp_path / "returns.npz"
    write_trial_returns(target, tr)
    back = read_trial_returns(target)
    assert back.param_ids == tr.param_ids
    assert back.dates.equals(tr.dates)
    assert np.array_equal(back.values, tr.values)

    est = estimate_neff(back, method="li_ji")
    assert math.isfinite(est.n_eff)
    assert 1.0 <= est.n_eff <= float(k)
    cmp = compare_neff_estimators(back, methods=("li_ji", "participation_ratio"))
    assert [e.method for e in cmp] == ["li_ji", "participation_ratio"]
    best = int(np.argmax(values.mean(axis=1)))
    dsr = deflated_sharpe_ratio_effective(
        back.values[best], n_eff=est.n_eff, n_trials=k, trial_sharpe_ratio_std=0.02
    )
    assert math.isfinite(dsr) and 0.0 <= dsr <= 1.0

    policy = StrategyAllocatorPolicy(list(back.param_ids), allocator_type="hedge")
    result = run_no_regret_ensemble(back, policy=policy)
    assert result.policy_name == "strategy_allocator:hedge"
    assert result.weights_history.shape == (t_len, k)
    w = result.weights_history.to_numpy(dtype=np.float64)
    assert np.all(np.isfinite(w)) and np.all(w >= 0.0)
    assert np.allclose(w.sum(axis=1), 1.0, atol=1e-6)
    port = result.portfolio_returns.to_numpy(dtype=np.float64)
    assert np.all(np.isfinite(port))
    assert json.dumps(result.to_dict(), allow_nan=False)

    mgr = StrategyAllocationManager(["a", "b", "c"], allocator_type="hedge")
    for i in range(t_len):
        mgr.update(
            np.array(values[:, i], copy=True), date=dates[i].to_pydatetime(), adapt_meta=True
        )
    assert np.array_equal(port, np.asarray(mgr.portfolio_returns, dtype=np.float64))


# ---------------------------------------------------------------- T-23
def test_t23_estimator_sensitivity() -> None:
    """T-23 估计器敏感性：分块相关收益 li_ji/PR ≠ K 且与单独调用一致；DSR 随估计器不同。"""
    rng = np.random.default_rng(20261216)
    k, t_len = 6, 60
    common1 = rng.normal(0.0, 0.01, size=t_len)
    common2 = rng.normal(0.0, 0.01, size=t_len)
    values = np.empty((k, t_len), dtype=np.float64)
    for i in range(k):
        common = common1 if i < 3 else common2
        values[i] = common + rng.normal(0.0, 0.003, size=t_len)

    est_li = estimate_neff(values, method="li_ji")
    est_pr = estimate_neff(values, method="participation_ratio")
    estimates = compare_neff_estimators(values, methods=("li_ji", "participation_ratio"))
    assert [e.method for e in estimates] == ["li_ji", "participation_ratio"]
    assert estimates[0] == est_li
    assert estimates[1] == est_pr
    assert 1.0 <= est_li.n_eff <= float(k)
    assert 1.0 <= est_pr.n_eff <= float(k)
    assert est_li.n_eff < float(k) - 1e-6
    assert est_pr.n_eff < float(k) - 1e-6
    assert est_li.n_eff != est_pr.n_eff

    best = int(np.argmax(values.mean(axis=1)))
    sigma = 0.02
    dsr_li = deflated_sharpe_ratio_effective(
        values[best], n_eff=est_li.n_eff, n_trials=k, trial_sharpe_ratio_std=sigma
    )
    dsr_pr = deflated_sharpe_ratio_effective(
        values[best], n_eff=est_pr.n_eff, n_trials=k, trial_sharpe_ratio_std=sigma
    )
    assert math.isfinite(dsr_li) and math.isfinite(dsr_pr)
    assert 0.0 <= dsr_li <= 1.0 and 0.0 <= dsr_pr <= 1.0
    assert dsr_li != dsr_pr
    assert dsr_li == deflated_sharpe_ratio_effective(
        values[best], n_eff=estimates[0].n_eff, n_trials=k, trial_sharpe_ratio_std=sigma
    )


# ---------------------------------------------------------------- T-24
def test_t24_adapter_core_combination_and_boundaries() -> None:
    """T-24 适配器+核心组合/边界：K=2,T=5 结果合法/重复调用逐位可复现/非 TrialReturns/缺 parameters。"""
    dates = pd.bdate_range("2024-01-02", periods=5)
    values = np.array(
        [
            [0.01, -0.02, 0.015, 0.0, 0.02],
            [-0.005, 0.012, -0.01, 0.008, 0.004],
        ],
        dtype=np.float64,
    )
    tr = TrialReturns("sid-t24", ("x", "y"), dates, values)

    p1 = StrategyAllocatorPolicy(["x", "y"], allocator_type="ftrl")
    r1 = run_no_regret_ensemble(tr, policy=p1)
    p2 = StrategyAllocatorPolicy(["x", "y"], allocator_type="ftrl")
    r2 = run_no_regret_ensemble(tr, policy=p2)
    assert np.array_equal(
        r1.weights_history.to_numpy(dtype=np.float64),
        r2.weights_history.to_numpy(dtype=np.float64),
    )
    assert np.array_equal(
        r1.portfolio_returns.to_numpy(dtype=np.float64),
        r2.portfolio_returns.to_numpy(dtype=np.float64),
    )
    assert r1.final_weights == r2.final_weights

    rebuilt = NoRegretEnsembleResult(
        param_ids=r1.param_ids,
        dates=r1.dates,
        weights_history=r1.weights_history.copy(),
        portfolio_returns=r1.portfolio_returns.copy(),
        final_weights=r1.final_weights,
        policy_name=r1.policy_name,
        parameters=r1.parameters,
    )
    assert rebuilt.param_ids == r1.param_ids
    assert rebuilt.dates.equals(r1.dates)
    assert np.array_equal(
        rebuilt.weights_history.to_numpy(dtype=np.float64),
        r1.weights_history.to_numpy(dtype=np.float64),
    )
    assert np.array_equal(
        rebuilt.portfolio_returns.to_numpy(dtype=np.float64),
        r1.portfolio_returns.to_numpy(dtype=np.float64),
    )
    assert rebuilt.final_weights == r1.final_weights
    assert rebuilt.policy_name == r1.policy_name
    assert rebuilt.parameters == r1.parameters

    with pytest.raises(CalibrationError):
        run_no_regret_ensemble(values, policy=StrategyAllocatorPolicy(["x", "y"]))  # type: ignore[arg-type]

    class _MissingParams:
        name = "no-params"

        def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
            return np.array([0.5, 0.5])

    with pytest.raises(CalibrationError):
        run_no_regret_ensemble(tr, policy=_MissingParams())  # type: ignore[arg-type]

    # NoRegretPolicy 协议符号存在（类型契约：声明 name/parameters/update）
    assert NoRegretPolicy.__name__ == "NoRegretPolicy"
    assert "update" in NoRegretPolicy.__dict__
    assert "name" in NoRegretPolicy.__annotations__ or hasattr(NoRegretPolicy, "name")
