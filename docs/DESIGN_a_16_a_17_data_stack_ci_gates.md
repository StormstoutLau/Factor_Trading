# DESIGN — A-16 + A-17：数据栈收敛 / CI 门禁补齐（Step 3）

> **批次**：A-16 + A-17（P3×2 合批；「P3 数据与门禁组」）
> **日期**：2026-12-09
> **上游**：[RESEARCH](RESEARCH_a_16_a_17_data_stack_ci_gates.md)（Step 1-2 完成；Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/4 P3 全落回，文献 4/4、锚点 15/15、探针重放与覆盖率复算逐值一致，见 RESEARCH §10）
> **下游**：[IMPL](IMPL_a_16_a_17_data_stack_ci_gates.md)（Step 5-6 完成：C1-C9 + 18 例源码；Step 6 复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回 + 原型五场景实证，可进 Step 7）→ [CHECKLIST](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)（Step 7-10 完成，批次关闭：80 验收项 + 13 登记 + 6 占位 = 99 条；验收定稿 86/86）。
> **基线**：`7f41c81`（A-14+A-18+A-19 关闭提交，工作树干净）；collect **1892**；全量 **1891 passed + 1 skipped**（CI run `48238543556` 五 job 全绿；触发 commit `915d605`，`7f41c81` 为其后仅文档变更——RESEARCH §10 P3-3 注记）；mypy **169 files 0**；black **363**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；覆盖率 TOTAL **90.34%**（core 89.55 / live 92.52 / services 92.74 / strategies 93.54）。
> **状态**：**Step 3-4 完成**（D-A16-1..6 / D-A17-1..6 定稿；Step 4 独立复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/4 P3 全落回——P2-1 锁版本 black 实证同值、P3×4 修订，见 §9；承接 RESEARCH §10 P3-3/P3-4）；**Step 10 批次关闭**（feat `b62eac9` 推送，CI run `48300359670` 六 job 全绿；下游链 RESEARCH→DESIGN→IMPL→CHECKLIST 全收口，验收定稿 86/86）。

---

## 1. 结论先行与变更清单

