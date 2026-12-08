# RESEARCH — A-10 + A-11：启动凭据 fail-fast / 账本锁 stale 恢复（Step 1）

> **批次**：A-10 + A-11（P2×2 合批；终审 §6 整改顺序完成后 P2 残差第二组，「服务部署卫生」）
> **日期**：2026-12-08
> **状态**：**Step 1-2 完成**（E3 + E2 探针 **9/9** + T1 七条取证；Step 2 两轮异构复审闭环：第 1 轮 **FAIL 1 P1**/3 P2/6 P3 → 全部落回 → 第 2 轮落位核验 **PASS** 0/0/0，见 §10）；未写任何业务代码、未提交；可进 Step 3。
> **下游**：[DESIGN](DESIGN_a_10_a_11_startup_and_lock.md)（Step 3，已创建；D1-D6 定稿）
> **基线**：`b0cdfbd`（A-08+A-09+A-12 关闭提交，工作树干净）；collect **1863**（5.22s）；mypy **169 files 0**；black **361**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；全量读数取上批 CI run `48031860247` **1862 passed + 1 skipped**。
> **档案位**：T1（服务启动配置面 + 本地持久化锁面）。

---

## 0. 结论（先行）

1. **两缺陷均 E2 复现**（§3，探针 `%TEMP%\a10_a11_probe\probe.py`，**9/9 断言 OK**）：
   - **A-10**：`create_app()` 零参调用成功构建，安装 **17 位公开常量** `reader-key-000000` / `admin-key-0000000`；公开 reader 键可换取 `POST /api/ws-ticket` 200 与 `GET /api/snapshot` 200，公开 admin 键可调用 `POST /api/admin/broadcast-pause` 200；`ServiceSettings` 的 ≥16 位校验器**真实存在**但默认值路径完全绕过（短键 `"short"` 仍 `ValidationError`）。
   - **A-11**：写者 `.lock` 为 **0 字节**（无 PID/时间信息）；子进程 `os._exit(0)` 模拟崩溃后锁残留，重启写者抛 `FileExistsError: [Errno 17] File exists`，无 stale 提示、无自动恢复；`read_only` 读者不受影响；手工删除锁后可重开；正常 `close()` 删锁。
