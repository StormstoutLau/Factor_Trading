"""P-062：search 自动登记 + trial ledger（16 例，T-1..T-16）。

红→绿（F5）：S1 仅落本文件 → collection error（``core.trial_ledger`` 不存在）；
S2 落 ``core/trial_ledger.py`` → T-1..T-5 绿；S3a 落 C-2..C-4 → 16 passed。

口径锚点（DESIGN §3 / IMPL §3）：
- 两阶段：先逐组合真实跑（保留 engine），再按 ``TrialsContext`` 回填（``refresh_results``）；
- ``n_attempts`` 含失败，``n_trials`` 仅「成功且 per-period Sharpe 有限」；
- trial σ 用 **ddof=0**（与 ``core.trials`` 一致）；
- 成功但 Sharpe 非有限 → ``status="success"`` + ``error_kind="invalid_returns"``，计入
  ``n_success_but_invalid`` 而不计入 ``n_trials``；
- ledger 目录默认 = ``cfg.output_dir``（base），多 search 同 base 须显式 ``ledger_dir``；
- 回填两代 manifest 哈希入 ``summary.backfill[param_id]``（扁平 5 键 schema）。
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import logging
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from core.analytics import generate_report
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.trial_ledger import (
    BACKFILL_STATUS,
    ERROR_KINDS,
    LEDGER_CSV,
    LEDGER_JSONL,
    LEDGER_SUMMARY,
    SEARCH_STATUS,
    TRIAL_STATUS,
    SearchOptions,
    SearchSummary,
    TrialLedger,
    TrialRecord,
    compute_trial_stats,
    data_fingerprint,
    param_fingerprint,
    sanitize_token,
)
from core.trials import TrialsContext

from _synth_fixture import write_factor, write_price_fixture
from batch_backtest.engine import BatchBacktestEngine
from factor_library.database import FactorDatabase

REPO = Path(__file__).resolve().parents[1]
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
BACKFILL_KEYS = {
    "status",
    "error",
    "manifest_sha256_pre",
    "manifest_sha256_post",
    "input_fingerprint_pre",
    "input_fingerprint_post",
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
REPORT_DATA_KEYS = {"metrics", "charts", "reports", "research_watermark"}
DECLARATION_MT_KEYS = {"corrected", "n_trials", "n_attempts", "method", "dsr", "search_id"}


def _write_fixture(root: Path, *, with_nan_factor: bool = False) -> None:
    rng = np.random.default_rng(20261215)
    prices = 10.0 * np.cumprod(1.0 + rng.normal(0.0, 0.01, (len(DATES), len(CODES))), axis=0)
    write_price_fixture(root, DATES, CODES, prices)
    write_factor(root, "factor_value", prices.tolist(), DATES, CODES)
    if with_nan_factor:
        write_factor(root, "factor_nan", np.full((len(DATES), len(CODES)), np.nan), DATES, CODES)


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


def _opts(root: Path, search_id: str, ledger: str, **extra) -> SearchOptions:
    return SearchOptions(search_id=search_id, ledger_dir=root / ledger, **extra)


def _summary(ledger_dir: Path) -> dict:
    return json.loads((ledger_dir / LEDGER_SUMMARY).read_text(encoding="utf-8"))


def _records(ledger_dir: Path) -> list[dict]:
    lines = (ledger_dir / LEDGER_JSONL).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _raise_on_target_count(monkeypatch, bad: int, exc: BaseException) -> None:
    """对指定 ``target_count`` 的 trial 注入异常（其余组合照常运行）。"""
    original_run = BacktestEngineV2.run

    def fake_run(self):
        if self.cfg.optimizer.target_count == bad:
            raise exc
        return original_run(self)

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run)


# ---------------------------------------------------------------- T-1
def test_t01_ledger_roundtrip(tmp_path: Path) -> None:
    """T-1 ledger 落盘与回读：jsonl 一行 / records 逐字段 / CSV 头 / summary 9 键。"""
    ledger = TrialLedger("sid-1", tmp_path)
    record = TrialRecord(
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
        started_at="2026-12-15T00:00:00+00:00",
        finished_at="2026-12-15T00:00:01+00:00",
    )
    ledger.append(record)
    lines = (tmp_path / LEDGER_JSONL).read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert ledger.records() == [record]

    path = ledger.finalize(
        n_attempts=1,
        n_trials=1,
        n_success_but_invalid=0,
        mean=0.25,
        std=0.0,
        status="completed",
        backfill={"target_count=2": {"status": "applied"}},
    )
    assert path == tmp_path / LEDGER_SUMMARY
    with (tmp_path / LEDGER_CSV).open(encoding="utf-8", newline="") as handle:
        header = next(csv.reader(handle))
    assert header == [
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
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert set(payload) == SUMMARY_KEYS
    assert payload["search_id"] == "sid-1"
    assert payload["backfill"]["target_count=2"]["status"] == "applied"
    assert SEARCH_STATUS == ("completed", "skipped_no_valid_trials", "failed")
    assert TRIAL_STATUS == ("success", "failed")
    assert ERROR_KINDS == ("exception", "no_snapshots", "invalid_returns", "unknown")
    assert BACKFILL_STATUS == ("applied", "skipped", "failed")


# ---------------------------------------------------------------- T-2
def test_t02_default_no_search_zero_behavior(tmp_path: Path) -> None:
    """T-2 默认零行为（INV-1）：search=None → 无 ledger / 产物在 base / 声明默认 / 水印保留。"""
    _write_fixture(tmp_path)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    results = batch.run_param_grid({"target_count": [1, 2]})
    out = tmp_path / "out"

    assert set(results) == {"target_count=1", "target_count=2"}
    assert not list(tmp_path.rglob(LEDGER_JSONL))
    assert not list(tmp_path.rglob(LEDGER_SUMMARY))
    assert (out / "manifest.json").is_file()
    assert not (out / "target_count=1").exists()
    assert batch.last_search is None

    result = results["target_count=1"]
    info = result["additional_info"]
    mt = info["validation_declaration"]["multiple_testing"]
    assert set(mt) == DECLARATION_MT_KEYS
    assert mt["corrected"] is False
    assert "trials" not in info
    assert info["research_watermark"]["required"] is True


# ---------------------------------------------------------------- T-3
def test_t03_compute_trial_stats_ddof0() -> None:
    """T-3 统计口径（INV-3）：只取有限值；σ 与 np.std(ddof=0) 逐位相等。"""
    mean, std = compute_trial_stats([1.0, 2.0, float("nan")])
    assert mean == float(np.mean([1.0, 2.0]))
    assert std == float(np.std([1.0, 2.0], ddof=0))
    assert compute_trial_stats([]) == (0.0, 0.0)
    assert compute_trial_stats([3.5]) == (3.5, 0.0)
    assert compute_trial_stats([float("inf"), -float("inf")]) == (0.0, 0.0)


# ---------------------------------------------------------------- T-4
def test_t04_fingerprints(tmp_path: Path) -> None:
    """T-4 指纹（D-6）：同参同数据同指纹；改参数 / 改数据 → 变；缺失文件 <missing> 不抛。"""
    params = {"target_count": 2, "n_days": 3}
    assert param_fingerprint(params, data_fp="abc") == param_fingerprint(params, data_fp="abc")
    assert param_fingerprint(params, data_fp="abc") != param_fingerprint(
        {"target_count": 3}, data_fp="abc"
    )
    assert param_fingerprint(params, data_fp="abc") != param_fingerprint(params, data_fp="def")
    assert re.fullmatch(r"[0-9a-f]{12}", param_fingerprint(params, data_fp="abc"))

    cfg = _cfg(tmp_path)
    empty_fp = data_fingerprint(cfg)  # 所有文件缺失 → <missing> 参与 hash，不抛
    assert re.fullmatch(r"[0-9a-f]{16}", empty_fp)

    _write_fixture(tmp_path)
    fp_a = data_fingerprint(cfg)
    assert re.fullmatch(r"[0-9a-f]{16}", fp_a)
    assert fp_a == data_fingerprint(_cfg(tmp_path))
    assert fp_a != empty_fp

    write_factor(tmp_path, "factor_value", np.zeros((len(DATES), len(CODES))), DATES, CODES)
    assert data_fingerprint(cfg) != fp_a


# ---------------------------------------------------------------- T-5
def test_t05_search_id_and_duplicate(tmp_path: Path) -> None:
    """T-5 search_id 生成 / 显式覆盖 / 重复拒绝（D-7） / resume 未实现。"""
    _write_fixture(tmp_path)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    batch.run_param_grid({"target_count": [2]}, search=SearchOptions())
    sid = batch.last_search.search_id
    assert re.fullmatch(r"search-\d{8}T\d{6}-[0-9a-f]{8}", sid)

    batch2 = BatchBacktestEngine(_cfg(tmp_path))
    batch2.run_param_grid({"target_count": [2]}, search=_opts(tmp_path, "sid-explicit", "ledger2"))
    assert batch2.last_search.search_id == "sid-explicit"
    assert (tmp_path / "ledger2" / LEDGER_SUMMARY).is_file()

    with pytest.raises(ValueError, match="ledger 已存在"):
        BatchBacktestEngine(_cfg(tmp_path)).run_param_grid(
            {"target_count": [2]}, search=_opts(tmp_path, "sid-explicit", "ledger2")
        )

    with pytest.raises(NotImplementedError):
        BatchBacktestEngine(_cfg(tmp_path)).run_param_grid(
            {"target_count": [2]},
            search=_opts(tmp_path, "sid-resume", "ledger3", resume=True),
        )


# ---------------------------------------------------------------- T-6
def test_t06_success_path(tmp_path: Path) -> None:
    """T-6 成功路径（N≥2, INV-4）：2/2 / 7 键 / dsr / corrected / 水印灭 / 目录安全 / 薄委托。"""
    _write_fixture(tmp_path)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    results = batch.run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-success", "ledger-s")
    )
    summary = batch.last_search
    assert isinstance(summary, SearchSummary)
    assert (summary.n_attempts, summary.n_trials, summary.n_success_but_invalid) == (2, 2, 0)
    assert summary.status == "completed"
    assert summary.search_id == "sid-success"

    for pid in ("target_count=1", "target_count=2"):
        info = results[pid]["additional_info"]
        assert set(info["trials"]) == ADDITIONAL_TRIALS_KEYS
        assert info["trials"]["search_id"] == "sid-success"
        assert info["trials"]["n_attempts"] == 2
        assert info["trials"]["n_trials"] == 2
        assert info["trials"]["method"] == "dsr"
        assert info["trials"]["corrected"] is True
        assert info["research_watermark"]["required"] is False

    payload = _summary(tmp_path / "ledger-s")
    assert set(payload) == SUMMARY_KEYS
    assert payload["status"] == "completed"
    assert payload["n_attempts"] == 2 and payload["n_trials"] == 2
    assert payload["n_success_but_invalid"] == 0

    # 非法字符参数 → 目录安全 + results 键原始
    out = tmp_path / "out"
    raw_pid = "custom_tag=a/b:c"
    batch2 = BatchBacktestEngine(_cfg(tmp_path))
    res2 = batch2.run_param_grid(
        {"custom_tag": ["a/b:c"]}, search=_opts(tmp_path, "sid-safe", "ledger-safe")
    )
    assert raw_pid in res2
    token = sanitize_token(raw_pid)
    assert "/" not in token and ":" not in token
    expected_suffix = hashlib.sha256(raw_pid.encode("utf-8")).hexdigest()[:8]
    assert token == f"custom_tag_a_b_c~{expected_suffix}"
    assert (out / "sid-safe" / token / "manifest.json").is_file()

    # run_all_factors 薄委托：与 run_factors 同 record 集
    # 注意（O-9 既有事实）：因子批实际回测 base_config.factor_files（factor_value.pkl），
    # fac_a/fac_b 写入的数据不参与回测；本断言只锁登记面（param_id 序列与产物路径）
    db = FactorDatabase(str(tmp_path / "factordb"))
    for name in ("fac_a", "fac_b"):
        data = {code: np.arange(len(DATES), dtype=float) for code in CODES}
        db.add_factor(
            name,
            pd.DataFrame(data, index=DATES),
            metadata={"category": "test", "frequency": "daily", "author": "a"},
        )
    batch3 = BatchBacktestEngine(_cfg(tmp_path), factor_db=db)
    batch3.run_factors(["fac_a", "fac_b"], search=_opts(tmp_path, "sid-f1", "ledger-f1"))
    batch4 = BatchBacktestEngine(_cfg(tmp_path), factor_db=db)
    batch4.run_all_factors(search=_opts(tmp_path, "sid-f2", "ledger-f2"))
    rec1 = _records(tmp_path / "ledger-f1")
    rec2 = _records(tmp_path / "ledger-f2")
    assert [r["param_id"] for r in rec1] == ["fac_a", "fac_b"]
    assert [r["param_id"] for r in rec2] == [r["param_id"] for r in rec1]
    assert [r["status"] for r in rec2] == [r["status"] for r in rec1]


# ---------------------------------------------------------------- T-7
def test_t07_failure_accounting(tmp_path: Path, monkeypatch, caplog) -> None:
    """T-7 失败口径（INV-4）：2/1 / error_kind=exception / no_snapshots / param_applied=False / backfill 两条。"""
    _write_fixture(tmp_path)
    _raise_on_target_count(monkeypatch, 2, ValueError("boom-injected"))
    batch = BatchBacktestEngine(_cfg(tmp_path))
    results = batch.run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-fail", "ledger-fail")
    )
    summary = batch.last_search
    assert (summary.n_attempts, summary.n_trials) == (2, 1)
    assert results["target_count=2"] == {"error": "boom-injected"}

    recs = {r["param_id"]: r for r in _records(tmp_path / "ledger-fail")}
    failed = recs["target_count=2"]
    assert failed["status"] == "failed"
    assert failed["error_kind"] == "exception"
    assert failed["error_message"] == "boom-injected"
    assert failed["sharpe"] is None
    assert failed["param_applied"] is True
    assert recs["target_count=1"]["status"] == "success"

    bf = _summary(tmp_path / "ledger-fail")["backfill"]
    assert set(bf) == {"target_count=1", "target_count=2"}
    for entry in bf.values():
        assert set(entry) == BACKFILL_KEYS
    assert bf["target_count=2"]["status"] == "failed"
    assert bf["target_count=2"]["error"] == "boom-injected"
    assert bf["target_count=2"]["manifest_sha256_pre"] is None
    assert bf["target_count=2"]["manifest_sha256_post"] is None
    assert bf["target_count=1"]["status"] == "applied"
    assert bf["target_count=1"]["manifest_sha256_pre"] is not None
    assert bf["target_count=1"]["manifest_sha256_post"] is not None

    monkeypatch.undo()

    # no_snapshots 归类：RuntimeError 且消息含「未产生任何组合快照」
    def fake_run_snap(self):
        raise RuntimeError("回测未产生任何组合快照，拒绝生成结果：请检查交易日范围与信号就绪状态")

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run_snap)
    BatchBacktestEngine(_cfg(tmp_path)).run_param_grid(
        {"target_count": [1]}, search=_opts(tmp_path, "sid-snap", "ledger-snap")
    )
    snap_rec = _records(tmp_path / "ledger-snap")[0]
    assert snap_rec["status"] == "failed"
    assert snap_rec["error_kind"] == "no_snapshots"

    monkeypatch.undo()

    # param_applied=False：未命中键集非空 → warning + 登记不 fail-fast
    caplog.set_level(logging.WARNING)
    batch3 = BatchBacktestEngine(_cfg(tmp_path))
    batch3.run_param_grid(
        {"no_such_param": [7]}, search=_opts(tmp_path, "sid-unmatched", "ledger-unmatched")
    )
    unmatched_rec = _records(tmp_path / "ledger-unmatched")[0]
    assert unmatched_rec["status"] == "success"
    assert unmatched_rec["param_applied"] is False
    assert any("未命中" in rec.getMessage() for rec in caplog.records)


# ---------------------------------------------------------------- T-8
def test_t08_insufficient_all_failed_and_mixed(tmp_path: Path, monkeypatch) -> None:
    """T-8 不足 / 全失败 / 混合（INV-5/6）：insufficient_trials / skipped_no_valid_trials / invalid_returns。"""
    _write_fixture(tmp_path, with_nan_factor=True)

    # (a) n_trials=1 & n_attempts=2 → insufficient_trials + 水印保留
    _raise_on_target_count(monkeypatch, 2, ValueError("boom-insufficient"))
    results = BatchBacktestEngine(_cfg(tmp_path)).run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-insuf", "ledger-insuf")
    )
    info = results["target_count=1"]["additional_info"]
    assert info["trials"]["method"] == "insufficient_trials"
    assert info["trials"]["corrected"] is False
    assert info["trials"]["n_attempts"] == 2
    assert info["trials"]["n_trials"] == 1
    assert info["research_watermark"]["required"] is True
    assert _summary(tmp_path / "ledger-insuf")["status"] == "completed"
    monkeypatch.undo()

    # (b) 全失败 → n_trials=0 → skipped_no_valid_trials，无 backfill 条目
    def fake_run_fail(self):
        raise RuntimeError("all-failed")

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run_fail)
    batch_all = BatchBacktestEngine(_cfg(tmp_path))
    res_all = batch_all.run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-allfail", "ledger-allfail")
    )
    assert batch_all.last_search.status == "skipped_no_valid_trials"
    assert batch_all.last_search.n_trials == 0
    assert batch_all.last_search.n_attempts == 2
    assert set(res_all) == {"target_count=1", "target_count=2"}
    assert all("error" in value for value in res_all.values())
    payload_all = _summary(tmp_path / "ledger-allfail")
    assert payload_all["status"] == "skipped_no_valid_trials"
    assert payload_all["n_success_but_invalid"] == 0
    # F-2：失败 attempt 也占 backfill 一行（永不回填，status=failed）
    assert set(payload_all["backfill"]) == {"target_count=1", "target_count=2"}
    assert all(entry["status"] == "failed" for entry in payload_all["backfill"].values())
    assert [r["status"] for r in _records(tmp_path / "ledger-allfail")] == ["failed", "failed"]
    monkeypatch.undo()

    # (c) 混合：1 成功但零离散收益（invalid_returns） + 1 失败 → n_trials=0，成功条 skipped
    original_run = BacktestEngineV2.run

    def fake_run_value_fails(self):
        if "factor_value.pkl" in self.cfg.factor_files:
            raise ValueError("boom-mixed")
        return original_run(self)

    monkeypatch.setattr(BacktestEngineV2, "run", fake_run_value_fails)
    batch_mix = BatchBacktestEngine(_cfg(tmp_path))
    res_mix = batch_mix.run_param_grid(
        {"factor_files": [["factor_value.pkl"], ["factor_nan.pkl"]]},
        search=_opts(tmp_path, "sid-mixed", "ledger-mixed"),
    )
    assert batch_mix.last_search.n_attempts == 2
    assert batch_mix.last_search.n_trials == 0
    assert batch_mix.last_search.n_success_but_invalid == 1
    assert batch_mix.last_search.status == "skipped_no_valid_trials"

    recs_mix = {r["status"]: r for r in _records(tmp_path / "ledger-mixed")}
    assert recs_mix["success"]["error_kind"] == "invalid_returns"
    assert recs_mix["success"]["sharpe"] is None
    assert recs_mix["failed"]["error_kind"] == "exception"

    # 成功但无效的 trial 产物：无 trials 键 + 水印保留（跳过注入）
    invalid_pid = "factor_files=['factor_nan.pkl']"
    assert invalid_pid in res_mix
    invalid_info = res_mix[invalid_pid]["additional_info"]
    assert "trials" not in invalid_info
    assert invalid_info["research_watermark"]["required"] is True

    bf = _summary(tmp_path / "ledger-mixed")["backfill"]
    assert bf[invalid_pid]["status"] == "skipped"
    assert bf["factor_files=['factor_value.pkl']"]["status"] == "failed"
    monkeypatch.undo()  # (d) 须真实运行：撤销 (c) 的 factor_files 注入

    # (d) 三组合混合（Step 10 F-R5-2 补覆盖）：1 失败 + 1 有效 + 1 成功但零离散
    #     → n_trials=1 → insufficient_trials；invalid trial 仍被 refresh 注入（backfill=applied）
    dir_ok = tmp_path / "d_ok"
    dir_flat = tmp_path / "d_flat"
    dir_missing = tmp_path / "d_missing"
    _write_fixture(dir_ok)
    # 常数价格 → NAV 零离散 → per_period_sharpe = NaN（invalid_returns）
    write_price_fixture(dir_flat, DATES, CODES, 10.0)
    write_factor(dir_flat, "factor_value", 0.0, DATES, CODES)
    dir_missing.mkdir()  # 缺 close.pkl → setup() 抛 → failed

    batch_tri = BatchBacktestEngine(_cfg(dir_ok, out="out-tri"))
    res_tri = batch_tri.run_param_grid(
        {"data_dir": [dir_ok, dir_flat, dir_missing]},
        search=_opts(tmp_path, "sid-tri", "ledger-tri"),
    )
    ls = batch_tri.last_search
    assert (ls.n_attempts, ls.n_trials, ls.n_success_but_invalid) == (3, 1, 1)
    assert ls.status == "completed"
    tri_recs = _records(tmp_path / "ledger-tri")
    invalid_pid = next(
        r["param_id"]
        for r in tri_recs
        if r["status"] == "success" and r["error_kind"] == "invalid_returns"
    )
    failed_pid = next(r["param_id"] for r in tri_recs if r["status"] == "failed")
    ok_pid = "data_dir=" + str(dir_ok)
    # n_trials>=1 路径：全部成功 trial（含 invalid）的产物均被 insufficient_trials 注入
    for pid in (ok_pid, invalid_pid):
        tri_info = res_tri[pid]["additional_info"]
        assert tri_info["trials"]["method"] == "insufficient_trials"
        assert tri_info["trials"]["corrected"] is False
        assert tri_info["trials"]["n_trials"] == 1
        assert tri_info["research_watermark"]["required"] is True
    bf_tri = _summary(tmp_path / "ledger-tri")["backfill"]
    assert bf_tri[ok_pid]["status"] == "applied"
    assert bf_tri[invalid_pid]["status"] == "applied"
    assert bf_tri[failed_pid]["status"] == "failed"
    # params 含 Path 时入账前归一为 str（D-14，与 param_fingerprint 同口径）
    ok_rec = next(r for r in tri_recs if r["param_id"] == ok_pid)
    assert ok_rec["params"]["data_dir"] == str(dir_ok)


# ---------------------------------------------------------------- T-9
def test_t09_backfill_failure_degrade(tmp_path: Path, monkeypatch) -> None:
    """T-9 回填失败降级（INV-11）：原产物保留 + backfill failed；重复 ledger 拒绝；未跑过 RuntimeError。"""
    _write_fixture(tmp_path)
    original_refresh = BacktestEngineV2.refresh_results

    def fake_refresh(self, *, trials_context=None):
        if self.cfg.optimizer.target_count == 2:
            raise RuntimeError("refresh-boom")
        return original_refresh(self, trials_context=trials_context)

    monkeypatch.setattr(BacktestEngineV2, "refresh_results", fake_refresh)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    results = batch.run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-bf", "ledger-bf")
    )
    bf = _summary(tmp_path / "ledger-bf")["backfill"]
    assert bf["target_count=2"]["status"] == "failed"
    assert "refresh-boom" in bf["target_count=2"]["error"]
    assert bf["target_count=1"]["status"] == "applied"
    assert results["target_count=1"]["additional_info"]["trials"]["corrected"] is True
    # 失败 trial：原产物保留（run 阶段 manifest 仍在），trials 段未注入
    failed_dir = tmp_path / "out" / "sid-bf" / sanitize_token("target_count=2")
    assert (failed_dir / "manifest.json").is_file()
    assert "trials" not in results["target_count=2"]["additional_info"]
    monkeypatch.undo()

    # ledger 目录预置 trials.jsonl → ValueError（D-7）
    ledger_dup = tmp_path / "ledger-dup"
    ledger_dup.mkdir()
    (ledger_dup / LEDGER_JSONL).write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="ledger 已存在"):
        BatchBacktestEngine(_cfg(tmp_path)).run_param_grid(
            {"target_count": [1]}, search=_opts(tmp_path, "sid-dup", "ledger-dup")
        )

    # 未跑过（setup 后无 run）→ RuntimeError
    engine = BacktestEngineV2(_cfg(tmp_path))
    engine.setup()
    with pytest.raises(RuntimeError, match="refresh_results"):
        engine.refresh_results()

    # 空 units fail-fast（Step 10 F-R5-5）：run_factors([]) + search → ValueError
    db_empty = FactorDatabase(str(tmp_path / "factordb-empty"))
    with pytest.raises(ValueError, match="搜索单元为空"):
        BatchBacktestEngine(_cfg(tmp_path), factor_db=db_empty).run_factors(
            [], search=_opts(tmp_path, "sid-empty", "ledger-empty")
        )


# ---------------------------------------------------------------- T-10
def test_t10_output_isolation(tmp_path: Path) -> None:
    """T-10 产物隔离（INV-9）：base/<sid>/<pid>/manifest 各自参数；不隔离 → base + ledger 同路径。"""
    _write_fixture(tmp_path)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    batch.run_param_grid({"target_count": [1, 2]}, search=_opts(tmp_path, "sid-iso", "ledger-iso"))
    out = tmp_path / "out"
    for tc in (1, 2):
        token = sanitize_token(f"target_count={tc}")
        manifest = json.loads(
            (out / "sid-iso" / token / "manifest.json").read_text(encoding="utf-8")
        )
        assert manifest["config"]["optimizer"]["target_count"] == tc
        assert manifest["config"]["trials"]["search_id"] == "sid-iso"

    batch2 = BatchBacktestEngine(_cfg(tmp_path))
    batch2.run_param_grid(
        {"target_count": [1, 2]},
        search=_opts(tmp_path, "sid-flat", "ledger-flat", isolate_outputs=False),
    )
    assert (out / "manifest.json").is_file()
    assert not (out / "sid-flat").exists()
    recs = _records(tmp_path / "ledger-flat")
    assert {r["output_dir"] for r in recs} == {str(out)}


# ---------------------------------------------------------------- T-11
def test_t11_backfill_preserves_run_id_and_timestamps(tmp_path: Path) -> None:
    """T-11 回填保真（INV-7）：run_id/timestamps 逐字相同；两代 fingerprint 记录；write_manifest=False → None。"""
    _write_fixture(tmp_path)
    engine = BacktestEngineV2(_cfg(tmp_path))
    engine.setup()
    engine.run()
    manifest_path = tmp_path / "out" / "manifest.json"
    first = json.loads(manifest_path.read_text(encoding="utf-8"))

    ctx = TrialsContext("sid-keep", 4, 4, 0.01, 0.02)
    engine.refresh_results(trials_context=ctx)
    second = json.loads(manifest_path.read_text(encoding="utf-8"))

    # 判别力主要在 run_id（Step 10 F-R5-4）：started_at 两路径天然同源、
    # finished_at 秒级精度下同秒可通过——run_id 是唯一强判别
    assert second["run_id"] == first["run_id"]
    assert second["timestamps"] == first["timestamps"]
    assert second["input_fingerprint"] != first["input_fingerprint"]
    assert second["config"]["trials"]["search_id"] == "sid-keep"

    # 批量搜索：两代指纹入 summary.backfill
    BatchBacktestEngine(_cfg(tmp_path, out="out-two")).run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-two", "ledger-two")
    )
    bf = _summary(tmp_path / "ledger-two")["backfill"]
    for entry in bf.values():
        assert entry["status"] == "applied"
        assert entry["manifest_sha256_pre"] and entry["manifest_sha256_post"]
        assert entry["manifest_sha256_pre"] != entry["manifest_sha256_post"]
        assert entry["input_fingerprint_pre"] and entry["input_fingerprint_post"]
        assert entry["input_fingerprint_pre"] != entry["input_fingerprint_post"]

    # write_manifest=False → 四字段 None（不伪造）
    BatchBacktestEngine(_cfg(tmp_path, out="out-nw", write_manifest=False)).run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-nw", "ledger-nw")
    )
    bf_nw = _summary(tmp_path / "ledger-nw")["backfill"]
    assert bf_nw
    for entry in bf_nw.values():
        assert entry["status"] == "applied"
        for key in (
            "manifest_sha256_pre",
            "manifest_sha256_post",
            "input_fingerprint_pre",
            "input_fingerprint_post",
        ):
            assert entry[key] is None


# ---------------------------------------------------------------- T-12
def test_t12_refresh_is_idempotent(tmp_path: Path) -> None:
    """T-12 幂等（INV-12）：两次 refresh → trials 段 / 水印 / txt / manifest.trials 逐字相同；PNG 只断言存在。"""
    _write_fixture(tmp_path)
    engine = BacktestEngineV2(_cfg(tmp_path))
    engine.setup()
    engine.run()
    ctx = TrialsContext("sid-idem", 5, 5, 0.02, 0.03)

    first = engine.refresh_results(trials_context=ctx)
    info1 = json.dumps(first["additional_info"]["trials"], sort_keys=True, ensure_ascii=False)
    wm1 = json.dumps(
        first["additional_info"]["research_watermark"], sort_keys=True, ensure_ascii=False
    )
    txt_path = Path(first["reports"]["text_report"])
    txt1 = txt_path.read_text(encoding="utf-8")
    man1 = json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))
    charts = [Path(path) for path in first["charts"].values()]

    second = engine.refresh_results(trials_context=ctx)
    info2 = json.dumps(second["additional_info"]["trials"], sort_keys=True, ensure_ascii=False)
    wm2 = json.dumps(
        second["additional_info"]["research_watermark"], sort_keys=True, ensure_ascii=False
    )
    txt2 = txt_path.read_text(encoding="utf-8")
    man2 = json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))

    assert info2 == info1
    assert wm2 == wm1
    assert txt2 == txt1
    assert man2["config"]["trials"] == man1["config"]["trials"]
    assert man2["run_id"] == man1["run_id"]
    assert all(path.exists() for path in charts)


# ---------------------------------------------------------------- T-13
def test_t13_single_combo_is_none_single_trial(tmp_path: Path) -> None:
    """T-13 单组合搜索（INV-6）：n_attempts=1 → none_single_trial + corrected=True + 水印灭。"""
    _write_fixture(tmp_path)
    batch = BatchBacktestEngine(_cfg(tmp_path))
    results = batch.run_param_grid(
        {"target_count": [2]}, search=_opts(tmp_path, "sid-one", "ledger-one")
    )
    assert batch.last_search.n_attempts == 1
    assert batch.last_search.n_trials == 1
    info = results["target_count=2"]["additional_info"]
    assert info["trials"]["method"] == "none_single_trial"
    assert info["trials"]["corrected"] is True
    assert info["trials"]["n_attempts"] == 1
    assert info["trials"]["search_id"] == "sid-one"
    assert info["research_watermark"]["required"] is False


# ---------------------------------------------------------------- T-14
def test_t14_contract_locks_unchanged(tmp_path: Path) -> None:
    """T-14 契约锁（INV-8）：results 6 键 / report_data 4 键 / additional_info 仅 +trials。"""
    _write_fixture(tmp_path)
    engine = BacktestEngineV2(_cfg(tmp_path, out="out-base"))
    engine.setup()
    results0 = engine.run()
    assert set(results0) == RESULTS_KEYS
    rd = generate_report(
        engine.tracker.get_snapshots(),
        engine.executor.trade_log.get_trades_df(),
        tmp_path / "rd",
    )
    assert set(rd) == REPORT_DATA_KEYS
    base_keys = set(results0["additional_info"])

    batch = BatchBacktestEngine(_cfg(tmp_path, out="out-search"))
    res = batch.run_param_grid(
        {"target_count": [1, 2]}, search=_opts(tmp_path, "sid-lock", "ledger-lock")
    )
    for value in res.values():
        assert set(value) == RESULTS_KEYS
        assert set(value["additional_info"]) == base_keys | {"trials"}
    mt = results0["additional_info"]["validation_declaration"]["multiple_testing"]
    assert set(mt) == DECLARATION_MT_KEYS


# ---------------------------------------------------------------- T-15
def test_t15_factor_batch_registration(tmp_path: Path) -> None:
    """T-15 因子批登记：run_factors(..., search) → 2 条 record；产物 base/<sid>/<factor>。

    注意（O-9 既有事实）：因子批实际回测 base_config.factor_files，fac_a/fac_b 数据
    不参与回测；本用例只锁登记面（record 集与产物路径），不锁数值面。
    """
    _write_fixture(tmp_path)
    db = FactorDatabase(str(tmp_path / "factordb"))
    for name in ("fac_a", "fac_b"):
        data = {code: np.arange(len(DATES), dtype=float) for code in CODES}
        db.add_factor(
            name,
            pd.DataFrame(data, index=DATES),
            metadata={"category": "test", "frequency": "daily", "author": "a"},
        )
    batch = BatchBacktestEngine(_cfg(tmp_path), factor_db=db)
    res = batch.run_factors(["fac_a", "fac_b"], search=_opts(tmp_path, "sid-fac", "ledger-fac"))
    assert set(res) == {"fac_a", "fac_b"}
    recs = _records(tmp_path / "ledger-fac")
    assert [r["param_id"] for r in recs] == ["fac_a", "fac_b"]
    assert all(r["status"] == "success" for r in recs)
    out = tmp_path / "out"
    for name in ("fac_a", "fac_b"):
        token = sanitize_token(name)
        assert (out / "sid-fac" / token / "manifest.json").is_file()


# ---------------------------------------------------------------- T-16
def test_t16_zero_new_dependency_and_direction() -> None:
    """T-16 零依赖 + 依赖方向（INV-10）：AST 无 engine_v2/analytics/batch import；锁文件零 diff。"""
    source = (REPO / "core" / "trial_ledger.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
            if node.module == "core":  # from core import engine_v2 形态（Step 10 F-R5-7）
                imported.update(f"core.{alias.name}" for alias in node.names)
    forbidden = ("core.engine_v2", "core.analytics", "batch_backtest", "core.manifest")
    assert not any(name.startswith(forbidden) for name in imported)

    probe = subprocess.run(
        ["git", "diff", "--name-only", "b10fa63", "--", "pyproject.toml", "uv.lock"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        pytest.skip("git 不可用，跳过锁文件零 diff 断言")
    assert probe.stdout.strip() == ""
