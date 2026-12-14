# IMPL — O-A13-1：基准数据链路（Step 5）

> **批次**：O-A13-1（观察项承接；A-13 关闭时登记的「基准数据链路独立批次」）
> **日期**：2026-12-15
> **上游**：[RESEARCH](RESEARCH_o_a13_1_benchmark_link.md)（Step 2 复审 PASS-WITH-COMMENTS 全落回）/ [DESIGN](DESIGN_o_a13_1_benchmark_link.md)（Step 3-4 完成；Step 4 复审 **PASS-WITH-COMMENTS** 0 P1 / 0 P2 / 3 P3 全落回，见 DESIGN §11）
> **下游**：CHECKLIST（Step 7）——本文件 C-OA13-1..10 / S0-S4 / T-R1..T-R6 / G1-G8 为其输入。
> **基线**：`d88646a`；collect **1930** / 全量 **1929 passed + 1 skipped** / mypy **170 files 0** / black **367** / lint-imports **3 kept** / `uv lock --check` exit 0 / 覆盖率 **90.36%**。
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 5-6 结论（实施文档定稿；Step 6 独立复审 **PASS-WITH-COMMENTS** 0 P1 / 1 P2 / 7 P3 全落回，见 §12）已落码；**Step 10 落回**：§3.1 / §5 / §7 与代码同步退化 TE 判据（`IR_TE_EPSILON` + T-OA13-13，审计 P2-2）、§1 行数口径回填 `git diff --numstat` 实测（P3-2）、§8 门禁目标修订注记（G1 1943 / G2 13 / G3 1942+1）。实测 `core/benchmark.py` **116 行**、测试 **403 行 / 13 例**；feat `5d69221` + CI run `49369312373` 六 job 全绿。
> **契约**：SPEC_PROCESS L135（每个接口签名 + 回退点；低效排除表非空）｜L178-192（§11 五节 + `决策:` 陈述行）｜F5 红→绿两读数见 §2。

---

## 1. 改动清单（C-OA13-1..10）

| ID | 文件 | 改动 | 类型 / 行数预估 |
|---|---|---|---|
| **C-OA13-1** | `core/benchmark.py` | **新建**：2 源 token + `SUPPORTED_BENCHMARK_SOURCES` + `BENCHMARK_METHOD` + `validate_benchmark_source` / `build_benchmark_returns` / `compute_active_metrics` | 新增约 **+150** |
| **C-OA13-2** | `core/validation.py` | `BENCHMARK_SUPPORTED=True`；`_LIMITATION_NO_BENCHMARK` 文案改写；`build_validation_declaration` 增 `benchmark_applied` 关键字 + `comparable` per-run | 修改 **+8/−4** |
| **C-OA13-3** | `core/analytics.py` | import `compute_active_metrics`；`benchmark_returns` 属性 + `set_benchmark_returns`；`calculate_performance_metrics` 去重快照并合并相对指标；txt/CSV 增「基准与超额指标」节；便捷 `generate_report` 增 `benchmark_returns` 关键字 | 修改 **+62/−3** |
| **C-OA13-4** | `core/engine_v2.py` | import benchmark 四符号；setup 期校验；新增 `_resolve_benchmark_returns`；`_generate_results` 传基准序列 + `additional_info["benchmark"]` + 声明 `benchmark_applied` | 修改 **+42/−2** |
| **C-OA13-5** | `core/config.py` | `benchmark` 字段注释改 token 语义（类型/默认值不变） | 注释 **±1** |
| **C-OA13-6** | `tests/test_o_a13_1_benchmark_link.py` | **新建 12 例**（§5 全文）；Step 10 追加 T-OA13-13 → 13 例 | 新增约 **+340**（实测 403 行） |
| **C-OA13-7** | `tests/test_a13_research_watermark.py` | T-A13-01 reasons 期望 1 项；T-A13-10 签名锁 5 项 | 修改 **2 处** |
| **C-OA13-8** | `tests/test_validation_declaration.py` | L109-116 改 supported token + `comparable True`；`test_capability_flags_are_false` docstring 订正 | 修改 **2 处** |
| **C-OA13-9** | `docs/CODE_WIKI.md` / `CHANGELOG.md` | 报告产物表 + 「基准与超额」行；`generate_report` 签名说明；`[Unreleased] → Changed` 一条 | 文档 **+5** |
| **C-OA13-10** | `docs/PROGRESS.md` | §1.4 O-A13-1 行 + §3.xxx 台账 + 批次关闭（Step 10） | 文档（Step 9/10 回填） |

> 行数口径：Step 9 落码后以 `git diff --numstat` 订正（沿用 A-16+A-17 Step 10 RULE-5 P3-1 教训）。
> **Step 10 实测订正（P3-2 落回，2026-12-15）**：`git diff --numstat` = `core/analytics.py` **+65/−0**（预估 +62/−3）｜`core/engine_v2.py` **+62/−1**（预估 +42/−2）｜`core/validation.py` **+6/−4**（预估 +8/−4）｜`core/config.py` **+2/−1**（预估 ±1）｜`tests/test_a13_research_watermark.py` **+3/−5**｜`tests/test_validation_declaration.py` **+6/−6**；新建文件末行编号 = `core/benchmark.py` **116 行**（预估约 +150，含 Step 10 的 `IR_TE_EPSILON`）｜`tests/test_o_a13_1_benchmark_link.py` **403 行**（预估约 +340，13 例）。行数差主要来自 S3c black 归一化（100 列）与 Step 10 追加的退化 TE 用例，非设计外改动。

---

## 2. 任务拆解（S0-S4，TDD 顺序）

| 阶段 | 动作 | 目标读数 |
|---|---|---|
| **S0** | 基线复核：`git log -1` / `git status --porcelain` / collect | HEAD `d88646a`；工作树仅 **3 个本批文档**（RESEARCH/DESIGN/IMPL 均未跟踪）+ **零源码改动**；collect **1930** |
| **S1** | **仅落 C-OA13-6**（新测试文件） | **collection error**（`ModuleNotFoundError: No module named 'core.benchmark'`；ImportError 族；1 error / 0 collected；12 例 0 执行；Step 6 P3-1 订正） |
| **S2** | 仅落 **C-OA13-1**（`core/benchmark.py`） | 新文件 **5 passed / 7 failed**（T-1/2/3/4/10 绿；T-5/6/7/8/9/11/12 红——validation/analytics/engine 未接线） |
| **S3a** | 落 **C-OA13-2 → C-OA13-5**（validation/analytics/engine/config） | 新文件 **12 passed**；同时 **T-A13-01 / T-A13-10 / test_validation_declaration L116 三处红**（契约锁按设计翻转，预期） |
| **S3b** | 落 **C-OA13-7 / C-OA13-8**（既有测试语义跟随） | `test_a13_research_watermark.py` **10 passed**；`test_validation_declaration.py` **4 passed** |
| **S3c** | 锁定版 black 归一化（Step 6 P2-1）：`uv tool run --from black==26.5.1 black core/benchmark.py core/validation.py core/analytics.py core/engine_v2.py core/config.py tests/test_o_a13_1_benchmark_link.py tests/test_a13_research_watermark.py tests/test_validation_declaration.py` | 纯格式化（语义不变）；归一化后 `black --check .` **369 unchanged** |
| **S4** | 门禁 G1-G8 + 回归 T-R1..T-R6 | 见 §8；全绿且 golden 零 diff |

> S1 必须在任何 C-OA13-1..5 落码前执行并留存原始输出（落码后基线变化不可重放）。
> S3a 的三处红是**设计预期的契约翻转**，不是回归；S3b 只更新期望值与签名列表，不删除任何断言（DESIGN §6 已登记）。
> **S3c 存在原因（Step 6 P2-1）**：仓内 `pyproject.toml` L104-106 `line-length = 100`，而本文件 §3/§5 的源码块按 **88 列**排版；实测 `black --line-length 88` 两块 unchanged、按仓内 100 列配置则 12 处 hunk 需重排。S3c 为纯格式化步骤（语义零变化），G5 目标因此改写为「归一化后 369 unchanged」。

---

## 3. 实施细节

### 3.1 `core/benchmark.py`（C-OA13-1，新建全文）

