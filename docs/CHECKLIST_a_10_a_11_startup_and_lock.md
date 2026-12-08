# CHECKLIST — A-10 + A-11：启动凭据 fail-fast / 账本锁 stale 恢复

> **批次**：A-10 + A-11（P2×2 合批；终审 §6 整改顺序完成后 P2 残差第二组，「服务部署卫生」）
> **日期**：2026-12-08
> **状态**：**批次关闭（Step 1-10 完成）**：feat `3a4398d`（15 files +1414/−19）+ CI run `48063776487` 五 job 全绿 + docs 关闭提交；验收定稿 **70/70**；复审链全闭环（RESEARCH 两轮 1 P1 / DESIGN 一轮 1 P2 / Step 6 补做 1 P3 / 落码 3 P3 / Step 8 两轮 1 P2 / RULE-5 2 P2，P1/P2 全程清零）；**步次误标已订正**（Step 6 补做 + Step 9 落码提前执行登记，见 §13 订正注与 [PROGRESS §3.154](PROGRESS.md)）。
> **上游**：[RESEARCH](RESEARCH_a_10_a_11_startup_and_lock.md)（Step 2 两轮闭环：第 1 轮 FAIL 1 P1/3 P2/6 P3 → 全落回 → 第 2 轮 PASS 0/0/0）/ [DESIGN](DESIGN_a_10_a_11_startup_and_lock.md)（Step 4 一轮闭环：PASS-WITH-COMMENTS 0 P1/1 P2/2 P3 全处置、红态预测 11/11 实证）/ [IMPL](IMPL_a_10_a_11_startup_and_lock.md)（Step 5 实施方案 + **Step 6 实施文档复审**〔补做，§10.2 PASS 0 P1/0 P2/1 P3〕；落码后代码复审见 §10.1〔Step 9 证据，0 P1/0 P2/3 P3〕）
> **基线**：`b0cdfbd`；collect **1863**；全量 **1862 passed + 1 skipped**；mypy **169 files 0**；black **361**；lint-imports **3 kept**；`uv lock --check` exit 0（CI run `48031860247`）
> **目标终态**：collect **1874**（+11）；全量 **1873 passed + 1 skipped**；mypy **169·0**；black **362**；lint/lock 不变；目标测试文件 **11/11**。

---

## 1. DoR（进入 Step 7 前置）

