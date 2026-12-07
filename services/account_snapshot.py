"""只读账户投影：ledger entries + 最新行情 → 快照账户视图（A-07/A-20）。"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol

_EPS = 1e-12
_POSITION_KINDS = frozenset({"fill", "corporate_action"})


class LedgerEntryLike(Protocol):
    kind: str
    asset: str
    quantity: float
    amount: float
    fee: float
    ts: float


@dataclass(frozen=True)
class AccountView:
    cash: float
    positions: tuple[dict, ...]
    market: dict[str, dict[str, float]]
    market_value: float
    equity: float
    pricing_degraded: bool
    missing_prices: tuple[str, ...]
    as_of: float


def normalize_tick(tick: Mapping[str, object]) -> tuple[str, dict[str, float]] | None:
    """合法 tick → (symbol, {"last","ts"})；symbol 空 / last 非有限正数 → None。"""
    symbol = tick.get("symbol")
    last = _positive_float(tick.get("last"))
    if not isinstance(symbol, str) or not symbol or last is None:
        return None
    ts = _finite_float(tick.get("ts"))
    return symbol, {"last": last, "ts": 0.0 if ts is None else ts}


def build_account_view(
    entries: Iterable[LedgerEntryLike],
    *,
    initial_cash: float,
    latest_ticks: Mapping[str, Mapping[str, object]] | None = None,
) -> AccountView:
    cash = float(initial_cash)
    as_of = 0.0
    lots: dict[str, float] = {}
    for entry in entries:
        cash -= entry.amount + entry.fee
        as_of = max(as_of, float(entry.ts))
        if entry.kind in _POSITION_KINDS:
            lots[entry.asset] = lots.get(entry.asset, 0.0) + entry.quantity

    positions: list[dict] = []
    market: dict[str, dict[str, float]] = {}
    market_value = 0.0
    missing: list[str] = []
    ticks = latest_ticks or {}
    for asset, qty in sorted(lots.items()):
        if abs(qty) <= _EPS:
            continue
        positions.append({"asset": asset, "quantity": qty})
        tick = ticks.get(asset)
        if not isinstance(tick, Mapping):
            missing.append(asset)
            continue
        last = _positive_float(tick.get("last"))
        if last is None:
            missing.append(asset)
            continue
        ts = _finite_float(tick.get("ts"))
        market[asset] = {"last": last, "ts": 0.0 if ts is None else ts}
        market_value += qty * last

    return AccountView(
        cash=cash,
        positions=tuple(positions),
        market=market,
        market_value=market_value,
        equity=cash + market_value,
        pricing_degraded=bool(missing),
        missing_prices=tuple(missing),
        as_of=as_of,
    )


def _positive_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        return None
    return number


def _finite_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None