```python
"""基准数据链路（O-A13-1）。

口径来源：RESEARCH K-3（逐期主动收益）+ OS-1/OS-2（双实现锚点）。
官方指数点位未实现：不在 SUPPORTED_BENCHMARK_SOURCES 内的 token 在 setup 期
显式 ValueError，不静默降级（DESIGN D-OA13-1 / D-OA13-2）。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from core.attribution import create_benchmark_from_universe
from core.metrics import ANNUALIZATION_DAYS

BENCHMARK_UNIVERSE_EQUAL = "universe_equal_weight"
BENCHMARK_UNIVERSE_MKTCAP = "universe_mktcap_weight"
SUPPORTED_BENCHMARK_SOURCES = frozenset(
    {BENCHMARK_UNIVERSE_EQUAL, BENCHMARK_UNIVERSE_MKTCAP}
)
# 预留：官方指数源（如 "index:000300.SH"）待指数 pkl 数据接入后在此注册（O-OA13-2）
# Step 10 P2-2 落回：年化 TE 低于该阈值视为退化（恒定主动收益的浮点噪声），IR 返回 0.0
IR_TE_EPSILON = 1e-12

BENCHMARK_METHOD: dict[str, object] = {
    "annualization_days": ANNUALIZATION_DAYS,
    "equal_weight": "mean(daily returns of buyable constituents), skipna",
    "mktcap_weight": "sum(r_i*mktcap_i)/sum(mktcap_i) over valid constituents",
    "alignment": "date intersection; drop NaN either side; no ffill; require >=2",
    "active_return": "portfolio_return - benchmark_return (per period, arithmetic)",
    "tracking_error": "std(active_return, ddof=1)*sqrt(252)",
    "information_ratio": "mean(active_return)*252/tracking_error (TE<=1e-12 -> 0.0)",
    "benchmark_total_return": "(1+b).prod()-1 over aligned periods",
    "excess_return_geometric": "(1+portfolio_aligned)/(1+benchmark)-1",
}


def validate_benchmark_source(source: str | None, *, mktcap_available: bool) -> None:
    """setup 期校验（D-OA13-2）：未支持 token / 缺 mktcap → ValueError。"""
    if source is None:
        return
    if source not in SUPPORTED_BENCHMARK_SOURCES:
        raise ValueError(
            "benchmark 仅支持 universe 代理基准 "
            f"{sorted(SUPPORTED_BENCHMARK_SOURCES)}；官方指数点位未实现（接口预留）"
        )
    if source == BENCHMARK_UNIVERSE_MKTCAP and not mktcap_available:
        raise ValueError("benchmark=universe_mktcap_weight 需要配置 mktcap_file")


def build_benchmark_returns(
    source: str,
    universe_returns: pd.DataFrame,
    *,
    buyable: pd.DataFrame | None = None,
    mktcap: pd.DataFrame | None = None,
) -> pd.Series:
    """构造基准日收益（D-OA13-1/3）：mask 外与缺失成分不参与；不 ffill。

    「可买」语义随 next_day_tradable_mode：oracle 模式下 buyable 含次日
    可交易口径（universe_filter_clean.py L494-495），默认 ignored 仅当日
    （DESIGN Step 4 P3-1 披露；本函数不做口径改写，与掩码原样一致）。
    """
    eligible = (
        universe_returns.where(buyable) if buyable is not None else universe_returns
    )
    if source == BENCHMARK_UNIVERSE_EQUAL:
        # 复用既有函数（闭 G-OA13-2）：weights=None → 逐行均值
        return create_benchmark_from_universe(eligible)
    if source == BENCHMARK_UNIVERSE_MKTCAP:
        if mktcap is None:  # setup 已拦截；此处为防御性契约
            raise ValueError("市值加权基准需要 mktcap 面板")
        weights = mktcap.where(eligible.notna())
        denom = weights.sum(axis=1).replace(0.0, np.nan)
        normalized = weights.div(denom, axis=0)
        return (eligible * normalized).sum(axis=1, min_count=1)
    raise ValueError(f"未支持的 benchmark 源: {source!r}")


def compute_active_metrics(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    *,
    periods: int = ANNUALIZATION_DAYS,
) -> dict[str, float | int]:
    """逐期主动收益指标（D-OA13-4/5/6）。

    对齐 = 日期交集 + 双侧 dropna；``benchmark_excluded_periods`` 按组合侧期数计。
    有效期 <2 时只返回计数字段（不伪造指标）。
    """
    frame = pd.DataFrame(
        {"portfolio": portfolio_returns, "benchmark": benchmark_returns}
    ).dropna()
    n = int(len(frame))
    result: dict[str, float | int] = {
        "benchmark_periods": n,
        "benchmark_excluded_periods": int(len(portfolio_returns) - n),
    }
    if n < 2:
        return result
    active = frame["portfolio"] - frame["benchmark"]
    portfolio_total = float((1.0 + frame["portfolio"]).prod() - 1.0)
    benchmark_total = float((1.0 + frame["benchmark"]).prod() - 1.0)
    tracking_error = float(active.std(ddof=1) * np.sqrt(periods))
    active_annual = float(active.mean() * periods)
    result.update(
        {
            "benchmark_total_return": benchmark_total,
            "portfolio_aligned_total_return": portfolio_total,
            "excess_return_arithmetic": float(active.sum()),
            "excess_return_geometric": float(
                (1.0 + portfolio_total) / (1.0 + benchmark_total) - 1.0
            ),
            "active_return_annual": active_annual,
            "tracking_error": tracking_error,
            "information_ratio": (
                active_annual / tracking_error if tracking_error > IR_TE_EPSILON else 0.0
            ),
        }
    )
    return result
```

- **导入方向**：`benchmark → attribution`（attribution 仅 numpy/pandas/logging，无 core 回边）与 `benchmark → metrics`（仅 `ANNUALIZATION_DAYS`），无环、不违反 C1/C2。
- **几何超额分母**：日收益边界使 `benchmark_total > -1`；不额外加不可能的防御分支。

### 3.2 `core/validation.py`（C-OA13-2）

**改动 A**：L16-19 能力常量与 L25 文案：

```python
PIT_SUPPORTED = False
MULTIPLE_TESTING_SUPPORTED = False
BENCHMARK_SUPPORTED = True  # universe 代理基准已实现；官方指数点位未实现（core/benchmark.py）
WALK_FORWARD_AVAILABLE = True
...
_LIMITATION_NO_BENCHMARK = "基准仅支持股票池代理（等权/市值加权），不支持官方指数点位"
```

**改动 B**：`build_validation_declaration` 签名与 benchmark 子字典（L46-77）：

```python
def build_validation_declaration(
    *,
    risk_free_rate: float,
    universe_report: Mapping[str, Any],
    execution_timing: str,
    benchmark_configured: bool = False,
    benchmark_applied: bool = False,
) -> dict[str, Any]:
    """...
        benchmark_configured: 是否配置了基准（仅登记，不声称可比）。
        benchmark_applied: 本次是否产出可对齐的相对指标（per-run 可比性的唯一来源）。
    """
    ...
        "benchmark": {
            "configured": bool(benchmark_configured),
            # per-run：能力具备 **且** 本次真的算出可对齐的主动指标（D-OA13-7）
            "comparable": bool(BENCHMARK_SUPPORTED and benchmark_applied),
        },
```

**不变量**：`SCHEMA_VERSION` / `KNOWN_LIMITATIONS` 条数与顺序 / `_WATERMARK_REASON_TEXT` / `requires_research_watermark` / `build_research_watermark` 实现零改动；其余 9 个顶层键逐字不变。

### 3.3 `core/analytics.py`（C-OA13-3）

**改动 A**：imports（L22-24 区域；Step 6 P3-2 订正——L16-20 为 matplotlib/numpy/pandas/seaborn）：

```python
from core.benchmark import compute_active_metrics
from core.metrics import DEFAULT_RISK_FREE_RATE, compute_metrics
```

**改动 B**：`__init__` 增属性 + `set_data` 后新增方法：

```python
        self.snapshots: list[PortfolioSnapshot] = []
        self.trades_df: Optional[pd.DataFrame] = None
        self.benchmark_returns: Optional[pd.Series] = None
        self.risk_free_rate = float(risk_free_rate)

    def set_benchmark_returns(self, returns: pd.Series) -> None:
        """注入基准日收益（可选；未注入 = 现状路径）。"""
        self.benchmark_returns = returns
```

**改动 C**：`calculate_performance_metrics`（L126 返回前）：

```python
        # 交易指标
        trade_metrics = self._calculate_trade_metrics()

        # 基准与超额指标（O-A13-1）：仅注入基准时计算；同日快照保留最后一条
        active_metrics: dict[str, float | int] = {}
        if self.benchmark_returns is not None:
            nav = pd.Series(total_values, index=pd.DatetimeIndex(dates))
            nav = nav[~nav.index.duplicated(keep="last")]
            portfolio_returns = nav.pct_change().dropna()
            active_metrics = compute_active_metrics(portfolio_returns, self.benchmark_returns)

        return {
            ...
            # 交易指标
            **trade_metrics,
            # 基准与超额指标（仅注入时出现）
            **active_metrics,
            # 基础信息
            ...
        }
```

**改动 D**：`_generate_text_report`（L421-427 之间，风险调整收益之后 / 交易指标之前）：

```python
            # 基准与超额指标（O-A13-1）：仅当相对指标可用时出现
            if metrics.get("benchmark_periods", 0) >= 2:
                f.write("基准与超额指标\n")
                f.write("-" * 20 + "\n")
                f.write(f"基准累计收益率: {metrics.get('benchmark_total_return', 0):.2%}\n")
                f.write(
                    "组合同期累计收益率: "
                    f"{metrics.get('portfolio_aligned_total_return', 0):.2%}\n"
                )
                f.write(
                    f"超额收益（算术）: {metrics.get('excess_return_arithmetic', 0):.2%}\n"
                )
                f.write(
                    f"超额收益（几何）: {metrics.get('excess_return_geometric', 0):.2%}\n"
                )
                f.write(f"年化主动收益: {metrics.get('active_return_annual', 0):.2%}\n")
                f.write(f"跟踪误差（年化）: {metrics.get('tracking_error', 0):.2%}\n")
                f.write(f"信息比率: {metrics.get('information_ratio', 0):.3f}\n")
                f.write(
                    f"对齐期数: {metrics.get('benchmark_periods', 0)}"
                    f"（剔除 {metrics.get('benchmark_excluded_periods', 0)} 期）\n\n"
                )
```

