"""P-064a：选择偏差固定 N 最小集（M1 假设类 / M2 预注册 / M3 provenance）测试（14 例，T-1..T-14）。

口径锚点：DESIGN_p064a §3-§5 / IMPL_p064a §5。
- M1：HypothesisSpec 可复算候选；绑定 run_param_grid 候选全等 + 禁窗口键。
- M2：Preregistration 不可篡改（content_hash）/ 不可覆盖 / 窗口早于确认集 /
  ConfirmationLedger 一次性消费（每次读盘）。
- M3：TrialRecord 加法 provenance 字段（JSONL 仅非 None 写入；旧 12 键不变）；
  provenance_active 门控；per-trial data_fp 缓存。
"""

from __future__ import annotations

import copy
import json
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from batch_backtest.engine import BatchBacktestEngine
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.selection import (
    CONFIRM_ACCESS_FILENAME,
    PREREG_FILENAME,
    ConfirmationAlreadyUsedError,
    ConfirmationLedger,
    ConfirmationSet,
    HypothesisError,
    HypothesisSpec,
    ParamDomain,
    PreregError,
    PreregViolationError,
    Preregistration,
    canonical_json,
    ensure_search_before_confirmation,
    load_preregistration,
    prereg_fingerprint,
    validate_candidates_against_prereg,
    write_preregistration,
)
from core.trial_ledger import (
    LEDGER_CSV,
    LEDGER_JSONL,
    LEDGER_SUMMARY,
    SearchOptions,
    SearchProvenance,
    TrialLedger,
    TrialRecord,
    data_fingerprint,
)
from factor_library.database import FactorDatabase

from _synth_fixture import write_factor, write_price_fixture

