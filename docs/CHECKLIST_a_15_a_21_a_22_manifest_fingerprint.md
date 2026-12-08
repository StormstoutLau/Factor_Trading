# CHECKLIST — A-15 + A-21 + A-22：manifest 指纹稳定化 / 环境补全 / 路径归一

> **批次**：A-15 + A-21 + A-22（P3，合批；终审 §6 整改顺序第 6 位，manifest 小批）
> **日期**：2026-12-08
> **状态**：**批次关闭**——Step 10 完成（RULE-5 复审 PASS-WITH-COMMENTS 0 P1/**1 P2**/2 P3 全处置，见 §12；feat commit `82bf5ab` 推送 `27302d5..82bf5ab`，CI run `48002285215` 五 job 全绿：test 3.11 4m18s / test 3.12 6m10s / install-check 1m5s / lock-check 8s / arch-check 50s）；验收统计 **58/58** 全通过。
> **上游**：[RESEARCH](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md)（Step 2 两轮 PASS-WITH-COMMENTS，P3 全落回）/ [DESIGN](DESIGN_a_15_a_21_a_22_manifest_fingerprint.md)（Step 4 两轮 PASS-WITH-COMMENTS，P3 全落回）/ [IMPL](IMPL_a_15_a_21_a_22_manifest_fingerprint.md)（Step 6 两轮复审闭环：第 1 轮 0 P1/0 P2/2 P3；第 2 轮 0 P1/**2 P2**/3 P3，含 1 项越界已还原）
> **基线**：`27302d5`；collect **1840**；全量 **1839 passed + 1 skipped**；mypy **169 files 0**；black **359**；lint-imports **3 kept**；`uv lock --check` exit 0。
> **目标终态**：collect **1849**（+9）；全量 **1848 passed + 1 skipped**；mypy **169·0**；black **360**；lint/lock 不变；目标测试文件 **9/9**。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且引用链完整：RESEARCH（C-A15-01..05 / C-A21-01..03 / C-A22-01..07 / P1-P5 / R1-R4）→ DESIGN（D1-D8 / §4 落码 / §8 T- 设计）→ IMPL（C1-C4 / §3 落码 / S0-S4 / F-1..F-6）→ CHECKLIST（本文件回链三文档）。**证据**：四文件存在 + 链式互引 + 本文件表头三链接。
- [x] **R2** RESEARCH Step 2 复审闭环：第 1 轮 PASS-WITH-COMMENTS（0 P1/1 P2/3 P3）→ 第 2 轮 PASS-WITH-COMMENTS（0 P1/0 P2/2 P3），P1/P2 清零、P3 全落回。**证据**：RESEARCH §10。
- [x] **R3** DESIGN Step 4 复审闭环：第 1 轮 PASS-WITH-COMMENTS（0 P1/0 P2/3 P3）→ 第 2 轮 PASS-WITH-COMMENTS（0 P1/0 P2/3 P3），3/3 落位核验通过。**证据**：DESIGN §11。
- [x] **R4** IMPL Step 6 复审闭环：第 1 轮 PASS-WITH-COMMENTS（0 P1/0 P2/2 P3）→ 第 2 轮 PASS-WITH-COMMENTS（0 P1/**2 P2**/3 P3），P2 全部处置（越界 4 行已还原 HEAD 原值）。**证据**：IMPL §10。
- [x] **R5** 无未决 P1/P2；U-1..U-4 / O-1..O-3 均在 DESIGN §10 有处置（不实现/观察/文档声明）。**证据**：DESIGN §10 表。
- [x] **R6** 基线读数与 E2 探针已入档：基线见表头；E2 P1-P5 读数见 RESEARCH §3（dirty 不改指纹、环境五键、两目录指纹不等、callable 碰撞、unknown 不稳定）。**证据**：RESEARCH §3。
- [x] **R7** 落码前代码基线 `27302d5`；当前工作树改动面 = `core/manifest.py` + `tests/test_manifest.py`（L91）+ 新测试文件 + 四 docs + `M docs/PROGRESS.md`，无其他生产文件。**证据**：`git status --short`（2026-12-08）。
- [x] **R8** 目标测试文件 `tests/test_a15_a21_a22_manifest_fingerprint.py` 命名无冲突；`_FINGERPRINT_PATH_MARKER` / `_callable_descriptor` / `_stable_const` / `_dist_version` 四个新增符号全仓唯一。**证据**：`Grep`（2026-12-08）。
- [x] **R9** Step 6 落码 TDD 红→绿证据完整：S1 **8 failed / 10 passed**（逐用例符合 IMPL §5）→ S2 **18 passed**。**证据**：IMPL §10 / 本文件 §6。

