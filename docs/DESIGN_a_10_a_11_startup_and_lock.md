# DESIGN — A-10 + A-11：启动凭据 fail-fast / 账本锁 stale 恢复（Step 3）

> **批次**：A-10 + A-11（P2×2 合批；终审 §6 整改顺序完成后 P2 残差第二组，「服务部署卫生」）
> **日期**：2026-12-08
> **上游**：[RESEARCH](RESEARCH_a_10_a_11_startup_and_lock.md)（Step 2 两轮复审闭环：第 1 轮 **FAIL 1 P1**/3 P2/6 P3 → 全落回 → 第 2 轮 **PASS** 0/0/0，见 §10）
> **下游**：[IMPL](IMPL_a_10_a_11_startup_and_lock.md)（Step 5 已创建）→ [CHECKLIST](CHECKLIST_a_10_a_11_startup_and_lock.md)（Step 7 已创建）
> **基线**：`b0cdfbd`；collect **1863** / mypy **169·0** / black **361** / lint **3 kept** / `uv lock --check` exit 0 / 全量 1862+1（CI run `48031860247`）
> **状态**：Step 3-8 完成（D1-D6 定稿 + 第 1 轮复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/2 P3 全处置、红态预测 11/11 实证成立；**Step 5 落码细化**：新增 **I-8** `importlib` 平台垫片——直接 `import msvcrt/fcntl` 会使 mypy 双平台各报 `attr-defined`，垫片后 win32 与 `--platform linux` 均 `Success`，见 §3.2/§11；**Step 7 CHECKLIST 70 条**；**Step 8 一致性复审两轮 PASS（1 P2+2 P3 全处置）**，见 §11/§1 实测行数）；批次落码 = **Step 9 内容提前执行**、**Step 6 已补做**（IMPL §10.2 PASS，步次误标订正见 [PROGRESS §3.154](PROGRESS.md)）；**批次关闭**：feat `3a4398d` + CI run `48063776487` 五 job 全绿。

---

## 1. 结论先行与变更清单

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `services/api.py` | `create_app` 新增 `allow_insecure_defaults: bool = False`；函数首部 guard：`settings is None and not allow_insecure_defaults → RuntimeError`（D1/D2） | 修改（+6/−0，落码实测） |
| **C2** | `live/ledger_store.py` | 写者锁由「`O_CREAT\|O_EXCL` 文件存在性」改为「OS 级非阻塞排他锁」（`_acquire_lock`，POSIX `fcntl.flock` / Windows `msvcrt.locking`，均经 `importlib` 平台垫片）；`close()` 释放锁且**保留** `.lock` 文件（D3/D4/D5） | 修改（+25/−7，落码实测） |
| **C3** | `tests/` | 6 处 `settings=None` 调用补 `allow_insecure_defaults=True`（`test_a07_a20` L99 / `test_a08_a09_a12` L182·L194·L202·L256 / `test_p060b_ws_api` L58）；新增 `tests/test_a10_a11_startup_and_lock.py` **11 例**（T-A10-01..05 / T-A11-01..06） | 修改（3 文件 6 处）+ 新增 |
| **C4** | `CHANGELOG.md` / `docs/DESIGN_p053_trading_gateway.md` / `docs/IMPL_p053_trading_gateway.md` / `docs/IMPL_p054_service_layer.md` / `docs/PROGRESS.md` | CHANGELOG 一条；DESIGN_p053 L27/L332/L351/L542 锁口径回写；IMPL_p053 L84「崩溃残留手工删锁」表述回写；IMPL_p054 L404 `create_app(settings=None)` 签名口径回写；PROGRESS 台账（Step 9 执行） | 修改（Step 9） |

> **无新增依赖**（`fcntl`/`msvcrt` 标准库，按平台分支）、**无新模块**（除测试文件）、**无数据迁移**、**无 schema 变更**。
> **不改**：`services/config.py`（校验器与 `ServiceSettings` 字段零改动）、`services/api_worker.py`（生产入口零改动，静态护栏锁定）、`services/auth.py`、`services/ws_hub.py`、`live/gateway.py`、`live/ledger.py`、`services/trading_worker.py`、`pyproject.toml`、`uv.lock`。

---

## 2. 裁决记录（承接 RESEARCH §6 D1-D6）

