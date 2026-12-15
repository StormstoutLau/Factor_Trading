"""A-13：研究内参水印（报告产物 + 引擎声明）。

验证：
1. 缺基准 / 缺多重检验校正时，txt / csv / report_data / additional_info 均带水印；
2. 水印条件由能力常量派生，能力落地后自动消失；
3. validation_declaration 10 键契约不变、metrics 数值零变化、公共签名零变更。
"""

from __future__ import annotations

import inspect
import re

import numpy as np
import pandas as pd
import pytest

from _synth_fixture import write_factor, write_price_fixture
from core import validation
from core.analytics import PerformanceAnalyzer, generate_report
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.metrics import compute_metrics
from core.tracker import PortfolioSnapshot
from core.trials import TrialsContext
from core.validation import (
    RESEARCH_WATERMARK_TEXT,
    build_research_watermark,
    requires_research_watermark,
)

ENGINE_DATES = pd.bdate_range("2024-01-02", periods=8)
ENGINE_CODES = [f"00000{i}" for i in range(1, 5)]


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
    columns = [
        "date",
        "stock",
        "side",
        "quantity",
        "price",
        "amount",
        "cost",
        "net_amount",
    ]
    return pd.DataFrame(columns=columns)


def _run_engine(tmp_path):
    rng = np.random.default_rng(20261209)
    prices = 10.0 * np.cumprod(
        1.0 + rng.normal(0.0, 0.01, (len(ENGINE_DATES), len(ENGINE_CODES))), axis=0
    )
    write_price_fixture(tmp_path, ENGINE_DATES, ENGINE_CODES, prices)
    write_factor(tmp_path, "factor_value", prices.tolist(), ENGINE_DATES, ENGINE_CODES)

    cfg = BacktestConfig(
        data_dir=tmp_path,
        output_dir=tmp_path / "out",
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
    )
    engine = BacktestEngineV2(cfg)
    engine.setup()
    return engine.run()


def test_t_a13_01_default_watermark_structure():
    watermark = build_research_watermark()

    assert set(watermark) == {"required", "text", "reasons", "reasons_text"}
    assert watermark["required"] is True
    assert watermark["text"] == RESEARCH_WATERMARK_TEXT
    assert watermark["reasons"] == ["multiple_testing_unsupported"]
    assert len(watermark["reasons_text"]) == 1
    # Step 4 P2-1 交叉锁：水印原因文案必须来自 KNOWN_LIMITATIONS（单真值源）
    for reason in watermark["reasons"]:
        assert validation._WATERMARK_REASON_TEXT[reason] in validation.KNOWN_LIMITATIONS


def test_t_a13_02_watermark_disappears_when_capabilities_supported(monkeypatch):
    """L6（U-P051b-8）：能力具备 **且** 本 run 已应用校正 → 水印消失（精确形态）。"""
    monkeypatch.setattr(validation, "BENCHMARK_SUPPORTED", True)
    monkeypatch.setattr(validation, "MULTIPLE_TESTING_SUPPORTED", True)

    assert build_research_watermark(multiple_testing_applied=True) == {
        "required": False,
        "text": None,
        "reasons": [],
        "reasons_text": [],
    }


def test_t_a13_03_requires_watermark_eight_combinations(monkeypatch):
    """L6 八行真值表：能力（B / M）× per-run applied（A）；原 4 组合语义全部保留。"""
    rows = (
        (True, True, True, False, []),
        (True, True, False, True, ["multiple_testing_unsupported"]),
        (True, False, True, True, ["multiple_testing_unsupported"]),
        (True, False, False, True, ["multiple_testing_unsupported"]),
        (False, True, True, True, ["benchmark_unsupported"]),
        (False, True, False, True, ["benchmark_unsupported", "multiple_testing_unsupported"]),
        (False, False, True, True, ["benchmark_unsupported", "multiple_testing_unsupported"]),
        (False, False, False, True, ["benchmark_unsupported", "multiple_testing_unsupported"]),
    )
    for benchmark, multiple, applied, expected_required, expected_reasons in rows:
        monkeypatch.setattr(validation, "BENCHMARK_SUPPORTED", benchmark)
        monkeypatch.setattr(validation, "MULTIPLE_TESTING_SUPPORTED", multiple)
        assert requires_research_watermark(multiple_testing_applied=applied) is expected_required
        assert (
            build_research_watermark(multiple_testing_applied=applied)["reasons"]
            == expected_reasons
        )


