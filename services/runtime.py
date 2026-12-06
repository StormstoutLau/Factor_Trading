"""A-02：守护循环守卫与线程健康快照（无外部依赖）。"""

from __future__ import annotations

import json
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable

DEFAULT_BACKOFF: tuple[float, ...] = (1.0, 2.0, 4.0, 8.0, 16.0, 30.0)
THREAD_STALL_SECONDS: float = DEFAULT_BACKOFF[-1]


def log_event(event: str, **fields: object) -> None:
    """结构化日志：固定 ts/event + 业务字段，stderr 一行。"""
    print(
        json.dumps(
            {"ts": time.time(), "event": event, **fields}, ensure_ascii=False, sort_keys=True
        ),
        file=sys.stderr,
        flush=True,
    )


@dataclass
class _HealthState:
    started_ts: float
    last_ok_ts: float | None = None
    failures: int = 0
    last_error: str | None = None


class ThreadHealth:
    """线程存活/失败注册表；snapshot() 返回可 JSON 序列化的内层映射（不含 ts）。"""

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._threads: dict[str, threading.Thread] = {}
        self._state: dict[str, _HealthState] = {}

    def register(self, name: str, thread: threading.Thread) -> None:
        with self._lock:
            self._threads[name] = thread
            if name not in self._state:  # 不覆盖 start 后已 record_ok 的状态
                self._state[name] = _HealthState(started_ts=self._clock())

    def record_ok(self, name: str) -> None:
        now = self._clock()
        with self._lock:
            state = self._state.get(name)
            if state is None:
                state = _HealthState(started_ts=now)
                self._state[name] = state
            state.last_ok_ts = now
            state.failures = 0
            state.last_error = None

    def record_error(self, name: str, exc: BaseException) -> None:
        with self._lock:
            state = self._state.get(name)
            if state is None:
                state = _HealthState(started_ts=self._clock())
                self._state[name] = state
            state.failures += 1
            state.last_error = repr(exc)

    def snapshot(self, *, now: float | None = None) -> dict[str, dict[str, object]]:
        current = self._clock() if now is None else now
        with self._lock:
            threads = dict(self._threads)
            states = dict(self._state)
        result: dict[str, dict[str, object]] = {}
        for name, thread in threads.items():
            state = states.get(name) or _HealthState(started_ts=current)
            checker = getattr(thread, "is_alive", None)
            alive = bool(checker()) if callable(checker) else False
            last_ok = state.last_ok_ts
            result[name] = {
                "alive": alive,
                "uptime_s": round(max(0.0, current - state.started_ts), 3),
                "last_ok_ts": None if last_ok is None else round(last_ok, 3),
                "last_ok_age_s": (
                    None if last_ok is None else round(max(0.0, current - last_ok), 3)
                ),
                "failures": state.failures,
                "last_error": state.last_error,
            }
        return result


class LoopGuard:
    """单循环失败计数 + 指数退避 + 健康登记 + 结构化日志。"""

    def __init__(
        self,
        name: str,
        health: ThreadHealth | None = None,
        *,
        backoff: tuple[float, ...] = DEFAULT_BACKOFF,
        logger: Callable[..., None] = log_event,
    ) -> None:
        self._name = name
        self._health = health
        self._backoff = tuple(backoff) or DEFAULT_BACKOFF
        self._logger = logger
        self.failures = 0

    def record_ok(self) -> None:
        self.failures = 0
        if self._health is not None:
            self._health.record_ok(self._name)

    def record_error(
        self,
        exc: BaseException,
        *,
        delay: float | None = None,
        log: bool = True,
    ) -> float:
        self.failures += 1
        if self._health is not None:
            self._health.record_error(self._name, exc)
        wait = (
            self._backoff[min(self.failures - 1, len(self._backoff) - 1)]
            if delay is None
            else delay
        )
        if log:
            self._logger(
                "thread_fault",
                thread=self._name,
                failures=self.failures,
                delay=wait,
                error=repr(exc),
            )
        return wait