---

## 2. DoD（批次关闭条件）

- [x] **D1** A-15③：`input_fingerprint` payload 增 `git_dirty`；同 commit 下 `dirty=False/True/None` 三态指纹两两互异。DoR：C1-e/C1-f；DoD：T-A15-01 通过。
- [x] **D2** A-15①：callable 进入指纹时改为 `module.qualname + src/code/consts` 说明符；不同实现（含同行双 lambda）指纹必异，同函数引用两次相同。DoR：C1-b/C1-c；DoD：T-A15-02 通过。
- [x] **D3** A-15②：未知对象改为 `<unserializable:module.QualName>` 稳定标记；两实例指纹相同，落盘无 `object at 0x…` 地址。DoR：C1-b；DoD：T-A15-03 通过。
- [x] **D4** A-21：`environment` 键集 5→8，新增 `scipy`/`sklearn`/`cvxpy`（`importlib.metadata`；缺失 `None` 不抛错）。DoR：C1-d；DoD：T-A21-01/02 通过。
- [x] **D5** A-22：指纹内 `Path → "<path>"`（`None` 保持 null）→ 同字节数据不同目录指纹相同；`audit_trace_dir` set/unset 差异保留；`data.dir`/`config` 落盘仍为绝对路径。DoR：C1-b/C1-f；DoD：T-A22-01/02/03 通过。
- [x] **D6** `MANIFEST_SCHEMA_VERSION` 1.0 → 1.1，消费方（streamlit 仅前缀展示）零改动。DoR：C1-a；DoD：T-S01 通过。
- [x] **D7** 既有测试零意外改动：`tests/test_manifest.py` 仅 L91 一处（`git diff` 单一 hunk），其余 8 例全绿。DoR：C2；DoD：T-R1 通过。
- [x] **D8** 门禁不回归：collect **1849**、全量 **1848+1**、mypy **169·0**、black **360**、lint **3 kept**、`uv lock --check` exit 0（G1-G7 见 §5）。
- [x] **D9** 回退点完整可逆（IMPL §4）：恢复 `core/manifest.py` + `tests/test_manifest.py` + 删除新测试文件即回 `27302d5` 行为；无依赖/数据/持久化变更。
- [x] **D10** 文档同步（Step 9）：CHANGELOG 一条 + `DESIGN_backtest_validation` §4.4/§5.2/L458 口径回写 + PROGRESS 收口，读数与实测一致（DOC1-DOC4）。

---

## 3. 接口/改动验收（C1-C4）

- [x] **C1** `core/manifest.py` 六子项与 IMPL §3.1 一一对应：C1-a 导入/schema 1.1（L14/15/20/32）；C1-b `_jsonable` 双模式（L39-L70，递归全透传、callable 先于 np）；C1-c `_stable_const`/`_callable_descriptor`（L73-L104，捕获面 `(OSError, TypeError)`）；C1-d `_dist_version`/8 键环境（L147-L171）；C1-e `_fingerprint` 四参（L178-L190）；C1-f `build_manifest` 双份 config + `caliber` 保持 display（L221-L235）。**DoR**：IMPL §3.1 / DESIGN §4；**DoD**：读回一致、18 passed。
- [x] **C2** `tests/test_manifest.py` 仅 L91 环境键集 8 键（black 多行）。**DoR**：IMPL §3.2；**DoD**：`git diff` 单 hunk，T-R1 通过。
- [x] **C3** `tests/test_a15_a21_a22_manifest_fingerprint.py` 9 例，ID/断言/monkeypatch 点与 IMPL §3.3 一致（仅 black 行宽与 docstring 微差，已记录可接受）。**DoR**：IMPL §3.3；**DoD**：9/9 通过。
- [x] **C4a** `CHANGELOG.md` 一条（manifest schema 1.1 + 指纹语义变化，行为变更、无数值影响）。**DoR**：IMPL §3.4；**DoD**：已落盘（`### Changed` 首条，含门禁读数与 CHECKLIST 链接）。
- [x] **C4b** `docs/DESIGN_backtest_validation.md` §4.4 / §5.2（L442-L456）/ L458 确定性声明回写。**DoR**：IMPL §3.4；**DoD**：schema 1.1、environment 8 键、`build_manifest` docstring 指纹口径、确定性声明（同 dirty/路径无关/环境不入指纹）均已落盘。
- [x] **C4c** `docs/PROGRESS.md` §3.152（Step 1-6 记录）+ §1.4.1 三行状态（Step 1-6）。**DoR**：IMPL §3.4；**DoD**：已落盘，diff 仅计划内 3 行（第 2 轮复审越界已还原）。

