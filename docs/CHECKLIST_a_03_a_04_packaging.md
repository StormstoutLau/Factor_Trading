# CHECKLIST — A-03 + A-04 合批：打包声明补全 / 安装态 CI + 依赖分层修正

> **批次**：A-03（P1）+ A-04（P2）
> **日期**：2026-12-07
> **状态**：**批次关闭**——Step 10 完成 + D7/X8 闭环（commit `2739b92` 推送，CI run `47818024883` 五 job 全绿，含新增 `install-check` 49s）；验收统计 62/62 全通过。
> **上游**：[RESEARCH](RESEARCH_a_03_a_04_packaging.md) / [DESIGN](DESIGN_a_03_a_04_packaging.md) / [IMPL](IMPL_a_03_a_04_packaging.md)
> **基线**：`5949581`；collect **1820**；全量 **1819 passed + 1 skipped**；mypy **168 files 0**；black **356**；lint-imports **3 kept**；`uv lock --check` exit 0。
> **目标终态**：collect **1820**（Δ=0）；全量 **1819+1**；wheel 顶层 **12 项**；安装态 import **12 项** + `factor-trading --help` exit 0；lock diff ⊆ **15 项**白名单；其余门禁读数不变。

---

## 1. DoR（进入 Step 9 前置）

- [x] **R1** 四文档齐全且互相引用（双向）：RESEARCH（C-A03/C-A04/P1-P5）、DESIGN（D1-D11 / §4 全码 / §8 T-）、IMPL（C1-C8 / S0-S6）、CHECKLIST（本文件）。
- [x] **R2** RESEARCH Step 2 复审记录已回填（两轮 PASS-WITH-COMMENTS，P1/P2 清零）。
- [x] **R3** DESIGN Step 4 复审记录已回填（FAIL→修订→PASS，P1/P2 清零）。
- [x] **R4** IMPL Step 6 复审记录已回填（PASS-WITH-COMMENTS→修订→PASS，P1/P2 清零）。
- [x] **R5** 无未决 P1；U-A03-1..3 / O-A03-1..4 / U-A04-1 / O-A04-1..3 均在 DESIGN §10 有处置。
- [x] **R6** 基线读数已记录（本文件表头）；E2 探针 P1-P5 已入 RESEARCH §3。
- [x] **R7** 代码基线 `5949581`；当前工作树仅有本批 4 份文档（RESEARCH/DESIGN/IMPL/CHECKLIST），零生产代码改动。
- [x] **R8** Step 8 四文档一致性复审完成（两轮：PASS-WITH-COMMENTS → PASS，P1/P2 清零），机械读数入档 §10。

---

## 2. DoD（批次关闭条件）

- [x] **D1** wheel 顶层恰为 `{11 顶层包 + cli.py}`（12 项），无 `tests/`、无 `Factor_Trading_v3_0`（T-A03-01 / G12）。
- [x] **D2** 干净 venv 全依赖安装后，12 项 import 全部成功且 cwd 不在仓库根（T-A03-02 / G13）。
- [x] **D3** `factor-trading --help` exit 0，不再出现 `No module named 'cli'`（T-A03-03 / G14）。
- [x] **D4** editable 形态不回归：cwd 外 `pip install -e .` 后 import + CLI 可用（T-A03-04 / G15）。
- [x] **D5** `dependencies` 无 `celery/sqlalchemy/pymysql/psycopg2-binary/pytest`；`dev` extra 含 `pytest`（T-A04-02 / G13 依赖核验）。
- [x] **D6** `uv lock` 重解析后 `uv lock --check` exit 0，diff ⊆ 15 项白名单且共用者保留（T-A04-01 / G11）。
- [x] **D7** 行为零回归：全量 **1819+1**、collect **1820**、子集 11/38/8/25/80、P-015 28+1 不变（T-A04-03 / G1-G7、G16）。CI run `47818024883` `test (3.12)` 5m27s / `test (3.11)` 4m22s 双矩阵复证。
- [x] **D8** ADR-016 决策②修订、README 安装节、CHANGELOG 两条、根/core docstring 同步（DOC5-DOC7）。
- [x] **D9** 回退点（IMPL §4）完整可逆；接口-回退绑定齐全；无数据迁移、无运行期残留。
- [x] **D10** 无未登记派生需求（DR-1 README 解释器段版本行已登记于 IMPL §9，由 C5 涵盖）；U/O 处置与 DESIGN §10 一致；X7（无新依赖/无新增用例）与 X9（无未取证 ✅）由 D8 + §5/§6 落实涵盖。

