# IMPL — A-10 + A-11：启动凭据 fail-fast / 账本锁 stale 恢复（Step 5-6）

> **批次**：A-10 + A-11（P2×2 合批；终审 §6 整改顺序完成后 P2 残差第二组，「服务部署卫生」）
> **日期**：2026-12-08
> **上游**：[RESEARCH](RESEARCH_a_10_a_11_startup_and_lock.md)（Step 2 两轮闭环）/ [DESIGN](DESIGN_a_10_a_11_startup_and_lock.md)（Step 4 复审 PASS-WITH-COMMENTS 0 P1/1 P2/2 P3 全处置，红态预测 11/11 实证）
> **下游**：[CHECKLIST](CHECKLIST_a_10_a_11_startup_and_lock.md)（Step 7 已创建）
> **基线**：`b0cdfbd`；collect **1863** / mypy **169·0** / black **361** / lint **3 kept** / `uv lock --check` exit 0 / 全量 1862+1（CI run `48031860247`）
> **状态**：**批次关闭**——Step 5 实施方案（含 §11 外部复用声明）→ Step 6 实施文档复审（§10.2 PASS）→ 落码 TDD 红→绿（Step 9 内容提前执行，误标订正见 [PROGRESS §3.154](PROGRESS.md)；代码复审 §10.1）→ feat `3a4398d` + CI run `48063776487` 五 job 全绿。

---

## 1. 改动清单（C1-C4）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `services/api.py` | `create_app` +`allow_insecure_defaults: bool = False`；函数体首条 guard（`settings is None and not allow_insecure_defaults → RuntimeError`） | 修改（+6/−0，落码实测） |
| **C2** | `live/ledger_store.py` | +`import importlib`；`__init__` 改调 `_acquire_lock()`；新增 `_acquire_lock`（OS 级非阻塞排他锁，`importlib` 平台垫片）；`close()` 释放锁、保留 `.lock`；docstring 补注 | 修改（+25/−7，落码实测） |
| **C3a** | `tests/test_a07_a20_snapshot_equity.py` / `tests/test_a08_a09_a12_silent_degradation.py` / `tests/test_p060b_ws_api.py` | 6 处 `settings=None` 调用补 `allow_insecure_defaults=True` | 修改（3 文件 6 处） |
| **C3b** | `tests/test_a10_a11_startup_and_lock.py` | 新增 **11 例**：T-A10-01..05 / T-A11-01..06 | 新增 |
| **C4** | `CHANGELOG.md` / `docs/DESIGN_p053_trading_gateway.md` / `docs/IMPL_p053_trading_gateway.md` / `docs/IMPL_p054_service_layer.md` / `docs/PROGRESS.md` | CHANGELOG 一条；DESIGN_p053 L27/L332/L351/L542 锁口径原位回写；IMPL_p053 L84「崩溃残留手工删锁」回写；IMPL_p054 L404 `create_app(settings=None)` 回写；PROGRESS 台账（Step 9 执行，**零行号漂移**原则同 A-08 批） | 修改（Step 9） |

