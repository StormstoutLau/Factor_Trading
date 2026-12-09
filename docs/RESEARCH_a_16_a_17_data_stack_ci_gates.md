# RESEARCH — A-16 + A-17：数据栈收敛 / CI 门禁补齐（Step 1）

> **批次**：A-16 + A-17（P3×2 合批；终审整改顺序的「P3 数据与门禁组」）
> **日期**：2026-12-09
> **状态**：**Step 1-2 完成**（E3 23 条 + E2 探针 **19/19 OK / exit 0** + T1×4 + 覆盖率基线 **90.34%**；Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/4 P3 全落回——文献验证 4/4、锚点 15/15、探针重放与覆盖率复算逐值一致，见 §10）；**Step 10 批次关闭**（feat `b62eac9` 推送，CI run `48300359670` 六 job 全绿；下游链全收口，验收定稿 86/86）。
> **上游**：[REVIEW §4 A-16/A-17](REVIEW_framework_audit_2026-12-04.md#L114-L115)（初版）、[复核 A-16/A-17](REVIEW_framework_audit_recheck_2026-12-04.md#L183-L197)（事实修正：两套栈 / 缺 black+覆盖率）、[终审 §6](REVIEW_framework_audit_2026-12-04.md#L222-L223)、PROGRESS §1.4.1 L274-L275（立项前 pending；依赖 A-04/A-03 均已 done）。
> **下游**：[DESIGN](DESIGN_a_16_a_17_data_stack_ci_gates.md)（Step 3-4 完成：D-A16-1..6 / D-A17-1..6 + Step 4 复审 PASS-WITH-COMMENTS 全落回）→ [IMPL](IMPL_a_16_a_17_data_stack_ci_gates.md)（Step 5-6 完成 + Step 6 复审 PASS 全落回）→ [CHECKLIST](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)（Step 7-10 完成，批次关闭：99 条，验收定稿 86/86）。
> **基线**：`7f41c81`（A-14+A-18+A-19 关闭提交，工作树干净）；collect **1892**；全量 **1891 passed + 1 skipped**（CI run `48238543556` 五 job 全绿）；mypy **169 files 0**；black **363**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0。
> **档案位**：T1（数据栈语义 + CI 门禁面；零交易/账目语义变更）。

---

## 0. 结论（先行）

1. **A-16 已 E3 + E2 确认**：V3 `DataLoaderV3` 入口只有 8 个矩阵参数（close/open/high/low/volume/factor_dict/buyable/sellable），**无复权/停牌/ST/行业/股票池输入**；V3 kernel 也无 industry/adj 参数。拆股夹具（10→5，2:1）在 V3 被计为 **-50%** 亏损，而 V2 `DataManager.get_adj_price("close","hfq")` 后为 **0 收益**（探针 P-A16-2/3）。
2. **A-16 事实修正（相对初版）**：V3 `limitations.unsupported_features` **已声明**「universe_filter（停牌/涨跌停/ST 过滤）」不支持——停牌/ST 不是完全静默；但**未声明复权与行业**，且 `docs/BACKTEST_ENGINE_UPGRADE_PLAN.md` L41 将「复权处理」标为 ✅，与实现不符（文档失真）。
3. **A-16 影响面受控**：CLI/生产默认引擎走 V2（`create_default_engine`），V3 仅被 tests / `tools/benchmark.py` / `scripts/external_benchmark/export_case.py` 使用；本批是「收敛 + 语义补齐」，不改默认回测路径。
4. **A-17 已 E3 + E2 确认**：唯一 workflow `tests.yml` 内 **black / coverage / --cov / uv sync 命中均为 0**；`dev` extra 已含 `black~=26.0` 与 `pytest-cov>=4.1.0`（装了没用）；test/arch 用 `pip install ".[dev,services]"`、lock-check 用 `uv lock --check`，**双安装路径**。
5. **推荐方向**：A-16 **M-A 新增 V3 数据适配器**（复用 DataManager/UniverseFilter 语义，V3 引擎零改动）；A-17 **M-A 独立 quality job**（black + coverage 单版本）+ test/arch 切 `uv sync --frozen`。测试预估 **18 例**（A-16 12 / A-17 6），collect **1892 → 1910±2**。
6. **覆盖率基线（E2 实测）**：全量 `--cov=core,live,services,strategies` → **TOTAL 90.34%**（12,283/13,596；core **89.55%** / live **92.52%** / services **92.74%** / strategies **93.54%**），全量 **1891 passed + 1 skipped**（435.59s，exit 0）。A-17 阈值建议取 **85-88%**（留 2-5pp 余量，DESIGN 定值）。

---

## 1. 范围与方法

- **范围**：A-16 数据栈收敛（V3 语义补齐）；A-17 CI 门禁补齐（black / 覆盖率 / 安装路径统一）。
- **非目标**：V3 增加优化器/行业上限；golden 重录；CI 缓存体系重构；V3 性能优化；修改 V2 默认执行/收益口径。
- **方法**：E3 静态读码（HEAD `7f41c81`）+ E2 仓外探针（`%TEMP%\a16_a17_probe`，只读）+ T1 官方文档（black / pytest-cov / uv / Qlib）。
- **检索降级链**：本批无检索失败；外部取证全部走官方文档（T1），未使用 T3 作为唯一依据。

---

## 2. E3 事实（HEAD `7f41c81`）

### 2.1 A-16 数据栈

| ID | 事实 | 证据锚点 |
|---|---|---|
| **C-A16-01** | V3 入口 `DataLoaderV3.from_pandas_dataframes` 恰有 8 个参数：`close/open/high/low/volume/factor_dict/buyable/sellable`；无 `adj_factor/suspend/st/industry/mktcap/universe` | [data_v3.py L98-108](../core/data_v3.py#L98-L108)；探针 P-A16-1 |
| **C-A16-02** | V3 存储仅 `price_data/factor_data/mask_data` 三组数组；`save/load` pickle 固定 5 键（price/factor/mask/dates/stocks） | [data_v3.py L79-83](../core/data_v3.py#L79-L83)、[L245-287](../core/data_v3.py#L245-L287) |
| **C-A16-03** | V3 引擎仅消费 close（估值）、open（可选成交价）、factor、buyable/sellable；`_rebalance_kernel` 签名无 industry/adj/suspend/st | [engine_v3_vector.py L196-215](../core/engine_v3_vector.py#L196-L215)、[L698-721](../core/engine_v3_vector.py#L698-L721)；探针 P-A16-5 |
| **C-A16-04** | V3 `unsupported_features` 已含 `universe_filter (停牌/涨跌停/ST 过滤)`；**无**复权/行业条目 | [engine_v3_vector.py L488-494](../core/engine_v3_vector.py#L488-L494)、[L837-869](../core/engine_v3_vector.py#L837-L869)；探针 P-A16-4a/4b/4c |
| **C-A16-05** | V2 默认路径：CLI → `create_default_engine` → `ComponentFactory` → `DataManager` + `UniverseFilter` + `FactorPipeline` + optimizer | [cli.py L57](../cli.py#L57)、[L103-112](../cli.py#L103-L112)；[factory.py L117-137](../core/factory.py#L117-L137)、[L275-290](../core/factory.py#L275-L290) |
| **C-A16-06** | V2 数据端口：`DataManager._provider = provider or _build_provider(config)`；`PklDataProvider` 覆盖 price/aux/universe/factor 四类 | [data.py L47](../core/data.py#L47)、[L82-101](../core/data.py#L82-L101)；[data_provider.py L18-86](../core/data_provider.py#L18-L86) |
| **C-A16-07** | V2 复权语义双口径：收益默认 `hfq`（`price_modes.returns`），执行/估值默认 `raw`（P-012 D2），`legacy_adjustment=True` 恢复旧复权口径；`get_adj_price` 支持 raw/hfq/qfq | [data.py L480-499](../core/data.py#L480-L499)、[L501-548](../core/data.py#L501-L548)；[engine_v2.py L832-836](../core/engine_v2.py#L832-L836) |
| **C-A16-08** | V2 掩码聚合：`UniverseFilter.build_masks()` 组合 suspend/limit_up/ST/listing/na/prefix/mktcap/industry，输出 `buyable/sellable/tradable` | [universe_filter_clean.py L139-169](../filter/universe_filter_clean.py#L139-L169)、[L409-496](../filter/universe_filter_clean.py#L409-L496) |
| **C-A16-09** | V2 行业上限为 optimizer 层 `industry_max_weight` 投影；行业数据不可用→warning 并跳过 | [engine_v2.py L1917-1925](../core/engine_v2.py#L1917-L1925)、[L2038-2048](../core/engine_v2.py#L2038-L2048) |
| **C-A16-10** | V2 辅助数据缺省：suspend/st 默认 0，industry/mktcap 保持 None 并 warning（P-010 安全默认） | [data.py L339-407](../core/data.py#L339-L407) |
| **C-A16-11** | V3 调用面仅 tests / `tools/benchmark.py` / `scripts/external_benchmark/export_case.py`；CLI 与生产装配不引用 V3 | grep `DataLoaderV3`（2026-12-09）；[cli.py L57](../cli.py#L57) |
| **C-A16-12** | 文档失真：`BACKTEST_ENGINE_UPGRADE_PLAN.md` L41「复权处理 ✅」与 C-A16-01/03 不符 | [BACKTEST_ENGINE_UPGRADE_PLAN.md L41](BACKTEST_ENGINE_UPGRADE_PLAN.md#L41) |
| **C-A16-13** | V3 无行业约束实现：`engine_v3_vector.py`/`data_v3.py` 全文 `industry` 命中 0（仅 limitations 文本无） | grep（2026-12-09）= 0 |

### 2.2 A-17 CI 门禁

| ID | 事实 | 证据锚点 |
|---|---|---|
| **C-A17-01** | 唯一 workflow `tests.yml`；job = test（矩阵 3.11/3.12）/ lock-check / arch-check / install-check | [tests.yml L9-16](../.github/workflows/tests.yml#L9-L16)、[L48-59](../.github/workflows/tests.yml#L48-L59)、[L61-77](../.github/workflows/tests.yml#L61-L77)、[L79-119](../.github/workflows/tests.yml#L79-L119) |
| **C-A17-02** | test/arch job 用 `pip install ".[dev,services]"`；install-check 用 `uv build` 后 `pip install wheel/*.whl` | [L34-37](../.github/workflows/tests.yml#L34-L37)、[L71-74](../.github/workflows/tests.yml#L71-L74)、[L112-117](../.github/workflows/tests.yml#L112-L117) |
| **C-A17-03** | `black` / `coverage` / `--cov` / `uv sync` 在 workflow 命中均为 **0** | 探针 P-A17-CI（4 条） |
| **C-A17-04** | `dev` extra 已含 `black~=26.0`、`pytest-cov>=4.1.0`（CI 已安装未使用）；本地实测 black **26.10.1** / pytest-cov **7.1.0** | [pyproject.toml L54-67](../pyproject.toml#L54-L67)；探针 P-A17 dev 依赖 |
| **C-A17-05** | 无 `[tool.coverage]` 配置（tool 段仅 black/importlinter/isort/mypy/pytest/setuptools） | [pyproject.toml L104-147](../pyproject.toml#L104-L147)；探针 |
| **C-A17-06** | black 配置 `line-length=100`、`target-version=["py311","py312"]`；当前全仓 `black --check .` = **363 unchanged** | [pyproject.toml L104-106](../pyproject.toml#L104-L106)；Step 10 门禁复跑 |
| **C-A17-07** | 双安装路径：test/arch=pip，lock-check=`uv lock --check`（独立 job） | [L34-37](../.github/workflows/tests.yml#L34-L37)、[L58-59](../.github/workflows/tests.yml#L58-L59) |
| **C-A17-08** | golden/p059 已被全量 pytest 覆盖（collect 1892 含 golden 25 / p059 63），不属缺口 | 复核 L196；Step 10 读数 |
| **C-A17-09** | `uv sync` 支持 `--frozen/--extra/--dry-run`；`--frozen` 用锁文件但不校验是否过期，`--locked` 过期即报错 | 探针 P-A17；uv 官方文档（§4 S3） |
| **C-A17-10** | 当前 CI 耗时基线：test 3.11 **5m53s** / test 3.12 **6m13s** / install-check **1m1s** / lock-check **7s** / arch-check **50s** | CI run `48238543556`（2026-12-09） |

---

## 3. E2 探针

### 3.1 探针读数（`%TEMP%\a16_a17_probe\probe.py`，**19/19 OK / exit 0**）

| 判据 | 读数 |
|---|---|
| P-A16-1 V3 入口参数 | `['close','open','high','low','volume','factor_dict','buyable','sellable']` |
| P-A16-2 拆股收益（V3 raw） | `total_return = -0.5000` |
| P-A16-3 拆股收益（V2 hfq） | `[10,10,10,10]`（收益 0） |
| P-A16-4a limitations 停牌/ST 声明 | `universe_filter (停牌/涨跌停/ST 过滤)` 在列 |
| P-A16-4b 复权声明 | `adj` 命中 **0** |
| P-A16-4c 行业声明 | `industry` 命中 **0** |
| P-A16-5 kernel 参数 | 18 参数，无 `industry/adj_factor/suspend/st` |
| P-A16-6 V3 mask_data | 仅 `buyable/sellable`（未传时为空） |
| P-A17-CI 关键词 | `black=0 / coverage=0 / --cov=0 / uv sync=0` |
| P-A17 安装路径 | test 用 pip；lock-check 用 `uv lock --check` |
| P-A17 workflow 数 | 仅 `tests.yml` |
| P-A17 dev 依赖 | `black~=26.0` + `pytest-cov>=4.1.0` 在列 |
| P-A17 coverage 配置 | 无 `[tool.coverage]` |
| P-A17 工具可用 | black **26.10.1** / pytest-cov **7.1.0** |
| P-A17 uv 能力 | `--frozen/--extra/--dry-run` 均支持 |

> **首轮判据修正（如实登记）**：初版 P-A16-2 未设 `rebalance_freq=1`（默认 20），4 日夹具从未调仓 → `total_return=0` 假绿；P-A16-4 用「子串不含 ST」判据，被 `unsupported_features` 中合法声明误伤。修正后 19/19。原始 FAIL 记录保留于 §3.3 历史输出，不掩盖。

### 3.2 覆盖率基线（A-17 阈值依据）

**E2 实测（2026-12-09，`.venv` Python 3.12.11，pytest-cov 7.1.0）**：

| 包 | 覆盖行 / 语句 | 覆盖率 |
|---|---|---|
| `core` | 9,098 / 10,160 | **89.55%** |
| `live` | 1,584 / 1,712 | **92.52%** |
| `services` | 1,355 / 1,461 | **92.74%** |
| `strategies` | 246 / 263 | **93.54%** |
| **TOTAL** | **12,283 / 13,596** | **90.34%** |

- 命令：`pytest tests/ -q --cov=core --cov=live --cov=services --cov=strategies --cov-report=json:<TEMP>/coverage.json --cov-report=term`
- 全量读数：**1891 passed + 1 skipped**（435.59s，exit 0）；覆盖率 JSON 落 `%TEMP%\a16_a17_probe\coverage.json`（仓外）。
- 附注：CI quality job 计划在 3.11 单版本运行，3.11/3.12 语句集可能有个位差异 → 阈值留 2-5pp 余量，建议 **85-88%**（DESIGN 定值）。

### 3.3 复现命令

```
$env:MPLBACKEND="Agg"
& ".venv\Scripts\python.exe" `
  "$env:TEMP\a16_a17_probe\probe.py"
# 期望：19/19 OK，exit 0
```

---

## 4. 外部取证（T1/T2）

| ID | 层 | 来源 | 版本 / 日期 | 关键结论 | 可解析 ID |
|---|---|---|---|---|---|
| **S1** | T1 | Black 官方文档 · The basics（`--check`/`--diff`） | black 26.10.1；抓取 2026-12-09 | `--check` 不写回；未变更 exit 0、**需重排 exit 1**、内部错误 exit 123 | https://black.readthedocs.io/en/stable/usage_and_configuration/the_basics.html |
| **S2** | T1 | pytest-cov 官方文档 · Configuration | pytest-cov 7.1.0；抓取 2026-12-09 | `--cov` / `--cov-report json` / **`--cov-fail-under MIN`（低于阈值失败）** | https://pytest-cov.readthedocs.io/en/latest/config.html |
| **S3** | T1 | uv 官方文档 · Projects / Sync | uv 0.11.14（CI 钉版）；抓取 2026-12-09 | `--frozen` 用锁文件但不校验过期；`--locked` 过期报错；`uv lock --check` 校验锁 | https://docs.astral.sh/uv/concepts/projects/sync/ |
| **S4** | T1 | Qlib 官方文档 · Data Layer | Qlib latest docs；抓取 2026-12-09 | 数据层约定 adjusted OHLCV + `factor`；停牌期 OHLCV 置 NaN；提供 `Filter` 组件按规则筛标的 | https://qlib.readthedocs.io/en/latest/component/data.html |
| **S5** | T1（仓内） | 本仓源码与文档：`core/data_v3.py`、`core/data.py`、`core/engine_v2.py`、`core/engine_v3_vector.py`、`filter/universe_filter_clean.py`、`.github/workflows/tests.yml`、`pyproject.toml` | HEAD `7f41c81`；2026-12-09 | 见 §2 全部 C-* | 文件路径 + 行号（§2） |
| **S6** | T1（仓内复盘） | `REVIEW_framework_audit_recheck_2026-12-04.md` A-16/A-17 | 2026-12-04 | 「两套栈」修正；「golden/p059 已由全量 pytest 覆盖，缺 black/覆盖率」 | [L183-L197](REVIEW_framework_audit_recheck_2026-12-04.md#L183-L197) |

**结论-来源映射（每条 ≥2 独立来源且 ≥1 T1）**：

| 结论 | 来源 1（T1） | 来源 2 | 备注 |
|---|---|---|---|
| V3 无复权/停牌/ST/行业入口 | S5 `data_v3.py` L98-108 | E2 P-A16-1 + S6 L185-189 | 两独立取证路径（静态 + 运行时） |
| 拆股在 V3 被计为亏损 | E2 P-A16-2 | S5 `engine_v3_vector.py` L698-721 + S4（adjusted price 约定） | E2 实测 + 代码 + 外部约定 |
| V2 具备复权/掩码/行业上限语义 | S5 `data.py` L480-548 + `universe_filter_clean.py` L139-169 + `engine_v2.py` L1917-1925 | S6 L187-189 | 静态双文件 |
| CI 缺 black/覆盖率/uv sync | S5 `tests.yml` 全文 | E2 P-A17-CI（4 条命中 0） | 文本扫描 + 探针 |
| black `--check` 是正确 CI 门禁形态 | S1 | S5 `pyproject.toml` L104-106 + E2 363 unchanged | 官方语义 + 仓内配置 |
| coverage 阈值可机器执行 | S2（`--cov-fail-under`） | E2 `pytest-cov 7.1.0` 可用 | 官方语义 + 环境实测 |
| uv `--frozen`/`--locked` 语义 | S3 | E2 `uv sync --help` + S5 L58-59 | 官方语义 + CI 现状 |

---

## 5. 方案取舍（M-*，供 Step 3 裁决）

### 5.1 A-16

| 方案 | 内容 | 优点 | 缺点 / 拒绝理由 |
|---|---|---|---|
| **M-A（推荐）** | 新增 V3 数据适配器（`core/v3_data_adapter.py` 或 `DataLoaderV3.from_data_manager`）：价格取 `dm.get_adj_price(hfq/raw)`、掩码取 `UniverseFilter.build_masks()` 的 buyable/sellable、因子显式传入；V3 引擎零改动 | 单一语义源（DataManager/UniverseFilter）；不复制 A 股规则；直接满足「至少补齐复权/停牌/ST/行业（排除掩码）」；`from_pandas_dataframes` 完全兼容 | 新增适配层；`core → filter` 依赖（`core/factory.py` 已有先例）；行业上限仍不支持（V3 无优化器） |
| M-B | 扩展 `DataLoaderV3` 参数（adj_factor/suspend/st/industry）并在 V3 内实现语义 | V3 自包含 | 复制涨跌停/ST/停牌/行业规则 → 双真相；工作量大；与审计「收敛到 DataProvider」相反 |
| M-C | 仅文档 + limitations 声明，要求调用方传复权价/掩码 | 最小改动 | 不满足「至少补齐」；raw/hfq 无法运行时识别，仍可能静默失真 |
| M-D | 弃用/移除 V3 | 消除双栈 | 不现实：tests/tools/external_benchmark 依赖；性能价值仍在 |

### 5.2 A-17

| 方案 | 内容 | 优点 | 缺点 / 拒绝理由 |
|---|---|---|---|
| **M-A（推荐）** | 新增独立 `quality` job（py3.11）：`black --check .` + `pytest --cov=core --cov=live --cov=services --cov-report=xml/json --cov-fail-under=<基线>` + artifact；test/arch 改 `uv sync --frozen --extra dev --extra services` + `uv run`；lock-check/install-check 保留 | black/coverage 只跑一次；失败快、语义清晰；统一 uv 安装；install-check 仍验证 wheel 安装态 | 新增 1 个 job；覆盖率全量跑耗时（见 §3.2） |
| M-B | 在现有 test job 内追加 black/coverage 步骤 | job 数不变 | 矩阵 3.11/3.12 双跑 black/coverage（重复耗时）；覆盖率双版本差异噪声 |
| M-C | 只加 black（或只加覆盖率） | 最小 | 不满足审计「black + 覆盖率」双缺口 |
| M-D | pre-commit 替代 CI black | 本地快 | 非 CI 强制，可绕过；不构成门禁 |

---

## 6. 建议决策（D-*）与测试设计

### 6.1 D-A16

| ID | 建议 | 依据 |
|---|---|---|
| **D-A16-1** | 采用 M-A：新增 `DataLoaderV3.from_data_manager(dm, *, adjustment="hfq", masks=True, factor=...)`（或独立适配模块），价格/掩码/因子全部来自 V2 同一语义源 | C-A16-05..08；M-A |
| **D-A16-2** | `adjustment` 默认 `hfq`（与 V2 收益默认一致；V2 执行 raw 语义保留给 `adjustment="raw"`），非法值 fail-fast | C-A16-07；P-A16-2/3 |
| **D-A16-3** | 掩码默认取 `UniverseFilter` 的 buyable/sellable；辅助数据缺失按 V2 安全默认（suspend/st=0）并在结果 `masks_applied`/provenance 披露 | C-A16-08/10 |
| **D-A16-4** | limitations 增数据来源块（`adjustment` / `masks_source` / `industry_cap="unsupported"`）；保留 `universe_filter` 声明但注明「adapter 可提供掩码」；修正 BACKTEST_ENGINE_UPGRADE_PLAN L41 失真 | C-A16-04/09/12 |

### 6.2 D-A17

| ID | 建议 | 依据 |
|---|---|---|
| **D-A17-1** | 新增独立 `quality` job（3.11）：black `--check .` + coverage（`--cov-fail-under` = §3.2 基线向下取整，待 DESIGN 定值） | S1/S2；C-A17-03/06 |
| **D-A17-2** | test/arch job 安装统一为 `uv sync --frozen --extra dev --extra services` + `uv run`；lock-check 保留；install-check 保留 wheel+pip（验证安装态） | S3；C-A17-02/07 |
| **D-A17-3** | coverage 只在 3.11 跑一次，上传 XML/JSON artifact；不在 3.12 重复 | M-B 拒绝理由 |
| **D-A17-4** | 零新增依赖（black/pytest-cov 已在 dev extra） | C-A17-04 |

### 6.3 测试设计（预估 18 例）

| ID | 用例 | oracle |
|---|---|---|
| T-A16-01 | adapter hfq：拆股夹具 total_return≈0 | 闭式 |
| T-A16-02 | adapter raw：同夹具 total_return≈-50% | 闭式 |
| T-A16-03 | adapter 掩码：停牌股不进 buyable → 不被选中 | 契约 |
| T-A16-04 | adapter 掩码：ST / 涨停股不可买 | 契约 |
| T-A16-05 | adapter 行业排除：excluded industry 不进可买集合 | 契约 |
| T-A16-06 | 辅助数据缺失：suspend/st=0 安全默认 + provenance 披露 | 边界 |
| T-A16-07 | 维度对齐：index/columns 与 close 不一致 → fail-fast | 边界 |
| T-A16-08 | 因子透传：factor_dict 全等；缺省动量回退不变 | 契约 |
| T-A16-09 | `from_pandas_dataframes` 零行为变化（既有 A-01 子集回归） | 回归 |
| T-A16-10 | pickle save/load 兼容（无新增必填键） | 兼容 |
| T-A16-11 | limitations：adjustment/masks_source/industry_cap 字段存在且值正确 | 契约 |
| T-A16-12 | 非法 adjustment 值 → ValueError | 边界 |
| T-A17-01 | workflow 含 `black --check` | 文本断言 |
| T-A17-02 | workflow 含 `--cov` 与 `--cov-fail-under`，值与 pyproject 一致 | 文本断言 |
| T-A17-03 | test/arch 含 `uv sync --frozen` + extras；lock-check 仍在 | 文本断言 |
| T-A17-04 | coverage 仅单 job 出现（非矩阵双跑） | 文本断言 |
| T-A17-05 | `black --check .` 本地 exit 0（363 unchanged） | 门禁 |
| T-A17-06 | `pytest --cov ... --cov-fail-under=<基线>` exit 0 | 门禁 |

---

## 7. 门禁预估（Step 9/10 目标）

| 项 | 基线 `7f41c81` | 预估 |
|---|---|---|
| collect | 1892 | **1910±2**（+18） |
| 全量 | 1891 passed + 1 skipped | **1909±2 + 1 skipped** |
| mypy（CI 串） | 169 files 0 | **169-170**（新增适配模块则 170） |
| black | 363 | **364-365** |
| lint-imports | 3 kept, 0 broken | 3 kept（core→filter 不落入任何契约禁区：C2 `forbidden_modules` 仅 live/services/strategies、C1 layers 亦不含 filter，见 pyproject L112-136 与先例 factory.py L133；新增依赖仍复跑 lint-imports 留痕——Step 2 P3-1 收紧） |
| `uv lock --check` | exit 0 | exit 0（零新增依赖） |
| CI | 5 job | **6 job**（+quality） |
| coverage 基线 | **90.34%**（TOTAL） | 阈值 **85-88%**（DESIGN 定值，留 2-5pp 余量） |

---

## 8. 未决与承接登记

| ID | 类型 | 说明 |
|---|---|---|
| **U-A16-1** | 用户裁决 | V3 适配器价格默认 `hfq` 是否可接受（V2 执行 raw / 收益 hfq 双口径）；备选默认 raw |
| **U-A16-2** | 用户裁决 | 「行业语义」范围：仅 UniverseFilter 排除掩码（推荐），还是需 V3 支持行业上限（需优化器，超范围） |
| **U-A17-1** | 用户裁决 | 覆盖率阈值取值（按 §3.2 实测基线向下取整；是否允许首版低于 50%） |
| **U-A17-2** | 用户裁决 | test/arch 安装切 `uv sync --frozen` 是否接受 CI 耗时/缓存变化 |
| **O-A16-1** | 登记 | V3 非生产默认引擎；本批不改 CLI/默认回测 |
| **O-A16-2** | 登记 | 行业上限（optimizer 层）在 V3 仍不支持，声明为能力边界 |
| **O-A16-3** | 登记 | pickle schema 不新增必填键（旧文件可 load） |
| **O-A17-1** | 登记 | coverage 仅 3.11 单版本；3.12 不重复 |
| **O-A17-2** | 登记 | install-check 保留 pip 装 wheel（安装态验证，不属双路径缺陷） |

> **Step 3 扩容注记（Step 8 P3-1）**：DESIGN §8 将 O 登记扩至 **O-A16-1..4 / O-A17-1..4**——新增 O-A16-4（FactorPipeline 不纳入适配器，D-A16-4 代价列）/ O-A17-3（覆盖率阈值首跑后回读，D-A17-2 代价列）/ O-A17-4（不上传 coverage artifact，D-A17-3 代价列）；上表 5 条为 Step 1 原始登记，语义均由 DESIGN 版本承接。

---

## 10. Step 2 调研复审（2026-12-09，独立 agent 只读）

- [x] **S2-1** 判定 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **4 P3**）→ 全落回 → 可进 Step 3。六主线读数：
  - **A 文献验证（F4）4/4 实抓命中**：S1 black `--check` 三档 exit（未变更 0 / 需重排 1 / 内部错误 123）/ S2 pytest-cov `--cov-fail-under`（"Fail if the total coverage is less than MIN"）+ json 报告 / S3 uv `--locked` 过期 raise、`--frozen` 不校验、`uv lock --check` 等价 `--locked` 且钉版 0.11.14 与 tests.yml 一致 / S4 Qlib 价格 adjusted、`$close/$factor` 取原始价、停牌期 OHLCV/factor 置 NaN、NameDFilter/ExpressionDFilter——逐条 WebFetch 实抓，元数据错配 0，未验证 0。✅
  - **B 锚点抽查 15/15 hit 零漂移**：C-A16-01/02/04/05/07/08/11/12/13 + C-A17-01/02/04/05/06/07 逐一 Read/Grep 命中（data_v3 L98-108 恰 8 参数 / engine_v3_vector L492 universe_filter 声明 / UPGRADE_PLAN L41 ✅✅✅ / tests.yml 关键词 0 / pyproject dev 依赖与无 `[tool.coverage]`）。✅
  - **C 结论-来源映射**：7 条均 ≥2 独立来源且 ≥1 T1，无单来源结论；唯一弱项 = 映射行「E2 363 unchanged」复审未独立复跑 black（探针不覆盖），仍有 S1+S5 双支撑（P3-2）。✅
  - **D 探针重放 + 覆盖率复算逐值一致**：probe.py 重放 **19/19 OK / exit 0**（-0.5000 / [10,10,10,10] / adj hits=0 / black 26.10.1 / pytest_cov 7.1.0 全同值）；coverage.json 复算 core 9098/10160=**89.55%** / live **92.52%** / services **92.74%** / strategies **93.54%** / TOTAL **90.34%**（percent_covered=90.3427）与 §3.2 同值；CI run `48238543556` 实抓 Success 五 job（lock-check 7s / arch-check 50s / install-check 1m1s 精确命中 C-A17-10）。✅
  - **E 批判性审查 4/4 无反例**：①拆股 -50% 稳健（精确 -50.00% 排除成本混淆、rebalance_freq=1 首轮假绿修正已披露、V2-hfq 为生产收益默认口径 data.py L483-490 对比公平）②V3 生产引用零反例（全仓 .py 引用仅 core 定义 + tests + tools/benchmark + external_benchmark/export_case，cli/live/services/strategies/batch_backtest/web 零引用）③M-A 无实质遗漏（pickle 固定 5 键不动 L251-257、C2 forbidden 不含 filter、core→filter 先例 factory.py L133 在 0 broken 内）④阈值 85-88% 合理（版本语句差异 <0.1pp）。✅
  - **F 机械判据**：§0 与 §2/§3/§7 同值；C-*/U-*/O-*/D-*/T-* 编号连续；§5 M-* ↔ §6 D-* 对应；§3.1 表 15 行恰为探针 19 项。✅
- **发现与落回**：**P3-1** §7 lint-imports 行「需复核 C2/C3」措辞过宽（C2 `forbidden_modules` 仅 live/services/strategies，C3 与 core 无关）→ 已收紧为契约原文口径；**P3-2** 映射行 black 未独立复现 → 无需改文档，Step 9/10 门禁复跑留痕；**P3-3** CI run `48238543556` 触发 commit 为 `915d605`（`7f41c81` 的父提交，其后仅文档变更），读数对基线有效 → **承接 Step 3** 基线节加注；**P3-4** 覆盖率测于 3.12.11 而 quality job 计划 3.11 单版本 → **承接 Step 3** 阈值取下限侧（85-86%）优先并首跑后回读实测。