---

## 3. 配置/文档改动验收（C1-C8）

- [x] **C1** `pyproject.toml` 依赖段删除 4 死依赖 + `pytest`（`redis` 保留；dev extra 的 pytest 不动）。
- [x] **C2** `[tool.setuptools]` = `py-modules=["cli"]`；`[tool.setuptools.packages.find]` 的 `where/exclude/include` 与 IMPL §3.2 逐字一致；`packages` 数组与 `package-dir` 已删除。
- [x] **C3** `.github/workflows/tests.yml` 末尾新增 `install-check`，与 DESIGN §4.4 / IMPL §3.3 逐字一致，无 `continue-on-error`。
- [x] **C4** `uv.lock` 由 `uv lock` 再生（非手改），diff 与白名单一致（G11）。
- [x] **C5** README Installation/Pip 块含 `pip install .` / `.[dev,services]` / 3 个 editable 行 + pytest/testpaths 说明；`Python 3.11+` 与 CI `3.11 / 3.12` 对齐。
- [x] **C6** DECISIONS.md ADR-016 追加「2026-12-07 修订（A-03）」块，决策①不变、②被取代。
- [x] **C7** CHANGELOG `[Unreleased] → Changed` 两条（A-03 / A-04），读数与 Step 9 实测一致。
- [x] **C8** 根/core `__init__.py` docstring 仅保留 `from core…` 示例；`__version__` / `__api_version__` 未动。

---

## 4. 测试/契约验收（T-A03 / T-A04 + 兼容）

- [x] **T-A03-01** wheel 顶层白名单：`uv build --wheel` + zipfile 断言 = 12 项（§4.2 集合逐字相等）；`tests/` 0 项；无 `Factor_Trading_v3_0`。
- [x] **T-A03-02** 安装态 import：干净 venv `pip install <wheel>`（全依赖）→ `python -I -c "import …12 项"` 输出 `install-import-ok`，exit 0。
- [x] **T-A03-03** console script：`install-venv/bin/factor-trading --help` exit 0，无 `ModuleNotFoundError`。
- [x] **T-A03-04**（探针，非 CI）editable：仓库外 venv `pip install -e .` → cwd 外 import core/live/services/cli + `--help` 全成功。
- [x] **T-A04-01** 锁文件一致：`uv lock --check` exit 0；`git diff uv.lock` 删除集合 ⊆ 15 项白名单，白名单外零版本/哈希变更。
- [x] **T-A04-02** 依赖声明：`dependencies` 无四依赖与 pytest；`dev` extra 有 pytest；`uv tree`/`pip show` 不出现四依赖根需求。
- [x] **T-A04-03** 行为不回归：全量 **1819 passed + 1 skipped**；collect **1820**。
- [x] **T-C1** 子集不变：`-k a05` **11** / `-k p060b` **38** / HM **8** / golden **25 零 diff**。
- [x] **T-C2** `NUMBA_DISABLE_JIT=1` 子集 **80 passed** 不变。
- [x] **T-C3** P-015 B1-B5 复放 **28 断言 + 1 豁免** 不变。
- [x] **T-C4** 源码 cwd 形态不回归：仓库根 `python -c "import core, live, services, cli"` exit 0（既有开发路径）。

---

## 5. 门禁验收（E1 命令 + 目标读数）