**结论**：A-16 采用 **M-A「V3 数据适配器」**——新增 `core/v3_data_adapter.py`，价格经 `DataManager.get_adj_price`、掩码经 `UniverseFilter`、因子由调用方显式传入，`VectorBacktestEngine` 数值内核零改动；V3 limitations 升 **schema 1.5** 并新增 `data_provenance`（3 键）使口径可审计。A-17 采用 **M-A「独立 quality job」**——black + coverage（阈值 **85**）单版本（3.11）运行，test/arch 安装切 `uv sync --frozen --extra dev --extra services`，lock-check/install-check 保留。

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/v3_data_adapter.py`（新建） | `build_v3_loader(dm, cfg, *, adjustment="hfq", factor=None, factor_name="factor", masks=True, include_open=False) -> DataLoaderV3`；价格/掩码/因子组装 + provenance | 新增（约 +95 行） |
| **C2** | `core/data_v3.py` | `DEFAULT_DATA_PROVENANCE` 常量；`__init__` 增 `self.data_provenance`；`save` 增键、`load` 用 `.get` 兼容旧 pickle | 修改（约 +12/−2） |
| **C3** | `core/engine_v3_vector.py` | `V3_LIMITATION_SCHEMA_VERSION` **1.4 → 1.5**；limitations 增 `data_provenance`（取自 `dl.data_provenance`）；模块 docstring 同步 | 修改（约 +4/−2） |
| **C4** | `docs/BACKTEST_ENGINE_UPGRADE_PLAN.md` | L41「复权处理 ✅」改为「⚠️ 调用方提供复权价；A-16 适配器可复用 V2 复权」并回链 | 修改（1 行） |
| **C5** | `tests/test_a16_a17_data_stack_ci_gates.py`（新建） | **18 例**：A-16 12（T-A16-01..12）+ A-17 6（T-A17-01..06） | 新增 |
| **C6** | `tests/test_a01a_v3_direction_semantics.py`、`test_a01b_v3_execution_semantics.py`、`test_a01b2_v3_cash_lot_cost.py`、`test_a01b3_v3_execution_price.py`、`test_a01c_v3_price_validity.py` | 既有契约锁适配：各文件 `LIMITATION_KEYS` 增 `data_provenance`（a01a L35 / a01b L40 / a01b2 L50 / a01b3 L63 / a01c L48）；schema 断言 1.4 → 1.5（a01a L158 / a01b L207 / a01b2 L297 / a01b3 L264 / a01c L266）；**a01c L371 `len(LIMITATION_KEYS) == 16` → 17**（跨 4 模块循环断言，Step 4 P3-1 补入）。共 **11 行**，不改断言语义强度 | 修改 |
| **C7** | `.github/workflows/tests.yml` | 新增 `quality` job（3.11：black + coverage **--cov-fail-under=85**）；test/arch 改 setup-uv + `uv sync --frozen --extra dev --extra services` + `uv run`；移除 pip cache；lock-check/install-check 不改 | 修改（约 +30/−18） |
| **C8** | `CHANGELOG.md` | Step 9/10 一条（A-16 schema 1.5 + 适配器；A-17 CI 门禁） | 修改 |
| **C9** | `docs/PROGRESS.md` | §1.4.1 两行 in-progress + §3.156 Step 3-10 台账 | 修改 |

> **无新增依赖**（black/pytest-cov 已在 `dev` extra；pytest/uv 均为既有工具）；**无 golden 重录**；**不改** `core/config.py`、`core/data.py`、`filter/`、`services/`、`live/`、`pyproject.toml`、`uv.lock`。

---

## 2. 决策表（D-*；每条含被拒替代方案 + 理由 + 代价）

### 2.1 A-16

| ID | 决策 | 被拒替代方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-A16-1** | **新增适配器模块** `core/v3_data_adapter.py`（M-A），V3 引擎零改动 | ①扩展 `DataLoaderV3` 参数并在 V3 内实现复权/停牌/ST/行业（M-B）；②仅文档声明 + 调用方自备（M-C）；③弃用 V3（M-D） | ①复制 A 股规则 → 与 V2 双真相，涨跌停/ST/行业规则漂移风险高，工作量大；②不满足审计「至少补齐」，raw/hfq 无法运行时识别，仍可能静默失真；③tests/tools/external_benchmark 依赖且性能价值仍在 | 新增 1 个生产模块 + `core → filter` 依赖（`core/factory.py` 已有先例，C2 契约不禁 filter）；mypy **169→170**、black **363→365** |
| **D-A16-2** | 价格默认 **`hfq`**，`raw`/`qfq` 显式可选；非法值 `ValueError` | 默认 `raw` | V2 收益口径默认 hfq（`data.py` L483-490）；V3 作为筛选工具，收益连续性优先；raw 会让拆股直接变成 -50%（P-A16-2） | 与 V2 执行 raw 口径不同 → 由 `data_provenance.price_adjustment` 显式披露，调用方可选 raw |
| **D-A16-3** | 掩码默认取 `UniverseFilter` 的 `buyable/sellable`，reindex 到 close 后 **fillna(False)**；`masks=False` 时 provenance 记 `caller` | 缺省 fillna(True) / 不 reindex | 缺失覆盖按不可交易处理是保守口径，避免静默买入未覆盖标的；不 reindex 会触发 V3 形状校验失败 | 与 V2 在某些「无掩码覆盖」列上更严格（保守），文档 + INV-A16-3 登记 |
| **D-A16-4** | 因子由调用方显式传入（`factor`），**不**在适配器内跑 `FactorPipeline`；未传则沿用 V3 动量回退 | 适配器内自动 `FactorPipeline.process` | 预处理（去极值/中性化/标准化）会静默改变因子语义，且需 tradable_mask 顺序依赖；筛选工具不应隐式改因子 | 调用方需自行预处理；登记 O-A16-4 |
| **D-A16-5** | 「行业语义」= `UniverseFilter` 的**行业排除掩码**（`exclude_industries/excluded_industries`）；**行业上限**（optimizer 层）声明 unsupported | 为 V3 新增行业上限优化器 | V3 无组合优化器，新增优化器超出 A-16 范围（审计验收仅要求行业语义最小集） | `data_provenance.industry_cap="unsupported"`；O-A16-2 登记 |
| **D-A16-6** | limitations 升 **schema 1.5**，新增 `data_provenance` 3 键；`from_pandas_dataframes` 默认 `caller/caller/unsupported` | ①塞进 `masks_applied/price_guard` 子字典；②不改 limitations 只写文档 | ①破坏既有子字典键契约且语义混杂；②复权/行业缺口仍不可审计，违背 A-16 目标 | 5 个 A-01 测试文件需同步 key 集与 schema 版本（C6，10 行）；下游按 schema 版本处理 |

### 2.2 A-17

| ID | 决策 | 被拒替代方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-A17-1** | 新增独立 **`quality` job**（py3.11），black + coverage 各跑一次 | 在 test job 内加步骤（M-B） | matrix 3.11/3.12 双跑 black/coverage → 重复耗时、覆盖率双版本噪声；失败定位不清晰 | CI job **5→6**；quality ≈ 7-9 分钟（全量覆盖率本地 435.59s） |
| **D-A17-2** | 覆盖率阈值 **85%**（实测 90.34%，留 5.34pp） | 90 / 88 / 80 | 90 余量过小（3.11/3.12 语句差异 + 新代码可能拉低）；80 过松失去门禁意义 | 首版偏低；O-A17-3 登记「首跑后回读实测，逐步上调」 |
| **D-A17-3** | coverage 只跑 **3.11 单版本**，不上传 artifact（term 报告进日志） | 双版本 / 上传 coverage.xml | 双版本重复；artifact 非审计必需（复核口径仅「补覆盖率」） | 覆盖率历史趋势不可下载；O-A17-4 登记可选后续 |
| **D-A17-4** | test/arch 安装切 **`uv sync --frozen --extra dev --extra services`** + `uv run`；移除 pip cache | 保持 pip（只加 black/coverage） | 审计明确「统一 uv 安装」；`uv sync --frozen` 与 lock-check 同源，消除 pip/uv 双路径 | CI 环境由 uv 解析（`--frozen --dry-run` exit 0 已验证）；`setup-uv` **新增 3 个**（test/quality/arch-check；现有 lock-check/install-check 已 2 个，共 5）；本地开发勿用 `uv run`（会 prune 本地 .venv 的 web extra），本地复跑用 `.venv` 直跑或 `uv tool run` 隔离 |
| **D-A17-5** | `--cov-fail-under=85` 写在 **workflow**（不新增 `[tool.coverage]`） | pyproject `fail_under` 单一来源 | 阈值需与 CI 命令同屏可审；避免 pytest-cov 配置读取路径歧义（RESEARCH S2 caveat） | 本地复跑需带同参数（文档写明）；阈值变更需改 workflow |
| **D-A17-6** | lock-check 与 install-check **保留**；install-check 仍 pip 装 wheel | 删除 install-check / 改 uv 装 wheel | install-check 验证 wheel 安装态与 console script，是独立价值；uv 装 wheel 也可但无必要改动 | 保留 1m1s job；双路径中的 pip 仅用于「安装态验证」，不属开发安装路径 |

---

## 3. 接口与数据流

### 3.1 A-16 适配器签名

```python
# core/v3_data_adapter.py
from typing import Literal
import pandas as pd
from core.config import BacktestConfig
from core.data import DataManager
from core.data_v3 import DataLoaderV3