**改动 E**：`_generate_csv_report`（L477 空行之后 / L479 交易指标之前）：

```python
        # 基准与超额指标（O-A13-1）：仅当相对指标可用时出现
        if metrics.get("benchmark_periods", 0) >= 2:
            csv_data.append(["基准与超额指标", "", ""])
            csv_data.append(
                ["基准累计收益率", f"{metrics.get('benchmark_total_return', 0):.2%}", ""]
            )
            csv_data.append(
                [
                    "组合同期累计收益率",
                    f"{metrics.get('portfolio_aligned_total_return', 0):.2%}",
                    "",
                ]
            )
            csv_data.append(
                ["超额收益（算术）", f"{metrics.get('excess_return_arithmetic', 0):.2%}", ""]
            )
            csv_data.append(
                ["超额收益（几何）", f"{metrics.get('excess_return_geometric', 0):.2%}", ""]
            )
            csv_data.append(
                ["年化主动收益", f"{metrics.get('active_return_annual', 0):.2%}", ""]
            )
            csv_data.append(
                ["跟踪误差（年化）", f"{metrics.get('tracking_error', 0):.2%}", ""]
            )
            csv_data.append(
                ["信息比率", f"{metrics.get('information_ratio', 0):.3f}", ""]
            )
            csv_data.append(
                ["对齐期数", metrics.get("benchmark_periods", 0), ""]
            )
            csv_data.append(
                ["剔除期数", metrics.get("benchmark_excluded_periods", 0), ""]
            )
            csv_data.append(["", "", ""])
```

**改动 F**：便捷函数（L492-512）：

```python
def generate_report(
    snapshots: list[PortfolioSnapshot],
    trades_df: pd.DataFrame,
    output_dir: Path,
    *,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    benchmark_returns: Optional[pd.Series] = None,
) -> dict[str, Any]:
    """...
        benchmark_returns: 基准日收益序列（可选；None = 不输出相对指标）。
    """
    analyzer = PerformanceAnalyzer(risk_free_rate)
    analyzer.set_data(snapshots, trades_df)
    if benchmark_returns is not None:
        analyzer.set_benchmark_returns(benchmark_returns)
    return analyzer.generate_report(output_dir)
```

**不变量**：`PerformanceAnalyzer.generate_report(self, output_dir)` 签名不变；`report_data` 仍 4 键；txt/csv 编码（utf-8 / utf-8-sig）与既有行逐字不变；水印路径零改动。

### 3.4 `core/engine_v2.py`（C-OA13-4）

**改动 A**：import（L19 之后）：

```python
from core.benchmark import (
    BENCHMARK_METHOD,
    BENCHMARK_UNIVERSE_MKTCAP,
    build_benchmark_returns,
    validate_benchmark_source,
)
```

**改动 B**：`setup()` 第 1 步 DataManager 之后（L320 之后）：

```python
        # 基准源校验（O-A13-1）：未支持 token / 缺 mktcap 在 setup 期显式拒绝
        benchmark_source = self.cfg.benchmark
        if benchmark_source is not None:
            dm_benchmark = self.dm
            assert dm_benchmark is not None
            mktcap_available = (
                dm_benchmark.mktcap is not None
                if benchmark_source == BENCHMARK_UNIVERSE_MKTCAP
                else False
            )
            validate_benchmark_source(
                benchmark_source, mktcap_available=mktcap_available
            )
```

**改动 C**：新增私有方法（`_generate_results` 之前，L2310 附近）：

> **实现收敛（DESIGN §3.4 细化）**：把基准序列构造抽为私有方法 `_resolve_benchmark_returns()`，语义与 DESIGN 内联块逐行一致；新增原因 = T-9 可直接单测「缺 buyable → RuntimeError」分支 + 回退点收敛为单一方法。**不构成设计偏差**。

```python
    def _resolve_benchmark_returns(self) -> Optional[pd.Series]:
        """构造基准日收益（O-A13-1）；未配置基准返回 None。"""
        benchmark_source = self.cfg.benchmark
        if benchmark_source is None:
            return None
        dm = self.dm
        if dm is None:
            raise RuntimeError("benchmark 计算需要 DataManager；请先调用 setup()")
        buyable = getattr(self.universe, "buyable", None)
        if buyable is None:
            raise RuntimeError("benchmark 需要 universe.buyable 掩码；注入的 universe 未提供")
        return build_benchmark_returns(
            benchmark_source,
            dm.returns,
            buyable=buyable,
            mktcap=dm.mktcap if benchmark_source == BENCHMARK_UNIVERSE_MKTCAP else None,
        )
```

**改动 D**：`_generate_results`（L2326 之前 + 报告后）：

```python
        benchmark_returns = self._resolve_benchmark_returns()

        report_data = generate_report(
            snapshots,
            trades_df,
            output_dir,
            risk_free_rate=self.cfg.risk_free_rate,
            benchmark_returns=benchmark_returns,
        )

        benchmark_metrics = report_data["metrics"]
        benchmark_periods = int(benchmark_metrics.get("benchmark_periods", 0))
        benchmark_applied = benchmark_periods >= 2
        benchmark_info = None
        if self.cfg.benchmark is not None:
            benchmark_info = {
                "configured": True,
                "source": self.cfg.benchmark,
                "applied": benchmark_applied,
                "status": "applied" if benchmark_applied else "insufficient_overlap",
                "periods": benchmark_periods,
                "excluded_periods": int(
                    benchmark_metrics.get("benchmark_excluded_periods", 0)
                ),
                "method": dict(BENCHMARK_METHOD),
            }
```

`additional_info` 字面量之后（L2355 之后）：

```python
        if benchmark_info is not None:
            additional_info["benchmark"] = benchmark_info
```

声明调用（L2378-2383）增一行：

```python
            benchmark_configured=self.cfg.benchmark is not None,
            benchmark_applied=benchmark_applied,
```

**不变量**：`results` 组装与 manifest 段零改动；`benchmark=None` 时 `_resolve_benchmark_returns` 立即返回 None，不触 `mktcap` / `buyable`，`additional_info` 无 `benchmark` 键。

### 3.5 `core/config.py`（C-OA13-5）

```python
    # 基准源 token（O-A13-1）：None / universe_equal_weight / universe_mktcap_weight
    benchmark: str | None = None
```

### 3.6 既有测试更新（C-OA13-7 / C-OA13-8）

**C-OA13-7**：`tests/test_a13_research_watermark.py`

T-A13-01（L94-98；Step 6 P3-2 订正）改为：

```python
    assert watermark["reasons"] == ["multiple_testing_unsupported"]
    assert len(watermark["reasons_text"]) == 1
```

T-A13-10（L202-206）参数列表改为：

```python
    assert list(inspect.signature(generate_report).parameters) == [
        "snapshots",
        "trades_df",
        "output_dir",
        "risk_free_rate",
        "benchmark_returns",
    ]
```

**C-OA13-8**：`tests/test_validation_declaration.py`

```python
def test_rf_and_benchmark_passed_through(tmp_path):
    """rf 与 benchmark 配置透传：rf=0.05 生效，universe 代理基准 per-run 可比。"""
    declaration = _run(
        tmp_path, risk_free_rate=0.05, benchmark="universe_equal_weight"
    )["additional_info"]["validation_declaration"]

    assert declaration["risk_free_rate"] == 0.05
    assert declaration["benchmark"] == {"configured": True, "comparable": True}
    assert declaration["execution_timing"] == "next_open"
```

`test_capability_flags_are_false`（L75-76）docstring 改为：

```python
    """PIT 与多重检验未实现；基准能力见 benchmark 声明。"""
```

> 仅改 docstring，断言零改动（DESIGN §5.2 第 4 行）。

### 3.7 文档更新（C-OA13-9 / C-OA13-10）

**`docs/CODE_WIKI.md`**（§可视化输出表 L761-765 区域）：

```markdown
| 基准与超额指标 | `core.benchmark.compute_active_metrics()`（O-A13-1） | txt/csv「基准与超额指标」节（仅配置基准且对齐 ≥2 期时出现） |
```

并在水印注记后补一段：

```markdown
> **基准与超额指标（O-A13-1）**：`BacktestConfig.benchmark` 取 `universe_equal_weight` /
> `universe_mktcap_weight` 时，报告追加基准与同期组合收益、算术/几何超额、年化主动收益、
> 跟踪误差、信息比率与对齐期数；`validation_declaration.benchmark.comparable` 为 per-run
> （能力具备且本次真正产出相对指标）。官方指数点位未实现，其他 token 在 `setup()` 期 `ValueError`。
```

**`docs/CODE_WIKI.md`**（便捷函数 L769-773）签名改为：

```python
def generate_report(snapshots: list[PortfolioSnapshot], trades_df: pd.DataFrame,
                    output_dir: Path, *,
                    risk_free_rate: float = 0.03,
                    benchmark_returns: pd.Series | None = None) -> dict[str, Any]:
    """一站式生成完整回测报告（可选基准序列 → 相对指标）"""
```