- [x] **R1** 四文档链齐全且引用链完整：RESEARCH（C-A10-01..07 / C-A11-01..06 / P1a-d/P2a-e / R1-R7 / M-A10-A..D、M-A11-A..D / T 11 例）→ DESIGN（D1-D6 / I-1..I-8 / §6 11 例）→ IMPL（C1-C4 / §3 落码 / S0-S4 / F-1..F-8 / T-R1..T-R4）→ CHECKLIST（本文件回链三文档）。**证据**：四文件存在 + 链式互引 + 本文件表头三链接。
- [x] **R2** RESEARCH Step 2 复审闭环：第 1 轮 **FAIL**（**1 P1**/3 P2/6 P3，P1-1 漏计 `test_p060b_ws_api` 的 `settings=None` 调用，实为 6 处/3 文件）→ 全部落回 → 第 2 轮落位核验 **PASS**（0/0/0，机械判据 `grep "5 处"` = 0）。**证据**：RESEARCH §10。
- [x] **R3** DESIGN Step 4 复审闭环：第 1 轮 **PASS-WITH-COMMENTS**（0 P1/**1 P2**/2 P3）→ 全处置（O-7 锚点更正为 IMPL_a_08 L311·L317·L396·L397；I-6 显式 unlock 取舍注；R-4 平台分支登记），复审员判定**无需第 2 轮**；红态预测 **11/11 实证成立**。**证据**：DESIGN §11。
- [x] **R4** 双复审闭环：**Step 6 实施文档复审**（补做 2026-12-08，独立 agent 只读）**PASS**（0 P1/0 P2/**1 P3**——版本核验表 12 行全 ✅ + 外部复用 N/A 合法；P3-4 基线行号标注即时已修）+ **落码后代码复审**（**Step 9 证据**，执行时误标 Step 6）**PASS**（0 P1/0 P2/**3 P3** 全登记级：§1.4.1 滞后→Step 10、os.lseek 冗余→保留、inspect.getsource 守护面→登记），均判定无需第 2 轮。**证据**：IMPL §10.1/§10.2。
- [x] **R5** 无未决 P1/P2；U-1..U-3 已在 DESIGN §10 定稿（D2/D3/D4 裁决）；O-1..O-7 均登记（不扩围/延后）。**证据**：DESIGN §10、IMPL §9。
- [x] **R6** 基线读数与 E2 探针已入档：基线见表头；E2 探针 9/9 OK（`%TEMP%\a10_a11_probe\probe.py`）；T1 外部取证 R1-R7；平台垫片探针（`%TEMP%\lockprobe\probe_mod.py`）双平台 mypy Success。**证据**：RESEARCH §3/§4、IMPL §2.1。
- [x] **R7** 落码前代码基线 `b0cdfbd`；改动面 = 2 生产文件（`services/api.py` +6/−0 / `live/ledger_store.py` +25/−7）+ 4 测试文件（3 改造 + 1 新增）+ 4 docs（RESEARCH/DESIGN/IMPL 新增 + PROGRESS 修改），无其他生产文件。**证据**：`git status --short` + `git diff --stat`（2026-12-08）。
- [x] **R8** 新测试文件 `tests/test_a10_a11_startup_and_lock.py` 命名无冲突；新增符号 `_CRASH_CHILD` / `_open_with_retry` / `_seeded_settings` / `READER` / `ADMIN` 均在测试文件内（不污染生产命名空间）；`live/__init__.py` 存在，崩溃子进程可导入。**证据**：文件读码 + Step 6 复审。
- [x] **R9** Step 9 落码 TDD 红→绿证据完整（**内容提前执行于 Step 6 时点，步次误标订正见 [PROGRESS §3.154](PROGRESS.md)**）：S1 **5 failed / 6 passed**（逐用例命中 IMPL §5 预测）→ S2 **11 passed**。**证据**：IMPL §10.1 / 本文件 §6。

---

## 2. DoD（批次关闭条件）

- [x] **D1** A-10①：零参 `create_app()`（`settings=None` 且未 opt-in）→ `RuntimeError`，消息含 `ServiceSettings`/`P054_API_KEY`/`allow_insecure_defaults` 三要素；guard 为函数体首条语句。DoD：T-A10-01 通过。
- [x] **D2** A-10②：`allow_insecure_defaults=True` 时公开 17 位键行为**逐字保留**（无键 401 / reader 200 / reader 越权 admin 403 / admin 200）。DoD：T-A10-02 通过。
- [x] **D3** A-10③：`ServiceSettings._key_length` ≥16 校验器不放松（短键 `ValidationError`，回归锁）。DoD：T-A10-03 通过（S1 即绿）。
- [x] **D4** A-10④：生产入口 `api_worker.main` 恒显式 `settings=settings`、源码不含 `allow_insecure_defaults`；全仓 `allow_insecure_defaults=True` 仅存在于测试文件。DoD：T-A10-05 通过 + 全仓 grep 实证。
- [x] **D5** A-11①：崩溃残留锁不影响重启——子进程 `os._exit(0)` 后父进程重开成功（Windows 带 ≤5×0.1s 重试）。DoD：T-A11-01 通过。
- [x] **D6** A-11②：第二活跃写者仍抛 `OSError`（`BlockingIOError`/`msvcrt OSError`，T4⑤ 逐字兼容）。DoD：T-A11-02 + T-R1 通过。
- [x] **D7** A-11③：`close()` 释放 OS 锁、**保留** `.lock` 文件（D4），close 后可重开且数据读回一致。DoD：T-A11-03/06 + T-R1 通过。
- [x] **D8** A-11④：旧版 0 字节残留锁天然接管（D6 升级兼容）；读者 `read_only=True` 不拿锁、不受影响。DoD：T-A11-04/05 通过。
- [x] **D9** 门禁不回归：collect **1874**、全量 **1873+1**、mypy **169·0**（win32 + `--platform linux`）、black **362**、lint **3 kept**、`uv lock --check` exit 0（G1-G8 见 §5）。
- [x] **D10** 文档同步（Step 9/10）：CHANGELOG 一条 + `DESIGN_p053` 四处锁口径 + `IMPL_p053` L84 + `IMPL_p054` L404 + PROGRESS 收口，读数与实测一致（DOC1-DOC5 全勾）。**证据**：feat `3a4398d`（DOC1-DOC4）+ docs 关闭提交（DOC5）。

---

## 3. 接口/改动验收（C1-C4）

- [x] **C1a** `services/api.py` `create_app` 签名 +`allow_insecure_defaults: bool = False`（位于 `settings` 之后，L139）。**DoR**：IMPL §3.1 I-1；**DoD**：读回一致。
- [x] **C1b** `services/api.py` guard 为函数体**首条**语句（L149-L153，早于 L154 `if bus is not None:`），消息三要素齐备。**DoR**：IMPL I-2 / F-1；**DoD**：T-A10-01 通过。
- [x] **C1c** `keys` 构造（L183-L197）不在任何 diff hunk 内，公开键分支逐字未动。**DoR**：IMPL §3.1 注；**DoD**：T-A10-02 回归锁通过。
- [x] **C2a** `live/ledger_store.py` +`import importlib`（L9，字典序）。**DoR**：IMPL I-8；**DoD**：mypy 双平台 0 错（§5 G4）。
- [x] **C2b** `__init__` 改调 `self._lock_fd = self._acquire_lock()`（L180，原 `O_CREAT|O_EXCL|O_WRONLY` 已删）。**DoR**：IMPL I-4 / F-3；**DoD**：`grep O_EXCL` = 0。
- [x] **C2c** 新增 `_acquire_lock`（L190-L208）：`os.open(O_CREAT|O_RDWR, 0o644)` → 平台分支 `msvcrt.locking(LK_NBLCK,1)`（先 `lseek(0)`）/ `fcntl.flock(LOCK_EX|LOCK_NB)`；失败路径 `os.close(fd)` + re-raise 无 fd 泄漏。**DoR**：IMPL I-5 / F-4/F-5/F-8；**DoD**：T-A11-01/02/05 通过。
- [x] **C2d** `close()`（L505-L512）：先关连接再 `os.close(_lock_fd)` 并置 `None`，**无 unlink**；`read_only` 路径提前 return 不受影响；重复 close 幂等。**DoR**：IMPL I-6 / F-6；**DoD**：T-A11-03/04/06 通过。
- [x] **C2e** 模块 docstring（L3）补「（OS 级排他锁，崩溃自动释放）」。**DoR**：IMPL I-7；**DoD**：读回一致。
- [x] **C3a** 6 处既有 `settings=None` 调用全部补 `allow_insecure_defaults=True`：`test_a07_a20_snapshot_equity.py` L98-L101（1 处）/ `test_a08_a09_a12_silent_degradation.py` L182-L191·L199·L207-L214·L262-L267（4 处）/ `test_p060b_ws_api.py` L58-L66（1 处）。**DoR**：IMPL §3.3 / F-7；**DoD**：`grep settings=None` 全 tests 仅 6 处均带 opt-in。
- [x] **C3b** 新增 `tests/test_a10_a11_startup_and_lock.py` **11 例**，ID/断言/夹具与 IMPL §3.4 一致（含 `_CRASH_CHILD` 崩溃子进程、`_open_with_retry` 5×0.1s、`_seeded_settings`）。**DoR**：IMPL C3b；**DoD**：11/11 通过。
- [x] **C4** 文档同步（CHANGELOG / `DESIGN_p053` L27·L332·L351·L542 / `IMPL_p053` L84 / `IMPL_p054` L404 / PROGRESS）——DOC1-DOC4 于 feat `3a4398d`，DOC5 于 docs 关闭提交。**DoR**：IMPL §3.5；**DoD**：DOC1-DOC5 全勾。

---

## 4. 测试/契约验收（11 例 + 4 项回归）

- [x] **T-A10-01** 零参 `create_app()` → `RuntimeError` 且消息匹配 `P054_API_KEY`。**DoD**：通过（S1 红 → S2 绿）。
- [x] **T-A10-02** opt-in 公开键四断言：无键 401 / reader `ws-ticket` 200 / reader 调 admin 403 / admin `broadcast-pause` 200。**DoD**：通过。
- [x] **T-A10-03** 短键 `SecretStr("short")` → `ValidationError`（防回归锁）。**DoD**：通过（S1 即绿）。
- [x] **T-A10-04** 显式 `ServiceSettings` 错键 401 / 正键 200（防回归锁）。**DoD**：通过（S1 即绿）。
- [x] **T-A10-05** `inspect.getsource(api_worker.main)` 不含 `allow_insecure_defaults`（生产入口防误开）。**DoD**：通过（S1 即绿）。
- [x] **T-A11-01** 子进程 `os._exit(0)` 留锁 → `.lock` 存在 → 父进程 `_open_with_retry` 重开成功。**DoD**：通过（S1 红 `FileExistsError` → S2 绿）。
- [x] **T-A11-02** 同进程第二活跃 writer → `OSError`（T4⑤ 防回归锁）。**DoD**：通过（S1 即绿）。
- [x] **T-A11-03** `close()` 后重开，entries/orders 一致（T4⑥ 防回归锁）。**DoD**：通过（S1 即绿）。
- [x] **T-A11-04** 活跃 writer 存在时 `read_only=True` 打开成功（E2 P2c 防回归锁）。**DoD**：通过（S1 即绿）。
- [x] **T-A11-05** 预置 0 字节 `.lock`（旧版残留）→ 新 writer 打开成功（D6 升级兼容）。**DoD**：通过（S1 红 → S2 绿）。
- [x] **T-A11-06** `close()` 后 `.lock` **存在**（D4 保留）且可再次打开。**DoD**：通过（S1 红 → S2 绿）。
- [x] **T-R1** `test_p053_ledger_store.py`（6 例：T4⑤ 第二实例 `OSError` / T4⑥ close 后重读 / 建表幂等 / WAL / 去重 / 事务回滚）全绿。**DoD**：子集实测通过。
- [x] **T-R2** `test_p054_ledger_store_atomic.py`（事务/outbox/只读 preflight）全绿。**DoD**：通过。
- [x] **T-R3** `test_p054_api_auth.py`（12 例，显式 settings 鉴权零影响）全绿。**DoD**：通过。
- [x] **T-R4** `test_p054_ws_protocol.py` + `test_p060b_ws_api.py`（WS 协议 + opt-in 夹具）全绿；**回归子集 5 文件合计 56 passed**。**DoD**：E1 实测。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 项 | 目标 | 实测（2026-12-08，落码 S4 + Step 10 重跑；步次归属 Step 9，见 §13 订正注） | 状态 |
|---|---|---|---|---|
| **G1** | collect | 1874（+11） | **1874**（4.77s） | ✅ |
| **G2** | 本批定向 | 11 passed | **11 passed**（1.00s） | ✅ |
| **G3** | 全量 | 1873 passed + 1 skipped | **1873 passed + 1 skipped**（落码 470.02s；Step 10 重跑 **238.48s**） | ✅ |
| **G4** | mypy（CI 目标串 + 平台模拟） | 169 files 0 errors | **169 files, 0 errors**（win32）+ `--platform linux` live+services **34 files 0**（fcntl 分支模拟） | ✅ |
| **G5** | black | 362 unchanged | **362 files would be left unchanged** | ✅ |
| **G6** | lint-imports | 3 kept, 0 broken | **3 kept, 0 broken**（`.venv\Scripts\lint-imports.exe`） | ✅ |
| **G7** | uv lock | exit 0 | **exit 0**（Resolved 124 packages） | ✅ |
| **G8** | 回归子集 | T-R1..T-R4 全绿 | **56 passed**（p053+p054_atomic+api_auth+ws_protocol+p060b，1.97s） | ✅ |

---

## 6. 红→绿证据（TDD；规范归属 Step 9，本批提前执行于 Step 6 时点，订正见 [PROGRESS §3.154](PROGRESS.md)）

| ID | 步骤 | 命令 | 读数 | 状态 |
|---|---|---|---|---|
| **F1** | S1 红（仅 C3b，未落 C1/C2） | `pytest tests/test_a10_a11_startup_and_lock.py -q` | **5 failed / 6 passed**：A10-01 `DID NOT RAISE` / A10-02 `TypeError: unexpected keyword` / A11-01·05 `FileExistsError [Errno 17]` / A11-06 `lock.exists()==False`；回归锁 6 例基线绿，与 DESIGN §6 预测**精确一致** | ✅ |
| **F2** | S2 绿（落 C1+C2） | 同 F1 | **11 passed**（1.00s） | ✅ |
| **F3** | S3 既有测试改造 | `pytest` 4 文件（新 11 + 3 改造文件） | **41 passed**（1.77s）；`black` 6 files unchanged | ✅ |
| **F4** | S4 门禁 | §5 G1-G8 | 全绿；附加静态复核：`grep O_EXCL` = 0、全 tests `create_app(` 21 处仅 6 处 opt-in 用 `settings=None` | ✅ |

---

## 7. 文档同步验收（非规范独立步骤；历史惯例置于 Step 9/10 时点执行——本批 DOC1-DOC4 于 Step 9 时点完成 = Step 10 验收项提前执行）

- [x] **DOC1** `CHANGELOG.md` 新增一条：A-10 fail-fast + `allow_insecure_defaults` opt-in；A-11 OS 级排他锁 + 保留 `.lock` + 崩溃自愈；两处行为变更明示 + 部署前提 + 门禁读数 + CHECKLIST 链接。**证据**：`[Unreleased]`→`### Changed` 首条（Step 9，+1/−0）。
- [x] **DOC2** `docs/DESIGN_p053_trading_gateway.md` L27/L332/L351/L542 四处**原位回写**（零行号漂移，numstat 4/4）：`.lock` 由「`O_CREAT|O_EXCL`；已存在拒绝」改为「OS 级排他锁；崩溃自动释放；文件保留」；L351 `RuntimeError("ledger already open")` 更正为实际 `OSError`。**证据**：Step 9 + `grep O_EXCL|ledger already open` = 0。
- [x] **DOC3** `docs/IMPL_p053_trading_gateway.md` L84：删「崩溃由 O_EXCL 残留阻断…运维手工删锁」，改为「OS 锁由内核释放，崩溃可自愈；close 保留文件」。**证据**：Step 9（numstat 1/1）+ `grep 运维手工删锁|os.unlink(lock_path)` = 0。
- [x] **DOC4** `docs/IMPL_p054_service_layer.md` L404：`create_app(settings=None)` → `create_app(*, settings=None, allow_insecure_defaults=False)`，注明 settings 缺失默认 fail-fast。**证据**：Step 9（numstat 1/1）+ `grep create_app(settings=None)` = 0。
- [x] **DOC5** `docs/PROGRESS.md` §1.4.1 A-10/A-11 两行翻 done（**定点编辑，禁 replace_all**）+ §3.154 批次关闭。**证据**：docs 关闭提交（引 feat `3a4398d` + CI run `48063776487`）。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 无 P1/P2 未决：三文档复审链 P1/P2 全部清零（RESEARCH 1 P1 + 3 P2、DESIGN 1 P2、Step 6 0 P1/0 P2 均已处置并复核）。
- [x] **X2** 改动面不越界：仅 `services/api.py` / `live/ledger_store.py` + 3 改造测试文件 + 1 新测试文件 + docs；无 `services/config.py` / `api_worker.py` / `auth.py` / `ws_hub.py` / `live/gateway.py` / `live/ledger.py` / `trading_worker.py` / `pyproject.toml` / `uv.lock` 改动。
- [x] **X3** 无数值路径影响：改动全在启动鉴权与文件锁，不触碰回测/优化/评分链；全量 1873+1 与「基线 1862+1 + 新增 11」精确一致。
- [x] **X4** 无新增依赖、无数据迁移、无持久化格式破坏：仅 `importlib` 标准库（`fcntl`/`msvcrt` 按平台）；ledger WAL/schema 不变；`.lock` 内容与位置不变。
- [x] **X5** 行为变更明示（CHANGELOG + DESIGN_p053 + IMPL_p054）：`settings=None` 缺省 fail-fast；`.lock` 崩溃自愈 + close 后文件保留（存在 ≠ 被占用）；升级须「先停旧写者」。**证据**：Step 9 DOC1-DOC4 回写完成（CHANGELOG +1 / DESIGN_p053 4/4 / IMPL_p053 1/1 / IMPL_p054 1/1，零行号漂移）。
- [x] **X6** 提交前 RULE-5 异构复审通过（Step 10 执行，见 §12）。**证据**：§12 **PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 4 P3 全处置）；门禁 8 条独立重跑实测命中（本批 11 / collect 1874 / 回归 56 / mypy 169·0+linux 34·0 / black 362 / lint 3 kept / lock 0 / 全量 1873+1）。

---

## 9. 未决项与观察（承接 DESIGN §10 / IMPL §9）

| ID | 内容 | 处置 |
|---|---|---|
| U-1 | opt-in 参数命名 / 异常类型 / 消息三要素 | **已定稿**（D2）；I-1/I-2 落码 |
| U-2 | OS 锁机制与平台垫片 | **已定稿**（D3）；I-4/I-5/I-8 落码 + mypy 双平台实证 |
| U-3 | `.lock` 文件生命周期 | **已定稿**（D4 保留文件）；I-6 + T-A11-06 |
| O-1 | 滚动升级双写者（旧存活写者无 OS 锁） | 部署前提「先停旧写者再启新版」；DOC1/DOC2 明示 |
| O-2 | NFS/网络文件系统字节锁语义不可靠 | 账本目录须本地磁盘（WAL 前提已隐含）；文档明示 |
| O-3 | Windows OS 解锁时机依赖系统资源 | T-A11-01 已带 ≤5×0.1s 重试；生产重启建议退避 |
| O-4 | Windows 平台分支不在 CI（Ubuntu）覆盖 | 本机实测 + `--platform linux` mypy 模拟 + 分支仅 4 行；登记 CI 盲区 |
| O-5 | `settings=None` 调用面 | E3 穷举 6 处/3 文件已全改；docs 伪代码见 O-7 |
| O-6 | Windows 崩溃后重开重试护栏 | 已落 `_open_with_retry`（T-A11-01） |
| O-7 | 历史文档伪代码（IMPL_a_08 L311·L317·L396·L397 等）不回写 | **本文件登记**，不扩围（Step 9 C4 不含历史文档） |
| P3-1（落码复审，Step 9 证据） | PROGRESS §1.4.1 L268-269 状态行滞后「Step 1-2」 | Step 10 DOC5 定点回写统一 |
| P3-2（落码复审，Step 9 证据） | ledger_store L199 `os.lseek` 防御性冗余 | **保留**（锚定 msvcrt「自当前位起锁」语义） |
| P3-3（落码复审，Step 9 证据） | `inspect.getsource` 文本断言守护面局限 | 登记备查（后续可改结构性断言） |
| P3-4（Step 6 文档复审） | IMPL §2.1 L38 `_lock_fd` 使用点为基线行号未标注 | **已修**（即时补「基线口径」注，Step 6 复审处置） |
| O-8（RULE-5 P3-3） | DESIGN_p053 L351 `check_same_thread=True` 与实际代码 `False` 不符——**基线既有不准**（diff 旧行同值），非本批引入 | 登记后续批订正（本批 DOC2 范围仅锁口径，不扩围） |

---

## 10. Step 8 四文档一致性复审记录

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（独立 agent，只读，2026-12-08） | 四批次文档全读 + PROGRESS §1.4.1/§3.154 + `git diff b0cdfbd`（2 生产文件 numstat + 新测试文件全读）；六主线：①编号系统逐 ID ②读数跨文档同值 ③状态时序 ④落码抽查 ⑤链接锚点（22 处抽查）⑥E3 事实回归（≥10 条按 `b0cdfbd` 核对） | **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / **2 P3**） | **P2-1** ledger_store.py 实测 numstat **+25/−7**（CHECKLIST R7 与 PROGRESS §3.154 误记 +26/−6，总数 32 不变系拆分笔误）→ 两处修正；**P3-1** DESIGN/IMPL 估算值回写实测（api **+6/−0**、ledger_store **+25/−7**，DESIGN §1 + §3.3 I-2 行数 4→5 + IMPL §1 + §2.2）；**P3-2** 行号微差修正：I-2 guard 实为 **5 行**（L149-L153）、`_acquire_lock` 方法体 **L190-L208**（原含尾空行）、test_p060b **L58-L66**（IMPL §3.3） |
| 第 2 轮（落位核验，机械判据，2026-12-08） | `grep` 六判据：`+26/−6` / `约 +7/−0` / `约 +25/−3` / 批次文档 `L58-L65` / `L190-L209` / `guard（4 行）` 全部清零（剩余 2 处 `L58-L65` 属无关历史文档 DESIGN_p051c/REVIEW_p051c） | **PASS**（6/6 判据清零，无新矛盾） | — |

> **六主线小结**：①编号系统 ✅（C-A10-01..07/C-A11-01..06、M-A10-A..D/M-A11-A..D、D1-D6、I-1..I-8〔I-3 显式声明无〕、T-A10-01..05/T-A11-01..06、T-R1..T-R4、U-1..U-3、O-1..O-7、R-1..R-6、R-I1..R-I3、F-1..F-8、G1-G8、S0-S4、C1-C4、P1a-d/P2a-e、T1 R1-R7、DOC1-DOC5、X1-X6 全部连续，三套 R 编号语境可辨无混用）；②读数同值 ✅（collect 1863→1874 / 全量 1862+1→1873+1 / mypy 169·0+linux 34·0 / black 361→362 / lint 3 kept / lock 0 / 红 5F6P / 绿 11P / E2 9/9 / 回归 56P 五文档+PROGRESS 全同值；唯一硬伤 P2-1 即时修正）；③状态时序 ✅（四文档表头 + PROGRESS 标题 Step 1-7 时序一致，CHECKLIST §10/§12/§7 占位无超前记载）；④落码抽查 ✅（DESIGN §3 与 diff 逐行一致、IMPL §3.4 与新测试逐字一致、CHECKLIST §3 锚点全命中）；⑤链接锚点 ✅（22 处全命中，基线/落码后行号口径甄别无误）；⑥E3 回归 ✅（≥10 条按 `b0cdfbd` 成立 + 落码后 O_EXCL 已删 / guard 首条语句实证）。复审闭环后 §13 59→**60/70**。

---

## 11. ADD 取证矩阵

| 缺陷 | 根因（E3，`b0cdfbd`） | 落码（C1-C2） | 测试（T-） | 门禁（G） | 闭环 |
|---|---|---|---|---|---|
| **A-10** 公开默认凭据 | `create_app(settings=None)` 静默安装 17 位公开常量（api L177-L192），绕过 `_key_length` ≥16 校验；零参 `--factory` 启动面可达 | C1a/C1b/C1c：`allow_insecure_defaults` + 首条 guard；公开键仅在显式 opt-in 下保留 | T-A10-01..05 | G2/G3 | ✅ |
| **A-11** 锁残留阻断重启 | 写者 `.lock` 用 `O_CREAT\|O_EXCL` 文件存在性判定（ledger_store L179）且零内容，崩溃后 `FileExistsError [Errno 17]` 无 stale 检测 | C2a-C2e：OS 级非阻塞排他锁（flock/msvcrt + importlib 垫片）；close 释放锁保留文件；旧残留天然接管 | T-A11-01..06 | G2/G3 | ✅ |

### 11.1 ADD 四阶段结论（Step 10，RULE-5 复审员独立执行）

| 阶段 | 结论 | 要点 |
|---|---|---|
| Phase 0 规格质量门 | **PASS** | DESIGN 逐字代码块/精确消息/精确 flag/行号锚点；grep「合理处理/酌情/视情况」= 0 |
| Phase 1 完整性（design→code） | **PASS** | D1-D6 全落码；I-1/I-2（api L139·L149-153）、I-4/I-5/I-6/I-7/I-8（ledger L180·L190-208·L505-512·L3·L9）逐项 diff 命中；I-3 显式无；keys 分支零 diff |
| Phase 2 忠实度（双向） | **PASS**（P2-1 已修） | IMPL §3 代码块与落码逐字一致（含注释）；唯一偏离 = 重试次数 DESIGN「≤3」vs 落码 5×0.1s → DESIGN L185/L204 已同步（非静默简化，属 IMPL 细化未回写） |
| Phase 3 必要性（code→design） | **PASS** | diff 每行为均有设计依据（含 close 置 `_lock_fd=None` 在 I-6 块内）；无未受控派生需求 |
| Phase 4 语义（意图层） | **PASS** | guard 首条语句拦截所有路径；生产唯一调用恒显式 settings；flock/msvcrt 跨进程+同进程第二 fd 互斥（T-A11-02 实测）；失败路径无 fd 泄漏；close 不 unlink 杜绝 inode 竞态；崩溃自愈经 `os._exit` 子进程实测 |

### 11.2 取证矩阵（RULE-6：证据分级 × 覆盖项 × 诚实结果）

| 取证手段（等级） | 覆盖项 | 结果 |
|---|---|---|
| pytest 本批/回归/collect 独立重跑（E1，Step 10 复审员） | D1-D8 / T-A10-01..05 / T-A11-01..06 / T-R1..T-R4 / G1/G2/G8 | ✅ 11 passed / 56 passed / 1874 collected |
| pytest 全量（E1，主 agent Step 10 重跑，输出文件存档） | G3 / X3 | ✅ **1873 passed + 1 skipped**（238.48s） |
| mypy CI 全串 + `--platform linux`（E1） | G4 / I-8 垫片 / R-4 CI 盲区缓解 | ✅ 169·0 + 34·0 |
| black / lint-imports / uv lock（E1） | G5/G6/G7 / X4 | ✅ 362 / 3 kept 0 broken / exit 0 |
| `git diff b0cdfbd` 逐行读码（E3 @工作树，基线 `b0cdfbd`） | I-1..I-8 / D1-D6 / Phase 1-3 | ✅ 逐项命中，无越界 |
| S1 红态原始读数（历史 E1，IMPL §5 / 本文件 F1） | R9 / F5 先失败记录 | ✅ 5 failed / 6 passed 逐用例命中（不可重放——落码后基线已变，引原始记录非降级） |
| E2 探针（`%TEMP%\a10_a11_probe\probe.py` 9/9、`%TEMP%\lockprobe\probe_mod.py` 双平台） | R6 / D3 前提 / I-8 | ✅ Test-Path 均 True，可重放 |
| DOC 回写 hunk 锚点 + numstat + 残留 grep（E3/E1） | DOC1-DOC4 / X5 | ✅ L27/L332/L351/L542/L84/L404 全命中；4/4、1/1、1/1 零漂移；旧口径 grep = 0 |
| 编号订正一致性 grep（E1） | 订正记录 / P2-2 | ✅ 修正后残留 = 0（§5 表头 P2-2 已修） |
| 敏感信息/残留物扫描（E4，扫描范围：15 文件 diff 全文 + 仓内临时文件枚举） | 提交就绪性 | **发现 0 项**（公开测试常量非敏感；探针均在仓外） |

> 无「高等级可得却绑低等级」静默降级；零发现项均声明扫描范围（RULE-6c）。

---

## 12. 提交前异构复审记录（RULE-5，Step 10 执行）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| RULE-5 复审（独立 agent 只读，2026-12-08；实现者会话 Qwen4-Max，复审员独立会话——基座异质性按平台默认如实登记） | ADD 四阶段（§11.1）+ 门禁 8 条**独立重跑**（不采信自报）+ 取证矩阵审查（§11.2）+ 文档一致性抽查（CHANGELOG 逐字段 / DESIGN_p053 四处 / CHECKLIST 验算）+ 提交就绪性（工作树恰 10M+5?? / 敏感信息 0 / 残留物 0 / commit message 草案审核） | **PASS-WITH-COMMENTS**（0 P1 / **2 P2** / **4 P3**，可提交） | **P2-1** DESIGN 重试「≤3」vs 落码 5×0.1s → DESIGN L185/L204 同步（已修）；**P2-2** 本文件 §5 表头残留「Step 6 S4」→ 改「落码 S4 + Step 10 重跑」（已修）；**P3-1** §13 历史注补 inline 订正指引（已修）；**P3-2** IMPL §10.1「仅 4 测试文件」措辞收紧为「调用点」（已修）；**P3-3** DESIGN_p053 L351 `check_same_thread=True` 基线既有不准 → 登记 **O-8** 后续批（不扩围）；**P3-4** commit message 补「账本目录须本地磁盘」前提 + T-A10-05 归因收紧为「守护 api_worker.main 入口，全仓结论靠 grep」（提交时采纳）。全量读数 Step 10 重跑 **1873+1（238.48s）** 确认后提交 |

---

## 13. 验收统计（Step 10 定稿）

| 区块 | 条目 | 已验收 | 待执行 |
|---|---|---|---|
| §1 DoR | 9 | 9 | 0 |
| §2 DoD | 10 | 10 | 0 |
| §3 改动验收 | 11 | 11 | 0 |
| §4 测试验收 | 15 | 15 | 0 |
| §5 门禁 | 8 | 8 | 0 |
| §6 红→绿 | 4 | 4 | 0 |
| §7 文档同步 | 5 | 5 | 0 |
| §8 红线 | 6 | 6 | 0 |
| §10 Step 8 | 1 | 1 | 0 |
| §12 RULE-5 | 1 | 1 | 0 |
| **合计** | **70** | **70** | **0** |

> **Step 7 创建（2026-12-08）**：落码与门禁（执行时误标 Step 6，规范归属 Step 9，见下方订正注）已验证，59/70 勾选；剩余 11 项属 Step 8/9/10 动作（一致性复审 / 文档同步 / RULE-5），届时逐项回填并定稿。
> **Step 8 闭环（2026-12-08）**：一致性复审两轮 PASS（第 1 轮 1 P2 + 2 P3 全处置 → 第 2 轮机械判据 6/6 清零），§10 勾选，**60/70**。
> **Step 9 闭环（2026-12-08）**：DOC1-DOC4 回写完成（CHANGELOG 1 条 + DESIGN_p053 四处原位 4/4 + IMPL_p053 L84 + IMPL_p054 L404），X5 勾选，**65/70**；剩余 5 项属 Step 10（DOC5 / D10 / C4 / §12 RULE-5 / X6）。
> **Step 10 RULE-5 闭环（2026-12-08，feat 提交前）**：复审 PASS-WITH-COMMENTS（2 P2 + 4 P3 全处置），§11.1 ADD 四阶段 + §11.2 取证矩阵 + §12 回填，X6 勾选，**67/70**。
> **批次关闭（Step 10 完成，2026-12-08）**：feat `3a4398d`（15 files +1414/−19）+ CI run `48063776487` 五 job 全绿（test 3.11 4m11s / test 3.12 6m8s / install-check 56s / lock-check 8s / arch-check 51s）；docs 关闭提交完成 DOC5/D10/C4，验收定稿 **70/70**。
> **步次误标订正（2026-12-08，用户指正）**：本批 **Step 6（实施文档 review）曾被误标为「落码 TDD」而缺失**——已补做（IMPL §10.2 **PASS** 0 P1/0 P2/1 P3：版本核验表 12 行全 ✅ + 外部复用 §11 N/A 合法）+ 全链编号**追加式**订正（IMPL §10.1 改标 Step 9 证据 / §10.2 新增 / §11 新增；本文件 R4/R9/§6/§7 与表头；PROGRESS §3.154 订正记录）。落码 TDD 与 DOC1-DOC4 属 Step 9 / Step 10 内容**提前执行**，证据真实有效、偏差如实登记、历史记录不掩盖。规范本体 = SPEC_PROCESS.md（F:\Spec_Workflow，仓外权威源；历史文档惯例不构成先例权威）；防再犯纪律：每步开工先引规范 §工具与提示词契约表核对「输入 / 产物 / 证据出口」三要素。