| ID | 命令（Windows 本地；CI 同款语义） | 目标 | 实测（Step 9） |
|---|---|---|---|
| G1 | `$env:MPLBACKEND="Agg"; python -m pytest -q` | **1819 passed + 1 skipped** | **1819 passed + 1 skipped**（355.42s） |
| G2 | `python -m pytest -q --collect-only` | **1820** | **1820 collected**（54.34s） |
| G3 | `python -m pytest -q -k a05` | **11** | **11 passed** |
| G4 | `python -m pytest -q -k p060b` | **38** | **38 passed** |
| G5 | `python -m pytest tests/test_p054_health_metrics.py -q` | **8** | **8 passed** |
| G6 | `python -m pytest -q -k golden` + `git status --short tests/golden` | **25 passed** + 空输出 | **25 passed**（25.47s）+ 空输出 |
| G7 | `NUMBA_DISABLE_JIT=1` reference + a01a + a01b + a01b3 + a01c 子集 | **80 passed** | **80 passed**（3.22s） |
| G8 | mypy（CI 同款目标，IMPL/tests.yml 列表） | **168 files, 0 errors** | **168 files, 0 errors** |
| G9 | `python -m black --check .` | **356 unchanged** | **356 files unchanged** |
| G10 | `lint-imports` | **3 kept / 0 broken** | **3 kept / 0 broken** |
| G11 | `uv lock --check` + `git diff --stat uv.lock` | exit 0；diff ⊆ 15 项白名单 | **exit 0**（124 packages）；**317 删除 / 0 新增**，15 项恰为白名单 |
| G12 | `uv build --wheel --out-dir <tmp>` + zipfile 断言（IMPL §3.3） | 顶层恰 **12 项**；`wheel-contents-ok` | **12 项 / 145 文件**；`wheel-contents-ok`（清理 stale build 后） |
| G13 | 干净 venv 全依赖 `pip install <wheel>` + `python -I -c "import …12 项"`（cwd=仓库外） | `install-import-ok`，exit 0 | **`install-import-ok`**；四依赖/pytest `find_spec` 全 False |
| G14 | `<venv>/Scripts/factor-trading --help`（cwd=仓库外） | exit 0 | **exit 0** |
| G15 | 仓库外 venv `pip install -e .` → cwd 外 import + `--help` | 全成功 | **`editable-import-ok`**、`--help` exit 0、`cli.__file__` = 源码树 |
| G16 | P-015 B1-B5 export/run/verify | **28 断言 + 1 豁免** 不变 | **28 断言 0 失败 + 1 豁免**，exit 0 |

> 红态基线（S1，直接复用 RESEARCH P1-P4）：wheel 顶层 `{Factor_Trading_v3_0, *.dist-info}`；`--help` exit 1 / `No module named 'cli'`。

---

## 6. 红→绿证据（F5，Step 9 实测）

- [x] **F5-S1（红）** 仅落 C3 job、`pyproject` 未动：本地同形复放 wheel 断言失败 + console 红。读数：wheel 顶层 `['Factor_Trading_v3_0']`（`HAS_CLI=False` / `HAS_LIVE=False`，AssertionError）；`import cli` 与 `factor-trading --help` 均 **exit 1** / `ModuleNotFoundError: No module named 'cli'`。
- [x] **F5-S2（绿）** C2 打包段后：G12 断言通过（12 项）；全新 venv 全依赖安装 → G13/G14 绿。读数：首跑 **13 顶层**（stale `build/lib/Factor_Trading_v3_0`）→ 清理 `build/`/`*.egg-info` 后 **12 顶层 / 145 文件**；`install-import-ok`；`--help` exit 0。
- [x] **F5-S3（绿）** C1 删依赖 + `uv lock` 后：G11 绿；重复 G13/G14 仍绿。读数：`uv lock --check` exit 0（**139 → 124** packages）；diff **317 删除 / 0 新增**，15 项恰为白名单；`venv_final` import/console 绿、`metadata.version=3.0.0`、四依赖与 pytest 全 False。
- [x] **F5-S4（绿）** C5-C8 文档后：G8/G9/G10 读数不变。读数：mypy **168·0** / black **356** / lint **3 kept**。
- [x] **F5-S5（绿）** 全量门禁：G1-G7、G15、G16 读数入档。读数：**1819+1** / **1820** / **11 / 38 / 8 / 25 / 80** / P-015 **28+1** / editable 探针成功。
- [x] **F5-S6** `build/` 与 `*.egg-info/` 清理；`git status` 仅预期文件。读数：**8 修改 + 4 新文档**，无构建残留。

---

## 7. 文档同步验收（Step 10 同提交）

- [x] **DOC1** `docs/RESEARCH_a_03_a_04_packaging.md`（含 Step 2 两轮复审）。
- [x] **DOC2** `docs/DESIGN_a_03_a_04_packaging.md`（含 Step 4 两轮复审）。
- [x] **DOC3** `docs/IMPL_a_03_a_04_packaging.md`（含 Step 6 两轮复审 + Step 9 读数回填）。
- [x] **DOC4** 本 CHECKLIST（Step 8/9/10 勾选与 ADD 矩阵回填）。
- [x] **DOC5** `docs/PROGRESS.md`：§1.2 快照 + §1.4.1 A-03/A-04 行 + §3.149 批次记录。
- [x] **DOC6** `CHANGELOG.md`：A-03 / A-04 两条（Changed）。
- [x] **DOC7** `README.md` 安装节 + ADR-016 修订 + 根/core docstring 与新安装形态一致；无过期示例。