**`CHANGELOG.md`**（`[Unreleased] → ### Changed` 首条，Step 9 以实测读数回填）：

```markdown
- **O-A13-1 基准数据链路（universe 代理基准 + 相对指标，行为变更 opt-in）**:
  `BacktestConfig.benchmark` 从占位字段升级为基准源 token（`universe_equal_weight` /
  `universe_mktcap_weight`）；其他非 None 值在 `setup()` 期抛 `ValueError`（官方指数点位未实现）。
  新增 `core/benchmark.py`：等权复用 `create_benchmark_from_universe`（mask 感知）、按日市值加权
  （缺失收益权重重归一）、`compute_active_metrics`（交集 + 双侧 NaN 剔除 + 不 ffill；算术/几何超额；
  TE=`std(active,ddof=1)*sqrt(252)`；IR=`mean(active)*252/TE`）。`BENCHMARK_SUPPORTED=True` →
  水印 reasons 减为 `multiple_testing_unsupported`；`KNOWN_LIMITATIONS` 保持 5 条、基准文案改写；
  `comparable` 改为 per-run；声明 10 键 / `METRICS_METHOD` 6 键 / `report_data` 4 键不变。
  `generate_report` 增可选 `benchmark_returns`；txt/CSV 增「基准与超额指标」节；引擎
  `additional_info["benchmark"]`。新增 12 例（S1 collection error → S2 5 passed/7 failed →
  S3 12 passed）。门禁：collect **1930 → 1942** / 全量 **1941 passed + 1 skipped** /
  mypy **171 files 0** / black **369** / lint-imports **3 kept** / `uv lock --check` exit 0。
  详见 [CHECKLIST](docs/CHECKLIST_o_a13_1_benchmark_link.md)
```

> **Step 10 实测回填**：CHANGELOG 实际条目在此模板上补入「退化 TE `<=1e-12` → IR 0.0」「Step 10 追加 T-OA13-13 → 13 例」与门禁实测 **collect 1930 → 1943 / 全量 1942 passed + 1 skipped / coverage 90.37%→见 CHECKLIST §6**；模板中的预注册值保留为 Step 5-6 时点记录。

**`docs/PROGRESS.md`**（C-OA13-10）：Step 10 把 §1.4 L210 O-A13-1 行状态改为 done，
并在 §3 新增台账段（含十步读数 / 门禁 / 观察项 O-OA13-1..4 / 范围收窄声明）。

---

## 4. 接口与回退点

| 接口 | 签名 | 回退点 |
|---|---|---|
| `core.benchmark.validate_benchmark_source` | `(source: str \| None, *, mktcap_available: bool) -> None` | 删函数 + engine setup 1 处调用（回归「配置仅登记」旧语义） |
| `core.benchmark.build_benchmark_returns` | `(source: str, universe_returns: pd.DataFrame, *, buyable: pd.DataFrame \| None = None, mktcap: pd.DataFrame \| None = None) -> pd.Series` | 删函数 + `_resolve_benchmark_returns` 1 处调用；等权复用函数仍可独立使用 |
| `core.benchmark.compute_active_metrics` | `(portfolio_returns: pd.Series, benchmark_returns: pd.Series, *, periods: int = 252) -> dict[str, float \| int]` | 删函数 + analytics 1 处调用（回到无相对指标形态） |
| `core.benchmark.BENCHMARK_METHOD` | `dict[str, object]`（9 键） | 删常量 + `additional_info["benchmark"]["method"]` 1 行 |
| `BacktestEngineV2._resolve_benchmark_returns` | `(self) -> Optional[pd.Series]` | 删除方法 + `_generate_results` 1 行赋值；`generate_report` 传 None |
| `build_validation_declaration` | `(*, risk_free_rate, universe_report, execution_timing, benchmark_configured=False, benchmark_applied=False) -> dict[str, Any]` | 删 `benchmark_applied` 参数，`comparable` 回到常量 `BENCHMARK_SUPPORTED`（不可取：会回到恒真/恒假） |
| `PerformanceAnalyzer.set_benchmark_returns` | `(self, returns: pd.Series) -> None` | 删方法与属性 + `calculate_performance_metrics` active 块（回到无相对指标） |
| `PerformanceAnalyzer.calculate_performance_metrics` | `(self) -> dict[str, Any]`（**签名不变**，键集条件增） | 删 active 块 + 返回字典 `**active_metrics` 1 行 |
| `core.analytics.generate_report` | `(snapshots, trades_df, output_dir, *, risk_free_rate=..., benchmark_returns: Optional[pd.Series] = None) -> dict[str, Any]` | 删关键字 + analyzer 2 行；T-A13-10 签名锁回到 4 项 |
| `_generate_text_report` / `_generate_csv_report` | 签名不变（读 metrics 键） | 删两个 `if metrics.get("benchmark_periods", 0) >= 2` 块 |
| `BacktestConfig.benchmark` | `str \| None`（语义升级 token；类型/默认值不变） | 语义回退 = 删除 setup 校验与 `_resolve_benchmark_returns`（旧名「暂留接口」） |

---

## 5. 测试文件源码（C-OA13-6，12 例 + Step 10 追加 T-OA13-13 = 13 例）

`tests/test_o_a13_1_benchmark_link.py`：

> **编号映射（Step 8 S8-2 补链；DoR 依据 = DESIGN §5.1）**：T-OA13-1 → `test_oa13_01`，T-OA13-2 → `test_oa13_02`，T-OA13-3 → `test_oa13_03`，T-OA13-4 → `test_oa13_04`，T-OA13-5 → `test_oa13_05`，T-OA13-6 → `test_oa13_06`，T-OA13-7 → `test_oa13_07`，T-OA13-8 → `test_oa13_08`，T-OA13-9 → `test_oa13_09`，T-OA13-10 → `test_oa13_10`，T-OA13-11 → `test_oa13_11`，T-OA13-12 → `test_oa13_12`；**Step 10 追加** T-OA13-13 → `test_oa13_13`（退化 TE → IR 0.0，落回 P2-2）。

