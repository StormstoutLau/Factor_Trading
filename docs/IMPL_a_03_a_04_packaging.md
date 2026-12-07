# IMPL — A-03 + A-04 合批：打包声明补全 / 安装态 CI + 依赖分层修正（Step 5-6）

> **批次**：A-03（P1）+ A-04（P2）
> **日期**：2026-12-07
> **上游**：[RESEARCH](RESEARCH_a_03_a_04_packaging.md)（Step 2 两轮复审 P1/P2 清零）/ [DESIGN](DESIGN_a_03_a_04_packaging.md)（Step 4 两轮复审 P1/P2 清零，见 §11）
> **下游**：[CHECKLIST](CHECKLIST_a_03_a_04_packaging.md)（Step 7 完成）
> **基线**：`5949581`；全量 1819 passed + 1 skipped / collect 1820 / mypy 168·0 / black 356 / lint 3 kept / `uv lock --check` exit 0
> **状态**：Step 5-6 完成（复审见 §10）；Step 9 已实施（读数见 §5/§7）；未提交。

---

## 1. 改动清单（C1-C8）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `pyproject.toml` | `[project.dependencies]` 删除 `sqlalchemy` / `pymysql` / `psycopg2-binary` / `celery` 四行与 `pytest`（dev extra 保留） | 修改 |
| **C2** | `pyproject.toml` | `[tool.setuptools]` 改为 `py-modules=["cli"]` + `[tool.setuptools.packages.find]` 白名单；删除原 `packages` 数组与 `[tool.setuptools.package-dir]` | 修改 |
| **C3** | `.github/workflows/tests.yml` | 文件末尾新增独立 `install-check` job（build → wheel 内容断言 → 干净 venv 全依赖安装 → cwd 外 import smoke + console） | 新增 |
| **C4** | `uv.lock` | `uv lock` 重解析（不可手改）；diff 必须 ⊆ DESIGN §4.3 的 15 项白名单 | 再生 |
| **C5** | `README.md` | Installation/Pip 块补非 editable 安装 + pytest 说明；Requirements 与解释器段 Python 下限改为 3.11+ | 修改 |
| **C6** | `docs/DECISIONS.md` | ADR-016 追加「2026-12-07 修订（A-03）」块（决策②被取代；决策①不变） | 修改 |
| **C7** | `CHANGELOG.md` | `[Unreleased] → Changed` 追加 A-03 / A-04 两条 | 修改 |
| **C8** | `__init__.py` / `core/__init__.py` | docstring 中 `Factor_Trading_v3_0.*` 导入示例改为 `core.*`（仅注释，零代码） | 修改 |

> **无新增第三方依赖、无新增运行时模块、无测试文件增减**（D11：CI job 为唯一机械门禁，`collect` Δ=0）。
> **预计规模**：`pyproject.toml` 约 −9/+16 行；`tests.yml` +44 行；`uv.lock` 约 −110/+0 行（15 个包体 + 项目声明）；README ±6 行；DECISIONS +4 行；CHANGELOG +2 长行；两个 `__init__.py` 各 ±3 行。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 版本 | 验证方式 | 状态 |
|---|---|---|---|---|
| Python | `requires-python` | `>=3.11`；CI 矩阵 3.11 / 3.12；本地 3.12.11 | `pyproject.toml` / `tests.yml` L16 / `python --version` | ✅ E1 |
| uv（构建） | `uv build --wheel --out-dir` | **0.11.14**（本地 `uv --version` 实测；CI 由 `setup-uv@v10.3.3` 钉同版本） | Shell 实测 + `tests.yml` 既有 lock-check job | ✅ E1 |
| setuptools | `[build-system].requires` | `>=61.0`（未单独记录解析版本；本批 `uv build` 实跑成功） | `uv build` 实跑 | ✅ E1 |
| `astral-sh/setup-uv` | action | `v10.3.3` | 既有 `lock-check` job 同款，复用 | ✅ E1 |
| `importlib.metadata` | 安装态版本读取 | stdlib 3.8+ | 标准库下限 < 3.11 | ✅ |
| `zipfile` / `glob` / `venv` | wheel 断言与安装 | stdlib 3.4+ | 同上 | ✅ |
| 新增三方依赖 | — | **无** | — | N/A |

