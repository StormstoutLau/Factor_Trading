# IMPL — A-13：研究内参水印硬化（Step 5）

> **批次**：A-13（P3；终审整改最后一项）
> **日期**：2026-12-09
> **上游**：[RESEARCH](RESEARCH_a_13_research_watermark.md)（Step 2 复审 PASS-WITH-COMMENTS 全落回）/ [DESIGN](DESIGN_a_13_research_watermark.md)（Step 3-4 完成；Step 4 复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/2 P3 全落回，见 DESIGN §9）
> **下游**：CHECKLIST（Step 7）——本文件 C-A13-1..7 / S0-S4 / T-R1..T-R5 / G1-G8 为其输入。
> **基线**：`b38364e`；collect **1910** / 全量 **1909 passed + 1 skipped** / mypy **170 files 0** / black **365** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0 / 覆盖率 **90.33%**。
> **状态**：**Step 5-6 完成**（实施文档定稿；Step 6 独立复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/**2 P3** 全落回——版本核验 4 依赖零新增、注入点逐点可实现、测试源码 ast.parse exit 0 + 10 例与 DESIGN 逐例映射、mock 兼容实测、black 88 列预检 9 行超限已登记 S2 归一化，见 §12）。**批次关闭（2026-12-09）**：feat `2c06a02` 推送，CI run `48336352419` 六 job 全绿；下游 CHECKLIST 全链完成，见 [CHECKLIST](CHECKLIST_a_13_research_watermark.md)。

---

## 1. 改动清单（C-A13-1..7）

| ID | 文件 | 改动 | 类型 / 行数预估 |
|---|---|---|---|
| **C-A13-1** | `core/validation.py` | 已知限制文案提取 5 常量（`KNOWN_LIMITATIONS` 改引用，渲染值逐字不变）；新增 `RESEARCH_WATERMARK_TEXT` / `_WATERMARK_REASON_TEXT` / `requires_research_watermark()` / `build_research_watermark()` | 修改 +34/−5 |
| **C-A13-2** | `core/analytics.py` | import `Mapping` + `build_research_watermark`；`generate_report` 派生水印并传私有方法；`report_data` 增 `research_watermark` 键；`_generate_text_report` / `_generate_csv_report` 增可选 watermark 参数与写入逻辑 | 修改 +30/−4 |
| **C-A13-3** | `core/engine_v2.py` | import 增 `build_research_watermark`；`additional_info["research_watermark"] = build_research_watermark()`（独立调用） | 修改 +3/−1 |
| **C-A13-4** | `tests/test_a13_research_watermark.py` | **新建** 10 例（§5） | 新增约 270 行 |
| **C-A13-5** | `docs/CODE_WIKI.md` | 报告产物表补「研究内参水印」行 + `generate_report` 说明补一句 | 文档 +3 |
| **C-A13-6** | `CHANGELOG.md` | `[Unreleased] → ### Changed` 首条 A-13 | 文档 +1 |
| **C-A13-7** | `docs/PROGRESS.md` | §1.4.1 A-13 行 + §3.157 台账 + 批次关闭 | 文档（Step 9/10 回填） |

> 行数口径：Step 9 落码后以 `git diff --numstat` 订正（同 A-16+A-17 Step 10 RULE-5 P3-1 教训）。

---

## 2. 任务拆解（S0-S4，TDD 顺序）

| 阶段 | 动作 | 目标读数 |
|---|---|---|
| **S0** | 基线复核：`git log -1` / `git status --short` / collect | HEAD `b38364e`；工作树仅 **3 个 a_13 文档**（RESEARCH/DESIGN/IMPL，均未跟踪；Step 6 P3-2 订正）；零源码改动；collect **1910** |
| **S1** | **仅落 C-A13-4**（测试文件） | **collection error**（`ImportError: cannot import name 'build_research_watermark'`；1 error / 0 collected；10 例 0 执行） |
| **S2** | 按 C-A13-1 → C-A13-2 → C-A13-3 原子落码 | **10 passed**（新文件） |
| **S3** | 回归 T-R1..T-R5 + black | 全绿；black **366 unchanged**（365 + 1 新测试文件） |
| **S4** | 门禁 G1-G8 | G1 **1920** / G3 **1919 passed + 1 skipped** / G4 170·0 / G5 366 / G6 3 kept / G7 exit 0 / G8 ≥85 |

> S1 必须在任何 C-A13-1..3 落码前执行并留存原始输出（落码后基线变化不可重放）。
>
> **Step 6 P3-1 落回（black 归一化）**：§5 测试源码块含 **9 行 >88 列**（提取件 `%TEMP%\a13_step6\test_extract.py` 实测 L79/L94/L128/L144/L152/L180-183）——S2 落测试文件后先 `uv tool run --from black==26.5.1 black tests/test_a13_research_watermark.py` 归一化（纯格式化、语义不变）再进 S3；G5 **366 unchanged** 不受影响，CHECKLIST 注明。

---

## 3. 实施细节

### 3.1 `core/validation.py`（C-A13-1）

**改动 A**：常量区（L13-27）替换为：

```python
SCHEMA_VERSION = "1.0"

# 能力常量：随能力实现而修改，禁止在调用处硬编码
PIT_SUPPORTED = False
MULTIPLE_TESTING_SUPPORTED = False
BENCHMARK_SUPPORTED = False  # BacktestConfig.benchmark 仅为占位
WALK_FORWARD_AVAILABLE = True

# 已知限制文案（A-13）：KNOWN_LIMITATIONS 与水印原因共用同一真值源，
# 避免两条文案在声明与水印之间漂移（DESIGN D-A13-2 / Step 4 P2-1）
_LIMITATION_NO_MULTI_TESTING = "未做多重检验校正（无 trials 登记）"
_LIMITATION_NO_PIT = "数据层无 point-in-time 版本轴"
_LIMITATION_NO_BENCHMARK = "基准指数未实现（benchmark 为占位字段）"
_LIMITATION_V2_LOT_BUFFER = "V2 目标持仓为整数股且含 0.985 现金缓冲系数"
_LIMITATION_V3_FILTER = "V3 为筛选器定位：同日收盘成交、无风控/待执行队列"

KNOWN_LIMITATIONS = [
    _LIMITATION_NO_MULTI_TESTING,
    _LIMITATION_NO_PIT,
    _LIMITATION_NO_BENCHMARK,
    _LIMITATION_V2_LOT_BUFFER,
    _LIMITATION_V3_FILTER,
]

# 研究内参水印（A-13）：缺基准实现或缺多重检验校正时，报告产物强制带水印
RESEARCH_WATERMARK_TEXT = "研究内参，仅供内部研究，不可对外发布"

_WATERMARK_REASON_TEXT: dict[str, str] = {
    "benchmark_unsupported": _LIMITATION_NO_BENCHMARK,
    "multiple_testing_unsupported": _LIMITATION_NO_MULTI_TESTING,
}
```

**改动 B**：`build_validation_declaration` 之后追加：

```python
def requires_research_watermark() -> bool:
    """缺基准实现或缺多重检验校正时，报告必须带「研究内参」水印。"""
    return not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)


def build_research_watermark() -> dict[str, Any]:
    """构造结构化水印（报告产物与 ``additional_info`` 共用）。

    条件由能力常量派生：``BENCHMARK_SUPPORTED`` 与 ``MULTIPLE_TESTING_SUPPORTED``
    同时为 True 时水印自动消失，调用点无需改动。

    Returns:
        键集固定 4 键：``required`` / ``text`` / ``reasons`` / ``reasons_text``。
    """
    reasons: list[str] = []
    if not BENCHMARK_SUPPORTED:
        reasons.append("benchmark_unsupported")
    if not MULTIPLE_TESTING_SUPPORTED:
        reasons.append("multiple_testing_unsupported")
    return {
        "required": requires_research_watermark(),
        "text": RESEARCH_WATERMARK_TEXT if reasons else None,
        "reasons": reasons,
        "reasons_text": [_WATERMARK_REASON_TEXT[reason] for reason in reasons],
    }
```

**不变量**：`SCHEMA_VERSION` / 四项能力常量 / `build_validation_declaration` 函数体零改动；`KNOWN_LIMITATIONS` 渲染值逐字不变（5 条文案与顺序一致）。

### 3.2 `core/analytics.py`（C-A13-2）

**改动 A**：imports（L15/L22 区域）：

```python
from typing import Any, Mapping, Optional

from core.metrics import DEFAULT_RISK_FREE_RATE, compute_metrics
from core.tracker import PortfolioSnapshot
from core.validation import build_research_watermark
```

**改动 B**：`PerformanceAnalyzer.generate_report`（L330-370）在 `metrics` 计算后派生水印并传入两个私有方法，`report_data` 增第 4 键：

```python
        # 计算性能指标
        metrics = self.calculate_performance_metrics()

        # 研究内参水印（A-13）：由能力常量派生，所有调用方强制生效（D-A13-5）
        watermark = build_research_watermark()

        # 生成图表
        performance_chart_path = output_dir / "performance_chart.png"
        self.generate_performance_chart(performance_chart_path)

        monthly_heatmap_path = output_dir / "monthly_returns_heatmap.png"
        self.generate_monthly_returns_heatmap(monthly_heatmap_path)

        # 生成文本报告
        report_path = output_dir / "performance_report.txt"
        self._generate_text_report(metrics, report_path, watermark)

        # 生成CSV报告
        csv_report_path = output_dir / "performance_metrics.csv"
        self._generate_csv_report(metrics, csv_report_path, watermark)

        report_data = {
            "metrics": metrics,
            "charts": {
                "performance_chart": performance_chart_path,
                "monthly_heatmap": monthly_heatmap_path,
            },
            "reports": {"text_report": report_path, "csv_report": csv_report_path},
            "research_watermark": watermark,
        }
```

**改动 C**：`_generate_text_report`（L372）签名与首部写入：

```python
    def _generate_text_report(
        self,
        metrics: dict[str, Any],
        output_path: Path,
        watermark: Optional[Mapping[str, Any]] = None,
    ):
        """生成文本报告

        Args:
            metrics: 性能指标
            output_path: 输出路径
            watermark: 研究内参水印（A-13；``required`` 为真时写首部 banner）
        """
        with open(output_path, "w", encoding="utf-8") as f:
            if watermark and watermark.get("required"):
                f.write("=" * 60 + "\n")
                f.write(f"[研究内参] {watermark['text']}\n")
                f.write("原因：" + "；".join(watermark["reasons_text"]) + "\n")
                f.write("详见 results.additional_info.validation_declaration\n")
                f.write("=" * 60 + "\n\n")
            f.write("回测性能报告\n")
            # ……以下原报告内容逐字不变……
```

**改动 D**：`_generate_csv_report`（L420）签名与首数据行：

```python
    def _generate_csv_report(
        self,
        metrics: dict[str, Any],
        output_path: Path,
        watermark: Optional[Mapping[str, Any]] = None,
    ):
        """生成CSV报告

        Args:
            metrics: 性能指标
            output_path: 输出路径
            watermark: 研究内参水印（A-13；``required`` 为真时写表头后首数据行）
        """
        # 准备CSV数据
        csv_data = []

        # 研究内参水印（A-13）：表头后第一数据行（D-A13-8）
        if watermark and watermark.get("required"):
            csv_data.append(
                ["研究内参（不可对外发布）", "", "；".join(watermark["reasons_text"])]
            )

        # 收益指标
        csv_data.append(["收益指标", "", ""])
        # ……以下原 CSV 行逐字不变……
```

**不变量**：便捷函数 `generate_report`（L465-485）签名零改动；表头 `指标名称,数值,备注` 与列数 3 不变；txt/csv 编码（utf-8 / utf-8-sig）不变。

### 3.3 `core/engine_v2.py`（C-A13-3）

**改动 A**：L79：

```python
from core.validation import build_research_watermark, build_validation_declaration
```

**改动 B**：`validation_declaration` 块（L2378-2383）之后追加：

```python
        # 研究内参水印（A-13）：能力常量派生；独立调用而非读 report_data（D-A13-6 mock 兼容）
        additional_info["research_watermark"] = build_research_watermark()
```

**不变量**：`results` 组装（L2424-2431）零改动；4 个 mock `generate_report` 的既有测试零改动（引擎不读 `report_data["research_watermark"]`）。

---

## 4. 接口与回退点

| 接口 | 签名 | 回退点 |
|---|---|---|
| `requires_research_watermark` | `() -> bool` | 删除函数 + 调用处（`build_research_watermark` 内 1 行） |
| `build_research_watermark` | `() -> dict[str, Any]`（4 键） | 删除函数 + engine 1 行 + analytics 1 行 |
| `PerformanceAnalyzer.generate_report` | `(self, output_dir: Path) -> dict[str, Any]`（**不变**） | 删 `report_data` 第 4 键 + 两处私有调用参数 |
| `_generate_text_report` | `(self, metrics, output_path, watermark: Optional[Mapping[str, Any]] = None)` | 删参数 + banner 6 行（回到原首行「回测性能报告」） |
| `_generate_csv_report` | `(self, metrics, output_path, watermark: Optional[Mapping[str, Any]] = None)` | 删参数 + 首插入 4 行（表头恢复首行） |
| `core.analytics.generate_report` | `(snapshots, trades_df, output_dir, *, risk_free_rate=...)`（**不变**） | 无需回退（签名未变） |

---

## 5. 测试文件源码（C-A13-4，10 例）

`tests/test_a13_research_watermark.py`：

```python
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
    assert watermark["reasons"] == ["benchmark_unsupported", "multiple_testing_unsupported"]
    assert len(watermark["reasons_text"]) == 2
    # Step 4 P2-1 交叉锁：水印原因文案必须来自 KNOWN_LIMITATIONS（单真值源）
    for reason in watermark["reasons"]:
        assert validation._WATERMARK_REASON_TEXT[reason] in validation.KNOWN_LIMITATIONS


def test_t_a13_02_watermark_disappears_when_capabilities_supported(monkeypatch):
    monkeypatch.setattr(validation, "BENCHMARK_SUPPORTED", True)
    monkeypatch.setattr(validation, "MULTIPLE_TESTING_SUPPORTED", True)

    assert build_research_watermark() == {
        "required": False,
        "text": None,
        "reasons": [],
        "reasons_text": [],
    }


def test_t_a13_03_requires_watermark_four_combinations(monkeypatch):
    for benchmark, multiple, expected in (
        (False, False, True),
        (True, False, True),
        (False, True, True),
        (True, True, False),
    ):
        monkeypatch.setattr(validation, "BENCHMARK_SUPPORTED", benchmark)
        monkeypatch.setattr(validation, "MULTIPLE_TESTING_SUPPORTED", multiple)
        assert requires_research_watermark() is expected


def test_t_a13_04_text_report_has_watermark_banner(tmp_path):
    report_data = generate_report(_snapshots(), _empty_trades(), tmp_path)

    lines = (tmp_path / "performance_report.txt").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "=" * 60
    assert "[研究内参]" in lines[1]
    assert RESEARCH_WATERMARK_TEXT in lines[1]
    assert lines[2].startswith("原因：")
    assert "additional_info.validation_declaration" in lines[3]
    assert "回测性能报告" in lines
    assert report_data["research_watermark"]["required"] is True


def test_t_a13_05_no_banner_when_capabilities_supported(tmp_path, monkeypatch):
    monkeypatch.setattr(validation, "BENCHMARK_SUPPORTED", True)
    monkeypatch.setattr(validation, "MULTIPLE_TESTING_SUPPORTED", True)

    report_data = generate_report(_snapshots(), _empty_trades(), tmp_path)

    lines = (tmp_path / "performance_report.txt").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "回测性能报告"
    assert report_data["research_watermark"]["required"] is False


def test_t_a13_06_csv_watermark_row_after_header(tmp_path):
    generate_report(_snapshots(), _empty_trades(), tmp_path)

    lines = (tmp_path / "performance_metrics.csv").read_text(encoding="utf-8-sig").splitlines()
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
    ]
    assert list(inspect.signature(PerformanceAnalyzer.generate_report).parameters) == [
        "self",
        "output_dir",
    ]
```

**夹具**：合成快照 60 日（跨月）+ 空 trades；引擎用例复用 `_synth_fixture`（`write_price_fixture` / `write_factor`，与 `test_validation_declaration.py` 同源）。**红态预注册**：S1 = collection error（1 error / 0 collected）。

---

## 6. 低效操作排除表

| 低效操作 | 排除理由 |
|---|---|
| 每改一个 core 文件跑一次全量 pytest | 合并为 S2 一次性绿 + S3 一次回归；单文件 10 例不足 1 分钟 |
| 为水印新建异常类 / 配置项 / 环境变量 | 无行为分支，纯派生展示；新增配置面违反 ADR-0010 第 2 问 |
| 在 analytics / engine 各写一份原因文案 | 双真值源（Step 4 P2-1 已裁决提取常量） |
| 给公共 `generate_report` 加 `research_watermark` 参数 | 留下 examples 豁免面（D-A13-5）；参数化仅私有方法内部用 |
| 修改 `validation_declaration` 增键 | 破坏 10 键契约锁 + schema「1.0」 |
| 用 pytest 参数化跑四能力组合 | 单测内 4 元组循环即可，避免 4 个用例计数膨胀与读数歧义 |
| 水印内写生成时间 / commit | 破坏产物可复现 diff（D-A13-7） |
| 为 txt/csv 水印单独建 golden | golden 为数值面；水印断言由本文件 10 例承载 |

---

## 7. 回归矩阵（T-R1..T-R5）

| ID | 命令 | 目标 | 说明 |
|---|---|---|---|
| **T-R1** | `pytest tests/test_validation_declaration.py -q` | **4 passed**（零改动） | INV-A13-1：10 键 / schema / len==5 契约锁原样绿 |
| **T-R2** | `pytest tests/ -k golden -q` | **25 passed**，`tests/golden/` 零 diff | 数值口径零变化 |
| **T-R3** | `pytest tests/test_p023_quality_guardrails.py tests/test_p025_day_error_diagnostics.py tests/test_p050_engine_integration.py tests/test_rebalance_exits.py -q` | 全绿（计数 Step 9 实测入档） | 四文件 mock `core.engine_v2.generate_report`，验证 D-A13-6 零改动 |
| **T-R4** | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | 全绿（计数 Step 9 实测入档） | 指标单源 + analytics 既有行为不回归 |
| **T-R5** | `pytest tests/test_compatibility.py -q` | 全绿 | `from core.analytics import generate_report` 导入兼容 |

---

## 8. 门禁（G1-G8，Step 9 实测 / Step 10 独立重跑）

| ID | 门禁 | 命令 | 目标 | 基线 |
|---|---|---|---|---|
| **G1** | collect | `pytest --collect-only -q` | **1920**（1910 + 10） | 1910 |
| **G2** | 本批用例 | `pytest tests/test_a13_research_watermark.py -q` | **10 passed** | — |
| **G3** | 全量 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q` | **1919 passed + 1 skipped**（预注册，以实测为准） | 1909+1 |
| **G4** | mypy | 仓内既有 CI 全串 | **170 files 0 errors**（无新增 core 文件） | 170·0 |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **366 unchanged**（365 + 1 新测试文件） | 365 |
| **G6** | lint-imports | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** | 3 kept |
| **G7** | lock | `uv lock --check` | **exit 0** | exit 0 |
| **G8** | 覆盖率 | `pytest tests/ … --cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **≥85%**（基线 90.33%，新增代码全覆盖） | 90.33% |

> G5 本地执行纪律沿用 A-16+A-17：锁版本 black 隔离运行，**禁用 `uv run`**（会 prune 本地 web extra）；G8 本地 `COVERAGE_FILE` 指仓外 + `-p no:cacheprovider`。

---

## 9. 风险与回退（继承 DESIGN §6）

| ID | 风险 | 缓解 / 回退 |
|---|---|---|
| R-A13-1 | CSV 首数据行影响外部解析 | 仓内无解析（E3 C-A13-10）；CODE_WIKI 标注行位置；回退 = 删首插入 4 行 |
| R-A13-2 | 引擎 mock 测试 KeyError | D-A13-6 独立调用；T-R3 承载 |
| R-A13-3 | import 环 | `validation → metrics` 单向（Step 4 已核）；回退 = analytics 延迟导入 |
| R-A13-4 | 中文编码 | 沿用 utf-8 / utf-8-sig；不新增编码面 |
| R-A13-5 | golden / 数值 | 水印不触碰 metrics；T-R2 零重录 |
| R-A13-6 | 能力升级后水印残留 | T-A13-02/03 派生覆盖 |

---

## 10. U/O 收口

| ID | 落点 |
|---|---|
| U-A13-1/2/3/4/5 | 全部已裁决（DESIGN §2 D-A13-3/4/7/8/5）；本文件无新未决 |
| O-A13-1 | 基准数据链路独立批次（`create_benchmark_from_universe` 未接入） |
| O-A13-2 | trials ledger / 多重检验校正沿 U-P051b-8 |
| O-A13-3 | V3 无报告产物，水印不覆盖 V3 |
| O-A13-4 | 水印为工程控制，非监管/合规声明 |

---

## 11. 外部复用与上游锚点（SPEC v1.8.0 §11）

**N/A + 理由**：本批零外部复用——实现仅使用仓内既有模块（`core.validation` / `core.metrics` / `core.analytics` / `core.engine_v2`）与标准库（`typing`；测试侧 `inspect` / `re`）+ 既有测试依赖（pytest / pandas / numpy）。未引入任何第三方代码、算法实现或配置范式，故不适用 Adopt→Adapter→Fork→Build 决策表与源码级上游锚点；无许可证面变动。验证锚点为既有门禁链（G1-G8）+ 本批 10 例，见 §7/§8。

---

## 12. Step 6 复审记录（独立 agent 只读，2026-12-09）

- **判定**：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **2 P3**；落回后放行 Step 7）。复审基座异构（与作者不同模型）。
- **七主线读数**：
  - **git 现场**：HEAD `b38364e`；未跟踪恰 3 个 a_13 文档；`git diff`/`--cached` 空，零源码改动。✅
  - **版本存在性（契约硬约束）**：4 依赖核验零新增（numpy 2.4.6 / pandas 3.0.3 / pytest 9.0.3 / black 26.5.1，pyproject 约束与 uv.lock 锁定逐行贴出）；`git ls-files "*.py"` 计数 **365** 与 A-16+A-17 CHECKLIST §5 G5 行同值 → G5 目标 366=365+1 口径自洽。✅
  - **签名可实现**：validation.py L13-27 逐行对照——`KNOWN_LIMITATIONS` 五条常量化后**逐字不变且顺序一致**；`requires_research_watermark()` 四组合手推（F/F=T、T/F=T、F/T=T、T/T=F）与 reasons 派生数学等价；analytics.py 私有方法全仓仅 2 处调用（grep 确认）、便捷函数零触碰；engine_v2.py 追加点可行、results 仅读三键；**import 无环复验**通过。✅
  - **测试源码可实现（E2）**：提取件 `%TEMP%\a13_step6\test_extract.py`（205 行）`ast.parse` **exit 0**；`def test_` 恰 **10** 例与 DESIGN §5 逐例对应；`_synth_fixture` 两函数签名/调用形状匹配（L38/L124）；`compute_metrics` 签名与 `MetricsResult` 四字段逐字命中（metrics L57/L40-44）；`risk_free_rate=0.03` == `DEFAULT_RISK_FREE_RATE`；S1 红态语义复核正确（import 顺序 → collection error 1 error / 0 collected）。✅（含 P3-1 预检）
  - **DESIGN 对齐**：三文件源码块语义一致，Step 4 P2-1 常量提取 + T-A13-01 交叉断言已落源码块；INV-A13-1..7 承载齐（1→T-R1+T-A13-08 / 2→T-A13-09+T-R2 / 3→T-A13-10 / 4→02+03 / 5→07 / 6→10 / 7→08+T-R3）；S4 读数推算自洽（mypy 目标串不含 tests → 170 不变）。✅
  - **mock 兼容**：4 文件 return_value 三键实测（p023 L151 / p025 L219 / p050 L149 / rebalance L280）；引擎不读 `report_data["research_watermark"]` → 零改动通过。✅
  - **排除表/回退点/§11**：排除表 8 条各有理由；回退点逐行文件+动作具体（banner 6 行=if+5 write、CSV 4 行=if+3 append 口径自洽）；§11 N/A 理由成立。✅
- **发现与落回（2 P3 全收口）**：
  - **P3-1** §5 测试源码块 **9 行超 black 88 列**（G5 首跑必红）→ §2 落回：S2 落测试文件后先锁版本 black 归一化再进 S3（纯格式化语义不变），CHECKLIST 注明（已修，§2 注记）。
  - **P3-2** §2 S0「工作树仅 2 个 a_13 文档」为 Step 5 时点口径，Step 9 执行时实为 3 个 → S0 读数订正「3 个 a_13 文档 + 零源码改动」（已修，§2）。
- **版本核验表**：

| 依赖 | pyproject 约束 | uv.lock 锁定 | 状态 |
|---|---|---|---|
| numpy | L28 `numpy>=1.23.0` | L1817-18 **2.4.6** | ✅ 零新增 |
| pandas | L29 `pandas>=2.0.0` | L1964-65 **3.0.3** | ✅ 零新增 |
| pytest | L55 `pytest>=7.4.0`（dev） | L2428-29 **9.0.3** | ✅ 零新增 |
| black | L57 `black~=26.0`（dev） | L220-21 **26.5.1** | ✅ 零新增 |
| 工作树 diff | `git diff`/`--cached` 空 | — | ✅ 零改动 |

- **复审诚实边界**（复审员自报）：三 core 文件关键区段、_synth_fixture/metrics 签名、pyproject/uv.lock/CHECKLIST、4 mock 文件实读实测；测试源码 ast 解析 + 88 列扫描 + 计数实测；四组合语义手推；未运行 pytest（只读约束）；写盘仅 `%TEMP%\a13_step6\`（临时提取件）。