> **无新增依赖**（`importlib` 标准库）；**无新模块**（除测试文件）；**无数据迁移**；**无 schema 变更**。
> **不改**：`services/config.py`、`services/api_worker.py`、`services/auth.py`、`services/ws_hub.py`、`live/gateway.py`、`live/ledger.py`、`services/trading_worker.py`、`pyproject.toml`、`uv.lock`、历史批次文档（DESIGN_a_07 / IMPL_a_07 / IMPL_a_08 中 `create_app(settings=None...)` 夹具伪代码仅登记 O-7，不回写）。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 验证方式 | 状态 |
|---|---|---|---|
| Python | `requires-python >=3.11`；本机 3.12.11 | pyproject L10 | ✅ E3 |
| 新增三方依赖 | — | 仅 `importlib`（标准库） | N/A |
| mypy CI 目标串 | 含 `live`/`services`，**不含** `tests/` | [.github/workflows/tests.yml L46](../.github/workflows/tests.yml#L46) | ✅ E3 |
| **平台模块类型检查** | **`import msvcrt` / `import fcntl` 直接导入会在 mypy 双平台各报 attr-defined 错**（本机 win32：`fcntl.LOCK_EX/LOCK_NB` 2-3 错；`--platform linux`：`msvcrt.locking/LK_NBLCK` 2 错）→ 改用 **`importlib.import_module`** 平台垫片（返回 `Any`，无 `type: ignore`） | 仓外探针 `%TEMP%\lockprobe\probe_mod.py`：默认平台 **Success 1 file**、`--platform linux` **Success 1 file**、运行时 `acquired_fd 3 / closed_ok` | ✅ E1（Step 5 实测） |
| black | `line-length=100` | pyproject L104-105 | ✅ E3 |
| `_lock_fd` 使用点 | 仅 `L168`（声明）/`L179`（赋值）/`L489`/`L490`（close），置 `None` 无外部依赖（**基线 `b0cdfbd` 行号口径**；落码后 close 漂移至 L505-L512） | `Grep "_lock_fd"`（Step 4 复审实证） | ✅ E3 |
| tests 锁断言 | 全 tests 目录 `.lock` / `_lock_path` / `_lock_fd` / `unlink` = **0 命中** → `close()` 行为变更不破坏既有断言 | Step 4 复审实证 | ✅ E3 |

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── services/
│   └── api.py                                   # C1（+6/−0，实测）
├── live/
│   └── ledger_store.py                          # C2（+25/−7，实测）
├── tests/
│   ├── test_a07_a20_snapshot_equity.py          # C3a（1 处）
│   ├── test_a08_a09_a12_silent_degradation.py   # C3a（4 处）
│   ├── test_p060b_ws_api.py                     # C3a（1 处）
│   └── test_a10_a11_startup_and_lock.py         # C3b（新增，11 例）
├── CHANGELOG.md                                 # C4
└── docs/
    ├── DESIGN_p053_trading_gateway.md           # C4
    ├── IMPL_p053_trading_gateway.md             # C4
    ├── IMPL_p054_service_layer.md               # C4
    └── PROGRESS.md                              # C4
```

### 2.3 调用面与护栏

| 面 | 事实 | 证据 |
|---|---|---|
| `create_app` 生产调用 | 唯一 `api_worker.main`（显式 `settings=settings`，恒不触发 guard） | [api_worker.py L174-L183](../services/api_worker.py#L174-L183) |
| `create_app` 测试调用 | `settings=None` **6 处 / 3 文件**（全部需 C3a） | C-A10-07（RESEARCH §2.1 修正版） |
| 写者构造 | `trading_worker.main` L240 + `scripts/p055_bench_e2e.py` L145 + 测试 | C-A11-06 |
| 读者构造 | `api._load_store` / `api_worker.main` 均 `read_only=True`（不拿锁，零影响） | C-A11-03 |

---

## 3. 文件级落码

### 3.1 `services/api.py`（C1）

```python
# I-1：签名新增（基线 L136-L147，位于 settings 之后）
def create_app(
    *,
    settings: ServiceSettings | None = None,
    allow_insecure_defaults: bool = False,
    store=None,
    ticket_store=None,
    ...
```

```python
# I-2：函数体首条语句（基线 L148 `if bus is not None:` 之前）
    if settings is None and not allow_insecure_defaults:
        raise RuntimeError(
            "ServiceSettings is required: set P054_API_KEY (and other P054_* env vars), "
            "or pass allow_insecure_defaults=True for tests/local only"
        )
```

> `keys` 构造（基线 L177-L192）一字不改：opt-in 路径下公开键行为逐字保留（T-A10-02 回归锁）。

### 3.2 `live/ledger_store.py`（C2）

```python
# I-8：模块导入区（基线 L9-L15，字典序：importlib < json）
import importlib
```

```python
# I-4：__init__ 替换基线 L179 单行
        self._lock_fd = self._acquire_lock()
```

```python
# I-5：新增私有方法（紧随 __init__ 之后、_open_read_only 之前）
    def _acquire_lock(self) -> int:
        """获取写者排他锁（OS 级；进程终止由内核释放，A-11 D3/D4）。

        ``.lock`` 文件保留在磁盘（close 不 unlink，避免删除/重建竞态）；
        锁冲突抛 ``OSError``（与既有第二实例语义一致，D5）。
        """
        fd = os.open(self._lock_path, os.O_CREAT | os.O_RDWR, 0o644)
        try:
            if os.name == "nt":
                msvcrt = importlib.import_module("msvcrt")
                os.lseek(fd, 0, os.SEEK_SET)  # msvcrt 从当前文件位置起锁
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)  # 可超 EOF（R3）
            else:
                fcntl = importlib.import_module("fcntl")
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)  # NFS 需写模式，O_RDWR 满足
        except OSError:
            os.close(fd)
            raise
        return fd