> Step 6 版本存在性核验结论：本批**不新增依赖**，故「PyPI 最新版本比对」不适用；改为核验上表工具链版本在目标环境真实可用（`uv 0.11.14` 本地实测、`setup-uv@v10.3.3` 仓内既有、stdlib API 均低于 3.11 下限）。

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── pyproject.toml                 # C1 + C2
├── uv.lock                        # C4（uv lock 再生）
├── .github/workflows/tests.yml    # C3（末尾追加 job）
├── README.md                      # C5（L226-L256 / L266-L276）
├── CHANGELOG.md                   # C7（L10 起 Changed 段首）
├── __init__.py                    # C8（L4-L7 docstring）
├── core/__init__.py               # C8（L4-L9 docstring）
├── cli.py                         # 零改动（仅被打包；entry `cli:main`）
└── docs/DECISIONS.md              # C6（ADR-016 L155-L161 之后）
```

发行物（wheel）顶层目标：`{agents, batch_backtest, core, factor_library, filter, live, order_strategy, services, strategies, strategy_evaluation, web, cli.py}`，递归含 `live.adapters` / `web.streamlit_app` / `web.streamlit_app.pages`。

---

## 3. 文件级落码

### 3.1 `pyproject.toml` — 依赖段（C1）

删除 5 行后 `dependencies` 终态（顺序保持原样，仅抽走目标行）：

```toml
dependencies = [
    "numpy>=1.23.0",
    "pandas>=2.0.0",
    "scipy>=1.10.0",
    "matplotlib>=3.7.0",
    "seaborn>=0.12.0",
    "cvxpy>=1.2.0",
    "pydantic>=2.9.0",
    "ta>=0.11.0",
    "tushare>=1.2.0",
    "akshare>=1.10.0",
    "scikit-learn>=1.3.0",
    "statsmodels>=0.14.0",
    "plotly>=5.14.0",
    "redis>=4.5.0",
    "requests>=2.31.0",
    "beautifulsoup4>=4.12.0",
    "lxml>=4.9.0",
    "pyyaml>=6.0",
    "toml>=0.10.0",
    "python-dotenv>=1.0.0",
]
```

- 删除：`sqlalchemy>=2.0.0`(L41)、`pymysql>=1.0.0`(L42)、`psycopg2-binary>=2.9.0`(L43)、`celery>=5.3.0`(L45)、`pytest>=7.4.0`(L52)。
- `redis`(L44) **保留**（services 真实使用，A-05 已实证）。
- `[project.optional-dependencies].dev` 的 `pytest>=7.4.0`(L60) **不动**；`[project.scripts]`（L55-56）**不动**。

### 3.2 `pyproject.toml` — 打包段（C2）

将 L87-L98 整段（`[tool.setuptools]` + `packages` + `[tool.setuptools.package-dir]`）替换为：

```toml
[tool.setuptools]
# ADR-016（2026-12-07 修订）：顶层包显式白名单 + cli 单文件模块。
# 新增顶层包须在此 include 追加（与「按需追加」语义一致）。
py-modules = ["cli"]

