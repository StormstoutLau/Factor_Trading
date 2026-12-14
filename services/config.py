"""服务层配置：env 前缀 ``P054_``，``extra="forbid"``（DESIGN §3.8）。"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, SecretStr, field_validator, model_validator

_NAMESPACE_PATTERN = re.compile(r"[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*")

# A-19：namespace 派生仅作用于「未显式传入」的 legacy 键（显式覆盖优先，INV-3）
_LEGACY_KEY_DEFAULTS = {
    "threads_snapshot_key": "p054:threads:trading",
    "orders_stream_key": "p054:orders",
    "orders_channel": "p054:orders:events",
    "market_channel": "p054:market",
    "admin_channel": "p054:admin",
    "consumer_group": "p054-relay",
}


class LoopSettings(BaseModel):
    """服务层无鉴权配置：trading / market / 公共参数（A-05 D1）。

    与 ``ServiceSettings`` 拆分后，trading/market 进程启动不需要 ``P054_API_KEY``；
    ``from_env`` 遍历 ``cls.model_fields``，pydantic v2 下子类继承字段自动包含。
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    redis_url: str = "redis://127.0.0.1:6379/0"
    sqlite_path: Path = Path("live_ledger.db")
    event_log_path: Path = Path("events.jsonl")
    orders_csv_path: Path = Path("orders.csv")
    safety_state_path: Path = Path("safety_state.json")
    namespace: str = "p054"  # A-19：键前缀根，冒号分段（env/deploy），非 p054 时派生 legacy 键

    heartbeat_interval_seconds: float = 1.0
    heartbeat_ttl_seconds: int = 10
    ready_staleness_seconds: float = 3.0
    threads_snapshot_key: str = "p054:threads:trading"
    threads_snapshot_required: bool = False

    outbox_batch_size: int = 100
    outbox_poll_interval_seconds: float = 0.2
    outbox_retention_days: int = 7
    outbox_publish_timeout_seconds: float = 2.0

    orders_stream_key: str = "p054:orders"
    orders_channel: str = "p054:orders:events"
    market_channel: str = "p054:market"
    admin_channel: str = "p054:admin"
    consumer_group: str = "p054-relay"
    consumer_name: str = "trading-1"
    consumer_pending_warn_threshold: int = 10_000  # A-06：积压告警阈值，<=0 关闭
    autoclaim_idle_ms: int = 60_000

    market_source: Literal["synthetic", "none"] = "synthetic"
    market_tick_hz: float = 2.0
    market_symbols: tuple[str, ...] = ()

    @field_validator("namespace")
    @classmethod
    def _validate_namespace(cls, value: str) -> str:
        if not _NAMESPACE_PATTERN.fullmatch(value):
            raise ValueError("namespace must be colon-separated tokens of [A-Za-z0-9_-]")
        return value

    @model_validator(mode="before")
    @classmethod
    def _apply_namespace(cls, data: Any) -> Any:
        # Step 6 P1-1 实测更正：pydantic 2.13.4 下 mode="after" 返回新实例不生效，
        # 改为 before 在输入 dict 上派生（键未显式传入才注入，显式传入优先）。
        if not isinstance(data, dict):
            return data
        namespace = data.get("namespace", "p054")
        # None/非 str 交由 field_validator 报 ValidationError（Step 6 P3-d）
        if not isinstance(namespace, str) or namespace == "p054":
            return data
        updates = {
            field: namespace + legacy[len("p054") :]
            for field, legacy in _LEGACY_KEY_DEFAULTS.items()
            if field not in data
        }
        return {**updates, **data}

    @classmethod
    def from_env(cls, prefix: str = "P054_") -> Self:
        data: dict[str, object] = {}
        for field in cls.model_fields:
            env_key = prefix + field.upper()
            if env_key not in os.environ:
                continue
            raw = os.environ[env_key]
            if field in ("cors_origins", "market_symbols"):
                data[field] = tuple(x.strip() for x in raw.split(",") if x.strip())
            else:
                data[field] = raw
        if "orders_csv_path" not in data:
            legacy = os.environ.get(prefix + "ORDER_CSV", "")
            if legacy:
                data["orders_csv_path"] = legacy
        return cls(**data)  # type: ignore[arg-type]

    @property
    def ticket_prefix(self) -> str:
        return f"{self.namespace}:ticket:"

    @property
    def trading_heartbeat_key(self) -> str:
        return f"{self.namespace}:trading:heartbeat"

    @property
    def consumer_heartbeat_key(self) -> str:
        return f"{self.namespace}:consumer:heartbeat"

    @property
    def market_heartbeat_key(self) -> str:
        return f"{self.namespace}:market:heartbeat"


class ServiceSettings(LoopSettings):
    """API / WS 配置：鉴权、TLS、监听地址、WS 限额。"""

    api_key: SecretStr
    operator_api_key: SecretStr | None = None
    admin_api_key: SecretStr | None = None
    cors_origins: tuple[str, ...] = ()
    metrics_require_auth: bool = True

    ws_ticket_ttl_seconds: int = 30
    ws_orders_queue_max: int = 1000
    ws_market_queue_max: int = 200
    ws_slow_consumer_seconds: float = 5.0
    ws_snapshot_orders_limit: int = 200

    tls_ciphers: str = "ECDHE+AESGCM:ECDHE+CHACHA20:!aNULL:!MD5:!RC4:!3DES"
    tls_certfile: Path | None = None
    tls_keyfile: Path | None = None
    tls_ca_certs: Path | None = None
    tls_require_client_cert: bool = False
    allow_plaintext_loopback: bool = False
    api_host: str = "127.0.0.1"
    api_port: int = 8054

    @field_validator("api_key", "operator_api_key", "admin_api_key")
    @classmethod
    def _key_length(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < 16:
            raise ValueError("api key must be at least 16 characters")
        return value

    @model_validator(mode="after")
    def _tls_consistency(self) -> "ServiceSettings":
        if (self.tls_certfile is None) != (self.tls_keyfile is None):
            raise ValueError("tls_certfile and tls_keyfile must be provided together")
        if self.allow_plaintext_loopback and self.api_host != "127.0.0.1":
            raise ValueError("plaintext is only allowed on 127.0.0.1")
        return self