```

> **平台垫片说明（Step 5 细化，DESIGN I-5 示意代码升级）**：`importlib.import_module` 返回 `Any`，规避 mypy 在 win32/linux 双平台对「另一平台模块属性」的 `attr-defined` 报错（§2.1 实测）；语义与直接导入完全等价，运行时零额外开销。不新增 `# type: ignore`。

```python
# I-6：close() 替换基线 L484-L494
    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._conn.close()
        if self._lock_fd is not None:
            os.close(self._lock_fd)  # 关闭 fd 即释放 OS 锁（R2/R7）；.lock 文件保留（D4）
            self._lock_fd = None
```

```python
# I-7：模块 docstring 基线 L3
写者：WAL + ``synchronous=FULL`` + ``BEGIN IMMEDIATE`` + ``.lock`` 单写者（OS 级排他锁，崩溃自动释放）。
```

> 保留「先关连接再释放锁」顺序（原 C-12 语义）；`_lock_path` 声明（L169）不变。
> `read_only=True` 在 L171-L176 提前 return，**不进** `_acquire_lock`（零影响）。

### 3.3 既有测试改造（C3a，6 处）

| # | 文件 | 位置 | 改法 |
|---|---|---|---|
| 1 | `tests/test_a07_a20_snapshot_equity.py` | L98-L99 `_rest_app` | `create_app(settings=None, store=store, market_hub=market_hub)` → 追加 `allow_insecure_defaults=True` |
| 2 | `tests/test_a08_a09_a12_silent_degradation.py` | L182-L184（T-A09-01） | 同一行内追加 `allow_insecure_defaults=True` |
| 3 | 同文件 | L194（T-A09-02） | 追加 |
| 4 | 同文件 | L202-L208（T-A09-03） | 追加 |
| 5 | 同文件 | L256（T-A12-05） | 追加 |
| 6 | `tests/test_p060b_ws_api.py` | L58-L66 `_app` | 追加 |

> 改造后 black 可能重排跨行参数（line-length 100），以 `black .` 结果为准。

### 3.4 新增测试文件（C3b，11 例）

```python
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
```

### 3.5 文档同步（C4，Step 9）

| 目标 | 位置 | 回写要点 |
|---|---|---|
| `CHANGELOG.md` | `[Unreleased]`→`### Changed` 首条 | A-10 fail-fast + opt-in；A-11 OS 锁 + 保留锁文件 + 崩溃自愈；测试/门禁读数；CHECKLIST 链接 |
| `docs/DESIGN_p053_trading_gateway.md` | L27 / L332 / L351 / L542 | `.lock` 描述由「`O_CREAT\|O_EXCL`；已存在拒绝」改为「OS 级排他锁；崩溃自动释放；文件保留」；L351 的 `RuntimeError("ledger already open")` 更正为实际 `OSError` |
| `docs/IMPL_p053_trading_gateway.md` | L84 | 删除「崩溃由 O_EXCL 残留阻断…运维手工删锁」，改为「OS 锁由内核释放，崩溃可自愈」 |
| `docs/IMPL_p054_service_layer.md` | L404 | `create_app(settings=None)` → `create_app(*, settings=..., allow_insecure_defaults=False)`，注明 settings 缺失默认 fail-fast |
| `docs/PROGRESS.md` | §1.4.1 / §3.154 | 三行翻 done + 批次关闭（Step 10） |

---

## 4. 接口与回退点

