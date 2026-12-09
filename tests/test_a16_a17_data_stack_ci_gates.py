"""A-16 + A-17：V3 数据适配器 / CI 门禁（18 例，TDD 红→绿）。

对应 [IMPL §3](../docs/IMPL_a_16_a_17_data_stack_ci_gates.md)：T-A16-01..12、T-A17-01..06。

> **已知噪声（Step 6 P3-3）**：`UniverseFilterConfig.from_universe_config` 会传入 4 个弃用阈值字段，`build_masks()` 每次调用发 1 条 `DeprecationWarning`（P-012 D3 预期行为）；pytest 未启用 `-W error`，仅入 warnings summary，不影响通过。原型已实测确认。
"""

from __future__ import annotations

import os
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from core.config import BacktestConfig, UniverseConfig
from core.data import DataManager
from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"

DATES = pd.date_range("2024-01-02", periods=4, freq="B")
CODES = ["AAA", "BBB"]


def _frame(values, columns=CODES, dates=DATES) -> pd.DataFrame:
    return pd.DataFrame(np.asarray(values, dtype=np.float64), index=dates, columns=columns)


def _write_data_dir(
    tmp_path: Path,
    *,
    close: pd.DataFrame,
    adj: pd.DataFrame,
    suspend: pd.DataFrame | None = None,
    st: pd.DataFrame | None = None,
    industry: pd.DataFrame | None = None,
    open_frame: pd.DataFrame | None = None,
) -> Path:
    d = tmp_path / "data"
    d.mkdir()
    close.to_pickle(d / "close.pkl")
    adj.to_pickle(d / "stock_adj.pkl")
    if suspend is not None:
        suspend.to_pickle(d / "suspend.pkl")
    if st is not None:
        st.to_pickle(d / "st.pkl")
    if industry is not None:
        industry.to_pickle(d / "industry.pkl")
    if open_frame is not None:
        open_frame.to_pickle(d / "open.pkl")
    return d


def _adapter():
    """S1 红态：模块不存在 → 每例 ModuleNotFoundError（懒导入）。"""
    from core.v3_data_adapter import build_v3_loader

    return build_v3_loader


def _run(loader: DataLoaderV3, cfg: dict | None = None) -> dict:
    config = {
        "initial_capital": 10_000.0,
        "rebalance_freq": 1,
        "top_n": 1,
        "signal_lag": 1,
        "cost_rate": 0.0,
    }
    if cfg:
        config.update(cfg)
    engine = VectorBacktestEngine(config)
    engine.setup(loader)
    return engine.run()


# ---------------- A-16：适配器语义 ----------------


def test_ta16_01_adapter_hfq_removes_split_gap(tmp_path):
    close = _frame([[10.0], [10.0], [5.0], [5.0]], columns=["AAA"])
    adj = _frame([[1.0], [1.0], [2.0], [2.0]], columns=["AAA"])
    factor = _frame([[1.0], [1.0], [1.0], [1.0]], columns=["AAA"])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    result = _run(loader)
    assert abs(result["total_return"]) < 1e-9


def test_ta16_02_adapter_raw_keeps_split_gap(tmp_path):
    close = _frame([[10.0], [10.0], [5.0], [5.0]], columns=["AAA"])
    adj = _frame([[1.0], [1.0], [2.0], [2.0]], columns=["AAA"])
    factor = _frame([[1.0], [1.0], [1.0], [1.0]], columns=["AAA"])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, adjustment="raw", factor=factor)
    result = _run(loader)
    assert result["total_return"] == pytest.approx(-0.5, abs=1e-9)