---

## 8. 红线（任一不满足即不得关闭）

- [x] **X1** wheel 顶层恰 12 项；`tests/` 0 项；`Factor_Trading_v3_0` 不存在（G12）。
- [x] **X2** 安装态断言防假绿三要素全部成立：cwd 在仓库外 + `python -I` + 全依赖安装（G13/G14）。
- [x] **X3** 必装依赖无四死依赖与 pytest；dev extra 有 pytest（G13 依赖核验 + pyproject diff）。
- [x] **X4** lock diff ⊆ 15 项白名单；`click` / `python-dateutil` / `typing-extensions` / `tzdata` 等共用者保留；`uv lock --check` exit 0（G11）。
- [x] **X5** 运行期零行为变化：全量与全部子集读数不变、golden 零 diff（G1-G7、G16）。
- [x] **X6** 源码 cwd / editable / wheel 三形态导入路径一致（G13、G15、T-C4）。
- [x] **X7** 无新增第三方依赖；不新增 pytest 用例与 `scripts/` 文件（collect Δ=0）。
- [x] **X8** 文档与配置同提交；ADR-016 + CHANGELOG 明示安装集合收缩与 CLI 入口修复。读数：commit `2739b92` 13 文件同提交（CHANGELOG Changed 两条明示 wheel 结构变更 + 必装收缩）；CI run `47818024883` 五 job 全绿（install-check 49s / test 3.12 5m27s / test 3.11 4m22s / lock-check 7s / arch-check 49s）。
- [x] **X9** 无未取证 ✅；红→绿两读数真实入档（§6）。

---

## 9. 未决项与观察（承接）

| ID | 事项 | 本批处置 |
|---|---|---|
| U-A03-1 | 双路径 import 身份分裂 | D2 移除 `Factor_Trading_v3_0` 命名空间后消失 |
| U-A03-2 | editable 行为 | T-A03-04 / G15 探针复验 |
| U-A03-3 | cli 任意 cwd 路径解析 | 安装态 `--help` 在仓库外验证（G14）；`cmd_dashboard` 路径随包内 `web/` 解析，不在本批扩展验收 |
| U-A04-1 | lock 重解析漂移 | G11 diff 白名单；超集回退重锁 |
| O-A03-1 | PyPI/twine/版本单源 | 不实现 |
| O-A03-2 | extras 细分（data/plot） | 不实现 |
| O-A03-3 | A-17 black/覆盖率门禁 | 不实现 |
| O-A03-4 | build/egg-info 残留 | S0/S6 清理（不入提交） |
| O-A04-1 | 依赖下限审计 | 不实现 |
| O-A04-2 | 死依赖再引入守卫 | 不实现（可并入 A-17） |
| O-A04-3 | dependabot | 不实现 |

---

## 10. Step 8 一致性复审记录

**机械读数（Step 8 前置，主会话采集）**：四文档双向链接 12 处全部可达（RESEARCH L6 → DESIGN L5/L6 → IMPL L5/L6 → CHECKLIST L6，反向互指）；关键数字锚点（15 项 / 12 项 / 1820 / 1819 passed + 1 skipped / 168 files / 356 unchanged / 3 kept）四文件合计 **71 处**命中。

