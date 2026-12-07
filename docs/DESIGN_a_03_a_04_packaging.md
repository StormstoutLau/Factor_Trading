# DESIGN — A-03 + A-04 合批：打包声明补全 / 安装态 CI + 依赖分层修正（Step 3-4）

> **批次**：A-03（P1）+ A-04（P2）
> **日期**：2026-12-07
> **上游**：[RESEARCH](RESEARCH_a_03_a_04_packaging.md)（Step 2 两轮复审 PASS-WITH-COMMENTS，P1/P2 清零）
> **下游**：[IMPL](IMPL_a_03_a_04_packaging.md)（Step 5-6 完成）← 本文件
> **基线**：`5949581`；全量 1819+1 / collect 1820 / mypy 168·0 / black 356 / lint 3 kept / uv lock exit 0
> **状态**：Step 3-4 完成（复审见 §11）；未写代码、未提交。

---

## 1. 目标与非目标

### 1.1 目标

1. **安装态可用（A-03）**：`pip install <wheel>` 后，11 个顶层包 + `cli` 全部可导入，`factor-trading --help` exit 0；源码 cwd、editable、wheel 三形态导入路径一致。
2. **防回归（A-03）**：新增独立 CI job `install-check`——构建 wheel → 断言内容白名单 → 干净 venv 全依赖安装 → 工作目录**移出仓库根**执行 import smoke 与 console script。
3. **依赖分层（A-04）**：删除四个零导入必装依赖（celery/sqlalchemy/pymysql/psycopg2-binary）；`pytest` 移出必装（dev extra 已有）；`uv.lock` 重解析且 `uv lock --check` 保持 exit 0。
4. **契约同步**：修订 ADR-016 决策②、根/core docstring 示例、README 安装节、CHANGELOG。

### 1.2 非目标

- PyPI 发布 / twine / 版本单源化（O-A03-1）；extras 全面重分层（O-A03-2）；black/覆盖率门禁（A-17 / O-A03-3）；依赖下限升级（O-A04-1）；dependabot（O-A04-3）。
- 不修改任何运行时业务代码（`core/ live/ services/ …` 的 `.py` 逻辑零改动）；不新增第三方依赖；不新增运行时模块。

---

## 2. 依据与职责边界

