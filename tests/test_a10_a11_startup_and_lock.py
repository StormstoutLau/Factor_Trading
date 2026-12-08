"""A-10 + A-11：启动凭据 fail-fast / 账本锁 stale 恢复（11 例）。

DESIGN §6：T-A10-01..05 / T-A11-01..06。
"""

from __future__ import annotations

import inspect
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from live.ledger_store import SqliteLedgerStore
from services.api import create_app
from services.config import ServiceSettings

READER = "reader-key-000000"
ADMIN = "admin-key-0000000"

_CRASH_CHILD = """\
import os
import sys

sys.path.insert(0, sys.argv[1])
from live.ledger_store import SqliteLedgerStore

SqliteLedgerStore(sys.argv[2])
os._exit(0)
"""


def _open_with_retry(path: Path, *, attempts: int = 5, delay: float = 0.1) -> SqliteLedgerStore:
    """崩溃后重开；Windows 解锁时机依赖系统资源（R7），有限重试。"""
    for index in range(attempts):
        try:
            return SqliteLedgerStore(path)
        except OSError:
            if index == attempts - 1:
                raise
            time.sleep(delay)
    raise AssertionError("unreachable")


def _seeded_settings(tmp_path: Path) -> ServiceSettings:
    db = tmp_path / "ledger.db"
    store = SqliteLedgerStore(db)
    store.close()
    return ServiceSettings(sqlite_path=db, api_key=SecretStr(READER))


# ---------- A-10 ----------


def test_a10_01_settings_required():
    with pytest.raises(RuntimeError, match="P054_API_KEY"):
        create_app()


def test_a10_02_opt_in_keeps_public_reader_admin_keys():
    app = create_app(settings=None, allow_insecure_defaults=True)
    with TestClient(app) as client:
        assert client.post("/api/ws-ticket").status_code == 401
        assert client.post("/api/ws-ticket", headers={"X-API-Key": READER}).status_code == 200
        reader_admin = client.post(
            "/api/admin/broadcast-pause", json={"paused": False}, headers={"X-API-Key": READER}
        )
        assert reader_admin.status_code == 403
        admin_pause = client.post(
            "/api/admin/broadcast-pause", json={"paused": False}, headers={"X-API-Key": ADMIN}
        )
        assert admin_pause.status_code == 200


def test_a10_03_short_key_still_rejected():
    with pytest.raises(ValidationError):
        ServiceSettings(api_key=SecretStr("short"))


def test_a10_04_explicit_settings_auth(tmp_path):
    app = create_app(settings=_seeded_settings(tmp_path))
    with TestClient(app) as client:
        wrong = client.post("/api/ws-ticket", headers={"X-API-Key": "wrong-key-000000"})
        assert wrong.status_code == 401
        assert client.post("/api/ws-ticket", headers={"X-API-Key": READER}).status_code == 200


def test_a10_05_production_entry_never_opts_in():
    import services.api_worker as api_worker

    assert "allow_insecure_defaults" not in inspect.getsource(api_worker.main)


# ---------- A-11 ----------


def test_a11_01_crash_residue_does_not_block_restart(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    db = tmp_path / "ledger.db"
    child = tmp_path / "crash_child.py"
    child.write_text(_CRASH_CHILD, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(child), str(repo), str(db)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert Path(str(db) + ".lock").exists()
    store = _open_with_retry(db)
    store.close()


def test_a11_02_second_writer_rejected(tmp_path):
    db = tmp_path / "ledger.db"
    first = SqliteLedgerStore(db)
    try:
        with pytest.raises(OSError):
            SqliteLedgerStore(db)
    finally:
        first.close()


def test_a11_03_restart_reads_back(tmp_path):
    db = tmp_path / "ledger.db"
    first = SqliteLedgerStore(db)
    first.close()
    second = SqliteLedgerStore(db)
    assert second.entries() == []
    assert second.load_orders() == []
    second.close()


def test_a11_04_reader_unaffected_by_writer_lock(tmp_path):
    db = tmp_path / "ledger.db"
    writer = SqliteLedgerStore(db)
    try:
        reader = SqliteLedgerStore(db, read_only=True)
        reader.close()
    finally:
        writer.close()


def test_a11_05_legacy_empty_lock_is_taken_over(tmp_path):
    db = tmp_path / "ledger.db"
    Path(str(db) + ".lock").write_bytes(b"")
    store = SqliteLedgerStore(db)
    store.close()


def test_a11_06_lock_file_retained_after_close(tmp_path):
    db = tmp_path / "ledger.db"
    lock = Path(str(db) + ".lock")
    store = SqliteLedgerStore(db)
    store.close()
    assert lock.exists()
    again = SqliteLedgerStore(db)
    again.close()