**第一轮（2026-12-07，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 5 P3。核对结论：11 顶层包经 Glob 实测恰 11 项、3 子包断言属实；pyproject 终态块（DESIGN §4.1 ↔ IMPL §3.2）与 install-check YAML（§4.4 ↔ §3.3）、ADR-016 修订块（§4.5 ↔ §3.6）逐字一致；代码现状行号（pyproject L41-45/L52/L87-98、uv.lock 项目段 L845-871、README、DECISIONS L155-161、tests.yml）全部吻合；IMPL §7 全部 14 行 ↔ G1-G16 覆盖且读数一致；§13 计数基 15/10/8/9/6/4/10=62 与各节条目吻合；15 项白名单经 uv.lock 依赖边实测闭包核验成立（`click` 由 black/uvicorn/import-linter 共用、`python-dateutil`/`tzdata` 由 pandas 共用、`mako` 不在 lock）。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | README 解释器段 Python 版本行（L268）为 DESIGN D10 未声明的派生改动，与 IMPL §9「预计无新增」矛盾 | 已三处闭环：DESIGN D10 补注派生来源、IMPL §9 登记 **DR-1**（事实依据 pyproject L10 + tests.yml L16）、CHECKLIST D10 注明由 C5 涵盖 |
| P3-1 | DESIGN §7 R-7 eager-import 枚举漏 `filter`（`filter/__init__.py` 8 处 import） | 已补 `filter`（缓解措施「全依赖安装」不变） |
| P3-2 | DESIGN L5「两轮复审 PASS」与 RESEARCH §10 实录「PASS-WITH-COMMENTS」状态词不一致 | 已对齐为 PASS-WITH-COMMENTS |
| P3-3 | DESIGN §4.6 注释措辞与 IMPL §3.5(a) 非逐字 | DESIGN 已注「终稿措辞以 IMPL §3.5(a) 为准」 |
| P3-4 | RESEARCH C-A03-05「影响段记录 cwd 形态」失准（实际在决策段 L160） | 已改「决策段（L160）」；§10 历史 P3-1 记录保留不改写 |
| P3-5 | X7/X9 无对应 DoD 行（展示层面） | CHECKLIST D10 已注明 X7/X9 由 D8 + §5/§6 落实涵盖 |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS**。6 项修订逐条核实落回（DESIGN L5/L55/L193/L242、IMPL L381、RESEARCH L41、CHECKLIST L36）；RESEARCH §10 历史记录未被改写；§13 计数基与关键数字（12 项/15 项/1820/1819+1/168/356）未被误改。

**Step 8 结论：第一轮 1 P2 / 5 P3 全部处置，第二轮 PASS，P1/P2 清零，机械读数入档。可进 Step 9（TDD 红→绿）。**

---

## 11. Step 10 ADD 取证矩阵（Step 9 预填，Step 10 定稿）

| 红线 / 验收 | 命令或检查 | 读数 | 证据 | 等级 |
|---|---|---|---|---|
| X1 / D1 wheel 白名单 | G12 | **12 项 / 145 文件**；无 `tests/`、无 `Factor_Trading_v3_0` | 构建产物 zipfile namelist | E2 |
| X2 / D2 安装态 import | G13 | **`install-import-ok`**（2 个干净 venv） | 干净 venv `python -I` 输出 | E1 |
| X2 / D3 console | G14 | **exit 0** | `factor-trading --help` | E1 |
| X4 / D6 lock 收敛 | G11 + `git diff uv.lock` | **317 删除 / 0 新增**；139 → **124** packages；15 项恰为白名单 | uv.lock diff | E1 |
| X3 / D5 依赖声明 | pyproject grep + 安装态 `find_spec` | 四依赖与 pytest 在 `dependencies` 与 venv 中均 **不存在**；dev extra 有 pytest | `pyproject.toml` / lock 项目段 L763-845 | E1 |
| X5 / D7 行为不回归 | G1-G7、G16 | **1819+1 / 1820 / 11 / 38 / 8 / 25 / 80 / 28+1** | pytest 日志 | E1 |
| X6 / D4 三形态一致 | G13 + G15 + T-C4 | wheel/editable/cwd 三种导入全成功 | 三类 import smoke | E1/E2 |
| C1-C8 改动落盘 | `git diff --stat` + 配置读回 | **8 修改**（+82/−343）+ 4 新文档 | 本批 diff | E1 |
| DOC1-DOC7 同步 | DOC1-5/6/7 已落盘；DOC4 本次定稿 | **7/7 完成**（RESEARCH/DESIGN/IMPL/CHECKLIST/PROGRESS/CHANGELOG/README+ADR+docstring） | `git status` / 文件读回 | E1 |
| 红→绿 | §6 F5-S1..S6 | 红：wheel 1 顶层 / console exit 1；绿：12 顶层 / exit 0 / 全门禁 | 两态读数 | E1 |

---

## 12. 提交前异构复审记录（RULE-5）

**（2026-12-07，独立 agent 只读重放，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 2 P3。

