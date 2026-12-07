# RESEARCH — A-03 + A-04 合批：打包声明补全 / 安装态 CI + 依赖分层修正（Step 1-2）

> **批次**：A-03（P1 打包与安装态 CI）+ A-04（P2 依赖分层修正）
> **日期**：2026-12-07
> **状态**：Step 1-2 完成（复审见 §10）；未写任何代码、未提交。
> **下游**：[DESIGN](DESIGN_a_03_a_04_packaging.md)（Step 3-4 完成）← 本文件
> **基线**：`5949581`（A-05 关闭提交）；全量 1819 passed + 1 skipped；collect 1820；mypy 168 files 0；black 356。
> **档案位**：T1（packaging = 契约/真值源级改动：pyproject + uv.lock + CI workflow + 安装语义，强制完整十步）。

---

## 0. 结论（先行）

1. **A-03 为发布级缺陷，已 E2 实证**：wheel 仅含 `Factor_Trading_v3_0/`（55 文件，即根壳 + core）；11 个顶层包与 `cli` 入口全部缺失；干净 venv 安装后 `factor-trading --help` **exit 1**（`ModuleNotFoundError: No module named 'cli'`）。现有 CI 因全程在仓库根 cwd 运行（pytest/mypy/arch-check 三 job 均如此）而**假绿**——源码 cwd 下顶层导入天然可用，打包缺陷被环境掩盖。
2. **A-04 为低风险清理**：`celery / sqlalchemy / pymysql / psycopg2` 全仓 `.py` 零导入（E3 正则全仓扫描 0 命中；两轮历史审计交叉确认），删除后须 `uv lock` 重解析并以 `uv lock --check` 门禁保持。
3. **推荐路线 M-A**（§5）：显式声明 11 个顶层包 + `py-modules=["cli"]`；否决 M-B（命名空间大迁移）与 M-C（自动发现）。
4. **本批必须新增安装态机械门禁**（build wheel → 干净 venv 安装 → import smoke + console script），否则修复无回归保护（对齐 A-01 教训：缺陷被执行但无断言）。
5. **裁决点已收敛为 D1-D10**（§6），其中 D2（`Factor_Trading_v3_0.*` 命名空间去留）与 D4（A-04 范围）为方案级分叉，需 Step 3 显式裁决。

---

## 1. 背景与范围

- **来源**：[终审](REVIEW_framework_audit_final_2026-12-04.md) A-03（P1-3）/ A-04（P2，复核降级）；[PROGRESS §1.4.1](PROGRESS.md) L259-260 立项；终审 §6 建议第 3 位「A-03 + A-04 合批」。前置：A-05 已关闭（`f2e6a9b`），本批无阻塞依赖。
- **A-03 范围**：packaging 声明补全 + 安装态验证。**A-04 范围**：死依赖清理；「依赖分层修正」的完整形态（data/providers 拆 extra）超出原审计口径，候选扩展在 D4 显式裁决，默认最小范围。
- **非目标**：PyPI 发布流程、twine/签名、版本单源化、覆盖率门禁（A-17）、pip-audit/dependabot（O 登记）。
- **证据级别标注**：A-03 问题本身 E3 静态读码，本批 Step 1 已补 **E2 探针**（§3）实证终审要求；A-04 为 E3（全仓 grep）。

---

## 2. 代码事实（E3）

### 2.1 A-03 打包事实

