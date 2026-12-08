"""FastAPI app factory：REST 只读管理面 + 鉴权 + health + ticket + metrics（D19）。"""

from __future__ import annotations

import asyncio
import json
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, cast

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from services.account_snapshot import build_account_view
from services.auth import (
    AuthRateLimiter,
    InMemoryTicketStore,
    KeySet,
    Role,
    has_role,
)
from services.config import ServiceSettings
from services.contracts import SnapshotDTO, orders_to_dicts
from services.metrics import Metrics, get_metrics
from services.runtime import THREAD_STALL_SECONDS


def _load_store(settings: ServiceSettings | None):
    if settings is None:
        return None
    from live.ledger_store import SqliteLedgerStore

    return SqliteLedgerStore(settings.sqlite_path, read_only=True)


def _readiness_body(
    status: str,
    reasons: list[str],
    threads: dict[str, dict[str, object]] | None,
    relay_last_unsent: int | None,
    *,
    degraded: bool = False,
    parse_errors: int = 0,
) -> dict:
    body: dict[str, object] = {"status": status}
    if status == "ok":
        body["degraded"] = degraded
    else:
        body["reasons"] = reasons
    if threads is not None:
        body["threads"] = {
            name: bool(state.get("alive", True))
            for name, state in threads.items()
            if isinstance(state, dict)
        }
    if relay_last_unsent is not None:
        body["relay_last_unsent"] = relay_last_unsent
    if parse_errors > 0:
        body["heartbeat_parse_errors"] = parse_errors
    return body


def evaluate_readiness(
    store,
    *,
    heartbeats: dict[str, bool] | None = None,
    threads: dict[str, dict[str, object]] | None = None,
    relay_last_unsent: int | None = None,
    threads_required: bool = False,
    parse_errors: int = 0,
) -> tuple[int, dict]:
    """ready 判定：Redis 心跳 TTL + 线程存活/停滞 + recovery_state + SQLite 可读（§3.7）。"""
    reasons: list[str] = []
    if heartbeats is not None:
        if not heartbeats.get("trading", True):
            reasons.append("stale_trading")
        if not heartbeats.get("consumer", True):
            reasons.append("stale_consumer")
    if threads_required and threads is None:
        reasons.append("threads_unavailable")
    if threads is not None:
        for name in sorted(threads):
            state = threads[name] if isinstance(threads[name], dict) else {}
            if not state.get("alive", True):
                reasons.append(f"thread_dead:{name}")
                continue
            if name == "heartbeat":
                continue
            age = state.get("last_ok_age_s")
            if age is None:
                age = state.get("uptime_s")
            age_value = float(age) if isinstance(age, (int, float)) else None
            if age_value is not None and age_value > THREAD_STALL_SECONDS:
                reasons.append(f"thread_stalled:{name}")

    if store is None:
        reasons.append("db_uninitialized")
        return 503, _readiness_body(
            "not_ready", reasons, threads, relay_last_unsent, parse_errors=parse_errors
        )
    state_meta = store.get_meta("recovery_state")
    try:
        store.max_outbox_seq()
    except Exception:  # pragma: no cover - 防御式
        reasons.append("db_unreadable")
    if state_meta not in ("complete", "degraded_positions"):
        reasons.append("recovery_incomplete")
    if state_meta == "failed":
        reasons.append("recovery_failed")
    if reasons:
        return 503, _readiness_body(
            "not_ready", reasons, threads, relay_last_unsent, parse_errors=parse_errors
        )
    return 200, _readiness_body(
        "ok",
        reasons,
        threads,
        relay_last_unsent,
        degraded=state_meta == "degraded_positions",
        parse_errors=parse_errors,
    )


def json_log(event: str, **fields) -> str:
    """stdlib 结构化日志行（C-20）：固定 ts/level/event + 业务字段。"""
    import time as _time

    return json.dumps(
        {"ts": _time.time(), "level": "info", "event": event, **fields},
        sort_keys=True,
        ensure_ascii=False,
    )


