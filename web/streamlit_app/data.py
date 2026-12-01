"""Streamlit 数据接入层（U-UI-1）：读取真实 run 产物，不造数据。

设计约定（对应 [APPENDIX_ui_upgrade_analysis]）：

- **只读**：本模块不写任何文件、不跑回测；视图层只消费已存在的 run 产物。
- **缺口不当 0**：产物缺失返回空表 + ``missing[]``，页面显式标注「未采集」。
- **单一数据源**：trace 部分直接复用 ``scripts/trace_report.analyze()``（P-061），
  避免视图层与报告脚本各算一套。
- **不依赖 Streamlit**：纯 pandas，便于在测试与脚本中直接调用。
"""

from __future__ import annotations

import importlib.util
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from core.metrics import compute_metrics

ROOT = Path(__file__).resolve().parents[2]

#: 判定「这是一个 run 目录」的最小标记集合（命中任一即可）
RUN_MARKERS = (
    "manifest.json",
    "portfolio_snapshots.csv",
    "trace_day.csv",
    "performance_metrics.csv",
)

#: trace 核心产物（缺失才算真缺；aux 由 :func:`_locate` 自行定位）
TRACE_CORE = ("trace_day.csv", "trace_order.csv", "trace_fill.csv", "alignment.json")

#: 默认扫描根（相对仓库根）
DEFAULT_ROOTS = ("outputs", "output", "demo_output")

#: 产物可能落在 run 根或这些子目录（引擎 out/ 与 trace audit/ 并存）
OUTPUT_SUBDIRS = ("out", "audit", "output", "outputs")

SNAPSHOT_COLUMNS = (
    "date",
    "cash",
    "total_value",
    "position_count",
    "daily_return",
    "cumulative_return",
)
TRADE_COLUMNS = (
    "date",
    "stock",
    "side",
    "quantity",
    "price",
    "amount",
    "cost",
    "net_amount",
)