| ID | 事实 | 证据 |
|---|---|---|
| **C-A03-01** | `[tool.setuptools].packages` 仅声明 `"Factor_Trading_v3_0"` 与 `"Factor_Trading_v3_0.core"` 两项；`[tool.setuptools.package-dir]` 将 `"Factor_Trading_v3_0"` → `.`、`"Factor_Trading_v3_0.core"` → `core` | [pyproject.toml](../pyproject.toml#L87-L98) |
| **C-A03-02** | 顶层可导入包实有 **11 个**（均有 `__init__.py`）：`core / live / services / strategies / filter / agents / batch_backtest / factor_library / order_strategy / strategy_evaluation / web`；另根目录有 `cli.py` + 根 `__init__.py` | 目录扫描（2026-12-07） |
| **C-A03-03** | `[project.scripts] factor-trading = "cli:main"` 指向顶层模块 `cli`，但 `cli` 既不在 packages 也无 `py-modules` 声明 | [pyproject.toml](../pyproject.toml#L55-L56) |
| **C-A03-04** | 全仓业务代码统一**顶层导入**（`from core.X import` / `from live.X import` / `from services.X import` …）；`Factor_Trading_v3_0.*` 前缀导入 0 处（仅根/`core` 的 `__init__.py` docstring 文字提及该形态作为「用户显式导入示例」） | 全仓 grep `Factor_Trading_v3_0`：仅 [__init__.py](../__init__.py#L5)、[core/__init__.py](../core/__init__.py#L5-L6) 三处注释 |
| **C-A03-05** | ADR-016（TD-1.2 轻量子包化）决策 ②「pyproject 最小子包化——仅声明实际依赖的 `Factor_Trading_v3_0` 与 `Factor_Trading_v3_0.core`，其他子包按需追加」；决策段记录 cwd 形态（`from core.config import`，L160），`Factor_Trading_v3_0.*` 形态记录于根/core `__init__.py` docstring → 本批修复触碰该 ADR 契约，须显式修订 | [DECISIONS.md](DECISIONS.md#L155-L161)；[__init__.py](../__init__.py#L5) |
| **C-A03-06** | CI 三 job 全部仓库根 cwd 运行：test job `pip install ".[dev,services]"` 后直接 `python -m pytest tests/`（cwd=repo）；mypy/arch-check 同理 → 顶层导入靠 cwd 兜底，安装态从未被验证 | [tests.yml](../.github/workflows/tests.yml#L34-L77) |
| **C-A03-07** | README 安装路径均为 editable（`pip install -e .` × 3 处 / `uv sync --all-extras`），无 wheel 安装验证；editable 模式 setuptools 仍按 packages 声明建链接——`-e .` 安装态同样缺 11 包与 cli | [README.md](../README.md#L231-L246) L85/L274 |

### 2.2 A-04 依赖事实

| ID | 事实 | 证据 |
|---|---|---|
| **C-A04-01** | `celery / sqlalchemy / pymysql / psycopg2`（`psycopg2-binary`）全仓 `.py` **零导入**：正则 `(^|[^.\w])(import\|from)\s+(celery\|sqlalchemy\|pymysql\|psycopg2)\b` 0 命中 | 全仓 grep（2026-12-07，HEAD `5949581`） |
| **C-A04-02** | 四者位于**必装** `[project.dependencies]`（非 extra）：`sqlalchemy>=2.0.0`(L41) / `pymysql>=1.0.0`(L42) / `psycopg2-binary>=2.9.0`(L43) / `celery>=5.3.0`(L45)；`redis>=4.5.0`(L44) 为 services 真实使用（A-05 已实证），不在清理范围 | [pyproject.toml](../pyproject.toml#L41-L45) |
| **C-A04-03** | `uv.lock` 中四者既有独立包体（celery L290 / psycopg2-binary L2365 / pymysql L2649 / sqlalchemy L3342）又有本项目 require-specifier 声明（L898/L912/L914/L925）→ 删除必改锁文件；lock 由 uv 管理、禁止手改 | [uv.lock](../uv.lock#L898-L925)；uv 官方 layout 文档 |
| **C-A04-04** | `tushare / akshare` 仅 [scripts/fetch_universe.py](../scripts/fetch_universe.py#L91-L104) 两处**函数内延迟导入**（`import tushare as ts` / `import akshare as ak`，均带 `type: ignore[import-not-found]`）；CI 测试路径不含该脚本 → 移出必装不破坏测试，是否转 optional 为 D4 裁决 | grep 全仓 2 命中 |
| **C-A04-05** | 延伸观察：`pytest>=7.4.0` 同时出现在必装 `dependencies`(L52) 与 `[project.optional-dependencies].dev`(L60)——生产必装含测试框架属同类分层缺陷，但**不在 A-04 原始四项**；是否纳入本批为 D4 显式裁决（避免范围膨胀） | [pyproject.toml](../pyproject.toml#L52-L60) |

---

## 3. E2 探针（打包/安装态实证，2026-12-07，基线 `5949581`）

探针环境：仓库外 `%TEMP%\a03_probe`（构建产物 + 独立 venv），工作区零污染。

| # | 操作 | 读数 |
|---|---|---|
| **P1** | `uv build --wheel --out-dir` | 成功：`factor_trading_v3-3.0.0-py3-none-any.whl`；wheel 顶层仅 `{Factor_Trading_v3_0, *.dist-info}` |
| **P2** | wheel 内容扫描（zipfile） | `HAS_CLI=False`、`HAS_LIVE=False`；包内 55 文件 = `Factor_Trading_v3_0/__init__.py` + `cli.py` + `core/*.py`（`cli.py` 以包内数据被顺带收录，但 entry_points 仍指顶层 `cli`） |
| **P3** | 干净 venv（`python -m venv`）`pip install --no-deps <wheel>` 后 `find_spec` | `live=None` / `services=None` / `core=None` / `cli=None`；仅 `Factor_Trading_v3_0(.core/.cli)=True` |
| **P4** | 同 venv `factor-trading --help` | **exit 1**，`ModuleNotFoundError: No module named 'cli'`（console script 入口坏死） |
| **P5** | 附带验证（A-04 关联） | `--no-deps` 安装只装本包；「模块缺失」（打包缺陷）与「依赖缺失」（`No module named 'numpy'`）为**可区分错误** → 安装态断言可分级（D6 依据） |

> 与终审 E3 结论互证：终审 A-03 依据 = pyproject L87-98 + L55-56；本探针给出**运行时实证**（此前审计仅静态）。A-01 教训沿用：修复后无安装态断言则无回归保护。

---

## 4. 外部事实（来源三层阶梯 + 引用核验）

### 4.1 来源分层

| 来源 | 层级 | 用途 |
|---|---|---|
| setuptools 官方文档 *Configuring setuptools using pyproject.toml*（pypa.io） | T1 官方一手 | packages / py-modules / package-dir / 自动发现语义 |
| setuptools 官方 *Package Discovery*（pypa.io，同站） | T1 官方一手 | flat-layout 自动发现排除规则 |
| uv 官方文档 *Project structure and files*（docs.astral.sh） | T1 官方一手 | uv.lock 管理 / uv sync / 项目环境 |
| 本仓 CI 现状（tests.yml）+ 终审/复核审计 | T2 仓内实测 | 现状基线 |

### 4.2 引用验证表（F4，≥3 条）

| # | 引用主张 | 验证方式 | 结果 |
|---|---|---|---|
| R1 | `[tool.setuptools].packages` 支持显式数组；`package-dir` 仅显式列包时使用；`py-modules` 用于顶层单文件模块 | WebFetch pypa.io pyproject_config（2026-12-07） | ✅ 配置键表原文含 `py-modules` / `packages` / `package-dir` 三键 |
| R2 | `packages` 与 `py-modules` 均未指定时触发自动发现；flat-layout + 根目录自定义目录可能需要 `find` 指令 | 同上（Automatic Discovery 段） | ✅ 原文「should cover most…such as src-layout and flat-layout…you might need to use the find directive」 |
| R3 | `uv.lock` 由 uv 自动创建/更新（`uv lock` 显式、`uv sync/run` 自动），不应手改 | WebFetch docs.astral.sh concepts/projects/layout（2026-12-07） | ✅ 原文「managed by uv and should not be edited manually」 |
| R4 | setuptools flat-layout 自动发现默认排除 `tests/docs/examples/scripts/tools` 等常见非分发目录 | pypa.io package_discovery（FlatLayoutPackageFinder 默认排除表，同站检索） | ⚠️ 部分验证：排除机制存在已确认，默认表逐项未核（M-C 否决主论据为「显式 > 隐式」，独立于本条成立；细节以 DESIGN 复核为准） |
| R5 | console script 入口解析 `project.scripts` 生成 entry_points.txt，指向的模块必须在发行物内 | wheel 实测 P2：entry_points.txt 含 `factor-trading = cli:main` 而顶层 `cli` 缺失 → 运行时崩溃 | ✅ E2 互证 |

> 引用来源层级均为 T1（官方一手）；其中 R4 的**验证置信度**为部分验证（⚠️），其余全验证——两个维度独立评估，不因来源 T1 而拔高置信度（F1/F3）。抓取日期统一 2026-12-07。

---

## 5. 方案候选（M-A / M-B / M-C）

### M-A：显式声明顶层包 + `py-modules`（**推荐**）

- `packages` 显式列 11 个顶层包（或 `[tool.setuptools.packages.find] where=["."] include=[...]` 白名单指令）；`py-modules=["cli"]`；不再需要 `package-dir` 映射（setuptools 默认以 pyproject 所在目录为根）。
- 兼容性：与 C-A03-04 的全仓顶层导入约定**零冲突**；源码 cwd 运行、editable、wheel 三形态导入路径一致（`import live` 均可用）。
- 代价：需裁决 `Factor_Trading_v3_0.*` 旧命名空间去留（D2）；11 包白名单是维护面（新增顶层包须显式追加——正是 ADR-016「按需追加」语义的延续）。

### M-B：命名空间迁移（全部改 `Factor_Trading_v3_0.*` 导入）

- 保持现 packages 声明，把全仓 ~7 类导入前缀改写。
- **否决理由**：① 违反 C-A03-04 既有约定，改动面横跨 core/live/services/tests 全部模块（数百文件），与本批「打包声明」目标不成比例；② pyproject 包名 `factor-trading-v3` 与 import 名 `Factor_Trading_v3_0` 本身不一致（连字符 vs 下划线+版本尾巴），命名空间语义已经漂移；③ ADR-016 影响段记录的 cwd 形态（`from core.config import`）是文档明文示例，M-B 等于推翻已实施的 ADR。
- 代价若强行走：需全新迁移批次 + 全量 import 重写 + 回归窗口，收益仅「命名空间美观」。

### M-C：自动发现（删 packages 声明，交给 setuptools）

- **否决理由**：① 本仓根目录混布 `docs/ tests/ scripts/ tools/ examples/ data/ sessions/` 等非分发目录，flat-layout 自动发现的排除依赖 setuptools 内置默认表（R4），行为不可预测且随 setuptools 版本漂移；② 与本仓「显式 > 隐式」审计原则（指纹/配置类批次一贯立场）冲突；③ 11 包白名单 vs 自动发现全收，后者会把 `tests/` 等误收进发行物的风险显性化。
- 附带实验注：M-C 的实际发现结果**未做探针**（评估为不必要——即使可用，隐式行为本身即否决理由）；若 Step 3 需要实证可补 1 条探针。

---

## 6. 候选决策（D1-D10，供 DESIGN 裁决）

| ID | 决策点 | 候选 | 调研倾向 |
|---|---|---|---|
| **D1** | 打包路线 | M-A / M-B / M-C | **M-A**（§5） |
| **D2** | `Factor_Trading_v3_0.*` 命名空间去留 | (a) 保留双路径并存（同一文件两份 copy + import 身份分裂风险）；(b) 弃用并从 packages 移除，同步修订 ADR-016 + 根/core docstring（**倾向 b**：消除 isinstance/pickle 身份分裂与体积重复；旧导入形态仅存在于文档示例，无代码引用） | b |
| **D3** | cli 入口修复形态 | (a) `py-modules=["cli"]`（单文件，最小改动）；(b) 升级为 `cli/` 包 | a |
| **D4** | A-04 范围 | (a) 仅删四死依赖（审计原口径）；(b) (a)+`pytest` 移出必装（dev extra 已有，低争议）；(c) (b)+tushare/akshare 转 `[data]` extra；(d) 全面 extras 重分层（matplolib/seaborn/plotly/bs4/lxml 等按用途拆） | **b**（c/d 超出审计口径，留 O；tushare/akshare 转 extra 后 scripts 用户需显式装，破坏「开箱即用工具脚本」，收益不明确） |
| **D5** | uv.lock 处理 | 删依赖后 `uv lock` 重解析 + `uv lock --check` 门禁保持 exit 0；CI lock-check job 不动 | 直通 |
| **D6** | 安装态 CI 形态 | (a) 并入 test job 尾部；(b) 独立 `install-check` job：`uv build` → 新建 venv → 安装 wheel（**全依赖**，真实形态）→ `python -c "import core, live, services, strategies, filter, cli"` → `factor-trading --help` exit 0 →（**倾向 b**：与 test job 的依赖安装路径解耦；全依赖安装为最强断言，P5 证明 no-deps 模式只能验模块发现性） | b |
| **D7** | 根 `__init__.py` 安装态可见性 | 顶层包声明后根 `__init__.py` 不入 wheel（非包非 module）→ 安装态无 `import factor_trading_v3` 入口；版本改由 `importlib.metadata.version("factor-trading-v3")` 提供。候选：(a) 接受（安装态用户用顶层包导入）；(b) 加 thin shim module | **a**（b 为过度工程；docstring 示例同步修订即 D2 一部分） |
| **D8** | CI uv 版本一致性 | CI 侧 `uv build` 由 `astral-sh/setup-uv@v10.3.3` 安装的 **uv 0.11.14** 执行（action 版本 v10.3.3 ≠ uv 版本 0.11.14，勿混淆；与 lock-check job 同一 uv）；本地探针 uv 版本不构成契约 | 直通 |
| **D9** | A-17 边界 | 本批 install-check 只做 import + console script；black/覆盖率门禁留 A-17 | 直通 |
| **D10** | 文档同步 | README 安装节补 wheel 安装态说明；ADR-016 修订（D2=b 时）；CHANGELOG 两条（packaging fix + deps removal） | 直通 |

---

## 7. 锚点（TA）与测试候选（T-）

### 7.1 改动锚点

| ID | 锚点 | 类型 |
|---|---|---|
| TA-1 | [pyproject.toml](../pyproject.toml#L87-L98) `[tool.setuptools]` packages/package-dir/py-modules | 修改 |
| TA-2 | [pyproject.toml](../pyproject.toml#L41-L45) dependencies（四死依赖；D4(b) 时含 L52 pytest） | 修改 |
| TA-3 | [uv.lock](../uv.lock#L898-L925) 重解析 | 再生 |
| TA-4 | [.github/workflows/tests.yml](../.github/workflows/tests.yml) 新增 install-check job | 修改 |
| TA-5 | [README.md](../README.md#L231-L246) 安装节 | 修改 |
| TA-6 | [docs/DECISIONS.md](DECISIONS.md#L155-L161) ADR-016 修订（D2=b） | 修改 |
| TA-7 | [__init__.py](../__init__.py#L5) / [core/__init__.py](../core/__init__.py#L5-L6) docstring（D2=b） | 修改 |
| TA-8 | 新测试：安装态断言若以 pytest 内测呈现（D6=a 时）；D6=b 则为 CI 步骤而非 pytest 用例 | 视 D6 |

### 7.2 测试/门禁候选

- **T-A03-01**（E2）：wheel 内容白名单断言——构建 wheel 后检查顶层恰含 11 包 + `cli.py` + dist-info，无 `tests/`、无 `Factor_Trading_v3_0/`（D2=b）。
- **T-A03-02**（E2）：干净 venv 安装态——`import core, live, services, strategies, filter, agents, batch_backtest, factor_library, order_strategy, strategy_evaluation, web, cli` 全部成功。
- **T-A03-03**（E2）：`factor-trading --help` exit 0（且不再出现 `No module named 'cli'`）。
- **T-A04-01**（E1）：`uv.lock` 无四死依赖包体与 require-specifier；`uv lock --check` exit 0。
- **T-A04-02**（E1）：pyproject `dependencies` 不含四项（D4(b) 时亦不含 pytest）；`grep` 全仓导入仍 0（确保未来有人 re-import 时 fail 的守卫属 lint-imports 扩展，登记 O）。

---

## 8. 门禁基线（Step 9 前提）

| 门禁 | 基线读数（`5949581`） | 本批预期 |
|---|---|---|
| 全量 pytest（MPLBACKEND=Agg） | **1819 passed + 1 skipped** | 不回归；+0~N（视 D6 是否新增 pytest 用例） |
| collect | **1820** | 1820 + Δ |
| mypy（CI 同款目标） | **168 files 0** | 不变（pyproject/uv.lock 非 .py；fetch_universe 已有 type: ignore） |
| black | **356 unchanged** | 不变 |
| lint-imports | **3 kept / 0 broken** | 不变 |
| `uv lock --check` | exit 0 | 删依赖重解析后**保持 exit 0** |
| golden / HM / p060b / a05 子集 | 25 / 8 / 38 / 11 | 不变 |
| NUMBA_DISABLE_JIT 子集 | 80 | 不变 |
| P-015 复放 | 28 断言 + 1 豁免 | 不变（打包改动不触代码语义） |
| **新增：install-check job** | 无（CI 假绿缺口） | **绿**（T-A03-01..03 断言以 CI 步骤形态落地） |

---

## 9. 未决（U）与观察（O）

| ID | 事项 | 倾向 |
|---|---|---|
| U-A03-1 | D2 双路径 import 身份分裂（`Factor_Trading_v3_0.core.config` 与 `core.config` 同时存在 → isinstance/pickle 语义分裂） | D2=b 消除 |
| U-A03-2 | editable 安装（README 主路径）在 packages 变更后行为 | Step 9 探针复验（`pip install -e .` 后 import smoke） |
| U-A03-3 | `cli.py` 是否依赖 cwd 相对路径（`Path.cwd()` 语义） | Step 1 读码：cli 使用 argparse + Path，`cmd_run` 读配置路径参数——安装态从任意 cwd 运行需 DESIGN 复核路径解析 |
| U-A04-1 | 删依赖后 `uv.lock` 重解析是否连带升级其他包（lock 全量再解析风险） | `uv lock` 后 diff 审查；若连带升级则钉回 |
| O-A03-1 | PyPI 发布 / twine / 版本单源 | 记录不实现 |
| O-A03-2 | extras 细分（`[data]`/`[plot]`/`[all]`） | A-04 完整分层留后续 |
| O-A03-3 | A-17（black/coverage 门禁） | 不在本批 |
| O-A03-4 | 仓库根历史遗留 `factor_trading_v3.egg-info/` 与 `build/`（旧构建残留）——M-A 重建前应清理，否则陈旧 egg-info 可能干扰构建卫生 | 登记；Step 9 实施时清理 + `.gitignore` 复核 |
| O-A04-1 | 依赖版本下限审计（`>=` 下限普遍过旧） | 记录不实现 |
| O-A04-2 | 「死依赖再引入」守卫（lint-imports 外部依赖白名单扩展） | 记录，可并入 A-17 |
| O-A04-3 | dependabot/renovate | 记录不实现 |

---

## 10. Step 2 复审记录

**第一轮（2026-12-07，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 4 P3。核对结论：§2 行号逐条吻合（pyproject/uv.lock/tests.yml/README/fetch_universe/docstring）；零导入断言独立复核通过；探针实物复核一致（wheel 61 项 = 55 包文件 + 6 dist-info，顶层仅 `Factor_Trading_v3_0`，`HAS_TESTS=False`）；基线读数与 PROGRESS L261 一致；M-B「数百文件」量化实证（265 个 .py 含顶层导入）；无重大决策点遗漏。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | C-A03-05「影响段同时记录两种导入形态」失准：L161 仅记录 cwd 形态，`Factor_Trading_v3_0.*` 形态在根/core docstring（C-A03-04 已归位） | 已改 C-A03-05 为「影响段记录 cwd 形态，另一种见 docstring」，证据列补 `__init__.py` |
| P3-2 | D8 措辞混淆：action 为 `setup-uv@v10.3.3`，0.11.14 是其安装的 uv 版本 | 已改 D8 注明 action 版本 v10.3.3 ≠ uv 版本 0.11.14 |
| P3-3 | R4 标 ✅ 与「细节以 DESIGN 复核为准」自相矛盾 | 已降为 ⚠️ 部分验证，并注明 M-C 否决主论据独立成立 |
| P3-4 | 遗漏观察：仓库根有历史遗留 `factor_trading_v3.egg-info/` 与 `build/`，陈旧 egg-info 可能干扰构建卫生 | 已新增 O-A03-4（Step 9 清理 + .gitignore 复核） |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 2 P3。第一轮 4 项 P3 逐条核实全部落回；C-A03-05 改后与 D2/TA-6 自洽、O-A03-4 编号连续、§0/§5/§8 未被误改。2 项残留 P3 均为展示级并已处置：

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-5 | O-A03-4 排在 O-A04 组之后，破坏 A03/A04 前缀分组排列 | 已移至 O-A03 组内（O-A03-3 之后） |
| P3-6 | §4.2 尾注「无降级引用」紧随 R4 ⚠️，来源层级与验证置信度两维度并存易误读 | 已改为「来源层级均为 T1；R4 验证置信度为部分验证，其余全验证——两维度独立评估」 |

**Step 2 闭环：两轮复审 P1/P2 清零，可进 Step 3（DESIGN）。**