- **ADD 四阶段审计全 PASS**：Phase 0 Spec 质量门（D1-D11 含拒绝方案+代价，约束可机械测试）；Phase 1 完整性（11 决策逐条在 diff 落实）；Phase 2 忠实度（无静默偏离；DR-1/DR-2 已登记，PROGRESS diff 属 DOC5 声明产物）；Phase 3 必要性（每 hunk 映射 D/C/DOC，生产 .py 零逻辑改动属实）；Phase 4 语义（防假绿三要素真实成立，失败即红）。
- **E1 门禁重放（全复现一致）**：`-k a05` **11** / `-k p060b` **38** / HM **8** / `-k golden` **25**（`git status --short tests/golden` 空）/ mypy **168 files 0** / black **356 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0（Resolved **124**）/ `git diff uv.lock` 删除集恰 **15 项**（317−/0+）/ pyproject diff 恰删 5 行（redis 保留）/ 全仓 `Factor_Trading_v3_0` **0 命中** / **全量重放 1819 passed + 1 skipped**（177.27s）。
- **E3 静态对照**：tests.yml 新 job 与 DESIGN §4.4 / IMPL §3.3 逐字一致且 YAML 可解析（jobs = test/lock-check/arch-check/install-check）；README 5 行 + 注记、ADR-016 修订块、CHANGELOG 两条读数、两个 docstring 与 IMPL §3.5-§3.8 一致；PROGRESS §1.2 / §1.4.1 / §3.149 与四文档一致；IMPL §4 回退链完整可逆。
- **P3 处置**：①CHECKLIST §11/§13 定稿滞后于 DOC5 落盘 → 本次 Step 10 定稿同步（DOC4/DOC5 勾选、§12 回填、§13 收敛 60/2）；②tests.yml 文件尾缺换行 → 已补（不阻断）。

---

## 13. 验收统计（Step 9 预填，Step 10 定稿）

> 统计口径（RULE-2）：按本文件逐项核对填写；每行 `总数 = 通过 + 失败 + 待办`，总计列求和；禁止事后推算。计数基：文档一致性 = R1-R8 + DOC1-DOC7；功能 = D1-D10；接口 = C1-C8；不变式 = X1-X9；错误处理 = F5-S1..S6；兼容性 = T-C1..T-C4；ADD 审计 = §11 矩阵 10 行。

| 类别 | 总数 | 通过 | 失败 | 待办 |
|---|---|---|---|---|
| 文档一致性 | 15 | 15 | 0 | 0 |
| 功能 | 10 | 10 | 0 | 0 |
| 接口 | 8 | 8 | 0 | 0 |
| 不变式 | 9 | 9 | 0 | 0 |
| 错误处理 | 6 | 6 | 0 | 0 |
| 性能 | 0 | 0 | 0 | 0 |
| 兼容性 | 4 | 4 | 0 | 0 |
| ADD 审计 | 10 | 10 | 0 | 0 |
| **总计** | **62** | **62** | **0** | **0** |

> **Step 7 预填注**：文档一致性已成立 10 项 = R1-R7（四文档+三份复审记录齐备、U/O 有处置、基线已记录、工作树干净）+ DOC1-DOC3（RESEARCH/DESIGN/IMPL 落盘）；待办 5 项 = R8（Step 8 复审）+ DOC4-DOC7（CHECKLIST 定稿/PROGRESS/CHANGELOG/README/ADR/docstring）。其余类别在 Step 9-10 逐项回填。
>
> **Step 8 更新（2026-12-07）**：R8 已成立（两轮复审 PASS，见 §10）→ 文档一致性通过 **11** / 待办 **4**（DOC4-DOC7 随 Step 9-10 同提交闭合）。
>
> **Step 10 定稿注（2026-12-07）**：ADD 四阶段审计 + 提交前异构复审（RULE-5）PASS-WITH-COMMENTS（0 P1 / 0 P2 / 2 P3 已处置，§12）；DOC1-DOC7 全部落盘，文档一致性 **15/15**；ADD 审计 10 行依据 = §11 矩阵读数（Step 9 实测）+ §12 四阶段审计确认。
>
> **批次关闭注（2026-12-07）**：commit `2739b92`（13 文件，+1233/−346）推送 `origin/master`（`5949581..2739b92`）；CI run `47818024883` **五 job 全绿**（install-check 49s / test 3.12 5m27s / test 3.11 4m22s / lock-check 7s / arch-check 49s）；D7/X8 闭环，统计收敛 **62/62**。