Adjustment = Literal["hfq", "qfq", "raw"]

def build_v3_loader(
    dm: DataManager,
    cfg: BacktestConfig,
    *,
    adjustment: Adjustment = "hfq",
    factor: pd.DataFrame | None = None,
    factor_name: str = "factor",
    masks: bool = True,
    include_open: bool = False,
) -> DataLoaderV3:
    """从 V2 语义源组装 V3 数据加载器（A-16）。

    - 价格：dm.get_adj_price(kind, adjustment)；include_open=True 时额外装载 open
    - 掩码：UniverseFilter(dm, UniverseFilterConfig.from_universe_config(cfg.universe))
            .build_masks() 的 buyable/sellable，reindex 到 close 后 fillna(False)
    - 因子：调用方显式传入；未传则 V3 内部动量回退
    - 非法 adjustment / factor 对齐失败 / 需要 open 但文件缺失 → ValueError
    """
```

**数据流**：

```
BacktestConfig + DataManager(PklDataProvider)
        │
        ├─ get_adj_price("close"/"open", adjustment) ──┐
        ├─ UniverseFilter.build_masks() → buyable/sellable ──┤
        └─ factor (caller) ────────────────────────────────┤
                                                           ▼
                                   DataLoaderV3.from_pandas_dataframes(...)
                                   loader.data_provenance = {
                                     "price_adjustment": adjustment,
                                     "masks_source": "data_manager"|"caller",
                                     "industry_cap": "unsupported",
                                   }
                                                           ▼
                                   VectorBacktestEngine.setup(loader)  # 内核零改动
                                                           ▼
                                   results["limitations"]["data_provenance"]