| 接口 | 变更 | 兼容性 |
|---|---|---|
| `create_app(*, settings=None, allow_insecure_defaults=False, ...)` | 新增关键字参数；`settings=None` 缺省失败 | 行为变更（fail-fast）；生产入口零影响 |
| `SqliteLedgerStore.__init__` | 锁机制替换（`O_EXCL` → OS 排他锁） | 第二实例仍 `OSError`（T4⑤ 兼容）；崩溃残留自愈 |
| `SqliteLedgerStore.close()` | 不再 `unlink` `.lock` | 磁盘行为变更；重开语义不变（T4⑥） |
| `SqliteLedgerStore` 新增私有 `_acquire_lock` | 内部方法 | 不属公开契约 |

**回退点**

| 序 | 动作 | 恢复 |
|---|---|---|
| **R-I1** | 还原 `services/api.py`（I-1/I-2） | A-10 基线（静默公开键） |
| **R-I2** | 还原 `live/ledger_store.py`（I-4..I-8） | A-11 基线（`O_EXCL` + close 删锁） |
| **R-I3** | 还原 3 文件 6 处测试 + 删除新测试文件 | 基线测试面 |
| 整体 | `git checkout b0cdfbd -- services/api.py live/ledger_store.py tests/` + 删除新测试文件 | 完整回退，无依赖/数据/持久化变更 |

---

## 5. 执行序（S0-S4）

| 步 | 动作 | 预期 |
|---|---|---|
| **S0** | 基线核对：`git status` 干净、collect 1863、mypy 169·0、black 361 | 与 §2.1 一致 |
| **S1** | **仅新增** `tests/test_a10_a11_startup_and_lock.py`（C3b） | **5 failed / 6 passed**（见下表）；既有用例不受影响（既有测试尚未改造，仍用旧签名但旧代码兼容） |
| **S2** | 落 C1 + C2（生产代码） | 本批 **11 passed** |
| **S3** | 改 C3a 6 处调用 + `black` | 3 文件全绿；全量绿 |
| **S4** | 门禁 G1-G8 + 回归子集 T-R1..T-R4 | 全绿 |

**S1 红态逐用例预期**

| 用例 | S1 状态 | 原因 |
|---|---|---|
| T-A10-01 | **failed** | 基线零参 `create_app()` 不抛 `RuntimeError` |
| T-A10-02 | **failed** | 基线签名无 `allow_insecure_defaults` → `TypeError` |
| T-A10-03 | passed | 校验器基线存在（回归锁） |
| T-A10-04 | passed | 显式 settings 鉴权基线正确（回归锁） |
| T-A10-05 | passed | 基线 `api_worker.main` 源码不含该参数（回归锁） |
| T-A11-01 | **failed** | 基线 `O_EXCL` → 崩溃残留后 `FileExistsError`（重试 5 次仍失败） |
| T-A11-02 | passed | 基线第二实例 `FileExistsError`（`OSError` 子类，回归锁） |
| T-A11-03 | passed | 基线 close 删锁，重开成功（回归锁） |
| T-A11-04 | passed | 基线 reader 不拿锁（回归锁） |
| T-A11-05 | **failed** | 基线 `O_EXCL` 拒绝预置空锁 |
| T-A11-06 | **failed** | 基线 close 删除 `.lock` |

> 红 **5** / 绿 **6**，与 DESIGN §6 精确一致。

---

## 6. 故障处置（F-1..F-8）

| ID | 症状 | 处置 |
|---|---|---|
| **F-1** | T-A10-01 未抛 `RuntimeError` | 确认 guard 是函数体**第一条语句**且参数名拼写一致 |
| **F-2** | T-A10-02 `TypeError: unexpected keyword` | 确认 I-1 参数名与默认值（`allow_insecure_defaults: bool = False`） |
| **F-3** | T-A11-01 仍 `FileExistsError` | 确认 `__init__` 已改调 `_acquire_lock`，且无残留 `O_EXCL`（grep `O_EXCL`） |
| **F-4** | T-A11-02 未抛 `OSError` | 确认第二实例独立 `os.open`（非复用 fd）+ `LOCK_NB`/`LK_NBLCK`；同进程互斥由 R2/LockFileEx 保证 |
| **F-5** | T-A11-05 失败 | 确认 `os.open` 标志为 `O_CREAT\|O_RDWR`（不含 `O_EXCL`） |
| **F-6** | T-A11-06 失败 | 确认 `close()` 无 `unlink` 且 `.lock` 未被其它路径删除 |
| **F-7** | 全量出现 `settings=None` 未预期 `RuntimeError` | `grep "settings=None"` 复核 C3a 覆盖 6 处（3 文件）；漏一处即补 |
| **F-8** | mypy `attr-defined`（`msvcrt`/`fcntl` 平台属性） | 确认使用 `importlib.import_module` 垫片（§2.1 已双平台实证）；禁止改回直接导入 |