```python
"""O-A13-1：基准数据链路（universe 代理基准 + 相对指标）。

覆盖：
1. 基准构造（等权 / 市值加权 / mask / NaN 重归一）；
2. 主动指标（对齐、算术+几何超额、TE/IR、同日重复快照去重）；
3. 能力真值化与 per-run comparable、报告双路径、契约锁保持。
"""

from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pytest

from _synth_fixture import write_factor, write_price_fixture
from core.analytics import PerformanceAnalyzer, generate_report
from core.attribution import create_benchmark_from_universe
from core.benchmark import (
    BENCHMARK_METHOD,
    BENCHMARK_UNIVERSE_EQUAL,
    BENCHMARK_UNIVERSE_MKTCAP,
    IR_TE_EPSILON,
    build_benchmark_returns,
    compute_active_metrics,
    validate_benchmark_source,
)
from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.engine_v2 import BacktestEngineV2
from core.metrics import ANNUALIZATION_DAYS, METRICS_METHOD
from core.tracker import PortfolioSnapshot
from core.validation import build_validation_declaration

DATES = pd.bdate_range("2024-01-02", periods=8)
CODES = [f"00000{i}" for i in range(1, 5)]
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


def _make_config(tmp_path, *, benchmark=None) -> BacktestConfig:
    return BacktestConfig(
        data_dir=tmp_path,
        output_dir=tmp_path / "out",
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(
            method="equal_weight", target_count=2, max_weight=1.0
        ),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
        benchmark=benchmark,
    )


def _write_fixture(tmp_path) -> None:
    rng = np.random.default_rng(20261110)
    prices = 10.0 * np.cumprod(
        1.0 + rng.normal(0.0, 0.01, (len(DATES), len(CODES))), axis=0
    )
    write_price_fixture(tmp_path, DATES, CODES, prices)
    write_factor(tmp_path, "factor_value", prices.tolist(), DATES, CODES)


def _build_engine(tmp_path, *, benchmark=None) -> BacktestEngineV2:
    _write_fixture(tmp_path)
    engine = BacktestEngineV2(_make_config(tmp_path, benchmark=benchmark))
    engine.setup()
    return engine


def _run_engine(tmp_path, *, benchmark=None):
    return _build_engine(tmp_path, benchmark=benchmark).run()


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


def test_oa13_01_equal_weight_benchmark_with_mask():
    dates = pd.bdate_range("2024-01-02", periods=3)
    returns = pd.DataFrame(
        {
            "A": [0.01, -0.02, 0.03],
            "B": [0.03, 0.02, 0.01],
            "C": [0.05, 0.04, 0.02],
        },
        index=dates,
    )
    buyable = pd.DataFrame(True, index=dates, columns=["A", "B", "C"])
    buyable.loc[dates[0], "C"] = False
    returns_before = returns.copy(deep=True)

    benchmark = build_benchmark_returns(
        BENCHMARK_UNIVERSE_EQUAL, returns, buyable=buyable
    )

    expected = pd.Series([0.02, 0.04 / 3.0, 0.02], index=dates)
    np.testing.assert_allclose(benchmark.to_numpy(), expected.to_numpy())
    reused = create_benchmark_from_universe(returns.where(buyable))
    np.testing.assert_allclose(benchmark.to_numpy(), reused.to_numpy())
    pd.testing.assert_frame_equal(returns, returns_before)


def test_oa13_02_mktcap_weight_renormalizes_on_missing_return():
    dates = pd.bdate_range("2024-01-02", periods=3)
    returns = pd.DataFrame(
        {
            "A": [0.01, -0.02, 0.03],
            "B": [0.03, 0.10, 0.01],
            "C": [0.05, 0.04, 0.02],
        },
        index=dates,
    )
    returns.loc[dates[1], "B"] = np.nan
    mktcap = pd.DataFrame({"A": 100.0, "B": 300.0, "C": 200.0}, index=dates)
    returns_before = returns.copy(deep=True)
    mktcap_before = mktcap.copy(deep=True)

    benchmark = build_benchmark_returns(
        BENCHMARK_UNIVERSE_MKTCAP, returns, mktcap=mktcap
    )

    expected = pd.Series([20.0 / 600.0, 6.0 / 300.0, 10.0 / 600.0], index=dates)
    np.testing.assert_allclose(benchmark.to_numpy(), expected.to_numpy())
    pd.testing.assert_frame_equal(returns, returns_before)
    pd.testing.assert_frame_equal(mktcap, mktcap_before)


def test_oa13_03_validate_benchmark_source():
    validate_benchmark_source(None, mktcap_available=False)
    validate_benchmark_source(BENCHMARK_UNIVERSE_EQUAL, mktcap_available=False)
    validate_benchmark_source(BENCHMARK_UNIVERSE_MKTCAP, mktcap_available=True)

    with pytest.raises(ValueError, match="官方指数"):
        validate_benchmark_source("000300.SH", mktcap_available=False)
    with pytest.raises(ValueError, match="mktcap_file"):
        validate_benchmark_source(BENCHMARK_UNIVERSE_MKTCAP, mktcap_available=False)


def test_oa13_04_active_metrics_hand_computed():
    dates = pd.bdate_range("2024-01-02", periods=5)
    portfolio = pd.Series([0.01, 0.02, -0.01, 0.03, 0.00], index=dates)
    benchmark = pd.Series([0.00, 0.01, 0.00, 0.02, 0.01], index=dates)

    result = compute_active_metrics(portfolio, benchmark)
    active = portfolio - benchmark

    assert result["benchmark_periods"] == 5
    assert result["benchmark_excluded_periods"] == 0
    expected_te = float(active.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    assert result["tracking_error"] == pytest.approx(expected_te)
    expected_annual = float(active.mean() * ANNUALIZATION_DAYS)
    assert result["information_ratio"] == pytest.approx(expected_annual / expected_te)
    assert result["excess_return_arithmetic"] == pytest.approx(float(active.sum()))

    benchmark_total = float((1.0 + benchmark).prod() - 1.0)
    portfolio_total = float((1.0 + portfolio).prod() - 1.0)
    assert result["benchmark_total_return"] == pytest.approx(benchmark_total)
    assert result["portfolio_aligned_total_return"] == pytest.approx(portfolio_total)
    assert result["excess_return_geometric"] == pytest.approx(
        (1.0 + portfolio_total) / (1.0 + benchmark_total) - 1.0
    )
    assert result == compute_active_metrics(portfolio, benchmark)

    short_dates = pd.bdate_range("2024-01-02", periods=2)
    insufficient = compute_active_metrics(
        pd.Series([0.01, 0.02], index=short_dates),
        pd.Series([np.nan, 0.01], index=short_dates),
    )
    assert insufficient == {
        "benchmark_periods": 1,
        "benchmark_excluded_periods": 1,
    }


def test_oa13_05_engine_applies_universe_benchmark(tmp_path):
    results = _run_engine(tmp_path, benchmark=BENCHMARK_UNIVERSE_EQUAL)
    additional = results["additional_info"]

    benchmark = additional["benchmark"]
    assert benchmark["configured"] is True
    assert benchmark["source"] == BENCHMARK_UNIVERSE_EQUAL
    assert benchmark["applied"] is True
    assert benchmark["status"] == "applied"
    assert benchmark["periods"] >= 2
    assert benchmark["excluded_periods"] >= 0
    assert benchmark["method"] == BENCHMARK_METHOD

    declaration = additional["validation_declaration"]["benchmark"]
    assert declaration == {"configured": True, "comparable": True}

    metrics = results["performance_metrics"]
    assert metrics["benchmark_periods"] >= 2
    assert "tracking_error" in metrics
    assert "information_ratio" in metrics


def test_oa13_06_engine_without_benchmark_keeps_current_shape(tmp_path):
    results = _run_engine(tmp_path)
    additional = results["additional_info"]

    assert "benchmark" not in additional
    assert additional["validation_declaration"]["benchmark"] == {
        "configured": False,
        "comparable": False,
    }
    metrics = results["performance_metrics"]
    assert "benchmark_total_return" not in metrics
    assert additional["research_watermark"]["reasons"] == [
        "multiple_testing_unsupported"
    ]


def test_oa13_07_report_sections_only_with_benchmark(tmp_path):
    snapshots = _snapshots()
    benchmark = pd.Series(
        0.001, index=pd.DatetimeIndex([snapshot.date for snapshot in snapshots])
    )

    with_dir = tmp_path / "with_benchmark"
    with_dir.mkdir()
    report_data = generate_report(
        snapshots, _empty_trades(), with_dir, benchmark_returns=benchmark
    )
    text = (with_dir / "performance_report.txt").read_text(encoding="utf-8")
    csv_text = (with_dir / "performance_metrics.csv").read_text(encoding="utf-8-sig")
    assert "基准与超额指标" in text
    assert "跟踪误差（年化）" in text
    assert "信息比率" in text
    assert "基准与超额指标" in csv_text
    assert "跟踪误差（年化）" in csv_text
    assert report_data["metrics"]["benchmark_periods"] == len(snapshots) - 1

    without_dir = tmp_path / "without_benchmark"
    without_dir.mkdir()
    generate_report(snapshots, _empty_trades(), without_dir)
    plain = (without_dir / "performance_report.txt").read_text(encoding="utf-8")
    assert "基准与超额指标" not in plain


def test_oa13_08_contract_locks_preserved(tmp_path):
    report_data = generate_report(_snapshots(), _empty_trades(), tmp_path)
    assert set(report_data) == {
        "metrics",
        "charts",
        "reports",
        "research_watermark",
    }
    assert set(METRICS_METHOD) == {
        "annualization_days",
        "risk_free_rate",
        "annual_return",
        "annual_volatility",
        "sharpe_ratio",
        "max_drawdown",
    }
    declaration = build_validation_declaration(
        risk_free_rate=0.03,
        universe_report={},
        execution_timing="next_open",
    )
    assert len(declaration) == 10
    assert len(declaration["known_limitations"]) == 5
    assert declaration["benchmark"] == {"configured": False, "comparable": False}

    parameters = list(inspect.signature(generate_report).parameters)
    assert parameters == [
        "snapshots",
        "trades_df",
        "output_dir",
        "risk_free_rate",
        "benchmark_returns",
    ]
    analyzer_parameters = list(
        inspect.signature(PerformanceAnalyzer.generate_report).parameters
    )
    assert analyzer_parameters == ["self", "output_dir"]


def test_oa13_09_insufficient_overlap_analytics_and_engine(tmp_path):
    dates = pd.bdate_range("2024-01-02", periods=5)
    snapshots = _snapshots(n=5)
    one_point = pd.Series([np.nan, 0.01, np.nan, np.nan, np.nan], index=dates)
    report_data = generate_report(
        snapshots, _empty_trades(), tmp_path, benchmark_returns=one_point
    )
    assert report_data["metrics"]["benchmark_periods"] == 1
    assert "benchmark_total_return" not in report_data["metrics"]

    engine_dir = tmp_path / "engine"
    engine_dir.mkdir()
    engine = _build_engine(engine_dir, benchmark=BENCHMARK_UNIVERSE_EQUAL)
    # 前 2 日可买：dm.returns 首行全 NaN（core/data.py L497）→ 有效基准点恰 1 个
    # （dates[1]）；若只设 1 日可买且落在 dates[0]，有效点为 0（Step 6 P3-4 披露）
    mask = pd.DataFrame(False, index=DATES, columns=CODES)
    mask.iloc[:2] = True
    engine.universe._buyable_mask = mask
    results = engine.run()
    benchmark = results["additional_info"]["benchmark"]
    assert benchmark["status"] == "insufficient_overlap"
    assert benchmark["applied"] is False
    assert benchmark["periods"] == 1
    assert results["additional_info"]["validation_declaration"]["benchmark"] == {
        "configured": True,
        "comparable": False,
    }

    engine.universe = object()
    with pytest.raises(RuntimeError, match="buyable"):
        engine._resolve_benchmark_returns()


def test_oa13_10_formula_parity_with_os1_os2():
    """OS-1/OS-2 函数体口径：逐期差 → mean / std(ddof=1)。非运行时库调用。"""
    dates = pd.bdate_range("2024-01-02", periods=6)
    portfolio = pd.Series([0.01, -0.02, 0.03, 0.00, 0.02, -0.01], index=dates)
    benchmark = pd.Series([0.00, -0.01, 0.02, 0.01, 0.00, -0.02], index=dates)

    result = compute_active_metrics(portfolio, benchmark)
    active = portfolio - benchmark
    expected_te = float(active.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    assert result["tracking_error"] == pytest.approx(expected_te)
    assert result["information_ratio"] == pytest.approx(
        float(active.mean() * ANNUALIZATION_DAYS) / expected_te
    )


def test_oa13_11_setup_rejects_unsupported_benchmark(tmp_path):
    with pytest.raises(ValueError, match="官方指数"):
        _build_engine(tmp_path / "index", benchmark="000300.SH")

    with pytest.raises(ValueError, match="mktcap_file"):
        _build_engine(tmp_path / "mktcap", benchmark=BENCHMARK_UNIVERSE_MKTCAP)


def test_oa13_12_duplicate_snapshot_dates_deduplicated(tmp_path):
    dates = pd.bdate_range("2024-01-02", periods=8)
    values = [1_000_000.0]
    for _ in range(1, 8):
        values.append(values[-1] * 1.001)
    snapshots = [
        PortfolioSnapshot(
            date=date,
            cash=value,
            total_value=value,
            positions={},
            daily_return=(0.0 if i == 0 else value / values[i - 1] - 1),
            cumulative_return=value / values[0] - 1,
        )
        for i, (date, value) in enumerate(zip(dates, values))
    ]
    settled = values[-1] * 0.999
    snapshots.append(
        PortfolioSnapshot(
            date=dates[-1],
            cash=settled,
            total_value=settled,
            positions={},
            daily_return=settled / values[-1] - 1,
            cumulative_return=settled / values[0] - 1,
        )
    )
    benchmark = pd.Series(0.0005, index=dates)
    report_data = generate_report(
        snapshots, _empty_trades(), tmp_path, benchmark_returns=benchmark
    )
    metrics = report_data["metrics"]
    assert metrics["trading_days"] == 9
    assert metrics["benchmark_periods"] == 7
    assert metrics["benchmark_excluded_periods"] == 0
    assert metrics["benchmark_periods"] + metrics["benchmark_excluded_periods"] == 7


def test_oa13_13_degenerate_tracking_error_returns_zero_ir():
    """退化 TE（精确 0 与浮点近零）→ IR 0.0，不产出天文数字（Step 10 P2-2）。"""
    dates = pd.bdate_range("2024-01-02", periods=6)
    benchmark = pd.Series([0.01, -0.02, 0.03, 0.00, 0.02, -0.01], index=dates)

    identical = compute_active_metrics(benchmark, benchmark)
    assert identical["tracking_error"] == 0.0
    assert identical["information_ratio"] == 0.0

    # 恒定主动收益：数学上 TE=0，浮点残差约 1e-16 → 必须按退化处理
    constant_offset = benchmark + 0.1
    near_zero = compute_active_metrics(constant_offset, benchmark)
    assert near_zero["tracking_error"] <= IR_TE_EPSILON
    assert near_zero["information_ratio"] == 0.0
    assert near_zero["benchmark_periods"] == 6

    # 非退化 TE 不受影响：IR 仍为 mean(active)*252/TE
    portfolio = pd.Series([0.012, -0.018, 0.031, 0.004, 0.017, -0.013], index=dates)
    dispersed = compute_active_metrics(portfolio, benchmark)
    expected_active = portfolio - benchmark
    assert dispersed["tracking_error"] > IR_TE_EPSILON
    assert dispersed["information_ratio"] == pytest.approx(
        float(expected_active.mean() * ANNUALIZATION_DAYS) / dispersed["tracking_error"]
    )
```