| ID | 决策 | 裁决 | 理由 |
|---|---|---|---|
| **D1** | A-10 修复形态 | **M-A10-A**（fail-fast + 显式 opt-in 参数） | 零生产影响（生产入口始终显式 settings）；零参 `--factory` 启动立即失败；改动面最小（1 参数 + 6 测试）；M-A10-B（settings 必填）churn 大且失去无鉴权夹具；M-A10-C（env opt-in）隐式且易误设 |
| **D2** | opt-in 命名 / 异常 / 消息 | `allow_insecure_defaults: bool = False`；异常 **`RuntimeError`**；消息含 `ServiceSettings` / `P054_API_KEY` / `allow_insecure_defaults` 三要素 | `RuntimeError` 与既有 `StoreReadOnlyError`/`SystemExit` 语义区分清晰（配置缺失 ≠ 权限错误）；参数命名直述风险（insecure） |
| **D3** | A-11 机制 | **M-A11-B**（OS 级非阻塞排他锁） | 崩溃即自愈（R2/R7）；无 PID 存活探测（Windows `os.kill(pid,0)` 不可用，R4）；无 PID 复用误判；复审实证：同进程第二 fd `msvcrt.locking` → `OSError errno=13`、0 字节文件锁 1 字节超 EOF 实测 OK |
| **D4** | `.lock` 生命周期 | **`close()` 保留文件、仅释放锁**（不再 `unlink`） | 避免「unlink 后另一进程重建 → 新旧 inode 双锁并存」经典竞态；文件存在不再等价「被占用」（文档口径同步 C4） |
| **D5** | 锁冲突异常 | **保持 `OSError`**（不新增异常类型） | 既有 T4⑤ `pytest.raises(OSError)` 逐字兼容（`BlockingIOError` 为 `OSError` 子类；`msvcrt` 抛 `OSError`）；调用方无需迁移 |
| **D6** | 旧 0 字节 stale 锁兼容 | **天然覆盖**：新版不再检查文件存在性，旧残留文件直接加锁成功 | 升级路径零人工；**但**旧版**存活**写者（旧机制无 OS 锁）与新版可同时加锁 → 见 R-1 部署前提 |

---

## 3. 落码设计

### 3.1 `services/api.py`（C1）

#### I-1 签名新增参数（基线 L136-L147）

```python
def create_app(
    *,
    settings: ServiceSettings | None = None,
    allow_insecure_defaults: bool = False,
    store=None,
    ...
```

#### I-2 函数首部 guard（基线 L148 `if bus is not None:` 之前）

```python
    if settings is None and not allow_insecure_defaults:
        raise RuntimeError(
            "ServiceSettings is required: set P054_API_KEY (and other P054_* env vars), "
            "or pass allow_insecure_defaults=True for tests/local only"
        )
```

> 必须是函数体**第一条语句**：确保包括 `bus is not None` 分支在内的所有路径先失败，杜绝「先建 lifespan 再报错」的部分初始化。
> I-3 无：`keys` 构造（基线 L177-L192）在 opt-in 路径下**逐字不变**（公开常量继续作为测试/本地夹具）。

### 3.2 `live/ledger_store.py`（C2）

#### I-4 `__init__` 锁获取（替换基线 L179）

```python
        self._lock_fd = self._acquire_lock()
```

#### I-8 模块导入（基线 L9-L15 字典序）

```python
import importlib
```

> **Step 5 细化**：平台模块用 `importlib.import_module("msvcrt"|"fcntl")` 获取（返回 `Any`），而非直接 `import`——直接导入会使 mypy 在 win32 与 linux **双平台各报 `attr-defined`**（本机实测：win32 下 `fcntl.LOCK_EX/LOCK_NB`、`--platform linux` 下 `msvcrt.locking/LK_NBLCK`）；垫片后两平台均 `Success`，且不新增 `# type: ignore`。

#### I-5 新增 `_acquire_lock`（紧随 `__init__` 之后）

```python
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

#### I-6 `close()` 释放锁（替换基线 L484-L494）

```python
    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._conn.close()
        if self._lock_fd is not None:
            os.close(self._lock_fd)  # 关闭 fd 即释放 OS 锁（R2/R7）；.lock 文件保留（D4）
            self._lock_fd = None