| 依据 | 用途 |
|---|---|
| [RESEARCH §2](RESEARCH_a_03_a_04_packaging.md) C-A03-01..07 / C-A04-01..05 | 代码事实（行号、包树、锁文件、CI 假绿） |
| [RESEARCH §3](RESEARCH_a_03_a_04_packaging.md) P1-P5 | E2 探针（wheel 缺包、安装态 find_spec 全 None、console exit 1） |
| [终审 §2](REVIEW_framework_audit_final_2026-12-04.md) A-03/A-04 | 审计口径（P1-3 / P1-4） |
| [ADR-016](DECISIONS.md#L155-L161) | 被修订契约（决策①保留 / ②取代） |
| setuptools / uv 官方文档（RESEARCH §4.2） | find 指令、py-modules、lock 管理语义 |

**职责边界**：本批只改「发行物声明 + 依赖声明 + CI + 文档」；不改 import 语句、不改包内代码。A-03 修复的生产影响面 = `pyproject.toml` + `uv.lock` + `.github/workflows/tests.yml` + 文档；A-04 = `pyproject.toml` + `uv.lock`。

---

## 3. 决策（D1-D11）

| ID | 决策 | 采纳 | 被拒绝替代方案 + 理由 + 代价 |
|---|---|---|---|
| **D1** | 包发现形态 | `[tool.setuptools.packages.find] where=["."] include=[11 个前缀模式]`（递归含子包） | ① **显式 `packages=[11 项]`**：E1 实证 11 包下存在 3 个带 `__init__.py` 的子包（`live.adapters`、`web.streamlit_app`、`web.streamlit_app.pages`），显式顶层列表会**漏装子包** → 拒绝；代价=白名单模式维护（新增顶层包须追加一行，与 ADR-016「按需追加」一致）<br>② **自动发现（M-C）**：根目录混布 `docs/tests/scripts/tools/examples`，行为依赖 setuptools 内置排除表、随版本漂移 → 拒绝；代价=无（显式白名单更稳） |
| **D2** | `Factor_Trading_v3_0.*` 命名空间 | **移除**：packages 中删除 `Factor_Trading_v3_0` / `.core` 与 `package-dir` 表；全仓 0 业务引用（C-A03-04），仅 docstring 示例提及 | ① 保留双路径：wheel 需同时收 `Factor_Trading_v3_0/core/*` 与 `core/*` → 体积重复 + 同文件双模块身份（isinstance/pickle 分裂，U-A03-1）→ 拒绝；② 全仓改前缀（M-B）：265 个 .py 含顶层导入（复审实证），改动面与目标不成比例 → 拒绝；代价=旧文档导入形态失效（仅示例，无代码依赖） |
| **D3** | CLI 入口 | `[tool.setuptools] py-modules = ["cli"]` | 升级为 `cli/` 包：无收益、需拆文件 → 拒绝；代价=无（单文件模块是 setuptools 一等公民，R1） |
| **D4** | A-04 清理范围 | 删除四项 + **`pytest` 移出必装**（dev extra L60 已含；生产代码零 `pytest` 导入，E1 实证） | ① 仅删四项：`pytest` 仍污染生产依赖（同类分层缺陷，C-A04-05）→ 部分解决；② tushare/akshare 转 `[data]` extra：`scripts/fetch_universe.py` 开箱即用性破坏、收益不明 → 拒绝（O-A03-2/O-A04-1）；③ 全面 extras 重分层：超审计口径 → 拒绝（O-A03-2） |
| **D5** | 锁文件处理 | `uv lock` 重解析 + diff 白名单校验（§4.3）+ CI `uv lock --check` 门禁 | 手改 uv.lock：官方明确禁止（R3）→ 拒绝；代价=重解析可能产生非预期版本漂移，用 diff 白名单拦截 |
| **D6** | 安装态门禁形态 | **独立 `install-check` job**：`uv build` → wheel 白名单断言 → 新建 venv → `pip install <wheel>`（**全依赖**）→ `python -I` import 12 项 → `factor-trading --help`；**working-directory 移出仓库根** | ① 并入 test job 尾部：依赖安装路径耦合、失败归因不清 → 拒绝；② `--no-deps` 安装：只能验模块发现性，无法证明「真实用户装上即用」（P5 已证错误可分级）→ 拒绝；③ pytest 用例形态：需在测试环境引入 uv/构建链（约 10s+ 且平台相关）、新增 dev 依赖 → 拒绝（代价=CI 配置不可 `pytest -k` 单跑，靠 job 复现） |
| **D7** | 版本元数据 | `importlib.metadata.version("factor-trading-v3")`；根 `__init__.py` 保留为源码树文件但**不打包** | ① 加 thin shim module（如 `factor_trading_v3.py`）：过度工程、无调用方 → 拒绝；② 保留 `Factor_Trading_v3_0` 包仅为暴露 `__version__`：与 D2 冲突 → 拒绝；代价=安装态无顶层版本模块，消费方须用 `importlib.metadata` |
| **D8** | CI uv 版本 | 复用 `astral-sh/setup-uv@v10.3.3` + `version: "0.11.14"`（与 lock-check 同） | ① 系统 pip 直接 build：与 lock 解析器不一致、可重复性差 → 拒绝；② 不钉版本（latest）：CI 随上游漂移 → 拒绝；代价=install-check job 多一步 setup-uv |
| **D9** | A-17 边界 | 本批 install-check 仅 import + CLI；black/覆盖率门禁留 A-17 | 本批顺手补 black/覆盖率：与 A-17 重叠、扩大回滚面 → 拒绝；代价=install-check 不覆盖格式与覆盖率，留 A-17 |
| **D10** | 文档同步 | README 安装节 + ADR-016 修订块 + CHANGELOG 两条 + 根/core docstring + README 解释器段 Python 版本行（`3.10+` / CI `3.10/3.11/3.12` → `3.11+` / `3.11/3.12`，派生：对齐 requires-python，登记 IMPL §9 DR-1） | 只改代码不改文档：ADR-016 契约失效、README 继续误导安装 → 拒绝；代价=多 3 处文档 diff，须同提交 |
| **D11** | 回归载体 | **CI job 为唯一机械门禁**；不新增 pytest 用例、不新增 `scripts/` 脚本（构建耗时不入单测；不扩工具面；`collect` Δ=0） | 新增 `scripts/check_wheel.py`：与 CI 内联断言重复、多一个维护面 → 拒绝 |

---

## 4. 实施细节

### 4.1 `pyproject.toml` 终态（`[tool.setuptools]` 段）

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

- 删除原 `packages` 数组与 `[tool.setuptools.package-dir]` 表（D2）。
- `include` 模式按点分全名匹配：`"core*"` 覆盖 `core` 及 `core.<sub>`；已实证 3 个子包（`live.adapters`、`web.streamlit_app`、`web.streamlit_app.pages`）全部命中。
- 依赖段删除 L41-43、L45 四行与 L52 `pytest`（D4）。

### 4.2 发行物顶层白名单（契约）

wheel 顶层（去掉 `*.dist-info`）必须**恰好**等于：

```
{agents, batch_backtest, core, factor_library, filter, live,
 order_strategy, services, strategies, strategy_evaluation, web, cli.py}
```

并断言：`tests/` 前缀 0 项、`Factor_Trading_v3_0` 不存在。

### 4.3 `uv.lock` 预期 diff 白名单

移除项**只允许**如下集合（四依赖及其独占传递闭包，共 15 项；`click`/`python-dateutil`/`typing-extensions` 等被其他包共用者**必须保留**）：

```
celery, kombu, billiard, vine, amqp, tzlocal,
click-didyoumean, click-plugins, click-repl,
prompt-toolkit, wcwidth,
sqlalchemy, greenlet, pymysql, psycopg2-binary
```

> 闭包依据（uv.lock 实测）：`click-repl → prompt-toolkit → wcwidth` 为独占链；`mako` 不在 lock。

任何**不在**该集合的包出现版本/哈希变更 ⇒ 视为重解析漂移，回退重锁（U-A04-1）。校验命令：`git diff uv.lock` + `uv lock --check`。

### 4.4 `install-check` CI job（完整设计）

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

要点：
1. **cwd 移出仓库根** + `python -I`（忽略 cwd 与 user-site）——防「源码目录兜底」假绿（这是现有 CI 假绿的根因，C-A03-06）。
2. wheel 输出到 `$RUNNER_TEMP`，不复用仓库内 `dist/`/`build/` 残留（O-A03-4）。
3. 全依赖安装（真实用户形态）；`web` 包 `__init__` 为纯注释（E1），无需 `[web]` extra 的 streamlit 即可 `import web`。
4. job 失败即红，无 `continue-on-error`。

### 4.5 ADR-016 修订（DECISIONS.md 追加块）

```markdown
- **2026-12-07 修订（A-03）**: 决策②（最小子包化）被安装态探针证伪并取代——现以
  `[tool.setuptools.packages.find]` 白名单声明 11 个顶层包 + `py-modules=["cli"]`；
  原 `Factor_Trading_v3_0` / `Factor_Trading_v3_0.core` 命名空间移除（全仓 0 代码引用，
  文档示例改为 `from core.…`）。决策①（轻量 `__init__`、显式导入）不变。
```

### 4.6 README 安装节

在 editable 说明前补非 editable 路径：

```bash
pip install .                    # 安装后：import core/live/services… + factor-trading CLI
pip install ".[dev,services]"    # 开发 + 服务层
```

并注明「源码目录内直接 `python -m pytest` 仍按 `testpaths` 生效」。

> 终稿措辞以 [IMPL §3.5(a)](IMPL_a_03_a_04_packaging.md) 为准（含 `.[dev,services]` 行、3 个 editable 行与 pytest/testpaths 注记）。

### 4.7 构建卫生

`build/` 与 `factor_trading_v3.egg-info/` 已存在且已被 `.gitignore` 覆盖（`build/`、`*.egg-info/`）；Step 9 实施前清理一次，避免陈旧元数据干扰（O-A03-4）。不入提交。

---

## 5. 接口与契约

| 契约 | 内容 |
|---|---|
| 发行物顶层 | 12 项白名单（§4.2），子包递归包含 |
| Python 导入 | 安装态 `import core / live / services / strategies / filter / agents / batch_backtest / factor_library / order_strategy / strategy_evaluation / web / cli` 全部成功 |
| CLI | `factor-trading --help` exit 0；入口 `cli:main` 在 wheel 内可解析 |
| 依赖 | 必装不含 celery/sqlalchemy/pymysql/psycopg2-binary/pytest；dev extra 含 pytest |
| 锁 | `uv.lock` 与 pyproject 一致，`uv lock --check` exit 0 |
| 源码形态 | `python -m pytest`（cwd=repo）与 `pip install -e .` 均不回归（U-A03-2 复验） |

---

## 6. 数据流

```
源码 cwd 运行 ──┐
editable 安装 ──┼─→ import 路径统一为顶层包（core/live/services/...）
wheel 安装   ──┘

CI: push/PR
  ├─ test job（既有，cwd 运行，测行为）
  ├─ lock-check（既有，uv lock --check）
  ├─ arch-check（既有，lint-imports）
  └─ install-check（新增）
       build wheel → 白名单断言 → 干净 venv 全依赖安装
       → cwd=$RUNNER_TEMP + python -I import 12 项 → factor-trading --help
```

---

## 7. 风险与缓解

| ID | 风险 | 概率 | 缓解 |
|---|---|---|---|
| R-1 | `uv lock` 重解析连带升级无关包 | 中 | §4.3 白名单 diff 校验；超集即回退重锁 |
| R-2 | `find` 白名单漏未来新增顶层包 | 低 | ADR-016 修订注明「新增须追加 include」；T-A03-01 白名单断言会在漏装时红 |
| R-3 | install-check 全依赖安装耗时增加 CI 时长 | 高（+2~3 min） | 可接受；pip 缓存（既有 cache 模式可复用）；失败归因独立 job |
| R-4 | `python -I` + `$RUNNER_TEMP` 导致误报 | 低 | venv 解释器自带 site-packages，`-I` 只去 cwd/user-site；Step 9 本地同形复放 |
| R-5 | 移除 `Factor_Trading_v3_0` 破坏外部用户旧导入 | 低（3.0.0 未发布） | ADR-016 修订 + CHANGELOG 明示；docstring 更新 |
| R-6 | `pytest` 移出必装后本地 `pip install -e .` 无法跑测试 | 中 | README 明确 `-e ".[dev]"`；CI 用 `.[dev,services]` 不受影响 |
| R-7 | 包内 `__init__` 有 eager import（`strategies`/`filter`/`order_strategy`/`factor_library`/`strategy_evaluation`/`batch_backtest`）导致 import smoke 依赖未装的 extra | 中 | install-check 装**全依赖**；仅 `web` 需 streamlit（其 `__init__` 为注释，无需 extra）——Step 9 本地复验 |

---

## 8. 测试设计（T-A03 / T-A04）

| ID | 断言 | 执行形态 | 通过条件 |
|---|---|---|---|
| **T-A03-01** | wheel 顶层白名单 | CI：`uv build` + zipfile 断言 | 集合恰等于 §4.2 的 12 项；`tests/` 0 项；无 `Factor_Trading_v3_0` |
| **T-A03-02** | 安装态 import | CI：干净 venv `pip install <wheel>` 后 `python -I -c "import …12 项"`（cwd=$RUNNER_TEMP） | 输出 `install-import-ok`，exit 0 |
| **T-A03-03** | console script | CI：`install-venv/bin/factor-trading --help`（cwd=$RUNNER_TEMP） | exit 0；无 `ModuleNotFoundError` |
| **T-A03-04**（探针，非 CI） | editable 形态 | Step 9 本地：`pip install -e .` → cwd 外 import core/live/services + `factor-trading --help` | 全成功（U-A03-2） |
| **T-A04-01** | 锁文件一致 | CI 既有 `uv lock --check`；Step 9 `git diff uv.lock` | exit 0；diff ⊆ §4.3 白名单 |
| **T-A04-02** | 依赖声明 | Step 9 grep + `pip show` / `uv tree` | `dependencies` 无四项与 pytest；`dev` extra 有 pytest |
| **T-A04-03** | 行为不回归 | 全量 pytest | 1819 passed + 1 skipped（`-k` 子集读数不变） |

**红→绿设计**：S1 先落 CI job（此时 job 红：wheel 断言失败 / console exit 1，与 Step 1 P1-P4 读数同源）→ S2 改 pyproject 后 wheel 断言绿 → S3 删依赖 + `uv lock` 后 lock-check 绿 → S4 全量绿。红态两读数直接复用 Step 1 的 E2（wheel 缺包 + `No module named 'cli'`），Step 9 需在 CI job 落地后本地同形复放一次并记录。

---

## 9. ADR-0010 三问

1. **放哪层？** Layer-1（`pyproject.toml` / `.github/workflows/`），但**无新增运行时模块、无新增服务/工具**；A-04 只做删除。
2. **激活条件？** install-check 随 push/PR 自动激活；本地由 `uv build` 手动触发。无触发时不产生任何运行时开销。
3. **未激活副作用 = 0？** 不新增副作用：不新增依赖、不改 import 语义；仅有意的**安装集合收缩**（移除 4 个死依赖、pytest 移至 dev）与 CLI 入口修复（坏 → 好）——二者均在本批设计声明内。

---

## 10. 未决与观察承接

| ID | 事项 | 本批处置 |
|---|---|---|
| U-A03-1 | 双路径 import 身份分裂 | D2 移除命名空间后消失 |
| U-A03-2 | editable 行为 | T-A03-04 探针复验 |
| U-A03-3 | cli 路径解析（任意 cwd） | install-check 在 `$RUNNER_TEMP` 跑 `--help`；`cmd_run` 路径参数化，Step 9 记录实际行为 |
| U-A04-1 | lock 重解析漂移 | §4.3 白名单 + 回退重锁 |
| O-A03-1 | PyPI/twine/版本单源 | 不实现 |
| O-A03-2 | extras 细分（data/plot） | 不实现 |
| O-A03-3 | A-17 门禁 | 不实现 |
| O-A03-4 | build/egg-info 残留 | Step 9 清理（不入提交） |
| O-A04-1 | 依赖下限审计 | 不实现 |
| O-A04-2 | 死依赖再引入守卫 | 不实现（可并入 A-17） |
| O-A04-3 | dependabot | 不实现 |

---

## 11. Step 4 复审记录

### 第一轮（独立异构复审）— **FAIL**（1 P1 / 2 P2 / 1 P3）

| 级别 | 位置 | 问题 | 处置 |
|---|---|---|---|
| P1 | §4.3 删除闭包白名单 | 漏列 `prompt-toolkit`、`wcwidth`：`click-repl → prompt-toolkit → wcwidth` 为独占链，正确 diff 会被误判为漂移 | 已补两行，并注明闭包依据与「共 15 项」（`mako` 不在 lock） |
| P2 | §9 Q3 | 「未激活副作用 = 0」与「移除依赖 + 修 CLI」自相矛盾 | 已改为「不新增副作用……仅有意的安装集合收缩与 CLI 入口修复」 |
| P2 | §3 D7-D10 | 缺「被拒绝替代方案 + 理由 + 代价」 | 已为四行补齐 |
| P3 | §4.1 | `where=["."]` 会遍历 `.venv/.git/build` | 已加 `exclude = ["build*", "dist*", "tests*", "docs*"]` |

### 第二轮（同一 agent resume 复核）— **PASS**

复核证据：uv.lock 中 `click-repl → prompt-toolkit`、`prompt-toolkit → wcwidth` 链确证独占闭包为 15 项（`tzdata` 与 pandas 共用须保留、`mako` 不存在）；§4.3 与 lock 完全一致；§9 Q3 口径自洽；D7-D10 三要素齐备；`exclude` 与 11 个 `include` 前缀无交集；§11 首轮记录与正文一致。P1/P2 清零。