DATES = pd.bdate_range("2024-01-02", periods=20)
CODES = [f"00000{i}" for i in range(1, 5)]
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
CSV_HEADER = [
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
LEGACY_KEYS = {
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
NEW_KEYS = {"code_hash", "model_version", "prompt_hash", "temperature", "data_slice", "prereg_hash"}


def _write_fixture(root: Path) -> None:
    rng = np.random.default_rng(20261216)
    rets = rng.normal(0.0, 0.01, size=(len(DATES), len(CODES)))
    prices = 10.0 * np.cumprod(1.0 + rets, axis=0)
    write_price_fixture(root, DATES, CODES, prices)
    write_factor(root, "factor_value", prices, DATES, CODES)
    write_factor(root, "factor_alt", prices * 2.0, DATES, CODES)


def _cfg(root: Path, *, out: str = "out", **extra) -> BacktestConfig:
    return BacktestConfig(
        data_dir=root,
        output_dir=root / out,
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
        **extra,
    )


def _records(ledger_dir: Path) -> list[dict]:
    lines = (ledger_dir / LEDGER_JSONL).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _summary(ledger_dir: Path) -> dict:
    return json.loads((ledger_dir / LEDGER_SUMMARY).read_text(encoding="utf-8"))


def _make_prereg(tmp_path: Path, name: str = "prereg.json", **overrides) -> tuple:
    hypothesis = overrides.pop(
        "hypothesis",
        HypothesisSpec(
            spec_id="spec-1",
            domains=(ParamDomain("target_count", (1, 2)),),
            max_candidates=2,
        ),
    )
    kwargs = {
        "registration_id": "reg-1",
        "hypothesis": hypothesis,
        "n_budget": 2,
        "metric": "dsr",
        "confirm_set": ConfirmationSet(start="2025-01-01", end="2025-06-30"),
        "created_at": "2026-12-16",
    }
    kwargs.update(overrides)
    prereg = Preregistration(**kwargs)
    path = write_preregistration(tmp_path / name, prereg)
    return prereg, path


def _raise_on_target_count(monkeypatch, bad: int, exc: BaseException) -> None:
    original_run = BacktestEngineV2.run

    def fake_run(self):
        if self.cfg.optimizer.target_count == bad:
            raise exc
        return original_run(self)

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run)


# ---------------------------------------------------------------- T-1
def test_t01_hypothesis_spec_validation_and_enumeration() -> None:
    """T-1 M1 校验与枚举：顺序/计数；重复/空/轮数/上限 → HypothesisError；不物化。"""
    spec = HypothesisSpec(
        spec_id="spec-t1",
        domains=(
            ParamDomain("target_count", (1, 2)),
            ParamDomain("n_days", (3, 5)),
        ),
        max_candidates=4,
    )
    assert spec.candidate_count == 4
    assert spec.expand_candidates() == (
        {"target_count": 1, "n_days": 3},
        {"target_count": 1, "n_days": 5},
        {"target_count": 2, "n_days": 3},
        {"target_count": 2, "n_days": 5},
    )
    assert isinstance(spec.expand_candidates(), tuple)

    with pytest.raises(HypothesisError):
        ParamDomain("x", (1, 1))
    with pytest.raises(HypothesisError):
        ParamDomain("x", ())
    with pytest.raises(HypothesisError):
        HypothesisSpec(
            spec_id="dup-domain",
            domains=(ParamDomain("x", (1,)), ParamDomain("x", (2,))),
            max_candidates=2,
        )
    with pytest.raises(HypothesisError):
        HypothesisSpec(
            spec_id="rounds",
            domains=(ParamDomain("x", (1,)),),
            max_candidates=1,
            max_rounds=2,
        )
    with pytest.raises(HypothesisError):
        HypothesisSpec(
            spec_id="cap-too-small",
            domains=(ParamDomain("x", (1, 2)), ParamDomain("y", (3, 4))),
            max_candidates=3,
        )
    with pytest.raises(HypothesisError):
        HypothesisSpec(
            spec_id="cap-no-materialize",
            domains=(
                ParamDomain("a", tuple(range(1000))),
                ParamDomain("b", tuple(range(1000))),
            ),
            max_candidates=1,
        )
    with pytest.raises(HypothesisError):
        ParamDomain("", (1,))
    with pytest.raises(HypothesisError):
        ParamDomain("x", (float("nan"),))
    with pytest.raises(HypothesisError):
        ParamDomain("x", 123)  # type: ignore[arg-type]
    with pytest.raises(HypothesisError):
        HypothesisSpec(spec_id="", domains=(ParamDomain("x", (1,)),), max_candidates=1)
    with pytest.raises(HypothesisError):
        HypothesisSpec(spec_id="empty-domains", domains=(), max_candidates=1)
    with pytest.raises(HypothesisError):
        HypothesisSpec(spec_id="bad-domain", domains=("x",), max_candidates=1)  # type: ignore[arg-type]
    with pytest.raises(HypothesisError):
        HypothesisSpec(spec_id="zero-cap", domains=(ParamDomain("x", (1,)),), max_candidates=0)
    with pytest.raises(HypothesisError):
        HypothesisSpec(spec_id="bool-cap", domains=(ParamDomain("x", (1,)),), max_candidates=True)


# ---------------------------------------------------------------- T-2
def test_t02_hypothesis_roundtrip_fingerprint_and_candidate_validation() -> None:
    """T-2 M1 往返/指纹/标量归一；1/1.0/True 互异；非标量拒绝。"""
    spec = HypothesisSpec(
        spec_id="spec-t2",
        domains=(
            ParamDomain("target_count", (1, 2)),
            ParamDomain("n_days", (3,)),
        ),
        max_candidates=2,
    )
    assert HypothesisSpec.from_dict(spec.to_dict()) == spec
    assert len(spec.fingerprint) == 16
    int(spec.fingerprint, 16)
    assert (
        spec.fingerprint
        != replace(
            spec, domains=(ParamDomain("target_count", (1, 3)), ParamDomain("n_days", (3,)))
        ).fingerprint
    )
    assert spec.fingerprint != replace(spec, max_candidates=3).fingerprint
    swapped = replace(
        spec, domains=(ParamDomain("n_days", (3,)), ParamDomain("target_count", (1, 2)))
    )
    assert spec.fingerprint != swapped.fingerprint

    domain = ParamDomain.from_dict({"name": "target_count", "values": [np.int64(1), np.int64(2)]})
    assert domain.values == (1, 2)

    prereg = Preregistration(
        registration_id="reg-t2",
        hypothesis=spec,
        n_budget=2,
        metric="dsr",
        confirm_set=ConfirmationSet(start="2025-01-01", end="2025-06-30"),
        created_at="2026-12-16",
    )
    validate_candidates_against_prereg(
        prereg,
        [
            {"target_count": np.int64(1), "n_days": np.int64(3)},
            {"target_count": np.int64(2), "n_days": np.int64(3)},
        ],
    )
    for candidate in (
        [{"target_count": 1.0, "n_days": 3}, {"target_count": 2, "n_days": 3}],
        [{"target_count": [1], "n_days": 3}, {"target_count": 2, "n_days": 3}],
        [{"target_count": {"x": 1}, "n_days": 3}, {"target_count": 2, "n_days": 3}],
        [{"target_count": float("nan"), "n_days": 3}, {"target_count": 2, "n_days": 3}],
    ):
        with pytest.raises(PreregViolationError):
            validate_candidates_against_prereg(prereg, candidate)

    assert len({canonical_json(1), canonical_json(1.0), canonical_json(True)}) == 3

    with pytest.raises(HypothesisError):
        ParamDomain.from_dict({"name": "x"})
    with pytest.raises(HypothesisError):
        ParamDomain.from_dict({"name": "x", "values": "ab"})
    with pytest.raises(HypothesisError):
        HypothesisSpec.from_dict({"spec_id": "x"})
    with pytest.raises(HypothesisError):
        HypothesisSpec.from_dict({**spec.to_dict(), "domains": []})
    with pytest.raises(PreregViolationError):
        validate_candidates_against_prereg(prereg, [1, 2])  # type: ignore[list-item]
    with pytest.raises(PreregViolationError):
        validate_candidates_against_prereg(prereg, [{"": 1, "target_count": 1, "n_days": 3}])


# ---------------------------------------------------------------- T-3
def test_t03_prereg_bound_search_happy_path(tmp_path: Path) -> None:
    """T-3 M1+M2 绑定 happy path：prereg.json / prereg_hash / data_slice / summary 9 键。"""
    _write_fixture(tmp_path)
    prereg, prereg_path = _make_prereg(tmp_path, name="prereg-t3.json")
    batch = BatchBacktestEngine(_cfg(tmp_path, end_date="2024-01-31"))
    ledger_dir = tmp_path / "ledger-t3"
    results = batch.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-t3", ledger_dir=ledger_dir, prereg_path=prereg_path),
    )
    assert set(results) == {"target_count=1", "target_count=2"}
    assert load_preregistration(ledger_dir / PREREG_FILENAME) == prereg
    records = _records(ledger_dir)
    assert len(records) == 2
    for rec in records:
        assert rec["prereg_hash"] == prereg.fingerprint
        assert rec["data_slice"].startswith("*..2024-01-31;data_fp=")
        assert rec.get("code_hash") is None
        assert "code_hash" not in rec
    payload = _summary(ledger_dir)
    assert set(payload) == SUMMARY_KEYS
    assert payload["status"] == "completed"
    assert (payload["n_attempts"], payload["n_trials"]) == (2, 2)