**夹具**：合成快照 60 日（跨月）+ 空 trades；引擎用例复用 `_synth_fixture`（与 `test_validation_declaration.py` 同源）。**S2 实测口径**：T-1/2/3/4/10 绿；T-5/6/7/8/9/11/12 红。**S3b 后**：12 passed。
**T-9 降级预案（Step 9 如触发）**：若掩码覆盖影响日循环，改为实例级注入单点基准序列（`engine._resolve_benchmark_returns = lambda: one_valid`），等价验证 `insufficient_overlap` 分支；仍保留缺 `buyable` 的 `RuntimeError` 断言。

---

## 6. 低效操作排除表

| 低效操作 | 排除理由 |
|---|---|
| 把相对指标写进 `core/metrics.py` | 会把 pandas 依赖引入纯 numpy 指标模块，且触碰 `METRICS_METHOD` 6 键锁附近；新模块更内聚 |
| 在引擎日循环里逐日累计基准 | 基准是收盘收益序列，run 结束后一次向量化即可；日循环内计算引入无谓复杂度与性能风险 |
| 给 `report_data` 增 `benchmark` 键 | 破 4 键锁（A-13 T-07）；相对指标并入既有 `metrics` 容器 |
| 扩展 `validation_declaration.benchmark` 子字典 | 破 2 键精确断言；细节放 `additional_info["benchmark"]` |
| Adopt `empyrical` / `ffn` 作为生产依赖 | 两库未安装、仅需 3 个公式；引入第二真值源与维护面（DESIGN D-OA13-12） |
| 对基准缺失日做 ffill | 制造虚假收益（D-OA13-4 拒绝方案②） |
| 另写独立 `benchmark.csv` / 新图表 | 产物清单/manifest 面扩大；K-1/K-3 由 metrics + txt/csv 满足（图表归 O-OA13-1） |
| 为 4 个能力组合写 pytest 参数化 | A-13 已用单测内 4 元组循环；本批不重复扩张用例计数 |
| 用全量引擎跑「未支持指数 token」用例 | setup 校验位于 **setup 内、DataManager 之后、股票池/因子管道之前**（Step 6 P3-3 订正）；单测直接断言 `ValueError` 即可（T-11），全量跑纯浪费 |
| 为 `compute_active_metrics` 建 golden | golden 是数值基线面；相对指标由本批 12 例 + T-R3 承载 |

---

## 7. 回归矩阵（T-R1..T-R6）

| ID | 命令 | 目标 | 说明 |
|---|---|---|---|
| **T-R1** | `pytest tests/test_validation_declaration.py -q` | **4 passed** | 10 键 / schema / len==5 / METRICS_METHOD 6 键锁；L109 一例语义更新 |
| **T-R2** | `pytest tests/ -k golden -q` | **25 passed**，`tests/golden/` 零 diff | 默认配置无 benchmark → 指标键集/数值不变；`tests/test_p048_overlay_engine.py:97` 旧注释「18 条」已过期（实测 25，Step 6 P3-7） |
| **T-R3** | `pytest tests/test_a13_research_watermark.py -q` | **10 passed** | 水印 reasons 减项 + 签名锁更新后全绿 |
| **T-R4** | `pytest tests/test_attribution.py -q` | 全绿 | INV-OA13-10：`create_benchmark_from_universe` 签名/行为不变 |
| **T-R5** | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | 全绿 | 指标单源 + analytics 既有行为不回归 |
| **T-R6** | `pytest tests/test_config_v2.py tests/test_compatibility.py -q` | 全绿 | config_v2 旁路不接线；`from core.analytics import generate_report` 导入兼容 |

---

## 8. 门禁（G1-G8，Step 9 实测 / Step 10 独立重跑）

| ID | 门禁 | 命令 | 目标 | 基线 |
|---|---|---|---|---|
| **G1** | collect | `pytest --collect-only -q` | **1942**（1930 + 12） | 1930 |
| **G2** | 本批用例 | `pytest tests/test_o_a13_1_benchmark_link.py -q` | **12 passed** | — |
| **G3** | 全量 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q` | **1941 passed + 1 skipped**（预注册，以实测为准） | 1929+1 |
| **G4** | mypy | 仓内既有 CI 全串 | **171 files 0 errors**（170 + `core/benchmark.py`） | 170·0 |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **S3c 归一化后 369 unchanged**（367 + `core/benchmark.py` + 新测试文件；Step 6 P2-1：仓内 `pyproject.toml` L104-106 `line-length=100`，本文件源码块按 88 列排版，故须先格式化） | 367 |
| **G6** | lint-imports | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** | 3 kept |
| **G7** | lock | `uv lock --check` | **exit 0** | exit 0 |
| **G8** | 覆盖率 | `pytest tests/ … --cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **≥85%**（基线 90.36%，新增代码由 12 例覆盖） | 90.36% |

> G5 本地执行纪律沿用 A-16+A-17：锁版本 black 隔离运行，**禁用 `uv run`**（会 prune 本地 web extra）；G8 本地 `COVERAGE_FILE` 指仓外 + `-p no:cacheprovider`。
> **Step 10 修订（2026-12-15）**：审计 P2-2 修复追加 T-OA13-13 后，目标值改为 G1 **1943**（1930 + 13）/ G2 **13 passed** / G3 **1942 passed + 1 skipped**；上表保留 Step 5-6 预注册值作为时点记录，实测读数见 CHECKLIST §6。

---

## 9. 风险与回退（继承 DESIGN §7 + 实施面）