# ---------------------------------------------------------------------------
# 模块加载：scripts/trace_report.py（按文件路径，规避第三方 scripts 包遮蔽）
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _trace_report() -> ModuleType:
    script = ROOT / "scripts" / "trace_report.py"
    spec = importlib.util.spec_from_file_location("ft_trace_report", script)
    if spec is None or spec.loader is None:  # pragma: no cover - 环境损坏
        raise ImportError(f"无法加载 {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# run 发现
# ---------------------------------------------------------------------------


def _is_run_dir(path: Path) -> bool:
    """判定目录是否为 run 根：自身含产物，或其 out/audit 子目录含产物。"""
    if any((path / marker).is_file() for marker in RUN_MARKERS):
        return True
    return any((path / sub / marker).is_file() for sub in OUTPUT_SUBDIRS for marker in RUN_MARKERS)


def _locate(run_dir: Path, name: str) -> Path | None:
    """在 run 根及已知子目录中定位单个产物。"""
    direct = run_dir / name
    if direct.is_file():
        return direct
    for sub in OUTPUT_SUBDIRS:
        candidate = run_dir / sub / name
        if candidate.is_file():
            return candidate
    return None


def find_runs(
    roots: Sequence[str | Path] | None = None,
    *,
    max_depth: int = 3,
) -> list[Path]:
    """在默认根（或给定根）下查找 run 目录，按修改时间倒序。

    嵌套去重：若某目录的父目录本身也是 run（如 ``run/out``），只保留父目录。
    """
    base = Path(roots[0]) if roots and len(roots) == 1 else None
    search_roots: Iterable[Path]
    if base is not None:
        search_roots = [base if base.is_absolute() else ROOT / base]
    else:
        names = roots if roots else DEFAULT_ROOTS
        search_roots = [ROOT / name for name in names]

    found: list[Path] = []
    seen: set[Path] = set()
    for root in search_roots:
        if not root.is_dir():
            continue
        for candidate in root.rglob("*"):
            if not candidate.is_dir() or candidate in seen:
                continue
            if len(candidate.relative_to(root).parts) > max_depth:
                continue
            if not _is_run_dir(candidate):
                continue
            seen.add(candidate)
            found.append(candidate)

    # 丢弃被父 run 覆盖的子目录
    filtered = [path for path in found if path.parent == path or not _is_run_dir(path.parent)]

    def _mtime(path: Path) -> float:
        try:
            return max((p.stat().st_mtime for p in path.iterdir()), default=0.0)
        except OSError:
            return 0.0

    return sorted(filtered, key=_mtime, reverse=True)


# ---------------------------------------------------------------------------
# 结构性读取
# ---------------------------------------------------------------------------


def _read_csv(path: Path | None) -> pd.DataFrame:
    if path is None or not path.is_file():
        return pd.DataFrame()
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        return pd.DataFrame()


def _numeric(frame: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    out = frame.copy()
    for column in columns:
        if column in out.columns:
            out[column] = pd.to_numeric(out[column], errors="coerce")
    return out


@dataclass
class RunData:
    """一次回测 run 的只读视图数据。"""

    path: Path
    manifest: dict[str, Any] | None = None
    snapshots: pd.DataFrame = field(default_factory=pd.DataFrame)
    trades: pd.DataFrame = field(default_factory=pd.DataFrame)
    trace_payload: dict[str, Any] = field(default_factory=dict)
    trace_frames: dict[str, pd.DataFrame] = field(default_factory=dict)
    trace_core_ok: bool = False
    missing: list[str] = field(default_factory=list)

    # ── 基础信息 ──────────────────────────────────────────────────────────
    @property
    def name(self) -> str:
        try:
            return str(self.path.relative_to(ROOT))
        except ValueError:
            return self.path.name

    @property
    def has_data(self) -> bool:
        return not self.snapshots.empty

    @property
    def residual(self) -> float | None:
        value = self.trace_payload.get("residual")
        return float(value) if value is not None else None

    @property
    def alignment_ok(self) -> bool:
        residual = self.residual
        tolerance = self.trace_payload.get("tolerance")
        if residual is None or tolerance is None:
            return False
        return residual <= float(tolerance)

    def date_range(self) -> tuple[str, str] | None:
        if self.snapshots.empty or "date" not in self.snapshots.columns:
            return None
        dates = pd.to_datetime(self.snapshots["date"], errors="coerce").dropna()
        if dates.empty:
            return None
        return str(dates.iloc[0].date()), str(dates.iloc[-1].date())

    def git_commit(self) -> str:
        git = (self.manifest or {}).get("git") or {}
        return str(git.get("commit", ""))[:12]

    def fingerprint(self) -> str:
        text = str((self.manifest or {}).get("input_fingerprint", ""))
        return text[:19] + "…" if len(text) > 20 else text


def load_run(path: str | Path) -> RunData:
    """读取一个 run 目录；任何子产物缺失都不抛错，记入 ``missing``。"""
    run_dir = Path(path)
    if not run_dir.is_absolute():
        run_dir = ROOT / run_dir

    run = RunData(path=run_dir)

    manifest_path = _locate(run_dir, "manifest.json")
    if manifest_path is not None:
        try:
            run.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            run.missing.append("manifest.json（损坏）")
    else:
        run.missing.append("manifest.json")

    snapshots = _read_csv(_locate(run_dir, "portfolio_snapshots.csv"))
    if snapshots.empty:
        run.missing.append("portfolio_snapshots.csv")
    else:
        run.snapshots = _numeric(snapshots, SNAPSHOT_COLUMNS[1:])

    trades = _read_csv(_locate(run_dir, "trades.csv"))
    if trades.empty:
        run.missing.append("trades.csv")
    else:
        run.trades = _numeric(trades, ("quantity", "price", "amount", "cost", "net_amount"))

    trace_dir = run_dir
    if not (run_dir / "trace_day.csv").is_file():
        for sub in OUTPUT_SUBDIRS:
            if (run_dir / sub / "trace_day.csv").is_file():
                trace_dir = run_dir / sub
                break
    payload, frames, core_ok = _trace_report().analyze(trace_dir)
    run.trace_payload = payload
    run.trace_frames = frames
    run.trace_core_ok = bool(core_ok)
    # 只并入 trace 核心缺失；aux 缺失已由 _locate 的定位结果决定（避免误报）
    for name in payload.get("missing", []):
        if str(name) in TRACE_CORE and name not in run.missing:
            run.missing.append(str(name))
    return run


# ---------------------------------------------------------------------------
# 指标与图表数据（全部来自真实产物）
# ---------------------------------------------------------------------------


def _nav_series(snapshots: pd.DataFrame) -> pd.Series:
    if snapshots.empty or "total_value" not in snapshots.columns:
        return pd.Series(dtype=float)
    frame = snapshots.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.dropna(subset=["date"]).sort_values("date")
    return pd.Series(
        pd.to_numeric(frame["total_value"], errors="coerce").to_numpy(),
        index=pd.DatetimeIndex(frame["date"]),
        name="nav",
    ).dropna()


def metrics_of(snapshots: pd.DataFrame, *, risk_free_rate: float = 0.03) -> dict[str, float | None]:
    """核心指标（复用 ``core.metrics``）+ Sortino / Calmar 派生。

    无下行样本（Sortino）或无回撤（Calmar）时返回 ``None``（缺口不当 0）。
    """
    nav = _nav_series(snapshots)
    if len(nav) < 2:
        return {}
    result = compute_metrics(nav.to_numpy(), risk_free_rate=risk_free_rate)
    returns = nav.pct_change().dropna()
    downside = returns[returns < 0]
    downside_std = float(downside.std(ddof=0)) if len(downside) > 1 else 0.0
    daily_rf = risk_free_rate / 252.0
    sortino: float | None = (
        float((returns.mean() - daily_rf) / downside_std * np.sqrt(252))
        if downside_std > 0
        else None
    )
    max_dd = float(result.max_drawdown)
    calmar: float | None = float(result.annual_return / abs(max_dd)) if max_dd < 0 else None
    return {
        "total_return": float(result.total_return),
        "annual_return": float(result.annual_return),
        "annual_volatility": float(result.annual_volatility),
        "sharpe_ratio": float(result.sharpe_ratio),
        "sortino_ratio": sortino,
        "calmar_ratio": calmar,
        "max_drawdown": max_dd,
        "final_value": float(result.final_value),
        "n_periods": float(result.n_periods),
    }


def drawdown_series(snapshots: pd.DataFrame) -> pd.DataFrame:
    """逐日回撤序列（``drawdown`` 为负值，0 表示处于新高）。"""
    nav = _nav_series(snapshots)
    if nav.empty:
        return pd.DataFrame(columns=["date", "nav", "drawdown"])
    drawdown = nav / nav.cummax() - 1.0
    return pd.DataFrame({"date": nav.index, "nav": nav.to_numpy(), "drawdown": drawdown.to_numpy()})


def monthly_returns(snapshots: pd.DataFrame) -> pd.DataFrame:
    """年 × 月收益矩阵（百分比小数，缺失月份为 NaN）。"""
    nav = _nav_series(snapshots)
    if nav.empty:
        return pd.DataFrame()
    month_end = nav.resample("ME").last()
    monthly = month_end.pct_change().dropna()
    if monthly.empty:
        return pd.DataFrame()
    frame = pd.DataFrame(
        {
            "year": monthly.index.year,
            "month": monthly.index.month,
            "value": monthly.to_numpy(),
        }
    )
    return frame.pivot_table(index="year", columns="month", values="value", aggfunc="last")


def top_drawdowns(snapshots: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """最大回撤区间（峰 → 谷 → 修复日）。"""
    series = drawdown_series(snapshots)
    if series.empty:
        return pd.DataFrame(columns=["peak", "trough", "recovery", "drawdown", "days"])
    rows: list[dict[str, Any]] = []
    dd = series["drawdown"].to_numpy()
    dates = series["date"].to_list()
    in_dd = False
    peak_idx = 0
    trough_idx = 0
    for index, value in enumerate(dd):
        if value < 0 and not in_dd:
            in_dd = True
            peak_idx = max(index - 1, 0)
            trough_idx = index
        elif in_dd and value < dd[trough_idx]:
            trough_idx = index
        elif in_dd and value >= 0:
            rows.append(
                {
                    "peak": dates[peak_idx],
                    "trough": dates[trough_idx],
                    "recovery": dates[index],
                    "drawdown": float(dd[trough_idx]),
                    "days": (
                        int((dates[index] - dates[peak_idx]).days)
                        if hasattr(dates[index] - dates[peak_idx], "days")
                        else 0
                    ),
                }
            )
            in_dd = False
    if in_dd:
        rows.append(
            {
                "peak": dates[peak_idx],
                "trough": dates[trough_idx],
                "recovery": None,
                "drawdown": float(dd[trough_idx]),
                "days": (
                    int((dates[-1] - dates[peak_idx]).days)
                    if hasattr(dates[-1] - dates[peak_idx], "days")
                    else 0
                ),
            }
        )
    if not rows:
        return pd.DataFrame(columns=["peak", "trough", "recovery", "drawdown", "days"])
    frame = pd.DataFrame(rows).sort_values("drawdown").head(top_n)
    return frame.reset_index(drop=True)


def rolling_sharpe(snapshots: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    """滚动 Sharpe（日收益口径，年化）。"""
    nav = _nav_series(snapshots)
    if len(nav) < window + 1:
        return pd.DataFrame(columns=["date", "sharpe"])
    returns = nav.pct_change().dropna()
    mean = returns.rolling(window).mean()
    std = returns.rolling(window).std(ddof=0)
    sharpe = (mean - 0.03 / 252.0) / std.replace(0.0, np.nan) * np.sqrt(252)
    frame = sharpe.dropna()
    return pd.DataFrame({"date": frame.index, "sharpe": frame.to_numpy()})


def trade_stats(trades: pd.DataFrame) -> dict[str, Any]:
    """交易统计（笔数 / 买卖分布 / 成交额 / 成本）。"""
    if trades.empty:
        return {}
    side = trades.get("side", pd.Series(dtype=str)).astype(str).str.upper()
    amount = pd.to_numeric(trades.get("amount", pd.Series(dtype=float)), errors="coerce")
    cost = pd.to_numeric(trades.get("cost", pd.Series(dtype=float)), errors="coerce")
    return {
        "n_trades": int(len(trades)),
        "n_buy": int((side == "BUY").sum()),
        "n_sell": int((side == "SELL").sum()),
        "amount_sum": float(amount.fillna(0.0).sum()),
        "cost_sum": float(cost.fillna(0.0).sum()),
        "avg_amount": float(amount.mean()) if amount.notna().any() else 0.0,
    }


def concentration(snapshots: pd.DataFrame) -> pd.DataFrame:
    """逐日持仓数量与现金占比（现金占比高说明资金未充分部署）。"""
    if snapshots.empty or "total_value" not in snapshots.columns:
        return pd.DataFrame()
    frame = snapshots.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.dropna(subset=["date"]).sort_values("date")
    nav = pd.to_numeric(frame["total_value"], errors="coerce")
    cash = pd.to_numeric(frame.get("cash", pd.Series(dtype=float)), errors="coerce")
    out = pd.DataFrame(
        {
            "date": frame["date"],
            "position_count": pd.to_numeric(
                frame.get("position_count", pd.Series(dtype=float)), errors="coerce"
            ),
            "cash_ratio": (cash / nav).replace([np.inf, -np.inf], np.nan),
        }
    )
    # 末日强平会追加第二行同日期快照（U-P025-6 已知形态）→ 去重保留最后一行
    out = out.drop_duplicates(subset=["date"], keep="last")
    return out.reset_index(drop=True)


def exposure_by_stock(trace_frames: dict[str, pd.DataFrame], top_n: int = 15) -> pd.DataFrame:
    """最近一个**有持仓**交易日的逐股持仓市值（来自 ``trace_day``，非估算）。

    末日强平后持仓归零，因此不能简单取最后一日；从最新日期向前找第一个
    存在非零 ``position_qty`` 的交易日。
    """
    day = trace_frames.get("day")
    if day is None or day.empty or "position_value" not in day.columns:
        return pd.DataFrame(columns=["stock", "position_qty", "position_value"])
    frame = day.copy()
    frame["position_value"] = pd.to_numeric(frame["position_value"], errors="coerce")
    frame["position_qty"] = pd.to_numeric(frame["position_qty"], errors="coerce")
    frame["date"] = frame.get("date", pd.Series(dtype=str)).astype(str)
    for date in sorted(frame["date"].unique(), reverse=True):
        snapshot = frame[(frame["date"] == date) & (frame["position_qty"].fillna(0) != 0)]
        if not snapshot.empty:
            result = snapshot[["stock", "position_qty", "position_value"]].copy()
            return (
                result.sort_values("position_value", ascending=False)
                .head(top_n)
                .reset_index(drop=True)
            )
    return pd.DataFrame(columns=["stock", "position_qty", "position_value"])


def signal_summary(trace_frames: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """信号与目标分布摘要（``trace_day`` 的变化行）。"""
    day = trace_frames.get("day")
    if day is None or day.empty:
        return {}
    frame = day.copy()
    signal = pd.to_numeric(frame.get("signal", pd.Series(dtype=float)), errors="coerce")
    target = pd.to_numeric(frame.get("target_weight", pd.Series(dtype=float)), errors="coerce")
    target_qty = pd.to_numeric(frame.get("target_qty", pd.Series(dtype=float)), errors="coerce")
    stocks = frame.get("stock", pd.Series(dtype=str)).astype(str)
    dates = frame.get("date", pd.Series(dtype=str)).astype(str)
    return {
        "n_rows": int(len(frame)),
        "n_stocks": int(stocks.nunique()),
        "n_dates": int(dates.nunique()),
        "signal_mean": float(signal.mean()) if signal.notna().any() else None,
        "signal_max": float(signal.max()) if signal.notna().any() else None,
        "target_weight_mean_per_day": (
            float(target.sum() / max(int(dates.nunique()), 1)) if target.notna().any() else None
        ),
        "target_qty_positive": int((target_qty.fillna(0) > 0).sum()),
        "target_qty_negative": int((target_qty.fillna(0) < 0).sum()),
        "n_exit": int((frame.get("is_exit", pd.Series(dtype=str)).astype(str) == "True").sum()),
    }


def mask_stats(trace_frames: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """可交易 / 可买 / 可卖掩码统计（来自 ``trace_day`` 真值）。"""
    day = trace_frames.get("day")
    if day is None or day.empty:
        return {}
    result: dict[str, Any] = {}
    for column in ("tradable", "buyable", "sellable"):
        if column in day.columns:
            values = day[column].astype(str).str.lower()
            true_count = int((values == "true").sum())
            false_count = int((values == "false").sum())
            result[column] = {
                "true": true_count,
                "false": false_count,
                "recorded": true_count + false_count,
                "blank": int(len(values)) - true_count - false_count,
            }
    return result


def order_summary(trace_frames: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """订单与成交摘要（来自 ``trace_order`` / ``trace_fill``）。"""
    order = trace_frames.get("order")
    fill = trace_frames.get("fill")
    result: dict[str, Any] = {}
    if order is not None and not order.empty:
        status = order.get("status", pd.Series(dtype=str)).astype(str)
        reject = order.get("reject_reason", pd.Series(dtype=str)).astype(str)
        result["orders"] = int(len(order))
        result["status_counts"] = {k: int(v) for k, v in status.value_counts().items()}
        rejected = reject[reject.str.strip() != ""]
        result["reject_counts"] = {k: int(v) for k, v in rejected.value_counts().items()}
    if fill is not None and not fill.empty:
        result["fills"] = int(len(fill))
        result["fill_amount"] = float(
            pd.to_numeric(fill.get("amount", pd.Series(dtype=float)), errors="coerce")
            .fillna(0.0)
            .sum()
        )
    return result


def list_missing(run: RunData) -> pd.DataFrame:
    """缺口清单（渲染用；空表表示产物齐全）。"""
    if not run.missing:
        return pd.DataFrame(columns=["缺失产物"])
    return pd.DataFrame({"缺失产物": sorted(set(run.missing))})