# ---------------------------------------------------------------- T-4
def test_t04_prereg_binding_violations(tmp_path: Path) -> None:
    """T-4 M1/M2 绑定拒绝：候选多/少、窗口键、因子批 → PreregViolationError 且零副作用。"""
    _write_fixture(tmp_path)
    _, prereg_path = _make_prereg(tmp_path, name="prereg-t4.json")

    for grid, search_id in (
        ({"target_count": [1, 2, 3]}, "sid-t4-more"),
        ({"target_count": [1]}, "sid-t4-less"),
    ):
        ledger_dir = tmp_path / f"ledger-{search_id}"
        batch = BatchBacktestEngine(_cfg(tmp_path, end_date="2024-01-31"))
        with pytest.raises(PreregViolationError):
            batch.run_param_grid(
                grid,
                search=SearchOptions(
                    search_id=search_id, ledger_dir=ledger_dir, prereg_path=prereg_path
                ),
            )
        assert not ledger_dir.exists()

    window_spec = HypothesisSpec(
        spec_id="spec-window",
        domains=(ParamDomain("end_date", ("2025-06-30",)),),
        max_candidates=1,
    )
    _, window_path = _make_prereg(
        tmp_path,
        name="prereg-window.json",
        hypothesis=window_spec,
        n_budget=1,
    )
    ledger_window = tmp_path / "ledger-window"
    batch = BatchBacktestEngine(_cfg(tmp_path, end_date="2024-01-31"))
    with pytest.raises(PreregViolationError):
        batch.run_param_grid(
            {"end_date": ["2025-06-30"]},
            search=SearchOptions(
                search_id="sid-t4-window", ledger_dir=ledger_window, prereg_path=window_path
            ),
        )
    assert not ledger_window.exists()

    db = FactorDatabase(str(tmp_path / "factordb"))
    data = {code: np.arange(len(DATES), dtype=float) for code in CODES}
    db.add_factor(
        "fac_a",
        pd.DataFrame(data, index=DATES),
        metadata={"category": "test", "frequency": "daily", "author": "a"},
    )
    batch_f = BatchBacktestEngine(_cfg(tmp_path, end_date="2024-01-31"), factor_db=db)
    with pytest.raises(PreregViolationError):
        batch_f.run_factors(
            ["fac_a"], search=SearchOptions(search_id="sid-t4-f", prereg_path=prereg_path)
        )
    with pytest.raises(PreregViolationError):
        batch_f.run_factors(
            [], search=SearchOptions(search_id="sid-t4-empty", prereg_path=prereg_path)
        )
    with pytest.raises(PreregViolationError):
        batch_f.run_all_factors(
            search=SearchOptions(search_id="sid-t4-af", prereg_path=prereg_path)
        )