---

## 4. 测试/契约验收（9 例 + 3 项回归）

- [x] **T-A15-01** dirty 入指纹：`_git_info` 注入三态；`manifest["git"]["dirty"]` 与注入一致；`False/True/None` 指纹两两互异。**DoR**：C1-e/C1-f；**DoD**：通过。
- [x] **T-A15-02** callable 区分：`_callback_one` vs `_callback_two` 指纹异；同函数两次相同；同行双 lambda（`src` 同文本、`co_code` 同、`consts` `(None,1.0)` vs `(None,9.9)`）指纹异；`config` 仍 `"<callable>"`。**DoR**：C1-c；**DoD**：通过（S2 绿）。
- [x] **T-A15-03** 未知对象：两实例指纹相同；marker `startswith("<unserializable:")` 且 `endswith("._UnknownValue>")`；落盘无 `" object at 0x"`。**DoR**：C1-b；**DoD**：通过。
- [x] **T-A21-01** 环境键集 8 键；`scipy`/`sklearn`(=`scikit-learn`)/`cvxpy` 与 `importlib.metadata.version` 一致。**DoR**：C1-d；**DoD**：通过。
- [x] **T-A21-02** 缺失分发边界：patch `core.manifest.importlib.metadata.version` 抛 `PackageNotFoundError` → 三键 `None`、`numpy` 仍为字符串、不抛异常。**DoR**：C1-d；**DoD**：通过（红态失败原因与 Step 4 备注一致：patch 目标属性不存在）。
- [x] **T-A22-01** 路径无关：同字节 `close.pkl` 两目录 → sha256 相同、指纹相同。**DoR**：C1-b/C1-f；**DoD**：通过。
- [x] **T-A22-02** set/unset 护栏：`audit_trace_dir=None` vs `<tmp>/audit` → 指纹必异。**DoR**：C1-b；**DoD**：通过（S1 即为绿，防回归锁）。
- [x] **T-A22-03** 落盘护栏：`data.dir`、`config.data_dir`、`config.output_dir` 均为原绝对路径字符串。**DoR**：C1-b/C1-f；**DoD**：通过（S1 即为绿，防回归锁）。
- [x] **T-S01** `MANIFEST_SCHEMA_VERSION == "1.1"` 且 `manifest["schema_version"] == "1.1"`。**DoR**：C1-a；**DoD**：通过。
- [x] **T-R1** 既有 `tests/test_manifest.py` 9 例全绿；仅 L91 一处改动。**DoD**：`pytest tests/test_manifest.py -q` → 9 passed（含于 18 passed）。
- [x] **T-R2** `tests/test_p061_trace_seams.py` 的 T-B01（L150 off/on 指纹必异）/ T-B15（L499 同 cfg 相等）零回归。**DoD**：全量 1848+1 含此文件全绿。
- [x] **T-R3** 全量回归：**1848 passed + 1 skipped**（Step 6 首测 209.98s；Step 9 复跑 239.60s，同机无关 pytest 进程竞争致变慢、读数一致），与「基线 1839+1 + 新增 9」精确一致。**DoD**：E1 实测。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 项 | 目标 | 实测（2026-12-08，Step 9 复跑） | 状态 |
|---|---|---|---|---|
| **G1** | collect | 1849 | **1849**（3.92s） | ✅ |
| **G2** | 全量 | 1848 passed + 1 skipped | **1848 passed + 1 skipped**（239.60s；同机存在无关 Anaconda pytest 进程竞争，较 Step 6 的 209.98s 慢，读数一致） | ✅ |
| **G3** | mypy（CI 目标串） | 169 files 0 errors | **169 files, 0 errors** | ✅ |
| **G4** | black | 360 unchanged | **360 files would be left unchanged** | ✅ |
| **G5** | lint-imports | 3 kept, 0 broken | **3 kept, 0 broken**（93 files / 196 deps） | ✅ |
| **G6** | uv lock | exit 0 | **exit 0**（Resolved 124 packages，2ms） | ✅ |
| **G7** | 本批定向 | 18 passed | **18 passed**（Step 6 实测；Step 9 代码零变更） | ✅ |

---

## 6. 红→绿证据（TDD）