def test_ta16_03_suspend_mask_excludes_stock(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    suspend = _frame([[1.0, 0.0]] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj, suspend=suspend)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert not loader.mask_data["buyable"][:, 0].any()
    assert loader.mask_data["buyable"][:, 1].all()


def test_ta16_04_st_mask_and_provenance(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    st = _frame([[1.0, 0.0]] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj, st=st)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert not loader.mask_data["buyable"][:, 0].any()
    assert loader.data_provenance["masks_source"] == "data_manager"


def test_ta16_05_industry_exclusion_mask(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    industry = pd.DataFrame([["X", "Y"]] * 4, index=DATES, columns=CODES)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj, industry=industry)
    cfg = BacktestConfig(
        data_dir=d,
        universe=UniverseConfig(exclude_industries=True, excluded_industries=["X"]),
    )
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert not loader.mask_data["buyable"][:, 0].any()
    assert loader.mask_data["buyable"][:, 1].all()


def test_ta16_06_missing_aux_defaults_are_safe(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert loader.mask_data["buyable"].all()
    assert loader.data_provenance["masks_source"] == "data_manager"


def test_ta16_07_misaligned_factor_fails_fast(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4, columns=["BBB", "AAA"])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    with pytest.raises(ValueError, match="factor 的 columns 与 close 不一致"):
        _adapter()(DataManager(cfg), cfg, factor=factor)


def test_ta16_08_factor_passthrough(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[0.1, 0.2], [0.3, 0.4], [0.5, 0.6], [0.7, 0.8]])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    np.testing.assert_allclose(loader.factor_data["factor"], factor.to_numpy())


def test_ta16_09_default_entry_provenance_unchanged(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    loader = DataLoaderV3.from_pandas_dataframes(close=close, factor_dict={"factor": factor})
    assert loader.data_provenance == {
        "price_adjustment": "caller",
        "masks_source": "caller",
        "industry_cap": "unsupported",
    }
    result = _run(loader, {"mask_policy": "allow_missing"})
    assert result["limitations"]["data_provenance"] == loader.data_provenance


def test_ta16_10_pickle_backward_compatible(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    loader = DataLoaderV3.from_pandas_dataframes(close=close, factor_dict={"factor": factor})
    loader.data_provenance = {
        "price_adjustment": "hfq",
        "masks_source": "data_manager",
        "industry_cap": "unsupported",
    }
    path = tmp_path / "loader.pkl"
    loader.save(path)
    loaded = DataLoaderV3.load(path)
    assert loaded.data_provenance == loader.data_provenance

    legacy = {
        "price_data": loader.price_data,
        "factor_data": loader.factor_data,
        "mask_data": loader.mask_data,
        "dates": loader.dates,
        "stocks": loader.stocks,
    }
    legacy_path = tmp_path / "legacy.pkl"
    with open(legacy_path, "wb") as f:
        pickle.dump(legacy, f)
    legacy_loaded = DataLoaderV3.load(legacy_path)
    assert legacy_loaded.data_provenance == {
        "price_adjustment": "caller",
        "masks_source": "caller",
        "industry_cap": "unsupported",
    }


def test_ta16_11_limitations_provenance_contract(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    result = _run(loader)
    limitations = result["limitations"]
    assert limitations["schema_version"] == "1.5"
    assert limitations["data_provenance"] == {
        "price_adjustment": "hfq",
        "masks_source": "data_manager",
        "industry_cap": "unsupported",
    }
    assert set(limitations) == {
        "schema_version",
        "purpose",
        "unsupported_features",
        "selection_rule",
        "tie_break",
        "execution_timing",
        "execution_price",
        "signal_timing",
        "signal_lag",
        "cost_model",
        "cost_components",
        "lot_rounding",
        "lot_size",
        "cash_guard",
        "masks_applied",
        "price_guard",
        "data_provenance",
    }


def test_ta16_12_invalid_adjustment_fails_fast(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    for bad in ("adj", "", None):
        with pytest.raises(ValueError, match="adjustment"):
            _adapter()(DataManager(cfg), cfg, adjustment=bad)  # type: ignore[arg-type]


# ---------------- A-17：CI 门禁契约 ----------------


def _workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_ta17_01_workflow_has_black_gate():
    assert "black --check ." in _workflow()


def test_ta17_02_workflow_has_coverage_flags():
    text = _workflow()
    assert "--cov-fail-under=85" in text
    for source in ("--cov=core", "--cov=live", "--cov=services", "--cov=strategies"):
        assert source in text


def test_ta17_03_uv_sync_locked_and_critical_jobs_preserved():
    text = _workflow()
    assert text.count("uv sync --frozen --extra dev --extra services") >= 2
    assert "uv lock --check" in text
    assert "install-check:" in text


def test_ta17_04_quality_single_version():
    text = _workflow()
    assert "quality:" in text
    assert text.count("--cov-fail-under") == 1
    quality = text.split("\n  quality:", 1)[1].split("\n  lock-check:", 1)[0]
    assert "matrix:" not in quality


def test_ta17_05_black_gate_passes():
    assert "black --check ." in _workflow()
    proc = subprocess.run(
        [sys.executable, "-m", "black", "--check", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_ta17_06_coverage_gate_executable(tmp_path):
    assert "--cov-fail-under=85" in _workflow()
    env = {**os.environ, "COVERAGE_FILE": str(tmp_path / ".coverage")}
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/test_a14_a18_a19_config_namespace.py",
            "-q",
            "--cov=services",
            "--cov-fail-under=1",
            "-p",
            "no:cacheprovider",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stdout[-2000:]