# ---------------------------------------------------------------- T-5
def test_t05_preregistration_validation(tmp_path: Path) -> None:
    """T-5 M2 预注册校验：metric/n_budget/区间/日期非法 → PreregError；n_budget 大于候选数允许。"""
    hypothesis = HypothesisSpec(
        spec_id="spec-t5",
        domains=(ParamDomain("target_count", (1, 2)),),
        max_candidates=2,
    )
    valid_confirm = ConfirmationSet(start="2025-01-01", end="2025-06-30")
    with pytest.raises(PreregError):
        Preregistration("r", hypothesis, 2, "sharpe", valid_confirm, "2026-12-16")
    with pytest.raises(PreregError):
        Preregistration("r", hypothesis, 1, "dsr", valid_confirm, "2026-12-16")
    with pytest.raises(PreregError):
        ConfirmationSet(start="2025-06-30", end="2025-01-01")
    with pytest.raises(PreregError):
        ConfirmationSet(start="20261216", end="2026-12-31")
    with pytest.raises(PreregError):
        Preregistration("r", hypothesis, 2, "dsr", valid_confirm, "20261216")
    prereg = Preregistration("r", hypothesis, 3, "dsr", valid_confirm, "2026-12-16")
    assert prereg.n_budget == 3 and prereg.candidate_count == 2
    assert len(prereg.fingerprint) == 64
    assert prereg.fingerprint == prereg_fingerprint(prereg)

    with pytest.raises(PreregError):
        ConfirmationSet(start="2025-02-30", end="2025-06-30")
    with pytest.raises(PreregError):
        ConfirmationSet.from_dict({"start": "2025-01-01"})
    with pytest.raises(PreregError):
        Preregistration("", hypothesis, 2, "dsr", valid_confirm, "2026-12-16")
    with pytest.raises(PreregError):
        Preregistration("r", "not-hyp", 2, "dsr", valid_confirm, "2026-12-16")  # type: ignore[arg-type]
    with pytest.raises(PreregError):
        Preregistration("r", hypothesis, 0, "dsr", valid_confirm, "2026-12-16")
    with pytest.raises(PreregError):
        Preregistration("r", hypothesis, 2, "dsr", "not-confirm", "2026-12-16")  # type: ignore[arg-type]
    with pytest.raises(PreregError):
        Preregistration.from_dict({"bad": 1})
    bad_hyp = prereg.to_dict()
    bad_hyp["hypothesis"] = {"bad": 1}
    with pytest.raises(PreregError):
        Preregistration.from_dict(bad_hyp)