| ID | 步骤 | 命令 | 读数 | 状态 |
|---|---|---|---|---|
| **F1** | S1 红（C2+C3，未改 C1） | `pytest tests/test_manifest.py tests/test_a15_a21_a22_manifest_fingerprint.py -q` | **8 failed / 10 passed**（新文件 7 fail + `test_manifest_fields` 1 fail；T-A22-02/03 护栏通过；T-A21-02 失败原因为 `core.manifest.importlib` AttributeError，与 Step 4 预判一致） | ✅ |
| **F2** | S2 绿（落 C1） | 同 F1 | **18 passed** | ✅ |
| **F3** | S3 门禁 | §5 G1-G7 | 全绿 | ✅ |

---

## 7. 文档同步验收（Step 9 执行，Step 10 同提交）

- [x] **DOC1** `CHANGELOG.md` 新增一条：manifest schema **1.1**；指纹纳入 `git.dirty`、路径位置无关、callable 说明符化；`environment` 增三键；行为变更、无数值影响。
- [x] **DOC2** `docs/DESIGN_backtest_validation.md` §4.4：补注指纹 payload 与路径归一规则、`build_manifest` 签名不变。
- [x] **DOC3** 同文件 §5.2 示例：`schema_version → "1.1"`、`environment` 三键；L458 确定性声明按 IMPL §3.4 改写。
- [x] **DOC4** `docs/PROGRESS.md`：§3.152 追加 Step 7-9 记录 + §1.4.1 三行推进至 Step 1-9（Step 10 翻 done 属收尾项）。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** 无 P1/P2 未决：三文档复审链 P1/P2 全部清零（RESEARCH 1 P2、IMPL 2 P2 均已处置并复核）。
- [x] **X2** 改动面不越界：仅 `core/manifest.py` + `tests/test_manifest.py`（L91）+ 新测试文件 + docs；无 `core/config.py` / `engine_v2.py` / `web/**` / `live/**` / `services/**` 改动。
- [x] **X3** 无数值路径影响：manifest 不被任何回测/优化/评分路径消费（RESEARCH C-A22-06）；全量 1848+1 与基线 +9 精确一致。
- [x] **X4** 无新增依赖、无数据迁移、无持久化格式破坏：`importlib.metadata`/`inspect`/`types` 均标准库；`manifest.json` 顶层键集不变。
- [x] **X5** 提交前 RULE-5 异构复审通过（2026-12-08 执行，见 §12；PASS-WITH-COMMENTS 0 P1/1 P2/2 P3，P2-1 已修正）。

---

## 9. 未决项与观察（承接 DESIGN §10）

| ID | 内容 | 处置 |
|---|---|---|
| U-1 | callable 说明符跨 Python 版本稳定性 | 不承诺；文档声明「同大版本内可比」 |
| U-2 | 未知对象稳定标记碰撞 | 接受；仅影响区分度 |
| U-3 | `dirty=True` 不刻画脏内容 | 不实现；O-2 候选 |
| U-4 | `git status` 2s 超时 → `dirty=None` 与「干净」不可区分 | 保持现状，契约注明三态 |
| O-1 | `environment` 入指纹 | 不实现（D5） |
| O-2 | `dirty_files` 明细 | 不实现，登记备查 |
| O-3 | `_stable_const` 的 `opaque` 常量仅记类型名 | 不实现更深编码 |
| U-5 | `_jsonable` 指纹侧 set→list 转换不排序，顺序受 PYTHONHASHSEED 影响 | RULE-5 P3-1 登记：当前 `BacktestConfig` 无 set 字段（Grep 实测零匹配），实际影响为零；不实现排序 |

---

## 10. Step 8 一致性复审记录（2026-12-08，闭环）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 一致性复审（独立 agent，只读） | 六条主线：编号系统跨文档（C-*→D→C→T→U/O→G→R 逐 ID 无缺号/重号/漂移）；读数跨文档（collect/全量/mypy/black/红绿态/E2 布尔读数四处同值）；状态时序（四文档表头 + 三处复审记录 + §13 统计 + PROGRESS 互洽，待执行项分工清晰）；落码与文档抽查（schema/`_jsonable` 签名/环境键集/`_fingerprint` 形参/双 config 装配逐行命中，测试 9 例 ID 一一对应）；链接有效性（含行号锚点全命中）；E3 事实回归（5 处基线行号对照 `27302d5` 全成立） | **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 5 P3） | **P2-1** PROGRESS §3.152「`core/manifest.py`（+100/−24）」diff 统计失实（`--numstat` 实测 **+84/−16**，疑将 stat 总变更 100 误读为插入数）→ 已更正；**P3-1** 同处 dirty 行号 L91-93→L92-93，已同步；**P3-2** RESEARCH 表头「DESIGN 待创建」时滞 → 已加链接改「已创建」；**P3-3** IMPL §4「`jsonable`」缺下划线 + 「既有 5 处调用」与 §2.1 六处矛盾 → 已改 `_jsonable` + 「基线 6 处/落码后 7 处」；**P3-4** DESIGN §10 O-3 未注明系设计阶段新增 → 已补「源于 D7」；**P3-5** DESIGN §5「现行 L167」行号口径 → 已改「基线 L167」。全部落回，无未决 |