| ID | 风险 | 缓解 / 回退 |
|---|---|---|
| R-OA13-1 | `benchmark="000300.SH"` 从静默登记变为报错 | CHANGELOG + CODE_WIKI 迁移示例（改 `universe_equal_weight`）；回退 = 放宽为「声明不支持」（代价：静默面回归） |
| R-OA13-2 | 对齐剔除导致样本变小 | `periods` / `excluded_periods` 暴露 + 报告「对齐期数」；T-4/9/12 覆盖 |
| R-OA13-3 | 代理基准被误读为官方指数 | limitation 文案 + 报告节标题 + `source` 字段 |
| R-OA13-4 | `generate_report` 签名扩展影响外部调用 | 仅加法式关键字（默认 None）；T-A13-10 更新为显式新锁 |
| R-OA13-5 | 注入 universe 无 `buyable` 时崩溃 | 仅配置基准时 `RuntimeError`；T-9 三分支覆盖 |
| R-OA13-6 | TE=0 / 几何分母极端 | TE=0 → IR 0.0；日收益边界保证分母 >0，不加防御分支。**Step 10 P2-2 落回**：判据改为 `TE <= IR_TE_EPSILON(1e-12) → 0.0`，新增 T-OA13-13（精确 0 / 浮点近零 / 非退化三态）。**量纲披露（第二轮复验 P3）**：阈值为**年化 TE 绝对值**（等效日 std ≈ 6.3e-14）；真实极小波动会被归零、TE 略高于阈值时 IR 仍可放大；改相对容差与 O-OA13-5 一并另立批次 |
| R-OA13-7 | 性能：日×股矩阵逐行计算 | run 结束后一次向量化；不入日循环 |
| R-OA13-8 | golden 意外受影响 | 默认无 benchmark → 键集不变；T-R2 门禁 |
| R-OA13-9 | 绝对/相对指标年化窗口不同（9 点 vs 7 期） | 报告写「对齐期数」；T-12 锁死计数；不回改 `compute_metrics` |
| **R-OA13-10** | 私有方法 `_resolve_benchmark_returns` 新增类内表面 | 三行调用点 + 单测直调；回退 = 内联回 `_generate_results`（同时删 T-9 缺 buyable 分支） |
| **R-OA13-11** | T-9 掩码覆盖依赖 `_buyable_mask` 私有字段 | Step 9 若不稳定，按 §5 降级预案改实例级注入单点序列；断言目标（status/periods/comparable）不变 |

---

## 10. U/O 收口

| ID | 落点 |
|---|---|
| U-OA13-1..7 | 全部已裁决（DESIGN §2 D-OA13-1/4/5/6/7/8/13），本文件无新未决 |
| O-OA13-1 | 图表叠加基准曲线（展示层，非本批） |
| O-OA13-2 | 官方指数 pkl 数据接入与 token（需数据采购/格式定义） |
| O-OA13-3 | 自定义固定权重基准（需新配置字段与校验面） |
| O-OA13-4 | per-run「无基准」水印原因（若未来要求水印覆盖单次缺席） |

---

## 11. 外部复用与上游锚点（SPEC v1.8.0 §11 + v1.8.1 判据）

本批**存在外部算法对齐面**（相对指标与社区双实现口径对拍），故写完整五节。

### 11.1 外部方案扫描

| 候选 | 版本 / 标识 | 许可证 | 维护状态 | 成熟度证据 | 适配度 |
|---|---|---|---|---|---|
| **empyrical**（Quantopian） | PyPI 21 版；**0.1.10（2016-08-29）** sdist 逐字核验；末版 **0.5.5（2020-10-13）** | **未逐字取证**（不采纳，不构成合规面） | 约 6 年无发布（PyPI JSON） | `information_ratio(returns, factor_returns)` + `FACTOR_STAT_FUNCS` 源码命中 | 仅 3 个公式需要；引入 = 第二真值源 |
| **ffn**（pmorissette） | **0.3.6 / 1.4.1** sdist 均含目标函数 | **未逐字取证**（不采纳） | 两版本存在；活跃度未核验 | `calc_information_ratio(returns, benchmark_returns)` 源码命中；`calc_tracking_error` 两版本均不存在 | 同上；无 TE 函数 |
| **QuantStats** | latest 0.0.86（PyPI 读取 2026-12-15） | 未取证 | 未核验 | **函数级签名未取证**，仅存在性 | 不作候选依据（T4 线索级） |
| 仓内 `.venv-vbt` vectorbt | 1.2.0（P-015 既有） | 未取证 | 仓内既有 | `scripts/external_benchmark/run_vectorbt.py` | 仅对拍通道，不供货 |

> **单候选说明**：不适用——有 ≥2 个外部候选（empyrical / ffn）。

### 11.2 算法 / 源码级锚点

| 锚点 | 形态 | 输入输出 | 边界 / 复杂度 | 错误处理 | 测试向量 |
|---|---|---|---|---|---|
| OS-1 `empyrical@0.1.10:sdist/empyrical/stats.py#information_ratio` | `information_ratio(returns, factor_returns)` | 双列日收益 → 标量；内部 `_adjust_returns → np.std(active, ddof=1) → np.mean/…` | O(N) 向量化；需等长对齐 | 未取证（不采纳，不依赖其异常语义） | RESEARCH §4.3 逐字命中；年化口径未逐字取证 |
| OS-2 `ffn@0.3.6 / 1.4.1:sdist#calc_information_ratio` | `calc_information_ratio(returns, benchmark_returns)` | 双列日收益 → 标量；内部 `_diff_returns(returns, benchmark_returns)` | O(N)；std 的 `ddof` **未逐字取证**（RESEARCH §10.5 E5-②） | 未取证 | 两版本 sdist 函数名命中；`calc_tracking_error` 反向确证不存在 |

### 11.3 复用决策（Adopt → Adapter → Fork → Build）

| 分支 | 决策陈述行 | 理由 |
|---|---|---|
| Adopt | `决策: Adopt（拒绝）` | 两库均为纯计算封装；本批只需逐期差 / 均值 / 标准差；引入生产依赖制造第二真值源，且 empyrical 约 6 年无发布 |
| Adapter | `决策: Adapter` | 采纳**公式级对拍**：T-OA13-10 以 OS-1/OS-2 函数体公式复算；真实库运行时对拍归 `scripts/external_benchmark/` 后续环境（当前 `find_spec=None`） |
| Fork | `决策: Fork（不采用）` | 公式为公开定义（AC-1/AC-2），Fork 引入许可证与维护负担 |
| Build | `决策: Build` | 自建 `core/benchmark.py` 三函数；等权分支复用 `create_benchmark_from_universe`（闭 G-OA13-2）；与 `core/metrics.py` 单真值源先例一致。**代价（Step 6 P3-6）**：无运行时库对拍，仅公式级对拍；ffn 侧 std `ddof` 未逐字取证 |

### 11.4 集成与回退

- **版本 pin**：零新增依赖；`numpy` / `pandas` 沿用既有锁定版本（Step 6 版本核验表复核）。
- **API 映射**：`empyrical.information_ratio(returns, factor_returns)` / `ffn.calc_information_ratio(returns, benchmark_returns)` → 本仓 `compute_active_metrics(portfolio_returns, benchmark_returns)`（对齐后的双列 → 标量组）。
- **适配层边界**：不做运行时 import；只在测试内以公式复算，避免生产代码依赖外部库。
- **失败回退**：若未来 Adapter 运行时对拍发现 `ddof` / 年化口径差异 → 以本仓 `BENCHMARK_METHOD` 声明为准，差异登记为 O 级观察，不改已披露口径。
- **升级路径**：若未来 Adopt → 需新批 DESIGN（依赖 / 许可证 / 真值源评估），不在本批范围。
- **安全 / 许可证检查**：未引入第三方代码，无许可证面变动；候选许可证未取证不影响本批（不采纳）。

### 11.5 验证锚点

| 锚点 | 内容 |
|---|---|
| 上游测试 | **未复用**（不引入库）；仅以 RESEARCH §4.3 的 sdist 源码命中记录为语义锚点 |
| 公式 golden vector | T-OA13-10：`TE == std(active, ddof=1)*sqrt(252)`、`IR == mean(active)*252/TE`；T-OA13-4 手算 5 期序列 |
| 诚实边界 | **无运行时库对拍**；IMPL / CHECKLIST / CHANGELOG 禁止写「已与 empyrical/ffn 对拍通过」 |

---

## 12. Step 6 复审记录（独立 agent 只读 + 反方角色，2026-12-15）

- **判定**：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 7 P3；全部落回后放行 Step 7）。复审基座异构、与作者非同一会话、全程只读（仓内零写入）。
- **git 现场**：HEAD `d88646a`；porcelain 恰 3 个未跟踪文档；`git diff` / `--cached` 空（零源码改动）；复审前后各核一次，状态未变。✅
- **版本核验表**：