def test_t_a13_04_text_report_has_watermark_banner(tmp_path):
    report_data = generate_report(_snapshots(), _empty_trades(), tmp_path)

    report_path = tmp_path / "performance_report.txt"
    lines = report_path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "=" * 60
    assert "[研究内参]" in lines[1]
    assert RESEARCH_WATERMARK_TEXT in lines[1]
    assert lines[2].startswith("原因：")
    assert "additional_info.validation_declaration" in lines[3]
    assert "回测性能报告" in lines
    assert report_data["research_watermark"]["required"] is True


def test_t_a13_05_no_banner_when_capabilities_supported(tmp_path, monkeypatch):
    """L6：能力具备且本 run 已应用校正 → txt 无 banner（U-P051b-8 per-run 化）。"""
    monkeypatch.setattr(validation, "BENCHMARK_SUPPORTED", True)
    monkeypatch.setattr(validation, "MULTIPLE_TESTING_SUPPORTED", True)

    analyzer = PerformanceAnalyzer()
    analyzer.set_data(_snapshots(), _empty_trades())
    analyzer.set_trials_context(TrialsContext("a13-05", 10, 5, 0.0, 0.02))
    report_data = analyzer.generate_report(tmp_path)

    report_path = tmp_path / "performance_report.txt"
    lines = report_path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "回测性能报告"
    assert report_data["research_watermark"]["required"] is False


def test_t_a13_06_csv_watermark_row_after_header(tmp_path):
    generate_report(_snapshots(), _empty_trades(), tmp_path)

    csv_path = tmp_path / "performance_metrics.csv"
    lines = csv_path.read_text(encoding="utf-8-sig").splitlines()
    assert lines[0] == "指标名称,数值,备注"
    assert lines[1].startswith("研究内参（不可对外发布）")
    assert len(lines[1].split(",")) == 3


def test_t_a13_07_report_data_watermark_key(tmp_path):
    report_data = generate_report(_snapshots(), _empty_trades(), tmp_path)

    assert set(report_data) == {"metrics", "charts", "reports", "research_watermark"}
    assert report_data["research_watermark"] == build_research_watermark()


def test_t_a13_08_engine_additional_info_watermark(tmp_path):
    additional = _run_engine(tmp_path)["additional_info"]

    assert additional["research_watermark"] == build_research_watermark()
    declaration = additional["validation_declaration"]
    assert len(declaration) == 10
    assert declaration["schema_version"] == "1.0"
    assert len(declaration["known_limitations"]) == 5


def test_t_a13_09_metrics_unchanged(tmp_path):
    snapshots = _snapshots()
    report_data = generate_report(snapshots, _empty_trades(), tmp_path)

    expected = compute_metrics([s.total_value for s in snapshots], risk_free_rate=0.03)
    assert report_data["metrics"]["total_return"] == pytest.approx(expected.total_return)
    assert report_data["metrics"]["annual_return"] == pytest.approx(expected.annual_return)
    assert report_data["metrics"]["sharpe_ratio"] == pytest.approx(expected.sharpe_ratio)
    assert report_data["metrics"]["max_drawdown"] == pytest.approx(expected.max_drawdown)


def test_t_a13_10_watermark_reproducible_and_signature_stable():
    first = build_research_watermark()
    second = build_research_watermark()
    assert first == second

    payload = str(first["text"]) + "".join(first["reasons_text"])
    assert not re.search(r"\d{4}-\d{2}-\d{2}", payload)
    assert "commit" not in payload.lower()
    assert "C:\\" not in payload and "/tmp" not in payload

    assert list(inspect.signature(generate_report).parameters) == [
        "snapshots",
        "trades_df",
        "output_dir",
        "risk_free_rate",
        "benchmark_returns",
        "trials_context",
    ]
    analyzer_signature = inspect.signature(PerformanceAnalyzer.generate_report)
    assert list(analyzer_signature.parameters) == ["self", "output_dir"]