---

## 11. ADD 取证矩阵

| 缺陷 | 根因（E3，`27302d5`） | 落码（C1） | 测试（T-） | 门禁（G） | 闭环 |
|---|---|---|---|---|---|
| **A-15①** callable 碰撞 | `_jsonable` L49-50 折叠 `"<callable>"` | C1-b/C1-c 双模式 + 三段说明符 | T-A15-02 | G2/G7 | ✅ |
| **A-15②** unknown 不稳定 | L55-56 `repr` 含地址 | C1-b 稳定 marker | T-A15-03 | G2/G7 | ✅ |
| **A-15③** dirty 未入指纹 | `_git_info` L92-93 产出、L162 只传 commit | C1-e/C1-f payload 增 `git_dirty` | T-A15-01 | G2/G7 | ✅ |
| **A-21** 环境缺三键 | `_environment` L99-112 五键 | C1-d `_dist_version` + 8 键 | T-A21-01/02 | G2/G7 | ✅ |
| **A-22** 指纹含绝对路径 | `_jsonable` L37-38 + `build_manifest` L157/L162 | C1-b `"<path>"` + C1-f 双份 config | T-A22-01/02/03 | G2/G7 | ✅ |

---

## 12. 提交前异构复审记录（RULE-5，Step 10 执行）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| RULE-5 复审（独立 agent，只读，2026-12-08） | 五条主线：git 实测与声明一致性（status 5 M + 5 ??；numstat manifest.py **84/16**、test_manifest.py **10/1** 单 hunk、CHANGELOG 1/0、DESIGN_backtest_validation 10/6、PROGRESS 22/3）；core 语义逐行抽查（`_jsonable` 双模式 / `_callable_descriptor` 三段哈希 / `_fingerprint` 含 dirty 三态 / `_canonical_json` / `_environment` 8 键 / `build_manifest` 双 config / schema 1.1）；新测试 9 例 ID 一一对应且无十六进制断言；跨文档读数与语义一致性（CHANGELOG/四 docs/PROGRESS/DESIGN_backtest_validation 无矛盾）；门禁独立实测（定向 pytest **18 passed** 6.04s / mypy **169 files 0** / black **360** / lint-imports **3 kept** / `uv lock --check` exit 0；全量与 collect 未重跑守红线） | **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 2 P3） | **P2-1** §13 统计表分区行时点混杂（Step 7 快照与合计 56/2 不闭合，分区实加 49≠56）→ 已统一刷新至定稿时点 58/58；**P3-1** `_jsonable` 指纹侧 set→list 不排序（PYTHONHASHSEED 敏感；当前 config 无 set 字段，实测零影响）→ 登记 §9 U-5；**P3-2** collect/全量未独立重放（红线禁全量）→ 留待 CI 终验 |

---

## 13. 验收统计（Step 10 RULE-5 后定稿）

| 区块 | 条目 | 已验收 | 待执行 |
|---|---|---|---|
| §1 DoR | 9 | 9 | 0 |
| §2 DoD | 10 | 10 | 0 |
| §3 改动验收 | 6 | 6 | 0 |
| §4 测试验收 | 12 | 12 | 0 |
| §5 门禁 | 7 | 7 | 0 |
| §6 红→绿 | 3 | 3 | 0 |
| §7 文档同步 | 4 | 4 | 0 |
| §8 红线 | 5 | 5 | 0 |
| §10 Step 8 | 1 | 1 | 0 |
| §12 RULE-5 | 1 | 1 | 0 |
| **合计** | **58** | **58** | **0** |

> **定稿（2026-12-08，RULE-5 后）**：58/58 全部验收。RULE-5 P2-1（分区行时点混杂、合计 56/2 与分区实加 49 不闭合）已按本表统一至定稿时点修正。