---

## 7. 回归子集（T-R1..T-R4）

| ID | 文件 | 关注点 |
|---|---|---|
| **T-R1** | `tests/test_p053_ledger_store.py`（6 例） | T4⑤ 第二实例 `OSError`、T4⑥ close 后重读、建表幂等 |
| **T-R2** | `tests/test_p054_ledger_store_atomic.py` | 事务/outbox/只读 preflight |
| **T-R3** | `tests/test_p054_api_auth.py`（12 例） | 显式 settings 鉴权零影响 |
| **T-R4** | `tests/test_p054_ws_protocol.py` + `tests/test_p060b_ws_api.py` | WS 协议 + settings=None 夹具（C3a 改造点） |

---

## 8. 门禁目标

| ID | 门禁 | 目标 |
|---|---|---|
| **G1** | `pytest --collect-only -q` | **1874**（1863 + 11） |
| **G2** | 本批定向 `pytest tests/test_a10_a11_startup_and_lock.py -q` | **11 passed** |
| **G3** | 全量 | **1873 passed + 1 skipped** |
| **G4** | mypy（CI 目标串） | **169 files 0** |
| **G5** | black `--check .` | **362** unchanged |
| **G6** | lint-imports | **3 kept, 0 broken** |
| **G7** | `uv lock --check` | exit 0 |
| **G8** | 回归子集 T-R1..T-R4 | 全绿 |

---

## 9. 未决承接（DESIGN §10）

| ID | 落码落点 |
|---|---|
| U-1 / D2 | I-1/I-2（参数名、`RuntimeError`、三要素消息） |
| U-2 / D3 | I-4/I-5/I-8（OS 锁 + importlib 垫片） |
| U-3 / D4 | I-6 + T-A11-06（保留文件） |
| O-6 / R-3 | T-A11-01 `_open_with_retry`（Windows ≤5×0.1s） |
| O-7 | C4 未含历史文档；CHECKLIST 登记（Step 7） |
| G-4 类登记（R-4） | CI 无 Windows；本机实测 + mypy 双平台 `--platform` 实证 |

---

## 10. 复审记录

### 10.1 落码后代码复审（**Step 9 证据**；2026-12-08 执行时误标「Step 6 复审」，订正见 [PROGRESS §3.154](PROGRESS.md)）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| **第 1 轮**（2026-12-08，独立 agent 只读） | C1 api.py（I-1/I-2）+ C2 ledger_store.py（I-4..I-8）+ C3a 6 处 + C3b 11 例 + DESIGN/IMPL 交叉核对 | **PASS**（0 P1 / 0 P2 / 3 P3） | P3 全部登记级不落码；复审员判定**无需第 2 轮** |

**核验要点（全通过）**：guard 为函数体首条语句（api.py L149-L153，早于 L154 `if bus is not None:`）、消息三要素齐备；`keys` 公开键分支（L183-L197）不在 diff hunk 内逐字未动；全仓 grep `allow_insecure_defaults=True` **调用点**仅 4 个测试文件（其余命中为 api.py L152 guard 消息文本与 docs 描述，非调用；RULE-5 P3-2 措辞收紧），生产唯一入口 api_worker L174-183 显式 settings，scripts/ 无漏改；6 处 `settings=None` 全部补 opt-in 无遗漏；I-5 失败路径 `os.close(fd)` + re-raise 无 fd 泄漏，flock/msvcrt 均跨进程互斥（同进程经 T-A11-02 实证）；`os.lseek` 对 msvcrt「自当前位起锁」语义正确；I-6 保留「先关连接再释放锁」，read_only 路径 `_lock_fd` 恒 None，重复 close 幂等；`0o644` Windows 仅读位生效无害；`_CRASH_CHILD` 经 `live/__init__.py` 包 + 纯 stdlib 传递依赖可导入，`os._exit(0)` 崩溃语义成立；IMPL 基线锚点抽查全命中（I-1 L136-L147 / I-4 L179 / I-6 L484-L494）。