# ---------------------------------------------------------------- T-6
def test_t06_prereg_write_load_immutable_and_stale_ledger(tmp_path: Path) -> None:
    """T-6 M2 写读/不可覆盖 + ledger_dir 预置 prereg.json 预检。"""
    _write_fixture(tmp_path)
    prereg, path = _make_prereg(tmp_path, name="prereg-t6.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1.0"
    assert payload["content_hash"] == prereg.fingerprint
    assert load_preregistration(path) == prereg

    before = path.read_bytes()
    with pytest.raises(PreregError):
        write_preregistration(path, prereg)
    assert path.read_bytes() == before

    ledger_dir = tmp_path / "ledger-stale"
    ledger_dir.mkdir()
    write_preregistration(ledger_dir / PREREG_FILENAME, prereg)
    main_path = tmp_path / "prereg-main.json"
    write_preregistration(main_path, prereg)
    batch = BatchBacktestEngine(_cfg(tmp_path, end_date="2024-01-31"))
    with pytest.raises(PreregError, match="ledger_dir 已含 prereg.json"):
        batch.run_param_grid(
            {"target_count": [1, 2]},
            search=SearchOptions(search_id="sid-t6", ledger_dir=ledger_dir, prereg_path=main_path),
        )
    assert not (ledger_dir / LEDGER_JSONL).exists()


# ---------------------------------------------------------------- T-7
def test_t07_prereg_tamper_and_corruption_rejected(tmp_path: Path) -> None:
    """T-7 M2 篡改/损坏：hash 不匹配/删键/加键/坏 JSON/未知 schema/缺文件 → PreregError。"""
    prereg, path = _make_prereg(tmp_path, name="prereg-t7.json")
    base_payload = json.loads(path.read_text(encoding="utf-8"))

    def _write(name: str, payload: dict) -> Path:
        target = tmp_path / name
        target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return target

    tampered = dict(base_payload)
    tampered["n_budget"] = 99
    with pytest.raises(PreregError):
        load_preregistration(_write("tampered.json", tampered))

    missing_hash = dict(base_payload)
    missing_hash.pop("content_hash")
    with pytest.raises(PreregError):
        load_preregistration(_write("missing_hash.json", missing_hash))

    missing_field = dict(base_payload)
    missing_field.pop("created_at")
    with pytest.raises(PreregError):
        load_preregistration(_write("missing_field.json", missing_field))

    extra = dict(base_payload)
    extra["unknown_key"] = 1
    with pytest.raises(PreregError):
        load_preregistration(_write("extra.json", extra))

    bad_schema = dict(base_payload)
    bad_schema["schema_version"] = "9.9"
    with pytest.raises(PreregError):
        load_preregistration(_write("bad_schema.json", bad_schema))

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    with pytest.raises(PreregError):
        load_preregistration(bad_json)

    with pytest.raises(PreregError):
        load_preregistration(tmp_path / "missing.json")

    top_list = tmp_path / "top_list.json"
    top_list.write_text("[]", encoding="utf-8")
    with pytest.raises(PreregError):
        load_preregistration(top_list)

    bad_hash_format = dict(base_payload)
    bad_hash_format["content_hash"] = "abc"
    with pytest.raises(PreregError):
        load_preregistration(_write("bad_hash_format.json", bad_hash_format))

    bad_encoding = tmp_path / "bad_encoding.json"
    bad_encoding.write_bytes(b"\xff\xfe\x00\x01")
    with pytest.raises(PreregError):
        load_preregistration(bad_encoding)

    assert prereg.fingerprint == load_preregistration(path).fingerprint


# ---------------------------------------------------------------- T-8
def test_t08_search_window_guard(tmp_path: Path) -> None:
    """T-8 M2 窗口守卫：end_date 必填/严格 ISO/严格早于确认集；start_date 可 None。"""
    _write_fixture(tmp_path)
    prereg, prereg_path = _make_prereg(tmp_path, name="prereg-t8.json")
    for start, end in (
        (None, None),
        (None, "20261216"),
        (None, "2025-01-01"),
        (None, "2025-06-30"),
        ("2025-01-02", "2024-01-31"),
    ):
        with pytest.raises(PreregViolationError):
            ensure_search_before_confirmation(prereg, start_date=start, end_date=end)
    ensure_search_before_confirmation(prereg, start_date=None, end_date="2024-01-31")

    ledger_dir = tmp_path / "ledger-t8"
    batch = BatchBacktestEngine(_cfg(tmp_path, end_date=None))
    with pytest.raises(PreregViolationError):
        batch.run_param_grid(
            {"target_count": [1, 2]},
            search=SearchOptions(
                search_id="sid-t8", ledger_dir=ledger_dir, prereg_path=prereg_path
            ),
        )
    assert not ledger_dir.exists()

    ledger_overlap = tmp_path / "ledger-t8-overlap"
    batch2 = BatchBacktestEngine(_cfg(tmp_path, end_date="2025-06-30"))
    with pytest.raises(PreregViolationError):
        batch2.run_param_grid(
            {"target_count": [1, 2]},
            search=SearchOptions(
                search_id="sid-t8-overlap",
                ledger_dir=ledger_overlap,
                prereg_path=prereg_path,
            ),
        )
    assert not ledger_overlap.exists()


# ---------------------------------------------------------------- T-9
def test_t09_confirmation_ledger_one_time(tmp_path: Path) -> None:
    """T-9 M2 确认集一次性：首次成功/二次（含新实例）抛错/不同 hash 独立/非法参数。"""
    path = tmp_path / "confirm" / CONFIRM_ACCESS_FILENAME
    ledger = ConfirmationLedger(path)
    hash_a = "a" * 64
    hash_b = "b" * 64
    assert ledger.records() == []
    assert ledger.used(hash_a) is False
    record = ledger.consume(hash_a, actor="reviewer", at="2026-12-16")
    assert record == {"prereg_hash": hash_a, "actor": "reviewer", "at": "2026-12-16"}
    assert ledger.records() == [record]
    assert ledger.used(hash_a) is True

    with pytest.raises(ConfirmationAlreadyUsedError):
        ledger.consume(hash_a, actor="reviewer", at="2026-12-16")
    assert len(ledger.records()) == 1

    fresh = ConfirmationLedger(path)
    with pytest.raises(ConfirmationAlreadyUsedError):
        fresh.consume(hash_a, actor="other", at="2026-12-17")

    assert fresh.used(hash_b) is False
    fresh.consume(hash_b, actor="other", at="2026-12-17")
    assert len(fresh.records()) == 2

    for bad_hash, actor, at in (
        ("abc", "reviewer", "2026-12-16"),
        (hash_a + "\n", "reviewer", "2026-12-16"),
        (hash_a, "", "2026-12-16"),
        (hash_b, "reviewer", "20261216"),
    ):
        with pytest.raises(PreregError):
            ledger.consume(bad_hash, actor=actor, at=at)


# ---------------------------------------------------------------- T-10
def test_t10_confirmation_ledger_readback_and_corruption(tmp_path: Path) -> None:
    """T-10 M2 账本回读边界：缺文件空/自动建父目录/坏行 PreregError/不自动生成。"""
    missing = tmp_path / "absent_parent" / "missing" / CONFIRM_ACCESS_FILENAME
    ledger = ConfirmationLedger(missing)
    assert ledger.records() == []
    assert ledger.used("c" * 64) is False
    assert not missing.exists()

    created = tmp_path / "deep" / "dir" / CONFIRM_ACCESS_FILENAME
    ConfirmationLedger(created).consume("c" * 64, actor="a", at="2026-12-16")
    assert created.is_file()

    bad_json = tmp_path / "bad_json" / CONFIRM_ACCESS_FILENAME
    bad_json.parent.mkdir(parents=True)
    bad_json.write_text("{oops\n", encoding="utf-8")
    with pytest.raises(PreregError):
        ConfirmationLedger(bad_json).records()

    missing_key = tmp_path / "missing_key" / CONFIRM_ACCESS_FILENAME
    missing_key.parent.mkdir(parents=True)
    missing_key.write_text(
        json.dumps({"prereg_hash": "c" * 64, "actor": "a"}) + "\n", encoding="utf-8"
    )
    with pytest.raises(PreregError):
        ConfirmationLedger(missing_key).records()

    non_dict = tmp_path / "non_dict" / CONFIRM_ACCESS_FILENAME
    non_dict.parent.mkdir(parents=True)
    non_dict.write_text("[]\n", encoding="utf-8")
    with pytest.raises(PreregError):
        ConfirmationLedger(non_dict).records()

    with pytest.raises(PreregError):
        ConfirmationLedger(tmp_path).records()

    blank = tmp_path / "blank" / CONFIRM_ACCESS_FILENAME
    blank.parent.mkdir(parents=True)
    good = {"prereg_hash": "d" * 64, "actor": "a", "at": "2026-12-16"}
    blank.write_text(json.dumps(good) + "\n\n", encoding="utf-8")
    assert ConfirmationLedger(blank).records() == [good]

    bad_hash_row = tmp_path / "bad_hash_row" / CONFIRM_ACCESS_FILENAME
    bad_hash_row.parent.mkdir(parents=True)
    bad_hash_row.write_text(
        json.dumps({"prereg_hash": "abc", "actor": "a", "at": "2026-12-16"}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(PreregError):
        ConfirmationLedger(bad_hash_row).records()

    bad_actor_row = tmp_path / "bad_actor_row" / CONFIRM_ACCESS_FILENAME
    bad_actor_row.parent.mkdir(parents=True)
    bad_actor_row.write_text(
        json.dumps({"prereg_hash": "d" * 64, "actor": "", "at": "2026-12-16"}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(PreregError):
        ConfirmationLedger(bad_actor_row).records()

    bad_at_row = tmp_path / "bad_at_row" / CONFIRM_ACCESS_FILENAME
    bad_at_row.parent.mkdir(parents=True)
    bad_at_row.write_text(
        json.dumps({"prereg_hash": "d" * 64, "actor": "a", "at": "20261216"}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(PreregError):
        ConfirmationLedger(bad_at_row).records()

    bad_encoding = tmp_path / "bad_encoding" / CONFIRM_ACCESS_FILENAME
    bad_encoding.parent.mkdir(parents=True)
    bad_encoding.write_bytes(b"\xff\xfe\x00\x01")
    with pytest.raises(PreregError):
        ConfirmationLedger(bad_encoding).records()
    with pytest.raises(PreregError):
        ConfirmationLedger(bad_encoding).consume("d" * 64, actor="a", at="2026-12-16")


# ---------------------------------------------------------------- T-11
def test_t11_search_provenance_validation(tmp_path: Path) -> None:
    """T-11 M3 SearchProvenance 校验与冻结；SearchOptions 新字段默认 None。"""
    default = SearchProvenance()
    assert (
        default.code_hash,
        default.model_version,
        default.prompt_hash,
        default.temperature,
        default.data_slice,
    ) == (None, None, None, None, None)
    prov = SearchProvenance(
        code_hash="abc", model_version="m1", prompt_hash="p1", temperature=0, data_slice="s"
    )
    assert prov.temperature == 0.0 and isinstance(prov.temperature, float)
    with pytest.raises(FrozenInstanceError):
        prov.code_hash = "x"  # type: ignore[misc]
    for kwargs in (
        {"code_hash": ""},
        {"prompt_hash": "  "},
        {"data_slice": ""},
        {"temperature": -0.1},
        {"temperature": float("nan")},
        {"temperature": float("inf")},
        {"temperature": True},
    ):
        with pytest.raises(ValueError):
            SearchProvenance(**kwargs)
    options = SearchOptions()
    assert options.provenance is None and options.prereg_path is None


# ---------------------------------------------------------------- T-12
def test_t12_ledger_additive_jsonl_and_contract_locks(tmp_path: Path) -> None:
    """T-12 M3 JSONL 加法与 P-062 契约保持（含引擎旧路径 12 键）。"""
    ledger = TrialLedger("sid-1", tmp_path / "led1")
    legacy = TrialRecord(
        search_id="sid-1",
        param_id="target_count=2",
        params={"target_count": 2},
        status="success",
        sharpe=0.25,
        error_kind=None,
        error_message=None,
        param_applied=True,
        param_fingerprint="abc123",
        output_dir=str(tmp_path / "out"),
        started_at="2026-12-16T00:00:00+00:00",
        finished_at="2026-12-16T00:00:01+00:00",
    )
    ledger.append(legacy)
    line = json.loads(
        (tmp_path / "led1" / LEDGER_JSONL).read_text(encoding="utf-8").splitlines()[0]
    )
    assert set(line) == LEGACY_KEYS
    assert ledger.records() == [legacy]

    ledger.finalize(
        n_attempts=1,
        n_trials=1,
        n_success_but_invalid=0,
        mean=0.25,
        std=0.0,
        status="completed",
        backfill={"target_count=2": {"status": "applied"}},
    )
    import csv

    with (tmp_path / "led1" / LEDGER_CSV).open(encoding="utf-8", newline="") as handle:
        assert next(csv.reader(handle)) == CSV_HEADER
    assert set(_summary(tmp_path / "led1")) == SUMMARY_KEYS

    ledger2 = TrialLedger("sid-2", tmp_path / "led2")
    rich = replace(
        legacy,
        search_id="sid-2",
        code_hash="abc",
        model_version="m1",
        prompt_hash="p1",
        temperature=0.2,
        data_slice="*..*;data_fp=deadbeef",
        prereg_hash="a" * 64,
    )
    ledger2.append(rich)
    line2 = json.loads(
        (tmp_path / "led2" / LEDGER_JSONL).read_text(encoding="utf-8").splitlines()[0]
    )
    assert NEW_KEYS <= set(line2)
    assert line2["code_hash"] == "abc" and line2["temperature"] == 0.2
    assert ledger2.records() == [rich]

    _write_fixture(tmp_path)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    batch.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-old", ledger_dir=tmp_path / "ledger-old"),
    )
    assert len(_records(tmp_path / "ledger-old")) == 2
    for rec in _records(tmp_path / "ledger-old"):
        assert set(rec) == LEGACY_KEYS


# ---------------------------------------------------------------- T-13
def test_t13_engine_provenance_injection(tmp_path: Path, monkeypatch) -> None:
    """T-13 M3 引擎 provenance：显式字段/每 trial data_fp/显式覆盖/失败 trial/因子批。"""
    _write_fixture(tmp_path)
    prov = SearchProvenance(code_hash="abc", model_version="m1", prompt_hash="p1", temperature=0.2)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    ledger_factor = tmp_path / "ledger-prov-factor"
    batch.run_param_grid(
        {"factor_files": [["factor_value.pkl"], ["factor_alt.pkl"]]},
        search=SearchOptions(
            search_id="sid-prov-factor", ledger_dir=ledger_factor, provenance=prov
        ),
    )
    records = _records(ledger_factor)
    assert len(records) == 2
    for rec in records:
        assert rec["code_hash"] == "abc"
        assert rec["model_version"] == "m1"
        assert rec["prompt_hash"] == "p1"
        assert rec["temperature"] == 0.2
        assert "prereg_hash" not in rec
    expected_fps = []
    for factor_file in (["factor_value.pkl"], ["factor_alt.pkl"]):
        cfg_i = copy.deepcopy(_cfg(tmp_path))
        cfg_i.factor_files = factor_file
        expected_fps.append(f"*..*;data_fp={data_fingerprint(cfg_i)}")
    assert {rec["data_slice"] for rec in records} == set(expected_fps)
    assert len({rec["data_slice"] for rec in records}) == 2

    ledger_override = tmp_path / "ledger-prov-override"
    batch_override = BatchBacktestEngine(_cfg(tmp_path))
    batch_override.run_param_grid(
        {"target_count": [1]},
        search=SearchOptions(
            search_id="sid-prov-override",
            ledger_dir=ledger_override,
            provenance=SearchProvenance(data_slice="custom-slice", code_hash="xyz"),
        ),
    )
    rec_override = _records(ledger_override)[0]
    assert rec_override["data_slice"] == "custom-slice"
    assert rec_override["code_hash"] == "xyz"

    _raise_on_target_count(monkeypatch, 2, RuntimeError("probe-fail"))
    ledger_fail = tmp_path / "ledger-prov-fail"
    batch_fail = BatchBacktestEngine(_cfg(tmp_path))
    batch_fail.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(search_id="sid-prov-fail", ledger_dir=ledger_fail, provenance=prov),
    )
    fail_records = _records(ledger_fail)
    failed = [rec for rec in fail_records if rec["status"] == "failed"]
    assert len(failed) == 1
    assert failed[0]["code_hash"] == "abc"
    assert failed[0]["data_slice"].startswith("*..*;data_fp=")

    db = FactorDatabase(str(tmp_path / "factordb2"))
    data = {code: np.arange(len(DATES), dtype=float) for code in CODES}
    db.add_factor(
        "fac_a",
        pd.DataFrame(data, index=DATES),
        metadata={"category": "test", "frequency": "daily", "author": "a"},
    )
    ledger_fac = tmp_path / "ledger-prov-fac"
    batch_f = BatchBacktestEngine(_cfg(tmp_path), factor_db=db)
    batch_f.run_factors(
        ["fac_a"],
        search=SearchOptions(search_id="sid-prov-fac", ledger_dir=ledger_fac, provenance=prov),
    )
    rec_fac = _records(ledger_fac)[0]
    assert rec_fac["code_hash"] == "abc"
    assert rec_fac["data_slice"].startswith("*..*;data_fp=")


# ---------------------------------------------------------------- T-14
def test_t14_prereg_and_provenance_end_to_end(tmp_path: Path) -> None:
    """T-14 M1-M3 端到端：prereg + provenance 同时启用，四文件齐备。"""
    _write_fixture(tmp_path)
    prereg, prereg_path = _make_prereg(tmp_path, name="prereg-t14.json")
    prov = SearchProvenance(code_hash="abc", model_version="m1")
    ledger_dir = tmp_path / "ledger-both"
    batch = BatchBacktestEngine(_cfg(tmp_path, end_date="2024-01-31"))
    batch.run_param_grid(
        {"target_count": [1, 2]},
        search=SearchOptions(
            search_id="sid-both",
            ledger_dir=ledger_dir,
            prereg_path=prereg_path,
            provenance=prov,
        ),
    )
    for name in (PREREG_FILENAME, LEDGER_JSONL, LEDGER_CSV, LEDGER_SUMMARY):
        assert (ledger_dir / name).is_file(), name
    assert not (ledger_dir / CONFIRM_ACCESS_FILENAME).exists()
    assert set(_summary(ledger_dir)) == SUMMARY_KEYS
    records = _records(ledger_dir)
    assert len(records) == 2
    for rec in records:
        assert rec["prereg_hash"] == prereg.fingerprint
        assert rec["code_hash"] == "abc"
        assert rec["model_version"] == "m1"
        assert "data_fp=" in rec["data_slice"]
    assert batch.last_search is not None
    assert batch.last_search.search_id == "sid-both"