```

> 保留「先关连接再释放锁」顺序（原 C-12 语义）：连接仍活时第二实例不可能抢到锁。
> **显式 unlock 省略取舍（复审 P3-1）**：仅 `os.close(fd)` 不做显式 unlock——close 即释放锁（R2/R7，复审 I-5-lock-sim step4 实证），崩溃路径由 R-3 重试覆盖。
> `_lock_path` / `_lock_fd` 声明（基线 L168-L169）不变。

#### I-7 模块 docstring 一行补充（基线 L3）

`写者：WAL + ``synchronous=FULL`` + ``BEGIN IMMEDIATE`` + ``.lock`` 单写者。` → 追加「（OS 级排他锁，崩溃自动释放）」。

### 3.3 落码位置清单

| ID | 文件 | 基线位置 | 动作 |
|---|---|---|---|
| **I-1** | `services/api.py` | L136-L147（签名） | +`allow_insecure_defaults: bool = False` |
| **I-2** | `services/api.py` | L148 前 | +guard（5 行，落码后 L149-L153） |
| **I-4** | `live/ledger_store.py` | L179 | 替换为 `self._lock_fd = self._acquire_lock()` |
| **I-5** | `live/ledger_store.py` | `__init__` 后 | +`_acquire_lock`（约 18 行） |
| **I-6** | `live/ledger_store.py` | L484-L494 | `close()` 去 `unlink`、置空 fd |
| **I-7** | `live/ledger_store.py` | L3 | docstring 补注 |
| **I-8** | `live/ledger_store.py` | L9-L15 | +`import importlib`（平台垫片，Step 5 细化） |

---

## 4. 接口与契约变更（对外可见）

| 面 | 变更 | 兼容性 |
|---|---|---|
| `create_app(...)` 签名 | +`allow_insecure_defaults: bool = False` | 增量参数；**行为变更**：`settings=None` 且未 opt-in → `RuntimeError`（原静默用公开键） |
| `SqliteLedgerStore` 写者锁 | `.lock` 从「存在性判定」改为 OS 排他锁 | 第二实例仍抛 `OSError`（T4⑤ 兼容）；**行为变更**：崩溃残留后重启自动成功（原 `FileExistsError` 阻断） |
| `.lock` 文件生命周期 | `close()` 后文件**保留**（原删除） | 磁盘可见行为变更：文件存在 ≠ 锁被持有 |
| 旧版 0 字节残留锁 | 新版直接加锁成功 | 自动接管（D6）；旧版**存活**写者见 R-1 |
| 锁冲突异常类型 | 保持 `OSError`（平台原始异常，不包装） | 完全兼容 |

---

## 5. 时序/数据流

**A-11 崩溃 → 重启（单写者）**

```
t0 writer.__init__ → _acquire_lock: os.open(O_CREAT|O_RDWR) → flock/LK_NBLCK OK → _lock_fd
t1 进程崩溃（SIGKILL / os._exit / 断电）→ 内核关闭 fd → 锁自动释放（.lock 文件留存）
t2 重启 writer → open 成功（无 EEXIST 判定）→ 加锁 OK → 正常启动（零人工干预）
t3 并发第二写者 → LOCK_NB 失败 → OSError → 拒绝启动（单写者语义不变）
t4 正常 close → conn.close() → os.close(fd)（释放锁）→ .lock 文件保留
```

**A-10 启动三态**

```
t0 uvicorn --factory services.api:create_app（零参）→ settings None & not opt-in → RuntimeError（fail-fast，进程不起）
t1 api_worker.main → ServiceSettings.from_env()（缺 P054_API_KEY 先行 ValidationError）→ create_app(settings=...) 正常
t2 测试 → create_app(settings=None, allow_insecure_defaults=True) → 公开键（既有行为逐字保留）
```

---

## 6. 测试设计（11 例 + 回归）

| ID | 构造 | 断言 |
|---|---|---|
| **T-A10-01** | `create_app()`（零参） | `RuntimeError`；消息含 `P054_API_KEY` 与 `allow_insecure_defaults` |
| **T-A10-02** | `create_app(settings=None, allow_insecure_defaults=True)` + `TestClient` | 无键 `POST /api/ws-ticket` 401；`reader-key-000000` → 200；`admin-key-0000000` → `POST /api/admin/broadcast-pause` 200；reader 调 admin → 403（**回归锁**：公开键行为不变） |
| **T-A10-03** | `ServiceSettings(api_key=SecretStr("short"))` | `ValidationError`（**回归锁**：校验器不放松） |
| **T-A10-04** | 显式 `ServiceSettings(api_key=READER)` + `create_app(settings=...)` | 错键 401 / 正确键 200（**回归锁**） |
| **T-A10-05** | AST/源码断言 `inspect.getsource(api_worker.main)` | 不含 `allow_insecure_defaults`（生产入口防误开） |
| **T-A11-01** | 子进程打开 writer 后 `os._exit(0)`；父进程重开同路径 | 打开成功；Windows 下带 **5×0.1s** 有限重试（R-3；Step 5 IMPL 细化自「≤3 次」，RULE-5 P2-1 同步）；POSIX 直接成功 |
| **T-A11-02** | 两个活跃 writer（同进程） | 第二实例 `OSError`（**回归锁**，T4⑤） |
| **T-A11-03** | `close()` 后重开并读回 | entries/orders 一致（**回归锁**，T4⑥） |
| **T-A11-04** | 活跃 writer 存在时 `read_only=True` | 打开成功（**回归锁**，E2 P2c） |
| **T-A11-05** | 预置 0 字节 `.lock`（旧版残留）→ writer | 打开成功（D6 升级兼容） |
| **T-A11-06** | `close()` 后 `.lock` 存在性 | **存在**（D4 保留）；再次打开成功（锁已释放） |

**S1 红态预测**（仅写测试、未落 C1/C2）：红 **5**（T-A10-01 无异常 / T-A10-02 `TypeError` 未知参数 / T-A11-01 仍 `FileExistsError` / T-A11-05 仍 `FileExistsError` / T-A11-06 close 后文件不存在）；绿 **6**（T-A10-03/04/05、T-A11-02/03/04 为基线行为）。

**回归子集**（T-R1..T-R4）：`test_p053_ledger_store.py`（6）/ `test_p054_ledger_store_atomic.py` / `test_p054_api_auth.py` + `test_p054_ws_protocol.py`（A-10 显式 settings 不受影响）/ `test_p060b_ws_api.py`（夹具已 opt-in）。

---

## 7. 风险

| ID | 风险 | 处置 |
|---|---|---|
| **R-1** | **滚动升级双写者**：旧版存活写者（旧机制只有文件存在性、无 OS 锁）+ 新版启动 → 两者同时加锁成功 → 双写 SQLite | 部署前提：**先停旧写者再启新版本**（`P054_WORKERS=1` 单机 stop-then-start 惯例）；C4 文档同步明示；登记 O-1 |
| **R-2** | NFS/网络文件系统上字节锁语义不可靠（R1/R2 同类前提） | 账本目录须本地磁盘（WAL 前提已隐含）；C4 文档明示；登记 O-2 |
| **R-3** | Windows OS 解锁时机依赖系统资源（R7）：崩溃后**立即**重启可能瞬时失败 | T-A11-01 带 **5×0.1s** 有限重试（仅 Windows；IMPL 细化值）；生产重启脚本建议退避；登记 O-3 |
| **R-4** | Windows 平台分支（`msvcrt` 路径）不在 CI（Ubuntu）覆盖；且为**仓内 live/ 层首例平台分支**（`os.name=="nt"` 无生产先例，复审 P3-2） | 本机 Windows 实测（复审实证：第二 fd `errno=13`、0 字节锁超 EOF OK、I-5-lock-sim 5 步全 OK）+ 分支仅 4 行；IMPL 落码后实测 mypy/black 门禁；登记为 CI 盲区 |
| **R-5** | `settings=None` 现在 fail-fast，可能打断未登记的调用面（脚本/文档示例） | E3 穷举：仅 6 处测试（3 文件）+ docs 伪代码（O-7）；测试全改，docs 由 C4 同步 |
| **R-6** | `.lock` 文件保留易被误读为「仍被占用」 | C4 文档口径（DESIGN_p053/IMPL_p053）改为「文件存在 ≠ 锁被持有；锁由 OS 持有」 |

---

## 8. 门禁目标

| 项 | 基线 | 目标 |
|---|---|---|
| collect | 1863 | **1874**（+11） |
| 全量 | 1862 passed + 1 skipped | **1873 passed + 1 skipped** |
| 本批定向 | — | **11 passed** |
| 回归子集（T-R1..T-R4） | — | 全绿（P-053 6 + atomic + api_auth + ws_protocol + p060b） |
| mypy | 169 files 0 | **169·0**（CI 目标串含 `services`/`live`） |
| black | 361 | **362** |
| lint-imports | 3 kept | 不变 |
| `uv lock --check` | exit 0 | 不变 |

---

## 9. 回退点

| 序 | 回退动作 | 恢复到 |
|---|---|---|
| **R-I1** | 还原 `services/api.py`（I-1/I-2） | A-10 基线：`settings=None` 静默公开键 |
| **R-I2** | 还原 `live/ledger_store.py`（I-4..I-7） | A-11 基线：`O_EXCL` 存在性锁 + close 删锁 |
| **R-I3** | 还原 3 文件 6 处测试调用 + 删除新测试文件 | 基线测试面 |
| 整体 | `git checkout b0cdfbd -- services/api.py live/ledger_store.py tests/` + 删除 `tests/test_a10_a11_startup_and_lock.py` | 完整回退，无依赖/数据/持久化格式变更 |

---

## 10. 未决承接（RESEARCH §9 → 本设计）

| ID | 裁决结果 / 处置 |
|---|---|
| **U-1** opt-in 命名/异常/消息 | **定稿**：`allow_insecure_defaults=False` + `RuntimeError` + 三要素消息（D2）→ I-1/I-2 |
| **U-2** A-11 机制 | **定稿**：M-A11-B OS 级排他锁（D3）→ I-4/I-5 |
| **U-3** `.lock` 生命周期 | **定稿**：保留文件、仅释放锁（D4）→ I-6 + T-A11-06 |
| **O-1** PID 复用 | 不适用（未选 M-A11-A）；滚动升级另见 R-1 |
| **O-2** NFS 语义 | R-2 登记：账本目录须本地磁盘 |
| **O-3** 旧 0 字节锁 | 自动兼容（D6 / T-A11-05） |
| **O-4** reader `_preflight` 文案 | 本批不改（零 diff） |
| **O-5** 测试公开键常量 | 保留作 opt-in 夹具（3 文件） |
| **O-6** Windows 解锁时机 | R-3 + T-A11-01 重试护栏 |
| **O-7** docs 伪代码 | C4 文档同步清单（Step 9）：DESIGN_a_07 L440 / IMPL_a_07 L485 / **IMPL_a_08 L311·L317·L396·L397**（复审 P2-1 更正：补 L396/F-4、含省略 settings 的调用）——口径为 `create_app(settings=None` **或省略 settings**`)` 的夹具/行为描述 |

---

## 11. 变更记录

| 日期 | 内容 |
|---|---|
| 2026-12-08 | Step 3 初稿：D1-D6 定稿（A-10 fail-fast + opt-in；A-11 OS 排他锁 + 保留锁文件；异常/兼容裁决）+ I-1..I-7 落码位置 + 契约变更 5 项 + 11 例测试设计 + S1 红态预测（5 红/6 绿）+ R-1..R-6 + 门禁目标 + 回退点 R-I1..R-I3 + U/O 全承接 |
| 2026-12-08 | Step 4 复审闭环（独立 agent 只读，第 1 轮 **PASS-WITH-COMMENTS 0 P1/1 P2/2 P3**，无需第 2 轮）：红态预测 **11/11 实证成立**（实测 10 + 引证 1，含 I-5-lock-sim 附加 5 步全 OK：同进程第二 fd `errno=13` 互斥 / close 即释放锁 / 保留文件可再加锁）；**P2-1** O-7 锚点更正 IMPL_a_08 **L311·L317·L396·L397**（补 L396/F-4、口径含省略 settings——上游 RESEARCH §9 O-7 同步）；**P3-1** I-6 补显式 unlock 省略取舍注；**P3-2** R-4 补仓内首例平台分支提示。锚点抽查 20 处、tests 零 `.lock`/`unlink` 断言（I-6 不破坏既有测试）均实证 |
| 2026-12-08 | **Step 5 落码细化**：新增 **I-8**（`import importlib`）+ I-5 平台模块改 `importlib.import_module` 垫片——直接 `import msvcrt/fcntl` 经实测在 mypy **win32 与 `--platform linux` 双平台各报 `attr-defined`**（win32 下 `fcntl.LOCK_EX/LOCK_NB`；linux 下 `msvcrt.locking/LK_NBLCK`），垫片后两平台均 `Success` 且零 `type: ignore`。C2 行数估算 +22/−2 → **+25/−3**（Step 6 实测 **+25/−7**，Step 8 回写） |
| 2026-12-08 | **Step 8 一致性复审**（详见 [CHECKLIST §10](CHECKLIST_a_10_a_11_startup_and_lock.md)）：第 1 轮 **PASS-WITH-COMMENTS**（0 P1/1 P2/2 P3）——**P2-1** ledger_store 实测 numstat **+25/−7**（原记 +26/−6，总数 32 不变系拆分笔误）→ CHECKLIST R7 + PROGRESS 修正；**P3-1** C1/C2 估算值回写实测（+6/−0 / +25/−7，本表 §1 同步）；**P3-2** I-2 实为 5 行（L149-L153）、`_acquire_lock` 方法体 L190-L208、test_p060b L58-L66 → 三处行号修正。第 2 轮机械判据落位核验 PASS（`grep` 六判据全清零） |
| 2026-12-08 | **Step 10 RULE-5 复审**（详见 [CHECKLIST §12](CHECKLIST_a_10_a_11_startup_and_lock.md)）：**P2-1** T-A11-01/R-3 重试次数「≤3」与落码 **5×0.1s** 不一致（IMPL 细化未回写，Step 8 漏检）→ §6/§7 两处同步；P3-3 DESIGN_p053 L351 `check_same_thread` 基线既有不准登记 O-8（非本批引入，不扩围） |