def create_app(
    *,
    settings: ServiceSettings | None = None,
    allow_insecure_defaults: bool = False,
    store=None,
    ticket_store=None,
    metrics: Metrics | None = None,
    publisher=None,
    orders_hub=None,
    market_hub=None,
    bus=None,
    heartbeat_reader=None,
) -> FastAPI:
    if settings is None and not allow_insecure_defaults:
        raise RuntimeError(
            "ServiceSettings is required: set P054_API_KEY (and other P054_* env vars), "
            "or pass allow_insecure_defaults=True for tests/local only"
        )
    if bus is not None:

        @asynccontextmanager
        async def _lifespan(app: FastAPI):
            from services.ws_routes import start_subscribers

            tasks = start_subscribers(app)
            try:
                yield
            finally:
                for task in tasks:
                    task.cancel()
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
                await bus.close()  # AsyncRedisBus.close() 已实装（bus.py#L163-164）

        app = FastAPI(title="P-054 service layer", lifespan=_lifespan)
    else:
        app = FastAPI(title="P-054 service layer")
    app.state.settings = settings
    app.state.store = store or _load_store(settings)
    app.state.tickets = ticket_store or InMemoryTicketStore()
    app.state.metrics = metrics or get_metrics()
    app.state.publisher = publisher
    app.state.orders_hub = orders_hub
    app.state.market_hub = market_hub
    app.state.bus = bus
    app.state.heartbeat_reader = heartbeat_reader
    app.state.limiter = AuthRateLimiter()
    keys = KeySet(
        reader_key=(
            settings.api_key.get_secret_value() if settings is not None else "reader-key-000000"
        ),
        operator_key=(
            settings.operator_api_key.get_secret_value()
            if settings is not None and settings.operator_api_key is not None
            else ""
        ),
        admin_key=(
            settings.admin_api_key.get_secret_value()
            if settings is not None and settings.admin_api_key is not None
            else "admin-key-0000000"
        ),
    )
    app.state.keys = keys

    if settings is not None and settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["X-API-Key"],
        )

    def _auth(request: Request, x_api_key: str | None, required: str) -> str:
        client = request.client.host if request.client else "unknown"
        limiter: AuthRateLimiter = app.state.limiter
        if not limiter.allow(client):
            raise HTTPException(status_code=429, detail="auth rate limited")
        if not x_api_key:
            limiter.record_failure(client)
            raise HTTPException(status_code=401, detail="missing api key")
        role = keys.role_for(x_api_key)
        if role is None:
            limiter.record_failure(client)
            raise HTTPException(status_code=401, detail="invalid api key")
        if not has_role(role, required):
            raise HTTPException(status_code=403, detail="forbidden")
        limiter.record_success(client)
        return role

    def reader_dep(
        request: Request, x_api_key: str | None = Header(default=None, alias="X-API-Key")
    ) -> str:
        return _auth(request, x_api_key, Role.READER)

    def admin_dep(
        request: Request, x_api_key: str | None = Header(default=None, alias="X-API-Key")
    ) -> str:
        return _auth(request, x_api_key, Role.ADMIN)

    def _snapshot() -> SnapshotDTO:
        store = app.state.store
        if store is None:
            return SnapshotDTO(0, (), (), {}, "incomplete")
        snap = store.snapshot()
        initial = float(store.get_meta("initial_cash") or 0.0)  # F-A1：writer 落 meta 基准
        market_hub = app.state.market_hub
        ticks = market_hub.latest_ticks() if market_hub is not None else {}
        view = build_account_view(snap.entries, initial_cash=initial, latest_ticks=ticks)
        return SnapshotDTO(
            seq=snap.seq,
            orders=orders_to_dicts(snap.orders),
            positions=view.positions,
            account={
                "cash": view.cash,
                "reserved_cash": 0.0,
                "market_value": view.market_value,
                "equity": view.equity,
                "equity_estimate": view.equity,
                "pricing_degraded": view.pricing_degraded,
                "missing_prices": list(view.missing_prices),
                "as_of": view.as_of,
            },
            recovery_state=(store.get_meta("recovery_state") or "incomplete"),
            degraded=(store.get_meta("recovery_state") == "degraded_positions"),
            market=dict(view.market),
        )

    @app.get("/health/live")
    def health_live() -> dict:
        return {"status": "ok"}

    @app.get("/health/ready")
    def health_ready() -> Any:
        from fastapi.responses import JSONResponse

        reader = app.state.heartbeat_reader
        payload = reader() if reader is not None else None
        if payload is None:
            status, body = evaluate_readiness(app.state.store)
        else:
            threads_value = payload.get("threads")
            threads = (
                cast(dict[str, dict[str, object]], threads_value)
                if isinstance(threads_value, dict)
                else None
            )
            unsent = payload.get("relay_last_unsent")
            errors_value = payload.get("heartbeat_parse_errors", 0)
            status, body = evaluate_readiness(
                app.state.store,
                heartbeats={key: bool(payload.get(key, True)) for key in ("trading", "consumer")},
                threads=threads,
                relay_last_unsent=unsent if isinstance(unsent, int) else None,
                threads_required=bool(payload.get("threads_required", False)),
                parse_errors=errors_value if isinstance(errors_value, int) else 0,
            )
        return JSONResponse(status_code=status, content=body)

    @app.get("/api/snapshot", dependencies=[Depends(reader_dep)])
    def api_snapshot() -> dict:
        snap = _snapshot()
        return {
            "seq": snap.seq,
            "orders": list(snap.orders),
            "positions": list(snap.positions),
            "account": snap.account,
            "recovery_state": snap.recovery_state,
            "degraded": snap.degraded,
            "market": snap.market,
        }

    @app.get("/api/orders", dependencies=[Depends(reader_dep)])
    def api_orders(
        status: str | None = None,
        limit: int = Query(default=100, le=500),
        offset: int = 0,
    ) -> dict:
        store = app.state.store
        orders = store.load_orders() if store is not None else []
        if status:
            orders = [o for o in orders if o.state.value == status]
        window = orders[offset : offset + limit]
        return {"orders": list(orders_to_dicts(window)), "total": len(orders)}

    @app.get("/api/orders/{coid}", dependencies=[Depends(reader_dep)])
    def api_order(coid: str) -> dict:
        store = app.state.store
        for record in store.load_orders() if store is not None else []:
            if record.client_order_id == coid:
                return dict(orders_to_dicts([record])[0])
        raise HTTPException(status_code=404, detail="order not found")

    @app.get("/api/positions", dependencies=[Depends(reader_dep)])
    def api_positions() -> dict:
        return {"positions": list(_snapshot().positions)}

    @app.get("/api/account", dependencies=[Depends(reader_dep)])
    def api_account() -> dict:
        return _snapshot().account

    @app.get("/api/events", dependencies=[Depends(reader_dep)])
    def api_events(after_seq: int = 0, limit: int = Query(default=100, le=500)) -> dict:
        store = app.state.store
        rows = store.outbox_after(after_seq, limit) if store is not None else []
        return {
            "events": [
                {
                    "seq": r.seq,
                    "event_id": r.event_id,
                    "event_type": r.event_type,
                    "payload": json.loads(r.payload),
                }
                for r in rows
            ]
        }

    @app.post("/api/ws-ticket", dependencies=[Depends(reader_dep)])
    def api_ws_ticket() -> dict:
        ttl = app.state.settings.ws_ticket_ttl_seconds if app.state.settings else 30
        token = secrets.token_urlsafe(24)
        app.state.tickets.issue(token, ttl)
        return {"ticket": token, "expires_in": ttl}

    @app.post("/api/admin/broadcast-pause", dependencies=[Depends(admin_dep)])
    def api_broadcast_pause(payload: dict) -> dict:
        paused = bool(payload.get("paused", True))
        app.state.paused = paused
        market_hub = app.state.market_hub
        if app.state.publisher is not None:  # F-I9：跨 worker 生效（api + ws_hub 同步）
            channel = settings.admin_channel if settings is not None else "p054:admin"
            app.state.publisher.publish(channel, {"paused": paused})
            effective = "published"
            if market_hub is not None:  # A-09 D5：本地同步（幂等）
                market_hub.set_paused(paused)
        elif market_hub is not None:  # A-09 D4：无 publisher 本地兜底
            market_hub.set_paused(paused)
            effective = "local"
        else:
            effective = "none"
        return {"paused": paused, "effective": effective}

    @app.get("/metrics")
    def api_metrics(
        request: Request, x_api_key: str | None = Header(default=None, alias="X-API-Key")
    ) -> Any:
        require = app.state.settings.metrics_require_auth if app.state.settings else True
        if require:
            _auth(request, x_api_key, Role.READER)
        from fastapi.responses import Response

        return Response(content=app.state.metrics.render(), media_type="text/plain")

    app.state.paused = False
    if orders_hub is not None and market_hub is not None and bus is not None:
        from services.ws_routes import mount_ws

        mount_ws(app)
    return app