2. **A-10 事实修正（承接复核 §3 A-10）**：缺陷不是「admin 默认 15 位低于 16 位校验」，而是**两个 17 位公开常量在 `settings=None` 时被安装为 READER/ADMIN 角色**，校验器只作用于显式 `ServiceSettings`。
3. **A-10 暴露面精确定位**：标准生产入口 `api_worker.main` 强制 `ServiceSettings.from_env()`（`api_key` 为必填字段，缺 `P054_API_KEY` 即 pydantic `ValidationError`）→ **生产主路径安全**；但 `create_app` 是**零参可调工厂**（uvicorn `--factory` 官方支持的调用形态），任何以工厂方式启动的路径（误部署、脚本、`uvicorn --factory services.api:create_app`）都会拿到公开凭据；另 **6 处测试调用（3 文件）**依赖 `settings=None`。
4. **A-11 事实**：锁由 `os.open(..., O_CREAT | O_EXCL | O_WRONLY)` 创建（[ledger_store.py L179](../live/ledger_store.py#L179)），fd 不做任何写入 → 零内容；崩溃/强杀（未走 `close()`）后残留即阻塞重启。正常关停路径完整：`trading_worker.shutdown` → `gateway.shutdown()` → `store.close()`（[gateway.py L185-L189](../live/gateway.py#L185-L189)）→ 删锁；因此缺陷精确限定为**异常终止残留**，不是「每次关停都残留」。
5. **跨平台约束（Step 3 裁决关键，§4）**：
   - Windows 上 `os.kill(pid, 0)` **不可**用作存活探测——官方文档：非 `CTRL_C_EVENT/CTRL_BREAK_EVENT` 的 `sig` 会「cause the process to be unconditionally killed by the TerminateProcess API」；且 `sig=0` 即 `CTRL_C_EVENT` 走控制台事件路径（引文不含），实证死 PID `kill(pid,0)` 亦静默成功（R4）；
   - 纯 PID 判定受 **PID 复用**影响（需启动时间比对，跨平台实现代价高）；
   - `O_EXCL` 在 **NFS** 上存在竞态（man7 open(2) 明文）；
   - **OS 级字节锁在进程终止时由内核自动释放**（man7 flock(2)「released ... when all such file descriptors have been closed」+ Microsoft LockFileEx「If a process terminates with a portion of a file locked ... the locks are unlocked by the operating system」），**天然无 stale 残留**。
6. **推荐路线**（§5）：A-10 → **M-A10-A**（`settings=None` 默认 fail-fast，显式 `allow_insecure_defaults=True` 仅供测试/本地；改动 1 个签名参数 + 6 处测试（3 文件））；A-11 → **M-A11-B**（OS 级非阻塞独占锁替代「文件存在」判定，保留 `.lock` 文件名与第二实例 `OSError` 语义；崩溃后内核已释放锁 → 重启自动成功，无需任何接管逻辑）。备选 M-A11-A（PID + 启动时间 + stale 接管）因 Windows 存活探测与 PID 复用问题降为次选；M-A11-C（仅错误提示）与 M-A11-D（SQLite 行锁）否决。
7. **合批理由**：同属「服务启动/恢复卫生」；文件面 `services/api.py`（+config/测试）与 `live/ledger_store.py`（+trading 关停路径）零重合；单批一次 E2 覆盖「启动凭据」与「崩溃恢复」两态，归因清晰。
8. **门禁影响可预估**：新增 1 个测试文件（约 **11 例**）；collect **1863 → 1874±1**；全量同幅；mypy 仍 **169·0**（`services/`、`live/` 均在 CI 目标串）；black **361 → 362**；lint-imports / lock 不变；零新增依赖（仅 stdlib：`fcntl`/`msvcrt`/`ctypes` 按平台分支）。

---

## 1. 背景与范围

- **来源**：[终审 §2 确认表](REVIEW_framework_audit_final_2026-12-04.md#L46-L50)（A-10/A-11 均「确认」维持 P2）；[复核 §3 A-10/A-11](REVIEW_framework_audit_recheck_2026-12-04.md#L135-L149)（A-10 修正长度事实；A-11 建议「锁文件写 PID+启动时间，stale 检测后告警接管；或改用 OS 文件锁」）；PROGRESS §1.4.1 L268/L269（P2-6/P2-7，本批立项前 pending）。
- **A-10 范围**：`create_app(settings=None)` 的默认凭据语义（fail-fast 或显式 opt-in）；不改 `KeySet`/`_auth`/角色模型、不改 ticket/限流、不改生产入口 `api_worker.main` 的 `from_env()` 装配。
- **A-11 范围**：写者单实例锁的 stale 恢复语义与实现机制；不改 WAL/`synchronous=FULL`/`BEGIN IMMEDIATE`、不改读者 `mode=ro` 路径与 `_preflight`、不改 `Ledger`/`TradingGateway` 事务语义。
- **非目标**：`P054_WORKERS=1` 约束不变；不引入 `psutil`/`filelock` 等第三方依赖；不做分布式锁（单机单写者模型不变）；不改 `.lock` 文件名与位置（`<db>.lock`）；不覆盖 Web UI / 真实 CTP。
- **证据级别标注**：缺陷事实 = **E3 静态读码**（行号绑定 `b0cdfbd`）+ 本批 **E2 探针**（§3）；外部事实 R1-R7 = **T1 官方一手**（§4，2026-12-08 实抓）。

---

## 2. 代码事实（E3，行号基于 HEAD `b0cdfbd`）

### 2.1 A-10 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A10-01** | `create_app(*, settings: ServiceSettings \| None = None, ...)`——`settings` 可省略，且是零参可调工厂 | [api.py L136-L147](../services/api.py#L136-L147) |
| **C-A10-02** | `settings is None` 时安装**公开字面量**：reader `"reader-key-000000"`、admin `"admin-key-0000000"`、operator `""`（空 → `role_for` 恒不匹配）；两者均 **17 位** | [api.py L177-L192](../services/api.py#L177-L192) |
| **C-A10-03** | `ServiceSettings.api_key` 为**必填**；`_key_length` 校验 ≥16 位，仅作用于显式构造的 `api_key/operator_api_key/admin_api_key`——默认字面量不经过该路径 | [config.py L62-L67](../services/config.py#L62-L67)、[L86-L91](../services/config.py#L86-L91) |
| **C-A10-04** | 标准生产入口：`ServiceSettings.from_env()`（缺 `P054_API_KEY` → `ValidationError`）→ `SqliteLedgerStore(read_only=True)` → `create_app(settings=settings, ...)` → TLS 缺失 `SystemExit`（既有 fail-fast 先例） | [api_worker.py L158-L193](../services/api_worker.py#L158-L193) |
| **C-A10-05** | 鉴权事实：`KeySet.role_for` 常数时间比较、空键不匹配；`_auth` 401/403/429 语义；无「默认凭据」告警/计数/日志（`services/api.py` 无 logging 导入） | [auth.py L22-L43](../services/auth.py#L22-L43)、[api.py L202-L217](../services/api.py#L202-L217) |
| **C-A10-06** | 全仓**无**模块级 `app = create_app()`、无 `services.api:app` 启动串——零参路径只能经由 `--factory` 或直接调用（grep 限代码文件 `*.py`；docs 引文不计，复审 P3-1） | `Grep "^app = create_app|services\.api:app"`（`*.py`）= 0 |
| **C-A10-07** | 依赖 `settings=None` 的测试调用 **6 处 / 3 文件**：`test_a07_a20_snapshot_equity._rest_app`（L99）、`test_a08_a09_a12`（L182/L194/L202/L256）、`test_p060b_ws_api._app`（L58-L59，复审 P1-1 补计）；其余 API 测试均显式 `ServiceSettings(api_key=...)` | [test_a07_a20 L98-L99](../tests/test_a07_a20_snapshot_equity.py#L98-L99)、[test_a08 L179-L184](../tests/test_a08_a09_a12_silent_degradation.py#L179-L184)、[test_p060b_ws_api L58-L67](../tests/test_p060b_ws_api.py#L58-L67) |

### 2.2 A-11 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A11-01** | 写者锁 = `os.open(<db>.lock, O_CREAT \| O_EXCL \| O_WRONLY)`；fd 保存于 `_lock_fd`，**创建后不写入任何内容**（E2 P2a：size=0） | [ledger_store.py L157-L187](../live/ledger_store.py#L157-L187)（L179） |
| **C-A11-02** | `close()`：`_conn.close()` → `os.close(_lock_fd)` → `os.unlink(lock)`（`FileNotFoundError` 吞掉）；先关连接再删锁（P-053 C-12） | [ledger_store.py L484-L494](../live/ledger_store.py#L484-L494) |
| **C-A11-03** | 读者 `read_only=True` 完全不拿锁：`mode=ro` + `query_only=ON` + `_preflight`（outbox 表存在 + `journal_mode=wal` + seq 可读）；stale 锁不影响读者 | [L171-L176](../live/ledger_store.py#L171-L176)、[L191-L222](../live/ledger_store.py#L191-L222) |
| **C-A11-04** | 正常关停删锁链路：`trading_worker.shutdown` → `gateway.shutdown()` → `store.close()`（`finally`）；崩溃/强杀/未捕获 `os._exit` 不走该链 → 残留 | [trading_worker.py L207-L224](../services/trading_worker.py#L207-L224)、[gateway.py L185-L189](../live/gateway.py#L185-L189) |
| **C-A11-05** | 既有护栏：第二实例抛 `OSError`（T4 ⑤，I8）；close 后重开可读回 entries/orders（T4 ⑥）；无任何 stale 检测/接管/告警 | [test_p053_ledger_store.py L84-L107](../tests/test_p053_ledger_store.py#L84-L107)；`Grep "stale"` in `live/` = 0 |
| **C-A11-06** | 写者构造点：生产 `trading_worker.main`（L240）；基准脚本 `scripts/p055_bench_e2e.py`（L145）；其余为测试 | [trading_worker.py L239-L240](../services/trading_worker.py#L239-L240)、[p055_bench_e2e.py L145](../scripts/p055_bench_e2e.py#L145) |

### 2.3 调用/生产/消费链

| 环节 | 事实 | 证据 |
|---|---|---|
| A-10 生产 | `api_worker.main` 单点装配，显式 settings；零参工厂无生产调用方，但被 `--factory` 形态覆盖 | C-A10-04 / C-A10-06 |
| A-10 测试 | 6 处 `settings=None`（3 文件）；显式键常量（17 位）在 3 个文件复用 | C-A10-07 |
| A-11 生产 | 单写者（P054_WORKERS=1 + `.lock`）；崩溃后无自愈 → 人工 `rm` 才能重启 | C-A11-01/04 |
| A-11 读者 | api 进程独立 `read_only=True`，stale 锁零影响 | C-A11-03 |

---

## 3. E2 探针（`%TEMP%\a10_a11_probe\probe.py`，仓库外，9/9 OK）

| ID | 断言 | 实测 |
|---|---|---|
| **P1a** | 零参 `create_app()` 构建 + 安装公开键 | `reader='reader-key-000000'(17) admin='admin-key-0000000'(17)` |
| **P1b** | 公开键真实授予角色 | `nokey=401 reader_ws_ticket=200 reader_to_admin=403 admin_pause=200 reader_snapshot=200` |
| **P1c** | 校验器存在但被默认值绕过 | `short_key=ValidationError 17len_key=accepted` |
| **P1d** | 零参工厂可达（`--factory` 形态） | `signature=(*, settings: 'ServiceSettings \| None' = None, ...)` |
| **P2a** | 锁文件零内容 | `exists=True size=0` |
| **P2b** | 崩溃残留阻塞重启 | `child_exit=0 lock_left=True restart=FileExistsError: [Errno 17] File exists` |
| **P2c** | 读者不受影响 | `read_only opened despite stale .lock` |
| **P2d** | 手工删锁可恢复；正常 close 删锁 | `reopened=True lock_after_close_exists=False` |
| **P2e** | 正常关停删锁 | `lock1_exists=False` |

> 探针只读仓库（仅创建 `%TEMP%` 临时库），退出码 0；复现命令见 §8。探针临时目录（`%TEMP%\a11_probe_*`）与复审新增实证脚本（`oskill_probe*.py`）不自动清理——残留仅影响 `%TEMP%`（仓库外，复审 P3-3 登记）。

---

## 4. 外部取证（T1，2026-12-08 实抓）

| ID | 事实（逐字/近逐字） | 来源 |
|---|---|---|
| **R1** | `O_EXCL` 与 `O_CREAT` 同用：`open()` 在路径已存在时以 `EEXIST` 失败；**NFS 上仅 NFSv3+ 内核 2.6+ 支持，否则依赖它的锁会含竞态** | [man7 open(2)](https://man7.org/linux/man-pages/man2/open.2.html)（L239-L266） |
| **R2** | `flock()` 锁在「所有相关 fd 关闭」时释放；进程终止会关闭全部 fd → **内核自动释放，无 stale** | [man7 flock(2)](https://man7.org/linux/man-pages/man2/flock.2.html)（渲染行 L52-L59；man7 HTML 源/渲染行号口径差 ±3，复审 P3-5） |
| **R3** | `msvcrt.locking(fd, LK_NBLCK, nbytes)`：拿不到锁即抛 `OSError`；锁定区可**超出文件末尾**（空文件可锁 1 字节） | [Python docs: msvcrt](https://docs.python.org/3/library/msvcrt.html) |
| **R4** | Windows 上 `os.kill(pid, sig)`：非 `CTRL_C_EVENT/CTRL_BREAK_EVENT` 的 `sig` 会「cause the process to be unconditionally killed by the TerminateProcess API」→ **`os.kill(pid, 0)` 不是存活探测**。引文精确性注（复审 P2-1）：`sig=0` 即 `CTRL_C_EVENT`，走控制台事件路径，引文「Any other value」**不覆盖 sig=0**；实证补强（`%TEMP%\a10_a11_probe\oskill_probe*.py`，Windows + venv Python）：活 PID `kill(pid,0)` 不抛且进程存活、**死 PID `kill(pid,0)` 亦静默成功**（无 OSError）→ 确证不可探测；`kill(pid,15)` 杀活进程（exit code=15）、死 PID 抛 `OSError winerror=5` | [Python docs: os.kill](https://docs.python.org/3/library/os.html#os.kill)（经 Python tracker [Issue 31863](https://bugs.python.org/issue31863) 逐字引用）+ 本机实证 |
| **R5** | uvicorn `--factory`：把 `APP` 当作 `() -> <ASGI app>` 可调用对象——零参 `create_app` 是受支持的启动形态 | [uvicorn settings](https://www.uvicorn.org/settings/) |
| **R6** | 硬编码凭据属 CWE-798（Use of Hard-coded Credentials）；产品含硬编码口令/密钥即命中 | [CWE-798](https://cwe.mitre.org/data/definitions/798.html) |
| **R7** | Windows 字节锁：进程终止或句柄关闭时**由操作系统解锁**（但解锁时机依赖系统资源，建议显式解锁） | [Microsoft Learn: LockFileEx](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-lockfileex) |

> 结论锚点：A-10 属 R6 类（公开凭据）；A-11 的「OS 锁自愈」由 R2 + R7 共同支撑；M-A11-A 的 Windows 存活探测受 R4 约束；M-A11-B 的 NFS 语义受 R1 约束（与现状同类）。

---

## 5. 方案候选

### 5.1 A-10（`settings=None` 默认凭据）

| 方案 | 做法 | 优点 | 缺点 |
|---|---|---|---|
| **M-A10-A（推荐）** | `create_app(..., allow_insecure_defaults: bool = False)`；`settings is None and not allow_insecure_defaults` → `raise RuntimeError`（消息含 `P054_API_KEY` 指引）；测试 6 处显式传 `True` | 零生产影响；零参工厂立即失败；改动 1 参数 + 6 测试；可单测 | 公开签名新增一个测试用参数（需文档化「禁止生产使用」） |
| **M-A10-B** | `settings` 改为必填（删除默认值） | 最彻底，无逃生口 | 6 处测试（3 文件，含 test_p060b ws 夹具）需构造 `ServiceSettings` 并补 `X-API-Key`，churn 大；失去「无鉴权 REST 夹具」便利 |
| **M-A10-C** | 以 `P054_ALLOW_INSECURE_DEFAULTS=1` 环境变量 opt-in | 签名零变化 | 隐式；部署误设即恢复弱鉴权；测试需 monkeypatch env |
| **M-A10-D** | 默认值改随机 `secrets.token_urlsafe` | 无公开凭据 | 测试硬编码常量全失效；日志打印凭据本身是泄漏面；仍是「默认可用」语义，不闭环 → **否决** |

### 5.2 A-11（`.lock` stale）

| 方案 | 做法 | 优点 | 缺点 |
|---|---|---|---|
| **M-A11-A** | 保留 `O_EXCL`；锁文件写 `pid/start_ts/nonce`；`FileExistsError` 时读 owner 判存活，确认死亡才 `unlink` + 重试一次 + warning | 与复核建议一致；锁内容可诊断 | Windows 存活探测需 `ctypes`（R4）；PID 复用需启动时间比对（跨平台代价高）；旧版 0 字节锁在滚动升级窗口可能误抢活跃写者 |
| **M-A11-B（推荐）** | 改为 OS 级非阻塞独占锁：`os.open(lock, O_CREAT\|O_RDWR)` + POSIX `fcntl.flock(LOCK_EX\|LOCK_NB)` / Windows `msvcrt.locking(fd, LK_NBLCK, 1)`；失败 → `OSError` | 崩溃即自愈（R2/R7）；无存活探测、无 PID 复用问题；第二实例语义天然保持（同进程二次 open 亦失败，R2/LockFileEx——复审实证：Windows 同进程第二 fd `msvcrt.locking` → `OSError errno=13`；0 字节文件锁 1 字节超 EOF 实测 OK） | `.lock` 文件可能长期存在（需定 close 是否 unlink，D4——保留文件可避免「unlink 后另一进程重建 → 新旧 inode 双锁并存」竞态）；NFS 语义与现状同类（R1，登记）；平台实现细节（复审 P3-2）：`msvcrt.locking` 从**当前文件位置**起锁（须先 `seek(0)`/`lseek(0)`）、`close()` 宜显式 unlock（R7 建议句）、POSIX flock 在 NFS 上需写模式打开（`O_RDWR` 满足）；需平台分支（stdlib） |
| **M-A11-C** | 仅增强 `FileExistsError` 文案（提示 stale + 手工删锁） | 改动最小 | 不闭环，重启仍需人工 → **否决**（复核要求「接管/告警」） |
| **M-A11-D** | 改用 SQLite 行级锁/心跳表 | 不新增文件 | 侵入 schema/事务语义，跨进程语义复杂 → **否决** |

---

## 6. 决策点收敛（Step 3 显式裁决）

| ID | 决策 | 候选 |
|---|---|---|
| **D1** | A-10 修复形态 | M-A10-A / B / C（推荐 A） |
| **D2** | opt-in 参数命名与默认值（`allow_insecure_defaults=False`）、异常类型（`RuntimeError` vs `ValueError`）与消息内容 | 建议 `RuntimeError` + 含 `P054_API_KEY` 与 `allow_insecure_defaults` 指引 |
| **D3** | A-11 机制 | M-A11-A（owner+接管）/ **M-A11-B（OS 锁）** |
| **D4** | `.lock` 文件生命周期：`close()` 是否 unlink（B 方案下建议**保留文件**、仅释放锁，避免 unlink 竞态；A 方案保持删锁） | 保留 / 删除 |
| **D5** | 锁冲突异常类型与文案（T4 ⑤ 只要求 `OSError`；B 方案自然产生 `OSError`，无需包装） | 保持 `OSError` / 包装为自定义异常 |
| **D6** | 旧版 0 字节 stale 锁的升级兼容（B 方案天然覆盖：无锁即成功；A 方案需「空文件视为 stale」规则） | 随 D3 联动 |

---

## 7. 测试预留（Step 3 定稿、Step 5 排期）

| ID | 用例 | 预期 |
|---|---|---|
| **T-A10-01** | `create_app(settings=None)`（无 opt-in） | `RuntimeError`，消息含 `settings`/`P054_API_KEY` 指引 |
| **T-A10-02** | `create_app(settings=None, allow_insecure_defaults=True)` | 构建成功；公开 reader 键换 ticket 200；公开 admin 键调 pause 200；无键 401（**回归锁**） |
| **T-A10-03** | `ServiceSettings(api_key="short")` | 仍 `ValidationError`（**回归锁**：校验器不放松） |
| **T-A10-04** | 显式 settings 正常路径 | 错键 401 / 正确键 200（**回归锁**） |
| **T-A10-05** | 静态断言：`api_worker.main` 的 `create_app` 调用不含 opt-in 参数 | AST/grep 型断言（防生产入口误开） |
| **T-A11-01** | 子进程 `os._exit` 留锁 → 新写者 | 打开成功（E2 P2b 反转）；Windows 下 OS 解锁时机依赖系统资源（R7），必要时小延迟/有限重试——POSIX 无此问题 |
| **T-A11-02** | 两个活跃写者 | 第二实例抛 `OSError`（**回归锁**，T4 ⑤） |
| **T-A11-03** | `close()` 后重开 | 成功且 entries/orders 可读（T4 ⑥ 覆盖） |
| **T-A11-04** | 活跃写者存在时 `read_only=True` | 打开成功（**回归锁**，E2 P2c） |
| **T-A11-05** | 手写 0 字节 `.lock`（旧版残留）→ 写者 | 打开成功（D6 升级兼容） |
| **T-A11-06** | `close()` 后 `.lock` 存在性 | 按 D4 裁决断言（保留/删除） |

> 合计 **11 例**（T-A10-01..05 / T-A11-01..06）。防回归锁**来源口径**（复审 P2-3 澄清）：T-A11-02/03 与既有 T4⑤/⑥ 等价（[test_p053 L84-L107](../tests/test_p053_ledger_store.py#L84-L107)）；T-A10-04 与 f1/f2 部分等价（401/403 语义）；**T-A10-03、T-A11-04 无既有断言，属新构造**（全 tests grep 短键/持锁开读者均无命中；既有 a11 用例先 close 再开读者）；T-A10-02 的参数基线尚不存在（其语义由 E2 P1b 证立）。若 Step 3 决定复用既有 T4 等价用例，collect 增量 <11（见 §8）。

---

## 8. 门禁预估（基线 `b0cdfbd` 实测）

| 项 | 基线 | 预估 |
|---|---|---|
| collect | 1863（5.22s） | **1874±1**（+11；若复用既有 T4⑤/⑥ 等价用例则增量 9±1，复审 P3-4） |
| 全量 | 1862 passed + 1 skipped（CI run `48031860247`） | 同幅 +11 |
| mypy | 169 files 0 | **169·0**（`services/`、`live/` 均在目标串） |
| black | 361 | **362** |
| lint-imports | 3 kept, 0 broken | 不变（`live` 不新增依赖方向） |
| `uv lock --check` | exit 0 | 不变（零新依赖） |
| 复现命令 | — | 门禁：`.venv\Scripts\python.exe -m pytest --collect-only -q`；`.venv\Scripts\python.exe -m mypy --explicit-package-bases --check-untyped-defs <CI 目标串>`；`.venv\Scripts\python.exe -m black --check .`；`.venv\Scripts\lint-imports.exe`；`uv lock --check`；E2：`.venv\Scripts\python.exe %TEMP%\a10_a11_probe\probe.py` |

---

## 9. 未决与观察

| ID | 内容 | 处置 |
|---|---|---|
| **U-1** | A-10 opt-in 参数命名/异常类型/消息文案 | Step 3 D1/D2 定稿 |
| **U-2** | A-11 机制（OS 锁 vs owner 接管） | Step 3 D3 定稿 |
| **U-3** | `.lock` 文件 close 后保留 vs 删除（影响 T-A11-06 断言与文档 I1 表述） | Step 3 D4 定稿 |
| **O-1** | 若选 M-A11-A：PID 复用误判（需启动时间比对）；若选 M-A11-B：无此问题 | 随 D3 登记 |
| **O-2** | NFS/网络文件系统上 `O_EXCL` 与字节锁均可能不可靠（R1/R2） | 登记为部署前提：账本目录须本地磁盘（与 WAL 前提一致） |
| **O-3** | 旧版本残留的 0 字节锁（M-A11-B 下自动可开；M-A11-A 下需判定为 stale） | 随 D6 处置 |
| **O-4** | `read_only` 读者 `_preflight` 的 `StoreReadOnlyError("uninitialized")` 文案不变 | 本批不改 |
| **O-5** | 测试硬编码 17 位公开常量（3 文件）在 M-A10-A 下继续作为 opt-in 夹具使用 | 保留；不改为随机键 |
| **O-6** | Windows 下 OS 锁释放时机依赖系统资源（R7）：崩溃后立即重开可能瞬时失败，测试与生产重启宜带小延迟/有限重试 | 随 T-A11-01 落地（复审 P2-2） |
| **O-7** | docs 历史伪代码含 `create_app(settings=None` 或省略 settings`)` 夹具描述（DESIGN_a_07 L440、IMPL_a_07 L485、**IMPL_a_08 L311·L317·L396·L397**——DESIGN Step 4 复审 P2-1 更正：补 L396/F-4），M-A10-A 落地后行为描述过期，宜在 CHECKLIST 登记文档同步 | Step 9/10（复审 P3-6） |

---

## 10. Step 2 异构复审记录（两轮闭环）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（独立 agent，只读） | E3 全 13 条逐条对照源码（行号绑定 `b0cdfbd`）+ E2 探针实机重放（9/9 逐字一致）+ T1 六条逐字实抓（R1/R2/R3/R4/R5/R7）+ 方案论证核查 + 测试预留逐例可构造性 + 门禁预估算术 | **FAIL**（**1 P1** / 3 P2 / 6 P3） | **P1-1** C-A10-07 漏计 `test_p060b_ws_api.py L58-59` 的 `create_app(settings=None,...)` 调用 → 全文修为 **6 处 / 3 文件**（§2.1 + §0.3/§0.6/§2.3/§5.1 四处连带）；**P2-1** R4 补 `sig=0==CTRL_C_EVENT` 引文精确性注 + 实证（死 PID `kill(pid,0)` 静默成功）；**P2-2** T-A11-01 补 Windows OS 解锁时机护栏（R7）+ §9 新增 O-6；**P2-3** §7 表注补防回归锁来源四分法（T4⑤/⑥ 等价 / f1·f2 部分等价 / 新构造 / 参数基线尚不存在）；**P3-1..P3-6** 全部落回（C-A10-06 grep 限 `*.py` / M-A11-B 补 msvcrt `seek(0)`·显式 unlock·NFS 写模式三细节与复审实证〔第二 fd → `OSError errno=13`、0 字节锁超 EOF 实测 OK〕/ §3 探针临时目录登记 / §8 collect 增量补 9±1 / R2 锚点改渲染行 ±3 / §9 新增 O-7 docs 历史伪代码同步） |
| 第 2 轮（落位核验，独立 agent，只读） | 6 项处置逐条点验 + 4 条交叉检查（计数一致性 1+4+1=6 / §7 表注↔§8 口径互洽 / O-6↔T-A11-01 措辞一致 / §2.2+§6 未误改抽查） | 第 1 次核验发现 2 处「5 处」计数残留（§0.6 / §5.1 M-A10-B 缺点栏）→ 即时修正 → 机械判据 `grep "5 处"` = **0 命中** → **PASS**（0 P1 / 0 P2 / 0 P3） | — |

> 复审新增实证脚本（仓库外 `%TEMP%\a10_a11_probe\`）：`oskill_probe*.py`（os.kill 三态语义 + msvcrt 同进程二次加锁互斥 + 0 字节锁超 EOF），可重放。

---

## 11. 下一步

- Step 3：按 D1-D6 产出 [DESIGN](DESIGN_a_10_a_11_startup_and_lock.md)（D1 倾向 M-A10-A、D3 倾向 M-A11-B，待定稿）。