```

### 3.2 A-16 provenance 契约

| 键 | 取值 | 来源 |
|---|---|---|
| `price_adjustment` | `"hfq"` / `"qfq"` / `"raw"` / `"caller"` | 适配器显式写入；`from_pandas_dataframes` 默认 `"caller"` |
| `masks_source` | `"data_manager"` / `"caller"` | 适配器 `masks=True/False`；默认 `"caller"` |
| `industry_cap` | 恒 `"unsupported"` | V3 无优化器（D-A16-5） |

- `DataLoaderV3.save/load`：新增 `data_provenance` 键；`load` 用 `save_dict.get("data_provenance", DEFAULT_DATA_PROVENANCE)` 兼容旧 pickle（O-A16-3）。
- `V3_LIMITATION_SCHEMA_VERSION`：`"1.4" → "1.5"`；limitations 顶层增 `data_provenance`，其余 16 键逐字不变。

### 3.3 A-17 workflow 契约

| Job | 变更 |
|---|---|
| `test`（matrix 3.11/3.12） | +`astral-sh/setup-uv@v10.3.3`（0.11.14）；删除 pip cache 步骤；`pip install` → `uv sync --frozen --extra dev --extra services`；命令改 `uv run python -m pytest …` / `uv run python -m mypy …` |
| **`quality`（新增，3.11）** | setup-python 3.11 + setup-uv 0.11.14；`uv sync --frozen --extra dev --extra services`；`uv run black --check .`；`uv run python scripts/prepare_test_fixture.py`；`uv run python -m pytest tests/ --tb=short -q --cov=core --cov=live --cov=services --cov=strategies --cov-report=term-missing --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent`（**Step 9 G8 实测追加**：该用例为 trace 开销 <10% 计时 micro-benchmark，coverage 插桩对 trace 路径额外拖慢致失真 +15.3%；普通 test matrix 仍运行该用例，性能守护不丢；O-A17-5） |
| `lock-check` | 不变（`uv lock --check`） |
| `arch-check` | 改 setup-uv + `uv sync --frozen --extra dev --extra services` + `uv run lint-imports` |
| `install-check` | 不变（`uv build` + pip 装 wheel + import/console smoke） |

---

## 4. 不变量（INV）

| ID | 不变量 | 守护 |
|---|---|---|
| **INV-A16-1** | `from_pandas_dataframes` 行为逐字不变；provenance 默认 `caller/caller/unsupported` | T-A16-09 + A-01 子集回归 |
| **INV-A16-2** | 适配器 `adjustment="hfq"` 价格 == `dm.get_adj_price(kind,"hfq")`；`raw` 同理 | T-A16-01/02 |
| **INV-A16-3** | 掩码 reindex 到 close 后缺失值 = False；buyable/sellable 形状 == close | T-A16-03/07 |
| **INV-A16-4** | 旧 pickle（无 provenance 键）可 load，默认 provenance | T-A16-10 |
| **INV-A16-5** | V3 内核 `_rebalance_kernel` / `_trade_cost` 零改动；默认路径数值不变 | T-A16-09 + golden 25 |
| **INV-A16-6** | limitations 除 `schema_version`/`data_provenance` 外 16 键逐字不变 | T-A16-11 + 5 个 A-01 契约锁 |
| **INV-A17-1** | black/coverage 仅在 `quality` job 出现一次；test matrix 不重复 | T-A17-01/04 |
| **INV-A17-2** | lock-check 与 install-check 保留且语义不变 | T-A17-03 + workflow diff |
| **INV-A17-3** | 零新增依赖（`pyproject.toml`/`uv.lock` 零 diff） | `git diff --stat` + lock exit 0 |
| **INV-A17-4** | test/arch 的测试/类型/依赖方向命令语义不变，仅启动器由 pip/python 改 uv | T-A17-03 + Step 10 CI 五+一 job |

---

## 5. 测试设计（18 例；共享 fixture = 仓外临时 pkl 目录）

| ID | 用例 | oracle | 关键断言 |
|---|---|---|---|
| T-A16-01 | adapter hfq 拆股 | 闭式 | close `[10,10,5,5]`+adj `[1,1,2,2]` → total_return ≈ 0 |
| T-A16-02 | adapter raw 拆股 | 闭式 | 同夹具 `adjustment="raw"` → total_return ≈ -0.50 |
| T-A16-03 | 停牌掩码 | 契约 | suspend=1 → `mask_data["buyable"][:, AAA]` 全 False；BBB True |
| T-A16-04 | ST 掩码 | 契约 | st=1 → ST 股不可买；provenance `masks_source="data_manager"` |
| T-A16-05 | 行业排除 | 契约 | `exclude_industries=True` + `excluded_industries=["X"]` → X 行业股不可买 |
| T-A16-06 | 辅助数据缺失 | 边界 | 无 suspend/st/industry 文件 → 不抛错、掩码安全默认、provenance 披露 |
| T-A16-07 | 形状/对齐 fail-fast | 边界 | factor index/columns 与 close 不一致 → ValueError |
| T-A16-08 | 因子透传 | 契约 | `loader.factor_data[factor_name]` 逐值等于传入因子 |
| T-A16-09 | 默认入口零行为 | 回归 | `from_pandas_dataframes` provenance 默认 + 引擎 limitations 默认 |
| T-A16-10 | pickle 兼容 | 兼容 | save/load 保留 provenance；旧 dict（无键）load → 默认 |
| T-A16-11 | limitations provenance | 契约 | schema `"1.5"`；`data_provenance` 3 键值正确；其余 16 键在 |
| T-A16-12 | 非法 adjustment | 边界 | `"adj"`/`None` → ValueError（含允许值提示） |
| T-A17-01 | workflow black | 文本 | `black --check .` 命中 ≥1 |
| T-A17-02 | workflow coverage | 文本 | `--cov-fail-under=85` 且 `--cov=core/live/services/strategies` |
| T-A17-03 | 安装统一 | 文本 | test/arch 含 `uv sync --frozen --extra dev --extra services`；lock-check/install-check 仍在 |
| T-A17-04 | 单版本门禁 | 文本 | `quality` job 存在且不含 matrix；`--cov-fail-under` 恰出现 1 次（`--cov=` 多源为 4 次，按 job 块判定 coverage 仅在 quality——Step 4 P3-3 口径订正） |
| T-A17-05 | black 门禁本地复跑 | 门禁 | `black --check .` exit 0（365 unchanged） |
| T-A17-06 | coverage 门禁本地复跑 | 门禁 | `pytest --cov… --cov-fail-under=85` exit 0 |

**既有测试适配（C6）**：`test_a01a` L35/L158、`test_a01b` L40/L207、`test_a01b2` L50/L297、`test_a01b3` L63/L264、`test_a01c` L48/L266 —— `LIMITATION_KEYS` 增 `data_provenance`，schema 断言 1.4 → 1.5。**断言强度不放宽**（仍逐键集合 + 精确版本）。

---

## 6. 风险与回退点

| ID | 风险 | 缓解 | 回退点 |
|---|---|---|---|
| **R-A16-1** | `core → filter` 依赖触发 lint-imports | C2 `forbidden_modules` 仅 live/services/strategies、C1 layers 不含 filter（RESEARCH §10 P3-1 已核）；Step 9 复跑 lint-imports | R-I1 移除适配模块，恢复 provenance 默认即可（V3 行为不变） |
| **R-A16-2** | schema 1.5 破坏下游消费者 | 版本化契约；5 个 A-01 测试同步；CHANGELOG 显式标注 | R-I2 `V3_LIMITATION_SCHEMA_VERSION` 回 1.4 + 移除 `data_provenance` + 回退 5 文件 |
| **R-A16-3** | 掩码 fillna(False) 比 V2 更严格 | 保守方向（不买入未覆盖标的）；INV-A16-3 + 文档 | R-I3 改 fillna(True) 或仅 reindex 不填充（需 DESIGN 变更） |
| **R-A16-4** | `include_open=True` 但 open.pkl 缺失 | 显式 ValueError（含 `include_open=False` 提示），不静默 | R-I4 默认不装载 open（`include_open=False`） |
| **R-A16-5** | adj_factor 缺失导致 hfq 失败 | `get_adj_price` 原错误向上抛（fail-fast），不静默回退 raw | R-I5 调用方显式 `adjustment="raw"` |
| **R-A17-1** | uv sync 环境与 pip 解析差异 | `--frozen` + lock-check 同源；Step 10 CI 实跑验证 | R-I6 回退 test/arch 为 pip 安装（保留 quality job） |
| **R-A17-2** | 覆盖率阈值在 3.11 波动 | 85 留 5.34pp；O-A17-3 首跑回读 | R-I7 下调至 80（需 DESIGN 变更） |
| **R-A17-3** | quality job 增加 CI 时长 | 单版本 + uv 缓存；可接受 | R-I8 移除 quality job（回退到无门禁，不推荐） |
| **R-A17-4** | workflow YAML 语法/缩进错误 | Step 9 本地 `python -c yaml` 解析（若 PyYAML 可用）或 CI 首跑观察 | R-I9 回退 workflow 到 `7f41c81` 版本 |

---

## 7. 门禁预估（Step 9/10 目标）

| 项 | 基线 | 预估 |
|---|---|---|
| collect | 1892 | **1910**（+18） |
| 全量 | 1891 + 1 skipped | **1909 + 1 skipped** |
| mypy（CI 串） | 169 files 0 | **170 files 0**（+`core/v3_data_adapter.py`） |
| black | 363 | **365**（+adapter +test；**锁版本 black 26.5.1 实跑 363 unchanged / exit 0** 与本地 26.10.1 同值——Step 4 P2-1 实证消解；Step 9 留痕用 `uv tool run --from black==26.5.1 black --check .` 隔离复跑，勿用 `uv run` 以免 prune 本地 .venv） |
| lint-imports | 3 kept, 0 broken | 3 kept（C2 不含 filter，Step 9 复跑留痕） |
| `uv lock --check` | exit 0 | exit 0（零新增依赖） |
| 覆盖率门禁 | 90.34% | `--cov-fail-under=85` exit 0 |
| CI | 5 job | **6 job**（+quality） |

---

## 8. ADR-0010 三问与承接

| 问 | 回答 |
|---|---|
| **① 放哪层？** | Layer-1（适配器代码 + CI 配置）；文档修订属 Layer-0。适配器不被任何模块自动 import。 |
| **② 激活条件？** | 适配器：调用方显式 `build_v3_loader(...)` 才激活；CLI/默认引擎不接线（O-A16-1）。CI：`push/PR` 触发 `quality` job。 |
| **③ 未激活副作用 = 0？** | 默认 V3 路径 provenance 为 `caller/caller/unsupported`，数值与 limitations 仅多 1 键（版本化）；V2/CLI 零 import；无新增依赖、无启动/扫描副作用。 |

**U/O 承接**：

| ID | 处置 |
|---|---|
| U-A16-1 | **D-A16-2 定案**：默认 hfq，raw 显式可选 |
| U-A16-2 | **D-A16-5 定案**：行业排除掩码；行业上限 unsupported |
| U-A17-1 | **D-A17-2 定案**：阈值 85（首跑后回读） |
| U-A17-2 | **D-A17-4 定案**：test/arch 切 `uv sync --frozen` |
| O-A16-1 | V3 非生产默认引擎，CLI 不接线 |
| O-A16-2 | 行业上限仍 unsupported（provenance 披露） |
| O-A16-3 | pickle 向后兼容（`.get` 默认） |
| O-A16-4 | 因子预处理（FactorPipeline）不纳入适配器，调用方显式传入 |
| O-A17-1 | coverage 仅 3.11 单版本 |
| O-A17-2 | install-check 保留 pip 装 wheel（安装态验证） |
| O-A17-3 | 阈值首跑后回读实测，逐步上调 |
| O-A17-4 | 不上传 coverage artifact（可选后续） |

---

## 9. Step 4 设计复审（2026-12-09，独立 agent 只读）

- [x] **S4-1** 判定 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 4 P3）→ 全落回 → 放行 Step 5。六主线读数：
  - **A D→RESEARCH 追溯 12/12 基于已验证结论**：hfq 收益默认（data.py L486-490）/ get_adj_price raw·hfq·qfq（L501-548）/ C2 forbidden 不含 filter（pyproject L117-121）/ pickle 固定 5 键（data_v3 L251-257）/ dev extra 含 black·pytest-cov（uv.lock L814/L830）/ `V3_LIMITATION_SCHEMA_VERSION="1.4"`（engine_v3_vector L111）/ limitations 16 键（L837-869）/ UPGRADE_PLAN L41 / tests.yml 关键词 0——全部实证一致。✅
  - **B 归因扭曲：未发现**（预估均标依据：quality 7-9 分钟标注「本地 435.59s」外推；85 = 90.34 − 5.34pp 算术正确；被拒方案均给事实理由）。✅
  - **C 反方证伪**：a) limitations 消费者穷举——仅 5 个 A-01 文件 + **1 处漏网**（test_a01c L371 `len==16` 跨模块循环，P3-1 补入 C6）；test_p2_v3_alignment 仅 docstring 检查（C3 docstring 同步已覆盖）；web 读的是 core/trace 的 schema_version（独立）；external_benchmark/golden 独立。b) tests.yml 现状与 §3.3 吻合可承载（pip cache L26-32 / test pip L34-37 / arch pip L71-74）；`uv sync --frozen --dry-run` 复跑 exit 0；**暴露 black 版本偏差**（锁 26.5.1 vs 本地 26.10.1，P2-1）。✅（P2-1 实证消解见下）
  - **D 签名可实现性 ✅**：from_universe_config / UniverseFilter(dm,cfg) / buyable·sellable property 全在；**build_masks 缺失数据实证**——suspend/st 缺失→DataManager 0 填充（data.py L362-372/L386-394）→掩码全 True；industry/mktcap 缺失→None→全 True+warning；涨跌停缺数据 try/except 跳过（universe_filter_clean L208-218）；na_factor_names 属性缺失→静默跳过（L308-317）——**T-A16-06「缺失→安全默认」可实现，build_masks 不抛错**。
  - **E 数值预估 ✓**：collect 1892（复审员实测复现）→1910；1891+1→1909+1；black 363→365；mypy 169→170；90.34% > 85 且新代码有 T-A16 12 例覆盖 → T-A17-06 exit 0 成立。
  - **F INV→T 映射**：10 条 INV 全有守护；INV-A16-3「形状==close」半句靠 T-A16-03 + `_validate_frames` 间接守护（可接受）。
- **发现与落回**：**P2-1** black 锁版本（26.5.1）与本地（26.10.1）可能风格漂移 → **单点核验消解**：`uv tool run --from black==26.5.1 black --check .`（隔离，不动 .venv）实跑 **363 unchanged / exit 0** 与本地同值；Step 9 留痕沿用该隔离命令（§7 已注）。**P3-1** C6 漏 test_a01c L371 `len==16` → 补第 11 行（已修，共 11 行）。**P3-2** D-A17-4 代价「setup-uv 增至 3 个」表述 → 改「新增 3 个（共 5）」（已修）。**P3-3** T-A17-04「coverage 仅出现 1 次」计数口径 → 改「`--cov-fail-under` 恰 1 次，按 job 块判定」（已修）。**P3-4** C6 文件名易误读 → 写全 5 个真实文件名（已修）。