| 依赖 | pyproject 约束 | uv.lock 锁定 | 状态 |
|---|---|---|---|
| numpy | L28 `numpy>=1.23.0` | L1817-1818 **2.4.6** | ✅ 一致（.venv 实测 2.4.6） |
| pandas | L29 `pandas>=2.0.0` | L1964-1965 **3.0.3** | ✅ 一致（实测 3.0.3） |
| pytest | L55 `pytest>=7.4.0`（dev） | L2428-2429 **9.0.3** | ✅ 一致（实测 9.0.3） |
| black | L57 `black~=26.0`（dev） | L220-221 **26.5.1** | ✅ 锁定版可查；**.venv 实装 26.10.1（环境与 lock 不一致，非本批引入，G5 走 `uv tool run --from black==26.5.1`）** |
| 新增依赖 | — | — | ✅ **零新增**（§3.1 仅 import numpy / pandas / core.attribution / core.metrics；`core/benchmark.py` 落在既有 `core*` 包内，`[tool.setuptools.packages.find]` 无需改） |

- **签名可实现（E3）**：validation L16-19/L25/L46-86/L89-113、analytics L22-24 imports + L31-59 `__init__` + L61-152（`dates` / `total_values` / `trade_metrics` 在插入点可见）+ L377-436（txt 插入点在「风险调整收益」与「交易指标」之间）+ L437-489 + L492-512、engine L19/L314-331/L2310-2386/L2450-2480、config L506 —— 逐点核对可行；`benchmark → attribution → metrics` 无环（attribution 模块级 import 仅 stdlib/numpy/pandas），不违反 import-linter C1/C2/C3。✅
- **测试源码可实现（E2）**：提取两块源码 `ast.parse` **exit 0**；`def test_` 恰 **12** 且与 DESIGN §5.1 T-OA13-1..12 逐例对应；black（.venv 26.10.1）`--line-length 88` → unchanged、`--line-length 100`（仓内实际配置）→ **12 处 hunk 需重排**（P2-1）；夹具/API（`_synth_fixture` 签名、`PortfolioSnapshot` 字段、`BacktestConfig` / `OptimizerConfig` / `RebalanceConfig`、`METRICS_METHOD` 6 键、`build_validation_declaration` 调用形态）全部真实存在。✅（含 P2-1）
- **数值与语义独立复算（E2）**：34 项探针全 PASS —— T-1 `[0.02, 0.04/3, 0.02]`；T-2 `[20/600, 6/300, 10/600]`；T-4 TE `0.1738965` / IR `2.8982753` / 不足期 `{periods:1, excluded:1}`；T-10 对拍；T-9 `periods==1`（并反事实验证：单点若落在 `dates[0]` 则为 0）；T-12 `trading_days==9` / `periods==7` / 守恒；T-7 `periods==59`；T-8 契约锁。真实引擎夹具实测：9 快照 / 8 唯一日期 / 2024-01-11 重复 / 去重 7 期 / 基准有效点 7（T-5 成立）/ `buyable (8,4) bool` 轴 equals / `mktcap None` / returns 首行全 NaN。✅
- **mypy 视角**：仓内 170 files Success；提取的 `benchmark.py` Success；复刻片段唯一报错为尚未落码的 `benchmark_applied`（预期）；`dict[str, float | int]` / `benchmark_info = None` 后赋 dict / `int(get())` / `assert dm_benchmark is not None` / `getattr(self.universe, "buyable", None)` 全部通过。✅
- **下游键集安全**：`tests/_golden_cases.py::_metrics_block_v2` 为固定键子集；tests/ 全目录检索未发现会因新增相对指标键、`additional_info["benchmark"]` 新键、txt/CSV 新节而变红的既有断言；`pytest --collect-only -q -k golden` = **25 / 1930**；`black --check .` = **367 unchanged**（基线干净）。✅
- **反方裁决表**：

| # | 裁决点 | 裁决 | 理由（一句） |
|---|---|---|---|
| ① | S2「5 passed / 7 failed」 | **维持** | 仅落 `core/benchmark.py` 后模块级 import 全部可解析；T-1/2/3/4/10 为纯新模块用例（数值探针全绿），其余 7 例分别依赖引擎接线 / 水印常量 / `generate_report` 关键字 / 签名锁 / setup 校验，必红 |
| ② | T-9 引擎三分支 | **维持** | `_buyable_mask` 真实存在且 `buyable` 属性直返；覆盖后 `run()` 正常完成（9 快照 / 7 期 / 6 成交），基准有效点恰 1 个 → `periods==1` / status / comparable 可断言；`getattr(object(), "buyable", None) is None` → `RuntimeError` 成立，§5 降级预案无需触发 |
| ③ | T-11 setup 优先性 | **维持** | 实测现状两 token 下 `setup()` 均成功（无更早失败）、`dm` 已建且 `dm.mktcap is None`；插入点先于 step 2/3/4 抛 `ValueError` |
| ④ | 门禁计数自洽 | **修订（G5 读数）** | collect 1930 / mypy 170·0 / black 367 / golden 25 四项基线实测吻合，加法自洽；但 G5「369 unchanged」按仓内 100 列不成立 → 已改写为「S3c 归一化后 369 unchanged」 |
| ⑤ | §11 决策行与 DC6 | **维持** | 五节齐备、四条 `决策:` 形态合规、锚点含版本 + 函数名、许可证如实标注、候选 ≥2；仅缺显式代价 → P3-6 已补 |

- **归因扭曲 / 诚实性扫描（零发现）**：①「对拍」全文命中均限定为「公式级」，§11.5 明令禁写「已与 empyrical/ffn 对拍通过」；② 代理 vs 官方指数在 limitation 文案 / 报告节标题 / §3.7 三处一致写「官方指数点位未实现」；③ 未把 `BENCHMARK_SUPPORTED=True` 表述为官方指数能力；④ U-OA13-4 修订指回 D-OA13-7，未伪装一致；⑤ 未声称 P-046d 完成；⑥ 门禁读数均标「Step 9 实测 / Step 10 独立重跑」；⑦ §11.1/§11.2 版本与函数名与 RESEARCH §4.3 逐项吻合。
- **发现与落回（1 P2 + 7 P3 全收口）**：

| 编号 | 级别 | 发现 | 落回 |
|---|---|---|---|
| **P2-1** | P2 | 源码块按 88 列排版，而仓内 `pyproject.toml` L104-106 为 `line-length = 100`；实测 88 列 unchanged / 100 列 12 处 hunk 需重排 → G5「369 unchanged」逐字落码时不成立 | §2 新增 **S3c**（锁定版 black 归一化，纯格式化）；§8 G5 目标改写为「S3c 归一化后 369 unchanged」；§2 注记写明原因与实测差异 |
| **P3-1** | P3 | S1 预注册写 `ImportError: cannot import name ...`；模块不存在时实为 `ModuleNotFoundError: No module named 'core.benchmark'`（DESIGN §5 同源） | §2 S1 文案订正；DESIGN §5 预注册红态同步订正 |
| **P3-2** | P3 | 行号偏差：T-A13-01 断言块实为 L94-98；analytics 的 core 侧 import 实为 L22-24 | §3.3 / §3.6 行号订正（插入点本身不变） |
| **P3-3** | P3 | §6 排除表「setup 校验在引擎构建前」与实际插入点不符 | 改为「setup 内、DataManager 之后、股票池/因子管道之前」 |
| **P3-4** | P3 | T-9 掩码为前 2 日可买（`iloc[:2]`），依赖 `dm.returns` 首行全 NaN 才得 1 期；DESIGN 措辞为「仅 1 日可买」 | §5 T-9 源码加注释披露该依赖与反事实（单点落 `dates[0]` → 0 期） |
| **P3-5** | P3 | `core/config.py` 新注释行 108 字符 > 100（black 不重排注释，flake8 E501 风险） | §3.5 拆为注释行 + 字段行两行 |
| **P3-6** | P3 | §11.3 Build 行缺显式「代价」 | 已补「无运行时库对拍，仅公式级；ffn std `ddof` 未逐字取证」 |
| **P3-7** | P3 | T-R2「25 passed」正确，但 `tests/test_p048_overlay_engine.py:97` 旧注释写「18 条」易致误判 | §7 T-R2 备注登记该注释已过期 |

- **复审诚实边界（复审员自报）**：读 IMPL / DESIGN 全文、RESEARCH L129-130/L180/L220-221/L246、validation / analytics / metrics 全文、engine L1-45/L265-345/L2300-2485、attribution L1-40/L405-450、config L503-512、interfaces L27-185、data 关键段、universe_filter L110-180/L490-640、test_validation_declaration / test_a13 / test_golden_baseline 全文、_synth_fixture L38-140、_golden_cases L100-215、pyproject.toml 与 tests.yml 全文；探针（`%TEMP%\o_a13_1_step6_probe`）覆盖 ast / black / 34 项数值 / 真实引擎夹具 / mypy 2.4.1 / collect。**未覆盖**：未落码故未执行用例本体（S2/S3 红绿为静态依赖推导 + 数值复算）；未用锁定版 black 26.5.1（用 .venv 26.10.1）；S1 异常为推断；未解包 empyrical/ffn sdist；RESEARCH 未逐行；tests/ 其余文件仅关键词检索。**副作用**：仅写 `%TEMP%`；mypy / pytest 可能触及 git-ignored 的 `.mypy_cache` / 既有 `.pytest_cache`，复核后仓内状态与基线一致。