**P3 登记**：
- **P3-1** [PROGRESS §1.4.1 L268-269](PROGRESS.md) 状态行「Step 1-2 完成」滞后于 §3.154 → Step 10 DOC5 回写时统一（本批计划内，非遗漏）。
- **P3-2** ledger_store.py L199 `os.lseek(fd, 0, SEEK_SET)` 在新开 fd 上位置恒 0，属防御性冗余 → **保留**（锚定 msvcrt「自当前文件位置起锁」语义，防未来改动破坏）。
- **P3-3** 新测试 L95 `inspect.getsource` 文本断言守护 api_worker.main，若未来把 create_app 调用重构抽出 main 会漏检 → 登记备查（后续可改结构性断言）。

### 10.2 Step 6 实施文档复审（2026-12-08 补做；独立 agent 只读；时序符合 RULE-1——§11 补入后对完稿执行）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| **第 1 轮**（2026-12-08，独立 agent 只读） | IMPL 全文 + SPEC_PROCESS Step 6 六项检查（依赖真实 / **3.11 stdlib 下限** / 签名可实现 / 无虚构 / 兼容性 / 执行序）+ 外部复用 N/A 合法性 | **PASS**（0 P1 / 0 P2 / 1 P3） | **版本核验表 12 行全 ✅**（全部引用 API 引入版本 ≤3.7，无 `Decimal.ulp` 类 3.12+ 隐患；`fcntl`/`msvcrt` 为分平台 stdlib——win32 实测 + POSIX ImportError 为预期 + man7 取证，与 §11 N/A 声明一致）；签名/锚点逐段比对全命中（I-1/I-2↔api L136-153、I-4↔L180、I-5↔L190-208、I-6↔L505-512、I-8↔L9）；**P3-4** §2.1 L38 `_lock_fd` 使用点为基线行号未标注 → **即时补「基线口径」注**（已修）；扫描范围声明：IMPL 全文 + 10 文件 diff + 落码与 C3a 3 文件 + pyproject + tests.yml 逐行核验；RESEARCH/DESIGN 未逐行复审（上游 Step 2/4 已审，非本步对象） |

> 版本核验表全文见复审报告存档（12 行：`requires-python>=3.11` / `importlib.import_module` 3.3 / `os.open`+`O_CREAT|O_RDWR` / `os.lseek`+`SEEK_SET` 3.3 / `msvcrt.locking`+`LK_NBLCK` / `fcntl.flock`+`LOCK_EX|LOCK_NB` / `sqlite3.connect(timeout=)` / `inspect.getsource` / `subprocess.run(capture_output,text,timeout)` 3.7 / `os._exit` / `Path.write_text|write_bytes` 3.4+3.7 / `threading.RLock` / `dataclasses.asdict`——本机 `.venv` 3.12.11 实测 callable + pyproject L10/L150 一致）。

---

## 11. 外部复用声明（v1.8.0 形态）

> 外部复用: **N/A**（理由：零外部依赖引入——`importlib` / `fcntl` / `msvcrt` 均为 Python **分平台标准库**（T1: docs.python.org，requires-python >=3.11 全覆盖，见 §2.1 与 §10.2 版本核验表）；无第三方仓库 / 包 / Fork / Adapter / 外部服务 / 协议级复用。OS 锁语义依据为**手册级取证**（man7 flock(2) / open(2) / Microsoft LockFileEx，[RESEARCH §4](RESEARCH_a_10_a_11_startup_and_lock.md) T1 R1-R7，2026-12-08 实抓），属证据来源而非代码级复用）