[tool.setuptools.packages.find]
where = ["."]
exclude = ["build*", "dist*", "tests*", "docs*"]
include = [
    "core*",
    "live*",
    "services*",
    "strategies*",
    "filter*",
    "agents*",
    "batch_backtest*",
    "factor_library*",
    "order_strategy*",
    "strategy_evaluation*",
    "web*",
]
```

- `include` 按点分全名匹配：`"core*"` 同时命中 `core` 与 `core.<sub>`；已实证 `live.adapters` / `web.streamlit_app` / `web.streamlit_app.pages` 三个子包命中（RESEARCH §5 M-A、DESIGN §4.1）。
- `exclude` 为卫生层（`include` 已限定 11 前缀，二者无交集；DESIGN §4.1 复审已核）。
- 根 `__init__.py` **不进入 wheel**（根目录不是包，`find` 不枚举自身）；安装态版本读取用 `importlib.metadata.version("factor-trading-v3")`（D7）。

### 3.3 `.github/workflows/tests.yml` — `install-check` job（C3）

在文件末尾（`arch-check` 之后）追加：

```yaml
  install-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - uses: astral-sh/setup-uv@v10.3.3
        with:
          version: "0.11.14"
      - name: Build wheel
        run: uv build --wheel --out-dir "$RUNNER_TEMP/wheel"
      - name: Assert wheel contents
        working-directory: ${{ runner.temp }}
        run: |
          python - <<'PY'
          import glob
          import zipfile

          wheel = glob.glob("wheel/*.whl")
          assert len(wheel) == 1, wheel
          names = zipfile.ZipFile(wheel[0]).namelist()
          tops = {n.split("/")[0] for n in names}
          got = {t for t in tops if not t.endswith(".dist-info")}
          expected = {
              "agents", "batch_backtest", "core", "factor_library", "filter",
              "live", "order_strategy", "services", "strategies",
              "strategy_evaluation", "web", "cli.py",
          }
          assert got == expected, (sorted(got), sorted(expected))
          assert not any(n.startswith("tests/") for n in names)
          print("wheel-contents-ok", len(names))
          PY
      - name: Install wheel into clean venv
        working-directory: ${{ runner.temp }}
        run: |
          python -m venv install-venv
          install-venv/bin/python -m pip install --upgrade pip
          install-venv/bin/python -m pip install wheel/*.whl
      - name: Import smoke and console script
        working-directory: ${{ runner.temp }}
        run: |
          install-venv/bin/python -I -c "import agents, batch_backtest, core, factor_library, filter, live, order_strategy, services, strategies, strategy_evaluation, web, cli; print('install-import-ok')"
          install-venv/bin/factor-trading --help
```

要点（防假绿三要素，D6）：
1. `working-directory: ${{ runner.temp }}` + `python -I`：cwd 不在仓库根、忽略 user-site，杜绝「源码目录兜底」（现有 CI 假绿根因，C-A03-06）。
2. wheel 输出到 `$RUNNER_TEMP`，不复用仓库内 `dist/` / `build/` 残留（O-A03-4）。
3. `pip install wheel/*.whl` 为**全依赖**安装（真实用户形态）；`web/__init__.py` 为纯注释（E1），无需 `[web]` extra 的 streamlit 即可 `import web`。
4. job 无 `continue-on-error`，失败即红。
5. **不接 pip 缓存**：DESIGN R-3 所述「缓存可复用」仅指既有 test job；install-check 有意从零安装以保持「真实用户形态」，代价 +2~3 min 已登记 R-3。

### 3.4 `uv.lock`（C4）

执行 `uv lock`（uv 0.11.14）；**禁止手改**（RESEARCH R3）。预期 diff 白名单（DESIGN §4.3，共 15 项）：

```
celery, kombu, billiard, vine, amqp, tzlocal,
click-didyoumean, click-plugins, click-repl,
prompt-toolkit, wcwidth,
sqlalchemy, greenlet, pymysql, psycopg2-binary
```

校验：`uv lock --check` exit 0；`git diff uv.lock` 的删除包集合 ⊆ 上述白名单，且无白名单外包的版本/哈希变更（`click` / `python-dateutil` / `typing-extensions` / `tzdata` 等被共用者必须保留）。超集即判漂移，回退重锁（U-A04-1）。

### 3.5 `README.md`（C5）

**(a) Installation / Pip 块（L230-234）**——按 DESIGN §4.6 在 editable 说明前补非 editable 路径：

```bash
pip install .                    # 安装发行包：11 个顶层包 + factor-trading CLI
pip install ".[dev,services]"    # 开发 + 服务层
pip install -e .                 # core only（editable）
pip install -e ".[web]"          # with Streamlit dashboard
pip install -e ".[dev]"          # with dev tools (pytest, mypy, black)
```

块后补一行说明（覆盖 DESIGN §4.6 的 testpaths 注记 + R-6）：

```markdown
> `pytest` 不再随必装依赖安装；源码目录内直接 `python -m pytest` 仍按 `testpaths` 生效，
> 测试环境请用 `pip install -e ".[dev]"`（或 `uv sync --all-extras`）。
```

**(b) Requirements（L251）**：`- Python 3.10+` → `- Python 3.11+`（对齐 `requires-python`）。

**(c) 解释器段（L268）**：`The project supports Python 3.10+; CI runs 3.10 / 3.11 / 3.12.` → `The project supports Python 3.11+; CI runs 3.11 / 3.12.`

> 不改 Quick Start 的 `pip install -e ".[web]"`（editable 路径仍有效），不改测试基线计数（不属安装节，避免范围膨胀）。

### 3.6 `docs/DECISIONS.md` — ADR-016 修订块（C6）

在 ADR-016「影响」段之后追加：

```markdown
- **2026-12-07 修订（A-03）**: 决策②（最小子包化）被安装态探针证伪并取代——现以
  `[tool.setuptools.packages.find]` 白名单声明 11 个顶层包 + `py-modules=["cli"]`；
  原 `Factor_Trading_v3_0` / `Factor_Trading_v3_0.core` 命名空间移除（全仓 0 代码引用，
  文档示例改为 `from core.…`）。决策①（轻量 `__init__`、显式导入）不变。
```

### 3.7 `CHANGELOG.md`（C7）

`[Unreleased] → ### Changed` 段首插入两条：

```markdown
- **A-03 打包声明补全 + 安装态 CI（install-check）**: `[tool.setuptools]` 由 `Factor_Trading_v3_0` 双包 + `package-dir` 改为 `[tool.setuptools.packages.find]` 白名单（11 顶层包，递归含 `live.adapters` / `web.streamlit_app` / `web.streamlit_app.pages`）+ `py-modules=["cli"]`。wheel 顶层恰为 12 项，`pip install <wheel>` 后 12 项 import 与 `factor-trading --help` 均成功（修复前 wheel 仅含 `Factor_Trading_v3_0/`，console exit 1 `No module named 'cli'`）。新增独立 CI job `install-check`（build → 内容断言 → 干净 venv 全依赖安装 → cwd 移出仓库 + `python -I` import smoke → console `--help`）。ADR-016 决策②修订；根/core docstring 示例改 `from core.…`。门禁：collect **1820** / 全量 **1819+1** / mypy **168·0** / black **356** / lint **3 kept** / `uv lock --check` exit 0。详见 [CHECKLIST_a_03_a_04](docs/CHECKLIST_a_03_a_04_packaging.md)
- **A-04 依赖分层修正（必装依赖收缩）**: 删除必装零导入依赖 `celery` / `sqlalchemy` / `pymysql` / `psycopg2-binary`；`pytest` 移出必装（`[dev]` extra 已有，生产代码零 `pytest` 导入）。`uv lock` 重解析删除 15 个独占闭包包体（含 `greenlet` / `prompt-toolkit` / `wcwidth` 等；`click` / `python-dateutil` / `typing-extensions` / `tzdata` 等共用者保留），`uv lock --check` exit 0。`pip install .` 不再拉入 DB/队列驱动；测试与开发用 `.[dev]`。
```

> 上述读数与数量在 Step 9 以实测为准，如有偏差按实测回填（统计口径不预填通过）。

### 3.8 `__init__.py` / `core/__init__.py` docstring（C8）

根 `__init__.py`（改前 L3-7，`Factor_Trading_v3_0` 示例在 L5）→ 改后：

```python
TD-1.2 (ADR-016): __init__.py 改为轻量, 延迟导入避免重依赖链.
原 from core.config import ... 移除, 用户需显式导入:
    from core.config import BacktestConfig
（源码 cwd 与安装态同形）
```

`core/__init__.py`（改前 L3-9，`Factor_Trading_v3_0` 示例在 L5-6）→ 改后：

```python
# TD-1.2 (ADR-016): __init__.py 改为空, 避免导入时触发重依赖链
# (cvxpy/ta/tushare/akshare 等). 用户需显式导入:
#     from core.data_v3 import DataLoaderV3
#     from core.factory import create_default_engine
#
# 原便利导出 `from core import BacktestEngine` 已移除 (隐式导入反模式).
```

- 两个文件的「或 (cwd=…)」分支行随命名空间移除一并删除；仅改注释文本，`__version__` / `__api_version__` 行不动。

---

## 4. 接口签名与回退点

| 接口 ID | 签名 / 形态 | 契约来源 | 回退点 |
|---|---|---|---|
| **I-1** CLI 入口 | `[project.scripts] factor-trading = "cli:main"`（不变）+ `[tool.setuptools] py-modules = ["cli"]`（新增）；`main() -> None`（`cli.py` L290，`--help` → argparse `SystemExit(0)`） | DESIGN §4.1 / §5 | 删除 `py-modules` 行（回到原始坏死态，仅作紧急回退） |
| **I-2** 包发现 | `[tool.setuptools.packages.find] where=["."] exclude=[...] include=[11 前缀]` | DESIGN §4.1/§4.2 | 恢复原 `packages = ["Factor_Trading_v3_0", "Factor_Trading_v3_0.core"]` 与 `[tool.setuptools.package-dir]`（C2） |
| **I-3** 依赖声明 | `dependencies` 无 `celery/sqlalchemy/pymysql/psycopg2-binary/pytest`；`dev` extra 含 `pytest` | DESIGN §4.1 / §5 | 加回 5 行（C1）后 `uv lock` 复原 |
| **I-4** 安装态门禁 | job `install-check`：`uv build --wheel` → zipfile 12 项断言 → `python -m venv` → `pip install wheel/*.whl` → `python -I -c "import …12 项"` → `factor-trading --help`（cwd=`$RUNNER_TEMP`） | DESIGN §4.4 / §8 | 删除整个 job（C3） |
| **I-5** 发行物顶层 | 恰 `{11 包 + cli.py}`，无 `tests/`、无 `Factor_Trading_v3_0` | DESIGN §4.2 | 随 I-2 回退 |
| **I-6** 文档契约 | ADR-016 修订块 / README 安装节 / CHANGELOG 两条 / 两个 docstring | DESIGN §4.5-§4.7、D10 | `git checkout -- <文件>` 单文件回退 |

**回退顺序**：C3（删 job）→ C1+C2（`pyproject` 复原）→ `uv lock` 复原 → C5-C8（文档）。安装集合与 wheel 内容同时恢复；无数据迁移、无运行期残留（打包只在构建/安装时生效）。

---

## 5. 实施顺序（S0-S6，TDD 红→绿）

| 步骤 | 动作 | 验证 / 读数（Step 9 实测） |
|---|---|---|
| **S0** | 清理仓库根 `build/` 与 `factor_trading_v3.egg-info/`（`.gitignore` 已覆盖，不入提交）；确认 `git status` 仅 4 份文档 | 已清理；`git status` = 4 新文档 |
| **S1（红）** | 落 C3 `install-check` job（`pyproject` 未动）→ 本地同形复放：`uv build --wheel` + wheel 内容断言 + 干净 venv `--no-deps` 安装 + `--help` | **红两读数**：wheel 顶层 = `['Factor_Trading_v3_0']`（`HAS_CLI=False` / `HAS_LIVE=False`，断言失败）；`import cli` 与 `factor-trading --help` 均 **exit 1** / `ModuleNotFoundError: No module named 'cli'` |
| **S2** | C2 打包段改造 → 重建 wheel → 断言 12 项；干净 venv 全依赖安装 → 12 项 import + `--help` | **绿**：顶层 **12 项 / 145 文件**（无 `tests/`、无 `Factor_Trading_v3_0`，`wheel-contents-ok`）；全依赖安装后 `install-import-ok`、`--help` **exit 0**（`info` 亦可运行） |
| **S3** | C1 删依赖 → `uv lock` → diff 白名单核对 → 再跑一次 S2 安装态 smoke | `uv lock --check` **exit 0**（**139 → 124** packages）；diff **317 行删除 / 0 行新增**，删除包名恰为 15 项白名单；`venv_final`：`install-import-ok`、`--help` exit 0、`importlib.metadata.version` = **3.0.0**、四依赖与 pytest `find_spec` 全 **False** |
| **S4** | C5-C8 文档与 docstring | 已落盘；mypy **168·0** / black **356** / lint-imports **3 kept** 读数不变 |
| **S5** | 全量门禁 + 子集 + editable 探针（T-A03-04） | §7 全表；editable venv：`import core/live/services/cli` 成功、`--help` exit 0、`cli.__file__` 指向源码树 |
| **S6** | 再清 `build/` / `*.egg-info/`；`git status` 核对仅预期文件 | 已清理；`git status` = **8 修改 + 4 新文档**（无构建残留） |

> **构建卫生实测（DR-2）**：S2 首跑 wheel 顶层为 **13 项**——上一轮红态构建残留的 `build/lib/Factor_Trading_v3_0/` 被 `bdist_wheel` 一并打包。删除 `build/` 与 `*.egg-info/` 后重建即 12 项。CI 为全新 checkout 不受影响；本地复放/后续构建须先清理（已登记 §9 DR-2，S0/S6 均执行）。

**本地复放通道（降级链）**：
1. 目标通道：CI 同款命令（POSIX 路径）。
2. 备用通道（Windows）：`install-venv\Scripts\python.exe` / `install-venv\Scripts\factor-trading.exe`；若 `python -m venv` 的 ensurepip 不可用（uv 创建的 `.venv` 默认无 pip），改用 `uv venv install-venv` + `uv pip install --python install-venv\Scripts\python.exe wheel\*.whl`。
3. 已读本地事实：`uv 0.11.14` 实测、`.venv` Python 3.12.11（无 pip，由 uv 管理）。
4. 若网络/镜像不可用导致依赖安装失败：记录「未取证」，红读数仍以 `--no-deps` 模块发现性为准，并在 Step 10 补 CI run 读数。

**editable 探针（T-A03-04）**：在仓库外探针 venv 中 `uv pip install --python <probe>\Scripts\python.exe -e .` → cwd 切到仓库外 → `import core, live, services, cli` + `factor-trading --help`，全成功（U-A03-2/U-A03-3）。

---

## 6. 低效排除

| 潜在低效 | 排除措施 |
|---|---|
| CI 每次重复构建 wheel | 单 job 单次 `uv build --wheel`；断言与安装复用同一 wheel，不二次构建 |
| 逐个 `python -c` 验证 12 个模块 | 单次解释器启动一条 `-c` 全部导入（一次 import smoke） |
| wheel 内容扫描 O(n²) | `set` 推导一次遍历 namelist（O(n)） |
| 干净 venv 全量重装依赖拖慢 | 独立 job 与 test job 解耦；不额外加缓存以保持「真实安装」语义（R-3 已登记 +2~3 min） |
| 每次 import 触发重依赖链 | 本批不改 import 语义；`__init__` 轻量约定（ADR-016 决策①）保持 |
| 重解析 lock 连带全量升级 | `uv lock` 只做删除收敛；diff 白名单机械校验，超集回退（U-A04-1） |
| 断言脚本引入额外维护面 | 内联在 YAML（D11），不新增 `scripts/` 文件与 pytest 用例（`collect` Δ=0） |
| 打包配置影响运行期 | `[tool.setuptools]` 仅在构建时读取，运行时零开销 |

---

## 7. 预期门禁（Step 9 目标值）

| 门禁 | 预期 | 实测（Step 9） |
|---|---|---|
| wheel 顶层白名单 | 恰 12 项（§3.3） | **12 项 / 145 文件**；无 `tests/`、无 `Factor_Trading_v3_0` |
| 安装态 import | 12 项全成功（`install-import-ok`） | **`install-import-ok`**（venv_green / venv_final 两次） |
| console script | `factor-trading --help` exit 0 | **exit 0** |
| `uv lock --check` | exit 0 | **exit 0**（Resolved **124** packages） |
| `git diff uv.lock` | ⊆ 15 项白名单，共用者保留 | **317 删除 / 0 新增**；删除包名恰为 15 项；共用者保留 |
| collect | **1820**（Δ=0） | **1820 collected** |
| 全量 pytest（`MPLBACKEND=Agg`） | **1819 passed + 1 skipped** | **1819 passed + 1 skipped**（355.42s） |
| `-k a05` / `-k p060b` / HM / golden | **11 / 38 / 8 / 25** 不变 | **11 / 38 / 8 / 25**；`git status --short tests/golden` 空 |
| NUMBA_DISABLE_JIT 子集 | **80 passed** 不变 | **80 passed**（3.22s） |
| P-015 复放 | 28 断言 + 1 豁免不变 | **28 断言 0 失败 + 1 豁免**，exit 0 |
| mypy | **168 files, 0 errors** | **168 files, 0 errors** |
| black | **356 unchanged** | **356 files unchanged** |
| lint-imports | **3 kept / 0 broken** | **3 kept / 0 broken** |
| editable 探针（T-A03-04） | cwd 外 import + `--help` 全成功 | **成功**：`editable-import-ok`、`--help` exit 0、`cli.__file__` = 源码树路径 |

**行为变更声明**：
- 安装集合收缩：`pip install .` 不再安装 DB/队列驱动与 pytest（`.[dev]` 提供测试工具）。
- 发行物结构变更：wheel 由「单命名空间 `Factor_Trading_v3_0`」变为「11 顶层包 + `cli.py`」；旧 `Factor_Trading_v3_0.*` 安装态导入不再存在（3.0.0 未发布，无外部用户影响，R-5）。
- 运行期业务行为零变化（纯打包/依赖/CI/文档）。

---

## 8. 与 DESIGN 风险对照

| DESIGN 风险 | 本 IMPL 的实施级措施 |
|---|---|
| R-1 lock 漂移 | S3 diff 白名单 + 超集回退重锁（§3.4） |
| R-2 白名单漏新包 | ADR-016 修订注明「新增须追加 include」；CI 断言漏装即红 |
| R-3 CI 时长 | 独立 job、不加缓存、失败归因清晰（§6） |
| R-4 `-I` 误报 | 本地 S2/S3 同形复放（Windows 备用通道） |
| R-5 旧命名空间 | ADR-016 + CHANGELOG 明示；版本 3.0.0 未发布 |
| R-6 本地无 pytest | README 明示 `-e ".[dev]"`（C5） |
| R-7 eager import 依赖 | install-check 全依赖安装；`web/__init__` 纯注释已验证 |

**新增实施风险**：本地 `.venv` 无 pip（uv 管理）→ 已写降级链（§5）；Windows 路径与 CI POSIX 路径不同 → 复放时替换 `bin/` 为 `Scripts/`，不改变断言语义。

---

## 9. 未决与派生需求承接

沿用 DESIGN §10 的 U/O 清单，本 IMPL 不新增未决项。实施级决策均已在 DESIGN 显式声明：
- 包发现用 `find` 白名单（D1）；
- 移除 `Factor_Trading_v3_0` 命名空间与 `package-dir`（D2）；
- `py-modules=["cli"]`（D3）；
- 删四项 + pytest 移出必装（D4）；
- `uv lock` 重解析（D5）；
- 独立 `install-check` job + 全依赖安装 + cwd 移出（D6）；
- 安装态断言内联于 CI（D11）。

**派生需求**：2 项已登记——**DR-1** README 解释器段 Python 版本行（L268：`3.10+` / CI `3.10/3.11/3.12` → `3.11+` / `3.11/3.12`）：属 C5 文档对齐范围、DESIGN D10 初稿未显式列出（事实依据 `pyproject.toml` L10 `requires-python=">=3.11"` 与 `tests.yml` L16 矩阵），随 C5 同步验收；D10 已补注（Step 8 P2-1 处置）。**DR-2** 构建卫生：`pyproject` 形态变更后若复用旧 `build/lib`，stale `Factor_Trading_v3_0/` 会被 `bdist_wheel` 打包（S2 首跑 13 顶层，清理后 12 顶层）；处置为 S0/S2/S6 清理 `build/` 与 `*.egg-info/`，CI 全新 checkout 不受影响，不改设计。若 Step 9 出现其余实施偏差，登记于 CHECKLIST §11 并单独验收，不静默吸收。

---

## 10. Step 6 复审记录

### 第一轮（独立异构复审）— **PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 3 P3）

| 级别 | 位置 | 问题 | 处置 |
|---|---|---|---|
| P2 | §2.1 setuptools 行 | 「实测解析 82.0.1」无 RESEARCH 溯源 | 已删除版本号，改为「未单独记录解析版本；`uv build` 实跑成功」 |
| P3 | §3.5 vs DESIGN §4.6 | DESIGN 要求补 `pip install ".[dev,services]"` 与 testpaths 注记，IMPL 初稿改为 `.[dev]` 提示 | 已补 `.[dev,services]` 行 + 「源码目录内 `python -m pytest` 按 `testpaths` 生效」注记 |
| P3 | §3.8 行号与文本 | 行号误记 L4-7/L4-9，且合并改写了原文 | 已改为「改前 L3-7 / L3-9 → 改后」精确落码 |
| P3 | §3.3 / §6 | 未注明与 DESIGN R-3「pip 缓存可复用」的取舍 | 已在 §3.3 要点 5 注明：缓存仅指既有 test job，install-check 有意零缓存 |

### 第二轮（同一 agent resume 复核）— **PASS**

复核证据：§2.1 已删无溯源版本号；§3.5 已补 `.[dev,services]` 与 testpaths 注记；§3.8 行号与改后文本准确、无 `Factor_Trading_v3_0` 残留且版本行保留；§3.3 要点 5 已说明零缓存取舍；§10 首轮记录与修订一致，第二轮未预填。P1/P2 清零，可进 Step 7（CHECKLIST）。
