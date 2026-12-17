# PROGRESS 待办登记与进度分析

> **规范依据**: `F:\Spec_Workflow\SPEC_PROCESS.md` v1.7.1（10 步 Spec 流程 + RULE-1~6 + E1-E5 取证分级 + T1/T3 批次档位）
> **登记日期**: 2026-11-04（**2026-11-10 终态盘点更新**：P-011/P-012 收口后重排待办优先级，见 §1.4 / §3.14⑥）
> **状态词表**: `pending / in-progress / blocked / done`（DC2.1；执行态与决策态同一位点单来源）
> **证据分级**: E1 可重放命令 / E2 运行时脚本 / E3 静态读码（须绑定 commit hash）/ E4 盲区扫描 / E5 推测（禁止用于结论）
> **编号口径**: 本仓 P 编号为独立命名空间，不与 `Spec_Workflow` 的 P 编号复用

---

## 1. 当前进度快照（2026-11-10 终态盘点）

### 1.1 仓库状态

| 项 | 值 | 证据 |
|----|----|------|
| HEAD | `2739b92`（A-03+A-04） | `git rev-parse HEAD`（E1，2026-12-07 更新） |
| 分支同步 | `master` 与 `origin/master` 同一提交 `2739b92`；CI run `47818024883` 五 job success（含新增 `install-check`） | `git rev-parse HEAD origin/master`（E1） |
| 工作区 | 干净（A-03+A-04 已提交 `2739b92` 并推送；CI run `47818024883` 五 job 全绿） | `git status --short`（E1，2026-12-07） |

### 1.2 测试状态

> **2026-12-06 终态基线（A-01c 实测 + CI 收口）**: 全量 **1797 passed + 1 skipped**（221.44s）/ collect **1798** / black **353 unchanged** / mypy **167 files 0 errors** / lint-imports 3 kept / `uv lock --check` exit 0 / **171 个测试文件** / `-k golden` **25**（`tests/golden/` 零 diff）/ `-k a01a` 11 / `-k a01b` 78 / `-k a01b2` 37 / `-k a01c` 22 / `NUMBA_DISABLE_JIT` **80 passed** / `verify_p015` **28 断言 + 1 豁免** 全 PASS / CI run `47621654504` 四 job 全绿。
>
> **2026-12-06 A-02 Step 9 实测（代码未提交）**: 全量 **1811 passed + 1 skipped**（216.08s）/ collect **1812** / 新文件 `test_a02_thread_resilience` **14** / `-k a02` **18**（14 新增 + 4 既有同名匹配）/ `-k p060b` **38** / HM **8** / `-k golden` **25**（零 diff）/ mypy **168 files 0** / black **355 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **80 passed** / `verify_p015` **28 断言 + 1 豁免** 全 PASS。
>
> **2026-12-07 A-05 Step 9 实测（代码未提交）**: 全量 **1819 passed + 1 skipped**（终态复跑 162.57s）/ collect **1820** / 新文件 `test_a05_service_config_wiring` **8** / `-k a05` **11**（8 新增 + 3 既有同名匹配）/ `-k p060b` **38** / HM **8** / service 子集 **25** / `-k golden` **25**（零 diff）/ mypy **168 files 0** / black **356 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **80 passed** / `verify_p015` **28 断言 + 1 豁免** 全 PASS（B4 `G2.qty max|Δ|=5.821e-11`、`I5 offset=-10000.000000` 与 APPENDIX §2 一致）。
>
> **2026-12-07 A-03+A-04 Step 9 实测（代码未提交）**: 全量 **1819 passed + 1 skipped**（355.42s）/ collect **1820**（Δ=0，无新增用例）/ wheel 顶层 **12 项 / 145 文件** / 安装态 import **12 项** + `factor-trading --help` exit 0 / editable 探针全成功 / `uv lock --check` exit 0（**139 → 124** packages，diff **317 删除 / 0 新增**，恰为 15 项独占闭包）/ `-k a05` **11** / `-k p060b` **38** / HM **8** / `-k golden` **25**（零 diff）/ mypy **168 files 0** / black **356 unchanged** / lint-imports **3 kept** / `NUMBA_DISABLE_JIT` **80 passed** / `verify_p015` **28 断言 + 1 豁免** 全 PASS。红态：wheel 顶层仅 `Factor_Trading_v3_0`、console exit 1（`No module named 'cli'`）。
>
> 演进：P-014 收口 635 passed / 71 文件 → A-01a → A-01b1（`-k a01a` 11、`-k a01b` 13）→ A-01b2（collect 1742 → 收尾轻批 1748）→ A-01b3（collect 1776）→ A-01c（collect 1798）→ A-02（collect 1812）→ A-05（collect 1820，未提交）→ A-03+A-04（collect 1820 不变；依赖 139 → 124，未提交）。U-001/U-005 已关闭。

| 场景 | 结果 | 证据 |
|------|------|------|
| 全量（`MPLBACKEND=Agg`） | `1819 passed, 1 skipped`（A-05 Step 9 终态复跑）；1 skip 为 numba 未安装时的模块级 `importorskip`（CI 侧同形） | E1，2026-12-07 |
| golden | `-k golden` 25 passed（`tests/golden/` 零 diff） | E1 |
| `NUMBA_DISABLE_JIT=1` | reference-diff + a01a + a01b + a01b3 + a01c = 80 passed | E1 |
| 远端 CI | run `47818024883`（A-03+A-04）：`test (3.12)` 5m27s / `test (3.11)` 4m22s / **`install-check` 49s（新增）** / `lock-check` 7s / `arch-check` 49s，五 job 全绿（总 5m31s） | E1，2026-12-07 |

> **历史快照（P-014，2026-11-10）**：635 passed / black 172 / mypy 0（36 files）/ 71 测试文件 / golden 7 条 / CI run `42791704254` 三版本各 628 passed + 1 skipped。默认 matplotlib 后端（未设 `MPLBACKEND`）的 Tk 初始化问题见 U-001 历史记录与 [RESEARCH_env_normalization.md](RESEARCH_env_normalization.md) §1.1。

### 1.3 已完成事项（近期提交）

| 项目 | 提交 | 状态 |
|------|------|------|
| CRITICAL 再平衡修复（双引擎目标持仓、调出清仓、SELL 优先、`unclosed_positions`） | `c0d34e2` | done |
| TD-5 移除旧版过滤器 `filter/universe.py` | `699063f` | done |
| TD-3 Stage 2：CLI 切换至 V2 默认引擎（R-1 受控对比一致） | `3f87576` | done |
| P0：H-1/H-2/H-3 文档幻觉修正 | `f4c13c3` | done |
| TD-6 memory 停止跟踪；TD-7 conversation 归档 | `65d750f`、`f4c13c3` | done |
| demo_data `stock_adj.pkl` 与 README/CODE_WIKI 对齐 | `84e9d4c` | done |
| 2026-10-23 差异报告 | `5b64cce` | done |
| TD-1.2 轻量子包化；历史文档存档标注；LLM 风险文档扩充；Web 主题统一；DECISIONS/SPEC_STANDARD 入库 | `2848331`、`c14cab6`、`1321a8e`、`8607c82`、`1058cbb` | done |
| 进度台账 + Spec 搜索锚点/方案对比矩阵规则 | `400394e` | done |
| Spec_Runner 接入（adapter + 4 门禁 + 四文档） | `df652f9` | done |
| P-012 偏差防护与接口锁定（观测网/ST 规则表/复权三口径/掩码/退市动态池/接口治理，七批实施） | `a5ae5cc..a17ebce`（15 提交） | done（2026-11-10） |
| P-011 回测准确性验证（不变量/参考差分/口径统一/偏差声明/manifest/trace，六批实施 + 审计 + RULE-5 异构复审） | `cd6d619..6f583fc`（17 提交） | done（2026-11-10） |

### 1.4 未完成事项

| ID | 事项 | 依据（含档位） | 状态 | 优先级 |
|----|------|----------------|------|--------|
| P-001 | TD-3 Stage 3：移除 `core/engine.py` | `docs/RESEARCH_tech_debt_cleanup.md` TD-3；实测 10 个实际导入文件（6 examples + 4 tests），`core/__init__.py` 仅注释提及；**T1**（Layer-1：删除 `core/engine.py` 并迁移 `tests/`、`examples/`） | done（2026-11-09，Step 1-10 全通过；本地 `507 passed`、black 72 / mypy 119 新基线；`ccd0c98`；远端 CI run `42598775895` 三版本 `500 passed, 1 skipped`） | P2 |
| P-002 | TD-2：`core/config_v2.py` 冻结标注 | `docs/RESEARCH_tech_debt_cleanup.md` TD-2；当前文件无 `冻结/frozen/TD-2` 标注；**T3**（docstring-only，零运行时行为；路径不落在 scripts/tests/tools/workflows） | done（2026-11-09，T3 轻批：module docstring 落地 ⚠️ FROZEN/TD-2 冻结声明 + 冻结期间约束 + 再激活条件，口径对齐 ARCHITECTURE「⚠️ 冻结（零生产引用）」；`py_compile` exit 0，全量 507 passed，零代码行变更） | P2 |
| P-003 | TD-9：black 全量重排 | `docs/RESEARCH_tech_debt_cleanup.md` TD-9；实测 `75 files would be reformatted, 5 unchanged`（black 26.5.0；2026-11-04 复核，新增测试已格式化）；**T1**（改动覆盖 `core/` 与 `tests/`，虽 style-only 但属批量重写） | done（2026-11-09，Step 1-10 全通过；**126 文件重排**、`black~=26.0` 锁定、门禁扩展 `black --check .` 并首转绿、`.git-blame-ignore-revs` 落地；全量 `507 passed`、AST 125/125 等价、mypy 119 无劣化；提交 `4098629` + `17fc69d`；远端 CI run `42609336249` 三版本 `500 passed, 1 skipped`） | P3 |
| P-004 | TD-1：数据层统一（DataManager → DataLoaderV3 / Provider；消费方迁移 + 旧实现删除，边界见 P-012 U-9 B-A） | `docs/RESEARCH_tech_debt_cleanup.md` TD-1；两套实现仍并存；**硬前置已满足**——P-012 B6 已落地 `DataProvider` 端口 + `PklDataProvider` + 契约测试（零接线），Protocol 先定型约束解除；数据层自 P-010（安全默认值）/P-012（复权三口径、掩码时点、退市动态池）连续叠加变更，双轨维护面扩大；**T1**（数据层接口与生产消费方变更） | **done（2026-11-11，Step 1-10 全通过）**：B1 端口注入 `3ddc895` / B2 死 API 删除 `8b72145` / B3 协议对齐 `bb50009` + 回写 `4d1a47b`；终态 **`636 passed`**（B1 635 持平 / B2 634 / B3 636，F5 红绿三批入档）/ black 110 / mypy 36 files 0 / 死 API grep 0 命中 / V8 外部对拍 28 断言 + 1 豁免 exit 0 / golden G1-G7 数值不变；复审两轮 pass（调研 0 P2 / 设计 1 P2 cfg-falsy 守卫已修）；Step 8 一致性 2 P3 + Step 9 P3 计数更正 + ADD E4 2 观察均登记；CI run `43001831287` / `43005785446` / `43006124986` 三 job success；四文档 [RESEARCH](RESEARCH_p004_data_layer_unification.md) / [DESIGN](DESIGN_p004_data_layer_unification.md) / [IMPL](IMPL_p004_data_layer_unification.md) / [CHECKLIST](CHECKLIST_p004_data_layer_unification.md) | **P2** |
| P-005 | TD-4：Factor_DB 存储迁移 / 文档对齐（DuckDB 为规划方向） | `docs/RESEARCH_tech_debt_cleanup.md` TD-4；2026-11-10 复核代码仍零 `import duckdb`（仅 docs 提及）；**宜排 P-004 之后**——接口未统一前迁移会波及两套实现；无外部触发 | **done（2026-11-11，Step 1-10 全通过）**：B1 文档对齐 `938f413`（README 架构图 3 token + Factor_DB 章节整节重写 + Requirements；web Overview；ARCHITECTURE 依赖表删行补注）/ B2 依赖与 CLI `fb94280`（`pyproject` 去 `duckdb>=0.10.0`、`cli info` 去 duckdb）/ B3 `uv.lock` −44（Step 10 P2 补丁）；四表面 `Grep -i duckdb` **6 → 0**、`info` 无 duckdb、deps **26 → 25**；终态 **`636 passed`** / black 111 / mypy 36 files 0；Step 8 1 P3 + Step 9 3 P3 + Step 10 P2×1/P3×1/E4 3 观察均登记；CI run `43012172205` 三 job success；不迁移决策登记 U-P005-1（新增 U-P005-5 锁漂移）；四文档 [RESEARCH](RESEARCH_p005_factor_db_alignment.md) / [DESIGN](DESIGN_p005_factor_db_alignment.md) / [IMPL](IMPL_p005_factor_db_alignment.md) / [CHECKLIST](CHECKLIST_p005_factor_db_alignment.md) | P3 |
| **P-020** | **文档一致性收尾（P-005 复审残留 + 计数漂移）** | P-005 RULE-5 §9.5 **F-R5-P005-2**（`ARCHITECTURE.md` L66-68 `Price数据/Macro/News/Alternative` 与 `database.py` 能力不符）+ E4 观察 1/2（README 4 处 `507`、ARCHITECTURE L3 `489` vs 实测 636；README L196 裸 ID）；**T3**（Layer-0 纯文档订正，零代码 / 零门禁） | **done（2026-11-11，T3 轻批）**：ARCHITECTURE 三 token → `Metadata/Lineage/Stats`（列宽 14 不变）+ L3/L269 测试数 → 636；README badge / L98 / L263 / L412 → 636（71 files）+ L196 补 U-P005-1 链接 + L441 移除不存在的 `CONTRIBUTING.md` 链接；PROGRESS 补登 U-P005-1/2/4/5；`636 passed` / black 111 / mypy 0 / 链接 0 broken；CI run `43019737462` 三 job success；执行记录 §3.24 | P3 |
| **P-021** | **依赖与锁维护（U-P005-4 / U-P005-5）** | P-005 RULE-5 E4 观察 2（`uv lock --check` 失败——锁根包 `provides-extras` 缺 `web`）+ U-P005-5；U-P005-4（`pyarrow`/`fastparquet` 是否显式声明）；**T1**（`uv.lock` 真值面，判档规则 2 保守升级） | **done（2026-11-12，Step 1-10 全通过）**：B1 `2245962`（plain `uv lock` `+1207/−2`：extras `["dev","web"]`、新增 19 包、既有 pin changed 0 / duckdb 0、修正旧锁 black specifier `>=23.0.0→~=26.0`）/ B2 `6c4adb5`（`ARCHITECTURE` §9.2 三行真值 + 三条锁纪律）/ B3 docs；`uv lock --check` **1 → 0**、`uv export --frozen` exit 0（325 行）；**636 passed** / black 111 / mypy 36 files 0；`pyproject.toml` 零改动；U-P005-4 结案（不显式声明，文档写明前提 + CSV 回退）/ U-P005-5 结案（实测 `+1207/−2`，原估 −46 偏差已注）；**RULE-5 异构复审 pass**（GLM-5.3-Flash ≠ 作者，E1-E4 重放全复现；0 P1/P2，4 P3 回写 + 2 观察）；CI run `43167039277` + 回填 `43167328785` 三 job success；四文档 [RESEARCH](RESEARCH_p021_dependency_lock_maintenance.md) / [DESIGN](DESIGN_p021_dependency_lock_maintenance.md) / [IMPL](IMPL_p021_dependency_lock_maintenance.md) / [CHECKLIST](CHECKLIST_p021_dependency_lock_maintenance.md) | P3 |
| **P-022** | **Factor_DB 四项实现缺陷（U-P005-2）** | P-005 P7 静态读码四项；本批 Step 1 探针全部复现，且**缺陷③升级为确定性崩溃（P1）**：重开数据库后 `add_factor`/`update_stats`/双因子 `delete_factor` 均 `AttributeError`；缺陷①静默覆盖、②删除复活为数据完整性（P2）；④双份存储（P3）；**T1**（`factor_library/` 行为变更 + 4 组红绿测试） | **done（2026-11-12，Step 1-10 全通过）**：B1 `9c50bcd`（加载期 datetime 解析）/ B2 `ec21dc5`（覆盖守卫 = metadata ∪ 内存 ∪ 两种文件）/ B3 `9ffbfde`（删除同时清 parquet+csv）/ B4 `1550e63`（写入后单一格式）/ B4b `59e1273`（black）；逐批红 4/2/2/2 → 绿 11；**647 passed**（636+11，44.46s）/ black 112 unchanged / mypy 36 files 0；7 个公开方法与 `FactorMetadata` 字段 AST **完全相等**；`batch_backtest`/`pyproject` 零改动；ADD P3×1 已记录 + U-P022-4 登记；CI run `43176076114` 三 job success + 回填 run `43176435214` success；RULE-5 **pass**（GLM-5.3-Flash 异构复审，E1-E4 重放 + F-R5-P022-1 回写）；四文档 [RESEARCH](RESEARCH_p022_factor_db_defects.md) / [DESIGN](DESIGN_p022_factor_db_defects.md) / [IMPL](IMPL_p022_factor_db_defects.md) / [CHECKLIST](CHECKLIST_p022_factor_db_defects.md) | **P1** |
| **P-023** | **质量护栏（F-A1 静默空回测 + U-006-R mypy 盲区）** | U-006-R（`mypy --check-untyped-defs core` 残差 4 errors 2 files）+ F-A1（注入式工作流未注入信号 → 静默空回测，权威源 [P-007 CHECKLIST §9.3](CHECKLIST_p007_mypy_layerb.md)）；**T1**（`core/` 行为变更 + 盲区清零） | **done（2026-11-12，Step 1-10 全通过）**：B1 `run()` 信号未就绪 fail-fast（`RuntimeError`）/ B2 `_generate_results()` 零快照 fail-fast / B3 U-006-R 四项窄化（`data_v3._build_maps` 别名+assert、`engine_v2` L224 `cast(DataManager, ...)`、L293 别名+assert）；提交 `a5b95bb`（3 文件 +222/−5）；逐批红 **1 failed 1 passed** → 绿 2 passed、红 **1 failed 3 passed** → 绿 4 passed、盲区 **4 errors → 0**；**651 passed**（647+4）/ black 113 unchanged / mypy 门禁 36 files 0 / 注入式 27 passed；探针复跑 A/C/E 三场景全部由「静默 OK」转抛 `RuntimeError`；CI run `43187514724` 三 job success；四文档 [RESEARCH](RESEARCH_p023_quality_guardrails.md) / [DESIGN](DESIGN_p023_quality_guardrails.md) / [IMPL](IMPL_p023_quality_guardrails.md) / [CHECKLIST](CHECKLIST_p023_quality_guardrails.md) | **P1** |
| **P-024** | **CI 门禁对齐（mypy 假门禁 + README uv extras）** | U-006（口径收紧待重评，Q4=B）+ U-P023-2（`--check-untyped-defs` 是否入门禁）+ U-P023-4（v3 信号路径取证）；Step 1 取证：`tests.yml` L46 的 `\|\| true` 自初版 `c7a0f29` 即存在 → **恒吞退出码（假门禁，P1）**；CI 参数在本地 exit 2（目录名含点号，**双口径不可互换**，P2）；README `uv sync` 缺 extras（P3）；**T1**（Layer-1：`.github/workflows/` + 门禁口径，判档规则 1 + 2） | **done（2026-11-12，Step 1-10 全通过）**：B1 `tests.yml` L46 → `python -m mypy --explicit-package-bases --check-untyped-defs core`（去 `\|\| true` / 去冗余旗标）+ adapter L67 同步 + 守卫测试 3 断言 / B2 README `uv sync --all-extras` / B3 台账七行补登 + §3.28；F5 先红 **exit 1**（`Incompatible types in assignment`）→ `\|\| true` 对照 **exit 0** → 后绿 exit 0；**654 passed**（651+3）/ black 180 / mypy 双口径 36 files 0 / `uv lock --check` exit 0 / `mypy.*\|\| true` grep **0**；**Step 9 追加**：CI 首跑 run `43193963200` 报 `filter/*` **21 errors / 7 files**（根因 **pandas 3.1.1 类型桩**，非 mypy 版本；首轮「版本漂移」判定已证伪撤回）→ `[[tool.mypy.overrides]] filter.* ignore_errors` 声明越界（+8 行，`mypy>=1.5.0` 维持）；CI run [`43196177149`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43196177149) 三 job success；**U-006 / U-P023-2 / U-P023-4 关闭**；**RULE-5 异构复审 pass**（GLM-5.3-Flash ≠ 作者，E1 九项重放 / E2 六组红绿归因 / E3 独立脚本 49 链接 0 broken / E4 盲区扫描；**F-R5-P024-1（P3，测试计数漂移 README 4 + ARCHITECTURE 2 处 636/71 → 654/74）已回写修复** + 2 观察；详见 [CHECKLIST_p024 §11](CHECKLIST_p024_ci_gate_alignment.md)）；四文档 [RESEARCH](RESEARCH_p024_ci_gate_alignment.md) / [DESIGN](DESIGN_p024_ci_gate_alignment.md) / [IMPL](IMPL_p024_ci_gate_alignment.md) / [CHECKLIST](CHECKLIST_p024_ci_gate_alignment.md) | **P1** |
| **P-025** | **日循环异常分类与 retry 语义（U-P023-1）** | U-P023-1；Step 1 取证将触发条件由「事故驱动」改判为**已成立**：`min_variance` + `cov_lookback=60`（20 交易日）→ **0 成交 / `sharpe=0.0` / 零诊断字段**（探针 B2，零代码缺陷、纯配置），与 P-023 F-A1 同级假成功；**T1**（`core/engine_v2.py` + `core/execution.py` 行为契约 + 结果字典新增键） | **done（2026-11-13，Step 1-10 完成；ADD 审计通过（P1/P2=0，P3×3：2 修 1 登记 + 3 观察）；**RULE-5 异构复审 pass**（GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，E1 9/9 + E2 红绿闭环 + E3 锚点全命中 + E4 2 P3 已修 + 3 观察，详见 [CHECKLIST_p025 §13](CHECKLIST_p025_daily_loop_exception_semantics.md)）**：七探针 A/A2/A3/B/B2/C/D 取证——日循环吞没（A2：20 条快照仅 19 个不同日期 + 末日重复）、优化失败双重静默（B）、执行异常隐式重试无计量（C）、`additional_info` 10 键零诊断位（D）；负向发现 P14（`load_factor` PIT 对齐已排除「因子缺日」路径）；方案矩阵 5 案选 **M-A**（`day_error_mode: off\|report\|raise` + 统一采集器 + `run_diagnostics`）；锚点 PEP 654 / AWS Builders retries / SRE golden signals；未决 U-P025-1~5；四批切分 B1-B4；**Step 2 Review pass**（异构 GLM-5.3-Flash vs 作者 DeepSeek-V4.1-Flash：四探针独立重跑全复现 / 门禁四项全过 / 0 P1/P2，**2 P3 回写**（F-S2-P025-1 retry_count 第三处自增 + F-S2-P025-2 锚点维度映射）+ 2 观察（末日重复快照为既有行为不得顺带修复 / setup 期预检候选），详见 [RESEARCH_p025 §10](RESEARCH_p025_daily_loop_exception_semantics.md)）；**Step 3 DESIGN 完稿**（D1-D7 / I1-I7 / V1-V12 / 10 项测试规格 / 四批切分；**B3 新增 F-D3-P025-1（P2）**：`build_optimizer` 用 `mvo` 而 CLI 提供 `mean_variance` → 静默降级等权，探针实测与 `equal_weight` 读数完全相同（64 笔 / sharpe −1.4611），已纳入 D6 别名 + fail-closed；D7 裁决 O1 末日重复快照不动、O2 纳入 setup 预检；新增 U-P025-6），详见 [DESIGN_p025](DESIGN_p025_daily_loop_exception_semantics.md)；**Step 4 独立 Review pass**（异构 GLM-5.3-Flash vs 作者 DeepSeek-V4.1-Flash：探针 d1 独立复现 F-D3-P025-1 读数逐字一致 / 13 项机械复核全过（含双表对照、D6 测试破坏面、4 处链接复检）/ 门禁四项全过 / 0 P1/P2，**7 P3 回写**——F-S4-P025-1 I7 快照数 22→21、F-S4-P025-2 stage 枚举补 day_loop/execution、F-S4-P025-3 D2 success=False 缩范围裁决、F-S4-P025-4 R5 计数口径（ARCHITECTURE 28 vs 实查 36）、F-S4-P025-5 factory L167 第二调用点、F-S4-P025-6 raise 语义裁决「首错即抛」、F-S4-P025-7 I5 措辞；4 观察（2 回写 / 2 登记：mvo 双表残余、D7-O2 必要非充分）），详见 [DESIGN_p025 §10](DESIGN_p025_daily_loop_exception_semantics.md)；**Step 5 IMPL 完稿**（T-1..T-6 六任务对应 B1-B4 四批 / 接口签名与回退点 12 项 / 低效排除表 9 项（正常路径零新增指令）/ fixture 表 7 项（独立复制不改 `test_rebalance_exits`）/ 10 项测试规格落位 V1-V12 映射；**IMPL 期裁决 5 项**：F-S5-P025-1 `data` 判定须纳入 `day_loop`（settle/pending/next_day/mark 本批不插桩）、F-S5-P025-2 `record_failure` 实现但不接线、F-S5-P025-3 `run_diagnostics` 键恒存在（off 时 `{"mode":"off"}`，保 I1/V8 成立）、F-S5-P025-4 `interfaces.py` 不加 sink 抽象方法（走 `hasattr`，否则全 fake 执行器 TypeError）、F-S5-P025-5 `ExceptionGroup` 经 `getattr(builtins,…)` 规避 mypy `python_version=3.10` name-defined；另自查修正 T5-T7 单日注入（每日全抛会撞 P-023 空快照守卫）），详见 [IMPL_p025](IMPL_p025_daily_loop_exception_semantics.md)；**Step 6 Review 通过**（实施文档幻觉抑制：11 项检查表全过（任务-设计映射 / I1-I7 落点 / 零新增依赖 / stdlib 3.10 下限 / 签名可实现 / 红态可观测 / 11 组行号引用实查命中）；**1 P2 + 3 P3 回写**——F-S6-P025-1（P2）sink 注解 `Callable[...,None]` 与 record 返回值 mypy 不兼容 + hasattr 直调 Protocol 属性 → 注解 object 化 + getattr 探测（V10/CI 门禁必红项，已闭环）、F-S6-P025-2 raise/degraded 判定基于截断后 samples → `_category_counts` 计数器、F-S6-P025-3 DESIGN D4 代码形态补回 logger.error（回写 DESIGN）、F-S6-P025-4 T7 在 3.10 收集期 NameError → 版本分支断言；3 观察（T8 fixture 非全零收益 / record_failure 无测试维持裁决 / 导入行零改动）；IMPL §10 开放点 3 项全关），详见 [IMPL_p025 §11](IMPL_p025_daily_loop_exception_semantics.md)；**Step 7 CHECKLIST 完稿**（六组 **42 项**零预填（A 采集器 7 / B 引擎主线 6 / C 内层接线+D6/D7 6 / D 不变式 8 / E 测试门禁 9 / F 治理 6），每项 DoR/DoD + 证据出口，实测列 42 处全为 `[待 Step 9]`（RULE-1 零 ✅ 预填）；**Step 7 实测门禁基线**：pytest **654** / mypy **36 files 0** / `black --check core tests cli.py` **114** / `black --check .` **180** → 目标 664 / 37 / 116 / 182；登记 Step 8 待办 2 项（IMPL §1「black +1」实为 **+2**、`black --check core tests cli.py` 基线 113→**114**；IMPL §8 V10「不变」应为 182）），详见 [CHECKLIST_p025](CHECKLIST_p025_daily_loop_exception_semantics.md)；**Step 8 一致性 Review 通过**（机械脚本五项：链接 0 broken（2 处代码块伪命中人工判定）/ ID 闭环 **17 组**全连续 / 计数 42 与声称一致 / 零预填合规（46 处 `[待 Step 9]` = 42 验收 + 4 合法字面引用）/ 角色引用终端文档标准形态；对齐矩阵 9 行全一致（RESEARCH→DESIGN / V/I/R 三表 → CHECKLIST 全落点无遗留）；**2 P3 回写 IMPL**——F-S8-P025-1 `black --check` 文件数「+1」实为 **+2**（基线 114/180 → 目标 116/182）、F-S8-P025-2 IMPL §8 V10 补目标读数 182；3 观察），详见 [CHECKLIST_p025 §10](CHECKLIST_p025_daily_loop_exception_semantics.md)；**Step 9 TDD 实施完成**（五批红绿逐批取证：B1 `ModuleNotFoundError` → 4 函数绿 / B2 `2×KeyError: run_diagnostics` + `DID NOT RAISE` → 绿 / B3a `degraded False` → 绿 / B3b `mean_variance→EqualWeightOptimizer`（F-D3-P025-1 复现）→ 绿 / B3c `DID NOT RAISE` → 绿；**代码变更**：`core/diagnostics.py` 新增（≈200 行，含 `_category_counts` 对截断免疫）+ config 1 行 + engine_v2 4 处（采集器/run catch/优化 catch/setup sink+预检）+ execution 3 处 + portfolio D6；**门禁终态**：pytest **671 passed**（654+17）/ mypy **37 files 0** / black **116 + 182** unchanged / golden **13 passed 零重录**；**探针复跑**：A2 20 快照·19 去重日·day_loop=1（与 HEAD 逐字一致）/ B2 setup 抛「必然失败」/ C execution=6·恢复后成交 4 笔 / A3 21 快照·20 去重日（I7 未顺带修复）；**AST 校验**：`execute_order` 与 `__init__` 签名一致；**零改动面 diff 空**；**I1** report/off 双跑键差均 `{run_diagnostics}` 共 11 键；**CI run [`43260476319`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43260476319) 三 job success**（3.10 / 3.11 / 3.12——3.10 leg 覆盖 `ExceptionGroup` 缺失分支）），详见 [CHECKLIST_p025 §11](CHECKLIST_p025_daily_loop_exception_semantics.md)；**Step 10 ADD 审计通过**（基线 `43cfa36..e199acc` 13 文件 **+903/−23**；**Phase 0-4**：D1-D7 全可机械核验 / 7/7 落地（锚点行号逐一命中）/ 忠实度无静默偏离（唯一偏离 T9 合并已登记）/ +903 行归属清晰 0 行无依据 / 语义达成「假成功→明确失败」且未换成另一静默；**取证矩阵 E1-E5**：pytest 671+17+13+12、mypy 37 files 0、black 116+182、保护面空与 golden 零重录、探针 A2/B2/C/A3 逐字一致、AST 签名一致、盲区扫描 **3 P3（F-S10-P025-1 测试夹具死参数 `n_days` 已删 / F-S10-P025-2 F3 项数 3→4 与 CHANGELOG 对齐 / F-S10-P025-3 `STAGES` 词表常量登记）+ 3 观察**（run 二次调用累积 / execution L239 except 未接入属正确 / 探针脚本在 %TEMP%）），详见 [CHECKLIST_p025 §12](CHECKLIST_p025_daily_loop_exception_semantics.md) | **P1** |
| **P-026** | **静默失败治理第二批（U-P025-3 承接）** | U-P025-3 触发条件实证成立（Step 1 读码：22 处待评估 `except Exception` 中三处 P2 静默面——factor 去常数列零日志 / Guard fail-open 零计量 / WF `set_period` 仅 warning）；**T1**（`core/` 行为契约 + 新增可观测字段与方法，零 fail-fast） | **done（2026-11-13，Step 1-10 全通过）**：M-A 案四批实施（B1-B4t：8 core **+100/−10** + 新测试 422 行 16 items）；45/45 验收回填（红态 **14F/2P** → 绿态 **16P**；全量 **687 passed, 172 warnings** / mypy **37 files 0** / black **116** / golden 9 零重录）；Step 9 修复 **F-S9-P026-1（P2）** statsmodels 0.15 `verbose` 兼容（+1/−1，CI run `43386673276` / `43387091175` 三 job success）；**Step 10 ADD 审计 A+**（0 P0/P1/P2 + 2 观察，[CHECKLIST §13](CHECKLIST_p026_silent_exception_governance.md)）；四文档 [RESEARCH](RESEARCH_p026_silent_exception_governance.md) / [DESIGN](DESIGN_p026_silent_exception_governance.md) / [IMPL](IMPL_p026_silent_exception_governance.md) / [CHECKLIST](CHECKLIST_p026_silent_exception_governance.md) | **P2** |
| **P-027** | **静默失败治理第三批（core 外 22 处 · U-P026-3 承接）** | U-P026-3；**Step 1 取证触发成立**：22 处分类 **A 2 / B 14 / C 2 / E 4**，其中 C 类（`agents/assumption_monitor.py:201` 静默 `(0.0, 1.0)`、`strategy_evaluation/stats.py:139` 静默 `nan`）经 E2 探针复现（注入异常 → 返回默认值 + **0 条日志**）；**U-P024-4 撤销合并**（环境 pandas 2.2.3，`mypy --explicit-package-bases filter` = 10 files 0 error，触发条件不成立）；**Step 2 Review pass**（异构 GLM-5.3-Flash：E1/E2/E4 全复现 + 16 处分类全量读码零错误，0 P1-P3 + 2 观察 O-S2-P027-1/2）；**Step 3 DESIGN 完成**（[DESIGN_p027](DESIGN_p027_silent_exception_governance_phase3.md)：16 处计量 + 6 处零改动 = 22；D1 `BaseFilter` 载体下行 / D2 agents 实例计数 + `:1074` debug→warning / D3 C 类补日志+计量 / D4 5 出口追加 `failure_counts` + 5 新只读方法 / D5 E+A 零改动 / D6 三个批量入口清零 / D7 文案与异常约定）；**T1**（`agents/` / `filter/` / `scripts/` / `batch_backtest/` / `strategy_evaluation/` / `cli.py`，零 fail-fast、零返回值语义变更） | **done（2026-11-16，Step 1-10 完成 + RULE-5 异构终审 pass，批次关闭）**：[RESEARCH_p027](RESEARCH_p027_silent_exception_governance_phase3.md)（§10 复审记录）+ [DESIGN_p027](DESIGN_p027_silent_exception_governance_phase3.md)（§11 复审记录）+ [IMPL_p027](IMPL_p027_silent_exception_governance_phase3.md)（§4 精确变更规格 + §10 复审记录 + §11 Step 9 实施记录）+ [CHECKLIST_p027](CHECKLIST_p027_silent_exception_governance_phase3.md)（**44 项全 ✅**，§10 一致性 Review pass + §11 Step 9 记录）；**Step 9 TDD 三批**：B1 `b3f6b5e` / B2 `6259e42` / B3 `7dfe755`（红态 5F → 15F+5P → 2F，绿态 **24 passed**）；门禁 **711 passed** / mypy **37 files 0 error** / black **117 unchanged** / golden 零重录 / `except Exception` 合计 **22**；CI run `43774985791` 三 job success；**Step 10 ADD 自审 pass**（0 P0/P1/P2 + 1 P3 + 3 观察，[CHECKLIST §12](CHECKLIST_p027_silent_exception_governance_phase3.md)）；**RULE-5 异构终审 pass**（GLM-5.3-Flash 异构基座，E1-E4 全量重放一致 + 两项预留复核维持原裁定 + 1 P3 当轮修正，[CHECKLIST §13](CHECKLIST_p027_silent_exception_governance_phase3.md)）——**批次关闭** | **P2** |
| **P-028** | **台账去重（U-P021-1 → U-P024-2 / U-P024-1 实测注记）** | 2026-11-16 待办分析：U-P021-1 与 U-P024-2 为同一事项（CI 增加 `uv lock --check` 门禁），U-P024-2 原已注明「与 U-P021-1 同源」——双跟踪源会在触发时导致重复立项；**T3**（纯文档，零代码 / 零测试 / 零门禁变更） | **done（2026-11-16，T3 轻批）**：① U-P021-1 → 「已合并」指针（保留历史与 RESEARCH_p021 锚点，不删行）；② U-P024-2 升为**单一跟踪源**，触发条件并入「引入 uv 安装路径」；③ U-P024-1 追加实测注记（mypy **2.1.0** / pandas **2.2.3** / numba 已装未声明）；④ RESEARCH_p021 §6 + RESEARCH_p024 §6 各补 1 行交叉引用；门禁持平 **711 passed** / mypy **37 files 0** / black **117 unchanged**（详见 §3.33） | P3 |
| **P-029** | **静默失败治理第四批（`agents/` 9 处 · U-P027-1 承接）** | U-P027-1（[CHECKLIST_p027 §12.6](CHECKLIST_p027_silent_exception_governance_phase3.md) E4 扫描 8 项：`agent_framework.py` S1-S4 / `multi_strategy_engine.py` S5-S7 / `strategy_allocator.py` S8）；**Step 1 取证**：8 处 E2 全部复现（0 日志 + 0 计量 + 不抛出），分类 **B 7 + 待裁决 1（S8）+ 观察 1（S3b）**；**T1**（`agents/` 3 文件；零 fail-fast、零返回值语义变更、零既有文案改写） | **done（2026-11-16，Step 1-10 完成 + RULE-5 异构终审 pass，批次关闭）**：[RESEARCH_p029](RESEARCH_p029_silent_exception_governance_phase4.md)（§3 八处 + §11 Step 2 复审）+ [DESIGN_p029](DESIGN_p029_silent_exception_governance_phase4.md)（D1-D7 / I1-I8 / §11 Step 4 复审）+ [IMPL_p029](IMPL_p029_silent_exception_governance_phase4.md)（§4 逐锚点规格 / §5 测试 / §10 Step 6 复审 / §11 Step 9 记录）+ [CHECKLIST_p029](CHECKLIST_p029_silent_exception_governance_phase4.md)（**38 项全 ✅**，§10 Step 8 一致性 Review + §11 Step 10 审计）；**Step 9 TDD 三批**：B1 `e86b09d` / B2 `7cf6718` / B3 `58954bd`（红态 5F → 3F+6P → 2F+9P，绿态 **11 passed**）；**口径**：9 计量 / 3 文件 / 0 新增日志 / 0 新增 raise / 0 捕获类型变更；**门禁**：**722 passed** / 测试文件 **81** / black **118** / mypy **37 files 0** / golden **13 零重录** / `except Exception` 恒 **22** / I2=0 / I5 零删改 / I6=0；变更面 3 代码 + 1 测试（+7/−5、+3/−0、+10/−0）；CI run `43824569283` + B4 文档 `43825106609` 三 job success；**Step 10 ADD 审计 + RULE-5 异构终审 pass**（GLM-5.3-Flash ≠ 四文档作者 DeepSeek-V4.1-Flash，审计与终审合并一轮；Phase 0 质量门 5/5 Tier A + E1-E5 门禁独立复跑全绿 + 盲区扫描 silent **9 → 1** + **0 P0-P2 + 1 P3 当轮修正 F-R5-P029-1** + 2 观察，见 [CHECKLIST_p029 §11](CHECKLIST_p029_silent_exception_governance_phase4.md)）——**批次关闭**；U-P029-2（S6/S7 队列重试语义）**2026-11-16 转入 P-031** | **P3** |
| **P-030** | **台账收口（P-029 关闭后遗留两项）** | P-029 收口后发现：① U-P027-1 仍标 `in-progress`（实际已由 P-029 完成）；② U-P029-2 未在 §1.4 建行、只散落在正文，会漏跟踪；**T3**（纯文档，零代码 / 零测试 / 零门禁） | **done（2026-11-16，T3 轻批）**：① U-P027-1 → **done**（P-029 承接：9 计量 / silent 9→1 / 终审 99/A）；② 新增 **U-P029-2** 行（pending P3，`StrategyEngine` 次日订单簿时序语义）；③ §3.34.9 补总结报告 `83a27aa` → CI `43832206129`；④ CHANGELOG 追加本批条目；门禁持平 **722 passed** / mypy **37 files 0** / black **118 unchanged**（详见 §3.35） | P3 |
| **P-031** | **`StrategyEngine` 订单簿与估值时序（U-P029-2 承接）** | U-P029-2；P-030 待办分析核出 `_next_day_orders` 无过期/无撤销，且 P-014 三层防线未下沉 `agents/`；**Step 1 探针四项实证**：R2 目标外持仓不生成卖出单（**P1**，默认 `equal_weight` 触发）/ R4 超卖成交入账致现金虚增（**P1**）/ R1 再平衡 NAV 漏计当日成交致自激换手（**P2**，`daily`）/ R3 失败单重复累积（**P2**）；**T1**（`agents/multi_strategy_engine.py` 单文件 + 新测试） | **done（2026-11-16，Step 1-10 全通过 + RULE-5 异构终审 pass，批次关闭）**：[RESEARCH_p031](RESEARCH_p031_strategy_engine_order_accounting.md)（§3 四项缺陷 / §11 Step 2 复审）+ [DESIGN_p031](DESIGN_p031_strategy_engine_order_accounting.md)（D1-D7 / I1-I8 / V1-V6）；**Step 2 异构 Review pass**（GLM-5.3-Flash：E1 十锚点 + E2 六组读数全复现；E3 两项新证——中性空头腿幻影现金 8 日 cash 10M→90M / `build_target_positions` 拒绝负权重；**2 P2 当轮回写**）；**Step 3 DESIGN 完成**（四项必答裁决：D2 中性空头腿**显式禁用**而非 fail-fast / D3 执行侧夹紧且 `core/tracker.py` 零改动 / `value_buffer=0.985` 采纳 / O1 与 short 语义不并入；B1-B5 切分）；**Step 4 异构 Review pass**（GLM-5.3-Flash ≠ DESIGN 作者 DeepSeek-V4.1-Flash：E1 五锚点 + E2 两探针——Q1 实证默认主路径 `_process_pending_orders` 无夹紧、queue 3 张 SELL 全成交 cash 虚增 2,000；**3 P2 + 1 P3 当轮回写**——F-S4-P031-1 D3/D4 改双路径夹紧+双载体撤销 / F-S4-P031-2 D1 补 nav 守卫（第 6 计数键 `rebalance_nav_invalid`）/ F-S4-P031-4 D2 补资金部署子裁决（维持半仓+披露，登记 U-P031-4）/ F-S4-P031-3（P3）`orders_missing_price` 触发面注记；B1→B2 顺序裁决「成立且加强」（多策略循环 L751/L882 无 try），详见 [DESIGN_p031 §12](DESIGN_p031_strategy_engine_order_accounting.md)，CI run `43853333069` 三 job success）；**Step 5 IMPL 完稿**（[IMPL_p031](IMPL_p031_strategy_engine_order_accounting.md)：B1-B5 五批 + 9 测试实例 / 逐函数锚点规格 / 6 项 fixture / 7 项低效排除 / 接口回退点 9 项 / 7 项实施期发现（F-I-P031-1 过期过滤移至切片后保 P-029 V5 / F-I-P031-2 queue 路径直调 execute_order / F-I-P031-7 V2 零成本口径修正）；V2b 覆盖补充 nav 守卫），CI run `43854958855` 三 job success）；**Step 6 实施 Review pass**（异构 GLM-5.3-Flash ≠ IMPL 作者 DeepSeek-V4.1-Flash：E1 十二锚点全命中 + E2 门禁基线独立复测四项一致（pytest 722 / black 118 / mypy 37 files 0 / tests .py 81）+ E3 探针（nav 守卫 nan/±inf/0/负值全拦截；is_expired 阈值实证）；**1 P3 当轮回写**——F-S6-P031-1 V4② 过期用例显式 BUY 单（SELL 6 日不过期：vitality 0.25 > 0.125）+ 3 观察（重建 vs 直调语义等价 / 次日丢弃无状态迁移 / queue 价格无校验为既有缺口），详见 [IMPL_p031 §13](IMPL_p031_strategy_engine_order_accounting.md)，CI run `43858051695` 三 job success）；**Step 7 CHECKLIST 完稿**（[CHECKLIST_p031](CHECKLIST_p031_strategy_engine_order_accounting.md)：六组 **46 项**零预填（A 中性 6 / B 估值 8 / C 夹紧 6 / D 撤销 6 / E 不变式 8 / F 门禁治理 12），基线实测 722 passed / 81 文件 / 78 test_*.py / golden 7 json / black 118 / mypy 37 files 0；目标 731/82/119/37 + golden 13 零重录；红态豁免（V6）与三处合法字面引用已披露），CI run `43859690027` 三 job success）；**Step 8 一致性 Review pass**（异构 GLM-5.3-Flash ≠ Step 7 作者 DeepSeek-V4.1-Flash：机械五项全过（链接 0 broken / 46 行 ID 闭环 / 计数自洽 / 49=46+3 零预填 / 角色引用）+ 对齐矩阵七项全过（9 实例三处 / 4 修 1 降级四处 / 6 键三文档 / 731 链三处 / V-ID 契约↔用例 1:1 / 顺序敏感五项 / 基线-目标链）；**2 P3 当轮回写 IMPL**——F-S8-P031-1 V5 补半仓断言 / F-S8-P031-2 IMPL §11 补 I1 AST 计数行；**1 P3 当轮修正**——F-S8-P031-3 B4 锚点改 DESIGN-V2 前缀；3 观察，详见 [CHECKLIST_p031 §10](CHECKLIST_p031_strategy_engine_order_accounting.md)，CI run `43861365698` 三 job success）；**Step 9 TDD 实施完成**（B1-B4 四批红→绿逐批取证：B1 V5 红 `1 failed` → 绿 `1 passed` / B2 V1+V2+V2b 红 `3 failed`（V2 红态 **9 笔**，与 RESEARCH R1 逐字一致）→ 绿 `4 passed` / B3 V3×2 红 `2 failed`（两路径各 3 笔成交，cash 虚增 2,000）→ 绿 `6 passed` / B4 V4×2+V6 红 `2 failed`（**V6 红态即通过**，回归保护显式标注不伪造红态）→ 绿 **`9 passed`**；**代码变更** `agents/multi_strategy_engine.py` **+133/−83**（D1 `compute_portfolio_value` + `build_target_positions` + nav 守卫 / D2 构造期 WARNING + 中性腿禁用 / D3 `_clamp_sell_quantity` 双路径 / D4 双载体撤销 + 过期过滤置于开盘价切片后 / `_generate_results` 增 `neutral_short_leg`）；**新测试** `tests/test_p031_strategy_engine_accounting.py`（≈270 行，8 个 `def test_`，V3 参数化 → 9 实例）；**门禁终态** pytest **731 passed**（722+9）/ tests .py **82** / black **119 unchanged** / mypy **37 files 0** / golden+p027+p029 **48 passed**（13+24+11）**golden 零重录** / AST `except Exception` 恒 **22** / `core`+`tests/golden` 零改动 / 公开签名零变更；**实施期发现 3 P3**（F-S9-P031-1 `mark_expired` 实为 2 调用 + 1 注释，原「仅 1 处」失实已修正 / F-S9-P031-2 新测试 black 首轮重排 / F-S9-P031-3 V6 红态即通过），详见 [IMPL_p031 §11](IMPL_p031_strategy_engine_order_accounting.md)；提交 `750674e` → CI run `43864133531` 三 job success）；**Step 10 ADD 审计 + RULE-5 异构终审 pass**（GLM-5.3-Flash ≠ 四文档作者 DeepSeek-V4.1-Flash，审计与终审合并一轮，审计区间 `6a7771e..780197c`；Phase 0 spec 质量门 **5/5 Tier A** + Phase 1-4 全过（完整性 8 文件 +714/−98 / 保真度九函数独立读码 pass / 必要性 11 hunk 零游离行 / 语义生命周期五面裁决）+ E1-E5 门禁独立复跑全绿（**731 passed** / black **119** / mypy **37 files 0** / golden 回归面 **48** / I1 **22**）+ 盲区扫描零新增静默；**0 P0-P2 + 1 P3 当轮修正 F-R5-P031-1**（IMPL §11.2 测试行数 +270 → 提交后实测 **+272**）+ 2 观察，详见 [CHECKLIST_p031 §11](CHECKLIST_p031_strategy_engine_order_accounting.md)）——**批次关闭**；U-P031-1~4 与 O-P031-1~3 随批次归档，触发条件不变 | **P1** |
| U-P031-1 | 中性策略负持仓账目模型（保证金 / 借券 / 负市值盯市） | [DESIGN_p031 §7](DESIGN_p031_strategy_engine_order_accounting.md) D2 裁决；P-031 按显式降级处理（半仓多头 + 三重披露）；实现完整做空需改 `core/tracker.py` / `core/execution.py` 并波及 V2/V3/golden | **partial（2026-11-25 台账订正）**：**P-050 已完成底层**——期货保证金 / 逐日无负债结算 / 强平 / 换月 + 股票负持仓研究模式（`allow_negative_stock_positions`、`market_value = qty × price` 负值、`BUY_TO_COVER` 双路径夹紧），`tracker.py` / `execution.py` 已改毕。**剩余**：① **借券**（securities lending）成本模型未做；② `agents/multi_strategy_engine.py` 中性腿仍**显式禁用**（L118-122 `direction="both"` warning + L313-315 `_record_failure("neutral_short_leg_skipped")` + 结果标 `neutral_short_leg=unsupported`）。condition 维持（触发 = 需要真正市场中性策略） | P2 |
| U-P031-2 | BUY 侧现金夹紧 | [DESIGN_p031 §7](DESIGN_p031_strategy_engine_order_accounting.md)；与 U-P014-3 同列；D3 仅修 SELL 侧（超卖幻影现金），BUY 侧现金不足时行为未定义 | **done（2026-11-18 由 P-047 承接）**：sizing 预算法 + 队列路径最小 BUY 现金检查（执行前逐单 `price*qty*(1+commission_rate)`、整单跳过、保留队列、不改顺序、无开关），golden 15 零差异；`d91ff57` / 收口 `5f85363`；详见 §3.52。历史注记（P-034 台账收口）：U-P014-3 与 U-P033-2 同源已并入本行，本行为**单一跟踪源** | P3 |
| U-P031-3 | `direction="short"` 语义（买低分 vs 真做空） | [DESIGN_p031 §7](DESIGN_p031_strategy_engine_order_accounting.md) D5；`select_top=False` 产正权重买低分股，模块 docstring 两义；产品定义未定 | pending（条件触发：产品侧裁决 short 策略语义） | P3 |
| U-P031-4 | 中性策略资金部署产品化（重归一化满仓单边 vs 半仓+现金） | [DESIGN_p031 §7](DESIGN_p031_strategy_engine_order_accounting.md) F-S4-P031-4；现裁决维持 `long_weight` 缩放（半仓 + 双重披露），满仓需求应显式改用 `direction="long"` | pending（条件触发：用户要求中性策略满仓单边部署） | P3 |
| **P-032** | **台账收口 + 文档幻觉修正（P-031 关闭后遗留，T3 轻批）** | P-031 关闭后发现：① §1.4 U-P029-2 仍标 `in-progress`（实际已由 P-031 完成关闭）；② U-P031-1~4 未在 §1.4 建行（P-030 教训：散落正文会漏跟踪）；③ O-P031-3 实测仍成立——README L314-315 调用 `MultiStrategyEngine.register_agent`，该方法仅存在于 `MultiAgentBacktestEngine`（agent_framework L1213），且 `MultiStrategyEngine` 无 `run()`（仅 `run_sequential` / `run_parallel` / `run_vectorized`）——示例双重幻觉 | **done（2026-11-16，T3 轻批）**：① U-P029-2 → **done**；② 新增 U-P031-1~4 四行（pending，触发条件各自独立）；③ README Multi-Agent 示例改 `MultiAgentBacktestEngine`（`register_agent` / `setup` / `run` 真实链）+ 补 `MultiStrategyEngine` 真实 API 注记（O-P031-3 **关闭**）；④ CHANGELOG 追加本批条目；门禁持平 **731 passed** / mypy **37 files 0** / black **119 unchanged**；同基座独立复审 pass（0 缺陷 + 2 观察，异构终审预留 U-P032-1），详见 §3.37 | P3 |
| U-P032-1 | P-032 的 RULE-5 异构终审预留 | RULE-5：P-032 作者与同基座复审者均为 GLM-5.3-Flash（本会话），异构条件不成立；同基座独立复审已全过（E1 API 实证 / E2 结构 / E3 落位 / E4 diff 面 / E5 门禁 731/119/37，0 缺陷 + 2 观察，PROGRESS §3.37） | **done（2026-11-16，由 DeepSeek-V4.1-Flash 承接）**：异构终审五项全过（E1 introspection / E2 结构 / E3 落位 / E4 diff / E5 门禁 731/119/37），**0 缺陷 + 1 观察**，见 §3.37 | P3 |
| **P-033** | **待执行订单价格有效性（queue 路径 NaN / 非正价透传，O-S6-P031-3 承接）** | O-S6-P031-3（P-031 Step 6 观察）；**Step 1 十场景探针实证**：queue 路径（`agents` 与 `core/engine_v2` **同构**）仅做成员检查 → **R1** 开盘价 `NaN`/`±inf` → 成交入账后 **cash 永久 NaN**（NAV 全 NaN、P-031 nav 守卫逐日计数、组合冻结，**P1**）/ **R2** 开盘价 `0` → **免费持仓**（零成本 100 股；默认成本仅付 5 元佣金）、`-5` → **现金 +500**（**P2**）/ **R3** `close=0` 除零返回 `inf` 仅告警（P3）；**次日路径两引擎均已完整防护**（对照组零成交、订单保留，负向发现 N1）→ 缺陷严格限于 queue 路径；非 P-031 回归（N5）；全仓 37 处 `execute_order` 调用零非正价入参（测试破坏面 0）；**T1**（`core/execution.py` + `core/engine_v2.py` + `agents/multi_strategy_engine.py`） | **done（2026-11-17，Step 1-10 全通过，批次关闭）**：四文档 [RESEARCH_p033](RESEARCH_p033_pending_order_price_validation.md)（R1 P1 / R2 P2 / R3 P3 + M-A 方案）/ [DESIGN_p033](DESIGN_p033_pending_order_price_validation.md)（D1-D6 / I1-I7 / V1-V8）/ [IMPL_p033](IMPL_p033_pending_order_price_validation.md)（B1-B4 / §4 锚点 / §11 实施记录）/ [CHECKLIST_p033](CHECKLIST_p033_pending_order_price_validation.md)（39 项 39/39 / §9 Step 8 / §10 Step 10）；**修复**：`is_valid_price` 单点守卫（execution L153-161 + 解析后守卫 L308-315，覆盖 OPEN/CLOSE/VWAP/CUSTOM 五分支）+ 双引擎 queue 前置过滤（agents L511-514 新键 `pending_invalid_price` / V2 L810-813 复用 `skipped_price`）——NaN/±inf/≤0 开盘价由「静默成交污染账目」改为「拒绝 + 计量 + 保留重试」；新增 `tests/test_p033_order_price_validation.py` **17 实例**（三批红→绿 6F/1P → 6F/1P → 2F/1P，全批 14F/3P）；golden **13 零重录**、公开签名零变更、`except Exception` 恒 **22**；门禁 **731 → 748 passed** / 测试文件 82 → **83** / black 119 → **120** / mypy 37 files 0；**Step 2/4/6/8 异构 Review 四轮 pass（GLM-5.3-Flash）**：Step 2（十场景逐字一致 + 2 P3）→ Step 4（C1/C2 实锤解析后守卫必要性 + 2 P3）→ Step 6（E3 红态探针 F-S6-P033-1 当轮回写）→ Step 8（机械五项 + 对齐矩阵七项，F-S8-P033-2 红态批次口径更正 + 6 P3 当轮修正）；**Step 9 TDD**（DeepSeek-V4.1-Flash，2 项实施期发现）；**Step 10 ADD 审计 + RULE-5 终审 pass**（GLM-5.3-Flash：Phase 0 5/5 Tier A + 7 hunk 零游离 + 门禁独立复跑全绿 + 盲区零新增静默；F-R5-P033-1 当轮修正 + 1 观察）；未决 U-P033-1~3 随批归档，详见 §3.38.1~§3.38.9 | **P1** |
| **P-034** | **台账收口 · 价格差异校验守卫 · CI 锁门禁（三件合批）** | ① U-P033-1（R3 `close=0` 告警文案）；② U-P024-2（CI 增加 `uv lock --check` 门禁，单一跟踪源）；③ PROGRESS §1.4 台账三缺口（P-030/P-032 同型第三次）；**Step 1 探针实证 R3 三形态**：R1 `close=0.0`（Python float）→ `ZeroDivisionError` 被 except 捕获 → 合法价订单 `success=False`（诊断吞单，P3 结构性隐患 / 三引擎生产不可达）/ R2 `np.float64(0)` → `inf%` 告警噪声（P3）/ R3 `close` NaN·负 → 校验静默失效（P3）；`uv 0.11.14` + `uv lock --check` 本地 exit 0 而 CI 零 uv 步骤；**T1**（**强制升级**：任务 C 新增 CI 门禁，SPEC_PROCESS 判档规则 2） | **done（2026-11-17，Step 1-10 全通过，批次关闭）**：四文档 [RESEARCH_p034](RESEARCH_p034_ledger_diff_guard_and_lock_gate.md) / [DESIGN_p034](DESIGN_p034_ledger_diff_guard_and_lock_gate.md) / [IMPL_p034](IMPL_p034_ledger_diff_guard_and_lock_gate.md) / [CHECKLIST_p034](CHECKLIST_p034_ledger_diff_guard_and_lock_gate.md)（37 项 37/37）；**修复**：`if close_price is not None and is_valid_price(close_price):`（1 定义 **4** 调用）+ 新增独立 `lock-check` job（`setup-uv@v10.3.3` + `uv lock --check`，禁 `\|\| true`）；新增 `tests/test_p034_price_diff_guard.py` **12 实例**（红 **3F/9P** → 绿 12 passed）；门禁 **748 → 760** / 84 / 121 / 37 / golden 13 零重录 / AST 22 / `uv lock --check` exit 0；**Step 2/4/6/8/10 五轮同基座独立复审（RULE-5 不成立 → 异构终审记 U-P034-3）**：Step 2（C1-C4 四项新证 + 1 P3）→ Step 4（mypy 正反例 + `setup-uv@v6` 过时 → v10.3.3，1 **P2** 当轮）→ Step 6（红态预览 3F/9P 逐项吻合 + 1 P3）→ Step 8（机械五项 + A-G，1 P3）→ Step 10（Phase 0 5/5 Tier A + 2 hunk 零游离 + 1 P3 `O-P034-3` 引用幻觉）；台账 8 处收口（U-P033-1 done / U-P033-3 不采纳 / U-P033-2·U-P014-3 → U-P031-2 / U-008 → U-P021-2 / 三项建行）；**U-P034-3 异构终审 pass（2026-11-17，GLM-5.3-Flash 补做：E1-E5 五项全过 + 运行期复验 7/7 + 2 P3 当轮修正 F-U3-P034-1/-2）**；详见 §3.39.1~§3.39.10 | **P3** |
| U-P033-1 | R3 `close=0` 差异告警文案（`inf%`） | [DESIGN_p033 §7](DESIGN_p033_pending_order_price_validation.md) D6；无账目污染，仅告警噪声 | **done（2026-11-17 由 P-034 承接）**：D1 close 有效性守卫——无效 close 静默跳过（同时消除 `ZeroDivisionError` 吞单与 NaN 静默），见 §3.39 | P3 |
| U-P033-2 | BUY 侧现金夹紧 | [DESIGN_p033 §7](DESIGN_p033_pending_order_price_validation.md)；与 U-P031-2 / U-P014-3 同源 | **已合并（2026-11-17，P-034 台账收口）**：统一由 **U-P031-2** 单一跟踪 | P3 |
| U-P033-3 | 账目层（`tracker.execute_trade`）价格守卫 | [DESIGN_p033 §7](DESIGN_p033_pending_order_price_validation.md)；账目层堵漏会掩盖上游数据错误且 V3 共用该层 | **已裁决不采纳**（同 O-P031-1 口径），2026-11-17 P-034 建行归档 | P3 |
| U-P014-1 | 停牌 / 涨跌停掩码语义变更 | [DESIGN_p014 §1](DESIGN_p014_suspension_accounting.md)（非目标）；P-014 不改变掩码语义 | pending（条件触发：需要变更停牌/涨跌停判定口径） | P3 |
| U-P014-3 | 队列路径买侧现金校验 | [DESIGN_p014 §1](DESIGN_p014_suspension_accounting.md)（非目标）；P-031 D3 仅修 SELL 侧 | **已合并（2026-11-17，P-034 台账收口）**：统一由 **U-P031-2** 单一跟踪 | P3 |
| U-P015-1 | Backtrader ↔ V2 第二例对拍 | [RESEARCH_p015 §6](RESEARCH_p015_external_benchmark.md) 四元块；判据 = 首例方法论闭环报告落档；附加前置 = U-P016-1 费用语义 | pending（条件触发：需要第二框架对照） | P3 |
| U-P016-1 | current-NAV 规格的费用语义（`cost_rate>0`） | [RESEARCH_p016 §6](RESEARCH_p016_p015_review_fixes.md) 四元块；现 `simulate_vbt_spec` 对 `rate>0` fail-fast | pending（触发：U-P015-1 立项时一并定义） | P3 |
| U-P034-1 | `setup-uv` action 长期维护 vs `pip install uv` 降级链 | [DESIGN_p034 §5](DESIGN_p034_ledger_diff_guard_and_lock_gate.md) 未决表；`@v10.3.3` 精确钉，v10 `enable-cache` 语义 = `'auto'`（省略） | pending（条件触发：action 主版本升级 / 不可用时重验降级链） | P3 |
| U-P034-2 | 外部调用方同时传 Python float 的 R1 面 | [DESIGN_p034 §5](DESIGN_p034_ledger_diff_guard_and_lock_gate.md) 未决表；现 8 生产调用点全为 `np.float64` 取值写法（R1 不可达），`to_dict`/`items` 写法会产生 Python `float` 使 R1 形态可达 | pending（条件触发：真实外部调用报告） | P3 |
| U-P034-3 | P-034 的 RULE-5 异构终审预留 | RULE-5：作者与五轮复审者（Step 2/4/6/8/10）均为 DeepSeek-V4.1-Flash，异构不成立；同基座终审已全过（Phase 0 5/5 Tier A + 2 hunk 零游离 + 门禁独立复跑全绿，见 §3.39.9） | **done（2026-11-17，由 GLM-5.3-Flash 承接）**：异构终审五项全过（E1 锚点 / E2 diff 面 12 提交 / E3 门禁 760·121·37·86·12·uv exit 0 / E4 运行期复验 7/7 / E5 F-R5-P034-1 修正到位）+ 2 P3 当轮修正（F-U3-P034-1 审计区间口径 / F-U3-P034-2 台账建行缺口），见 §3.39.10 | P3 |
| **P-035** | **台账同步（U-P024-2 关闭 + D5 纪律扩展，T3 轻批）** | 2026-11-17 待办分析发现：U-P024-2（CI 增加 `uv lock --check` 门禁）已由 P-034 任务 B 完整落地（`lock-check` job 上线并持续全绿），但 §1.4 仍标 `pending`——P-034 的 D3 八处收口清单只含「新增 / 合并 / 不采纳」项，未含「本批实现的既有项」；同型缺口第 5 次（P-030 / P-032 / P-034 / F-U3-P034-2 / 本次）；**T3**（纯文档，零代码 / 零测试 / 零门禁变更） | **done（2026-11-17，T3 轻批）**：① U-P024-2 → **done**（P-034 承接，`lock-check` job 实证）；② U-P021-1 追加关闭指针注；③ **D5 派生纪律扩展**——批次关闭动作清单由「本批新增 U-\*/O-\* 是否建行」扩为「新增建行 **+ 本批实现/承接的既有项转 done / 已合并**」（[DESIGN_p034](DESIGN_p034_ledger_diff_guard_and_lock_gate.md) D3 附则 + 本节）；④ [CHANGELOG](../CHANGELOG.md) 追加本批条目；门禁持平 **760 passed** / black **121 unchanged** / mypy **37 files 0**（详见 §3.40） | P3 |
| **P-036** | **mypy 检查面扩展（U-P024-3 取证批）** | U-P024-3 + U-P024-4 + U-P024-1 三条关联项；**Step 1 取证（CI 等价口径复刻 venv）**：当前门禁 target 仅 `core`（37 files），`agents/` / `filter/` / `scripts/` / `batch_backtest/` / `strategy_evaluation/` / `cli.py` 零覆盖；实测 **129 errors / 25 files**（保留 `filter.*` 豁免则 **108**），按目录 `agents` 94 / `filter` 21 / `scripts` 5 / `cli.py` 3 / `strategy_evaluation` 3 / `order_strategy` 2 / `batch_backtest` 1，`core`·`web`·`factor_library` **0**；错误码 `union-attr` **50**（潜在 AttributeError，A 级）/ `no-any-return` 34 / `var-annotated` 11 / 其余 34；**R1 机制实锤**：根因是 **mypy 版本行为差异**（2.1.0 下 `core` = 0，2.4.1 同配置 = 21），**非 pandas 类型桩**（2.2.3 与 3.1.1 均无 `py.typed`）→ **P-024 归因失实、U-P024-4 前提需重写**；**T1**（判档规则 2：扩面 = 变更 CI 门禁判据） | **done（2026-11-17，Step 1-10 全过 + U-P036-6 异构终审 pass，批次关闭）**：[RESEARCH_p036](RESEARCH_p036_mypy_check_surface_expansion.md)（§3 环境矩阵 + 保真校验 0/37 与 CI 逐字一致 / §4 两方案读数 / §5 R1'~~R1~~ + R2' + R3-R5 + N1-N3 / §6 A-B-C 三级分类 50+30+46 / §7 M-A~M-D 方案矩阵推荐 M-B 两级分批 + 七项低效排除 / §8 U-P036-1~4 四元块 / §9 可重放命令 / §11 B0 裁决与实施 / **§12 Step 2 异构复审：1 P2（F-S2-P036-2 R1 归因证伪→R1'）+ 3 P3 当轮回写 + 4 观察，pass**）/ [DESIGN_p036](DESIGN_p036_mypy_check_surface_expansion.md)（D1 双口径固定 + D2 三批边界 + D3 修复四层策略 + D4 行为变更裁决 + D5 override 移除绑定 + D6/D7 不扩做 / I1-I7 / V1-V6 含红态实测 / **F-D3-P036-1（P2）读数对 pandas 敏感 2 条（Step 4 已改判 numpy，见 §3.41.5）**；**§9 Step 4 异构复审 pass（GLM）**：2 P2 + 2 P3 当轮回写——F-S4-P036-4 129/131 差异变量改判 **numpy 桩版本**（真 CI 口径 = 131 = 本地，双口径收敛）/ F-S4-P036-3 **D4 改写**（guru_data 实为 U-a 构造期已 `raise`；裁决原则改「现网崩溃 → 保持 fail-fast，禁止默认值降级」，对齐 P-025 F-D3-P025-1 先例）/ F-S4-P036-1（P3）D2 表「本地 98」笔误 / F-S4-P036-2（P3）根因计数 37（guru_data 25 + mask 12））/ [IMPL_p036](IMPL_p036_mypy_check_surface_expansion.md)（**Step 5**：B1 14 条逐条 + B2 96 条按 11 文件簇 + B3 21 条逐条规格（§4）；行为变更清单 C1-C4；I2 返回注解口径澄清；§5 三批红态实测 14/96/21；**不新增 pytest（X=0）**；**§11 Step 6 异构复审 pass：2 P2（F-S6-P036-1 filter_stocks 分组更正 / F-S6-P036-2 三个 filter 工厂返回注解补录，I2 清单 5→8 处）+ 4 P3 当轮回写，F-I-P036-3/4 闭合**）/ [CHECKLIST_p036](CHECKLIST_p036_mypy_check_surface_expansion.md)（**Step 7**：六组 **65 项零预填**——A B1 12 / B B2 14 / C B3 11 / D 行为变更 C1-C4 8 / E 不变式 10 / F 门禁治理 10；基线 760·84·121·37·13·22·uv 0；**§9 Step 8 异构一致性 Review pass：机械五项全过 + 对齐矩阵 5/6 逐字一致 + 1 P3（F-S8-P036-1 「8 处 def 行」口径精化为 7 处 def 行 + 1 处参数注解行）当轮精化**）；**Step 9 完成（2026-11-17）**：三批红→绿 14/96/21 → 0（8→9→10 面；终态 92 files 三口径 0）、C1-C4 探针留证、gate 双载体同步、删 pyproject override；5 提交 `e2dafff`/`e781b75`/`eb3ae55`/`43ed468`/`f1fdab4`，CI run `44029888652` 四 job 全绿；CHECKLIST **65/65**；F-S9-P036-1~7（3 P2 + 4 P3）闭合，见 §3.41.10-§3.41.13；**Step 10 同基座终审 pass（2026-11-17）**：Phase 0-4 全过 + 独立全新上下文会话对抗审计（**0 P1/P2** + 3 P3 当轮处置 F-S10-P036-1/-2/-3 + 1 观察 O-S10-P036-1），见 [CHECKLIST_p036 §11](CHECKLIST_p036_mypy_check_surface_expansion.md)；**U-P036-6 异构终审 pass（GLM-5.3-Flash，E1-E5 五项全过）→ 批次关闭**，见 §3.41.15 与 [SUMMARY_p036](SUMMARY_p036_mypy_check_surface_expansion.md) | P3 |
| **P-037** | **类型门禁边界收口（U-P036-4 承接）** | 台账依据 = U-P036-4「`tools/` / `examples/` / `demo/` / `memory/` 是否纳入类型门禁」；**Step 1 取证**：`tools` **5 errors / 3 files（4 checked）** + `examples` **14 errors / 7 files（7 checked）** = **19 errors / 10 files**（py3.12+2.4.6 与 py3.12+2.5.5 一致；py3.10+2.2.6 = **20**，多 `demo.py:79` 形状收窄，P-036 F-S9-P036-2 同型三口径）；`demo/` 与 `memory/` **零 `.py` 文件**（mypy exit 2）→ 题干收窄；生产面 10 面 **零 import** tools/examples（仅 `tests/test_distillation_isolation.py` 3 处引用 `tools.distillation_audit`）→ **触发条件未成立，本批为用户裁决的主动扩做**；依赖前置仅 stdlib+numpy/pandas+本仓（无 `[web]` extra）→ CI `.[dev]` 足够；根因 **10 簇**（union-attr 9 / arg-type 4 / var-annotated 2 / assignment 2 / return-value 1 / call-arg 1 / operator 1）；**E2 探针实锤真实缺陷 F-S1-P037-1**：`PositionTracker(config.initial_capital)` 缺 `n_stocks` → 运行期 `TypeError`；**T1**（判档规则 2：追加 target = 变更门禁判据） | **done（2026-11-17，Step 1-10 全过 + U-P037-3 异构终审 pass，批次关闭）**：[RESEARCH_p037](RESEARCH_p037_type_gate_boundary.md)（20 条 10 簇 / §11 Step 2 复审 2 P2 + 5 P3）/ [DESIGN_p037](DESIGN_p037_type_gate_boundary.md)（D1-D5 / I1-I6 / V1-V5 / §8 Step 4 复审 2 P2 + 3 P3）/ [IMPL_p037](IMPL_p037_type_gate_boundary.md)（§4 13 行规格 / §9 Step 6 复审 / §11 Step 9 记录）/ [CHECKLIST_p037](CHECKLIST_p037_type_gate_boundary.md)（**38 项 → 38/38**，§9 Step 9；**§10 Step 10 审计** 0 P1/P2 + 4 P3；**§12 U-P037-3 异构终审**）。Step 9：三口径红态 19/19/20 → 绿 0（103 files）；C1/C2 探针实锤；提交 `22644e3`（12 文件 +34/−24）+ CI run `44046313784` 四 job 全绿。Step 10（独立会话，基座 UNKNOWN）：门禁七项独立复跑全绿 + Phase 0-4 全过 + 盲区 4 项发现 = **0 P1/P2 + 4 P3 当轮处置**（F-S10-P037-1~4）。**U-P037-3 异构终审 pass（GLM-5.3-Flash，E1-E5 五项全过 + F-U3-P037-1 一项 P3 当轮精化）→ 批次关闭**，见 §3.42.1-§3.42.3 与 [SUMMARY_p037](SUMMARY_p037_type_gate_boundary.md) | P3 |
| **P-038** | **examples 端到端运行验证（U-P037-2 取证批）** | **T3**（Layer-0：零生产代码改动 / 零门禁变更 / 零测试变更；`examples/` 不在 Layer-1 路径集，且本批只跑不改——裁剪理由已在本列声明）；2026-11-17 待办分析选定候选 1：P-037 把 `examples` 纳入类型门禁后，「类型绿」的运行面仍未取证 | **done（2026-11-17，T3 验证批）**：7 脚本实跑矩阵 **1 PASS / 6 FAIL**（`demo.py` 全跑通；`full_backtest_demo.py` 缺 `sys.path`；5 个真实数据脚本 `UTR_turnover_new.pkl` 路径错配）；**附带 P1 发现 U-P038-2**（`core/data.py:302` `.loc` 严格索引 → adj_factor 80/1460 日缺失 → 涨跌停过滤静默跳过，E2 探针实锤）；U-P037-2 → **done**；新登记 U-P038-1（P2）/ U-P038-2（P1）；运行产物已清理、零仓库污染；见 §3.43 | P3 |
| **P-039** | **adj_factor 日期覆盖缺陷修复（U-P038-2 承接）** | U-P038-2（P-038 实跑发现的 P1）；**Step 1 取证**：五种 price type 对照——`close/open/high/low` 均 1475 行且日期集合**完全一致**，**只有 `adj_factor` 缺 81 日**（按年 2020:9 / 2021:8 / 2022:10 / 2023:16 / 2024:31 / 2025:7 = 81，随机分散非连续段）；列覆盖 adj ⊃ close（缺列 **0**）；复权因子日间恒定（`000001` 仅 **12** 次跳变 / 1394 行）→ **ffill 语义成立**；**影响面 403,853 单元格（4.81%）「adj 缺但 close 有值」→ ffill 后归 0**；bfill 会污染未上市期（禁）；下游 `build_limit_prices` L145 已 reindex + L148 `fillna(close.shift(1))` → filter 零改动；golden 夹具全日期覆盖 → 零影响；**T1**（Layer-1：`core/data.py`） | **done（2026-11-17，Step 1-10 全过 + U-P039-3 异构终审 pass（GLM-5.3-Flash），批次关闭）**：[RESEARCH_p039](RESEARCH_p039_adj_factor_coverage.md)（§2 数据实况 + §3 失败链 + §4 影响面 + §5 下游容错 + §6 方案矩阵 M-A~M-F + §12 F-S1-P039-1 自查 + §13 Step 2 复审 pass 0 P1/P2 + 3 P3）/ [DESIGN_p039](DESIGN_p039_adj_factor_coverage.md)（D1-D4 / I1-I6 / V1-V6 + §8 Step 4 复审 pass 1 P2 + 2 P3）/ [IMPL_p039](IMPL_p039_adj_factor_coverage.md)（§3 精确规格 + §4 红态 + §8 Step 6 复审 pass 1 P2 + 2 P3 + §9 Step 9 九项门禁实测）/ [CHECKLIST_p039](CHECKLIST_p039_adj_factor_coverage.md)（**25 项 → 25/25**，Step 9 全回填）；**M-A 精确语义** = 仅 `adj_factor` 走三段式 `reindex(data.index.union(window)) → ffill → reindex(window)`（**F-S1-P039-1 自查更正**：两段式在窗口首日缺口时均留 NaN）；**Step 9 实测**：红 `2 failed, 3 passed` → 绿 `5 passed`；门禁 **765 passed** / golden **13 passed, 752 deselected** / black **122·189** / mypy **12 面 103 files 0** / AST **22** / uv exit 0 / `core/data.py` **+12/−1**；**真实数据探针** adj `(1460, 5688)` 零缺口、「adj 缺且 close 有值」**403,853 → 0**；**实施期新发现 U-P039-4（P1）**：bse 规则缺口致 `setup()` 崩溃（P-012 遗留，被 adj 失败掩盖）；提交 `7d96547` + CI run `44061765966` 四 job 全绿；**Step 10 ADD 审计 pass（同基座）**：0 P1/P2 + 2 P3 当轮处置 + 2 观察，见 §3.44.2；**U-P039-3 异构终审 pass（GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，E1-E5 五项全过 + 0 P1/P2 + 2 P3 当轮处置 F-U3-P039-1/-2）**，见 §3.44.3 与 [CHECKLIST_p039 §9](CHECKLIST_p039_adj_factor_coverage.md)；R-P039-1~4 / U-P039-1/-2 / O-P039-1/-2 | **P1** |
| **P-040** | **bse 规则表日期维度补齐（U-P039-4 承接）** | U-P039-4（P-039 Step 9 真实数据暴露的 **P1**，P-012 遗留）；**Step 1 取证**：`infer_board` 无日期维度（`8`/`4`→`bse`），`RULES` 的 bse 仅 `2021-11-15` 起 → 真实数据窗口 **1460** 日中 **436 日**不可解析（`2020-01-23..2021-11-12`）；真实数据 `8`/`4` 前缀 **3** 只（`832317`/`833874`/`833994`，无 `4xxxx`），覆盖 `2020-01-02..2021-11-05`，2020-07-27 精选层复牌首日 `833874` **−30.70%**；**监管事实**：新三板创新层/基础层集合竞价 **+100%/−50%**（2018-01-15 起）→ 精选层 **±30%**（2020-07-27）→ 北交所 **±30%**（2021-11-15）；**掩码影响**：M-A 与全段 30% 均为 **0** 涨停/跌停命中（4380 单元格）→ 正确性只能由事实裁决；**M-A**（规则表增补两段，`infer_board` 契约不动）；**T1**（Layer-1：`tests/` + `filter/limit_rules.py` 行为变更） | **done（2026-11-17，Step 1-10 全过 + U-P040-1 异构终审 pass（GLM-5.3-Flash），批次关闭）**：[RESEARCH_p040](RESEARCH_p040_bse_limit_rule_gap.md)（§3 数据实况 + §4 监管事实含来源 + §5 失败链 + §6 影响面 + §7 M-A~M-G + §8 S1-S7 + §9 C1/C2 + **§14 Step 2 复审 pass：2 P2 + 3 P3**）/ [DESIGN_p040](DESIGN_p040_bse_limit_rule_gap.md)（D1-D4 / I1-I6 / §7 Step 4 复审 pass：1 P2 + 2 P3）/ [IMPL_p040](IMPL_p040_bse_limit_rule_gap.md)（§2 精确规格 + §3 红态 + §4 实测 + §6 Step 6 复审 pass：1 P2 + 1 P3 + §7 Step 9 记录）/ [CHECKLIST_p040](CHECKLIST_p040_bse_limit_rule_gap.md)（**25 项 → 25/25** + §8 Step 10 审计）；**Step 9 实测**：红 `5 failed, 1 passed` → 绿 `6 passed`；门禁 **771 passed** / golden **13·758** / black **123·190** / mypy **103 files 0** / AST **22** / `tests/*.py` **86** / uv 0 / `filter/limit_rules.py` **+7/−4**；**真实数据 D4**：`setup()` 推进到 U-P038-1 `FileNotFoundError`（不再抛 `LimitRuleError`）；**Step 10 ADD 审计 pass**：Phase 0-4 全过、**P1=0**、P2×1（范围外发现 → U-P040-2）、P3×3（O-P040-6 + 2 项口径并列）；**U-P040-1 异构终审 pass（GLM-5.3-Flash ≠ DeepSeek，RULE-5 成立）**：E1 七门禁 + E2 六探针（红态内存复现 5F/1P）+ E3/E4/E5 全过，0 P1/P2 + 1 P3 当轮订正（F-U3-P040-1 条数算术 11→**13**）；见 §3.45.1 / §3.45.2 / §3.45.3 | **P1** |
| **P-041** | **infer_board 号段表补齐（U-P040-2 承接）** | U-P040-2（P-040 Step 10 审计 E4 发现 **P2**）；**Step 1 取证**：真实数据 5,688 列 **294** 只未识别 = `920`×**293** + `302`×**1**，回落 `main`（10%）；E2 实锤 `302132` 2020-08-24 前 max **+10.02%**（0 个 >10.5%）、后 27 个 >10.5% max **+20.04%**；`920` 段收益单元格 7,144/25,208/216,605，>10.5% 分别 525/1,210/7,759，max 100%（新三板集合竞价）；外部事实：`920`=北交所（2023-11-17 启用、2024-04-22 增量、存量前三位改 920）、`302132`=创业板（中航电测 `300114` → 中航成飞 `302132`，2025-02-17）；**掩码翻转 2,755**（920：2,752；302：3）；**M-A**（前缀表增 `302`/`920` + 版本 bump）；**T1**（Layer-1：`tests/` + `filter/limit_rules.py` 行为变更） | **done（2026-11-17，Step 1-10 全过 + U-P041-1 异构终审 pass（GLM-5.3-Flash），批次关闭）**：[RESEARCH_p041](RESEARCH_p041_infer_board_segments.md)（§3 数据实况 + §4 外部事实 + §7 M-A~M-G + §8 S1-S7 + **§14 Step 2 复审 pass：1 P2 + 4 P3**）/ [DESIGN_p041](DESIGN_p041_infer_board_segments.md)（D1-D4 / I1-I7 / §7 Step 4 复审 pass：1 P2 + 2 P3）/ [IMPL_p041](IMPL_p041_infer_board_segments.md)（§2 精确规格 + §3 红态 + §6 Step 6 复审 pass：1 P2 + 2 P3 + §7 Step 9）/ [CHECKLIST_p041](CHECKLIST_p041_infer_board_segments.md)（**30 项 → 30/30**）；**Step 9 实测**：红 `6 failed, 1 passed in 0.73s` → 绿 `7 passed`（+ P-040 `6 passed`）；门禁 **778 passed** / golden **13·765** / black **124·191** / mypy **103 files 0** / AST **22** / `tests/*.py` **87** / uv 0 / `filter/limit_rules.py` **+4/−4**；**真实数据 D4-D6**：`unknown 294→0`、翻转 **2,755**、`setup()` 推进 U-P038-1 `FileNotFoundError`；**Step 10 ADD 审计 pass**：Phase 0-4 全过、**P1=0 / P2=0**、P3×2（非标准标签 → O-P041-5 + 判据范围并列）；**U-P041-1 异构终审 pass（GLM-5.3-Flash ≠ DeepSeek，RULE-5 成立）**：E1 七门禁 + E2 五探针（红态内存复现 6F/1P）+ E3/E4/E5 全过，0 P1/P2 + 1 P3 探针侧披露（F-U3-P041-1）；见 §3.46.1 / §3.46.2 / §3.46.3 | **P2** |
| U-D1(P-011) | golden 全局基线固化（L4 判据） | P-011 U-D1 设计裁决挂起；**硬约束「先改口径、后固 golden」已满足**——复权三口径/掩码/退市均已随 P-012 落地且 RULE-5 复审确认无未归因行为；**T1**（基线固化 + manifest 绑定） | **done（2026-11-10 由 P-013 承接**，见下） | **P2** |
| P-013 | Golden 基线固化（L4 判据落地） | P-011 U-D1 升格；6 条基线（V2/V3 × baseline·cost·mask·delisting）× 分字段容差 × CI 三版本；**T1** | done（2026-11-10，Step 1-10 全通过：四文档 + B1/B2 两批；**626 passed**（609+17）/ black 171 / mypy 0 / 盲区不劣化 / 6 份基线**逐字节可重现**；`tests/golden/*.json` + `scripts/record_golden.py` + `tests/_golden_cases.py` 单一构造器；实施期发现 **F-S9-G1（P1 停牌账目缺陷）** + F-S9-G2~G7） | P2 |
| **P-014** | **V2 停牌路径账目缺陷（P-013 实施期发现）** | 次日开盘路径（`enable_pending_orders=False`）在停牌期重复生成清仓单，恢复日一次性成交 → 负持仓 + 5 项 I2 违规；E2 复现见 [RESEARCH_p014 §4](RESEARCH_p014_suspension_accounting.md)；**症状订正**：原登记「停牌日仍成交」未复现（掩码生效），详见该文 §4.3；**T1** | **done（2026-11-10，Step 1-10）**：三层防线（执行侧持仓夹紧 / 再平衡刷新订单簿 / 次日订单过期）+ 8 项性质测试 + golden **G7**；**635 passed** / black 172 / mypy 0（36）/ 盲区不劣化；G1/G2/G4/G5/G6 基线**数值不变**，G3 行为变更重录（56→55 笔，NAV rel 1.11e-6，理由见 [IMPL §9.3](IMPL_p014_suspension_accounting.md)）；四文档 [RESEARCH](RESEARCH_p014_suspension_accounting.md) / [DESIGN](DESIGN_p014_suspension_accounting.md) / [IMPL](IMPL_p014_suspension_accounting.md) / [CHECKLIST](CHECKLIST_p014_suspension_accounting.md) | **P1** |
| **P-015** | **外部框架对拍校准（U-4 触发 · 单框架打通）** | U-4 触发条件「用户/评审要求第三方框架对照时」由用户 2026-11-10 说明构成——目的=**准确性基准**（验证「准确计算 + 回测机制设计意图落地」），非对外声明一致；用户裁决：① 正式立项 ② 先一个框架打通；**VectorBT↔V3 首例 + 隔离 venv**（vectorbt 1.2.0 依赖 pandas>=3.0.3 / numba>=0.66，与主环境冲突，清华镜像安装）；Backtrader↔V2、Qlib 登记后续（U-P015-1）；**T1**（Layer-1：`scripts/external_benchmark/`） | **done（2026-11-10，Step 1-10）**：四文档 + 规格层/三脚本 + **隔离 venv**（.gitignore 豁免）+ [校准报告](APPENDIX_p015_external_calibration.md)；**29 项恒等式断言 0 失败**（**P-017 口径更正**：含 B5 恒真豁免 1 项 → 28 断言 + 1 豁免登记）（I1 全零残差 / I2c 闭式一般式 2.0e-10 / I3 费用模型一致性 + 缺口 38658.94 登记 / I4 翻转全等 5.8e-11 / I5 阴性对照 −10000.000000 精确命中）；**两处结构性语义差异实锤**（V3 last_pv 规模参考值 vs vbt current-NAV；V3 费用透支现金 vs vbt 部分成交——已写恒等式/缺口）；**635 passed / black 0 / 主环境零污染**；mapping §2.2 获首个实测列；执行序 §3.17；四文档 [RESEARCH](RESEARCH_p015_external_benchmark.md) / [DESIGN](DESIGN_p015_external_benchmark.md) / [IMPL](IMPL_p015_external_benchmark.md) / [CHECKLIST](CHECKLIST_p015_external_benchmark.md) | P2 |
| **P-016** | **P-015 复审 P3 修正（F-R5-P015-1~3 + F-S9-P016-1）** | RULE-5 复审 §9.4 输出 3 项 P3；改动落 `scripts/external_benchmark/`（Layer-1）→ **T1**（判档规则 1 + 规则 3 fail-closed；本仓无 T2 本地先例）；实施前取证新发现 F-S9-P016-1（报告覆盖**已真实发生**，P2） | **done（2026-11-10，Step 1-10）**：三态词表（pass/fail/waiver，豁免不计断言）/ 报告人工章节保护（命中即改写 `.generated.md`）/ `simulate_vbt_spec` rate>0 fail-fast / I2a↔G1 命名映射三处文档注；**重新回填** APPENDIX §1/§3/§4（P-015 会话内已被覆盖为占位）；**18/18**；**28 断言 + 1 豁免，exit 0**；`635 passed` / black 0 / 主环境零污染；发现 P2×1 + P3×1（F-S9-P016-2 复审漏检项，登记）；四文档 [RESEARCH](RESEARCH_p016_p015_review_fixes.md) / [DESIGN](DESIGN_p016_p015_review_fixes.md) / [IMPL](IMPL_p016_p015_review_fixes.md) / [CHECKLIST](CHECKLIST_p016_p015_review_fixes.md) | **P3** |
| **P-017** | **P-016 复审 E4 四项 P3 修正** | P-016 RULE-5 复审 §9.4 E4 输出 4 项 P3（F-R5-P016-1~4）；改动落 `scripts/external_benchmark/verify_p015.py`（Layer-1）→ **T1**（判档规则 1；无 T2 本地先例） | **done（2026-11-10，Step 1-10）**：① PROGRESS §3.17.1 + §1.4 两处「29 项断言」补 P-017 口径注（原句保留，不改冻结读数）；② IMPL_p015 §8.5 占位回填为读数表 + 「T-4 原始读数未保全」声明；③ `_resolve_report_target` 增 `GENERATED_SUFFIX` 命名空间守卫（生成物原地重写，消除 `.generated.generated.md` 级联）；④ CHECKLIST_p016 E-1 计数更正为 12 文件 + B-3 分支精确化。**13/13 ✅**；四分支探针全 PASS；**28 断言 + 1 豁免，exit 0**；`635 passed` / black 0；占位真实残留 0；四文档 [RESEARCH](RESEARCH_p017_p016_review_fixes.md) / [DESIGN](DESIGN_p017_p016_review_fixes.md) / [IMPL](IMPL_p017_p016_review_fixes.md) / [CHECKLIST](CHECKLIST_p017_p016_review_fixes.md) | **P3** |
| **P-018** | **P-017 复审 E4 两项 P3 修正** | P-017 RULE-5 复审 §9.4 E4 输出 F-R5-P017-1（无扩展名目标守卫失效）/ -2（分支 1 覆盖归因失实）；改动落 `scripts/external_benchmark/verify_p015.py`（Layer-1）→ **T1** | **done（2026-11-10，Step 1-10）**：① 守卫改为并判 `path.name` 与 `path.stem`（单行 1:1，零行号位移）——`X.generated` 二次运行不再级联；② IMPL_p017 §6.2 + CHECKLIST_p017 C-4 追加 P-018 更正注（原句保留）+ 探针 ⑥ 真实覆盖分支 1。**10/10 ✅**；8 探针全 PASS；**28 断言 + 1 豁免，exit 0**；`635 passed`（Agg）/ black 5 unchanged；四文档 [RESEARCH](RESEARCH_p018_p017_review_fixes.md) / [DESIGN](DESIGN_p018_p017_review_fixes.md) / [IMPL](IMPL_p018_p017_review_fixes.md) / [CHECKLIST](CHECKLIST_p018_p017_review_fixes.md) | **P3** |
| **P-019** | **报告写入父目录缺失修正（F-R5-P018-1）** | P-018 RULE-5 复审 §9.4 E4 发现：`--report` 父目录不存在时抛未捕获 `FileNotFoundError`（exit 1），且 P-018 探针 ⑥ 声称覆盖该形态（失实）；改动落 `scripts/external_benchmark/verify_p015.py`（Layer-1）→ **T1** | **done（2026-11-10，Step 1-10）**：① `write_report` 增 `target.parent.mkdir(parents=True, exist_ok=True)`（+1 行，`:254/:268/:272` 锚点零位移）——父目录缺失/多级父目录均可写；② IMPL_p018 §6.2 + CHECKLIST_p018 B-3 追加 P-019 更正注（原句保留）+ 真探针。**10/10 ✅**；7 探针全 PASS；**28 断言 + 1 豁免，exit 0**；`635 passed`（Agg）/ black 5 unchanged；四文档 [RESEARCH](RESEARCH_p019_report_parent_dir.md) / [DESIGN](DESIGN_p019_report_parent_dir.md) / [IMPL](IMPL_p019_report_parent_dir.md) / [CHECKLIST](CHECKLIST_p019_report_parent_dir.md) | **P3** |
| U-D2(P-011) | V2 同日收盘模式（跨引擎逐日净值一致） | P-011 U-D2 挂起（倾向不做）；触发=第三方要求 V2/V3 逐日净值一致 | pending（倾向不做） | P3 |
| U-D3(P-011) | trace 采样/保留策略 | P-011 U-D3 挂起；触发=长区间/全市场 trace（体积 > 500 MB） | pending（条件触发） | P3 |
| U-2(P-011) | DSR/PBO 多重检验校正 | P-011 RESEARCH U-2 裁决：S-B 方案挂起至对外发布需求——无 trials log 则 DSR/PBO 无数据可算；触发=对外发布因子结论或建立 trials 记录 | pending（条件触发） | P3 |
| U-P005-1 | Factor_DB DuckDB 存储迁移（条件触发） | [RESEARCH_p005 §5](RESEARCH_p005_factor_db_alignment.md) 四元块；触发 = 首个生产因子库数据集，或单次 `query()` 内存过滤 >1s（可机械测量）；届时优先 DuckDB 直读 Parquet（零导入） | pending（条件触发） | P3 |
| U-P005-2 | Factor_DB 四项实现缺陷（静默覆盖 / csv 孤儿 / str-datetime / 双份存储） | [RESEARCH_p005 P7](RESEARCH_p005_factor_db_alignment.md)；HEAD 复核四项仍在（`database.py` L77-84 / L101-112 / L198-210）；零数据 → 风险未现实化；修复含 4 组红绿测试，`add_factor` 语义变严 | **done（2026-11-12 由 P-022 承接）**：四项全修；缺陷③由「类型漂移」重估为「写后重开崩溃（P1）」；新增 11 项回归测试；**647 passed** | P3 |
| U-P022-1 | `_save_metadata` 原子写（tmp + os.replace） | [RESEARCH_p022 §6](RESEARCH_p022_factor_db_defects.md)；当前为非原子 `open(..., "w")` | pending（条件触发：并发写 / 写中断事故） | P3 |
| U-P022-2 | `get_factor` 返回副本（防调用方污染缓存） | [RESEARCH_p022 P10](RESEARCH_p022_factor_db_defects.md)；当前命中缓存时返回内部 DataFrame | pending（条件触发：缓存污染事故 / 新增写消费方） | P3 |
| U-P022-3 | 非 `ImportError` 写入失败的清理 | [RESEARCH_p022 §6](RESEARCH_p022_factor_db_defects.md)；`ArrowInvalid` 等异常会留下半成品文件 | pending（条件触发：真实引擎异常样本） | P3 |
| U-P022-4 | `overwrite=True` 保留 `created_at` | [RESEARCH_p022 §6](RESEARCH_p022_factor_db_defects.md)；探针证实覆盖会重置创建时间（血缘/审计丢失） | pending（条件触发：按创建时间排序 / 审计需求） | P3 |
| U-P005-4 | Parquet 可选引擎声明（`pyarrow`/`fastparquet`） | [RESEARCH_p005 §5](RESEARCH_p005_factor_db_alignment.md)；当前不声明，README 写明前提 + CSV 回退 | **done（2026-11-12 由 P-021 承接）**：决定**不显式声明**（保持核心依赖最小面）；`ARCHITECTURE §9.2` 写明「未声明；缺失时降级 CSV」；锁内 `pyarrow` 仅经 streamlit（`[web]` extra）传递出现 | P3 |
| U-P005-5 | `uv.lock` 既有漂移（`uv lock --check` 失败） | [RESEARCH_p005 §5](RESEARCH_p005_factor_db_alignment.md)；锁内根包 `metadata.provides-extras` 缺 `web` extra；原估完整重锁 `+1207/−46` 行 | **done（2026-11-12 由 P-021 承接）**：plain `uv lock` 实测 **`+1207/−2`**（既有 pin 全部保留，仅 2 行元数据更新：extras + black specifier）；`--check` exit 1 → 0；120 → 148 包（新增 19） | P3 |
| U-P021-1 | CI 增加 `uv lock --check` 门禁 | [RESEARCH_p021 §6](RESEARCH_p021_dependency_lock_maintenance.md)；CI 当前 `pip install ".[dev]"`，锁不参与安装；本地 `--check` 已归零但不约束提交 | **已合并（2026-11-16，P-028 台账去重）**：与 U-P024-2 同源，统一由后者**单一跟踪**；本行保留历史记录与 RESEARCH_p021 §6 锚点，不再单独触发；**U-P024-2 已于 2026-11-17 由 P-034 落地并关闭（本项随之关闭，见 §3.40）** | P3 |
| U-P021-2 | `numba` 依赖声明 | [RESEARCH_p021 §6](RESEARCH_p021_dependency_lock_maintenance.md)；未声明；缺失时降级 `py_func`；CI 无 JIT 覆盖（与 U-008 同源） | pending（条件触发：CI 需覆盖 JIT 或出现性能回归） | P3 |
| U-P021-3 | 锁升级节奏 | [RESEARCH_p021 §6](RESEARCH_p021_dependency_lock_maintenance.md)；本批只补缺不升级（plain `uv lock`），既有 pin 保持 2026 年旧值 | pending（条件触发：安全通告 / 显式升级需求） | P3 |
| U-P023-1 | `run()` 逐日 `except Exception: continue` 的 retry 语义 | [RESEARCH_p023 §6](RESEARCH_p023_quality_guardrails.md)；P-007 RESEARCH A26 已登记 `Catch Generic` 反模式 | **done（2026-11-13 由 P-025 承接并完成）**：触发条件经 P-025 Step 1 取证改判为**已成立**（探针 B2：`min_variance` + `cov_lookback=60` → 0 成交 / sharpe 0.0 / 零诊断）；P-025 落地三处统一采集 + `run_diagnostics` + `day_error_mode` 三态 + D7-O2 setup 预检，探针 B2 现由 setup 直接拦截，详见 [CHECKLIST_p025](CHECKLIST_p025_daily_loop_exception_semantics.md) | P3 |
| U-P025-1 | `EventLog` 接入引擎作为统一事件通道 | 原条件「`run_diagnostics` 已落地**且有第二个消费方**」；**E3 复核第二消费方未出现**（web/scripts/batch 全仓 0 处 EventLog 读取，`01_Overview.py:114` 仅列组件名）→ **触发条件已改写为「路线图批次触发」**（总纲 §5 已排期 P-043，P-042 为前置；用户 2026-11-18 指令即立项依据）；P3 边界保留（不建 Redis / 微服务 / WS） | **done（2026-11-18 由 P-043 承接并关闭）**：`IEventBus` + `EventType` + `replay` + 引擎 6 发射点 + `event_log_path` 开关；**803 passed** / CI `44248955777` 全绿；批次关闭见 §3.49.10 | P3 |
| U-P025-2 | `EngineV3Vector` 是否需要同形诊断 | V3 出现「静默空结果」实例 | pending（条件触发；V3 单次向量求值无日循环） | P3 |
| U-P025-3 | 其余 22 处 `except Exception` 治理 | 其中任一处产生可复现的静默错误 | **done（2026-11-13，P-025 + P-026 两批收口）**：22 处逐点裁决 D10 显形 / K8 保留（有理由零改动）/ 排除 4（非静默），见 [RESEARCH_p026 §5](RESEARCH_p026_silent_exception_governance.md)；ADD 审计 A+ | P3 |
| U-P025-4 | 优化失败时退化为等权（而非跳过调仓） | — | **已裁决不做**：静默降级会掩盖配置错误（正是 F-D3-P025-1 的成因） | P3 |
| U-P025-5 | `ExceptionGroup`（raise 模式）与 3.10 分支实现 | DESIGN 阶段确认最低版本 3.10 | **done**：3.11+ `getattr(builtins,"ExceptionGroup")` / 3.10 `RuntimeError`；T7 版本分支断言 + CI 3.10 job 覆盖 | P3 |
| U-P025-6 | 末日重复快照治理（`_force_liquidation` 末日二次 `update_market_values`） | 需要精确交易日数统计 / golden 有意重录 | pending（本批不动；A3 复跑 21 快照 / 20 去重日，golden 依赖该形态） | P3 |
| U-P026-1 | `EventLog` 写盘失败是否 fail-fast 或重试 | [RESEARCH_p026 §7](RESEARCH_p026_silent_exception_governance.md)；触发：审计完整性成为合规要求，或出现写盘断裂真实案例 | pending（倾向不 fail-fast 保可用性；P-026 已落地 `write_failures` 计量） | P3 |
| U-P026-2 | `global_contagion` 是否需独立 `degraded` 字段（而非日志 + `degraded_components`） | [RESEARCH_p026 §7](RESEARCH_p026_silent_exception_governance.md)；触发：消费方（web 面板 / 报告）需区分「计算失败」与「结果为空」 | pending（P-026 已加 `degraded_components`，字段粒度待消费方需求） | P3 |
| U-P026-3 | core 外 22 处静默捕获后续分批 | [RESEARCH_p026 §7](RESEARCH_p026_silent_exception_governance.md)；触发：任一模块出现可复现静默错误实例；HEAD `e6caafd` 复核构成吻合（`agents/` 11 / `filter/` 5 / `scripts/` 2 / `batch_backtest/` 2 / `strategy_evaluation/` 1 / `cli.py` 1） | **done（2026-11-15 转入 P-027）**：Step 1 取证触发成立（C 类 2 处 E2 复现）；U-P024-4 **不可合并**（pandas 2.2.3，`mypy filter` 0 error） | P3 |
| U-P026-4 | listener 类隔离容错是否需限流 / 告警 | [RESEARCH_p026 §7](RESEARCH_p026_silent_exception_governance.md)；触发：listener 频繁抛错导致日志刷屏 | pending（倾向不做，K 类保持） | P3 |
| U-P026-5 | 是否引入跨模块统一采集器（替代 sink 注入） | [RESEARCH_p026 §7](RESEARCH_p026_silent_exception_governance.md)；触发：出现第三个需要 sink 注入的模块 | pending（本批沿用 sink 注入，不建全局） | P3 |
| U-P026-6 | `EventLog.read()` 内层窄类型跳坏行是否纳入计量 | [RESEARCH_p026 §7](RESEARCH_p026_silent_exception_governance.md)；不在 `except Exception` 口径内 | **done（2026-11-13 由 P-026 顺带收口）**：`stats().skipped_lines` 已计量，CHECKLIST D1（构造期坏行 = 1）/ D3（read 1 有效 + 1 截断 ≥ 1）实测 | P3 |
| U-P027-1 | `agents/` 8 处同类静默路径（bare `except: pass` ×4 / 窄类型 `KeyError` `continue`·`return` ×3 / `LinAlgError` 静默伪逆 ×1） | [CHECKLIST_p027 §12.6](CHECKLIST_p027_silent_exception_governance_phase3.md)（Step 10 E4 AST 扫描，97 文件 21 项中 8 项落 `agents/`，不在 22 处 `except Exception` 口径内）；触发：任一处在实际运行中被复现为可观测错误，或发起「静默失败治理第四批」 | **done（2026-11-16 由 P-029 承接并完成）**：Step 1 E2 **8/8 复现**；Step 9 三批落地 **9 计量**（8 站点 + S3b `else`）；Step 10 异构终审 **99/A**；盲区扫描 `agents/` silent **9 → 1**（唯一残留 `research_team_v2.py:27` 显式 import 降级）；门禁 **722 passed**，批次关闭——见 [CHECKLIST_p029 §11](CHECKLIST_p029_silent_exception_governance_phase4.md) | P3 |
| U-P029-2 | `StrategyEngine` 次日订单簿的时序语义（`_next_day_orders` 无过期 / 无再平衡撤销 / 无卖量夹紧） | [IMPL_p029 §7](IMPL_p029_silent_exception_governance_phase4.md)；P-029 仅补计量（S6/S7），按「`return` 语义零变更」纪律未改重试与陈旧单行为；对照 `core/engine_v2.py` 的 P-014 三层防线（`_clamp_sell_quantity` L671 / `_cancel_next_day_orders` L690 / `is_expired`）**均未下沉**至 `agents/` | **done（2026-11-16 由 P-031 承接并关闭）**：四项缺陷全部修复（R2/R4 **P1** + R1/R3 **P2**）+ 中性空头腿显式降级；P-014 三层防线下沉 `agents/`；**722 → 731 passed** / golden 13 零重录；批次归档见 [SUMMARY_p031](SUMMARY_p031_strategy_engine_order_accounting.md) | P3 |
| U-P023-2 | `--check-untyped-defs` 是否纳入门禁 | [RESEARCH_p023 §6](RESEARCH_p023_quality_guardrails.md)；原倾向「不纳入」 | **done（2026-11-12 由 P-024 承接）**：CI 与 adapter 双侧统一纳入，残差 0 | P3 |
| U-P023-3 | 零交易日回测的合法形态 | [RESEARCH_p023 §6](RESEARCH_p023_quality_guardrails.md)；`_generate_results` 空快照守卫已统一 fail-fast（不区分原因） | pending（条件触发：真实数据出现空交易日集） | P3 |
| U-P023-4 | `EngineV3Vector` 信号路径 | [RESEARCH_p023 §6](RESEARCH_p023_quality_guardrails.md)；P-024 取证：无因子时 `_precompute_signals` 用收盘价动量回填（非 `None`）+ `run()` 有 `dl is None` 守卫 → 无同形缺陷 | **done（2026-11-12 由 P-024 承接）**：[RESEARCH_p024 P12](RESEARCH_p024_ci_gate_alignment.md) | P3 |
| U-P024-1 | mypy 版本上限（`mypy>=1.5.0` 无上限） | [RESEARCH_p024 §6](RESEARCH_p024_ci_gate_alignment.md)；CI 三版本各自回溯解析 | **done（2026-11-17 由 P-036 B0 承接）**：`mypy>=1.5.0` → **`mypy~=2.4.1`**（`>=2.4.1,<2.5`，patch 系列）；`uv lock` mypy 2.1.0 → **2.4.1**（+`ast-serialize`/`librt` 传递升级，+240/−163）；本地主环境同步 2.4.1；`uv lock --check` **exit 0**；门禁 `mypy core` **0 errors / 37 files**（`mypy filter` 直检 **21** 证明 override 仍是绿的唯一原因）；black 121 / pytest 760 持平。历史：**2026-11-12 注记（P-024）**：Step 9 一度判为「已触发」并提交 `745e2b7` 钉 `~=2.1.0`，经 X1-X4 隔离实验证伪——差异实为 **pandas 3.1.1 类型桩**；钉版已撤回，本项维持 pending。**2026-11-16 注记（P-028 台账去重）**：P-027 收口环境实测 **mypy 2.1.0**（`>=1.5.0` 无上限仍成立）、pandas **2.2.3**、numba 已安装但 `pyproject` 未声明（U-P021-2 维持）；门禁绿，维持「不钉」；**2026-11-17 注记（P-036 Step 1）**：CI 实际装 **mypy 2.4.1**，与 2.1.0 在同一配置下对 `core` 读数不同（**21 vs 0**），实证「不钉版本 → 门禁读数随 CI 解析漂移」；倾向由「不钉」改判为**钉上界**（U-P036-1），待 P-036 DESIGN 裁决。**2026-11-17 注记（P-036 Step 2 异构复审 F-S2-P036-2）**：上述「21 vs 0」对照混杂环境闭包变量——控变量实验（r1/r2 四象限）证实**干净缓存下 2.1.0 与 2.4.1 均渗入 filter 21 条**，版本非渗入变量；主环境「0」为未归因站点现象（O-P036-5）；钉版决策保留、理由改写（见上 done 记录） | P3 |
| U-P024-2 | CI 增加 `uv lock --check` 门禁（**承接 U-P021-1，单一跟踪源**） | [RESEARCH_p024 §6](RESEARCH_p024_ci_gate_alignment.md)；U-P021-1 同源事项已于 2026-11-16（P-028）并入本行 | **done（2026-11-17 由 P-034 承接）**：独立 `lock-check` job（`astral-sh/setup-uv@v10.3.3` + `version: "0.11.14"` + `uv lock --check`，独立 step、禁 `\|\| true`、无 `continue-on-error`）；C4 实证门禁可红（临时改 numpy 约束 → exit 1）；自首跑 `43923154391` 起每个 CI run 的该 job 全部 success（P-034 阶梯 14 run + SUMMARY_p034 2 run）；`ARCHITECTURE §9.2` 同步订正 | P3 |
| U-P024-3 | mypy 检查面扩展（`cli.py`/`agents`/`web`/`scripts`） | [RESEARCH_p024 §6](RESEARCH_p024_ci_gate_alignment.md)；本批只对齐口径，target 仍为 `core` | **done（2026-11-17 由 P-036 承接并关闭，Step 1 取证 → Step 9 落地）**：CI 等价口径实测 **129 errors / 25 files**（filter 豁免则 108；`agents` 94 占 73%）——见 [RESEARCH_p036](RESEARCH_p036_mypy_check_surface_expansion.md) 与 §3.41.1。**2026-11-17 更正（P-036 Step 4 异构复审 F-S4-P036-4）**：上述 129 为复刻 venv numpy 漂移到 2.5.5 的假口径——钉 `numpy==2.4.6` 重放 = **131 errors / 25 files**，真 CI 口径 = 本地 = 131（双口径收敛）；三批边界 B1 14 / B2 96 / B3 21，见 §3.41.5。**2026-11-17 关闭（P-036 Step 9）**：mypy target `core` → **10 面**（`core agents filter scripts batch_backtest strategy_evaluation cli.py order_strategy web factor_library`），CI + adapter 双载体同步，三版本 leg 0 error（run `44029888652`）；见 §3.41.10-§3.41.13 | P3 |
| U-P024-4 | `filter/` 在 pandas 3.x 下的 21 errors | [RESEARCH_p024 §6](RESEARCH_p024_ci_gate_alignment.md)；CI 依赖集（pandas 3.1.1）实测 21 errors / 7 files（`universe_filter_clean.py` 13）；本批以 `filter.* ignore_errors` 声明越界 | **done（2026-11-17 由 P-036 Step 9 B3 承接并关闭）**：**2026-11-17 前提更正（P-036 Step 1）**：21 errors **与 pandas 版本无关**——pandas 2.2.3 与 3.1.1 均无 `py.typed`（`dev` extras 无 `pandas-stubs`），`mypy filter` 在本地 2.1.0 下同为 21 errors / 7 files；真实成因是 filter 自身的 21 条代码级类型错误（非类型桩）。**2026-11-17 注记（P-036 Step 2 强化）**：三环境直检（2.1.0/2.4.1 × pandas 2.2.3/3.1.1）**恒 21 errors / 7 files**——与 mypy 版本、pandas 版本、环境闭包全部无关；且干净缓存下 2.1.0 与 2.4.1 的 `core` 构建**均渗入**该 21 条（Step 1 原「2.4.x follow 行为」表述更正），见 [RESEARCH_p036](RESEARCH_p036_mypy_check_surface_expansion.md) R1'/R2'。**2026-11-17 关闭（P-036 Step 9 B3）**：21 条全部按代码级修复（13 mask/var-annotated + 返回注解 ×4 + 工厂 dict ×4 + 其余），`mypy filter`（无 override ini）`Success: no issues found in 10 source files`，`pyproject.toml` override 块整块删除且 `mypy core` 仍 0（run `44029888652` 三版本 leg 全绿） | P3 |
| U-P036-5 | 主环境 `core` 构建（filter 被 follow）恒 0 错误 vs 同环境 `filter` 直检恒 21——机制未归因 | [RESEARCH_p036 §5 R1'](RESEARCH_p036_mypy_check_surface_expansion.md) O-P036-5；site-packages 劫持 / 缓存复用 / MYPY_CACHE_DIR 已排除（verbose 证实解析本地文件）；该现象使「本地 0 / CI 渗入 21」假象维持自 P-024 以来全部时间，是两次误诊（pandas 桩、mypy 版本）的共同土壤 | pending（条件触发：mypy 版本升级 / 需要本地无 override 取证口径时深入排查；门禁语义不受影响——CI 走仓库 config 且无缓存残留） | P3 |
| U-P036-1 | mypy 版本上界（围堵门禁读数随 CI 解析漂移） | [RESEARCH_p036 §8](RESEARCH_p036_mypy_check_surface_expansion.md) 四元块；~~R1 实证 2.1.0 下 `core` = 0、2.4.1 下 = 21~~（**Step 2 更正**：该对照混杂环境闭包变量，见 R1'——干净缓存下两版本均渗入 21 条） | **done（2026-11-17，P-036 B0）**：`mypy>=1.5.0` → **`mypy~=2.4.1`**；锁与本地同步 2.4.1；`uv lock --check` exit 0；门禁 0 errors 持平，见 [RESEARCH_p036 §11](RESEARCH_p036_mypy_check_surface_expansion.md)；**理由经 Step 2 改写**为「锁 / CI / 本地三方一致 + 可复现性」（F-S2-P036-2） | P3 |
| U-P036-2 | `filter.* ignore_errors` 是否移除（21 条真实类型错误） | [RESEARCH_p036 §8](RESEARCH_p036_mypy_check_surface_expansion.md)；B0 已更正 override 注释归因 | **done（2026-11-17，P-036 Step 9 B3）**：三条件顺序执行——无 override ini `mypy filter` = 0 → 删 `pyproject.toml` L116-123 整块 → `mypy core` 仍 0（37 files）；`Grep "filter\.\*"` = 0；见 §3.41.12 | P3 |
| U-P036-3 | 50 条 `union-attr` 是否全部真修（而非 `assert`/`cast` 掩盖） | [RESEARCH_p036 §8](RESEARCH_p036_mypy_check_surface_expansion.md)；样本含 `agent_framework.py` 6 处 `DataManager \| None → .get_adj_price` | **done（2026-11-17，P-036 Step 9 B2）**：96 条按文件簇逐条定性并修复——45 条 union-attr 中仅 U-a 型（构造期已赋值 / setup 后赋值）用 `assert` 收窄（cli.py 1 / agent_framework 6 / style_drift 1 / multi_strategy 1 / strategies 3），其余均为根因收窄（guru_data 25 条一处消）或真缺陷修复（**C2** `tracker.cash` 静默影子属性 → `_cash`，F-S9-P036-4）；`agent_framework` / `multi_strategy_engine` 的 `DataManager | None` 6 处 assert 均能指出现有运行期前提（U-a）；见 §3.41.11 | P3 |
| U-P036-4 | `tools/` / `examples/` / `demo/` / `memory/` 是否纳入类型门禁 | [RESEARCH_p036 §8](RESEARCH_p036_mypy_check_surface_expansion.md)；本批未测（显式未覆盖项） | **done（2026-11-17 由 P-037 承接并关闭）**：题干收窄——`demo/` 与 `memory/` **零 `.py` 文件**（mypy exit 2），实际范围 = `tools`（5 条）+ `examples`（14 条）；19/20 条全修，mypy target 10 → **12 面**（`tools examples`），三口径 0（103 files），CI run `44046313784` 四 job 全绿；见 [CHECKLIST_p037](CHECKLIST_p037_type_gate_boundary.md) | P3 |
| U-P037-1 | U-P036-4 题干中 `demo/` / `memory/` 两目录的性质 | [RESEARCH_p037 §2.3](RESEARCH_p037_type_gate_boundary.md)；两目录零 `.py` 文件（mypy exit 2），非 Python 目录 | **done（2026-11-17，随 P-037 关闭）**：题干正式收窄为 `tools` + `examples`；U-P036-4 已在 done 记录中写明收窄依据 | P3 |
| U-P037-2 | `examples/` 陈旧 API 用法的运行期面（类型通过 ≠ 可运行） | [RESEARCH_p037 §7 R-P037-2 / O-P037-1](RESEARCH_p037_type_gate_boundary.md)；本批只修 C1 可构造性，未验证端到端（依赖 `data/` / `gurus/` 真实数据） | **done（2026-11-17，由 P-038 取证并关闭）**：7 脚本实跑矩阵 **1 PASS / 6 FAIL**——`demo.py` 完整跑通（200×500 合成数据、1137 笔交易、报告+图表）；根因 = ① 5 个真实数据脚本 `UTR_turnover_new.pkl` 路径错配（实文件在 `E:\Ashare_data\price_volume_factors\`，脚本指向 `market_data\`）② `full_backtest_demo.py` 缺 `sys.path` 注入（唯一一个），L32 `ModuleNotFoundError: core.config`；附带发现 **`core/data.py:302` `.loc` 严格索引致 adj_factor 加载失败 → 涨跌停过滤静默跳过**（新登记 U-P038-2）；见 §3.43 | P3 |
| U-P038-1 | `examples/` 数据契约与入口结构陈旧（5 处因子路径错配 + 1 处缺 `sys.path` + 3 处辅助文件名错配） | P-038 实跑取证（§3.43）：① `UTR_turnover_new.pkl` 实存于 `E:\Ashare_data\price_volume_factors\`（3.7 MB），5 脚本均指向 `market_data\`；② `full_backtest_demo.py` 是 7 脚本中唯一无 `sys.path.insert` 者；③ 辅助文件默认名 `suspend.pkl`/`industry.pkl`/`st.pkl` 而实际数据为 `stock_suspend.pkl`/`stock_ind.pkl`；④ `market_data/universe/{list_date,delist}.csv` 缺失 → survivorship 降级 uncorrected | pending（条件触发：需恢复 README Quick Start 可运行性时；修法含参数化 data_dir + 统一 sys.path + 文件名映射） | P2 |
| U-P038-2 | `DataManager._load_price_data` 用 `.loc` 严格索引 → `adj_factor` 日期覆盖不全时整体加载失败，涨跌停过滤静默降级 | [core/data.py:302](file:///f:/Coding/Factor_Trading_v3.0/core/data.py)（同文件 L437/L446 注释明示「使用 reindex 更安全，避免 KeyError」，`_load_price_data` 未遵循）；E2 探针：`stock_adj.pkl` index **1394** 行（object/str，2020-01-02~2026-01-30），交易窗口 **1460** 日，**80 日缺失**（首个 `2020-02-03`）→ `.loc` KeyError → `UniverseFilter._build_limit_masks` 捕获后返回全 True 掩码（**涨跌停日可成交，回测语义失真**） | **done（2026-11-17，由 P-039 修复）**：`adj_factor` 独走三段式 `reindex(data.index.union(window)) → ffill → reindex(window)`（其余四 kind 保持 `.loc`）；真实数据探针 adj `(1460, 5688)` 零缺口 / 全 NaN 行 0 / 「adj 缺且 close 有值」403,853 → **0**；新增 5 用例（红 `2 failed, 3 passed` → 绿 `5 passed`）；门禁 765 / golden 13 / black 122·189 / mypy 103 files 0 / AST 22；见 §3.44.1 |
| U-P039-1 | `stock_adj.pkl` 上游 **81 日**缺失的成因 | [RESEARCH_p039 §2](RESEARCH_p039_adj_factor_coverage.md)：adj 1394 行 vs close 1475 行，缺 81 日随机分散（非连续截断段）；列覆盖无缺；导出脚本未取证 | pending（条件触发：重导 adj 数据或排查上游导出脚本时） | P3 |
| U-P039-2 | `adj_factor` 列维度同型严格索引 | [RESEARCH_p039 §9](RESEARCH_p039_adj_factor_coverage.md)：`_load_price_data` 末段 `data = data[self._stock_codes]` 同为严格索引；当前真实数据 adj 列 ⊃ close 列（缺列 0）→ 未触发 | pending（条件触发：真实数据 adj 出现缺列 / 新增股票代码） | P3 |
| U-P039-3 | P-039 的 RULE-5 异构终审预留 | RULE-5：作者与 Step 2/4/6/8 复审均自报 DeepSeek-V4.1-Flash（同源，四轮异构未成立） | **done（2026-11-17，由 GLM-5.3-Flash 承接）**：异构终审五项全过（E1 七项门禁独立复跑 / E2 真实数据探针含 81/80 口径精确核算（窗口起点前缺 1 日 2020-01-10）与 U-P039-4 根因逐字复现 / E3 静态读码绑 `7d96547` / E4 盲区扫描 / E5 无推测）+ 0 P1/P2 + 2 P3 当轮处置（F-U3-P039-1 头部状态行 / F-U3-P039-2 口径归因日订正 2020-01-02→2020-01-10）+ 探针两处自纠披露，见 [CHECKLIST_p039 §9](CHECKLIST_p039_adj_factor_coverage.md) 与 §3.44.3 | P3 |
| U-P039-4 | `infer_board` 无日期维度：`8`/`4` 前缀在 2021-11-15 前被判 `bse` → `LimitRuleError` 致 `setup()` 崩溃 | [IMPL_p039 §9.3](IMPL_p039_adj_factor_coverage.md)：真实数据 `LimitRuleError: board=bse, is_st=False, date=2020-01-23`；[filter/limit_rules.py:86-87](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L86-L87) 仅按前缀判板，`RULES` 的 bse 行 `effective_from=2021-11-15`；[universe_filter_clean.py:220](file:///f:/Coding/Factor_Trading_v3.0/filter/universe_filter_clean.py#L220) 的 `build_limit_prices` 在 try **之外**；真实数据 bse 前缀 **3** 只（`832317`/`833874`/`833994`）自 2020-01-23 即有价 | **done（2026-11-17，由 P-040 修复）**：bse 段 2 → 4 条（`2018-01-15..2020-07-27` +100%/−50%；`2020-07-27..None` ±30%）+ `RULESET_VERSION` → `cn_a_2026_11`；真实数据 `setup()` 推进到 U-P038-1 `FileNotFoundError`；新增 6 用例（红 `5 failed, 1 passed` → 绿 `6 passed`）；门禁 771 / golden 13 / black 123·190 / mypy 103 files 0 / AST 22；见 §3.45.1 | **P1** |
| U-P040-1 | P-040 的 RULE-5 异构终审预留 | RULE-5：作者与 Step 2/4/6/8/10 复审均自报 DeepSeek-V4.1-Flash（同源，五轮异构未成立） | **done（2026-11-17，由 GLM-5.3-Flash 承接，异构成立）**：终审五项全过（E1 七门禁独立复跑全中 / E2 六探针含红态内存复现 5F/1P、真实数据 1460/436/复牌收益三值、U-P040-2 量化逐位吻合（2752 误判差）、setup 推进 U-P038-1、复牌首日 NaN 对抗探针 / E3 静态读码绑 `5adab76` / E4 盲区扫描 / E5 无推测）+ **0 P1/P2 + 1 P3 当轮订正**（F-U3-P040-1：DESIGN §6/§7.1「11→**15**（+4）」算术错误 → 实测 11→**13**，两处订正）；**批次 P-040 关闭**，见 [CHECKLIST_p040 §9](CHECKLIST_p040_bse_limit_rule_gap.md) 与 §3.45.3 | P3 |
| U-P040-2 | `infer_board` 号段表陈旧：`920`（北交所新号段 **293** 只）/ `302`（创业板新号段 **1** 只）回落 `main` → 涨跌停比例错误（静默、不崩溃） | P-040 Step 10 审计 E2/E4 发现（[CHECKLIST_p040 §8.2](CHECKLIST_p040_bse_limit_rule_gap.md)）：真实数据 5,688 列 **294** 只未识别；E2 实锤 `302132` 连续 +20.00% 收盘（主板不可能）、`920` 段 9,494 个 `\|ret\|>10.5%` 单元格（最高 100%）；掩码量化 920 按 main 涨停 **2,072**/跌停 **1,163** vs 按 bse **319/164** → 约 **2,752** 单元格误判，`302132` 3 处误判 | **done（2026-11-17，由 P-041 修复）**：`infer_board` gem 增 `302`、bse 增 `920`；`RULESET_VERSION` → `cn_a_2026_11b`；真实数据 `unknown_board_count` **294 → 0**，掩码翻转 **2,755**（920：2,752；302132：3）；新增 7 用例（红 `6 failed, 1 passed` → 绿 `7 passed`）；门禁 778 / golden 13 / black 124·191 / mypy 103 files 0 / AST 22；见 §3.46.1 | **P2** |
| O-P040-1 | 新三板做市交易「不设涨跌幅」无法从代码前缀/行情区分 | [RESEARCH_p040 §3.3/§10](RESEARCH_p040_bse_limit_rule_gap.md)；统一按集合竞价上界（+100/−50），数据实测无 >100% 日收益 | 观察（不立项） | P3 |
| O-P040-2 | 精选层/北交所「成交首日不设涨跌幅」依赖快照或前收 NaN | 本数据 3 只均停牌至 2020-07-27，前收 NaN 天然覆盖；若未来数据连续，需 `list_date` 扩展语义 | 观察（不立项） | P3 |
| O-P040-3 | `4xxxx` 老三板（退市股）与 `8xxxx` 新三板共用前缀判定 | 当前数据无 `4xxxx`；若引入需独立取证 | 观察（不立项） | P3 |
| O-P040-4 | 数据中无 `8`/`4` 代码在 2021-11-15 后交易 → 北交所期规则未被数据行使 | M-A 将精选层与北交所合并为同一 ±30% 段；规则保留以备未来数据 | 观察（不立项） | P3 |
| O-P040-5 | `_RULE_INDEX`（limit_rules.py L75-78）构建后从未被读取 | P-012 遗留死代码；本批不动（避免扩做） | 观察（不立项） | P3 |
| O-P040-6 | `2018-01-15` 含端点无 CI 断言（P-040 Step 10 F-S10-P040-1） | V4 仅测 `2018-01-12` fail-fast、V1 测段内 `2020-07-26`；E2 已运行期证实端点正确；若未来改 `2018-01-16` 6 用例仍绿 | 观察（测试加固，不阻断；下次触及该测试文件时补一行端点断言） | P3 |
| U-P041-1 | P-041 的 RULE-5 异构终审预留 | RULE-5：作者与 Step 2/4/6/8/10 复审均自报 DeepSeek-V4.1-Flash（同源，异构未成立） | **done（2026-11-17，由 GLM-5.3-Flash 承接，异构成立）**：终审五项全过（E1 七门禁独立复跑全中（778/13·765/124·191/103 files 0/AST 22/87/uv 0）/ E2 五探针含红态内存复现 **6F/1P**、边界负例、真实数据量化逐位吻合（翻转 2,755、覆盖 5,222,448×0）、引擎探针、**全新进程 unknown=0** / E3 静态读码绑 `0196e24` / E4 盲区扫描 0 缺陷（旧版本字面量 0 命中、五源复核、计数链全对、CI 双 run 四 job success）/ E5 无推测）+ **0 P1/P2 + 1 P3 探针侧披露**（F-U3-P041-1：终审探针首跑 unknown=4 为内存补丁自染，全新进程复核 unknown=0 确证）；**批次 P-041 关闭**，见 [CHECKLIST_p041 §9](CHECKLIST_p041_infer_board_segments.md) 与 §3.46.3 | P3 |
| O-P041-1 | `920`/`8`/`4` 的制度期是**逐股**的（转板/上市时点不同），bse 四段日历分段为近似 | [RESEARCH_p041 §3.4/§3.5](RESEARCH_p041_infer_board_segments.md)：中间带 279 单元格（收盘口径上界）未逐股归因；`list_date_df.pkl` 仅 `list_date` 单列、`universe/` 缺失 → 无转板日数据 | 观察（不立项；需新数据源时另立） | P3 |
| O-P041-2 | `302` 号段当前仅 1 只（`302132`） | 号段归属按创业板规则成立；未来是否有更多 302 代码待观察 | 观察（不立项） | P3 |
| O-P041-3 | 新号段（920 第四位递进、其他交易所新段）无机械发现机制 | 本次即由 `unknown_board_count()` + E4 全列前缀扫描发现；该计数是唯一信号 | 观察（保留告警与计数） | P3 |
| O-P041-4 | `8`/`4` 旧段与 `920` 新段并存 | 数据中 `8`/`4` 仅 3 只、`920` 293 只，无重叠代码；存量切换已完成 | 观察（旧段数据为历史残留） | P3 |
| O-P041-5 | 辅助数据含 2 个非标准标签：`list_date_df.pkl` 索引 `TS0018`、`stock_name.pkl` 列 `T00018`（P-041 Step 10 E4） | 二者不在 `close`/`adj`/`return` 价格矩阵；运行期 `stock_codes` 取自 `close` → 零影响；若未来以 `list_date` 全索引建池，各计 1 个 unknown | 观察（数据导出工件，不立项） | P3 |
| O-P039-1 | `open/high/low` 与 `close` 同源导出 | 四种 kind 日期集合两两差集 **0** → 同源导出；`adj` 独立导出故缺日 | 观察（不立项） | P3 |
| O-P039-2 | `adj_factor` property 不自动加载 basic data | `_trade_dates is None` 时跳过日期对齐（直接返回原始文件）；与 `close` 同型属既有契约，测试须先访问 `trade_dates` | 观察（不立项） | P3 |
| U-P037-3 | P-037 的 RULE-5 异构终审预留 | 作者 = DeepSeek-V4.1-Flash；Step 2 复审自报 `UNKNOWN`、Step 4/6/8/10 自报 DeepSeek 同源 → **五轮异构均未证实** | **done（2026-11-17，由 GLM-5.3-Flash 承接）**：异构终审五项全过（E1 锚点 / E2 机械面 12 文件 +34/−24 逐项吻合 / E3 六门禁 mypy 103 files 0·pytest 760·golden 13·black 121·AST 22·uv exit 0 / E4 四探针独立编写含 C1 负探针 TypeError 实锤 / E5 F-S10 四项到位）+ F-U3-P037-1 一项 P3 当轮精化（「21 字段」口径 = 21 显式映射 / 目标类实有 23 字段），见 [CHECKLIST_p037 §12](CHECKLIST_p037_type_gate_boundary.md) 与 §3.42.3 | P3 |
| F-R5-P005-2 | ARCHITECTURE 图表幻觉残留（`Price数据/Macro/News/Alternative`） | P-005 RULE-5 §9.5；`Grep -i duckdb` 词元法对不含该词元的幻觉不可见 | **done（2026-11-11 由 P-020 承接）** | P3 |
| P-006 | ADR-016 补录或引用修正 | `__init__.py:3@1058cbb`、`core/__init__.py:3@1058cbb`、`pyproject.toml:79@1058cbb` 引用 ADR-016；`docs/DECISIONS.md` 当前仅 ADR-001~013；**T3**（纯文档一致性，零代码） | done（2026-11-09，T3 轻批：DECISIONS.md 补录 ADR-016（TD-1.2 轻量子包化，实施提交 `2848331`；ADR-014/015 编号跳空已注明）；三处代码引用保留；U-002 关闭） | P3 |
| P-007 | mypy 基线清理（`core` 168 errors / 20 files） | `python312 -m mypy --explicit-package-bases core`（E1，2026-11-04）；`mypy-check` 门禁当前预期 fail | done（2026-11-09 **层 A**：16 个非引擎文件 **26 → 0**；mypy **119 → 93**；修复 **4 处真实缺陷**（A-1 `remove_monitor` NameError / A-2 `analyze_market_contagion` AttributeError / A-3 `create_trigger` TypeError / A-4 `_load_auxiliary_data` 重复定义）+ 4 处 B 类防御；新增 3 项 smoke（507 → 510 passed）；`e0247ce`）。**2026-11-10 层 B 完成**：引擎三件套 `93 → 0`（engine_v2 54 / engine_v3_vector 26 / factory 13）+ 盲区口径 **102 → 8**（engine_v2 6 / data_v3 2，Q3=A 未打开）；协议真实化（`get_snapshots -> list[PortfolioSnapshot]`、`ITradeLog` 最小协议 + `trade_log` 只读 property）；2 项行为变更（空因子 fail-fast、`_generate_results` 未 setup 守卫）；新增 2 项 smoke（**514 → 516 passed**）；`mypy-check` 门禁 verdict=pass(0)，**U-006 按 Q4=B 保持挂起**，下一批次重评；主提交 `05af52f`，远端 CI run `42666962752` 三 job `509 passed, 1 skipped`） | P3 |
| P-008 | P0 环境规范化：U-001 + U-005 | 默认后端全量 `1 failed, 508 passed`，栈 `engine_v2 → analytics.generate_report → plt.figure → _backend_tk → tk.Tk`；默认 `python`=Anaconda 3.13.5 缺 `cvxpy`；CI 已存在 `.github/workflows/tests.yml`（未设 `MPLBACKEND`）；**T1**（Layer-1：`.github/workflows/` + README） | done（2026-11-05，Step 1-10 全通过；`06e9e11`；本地 U-001 达成、远端红为既有环境缺失见 P-009） | P1 |
| P-009 | CI 测试环境依赖缺失（远端红基线根因） | run `41970636863` @ `06e9e11`：3.10 `14 failed, 477 passed, 18 errors`。① `data/test_ashare/close.pkl` 被 `.gitignore:62`（`data/`）忽略 → **9 failed + 18 errors**（27 项数据测试）；② `tests/test_distillation_isolation.py:255-327` 硬编码 `F:\Coding\Factor_Trading_v3.0\gurus`（E3 @`06e9e11`）→ 4 failed；③ `numba` 不在 `pyproject.toml`（E1 `Select-String` 0 命中）→ 1 failed。历史 `df652f9` / `116426e` 两次运行同样 failure；**T1**（Layer-1：`tests/`） | done（2026-11-08 远端复核通过：run `42030484187` @ `33872c3` 三版本 `502 passed, 1 skipped`，U-007/U-001 关闭；Step 1-10 全记录见 §3.6） | P1 |
| P-010 | `DataManager` 辅助数据缺失时无安全默认值（行为缺口） | P-007 层 A D1 实证：`core/data.py` L184 死版本曾对停牌/行业/ST/市值数据提供安全默认值（全可交易 / 同行业 / 无 ST / 10 亿），唯一生效版本（原 L312）直接跳过加载，缺失文件时相应数据保持 `None`；**T1**（数据层行为变更，需构造缺失场景测试） | done（2026-11-09，T1 全流程：**幂等 guard**（`.industry` 3 次访问 3→1 次读盘）+ **停牌/ST 缺失按 `0=正常` 给默认值**（旧版 `True` 语义相反，已拒绝）+ 行业/市值保持 `None` 且 `industry` 注解改 `Optional`；新增 4 项测试 **510 → 514 passed**；mypy 93 / black 137 unchanged；**行为变更**：缺失停牌数据时 next-day 掩码末日为 False（已披露）；消费方零改动） | P2 |
| P-011 | 回测准确性验证、学术规范与基准比较（调研批） | 用户四问：如何判断回测准确性 / 如何验证建模·求解·程序·数据正确且符合学术规范 / 是否具备断点排查与模型·程序·数据 bug 诊断 / 是否需要 Qlib·Backtrader·VectorBT 基准比较。本仓取证：51 测试文件 516 用例、101 处数值断言、**无 golden 回归**、**无固化跨引擎差分**（V3 当日 close 成交 vs V2 次日开盘）、**无 PIT/数据 checksum**、Sharpe 双口径、无多重检验；断点排查「事后可查、过程不可查」；**T1**（若实施将触及 `tests/`、`core/`、`scripts/`、可能 CI） | done（2026-11-10，**Step 1-10 全通过**——Step 1 + Step 2 Review + §11 补充调研完稿：[RESEARCH_backtest_validation.md](RESEARCH_backtest_validation.md)（A1-A30 共 30 外部锚点 + 18 本仓事实 + 四层判据 + 方案矩阵；**U-1~U-4 与合并判定已按 §11.8 裁决通过**）；**Step 3 DESIGN 完稿**：[DESIGN_backtest_validation.md](DESIGN_backtest_validation.md)（D1-D9 / I1-I10 / B1-B6 六批；6 项设计期读码发现 F-D1~F-D6，其中 F-D1 收窄「全历史跨引擎对拍」为事件级等价、F-D5 收窄 trace 为复用 CSV）；**Step 4 Review 通过**（§13：P1×1 F-R1 + P2×1 + P3×2 全部回写；E2 探针证伪「年化分母不一致」并实证 V3 回撤缺锚点低估；异构基座 GLM vs DeepSeek）；**Step 5 IMPL 完稿**：[IMPL_backtest_validation.md](IMPL_backtest_validation.md)（T-0~T-14 / B1-B6 六批 / V1-V16 / 52 项新增用例 → 预期 602）；**Step 6 Review 通过**（IMPL §8：P2×3 F-I1~I3 + P3×2 全部回写；E2 证实 numba 0.65.1 默认参数可编译；DESIGN §4.1 签名回写 F-I5；异构基座 GLM vs DeepSeek）；**Step 7 CHECKLIST 完稿**：[CHECKLIST_backtest_validation.md](CHECKLIST_backtest_validation.md)（A/B/C/D/E/F/G/INV/RL/DOC 共 **76 项**，实测列全 `[待 Step 9]` 零预填；目标末态 602 passed / black 167 / 68 测试文件）；**Step 8 一致性 Review 通过**（CHECKLIST §8：13 链接 0 broken / 76 ID 连续 / 0 预填 / 断言链无未闭合标记 / 术语 7 组贯通 / V↔G 16 项全有归宿；P3×3 F-S8-1~3 已回写；异构基座 GLM vs DeepSeek）；**Step 9 实施完成**（B1-B6 六批提交 `cd6d619`/`26929c6`/`9ec9f7d`/`e59dee2`/`beaa3a1`/`b6bcee3` + 补丁 `d270511`；**609 passed**（550+59）/ black 167 unchanged / mypy 0（36 files）/ 盲区 4 errors 2 files / 68 测试文件；B3 Δ 表 + `change_report` `residual 0.0` 双证；实施期发现 **F-S9-1（P1，快照共享 Position）** + F-S9-2~F-S9-7；IMPL §9 已回填；远端 CI run `42768525717` 三 job 全绿，首跑 `42768109104` 的 1 失败已由 `7bcdd57` 修复）；**Step 10 ADD 审计通过**（CHECKLIST §9：Phase 0-4 全过、P1=0 / **P2=1 F-A1 metrics_method 未落地已修复 `a754a2d`** / P3=2 F-A2/F-A3 已回写；门禁 4 pass + `replay: 10 rows OK`；Iron Law 反例实证；RULE-5 异构复审留待独立会话；远端 CI run `42771058634`（@`955f06a`，含 F-A1 修复远端首跑）三 job success）；**RULE-5 异构复审完成并 pass**（2026-11-10，CHECKLIST §9.6：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，E1-E5 独立重放 7/7 命中，0 P1/P2，2 项 P3 文档修正 F-R5-1/F-R5-2） | P2 |
| P-012 | 偏差防护与接口锁定（专项调研批） | 用户五问：幸存者偏差 / 前视偏差 / 复权 / ST·停牌 / 接口锁定。本仓取证：**无退市字段与动态股票池**（P1/P2）、**涨跌停掩码用当日收益却在次日开盘执行**（P5）、**`next_day_tradable` 用 `suspend.shift(-1)`**（P6）、**复权 forward/backward 疑似颠倒**（P7）、**成交价使用复权价**（P8）、**ST 阈值 4.8% 对 2026-07-06 主板 ST 10% 新规失效**（P11）、**14 Protocol + 7 ABC 双轨 + `UniverseConfig`/`UniverseFilterConfig` 双定义**（P14/P15）；**T1**（若实施触及 `core/data.py`、`filter/`、`core/interfaces.py`、`tests/`） | done（2026-11-10，Step 1-10 全通过：Step 1-8 见 §3.13；**Step 9 实施**——七批次 `a5ae5cc`/`4e2ab0b`/`ad40490`/`79c4dea`/`3717246`/`94018f2`/`6e5eeba` + 取证修正 6 提交，`550 passed` / black 153 / mypy 0，四份 `change_report.json` 双门通过，V1-V20 全过（V7 legacy `rtol=0`、V20 逆序回退 9/9）；**Step 10**——推送 + 远端 CI run `42694945888`（3 job `543 passed, 1 skipped`）+ **ADD 审计全过**（CHECKLIST §9：Phase 0-4 全过、P1/P2=0、P3×2 F-A1/F-A2 已修正；取证矩阵 E1-E5；RULE-5 异构复审留待独立会话）；CHECKLIST **74/74**；docs `5e866b9`/`a17ebce`） | P1 |
| **P-042** | **数据契约统一（F0 前置）** | 总纲 §5 关键路径首项；**T1**（端口 / 协议 / 流式 / 指纹） | **done（2026-11-18，Step 1-10 全通过）**：B1-B4 `84d899e` + ADD 修复 `9f08f77` + 收口 `7ea89ff`/`717a79b`；**795 passed** / golden 13 零重录；CHECKLIST 47/47；U-P042-1 异构终审 pass（0 P1/P2 + 2 P3）；CI run `44135130615` 四 job 全绿；详见 §3.48 | **P1** |
| **P-043** | **事件总线接入引擎（U-P025-1 承接）** | 总纲 §5；**T1** | **done（2026-11-18，Step 1-10 全通过）**：`IEventBus` + `EventType` + `replay` + 引擎 6 发射点 + `event_log_path` 开关（`cd65fd1` / 收口 `96384f6`）；**803 passed** / golden 13 零重录；U-P043-5 异构终审 pass；CI run `44248955777`；详见 §3.49 | P2 |
| **P-044** | **策略接口抽象（Strategy Protocol + 适配器）** | 总纲 §5；**T1** | **done（2026-11-18，Step 1-10 全通过）**：`Strategy` Protocol + `BacktestAdapter` + `set_signal`（`c4281d1` / 收口 `0482881`）；**811 passed** / golden 13 零重录 / black 132·199；CI run `44260469437`；详见 §3.50 | P2 |
| **P-045** | **择时原语与止损状态机** | 总纲 §5；**T1** | **done（2026-11-18，Step 1-10 全通过）**：`core/timing.py` + `core/stops.py`（`1782f8d` / 收口 `531795e`）；**821 passed** / golden **13 → 15**（S1/S2 新增）；实施期 F-S9-P045-1（P2 已修）；CI run `44296636231`；详见 §3.51 | P2 |
| **P-046a** | **组合优化语义修复（F2 第一批：约束不变量 + 协方差单一入口）** | 总纲 L262 题干 L1 + Step 0 裁决（U-P046-1/2/3）；**T1** | **done（2026-11-20，Step 1-10 全通过）**：U1-A 上限型只截断留现金 / U1-B 下限型抛 `InfeasibleConstraintError` / U1-C 空集 / U1-D 配置 `__post_init__` 抛；`estimate_cov` 单一入口（sklearn `LedoitWolf` + listwise NaN + `_psd_project`）；引擎单次 Σ 同时注入 optimizer 与 overlay（删除裸 `np.cov`）；`15f608a` + `0c183fe` + `c6f172d`；**987 passed**（+55）/ golden 18 零重录 / black 152·221 / mypy 111 files 0 / `tests/*.py` 109；ADD 0 P1/P2 + 3 P3 归 P-046b；CI run `44692414846` 四 job 全绿；详见 §3.55 | **P1** |
| **P-046b** | **BL / HRP 优化器（F2 第二批）** | 总纲 L262 题干 L2（Q7：核心自研、pypfopt 仅对拍）；硬前置 **U-P046-12**（已关闭 2026-11-20）；启动时同消化 F-S10-P046-1~3 + F-S9-P046-2 | **Step 1 调研完成（2026-11-23）**：[RESEARCH_p046b_bl_hrp](RESEARCH_p046b_bl_hrp.md)——代码事实 @`8f8b912`；缺口 G-P046b-1..11；E1 HRP 论文距离链逐位复现 / E2 BL 后验 τ 消去与极限；外部锚 A1-A6（Idzorek 2004 / He-Litterman 1999 / pypfopt 源码页 / López de Prado SSRN / scipy 官方）；方案 B1-B4 / P1-P3 / V1-V3 / H1-H3；U-P046b-1..11（**D3 建议延后**、BL 先验默认等权、观点显式配置、不新增运行时依赖）；**Step 2 异构复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者 DeepSeek）**：12 组代码事实 + E1/E2 独立重放 10/10 + 外部锚逐字对码全过；1 P2 + 3 P3 当轮全修回写（F-R1 `config_v2` 冻结例外 / F-R2 单观点倾斜一般性 / F-R3 叶序口径 / F-R4 引用歧义），见 [REVIEW_p046b_step2](REVIEW_p046b_step2_research.md)；**Step 1 补强（架构/性能）**：新增 §14 与 G-P046b-12..17 / U-P046b-12..17——B2' 组合替代继承、嵌套 `BLConfig`/`HRPConfig`、`OptimizationContext` 可选、`ConstraintSpec` 钩子、工厂 R1（map）+ Registry 统一另立批、HRP 三纯函数 + `pdist`、BL Woodbury；实测全维 cov vs 子集 50 N=1000 **0.426 s vs 0.002 s**、BL N×N 逆 vs Woodbury **0.294 s vs 0.011 s**；**外部锚扩至 A1-A19**（Meucci 2010 / Walters 2014 B / Riskfolio-Lib / skfolio / HERC B / NCO B / Boyd 2017 / Parnas 1972 / Cockburn 2005 / pluggy / scipy pdist / sklearn LW / PyPortfolioOpt HRP），新增 §5.1 社区案例对照 + §5.2 锚点-原则映射；**A7-A19 定点复审 PASS（2026-11-23）**：13/13，0 P1/P2 + 3 P3（F-R5 A13 页数口径 / F-R6 A7 去未核页码 / F-R7 A9 枚举口径）当轮精化，见 [REVIEW_p046b_step2 §6](REVIEW_p046b_step2_research.md)；**Step 3 DESIGN 完成（2026-11-23）**：[DESIGN_p046b_bl_hrp](DESIGN_p046b_bl_hrp.md)——U-P046b-1..17 全部关闭；D1-D20 / I1-I12；BL 组合式（共享 `_solve_mean_variance`）+ Woodbury、HRP 三纯函数 + `pdist`/single linkage/保序二分；嵌套 `BLConfig`/`HRPConfig`（`config_v2` 零改动）；`warning_kind="zero_vol"` → 引擎 `error_type="ZeroVariance"`；`HRPConfig.max_assets=2000` 守卫；遗留四项（zero_vol / `estimate_cov` warning / codes 交集 / AST P-029 口径）；测试 23 例（BL 11 + HRP 9 + 既有 3）；门禁目标 pytest ≥1463 / `-k p046` ≥78 / golden 22 / mypy 160 / black 322 / tests 158 / core 51 / live 19 / services 13 / AST 22 / lint 3 kept / uv lock 0 / `-k p054` 120；零代码变更。下一步 Step 4 DESIGN 异构复审；**Step 4 DESIGN 异构复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者）**：[REVIEW_p046b_step3_design](REVIEW_p046b_step3_design.md)——§13 十项 8 直接 PASS + 2 项修订后 PASS；门禁基线 7 组实测全吻合（black 319 / AST 22·30 / mypy 159·0 CI 同款 / collect 1441·55·120·22）；数值探针 BL 7/7 + HRP 论文链逐位 + scipy 边界（N=1 linkage 抛错证实守卫必需、全零 6×6 α 链 0.5^depth 非均权）；**2 P2 + 6 P3 当轮全修**：F-4-1 diag 全零 cov 优化器层等权 1/N 特判 + `warning_kind="zero_vol"`（全零 cov 为 `estimate_cov` 有效行<2 真实产物）、F-4-2 HRP `_precheck` 三分支规格化（upper 透传 / lower 抛 `InfeasibleConstraintError`）、F-4-3 `config.py` 补 `import math` 定案、F-4-4 explicit 先验多余资产 warning、F-4-5 `np.divide` 防 RuntimeWarning、F-4-6 叶序纯函数 N<2 守卫、F-4-7 bench 脚本须过 mypy/black（CI 路径含 `scripts`）、F-4-8 RESEARCH §4.1 权重行订正为独立复算值；DESIGN 修订已落字，门禁目标维持不变；零代码变更。下一步 Step 5 IMPL；**Step 5 IMPL 完成（2026-11-23）**：[IMPL_p046b_bl_hrp](IMPL_p046b_bl_hrp.md)——T1-T12 任务拆解（配置/诊断字段/纯函数/共享求解器/两优化器/工厂/引擎/协方差/基准/测试）；接口签名 + 回退点 14 项；低效排除表 11 行；**源码级社区锚点 A20-A26**（PyPortfolioOpt 1.5.5 `black_litterman.py`/`hierarchical_portfolio.py`、skfolio 1.14.4 `prior/_black_litterman.py` + HRP 三文件、Riskfolio-Lib 7.4.1 `HCPortfolio.py`；GitHub 直抓空 → PyPI wheel 逐字降级链已记）；**跨实现对拍**：BL 后验 [0.0905,0.116375,0.15775]/τ 消去/隐含权重 [0.579167,0.3,0.2] 逐位一致；**HRP 第二级距离分歧**（`pdist(d)` vs 三家 `squareform(d)`：随机 6×6 叶序 [5,1,2,3,0,4] vs [5,2,1,3,0,4]、max|Δw|=0.0152）→ 对拍边界成文（仅 BL 后验/第一级 d/给定叶序 α）；pypfopt 1.5.5 × pandas 3.0.3 HRP `TypeError`（A25）→ 仅手工对拍；F-5-1 `_solve_mean_variance` 增 `feas` 关键字保 MVO lazy 等价、F-5-2 max_assets 抛 `InfeasibleConstraintError` 归 config、F-5-3 对拍边界；门禁命令与 23 例红→绿计划落定；零代码变更。下一步 Step 6 IMPL 异构复审；**Step 6 IMPL 异构复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者）**：[REVIEW_p046b_step5_impl](REVIEW_p046b_step5_impl.md)——规范两大硬约束全过：**版本存在性**（3 包 wheel METADATA 实读全 T1 命中：pyportfolioopt 1.5.5 / skfolio 1.14.4 / riskfolio-lib 7.4.1；venv 实读 pandas 3.0.3 / numpy 2.4.6 / scipy 1.17.1）+ **签名可实现性**（14 项接口可实现；新符号 `_upper_result`/`_bl_prior`/`_solve_mean_variance`/HRP 三函数等全域 grep **0 命名冲突**）；**锚点行号机械核验 16/16 PASS**（A20-A26 的文件+行号+逐字要点逐一比对 wheel 源码）；DESIGN↔IMPL D1-D20→T1-T12 无悬空；门禁算术复核全过（1464=1441+23 / 78 / 322 / 160 / 158）；**0 P1 / 0 P2 / 4 P3 当轮全修**：F-6-1 派生接口 `_upper_result` 补登 F-5-4（规范派生需求登记）、F-6-2 `warning_kind` 回退点措辞修正（4 处非单点）、F-6-3 `MinVarianceOptimizer` 本批零改动显式声明（纯 min variance 不共用 `_solve_mean_variance`）、F-6-4 upper+zero_vol 组合时引擎 `ZeroVariance` 优先级声明；IMPL §9 已补 F-5-4；门禁目标不变；零代码变更。下一步 Step 7 CHECKLIST；**Step 7 CHECKLIST 完成（2026-11-23）**：[CHECKLIST_p046b_bl_hrp](CHECKLIST_p046b_bl_hrp.md)——**70 项验收**（A 配置契约 8 / B BL 10 / C HRP 11 / D 工厂引擎遗留 9 / E 不变式 12 / F 测试交付 6 / G 门禁 9 / H 文档提交 5），每项 DoR/DoD/证据出口；实测列 **0 预填**（68×`[待 Step 9]` + 1×`[待 Step 8]` + 1×`[待 Step 10]`，RULE-1）；门禁目标冻结 **collect 1464 / 1463 passed + 1 skipped / `-k p046` 78 / golden 22 / `-k p054` 120 / mypy 160·0 / black 322 / tests 158 / core 51 / live 19 / services 13 / AST 22·30 / lint 3 kept / uv lock 0**；新增 §10 范围守卫 N1-N10 机械检查 + §9 预填检查（RULE-2 机械计数 70 项、序号连续）。下一步 Step 8 一致性复审；**Step 8 一致性复审 PASS（2026-11-23，GLM-5.3-Flash ≠ Step 7 作者）**：CHECKLIST §12——**机械校验器 78/78**（脚本可重放；初跑 76/78，2 项为校验器自身正则过严的非文档误报，修正后全过并诚实披露）；规范九项全过（四文档完稿/派生需求 F-5 登记/RESEARCH 结论被 DESIGN 使用/D1-D20→T1-T12→CHECKLIST 无悬空/无矛盾/术语一致/双向引用/B 类断言延续）；D↔T↔CHECKLIST 映射表落 §12.2；门禁 12 数字三文档命中计数落 §12.3；I1-I12↔E1-E12 双射 12/12、U1-U17=17/17、F 链 0 missing、A20-A26+版本号双登记一致；H1 回填 ✅（实测列 68/0/1）；**Step 9 TDD PASS（2026-11-23）**：红态 2 收集错误（`ImportError: BLConfig/HRPConfig`）→ 绿态全量 **1463 passed + 1 skipped**（collect 1464）/ `-k p046` 78 / golden 22 / `-k p054` 120 / mypy 160·0 / black 322 / AST 22·30 / lint 3 kept / uv lock 0 / 文件计数 158·51·19·13；bench N=50/200/500 实跑通过；**F-S9-P046b-1**（HRP 部分零方差先过滤子域，实测 [0,0.64,0.36]）已回写 DESIGN/IMPL/CHECKLIST；CHECKLIST 实测列 69 ✅ + H5 `[待 Step 10]`，详见 §3.95；**Step 10 ADD 审计 + RULE-5 异构终审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者，§3.96）**：Phase 0-4 全过 / 门禁独立重放 10/10 全绿 / 探针 6/6 / **0 P0-P2** + 1 观察 O-R5-P046b-1；**done（2026-11-23，Step 1-10 全通过）**：H5 用户授权后提交 `f272638`（17 files +3698/−52）+ CI run `45163412591` 四 job 全绿；CHECKLIST **70/70 ✅**；遗留 F-S9-P046-2 / F-S10-P046-1~3 / U-P046-12 随批关闭，O-R5-P046b-1 登记在案 | P2 |
| **P-046c** | **矩阵式凯利 + 非等风险预算（F2 第三批 / F2 收尾）** | P-047 转来两项（`U-P047-2` 非等预算 / F-S8-P047-2 矩阵式凯利 `Σ⁻¹μ`）；现仓 `RiskParityOptimizer` 无预算参数；主计划 F2 另含 max_sharpe / 行业·换手·跟踪误差（P-046b N1/N3 延后） | **Step 1 调研完成（2026-11-23）**：[RESEARCH_p046c_f2_closeout](RESEARCH_p046c_f2_closeout.md)——代码事实 C1-C20 @`3495683`；缺口 G-P046c-1..10（**1 P1 + 5 P2 + 4 P3**）；**新发现 P1：`RiskParityOptimizer` 在等权起点出现负风险贡献时静默 break 返回等权**（两资产 ρ=-0.9 实测 `[0.5,0.5]` vs 解析 `[0.6,0.4]`，RC `[-0.636,1.636]`，`message=""`/`warning_kind=None`；五资产随机 SPD max\|diff\|=0.2014）；E2 预算 ERC cvxpy RC 误差 5.67e-05（乘性迭代产生负权重）；E3 矩阵凯利 50A 22 负权重 / cond 3.78e3；E4 max_sharpe 与 pypfopt 1.5.5 **5.55e-17**；E5 行业上限后投影 0.5154>0.4；E6 `industry_max_weight` 0 效力；E7 修复漂移 5.37e-06；外部锚 A1-A7 源码级 + B1-B8 书目级；方案 B1a（ERC 修复）/B2a（KellyOptimizer）/B3a（MaxSharpe）/B4b（行业·换手·TE 延后 P-046d）；未决 U-P046c-1..12（**U7 scope 需裁决**）；**Step 2 异构复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者，[REVIEW_p046c_step2](REVIEW_p046c_step2_research.md)）**：C1-C20 20/20 / E1-E7 独立重写重放 7/7（P1 逐位命中）/ A1-A7 对 wheel 7/7 / 门禁独立复跑全命中（含全量 1463+1）；**0 P1/P2 + 4 P3 当轮全修**（F-R2-1 措辞 / F-R2-2 构造补登 / F-R2-3 性能注 / F-R2-4 不收敛回退分支）+ 2 观察；E1 P1 判定**同意**；U7 延后 P-046d 建议**认可**；**U7/U9 补充调研（2026-11-23，[RESEARCH_p046c_u7_u9_supplement](RESEARCH_p046c_u7_u9_supplement.md)）**：社区锚点 pypfopt `add_sector_constraints` L366-L403 / skfolio `groups` L392-L401 + `previous_weights` L301 + `BenchmarkTracker` L24-L58 / riskfolio `assets_constraints` L34-L70 + `hrp_constraints` L1595 + `turnover` L113-L115/L3005-L3009；E8 严格投影 500 资产 **0.022s** 精确（朴素后处理 +0.0709 违反）、E12 改动面 **1 vs 7**；**修订 U7→B4d（行业上限本批引擎级投影；换手/TE 延后 P-046d）、U9→保字段+接线**（F-R2-U7-1/F-R2-U9-1）；**用户裁决（2026-11-23）：U7=B4d、U9=保字段接线（U7/U9 关闭）**；**Step 2b 定点复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 补充调研作者，[REVIEW_p046c_step2b](REVIEW_p046c_step2b_u7u9.md)）**：E8/E11/E12 独立重写重放逐位/精确命中（E8 dev=L2 口径与 rng 流锁定、naive 解析复现）；社区锚点对 wheel 12/13 + 1 名称修正（riskfolio 基准参数实为 `kindbench`）；pydantic `Field(deprecated=True)` / PEP 702 / 本仓 3.12.11 实测确认；裁决登记一致性 + 范围守卫通过；**0 P1/P2 + 3 P3 当轮全修**（F-R2b-1 E9/E10 点值构造缺口补注 / F-R2b-2 `kindbench` 命名 / F-R2b-3 `to_dict` L584 实属 MarginConfig）+ 1 观察（O-R2b-1）；**裁决维持有效**；**Step 3 DESIGN 完成（2026-11-23，[DESIGN_p046c_f2_closeout](DESIGN_p046c_f2_closeout.md)）**：U-P046c-1..12 全部关闭；D1-D22 / I1-I12；ERC 快速乘性**逐字保留**+四条件凸回退（非均匀预算/负 RC/未收敛/RC 失配>1e-3；凸模型 `min 0.5wᵀΣw s.t. w≥0, bᵀlog w≥0` 不加 Σw=1）；`risk_budget: dict[str,float]` 缺失补剩余均分/多余丢弃/无交集等风险；`KellyOptimizer`（复用 `_solve_mean_variance(risk_aversion=1/f)`，需 returns）+ `KellyConfig(0.5)`；`MaxSharpeOptimizer`（Charnes-Cooper，与 pypfopt 同式）+ `MaxSharpeConfig(rf=0)`；行业上限 `project_industry_cap` 纯函数 + 引擎单插入点（L1507 后/L1508 前），NaN/0 为未分类、期货列固定、未绑定逐位不变、不可行 `InfeasibleConstraintError`；`warning_kind="erc_fallback"`→`RiskParityFallback`；测试 **39 例**冻结（ERC 14 / Kelly+Sharpe 15 / 投影+引擎 10）；门禁目标 **collect 1503 / 1502 passed + 1 skipped / `-k p046` 117 / golden 22 / `-k p054` 120 / mypy 160·0 / black 325 / AST 22·30 / lint 3 kept / uv lock 0 / 文件 161·51·19·13**；E4 构型经本轮复算逐位命中（Sharpe 1.3857552798）；**零代码变更 / 未提交**；**Step 4 DESIGN 异构复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者，[REVIEW_p046c_step3_design](REVIEW_p046c_step3_design.md)）**：D4 KKT（无 Σw=1）/ D10 pypfopt 约束缩放等价（round(16)+0.0、k≥0、box 按 k 缩放）/ D14 `fill_value=0` 语义 / 门禁算术（**mypy CI 范围不含 tests**，160 不变）/ 39 例编号独立成立；**新证据：部分零方差凸回退病态解**（Σ=diag(0.04,0.09,0) → w₃=2.69e6，status=optimal）；**1 P2 + 2 P3 当轮全修**：F-4-1（D2/D3/I12 零漂移范围限定为正常路径权重；diag 退化为新增防护——权重一致 + 诊断从静默新增 zero_vol，C19 证无既有断言）、F-4-2（伪代码 zero_vol break 误判 max_iter → 加 `not zero_vol` 前置）、F-4-3（C8/C9/C10 补显式 max_weight 0.3/0.5/0.5，探针证实 C9 解 [0.2,0.2,0.3,0.3]）+ 3 观察（O-4-1 cap 触发时 overlay 放大权重被压回 max_weight——联测例转 IMPL / O-4-2 零预算分量从严 / O-4-3 容差注记）；**门禁目标维持不变**（1503 / 117 / 22 / 120 / 160·0 / 325 / 22·30 / 3 kept / 0 / 161·51·19·13）；零代码变更 / 未提交；**Step 5 IMPL 完成（2026-11-23，[IMPL_p046c_f2_closeout](IMPL_p046c_f2_closeout.md)）**：T1-T9 任务拆解 / 接口 **14 项** + 回退点 / **源码级锚点 A27-A36**（skfolio `_risk_budgeting.py` L30-L41 + L653-L666 自由尺度 `factor=cp.Variable()` + L640-L650 零预算夹 1e-10；riskfolio `rp_optimization` L3465-L3493 + L3626 `k=cp.Variable()` + L4333-L4335 + Kelly L1991-L1995/L2145-L2157；skfolio `MAXIMIZE_UTILITY` L1554-L1560 + `MAXIMIZE_RATIO` 守卫 L1561-L1575；pypfopt max_sharpe L253-L292、`quadratic_utility` L140-L163、`add_sector_constraints` L366-L403、`transaction_cost`/TE L168-L226；组约束矩阵 skfolio L392-L409 / riskfolio L34-L69）/ 跨实现读数 **pypfopt max_sharpe 5.55e-17** / **新证据 `Σw=1` 与 `bᵀlog w≥0` 对 n≥2 不可行（F-5-1）** / 低效排除 12 行 / 39 例红→绿映射 / 门禁命令与目标 / 派生 **F-5-1..F-5-3**（F-5-2 Kelly δ=2/f 换算；F-5-3 riskfolio 数值对拍降级：缺 `arch`）；零代码变更 / 未提交；**Step 6 IMPL 异构复审 PASS（2026-11-23，GLM-5.3-Flash ≠ 作者，[REVIEW_p046c_step5_impl](REVIEW_p046c_step5_impl.md)）**：规范两大硬约束全过（版本可解析 + 12 新符号 grep **0 命名冲突**）；**锚点 16/16 机械命中**（A27-A36 对 wheel 逐字比对，含 A28c L2156-2157 边界）；插入锚点核验（config/portfolio 全准；engine 两处精度修正）；D↔T↔39 例无悬空；门禁算术复核全过；骨架可实现性（fallback 重算缩进在 else 内不覆盖预算解、upper+fallback 组合与 P-046b F-6-4 一致、二次归一幂等、rc_mismatch 不误伤）；**3 P3 当轮全修**：F-6-1（§3.3 行号区间重叠 L736-L764→L736-L756）/ F-6-2（引擎行号精度：导入 L65、属性 `_unclosed_positions` L192）/ F-6-3（骨架 `labels.eq(0)` 与风险缓解统一）+ 2 观察当轮措辞修正（O-6-1 T9 序号已被 §3.103 占用 / O-6-2 pypfopt upper 措辞精化）；门禁目标维持不变；零代码变更 / 未提交；**Step 7 CHECKLIST 落盘（2026-11-23，[CHECKLIST_p046c_f2_closeout](CHECKLIST_p046c_f2_closeout.md)）**：**80 项验收**（A 配置契约 8 / B ERC 修复 9 / C 风险预算 7 / D Kelly 7 / E MaxSharpe 7 / F 行业投影 9 / G 引擎接线 8 / H 不变式与零漂移 10 / I 门禁 9 / J 文档与提交 6），每项 DoR/DoD/证据出口；实测列 **0 预填**（77×`[待 Step 9]` + 2×`[待 Step 8]` + 1×`[待 Step 10]`，RULE-1/RULE-2 机械计数）；门禁目标冻结 **1503 collect / 1502 passed + 1 skipped / `-k p046` 117 / golden 22 / `-k p054` 120 / mypy 160·0 / black 325 / tests 161 / core 51 / live 19 / services 13 / AST 22·30 / lint 3 kept / uv lock 0**；新增 §12 范围守卫 N1-N10 机械检查 + §11 预填检查；**Step 8 一致性复审 PASS（2026-11-23，GLM-5.3-Flash ≠ CHECKLIST 作者，[CHECKLIST §14](CHECKLIST_p046c_f2_closeout.md)，§3.106）**：机械校验器 v3 **124/124**（初跑 v1 117/124：4 校验器正则/切分误报 + 2 文档 P3 当轮修 + 1 跟随；复跑 v2 122/124：1 连写正则误报 + 1 用例引用缺口当轮修）；一致性九域全 PASS（四文档引用链 / CK 结构 80 项 + 39 用例全覆盖 / D-I-T 连续 / 门禁数字三文档命中 / F+O 链 / U1-U12 / 新符号与锚点 A27-A36+B9-B15 / 39 例三处对齐 + 凸模型 / 术语与守卫）；当轮修复 4 处文档 P3（IMPL §3.3 补 F-4-2 标签注释、CK N7 补「不进 CI、不装依赖」、CK A1/A3/A4 补用例 B4/A14 引用）；J1/J5 回填 ✅（实测列 77×`[待 Step 9]` + 2✅ + 1×`[待 Step 10]`）；零代码变更。下一步 Step 9 TDD；**Step 9 TDD PASS（2026-11-23，[CHECKLIST §15](CHECKLIST_p046c_f2_closeout.md)，§3.107）**：T1-T7 全部落码（`core/config.py` KellyConfig/MaxSharpeConfig/risk_budget/kelly/max_sharpe + 5 校验；`core/portfolio.py` `_risk_budget_vector`/`_solve_risk_budget_convex`/RP 四条件回退/KellyOptimizer/MaxSharpeOptimizer/IndustryCapResult/project_industry_cap/工厂 2 键；`core/engine_v2.py` `_WARNING_ERROR_TYPES`/`_industry_cap_warned`/`_industry_tags`/插入块）；红态 2 收集错误 → 绿态 **39 passed**（14/15/10）；门禁全命中 **collect 1503（1502 passed + 1 skipped）/ `-k p046` 117 / golden 22 零重录 / `-k p054` 120 / mypy 160·0 / black 325 / 161·51·19·13 / AST 22·30 / lint 3 kept / uv lock 0**；派生 **F-S9-P046c-1**（A6 构型：S5 等权起点 RC 含负分量 −0.0064，条件②先于③触发 → 改用等相关构型隔离 max_iter）；O-4-1 探针闭合（sizing/overlay 腿 clip≤1 实测不放大；外部权重 0.4→0.3 压回、组和 0.4、Σ=1）；实测列 79 ✅ + J6 待 Step 10。下一步 Step 10 ADD 审计；**Step 10 ADD 审计 + RULE-5 异构终审 PASS（2026-11-23，[CHECKLIST §16](CHECKLIST_p046c_f2_closeout.md)，GLM-5.3-Flash ≠ 实施者，§3.108）**：门禁独立重放 **10/10 全绿**（全量 1502+1 / 117 / 22 零重录 / 120 / 160·0 / 325 / 22·30 / 3 kept / 0 / 161·51·19·13）；代码 vs DESIGN 对齐 D1-D22 分组核验全过（快速路径逐字 / 凸模型无 Σw=1 / 投影 D13-D17 / 引擎 D20 / 零改动面九项 / N1·N7·N10 grep 0 命中）；探针独立重写重放 **8/8**（R1a 逐位复现 RESEARCH E1 P1 原值 [0.6,0.4]/RC[0.5,0.5]；R4b 期货列 int 保留 + dtype 提升）；**0 P0-P2 + 1 观察 O-R5-P046c-1**（未触发路径保留原 dtype，与 D16 一致）；E1 P1 修复经终审确认闭合；**done（2026-11-23，Step 1-10 全通过）**：用户授权后提交 `6ac07eb`（16 files +4011/−27：3 源 + 3 新测试 + 9 新文档 + 1 台账）+ CI run `45187900624` 四 job 全绿（lock-check / test 3.12 / arch-check / test 3.11）；CHECKLIST **80/80 ✅**；G-P046c-1 P1（ERC 静默退化）随批修复关闭，O-R5-P046c-1 登记在案；换手/TE 延后项由 **P-046d**（pending）承接 | **P2（因 G-P046c-1 P1 上调）** |
| **P-046d** | **F2 约束上下文（换手 L1 + 跟踪误差）** | P-046c U7 裁决延后项（[RESEARCH_p046c_u7_u9_supplement §5.3/§7](RESEARCH_p046c_u7_u9_supplement.md)）：换手需 `previous_weights` 进入优化目标（社区三家均 in-solver：pypfopt `transaction_cost` L168-L183 / skfolio `transaction_costs` L224-L243 + `previous_weights` L301 / riskfolio `turnover` L113-L115·L3005-L3009）；TE 需基准数据（`cfg.benchmark` 仅占位 [config.py L455](file:///f:/Coding/Factor_Trading_v3.0/core/config.py#L455)；pypfopt ex-ante L186-L202 / ex-post L205-L226、skfolio `BenchmarkTracker` L24-L58） | **pending（触发条件：① 引入基准收益/权重数据链路（或 P-058 基准数据交付）；② 需要组合层换手控制的实盘/研究需求）**——设计前置 `OptimizationContext`（industry/prev_weights/benchmark）统一输入通道（G-P046c-8）；换手仅对 cvxpy 优化器 in-solver，EW/RP/HRP 语义待裁决 | **P3** |
| **P-047** | **仓位管理（sizing 纯函数层 + BUY 现金闸门）** | 总纲 §5；**T1** | **done（2026-11-18，Step 1-10 全通过）**：`core/sizing.py` + 引擎 BUY 侧现金闸门（`d91ff57` / 收口 `5f85363`），U-P031-2 关闭；**846 passed** / golden **15 → 18** / black 137·205 / mypy 109；F-S9-P047-1（P3 笔误已修）；CI run `44334432312`；详见 §3.52 | P2 |
| **P-059** | **数据校验与边界场景库（synthetic harness）** | 总纲 §5（关键路径 047 → 059 → 048）；**T1** | **done（2026-11-19，Step 1-10 全通过）**：17 场景 + 逐日 trace + 10 断言原语 + G4 修复（`4eed0fa` / 收口 `73f9807`）；**906 passed** / golden 18 / `-k p059` 63；CI run `44385648682`；详见 §3.53 | P2 |
| **P-048** | **风险 overlay（vol targeting + 回撤防御四策略）** | 总纲 §5；**T1** | **done（2026-11-20，Step 1-10 全通过）**：`c12497c`（14 files +3147/−9 / 收口 `b5f69a7`）；**932 passed** / golden 18 零重录 / `-k p059` 63 / mypy 111 files 0；Qwen 异构终审 pass；CI run `44558140801` 四 job 全绿；详见 §3.54 | P2 |
| **P-050** | **空头与期货账目（U-P031-1 承接）** | 总纲 L267：期货保证金 / 逐日无负债结算 / 强平 / 换月优先，股票负持仓降为研究模式；无代码前置，D3 已裁决；验收 = 期货账目 synthetic golden + 纯多头既有 golden 不受影响；**T1**（`core/tracker.py` / `core/execution.py`，波及 V2/V3/golden） | **done（2026-11-20，Step 1-10 全通过）**：RESEARCH/DESIGN/IMPL/CHECKLIST 四文档 + T0-T9 实现；提交 `1ee527d`（27 files，+4263/−161）+ 关闭回填；CI run `44725280832` 四 job 全绿；**1024 passed** / `-k golden` 22 / mypy 112 files 0 / black 155 unchanged；`tests/golden/p050/` 新增 4 例（闭式手算，既有 18 例零重录）；7 项偏差登记 §8 D-1..D-7；详见 [CHECKLIST_p050 §8](CHECKLIST_p050_futures_short_accounting.md) | **P1** |
| U-P046-12 | HRP 分层风险平价缺一手方法学原文（仅二手转述） | [RESEARCH_p046 §4.3/§14](RESEARCH_p046_portfolio_optimization.md)：López de Prado 2016 原文未取得，聚类距离 / 连接法 / 递归二分三处细节无法逐字锚定；放任实现会重演 P-046a「无依据实现」风险 | **done（2026-11-20，用户裁决取一手原文）：SSRN preprint 2708678（May 23, 2016 版）全文经镜像取得，三细节逐字锚定（两级距离 / single linkage / 保序二分 α 拆分），见 [RESEARCH_p046 §14.8](RESEARCH_p046_portfolio_optimization.md)；P-046b 前置清零** | P2 |
| F-S9-P046-2 | AST `except Exception` 基线 22 不可复现（core 外实测 26） | P-046a Step 9 门禁：基线读数与实际扫描口径不一致，批间计数无法对账（本批 core 外零 diff）；**P-046b 启动前须固化扫描口径**（目录集 / 是否含 `tests/`） | **done（2026-11-23，随 P-046b 关闭，§3.95）：口径固化为 P-029 五目录 + `cli.py`（不含 `tests/`），实测 core 外 **22** / core **30**（CHECKLIST D7/G8）** | P3 |
| F-S10-P046-1~3 | P-046a 终审 3 项 P3：`zero_vol` message 缺失 / `estimate_cov` 退化分支缺 warning / `codes` 静默取交集与文档不符 | [RESEARCH_p046 §21.3](RESEARCH_p046_portfolio_optimization.md)；均不阻塞，随 P-046b 同类约束面一并处置 | **done（2026-11-23，随 P-046b 关闭，§3.95）：D4 `zero_vol` message/warning_kind 双置、D5 `estimate_cov` 有效行<2 warning、D6 `codes` 缺失列 warning+交集（CHECKLIST D4-D6，新增 3 例 caplog/引擎用例）** | P3 |
| U-P047-2 | 非等风险预算求解（ERC 只解等预算） | [DESIGN_p047 §5](DESIGN_p047_position_sizing.md) D5：`RiskParityOptimizer.optimize` 无预算参数 | **done（2026-11-23，随 P-046c 关闭，§3.107）：`OptimizerConfig.risk_budget: dict[str,float]` + `_risk_budget_vector` 归一（缺失补剩余均分/多余丢弃/无交集等风险）+ `_solve_risk_budget_convex` 凸解（`w≥0, bᵀlog w≥0`，无 `Σw=1`）；RC 与预算误差 **5.67e-05**（CHECKLIST C6/A8）；默认 `None` → 原 ERC 行为零漂移** | P3 |
| U-P051b-8 | trial 登记（`n_trials`）归属 | [RESEARCH_p051b §8](RESEARCH_p051b_strategy_templates.md)：`core/validation.py` L17 自报 `MULTIPLE_TESTING_SUPPORTED=False`，P-051b 未改（本批零代码冻结契约）。**TSP 参考（2026-11-27）**：`docs/mining.md` 以「算法版本号升级进数据指纹 + 周度 claim 幂等（同 ISO 周只触发一次，失败/跳过也占 claim）」作为 trial 登记范式，见 [APPENDIX_tsp_reuse_analysis §3 P1-C](APPENDIX_tsp_reuse_analysis.md) | **✅ 已关闭（2026-12-15，§3.160）**：十步完成——新增 `core/trials.py`（DSR/PSR/SR0 纯函数核 + `TrialsContext`/`TrialsResult` + 9 键 `TRIALS_METHOD`），`MULTIPLE_TESTING_SUPPORTED` **False → True** 但语义收窄为「能力具备（仅 DSR）」，真值由 **per-run** `corrected` 承担：**未登记 trials 的 run 保留水印**（fail-safe），已登记且 DSR 有限才归零；声明 `multiple_testing` **2 → 6 键**，`KNOWN_LIMITATIONS` 仍 5 条（首条改写为族别边界 + 未登记不视为已校正），水印 `reason` 键名保持 `multiple_testing_unsupported`；配置 `BacktestConfig.trials` + `create_from_dict` dict 分支（σ 必填）+ `setup()` fail-fast；报告 txt/CSV「多重检验校正」节（仅 `corrected=True`）；引擎 `additional_info["trials"]` 7 键。**免水印判据 = `n_attempts == 1`（真无搜索）**，`n_attempts>=2 & n_trials==1` → `insufficient_trials` 保留水印；七分支判定表 + 五值 `method`。门禁 collect **1943 → 1959** / 全量 **1958 passed + 1 skipped** / mypy **172 files 0** / black **371 unchanged** / lint **3 kept** / lock exit 0 / coverage **90.42%** / golden **25** 零 diff；三处契约锁**加法式**更新（L3 6 键 / L6 8 行真值表 / L10 两处 6 参数）；零新增依赖；**诚实边界**：DSR 公式口径为 skfolio 文档单源、原文未回读、无运行时对拍，`corrected=True` ≠ 显著，`n_attempts` 自报无独立核对 | P3 |
| U-P051b-11 | 选择偏差机制（§14 M1-M8）落地批次 | [RESEARCH_p051b §8](RESEARCH_p051b_strategy_templates.md)：需 trial ledger + 负对照，属「生成」而非「模板」范围。**TSP 参考（2026-11-27）**：`docs/mining.md` 的**嵌套 walk-forward**（inner train 学方向/去重/搜索 → inner test 选候选 → outer train 重训 → outer test 仅一次）+ **purge 默认 30 交易日** + embargo + `selected`/`cross`/`benchmark` 三类证据行（cross = 胜出定义在所有 outer 折补评）+ 发布门槛五项（≥2 有效折 / 正收益折 ≥2/3 / OOS Sharpe ≥0.5 / MDD 不劣于 −25% / 交易数 ≥60）+ 稳健分 `0.6×中位+0.4×最差`，是 M 系的工程化答案；我方 P-051c 已有单层 walk-forward + 晋级门（`core/oos.py` / `core/lifecycle.py`），缺嵌套/purge/cross/稳健分 → 建议作 **P-051c 增量批次**，见 [APPENDIX_tsp_reuse_analysis §3 P1-C](APPENDIX_tsp_reuse_analysis.md) | **done（2026-12-17 关闭）**：2026-11-23 建行（§3.109，裁决 = 独立批次）→ 2026-12-16 立项 P-064 承接（§3.163）→ 三批全部落地并推送：**P-064a** 固定 N 最小集（`eefb781`）/ **P-064b** 嵌套 walk-forward（`0097f7a`）/ **P-064c** 校正深化（`8951e12`）；本伞形项关闭（§3.169） | **P2（2026-11-27 因 TSP 参考落地路径明确上调）** |
| U-P051b-12 | Fin_Agent Guru JSON 接入归属 | [RESEARCH_p051b §15](RESEARCH_p051b_strategy_templates.md)：A 路径零代码但需契约测试，与模板库无关 | **pending（2026-11-23 建行，§3.109；裁决 = `agents/` 独立批次）** | P3 |
| U-P051b-13 | 研报/KOL → 策略是否立项 | [RESEARCH_p051b §15](RESEARCH_p051b_strategy_templates.md)：评级变动/目标价调整可 PIT、可复现；文本风格因子先不做 | **pending（2026-11-23 建行，§3.109；裁决 = 仅事件因子）** | P3 |
| U-P051b-14 | 预测市场赔率是否纳入事件表 | [RESEARCH_p051b §16](RESEARCH_p051b_strategy_templates.md)：PIT 快照 + 域内校准 + 不用于筛选策略 | **pending（2026-11-23 建行，§3.109；裁决 = 仅外生输入）** | P3 |
| O-P051a-2 | P-048 overlay vol 腿单位口径：`risk_overlay.py` L270-276 传**日频** Σ + 年化 `target_vol` → 显式配置时 `scale≡1`（vol 腿失效） | [RESEARCH_p051a §3.3](RESEARCH_p051a_sizing_wiring.md)；Step 2 复审 §15.1 #14 独立复算成立；`RiskOverlayConfig.target_vol` 默认 `None`（L52）→ 默认零触发，属 latent | **done（2026-11-23，T2 两件套 + 提交 `076551d`，§3.110）：`core/engine_v2.py` L1498 overlay 分支 `cov = cov_matrix.to_numpy() * TRADING_DAYS`（与 sizing L1475 同构）；`test_enabled_scales_weights` 期望值改年化口径 + `<0.1` 非 clip 断言；函数层 `core/sizing.py` / `core/risk_overlay.py`（仅 L52 注释）零实现改动；默认 `target_vol=None` 零影响 → golden 22 零重录；门禁 1502 passed + 1 skipped / `-k p048` 23 / mypy 160·0 / black 325** | P3 |
| O-P051a-3 | 窗口口径差：`estimate_volatility` 窗口**含当日** `[t-lookback+1, t]`，引擎内部 Σ 窗口**不含当日**（防前视 `[t-lookback, t-1]`） | [DESIGN_p051a D2 注记](DESIGN_p051a_sizing_wiring.md) + `core/volatility.py` 模块 docstring；Step 4 复审 F-D4 发现 | **done（2026-11-21，随 P-051b 关闭，§3.59）：策略层只消费 `history`（截断 t−1）+ 禁负 shift 三条硬规则（[RESEARCH_p051b §18.5](RESEARCH_p051b_strategy_templates.md)），I12 由 M7/V7 前视实证闭合；`estimate_volatility` 策略层零直接消费（grid 仅用 `atr`）** | P3 |
| **O-A13-1** | **基准数据链路独立批次**（指数 pkl 加载 + 日期对齐 + 超额收益率；`attribution.create_benchmark_from_universe` 未接入） | [DESIGN_a_13 §7](DESIGN_a_13_research_watermark.md) / [CHECKLIST_a_13 §9](CHECKLIST_a_13_research_watermark.md)：A-13 复核降级 P3（能力边界已披露），水印硬化已关闭（§3.157）；benchmark 占位为下一缺口，与 U-P051b-8（trials）互补成对 | **✅ 已关闭（2026-12-15，§3.159）**：十步完成——`BacktestConfig.benchmark` 升级为 universe 代理 token（等权 / 市值加权），`create_benchmark_from_universe` 已接入（等权分支复用），日期交集 + 双侧 dropna 对齐，算术 + 几何超额、TE/IR 落地，`BENCHMARK_SUPPORTED=True` 使水印 reasons 减为 `multiple_testing_unsupported`，`comparable` 改 per-run；**范围收窄**：官方指数 pkl 未接入（O-OA13-2），自定义权重基准（O-OA13-3）、图表叠加（O-OA13-1）不在本批；门禁 collect **1930 → 1943** / 全量 **1942 passed + 1 skipped** / mypy **171 files 0** / black **369** / lint **3 kept** / lock exit 0 / coverage **90.41%** / golden **25** 零 diff；feat `5d69221` + CI run `49369312373` 六 job 全绿；两轮独立审计 0 P1；遗留 O-OA13-1..6（新增 O-OA13-5 `sharpe_ratio` 同族退化判据 / O-OA13-6 引擎 mktcap 路径用例绑定） | P3 |
| **P-049** | **舆情接入（sentiment_feed）** | 总纲 L266：公告/新闻，开源数据优先；前置 P-042 已关闭 + Q5 已裁决；**不在关键路径**（关键路径 L277 链不含 049） | **pending（2026-11-20 建行，§3.57 断档第 7 次收口）** | P2 |
| **P-051a** | **策略接线底座：vol/ATR 波动原语 + `apply_sizing` 引擎接线** | 总纲 L268 F5（P-051 四前置 P-044/045/047/050 全 done）+ §3.57 拆批裁决（用户 2026-11-20 确认 a/b/c 三批）；承接 DESIGN_p047 遗留 4 项（波动原语 / `zero_vol` warning / `insufficient_history` / `SizingState` 往返）+ U-P044-3；**波动原语归属接线批 vs DESIGN_p047 L319「P-051 数据层」口径 → 立项时裁决（F-S10-P051-1）** | **✅ 已关闭（2026-11-21，§3.58）：F-S10-P051-1 解结（波动原语归接线批，新模块 `core/volatility.py`）；十步全通过 + 三轮 RULE-5 异构复审（0 P1，2 P2 全收敛）+ Step 8 一致性通过；实测 1040 / golden 22 零重录 / mypy 113·0 / black 157；U-P044-3 触发条件未满足 → 随 P-051b；O-P051a-3 建行** | **P1** |
| **P-051b** | **策略模板库：`strategies/`（网格/趋势/时序动量/均值回归）+ registry** | 总纲 L268 F5 L205-206；硬依赖 P-051a（趋势/时序动量模板消费 vol-target + ATR） | **✅ 已关闭（2026-11-21，§3.59）：十步全通过 + 三轮 RULE-5 异构复审（Step 2 首轮 0 P1 / Step 4 首轮 2 P1+1 P2 → 修 b/c 收敛复验 0 P1 / Step 6 首轮 3 P1+3 P2 → 收敛复验通过）；实测 1091 passed / golden 22 零重录 / mypy 119 files 0 / black 240；U-P044-3 触发条件改写归 P-051c；O-P051a-3 闭合（history 截断 t−1）；S9-1..S9-6 六项实施缺陷修复；提交 `51b5c18` + CI run `44878889635` 四 job 全绿；详见 §3.59** | P2 |
| **P-051c** | **策略生命周期：晋级门（walk-forward→paper→灰度→全量）+ 监控/退役 + 多策略虚拟子账户** | 总纲 L204-210 F5（L205 指名 `core/lifecycle.py`；L207 生命周期流水线；L209 虚拟子账户；L210 可重放审计）；依赖 P-051b（四模板 + registry 已关闭）；承接 U-P051b-15（已触发）/ O-P051a-1 / O-P051a-2 | **Step 2 二轮复审通过（2026-11-21，DeepSeek 修复 → GLM 二轮异构 ✅）：首轮 4 P1+3 P2+2 P3 → 9/9 修复核验 + 二轮 0 P1**；关键订正：E3 `WalkForwardEngine` 实为空壳 → 新增 §4.0 OOS 绩效产出器（倾向 A：Splitter + BacktestAdapter + 复用 `core/metrics.py`）、G2 改双层、新增 G9 / I9 / I10 / U-P051c-12..16；**§11.7 七项裁决锚点充足度**：官方/监管级 = 1/2/3/16，强 = 13（MLflow 官方弃用 Model Stages）；原二手项 4/12 **已由 §11.8 补齐一手文献（R18-R21：Parnas 1972 CACM / Arnott-Harvey-Markowitz 2019 / Brinson et al. 1986 FAJ / Menchero 2005 FAJ）→ 7 项全部具备一手或官方级锚点**；用例 +40~60、pytest 目标 ≥1131；详见 [REVIEW §6](REVIEW_p051c_step2_research.md) → **Step 3 DESIGN 完成（2026-11-21）：[DESIGN_p051c](DESIGN_p051c_strategy_lifecycle.md)，D1-D12 / I1-I11 / 19 项裁决定案（U-P051c-1..16 + 新增 17 切段语义、18 segmented 模式、19 预热段排除）/ 三新模块 core/{lifecycle,oos,virtual_account}.py / ≈53 用例、pytest ≈1144（N-1 修复后追加 U-P051c-20，合计 20 项）；**Step 4 异构复审（2026-11-21，GLM，异构 ✅）：首轮 1 P1（F-D1 D6 视图构造规格缺口）+ 2 P2（F-D2 decay |IS|≈0 误判、F-D3 段语义未定义）+ 4 P3，详见 [REVIEW_p051c_step4](REVIEW_p051c_step4_design.md)，**7 项已全部修复（2026-11-21）：F-D1 → D6.1 三约定 + 新增 U-P051c-19（预热段排除）/ F-D2 → decay NaN→HOLD(insufficient_signal) / F-D3 → 段公式 pv[max(a-1,W):b+1] + 短窗 HOLD / F-D4..F-D7 文字；O 组 8→11、合计 53、pytest ≈1144；**二轮复审（GLM）：未通过——2 P1（N-1 `strategy_min_history` 插件架构下不可实现，四模板 min_rows 均为实例配置函数且 Protocol 无属性；N-2 D6.2 伪码与 `WalkForwardSplitter` 实际 API 不匹配：`split()` 无参返回 `WalkForwardWindow` 四 Timestamp、`test_dates` property `freq="B"` 重建日期≠真实交易日）+ 2 P3（N-3 图注残留 / N-4 run_engine 无规格）→ **严重度重估：N-4 升 P1（`initial_capital=1.0` vs `commission_min=5.0` → 全程空仓 → OOS 指标全 0 → 晋级门静默失效），实为 3 P1 + 1 P3；分析见 [REVIEW §8](REVIEW_p051c_step4_design.md) → **已按方案全部修复（2026-11-21，[REVIEW §9](REVIEW_p051c_step4_design.md)）：N-1 → D6.1 方案 A（`min_history` 显式参数）+ U-P051c-20 / N-2 → D6.2 按实 API 重写（`split()` 无参、`WalkForwardWindow` 四 Timestamp、禁用 `test_dates`、`searchsorted` 真实交易日）/ N-4 → `run_engine` 规格 + `initial_capital` 默认 1e7 + `<1e6` 抛错 / N-3 → 图注；§0 补 U-P051c-18，裁决 20 项**；**三轮定点核验通过（2026-11-21，GLM，[REVIEW §10](REVIEW_p051c_step4_design.md)）：4 项回执落盘一致 + 回执行号重验 4 组全真（config L194/L408、四模板 require_history、walk_forward L51-65/L111-153）+ D6 语义自洽推演；2 P3 同步残留（D6 总览签名未同步 min_history/initial_capital、出口条件 19→20 项）已顺手修正 → **Step 4 关闭（0 P1）；Step 5 IMPL 实施方案完成（2026-11-21）：[IMPL_p051c](IMPL_p051c_strategy_lifecycle.md)——三新模块 `core/{lifecycle,oos,virtual_account}.py` 逐处代码 + 引擎装配实证（factor_files=[] + 注入 combiner + `set_signal(weights)`，engine_v2 L243-251/L1338）+ I/O 边界澄清（临时目录，I1 脚注）+ U-P051c-18 裁决不做 segmented + 6 项 DESIGN 缺口补齐（warmup_days/is_oos_decay/account_total/allocate 语义/HOLD 落记录/LifecycleError 归属）+ 53 用例映射；**Step 6 异构复审首轮（2026-11-21，GLM，[REVIEW_p051c_step6_impl](REVIEW_p051c_step6_impl.md)）：1 P1+4 P2+3 P3——F-I1 HOLD/LEGAL 矛盾（重放必崩）、F-I2 O 组零窗口、F-I3 E 组 GO 必败、F-I4 D1/C-6 文档矛盾、F-I5 IC 口径漂移、P3×3；→ 复核 8/8 属实 → 8/8 修复（DESIGN 回写 D1 例外/I1 例外/D6.2 临时目录脚注/§3 三字段；IMPL 修 HOLD 特判、显式小窗口 splitter、E 组非等权 GO、IC dropna 口径、gate 返回语义、oos_dates 去锚点、allocate 撤资保护、dm 只读断言）→ 定点复验 8/8 通过 → **二轮异构复审（GLM，[REVIEW §7](REVIEW_p051c_step6_impl.md)）：机制层 0 P1（F-I1 闭环成立 / 窗口算术重算吻合 / 三处回写无冲突 / IC 口径与 stats.py 等价 / 连带新断言 5 项全验：GateDecision.target L119、MetricsResult.n_periods L46、views_from_data returns_window=0 默认 L279-285、KILL_from_demote 内部标记自洽、apply(RETIRED,HOLD) 一致）+ 测试设计 1 P2+2 P3（O-2-1 E 组 GO 仍不可达：判据 8「ic_series 空→追加 ic」无条件触发，C-10 `<10 跳过` 在 2 标的 fixture 恒触发——F-I3 只修权重未修标的数 → 已修 12 标的 fixture；O-2-2 oos_dates else 防御分支语义坑 → 已删；O-2-3 I1 笔误 → 已改，均核验方顺手修正）→ **Step 6 关闭（机制层 0 P1/P2），用例仍 53 / pytest 1144；Step 7 CHECKLIST 完成（2026-11-21，[CHECKLIST_p051c](CHECKLIST_p051c_strategy_lifecycle.md)）：M10+T7+C6+I11+D12 = 46 项断言行号可核对，全部 `[待 Step 9]`（RULE-1 禁预填），基线 pytest 1091/golden 22/mypy 119·0/black 240 → 目标 1144/22/122·0/247；**Step 8 一致性通过（2026-11-21，GLM）：20 项裁决 §0 齐全/组数 53 四文档一致/契约三字段与签名一致/D6.2↔_segment 等价/门禁口径 122·247 一致，4 项 P3 修正（R-1 E② 循环断言保 53/1144、R-2 删 lifecycle 死常量 EPS_SHARPE、R-3 DESIGN 头部状态链+D10 draft→HOLD 补注、R-4 RESEARCH Step5 行清理），待 Step 9 TDD+门禁** → **Step 9 执行完成（2026-11-21）：三新模块 `core/{lifecycle,oos,virtual_account}.py` + 四测试文件落盘，53 用例全绿（lifecycle 29 / oos 11 / virtual_account 10 / end_to_end 3）；门禁实测 pytest **1144** / `-k golden` **22** 零重录 / mypy **122 files 0** / black **247 unchanged** / tests **124** / core **48**；CHECKLIST 46 项全部 ✅（`[待 Step 9]` 清零）；M10 零改动清单 `git diff --stat` 空。**Step 10 完成：提交 `45e133b`（feat(P-051c)：15 files +4184/−1，`53db4f7..45e133b` 已推送）+ CI run `44895295314` 四 job 全绿（lock-check + test 3.10/3.11/3.12，2026-11-21）。批次关闭** | P2 |
| **P-052** | **实盘安全闸门：kill switch/网关事前风控/账户熔断/合规报告/审计** | 总纲 L269（§3.0 S1-S7）；前置 P-043 done | **✅ 已关闭（2026-11-21）**：[RESEARCH_p052](RESEARCH_p052_live_safety_gate.md)（代码面 17 条实证 G1-G9 缺口；一手取证：证监会公告〔2024〕8 号 + 上证发〔2025〕52 号全文核验——高频 ≥300 笔/秒 或 ≥20000 笔/日、四类异常交易、报告 6 类字段+高频额外 3 项+**第十五条第二款 20 年记录保存**；券商外接新规 2026-08-28 备案制；《证券法》137 条 20 年；境外锚点 SEC 15c3-5 / MiFID II RTS 6；**S4「≤1 笔/秒、≤1000 笔/日」确认为 D2 项目内部默认值**）；[REVIEW_p052_step2](REVIEW_p052_step2_research.md)（GLM-5.3-Flash 异构 ✅ **0 P1**，2 P2 + 5 P3 全修）；[DESIGN_p052](DESIGN_p052_live_safety_gate.md)（三新模块 + 5 Guard + EventLog 审计常量 + 最小 `live/` + runbook；D1-D14 + I1-I12 + 70 例映射，pytest 目标 ≥1214）；**10 项未决全部闭环**：U-P052-1/2/4 用户裁决 = 方案 A（2026-11-21），U-P052-5/9 由 D2 落定，余 5 项 Step 3 工程口径定案；**Step 4 DESIGN 异构复审通过（2026-11-21，GLM-5.3-Flash，异构 ✅）：1 P1 + 6 P2 + 8 P3 → 15/15 全修回写**——F-D1 cancel_all 与 Bridge 实际 API（`cancel_orders(asset|None)->int`，live_bridge.py L97-107）失配、F-D2 pre_trade_check 补 account_id/strategy_id、F-D3 AUDIT_* 收敛 event_log.EventType 单一定义、F-D4 reason→state 映射（daily_loss/max_drawdown→DERISK_ONLY、consecutive_rejects→HALTED）、F-D5 live 禁 import filter（总纲 L286 允许边不含）、F-D6 OrderRateGuard 等号边界+分母口径、F-D7 FaultPolicy.max_retries（I10）；详见 [REVIEW_p052_step4](REVIEW_p052_step4_design.md)；70 例与 pytest ≥1214 目标不变；**Step 5 IMPL 实施方案完成（2026-11-21）：[IMPL_p052](IMPL_p052_live_safety_gate.md)——13 项变更逐处代码（三新 core 模块 250/80/230 行 + GuardContext 9 字段 + 5 Guard + `live_safe()` + GuardPlugin `on_error` + EventType 8 常量 + `AuthConfig` + 最小 `live/` 三文件 + runbook + tests.yml 增 `live`），C-1..C-15 实施澄清，D-1..D-6 偏差待 Step 6 复核（D-1 熔断严重度优先防 HALTED 被日亏损降级 / D-4 新增 `update_equity` / D-5 拒单不双轨 HALT），RUNBOOK 已落盘（[RUNBOOK_p052](RUNBOOK_p052_fault_handling.md)），70 例分文件映射，门禁目标 1214 / 22 / 125·0 / 261；**Step 6 IMPL 异构复审通过（2026-11-21，GLM-5.3-Flash，异构 ✅）：1 P1 + 2 P2 + 4 P3 → 7/7 全修回写**——F-I1（P1）pre_trade_check 未按开/平方向分流（默认 kill 与 DERISK_ONLY 阻断平仓，违反 S1「只停开仓」；已按 intent.action property 方向分流）、F-I2 秒级限速 {sec-1,sec} 滑窗求和致实际 1 笔/2 秒（改当前秒桶）、F-I3 熔断权益基准不持久化跨重启日亏损被遗忘（schema 扩四字段）、F-I4..F-I7（DESIGN §3.3 同步 / ts 预留 / 字符串注解 / 先 black 后 check）；D-1..D-6 偏差全部采纳（D-1 熔断严重度优先已回写 DESIGN §3.2/§4 D4）；详见 [REVIEW_p052_step6](REVIEW_p052_step6_impl.md)；70 例与 pytest ≥1214 目标不变；**Step 7 CHECKLIST 完成（2026-11-21）：[CHECKLIST_p052](CHECKLIST_p052_live_safety_gate.md)——M12+T9+C6+I12+DG9+D14 = 62 项断言（I1-I12/D1-D14/D-G1..D-G9 全覆盖），全部 `[待 Step 9]`（RULE-1 禁预填），基线 1144/22/122·0/247/124/48 → 目标 1214/22/125(128)·0/261/132/51；**Step 8 四文档一致性通过（2026-11-21，GLM-5.3-Flash，异构 ✅）**：RESEARCH/DESIGN/IMPL/CHECKLIST 交叉核对——用例映射 14+9+10+15+6+10+4+2=**70**、门禁目标 1214/22/125(128)·0/261/132/51、I1-I12/D1-D14/D-G1..D-G9 编号链一致；5 处 P3 残留修复（DESIGN §2 topology compliance 行移除 AUDIT_* 常量→审计常量唯一落 event_log（F-D3/D-2）、§3.1 decide_fault docstring 拒单去 HALT 双轨（IMPL D-5 单轨）、§3.3 定名 ledger_to_dict/ledger_from_dict（IMPL D-3）、CHECKLIST §5 DG1/DG4/DG7/DG8 对齐 DESIGN D-G1/D-G4/D-G7/D-G8 原文、原 DG8「先 check 后 record/秒桶」语义移入 D8 行承接）；**Step 9 TDD+门禁完成（2026-11-21，DeepSeek-V4.1-Flash）**：落码 13 项变更（`core/safety.py`/`core/circuit_breaker.py`/`core/compliance.py` 三新模块；`guard_pipeline` 9 字段+5 Guard+`live_safe()`；`engine_plugins` `on_error`；`event_log` 8 审计常量+`AUDIT_EVENT_TYPES`；`interfaces` `AuthConfig`；`live/` 三文件；`tests.yml`+`spec_runner_adapter` mypy 含 `live`）+ 8 测试文件 **70 例**（14+9+10+15+6+10+4+2）全绿；门禁实测 pytest **1214** / golden **22**（零重录）/ mypy **128 files 0** / black **261 unchanged** / `tests/*.py` **132** / `core/*.py` **51**；CHECKLIST **62 项全部 ✅**（[CHECKLIST_p052](CHECKLIST_p052_live_safety_gate.md)）；3 处测试断言按实际 API 校正（A6 重复键为 `TypeError`、L5 guard 消息文本、L8 ACCOUNT 级需账套上下文）；**Step 10 完成：提交 `e9e945f`（feat(P-052)：29 files +4782/−3，`1f950c6..e9e945f` 已推送）+ CI run `44907147703` 四 job 全绿（lock-check + test 3.10/3.11/3.12，2026-11-21）。批次关闭** | P2 |
| **P-053** | **交易通道网关：先过通道可行性门；qmt/broker_api/ctp 三桥 + ledger + reconcile** | 总纲 L270（F6）；前置 P-043/044/050/052；已裁决 D1/D4 | **✅ 已关闭（2026-11-22）**：**Step 1-10 完成（§3.60）**：[RESEARCH_p053](RESEARCH_p053_trading_gateway.md)（通道变局一手取证 + G1-G11 + 方案 A）/ Step 2 复审 PASS（[REVIEW_p053_step2](REVIEW_p053_step2_research.md)）/ [DESIGN_p053](DESIGN_p053_trading_gateway.md)（**13 模块 / 86 例 / D1-D16 / I1-I12**；U-P053-1..11 全定案：SimNow 首连、SQLite 账本、只查询不重发、G11 日历+公司行为、零新依赖）/ Step 4 复审 PASS（[REVIEW_p053_step4](REVIEW_p053_step4_design.md)，3 P1+5 P2+6 P3 全修复）/ [IMPL_p053](IMPL_p053_trading_gateway.md)（13 文件逐处代码 + C-1..C-12 澄清 + 86 例映射 + 三组实施序）/ Step 6 复审 PASS（[REVIEW_p053_step6](REVIEW_p053_step6_impl.md)，**5 P1+8 P2+4 P3 全修复**并回写 IMPL/DESIGN）/ [CHECKLIST_p053](CHECKLIST_p053_trading_gateway.md)（**M13+T10+C7+I12+D16+F17 = 75 项全部 ✅**）/ **Step 9 落码 13 文件 + 9 测试 86 例；门禁 1300/22/141·0/283/141/51/16 全绿** / Step 10 验收 PASS（[REVIEW_p053_step10](REVIEW_p053_step10_acceptance.md)：异构复审 22 发现 → **7 修复 + 4 订正 + 6 登记（U-P053-15..20）**，0 P1 残留，门禁重放零回归，总评 A+）；**Step 10 完成：提交 `7f01b84`（feat(P-053)：31 files +7337/−1，`2064ae6..7f01b84` 已推送）+ CI run `44987704764` 四 job 全绿（lock-check + test 3.10/3.11/3.12，2026-11-22）。批次关闭** | P2 |
| **P-054** | **FastAPI+WS 服务层** | 总纲 L271（F7）；前置 P-053 + §7.9；硬前置 U-P053-17/18 | **✅ 已关闭（2026-11-22）**：**Step 1-10 完成（§3.61-§3.75）**：[RESEARCH_p054](RESEARCH_p054_service_layer.md) + 风险锚点调研（[RESEARCH_p054_risk_anchors](RESEARCH_p054_risk_anchors.md)）/ Step 2 复审 PASS（[REVIEW_p054_step2](REVIEW_p054_step2_research.md)）/ [DESIGN_p054](DESIGN_p054_service_layer.md)（**D1-D20 + Q1-Q20 裁决链；单 writer + N reader、store v2、outbox→Streams→单消费者→Pub/Sub**）/ Step 4 复审 PASS（[REVIEW_p054_step4](REVIEW_p054_step4_design.md)）/ [IMPL_p054](IMPL_p054_service_layer.md)（偏差 D-1~D-20）/ Step 6 复审 PASS（[REVIEW_p054_step6](REVIEW_p054_step6_impl.md)）/ [CHECKLIST_p054](CHECKLIST_p054_service_layer.md)（**M18+T10+C8+I17+D20+F15 = 88 项全部 ✅**）/ **Step 9 落码 services 12 文件 + live 3 新增 6 改 + 10 测试 120 例；门禁 1420/22/157·0/309/151/51/19/12 全绿** / Step 10 验收 PASS（[REVIEW_p054_step10](REVIEW_p054_step10_acceptance.md)：F7 五项 + 延迟基准 1k/10k p99 亚毫秒 + 异构复审 **0 P1/4 P2 全修/3 P3 登记**，门禁重放零回归）；**Step 10 完成：提交 `d7a0c8a`（feat(P-054)：47 files +8288/−1567，`a67a26b..d7a0c8a` 已推送）+ CI run `45040151495` 三 job 全绿（lock-check + test 3.11/3.12；矩阵随 Python 3.11 基线自四 job 收敛，2026-11-22）。批次关闭** | P3 |
| **P-055** | **微服务拆分** | 总纲 L272；前置 P-054（✅ 已关闭） | **Step 1-10 完成（2026-11-23，基线 `e67ebbe`）**：[RESEARCH_p055](RESEARCH_p055_microservices.md) + 决策专项 [RESEARCH_p055_decision_anchors](RESEARCH_p055_decision_anchors.md)——发现 G1-G19（**P1×8**：consumer 未启动 / heartbeat+readiness / market 只跑一次 / 部署资产回测化 / import-linter 缺失 / 跨进程基准缺失 / **WS 零端点（复审新增）** / **api_worker 入口不可启动（复审新增）**）；推荐 **A 部署化模块化单体**；**用户裁决 A/A/A/A 定案**；Step 2 异构复审 PASS（G1-G16 16/16 属实 0 幻觉 + 引用链合规 + 新增 G17-G19 回写，[REVIEW_p055_step2](REVIEW_p055_step2_research.md)）；**Step 3 DESIGN 完成**（[DESIGN_p055](DESIGN_p055_microservices.md)：Mode S/R 拓扑、运行时补齐、G17 双 Hub WS、G18 入口修复、部署编排、import-linter 3 契约+负例、跨进程基准四段；U-P055-3/5/7/8 定稿 A）；**Step 4 设计复审 PASS**（[REVIEW_p055_step4_design](REVIEW_p055_step4_design.md)：29 项引用对码 0 幻觉，文档级 0 P1，P2×6 已回写——C3 契约补 ws_routes、uvicorn 行号引用修正、metrics 13 指标族、心跳值 `<ts>:<pending>` 约束、收尾补 `heartbeat.stop()`）；**Step 5 IMPL 完成**（[IMPL_p055](IMPL_p055_microservices.md)：B0-B3 逐处代码 + C-1..C-18 + **外部锚点 A1-A12** + 社区实践采用/拒绝对照 + 5 新测试文件映射 + 读数 15 项命令化）；**Step 6 IMPL 异构复审 PASS**（[REVIEW_p055_step6_impl](REVIEW_p055_step6_impl.md)：V1-V16 对码全过 + 外部锚点 A1-A12 复检；P1×1（anyio `run_sync` 不转发 kwargs + `snapshot_and_stream` keyword-only，两种调用写法均 TypeError → 改 `functools.partial`）+ P2×2（`AsyncRedisBus.close()` 已存在 bus.py#L163-164 → bus.py 零改动；`ConsumerLoop` 属性名 `self._consumer`/无 `self.batch`）+ P3×3（`run_embedded` 为改写 stub / redis 在主依赖非 `[services]` / QueryScheduler 签名留 Step 9）——6 处当场回写 IMPL，修复后文档级 0 P1）；**Step 7 CHECKLIST 完成**（[CHECKLIST_p055](CHECKLIST_p055_microservices.md)：**M16+T6+C10+I12+D14+G19+F7 = 84 项断言**，实测列全部 `[待 Step 9]`，基线 1420/22/120/157·0/309/151/51/19/12 → 目标 ≥1437/22/≥120/159·0/≥316/≥156/51/19/13）；**Step 8 四文档一致性通过**（9 处 P3 修正：IMPL §3.2 `self.batch` 残留 / §3.4 aclose 残留 / §6 步 1 用例口径 / §10 状态链；DESIGN §11.6 tests ≥156 统一 + §16 状态链；CHECKLIST M7 版本口径 `>=2.0,<3` + DoR 去互指 + 读数前缀 + F6 择一口径；`orders_limit` 无残留 D-9 闭合）；**Step 9 TDD + 门禁完成**（B0-B3 落码 + 19 例新测试；实测 **1439 / 22 / 120 / 159·0 / 319 / 156·13·51·19 / lint 3 kept / lock / compose / 结构零 diff**；C3 `allow_indirect_imports=true` 与 `lint-imports` console script 两处校准；bench 实跑缺 Redis → Step 10）；**Step 10 验收 PASS**（M13 真实 Redis 双轮实跑三零：1k/10k `dropped=0`/`pending_after=0`/`unsent_after=0`，T4 p50 1.21/1.22 ms；读数 10 **0.00% 单核**、读数 11 **200/503 `stale_*`**、O3 **0.47 s exit 0**；实跑修 **F-B1/B2/B3/B9 四个 P1 + F-B5 harness 三缺陷**，新增 2 例 → 21 例；门禁 **1440 passed/1 skipped** / 22 / 120 / 159·0 / 319 / 156·13·51·19 / lint 3 kept / lock / compose / 结构零 diff，见 §3.85）。**P-055 十步全部完成——提交 `8f8b912`（39 files +5832/−34）已推送；CI run `45132788783` 四 job 全绿（lock-check / test 3.11 / test 3.12 / arch-check，2026-11-23）。批次关闭** | P3 |
| **P-056** | **CTP 期货/月差** | 总纲 L273；前置 P-050/053 | **pending（2026-11-20 建行）** | P3 |
| **P-057** | **regime 自适应深化（HMM + 参数集切换）** | 总纲 L274；前置 P-051 | **pending（2026-11-20 建行）** | P3 |
| **P-058** | **截面多空/月差模板** | 总纲 L275；前置 P-050/051/056 | **pending（2026-11-20 建行）** | P3 |
| **P-060a** | **模拟数据驱动的模块级三层验证（第一批：core 单元 54 例）** | 总纲外追加（P-060 拆 a/b/c，U-P060-2）；**T1**（新增 `tests/`） | **done（2026-11-24）**：54 例（execution_cost 10 / factor 16 / rebalance 17 / diagnostics 7 / event_log 4）；collect **1503 → 1557**；covA 四包 **88.07%**（core 89.56%）；CHECKLIST **62/62 ✅**；commit `4bb9eaa` + 关闭回填 `fdd3adf`；CI run `45325309685` 四 job 全绿；详见 §3.111 | P2 |
| **P-060b** | **模拟数据驱动的模块级三层验证（第二批：services/live 集成 38 例）** | P-060 三批拆分（U-P060-2）；DESIGN_p060 §5 卡片已冻结（T-B01..B19 / 5 测试文件）；**T1** | **done（2026-12-02，Step 1-10 全通过）**：5 测试文件 **38 例**（market_gateway 13 / bus 7 / worker 5 / ws_api 6 / adapters 7）；collect **1652 → 1690** / `-k p060` **92** / 全量 **1689 passed + 1 skipped** / golden **22 零重录** / p059 **63** / mypy **167·0** / black **343 → 348** / covA 四包 **89.96%**（services **86.17%** / live **91.91%** / market_gateway **100%**）；零生产改动；CHECKLIST **50/50 ✅**（[CHECKLIST_p060b](CHECKLIST_p060b_module_verification.md)）；Step 6/8 异构复审 PASS-WITH-COMMENTS；commit `7aae4d2`；CI run **46814693177** 四 job 全绿；详见 §3.119 | P3 |
| U-P060b-1 | API 未捕获异常是否落 `event_log` 审计（T-B16 偏差 D-B1） | [IMPL_p060b §3](IMPL_p060b_implementation.md) + [CHECKLIST_p060b §5](CHECKLIST_p060b_module_verification.md)；`services/api.py` 无全局 exception handler，500 仅默认行为 | **pending（2026-12-02 建行；P3 决策，本批不改生产）** | P3 |
| **P-060c** | **模拟数据驱动的模块级三层验证（第三批：全量层 12 例 + 覆盖率脚本 + 分类清单 + 分支覆盖首采）** | P-060 三批拆分；DESIGN_p060 §6（T-C01..C04）；交付 `scripts/coverage_snapshot.py` + `docs/coverage_baseline.json` + 模块分类 106/106 + 分支覆盖首采（`source=p060c-first`）；**硬前置 P-060b** | **pending（2026-11-25 建行；⚠️ P-061 已新增 2 源 + 4 测试文件改变覆盖率分母，重采基线须基于 P-061 之后 HEAD）** | P3 |
| G-P060-13 | `factor` 单文件 **76.7%**（211/275）低于 ≥80%，差 9 行；主体 `FactorCombiner.combine`（[factor.py](../core/factor.py#L514-L566)，53 行）不在 T-A06..A10 卡片范围 | [CHECKLIST_p060a §7](CHECKLIST_p060a_module_verification.md)（F-15 / U-P060-9）；登记不放宽 | **pending（关闭路径 = P-060c 补 2 例：`combine({})` → ValueError / Series-DataFrame 合成 + 权重缺省 warning；待用户裁决）** | P3 |
| U-P060-7 | CI 是否接入覆盖率 artifact | [CHECKLIST_p060a §7](CHECKLIST_p060a_module_verification.md) DD7；本批不改 `.github/workflows/` | **pending（决策；三批稳定后再议，沿 U-P061-6 同型）** | P3 |
| U-P060-10 | 未知 `execution_price_type`（非枚举）时，解析层正确回退开盘价，但**成功日志读 `.value` 抛 `AttributeError` → 订单失败** | [execution.py:366](../core/execution.py#L366)（已复核确证：L236-278 分支走 `else` 降级，原 L366 `self.execution_price_type.value` 崩溃）；[CHECKLIST_p060a §7](CHECKLIST_p060a_module_verification.md) Step 6 裁决「不锁定缺陷、另登 P3」 | **done（2026-11-25）**：两处硬读改 `getattr(..., "value", ...)`（构造日志 L201-205 / 成功日志 L368-373）；T-A03b 由「仅解析层断言」扩展为**实走 `execute_order` 成功路径**；`-k p060a` 54 passed / 全量 1593+1 / mypy 162·0 / black 336 / golden 22；详见 §3.113 | P3 |
| **P-061** | **全周期可追溯性与可视化审计（trace 采集 + 对齐报告 + 单文件 HTML 视图）** | 用户 2026-11-24 分析需求；**T1**（新增 `core/trace.py` + `scripts/trace_report.py` + engine S1-S8 只读 seam） | **done（2026-11-24，Step 1-10 全通过）**：37 例（T-A 10 / T-B 15 / T-C 8 / T-D 4）；collect **1594**；`core/trace.py` 94.53%；CHECKLIST **64/64 ✅**；Step 10 验收 PASS-WITH-COMMENTS（唯一 P3 F-S10-P061-1 当轮闭合）；commit `7bf6b38`/`64552d6`/`cc36422`/`05f627b`/`03222e3`；CI run `45412361688` 四 job 全绿；详见 §3.112 | P2 |
| **P-062** | **search 自动登记 + trial ledger（承接 U-P051b-8 的 O-1/O-2）** | [CHECKLIST_u_p051b_8 §10](CHECKLIST_u_p051b_8_trials_multiple_testing.md)（O-1 `batch_backtest` 自动登记 / O-2 逐条 ledger）；**T1**（`batch_backtest` 三入口 + 新 ledger 载体 + 引擎回填 seam） | **done（2026-12-15，Step 1-10 全通过）**：[RESEARCH_p062](RESEARCH_p062_search_trial_registration.md)（Step 2 异构复审 0 P1 / 2 P2 / 4 P3 全落回）→ [DESIGN_p062](DESIGN_p062_search_trial_registration.md)（D-14 / INV-12 / T-16 / L10 / R-6 / N-8；Step 4 **反方复审 PASS-WITH-COMMENTS**：0 P1 / 6 P2 / 6 P3 全落回 §12——内存预算 / param_id sanitize / backfill schema 统一 / 错误归类定义 / factors 路径绝对重设 / summary 键集；归因扭曲 0；覆盖缺口 10 项并入既有 16 例；门禁算术核对全过）→ [IMPL_p062](IMPL_p062_search_trial_registration.md)（Step 5：C-1..C-7 / S0-S4 红绿链 / **11 接口签名+回退点** / T-16 / T-R8 基线实测 / G9 目标 / **低效排除表 12 行** / DV-4 预登记；闸门目标 collect **1975** / 全量 **1974+1** / mypy **173·0** / black **373**）→ Step 6 复审 **PASS-WITH-COMMENTS**（0 P1 / 3 P2 / 4 P3 当轮落盘：backfill 扁平 schema 统一 / 失败 attempt 占 backfill 行 / R 编号跨映射；+ import 补齐 / L 行映射 / 映射计数 52 更正；机械验证 collect **1959** / black **371** / mypy **172·0** / lint **3 kept** / lock **exit 0** / 版本探针全过，见 [IMPL_p062 §12](IMPL_p062_search_trial_registration.md)）→ [CHECKLIST_p062](CHECKLIST_p062_search_trial_registration.md)（Step 7：DoR **R1..R11 逐条实测** / DoD D1..D10 / C-1..C-7 / T-1..T-16 + T-R1..T-R8 / L1..L10 / G1..G9 / §7 红→绿占位（Step 9 回填）；**破锁面 0**（不改既有测试）；Step 7 现场复核 collect **1959** / golden **25** / T-R **6·16·10·13·4·11·9·9**）→ Step 8 一致性校验 **PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 1 P3 当轮落盘：**DESIGN §9 补列 O-9 真值源** + ADR-0010 反向引判不适用 + 子代理形态披露；编号对读 0 悬空 / 四文档互引互逆 / 五术语逐字一致 / 基线读数四文档逐字一致，见 [CHECKLIST_p062 §11](CHECKLIST_p062_search_trial_registration.md)）→ **Step 9 TDD 落码完成**（S1 红 `exit 2 / 1 error / 0 collected` → S2 `4 passed / 12 failed` → S3a `16 passed`；C-1 `core/trial_ledger.py` 244 行 / C-2 `batch_backtest/engine.py` +280−5 / C-3 `core/engine_v2.py` +34−2 / C-4 `core/manifest.py` +7−2 / C-5 新测试 734 行 16 例；门禁 G1 **1975** / G2 **16 passed** / G3 **1974 passed + 1 skipped** / G4 **173·0** / G5 **373** / G6 **3 kept** / G7 **exit 0** / G8 **90.52%**（`trial_ledger` **95%**，133 stmts / 6 miss）/ G9 **25**；T-R1..T-R8 6·16·10·13·4·11·9·9 全绿；N-1..N-8 零 diff；DV-5/6/7 新增；见 [CHECKLIST_p062 §7](CHECKLIST_p062_search_trial_registration.md)）→ **Step 10 批次关闭**（RULE-5 反方定点复审 general-purpose 子代理 **0 P1 / 2 P2 / 5 P3** 当轮落盘 + 验证轮 S10-F1/S10-F2 修复后 **16 passed / 全量 1974+1 / mypy 173·0 / black 373** 终态复跑；feat `773d1b9`（7 files +1406/−9）→ CI run **49576717858** 六 job 全绿；详见 §3.161） | P2 |
| **P-063** | **P-062 遗留 O-1..O-9 排期登记（台账收口）** | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md)（P-062 关闭时遗留项未在 §1.4 建行）；**T3**（Layer-0 纯文档：`docs/PROGRESS.md` + `docs/CHECKLIST_p062_search_trial_registration.md` + `CHANGELOG.md`；零代码 / 零测试 / 零门禁） | **done（2026-12-16，T3 轻批）**：新增 O-P062-1..O-P062-9 + U-P062-1 共 10 行（5 pending / 5 观察）；CHECKLIST §10 加排期处理注记；现状锚点（@`df2b75c`）与触发条件见各行；详见 §3.162 | P3 |
| O-P062-1 | search resume / 断点续跑 | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-1 + [DESIGN_p062 §9](DESIGN_p062_search_trial_registration.md) O-1；现状显式拒绝：`batch_backtest/engine.py:307-308` 抛 `NotImplementedError`、`core/trial_ledger.py:136` `SearchOptions.resume`、`:185` 提示「resume 未实现，见 O-1」；D-7 裁决本批拒绝 | **pending（2026-12-16 建行；后续批次，前置 = 幂等语义 + 崩溃恢复设计；触发条件 = 长搜索被中断需续跑）** | P3 |
| O-P062-2 | 并发写 ledger（`max_workers` 现为串行） | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-2；现状：`batch_backtest/engine.py:70,83` 仅存储 `max_workers`、`:135-146` 循环串行；`core/trial_ledger.py:189-196` JSONL 追加无锁 | **观察（2026-12-16 建行；条件触发 = 接线 `max_workers` 并行执行时须落文件锁；不立项）** | P3 |
| O-P062-3 | `data_fingerprint` 大 pkl 启动成本 | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-3；现状 `core/trial_ledger.py:88-105` 每次 search 对 9-10 个文件逐个 sha256（未缓存），成本随数据文件体积线性增长 | **pending（2026-12-16 建行；优化候选，触发条件 = 大仓 search 启动耗时显著时）** | P3 |
| O-P062-4 | 回填重绘 charts 的 O(N) 成本 | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-4；现状 `core/engine_v2.py:2395-2411` `refresh_results` → `_generate_results` → `generate_report`（重绘图表）；D-11 接受本批成本 | **pending（2026-12-16 建行；大网格后续可做轻量刷新，触发条件 = 回填耗时显著时）** | P3 |
| O-P062-5 | 有效独立试验数（相关性修正） | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-5；现状 `core/trials.py:53-68` `TrialsContext` 仅携带汇总标量、`evaluate_trials` 直接消费 `n_trials`（`:269`），无相关性修正；逐 trial 收益序列未落 ledger | **pending / 部分承接（2026-12-17 更新）**：P-064c M4 已交付核心能力（`core/calibration.py` `TrialReturns` + `returns.npz` sidecar（`SearchOptions.persist_returns` opt-in）+ `estimate_neff`（li_ji/PR/ONC）+ `deflated_sharpe_ratio_effective`（显式 `n_eff`））；`evaluate_trials` 仍直接消费 `n_trials`、声明/水印未接线（B-7a 保持，见 O-P064c-7，待 B-7b） | P3 |
| O-P062-6 | `isolate_outputs=False` 时覆盖风险（G-5 复现） | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-6；已接受残余：`tests/test_p062_search_trial_registration.py:588-610` T-10 显式断言不隔离路径（产物在 base + ledger 同路径） | **观察（2026-12-16 建行；已接受残余，不立项；契约 = 需 per-trial 产物须保持默认 `isolate_outputs=True`）** | P3 |
| O-P062-7 | 内存 O(N)：无 `shared_dm` 时 N × 数据集 | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-7；现状 `batch_backtest/engine.py:304-305` docstring 警告（启用登记保留全部成功 engine 引用）；不强制 | **观察（2026-12-16 建行；已接受（docstring 警告），不立项；契约 = 大批量网格必须传共享 `data_manager`）** | P3 |
| O-P062-8 | 网格重复参数值 → `param_id` 撞键（results 覆盖 + ledger 双记；隔离承诺同步失效） | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-8 + [DESIGN_p062 §9](DESIGN_p062_search_trial_registration.md) O-8；D-3 裁决不去重；Step 10 F-R5-1 补披露（同 `param_id` 两 trial 落同一隔离目录、末条覆盖首跑产物） | **观察（2026-12-16 建行；已接受（调用方契约自负），不立项；触发条件 = 调用方需去重时另设计）** | P3 |
| O-P062-9 | `_create_factor_config` 的 `factor_data` 参数未使用（既有事实） | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) O-9；现状 `batch_backtest/engine.py:152-155` 取 `factor_data` 后传入 `:167-176` `_create_factor_config` 但函数体未使用（因子批不应用因子数据）；候选 = 删未用参数（纯清理）或接线 factor_data（行为变更） | **pending（2026-12-16 建行；独立 P3 小批候选，先裁决方向）** | P3 |
| U-P062-1 | Step 2 记录的 TSP `docs/mining.md` 不在仓内（S7 降 T3） | [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md)；[RESEARCH_p062](RESEARCH_p062_search_trial_registration.md) | **观察（2026-12-16 建行；本批不重开调研；触发条件 = 后续需 T1 支撑时回 Step 1 补源）** | P3 |
| **P-064** | **选择偏差机制（§14 M1-M8）+ 嵌套 walk-forward 增量（承接 U-P051b-11）** | [RESEARCH_p051b §14](RESEARCH_p051b_strategy_templates.md)（M1-M8；§14.6 推荐最小集 M1→M3→M7→M2）+ [APPENDIX_tsp_reuse_analysis P1-C](APPENDIX_tsp_reuse_analysis.md)（嵌套 walk-forward / purge+embargo / `selected`·`cross`·`benchmark` 三类证据行 / 稳健分 / 五项发布门槛；T3 转引，上游 `docs/mining.md` 不在仓内 → U-P062-1）；**T1**（涉及 `core/oos.py` / `core/walk_forward.py` / `core/lifecycle.py` / `core/trials.py` / `core/validation.py` / `core/trial_ledger.py` 等运行时） | **Step 1 调研完成（2026-12-16）**：[RESEARCH_p064](RESEARCH_p064_selection_bias_mechanisms.md)——E3 事实 **25** 条 @`f6eb4b0` + E2 探针 **4 组**（P01 滚动折 train 覆盖前折 test 重叠 15 日 / P02 `evaluate_strategy` 单次 run + 切段无嵌套 / P03 纯噪声数据仍 `corrected=True` 且水印移除、无负对照 / P04 `WalkForwardEngine` 空壳占位）+ 外部来源 **10** 行（9 T1 + 1 T3）；关键结论 K-1..K-7（每条 ≥2 独立来源且 ≥1 T1）；缺口 G-1..G-14（P1：G-7 无 M7 / G-9 无嵌套 / G-10 折间泄漏 / G-11 无证据行·稳健分·门槛）；方案 B1-B10 / 未决 U-1..U-12（**U-1 用户裁决 2026-12-16 = B1c 三批，先 P-064a 固定 N 最小集**，见 §3.163）；**Step 2 独立复审 PASS-WITH-COMMENTS（0 P1 / 1 P2 / 11 P3 全落回；E3 25/25、E2 P01/P02/P04 一致、引用 11/11 命中；见 §11 与 §3.164）**；**Step 3-4 完成（§3.165）**：[DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)（D-14 / INV-12 / T-19 / L10 / R-8 / N-8 / O-3；Step 4 反方复审 3 轮：第 1 轮 FAIL 3 P1+2 P2+12 P3 全落回 → 第 2 轮实质全过 + 编辑残留 P1 清理 → 第 3 轮 **PASS 0 P1/0 P2/0 P3**）→ 放行 Step 5 IMPL；**2026-12-17 收口：P-064a `eefb781` / P-064b `0097f7a` / P-064c `8951e12` 三批全部落地并推送，本伞形项关闭（§3.169）** | **P2** |
| **P-064a** | **选择偏差固定 N 最小集（§14.6：M1 有界假设类 + M3 账本补齐 + M7 负对照 + M2 预注册/确认集）** | [RESEARCH_p064 §1.4](RESEARCH_p064_selection_bias_mechanisms.md)（U-1 裁决 B1c 第一批）；[RESEARCH_p051b §14.6](RESEARCH_p051b_strategy_templates.md)；**T1**（涉 `core/` 运行时：新 `core/selection.py` + 新 `core/negative_control.py` + `core/trial_ledger.py` 加法 provenance + `batch_backtest/engine.py` opt-in；**不含** P-064b 嵌套 / purge-embargo / 证据行 / 门槛 / 稳健分，不含 P-064c M4-M6/M8） | **Step 1-10 完成（2026-12-16；代码未提交）**：Step 1 调研随 P-064（[RESEARCH_p064](RESEARCH_p064_selection_bias_mechanisms.md)）；Step 2 独立复审 PASS-WITH-COMMENTS（0 P1 / 1 P2 / 11 P3 全落回）；Step 3-4 DESIGN + 反方复审 3 轮 **PASS 0/0/0**（[DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)）；Step 5-6 IMPL + 复审 PASS-WITH-COMMENTS（0 P1 / 1 P2 / 6 P3 全落回，[IMPL_p064a](IMPL_p064a_selection_bias_fixed_n.md)）；Step 7-8 CHECKLIST + 一致性（[CHECKLIST_p064a](CHECKLIST_p064a_selection_bias_fixed_n.md)）；**Step 9 TDD 落码**：新 `core/selection.py` 518 行 + 新 `core/negative_control.py` 185 行 + `core/trial_ledger.py` +44/−0 + `batch_backtest/engine.py` +94/−4 + 新测试 2 文件 19 例（T-1..T-19）；S1 红 2 errors/0 collected → **19 passed**；门禁 collect **1975→1994** / 全量 **1993 passed + 1 skipped**（Step 10 修复后终态 523.86s）/ mypy **175·0** / black **377** / lint **3 kept** / lock exit 0 / 新模块覆盖 **98%/98%** / golden **25** 零重录；**Step 10 独立审计 PASS-WITH-COMMENTS（0 P1 / 2 P2 / 10 P3）**：P2-1 `_HASH_RE` 尾随换行绕过、P2-2 非 UTF-8 预注册崩溃已修，P3 全落回（含 PROGRESS 行/文档/CODE_WIKI），终态全量复跑见 §3.166；**已提交 `eefb781` 并推送（2026-12-16 用户授权）** | **P2** |
| U-P064a-1 | 确认集访问账本目前是 primitive，无生产调用点强制 holdout 评估先 `consume` | [DESIGN_p064a §9](DESIGN_p064a_selection_bias_fixed_n.md) + [CHECKLIST_p064a §12](CHECKLIST_p064a_selection_bias_fixed_n.md)（Step 10 P3-5 建行）；[DESIGN_p064b D-14 / §10 O-4](DESIGN_p064b_nested_walk_forward.md)（2026-12-16 裁决 P-064b 不接 `ConfirmationLedger`/`HypothesisSpec`）；现状 `core/selection.py` `ConfirmationLedger.consume` 仅测试调用，holdout 评估入口未接线 | **pending（2026-12-16 建行；P-064b D-14 已裁决本批不接，本行继续 pending；触发条件（收窄）= 首个确认集/holdout 评估入口接线时；判据 = 评估前 `consume` 并在测试断言）** | P3 |
| U-P064a-2 | `code_hash` 未自动绑定 git commit | [DESIGN_p064a §9](DESIGN_p064a_selection_bias_fixed_n.md)（D-7）；`SearchProvenance` 由调用方提供，manifest 已另有 git 信息 | **pending（2026-12-16 建行；判据 = 需跨 run 自动代码版本追踪时接线；本批不扩大）** | P3 |
| O-P064a-3 | 混型域 canonical 互异但 `_param_id` 可能撞键（`1` / `"1"` 均成 `k=1`） | [CHECKLIST_p064a §12](CHECKLIST_p064a_selection_bias_fixed_n.md) P3-5；`core/selection.py` canonical JSON 区分 `1`/`"1"`/`True`，但 `batch_backtest/engine.py:260` `_param_id` 用 `f"{k}={v}"` 拼接 → `1` 与 `"1"` 同成 `target_count=1`，与 O-P062-8 同型撞键（目录覆盖/ledger 双记） | **观察（2026-12-16 建行；已接受残余，不立项；触发条件 = 调用方声明混型域且需独立 per-trial 产物时）** | P3 |
| **P-064b** | **嵌套 walk-forward 增量（purge/embargo + 三类证据行 + 稳健分 + 五项发布门槛）** | [RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)（Step 1 调研，2026-12-16）；[RESEARCH_p064 §1.4 / §7 B2-B5 / §8 U-2..U-4](RESEARCH_p064_selection_bias_mechanisms.md)；[APPENDIX_tsp_reuse_analysis P1-C](APPENDIX_tsp_reuse_analysis.md)（T3 转引）；**T1**（拟新增 `core/nested_walk_forward.py` 或同类独立模块 + 可选加法接口；不改 `core/oos.py` / `core/walk_forward.py` / `core/lifecycle.py` / `core/validation.py` 既有行为；不含 P-064c） | **Step 1 调研完成（2026-12-16）**：[RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)——E3 **24** 条 @`eefb781` + E2 探针 **5** 组（P01-P05：splitter 重叠 15/25 日与尾部 15 日；evaluate_strategy `run_engine_calls=1` 无 robust/evidence 且总交易 767 未暴露；全局 search 无 fold 键；lifecycle gate 无 fold/trades；P-064a 原语可复用）+ 外部来源 **10** 行（**9 T1** + 1 T3：S1-S4/S11 复用 + S12-S15 新增）+ K-1..K-7 + G-1..G-12 + B-1..B-9 + U-P064b-1..11；**Step 2 独立复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3 R-1..R-4 全落回；E3 24/24、E2 P01-P05 零差异、F4 10/10 已验证）**；**Step 3-4 DESIGN + 反方复审 PASS-WITH-COMMENTS（0 P1 / 6 P2 / 8 P3 全落回，[DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)）**；**Step 5-6 IMPL + 实施复审（[IMPL_p064b](IMPL_p064b_nested_walk_forward.md)）**：首轮 FAIL（1 P1 / 9 P2 / P3）已全部落回（缓存键含 `candidate_id`、`FoldEvidence` `object.__setattr__`、`FoldEvaluation` 校验、`_validate_weights`、aggregate 非有限抛错、评估器边界、T-14/T-15/T-18/T-19 口径、§9 完整守卫表 + §10 版本核验表）→ 第 2 轮复验 **PASS（0 P1 / 0 P2；3 P3 + 3 对齐注记全落回）**；**Step 7-8 CHECKLIST + 一致性校验（[CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)）**：R7/C4/INV12/T20/L10/T-R9/G9/N8/DOC5/DV4 建行（实测列按 RULE-1 为 `[待 Step 9/10]`），Step 8 一致性 **PASS（0 P1 / 0 P2；1 P3：DESIGN T-14 补 `min_history=5` 已落回）**；**Step 9 TDD 落码**：新 `core/nested_walk_forward.py` **989** 行 + `core/oos.py` 加法 **+71/−8**（`_execute_engine(include_trades=False)` 内部委托 + `run_engine_with_trades` + `_extract_trades`）+ 新测试 2 文件 20 例（T-1..T-20；`test_p064b_nested_walk_forward.py` 1774 行 / `test_p064b_release_gate.py` 332 行）；S1 红 **2 errors / 0 collected / exit 2** → **20 passed**（13.76s）；**DV-3**：真实引擎 `pv` 末尾追加末日重复快照 → `_prepare` 校验改为「单调递增 + 前 `len(dates)` 项等于 `trade_dates` + 尾部仅末日重复」并同步 DESIGN/IMPL/T-13/T-15；门禁 collect **1994→2014** / 全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / lock exit 0 / 新模块覆盖 **98%** / golden **25** 零重录 / T-R **117 passed**；**Step 10 独立 ADD 审计 + RULE-5 复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3 全落回：DV-3 收紧至多 1 条尾部重复、测试加固多 cross 声明顺序/自定义权重/tradable/拒绝分支/构造校验、API 健壮性包装 + ReleaseDecision 校验、文档对齐与收口；CHECKLIST §12）**；**已提交 `0097f7a` 并推送 `origin/master`（`eefb781..0097f7a`，2026-12-16 用户授权）** | **P2** |
| O-P064b-1 | 默认评估器复用单次全样本因果回测 + 切片，非逐折独立资金/策略重训（`Strategy` 协议无 fit） | [DESIGN_p064b §10](DESIGN_p064b_nested_walk_forward.md) O-1 + [CHECKLIST_p064b §12](CHECKLIST_p064b_nested_walk_forward.md)；`core/nested_walk_forward.py` `BacktestFoldEvaluator` 全样本缓存切片 | **观察（2026-12-16 建行；不立项；触发条件 = 需逐折 fit/重训或独立资金时传自定义 evaluator）** | P3 |
| O-P064b-2 | `NestedReport`/证据序列化不落盘（无新文件产物） | [DESIGN_p064b §10](DESIGN_p064b_nested_walk_forward.md) O-2；`NestedReport.to_dict()` / `FoldEvidence.to_dict()` 仅内存 | **观察（2026-12-16 建行；不立项；触发条件 = 需审计持久化时调用方写 `to_dict()` 或后续 CLI/报告批）** | P3 |
| O-P064b-3 | splitter 仅 rolling；expanding 不支持（旧 `WalkForwardSplitter` 保留） | [DESIGN_p064b §10](DESIGN_p064b_nested_walk_forward.md) O-3；`PurgedWalkForwardSplitter` 仅 `method="rolling"`，其余抛 `NestedWalkForwardError` | **观察（2026-12-16 建行；不立项；触发条件 = 需 purged expanding 时另批）** | P3 |
| O-P064b-4 | 新模块不接 P-064a `ConfirmationLedger`/`HypothesisSpec`（D-14）；U-P064a-1 继续 pending | [DESIGN_p064b §10](DESIGN_p064b_nested_walk_forward.md) O-4 + D-14；与 U-P064a-1 联动（触发条件已收窄为首个确认集/holdout 评估入口） | **观察（2026-12-16 建行；不立项；触发条件 = 首个确认集/holdout 评估入口接线时）** | P3 |
| O-P064b-5 | 声明层/水印不联动（B-7a / U-P064b-8）：`core/validation.py` 不改，`out_of_sample.used_in_this_run` 保持 False、无 nested 声明键 | [DESIGN_p064b §10](DESIGN_p064b_nested_walk_forward.md) O-5 + [CHECKLIST_p064b §12](CHECKLIST_p064b_nested_walk_forward.md) | **观察（2026-12-16 建行；不立项；触发条件 = 未来需声明 nested 能力时另加法式批并同步 L5/L6 测试）** | P3 |
| **P-064c** | **校正深化（M4 `N_eff` + M5 不取最大 + M6 anytime-valid + M8 组织门禁）** | [RESEARCH_p064 §1.4 / §7 B10 / §8 U-8,U-9](RESEARCH_p064_selection_bias_mechanisms.md)（U-1 裁决 B1c 第三批）；[RESEARCH_p051b §14](RESEARCH_p051b_strategy_templates.md)；**T1**（拟涉 `core/trials.py` 加法接口/新函数 + `core/trial_ledger.py` 逐 trial 收益序列存储 + 可选新统计件（MCS/SPA/e-process/online FDR）+ `agents/strategy_allocator.py` 复用裁决；不改 P-064a/b 既有契约语义） | **Step 1-2 完成（2026-12-16；Step 2 独立复审 PASS-WITH-COMMENTS 0 P1/0 P2/7 P3 全落回；零代码）**：[RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)——E3 事实 **25** 条 @`25c4ab2`（复审 25/25 命中）+ E2 探针 **6** 组（P01-P06；复审独立重放一致，P02b sr0/dsr 逐位复现）+ 外部来源 **17** 行（**17 T1**，S1/S2 复用、S17 为落回补源；复审 F4 16/16 命中零错配）+ K-1..K-7 + G-1..G-12 + B-1..B-9 + U-P064c-1..U-P064c-11；U-8/U-9 展开为 U-P064c-1/5/7/8 等 Step 3 裁决项；**§8 补充调研完成（2026-12-16）**：[RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（S18-S30 / Q1-Q3 / §8.1 修订建议；零代码）；**U-P064c-1..9 已裁决（2026-12-16）= 采纳补充调研修订建议（§8.2）**，U-10/11 留 Step 3；**Step 3 DESIGN 完成（2026-12-16）**：[DESIGN_p064c](DESIGN_p064c_calibration_deepening.md)（D-1..D-14 / INV-1..INV-12 / 接口 18 / T-1..T-24 两文件 24 例 / 目标终态 collect 2038·mypy 178·black 384·golden 25；**Step 4 反方复审 PASS-WITH-COMMENTS 0 P1/0 P2/4 P3 全落回，放行 Step 5**；零代码）；**Step 5 IMPL 完成（2026-12-16）**：[IMPL_p064c](IMPL_p064c_calibration_deepening.md)（C-1..C-5 / S0-S4 / 接口 18 / T-1..T-24 / §11 外部复用；**Step 6 实施复审 PASS-WITH-COMMENTS 0 P1/0 P2/3 P3 全落回，放行 Step 7**；零代码）；**Step 7 CHECKLIST 完成（2026-12-16）**：[CHECKLIST_p064c](CHECKLIST_p064c_calibration_deepening.md)（R1-R8/C1-C5/INV12/T24/L10/T-R10/G9/N8；§10-12 待回填；零代码）；**Step 8 一致性校验 PASS（2026-12-16）**（CHECKLIST §11：0 P1/0 P2/3 P3 全落回 F8-1..F8-3；机械校验探针 8 节 FAILS=0；编号/接口 18/算术/术语/互引/RULE-1 全过；**放行 Step 9 TDD 落码**）；**Step 9 TDD 落码完成（2026-12-16）**（C-1..C-5 落盘：`core/calibration.py` 706 行 / `agents/calibration_adapter.py` 152 行 / `core/trial_ledger.py` +7 / `batch_backtest/engine.py` +18 / 新测试 2 文件 24 例；S1 红 2 errors/exit 2 → S3 绿 **24 passed**；collect **2038** / 全量 **2037 passed + 1 skipped** / mypy **178·0** / black **384** / lint **3 kept** / lock exit 0 / 新模块覆盖 **93%·100%** / golden **25** 零重录 / T-R **137 passed**）；**Step 10 独立审查验收完成（2026-12-16）**：独立只读子代理 ADD 四阶段 + RULE-5 定点复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**——P2-1 非日期索引被静默解释为 1970 epoch ns / P2-2 `li_ji` 整数阶跃放大 `n_eff`（实测 `1.9999999999999998`）已修（`_validate_ts_index` 数值/布尔索引拒绝 + `_snap_eigenvalues` 容差 1e-9（Σf 单调不增、还原精确公式值））；P3-1 读侧存储 dtype 强制、P3-2 bool 逐元素拒绝、P3-4 manager 收原始 kwargs 已落回；P3-3 结果冻结承诺在 pandas 3.0 CoW 下不可达 → 撤回并文档化为「输入隔离 + 调用方不得改写」；P3-5 补 T-3/T-5/T-10/T-11（两项不可达防御分支如实披露）；P3-6..P3-8 文档化处置（断言保留为不变式 / skip 归因改正为 `tests/test_p055_runtime.py` / 规模实测回写）。修复后复跑全门禁绿（CHECKLIST §10.1）：本批 **24 passed** / 全量 **2037 passed + 1 skipped**（317.94s）/ T-R **137 passed**（105.78s）/ collect **2038** / mypy **178·0**（无 numba 基线口径）/ black **384** / lint **3 kept** / lock exit 0 / 新模块覆盖 **94%·100%** / golden **25** 零重录 / 修复探针 **OK=33·BAD=0**；终态 `core/calibration.py` **771** 行 / `agents/calibration_adapter.py` **154** 行 / 新测试 **919**+**867** 行·24 例（2026-12-17 复核补丁后）/ `core/trial_ledger.py` **+7/−0** / `batch_backtest/engine.py` **+18/−0**；契约回写 DESIGN §14 / IMPL §13；**已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）；U-P064c-10/11 已于 2026-12-17 关闭（RESEARCH §8.3 / §3.168）**）；§3.168 | **P2** |
| O-P064c-1 | M5 路线①（MCS）与③（SPA/StepM/winner's curse）仅设计预留契约（[DESIGN_p064c §3.8 / §10](DESIGN_p064c_calibration_deepening.md) O-1），本批不落码（`core/calibration.py` 无 MCS/SPA 符号） | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-1；`arch`（NCSA）/ R `MCS`（GPL-2）不可零依赖核心；路线③缺 benchmark 损失流 | **观察（2026-12-17 建行；不立项；触发条件 = 依赖裁决允许引入 `arch` 或用户要求自研 bootstrap、且 benchmark 损失流/输入 schema 经新批设计）** | P3 |
| O-P064c-2 | M8 仅 B-6a 文档/流程（SR 26-2 锚点）；`PluginEntry.metadata` 无审核态、`StrategyMeta` 无 review 字段、无审核 sidecar | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-2；`core/registry.py` / `core/strategy.py` 本批零改 | **观察（2026-12-17 建行；不立项；触发条件 = 出现可机检审核需求时另开 B-6c 审计 sidecar，须过 ADR-0010 三问且不改旧 registry/StrategyMeta）** | P3 |
| O-P064c-3 | M6 维持 B-5a 延后；`HypothesisSpec.max_rounds=1` 仍拒多轮（`core/selection.py`）；外部 `confseq`（C++14+Boost）/ `onlineFDR`（R）/ `safestats`（R）不宜零依赖核心 | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-3；`core/selection.py` 本批零 diff | **观察（2026-12-17 建行；不立项；触发条件 = 自适应候选生成/多轮续投/连续监控立项时，先 B-5b 纯原语（alpha 预算）再评估 B-5c 改 `max_rounds` 并同步 P-064a 测试）** | P3 |
| O-P064c-4 | `StrategyAllocatorPolicy` allowlist 排除 `thompson`（既有 `ThompsonSamplingAllocator.allocate` 使用全局 `np.random.normal`，`agents/strategy_allocator.py:567`）；未注入 rng | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-4；`agents/calibration_adapter.py` `ALLOWED_ALLOCATOR_TYPES` 四类确定性分配器 | **观察（2026-12-17 建行；不立项；触发条件 = 需要 thompson 时先在适配器/构造器层提供显式 rng（不改旧类行为）并补可复现测试）** | P3 |
| O-P064c-5 | ONC 风格估计器为基聚类简化版（无 S20 高层再聚类、`repeat=5`/`seed=42` 默认、`q` 为选择分非显著性、弱结构下可能挑选不稳定、无结构 k≥2）；Li-Ji 为 genomics/Šidák 口径、PR 为谱秩；三者均非 DSR 校准唯一真理；K 百级以上成本显著 | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-5；`core/calibration.py` `estimate_neff` / `compare_neff_estimators` | **观察（2026-12-17 建行；不立项；结果须记录 method/参数/seed，建议 `compare_neff_estimators` 并列披露；触发条件 = 需采样/异步或高层再聚类时另设计）** | P3 |
| O-P064c-6 | sidecar 仅在 `n_trials >= 1` 时写入（`n_trials==0` 无 `returns.npz`）；不支持变长日期/多 schema 版本迁移/自动裁剪；`SearchSummary` 不含 sidecar 路径字段 | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-6；`batch_backtest/engine.py` opt-in 写 `ledger_dir / returns.npz` | **观察（2026-12-17 建行；不立项；调用方按 `ledger_dir / RETURNS_SIDECAR` 读取并处理 `FileNotFoundError`；触发条件 = schema 变更须 `schema_version` 升级 + 新批设计；resume 未实现，同 O-P062-1）** | P3 |
| O-P064c-7 | 声明/水印保持 B-7a（无 `n_eff`/method 声明键；`additional_info["trials"]` 7 键 / `TRIALS_METHOD` 9 键零改） | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-7；`core/validation.py` 本批零 diff | **观察（2026-12-17 建行；不立项；触发条件 = 未来 M4 公开 `n_eff` 或 M5 结论对外报告时另开 B-7b 加法批并同步 L5/L6 精确集合锁、无 golden 重录）** | P3 |
| O-P064c-8 | M5 路线②结果（权重序列/组合收益）不接 `NestedReport`/`ReleaseGate`/报告/CLI；`run_no_regret_ensemble` 不算引擎级撮合/成本/净值，不得冒充回测 pv | [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-8；`NoRegretEnsembleResult` 仅内存结果 | **观察（2026-12-17 建行；不立项；触发条件 = 后续接入报告/门禁时须新设计明确语义，不冒充引擎回测）** | P3 |
| U-P061-6 | CI 是否接入 trace 自检（非阻断） | [RESEARCH_p061 §12](RESEARCH_p061_observability_traceability.md)；[DESIGN_p061](DESIGN_p061_observability_traceability.md) DD 范围外 | **pending（决策；三期后再议，沿 U-P060-7 先例）** | P3 |
| U-P061-7 | **P-045 `core/stops.py` 接入回测主链（行为变更）** | [RESEARCH_p061 §13.8](RESEARCH_p061_observability_traceability.md) 能力上限 1：`core/stops.py` 在 `engine_v2` **零引用**，仅在测试与 `scripts/external_benchmark/verify_p045.py` 调用；策略侧 `apply_stops` 只把目标权重置 0，到达引擎与普通再平衡无差别 → **用户配置的止损/止盈/移动止损/时间止损全部不生效**；直接后果：P-061 `CLOSE_REASONS` 仅 3 值（`rebalance`/`final_liquidation`/`delisted`），`stop_loss`/`trailing_stop`/`take_profit`/`time_stop` 永不出现 | **done（2026-12-02，Step 1-10 全通过）**：31 例（A6/B8/C8/D4/E3/F2）；collect **1625**；golden **22 零重录**；`CLOSE_REASONS` 4→8；默认 `stops=None` 零行为；CHECKLIST **31/31 ✅**（[CHECKLIST_p061_7](CHECKLIST_p061_7_stops_wiring.md)）；详见 §3.117 | **P2** |
| U-P061-10 | 是否引入 Lightweight Charts / Datasette（`--sqlite`） | [RESEARCH_p061 §12](RESEARCH_p061_observability_traceability.md) M-C/M-D | **已裁决不引入（2026-11-24）**：V1 内联 SVG 单文件 HTML；`--sqlite` 不交付。本行仅留档 | P3 |
| G-09 | Streamlit 5 页为硬编码 demo 假数据 | [RESEARCH_p061 §13](RESEARCH_p061_observability_traceability.md) E8；P-061 仅在 5 页各 +1 行 demo 标注，**不改业务逻辑** | **closed（2026-12-02，U-UI-1）**：5 页全部改接真实 run 产物（快照/成交/trace/manifest）+ 侧边栏 run 选择器；AppTest 冒烟 5 页 0 exception（详见 §3.116） | P3 |
| **U-TSP-1** | **未来数据检查器（look-ahead 检测）：截点删除 + 数值扰动重算比对** | [APPENDIX_tsp_reuse_analysis §3 P1-A](APPENDIX_tsp_reuse_analysis.md)（TSP `docs/backtest-evidence.md`「时间检查」）：固定快照 + 最多 3 个交易时点 → 删除截点后行情 + 扰动截点后数值 → 重算比较历史特征/候选/信号/评分；六态结论（抽样未发现差异 / 检测到变化 / 数据不足 / 检查错误 / 部分未完成 / 取消），缺字段/重算异常/无可切分时点**均不记通过**；浮点容差 `rtol=1e-6, atol=1e-7`，空值=空值。**我方缺口**：`core/validation.py` 仅「声明式」能力常量，P-051b I12 仅单场景实证，**无通用机械化检测器** | **done（2026-12-02，Step 1-10 全通过）**：新模块 `core/lookahead.py`（纯函数：`check_lookahead` + 六态结论 + 可信度四档 + C0-C4 计算 DAG）、`scripts/lookahead_check.py`（退出码 0/1/2/130）、`trace_report.py` 第五段（可选 `lookahead.json`，缺失显示「未采集」，不改 exit_code）；27 例；collect **1652**；oracle 复用 P-059 S01（安全函数 → `no_difference` / 泄漏函数 → `detected`）；能力边界「不是全时点无泄漏证明」；CHECKLIST **27/27 ✅**（[CHECKLIST_u_tsp_1](CHECKLIST_u_tsp_1_lookahead.md)）；详见 §3.118；commit `cb8b1a5`；CI run **46719032545** 四 job 全绿 | **P1** |
| U-TSP-2 | 便携快照 / `available_at` 修订选择（可重放数据版本） | [APPENDIX_tsp_reuse_analysis §3 P2-A](APPENDIX_tsp_reuse_analysis.md)：TSP `PortableSnapshotReader` = 清单引用 + 内容寻址路径 + 文件摘要 + 行数 + 物理类型 + **按 `available_at` 选可知的最新修订** + `prepare()` 共享只读缓冲 + 拒绝符号链接。**我方缺口**：`input_fingerprint` 明确声明「不是全量行情备份，不能恢复旧数据或自动重放」（P-011 边界） | **pending（2026-11-27 建行；条件触发：需对外发布可复现研究结论 / 需第三方复核回测）**——属数据平台级改造（涉数据层 P-039/P-042 已冻结、存储格式、golden 夹具），**不建议现在做**；最小可吸收件 = `manifest.json` 增 `data_available_at` + run 首尾指纹比对（见 U-TSP-3） | P2 |
| U-TSP-3 | 信号-成交时序断言 + 「运行期间数据是否变化」检查 | [APPENDIX_tsp_reuse_analysis §3 P1-B](APPENDIX_tsp_reuse_analysis.md)：TSP 单独核对「信号日 ≤ 成交日」（次日开盘口径严格 `<`）并标异常；另在证据报告中记录「检查报告/核心统计/策略定义在运行期间是否变化」。**我方现状**：P-061 `trace_order.csv` 已有 `create_date`/`execute_date` 字段但**无断言**；`manifest` 无运行期变化比对。**Vibe-Research 并入（U-VR）**：三态退出码（`0` complete / **`2` incomplete-stale** / `3` failed，我方现仅 0/1，`degraded` 只藏在字段里）+ 展示层「缺口不当 0」逐条说明 | **pending（2026-11-27 建行）**：**P3 小批**——① `scripts/trace_report.py --check` 增时序校验（违反 → exit 1）；② `tests/test_p061_trace_report.py` 加 1 例非法样本；③ run 首尾各取一次 `input_fingerprint` 比对并落 manifest；④ `--check` 增 exit `2`（核心齐全但辅助缺失/对齐降级）；⑤ HTML 对 `degraded` 分项逐条说明原因。可并入 **P-060c** 或独立 P3 批 | **P3** |
| **U-VR-1** | **计算 DAG 登记**（派生数字 → 输入 + 函数 + 版本） | [APPENDIX_vibe_research_analysis §1.2](APPENDIX_vibe_research_analysis.md)：`simonlin1212/Vibe-Research`（MIT）每次研究落 `calculations.json` = **派生数字的输入、函数与计算 DAG**，与其 `evidence.json`（来源/资料期/原文引用）、`conflicts.json`、`manifest.json`、`viewer.html` 并列。**我方对应**：`alignment.json` 是**事后三源对账**（fill↔trades↔NAV 残差），缺「事前登记计算链」——两者互补（前者证明「算得对」，后者证明「数对得上」） | **pending（2026-11-27 建行）**：U-TSP-1 已于 2026-12-02 完成（`core/lookahead.py`，见 §3.118），本项独立立项（原合并建议已过期）——输出 `{output, inputs[], function, version}`；P2 | **P2** |
| **U-VR-2** | **跨来源冲突登记**（字段 / 两源值 / 处置，不静默取舍） | [APPENDIX_vibe_research_analysis §1.2](APPENDIX_vibe_research_analysis.md)：Vibe-Research `conflicts.json` 显式登记跨来源冲突。**我方缺口**：P-039 adj_factor 缺 81 日 → `ffill` 降级、U-P038-1 辅助文件名错配 → 默认名回退，均为**静默降级**（后端已有 warning，无结构化产物） | **pending（2026-11-27 建行）**：独立 P3——先覆盖 adj / 辅助数据降级两条已知路径，产物 `conflicts.json` 挂 run 目录；与 `missing[]`（P-061 两级产物）并列 | **P2** |
| U-VR-3 | A 股事件回看口径模板（七类事件 × 四档窗口 × 分组 × 样本纪律） | [APPENDIX_vibe_research_analysis §1.6](APPENDIX_vibe_research_analysis.md)：七类事件（业绩预告/增持/减持/回购/机构调研/龙虎榜/解禁）；窗口「事件前 5 日 ~ 后 20 日」；超额 = 日涨跌 − 指数涨跌后累加；四档（前5 / 0-1 / 0-5 / 0-20）；分组规则（业绩预告向好 vs 向差 / 龙虎榜席位净买卖 / 解禁占比 ≥1%）；**样本 <8 不给平均只列逐次**；同日多公告算一次；停牌照列不进平均；港股半日市午后发仍算当天 | **pending（2026-11-27 建行）**：作为 **U-P051b-13**（研报/KOL → 策略，已裁决「仅事件因子」）立项时的 DESIGN 输入，避免重做口径调研 | P3 |
| U-VR-4 | `docs/GATES.md` 常设门禁注册表（G1-G14 统一编号 + 命令） | [APPENDIX_vibe_research_analysis §3](APPENDIX_vibe_research_analysis.md)：学术侧 `scholar-skill` = 26 skills / 18 phases / **53 quality gates**；我方 G1-G14 已接近，但散落在各批 CHECKLIST 中，**无单一常设清单** | **pending（2026-11-27 建行）**：**T3 文档批**——把 G1-G14（pytest / golden / p059 / mypy / black / covA / 不变式 / 契约 / 场景 / lint-imports / 零行为 / 对齐 / 依赖 / 计数）固化为唯一注册表，后续 G15+ 在此追加 | P3 |
| **U-UI-1** | **Streamlit 5 页接真数据 + `web/index.html` 定位收敛（关闭 G-09）** | [APPENDIX_ui_upgrade_analysis §3 P1](APPENDIX_ui_upgrade_analysis.md)；库内实证：`web/streamlit_app/pages/01..05`（5 页 Bloomberg 暗色 CSS）+ `web/index.html`（203 KB）**数据全为硬编码 demo**，而后端 `services/`（P-054）与 P-061 产物（`trace_*.csv` / `alignment.json` / `manifest.json`）已就绪 → **第一性问题是接线，不是换框架** | **done（2026-12-02 实施）**：新增只读数据层 `web/streamlit_app/data.py`（`find_runs` 自动发现 + `_locate` 合并根/`out`/`audit` 子目录 + 嵌套 run 去重 + 末日双快照去重 + 强平后暴露回看 + 缺口返 `None`）+ `run_context.py`（`require_run`/`show_gaps`，缺口显示 `—`）+ 侧边栏 run 选择器 + 5 页全部改接真实产物（信号/暴露/掩码、回撤/集中度/换手近似、指标/净值/月度热力/回撤区间/滚动 Sharpe/交易统计）；因子 IC / Brinson / 实盘 Guard 显式标「未采集」不造数；`web/index.html` 顶部加静态样例横幅；`.streamlit/config.toml` 关自动多页导航（消除 `pages/` 双入口）。**证据**：mypy `web` **12 files 0** / black **12 unchanged** / AppTest 冒烟（3 场景 5 页）**0 exception**。**G-09 关闭** | **P1** |
| U-UI-2 | **`Ctrl+K` 命令面板 + 表格原生排序/筛选**（P-061 HTML 加固） | [APPENDIX_ui_upgrade_analysis §3 P1/P2](APPENDIX_ui_upgrade_analysis.md)：Bloomberg 核心交互是**命令输入**（`AAPL US Equity DES`）而非菜单；Vibe-Research 用 `⌘K`；我方 P-061 单票时间轴是「按票 + 按日」二维导航，命令面板天然契合（候选由已渲染的 `trace_id` 生成）。表格现状为静态 `<table>`（日视图 15 列），无排序/筛选 | **pending（2026-11-27 建行）**：**纯原生 JS，无依赖**——`Ctrl+K` 唤起 → `000001` / `2024-01-15` / `run:<id>` 直达锚点（约 40-60 行）；表格加排序 + 列筛选（约 60 行），>500 行默认折叠按日分组；**不引入 Perspective / AG Grid** | **P2** |
| U-UI-3 | 单一数据契约 + MCP 只读接口（学 OpenBB「connect once, consume everywhere」） | [APPENDIX_ui_upgrade_analysis §3 P2](APPENDIX_ui_upgrade_analysis.md)：OpenBB ODP（Apache-2.0）= 「一个数据层 → Python SDK / Workspace UI / Excel / **MCP** / REST」五消费面；我方 `core/` → `scripts/*.py` → `services/` → 前端**四条路径各读各的**，无统一契约 | **pending（2026-11-27 建行）**：① `docs/REPORT_CONTRACT.md` 把 run 产物定为唯一契约（P-061 三 CSV + `alignment.json` 为雏形，写侧唯一 = 引擎，与 P-054 单 writer 一致）；② `services/mcp_server.py` 四只读工具（`list_runs` / `get_metrics` / `get_trace` / `check_alignment`），供 Claude Code / Cursor 直接查回测结果 | **P2** |
| U-UI-4 | Streamlit `use_container_width` 弃用迁移（→ `width="stretch"/"content"`） | U-UI-1 运行时冒烟发现：Streamlit **1.67** 对 `web/` 内 **9 处**（6 文件）`use_container_width=True` 输出弃用警告（「will be removed after 2025-12-31」）。未在本批改用 `width=`，因 `pyproject.toml` 下限仍是 `streamlit>=1.28.0`（该参数在旧版不存在） | **pending（2026-12-02 建行）**：与「提升 `[web]` extra 版本下限」合并决策——确认 ≥1.45 后一次性替换 9 处并锁下限，避免双版本兼容分支 | P3 |
| **A-2026-12-04** | **框架级架构与正确性审计立项（A-01..A-23：3 P1 / 10 P2 / 10 P3；初版 4/9/6 → 复核 3/9/9 → 终审 3/10/10）** | [初版审计](REVIEW_framework_audit_2026-12-04.md) + [独立复核](REVIEW_framework_audit_recheck_2026-12-04.md) + [终审](REVIEW_framework_audit_final_2026-12-04.md)：三维取证 + 主审复核 + 独立复核 + 反证式终审（含 1 条 E2 探针）@`916825a`；明细见 §1.4.1 | **done（2026-12-13 收口；A-01..A-23 全关闭：22 项先期 done + A-06 本批 done）** | **P1** |

> **TSP 调研关联**：嵌套 walk-forward（inner/outer 嵌套 + purge/embargo + `selected`/`cross`/`benchmark` 三类证据行 + 稳健分 `0.6×中位+0.4×最差`）的落地参考已并入 **U-P051b-11** 与 **U-P051b-8** 行；分析全文见 [APPENDIX_tsp_reuse_analysis](APPENDIX_tsp_reuse_analysis.md)。**许可红线**：TSP 主体 MIT，但自研 Tivelo 引擎为 **PolyForm Noncommercial 1.0.0**（商用需授权）——设计思想可学，代码不可复制。

> 状态说明：上表仅有决策态 `pending`（未开工）。开工后执行态由工作记录派生，不在本表手写。

### 1.4.1 架构审计立项明细（A-01..A-23，2026-12-04）

> **来源**：[初版审计](REVIEW_framework_audit_2026-12-04.md)（19 项）→ [独立复核](REVIEW_framework_audit_recheck_2026-12-04.md)（21 项）→ [终审](REVIEW_framework_audit_final_2026-12-04.md)（23 项）。
> **命名空间**：`A-`（Architecture Review）独立于 `P-` 批次号与 `U-Pxxx-y` 批内事项；`A-2026-12-04` 为总条目。
> **级别修订**：复核 A-04 P1→P2、A-06/A-13 P2→P3；终审修正 A-01「覆盖」措辞（分支被单测执行但无方向断言）、新增 A-22/A-23。终审后 **3 P1 / 10 P2 / 10 P3**。
> **证据级别**：问题本身均为 **E3 静态读码**；A-22 已由 **E2 探针**实证（两 `BacktestConfig` 仅路径不同 → 指纹不等）；A-01/A-02/A-08/A-11/A-20/A-23 修复前须补 **E2** 复现。

| ID | 优先级 | 事项 | 关联发现 | 前置/依赖 | 状态 |
|---|---|---|---|---|---|
| A-01 | **P1** | V3 成交语义修正 + 结果限制标记（选股按方向 / 整手与成本标记 / 掩码缺失拒绝运行） | P1-1 | A-01b（lag/掩码拒绝/现金守卫/整手） | done（A-01a 2026-12-04 → A-01b1/b2/b3 2026-12-05 → A-01c `2323241` CI run `47621654504` 四 job 全绿 2026-12-06，五批全关） |
| A-02 | **P1** | 守护线程容错 + 存活监控 + readiness（relay/consumer/market） | P1-2 | — | done（2026-12-06，Step 1-10 完成：`services/runtime.py`（仅 stdlib）+ 6 服务文件 + 14 新测试；全量 **1811+1** / collect **1812** / mypy **168·0** / black **355**；ADD 四阶段审计 + 提交前异构复审 pass；**代码+文档待同提交**，详见 §3.147 与 [CHECKLIST_a_02](CHECKLIST_a_02_service_thread_resilience.md)） |
| A-03 | **P1** | 打包声明补全 + 安装态 CI（`import live/services/...`） | P1-3 | — | done（2026-12-07，与 A-04 合批，Step 1-10 完成：`packages.find` 白名单 11 顶层包 + `py-modules=["cli"]`，移除 `Factor_Trading_v3_0` 命名空间；新增 CI job `install-check`（build → wheel 白名单断言 → 干净 venv 全依赖安装 → cwd 外 `python -I` import smoke → console）；wheel 顶层 **12 项**、安装态 import + `--help` 全绿（修复前 console exit 1）；ADR-016 决策②修订；全量 **1819+1** / collect **1820** / mypy **168·0** / black **356**；ADD 四阶段审计 + 提交前异构复审 pass；**代码+文档待同提交**，详见 §3.149 与 [CHECKLIST_a_03_a_04](CHECKLIST_a_03_a_04_packaging.md)） |
| A-04 | P2 | 依赖分层修正 + 死依赖清理（复核降级：celery/sqlalchemy/pymysql/psycopg2 零导入） | P1-4 | 与 A-03 可合批 | done（2026-12-07，与 A-03 合批：删除必装 `celery/sqlalchemy/pymysql/psycopg2-binary` + `pytest` 移出必装（dev extra 已有）；`uv lock` **139 → 124** packages，diff **317 删除 / 0 新增**恰为 15 项独占闭包，`uv lock --check` exit 0；子集读数全部不变，详见 §3.149 与 [CHECKLIST_a_03_a_04](CHECKLIST_a_03_a_04_packaging.md)） |
| A-05 | P2 | 服务配置贯通（bus/loop/settings；stream/group/channel/autoclaim） | P2-1 / P2-2 | A-02 | done（2026-12-07，Step 1-10 完成：`LoopSettings` 分层 + `SyncRedisBus(stream_key, group)` + `ConsumerLoop.autoclaim_idle_ms` + `assemble(settings)` None 哨兵 + market 接线；全量 **1819+1** / collect **1820** / `-k a05` **11** / mypy **168·0** / black **356**；ADD 四阶段审计 + 提交前异构复审 pass；commit `f2e6a9b`（13 文件，+1884/−90）+ CI run `47676111461` 四 job 全绿，验收统计 62/62，详见 §3.148 与 [CHECKLIST_a_05](CHECKLIST_a_05_service_config_wiring.md)） |
| A-06 | P3 | `stream_pending` 计数上限修正（>10k 积压；复核降级：仅监控读数） | P2-2 | A-05 | done（2026-12-13，Step 1-10 完成：`XINFO CONSUMERS` 精确计数去 1 万封顶 + `pending_warn_threshold=10_000` 去抖告警 + `LoopSettings` 字段 + 装配接线；全量 **1929+1** / collect **1930** / mypy **170·0** / black **367** / coverage **90.36%**；RULE-5 异构复审 + ADD 四阶段 0 P1/0 P2；feat `48eb0e6`（14 文件，+1249/−6）+ CI run `49324080518` 六 job 全绿，验收统计 65/66（O-3 无 Redis 开放 / O-7 登记），详见 §3.158 与 [CHECKLIST_a_06](CHECKLIST_a_06_stream_pending_count.md)） |
| A-07 | P2 | 只读快照权益估值（`equity = cash + Σ(qty×last)`） | P2-3 | — | **done（2026-12-08，Step 1-10 全通过；feat `80c8b82` 推送，CI run `47897021854` 五 job 全绿）**；四文档见 §3.151 与 [RESEARCH](RESEARCH_a_07_a_20_snapshot_equity.md) / [CHECKLIST](CHECKLIST_a_07_a_20_snapshot_equity.md) |
| A-08 | P2 | 订单广播 gap 语义（慢消费者不静默丢单） | P2-4 | — | **done（2026-12-08，与 A-09/A-12 合批；feat `bedda40` + CI run `48031860247` 五 job 全绿；十步流程 + 复审链见 §3.153 与 [CHECKLIST](CHECKLIST_a_08_a_09_a_12_silent_degradation.md)）** |
| A-09 | P2 | `broadcast-pause` 生效语义（无 publisher 时不得静默空操作） | P2-5 | — | **done（2026-12-08，与 A-08/A-12 合批；feat `bedda40` + CI run `48031860247` 五 job 全绿；十步流程 + 复审链见 §3.153 与 [CHECKLIST](CHECKLIST_a_08_a_09_a_12_silent_degradation.md)）** |
| A-10 | P2 | 默认密钥 fail-fast（17 位公开常量；非测试路径 `settings=None` 拒绝启动） | P2-6 | — | **done（2026-12-08，与 A-11 合批；feat `3a4398d` + CI run `48063776487` 五 job 全绿；十步流程 + Step 6 补做与步次订正 + 复审链见 §3.154 与 [CHECKLIST](CHECKLIST_a_10_a_11_startup_and_lock.md)）** |
| A-11 | P2 | 写者 `.lock` stale 恢复（崩溃残留可接管/告警） | P2-7 | — | **done（2026-12-08，与 A-10 合批；feat `3a4398d` + CI run `48063776487` 五 job 全绿；十步流程 + Step 6 补做与步次订正 + 复审链见 §3.154 与 [CHECKLIST](CHECKLIST_a_10_a_11_startup_and_lock.md)）** |
| A-12 | P2 | 心跳解析容错（非时间戳负载判 stale + 计数） | P2-8 | — | **done（2026-12-08，与 A-08/A-09 合批；feat `bedda40` + CI run `48031860247` 五 job 全绿；十步流程 + 复审链见 §3.153 与 [CHECKLIST](CHECKLIST_a_08_a_09_a_12_silent_degradation.md)）** |
| A-13 | P3 | 基准 + 多重检验 + 研究水印（复核降级：已披露能力边界） | P2-9 | U-P051b-8 / 基准数据链路 | **done（2026-12-09，Step 1-10 全通过；feat `2c06a02` 推送，CI run `48336352419` 六 job 全绿）**；见 §3.157 与 [CHECKLIST](CHECKLIST_a_13_research_watermark.md) |
| A-14 | P3 | 死配置清理或接线（`enable_parallel/max_workers/cache_size_mb`） | P3-1 | — | **done（2026-12-09，与 A-18/A-19 合批，Step 1-10 全通过；feat `915d605` 推送，CI run `48238543556` 五 job 全绿）；十步流程 + RULE-5 异构复审链见 §3.155 与 [RESEARCH](RESEARCH_a_14_a_18_a_19_config_and_namespace.md) / [DESIGN](DESIGN_a_14_a_18_a_19_config_and_namespace.md) / [IMPL](IMPL_a_14_a_18_a_19_config_and_namespace.md) / [CHECKLIST](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md)** |
| A-15 | P3 | 指纹稳定化（callable 记模块+限定名+源码 hash；dirty 入指纹） | P3-2 | — | **done（2026-12-08，Step 1-10 全通过；feat `82bf5ab` 推送，CI run `48002285215` 五 job 全绿）**；见 §3.152 与 [CHECKLIST](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md) |
| A-16 | P3 | 数据栈收敛（V2 已走 `PklDataProvider`，V3 绕开；补齐复权/停牌/ST/行业） | P3-3 | A-04 | **done（2026-12-09，与 A-17 合批，Step 1-10 全通过：V3 数据适配器 + schema 1.5 + data_provenance；feat `b62eac9` 推送，CI run `48300359670` 六 job 全绿（quality 4m30s）；见 §3.156 与 [RESEARCH](RESEARCH_a_16_a_17_data_stack_ci_gates.md) / [DESIGN](DESIGN_a_16_a_17_data_stack_ci_gates.md) / [IMPL](IMPL_a_16_a_17_data_stack_ci_gates.md) / [CHECKLIST](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)）** |
| A-17 | P3 | CI 门禁补齐（black / 覆盖率；golden/p059 已由全量 pytest 覆盖；统一 uv 安装） | P3-4 | A-03 | **done（2026-12-09，与 A-16 合批，Step 1-10 全通过：CI quality 门禁 black + coverage 85 + uv sync --frozen；feat `b62eac9` 推送，CI run `48300359670` 六 job 全绿；见 §3.156 与 [RESEARCH](RESEARCH_a_16_a_17_data_stack_ci_gates.md) / [DESIGN](DESIGN_a_16_a_17_data_stack_ci_gates.md) / [IMPL](IMPL_a_16_a_17_data_stack_ci_gates.md) / [CHECKLIST](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)）** |
| A-18 | P3 | 运行产物路径环境化（sqlite/events/orders/safety_state） | P3-5 | A-05 | **done（2026-12-09，与 A-14/A-19 合批，Step 1-10 全通过：三 Path 字段 + `P054_ORDER_CSV` 兼容 + trading_worker 接线；feat `915d605` 推送，CI run `48238543556` 五 job 全绿）**；见 §3.155 与 [RESEARCH](RESEARCH_a_14_a_18_a_19_config_and_namespace.md) / [DESIGN](DESIGN_a_14_a_18_a_19_config_and_namespace.md) / [IMPL](IMPL_a_14_a_18_a_19_config_and_namespace.md) / [CHECKLIST](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md) |
| A-19 | P3 | Redis 键前缀环境化（环境 + 部署 ID；含 `p054:ticket:`） | P3-6 | A-05 | **done（2026-12-09，与 A-14/A-18 合批，Step 1-10 全通过：namespace + `mode="before"` 派生 + 4 属性 + 6 文件接线（T-A19-01..10 全绿）；feat `915d605` 推送，CI run `48238543556` 五 job 全绿）**；见 §3.155 与 [RESEARCH](RESEARCH_a_14_a_18_a_19_config_and_namespace.md) / [DESIGN](DESIGN_a_14_a_18_a_19_config_and_namespace.md) / [IMPL](IMPL_a_14_a_18_a_19_config_and_namespace.md) / [CHECKLIST](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md) |
| A-20 | P2 | 快照持仓重建忽略 `corporate_action`（WS/API 只统计 `kind=="fill"`；复核新增） | P2-3 | A-07 | **done（2026-12-08，与 A-07 合批，Step 1-10 全通过；feat `80c8b82` 推送，CI run `47897021854` 五 job 全绿）**；四文档见 §3.151 与 [RESEARCH](RESEARCH_a_07_a_20_snapshot_equity.md) / [CHECKLIST](CHECKLIST_a_07_a_20_snapshot_equity.md) |
| A-21 | P3 | manifest 环境缺 `scipy/sklearn/cvxpy` 版本（复核新增） | P3-2 | — | **done（2026-12-08，Step 1-10 全通过；feat `82bf5ab` 推送，CI run `48002285215` 五 job 全绿）**；见 §3.152 与 [CHECKLIST](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md) |
| A-22 | P3 | 指纹含绝对路径（`data_dir/output_dir` 原样入 `_fingerprint`；终审新增，E2 探针已证两指纹不等） | P3-2 | A-15 / A-21 | **done（2026-12-08，Step 1-10 全通过；feat `82bf5ab` 推送，CI run `48002285215` 五 job 全绿）**；见 §3.152 与 [CHECKLIST](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md) |
| A-23 | P2 | 卖出无持仓校验（gateway 仅 BUY reserve / 11 个 Guard 均不读 `current_positions` / `ledger._apply_lot` 允许负持仓；终审新增） | P2-3 | — | done（A-23 2026-12-07，E2 探针 + TDD 红绿 `9b70e40` CI run `47842382333` 五 job 全绿） |

### 1.5 本批新增（2026-11-04 / 2026-11-05）

| 项目 | 文件 | 档位 | 状态 |
|------|------|------|------|
| Spec 搜索锚点规则增补 | `docs/SPEC_STANDARD.md` §十一；`docs/dev-log/DEV-LOG-002-search-anchor-rules-20261104.md` | T3（Layer-0，纯文档） | done（自查·单视角；`400394e`） |
| 方案对比 7 维矩阵规则增补 | `docs/SPEC_STANDARD.md` §11.8；`docs/dev-log/DEV-LOG-003-comparison-matrix-anchors-20261104.md` | T3（Layer-0，纯文档） | done（自查·单视角；`400394e`） |
| Spec_Runner 接入 | `scripts/spec_runner_adapter.py`、`tests/test_spec_runner_adapter.py`、`docs/{RESEARCH,DESIGN,IMPL,CHECKLIST}_spec_runner_integration.md` | T1（Layer-1：scripts/ + tests/） | done（四文档 + 8 道 Review；`df652f9`） |
| P0 台账校正 | `docs/PROGRESS.md`、`docs/CHECKLIST_spec_runner_integration.md` | T3（Layer-0，纯文档） | done（session `factorv3-p0-ledger-fix-20261104`，5 行 replay OK） |
| P-008 环境规范化（U-001 + U-005） | `.github/workflows/tests.yml`、`README.md`、`docs/{RESEARCH,DESIGN,IMPL,CHECKLIST}_env_normalization.md`、`docs/PROGRESS.md` | T1（Layer-1：workflows/；零生产代码） | done（2026-11-05，Step 1-10；session `factorv3-p008-env-norm-20261105` 12 rows replay OK；`step-review` fail 为 findstr 中文陷阱，seq 2 起 pass） |

---

## 2. 未决项登记（四元块）

| ID | 判据 | 触发条件 | 当前倾向 | 证据等级 |
|----|------|----------|----------|----------|
| U-001 | 默认 matplotlib 后端下 `pytest tests/` 全绿 | 每次本地或 CI 测试（未设置 `MPLBACKEND` 时） | 本地与 CI 统一设置 `MPLBACKEND=Agg`；或修复 Python312 的 Tk 组件 | E1 |
| U-002 | `docs/DECISIONS.md` 出现 ADR-016，或三处代码引用改为已登记 ADR | 下次文档一致性更新 / P-006 开工 | 补录 ADR-016（TD-1.2 轻量子包化决策），保留代码引用 | E1 |
| U-003 | TD-3 Stage 3 的调研清单更新为实测值（6 examples + 4 tests，无 `core/__init__.py` re-export） | P-001 Step 1 调研启动 | 在新 RESEARCH 中更新清单后，再进入设计 | E1 |
| U-005 | 测试命令固定解释器，或各解释器依赖一致（`cvxpy` 可导入） | 每次本地或 CI 测试 | 命令中显式使用 Python312 路径；不默许 `python` 解析到 Anaconda 3.13.5 | E1 |
| U-006 | `mypy-check` 门禁转绿（`core` 0 errors） | mypy 清理批次启动 / 每次门禁链验收 | 先清理 P-007（168 errors），再收紧；门禁保持如实 fail。**2026-11-10 注记（P-007 层 B 收口）**：P-007 层 A+B 完成，`mypy --explicit-package-bases core` = 0、门禁 verdict 已机械转 **pass**；但按用户裁决 **Q4=B（2026-11-09）本项不关闭**——收紧 `mypy-check` 命令口径（如 `--check-untyped-defs`）另行评估（残差 8），下一批次重评。**2026-11-12 注记（P-024）**：口径已收紧为 `--check-untyped-defs`，且 CI（去 `|| true`）与本地 adapter 双侧同形，判据达成——本项关闭（见下方关闭注） | E1 |
| U-007 | CI `Run tests` 三版本全绿（U-001 远端判据） | P-009 修复后 / 每次远端验收 | 先修 P-009（数据夹具策略 + 路径相对化 + 可选依赖声明），再重跑；不得用 skip 掩盖缺失（RULE-3） | E1（run `41970636863`） |
| U-008 | numba JIT 路径在 CI 有覆盖 | CI 出现 numba 相关回归却无法拦截 | 暂不新增 optional job；以 C1（`importorskip`）保留本地执行，后续按需评估。**2026-11-17 注记（P-034）**：与 §1.4 U-P021-2 同源，统一由后者**单一跟踪**，本行不再单独触发 | E1（`pyproject.toml` 无 numba） |

> **已关闭（2026-11-04）**: U-004 —— [SPEC_STANDARD.md](SPEC_STANDARD.md) 头部已声明 `F:\Spec_Workflow\SPEC_PROCESS.md` v1.7.1 为冲突时的权威源（@`400394e`），判据达成。
> **已关闭（2026-11-05，P-008）**: U-005 —— 收敛口径按 [RESEARCH_env_normalization.md](RESEARCH_env_normalization.md) §5.3 落定并达成：「README 写明测试解释器选择方式」。README `## 🧪 Testing` 节落地（`py -0p` / `py -3.12` / 临时 `MPLBACKEND=Agg`），V2 断言 PASS（E2）；CI 矩阵显式 3.10-3.12（S4）。原倾向「命令固定 Python312 路径」仅适用于本机门禁（`unit-tests` gate 已固定）。
> **本地达成，远端未达成（2026-11-05，P-008）**: U-001 —— `MPLBACKEND=Agg` 全量 `509 passed`（E1 × 3：30.18s / 32.23s / 31.99s）；CI 侧 job 级 `env` 已落地（`.github/workflows/tests.yml` @`06e9e11`），**但远端 run `41970636863` = failure**：根因是数据夹具被 `.gitignore` 忽略（**9 failed + 18 errors**）、[`tests/test_distillation_isolation.py`](tests/test_distillation_isolation.py) 硬编码 Windows 路径（4 failed）、缺 `numba`（1 failed），与本批改动无关（历史 `df652f9`/`116426e` 同样 failure）。U-001 **不关闭**，转 U-007 跟踪；Tk 根因仍不在范围（[RESEARCH](RESEARCH_env_normalization.md) §1.1）。
> **已关闭（2026-11-08，P-009）**: U-007 —— run [`42030484187`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42030484187) @ `33872c3` 三 job success，每版 `502 passed, 1 skipped`（3.10 17.46s / 3.11 17.22s / 3.12 19.55s），与 C-1 推演（477−6+27+4=502，模块级 skip 计 1）逐字一致；27 项数据测试计入 passed、零 skip（RULE-3 达成）；`Prepare test fixture` 每版成功（`0.005s`，296051/296436 B）。
> **已关闭（2026-11-08，P-009）**: U-001 —— 本地 Agg `509 passed`（E1×3）+ 远端三版本全绿（run `42030484187`），判据「固定 Agg 下全绿（本地 + CI）」达成；Tk 组件本身仍未修复（不在判据内，见 [RESEARCH_env_normalization.md](RESEARCH_env_normalization.md) §1.1）。
> **映射说明**: U-002 由 P-006 关闭；U-003 作为 P-001 Step 1 的输入，不单独占工作流。
> **已关闭（2026-11-09，P-006）**: U-002 —— [DECISIONS.md](DECISIONS.md) 出现 ADR-016（§决策状态说明前，TD-1.2 轻量子包化）；三处代码引用保留（E1 `git grep -n "ADR-016"` = 代码 3 处 + DECISIONS 条目）。
> **已关闭（2026-11-12，P-021）**: U-P005-4 / U-P005-5 —— `uv.lock` plain 重建（`--check` exit 1 → 0，`+1207/−2`）且 Parquet 引擎维持「不显式声明」；实测与决策详见 §3.25。
> **已关闭（2026-11-12，P-022）**: U-P005-2 —— Factor_DB 四项缺陷全部修复（B1-B4），重开写入崩溃 / 静默覆盖 / 删除复活 / 双份存储均转绿；详见 §3.26。
>
> **已关闭（2026-11-12，P-023）**: **U-006-R**（mypy 盲区 4 errors 2 files → 0，四项窄化）与 **F-A1**（注入式工作流静默空回测 → `run()`/`_generate_results()` 双 `RuntimeError` 守卫）；**F-A1 来源订正**：原登记「P-012 CHECKLIST §11」失准——P-012 的 `F-A1` 是同名另一发现（`limit_check_price` 文档列名，§9.2 L306），静默空回测的权威来源为 **P-007 CHECKLIST §9.3 L210**（编号撞车，F-S2-P023-1/F-S8-P023-1 记录）；详见 §3.27。
> **已关闭（2026-11-12，P-024）**: **U-006**（`mypy-check` 口径收紧为 `--explicit-package-bases --check-untyped-defs core`，且 CI 与本地 adapter 同形）、**U-P023-2**（`--check-untyped-defs` 纳入双侧门禁，残差 0）、**U-P023-4**（`EngineV3Vector` 无「信号 None → 静默空回测」同形缺陷，取证见 [RESEARCH_p024 P12](RESEARCH_p024_ci_gate_alignment.md)）；同时修复 CI 假门禁（`|| true` 自初版 `c7a0f29` 存在，`tests.yml` L46 现真实阻塞）；详见 §3.28。

---

## 3. 下一批次启动规则

### 3.1 P-001（TD-3 Stage 3）执行序

判定为 **T1 完整管线**，顺序固定：

1. Step 1：调研（更新 TD-3 Stage 3 引用清单、迁移路径、V1 黄金测试去留）
2. Step 2：Review（幻觉排除门禁）→ 形成 `RESEARCH.md`
3. Step 3：设计（迁移方案、删除边界、兼容性）→ Step 4 Review → `DESIGN.md`
4. Step 5：实施规划 → Step 6 Review → `IMPLEMENTATION.md`
5. Step 7：验收清单 → Step 8 文档一致性 Review → `CHECKLIST.md`
6. Step 9：TDD 实现（先写测试）
7. Step 10：ADD 审计 + 取证矩阵 + 更新本台账与开发日志

未通过 Step 8 门禁前，不得修改实现代码。

**执行进度（2026-11-09）**：

- **立项（2026-11-09）**: P-001 启动；U-003 作为 Step 1 输入
- **Step 1 调研（已完成 2026-11-09）**: [RESEARCH_td3_stage3.md](RESEARCH_td3_stage3.md) 形成；3 个 T1 外部来源（S1 PEP 594 / S2 Python `warnings` / S3 PEP 387，均直读原文）+ 16 条本仓事实（P1-P16）；**U-003 关闭**——实测「6 examples + 4 tests = 10 个活跃 import + `core/__init__.py` 1 处注释」，`cli.py` 零 `core.engine` 引用（Stage 2 已完成）；发现 g2/g3 两项 golden 测试依赖 V1、两个 visual_trace 脚本 0 收集；初步倾向：移除 A（直接删除）/ examples A（迁移 `create_default_engine`）/ tests A1（删 g2/g3 + 删死脚本）/ 文档 A（只改活文档）；连带影响 测试 `509→507`、文件 `50→48`
- **Step 2 Review（已完成 2026-11-09）**: 独立复核 pass（RESEARCH §6.1）；E1 15 项重跑 + S1/S2/S3 二次直读逐字命中（F3 无降级）；**5 项 P3 修正**（F-R1 README 计数为 4 行含 509；F-R2 §3.3 A1 算式 505→507；F-R3 `_run_engine_v1` 为 7 个 patch；F-R4 ARCH 6→3 / DECISIONS 2→1 精确口径；F-R5 回放须固定 Python 3.12.10 解释器）；**0 项 P1/P2 阻断**
- **Step 3 设计（已完成 2026-11-09）**: [DESIGN_td3_stage3.md](DESIGN_td3_stage3.md) 完稿（D1-D6 决策 + 被拒方案与代价、删除边界精确到行、6 examples 分两类迁移契约、tests 清理契约、活文档同步、回退点）；量化基线实测：black `75→72`、mypy `168→119`（`core/engine.py` 占 49）；发现并修正手动装配脚本 `build_trigger` 形参错误；改动面 = 1 个生产文件删除（724 行）+ 2 个 0 收集脚本删除 + 6 examples + 2 tests + 4 处注释/docstring + 7 份文档
- **Step 4 设计 Review（已完成 2026-11-09）**: 独立复核 pass 通过（DESIGN §9）；**1 项 P2 + 5 项 P3** 发现已处置——F-D4（P2）手动装配脚本 L92-96 五个顶层导入包/模块均不存在（脚本今天就 ImportError，先存缺陷）→ 新增派生决策 **D7** 迁移时一并修复 5 行导入为 `core.*` 权威路径 + R11 登记回归风险；F-D1 属性计数 10→11、F-D2 V3 命令通配符不展开改逐文件、F-D3 CODE_WIKI 禁盲改改分级处理、F-D5 `_run_engine_v1` 范围 L294-316、F-D6 A4′ 状态修正；12 项 E-Review 复核 9 命中，0 项阻断
- **Step 5 实施规划（已完成 2026-11-09）**: [IMPL_td3_stage3.md](IMPL_td3_stage3.md) 完稿——T-0~T-9 任务分解（依赖图 + 单提交原则）；**F5 先失败记录**：RED 5 项（V1 存在 / import 10 / 收集 20 / 文件 50 / README 509）+ R6 删除后 2 collection errors；GREEN 9 项（507 passed / 48 files / 18 collected / black 72 / mypy 119）；逐任务给出前后文本（6 examples 含 D7 的 5 行导入与 `build_trigger` 形参修正、2 tests、4 处注释、5 份文档）；8 条低效/危险操作排除表；回退点按任务列明
- **Step 6 实施 Review（已完成 2026-11-09）**: 独立复核 pass 通过（IMPL §9）；**6 项 P3** 发现已回写——F-I1 CODE_WIKI 覆盖不全（`BacktestEngine` 类名 10 处 + L23 目录锚点，编辑点 15→25）、F-I2 迁移文本缩进契约、F-I3 `build_trigger` 签名前缀、F-I4 空行契约、F-I5 删除前工作区干净检查、F-I6 T-8 时序拆分；关键验证：T-3.5 的 `dm.trade_dates` 作用域成立（dm 与 engine 同函数）、`cli.py --help` 轻量可行、R6「2 errors」推断成立；0 项阻断
- **Step 7 验收清单（已完成 2026-11-09）**: [CHECKLIST_td3_stage3.md](CHECKLIST_td3_stage3.md) 完稿——**43 项**（A 功能 10 / B 测试 9 / C 性能 4 / D 文档 8 / E 兼容安全 6 / F 质量 6），逐项 DoR/DoD + 证据出口 + 锚点；实测列全部 `[待 Step 9]`（D7 待 Step 8、D8/F6 待 Step 10），**零预填**（RULE-1）；§7 门禁链预期（probe/unit-tests pass，black 72 / mypy 119 预期 fail）；§8 取证矩阵、§9-§12 空态
- **Step 8 一致性 Review（已完成 2026-11-09）**: 机械校验 pass（CHECKLIST §9）——四文档互引 **14 条链接全可解析**；键值计数矩阵（`507 passed` 五文档全命中 / `48 files` / 门禁基线 `119`+`168` / `75→72`+`168→119` DESIGN↔IMPL 无冲突）；CHECKLIST 零预填合规（`[待 Step` 57 处，✅ 5 处全为规则文本）；旧值 `509 passed` 逐行角色判定（基线/旧→新/历史，无当前预期值残留）；断言延续链七组贯通；**1 项 P3 已回写**（F-S1 A3 补 py_compile 判据）+ 1 项 P3 判定角色分工（F-S2 IMPL 不直接链 RESEARCH）；0 项阻断
- **Step 9 TDD 实施（已完成 2026-11-09）**: 先 RED 后删除再迁移——T-0 RED 6 项（engine 存在 `True` / V1 import 11 行（10 活跃 + `core/__init__.py` 注释）/ 收集 `20` / 文件 `50` / README `509` 4 行 / R6）；T-1~T-2 删除 3 文件（`core/engine.py` 747 行 diff、`test_visual_trace.py` 255、`test_visual_trace_v2.py` 192）；**R6 实测修正（F-9-1）**：1 个 collection error（`test_rebalance_exits`，模块级 import）+ 1 个 runtime failure（`test_compatibility::test_new_import_paths`，import 在函数体内），非 IMPL 预测的「2 errors」；T-3 六个 examples 迁移（5 个 `create_default_engine` 5 文件 6 调用 + 手动装配 `BacktestEngineV2` 含 D7 修复）；T-4/T-5 tests 清理（7 个模式 0 命中、`patch` 保留、compat 改 `engine_v2` 仍 6 项）；T-6 注释 5 行/3 文件（`agents/multi_strategy_engine.py:64` 历史表述保留）；T-7 活文档 ARCH 3 / WIKI 25 编辑点（残存仅 2 处「已移除」注记）/ DECISIONS 1 / README 5 行（D4 4 行 + F-9-2 目录树残行）/ CHANGELOG 1 条；T-8 台账与 TD-3 Stage 3 注记；**T-9 GREEN**：V1 `False`、V2 `0`、V3 `py_compile exit 0`、V4 **`507 passed, 82 warnings in 20.32s`**、V5 `48`、V6 `18 collected`、V7 black **`72`** / mypy **`119`**（预期 fail）、V8 `demo.py exit 0`（5.4s）+ `cli.py --help exit 0`、E3 `ModuleNotFoundError: No module named 'core.engine'`（exit 1）；门禁 4 条 `verdict`：probe pass / unit-tests pass / black-check fail(72) / mypy-check fail(119)，`replay` **9 rows OK**；净删除 **1245** 行（新增 25 / 删除 1270，core+tests+examples numstat）
- **Step 10 ADD 审计（已完成 2026-11-09）**: CHECKLIST §11 四阶段 + 盲区扫描——**Phase 0** DESIGN/IMPL 不可审计措辞 **0**；**Phase 1** D1-D7 与 §3.3 逐条落到 A1-A9/E2（`core/engine.py` 不存在、5+1 examples、3 删除、5 注释行、7 份文档、无 shim、D7 五行导入）；**Phase 2** 代码 diff 11 文件 **新增 25 行逐字吻合** IMPL §3、文档 hunk 计数 = 25/4/5/1/1/1/1 与 DESIGN 精确动作一致、numstat 对账（代码 25/1270、文档 64/111）；**Phase 3** 新增行全部可归属 T-3~T-8，盲区扫描 **1 项设计外改动**（README L359 目录树残行 → F-9-2 已修），保护路径 12 项 diff 空；**Phase 4** 语义核对：V1 不可达（E3）+ 无 shim + 目标未降级（不是「测试绿」而是删除生效 + 迁移完整）+ expected-fail 未伪装（black 72 / mypy 119 仍记 fail）+ demo 数值变化已入 CHANGELOG；审计时点复跑不变式 `507 passed in 29.52s`、V1 import 边界化计数 **0**（`import core.engine_v2` 等 5 处为假阳性）；**P1/P2 = 0，P3 = 5 项（F-9-1~F-9-5）全部处置**；CHECKLIST **43/43 达成**（41 项 Step 9 回填 + D8/F6 Step 10 回填）；门禁 4 条 + `replay: 9 rows OK`；**P-001 → done（`ccd0c98`）**
- **远端 CI 复核（已完成 2026-11-09）**: `ccd0c98` + `35427f0` 已推送 `origin/master`；run [`42598775895`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42598775895) @ `35427f0` **三 job success**，3.10 `500 passed, 1 skipped`（12.44s）/ 3.11 同（17.93s）/ 3.12 同（18.80s），与「507 − 7 numba」推演逐字一致
- **RULE-5 异构第二会话复审（已完成 2026-11-09）**: GLM-5.3-Flash（异构基座，与前序 DeepSeek 实现会话不同模型家族）按 RULE-5 指引独立重跑不变式/全量/门禁 + `git show` 行号回溯 + 盲区重扫（CHECKLIST §11.3）——抽查 7 项全命中、无静默降级、无盲区漏报；**3 项 P3 文档残留修正**（F-5-1/F-5-2 CHECKLIST 过期限定表述、F-5-3 RESEARCH §6.1 补 RULE-4 标注）；复审 pass，0 P1/P2
- **范围约束**: 删除 `core/engine.py`（724 行 / 29910 B）；迁移 6 个 examples；tests 处置 g2/g3 + 2 个 0 收集脚本；活文档 ARCHITECTURE / CODE_WIKI / DECISIONS / README 计数 + 本台账；历史条目不改（CHANGELOG 仅追加 `[Unreleased]` 新条目）
- **验收口径（推演，Step 3 定稿）**: 本地全量 `507 passed`（A1 口径）；`tests/test_*.py = 48`；活文档无未标注的 V1 路径；远端 CI 3.10/3.11/3.12 `500 passed, 1 skipped`（507 − 7 numba）
- **回退点**: 单提交整体 `git revert`；`core/engine.py` tracked（P15），可完整恢复

### 3.2 本批（进度落档 + 搜索锚点规则 + 方案对比矩阵）档位

判定为 **T3 轻批**：

- 改动范围：`docs/PROGRESS.md`、`docs/dev-log/`（DEV-LOG-001/002/003）、`docs/DEVLOG.md`、`CHANGELOG.md`、`docs/SPEC_STANDARD.md`（含 §十一 与 §11.8 规则增补）
- 裁剪理由：Layer-0 纯文档；零代码、零门禁、零真值源变更
- 回退点：删除新增文档并还原上述既有文档即可
- 证据出口：本文件 + 三份开发日志 + `git diff`（E1）+ 测试日志（E1）

### 3.3 本批（Spec_Runner 接入）档位

判定为 **T1 完整管线**（路径含 `scripts/` 与 `tests/`，按 `SPEC_PROCESS.md` L561 属 Layer-1）：

- 必需工件：RESEARCH → DESIGN → IMPL → CHECKLIST 四文档 + Step 2/4/6/8 四道文档 Review
- 证据出口：四文档 + Step 9 TDD 红/绿 + 4 条 `factorv3-*` session + `replay` + 509 passed
- 门禁链：`probe` pass、`unit-tests` pass、`black-check` fail（基线 75）、`mypy-check` fail（基线 168）
- 回退点：删除 `scripts/spec_runner_adapter.py` 与 `tests/test_spec_runner_adapter.py`，还原本批文档
- 外部状态：`F:\Spec_Runner` 的 `sessions/` 与自动 commit 为框架设计内行为（源码 L106-L114），不改其源码

### 3.4 本批（P0 台账校正）档位

判定为 **T3 轻批**（Layer-0：仅 `docs/PROGRESS.md` 与 `docs/CHECKLIST_spec_runner_integration.md`；零代码 / 零门禁 / 零真值源）：

- 5 步决策流 session：`factorv3-p0-ledger-fix-20261104`（step-research → step-design → step-implement → step-verify → step-finalize）
- 改动：刷新 HEAD / 测试数 / black 基线；关闭 U-004；CHECKLIST §8 的 E2 升级为 E3 @`df652f9`
- 证据出口：session + `pytest`（509 passed）+ `git rev-parse`（E1）
- 工具替代：本仓无 `Spec_Workflow` 三校验器 / `console_gen`；以 `pytest` + Spec_Runner 5 步 gate 作为等价证据出口
- 回退点：将两文件还原至 `df652f9` 版本

### 3.5 P-008（P0 环境规范化）执行序与进度

判定为 **T1 完整管线**（`.github/workflows/tests.yml` 属 Layer-1）：

- **Step 1-2（已完成 2026-11-04）**: [RESEARCH_env_normalization.md](RESEARCH_env_normalization.md) 形成，7 个外部来源 + 8 条 E1 事实通过来源验证
- **Step 2 Review（已完成 2026-11-05）**: 独立复核 pass 通过（RESEARCH §6.1）；2 项发现已修复（E3 绑定、Tk 根因表述与 P4/P5 矛盾）
- **Step 3 设计（已完成 2026-11-05）**: [DESIGN_env_normalization.md](DESIGN_env_normalization.md) 完稿（D1-D5 决策 + 被拒方案与代价、锚点表、精确变更面、回退点）
- **Step 4 设计 Review（已完成 2026-11-05）**: 独立复核 pass 通过（DESIGN §11）；2 项 P3 发现已修复（F-D1 假设 A1-A3 显式携带、F-D2 README 分隔约定说明）
- **Step 5 实施规划（已完成 2026-11-05）**: [IMPL_env_normalization.md](IMPL_env_normalization.md) 完稿（T-0~T-5 任务分解、配置契约、README 节全文、低效排除表、V1-V4 验证与红→绿序）
- **Step 6 实施 Review（已完成 2026-11-05）**: 独立复核 pass 通过（IMPL §5）；3 项 P3 发现已修复（F-I1 提醒注释精确化、F-I2 后端解析时机与触发链对齐并回写 DESIGN、F-I3 回退措辞）
- **Step 7 验收清单（已完成 2026-11-05）**: [CHECKLIST_env_normalization.md](CHECKLIST_env_normalization.md) 完稿（A1-A9 / B1-B6 / C1-C4 / D1-D6 / E1-E5 / F1-F5，逐项 DoR/DoD + 证据出口 + 锚点；Step 8-10 空态）
- **Step 8 一致性 Review（已完成 2026-11-05）**: 机械校验贴读数（互引链接 17 条全 True、键值计数矩阵、断言延续）；无 P1/P2 矛盾，1 项 P3 已修复（F-S1：D1 措辞与机械读数对齐）；4 项派生需求登记（D-R1~D-R4）
- **Step 9 实施（已完成 2026-11-05）**: `tests.yml` 加 job 级 `MPLBACKEND: Agg` + 命令改 `python -m pytest`（+3/-1）；README 新增 Testing 小节 + 3 处计数（+40/-3）；红→绿 RED 3 → GREEN 0（反例 5/5 拦截）；全量 `509 passed`；`gate unit-tests` pass（seq 9，32.23s）；2 项 P3（F-9-1 行数偏差、F-9-2 F1 自引用）已处理
- **Step 10 ADD 审计（已完成 2026-11-05）**: 四阶段全过（Phase 0-4，盲区扫描 0 项设计外改动）；取证矩阵 9 类手段回填（CHECKLIST §8）；门禁链复跑——probe pass / unit-tests pass（seq 9）/ black-check fail 基线 75 无漂移（seq 11）/ mypy-check fail 基线 168 无漂移（seq 12）；`replay: 12 rows OK`；U-005 关闭、U-001 本地达成；30 项验收 29 ✅ + 1 `[未入仓-不可重放]`（C4）
- **提交推送与远端复核（已完成 2026-11-05）**: `06e9e11` 已推送；远端 run `41970636863` **failure**（3.10 `14 failed, 477 passed, 18 errors`，3.11/3.12 fail-fast），失败项全部指向既有环境缺失（P-009），非本批改动；U-001 远端判据未达成，不关闭
- **待执行**: 远端复核已完成（2026-11-05，run `41970636863` failure）；下一步按依赖链启动 **P-009**（CI 环境缺失，T1）→ 修复后重跑远端关闭 U-001/U-007；`black-check` / `mypy-check` 维持基线 fail（P-003 / P-007）
- **范围约束**: 零生产代码；仅 `.github/workflows/tests.yml`、`README.md`、本台账与四文档
- **验收口径**: U-001 = 测试在固定 `MPLBACKEND=Agg` 下全绿；U-005 = 文档写明测试解释器选择；不宣称“Tk 已修复”
- **回退点**: 还原 `tests.yml` 与 README，删除本批文档

### 3.6 P-009（CI 测试环境缺失）执行序与进度

判定为 **T1 完整管线**（`tests/` 与 `.github/workflows/` 属 Layer-1）：

- **立项（2026-11-05）**: P-009 登记（P1）；新增 U-007（CI 全绿判据）、U-008（numba CI 覆盖）
- **Step 1 调研（已完成 2026-11-05）**: [RESEARCH_ci_test_env.md](RESEARCH_ci_test_env.md) 形成；4 个 T1 外部来源（S1 pytest skipping / S2 Numba version support / S3 pathlib / S4 gitignore）+ 14 条本仓事实（P1-P14）；可行性探测：合成夹具（50×100，`adj=1`/`industry=1`/`suspend=0`，seed 42）→ 27 项真实数据测试全过（E1）；裁决 A1（CI 生成合成夹具）+ B1（仓库相对路径）+ C1（`importorskip`）
- **Step 2 Review（已完成 2026-11-05）**: 独立复核 pass 通过（RESEARCH §6.1）；2 项 P3 发现已修复（F-R1 gitignore 行号 L64→L67、F-R2 P13 证据等级改 `[未入仓-不可重放]`）
- **社区锚点补充（2026-11-05）**: RESEARCH §2.1B 新增 S4-S9 社区案例锚点（S4 gitignore T1；S5/S6 numba Discourse T2，S6 标注 `[单源-待二核]`；S7/S8 T4 线索已回溯 T1；S9 Python Discourse T3 对照）；检索通道 stackexchange 配额异常，按降级链切 WebSearch；**新发现**：本仓 `!data/.gitkeep` 负模式实际无效（`git check-ignore -v` 证实被 L62 `data/` 命中、`data/.gitkeep` 不存在）→ §4 新增 R9（设计不走 gitignore 负模式路线）；§6.1 追加补充复核 pass（F-S1 状态行、F-S2 结论计数，两项 P3 已修复）
- **Step 3 设计（已完成 2026-11-05）**: [DESIGN_ci_test_env.md](DESIGN_ci_test_env.md) 完稿（D1-D6 决策 + 被拒方案与代价、锚点表、四文件精确变更面、回退点）；关键细化：夹具脚本 CLI 契约（无 `--force` 时 exit 2，对应 R8/P14 覆盖防护）、输出数据契约（7 个 pkl 与测试断言的逐项映射）、CI step 位置（安装后测试前、不带 `--force`）、D6 显式拒绝测试数据路径锚定（实测 6 处，超最小修复面）
- **Step 4 设计 Review（已完成 2026-11-05）**: 独立复核 pass 通过（DESIGN §11）；3 项 P3 发现已修复（F-D3 `engine_v3_vector` 降级机制表述失准 + CI 计数推演补全 477−6+27+4=502、F-D4 补 PyYAML 本地校验依赖、F-D5 black gate 范围注记）；12 项 E1/E3 复核全命中
- **Step 5 实施规划（已完成 2026-11-05）**: [IMPL_ci_test_env.md](IMPL_ci_test_env.md) 完稿（T-0~T-6 任务分解 + 生成算法逐字实现 + V0-V7 验证断言 + 反例覆盖 + 红绿执行序 + 回退点）；**规划期预演（隔离 `%TEMP%` 目录）**：拟定算法生成 7 个 `(100,50)` pkl（296037 B）→ 27 项数据测试 `27 passed in 12.06s`；新增外部锚点 S10-S15（pytest #4599 `reason` 4.6.0 / NumPy Generator 流兼容 / pandas pickle 跨大版本 / GITHUB_WORKSPACE 默认 cwd / Custos importorskip 实践 T3 / 合成数据 CI 指南 T4）；**2 项 DESIGN 修正**：C-1 模块级 skip 计数 `7 skipped`→`1 skipped`（pytest 9.0.3 探针：3 测试模块报 `1 skipped`）、C-2 `importorskip` 默认 `exc_type=ImportError` 会连 numba 版本不匹配一起 skip（原「不兜底」表述不成立），均已回写 DESIGN §11 留痕
- **Step 6 实施 Review（已完成 2026-11-05）**: 独立复核 pass 通过（IMPL §5）；**1 项 P2 + 2 项 P3** 发现已修复（F-I1 V1/V2b `%TEMP%` 路径错位——照原文执行 V2b 得 `9 failed, 18 errors` 而非 `27 passed`，`data` 子目录层级修正；F-I2 argparse usage 错误 exit 2 撞码加注；F-I3 PROGRESS 行数标注）；10 项检查项通过，`importorskip` 签名运行时证实含 `reason`/`exc_type`
- **Step 7 验收清单（已完成 2026-11-05）**: [CHECKLIST_ci_test_env.md](CHECKLIST_ci_test_env.md) 完稿（A1-A10 功能 / B1-B8 测试 / C1-C4 性能 / D1-D6 文档 / E1-E5 兼容 / F1-F6 质量，逐项 DoR/DoD + 证据出口 + 锚点）；实测列一律 `[待 Step 9]`（RULE-1 禁预填）；A3 绑定夹具基线快照（7×42419 B / `2026-11-05 13:31:40`），A7 绑定 distillation 19 项，A9 绑定 `len(steps)=7` 与索引 4
- **Step 8 一致性 Review（已完成 2026-11-05）**: 机械校验 pass（CHECKLIST §9）；五文档互引 **32 条链接全可解析**；键值计数矩阵 + `7 skipped` 残留逐行判定（4 处全为修正/历史记录，无当前预期值）；「27 项不得 skip」五处同口径；1 项 P3 发现已修复（F-S1 C-1 同步列表漏列 §11，IMPL/DESIGN 两处补列）；2 项派生需求登记（D-R1 A3 快照权威载体、D-R2 计数 0 角色分工规则）
- **Step 9 TDD/实施（已完成 2026-11-05）**: RED 4 条（空目录 `9 failed, 18 errors in 8.01s` + 静态 `5/0/0`）→ GREEN 6 条；新增 `scripts/prepare_test_fixture.py`（137 行，7×`(100,50)`/296037 B/0.006s，`--force` 缺失 exit 2 且本地夹具 `UNCHANGED=True`，27 项 `9.05s`）；5 处硬编码 → `GURU_DIR`（0 残留，19 passed）；numba 模块级 `importorskip`（本地 7 passed）；`tests.yml` +1 step（`len(steps)=7`，索引 4）；全量 `509 passed in 21.45s`；门禁 seq 7 unit-tests **pass**（23.06s）、seq 8 black **fail 75**、seq 9 mypy **fail 168**（均与基线一致）；4 项 P3（F-9-1 行数预估 +4、F-9-2 脚本 137 行、F-9-3 black 合并、F-9-4 A2 竖线）
- **Step 10 ADD 审计（已完成 2026-11-05）**: 四阶段全过（Phase 0 措辞扫描 0 命中；Phase 1-3 design↔code 双向对照 + 盲区扫描 **0 项设计外改动**、保护路径 diff 空；Phase 4 目标未降级 + fail 未伪装）；门禁链复跑——probe pass / black-check fail 基线 75 无漂移（seq 10）/ mypy-check fail 基线 168 无漂移（seq 11）；`replay: 11 rows OK`；39/39 验收项达成（CHECKLIST §12）；累计 P3 13 项全部留痕，0 阻断；**状态：待提交**——提交后需 ① 补绑 E3 hash ② push 触发远端 CI ③ 按 C-1 推演核对 `502 passed, 1 skipped` 判定 U-007/U-001
- **提交推送（已完成 2026-11-05）**: `33872c3`（10 files，+1379/−8）已推送；E3 hash 补绑回写 CHECKLIST §8（留待本批提交）
- **远端复核（已完成 2026-11-08）**: run [`42030484187`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42030484187) @ `33872c3` = **success**，三 job 全绿（1m21s / 1m15s / 1m20s）；每版 `Prepare test fixture` 成功 → `collected 502 items / 1 skipped` → **`502 passed, 1 skipped`**（17.46s / 17.22s / 19.55s）——与 C-1 推演**逐字一致**；27 项数据测试零 skip（RULE-3）；夹具体积 3.10=296051 B、3.11/3.12=296436 B（矩阵依赖版本差异，job 内生成即读，S12 未触碰）；annotations 仅 Node 20 弃用/`ubuntu-latest` 迁移预告（非失败）。**U-007 关闭、U-001 关闭**（RULE-6 绑 run id）；U-008 留作哨兵（numba 降级路径不再被 CI 执行，触发条件未发生）。P-009 done
- **范围约束**: 零生产代码；改动面为 `tests/test_distillation_isolation.py`、`tests/test_numba_jit_performance.py`、新增 `scripts/prepare_test_fixture.py`、`.github/workflows/tests.yml`、四文档与台账
- **验收口径**: CI 3.10/3.11/3.12 `Run tests` 全绿（numba 文件允许 skip）；本地保持 `509 passed`；27 项数据测试在 CI **不得 skip**
- **回退点**: `git revert` 本批提交；本地夹具由 `scripts/prepare_test_data.py` 可从 `E:` 重建

### 3.7 本批（P-002 + P-006 文档一致性）档位与进度（2026-11-09）

判定为 **T3 轻批**（Layer-0：docstring-only + 纯文档；零运行时行为、零门禁波动；循 §3.4 先例不出四件套）：

- **改动面**: [core/config_v2.py](../core/config_v2.py)（module docstring 追加冻结声明块，零代码行变更）、[DECISIONS.md](DECISIONS.md)（ADR-013 后补录 ADR-016）、本台账；捎带入库 [P001_FINAL_REPORT.md](P001_FINAL_REPORT.md)（P-001 闭环存档，按用户指示随本批提交）
- **P-002 内容**: TD-2 方案 C「冻结+标注」落地——⚠️ FROZEN (TD-2) 声明 + 冻结期间约束（不新增功能 / 不接生产 / 新模块禁止 import）+ 再激活条件（配置层统一立项并经 SPEC 评审）；口径对齐 ARCHITECTURE「⚠️ 冻结（零生产引用）」
- **P-006 内容**: ADR-016 补录（TD-1.2 = `2848331` 轻量子包化：双 `__init__.py` 轻量化 + 最小子包化；ADR-014/015 全仓不存在，条目内注明历史编号跳空）；三处代码引用保留
- **验证（E1）**: `py_compile core/config_v2.py` exit 0；`import core.config_v2` OK；全量 `507 passed, 82 warnings in 33.02s`；black `72 files` / mypy `119 errors in 19 files`（基线无漂移）；`git grep -n "ADR-016"` = 代码 3 处 + DECISIONS 条目；config_v2 冻结标注 grep 2 行命中
- **门禁 session**: `factorv3-p002-p006-doc-20261109`——probe **pass** / unit-tests **pass** / black-check **fail(72)** / mypy-check **fail(119)**（均与基线一致）；`replay: 4 rows OK`
- **U-002 关闭**（判据「DECISIONS.md 出现 ADR-016」达成）；P-002 / P-006 → done
- **回退点**: 还原 `config_v2.py` docstring 与 `DECISIONS.md` 至 `53f3024` 版本，删除台账本小节

### 3.8 P-003（TD-9 black 全量重排）执行序与进度（2026-11-09）

判定为 **T1 完整管线**（批量 style-only，覆盖 `core/`、`tests/` 等 Layer-1 路径；TD-9 原文要求独立窗口）：

- **Step 1 调研（已完成 2026-11-09）**: [RESEARCH_td9_black.md](RESEARCH_td9_black.md)；3 个 T1 外部来源（S1 black Stability Policy / S2 Using Black with other tools / S3 git-blame，均直读原文，F3 无降级）+ 18 条本仓事实（P1-P18）；**关键实证**：可行性预演——126 文件重排后 `507 passed in 25.20s`、black 幂等 135 全绿、mypy 119 不变（工作区已还原）；范围候选 A（core+tests 72）/ B（全量 126）移交 DESIGN
- **Step 2 Review（已完成 2026-11-09）**: 独立复核 pass；**2 项 P3** 已回写——F-R1 TD-9 原文数值偏差（79 文件/7872 行 → 实测 77/135 文件、21199 改动行）、F-R2 §1.3 分目录构成初稿错误（core 26/3、tests 46/2 → 实测 **27/2、45/3**）；0 阻断
- **Step 3 设计（已完成 2026-11-09）**: [DESIGN_td9_black.md](DESIGN_td9_black.md)；**D1-D7**：全量 126 文件 / `black~=26.0` 锁定 / 门禁 `black --check .` / `.git-blame-ignore-revs` 两笔提交 / CI 不加 black step（如实声明未覆盖）/ 默认 exclude / 提交策略；V1-V12 验证契约
- **Step 4 Review（已完成 2026-11-09）**: 独立复核 pass；**3 项 P3**——F-D1 变更行数口径不自洽（core+tests 9169 → 全量 **+11145/−10054**）、F-D2 遗漏 `adapter.py` L66 门禁命令（语义改动须单列）、F-D3 缺 D5/保护路径证据出口（补 V10/V11）
- **Step 5 实施规划（已完成 2026-11-09）**: [IMPL_td9_black.md](IMPL_td9_black.md)；T-0~T-9 + RED-1~5 + 9 条危险操作排除表
- **Step 6 Review（已完成 2026-11-09）**: **1 项 P2 拦截**——F-I1「朴素 AST 等价」前提不成立：实测 `core/factory.py` 重排后 `ast.dump` 比较 **False**，根因 black 清理 docstring 行尾空白（改变 `Constant.value`）；修正为 **docstring 逐行 `rstrip` 归一化后比较**（实测 True）+ 排除 adapter.py + 新增 R8；另 2 项 P3（F-I2 暂存范围、F-I3 commit message 声明）
- **Step 7 验收清单（已完成 2026-11-09）**: [CHECKLIST_td9_black.md](CHECKLIST_td9_black.md) **43 项**（A10/B9/C4/D8/E6/F6），实测列全部占位（RULE-1 零预填）
- **Step 8 一致性 Review（已完成 2026-11-09）**: 机械校验 pass——**25 条链接 0 broken**、43 验收项、零预填（45 处占位、0 处预填 ✅）、7 条断言延续链贯通；**3 项 P3**——F-S1/S2 上游头部未同步 P17-P18/V12、F-S3 P12 口径歧义
- **Step 9 实施（已完成 2026-11-09）**: RED 5 项 → `black .` **126 reformatted / 9 unchanged（5.1s）** → 立即回归 **`507 passed, 82 warnings in 19.35s`** → 门禁扩展 → **GREEN**：`black --check .` exit 0 / **125/125 AST 等价**（排除 adapter）/ mypy **119 errors 不变** / numba `7 passed` / `__doc__` 两文件 `21 passed` / 收集 507 / 48 文件 / `.github/` diff 空 / diff **+10992/−9903**（容差内）；门禁 4 条：probe pass / unit-tests pass / **black-check pass（首次转绿）** / mypy-check fail(119)；`replay: 4 rows OK`；**1 项设计表述缺陷**（F-9-1：V11 将 engine_v2/factory 误列为「零 diff」，实为重排范围内 → 改为「允许格式 diff、语义由 V12 保」）
- **Step 10 ADD 审计（已完成 2026-11-09）**: 四阶段全过——**Phase 0** 不可审计措辞 0 命中（3 处「不确定面」为拒绝理由非断言）；**Phase 1** D1-D7 逐条落地（A1-A10/F3/E1 为证）；**Phase 2** 提交 1 实测 134 文件 = 126 py + 8 non-py，与 DESIGN §3 精确一致，语义改动仅 pyproject L64 + adapter L66 两行；**Phase 3** 盲区扫描 **0 项设计外改动**；**Phase 4** 目标未降级（真实合规 135 unchanged，非绕过）、mypy fail(119) 未伪装、CI 边界与 blame 限制如实声明、V12 AST 提供独立语义证据；**P1/P2 = 0，P3 = 13 项**全部处置；CHECKLIST **43/43**（42 ✅ + E3 附条件 ⚠️ 附实测数）
- **提交与远端复核（已完成 2026-11-09）**: 两笔提交 `4098629`（134 文件，style + 2 处语义）+ `17fc69d`（3 文件，零 py）已推送 `080f3a3..17fc69d`；run [`42609336249`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42609336249) 三 job success（3.12 1m25s / 3.11 1m17s / 3.10 58s），3.12 job 实测 `500 passed, 1 skipped, 408 warnings in 18.43s`（与 507−7 numba 推演一致）；`gh run watch --exit-status` 透传 exit 0
- **范围约束**: 126 py 文件纯格式 + 2 处语义改动（`pyproject.toml` L64 版本锁定、`adapter.py` L66 门禁范围）+ 4 文档 + 台账；`.github/`、`[tool.black]`、`[tool.isort]` 零改动；isort 未执行
- **验收口径**: `black --check .` exit 0；全量 507 passed；mypy 119 不劣化；AST 125/125 等价；CI `500 passed, 1 skipped`（**格式校验 `[未在 CI 覆盖]`**）
- **回退点**: 提交 1 `git revert`（提交 2 独立）；两笔连续 revert 可完全恢复

---

### 3.9 P-007 层 A（非引擎 mypy 清理）执行序与进度（2026-11-09）

判定为 **T1 完整管线**（`core/` 16 个非引擎文件；含 4 处真实缺陷修复与 1 处 Optional 防御，属 Layer-1 运行时行为面）：

- **Step 1 调研（已完成 2026-11-09）**: [RESEARCH_p007_mypy_layera.md](RESEARCH_p007_mypy_layera.md)；26 个 error 全量分类——**A 类真实缺陷 4 处 / 6 errors**、**B 类潜在缺陷 4 处 / 4 errors**、C 类纯注解 16 errors；A 类实证：A-1 `remove_monitor` 引用未定义 `RiskAction`（`NameError`）、A-2 `analyze_market_contagion` 调用不存在的 `evaluate`（`AttributeError`）、A-3 `create_trigger` 3 位置参数（`TypeError`）、A-4 `data.py` 重复定义且生效版本丢失安全默认值；A-3 的覆盖缺口实证为 `tests/test_engine_plugins.py:325-329` 被整段注释
- **Step 2 Review（已完成）**: 0 阻断，3 项 P3（F-R1 A-1 表述精度 / F-R2「潜在语义改动」/ F-R3 `name-defined` 引用）已回写
- **Step 3 设计（已完成）**: [DESIGN_p007_mypy_layera.md](DESIGN_p007_mypy_layera.md)；**D1-D9**：删死代码不改行为（P-010 另立）/ A-1 改无注解赋值 / A-2 改 `monitor()` / A-3 改 `dates=` / B 类 `assert`+`isinstance` / C 类 `cast` 禁 `type: ignore` / 3 项 smoke / `config_v2` 单点 / 引擎零改动 + U-006 不关闭
- **Step 4 Review（已完成）**: 0 阻断，2 项 P3（F-D1 `factor.py` 修法含糊 / F-D2 `global_contagion:192` 实为补注解）已回写
- **Step 5 实施规划（已完成）**: [IMPL_p007_mypy_layera.md](IMPL_p007_mypy_layera.md)；T-0~T-9 + RED-1~5 + 递减序（26→25→22→21→20→16→0）+ 9 条排除表
- **Step 6 Review（已完成）**: **3 项 P2 事实性修正**——F-I1 `portfolio.py:300` 报错对象实为 `cov_matrix`（非 `expected_returns`，原方案改完 error 不消失）、F-I2 `live_bridge.py` 全文无 `AssetType`（须新增运行期 import）、F-I3 5 个 `cast` 目标文件均未导入 `cast`；另 4 项 P3（F-I4 `stats: dict[str, Any]` 替代 int 截断 / F-I5 `factor.py` 行号与 `extend` 遗漏 / F-I6 smoke 构造具体化 / F-I7 P-010 必登记）
- **Step 7 验收清单（已完成）**: [CHECKLIST_p007_mypy_layera.md](CHECKLIST_p007_mypy_layera.md) **49 项**（A10/B10/C6/D10/E7/F6），实测列全部占位（RULE-1 零预填）
- **Step 8 一致性 Review（已完成）**: 机械校验 pass——**11 条链接 0 broken**、49 验收项、49 个验收行 0 预填；**1 项 P2**（F-S1 DESIGN 总览 D2 与正文/IMPL 自相矛盾）+ 2 项 P3（F-S2 D8「1 处修正」未计 cast 导入 / F-S3 A-4 不得写成 Fixed）已回写
- **Step 9 实施（已完成 2026-11-09）**: RED 5 项（26 / 119 / 507 / 135 / 1）→ T-1~T-6 递减核对（119→118→115→113→109→93）→ T-7 新增 3 项 smoke → **GREEN**：非引擎 **0 error** / mypy **`93 errors in 3 files`**（54/26/13 与基线逐字一致）/ **`510 passed`（17.84s）** / 新测试 `3 passed` / `black --check .` **136 unchanged** / 引擎三件套 **diff 空** / `type: ignore` 仍 1 处 / 测试文件 49 / diff **16 文件 +36/−87**
- **门禁 session**: `factorv3-p007-mypy-layera-20261109`——probe **pass** / unit-tests **pass** / black-check **pass** / **mypy-check fail(93，如实)**；`replay: 4 rows OK`
- **Step 10 ADD 审计（已完成 2026-11-09）**: 四阶段全过——**Phase 0** 不可审计措辞 0 命中；**Phase 1** D1-D9 逐条落地（A/B/D 证据列）；**Phase 2** +36 行 36/36 可归属 T-1~T-6、−87 = −48 死代码 + −12 `__main__` + −27 替换；**Phase 3** 盲区扫描 **0 项设计外改动**；**Phase 4** 目标未降级（4 处缺陷有根因探针 + 正向 smoke 双证）、mypy fail(93) 未伪装、边界如实（P-010 / `-O` / 探针时点）；**P1/P2 = 0，P3 = 11 项**全部处置；CHECKLIST **49/49**
- **提交与远端复核（已完成 2026-11-09）**: 单笔 `e0247ce`（23 文件，+1211 −88）已推送 `8082784..e0247ce`；run [`42614740925`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42614740925) 三 job success（3.12 1m06s / 3.11 1m04s / 3.10 53s），3.12 实测 `503 passed, 1 skipped`（= 510 − 7 numba）
- **范围约束**: 仅 `core/` 16 文件 + 1 个新测试文件 + 4 文档 + 台账；引擎三件套、`pyproject.toml`、`.github/` 零改动；零新增 `# type: ignore`；`data.py` 仅删 48 行死代码（未合并安全默认值）
- **验收口径**: 26 → 0；119 → 93（改善 21.8%）；507 → 510；`mypy-check` 仍 fail，**U-006 不关闭**，层 B（93 errors）另立批次
- **回退点**: 单笔提交 `git revert` 即可完全恢复（含测试与文档）

---

### 3.10 P-010（辅助数据缺失处理）执行序与进度（2026-11-09）

判定为 **T1 完整管线**（`core/data.py` 数据层行为变更；含 1 处已披露的行为变更）：

- **Step 1 调研（已完成 2026-11-09）**: [RESEARCH_p010_aux_defaults.md](RESEARCH_p010_aux_defaults.md)；15 条本仓事实 + 4 类判定——**D-1 幂等缺陷（实测 `.st` 3 次 → 6 次读盘；100 次 → 206 次 / 144.90 ms）**、**D-2 类型契约缺陷（`suspend` 声明 DataFrame 实返 None）**、D-3 停牌/ST 缺默认值（P3）、D-4 行业/市值无可辩护默认值（非缺陷）；**关键反证**：旧版停牌默认 `True` 按 `1=停牌` 语义等于「全市场停牌」，旧默认值不可复制
- **Step 2 Review（已完成）**: 0 阻断，3 项 P3（F-R1 D-3 降级 / F-R2 量化读数 / F-R3 方案 B 覆盖声明）已回写
- **Step 3 设计（已完成）**: [DESIGN_p010_aux_defaults.md](DESIGN_p010_aux_defaults.md)；**D1-D7**：幂等 guard / 停牌·ST 默认 `0` / 行业·市值保持 `None` / 消费方零改动 / 4 项测试 / **D6 末日可交易性变更披露** / 幂等边界；V1-V8
- **Step 4 Review（已完成）**: **1 项 P2**（F-D1 初稿遗漏 `_build_next_day_tradable_mask` 末日 True→False 的行为变更）+ 2 项 P3 已回写
- **Step 5 实施规划（已完成）**: [IMPL_p010_aux_defaults.md](IMPL_p010_aux_defaults.md)；T-0~T-6 + RED 5 项 + 8 条排除表
- **Step 6 Review（已完成）**: 0 阻断，3 项 P3（F-I1 assert 与 R4 矛盾 / F-I2 行业·市值 warning 遗漏 / F-I3 夹具表述）已回写
- **Step 7 验收清单（已完成）**: [CHECKLIST_p010_aux_defaults.md](CHECKLIST_p010_aux_defaults.md) **36 项**（A9/B7/C9/D6/E5）
- **Step 8 一致性 Review（已完成）**: **11 条链接 0 broken**、36 项验收、0 预填；2 项 P3（F-S1「仍 514」表述 / F-S2 C9 DoD 二义）已回写
- **Step 9 实施（已完成 2026-11-09）**: **实施期发现 1 项**——原计划的幂等测试用 `.st` 不可行（D2 后 `.st` 恒非 None，不再触发重载）；改用 `.industry`（保持 None）作判据，实测 guarded **1 次** / guard-off 模拟 **3 次**。GREEN：`514 passed`（24.26s）/ 新测试 `4 passed` / mypy **93** / black **137 unchanged** / 消费方 diff 空 / `data.py` **+33 −2**
- **门禁 session**: `factorv3-p010-aux-defaults-20261109`——probe pass / unit-tests pass(514) / black-check pass(137) / mypy-check **fail(93，如实)**；`replay: 4 rows OK`
- **Step 10 ADD 审计（已完成 2026-11-09）**: 四阶段全过（Phase 0 措辞 0 命中 / Phase 1 D1-D7 逐条落地 / Phase 2 diff **+33 −2** 与 69 行测试量级一致 / Phase 3 盲区 0 / Phase 4 真实缺陷有计数与探针双证、D6 行为变更明示）；**P1/P2 = 0，P3 = 8 项**全部处置；CHECKLIST **36/36**
- **提交与远端复核（已完成 2026-11-09）**: 单笔 `ac48a22`（8 文件，+883 −3）已推送 `e6ed18d..ac48a22`；run [`42620788610`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42620788610) 三 job success，3.12 实测 `507 passed, 1 skipped`（= 514 − 7 numba）
- **范围约束**: 仅 `core/data.py` + 1 个测试文件 + 4 文档 + 台账；`filter/`、`core/factor.py`、`core/config.py`、`pyproject.toml` 零改动；零新增 `# type: ignore`
- **行为变更（D6，如实声明）**: 停牌数据缺失时 `_build_next_day_tradable_mask` 末日由 True → **False**（有数据路径的既有语义，末日无「次日」）；其余掩码数值不变；仓库夹具不受影响
- **回退点**: 单笔提交 `git revert` 即可完全恢复

---

### 3.11 P-007 层 B（引擎 mypy 93 errors 清理）执行序与进度（2026-11-09 起）

判定为 **T1 完整管线**（`core/` 三个引擎相关文件 + 共享接口契约）：

- **Step 1 调研（已完成 2026-11-09）**: [RESEARCH_p007_mypy_layerb.md](RESEARCH_p007_mypy_layerb.md)；基线 `93 errors in 3 files`（engine_v2 54 / engine_v3_vector 26 / factory 13），错误码 `union-attr 59 / index 16 / no-any-return 9 / arg-type 4 / name-defined 2 / var-annotated 1 / valid-type 1 / misc 1`；24 条本仓事实（P1-P24）+ 16 条外部锚点（15 T1 / 1 T3）；**关键发现**——A-1 `_composite_signal` 为 None 可从公开 API 到达（`factor_files=[]` → 100 条 ERROR 被 `except Exception` 吞 → 空回测，E2 探针）；A-2 `_generate_results()` 无 setup 守卫（`AttributeError`）；B-1 `IPositionTracker.get_snapshots` 声明 `list[dict]` 与 `PositionTracker` 实际返回不符；B-2 `IExecutionSimulator` 缺 `trade_log`；**`setup()` 零注解 → 函数体不受检查**（`--check-untyped-defs` 另曝 9 条）
- **Step 2 Review（已完成 2026-11-09）**: 独立 pass——复算 10 项全过（mypy 93 / 102 / 216、分组统计、探针 ×5、引文 14 条逐字命中）；文献验证表 15 已验证 / 1 未验证（A16 PyPI 直取失败，T3 不承载结论）；**1 项 P2（F-R1 P22 失实：首轮 Grep `glob="tests/*.py"` 静默空匹配，path 直指后实测 factor_files 37 行/10 文件、`_composite_signal` 8 行、`setup()` 9 处；6 处测试手动赋值 `_composite_signal` 反而加强 A-1 的测试缺口结论）+ 6 项 P3（方案编号改名 FC/PR/ST、A-2 行措辞、A6 版本 3.12.15、X1 机制精确化、A4 升级已验证 + mypy stable 版本号降级未验证、本机 2.1.0 版本差声明）全部已回写**；Q1-Q4 待裁决
- **Q1-Q4 补充调研（已完成 2026-11-09）**: [RESEARCH_p007_mypy_layerb.md](RESEARCH_p007_mypy_layerb.md) §12；按 `DECISION_MATRIX_TEMPLATE.md` v1.0 七维矩阵（成本/收益/可维护性/兼容/升级潜力/短期/长期）+ 5 条新增外部锚点（PEP 20 / PEP 387 / mypy Getting started / SemVer 2.0.0 / ignore-without-code）；**新增事实**——零信号回退在 `MinVarianceOptimizer` 下会建任意组合（E2：选中 `['000001','000002']` 权重和 1.0，仅等权滤零）；4 个具体组件**全部**不满足各自协议（含 `ExecutionSimulator.execute_order` 独立冲突）；`core/` 未注解函数仅 4 个（116 行）；CI mypy 步骤 `|| true` **永不失败**。**推荐 Q1-A fail-fast / Q2-A 最小真实化 / Q3-A 不打开 / Q4-A 关闭 U-006**
- **Q1-Q3 深度分析（已完成 2026-11-09）**: §13；新增 9 条外部锚点（PEP 544 / Liskov & Wing 1994 / mypy `existing_code` / arXiv `2109.05049` / arXiv `1704.00778` / Fowler《Fail Fast》/ pydantic Settings / SO 77002238 / SO 68471392）+ P34/P35；三问逐条「支持/反驳」对账，方向不变：Q1-A、Q2-A（`trade_log` 细化为 `ITradeLog` 最小协议，+9 行）、Q3-A（附未来 B 的 4 步实施顺序）。关键澄清：`setup()` **从未调用** `cfg.validate()`（P34），Q1-A 是新增守卫而非接线
- **裁决记录（2026-11-09）**: **Q1 = A fail-fast / Q2 = A 最小真实化（含 `ITradeLog` 最小协议）/ Q3 = A 不打开 / Q4 = B 保持开启**（用户）——U-006 不在本批关闭，本批只交付 93 → 0 与门禁 verdict 变化；Q1-Q3 收敛，可进入 Step 3 DESIGN
- **Step 3 DESIGN（已完成 2026-11-09）**: [DESIGN_p007_mypy_layerb.md](DESIGN_p007_mypy_layerb.md)；D1-D9 决策（D1 fail-fast 落在 `setup()` 入口以避免部分初始化；D2 `get_snapshots` + `ITradeLog`；D3 `_generate_results` 守卫；D4/D5/D6 局部别名窄化 78 条；D7 factory 13 条；D8 2 项 smoke）；精确变更面 **4 个 core 文件 + 1 测试**；验证契约 V1-V11（`mypy core` 93→0、`--check-untyped-defs` 仍 9、`514→516 passed`）；风险 R1-R9
- **Step 4 DESIGN Review（已完成 2026-11-10）**: 独立 pass——复算 8 项（含 `--check-untyped-defs` 102/4 files 拆分 engine_v2 +7 / data_v3 +2 → V3「9 in 2 files」成立）+ **E2 探针 ×2 验证设计形态**；**1 项 P1（F-D1：`trade_log: ITradeLog` 可变属性触发 PEP 544 不变性，实现方不符 → 改为只读 property 成员，探针实证 Sim/MockSim 双通过）+ 3 项 P3（L762 物理双行口径注记、`__future__ annotations` 去引号统一、补 V12 测试文件数）全部回写**；V 契约扩为 V1-V12；**Step 4 通过**
- **Step 5 IMPL（已完成 2026-11-10）**: [IMPL_p007_mypy_layerb.md](IMPL_p007_mypy_layerb.md)；T-0~T-8 任务分解 + **递减算术 93 → 91 → 86 → 39 → 13 → 0**；逐方法 `self.<field>` 引用计数（engine_v2 替换 48 处 / 消除 47 条；v3 替换 27 / 消除 26）；别名放置规则（有早退守卫的方法，别名下移到守卫之后，零行为 delta）；外部案例 4 条（mypy Protocol 不变性 / mypy narrowing+cast / Dropbox 4M 行渐进迁移 / pytest match）+ 本仓层 A 递减先例；零新增依赖
- **Step 6 IMPL Review（已完成 2026-11-10）**: 独立 pass——事实核实 14 项（含 base/flag 错误清单逐行 diff）；**1 项 P2（F-I1：V3/RED-3 的 GREEN 目标失实——flag 增量 7 条中 L231 随 T-2 协议修正消失，批后残差 = 8（engine_v2 6 + data_v3 2）而非 9/7；已回写 IMPL + DESIGN V3/D2 + RESEARCH U-3 注记三处）+ 3 项 P3（L194 物理双条口径、D6 `signal_matrix` 命名双向对齐、black 折行实施期残余）**；**Step 6 通过，可进入 Step 7**
- **Step 7 CHECKLIST（已完成 2026-11-10）**: [CHECKLIST_p007_mypy_layerb.md](CHECKLIST_p007_mypy_layerb.md)；**54 项验收**（A 行为 7 / B 接口 7 / C 窄化 7 / D 测试 6 / E 验证口径 12 / F 台账 7 / G 排除 8），每项绑定 DoD 证据出口与上游锚点；**Step 7 只定义「怎么算做完」，实测列全部 `[待 Step 9]`（RULE-1 零预填）**；§10.1 统计表结构就位（Step 10 回填纯整数并满足逐行/总计算术）
- **Step 8 一致性 Review（已完成 2026-11-10）**: 独立 pass——机械校验（链接 12 条 0 broken / 验收行 54 含✅为 0 / 计数矩阵 12 项 / 断言延续链 8 条全贯通 / 术语 5 组一致）；**1 项 P3（F-S1：DESIGN D9 汇总行「仍 9」与 V3 修正后的 8 矛盾，Step 6 漏改 → 已回写 DESIGN D9）**；其余 Grep 命中均为合法历史引用（IMPL F-I1 引旧文本、RESEARCH U-3 差值原始定义带注记）；**可进入 Step 9 实施**
- **Step 9 实施（已完成 2026-11-10）**: T-0 RED（mypy `93 errors in 3 files` / 盲区 `102` / 新 smoke `2 failed`——① `data\close.pkl` 缺失的 `FileNotFoundError`、② `AttributeError: 'NoneType'...get_snapshots`，与预期「DID NOT RAISE」形态不同，按实测记录）→ **递减逐格命中**：T-2 91（52/26/13）→ T-3 86（47/26/13）→ T-4 39（0/26/13）→ T-5 13（0/0/13）→ T-6 **0**；GREEN：`mypy` 29 文件全绿 / 盲区 `8 errors in 2 files` / `516 passed` / black `138 files unchanged` / `type: ignore` 1 / 测试文件 51 / `gate mypy-check verdict=pass`。**1 项 P2（F-S9-1：D1 无条件 fail-fast 使 13 个既有用例失败——注入 `factor_pipeline`+`factor_combiner` 后以空 `factor_files` 调 `setup()` 再手工注入信号；守卫收紧为「默认因子路径且空 `factor_files`」才抛，已回写 DESIGN D1 + IMPL T-1）**；1 项 P3（F-S9-2 black 折行）；CHECKLIST 实测回填 **47/54 ✅**（余 7 项属 Step 10 台账/提交/CI）
- **Step 10 ADD 审计（已完成 2026-11-10）**: 四阶段全过（Phase 0 可审计 / Phase 1 D1-D9 全实现带行号 / Phase 2 无静默偏离——2 项偏离均已登记回写 / Phase 3 盲区扫描 **47 hunk / 379 改动行 0 项设计外** / Phase 4 意图达成）；取证矩阵 10 行回填（CHECKLIST §9.2，E1-E4，无 E5）；门禁链统一 session `factorv3-p007-mypy-layerb-20261110`——probe / unit-tests / black-check / mypy-check **4 gate 全 pass**，`replay: 4 rows OK`；**2 项 P3**（F-A1 豁免路径残留盲区——注入 pipeline+combiner 后忘记注入信号仍静默空回测，与 U-3 并列下批次评估；F-A2 发现记录核查非跨批次模式，不新增 discoveries 条目）；CHECKLIST §10.1 统计与 §10.2/10.3 签字回填
- **提交推送与远端复核（已完成 2026-11-10）**: 主提交 `05af52f`（11 files，`+2362/−130`）已推送 `762ff5f..05af52f`；run [`42666962752`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/42666962752) **三 job success**，3.10/3.11/3.12 均 `509 passed, 1 skipped`；本地 516 − CI 510 = 6 项差与层 A/P-010 恒定差同构（numba 模块 `importorskip`），本批 2 项 smoke 在 CI 真实执行；docs 回填 `54/54 ✅`（CHECKLIST）+ hash/run 绑定
- **本批收口**: P-007 层 A+B 全部完成（`core/` mypy **168 → 0**，全仓基线 119 → 93 → 0）；`mypy-check` 门禁 verdict=pass；**U-006 按 Q4=B 保持挂起**（含 U-3 盲区残差 8 与 F-A1 豁免路径盲区，下一批次一并重评）；远期候选 P-004 / P-005 待用户指令

### 3.12 P-011（回测准确性验证、学术规范与基准比较）执行序与进度（2026-11-10）

判定为 **T1 完整管线**（调研批；若实施将触及 `tests/`、`core/`、`scripts/`，可能含 CI）：

- **立项（2026-11-10）**: 用户四问——①如何判断回测准确性；②如何验证建模/求解/程序/数据正确且符合学术规范；③是否具备断点排查与模型·程序·数据 bug 诊断；④是否需要 Qlib / Backtrader / VectorBT 作为基准比较、如何处理
- **Step 1 调研（已完成 2026-11-10）**: [RESEARCH_backtest_validation.md](RESEARCH_backtest_validation.md)；**16 条外部锚点**（A1-A16：Qlib PIT/复权/CI、Backtrader Testing Guide、VectorBT Contributing、LEAN Regression Testing、NautilusTrader parity、Arnott-Harvey-Markowitz 22 问、PBO/CSCV、DSR、Harvey-Liu-Zhu t>3.0、Open Source Asset Pricing、蜕变测试 review、pandera、可复现三条件、确定性 replay）+ **18 条本仓事实**（P1-P18，E1/E3/E4 逐条绑定 `@05af52f`）
- **关键发现**: ①准确性四层判据中 **L1/L2（组件级、内部对账）强、L3（跨实现差分）弱、L4（统计级）半缺**；②`test_08_no_future_info_leakage` 名不副实（只查 NaN 形状，不查时间方向）；③`test_v3_engine_integration.py` 声称「V3 与 V1/V2 可比」但 0 个跨引擎数值对比；④V2 次日开盘成交 vs V3 当日 close 成交，**两引擎默认不可比**，任何外部框架对拍必须先做口径映射；⑤断点排查「事后可查（176 处日志 + EventLog + 4 诊断出口）、过程不可查（无逐日 trace / 无 debug 开关 / 数据无 schema）」；⑥Sharpe 双口径（rf=3% vs rf=0）、无多重检验、`benchmark` 仅暂留接口
- **产出**: 四层判据表 + 逐问诊断 + 四组方案 7 维矩阵（Q1 准确性 / Q2 学术规范 / Q3 断点排查 / Q4 基准比较）+ L0-L3 建议路线 + **U-1~U-4 四元块**（待裁决）
- **Step 2 Review（已完成 2026-11-10，独立 pass）**: E1（`05af52f..2c34283` core/filter/tests 零 diff；`Glob tests/test_*.py`=51；`breakpoint/pdb`=0）+ E3 抽检 5 处全命中（Sharpe rf=3% `analytics.py:88-92` / V3 rf=0 `engine_v3_vector.py:170-174` / `benchmark` 暂留 `config.py:371` / `test_08` 无时间方向 / V3 当日 close 成交）+ 计数矩阵（A=16 / P=18 / 文献 14 连续）；**F-R4（P3）§5.2 幸存者偏差行补 P-012 U-1 裁决联动注**；F-R5（初判 A16 等级不一致）读回核实为**误报核销**。**P1=0，通过**
- **Step 2 补充调研（已完成 2026-11-10，§11）**: P0 决策门剩余项外部检索——**A17-A30 共 14 新锚点 / 文献 15-28**（SciPy2020 差分 property、Barr oracle 综述、metamorphic ML、golden master、OSTI 科学软件测试、**美联储 SR 11-7 + SR 26-02（2026 取代）**、Baker 2016 Nature 复现调查、**NautilusTrader DST 确定性契约**、MLflow manifest 三件套、backtrader/vectorbt 实测对拍（默认参数差 5.5%、「一致是 manufactured」）、成交模型不一致根因、量子模拟器交叉验证、**变更分解受控实验 arXiv 1805.10978**）
  - **U-1 → V-A**：L1/L2 先行（参考实现差分 + metamorphic 属性）；golden 直接锁现状会焊死 P-012 已证实缺陷（A20）
  - **U-2 → S-A + S-C 首批**（SR 26-02 使独立验证+回测对照成合规基线）；S-B 挂起至对外发布需求（无 trials log 则 DSR/PBO 无数据可算）
  - **U-3 → D-A 逐日 trace + D-B run manifest**（A25 DST 契约 / A26 MLflow 三件套）；D-C 交互式不采纳；trace 与六层归因共用 dump
  - **U-4 → X-A 口径映射 + 内核差分**（A27/A28：默认参数对拍必败；A30① 基础任务交叉验证形态）；X-B 仅被明确要求时重审
  - **合并判定 → 独立两个 DESIGN、P-012 先行**（A30② 受控实验支持按概念拆分；合并使六层归因与 Step 8 计数矩阵跨基线失效）
  - **U-6~U-9**：交叉引用 P-012 §12（证据已足，不重复）；D-B manifest 与 U-6 manifest 字段兼容已确认
- **待办（P0 决策门剩余）**: U-1~U-4 与合并判定**确认**（推荐已给出，见 §11）；确认后 P-012 先进 Step 3 DESIGN，P-011 DESIGN 待 P-012 L2/L4 落地后启动
- **Step 3 DESIGN（已完成 2026-11-10）**: [DESIGN_backtest_validation.md](DESIGN_backtest_validation.md)；证据时点 `@dc71c1a`（P-012 收官后 HEAD，`550 tests collected`）。**D1-D9**：六批切分（B3 唯一行为批次 = 报告口径统一；其余零数值）+ 不变量模块 + 参考实现差分 + 事件级等价 + 指标单一口径 + 偏差声明 + run manifest + trace 复用 P-012 `LayerDumper`。**I1-I10** 不变式（NAV/持仓/成本/收益恒等 + V3 三式 + manifest 可恢复 + 口径唯一 + trace 完备）。**设计期读码发现（E3 @`dc71c1a`）**：F-D1 V2 无「关闭 T+1」配置（`engine_v2.py:933`）→ 全历史逐日对拍不可实现、降级事件级等价并登记 U-D2；F-D2 V2 整数股 + `value_buffer=0.985`（`target_positions.py:51/130-134`）；F-D3 ~~年化分母 `252/n` vs `252/(n-1)`~~（**Step 4 E2 证伪**：两引擎均 252/N；真实差异 = rf 口径 + 回撤符号相反 + V3 缺锚点，见 Step 4 记录）；F-D4 `commission_min=5` 在零费率下仍生效（`execution.py:355-356`）；F-D5 层 dump 为 CSV 且 `pyarrow` 未声明；F-D6 V3 信号不经 `FactorPipeline`。**替代方案** 5 个被否决/延后（golden / 外部对拍 / 全历史对拍 / 交互式调试 / parquet trace）。**未决项 U-D1~U-D4**（golden 时点 / V2 同日收盘模式 / trace 保留策略 / manifest CI 完整性）
- **Step 4 Review（已完成 2026-11-10，独立 pass，DESIGN §13）**: 审查基座 GLM-5.3-Flash ≠ 作者基座 DeepSeek-V4.1-Flash（RULE-5 异构满足）。**E1/E3 锚点复核**：F-D1/F-D2/F-D4/F-D5/F-D6 全命中（F-D1 原引 `:904` 不精确 → F-R2 修正 `:896-900/:927-931/:933`）；新增取证 `_refresh_last_nav` 不产生快照（`engine_v2.py:430-440`，V2 快照数=N）、test_16 锚定 V2 回撤正值（`test_real_ashare_strict_validation.py:610-630`）、calmar 依赖 mdd>0（`analytics.py:112`）、tracker 第三实现正值（`tracker.py:426/440`）、V3 负值被 test_numba/test_v3_engine_integration 锚定。**E2 探针**（`%TEMP%\p011_step4_probe.py`）：V2/V3 年化分母**均 252/N**（正文原断言「N−1 vs N 不一致」**被证伪**）；V2 mdd=+0.19 vs V3 mdd=−0.1（**符号相反**）；V3 回撤**缺初始锚点低估幅度**（pv=[100,90,81] 真实 19% 报 10%）。**发现 4 项全部回写**：F-R1（P1——F-D3 重写 + D5 重写：分母维持 252/N 零变化、回撤统一量级约定、V3 kernel 补锚点 + results 层取量级；§4.2/§5.4/I9/§7.3/§10.2 同步）、F-R2（P2 锚点修正）、F-R3（P3 §4.5-3 措辞）、F-R4（P3 §10.2 消费方清单：唯一需更新断言 = test_v3_engine_integration:217）。可追溯性 9/9；归因扭曲检查通过（A27/A28 否决为多因）。**P1 回写后残差 = 0，Step 4 通过，可进入 Step 5**
- **Step 5 IMPL（已完成 2026-11-10）**: [IMPL_backtest_validation.md](IMPL_backtest_validation.md)；证据时点 `@dc71c1a`。**任务分解 T-0~T-14** 映射六批（B1 不变量+参考差分 / B2 组件差分+事件等价+口径文档 / **B3 报告口径（唯一行为批）** / B4 偏差声明 / B5 manifest / B6 trace）。**RED 基线 R1-R10**（550 passed / black 153 / mypy 0 / 盲区 4 errors 2 files / collect 550；R6 指标探针 E2 已录；R7 B3 before 待 T-0 记录）。**RED 形态按批登记**（B2 诚实声明为描述性验证：首跑即绿是预期，失败即缺陷）。**接口与公式**：`core/invariants.py`（I1-I7 + `check_all`）、`tests/_reference_impl.py`（4 参考函数，要求比特一致）、`core/metrics.py`（252/N、回撤含锚点、量级约定）、`core/validation.py`、`core/manifest.py`（指纹/哈希/序列化白名单）、`tests/_synth_fixture.py`（合成夹具复用）。**T-5 事件等价**：TV=1e7 / P=[10,25] → V2 `[492500,197000]` vs V3 `[500000,200000]`，NAV 三日全等，cash 差 150,000，阴性对照 `[7500,3750]`。**V1-V16**（含 B3 Δ 表、change_report 全零、指纹稳定、回退演练）；新增 52 用例 → 预期 **602 passed** / black **167**。**待 Step 6 Review 独立 pass**
- **Step 6 Review（已完成 2026-11-10，独立 pass，IMPL §8）**: 审查基座 GLM-5.3-Flash ≠ 作者基座 DeepSeek-V4.1-Flash（RULE-5 异构满足）。**E2 探针**（`%TEMP%\p011_step6_probe.py`）：numba **0.65.1** 本地可用且 `@njit` **默认参数编译 OK**（§2.2 最高风险声明成立，M6 API 下限教训过）。**E1/E3 事实核实 12 项**：PerformanceAnalyzer 8 处调用全零参（默认参数兼容）、config.py:13 已导入 Literal、`--profile` CLI 存在、get_execution_stats/factor_dict→factor_data/B3 断言行号全命中；**1 项证伪**：TradeLog 方法名 `get_all_trades` 不存在。**发现 5 项全部回写**：F-I1（P2——接线改 `get_trades()`，execution.py:71-77）；F-I2（P2——R7 夹具「60 日×10 股」不可行，baseline 下限 MIN_STOCKS=31/MIN_DAYS=51，改 31 股×60 日）；F-I3（P2——T-0 收窄为 B1 的 2 个测试文件 + 2 辅助，B2-B6 测试各批实现前创建，防失败骨架破坏零数值批次绿性）；F-I4（P3——「§4.10」悬空引用改「T-10」）；F-I5（P3——DESIGN §4.1 `check_return_identity` 补 `initial_capital` 形参，Step 6 回写）。**覆盖 9/9**（D1-D9 ↔ T/批次）；算术核对通过（52=10+9+5+5+8+4+7+4；602=550+52；167=153+14）。**P1=0，Step 6 通过，可进入 Step 7**
- **Step 7 CHECKLIST（已完成 2026-11-10）**: [CHECKLIST_backtest_validation.md](CHECKLIST_backtest_validation.md)；按批次分组、逐条绑定证据出口，**共 76 项**（A 不变量 8 / B 参考差分与事件等价 10 / C 报告口径 10 / D 偏差声明 5 / E manifest 7 / F trace 4 / G 测试 8 / INV 不变式 10 / RL 红线 9 / DOC 台账 5）。**RULE-1**：实测列 **76 行全 `[待 Step 9]`、零预填**（机械计数 76 行；全文 78 含 2 处说明性引用）。**目标末态**：602 passed（550+52）/ black 167 / mypy 0 / 盲区 4 errors 2 files 不劣化 / 68 测试文件。**§8 预登记 5 项核对点**（双向引用 / 0 预填 / 断言延续 / 术语 7 组 / 文档无矛盾）；**§10.1 分母登记 76 待办**；§9 ADD 审计与 §10.2/10.3 签字留待 Step 9/10
- **Step 8 一致性 Review（已完成 2026-11-10，独立 pass，CHECKLIST §8）**: 审查基座 GLM-5.3-Flash ≠ 作者基座 DeepSeek-V4.1-Flash（RULE-5 异构满足）。**机械校验**：四文档 markdown 链接 **13 条 0 broken**；清单 ID **76 个连续无缺号无重复**（A8/B10/C10/D5/E7/F4/G8/INV10/RL9/DOC5）；`[待 Step 9]` = 78 = 76 表格行 + 2 说明性引用（自洽）；实测列 `✅` = 0（全文 2 处均在 L8/L190 说明性文本）；§10.1 分母 8+10+10+5+7+4+8+10+9+5 = **76** 自洽；四文档 **0 个** STEP_GAP/CONFLICT/FALSIFIED/单源标记（RESEARCH U-1~U-4 已在 §11.8 全部裁决闭合）。**预登记 5/5 通过**：双向引用（含 ADR-002/003/005/007/012/017 存在性）、0 预填、断言延续、术语 7 组（量级约定 DESIGN12/IMPL2/CL2、事件级等价 DESIGN12/IMPL3/CL2，无漂移；golden 用法统一）、文档无矛盾（D→I 签名 / 批次↔任务 / V↔G 16 项全有归宿 / 目标末态 602/167/68 三文档一致）。**发现 3 项 P3 全部回写**：F-S8-1（A 组头注 T-1/T-2/T-3 → T-1/T-3，T-2 验收项在 §2）；F-S8-2（C5 锚点 DESIGN §2.2 → IMPL §2.2）；F-S8-3（预填判据精确化：实测列 ✅=0 vs 全文 2）。派生需求预检：实施未开始，无实施期派生需求；完整清点留 Step 10 Phase 3。**P1=P2=0，Step 8 通过，可进入 Step 9**
- **Step 9 实施（已完成 2026-11-10）**: 六批各一提交 + 1 补丁——B1 `cd6d619`（`core/invariants.py` I1-I7 + 参考实现 + 不变量/差分测试 20 项）、B2 `26929c6`（V2 组件 8 + 事件等价 5 + `BACKTEST_CALIBER_MAPPING.md` 5 章）、B3 `9ec9f7d`（**唯一行为批**：`core/metrics.py` + analytics 委托 + V3 kernel rf/锚点/量级）、B4 `e59dee2`（`core/validation.py` 偏差声明）、B5 `beaa3a1`（`core/manifest.py` 运行清单）、B6 `b6bcee3`（`cli.py --trace-dir` + trace 完备 4 项）、补丁 `d270511`（manifest E1/E7 用例）。**末态读数**：`609 passed`（550 + 59；逐文件 11/9/8/5/9/4/9/4）、black **167 unchanged**、mypy 门禁 `Success: 36 files`、盲区 `4 errors 2 files` 不劣化、测试文件 68。**B3 归因双证**：Δ 表（V2 vol 0.08122845→0.08189931、sharpe −1.45492→−1.44300；V3 mdd −0.02965→+0.02965、sharpe 0.93900→0.59117 == rf/vol；其余字段 0 或 1 ulp）+ `change_report` `residual 0.0` / `attribution_complete true` / 六层 `changed` 全 0。**实施期发现**：F-S9-1（**P1** 快照浅拷贝共享 `Position` → 引擎实跑 53 项 I1/I2 违规，改逐 Position `replace()`，NAV 标量不变）；F-S9-2（numba `np.sum` 顺序累加 vs NumPy pairwise，参考实现改 `_seq_sum`，`py_func` 路径 `rtol=1e-12`）；F-S9-3（同日多快照 → I2 跳过，补 ambiguous 用例）；F-S9-4（阴性对照 `3_750`→`3_000`）；F-S9-5（trace 自差分 residual 1.16e-10 → `<1e-8`）；F-S9-6（B3 单提交回退在 `config.py` 1 处行相邻冲突，净回退 7 文件）；F-S9-7（V3 三个 `check_*` 为公共 API，无直接单测，I5-I7 由参考差分覆盖）。**回填**：IMPL §9、DESIGN §4.2/§4.5/§6、CHECKLIST 76 项、CHANGELOG。**远端 CI**：首跑 `42768109104` 在 3.11 暴露无 numba 路径（主用例 cash 末位差 2.3e-10，F-S9-2 远端补正）→ 补丁 `7bcdd57`（JIT 活跃比特一致 / 否则 `rtol=1e-12`）→ run `42768525717` **三 job 全 success**（3.10 `602 passed, 1 skipped`，本地 609 − 7 为 numba 相关 `importorskip`）；CHECKLIST **76/76**
- **Step 10 ADD 审计（已完成 2026-11-10，CHECKLIST §9）**: 四阶段全过——Phase 0 措辞扫描 0 命中 + 发现 D5 交付物无验收行的 Phase 0 缺口；Phase 1 D1-D9 全实现带行号（E3 @`a754a2d`）；Phase 2 numstat 24 文件对账 + 公式逐字 + 偏差闭环（F-S9-1~7 + F-A1~A3）；Phase 3 盲区扫描 24 文件 diff 全文**发现 3 项、0 项无依据代码行为**（保护路径 `pyproject`/`.github`/`change_report.py`/`execution.py`/`data.py`/`filter/` diff 全 0）；Phase 4 Iron Law——**F-A1（P2）即反例**：`metrics_method` 声明测试全绿仍缺失，由审计捕获并修复 `a754a2d`（`METRICS_METHOD` 常量 + V2/V3 接线，断言并入既有 2 用例，609 不变）。**P1=0 / P2=1（已修复）/ P3=2（已回写）**；门禁链审计时点 4 pass + `replay: 10 rows OK`；RULE-5 异构复审留待独立会话（同 P-012 限定）
- **Step 11 审计总结（已完成 2026-11-10，用户指令扩展步）**: [AUDIT_SUMMARY_backtest_validation.md](AUDIT_SUMMARY_backtest_validation.md)——四问→交付映射、Step 1-11 时间线（异构 Review 4 轮全命中实质问题；F-S9-1 由观测网自身暴露；F-A1 为唯一漏网 P2，根因「设计交付物无验收行」）、**28 项发现全量归并**（P1=2 / P2=7 / P3=19，全部闭环）、13 提交链、末态指标、能力边界声明、遗留 5 项（RULE-5 异构复审待执行；U-D4 标注实际闭合）与 3 条流程建议（Phase 0 验收行映射前置 / 观测网先行 / CI 无 numba 一等场景）；无新发现（2 项 P3 注记归并）
- **RULE-5 异构第二会话复审（已完成 2026-11-10，用户指令）**: 复审基座 **GLM-5.3-Flash ≠ 作者基座 DeepSeek-V4.1-Flash**（异质性成立；复审会话上下文经压缩，近似独立会话），按 CHECKLIST §9.3 取证矩阵 **E1-E5 全量独立重放**（§9.6，复审时点 HEAD `025b412`）——E1 全命中（`609 passed` / black 167 unchanged / mypy 0（36 files）/ 盲区 4 errors 2 files / collect 609 / `replay: 10 rows OK` / 14 提交链 + 24 文件 numstat + 保护路径 diff=0）；E3 锚点 @`025b412` 抽查（2 处漂移 = F-R5-1，系 F-A1 修复插入行后的旧行号残留，已就地修正）；E4 盲区重扫（engine_v2 全 9 hunk + config 3 行归属 + 保护路径）确认审计「发现 3 项」无漏报；E2 `[未入仓-不可重放]` 与 E5 两项未覆盖声明诚实性成立。**复审 pass：0 P1 / 0 P2，2 项 P3 文档残留（F-R5-1 锚点漂移、F-R5-2 行数口径）就地修正，审计结论维持不变**

### 3.13 P-012（偏差防护与接口锁定）执行序与进度（2026-11-10）

判定为 **T1 完整管线**（专项调研批；若实施将触及 `core/data.py`、`filter/`、`core/interfaces.py`、`tests/`）：

- **立项（2026-11-10）**: 用户五问——①幸存者偏差；②前视偏差；③复权；④ST / 停牌；⑤接口锁定。**口径声明**：接口锁定按「契约是否唯一真源 / 实现是否可替换 / 版本兼容是否可验证」取证；若指数据供应商锁定见 P16-P18，留 U-5 裁决
- **Step 1 调研（已完成 2026-11-10）**: [RESEARCH_bias_interface.md](RESEARCH_bias_interface.md)；**16 条外部锚点**（Qlib PIT、Shumway 退市偏差、CRSP 退市收益、PIT 成分、训练期统计量、前/后复权定义、成交价用不复权价、Qlib 首日归一、上交所 2026 交易规则、证监会 ST 5% 规则、新华网 2026-07-06 ST 10% 新规、PEP 544、ABC vs Protocol、Pact 契约测试、N/N-1 兼容）+ **20 条本仓事实**（P1-P20，E1/E3/E4 绑 `@05af52f`）
- **关键发现**: ①**幸存者偏差不具备**——无退市/上市日期字段，股票池为 `close.pkl` 静态列集合；②**前视两处疑似**——涨跌停掩码用执行日收盘收益、`next_day_tradable` 用 `suspend.shift(-1)` 并入 `buyable`；③**复权疑似颠倒**——`forward = price*adj_factor`（按定义是后复权）、`backward = price*adj/adj[-1]`（按定义是前复权），且**成交价用复权价**；④**ST 阈值 4.8% 已过时**——沪深主板 ST 自 2026-07-06 起为 10%，且 ST 状态阈值用 `shift(1)` 与当日掩码不一致；⑤**接口未锁定**——14 Protocol + 7 ABC 双轨、`UniverseConfig`/`UniverseFilterConfig` 双定义（P-007 层 B 盲区残差来源之一）、DataManager/DataLoaderV3 双实现、config/config_v2 双版本、无契约测试
- **产出**: 五问逐项诊断（能力/证据/缺口/风险等级）+ 5 组方案 7 维矩阵（S/L/A/U/I）+ L0-L4 路线（**先 E2 证实、再改代码**）+ **U-1~U-5 四元块**
- **Step 1 补充调研（已完成 2026-11-10，§11）**: 用户裁决 U-1~U-5 后逐项落地
  - **U-1 口径纠正（用户指出）**: 初稿把「无数据声明 + 预留字段」当默认路径，**错误**；已改为 **S-A 退市数据契约 + 动态池为默认实现**（`list_date.pkl` / `delist.pkl`；`stock_codes(t) = {s | list_date <= t < delist_date}`），**S-C 降级仅在数据缺失时触发**（显式 warning + `survivorship:"uncorrected"` + 敏感性分析 + 禁止静默）
  - **U-2**: 六层归因链 L1 掩码 → L2 可交易集合 → L3 目标持仓 → L4 订单 → L5 成交 → L6 净值；产出 `change_report.json`，残差 < 1e-8
  - **U-3**: Tushare 官方公式证实本仓 **`forward = price*adj` 实为后复权、`backward = price*adj/latest` 实为前复权（命名颠倒）**；新增 **P21：`returns` 用复权价计算却被用于涨跌停判定**（价格口径错配）；方案 A-A′ = 重命名 / 成交用 raw / 三口径分离 / `legacy_adjustment` 兼容开关
  - **U-4**: 规则矩阵——主板 10%；主板 ST 5%（≤2026-07-05）→ 10%（≥2026-07-06）；创业板/科创板 20%（含 ST）；北交所 30%；IPO 前 5 日无限制；退市整理期首日无限制、此后 10%；板块前缀推断（300/301、688/689、8xx/4xx）
  - **U-5a 契约稳定性 E2 排查**: DataManager 8/8 ✅、UniverseFilter 5/5 ✅、PositionTracker 8/8 ✅；**不通过 3 项**——FactorPipeline 缺 `process_single`、FactorCombiner 缺 `combine_single`、ExecutionSimulator 签名不兼容（V10）；配置双定义 21 字段全同名、**2 处默认值漂移**（`exclude_na_factors`、`exclude_stock_prefixes`）
  - **U-5b 供应商锁定**: `DataProvider` Protocol（`load_price`/`load_aux`/`load_universe`）+ `PklDataProvider` + manifest/schema_version
  - **补充发现 P21-P25**: P21 returns 口径错配；P22 夹具零覆盖（`adj≡1`/`suspend≡0`/`industry≡1`/全 `000`）；P23 无板块字段；P24 ST 无日期段；P25 无退市整理期
  - **新增未决项 U-6~U-9**: 退市数据落地形式 / 复权切换兼容期 / ST 规则表维护方式 / `DataProvider` 与 P-004 边界
  - **修订路线 L0-L5**: L0 证实（真实分红样本 + 扰动探针）→ L1 测试网（夹具扩展 + 恒等式 + 规则表 + 契约测试）→ L2 复权与掩码 → L3 ST 规则表 → L4 退市能力（默认路径）→ L5 接口治理
- **Step 1 补充调研（U-6~U-9，已完成 2026-11-10，§12）**: 外部锚点扩至 **A24-A41**（Tushare/AKShare 退市接口、Qlib 股票池日期区间、Zipline `auto_close_date`、DVC 数据版本、pickle 安全警告、PEP 387/NEP 23/PDEP-17/SemVer、OMG DMN 1.5、SCD Type 2、Cockburn 六边形、LEAN Time Frontier）
  - **U-6 → D-A 本地快照 + 生成脚本 + `manifest.json`（sha256/schema_version）**：Tushare 官方明确「建议保存到本地存储后使用」；运行时拉取回测不可复现，已排除
  - **U-7 → C-A 双轨 ≥2 个 minor + 冻结基线逐值对拍**：PEP 387 / NEP 23 / PDEP-17 三份官方政策的弃用期下限一致；「保留 3 个月」类无事件锚定表述不可验证
  - **U-8 → R-A 内置不可变规则表 + `(board, is_st, t)` 唯一命中 fail-fast**：禁止回落 10% 默认值（即 P11/P23 失效模式）；DMN 对当前 <10 条规则属过度设计
  - **U-9 → B-A 只做 `DataProvider` 端口 + `PklDataProvider` + 契约测试**：消费方迁移与旧实现删除归 P-004；边界表已固化，避免与六层归因冲突
  - **实施顺序**: U-8 → U-9 → U-7 → U-6（U-8/U-9 无前置依赖）
- **ADR 登记（2026-11-10）**: [DECISIONS.md](DECISIONS.md) 新增 **ADR-017 复权口径校正与三口径分离**（状态 📋 已规划）——命名校正（`forward→hfq` / `backward→qfq`，旧名 ≥2 minor 弃用期）+ 口径分离（trade/valuation=`raw`、signal/return/limit=`hfq`）+ `legacy_adjustment` 兼容开关 + 六层归因；**明确不做**：收益/涨跌停口径改为 `raw`（除权日会产生假涨跌停）。同步修正 RESEARCH P21 的口径描述（原「复权收益漏判涨跌停」方向有误，实为**口径耦合**：复权收益判涨跌停本身正确）
- **Step 2 Review（已完成 2026-11-10，独立 pass）**: E1（HEAD `2c34283`，`05af52f..2c34283` core/filter/tests 零 diff）+ E2 三探针重放全命中（A 复权夹具 / B 配置双定义 / C 协议符合性）+ E3 抽检 7 处 + 计数矩阵（A=41 / P=25 / 文献 41 连续）；**3 项发现全部回写**——F-R1（P2）锚点 A17-A23 悬空 → 补 §11.0.1；F-R2（P3）文献缺 14 号 + 创业板 2020-08-24 无出处 → 补录；F-R3（P3）§11.4 创业板行缺日期段 → 补 10%/5% → 20%（2020-08-24）。**P1=0，通过**
- **P0 决策门（已完成 2026-11-10）**: 5/5 闭合——P-012 Step 2 Review 通过（§10）；P-011 Step 2 Review 通过（P-011 §10）；P-012 U-6~U-9 按 §12.5 推荐确认（D-A/C-A/R-A/B-A）；P-011 U-1~U-4 按 §11 推荐确认（V-A / S-A+S-C / D-A+D-B / X-A）；合并判定=**独立双 DESIGN、P-012 先行**
- **Step 3 设计（已完成 2026-11-10）**: [DESIGN_p012_bias_interface.md](DESIGN_p012_bias_interface.md) 完稿——**D1-D11**（D11 为 Step 4 补录）：D1 拆 **B1-B6 六组、7 个提交**（B1 观测网 / B2 ST 规则表 / B3a 复权命名零数值 / B3b 口径分离 / B4 掩码时点 / B5 退市 / B6 接口治理含 D11）；D2 `get_adj_price` 三口径 + `PriceModeConfig` + `legacy_adjustment`；D3 `filter/limit_rules.py` 不可变规则表 + `(board,is_st,t)` 恰好 1 条 fail-fast + 板块前缀推断；D4 涨跌停改**价格法**（开盘价 vs 除权参考价×限幅）+ `next_day_tradable` 默认 `ignored`（不采纳 shift(1)，理由见 D4）；D5 `UniverseSnapshot` + 上市/退市掩码 + 显式降级；D6 六层 layer dump + `scripts/change_report.py`（残差 <1e-8 + `attribution_complete` 门）；D7 协议**收窄** + `execute_order` 以实现为准修订协议 + 契约符合性测试 + `__api_version__` + `DataProvider` 端口（不接线）；D8 夹具 `--profile {baseline,biased}`；D9 范围边界（不做 P-011 golden/统计/对拍、不做 P-004 迁移、不改 V3）；D10 配置/报告字段兼容；D11 `UniverseFilterConfig.from_universe_config()` 转换 + 21 字段级单测
  - **不变式 9 条**（§8）：成交估值不含 adj；掩码 t 行仅用 ≤t 开盘信息；规则表唯一命中；缺失不静默；`legacy_adjustment` rtol=0 复现；行为变更单批归因；协议唯一；dump 默认关且零差异；`DataProvider` 零接线
  - **未决项 U-D1~U-D4**（退市结算价格优先级 / 整理期首日数据表达 / 北交所 ST 标识 / 规则表维护方式）；**决策矩阵不启用**（全部 Type-2 可逆）
  - **ADR-017 补记**：D4 改为价格法后，「禁止 raw」仅针对不复权**收益**，不针对 raw 价格本身
- **Step 4 设计 Review（已完成 2026-11-10，独立 pass）**: E1/E3 重验 6 项全命中（`process_single/combine_single` 零消费方 / 协议 vs 实现签名 / `engine_v2.py:195` 错配 / 夹具脚本存在 / 证据 commit 零 diff / `fetch_universe` 缺失证实）+ D1-D11 可追溯性 11/11 + 不变式自洽检查；**7 项发现全部回写**——**F-D1（P1）RESEARCH §11.5 P0 配置双定义未纳入设计 → 补 D11 `from_universe_config()` 转换 + 字段级单测**；F-D2（P2）不变式 9 与行为批次矛盾 → 改「零 import data_provider」口径；F-D3（P2）模块表缺 `scripts/fetch_universe.py` + `data/` gitignore 事实 → 补 B5 交付物与约束 8；F-D4~F-D7（P3）不变式 2 的 adj(t) 论证 / D4 不采纳 shift(1) 理由 / P15 行号 191→195 / execute_order 对齐方向。**通过，可进 Step 5**
- **Step 5 实施规划（已完成 2026-11-10）**: [IMPL_p012_bias_interface.md](IMPL_p012_bias_interface.md) 完稿——**T-0~T-13** 任务分解 + 批次映射（B1=T-0/1/2 零行为 / B2=T-3/4 行为 / B3a=T-5 零数值 / B3b=T-6 行为 / B4=T-7 行为 / B5=T-8/9/10 行为 / B6=T-11/12 零数值 / docs=T-13）；**10 项 RED 基线读数**（R1-R10，含 baseline 夹具 sha256）；**逐批 RED 测试 10 项**（先失败后实现）；**新增测试 34 项**（2+3+7+4+2+3+6+4+3），预测全量 **550 passed**、CI **543 passed, 1 skipped**（Step 6 由 544 修正：CI = 本地 − 7 numba；声明为预测，Step 9 实测回填）；**V1-V20 验证清单** + **低效/危险操作排除 8 条** + **逐批回退点** + 门禁 session `factorv3-p012-bias-20261110`
- **Step 6 实施 Review（已完成 2026-11-10，独立 pass）**: E1 重跑 10 项读数（516 passed / black 138 / mypy 0 / 盲区 8 errors 2 files / 7 pkl / 仅 docs 变更）+ E3 读码 + D1-D11↔T 双向覆盖（11/11，无孤儿任务）+ 算术复核；**10 项发现全部回写**——**F-I1（P1）T-5 丢失 `"none"` 口径**（基线 9 处用法，已补 `none→raw`）；**F-I3（P1）parquet 引入未声明依赖 pyarrow**（CI 不保证安装，已改 CSV+JSON 并同步 DESIGN）；F-I2（P2）取价点实为 8 次（440 漏计）；F-I5（P2）D11 的 `exclude_stock_prefixes` list→bool 错配；F-I10（P2）`universe_dir` 未定义（默认改 `cfg.data_dir/"universe"`）；F-I4/F-I6/F-I7/F-I8/F-I9（P3）27 项拆分、CI 544→543、文件数口径、早退门/北交所 ST 闭合行/L4 reason、退市结算价公式与重复盯市。**通过，可进 Step 7**
- **Step 7 验收清单（已完成 2026-11-10）**: [CHECKLIST_p012_bias_interface.md](CHECKLIST_p012_bias_interface.md) 完稿——**74 项 DoD**（A 观测网与夹具 7 / B 规则表与 ST 7 / C 复权三口径 8 / D 涨跌停与掩码 5 / E 退市与动态池 6 / F 接口治理 6 / G 测试与验证 8 / INV 不变式 9 / RL 排除红线 12 / DOC 台账 6）+ 错误处理映射 9 场景（不重复计数）；实测列一律 `[待 Step 9/8/10]`，禁预填（RULE-1）；§8 预登记 5 项 Step 8 核对；**起草期发现 2 项并回写 IMPL**——**F-S7-1（P2）**：T-6 默认 `returns=hfq` 会使 `test_adjustment.py` 3 项旧耦合断言失败（E3 证实 mock 夹具 adj 在第 4 个交易日（0-based index=3）由 1→0.5）→ 构造补 `legacy_adjustment=True` 保留旧语义覆盖；**F-S7-2（P3）**：DESIGN §4.2 `special_no_limit_mask`（IPO 前 5 日）未落入任何 T 任务 → 补 T-3 要点 6 + T-7 掩码叠加（断言并入既有测试，34 项计数不变）
- **Step 8 一致性 Review（已完成 2026-11-10，独立 pass）**: 机械校验（`%TEMP%\p012_step8_check*.py`，`[未入仓-不可重放]`）——四文档链接 **11 条 0 broken**、CHECKLIST **74 项**（A7/B7/C8/D5/E6/F6/G8/INV9/RL12/DOC6）且 **0 预填**、RESEARCH **A1-A41 缺号 0**（16 标题 + 25 表格行）、DESIGN D1-D11=11 / I1-I9=9、IMPL T14/V20/R10 / F-I1~F-I10=10；5 项预登记核对点全通过（B7 归属 / F-S7-1 三项与 34 计数 / 三旧名 / 550-543 唯一 / ADR 映射）；断言延续链 10 条贯通、术语 7 组一致；**4 项 P3 全部回写**——**F-S8-1** DESIGN §2.1「引擎 7 处取价」→「8 次（7 位置）」；**F-S8-2** RESEARCH §12.1.4 补 CSV+JSON 落盘注记（parquet 为早期表述）；**F-S8-3** RESEARCH §11.3 补 `none→raw` 回写注记；**F-S8-4** 「t=4」改「第 4 个交易日（0-based index=3）」。**P1/P2=0，通过，可进 Step 9**
- **Step 9 实施（已完成 2026-11-10）**: 七批次提交 `a5ae5cc`(B1) → `4e2ab0b`(B2) → `ad40490`(B3a) → `79c4dea`(B3b) → `3717246`(B4) → `94018f2`(B5) → `6e5eeba`(B6)，T-13 取证修正 `5f95b48` / `0ccc7f6` / `9be78e9` / `766c007` / `9d16a2a` / `86f7650`
  - **GREEN 读数**: `550 passed`（516 + 34）/ `black 153 unchanged` / `mypy 0（32 files）` / 盲区 `4 errors in 2 files` / 测试文件 **60** / 门禁 4/4 pass + `replay 16 rows OK`（session `factorv3-p012-bias-20261110`）
  - **逐批行为归因**（均 `residual < 1e-8`、`attribution_complete=true`）: B2 `1,155,172.33→1,155,172.33`（全零，夹具无阈值事件）/ B3b `→832,682.77`（L4=175/L5=217/L6=59）/ B4 `→831,073.02`（L1=1 @`2024-02-27:000001` 涨停开盘）/ B5 `→787,609.76`（L1=25/L2=25 退市与动态池）；JSON 见 `docs/dev-log/p012/`
  - **T-13 机械验证**: V1-V20 全部执行——V6 恒等式 / V7 legacy `rtol=0`（NAV 1,155,172.3318119394，136 笔 trades 全等）/ V8 28 边界日唯一命中 / V9 无前视 / V10 退市掩码 / V11 降级字段 / V13 dump 零影响 / V14 契约 4/4 / V15 零接线 / V16 baseline sha256 全同 / V17 远端 run `42694945888`（3.10/3.11/3.12 各 `543 passed, 1 skipped`）/ V18 报告四字段（+`unknown_board_codes`）/ V19 取价仅 `_exec_price` / V20 逆序回退 9/9
  - **实施发现 F-S9-1~F-S9-9**（CHECKLIST §10.0-4 / IMPL §9）: 归因链修正 4 项（L6 终值刷新 / L1 含 listing / 删除 L4→L3 硬链 / 首日现金流重复）/ 夹具修正 2 项（除权日伪跳空 + 层 CSV 代码读串；manifest 补 `fetched_at`）/ DESIGN §7 未知前缀告警与报告字段补齐 / 盲区标注
  - **验收**: CHECKLIST **74/74 通过**（G7 由远端 CI run `42694945888` 回填）
- **Step 10 ADD 审计 + 推送/CI（已完成 2026-11-10）**: 推送 `2c34283..a17ebce` 共 15 提交；远端 CI run `42694945888` / `42695386497` 三 job（3.10/3.11/3.12）各 `543 passed, 1 skipped`；**ADD 审计**（CHECKLIST §9，独立 pass）——Phase 0 模糊措辞 0 命中；Phase 1 D1-D11 逐项 E3 @`a17ebce`；Phase 2 numstat 对账（24 文件 +2731/−146，与 §2.3 清单 + F-S7-1 吻合）；Phase 3 盲区扫描 **发现 2 项均文档粒度**（F-A1 `limit_check_price` 补列名于 DESIGN D10；F-A2 RL-12 docs 提交计数），**0 项无依据代码行为**；Phase 4 Iron Law 通过（V1-V20 双门 + D1-D11 映射 + numstat 三层补足）；P1/P2=0；**RULE-5 异构复审留待独立会话**（同基座限定，§9.4）
- **P-012 状态**: **done**（2026-11-10，Step 1-10 全通过）

### 3.14 未闭环事项依赖链与优先级（2026-11-10，分析落档）

> 本节为跨批次规划视图，只登记依赖关系与优先级判定，不重复 §1.4 / §2 / §3.1-§3.13 的逐项细节。

**① 未闭环事项归组（15 项，映射既有编号）**

| 组 | 事项 | 阻塞性 |
|----|------|--------|
| 决策门 ×5 | P-011 Step 2 Review；P-011 U-1~U-4 裁决；P-012 Step 2 Review；P-012 U-6~U-9 确认（§12.5 已给推荐）；P-011/P-012 是否合并 DESIGN | 全部实施项的前置 |
| 技术债挂起 ×4 | U-006（mypy 盲区残差 8，按 Q4=B 挂起）；F-A1（注入式工作流未注入信号 → 静默空回测，CHECKLIST §11 P3）；P-004；P-005 | 独立，可插空 |
| P-012 实施包 ×6 | L0 证实 → L1 测试网 → L3 ST 规则表 → L2 复权与掩码 → L4 退市能力 → L5 接口治理 | 待决策门 |
| P-011 实施包 ×3 | L1 golden/内部差分 → L2 统计规范 → L3 断点 trace + run manifest | 待决策门 |

**② 依赖链**

```text
[决策门]
P-011 Review → P-011 U 裁决 → P-011 DESIGN ─┐
P-012 Review → P-012 U 确认 → P-012 DESIGN ─┴→ 合并判定 → 实施

[能力层（不改生产行为）]
L0 证实 ──→ L1 测试网 ──┬─→ L3 ST 规则表
P-011 trace/manifest ───┘
                        ├─→ L2 复权（ADR-017，两子批次：命名 → 口径分离）
                        ├─→ L2 掩码时点（独立批次）
                        └─→ L4 退市 ──→ L5 接口治理 ──→ P-004 迁移
                                                └─→ U-006 重评

[收尾]
L2 两项 + L4 全部落地 → P-011 golden 全局基线 → P-011 统计规范
```

**③ 五条硬约束**（违反即返工）

1. 先改口径、后固 golden——L2/L4 改变回测结果，全局基线必须排其后；
2. 每次行为变更单独批次 + `change_report.json` 六层归因（复权命名、口径分离、掩码为三个独立批次）；
3. Protocol 先定型（P-012 L5）、P-004 后启动——否则出现第二套 Provider 定义；
4. U-006 在 L5 之后重评——接口改造会移动 `engine_v2`/`data_v3` 的 mypy 残差；
5. P-011 外部框架对拍（U-4）在复权与接口治理之后——当前 V2 次日开盘 vs V3 当日 close 不可比。

**④ 优先级与执行顺序**

| 优先级 | 事项 | 理由 |
|--------|------|------|
| **P0** | 决策门 ×5 | 不决策则实施项全部无法启动 |
| **P1** | L0 探针 + L1 夹具扩展 + P-011 trace/manifest | 观测与回归能力；`data/test_ashare` 无 `st.pkl`/退市文件，ST 与退市路径当前无法写出有效测试，夹具扩展是硬前置 |
| **P1** | L3 ST 规则表 | 独立正确性缺陷（P11/P23），无前置依赖、不新增数据需求 |
| **P2** | L2 复权（ADR-017）+ L2 掩码 | 影响面最大（股数/现金/成本/涨跌停同时失真），必须等测试网；各为独立批次 |
| **P2** | L4 退市 | 依赖 U-6 数据脚本；否则只能走降级 |
| **P3** | L5 接口治理 | 纯增量，但会移动 U-006 残差 |
| **P3** | P-011 golden + 统计规范 | 必须在口径稳定后，否则基线/统计结论作废 |
| **P4** | F-A1、P-005 | 独立小项，可插空 |
| **P4** | P-004 | 必须等 L5 端口定型 |

执行顺序：**P0 决策 → P1 观测（L0/L1/trace）→ P2 ST（L3）→ P3 复权命名（零数值变化）→ P4 复权口径分离（破坏性）→ P5 掩码 → P6 退市（L4）→ P7 接口（L5）→ P8 基线与清尾（golden / 统计 / U-006 / P-004 / F-A1 / P-005）**。

**⑤ 待用户决策 ×3**（**2026-11-10 已全部裁决**：① 合并判定=独立双 DESIGN、P-012 先行；② P-012 U-6~U-9 按 §12.5；③ P1 观测阶段随 P-012 B1 启动）。

> 关联：复权实施决策已登记 **ADR-017**（✅ 已实施，见 [DECISIONS.md](DECISIONS.md)）。
>
> **状态更新（2026-11-10）**: P0 决策门 **5/5 已闭合**；**P-012 done（Step 1-10 全通过）**——Step 9 七批次实施 + T-13 验证 74/74，远端 CI run `42694945888` 三 job `543 passed, 1 skipped`，Step 10 ADD 审计全过（CHECKLIST §9，P1/P2=0）；**P-011 Step 3-8 全部完稿**（DESIGN / Step 4 Review / IMPL / Step 6 Review / CHECKLIST 76 项 / Step 8 一致性 Review；F-D1~F-D6 + F-R1~F-R4 + F-I1~F-I5 + F-S8-1~3 全部回写）；**P-011 Step 9 实施已完成**（六批 + 补丁 `cd6d619`..`d270511`；**609 passed** / black 167 / mypy 0 / 盲区 4 errors 2 files；B3 Δ 表 + `change_report residual 0.0` 双证；F-S9-1 P1 快照共享缺陷已修；远端 CI run `42768525717` 三 job 全绿）；**P-011 Step 10 ADD 审计已通过**（CHECKLIST §9：P1=0 / P2=1 F-A1 已修复 `a754a2d` / P3=2；门禁 `replay: 10 rows OK`）——**P-011 done（Step 1-10 全通过 + RULE-5 异构复审 pass，2026-11-10，CHECKLIST §9.6：0 P1/P2 + 2 项 P3 文档修正）**；终态远端 CI run `42771058634` 三 job success。

**⑥ 终态盘点（2026-11-10，P-011/P-012 收口后）**: 原 ①-④ 规划的执行情况——

| 原计划组 | 状态 |
|----------|------|
| 决策门 ×5（P0） | ✅ 全部闭合（5/5 裁决） |
| P-012 实施包 ×6（L0 证实 / L1 测试网 / L3 ST 规则表 / L2 复权+掩码 / L4 退市 / L5 接口治理） | ✅ 全部完成（B1-B6 七批次，74/74） |
| P-011 实施包 ×3 | L2 统计规范 ✅（偏差声明 D 组 + 指标口径统一）、L3 trace/manifest ✅（F 组 + E 组）；**L1 golden 挂起 → 升格为 [§1.4 U-D1(P-011)](#14-未完成事项)（P2 条件触发）** |
| 技术债挂起 ×4 | U-006 重评前置（L5）已满足 → 升格 §1.4（P3）；F-A1(P-012) → 升格 §1.4（P3）；**P-004 前置（L5 端口定型）已满足 → §1.4 上调 P2**；P-005 → §1.4 维持 P3 |
| 条件触发项 | U-D2 / U-D3 / U-2(P-011 DSR/PBO) → 升格 §1.4（P3） |

> 残余可启动项汇总：**P1 = 无**（P-014 已于 2026-11-10 关闭）；**P2 = P-004（数据层统一）**；P3 = U-006-R / F-A1(P-012) / P-005 / U-D2 / U-D3 / U-2 / U-P014-1 / U-P014-3。原执行顺序 P0→P7 全部完成；**U-D1（golden 基线）已由 P-013 落地**；**P-014（停牌账目）已由本批关闭**。

### 3.15 P-013（Golden 基线固化 · L4 判据）执行记录（2026-11-10，done）

- **立项**: P-011 U-D1 升格（L4 golden 从挂起转实施）；前置条件核查 5 项全部满足（复权三口径 / 掩码时点 / 退市动态池 / 指标单一口径 / RULE-5 复审 pass），此时录制不会把已知缺陷焊死
- **Step 1 调研**: [RESEARCH_golden_baseline.md](RESEARCH_golden_baseline.md)——复用 P-011 锚点 A20（Golden Master 只锁行为、不证正确性）/ A21（分层回归）/ A25（可复现契约）/ A26（记录 commit+配置+环境）；本仓事实 P1-P10（关键：`data/` 被 gitignore → golden 必须用合成夹具；`_synth_fixture` 的 open/high/low 复用 close）
- **Step 2 Review（同基座自查）**: 4 项待核 3 命中 + **F-R-G1（P2）**：原写「仅 3.10 无 numba」，实为 **CI 三版本 dev 依赖均未声明 numba** → CI 全程 `py_func`、本地 `@njit`，容差设计据此升级
- **Step 3 DESIGN**: [DESIGN_golden_baseline.md](DESIGN_golden_baseline.md)——D1-D11（I1-I6 / JSON schema v1.0 / 分字段容差 / 6 case / 夹具扩展 / 录制脚本 / 测试 / CI / 批次 / 范围 / 风险）
- **Step 4 Review**: 5 项设计假设全部证实（涨跌停可触发 `EPS_PRICE=0.005` / 退市走 `data_dir/universe` 懒加载 / V2 入口 / 夹具向后兼容 / `limit_check_price="open"`）；**F-D-G1（P3）** 限价公式未写明
- **Step 5 IMPL**: [IMPL_golden_baseline.md](IMPL_golden_baseline.md)——T-0~T-7 / R1-R9 / V1-V12
- **Step 6 Review**: **F-I-G1（P2）** case 构造器无单一来源（录制与断言各建夹具会漂移）→ 新增 `tests/_golden_cases.py`；F-I-G2（P3）测试文件计数
- **Step 7 CHECKLIST**: [CHECKLIST_golden_baseline.md](CHECKLIST_golden_baseline.md)——**36 项**（A6/B5/C6/D4/E7/F3/G5），实测列零预填
- **Step 8 一致性 Review**: 四文档 7 链接 0 broken、G1-G6 = 6 处、623/14 引用自洽；P1=P2=0 通过
- **Step 9 实施**: `tests/_synth_fixture.py` 扩展 + `tests/_golden_cases.py` + `scripts/record_golden.py` + `tests/golden/G1..G6.json` + 2 个测试文件；**626 passed** / black 171 / mypy 0（36） / 盲区 4 errors 2 files 不劣化 / `core/`·`filter/` **零改动**
  - **V3 可重现**：连续两次录制 6 份 JSON SHA256 完全一致
  - **V6 涨停**：涨停日 `2024-01-16` 对 `000001` 买入 0 笔、`limit_up_mask=False`
  - **V7 退市**：退市日 `2024-01-22` 起无 BUY，仅 1 笔清仓 SELL，持仓归零
  - **V10 防护**：脏工作区 / `CI=true` 均拒绝录制（exit=1）
  - **实施期发现 7 项**：**F-S9-G1（P1，停牌路径账目缺陷 → 另立 P-014）**、F-S9-G2（P2，涨停构造污染价格序列）、F-S9-G5（P2，`recorded_at` 破坏可重现）、F-S9-G3/G4/G6/G7（P3）
- **Step 10 ADD 审计**: Phase 0-4 全过（措辞 0 命中 / D1-D11 逐项落地 / numstat 对账 / 盲区无无依据行为 / Iron Law 以 F-S9-G1 为反例）——**P1=1（不在本批修复）/ P2=2（已修）/ P3=4（已回写）**；CHECKLIST **36/36**；RULE-5 异构复审留待独立会话
- **CI 回收**: run `42786173151`（commit `77b110b`）三 job `success`，3.10/3.11/3.12 各 `619 passed, 1 skipped`（= 本地 626 − 7 项 numba `importorskip`）→ 6 条 golden 在无 numba 的 `py_func` 路径全部通过，分字段容差有效；**既有观察**：CI `Type check (mypy)` 为 `|| true` 不阻断且报 `Source file found twice`（CI 目录 + 已安装包命名冲突，非本批引入；本地 `Success: 36 source files`）

### 3.16 P-014（V2 停牌路径账目缺陷修复 · P1）执行记录（2026-11-10，done）

- **立项**: P-013 F-S9-G1 升格；复现脚本 E2 证实：次日路径（`enable_pending_orders=False`）停牌期重复生成清仓单 → 恢复日 `SELL 113600 + SELL 338600 ×2` → 持仓 **-113600** + **5 项 I2 违规**；队列路径（生产默认）无此问题
- **症状订正（E1）**: 原登记「停牌日仍发生买入」**未复现**（掩码两路径均生效），已在 [RESEARCH §4.3](RESEARCH_p014_suspension_accounting.md) 保留原值并标注处置
- **Step 1-2 调研 + Review**: [RESEARCH_p014](RESEARCH_p014_suspension_accounting.md)——P1-P12 事实 + 方案矩阵 U-A~U-E（拒绝 U-B 在途感知 / U-E 持仓层截断）；F-R-P014-1（P2 数值口径）/ F-R-P014-2（P3 漏列 U-E）
- **Step 3-4 设计 + Review**: [DESIGN_p014](DESIGN_p014_suspension_accounting.md)——D1-D10（三层防线：语义对齐 / 生命周期 / 执行兜底）+ I1-I5；F-D-P014-1（P2 单因归因修正）
- **Step 5-6 实施规划 + Review**: [IMPL_p014](IMPL_p014_suspension_accounting.md)——T-1~T-7 / V1-V13；F-I-P014-1（P2 用例数预测）/ F-I-P014-2（P3 夹紧顺序）
- **Step 7-8 验收清单 + 一致性**: [CHECKLIST_p014](CHECKLIST_p014_suspension_accounting.md)——31 项；链接 0 broken、I1-I5 与 T-1~T-7 全映射
- **Step 9 实施**: `core/engine_v2.py`（`_clamp_sell_quantity` / `_cancel_next_day_orders` / `_expire_next_day_orders` + 三处接入）、`core/pending.py`（`cancel_order`）、`core/interfaces.py`（协议声明）；测试 `tests/test_p014_suspension_accounting.py`（8 项）；golden **G7** 新增、**G3 重录**
  - **F5 红→绿**: 红 `7 failed, 1 passed`（@`29cd6fa`，含 `I2 违规 5 项` / `assert 'EXECUTED' == 'CANCELLED'` / 两路径净值 13.19M vs 9.93M）→ 绿 `8 passed`
  - **门禁**: `635 passed` / black **172** unchanged / mypy 0（36）/ 盲区 4 errors 2 files 不劣化 / `tests/*.py` **74**
  - **基线影响**: G1/G2/G4/G5/G6 数值 `IDENTICAL`；G3 `56→55` 笔、NAV `rel 1.11e-6`（涨停日被阻断买单不再跨日重试，与队列路径语义对齐）
  - **实施期发现 5 项**: F-S9-P014-1（P2 mock 签名与协议不一致）/ F-S9-P014-2（P2 协议缺 `cancel_order`）/ F-S9-P014-3~5（P3：`--out-dir` 仓外崩溃未修、G3 描述残留停牌、用例数预测）
- **Step 10 ADD 审计**: 见 CHECKLIST §9（Phase 0-4 + 取证矩阵 E1-E5；**31/31**；P1=0 / P2=2 已修 / P3=3）；**RULE-5 异构复审 pass**（CHECKLIST §9.4：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，E1 七项 / E2 三项 / E3 八项独立重放全命中，P1=P2=0，P3×3 F-R5-P014-1~3 登记待后续批次）
- **CI 回收**: run `42791704254`（@`6ad7678`）三 job success，3.10/3.11/3.12 各 `628 passed, 1 skipped`（= 本地 635 − 7 项 numba `importorskip`）→ G7 与 8 项性质测试在 `py_func` 路径通过

### 3.17 P-015（外部框架对拍校准 · 单框架打通）执行序与进度（2026-11-10 起）

- **立项**: U-4 触发（用户 2026-11-10 说明外部框架作准确性基准的目的与理由）；用户裁决 ① 正式立项 spec 流程 ② 先一个框架打通再扩展
- **Step 1 调研 + Step 2 Review**: [RESEARCH_p015_external_benchmark.md](RESEARCH_p015_external_benchmark.md) 完稿——本仓事实 P1-P8（E1/E3 @`607f1c3`）；外部证据 A1-A6（vectorbt 1.2.0 / backtrader 1.9.78.123 / pyqlib 0.9.7 PyPI T1 元数据 + F1-F3 降级链留痕：vectorbt.dev JS 渲染 → raw 源码截断 → docs rst 缺路径 → WebSearch T2 片段，权威默认值核验移交 U-P015-3）；框架选择矩阵（**推荐 V-A：VectorBT↔V3 首例**——残差项最少 + 语义同构）与产物形态（**推荐 O-A：隔离 venv + CSV 文件交换**——vectorbt 1.2.0 依赖 pandas>=3.0.3/numba>=0.66 与主环境冲突实锤 A1+A2 双源）；未决项 U-P015-1~3 四元块；引用验证表 F4（4 T1 命中 + 2 部分验证/T2 已标注）；Step 2 门禁四项通过（F2 断言双源满足；F5 默认费用为单源 T2 已标 [单源-待二核]）
- **当前状态**: done（Step 1-10 全通过，2026-11-10）

### 3.17.1 P-015 Step 3-10 执行序（2026-11-10）

- **Step 3-4 设计 + Review**: [DESIGN_p015](DESIGN_p015_external_benchmark.md)——D1-D6（含被拒方案）/ B1-B5 分层恒等式 / I1-I5 / 产物形态 O-A（隔离 venv + CSV 交换）；Step 4 门禁五项通过
- **Step 5-6 实施规划 + Review**: [IMPL_p015](IMPL_p015_external_benchmark.md)——T-1~T-4 / V1-V10 / 风险预案 / F5 形态预注册；Step 6 六项通过
- **Step 7-8 验收清单 + 一致性**: [CHECKLIST_p015](CHECKLIST_p015_external_benchmark.md)——19 项零预填；机械校验 6 链接 0 broken / ID 闭环；P3×2（ID 撞名改连字符形态、B3 措辞）当场回写
- **Step 9 实施**（提交 `5da0c29` 后）:
  - **T-1 venv**: PyPI 官方源两次 ReadTimeout → 清华镜像降级；钉版 vectorbt==1.2.0 / pandas==3.1.1 / numba==0.68.1 / numpy==2.5.4；`audit_signatures.py` 权威读数 → **U-P015-3 关闭**（A5 T2→E1）
  - **T-2/T-3**: `_spec.py` 规格层 + export/run/verify 三脚本；**F5 红→绿**（红 exit 1 缺 vbt 侧 → 绿 exit 0 七项 0 失败）
  - **实施期发现 5 项**（F-S9-P015-1~5，全回写）：① from_signals 不支持 TargetPercent → B2 改 from_orders(targetpercent)；② **V3 无现金约束 vs vbt 部分成交**（B4 初版负持仓实锤，`allow_negative` 不存在）→ B4 重构常量价翻转 + 语义差登记 M4；③ API 漂移（cash 方法 / 无 asset_qty）；④ I2c 闭式一般化（路径分叉后现金项不抵消）；⑤ B3/B5 fees>0 全等结构性不可达 → 断言重定义 + 阴性对照移 V3 侧
  - **终态**: 29 项断言 0 失败（I1 全零 / I2c 2.0e-10 / I3 一致性+缺口 38658.94 / I4 5.8e-11 / I5 −10000.000000 精确）——**P-017 口径更正**：原计数含 B5 恒真豁免行 1 项，P-016 D1 后口径 = **28 项断言 + 1 项豁免登记**（见 [CHECKLIST_p016 §9.4](CHECKLIST_p016_p015_review_fixes.md)）
- **Step 10 ADD 审计**: CHECKLIST §9——Phase 0-4 全过 / 取证矩阵 E1-E5 / **19/19 ✅** / P1=P2=P3=0 / E4 零发现（降级重扫确认）；门禁 **635 passed / black 0 / 主环境 pip list 零污染**；[BACKTEST_CALIBER_MAPPING §2.2](BACKTEST_CALIBER_MAPPING.md) 获首个实测列（同提交）；报告 [APPENDIX_p015](APPENDIX_p015_external_calibration.md)（M1-M5：**零不可解释残差，准确性校准通过**）；**RULE-5 异构复审 pass**（CHECKLIST §9.4：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，E1 九项 / E2 三探针（含 B5 单跑负路径 + 独立重写规格核算 I2c=2.02e-10）/ E3 六组锚点独立重放全命中，P1=P2=0，P3×3 F-R5-P015-1~3 登记待后续批次）；CI run `42809038823`（@`07ddeb3`）+ `42809138807`（@`eab4594`）双 success

---

### 3.18 P-016（P-015 复审 P3 修正）执行记录（2026-11-10，done）

- **立项**: P-015 RULE-5 复审 §9.4 的 F-R5-P015-1~3；档位 **T1**（Layer-1 路径 + 无本地 T2 先例 → fail-closed）
- **Step 1-2**: [RESEARCH_p016](RESEARCH_p016_p015_review_fixes.md)——P1-P9 事实（E3 @`90eb879`）+ **本轮 E1 红读数 A/B/C**（豁免被计为断言 / rate>0 无防线 / `--report` 覆盖人工章节）；方案矩阵 N-A/W-A/X-A/R-A；未决项 U-P016-1；F1-F4 = N/A（无外部来源）
- **Step 3-4**: [DESIGN_p016](DESIGN_p016_p015_review_fixes.md)——D1 三态词表 / D2 报告人工章节保护 / D3 fail-fast / D4 只补文档映射；I1-I6；七项被拒方案
- **Step 5-6**: [IMPL_p016](IMPL_p016_p015_review_fixes.md)——T-1~T-5 / V1-V8 / 风险与回退 / F5 预注册
- **Step 7-8**: [CHECKLIST_p016](CHECKLIST_p016_p015_review_fixes.md)——18 项零预填；机械校验 10 链接 0 broken / ID 闭环；P3×2（P6 风险表述→既成事实、D2 代价列）当场回写
- **Step 9 实施**:
  - `verify_p015.py`：`Checks` 三态（`add`/`waive`/`finalize`）+ `_REPORT_MARK` + `MANUAL_MARKERS` + `_resolve_report_target`
  - `_spec.py`：`simulate_vbt_spec` 对 `cost_rate > 0` 抛 `NotImplementedError`
  - **F5 红→绿三组**：A 豁免渲染（`PASS`→`WAIVER(非断言)`）/ B 守卫（静默返回→异常）/ C 保护（覆盖→改名 + 原文件哈希不变）
  - **F-S9-P016-1（P2，已修）**：`git show HEAD:APPENDIX` 证实 P-015 入库版 §1/§3/§4 **已是占位模板**——覆盖已真实发生（black 后最终复放所致）；本批重新回填 §1（E1 现场重放签名核验）/§3（M1-M5）/§4（实跑命令）
  - **F-S9-P016-2（P3，登记）**：P-015 RULE-5 复审 E1 九项未覆盖「交付物内容完整性」→ 未发现已发生的覆盖；建议后续复审增「生成物占位残留扫描」
  - **终态**: `28 断言（失败 0）+ 豁免 1`，exit 0；生成版与入库版 §2 **逐行一致**；`635 passed` / black 0 / 主环境零污染
- **Step 10 ADD 审计**: CHECKLIST §9——Phase 0-4 全过；取证矩阵 E1×9 + E3×1 + E4「发现 1 项」（保护只判标记存在、不判生成态，低风险不阻断）；**18/18 ✅**；RULE-5 异构复审 pass（详见下行）
- **CI 回收**: 本地 `635 passed` / black 5 unchanged；远端 run `42815329691`（@`4a1cdb4`）**三 job success**；`42815809194`（@`bd50b54`）success
- **RULE-5 异构复审（2026-11-10）**: **pass（0 P1 / 0 P2 / 4 P3 登记）**——[CHECKLIST_p016 §9.4](CHECKLIST_p016_p015_review_fixes.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 十项（含采纳 F-S9-P016-2 的**生成物占位残留扫描**——唯一真实残留 = IMPL_p015 §8.5）；E2 六探针（全链 28+1 复放 / B5 单跑负路径 / 守卫正负双路径 / **worktree @`90eb879` 三组红读数独立重放全复现**：A 逐字（旧 5 断言含恒真豁免 + exit 1）、B 逐位（`pv_last=9843199.479897` 静默产出）、C 含行号（L8/L47 占位覆盖）/ 报告保护正路径 ORIG 零改动）；E3 锚点全命中（三态词表 / 保护 / 守卫 / 三处文档映射注 / APPENDIX 回填 ↔ audit_signatures 现场读数）；**P3×4 登记**：F-R5-P016-1（PROGRESS §3.17.1 终态行「29 项断言」未注口径更正）/ -2（IMPL_p015 §8.5 占位残留）/ -3（MANUAL_MARKERS 子串自指：`.generated` 级联 + B-3 路径对生成器产物不可达）/ -4（CHECKLIST E-1 docs 计数 6 ≠ 实际 9）

---

### 3.19 P-017（P-016 复审 E4 四项 P3 修正）执行记录（2026-11-10，done）

- **立项**: P-016 RULE-5 复审 §9.4 E4 的 F-R5-P016-1~4；档位 **T1**（Layer-1：`scripts/external_benchmark/verify_p015.py`）
- **Step 1-2**: [RESEARCH_p017](RESEARCH_p017_p016_review_fixes.md)——P1-P5 事实（E3 @`4a34c49`）+ E1 红读数（级联实证 `…generated.generated.md` / `git show --stat 4a1cdb4` = 12 文件 / 占位扫描 35→1 真实残留 / 绿态 28+1）；方案矩阵 N-A / M-A / G-A / C-A；F1-F4 = N/A（无外部来源）
- **Step 3-4**: [DESIGN_p017](DESIGN_p017_p016_review_fixes.md)——D1 口径注不改数值 / D2 占位回填 + 未保全声明 / D3 生成物命名空间守卫 / D4 计数更正 + 分支精确化；I1-I5；八项被拒方案
- **Step 5-6**: [IMPL_p017](IMPL_p017_p016_review_fixes.md)——T-1~T-5 / V1-V6 / 风险与回退 / 排除低效操作
- **Step 7-8**: [CHECKLIST_p017](CHECKLIST_p017_p016_review_fixes.md)——13 项零预填；机械校验 10 链接 0 broken / ID 闭环；**F-S8-P017-1（P3）**：IMPL §6 初稿误预填 Step 9 读数（违反 RULE-1），当场删除
- **Step 9 实施**:
  - `verify_p015.py`：新增 `GENERATED_SUFFIX = ".generated"` + `_resolve_report_target` 四分支（新增「生成物 → 原地重写」守卫），改名表达式改用常量
  - 文档：PROGRESS §3.17.1 + §1.4 两处口径注；IMPL_p015 §8.5 占位 → 读数表；CHECKLIST_p016 E-1 计数更正 + B-3 分支精确化
  - **F5 红→绿**：红 = 指向 `.generated.md` 复放产出 `.generated.generated.md`（三文件并存 7767/3913/3913 B）；绿 = 同命令原地写入、`CASCADE_EXISTS=False`
  - **四分支探针**：A① 策展版改名 / A② 生成物原地 / C 副本 `ORIG_UNCHANGED=True` / D 存在无标记 `OVERWRITTEN=True` → `RESULT: ALL_PASS`
  - **终态**: `28 断言（失败 0）+ 豁免 1` ×4 复放；`pytest` **635 passed**（47.26s）/ black 5 unchanged / 项目解释器无 vectorbt；占位真实残留 **0**
  - **环境取证说明**：本终端 `python` 默认解析到 Anaconda 3.13.5（自带 vectorbt 0.28.4），全部读数改用项目解释器 `…Python312\python.exe`（3.12.10）复跑
- **Step 10 ADD 审计**: CHECKLIST §9——Phase 0-4 全过；取证矩阵 E1×8 + E3×1 + E4 零发现；**13/13 ✅**；RULE-5 未执行（P3 小修批）
- **CI 回收**: 远端 run `42819919916`（@`319c450`）**success**
- **RULE-5 异构复审（2026-11-10）**: **pass（0 P1 / 0 P2 / 2 P3 登记 + 1 观察）**——[CHECKLIST_p017 §9.4](CHECKLIST_p017_p016_review_fixes.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 十项（pytest 以 `MPLBACKEND=Agg` 出具 **635 passed**——默认 TkAgg 全量间歇 `TclError` 为本地环境态；占位扫描 12 命中全为引用、真实残留 0）；E2 九探针全 PASS（四分支 + I1 + I3 + P-016 守卫未回归 + **worktree @`4a34c49` 红读数重放复现级联** + 复审补覆盖分支 1）；E3 锚点全命中（`:254/:268/:272` ↔ DESIGN §4 逐字）；**P3×2 登记**：F-R5-P017-1（无扩展名目标 `bar.generated` 二次运行仍级联——`stem` 剥离后缀致守卫不命中；正常 `.md` 用法不受影响）/ F-R5-P017-2（分支 1 覆盖归因失实——作者探针 A①/C/D 目标运行前均存在，分支 1 未被直接覆盖；行为本身正确，复审探针补覆盖 PASS）；观察：本地全量跑建议固定 `MPLBACKEND=Agg`

---

### 3.20 P-018（P-017 复审 E4 两项 P3 修正）执行记录（2026-11-10，done）

- **立项**: F-R5-P017-1 / -2；档位 **T1**（Layer-1：`scripts/external_benchmark/verify_p015.py`）
- **Step 1-2**: [RESEARCH_p018](RESEARCH_p018_p017_review_fixes.md)——P1-P4 事实（E3 @`97b71b2`）+ E1 红读数（`rep.generated` 连跑两次 → `rep.generated.generated` 1820B 级联）+ 归因复核（A①/C/D 目标运行前均存在）；方案矩阵 G-A / N-A；G-B/C/D 与 N-B/C 被拒理由；F1-F4 = N/A
- **Step 3-4**: [DESIGN_p018](DESIGN_p018_p017_review_fixes.md)——D1 守卫并判 name 与 stem（零行号位移约束）/ D2 归因注 + 补真实覆盖探针；命中矩阵四行；I1-I4
- **Step 5-6**: [IMPL_p018](IMPL_p018_p017_review_fixes.md)——T-1~T-3 / V1-V5 / 三项风险预案
- **Step 7-8**: [CHECKLIST_p018](CHECKLIST_p018_p017_review_fixes.md)——10 项零预填；机械校验 8 链接 0 broken / ID 闭环；一致性 0 发现
- **Step 9 实施**:
  - `verify_p015.py`：`:268` `path.stem.endswith` → `path.name.endswith or path.stem.endswith`（1:1）；`:261` docstring 同步——行号零位移
  - 文档：IMPL_p017 §6.2 / CHECKLIST_p017 C-4 追加 P-018 更正注（原句逐字保留）
  - **F5 红→绿**：红 = `rep.generated` + `rep.generated.generated`（1820B×2）；绿 = `noext_exists=True cascade=False`
  - **8 探针全 PASS**：全链 / 无扩展名 ×2 / `X.generated.md` 原地 / 分支 3 SHA / 分支 4 覆盖 / **分支 1 真实覆盖（`FRESH_EXISTS=True`）** / 行号锚点 `:254/:268/:272`
  - **终态**: `28 断言（失败 0）+ 豁免 1` exit 0；`635 passed`（`MPLBACKEND=Agg`，64.62s）/ black 5 unchanged
- **Step 10 ADD 审计**: CHECKLIST §9——Phase 0-4 全过；取证矩阵 E1×7 + E3×1 + E4「发现 1 项」（`a.generated.bak` 形态属命名契约内后果，不阻断）；**10/10 ✅**；RULE-5 未执行（P3 小修批）
- **CI 回收**: 远端 run `42837224919`（@`0410505`）**success**
- **RULE-5 异构复审（2026-11-10）**: **pass（0 P1 / 0 P2 / 1 P3 登记 + 1 观察）**——[CHECKLIST_p018 §9.4](CHECKLIST_p018_p017_review_fixes.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 八项（pytest Agg **635 passed** / 占位扫描真实残留 0 / 代码零位移核对）；E2 十一项读数全 PASS（全链 + 命中矩阵四形态 + **幂等形态 `X.generated.generated` 不膨胀** + B5 负路径 + P-016 守卫未回归 + **worktree @`97b71b2` 红读数重放复现无扩展名级联**）；E3 锚点全命中（`:268` 并判判定 ↔ DESIGN §4 逐字 / 零位移达成——P-017 行号漂移观察项未复发 / 两处归因更正落位）；**P3×1 登记**：F-R5-P018-1（分支 1「父目录不存在」形态 `write_text` 抛 `FileNotFoundError` 实测 exit 1，IMPL §6.2 探针 ⑥「含不存在的父目录」覆盖声明失实——**F-R5-P017-2 归因失实模式复发**）；观察：`endswith` 大小写敏感（无现实触发面）

---

### 3.21 P-019（报告写入父目录缺失修正）执行记录（2026-11-10，done）

- **立项**: F-R5-P018-1；档位 **T1**（Layer-1：`scripts/external_benchmark/verify_p015.py`）
- **Step 1-2**: [RESEARCH_p019](RESEARCH_p019_report_parent_dir.md)——P1-P4 事实（E3 @`6149cc6`）+ E1 红读数（`FileNotFoundError` traceback / exit 1）+ 写入点唯一性；方案矩阵 M-A；M-B/C/D 被拒理由；F1-F4 = N/A
- **Step 3-4**: [DESIGN_p019](DESIGN_p019_report_parent_dir.md)——D1 写入前 mkdir / D2 归因注 + 真探针；I1-I4；实现规格
- **Step 5-6**: [IMPL_p019](IMPL_p019_report_parent_dir.md)——T-1~T-3 / V1-V5 / 三项风险预案
- **Step 7-8**: [CHECKLIST_p019](CHECKLIST_p019_report_parent_dir.md)——10 项零预填；机械校验 8 链接 0 broken / ID 闭环；一致性 0 发现
- **Step 9 实施**:
  - `verify_p015.py`：`:324` 增 `target.parent.mkdir(parents=True, exist_ok=True)`（+1 行，`:254/:268/:272` 零位移）
  - 文档：IMPL_p018 §6.2 / CHECKLIST_p018 B-3 追加 P-019 更正注（原句保留）
  - **F5 红→绿**：红 = `FileNotFoundError` traceback / exit 1；绿 = `EXIT=0 EXISTS=True`
  - **7 探针全 PASS**：父目录缺失 / 多级父目录 / 父目录已存在 / 全链 / 分支 3 SHA / 无扩展名无级联 / 锚点零位移
  - **探针首轮误判**：仅传 B1 时 I5 跨 case 阴性对照未齐 → exit 1（非父目录缺陷），改传五 case 后全 exit 0
  - **终态**: `28 断言（失败 0）+ 豁免 1` exit 0；`635 passed`（`MPLBACKEND=Agg`，64.29s）/ black 5 unchanged
- **Step 10 ADD 审计**: CHECKLIST §9——Phase 0-4 全过；取证矩阵 E1×6 + E3×1 + E4 零未登记发现；**10/10 ✅**；RULE-5 未执行（P3 小修批）
- **CI 回收**: 远端 run `42844710498`（@`d17eb62`）+ `42845513267`（@`59afb6a`）+ `42865666688`（@`77abe41` 复审回写）均 **success**
- **RULE-5 异构复审（2026-11-11）**: **pass（0 P1 / 0 P2 / 0 P3 登记 + 2 观察）**——[CHECKLIST_p019 §9.4](CHECKLIST_p019_report_parent_dir.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 八项（HEAD=origin/master=`59afb6a` 干净 / CI `42844710498`+`42845513267` 双 success / 变更面 9 文件 / 解释器 3.12.10 无 vectorbt / pytest Agg **635 passed** / 占位扫描真实残留 0 / 代码零位移 `:254/:268/:324`）；E2 十一项读数全 PASS（父目录缺失 `EXIT=0` / 四分支与无扩展名守卫不回归 / 全链 `28 断言（失败 0）+ 豁免 1` exit 0 / B5 负路径 exit 1 / P-016 守卫 / 边界父路径为文件 `FileExistsError` 不吞异常 / **worktree @`6149cc6` 旧代码红重放 FileNotFoundError 复现——红绿对照成立**）；E3 锚点全命中（`:324` mkdir ↔ DESIGN D1 逐字 / 零位移达成——P-017 行号漂移观察项未复发 / IMPL_p018 L101 + CHECKLIST_p018 L27 两处更正注落位）；E4：**0 P3 登记 + 2 观察**（① 父路径被文件占用抛 `FileExistsError`——DESIGN §1 声明边界 OSError 同族，作者 E4 只点名 `PermissionError`，复审补登记；② 复审探针 ⑨ 自身断言缺陷——初判只查 stdout 漏 stderr，修正后 PASS，如实登记）

---

### 3.22 P-004（数据层统一）执行记录（2026-11-11，done）

- **立项**: [PROGRESS §1.4](#14-未完成事项) 唯一 P2（2026-11-10 盘点上调）；档位 **T1**（Layer-1：`core/data*.py`、`core/interfaces.py`、`core/engine_v2.py`、`core/factory.py`、`filter/`）
- **前置**: 已满足——P-012 B6 已交付 `DataProvider` 端口 + `PklDataProvider` + 契约测试（U-9 B-A 边界，消费方迁移归本批）
- **Step 1-2**: [RESEARCH_p004](RESEARCH_p004_data_layer_unification.md)——P1-P9 事实（E3 @`3af285a`）+ E1 五读数（DataManager 170 处/35 文件 = 生产 62/16 + 测试 108/19；DataLoaderV3 72/14；构造点 6；`635 passed`（Agg 64.22s）；死 API 零调用）+ 成员级消费方图 + 7 维方案矩阵
- **关键发现（FALSIFIED）**: TD-1「`DataLoaderV3` 是按 V1 替代品设计、接口兼容已就位」不成立——`from_data_manager` 外部调用 **0**、V3 仅 10 个公开成员且无因子/复权/辅助数据能力（24 vs 10）；**合并到 V3 不可达**
- **方案判定**: **M-A**（`DataManager` 保留门面 + 注入 `DataProvider` 统一 I/O，删 V3 死 API）为首批；M-B（端口扩全 + 消费方迁移）后置独立批次；M-C 证伪；M-D 否决。建议 B1（端口注入，零行为）→ B2（删死 API + agents 直读改端口）→ B3（协议对齐）→ B4（可选扩全）
- **Step 2 Review**: 通过（1 项 FALSIFIED 表述更正 + 1 项边界方向细化；不阻断）；未决项 U-P004-1~4 已登记
- **RULE-5 异构复审（2026-11-11）**: **pass（0 P1 / 0 P2 / 3 P3 登记并已回写 + 3 观察）**——[RESEARCH_p004 §9](RESEARCH_p004_data_layer_unification.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 八项重放（170/35、62/16+108/19、72/14、死 API 零调用、pytest Agg **635 passed**（78.45s）六项复现；测试构造点与 filter 计数两项更正）；E2/E3 补扫：**F-R5-P004-2**（协议 `get_adj_price` 形参 `adjustment` ≠ 实现 `adjustment_type`，关键字调用 TypeError——契约测试只锁成员不锁签名，转入 B3 以实现签名为准修订 + 锁签名）+ `AbstractDataManager` 零消费方死代码（观察 1，转入 B2 清单）+ web docstring 词元澄清 + filter 非 clean 模块疑似孤儿（TD-5 范畴不并入）；F-R5-P004-1（测试构造点实测 **37 处/13 文件**）/ F-R5-P004-3（filter 38 行/53 匹配、辅助字段 15 处）均已回写；三大主结论（FALSIFIED / M-C 证伪 / M-A 路线）独立重放全部成立
- **Step 3-4**: [DESIGN_p004](DESIGN_p004_data_layer_unification.md)——D1-D6 / I1-I6 / B1-B3 实现规格 / V1-V8 / 六项风险预案；Step 4 Review 通过。设计期补核发现**第二处协议签名不一致**（`load_factor(name)` ≠ 实现 `load_factor(factor_file)`，已回写 RESEARCH P7）；D5 主动收窄 RESEARCH B2：agents `data_dir` 直读**移出本批**（原样 pickle vs 对齐 DataFrame，非零行为）；D6 更正 golden 为 **7 份（G1-G7）**
- **DESIGN RULE-5 异构复审（2026-11-11）**: **pass（0 P1 / 1 P2 已修入 §4.1 / 1 P3 已更正 / 3 观察已吸收）**——[DESIGN_p004 §9](DESIGN_p004_data_layer_unification.md)：复审基座 GLM-5.3-Flash ≠ 设计作者 DeepSeek-V4.1-Flash；E1 七项重放（四签名断言、B2 六处行锚、D5 证据、`load()` 无连锁全命中；`get_adj_price` 15 处消费调用复现 + 发现全仓唯一关键字自调用 data.py:455 补强论据）；**F-D-R5-P004-1（P2）**：§4.1 `_load_auxiliary_data` 规格缺 **cfg-falsy 守卫**——`mktcap_file` 默认 None → aux_map 过滤 → `load_aux` 走 provider `raise ValueError`，照初稿实现默认配置必崩（现状 = 跳过保持 None），已修入 §4.1 + §6 风险表；F-D-R5-P004-2（P3）：`load_factor` 计数 7→**9**（漏 examples 2 处）已更正；观察：kind 白名单三处硬编码（IMPL 以 `_PRICE_KINDS` 收敛）/ `industry_file` falsy 异常路径漂移（IsADirectoryError→静默 None，B4 统一）/ data.py:455 关键字自调用论据
- **Step 5-6**: [IMPL_p004](IMPL_p004_data_layer_unification.md)——T-1~T-7（B1 provider 构造/价格/辅助/universe/归一化；B2 死 API 删除；B3 协议签名 + 契约测试）/ V1-V8 / 8 项风险预案；**外部锚点 7 条已验证 + 1 条未验证**（Cockburn HaT TR 2005.02、PEP 544 Final、Fowler Strangler Fig、Feathers Seam、Qlib Data Layer、Nunkesser ICSOFT 2022 DOI、`inspect.signature`；F3 降级链：MCP 搜索 522 → 内置 WebSearch）；工程细节：`_PRICE_KINDS` 单一来源、cfg-falsy 守卫、`_load_and_align_data(data, label)` 与幂等测试 wrapper 一行适配、B1/B2/B3 三提交测试面增减；Step 6 Review 通过；F5 = N/A（Step 9 回填红/绿，不预填）
- **Step 7**: [CHECKLIST_p004](CHECKLIST_p004_data_layer_unification.md)——**24 项**（A6 端口注入 / B4 死 API 删除 / C5 协议对齐 / D5 零行为回归与门禁 / E4 文档治理），实测列全 `[待 Step 9]` 零预填；含 F-D-R5-P004-1（mktcap 默认 None 不崩）、F-R5-P004-2（两处形参名 + 关键字调用回归）、`_PRICE_KINDS` 单一来源、DI 注入、三提交切分等验收
- **CI 回收**: 远端 run `42872934713`（@`997ffeb`，Step 1-2 + 复审回写提交）+ `42992764101`（@`e53b03f`，DESIGN + 设计复审回写提交）均三 job **success**；Step 5-8 提交 `b2e3f63` run [`43001831287`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43001831287) 三 job **success**（3.12 1m21s / 3.11 1m46s / 3.10 1m53s）；Step 9 提交链 `3ddc895`→`8b72145`→`bb50009` + 回写 `4d1a47b` run [`43005785446`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43005785446) 三 job **success**（3.12 1m47s / 3.11 1m12s / 3.10 1m57s）；Step 10 收口提交 `946fe01` run [`43007130246`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43007130246) **success**
- **Step 8 一致性 Review（已完成 2026-11-11）**: [CHECKLIST_p004 §8](CHECKLIST_p004_data_layer_unification.md)——机械校验 pass（**14 个唯一链接目标 0 broken**；24 项验收 = 24 处 `[待 Step 9]` 零预填；ID 闭环：U-P004 ×7 / F-D-R5-P004-1 / F-R5-P004-2 / `_PRICE_KINDS` ×4 / G1-G7 ×4 / D-I-T-V 全跨文档）；对齐矩阵 8 行全贯通（RESEARCH §6 B1-B3 → DESIGN → IMPL T 组 → CHECKLIST A-E 组；B2② 与 B3②③ 两处收窄均显式登记）；**2 项 P3 + 1 笔误已修**——F-S8-P004-1（IMPL 验证项 V 编号与 DESIGN 同 ID 异义：IMPL 重排 V1-V8 + CHECKLIST 六处引用同步）、F-S8-P004-2（RESEARCH B3 两扩展子项「多资产成员去留 / 消费方类型标注迁移」在 DESIGN 静默收窄 → §1 出界清单补登，B4 承接）、IMPL T-1 标题 ID 形态笔误（→「DESIGN §9 观察 1」）；**结论：通过，可进入 Step 9**
- **Step 9 实施（已完成 2026-11-11）**: 三独立提交 `3ddc895`(B1 端口注入) → `8b72145`(B2 死 API 删除) → `bb50009`(B3 协议对齐)；F5 红/绿逐批入档 [IMPL §8](IMPL_p004_data_layer_unification.md)：B1 红 `TypeError: ... unexpected keyword argument 'provider'` → 绿 `635 passed`（持平）；B2 红 四死 API `hasattr=True` → 绿 `634 passed`；B3 红 `2 failed`（`universe_status` 缺失 + `adjustment != adjustment_type`）→ 绿 `636 passed`。终态门禁：black **110 unchanged** / mypy **36 files 0** / V6 死 API grep **0 命中** / V8 外部对拍 **28 断言（失败 0）+ 豁免 1，exit 0**；CHECKLIST **24/24 ✅**；**Step 9 发现 1 项 P3（F-S9-P004-1）**：`test_adjustment_semantics` 实为 4 用例（原写 2，合计 13→15），已同步 DESIGN/IMPL/CHECKLIST
- **Step 10 ADD 审计（已完成 2026-11-11）**: [CHECKLIST_p004 §9](CHECKLIST_p004_data_layer_unification.md)——四阶段全过（Phase 0 六决策可证伪 / Phase 1 D1-D6 逐项落地 / Phase 2 diff 全文审读与 DESIGN §4 逐字对应、变更面恰 6 文件、6 构造点零改动 / Phase 3 新增对象仅规格内四项 / Phase 4 零行为意图三重证实）；取证矩阵 10 类手段回填（RULE-6）；**E4 盲区扫描 2 项观察**（data_v3 类 docstring「向后兼容」残留失实 / data.py `pickle`+`lru_cache` 删除前已存在的未使用导入）——均文档残留类，登记不阻断，留 B4/TD-5；审计结论 **P1 = P2 = P3 = 0，ADD 通过**；签字表 §10 九行落齐
- **本批收口**: P-004 全链 done（台账 §1.4 已更新）——台账唯一 P2 清零；终态 `636 passed` / black 110 / mypy 36 files 0 / 死 API grep 0 / V8 对拍 28 断言 + 1 豁免 exit 0；遗留：U-P004-1~4 未决项、B4（端口扩全 / agents 直读 / RESEARCH B3 两扩展子项）、E4 观察 2 项（TD-5 范畴）、P-005（前置「P-004 之后」已解除）

---

### 3.23 P-005（Factor_DB 文档与依赖对齐）执行记录（2026-11-11，done）

- **立项**: [PROGRESS §1.4](#14-未完成事项) P3（前置「P-004 之后」已解除）；档位 **T1**（`cli.py` 运行时输出 + `pyproject.toml` 打包面）
- **Step 1-2**: [RESEARCH_p005](RESEARCH_p005_factor_db_alignment.md)——P1-P9 事实（`database.py` 236 行 JSON 元数据 + Parquet / 唯一生产消费方 `BatchBacktestEngine` / README 三处 + web 一处 + ARCHITECTURE 依赖表一处文档残留 / 零 `import duckdb` / `factor_db/` 零数据）+ 外部锚点 E1-E4（DuckDB Concurrency、pandas `to_parquet` v3.0.6、Packaging Guide、DuckDB Parquet 直读）+ 七维矩阵 M-A~M-D + U-P005-1~4
- **方案判定**: **M-A**（文档与依赖对齐）采用；M-B 迁移 DuckDB **否决**（零数据 + 单消费方 + 无基准 + E1 小事务非设计目标 + E4 可直读 Parquet）；M-C 抽象证伪；M-D 缺陷修复移出（U-P005-2）
- **Step 2 Review**: 通过（0 P1/P2；1 项措辞收敛：M-D 改独立立项）；RULE-5 未执行（RESEARCH §8 待用户指派）
- **Step 3-4**: [DESIGN_p005](DESIGN_p005_factor_db_alignment.md)——D1-D5 / I1-I5 / §4 实现规格 / V1-V5；Step 4 Review 通过
- **Step 5-6**: [IMPL_p005](IMPL_p005_factor_db_alignment.md)——T-1~T-6 / B1-B2 切分 / V1-V5；Step 6 Review 通过；F5 = N/A（Step 9 回填红/绿）
- **Step 7**: [CHECKLIST_p005](CHECKLIST_p005_factor_db_alignment.md)——**15 项**（A5 文档对齐 / B3 依赖与 CLI / C4 回归门禁 / D3 治理），实测列零预填
- **Step 8 一致性 Review**: [CHECKLIST_p005 §8](CHECKLIST_p005_factor_db_alignment.md)——6 唯一链接 0 broken / 15=15 预填 / 对齐矩阵 7 行；**F-S8-P005-1（P3）**已修（web 等宽字符方向写反）
- **Step 9 实施**: B1 `938f413` + B2 `fb94280`；F5 红 6 命中 → 绿 0；`info` 含 → 不含 duckdb；deps **26 → 25**；`636 passed`（76.41s）/ black 111 / mypy 36 files 0；**F-S9-P005-1~3（P3）**已修（架构图同列两 token / README 规划表述与 D-1 冲突 / ARCHITECTURE 注插错位）
- **Step 10 ADD 审计**: [CHECKLIST_p005 §9](CHECKLIST_p005_factor_db_alignment.md)——Phase 0-4 全过 + 取证矩阵 10 类；**F-S10-P005-1（P2，`uv.lock` 仍锁 duckdb）已由 B3 修复（−44 行）**；F-S10-P005-2（P3，`DECISIONS` ADR-001 状态失真）已修；E4 3 观察（D-1 允许集修订 / U-P005-5 锁漂移 / PATH 解释器）；结论 P1=0 / P2=1 已修 / P3=4 已修；**15/15 ✅**
- **CI 回收**: 远端 run [`43012172205`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43012172205) 三个 job **success**（3.10 1m51s / 3.11 1m53s / 3.12 1m22s）+ 回填提交 run `43012554920` **success**
- **RULE-5 异构复审（2026-11-11，全批）**: **pass（0 P1 / 0 P2 / 3 P3 登记 + 3 观察）**——[CHECKLIST_p005 §9.5](CHECKLIST_p005_factor_db_alignment.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 八项重放全复现（变更面 numstat / 红 6 行 grep / 绿 0 / deps 25+uv.lock 30 / **636 passed** 44.44s 复审自跑 / black 111 / mypy 0）；E2 红绿对照成立（旧 `cli.py` @`586e817` 落临时脚本重放 `info` 打印 `duckdb 1.5.3` ↔ 当前无）；E3 锚点全命中（`database.py` 7 def + `FactorMetadata` L36-40 五统计键与 README `update_stats(...)` 逐字吻合 / `query` 四参数逐字吻合 / RESEARCH P1-P9 重放）；**F-R5-P005-1（P3，IMPL T-1 引用行误为 ARCHITECTURE 中文行 + 「7 字符→7 字符」注记错）已回写**、**F-R5-P005-3（P3，RESEARCH 头部 §8 编号）已回写**、**F-R5-P005-2（P3，ARCHITECTURE L66-68 `Price数据/Macro/News/Alternative` 同源幻觉残留——grep 词元法不可见，Step 8/10 漏扫）登记留后续文档批 + U-P005-3 判据补强**；E4 观察 3 项（README 测试计数 507/48 files 与 ARCHITECTURE「489 个」漂移——实测 636，先于本批 / README L196 裸 ID 无链接 / uv.lock `provides-extras` TOML 子表探测注）；复审记录提交 `f3cf3b8` run [`43015720127`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43015720127) 三 job **success**
- **本批收口**: P-005 done；文档与依赖面收敛到实现真相且零行为；遗留 U-P005-1/2/4/5 未决项 + F-R5-P005-2 幻觉残留（后续文档批）

---

### 3.24 P-020（文档一致性收尾）执行记录（2026-11-11，done · T3 轻批）

- **立项**: P-005 RULE-5 复审 [§9.5](CHECKLIST_p005_factor_db_alignment.md) F-R5-P005-2 + E4 观察 1/2；档位 **T3**：Layer-0 纯文档订正，零代码 / 零门禁（改前路径集 `README.md` / `docs/ARCHITECTURE.md` 不落 scripts/tests/tools）
- **5 步决策流**: ① **范围** = 只修文档真相（`ARCHITECTURE` 图表幻觉 + 测试计数 + 裸 ID），不动代码/依赖 ② **依据** = RULE-5 实测读数（`database.py` 7 def / 636 passed / 71 测试文件）③ **修法** = 图表 token 逐格对照能力清单；计数取 pytest 实际读数 ④ **不做** = U-P005-2 缺陷修复 / U-P005-5 重锁 / P-024 B4（各自独立批）⑤ **回退点** = 单提交可 `git revert`
- **变更面**: `docs/ARCHITECTURE.md`（L3/L269 测试数 + L66-68 三 token，列宽 14 不变）/ `README.md`（L7 badge、L98、L263、L412、L196 链接、L441 失效链接）/ `docs/PROGRESS.md`（P-020 行 + U-P005-1/2/4/5 补登 + 本节）
- **实施期新增发现（2 项，均同批修复）**: ① ARCHITECTURE L269「489 测试通过」为第二处计数漂移（首轮只扫到 L3）→ 同改 636；② README L441 `[CONTRIBUTING.md](CONTRIBUTING.md)` 目标不存在（真断链）→ 移除链接保留文案
- **验证**: 全量 `636 passed`（Agg，项目解释器）/ black 111 unchanged / mypy 36 files 0 / 相对链接 0 broken / `Grep 'Price数据|Macro/News|Alternative'` = 0 / `Grep '507|489'` 在 README/ARCHITECTURE 头部 = 0
- **T3 证据出口**: session（本节）+ PROGRESS 行 + 机械校验三项（链接存在性 / 零预填 / ID 闭环）+ 回退点；`console_gen --check` **N/A**——仓内无受跟踪 `CONSOLE.md`，且工具对本仓 PROGRESS 解析为「P 行=13 / done=0」与事实不符，生成会引入错误派生物（诚实边界，不伪造通过）
- **CI 回收**: 远端 run [`43019737462`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43019737462) 三个 job **success**（3.10 1m49s / 3.11 1m28s / 3.12 1m32s）

---

### 3.25 P-021（依赖与锁维护）执行记录（2026-11-12，done · T1）

- **立项**: P-005 RULE-5 §9.5 E4 观察 2（`uv lock --check` 失败——锁根包 `provides-extras = ["dev"]` 缺 `web`）+ U-P005-5；同批承接 U-P005-4（`pyarrow`/`fastparquet` 是否声明）；档位 **T1**（`uv.lock` 真值面，判档规则 2 保守升级）；规范源 SPEC_PROCESS **v1.7.2**
- **Step 1-8**: 四文档落稿（RESEARCH P1-P9 + E1-E5 锚点 / DESIGN D1-D5 + I1-I5 / IMPL T-1~T-3 + V1-V5 / CHECKLIST 15 项零预填）；Step 2 Review 0 P1/P2（M-D CI 门禁改登记 U-P021-1）；Step 4/6 Review 通过；Step 8 一致性 **0 发现**（17 处 `[待 Step 9]` = 15 格 + 2 合法）
- **Step 9 实施**: B1 `2245962`（`uv.lock` `+1207/−2`：plain `uv lock`，extras `["dev"]→["dev","web"]`、120→148 包 / 新增 19、既有 pin changed 0 / removed 0、duckdb 0、旧锁 black specifier `>=23.0.0→~=26.0`）/ B2 `6c4adb5`（`ARCHITECTURE` §9.2 改「可选与未声明依赖」3 行 + 3 条纪律，`+7/−6`）/ B3 docs；`uv lock --check` **1 → 0**、`uv export --frozen` exit 0（325 行）；**636 passed**（49.83s）/ black 111 unchanged / mypy 36 files 0；`pyproject.toml` 零改动；F-S9-P021-1（旧锁 black specifier 漂移，P3）已随 B1 修正
- **Step 10 ADD 审计**: [CHECKLIST_p021 §9](CHECKLIST_p021_dependency_lock_maintenance.md)——Phase 0-4 全过 + 取证矩阵 10 类；**P1=0 / P2=0 / P3=1（已修）**；E4 3 观察（README `uv sync` 未提示 `--extra web` / `pyarrow` 经 streamlit 传递入锁 / U-P005-5 原估 `−46` 与实测 `−2` 偏差已注）+ 1 环境观察（PATH 解释器）；**15/15 ✅**
- **CI 回收**: B3 `0e0d594` 触发 run [`43167039277`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43167039277) 三 job **success**（3.10 1m54s / 3.11 1m11s / 3.12 1m30s）；回填提交 `4fd65ea` 触发 run [`43167328785`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43167328785) 三 job **success**（3.10 1m14s / 3.11 1m9s / 3.12 1m55s）
- **RULE-5 异构复审（2026-11-12，全批）**: **pass（0 P1 / 0 P2 / 4 P3 登记 + 2 观察）**——[CHECKLIST_p021 §11](CHECKLIST_p021_dependency_lock_maintenance.md)：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash；E1 十一项重放全复现（CI 双 run / numstat 四笔 / `--check` 0 / export 325 行 / tomllib 对拍 120→148 + changed 0 + added 19 / **636 passed** 43.40s 复审自跑 / black 111 / mypy 0 / 保护面空）；E2 红绿对照闭合（旧锁字节级落临时目录 exit 1 → 同目录 relatch 后 exit 0）；E3 锚点全命中 + 四文档链接 0 broken / ID 闭环；**F-R5-P021-1（RESEARCH 头部 §7 编号）/ -2（§3.1 沿用锚点计数 3→2）/ -3（纪律条数口径 2↔3 子句）/ -4（回填 run 43167328785 未登记）均 P3 已回写**；E4 2 观察；复审记录提交 `89c4f68` run `43169697196` 三 job success
- **本批收口**: U-P005-4 / U-P005-5 关闭；新增 U-P021-1（CI 锁门禁）/ U-P021-2（numba 声明）/ U-P021-3（升级节奏）三项条件触发未决项

---

### 3.26 P-022（Factor_DB 四项实现缺陷）执行记录（2026-11-12，done · T1）

- **立项**: U-P005-2（P-005 P7 静态读码四项）；档位 **T1**（`factor_library/` 行为变更 + 4 组红绿测试）；规范源 SPEC_PROCESS **v1.7.2**；证据时点 HEAD `cc3214c`
- **Step 1 严重度重估**: 运行探针全部复现四项，且缺陷③（str-datetime）实为**写后重开崩溃**——重开后 `add_factor` / `update_stats` / 双因子 `delete_factor` 均 `AttributeError`；缺陷①静默覆盖、②删除复活（`get_factor` 从残留 csv 复活）为 P2；④双份存储 P3
- **Step 1-8**: 四文档落稿（RESEARCH P1-P10 + E1-E4 锚点 / DESIGN D1-D6 + I1-I6 / IMPL T-1~T-5 + V1-V6 / CHECKLIST 18 项零预填）；Step 2 Review（1 项严重度重估 + E4 未采用）/ Step 4 / Step 6 均通过；Step 8 一致性 **0 发现**（20 处 `[待 Step 9]` = 18 格 + 2 合法）
- **Step 9 实施**: B1 `9c50bcd`（加载期 datetime 解析）/ B2 `ec21dc5`（覆盖守卫 = metadata ∪ 内存 ∪ 两种文件）/ B3 `9ffbfde`（删除 parquet+csv）/ B4 `1550e63`（写入后单一格式）/ B4b `59e1273`（black）；逐批红 **4/2/2/2 failed** → 绿 **11 passed**；全量 **647 passed**（636+11，44.46s）/ black **112 files unchanged** / mypy 36 files 0；7 个公开方法与 `FactorMetadata` 字段 AST **完全相等**；`batch_backtest`/`pyproject` 零改动；**CI 首跑 `43175692308` failure**（D-1/D-2 依赖真实 parquet，CI 无引擎）→ B5b 固定分支修复（D-1 哨兵 parquet / D-2 预置哨兵 + `ImportError`）
- **Step 10 ADD 审计**: [CHECKLIST_p022 §9](CHECKLIST_p022_factor_db_defects.md)——Phase 0-4 全过 + 取证矩阵 9 类；**P1=0 / P2=0 / P3=1（F-S9-P022-1 已记录）**；E4 1 观察升级 **U-P022-4**（overwrite 重置 created_at）+ 3 观察；**18/18 ✅**
- **CI 回收**: 首跑 run `43175692308` **failure**（D-1/D-2 依赖真实 parquet，CI 无引擎 × 三版本）；B5b `e03c650` 固定分支后 run [`43176076114`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43176076114) 三 job **success**（3.10 1m52s / 3.11 1m32s / 3.12 1m36s）；回填提交 `a29b498` 触发 run [`43176435214`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43176435214) 三 job **success** 2m20s（F-R5-P022-1 补登）；复审回填提交 `c2a1918` 触发 run `43181033219` 三 job **success** 2m0s（P-023 收口时补登）
- **RULE-5 异构复审**: **pass**（复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash）——E1 机械重放 8/8（CI 三 run / 8 笔 numstat / `647 passed` / black 112 / mypy 36 files 0 / AST 签名全等 / 四缺陷独立探针 6/6 / 保护面空）+ E2 合成红态重放（`cc3214c` 旧码 + 新测试 → **10 failed 1 passed**，与逐批红态 4/2/2/2 同构；恢复 HEAD 后 11 passed）+ E3 锚点 10 处全命中 + 四文档 14 链接 0 broken + ID 闭环 + E4 盲区扫描；**F-R5-P022-1（P3）回写补登 run `43176435214`** + 4 观察；详见 [CHECKLIST_p022 §11](CHECKLIST_p022_factor_db_defects.md)；复审记录提交 `326ba3c`，CI run [`43180639633`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43180639633) 三 job success（3.12 2m2s / 3.10 1m28s / 3.11 1m42s）
- **本批收口**: U-P005-2 关闭；新增 U-P022-1（原子写）/ U-P022-2（返回副本）/ U-P022-3（非 ImportError 清理）/ U-P022-4（保留 created_at）四项条件触发未决项

---

### 3.27 P-023（质量护栏：F-A1 静默空回测 + U-006-R mypy 盲区）执行记录（2026-11-12，done · T1）

- **立项**: U-006-R（盲区 4 errors 2 files）+ F-A1（静默空回测）；档位 **T1**（`core/` 行为变更，判档规则 2 强制升级）；规范源 SPEC_PROCESS **v1.7.2**；证据时点 HEAD `c2a1918`
- **Step 1 调研**: F-A1 由「已知限制」**上调 P1**——三条静默路径读码（setup 豁免 L187-195 / `_precompute_factors` warning+return L286-288 / 逐日 catch-all L328-330 吞 `assert signal_df is not None` L361）+ 第四处 `_generate_results` 不查空快照（L1135）；探针 A/C（注入任一组件 + 空 factor_files）**setup OK → run OK → snapshots=0 / trades=0 / 4 条空消息 ERROR**；探针 E（setup 后直接 `_generate_results`）不抛；对照 D 正常（snapshots=5 / trades=8）
- **Step 1 来源订正**: PROGRESS 原记「P-012 CHECKLIST §11」失准——P-012 的 `F-A1` 是同名另一发现（`limit_check_price`），权威源为 **P-007 CHECKLIST §9.3 L210**（编号撞车）
- **Step 1-8**: 四文档落稿（RESEARCH P1-P13 + E1-E4 锚点 / DESIGN D1-D6 + I1-I6 / IMPL T-1~T-5 + V1-V7 / CHECKLIST 25 项零预填）；Step 2 Review（1 P3：P2 初稿「0 命中」改为「编号撞车」）/ Step 4（2 P3）/ Step 6（1 P3）/ Step 8（2 P3：24→25 计数、RESEARCH 补下游链）全部通过
- **Step 9 实施**: 提交 `a5b95bb`（3 文件 **+222/−5**）——B1 `run()` 信号未就绪 `RuntimeError` / B2 `_generate_results()` 零快照 `RuntimeError` / B3 四项窄化（`data_v3._build_maps` 别名+assert、`engine_v2` L224 `cast(DataManager, ...)`、L293 别名+assert）
- **F5 红绿**: B1 红 `1 failed 1 passed`（`DID NOT RAISE` + 4 条空 ERROR）→ 绿 2 passed；B2 红 `1 failed 3 passed`（`DID NOT RAISE`）→ 绿 4 passed；B3 红 **`Found 4 errors in 2 files`** → 绿 `Success: no issues found in 36 source files`
- **V1-V7 实读**: **651 passed**（647+4，39.91s）/ black **113 files unchanged** / mypy 门禁 **36 files 0** / 盲区 **0** / 注入式 **27 passed** / 保护面 diff **空**
- **探针复跑**: A/C 由「静默 OK」→ `RuntimeError(信号未就绪)`；E 由「OK」→ `RuntimeError(快照)`；D 不变
- **CI 回收**: 提交 `a5b95bb`（代码）+ `74f08ff`（文档）合并推送 → run [`43187514724`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43187514724) 三 job **success**（3.11 1m25s / 3.12 2m0s / 3.10 1m15s）；回填提交 `ab61d2b` → run `43187917684` 三 job **success**（3.10 1m24s / 3.12 1m11s / 3.11 1m59s，登记收敛：终态登记提交自身 run 不计入验收证据）
- **RULE-5 异构复审**: **pass**（复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash）——E1 机械重放 8/8（CI 三 run / 4 笔 numstat / `651 passed` / black 113 / mypy 双口径 36 files 0 / 注入式 27 passed / 探针 A/C/E 转抛 RuntimeError / 保护面空）+ E2 合成红态重放（`c2a1918` 旧码 + 新测试 → **2 failed 2 passed**，双守卫缺失复现；恢复 HEAD 后 4 passed）+ E3 锚点行号全命中 + 四文档 21 链接 0 broken + ID 闭环 + 25/25 ✅ + E4 盲区扫描；**0 P1 / 0 P2 / 0 P3 + 4 观察**（含 `43188290186` 已声明合法态）；详见 [CHECKLIST_p023 §11](CHECKLIST_p023_quality_guardrails.md)；复审记录提交 `a903e25`，CI run [`43190333737`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43190333737) 三 job success（3.12 1m59s / 3.11 1m26s / 3.10 1m49s）
- **本批收口**: **U-006-R 关闭**（盲区 4 → 0）；**F-A1 关闭**（双守卫 + 来源订正）；新增 U-P023-1（catch-all retry 语义）/ U-P023-2（`--check-untyped-defs` 是否入门禁）/ U-P023-3（零交易日语义）/ U-P023-4（v3 引擎信号路径未取证）四项条件触发未决项

---

### 3.28 P-024（CI 门禁对齐：mypy 假门禁 + README uv extras）执行记录（2026-11-12，done · T1）

- **立项**: U-006（`mypy-check` 口径收紧待重评，Q4=B）+ U-P023-2（`--check-untyped-defs` 是否入门禁）+ U-P023-4（v3 信号路径取证）；档位 **T1**（Layer-1 `.github/workflows/` + 门禁口径，判档规则 1 + 2）；规范源 SPEC_PROCESS **v1.7.2**；证据时点 HEAD `6ed74d0`
- **Step 1 调研**: ① `tests.yml` L46 `mypy core/ --ignore-missing-imports --no-error-summary || true`，`|| true` 自初版 `c7a0f29`（2026-06-07）即存在 → **恒吞退出码（假门禁，P1）**；② **双口径不可互换**——CI 那串参数在本地 **exit 2**（`Factor_Trading_v3.0 ... is not a valid Python package name`），本地参数 0 errors/36 files（P2）；③ README `uv sync` 缺 extras，与 [ARCHITECTURE L332](ARCHITECTURE.md) 纪律冲突（P3）；④ §1.4 缺 U-P023-1~4 行（P3）；⑤ `--check-untyped-defs` 当前 **0 残差**（P-023 已清零）→ 纳入零成本；⑥ `[tool.mypy]` 已全局 `ignore_missing_imports=true`（pyproject L110）→ CI 该旗标冗余
- **Step 1-8**: 四文档落稿（RESEARCH P1-P13 + E1-E5 锚点 / DESIGN D1-D7 + I1-I7 / IMPL T-0~T-8 + V1-V9 / CHECKLIST **28 项**零预填）；Step 2 Review（1 P3：P7 矩阵来源误记为 pyproject）/ Step 4（2 P3：守卫命令规范化）/ Step 6（2 P3）/ Step 8（3 P3：未创建文件 3 broken 链接 → 代码字面量、I7 悬空 → 补定义、P7 来源订正复核）全部通过
- **Step 9 实施**: B1 `e360436`（3 文件 **+77/−2**：`tests.yml` L46 / adapter L67 / 新增守卫测试 3 断言）/ B2 `ac2a3d6`（README L220）/ B3 `c1c67b2`（台账 + 四文档）/ B4 `pyproject.toml` 追加 `[[tool.mypy.overrides]] module = ["filter.*"] ignore_errors = true`（+8 行，诊断见下）
- **F5 红绿**: V1 先红 **exit 1**（`core/_p024_probe.py` 注入 `x: int = "s"` → `Incompatible types in assignment`，checked 37 files）→ V2 同命令 + `|| true` **exit 0**（对照：无 `|| true` 时 `V2_RAW_EXIT=1`）→ V3 删探针后 **exit 0**（36 files）
- **CI 首跑红与根因更正（F-S9-P024-4/5，P2×2）**: run [`43193963200`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43193963200) 3.10 leg failure（3.11/3.12 canceled）——**21 errors / 7 files 全在 `filter/*`**，`core/` 0 条。首轮误判为「mypy 2.4.1 vs 2.1.0 版本漂移」并提交 `745e2b7` 钉 `~=2.1.0`；复核发现该读数来自 `uv run --no-project` **缺 pydantic/pandas** 的污染环境（`ignore_missing_imports` → pydantic 成 `Any` → `config_v2.py` 3 条伪影）。X1-X4 隔离实验定因：**pandas 3.1.1 类型桩**（`pandas>=2.0.0` 无上限；CI 3.1.1 vs 本地 2.2.3）。处置：撤回钉版（恢复 `mypy>=1.5.0`、`uv.lock` 复原），改以 `filter.* ignore_errors` 越界声明收口（X2/X3 跨 mypy 版本均 0 errors）；`filter/` 21 条登记 U-P024-4
- **V4-V8 实读**: **654 passed**（651+3，52.13s）/ black **180 files would be left unchanged** / mypy 门禁与盲区均 **36 files 0** / `uv lock --check` **exit 0**（148 packages）/ `mypy.*|| true` grep **0** / `git status` 无探针残留
- **CI 回收**: 首跑 `43193963200` failure（`filter/*` 21 errors）→ 修复 `f8cb9ba`（`filter.*` 越界声明 + 撤回钉版）→ run [`43196177149`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43196177149) 三 job **success**（3.10 1m58s / 3.11 1m27s / 3.12 1m47s）；回填提交自身 run 不计入验收证据
- **本批收口**: **U-006 / U-P023-2 / U-P023-4 关闭**（判据达成）；新增 U-P024-2（CI `uv lock --check`）/ U-P024-3（检查面扩展）/ U-P024-4（`filter/` 在 pandas 3.x 下 21 errors）三项条件触发未决项；U-P024-1 维持 pending（误诊已撤回）；四文档 [RESEARCH](RESEARCH_p024_ci_gate_alignment.md) / [DESIGN](DESIGN_p024_ci_gate_alignment.md) / [IMPL](IMPL_p024_ci_gate_alignment.md) / [CHECKLIST](CHECKLIST_p024_ci_gate_alignment.md)

### 3.29 远端 legacy `main` 分支收口 + CI 分支过滤清理（2026-11-12，done · 无批次编号）

- **背景**: 远端 `main`（`dba4be8`，2026-05-13，5 提交 / 235 文件 / 48,457 行，全为 `Add files via upload`）与 `master` **无共同祖先**（`git merge-base` 为空、`--is-ancestor` = False），却长期是 **GitHub 默认分支** → 访客与 clone 默认落到 5 月快照；README L8 CI 徽章未带 `?branch=`，状态取自 `main` 而非现网门禁
- **前置核查**: `main` 无保护规则（`Branch not protected`，404）/ 以 `main` 为基的 PR = 0 / 无 tag / README 与 `tests/`+`scripts/` 无分支名引用；仅 `main` 独有的 125 文件中非 `.pyc` 部分为被重构取代的旧扁平布局 + `demo_data/` + `output/` 产物 + 2 张零引用的 `Instruction.PNG`/`UI.PNG` → 无独有工程价值
- **处置（顺序不可换）**: ① 存档 tag `archive/legacy-main-2026-05-13` → `dba4be8`（已推送）；② 默认分支 `main` → `master`（`gh api -X PATCH -f default_branch=master`）；③ `git push origin --delete main`（`- [deleted] main`）→ `git remote set-head origin -a` 得 `origin/HEAD -> origin/master`
- **代码变更**: `0482df7` — `tests.yml` L5/L7 `branches: [main, master, develop]` / `[main, master]` 收敛为 `[master]`（1 文件 **+2/−2**），7 步骤（含 mypy 门禁）零改动
- **验证**: YAML 解析合法（`push: ['master']` / `pr: ['master']` / steps 7）；守卫测试 `test_p024_ci_gate_alignment.py` + `test_spec_runner_adapter.py` **9 passed**；CI run [`43206371865`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43206371865) 三 job **success**（默认分支切换后首跑）
- **终态**: 远端仅 `refs/heads/master`（`0482df7`）+ tag `archive/legacy-main-2026-05-13`；默认分支 `master`；工作区干净

### 3.30 P-025（日循环异常分类与 retry 语义）执行记录（2026-11-13，Step 1-10 完成 + RULE-5 pass · T1）

- **立项**: U-P023-1 升格；档位 **T1**（`core/` 行为契约 + 结果字典新增键）；规范源 SPEC_PROCESS **v1.7.2**；证据时点 HEAD `43cfa36`
- **Step 1-2**: 七探针 A/A2/A3/B/B2/C/D（三层静默：日循环 20 快照仅 19 去重日 / 优化 `except→return` / 执行 `except→(False,None)`）；方案矩阵 5 案选 **M-A**；锚点 PEP 654 / AWS Builders retries / SRE golden signals；异构 Review pass（2 P3 回写）
- **Step 3-4**: D1-D7 / I1-I7 / V1-V12 / T1-T10；设计期新发现 **F-D3-P025-1（P2）**——`build_optimizer` 用 `mvo` 而 CLI 提供 `mean_variance` → 静默降级等权（探针实测读数与 `equal_weight` 完全相同）；异构 Review pass（7 P3 回写，含 raise 语义裁决「首错即抛」）
- **Step 5-6**: T-1~T-6 / 12 项接口签名与回退点 / 9 项低效排除 / fixture 7 项；Review pass（**1 P2**：sink 注解 mypy 不兼容 + hasattr 直调 Protocol → `object` 化 + `getattr` 探测；3 P3 回写）
- **Step 7-8**: CHECKLIST **42 项**零预填；一致性 Review pass（ID 闭环 17 组 / 计数 42 / 2 P3 回写 IMPL 的 black 数字）
- **Step 9 五批红绿**: B1 `ModuleNotFoundError: core.diagnostics` → 4 函数绿 / B2 `2×KeyError: run_diagnostics` + `DID NOT RAISE <ExceptionGroup>` → 绿 / B3a `degraded False` → 绿 / B3b `mean_variance → EqualWeightOptimizer`（F-D3-P025-1 复现）→ 绿 / B3c `DID NOT RAISE <RuntimeError>` → 绿
- **代码变更**: `core/diagnostics.py` **新增**（`classify_day_error` + `DayErrorRecord` + `DayErrorCollector`，`_category_counts` 对 50 条截断免疫）/ `config.py` +1 行 `day_error_mode` / `engine_v2.py` 4 处（`__init__` 采集器 / `run()` catch / 优化 catch / `setup()` sink 绑定 + D7-O2 预检 + `run_diagnostics` 入结果）/ `execution.py` 3 处（`_error_sink` / `set_error_sink` / except 调 sink）/ `portfolio.py` D6（`mean_variance` 别名 + fail-closed）
- **门禁终态**: **671 passed**（654 + 17 实例 / 10 函数，42.24s）/ mypy **37 files 0** / black **116 + 182** unchanged / golden **13 passed 零重录** / `test_decoupled_engine` **12 passed**（fake executor 不被 sink 绑定破坏）
- **探针复跑**: A2 **20 快照 / 19 去重日 / `counts.day_loop=1`**（与 HEAD 逐字一致）；B2 **`setup()` 抛「必然失败」**（原假成功 0 成交/sharpe 0.0）；C **`counts.execution=6`**、恢复后成交 4 笔；A3 **21 快照 / 20 去重日**（I7 未顺带修复）；AST `execute_order` / `__init__` 签名一致；零改动面 8 路径 diff 空；I1 report/off 双跑键差均 `{run_diagnostics}`
- **提交与 CI**: `22b833e`（代码 6 文件 +547/−2）→ `69a6d22`（文档 5 文件 +140/−46）→ run [`43260476319`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43260476319) 三 job **success**（3.10 / 3.11 / 3.12）；回填提交自身的 run 不计入验收证据（P-023/P-024 先例）
- **Step 10 ADD**: Phase 0-4 全过；取证矩阵 7 类；盲区扫描 3 P3（2 修 + 1 登记）+ 3 观察；审计后重跑 `671 passed` / 37 files 0 / 116 unchanged
- **RULE-5 异构复审 pass**（复审基座 **GLM-5.3-Flash** ≠ 各文档/实施/审计作者基座 **DeepSeek-V4.1-Flash**，异构成立）：E1 机械重放 **9/9**（numstat 4 笔 / CI 3 run / pytest 671 / mypy 37 files 0 / black 116+182 / 新增 17 / decoupled 12 / 保护面 diff 空 / golden 零重录）；E2 红态重放（checkout `43cfa36` 四 core 文件 → **6 红**：`day_error_mode` TypeError ×3 + `KeyError: run_diagnostics` + EqualWeight 静默降级 + 预检 DID NOT RAISE → 恢复 → 17 绿、工作区干净）；E3 锚点全命中 + 验收区段 42/42 ✅ + 链接 0 broken；E4 盲区扫描 **2 P3 均已回写修复**（**F-R5-P025-1** §12.4 RULE-5 状态声明「作者同为 GLM」与作者归属铁证不符已订正——若采信原声明本复审会话将不满足异质性而失效，属异构复审核心命中；**F-R5-P025-2** README 计数漂移 4 处 654→671、74→78 files〔F-R5-P024-1 同类复发〕）+ 3 观察（sink 自定义注入逃逸面 / record_failure 无调用点 / run 二次累积，均维持既有裁决）；0 P1 / 0 P2；复审落稿提交 `1413e1b` → CI run [`43268888853`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/43268888853) 三 job success；详见 [CHECKLIST_p025 §13](CHECKLIST_p025_daily_loop_exception_semantics.md)
- **本批收口**: **U-P023-1 关闭**（由 P-025 完成）；**U-P025-5 关闭**（3.11+/3.10 分支已实现且 CI 3.10 job 覆盖）；U-P025-4 裁决不做；U-P025-1/2/3/6 维持 pending；四文档 [RESEARCH](RESEARCH_p025_daily_loop_exception_semantics.md) / [DESIGN](DESIGN_p025_daily_loop_exception_semantics.md) / [IMPL](IMPL_p025_daily_loop_exception_semantics.md) / [CHECKLIST](CHECKLIST_p025_daily_loop_exception_semantics.md)

### 3.31 P-026（静默失败治理第二批 · U-P025-3）执行记录（2026-11-13，Step 1-10 + RULE-5 终审完成 · T1）

- **立项**: U-P025-3 承接（触发条件「其中任一处产生可复现的静默错误」经 Step 1 读码**实证成立**）；档位 **T1**（`core/` 行为契约 + 结果/返回值新增可观测字段）；代码证据时点 HEAD `7ff7a4d`
- **Step 1 候选池实测（E1）**: 全仓 `except Exception` **49 处**——`core/` 27 / `agents/` 11 / `filter/` 5 / `scripts/` 2 / `batch_backtest/` 2 / `strategy_evaluation/` 1 / `cli.py` 1；core 27 = 已埋点 3（engine_v2 ×2 + execution ×1）+ 采集器兜底 2（diagnostics）+ **待评估 22**
- **Step 1 逐点裁决（22 处全覆盖）**: **K 保持 8**（`data.py` ×3 记录后重抛 / `event_log` listener 隔离 ×2 + 恢复 warning + 快捷函数 / `walk_forward` 回调隔离）/ **D 升级诊断 10** / **F fail-fast 0** / **排除 4**（`config_v2` ×3 冻结且形态正确 / `execution` L251 P-025 已裁正确降级）
- **Step 1 三处 P2 实证（读码）**: ① `factor.py` L344 `except Exception: continue` **零日志**（去常数列失败 → 该日中性化整体跳过 → 信号缺失）；② `engine_plugins.py` L235 Guard 异常 **fail-open**（`return True, []`，异常不计入既有 `_blocked_count`/`_warning_count`）；③ `walk_forward_engine.py` L185 `set_period` 失败仅 warning（窗口以**错误期间模式**运行且无字段标记）
- **Step 1 辅助发现**: `engine_plugins.py` L161 为 **`debug` 级**（A3 铁证 root logger 默认 WARNING → 默认不可见）；`event_log` L160 读取失败返回空列表（**「无事件」与「读失败」不可区分**）；`global_contagion` L433/L447 **零日志**兜底、L589 假阴性不可区分；静默路径测试覆盖近零（9 关键词中 7 项 0 命中）
- **方案矩阵**: 5 案（M-A 逐点三态分级显形 / M-B 仅提日志级别 / M-C 全局注册表 / M-D 全量 fail-fast / M-E 维持）选 **M-A**——延续 P-025「显式静默 vs 未声明静默」判据（PEP 20 后句）、复用 sink 注入先例（P-025 D5）、**零全局状态**、本批 0 项 fail-fast
- **外部锚点（4 项全 T1 命中，2026-11-13 直读）**: PEP 20「Errors should never pass silently. Unless explicitly silenced.」/ CWE-390「detects a specific error, but takes no actions」/ Python logging 文档「root logger is created with level WARNING」/ AWS Builders' Library「almost always prefer alternatives to fallback」
- **未决项**: U-P026-1（EventLog 写盘失败是否 fail-fast，倾向只计量）/ U-P026-2（contagion `degraded` 字段粒度）/ U-P026-3（core 外 22 处后续分批）/ U-P026-4（listener 限流，不做）/ U-P026-5（是否建全局采集器，本批不建）/ **U-P026-6**（`read()` 窄类型跳坏行计量，已由本批顺带收口）——**六项已补登 §1.4**
- **批次切分**: B1 factor / B2 plugins / B3 contagion / B4 event_log + walk_forward / B5 文档与回归
- **Step 2 独立 Review（异构基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash）**: **pass**——E1 机械复核（生产代码 `except Exception` 49 处逐文件复现 @`7c48d50` + 31 代码锚点零漂移 + 链接/算术全过）；E2 门禁四项（pytest **671 passed** / mypy 37 files 0 / black core 37 + tests 78 unchanged）；E3 幻觉排除（A1-A4 逐条复验全命中 + P12 复现）。发现 **F-S2-P026-1（P2：§5 #6/#7 引用不存在的 `EventLog.stats()`，已订正为「新增 stats() 方法」）** / F-S2-P026-2（P3：M-A 实施面为 **6 文件**，含 walk_forward.py 的 `WalkForwardResult` 字段）/ F-S2-P026-3（P3：「全仓 49」订正为「生产代码 49」，tests 21 / tools 3 / examples 1 另有 25 处）+ 3 观察（§1「18 处吞掉」口径订正 / P12「中性化失败」命中为测试自身打印，有效路径覆盖更接近 1/9 / `read()` 内层窄类型跳坏行 → **U-P026-6**）；均已回写 [RESEARCH_p026 §10](RESEARCH_p026_silent_exception_governance.md)
- **Step 3 DESIGN（T1）**: **完稿**（[DESIGN_p026](DESIGN_p026_silent_exception_governance.md)，D1-D8 决策 + 12 测试规格 + 7 不变式 + 6 验证契约）——D1 factor sink 与双原因计数 / D2 插件层计量（Guard **保持 fail-open**）/ D3 `ContagionNetwork.degraded_components` + Granger `failed` / D4 `EventLog.stats()` 三计数器（采纳 U-P026-6 的 `skipped_lines`）/ D5 `WalkForwardResult.agent_period_failures` / D6 K 类 8 + 排除 4 零改动 / D7 计数生命周期 / D8 文案约定。**变更面订正为 8 core + 1 test**（RESEARCH「6 文件」漏计 sink 接线与阶段词表）
- **Step 3 设计期发现**: **F-D-P026-2（P2）** sink 注入**时点**是正确性条件——`self.pipeline` 在 `engine_v2.py` L228 创建、`_precompute_factors()` 在 L237 立即调用，若按 P-025 惯例放到 setup 末尾则 setup 期因子异常**全部漏采**，B1 交付判据永不成立 → 硬性规定插于 L235-L237 之间；F-D-P026-1（P3）成本行 6→8 文件；F-D-P026-3（观察）`STAGES` 无运行时使用；F-D-P026-4（观察）Granger 样本不足早退路径本就缺 `strength` 键，本批不补
- **Step 4 独立 Review（异构基座 GLM-5.3-Flash ≠ DESIGN 作者 DeepSeek-V4.1-Flash）**: **pass**（[DESIGN_p026 §11](DESIGN_p026_silent_exception_governance.md)）——E1 机械复核（32 处锚点零漂移 + 算术全过 + D2.1「新增」/D2.2「追加」措辞核查均正确）；E2 门禁（pytest **671 passed, 172 warnings** 83.89s / mypy 37 files 0 / black 115 = 37+78 unchanged）；E3 幻觉排除（STAGES 无运行时使用全仓 grep 实证 / EventLog 无 stats / Granger 早退无 strength / executor sink 惯例 L287-288 / K 类锚点 L278/L286/L313/L214 实证）。发现 **0 P1 / 0 P2 / 4 P3 + 2 观察，P3 均已回写订正正文**：F-S4-P026-1（`_report_error` 的 `reason` 死参数 → 签名修订 `(date, exc)`）/ **F-S4-P026-3（D4.3「不加锁」论证引用错误锁类型——`self._lock` 实为 `threading.RLock()` L61 可重入，「自死锁」前提不成立；结论维持、论证重写）** / F-S4-P026-2（raise 模式语义扩散未声明：factor data/internal ∈ RAISE_CATEGORIES → 首交易日 `raise_if_needed` engine_v2 L364 抛出，D1.3 补声明）/ F-S4-P026-4（T9 MST patch 目标须为 `core.global_contagion.minimum_spanning_tree`，L28 from-import 绑定）；观察 ×2：`_recover_state` 外层 except L313-314 不计入 stats（本批不补）/ `_stats` 初始化须早于 L75 `_recover_state()`（D4.1 补时点约束）。既有 `test_engine_plugins.py` 的 get_stats 断言为键访问式（L141/L223），D2.2 追加 `error_count` 键零破坏
- **Step 5 IMPL（T1）**: **完稿**（[IMPL_p026](IMPL_p026_silent_exception_governance.md)）——B1 factor 链路（`set_error_sink` / `neutralize_skip_counts` / `_report_error` 按 F-S4-P026-1 去死参数；`STAGES` +`"factor"`；`engine_v2` L237-242 sink 注入**早于** `_precompute_factors()`）/ B2 插件层（`EventLogPlugin._log` debug→warning + `get_stats`；Guard 计数 + 文案，**fail-open 不变**）/ B3 传染（`degraded_components` + Granger 三路径 `failed`）/ B4 `EventLog.stats()` 三计数器（初始化早于 `_recover_state`，不加锁）+ `WalkForwardResult.agent_period_failures`（run 重置）/ B4t 新测试 12 函数 16 实例 / B5 门禁 + 文档
- **Step 5 门禁实测（E1）**: **687 passed, 173 warnings in 71.42s**（671 + 16）/ mypy **37 files 0** / black **116 unchanged**（115 + 新测试文件 1）/ 受影响面快速回归 26 passed（改动前后同绿）/ golden G1-G7 随全量通过且 `tests/golden/*.json` 零改动；变更面 `git diff --numstat` **8 文件 +100/−10**（DESIGN 估 +97/−13）
- **Step 5 实施期发现**: F-I-P026-1（P3）DESIGN V1 未计 T1 参数化——实际 16 items 故全量为 **687** 而非 683（测试函数数仍 12,与 §4.2 一致）/ F-I-P026-2（观察）`WalkForwardEngine` docstring 参数名 `base_engine` 与实现 `base_engine_class` 不一致 / F-I-P026-3（P3）新测试 422 行 vs 估 240（独立复制引擎夹具）/ F-I-P026-4（P3）代码行数 +100/−10 vs 估 +97/−13 / **F-I-P026-5（观察）**`_set_agent_period` 的 `hasattr(agent,"distillation_config")` 为 True 但值为 `None` 时抛 `AttributeError`（L194 无 None 守卫，相邻静默失败面，本批不改）/ F-I-P026-6（观察）T10 触发 statsmodels `FutureWarning`（172→173 warnings）
- **Step 6 IMPL 独立 Review（异构基座 GLM-5.3-Flash ≠ IMPL 作者 DeepSeek-V4.1-Flash）**: **pass**（[IMPL_p026 §10](IMPL_p026_silent_exception_governance.md)）——E1 机械复核（numstat 15 files +744/−19、8 core **+100/−10** 与 §6 一致 + §4.1-4.8 行数逐一吻合 + 五文件 diff 全量重放逐行一致 + 门禁三重放 pytest **687 passed, 173 warnings in 77.94s** / mypy 37 files 0 / black 116）；E2 红态重放（checkout 8 core 文件 @`bbb55bc` → 新测试 **14 failed, 2 passed**，失败均为接口不存在/计数缺失类；2 passed 属红态预期不红——T1[exc4] 旧通用兜底同结果 + T6 旧引擎无注入调用；恢复后工作区干净）；E3 幻觉排除（T1-T12 断言逐条对码一致 + F-I-P026-2/F-I-P026-5 均核实为真实代码事实）；E4 盲区扫描（8 文件 except 全扫，本批治理点全部带计量+日志）。发现 **0 P1 / 0 P2 / 1 P3 已订正 / 3 观察**：**F-S6-P026-1（P3）IMPL §2 B1 产出「+42/−4」删除行算术错误（实测 −2，作者重复计入修改行），已订正原文**；O-S6-P026-1（`walk_forward_engine` L218 回调失败仅 warning 无计量）/ O-S6-P026-2（`event_log` L292/L300/L328 listener 与 recovery 外层无计量）/ O-S6-P026-3（`diagnostics` L129/L160 属 P-025 设计语义）——三项均登记待「静默失败治理」第三批裁决
- **Step 7 CHECKLIST（T1）**: **完稿**（[CHECKLIST_p026](CHECKLIST_p026_silent_exception_governance.md)）——**45 项零预填**（A 9 / B 4 / C 4 / D 5 / E 9 / F 8 / G 6，逐行机械计数，RULE-2），实测列全为 `[待 Step 9]`（RULE-1 时序独立）；A 组 factor 链路 T1-T6 + raise 语义 9 项 / B 组插件层 fail-open 4 项 / C 组传染 degraded+Granger 4 项 / D 组 EventLog+WF 5 项 / E 组不变式 I1-I7 与保护面 9 项 / F 组门禁 8 项（含 687 与 173 warnings）/ G 组治理台账 6 项；Step 7 实测基线：新测试 **16 tests collected**、全量 **687 passed**
- **Step 7 交接事项（7 条）**: ① DESIGN V1 683→687 口径订正（F-I-P026-1）；② DESIGN §4.1 估行 +337/−13 vs 实测 +100/−10 代码 + 422 测试行（F-I-P026-3/4）；③ IMPL §2 B1 删除行已在 Step 6 订正（−4→−2）；④ 测试规格统一「12 函数 / 16 实例」；⑤ V5 红线映射 B1→A7 / B2→B2+B3 / B3→C1+C2 / B4→D2+D5；⑥ 未覆盖声明（O-S6-P026-1/2 + F-I-P026-5 不在本批范围）；⑦ **审查基座约束——CHECKLIST 作者 DeepSeek-V4.1-Flash 与 DESIGN/IMPL 同源，Step 8 / Step 10 须换异构基座满足 RULE-5**
- **Step 8 一致性 Review（异构基座 GLM-5.3-Flash ≠ 四文档作者 DeepSeek-V4.1-Flash）**: **pass**（[CHECKLIST_p026 §11](CHECKLIST_p026_silent_exception_governance.md)）——链接完整性 **0 broken**（脚本重放）/ 计数口径一致（687/671/16/12/173/+100−10/37/116；671+172 为 Step 2/4 时点读数；+337/−13 为估算值已声明偏差）/ 编号连续无断号（D/I/V/T/F-*/U-*/O-* 全系列）/ 45 项复核精确（A9/B4/C4/D5/E9/F8/G6 + 零预填）/ 三对对齐全过（RESEARCH↔DESIGN 三处 P2→D1/D2/D5 覆盖、DESIGN↔IMPL D1-D8→B1-B4 映射 + Step 6 diff 重放背书、IMPL↔CHECKLIST T1-T12→A/B/C/D 组全覆盖）/ 提交链 7 笔与 git log 一致。发现 **0 P1 / 0 P2 / 2 P3 已修复 / 1 观察**：**F-S8-P026-1（P3）DESIGN V1 判据「12 项后 = 683」未按 F-I-P026-1 落地订正（Step 7 仅列交接事项）→ 已订正为 ≥687（16 items = 12 函数）**；**F-S8-P026-2（P3）DESIGN §4.2 标题「12 项」口径 → 已订正为「12 函数 / 16 实例」**；O-S8-P026-1（DESIGN §11 历史 683 算术复核保留不改）
- **Step 9 TDD 回填（作者基座 DeepSeek-V4.1-Flash，非复审步）**: **完成**（[CHECKLIST_p026 §12](CHECKLIST_p026_silent_exception_governance.md)）——45/45 实测列落证据（**44 ✅ / 1 ❌ G2 待 Step 10 收口**，`[待 Step 9]` 剩余 0）；红态重放 8 core 文件回退至 `76f7e6e` → 新测试 **14 failed, 2 passed**（T1[exc4] 与 T6 属预期不红），恢复后工作区干净 → 绿态 **16 passed**；门禁复测全量 **687 passed, 172 warnings** / mypy **37 files 0** / black **116 unchanged** / 受影响面 **26 passed** / 解耦引擎 **12 passed** / golden **9 passed 零重录**；读码锚点全量取证（STAGES 11 值 factor L31 / `raise_if_needed` 唯一调用点 engine_v2 L369 / EventLog `_stats` L74 早于 `_recover_state` L82 / Lock 仅 L61）。发现 **F-S9-P026-1（P2，已修复）**：CI Python 3.10/3.11 装 `statsmodels 0.15.0` 已移除 `verbose` 参数，T10 `grangercausalitytests(..., verbose=False)` 抛 `TypeError` 被 except 捕获 → `failed=True` → `assert True is False`（本地 0.14.6 仅告警，故本地绿 CI 红，Step 5 起 4 个 run 连续失败）；修复 = `core/global_contagion.py` 移除 `verbose=False` 实参（+1/−1）；副作用 **F-S9-P026-2（P3）**：warnings 173→**172**（FutureWarning 消失，零新增）；观察 O-S9-P026-1（E6 字段实测 6 处非 5）、O-S9-P026-2（G2 属 Step 10 收口）；提交 `8756f9a` 推送后 CI run `43386673276` **三 job 全 success**（3.10 / 3.11 / 3.12），F8 / G6 已回填
- **Step 10 ADD 审计（异构基座 GLM-5.3-Flash ≠ 四文档作者 DeepSeek-V4.1-Flash）**: **pass**（[CHECKLIST_p026 §13](CHECKLIST_p026_silent_exception_governance.md)）——Phase 0 设计文档质量门 **5/5 Tier A**（可测试约束 / 模块映射 / 接口契约 / 修正项 / 跨模块契约全过，无 B 档封顶）；Phase 2 五子代理并行审计五维度（B1 factor 链路 / B2 插件层 / B3 传染 / B4 EventLog+WF / 跨模块契约）证据全对齐；Phase 3.5 主审源码级复核：零改动面 `git diff --name-only 76f7e6e..HEAD` **16 文件全在声明面**（8 core + test_p026 + CHANGELOG/README/ARCHITECTURE + 四 P-026 文档）、新增 warning `exc_info` **0 命中**（D8）、D1.4 sink 注入早于 `_precompute_factors()`（engine_v2 L238-242）、D4.1 `_stats` L74 早于 `_recover_state` L82、F-S9-P026-1 补丁与设计意图一致；**0 P0 / 0 P1 / 0 P2 + 2 观察**（O-S10-P026-1 子代理未产出结构化 verdict → 按校准规则主审全量复核零幻觉 / O-S10-P026-2 D6 fail-open 与 D8 文案为持续约束项登记）；评分 `100 − 0` = **100 → A+**；**G2 收口**（§1.4 新增 P-026 done 行 + 本节 Step 1-10 记录；U-P025-3 置 done）
- **RULE-5 异构终审（异构基座 Qwen3.8-Max ≠ 四文档作者 DeepSeek-V4.1-Flash ≠ Step 4/6/8/10 审计 GLM-5.3-Flash）**: **pass**（[CHECKLIST_p026 §14](CHECKLIST_p026_silent_exception_governance.md)）——E1 机械重放全复现（提交链 11 笔 + numstat **+100/−10** + 零改动面 **16 文件** + CI 三 run success@`8756f9a`/`84054fc`/`f789e4b` + pytest **687 passed, 172 warnings** + mypy **37 files 0** + black **116 unchanged** + 新测试 **16 collected** + golden G1-G7 零重录）；E2 红态重放 **14 failed / 2 passed** → 恢复后 **16 passed** 且工作区干净；E3 锚点抽验全命中（STAGES factor L31 / sink 注入 L238-242 早于 `_precompute_factors` / `raise_if_needed` 唯一调用点 L369 / `_stats` L74 早于 `_recover_state` L82 / CHECKLIST **45/45 ✅** / 四文档链接 33 条 0 broken）；E4 盲区扫描（README 687×3 + 79 文件、ARCHITECTURE 687 无计数漂移；`exc_info` 仅 diagnostics 两处既有语义；8 文件 except 治理面全带日志+计量）。**0 P0-P3 + 1 观察**（O-R5-P026-1：engine_v2 L597/L1023 两处既有静默点不在本批裁决范围，登记为后续批次候选）
- **下一 Step**: **批次关闭**——Step 1-10 + RULE-5 异构终审全部通过（2026-11-13）；U-P025-3 已 done；静默失败治理残余面 **U-P026-1~6 已登记 §1.4**（U-P026-6 顺带收口，其余 5 项条件触发）+ O-S6-P026-1/2/3、F-I-P026-5、O-R5-P026-1 观察点待后续批次
- **台账补登（2026-11-15）**: **F-R5-P026-2**（P3，台账登记缺口）——U-P026-1~6 六项此前仅见 RESEARCH_p026 §7 与本段文字，未落入 §1.4 未完成事项表；本轮补登 6 行（U-P026-6 经 CHECKLIST D1/D3 复核判为已收口，其余 5 项维持 pending 条件触发）；U-P026-3 构成已于 HEAD `e6caafd` 复核（22 处逐模块吻合）

### 3.32 P-027（静默失败治理第三批 · core 外 22 处 · U-P026-3）执行记录（2026-11-15，Step 1 完成 · T1）

- **Step 1 取证（作者基座 DeepSeek-V4.1-Flash）**: **触发条件成立**——静态（无日志 / 无计量 / 无降级说明）+ 动态（注入异常后返回默认值且日志记录数 = 0）两要件同时满足；[RESEARCH_p027](RESEARCH_p027_silent_exception_governance_phase3.md) 已落盘（§0 摘要 / §1 触发判据 / §2 E1-E4 方法 / §3 22 处全量清单 / §4 分类统计 / §5 E2 复现 / §6 U-P024-4 结论 / §7 治理建议 / §8 风险 R-P027-1~3 / §9 下一 Step）
- **E1 全量定位（HEAD `10e0553`）**: core 外 `except Exception` 共 **22 处**，逐模块计数 `agents/` **11**（`agent_framework` 3 / `multi_strategy_engine` 3 / `guru_agent_v2` 2 / `auto_parameter_optimizer` 1 / `assumption_monitor` 1 / `research_team_v2` 1）+ `filter/` **5**（`custom.py` 4 + `universe_filter_clean.py` 1，真实行号 **L371**）+ `scripts/` **2**（`fetch_universe.py` L100/L118）+ `batch_backtest/` **2**（`engine.py` L107/L167）+ `strategy_evaluation/` **1**（`stats.py` L139）+ `cli.py` **1**（L136）；早前误计的 `filter/utils.py:40`、`filter/filters.py:151` 经 count 复核后剔除
- **分类统计（口径 A/B/C/E）**: **A 2**（`batch_backtest/engine.py` L107/L167：`logger.error` + `results[name] = {"error": ...}`，日志+结构化输出的参照范式）/ **B 14**（`agents/` 9 + `filter/` 5，有日志无计量；其中 `agent_framework.py:1074` 为 `debug` 级 `continue`，记为 B−）/ **C 2**（`agents/assumption_monitor.py:201` 静默 `return 0.0, 1.0`；`strategy_evaluation/stats.py:139` 静默 `return np.nan`）/ **E 4**（进程边界 `print` / `sys.exit`，排除：`agent_framework.py:1529`、`scripts/fetch_universe.py` ×2、`cli.py:136`）
- **E2 运行时复现（双要件之动态证据）**: 仓库外探针 `%TEMP%\p027_probe.py`（`logging.Handler` 计数 + `monkeypatch` `np.corrcoef` / `np.var` 抛 `RuntimeError`）——`FactorStatsCalculator.calculate_half_life` → `return "nan"` / `log_records = 0`；`ReturnDistributionMonitor._kpss_test` → `return [0.0, 1.0]` / `log_records = 0`。两处均**静默返回乐观默认值**，且 `stats.py:139` 与上游 3 处合法早退（L124/L131 样本不足、L136 rho 越界）返回同值，调用方无法区分
- **U-P024-4 合并判断撤回**: 实测 `pandas 2.2.3`（非 CI 侧 3.x）、`mypy --explicit-package-bases filter` = **Success: no issues found in 10 source files**（0 error），历史 21 errors / 7 files 不可复现 → **触发条件不成立，不并入本批**；U-P024-4 维持 pending，待 pandas 升级 3.x 时复核
- **风险登记（交 Step 3 DESIGN 裁决）**: R-P027-1 `filter/custom.py` 4 处 fail-open 属既有降级语义，治理须显式登记而非改语义；R-P027-2 新增计量字段统一 `*_failures` 后缀，避免与既有 `*_errors` 混淆；R-P027-3 单测注入统一用 `monkeypatch` fixture，禁 `unittest.mock` 混用
- **提交与门禁**: 提交 `84ca76b`（2 文件 +159/−1，docs-only）→ CI run `43710060316` **三 job success**（3.10 / 3.11 / 3.12，test + mypy 全绿）
- **Step 2 Review（异构基座 GLM-5.3-Flash ≠ Step 1 作者 DeepSeek-V4.1-Flash，时点 HEAD `b13e7d6`）**: **pass**（[RESEARCH_p027 §10](RESEARCH_p027_silent_exception_governance_phase3.md)）——E1 重放：逐目录 grep 22 处行号与 §3 清单**逐行吻合**，分类算术 A2+B14+C2+E4=22、分布 11+5+2+2+1+1=22 均复核，内部链接 0 broken；E2 重放：探针重跑输出与 §5 **逐字段一致**（`nan`+0 记录 / `[0.0,1.0]`+0 记录）；E4 重放：pandas **2.2.3** + `mypy --explicit-package-bases filter` **10 files 0 error**，§6「不可合并」结论复现；E3 分类抽验 **16 处全量读码**（A 2/2 全验、E 4/4 全验、C 2/2 全验、B 8 处代表 + 3 处同构背书）**零分类错误**；门禁四项 (a)-(d) 全过。发现 **0 P1 / 0 P2 / 0 P3 + 2 观察**（O-S2-P027-1 `filter/custom.py` fail-open 的降级说明以行内注释形式存在，B 类归属不变、判据不受影响；O-S2-P027-2 §4「不改文案」与 §7.2「1074 debug→warning」的边界交 Step 3 DESIGN 显式声明「允许级别提升、禁止文案与语义变更」）
- **Step 3 DESIGN（作者基座 DeepSeek-V4.1-Flash，HEAD `ad04dfe`）**: [DESIGN_p027](DESIGN_p027_silent_exception_governance_phase3.md) 完稿——**D1** `filter/` 5 处载体下沉 `BaseFilter`（`_failure_counts` + `_record_failure()` + `get_failure_stats()`，4 子类各 1 行；`UniverseFilter` 自带同构三件套），**保留 fail-open 语义**；**D2** `agents/` 9 处逐类实例计数，唯一级别提升 `agent_framework.py:1074` `debug`→`warning`（文案逐字不变）；**D3** C 类 2 处「日志 + 计量」双补（`stats.py:139` → `IC 半衰期计算失败（返回 NaN）: %s`；`assumption_monitor.py:201` → `KPSS 检验失败（返回乐观默认值 0.0/1.0）: %s`，均 `exc_info=True`），**合法早退不计入**（早退 0 / 异常 1，可区分）；**D4** 5 个既有报告出口追加 `failure_counts` 键 + 5 个新只读方法（已核查仓库无严格 schema 断言）；**D5** E 4 + A 2 零改动；**D6** `StrategyEngine.run()` / `UniverseFilter.build_masks()` / `create_all_gurus()` 三处入口清零；**D7** 不新增 raise、不改捕获类型、既有文案逐字不变
- **Step 3 量化口径**: 计量点 **16**（B 14 + C 2）+ 零改动 **6**（E 4 + A 2）= **22**；变更面 **10 代码文件 + 1 测试**（`filter/base.py` / `filter/custom.py` / `filter/universe_filter_clean.py` / `agents/` 6 / `strategy_evaluation/stats.py`）；不变式 **I1-I8**（I1 `except Exception` 仍 22、I3 返回值语义零变更、I7 golden 零重录、I8 测试 ≥ **711** = 687 + 24）；测试规格 **12 函数 / 24 实例**全 `monkeypatch`；分 **B1-B4** 四个可独立回退提交单元；新增风险 **R-P027-4**（类级计数器跨调用污染 → 入口 `clear()` + T8）/ **R-P027-5**（嵌套重复累加 → 计量点均在末级 handler）
- **O-S2 观察裁决（Step 3 关闭）**: O-S2-P027-1 → 判据口径澄清为「无日志、无计数、无返回说明（注释/日志/文档任一载体）」，C 类 2 处三者皆无，结论不变；O-S2-P027-2 → D2/D7 明确「允许日志级别提升、禁止文案与语义变更」，仅 `:1074` 一处行使
- **Step 4 DESIGN Review（异构基座 GLM-5.3-Flash ≠ DESIGN 作者 DeepSeek-V4.1-Flash，时点 HEAD `0ffb68a`）**: **pass（含 2 P3 文档修正，已闭环）**（[DESIGN_p027 §11](DESIGN_p027_silent_exception_governance_phase3.md)）——E3 载体核验：`BaseFilter.__init__`(base.py:44)、4 子类 except 归属（`MultiConditionFilter` L146 无 except，与 §9.2 一致）、`CompositeFilter.__init__` 显式 `super().__init__(config)`（L169，下沉属性无 AttributeError 风险）、`UniverseFilter` 非子类 + `build_masks` L130、6 类载体全存在、`create_all_gurus` 确为 `@classmethod`、D4 五出口全实证（`get_performance_summary` 属 `:1138` ResearchTeamAgent；`agent_framework.py:336` 存在另一同名方法，实施勿误改）、`:1075` 文案锚点逐字确认；算术复核：D1 5 + D2 9 + D3 2 = **16 计量** + D5 **6 零改动** = 22 ✓、24 实例 ✓、I8 711 ✓；发现 **0 P1 / 0 P2 / 2 P3（当轮修正）+ 1 观察（关闭）**：F-S4-P027-1 §1 D4 行「6 既有+4 新」与详表 5+5 不一致（已修 §1 与本节同步行）、F-S4-P027-2 §1 D6 行漏列 `create_all_gurus`（已修为三入口）、O-S4-P027-1 R-P027-5「末级 handler」表述不精确 → 已改写为「内层 `:825` 吞异常后不冒泡至外层 `:1074`，独立异常源无重复计数；T5/T12 分用例」；门禁四项 (a)-(d) 全过 → **满足进入 Step 5 IMPL 条件**
- **Step 5 IMPL（作者基座 DeepSeek-V4.1-Flash，HEAD `6d3e0b7`）**: [IMPL_p027](IMPL_p027_silent_exception_governance_phase3.md) 完稿——§1 范围与四条不可越界前提（fail-open 保留 / `:1075` 文案逐字 / `create_all_gurus` 类级计数 / `:336` 同名方法勿误改）；§2 拆 **B1 filter/**（3 文件 + T1 5 items）/ **B2 agents/**（6 文件 + T2-T8/T11 15 items）/ **B3 C 类显形**（2 文件 + T9/T10/T12 4 items）/ **B4 文档回填**，计量 16 + 零改动 6 = 22；§4 逐文件精确变更规格（10 文件，全部锚点为实施前 HEAD 行号，含插入位置、键名、保留行为与代码片段）；§5 测试 12 函数 / 24 实例逐条指定注入方式与断言；§6 门禁口径（预期 **711 passed** / mypy **37** / black **117** / golden 零重录，实测列一律待 Step 9）；§7 新增实施注意项 **A1-A7**
- **Step 5 实施期核验（新增证据，非 DESIGN 复述）**: ① `filter/custom.py` 四子类 `__init__` 均显式 `super().__init__(config)`（L43/L99/L242/L297）→ D1 载体下沉**无 AttributeError 风险**（A1 相邻结论，二次实证）；② `GuruDataLoader.__init__` L55 即调 `self._load_all()` → 计数初始化**必须先于 L55**，否则首个坏 JSON 触发 `AttributeError`（**A1 / P2**）；③ `_kpss_test` 合法早退 L189 与异常兜底 L202 返回值**完全相同**（`0.0, 1.0`），计数为唯一区分手段（**A4**）；④ `calculate_half_life` 三处早退 L124/L131/L136 返回值均 `nan`（**A5**）；⑤ `research_team_v2.py` 共 9 个 `__init__`，仅 `FundManager`（L753）需计数（**A3**）；⑥ `StrategyEngine.run` L159 直返 `self._generate_results()`，改为「取 result → 追加键 → return」可不动签名（**A6**）
- **Step 6 IMPL Review（异构基座 GLM-5.3-Flash ≠ IMPL 作者 DeepSeek-V4.1-Flash，时点 HEAD `aafc7cd`；Step 5 提交 CI run `43713527576` 三 job success 先行确认）**: **pass**（[IMPL_p027 §10](IMPL_p027_silent_exception_governance_phase3.md)）——E3 逐文件锚点核验：10 代码文件 **53 锚点**全部落位（`custom.py` 8/8、`agent_framework` 6/6 含 `:1075` `logger.debug` 实证、`multi_strategy_engine` 8/8 且全文件 `except Exception` 恰 3 处、`guru_agent_v2` 7/7 含 A1 顺序 L53→L54→L55 与 `@classmethod` L473、`assumption_monitor` 3/3 含 A4 同值早退、`stats.py` 6/6 含 A5 三早退）；I1 全仓 `except Exception` 计数 agents 11 + filter 5 + stats 1 = **17**（= 计量 16 + `:1529` 零改动 1）+ scripts/batch/cli 零改动 5 = **22 ✓**（= 计量 16 + 零改动 6；Step 8 F-S8-P027-1 表述修正）；命名冲突扫描 `_record_failure` / `get_failure_stats` / `_failure_counts` / `_create_failure_counts` 代码面零命中；注入可行性实证（T3 路径：L1041 `make_decision` 调用点在 L1022 `try` 内、内层 L825 仅捕 `role.analyze`，异常必达外层 L1074）；发现 **0 P1 / 0 P2 / 3 P3（当轮修正）+ 1 观察（移交 Step 7）**：F-S6-P027-1 §4.1 `_data_manager = None` 锚点 L49 → 实为 **L53**、F-S6-P027-2 §4.1「`MultiConditionFilter` 无 `__init__` 覆写」不实（L153 覆写 + L167 `super().__init__(config)`，「继承安全」结论不变）、F-S6-P027-3 §7 A3「8 个 `__init__`」实为 **9 个**（grep 实证）；O-S6-P027-1 `tools/` 3 处 + `examples/` 1 处 `except Exception` 不在 RESEARCH §3 清单（口径继承 RESEARCH_p026 七单元，IMPL 变更面无越界，疑 E 类工具/示例脚本）→ 移交 CHECKLIST 确认归类
- **Step 7 CHECKLIST（作者基座 DeepSeek-V4.1-Flash，HEAD `2cf8c38`）**: [CHECKLIST_p027](CHECKLIST_p027_silent_exception_governance_phase3.md) 完稿——六组 **44 项**零预填（A `filter/` B1 5 / B `agents/` B2 10 / C C 类显形 5 / D 不变式 I1-I8 8 / E 测试与门禁 V1-V5 9 / F 治理台账 7），每项含 DoR/DoD + 证据出口 + 锚点，实测列 44 处全为 `[待 Step 9]`（RULE-1 零 ✅ 预填，机械计数复核 5+10+5+8+9+7=44）；**覆盖映射**：T1-T12 **12/12**、I1-I8 **8/8**、V1-V5 全落 E 组；**Step 8 交接 4 项**（口径一致性 22/24/711-37-117 三文档对拍 / A1-A2-A6 顺序敏感核验 / O-S6-P027-1 归类先行判定 / 三批红态留档）
- **Step 8 一致性 Review（异构基座 GLM-5.3-Flash ≠ CHECKLIST 作者 DeepSeek-V4.1-Flash，时点 HEAD `f97f27d`；Step 7 CI run `43732759944` 三 job success 先行确认）**: **pass**（[CHECKLIST_p027 §10](CHECKLIST_p027_silent_exception_governance_phase3.md)）——口径对拍 8 行全绿（22 四文档一致 / 24 三处一致 / 711-mypy37-black117 三处一致 / golden 零重录 / I1-I8 ↔ D1-D8 **8/8** / 锚点基线 `6d3e0b7` 继承一致）；**O-S6-P027-1 判定落位（CHECKLIST F6 ✅）**：`tools/` 3 处 + `examples/` 1 处读码均**非 C 类静默形态**（`benchmark.py:155` print+logger.error / `distillation_audit.py:195` logger.error+结构化 append / `ui_dashboard.py:271` tracer+raise / `run_full_backtest_fixed.py:115` print+traceback+return None），不在 RESEARCH §3 七单元口径 → **22 维持，观察关闭，不新增 U 项**；发现 **0 P1 / 0 P2 / 6 P3（当轮修正）+ 0 观察**：F-S8-P027-1 IMPL §10.2 与上节 Step 6 行「17 在治理面」算术不严谨（agents 11 已含 `:1529` 重复计入；两处同步改「17 = 计量 16 + `:1529` 零改动 1；合计 22 = 16 + 6」）、F-S8-P027-2 CHECKLIST B3 证据命令改带引号字面键 `'"failure_counts"'`、F-S8-P027-3 B10 第 6 载体限定 `GuruDataLoader.get_failure_stats()`、F-S8-P027-4 E8 改「全绿 0 failed / 0 error」（-k 子集基线数未登记）、F-S8-P027-5 A2 参数集归属澄清（前 4 归 A2、第 5 归 A3）、F-S8-P027-6 DESIGN §6 目标态 black 116→**117** → 满足进入 Step 9 条件
- **Step 9 TDD（作者基座 DeepSeek-V4.1-Flash，实施前 HEAD `6d3e0b7`）**: 三批红绿闭环——**B1** `filter/`（`BaseFilter` 三件套 + `custom.py` 4 处 + `UniverseFilter` 自备 + `build_masks` 清零）→ T1 红 `5 failed`（AttributeError）→ 绿 `5 passed`，提交 `b3f6b5e`；**B2** `agents/` 6 文件（实例计数 + 5 个 dict 出口 + `create_all_gurus` 类级计数）→ T2-T8/T11/T12 红 `15 failed, 5 passed` → 绿 `21 passed`，提交 `6259e42`（`stats.py` 出口键按 F-S9-P027-3 前置）；**B3** C 类 2 处（`calculate_half_life` / `_kpss_test` 补 `as e` + 计数 + WARNING）→ T9/T10 红 `2 failed, 21 passed` → 绿 **`24 passed`**，提交 `7dfe755`；**B4 文档回填**（IMPL §6/§11、CHECKLIST 43 处、PROGRESS、CHANGELOG、README/ARCHITECTURE 计数）
- **Step 9 门禁实测**: 全量 **711 passed**（687 + 24）/ `mypy --explicit-package-bases --check-untyped-defs core` **37 files 0 error** / `black --check core tests` **117 unchanged** / golden G1-G7 零重录（`tests/golden/` 零改动）/ `except Exception` 合计 **22**（10 代码文件 17 处含 `:1529` 零改动 1 + scripts 2 + batch 2 + cli 1）/ 零改动面 diff 空 / 零新增 `raise`
- **Step 9 顺序敏感核验**: A1 ✅ `GuruDataLoader` 计数 L55 早于 `_load_all()` L56；A2 ✅ `"failure_counts"` 字面键仅 L1152（`ResearchTeamAgent`），`BaseAgent:336` 同名方法零改动；A6 ✅ `_generate_results` def 行零变更（`run()` 三行追加出口）
- **Step 9 偏差登记**: F-S9-P027-1（T11⑥ `GuruDataLoader.get_failure_stats()` 直接返回 dict，用例引入 `nested` 标志）/ F-S9-P027-2（`industry_rotation_v2` 模块缺失，T2 以 `sys.modules` 注入替身）/ F-S9-P027-3（`stats.py` 出口键前置至 B2 以保提交绿）/ F-S9-P027-4（观察：`^def test_` 12 计数口径）——详见 [IMPL_p027 §11.5](IMPL_p027_silent_exception_governance_phase3.md)
- **Step 9 提交与 CI**: `b3f6b5e` → `6259e42` → `7dfe755` → `4974552`（B4 文档），推送 origin/master；CI run `43774985791`（B3 `7dfe755`）/ `43775385346`（B4 `4974552`）三 job（3.10 / 3.11 / 3.12）均 success
- **Step 10 ADD 审计（同基座 DeepSeek-V4.1-Flash，HEAD `4974552`；[CHECKLIST_p027 §12](CHECKLIST_p027_silent_exception_governance_phase3.md)）**: **自审 pass 99/A**——Phase 0 DESIGN 5/5（无模糊词）；Phase 1 完整性 10 载体 + 16 接入 + 6 出口 + 3 清零 + 6 零改动面全覆盖；Phase 2 保真度（插入位置先于日志/返回、唯一级别改动、生产 diff 仅 **+116/−4** 且 4 行删除全部可解释、5 既有签名零变更）；Phase 3 必要性（0 新增 `raise`、无越界文件、无顺手重构）；Phase 4 语义（清零生命周期 / 跨调用不累加 / 早退与异常靠计数区分 / 嵌套不重复 / getter 返回拷贝）
- **Step 10 E4 盲区扫描**: AST 脚本（仓库外 `%TEMP%\p027_step10_blindspot.py`）扫 **97 文件**，零可观测 except **21 项**——**本批 22 处口径内 0 项**；其中 `agents/` 8 项同类静默路径登记 **U-P027-1**（下一批候选），其余 13 项（import 降级 4 / core 3 / scripts 3 / tools 2 / factor_library 1）只登记
- **Step 10 发现分级**: **0 P0 / 0 P1 / 0 P2 / 1 P3（F-ADD-P027-1 `_create_failure_counts` 类属性无锁，当前调用点全单线程 → 登记不改）+ 3 观察（O-S10-P027-1~3）**；自审基座与作者同源 → 异构终审前提成立
- **Step 10 RULE-5 异构终审（GLM-5.3-Flash，HEAD `d381fd6`；[CHECKLIST §13](CHECKLIST_p027_silent_exception_governance_phase3.md)）**: **pass 99/A**——E1（+116/−4 逐文件复核 / 0 raise / 删除行 4 行 / 零改动面空）/ E1 门禁复跑（711 / 37 files / 117 / golden 空）/ E3 独立读码（10 载体 + 16 接入 + 6 出口 + 3 清零 + A1/A7 顺序约束 + 出口键无碰撞）逐项一致；E4 重跑 97/21 与脚本判据审查一致；F-ADD-P027-1、U-P027-1、O-S10-P027-3、Phase 0 5/5 四项裁定均维持；唯一发现 **F-R5-P027-1（P3）**：§12.8 机械校验读数漏计自身行（❌ 声明 3 实测 5、`[待 Step 9]` 声明 2 实测 3，零真实判定单元格受影响），当轮修正
- **P-027 批次关闭**（2026-11-16）：Step 1-10 全通过 + 异构终审 pass + 门禁绿 + CI 绿；唯一待办 **U-P027-1**（`agents/` 8 项同类静默路径，下一批候选）
- **下一 Step**: 无（P-027 收口；后续触发条件见 U-P027-1）

### 3.33 P-028 台账去重（T3 轻批，2026-11-16）

- **触发**: P-027 收口后待办分析发现 **U-P021-1 与 U-P024-2 重复登记**（同一事项：CI 增加 `uv lock --check`），且 U-P024-2 自身已注明「与 U-P021-1 同源」——双跟踪源会在触发时导致重复立项。
- **变更面（4 文件，纯文档 / 零代码 / 零测试）**:
  - [PROGRESS §1.4](PROGRESS.md)：L89 `U-P021-1` → 「已合并」指针（不删行，保留 RESEARCH_p021 锚点）；L109 `U-P024-1` 追加实测注记（mypy 2.1.0 / pandas 2.2.3 / numba 已装未声明）；L110 `U-P024-2` 标注「承接 U-P021-1，单一跟踪源」+ 触发条件并集；§1.4 新增本批 P-028 行
  - [RESEARCH_p021 §6](RESEARCH_p021_dependency_lock_maintenance.md)：U-P021-1 四元块首行追加「2026-11-16 并入 U-P024-2」
  - [RESEARCH_p024 §6](RESEARCH_p024_ci_gate_alignment.md)：U-P024-2 四元块首行追加「单一跟踪源，承接 U-P021-1」
  - `CHANGELOG.md`：`[Unreleased] Changed` 追加 P-028 条目
- **历史零改写**: §3.21（P-021 收口）/ §3.28（P-024 收口）保留原文；U-P021-1 行保留（历史与文档引用可达）。
- **门禁（纯文档批）**: 全量 `pytest -q` **711 passed**（E1 复跑，exit 0）；mypy **37 files 0 error** / black **117 unchanged**（零 Python 改动，引用 P-027 收口读数）。
- **结论**: 台账单一来源成立；U 表独立 pending 项 **24 → 23**（U-P021-1 转已合并，非关闭）；U-P021-2/3 与 U-P024-3/4 维持独立跟踪。

### 3.34 P-029（静默失败治理第四批 · `agents/` 8 处）Step 1 记录（2026-11-16）

- **触发**: 用户指令「执行 U-P027-1」→ 立项 P-029；U-P027-1 触发条件「发起静默失败治理第四批」成立。范围继承 [CHECKLIST_p027 §12.6](CHECKLIST_p027_silent_exception_governance_phase3.md) 的 8 项 E4 扫描结果。
- **E2 复现（8/8，探针 `%TEMP%\p029_probe.py`，基线 HEAD `310998d`）**: S1-S3 `prepare_factors` 三个 bare except → 三份缓存全部 `None` 且 0 条错误日志（仅 2 条管道初始化日志）；S4 `get_performance_summary` → `team_report` 键缺失且 `failure_counts={}`；S5 `_generate_orders` → 目标持仓为空、0 日志；S6 `_execute_next_day_orders` / S7 `_process_pending_orders` → 静默 `return`、队列保留、0 日志；S8 `MeanVarianceAllocator.allocate` → `LinAlgError` 走 pinv、无计数器、0 日志。
- **分类**: **B 7**（S1-S7）+ **待裁决 1**（S8：注释为载体但运行期不可见，建议判 B，R-P029-1）+ **观察 1**（S3b：`_init_research_team` L928 条件不满足时静默不建轮动分析器，U-P029-1 交 Step 3 裁决）。
- **文档**: [RESEARCH_p029](RESEARCH_p029_silent_exception_governance_phase4.md) 完稿（§3 八处清单 / §4 分类 / §5 E2 原文 / §6 复用面 / §7 方案矩阵 M-A + 8 个键名草案 + 低效排除 / §8 风险四元块 / §9 负向发现 / §10 下一 Step）；§1.4 新增 P-029 行、U-P027-1 转 in-progress。
- **约束**: 零 fail-fast、零返回值语义变更、零既有文案改写；`except Exception` 合计仍 **22**（8 处均非 `except Exception`）。
- **提交与 CI**: 提交 `9422a42`（2 文件 +193/−1，docs-only）→ CI run `43787578197` **三 job success**（3.10 / 3.11 / 3.12）。
- **下一 Step**: **Step 2 独立 Review（异构基座）**——本文件作者基座 DeepSeek-V4.1-Flash，须由非作者基座复核（P-027 先例 GLM-5.3-Flash）；重点：8 处行号与异常类型重放、E2 探针重跑、S8 分类裁决（R-P029-1）、S3b 纳入裁决（U-P029-1）、`agents/` 同型站点 E4 复扫。

### 3.34.1 P-029 Step 2 异构 Review 记录（2026-11-16）

- **基座**: GLM-5.3-Flash（≠ RESEARCH 作者 DeepSeek-V4.1-Flash），基线 HEAD `eeec92b`；记录见 [RESEARCH_p029 §11](RESEARCH_p029_silent_exception_governance_phase4.md)。
- **E1 重放（8/8 一致）**: bare ×4（L971/981/991/1158）、窄类型 ×3（L330/390/452）、`LinAlgError` ×1（L628），行号与异常类型全部落在 §3 声明区间；S3b L928 条件后直接 `try`、无 `else`。
- **E2 重跑**: 探针 7 行输出与 §5 **逐字一致**；日志归因复核确认 2 条日志出自管道/合成器构造器（`try` 之前），与异常无关。
- **E4 复扫**: 独立重写 AST 脚本（`%TEMP%\p029_rescan.py`）——`agents/` 22 处理器中零可观测 **9 处** = 8 项待治理逐一命中 + `research_team_v2.py:27`（既有 import 降级分类）→ **无遗漏同型站点，口径封闭**。
- **裁决**: R-P029-1 **维持 S8 判 B**（pinv 改变数值路径，属 F-D3-P025-1 同型静默数值降级；注释说明 why 非 whether）；U-P029-1 **纳入 S3b 但形态修正**——计量键 `rotation_analyzer_skipped`（`else` 分支 1 行），不加 warning（可选数据缺失属合法形态，防刷屏）→ **F-S2-P029-1（P3）当轮回写 §8**；R-P029-2/3 维持。
- **分级**: 0 P1 / 0 P2 / **1 P3（当轮已修）** + 2 观察（O-S2-P029-1 import 降级维持既有裁决 / O-S2-P029-2 S8 键名形态统一移交 Step 3）。
- **Step 3 定稿口径**: **9 计量 / 3 文件 / 零新增日志**（8 站点 + S3b 跳过键）；新增载体仅 `MeanVarianceAllocator`（实例级三件套）；`except Exception` 合计恒 **22**。
- **提交与 CI**: 提交 `7fc094b`（2 文件 +70/−4，docs-only）→ CI run `43788645756` **三 job success**（3.10 / 3.11 / 3.12）。

### 3.34.2 P-029 Step 3 DESIGN 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash，基线 HEAD `7045001`；[DESIGN_p029](DESIGN_p029_silent_exception_governance_phase4.md) 完稿（§1 D1-D7 / §2 映射 / §3 决策详述 / §4 实现规格 / §5 I1-I8 / §6 V1-V5 / §7 R-P029-4~7 / §8 B1-B3 回退点 / §9 设计期发现 / §10 下一 Step）。
- **口径**: **9 计量 / 3 文件 / 0 新增日志 / 0 新增 raise**——D1 S1-S3（`price_cache` / `industry_cache` / `mktcap_cache`）/ D2 S3b（`rotation_analyzer_skipped`，`else` 挂 `if`）/ D3 S4（`performance_summary_team_report`）/ D4 S5-S7（`orders_missing_price` / `next_day_open_price` / `pending_open_price`）/ D5 S8（`pinv_fallback` + 新建实例三件套，M-A 不下沉 `BaseAllocator`）。
- **出口**: S1-S4 → 既有 `get_performance_summary` 的 `failure_counts`（零改动）；S5-S7 → 既有 `StrategyEngine.run()`（零改动）；S8 → 新增 `get_failure_stats()`（1 getter）。
- **不变式**: I1 `except Exception` 恒 22 / I2 零 raise / I3 返回值语义零变更 / I4 零改动面九面 / I5 既有签名零变更 / **I6 零新增日志 + 既有文案逐字** / I7 golden 零重录 / I8 目标 **722 passed / 81 文件 / black 118 / mypy 37**。
- **测试**: 7 函数 / 11 实例（V1 3 + V2 1 + V3 1 + V4 2 + V5 2 + V6 1 + V7 1），全部 `monkeypatch`，禁 mock 库；红态预期全失败。
- **设计期核验**: `rotation_analyzer` 于 L881 初始化为 `None`（D2 不新增赋值）；`MeanVarianceAllocator` 无子类（R-P029-5 成立）；`BaseAllocator` 无 `__init__`（M-A 理由实证）；S4 出口已在 P-027 就绪（零出口改动）。
- **提交与 CI**: 提交 `0afcfec`（2 文件 +275/−1，docs-only）→ CI run `43790175885` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.3 P-029 Step 4 异构 Review 记录（2026-11-16）

- **基座**: GLM-5.3-Flash（≠ DESIGN 作者 DeepSeek-V4.1-Flash），基线 HEAD `f802bbe`（代码与 `0afcfec` 一致，仅 docs）；记录见 [DESIGN_p029 §11](DESIGN_p029_silent_exception_governance_phase4.md)。
- **E1 锚点核验（9/9 命中）**: S1-S3 L971/981/991 bare except + `pass`；S3b L928-936（`if` 直下 `try`，无 `else`）；S4 L1154-1159 bare except；S5-S7 L330/390/452 窄类型；S8 L625-630 `LinAlgError`→pinv。9 键名与 P-027 既有键零冲突；`get_failure_stats` 在 `strategy_allocator.py` 无同名；载体三件套已存在于 `ResearchTeamAgent`（L882/L891/L895）与 `StrategyEngine`（L111/L115/L119）。
- **E2 基线实测（I8 四元对拍）**: pytest collected **711** / tests/ 全 .py **80**（77 test + 3 `_` 辅助）/ black **117 unchanged**（= core 37 + tests 80，口径自洽）/ mypy **37 files 0** → 目标 722 / 81 / 118 / 37 算术全成立。
- **E4 独立扫描**（自写 `%TEMP%\p029_step4_scan.py`，不复用作者脚本）: `agents/` handlers=22 / **silent=9**（8 站点 + `research_team_v2.py:27` import 降级）——无遗漏、无新增；`except Exception` 41 文件 = **22**（I1 成立）；`BaseAllocator` 5 子类均有自有 `__init__`、基类无 `__init__`（M-A 实证）。
- **五项裁决全 pass**: 锚点键名 / D2 `else` 挂 `if`（误挂 `try` 的 `else` 会在成功时误计）/ M-A 维持（M-B 需改 6 类 + 漏 super 风险）/ I8 四计数 / 零新增日志裁定（可选数据缺失 warning 将刷屏，与 R-P029-4 同源）。
- **分级**: 0 P1 / 0 P2 / **3 P3（当轮回写 DESIGN）**——F-S4-P029-1 S4 出口同调滞后（L1152 快照先于 try/except，V5 对 S4 同调不成立 → D3 增 L1152 下移微改，§2/D6/§4.1/V3/§9.1 同步）/ F-S4-P029-2 V1 触发面（缺失文件不进 except，须用存在但损坏的 pkl → §4.2 V1 补注记）/ F-S4-P029-3 静默面清点（§1「零改动 0 处」→「1 处」，`research_team_v2.py:25-28` import 降级下游经 L914→L843 可观测）；2 观察——O-S4-P029-1 `allocate` L633-637 非异常等权回退（「非异常静默回退」判据扩展候选）/ O-S4-P029-2 I8「81 文件」口径注记。
- **提交与 CI**: 提交 `ce5911c`（2 文件 +97/−12，docs-only）→ CI run `43792545570` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.4 P-029 Step 5 IMPL 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= DESIGN 作者，Step 5 允许；Step 6 须异构），基线 HEAD `23132cb`（代码与 `7045001` 一致）；[IMPL_p029](IMPL_p029_silent_exception_governance_phase4.md) 完稿（§1 范围五前提 / §2 B1-B4 拆解 / §3 实施顺序 / §4 逐锚点变更规格 / §5 测试 7 函数 11 实例 + §5.1 注入实证 / §6 门禁口径 / §7 A1-A7 + F-I-P029-1 / §8 回退点 / §9 下一 Step）。
- **精确变更面**: `agent_framework.py` **净 +2**（S1-S3 与 S4 均为 `pass` → 计量行，净 0；S3b `else` +2；L1152 位移净 0；**变更 7 行**）/ `multi_strategy_engine.py` **净 +3**（三处 except 首行插入）/ `strategy_allocator.py` **净 ≈+10**（计数器 1 + `_record_failure` 3 + `get_failure_stats` 3 + except 1 + 2 空行）+ 新测试文件（≈260 行）。
- **§5.1 注入路径实证**（探针 `%TEMP%\p029_step5_probe.py`，改前代码，7 组全通）: V1 `prepare_factors` 在 `FactorPipeline`/`FactorCombiner` 模块级替身 + 损坏 pkl 下正常进入 except（三缓存 `None`）；V2 `sys.modules` 双模块注入后 `_init_research_team(None)` 正常返回；**V3 红态 `summary["failure_counts"] == {}` 直接实证 F-S4-P029-1（L1152 快照先于 except）**；V4/V5 注入后队列语义不变；V6 无 getter（红态 `AttributeError`）、正常/pinv 权重均归一；V7 正常路径基线通过。
- **实施注意项**: A1 `else` 缩进对齐 `if`（AST 校验归属）/ A2 V2 须先置 `_research_team_available=True` / A3 bare except 零改写（I1 恒 22）/ A4 S5 双参数 / A5 测试替身面 / A6 `caplog.clear()` 规避构造期 2 条 warning / A7 V7 no-op 日处理固定无失败路径。
- **实施期发现**: F-I-P029-1（P3）DESIGN §4.1「agent_framework ≈9 新增行」实为「变更 7 行 / 净 +2」——本文件已按净增标注，Step 9 以 `git diff --numstat` 回填；O-I-P029-1（观察）`strategy_allocator` 估算 ≈12 vs 实测 ≈10（空行余量）。
- **I1 复核命令已实证**: AST 十文件扫描输出 **22**（命令写入 IMPL §6，可独立复跑）。
- **提交与 CI**: 提交 `e6daa05`（2 文件 +464/−1，docs-only）→ CI run `43817469869` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.5 P-029 Step 6 独立 Review 记录（2026-11-16）

- **基座**: GLM-5.3-Flash（≠ IMPL 作者 DeepSeek-V4.1-Flash），基线 HEAD `50f3a01`（代码与 `23132cb` 一致，仅 docs）；记录见 [IMPL_p029 §10](IMPL_p029_silent_exception_governance_phase4.md)。
- **E1 三方锚点对拍（IMPL §4 ↔ 代码 ↔ DESIGN §4.1，3 文件全命中）**: agent_framework 5/5（载体 L882/L891-893/L895-897 + S1-S3/S3b/S4 锚点 + L336 禁区）；multi_strategy_engine 6/6（grep 重放全文件 try/except 恰 6 组 8 处，S5-S7 落位精确）；strategy_allocator 5/5（`BaseAllocator` 无 `__init__` / S8 L625-630 / 注册表 L775 / `get_failure_stats` 无同名）。9 键名逐字一致。
- **E2 重放与独立复核**: 作者探针 `%TEMP%\p029_step5_probe.py` 复跑 7 组读数**逐字一致**；I1 AST 独立复跑 = **22**；`MultiStrategyEngine` class 实测 **L502**（IMPL §4.2 旧写 L487 为 P-027 实施前旧号）；P-027 回归面核验——test_p027 T11 ① 断言 `payload["failure_counts"]` 为 dict，L1152 下移后键恒存在（`fund_manager is None` 亦写入），**T11 不受影响**。
- **E3 测试规格推演（V1-V7 逐项）**: 全部 ✅——V1 模块级 patch 可达 + 替身签名匹配；V2 = P-027 T2 同范式（`industry_rotation_v2` 仓库不可导入，fake 注入必要）；V5 S6 需预置 `_next_day_orders`（L385-386 守卫）；V6 `np.linalg.inv` 单参匹配 + 真实 `StrategyEvaluator` 正常路径不触 `LinAlgError`；V7 `_generate_results` 可用（P-027 T4 同路径已绿）。
- **A1-A7**: 7/7 实证成立。
- **分级**: 0 P1 / 0 P2 / **5 P3（当轮修正）**——F-S6-P029-1 V1 损坏 pkl 未限定 per-case（三例互串破坏 `{key: 1}` 精确断言 → §5 V1 回写：price 例不写 pkl / industry 例仅 industry.pkl / mktcap 例仅 mktcap.pkl）/ F-S6-P029-2 §4.4 `import pickle` 未使用（删除）/ F-S6-P029-3 `MultiStrategyEngine` L487→L502（行号漂移更正）/ F-S6-P029-4 DESIGN §6 契约 V1-V5 与测试 V1-V7 ID 空间重叠（DESIGN §6 补注记，Step 7 以测试 V1-V7 为准）/ F-S6-P029-5 B4 回填目标 §10→§11（§10 由本 Review 占用，P-027 先例）；0 新观察。
- **提交与 CI**: 提交 `9614ba4`（3 文件 +79/−8，docs-only）→ CI run `43819626058` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.6 P-029 Step 7 CHECKLIST 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（与 RESEARCH/DESIGN/IMPL 同源；Step 8 须异构），基线 HEAD `285d952`；[CHECKLIST_p029](CHECKLIST_p029_silent_exception_governance_phase4.md) 完稿（六组 **38 项** / 每项 DoR-DoD + 证据出口 / §7 预填检查 / §8 Step 8 交接 5 项 / §9 签字表）。
- **分组**: A 6（`agent_framework.py` 5 计量 + bare 零改写）/ B 4（`multi_strategy_engine.py` 3 计量 + 出口复用）/ C 5（`strategy_allocator.py` 三件套 + S8 + 拷贝语义 + 正常零计数 + M-A 边界）/ D 8（I1-I8）/ E 9（V1-V7 覆盖 + 红态纪律 + 11/722/mypy/black/零 mock/回归/CI）/ F 6（四文档/PROGRESS/CHANGELOG/README+ARCH 计数/未决与回退/提交链）。
- **RULE-1 零预填（机械自检）**: 验收项 **38**（ID 去重 38/38）、实测列 `[待 Step 9]` **38 处**、行内 ✅ **0 处**；全文 `[待 Step 9]` 计数 40 = 38 验收 + 2 合法字面引用（文档头规则行 + §7 本行）。
- **覆盖映射**: 测试用例 V1-V7 **11/11 实例**全覆盖（A1-A3=V1 3 / A4=V2 / A5=V3 / B1=V4 2 / B2+B3=V5 2 / C2+C3=V6 / C4=V7）；不变式 I1-I8 **8/8**（D1-D8）；设计决策 D1-D7 全落点。
- **基线/目标**: 基线 **711 / 80 / 117 / 37 / I1 22** → 目标 **722 passed / 81 文件 / 118 / 37 / 22**；F4 已实测 README **4 处**（L7 badge / L99 / L278 / L427 含「80 files」）+ ARCHITECTURE L3。
- **Step 8 交接 5 项**: ① 四处口径一致性（9 计量 / 11 实例 / 722-81-118-37 / 零改动 1 处）；② F-S6-P029-4 的契约 V1-V5 vs 测试 V1-V7 两套 ID 复核；③ Step 9 顺序敏感三项（`else` 挂 `if` / V2 先置 `_research_team_available` / bare 零改写）；④ 红态留档须标注 V4 合法参数与 V7 engine 侧「红态即通过」豁免；⑤ 实施后行号漂移登记。
- **提交与 CI**: 提交 `2a67a59`（2 文件 +153/−1，docs-only）→ CI run `43820570395` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.7 P-029 Step 8 一致性 Review 记录（2026-11-16）

- **基座**: GLM-5.3-Flash（≠ Step 7 作者 DeepSeek-V4.1-Flash），基线 HEAD `b2014aa`；记录见 [CHECKLIST_p029 §10](CHECKLIST_p029_silent_exception_governance_phase4.md)。
- **机械校验五项（独立脚本 `%TEMP%\p029_step8_check.py`，全过）**: ① 四文档互链 9 条 **0 broken**；② ID 闭环 **38/38**（A 6 / B 4 / C 5 / D 8 / E 9 / F 6 六组序列全连续）；③ 计数 38 与 §7 声称一致；④ 零预填——行内 ✅ **0**、`[待 Step 9]` Step 7 时点 40 = 38 + 2 合规（Step 8 记录自身引入第 3 处字面引用 → 现 41 = 38 + 3，已在 §10.1 注明）；⑤ 角色引用链完整（CHECKLIST 签字表 Step 8 行已补 GLM）。
- **四处口径对拍（全一致）**: 9 计量 / 3 文件（RESEARCH §11 L237 定稿 ← §1/§4 分类推导；DESIGN §1 ×4 / IMPL §2 ×5 / CHECKLIST 标题+A5+B3+C1）；11 实例（DESIGN §4.2 / IMPL §5 / CHECKLIST E1+§7）；722-81-118-37（DESIGN I8 / IMPL §6 / CHECKLIST 头部+D8+E4-E6）；零改动 1 处（DESIGN §1 / IMPL §2 / CHECKLIST §8.1）+ I1=22 四处。
- **F-S6-P029-4 复核**: CHECKLIST 锚点列 V 编号全部为测试用例编号；DESIGN §6 契约→测试映射覆盖完整，**无混用**。
- **对齐矩阵**: 八站点→D1-D7→IMPL §4.1-4.3→CHECKLIST A/B/C 组 + I1-I8→D1-D8 + R/U/O 项→F5，**零遗留落点**。
- **E8 可执行性抽查**: `-k "agent or strategy_engine or strategy_alloc or portfolio or pending or p027 or p026"` 实测 **83/711 collected**——七关键词全命中。
- **分级**: 0 P1 / 0 P2 / **1 P3（当轮修正）**——F-S8-P029-1 **A ID 双套**（CHECKLIST 验收项 A1-A6 与 IMPL §7 注意项 A1-A7 同名异义）→ 4 处行内锚点 + B 组 DoR 统一加 `IMPL§7-` 前缀 + A 组 DoR 补 ID 空间注记 + §8.3 统一；1 观察 O-S8-P029-1（RESEARCH 9 计量口径落 §11 推导链 + `research_team_v2.py` 粒度引用 `:27` vs `:25-28` 并存，登记不改）。
- **提交与 CI**: 提交 `1f2f7b4`（2 文件 +89/−9，docs-only）→ CI run `43822155305` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.8 P-029 Step 9 TDD 实施记录（2026-11-16）

- **执行基座**: DeepSeek-V4.1-Flash（与上游同源，Step 9 允许），基线 HEAD `2080784`；记录见 [IMPL_p029 §11](IMPL_p029_silent_exception_governance_phase4.md) + [CHECKLIST_p029](CHECKLIST_p029_silent_exception_governance_phase4.md)。
- **三批红绿（逐批取证）**: B1 `e86b09d`——红 `5 failed`（V1 三参数 / V2 / V3）→ 绿 `5 passed`；B2 `7cf6718`——红 `3 failed, 6 passed`（V4 异常 + V5 双参数；V4 合法参数与 B1 合法基线豁免）→ 绿 `9 passed`；B3 `58954bd`——红 `2 failed, 9 passed`（`AttributeError: get_failure_stats`，V7 engine 侧豁免）→ 绿 **`11 passed`**。
- **代码变更（3 文件）**: `agent_framework.py` **+7/−5（净 +2）**——S1-S3 三处 `pass` → 计量（bare 保持）、S3b `else` 挂 `If`（AST 实证 `If L928 orelse=['Expr']`、无 `Try.orelse`）、S4 计量 + `failure_counts` 快照下移；`multi_strategy_engine.py` **+3/−0**——S5/S6/S7 except 首行插入；`strategy_allocator.py` **+10/−0**——`MeanVarianceAllocator` 三件套 + `pinv_fallback`。
- **门禁终态**: pytest **722 passed**（711 + 11，172 warnings）/ 测试文件 **81** / black **118 unchanged** / mypy **37 files 0 error** / golden **13 passed 零重录** / I1 **22** / I2 **0** / I5 `^-\s*def ` **0**（`get_performance_summary` 仍 2 处）/ I6 `logger.` 行 **0 增 0 删** / 零改动面九面 diff 空 / 回归子集 **84 passed**。
- **实施期发现**: F-S9-P029-1（P3）新增测试文件首版未过 black（格式化后复检 118 unchanged）；F-S9-P029-2（观察）black 调整 `numpy` 导入位序。F-I-P029-1（净 +2 / 变更 7）与 O-I-P029-1（≈+10）**假设验证闭环**。
- **提交与 CI**: 代码三批 `e86b09d` / `7cf6718` / `58954bd` → CI run `43824569283` success；B4 文档 `596e325`（6 文件 +120/−60）→ CI run `43825106609` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.34.9 P-029 Step 10 ADD 审计 + RULE-5 异构终审记录（2026-11-16）

- **基座**: **GLM-5.3-Flash**（≠ 四文档作者 DeepSeek-V4.1-Flash）——**RULE-5 异构条件天然成立，ADD 审计与异构终审合并为一轮**（区别于 P-027 的「同源自审 + 异基座终审」两段式）；审计对象区间 `2080784..e8578c2`（5 提交：`e86b09d`/`7cf6718`/`58954bd` 三批代码 + `596e325`/`e8578c2` 两批文档），记录见 [CHECKLIST_p029 §11](CHECKLIST_p029_silent_exception_governance_phase4.md)。
- **Phase 0-4**: Phase 0 spec 质量门 **5/5 = Tier A**；Phase 1 完整性（10 文件 **+398/−65** = 3 代码 + 1 测试 + 6 文档；9 计量站点引号键名逐一命中 `agent_framework` L938/974/984/994/1160 + `multi_strategy_engine` L331/392/455 + `strategy_allocator` L638，P-027 遗留 5 处零混淆；九面零改动零命中）；Phase 2 保真度（S1-S8 七锚点独立读码全 pass——4 处 bare `except:` 行零变更、`^-\s*def ` = 0、注释 L639 逐字、快照下移 L1162 同调）；Phase 3 必要性（生产面 raise = **0**、logger 行 **0 增 0 删**、无越界文件、无顺手重构）；Phase 4 语义（出口同调 / V4 双参数只计异常 / getter 拷贝 / 正常路径零计数 / M-A 边界 5 子类继承谱系零污染）。
- **E1-E5 门禁独立复跑**: pytest **722 passed**（73.87s）/ mypy **37 files 0 error** / black **118 unchanged** / golden **13 passed 零重录** / I1 AST **22** / 测试文件 **81**。
- **E4 盲区复扫**（`%TEMP%\p029_step4_scan.py`）: `agents/` **silent 9 → 1**——8 处计量站点全部转为可观测（body 含 `_record_failure`），唯一残留 `research_team_v2.py:27` import 降级（登记零改动点）；S4 出口顺序 L1159→L1160→L1162→L1163 同调实证。
- **发现分级**: **0 P0 / 0 P1 / 0 P2 / 1 P3（当轮已修）**——**F-R5-P029-1（P3）** CHECKLIST D2 实测列初版「测试辅助无 raise」表述失实（全区间 diff 实测测试注入辅助含 **5 处** raise：V2/V3/V4/V6 异常探针；生产面 = 0 成立），D2 实测列当轮改写并留痕；**2 观察**（O-S10-P029-1 残留静默点属显式设计 / O-S10-P029-2 U-P029-2 维持 pending 待独立批次）。
- **结论**: **pass（99/A）**——**P-029 批次关闭**（Step 1-10 全通过 + 异构终审 pass + 门禁绿 + CI 绿）。
- **提交与 CI**: 提交 `1c68f5f`（2 文件 +107/−4，docs-only）→ CI run `43827468599` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。
- **交付物**: 批次总结报告 [SUMMARY_p029](SUMMARY_p029_silent_exception_governance_phase4.md)（309 行 / §1-§10 全景：治理谱系、9 站点表、红绿与门禁、12 项 P3 台账、提交链、边界遗留）提交 `83a27aa` → CI run `43832206129` **success**。

### 3.35 P-030 台账收口（T3 轻批，2026-11-16）

- **触发**: P-029 关闭后待办分析发现两处台账失真——① **U-P027-1 仍标 `in-progress`**（P-029 已承接并关闭），会让后续待办分析把已完成项当成在办；② **U-P029-2 未在 §1.4 建行**，只散落在 P-029 行与 CHECKLIST，会漏跟踪。
- **变更面（2 文件，纯文档 / 零代码 / 零测试）**:
  - [PROGRESS §1.4](PROGRESS.md)：U-P027-1 → **done**（P-029 承接：9 计量 / `agents/` silent 9→1 / 终审 99/A）；新增 **U-P029-2** 行（`StrategyEngine` 次日订单簿时序语义，pending P3）；新增本批 P-030 行。
  - [PROGRESS §3.34.9](PROGRESS.md)：补批次总结报告交付物（`83a27aa` → CI `43832206129`）。
  - [CHANGELOG](CHANGELOG.md)：`[Unreleased] Changed` 追加 P-030 条目。
- **历史零改写**: §3.34（P-029 Step 1 记录）中「U-P027-1 转 in-progress」保留原文（当时事实）。
- **门禁（纯文档批）**: 全量 `pytest -q` **722 passed** / mypy **37 files 0 error** / black **118 unchanged**（零 Python 改动，与 P-029 终态持平）。
- **结论**: 台账恢复单一事实源——P-029 的承接链（U-P027-1 → P-029 → done）与新增未决项（U-P029-2）各自可追；U 表 pending **22 → 23**（U-P029-2 新增，U-P027-1 由 in-progress 转 done）。

### 3.36 P-031（StrategyEngine 订单簿与估值时序）Step 1 记录（2026-11-16）

- **触发**: U-P029-2（P-029 登记「`_next_day_orders` 无过期 / 无再平衡撤销 / 无卖量夹紧」）；P-030 待办分析核出 P-014 三层防线未下沉 `agents/`；用户 2026-11-16 裁决「立项 P-031 全量」。
- **探针（3 脚本，仓库外 `%TEMP%`）**: `p031_step1_probe.py`（S1 信号剔除 / S2 买单重复 / S3 卖单重复）、`probe2.py`（S0 最小换手复现 / C1 退出单 / C2 超卖）、`probe3.py`（R1 NAV 根因追踪 / R2 超卖账目）。
- **四项实证**:
  - **R2（P1）退出单缺失**：持仓 1000 股、target_weights 仅含他股 → 卖出单 **0** 张；默认 `optimizer=equal_weight`（只返回入选标的）即触发。
  - **R4（P1）超卖虚增现金**：100 股 + 3 张各 100 股卖单 → 3 笔成交、持仓静默钳制 0、现金 `9,999,000 → 10,002,000`（应 +1,000）、NAV 虚增 2,000。
  - **R1（P2）自激换手**：1 股 / 常量价 / 恒定 100% 目标 / 10 日 → **9 笔**（应 1 笔）；根因读数 `cash=0 / mkt_val=0 / NAV_used=0`（买入日再平衡，`market_value` 待日终才写）。
  - **R3（P2）失败单重复累积**：开盘价缺失 6 日 → 队列 **7 张**同向买单，恢复日集中成交 **7,000,000 股**（7× 目标）。
  - **O1（观察）**: `update_market_values` 仅更新 `quantity > 0`，`direction="both"` 空头市值恒 0。
- **负向发现（已排除）**: V2 不受影响——`engine_v2` 已用 `compute_portfolio_value` + `build_target_positions`（含调出清仓项）且在再平衡前撤销在途单；`G1.json` 在 `daily` 下仅 **4 笔**（买入 2 + 末日清仓 2）、NAV 恒 10,000,000，反证 V2 估值路径正确。
- **文档**: [RESEARCH_p031](RESEARCH_p031_strategy_engine_order_accounting.md)（§3 四项缺陷 + 代码位置 / §4 复现矩阵 / §5 探针读数 / §7 方案矩阵 M-A/M-B/M-C 选 **M-A** 对齐 V2 语义 / §8 风险四元块 / §9 负向发现 / §10 Step 2 复核重点）；§1.4 新增 P-031 行（P1）、U-P029-2 转 in-progress。
- **下一 Step**: **Step 2 独立 Review（异构基座）**——重点：四组读数重放、C1/C2 组件探针等价性、M-A 的 `value_buffer=0.985` 口径漂移、O1 是否升格、short/both 方向的同形影响。
- **提交与 CI**: 提交 `a97ba1b`（2 文件 +253/−2，docs-only）→ CI run `43846628720` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）；回填 `fae43ce` → CI `43847032840` **success**。

### 3.36.1 P-031 Step 2 异构 Review 记录（2026-11-16）

- **基座**: GLM-5.3-Flash（≠ RESEARCH 作者 DeepSeek-V4.1-Flash），复审对象 `a97ba1b`，复审时点 HEAD `fae43ce`；记录见 [RESEARCH_p031 §11](RESEARCH_p031_strategy_engine_order_accounting.md)。
- **E1 代码锚点重放**: 十项全一致（`_generate_orders` 遍历面 / EqualWeightOptimizer 输出 / tracker 现金先入账 / BUY 不维护 market_value / 盯市只更新多头 / 默认配置 / `_next_day_orders` 生命周期 / 测试盲区 grep 0 命中）；本基座补证 **executor 无持仓校验**（[execution.py](../core/execution.py) 仅价格检查，SELL 无持仓照常成交）与 **README L310-316 示例调用不存在的 `register_agent` API**（幻觉残留，观察）。
- **E2 探针重放**: 三脚本重跑，六组读数逐字一致（S0 9 笔 / C1 卖出单 0 / C2 cash +3,000 / R1 `NAV_used=0` / S2 7 张→7,000,000 股 / S1 污染声明成立）；S3 作者运行被截断、本基座完整跑通（期末 1,553,200 股，与机制一致）。
- **E3 独立探针（复审基座自编 `p031_step2_review_probe.py`）**: **N1**——中性策略 8 日空头腿 SELL 成交 7 笔、期末持仓 0 股、cash 10M → **90M**、NAV **+1,212.5%** 幻影收益 → R4 在 `direction="both"` 下**常态触发**；**N2**——`build_target_positions` 对负权重抛 `ValueError` → **M-A 的 B1 直用方案与中性策略不兼容**。
- **E4 负向发现复核**: §9 四项全部成立（V2 估值路径读码 / G1 4 笔 NAV 恒定 / P-014 防线 / golden 不涉及）。
- **五项复核重点裁决**: 读数一致 ✓；C1/C2 组件探针**等价** ✓；`value_buffer=0.985` 可接受须显式化（次级，负权重才是主要口径问题）；O1 **维持观察**（N1 实证负持仓前提不可达，真问题是幻影现金）；short/both 同形——R2 成立、R4 升级常态，`direction="short"` 语义歧义登记观察。
- **发现分级**: **0 P0 / 0 P1 / 2 P2（当轮回写）/ 0 P3 + 3 观察**——F-S2-P031-1（M-A 负权重不兼容，回写 §7）/ F-S2-P031-2（R4 影响面失实：中性常态触发，回写 §0/§3/§4）；O-S2-P031-1（short 语义歧义）/ O-S2-P031-2（S3 截断留档）/ O-S2-P031-3（README 幻觉示例，候选 T3）。
- **结论**: **Step 2 pass**。下一 **Step 3 DESIGN** 必须先裁决：① 多头/中性路径拆分与空头腿账目语义；② R4 修复位置（执行侧夹紧 vs `core/tracker.py` 现金守卫——V2 共用 tracker，须保 golden 零重录）；③ `value_buffer=0.985` 是否沿用；④ O1/short 语义澄清是否并入。
- **提交与 CI**: 提交 `ef5438e`（2 文件 +98/−4，docs-only）→ CI run `43848605214` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）；回填 `bf4a71b` → CI `43848935480` **success**。

### 3.36.2 P-031 Step 3 DESIGN 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= RESEARCH 作者，Step 3 允许；Step 4 须异构），基线 HEAD `bf4a71b`；[DESIGN_p031](DESIGN_p031_strategy_engine_order_accounting.md) 完稿（D1-D7 / I1-I8 / V1-V6 / R-P031-1~4 / U-P031-1~3 / O-P031-1~3 / B1-B5 回退点）。
- **四项必答裁决**:
  1. **中性账目（F-S2-P031-1）**：比较四案后选 **C——空头腿显式禁用**（`_execute_neutral_rebalance` 只合并多头腿 + `neutral_short_leg_skipped` 计数 + `__init__` 一条 warning + `_generate_results().additional_info.neutral_short_leg="unsupported"`）。拒绝完整做空（需改 `core/tracker.py`/`execution.py`，波及 golden）与 fail-fast（会连带打断 `MultiStrategyEngine` 的 long/short 两腿）；如实披露「中性退化为多头单边」，登记 U-P031-1。
  2. **R4 修复位置**：选**执行侧夹紧**（`_execute_next_day_orders` SELL 前 `qty=min(order.quantity, max(held,0))`，0 则 `oversell_blocked`、部分则 `oversell_trimmed` 重建订单）；**`core/tracker.py` 零改动**（被 V2/V3/golden 共用，现金语义变更风险不可控），登记 O-P031-1。
  3. **`value_buffer=0.985`**：**采纳**（对齐 V2 单一语义；买入量降 1.5% 属可解释口径统一）；`round_lot` 改为跟随 `base_cfg.optimizer.round_lot`（默认 True，行为一致）；风险登记 R-P031-1。
  4. **O1 / short 语义**：**不并入**——O1 前提不可达（N1 证实负持仓恒 0，真病是幻影现金），`direction="short"` 属产品定义未定，分别登记 O-P031-1 / U-P031-3。
- **关键设计约束**：`_execute_next_day_orders` 存在**双调用路径**（`_process_trading_day` 与多策略自建循环 L726-740 / L84x）→ 撤销/过期/夹紧必须落在**被调函数内部**（F-D3-P031-1）；`additional_info` 写进 `_generate_results()` 而非 `run()`（多策略循环直接调前者，L786 / L928）。
- **批量切分**: B1 中性禁用（前置，保非负权重前提）→ B2 目标持仓（`compute_portfolio_value` + `build_target_positions`，修 R1+R2）→ B3 卖量夹紧（R4）→ B4 撤销+过期（R3）→ B5 门禁与文档；B1 必须先于 B2，B3/B4 独立。
- **不变式/契约**: I1-I8（清仓单必生成 / 现金守恒 / NAV 价格重算 / 在途单有界 / 签名零变更 / core+golden 零改动 / 中性显式 / 门禁）+ V1-V6 六用例（V6 正常路径回归保护）。
- **设计期发现**: F-D3-P031-1（双调用路径，P3，已内化为 D4/D6）；F-D3-P031-2（`run()` 末尾 `_next_day_orders` 残单不清理，观察）；F-D3-P031-3（`MultiStrategyEngine` L918 直写 `tracker.cash`，观察 O-P031-2）。
- **下一 Step**: **Step 4 独立 Review（异构基座）**——重点：D2 最小诚实解权衡 / D3 拒绝改 tracker 的理由需实证 / 0.985 与 round_lot 口径变更披露 / 撤销范围与半衰期适用性 / B1→B2 顺序 / 5 个新计数键命名口径。
- **提交与 CI**: 提交 `af198bc`（2 文件 +288/−2，docs-only）→ CI run `43849761573` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.36.3 P-031 Step 4 异构 Review 记录（2026-11-16）

- **复审基座**: GLM-5.3-Flash（≠ DESIGN 作者 DeepSeek-V4.1-Flash，RULE-5 合规）；复审对象 `af198bc` 提交版，复审时点 HEAD `d0ae37b`。
- **E1 机械复核五锚点**: ① `_process_pending_orders`（agents L442-483）无卖量夹紧且为**默认主路径**（config L375）——D3 盲区；② 多策略循环 L751/L882 调 `_execute_rebalance` **无 try**——D1 的 `ValueError` 会杀死整个回测；③ `adjustment_type` 默认 forward（config L355）vs V2 raw——价格基准既有差异；④ `cancel_orders`/`mark_expired` 存在（pending.py L437/L404）——D4 双载体前提成立；⑤ D6 表「5 键」与 D1 新键未同步。
- **E2 独立探针两项**（`p031_step4_review_probe.py`，%TEMP%）: **Q1** queue 路径 3 张 SELL → 3 笔全成交、cash 9,999,000→10,002,000（**虚增 2,000**）、`oversell_*` 计数 0——默认主路径 R4 仍可达；**Q2** `cancel_orders(stock, date)`/`mark_expired(date)` 均命中。
- **发现分级**: **0 P0/P1，3 P2 + 1 P3 当轮回写，3 观察**——F-S4-P031-1（P2，D3/D4 仅覆盖次日路径，默认主路径 queue 无夹紧无撤销）/ F-S4-P031-2（P2，D1 未定义 nav≤0，`build_target_positions` 抛 `ValueError` × 多策略循环无 try）/ F-S4-P031-4（P2，D2 未定义禁用空头腿后资金部署——`long_weight=0.5` 永久闲置 50% 现金未披露）/ F-S4-P031-3（P3，`orders_missing_price` 触发面变更，P-029 V4 回归面）；观察 O-S4-P031-1/2/3（failure_counts 语义混载 / 价格基准差异 / D3 理由精化）。
- **当轮回写 11 处**: D1 补 nav 守卫（新键 `rebalance_nav_invalid`）+ 触发面注记 / D2 补资金部署子裁决（采纳 (a) 维持 `long_weights * long_weight` 半仓 + 双重披露，拒绝重归一化）+ `short_optimizer` 删除 / D3 落点改双路径夹紧 + 理由精化注记 / D4 落点 1 改双载体撤销 / D6 表 5→6 键 / V6 断言 5→6 / §4.3 双载体注记 / 新增 §4.7（queue 夹紧）/ §7 登记 U-P031-4 / 新增 §11 当轮回写导读 + §12 复审记录。
- **六项复核重点裁决**: ① D2 维持 C 案但补资金部署子裁决 ② D3 拒绝改 tracker 的真实依据精化为 T1 范围纪律（非「必然破坏 golden」）③ 0.985+round_lot 披露充分、连带发现触发面变更 ④ D4 语义同源成立但须双载体 ⑤ B1→B2 顺序「成立且加强」（B2 单独落地杀死整个多策略回测）⑥ 键命名风格一致、语义混载登记观察。
- **结论**: **pass**——Step 5 IMPL 前置条件 4 项（回写后 D1-D4 / 6 键口径 / Step 9 实证 V4 回归面 / V6 六键断言）。
- **提交与 CI**: 提交 `f879d67`（2 文件 +116/−9，docs-only）→ CI run `43853333069` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.36.4 P-031 Step 5 IMPL 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= DESIGN 作者；Step 6 实施 Review 可同基座自查，RULE-5 终审仍在 Step 10）；基线 HEAD `96bed8d`；[IMPL_p031](IMPL_p031_strategy_engine_order_accounting.md) 完稿（§1 范围六前提 / §2 B1-B5 + 9 测试实例 / §3 顺序与依赖 / §4 逐函数锚点规格 / §5 V1-V6+V2b / §6 fixture 6 项 / §7 低效排除 7 项 / §8 接口回退点 9 项 / §9 实施期发现 7 项 / §10 Step 6 复核重点 6 项）。
- **批次与用例**: B1 中性禁用（V5）→ B2 估值/目标持仓（V1/V2/V2b）→ B3 双路径夹紧（V3×2）→ B4 双载体撤销+过期（V4×2 / V6）→ B5 门禁文档；**9 实例** → 目标 pytest **731**、测试文件 **82**、black **119**。
- **七项实施期发现**:
  1. **F-I-P031-1（P3）** 过期过滤置于开盘价切片**之后**（DESIGN §4.2 原为之前）——P-029 V5 fixture 用 `object()` 占位订单，前置会 `AttributeError`；改后既有回归面零改动，代价仅为退化日推迟一天过期（有界）。
  2. **F-I-P031-2（P3）** 队列路径不能用 `execute_pending_order`（固定取 `order.quantity`）→ 改直调 `execute_order(..., qty, ...)`（与 V2 L815 同形）；`order.quantity` 不改写，`filled_qty` 与 V2 同期口径。
  3. **F-I-P031-7（P3）** DESIGN V2 期望「成交 1 笔」在**默认成本**下不可达（0.985 缓冲 + 费用 → 稳态每日整手往返微调）→ V2/V3 改用**零成本配置**；旧实现在零成本下仍为 9 笔清仓-重建，判别力保留。
  4. F-I-P031-3/4/5/6（观察）：`np.isfinite` 替代 `math.isfinite`；`_generate_rebalance_orders` 改收 `TargetPosition`（旧临时 dict 无第二消费者）；双载体按 DESIGN 而非 V2 的 `elif`；净行数待实测。
- **覆盖补充**: **V2b**（nav≤0 守卫）——DESIGN V1-V6 未单列 F-S4-P031-2 的可验证出口。
- **关键约束落到规格**: 双路径夹紧逐字同形 / 撤销在信号索引早退后且 tradable 之前 / `neutral_short_leg_skipped` 必须在 `optimize` 成功之后（否则污染 test_p027 精确断言）/ 既有 `except Exception` 恒 22（D1 新增的是 `except (KeyError, IndexError)`）。
- **下一 Step**: **Step 6 实施 Review**——六项复核重点（双路径一致性 / 撤销时序 / domain 遍历开销 / 中性计数位置 / nav 守卫分支可达性 / P-029 V4-V5 回归面实证）。
- **提交与 CI**: 提交 `0219047`（2 文件 +425/−1，docs-only）→ CI run `43854958855` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.36.5 P-031 Step 6 实施 Review 记录（2026-11-16）

- **复审基座**: GLM-5.3-Flash（≠ IMPL 作者 DeepSeek-V4.1-Flash——强于「同基座自查」原口径，RULE-5 精神提前兑现，终审仍留 Step 10）；复审对象 `0219047`，复审时点 HEAD `4278179`。
- **E1 锚点机械复核十二项全命中**: 9 函数起止行号 / import 区 L29-38 / 早退 L203-204 与 daily_signal L207 / short_optimizer L271-279 与替换面 L292-302 / queue `execute_pending_order` L475 / V2 五组锚点（L671-688 / L792 / L815 / L911-917 / L1063-1079）/ core 四签名（`cancel_order` L355 / `is_expired` L202 / `execute_order` L262 / `execute_pending_order` 固定 `order.quantity` L407-414）/ config L375-377 / 多策略循环四调用点 / `build_target_positions` 双拒 L76-80 / 测试实例化面（仅 p027+p029）。
- **E2 门禁基线独立复测四项一致**: pytest 收集 **722** / black **118 files unchanged** / mypy **37 source files no issues** / tests .py **81**——IMPL §1 基线声明全部实证。
- **E3 探针两项**（`p031_s6_review_probe.py`，%TEMP%）: nav 守卫形态 `not np.isfinite(nav) or nav <= 0` 对 nan/inf/-inf/0/-1 全触发、10.0 通过（§10 复核点 #5 成立）；`is_expired` 阈值 BUY@6日 True / **SELL@6日 False**（6<10 且 vitality 0.25>0.125）/ SELL@10日 True（**F-S6-P031-1 实锤**）。
- **六项复核重点裁决（IMPL §10）全过**: ① 双路径同形成立（差异两处均有裁决）② 撤销时序正确（早退后、daily_signal 前）③ domain 遍历与 V2 L913-915 同构、`cancel_orders` O(1) 早退无可观测开销 ④ 中性计数在 optimize 成功之后（test_p027 精确断言保真）⑤ nav 守卫探针实证 ⑥ P-029 V4/V5 回归面静态实证（`_MissingPriceFrame`/`object()` 占位单/ZZZ 缺价三形态逐一对表）。
- **发现分级**: **0 P0/P1/P2，1 P3 当轮回写，3 观察**——F-S6-P031-1（P3）V4② 构造未指定订单方向，SELL 单 6 日不满足任一过期条件 → 测试假红；已回写 §5 V4（显式 BUY ≥6 自然日）+ §6 F6。观察：O-S6-P031-1（DESIGN 伪代码「重建订单」vs IMPL「直调 execute_order(qty)」成交语义等价，重试簿记差异由再夹紧兜底）/ O-S6-P031-2（次日过期单无 `mark_expired` 状态迁移，agents 本地簿无消费者，V2 有迁移属观感差异）/ O-S6-P031-3（queue 路径价格仅成员检查无有效性校验——既有行为且 V2 同款，候选后续批）。
- **结论**: **pass**——Step 7 前置条件 3 项（9 实例口径 / 六组零预填引用 §13.2 基线 / Step 9 含 V4-V5 回归面实跑终证）。
- **提交与 CI**: 提交 `8d26530`（2 文件 +82/−3，docs-only）→ CI run `43858051695` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.36.6 P-031 Step 7 CHECKLIST 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= 四文档同源）→ Step 8 一致性 Review 须异构；基线 HEAD `6a7771e`；[CHECKLIST_p031](CHECKLIST_p031_strategy_engine_order_accounting.md) 完稿（六组 A-F / 46 项 / 每项 DoR-DoD + 证据出口 + 锚点 + 实测列）。
- **基线四项独立实测**（`MPLBACKEND=Agg` + Python312）: 全量 `pytest -q` **722 passed**（172 warnings）/ `tests/` .py **81**（78 `test_*.py` + 3 辅助）/ `black --check core tests` **118 unchanged** / `mypy --explicit-package-bases core` **37 files 0 error**；另 `tests/golden/` **7** 份 json（13 条用例）、`except Exception` **22**。
- **目标读数**: **731 passed** / 测试文件 **82** / black **119** / mypy **37 files 0** / golden **13 零重录** / `except Exception` 恒 **22**。
- **分组与覆盖**: A 中性禁用 6（D2/V5）/ B 估值与目标持仓 8（D1/V1/V2/V2b + P-029 V4 回归面）/ C 双路径夹紧 6（D3/V3×2）/ D 撤销+过期 6（D4/V4×2/V6）/ E 不变式 8（I1-I8 一一对应）/ F 测试门禁治理 12（9 实例 / 红态 / 三段门禁 / golden / fixture 独立 / 快速回归 / CI / 四文档 / 未决登记 / 行号漂移）→ **V 用例 9/9、I 不变式 8/8 全覆盖**。
- **零预填核验**: 46 个验收单元格全为 `[待 Step 9]`；机械匹配 49 = 46 单元格 + 3 处合法字面引用（头部规则行 / §7 计数说明 / 签名表 Step 9 行）；✅ 出现 2 次均为规则说明字面引用，**零预填**。
- **自检修正 1 处**: E5 初稿判据 `^-\s*def ` 命中 0 与 B4 允许的私有方法签名变更（`_generate_rebalance_orders`）冲突 → 收窄为「**公开**三个方法零变更 + 私有变更显式允许」。
- **交接 Step 8 五项**: 9 实例口径三处对拍 / 4 修 1 降级四处口径 / 6 计数键四处对拍 / 两套 V-ID 不得混用（DESIGN-V* 前缀）/ 五处顺序敏感核验（撤销位置、过期位置、计数位置、nav 守卫位置、B1 先于 B2）。
- **下一 Step**: **Step 8 一致性 Review（异构基座 GLM-5.3-Flash）**。
- **提交与 CI**: 提交 `c913243`（2 文件 +162/−1，docs-only）→ CI run `43859690027` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.36.7 P-031 Step 8 一致性 Review 记录（2026-11-16）

- **复审基座**: GLM-5.3-Flash（≠ Step 7 作者 DeepSeek-V4.1-Flash，RULE-5 异构成立）；复审对象 `c913243`（CHECKLIST_p031 提交版），复审时点 HEAD `a126379`。
- **E1 机械校验五项全过**（`p031_step8_check.py`，%TEMP%）: ① 相对链接 3 条 **0 broken** ② ID 闭环 **46 行 / 46 唯一**，分组 A6+B8+C6+D6+E8+F12 与 §7 声称精确一致 ③ 计数自洽（46×10 / 731×4 / 82×3 / 119×4 / 37×4 / 13 零重录×2）④ 零预填 **49 = 46 单元格 + 3 合法字面引用**、✅×2 均为规则字面 ⑤ 角色引用四行齐备。
- **E2 对齐矩阵七项全过**: ① 9 实例三处一致 ② 4 修 1 降级四处一致（RESEARCH R1-R4 / DESIGN §1 表 / IMPL §1 / CHECKLIST F10+A-D 标题）③ 6 计数键 DESIGN-IMPL-CHECKLIST 三文档全含（RESEARCH 无键属预期）④ 731/82/119/37 三处一致且基线与 Step 6 §13.3 同源 ⑤ V-ID：DESIGN 契约 V1-V6 ↔ IMPL 用例 V1-V6+V2b 语义 1:1（V2b 唯一新增）⑥ 顺序敏感五项（撤销 / 过期 / 计数 / nav 守卫 / B1→B2）均已在 IMPL 定稿并被 CHECKLIST 对应行引用 ⑦ 基线-目标读数链无漂移（96bed8d..6a7771e 全 docs-only）。
- **发现分级**: **0 P0/P1/P2，3 P3 当轮处置，3 观察**——F-S8-P031-1（CHECKLIST A2/A6 要求半仓断言但 IMPL §5 V5 未列 → **回写 IMPL §5 V5** 补「买入名义 ≈ 0.5 × nav × 0.985」）/ F-S8-P031-2（CHECKLIST E5 引用 AST 扫描但 IMPL 无命令 → **回写 IMPL §11** 增补 I1 AST 计数行，复用 IMPL_p029 §6 十文件命令）/ F-S8-P031-3（CHECKLIST B4 锚点「V2 语义」违反 §8.2 自立 DESIGN-V* 规则 → **当轮修正**为 DESIGN-V2）；观察 O-S8-P031-1（F1「函数数 ≤ 7」为估算上限）/ O-S8-P031-2（半仓断言实现方式未钉死，Step 9 自由）/ O-S8-P031-3（头注代码面一致性确认成立）。
- **结论**: **pass**——四文档口径闭环，46 项验收可执行；Step 9 前置条件 3 项（V5 回写后断言 / §11 含 AST 行 / 五处顺序敏感留证 + V6 红态豁免标注）。
- **下一 Step**: **Step 9 TDD 实施**（B1-B4 四批红绿 + B5 门禁文档）。
- **提交与 CI**: 提交 `3c2e3de`（3 文件 +62/−4，docs-only）→ CI run `43861365698` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.36.8 P-031 Step 9 TDD 实施记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= 四文档同源）；起点 HEAD `a126379`；[IMPL_p031 §11](IMPL_p031_strategy_engine_order_accounting.md) 实施记录 + [CHECKLIST_p031](CHECKLIST_p031_strategy_engine_order_accounting.md) **46/46 ✅** 回填。
- **逐批红→绿**（每批先取红态断言失败再实施）: **B1** D2 中性腿禁用 → V5 红 `1 failed`（缺 "unsupported" WARNING）→ 绿 `1 passed`；**B2** D1 估值/目标持仓 → V1/V2/V2b 红 `3 failed`（V1 sells 期望 1 实 0；V2 期望 1 实 **9 笔**，与 RESEARCH R1 读数逐字一致；V2b 守卫未触发）→ 绿 `4 passed`；**B3** D3 双路径夹紧 → V3×2 红 `2 failed`（两路径各 3 笔全成交，cash 虚增 2,000）→ 绿 `6 passed`；**B4** D4 双载体撤销 + 过期 → V4①/V4② 红 `2 failed`（V6 红态即通过 = 回归保护，显式标注不伪造红态）→ 绿 **`9 passed`**。
- **代码变更**（`agents/multi_strategy_engine.py` 单文件 **+133/−83**）: D1 `_generate_orders` 改 `compute_portfolio_value` 价格重算 + `build_target_positions` 目标并集（含 `rebalance_nav_invalid` 守卫）；D2 构造期 WARNING + `_execute_neutral_rebalance` 删空头腿并计 `neutral_short_leg_skipped`；D3 `_clamp_sell_quantity` 在 `_execute_next_day_orders` 与 `_process_pending_orders` 双路径同形夹紧；D4 `_execute_rebalance` 双载体撤销（`_next_day_orders` 过滤 + `pending_queue.cancel_orders`）+ 次日路径过期过滤（置于开盘价切片之后，保 P-029 V5）；`_generate_results` 增 `additional_info.neutral_short_leg`。
- **新测试**: `tests/test_p031_strategy_engine_accounting.py`（≈270 行，独立 fixture 不改 test_p027/test_p029；8 个 `def test_`，V3 双路径参数化 → **9 实例**）。
- **门禁终态**: pytest **731 passed**（722+9，172 warnings，42.70s）/ tests .py **82** / `black --check core tests` **119 unchanged** / `mypy --explicit-package-bases core` **37 files 0 error** / golden+p027+p029 **48 passed**（13+24+11，golden **13 零重录**）/ AST `except Exception` 恒 **22** / `git status --short core tests/golden` 空 / 公开签名零变更（唯一 `-def` 为私有 `_generate_rebalance_orders`，允许项）。
- **顺序敏感五项留证**: 撤销位置（早退后、`daily_signal` 前）/ 过期位置（开盘价切片后）/ 计数位置（各 except 首行）/ nav 守卫位置（`compute_portfolio_value` 之后、`build_target_positions` 之前）/ B1 先于 B2（D2 先行避免中性腿空头权重触发 `build_target_positions` 拒负权重）。
- **实施期发现 3 项（均 P3）**: F-S9-P031-1 CHECKLIST D4 原判据「`mark_expired` 仅 1 处」实为 **2 调用 + 1 注释**（L176 / L528 / L407），当轮修正；F-S9-P031-2 新测试文件 black 首轮 reformatted（`black --check` 失败 → 格式化后 119 unchanged）；F-S9-P031-3 V6 红态即通过（回归保护用例，红绿纪律显式豁免并留证）。
- **文档回填**: CHECKLIST 46/46 全 ✅ + 头部状态 + §7 零预填说明 + 签字表 Step 9 行；IMPL §11（11.1 红绿读数 / 11.2 门禁 / 11.3 行号漂移 11 项 / 11.4 顺序敏感五项 / 11.5 残留检查 / 11.6 实施期发现）；README 4 处 + ARCHITECTURE L3 同步 731/82。
- **下一 Step**: **Step 10 ADD 审计 + RULE-5 异构终审**（须 GLM-5.3-Flash ≠ 作者基座）。
- **提交与 CI**: 提交 `750674e`（8 文件 **+541/−147**：代码 1 + 测试 1 + 文档 6）→ CI run `43864133531` **success**（3.10 2m0s / 3.11 1m29s / 3.12 1m37s，EXIT=0）。

### 3.36.9 P-031 Step 10 ADD 审计 + RULE-5 异构终审记录（2026-11-16）

- **审计基座**: **GLM-5.3-Flash**（≠ 四文档作者 DeepSeek-V4.1-Flash，RULE-5 异构成立）——审计与终审合并一轮（同 P-029 先例）；审计对象区间 `6a7771e..780197c`（6 提交，代码面集中于 `750674e`）；审计时点 HEAD `780197c`。
- **Phase 0 spec 质量门**: **5/5 = Tier A**（可测试约束 / 模块映射 / 接口契约 / 修正项 / 跨模块契约，DESIGN_p031 五维全满分）。
- **Phase 1 完整性**: 8 文件 **+714/−98**；代码 `agents/multi_strategy_engine.py` **+133/−83** + 测试 **+272**；6 计数键 **8 站点**逐行命中；新增日志仅 **+1**（init warning，D6 口径）；新增 `raise` **0**；零改动面（core / golden / filter / scripts / cli / pyproject）区间名单**零命中**。
- **Phase 2 保真度**: IMPL §4.1-4.9 九函数独立读码逐项 **pass**（撤销/过期/计数/nav 守卫四处顺序敏感行号序逐项复核；漂移表 11 项 def 行号全命中；签名零变更——唯一 `-def` 为私有 `_generate_rebalance_orders`）。
- **Phase 3 必要性**: 代码 diff **11 hunk** 与 IMPL §4 + D1-D7 逐一归因，**零游离行**。
- **Phase 4 语义/生命周期**: 超卖（生成侧不可超卖 + 执行侧兜底陈旧单，纵深防御）/ 撤销（先撤销后生成，无自撤销）/ 过期（`is_expired` 复用，退化日推迟一天有界）/ NAV 时序（守卫拦截 nan/±inf/0/负不入无 try 循环）/ 中性降级（半仓 + 双重披露）五面裁决全过。
- **E1-E5 门禁独立复跑**（本基座全量重跑，不采信 Step 9 自报）: pytest **731 passed**（172 warnings，43.66s）/ 新测试 collect **9**（`def test_` 8）/ black **119 unchanged** / mypy **37 files 0** / golden+p027+p029 **48 passed** / tests .py **82** / I1 AST **22** / 零改动面空。
- **盲区扫描**: agents/ handlers=22，严格启发 silent=2（`research_team_v2.py:27` P-029 登记点 + `agent_framework.py:1543` demo 入口 print+traceback 可观测、P-027 登记零改动面 `:1529` 行号漂移）——均早于本批且已登记；P-031 **零新增静默路径**（6 新计数站点全带 `_record_failure`，typed except 不计入 I1）。
- **发现分级**: **0 P0/P1/P2 + 1 P3 当轮修正 + 2 观察**——**F-R5-P031-1**（P3：IMPL §11.2「新测试文件 +270（未计入 numstat）」与提交后实测 **+272** 不符且原注记前提失效 → 当轮修正该单元格）/ O-R5-P031-1（PROGRESS「≈270 行」为约数，历史记录不回改）/ O-R5-P031-2（盲区 silent 读数为定义依赖，P-029「silent=1」与本轮「silent=2」差异已对账登记）。
- **结论**: **pass**——**P-031 批次关闭**；U-P031-1~4 与 O-P031-1~3 随批次归档，触发条件不变。完整记录见 [CHECKLIST_p031 §11](CHECKLIST_p031_strategy_engine_order_accounting.md)。
- **提交与 CI**: 提交 `c1fed32`（3 文件 +123/−4，docs-only，含 F-R5-P031-1 当轮修正）→ CI run `43867147356` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。
- **交付物**: 批次总结报告 [SUMMARY_p031](SUMMARY_p031_strategy_engine_order_accounting.md)（§1-§10 全景：缺陷谱系与治理链、四层防线落点、9 实例红绿与门禁、15 项发现台账、20 提交链 + 11 CI、边界遗留与启示）——批次归档收口；提交 `a34afa8` → CI run `43879483152` **success**。

---

## 3.37 P-032（台账收口 + 文档幻觉修正）T3 轻批记录（2026-11-16）

- **触发**: P-031 关闭后待办分析三项：① §1.4 U-P029-2 状态滞后（仍 `in-progress`，实际已关闭——与 P-030 修过的 U-P027-1 同型）；② U-P031-1~4 未建台账行（P-030 教训：散落正文会漏跟踪）；③ O-P031-3 实测复验仍成立——README L314-315 对 `MultiStrategyEngine` 调用 `register_agent`（该方法仅存在于 `MultiAgentBacktestEngine`，agent_framework L1213），且 `MultiStrategyEngine` 无 `run()`（仅 `run_sequential` L658 / `run_parallel` L686 / `run_vectorized` L721）——**示例双重幻觉**。
- **处置（4 项）**: ① U-P029-2 → **done**（P-031 承接：四缺陷修复 + 防线下沉 + 722→731）；② §1.4 新增 **U-P031-1~4** 四行（P2×1 + P3×3，触发条件各自独立）；③ README Multi-Agent 示例改 `MultiAgentBacktestEngine`（`register_agent` / `setup` / `run` 真实链）+ 补 `MultiStrategyEngine` 真实 API 注记——**O-P031-3 关闭**；④ CHANGELOG `[Unreleased] Changed` 追加本批条目。
- **门禁**: 零代码、零测试、零门禁变更——全量 `pytest -q` **731 passed** 持平 / `black --check core tests` **119 unchanged** / `mypy --explicit-package-bases core` **37 files 0**。
- **遗留**: 下一 T1 候选为 **O-S6-P031-3**（queue 路径价格有效性校验，NaN/非正透传，V2 L799-808 同样无校验——需 Step 1 探针定级是否双引擎同修）；U-P031-1~4 条件触发类挂起。
- **提交与 CI**: 提交 `dde5485`（3 文件 +23/−3，docs-only）→ CI run `43883325472` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。
- **独立复审（同基座，RULE-5 披露）**: P-032 作者与复审者**同为 GLM-5.3-Flash**（本会话），异构条件不成立——按 P-027 两段式先例执行**同基座独立复审**，真异构终审预留 **U-P032-1**（须非 GLM 基座）。复审五项全过：**E1** README API 签名实证（`MultiAgentBacktestEngine.__init__(base_config: BacktestConfig)` / `register_agent(agent: BaseAgent)` / `GuruAgentV2(guru_id: str, ...)` 均命中；`MultiStrategyEngine` 确无 `run` 与 `register_agent`——原「双重幻觉」判定与修正方向均成立）/ **E2** PROGRESS 结构（`## 4. 审查记录` ×1 / `提交后回填` 残留 **0** / §3.37 ×1 / 新增五行均 5 列齐）/ **E3** CHANGELOG 落位（`Changed` 首条 L46，口径与 §3.37 一致）/ **E4** diff 面精确（`dde5485` = 3 文件 +23/−3；`0d7f6b4` 仅 CI 行回填，无越界文件）/ **E5** 门禁复跑（**731 passed** / black **119 unchanged** / mypy **37 files 0**）。**0 缺陷 + 2 观察**——O-P032-1（Multi-Agent 示例引用上例 `config` 变量、块内未定义，与相邻示例风格一致，不处置）/ O-P032-2（SUMMARY_p031 §9.2 为冻结归档，O-P031-3 关闭状态以本节为准，不回改历史）。复审记录提交 `92322d6` → CI run `43885297784` **success**。
- **异构终审（DeepSeek-V4.1-Flash，U-P032-1 关闭）**: 复审基座 **DeepSeek-V4.1-Flash ≠ P-032 作者 GLM-5.3-Flash**，RULE-5 成立（P-027 两段式第二段）。五项复核全过：**E1** 运行期 introspection（`MultiAgentBacktestEngine.register_agent / setup / run` 均 True；`MultiStrategyEngine.run` / `register_agent` 均 **False**——README 修正方向与「双重幻觉」判定成立）/ **E2** 结构（`## 4. 审查记录` ×1 / §3.37 ×1 / P-032 行 5 列 / U-P031-1~4 均 5 列）/ **E3** CHANGELOG `Changed` 首条 L46 / **E4** diff（`dde5485` 3 文件 +23/−3、`92322d6` 1 文件 +3/−1、`8d66787` 1 文件 +1/−1，无越界文件）/ **E5** 门禁本基座独立复跑 **731 passed / black 119 unchanged / mypy 37 files 0**。**0 缺陷 + 1 观察**（O-R5-P032-1：§3.37 同基座复审段「异构终审预留」表述已由本节接续，历史不回改）。

---

## 3.38 P-033（待执行订单价格有效性）Step 1 取证记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash；基线 HEAD `8d66787`；上游 **O-S6-P031-3**（P-031 Step 6 观察，P-032 待办分析列为下一 T1 候选）。
- **取证方法**: 静态读码（两引擎 queue/next-day 四条路径 + `execute_order` + `Tracker.execute_trade`）+ 独立探针 `%TEMP%\p033_step1_probe.py`（**10 场景**：agents/V2 × queue/next-day × NaN/0/默认成本/负值/inf/close=0），仓库外运行。
- **缺陷定级**: **R1（P1）** 开盘价 `NaN`/`±inf` → `execute_order` 无守卫 → `Trade(price/amount=NaN)` → `PositionTracker.execute_trade` 把 **cash 永久置 NaN** → NAV 全 NaN → P-031 nav 守卫逐日 `rebalance_nav_invalid`、组合静默冻结、指标 NaN（不可恢复）；**R2（P2）** 开盘价 `0` → **免费持仓**（零成本 0 元 100 股，默认成本仅付 `commission_min=5`）、`-5` → **现金 +500**（BUY 负价反向入账）；**R3（P3）** `close=0` 因 numpy 除零返回 `inf` 仅告警，无账目污染。
- **负向发现 6 项**: N1 次日路径**两引擎均已完整防护**（对照组 `n_trades=0 / retained=1`）→ 缺陷严格限于 queue；N2 `close=0` 不抛 `ZeroDivisionError`；N3 全仓 37 处 `execute_order` 调用**零** 0/NaN/负价入参（测试破坏面 0）；N4 V2 fallback 经 `execute_pending_order` 委托 `execute_order`，单点守卫可覆盖；N5 非 P-031 回归（前后同构）；N6 `update_market_values` 已跳过 NaN 价，污染源在 `execute_trade`。
- **方案矩阵**: 选 **M-A**——`core/execution.py::execute_order` 入口单点守卫（`None/NaN/±inf/<=0` → warning + `return False, None`）+ 两引擎 queue 路径显式计量（agents 新键 / V2 复用 `skipped_price`）；`False` 返回在 5 个调用点的既有语义均为「保留重试」，无需改调用方。
- **范围**: **T1**（`core/execution.py` + `core/engine_v2.py` + `agents/multi_strategy_engine.py`）；`tracker` 与 `PendingOrderQueue` 零改动；golden 13 条全为合法价，预期零重录。
- **遗留**: Step 2 须评估 0 价拒绝后的长期重试噪声（`mark_expired` 兜底时效）与 R3/VWAP NaN 是否同批；U-P031-2（BUY 现金夹紧）与 U-P014-3 仍独立挂起。
- **下一 Step**: **Step 2 异构 Review**（须 GLM-5.3-Flash ≠ 本文件作者 DeepSeek-V4.1-Flash）。
- **提交与 CI**: 提交 `839f5b5`（2 文件 **+229/−1**：RESEARCH 新建 + PROGRESS §1.4/§3.37/§3.38）→ CI run `43887581920` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.38.1 P-033 Step 2 异构 Review 记录（2026-11-16）

- **复审基座**: **GLM-5.3-Flash**（≠ RESEARCH 作者 DeepSeek-V4.1-Flash，RULE-5 成立）；复审对象 `839f5b5`（RESEARCH_p033 提交版）；复审时点 HEAD `0615a6c`。
- **E1 锚点重放**: 七锚点全命中（agents L451/L505/L520、V2 L799/L815/L1140、execution 零 `isfinite/isna`、tracker L202/234、config L375）；**一处盘点修正**——§6「生产调用点 5 处」实为 **6 直接调用 + 1 委托链**（漏列 `engine_v2.py:1161`），守卫面 **3 有 / 3 无**（agent_framework L1420 上游 L1340 亦仅成员检查）→ F-S2-P033-1 当轮回写。
- **E2 探针重放**: `p033_step1_probe.py` 原样重跑，十场景读数与 RESEARCH §5 **逐字一致**（含 A2b `cash=9999995` / A3 `cash=10000500` / 对照组 `n_trades=0 / retained=1`）。
- **E3 独立探针四项新证**（`p033_step2_review_probe.py`）: **B1** VWAP + NaN OHLV → `success=True, price=NaN`（**第二 NaN 入口实锤**，M-A 单点守卫可覆盖，M-B 则 VWAP 裸奔）/ **B2** SELL queue + NaN（有持仓）→ `cash=NaN, qty=0`（**持仓静默清零** + realized_pnl=NaN，比 BUY 隐蔽）/ **B3** 无效价保留重试 → `mark_expired` 半衰期约 **4 交易日排空**（bounded，无长期噪声）/ **B4** V2 强平 L563 守卫实证（NaN close → `liquidated=0`，持仓保留）。
- **E4 负向发现复核**: N1-N6 全成立；N3 独立 grep **0 hits**；N5 补全细节——P-031 D1 曾删除生成侧逐股 `close_price` 校验（由 `build_target_positions` 无价跳过承接）→ 价格处理全景：生成侧归 `build_target_positions`、执行侧归夹紧、**queue 有效性归本批**。
- **六项裁决**: ① R1 P1 / R2 P2 **维持不合并**（触发与后果可分离，B2 强化 R1）② M-A **维持**（core/ 先例合法；M-B 有 F-S4-P031-1 同型漂移风险且 VWAP 裸奔）③ agents 新键定名 **`pending_invalid_price`** / V2 复用 `skipped_price` ④ 重试噪声 **bounded** ⑤ VWAP 随 M-A 同批覆盖，R3 仅登记 ⑥ 5 调用点 `False` 语义逐一成立（无一处依赖「无效价必成交」）。
- **发现分级**: **0 P0/P1/P2 / 2 P3 当轮回写**（F-S2-P033-1 §6 调用点全表 / F-S2-P033-2 §7 VWAP 实锤）**/ 2 观察**（O-S2-P033-1 SELL 清零形态登记 §3 / O-S2-P033-2 bounded 登记裁决 #4）。
- **结论**: **pass**——准予进入 **Step 3 DESIGN**；前置条件四项（守卫单点 + VWAP 覆盖 / 计量键名 / queue 守卫位置与 next-day 同形 / 测试规格含 B1-B4 形态与零误报）。
- **提交与 CI**: 提交 `c233846`（2 文件 **+105/−11**：RESEARCH §6/§7/§11 回写 + PROGRESS §1.4/§3.38.1）→ CI run `43890214980` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.38.2 P-033 Step 3 DESIGN 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= RESEARCH 作者；Step 4 须异构）。基线 HEAD `d9f821b`；[DESIGN_p033](DESIGN_p033_pending_order_price_validation.md) 完稿（D1-D6 / I1-I7 / V1-V8 / R-P033-1~3 / U-P033-1~3 / O-D-P033-1~2 / B1-B4 回退点）。
- **四项设计决策**:
  - **D1 守卫位置**：`execute_order` 中**解析后**价格（`_get_execution_price` 返回值）而非入参 `open_price`——覆盖 OPEN/CLOSE/VWAP/CUSTOM/未知回退**五分支**（CLOSE 对 `NaN` 不回退 L222、VWAP 聚合 NaN L238、CUSTOM 仅判 `>0` L246）；新增模块级 `is_valid_price`（`None/NaN/±inf/<=0` → False），守卫 warning + `return False, None`，不写 `trade_log`。
  - **D2 双层过滤**：引擎 queue 前置过滤（agents L508 后 → 新键 `pending_invalid_price`；V2 L803 后 → 复用 `skipped_price`）与 D1 共用同一判定函数——executor 层保安全、引擎层保可归因，零重复判定（无 P-031 F-S4 型漂移）。
  - **D3 不重构**：两引擎 next-day（L451/L1140）与 V2 强平（L563）既有 inline 判定保留（D1 下游兜底，双保险）。
  - **D5 不降噪**：Step 2 B3 实测重试 ≤4 交易日排空，warning 频次 bounded。
- **回归面**：D4 七调用点 `False` 语义逐一核对（V2 queue / V2 next-day / V2 强平 / agents 两路径 / agent_framework / fallback 委托）——**无一处依赖「无效价必成交」**。
- **门禁预测**: 731 → **748 passed**（V1 参数 6 + V2 2 + V3 2 + V4 1 + V5 1 + V6 2 + V7 1 + V8 2 = **17 实例**）/ 测试文件 **82 → 83** / black **119 → 120** / mypy **37 files 0** / golden **13 零重录**。
- **设计期发现**: F-D3-P033-1（CLOSE 分支 `close_price=NaN` 不回退 = 第二类「入参合法、解析价无效」，D1 已覆盖）/ F-D3-P033-2（`IExecutionSimulator` 协议无需扩，模块级函数即可）。
- **下一 Step**: **Step 4 异构 Review**（须 GLM-5.3-Flash ≠ 本文件作者 DeepSeek-V4.1-Flash）；复核重点六项（守卫位置 / 双层是否过度 / 引擎预过滤口径 / 计量不对称 / 测试规格 / 门禁推算）。
- **提交与 CI**: 提交 `9d3e4d7`（2 文件 **+258/−1**：DESIGN 新建 + PROGRESS §1.4/§3.38.2）→ CI run `43893100625` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）；本批零代码，门禁持平 **731 passed / black 119 unchanged / mypy 37 files 0**。

### 3.38.3 P-033 Step 4 异构 Review 记录（2026-11-16）

- **复审基座**: **GLM-5.3-Flash**（≠ DESIGN 作者 DeepSeek-V4.1-Flash，RULE-5 成立）；复审对象 `9d3e4d7`（DESIGN_p033 提交版）；复审时点 HEAD `470efea`。
- **E1 锚点机械复核（十项）**: A1-A5/A10 全命中；**三处锚点精化**——§4.1「Trade 之后约 L50」实为 `TradeLog` 类占 L52-150（精确锚点 `ExecutionSimulator` 类前 L152/153）/ §4.2 agents「L508 之后」精化为 **L509 后、L511 夹紧块前** / §4.3 V2「L803 之后」精化为 **L808 后、L810 前**（V2 内部顺序 clamp→成员检查→取价与 agents 不同，既有语义不影响插入）→ F-S4-P033-1 当轮回写。
- **E2 独立探针 C1-C5**（`p033_step4_review_probe.py`）: **C1** CLOSE + close=NaN → `success=True, price=nan`（**F-D3-P033-1 独立复现**，解析后守卫必要性成立）/ **C2** CUSTOM 回调 inf → `success=True, price=inf`（**L246 缺口实锤**）/ **C3** CUSTOM None → 回退 open=10（既有正确基线）/ **C5** 未知类型分支正常构造**不可达**（`__init__` L183 构造期枚举校验）；变异后存在「trade 已入 `trade_log` 但 success=False」既有 quirk（add_trade L330 先于 logger L332，`.value` AttributeError）——理论面登记 O-S4-P033-3 / **C4** `is_valid_price` 语义表（六无效值 False、10.0/1e-9 True）与 V1 矩阵逐一对应。
- **六项裁决**: ① 守卫位置**成立且必要**（C1/C2 实锤入参守卫会漏）② 双层过滤**不冗余**——D1 安全层 + D2 可观测层，共用 `is_valid_price` 无漂移 ③ 预过滤 `open_price` 口径**可接受**（与 next-day 对称优先；非 OPEN 下保守收窄登记 O-S4-P033-1）④ 计量不对称**维持**（V2 无 `_failure_counts` 基础设施，强行对齐 = API 扩张）⑤ 测试规格覆盖**成立**（V4/V5/V7 三新证均有回归锁；V6 断言改 caplog → F-S4-P033-2；R3 无锚点可接受 O-S4-P033-2）⑥ 门禁推算 **748/83/120/37/13 全正确**（black +1 为新测试文件；提醒首轮 black 先行，F-S9-P031-2 先例）。
- **发现分级**: **0 P0/P1/P2 / 2 P3 当轮回写**（F-S4-P033-1 三锚点精化 §4.1-4.3 / F-S4-P033-2 V6 caplog §6，均已回写）**/ 3 观察**（O-S4-P033-1/2/3）。
- **结论**: **pass**——准予进入 **Step 5 IMPL**；前置条件四项（精化锚点 / 单一 `is_valid_price` 来源 / 新测试先 black / V6 caplog + V8 红态标注）。
- **提交与 CI**: 提交 `5c8962b`（2 文件 **+80/−6**：DESIGN §4/§6/§12 回写 + PROGRESS §1.4/§3.38.3）→ CI run `43897106641` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.38.4 P-033 Step 5 IMPL 记录（2026-11-16）

- **作者基座**: DeepSeek-V4.1-Flash（= RESEARCH/DESIGN 同源；Step 6 实施 Review 须异构）。基线 HEAD `013c4d3`；[IMPL_p033](IMPL_p033_pending_order_price_validation.md) 完稿（B1-B4 / §4 逐文件锚点 / §5 V1-V8 / §6 六 fixture / §7 八项低效排除 / §8 回退点 / §9 五项实施期裁决）。
- **精确锚点（Step 4 F-S4-P033-1 落实）**: `is_valid_price` 置 **`TradeLog`（L52-150）与 `ExecutionSimulator`（L153）之间**；agents 过滤块置 **L509（`close_price` 赋值）后、L511 夹紧注释前**；V2 过滤块置 **L808（`close_price` 多行赋值结束）后、L810 前**；执行守卫置 **L292 解析后、L296 差异告警前**。
- **代码规格（三处 + 一函数）**: `is_valid_price(price)` 纯函数（`None/NaN/±inf/<=0` → False）；`execute_order` 守卫（warning + `return False, None`，不写 `trade_log`）+ docstring 契约句；agents queue 过滤（`_record_failure("pending_invalid_price")` + `continue`）；V2 queue 过滤（`skipped_price.append` + `continue`）。
- **测试规格**: V1 守卫矩阵 6 / V2 agents NaN·0 2 / V3 负价 2 / V4 SELL 持仓保留 1 / V5 重试 bounded 1 / V6 V2 NaN·0（caplog）2 / V7 VWAP NaN 1 / V8 正常路径 2 = **17 实例**；fixture 六项独立（F1-F6），零 `unittest.mock`。
- **实施期裁决**: F-I-P033-1 `is_valid_price` 位置内聚于 `TradeLog` 后（`np` 已导入无前向依赖）/ F-I-P033-2 V5 断言改区间（`0 < count <= 5`）避免半衰期与日历耦合 / F-I-P033-3 agents 过滤置于 `close_price` 后保持语句零位移 / F-I-P033-4 V6 经 caplog（`skipped_price` 无 getter）/ O-I-P033-1 新测试首轮先 black。
- **回归面与门禁预测**: 合法价零变化（golden 13 零重录硬门禁）；**731 → 748 passed** / 测试文件 **82 → 83** / black **119 → 120** / mypy **37 files 0** / `except Exception` 恒 **22**；零改动面含 `tracker` / `pending` / `interfaces` / `target_positions` / golden。
- **下一 Step**: **Step 6 实施 Review**（须 GLM-5.3-Flash）；六项复核重点（守卫位置 / 单一来源 1 定义 3 调用 / 插入点 / 计量口径 / 合法价回归 / 静默面）。
- **提交与 CI**: 提交 `ca78f5f`（2 文件 **+248/−1**：IMPL 新建 + PROGRESS §1.4/§3.38.4）→ CI run `43900441923` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）；零代码，门禁持平 **731 passed / black 119 unchanged / mypy 37 files 0**。

### 3.38.5 P-033 Step 6 实施 Review 记录（2026-11-16）

- **复审基座**: **GLM-5.3-Flash**（≠ IMPL 作者 DeepSeek-V4.1-Flash，RULE-5 成立）；复审对象 `ca78f5f`（IMPL_p033 提交版）；复审时点 HEAD `b837d5f`（代码面与 `013c4d3` 一致）。
- **E1 锚点机械复核（十项）**: 全命中——`is_valid_price` 插入点 L151-152 / 守卫 L292-294 后 L296 前（try L290 / except L339 完整）/ docstring L287-289 / agents L32·L509·L511 / V2 L23·L808·L810 / `skipped_price` L780·L836-839 / `_record_failure` L126 / `np` L16 / 不改清单三处（L451/L1140/L563）/ `_get_execution_price` L191-260。
- **E2 门禁基线独立复测**: pytest **731 passed**（71.10s）/ black **119 unchanged** / mypy **37 files 0** / tests .py **82**——四项一致。
- **E3 红态行为探针（V1 矩阵六值）**: `None` → **`success=False`（既有 TypeError 漏斗 L339 兜底）红态即通过**；`NaN/inf/-inf/0/-5` → 全部 `success=True` 且入账（红态失败）。**F-S6-P033-1（P3）**：IMPL §3「V1 全 6 例失败」失实——实际 **B1t 5F/1P**，全批红态 **14F/3P**（豁免三例 V1-None / V8a / V8b）→ 当轮回写 §3 + §5（已回写）。
- **E4 六项裁决**: ① 守卫位置正确（前置 `if` 非异常路径）② 单一来源规格成立（1 定义 + 3 调用；实施后须复验 grep）③ 插入点精确（两引擎内部顺序差异不影响）④ 计量口径正确（agents 1 新键 / V2 零新键）⑤ 合法价回归基线一致（N3 + S5 双证）⑥ 静默面规格成立（warning 2 类 / AST 22 恒定）。
- **发现分级**: **0 P0/P1/P2 / 1 P3 当轮回写 / 2 观察**（O-S6-P033-1 None 行为兼容性 / O-S6-P033-2 `!r` 消息形态）。
- **结论**: **pass**——准予进入 **Step 7 CHECKLIST**；前置条件三项（17 实例口径 + 红态豁免三例登记 / 实测列引用 §13.3 / Step 9 红绿 B1t 5F/1P → B2t 6F/1P → B3t 2F/1P → 748）。
- **提交与 CI**: 提交 `ae86506`（2 文件 +99/−2：IMPL §3 红态修正 + §5 V1 豁免标注 + §12 自检 + §13 复审记录；PROGRESS §3.38.5）→ CI run `43902539354` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.38.6 P-033 Step 7 CHECKLIST 编制记录（2026-11-17）

- **作者基座**: DeepSeek-V4.1-Flash（= RESEARCH/DESIGN/IMPL 同源；Step 8 一致性 Review 须异构 GLM-5.3-Flash）；基线 HEAD `204b15f`；[CHECKLIST_p033](CHECKLIST_p033_pending_order_price_validation.md) 完稿（5 组 **39 项**：A 7 / B 8 / C 5 / D 7 / E 12，机械计数）。
- **分组口径**: **A** = B1 `is_valid_price` + 解析价守卫（DESIGN-D1 → V1/V7）；**B** = B2 agents queue 前置过滤（DESIGN-D2 → V2-V5/V8a）；**C** = B3 V2 queue 前置过滤（DESIGN-D2 → V6/V8b）；**D** = 不变式 I1-I7；**E** = 测试/门禁/治理（B4）。
- **基线实测（Step 7 @`204b15f`）**: `tests/` .py **82** / golden json **7**（13 用例）/ 回归子集 `-k "golden or p027 or p029 or p031"` **57 passed + 674 deselected = 731** / AST `except Exception` **22**；black **119** 与 mypy **37 files 0** 采 §13.3 复测值（代码面未变）。
- **Step 6 前置条件三项落实**: ① 17 实例口径（V1 6 / V2 2 / V3 2 / V4 1 / V5 1 / V6 2 / V7 1 / V8 2）在 E1 + §6 覆盖映射双落点，红态豁免三例（V1-None / V8a / V8b）在 E2 显式登记；② 实测列统一引用 §13.3 基线（731 / 119 / 37 / 82）；③ E2 固化 Step 9 红绿序列 B1t **5F/1P** → B2t **6F/1P** → B3t **2F/1P** → **748**。
- **零预填纪律（RULE-1）**: 39 处实测单元格全部 `[待 Step 9]`；全文机械匹配 `[待 Step 9]` **43** = 39 单元格 + 2 签字表占位 + 2 合法字面引用（头部规则行 / §6 计数说明）。
- **覆盖映射**: 测试 **8/8 用例 ID、17/17 实例**；不变式 **7/7**；设计决策 **6/6**（DESIGN-D1→A / DESIGN-D2→B+C / DESIGN-D3→A4 / DESIGN-D4→D4 / DESIGN-D5→B3+B7 / DESIGN-D6→E11）。
- **顺序敏感五项（Step 9 必做）**: ① 守卫在解析后、差异告警前；② 守卫在 `amount`/`Trade`/`add_trade` 前；③ agents 过滤在 L509 后 L511 前；④ V2 过滤在 L808 后 L810 前；⑤ B1 先于 B2/B3。
- **下一 Step**: **Step 8 一致性 Review**（须 GLM-5.3-Flash）；交接事项七项（四文档口径 / 两套 ID 不混用 / 顺序敏感五项 / 红态豁免标注 / 行号漂移 E12 / black 先行 / AST 口径不含 `core/`）。
- **提交与 CI**: 提交 `e0aba52`（2 文件 **+150/−1**：CHECKLIST 新建 **+137** + PROGRESS §1.4/§3.38.6 **+13/−1**）→ CI run `43905254341` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）；零代码，门禁持平 **731 passed / black 119 unchanged / mypy 37 files 0**。

### 3.38.7 P-033 Step 8 一致性 Review 记录（2026-11-17）

- **复审基座**: **GLM-5.3-Flash**（≠ Step 7 作者 DeepSeek-V4.1-Flash，RULE-5 成立）；复审对象 `e0aba52`（CHECKLIST_p033 提交版，137 行）；复审时点 HEAD `7723bfe`；方法 = 独立机械脚本（`%TEMP%\p033_step8_check.py`）五项 + 对齐矩阵七项（CHECKLIST §7 交接七项逐条裁决）。
- **E1 机械五项全过**: 链接 3 / 0 broken；ID 39 行 39 唯一（A7+B8+C5+D7+E12 与 §6 精确一致）；关键计数自洽（39×15 / 17 实例×5 / 731×5 / 748×4 / 22×8 / 57×3 / 14F/3P×2）；`[待 Step 9]` 字面 **43**（39 单元格 + 规则行 1 + §6 标签 1 + 签字表 2）与账目行吻合；签字表四行齐备。
- **E2 对齐矩阵**: A（17 实例：DESIGN §6 × IMPL §2/§5 × CHECKLIST E1/§6）✅ / B（门禁链 748·83·120·37·13·22：DESIGN I7 L176 × IMPL §1 L18 × CHECKLIST 三处）✅ / C（1 语义修正 + 1 新键：DESIGN §1/§4.2 × IMPL §1/§4.3 × CHECKLIST B2-B4/D6/E10）✅ / F（顺序敏感五项落 A2/A3/B2/C2 + IMPL §3）✅ / G（基线引用链 `b837d5f..204b15f` docs-only、诚实披露）✅；**D（红态分批）与 E（两套 ID）⚠ → 当轮修正**。
- **F-S8-P033-2（P3，最重）**: 「B1t 5F/1P」为 V1 矩阵内读数误作批次级——B1t 批次 = V1（6 实例）+ V7（1 实例），V7 当前对 VWAP-NaN 成交（Step 2 B1 实锤）→ 批次级红态 **6F/1P**；E2 行内 5+6+2=13F ≠ 14F 自相矛盾；同源失准在 IMPL §3 / §13.4 / §13.7 → 当轮修正 E2 + 回写 IMPL 三处（**全批 14F/3P 不变**；PROGRESS §3.38.5/§3.38.6 历史记录不回改，O-R5-P031-1 先例）。
- **F-S8-P033-1/3/4/5/6（各 P3）**: E10 引用过时节号 §3.38.6→**§3.38.7**；四处裸引用 D1/D2/D3 违反 §7.2 自立规则→标 `DESIGN-D*`（P-031 F-S8-P031-3 同型）+ §6 映射「D1→A1-A3+A5-A7」消除与 A4 的区间重叠；C3 证据命令未限定 `engine_v2.py` 且 `^+` 未转义（.NET regex 抛错）→改限文件命令；`core/` 侧零新增 `except` 无机械校验命令（AST 十文件口径不含 core/，§7.7 自认留证未落命令）→ D5 补 `git diff core/` 中 `^\+.*\bexcept\b` = 0；A2「两段 warning」歧义→「单条 warning（消息两段拼接）」。
- **发现分级**: **0 P0/P1/P2 / 6 P3 当轮修正 / 2 观察**（O-S8-P033-1 基线引用链成立 / O-S8-P033-2 PROGRESS 历史记录不回改）。
- **结论**: **pass**——四文档口径闭环（17 实例 / 门禁链 / 语义修正 / 顺序敏感五项全对齐，红态分批与 ID 规范经修正后闭环），39 项验收可执行，准予进入 **Step 9 TDD**；前置条件四项（批次级红态口径 6F/1P / 顺序敏感五项留证 / D5 core/ except 命令随门禁 / black 先行 + C3 限文件命令）。
- **提交与 CI**: 提交 `0f9adff`（3 文件 **+81/−17**：CHECKLIST §9 复审记录 + 签字表回填 + 6 P3 当轮修正；IMPL §3/§13.4/§13.7 红态批次口径回写；PROGRESS §1.4/§3.38.7）→ CI run `43908389016` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.38.8 P-033 Step 9 TDD 实施记录（2026-11-17）

- **执行基座**: DeepSeek-V4.1-Flash（与四文档同源）；基线 HEAD `e53f560`；Python312 + `MPLBACKEND=Agg`。
- **改动面（4 文件）**: `core/execution.py` **+21/−1**（`is_valid_price` L153-161 + 执行守卫 L308-315 + docstring 契约句）/ `agents/multi_strategy_engine.py` **+6/−1**（导入 L32 + 过滤块 L511-514）/ `core/engine_v2.py` **+6/−1**（导入 L23 + 过滤块 L810-813）/ `tests/test_p033_order_price_validation.py` **+259 新增**（Step 10 F-R5-P033-1 更正，原记 +203 为非空行计数偏差）。
- **三批红→绿（批次级口径，F-S8-P033-2）**: B1t **6F/1P**（V1 矩阵 5F/1P + V7 1F；`None` 经 TypeError 漏斗 L339 红态即通过）→ 7 passed；B2t **6F/1P**（V8a 豁免）→ 14 passed；B3t **2F/1P**（V8b 豁免）→ **17 passed**。全批 **14F/3P** 与预测逐项吻合。
- **门禁（六项全绿）**: pytest **748 passed**（172 warnings，45.47s）/ `tests/` .py **83** / black **120 unchanged** / mypy `core` **37 files 0** / golden **13 passed 零重录** / AST `except Exception` **22**；另 `core/` 新增 `except` **0**、`^-\s*def ` **0**、零改动面 `git status` 全空、回归子集 `-k "golden or p027 or p029 or p031"` **57 passed**。
- **单一来源核验**: `is_valid_price` 全仓 **1 定义 + 3 调用**（execution L309 / agents L512 / V2 L811）；`pending_invalid_price` **1 处写入**；V2 零新键（`skipped_price.append` 2 处 = 1 既有 + 1 新守卫）。
- **顺序敏感五项**: ① 解析 L304-306 → 守卫 L308-315 → 告警 L316 ② 守卫 < amount L327 < add_trade L350 ③ agents close L509 → 守卫 L511-514 → clamp L517 ④ V2 close L804-808 → 守卫 L810-813 → clamp 告警 L815 ⑤ B1 先于 B2/B3——全过。
- **实施期发现**: F-S9-P033-2（P3）B3t 首跑因新测试缺 `import logging` 致 3 failed（含 V8b），**当轮修复**后回到 2F/1P；F-S9-P033-1（观察）新测试首轮被 black 重排（O-I-P033-1 预判）；O-S9-P033-1（观察）B3t 红态仅由「汇总日志缺失」驱动——D1 安全层先于 D2 可观测层生效，反向印证双层防线。
- **CHECKLIST 回填**: 39 项实测列 **39/39** 全部回填（E9 于 CI 回收后回填），签字表 Step 9 行已落。
- **文档同步**: README 4 处（L7 badge / L99 / L278 / L431）与 ARCHITECTURE L3 的测试计数 **731→748 / 82→83** 同步（P-031 F10 惯例）。
- **下一 Step**: **Step 10 ADD 审计 + RULE-5 异构终审**（须 GLM-5.3-Flash）。
- **提交与 CI**: 提交 `31c5d36`（10 文件 **+419/−52**：代码 3 文件 +33/−3、新测试 +259、IMPL §11、CHECKLIST 39 项回填、PROGRESS §1.4/§3.38.8、CHANGELOG、README 4 处、ARCHITECTURE L3）→ CI run `43911402921` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

### 3.38.9 P-033 Step 10 ADD 审计 + RULE-5 异构终审记录（2026-11-17）

- **审计基座**: **GLM-5.3-Flash**（≠ 四文档作者 DeepSeek-V4.1-Flash，RULE-5 成立，ADD 审计与异构终审合并为一轮）；审计对象区间 `e53f560..c0cef1c`（2 提交，代码面集中于 `31c5d36`）；审计时点 HEAD `c0cef1c`；独立脚本 `%TEMP%\p033_step10_audit.py`。
- **Phase 0 质量门**: DESIGN_p033 **5/5 Tier A**（可测试约束 / 模块映射 / 接口契约 / 修正项 / 跨模块契约全 1 分）。
- **Phase 1 完整性**: 区间 10 文件 +419/−52（3 代码 +33/−3、测试 **+259**、6 文档）；代码 7 hunk；计量键 agents 1 / V2 0；新增 logger +1（executor 守卫）/ raise 0 / except 0 / 删除 def 0；零改动面零命中。
- **Phase 2 保真度**: IMPL §4 四规格独立读码逐字吻合（`is_valid_price` L153-161 / 守卫 L308-315 早于 amount L327 与 add_trade L350 / agents 过滤 L511-514 / V2 过滤 L810-813）；§11.4 漂移表 18 项逐项复核吻合。审计脚本首跑「order ok False」系正则首匹配命中 next-day 路径伪影，手工核验队列路径真实顺序正确。
- **Phase 3 必要性**: 7 hunk 逐一归因 §4.1/§4.2/§4.3①②/§4.4①②，**零游离行**。
- **Phase 4 语义**: 守卫语义 / 重试生命周期（V5 实证 8 日排空）/ 计量不对称 / 合法价不变（golden 13 零重录 + 731 全绿）/ 双层防线（B3t 红态实证 D1 先行兜底）——五面裁决成立。
- **E1-E5 门禁独立复跑（全量重跑）**: pytest **748 passed**（64.53s）/ P-033 套件 **17 passed** / black **120 unchanged** / mypy **37 files 0** / 回归子集 `-k "golden or p027 or p029 or p031 or p033"` **74 passed**（13+24+11+9+17 口径精确）/ tests .py **83** / AST **22** / `core/` 新增 except **0** / CI 两跑 success。
- **盲区扫描**: 本批新增面（agents / execution / 测试文件）严格启发 **0 命中**，零新增静默路径；engine_v2 浮出两处**既有 typed except**（L597 / L1028，显式降级语义，早于本批）——登记对账（O-R5-P033-1）。
- **发现分级**: **0 P0/P1/P2 + 1 P3 当轮修正（F-R5-P033-1：测试文件净行数 +203→+259，非空行计数偏差，P-031 F-R5-P031-1 同型，IMPL §11.2 + 本节已更正）+ 1 观察**。
- **结论**: **pass——P-033 批次关闭**。未决 U-P033-1（R3 告警文案 T3）/ U-P033-2（BUY 现金夹紧）/ U-P033-3（账目层守卫，不采纳）随批归档。
- **提交与 CI**: 提交 `61e8f97`（3 文件 **+123/−6**：CHECKLIST §10 终审记录 + 签字表 Step 10 回填 + 头部状态批次关闭；IMPL §11.2 +259 更正；PROGRESS §1.4 done + §3.38.9）→ CI run `43913759781` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。
- **交付物**: 批次总结报告 [SUMMARY_p033](SUMMARY_p033_pending_order_price_validation.md)（§1-§10 全景：缺陷谱系与治理链、守卫单点 + 双层防线落点、17 实例三批红绿与门禁、13 P3 + 19 观察台账、20 提交链 + 13 CI、边界遗留与启示）——批次归档收口；提交 `94a6243` → CI run `43916771847` **success**（3.10 / 3.11 / 3.12 三 job 全绿，EXIT=0）。

---

### 3.39 P-034 台账收口 · 价格差异校验守卫 · CI 锁门禁（Step 1 取证，2026-11-17）

- **触发**: 用户裁决「按建议执行 P-034 = 三件合批走完十步」；三件来源 = ① U-P033-1（R3 `close=0` 告警文案）② U-P024-2（CI `uv lock --check` 门禁）③ PROGRESS §1.4 台账三缺口（P-030/P-032 同型第三次）。
- **判档（当轮修正）**: 待办分析曾称「T3 零行为风险档」，但任务 C = **新增 CI 门禁** → SPEC_PROCESS §批次档位 判档规则 2「新增 / 删除 / 弱化任何门禁 → 一律 T1」**强制升级**，且改动路径含 `.github/workflows/`（Layer-1）→ 整批 **T1**，四文档 + 8 道 Review 全量不裁剪。
- **Step 1 探针（`%TEMP%\p034_step1_probe.py`，Python312）**: R3 差异校验六形态实测——**R1 新证（P3 结构性隐患）** `close_price=0.0`（Python float）→ `abs(10.0-0.0)/0.0` 抛 `ZeroDivisionError` → 被 L359 `except Exception` 捕获 → **合法价订单 `success=False`**（诊断代码吞单）；**R2** `np.float64(0)` → `inf` → 「差异=inf%」告警噪声（U-P033-1 原范围）；**R3 新形态** `close=NaN` / `-5.0` → 比值 `nan` / `-3.0` → `> 0.1` 恒 False → **校验静默失效**；合法价对照（`close=10` / `close=8`）逐字正确；`open=NaN, close=0` 由 P-033 守卫先行拦截（双层防线不受影响）。
- **R1 可达性判定（诚实降级 P3）**: 三引擎全部 8 个 `execute_order` 调用点的 `close_price` 均来自 pandas 横截面 `.loc[date]`（`np.float64`）→ numpy 除零返回 `inf` 不抛 → **生产不可达**；R1 仅在外部直接调用 / 未来新调用方传入 Python float 时触发。修复不因此降级（观测逻辑不应有副作用，成本 1 行）。
- **任务 C 基线**: `uv 0.11.14` + `uv lock --check` **exit 0**（148 packages / 25ms）；`uv.lock` `version = 1` / `revision = 3` / `requires-python = ">=3.10"`；CI `tests.yml` 单 job（matrix 3.10/3.11/3.12）+ `pip install ".[dev]"`，**零 uv 步骤** → 锁漂移无拦截。
- **任务 A 缺口（8 处）**: U-P033-1~3 未建行 / U-P014-1·U-P014-3·U-P015-1·U-P016-1 仅存于批次文档 / U-008 与 U-P021-2 双源同项；处置 = U-P033-1 本批关闭、U-P033-2 + U-P014-3 并入 U-P031-2 单一跟踪源、U-P033-3 标「已裁决不采纳」、其余建行、U-008 标「已合并至 U-P021-2」。
- **根因纪律（新增 D5）**: 三次同型（P-030 → P-032 → P-034）的成因均为「批次关闭只写 §3.x 正文、不建 §1.4 行」→ 批次关闭动作清单新增一项「本批新增 U-\* / O-\* 是否已在 §1.4 建行」。
- **负向发现六项**: N1「R3 仅文案噪声」部分不成立（Python float 形态吞单）/ N2「生产可触发 R1」不成立（全 `np.float64`）/ N3「P-033 守卫已覆盖 close 无效」不成立（守卫判执行价，close 仅参与诊断）/ N4「既有测试依赖 close=0」不成立（grep 零命中）/ N5「CI 加 uv 影响测试 job」不成立（独立 job）/ N6「`--check` 受 Python 版本影响」不成立（uv 二进制，钉版本规避）。
- **下一 Step**: ~~Step 2 独立 Review~~（已完成，见下）

### 3.39.1 P-034 Step 2 独立 Review 记录（2026-11-17）

- **基座披露**: 复审基座 **DeepSeek-V4.1-Flash = 作者同源** → **RULE-5 异构条件不成立**，按 P-032 先例执行**同基座独立复审**（RULE-4 单视角披露），异构终审登记 **U-P034-3**（须非 DeepSeek 基座）。复审对象 `279c86a`。
- **E1 锚点十二项全命中**: 差异校验 L316-324 / P-033 守卫 L308-315 在前 / `except` L359 覆盖 / `_get_execution_price` 五分支（OPEN 无 float 转换、VWAP 聚合、CUSTOM 仅判 `>0`）/ V2 L770-773·L804-808·L820 / agents L489·L509·L525 / agent_framework L1345·L1420 / `tests.yml` L9-46 零 uv / `uv.lock` 头三字段。
- **E2 探针重放**: 十场景（六形态）读数与 Step 1 §5 **逐字一致**。
- **E3 独立探针四项新证**: **C1** `is_valid_price` 12 值语义表（无效 8 全 False / 合法 4 全 True，含 `1e-9` 零误伤）/ **C2** pandas 取值形态——Series 索引 → `np.float64`，**`to_dict()` / `dict(items())` → Python `float`**；`np.float64 / Python 0.0` = `inf`（不抛），`Python / Python 0.0` 才抛 → **R1 可达性对写法敏感**（F-S2-P034-1 当轮回写 §2.2）/ **C3** M-A 等价性——合法 close 三例 `old == new` 逐位一致、无效四例 SKIPPED / **C4 锁漂移检出实证**——临时目录改 `numpy>=1.23.0`→`>=1.24.0` → `uv lock --check` **exit 1**（文案「The lockfile at 'uv.lock' needs to be updated, but '--check' was provided」），副本未改 exit 0 → **门禁可真实变红**（P-024 假门禁教训正面实证）。
- **六项裁决**: ① 判档 T1 **成立**（CI 门禁 ∈ 判档规则 2 明列）② R1 **维持 P3**（C2 精化后按现行代码可达性）③ M-A **零合法价差异** ④ 保留 `is not None` **成立**（mypy 窄化必需；`TypeGuard` 需改 P-033 已验收签名 → 拒绝）⑤ CI 独立 job **成立**（1 次 vs matrix 3 次），`setup-uv` 版本真实性交 Step 6 ⑥ 台账处置**合先例**（P-028 / P-030 / P-032 / P-025-4）。
- **发现分级**: **0 P0/P1/P2 / 1 P3 当轮回写（F-S2-P034-1）/ 4 观察**（O-S2-P034-1 `RUST_LOG=info` 致 131KB INFO 输出 / O-S2-P034-2 `setup-uv` 版本待 Step 6 / O-S2-P034-3 外部调用面 / O-S2-P034-4 `bool` vs `TypeGuard`）。
- **结论**: **pass**——准予进入 **Step 3 DESIGN**；前置条件四项（M-A 形态 / CI 独立 job + 禁 `|| true` + Step 6 核验 / 测试规格覆盖 C1·C3·三类红态 / 台账 8 处处置）。

### 3.39.2 P-034 Step 3 DESIGN 记录（2026-11-17）

- **作者基座**: DeepSeek-V4.1-Flash（= Step 1/2 同源；Step 4 须异构，若同基座则披露 + 预留 U-P034-3）。基线 HEAD `47b7430`；[DESIGN_p034](DESIGN_p034_ledger_diff_guard_and_lock_gate.md) 完稿（D1-D4 / I1-I6 / V1-V5 **12 实例** / B1-B4 回退点 / 4 观察）。
- **D1 差异校验守卫**: `if close_price is not None and is_valid_price(close_price):` 包裹 L318-324；保留 `is not None` **仅为 mypy 类型窄化**（`is_valid_price` 返回 `bool` 非 `TypeGuard`）；无效 close **静默跳过**（不计算 / 不告警 / 不改成交）；告警文案与 10% 阈值逐字不变。
- **D2 CI 锁门禁**: 新增独立 job `lock-check`（**不进 matrix**）→ `astral-sh/setup-uv@v6` + `version: "0.11.14"` + `enable-cache: true` + `uv lock --check`；**禁 `|| true`**（P-024 假门禁教训）；测试 job 零改动（仍 `pip install ".[dev]"`）；降级链 `pip install uv==0.11.14`。
- **D3 台账 8 处**: U-P033-1 → done（D1 承接）/ U-P033-2 + U-P014-3 → 合并至 U-P031-2 / U-P033-3 → 已裁决不采纳 / U-P014-1·U-P015-1·U-P016-1 → 建行 pending / U-008 → 合并至 U-P021-2；附则「批次关闭动作清单须检查 U-\* / O-\* 建行」。
- **红态口径精化（自查，P-033 F-S8-P033-2 教训直接应用）**: V1 六参数中仅 **2 红**（`0.0` 抛异常吞单 / `np.float64(0)` 产生 `inf%`），其余 4 例（`nan` / `-5` / `inf` / `-inf`）**现状即无告警**——R3 的「静默」无法从外部与「跳过」区分，如实归为**回归保护**；V4 **1 红**；V2/V3/V5 全通过 → **全批 3 红 / 9 通过**。不伪造红态（P-031 F-S9-P031-3 先例）。
- **门禁预测**: 748 → **760**（+12）/ tests 文件 83 → **84** / black 120 → **121** / mypy 37 files 0 / golden 13 零重录 / AST 22。
- **不改项（D4）**: `TypeGuard` 改造 / 阈值可配置 / 文案格式 / `uv export`·`uv sync` / §1.4 全表重构——五项均拒绝并留理由。
- **下一 Step**: **Step 4 独立 Review**（RULE-5 要求异构基座）；复核重点六项（D1 等价性与 mypy / D2 action 版本真实性 / D3 处置完整性 / V1-V5 覆盖与红态豁免 / 门禁推算 / 静默观测缺口披露）。

### 3.39.3 P-034 Step 4 独立 Review 记录（2026-11-17）

- **基座披露**: 复审基座 **DeepSeek-V4.1-Flash = 作者同源** → RULE-5 异构不成立，**同基座独立复审**（RULE-4 披露）；异构终审仍由 **U-P034-3** 跟踪。复审对象 `8f7f05a`。
- **E1 锚点八项全命中**: 差异校验 L316-324 / P-033 守卫 L308-315 / `is_valid_price` L153-161 / `execute_order` 签名 L280 / `tests.yml` L9-46 / `uv.lock` 头 / 台账三处位置 / 红态口径表自洽。
- **E2 外部事实核验三项**: ① **mypy 窄化正反例**——`good`（`is not None and is_valid_price`）**0 error**、`bad`（仅 `is_valid_price`）**2 errors**（`Unsupported operand types for / ("float" and "None")`）→ 保留 `is not None` **是必需而非冗余**（机械证据）；② `gh api` 实测 **`setup-uv` 最新 v10.3.3**（原稿 `@v6` 过时）+ **uv `0.11.14` 命中**；③ v10 `action.yml` 中 `enable-cache` 语义为 `'auto'` → 省略该输入。
- **六项裁决**: ① D1 写法成立且必要 ② **D2 原稿错误已修正**（`@v6` → `@v10.3.3`）③ D3 与 Step 1 §2.1 一一对应、无新增散落 ④ V1-V5 覆盖 R1/R2/R3/合法价/`None`/P-033 交互，红态 3 / 通过 9 自洽 ⑤ 门禁推算全对（760 / 84 / 121 / 37 / 13 / 22）⑥ 静默观测缺口已披露（R-P034-1）。
- **发现分级**: **0 P0/P1 / 1 P2 当轮回写（F-S4-P034-1 `setup-uv@v6` 过时 + `enable-cache` 语义变化）/ 3 观察**（O-S4-P034-1 `quiet` 输入 / O-S4-P034-2 `version-file` / O-S4-P034-3 `1e-9` 边界）。
- **结论**: **pass**——准予进入 **Step 5 IMPL**；前置条件四项（D1 不得省略 `is not None` / D2 `@v10.3.3` 禁 `|| true` / 12 实例 + 红态 3F/9P 逐批留证 / 台账与 CHANGELOG·ARCHITECTURE 在 B3 回写）。

### 3.39.4 P-034 Step 5 IMPL 记录（2026-11-17）

- **作者基座**: DeepSeek-V4.1-Flash（= 上游同源；Step 6 须异构，若同基座则披露）。基线 HEAD `a0db635`；[IMPL_p034](IMPL_p034_ledger_diff_guard_and_lock_gate.md) 完稿（B1-B4 / §4 逐文件锚点 / §5 V1-V5 12 实例 / §6 四 fixture / §7 七项低效排除 / §8 回退点 / §9 三项实施期裁决）。
- **B1 代码规格**: `core/execution.py` L316-317 → 注释改「P-034 D1：价格合理性检查（close 无效时跳过——避免 inf 噪声 / 除零吞单 / NaN 静默）」+ 条件改 `close_price is not None and is_valid_price(close_price)`；L318-324（ratio / 阈值 / warning）**逐字不动**；估 **+2/−1**。
- **B2 CI 规格**: `tests.yml` 末尾新增 `lock-check` job（`astral-sh/setup-uv@v10.3.3` + `version: "0.11.14"`，**省略 `enable-cache`**，`uv lock --check`，**禁 `|| true`**）；`test` job 逐行不动；估 **+12/−0**。
- **B3 台账规格（8 处逐行文本已定稿）**: 新增 **7 行**（U-P033-1 done / U-P033-2 已合并 / U-P033-3 已裁决不采纳 / U-P014-1 pending / U-P014-3 已合并 / U-P015-1 pending / U-P016-1 pending）+ U-P031-2 行尾补注「单一跟踪源」+ 旧表 U-008 行尾补注「并入 U-P021-2」= 8 处处置全部落位。
- **B3 同步**: `CHANGELOG [Unreleased] Changed` 首条（价格差异校验守卫 + CI 锁门禁，748 → 760）+ `ARCHITECTURE §9.2` L335「CI 使用 pip，不校验锁」订正为「`lock-check` job 以 `uv lock --check` 校验（失败即红）」。
- **测试规格**: V1 无效 close 六参数 / V2 合法三参数（`8.0`→25.00%、`7.0`→42.86%、`10.5`→零）/ V3 `None` / V4 R1 吞单 / V5 P-033 交互；fixture 四项独立、零 `unittest.mock`。
- **红态预算**: B1t 首跑 **3 failed / 9 passed**（V1 的 `0.0` 与 `np.float64(0)` + V4）；其余 9 例为回归保护，**不得**把四例「静默」误报为红态。
- **下一 Step**: **Step 6 实施 Review**（RULE-5 要求异构基座）；复核重点六项（守卫条件 / 单一来源 1 定义 4 调用 / CI job 形态 / 台账 8 处 / 门禁推算 / 红态 3F/9P 口径）。

### 3.39.5 P-034 Step 6 实施 Review 记录（2026-11-17）

- **基座披露**: **DeepSeek-V4.1-Flash = 作者同源** → RULE-5 异构不成立，**同基座独立复审**（RULE-4）；异构终审仍由 **U-P034-3** 跟踪。复审对象 `05778d1`。
- **E1 锚点十项全命中**: L316/L317 / L318-324 / `is_valid_price` L153-161 / `execute_order` L273·L280 / `tests.yml` L9-46 / `uv.lock` 头 / §1.4 三处（L81·L75·L158）/ CHANGELOG `### Changed` / ARCHITECTURE §9.2 L335 / golden 7 json。
- **E2 门禁基线独立复测（四项）**: pytest **748 passed**（172 warnings，49.67s）/ black **120 unchanged** / mypy **37 files 0** / `tests/` .py **83**（`*.py` 全量）/ **80**（`test_*.py`）。
- **E3 红态预览（`%TEMP%\p034_step6_red_probe.py` 模拟 12 实例，不改代码）**: **3 failed / 9 passed**——失败三例 = `V1[python-0.0]`（`success=False`/`trades=0`/`errors=1`）、`V1[np-0]`（`diff_warns=1` `inf%`）、`V4[close=0.0]`（吞单）；其余 9 例（V1 `nan`/`neg`/`inf`/`neg_inf` + V2×3 + V3 + V5）全部通过 → 与 IMPL §3 红态预算**逐项吻合**。
- **六项裁决**: ① 守卫条件规格精确 ② 单一来源 1 定义（实施后 3 → 4 调用）③ CI job 形态成立（`@v10.3.3` / 无 `enable-cache` / 无 `|| true`）④ 台账 8 处规格完整可落地 ⑤ 门禁推算全对（760/84/121/37/13/22）⑥ 红态 3F/9P 经 E3 实证、四例回归保护未伪造。
- **发现分级**: **0 P0/P1/P2 / 1 P3 当轮回写（F-S6-P034-1 `tests/` .py 计数口径未注明——`*.py` 83 vs `test_*.py` 80，§1 已补注）/ 2 观察**（O-S6-P034-1 V1/V4 断言重叠 / O-S6-P034-2 `np-0` 的 `RuntimeWarning` 修复后应消失）。
- **结论**: **pass**——准予进入 **Step 7 CHECKLIST**；前置条件三项（12 实例口径 + 红态 3F/9P 与四例回归保护登记 / 门禁实测引用 §11.2 并注明 `.py` 全量口径 / Step 9 红绿须与 E3 逐项对拍）。

### 3.39.6 P-034 Step 7 CHECKLIST 编制记录（2026-11-17）

- **作者基座**: DeepSeek-V4.1-Flash；基线 HEAD `8f65170`；[CHECKLIST_p034](CHECKLIST_p034_ledger_diff_guard_and_lock_gate.md) 完稿（五组 **37 项**：A 8 / B 5 / C 7 / D 6 / E 11，机械计数）。
- **分组口径**: **A** = B1 差异校验守卫（DESIGN-D1 → V1/V3/V4/V5）；**B** = B2 CI `lock-check`（DESIGN-D2）；**C** = B3 台账 8 处 + CHANGELOG + ARCHITECTURE（DESIGN-D3）；**D** = 不变式 I1-I6；**E** = 测试/门禁/治理。
- **基线实测（Step 6 §11.2 @`05778d1` 代码面）**: pytest **748** / `tests/` .py **83**（**口径 = 全部 `.py`**；`test_*.py` 80）/ black **120** / mypy **37 files 0** / golden 13 用例（7 json）/ AST **22**。
- **零预填纪律（RULE-1）**: 37 处实测单元格全部 `[待 Step 9]`；§6 计数与分组机械相加一致（8+5+7+6+11=37）。
- **Step 6 前置条件三项落实**: ① 12 实例口径在 E1 + §6 双落点，红态 3F/9P 与四例回归保护在 E2 显式登记；② 门禁实测引用 §11.2 并注明 `.py` 全量口径（F-S6-P034-1）；③ E2 固化 Step 9 红绿须与 §11.3 E3 逐项对拍。
- **ID 规范**: 组标题一律标 `DESIGN-D*`，避免与本文件 D 组（不变式）同字母碰撞（P-033 F-S8-P033-3 教训）。
- **下一 Step**: **Step 8 一致性 Review**（RULE-5 异构优先；同基座则披露）；交接七项（口径一致性 / 两套 ID / 顺序敏感四项 / 红态豁免 / `.py` 口径 / black 先行 / CI action 版本）。

### 3.39.7 P-034 Step 8 一致性 Review 记录（2026-11-17）

- **基座披露**: **DeepSeek-V4.1-Flash = Step 7 同源** → RULE-5 异构不成立，**同基座独立复审**（RULE-4）；异构终审由 **U-P034-3** 跟踪。复审对象 `0285f25`；方法 = 独立机械脚本（`%TEMP%\p034_step8_check.py`）五项 + 对齐矩阵七项。
- **E1 机械五项全过**: M1 链接 3 / 0 broken；M2 **37 行 / 37 唯一**、分组 **A8+B5+C7+D6+E11** 与 §6 精确一致；M3 计数自洽（37×9 / 12 实例×3 / 748×4 / 760×4 / 84×3 / 121×3 / 37 files 0×3 / 22×5 / 红态两写法各 1）；M4 `[待 Step 9]` 字面 **39** = 37 单元格 + 规则行 1 + §6 标签 1；M5 签字表四行齐备。
- **E2 对齐矩阵 A-G 全过**: A 12 实例三处一致 / B 门禁链三处一致（含 `.py` 全量口径注）/ C 台账 8 处三处一致 / D 红态 3F/9P 与 IMPL §11.3 逐项对应 / E 两套 ID 无裸引用（`DESIGN-D*` 前缀已落实）/ F 顺序敏感四项均落验收项 / G 基线引用链成立（`05778d1..8f65170` docs-only）。
- **发现分级**: **0 P0/P1/P2 / 1 P3 当轮修正（F-S8-P034-1：§6 未列明 `[待 Step 9]` 字面 39 的构成 → 当轮补注账目）/ 2 观察**（O-S8-P034-1 红态两种写法并存 / O-S8-P034-2 签字表占位回填）。
- **结论**: **pass**——四文档口径闭环，37 项验收可执行，准予进入 **Step 9 TDD**；前置条件四项（红态 3F/9P 逐例留证 / 顺序敏感四项 / 台账与同步文档在 B3 回填 / black 先行 + CI 四 job success）。
- **下一 Step**: **Step 9 TDD**。

### 3.39.8 P-034 Step 9 TDD 实施记录（2026-11-17）

- **执行基座**: DeepSeek-V4.1-Flash；基线 HEAD `642ec60`；Python312 + `MPLBACKEND=Agg`。
- **红→绿（F5 两读数）**: 红 = **3 failed, 9 passed, 1 warning**——`[python-0]`（`assert False is True`）/ `[numpy-0]`（`差异=inf%` 告警残留）/ `v4_zero_close_not_swallowed`（`assert False is True`）；绿 = **12 passed in 0.56s**。红态三例与 IMPL §11.3 E3 预览逐项一致；九例回归保护红态即通过（未伪造红态）。
- **改动面（8 文件 +316/−48，`git diff --numstat 642ec60..de0268d` 实测）**: `core/execution.py` **+2/−2**（L316 注释 + L317 条件）/ `tests.yml` **+14/−1**（`lock-check` job）/ `tests/test_p034_price_diff_guard.py` **+136**（新增，5 函数 12 实例）/ `CHANGELOG` +2/−1 / `ARCHITECTURE` +1/−1 / `PROGRESS` +24/−3 / `CHECKLIST` +92/−40 / `IMPL` +45。
- **门禁（全绿）**: pytest **760 passed**（43.53s）/ `tests/` .py **84**（`test_*.py` 81）/ black **121 unchanged** / mypy **37 files 0** / golden **13 passed 零重录**（747 deselected）/ AST `except Exception` **22** / `core/` 新增 except **0** / `git diff` 签名删除 **0** / `uv lock --check` **exit 0** / 回归子集 `-k "golden or p027 or p029 or p031 or p033 or p034"` **86 passed**（13+24+11+9+17+12 口径精确）。
- **单一来源**: `is_valid_price` **1 定义**（execution L153）+ **4 调用**（execution L309 / **L317 新增** / agents L512 / engine_v2 L811）——AST 实测。
- **顺序敏感四项**: L316 注释 → L317 条件 → L318 ratio；`is not None` 在 `and` 左侧；YAML `jobs = ['test', 'lock-check']`；台账 §1.4 L82-88。
- **台账 8 处落地**: 新增 7 行（U-P033-1 done / U-P033-2 合并 / U-P033-3 不采纳 / U-P014-1 / U-P014-3 合并 / U-P015-1 / U-P016-1）+ U-P031-2 与旧表 U-008 行尾补注。
- **实施期发现**: **F-S9-P034-1（P3）** CHECKLIST E8 判据「≥ 74 passed」为下限判据，无法检出 p034 的 12 例漏跑 → 当轮修正为「**86 passed**」精确等值；F-S9-P034-2（观察）新测试首轮被 black 重排 1 文件（O-I-P034-1 预判）；O-S9-P034-1（观察）P-034 行 done 待 Step 10 置。
- **净行数自查（F-R5 教训）**: 初稿曾按估算写 `+191` / `execution +15/−1`，`git diff --cached --numstat` 实测为 **+136** / **+2/−2**，**提交前当轮更正**（§12.2 表）。
- **CHECKLIST 回填**: 36/37 已回填（E9 待 CI 回收）。
- **下一 Step**: **Step 10 ADD 审计 + RULE-5 异构终审**。

### 3.39.9 P-034 Step 10 ADD 审计 + 终审记录（2026-11-17）

- **审计基座**: **DeepSeek-V4.1-Flash = 四文档作者同源** → **RULE-5 异构条件不成立**，本轮为**同基座 ADD 审计 + 同基座终审**（RULE-4 披露）；异构终审由 **U-P034-3** 单一跟踪。审计对象区间 `fbed072..f2e719b`（9 提交，代码面集中于 `de0268d`；**U-P034-3 更正**：区间端点实测 **10** 提交，「9」与内容链 `fbed072..de0268d` 吻合——计数与 diff 两口径混用，见 §3.39.10 F-U3-P034-1）；审计时点 HEAD `f2e719b`。
- **Phase 0 质量门**: DESIGN_p034 **5/5 Tier A**（可测试约束 / 模块映射 / 接口契约 / 修正项 / 跨模块契约全 1 分）。
- **Phase 1 完整性**: 区间 **10 文件 +1425/−7**（代码 2 文件 + 测试 +136 + 文档 7；**U-P034-3 更正**：删除实测 −7，原记 −6，见 §3.39.10）；代码 hunk **2**（`execution.py @@ -313,8 +313,8` 条件替换 / `tests.yml @@ -43,4 +43,17` 新增 job）；代码面新增 `raise` / `except` / `logger.` 均 **0**；公开签名删除 **0**；零改动面零命中；本批零计量键。
- **Phase 2 保真度**: §4.1 条件 hunk 与 IMPL 规格逐字一致（L318-324 零改动）；§4.2 CI job 逐字（`@v10.3.3` / `version: "0.11.14"` / 无 `enable-cache` / 无 `\|\| true`）；§4.3 台账 8 处落位；§4.4/§4.5 文档同步；§12.2 净行数表与 `git diff --numstat 642ec60..de0268d` 逐文件吻合（+316/−48）。
- **Phase 3 必要性**: **2 hunk 零游离**——分别归因 DESIGN-D1（差异校验条件）与 DESIGN-D2（CI job）。
- **Phase 4 语义**: 守卫语义（诊断与决策解耦，不改变成交）/ 观测语义（合法价告警逐字保留，无效 close 安静跳过且已披露）/ 门禁语义（失败即红，C4 实证 exit 1）/ 台账语义（三源收敛 + 不采纳标注 + 双源合并）/ 复用语义（`is_valid_price` 1 定义 4 调用）——五面成立。
- **E1-E5 门禁独立复跑（全量重跑）**: pytest **760 passed**（68.17s）/ black **121 unchanged** / mypy **37 files 0** / 回归子集 `-k "golden or p027 or p029 or p031 or p033 or p034"` **86 passed**（13+24+11+9+17+12）/ `uv lock --check` **exit 0** / CI run `43923154391` 四 job（`lock-check` + 3.10/3.11/3.12）全 success。
- **盲区扫描**: 本批新增面（execution L316-324 前置 `if` / 新测试文件 / workflow 非 Python）**零新增静默路径**；既有浮出无新增（AST 十口径恒 22）。
- **发现分级**: **0 P0/P1/P2 + 1 P3 当轮修正（F-R5-P034-1：`O-P034-3` 引用幻觉——DESIGN §9.3/§9.4 与 CHECKLIST E11 引用从未定义的 `O-P034-3`，实为 `O-S4-P034-3`；三处已改）+ 2 观察**（O-R5-P034-1 `tests.yml` 无末尾换行与原文件一致非回归 / O-R5-P034-2 五轮复审全同基座，RULE-5 全程未满足 → U-P034-3）。
- **结论**: **pass——P-034 批次关闭**。未决 U-P034-1（`setup-uv` 维护）/ U-P034-2（外部调用面）/ **U-P034-3（RULE-5 异构终审预留）** 与 `R-P034-1~3` / `O-P034-1~2` / `O-S4-P034-1~3` / `O-R5-P034-1~2` 随批归档，触发条件不变。
- **提交与 CI**: 提交 `499524e`（3 文件 **+113/−6**：CHECKLIST §11 + 签字表 + 头部批次关闭；DESIGN 两处 `O-S4-P034-3` 修正；PROGRESS §1.4 done + §3.39.9）→ CI run `43924423589` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿，EXIT=0）。

### 3.39.10 P-034 U-P034-3 异构终审记录（2026-11-17）

- **终审基座**: **GLM-5.3-Flash ≠ 四文档作者与五轮复审者（Step 2/4/6/8/10）DeepSeek-V4.1-Flash** → **RULE-5 异构条件成立**，本节为 U-P034-3 预留的补做终审（先例 U-P032-1 同型；P-034 全程首个异构审查）。复审区间 `fbed072..7082c7a`（**12 提交**，`git rev-list --count` 实测 = 9 内容链 `fbed072..de0268d` + `f2e719b` + 终审记录 `499524e` + CI 回填 `7082c7a`）；复审时点 HEAD `7082c7a`。
- **E1 代码锚点重放**: execution L316-317 条件（`is not None` 在 `and` 左侧，mypy 窄化保留）/ L318-324 逐字未动 / P-033 守卫 L308-314 在前 / `is_valid_price` L153-161 未动；tests.yml `lock-check`（`@v10.3.3` + `version: "0.11.14"`、无 `enable-cache`、无 `\|\| true`）/ `test` job L9-46 逐行未动——全一致。
- **E2 diff 面核验**: 区间 12 提交；代码面新增 `raise` / `except` / `logger.` 全 **0**；公开签名删除 **0**；零改动面零命中。**发现 F-U3-P034-1（P3）**：§11.2 / §3.39.9「审计区间 9 提交 / −6」与区间端点实测不符——`fbed072..f2e719b` 实测 **10 提交、+1425/−7**，「9」仅与内容链 `fbed072..de0268d` 吻合（计数按内容链、diff 按区间端点两口径混写，同基座终审漏检）；两处当轮补正。
- **E3 门禁独立复跑**: pytest **760 passed** / black **121 unchanged** / mypy **37 files 0** / 回归子集 `-k "golden or p027 or p029 or p031 or p033 or p034"` **86 passed** / P-034 套件 **12 passed** / `uv lock --check` **exit 0**；CI run `43925230603`（`7082c7a`）四 job（`lock-check` + 3.10 / 3.11 / 3.12）全 success。
- **E4 运行期复验（独立探针，本基座编写）**: `%TEMP%\p034_u_p0343_probe.py` **7/7 PASS**——R1 吞单修复（`success=True trades=1 errors=0`）/ R2 噪声消除（`diff_warns=0`）/ R3 无效 close 静默跳过 / 合法价 25.00% 告警保留 / None 回归 / P-033 守卫交互（`success=False guard=1`）/ `is_valid_price` 语义 8/8。
- **E5 F-R5-P034-1 修正复核**: `O-P034-3` 现存 5 处命中（CHECKLIST E11 行 / 签字表 Step 10 行 / §11.8 F-R5-P034-1 行、PROGRESS P-034 行 / §3.39.9 发现分级行）全为修正历史合法引用；DESIGN §9.3 / §9.4 裸引用清零（均改 `O-S4-P034-3`）。
- **发现分级**: **0 P0/P1/P2 + 2 P3 当轮修正 + 1 观察**——F-U3-P034-1（审计区间记录口径混用 → CHECKLIST §11.2 与本档 §3.39.9 补正）/ F-U3-P034-2（**D5 派生纪律执行缺口**：U-P034-1/2/3 仅散落 §3.39.9 正文未在 §1.4 建行，散落正文同型第四次 → 本档 §1.4 建三行，其中 U-P034-3 done）/ O-U3-P034-1（终审区间 12 > 审计区间 10，差额 2 提交为审计后流程提交，正常时序）。
- **结论**: **pass——U-P034-3 关闭，P-034 过程链全闭合**（Step 1-10 + 五轮同基座复审 + 同基座终审 + 异构终审）；两项 P3 均为文档记录缺陷、零代码影响，批次维持关闭。
- **提交与 CI**: 提交 `cf13f98`（2 文件 **+53/−7**，docs-only：CHECKLIST §12 + §11.2 补正 + 签字表 + 头部状态；本档 §1.4 三行建行 + §3.39.9 补正 + §3.39.10）→ CI run `43929524333` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。
- **交付物**: 批次总结报告 [SUMMARY_p034](SUMMARY_p034_ledger_diff_guard_and_lock_gate.md)（§1-§10 全景：R3 三形态与三件合批谱系、D1-D4 设计口径与七项低效排除、12 实例红态 3F/9P 与门禁 760、1 P2 + 7 P3 + 23 观察台账、14 提交链 + 14 CI、边界遗留与六条启示）——批次归档收口；提交 `be429b8`（2 文件 **+305/−0**）→ CI run `43931900297` **success**。

### 3.40 P-035 台账同步（T3 轻批，2026-11-17）

- **触发**: 2026-11-17 待办优先级分析（§1.4 全表盘点 **31 项 pending**）发现 **U-P024-2 状态失效**——该项即 P-034 任务 B「CI 增加 `uv lock --check` 门禁」，已完整落地（[tests.yml](../.github/workflows/tests.yml) `lock-check` job：`astral-sh/setup-uv@v10.3.3` + `version: "0.11.14"` + `uv lock --check`，无 `|| true`），且自首跑 `43923154391` 起每个 CI run 的该 job 全部 success（P-034 阶梯 14 run + SUMMARY_p034 2 run），但台账仍标 `pending`。
- **归因**: P-034 DESIGN-D3 的八处收口清单为「U-P033-1 done / U-P033-2·U-P014-3 合并 / U-P033-3 不采纳 / U-P014-1·U-P015-1·U-P016-1 建行 / U-008 合并」——**不含本批实现项自身**。原 D5 纪律只覆盖「本批新增 U-\*/O-\* 须建行」，未覆盖「本批实现/承接的既有项须转 done」。同型缺口第 5 次（P-030 / P-032 / P-034 / F-U3-P034-2 / 本次）。
- **档位**: **T3**（纯文档：零代码 / 零测试 / 零门禁变更；仅 PROGRESS + CHANGELOG + DESIGN_p034 附则）。
- **变更**: ① `U-P024-2` → **done**（P-034 承接；C4 实证门禁可红 / 16 run 全绿）；② `U-P021-1`（已合并至 U-P024-2）追加关闭指针注；③ **D5 派生纪律扩展**——批次关闭动作清单定为两项：**(a)** 本批新增 U-\*/O-\* 是否已在 §1.4 建行；**(b)** 本批实现/承接的既有台账项是否已转 done / 已合并；④ [CHANGELOG](../CHANGELOG.md) `[Unreleased] Changed` 追加本批条目。
- **核验**: §1.4 pending 计数 **31 → 30**（`Grep` 机械复测）；U-P024-2 状态字段为 `done`；D5 扩展文本落于 DESIGN_p034 D3 附则 + 本节两处。
- **门禁持平（实测 @ 修改前工作区全绿态）**: `pytest -q` **760 passed**（172 warnings，51.38s）/ `black --check core tests` **121 unchanged** / `mypy --explicit-package-bases --check-untyped-defs core` **37 files 0 error**——零代码变更，读数与 P-034 终态一致。
- **提交与 CI**: 提交 `c8fa759`（3 文件 **+15/−2**，docs-only：PROGRESS §1.4 U-P024-2 done + U-P021-1 关闭指针 + P-035 行 + §3.40 / DESIGN_p034 D3 附则扩展注 / CHANGELOG 条目）→ CI run `43934945348` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.1 P-036 Step 1 调研（U-P024-3 mypy 检查面取证，2026-11-17）

- **触发**: 用户「启动 U-P024-3 mypy 检查面扩展取证批」；上游 = U-P024-3（检查面）/ U-P024-4（filter 21 errors）/ U-P024-1（版本上限）。
- **判档**: **T1**——SPEC_PROCESS 判档规则 2 强制升级（扩面 = 变更 CI 门禁判据；即便取证结论为「不扩面」，评估已触达门禁真值面），禁止降 T3。
- **取证环境**：主环境 mypy **2.1.0** / pandas 2.2.3 / py3.12.10；CI（run `43934945348` 安装日志实证）mypy **2.4.1** / pandas **3.1.1** / numpy 2.4.6 / pydantic 2.14.3；隔离复刻 venv `%TEMP%\p036ci2`（`pip install -e ".[dev]"`，版本与 CI 一致）。
- **保真校验（关键）**: 隔离 venv 原样复刻 CI 命令 `mypy --explicit-package-bases --check-untyped-defs core` → **`Success: no issues found in 37 source files`**，与 CI 日志逐字一致 → 扩面读数可信。
- **读数（CI 等价口径）**: 全候选 **129 errors / 25 files**（保留 `filter.*` 豁免则 **108 / 18**）；按目录 `agents` **94**（占 73%）/ `filter` 21 / `scripts` 5 / `cli.py` 3 / `strategy_evaluation` 3 / `order_strategy` 2 / `batch_backtest` 1；`core`(37) · `web`(9) · `factor_library`(2) **0**。错误码：`union-attr` **50** / `no-any-return` 34 / `var-annotated` 11 / 其余 34；Top 文件 `guru_agent_v2` 26 / `agent_framework` 17 / `universe_filter_clean` 13。
- **R1 机制实锤**: 同一配置仅换 mypy 版本——**2.1.0 下 `core` = 0；2.4.1 下 `core` = 21 errors / 7 files**（被 follow 的 `filter/` 错误计入）。**pandas 类型桩假设被证伪**：pandas 2.2.3 与 3.1.1 的 `py.typed` 均为 `False`，`dev` extras 无 `pandas-stubs`。
- **R2 归因更正**: P-024 的「X1-X4 已验证 mypy 2.1.0/2.4.1 均 0、根因 pandas 3.1.1 类型桩」**不成立**，方向相反；`filter.* ignore_errors` 实际掩盖的是 filter 自身的 21 条代码级错误。
- **R3 台账更正**: U-P024-4 前提重写（21 errors 与 pandas 版本无关）；U-P024-1 倾向由「不钉」改判为「钉上界」（版本漂移会改变门禁读数）。
- **R4 缺陷面**: 50 条 `union-attr` 为潜在 `AttributeError` 候选（样本含 `agent_framework.py` 6 处 `DataManager | None → .get_adj_price` / `UniverseFilter | None → .tradable`，与 P-029/P-031 缺陷同型）。
- **方案矩阵**: M-A 全量 / **M-B 两级分批（推荐：B1 小模块 14 + B2 agents 94 + B3 filter 21）** / M-C 仅钉版本 / M-D 扩面保留 filter 豁免；七项低效排除（含「`--follow-imports=silent` 治标」「统一 `# type: ignore`」「顺带 `strict=true`」）。
- **未决（四元块）**: U-P036-1 版本上界 / U-P036-2 filter 豁免处置 / U-P036-3 50 条 union-attr 是否全修 / U-P036-4 `tools`·`examples`·`demo`·`memory` 未覆盖。
- **产出**: [RESEARCH_p036](RESEARCH_p036_mypy_check_surface_expansion.md)（§1 四问 / §2 现状 / §3 环境矩阵 + 保真校验 / §4 两方案读数 / §5 R1-R5 + N1-N3 / §6 A-B-C 三级分类 50+30+46 / §7 方案矩阵 / §8 四元块 / §9 可重放命令 / §10 下一 Step）。
- **下一 Step**: **Step 2 Review（须异构基座）**——核验读数可重放性、R1/R2 对照实验、错误分级是否越界成结论。
- **代码面零变更**（本 Step 仅新增文档 + 台账行）；门禁读数不变 **760 / 121 / 37**。
- **提交与 CI**: 提交 `d8c1a3c`（2 文件 **+295/−3**：RESEARCH_p036 +274 / PROGRESS +21）→ CI run `43935418758` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.2 P-036 B0 子项实施（mypy 版本上界，2026-11-17）

- **触发/档位**: 用户裁决「先钉 mypy 上界」；依赖真值源变更 → **T1**（判档规则 2），作为 P-036 的 M-C 前置子项独立落地（Step 3/5/9/10 的 B0 面合并记录于 [RESEARCH_p036 §11](RESEARCH_p036_mypy_check_surface_expansion.md)）。
- **裁决**: 采纳 **`mypy~=2.4.1`**（`>=2.4.1,<2.5`）。拒绝 `<3.0`（2.x 内仍漂移，R1 已实证 2.1→2.4 改变读数）/ `==2.4.1`（冻结补丁）/ 维持无上限（D）。
- **变更面**: `pyproject.toml` 依赖行 + 三行注释（R1 锚点）；`[[tool.mypy.overrides]] filter.*` 注释更正（21 条为 filter 自身错误，非 pandas 类型桩，B3 修完移除）；`uv lock` mypy **2.1.0 → 2.4.1**（+`ast-serialize` 0.5.0→0.13.1 / `librt` 0.11.0→0.16.1，numstat **+240/−163**）；本机主环境同步升级 2.4.1。
- **验证（全绿）**: `uv lock --check` **exit 0**（148 packages）/ 门禁 `mypy core` **0 errors / 37 files** / **反证** `mypy filter` 直检 **21 errors / 7 files**（override 仍是门禁绿的唯一原因，非缺陷消失）/ `black --check core tests` **121 unchanged** / `pytest -q` **760 passed**（172 warnings，56.55s）。
- **台账**: U-P024-1 → **done**；U-P036-1 → **done**；U-P036-2~4 建行 pending（按 D5 纪律，本批新增 U-\* 全部建行）。
- **未做（显式）**: 门禁 target 未扩（仍 `core`）；`filter.*` 豁免未移除；`agents/` 等 129 条错误未触碰——留待 B1/B2/B3。
- **提交与 CI**: 提交 `76174c2`（6 文件 **+307/−167**：`pyproject.toml` +7/−2 / `uv.lock` +240/−163 / RESEARCH_p036 §11 +42 / PROGRESS +15/−2 / CHANGELOG +1 / ARCHITECTURE +2）→ CI run `43938329499` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.3 P-036 Step 2 异构 Review 记录（GLM-5.3-Flash，2026-11-17）

- **基座披露**: 复审基座 **GLM-5.3-Flash ≠ Step 1 作者 DeepSeek-V4.1-Flash** → **RULE-5 异构条件成立**（P-036 首个异构审查）。复审对象 = RESEARCH_p036 Step 1 版（`d8c1a3c`）+ B0 实施（`76174c2`）；复审时点 HEAD `ca7dd3e`。
- **E1 读数重放**: 保真校验 Success 37 files ✓；B 方案重放 **129 / 25 / 81** ✓；C 方案重放**不符**（129/25 ≠ 108/18）→ **F-S2-P036-1（P3）**：§4.2 C 方案读数是仓库 config（override 生效）口径，无 override 下 filter 21 条经 follow 仍渗入——「去目标 ≠ 去错误」，已回写 config 口径列 + 更正注（B3 移除 override 当天门禁新增 21 条须入 DESIGN 预期）。
- **E2 控变量闭合（新证，P2）**: **F-S2-P036-2**——R1「mypy 版本行为差异」被证伪。四象限实验（p036r1 = 2.1.0 / p036r2 = 2.4.1，numpy 钉 2.4.6，pandas 可切换，全部删 `.mypy_cache` 测量）：**r1/r2 四组合 `core` 无 override 均渗入 21 条**（pandas 2.2.3/3.1.1 二分无差）；主环境（2.4.1 + 2.2.3）fresh 恒 0 且 verbose 证实 filter 被解析——原「2.1.0 = 0」是主环境特有现象而非版本行为。site-packages 劫持 / 缓存 / MYPY_CACHE_DIR 逐一排除，机制未归因 → **U-P036-5 建行（O-P036-5）**。
- **E3 机械对账**: 错误码求和 = 129 ✓；分级 A50+B30+C46+3 = 129 ✓；M-B 分批 14+94+21 = 129 ✓；B0 后锁 / pyproject / 本地三方一致 ✓。
- **E4 缺陷面抽核**: R4 样本行（`agent_framework.py:1292/1334-1337` 等 union-attr）在重放输出中逐字存在 ✓。
- **E5 负向发现复核**: N1-N3 全部复现 ✓。
- **发现分级**: **1 P2（F-S2-P036-2）+ 3 P3（F-S2-P036-1 config 口径 / F-S2-P036-3 R2 的 X1-X3 口径澄清 / O-S2-P036-1 = O-P036-5 登记）+ 4 观察**（字母碰撞 / TEMP 工件被清理 / numpy 变量已控 / —），全部当轮处置，零丢弃。
- **R2' 强化**: filter 21 条为自身类型错误的结论**强化确认**（三环境直检恒 21）；P-024「X1-X3 均 0」口径澄清（含 override 读数至今成立，失实的是归因）；「pandas 类型桩」维持证伪（`.pyi` 文件数同为 41）。
- **B0 处置**: 钉版决策**保留**、理由改写为「锁 / CI / 本地三方一致 + 可复现性」；`pyproject.toml` 注释 / ARCHITECTURE §9.2 / CHANGELOG 条目 / 本档 U-P024-1、U-P036-1 行同步更正。
- **结论**: **pass（带 1 P2 当轮更正）**——Step 1 机械读数全部可重放、R2/R4 强化确认、方案矩阵不受影响；R1 归因更正已闭环。
- **下一 Step**: **Step 3 DESIGN**（B1/B2/B3 分批边界 + union-attr 修复策略裁决 + B3 移除 override 的 21 条预期登记 + O-P036-5 是否单独立项）。
- **提交与 CI**: 提交 `32e8fc9`（5 文件 **+103/−23**：RESEARCH_p036 §5 R1'/R2'/§4.2/§11/§12 +77/−14 / PROGRESS +20/−4 / pyproject 注释 +4/−3 / CHANGELOG +1/−1 / ARCHITECTURE +1/−1）→ CI run `43939440126` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.4 P-036 Step 3 DESIGN（2026-11-17）

- **基座**: DeepSeek-V4.1-Flash（Step 4 Review 须异构）；产出 [DESIGN_p036](DESIGN_p036_mypy_check_surface_expansion.md)；代码证据时点 HEAD `775358c`（B0 已落地）。
- **F-D3-P036-1（P2，设计期新发现）**: **读数对 pandas 版本敏感 2 条**——CI 口径（pandas 3.1.1）**129** vs 本地（2.2.3）**131**，差异 = `no-any-return` 34→38 / `call-overload` 4→2（全在 `agents/`）。Step 1/2 均按单一口径记录未识别该变量；若按 129 修到 0，本地可能残留 2 条。→ **D1 固定双口径验证**（判据以 CI 口径为准，每批双口径复跑），登记 O-D3-P036-1。
- **设计决策**: **D1** 双口径基线（129/131）；**D2** 三批边界（B1 小模块 14 / B2 `agents` 96 / B3 `filter` 21 + 去 override）+ 最终 target 10 面（含零成本的 `web`/`factor_library` 防回归）；**D3** 修复四层策略（L1 根因收窄 > L2 访问点窄化 > L3 注解修正 > L4 受限 ignore ≤3 且禁裸 ignore）；**D4** 行为变更裁决（U-a 已有前提→`assert` 零行为变更 / U-b 无前提→默认值优先、`raise` 须单列验收）；**D5** override 移除与 B3 原子绑定（前置：`mypy filter`=0 且移除后 `mypy core` 仍 0）；**D6** O-P036-5 不立项；**D7** 不引入 `warn_unused_ignores` / `strict`。
- **根因聚类（F-D3-P036-2）**: 131 条 ≈ **87 簇**（行距 ≤5 估算）；**2 个根因占 36 条（27%）**——`guru_agent_v2.guru_data: Optional[dict]` 26 条 1 处守卫可消 / `universe_filter_clean` 的 3 个 `_*_mask` 属性 12 条。按条数估工作量会高估。
- **红态实测（@`775358c`，本地口径）**: B1 面 **14 errors / 7 files（31 source files）** / B2 `agents` **96 / 11（14）** / B3 `filter` **21 / 7（10）**；`web`·`factor_library` 现状 0（纳入 target 属回归保护，不计红态）。
- **不变式与契约**: I1 golden 零重录 / I2 公开签名零变更 / I3 `except Exception` 恒 22 / I4 pytest 不减 / I5 代码与 target 同批原子提交 / I6 双口径 0 / I7 裸 ignore = 0、带 code ≤3；V1-V6 对应三批 + 最终门禁 + 行为守恒 + 忽略审计。
- **风险**: R-P036-1 根因收窄引入 `raise`/早退属行为变更 / R-P036-2 `cast` 掩盖 Any 传播 / R-P036-3 双口径不同步 / **R-P036-4 B2 96 条可能藏真实缺陷（`agent_framework.py` 的 `DataManager | None` 解引用），允许升级为缺陷修复批**。
- **下一 Step**: **Step 4 设计 Review（须异构基座）**——核验 D1 双口径读数、D3 分层可执行性、D4 裁决边界、V1-V6 可复现性。
- **代码面零变更**（本 Step 仅新增设计文档 + 台账行）。
- **提交与 CI**: 提交 `f99a938`（2 文件 **+190/−1**：DESIGN_p036 +177 / PROGRESS +13/−1）→ CI run `43943952688` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.5 P-036 Step 4 设计 Review 记录（GLM-5.3-Flash，2026-11-17）

- **基座披露**: 复审基座 **GLM-5.3-Flash ≠ Step 3 设计作者 DeepSeek-V4.1-Flash** → **RULE-5 异构成立**。复审对象 = [DESIGN_p036](DESIGN_p036_mypy_check_surface_expansion.md) Step 3 版（`f99a938`）+ 上游 RESEARCH §5/§11/§12 + B0 落地；复审时点 HEAD `74c45f0`。
- **E1 双口径重放**: 本地口径（pandas 2.2.3 + numpy 2.4.6）重放 = **131 errors / 25 files** ✓；「CI 口径」重放（p036r2，pandas 3.1.1 + **numpy 2.4.6**）= **131**（非 Step 3 记录的 129）→ 触发 E4 二分。
- **E2 关键分类读码**: `agents/guru_agent_v2.py` L185-188 构造期守卫实锤（`if self.guru_data is None: raise ValueError(f"未知Guru: {guru_id}...")`）——guru_data 的 25 条解引用（union-attr 24 + index 1 @L330）**全部 U-a**，L2 assert 零行为变更可消（Step 3 误举为 U-b）；L452 为独立 pandas 无桩噪音；`filter/universe_filter_clean.py` `build_masks()` 副作用赋值确认（12 条 mask 解引用同属 U-a）。
- **E4 numpy 二分（新证）**: p036r2 固定 pandas 3.1.1 仅换 numpy——**2.4.6 = 131 / 2.5.5 = 129** → 锁定差异变量为 **numpy 桩版本**（numpy 有 `py.typed` 桩内容随版本变；pandas 两版均无 `py.typed` 恒 Any，`.pyi` 文件数同为 41）；CI 安装日志实证 numpy = 2.4.6 → **真 CI 口径 = 131 = 本地，双口径收敛**。
- **E3 机械对账**: 14 + 96 + 21 = **131** ✓；D2 表「96（本地 98）」的「98」为笔误（实锤不存在）；根因计数不一致实锤（26 / 36 → 读码定论 25 + 12 = **37**）。
- **E5 既有约束复核**: D3 四层 / D5 绑定条件 / D6-D7 / I1-I7 / V1-V6 全过，未改动；V1-V3 红态读数与 E1 重放一致（B1 14 / B2 96 / B3 21）。
- **发现分级（全部当轮回写 DESIGN）**: **F-S4-P036-4（P2）** F-D3-P036-1 的 pandas 归因证伪 → D1 全节改写（复刻 venv 钉 `numpy==2.4.6`）+ O-D3-P036-1 改判 + R-P036-3 更正；**F-S4-P036-3（P2）** D4 分类与裁决原则错误（U-b 例子选错 + 原「优先默认值」会在现网崩溃场景引入静默降级，违反 P-025 F-D3-P025-1 先例）→ D4 全节改写（现网崩溃 → 保持 fail-fast，禁止默认值降级）+ R-P036-1 更正；F-S4-P036-1（P3）D2 表「本地 98」笔误更正；F-S4-P036-2（P3）根因计数 37 更正（O-D3-P036-3 + §7 F-D3-P036-2 行）；1 观察（L452 佐证 pandas 无桩噪音机制）。
- **结论**: **pass（2 P2 + 2 P3 当轮更正）**；详见 [DESIGN_p036 §9](DESIGN_p036_mypy_check_surface_expansion.md)。
- **台账同步**: U-P024-3 行 129 读数追加更正注；U-P024-4 行 follow 表述维持 Step 2 更正（Step 4 的 numpy 改判不涉 filter 21 条归因）。
- **代码面零变更**（本 Step 仅文档回写）。
- **提交与 CI**: 提交 `de2f122`（2 文件 **+84/−22**：DESIGN_p036 +68/−20 / PROGRESS +16/−2）→ CI run `43947344164` **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.6 P-036 Step 5 IMPL（2026-11-17）

- **基座**: DeepSeek-V4.1-Flash（Step 6 实施 Review 须异构）；产出 [IMPL_p036](IMPL_p036_mypy_check_surface_expansion.md)；基线 HEAD `65da5f9`。
- **红态实测（@`65da5f9`，本地 pandas 2.2.3 + numpy 2.4.6，mypy 2.4.1）**: B1 面 **14 errors / 7 files（checked 68）**；`agents` **96 / 11（14）**；`filter`（无 override）**21 / 7（10）**——与 DESIGN §4/§5 逐字一致（14+96+21 = **131**）。
- **B1 错误码分布（实测）**: no-any-return 6 / union-attr 3 / assignment 3 / arg-type 1 / func-returns-value 1。
- **B2 分文件计数（实测）**: guru 26 / agent_framework 17 / strategy_allocator 9 / assumption_monitor 9 / auto_parameter_optimizer 8 / style_reflection_engine 8 / multi_strategy_engine 6 / style_drift_analysis 5 / sentiment_framework 5 / hierarchical_bayesian_agent 2 / research_team_v2 1 = **96**。
- **变更规格**: B1 14 条逐条（§4.2）/ B2 96 条按 11 文件簇（§4.3）/ B3 21 条逐条（§4.4）；`tests.yml` mypy 行三阶段扩面（8 → 9 → 10 面）。
- **行为变更清单（4 项，CHECKLIST 单列验收）**: **C1** `BatchBacktestEngine.run_factors` 加 fail-fast（U-b → ValueError，与 `run_all_factors` 逐字一致）；**C2** `multi_strategy_engine:973` `tracker.cash` → `_cash`（现网 AttributeError，真实缺陷）；**C3** `research_team_v2:260` 删 `period=period`（现网 TypeError，真实缺陷）；**C4** `agent_framework:1386/1401` `int(trade_qty)`（float→int，数量本为 100 倍数）。其余 127 条零行为变更（注解 / 局部变量 / U-a assert）。
- **I2 口径澄清（F-I-P036-1）**: `def` 行仅允许**返回注解**差异（5 处：`verify_case` / `_weighted_vote` / `_confidence_weighted` / `create_filter` / `NAFactorFilter.__init__`），参数名 / 默认值 / 函数名逐字不变。
- **裁决**: L4（`# type: ignore`）全程 **0 使用**；`guru_data` 25 条由构造期既有守卫处**一处收窄**全消（零行为变更，D4 Step 4 定论的直接落地）；B3 的 12 条 mask 解引用由 `build_masks()` 副作用前提 + L2 `assert` 收窄。
- **测试**: **不新增 pytest（I4 的 X=0）**——判据 = mypy 退出码 + 全量 760 + golden 13 + C1-C4 的 `%TEMP%` 探针留证。
- **代码面零变更**（本 Step 仅新增 IMPL 文档 + 台账）。
- **提交与 CI**: 提交 `ec33dd7`（2 文件 **+339/−1**：IMPL_p036 +324/−0 / PROGRESS +15/−1）→ CI run [`44021229549`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44021229549) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.7 P-036 Step 6 实施 Review 记录（GLM-5.3-Flash，2026-11-17）

- **基座披露**: 复审基座 **GLM-5.3-Flash ≠ IMPL 作者 DeepSeek-V4.1-Flash** → **RULE-5 异构成立**。复审对象 = [IMPL_p036](IMPL_p036_mypy_check_surface_expansion.md) Step 5 版（`ec33dd7`）；复审时点 HEAD `b277313`（代码零变更，纯规格复审）。
- **E2 门禁基线独立复测**: pytest **760 passed**（82.98s）/ black **121 unchanged** / mypy core **0（37 files）** / pyproject override 块在位（L121-123 + 注释 L116-120 为 B3 待删面）——全一致。
- **E3 红态三批复测**: B1 **14 / 7 files（checked 68）**、agents **96 / 11（14）**、filter（无 override）**21 / 7（10）**——与 IMPL §5 逐字一致（合计 131）。
- **E4 七项裁决**: ① 锚点（B1 14 条全命中 / B2 计数对账一致 / B3 分组错误 1 处）；② 分层合规成立（全部 L2 assert 前提可指认——`engine.dm`/`self.universe` 由 setup 赋值、`allocator` 由 enable_dynamic_allocation 分支赋值、`build_masks` 副作用、`baseline_profile` 构造期 L539 恒调；L1 仅 C1；L4 = 0）；③ C1-C4 全部读码复现（`run_all_factors` L81-82 逐字源 / tracker 仅 `_cash` / `update_belief` 无 `period` / `current_qty` float）；④ I2 清单 5 → **8 处 def 行 + 1 处参数注解**；⑤ 红态逐字复现；⑥ 门禁链与 D2 一致、无 `|| true`；⑦ B3 绑定顺序与 D5 一致。
- **发现分级（全部当轮回写 IMPL）**: **F-S6-P036-1（P2）** §4.4.1 方法归属错误——L522/526 属 **`filter_stocks`**（L498-531）非 `get_universe_stats`（后者实为 4 条），原修复规格漏 filter_stocks 2 条 → 当轮补规格（L520 后 `assert mask is not None`）；**F-S6-P036-2（P2）** 三个 filter 工厂函数（`create_na_filter` / `create_market_cap_filter` / `create_industry_filter`）字典混入 `BaseFilter` 子类，仅改字典注解会引入 return-value 新错 → **返回注解须同批改 `-> BaseFilter`**，I2 清单 5 → 8 处（且 `NAFactorFilter.__init__` 归类为参数注解）；F-S6-P036-3~6（P3）——`create_prefix_filter` 实名更正 / `-> np.ndarray | None`（PEP 604 零 import）/ L587 `base_config.universe` + L909 dict 推导式笔误 / `UniverseFilterConfig` import 追加注——均当轮更正；3 观察（**F-I-P036-3/4 闭合**：baseline_profile 构造期前提实锤 → L250 = U-a；CrossSectionalNAFilter 混入实锤；agents 13 文件 `Any` 全部已导入）。
- **结论**: **pass（0 P0/P1，2 P2 + 4 P3 当轮回写）**；详见 [IMPL_p036 §11](IMPL_p036_mypy_check_surface_expansion.md)。Step 9 可按更正后规格直接落码。
- **提交与 CI**: 提交 `61876a9`（2 文件 **+102/−19**：IMPL_p036 +91/−18——§11 复审记录 + §1/§4/§8/§9 回写 / PROGRESS +11/−1）→ CI run [`44023440112`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44023440112) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.8 P-036 Step 7 CHECKLIST（2026-11-17）

- **基座**: DeepSeek-V4.1-Flash（Step 8 一致性 Review 须异构）；产出 [CHECKLIST_p036](CHECKLIST_p036_mypy_check_surface_expansion.md)；代码证据时点 HEAD `65da5f9`。
- **六组 65 项零预填（机械计数）**: **A** B1 14 条 12 项 / **B** B2 96 条 14 项（按 11 文件簇）/ **C** B3 21 条 11 项（含 override 删除 D5 三条件）/ **D** 行为变更 C1-C4 8 项（含 D5 新增 raise 清单、D6 零默认值降级、D7 8 处注解差异）/ **E** 不变式 I1-I7 + V1-V6 10 项 / **F** 门禁链与治理 10 项。
- **Step 7 基线实测（本 Step 独立复核）**: pytest **760 passed** / `tests/` .py **84**（`test_*.py` 81）/ golden **13 用例**（7 份 json）/ black **121 unchanged** / mypy `core` **0（37 files）** / `except Exception`（P-029 口径：`agents`+`filter`+`scripts`+`batch_backtest`+`strategy_evaluation` 全 `.py` + `cli.py`）= **22** / `uv lock --check` **exit 0**。
- **目标读数（Step 9）**: pytest **760**（X=0）/ .py **84 不变** / black **121 不变** / mypy **8 → 9 → 10 面**均 0 / golden 13 零重录 / AST 22 / 裸 + 带 code ignore 均 **0**。
- **红态纪律**: 三批 Step 9 首跑须出示修复前读数（B1 `14/7/68`、B2 `96/11/14`、B3 `21/7/10`）；`web`/`factor_library` 现状 0 属回归保护不计红态。
- **RULE-1 零预填**: 65 单元格全 `[待 Step 9]`；`[待 Step 9]` 全文机械匹配 **68** = 65 单元格 + 头部规则行 1 + §7 回填行 1 + 账目行 1（已核验）。
- **ID 防混用**: DESIGN 决策 `D1-D7` vs CHECKLIST **D 组**（行为变更）——引用一律 `DESIGN-D*`。
- **代码面零变更**（本 Step 仅新增 CHECKLIST + 台账）。
- **提交与 CI**: 提交 `97840dd`（2 文件 **+174/−1**：CHECKLIST_p036 +161/−0 / PROGRESS +13/−1）→ CI run [`44024144262`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44024144262) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.9 P-036 Step 8 一致性 Review 记录（GLM-5.3-Flash，2026-11-17）

- **基座披露**: 复审基座 **GLM-5.3-Flash ≠ CHECKLIST 作者 DeepSeek-V4.1-Flash** → **RULE-5 异构成立**。复审对象 = [CHECKLIST_p036](CHECKLIST_p036_mypy_check_surface_expansion.md) Step 7 版（`97840dd`）+ IMPL（`61876a9`）/ DESIGN / RESEARCH；复审时点 HEAD `0d9876c`。
- **机械五项全过**: ① 链接 6 条 **0 broken**（1 处伪命中 = IMPL L214 代码片段 `(**kwargs)` 被正则误判，人工判定，P-034 先例同型）；② ID 闭环表行 **65**（六组连续无跳号）；③ 计数自洽 65 = 12+14+11+8+10+10；④ 零预填 `[待 Step 9]` = **68**（65 单元格 + 3 正文，`✅`/`❌` 预填 0）；⑤ 角色引用异构成立。
- **对齐矩阵六项**: ① **131 = 14+96+21** 三处一致（DESIGN §2/§9 / IMPL §2/§11 / CHECKLIST 头部+A10+B13+C11）✓；② **B2 分文件计数** 26/17/9/9/8/8/6/5/5/2/1 在 IMPL §4.3.1-11 / CHECKLIST B2-B12 逐项一致（求和 96）✓；③ **B3 方法归属** filter_stocks 2 / get_universe_stats 4 / get_mask_summary 6（+L108 = 13；13+1+2+4+1 = 21）在 IMPL §4.4.1 / CHECKLIST C2-C5 逐字一致 ✓；④ **注解差异清单**发现 1 处口径精度问题（见下）⚠️ 当轮精化；⑤ **C1-C4** 在 IMPL §1 表 / CHECKLIST D1-D4 逐项对应 ✓；⑥ **门禁链** 760/84/121/8→9→10 面 0/13/22/uv 0 三文档逐字一致 ✓。
- **发现分级**: **F-S8-P036-1（P3）** 「8 处 def 行」口径不精确——`NAFactorFilter.__init__` 参数注解位于**续行 L33**（非 def 行 L31），其修改不触 def 行，机械判据 `^-\s*def ` 实际 = **7**（仅返回注解）；原表述会使 Step 9 核对出现 7 ≠ 8 假性失败 → **当轮精化三处**（IMPL §1 前提 4 / CHECKLIST D7 证据出口 / CHECKLIST E2 改为「7 处 def 行 + 1 处参数注解行」）；2 观察（链接伪命中人工判定 / CHECKLIST 头部基线时点精度注记——`1261865`/`b277313`/`65da5f9` 三者代码面相同）。
- **结论**: **pass（0 P0/P1，1 P3 当轮精化）**；详见 [CHECKLIST_p036 §9](CHECKLIST_p036_mypy_check_surface_expansion.md)。Step 9 按更正后 D7 口径执行。
- **提交与 CI**: 提交 `6349a5c`（3 文件 **+60/−4**：CHECKLIST_p036 +49/−2——§9 复审记录 + D7/E2 精化 / IMPL_p036 +1/−1——§1 前提 4 精化 / PROGRESS +10/−1）→ CI run [`44025817190`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44025817190) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.10 P-036 Step 9 B1（mypy 8 面，14 条，2026-11-17）

- **基座**: DeepSeek-V4.1-Flash（Step 9 实施；Step 10 终审须异构）；实施基点 `65da5f9`。
- **红→绿**: `Found 14 errors in 7 files (checked 68 source files)` → `Success: no issues found in 68 source files`。
- **修复面（7 文件 14 条）**: `strategy_evaluation/evaluator.py`（`row: dict[str, Any]`）/ `strategy_evaluation/stats.py`（`half_life: float` / `turnover: float`）/ `order_strategy/strategies.py`（`fill_timestamps: list | None` / `total_impact: float`）/ `scripts/external_benchmark/verify_p015.py`（`verify_case` 返回注解 `-> np.ndarray | None`，三错同根）/ `scripts/external_benchmark/_spec.py`（`s` / `abs_s` 局部注解 + `np.asarray` 返回）/ `batch_backtest/engine.py`（**C1** fail-fast 守卫）/ `cli.py`（`factor_weights={}` + `dm` 断言收窄）。
- **次生修改（批内闭合）**: `fill_timestamps` union 化后 3 处 `.append` union-attr → L168/249/320 各加 `assert order.fill_timestamps is not None`；`verify_case` 注解改 union 后 L124 必须 `return None` + L119/223 `np.asarray(pv_v3)`（F-S9-P036-3）；`_run_single_factor` 独立 `assert self.factor_db is not None`。
- **门禁（本机）**: pytest **760**（首跑曾因 F-S9-P036-1 双载体遗漏 1 failed，同步 `scripts/spec_runner_adapter.py` 后恢复）/ golden 13 / black 121 / AST 22 / diff `^-\s*def ` = 7、`^\+.*except` = 0、`^\+.*raise ` = 1（C1）。
- **提交与 CI**: `e2dafff`（9 文件 **+27/−18**：7 代码 + tests.yml + adapter）→ CI run `44026780449` **failure**（mypy step，3.12 numpy 2.5.5 cumsum，F-S9-P036-2；终态由 `43ed468`+`f1fdab4` 闭合，见 §3.41.13）。

### 3.41.11 P-036 Step 9 B2（mypy 9 面，96 条，2026-11-17）

- **红→绿**: `Found 96 errors in 11 files (checked 14 source files)` → 9 面 `Success: no issues found in 82 source files`。
- **修复面（11 文件 96 条）**: `guru_agent_v2.py` **25 条一处收窄**（局部 `guru_data` + 既有 `raise` 原样 + `self.guru_data: dict[Any, Any]`）+ L453 `bool(...)`；`agent_framework.py` 17 条（`bool` ×4 / 返回注解 union ×2 / `value: str` / `from_universe_config` / `assert` 三组 / **C4** `int(trade_qty)` ×2 / `results: dict[str, Any]`）；`style_reflection_engine.py` 8 条一处根因；`strategy_allocator.py` 9 条（`np.asarray` ×8 + `inspect.signature(allocator_cls)`）；`sentiment_framework.py` 5 条；`auto_parameter_optimizer.py` 8 条（**落点更正 F-S9-P036-5**：`roles: list[Any]` 置首次定义 L947）；`assumption_monitor.py` 9 条；`multi_strategy_engine.py` 6 条（含 **C2** `tracker._cash`）；`style_drift_analysis.py` 5 条；`hierarchical_bayesian_agent.py` 2 条；`research_team_v2.py` 1 条（**C3** 删 `period=period`）。
- **行为变更探针**: C2 —— 原以为 `AttributeError`，实测为**静默影子属性**（`hasattr` 写后 True、`get_cash()` 不变 100000，调资静默失效）；改 `_cash` 后 `get_cash()=42000.0`（F-S9-P036-4，P2 口径更正）；C3 —— `update_belief` 签名无 `period`，旧调用 `TypeError`、新调用 bind OK；C4 —— `33378.9 → 33378`，`_execute_trade` quantity 注解 int。
- **门禁**: pytest **760** / golden 13 / black 121 / AST 22；9 面无 `^\+.*except`。
- **提交与 CI**: `e781b75`（13 文件 **+82/−61**）→ CI run `44027975513` **failure**（mypy step，同 F-S9-P036-2；终态 §3.41.13）。

### 3.41.12 P-036 Step 9 B3（mypy 10 面 + 删 override，21 条，2026-11-17）

- **红→绿（无 override ini 直检）**: `Found 21 errors in 7 files (checked 10 source files)` → 10 面 `Success: no issues found in 92 source files`。
- **修复面（7 文件 21 条）**: `universe_filter_clean.py` 13 条（`_prefix_info: dict[str, bool]` + `filter_stocks` 1 条 assert + `get_universe_stats` / `get_mask_summary` 三局部 + 合并 assert，**实现细化 F-S9-P036-7**）；`prefix.py` / `na_factor.py` / `market_cap.py` / `industry.py` 返回注解 `-> BaseFilter` + 工厂 dict 注解；`extended.py` / `custom.py` dict 注解 + `filter_obj: BaseFilter`（置首赋值 L192）；`na_factor.py` 另删已无引用的 `Literal` import。
- **override 删除（DESIGN-D5 三条件顺序执行）**: 无 override ini `mypy filter` = 0 → 删 `pyproject.toml` L116-123 整块 → `mypy core` 仍 = `Success: no issues found in 37 source files`；`Grep "filter\.\*"` = 0。
- **门禁**: pytest **760** / golden 13 / black 121（`.` 188）/ AST 22 / diff `^-\s*def ` = 7（+1 参数注解行）。
- **提交与 CI**: `eb3ae55`（10 文件 **+36/−34**：7 filter + pyproject + tests.yml + adapter）→ CI run `44028421866` **failure**（mypy step，`web/05_Performance.py:48` cumsum；终态 §3.41.13）。

### 3.41.13 P-036 Step 9 CI 桩兼容修复与终态复绿（2026-11-17）

- **根因（F-S9-P036-2，P2）**: CI 依赖未钉版本，运行时解析与本地「双口径 2.4.6」不同——3.12 leg 装 **numpy 2.5.5**（零参 `ndarray.cumsum()` 桩报 `call-overload` 3 条：`web/05_Performance.py:48` / `agents/auto_parameter_optimizer.py:929` / `agents/research_team_v2.py:1029`）；3.10 leg 装 **numpy 2.2.6** + pandas 2.3.3（形状/标量更严 7 条：`_spec.py:83` 形状重赋值、`strategy_allocator.py:570/571`、`hierarchical_bayesian_agent.py:219`、`assumption_monitor.py:363/472/646`）。
- **修复一（`43ed468`）**: 3 处零参 `.cumsum()` → `np.cumsum(...)`（实测 `x.cumsum(axis=None)` 在 2.5.5 桩下亦不可用）；复刻 venv `%TEMP%\p036r2`（py3.12 + numpy 2.5.5 + mypy 2.4.1）复现并验证。CI run `44028763627`：3.10 leg 仍红 / 3.12 cancelled / 3.11 + lock-check success。
- **修复二（`f1fdab4`）**: 6 处形状/标量收窄——`_spec.py` `close: np.ndarray = np.full((t, 2), np.nan)` / `strategy_allocator.py` `samples: np.ndarray = np.zeros(n)` / `hierarchical_bayesian_agent.py` `stability: float = max(0.0, 1.0 - float(std) * 5)`（使 TypeVar 绑定 float，原 `max(0, 1 - std*5)` 仍报 arg-type）/ `assumption_monitor.py` 三处 `float(...)` 标量收口。复刻 venv `%TEMP%\p036r310`（uv 安装 py3.10.20 + numpy 2.2.6 + pandas 2.3.3 + pydantic 2.14.3 + mypy 2.4.1；numpy 2.5.5 要求 py≥3.12）逐条复现后修复。
- **门禁终态（`f1fdab4`）**: mypy 10 面**三口径均 0**（92 files：本机 3.12+2.4.6 / 3.12+2.5.5 / 3.10+2.2.6）/ `mypy core` 0（37）/ pytest **760** / golden **13**（`747 deselected`，`tests/golden/` 无改动）/ black **121**（`.` 188）/ AST **22** / `uv lock --check` exit 0 / tests 84、`test_*.py` 81 / 新增 `# type: ignore` **0**（既有带 code 4 处，F-S9-P036-6 口径更正）。
- **CI**: `f1fdab4` run [`44029888652`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44029888652) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。
- **文档提交与 CI**: `191bbf8`（4 文件 **+212/−76**：CHECKLIST_p036 +§10/F4/§7 回填 / IMPL_p036 §12 / PROGRESS §3.41.10-§3.41.13 + §1.4 / CHANGELOG Fixed+CI 两条）→ CI run [`44030760894`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44030760894) **success**（四 job 全绿）；P-036 四文档链接校验仅 2 处代码片段伪命中（`(**kwargs)`，O-S8-P036-1 同型），真实链接 0 broken。
- **Step 9 实施期发现**: F-S9-P036-1（P2 双载体遗漏）/ -2（P2 CI 桩版本）/ -3（P3 §4.2 #6 注失实）/ -4（P2 C2 静默影子属性口径更正）/ -5（P3 roles 落点）/ -6（P3 ignore 口径）/ -7（P3 B3 实现细化）——详见 [IMPL_p036 §12.4](IMPL_p036_mypy_check_surface_expansion.md) 与 [CHECKLIST_p036 §10](CHECKLIST_p036_mypy_check_surface_expansion.md)。

### 3.41.14 P-036 Step 10 同基座 ADD 审计 + 独立新会话终审（2026-11-17）

- **审计结构（RULE-4/RULE-5 披露）**: 主会话 = **DeepSeek-V4.1-Flash（= 四文档作者同源，RULE-5 异构不成立）**执行 E1 机械取证；Phase 0-4 对抗审计由**独立全新上下文同基座会话**执行（消除记忆污染与实现者确认偏差，仍非异构基座）→ **异构终审登记 U-P036-6**（Step 2/4/6/8 已由 GLM-5.3-Flash 异构，唯 Step 10 缺异构 leg；先例 U-P032-1 / U-P034-3）。
- **审计区间（双口径显式声明）**: 代码面 = `7e91932..f1fdab4`（**5 提交**）；全程 = `65da5f9..83a8d5f`（**15 提交**，含 Step 5-8 文档提交 8 个）；审计时点 HEAD `83a8d5f`。
- **Phase 0-4 全过**: Phase 0 规格质量（D1-D7 可机械核查 / I1-I7 复跑成立 / V1-V6 可重放）/ Phase 1 完整性（十面 target 四处逐字一致 / C1-C4 落码定位 / L4=0 / override 残留 0）/ Phase 2 忠实度（三主提交全 hunk 与 IMPL §4 对照零未登记偏离；numstat 与 §12.1 逐行吻合）/ Phase 3 必要性（**不可归因 hunk = 0**；零改动面 core/tests/examples/tools diff 空）/ Phase 4 语义（C1-C4 外零运行期变更——9 处桩兼容改写逐一判定语义等价；Iron Law 三层补足 = 门禁复跑 + 探针 + golden 零重录）。
- **E1 门禁独立复跑（双份读数一致）**: mypy 10 面 `92 source files` 0 / pytest **760** / golden **13 passed, 747 deselected** / black **121** / `uv lock --check` exit 0 / CI 三 run（`44029888652` / `44030760894` / `44031073193`）四 job 全 success。机械计数：`raise`+ = 1（C1）/ `except`+ = 0 / `^-\s*def ` = 7 / 新增 ignore = 0；AST `except Exception`（P-029 口径校准 = handler 类型恰为 `Exception`）= **22**。
- **发现分级（0 P1/P2）**: **F-S10-P036-1**（P3）DESIGN I6「双口径」/ I7+V6「带 code ≤3」未随 F-S9 更正回写 → 当轮 DESIGN §3 补口径注；**F-S10-P036-2**（P3）IMPL §4.3.2 三组「局部变量+改用局部」实为方法内直断 assert（零语义差）→ 当轮补落点注；**F-S10-P036-3**（P3，主会话自查补获）IMPL §12.5 与 §1.4 P-036 行「2 P2 + 5 P3」统计笔误 → 更正为 **3 P2 + 4 P3**；**O-S10-P036-1**（观察）本地 pytest 须 `MPLBACKEND=Agg`（CI 已设、非本批引入）。
- **结论**: **pass——同基座终审闭合**；P-036 过程链 Step 1-10 完成，唯 **U-P036-6 异构终审** pending（交接清单 = CHECKLIST §11.6：E1 锚点 / E2 diff / E3 门禁 / E4 探针独立编写 / E5 修正复核 + SUMMARY_p036 随终审交付）。
- **提交与 CI**: 提交 `32e574a`（4 文件 **+99/−7**，docs-only：CHECKLIST §11 + 签字表 + 状态行 / DESIGN 三处口径注 / IMPL 两处补注 + §12.5 更正 / PROGRESS 台账四行格式修正 + U-P036-6 建行 + §3.41.14）→ CI run [`44036545497`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44036545497) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.41.15 P-036 U-P036-6 异构终审（GLM-5.3-Flash，2026-11-17）

- **终审基座**: **GLM-5.3-Flash ≠ 四文档作者（DeepSeek-V4.1-Flash）→ RULE-5 异构成立**。基座身份证据 = 终审执行会话 system prompt 逐字自报（`"You are powered by the model named GLM-5.3-Flash."`），与 Step 2/4/6/8 复审、P-034 异构终审同名义基座（环境路由一致）；执行方式 = 按 [CHECKLIST_p036 §11.6](CHECKLIST_p036_mypy_check_surface_expansion.md) 交接清单，只读审计（探针独立编写落 `%TEMP%`）；复审区间 `65da5f9..519ca61`，时点 HEAD `519ca61`。
- **E1-E5 五项全过**: E1 六锚点读码（C1 = engine.py L99-100 与 run_all_factors 逐字 / C2 = L976 `_cash` / C3 = L259 无 `period=` / C4 = L1391+L1406 `int(trade_qty)` / 双载体十面串逐字 / pyproject 无 overrides）；E2 机械计数（raise+=1 / except+=0 / `^-\s*def `=7 / ignore+=0；零改动面空；numstat 五提交逐行吻合）；E3 六门禁独立复跑（mypy 10 面 92 files 0 / pytest 760 / golden 13 / black 121 / uv exit 0 / run `44036869462` success）；E4 四探针运行期实锤（C1 ValueError / C2 影子属性静默失效→`_cash` 生效 42000 / C3 TypeError→bind OK / C4 int 契约）；E5 三处 F-S10 修正到位 + F-S9 七行登记链完整。
- **发现分级（0 P1/P2）**: **F-U6-P036-1**（P3）CHECKLIST §11.2 Phase 2「numstat 五提交与 IMPL §12.1 逐行吻合」覆盖面过宽（IMPL §12.1 仅三主提交行，`43ed468`/`f1fdab4` 登记于 CHECKLIST §10.1）→ 当轮精化措辞（交叉引用双落点）；**O-U6-P036-1**（观察）方法归属澄清——`ResearchTeamAgent` 无 `update_belief`（真实被调对象为 `HierarchicalBayesianEngine.update_belief`，owner L424）、`_execute_trade` 属 `MultiAgentBacktestEngine`；文档锚点本就未误归属，登记不改。
- **结论**: **pass——U-P036-6 关闭，P-036 过程链全闭合（Step 1-9 + Step 10 同基座审计终审 + 异构终审）**，批次关闭；批次总结报告 [SUMMARY_p036](SUMMARY_p036_mypy_check_surface_expansion.md) 随终审交付（§1-§10 全景：门禁三性「覆盖面 × 无假绿 × 版本确定」、131 条三批谱系与 C1-C4、三口径方法论、9 P2 + 20 P3 台账、17 提交链 + 12 CI、边界遗留与六条启示）。
- **提交与 CI**: 提交 `98ccc0a`（3 文件 **+223/−5**，docs-only：CHECKLIST §12 + §11.2 精化 + 签字表 + 状态行「批次关闭」/ SUMMARY_p036 新建 / PROGRESS U-P036-6 → done + P-036 行收口 + §3.41.15）→ CI run [`44041215605`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44041215605) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.42.1 P-037 Step 1-9（类型门禁边界收口，U-P036-4 承接，2026-11-17）

- **触发与判档**: 用户「按首选方案执行 P-037 类型门禁边界收口」；台账依据 = U-P036-4；**T1**（追加 mypy target = 变更 CI 门禁判据，判档规则 2）。
- **Step 1 取证**: `tools` **5 errors / 3 files（4 checked）** + `examples` **14 / 7（7 checked）** = **19 / 10**（3.12 两口径一致；r310 = **20**，多 `demo.py:79` 形状收窄）；`demo/` 与 `memory/` **零 `.py`**（mypy exit 2）→ 题干收窄；生产面 **零 import** tools/examples（仅 tests 3 处引用 `tools.distillation_audit`）→ 触发条件未成立，属用户裁决的主动扩做；依赖仅 stdlib+numpy/pandas+本仓 → CI `.[dev]` 足够。
- **E2 真实缺陷**: `PositionTracker(config.initial_capital)` 缺 `n_stocks` → 运行期 `TypeError`（`c7a0f29` 起示例即不可运行）；修复 `PositionTracker(dm.n_stocks, initial_capital)`。C2 = `UniverseFilterConfig.from_universe_config`（**逐字段值等价**，非与默认构造等价）。
- **Step 2/4/6/8 复审（均同基座或 UNKNOWN）**: Step 2（基座 UNKNOWN）2 P2 + 5 P3；Step 4（DeepSeek 同源）2 P2 + 3 P3；Step 6（同源）**1 P2**（#13 两种改法均不可行 → L68 声明）+ 3 P3；Step 8（同源）3 P2 + 4 P3。全部当轮回写。
- **Step 9 实施**: 红态 **19 / 19 / 20**（10 files）→ 三口径 `Success: no issues found in 11 source files`；12 面 **103 files 0**；提交 `22644e3`（12 文件 **+34/−24**：10 代码 + tests.yml + adapter）→ CI run [`44046313784`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44046313784) **success**（四 job 全绿）。
- **门禁终态**: pytest **760** / golden **13** / black **121**（全仓 188）/ AST **22** / `uv lock` exit 0 / 新增 ignore **0** / `^-\s*def ` = **2** / 零改动面 diff 空。
- **C1/C2 探针**: `V4 construct OK: n_stocks=2 cash=10000000.0`；`V4b fields=21 mismatches=0`，非默认字段 3 个可证。
- **实施期发现**: F-S9-P037-1（`position` 与 L566 同名 → 改 `held`）/ F-S9-P037-2（PowerShell `Select-String` 大小写不敏感致 `Exception` 假命中 → `-CaseSensitive` 重算 0）。
- **CHECKLIST**: 38 项 **38/38**（✅ 38 / ❌ 0），见 [CHECKLIST_p037 §9](CHECKLIST_p037_type_gate_boundary.md)。
- **RULE-5**: Step 2 自报 UNKNOWN、Step 4/6/8 自报 DeepSeek 同源 → **异构四轮均未成立**，U-P037-3 维持 pending（Step 10 前须异构补审）。

### 3.42.2 P-037 Step 10 ADD 审计（独立会话，2026-11-17）

- **审计基座与方式**: 独立全新上下文会话执行 ADD 四阶段对抗审计；第 0 步自报 **`UNKNOWN`** → 异构性无法证实（RULE-5 诚实声明），U-P037-3 维持 pending。审计区间 `ad7815d..8a2984d`（`22644e3` 代码 / `8a2984d` 文档），时点 HEAD `8a2984d`。记录见 [CHECKLIST_p037 §10-§11](CHECKLIST_p037_type_gate_boundary.md)。
- **门禁独立复跑（E1）**: mypy 12 面 `Success: no issues found in 103 source files` / pytest **760 passed** / golden **13 passed** / black **121 unchanged** / `uv lock` exit 0 / CI `44046313784`（代码）+ `44046940864`（文档）均 success / `git status --short tests/golden/` 空。
- **机械面（E1，`-CaseSensitive`）**: `raise+` **0** / `except+` **0** / `^-\s*def ` **2**（函数名 / 参数名 / 默认值均未变）/ `ignore+` **0**；零改动面（`core` / `tests` / `pyproject.toml` / `uv.lock`）diff 空；numstat 12 文件与 IMPL §11.1 逐项吻合。
- **Phase 0-4**: 全过——Phase 0 D1-D5 可机械核查 / I1-I6 有出口 / V1-V5（含 V4b）可重放；Phase 1 12 面串 3 处全串一致 + 13 行规格逐行命中 + D5 七项零扩做；Phase 2 偏离仅 F-S9-P037-1/-2；Phase 3 **不可归因 hunk = 0**；Phase 4 独立探针（未复用 S9）C1 构造 + C2 21 字段 0 mismatch + 非默认 3 字段。
- **盲区扫描（E4，范围 = 20 条修复面 + 5 组 assert + 下游调用点）**: 5 组 `assert` 前提逐组核实（single-dm L60 / fixed L74 / minimal L70 / 2020_2026 L78 / single-signal L65）全属 U-a；`trace()` 下游调用点全仓 **2 处**（L271/L274）均首行判 None → 0 处漏处理；新增 `Any` 仅 `benchmark.py` 一处（R-P037-4 已登记）；**发现 4 项**。
- **发现与处置（0 P1/P2 + 4 P3，全部当轮）**: F-S10-P037-1（CHECKLIST D1 12 面串为尾串缩写 → 改「尾部缩写 + 全串比对见 D2」）/ F-S10-P037-2（DESIGN §8.1 误列 `simple.py` L106 为 assert 组 → 改 5 组正确构成 + `simple.py` 单列）/ F-S10-P037-3（DESIGN §4 V2「10 面（含 tools examples）」自相矛盾 → 改 **12 面**）/ **F-S10-P037-4**（PROGRESS §1.4 未为 U-P037-1/-2/-3 建行，**同型台账缺口第 6 次** → 建三行：-1 done / -2 pending / -3 pending）。
- **结论**: **pass——Step 1-10 过程链完成**；P-037 批次维持 in-progress，唯 **U-P037-3 异构终审** pending（五轮复审基座均 UNKNOWN 或 DeepSeek 同源）。
- **提交与 CI**: 提交 `8dffb12`（3 文件 **+87/−6**，docs-only：CHECKLIST §10 + §11 + 状态行 / DESIGN V2 + §8.1 / PROGRESS P-037 行收口 + §3.42.2 + §1.4 三行）→ CI run [`44048342761`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44048342761) **success**（四 job 全绿）。

### 3.42.3 P-037 U-P037-3 异构终审（GLM-5.3-Flash，2026-11-17）

- **终审基座**: **GLM-5.3-Flash ≠ 四文档作者（DeepSeek-V4.1-Flash）→ RULE-5 异构成立**。基座身份证据 = 终审执行会话 system prompt 逐字自报（`"You are powered by the model named GLM-5.3-Flash."`），与 U-P036-6 / U-P034-3 同名义基座（环境路由一致）；执行方式 = 按 U-P036-6 先例的 E1-E5 五项结构，只读审计 + 探针独立编写落 `%TEMP%\p037_u3_probe.py`（不复用 Step 9 探针）；终审区间 `ad7815d..44c3470`（4 提交），时点 HEAD `44c3470`。
- **E1-E5 五项全过**: E1 六锚点读码（C1 = simple.py L109/L116/L124 逐字 / C2 = 21 显式映射 + 禁止 asdict 盲拷 docstring / 双载体 L46↔L67 逐字 + numstat 各 1/1 / pyproject overrides=0 / 13 行落点全命中含 5 组 assert 行号）；E2 机械计数（raise+=0 / except+=0 / `^-\s*def `=2 / type-ignore+=0；零改动面 diff 空；numstat 12 文件 +34/−24 与 IMPL §11.1 逐项吻合；B4 归因仅 1 条改名等价）；E3 六门禁独立复跑（mypy 12 面 103 files 0 / `tools examples` 11 files 0 / pytest **760 passed** / golden **13 passed, 747 deselected** + golden 目录空 / black **121 unchanged** / AST **Exception-only: 22**（IMPL_p029 L410 原命令）/ `uv lock` exit 0）；E4 四探针运行期实锤（P1 C1 构造 + **负探针旧形态 TypeError 实锤** / P2 C2 20 直传 0 mismatch + bool 强转 + target-only 两字段同值 + 非默认 3 字段 / P3 `trace()` 双分支 + None 守卫 / P4 `#13` ndarray 全程保持）；E5 F-S10-P037-1~4 四项修正全部到位。
- **发现分级（0 P1/P2）**: **F-U3-P037-1**（P3）「21 字段」计数口径需精化——目标类 `UniverseFilterConfig` 实有 **23** 字段：21 = 显式映射（20 直传 + `exclude_stock_prefixes` bool 强转），另 2 个 target-only（`next_day_tradable_mode` / `limit_check_price`）源上无对应，duck-typed 路径经 `getattr` 默认值取得同值 → **等价结论不变**；当轮处置 = CHECKLIST B2 实测列加注（RESEARCH §5.2 / DESIGN V4b 的「21 字段」按 V4b 已写明的强转比对语义理解，正文不再改动）。
- **结论**: **pass——U-P037-3 关闭，P-037 过程链全闭合（Step 1-10 + 异构终审），批次关闭**；批次总结报告 [SUMMARY_p037](SUMMARY_p037_type_gate_boundary.md) 随本提交交付（§1-§10 全景：12 面终态与 19+1 红态谱系、C1 自诞生即崩与 C2 duck-typing 语义漂移、31 项发现台账（9 P2 + 22 P3）、6 提交 6 CI 零红跑、边界遗留五条与六条启示）。
- **提交与 CI**: 提交 `bdab281`（2 文件 **+69/−5**，docs-only：CHECKLIST §12 + §11 签字行 + B2 加注 + 状态行「批次关闭」/ PROGRESS U-P037-3 done + P-037 行 done + §3.42.3）→ CI run [`44051202252`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44051202252) **success**（四 job：`lock-check` + 3.10 / 3.11 / 3.12 全绿）。
- **批次总结报告**: [SUMMARY_p037](SUMMARY_p037_type_gate_boundary.md) 随提交 `58c4493` 交付（2 文件 **+148/−2**，docs-only）→ CI run [`44054554654`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44054554654) **success**（四 job 全绿）。P-037 全程 **7 提交 / 7 CI runs 全绿、零红跑**。

### 3.43 P-038 examples 端到端运行验证（T3 验证批，2026-11-17）

- **触发与判档**: 2026-11-17 待办分析选定「候选 1」；**T3**（Layer-0：`examples/` 不在 Layer-1 路径集 `{scripts, tests, tools, .github, .pre-commit-config}`，且本批**只跑不改**——零生产代码 / 零门禁 / 零测试变更，裁剪理由按 SPEC_PROCESS §判档规则 1 声明）。
- **前置取证（E1，实跑前）**: `E:\Ashare_data\market_data` 15 个数据文件齐全（close/open/high/low/adj/amount/return/volume/suspend/name/ind/barra/index_dict/list_date/market_value）；`data/`、`gurus/` 存在；**7 脚本均无 `input()` 交互**；`*.pkl` 已被 `.gitignore` L71 忽略（运行产物无仓库污染——实测 `git status` 全程为空）。
- **运行矩阵（E1，逐脚本实跑）**:

| # | 脚本 | 数据源 | 结果 | 失败点（逐字） |
|---|------|--------|------|---------------|
| 1 | `demo.py` | 合成 200×500（`demo_data/`） | **PASS** | 完整回测：累计 **14.27%** / 夏普 0.503 / 1137 笔 / 501 快照 + 报告图表 CSV 全产出 |
| 2 | `full_backtest_demo.py` | 合成 100×1 年（自生成） | **FAIL** | L32 `ModuleNotFoundError: No module named 'core.config'`（7 脚本中**唯一**无 `sys.path.insert`） |
| 3 | `run_single_backtest.py` | 真实 `market_data` | **FAIL** | L60 `engine.setup()` → `FileNotFoundError: 因子文件不存在: ...\market_data\UTR_turnover_new.pkl` |
| 4 | `run_backtest_minimal.py` | 真实 | **FAIL** | L70 `setup()` → 同上 |
| 5 | `run_full_backtest_fixed.py` | 真实 | **软失败** | L74 `setup()` → 同上（被 except 捕获后打印「✗ 错误」，两策略均空，流程继续） |
| 6 | `full_backtest_2020_2026.py` | 真实 | **FAIL** | L78 `setup()` → 同上 |
| 7 | `full_backtest_2020_2026_simple.py` | 真实 | **FAIL** | L77 `dm.load_factor(...)` → 同上（**C1/C2 修复已生效**：DataManager 初始化成功 1460 交易日，未在构造期崩） |

- **归因分级（3 类，non-overlapping）**:
  1. **数据契约错配（5 脚本，主因）**：`UTR_turnover_new.pkl` **实存于** `E:\Ashare_data\price_volume_factors\`（3.7 MB），5 个真实数据脚本的 `data_dir` 均指向 `market_data\`。附带同型：默认辅助文件名 `suspend.pkl`/`industry.pkl`/`st.pkl` 与实际 `stock_suspend.pkl`/`stock_ind.pkl` 不一致；`market_data/universe/{list_date,delist}.csv` 缺失 → survivorship 降级 `uncorrected`。
  2. **入口结构缺陷（1 脚本）**：`full_backtest_demo.py` 顶层 `from core.config import ...` 前无 `sys.path` 注入。其余 6 脚本均有（2 个用 `project_root`、4 个用 `Path.cwd()`）。
  3. **通过（1 脚本）**：`demo.py` 合成数据路径自洽。
- **附带发现（P1，U-P038-2）**: 真实数据脚本在 `setup()` 阶段出现 `加载adj_factor数据失败: "[...] not in index"` → `UniverseFilter._build_limit_masks` 捕获后返回**全 True 掩码** → **涨跌停过滤静默跳过**。
  - **E2 探针实锤**（`%TEMP%\p038_adj_probe.py`，只读）：`stock_adj.pkl` shape `(1394, 5691)`、index **object/str**（`2020-01-02`~`2026-01-30`）；`all_dates.pkl` **1475** 日；窗口 `2020-01-23..2026-02-09` = **1460** 日，其中 **80 日不在 adj 索引中**（首个 `2020-02-03`）；`adj.loc[window]` → `KeyError`。
  - **根因**: [core/data.py:302](file:///f:/Coding/Factor_Trading_v3.0/core/data.py) `data = data.loc[self._trade_dates]` 用 `.loc` 严格索引；同文件 L437/L446 注释明示「使用 reindex 更安全，避免 KeyError」，但 `_load_price_data` 未遵循。
  - **影响面**: `adj_factor` 消费者 4 处（`core/data.py:517/520/523` 复权计算 + `filter/universe_filter_clean.py:210` 涨跌停掩码）；`engine_v2` L220 `universe.build_masks()`。当前真实数据即触发 → **回测允许涨跌停日成交，结果失真**。
- **台账动作**: U-P037-2 → **done**（本批取证结论化）；新增 **U-P038-1**（P2：examples 数据契约与入口结构陈旧）/ **U-P038-2**（**P1**：`_load_price_data` `.loc` 严格索引）；P-038 批次行 done。
- **门禁持平（零代码改动）**: pytest **760** / mypy 12 面 **103 files 0** / black **121** / golden **13** / AST **22** / `uv lock` exit 0——本批未触碰任何被门禁覆盖的文件。
- **回退点**: 零代码改动，无需回退；运行产物 `demo_data/`（8.5 MB / 11 files）与 `demo_output/`（1 MB / 8 files）已删除。
- **结论**: **pass（T3 验证完成）**——「类型绿 ≠ 运行绿」实证：7 脚本仅 **1/7** 可运行；同时反向挖出 1 个 **P1 生产缺陷**（U-P038-2），远超本批预期收益。**修复不属本批**（T3 只取证），U-P038-1/-2 待裁决是否立项。
- **提交与 CI**: 提交 `05aa408`（2 文件 **+34/−1**，docs-only：PROGRESS §1.4 P-038 + U-P037-2 done + U-P038-1/-2 建行 + §3.43 / CHANGELOG Changed 条目）→ CI run [`44057553998`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44057553998) **success**（`lock-check` + 3.10 / 3.11 / 3.12 四 job 全绿）。

### 3.44 P-039 Step 1 调研（adj_factor 日期覆盖缺陷，U-P038-2 承接，2026-11-17）

- **触发与判档**: 用户「按十步流程启动 P-039 修复 U-P038-2」；**T1**（Layer-1：`core/data.py`；判档规则 1）。
- **五种 price type 覆盖对照（E1 探针）**: `close/open/high/low` 各 **1475 行 × 5688 列**、日期集合两两差集 **0**；**`adj_factor` 1394 行 × 5691 列**，缺 **81 日**（2020:9 / 2021:8 / 2022:10 / 2023:16 / 2024:31 / 2025:7 = **81**），随机分散非连续段；列覆盖 adj ⊃ close（缺列 **0**）。
- **ffill 语义实锤**: `000001` 12 次跳变 / 1394 行、`000002` 8 次、`000004` 3 次 → 复权因子日间恒定。
- **影响面（E2）**: reindex 后 **81** 全 NaN 行、1,463,481 NaN 单元格；其中「**adj 缺但 close 有值**」= **403,853（4.81%）**；`ffill` 后该口径 **= 0**；`ffill+bfill` 后 0 NaN 但 bfill 会污染未上市期（14.1% NaN 结构）→ **禁**。
- **下游容错现状**: [filter/limit_rules.py:145](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py) 已 `reindex(index=close.index, columns=close.columns)` + L148 `ref.fillna(close.shift(1))` → **filter 零改动**；[core/data.py:437-458](file:///f:/Coding/Factor_Trading_v3.0/core/data.py) 已有同型安全写法注释（「使用 reindex 而不是 loc，避免 KeyError」）→ 缺陷性质 = **实现漂移**。
- **方案裁决**: **M-A**（只 `adj_factor` 走三段式 `reindex(data.index.union(window)) → ffill → reindex(window)`，其余 kind 保持 `.loc`）；拒绝 M-B（全 kind reindex → 新静默 NaN 路径）/ M-C（仅 filter 容错，`get_adj_price` 仍坏）/ M-D（不填充 → 4.81% NaN）/ M-E（bfill 污染）/ M-F（数据侧重导出，不解决通用性）。
- **F-S1-P039-1（P2，自查）**: 初稿「先 `ffill` 后 `reindex`」**实测不成立**——`ffill` 只填已有行、不建缺失行；窗口首日缺口在两种两段式下均 NaN（`[NaN,1.1,1.2]`），仅三段式得 `[1.0,1.1,1.2]`。已在 RESEARCH §6.1/§9/§11 三处订正。
- **基线影响**: golden 13 **零影响**（夹具 [tests/_synth_fixture.py:74](file:///f:/Coding/Factor_Trading_v3.0/tests/_synth_fixture.py) 全日期覆盖 adj）；pytest 760 / mypy 12 面 / black 121 须 Step 9 实测确认。
- **行为变更**: **C1**（唯一）——`adj_factor` 缺日由「加载失败 → 涨跌停过滤跳过 + 复权价不可用」改为「ffill 补齐 → 掩码生效 + 复权价正常」；合成数据下与 `.loc` 逐值等价（实测 `True`）。
- **未决与观察**: R-P039-1~4（object 索引 ffill / 首日无前值 / 内存副本 / nullable dtype）、U-P039-1（上游 81 日缺失成因）、O-P039-1（open/high/low 与 close 同源导出）。
- **Step 2 前置**: 作者 DeepSeek-V4.1-Flash；若复审会话非异构基座，须如实登记 U-P039-2 而非默认异构。

### 3.44.1 P-039 Step 9 实施（TDD + 真实数据 + 新 P1 发现，2026-11-17）

- **落码**: [core/data.py:302-313](file:///f:/Coding/Factor_Trading_v3.0/core/data.py#L302-L313) 新增 `adj_factor` 分支（**+12/−1**）——`window` / `n_missing` / 三段式 `reindex(data.index.union(window)) → ffill() → reindex(window)` / `if n_missing: logger.info`；`else` 保留原 `.loc`，L315 起列裁剪与缓存零改动；新增 `except` / `raise` / `# type: ignore` 均 **0**。
- **测试**: 新建 [tests/test_p039_adj_factor_coverage.py](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p039_adj_factor_coverage.py)（104 行 / 5 用例，`from _synth_fixture import ...`）。红态 `2 failed, 3 passed in 1.01s`（V1/V3 FAIL）→ 绿态 **`5 passed in 0.57s`**。
- **门禁九项（Step 9 实测）**: pytest **765 passed** / golden **13 passed, 752 deselected**（`tests/golden/` 空）/ black `core tests` **122**、全仓 **189** / mypy 12 面 `Success: no issues found in 103 source files` / AST `except Exception`（P-029 十文件口径）**22** / `uv lock --check` exit **0** / `tests/*.py` **85** / 门禁双载体与 `pyproject.toml`·`uv.lock`、`tests/_synth_fixture.py` diff 全空。
- **真实数据端到端（V6b，探针替代 INFO 日志）**: `trade_dates=1460 (2020-01-23..2026-01-30)`；`adj.shape=(1460, 5688)` 且 `cols_equal=True`；全 NaN 行 **0**；「adj 缺且 close 有值」**0**（RESEARCH §2.4 的 403,853 / 4.814% 在真实数据上归零）→ **C1 行为变更生效**。
- **新发现 U-P039-4（P1，不属本批题干）**: 同一配置跑 `engine.setup()` 抛 `filter.limit_rules.LimitRuleError: 无匹配涨跌停规则: board=bse, is_st=False, date=2020-01-23`——`infer_board` 仅按前缀判板（`8`/`4` → bse），`RULES` 的 bse 行 `effective_from=2021-11-15`，而真实数据 bse 前缀 **3** 只（`832317`/`833874`/`833994`）自数据首日即有价；`build_limit_prices` 调用点在 `_build_limit_masks` 的 try **之外**。**暴露关系**：修复前 `dm.adj_factor` 先在 try 内抛 KeyError → 提前降级返回，该路径从未执行；P-039 打通后才现身 → **P-012 遗留缺口**。**本批不扩做**（改规则表需独立取证与裁决）。
- **实施期发现**: F-S9-P039-1（P3，规模口径 +9/−1 → 实测 **+12/−1**）/ F-S9-P039-2（P3，INFO 日志不可见——`examples/run_single_backtest.py` 未 `basicConfig`，root logger 默认 WARNING → 改直接探针）/ F-S9-P039-3（P3，DESIGN §4「后续 U-P038-1 FileNotFoundError」预期被证伪——更早的 LimitRuleError 先触发）。
- **结论**: **Step 9 pass**——主缺陷 U-P038-2 修复完成；CHECKLIST **25/25**；随后执行 Step 10（§3.44.2）。
- **提交与 CI**: 提交 [`7d96547`](https://github.com/StormstoutLau/Factor_Trading/commit/7d96547)（8 文件 **+802/−4**：`core/data.py` +12/−1、新测试 104 行、四文档 + PROGRESS/CHANGELOG）→ CI run [`44061765966`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44061765966) **success**（`lock-check` 8s + 3.10 1m43s + 3.11 1m59s + 3.12 1m30s 四 job 全绿）；文档回填 `cbb7d0b` → CI run `44062252522` success。

### 3.44.2 P-039 Step 10 ADD 审计（同基座独立视角，2026-11-17）

- **审计基线**: `377b26a..cbb7d0b`（2 提交 / 8 文件 **+803/−4**）；**基座披露**：作者与审计同为 DeepSeek-V4.1-Flash → **RULE-5 不成立**，U-P039-3 维持 pending。
- **Phase 0-4**: spec 质量门 5/5；完整性（代码 1 文件 +12/−1 / 测试 104 行 5 用例 / 零改动面 diff 全空）；保真度六项逐行（三段式 / 计数口径 / logger 条件 / 四 kind 回退 / 缓存段零 diff）；必要性（12 行新增全归属 D1/D2，零游离）；语义达成（缺日补齐、未上市期 NaN、无新增静默）。
- **E1-E5**: E1 七项门禁复跑全绿（765 / 13·752 / 122·189 / 103 files 0 / 22 / uv 0）；E2 真实数据探针；E3 静态读码绑 `7d96547`；E4 盲区（无死参数 / 无弱断言 / 零新增静默）；E5 无推测入结论。
- **口径补记**: RESEARCH「81 日」= 对 close 全量 1475；窗口（1460 日，起 2020-01-23）口径为 **80 日**（差 1 日 = 2020-01-10 落在窗口起点前；初稿误归因 2020-01-02 在窗口外——其乃 raw adj 首行并不缺失，终审 F-U3-P039-2 订正）。
- **发现**: **0 P1/P2 + 2 P3 当轮处置**——F-S10-P039-1（IMPL §1 black 121 → **122·189**）/ F-S10-P039-2（CHECKLIST 头部目标读数补 `tests/*.py` **85**）；2 观察（V3 夹具构造重复 / INFO 日志不可观测属 U-P038-1 范围）。
- **结论**: **Step 10 pass**——批次可关闭（U-P038-2 done，U-P039-4 独立跟踪）；仅剩 U-P039-3 异构终审（需用户启动异构基座会话）。

### 3.44.3 P-039 U-P039-3 异构终审（GLM-5.3-Flash，2026-11-17）

- **基座披露（RULE-4）**: 终审会话逐字自报 `You are powered by the model named GLM-5.3-Flash.` ≠ 四文档/实施/审计作者 DeepSeek-V4.1-Flash → **异构条件成立**（P-039 五轮复审首次）。
- **E1（七项门禁独立复跑）**: pytest **765 passed**（88.18s）/ golden **13 passed, 752 deselected** / mypy 12 面 **103 source files 0** / black **122·189** / AST **22** / `tests/*.py` **85** / `uv lock --check` exit **0**。
- **E2（终审独立编写探针）**: ① 修复面四读数全中（`(1460,5688)` / cols_equal / 全 NaN 行 0 / 交叉 NaN 0）；② **81/80 口径精确核算**——全量 close 1475 − adj 1394 = **81**（逐年 9/8/10/16/31/7 与 RESEARCH §2 逐字一致），窗口起点 2020-01-23 前缺 **1 日（2020-01-10）** → 窗口缺 **80**（实证 §8.5 口径补记）；③ U-P039-4 根因定向——bse 3 只 / `infer_board→bse` / close 首日有值 3/3 / `resolve_limit("bse",False,2020-01-23)` 抛 `LimitRuleError`（文案逐字）；④ `engine.setup()`（`data_dir=Path`）复现 `LimitRuleError`（非 FileNotFoundError）；⑤ INFO 压制证实（effective level=30）。
- **E3（静态读码 @`7d96547`）**: diff 与 IMPL §3.1 逐字一致；零改动面七处全空；numstat `12 1`。
- **E4（盲区扫描）**: CHECKLIST 25 行全 ✅（4 处 `[待 Step 9]` 均为字面引用）；台账六行齐备；测试无死参数/弱断言；零新增静默；四文档无 TODO/占位。
- **E5**: 无推测入结论。
- **发现**: **0 P1/P2 + 2 P3 当轮处置**——F-U3-P039-1（头部状态行未反映 Step 10/终审 → 当轮更新）/ F-U3-P039-2（§8.5 与 §3.44.2 口径补记误归因「2020-01-02 在窗口外」，实为 2020-01-10 落在窗口起点前、2020-01-02 乃 raw adj 首行不缺失 → 当轮订正两处）；终审探针两处**自纠披露**（str data_dir 违反 `config.py:341` 的 `Path` 注解 / 全量缺失首算误用窗口化 close 得 66 → 改全量重算得 81；均非仓库缺陷）。
- **结论**: **U-P039-3 异构终审 pass → P-039 批次关闭**。U-P038-2 done；U-P039-1/-2 pending（条件触发）；**U-P039-4（P1，bse 规则缺口）独立跟踪待立项**；O-P039-1/-2 观察归档。详见 [CHECKLIST_p039 §9](CHECKLIST_p039_adj_factor_coverage.md)。
- **提交与 CI**: 终审提交 `e888df3`（2 文件 +46/−5）→ CI run [`44065302270`](https://github.com/StormstoutLau/Factor_Trading/actions/runs/44065302270) **success**（`lock-check` 6s + 3.10 2m2s + 3.11 2m1s + 3.12 1m36s 四 job 全绿）。

### 3.45 P-040 Step 1-2 调研与复审（bse 规则表日期维度补齐，2026-11-17）

- **触发与判档**: 用户「立项 P-040 修复 U-P039-4」；**T1**（Layer-1：`tests/` + `filter/limit_rules.py` 行为变更）。
- **取证（E1/E2/E3）**: ① `infer_board` 无日期维度，`RULES` 的 bse 仅 `2021-11-15` 起 → 真实数据窗口 **1460** 日中 **436 日**不可解析（`2020-01-23..2021-11-12`）；② 真实数据 `8`/`4` 前缀 **3** 只（`832317`/`833874`/`833994`，无 `4xxxx`），覆盖 `2020-01-02..2021-11-05`，2020-07-27 精选层复牌首日 `833874` **−30.70%**（前收 NaN → 天然不限制）；③ 掩码影响按生产 `EPS=0.005` 复跑：M-A 与全段 30% 均 **0 涨停 / 0 跌停**（4380 单元格）；④ 拟议规则下 `setup()` 通过 `build_masks()`，推进到 U-P038-1 `FileNotFoundError`。
- **监管事实（外部来源）**: 新三板创新层/基础层集合竞价 **+100%/−50%**（2018-01-15 施行）→ 精选层 **±30%**（2020-07-27 开市）→ 北交所 **±30%**（2021-11-15 开市）；三者「成交/上市首日不设涨跌幅」。
- **方案裁决**: **M-A**（`RULES` 增补 bse 两段 + `RULESET_VERSION` bump）；拒绝 M-B（`infer_board` 签名改动）/ M-C（创新层比例事实错误）/ M-D（捕获降级，同型 P-039 缺陷）/ M-E（精选层失效）/ M-F（数据侧）/ M-G（掩码扩展不解决崩溃）。
- **Step 2 复审（同基座）**: **2 P2 + 3 P3 当轮处置**——F-S2-P040-1（EPS 口径 1e-4 → 生产 0.005 复跑）/ F-S2-P040-2（精选层 < −30% 成因推测删除）/ F-S2-P040-3（M-C 公平对照）/ F-S2-P040-4（补 M-G）/ F-S2-P040-5（O-P040-4 措辞）；新建 O-P040-5（`_RULE_INDEX` 死代码）。
- **未决**: U-P040-1（异构终审预留）/ O-P040-1~5。
- **下一步**: Step 3 DESIGN（D1-D4 / I1-I6 / V1-V6）。

### 3.45.1 P-040 Step 9 实施（TDD + 真实数据，2026-11-17）

- **落码**: [filter/limit_rules.py:19](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L19) 版本行 + [L67-72](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L67-L72) bse 四段；`git diff --numstat` = **`7 4`**；新增 `except` / `raise` / `# type: ignore` 均 **0**，`^[+-]\s*def ` = **0**。
- **测试**: 新建 [tests/test_p040_bse_limit_rule_gap.py](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p040_bse_limit_rule_gap.py)（6 用例）。红态 **`5 failed, 1 passed in 0.85s`**（V1/V2/V3/V5/V6 FAIL；V4 PASS）→ 绿 **`6 passed in 0.58s`**；既有 `test_limit_rules.py` **7 passed**。
- **门禁九项**: pytest **771 passed** / golden **13 passed, 758 deselected**（目录空）/ black **123·190** / mypy 12 面 **103 files 0** / AST **22** / `tests/*.py` **86** / `uv lock --check` exit 0 / 双载体与 `pyproject`·`uv.lock` diff 空 / 代码 1 文件。
- **真实数据 D4**: `resolve_limit("bse", False, 2020-07-26)` = `(1.00, −0.50)`、`2020-07-27` = `(0.30, −0.30)`；`engine.setup()` **推进到** `FileNotFoundError: 因子文件不存在: ...UTR_turnover_new.pkl`（U-P038-1），**不再抛 `LimitRuleError`**。
- **实施期发现**: F-S9-P040-1（P3，红态汇总行初写 4F/2P，漏计 V3 版本断言 → 实测 **5F/1P**，已订正）/ F-S9-P040-2（P3，V6 首行 ref NaN 未单列断言，属既有契约）。
- **提交与 CI**: 提交 `5adab76`（7 文件 **+573/−6**）；CI run **`44081519166`** 四 job 全绿（lock-check 9s / test 3.10 2m1s / 3.11 2m6s / 3.12 2m1s）。
- **结论**: **Step 9 pass**——主缺陷 U-P039-4 修复完成；CHECKLIST **25/25**；批次仍 in-progress（Step 10 审计 + U-P040-1 异构终审待办）。

### 3.45.2 P-040 Step 10 ADD 审计（同基座，2026-11-17）

- **审计基线**: 代码 `5adab76` / 文档 `da2890f`；E3 行号绑 `5adab76`；审计者自报 DeepSeek-V4.1-Flash（同源，U-P040-1 第 5 轮）。
- **Phase 0-4**: 全部 pass——① 规格质量门：四文档模糊词 **0 命中**；② 完整性：D1-D4 全落地；③ 忠实度：生产面 diff 与 IMPL §2.1/2.2 逐字一致，测试 76 行与 §2.3 逐字一致（`--collect-only` = 6）；④ 必要性：生产面仅 `filter/limit_rules.py` **+7/−4**，无越界；⑤ 语义：崩溃消除（E2 **11,800** 次解析 0 缺口）+ 半开边界正确（`2018-01-15` 命中 / `01-14` 抛）+ 真实 bse 掩码 0 误判（有效单元格 **1,080**）。
- **发现**: **0 P1 + 1 P2 + 3 P3**——F-S10-P040-4（**P2，范围外**）：E4 扫描 5,688 列发现 **294** 只未识别代码（`920`×293 + `302`×1）回落 main → 约 **2,752** 单元格掩码误判 → **新登记 U-P040-2，建议立项 P-041**；F-S10-P040-1（P3）`2018-01-15` 端点无 CI 断言 → O-P040-6；F-S10-P040-2/-3（P3）436 vs 472 工作日、4380 vs 1080 单元格两处口径并列。
- **取证矩阵（RULE-6）**: 11 行 E1-E5 全覆盖，无 E5；详见 [CHECKLIST_p040 §8](CHECKLIST_p040_bse_limit_rule_gap.md)。
- **结论**: **Step 10 pass**——P1=0；批次仍 in-progress，**待 U-P040-1 异构终审**。文档提交 `96f499b`；CI run **`44082820020`** 四 job 全绿。

### 3.45.3 P-040 U-P040-1 异构终审（GLM-5.3-Flash，2026-11-17）

- **基座**: 终审会话自报 **GLM-5.3-Flash** ≠ 作者 DeepSeek-V4.1-Flash → **RULE-5 异构成立**（此前五轮同源）；E3 行号绑 `5adab76`（终审时 HEAD `a9bf891`）。
- **E1 七门禁**: pytest **771**（64.62s）/ golden **13·758**（目录净）/ black **123·190** / mypy 12 面 **103 files 0**（CI 逐字命令）/ AST **22** / `tests/*.py` **86** / uv exit **0**——全部命中目标读数。
- **E2 六探针**: ① **红态内存复现**（`RULES`→旧 2 条 + 版本→旧值，仓库零改动）= **5F/1P**（唯一 PASS=V4），与 B7 逐字一致；② 边界语义 `2018-01-12/14` RAISE、`01-15` 命中 `(1.0,−0.5)`、四组区间零重叠；③ 真实数据 **1460/436**、覆盖 `n=374/371/371`、复牌收益 **−19.4813% / −30.7036% / −18.2927%**、窗口掩码 **0-0**（gross 4380）；④ U-P040-2 量化逐位吻合（920×293+302×1=**294**、9494、@main 2072/1163 vs @bse 319/164、误判差 **2752**、`302132` 02-02..02-13 连 8 日 ≈+20%）；⑤ `engine.setup()` 推进 U-P038-1 `FileNotFoundError`（`trade_dates=1460, first=2020-01-23`）；⑥ 对抗探针：真实数据停牌/复牌首日 `limit` 全 NaN、次日 = 复牌收盘 ×(1±30%)。
- **E3**: [limit_rules.py:19](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L19) + [L67-72](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L67-L72) + 测试 76 行与 IMPL §2.1-2.3 逐字一致；`len(RULES)`=**13**。
- **E4（发现 1 项）**: `cn_a_2026_07` 残留 15 处全为历史记载；golden JSON 无 `ruleset_version` 字段（bump 与 golden 零耦合）；`*.py` 无散落 bse 魔数；CI 三 run（44082016579/44082820020/44083231213）四 job 全 success；**F-U3-P040-1（P3）**：DESIGN §6/§7.1「11 → **15**（+4）」算术错误（bse 2→4 为替换，净 +2 → **13**）——五轮同源复核均未拦住，两处当轮订正并注记。
- **E5**: 无推测入结论。
- **结论**: **U-P040-1 pass（0 P1/P2 + 1 P3 当轮订正）→ 批次 P-040 关闭**；U-P040-2（P2，920/302 号段，约 2752 单元格掩码误判）待立项。

### 3.46 P-041 Step 1-8 调研、设计、规格与清单（infer_board 号段表补齐，2026-11-17）

- **触发与判档**: 用户「立项 P-041 修复 U-P040-2」；**T1**（Layer-1：`tests/` + `filter/limit_rules.py` 行为变更）。
- **取证（E1/E2/E3）**: ① 真实数据 5,688 列中 **294** 只未识别（`920`×293 + `302`×1，其他 0）；② `302132`：`2020-08-24` 前 154 收益日 **0** 个 >10.5%（max +10.02%）、后 1,310 日 **27** 个（max +20.04%，2023-02-02..02-13 连 8 日 ≈+20%）；③ `920`：有效价 **256,728** / 有效收益 **248,957**，三段收益 7,144/25,208/216,605，>10.5% 分别 525/1,210/7,759，max 100%；④ 掩码翻转 **2,755**（920 @main `2072/1163` → @bse `319/164`；302132 @main `10/1` → @gem `7/1`）；⑤ 拟议映射 5,222,448 次解析 **0 缺口**。
- **外部事实（T1/T2）**: `920`=北交所（2023-11-17 启用通知、2024-04-22 增量启用、存量前三位改 920 后三位不变、2025-10-09 全面切换报道）；`302132`=创业板（中航电测 `300114` → 中航成飞 `302132`，2025-02-17 启用）。来源见 [RESEARCH_p041 §4](RESEARCH_p041_infer_board_segments.md)。
- **方案裁决**: **M-A**（前缀表增 `302`/`920` + 版本 bump）；拒绝 M-B/M-G（无转板日数据：`list_date_df.pkl` 仅 `list_date` 单列、`universe/` 缺失）、M-C（无板块字段）、M-D（映射散落两处）、M-E（维持 2,755 单元格失真）、M-F（920 全段 30% 与 2020 集合竞价段数据不符）。
- **版本口径**: `cn_a_2026_11` → **`cn_a_2026_11b`**（映射变更改变 2,755 单元格结果；同步 P-040 V3 **两行**）。
- **复审链**: Step 2 **1 P2 + 4 P3**（口径混用 / 表头 / 锚点 / 未取证表述 / 缺来源）；Step 4 **1 P2 + 2 P3**（D4 全列判据 / 合并断言 / 命名约定）；Step 6 **1 P2 + 2 P3**（两行耦合 / 首行 NaN / 红态精确化）；Step 8 **0 P1/P2 + 2 P3**（B 组标题 / D5 口径）。
- **未决**: U-P041-1（异构终审）/ O-P041-1~4。

### 3.46.1 P-041 Step 9 实施（TDD + 真实数据，2026-11-17）

- **落码**: [filter/limit_rules.py:5](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L5) docstring + [L85](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L85)/[L89](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L89) 前缀元组 + [L19](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L19) 版本；**+4/−4**。
- **测试**: 新建 [tests/test_p041_board_segments.py](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p041_board_segments.py)（7 用例）；P-040 两行订正（L40/L41）。
- **红→绿**: 红 **`6 failed, 1 passed in 0.73s`**（V3 唯一 PASS）→ 绿 **`7 passed`**（+ P-040 `6 passed`，合计 `13 passed in 0.66s`）。
- **门禁九项**: pytest **778 passed** / golden **13·765** / black **124·191** / mypy 12 面 **103 files 0** / AST **22** / `tests/*.py` **87** / `uv lock --check` exit 0 / 双载体与 `pyproject`·`uv.lock` diff 空 / 代码 1 文件。
- **真实数据 D4-D6**: `infer_board` 映射正确；920×293 / 302×1 / 总列 5,688；`len(RULES)=13`；全列遍历后 **`unknown=0`**；掩码翻转 **2,755**；`setup()` 推进到 U-P038-1 `FileNotFoundError`（`trade_dates=1460`）。
- **实施期发现**: F-S9-P041-1（P3，black 将 V4 `DatetimeIndex` 合并为单行，IMPL §2.5 已同步）/ F-S9-P041-2（P3，变更行数实测 +4/−4，初稿 +3/−2 已订正）。
- **提交与 CI**: 提交 `0196e24`（9 文件 **+934/−7**）；CI run **`44091229154`** 四 job 全绿（lock-check 6s / test 3.10 2m5s / 3.11 1m41s / 3.12 1m22s）。
- **结论**: **Step 9 pass**——主缺陷 U-P040-2 修复完成；CHECKLIST **30/30**；批次仍 in-progress（Step 10 审计 + U-P041-1 异构终审待办）。

### 3.46.2 P-041 Step 10 ADD 审计（同基座，2026-11-17）

- **审计基线**: 代码 `0196e24`（E3 绑此 hash）；审计者自报 DeepSeek-V4.1-Flash（同源，U-P041-1 第 5 轮）。
- **Phase 0-4**: 全部 pass——① 规格模糊词 **0 命中**；② D1-D4 全落地；③ 生产面 diff 与 IMPL §2 逐字一致、测试 96 行与 §2.5 逐字一致；④ 生产面仅 `filter/limit_rules.py` **+4/−4**；⑤ 语义：E2 **5,222,448** 次解析 0 缺口、边界 `2018-01-15`/`2020-08-24` 正确、真实限价抽样 10%→20%→30% 吻合。
- **发现**: **0 P1 + 0 P2 + 2 P3**——F-S10-P041-1（E4 辅助数据 2 个非标准标签 `TS0018`/`T00018`，不在价格矩阵 → **O-P041-5**）；F-S10-P041-2（D4「unknown=0」范围限定为 `close` 5,688 列；`adj` 0、`list_date` 1、`stock_name` 1）。
- **取证矩阵（RULE-6）**: 10 行 E1-E5 全覆盖，无 E5；详见 [CHECKLIST_p041 §8](CHECKLIST_p041_infer_board_segments.md)。
- **结论**: **Step 10 pass**——P1=0/P2=0；批次仍 in-progress，**待 U-P041-1 异构终审**。

### 3.46.3 P-041 U-P041-1 异构终审（GLM-5.3-Flash，2026-11-17）

- **基座**: 终审会话自报 **GLM-5.3-Flash** ≠ 作者 DeepSeek-V4.1-Flash → **RULE-5 异构成立**（此前五轮同源）；E3 行号绑 `0196e24`（终审时 HEAD `6b89403`，工作区净）。
- **E1 七门禁**: pytest **778**（41.56s）/ golden **13·765**（目录净）/ black **124·191** / mypy 12 面 **103 files 0**（CI 逐字命令）/ AST **22** / `tests/*.py` **87** / uv exit **0**——全部命中目标读数。
- **E2 五探针**: ① **红态内存复现**（`infer_board`→旧前缀副本 + 版本→`cn_a_2026_11`，仓库零改动）= **6F/1P**（唯一 PASS=V3），与 B8 逐字一致；② 边界负例 `bse 2018-01-14` / `gem 2009-10-29` RAISE、`01-15`/`10-30`/`08-24` 分段正确；③ 真实数据量化逐位吻合（映射 2/2、`len(RULES)=13`、920=293/302=1、@main `2072/1163`→@bse `319/164` 翻转 **2752**、`302132 10/1`→`7/1` 翻转 **3**、非 main 覆盖 **5,222,448×0**）；④ 引擎探针推进 U-P038-1 `FileNotFoundError`（`trade_dates=1460`）；⑤ **全新进程**遍历 5,688 列 `unknown=0`、`700001` 仍回落 main。
- **E3**: L5 docstring + L19 版本 + L85/L89 两元组 + 测试 96 行与 IMPL §2 逐字一致（`git show 0196e24` 绑定）。
- **E4（0 缺陷）**: 旧版本字面量 `"cn_a_2026_11"` 精确扫描 **0 命中**；五源扫描独立复核（`close/adj/return` 0、`list_date` 1、`stock_name` 1 → O-P041-5 成立）；计数链 9 组全对（5,394+294=5,688、30=6+9+7+8、7,144+25,208+216,605=248,957、(2072−319)+(1163−164)+3=2,755 等）；CI 双 run（44091229154/44092040919）四 job 全 success。
- **E5**: 无推测入结论。
- **探针自纠披露（F-U3-P041-1，P3）**: 终审探针首跑 `unknown_board_count()=4`——P-A 内存补丁的旧版 `infer_board` 副本忠实记录未知前缀（v1/v2 首断言中止各记 1 个 + v3 `700001` + v4 `920493`），restore 不清 `_unknown_prefixes`；以全新进程复核 `unknown=0` 确证非生产缺陷。
- **结论**: **U-P041-1 pass（0 P1/P2 + 1 P3 探针侧披露）→ 批次 P-041 关闭**；遗留 O-P041-1~5 均为观察项。

### 3.47 升级总纲调研（回测→回测/实盘一体化，2026-11-17）

- **触发**: 用户要求分析新增 7 大能力（持仓风险监控+实时+舆情/组合优化/资金仓位/量化择时对标vectorbt/策略注入与生命周期/QMT-CTP对接微服务/FastAPI+WS毫秒推送），先盘点现状再派发 subagent 深入调研生成升级总纲。
- **性质**: **跨批次 pre-batch 总纲**（非单 SPEC 批次）；产出 [UPGRADE_MASTER_PLAN.md](UPGRADE_MASTER_PLAN.md)，整合取代三份旧提案（BACKTEST_ENGINE_UPGRADE_PLAN/architecture_upgrade_plan/INTEGRATION_PROPOSAL）。
- **盘点结论**: 多数能力已有基础——4 优化器（EqualW/MinVar/MVO/RiskPar）、五维风控（含情绪）、Guard Pipeline、risk_manager（止损/盯市）、Plugin Registry、EventLog、Brinson 归因、Walk-Forward、`LiveTradingBridge` ABC（骨架，已接 OrderIntent）；**FastAPI/WebSocket 全仓空白**（web/server.py 仅静态服务）；数据为批量 pkl 非流式、引擎逐日 bar 非事件 tick。
- **调研方式**: 4 subagent 并行（内部扩展点 + vectorbt择时/组合优化 + QMT/CTP/FastAPI + 风险/舆情/策略生命周期），来源见总纲 §8。
- **总纲要点**: 五大架构原则（高内聚/低耦合/高性能/可追溯/可单独验证审计）+ 机械门禁；目标分层 `services→live→core←strategies`（core 零上行依赖）；统一 Strategy Protocol + 回测/实盘双适配器；7 功能→模块映射（各含独立验证审计出口）；批次路线图 P-042~P-056（关键路径 数据契约→事件总线→策略接口→择时/仓位→风险overlay→策略生命周期→做空账目→QMT网关→FastAPI/WS→微服务）。
- **关键前置/开放问题**: U-P031-1（做空账目，截面多空/月差硬前置）、U-P025-1（EventLog 接入）、data.py/data_v3.py 统一；QMT 仅 Windows、A股现货不走 CTP、毫秒级口径（Level-1 源 3s）、PyPortfolioOpt 新依赖——待用户裁决（总纲 §7）。
- **下一步**: 用户裁决开放问题后，从 P-042（数据契约统一）起逐批走 SPEC_PROCESS 十步 + 异构终审。

### 3.47.1 UPGRADE_MASTER_PLAN 独立复审与盲区扫描（DeepSeek-V4.1-Flash，2026-11-17）

- **对象/基座**: 总纲初稿 `646f40e`（306 行）；初稿由 Qwen4-Max 基座生成，本次复审 DeepSeek-V4.1-Flash → **RULE-5 异构成立**；只读核验 + 文档修订，不改代码。
- **E1/E3 核验**: FastAPI/uvicorn/WebSocket 全仓 **0 命中**；`live`/`services`/`strategies` 三目录均不存在；`redis>=4.5.0`(L45)/`sqlalchemy>=2.0.0`(L42)/cvxpy/scipy/sklearn/pydantic 已声明，`import-linter`/PyPortfolioOpt/fastapi/uvicorn/xtquant 未声明；CI mypy 靶不含新目录且仓库无 `.pre-commit-config.yaml`；`tests/golden/` 实为 **7 份 JSON（G1-G7）**、`-k golden` 收集 **13 项**；4 优化器/3 协方差估计器/`round_lot_optimize`、`LiveTradingBridge` ABC L69-128、`engine_v2.run()` L341-441、`engine_v3._rebalance_kernel` L78-153 锚点全部成立。
- **E4 盲区扫描**: `core/` 内 kill_switch/emergency/circuit_breaker/fat_finger/auth/token/jwt/secret **0 命中**；无交易日历/时段模块；总纲初稿 0 处提及合规报备/TLS/密钥/公司行为/时区/parity/多策略资金/监控告警。
- **发现**: **3 P1 + 12 P2 + 12 P3，全部当轮处置**。P1：①实盘安全与合规硬约束缺失 → 新增 §3.0 S1-S7 + 新批次 P-052 实盘安全闸门；②路线图顺序矛盾（原 P-050 截面多空早于硬前置 P-051 做空账目）→ 做空账目前移 P-050、模板 P-051、拆出 P-058；③依赖图缺 `live/services→strategies` 边 → §2.1 完整边集 + §6 允许/禁止矩阵。P2 覆盖：CI/类型靶未含新目录、P-042 漏 `data_provider.py`、漏复用 `target_positions.py`、golden 零重录口径矛盾、公司行为/交易日历/数据质量/parity/多策略资金/鉴权/可观测性、xtquant Windows-only 与 Linux CI 冲突。P3 覆盖 Guard 6 类枚举、agents 13 模块、Plugin Registry 锚点、golden 7/13 口径、`live_bridge` 行号、SERVICES「只读扇出」与「策略管理」矛盾等事实订正。
- **修订落盘**: [UPGRADE_MASTER_PLAN.md](UPGRADE_MASTER_PLAN.md) 新增 §3.0、§10（证据矩阵/发现清单/盲区清单/编号映射/观察项），并订正 §1-§7；路线图改为 P-042~P-058（含新增 P-052/P-058）。
- **未决观察项**: O-R1（golden 测试 docstring 写 G1-G6 vs 实有 G1-G7，注释漂移）、O-R2（xtquant Python 版本/Linux 不可装，待 P-053 RESEARCH 取证）、O-R3（程序化交易报告阈值，待 P-052 RESEARCH 取证）。
- **结论**: 复审 pass（修订后总纲与代码事实一致、路线图自洽、实盘安全/合规边界补齐）；待用户裁决 §7 开放问题后从 **P-042** 起立项。

### 3.47.2 总纲 §7 十四项开放问题调研（2026-11-17）

- **性质**: pre-batch RESEARCH（非单批 SPEC）；产出 [RESEARCH_upgrade_open_questions.md](RESEARCH_upgrade_open_questions.md)，覆盖 §7 全 14 项，含官方监管/交易所/厂商文档 + 社区实践 + 本仓库代码锚点。
- **通道变局（最重要发现）**: miniQMT 自 2026-07 起多家券商停止新申请并清退存量；**华鑫证券公告 2026-10-30 收盘后关闭 miniQMT**；QMT 标准版内置 Python 3.6.x 且 2026 起多地关闭文件读写/外网；PTrade 为券商云端单文件沙箱；仅券商机构 API（宽睿 OES 等）/CTP 支持完整外部接入。总纲「Windows + xtquant 常驻网关」假设已不稳健，**P-053 改为「交易通道网关」并前置通道可行性门**。
- **做空路线**: 证监会 2024-07-11 暂停转融券、融券保证金升至 100%/120%；融券余额 2024-08 降至约 137 亿元（较峰值降逾九成）；市场中性转向 IF/IC/IM 对冲。**P-050 改为「空头与期货账目」、期货保证金优先**；股票负持仓降为研究模式；P-058 默认股指期货对冲。
- **其余结论**: Q2 四级延迟 SLA（L1 3s / L2 10–50ms / 总线 p99≤20ms / WS p99≤50ms / 下单确认 p99≤100ms）；Q4 CTP 锁定期货期权（openctp 支持 Py3.7–3.13/Linux）；Q5 一期公告+Tushare 新闻约 1000 元/年、AKShare 兜底、无社交爬虫；Q6 `DataProvider` 唯一端口 + 数据指纹 + golden 默认零重录；Q7 PyPortfolioOpt 仅 `[research]` 对拍、核心自研；Q8 滚动重估+滤波概率+BIC+PBO；Q9 自用定位+程序化报备+速率上限 ≤1 笔/秒、≤1000 笔/日；Q10 分层 parity 阈值 + 20 日/100 笔 paper；Q11 虚拟子账户+净额+分层优先级；Q12 柜台/Tushare/AKShare 三级源 + 本地快照；Q13 最小观测栈；Q14 独立 `[qmt]`/`[ctp]` extra，不假设 3.12。
- **P0 待裁决（已于 §3.47.3 裁决）**: Q1 交易通道、Q3 期货账目/做空路线、Q9 自用定位与报备、Q14 QMT Python/extra；当时口径为不裁决则 P-053 不得立项。
- **总纲回写**: §7 增加调研入口与 P0 警示；§5 P-050/P-053/P-058 口径同步；§3.0 S4 补报告字段与速率上限；§3 F6 补 2026 通道变化注记；§9 下一步改为优先 P0 四项。

### 3.47.3 总纲 §7 P0 裁决与实施粒度（2026-11-17）

- **用户裁决 D1-D5**: ①**多通道预留**（机构 API/QMT/PTrade/CTP/半自动均保留适配器）；②**自用工具 + 完成程序化报备**；③**期货账目优先、股票融券仅研究**；④接受**独立 Windows venv + 可能的 3.6 移植层**；⑤**宜粗不宜细**：开源数据优先（AKShare/交易所/巨潮）→ synthetic fixture → 付费（Tushare 可选）→ 本地在建管道（`E:\Macro_Data`/`E:\FinDatasets`/`F:\Open_Data`，**仅分析、暂不接入**）。
- **回写**: 总纲新增 §7.1（D1-D4 裁决表）/§7.2（粒度与数据策略）；§5 P-042/P-046/P-049/P-050/P-053 前置与验收同步；§9 下一步改为「P0 已裁决，从 P-042 立项，先 synthetic 后接数据」；调研文档新增 §0.1/§2.3/§5 裁决记录，Q5/Q6/Q12/Q13 补粒度注记。
- **结论**: P0 四项不再阻断；P-053 可立项但仍先交付 `ChannelCapability` + `MockLiveBridge` 骨架；每批必须有无外部数据的 synthetic fixture + golden，禁止因数据缺失阻断开发。

### 3.47.4 总纲二轮独立复审：幻觉排查（GLM-5.3-Flash，2026-11-17）

- **基座（RULE-5 异构成立）**: 复审 GLM-5.3-Flash ≠ 回写 DeepSeek-V4.1-Flash ≠ 初稿 Qwen4-Max；E1 探针脚本 `probe_master_review_r2.py`（可重放，全量重验不信任前轮结论）。
- **重验成立（抽样）**: FastAPI/uvicorn/WebSocket 全仓 0 命中；agents 13 / streamlit 5 页 / tests 87 / golden G1-G7 / core 36；cli 恰 5 子命令；invariants I1-I7（8 个 check_*）；event_log ring buffer（L2/L46/L63，buffer_size=500）；pyproject 行号全对（scipy L31/cvxpy L34/pydantic L35/sklearn L39/sqlalchemy L42/redis L45）；live_bridge ABC L69-128 / Mock L144-242；portfolio COV L26-30 / round_lot L394 / build_optimizer L426；SignalTranslator L402 / T0FuturesPolicy L259；v2 run() L341 / v3 内核 78-153；limit_rules L19/L81/L132。
- **发现**: **0 P1 + 3 P2 + 11 P3（14 项），全部当轮处置**。P2：①路线图「已裁决（Q5/Q7）」与调研 §5.2 待确认清单矛盾 → §5.2 重写为 D5 粗粒度采纳表；②§6 把 PyPortfolioOpt 归 `[dev]` 与「仅 `[research]` 对拍」矛盾 → 改 `[research]`；③§3 F1 舆情仍写「Tushare 优先」与 D5 开源优先矛盾 → 改写。P3 代表项：**TWAP 归属错误**（在 `order_strategy/strategies.py` L118 而非 execution.py；§1.1 拆分订正 + F6 改为复用既有 order_strategy + O-R4 登记 ARCHITECTURE 同源错误）、CI 44101454276 归因订正、LiveOrder L46→L47、golden 13 项拆分措辞、§10.5 P-053 前置补 044、§1.4 补 D3、F7 补「部分指数 5s」、头部补调研指引、调研 §3 加状态注记。
- **观察项**: O-R4 新增（ARCHITECTURE「VWAP/TWAP/Close」归属 + 「10 种过滤器」列举 9 类）；O-R1~R3 维持。
- **结论**: 二轮复审 pass（0 P1）；总纲与仓库事实一致、三方文档一致，未发现虚构锚点或无源外部断言；不改代码，门禁基线沿用。

### 3.48 P-042 数据契约统一（Step 1-2 调研，2026-11-17）

- **触发**: 用户「开始 P-042 数据契约统一」；判档 **T1**（`core/` + `tests/`，契约变更）。
- **关键前提（E3 复核）**: **P-004 B1-B3 已完成**——`DataManager` 已注入 `DataProvider`、`DataLoaderV3` 死 API 已删、协议签名已对齐；P-004 明确后置 **B4 端口扩全** 与 **agents 直读 `data_dir`（U-P004-4）**。因此 **P-042 不重做 P-004、不重试 V1/V3 合并**（P-004 M-C 已证伪），只承接 B4 + 残余契约缺口。
- **真实缺口 G1-G6**: G1 `load_factor` 直接 `pd.read_pickle`（data.py L564-569）绕过端口；G2 `IDataManager` 未声明 filter/factor 实际消费的 8 个矩阵属性（`close/open/adj_factor/suspend/st/industry/mktcap/universe`）；G3 `agent_framework.py` L979/L989 直读 `data_dir` 下 industry/mktcap；G4 无 `IStreamingFeed`/`MarketEvent`；G5 无矩阵指纹；G6 无统一合成夹具。
- **方案判定**: **M-A（契约收口，不合并实现）**——① `DataProvider.load_factor` + `DataManager.load_factor` 改走端口；② `IDataManager` 补矩阵属性；③ agents 越界改门面；④ `IStreamingFeed` + `InMemoryStreamingFeed`（不建 `live/`）；⑤ `data_fingerprint()` + `tests/_synthetic_data.py`；⑥ 明确不复活 P-004 已删 API。M-B（端口扩全）会造第二门面、M-C（V3 取代）已证伪、M-D（仅文档）不达标、M-E（流式优先）空转。
- **批次切分**: B1 端口收口 / B2 协议收口 / B3 流式契约 / B4 可审计（指纹+合成夹具）；B1/B2 零行为，B3/B4 仅新增只读面。
- **Step 2 Review**: pass（同基座；1 P2 + 2 P3 当轮处置）——F-S2-P042-1 总纲「归并」表述与 P-004 证伪冲突 → 题干收窄 + 总纲 §5 同步注记；F-S2-P042-2 基线读数标注「沿用 P-041、Step 9 复跑」；F-S2-P042-3 `IStreamingFeed` 放置位置登记 U-P042-3。
- **未决**: U-P042-1 异构终审（作者 DeepSeek，终审须 GLM）/ U-P042-2 协议 A1 vs A2 / U-P042-3 流式模块位置 / U-P042-4 指纹范围 / U-P042-5 V3 投影不做生产适配器。
- **文档**: [RESEARCH_p042_data_contract.md](RESEARCH_p042_data_contract.md)（§1 题干 / §2 三层事实 / §3 E1 / §4 G1-G6 / §5 M-A~M-E / §6 B1-B4 / §7 S1-S10 / §8 I1-I8 / §9 未决 / §13 Step 2 Review）。
- **下一步**: 待用户确认题干收窄后进入 Step 3 DESIGN；Step 9 需跑 pytest/mypy/black/uv 门禁并回填红绿。

### 3.48.1 P-042 Step 3-4 设计（2026-11-18）

- **决策 D1-D7**: D1 契约收口不合并 V1/V3（不复活 P-004 已删 API）；D2 端口 +`load_factor`（存在性检查 + 逐字错误文案 + `except FileNotFoundError: raise` 保日志奇偶）；D3 `IDataManager` +10 属性（A1，拒绝 A2 子协议）；D4 agents 改门面新增 `load_aux_raw`（**否决 RESEARCH S5 的 `dm.industry/mktcap`**：`mktcap_file` 默认 `None` 门控 + 对齐 `fill_value=0` 会把 `""` 变 `0`，两处均为可证零行为破坏）；D5 `core/streaming.py`（`MarketEvent` frozen / `IStreamingFeed` / `InMemoryStreamingFeed`，`timeout` 不阻塞、订阅覆盖式）；D6 指纹配置驱动固定键集（拒绝「仅已加载」的访问顺序依赖）；D7 `FactorPipeline` 依赖倒置为 `IDataManager` 并移除 `cast`。
- **测试策略**: 新增 16 用例（B1 六 / B2 一 / B3 五 / B4 四），红态 15 FAIL + V4 护栏 PASS；既有测试必改 2 文件（契约成员集合 3→4 / 9→19；P-029 `_FakeDM` +`load_aux_raw` 复刻真实 I/O）。
- **门禁口径**: pytest **778 → 794** / golden 13 零重录 / mypy **103 → 104** / black **124 → 129**（全仓 191 → 196）/ AST `except Exception` 恒 22 / `tests/*.py` **87 → 91** / uv exit 0。
- **Step 4 Review**: pass（同基座；**1 P2 + 3 P3** 当轮处置）——F-S4-P042-1 P2 即 S5 否决（见 D4）；F-S4-P042-2 缺 `except FileNotFoundError` 会多 error 日志；F-S4-P042-3 指纹访问顺序依赖；F-S4-P042-4 P-029 `price` 用例会多 `industry_cache` 计数。
- **未决**: U-P042-1 异构终审（Step 10 → GLM-5.3-Flash）；U-P042-2/3/4/5 已由 D3/D5/D6/D1 关闭；新增 U-P042-6（若 mypy Optional 窄化失败则保留 cast，P3）。
- **文档**: [DESIGN_p042_data_contract.md](DESIGN_p042_data_contract.md)（§1 范围 / §2 D1-D7 / §3 签名 / §4 B1-B4 / §5 V1-V16 / §6 I1-I12 / §7 R1-R8 / §10 Step 4 Review）。
- **下一步**: 进入 Step 5 IMPL（四批可独立提交；B1 先行）。

### 3.48.2 P-042 Step 5-6 实施规划（2026-11-18）

- **任务拆解**: B1 端口收口（provider `load_factor` / `DataManager.load_factor` 改走端口 / `load_aux_raw` / agents 两处替换）/ B2 协议收口（+10 属性 / `FactorPipeline` 依赖倒置 / 去 `cast`）/ B3 流式契约（`core/streaming.py`）/ B4 可审计（`data_fingerprint` + `_synthetic_data.py`）；四批可独立提交与 revert。
- **测试规格**: V1-V7 数据契约 / V8-V12 流式 / V13-V16 指纹与夹具；红态预期 `1 passed, 15 failed`（V4 为非回归护栏）；既有测试必改 2 文件（契约成员集合 3→4 / 9→19；P-029 `_FakeDM` +`load_aux_raw`）。
- **低效排除**: 6 行（指纹向量化哈希 / 单次 `exists` / 缓存复用 / 有界队列 / 去 `import pickle` / 统一夹具）。
- **版本核验**: Python `>=3.10`；pandas **3.0.3** / numpy **2.4.6** / pytest **9.0.3** / mypy **2.4.1** / black **26.5.1**（`uv.lock`）；`pd.util.hash_pandas_object` 存在（site-packages `pandas/util/__init__.py` L7-10）；零新增依赖。
- **Step 6 Review**: pass（同基座；**1 P2 + 3 P3** 当轮处置）——F-S6-P042-1 P2：V4 初稿用合成夹具无法覆盖「首因子日前 NaN」（夹具因子首日 = 交易日首日）→ 改自带 6 日迷你数据集 + 夹具因子首日改 `dates[5]`；P3：`absent` 语义、`MarketEvent` 浅冻结、`timeout` 不阻塞三处声明补齐。
- **文档**: [IMPL_p042_data_contract.md](IMPL_p042_data_contract.md)（§1 范围 / §2 任务拆解 / §3 签名与实现 / §4 V1-V16 / §5 低效排除 / §6 兼容与版本 / §7 门禁 / §8 回退 / §9 Step 6 Review）。
- **下一步**: 进入 Step 7 CHECKLIST（16 项验收 + DoR/DoD）。

### 3.48.3 P-042 Step 7-8 验收清单（2026-11-18）

- **清单规模**: **46 项**（A 代码 8 + B 测试 18 + C 不变式 13 + D 门禁/提交/文档 7）；每项含 **DoR / DoD / 证据出口**，实测列 **0/46**（全部 `[待 Step 9]`，零预填）。
- **用例映射**: V1-V7 数据契约（B1-B7）/ V8-V12 流式（B8-B12）/ V13-V16 指纹与夹具（B13-B16）；B17 红态取证（`1 passed, 15 failed`）/ B18 既有测试订正（2 文件）。
- **Step 8 Review**: pass（同基座；**0 P1/P2 + 3 P3** 当轮处置）——F-S8-P042-1 I7 追溯链拆分标注；F-S8-P042-2 既有测试订正补 B18；F-S8-P042-3 C10（I9）无执行载体 → IMPL V7 增两条 `not in` 断言。
- **文档**: [CHECKLIST_p042_data_contract.md](CHECKLIST_p042_data_contract.md)（§1 A 组 / §2 B 组 / §3 C 组 / §4 D 组 / §5 预填检查 / §7 Step 8 Review）。
- **下一步**: 进入 Step 9 TDD（先写测试取红 `1 passed, 15 failed`，再落码转绿 794；B1 → B2 → B3 → B4）。

### 3.48.4 P-042 Step 9 TDD 实施（2026-11-18）

- **红 → 绿**: 红 `9 failed, 2 passed`（data_contract + fingerprint；V4/V16 PASS）+ `1 error`（streaming `ModuleNotFoundError`）+ 既有测试 `2 failed, 15 passed`；绿 **`33 passed in 3.00s`**（五文件）。实际红态与 IMPL §4.5 预测不同，F-S9-P042-1 当轮订正。
- **落码 B1-B4**: 端口 `load_factor`（`data_provider.py` L33-35/L82-86）；`DataManager.load_factor` 改走端口 + `except FileNotFoundError`（L573-574/L621-622）；`load_aux_raw`（L187-193）；agents L976-984；`IDataManager` +10 属性（interfaces L52-100）+ TYPE_CHECKING L19；`FactorPipeline` 依赖倒置（factor L21/L32）；去 `cast`（engine_v2 L13/L228）；`core/streaming.py`（新建 105 行）；`data_fingerprint` + `_fingerprint_part`（data.py L648-683）；`tests/_synthetic_data.py`（96 行）。
- **门禁（E1）**: pytest **`795 passed, 172 warnings in 42.93s`**（Step 9 首跑 794；ADD 修复 +V17）/ golden **`13 passed, 782 deselected`**（目录净）/ mypy **`104 source files 0`** / black **129·196** unchanged / AST **22** / `tests/*.py` **91** / uv exit **0**；不变式 grep：`read_pickle`(data.py)=**0**、`data_dir`(agents)=**0**、`cast(`(engine_v2)=**0**、已删 API=**0**。
- **实施期发现**: F-S9-P042-1（P3）红态预测失准（V16 实现前即 PASS；streaming 为收集期 error）→ IMPL §10 / CHECKLIST B17 按实测回填；F-S9-P042-2（P3）指纹缓存路径未单独立用例（V13 已覆盖跨实例稳定，记观察）。
- **文档**: [IMPL_p042_data_contract.md](IMPL_p042_data_contract.md) §10 实施记录；[CHECKLIST_p042_data_contract.md](CHECKLIST_p042_data_contract.md) 实测 **47/47**。
- **提交与 CI**: **`84d899e`**（20 文件 +2576/−30）；CI **`44128298986`** 四 job 全绿（lock-check 8s / 3.10 80s / 3.11 91s / 3.12 126s）。
- **下一步**: Step 10 ADD 审计（四阶段 + E1-E5 取证矩阵）→ U-P042-1 异构终审（GLM-5.3-Flash）。

### 3.48.5 P-042 Step 10 ADD 审计（2026-11-18）

- **审计者**: DeepSeek-V4.1-Flash（同源）→ RULE-5 不成立；U-P042-1 第 5 轮。
- **Phase 0-4**: 全过。Phase 0 模糊词 0 命中；Phase 1 D1-D7 全落地；Phase 2 生产 diff 与 IMPL §3 逐字；Phase 3 变更面 20 文件无越界；Phase 4 **发现 P2** 并当轮修复。
- **F-S10-P042-1（P2）**: `mktcap_file` 默认 `None` 时 `load_aux_raw("mktcap")` 抛 `ValueError("未知辅助数据类型: mktcap")`——`_build_provider` 过滤 falsy aux 所致；agents 会误计 `mktcap_cache` 且读不到市值。**修复**：`aux_files` 恒含四类（配置名或默认名），配置门控保留在属性层（`dm.mktcap` 仍 `None`）；新增 **V17**。**DR-P042-1** 登记。
- **F-S10-P042-2（P3）**: E4 盲区——`agents/guru_agent_v2.py` 6 处 + `sentiment_framework.py` 1 处自有 `data_dir`（guru JSON / 情绪资源），非 `DataManager.data_dir` → 不属 G3，登记 **O-P042-5**。
- **F-S10-P042-3（P3）**: `InMemoryStreamingFeed._maxlen` 存而不用 → 删除（零行为）。
- **取证矩阵 E1-E5**: E1 全量 795 / golden 13·782 / mypy 104 / black 129·196 / AST 22 / tests 91 / uv 0；E2 独立探针 `PROBE_OK members=19 fp=sha256:273932e30a18`（raw=磁盘、门控、错误文案逐字）；E3 读码 @`84d899e`；E4 全仓扫描（read_pickle 仅 provider 3 处 / cast 0 / 已删 API 0 / 模糊词 0）；E5 无推测。
- **结论**: **ADD pass（P1=0 / P2=1 当轮修复 / P3=2 / DR=1）**；G1-G6 全关闭；批次仍 in-progress，待 U-P042-1 异构终审。
- **提交与 CI**: `9f08f77`（ADD 修复，7 文件 +123/−34）+ `7ea89ff`（CI 回填）；CI **`44131327084`** 四 job 全绿（lock-check 9s / 3.10 90s / 3.11 129s / 3.12 85s）。
- **下一步**: GLM-5.3-Flash 异构终审（U-P042-1）→ 批次关闭。

### 3.48.6 P-042 U-P042-1 异构终审（GLM-5.3-Flash，2026-11-18）

- **基座（RULE-5 异构成立）**: 终审 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash（Step 2/4/6/8/10 五轮均同源）；全量重验不信任前轮结论，探针/扫描独立编写。
- **E1 七门禁独立复跑**: pytest **`795 passed, 172 warnings in 79.04s`** / golden **`13 passed, 782 deselected`**（目录净）/ mypy **`104 source files 0`** / black **129·196** / AST **22**（新增 ignore 0）/ `tests/*.py` **91** / uv exit **0**——全部命中。
- **E2 七组独立探针**: 端口签名 `["self","name"]`、缺失文案逐字、spy 恰 1 次、`load_aux_raw` 磁盘逐值 + 门控边界、指纹稳定 + **high 单值敏感**（V 系列未覆盖矩阵）、流式覆盖式订阅/seq/关闭语义、协议恰 19 成员；`E2_PROBE_OK fp=sha256:273932e30a18` 与 ADD §8.3 逐字互证（seed=42 确定性）。
- **E3 读码 / E4 盲区**: 生产 `read_pickle` 仅端口 3 处（`data_v3.py:198` 为零 diff 既有）；agents 经 dm 读 `data_dir` = 0；`cast`=0；已删 API=0；无 `live/`；红态逻辑复现 @`9f0dbeb`（五符号不存在 → 「9F2P+1error+2F15P」逐项吻合）；计数链与 CI 三 run（`44128298986`/`44131327084`/`44131894201`）复核全对。
- **发现**: **0 P1/P2 + 2 P3**——F-U3-P042-1 C13 残留旧数 794 → 当轮订正 795；F-U3-P042-2 终审探针 v2 误设 snapshot 预期（订阅前已入队事件按 DESIGN-D5 应保留），探针侧修正披露，仓库零影响。
- **结论**: **U-P042-1 pass，批次 P-042 关闭**——G1-G6 全关闭、DR-P042-1 已验收、O-P042-1~5 观察项、U-P042-6 未触发。
- **提交与 CI**: `83587c1`（终审记录回填）；CI **`44135130615`** 四 job 全绿（lock-check 10s / 3.10 120s / 3.11 108s / 3.12 104s）。
- **下一步**: P-043 事件总线（EventLog 接入引擎，U-P025-1）。

### 3.49.1 P-043 Step 1-2 调研（2026-11-18）

- **题干（范围收窄）**: ① 总线契约——`IEventBus` Protocol + `EventType` 5 常量 + `EventLog.replay()`；② 引擎接入——`BacktestConfig.event_log_path`（默认 `None` 关闭）+ `BacktestEngineV2(event_bus=...)`，在 5 个生命周期点发射（`run_started` / `rebalance` / `day_end` / `error` / `run_finished`）；③ 默认关闭零磁盘 I/O / 零结果键 / golden 13 零重录；④ 可验证 seq 连续（含重开续号）、订阅与磁盘一致、`replay(after_seq)`、错误事件不中断。**明确不做**：Redis/WS/FastAPI（P-054）、`live/`（P-053）、`pending_order_events.csv` 迁移、`run_diagnostics`/layer dump 迁移、逐订单成交事件、与 P-042 `MarketEvent` 合类。
- **判档**: **T1**（`core/engine_v2.py` 运行时改动 + `core/event_log.py` 契约新增；判档规则 2「契约变更」强制）。
- **代码事实（E3 @`1306bf8`）**: `engine_v2.py` 的 `EventLog` 符号 **0**（唯一 `event_log` 子串 = L1271 `pending_queue.get_event_log()`，`PendingOrderQueue` 独立 DataFrame 通道）；`EventLogPlugin.log_rebalance/log_trade/log_pending/log_day_end` **仅** `tests/test_engine_plugins.py` 调用；`IEventBus` / `def replay(` 全仓 **0** 命中；`from core.event_log import` 生产 **1**（`engine_plugins.py:32`）+ 测试 **3**；web/scripts/batch **0** 处 EventLog 读取方；`core/event_log.py` **400 行**（双写 JSONL + ring buffer、`RLock`、`buffer_size=500`），缺省路径 `data/events.jsonl` 且 `log_event()` 首次调用即建文件。
- **缺口 G1-G8**: G1 引擎未接入（P2）/ G2 插件 `log_*` 死 API（P2）/ G3 无 `IEventBus`（P2）/ G4 无 `replay()`（P3）/ G5 事件类型无单一常量表（P3）/ G6 缺省路径隐式建文件（P3）/ G7 双实例同路径 seq 冲突（P3）/ G8 `pending_order_events.csv` 与总线双通道（P3）。
- **方案裁决**: **M-A 契约 + 引擎原生接入**（M-B 引擎调插件 / M-C 全量迁移 / M-D 只加协议 / M-E 直接 Redis 均拒，理由见 RESEARCH §5）。
- **语义 S1-S10 / 不变式 I1-I9（要点）**: 5 事件常量逐字 `engine.*`；`IEventBus` 4 方法；`replay` 的 handler 异常**向外传播**（区别于 listener 吞错）；注入优先级 `event_bus` > `cfg.event_log_path` 且不建第二实例；`_emit` 永不抛错（`_event_bus_errors += 1`）；结果键 `additional_info["event_bus"]` **仅启用时出现**；`pending_order_events.csv` / `run_diagnostics` / `invariant_report` / layer dump / manifest 零改动。
- **批次切分**: B1 契约与重放 / B2 引擎接入 / B3 测试与文档；计数链 pytest **795 → 803**、`tests/*.py` **91 → 92**、mypy **104** / black **129·196** 不变。
- **U-P025-1 触发条件改写（显式裁决）**: 原「第二消费方」条件经 E3 实测**未满足**（web/scripts/batch 全仓 0 读取）→ 改为「**路线图批次触发**」（总纲 §5 已排期、P-042 为前置、用户指令即依据），P3 边界保留。
- **Step 2 Review**: pass（同基座 DeepSeek-V4.1-Flash；**1 P2 + 3 P3** 当轮处置）——F-S2-P043-1（P2）即 U-P025-1 触发改写；F-S2-P043-2（P3）双实例同路径 → S6 注入优先级 + U-P043-3；F-S2-P043-3（P3）缺省路径误读 → S5 明确 `None` 默认关闭、引擎不使用全局单例；F-S2-P043-4（P3）§3 读数 A/C 口径不严（大小写不敏感子串 vs 符号引用；import 清单漏 2 测试文件）→ 当轮订正，结论不变。
- **未决**: U-P043-1 协议放置（倾向 `core/event_log.py`，Step 3 裁决）/ U-P043-2 订单成交事件（P-053）/ U-P043-3 多实例同路径（文档声明不支持）/ U-P043-4 CLI 开关（P-054）/ U-P043-5 异构终审（GLM-5.3-Flash）。
- **文档**: [RESEARCH_p043_event_bus.md](RESEARCH_p043_event_bus.md)（§1 题干 / §2 代码事实 / §4 G1-G8 / §5 M-A~M-E / §6 B1-B3 / §7 S1-S10 / §8 I1-I9 / §9 未决 / §13 Step 2 Review）。
- **下一步**: 进入 Step 3 DESIGN（U-P043-1 裁决 + B1-B3 精确签名与回退点）。

### 3.49.2 P-043 Step 3 设计（2026-11-18）

- **决策 D1-D8**: D1 协议与实现同置 `core/event_log.py`（`EventType` + `IEventBus` + `replay`；拒绝 `interfaces.py` 反向依赖与新文件）；D2 `config.event_log_path` + `event_bus=` 构造注入，`setup()` 步骤 14 解析（注入优先、不建第二实例）；D3 5 类事件 **6 处发射点**（`error` 两处），`day_end` 在 `update_market_values` 后、`run_finished` 在 `_generate_results()` 前；D4 `_emit` 永不抛错（`except Exception` 计数 **22 → 23** 预登记 + `errors` 结果键显形）；D5 `replay` 为 `read` 薄封装、handler 异常向外传播；D6 默认关闭不构造 `EventLog`（其 `__init__` 会 `mkdir`）；D7 结果键 `additional_info["event_bus"]` 仅启用时出现；D8 缺口映射（G1/G3-G6 关闭；**G2 重分类 O-P043-1**；G7 文档声明；G8 边界声明）。
- **精确规格**: 5 事件 payload 键集逐字（`run_started{start,end,n_dates}` / `rebalance{date,n_targets}` / `day_end{date,total_value}` / `error{date,stage,error_type,message}` / `run_finished{elapsed_s,n_days}`）；`source="engine_v2"`；日期 `%Y-%m-%d`；`error.stage ∈ {day_loop, rebalance}` 与 `_diagnostics.record` 站点一一对应。
- **测试规格**: `tests/test_p043_event_bus.py` V1-V8（局部导入以保证逐用例红）；红态预测 **`7 failed, 1 passed`**（V3 重开续号为非回归护栏）；V7 伪总线故障隔离、V8 fake trigger 错误不中断。
- **计数链**: pytest **795 → 803** / golden **13·782 零重录** / black **129·196 → 130·197**（+1 测试文件）/ mypy **104** / AST `except Exception` **22 → 23** / `tests/*.py` **91 → 92** / uv exit 0。
- **设计期发现**: F-D3-P043-1（P3）RESEARCH B3「black 不变」订正为 130·197；F-D3-P043-2（P3）RESEARCH M-A「关闭 G1-G5」过宽 → G2 重分类；F-D3-P043-3（P3）新增 config 字段改变 manifest `input_fingerprint`（`_jsonable` 遍历全字段）→ I9 显式声明（无固定指纹断言，`test_manifest.py:118-126` 仅同输入对比）。
- **风险 R1-R8**: 位置参数顺序 / `EventLog` 构造即 mkdir / 双实例 seq / `_emit` 吞错 / manifest 指纹 / I/O 放大 / 协议漂移 / 事件影响交易语义；回退点三批独立。
- **文档**: [DESIGN_p043_event_bus.md](DESIGN_p043_event_bus.md)（§1 范围 / §2 D1-D8 / §3 签名 / §4 payload / §5 V1-V8 / §6 I1-I10 + 计数链 / §7 R1-R8 / §9 设计期发现 / §10 Step 4 Review）。
- **下一步**: 进入 Step 4 Design Review（**0 预填**；原假设同基座，实际执行为异构 GLM-5.3-Flash，见 §3.49.3）。

### 3.49.3 P-043 Step 4 Design Review（2026-11-18）

- **基座（RULE-5 异构成立）**: 复审 **GLM-5.3-Flash** ≠ 作者 DeepSeek-V4.1-Flash（P-042 五轮同源复审的惯例在本轮打破）；U-P043-5 维持——Step 6/8 若回到同基座，Step 10 终审仍须异构。
- **机械复核 11 项全过**: 发射点行号 @`1306bf8` / config 先例与 `_jsonable` Path 支持 / `EventLog.__init__` mkdir（L81）/ 重开续号（L303-329）/ `read` 磁盘升序 / **AST 计数非测试硬编码**（tests+scripts 无 `ExceptHandler` 断言，口径为 P-029 单行命令测量 → `_emit` 22→23 预登记充分，无需改既有测试）/ black 双口径 129·196 / 结果键与指纹无既有断言冲突 / mypy 结构化满足 + 门禁不含 tests / 红态局部导入形态（无收集期 error）/ 计数链 795+8=803 自洽。
- **发现**: **0 P1 / 0 P2 / 5 P3 全部当轮处置**——F-S4-P043-1（P3）rebalance 阶段 error 事件无测试载体 → V8 扩两段（V8b 注入恒抛 fake optimizer → error×5 `stage=="rebalance"`、`rebalance` 事件 0 条 I3 反向）；F-S4-P043-2（P3）raise 中断时 `run_finished` 不发射 + 末日 `day_end` 强平前净值 → §4 补两条边界；F-S4-P043-3（P3）空交易日「同一失败语义」措辞订正；F-S4-P043-4（P3）注入优先时 config 路径静默忽略 → D2 补 `logger.info`；F-S4-P043-5（P3）rebalance 发射锚点钉死 `_last_target_stocks` 赋值后。
- **结论**: **Step 4 Review pass**，准予进入 Step 5 IMPL。
- **文档**: [DESIGN_p043_event_bus.md](DESIGN_p043_event_bus.md) §10。

### 3.49.4 P-043 Step 5 实施规划（2026-11-18）

- **任务拆解**: B1 `core/event_log.py`（typing +2 / `EventType` 5 常量 / `IEventBus` 4 方法 `@runtime_checkable` / `EventLog.replay`）→ B2 `core/config.py`（+`event_log_path: Path|None=None`）+ `core/engine_v2.py`（import / `__init__` +1 参数 +3 属性 / `setup()` 步骤 14 / `_emit` / **6 处发射** / 结果键）→ B3 `tests/test_p043_event_bus.py`（V1-V8）。
- **精确锚点**: `run()` L351-356 整块替换（`trade_dates` 局部变量复用）；error 发射在 `_diagnostics.record` 后、`raise_if_needed` 前；`run_finished` 在 `elapsed` 后、`_generate_results()` 前；`day_end` 在 `update_market_values` 后；`rebalance` 在 `_last_target_stocks` 赋值后；结果键在 `metrics_method` 后、产物写盘前。
- **测试规格**: 夹具复用 `_synth_fixture`（5 日 × 2 股 / 零费用 / daily / `enable_pending_orders=False` / `write_manifest=False`）；核心符号函数内导入；V8 单函数含 V8a（day_loop）/ V8b（rebalance 阶段 error×5、rebalance 事件 0 条）两段（F-S8-P043-1 订正「拆两函数」表述）。
- **红态预测**: **`7 failed, 1 passed`**（V3 重开续号护栏 PASS；V4-V8 全部因 `event_log_path`/`event_bus` 参数缺失 TypeError 失败）；以 Step 9 实测为准回填（P-042 F-S9-P042-1 教训）。
- **低效排除**: 5 行（不新增写盘缓冲 / 关闭时仅小 dict 且 `_emit` 首行短路 / 不新增线程 / 测试不共享引擎 / `last_seq` 只读内存）。
- **门禁目标**: pytest **795 → 803** / golden **13·782** / black **129·196 → 130·197** / mypy **104** / AST **22 → 23** / `tests/*.py` **91 → 92** / uv exit 0。
- **文档**: [IMPL_p043_event_bus.md](IMPL_p043_event_bus.md)（§1 范围 / §2 任务拆解 / §3 逐处代码 / §4 V1-V8 完整代码 + 红态 / §5 低效排除 / §6 兼容 / §7 门禁 / §8 回退 / §9-§10 待执行）。
- **下一步**: 进入 Step 6 实施 Review（**0 预填**；原假设同基座 DeepSeek-V4.1-Flash，实际执行为异构 GLM-5.3-Flash，见 §3.49.5）。

### 3.49.5 P-043 Step 6 实施 Review（2026-11-18）

- **基座（RULE-5 异构成立，连续第二轮）**: 复审 **GLM-5.3-Flash** ≠ 作者 DeepSeek-V4.1-Flash；§3.49.4 预写「同基座」已证伪并当轮订正；U-P043-5 终审维持（Step 8 若回同基座，Step 10 异构终审仍必要）。
- **复核 10 项全过**: B1 符号与既有 API 逐参同型 / import 增补 / config+engine 9 处锚点读码核实 @`1306bf8` / DESIGN §10 五项处置全承接 / 红态逐用例失败模式分型（ImportError·AttributeError·TypeError）/ 测试确定性（V5 `info` 相等断言隐含 errors==0；V8a 第 2 次调用=交易日 index 1；夹具参数与 `_golden_cases._v2_config` 同源）/ mypy 窄化与 `MAX_MESSAGE` 类属性 / 计数链 / 既有测试零触碰。
- **发现**: **0 P1 / 0 P2 / 3 P3 全部当轮处置**——F-S6-P043-1（P3）error payload `message=str(e)` 无截断，与 P-025 `DayErrorCollector.MAX_MESSAGE=200` 纪律不一致（异常消息可达数 KB → 事件 JSONL 无界增长）→ IMPL ⑥⑧ 改 `str(e)[: self._diagnostics.MAX_MESSAGE]` + DESIGN §4 补注；F-S6-P043-2（P3）config `Path` 导入锚点 L5→L12 订正；F-S6-P043-3（P3）V5 增补 5 条确定性断言（rebalance 事件==5、start/end/n_dates、n_targets==2，I3 正向 + S7 值覆盖）。
- **结论**: **Step 6 Review pass**，准予进入 Step 7 CHECKLIST。
- **文档**: [IMPL_p043_event_bus.md](IMPL_p043_event_bus.md) §9。

### 3.49.6 P-043 Step 7 验收清单（2026-11-18）

- **清单规模**: **41 项**（A 代码 10 + B 测试 12 + C 不变式 11 + D 门禁/提交/文档 8）；每项含 **DoR / DoD / 证据出口**，实测列 **0/41**（全部 `[待 Step 9]`，零预填）。
- **用例映射**: V1 契约 / V2 replay / V3 续号护栏 / V4 默认关闭 / V5 发射与 seq / V6 订阅一致 / V7 故障隔离 / V8 错误不中断（单函数含 a/b 两段，F-S8-P043-1 订正「9 函数项」误计）；B10 红态 / B11 绿态 / B12 既有测试零订正为取证项。
- **新增承接口**: A10 `message` 截断 `MAX_MESSAGE`（F-S6-P043-1）；C9 manifest 指纹变化为预期（F-D3-P043-3）；C10 `grep '"engine\.' core/engine_v2.py` = 0（事件类型唯一来源）。
- **计数链**: 795+8=**803** / golden 13·782 零重录 / black 129·196→**130·197** / mypy **104** / AST 22→**23** / `tests/*.py` 91→**92** / uv 0。
- **文档**: [CHECKLIST_p043_event_bus.md](CHECKLIST_p043_event_bus.md)（§1 A 组 / §2 B 组 / §3 C 组 / §4 D 组 / §5 预填检查 + RULE-2/5 声明 / §6 Step 7→8 交接 5 项 / §7-§9 待执行）。
- **下一步**: 进入 Step 8 一致性 Review（**0 预填**）。

### 3.49.7 P-043 Step 8 一致性 Review（2026-11-18）

- **基座（RULE-5 异构成立，连续第三轮）**: 复审 **GLM-5.3-Flash** ≠ 作者 DeepSeek-V4.1-Flash；U-P043-5 终审维持。
- **机械五项 + 对齐矩阵（RESEARCH S/I ↔ DESIGN ↔ IMPL ↔ CHECKLIST 十行）全过**——清单 41 = 10+12+11+8 逐表核实；计数链五文档一致；ID 链（F-S2/F-D3/F-S4/F-S6 四族）闭环；DESIGN-D 与 D 组无混用；基座链披露一致。
- **发现**: **1 P2 + 2 P3 全部当轮处置**——F-S8-P043-1（**P2**）F-S4-P043-1 将 V8 扩为两段时声明「803 不变」，但 IMPL §4.2 落为 9 个测试函数（+9=804、红态 8F/1P），五文档计数链系统性矛盾 → **合并为单函数** `test_v8_error_events_emitted_without_interruption`（技术要点：独立 `events_a/events_b.jsonl` 防第二引擎重开续号污染 `read()`），803 / 7F+1P / 8 passed 恢复有效；F-S8-P043-2（P3）RESEARCH I2 补「空路径」细化注；F-S8-P043-3（P3）D7 文档数 4→6、D8 小节号改以实际登记为准。
- **结论**: **Step 8 Review pass**，准予进入 Step 9 TDD（红态预测维持 `7 failed, 1 passed`，实测为准）。
- **文档**: [CHECKLIST_p043_event_bus.md](CHECKLIST_p043_event_bus.md) §7。

### 3.49.8 P-043 Step 9 TDD 实施（2026-11-18）

- **红 → 绿**: 红 **`7 failed, 1 passed in 2.46s`**（与 IMPL §4.3 预测**逐项一致**：V1/V5/V8 ImportError、V2 AttributeError、V4/V6/V7 TypeError；V3 护栏 PASS）→ 绿 **`8 passed, 7 warnings in 8.51s`**。
- **落码**: `core/event_log.py`（typing +2 / `EventType` L50-57 / `IEventBus` L60-77 / `replay` L212-226）；`core/config.py` L344；`core/engine_v2.py` 9 处（import / `__init__` / `setup` 步骤 14 / `_emit` / `run()` 三处 / `day_end` / `rebalance`+`error` / 结果键）；`tests/test_p043_event_bus.py` 新建（8 函数）。
- **门禁（E1）**: pytest **`803 passed, 179 warnings in 53.65s`** / golden **`13 passed, 790 deselected`**（目录净）/ black **130·197**（首跑 128·195，格式化 2 文件后复测）/ mypy **`104 source files 0`** / AST 门禁 **22 不变**（core 外口径；`core/` 内 28→29 非门禁）/ `tests/*.py` **92** / `uv lock --check` exit **0** / 既有四文件 **37 passed**（零订正）。
- **实施期发现**: F-S9-P043-1（P3）**AST 门禁口径误判**——预登记 22→23，实测门禁命令仅覆盖 core 外十文件（agents 11 + filter 5 + scripts 2 + batch 2 + strategy 1 + cli 1 = 22，P-029 口径），`_emit` 位于 core 内不计入 → 门禁仍 **22**；DESIGN/IMPL/CHECKLIST 全部订正。F-S9-P043-2（P3）black 首跑 2 文件待格式化（`logger.info` 折叠 + 测试文件重排）→ 格式化后复跑 130·197，零语义变化（重跑 8 + 803 确认）。
- **文档**: [IMPL_p043_event_bus.md](IMPL_p043_event_bus.md) §10；[CHECKLIST_p043_event_bus.md](CHECKLIST_p043_event_bus.md) 实测 **41/41**（D7 待授权提交）；CHANGELOG 已回填。
- **下一步**: Step 10 ADD 审计（四阶段 + E1-E5）→ U-P043-5 异构终审（GLM-5.3-Flash）。**提交与 CI 待用户授权**（D7）。

### 3.49.9 P-043 Step 10 ADD 审计 + U-P043-5 异构终审（GLM-5.3-Flash，2026-11-18）

- **基座（RULE-5）**: 审计者 **GLM-5.3-Flash** ≠ Step 9 实施者 DeepSeek-V4.1-Flash → **本轮 ADD 即异构终审**（Step 4/6/8/10 四轮异构；**U-P043-5 在本轮闭合**，不再设独立终审轮）。E3 绑定：未提交工作区（HEAD `1306bf8` + diff；D7 待授权）。
- **Phase 0-4 全过**: 模糊词 0 / D1-D8 落地逐项命中 / 生产 diff 与 IMPL §3 语义逐字（black 格式差异已披露）/ 变更面白名单外**零越界**（恰 10 文件）/ 深挖探针 + 盲区全净。
- **E1 七门禁独立复跑全命中**: pytest **`803 passed, 179 warnings in 82.47s`** / golden **`13 passed, 790 deselected`** / mypy **`104 source files 0`** / black **130·197** / AST 门禁 **22** / `tests/*.py` **92** / uv exit **0**。
- **E2 八组独立探针（自编脚本，非测试套件）**: P1 契约 / P2 replay+传播 / P3 重开续号 / P4 默认关闭 / P5 发射 N=12 / P6 故障隔离 / **P7 message 截断恰 200**（套件未覆盖增量）/ **P8 注入优先且 config 路径文件未创建**（套件未覆盖增量）——`PROBE_OK p043_all_8_groups`。
- **E3/E4**: `except Exception` 恰 3（HEAD 2 + `_emit` 1）；裸 `"engine\.` 字符串 **0**；`get_event_log` 唯一命中 = `pending_queue` 独立通道；`suppress`/`type: ignore` 均 0；变更面外零文件。
- **发现**: **0 P1 / 0 P2 / 1 P3 观察**——F-S10-P043-1（P3 观察）error 事件 payload 已截断 200，但**既有** `logger.error` 两条（L405/L1024）打印完整异常消息（P-025 时代既有行为，本批不动）→ 登记 **O-P043-2**（与 P-054 日志治理一并裁决）。
- **结论**: **Step 10 ADD pass；U-P043-5 异构终审闭合**；G1/G3-G6 关闭、G2→O-P043-1、G7/G8 边界声明；批次仅剩 **D7 提交与 CI 待用户授权**。
- **文档**: [CHECKLIST_p043_event_bus.md](CHECKLIST_p043_event_bus.md) §8（含 §8.3 E1-E5 取证矩阵）。

### 3.49.10 P-043 D7 提交与 CI —— 批次关闭（2026-11-18）

- **提交**: 用户授权后 **`cd65fd1`**（10 文件：3 生产 + 1 新测试 + 6 文档；V8 为 F-S8-P043-1 合并后的单函数形态）；push `1306bf8..cd65fd1`；工作区净。
- **CI**: **`44248955777`** run=completed/success——lock-check / test (3.10) / test (3.11) / test (3.12) 四 job 全 success。
- **D7 实测**: ✅（CHECKLIST **41/41**，状态行改为批次关闭）。
- **未决/观察项移交**: U-P043-2（订单成交事件，P-053）/ U-P043-3（多实例同路径，文档声明不支持）/ U-P043-4（CLI 开关，P-054）/ **O-P043-1**（`EventLogPlugin.log_*` 死 API 去留，P-053/P-054）/ **O-P043-2**（既有 `logger.error` 异常消息不截断，P-054 日志治理）/ U-P025-1 **done**（由本批承接关闭）。
- **下一步**: 按总纲 §5 顺序，候选 P-044（参数台账下一批以总纲排期为准）。

### 3.50.1 P-044 Step 1-2 调研（2026-11-18）

- **题干（范围收窄）**: ① 策略契约——`core/strategy.py` 的 `StrategyMeta` / `StrategyState` / `MarketView` / `TargetWeights` / `Strategy`（`@runtime_checkable` Protocol，`generate_signals` 纯函数）；② 回测适配器——`BacktestAdapter` 产逐日目标权重矩阵，复用既有执行链；③ 既有策略**等价迁移**（默认因子信号路径 + 三方向 `StrategyConfig` long/short/both，逐值锁定零行为）；④ registry 增 `strategy` 类别（§6 可追溯门禁）；⑤ 状态 JSON 往返 + 重放一致。**明确不做**：`strategies/`（P-051）、`live/`（P-053）、`StrategyEngine` 内部重构（U-P044-3）、择时/止损（P-045）、风险 overlay（P-048）、负权重/空头（P-050）。
- **判档**: **T1**（新建 `core/strategy.py` 契约 + `core/registry.py` 扩展 + `tests/`）。
- **代码事实（E3 @`96384f6`）**: `core/strategy.py` / `strategies/` **均不存在**；全仓代码 `BacktestAdapter` / `MarketView` / `StrategyState` / `StrategyMeta` / `TargetWeights` **0 命中**（仅 master plan 文档）；`core/registry.py` 仅 **5** 类别（optimizer/trigger/filter/guard/agent）；引擎信号消费点为 `optimizer.optimize(daily_signal)` → `build_target_positions`，无策略抽象；`_composite_signal` 为私有且无公共 setter；三方向定义在 `agents/multi_strategy_engine.py:626-663`（long/short/both）。
- **缺口 G1-G7**: G1 无策略契约（P2）/ G2 无状态模型与序列化（P2）/ G3 无回测适配器（P2）/ G4 registry 无 strategy 类别（P3）/ G5 无 code hash/版本追溯（P3）/ G6 三方向与 core 路径双实现无等价证明（P3）/ G7 无公共信号注入入口（P3）。
- **方案裁决**: **M-A 契约 + 纯内存适配器 + 等价迁移**（M-B 引擎重构 / M-C 只加协议 / M-D 先建模板库 / M-E vnpy 依赖 均拒）。
- **语义 S1-S10 / 不变式 I1-I9（要点）**: `StrategyMeta` 四要素；`StrategyState` frozen + JSON 安全；`MarketView` 只读；`TargetWeights=pd.Series`（非负边界）；`code_hash` = 类源码 sha256 前 12 hex；三方向映射逐字对齐 P-031 D2；默认路径零改动。
- **批次切分**: B1 契约与注册 / B2 回测适配器 / B3 等价迁移 / B4 测试文档；计数链 pytest **803 → 811**、`tests/*.py` **92 → 93**、mypy **104 → 105**、black **130·197 → 131·198**、AST **22 不变**。
- **Step 2 Review**: pass（同基座 DeepSeek-V4.1-Flash；**1 P2 + 2 P3** 当轮处置）——F-S2-P044-1（P2）「迁移」按字面重构 `StrategyEngine` 会触碰 P-031/P-033 锁定语义 → 裁决为**等价 wrapper + 逐值锁定**，`agents/` 零 diff；F-S2-P044-2（P3）私有 `_composite_signal` 注入 → U-P044-2 倾向公共 `set_signal`；F-S2-P044-3（P3）`TargetWeights` 别名不承载非负约束 → S4 声明 + 测试断言。
- **未决**: U-P044-1 协议放置 / U-P044-2 适配器产物与注入入口 / U-P044-3 `StrategyEngine` 内部重构（P-051）/ U-P044-4 `code_hash` 范围 / U-P044-5 异构终审（GLM-5.3-Flash）。
- **文档**: [RESEARCH_p044_strategy_interface.md](RESEARCH_p044_strategy_interface.md)（§1 题干 / §2 代码事实 / §4 G1-G7 / §5 M-A~M-E / §6 B1-B4 / §7 S1-S10 / §8 I1-I9 / §9 未决 / §13 Step 2 Review）。
- **下一步**: 进入 Step 3 DESIGN（U-P044-1/2/4 裁决 + B1-B4 精确签名）。

### 3.50.2 P-044 补充调研：三个决策点的社区锚点（2026-11-18）

- **触发**: 用户要求对 U-P044-1（协议放置）/ U-P044-2（适配器形态与 `set_signal`）/ U-P044-4（`code_hash` 范围）补充调研，搜索社区案例与文档找决策锚点。
- **方法**: WebSearch 限定 qlib / vnpy / backtrader / freqtrade / vectorbt / Python 官方文档 / PEP 544 / joblib / MLflow / hexagonal architecture；证据等级 **E1-EXT**（URL 可复核，只证明社区主流做法，不作本地正确性证据）。
- **U-P044-1 锚点**: qlib `BaseStrategy` / vnpy `CtaTemplate` / backtrader `Strategy` 均为**专用策略模块**；hexagonal「端口定义在领域层」→ 推荐 **`core/strategy.py`**（拒 `interfaces.py` 反向依赖）。
- **U-P044-2 锚点**: qlib `WeightStrategyBase`「策略只产权重→框架转订单」+ vectorbt `from_weights/targetpercent` + freqtrade 批量 DataFrame；vnpy/backtrader 逐 bar 回调属实盘形态 → 回测侧**批量 `signals_frame` DataFrame**，契约仍逐日纯函数；`set_signal(df)` 属既有 `setup()→run()` 生命周期的显式入口（setter 注入风险以「前置对齐校验」化解；拒私有属性写入与 `run(strategy=...)`）。
- **U-P044-4 锚点**: CPython `inspect.getsource` 源不可得抛 `OSError`（内置对象 `TypeError`）→ 必须显式 fallback；getsources/fastflowtransform 均为「getsource → dedent → 回退链」；MLflow/DVC 用 git commit 短哈希 → 本项目取**类源码 + dedent + 换行归一 + sha256 前 12 hex**，回退链前缀 `q:` 不静默；拒模块级/bytecode/git-only。
- **文档**: [RESEARCH_p044_strategy_interface.md](RESEARCH_p044_strategy_interface.md) §14（§14.1-14.5，含决策对照汇总）。
- **下一步**: 进入 Step 3 DESIGN（以 §14.4 推荐为初值逐条裁决）。

### 3.50.3 P-044 Step 3 设计（2026-11-18）

- **决策 D1-D8**: D1 契约放 `core/strategy.py`（qlib/vnpy/backtrader 同域 + hexagonal 端口归领域）；D2 三 frozen dataclass + `TargetWeights=pd.Series` + `Strategy` Protocol（`meta` 用 property，规避 `runtime_checkable` 对非方法成员 `issubclass` 的 `TypeError`）；D3 `code_hash` 类源码 + dedent + 换行归一 + sha256 前 12 hex + `q:` 前缀回退；D4 `BacktestAdapter`（`signals_frame` 批量物化 + `views_from_data` + `state_history`）；D5 **引擎信号模式**（`_signal_mode="scores"` 默认 + `set_signal(df, mode=...)` + `_execute_rebalance` 单分支）；D6 等价迁移映射（`FactorSignalStrategy` / `DirectionalStrategy` long/short/both，复用同一 `IOptimizer` 实例）；D7 registry +strategy 类别；D8 零行为边界（`agents/` 零 diff、Config 零新字段、golden 零重录）。
- **核心发现 F-D3-P044-1（P2，设计期）**: 权重不能直接塞 `_composite_signal`——下游优化器会把权重当分数二次优化 → D5 引入显式模式（默认 `scores` 零行为），`weights` 模式跳过优化器并以 V5 逐值等价锁定。
- **边界规格**: `set_signal` 四类 fail-fast（index 不一致 / 未知标的 / 负权重 / 行和 >1）；缺列填 0 文档化；`weights` 模式 `should_trigger` 语义边界登记 O-P044-2（fixed/daily 不读 signal）。
- **测试规格**: V1 契约 / V2 code_hash（含 CRLF/LF 同值与动态类回退）/ V3 状态往返 / V4 零行为护栏 / V5 weights 集成等价 / V6 三方向等价 / V7 set_signal 边界 / V8 registry；红态预测 **`7 failed, 1 passed`**（V4 护栏）。
- **计数链**: pytest **803 → 811** / golden **13·790 零重录** / black **130·197 → 131·198**（源码+测试各 +1）/ mypy **104 → 105** / AST **22 不变** / `tests/*.py` **92 → 93** / uv **0**。
- **风险 R1-R8**: 模式误用 / 静默丢列 / 行和 >1 / hash 漂移 / getsource 失败 / 触发器语义 / 状态膨胀 / 双实现漂移；回退点四批独立。
- **文档**: [DESIGN_p044_strategy_interface.md](DESIGN_p044_strategy_interface.md)（§1 范围 / §2 D1-D8 / §3 签名 / §4 数据流 / §5 V1-V8 / §6 I1-I10 + 计数链 / §7 R1-R8 / §8 后续接口 / §9 设计期发现 / §10 待 Step 4）。
- **下一步**: 进入 Step 4 Design Review（**0 预填**）。

### 3.50.4 P-044 Step 4 设计评审（2026-11-18）

- **评审基座**: GLM-5.3-Flash（≠ 正文作者 DeepSeek-V4.1-Flash）→ **异构复审成立**（头部约定同源评审才触发 U-P044-5，本轮不触发；Step 10 终审另轮）。
- **取证**: 运行时探针（Python 3.12，5 组 A-E）+ 读码 core/rebalance.py + 机械复核（计数链 / V↔I 映射 / 回退点）。
- **探针结论**: property 与注解成员的协议 `isinstance` 均 True、`issubclass` 均 TypeError（A1-C2）→ **证伪 D2「property 规避 TypeError」论据**（设计不变，V1 仅 isinstance）；`exec` 动态类对类取源抛 `TypeError`（`__module__='builtins'`）、方法抛 OSError（D1/D2）→ D3 回退链双异常确认；CRLF/LF 归一同 hash `e8d8903c0aed`（E1）。
- **读码结论**: FixedIntervalTrigger 不读 signal（L47-111）；ConditionalTrigger 直接读（L138-177）；HybridTrigger 经 L265 `**kwargs` 透传间接读 → **O-P044-2 范围扩大**（weights 模式禁配 conditional/hybrid）。
- **发现 5 项（全 P3，当轮处置）**: F-S4-P044-1 D2 论据订正 / F-S4-P044-2 weights 不强制 tradable 语义差异（V5 显式同源传 tradable）/ F-S4-P044-3 `views_from_data` 历史不足→None 规格 + 内存口径 / F-S4-P044-4 weights 仍需占位 factor_files 边界 / F-S4-P044-5 clip 冗余注明防御性；另 2 项补记（D3 文字规格补 TypeError、O-P044-2 扩大）。
- **一致性复核**: 计数链自洽（pytest 811 / black +1+1 / mypy +1 / AST 22 / tests 93）、V↔I 映射全覆盖、B1-B4 回退点独立、agents/ 零 diff 与 M-A 一致。
- **结论**: **准予进入 Step 5 IMPL**（无 P1/P2 阻塞）。
- **文档**: [DESIGN_p044_strategy_interface.md](DESIGN_p044_strategy_interface.md) §10（探针/读码证据 + 发现处置 + 结论）与正文 D2/D3/D4/D5/§4/§5/§7/§9 同步修订。
- **下一步**: 进入 Step 5 IMPL。

### 3.50.5 P-044 Step 5 实施规划（2026-11-18）

- **文档**: [IMPL_p044_strategy_interface.md](IMPL_p044_strategy_interface.md)（§1 范围 / §2 B1-B4 / §3 精确代码 / §4 V1-V8 / §5 低效排除 / §6 兼容性 / §7 门禁 / §8 回退 / §9-§10 待回填）。
- **批次**: B1 `core/strategy.py`（新建：`canonical_json` / `code_hash` / 3 frozen dataclass / `TargetWeights` / `Strategy` Protocol / `FactorSignalStrategy` / `DirectionalStrategy` / `BacktestAdapter`）→ B2 `core/registry.py`（+strategy 类别 3 符号）→ B3 `core/engine_v2.py`（typing +`Literal` / `_signal_mode` 属性 / `set_signal` / `_execute_rebalance` 单分支，原 try 体逐字缩进进 else）→ B4 测试 8 用例。
- **锚点（@`96384f6`）**: `__init__` L104-190（`_returns_matrix` L182 后插模式属性）；`_precompute_factors` L330-356 与 `run()` L358 之间插 `set_signal`；`_execute_rebalance` L993-1023 整块替换（组合优化段）；`registry.py` L180/L220/L327 三处追加。
- **边界声明（§3.4 六条）**: weights 全 0 行 = 清仓（与 scores 空→跳过不同，策略欲保持须回填 `state.positions`）/ tradable 不强制 / 缺列填 0（weights）或保 NaN（scores）/ `factor_files` 占位 / conditional·hybrid 禁配 / 负权重 fail-fast。
- **实施期发现 F-S5-P044-1（P3，文档订正）**: DESIGN §6 与 §10.4 原记 black **131·198**（+1）漏算测试文件——`core tests` 与全仓两口径均含 `tests/`（P-043 已证 129·196→130·197 为 +1 测试文件），本轮新增 2 文件 → **132·199**；DESIGN 两处已同步订正并标注 S5 来源。
- **实施期技术校验（本机 pandas 探针）**: ① `signals_frame` 须**先求列并集再构造** DataFrame，否则 `.loc` 首次赋值新建列留 NaN 而非 0（违反契约）；② `performance_metrics` 含 `cumulative_return_series` 数组 → V4/V5 整字典相等会抛 `ValueError`，改为标量键 `pytest.approx` 断言。两条已写入 IMPL §3.1/§4.3。
- **红态预测**: `7 failed, 1 passed`（V1/V2/V3/V5/V6 导入失败、V7 `set_signal` 缺失、V8 注册器缺失；V4 护栏 PASS）。
- **门禁目标**: pytest **803→811** / golden **13·790 零重录** / black **132·199** / mypy **104→105** / AST **22 不变** / `tests/*.py` **92→93** / uv **0**。
- **下一步**: 进入 Step 6 IMPL Review（**异构 GLM-5.3-Flash，0 预填**）。

### 3.50.6 P-044 Step 6 实施评审（2026-11-18）

- **评审基座**: GLM-5.3-Flash（≠ IMPL 作者 DeepSeek-V4.1-Flash）→ **异构复审成立**（Step 4/6 连续两轮异构）。
- **取证**: 读码锚点核对（engine_v2 / registry / target_positions / data / filter @`96384f6`）+ 本机探针（pandas-stubs find_spec）+ 机械复核（计数链 / 红态 / 回退点）。
- **关键语义证实**: `build_target_positions` L82-84→L100-111 实测**零权重项 ≡ 缺席项**（同一 `weight <= 0.0` 分支清仓）→ V5 等价性与「全 0 = 清仓」边界升级为 E3 证据；`dm.returns`/`universe.tradable` 列序经 dm 矩阵重索引对齐 `stock_codes` → 适配器窗口/掩码 ≡ 引擎构造。
- **mypy 风险排除**: `ignore_missing_imports=true` + pandas-stubs 未安装 → pandas 调用 Any 化，`frame.loc[list]=` 无风险。
- **发现 2 项（全 P3，当轮处置）**: F-S6-P044-1 V6 增补非法 direction `ValueError` 覆盖（已落 §4.2）；F-S6-P044-2 `code_hash` `q:` 种子类目标退化声明（§3.1 补行，不改码——实例侧读 meta 循环依赖）。
- **结论**: **pass（0 P1 / 0 P2 / 2 P3）→ 准予进入 Step 7 CHECKLIST**。
- **文档**: [IMPL_p044_strategy_interface.md](IMPL_p044_strategy_interface.md) §9（10 项复核读数 + 发现处置 + 结论）与 §3.1/§4.2 同步修订。
- **下一步**: 进入 Step 7 CHECKLIST。

### 3.50.7 P-044 Step 7 验收清单（2026-11-18）

- **文档**: [CHECKLIST_p044_strategy_interface.md](CHECKLIST_p044_strategy_interface.md)（A 14 + B 12 + C 11 + D 8 = **45 项**；§5 预填检查 / §6 交接 / §7-§8 待回填）。
- **A 组（14）**: `core/strategy.py` 十项（`code_hash` 双异常回退 / 三 frozen dataclass / `TargetWeights`+`Strategy` Protocol / `FactorSignalStrategy` / `DirectionalStrategy` / `BacktestAdapter` 三项 / 零 I/O）+ registry 三符号 + 引擎四处（`Literal`/`_signal_mode`/`set_signal` 五类 fail-fast/`_execute_rebalance` 单分支）。
- **B 组（12）**: V1-V8 八用例 + 红态 7F/1P 留证 + 绿态 8 passed + 既有四文件零订正 + 夹具一致性。
- **C 组（11）**: I1-I10 全覆盖 + C11 既有语义零变更（`SignalTranslator`/portfolio/target_positions/rebalance 零 diff；原 try 体仅缩进）。
- **D 组（8）**: pytest **811** / golden 13 零重录 / black **132·199** / mypy **105** / AST **22** / uv 0 / 提交+CI / 文档 45-45。
- **零预填**: 45 × `[待 Step 9]`；DoR 交叉引用已自检（无悬空 ID）。
- **下一步**: 进入 Step 8 一致性 Review（**异构 GLM-5.3-Flash**）。

### 3.50.8 P-044 Step 8 一致性评审（2026-11-18）

- **评审基座**: GLM-5.3-Flash（≠ 四文档作者 DeepSeek-V4.1-Flash）→ **异构成立**（Step 4/6/8 连续三轮）；U-P044-5 维持登记至 Step 10。
- **机械五项**: 清单 45=14+12+11+8 零预填 / 计数链五文档一致（订正后 811·132·199·105·22·93）/ 8 函数=V1-V8、红态 7F/1P 三文档一致（无 P-043 F-S8-P043-1 同类断裂）/ 发现 ID 引用闭环 / 基座链一致。
- **对齐矩阵**: RESEARCH S1-S10 / I1-I9 / G1-G7 ↔ DESIGN D1-D8 ↔ IMPL §2-§3 ↔ CHECKLIST 45 项全闭合；G1-G7 全部有 D 映射（Step 10 复核）。
- **发现 4 项（全 P3，当轮处置）**: F-S8-P044-1 RESEARCH 计数链 stale black 131·198→132·199（§8/§13.1 两处订正）；F-S8-P044-2 批次字母三文档漂移（DESIGN §1/§8 对齐 IMPL §2，RESEARCH §6 补取代注）；F-S8-P044-3 DESIGN 头部 U-P044-5 措辞订正（维持登记至 Step 10 承接闭合）；F-S8-P044-4 DESIGN D4 positions 存非零项补注（零≡缺席已证）。
- **结论**: **pass（0 P1 / 0 P2 / 4 P3）→ 准予进入 Step 9 TDD**（红态 7F/1P 以实测为准）。
- **文档**: [CHECKLIST_p044_strategy_interface.md](CHECKLIST_p044_strategy_interface.md) §7；RESEARCH §6/§8/§13.1、DESIGN 头部/§1/§8/D4 同步修订。
- **下一步**: 进入 Step 9 TDD。

### 3.50.9 P-044 Step 9 TDD 实施（2026-11-18）

- **红态**: 测试先落 → **`7 failed, 1 passed in 8.61s`**，与 IMPL §4.3 预测逐项一致（V1/V2/V3/V5/V6 `ModuleNotFoundError: core.strategy`；V7 `AttributeError: set_signal`；V8 `ImportError: get_strategy_registry`；**V4 护栏 PASS**）。
- **落码**: B1 `core/strategy.py`（L34 `TypeAlias` / L42-77 hash / L80-125 三 dataclass / L128-135 Protocol / L138-166 因子策略 / L169-219 方向策略 / L222-322 适配器）；B2 registry 四符号；B3 `engine_v2` 四处（`Literal` L13 / `_signal_mode` L184-185 / `set_signal` L361-387 / 分支 L1024-1057）。
- **绿态**: 新文件 **`8 passed, 5 warnings in 5.49s`**；含新文件与既有四文件 **45 passed**（零订正）。
- **门禁（E1）**: pytest **811** / golden **13 passed, 798 deselected**（零重录）/ black **132·199** / mypy **105 files 0** / AST **22**（分项 11+5+2+2+1+1）/ `tests/*.py` **93** / uv **0**。
- **实施期发现（3 P3）**: F-S9-P044-1 `TargetWeights = pd.Series` 作注解触发 mypy 12 errors（`valid-type`）→ 改 `TargetWeights: TypeAlias = pd.Series`，运行时 `is pd.Series` 不变（IMPL §3.1 / DESIGN D2 同步订正；IMPL §9.1-8 的「Any 化」结论补全）；F-S9-P044-2 black 首跑 1 文件待格式化 → 格式化后 132·199 unchanged + 复跑 811 确认零语义；F-S9-P044-3 `engine_v2` diff +96/−31 含约 27 行缩进位移（`git diff -w` 等价，Step 10 复核）。
- **文档**: [IMPL_p044_strategy_interface.md](IMPL_p044_strategy_interface.md) §10（落码/红绿/门禁/发现/结论）；[CHECKLIST_p044_strategy_interface.md](CHECKLIST_p044_strategy_interface.md) 实测 **43/45**（D7/D8 待 Step 10）。
- **遗留**: D7 提交 + CI 需用户授权；Step 10 ADD 审计与异构终审（GLM-5.3-Flash）待执行。
- **下一步**: 进入 Step 10 ADD 审计与异构终审。

### 3.50.10 P-044 Step 10 ADD 审计与异构终审（2026-11-18）

- **审计基座**: GLM-5.3-Flash（≠ Step 9 实施者 DeepSeek-V4.1-Flash）→ **本轮 ADD 即异构终审**（Step 4/6/8/10 四轮异构；**U-P044-5 在本轮闭合**）。
- **四阶段**: Phase 0 模糊词自审净 / Phase 1 D1-D8 落地逐项命中（E2 探针）/ Phase 2 生产 diff 对拍（`git diff -w`：engine_v2 真实语义 **+38/−2**，~58 行缩进位移，F-S9-P044-3 证实）/ Phase 3 变更面恰 9 文件（3 M + 6 新），config/event_log/streaming/agents/golden/pyproject/uv.lock 零 diff / Phase 4 深挖全净。
- **E2 独立探针（非测试套件）**: 15 断言全过 `PROBE_OK p044_all_8_groups`——含**套件未覆盖增量** P5（`returns_window` 历史不足→None + 窗口=截至前一日，V5 因 cov_lookback=60>5 全 None 未触达）与 P2（类级 hash 区分两策略 + `canonical_json` 键序无关）。
- **七门禁独立复跑（E1）**: pytest **811**（63.47s）/ golden **13·798** / black **132·199** / mypy **105 files 0** / AST **22** / tests **93** / uv **0**——全命中目标。
- **盲区（E4）**: `_signal_mode`/`set_signal` 引用面仅 engine+测试（无泄漏）；P-042/P-043 产物零触碰；registry 新符号无 core 外消费方（预期）。
- **结论**: **ADD pass（0 P1 / 0 P2 / 0 P3 新缺陷；零发现经多角度降级重扫后记合规，扫描范围见 CHECKLIST §8.2）**；G1-G7 全关闭；U-P044-3 维持（P-051）。
- **文档**: [CHECKLIST_p044_strategy_interface.md](CHECKLIST_p044_strategy_interface.md) §8（四阶段 + 重扫表 + 取证矩阵 E1-E5 + 结论）。
- **遗留**: **D7 已闭合**——提交 **`c4281d1`**（10 文件，+2905/−31）push `96384f6..c4281d1`；CI **`44260469437`** run=completed/success（lock-check 12s / test 3.10 2m18s / 3.11 2m19s / 3.12 1m30s 四 job 全绿）；D8 随关闭回填闭合至 **45/45**（CHECKLIST + CHANGELOG P-044 条目）。
- **下一步**: 批次关闭；下一批次待总纲调度（P-045 择时/止损为候选）。

### 3.51.1 P-045 Step 1 调研（2026-11-18）

- **题干（收窄后）**: ① `core/timing.py` 信号原语（long/short entry/exit 四掩码 + `crossed_above/below` + 冲突仲裁 + 信号→权重）；② `core/stops.py` 止损止盈状态机（`entry_price`/`peak_price`/`bar_count` + 固定/移动/止盈/时间止损 + bar 内触发顺序 + 分批退出）；③ 以 `Strategy` wrapper 组合（`TimingStrategy`/`StopsStrategy`，状态入 `StrategyState.extras`，复用 P-044 DESIGN §8 接口约定）；④ 止损 golden + vectorbt 隔离 venv 对拍。**明确不做**：做空（P-050）/ sizing 与金字塔（P-047）/ 订单层 size_type·call_seq·共享现金（P-047/P-053）/ 引擎主循环接线与风险 overlay 闭环（P-048）/ 盘中 bar / 重构 `MarkToMarketPolicy`。
- **代码事实（E3 @`0482881`）**: `core/timing.py` / `core/stops.py` **均不存在**；`StopLossConfig` 固定止损存在（`stop_loss_pct=-0.10`，基于 `unrealized_pnl/cost_basis`）但 **`trailing_stop_pct` 死配置**（全仓仅声明 + 默认值断言 = 2 处，零逻辑读取）；`MarkToMarketPolicy` 产出的 `RiskActionItem` 在引擎 L520-526 **仅 `logger.warning` 不落单**；`Position` 无 `peak_price`/`entry_date`；`SignalTranslator.from_signals` 存在但**引擎零接线**（仅测试）；V3 内核 L78-155 为信号→top_n 等权，非择时原语。
- **复用面**: `target_positions.build_target_positions` / `filter/limit_rules.build_limit_prices` / `ExecutionTiming.NEXT_OPEN` / P-044 `Strategy`+`BacktestAdapter`+`set_signal(weights)` / 对拍基础设施（`.venv-vbt` 存在，`vectorbt==1.2.0` / `pandas==3.1.1` / `numba==0.68.1`）/ golden `CASE_IDS` G1-G7。
- **E1-EXT 外部锚点（vectorbt 官方文档 4 条）**: 四类止损 `sl_stop` / `tsl_stop`（跟随入场后最优价）/ `tp_stop` / `tsl_th`（激活阈值）；`from_signals` 阈值 **正数**语义（与本仓 `StopLossConfig` 负号约定相反）；`StopMarket` **触发后用下一 bar 开盘价成交**；「Stops are checked against each later bar」（防前视）。→ 支撑 S5 符号裁决 / S8 成交价口径 / I5 无前视。
- **缺口 G1-G8**: G1 无信号原语（P2）/ G2 无冲突仲裁（P3）/ G3 移动止损死配置（P2）/ G4 无水位与入场价（P2）/ G5 无持仓龄（P3）/ G6 止损不落单（P2）/ G7 无 bar 内顺序与 A 股成交价口径（P2）/ G8 无 golden 与对拍（P3）。
- **方案裁决**: **M-A 纯函数原语 + Strategy 组合器**（M-B 改引擎主循环 / M-C 只做 timing / M-D 运行时依赖 vbt / M-E 改造 risk_manager 均拒）；引擎接线与动作闭环归 **P-048**。
- **批次切分**: B1 `core/timing.py` / B2 `core/stops.py` / B3 组合器 / B4 测试+golden+对拍+四文档；计数链 pytest **811 → 819**、`tests/*.py` **93 → 94**、mypy **105 → 107**、black **132·199 → 134·201**、AST **22 不变**；既有 golden **13 零重录**（新增止损 case 数量由 DESIGN 裁决，U-P045-3）。
- **未决**: U-P045-1 short 侧范围 / U-P045-2 止损接入点 / U-P045-3 golden 新增 case / U-P045-4 对拍范围与符号约定 / U-P045-5 异构终审（GLM-5.3-Flash）。
- **文档**: [RESEARCH_p045_timing_stops.md](RESEARCH_p045_timing_stops.md)（§1 题干 / §2 代码事实 / §3 E1 + E1-EXT / §4 G1-G8 / §5 M-A~M-E / §6 B1-B4 / §7 S1-S10 / §8 I1-I9 / §9 未决 / §10 命令 / §11 自查 / §12 判档 T1 / §13 待 Step 2）。
- **下一步**: 进入 Step 2 Review（同基座 → U-P045-5 登记；Step 4 起须异构）。

### 3.51.2 P-045 Step 2 评审（2026-11-18）

- **评审基座**: GLM-5.3-Flash（≠ RESEARCH 作者 DeepSeek-V4.1-Flash）→ **异构提前成立**（作者头部预设「Step 2 同源」被实际执行推翻）；U-P045-5 维持登记至 Step 10 终审闭合（P-044 先例）。
- **E1 独立重放**: timing/stops 不存在 ✓；trailing grep 实测 **3**（订正初稿 2，漏 docstring L85；「零逻辑读取」结论不变）；`CASE_IDS`=7 ✓；锚点抽检六处全命中。
- **E2 探针**: ① `StopLossConfig()` 实测 `-0.1 / -0.05 / True` → 负号约定实证（支撑 U-P045-4 符号裁决）；② **隔离 venv `vectorbt==1.2.0` 导入成功**，`from_signals` stop 参数实测 8 个（`sl_stop/sl_trail/tp_stop/stop_entry_price/stop_exit_price/upon_stop_exit/upon_stop_update/use_stops`）→ **G8 对拍可行性证实**，E1-EXT 升级为 E2 本地证据；`tsl_stop`/`tsl_th` 为 PRO 专有不在免费版（与 U-P045-4 倾向一致）。
- **发现 6 项（2 P2 + 4 P3，全部当轮回写）**: **F-S2-P045-1（P2）I3 对拍口径收窄**——vbt 免费版同 bar 触发+成交 vs 本仓 T 日判触发 T+1 开盘成交，成交/NAV 层不可逐值对拍 → 收窄为「触发判定序列逐值 + 差异按 P-015 恒等式闭式声明」；**F-S2-P045-2（P2）新增缺口 G9**——止损触发需 OHLC 而 P-044 `MarketView` 仅 close，载体缺口（倾向 `StopEngine.update` 显式 OHLC 参数，零契约变更）为 DESIGN 必答；F-S2-P045-3 S2 NaN 语义补注；F-S2-P045-4 S4 exit 后权重保持注；F-S2-P045-5 I8 计数链补 golden **+N_g** 注；F-S2-P045-6 三处订正（头部基座 / §3.1 计数 / §3.2+§7-S5 PRO/免费版区分）。
- **结论**: **pass（2 P2 + 4 P3）→ 准予进入 Step 3 DESIGN**（强制输入：U-P045-1/2/3/4 + F-S2-P045-1 对拍口径 + F-S2-P045-2 OHLC 载体）。
- **文档**: [RESEARCH_p045_timing_stops.md](RESEARCH_p045_timing_stops.md) §13（9 项复核读数 + 6 项发现处置 + 结论）与头部/§3.1/§3.2/§4/§7/§8/§9 同步修订。
- **下一步**: 进入 Step 3 DESIGN。

### 3.51.3 P-045 Step 3 设计（2026-11-18）

- **决策 D1-D9**: D1 模块职责（timing/stops 均为矩阵级纯变换，**不提供 Strategy wrapper**——G9 OHLC 载体冲突）；D2 `SignalSet`（short 侧类型位忽略）；D3 交叉检测（NaN 恒 False）；D4 冲突仲裁 exit 优先 + `holdings` 向量化状态机 + **不重归一**；D5 `StopConfig` 五字段**正数阈值**（与 vbt 对齐，既有负号 `StopLossConfig` 不复用）+ `StopBar/State/Decision/Trigger/Result`；D6 bar 内顺序（固定→移动→止盈→时间，SL 优先）+ `entry_price=建仓日收盘` 近似声明；D7 `apply_stops` 矩阵级叠加（OHLC 四键映射 + 不可交易延迟退出 `deferred`）；D8 golden **规格锁定**（独立 schema，P-013 harness 零 diff）；D9 零行为边界。
- **核心设计期发现 F-D3-P045-1（P2）**: 止损需 OHLC 而 P-044 `MarketView` 仅 close → `StopsStrategy` wrapper 不可实现（G9）→ 裁决**矩阵级叠加**，`StopResult.states` 承载可序列化状态；**已回写 P-044 DESIGN §8 的 P-045 行修正注**（P-044 契约零改动）。
- **计数链订正 F-D3-P045-2（P3）**: RESEARCH 只计 2 源文件 → black **135·202**（+2 源 +1 测试，原记 134·201）；pytest **811→821**（+10：V1-V8 + 2 golden）/ golden **13→15** / mypy **105→107** / AST **22** / tests **93→94** / uv **0**。
- **其余发现**: F-D3-P045-3 golden 独立 schema（P-013 零 diff，规格锁定强于行为录制）；F-D3-P045-4 `trailing_activate_pct` 为 PRO 专有不在对拍范围；F-D3-P045-5 `entry_price` 近似登记 O-P045-1；F-D3-P045-6 分批退出归 P-047。
- **边界七条**: 触发≠成交（无前视）/ entry_price 近似 / 不可交易延迟 / 无分批退出 / 空头仅类型位 / 不重归一 / 避免循环 import。
- **测试规格**: V1-V8 + G1/G2（10 用例）；红态预测 **10 failed**。
- **文档**: [DESIGN_p045_timing_stops.md](DESIGN_p045_timing_stops.md)（§1 范围 / §2 D1-D9（含 §2.0 上游未决裁决表）/ §3 签名 / §4 数据流与七边界 / §5 V1-V8+G1/G2 / §6 I1-I9+计数链 / §7 R1-R7 / §8 后续接口 / §9 六项发现 + §9.1 两项观察 / §10 待 Step 4）。
- **观察项**: O-P045-1（`entry_price` 收盘近似 → 精化归 P-048/P-053）/ O-P045-2（`states` 仅末日快照，逐日轨迹不外扩）。
- **跨批次回写**: P-044 DESIGN §8 的 P-045 行已加修正注（矩阵级叠加，P-044 契约零改动）。
- **下一步**: 进入 Step 4 Design Review（**异构 GLM-5.3-Flash，0 预填**）。

### 3.51.4 P-045 Step 4 设计评审（2026-11-18）

- **评审基座**: GLM-5.3-Flash（≠ DESIGN 作者 DeepSeek-V4.1-Flash）→ **异构复审成立**（Step 2/4 连续两轮异构）；U-P045-5 维持至 Step 10。
- **取证**: 运行时探针 5 组（Python 3.12）+ 机械复核（计数链 / §2.0 裁决覆盖 / 映射 / 跨批次回写）。
- **探针结论**: D4 holdings 状态机 mask 序+ffill 语义实证（同日冲突 exit 优先 `[F,F,F,F,F]`）；D3 NaN 语义实证（prev=NaN 阻断）；`low<=open` OHLC 不变量实证（open 分支冗余）；apply_timing 不重归一实证（`[1.0, 0.6]`）；**两项实现级缺陷**——`DataFrame.reindex` 位置参数形式 TypeError（§3.1 代码片段不可实现）、含 DataFrame 字段 frozen dataclass `==` 抛真值歧义 ValueError（`SignalSet`/`StopResult` 禁用 `==`）。
- **发现 8 项（全 P3，当轮处置）**: F-S4-P045-1 reindex keyword 订正 / F-S4-P045-2 `==` 禁用注（五类标量 dataclass 可用）/ F-S4-P045-3 open 分支冗余注明 / F-S4-P045-4 D6 三点显式化（优先级链 SL>trailing>TP>time、同 bar 激活即触发、建仓日免疫理由）/ F-S4-P045-5 targets NaN fail-fast / F-S4-P045-6 RESEARCH 计数链与 wrapper 提案订正注 / F-S4-P045-7 legacy 口径不在本批 / F-S4-P045-8 deferred 日持仓龄递增显式。
- **一致性复核**: 计数链自洽（pytest 821 / golden 15（13=9+4 构成实证）/ black 135·202 / mypy 107 / AST 22 / tests 94）；§2.0 裁决表覆盖全部上游输入；P-044 §8 修正注已回写。
- **结论**: **准予进入 Step 5 IMPL**（无 P1/P2 阻塞）。
- **文档**: [DESIGN_p045_timing_stops.md](DESIGN_p045_timing_stops.md) §10（探针证据 + 8 项发现处置 + 机械复核 + 结论）与正文 §3.1/D2/D5/D6/D7 同步修订；RESEARCH §6/§8 订正注。
- **下一步**: 进入 Step 5 IMPL。

### 3.51.5 P-045 Step 5 实施规划（2026-11-18）

- **文档**: [IMPL_p045_timing_stops.md](IMPL_p045_timing_stops.md)（§1 范围 / §2 B1-B3 / §3 完整代码 / §4 V1-V8+G1/G2 与 **golden 期望手工推导** / §5 低效排除 / §6 兼容性 / §7 门禁 / §8 回退 / §9-§10 待回填）。
- **B1 `core/timing.py`**: `crossed_above/below`（NaN 恒 False）+ `SignalSet`（构造期形状校验）+ `resolve_conflicts`（exit 优先）+ `holdings_from_signals`（mask 序 + ffill）+ `weights_from_holdings`（等权不重归一）+ `apply_timing`（**reindex keyword 形式**，F-S4-P045-1）。
- **B2 `core/stops.py`**: `StopConfig`（正数阈值 + `__post_init__` 校验）/ `StopBar` / `StopState`（JSON 往返）/ `StopDecision` / `StopTrigger` / `StopResult` / `StopEngine.update`（SL→trailing→TP→time 优先级）/ `ohlc_from_data`（raw 四键）/ `apply_stops`（三类 fail-fast + `deferred` 延迟退出 + 只减不增）。
- **B3 测试**: V1-V8 + `test_golden_p045_s1/s2`（10 函数）；**golden 期望由手工推导**（S1：A 固定止损 d3、C SL 优先 d2、B 移动止损 d4；S2：时间止损 + Y 跌停延迟 deferred=1），写入两份独立 schema JSON；P-013 harness 零 diff。
- **红态预测**: **`10 failed`**（`core.timing`/`core.stops` 不存在）。
- **门禁目标**: pytest **811→821** / golden **13→15** / black **135·202** / mypy **105→107** / AST **22** / tests **93→94** / uv **0**。
- **下一步**: 进入 Step 6 IMPL Review（**异构 GLM-5.3-Flash，0 预填**）。

### 3.51.6 P-045 Step 6 实施 Review（2026-11-18）

- **审查者**: GLM-5.3-Flash（异构基座 ≠ 作者 DeepSeek-V4.1-Flash，RULE-5 成立）；本步零代码执行，E3 静态对拍 + golden 期望手工独立重推 + 计数链机械复核。
- **复核读数**: S1/S2 golden 期望独立重推逐值一致（S1：A stop_loss 01-04、B trailing 01-05（01-03 peak 53≥52.5 激活）、C SL 优先于 TP 01-03；S2：X time_stop 01-03/01-05、Y 01-03 跌停 deferred=1 → 01-04 退出）；签名与 DESIGN §3 逐项对拍落实；计数链 821/15/135·202/107/22/94/uv 0 自洽；红态推演 **10 failed / 0 passed**；B1-B3 纯新增、既有面零触碰。
- **发现 3 项（1 P2 + 2 P3，当轮处置）**: F-S6-P045-1（**P2**）总纲验收「与 vectorbt 对拍」在 IMPL 无落点 → 增补 §2 任务行 + §4.6 对拍规格（`scripts/external_benchmark/verify_p045.py` 隔离 venv + 触发序列逐值 + waiver 豁免）+ §7 门禁行；F-S6-P045-2（P3）止损退出日禁同日重建 → DESIGN D7 补注（反证：同日重建 C 将以 peak=122 于 01-04 trailing_stop 再退出，与 G1 冲突）；F-S6-P045-3（P3）golden 装饰字段无校验 → 登记观察不阻断。
- **结论**: **pass**（无 P1）——准予进入 Step 7 CHECKLIST。
- **文档**: [IMPL_p045_timing_stops.md](IMPL_p045_timing_stops.md) §9 回填 + §2/§4.6/§7 同步增补；[DESIGN_p045_timing_stops.md](DESIGN_p045_timing_stops.md) D7 补注。
- **下一步**: 进入 Step 7 CHECKLIST。

### 3.51.7 P-045 Step 7 审查验收清单（2026-11-18）

- **文档**: [CHECKLIST_p045_timing_stops.md](CHECKLIST_p045_timing_stops.md)（§1 A 组代码 14 / §2 B 组测试与 golden 14 / §3 C 组不变式 10 / §4 D 组门禁提交文档 9 / §5 预填检查 / §6 Step 7→8 交接 / §7 待 Step 8 回填）。
- **总数**: **47 项**（14+14+10+9 机械计数）；零预填 = 45 × `[待 Step 9]` + 2 × `[待 Step 10]`（D8 提交 / D9 文档回填）。
- **A 组要点**: A1-A6 `core/timing.py` 七符号（交叉 NaN 语义 / SignalSet 构造期校验 / exit 优先 / mask+ffill / 等权不重归一 / reindex keyword）；A7-A12 `core/stops.py` 九符号（五字段正数校验 / 状态往返 / 七步 update 优先级链 / OHLC raw 四键 / 三类 fail-fast + deferred + 禁同日重建）；A13 纯函数零 I/O；A14 `verify_p045.py` 对拍脚本（F-S6-P045-1）。
- **B 组要点**: B1-B8 = V1-V8 逐用例断言值入册；B9/B10 = G1/G2 规格锁定（triggers 3 条 / 4 条 + deferred 1）；B11 红态预测 **10 failed / 0 passed**；B12 绿态 10 passed；B13 既有测试零订正；B14 golden 独立 schema + P-013 harness 零 diff。
- **C 组要点**: I1-I9 逐条落项（零行为 / 纯函数 / 对拍触发序列 / 确定性 / 无前视（`targets[T]` 行置 0 → T+1 成交）/ 可成交性 / 零依赖 / JSON 往返 / 状态清理）+ C10 既有语义零 diff。
- **D 组要点**: pytest **811→821** / golden **13→15**（`15 passed, 806 deselected`）/ black **132·199→135·203**（F-S9-P045-5 订正：+1 对拍脚本） / mypy **105→107** / AST **22 不变** / `tests/*.py` **93→94** / `verify_p045 exit 0` / uv **0**。
- **交接 7 条**: 红态口径 / 计数链 / 零预填 45+2 / ID 不混用（DESIGN-D* vs D 组；P045 G1/G2 vs P-013 G1-G7）/ golden 先审规格（R6）/ 对拍口径收窄 + waiver 显式 / 不做清单。
- **下一步**: 进入 Step 8 一致性 Review（**须异构基座**）。

### 3.51.8 P-045 Step 8 一致性 Review（2026-11-18）

- **审查者**: GLM-5.3-Flash（异构基座 ≠ 四文档作者 DeepSeek-V4.1-Flash，RULE-5 成立；Step 2/4/6/8 连续四轮异构）；E3 机械复核（行数点数 / 计数链交叉 / ID 闭环 grep / 对齐矩阵逐行 / golden 期望抽检），零代码执行。
- **机械五项**: 清单 47 = 14+14+10+9、零预填 45+2 保持；计数链五文档 821/15/135·202/107/22/94/uv 0 一致（DESIGN §6 本轮补对拍行）；10 函数 = V1-V8+G1/G2、811+10=821、deselected 806、红态 10F 三文档一致；ID 链四组 F-*（S2×6/D3×6/S4×8/S6×3）全闭环（1 处悬空引用订正）；基座链四轮异构记录一致（CHECKLIST §5 声明订正）。
- **对齐矩阵**: S1-S10/I1-I9/G1-G9 ↔ D1-D9 ↔ IMPL §2-§4 ↔ CHECKLIST A/B/C 逐行 ✅（S10 wrapper 被 D1 推翻补注；RESEARCH I8 计数链→DESIGN §6 表编号移位注登记）；G8→A14/D7/C3、G9→D7/A12、G6 显式延后 P-048。
- **发现 10 项（全 P3，当轮回写）**: F-S8-P045-1 RESEARCH M-A/S10 wrapper 未注被推翻 / -2 对拍对象三文档漂移（交叉 vs 止损；vbt 无交叉原语）→ DESIGN I3 + RESEARCH I3 订正 / -3 RESEARCH §10 对拍命令 stale / -4 engine_v3_vector 零 diff 缺位（DESIGN I1 + CHECKLIST C10 补）/ -5 DESIGN §3.1 bullet 旧 reindex 口径 / -6 D6/边界1/I5「次日权重」措辞歧义（golden 锁定 T 行归 0）/ -7 DESIGN §5 夹具 vs IMPL 纯内联 / -8 DESIGN §6 缺对拍行 / -9 CHECKLIST §5「Step 1-2 同源」基座链错误 / -10 CHECKLIST 裸 D 引用 + F-S9 悬空引用。
- **结论**: **pass**（0 P1/P2）——准予进入 Step 9 TDD。
- **文档**: [CHECKLIST_p045_timing_stops.md](CHECKLIST_p045_timing_stops.md) §7 回填 + §5/§6/A1/A4/B2/C10 订正；[DESIGN_p045_timing_stops.md](DESIGN_p045_timing_stops.md) I1/I3/I5/§3.1/§4-边界1/§5/§6/D6 订正；[RESEARCH_p045_timing_stops.md](RESEARCH_p045_timing_stops.md) §5/§7-S10/§8-I3/§10 补注。
- **下一步**: 进入 Step 9 TDD（落码 B1/B2 → 测试 → golden JSON → 对拍脚本；红态 10 failed → 绿态 10 passed + 八门禁 + verify_p045）。

### 3.51.9 P-045 Step 9 TDD 实施（2026-11-18）

- **TDD 顺序**: 先落 `tests/test_p045_timing_stops.py`（V1-V8 + G1/G2）+ 2 份 golden JSON → 红态 → 落 `core/timing.py` + `core/stops.py` → 绿态 → 八门禁 → 对拍脚本。
- **红态实测**: **`10 failed in 0.75s`**（0 passed，全 `ModuleNotFoundError`）——与 IMPL §4.5 预测逐字一致。
- **绿态实测**: **`10 passed in 0.58s`**（black 重排后复跑仍 10 passed）。
- **门禁终态**: pytest **811→821 passed**（57.55s）/ golden **13→15**（`15 passed, 806 deselected`，既有 13 零重录）/ black **132·199→135·203**（F-S9-P045-5 订正：+1 对拍脚本） / mypy **105→107 files 0** / AST `except Exception` **22 不变** / `tests/*.py` **93→94** / `uv lock --check` exit **0**（Resolved 148）/ 新增 `# type: ignore` **0** / **verify_p045 exit 0**（7 断言 + 4 waiver）。
- **既有回归**: `test_golden_baseline` + `test_p044_strategy_interface` + `test_engine_plugins` + `test_manifest` = **32 passed**（零订正）；受保护面（engine_v2 / engine_v3_vector / strategy / risk_manager / config / target_positions / execution_policy / agents / filter / `_golden_cases` / `test_golden_baseline` / `G1..G7.json` / pyproject / uv.lock）`git status` **全空**。
- **发现 5 项（1 P2 + 4 P3，全当轮处置）**: F-S9-P045-1（**P2**）P-013 `test_all_cases_present` 以 `glob("*.json")` 扫全目录 → 新增 P045 golden 触发断言冲突（实测 `1 failed, 820 passed`）→ **golden 隔离到 `tests/golden/p045/`**（P-013 harness 零 diff 保持）；F-S9-P045-2（P3）black 重排 2 文件（style-only）；F-S9-P045-3（P3）verify C3 首跑因遍历顺序 fail → 两侧按 `(date, code)` 规范化排序后比较；F-S9-P045-4（P3）vbt 免费版 trades/orders 无 reason 列 → waiver W1，A/C 退出价 90.0 间接断言 SL 优先；F-S9-P045-5（P3）black 全仓计数漏算对拍脚本（202→实测 **203**）→ 五文档订正。
- **对拍读数（E2）**: C1 本仓触发序列 == 规格锁定；C2 三标的各恰一笔平仓（A 01-04@90 / B 01-05@47.7 / C 01-03@90）；C3 触发序列逐值一致；C4/C5 SL 优先于 TP；W1-W4 豁免（reason / 成交价-NAV / trailing 幅度 / 激活阈值）。附录 [APPENDIX_p045_external_calibration.md](APPENDIX_p045_external_calibration.md)。
- **CHECKLIST**: 实测列 **45/47** 已回填（D8 提交 / D9 文档回填待 Step 10）。
- **文档**: [IMPL_p045_timing_stops.md](IMPL_p045_timing_stops.md) §10 回填 + §2 目录订正 + §4.1 GOLDEN_DIR + §4.5 实测；[CHECKLIST_p045_timing_stops.md](CHECKLIST_p045_timing_stops.md) 45 项实测列。
- **下一步**: 进入 Step 10 ADD 审计与异构终审（GLM-5.3-Flash，U-P045-5 闭合）→ 提交 + CI。

### 3.51.10 P-045 Step 10 ADD 审计与异构终审（2026-11-18）

- **终审基座**: GLM-5.3-Flash ≠ Step 9 实施（DeepSeek-V4.1-Flash）→ **异构成立**；U-P045-5 五轮异构链（Step 2/4/6/8/10）闭合。
- **取证**: E1 门禁八项独立复跑（逐字命令）+ E2 独立探针 **31+1 断言**（非测试套件，含对抗场景与套件未覆盖增量；探针开发期 5 处期望错误全部以实测反证修正探针自身、代码零改动）+ E3 静态读码 @未提交工作区（HEAD `0482881` + diff）+ E4 盲区扫描 14 项。
- **E1 复跑实测**: pytest **821 passed**（56.49s）/ golden **`15 passed, 806 deselected`** / black **135·203** / mypy **`Success: no issues found in 108 source files`** / AST `except Exception` **22**（verify_p045 零命中）/ `tests/*.py` **94** / `uv lock --check` exit **0** / **verify_p045 exit 0**（7 断言 + 4 waiver）。
- **ADD 四阶段**: Phase 0 规格净 / Phase 1 完整性（timing 7 符号 + stops 9 符号全落地）/ Phase 2 忠实度（timing ↔ IMPL §3.1 逐字一致；stops 仅 F-S8-P045-6 docstring 订正 + black style-only）/ Phase 3 必要性（变更面 3 M + 9 新全映射 B1-B3；core 外消费方 = 仅测试文件，零生产接线 = P-048 边界）/ Phase 4 语义意图（触发≠成交无前视；vbt 触发序列一致；I1-I9 全过）——全部 ✅。
- **发现 5 项（3 P3 订正 + 2 观察；0 P1/P2）**: F-S10-P045-1（P3）mypy 读数漂移——Step 9 记 107、复跑实测 **108**（根因：Step 9 门禁早于 verify_p045.py 落盘，mypy 命令含 `scripts/`；105+2 源+1 脚本=108；0 issues 不变）→ CHECKLIST 头部/D4/§5/§6 + IMPL §7/§9.1/§10 + DESIGN §6/§10.3 五处订正；F-S10-P045-2（P3）CHECKLIST A1-A12+C5 共 13 处行号证据为 black 重排前时点 → 按当前文件订正（提交后随 hash 稳定）；F-S10-P045-5（P3）D8 提交清单漏 APPENDIX 新文档与 DESIGN_p044 已跟踪订正 → 订正为 **14 文件**原子；F-S10-P045-3（观察）`trailing_activate_pct=None` 立即激活路径套件未覆盖 → 补探针 PASS（登记，P-048 触及时补 case）；F-S10-P045-4（观察）触发日目标权重恰为 0 时 trigger 仍记录（可达、无害、D7 规格符合）→ 登记不阻断。
- **E4 盲区 14 项**: 接线缺口 / G9 OHLC 载体 / short 侧 P-050 / wrapper 缺失 / 前视 / 禁同日重建 / deferred 推进 / trailing None 激活 / 同 bar 激活即触发 / bars NaN / `_BAR_KEYS` 顺序 / golden harness 兼容 / trigger-on-zero-target 边角 / 提交面完整性——全部 ✅ 闭式（详见 [CHECKLIST_p045 §8.5](CHECKLIST_p045_timing_stops.md)）。
- **CHECKLIST**: 新增 §8（E1 复跑表 / E2 探针增量 / 四阶段判定 / 发现处置 / E4 盲区 / 结论）；实测列 45/47（D8/D9 待提交授权）→ 回填后 **47/47**。
- **提交与 CI（2026-11-18 用户授权）**: commit `1782f8d`（14 文件原子，+3219/−1）→ push `0482881..1782f8d` → CI run `44296636231` 四 job 全绿（lock-check 6s / test 3.10 1m46s / 3.11 1m51s / 3.12 1m50s）→ CHECKLIST D8/D9 回填，P-045 **done**。

---

### 3.52 P-047 仓位管理（sizing）

#### 3.52.1 P-047 Step 1 调研（2026-11-18）

- **判档**: **T1**（新建 `core/sizing.py` + `tests/` + golden；U-P031-2 若批内闭合将触及 `core/engine_v2.py`）。
- **证据时点**: HEAD `531795e`（P-045 关闭回填；工作区净）。
- **题干**: 统一 Sizing 层——分数凯利（1/4~1/2）、vol-target（`风险预算/(k·ATR)`）、风险预算（边际风险贡献）、金字塔加减仓（只浮盈加仓且递减、禁摊亏）、max/min size + granularity=100；复用 `tracker`/`guard_pipeline`/`pending`/`target_positions`。
- **E1 取证（只读，12 项）**: `core/sizing.py` ❌ 不存在；全仓 sizing 方法 grep 3 命中**零实现**（2 统计字段 + 1 标签）；ATR 原语 **0 命中**；`tracker.execute_trade` L200-204 直接扣现金**无检查**；`engine_v2._process_pending_orders` L841-935 **无 BUY 现金检查**；`_execute_next_day_orders` L1257-1261 有 `required_cash` **整单跳过**（非夹紧）；`engine_v2` 全文 grep `guard` **0 命中**（`MinCashGuard` 仅在 `engine_plugins` 可插拔）；权重→数量三条路径口径不一致（`build_target_positions` 0.985+floor 整手 / `SignalTranslator.from_weights` 无缓冲浮点 / `T1StockPolicy.create_orders` 仅 `int()`）；风险平价 ERC 已实现（`portfolio.py` L326-391）；现金守恒测试仅本地模拟无断言（`test_phase5_business.py:106-140`）；golden 15 实例；基线 pytest 821 / black 135·203 / mypy 108 / AST 22 / tests 94 / uv 0。
- **E1-EXT 锚点（X1-X7）**: Thorp 2006（半凯利 `g=0.75g*`、分数凯利=与现金线性混合、估计误差敏感）；Harvey et al. 2018 JPM 45(1):14-33 DOI `10.3905/jpm.2018.45.1.014`（vol-target 改善风险资产 Sharpe、非 alpha）；Moreira & Muir 2017 JF（波动管理，市场 Sharpe 约 +25%）；Roncalli 2013 / Maillard et al. 2010（`RC_i=w_i(Σw)_i/σ_p`）；上交所《交易规则（2026 修订）》3.1.4 T+1 + 100 股整数倍；Wilder 1978（TR/ATR；ATR 默认 14）；Turtle 原始规则（0.5N 加仓、最多 4 单位，T2/T3 中置信）。
- **缺口**: G1-G11（**P1 = G2 U-P031-2**；P2 = G3/G4/G5/G6/G7/G9/G10；P3 = G8/G11）。
- **方案裁决倾向**: **M-A 纯函数 Sizing 层**（输出可执行目标权重，统一经 `build_target_positions` 落地，引擎默认零 diff）；M-B 引擎夹紧仅作 U-P031-2 的可选子项；M-C/M-D/M-E 已拒（语义/职责/依赖）。
- **核心未决**: **U-P047-1**——U-P031-2 在本批闭合方式：**✅ 已裁决 A2（2026-11-18 用户）** = sizing 预算法 + 队列路径最小 BUY 现金检查（S11：执行前逐单、`price*qty*(1+commission_rate)`、整单跳过、保留队列、不改顺序、无开关）；须 golden 15 零差异证明。另有 U-P047-2 风险预算边界、U-P047-3 默认参数、U-P047-4 golden 新增 case、U-P047-5 异构终审。
- **追加调研（A2 锚点，X8-X15）**: QuantConnect `INSUFFICIENT_BUYING_POWER(-3)` 拒单 + `IsSufficient` 预检（T2）；Backtrader `Margin` 状态「每 bar 执行前因现金被占用而失败」→ 支撑逐单执行时点检查（T2）；JoinQuant 资金不足拒单/调量且**含手续费**（T2/T3）；rqalpha「用剩余现金建单」= clamp 备选，**已拒**（T2）；上交所 3.3.8/3.3.9 买入 100 整数倍、卖出零股一次性、单笔 ≤100 万股（T1）；Kelly 参数不确定性收缩 `t²/(1+t²)`（T3）；金字塔实务证据冲突（Concretum T3 vs 反例 T4）→ **默认关闭**。
- **产出**: [RESEARCH_p047_position_sizing.md](RESEARCH_p047_position_sizing.md)（零预填；§13 Step 2 预留）。
- **下一步**: Step 2 异构评审（GLM-5.3-Flash）；提交仍须用户明确授权。

#### 3.52.2 P-047 Step 2 异构复审（2026-11-18，GLM-5.3-Flash）

- **结论**: **有条件通过**。E3 机械复核 **24 项全 ✅**（契约缺失/现金根因链/A2 落点/口径分裂/ERC/MinCashGuard 拒绝语义/无 Guard 接线/golden 结构与算术/invariant 行号精确命中）；外部锚点承重项 **X5/X8/X12/X13 复审重放检索原文命中**（QuantConnect -3 拒单、rqalpha clamp、上交所 3.3.8/3.3.9/3.1.4），X1/X3/X4/X6 元数据级通过；零预填、编号体系、逻辑一致性合规；T1 判档维持。
- **发现 6 项（1 MEDIUM + 1 LOW + 4 INFO；均不推翻裁决）**:
  - **F1（MEDIUM，DESIGN 前置条件）**: S11② 费式与既有代码**不同源**——`_execute_next_day_orders` L1258 是字面常量 `qty*open*1.002`（非 `cfg.commission_rate` 字段），且队列路径 engine 只知 `open_price`、滑点在 executor 内部施加，「含滑点 exec_price」执行前不可得。Step 3 DESIGN 必须二选一：(i) 复刻 `1.002` 字面（**复审倾向**，跨路径一致）；(ii) 配置驱动打包系数（需 golden 零差异证明）。
  - F2（LOW）「无断言」措辞过强（`test_b3_insufficient_cash` 有 1 处 setup assert；`return False` 在 pytest 下不计失败）——G3 实质成立，DESIGN 顺带订正。
  - F3（INFO）golden「13 实例」为 `-k golden` 收集数口径（15=13+2），非文件数 9/参数化数 7；I8 建议备注口径。
  - F4（INFO）S9 `ceil_lot` 预算的量化不动点 → 「预估保守 + S11 闸门兜底」双层结构交 DESIGN 声明。
  - F5（INFO）S11③ `+1e-9` 容差 vs 既有严格 `<` → 建议同式。
  - F6（INFO）S5 `σ_p=0 → scale=1` 需 diagnostics 显式警示。
- **复审形态**: E1 重放未执行（只读会话，pytest/black/mypy/uv 归 Step 9）；E2 无对象可探（`core/sizing.py` 未建）→ 以 E3 静态复核替代，已在 RESEARCH §13 取证形态声明中写明。
- **产出**: RESEARCH §13（13.1 复核矩阵 / 13.2 引用核验 / 13.3 发现清单 / 13.4 合规检查 / 13.5 结论）。
- **下一步**: Step 3 DESIGN（前置：F1 费式裁决；并裁决 U-P047-2/3/4 + R1 是否稳定排序）；提交仍须用户明确授权。

#### 3.52.3 P-047 Step 3 前置补充调研（2026-11-18，DeepSeek-V4.1-Flash）

- **范围**: 仅补证据与决策锚点，不写 DESIGN、不改代码。
- **新代码证据 D1-D6**（全部静态读码 @`531795e`）:
  - **D1（决定 F1）**: 本仓滑点是**费用行**（[execution.py L404-405](core/execution.py#L404-L405) `slippage = amount*slippage_pct; cost += slippage`），`net_amount = amount + cost` → 「exec_price 含滑点」不成立，S11② 漏 0.1%。
  - **D2（决定 F1）**: 默认 `commission_rate=0.0003 / commission_min=5.0 / stamp_tax_rate=0.001（仅卖） / slippage_pct=0.001` → 买入实际含费率 = `max(amount·0.0003, 5)/amount + 0.001`；**`amount < 5,000` 元时 > 0.2%**（`5/amount+0.001>0.002`），即字面 `1.002` 对小单也低估。
  - **D3**: `execution_price_type` 默认 `OPEN` → 闸门用 `open_price` 与成交口径一致。
  - **D4（决定 R1）**: 队列按**插入顺序**遍历（`list.append`），无优先级排序 → 「先卖后买」属行为变更。
  - **D5（决定 U-P047-2）**: `RiskParityOptimizer.optimize` **无预算参数** → 只能解等预算，非等预算须新求解器（归 P-046）。
  - **D6（决定 U-P047-4）**: 根目录断言 `glob("*.json")==set(CASE_IDS)`；P-045 已用「子目录 + 独立模块」装载 → `tests/golden/p047/` 不污染根断言。
- **新外部锚点 X16-X18**: X16 财政部/税务总局 2023 年第 39 号（印花税 2023-08-28 起减半；本仓 0.001 为减半前口径，偏保守，本批不改）；X17 Harvey et al. 2018（波动用 20 日半衰期 EWMA；实践窗口 60-120 日更稳）；X18 QuantConnect 论坛（退出单先执行、MOO 滑点致 buying power 不足）。
- **决策建议（交 Step 3 裁决）**: **F1 → 精确成本式** `amount + max(amount·c, c_min) + amount·s`（sizing 与闸门共用；若 golden 命中小额临界用例则闸门回退字面 `1.002`）；**R1 → 不重排**（登记 P-048）；**U-P047-2 → 只做诊断 + 等预算对拍**；**U-P047-3 → 0.5 / 0.15 / 60 / 14 / 2.0 / 0.985，`method="none"`**；**U-P047-4 → 3 个 case（kelly / vol_target / cash_budget），`-k golden` 15 → 18**；F4 floor 量化+断言；F5 严格 `<`；F6 `zero_vol` 诊断。
- **落点**: RESEARCH 新增 §3.3-补（含 3.3-补.1/2/3）；同步 S9、S11② 行内批注与 §9 U-P047-1/2/3/4 证据等级；**语义正文未擅改**，待 DESIGN 统一订正。
- **下一步**: Step 3 DESIGN（按上表裁决后落 DESIGN 文档）；提交仍须用户明确授权。

#### 3.52.4 P-047 Step 3 DESIGN（2026-11-18，DeepSeek-V4.1-Flash）

- **判档**: T1 维持（新建 `core/sizing.py` + `tests/` + golden；`core/engine_v2.py` 单点 BUY 现金闸门）。
- **证据时点**: HEAD `531795e`（代码零 diff；工作区仅文档）。
- **产出**: [DESIGN_p047_position_sizing.md](DESIGN_p047_position_sizing.md)（§1 范围与前置 / §2 决策 D1-D7 + §2.0 裁决表 / §3 精确签名 / §4 数据流与边界 / §5 测试规格 V1-V12 / §6 不变式 I1-I10 / §7 风险与回退 R1-R5 / §8 后续批次接口 / §9 设计期发现 / §10 Step 4 预留）。
- **上游未决裁决（§2.0）**:
  - **F1 费式（MEDIUM）** → **精确成本式** `amount + max(amount·commission_rate, commission_min) + amount·slippage_pct`（与 `ExecutionSimulator._calculate_cost` 同源）；废除 `exec_price·qty·(1+commission_rate)`；回退条款 R1（golden 命中小额临界 → 闸门回退字面 `1.002`）。
  - **R1 排序** → **不重排**（保插入顺序，接受「同日先买后卖多跳过」，登记 P-048）。
  - **U-P047-2** → 只做 `risk_contributions` 诊断 + 等预算对拍（I10）；非等预算归 P-046。
  - **U-P047-3** → `method="none"`；`0.5 / 0.15 / 60 / 14 / 2.0 / 100 / 0.985`；金字塔默认关闭。
  - **U-P047-4** → 3 例 golden（`P047_S1_kelly` / `S2_vol_target` / `S3_cash_budget`），置 `tests/golden/p047/` + 独立模块；`-k golden` **15 → 18**。
  - **F2** 措辞订正；**F3** 计数口径统一为 `-k golden` 收集数；**F4** 预算缩减后 floor 量化 + 断言（不做二次 ceil）；**F5** 闸门严格 `<`（无 `1e-9`）；**F6** `σ_p=0 → scale=1.0` + `reason="zero_vol"` + warning。
- **关键设计点**: `estimate_buy_cash` 置于 `core/sizing.py` 作为**唯一口径**（sizing 预算与引擎闸门共用，避免 `sizing → execution` 反向依赖）；引擎 diff 限「1 import + `_process_pending_orders` BUY 分支闸门」；`core/config.py` 零新增字段。
- **设计期发现（§9）**: F-D3-P047-1..3（均已当轮处置，无遗留阻断）。
- **待办**: Step 4 Review（异构 GLM-5.3-Flash；DESIGN §10 现为 `[待 Step 4]`，零预填）；提交仍须用户明确授权。

#### 3.52.5 P-047 Step 4 Review（2026-11-18，GLM-5.3-Flash 异构复审）

- **评审基座**: GLM-5.3-Flash（≠ 作者 DeepSeek-V4.1-Flash）→ RULE-5 异构成立。
- **取证**: E1 重放 7 项 ✅ + E2 运行时探针（31 断言全 PASS：P1 同源对拍 10 档 / P2a-P2b ERC 对照 / P3 算术双临界 / P4 预算迭代 / P5 缺陷复现）+ E3 行号验证 20 项 ✅ @`531795e`。
- **发现**: **F-S4-P047-1..6（1 P2 + 5 P3），全部当轮处置完毕**：
  - **P2 F-1**: I10/V6 等预算对拍按字面必 FAIL——`RiskParityOptimizer.optimize` 尾部 `_apply_constraints`（portfolio.py L389）默认 `max_weight=0.10` clip+归一化把 ERC 解破坏为等权（探针 P2a pct=[0.158,0.322,0.520]）；放宽 `max_weight=1.0` 后 pct=1/3 精确成立（P2b）→ DESIGN §6 I10 / §5 V6 订正构造并登记 P-046。
  - **P3 F-2..6**: `estimate_buy_cash(0)=5` → D4 补零守卫；D5 伪码局部别名 + 落点精确化；闸门跳过不触发 fallback 补注；「同源」限定 STOCK 无 `asset_costs` 覆盖；V9 订正净现金式。
- **落点**: DESIGN §10 已回填（10.1 探针 / 10.2 发现与处置 / 10.3 机械复核 / 10.4 结论）；正文 D4/D5/V6/V8/V9/I10 同步修订。
- **结论**: **有条件通过，准予 Step 5 IMPL**；无 P1 阻塞项；R1 回退条款必要性获探针差值表支撑。
- **待办**: Step 5 IMPLEMENTATION（作者基座）；提交仍须用户明确授权。

#### 3.52.6 P-047 Step 5 IMPLEMENTATION（2026-11-18，DeepSeek-V4.1-Flash）

- **判档/证据时点**: T1；HEAD `531795e` + 未提交工作区（`M core/engine_v2.py`、`?? core/sizing.py`、`?? tests/test_p047_position_sizing.py`、`?? tests/golden/p047/`、文档三件）。
- **产出（1 M + 4 新）**:
  - [core/sizing.py](file:///f:/Coding/Factor_Trading_v3.0/core/sizing.py)（新，14 符号）：`SizingConfig` / `SizingDiagnostics` / `SizingResult` / `RiskContribution` / `CashBudgetResult` / `SizingState` / `estimate_buy_cash` / `kelly_fraction_scale` / `vol_target_scale` / `risk_contributions` / `apply_sizing` / `cash_budget_scale` / `pyramid_step` / `holding_age`。
  - [core/engine_v2.py](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py)（**+16 / −0**）：1 import + `_process_pending_orders` BUY 现金闸门（`required_cash = estimate_buy_cash(open_price·qty, …)`，不足 → `continue` 整单跳过、订单保留队列；跳过 ≠ `execute_order` 失败，不触发 `enable_fallback`）。
  - [tests/test_p047_position_sizing.py](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p047_position_sizing.py)（新，22 函数 / **24 收集**）：V1-V12 + D6 golden 装载（`GOLDEN_DIR = tests/golden/p047`）。
  - `tests/golden/p047/P047_S1/S2/S3.json`（3 例规格锁定，闭式推导，非行为录制）。
- **测试实测**: P-047 单模块 **24 passed（2.61s）**；全量 **845 passed（57.26s）**（`MPLBACKEND=Agg`；821 → 845 = **+24**）。
- **门禁（E1 复跑）**: `-k golden` **15 → 18**（`18/845 collected, 827 deselected`，DESIGN I8 口径兑现）/ mypy **CI 等价**口径（`core agents filter scripts batch_backtest strategy_evaluation cli.py order_strategy web factor_library tools examples`）**109 files 0 issue**（基线 108 + `core/sizing.py`）/ black 4 变更文件 clean（`core/sizing.py`、`tests/test_p047_position_sizing.py` 各 1 次 style-only 重排；`engine_v2.py` 零重排 = diff 纯 +16）/ `tests/*.py` **94 → 95** / `pyproject.toml` + `uv.lock` 零 diff / AST `except Exception` 口径不变（`core/sizing.py` 全文零 `try/except`）。
- **发现（当轮处置 3 + 环境 2）**:
  - **F-S5-P047-1（P3）**: golden 落地形态与 DESIGN §3.3 / D6 不一致——独立 `tests/test_p047_golden.py` 使 `-k golden` 收集 **19**（`-k` 匹配含模块名，函数改名无效）；**处置**：装载并入 `test_p047_position_sizing.py`（DESIGN 原文落点），删除独立模块，实测 **18**。
  - **F-S5-P047-2（P3）**: `apply_sizing` 对 `method="none"` 提前 `return` → 显式 `max_weight / min_size / max_size` 被静默忽略（V7 暴露）；**处置**：约束层对所有 method 生效（默认配置下仍幂等，I1 不破）。
  - **F-S5-P047-3（P3）**: DESIGN D6 夹具规模与落地不符（S1 3→2 标的、S3 5→2 标的且 `cash` 100000→60000）；**处置**：DESIGN D6 表按实订正 + 补注边界覆盖归属（负 μ / `σ²=0` / 最低佣金临界 → V3 / V5 / V8-V9），golden 锁定的算式关系不变。
  - **O-S5-P047-1（环境）**: 本机 Python312 的 Tcl/Tk 数据文件损坏，全量跑测随机命中 `_tkinter.TclError`（`tests/test_p043_event_bus.py` 不同用例，单独跑该用例通过）；`MPLBACKEND=Agg` 下 **845 passed**，与 P-047 无关。
  - **O-S5-P047-2（环境）**: `scripts/external_benchmark/verify_p045.py` 本机缺 `vectorbt` 无法执行（P-045 对拍脚本，非本批门禁）；受保护面零变更由 `git status` + 845 passed 佐证。
- **I1 零行为佐证**: 闸门仅在「现金确实不足」时生效；既有 13 根 golden + 2 例 `p045/` 与 G1-G7 全部零重录通过（`enable_pending_orders` 默认 `True`，闸门在默认路径上仍零命中）。
- **待办**: Step 6 IMPL Review（异构 GLM-5.3-Flash）；提交仍须用户明确授权。

#### 3.52.7 P-047 Step 6 IMPL Review（2026-11-18，GLM-5.3-Flash，异构）

- **判档/证据时点**: T1；HEAD `531795e` + 工作区（同 §3.52.6）。复审对象：`core/sizing.py` 全文、`engine_v2.py` diff（+16/−0）、P-047 测试、golden ×3，对照 DESIGN §2-§7。
- **证据**: **E1** 重放 7 项全 ✅（24→25 passed / `-k golden` 18 / `core/config.py` 零 diff / engine 无 sizing 接线 0 命中 / mypy 109 files 0 issue / black clean）；**E2** 探针 **33 断言全 PASS**（golden 三例闭式独立复算逐位一致：S1 kelly / S2 `σ_p²=0.0355`、scale=0.7961173386514129 / S3 三迭代 qty (4900,1900)→(3000,1200)→(2900,1100)、cost=56573.45；T7 两订单 continue 语义；T8 I4 纯函数 AST；T9 V9 净现金式）；**E3** 静态逐行（闸门 L905-918 落点 / 严格 `<` L913 / `continue` L918 / 不触发 fallback / `qty` 定义 L882）。
- **发现（当轮处置 4 P3 + 登记 2 INFO）**:
  - **F-S6-P047-1（P3）**: V12 单订单场景无法区分闸门 `continue` 与 `break`（规格要求断言「继续处理后续订单」）；**处置**：补 `test_v12_gate_continues_to_later_orders_after_skip`（双标的：AAA 被拒保留、BBB 继续成交、现金精确扣减），**24→25 passed**。
  - **F-S6-P047-2（P3）**: F6 裁决「+ `logger.warning`」未落地（`sizing.py` 无 logger，与 I4/D1 白名单张力）；**处置**：DESIGN F6 行订正——warning 由接线方（P-051）落地。
  - **F-S6-P047-3（P3）**: D3「未知 code 保持原权重 + `no_cov`」仅 kelly 分支成立，`vol_target`/`risk_parity` 越界 `ValueError`；**处置**：DESIGN D3 行订正（fail-fast 区分）。
  - **F-S6-P047-4（P3）**: D3 `risk_contributions`「+ `zero_vol`」无 reason 载体（`RiskContribution` 无该字段）；**处置**：DESIGN D3 行订正（全 0 即语义）。
  - **O-S6-P047-1/2（INFO）**: V2 字面数值由 V3 语义等价覆盖；kelly 分支 mu 默认值顺序冗余。登记不改。
- **回填**: [DESIGN_p047_position_sizing.md](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p047_position_sizing.md) 新增 §11（11.1 证据 / 11.2 发现处置 / 11.3 机械复核 / 11.4 结论）+ 正文 3 处订正（F6/D3×2）。
- **结论**: **通过，准予进入 Step 7 CHECKLIST**（详见 DESIGN §11.4）。无 P1/P2 阻塞项。
- **待办**: Step 7 CHECKLIST；提交仍须用户明确授权。

#### 3.52.8 P-047 Step 7 CHECKLIST（2026-11-18，DeepSeek-V4.1-Flash）

- **判档/证据时点**: T1；HEAD `531795e` + 工作区（同 §3.52.6/§3.52.7）。产物：[CHECKLIST_p047_position_sizing.md](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p047_position_sizing.md)。
- **结构**: **45 项** = A 组代码变更 **12**（A1-A12：`SizingConfig` 19 字段 + 5 结果类型 + 6 公共函数 + 引擎 3 处 diff + 纯函数约束）+ B 组测试与 golden **14**（B1-B12 = V1-V12、B13 = golden×3+隔离、B14 = 红态口径声明）+ C 组不变式 **10**（I1-I10 + 既有语义零变更）+ D 组门禁/提交/文档 **9**。
- **零预填（RULE-1）**: 实测列 **0/45**；机械计数 `[待 Step 9]` **43** + `[待 Step 10]` **2**（D8/D9）= 45；单元格 `✅` **0**（`✅` 仅出现在 RULE-1 规则说明行）。
- **计数链（RULE-2 溯源）**: 846 = 821 + 25；18 = 15 + 3；109 = 108 + 1 源；95 = 94 + 1；AST 22 不变；black 增量 +2（1 源 + 1 测试）。**明确禁止沿用 P-045 的 135/203 旧读数**（基线以 Step 9 复跑为准）。
- **关键 DoD 锚点**:
  - A11 引擎 diff **仅 3 处**（L28 import / L905-918 闸门 / 其他零改动），且**不触发 `enable_fallback`**；
  - B12 含 F-S6-P047-1 补测（`continue` ≠ `break` 双标的场景）；
  - B14 红态口径：本批落码前移至 Step 5，**无红态读数**，替代取证 = DESIGN §5 规格先于实现 + golden 闭式手推（Step 6 E2 独立复算逐位）；
  - C1/C10 既有一切 golden 与受保护文件**零 diff**；
  - D5 新增 `try/except` 与 `# type: ignore` 生产代码 **0**。
- **§6 交接（7 条）**: 计数链核验 / 零预填核验 / ID 不混用（DESIGN-D1-D7 vs 本文件 D1-D9）/ golden 先审规格（R6，禁改期望迁就实现）/ 行号口径（@未提交工作区，提交后按 hash 重取，F-S10-P045-2 同类）/ 不做清单（P-050/P-051/R2/asset_costs 限定）/ 遗留登记（P-046、P-048、O-S5-P047-1/2、O-S6-P047-1/2）。
- **RULE-5**: Step 1-7 文档作者 DeepSeek-V4.1-Flash；Step 2/4/6 异构成立（GLM-5.3-Flash）；Step 8 一致性 Review 与 Step 10 终审待 GLM。
- **结论**: **CHECKLIST 完成，准予进入 Step 8**（一致性 Review，异构 GLM-5.3-Flash）。
- **待办**: Step 8 Review；提交仍须用户明确授权。

#### 3.52.9 P-047 Step 8 一致性 Review（2026-11-18，GLM-5.3-Flash，异构）

- **判档/证据时点**: T1；HEAD `531795e` + 工作区。对象：RESEARCH ↔ DESIGN ↔ CHECKLIST 三向一致性 + PROGRESS 台账（本批无 IMPL 文档）。
- **机械校验（全 ✅）**: 四文档互引 0 broken / RESEARCH 引用锚点（§4-§9、§13、§3.3-补）全部真实存在 / F1-F6 定级一致 / 无 ADR 双向补链义务 / CHECKLIST **45 = 12+14+10+9** 机械复核 / 零预填 **43+2** / `✅` 0 / 计数链三文档一致。
- **发现（当轮处置 1 P2 + 5 P3 + 登记 3 INFO）**:
  - **F-S8-P047-1（P2）**: **B1 波动原语静默裁剪**——DESIGN §1 声称「做（B1→B5）」但 `estimate_volatility`/`atr` 三处均无；`SizingConfig.vol_lookback/atr_period/atr_k` 实现零消费（死字段）；§7 R4 `insufficient_history` 无实现载体。属文档声明缺口而非代码缺陷（外部传入 cov/atr 的行为自 Step 5 起被 V1-V12/golden 锁定）；**处置**：DESIGN §1 B1 范围收窄声明 + D2 三字段【预留】注 + §7 R4 订正 + CHECKLIST A1 注记。
  - **F-S8-P047-2（P3）**: kelly 矩阵式（RESEARCH S4 `Σ⁻¹μ`）→ 逐标的对角近似未声明；**处置**：D3 加对角近似声明（矩阵式归 P-046）。
  - **F-S8-P047-3（P3）**: `risk_budget` → `risk_parity` 术语漂移未声明；**处置**：D2 定名注。
  - **F-S8-P047-4（P3）**: 金字塔步长 0.5N（X7）→ `pyramid_step_atr=1.0` 未声明；**处置**：D2 保守化理由注。
  - **F-S8-P047-5（P3）**: `kelly_fraction` 校验 `(0,1]` vs RESEARCH `[0.25,0.5]` 未声明；**处置**：D2 区间注（合法性 vs 推荐运行区间）。
  - **F-S8-P047-6（P3）**: DESIGN §1 做①「6 个纯函数」与 §3.1 八签名不符（`holding_age` 漏列）；**处置**：改「7 个」并补列。
  - **O-S8-P047-1（INFO）**: RESEARCH §8 与 DESIGN §6 的 I1-I10 **同号不同义**；**处置**：CHECKLIST §6 交接补 I 系列映射注记（C 组锚定 DESIGN 口径）。
  - **O-S8-P047-2（INFO）**: RESEARCH I9 `SizingState` JSON round-trip 验收无落点；**处置**：登记随 P-051。
  - **O-S8-P047-3（INFO）**: 派生需求散落未汇总；**处置**：DESIGN 新增 **§12.3 D-R1~D-R4**（no_price 处置 / atr<=0 防御 / 预留字段 / golden S3 round 反推）。
- **回填**: [DESIGN_p047_position_sizing.md](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p047_position_sizing.md) 新增 §12（12.1 机械校验 / 12.2 发现处置 / 12.3 派生需求 / 12.4 结论）+ 正文 6 处订正（§1×2 / D2×4 行 / D3×1 / §7 R4）；[CHECKLIST_p047_position_sizing.md](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p047_position_sizing.md) A1 + §6 交接 2 条注记（实测列 45 项零预填不变）。
- **RULE-5**: Step 8 异构成立（GLM-5.3-Flash ≠ Step 7 作者 DeepSeek-V4.1-Flash）。
- **结论**: **通过，准予进入 Step 9**（45 项验收实测 + 门禁复跑）。无 P1；唯一 P2 为文档缺口、代码零缺陷。
- **待办**: Step 9（45 项实测回填 + 门禁复跑）；提交仍须用户明确授权。

#### 3.52.10 P-047 Step 9 验收（2026-11-18，DeepSeek-V4.1-Flash）

- **判档/证据时点**: T1；HEAD `531795e` + 工作区（未提交）。对象：[CHECKLIST_p047_position_sizing.md](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p047_position_sizing.md) 45 项实测回填 + 门禁复跑（E1/E2/E3 全覆盖）。
- **门禁实测（全部达标）**:

| 门禁 | 实测读数 | 目标 | 判定 |
|------|----------|------|------|
| pytest 全量（`MPLBACKEND=Agg`，Python312） | **846 passed, 184 warnings, 60.32s** | 846 | ✅ |
| `-k golden` | **18 passed, 828 deselected, 18.07s** | 18 / 828 | ✅ |
| 用例收集（`tests/test_p047_position_sizing.py`） | **25 tests collected** | 25 | ✅ |
| black 26.5.0（`core tests`） | **137 unchanged, 0 reformatted** | 基线 +2 | ✅ |
| black 26.5.0（全仓） | **205 unchanged, 0 reformatted** | 基线 +2 | ✅ |
| mypy（CI 等价十四目录） | **Success: no issues found in 109 source files** | 109 / 0 | ✅ |
| AST `except Exception`（core 外） | **22**（agents 11 / filter 5 / scripts 2 / batch_backtest 2 / strategy_evaluation 1 / cli 1） | 22 不变 | ✅ |
| `tests/*.py` | **95** | 95 | ✅ |
| `uv lock --check` | Resolved 148 packages in 9ms，exit **0** | exit 0 | ✅ |
| `git diff --stat` | `core/engine_v2.py` **+16/−0**；`docs/PROGRESS.md` +143 | 见 CHECKLIST A11/C9 | ✅ |
| 纯函数性（AST + 读码） | `core/sizing.py` try/except **0**、`# type: ignore` **0** | 0 | ✅ |
| `git status tests/golden/` | 仅 `?? tests/golden/p047/`（3 JSON） | 3 新 | ✅ |

- **回填统计（RULE-1）**: **45 = 43 `✅` + 2 `[待 Step 10]`（D8/D9）+ 0 `❌`**；分组 = A 12 + B 14 + C 10 + D 7 全 ✅。回填前实测 43 + 2（零预填无损）。
- **发现（当轮处置 1 P3）**:
  - **F-S9-P047-1（P3，文档笔误）**: CHECKLIST A2 的 DoD 在 Step 7 版写作 `CashBudgetResult` 含 `qty`，与 DESIGN §D2 及实现（[core/sizing.py L109-116](file:///f:/Coding/Factor_Trading_v3.0/core/sizing.py#L109-L116)，4 字段 `weights/buy_cost/budget/scale`）不符；**处置**：以 DESIGN 为准订正 DoD 文本（`qty` 信息由 `weights` + `buy_cost` 表达），不影响 A8/V8/golden S3 任一断言。
- **红态口径**: 本批测试与实现同批产出（Step 5），**无 TDD 红态读数**；替代取证 = DESIGN §5 规格先于实现（Step 4 pass）+ DESIGN §11.1 E2 闭式独立复算逐位（B14 口径成立）。
- **结论**: **通过，准予进入 Step 10 终审**。全部门禁达标；45 项零 ❌。
- **待办**: Step 10 终审（异构 GLM-5.3-Flash）；D8 原子提交（10 文件）+ D9 文档回填；**提交仍须用户明确授权**。

#### 3.52.11 P-047 Step 10 终审与批次关闭（2026-11-18，GLM-5.3-Flash）

- **评审身份**: GLM-5.3-Flash（≠ Step 1-9 作者 DeepSeek-V4.1-Flash，RULE-5）；**U-P047-5 闭合**。对象：门禁独立重跑（不采信 Step 9 自报）+ 四文档读回 + D-R1~R4 实证 + D8/D9。
- **终审独立复核（全部与 Step 9 记录逐项一致）**: pytest 全量 **846 passed**（63.65s，Agg）/ `-k golden` **18 passed / 828 deselected** / collect **25** / black **137·205**（0 reformatted）/ mypy **CI 确切命令**（`--explicit-package-bases --check-untyped-defs` 十四目录）**109 files 0** / AST 生产面 **22**（core 外全扫 47 = 生产面 22 + tests 21 + tools 3 + examples 1，P-029 口径传承注记）/ `tests/*.py` **95** / `uv lock --check` exit **0**；D-R1~R4 实证（no_price L329-334 / `atr<=0` L433-434 / 预留字段零消费 L53-55 / golden S3 整手反推）。
- **发现（当轮处置 1 P3）**: **F-S10-P047-1（P3，文档笔误）**: CHECKLIST L8 基线读数归属误标「P-046 关闭」——`531795e` = docs(P-045) 关闭回填提交，821 基线属 P-045 关闭（RESEARCH §3.1-L），P-046 尚未立项实施；处置改标「P-045 关闭」。
- **D8**: commit **`d91ff57`**（`feat(P-047): 仓位管理 sizing 纯函数层 + 引擎 BUY 现金闸门（U-P031-2）`，10 files, +2271）→ push `531795e..d91ff57` → **CI run `44334432312` 四 job 全绿**（lock-check 9s / test 3.10 1m52s / 3.11 2m6s / 3.12 1m38s）。
- **D9**: CHECKLIST **45/45**（D8/D9 补齐）+ DESIGN §13 + PROGRESS §3.52.11 + CHANGELOG `[Unreleased]→Added` 条目补录（随关闭提交；D8 十文件清单未含 CHANGELOG，按仓库惯例需条目、不 amend）。
- **结论**: **终审通过，P-047 批次 done**（0 P1 / 0 P2 / 1 P3 当轮处置）。门禁演进：pytest **821 → 846** / golden **15 → 18** / mypy **108 → 109** / black **135·203 → 137·205** / tests **94 → 95** / AST 22 不变 / uv 0。
- **遗留（不阻塞，登记不重复）**: P-046（矩阵式凯利 / 风险预算求解 / clip 破坏 ERC）、P-048（R1/R2 观察与风险动作闭环）、P-051（`apply_sizing` 引擎接线 + `insufficient_history` + `SizingState` JSON round-trip + `zero_vol` warning）；O-S5-P047-1/2、O-S6-P047-1/2。

### 3.53 P-059 模拟数据验证体系（data validation harness）

#### 3.53.1 Step 1 调研（2026-11-18，DeepSeek-V4.1-Flash）

- **触发**: 用户 2026-11-18 指定——「在 P-048 之前单独立项」：框架缺模拟数据验证，需验证计算准确性、涨跌停调仓买卖等边界处理准确性，并让后续任何模块开发都能挂载数据验证、方便排查每一步；先调研历史批次是否已有类似机制，有则扩展。
- **执行序**: **P-048 之前**；编号**追加式分配**（不重排 P-042..P-058）。
- **判档**: **T1**（测试侧基础设施 + 可能触碰 `core/engine_v2.py` 次日路径，取决于 U-P059-1 裁决）。
- **E3 取证时点**: HEAD `5f85363`（P-047 关闭，工作区净）。
- **调研核心结论**: **已有类似机制，须扩展而非新建**——①golden 基线 18 实例（末值 + `nav`/`trades` 摘要，`_golden_cases.py` 硬编码 7 case）；②`tests/_synth_fixture.py`（可写 OHLC/adj/suspend/st/universe，但 `open/high/low` 缺省复用 `close`）；③`scripts/prepare_test_fixture.py`（baseline/biased 两套 pkl，含涨停开盘/ST/停牌/除权）；④`_reference_impl` 差分 9 用例（仅指标/成本层）；⑤`invariants.py` I1-I7（事后账目恒等）；⑥`filter/limit_rules.py`（板别/ST 比例唯一真源）；⑦`universe_filter_clean._build_limit_masks`（`open>=limit_up-EPS` 不可买 / `open<=limit_down+EPS` 不可卖）；⑧`manifest.py`/`change_report.py`（指纹 + 六层归因）；⑨P-014 停牌账目 7 用例；⑩`external_benchmark` 隔离 venv 外派对拍。
- **缺口（G1-G9，其中 G5 已撤回）**: G1 无统一场景库（边界散落 8 文件 54 用例）/ G2 无逐日中间态 trace（仅末值 + 日志）/ G3 夹具 OHLC 非独立 / **G4 两路径现金口径分裂**（队列 `estimate_buy_cash` vs 次日 `qty*open*1.002`，[engine_v2.py L1274](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1274)）/ **G5 撤回**（初判「次日路径订单无过期」不成立——[L1233](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1233) 有 P-014 D7 过期，且 [test_p014 L247-266](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p014_suspension_accounting.py#L247-L266) 已锁定「买 5 / 卖 10 自然日」口径）/ G6 涨跌停价舍入边界无用例 / G7 连续不可买时目标偏离与现金闲置无量化断言 / G8 新增模块验证挂载成本高（P-047 需改 4 处）/ G9 交叉场景（停牌×跌停×ST）无覆盖。
- **方案**: **M-A 扩展现有基建**（`tests/scenarios/` 场景注册表 + 构造器 + 逐日 trace + 断言原语 + `scripts/verify_scenario.py` 统一入口）；M-B（只扩 golden）/ M-C（Hypothesis）/ M-D（第三方框架对拍）均否决，理由见 RESEARCH §5。
- **拆分 B1-B6（初版）**: 场景库地基 / 边界场景集（≥10 例）/ 逐日 trace / 断言原语 / 统一 CLI 入口 / 接入规范与回归；B7（G4/G5 生产修复）当时待裁决 → **后续见 §3.53.2：B7 收窄为仅 G4**。
- **未决（初版登记，多数已在 §3.53.2 闭合）**: **U-P059-1** 本批是否修复 G4/G5（→ 已闭合：仅 G4）；U-P059-2 trace 位置（建议测试侧）；U-P059-3 编号（P-059）；U-P059-4 Hypothesis（否）；U-P059-5 场景必做 10 例；U-P059-6 Step 10 异构终审（GLM-5.3-Flash）。
- **产出**: [RESEARCH_p059_data_validation.md](file:///f:/Coding/Factor_Trading_v3.0/docs/RESEARCH_p059_data_validation.md)（§1-§10 完备，§11-§13 零预填预留）。
- **结论（初版）**: Step 1 初稿完成；同轮增补见 §3.53.2。
- **待办（已由 §3.53.2 处理）**: U-P059-1 / U-P059-3 裁决。

#### 3.53.2 Step 1 正式调研（2026-11-18 同轮增补：盲区扫描 + 外锚 + 决策锚点）

- **用户裁决（指令 B）**: 「立项 P-059，**不局限于用户举例的边界情况**，需要进行**盲区扫描**，开始正式调研，**充分搜索社区案例、学术资料**，**建立决策锚点**」。
- **E4 盲区扫描（7 层，BZ1-BZ18）**: 覆盖 L1 数据 / L2 因子 / L3 权重 / L4 执行 / L5 账目 / L6 风控 / L7 策略与调度。登记 **18 项 = 有效 17 + 撤回 1（BZ8）**；有效项严重度：P1 2 + P2 10 + P3 5 = 17（**Step 2 重分级后为 P1 1 / P2 8 / P3 8**，见 §3.53.3）；分层 L1 3 / L2 2 / L3 2 / L4 5（有效 4）/ L5 3 / L6 1 / L7 2 = **18 ✓**。证据完备度：已读码 **9** + 候选 **9**（候选项 Step 2 必须复核定性）。
- **当轮发现（RULE-1 强制更正）**: **F-S1-P059-1（P1，结论性误判）**: 初判「次日路径订单无过期、零测试」**不成立**——实现 [engine_v2.py L1233](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1233)（P-014 D7）+ 测试 [test_p014 L247-266](file:///f:/Coding/Factor_Trading_v3.0/tests/test_p014_suspension_accounting.py#L247-L266) + docstring「买 5 / 卖 10 **自然日**」三者齐备 → **BZ8 / G5 撤回**，本批生产改动范围收窄为 **仅 G4**。已在 RESEARCH §2.3 建「更正记录」并同步撤回 7 处。
- **外锚 X6-X14（社区 + 学术 + 官方规则）**: 变质关系（Referential Labs）/ 属性测试方法学（S. Potter）/ Characterization Testing（M. Feathers）/ PBO·Deflated Sharpe（Bailey & López de Prado，用于能力边界）/ 上交所《交易规则（2026 修订）》6.6 条（不设涨跌幅三类窗口）/ 上交所《股票上市规则》9.6 条（退市整理期 15 日 + 停牌累计 ≤5 日）/ 深交所退市整理首日盘中临停 / EvoMarket·PulseCheck（价格路径外统计量保真）/ A 股回测六件事社区实践。**全部只作方法学与规则锚点，零运行时依赖**。
- **缺口扩展（G10-G21）**: 12 项由 BZ1-BZ18 与 X6-X14 映射 → 累计登记 **21 项（有效 20）**。处置归属：生产修复 **1**（G4）/ 验证设施 **17** / 能力边界 **1**（G21）/ 方法学形态 **1**（G20），**1+17+1+1=20 ✓**。
- **决策锚点 D1-D11（已裁决，直接作为 Step 3 输入）**: D1 方案 M-A 扩展不新建 / D2 **仅 G4 修复**（G5 撤回）/ D3 trace 落测试侧 / D4 编号 P-059 / D5 不引入 Hypothesis 但采纳变质关系 / D6 场景 ≥10 例且覆盖 ≥6 层 / D7 能力边界显式声明（不证明策略 alpha）/ D8 日频口径（不含分钟·tick·盘中临停·集合竞价撮合）/ D9 脏数据守卫仅验证侧 / D10 18 golden 零重录 / D11 不引入第三方框架全链路对拍。
- **规格与不变式扩展**: S11-S14（变质关系必声明 / 变换保持可成交性 / 能力边界机器可读 / 脏数据守卫仅验证侧）；I9-I12（价格缩放 / 惰性标的 / 日期平移 / 脏数据显式失败）。
- **拆分修订**: B7 收窄为「**仅 G4** 生产修复 + G5 口径转述（S13）」。
- **未决状态**: U-P059-1 **已闭合**（→ D2）；U-P059-7 **已闭合**（自然日为设计口径，不变更）；余 U-P059-2..6 见 RESEARCH §9.2。
- **产出**: [RESEARCH_p059_data_validation.md](file:///f:/Coding/Factor_Trading_v3.0/docs/RESEARCH_p059_data_validation.md) 增补 §3.3（BZ1-BZ18）、§3.2-X6-X14、§4-G10-G21、§5-M-A 增强、§7-S11-S14、§8-I9-I12、§9 决策锚点。
- **结论**: Step 1 **正式完成**；待 **Step 2 异构复审（GLM-5.3-Flash）**，重点复核 9 项候选项与 F-S1-P059-1 更正是否彻底。

#### 3.53.3 Step 2 异构复审（2026-11-19，GLM-5.3-Flash，RULE-5）

- **复审者/环境**: GLM-5.3-Flash（≠ 作者 DeepSeek-V4.1-Flash）；PowerShell 5.1 / Python 3.12 / HEAD `5f853637d6dc`。
- **E1-E4 独立重放（全部复现）**: 全量 **846 passed**（62.67s）/ golden **18 passed** / HEAD 一致 / **G4 成立**（[engine_v2.py L1274](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1274) 字面 `1.002` vs 队列 L907 `estimate_buy_cash`）/ **G5 撤回成立**（`pending.py` L215 自然日 + `test_p014` L247-266）/ reference diff 9 / invariants 11 / tests 95 文件 / BZ1、BZ2、BZ5、BZ11 逐条复现（`delist_start_date` 全仓零功能消费 → BZ11 证据加强）。
- **发现 8 项（0 P1 / 3 P2 / 5 P3，已登记 RESEARCH §11.2）**:
  - **F-S2-P059-4（P2，最重要）**: **BZ12 原表述不成立**——复权默认 **hfq**（[data.py L490](file:///f:/Coding/Factor_Trading_v3.0/core/data.py#L490)）→ 后复权序列无除权跳空，持仓股数设计上无需调整（X14 前提不存在）；真实残余盲区 =「复权因子变更日 NAV 连续性」+「hfq 非整分价格 vs `limit_rules` 前收盘口径一致性」→ **BZ12 降 P1→P2 并改写**，G15 同步改写。
  - **F-S2-P059-2（P2）**: **BZ13 过度悲观**——退市清算价口径已有实现（P-012 D5）+ `test_delist_settlement_uses_delist_return` / `…_without_return_uses_last_close` 2 专项测试锁定 → 降 P2→P3，残余改写为「回测末日未平仓净值」；G16 同步收窄。
  - **F-S2-P059-3（P2）**: **BZ14 部分覆盖**——P-014 7 用例 + golden G7 已锁停牌账目主体 → 降 P2→P3。
  - **F-S2-P059-1（P3）**: §2.2/§3.1-C 方法学标签错误（顶格 `^def test_` = 42，54 来自 `test_rebalance_exits.py` 类内缩进）→ 已订正标签。
  - **F-S2-P059-5/6/8（P3）**: BZ6 部分锁定（`test_u1` 同代码路径）/ BZ9 部分锁定（`test_g5_sells_precede_buys`）/ BZ3 部分守卫（[factor.py L436-442](file:///f:/Coding/Factor_Trading_v3.0/core/factor.py#L436-L442)）→ 均已标注。
  - **F-S2-P059-7（P3，Step 3 处置）**: `special_no_limit_mask` docstring 与实现不符（声称依赖 `delist_start_date` 但零消费）→ 建议纳入 G14 处置。
- **统计重算（RULE-2）**: 有效 17 项重分级 = P1 **1**（BZ7）+ P2 **8**（BZ1/BZ3/BZ5/BZ9/BZ10/BZ11/BZ12/BZ15）+ P3 **8**（BZ2/BZ4/BZ6/BZ13/BZ14/BZ16/BZ17/BZ18），**1+8+8=17 ✓**；候选 9 项中 5 项已复核，剩余 4（BZ4/BZ16/BZ17/BZ18）Step 3 先复核。
- **复审结论**: **PASS**（0 P1 / 3 P2 / 5 P3）——核心结论（G4 成立、G5 撤回正确、M-A 方向、盲区框架）全部经独立重放确认；3 项 P2 均为严重度/定性修正，不推翻批次方向；全部修正按「Step 2 回写」落盘。
- **产出**: RESEARCH §11（11.1 重放表 / 11.2 发现 / 11.3 结论）+ 正文 9 处「Step 2 回写」标注。
- **下一步**: **Step 3 DESIGN**（消化 D1-D11 + F-S2-P059-4/7 的场景定义与 docstring 订正）。

#### 3.53.4 Step 3 设计（2026-11-19，DESIGN 产出）

- **产出**: [DESIGN_p059_data_validation.md](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p059_data_validation.md)（§1 目标/非目标 → §16 IMPL 映射，§17 零预填）。
- **核心设计决策（DD1-DD6，须 Step 4 重点复审）**:
  - **DD1 复用不新建**: 复用 `_synth_fixture` / `TOLERANCE` / `core/invariants`；不建第二套生成器、容差表、账目校验。
  - **DD2 布局改扁平**（**与 RESEARCH §5「`tests/scenarios/`」措辞存在差异，已声明**）: 改 `tests/_scenarios_*.py` 扁平前缀，理由 = `tests/` 无 `__init__.py`（pytest basedir 插 `sys.path`）+ `scripts/record_golden.py` L27-32 已确立扁平导入约定 + `python_files=["test_*.py"]` 不误收集。
  - **DD3 单一执行入口**: `build_scenario()` 同时服务 pytest 与 CLI，杜绝双夹具漂移；OHLC 显式给出，`ohlc_synthetic` 标记可被断言拒绝（S03 要求 False）。
  - **DD4 trace = proxy 注入**: `RecordingExecutor/Tracker/Optimizer` 全部 `__getattr__` 透传，**不缓存可变状态**；`enabled=False` 时**不 attach**（I3 零行为）。
  - **DD5 日分桶**: 以 `tracker.update_market_values(date, …)`（engine_v2 L512）为边界，同日二次调用（结算路径 L665-666）**幂等合并**；新增 **I13 桶数 == 交易日数且日期递增**。
  - **DD6 变质关系**: R1 价格缩放 / R2 惰性标的 / R3 日期平移；每条带**前提**（S12 防假阳性，R1 明确禁止跨越 `A=5000` 佣金口径反转点）。
- **场景清单**: **14 必做**（S01-S14，覆盖 L1-L7 **全 7 层**）+ **3 扩展**（E01-E03），满足 D6「≥10 例且 ≥6 层」。
- **G4 修复设计（§9）**: 仅 [engine_v2.py L1273-1277](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1273-L1277) 改 6 行（改用已导入的 `estimate_buy_cash`，L23）；数量基数不变、SELL 零改动。
  - **影响带手算（RULE-2）**: `old=1.002A`；`new=A+max(0.0003A,5)+0.001A` → `A<5000` 新口径更严（差 `5-0.001A`）；`5000≤A≤16666.67` 新宽松 ≤5 元；`A>16666.67` 新宽松 `0.0007A`。临界点 `A=5000`（口径反转）/ `A=16666.67`（`cmin` 让位）。
  - **冲突升级**: T7 首步跑 `pytest -k golden`；若漂移则**停止并登记 `U-P059-8`** 交用户裁决，不自行重录（D10）。
- **能力边界 8 键（§10）**: `timeframe / intraday_auction / intraday_halt / delist_period_no_limit / expiry_basis / alpha_claim / execution_price / limit_price_rounding`；断言键集合**完全等于**（多/少均失败）。
- **本轮新增发现（Step 3 读码）**:
  - **F-S3-P059-1（P3）**: `build_limit_prices`（[limit_rules.py L170-176](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L170-L176)）**不做 0.01 分位舍入**（直接浮点乘）→ 与交易所口径存在 ≤0.005 元差异；E01 已改写为锁现状 + 能力边界声明（本批不改生产，D2 仅授权 G4）。
  - **F-S3-P059-2（P3）**: 主板 ST 5% 规则**仅到 2026-07-06**（[RULES L57-58](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L57-L58) 该日起 10%）→ S05 增加「日期必须 < 2026-07-06」约束，防止未来日期漂移导致场景失效。
  - **F-S3-P059-3（P3，复核 F-S2-P059-7）**: `special_no_limit_mask` 函数体**只实现 IPO 前 5 日**（[L192-202](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L192-L202)），docstring 声称的 `delist_start_date` 分支**不存在** → Step 3 维持「本批只订正 docstring + 能力边界声明，不实现退市整理期无限制」。
- **DoD（§15）**: A1-A12，含「全量 ≥864 passed（846+18）」「18 golden 零重录」「无 `core/` 变更除 G4 一处」「能力边界 8 键」。
- **待办**: **Step 4 设计复审（GLM-5.3-Flash）**，重点：DD2 布局差异是否可接受、R1 前提是否充分、G4 影响带手算是否正确、AST 门禁豁免口径。

#### 3.53.5 Step 4 设计复审（2026-11-19，GLM-5.3-Flash，RULE-5）

- **复审者/环境**: GLM-5.3-Flash（≠ 作者）；独立读码复核 DESIGN 全部代码引用。
- **设计决策复核（6/6 成立）**:
  - **DD1** ✅ 复用点存在（`_synth_fixture` / `TOLERANCE` 公开常量）；
  - **DD2** ✅ 三前提核实：`tests/__init__.py` 不存在（Glob）+ `python_files=["test_*.py"]`（pyproject L104）+ `record_golden.py` L27-32 扁平导入约定；
  - **DD4** ✅ **32 处组件引用全部为方法内局部绑定**（`xxx = self.executor` 形式），setup 后替换 `self.*` 有效；补充纪律 = 必须**包装**而非替换（否则丢失 L303 setup 期 error sink）；
  - **DD5** ✅ **升格为必需设计**：[engine_v2.py L421](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L421) 以默认参数调用 `_force_liquidation`（`update_market_values=True`）→ 最后交易日真实发生二次盯市（L665-666 + L512）→ 幂等合并不可省略；`_settle_delisted` 路径 L720-725 显式传 False ✓；
  - **DD6** ✅ 三变质关系成立，R1 前提补整手边界条款。
- **G4 影响带独立验算**: 三区间（`A<5000` 更严 `5-0.001A` / `5000≤A≤16666.67` 宽松 ≤5 元 / `A>16666.67` 宽松 `0.0007A`）+ 两零点（`A=5000` 口径反转 / `A=16666.67` cmin 让位）**全部复算正确**。
- **发现 5 项（0 P1 / 1 P2 / 4 P3，已登记 DESIGN §17.1.4）**:
  - **F-S4-P059-1（P2）**: §16 任务映射缺「`special_no_limit_mask` docstring 订正」任务行（F-S2-P059-7/F-S3-P059-3 已声明纳入但 T1-T9 无对应）→ **已回写**：并入 T9，含 AST 第二条豁免；
  - **F-S4-P059-2（P3）**: S09 原断言「`required_cash` 相等」不可直接观测（队列路径仅日志 L913-918、次日路径静默 append L1275-1277）→ **已回写**：改为现金边界行为矩阵（`cash∈{1004,1010}×{queue,nextday}` fill/no-fill 对称），§9.4 + A6 同步；
  - **F-S4-P059-3（P3）**: CI mypy 命令含 `scripts`（tests.yml L46）→ `verify_scenario.py` 入扫，mypy **109→110 files**（0 issue 维持）→ **已回写**：§13；
  - **F-S4-P059-4（P3）**: AST 等价为批次内 ad-hoc 实践（tests/ 与 workflows 均无 `ast.parse`），非 CI 常驻；口径 scripts 2 = `record_golden`/`prepare_test_fixture`，`verify_scenario.py` 不在 22 清单 → **已回写**：§13 澄清；
  - **F-S4-P059-5（P3）**: R1 前提补「k 远离整手 floor 边界」→ **已回写**：§7.1。
- **复审结论**: **PASS**（0 P1 / 1 P2 / 4 P3）——六项设计决策全部经独立读码确认，G4 数学验算正确，唯一 P2 已回写修复。**Step 5 可开工**（T1→T9；T7 可先行并首验 golden）。
- **产出**: DESIGN §17.1（17.1.1 决策复核 / 17.1.2 G4 验算 / 17.1.3 场景门禁核对 / 17.1.4 发现 / 17.1.5 结论）+ 正文 5 处「Step 4 回写」。

#### 3.53.6 Step 5 实现（2026-11-19，DeepSeek-V4.1-Flash）

- **执行者/环境**: DeepSeek-V4.1-Flash；Python 3.12（`C:\Users\Peng\AppData\Local\Programs\Python\Python312`）、`MPLBACKEND=Agg`、PowerShell 5.1；实现依据 = DESIGN §16.1。
- **任务 T1-T9：9/9 ✅**（逐项证据见 [DESIGN §16.1](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p059_data_validation.md)）
  - **T7 唯一生产改动**: [engine_v2.py L1273-1284](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1273-L1284) 次日路径改用 `estimate_buy_cash`；修复前 golden `18 passed`、修复后 `18 passed`（零漂移）。
  - **T9 第二条生产改动（仅 docstring）**: [limit_rules.py L180-189](file:///f:/Coding/Factor_Trading_v3.0/filter/limit_rules.py#L180-L189) 删除不存在的 `delist_start_date` 分支表述，并补记「`list_date` 过早 → 窗口内前 5 日全部无涨跌幅」的副作用。
- **本步骤新增文件（10）**: `tests/_scenarios_{spec,trace,builder,assert,capability,cases}.py`（6）、`tests/test_p059_{scenarios,metamorphic,g4_cash_parity}.py`（3）、`scripts/verify_scenario.py`（1）；另在 Step 3 产出的 DESIGN 上增补 §16.1（不计入新增）。
- **测试计数（RULE-2 算术来源）**:
  - `test_p059_scenarios.py` = 17 场景 + 1 注册契约 + 17 闭式期望 + 1 桶/reason 契约 + 1 能力边界 + 1 trace-off + 1 trace 闭合 = **39**；
  - `test_p059_metamorphic.py` = 15 关系（R1 11 / R2 2 / R3 2）+ 1 注册契约 = **16**；
  - `test_p059_g4_cash_parity.py` = 1 手算边界 + 2 档位对称 + 1 拒绝 + 1 成交 = **5**；
  - 合计 39 + 16 + 5 = **60**；全量 846 + 60 = **906 passed**。
- **门禁（全部实跑）**:

| 门禁 | 命令 | 结果 |
|------|------|------|
| P-059 | `pytest tests/test_p059_*.py -q` | **60 passed**（49.76s） |
| golden | `pytest tests/ -q -k golden` | **18 passed, 888 deselected**（零重录） |
| 全量 | `pytest tests/ -q` | **906 passed**（95.90s） |
| 格式 | `black --check`（line-length 100） | 11 个 P-059 文件 reformat 后 **unchanged** |
| 类型 | CI mypy 命令（含 `scripts`） | **110 source files, 0 issue**（109 → 110，F-S4-P059-3 预期） |
| 依赖 | `uv lock --check` | exit 0（零新依赖） |

- **DoD A1-A12（Step 5 视点）**:

| # | 状态 | 证据 |
|---|------|------|
| A1 | ✅ | `verify_scenario.py --list` = 17 条、层覆盖 7/7 |
| A2 | ✅ | `test_each_scenario_declares_closed_form`（17 项） |
| A3 | ✅ | `test_every_backtest_scenario_declares_relation`（14 条 backtest 全覆盖，三关系齐） |
| A4 | ✅ | 桶键 **10**（§4.3 表格口径；原文「9 键」为计数笔误，A4 已订正）+ reason 闭集 |
| A5 | ✅ | `test_trace_disabled_keeps_native_components`（组件 `is` 原生实例、`buckets == {}`） |
| A6 | ✅ | `test_p059_g4_cash_parity.py`：1004 双路径拒单 / 1010 双路径成交（买入后 4.00、期末 997.00） |
| A7 | ✅ | golden 18 passed |
| A8 | ✅ | 全量 906 ≥ 864 |
| A9 | ✅ | black / mypy 110 / uv 三绿 |
| A10 | ✅ | `--boundaries` 8 键 |
| A11 | ✅ | `SCENARIOS` 为 dict，新增一条 = 注册表加一行（测试/CLI 自动拾取） |
| A12 | ✅ | `core/` 仅 `engine_v2.py` 一处行为改动（G4）+ `filter/limit_rules.py` 仅 docstring |

- **IMPL 发现 8 项（F-S5-P059-1 ~ 8）**: 已登记 [DESIGN §16.1](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p059_data_validation.md) 表；其中 4 项为设计/实现假设被运行时推翻（S12 前提、夹具 list_date 副作用、S02 取消再平衡语义、G4 末日强平），均已按实际行为与手算值收敛，未录制任何期望。
- **未决**: 无新增 U 项。**提交状态**：全部改动仍在工作区（未 commit/push，等用户明确授权）。
- **下一步**: Step 6 IMPL Review（异构基座 GLM-5.3-Flash，作者 ≠ 复审者）。

#### 3.53.7 Step 6 实现复审（2026-11-19，GLM-5.3-Flash，RULE-5）

- **复审者/环境**: GLM-5.3-Flash（≠ 作者 DeepSeek-V4.1-Flash）；独立读码复核 T1-T9 全部产物，不依赖 Step 5 自报；全文见 [DESIGN §17.2](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p059_data_validation.md)。
- **对齐核对（Step 6 清单 6 项全过）**: 实现与设计对齐 / 依赖真实（零新三方）/ API 签名可实现（`_next_day_orders` 条目结构 engine_v2 L1215-1217 与注入一致）/ stdlib 下限（`dataclasses.asdict` 3.7+）/ 低效操作排除（`_match_fills` O(n²) n≤6 可接受）/ 兼容性验证（I3 trace-off 实跑）。
- **手算闭式值抽核（A2 反录制）**: S01/S05/S10/S14 整手股数（关键发现：S05 4900 股按 **d0 创建日价 10** 计算、d2 @10.5 成交——订单量按创建日价而非执行日价）；S02 NAV 90200 及 R1(1.5) 变体 135300 = 90200×1.5；S06 IPO 窗口 d0-d4、d5 = 14.3 涨停；G4 边界 1006 / 买入后 4.00 / 期末 997.00。**全部复算成立**。
- **门禁独立复跑（全实跑）**: P-059 **60 passed** / golden **18 passed** / 全量 **906 passed** / black **119 unchanged** / mypy **110 files 0 issue** / uv **exit 0**。
- **发现 8 项（0 P1 / 1 P2 / 7 P3）**（F-S6-P059-1..8，详见 DESIGN §17.2.4）:
  - **F-S6-P059-1（P2）**: `verify_scenario.py --json` **崩溃**（`_plain` 未转换 `FillExpectation` dataclass → `TypeError`，实跑复现 exit 1；Step 5 冒烟只测了非 `--json` 路径漏检）→ **复审中修复**（`dataclasses.asdict` 递归转换），修复后 exit 0；
  - F-S6-P059-2（P3）: `--boundaries` 输出文本与 §10「输出 JSON」不符 → **复审中修复**（改为 `json.dumps`）；
  - F-S6-P059-3（P3）: **A6 红→绿缺红态实证** → **复审补证**：临时回滚 G4（旧 `1.002` 口径）→ 对拍 **2 failed**（1004 档次日路径成交、与队列不对称）；恢复后文件哈希一致（`434B8F16…`）→ 60 passed，红→绿闭环完成；
  - F-S6-P059-4（P3）: `assert_target_deviation` 已定义未接线 → **登记** + §6 补注；
  - F-S6-P059-5（P3）: trace `_reject_reason` BUY 兜底死代码（L261-263 两分支同值）→ **登记**；
  - F-S6-P059-6（P3）: `close_bucket` 幂等合并不彻底（末日二次调用重复追加 retry/rejected 条目；断言为集合语义不受影响）→ **登记**；
  - F-S6-P059-7（P3）: §12 I1「双跑全等」未单列测试 → **已回写** §12；
  - F-S6-P059-8（P3）: §3.1/DD1「场景不重复实现账目恒等」与 `_assert_cash_identity` 逐桶复核不符（增强而非矛盾）→ **已回写** §3.1。
- **复审结论**: **PASS**（0 P1 / 1 P2 / 7 P3）——唯一 P2 复审中修复并重验；红态证据补齐；7 项 P3 = 2 修复 + 3 登记 + 2 回写。**Step 7（CHECKLIST）可开工**。
- **提交状态**: 全部改动仍在工作区（未 commit/push，等用户明确授权）。

#### 3.53.8 Step 7 验收清单（2026-11-19，DeepSeek-V4.1-Flash）

- **产出**: [CHECKLIST_p059_data_validation.md](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p059_data_validation.md)（**61 项**，六组）
- **分组与计数（RULE-2）**: A 组 DoD **12**（DESIGN §15 A1-A12 逐项对齐）+ B 组任务交付 **9**（T1-T9）+ C 组不变式 **13**（§12 I1-I13）+ D 组场景逐条 **17**（S01-S14 + E01-E03，每行含手算闭式关键值）+ E 组门禁 **7**（pytest 906 / golden 18 / collect 60 / black 146·215 / mypy 110 / AST 22 / uv 0）+ F 组提交与文档 **3**（D8/D9 类，`[待 Step 10]`）= **61**。
- **零预填机械核对（RULE-1）**: 逐行扫描 `^\| [A-F]\d+ \|` → 项目行 **61**；`[待 Step 9]` **58**、`[待 Step 10]` **3**、`✅` **0**、`❌` **0**（58 + 3 = 61，无预填）。
- **表头基线与目标读数（Step 7 允许的声明层，非验收结论）**:
  - 基线 @`5f85363`（P-047 关闭）: pytest 846 / golden 18 / mypy 109 / black 137·205 / `tests/*.py` 95 / AST 22 / uv 0；
  - 目标: pytest **906** / golden **18（零重录）** / mypy **110** / black **146·215** / `tests/*.py` **104** / AST **22（不变）** / uv **0**。
- **R3 门禁实测（Step 7 时点，仅作目标值的物理基础）**: `tests/*.py` **104**、`black --check core tests` **146 unchanged**、`black --check .` **215 unchanged**、AST `except Exception` core 外生产面 **22**（agents 11 / filter 5 / scripts 2 / batch_backtest 2 / strategy_evaluation 1 / cli 1）、core 内 **29** —— 与目标读数一致，本批零新增。
- **口径锚点（写入 §8 交接）**: 整手公式按**订单创建日价**（S05 反例）；G4 1010 档「买入后现金 4.00 ≠ 期末 997.00」（末日强平）；`assert_target_deviation` **不接线**（F-S6-P059-4）；I1 为「闭式期望逐日全等」而非独立双跑（F-S6-P059-7）。
- **发现**: 无新增（Step 7 为声明层产出；Step 6 的 8 项已全部处置/登记）。
- **下一步**: Step 8 文档一致性 Review。

#### 3.53.9 Step 8 一致性复审（2026-11-19，GLM-5.3-Flash，RULE-5）

- **复审者/环境**: GLM-5.3-Flash（≠ 作者 DeepSeek-V4.1-Flash）；对象 = RESEARCH / DESIGN / CHECKLIST / PROGRESS 四文档 + 实现文件交叉核对；实施记录载体 = §3.53.6（本批无独立 IMPL 文档，DESIGN §3.2 DD2 已声明扁平布局）。全文见 [DESIGN §17.3](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p059_data_validation.md)。
- **SPEC Step 8 清单 7 项**: 时序 ✓ / 派生需求登记 ✓（F-S5/F-S6 共 16 项均已单独登记）/ RESEARCH→DESIGN 使用 ✓ / DESIGN↔实施对应 ✓ / 实施↔CHECKLIST 覆盖 ✓ / 文档矛盾 ⚠️→修复 / 术语一致 ✓。
- **机械矩阵（R/D/C/P 命中数）**: `906`=0/1/7/7；`110`=0/2/2/3；`17 条`=0/1/3/9；`61 项`=0/0/1/1；`--dump`=1/0/0/0；`I1-I12`=2/0/0/1 vs `I1-I13`=0/0/3/1；UPGRADE_MASTER_PLAN 增量 = P-059 注册行 + 关键路径，与 RESEARCH 执行序一致。
- **发现 4 项（0 P1 / 1 P2 / 3 P3）**（F-S8-P059-1..4）:
  - **F-S8-P059-1（P2）**: **场景 `gaps` 元组与 DESIGN §8「覆盖」列系统性不一致**（17 条中 13 条不一致，如 S11 脏数据挂 G18/BZ16 应为 BZ1/G10、E01 舍入挂 G17 应为 G6）——可追溯链断裂；`gaps` 无断言消费故测试全绿未暴露 → **双侧订正**：`_scenarios_cases.py` 17 处 `gaps` 按 §8 重写 + §8.1 三行回写（S01 删 BZ7/G4 笔误、S05 删 BZ11、S12 随 F-S5-P059-2 改写为全停牌改挂 BZ14/G9）；修复后 **60 passed** / black clean，无行为影响；
  - F-S8-P059-2（P3）: RESEARCH S7 字段清单与 §4.3 十键聚合差异未声明 → §4.3 补注（语义等价）；
  - F-S8-P059-3（P3）: S11 收窄 backtest-only + B5 `--dump`→`--json`/`--day` 未声明 → §7.1 / §3.2 补注；
  - F-S8-P059-4（P3）: RESEARCH §8 I1-I12 与 DESIGN §12 I1-I13 **同号不同义**（I2/I7/I13；P-047 O-S8-P047-1 同型）→ §12 + CHECKLIST §8.3 补注，C 组锚定 DESIGN 口径。
- **复审结论**: **PASS**（0 P1 / 1 P2 / 3 P3）——唯一 P2 双侧订正并复验；3 项 P3 全部回写为显式声明。**Step 9（CHECKLIST 回填）可开工**。
- **提交状态**: 全部改动仍在工作区（未 commit/push，等用户明确授权）。

#### 3.53.10 Step 9 验收（2026-11-19，DeepSeek-V4.1-Flash）

- **产出**: [CHECKLIST §9 验收小结](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p059_data_validation.md) 回填 **58/58**（F 组 3 项留 `[待 Step 10]`）。
- **回填机械核对（RULE-1 / RULE-2）**: 逐行扫描 `^\| [A-F]\d+ \|` → 项目行 **61**；`✅` **58**、`[待 Step 10]` **3**、`[待 Step 9]` **0**、`❌` **0**（58 + 3 = 61）。
- **门禁实测（全部本步骤复跑）**:

| 门禁 | 实测 | 目标 | 判定 |
|------|------|------|------|
| pytest 全量 | **906 passed**, 239 warnings, 100.28s | 906 | ✅ |
| `-k golden` | **18 passed / 888 deselected**, 13.99s | 18 / 888 | ✅ |
| 用例收集 | **39 + 16 + 5 = 60** | 60 | ✅ |
| black | **146**（core tests）/ **215**（全仓）unchanged, 0 reformatted | 146·215 | ✅ |
| mypy（CI 命令） | **110 source files, 0 issue** | 110 | ✅ |
| AST `except Exception` | core 外 **22** / core **29** / 全扫 **55** | 22·29 不变 | ✅ |
| `tests/*.py` | **104** | 104 | ✅ |
| `uv lock --check` | exit **0**（Resolved 148 packages） | exit 0 | ✅ |
| diff 范围 | `core/engine_v2.py` **+8/−1**；`filter/limit_rules.py` **+6/−3**（docstring） | A12 | ✅ |
| CLI 五命令 | `--list` / `--scenario` / `--day` / `--json` / `--boundaries` 全 exit 0 | 5/5 | ✅ |
| golden 目录 | `git status tests/golden/` 空输出 | 零改动 | ✅ |

- **发现 2 项（均 P3）**:
  - **F-S9-P059-1**: CHECKLIST F3 预写的 PROGRESS 章节号错位（§3.53.8/§3.53.9 → 实为 Step 7/8）→ 订正为 §3.53.6-§3.53.11（Step 5-10），并按实际序号登记本节；
  - **F-S9-P059-2**: A6 红态不在 Step 9 重复破坏性验证，沿用 Step 6 §17.2.4-F-S6-P059-3 实证（旧口径 2 failed → 恢复全绿 + 文件哈希一致）。
- **结论**: **58 ✅ / 3 `[待 Step 10]` / 0 ❌**，全部门禁达标，**准予进入 Step 10 终审**。
- **提交状态**: 全部改动仍在工作区（**17 文件**：4 已跟踪改动 + 13 新增；未 commit/push，等用户明确授权）。

#### 3.53.11 Step 10 终审（2026-11-19，GLM-5.3-Flash）

- **终审身份**: GLM-5.3-Flash（与作者 DeepSeek-V4.1-Flash 异构成立，RULE-5；**U-P059-6 于此闭合**）。
- **门禁独立复跑**（不采信 Step 9 自报）: pytest **906 passed**（102.18s）/ golden **18**（888 deselected）/ collect **60**（39+16+5）/ black **146·215** unchanged / mypy **110 files 0 issue** / AST **22·29** 不变 / `tests/*.py` **104** / `uv lock --check` exit **0** / 工作区 **17 文件**（4 M + 13 ??）——与 Step 9 自报逐项一致。
- **锚点核对**: CHECKLIST 3 项 `[待 Step 10]` + §10 占位、DESIGN §17.4 占位、`verify_scenario.py` L45 `asdict` 修复、S11 `gaps=("BZ1","G10")` —— 全部在位；CHANGELOG 惯例判定需 Added 条目（P-011..P-047 全覆盖惯例）。
- **D8 提交**（用户 AskUserQuestion 明确授权「授权，执行 D8+D9」后执行）: commit **`4eed0fa`** `feat(P-059): 数据校验与边界场景库（17 场景 + 逐日 trace + 10 断言原语 + G4 修复）`，**17 files +3823/−7**；push `5f85363..4eed0fa`；CI run **44385648682** **四 job 全绿**（lock-check 8s / test 3.10 2m2s / 3.11 2m38s / 3.12 2m19s）。
- **D9 关闭回填**: [CHECKLIST F1/F2/F3 ✅ + §10 终审小结](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p059_data_validation.md)（**61/61 ✅ / 0 ❌**）；[DESIGN §17.4 终审](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p059_data_validation.md)（PASS / 0 新发现）；本节；CHANGELOG P-059 Added 条目；关闭提交 `docs(P-059)` + push + CI 复验。
- **终审结论**: **PASS（0 新发现）**，**批次 P-059 关闭**。遗留登记项 F-S6-P059-4 / -5 / -6 随台账跟踪，不在本批。

---

### 3.54 P-048 风险 overlay（risk overlay / F1 决策闭环）

#### 3.54.1 立项到 Step 8 摘要（2026-11-19）

- **触发**: 用户裁决三个歧义——①overlay 在 optimizer 之前还是之后；②与既有 `DrawdownGuard` 的关系；③「>12% 转防御」的动作定义（多方案 + 策略基类 + 先易后难 + 预留接口）。
- **架构裁决（RESEARCH §3）**: **三层**——`RiskModel(pre, Σ) → Optimizer(in, 横截面约束) → RiskOverlay(post, 组合级缩放)`；决定性依据 `σ_p=sqrt(wᵀΣw)` 需 `w`，optimizer 之前无权重对象。顺序不可交换（先约束后缩放保持比例；先缩放后约束需重归一，破坏 vol target）。
- **6 个未决项 U-P048-1..6 全部闭合**（RESEARCH §10）；`b_min=0` 强度为「中」。
- **判档**: T1（新增纯函数模块 + 测试；生产面仅 opt-in 接线）。
- **复审链（全部异构 GLM-5.3-Flash，RULE-5）**: Step 2（2 P2 + 5 P3）/ Step 4（1 P2 + 5 P3）/ Step 6（1 P2 + 4 P3）/ **Step 8（2 P2 + 7 P3 + 1 INFO）**——四次全部 PASS（带修正项），**0 方向性推翻**，修正 100% 吸收。
- **Step 8 关键更正**: `-k p059` 基线实测 **60**（非三文档记录的 39——39 系 P-059 B8 单模块 collect 误升格）；CHECKLIST 计数链补登 T4 三例。
- **产出**: [RESEARCH](file:///f:/Coding/Factor_Trading_v3.0/docs/RESEARCH_p048_risk_overlay.md) / [DESIGN](file:///f:/Coding/Factor_Trading_v3.0/docs/DESIGN_p048_risk_overlay.md) / [IMPL](file:///f:/Coding/Factor_Trading_v3.0/docs/IMPL_p048_risk_overlay.md) / [CHECKLIST](file:///f:/Coding/Factor_Trading_v3.0/docs/CHECKLIST_p048_risk_overlay.md)（40 项，零预填）。

#### 3.54.2 Step 5 代码落盘与门禁（2026-11-19）

- **新源**: `core/risk_overlay.py`（254 行，11 导出符号）——`RiskOverlayConfig`（8 字段 + 4 校验）/ `DeRiskContext` / `DeRiskPlan`（含 `weights` 预留通道）/ `IDefensivePolicy`（无状态协议）/ 4 实现 + 2 预留（`sector_rotation` / `hedge_overlay` → `CapabilityError`）/ `DEFENSIVE_POLICIES` 6 键 / `OVERLAY_CAPABILITIES` 2 键 / `compute_drawdown` / `apply_overlay`。
- **生产接线（6 锚点）**: `core/config.py` +`risk_overlay` 字段（TYPE_CHECKING 导入）；engine `set_signal` +`external_max_weight`；weights 分支补 `returns_data=None`；`optimize` 后 / `build_target_positions` 前调用 overlay（cov 用 `returns_data.columns` 对齐 + `np.atleast_2d`）；`_nav_history` 常驻空 list + **仅 L512 后条件 append**。
- **场景**: S15（L2，6 日路径，DD 腿端到端）→ `SCENARIOS` 18 条；builder 新增 dict→`RiskOverlayConfig` 转换。
- **实施发现 6 项（IMPL §14）**:
  - **F-S5-P048-1（P2）**: S15 手算漏 `value_buffer=0.985` → 应为 **5400 股（卖 4400）**而非 5500/4300（跨整手边界，按初稿必红）；已实证订正。
  - **F-S5-P048-2（P3）**: 5 日路径触发「同单既 filled 又 dropped」（末日清仓挂单 + 强平双写，F-S6-P059-6 连带）→ 改 6 日，末日持仓归零。
  - **F-S5-P048-3（P3）**: 计数偏差 → 总量 929→**932**、`-k p059` 61→**63**（S15 参与 3 处参数化）、纯函数 15→16（补 I6 专测）。
  - **F-S5-P048-4（P3）**: 场景计数存在第二处硬编码（`test_registry_contract`）+ 3 处注释 → 同步 18。
  - **F-S5-P048-5（P3）**: 测试名含 `golden` 使 `-k golden` 变 19 → 重命名 `test_default_none_keeps_baseline`，恢复 18。
  - **F-S5-P048-6（P3 环境）**: `.venv` 缺 black/mypy/pip → `uv pip install "black~=26.0" "mypy~=2.4.1"`（实得 26.10.1 / 2.4.1），未改 `pyproject.toml` / `uv.lock`。
- **门禁实测（venv + `MPLBACKEND=Agg`）**: pytest **932 passed** / `-k golden` **18**（零重录）/ `-k p059` **63** / mypy **111 files 0 issue** / black **149·218**（0 reformatted）/ AST **22 不变** / `uv lock --check` exit **0** / `tests/*.py` **106**。
- **状态**: 代码与文档在工作区，**未 commit/push**（等用户明确授权）；下一步 Step 9 验收回填。

#### 3.54.3 Step 9 验收回填（2026-11-19，GLM-5.3-Flash，异构于 Step 5 落码）

- **零预填核验**: 回填前实测列 **39×`[待 Step 9]` + 1×`[待 Step 10]`** 机械核验通过（✅ 仅出现于规则文本 L6/L80/L108）。
- **门禁八项全命中**（venv 解释器 + `MPLBACKEND=Agg`）: pytest **932 passed, 219 warnings in 121.75s** / `-k golden` **18 passed, 914 deselected**（零重录，`tests/golden/` 零触碰）/ `-k p059` collect **63/932** / mypy **111 files 0** / black **149·218** unchanged / AST core 外 **22**、core **29**（双口径）/ `uv lock --check` exit 0 / `tests/*.py` **106**。
- **回填结果**: [CHECKLIST_p048](CHECKLIST_p048_risk_overlay.md) A12 + B11 + C7 + D9 = **39 项全 `✅ + 证据`**，D10 留 Step 10；新增 §8 Step 9 验收小结节（门禁对照表 + 发现 + 结论）。
- **发现 F-S9-P048-1（P3，已修）**: D6 要求 `risk_overlay.py` 内 `try/except 0` 且 `# type: ignore 0`，初测 1/1（`resolve_policy` EAFP + 裸 `type` 值类型）；LBYL 改写（值类型 `Callable[[RiskOverlayConfig], IDefensivePolicy]` + `.get` 判 None）后复测 0/0，p048 两模块 **23 passed** / mypy **111 files 0** / black **149 unchanged**，零行为变更。登记 [IMPL §14](IMPL_p048_risk_overlay.md) / [DESIGN §16.2](DESIGN_p048_risk_overlay.md)。
- **状态**: 工作区 **未 commit/push**；下一步 **Step 10 异构终审 + 授权提交 + CI 四 job**。

#### 3.54.4 Step 10 终审 + 提交 + CI（2026-11-20，**批次关闭**）

- **异构终审（Qwen3.8-Max，与作者 DeepSeek-V4.1-Flash / Step 9 回填者 GLM-5.3-Flash 均异构）**: 八条门禁 **E1 全量重放**（不采信 Step 9 读数）全部命中——pytest **932 passed, 219 warnings in 103.78s** / golden **18 passed, 914 deselected** / p059 collect **63/932** / mypy **111 files 0** / black **149·218** / AST core 外 **22** 且 risk_overlay `ast.Try`=0、`type: ignore`=0 / `uv lock --check` exit 0 / `tests/*.py` **106**；静态核验 F-S9-P048-1 修正码逐行成立、engine_v2 **六锚点**在位、S15 计数双写、四文档无 929 目标残留、改动面 14 文件与 D8 白名单吻合。
- **终审发现 F-S10-P048-1（P3，已当场吸收）**: CHECKLIST A2 证据区间 `L72-L91` 漏 RiskOverlayConfig（L46），实质断言为真但区间不完整 → 订正为 **L46-L91** 并逐项列出三处。判定 **PASS（0 方向性推翻、0 P1/P2）**，记录 [DESIGN §18.4](DESIGN_p048_risk_overlay.md)。
- **提交**: `c12497c`（`feat(P-048)`，**14 files changed, 3147 insertions(+), 9 deletions(-)**；新建 7 / 改 7），push `73f9807..c12497c`。提交信息首稿因 PowerShell 5.1 `Set-Content -Encoding UTF8` 注入 BOM，经 `--amend` + `[IO.File]::WriteAllText(..., UTF8Encoding($false))` 修正（push 前完成，未污染远端历史）。
- **CI**: run **`44558140801`**（headSha `c12497c`）**四 job 全 success**——`lock-check` 10s / `test (3.10)` 2m18s / `test (3.11)` 3m55s / `test (3.12)` 3m04s；`gh run view --log-failed` 空。唯一 annotation 为 GitHub 平台级 `actions/checkout@v4` Node.js 20 弃用提示，与本批无关。
- **批次关闭**: [CHECKLIST_p048](CHECKLIST_p048_risk_overlay.md) **40/40 ✅**（A12 + B11 + C7 + D10）；CHANGELOG `[Unreleased] Added` 已补 P-048 条目（关闭回填提交）。

---

## 4. 审查记录

### 4.1 独立 pass（2026-11-04）

- **执行时点**: 正文、`docs/DEVLOG.md`、`CHANGELOG.md`、`docs/SPEC_STANDARD.md` 完稿后单独执行；未与正文同一次写入
- **审查者**: 单 Agent 自查（单视角）（RULE-4）；本批未引入第二会话或异构基座
- **审查方式**: 重新运行台账中的 E1 命令 + 读回文件核对，不依赖正文自报

**发现 4 项（均已修复）**:

1. §1.1 工作区状态未注明时点，落档后工作区已因本批文档产生修改；已改为“工作区（落档前）”。
2. P-001 将 `core/engine.py` 表述为“公共模块”，删除对象与迁移范围不够精确；已改为“删除 `core/engine.py` 并迁移 `tests/`、`examples/`”。
3. P-006 的 E3 行号证据未绑定 commit hash，不满足 RULE-6 对 E3 的约束；已补 `@1058cbb`。
4. 开发日志源指针使用绝对 Windows 路径的 Markdown 链接，存在断链风险；已改为行内代码。

**复核结果**:

| 断言 | 复核命令 | 结果 |
|------|----------|------|
| HEAD 与分支状态 | `git rev-parse HEAD`、`git branch -vv` | 与 §1.1 一致 |
| V1 引用清单 | `git grep -l "from core\.engine import" -- "*.py"` | 11 个文件命中，其中 `core/__init__.py` 为注释；实际导入 10 个（6 examples + 4 tests） |
| ADR-016 悬空 | `git grep -n "ADR-016"`；`Select-String docs/DECISIONS.md '^## ADR-01[3-6]'` | 代码 3 处引用；DECISIONS 仅 ADR-013 及以前 |
| config_v2 无冻结标注 | `git grep -n "冻结\|frozen\|TD-2" -- core/config_v2.py` | 空输出 |
| 无 DuckDB 依赖 | `git grep -n "import duckdb" -- "*.py"` | 空输出 |
| 测试证据 | 读回两份 pytest 日志并复核 SHA256 | 默认后端 `1 failed, 502 passed`；Agg `503 passed`，哈希一致 |
| black 基线 | `python -m black --check core tests` | `75 files would be reformatted, 4 unchanged`（当时读数；本批复核为 `75/5`，见 §4.4） |

**结论**: 无 P1/P2 阻断项；台账可进入使用状态。残余风险见 §2 U-001~U-003、U-005~U-006（U-004 已于本批关闭）。

### 4.2 独立 pass：搜索锚点 + 方案对比矩阵（2026-11-04）

- **执行时点**: §十一 与 §11.8 正文、阶段模板与 Review 行、三份开发日志完稿后单独执行；未与正文同一次写入（RULE-1）
- **审查者**: 单 Agent 自查（单视角）（RULE-4）
- **审查方式**: 逐条对照外部 `DECISION_MATRIX_TEMPLATE.md` v1.0 L18-L42、L52-L73 与 `SPEC_PROCESS.md` L431-L467（均 @ `bf83e48`），并重新运行 E1 命令

**发现并修复**:

| 批 | 发现 | 修复 |
|----|------|------|
| 搜索锚点（DEV-LOG-002） | 4 项：issue 等级分类、Step 5 工具数量、Step 9 锚点等级、“不懂不要乱写”释义 | 均已回写 §11.3 / §11.4 / §11.5 / §11.7 |
| 方案对比（DEV-LOG-003） | 6 项：维度命名、时间口径缺失、Type-1/2 判定未落规则、证据等级取值域、收敛出口空态、悬空引用 | 均已回写 §11.8.2 / §11.8.3 / §11.8.4，并创建 DEV-LOG-003 |

**复核结果**:

| 断言 | 复核命令 | 结果 |
|------|----------|------|
| 七维与外部模板逐行同构 | 读回模板 L34-L42 与 §11.8.2 | 七行一一对应 |
| 启用判据 / 收敛出口 / 反模式同构 | 模板 L18-L26、L52-L64、L75-L78 | 结构一致；本仓另有增补（时间口径、被拒代价） |
| 阶段接入 | `Grep "11\.8" docs/SPEC_STANDARD.md` | Phase 0 §3、Phase 0/1 Review、Design §2A 四处命中 |
| 外部仓只读 | `git -C F:\Spec_Workflow status --short` | 空输出 |
| 全量回归 | `MPLBACKEND=Agg` + Python312 `pytest tests` | `503 passed`，日志 SHA256 `71F014D4…` |
| 解释器漂移 | `Get-Command python` + pytest 收集日志 | 默认 `python` = Anaconda 3.13.5 缺 `cvxpy`（interrupted 2 errors）；已登记 U-005 |

**结论**: 无 P1/P2 阻断项；本批 done。残余风险见 §2 U-001~U-005。

### 4.3 独立 pass：Spec_Runner 接入（T1，2026-11-04）

- **执行时点**: 四文档、实现、门禁链与回写完成后单独执行；未与实现同一次写入（RULE-1）
- **审查者**: 单 Agent 自查（单视角）（RULE-4）
- **审查方式**: 重跑 E1 命令 + 读回四文档 + 对照官方模板 diff

**8 道 Review 证据点**：

| # | 门 | 证据 |
|---|----|------|
| 1 | Step 2 调研 Review | RESEARCH §6 来源验证表（5 个 T1 + 8 条 E1） |
| 2 | Step 3 设计决策表自检 | DESIGN §8 四项决策 + 被拒代价 |
| 3 | Step 4 设计 Review | DESIGN §9 六项检查 + 2 项修复 |
| 4 | Step 5 实施规划自检 | IMPL §1 任务分解 + §2.5 测试策略 |
| 5 | Step 6 实施 Review | IMPL §3 六项检查 + 2 项修复 |
| 6 | Step 7 验收清单 DoR/DoD | CHECKLIST §1-§7 全项 |
| 7 | Step 8 一致性 Review | CHECKLIST §9 四对文档核对 |
| 8 | Step 9 TDD + Step 10 ADD | CHECKLIST §10 红→绿 + §7 四阶段 |

**发现并修复**：

| ID | 级别 | 发现 | 处理 |
|----|------|------|------|
| F-1 | P3 | black 报告写 stderr，runner 只捕获 stdout，首轮 `stdout_tail` 为空 | 门禁命令追加 `2>&1`；重跑 seq 2 捕获基线 |
| F-2 | P3 | 项目 black 会重排上游模板编排代码，与“配置区以外逐行一致”冲突 | adapter 保持模板原格式；仅新增测试文件 black；偏离记录于 CHECKLIST §6 |
| F-3 | P3 | `mypy core` 在含点目录名下属无效包名 | 使用 `--explicit-package-bases`；基线 168 errors 登记 P-007/U-006 |

**复核结果**：

| 断言 | 复核命令 | 结果 |
|------|----------|------|
| 配置区以外零改动 | `git diff --no-index <模板> scripts\spec_runner_adapter.py` | 仅 `PREFIX` 与 `GATES`（含 `_PY312`）差异 |
| 四门禁 verdict | 4 次 `adapter gate` | pass / pass / fail(1) / fail(1) |
| 事件流可重放 | `adapter replay --session factorv3-probe-20261104`、`...black-check...` | 1 行 OK；2 行 OK |
| 全量回归 | `MPLBACKEND=Agg` + Python312 `pytest tests` | `509 passed, 82 warnings in 20.02s`；日志 SHA256 `D262199F…` |
| 新增文件质量 | `py_compile`、`black --check tests/...` | exit 0；`1 file would be left unchanged` |
| 无残留标记 | `Select-String "TODO\|FIXME"` 两个新文件 | 空输出 |
| 外部执行器状态 | `git -C F:\Spec_Runner log --oneline -6` | 5 条 `factorv3` gate 自动提交（设计内行为）；工作区干净 |

**结论**: 0 个 P1/P2；3 个 P3 已处理；本批 done。残余技术债见 §2 U-006 与 §1.4 P-007。

### 4.4 独立 pass：P0 台账校正（T3，2026-11-04）

- **执行时点**: 文档与视图完稿后单独执行（RULE-1）
- **审查者**: 单 Agent 自查（单视角）（RULE-4）
- **审查方式**: 重跑 E1 命令 + 读回 `PROGRESS.md` / `CHECKLIST_spec_runner_integration.md`

**发现并修复（3 项，均已回写）**：

| ID | 发现 | 处理 |
|----|------|------|
| P0-1 | 默认后端不止 1 个 fail，另有 3 个 Tk setup error（strict_validation test_12/13/14） | §1.2 如实记录 `1 failed + 3 errors`，U-001 仍按 Tk 根因 |
| P0-2 | 解释器口径备注仍写“恢复 503 passed” | 改为 509，并指向当前测试表 |
| P0-3 | §1.5 标题仍写“未提交”，与实际 `400394e`/`df652f9` 不符 | 改为“本批新增（2026-11-04）”，逐行补 commit |

**复核结果**：

| 断言 | 复核命令 | 结果 |
|------|----------|------|
| HEAD / origin/master | `git rev-parse HEAD origin/master` | 均为 `df652f9e3595…` |
| Agg 全量回归 | T3 session `step-verify` | `509 passed, 82 warnings in 19.88s` |
| 默认后端读数 | `%TEMP%\pytest_default_backend_p0_20261104.log` | `1 failed, 505 passed, 3 errors`，均 Tk |
| black 基线 | 门禁 session `factorv3-black-check-20261104` seq 2 | `75 files would be reformatted, 5 unchanged` |
| U-004 关闭 | 读回 §2 关闭说明 + `SPEC_STANDARD.md` 头部 | 判据达成 |
| CHECKLIST E3 | `CHECKLIST_spec_runner_integration.md` §8 | `E3 @df652f9` 已落 |
| 5 步 session | `replay --session factorv3-p0-ledger-fix-20261104` | `5 rows OK`，5 个 gate 全 pass |
| 改动范围 | `git status --short` | 仅 4 个文档（PROGRESS/CHECKLIST/DEVLOG/CHANGELOG） |

**结论**: 0 个 P1/P2；T3 证据链完整；本批 done。

### 3.55 P-046 组合优化扩展（portfolio optimization / F2）

#### 3.55.1 Step 1 调研 + 1.5 外部证据 + Step 0 裁决 + Step 2 异构复审（2026-11-20）

- **产物**: [RESEARCH_p046_portfolio_optimization.md](RESEARCH_p046_portfolio_optimization.md)（§14 外部证据 14 条 A/B/C 分级；§15 U-P046-1 验收标准 27 条；§16 Step 2 复审报告）。**未提交**（未获授权），为唯一未跟踪文件。
- **关键缺口（E2 探针实证）**: G-P046-1 `_apply_constraints` clip 后归一化推翻上限（5×0.20 vs max=0.10 输出超限 100%）；G-P046-3 默认 `ledoit_wolf` 恒等 no-op（实测 kappa=−0.879584→α=0，max|LW−S|=0.0；自研 π/ρ/γ 三重错配，对照 LW 2003 *JEF* / LW 2004 *JMVA* 一手全文与 sklearn 1.9.0 源码）；5 处 `target_count=2` 测试未设 `max_weight`（命中 U1-A）。
- **Step 0 裁决**（用户「按建议执行」）: U-P046-1 = U1-A→B2 / U1-B→B1 / U1-C→既有 / U1-D→B1（tolerance 1e-12，诊断字段 infeasible_kind/n/max_weight/min_weight/cash_residual，engine 区分 config_raise/numeric_skip）；U-P046-2 = C1（sklearn `LedoitWolf`）+ C3（`estimate_cov` 统一入口）；U-P046-3 = i（engine 统一注入 Σ）。连带：U-P046-9/13 消解、U-P046-10 不加开关、U-P046-12（HRP 无一手原文）限定 P-046b 前裁决。
- **Step 2 异构复审**（GLM-5.3-Flash，RULE-5）: **PASS 附 3 项 DESIGN 前置**——R-P046-1（AC-C-01「逐位相同」与 C1 输出变化冲突，须改述快照基线）/ R-P046-2（AC 要求结构化诊断但 `optimize` 返回 Series 无载体）/ R-P046-3（cvxpy 路径 B2 语义依赖「回退等权全超限」巧合，预检须前置）；另 M/L 记录 6 项（含正面核验：B2 的 Σw<1 与 target_positions 契约兼容，残差自然留现金）。8 项独立核验全过、探针复跑逐位一致、无幻觉。
- **Step 3 DESIGN**（作者基座 DeepSeek-V4.1-Flash，2026-11-20）: [DESIGN_p046](DESIGN_p046_portfolio_optimization.md)。三道 B 级题落定——**R-P046-1** → AC-C-01 拆 01a（sample 口径与 legacy 双跑逐位相同）/01b（golden 18 零重录）/01c（与 sklearn `LedoitWolf` 对拍 + 2×2 闭式）；**R-P046-2** → 新增 `OptimizationResult` + `optimize_with_diagnostics`，`optimize` 降为薄包装（零破坏、免 `Union` 返回）；**R-P046-3** → 可行性预检前置到「选股后、求解前」，四 method 统一分支，删除 cvxpy「infeasible→回退等权」。作者回填完成：§5.2 取代标注、AC-C-01 改述、AC-B1-01 改 `sum_max/sum_min`、AC-B2-07/08 增补、§15.7-2 双向不一致。设计要点：U1-A 下 min_var/mvo 唯一解为各 `m`（代数证明，新增 AC-B2-08）；投影用二分缩放；U1-B 用 `InfeasibleConstraintError`；死配置字段本批不删（避免 API 破坏）。
- **Step 4 设计复审**（GLM-5.3-Flash 异构，§17）: **有条件通过**。三答代码前提全核实（`IOptimizer` Protocol 兼容、min_var 回退分支确认、golden 用 `math.isclose`）；探针实证 cvxpy 1.9.1 默认 OSQP 边界违反 ≤6e-21、`\|sum−1\|` ≤2.2e-16、`sum(1/n)` 漂移 ≤2.8e-17 → AC-C-01a/01b/01c 容差组合可行。**3 项通过条件**（作者 Step 5 前回填 DESIGN）：F-D-1 影响面遗漏（strategy.py L167/L216 + IOptimizer Protocol 未登记，U1-B 异常将首次穿透 strategy 路径）；F-D-2 min_var/mvo 可行路径须明示「返回 solver 原始输出、不加后处理」+ 近奇异用例；F-D-3 `_scale_to_budget` 短路条件须写入 §4.2。另 LOW/INFO 4 项（U1-B 告警聚合、R4 扩及 overlay、n 口径固化、test_p026 record 断言复核）。
- **Step 5 前置**（作者基座，2026-11-20）: [IMPL_p046](IMPL_p046_portfolio_optimization.md)（实施规格，代码未动）。已回填 Step 4 三项通过条件——F-D-1（`strategy.py` L167/L216 + `IOptimizer` Protocol 登记、`optimize` 签名冻结）、F-D-2（可行分支返回 solver 原始输出 + 近奇异用例）、F-D-3（`_scale_to_budget` 短路条件）；并新登记 **F-D-8**（`MeanVarianceOptimizer` 在 `returns is not None` 时**丢弃**注入 Σ，L286-L289，选项 i 必改）。IMPL 拆分 T1-T7（类型层 / `estimate_cov` / 投影 / 四优化器 / config 校验 / engine 接线 / 测试），含代码骨架、行号锚点、逐段验收命令、回退点与 4 条偏差登记（F-D-8..11）。
- **Step 6 IMPL 复审**（GLM-5.3-Flash 异构，RESEARCH §18）: **有条件通过**。版本核验 5/5（LedoitWolf import 实测、`OPTIMAL_INACCURATE` 属性实测、requires-python ≥3.10，无虚构库）；签名核验 8 项 7 过——`apply_overlay` 已预留 `cov`/`codes` 参数、`COV_ESTIMATORS` 仅 3 处内部消费全在替换面、ERC L385 归一化确在循环外；**F-D-8 证实且比记载更严重**（MVO else 分支形状不匹配报错）。**3 项 MEDIUM**：F-E-1 `_precheck` 缺 method 实名（违 AC-B1-01）；F-E-2 diagnostics 三重缺口（`record_detail` 虚构 + `DayErrorRecord` 冻结 6 字段无 detail + `classify_day_error` 会把 `InfeasibleConstraintError` 误分类为 solver）；F-E-3 低效排除表缺失（Step 5 工具契约）。LOW/INFO 5 项（OPTIMAL_INACCURATE 语义反转、fillna(0) 措辞偏差、空集行为变化、DESIGN §5.1 reindex 措辞须反向修正、psd 重建浮点差）。
- **Step 6 回填**（作者基座，2026-11-20）: Step 6 三项 MEDIUM 全闭环——F-E-1 `_precheck` 增 `method` 实参（4 处调用点同步，MVO 显式 `"mean_variance"`）；F-E-2 diagnostics 三件套具体化（`DayErrorRecord.detail` / `record_detail(date, stage, *, category, error_type, message, retryable, **detail)` / `classify_day_error` 前置 `InfeasibleConstraintError → ("config", False)`）；F-E-3 新增 IMPL §12 低效排除表（8 条）。LOW/INFO 全登记：§8.3 增第 4/5/6 条（`OPTIMAL_INACCURATE` 语义反转、空集行为、`fillna(0)` 退化语义）、§11 增 F-E-8/9、**DESIGN §5.1 反向修正**为 `.loc` 截取 + 缺失码 KeyError + 不 fillna(0)（F-E-6）。T6 范围扩至 `diagnostics.py`。
- **Step 7 CHECKLIST**（作者基座，2026-11-20）: [CHECKLIST_p046](CHECKLIST_p046_portfolio_optimization.md)。**43 项**（A 模块契约 12 / B 测试交付 13 / C 不变式 I1-I8 共 8 / D 门禁 10）；每项含 **DoD + DoR + 证据出口**；实测列 **42 × `[待 Step 9]` + 1 × `[待 Step 10]`**（机械计数 `cells_wait9=42 / cells_wait10=1`，`✅` 仅出现在规则说明 L83/L113，实测列 0）。目标读数：pytest **973**（932+41：constraints 27 + cov 7 + engine 7）/ golden **18 零重录** / mypy **111 不变** / black **152·221** / `tests/*.py` **109** / AST core 外 **22**·core **30**。Step 7 自检 4 项：F-S7-P046-1 engine 侧 U1-A 落账覆盖缺口（→B12）、F-S7-P046-2 AC-B1-05「冒泡」与 DESIGN §6.2 口径歧义（→C6 界定 U1-D 冒泡 / U1-B 记录+跳过）、F-S7-P046-3 选项 i「Σ 只算一次」无 AC 编号（→B12 首例）、F-S7-P046-4 AC-C-09 仅适用等权（按 method 分别取证）。
- **Step 8 一致性复审**（GLM-5.3-Flash 异构，RESEARCH §19）: **PASS（修复后）**。三对对齐机械核验 6 项通过（裁决↔D-R1/R2/R3、Step 6 回填落点、B3/B4 落选标注、五构造点、零预填、ID 命名空间）；发现并**直接修复 6 处**——F-S8-1（MEDIUM）IMPL §8.1 用例清单落后 CHECKLIST 41 目标约 10 函数（constraints +6 / cov +1 / engine +3，B1-05 测试物归 engine 模块）；F-S8-2（MEDIUM）IMPL §9 门禁旧读数「932+Δ / 149·218」改终态「973 / 152·221」；F-S8-3（LOW）CHECKLIST B1 分解标签修正（C-08 计入本模块）；F-S8-4（LOW）**AC-C-10 建号**（Σ 只算一次，RESEARCH §15.3 + CHECKLIST B12 + IMPL §8.1 三处同步）；F-S8-5（LOW）AC-B1-05 口径澄清（U1-D 冒泡 / U1-B 记录+跳过）；F-S8-6（INFO）注记残留消除。修复后计数链单一来源 = CHECKLIST §5（41 = 27+7+7；973 = 932+41）。

#### 3.55.2 Step 9 验收回填（2026-11-20）

- **落码**: T1-T7 全部完成——`core/portfolio.py` 全量重写（类型层 / sklearn `LedoitWolf` 单一入口 / 二分投影 / 四优化器 `optimize_with_diagnostics`）；`core/config.py` `__post_init__` 四条校验；`core/diagnostics.py` 三件套（`detail` / `record_detail` / `InfeasibleConstraintError → config`）；`core/engine_v2.py` 单一 Σ 注入 + overlay 复用（裸 `np.cov` 删除）。**未提交**。
- **测试**: 3 个新模块 collect **55**（constraints 38 / cov 10 / engine 7；计划 41，偏移登记 **F-S9-P046-1**）；全量 **987 passed**（932+55）；golden **18 passed** 零重录。
- **门禁**: mypy **111 files 0**；black **152 · 221**（0 reformatted）；`tests/*.py` **109**；`uv lock --check` exit **0**；AST `except Exception` core **29→30**、core 外实测 **26**（基线 22 不可复现 → **F-S9-P046-2**，本批 core 外零 diff）。
- **既有测试**: 实际改 **2 处**（**F-S9-P046-3**）——`test_p031` L73 补 `max_weight=1.0`、`test_p048` vol 腿改 sklearn LW 复算（删硬编码 0.3004）；其余 3 个 `target_count=2` 构造点断言不依赖权重数值，零改动。
- **文档**: RESEARCH §20（Step 9 报告）+ §12 步骤表；DESIGN §8.3 门禁读数；IMPL §13 执行记录；CHECKLIST 42 项实测回填；PROGRESS 本节。
- **`_apply_constraints_legacy` 保留与删除条件**: 保留至 **P-046b**（BL/HRP 引入新约束面时）——当且仅当 AC-C-01a 的双跑对照被「新旧路径独立实现」快照替代、且 golden 18 与全量连续两批零漂移后，方可删除；删除前须在 CHECKLIST 新增「legacy 移除」验收项，禁止顺手删除。
- **D9 归属**: **U-P046-12**（HRP 一手原文缺失，仅阻塞 P-046b 的设计题）、**G-P046-5**（PSD 投影，本批已由 `_psd_project` 关闭）、**G-P046-6**（双口径 Σ，本批已由单一入口关闭）、**G-P046-7**（死配置，本批仅标注保留）、**G-P046-8/G-P046-9**（BL/HRP/矩阵式凯利，归 P-046b/P-046c）。
- **Step 10 异构终审 + 提交**（GLM-5.3-Flash，RESEARCH §21，2026-11-20）: **PASS（有登记）**。ADD 四阶段全过（Phase 0 Spec 门 / Phase 1 完整性 T1-T9 逐项落码 / Phase 2 忠实度 / Phase 3 必要性盲区扫描 0 项未登记派生 / Phase 4 语义意图达成）；取证矩阵 11 行（E1 门禁六连 + E2 对抗 21/21 + E3 行号 @`15f608a` + E4 双角度零发现）；发现 **P1=0 / P2=0 / P3=3 / INFO=1**——F-S10-P046-1（zero_vol message 缺失，归 P-046b）、F-S10-P046-2（estimate_cov 退化分支缺 warning）、F-S10-P046-3（codes 参数语义静默交集 vs 文档 reindex，零调用方）、F-S10-P046-4（INFO：stage 用 rebalance 正确 / DESIGN §2.3 签名块未同步）。实现原子提交 **`15f608a`**（14 files，+3263/−240）；终审文档 `0c183fe`。已推送 `b5f69a7..0c183fe`（用户授权）；CI run **44692414846** 四 job 全绿（lock-check 5s / 3.11 2m43s / 3.12 3m5s / 3.10 3m5s）——**D10 全项闭环，P-046a 批次收口**。
- **下一步**: P-046a 收口；P-046b 启动前裁决 U-P046-12（HRP 一手原文）+ 固化 AST 扫描口径（F-S9-P046-2）+ 消化 F-S10-P046-1..3。

### 3.56 台账收口（P-042..P-059 断档回补 + P-046 三行建行，T3 轻批，2026-11-20）

- **触发**: 「分析下一步任务」核出 §1.4 未完成表**编号断档**——最后编号行为 P-041（L98），P-042 起 9 个批次与全部遗留项只散落正文、未建行（同型第 **6** 次：P-020 / P-030 / P-032 / P-034 / P-035）。影响面：P-050 作为关键路径下一项**不在待办表**，P-046b 的硬前置 U-P046-12 无跟踪行。
- **回补 8 行 done**（每行取证均取自既有验收记录，无新读取数）：P-042 `84d899e`+`9f08f77` / 795 passed / CI `44135130615`；P-043 `cd65fd1` / 803 / `44248955777`；P-044 `c4281d1` / 811 / `44260469437`；P-045 `1782f8d` / 821 / golden 13→15 / `44296636231`；P-046a `15f608a`+`0c183fe`+`c6f172d` / 987 / `44692414846`；P-047 `d91ff57` / 846 / golden 15→18 / `44334432312`；P-059 `4eed0fa` / 906 / `44385648682`；P-048 `c12497c` / 932 / `44558140801`。
- **新增 7 行待办/跟踪**：P-046b（pending，硬前置 U-P046-12）/ P-046c（pending）/ P-050（pending，**P1**，关键路径下一项）/ U-P046-12（blocked，二选一）/ F-S9-P046-2（pending，AST 口径固化）/ F-S10-P046-1~3（pending，随 P-046b）/ U-P047-2（pending，已转 P-046c 单一跟踪）。
- **状态更正 1 行**：U-P031-2 `pending → done`（P-047 承接：sizing 预算法 + 队列路径最小 BUY 现金检查，golden 15 零差异）；属 P-047 关闭动作漏项（D5 要求「批次关闭须检查 U-\* 建行与状态」）。
- **门禁**: 纯文档批次（`docs/PROGRESS.md` + `CHANGELOG.md`），零代码 / 零测试变更，未重跑 pytest / mypy / black；上一门禁读数 @`c6f172d` 仍有效（987 passed / black 152·221 / mypy 111 files 0 / golden 18）。
- **明示未处理**: §1.1 / §1.2 快照仍停在 2026-11-10 终态（HEAD `6ad7678` / 635 passed），与 §1.4 最新行相差 9 批；快照刷新涉及基线重录口径（golden 7→18 / tests 71→109），留待独立批次裁决，不在本批顺手改。

### 3.57 下一步任务分析与独立复审（P-051 立项建议，2026-11-20）

- **触发**: 用户「分析下一步任务」（P-050 关闭后）；随后用户指令「将分析落档 然后启动独立复审 排除建议幻觉」。
- **分析结论（作者 DeepSeek-V4.1-Flash）**:
  1. **关键路径下一项 = P-051**（总纲 §5 L268 / 关键路径 L277：042→043→044→045/046/047→059→048→050→**051**→052→053→054→055）；四前置 P-044/045/047/050 **全部 done**（§1.4 L183/184/188/191）。
  2. **P-051 承接 6 项遗留**：`apply_sizing` 引擎/多策略接线 + 波动原语 `estimate_volatility`/`ATR`（`core/sizing.py` L53-55 `vol_lookback/atr_period/atr_k` 预留零消费，grep `estimate_volatility|def atr|insufficient_history` **0 命中**）+ `insufficient_history` 诊断（[DESIGN_p047 §R4 L319](DESIGN_p047_position_sizing.md)）+ `zero_vol` warning（F-S6-P047-2，[DESIGN_p047 L401](DESIGN_p047_position_sizing.md)）+ `SizingState` JSON round-trip（O-S8-P047-2，[DESIGN_p047 L439](DESIGN_p047_position_sizing.md)）+ `StrategyEngine` 内部重构（U-P044-3，[CHECKLIST_p044 L113/L195](CHECKLIST_p044_strategy_interface.md)）。
  3. **台账断档同型第 7 次**：§1.4 待办表缺 **9 行**——P-049 / P-051 / P-052 / P-053 / P-054 / P-055 / P-056 / P-057 / P-058（E1 `Select-String '^\| \*{0,2}(P-049|P-05[1-8])\b'` **0 命中**）；计数链衔接 §3.56（同型第 6 次）→ 本次第 7 次。
  4. **支线**：U-P046-12（HRP 一手原文二选一）阻塞 P-046b 立项（§1.4 L186/L192）；P-049 前置 P-042 已关闭 + Q5 已裁决（总纲 L266），**实际未阻塞**但不在关键路径。
  5. **三项建议（留用户裁决）**：① P-051 拆 **a（接线底座）/ b（模板库）/ c（生命周期）** 三批，先做 P-051a（模板硬依赖 vol-target/ATR，总纲 F5 L206）；② P-051 开工前先修台账 9 行断档（T3 零代码）；③ U-P046-12 二选一（取一手原文 / HRP 降级出 DoD）。
- **门禁**: 纯文档批次（仅本条目），零代码 / 零测试变更，未重跑 pytest / mypy / black；上一门禁读数 @`6fe5e08` 仍有效（1024 passed / golden 22 / mypy 112 files 0 / black 155 unchanged）。
- **独立复审（RULE-5，2026-11-20）**: 复审基座 **GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，异构成立**；专项 = 排除建议幻觉。取证重放 **7/7 命中**（上列 1-5 全部锚点逐条重验：总纲 L266/268/277 + §1.4 L183-191 + `core/sizing.py` L53-55 零消费 + DESIGN_p047 L319/401/439/481 + CHECKLIST_p044 L113/195 + 断档 E1 0 命中 + 计数链 L81→L1420→L2821）。**结论：0 P1 / 0 P2 / 1 P3 当轮修正 + 2 观察——三项建议均有 E1/E3 证据锚定，无虚构批次 / 无虚构前置 / 无虚构遗留项，幻觉排查通过**：
  - **F-S10-P051-1（P3，当轮修正）**: 原分析将波动原语归入「P-051a」；[DESIGN_p047 L319](DESIGN_p047_position_sizing.md) 原文口径为「随波动原语批次（**P-051 数据层**）落地」——两口径并存须在 P-051 RESEARCH 立项时裁决归属（接线批 vs 数据层批），本条目保留原文口径并登记差异。
  - **O-S10-P051-1（观察）**: §1.1/§1.2 快照仍停 2026-11-10 终态，§3.56 已明示未处理，本次不重复建行。
  - **O-S10-P051-2（观察）**: U-P046-12 锚点仅在 PROGRESS §1.4 L192（P-046a 产物），总纲内无此 ID；引用时须指向 PROGRESS 行（原分析引用无误）。
- **裁决与执行（用户 2026-11-20 三项指令）**:
  1. **P-051 拆批立项** → §1.4 新建 **P-051a / P-051b / P-051c** 三行（P-051a = P1 关键路径下一项，波动原语归属 F-S10-P051-1 留立项裁决）；
  2. **先花一轮修台账** → §1.4 补建断档 9 行（P-049 / P-051a-c / P-052 / P-053 / P-054 / P-055 / P-056 / P-057 / P-058，共 11 行），依据列全部锚定总纲 L264-275 实际行号（E3 复核），**同型第 7 次断档收口**；
  3. **U-P046-12 取一手原文** → 通道重试：paper-search 统一检索 0 命中 → semantic 按标题 0 → 按 `DOI:10.3905/jpm.2016.42.4.059` 触达 SSRN PDF 但 SSRN 直连超时（与 E13 一致）→ `download_with_fallback`（SSRN id 2708678 + Sci-Hub 兜底）失败（SSRN 登录墙）→ scholar-mirror 确认元数据（JPM 42(4) 59-69，OA=SSRN GREEN）→ WebSearch 定位完整镜像 `smallake.kr/wp-content/uploads/2020/04/SSRN-id2708678.pdf`（SSRN preprint **May 23, 2016 版**，摘要逐字一致）→ WebFetch 取全文（Stage 1-2 逐字命中）→ curl 落盘本地 PDF（1.8MB，31 页）+ PyMuPDF 解析 **Stage 3 公式逐字取得**（p.8-9：保序二分 `int[|L|/2]` / 簇方差 inverse-variance `diag[V]⁻¹/tr[diag[V]⁻¹]` / 拆分因子 `α=1−Ṽ⁽¹⁾/(Ṽ⁽¹⁾+Ṽ⁽²⁾)`）→ **解结完成**：[RESEARCH_p046 §14.8](RESEARCH_p046_portfolio_optimization.md) 逐字登记三细节 + §14.5/§14.6/§14.7 同步失效标注；U-P046-12 → done，**P-046b 前置清零**。
- **执行门禁**: 纯文档批次（PROGRESS / RESEARCH_p046 两文件），零代码 / 零测试变更；HRP PDF 存档于工作区外（`%TRAE%\work\p046_papers\`），不入仓。**本条目含文档变更，未提交，待用户授权。**

### 3.58 P-051a 批次关闭：策略接线底座（2026-11-21）

- **交付**：[core/volatility.py](../core/volatility.py)（新建 106 行：`TRADING_DAYS=252` / `estimate_volatility` rolling `ddof=1` + 窗口含 NaN 判废 / `atr` 标准 Wilder `TR[0]=H−L`）+ [core/config.py](../core/config.py)（TYPE_CHECKING + `sizing` 字段 L428）+ [core/engine_v2.py](../core/engine_v2.py)（`setup()` method 子集与 `min_weight>0` 两条 fail-fast + 双 vol / 短仓两处告警；`_execute_rebalance` 迁移段 + sizing 块 +102/−24）+ [tests/test_p051a_sizing_wiring.py](../tests/test_p051a_sizing_wiring.py)（B1-B16，332 行）+ 四文档（[RESEARCH](RESEARCH_p051a_sizing_wiring.md) / [DESIGN](DESIGN_p051a_sizing_wiring.md) / [IMPL](IMPL_p051a_sizing_wiring.md) / [CHECKLIST](CHECKLIST_p051a_sizing_wiring.md)）。
- **十步链 + RULE-5 异构复审**（作者 DeepSeek-V4.1-Flash / 复审 GLM-5.3-Flash 交替）：Step 2 → 0 P1 / **1 P2（F-R1 ATR seed 内部不一致 → 采标准 Wilder，B3 期望改 0.9/0.8333333/0.8222222）** + 5 P3；Step 4 → 0 P1 / **1 P2（F-D1 `min_weight>0` 裁剪层把 0 权重抬升 = 全市场建仓 → I13 `setup()` fail-fast）** + 4 P3；Step 6 → 0 P1 / 0 P2 + 5 P3（F-I1..I5 测试构造钉死值直入 CHECKLIST）；Step 8 → 一致性通过，5 P3 当场修复（**F-C3 迁移段行号 DESIGN 差一行 `try:`，照实施会语法错误**，实读裁定 L1398）。
- **读数组**：基线 @`95a6f6c` **1024 / 22 / 112 files 0 / 155 / 111 / 44** → 关闭实测 **1040 passed / golden 22 零重录 / mypy 113 files 0 / black 157 / tests 112 / core 45**；零 diff 边界（`core/sizing.py`、`core/risk_overlay.py`）逐项复核为空，engine_v2 删除行逐行核对 = 迁移段 22 行 + 旧 import。
- **实施发现 3 项**（实现本体无缺陷，均为规格偏差）：F-S9-1（B15 用例名含 "golden" 污染 `-k` 选择 → 改名回落 22）；F-S9-2（`set_signal` 明确拒绝负权重 → B10 改「短仓开关 + `max_weight=0.2` 与基线逐值相同 = sizing 整段跳过」）；F-S9-3（默认 `cov_method="ledoit_wolf"` 小样本收缩致闭式不可手算 → B7 固定 `sample` + 测试内独立重算 Σ 后 `×252`，区间断言防「漏年化被夹 1.0」）。
- **裁决落地**：**F-S10-P051-1 解结**——波动原语归**接线批**（判据三问全否：无需改数据管道 `get_adj_price` 已有 H/L/C、消费方在接线路径、core-only 纯函数），新模块 `core/volatility.py` 承接；U-P044-3 触发条件（第三处信号实现 / 策略模板库）本批未满足 → 随 P-051b（§1.4 行措辞不动）。
- **观察项**：`O-P051a-3` 建行（原语窗口含当日 vs 引擎 Σ 不含当日，P-051b 禁混用）；`O-P051a-2` 经批次零 diff 边界复核**仍 pending**（修复归后续批次）。
- **提交**：`ca459e6`（feat(P-051a)：9 files +2252/−25，`95a6f6c..ca459e6` 已推送）→ CI run **`44770811527`** **四 job 全绿**（lock-check + test 3.10/3.11/3.12，2026-11-21 复核 success）。**批次关闭。**

### 3.59 P-051b 批次关闭：策略模板库（2026-11-21）

- **交付**：`strategies/` 新包 6 文件（[base.py](../strategies/base.py)：`StrategyConfigError` + `require_history`/`equal_weight`/`scale_to_one`/`build_config`；[grid.py](../strategies/grid.py) / [trend.py](../strategies/trend.py) / [momentum.py](../strategies/momentum.py) / [mean_reversion.py](../strategies/mean_reversion.py) 四模板 + `@register_strategy` 注册 + `(config, **overrides)` 工厂；[__init__.py](../strategies/__init__.py) 集中 import 触发注册）+ [core/strategy.py](../core/strategy.py) 两处 additive（`MarketView.history` 末位可选字段 + `views_from_data(history_window)`；`history_window=0` 时逐值等价，I11 以 1040 基线全绿实证）+ `tests/` 8 文件（`_p051b_common` + 7 测试模块 **51 用例**：contract 10 / views 7 / momentum 8 / mean_reversion 7 / trend 5 / grid 7 / end_to_end 7）+ [.github/workflows/tests.yml](../.github/workflows/tests.yml) / [spec_runner_adapter.py](../scripts/spec_runner_adapter.py) mypy 口径同步加 `strategies`（S9-6）+ 七文档（RESEARCH / DESIGN / IMPL / CHECKLIST + REVIEW step2/step4/step6）。
- **十步链 + RULE-5 异构复审**（作者 DeepSeek-V4.1-Flash / 复审 GLM-5.3-Flash 交替）：Step 2 → **0 P1** + 4 P3（§17.4 五条质疑 5/5 关闭，§18 缺口闭合逐项复核无幻觉）；Step 4 → 首轮 **2 P1（F-D1/F-D2）+ 1 P2（F-D3）+ 8 P3** → 按「修复 b/c」收敛 → 4b 复验 5 项全过（0 P1 / 0 P2）；Step 6 → 首轮 **3 P1（F-I1/F-I2/F-I3）+ 3 P2（F-I4/F-I5/F-I6）+ 6 P3（F-I7..F-I12）** → 收敛复验通过；Step 8 一致性通过。
- **读数组**：基线 @`9c914df` **1040 / 22 / 113 files 0 / tests 112 / core 45** → 关闭实测 **1091 passed / golden 22 零重录 / mypy 119 files 0 / black 240（`--check .` 全仓口径，基线 226 + 14 新文件）/ tests 120 / strategies 6 / core 45**；A10 零 diff 边界（`core/sizing.py` / `engine_v2.py` / `stops.py` / `volatility.py` / `registry.py` / `tests/_golden_cases.py` / `scripts/record_golden.py` / golden 基线 22 条）`git diff` 全空。
- **预估偏差 2 项**（[CHECKLIST §7](CHECKLIST_p051b_strategy_library.md) 如实登记，均为预估口径差异非缺陷）：pytest 1088 → **1091**（E1 参数化 4 例未计入，+3）；black 170 → **240**（真实门禁为 `black --check .` 全仓，非 `core tests strategies` 局部口径）。
- **实施发现 6 项**（S9-1..S9-6，均为 IMPL 转录缺陷，当轮修复）：S9-1 **`np.sign` 负收益记 −1 票**（唯一算法缺陷，改 `(ratio>0).astype(int)`，M1 回归 {A:.5, B:.5}）；S9-2 `codes or CODES` falsy 回退；S9-3 重复注册覆盖真实工厂（改探针 id + `unregister`）；S9-4 缺 `import numpy as np`；S9-5 grid 保留显式 0 权重断言修正；S9-6 CI/本地 mypy 口径漂移（p024 守卫拦截 → 同步 GATES）。
- **裁决落地**：U-P051b-1 `MarketView.history` 末位 additive（A1）；U-P051b-6 网格基准 = 显式 `base_price` 必填（R-1 终版）；U-P051b-5 **U-P044-3 最小化**——触发条件改写为「同一账户 N 个策略并行且需共享现金/保证金」（归 P-051c），引擎内循环重构不进本批；**O-P051a-3 闭合**——模板只消费 `history`（截断 t−1）+ 禁负 shift 三条硬规则，I12 由 M7（改 t−1 变 / 改当日不变）+ V7（`history` 尾行严格等于 `dates[i−1]`）前视实证。
- **观察项**：O-P051a-2（overlay vol 腿单位口径）仍 pending（修复归后续批次）；跨批次遗留 U-P051b-8（trial ledger 独立批次）/ U-P051b-11（选择偏差机制 M1-M8）/ U-P051b-12（Fin_Agent Guru 接入 `agents/`）/ U-P051b-13（研报/KOL 仅事件因子）/ U-P051b-14（预测市场仅外生输入）/ U-P051b-15（BacktestAdapter 状态回写 → P-051c）。
- **提交**：`51b5c18`（feat(P-051b)：24 files +4679/−3，`9c914df..51b5c18` 已推送）→ CI run **`44878889635`** **四 job 全绿**（lock-check + test 3.10/3.11/3.12，2026-11-21 复核 success）。**批次关闭。**

### 3.60 P-053 Step 1 调研：交易通道网关（2026-11-21）

- **交付**：[RESEARCH_p053_trading_gateway.md](RESEARCH_p053_trading_gateway.md)（§0 六条结论 / §1 总纲 F6 能力面 + 已裁决口径 / §2 代码现状 8 条 E3 实证 / §3 外部证据 7 组 / §4 G1-G10 / §5 六方案取舍 / §6 推荐方案分层与契约草案 / §7 U-P053-1..10 + 跨批次移交 / §8 风险表 / §9 用例与门禁估算 / §10 外部来源清单 / §11 Step 2 复审输入）。**零代码变更**，工作区仅新增该文档。
- **通道变局（决定性外部事实，一手取证）**：①中证协+中基协 **2026-08-28** 发布《证券公司交易信息系统接入管理规范（试行）》——全程/穿透管理，不得为特定客户提供技术或速度便利；②**华鑫证券公告 2026-10-30 收盘后统一关闭迅投 miniQMT**；③miniQMT 属「外接」形态（本地进程生成指令、客户端仅转发，策略不在券商可穿透环境内）故受新规约束；④2026-07-06 起部分券商新开权限不再含 miniQMT。**结论：股票端本地 xtquant 常驻网关路线已被监管关闭，不得作为主通道；QMT 降级为 `TerminalBridge` 半自动（订单清单 + 人工确认回填）**。可完整自动化通道仅剩 `BrokerApiBridge`（XTP/OES，需机构户与审批）与 `CtpBridge`（期货/期权）。
- **四通道契约**：xtquant 委托状态 **48-55**（未报/待报/已报/已报待撤/部成待撤/部撤/已撤/部成）+ `cancel_order_stock_async` + `on_cancel_error`；CTP `OnRtnOrder` 私有流、`OrderRef` 唯一、登出重连后 `SessionID` 重置致 `MaxOrderRef` 可能归零、重连须**重新认证+信息上报+登录**、查询流控默认 **1 笔/秒**、返回码 `-2/-3`；XTP/OES 交易+行情+资金全覆盖需机构户；QMT 标准版/PTrade 为券商内置沙箱（Python 3.6.x）不可外接。
- **状态机与恢复锚点**：FIX 4.4 `OrdStatus`（A/0/1/2/4/8/C）终态优先 → 归一化状态机值域；**上交所 STEP 官方恢复顺序**——重连后先恢复执行报告（成交）、再对仍「已报但未确认」订单处理（建议重新申报）；本批默认**只查询 + 人工确认**（U-P053-4）。
- **幂等/账本/对账/流控锚点**：`client_order_id` 首提交前生成一次、重试复用（禁重生成）；`fill_id` 唯一约束去重；事务性 outbox（at-least-once）+ inbox 去重 → effectively-once；**JR/T 0300—2023** 对账数据接口（`scrBal` 证券余额）；差异三级 dust（<0.1% 且 <固定下限）/ missed（可回放）/ unresolved（告警+停机）；程序化交易细则 2025-07-07 施行——每秒 ≥300 笔或单日 ≥20000 笔 = 高频（外部红线，区别于 P-052 内部默认 1 笔/秒、1000 笔/日）；vnpy `BaseGateway` + `on_order/on_trade/on_position` + MainEngine/OmsEngine 作为插件化参照（不引入依赖）。
- **缺口 G1-G10**：G1 无真实适配（仅 ABC+Mock）/ G2 无幂等键（`mock_{n:06d}` 内部生成）/ G3 无归一化状态机（5 个自由字符串）/ G4 无回报驱动与崩溃恢复（ABC 仅 4 方法）/ G5 无账本 / G6 无对账 / G7 无能力门 / G8 无流控 / G9 无凭据与单写者 / G10 与 P-052 闸门无原子衔接——其中 **G1-G5、G7、G10 为 P1**。
- **推荐方案 A（语义层优先 + 适配器后置）**：`live/{channel,orders,ledger,reconcile}.py` + `live/adapters/{mock,ctp,broker_api,terminal}.py`，依赖方向 `live → core`，不 import `filter`/`services`；核心契约 `ChannelCapability`（账户层级/品种/速率/是否支持客户端单号·撤单·查询/`autonomous`/报备状态）、`ClientOrderId`、`OrderState`、`OrderRecord`、`FillRecord`、`LedgerSnapshot`、`ReconcileReport`；崩溃恢复五步（能力门自检 → 先成交回放 → 再订单状态 → 未确认只查询 → 对账告警停机）；`submit()` 必须 `SafetyGate.pre_trade_check` 放行后才触达通道，回报回写 `on_order_result` + `ledger.apply(fill)`。**本批不接真实网络**，用 `FakeTransport` + 录制帧做确定性测试（符合 D4 与「先 synthetic 后接数据」）。
- **用例与门禁估算**：6 测试文件 **≈62 例**（能力门 10 / 订单语义 14 / 账本 14 / 对账 12 / 流控恢复 8 / 端到端 4）；pytest 1214 → **≈1276**；golden **22 不变**；mypy **128 → ≈134**；black **261 → ≈267**；`tests/*.py` **132 → 138**；`live/*.py` **3 → 9**。
- **U-P053-1..11（Step 3 已全部定案，见下方 Step 3 条）**：首发完整通道 / 账本存储 / 状态机值域 / 已报未确认是否自动重发 / 对账阈值 / 单写者形态 / 半自动留痕 / 是否新增依赖 / TerminalBridge 是否本批实现 / 与 P-056 边界 / corporate_actions 与 session_calendar 数据源。跨批次移交：O-P043-2（订单/成交事件类型）、O-P043-1（`EventLogPlugin.log_*` 死 API）、U-P045-1（`entry_price` 真实均价）、P-052 D-G7（`cancel_all` 只对 Bridge）、Q11 净额撮合（→P-058）。
- **补充调研（2026-11-21，§12）**：U-P053-1/2/4 三项补外部案例锚点并收敛——**U-P053-1**：SimNow（上期技术官方）免费注册、`BrokerID=9999`、默认 `APPID=simnow_client_test`/认证码 16 个 0、程序化用户可不开终端认证、**第二套环境仅服务 CTP API 开发且不提供结算、新注册需第三交易日** → 首个真实协议连通定 **CTP（SimNow）**；XTP 需**专业投资者资质 + 测试账号审核**（官网申请、邮件发放）→ 列第二目标不进关键路径；**U-P053-2**：Freqtrade（默认 `tradesv3.sqlite`）/ Hummingbot（默认本地 SQLite 成交库）双案例 + SQLite 官方 WAL（读不阻塞写、单写者、崩溃仍 ACID）+ 本仓 `pyproject.toml` L42 已声明 `sqlalchemy` 未用 → **账本用 stdlib `sqlite3`（WAL，单写者），JSON 原子写只留 P-052 状态，零新依赖**；**U-P053-4**：IBKR 重启范式（同 client ID 重连 + `reqOpenOrders`/`reqExecutions` 重建视图，不重发）+ TWS 每日重启为设计行为 + vnpy「连接即查询」+ FIX `PossDupFlag`/`Resend Request` 属会话层 + Alpaca `client_order_id` 拒绝重复提交 + CTP `MaxOrderRef` 重连归零 → **只查询 + 宽限期 + 人工确认，不自动重发**，自动重发需四条件（柜台确认不存在 + 超宽限期 + 显式开关 + 审计）。新登记残余发现 **N-1..N-6**（SimNow 无结算 / 第三交易日 / XTP 审核 / WAL 多库非原子 / 计划内断连常态化 / 行情配额待复核）；估算修订：若采 SQLite 仓储 +1 模块（`live/*.py` → 10、mypy ≈135，用例数不变）。
- **口径纪律**：D1/D4/Q1/Q10/Q11 与 P-052 契约（`pre_trade_check` 签名、`cancel_all` 语义、审计 8 常量）**只引用不改写**；引用总纲 §3 F6 L212-221 / §5 L270 与 PROGRESS §1.4 L203。
- **Step 2 异构复审（2026-11-21，[REVIEW_p053_step2](REVIEW_p053_step2_research.md)）**：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash。重放结果：**代码锚点 17/17 属实**（live_bridge L46-61/L69/L85/L98/L144/L171、execution_policy L57/L71-75/L78/L88、strategies L21/L28/L38/L118/L189/L272、event_log L60-67 八审计常量/L116/L153/L355、safety_gate L111-120/L284、safety_store L21-27、pyproject L42-46 声明未用、live 3 文件、services 不存在）；**外部独立抽检 3/3**（xtquant 48-55 迅投官方字典 / 华鑫官网一手公告自引《接入管理规范（试行）》/ PyPI xtquant「Windows x64 · Python 3.6-3.13」恰好闭环 O-R2）；**口径保真 7 项**（D1/D4 与总纲 §7.1 一致、Q10 引文=未决文档 L365 逐字、Q11 忠实转述、P-052 契约零改写）。**发现 0 P1 / 3 P2 / 3 P3，全部当轮修复**：F-1（P2）Q12 两模块缺漏——总纲 L270+F-R9-P2 L419+Q12 L421 三处将 `session_calendar`/`corporate_actions` 落 P-053 验收而 RESEARCH 正文零覆盖 → 补 §1.1 两行 + G11 + §6.1 模块树 + U-P053-11；F-2（P2）parity 立项期校准义务未回应（总纲 L244+Q10 L374+F-R12 L422）→ U-P053-5 扩充 + §6.2 ReconcileReport 注引用；F-3（P2）O-R2 取证缺漏（总纲 L487）→ §3.2 发行形态行 + §10 来源；F-4/P3 §2 字段措辞（LiveOrder 实有 `filled_qty`/`broker_order_id` 字段）；F-5/P3 Q11 净额撮合移交登记（→P-058 复核）；F-6/P3 §12.1 时序澄清（连通演练非本批）。反向证据检查未发现需推翻 §0 的证据。**复审 PASS，可进 Step 3**。
- **Step 3 DESIGN（2026-11-21，按用户「建议口径」）**：[DESIGN_p053](DESIGN_p053_trading_gateway.md)，14 节。**U-P053-1..11 全部定案**（0.1 用户裁决：SimNow 首连 / SQLite 账本 / 只查询不重发；0.2 工程口径：FIX 9 值状态机、parity 配置化+立项校准、单写者 `.lock`、Terminal CSV 双写、零新依赖、通道语义边界、synthetic 日历/事件表）。**模块拓扑 13 新文件**（`live/{channel,orders,ledger,ledger_store,reconcile,session_calendar,corporate_actions,gateway}.py` + `live/adapters/{mock,ctp,broker_api,terminal}.py` + `__init__`）→ `live/*.py` 3 → **16**；依赖硬约束 `live → core`、禁 `filter`/`services`/pandas/numpy。**关键契约**：`ChannelCapability` 15 字段 + `require_capability/resolve_limits`（内部 1/s·1000 笔/日、监管 300/s·20000/日、通道三方最小）；`make_client_order_id` sha1-16 确定性且只生成一次；FIX 迁移表全枚举 + 终态不可逆 + `filled_quantity` 单调；双分录账本（加权成本/`entry_id` 幂等/现金守恒）+ SQLite（WAL、`synchronous=FULL`、`BEGIN IMMEDIATE`、outbox 同库）+ `.lock` 单写者；对账三级（dust/missed/unresolved + `explained` 归因）+ `ParityConfig`/`evaluate_parity`（Q10 默认 + L244 校准）；恢复顺序 trades→orders→positions + `UNKNOWN` 只由查询/`confirm()` 收敛；`submit()` 八步固定序（HALTED→时段→能力/流控→`pre_trade_check`→coid→reserve→adapter→审计/outbox），**kill 激活零调用**（I6）。**D1-D14 / I1-I12 / 阈值表 9 项 / 风险 R-1..R-4 + U-P053-12..13**；**用例 86 例 / 9 测试文件**（G10/O14/L14/D6/R12/F8/S8/C8/E6），门禁目标 pytest **1300** / golden 22 / mypy **141** / black **283** / tests **141** / core **51** / live **16**；§8 登记 5 项与 RESEARCH 的偏差（13 vs 6 模块、新增 gateway/Parity/confirm、Bridge 零变更）。
- **Step 4 DESIGN 异构复审（2026-11-21，[REVIEW_p053_step4](REVIEW_p053_step4_design.md)）**：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash。集成点重放全命中（safety_gate L58/L111-120/L259/L284、compliance L77-83、event_log L60-67、execution_policy L56-96、pyproject L42-46、live 3 文件、services 不存在；外部抽检 FIX/CTP/迅投「秒成交」路径）。**发现 3 P1 + 5 P2 + 6 P3 = 14 项，全部修复回写 DESIGN**：**F-D1**（P1）`SubmitAck`/`OrderReport`/`FillReport`/`PositionReport` 四 dataclass 被引用未定义 → §3.1 补齐字段规格（OrderState 经 TYPE_CHECKING 引用）；**F-D2**（P1）`submit()` 缺 intent 入参 → 签名改 `submit(intent, request, ctx, *, account_id, strategy_id, ts)` + request↔intent 一致性校验 fail-closed + `from_intent`→`from_request`；**F-D3**（P1）迁移表禁 `A→1/A→2` 与柜台秒成交冲突 → 改 ✅ + 注记（I9 不受影响）；**F-D4**（P2）预留结算缺口 → 增 `settle_reserve`/`LedgerError`（fail-closed）+ cancel/reject 全额 release；**F-D5**（P2）账本仅 cash 多头但 capability 允许 margin/short → 新增 D15（`start()` 强制 cash、cash 拒 `SELL_SHORT`/`BUY_TO_COVER`，margin 归 P-056）；**F-D6**（P2）I4 公式 fee 双计 → `amount`=不含费口径 + 分组公式（§3.3/§6 同步）；**F-D7**（P2）outbox 无消费端 → 新增 D16 本批只写不读（P-054 消费）+ 删 PRE_OPEN 预埋；**F-D14**（P2）I5「100% 经过 pre_trade_check」与前置快败矛盾 → 改「除 `channel_halted`/`session_closed` 外必经」（§1 目标 7 同步）；**F-D8..F-D13**（P3）`should_degrade` 增日期维度（`Sequence[tuple[str, ParityReport]]`）/ `can_submit` 固定规则不依赖 capability + `close_auction` 默认 14:57-15:00 / `allow_pre_open` 并入删除 / 流控桶明确复用 P-052 `RateLedger` 三桶 / **U-P053-14**（首接已有持仓 → HALTED，预留 `seed_snapshot(remote)`）/ poll 非法迁移 payload 记 `ignored_transition`；另补 `reconcile_fills` 判级注记（missing→MISSED / extra→UNRESOLVED）。门禁算术复核全通过（86 例 / 13 文件 / pytest 1300 / mypy 141 / black 283 / tests 141 / live 16）。**复审 PASS（修复后），可进 Step 5 IMPL**。
- **Step 5 IMPL 实施文档（2026-11-21，[IMPL_p053](IMPL_p053_trading_gateway.md)）**：13 新文件逐处代码 + 9 测试文件 86 例映射 + 三组实施序。**§1 变更总览**：13 文件（8 核心 + 5 adapters）与 DESIGN §2 逐项对齐，**零修改清单**（`core/*`、`live/safety_gate.py`、`live/safety_store.py`、`pyproject.toml` 全不动，零新依赖）。**§2 C-1..C-12 实施澄清**（伪码 → 可执行语义）：C-1 `channel.py` 用 `TYPE_CHECKING` 引 `OrderState`（运行期无环）；**C-2 有符号量口径**（`quantity` 买正卖负、`amount=quantity*price`、fee 单列 entry）→ 现金守恒统一为 `cash+reserved == initial − Σamount − Σfee + Σca_cash`，与 DESIGN I4 买/卖分组式代数等价；C-3 `release` 幂等 / `settle_reserve` fail-closed；C-4 reserve 超现金 `LedgerError`、同 ref 累加；**C-5 三桶 `RateLedger`**（submit/cancel/query 各一实例，先 check 后 record，查询桶不 record）；C-6 市价单预留取 `ctx.price`；C-7 cash 层双检（start + 步③）；C-8 `transition` 四步校验序 + 同态幂等；C-9 审计统一 `build_audit_payload`；C-10 Terminal CSV 固定列序；C-11 `FillReport`→`FillRecord` 直转；C-12 `.lock` 先关连接再删锁。**§3 代码**：`channel.py`（`ChannelState`/15 字段 capability/3 异常/`require_capability` 8 键/`resolve_limits` 三方 min/4 回报 dataclass/7 方法 ABC）、`orders.py`（9 值 + `LEGAL` 全表含 A→1/A→2 秒成交）、`ledger.py`（reserve/release/settle_reserve/apply_fill 有符号/apply_corporate_action/cash_adjust/snapshot/replay）、`ledger_store.py`（三表 + WAL + `BEGIN IMMEDIATE` + `.lock`）、`reconcile.py`（三级判级 + `should_degrade` 日期维度 + fills 判级）、`session_calendar.py`（6 相位 + `can_submit` 固定规则 + 14:57 竞价）、`corporate_actions.py`（4 类 + `attribute_break` 先归因）、`gateway.py`（八步固定序 + 参数一致性 fail-closed + poll/cancel/cancel_all/reconcile/pending_unconfirmed/confirm）、5 适配器（mock FakeTransport / ctp 48-55 映射 / broker_api 占位 / terminal CSV+import_fills）。**§5 D-1..D-5 偏差待 Step 6 复核**（`cost_buffer` 参数 / `cash_adjust` 方法 / 内部辅助 / `as_of` 纯函数 / `poll` 返回口径）；**§6 三组实施序**（G1 语义层 32 例 → G2 存储+对账 32 例 → G3 适配器+网关 22 例）；**§7 六项 Step 6 复审输入**（含 I4 代数等价验算、replay 对公司行为 ratio 反推、86 例一一对应）。门禁目标不变（1300 / 22 / 141 / 283 / 141 / 51 / 16）。
- **Step 6 IMPL 异构复审（2026-11-21，[REVIEW_p053_step6](REVIEW_p053_step6_impl.md)）**：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash。锚点重放全命中（safety_gate L259-280：`on_order_result(rejected=False)` 重置连续拒单实证 L264；compliance `record` 才推进计数 → 只 check 不 record 的账本恒放行；RESEARCH §3.2 L88 官方字典 48-55 与 CTP -2/-3 请求级流控语义）。**发现 5 P1 + 8 P2 + 4 P3 = 17 项，全部修复回写 IMPL（≈25 处编辑）+ DESIGN 4 处回写**：**F-I1**（P1）gateway 局部变量 `record` 遮蔽 P-052 流控函数 → 成功提交路径 `TypeError` 必崩 → 局部一律改名 `rec`；**F-I2**（P1）`OrderRequest` 全仓无定义且 orders.py 首行 `from live.channel import OrderRequest` → ImportError → 数据类落 orders.py 本文件、删错误 import（与 C-1 自洽）；**F-I3**（P1）现金符号三处不自洽（ca/cash_adjust 的 amount=+流入 vs fill 的 −流出、C-2 公式对 ca 双算且漏 cash_adjust、replay 方向相反）→ 统一「任一 entry 现金变动 = −amount，fee 单列」，守恒式 `cash+reserved == initial − Σamount − Σfee` 全 kind 通用（与 I4 分组式等价推导见复审 §4-3）；**F-I4**（P1）ledger→corporate_actions→ledger/reconcile 双循环 import → corporate_actions 运行期仅依赖 reconcile.BreakLevel，`PositionLot`/`Break`/`LedgerSnapshot` 全 TYPE_CHECKING，reconcile 运行期零内部依赖（无环 DAG）；**F-I5**（P1，复审新发现）`transition` 同态短路要求 `broker_order_id is None` → mock/CTP 默认 `PENDING_NEW` ack 必触发 `A→A` 非法迁移崩溃，且 LEGAL 缺 PF→PF / PC→PC 自环（多次部成回报被丢弃）→ 同态允许 broker 回填 + 增两条自环（fq 单调由校验③保证）；**F-I6**（P2）Terminal 被能力门三处阻塞 → autonomous 条件化（步③ need / start 查询 / reconcile 人工通道返回空报告+审计）；**F-I7**（P2）CTP 52 部成待撤误映射 + 非 0 error_id 未拒单 + -2/-3（请求级流控）误计拒单 → 52→`PENDING_CANCEL`、非 0 一律 `ChannelRejected`、-2/-3→`ChannelUnavailable` 不计拒单；**F-I8**（P2）查询桶死设 → `_throttle_query` 独立桶先 check 后 record（C-5 改写）；**F-I9**（P2）成功回报不重置拒单计数 → ack 成功与非拒单迁移均调 `on_order_result(rejected=False)`；**F-I10**（P2）ledger↔store 未接线且无恢复重建 → `attach_store` + `Ledger.resume` + `initial_cash`（resume 先于查询恢复，防已持久化 fill 重放）；**F-I11**（P2）gateway import 缺漏 ×5 补齐；**F-I12**（P2）Terminal 回填无网关入口 → `ingest_fills`；**F-I13**（P2）`explained=frozenset(历史行为资产)` 过宽 → 空集 + attribute_break 精确归因；**F-I14..F-I17**（P3）`__dict__`→asdict、删 `_reconciled_at_start` 死赋值 + `apply_corporate_action(*, ts)`、UNKNOWN drain 帧不迁出（`from_query` 参数）、注记组（resolve_limits 耦合 / mock ack ts / audit source 双写去重 / replay 对 RIGHTS_ISSUE 不等价限定）。§7 六项复审输入逐条作答（C-2/C-5/C-8 改写，D-1..D-8 处置，86 例映射确认）。门禁目标不变。**复审 PASS（修复后），可进 Step 7 CHECKLIST**。
- **Step 7 CHECKLIST（2026-11-22，[CHECKLIST_p053](CHECKLIST_p053_trading_gateway.md)）**：**M13 + T10 + C7 + I12 + D16 + F17 = 75 项**断言行（RULE-1：全部 `[待 Step 9]`，零预填）。M 组 13 项 = 13 新文件逐文件 DoD（含 F-I1..F-I17 修复点嵌入 M2/M3/M5/M7/M8/M10）+ 零改动清单；T 组 9 文件 86 例（10+14+14+6+12+8+8+8+6）+ 合计计数；C 组 7 门禁（pytest 1300 / golden 22 / mypy 141 / black 283 / 无 golden 改动 / 零新依赖 / 文件计数 141·51·16）；I 组 I1-I12 逐条验证出口；D 组 D1-D16 落实点；**F 组 Step 6 十七项定点核对**（grep / 冒烟 import / 单测点，避免与 M 组重复）。**Step 7 顺手修正 Step 6 残留**：DESIGN §6 I4 行原仍为 F-D6 分组式，已与 §3.3 统一式对齐（`cash+reserved == initial_cash − Σ entry.amount − Σ entry.fee`）。基线 1214/22/128·0/261/132/51/3 → 目标 1300/22/141·0/283/141/51/16。**Step 7 完成，可进 Step 8 一致性检查**。
- **Step 8 四文档一致性通过（2026-11-22，GLM-5.3-Flash，异构 ✅）**：RESEARCH/DESIGN/IMPL/CHECKLIST 交叉核对——用例映射 10+14+14+6+12+8+8+8+6=**86**（DESIGN §7 ↔ IMPL §4 ↔ CHECKLIST T1-T10 三方逐文件一致）；门禁目标 1300/22/141·0/283/141/51/16（DESIGN L605 ↔ CHECKLIST C 组/§8 ↔ PROGRESS 三方一致）；编号链全通（U-P053-1..14 = RESEARCH §7 + DESIGN §0/§9；D1-D16 / I1-I12 = DESIGN §6 全表无断号；F-I1..F-I17 = REVIEW_step6 §3 无断号；IMPL §5 D-1..D-8 全登记）；契约签名三文档一致（`cash_adjust(*, asset, delta, ref, ts)` entry.amount=−delta、`apply_corporate_action(*, ts)`、`resume(entries, *, initial_cash)`/`attach_store`/`initial_cash`、`ingest_fills(reports) -> list[LedgerEntry]`、`_apply_order_report(..., from_query=False)` UNKNOWN 早退、I4 统一式 `cash+reserved == initial_cash − Σ entry.amount − Σ entry.fee`、CTP 52→PENDING_CANCEL + -2/-3→ChannelUnavailable、WAL/FULL/`BEGIN IMMEDIATE`/`.lock` RuntimeError 语义 DESIGN §3.4 ↔ CHECKLIST M4 一致）；**1 处 P3 残留修复**：IMPL §4 order_semantics 行补 F-I5 自环/同态回填断言注记（对齐 CHECKLIST T2「另含 PF→PF 带量自环与 PC→PC 重报」，合并断言体例，总数 14 不变）。**待 Step 9 TDD+门禁**。
- **Step 9 TDD 落码 + 门禁（2026-11-22）**：13 实现文件按 IMPL §3 落盘——`live/{channel,orders,ledger,ledger_store,reconcile,session_calendar,corporate_actions,gateway}.py` + `live/adapters/{__init__,mock,ctp,broker_api,terminal}.py`；9 测试文件 **86 例**（10+14+14+6+12+8+8+8+6）全通过。**门禁实测**：pytest **1300 passed**（128.42s）/ `-k golden` **22 passed**（1278 deselected，零重录）/ mypy **141 source files 0**（CI 全路径命令）/ black **283 unchanged**（首次格式化 8 新文件）/ `git status --porcelain tests/golden` 与 `-- pyproject.toml requirements*.txt` 均空（零新依赖）/ 文件计数 `tests/*.py` **141**、`core/*.py` **51**、`live/*.py` **16**（11 + adapters 5）。**实施偏差 3 条（已回写 CHECKLIST §9 / IMPL §4）**：①`make_client_order_id` 实际长度 **19**（`co_` + sha1[:16]），IMPL 原文「18」系笔误；②`start()` 恢复循环中第二个变量改名 `order_report` 以满足 mypy（`FillReport`/`OrderReport` 赋值冲突）；③崩溃恢复测试断言 `second._ledger`（`start()` 以 `Ledger.resume` 替换实例，非原句柄）。CHECKLIST **75/75 ✅**（`[待 Step 9]` 清零）。
- **Step 10 验收与异构复审（2026-11-22，[REVIEW_p053_step10](REVIEW_p053_step10_acceptance.md)）**：复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash（RULE-5）。ADD 流程：Phase 0 Spec 质量门判档 **Tier A（5/5）** → 三路 subagent 并行多维审计（A 实现-设计对齐 / B 网关流控与通道契约 / C 测试有效性）→ Phase 3.5 源码级验证（P1/P2 全部亲自读码证实）。**22 发现 = 1 P1 + 7 P2 + 14 P3 → 7 代码/测试修复**：F-R5-1（P1）CTP `supports_client_order_id` 置 True（原 False 与网关自主通道能力门互斥，经网关必抛 `CapabilityError`）、F-R5-2 `start()` `load_orders` 前移（原回放环读空 `_orders`，远程回报静默丢弃）、F-R5-4 委托/撤单桶接 `resolve_limits` 三方最小（`_submit_config`/`_cancel_config`）、F-R5-5 CTP `_refs` coid↔(FrontID,SessionID,OrderRef) 登记 + `query_orders` 反查、F-R5-7 T2 补 A→2 直接断言、F-R5-8 T6 补 `pre_trade_check` spy（`gate_calls==[1]`）、F-R5-9 `should_degrade` 改尾部连续语义（对齐 docstring，T5 仍绿）——IMPL 偏差表 **D-9..D-13** 登记；**+ 4 文档订正**（M1 `ChannelCapability` 16 字段 / M3 运行期 import 口径 / M5 8 函数 + M6 5 函数计数 / M11 broker_api 语义占位措辞）；**+ 6 登记（U-P053-15..20，合并 11 项未修）**：死代码 `_ceil_positive`/`_SOURCE`、`Ledger.resume` 一次性迭代器、**outbox 同事务公开 API 缺口（P-054 硬前置）**、**CTP 启动期同秒 3 查询限流（P-054 硬前置）**、`attribute_break` 现金分支不可达、测试覆盖缺口合并项。**0 P1 残留**；修复后门禁全量重放零回归：pytest **1300 passed（138.34s）** / golden **22** / mypy **141·0** / black **283** / 计数 141·51·16 / golden·零改动 7 文件·依赖清单 git status 空；CHECKLIST §10 复审记录 + 实测列 12 处更新；**总评 A+（修复后）**。
- **提交**：P-053 Step 1-10 产物（RESEARCH + REVIEW_p053_step2/step4/step6/step10 + DESIGN + IMPL + CHECKLIST 八文档 + PROGRESS/RESEARCH 更新 + 13 实现文件 + 9 测试文件）→ 提交 `7f01b84`（feat(P-053)：31 files +7337/−1，`2064ae6..7f01b84` 已推送）+ CI run `44987704764` 四 job 全绿（lock-check + test 3.10/3.11/3.12，2026-11-22）。**批次关闭**。

### 3.61 P-054 Step 1 前置专项调研：两项硬前置（2026-11-22）

- **交付**：[RESEARCH_p054_service_layer.md](RESEARCH_p054_service_layer.md)（**Step 1 前置专项**，非 F7 全量）：§0 十二条结论 / §1 总纲 F7 口径与范围切分 / §2 代码现状 21 条 E3 实证 / §3 发现表 G1-G17 / §4 U-P053-17 崩溃点矩阵 + 方案 A/B/C + 裁决点 Q1-Q4 / §5 U-P053-18 事实链 + 方案 A/B/C + 裁决点 Q5-Q7 / §6 U-P053-15/16/19/20 处置建议 / §7 对 P-054 设计验收的输入（含 Redis 取舍前置判断）/ §8 来源 S1-S61（Layer/日期/版本）/ §9 降级链 / §10 未决移交 Q1-Q20 / §11 状态链 / §12 补充调研（推荐方案社区案例与决策锚点 A1-A4 / B1-B6）/ §13 Q8 专项（四层流控分层、暴露矩阵、方案 A/C、Q9）/ §14 算法源码级取证（限流状态模型、Full Jitter 公式、查询「速率+在途」双原语、vnpy_ctp 串行轮询同构解）/ §15-§16（Q8/Q9/Q10 裁决、Q11 专项）/ §17-§18（F-1 决策依据与外部案例）；§19-§22（全量 Step 1 / Q14 专项 / Full 架构约束 / 剩余裁决）见 §3.62。**零代码变更、零提交**，工作区仅新增该文档 + 本行 + P-054 主行状态。
- **U-P053-17 结论升级**：不止「订单 + outbox 两事务」——`LedgerStore` 公开写方法**全部各自开事务且不可组合**（SQLite `BEGIN…COMMIT` 不可嵌套，T1），当前**无任何公开入口**可把「业务写 + outbox 写」并入一个事务（G1，P1）。且 **`apply_fill` 的 `fill`/`fee` 两条分录跨两事务、且不写 outbox**，与 DESIGN §3.3「N-4 同事务」声明不符（G2，P1）；outbox 仅覆盖「委托受理」（payload 仅 `coid`），成交/迁移/撤单/对账均不入 outbox（G3，P2）；`mark_sent` 全仓无调用方（G4，P2）。
- **U-P053-18 结论**：`start()` 恢复序同秒 3 查询，`_throttle_query` 只 check 不等待，CTP `max_query_per_sec=1` + `check_rate` 只查当前秒桶 → **第 2 次查询即抛 `ChannelUnavailable`，start() 中断**（G5，真机 P1）；测试不可达因 mock `max_query_per_sec=10.0`。重试幂等前提已具备（`fill_key` `_seen` 去重 + 合法迁移守卫）。
- **推荐方案（设计输入，待 Step 3 定案）**：U-P053-17 → **方案 A 显式组合写 API**（store 私有 `_insert_*` + `append_entries` / `upsert_order_with_events` / `append_entries_with_events`，单事务），`event_id` 改业务键派生（Q1/Q2）；U-P053-18 → **方案 A 查询调度器**（最小间隔 + `-2/-3` 指数退避 + 全抖动 + 启动期串行合并 + 部分失败降级语义，Q5/Q6），`/health/ready` 与 WS 首帧 snapshot 挂在恢复序之后。
- **外部取证**：outbox 原子性/at-least-once/消费端幂等（microservices.io T1 + SQLite 官方 T1 + 仓内源码 T1）；退避与抖动（Amazon Builders' Library T1 + AWS 博客 T2）；CTP 流控（RESEARCH_p053 T1 + quantceo/金字塔 BBS T3）。Azure 页面直取失败（cookie）与 CTP 官方错误码页 JS 空壳均记入 §9 降级链，结论不依赖之。
- **补充调研（§12，2026-11-22）**：针对推荐方案 A 补社区案例 S11-S20——**同栈可复现**（华为云 Python 3.12.14/SQLite 3.53.1 的 outbox+inbox，退出码 0；含「event_id 须稳定复用」原文）、**可行参照**（ballast.py 单库零依赖 outbox，0 star 不引入）、**跨栈同构**（Azure Cosmos outbox）、**UoW 原始定义**（Fowler）；CTP 侧 **vnpy「双队列 + 等待/重试/队列」实践帖**（含 `-1/-2/-3` 语义、默认 FTD 6/s、查询 1/s）+ **`QryFreq`/在途 1 笔** 双源 + **持仓 6s 轮询** + PyrateLimiter/Tenacity 官方文档语义。产出决策锚点 A1-A4 / B1-B6，**新增 Q8（P2）：查询与报单共享 FTD 6/s 预算**，P-053 三桶独立可能高估可报单量；Q2（event_id 业务键派生）方向确定、Q5 参数有参照、Q7 建议共用调度器。全部仅借鉴语义、**零新依赖**（D14 兼容）。
- **Q8 专项（§13，2026-11-22）**：补 CTP 接口文档 6.7.10 镜像（S21/S23）与独立第三方（S22），澄清**四层流控** —— ① FTD `FTDMaxCommFlux` 覆盖当前 Session **登录/查询/报单/撤单/报价全部指令**，超限**前置缓存到下一秒、不返回错误**（故 Q8 定级 P2「延迟」非 P1「拒单」）；② 柜台报单流控覆盖 `ReqOrderInsert`+`ReqOrderAction`（**合并额度**）；③ 查询 `QryFreq` + API 在途 1（`-2`）；④ 交易所 API 流控（`-3`）。**暴露矩阵**：内部 1/s 默认同秒最坏 submit1+cancel1+query1=**3 笔（安全）**；内部 2/s=5；**内部 ≥3/s 起越界（7+ 笔）**；能力声明 `10/10` 与 FTD 6 不一致（G10）。新增 **G11/Q9**：submit/cancel 独立台账在内部 1/s 下仍可同秒 1 报+1 撤=2 笔，超柜台合并额度且与 D2「≤1 笔/秒」不符。推荐**方案 A 通道层共享 FTD 预算**（`max_ftd_per_sec` 默认 6 可配 + `ftd_reserve=1`；顺序 FTD→类型桶→发送→record；查询/巡检等待、报单/撤单有界队列或 fail-fast `rate_ftd`），预留向方案 C（统一请求队列）演进；**不改 P-053 代码**，由 P-054 Step 3 裁决 Q8/Q9。
- **算法源码级取证（§14，2026-11-22）**：直取上游**源码正文**（S24-S29，`master` HEAD，未锁 commit）——PyrateLimiter `algorithm.py`（默认 `SlidingWindowLog`；`FixedWindow` docstring 明示跨边界 **2×limit**；`GCRA`=单 TAT、`TokenBucket` 为其别名）、PyrateLimiter `bucket.py`（`put_decision` 返回 `Decision.retry_after_ms`，判定与等待同一次加锁）、limits `strategies.py`（固定窗口 `hit = incr <= amount`）、aiolimiter `leakybucket.py`（`_level` 漏桶 + heapq 等待，**只建模容量不建模并发**）、tenacity `wait.py`（`high=min(multiplier*2**(n-1), max)`；`sleep=uniform(min,high)` = **Full Jitter**）、vnpy_ctp `ctp_gateway.py`（`init_query` 仅 account/position，`process_timer_event` **每两 tick 只发一个查询**，登录→结算确认后才查询；未处理 `-2/-3`）。**结论**：本仓 `check_rate` = 整数秒固定窗口（G12，P3，边界双倍突发，与前置自然秒同构）；更关键 **G13（P2）计量口径**——前置 FTD **发送即计**而本仓**成功才 record**（`gateway.py` L261/L396），台账低估消耗 → 方案 A 的 `FtdBudget` 必须 **reserve-before-send**；`check_rate`+`record` 为 check-then-act，多 worker 须合并为 `try_acquire()->Decision`（Q10）；查询 `-2` 需 `Semaphore(1)` 与速率桶分离（限流库均不建模在途）；outbox relay 新增 **G14（P3）**（`ORDER BY created_ts` 同秒无稳定序 + `INSERT OR IGNORE` 静默丢冲突，Q11）。退避公式可 ~10 行内联、零新依赖（D14）。
- **Q8/Q9/Q10 裁决（§15，2026-11-22）**：**Q8（共享 FTD 预算）纳入 P-054 批内**，与 U-P053-18 合并为同一「通道流控前置包」（`ChannelCapability.max_ftd_per_sec` 默认 6 + `ftd_reserve=1`；`FtdBudget` 单锁、**发送前 reserve**、只对本地未发出退还；顺序 FTD→类型预算→发送→既有 `RateLedger` 统计）；**Q9（报单+撤单合并额度）同批纳入**（新增 order-flow 共享预算，默认 = **2×internal**，每类型桶保留各 1/s、不设日上限——§17/§18 证据锚定；**不合并**两个 `RateLedger`，保留 `cancel_ratio` 统计口径）；**Q10（`try_acquire()->Decision` 与固定窗口→GCRA/滑动日志）本轮不改造**——P-054 验收明确管理面不含下单/撤单、无并发订单路径，且改造波及 `check_rate` 的 **4 处调用点 / 2 个模块**（gateway 3 + safety_gate 1）与 **6 个测试文件 / 38 处引用**（1300 为全量基线，非受影响数）；登记触发条件（并发 submit / 对外多客户端下单 / 承诺严格滑动 N/s），过渡期由 `FtdBudget` 先落地 `Decision` 形状。默认路径行为不变：默认下 FTD 峰值 3/s ≤ 6、order-flow 峰值 2/s，同秒 1报+1撤 **允许**（与 P-053 行为一致），均不拒绝，既有测试应全绿；撤单被拒显式化（G15）与 kill-switch 语义（Q12：预留槽位 / bypass+audit / 批量撤单单请求）为批内设计输入。**依据强度审计（§15.7）**：Q8 强（≥2 独立 + 源码 + 代码实证）；Q9 中强（核心事实同源，本轮补中金所 S31 / 证监会 S32 两条 T1 独立锚点）；Q10 中（范围/成本裁决，非外部调研）。另经 S30 更正：`-2/-3` 是 API 通用流控码（报单/撤单同样适用），非查询专属。
- **Q11 专项（§16，2026-11-22）**：以 **SQLite AUTOINCREMENT（S33 T1）/ VACUUM（S34 T1）/ Debezium Outbox（S35 T1）/ Stripe 幂等（S36 T2）** 为锚，回答三问——① **顺序**：默认 `rowid` 在「删除最大行」后可能复用、`VACUUM` 可重排（S33/S34），故 `ORDER BY created_ts, rowid` 只是零迁移退路；推荐 `outbox` 重建为 `seq INTEGER PRIMARY KEY AUTOINCREMENT` + `event_id TEXT NOT NULL UNIQUE` + `(sent, seq)` 索引，relay `WHERE sent=0 ORDER BY seq`，单 relay 全局有序、多 relay 按 `coid` 分区（Debezium `aggregateid` 同构）；② **标识**：`event_id = <type>:<coid>:<event>:v<n>`，payload 变则 `n` 必变；保留 `ON CONFLICT DO NOTHING` 但必须比对既有 payload，不一致抛 `OutboxEventConflict`（对齐 Stripe「同 key 不同参数即报错」）；③ **去重/保留**：消费端 `processed_event(event_id PRIMARY KEY)` 与业务效果同事务，保留期 ≥ relay 最大重投窗口。**已裁决（2026-11-22 用户确认）：Q11 纳入 P-054 批内**，与 U-P053-17 的 store 改造同一次表重建迁移完成；无新依赖（D14），无外部事实缺口。
- **Step 2 异构复审（2026-11-22）**：[REVIEW_p054_step2_research.md](REVIEW_p054_step2_research.md)（基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，RULE-5）——E3 代码锚点 **21/21 重放属实**（§2 表 21 行 + G1-G14 + §15.7 调用面/测试面计数）；外部锚点 7 组独立抽检（S1/S2 复审路径直取全文）**无幻觉**；口径保真（D2/D4/D14/D16、P-053 契约）✅；§13.2 暴露矩阵算术 ✅。**结论 0 P1 / 1 P2 / 6 P3，有条件通过**：**P2 = F-1 §15 内部矛盾**——order-flow 预算「默认 = internal（1/s）」下同秒 1 报+1 撤第 2 笔必拒，与 §15.5-2「默认 1/s 下均不改变现有结果」及 PROGRESS 本行「均不拒绝」互斥（§15.5-1 探针自身即预期拒绝）；需用户裁决 (a) 默认 2×internal 保留现状 / (b) 默认 internal 承认行为变更并修订回归声明。P3 = F-2 计数失同步（本行「§0 十条/§2 17 条/S1-S29」已过时：实为 11 条/21 行/S1-S36）、F-3 G14/G6 处置未随 §16 更新、F-4「五处/六处源码」口径（实为 5 库 6 文件）、F-5 §8 多源注未含 S21/S30-S32、F-6 Q2 被 §16.5 实质裁决未登记、F-7 Q3 被 §16.6 隐含裁决未登记。**F-1 修复前禁止进入 Step 3**（门禁 b）；复审者仅标记未改写（RULE-5 单向）。
- **F-1 决策依据专项（§17，2026-11-22）**：根源定位——D2「≤1 笔/秒」的「笔」**从未定义**（总纲 L312/L324 两处原文均无归属），且 P-052 §4.5 已考证该值**无监管出处**（内部保守默认，唯一硬约束 = 可配置 + 远低于高频阈值）；解释分叉 R1（按类型各 1/s，**P-052/P-053 已关闭实现取此**：daily 只计报单）vs R2（报撤单合并 ≤1/s，§15.3-1 新引入）。**8 条锚点**：A1 无监管出处 / A2 已关闭实现取 R1 / A3 量化余量（2/s vs 高频 300 笔/s = 150×，vs 报告义务 10 笔/s = 5× 且需日内 10 次达标，永不触发）/ A4 柜台报单流控典型 6/s（S15 精确原文）/ **A5 失败不对称**（cancel 被拒 = 静默 False 无 audit，订单存活 → 撤单是风险削减动作）/ **A6 kill switch**（cancel_all 逐单调 cancel()，(b) 下同秒急停撤单被拒；RTS 6 Art.12 kill = 立即撤全部）/ A7 监管合并计量但阈值 10/300 / A8 vnpy 合并队列 6/s。**新发现 G15（P2）：撤单被拒静默失败**（`return False` 无 audit 无原因，与「订单不存在」不可区分）+ 全仓 `\.cancel\(` 测试 **0 覆盖**；新增 **Q12**（kill-switch 预算语义：预留槽位 vs bypass+audit）。**建议 (a-修订)**：order-flow 默认 = **2×internal**（每类型桶保留各 1/s、不设日上限）+ G15 显式化 + Q12；待用户确认后按 §17.5 一次修订 F-1 + F-2~F-7。
- **F-1 裁决（证据锚定，2026-11-22）+ 外部案例（§18）**：采纳 **(a-修订)**。行业案例 B1-B7（CME iLink 报单+撤单共用 **500 MPS** 且超限 = 显式 Session Level Reject，S37；CME **COD 断线删单** = 交易所服务端撤单保障「保护持仓不受变动」，S38；台湾期货公会最佳实务列 COD 为标准项，S39；IB **50 orders/s** 显式警告断开，S40；**vnpy 精英版内部风控 OrderFlowRule 只数「委托笔数」不含撤单**，S41 → 内部风控口径 = R1 行业同构；vnpy S15 流控耗尽 = 缓冲延后非静默；Binance 撤单失败显式 HTTP 409 + 单请求批量撤单 → Q12 第三选项）。**四条行业结论**：合并计量通行（B1/B5）；限额默认 ≫ 业务速率（500/50/6 笔/s），**无一例「报+撤合计 1 笔/s」**；超限全部显式，**无一例静默返回**（本仓 G15 与全行业相反）；撤单可靠性走专门机制（COD/批量撤单/kill）。已按 §17.5 应用修订：§15.3/§15.5 更正 + F-2（§0 四项硬输入 / §7.1 四项改造 / §2 21 行 / S1-S41）+ F-3（G6/G14 处置）+ F-4（5 库 6 文件）+ F-5（§8 多源注）+ F-6/F-7（Q2/Q3 状态）。**Step 2 门禁 (b) 解除**，复审 F-1~F-7 全部闭环 → 可进入全量 Step 1。
- **下一步**：全量 Step 1（F7：FastAPI/WS/鉴权/TLS/可观测性/Redis 取舍）与本文档合并为本批完整 RESEARCH；Step 3 设计承接 Q1/Q4/Q5/Q6/Q7/Q12 与 G15 修复。

### 3.62 P-054 Step 1 全量：F7 服务层选型（2026-11-22）

- **交付**：[RESEARCH_p054_service_layer.md](RESEARCH_p054_service_layer.md) **§19**（全量 Step 1 选型）——§19.1 三条基线更正 / §19.2 依赖兼容矩阵 / §19.3 Python 3.10 冲突三选一 / §19.4 FastAPI+uvicorn 运行模型 / §19.5 WS snapshot+delta+背压 / §19.6 鉴权 / §19.7 TLS / §19.8 可观测性 / §19.9 Redis 取舍 / §19.10 方案对比 / §19.11 验收映射 / §19.12 S42-S49 / §19.13 Q13-Q17；**§20** Q14 专项；**§21** Full 架构约束；**§22** 剩余裁决缺口（学术/官方锚点 + Q12/Q15-Q20 裁决 + S53-S61）。**零代码变更、零提交**。
- **三条基线更正**：① **D14「零新依赖」是 P-053 批内规则**（DESIGN_p053 L550 / IMPL_p053 L28），不适用于 P-054；总纲 §6 明确「FastAPI/uvicorn 视部署进 `[services]`」。② **`redis>=4.5.0` 已在 pyproject L45 声明**（pydantic L35、sqlalchemy L42 亦已声明），前文 G9/§12「无 redis」错误；未声明的只有 fastapi/uvicorn。③ Python 基线 `>=3.10`（L10），CI 矩阵 3.10/3.11/3.12（tests.yml L16）。
- **关键外部取证**：FastAPI 最新 **0.165.0**、上游 master `requires-python>=3.11`（发布说明「Drop support for Python 3.10」），而 **0.139.2 仍 >=3.10**（S42）；uvicorn **0.54.0**（>=3.10），且官方明示 **uvloop 不支持 Windows/PyPy**、`uvicorn[standard]` 是「if possible」（S43）；redis-py **8.1.0**（>=3.10，含 async）；prometheus-client **0.26.0**（2026-07-25，>=3.9，S46）；Redis **Pub/Sub = at-most-once**（原文「forever lost」，S45）vs **Streams = at-least-once**（XADD/XACK v5.0、XAUTOCLAIM v6.2，S44）；Starlette WS 支持 subprotocol 鉴权/denial response（S48）。
- **初始建议（Q14 裁决后已被推翻，保留为分析记录）**：**Phase 0 单 worker**（FastAPI+uvicorn + `EventLog` seq/snapshot/delta + SQLite outbox relay；运行时不需要 Redis 服务）→ **Phase 1 多 worker**（行情 **Pub/Sub** 广播、订单 **Streams 消费组 + XACK/XAUTOCLAIM**；`--workers N`；连接状态入 Redis）。依据：F7「行情可丢、订单不可丢」与两种 Redis 原语语义一一对应。
- **本仓可复用资产**：`EventLog` 已有单调 `seq`、`read/replay/subscribe`、JSONL（event_log.py L112-133/L153-193/L236-252）；但 `_lock` 是 `threading.RLock`（L123），**仅进程内线程安全** → 多进程写同一 JSONL 不安全，是 Q18 拆「单实例交易/账本进程」的直接原因。
- **待裁决**：无（Q12/Q15-Q20 已于 §22 关闭）；仅 Q5-Q7 的数值/映射留 Step 3。
- **Q13 裁决（2026-11-22 用户确认）**：**全局升到 Python >=3.11**。依据：**Python 3.10 已于 2026-10-01 EOL**（[devguide S50](https://devguide.python.org/versions/)）；FastAPI 上游要求 >=3.11（S42）；3.11 仍在 security 支持期（至 2027-10）。实施影响（需单列小任务，不得在 Step 3 静默改）：`pyproject` `requires-python=">=3.11"` + classifiers 去 3.10 + black `target-version` 去 py310 + mypy `python_version="3.11"`；CI 矩阵 3.10/3.11/3.12 → **3.11/3.12**；依赖 `fastapi>=0.165.0`、`pydantic>=2.9.0`；既有 1300 测试在 3.11/3.12 重跑并更新基线；QMT `[qmt]` 独立 venv 不受影响。
- **Q14 专项（§20，2026-11-22）**：外部锚点 **S51**「Redis is not officially supported on Windows」需 WSL2；**S52**「uvicorn workers are separate OS processes with isolated memory；跨 worker 广播必须 Redis pub/sub，约 +1ms」；**F7 L228** A股 L1 3s + 事件循环只做解析/入队 → 总线延迟非瓶颈；仓内硬约束 **SQLite 单写者 `.lock`（O_EXCL）** 与 **EventLog `RLock` 仅进程内** → N worker 不能各自持有账本。**对比结论**：Full 的唯一独占收益是横向扩展/多机，且需拆单写者进程 + Redis 运维；Phase 0 不牺牲延迟、兼容单写者、实现成本最低。**证据指向 Phase 0 单 worker**；**用户裁决（2026-11-22）：直接 F7 全量多 worker**（§20.6）——与 F7 原文一致，但引入 **G16（P1）**：SQLite `.lock` 单写者使第 2 个 worker 启动失败，必须拆「单实例交易/账本进程 + N 个无状态 API/WS worker」（或 store 只读模式）；**G17**：Windows 无官方 Redis（需 WSL2/Docker）+ EventLog 不得多进程共写。新增 **§21 架构约束** 与 **Q18-Q20**（进程拆分 / REST 读路径 / Redis 运行与 CI）；Phase 0 仅保留 FakeBus 测试替身。
- **§22 剩余裁决缺口（2026-11-22）**：以学术/官方锚点逐项裁决，**Q12/Q15-Q20 全部关闭**——**Q18/G16**：单实例交易/账本进程 + N 无状态 API/WS worker，不用 leader election（Helland「实体单机单所有者」S54 + SQLite 单写者/WAL S53/S2）；**Q20/G17**：本地 Docker Desktop(WSL2) + `redis:7`、CI Ubuntu `services: redis`、单测 FakeBus（S51/S56）；**Q19**：同机只读 SQLite（`mode=ro`/`query_only`，跳过 `.lock`）、跨机内部 API，不建 Redis 读模型（S53/S55）；**Q15**：API Key + `hmac.compare_digest`、JWT 预留（RFC 8725）、WS 短时 ticket/子协议（S57/S58）；**Q16**：TLS 全启用（含 loopback）、TLS1.3/1.2、禁用 1.0/1.1（S59）；**Q17**：prometheus-client + 四黄金信号 + 领域指标、JSON 日志、不上 Grafana（S60/S61）；**Q12**：撤单优先通道 + 保留槽位 + 显式 deferred，不绕过 CTP 物理限额（RTS 6 / CME COD / Binance + S21）；**Q5-Q7** 依据已足、数值/映射留 Step 3。新增 S53-S61。
- **Step 2 二轮复审（2026-11-22，GLM-5.3-Flash ≠ DeepSeek-V4.1-Flash，覆盖 §19-§22）**：[REVIEW_p054_step2_research.md §8](REVIEW_p054_step2_research.md)——E3 锚点 **8/8 属实**（pyproject L10/35/42/45、tests.yml L16、ledger_store L49-51、event_log L123/L115、gateway L407-409、F7 行号）；S42-S61 抽检：S42 master pyproject/S43/S44/S45/S46/S50/S51/S56/S57-S60 直取逐字 ✅，S42「Drop 3.10」引句与 S61 为摘要（doc 已标注）；口径保真（Q13/Q14 用户裁决记录忠实、D14 修正、F7 对齐）✅。**结论 0 P1 / 2 P2 / 5 P3，有条件通过**：**P2 = F-R2-1**（§21.1 拓扑图订单事件「消费组直连 worker」与 §19.9「消费组=负载均衡非广播」自相矛盾 → 跨 worker 广播一致性验收不可达，须改图：① 单一消费组处理后由 relay Pub/Sub 广播全 worker，或 ② 每 worker 独立 group）+ **F-R2-2**（§7.2「首发单 worker」与 §10 Q4 行未随 Q14=Full 更新）；P3 = F-R2-3（`fastapi<0.140` 上界与「Drop 3.10」版本号未取证）、F-R2-4（§19.9 结论先行残留 + §21.1 图注「Redis 快照」与 Q19 矛盾）、F-R2-5（PROGRESS §3.61 计数：§0 十一条→12、G1-G15→G1-G17、S1-S41→S1-S61、Q1-Q12→Q1-Q20）、F-R2-6（§19.1 引注「§12/G9」应为「§3 G9 与 §7.2」）、F-R2-7（§22.3 WAL 只读 `-shm` 条件未取证 + **pydantic 实际被 [config_v2.py L29](../core/config_v2.py#L29) 使用，Q13 升级 >=2.9.0 须纳入回归范围**）。**F-R2-1/F-R2-2 修复前不得进入 Step 3**（门禁 b）；复审者仅标记未改写（RULE-5）。
- **Step 2 二轮复审修复完成（2026-11-22）**：7/7 闭环——F-R2-1 §21.1 拓扑图改「Streams 单一消费者处理后经 Pub/Sub 扇出全 worker」+ 扇出路径注解；F-R2-2 §7.2 与 §10 Q4 改 Q14=Full 口径（§12 三处交叉引用同步）；F-R2-3 §19.3 选项 B 标 `<0.140` 未取证 + S42「Drop 3.10」引句标无版本号（§8/§19.12/§19.1 三处）；F-R2-4 §19.9 结论先行改 Full + §21.1 图注删「Redis 快照」；F-R2-5 §3.61 计数改 §0 十二条 / G1-G17 / S1-S61 / Q1-Q20；F-R2-6 §19.1 引注改「§3 G9 与 §7.2」；F-R2-7 §22.3 补 WAL `-shm`/`-wal` 前提 + §19.3 补 pydantic 实际使用（config_v2.py L29）与回归范围。核验回执见 [REVIEW §8.7](REVIEW_p054_step2_research.md)。**Step 2 关闭**。
- **Step 2 修复定点复验通过（2026-11-22，GLM-5.3-Flash ≠ 修复执行 DeepSeek-V4.1-Flash，第三轮异构）**：[REVIEW §9](REVIEW_p054_step2_research.md)——7/7 修复位点与回执一致（§7.2/§10 Q4/§12 三处/§19.1/§19.3/§19.9/§21.1/§22.3/PROGRESS L2908；config_v2.py L29 独立重放）；残留扫描无有效旧口径（「首发」3 处、「单 worker」13 处均为否定句/被拒方案/产品事实/历史记录）；新发现 **0 P1 / 0 P2 / 2 P3**——F-R3-1「入账」术语误用 ×2（§21.1 图与 §10 Q4：入账发生在 SQLite 组合写事务，Streams 消费侧仅为 at-least-once 投递桥接）**已由复验方顺手修正**；F-R3-2 §8.7 回执残留枚举不全（结论不受影响）登记 → **Step 2 维持关闭**。
- **下一步**：Step 3 DESIGN（含 Python 3.11 基线调整任务、单写者进程拆分、Redis/CI 方案、鉴权/TLS/指标落地、Q5-Q7 数值）。**未获授权不提交。**

### 3.63 P-054 Step 3 DESIGN：服务层工程定案（2026-11-22）

- **交付**：[DESIGN_p054_service_layer.md](DESIGN_p054_service_layer.md)——§0 裁决记录（0.1 继承 13 项用户裁决 / 0.2 Step 3 新增 10 项定案 + 实施排期（11 行）/ 0.3 不改写契约）/ §1 目标与非目标 / §2 进程拓扑 + 19 模块清单 + 分层规则 / §3 数据契约（SQLite schema v2 + 迁移、事件目录 7 类、Redis 键、WS 帧、11 个 REST 端点、`ServiceSettings`）/ §4 **D1-D19**（Step 4 后扩为 D20）/ §5 阈值默认值 / §6 **I1-I16**（Step 4 后扩为 I17）/ §7 测试映射 120 例 / 10 文件 + 门禁目标 / §8 十项偏差 / §9 九项风险 / §10 出口条件 + **B0-B6** 实施批次 / §11 状态链。**零代码变更、零提交**。
- **Step 3 定案要点**：Q1 外发事件 7 类（accepted/rejected/canceled/cancel_rejected/status/fill/reconcile）；Q5 退避 1.0s·×2·封顶 5.0s·5 次·Full Jitter；Q6 trades/orders fail-closed、positions 降级 `degraded_positions`；Q7 巡检与启动恢复共用同一调度器（6s）；WS 序号 = `outbox.seq`、快照水位同事务 `MAX(seq)`；重连一律 snapshot（偏差 §8-4，避免非事件化变更漏状态）；ticket 用 Redis `SET NX EX 30` + `GETDEL` 单次；outbox 已发送保留 7 天；REST 唯一写端点 `broadcast-pause`（admin，不含下单/撤单）。
- **架构定案**：单实例交易/账本进程（唯一 writer + relay + Streams 单消费者 + EventLog 写入）+ N 无状态 API/WS worker（`mode=ro` 只读 SQLite + 订阅 Pub/Sub）；订单/成交 = outbox → Streams → 单消费者 → **Pub/Sub 扇出**；行情 = Pub/Sub 可丢；FTD 6/s（`ftd_reserve=1` 保留给 cancel）+ order-flow `2×internal`（`reserve_cancel=1`）；`cancel_ex()` 显式拒绝 + `order.cancel_rejected` 事件。
- **契约变更（批内）**：`LedgerStore` 新增 8 组方法（组合写/`pending_outbox(limit)`/`mark_sent(seq)`/`outbox_after`/`max_outbox_seq`/`purge_outbox`/inbox/meta/snapshot/read_only）；`append_outbox` 改收 `Sequence[OutboxEvent]`；`OrderRecord` 追加 `event_version=0` 并由 `transition()` 递增；`cancel()` bool 语义保留、新增 `cancel_ex()`。
- **测试与门禁目标（Step 9 实测回填，不预填）**：10 文件 **120 例**；pytest 1300→**1420** / golden 22 不变 / mypy 141→**156（Step 4 修正为 157，含 scripts）** / black 283→**309** / `tests/*.py` 141→**151** / `core/*.py` 51 不变 / `live/*.py` 16→**19** / `services/*.py` 0→**12**。
- **十项偏差已登记**：行情 Streams→Pub/Sub、uvloop→Windows asyncio、REST 可写收窄、delta-only 续传改 snapshot、3 个 store 签名变更、`event_version` 字段、`cancel_ex`、Q10 不改造、Python 3.11 单列 B0、WAL 只读 `-shm` 前提（**已由 §3.64 补充调研取证**，Plan B 内部 API 保留）。
- **实施批次**：B0 基线（Python 3.11 + `[services]` extra，独立前置）→ B1 store v2 → B2 流控前置包 → B3 事件发射 → B4 服务层骨架 → B5 运行时（WS/relay/consumer）→ B6 端到端 + 基准。
- **下一步**：Step 4 设计异构复审（reviewer ≠ author，重点核对 D1-D19 与 P-053 契约边界、§3 迁移可逆性、I1-I16 可测性）。**未获授权不提交。**

### 3.64 P-054 Step 3 风险补充调研：WAL 只读 / TLS 最低版本（2026-11-22）

- **交付**：[RESEARCH_p054_risk_anchors.md](RESEARCH_p054_risk_anchors.md)——§0 结论 / §1 题干 / §2 R1（WAL 只读一手原文、锚点 S62-S67、失败签名、方案 A/B/C、preflight 规格、验收探针）/ §3 R2（uvicorn 0.54.0 源码 + 官方文档、锚点 S68-S72、方案 A-D、factory 规格、验收探针）/ §4 DESIGN 回写点 / §5 来源 S62-S72 / §6 状态链。**零代码变更、零提交**。
- **R1 裁决（已取证，S62/S63/S65）**：SQLite 官方 WAL 只读三条件——① `-shm`/`-wal` 已存在且可读；② 数据库目录可写（可创建 `-shm`/`-wal`）；③ 数据库 immutable。本仓交易进程持续写 → **禁用 `immutable=1`**（官方警告错误结果/`SQLITE_CORRUPT`）。**方案 = `mode=ro` + `query_only=ON` + 「同机/同用户/目录可写」前提 + 启动 preflight（`journal_mode=='wal'` + 一次 `MAX(seq)` 读）+ 三条修复路径；失败走 Plan B 内部 API。** 另取证 WAL wal-index 在共享内存、官方明确「所有读者必须同机」「不支持网络文件系统」→ **Q19 跨机边界由工程建议升级为官方硬约束**。
- **R2 裁决（已关闭，S68-S72）**：uvicorn **0.54.0** `config.py` 已提供 `ssl_context_factory`（构造器参数，L218），官方文档明确其用途含「bumping `minimum_version`」并给出设 `TLSv1_3` 的示例；factory 在每个 worker 内调用、**必须可 pickle**（top-level 函数）。**方案 = factory 显式设 `minimum_version=TLSv1_2` + `maximum_version=MAXIMUM_SUPPORTED` + AEAD-only cipher + 启动断言（`minimum_version` / `get_ciphers()` 协议集合 / `pickle.dumps`）；Python 3.11 的 `PROTOCOL_TLS_SERVER` 默认最低 TLS1.2 作为第二层**（Python 3.10 What's New）。不再依赖 cipher 串间接排除 1.0/1.1。
- **回写落点**：DESIGN §3.8 新增 `tls_ciphers`；§4 **D15** 改 factory 方案；§5 拆「TLS 最低/最高版本 + cipher 串」两行；§6 **I14** 验证方式改 factory 断言 + 拒绝握手；§8 #10 由「未取证」改「已取证」；§9 **R1 已缓解 / R2 已关闭**；§10.2 B0/B1/B4/B6 补 TLS 默认确认、preflight、factory、握手负例；§11 状态链；RESEARCH §22.3 同步「已取证」。测试仍 **120 例**（preflight 计入 `ledger_store_atomic`、TLS factory 计入 `api_auth`，不改变用例总数与门禁目标）。
- **下一步**：Step 4 设计异构复审（在原有核对项上增加：R1 部署前提是否可执行、R2 factory 在 `--workers>1` 下的 pickle/每 worker 行为、preflight 失败路径是否显式）。**未获授权不提交。**

### 3.65 P-054 Step 4 设计异构复审首轮（2026-11-22）

- **交付**：[REVIEW_p054_step4_design.md](REVIEW_p054_step4_design.md)（基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，RULE-5 异构 ✅；复审者仅标记未改写）。方法 = E3 锚点逐条重放 + S62-S72 独立直取 + 口径保真 + 门禁算术扫描 + 可实施性推演（「Step 5 拿到即可落码」准绳）。
- **重放**：代码锚点 **13/13 属实**（Protocol 8+1 方法、outbox 旧签名、cancel/cancel_all 返回类型、`Ledger._append` store 结果被忽略、CTP 能力声明 L58-61、start 恢复序、`check_same_thread=True`、EventLog 500/RLock、pyproject 三依赖、OrderRecord 无 version、CI mypy 含 scripts）；外部锚点 S62-S72 **全部 T1 且本会话直取**（WAL 三条件/immutable 警告/sqlite3 mode=ro/uvicorn 0.54.0 config.py L104-L124+L218/factory pickle 约束/TLS1.2 默认），S42-S61 复用二轮结论；口径保真（Q8-Q20 逐条一致、Q5-Q7 授权范围内定案、D16 边界转移登记、I8 默认路径、WS 水位竞态推演无重无漏）✅。
- **结论 0 P1 / 4 P2 / 6 P3，有条件通过**——**P2 = F-D1**（API worker 只读 SQLite 访问模型未定：`check_same_thread=True` + FastAPI 线程池组合、连接生命周期未设计）+ **F-D2**（交易进程并发模型未定：relay/consumer/heartbeat/scheduler/gateway 的线程结构、writer 连接线程亲和、1s heartbeat × synchronous=FULL 的 fsync 代价）+ **F-D3**（D11 `cancel_all` 返回 `{requested,submitted,deferred,rejected}` 与 §0.3/I8「1300 全绿」矛盾且未列入 §8 偏差——二选一：保留 int 或登记变更 + 修正 I8）+ **F-D4**（Ledger 侧组合写路径未设计：`apply_fill` 双分录+事件的调用链、内存与 store 原子写的协作/失败回滚、`_append` 返回值忽略的分叉）。P3 = F-D5（mypy 156→157：CI mypy 含 scripts，bench 脚本 +1；§0.2 表 11 行 vs PROGRESS「10 项」）+ F-D6（market_gateway 进程归属）+ F-D7（TicketStore Protocol 缺失，FakeBus 下 ticket 用例）+ F-D8（/api/orders 过滤无只读查询方法）+ F-D9（preflight 错误分类缺「库未初始化」）+ F-D10（S62-S72 编号空间分裂于 risk_anchors）。**F-D1~F-D4 修复前不得进入 Step 5**（门禁 b）。
- **下一步**：作者修复 F-D1~F-D4（含 F-D5~F-D10 顺手）→ 复审复核/二轮 → Step 4 关闭 → Step 5 IMPL。**未获授权不提交。**

### 3.66 P-054 Step 4 复审修复与关闭（2026-11-22）

- **回执**：[REVIEW_p054_step4_design.md §8](REVIEW_p054_step4_design.md)——10 项发现（4 P2 + 6 P3）复核 **全部属实**，作者基座 DeepSeek-V4.1-Flash ≠ 复审基座 GLM-5.3-Flash，逐项记录落点与自检方式；§5 原始发现保留不改写（RULE-5 单向）。
- **P2 修复**：**F-D1/F-D2** → DESIGN 新增 **§2.4 进程内并发与连接模型**（交易进程 = 主线程 + relay/consumer/heartbeat 三守护线程；writer/reader 连接 `check_same_thread=False` + 各自 RLock；心跳改 **Redis TTL**（`p054:trading:heartbeat` / `p054:consumer:heartbeat`，EX 10），`meta` 只留 schema_version/recovery_state，消除每秒 fsync 与写锁争用）+ 新增 **D20**；**F-D3** → D11 保留 `cancel_all() -> int`（P-053 契约不变），新增 `cancel_all_ex() -> CancelAllReport`（requested/submitted/deferred/rejected），§0.3/I8 原样成立、无新增偏差；**F-D4** → §3.3 新增「Ledger 侧写入契约」（store-first/memory-second 四步、重复预检 → False、事务成功后才更新内存、`apply_fill(..., outbox_events=...)`、事件由 gateway 组装）+ 新增 **I17**。
- **P3 修复/登记**：F-D5 mypy 141→**157**（+3 live +12 services +1 scripts）并同步 §10.1，PROGRESS 口径改「10 项定案 + 实施排期（11 行）」；F-D6 market_gateway **独立入口 `python -m services.market_gateway`（推荐）+ `--embedded`**；F-D7 auth 增 **`TicketStore` Protocol + Redis/InMemory 两实现**（FakeBus/单测可测 ticket 单次/过期）；F-D8 `/api/orders` 明确 **`load_orders()` 内存过滤**（>1 万单再引 SQL 过滤）；F-D9 risk_anchors §2.5 preflight 改 **`StoreReadOnlyError.reason` 四分类**（permission/uninitialized/not_wal/internal_api_required）+ 消息映射，DESIGN §3.3 同步；F-D10 risk_anchors §5 声明 S62-S72 **唯一定义在该表、后续从 S73 起**，RESEARCH §8 注同步。
- **一致性**：D/I 编号扩为 **D1-D20 / I1-I17**，§10.1 Step 5/7/9 同步；测试仍 **120 例 / 10 文件**（I17 故障注入计入 atomic 16、心跳 TTL 计入 health 8，不改变总数）；black 309 不变；门禁 (b) 唯一 CONFLICT（F-D3）消除 → **Step 4 关闭**。
- **下一步**：Step 5 IMPL（B0-B6 逐批：`live/events.py`、`flow_control.py`、`query_scheduler.py`、store v2、gateway 接线、services 12 模块、`scripts/p054_bench_ws.py` 的逐处代码 + C 澄清 + 120 例映射）。**未获授权不提交。**

### 3.67 P-054 Step 4 二轮异构复审通过（2026-11-22）

- **交付**：[REVIEW_p054_step4_design.md §9](REVIEW_p054_step4_design.md)（复审基座 GLM-5.3-Flash ≠ 修复执行基座 DeepSeek-V4.1-Flash，异构 ✅；复审方仅标记 + 顺手修正 P3 措辞，不改写 §8 回执）。
- **重放**：修复落点 **10/10 与回执一致**——F-D1/F-D2（§2.4 并发与连接模型 + D20 + Redis TTL 心跳）、F-D3（cancel_all int 保留 + `cancel_all_ex`）、F-D4（Ledger store-first + I17；**关联面补核验**：`reserve/release/settle_reserve` 只改内存不触 store，ledger.py L63-84，store-first 范围自洽）、F-D5（mypy 157 无残留）、F-D6（market_gateway 独立入口/--embedded）、F-D7（TicketStore 双实现）、F-D8（内存过滤口径）、F-D9（preflight 四分类双侧同步）、F-D10（S 编号唯一归属）。
- **残留扫描**：meta 旧心跳键 / `SELECT 1` / mypy 156 / cancel_all 旧口径均 0 残留。
- **新发现 0 P1 / 0 P2**；**P3 ×5 顺手修正**——O-R2-1 §3.5 心跳写方统一为 heartbeat 线程、O-R2-2 §2.4 meta 键补 `recovery_ts`、O-R2-3 risk_anchors §2.6 与 DESIGN §9-R1 改「按 reason 给出修复路径」、O-R2-4 §3.2 加落点归属注（StoreReadOnlyError/OutboxEventConflict→ledger_store、CancelAllReport→gateway）、O-R2-5 ~~主线程内联调度阻塞 poll~~（**登记**：巡检每次查询最多阻塞 ~1s，自用可接受，留 Step 5 确认）；O-R2-6 `internal_api_required` 为 Plan B 预留（登记：本批无配置入口）；O-R2-7 §8 回执与 §5 一一对应核对 ✅。
- **出口**：门禁 (a)-(d) 全过、CONFLICT = 0 → **Step 4 维持关闭**，进入 Step 5 IMPL。**未获授权不提交。**

### 3.68 P-054 Step 5 IMPL：实施方案（2026-11-22）

- **交付**：[IMPL_p054_service_layer.md](IMPL_p054_service_layer.md)——§1 变更总览（26 项：B0 3 项 / live 9 项（3 新 + 6 改）/ services 12 新 / 脚本 1 / 测试 10）/ §2 **C-1~C-21** IMPL 澄清 / §3 逐处代码（含精确行号锚点）/ §4 测试映射 120 例 / 10 文件 / §5 **D-1~D-15** 偏差与补齐 / §6 B0-B6 实施顺序 / §7 Step 6 复审输入。**零代码变更、零提交**。
- **B0 口径**：`requires-python>=3.11`、classifiers 去 3.10、`pydantic>=2.9.0`、`[services]` extra（fastapi>=0.165.0,<1.0 / uvicorn>=0.54.0 / websockets>=12 / prometheus-client>=0.26.0）、black target py311/312、CI 矩阵 3.11/3.12、mypy 命令加 `services`、`uv lock` 重生成。
- **关键澄清**：C-2 迁移单事务 + `ORDER BY rowid` 保序 + 幂等；C-3 组合写先业务后事件、`OutboxEventConflict` 整体回滚；C-4 PUBLISH→mark_inbox→XACK 的 at-least-once 窗口；C-5 writer/reader 双锁参数；C-6 preflight 四分类；C-7/C-8 整秒窗 FTD（6/s、reserve 1 仅 cancel）与 order-flow（2×internal、submit 不可用保留槽）；C-9 仅本地未发出退还；C-10 Full Jitter 公式与单在途；C-11 启动 3 查询走 scheduler + `startup_ftd_instructions=2` best-effort；C-12 `event_id`/`event_version`（accepted 从 v1 起）；C-13 Ledger store-first 五步（含 `settle_reserve` 纯计算化）；C-14 gateway 5 处组合写替换表；C-15 WS 注册-快照-过滤；C-16 ticket 单次/角色/限流/脱敏；C-17 TLS factory + 三断言 + pickle；C-18 Redis 心跳与 ready reasons；C-19 **metrics 多 worker 用 `PROMETHEUS_MULTIPROC_DIR` + MultiProcessCollector（gauge livesum）**；C-20 JSON 日志/信号退出；C-21 测试基建不新增辅助文件（防 `tests/*.py` 计数漂移）。
- **偏差登记（Step 6 复核）**：D-1 `CancelAllReport` 落 gateway；D-2 `StoreReadOnlyError` 落 ledger_store；D-3 `apply_fill` 新关键字有默认；D-4 删除私有 `_append`；D-5 gateway 新参数全默认；D-6 `_throttle_query` 保留；D-7 恢复序 lambda 包装；D-8 bridge 分支 deferred/rejected 为空；D-9 FTD startup 预扣；D-10 metrics 多进程模式；D-11 `TicketStore` Protocol 落 contracts；D-12 orders 内存过滤；D-13 broadcast-pause 经 Redis 广播；D-14 测试 fixture 追加 conftest；D-15 多进程环境变量仅 api_worker 设置。
- **实施顺序**：B0 基线 → B1 store v2（A 16 + B 12）→ B2 流控（D 16 + E 12）→ B3 事件/Ledger（C 10）→ B4 服务层（F 12 + I 8）→ B5 运行时（G 16 + H 12）→ B6 端到端（J 6）+ 基准。每批红→绿→全量回归；**B0 之外不得改依赖**。
- **下一步**：Step 6 IMPL 异构复审（重点：C-1~C-21 可执行性、D-1~D-15、行号锚点、120 例与门禁算术闭合、R1 Windows ACL 测试策略、metrics 多 worker 隔离）。**未获授权不提交。**

### 3.69 P-054 Step 6 IMPL 异构复审首轮：未通过（2026-11-22）

- **交付**：[REVIEW_p054_step6_impl.md](REVIEW_p054_step6_impl.md)（基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，RULE-5 异构 ✅；仅标记未改写）。方法 = E3 锚点重放 13 组全命中 + C-1~C-21 按文落码推演 + D-1~D-15 核对 + 关联面读码（resume/_seen、transition 同态分支、mock.query_trades、test_t9）。
- **结论 1 P1 / 9 P2 / 5 P3，未通过**——**F-I1（P1）恢复序幂等前提失效**：`resume._seen` 存 entry_id（"fill:fk"）而 `apply_fill` 去重用裸 fill_key（"fk"）（ledger.py L97/L116 vs L220）→ CTP 重启后 query_trades 回放成交会重复入账（内存现金再扣 + 持仓翻倍，store 写冲突被吞）；P-053 未暴露仅因 mock.query_trades 恒 []（mock.py L97-98）且 test_t9 不回放成交；P-054 CTP 接线必然触发，须在 B3 C-13 一并修复。**P2 ×9**：F-I2 accepted 版本漂移（C-12 自相矛盾「初始 0？」+ 同态分支 v0/v1/v2 不定，违反模板 v1）；F-I3 事件类型错配（fill 路径挂 order.status 无 record 依据；cancel_ex 把 PENDING_CANCEL 误标 order.canceled）；F-I4 pre_trade_check 拒绝泄漏预算（C-9 清单不含）+ 顺序与 D9 相反未登记；F-I5 全新库迁移崩溃（cols 空 → ALTER no such table；meta 表前置读取）；F-I6 reconcile.completed attempt 重启归零 → OutboxEventConflict 崩溃（6s 巡检全量发事件）；F-I7 同步线程 × async RedisBus 桥接未定义（RuntimeError）；F-I8 CI 未装 [services]（仍 .[dev] → services 测试/mypy 全红）；F-I9 broadcast-pause 链路断裂（§3.5 无 p054:admin、§3.18 订阅缺频道）。**P3 ×5**：O-I1 mutate 枚举漏 `_seen`/`_reserves`；O-I2 同态迁移应跳过组合写与事件；O-I3 恢复序 fill 是否带事件未定；O-I4 cancel_ex 顺序与 not_found/terminal 事件范围；O-I5 门禁算术 ✅ 复核闭合。**F-I1~F-I9 修复前不得进入 Step 9**（门禁 a/b）。
- **下一步**：作者修复 F-I1~F-I9（O-I1~O-I5 顺手；F-I1 修复须含 resume→同 fill 重放回归测试）→ 复核/二轮 → Step 6 关闭 → Step 9 TDD 落码。**未获授权不提交。**

### 3.70 P-054 Step 6 复审修复回写（2026-11-22）

- **回执**：[REVIEW_p054_step6_impl.md §7](REVIEW_p054_step6_impl.md)——10 项发现（1 P1 + 9 P2）复核**全部属实**，作者基座 DeepSeek-V4.1-Flash ≠ 复审基座 GLM-5.3-Flash；§4 原始发现保留不改写（RULE-5 单向）。
- **P1 修复（F-I1）**：`apply_fill` 去重与登记统一为 canonical `fill:{fill_key}`（与 `resume` 的 `_seen={entry_id}` 对齐），IMPL C-13/§3.8 回写；A 组新增「resume 后重放同 fill_key → False 且 cash/positions 不变」回归——修复「CTP 重启回放成交 → 重复入账（现金再扣/持仓翻倍）」并在 P-053 潜伏的缺陷。
- **P2 修复 ×9**：F-I2 accepted 固定 v1（builder 显式版本）；F-I3 事件按阶段映射（fill 只发 `fill.applied`；撤单成功 `order.status(PENDING_CANCEL)`）；F-I4 预算移到 `pre_trade_check` 之后（本地拒绝不耗槽位）；F-I5 迁移三分支（全新/v1/v2）+ meta 表判存；**F-I6 `reconcile.completed` 移出 outbox（事件集 7→6 类，DESIGN Q1/D5/§3.4/§7 同步）**；F-I7 新增 `SyncRedisBus` 供交易进程三线程（API/WS 仍 Async）；F-I8 CI 安装 `.[dev,services]`；F-I9 新增 `p054:admin` 频道与订阅 handler。
- **P3 处理 ×5**：O-I1 mutate 补 `_seen`/`_reserves`；O-I2 同态不写库不发事件；O-I3 恢复序 fill 带事件；O-I4 cancel_ex 顺序与事件范围；O-I5 门禁算术复核 ✅。
- **一致性**：IMPL 新增 **D-16~D-20**；§3.2 无 `reconcile_event`；§1 事件 6 类；§4 C 组改 6 类覆盖、A 组加 F-I1 回归；DESIGN §2.4/§3.4/§3.5/D5/D20/§7/B3/§11 同步；测试仍 120 例，门禁目标不变。
- **下一步**：复审方复核 §7 回执（重点：F-I1 canonical 化与 resume 对齐、F-I6 事件集缩减后 C 组覆盖仍足 10 例、F-I7 Sync/Async 双总线边界）→ 通过后 **Step 6 关闭** → Step 7 CHECKLIST。**未获授权不提交。**

### 3.71 P-054 Step 6 复核回执通过：Step 6 关闭（2026-11-22）

- **交付**：[REVIEW_p054_step6_impl.md §8](REVIEW_p054_step6_impl.md)——复核基座 GLM-5.3-Flash（= 首轮复审基座，≠ 修复执行基座 DeepSeek-V4.1-Flash → 对修复而言异构成立）。
- **修复落盘重放 10/10 ✅**：F-I1（C-13 canonical `fill:{fill_key}` + mutate 含 `_seen` + A 组 resume 回归）/ F-I2（accepted `version=1` 显式固定）/ F-I3（fill 只发 `fill.applied`、撤单成功 `order.status(PENDING_CANCEL)`）/ F-I4（预算在 `pre_trade_check` 之后）/ F-I5（迁移三分支 + meta 判表）/ F-I6（IMPL+DESIGN 全部同步 6 类）/ F-I7（`SyncRedisBus` 双包装、三线程用 sync）/ F-I8（`.[dev,services]`）/ F-I9（`p054:admin` 端点+订阅+键表）/ O-I1~O-I5。
- **残留扫描**：`replace(rec, event_version` / 「初始 0」/ IMPL「7 类」/ 「reconcile_event」均 0 残留；**顺手修正 ×2**——① DESIGN §3.2 删除残留 `RECONCILE_COMPLETED` 常量行；② IMPL C-12「真实迁移后 ≥2」改为「随真实迁移递增；事件名不同，与固定 v1 无冲突」。
- **关联面读码**：`resume._seen={entry_id}` 与 canonical 对齐后重启回放同 fill 必命中去重 → 现金/持仓不变；`mock.query_trades` 恒空不再掩盖该路径（A 组回归覆盖）。
- **出口判定**：0 P1 / 0 P2（门禁 a/b 维持）→ **Step 6 关闭（2026-11-22）**；测试仍 120 例 / 10 文件，门禁目标不变（1420/22/157/309/151/19/12）。
- **下一步**：Step 7 CHECKLIST（120 例 + I1-I17 + D1-D20 落成断言，门禁目标不预填实测值）→ Step 8 一致性 → Step 9 TDD 落码（B0-B6）→ Step 10 验收。**未获授权不提交。**

### 3.72 P-054 Step 7 CHECKLIST：88 项断言落成（2026-11-22）

- **交付**：[CHECKLIST_p054_service_layer.md](CHECKLIST_p054_service_layer.md)——六组共 **88 项**：M18（模块与代码：B0 基线 + 3 个 live 新模块 + 6 个 live 改造 + 11 个 services 文件 + 基准脚本 + 零改动/分层守卫）+ T10（10 文件 / 120 例，A-J 组）+ C8（门禁）+ I17（I1-I17）+ D20（D1-D20）+ F15（F-I1~F-I9 + O-I1~O-I5）。
- **用例映射**：A 16（atomic，含 F-I1 resume 回归与 I17 回滚）+ B 12（migration，三分支）+ C 10（emission，6 类）+ D 16（flow）+ E 12（scheduler）+ F 12（api_auth，TLS factory 三断言）+ G 16（ws）+ H 12（relay/consumer）+ HM 8（health/metrics）+ J 6（end-to-end）= **120**；合计 1300+120 = **1420**。
- **门禁口径**：基线 @`7f01b84` = 1300/22/141·0/283/141/51/16/0 → 目标 1420/22/157·0/309/151/51/19/12 + `uv lock --check`；实测列全部 `[待 Step 9]`（RULE-1 禁预填）。
- **口径澄清**：① F-I3 含两个独立子问题（fill 错挂 status / cancel 误标 canceled）→ F 组按 15 行核对，与 REVIEW §4 标题「1 P1/9 P2/5 P3」一致；② IMPL §4 的 health 组号 I1-I8 在 CHECKLIST 记 **HM1-HM8**，避免与不变式 I1-I17 混淆（用例数不变）；③ `CancelAllReport` 落 `live/gateway.py`（D-1）。
- **Step 7 约束**：本步零 `.py` 变更、零提交；D-14 测试辅助优先追加 `tests/conftest.py`，若新建文件须同步修正文件计数目标并登记；R1 preflight 平台 skip 必须在实测列写明原因（不得静默 skip）。
- **下一步**：Step 8 四文档一致性（RESEARCH/DESIGN/IMPL/CHECKLIST 交叉核对 120 例计数、D/I 编号链、6 类事件口径、门禁算术）→ Step 9 TDD 落码（B0-B6）。**未获授权不提交。**

### 3.73 P-054 Step 8 四文档一致性通过（2026-11-22，GLM-5.3-Flash 异构 ✅）

- **核对基座**：GLM-5.3-Flash（≠ CHECKLIST/IMPL 作者 DeepSeek-V4.1-Flash）→ 异构成立。
- **通过项（12 类交叉核对）**：① 120 例分文件计数（DESIGN §7 = IMPL §4 = CHECKLIST T1-T10：16+12+10+16+12+12+16+12+8+6=120，B0-B6 退出条件 28+28+10+20+28+6=120 双向一致）；② 门禁算术闭合（1300+120=1420 / 141+16=157（live3+services12+scripts1）/ 283+26=309（3+12+10+1）/ 141+10=151 / 16+3=19 / 0+12=12 / core 51 不变）；③ I1-I17 编号链（DESIGN §6 = CHECKLIST §4，验证方式一致）；④ D1-D20（DESIGN §4 含 D20 = CHECKLIST §5；IMPL D-1~D-20 为独立偏差命名空间不混用）；⑤ **6 类事件口径**（RESEARCH 无「7 类」/`reconcile.completed` 残留；DESIGN §3.4/Q1/D5 = IMPL C-12/C-14/D-16 = CHECKLIST M2/T3/F7）；⑥ F7 验收四项挂载（RESEARCH §7.3 → T1 崩溃探针 / T8 at-least-once / T5 启动恢复 / T1 resume 幂等回归）；⑦ 裁决链 Q1-Q20（RESEARCH §10/§13-§22 → DESIGN §0.1/§0.2 全收录）；⑧ 阈值默认值（DESIGN §5 = ServiceSettings = CHECKLIST M 组断言）；⑨ Redis 键表（DESIGN §3.5 = IMPL §3.13/§3.16/§3.18/C-18）；⑩ B0-B6 批次与每批铁律一致；⑪ services 12 文件在 CHECKLIST M11-M16 全覆盖；⑫ REST 11 端点 / WS 帧 / 错误码 / 心跳口径一致。
- **P3 顺手修正 ×6**：**R-1** DESIGN §3.2 `OutboxEvent.aggregate_type` 注释残留 `"reconcile"`（+ `aggregate_id` 的 `trade_date`）→ 删（F-I6 后 reconcile 不入 outbox）；**R-2** IMPL §3.16 引用不存在的「C-23」→ 改 **D-12**（内存过滤实际登记处）；**R-3** IMPL §1 #22 引用不存在的「C-22」→ 改 §3.19；**R-4** CHECKLIST M12「频道 `p054:orders`」措辞不精确 → 改「Stream `p054:orders` + Pub/Sub `p054:orders:events`/`p054:market`/`p054:admin`」（对齐 DESIGN §3.5 键表）；**R-5** DESIGN §0.1 补 **Q3/Q4** 两行（批内改造 / relay 载体，RESEARCH §10 已裁决但未收录）；**R-6** DESIGN §2.1 拓扑图 heartbeat「（EX 10，1s）」→「trading（1s）/ consumer（2s）（EX 10）」（对齐 §3.5/C-18 精确口径）。
- **判定**：0 P1 / 0 P2 / 6 P3（全修）→ **Step 8 通过**；CHECKLIST 88 项断言结构不变（实测列仍全部 `[待 Step 9]`）。
- **下一步**：Step 9 TDD 落码（B0→B1→B2→B3→B4→B5→B6，每批红→绿→全量回归；门禁 1420/22/157/309/151/51/19/12 + `uv lock --check`）。**未获授权不提交。**

### 3.74 P-054 Step 9 TDD 落码完成：门禁 1420/22/157/309（2026-11-22）

- **交付**：B0-B6 六批全部落码 + 10 测试文件 **120 例**（A16+B12+C10+D16+E12+F12+G16+H12+HM8+J6），[CHECKLIST_p054 §8](CHECKLIST_p054_service_layer.md) 88 项全部 ✅。
- **新增模块**：`live/{events,flow_control,query_scheduler}.py`；`services/{__init__,contracts,config,bus,auth,metrics,api,api_worker,ws_hub,market_gateway,outbox_relay,trading_worker}.py`（12）；`scripts/p054_bench_ws.py`。
- **改造模块**：`live/{channel,orders,ledger,ledger_store,gateway}.py` + `live/adapters/ctp.py`（FTD 注释）+ `pyproject.toml`（Python 3.11 / `[services]` / `httpx`）+ `tests.yml`（3.11/3.12 + `.[dev,services]` + mypy 含 services）+ `uv.lock`。
- **关键实现**：store v2 迁移三分支 + 组合写 + 只读 preflight 四 reason + 双锁；Ledger store-first + canonical `fill:{fill_key}`；6 类事件（accepted 固定 `v1`、`cancel_rejected` 版本 +1 保唯一）；预算在 `pre_trade_check` 之后且「发送即计」（拒单不退、本地未发出退）；`cancel_ex`/`cancel_all_ex`；`SyncRedisBus`/`AsyncRedisBus`/`InMemoryBus`；API Key + ticket + 429；TLS factory（TLS1.2 下限、AEAD、pickle）；WS snapshot+delta/去重/1013/行情丢旧合并；relay→Streams→consumer→Pub/Sub；心跳 Redis TTL。
- **门禁实测**：pytest **1420 passed**（128.93s）/ `-k golden` **22 passed**（零重录）/ mypy **157 files 0** / black **309 unchanged**（首轮 15 文件格式化）/ `tests/*.py` **151** / `core/*.py` **51** / `live/**/*.py` **19（递归；顶层 14）** / `services/*.py` **12** / `uv lock --check` 退出码 0 / `git status tests/golden` 空。
- **P-054 120 例专项**：`-k p054` = **120 passed, 1300 deselected**。
- **Step 9 实施偏差（已登记 CHECKLIST §9）**：① P-053 T4 回滚探针原始 INSERT 同步 v2 六列（DESIGN §8-5 授权）；② `spec_runner_adapter` mypy 目标 += services（P-024 漂移守卫）；③ `httpx` 加入 `[dev]`（CI TestClient 必需）；④ `live/*.py` 计数口径 = 递归（基线 16 = 顶层 11 + adapters 5）；⑤ 2 处 mypy 局部 `type: ignore`（pydantic 动态 kwargs / redis 联合返回）；⑥ 事件测试用显式 coid 避免确定性 coid 冲突；⑦ `cancel_rejected` 用 `event_version+1`（不迁移状态）保证同秒多次拒绝 event_id 唯一——待 Step 10 复核。
- **未改**：`core/*` 零改动；P-053 既有 1300 测试除 T4 一行外零改写；golden 零重录。
- **下一步**：Step 10 验收（F7 四项验收 + 延迟基准报告 + RULE-5 异构复审 0 P1）。**未获授权不提交。**

### 3.75 P-054 Step 10 验收 PASS：批次完成（2026-11-22，GLM-5.3-Flash 异构复审）

- **交付**：[REVIEW_p054_step10_acceptance.md](REVIEW_p054_step10_acceptance.md)——复审基座 GLM-5.3-Flash（≠ 落码基座 DeepSeek-V4.1-Flash，异构成立）。
- **F7 五项验收全过**：① WS seq 连续性（探针 100 条：单调/无重复/1→100）；② snapshot+delta 重放（水位三元一致 + 无 pending + accepted coid 在快照 + J4 cash=100000 基准）；③ 401/403 三角色 + 429（T6 F1-F7）；④ REST 路由审计（无下单/撤单/kill，唯一写 broadcast-pause）；⑤ 延迟基准报告（1k/10k 三段 p50/p95/p99 亚毫秒 + 慢消费者：行情 0 条未投递/订单队满零丢失；R8 口径澄清——总纲 L228 的 5-50ms 浏览器端到端与 3s/笔行情源约束不变）。
- **异构复审发现 0 P1 / 4 P2（全修）/ 3 P3（登记）**：**F-A1** 快照 cash 缺 `initial_cash` 基准（10 万本金显示为零基准）→ gateway.start 写 `meta.initial_cash` + api/ws_hub 读基准 + as_of=max ts；**F-A2** broadcast-pause 未发布 `p054:admin`、hub 无 paused → create_app(publisher=) 发布 + `set_paused` 短路（F-I9 落码层残留修复）；**F-A3** market_gateway/trading_worker 入口被 `ServiceSettings` 强制 api_key 阻塞 → env 直读；**F-A4** trading_worker 缺 `assemble()`/`main()`（IMPL §3.21）→ 补装配；P3：F-A5 positions 无 avg_cost（DTO 未定义，登记）/ F-A6 fill+fee 部分插入理论窗口（不可达，同 key 同源）/ F-A7 `cancel_rejected` 版本 +1 口径（确认合理，偏差⑦闭合）。
- **修复后门禁零回归**：pytest **1420** / golden **22**（零重录）/ `-k p054` **120**（用例函数数不变，F4/G10/J4 内嵌断言）/ mypy **157·0** / black **309** / 计数 151·51·19·12 / golden 零改动 / `uv lock --check` 通过；`core/*` 51 零 diff（修复全落 live/services）。
- **判定：Step 10 验收 PASS（0 P1 残留）→ P-054 十步全部完成**；提交与 CI 未执行（未获授权）。
- **下一步**：用户授权后提交（建议 `feat(P-054): FastAPI+WS service layer, store v2, flow-control, 6-class events（Python 3.11 baseline）`）+ CI 四 job 复核；P-055（微服务拆分）为后续批次。

### 3.76 P-055 Step 1 调研完成：部署化模块化单体 + 4 个 P1 运行时缺口（2026-11-23）

- **交付**：[RESEARCH_p055_microservices.md](RESEARCH_p055_microservices.md)（基线 `e67ebbe`；零代码/零门禁变更；未提交）。
- **核心结论**：P-055 ≠ 六服务全网络拆分；按 Q18/Q19 与总纲 L272 验收口径，交付「4 类进程 + Redis + 部署 + 依赖门禁 + 跨进程基准」的**部署化模块化单体**。依据：Fowler MonolithFirst / MicroservicePremium、SQLite WAL 同机单写者、3s/笔行情、自用单团队。
- **P1 发现（P-054 运行时漏接，测试只覆盖 `run_once` 未覆盖 `main()`）**：① `ConsumerLoop` 装配但 `start_threads()` 只启 relay（[trading_worker.py#L45-L51](../services/trading_worker.py#L45-L51)）→ 真实进程 Streams→Pub/Sub 断链；② `Heartbeat` 未实例化 + `health_ready` 未传 heartbeats（[api.py#L165-L170](../services/api.py#L165-L170)）→ stale 永不 503；③ `market_gateway.main()` 只 `run_once()` 一次（[market_gateway.py#L71-L91](../services/market_gateway.py#L71-L91)）；④ 无 SIGTERM/SIGINT（IMPL C-20 要求）。
- **P1 交付缺口**：⑤ compose/Dockerfile 仅回测；⑥ 无 import-linter（总纲 §6 未落地）；⑦ 无跨进程端到端基准（P-054 J6 为进程内 FakeBus）。
- **推荐双模式**：Mode S（synthetic/CI）全容器 + named volume；Mode R（真实 QMT/CTP）应用全 Windows 原生 + 仅 Redis 容器；**禁止 Windows→WSL bind mount 共享 SQLite**（WAL 同机本地文件系统硬约束）。
- **决策专项**：新增 [RESEARCH_p055_decision_anchors.md](RESEARCH_p055_decision_anchors.md)——4 个高影响决策（部署形态/服务边界/SQLite 卷/基准门禁）各 ≥2 外部锚点，按兼容/维护/短期/长期/升级潜力五维评分；推荐组合 **A/A/A/A**，置信度高或中高；非推荐组合代价见其 §7。
- **决策点**：U-P055-1..8 + 未决 10 项。

### 3.77 P-055 用户裁决 A/A/A/A 定案 + Step 2 异构复审 PASS（2026-11-23，GLM-5.3-Flash）

- **裁决**：U-P055-1/2/4/6 = **A/A/A/A**（双模式部署 / 不拆策略风控 / named volume 或原生盘 / 基准报告制）；U-P055-3/5/7/8 留 Step 3 定稿。已回写 RESEARCH §6/§10 + 决策专项 §10。
- **复审**：[REVIEW_p055_step2_research.md](REVIEW_p055_step2_research.md)——基座 GLM-5.3-Flash（≠ 作者 DeepSeek-V4.1-Flash，异构成立）。
  - **引用核验**：T1 关键项 13 条直取/摘要级确认；二手数字（Segment 140/3 FTE/1h）标注合规 → 无违例标 ✅。
  - **G1-G16 对码**：**16/16 属实，0 幻觉，0 行号漂移**（复审独立 grep/read 实证）。
  - **评分算术**：五组总分复算全一致；适用性边界已声明。
  - **复审独立扫描新发现**（并入 RESEARCH G 表）：**G17（P1）FastAPI 进程零 WS 端点**——services/ 全目录 0 处 websocket 路由、ConnectionHub 纯组件无 ASGI 挂载，P-054 WS 验收全走 Hub 直连掩盖缺口；**G18（P1）api_worker 入口不可启动**——`uvicorn.run(app 实例, factory=True)` 经 uvicorn 0.54 config.py L513-518 无参调用实例 → TypeError → sys.exit(3)，且 `tls_context_factory()` 零参 vs uvicorn 双参协议（L246/L477）TLS 模式启动即崩（测试仅 pickle 断言）；**G19（P2）api_worker 装配缺省**（publisher/tickets/hub 全缺，RedisTicketStore 已实现未接线）；**G4 扩展** 主循环 `while True: gateway.poll()` 无 sleep 忙等（poll 无内部等待，gateway.py L329-347 实证）。
  - **判定**：文档级 0 P1 → **Step 2 PASS 关闭**；代码级 2 P1 属 P-055 验收面，列为 Step 3/B0 前置修复项；修正 R-1~R-6 已回写（api_worker「完整」→ 四项缺口、§7 补 3 项验收读数）。
- **下一步**：Step 3 DESIGN（含 WS 挂载设计 + api 入口修复方案）。**未获授权不提交。**

### 3.78 P-055 Step 3 DESIGN 完成：拓扑/运行时补齐/WS 挂载/入口修复/部署/门禁/基准定稿（2026-11-23）

- **交付**：[DESIGN_p055_microservices.md](DESIGN_p055_microservices.md)（基线 `e67ebbe`；零代码/零门禁/零依赖变更；未提交）。
- **Step 3 四项定稿（U-P055-3/5/7/8 = A）**：① **import-linter 3 契约 + 1 负例**（layers `services>live>strategies>core` / `core` 禁上行 / API+WS 禁 `live.gateway|orders|channel|ledger`；`[dev]` 加依赖 + CI `arch-check` + gate 表 + fixture 负例 + 契约数守护）；② **最小观测栈**（JSON 日志 + API `/metrics` + 心跳键携带 `ts:pending` + 可选 `obs` profile；不上 Grafana/OTEL，不给 trading 加指标端口）；③ **`/metrics` 内网免鉴权**（`P054_METRICS_REQUIRE_AUTH=0`，端口仅 `127.0.0.1`）；④ **Mode R 用 NSSM**（`AppStopMethodConsole` → SIGINT → 优雅停机；任务计划仅降级，因无法可靠投递控制事件）。
- **G17 WS 挂载设计**：新增 `services/ws_routes.py`，`/ws/orders`、`/ws/market`；`create_app` 新增 `orders_hub/market_hub/bus/heartbeat_reader`（默认 None → 与 P-054 完全等价）；**双 Hub**（`next_frame` orders 优先，单 Hub 会让行情帧串订单连接）；lifespan 启 orders/market/admin 三个订阅任务；鉴权为「先 accept → 验 ticket → error 帧 + close 4401」（ASGI accept 前 close 拿不到自定义码）；关闭码 4401/4503/1011/1013；单协程帧泵 + 20 ms 轮询（≤20 ms 附加延迟）。
- **G18 入口修复**：删除 `factory=True`（实例直跑）、`P054_WORKERS` 强制 1（多实例靠容器数）、`tls_context_factory(config=None, default_factory=None)` 双参协议适配；Step 9 增**真实 uvicorn 子进程启动探针**（TLS + 明文 loopback 两分支）补 P-054「仅 pickle 断言」盲区。
- **运行时补齐**：trading 三线程（relay/consumer/heartbeat）+ `stop_event.wait(0.2)` 修忙等 + 6 s 巡检 + SIGINT/SIGTERM/SIGBREAK；consumer 自写 `ts:pending` 心跳与 autoclaim；market `serve()` hz 循环 + 心跳键 + argparse（`--once/--embedded/--hz/--symbols`）；`health_ready` 注入 `heartbeat_reader`（`ready_staleness_seconds` 首次真正生效）。
- **部署编排**：新增 `deploy/compose.services.yaml`（redis/trading/market/api + healthcheck/depends_on `service_healthy`/restart/`p055-data` named volume/`obs` profile）、`Dockerfile#services`（`.[services]`、非 root uid 10001、`/app/run` 属主）、`.env.services.example`、自签证书 runbook 机制；Mode S 默认 TLS（容器内必须 `0.0.0.0`，明文校验强制 loopback）。
- **基准口径**：`scripts/p055_bench_e2e.py` 四段 T1 submit→commit / T2 commit→stream（`outbox.created_ts/sent_ts` 直接可算）/ T3 stream→fanout（publish 打点）/ T4 fanout→client（**独立 client 进程**，按 seq join）；harness 与生产同构（gateway+relay+consumer），零服务改动；报告制、CI 不设 SLO、`--assert-p99` 仅手动（U-P055-4 已裁）。
- **设计完备性**：D1-D14 决策表（每项含被拒替代/理由/代价）、I1-I12 不变式（单写者/只读 reader/首帧快照/一次性 ticket/心跳判 503/10 s 停机/3 契约/组合根例外/核心不上行/禁跨 WSL 挂载/metrics 内网/基准报告制）、U-D1..D5 未决四元块、ADR-0010 三问（10 项新增面均「未激活副作用 0」）、Step 5 分阶段输入（B0 运行时+入口 → B1 WS → B2 门禁+部署 → B3 基准+运维）。
- **下一步**：Step 4 DESIGN 异构复审（reviewer ≠ author，重点核 G17/G18 可实施性、契约边集与实测一致性、compose/卷/证书假设）。**未获授权不提交。**

### 3.79 P-055 Step 4 设计复审 PASS：29 项对码 0 幻觉 + P2×6 回写（2026-11-23）

- **交付**：[REVIEW_p055_step4_design.md](REVIEW_p055_step4_design.md)（基线 `e67ebbe`；复审基座 GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，异构成立；零代码/零门禁/零依赖变更；未提交）。
- **引用对码（29 项）**：uvicorn 0.54.0 `.venv` 实装确认；`ConnectionHub(orders_max/market_max/slow_seconds/clock)` 参数名、`next_frame` 先 orders 后 market、`broadcast_market` paused 语义、`snapshot_and_stream/heartbeat/pong/ensure_ready` 全部实证；consumer 发布形状 `{"seq","event"}` / market `{"ticks":[...]}` / admin `{"paused":bool}` 与三订阅任务解键精确匹配；env 矩阵 19 字段在 [config.py](../services/config.py) 逐一命中；`AsyncRedisBus`/`stream_pending`/`is_read_only()`/`RedisTicketStore`/`TradingGateway(scheduler=)`/`reconcile(*,ts,nav)` 全部存在。0 幻觉引用。
- **判定**：**PASS（文档级 0 P1）**——G17/G18 修复方案可实施性成立、契约边集与 RESEARCH E3 实测一致、运行时设计可实施。
- **新发现 P2×6（已回写 DESIGN）**：**F-D1** C3 契约 source_modules 补新增模块 `services.ws_routes`（门禁边集缺口）；**F-D2** §2.8 uvicorn 行号引用修正——「非 factory 静默保持实例」实际路径在 config.py **L513-518 except 分支**（L519-523 else 仅调用成功时告警），结论不变；**F-D3** metrics 实际 **13** 个指标族（DESIGN 误写 12）；**F-D4** §11 读数 15 与 §15 统一为「`live/*` 零 diff」；**F-D5** **心跳值格式实施约束**——现 `Heartbeat.run` 默认 `value="ok"`，`_fresh` 解析失败恒 True → `ready_staleness_seconds` 静默失效，B0 必须写 `<ts>:<outbox_pending>` 并加解析断言；**F-D6** **停机收尾补 `heartbeat.stop()`**——`Heartbeat.run` 自持独立 stop Event，不显式停则停机瞬间仍刷 TTL 键。P3×1：§2.3 补 `--once`。
- **复审自纠**：F-D8（「PROGRESS 记 836 行」）核查不成立，撤回留档。
- **Step 5 前置**：B0 → F-D5/F-D6；B2 → F-D1。
- **下一步**：Step 5 实施（B0 运行时+入口 → B1 WS → B2 门禁+部署 → B3 基准+运维）。**未获授权不提交。**

### 3.80 P-055 Step 5 IMPL 完成：B0-B3 逐处代码 + 外部锚点 A1-A12（2026-11-23）

- **交付**：[IMPL_p055_microservices.md](IMPL_p055_microservices.md)（基线 `e67ebbe`；零代码/零门禁/零依赖变更；未提交）。
- **结构**：§0 外部锚点（A1-A12 + 社区实践采用/拒绝 + 本仓 E1 起点行）→ §1 B0-B3 批次与文件清单（含行数估算）→ §2 C-1..C-18 实施澄清 → §3 逐处代码（14 节）→ §4 测试映射 → §5 偏差 D-1..D-10 → §6 红绿顺序 → §7 读数 15 项命令化 → §8 Step 6 可证伪清单 → §9 风险/交回 → §10 状态链。
- **外部锚点（全部本次联网核验，URL 可解析）**：**A1** uvicorn `ssl_context_factory` 接收 `(Config, default_factory)`、worker 内运行、需可 pickle（[deployment/index.md](https://raw.githubusercontent.com/encode/uvicorn/master/docs/deployment/index.md)）；**A2** 同文档：app 实例与 `workers=NUM`/`reload` 互斥；**A3** Starlette：accept 前 `close()` → HTTP 403（[starlette.io/websockets](https://www.starlette.io/websockets/)）；**A4** FastAPI WS 支持 `Query`（[advanced/websockets](https://fastapi.tiangolo.com/advanced/websockets/)）；**A5** FastAPI `lifespan`（[advanced/events](https://fastapi.tiangolo.com/advanced/events/)）；**A6** redis-py asyncio Pub/Sub + `aclose`（[asyncio_examples](https://redis.readthedocs.io/en/stable/examples/asyncio_examples.html)）；**A7** import-linter forbidden/layers 语义、`root_packages`、`.importlinter` 发现（[forbidden](https://import-linter.readthedocs.io/en/stable/contract_types/forbidden/) / [layers](https://import-linter.readthedocs.io/en/stable/contract_types/layers/) / [configure](https://import-linter.readthedocs.io/en/stable/get_started/configure/)）；**A8** SQLite WAL 禁网络文件系统（[sqlite.org/wal.html](https://www.sqlite.org/wal.html)）；**A9** compose `service_healthy`（[startup-order](https://docs.docker.com/compose/how-tos/startup-order/)）；**A10** NSSM 先发 Control-C（[nssm.cc/usage](https://nssm.cc/usage/)）；**A11** Python `SIGBREAK` 仅 Windows（[signal](https://docs.python.org/3/library/signal.html)）；**A12** anyio `run_sync` 签名（E1 实装）。
- **社区实践裁决**：拒绝 gunicorn+UvicornWorker（Windows/容器扩 worker）、拒绝 accept 前 close（丢 4401）、拒绝 `on_event`（异常路径不取消任务）、拒绝 bind mount 共享 SQLite（A8）、任务计划仅作 NSSM 回退（A10）。
- **F-D1/F-D5/F-D6 落点**：C-13 的 C3 `source_modules` 含 `services.ws_routes`；C-3 心跳值统一 `<ts>:<int>`（`Heartbeat` 增 `value_provider`）；C-4 `finally` 固定顺序含 `heartbeat.stop()`。
- **实装版本（E1）**：uvicorn **0.54.0** / fastapi **0.165.0** / starlette **1.10.0** / redis-py **8.0.0** / anyio **4.16.0**；`import-linter` 当前**未安装**（B2 由 `[dev]` 安装，锁文件 Step 9 回填）。
- **Step 5 新增登记（供 Step 6 复核）**：D-2 心跳 pending 用 `relay.last_unsent`（0..batch，避免全表扫描）；D-3 `ConsumerLoop.run` 增 `poll_interval=0.2`（InMemoryBus 非阻塞）；D-4 `AsyncRedisBus` 补 `aclose`（redis-py 8 无析构魔法）；D-5 lifespan 仅 `bus` 非空时注入；D-7 `pip install ".[services]"` 打包发现失败则回退 `COPY . .`；D-8 WS 测试用 FakeAsyncBus（不依赖真 Redis）。
- **下一步**：Step 6 IMPL 异构复审（reviewer ≠ DeepSeek-V4.1-Flash），按 IMPL §8 八项逐条核。**未获授权不提交。**

### 3.81 P-055 Step 6 IMPL 异构复审 PASS：P1×1 + P2×2 + P3×3 当场回写（2026-11-23）

- **交付**：[REVIEW_p055_step6_impl.md](REVIEW_p055_step6_impl.md)（reviewer GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，RULE-5 异构成立；基线 `e67ebbe`；零代码变更；未提交）。
- **核验**：§1 V1-V16 对码全过——版本锚 5/5 命中（uvicorn 0.54.0 / fastapi 0.165.0 / starlette 1.10.0 / redis 8.0.0 / anyio 4.16.0；import-linter 未装）；ws_hub（next_frame 顺序 / keyword-only 快照 / heartbeat 三态）/ api（state.tickets / health_ready）/ api_worker（factory=True）/ trading_worker（Heartbeat value="ok"）/ outbox_relay（无 run / 属性名）/ market_gateway（发布形状 / run_embedded stub）/ ledger_store（outbox 列 / is_read_only property）/ gateway（poll/reconcile 行号）/ bus（close() 已存在）/ Dockerfile / 四 `__init__.py` / TestClient#L534 / pickle#L166 全部实证。
- **发现与回写（6 处 IMPL 修正）**：
  - **F-S6-P055-1（P1）**：`anyio.to_thread.run_sync` 仅转发位置参数（to_thread.py#L27-31），`snapshot_and_stream` 为 keyword-only（ws_hub.py#L155-157）→ IMPL C-10 位置传参与 §3.5 kwargs 传参**均 TypeError**；已改 `functools.partial` 方案并补 import。
  - **F-S6-P055-2（P2）**：`AsyncRedisBus.close()` 实装已有（bus.py#L163-164，内部 `self._client.aclose()`）→ lifespan 改 `await bus.close()`；D-4 改判 bus.py 零改动、R-IMPL-1 撤销。
  - **F-S6-P055-3（P2）**：`ConsumerLoop` 无 `self.batch`、实装属性 `self._consumer`（#L94）→ C-5 改 `run(*, count=100)` 参数 + `self._consumer`。
  - **F-S6-P055-4（P3）**：`run_embedded` 已为 stub（market_gateway.py#L90-91）→ §3.3 「新增」改「改写」。
  - **F-S6-P055-5（P3）**：redis>=4.5.0 在主 dependencies（pyproject#L44）非 `[services]` → §1.3 更正，结论不变。
  - **F-S6-P055-6（P3）**：`scheduler` 参数实际在 gateway.py#L100；`QueryScheduler()` 构造签名留 Step 9（R-IMPL-2 部分结案，守卫在 #L424/#L561）。
- **契约可达性**：四层 `__init__.py` 齐全（layers「层必须存在」满足）；services 内 live 导入仅 `api.py#L28` live.ledger_store（不在 C3 禁列）与 `trading_worker`（I8 例外）→ C3 对现状代码天然绿。
- **判定**：**PASS（有条件）**——修复后文档级 0 P1；Step 9 以修正后 IMPL 为准；P3 残留不阻断。
- **下一步**：Step 7 CHECKLIST。**未获授权不提交。**

### 3.82 P-055 Step 7 CHECKLIST：84 项断言落成，实测列全部待回填（2026-11-23）

- **交付**：[CHECKLIST_p055_microservices.md](CHECKLIST_p055_microservices.md)（基线 `e67ebbe`；Step 7 禁预填，实测列 84 项全为 `[待 Step 9]`；零代码变更；未提交）。
- **分组与计数**：**M16**（模块与代码：trading_worker/outbox_relay/market_gateway/api_worker/ws_routes/api/pyproject/uv.lock/tests.yml/adapter/Dockerfile/deploy/bench/tests/runbook/零变更守卫）+ **T6**（5 文件 19 例：runtime 7 / ws 5 / arch 3 / entrypoint 2 / deploy 2）+ **C10**（pytest/golden/-k p054/mypy/black/计数/lint-imports/uv lock/compose/结构）+ **I12**（I1-I12）+ **D14**（D1-D14）+ **G19**（G1-G19 研究锚点闭合）+ **F7**（F-S6-P055-1..6 + A1-A12 复检回执）= **84 项**。
- **口径要点**：① pytest 目标 **≥1437**（IMPL 估 +17~19，清单明细 19 例；19 全绿则 1439）；② mypy **159**（+`ws_routes.py`、`p055_bench_e2e.py`）；③ black **≥316**（IMPL 估 +7；fixture 3 个 .py 与 5 测试实况可能更高，避免低报）；④ `services/*.py` **13**、`tests/*.py` **≥156**、`core` 51 与 `live` 19 零变化；⑤ F 组核对的是「Step 9 代码是否按修正后 IMPL 落地」（partial 快照 / `await bus.close()` / `count` 参数与 `self._consumer` / 改写 `run_embedded` stub / redis 主依赖 / `QueryScheduler` 不传亦可运行）。
- **出口判定**：Step 7 判据 84 项已落成；Step 8 四文档一致性；Step 9 实测全 ✅ + 10 项门禁；Step 10 读数 8-12 实机验收 + 基准报告 + 异构复审 0 P1（提交需授权）。
- **下一步**：Step 8 一致性核对。**未获授权不提交。**

### 3.83 P-055 Step 8 四文档一致性通过：9 处 P3 修正（2026-11-23）

- **核对范围**：RESEARCH / DESIGN / IMPL / CHECKLIST 四文档交叉核对——编号链（D1-D14 / I1-I12 / G1-G19 / C-1..C-18 / A1-A12 / B0-B3 / F-S6-P055-1..6）、用例 19 例（7+5+3+2+2）、门禁目标、状态链、端口 8054、心跳值格式、Step 6 六处修正落实情况（逐处验证：C-10 partial / §3.5 functools import L504 / §3.6 bus.close L672 / §3.3 改写 stub L457 / §1.3 redis 主依赖 / §5 D-4 / §9 R-IMPL）。
- **修正 9 处（均 P3）**：
  1. **IMPL §3.2**：`self.batch` 残留（F-S6-P055-3 漏改点）→ 改 `count` 关键字参数 + `self._bus`/`self._consumer`。
  2. **IMPL §3.4**：「Step 9 需补 aclose」残留（F-S6-P055-2 漏改点）→ 改 `await bus.close()` 零改动。
  3. **IMPL §6 步 1**：红列「新增 1-2 failed」与 §3.13 无 market 用例矛盾 → 澄清 0 新增用例（market 不设独立用例，验证出口 T5/C9 + Step 10 实机）。
  4. **IMPL §10**：状态链补齐 Step 6 PASS / Step 7 完成 / Step 8。
  5. **DESIGN §16**：状态链补齐 Step 5-8 四条。
  6. **DESIGN §11.6**：tests 目标 ≥151 → **≥156**（151+5 新文件，与 IMPL/CHECKLIST 统一）。
  7. **CHECKLIST M7**：版本口径 `>=2.15` → `import-linter>=2.0,<3`（IMPL §3.7 为准）+ DoR「M11 无关」→「无」；M4 DoR M2/M5 → M5/M6；M5 DoR M2/M4 → M6（同批共建，消除互指）。
  8. **CHECKLIST 引用精度**：裸「读数 N」9 处统一「DESIGN §11 读数 N」（M13/I5/D10/D11/D12/D14/G2/G7/§8）；D12 落实点补 M12；F6 收敛口径 = Step 9 对码后择一（显式传入需核签名 / 不传由守卫保证可运行）。
  9. **状态行**：CHECKLIST 头部状态补 Step 8；「零提交」行更新。
- **正向确认**：DESIGN 无 `orders_limit` 残留（D-9 闭合）；端口号/文本断言四文档一致；`ws_hub.py`/`bus.py` 零修改口径三处一致；「本步零提交」贯穿。
- **判定**：**Step 8 通过**（0 P1/P2；P3×9 全部当场修正回写）。
- **下一步**：Step 9 TDD（红绿序 = IMPL §6 步 0-8，按修正后 IMPL 落码 B0-B3）。**未获授权不提交。**

### 3.84 P-055 Step 9 TDD + 门禁：B0-B3 落码，1439/22/120/159·0/319 全绿（2026-11-23）

- **落码范围**：
  - **B0 运行时**：`services/trading_worker.py`（`install_stop_handlers`/三线程 `start_threads(*,stop_event,heartbeat)`/`run_main_loop` 非忙等 + 6 s 巡检/`shutdown()` 固定顺序/`--bus fake`/`Heartbeat.value_provider`）；`services/outbox_relay.py`（`RelayLoop.last_unsent` + `run(stop_event)`；`ConsumerLoop.run(*,count=100,...)` + `<ts>:<pending>` 心跳 + 异常不退出的退避）；`services/market_gateway.py`（`serve()` + argparse `--once/--embedded` + 改写 `run_embedded` stub + market 心跳 TTL）。
  - **B1 WS 挂载**：`services/ws_routes.py` 新增（双 Hub / 4401 / 4503 / `functools.partial` 快照 / 20 ms 帧泵 / 1013/1011 / 三订阅任务 + 断线重建）；`services/api.py`（`orders_hub/market_hub/bus/heartbeat_reader` 默认 None、条件 lifespan、`mount_ws`、readiness 注入）；`services/api_worker.py`（删 `factory=True`、`P054_WORKERS=1` 强制、双参 `tls_context_factory` 可 pickle、`build_heartbeat_reader`、`AsyncRedisBus`/`publisher`/`RedisTicketStore`/双 Hub 全装配）。
  - **B2 门禁与部署**：`pyproject.toml` 3 契约 + `[dev] import-linter>=2.0,<3`；`uv.lock`（139 packages）；`tests.yml` `arch-check` job；`spec_runner_adapter` `GATES["arch-check"]`；`Dockerfile` `services` target（uid 10001/非 root）；`deploy/compose.services.yaml` + `.env.services.example` + `deploy/prometheus.yml` + `deploy/certs/.gitkeep` + `.gitignore`。
  - **B3 基准与运维**：`scripts/p055_bench_e2e.py`（四段 + `_TimedBus` 委托 + report.md/json + `--assert-p99` 默认关 + client 子进程）；`docs/RUNBOOK_p055_deployment.md`（七节）。
  - **测试**：`test_p055_{runtime,ws,arch_gate,entrypoint,deploy_assets}.py` 共 **19 例** + `tests/fixtures/arch_violation/`。
- **门禁实测**：pytest **1439 passed** / golden **22** / `-k p054` **120** / `-k p055` **19** / mypy **159 files 0** / black **319 unchanged** / `tests` **156** · `services` **13** · `core` **51** · `live` **19** / `lint-imports` **3 kept**（负例 exit 1 且含 `violation_app.core`）/ `uv lock --check` **0** / `docker compose config -q` **0** / `git diff --stat -- core live` 空 / golden 工作区干净。
- **两处校准（已回写 DESIGN §5.2/§5.5、IMPL C-13/§7）**：① **C3 `allow_indirect_imports = true`**——import-linter `forbidden` 默认连间接导入一起禁，会把 `services.api → live.ledger_store → live.ledger/orders` 误红；C3 只约束直接导入；② **lint 入口 = console script `lint-imports`**——2.17 无 `python -m importlinter.cli` 可执行入口（静默退出 0），U-D2 结案。
- **实施偏差（均不改变对外语义，CHECKLIST §10 全列）**：`shutdown()` 抽函数（C-4 可测）、`ConsumerLoop.stop=False` 兼容属性、`test_spec_runner_adapter` GATES 键集同步 `arch-check`、测试 `--basetemp=.pytest_tmp`（本机 Temp 无权限，已 gitignore）、TLS 测试用自定义 `openssl.cnf`（Windows 无默认配置）。
- **唯一待验**：M13 跨进程基准**实跑**——本机 Docker daemon 未运行且 6379 无 Redis；脚本已落盘 + mypy 0，登记 Step 10 读数 12 首项。CHECKLIST 记 **83/84 ✅**。
- **下一步**：Step 10 验收（启 Redis 跑 bench 1k/10k + 读数 8-12 实机 + 异构复审；提交需授权）。

### 3.85 P-055 Step 10 验收 PASS：M13 双轮三零 + 读数实机 + 5 P1 实跑修复（2026-11-23）

- **入口判定**：**Step 10 验收 PASS（0 P1 残留）**，P-055 十步全部完成；CHECKLIST **84/84 ✅**。复审文档 [REVIEW_p055_step10_acceptance](REVIEW_p055_step10_acceptance.md)（reviewer ≠ author）。
- **M13 跨进程基准（真实 Redis 7，双进程）**：n=1000 与 n=10000 各一轮，四段 p50/p95/p99 齐全，**三零全中**（`dropped=0` / `pending_after=0` / `unsent_after=0`）；T4 publish→client p50 **1.21 / 1.22 ms**、p99 **2.66 / 2.98 ms**；`--assert-p99` 默认关，以三零为判据（I12）。
- **DESIGN §11 读数实机**：读数 10 idle 30 s CPU **0.00% 单核**；读数 11 键在 **200 `{"status":"ok","degraded":false}`**、停 writer 后删键 **503 `["stale_trading","stale_consumer"]`**；O3 `CTRL_BREAK` **0.47 s exit 0**。
- **实跑暴露并修复（Step 9 的 19 例全用 fake bus，真实路径零执行）**：**F-B1 P1** `SyncRedisBus` 缺 adapter 形状（`add/read/ack/autoclaim/stream_pending`）→ relay 静默失败、consumer 崩溃；**F-B2 P1** 消费组无人创建 → `_ensure_group()` 懒创建；**F-B3 P1** `XAUTOCLAIM` 三元素误按两元素解包 → consumer 30 s 后永久冻结（`entries-read=293, lag=707` 冻结 200 s+）；**F-B9 P1** `trading_worker`/`market_gateway` 缺 `__main__` 守卫 → `python -m` 导入即退出（Dockerfile/compose/RUNBOOK 全空转）；**F-B5 P2** bench harness 三缺陷（跨跑游标残留 / 订阅竞态 / 不等扇出）。新增 2 例：入口守卫防回归 + `P054_TEST_REDIS_URL` 门控的真实 Redis 集成（合计 21 例）。
- **文档同步**：`outbox_relay` 的 `PublisherFailure` 改为记录后继续（不再静默死循环）；RUNBOOK §6 补两条排障（缺 `__main__` 静默退出 / 单写者锁 `FileExistsError`）；DESIGN §11 读数 10/11/12 回填实测。
- **门禁终值（规范 `MPLBACKEND=Agg`）**：pytest **1440 passed / 0 failed / 1 skipped**（Step 9 为 1439，+入口守卫用例；集成用例缺 Redis 时 skip）；golden **22** / `-k p054` **120** / `-k "p055 or spec_runner_adapter"` **26 passed + 1 skipped** / mypy **159·0** / black **319** / `tests·services·core·live` **156·13·51·19** / `lint-imports` **3 kept** / `uv lock --check` **0** / compose **0** / `core`·`live` 零 diff / golden 干净。
- **教训（入档）**：跨进程组件验收必须含真实依赖实跑；fake bus 只证明装配形状。
- **状态**：`done`——提交 `8f8b912`（39 files +5832/−34）已推送；CI run `45132788783` 四 job 全绿；`p055-redis` 与 Docker Desktop 保留运行。

### 3.86 P-046b Step 1 调研：BL/HRP 落点、外部锚与 11 项未决（2026-11-23）

- **触发**：用户「分析下一步任务」→ 选择「台账收口 + P-046b」；P-055 台账收口完成（主行 + §3.85 + CHECKLIST §8 补提交与 CI 证据）。
- **判档**：**T1**（`core/portfolio.py` + `core/config.py`，可能触及 `core/engine_v2.py` 优化调用面；BL/HRP 均 opt-in，golden 22 预期零漂移）。
- **代码事实 @`8f8b912`**：`build_optimizer` 仅 5 词表（L610-629）；另有 4 优化器（L315-575）；引擎按位置传 3 参（`engine_v2 L78-100/L1366`）；`DataManager.mktcap` 可选（`data.py L179-183`），优化器当前无市值权重输入。
- **取证**：**E1** HRP 论文 Example 1-2 距离链 `d` / `d̃` 逐位复现（single linkage + `leaves_list=[2,0,1]`；递归二分 Σw=1.0000）；**E2** BL 后验公式 `[(τΣ)⁻¹+PᵀΩ⁻¹P]⁻¹[(τΣ)⁻¹Π+PᵀΩ⁻¹Q]`，默认 `Ω=τPΣPᵀ` 时 τ 消去（0.05/0.5 同值），`Ω→0`→观点、`Ω→∞`→先验。
- **范围建议**：BL + HRP 纳入；**D3 扩展约束延后**（需行业/换手/基准输入，改动面不成比例）；L3 凯利/预算归 P-046c；max_sharpe 不做。
- **遗留四项**：AST 口径唯一基线 = P-029 五目录 + `cli.py`（22）；`zero_vol` message 需连带引擎 `error_type` 分流；`estimate_cov` 退化补 warning；`codes` 语义三选一（建议交集 + warning）。
- **下一步**：Step 2 异构复审（reviewer ≠ author；核对清单见 RESEARCH §13），通过后 Step 3 DESIGN。

### 3.87 P-046b Step 2 异构复审 PASS：0 P1，1 P2 + 3 P3 当轮全修（2026-11-23）

- **异构成立**：复审基座 **GLM-5.3-Flash** ≠ 调研作者基座 DeepSeek-V4.1-Flash（RULE-5）；复审文档 [REVIEW_p046b_step2_research](REVIEW_p046b_step2_research.md)。
- **独立事实核验（12/12 ✅）**：`build_optimizer` 5 词表、四优化器类、投影/legacy 语义、`_cov_for` 注入优先、MVO 目标、RiskParity 零方差 `message=""`、`OptimizerConfig` 字段集与四校验、引擎 3 参位置调用 + 先 `estimate_cov`、`IOptimizer` 2 参 Protocol、`mktcap` 可选性、`-k p046` collect **55**/全量 **1441**、`pypfopt` 未装 + 版本面 `scipy 1.17.1 / numpy 2.4.6 / pandas 3.0.3`。
- **数值探针独立重写重放（10/10 PASS）**：E1 论文距离链 `d`/`d̃`/合并表/`leaves_list=[2,0,1]` 逐位吻合；E2 主恒等式 `post = Π + τΣPᵀ(τPΣPᵀ+Ω)⁻¹(Q−PΠ)` 双 τ 点命中、τ 消去、`Ω→0→Q`、`Ω→∞→Π`。
- **外部锚对码（A1-A6 全过）**：Idzorek 2004 后验/先验公式逐字；pypfopt `tau=0.05`、`default_omega=diag(diag(τPΣPᵀ))`、`pi` 三态、`_set_tau` (0,1] 源码逐字；scipy single=min；HRP §14.8 三细节未改写；BL 1992 无违规引用。
- **发现与修复（1 P2 + 3 P3，当轮全修回写 RESEARCH）**：
  - **F-R1（P2）**：§11.1 删除 `cov_shrinkage` 未声明冻结例外——`config_v2.py` L137 同名字段属 FROZEN/TD-2，误改即违约（P-046a C-4 先例）→ 删除范围限定 `core/config.py` + DoD「零残留」声明冻结例外。
  - **F-R2（P3）**：E2 表「单观点仅倾斜观点资产」被标为「本例特殊性」——复审推导 + 随机 5×5 Σ（seed=42）复算 non-view tilt ≈ **8.9e-16**，证其为**一般性质**（`w = w_mkt + (1/(2δ))·Pᵀ(PΣPᵀ)⁻¹(Q−PΠ)`，`P=eᵢ` 时倾斜仅 i 列非零）→ §4.2 订正并建议 Step 3 纳入 BL 闭式测试。
  - **F-R3（P3）**：I-P046b-3「叶序变化不影响同一棵树权重」过宽（任意叶置换会改变保序二分切分）→ 口径收窄为「簇内相邻性保持的叶序变体」。
  - **F-R4（P3）**：§4.1「(A5)」引用歧义（外部锚 scipy vs RESEARCH_p046 §8 禁录制）→ 显式指认。
- **范围控制**：无 P-046c 夹带；D3 仅以待裁决项出现；无策略层/golden 数值改动。
- **AST 口径复核**：P-029 五目录 + `cli.py` 口径实测 **22**（与 RESEARCH 声明一致，未混用全仓口径）。
- **下一步**：Step 3 DESIGN（继承 U-P046b-1..17 裁决 + F-R1..F-R4 修订口径）。

### 3.88 P-046b 补充调研：松耦合 / 扩展 / 性能 / 约束 / 多阶段评估（2026-11-23）

- **触发**：用户要求补充评估组合优化批是否贯彻「松耦合 / 易扩展升级」，并覆盖计算性能、高维、带约束、多阶段动态规划等高级问题。
- **落点**：[RESEARCH_p046b_bl_hrp](RESEARCH_p046b_bl_hrp.md) 新增 **§14 架构与性能补充调研**（14.1-14.10），新增 **G-P046b-12..17 / U-P046b-12..17**；零代码变更。
- **总评**：**方向正确、架构层次不足**——Step 1/2 正确性与证据扎实，但原 B2/H1 直接落码会留下继承耦合、配置膨胀、工厂漂移、高维无守卫四项技术债。Step 2 事实性 PASS 仍有效。
- **松耦合 5 处**：B2 继承 MVO → **B2' 组合委托**（纯估计器 + 任意 `BaseOptimizer`）；`OptimizerConfig` 单块 → 嵌套 `BLConfig`/`HRPConfig`；引擎 3 参 → 可选 `OptimizationContext`；约束散落 → `ConstraintSpec`；市值直取 → `PriorProvider`。
- **工厂现状（关键事实）**：`core/registry.py` 的 `PluginRegistry` + `register_optimizer` 已存在，`RegistryPlugin` 注册 4 内置优化器，但引擎实际走 `build_optimizer` 硬编码 map（`engine_v2 L320`），Registry 仅测试引用（休眠）→ 本批 **R1（map 加分支）**，统一工厂另立独立批（U-P046b-13），避免三套工厂。
- **性能实测（T=60，量级参考，不设 SLO）**：全维 `estimate_cov` vs 子集 50——N=1000 **0.426 s vs 0.002 s**（~213×）；HRP `pdist+linkage(single)` N=1000 **0.130 s**（condensed 3.8 MB）；BL N=1000 N×N 逆 **0.294 s** vs Woodbury K×K **0.011 s**（~27×）。硬约束：HRP 距离用 `pdist`/`squareform`（禁止 `(N,N,N)` 广播，N=1000 ≈8 GB）；BL 用 Woodbury，避免 `inv(Σ)`；全维协方差先于选股是既有主瓶颈（`engine_v2 L1350-1364`），P-046b 不改 SSOT；未来「先选股后估协方差」须先裁决 `LedoitWolf` 收缩强度依赖全截面、子集化会改数值（sample/EWMA 才列向等价），另立批并评估 golden 影响。
- **带约束**：BL+MVO 走 cvxpy，D3 凸约束可自然加入（强）；HRP 非凸，`_apply_constraints` 为后投影、会改变层次/风险平价（弱）→ 本批只定义 `ConstraintSpec` 钩子 + HRP 近似限制声明，D3 仍延后。
- **多阶段 DP**：当前单期再平衡；优化器保持无状态/单期/纯函数，未来新增 `PortfolioPolicy`/`MultiPeriodPlanner` 层组合单期优化器；不把 DP 状态塞进 `OptimizerConfig`。
- **新增 DoD**：A-P046b-9（性能基准报告）/ A-P046b-10（架构决策落档）。
- **外部锚点（A1-A19）**：新增 A7 Meucci 2010（BL 稳定表示 eq.20，A 全文）、A8 Walters 2014（B）、A9 Riskfolio-Lib（HRP/HERC/NCO/BL，A 官方）、A10 skfolio（Prior 与 optimization 分离，A 文档+arXiv）、A11 HERC（B）、A12 NCO（B）、A13 Boyd 2017（单/多期凸优化与 soft constraints，A 全文）、A14 Parnas 1972（模块化，A 全文）、A15 Cockburn 2005（Ports & Adapters，A 全文）、A16 pluggy（插件管理，A 官方）、A17 scipy `pdist`、A18 sklearn `LedoitWolf`、A19 PyPortfolioOpt HRP；新增 §5.1 社区案例对照（PyPortfolioOpt/skfolio/Riskfolio-Lib）与 §5.2 锚点-原则映射。
- **A7-A19 定点复审 PASS（GLM ≠ 作者，[REVIEW §6](REVIEW_p046b_step2_research.md)）**：13/13 锚点核验；0 P1/P2 + 3 P3 引用精化当轮回写（F-R5 A13 版本页数注 / F-R6 A7 去未核页码 / F-R7 A9 枚举口径标注 + A17 直抓闭合）；A18 升级为数值探针（LW `shrinkage` full=0.9248 vs 子集=1.0、max|diff|=4.1e-5；sample/EWMA 列向不变 `atol=1e-15`），§14.4「先选股后估协方差须独立批」结论证据增强。
- **下一步**：Step 3 DESIGN 逐项裁决 U-P046b-1..17（继承 F-R1..F-R7）。

### 3.89 P-046b Step 3 DESIGN：U1-U17 关闭，D1-D20 / I1-I12 落定（2026-11-23）

- **落点**：[DESIGN_p046b_bl_hrp](DESIGN_p046b_bl_hrp.md)（14 节）；零代码变更。
- **裁决关闭**：U-P046b-1..17 全部关闭——D3 延后、BL 等权/零/显式先验 + 绝对观点、原 Σ 后验、默认 Ω/τ=0.05、HRP 三纯函数 + `pdist`、示例 1 资产/零方差退化、`_apply_constraints_legacy` 保留、`zero_vol` → `warning_kind` + 引擎 `ZeroVariance`、`codes` 交集 + warning、AST P-029 口径 22、BL 组合不继承、工厂 R1、context/D3/多阶段延后、性能报告 + `max_assets` 守卫。
- **架构落点**：`BLConfig`/`HRPConfig` 嵌套于 `OptimizerConfig`（`config_v2` 零改动）；`OptimizationResult` 末尾增 `warning_kind`；抽出 `_solve_mean_variance` 供 MVO/BL 共用；BL 纯函数 Woodbury；HRP 距离/叶序/递归二分三纯函数；`build_optimizer` 加 `black_litterman`/`bl`/`hrp`。
- **遗留四项**：`zero_vol` 诊断 + 引擎分流、`estimate_cov` 退化 warning、`codes` 交集语义、AST 口径固化。
- **测试与门禁目标**：BL 11 + HRP 9 + 既有 3 = 23 例；pytest **≥1463** / `-k p046` **≥78** / golden **22** / mypy **160** / black **322** / `tests/*.py` **158** / core 51 / live 19 / services 13 / AST 22 / lint 3 kept / uv lock 0 / `-k p054` 120。
- **下一步**：Step 4 设计复审（reviewer ≠ author；核对清单见 DESIGN §13）。

### 3.90 P-046b Step 4 DESIGN 异构复审 PASS：2 P2 + 6 P3 当轮全修（2026-11-23）

- **复审**：[REVIEW_p046b_step3_design](REVIEW_p046b_step3_design.md)；reviewer **GLM-5.3-Flash** ≠ Step 3 作者 DeepSeek-V4.1-Flash；证据时点 HEAD `8f8b912`；**零代码变更**。
- **§13 清单十项**：8 项直接 PASS（U1-U17 一致性 / BL 数学 / BL 组合 / HRP 论文一致性 / 配置 / 遗留四项 / 范围控制 / 性能）；2 项修订后 PASS（诊断 → F-4-1 扩 HRP 侧；可测性 → #5/#7 修订）。
- **门禁基线实测 7 组全吻合**：pytest collect 1441（1440+1 skipped）/ `-k p046` 55 / `-k p054` 120 / `-k golden` 22 / black `--check .` **319** / AST P-029 **22**·core **30** / mypy CI 同款路径 **159 files · 0**；**CI mypy 路径显式含 `scripts`**（tests.yml L46）→ §12 目标 160/322 自洽，bench 脚本须过 mypy/black（F-4-7）。
- **数值探针（reviewer 独立实现）**：BL Woodbury 7/7（K=0 / τ 消去 / Ω 极限 / 单观点闭式 / F-R2 随机 5×5 隐含权重 / 零方差 fail-loud）；HRP 论文链逐位（`pdist(d)`=d̃、Z=[[0,1,0.5659,2],[2,3,0.9747,3]]、叶序 [2,0,1]）、递归二分 diag Σ 手算逐位 + 随机 6×6 Σw=1、部分零方差 → [0.64, 0.0, 0.36]；scipy N=1 `linkage` 抛 `ValueError` 证实守卫必需。
- **2 P2 当轮修**：**F-4-1** 全零 cov 规格矛盾（§10.2 #5「全零→等权」 vs §6.3 α=0.5 链 0.5^depth 非均权；且全零 cov 为 `estimate_cov` 有效行<2 的真实生产产物）→ HRP 优化器层特判等权 1/N + `warning_kind="zero_vol"`；**F-4-2** HRP `_precheck` 三分支未规格化 → §6.4 补 upper 透传（RiskParity L551-567 模板）/ lower 原样抛，§10.2 #7 扩断言不新增用例。
- **6 P3 当轮修**：F-4-3 `config.py` 无 `import math` 定案须补 + `portfolio.py` 补 `math`/`Mapping`/`Sequence`；F-4-4 explicit 先验多余资产 warning（与 views 过滤对称）；F-4-5 `cluster_var` 改 `np.divide(out=, where=)` 防 RuntimeWarning；F-4-6 `quasi_diagonal_order` docstring 补 N<2 守卫；F-4-7 §11 补 bench 脚本 mypy/black 义务；F-4-8 RESEARCH §4.1 E1 权重行订正为独立复算值 [0.1475, 0.5902, 0.2623]。
- **门禁目标 §12 维持不变**（23 例测试数经 F-4-2 修订后不变）。
- **下一步**：Step 5 IMPL（TDD；含 F-4-1 特判与 F-4-3 导入）。

### 3.91 P-046b Step 5 IMPL：T1-T12 拆解 + 源码级锚点 A20-A26 + 对拍边界（2026-11-23）

- **落点**：[IMPL_p046b_bl_hrp](IMPL_p046b_bl_hrp.md)（9 节）；**零代码变更**；作者 DeepSeek-V4.1-Flash（Step 6 须异构）。
- **任务拆解**：T1 配置（`import math` + `BLConfig`/`HRPConfig` + 嵌套字段）→ T2 `warning_kind` + RiskParity 零方差 → T3 BL 纯函数/先验 → T4 `_solve_mean_variance`/`_upper_result` + MVO 等价重构 → T5 `BlackLittermanOptimizer` → T6 HRP 三纯函数 → T7 `HRPOptimizer`（F-4-1/F-4-2）→ T8 工厂 → T9 引擎 `ZeroVariance` → T10 `estimate_cov` warning/codes → T11 bench → T12 测试；依赖序与提交粒度（6 段）已定。
- **规范硬约束**：§2 接口签名 + 回退点 **14 项**（每个接口均可无迁移删除）；§5 低效排除表 **11 行**（`inv(Σ)` / `(N,N,N)` 广播 / cvxpy-HRP / pypfopt 运行时依赖 / 逐资产循环 / apply / 重复估 Σ / 子集化 LW / optimal_leaf_ordering / 递归复制 / message 前缀分流）。
- **源码级锚点 A20-A26**（已回写 RESEARCH §5）：pypfopt **1.5.5** `black_litterman.py`（L346-356 默认 Ω；L400-408 solve 后验 + L403 avoid inversion；L430-453 隐含权重；L277-278 `pi="equal"` 分歧；L229-235 未知观点抛错）与 `hierarchical_portfolio.py`（L77-93 逆方差簇；L95-105 pre_order；L107-140 α；**L165-168 `squareform(d)`**；无零方差守卫）；skfolio **1.14.4**（默认 Ω/后验 Σ 替换 L277-285；HRP `squareform`+`leaves_list`、零风险抛错 L485-488、拆分因子约束 L514-521、默认 Ward）；Riskfolio-Lib **7.4.1**（`squareform`+`linkage` L381-382；`1/risk²` 逆方差 L239-243；α L503-506）。取证降级链：GitHub 直抓空 → PyPI wheel 逐字。
- **跨实现对拍（实跑）**：BL 后验 `[0.0905,0.116375,0.15775]`、τ 消去、隐含权重 `[0.579167,0.3,0.2]` 与 pypfopt **逐位一致**；HRP 随机 6×6（seed=7）`pdist(d)` 叶序 `[5,1,2,3,0,4]` vs `squareform(d)` `[5,2,1,3,0,4]`、权重 **max|Δ|=0.0152** → **对拍边界**：仅 BL 后验 / 第一级 d / 给定叶序 α；禁止叶序/权重逐位断言。
- **pypfopt × pandas 3.0.3 实证（A25）**：`HRPOpt.optimize()` 在 `w = pd.Series(1, ...)`（int64）上 `*= alpha` 抛 `TypeError` → pypfopt 仅手工对拍、不入依赖/CI（Q7 强化）。
- **本步登记**：F-5-1 `_solve_mean_variance` 增 `feas` 关键字（保 MVO upper 早退 lazy 等价，DESIGN §4.5 兼容精化）；F-5-2 HRP `max_assets` 改抛 `InfeasibleConstraintError`（`ValueError` 子类，引擎归 `config`）；F-5-3 对拍边界成文。
- **测试与门禁**：23 例红→绿计划（红态 ImportError 记录；绿态 1463 passed / 1 skipped、`-k p046` 78）；门禁命令与目标读数逐条落表（black 322 / mypy 160·0 / AST 22·30 / lint 3 kept / uv lock 0 / `-k p054` 120）。
- **下一步**：Step 6 实施文档复审（reviewer ≠ author；版本存在性 A20-A26 + 签名可实现性 + 对拍边界）。

### 3.92 P-046b Step 6 IMPL 异构复审 PASS：版本核验 + 16/16 锚点机械核验 + 4 P3 全修（2026-11-23）

- **复审**：[REVIEW_p046b_step5_impl](REVIEW_p046b_step5_impl.md)；reviewer **GLM-5.3-Flash** ≠ Step 5 作者 DeepSeek-V4.1-Flash；证据时点 HEAD `8f8b912`；**零代码变更**。
- **规范硬约束 1——版本存在性核验表**（引用四步：抽取→解析→字段比对→落状态）：3 包 wheel `*.dist-info/METADATA` 实读全 T1 命中（`pyportfolioopt 1.5.5` / `skfolio 1.14.4` / `riskfolio-lib 7.4.1`）；venv 运行时实读 pandas **3.0.3** / numpy **2.4.6** / scipy **1.17.1**（A25/A26 佐证）；GitHub commit hash 维持「未验证」且 IMPL §4.0 已如实声明 → 无「已验证无解析记录」行。
- **规范硬约束 2——签名可实现性**：§2 的 14 项接口逐项对照既有代码锚点/导入/调用点全部可实现；新符号（`_upper_result`/`_bl_prior`/`_solve_mean_variance`/`correlation_distance`/`quasi_diagonal_order`/`recursive_bisection`/`black_litterman`/`warning_kind`）core 全域 grep **0 命名冲突**。
- **锚点行号机械核验 16/16 PASS**：A20-A26 声明的 16 处「文件+行号+逐字要点」逐一比对 wheel 源码（splitlines 区间 needle 命中）——A20 组 5/5、A21/A25 组 3/3、A22 组 2/2、A23 组 3/3、A24 组 3/3；无行号漂移、无幻觉引用。
- **对齐与算术**：D1-D20 → T1-T12 映射无悬空、无夹带；门禁算术复核全过（collect 1441+23=1464 / `-k p046` 78 / black 322 / mypy 160 / tests 158 / core 51 / AST 22·30）。
- **4 P3 当轮全修**：**F-6-1** 派生接口 `_upper_result` 未按规范登记 → IMPL §9 补 **F-5-4**；**F-6-2** §2 `warning_kind` 回退点「单点」措辞不准（实为字段 + 3 处置位 + 引擎三元）→ 已修正；**F-6-3** `MinVarianceOptimizer` 处置未显式声明 → §3.4 补「本批零改动、不共用 `_solve_mean_variance`（纯 min variance 无 μ 项）、`_upper_result` 仅 MVO/BL/HRP 消费」；**F-6-4** upper + zero_vol 组合（cov 全零且 n×max<1）引擎 `error_type` 优先级未明说 → §3.2 补「`ZeroVariance` 优先，`infeasible_kind` 字段保留供诊断」。
- **门禁目标不变**；对拍边界 F-5-3 复核成立。
- **下一步**：Step 7 CHECKLIST（DoR/DoD 逐项 + 门禁目标冻结）。

### 3.93 P-046b Step 7 CHECKLIST：70 项 DoR/DoD + 门禁冻结（2026-11-23）

- **落点**：[CHECKLIST_p046b_bl_hrp](CHECKLIST_p046b_bl_hrp.md)（11 节）；零代码变更。
- **验收项 70**：A 配置与类型契约 **8**（BLConfig/HRPConfig/嵌套字段/warning_kind/纯函数签名/优化器签名/派生接口/导入）；B BL **10**（先验三态/观点过滤/Woodbury/异常路径/组合式/三分支/数学性质/F-R2 隐含权重/11 例）；C HRP **11**（距离/叶序/二分/簇方差退化/正常路径/F-4-1 全零/F-4-2 三分支/max_assets/N=1/9 例/对拍边界）；D 工厂引擎遗留 **9**（map 3 键/ZeroVariance 三元/签名不变/F-S10-P046-1..3/AST 口径/legacy 保留/零新依赖）；E 不变式 **12**（I1-I12）；F 测试交付 **6**（11+9+3/红→绿/既有断言零改/TDD 双要素）；G 门禁 **9**；H 文档提交 **5**（Step 8/9/10 分工）。
- **RULE-1 预填检查**：实测列 **0 ✅**；初始 `[待 Step 9]` **68** + `[待 Step 8]` **1**（H1 三文档对齐）+ `[待 Step 10]` **1**（H5 提交 CI）。
- **RULE-2 机械计数**：A-H 组逐表序号连续（1..N）、合计 **70**；统计不转抄设计值。
- **门禁冻结**：collect **1464** / **1463 passed + 1 skipped** / `-k p046` **78** / golden **22** / `-k p054` **120** / mypy **160·0** / black **322** / `tests/*.py` **158** / core **51** / live **19** / services **13** / AST **22·30** / `lint-imports` **3 kept** / `uv lock --check` **0**。
- **范围守卫 N1-N10**：D3/P-046c/max_sharpe/因子观点/市值先验/多阶段/Registry/新依赖/legacy 删除/config_v2 十项均给机械检查（不计入 70 项）。
- **下一步**：Step 8 一致性复审（DESIGN ↔ IMPL ↔ CHECKLIST 三对齐 + 机械校验器读数）。

### 3.94 P-046b Step 8 一致性复审 PASS：机械校验器 78/78（2026-11-23）

- **复审**：CHECKLIST §12（[CHECKLIST_p046b_bl_hrp](CHECKLIST_p046b_bl_hrp.md)）；reviewer **GLM-5.3-Flash** ≠ Step 7 作者；证据时点 HEAD `8f8b912`；**零代码变更**。
- **机械校验器 78/78**：正则脚本对 DESIGN/IMPL/CHECKLIST/RESEARCH 四文档全文断言（可重放）。初跑 76/78，2 FAIL 定位为**校验器自身正则过严**（DESIGN §3.1 I 行非加粗格式；四文档 pypfopt「不进 CI/不装依赖/不得加入/未安装」同义异形），修正后复跑全过——**非文档缺陷**，诚实披露于 §12。
- **规范九项全过**：①四文档完稿后执行 ②派生需求登记（F-5-1..F-5-4）③RESEARCH 结论被 DESIGN 使用 ④DESIGN 模块在 IMPL 有实施（D1-D20=20 / T1-T12=12）⑤IMPL 功能点在 CHECKLIST 有验收项（T1-T12 引用 12/12）⑥无文档间矛盾（7 组语义抽查）⑦术语一致 ⑧双向引用完整（本批无 ADR 依赖）⑨B 类断言延续（Walters 等在 DESIGN/IMPL 0 实质引用）。
- **映射与计数**：D↔T↔CHECKLIST 映射表落 CHECKLIST §12.2；门禁 12 数字三文档命中计数落 §12.3；组项 8/10/11/9/12/6/9/5=70 连续；I1-I12↔E1-E12 双射 12/12；U1-U17=17/17；F 编号链（F-4/F-5/F-6/F-R/F-S10）PROGRESS+IMPL 0 missing；A20-A26 + 5 版本号 I/R 双登记一致。
- **H1 回填 ✅**（唯一 `[待 Step 8]` 项）；实测列现为 **68×`[待 Step 9]` + 0 + 1×`[待 Step 10]`**。
- **下一步**：Step 9 TDD（先红后绿；红/绿两读数落 Step 9 报告）。

### 3.95 P-046b Step 9 TDD：红→绿 + 门禁全绿 + F-S9-P046b-1（2026-11-23）

- **红态**：新增 `tests/test_p046b_bl.py`（11 例）/ `tests/test_p046b_hrp.py`（9 例）先落盘，收集失败 `ImportError: cannot import name 'BLConfig'/'HRPConfig'`（2 errors）——TDD 红态成立。
- **绿态**：实现 T1-T10 后定向 `pytest tests/test_p046b_bl.py tests/test_p046b_hrp.py tests/test_p046_cov.py tests/test_p046_engine.py -q` → **40 passed**；全量 `MPLBACKEND=Agg pytest -q` → **1463 passed + 1 skipped**（collect **1464**）。
- **门禁**：`-k p046` **78** / `-k golden` **22（零重录）** / `-k p054` **120** / mypy **160·0** / black **322 unchanged**（4 个本批文件格式化后复跑）/ AST **22·30** / `lint-imports` **3 kept** / `uv lock --check` **0** / 文件计数 **tests 158 · core 51 · live 19 · services 13**；bench `scripts/p046b_bench_optimizers.py` N=50/200/500 实跑通过（N=500：hrp 0.056-0.064s / bl 0.0014-0.0019s；补 `sys.path` 引导后可直接运行）。
- **F-S9-P046b-1（P3）**：HRP 部分零方差实现细化——先按 `diag>0` 且有限过滤、有效子域 HRP、回填 0；实测 `diag(0,.09,.16)` 旧 α 链 `[0.64,0,0.36]` → 细化 `[0,0.64,0.36]`（Σw=1、无 NaN、`warning_kind=None`）。已回写 DESIGN D11/§6.4、IMPL §3.7/§6.2#5、CHECKLIST C6；门禁零漂移。
- **collect 偏移**：精确 **1464**（1441 + 23），**无偏移**，无需登记 F-S9 收集偏移项。
- **下一步**：H5 提交与 CI（须用户明确授权后 commit/push；CI 四 job 全绿后 P-046b 关闭）。

### 3.96 P-046b Step 10 ADD 审计 + RULE-5 异构终审 PASS（2026-11-23）

- **审计基座**：**GLM-5.3-Flash** ≠ 四文档作者 DeepSeek-V4.1-Flash → 异构合并一轮（P-029/P-050 先例）；报告落 [CHECKLIST_p046b §14](CHECKLIST_p046b_bl_hrp.md)。
- **Phase 0-4 全过**：四文档 + 11 关联文档链接 0 broken；D1-D20↔T1-T12↔A-H 无悬空；T1-T12 独立读码命中（`np.linalg.inv` 0 命中、MinVariance 零改动、HRP 子域过滤、legacy 仅 AC-C-01a）；portfolio.py **13 hunks 全部归因** T1-T10；范围外符号 diff 0 命中；冻结面（config_v2/interfaces/diagnostics/risk_overlay/target_positions/registry/engine_plugins/pyproject/uv.lock/golden）零 diff。
- **门禁独立重放 10/10**：全量 **1463 passed + 1 skipped**（184.33s）/ `-k p046` 78 / golden 22（零改动）/ `-k p054` 120 / mypy 160·0 / black 322 / AST 22·30 / lint 3 kept / uv lock 0 / 计数 158·51·19·13。
- **数值探针 6/6**：BL Woodbury ≡ 显式逆矩阵（2.78e-17，seed=2026）/ τ 消去 / HRP `[0,0.64,0.36]`+全零等权 / 工厂别名+消息 / estimate_cov 双 warning / 先验三态。
- **盲区 + N1-N10**：新增代码 0 裸 except / 0 type: ignore / 0 print / 0 TODO / 0 mock / 0 新增 skip；engine_v2 3 处存量 except 计入基线 30 非本批；N1-N10 **10/10**。
- **发现**：**0 P0 / 0 P1 / 0 P2 / 0 P3 代码缺陷**；1 观察 **O-R5-P046b-1**（P3，不改码）——「upper+全零」组合 RiskParity 报 `ZeroVariance`（F-6-4）而 HRP/BL 报 `InfeasibleConstraints`（upper 早退 lazy），与设计一致，登记供后续批次知悉。
- **H5 执行并批次关闭（2026-11-23）**：用户明确授权后原子提交 `f272638`（17 files +3698/−52）推送；CI run `45163412591` **四 job 全绿**（lock-check 8s / test 3.11 4m47s / test 3.12 3m48s / arch-check）；H5 回填 ✅ → CHECKLIST **70/70**；**P-046b 批次关闭（Step 1-10 全通过）**。

### 3.97 P-046c Step 1 调研：F2 收尾选题 + P1 ERC 静默退化（2026-11-23）

- **触发**：用户「分析下一步任务」→ 关键路径已清零；选择 **P-046c F2 收尾**（矩阵式凯利 + 非等风险预算 + max_sharpe + F2 约束缺口裁决）。
- **落点**：[RESEARCH_p046c_f2_closeout](RESEARCH_p046c_f2_closeout.md)（§0-§15）；零代码变更 / 未提交。
- **代码事实 C1-C20** @`3495683`：`RiskParityOptimizer` 乘性迭代无 budget（portfolio.py L717-L794，break L749-L750）；`kelly_fraction_scale` 仅对角（sizing.py L180-L197）；无 `max_sharpe`/`tracking_error`；`industry_max_weight` 死配置（config.py L325，portfolio.py 零消费）；`round_lot` 由引擎消费（engine L1513）、`round_lot_optimize` 零调用（P-053）；`config_v2` 生产零引用（L13，FROZEN）；optimizer 仅收 `(scores, returns, cov)`，不传行业/基准/上期权重（engine L1350-L1368）。
- **新发现 P1（G-P046c-1）**：等权起点任一 `RC<=0` → break 返回等权、零诊断。两资产 `σ=[0.2,0.3]`、`ρ=-0.9`（PSD）实测 `[0.5,0.5]`、RC `[-0.636,1.636]`、`message=""`、`warning_kind=None`；解析 ERC `[0.6,0.4]`，偏差 **0.10**；五资产随机 SPD 偏差 **0.2014**。现有测试只断言无 NaN/Σw=1（test_p046_constraints L85-L92），无 RC 相等/负相关用例。
- **数值取证 E1-E7**：预算 ERC cvxpy `max|RC-b|=5.67e-05`（乘性迭代 `[1.514,-1.517,...]` 负权重）；矩阵凯利 5A 对角 vs 矩阵裁剪 max|diff|=0.1659、50A 原始 22 负权重 / max|w|=13.36 / cond=3.78e3；max_sharpe 与 pypfopt 1.5.5 **5.55e-17**、无箱体闭式 1.94e-16；行业上限 in-solver `[0.4,0.4,0.2]`，后投影 `[0.5154,0.4734,0.0112]` **违反上限**；`industry_max_weight` 0 效力；ERC 修复在正相关例漂移 **5.37e-06**（样本 20A 0.0000）。
- **外部锚**：A1-A7 源码级（pypfopt 1.5.5 `max_sharpe` L225-L293 / `efficient_risk` L332-L378 / `transaction_cost`+TE L168-L226 / `CovarianceShrinkage` L356+；skfolio 1.14.4 `RiskBudgeting` L27-L44；riskfolio-lib 7.4.1 `rp` L3465-L3493 / L4315-L4335）；B1-B8 书目级（Kelly 1956 / Thorp / Maillard 2010 / Roncalli 2013 / Michaud 1989 / Jagannathan-Ma 2003 / DeMiguel 2009 / Cornuejols-Tutuncu 2006）。
- **方案矩阵**：B1a ERC 修复 =「快速乘性 + 负 RC/非均匀预算 cvxpy 回退」（正常路径零漂移）；B2a 新建 `KellyOptimizer` 复用 `_solve_mean_variance`（δ=1/f）；B3a 新建 `MaxSharpeOptimizer`（Charnes-Cooper，与 pypfopt 对拍）；B4b 行业/换手/TE 延后 **P-046d**（`OptimizationContext`）并处置死配置。
- **未决 U-P046c-1..12**：U1 ERC 原地修复 vs 新类 / U2 budget 形态 / U3 凯利归属 / U4 fraction 语义 / U5 rf 来源 / U6 upper 语义 / **U7 行业·换手·TE scope（本批实现 vs 延后 P-046d）** / U8 上下文 API / U9 死配置去向 / U10 性能预算 / U11 诊断载体 / U12 对拍边界。
- **门禁基线**：1463 passed + 1 skipped（collect 1464）/ `-k p046` 78 / golden 22 / p054 120 / mypy 160·0 / black 322 / AST 22·30 / lint 3 kept / uv lock 0 / 文件 158·51·19·13。
- **下一步**：Step 2 异构复审（reviewer ≠ 作者；重点核 E1 的 P1 判定、E2-E7 可重放性、U7 scope）。

### 3.98 P-046c Step 2 异构复审 PASS：0 P1/P2 + 4 P3 当轮全修（2026-11-23）

- **复审**：[REVIEW_p046c_step2_research](REVIEW_p046c_step2_research.md)；基座 **GLM-5.3-Flash** ≠ RESEARCH 作者 DeepSeek-V4.1-Flash（RULE-5 异构成立）；证据时点 @`3495683`；**零代码变更**。
- **C1-C20 对码 20/20**：文件+行号+语义逐一命中（含本轮独立 grep：core/ 无 `max_sharpe`/`tracking_error`；portfolio.py `budget` 命中均为 `_scale_to_budget` 权重预算语义，非风险预算）。
- **E1-E7 独立重写重放 7/7**：复审者自写探针（不复用作者代码）——E1-2A（eig/rc/偏差 0.10）与 E1-5A（0.2014）、E2（w/rc/naive 负权重逐位）、E3（0.165937/3.78e3/13.36/22/1996.41/10/1.69/15）、E4（5.55e-17/1.94e-16/1.38575528）、E5（0.400000/0.515420）、E6（0.00e+00）、E7（5.37e-06/0.0000）逐项命中。
- **A1-A7 对 wheel 7/7**：pypfopt L225/L332/L168/L356、skfolio L27/L792、riskfolio L3465/L4315 全命中；B1-B8 无越界（实现决策均 A 级 + 探针双证）。
- **门禁独立复跑全命中**：collect **1464** / 合并子集 **220**（78+22+120）/ 全量 **1463 passed + 1 skipped**（133.98s）/ mypy **160·0** / black **322** / AST **22·30** / lint **3 kept** / lock **0** / 计数 **158·51·19·13**。
- **发现**：**0 P1 / 0 P2 / 4 P3 当轮全修**——F-R2-1（B1a「零漂移」与 5.37e-06 语义混用订正）/ F-R2-2（E3 LW 与 E7 sample 构造未文档化，§15 补登后可复现）/ F-R2-3（E2 性能单次测量机器相关，重放 0.018-0.964s，改区间表述）/ F-R2-4（B1a 补「快速路径不收敛」回退分支）；**2 观察**（kelly/budget 命名消歧、U2 混合归一与 I4 正权重闭式限定 → Step 3 精化）。
- **P1 判定**：E1 同意——两资产 ERC ⟺ `w1σ1=w2σ2` ⟺ 逆波动率（复审独立推导，对任意 ρ 成立），`[0.6,0.4]` 为精确解，现实现 `[0.5,0.5]` 且零诊断。
- **U7 scope**：B4b（行业/换手/TE 延后 P-046d）认可；U7/U9 建议用户在 Step 3 前裁决。
- **下一步**：Step 3 DESIGN（作者 DeepSeek-V4.1-Flash 或用户指定基座；U7/U9 裁决输入）。

### 3.99 P-046c U7/U9 补充调研：行业上限上收本批、死配置接线（2026-11-23）

- **触发**：用户要求为 U7（行业/换手/TE scope）与 U9（`industry_max_weight` 去向）补充社区案例/证据/学术锚点。
- **落点**：[RESEARCH_p046c_u7_u9_supplement](RESEARCH_p046c_u7_u9_supplement.md)；零代码变更 / 未提交。
- **输入可得性（新证据）**：行业标签**可得**（data.py L164-L169/L383；engine 内 `dm` L420/L524）；上期权重**引擎侧可得**（`current_positions` + `prices` + `total_value` 于 engine L1508-L1517）；基准**不可得**（`cfg.benchmark` L455 仅占位）→ 三条约束成本不同，不应打包裁决。
- **社区锚点（A 级）**：pypfopt 1.5.5 `add_sector_constraints` L366-L403（sector_mapper + `cp.sum(w[is_sector]) <= upper`）；skfolio 1.14.4 `groups` L392-L401 + `linear_constraints` + `previous_weights` L301 + `transaction_costs` L224-L243 + `BenchmarkTracker` L24-L58；riskfolio-lib 7.4.1 `assets_constraints` L34-L70（`Aw≤B`）+ `hrp_constraints` L1595 + `turnover` L113-L115/L3005-L3009 + `benchmark_is_weights` L110-L111。三家一致：凸优化器 in-solver；HRP 单独/后处理；换手与 TE 均需外部输入。
- **数值（E8-E12）**：严格行业投影 N=100/500 → max_group 恰为 cap（0.12/0.08）、Σw=1、**0.014s/0.022s**；朴素 clip+归一违反 **+0.0905/+0.0709**；in-solver N=50/200 → 0.019s/0.073s；换手 λ=0→0.01：turnover 0.6650→0.4636（收益 0.0629→0.0608、波动 0.1254→0.1209）；TE target 0.02/0.05 精确命中（需 benchmark weights）；改动面 in-solver 7 个签名 vs 引擎级 **1 插入点 + 1 纯函数**。
- **修订建议**：**U7 → B4d**（行业上限本批：engine L1507 后严格投影；换手 L1 / TE 延后 P-046d；换手需进目标函数、TE 缺基准数据）；**U9 → 保字段 + 接线消费**（零死配置、零兼容破坏；若 U7 延后则 deprecated + warning，**不删除**——P-046a D-3 先例 + config_v2 FROZEN + 测试零引用无安全网 + SemVer/AIP-180）。
- **登记**：F-R2-U7-1（B4b→B4d）/ F-R2-U9-1（删除/弃用→保字段接线）+ O-U7-1（行业缺失/期货 sleeve/现金残差语义）/ O-U9-1（若走 deprecated 的校验与旧配置兼容）。
- **用户裁决（2026-11-23）**：**U7 = B4d**（行业上限本批引擎级严格投影；换手/TE 延后 P-046d）；**U9 = 保字段 + 接线**；**U7/U9 关闭**。
- **下一步**：Step 3 DESIGN（B1a ERC 修复 / B2a KellyOptimizer / B3a MaxSharpe / B4d 行业投影 / U9 接线；I4 正权重闭式限定、U2 混合归一则设计期精化）。

### 3.100 P-046c Step 2b 定点复审 PASS：U7/U9 补充调研，0 P1/P2 + 3 P3 当轮全修（2026-11-23）

- **触发**：RULE-5——补充调研修订了 Step 2 认可的方向（B4b→B4d），用户指令「先执行第二轮异构复审」。
- **被审物**：[RESEARCH_p046c_u7_u9_supplement](RESEARCH_p046c_u7_u9_supplement.md)（作者 DeepSeek-V4.1-Flash）；复审者 GLM-5.3-Flash（≠ 作者）。
- **落点**：[REVIEW_p046c_step2b](REVIEW_p046c_step2b_u7u9.md)；零代码变更 / 未提交。
- **重放（reviewer 独立重写探针，cvxpy 1.9.1 @ .venv）**：E8 naive **解析复现**（0.210526/+0.090526、0.150943/+0.070943，= 0.12/0.57、0.08/0.53 与 w0 无关）；E8 proj max_group=cap 精确 + **dev 逐位复现 0.1522/0.1244**（锁定口径 dev=‖w−w0‖₂、rng 流 m→groups→w0）；E11 **逐位命中**（0.020000/0.050000）；E12 **精确命中**（`optimize_with_diagnostics` 7 定义 @ portfolio.py L393-L800 + engine 插入点 1）；E9 约束 respected + 时长同量级；E10 方向单调 + λ=0.010 端点 0.4614 vs 0.4636 命中。**E9/E10 点值不可精确重放**（mu 分布/目标系数未记录；最近族 `mu~N(0.05,0.02), δ=0.5`）→ P3 构造缺口，决策不依赖（B4d 核心证据 E8+E12+输入可得性全独立复现）。
- **锚点**：社区 12/13 全对 wheel（pypfopt L366-L403/L168-L226、skfolio L359-L409/L224-L243/L301-L312/L24-L58、riskfolio L34-L70/L1595/L299/L439/L3005-L3009 + hierarchical_portfolio 无 sector 接口 grep 0 命中）；1 名称修正（riskfolio 实为 `kindbench`）；U9 锚点实测（pydantic 2.13.4 deprecated：schema 标注 + **访问时** warning / 构造静默；PEP 702 属 3.13、本仓 3.12.11；tests 零引用）；代码事实 9/9（含插入点唯一性 L1507/L1508、config_v2 L143 校验、DESIGN D-3 L125）。
- **发现**：**0 P1/P2 + 3 P3 当轮全修**——F-R2b-1（§10 构造补登：dev=L2/rng 流/naive 定义/E9-E10 降级为量级参照）、F-R2b-2（riskfolio `benchmark_is_weights`→`kindbench`）、F-R2b-3（`BacktestConfig.to_dict` 引用错误：L584 属 MarginConfig，BacktestConfig 无 to_dict/无生产回灌链路；结论不变）+ O-R2b-1（pydantic deprecated warning 时机为访问时）。
- **裁决登记一致性 + 范围守卫**：§0/§1/§7/§8/§9 内部一致，与主 RESEARCH/PROGRESS 同步；零代码变更、设计输入定位、门禁引用不复跑。
- **结论**：**PASS**；用户裁决（U7=B4d、U9=保字段接线）**维持有效**；U7/U9 关闭。
- **下一步**：Step 3 DESIGN（B1a / B2a / B3a / B4d / U9 接线；O-U7-1、O-U9-1、U2、I4、kelly/budget 命名消歧设计期精化）。

### 3.101 P-046c Step 3 DESIGN：U1-U12 全关闭 + 39 例测试冻结 + 门禁 1503/117（2026-11-23）

- **触发**：Step 2b 定点复审 PASS 后，用户指令「执行 Step 3 DESIGN」。
- **落点**：[DESIGN_p046c_f2_closeout](DESIGN_p046c_f2_closeout.md)；零代码变更 / 未提交。
- **裁决闭合**：U-P046c-1..12 全部关闭（U1 B1a 原地修复 / U2 `risk_budget` 扁平 dict / U3-U4 Kelly 复用共享求解器 δ=1/f / U5-U6 嵌套 rf + upper / U7 B4d / U8 P-046d / U9 接线 / U10 混合 / U11 复用 message+warning_kind / U12 本地对拍）。
- **架构 D1-D22**：ERC 快速乘性**逐字保留**（保证 E7 零漂移）+ 四条件凸回退；凸模型 `min 0.5wᵀΣw s.t. w≥0, bᵀlog w≥0`（**不加 Σw=1**：KKT 中 ν 项会破坏 RC∝b）；`risk_budget` 归一规则（多余丢弃 / 无交集等风险 / 缺失补剩余 / 覆盖不满且无剩余 → ValueError）；`KellyOptimizer`（`risk_aversion=1/fraction`，需 returns）+ `MaxSharpeOptimizer`（Charnes-Cooper：`min yᵀΣy`、`(μ−rf)ᵀy=1`、`Σy=k≥0`、`y∈[min·k,max·k]`、`w=y/k`）；行业上限 `project_industry_cap` 纯函数（引擎级严格投影）+ 引擎单插入点（L1507 后/L1508 前）+ `_industry_tags` 一次性告警；NaN/0 为未分类（0 由 `data.py` fill_value=0 产生）、期货列固定、未绑定逐位不变、不可行 `InfeasibleConstraintError` 在 rebalance 阶段落账；`warning_kind="erc_fallback"` → `RiskParityFallback`；`industry_max_weight` 校验 `0<x≤1`（不采纳 config_v2 反向 ≤max_weight 规则）。
- **设计期数值固化（本轮复算）**：E1 5A 回退 → `[0.200213,0.401382,0.278986,0.074362,0.045057]`（RC 各 0.2000，与 RESEARCH 差 ≤1e-6）；E2 预算 RC max|diff|=**5.67e-05**；E1 2A → `[0.599999,0.400001]`；**E4 构型确证**（S5 + μ=[0.08,0.06,0.05,0.04,0.03] + rf=0.02 + max=0.6 → pypfopt 参考 `[0.164545,0.478144,0.345451,0,0.011859]`、Sharpe **1.3857552798** 逐位命中）；E4 无箱体闭式含 **−0.1385** → 长多绑定，故 I5/I6 精化为「内部解闭式」（对角 Σ：Kelly λ=2 差 1.11e-16、Sharpe 差 5.55e-17）；E8 加 `max_weight=0.1` 后仍 max_group=cap 精确、L2 0.1522/0.1244。
- **测试冻结 39 例**：`test_p046c_erc_budget.py` 14 / `test_p046c_kelly_sharpe.py` 15 / `test_p046c_industry_cap.py` 10（含 2 例引擎接线 monkeypatch 捕获权重）。
- **门禁目标**：collect **1503** / **1502 passed + 1 skipped** / `-k p046` **117** / golden 22 零重录 / `-k p054` 120 / mypy **160·0** / black **325** / AST **22·30** / lint-imports **3 kept** / uv lock **0** / 文件 **161·51·19·13**。
- **台账**：PROGRESS 新建 **P-046d** 行（换手 L1 + TE，触发条件与 `OptimizationContext` 前置），I8 零悬空达成。
- **下一步**：Step 4 DESIGN 异构复审（reviewer ≠ DeepSeek-V4.1-Flash）。

### 3.102 P-046c Step 4 DESIGN 异构复审 PASS：1 P2 + 2 P3 当轮全修（2026-11-23）

- **被审物**：[DESIGN_p046c_f2_closeout](DESIGN_p046c_f2_closeout.md)（作者 DeepSeek-V4.1-Flash）；复审者 GLM-5.3-Flash（≠ 作者）。
- **落点**：[REVIEW_p046c_step3_design](REVIEW_p046c_step3_design.md)；零代码变更 / 未提交。
- **核心确认（独立成立）**：D4 KKT 论证（加 `Σw=1` → `RC_i=λb_i−νw_i` 破坏 RC∝b）；D10 与 pypfopt A1 约束缩放逐点等价（`round(16)+0.0`、`k≥0`、`y∈[min·k,max·k]`，E4 复算 Sharpe 1.3857552798 逐位）；D14 的 `fill_value=0` 语义（data.py L444/L462/L470 实证 0=未分类正确）；门禁算术含 **mypy CI 范围不含 tests**（tests.yml L46 实证，160 不变）；39 例编号 A14+B15+C10。
- **新证据（复审探针）**：部分零方差（diag 含 0、σ_p²>0）走凸回退 `bᵀlog w≥0` 产生**病态解**（Σ=diag(0.04,0.09,0)、b=1/3 → w₃=2.69e6，status=optimal）→ DESIGN diag 预判必要不可删；A6 一步迭代变化 8.69 >> 1e-12 证 max_iter 用例可达；C9 在 max_weight=0.5 下解 [0.2,0.2,0.3,0.3]。
- **发现**：**1 P2 + 2 P3 当轮全修**——F-4-1（P2：D2/I12「零漂移/逐字」未限定范围，与 diag 预判新增 zero_vol 诊断矛盾 → 限定为正常路径权重，diag 退化定位为新增防护，C19 证无既有断言破坏）、F-4-2（P3：伪代码 zero_vol break 后误判 `max_iter` 走回退覆盖 zero_vol 结果 → 加 `not zero_vol` 前置）、F-4-3（P3：C8/C9/C10 未显式配 max_weight，默认 0.10 下 4 股为 upper 型、投影不触发、断言不可达 → 补 0.3/0.5/0.5）+ 3 观察（O-4-1 cap 触发时 sizing/overlay 放大权重被压回 max_weight——联测例转 IMPL 期 / O-4-2 零预算分量从严 / O-4-3 I2 容差注记）。
- **门禁目标维持不变**：1503 / 117 / 22 / 120 / 160·0 / 325 / 22·30 / 3 kept / 0 / 161·51·19·13（测试数 39 不变）。
- **下一步**：Step 5 IMPL（DESIGN §13 红→绿顺序；O-4-1 联测例登记于 IMPL）。

### 3.103 P-046c Step 5 IMPL：T1-T9 + 源码级锚点 A27-A36 + 跨实现对拍（2026-11-23）

- **触发**：Step 4 复审 PASS 后，用户指令「执行 step 5 实施文档编写 充分调研社区 学术资料 寻找算法 源码级别的外部锚点 遵守 spec workflow 规范」。
- **落点**：[IMPL_p046c_f2_closeout](IMPL_p046c_f2_closeout.md)；零代码变更 / 未提交。
- **任务拆解**：T1 配置（2 嵌套类 + 3 字段 + 4 校验）→ T2 预算归一/凸求解/3 常量 → T3 ERC 改造（diag 预判 + 预算路径 + 四条件回退 + 诊断）→ T4 `_solve_mean_variance` 关键字 + Kelly → T5 MaxSharpe → T6 投影纯函数 → T7 工厂 + 引擎接线 → T8 39 例测试 → T9 台账；提交粒度 6 段。
- **接口与回退点 14 项**：全部 keyword-only 新增/默认值兜底；`IOptimizer`、6 既有优化器、`config_v2`、`sizing.py` 零改动。
- **源码级锚点 A27-A36（本轮 wheel 逐字读取）**：skfolio `_risk_budgeting.py` L30-L41 公式 + **L653-L666 `factor=cp.Variable()`（自由尺度，不钉死 Σw=1）** + L640-L650 零预算夹 `1e-10`；riskfolio `rp_optimization` docstring L3465-L3493（`bᵀlog w≥c`）+ **L3626 `k=cp.Variable((1,1))`** + L4333-L4335 `sum(w)==k` + Kelly 谱系 L1991-L1995/L2145-L2157（`approx = mu@w−0.5g²`、`exact = mean(log(1+r w))`）；skfolio `_mean_risk.py` L1554-L1560 `MAXIMIZE_UTILITY` 同式 + L1561-L1575 `MAXIMIZE_RATIO` 退化守卫；pypfopt `efficient_frontier.py` L253-L292（Charnes-Cooper + `round(16)+0.0`）、`objective_functions.py` L140-L163（`μ−½δwᵀΣw`，δ=2λ）、L168-L226（换手/TE，P-046d 边界）、`base_optimizer.py` L366-L403；组约束矩阵 skfolio `_base.py` L392-L409 / riskfolio `ConstraintsFunctions.py` L34-L69；riskfolio `kindbench` L109-L111（TE 输入，P-046d）。
- **跨实现对拍（实跑）**：pypfopt 1.5.5 max_sharpe 与 Charnes-Cooper 同式 **max|diff|=5.55e-17**；预算 ERC RC 误差 **5.67e-05**；**加 Σw=1 直接 `status=infeasible`**（F-5-1，强于 DESIGN 的 KKT 论证）；riskfolio 数值对拍降级（`ModuleNotFoundError: arch`，不安装、零新依赖）。
- **派生需求 F-5-1..F-5-3**：D4 论证强化（不可行实证）/ Kelly `λ=1/f` 与 pypfopt `δ=2/f` 换算登记 / riskfolio 对拍降级链。
- **学术锚点 B9-B15（书目级，未取全文，仅佐证）**：Spinu 2013（ERC 凸形式与唯一性）/ Charnes-Cooper 1962（线性分式→凸变换）/ Boyd-Vandenberghe 2004 §8.1（凸集最近点投影）/ MacLean-Thorp-Ziemba 2011（凯利增长准则）/ Maillard-Roncalli-Teïletche 2010（ERC 存在性）/ Roncalli 2013（风险预算 log-barrier）/ Jagannathan-Ma 2003（约束作为收缩）。
- **低效排除 12 行**：`Σ⁻¹μ` 直解、乘性扩预算、加 Σw=1、截断+归一行业、7 签名 in-solver、全表行业、cap 未绑定解 QP、逆矩阵闭式、外部包依赖、每日新枚举、Python 循环、`apply` 逐值。
- **测试与门禁**：39 例映射（A14 / B15 / C10）+ O-4-1 联测**探针**（不入 pytest，保 39 冻结）；门禁命令与目标 1503 / 1502+1 / 117 / 22 / 120 / 160·0 / 325 / 22·30 / 3 kept / 0 / 161·51·19·13。
- **下一步**：Step 6 IMPL 异构复审（reviewer ≠ DeepSeek-V4.1-Flash）。

### 3.104 P-046c Step 6 IMPL 异构复审 PASS：3 P3 当轮全修（2026-11-23）

- **被审物**：[IMPL_p046c_f2_closeout](IMPL_p046c_f2_closeout.md)（作者 DeepSeek-V4.1-Flash）；复审者 GLM-5.3-Flash（≠ 作者）。
- **落点**：[REVIEW_p046c_step5_impl](REVIEW_p046c_step5_impl.md)；零代码变更 / 未提交。
- **规范两大硬约束全过**：版本存在性（skfolio 1.14.4 / riskfolio-lib 7.4.1 / pypfopt 1.5.5，wheel METADATA P-046b Step 6 已 T1 命中）；签名可实现性（14 接口 + 12 新符号全域 grep **0 命名冲突**）。
- **锚点机械核验 16/16**：A27-A36 对 wheel 逐字比对（A27b `factor=cp.Variable()` L653-666、A28b `k=cp.Variable((1,1))` L3626、A28c L2146-2157 边界、A29c L1567 守卫、A30 L253-292、A31 L140-163；A32-A36 承接 Step 2b/5 已核读数）；B9-B15 书目级未被误用于实现断言。
- **插入锚点核验**：config.py（L297-308/L311/L322-344/L335/L344/L346-358）与 portfolio.py（L32-39/L586/L589/L714/L717-794/L846/L890-899）全准；engine_v2.py 两处精度修正（导入 **L65**、`_unclosed_positions` **L192**）。
- **D↔T↔39 例对齐**：D1-D22 → T1-T9 无悬空；39 例映射逐例继承 DESIGN §8（含 Step 4 修复 A7/C8/C9/C10）；门禁算术复核全过（1503=1464+39 / 117=78+39 / 325=322+3 / 161=158+3 / mypy 160 / AST 22·30 / golden 22 零重录）。
- **骨架可实现性**：fallback 重算缩进在 else 分支内（预算解不被等风险覆盖）；upper+fallback 组合与 P-046b F-6-4 一致；二次归一幂等；rc_mismatch 口径与 DESIGN 条件④同式且不误伤正常收敛。
- **发现**：**3 P3 当轮全修**——F-6-1（§3.3 两段行号区间重叠 L736-L764 vs L758-L765 → 第一段改 L736-L756）/ F-6-2（引擎行号精度：L~225→L192、L~60→L65）/ F-6-3（骨架 `labels == 0` → `labels.eq(0)` 与 §8 风险缓解统一）+ 2 观察当轮措辞修正（O-6-1 T9 序号 / O-6-2 pypfopt upper 分歧措辞）。
- **门禁目标维持不变**：1503 / 117 / 22 / 120 / 160·0 / 325 / 22·30 / 3 kept / 0 / 161·51·19·13。
- **下一步**：Step 7 CHECKLIST（A-H 组，实测列 0 预填）。

### 3.105 P-046c Step 7 CHECKLIST：80 项验收冻结、实测列 0 预填（2026-11-23）

- **触发**：Step 6 IMPL 异构复审 PASS 后，用户指令「执行 Step 7 CHECKLIST」。
- **落点**：[CHECKLIST_p046c_f2_closeout](CHECKLIST_p046c_f2_closeout.md)；零代码变更 / 未提交。
- **规模**：**80 项**——A 配置契约 8 / B ERC 修复 9 / C 风险预算 7 / D Kelly 7 / E MaxSharpe 7 / F 行业投影 9 / G 引擎接线 8 / H 不变式与零漂移 10 / I 门禁 9 / J 文档与提交 6；每项含 DoD / DoR / 证据出口 / 实测四列。
- **RULE-1/RULE-2 机械计数**：实测列 **0 预填** = `[待 Step 9]` **77** + `[待 Step 8]` **2**（J1/J5）+ `[待 Step 10]` **1**（J6）；A-J 组行数机械计数 8+9+7+7+7+9+8+10+9+6=**80**。
- **门禁目标冻结**：collect **1503**（1502 passed + 1 skipped）/ `-k p046` **117** / `-k golden` **22 零重录** / `-k p054` **120** / mypy **160·0** / black **325** / `tests/*.py` **161** / core **51** / live **19** / services **13** / AST **22·30** / `lint-imports` **3 kept** / `uv lock` **0**。
- **范围守卫 N1-N10**：换手/TE 零实现、in-solver 不扩签名、`config_v2`/`sizing`/CLI 零 diff、`round_lot*`/`cov_shrinkage` 不动、零新依赖、DP/Policy/Registry 不动、`_apply_constraints_legacy` 保留、`OptimizationContext` 不引入（P-046d 承接）。
- **覆盖映射**：T1→A/D/E、T2→B/C、T3→B/H、T4→D/H、T5→E/H、T6→F、T7→G、T8→I、T9→J；D1-D22 全部有验收项；39 例用例名在 B-F 组逐条对应。
- **下一步**：Step 8 一致性复审（机械校验器；reviewer ≠ 文档作者）。

### 3.106 P-046c Step 8 一致性复审 PASS：机械校验器 124/124、4 处 P3 当轮修（2026-11-23）

- **触发**：Step 7 CHECKLIST 落盘后，用户指令「执行 Step 8 一致性复审」。
- **复审者**：GLM-5.3-Flash ≠ CHECKLIST 作者 DeepSeek-V4.1-Flash（RULE-5 异构成立）；四文档基线 `3495683`；零代码变更。
- **方法**：机械校验器（`%TEMP%\p046c_step8_check.py`，124 项，v1→v3）+ 人工定点核验；报告落 [CHECKLIST_p046c_f2_closeout §14](CHECKLIST_p046c_f2_closeout.md)。
- **校验轨迹（诚实披露）**：初跑 v1 **117/124**（7 FAIL）→ 复跑 v2 **122/124**（2 FAIL）→ 终跑 v3 **124/124**。
  - v1 七 FAIL 定性：4 校验器自身（`**161**` 正则不匹配 `\*\*161 · 51 · 19 · 13\*\*` 复合写法 ×2；`"### 8.1"` 含 `"## 8."` 子串致 §8 切分截断 → cases=0，连带 `cases_match` / 用例覆盖两项跟随）；2 文档 P3 当轮修（IMPL 无 `F-4-2` 单独字面 → §3.3 L278 补标签注释；CK N7 无「不进 CI」字样 → 补「不进 CI、不装依赖」）。
  - v2 两 FAIL 定性：1 校验器（IMPL §4 L639 已有「不得把 pypfopt 加入依赖或 CI」等价表述 + 连写引用「用例 A4/A5」「B5/B6」「B12/B14」「C3/C6」未拆分——A5/B6/B14/C6 实已被引用，正则误报）；1 文档 P3 当轮修（**A14 / B4 无任何 CHECKLIST 引用**，可追溯性缺口 → CK A1 行补用例 B4、A3/A4 行补用例 A14）。
- **一致性九域全 PASS**：① 四文档 + 引用链；② CK 结构（80 项 / 实测列 77+2+1 / 回填前 ✅ 预填 0 / N1-N10 / 39 用例编号全覆盖）；③ D1-D22 / I1-I12 / T1-T9 连续；④ 门禁数字 1503/117/325/161 三文档命中；⑤ F 链 + O 链落点；⑥ U1-U12 全关闭；⑦ 新符号 8 个三文档齐 + 锚点 A27-A36（16 行）/ B9-B15；⑧ 39 例三处对齐 + 凸模型无 `Σw==1`；⑨ 术语 + pypfopt 排除 + O-4-1 探针节 + P-046d 零悬空。
- **回填**：J1 / J5 → ✅（回填发生在 v3 读数之后；RULE-1 允许 Step 8 项在 Step 8 内回填）；实测列 **77 × `[待 Step 9]` + 2 × ✅ + 1 × `[待 Step 10]`（J6）**。
- **修复面**：4 处文档 P3 全部措辞/引用级，零代码变更、零门禁数字变更。
- **下一步**：Step 9 TDD（红→绿 39 例 + O-4-1 手工探针 + 门禁实测回填 I1-I9 / H 组 / A-J 实测列）。

### 3.107 P-046c Step 9 TDD PASS：39 例红→绿、门禁全命中、F-S9-P046c-1（2026-11-23）

- **触发**：Step 8 一致性复审 PASS 后，用户指令「执行 Step 9 TDD」。
- **实施面（T1-T7）**：
  - `core/config.py`：`KellyConfig(fraction=0.5)` / `MaxSharpeConfig(risk_free_rate=0.0)`；`OptimizerConfig.risk_budget`；`kelly`/`max_sharpe` 两字段；新增 5 项校验（industry cap `0<x≤1` + risk_budget 四校验）。
  - `core/portfolio.py`：`_BUDGET_TOL/_ERC_RC_TOL/_INDUSTRY_CAP_TOL`；`_risk_budget_vector`；`_solve_risk_budget_convex`（无 `Σw=1`）；`_solve_mean_variance` 增 `risk_aversion` keyword；`RiskParityOptimizer` 四条件回退 + `erc_fallback` 诊断；`KellyOptimizer`；`MaxSharpeOptimizer`（Charnes-Cooper）；`IndustryCapResult` + `project_industry_cap`；工厂 +2 键。
  - `core/engine_v2.py`：导入两符号；`_WARNING_ERROR_TYPES`；`_industry_cap_warned`；`_industry_tags`；L1507 后/L1508 前插入投影块（不可行 → 落账 + emit + logger + return）。
- **红→绿**：红态 2 收集错误（`ImportError: KellyConfig / project_industry_cap`）→ 绿态第 1 轮 **34 passed / 5 failed** → 第 2 轮 **39 passed**。
- **绿前 3 处修正（全在测试侧）**：① **F-S9-P046c-1**——S5 等权起点 RC 含 −0.006358，`negative_rc` 先于 `max_iter` 触发，A6 改用等相关构型（等权 RC 全正、一步 0.1415）；② E8 行业码 0..G−1 与 D14「0=缺失」哨兵冲突 → 平移为 1..G（读数不变：0.152239 / 0.124438）；③ 引擎夹具 DataFrame 缺 `np.tile`（形状 4 vs 5×4）。
- **门禁实测（零偏移）**：collect **1503**（1502 passed + 1 skipped）/ `-k p046` **117** / `-k golden` **22**（零重录，golden 目录无变更）/ `-k p054` **120** / mypy **160·0**（CI 同款）/ black **325** / `tests` **161** / core **51** / live **19** / services **13** / AST **22·30** / `lint-imports` **3 kept** / `uv lock --check` exit **0**。
- **O-4-1 探针**：sizing kelly 腿 scale=**1.0**（`kelly_fraction_scale`/`vol_target_scale` 均 clip ≤1，原「放大」前提不成立，如实记录）；cap 触发时个股上限生效（`[0.25]*4` → `[0.2,0.2,0.3,0.3]`）；外部权重 0.4（引擎 weights 模式可达）→ **0.3** 压回，组和 0.4、Σ=1。
- **改动面**：`git status --short` = 3 源 M + 3 新测试 + 9 文档；九项零 diff 面（`config_v2`/`sizing`/`target_positions`/`interfaces`/`golden`/`pyproject`/`uv.lock`）全空；**未提交**。
- **CHECKLIST**：实测列 **79 ✅ + 1 `[待 Step 10]`（J6）**；§15 Step 9 报告落盘。
- **下一步**：Step 10 ADD 审计 + RULE-5 异构终审（reviewer ≠ 本步实施者）。

### 3.108 P-046c Step 10 ADD 审计 + RULE-5 异构终审 PASS：门禁 10/10、探针 8/8、0 P0-P2（2026-11-23）

- **触发**：Step 9 TDD PASS 后，用户指令「执行 Step 10 ADD 审计 + RULE-5 异构终审」。
- **异构**：审计者 GLM-5.3-Flash ≠ Step 9 实施者 DeepSeek-V4.1-Flash；探针独立重写（`%TEMP%\p046c_step10_add_probe.py`，不复用实施者脚本）。
- **Phase 1 门禁独立重放（10/10 全绿，零偏移）**：全量 **1502 passed + 1 skipped** / `-k p046` **117** / `-k golden` **22** + 目录无变更 / `-k p054` **120** / mypy **160·0** / black **325** / AST **22·30** / `lint-imports` **3 kept** / `uv lock --check` exit **0** / 文件计数 **161·51·19·13**。
- **Phase 2 代码 vs DESIGN 对齐（D1-D22 分组核验全过）**：ERC 段读码（diag 预判 / 快速路径两行逐字 / F-4-2 前置 / fallback 重算在 else 内不覆盖预算解 / 诊断 zero_vol 优先）；预算凸模型约束无 `Σw==1`；Kelly `risk_aversion=1/f`；MaxSharpe Charnes-Cooper 六约束 + 反变换；投影 D13-D17 逐项；引擎单插入点 + ICE 四动作 + logger.info 四数；零改动面九项 git 全空；N1/N7/N10 grep 0 命中（`turnover` 命中均在既有文件，非本批改动面）。
- **Phase 3 探针独立重放（8/8 PASS）**：R1a 两资产负相关逐位复现 RESEARCH E1 原值（w=[0.599999,0.400001]、rc=[0.499987,0.500013]）；R1b 5A SPD rc_dev=1.23e-05；R2a 缺失补剩余 [0.5,0.125×4]；R2b 部分和>1 ValueError；R3 外部权重 0.4→0.3 压回；R4 未触发逐位不变（含 int dtype）；R4b 触发时期货列原值保留 + dtype 提升；R5 不可行 ICE 全参数。
- **Phase 4 结论**：**PASS**；**0 P0 / 0 P1 / 0 P2**；1 观察 **O-R5-P046c-1**（`project_industry_cap` 未触发路径保留原 dtype，触发路径提升 float64 而期货列保留原值——与 D16「逐位不变」一致，登记不修）。
- **CHECKLIST**：实测列 **79 ✅ + J6 × 1 `[待 Step 10]`**；§16 审计报告落盘；状态链 §13 同步。
- **收口（2026-11-23）**：用户授权后提交 `6ac07eb`（16 files +4011/−27）+ CI run `45187900624` 四 job 全绿；收口提交 `79cb661`（J6 回填 + 批次关闭）+ CI run `45188994101` 四 job 全绿；CHECKLIST **80/80 ✅**，P-046c 批次关闭。

### 3.109 T3 台账卫生：U-P047-2 关闭 + U-P051b-8/11/12/13/14 建行（2026-11-23）

> **档位**：**T3 轻批**（Layer-0 纯文档：仅 `docs/PROGRESS.md`；零代码 / 零门禁 / 零真值源变更）。裁剪理由：断档项定义均已存在于 [RESEARCH_p051b §8/§15/§16](RESEARCH_p051b_strategy_templates.md)，本次仅补建跟踪行 + 修正过时状态，无设计决策。

- **① 触发**：「分析下一步任务」核出两处台账不一致：U-P047-2 仍标 pending（实际 P-046c 已交付非等风险预算）；U-P051b-8/11/12/13/14 只在 §3.59 正文出现、**未在 §1.4 待办表建行**（同型断档第 8 次）。
- **② 取证**：`risk_budget` 交付证据见 §3.107 / CHECKLIST C6-A8（RC 误差 5.67e-05）；5 项定义逐字取自 RESEARCH_p051b L145/L148/L149/L150/L151（U-P051b-8/11/12/13/14），裁决列已在该表冻结（独立批次 / 独立批次 / `agents/` 独立批次 / 仅事件因子 / 仅外生输入）。
- **③ 裁决**：U-P047-2 → **done**（随 P-046c）；5 项 → **pending 建行**（P3，沿用 RESEARCH 已冻结的批次归属，不新开裁决）。
- **④ 落账**：§1.4 表 +1 done 行 +5 新行；本 session §3.109。
- **⑤ 回退点**：`git revert` 本条文档提交即可（零代码、零门禁影响）。
- **验证**：`grep -c "^| U-P051b-" docs/PROGRESS.md` = **5**（建行数）；U-P047-2 行状态词为 `done`。

### 3.110 O-P051a-2 关闭：overlay vol 腿单位口径修复（T2 小流程，2026-11-23）

> **档位**：**T2 小流程**（Layer-1 可逆小补，先例 P-016：DESIGN + CHECKLIST 两件套，裁剪理由登记于 [DESIGN §头部](DESIGN_o_p051a2_overlay_vol_units.md)）。改动面 3 文件（引擎 1 行 + 注释 1 行 + 既有用例期望值），零新增用例。

- **① 缺陷**：`apply_overlay` 的 vol 腿 `scale = min(target_vol / σ_p, 1.0)`（`core/sizing.vol_target_scale`）要求 Σ 与 `target_vol` **同频**；`RiskOverlayConfig.target_vol` 为**年化**，而引擎 overlay 分支传**日频 Σ** → `min(0.15/0.02, 1)=1.0`，vol 腿**静默失效**（默认 `target_vol=None` → latent，P-048/P-051a 门禁全绿未暴露）。
- **② E1 取证**（`%TEMP%\o_p051a2_probe.py` 可重放）：日频 Σ=[[0.0004]] + target=0.15 → scale **1.000000**；Σ×252 → **0.472456**；解析式 `0.15/(0.02·√252)` = **0.472456** 逐位一致。
- **③ 决策 D1-D5**：D1 引擎叠加前年化 Σ（`* TRADING_DAYS`，sizing L1475 同构先例）；D2 函数层契约为准（`vol_target_scale` / `apply_overlay` 零改动，I5 纯函数用例必须保持）；D3 既有引擎用例期望值改年化口径 + 非 clip 断言；D4 `RiskOverlayConfig.target_vol` 注释补「年化」；D5 默认 `None` 零影响。
- **④ 行为变更登记**：显式配置 `target_vol` 时，`scale_vol` 由「恒 1（clip）」变为真实值 `min(target_vol / σ_annual, 1)`——这是缺陷修复的预期语义变化；默认 `None` 路径逐位不变（golden 22 零重录）。
- **⑤ 落码**：[engine_v2.py L1498](../core/engine_v2.py)（`cov = cov_matrix.to_numpy() * TRADING_DAYS` + O-P051a-2 注释）/ [risk_overlay.py L52](../core/risk_overlay.py)（注释「年化目标波动」）/ [test_p048_overlay_engine.py](../tests/test_p048_overlay_engine.py)（`sigma_annual = sigma_daily * sqrt(TRADING_DAYS)`；`expected = min(1.0, 0.01/sigma_annual)`；新增 `< 0.1` 非 clip 断言）。
- **⑥ 门禁实测**：全量 **1502 passed + 1 skipped**（132.76s，collect 1503）/ `-k p048` **23** / `-k golden` **22** + 目录空 / `-k p046` **117** / `-k p051` **120** / mypy **160 files · 0** / black **325 unchanged**（本会话复核）/ AST **22 · core 30** / `lint-imports` **3 contracts kept** / `uv lock --check` exit **0** / `tests/*.py` **161**。
- **⑦ 范围守卫**：`core/sizing.py` / `core/config.py` / `core/config_v2.py` / `tests/golden/` 零 diff（N1-N4）；未新增测试文件与用例数（collect 1503 不变）。
- **⑧ 回退点**：`git revert` 单提交（3 文件，无数据迁移 / 无锁变更 / 无 golden 重录）；回退后果 = 显式 `target_vol` 回到静默失效，须在台账注明。
- **⑨ 台账**：[CHECKLIST_o_p051a2](CHECKLIST_o_p051a2_overlay_vol_units.md) **15/15 ✅**（A4 + B4 + C7，`[待 Step 9]` 清零）；§1.4 O-P051a-2 行 → **done**。
- **⑩ 收口（2026-11-23）**：用户授权后提交 `076551d`（6 files +198/−8，`79cb661..076551d` 已推送）+ CI run `45191907252` 四 job 全绿（lock-check 8s / arch-check 53s / test 3.11 3m20s / test 3.12 5m16s）；**批次关闭**。

### 3.111 P-060 Step 1 调研：模拟数据驱动的模块级三层验证扩面（2026-11-23）

> **档位**：**预计 T1**（实现落 `tests/`/`scripts/`；先立项裁决 U-P060-1..6）。本 session 仅 Step 1 调研，**零代码变更**。

- **触发**：用户「使用模拟数据针对已实现的模块进行单元测试-集成测试-全量测试，充分检查模块计算/意图实现/边界与异常条件处理的准确性——请执行调研」。
- **交付**：[RESEARCH_p060_module_verification](RESEARCH_p060_module_verification.md)（13 节）：三层定义（unit/integration/full）、9 类现有资产盘点、E1 覆盖率与静态映射、G-P060-1..12、M-A/M-B/M-C/M-D 方案对比（7 维 + A1-A9 外部锚点）、S1-S12 规格、B1-B4 拆分、I1-I10、U-P060-1..6。
- **E1 读数 @`b1afe29`**：全量 **1502 passed + 1 skipped**（collect 1503）；生产四包覆盖率 **85.80%**（10437/12165，198.95s）；filter+agents **44.07%**（2499/5670，193.57s）；加权 **72.53%**；`-k p059` **63** / golden **22**；静态 102 模块中 **11** 个零直接引用（其中 `services/market_gateway` **0%**，`rebalance` **34.6%**，`factor` **64.7%**，services 包 **74.54%**）。
- **关键结论**：① 场景层（P-059）强、模块层不均衡；② 最大风险是 **oracle 质量**（golden 只能防回归）而非覆盖率数字；③ 推荐 **M-A 分层矩阵**（覆盖率仅诊断+棘轮，不作唯一目标）；④ 建议拆 **P-060a（core 单元）/ P-060b（services 集成）/ P-060c（全量与遗留）**。
- **裁决（用户）**：U-P060-1/2/3（2026-11-23）→ **生产四包** / **三批 a/b/c** / **覆盖率诊断+棘轮**；U-P060-4/5/6（2026-11-24）→ **A + 独立 commit**（P1/P2 当批修、P3 登记）/ **A 默认 + B 白名单**（Clock/RNG/Transport/Humble Object 四条准入）/ **A 仅诊断**（独立命令、informational、不 blocking）。**六项全部闭合**。
- **证据补强（2026-11-23）**：RESEARCH 新增 **§9.1（A10-A38）**，为 U-P060-4/5/6 补社区案例、高票问答与行业政策锚点，并逐条标注支持/反向：① -4 裁定 A（P1/P2 当批修但须**独立 commit** + 复现用例，P3 登记；A11 K8s / A12 PagerDuty / A13 Atlassian 支撑，A15 Fowler 为反向但只反对推迟）；② -5 裁定 **A 默认 + B 白名单**（仅 Clock/RNG/Transport/Humble Object，纯测试开关与为 mock 造 wrapper 一律拒，A17-A26，反 C 引 A19 DHH）；③ -6 裁定 **A 仅诊断**（A27-A38：coverage.py/pytest-cov 官方、SO #8229236、pip/pydantic 先例；须独立命令不写 addopts、informational、`pragma: no branch` 处理、硬门禁只对新增代码行覆盖）。
- **Step 4 复审后修订（2026-11-24）**：DESIGN 新增 **§17 修订记录（F-11..F-17 全闭合）**，REVIEW_step4 追加「作者响应」。关键修正：**F-11 复审前提有误**——CI mypy 命令（[tests.yml:46](../.github/workflows/tests.yml#L46)）只查 `scripts` 等生产路径、**不含 `tests`**，故 11 个测试文件无影响、**无需改 `pyproject.toml`**；真实约束仅新增 `scripts/coverage_snapshot.py` 须全量标注（files 160→161 / 0 error）。其余：T-A04 收窄为「公式一致性 + pending-semantics」；§10 实现单轨（monkeypatch/mock，本批不启用白名单）；基线统一 Step 2 重放（10432/12165，RESEARCH §3.1 加 5 行差异脚注）；未达 O2 登记 G-P060-13；docstring 统一 `T-ID | oracle=...`；分支覆盖首采固定 P-060c 后。
- **Step 5 实施文档（2026-11-24）**：交付 [IMPL_p060a_implementation](IMPL_p060a_implementation.md)。P-060a 参数化细化 **42 → 54 例**（execution 10 / factor 16 / rebalance 17 / tracker 7 / registry 4，DESIGN 记 F-18，总数 92→104）。**外部源码锚点 X1-X29**（成本：vectorbt/backtrader/zipline/qlib/rqalpha/平方根冲击；因子：scipy/jqfactor/Alphalens/R-NIST/pandas；再平衡：zipline events/bt algos/pyfolio/empyrical/quantstats/pluggy/stevedore），全部 raw 源码实开核对。**登记 6 项社区语义分歧（D-01..D-06）**：tanh 软截断 vs 硬截断、MAD 未乘 1.4826、回撤触发用上期净值 vs 历史峰值、波动 ddof=0 vs 1、registry 覆盖 vs pluggy 报错、周/月最后交易日（一致）。按 DD9 全部**锁定现状、零生产改动**，D-01/03/04 登记 P3 提案交 Step 6 裁决。
- **P-060a Step 8 一致性修复（2026-11-24，GLM-5.3-Flash ≠ 作者，异构成立）**：CHECKLIST §9.1 七条发现**全部闭合**。① **T-A16 重号** → rebalance 对拍组改 **T-A11f**（函数 `test_p060a_a11f_weekly_monthly_match_independent_calendar`，54 例计数不变）；② IMPL §4.2-4.5 标题例数 11/12/6/3 → **16/17/7/4**，§5 表同步；③ DESIGN DD2 oracle 词表扩为 **11 值**（+boundary/state/manual-calendar/priority/pending-semantics），54 处 docstring 零改动；④ IMPL T-A18 卡片扩为 5 分支、T-A19a 改五类错误；⑤ T-A23 删 `change_report`（属 P-060c）；⑥ DESIGN §4.4 T-A18 由误写的「settle T+1」改为**期货逐日结算（P-050 D2）**；⑦ IMPL 头行状态改「Step 5-7 完成」、G5/G6 口径改 **160/330**（161/337 为 P-060c 收口目标）。**复验**：G4 `-k p060` **54 passed**（3.88s）、rebalance 模块 collect **17**（含 a11f）、`black --check .` **330 unchanged**；CHECKLIST 机检 **62 = 59 + 3**、实测列零预填保持。DESIGN §17 增补 F-S7 行。下一步 **Step 9 独立复跑验收**（58→59 项回填）。
- **P-060a CI 触发与 run 回填（2026-11-24）**：用户指示「推送触发 CI」→ push **`b1afe29..fdd3adf`**（master，origin StormstoutLau/Factor_Trading）→ run **45325309685** 四 job 全绿：lock-check **13s** / test 3.11 **4m17s** / test 3.12 **4m54s** / arch-check **49s**（`gh run watch` 实候）。CHECKLIST F2 实测列回填 run id；发现 **F-S10-P060a-1（P3 笔误）**：F2 预写 job 清单（3.10/3.11/3.12/lock-check）沿自 P-059 时代，实际 workflows 为 **3.11/3.12/arch-check/lock-check**，已订正。关闭 docs commit `docs(P-060a)`。
- **P-060a Step 10 终审与批次关闭（2026-11-24，GLM-5.3-Flash ≠ 作者，异构成立）**：**62/62 ✅ / 0 ❌，批次 P-060a 关闭**。**D8 提交**：commit **`4bb9eaa`** `feat(P-060a): 模块级单元验证第一批（core 54 例 + G1-G10 门禁全绿 + covA 四包 88.07%）`，**12 files +2645**（5 测试 + 6 新文档 + PROGRESS），用户明确授权后执行，HEAD 基线 `b1afe29` 未漂移。**D9 关闭回填**：CHECKLIST 状态头/F1-F3/§8 预填表/§9 小结/§10 Step 9 小结（59✅ + F-S9-P060a-1 MemoryError 环境非缺陷、F-S9-P060a-2 I10 口径确认）/§11 终审小结；本条目 + 关闭 commit `docs(P-060a)`。**DD7 达成**：workflows 零 diff，本批仅本地 commit 未 push（CI 触发随 push 指令顺延）。**遗留台账**：G-P060-13（factor 76.7%，P-060c 补 2 例待裁决）、U-P060-7（CI 接入）、U-P060-10（exec type 日志缺陷 P3）、P-060b（services/live 38 例）→ P-060c（12 例 + coverage_snapshot.py + 分类 106/106 + 分支覆盖首采）。
- **P-060a Step 9 独立复跑验收（2026-11-24，GLM-5.3-Flash ≠ 作者，异构成立）**：**59/59 门禁项回填 ✅**。G1 全量 1556+1 (collect 1557) / G2 22 / G3 63 / G4 54 / G5 160 files 0 error / G6 330 unchanged / G7 四包 88.07%（core 89.56%，factor 76.7% 登记 G-P060-13） / G8 11 / G9 6 / G10 18条7层 / 范围守卫空 / 依赖守卫零 diff。MemoryError 仅为环境问题（matplotlib/Tcl），不影响测试逻辑。CHECKLIST 机检 62 = 59✅ + 3[待 Step 10]。DESIGN §17 增补 F-S9 行。下一步 **Step 10 终审**（待用户授权提交 12 文件）。
- **P-060a Step 7 CHECKLIST（2026-11-24）**：产出 [CHECKLIST_p060a_module_verification](CHECKLIST_p060a_module_verification.md)，**62 项** = A 组 DoD **7**（DoD-2 拆包级/单文件）+ B 组交付物 **7** + C 组不变式 **9**（I9 移出）+ D 组 T-ID **24 行** + E 组门禁 **12** + F 组提交/文档 **3**；实测列**零预填**（`[待 Step 9]` **59** + `[待 Step 10]` **3**，机检 62 = 59 + 3）。**范围外**：DoD-3 分支覆盖首采、DoD-7 模块分类 106/106、`coverage_snapshot.py`/`coverage_baseline.json` → P-060c；**残余**：G-P060-13（factor 76.7% < 80%，差 9 行）登记不放宽。**Step 8 待修 7 条**：F-S7-P060a-1 **T-A16 重号**（rebalance 对拍 vs tracker 权重，建议改 T-A11f）/ -2 IMPL §4 标题例数 11/12/6/3 ≠ 16/17/7/4 / -3 oracle 词表越界 17 例（boundary/state/manual-calendar/priority/pending）/ -4 IMPL 卡片分支数（T-A18 3→5、T-A19a 4→5）/ -5 T-A23 含 `change_report` 但模块不在本批 / -6 DESIGN §4.4 T-A18 误写为「T+1」而实际为期货逐日结算 / -7 IMPL 头行状态「未落代码」与 G5/G6 全量目标口径滞后。**I10 口径**：带覆盖率轮 321.10s 不计入预算，无覆盖率轮 138.03s。下一步 **Step 8 一致性修复**。
- **P-060a S5-6 全门禁（2026-11-24）**：G1-G10 全 PASS。**G1** 全量 **1556 passed + 1 skipped**（collect **1557**；带覆盖 321.10s / 无覆盖 138.03s）；**G2** golden **22**、**G3** p059 **63**、**G4** `-k p060` **54**（=计划）；**G5** CI 同款 mypy **160 files / 0 error**；**G6** `black --check .` **330 unchanged**；**G7** covA 四包 **10714/12165 = 88.07%**（O1 阈值 10705，**超 9 行**）、core **89.56%**（基线 86.46%），逐包均 ≥ 基线−0.5pp；**G8** 不变式 **11**、**G9** 契约 **6**、**G10** 场景 **18 条 / 7 层**；范围守卫 `git diff core live services strategies filter agents` **为空**（DD9）。**单文件**：`rebalance` **100%**、`tracker`/`execution`/`registry` 99%、`event_log` 86%、`diagnostics` 79%、**`factor` 76.7%**（目标 ≥80%，差 9 行；主体为 `FactorCombiner.combine` L514-566 53 行，不在卡片范围）→ 按 **F-15/U-P060-9 登记残余缺口 G-P060-13**，不放宽标准、不临时加例。**口径注**：G7 脚本属 P-060c，本批手工等价判定；321s 为带覆盖率诊断轮，I10 的 300s 预算按无覆盖轮计量（留 Step 6 复核）。残留 services/market_gateway 0% 等属 P-060b。下一步 **Step 6 实现复审**（reviewer ≠ 作者）。
- **P-060a 落码 S5-5（2026-11-24）**：新建 `tests/test_p060a_registry_diagnostics.py`，**4/4 绿**（0.44s）；`-k p060a` 聚合 **54 passed**（与计划一致）；golden **22** / p059 **63** 通过；`black` 已格式化。覆盖注册表 CRUD/重名覆盖/未注册 KeyError/工厂异常、`create_or_default` 双分支、六类装饰器 + inventory、诊断分类/去重/降级/raise/off、事件日志双写/ring buffer/过滤/订阅/close/reset。**实测**：`raise_if_needed` 抛 `ExceptionGroup`（非 RuntimeError），断言按实际类型。下一步 **S5-6 全门禁 G1-G10 + covA**。
- **P-060a 落码 S5-4（2026-11-24）**：新建 `tests/test_p060a_tracker_api.py`，**7/7 绿**（1.11s）；golden **22** / p059 **63** 通过；`black` 已格式化。覆盖权重（期货 notional / 负股开关）、行业暴露（缺映射/零持仓/负股跳过）、`settle` 四分支（无 specs / 无期货 / proxy / 无效回退价）、`validate_positions` 五类错误、绩效 ddof=0 口径、`reset`、`update_market_values` 四跳过分支。下一步 S5-5（registry 4 例）。
- **P-060a 落码 S5-3（2026-11-24）**：新建 `tests/test_p060a_rebalance_triggers.py`，**17/17 绿**（0.99s）；golden **22** / p059 **63** 通过；`black` 已格式化。**`core/rebalance.py` 单文件即 100%（153/153）**，覆盖 `BaseTrigger` raise、`build_trigger` 四 method、四频率日历（weekly/monthly 与 pandas 独立分组对拍）、三条件触发与优先级、Hybrid min/max、空日历 stats。D-03 回撤口径（上期净值）已在 docstring 注明。下一步 S5-4（tracker 7 例）。
- **P-060a 落码 S5-2（2026-11-24）**：新建 `tests/test_p060a_factor_branches.py`，**16/16 绿**（1.36s）；golden **22** / p059 **63** 通过；`black` 已格式化。`_neutralize` **304-397 全段覆盖**（含 `regression` / `degenerate_columns` 两桶故障注入），`_reverse` / `_standardize` 三方法 / `_fill_missing` 三路命中。观测：`tanh` 对 100 饱和至上界 5.5（支持 D-01 软截断注释）。下一步 S5-3（rebalance 17 例）。
- **P-060a 落码 S5-1（2026-11-24）**：新建 `tests/test_p060a_execution_cost.py`，**10/10 绿**（0.60s）；golden **22** / p059 **63** 通过；`black` 已格式化。覆盖目标分支：L267-268 / L277-278 / L371-376 / L443 / L511-522 / L538-548。**实测发现（U-P060-10）**：`execution_price_type` 非枚举时解析层正确回退、但成功日志读 `.value` 抛 `AttributeError` → 订单失败；本批不锁定该缺陷，Step 6 裁决。下一步 S5-2（factor 16 例）。

### 3.112 P-061 Step 1 调研：全周期可追溯性与可视化审计（2026-11-24）

> **档位**：待裁决（建议 **T2**：新增 `scripts/` + `web/` 只读视图，不触碰 core 交易路径）。本 session 仅 Step 1 调研，**零代码变更**。

- **触发**：用户「分析当前框架是否有日志机制与可视化追溯功能，能够可视化追溯策略-标的-执行-调仓-平仓等全周期动作，实现与验证结果对齐，方便后续排查；进行详细调研，可以使用社区相关类似轻量开源框架」。
- **交付**：[RESEARCH_p061_observability_traceability](RESEARCH_p061_observability_traceability.md)（13 节）：8 跳链条 × 现有载体 × 差距矩阵（G-P061-01..12）、9 条关键否定证据（E1-E9）、8 个社区锚点、M-A/M-B/M-C/M-D 四方案七维对比、S1-S10 规格、I1-I10 不变式、U-P061-1..7 裁定项；**§13 详细方案分析**（Step 1.5）含钩点可行性地图、7 条最小 seam（SEAM-1..7）、三宽表字段级设计、行数估算、视图三选一、与 `change_report` 边界、分期/验收/回退、能力上限、决策树。
- **基线**：`4367775`（P-060a 关闭并推送；collect **1557** / golden **22** / `-k p059` **63** / mypy 160·0 / black 330）。
- **关键结论**：① **有日志，无追溯**——EventLog 双写 + 六层 dump + outbox/ledger + manifest 各自成立，但全仓无 `correlation_id/trace_id`；② **有验证，无对齐**——`compare_runs` 只能证明两次运行的层差异可解释，无 trace↔NAV↔golden 机械对齐；③ **有页面，无真相**——Streamlit 5 页为硬编码假数据、`web/server.py` 仅 9000 端口静态托管；④ 六层 dump 是「事后分层快照」而非「逐动作事件流」；⑤ 测试侧 `TraceRecorder`（日桶 + `state_events` + 拒绝原因闭集）是**最接近目标的原型**，可升格为生产 trace 契约。
- **新增否定证据**：E1 `REBALANCE` 仅 `{date,n_targets}`；E2 `DAY_END` 仅 `{date,total_value}`；E3 `Trade` 无 `reason`；E4 `core/stops.py` 在 `engine_v2` **零引用**（止损原因计算后丢弃）；E5 无 trace 主键；E6 回测不发 `AUDIT_*`；E7 `web/server.py` 为 `SimpleHTTPRequestHandler`；E8 Streamlit 假数据；E9 `event_log_path`/`dump_layers_dir` 默认均 `None`。
- **推荐方案**：**M-B 分三期**（B1 = M-A 零依赖静态汇总；B2 = 主键 + 三宽表 + 原因闭集 + `alignment.json`；B3 = 静态时间轴）；M-C（SQLite+Datasette）仅 `--sqlite` 可选；M-D（Prometheus/Grafana/Loki）明确不做，沿 `UPGRADE_MASTER_PLAN` §7.13 悬置结论。
- **关键分叉 U-P061-4**：若不允许 core 内加默认关闭的 trace seam，则 G-05/G-06 无法闭合（平仓原因与拒单码拿不到），M-B 只能事后推断。
- **Step 1.5 详细方案分析（用户「先落详细方案分析」）**：新增 §13（10 小节）。钩点逐跳核实：因子值/目标权重/目标股数/可买卖/停牌 ST 均可直接取得（✅）；触发分支、订单 ID、拒单原因、逐股持仓需补（❌/⚠️）。**最小 seam 7 条**（SEAM-1 触发决策 / -2 targets / -3 order_seq / -4 双路径 12 处拒单打点 / -5 成交关联 / -6 平仓 reason / -7 日末逐股持仓），均为只读追加、collector=None 时立即 return。**S1 主键修订**：`manifest.run_id` 在运行结束才生成（`uuid4`，manifest.py L160-162），故改为 `trace_id={date}|{stock}` + `alignment.json` 关联 run。**能力上限（关键）**：`core/stops.py` 未接入 `engine_v2`，`stop_loss/trailing_stop/take_profit/time_stop` 四值在 B2 中**不会出现**，平仓原因仅 `rebalance/final_liquidation/delisted`；补 stop 需 P-045 接入（行为变更）→ 新增 **U-P061-7**。附带观察：O1 波动率触发因未传 `volatility` 永不命中；O2 L4 `reason` 恒为 `rebalance`；O3 旧 `trades.csv` 缺 `net_amount`；O4 CSV 丢逐股持仓。
- **Step 2 异构复审 PASS-WITH-COMMENTS（2026-11-24，GLM-5.3-Flash ≠ 作者 DeepSeek-V4.1-Flash，异构成立）**：裁决前置——用户「按这个方案来」→ **U-P061-1..7 按建议列全部闭合**（M-B 三期 / 允许最小 seam / stop 接入独立批次）。复审方法：E1-E9/O1-O4/钩点行号逐条对源码 + 以「订单一生」穷举 engine_v2 分支 + 末日时序核对。**0×P0/P1 + 4×P2 + 4×P3，当轮全闭合**（[REVIEW_p061_step2](REVIEW_p061_step2.md)，RESEARCH §14 修订记录，另 F-09 为落修订时自查 P3：§6 S1 旧主键与 §13.4.1 矛盾，已对齐）：**F-01**（P2）订单创建位 2→**4 处**（漏 `_queue_urgent_order` L515-531 强平/换月、`_try_fallback_order` L1297-1302 fallback 立即成交）；**F-02**（P2）**执行字段事实源错误**——次日路径成交后从不 `mark_executed`（L1799-1805），`execute_date/execute_price/filled_qty` 须由 fill 派生；**F-03**（P2）fallback 跨标的成交（fill 属替补、原单被标 executed，L1302-1307）→ `replaces_order_ref` + 双登记；**F-04**（P2）末日时序——DAY_END 早于 `_force_liquidation`/`_refresh_last_nav`（L695-702），末行须仿 `update_last_nav` 覆写；**F-05**（P3）SEAM-4 打点 12→14；**F-06**（P3）S9 退出码改 0/1（`change_report` 无 2）；**F-07**（P3）liquidation/roll 订单豁免取消/过期补注；**F-08**（P3）`trace_fill.order_ref` 增 `"direct"` 哨兵（强平直接成交无订单），对账规则改「以 fill↔trades.csv↔NAV 三源为准」。**设计原则修正**：以成交为事实源、订单为过程记录。零生产代码变更。
- **Step 3 DESIGN（2026-11-24）**：交付 [DESIGN_p061](DESIGN_p061_observability_traceability.md)（17 节）。**DD1-DD12**：主键 `{date}|{stock}` + 全运行 `order_seq`；**以 fill 为事实源**（F-02/03/08）；seam 仿 `event_bus` 注入且 collector=None 即 return；**配置命名避让**——`cli.py --trace-dir` 已绑定 `dump_layers_dir`，新字段用 `audit_trace_dir`/`audit_trace_full` + CLI `--audit-trace-dir`；显式声明新增 cfg 字段导致 `input_fingerprint` 漂移（golden 不依赖，T-B15 只锁同版本稳定）；14 拒单点共享 `classify_reject`；fallback 双登记；direct 哨兵；**末日覆写须插在 `_refresh_last_nav` 的 `dumper.enabled` 早退之前**（默认 dump 关闭时仍生效）。**文件布局**：新增 `core/trace.py` + `scripts/trace_report.py` + 4 测试文件。**测试 37 例**（T-A 10 / T-B 15 / T-C 8 / T-D 4），oracle 含 P-059 `TraceRecorder` 对照。**门禁 G1-G14**（新增 G11 lint-imports、G12 零行为 sha256、G13 对齐残差、G14 依赖零 diff）。**批次 B1 报告 → B2 seam+产物 → B3 视图**；**待裁决 U-P061-8..10**（命名 / B1 独立合并 / 不用 Lightweight Charts）。零代码变更。
- **Step 4 DESIGN 异构复审 PASS-WITH-COMMENTS（2026-11-24，GLM-5.3-Flash ≠ DESIGN 作者 DeepSeek-V4.1-Flash，异构成立）**：**0×P0/P1 + 3×P2 + 3×P3，当轮全闭合**（[REVIEW_p061_step4](REVIEW_p061_step4.md)，DESIGN §18 修订记录）。**P2×3**：**F-10** run 末 `mark_expired`（L721-722）在最后一次日末差分之后执行 → 仍 pending 订单永停 `retry`，`finalize` 增 `remaining_orders` 终扫 + `order.status` 终态解析；**F-11** T-B01/G12 原表述同义反复（两次 None 证明不了 seam 零行为）→ 改**同 cfg 对跑**（None vs `<tmp>`，trades/snapshots/pending_events 三 CSV sha256，指纹必异属预期），DoD#3 改同 commit 对跑；**F-13** alignment 残差只对纯多头成立（期货 `SELL_SHORT`/`BUY_TO_COVER` 下恒非零 → G13 假失败）→ 改**逐标的带符号流量恒等式**（四方向统一符号）。**P3×3**：F-12 G6 计数 330→**336**（原写 334）；F-14 S1 前移至 `if` 之前（非触发日也记录，可答「为什么这天没调仓」）；F-15 Streamlit 页 glob 修正。**复审确认关键语义**：`max_pending_days=5/10` 且队列 `mark_expired` 先于当日再平衡 → 同日创建过期不可能（run 末除外）；活跃集含 PARTIAL；`cancel_*` 仅作用 PENDING；末日强平默认追加第二次快照。**§16 七问逐条回答**（Q1 order_seq 足够 / Q2 同日过期不漏 / Q3 支持 audit_* / Q4 指纹声明足够 / Q5 分类器入参覆盖并移除死参数 expired / Q6 对照 oracle 独立成立 / Q7 同 cfg 对跑 sha256）。U-P061-8/9/10 复审均支持建议列，待用户裁决。零代码变更。
- **Step 5 IMPL 实施方案（2026-11-24）**：交付 [IMPL_p061](IMPL_p061_traceability.md)（8 节）。**外部源码锚点 X1-X14**（实际打开核对）：NautilusTrader《Event Sourcing》三层身份（correlation/causation/message id）+ `seq` 为唯一重放权威 + fail-stop 不中断（X1/X2）；`nautilus-event-store` README 的 entry_hash/manifest 始末/seal（X3）；zipline `order.py` 的 `ORDER_STATUS` 与 `reject(reason)`/`hold(reason)`（X4/X5）及 `uuid4().hex` 随机主键反例（X6）；backtrader 9 态 + `refbasis=itertools.count(1)` 单调 ref（X7）；Freqtrade Exit Reason Stats 与 `exit_reason` 闭集（X8/X9）；OpenLineage runId/`outputStatistics`/追加式更新（X10）；W3C `trace-id` 16 字节全零非法（X11）；QuantStats 模板占位符 + base64 内联单文件 HTML（X12）；Python uuid4 随机不可复现（X13）；pandas `to_csv` 的 `lineterminator` 默认 `os.linesep` → 固定 `\n`（X14）。**语义分歧 D-01..D-06**：确定性 `order_seq` vs zipline uuid / 不引入 HELD / 拆 reject_reason 与 close_reason / CSV 无哈希链 / 业务键非随机 / manifest 沿用 run 末写。**37 例任务卡**按 4.1-4.4 冻结（T-A10 / T-B15 / T-C8 / T-D4），**实施步 S5-1..S5-5**（B1 8 例 → B2 采集 18→33 → B3 37）。零代码变更。
- **Step 6 IMPL 异构复审 PASS-WITH-COMMENTS（2026-11-24，GLM-5.3-Flash ≠ IMPL 作者 DeepSeek-V4.1-Flash，异构成立）**：**0×P0/P1 + 3×P2 + 3×P3，当轮全闭合，37 例总数不变**（[REVIEW_p061_step6](REVIEW_p061_step6.md)，IMPL §9 / DESIGN §19 修订记录）。方法：X 锚点逐条对照本会话一手抓取文本（14/14 吻合）+ 任务卡逐卡代入引擎实测语义 + 跨文档一致性。**P2×3**：**F-17** F-10 终扫无专属验收断言（T-B14 无存活订单、T-B08 过期在中段）→ T-B14 扩展「零成交 + 1 张 cash_short 存活订单 → 终扫 expired」；**F-18** DESIGN S9「缺产物→exit 1」与 T-C03「manifest 缺失→exit 0」直接矛盾 → **两级产物规则**（核心 trace_*.csv/alignment.json 缺→1；辅助 manifest/snapshots/L1-L6/pending_events 缺→missing[]+0，不可算项标 degraded），RESEARCH S9 / DESIGN §9.1 / IMPL T-C03 三处同步，T-B01 补 `enable_pending_orders=True` 注记（否则 pending_order_events.csv 不生成）；**F-20** 引擎 `retry_count` **仅成交路径递增**（pending.py L169/L182/L390：mark_partial/mark_executed_full/队列 mark_executed），14 个拒单点与次日路径均不递增 → DESIGN §7.1 该列来源 "order" 对「未成交即过期」恒 0、T-B08 原断言「递增」必败 → 事实源改 **collector 自计数**（on_order_rejected +1）。**P3×3**：F-16 IMPL §2 标题 X1-X13→X1-X14；F-19 TraceConfig.out_dir 改 `Path | None`（None→enabled=False）；F-21 T-B04 精确化 `N_days=5`（`range(0,len,n)` 首日即触发已核验，触发日 1/6/11/16）。**七问回答**：S1-S8 只读追加成立 / S4 一一对应且 failed_orders 不重复计数 / 三 CSV sha256 足够 / 闭集边界明确 / order_seq 不受集合遍历影响 / D-01..D-06 同意 / HTML 标数据来源（并入 T-C05）。零代码变更。
- **Step 7 CHECKLIST（2026-11-24）**：交付 [CHECKLIST_p061](CHECKLIST_p061_traceability.md)，**64 项** = A 组 DoD **6** + B 组交付物 **9** + C 组不变式 I1-I12 **12** + D 组 T-ID **20 行（覆盖 37 例）** + E 组门禁 G1-G14 **14** + F 组提交/文档 **3**。**实测列零预填**：`[待 Step 9]` **61** + `[待 Step 10]` **3** = 64，`✅` **0**（机检逐组行数 6/9/12/20/14/3 与标记数一致）。**目标读数**：collect **1594**（1557+37）/ `-k p061` 37 / golden 22 / p059 63 / mypy **162** / black **336** / 四包逐包 ≥ 基线−0.5pp + `core/trace.py` ≥80%。**范围外登记**：U-P061-7（stops 独立批次）、U-P061-10（不引 Lightweight Charts/Datasette）、U-P061-6（CI 不接入）、G-09（Streamlit 仅标注不改逻辑）、engine_v3_vector 不覆盖。**Step 8 交接 6 条**含「B1 schema 归属」待核项（B1 脚本常量 vs B2 单一来源的临时重复）。零代码变更。
- **Step 8 文档一致性审查（2026-11-24，GLM-5.3-Flash ≠ 作者，异构成立）**：机械扫描（旧口径 `36 例/334/X1-X13/00_*.py/两条创建路径` 在 P-061 活跃文档零残留）+ CHECKLIST §9 交接 6 条逐项核 + 计数链复算全部吻合（1594 = 1557+37 / 37 = 10+15+8+4 / 336 / 162 / 64 = 6+9+12+20+14+3 / 61+3）。**0×P0/P1 + 2×P2 + 3×P3 当轮全闭合**（CHECKLIST §10，F-S8-P061-1..5）：**P2×2** —— **F-S8-1** B1/B2 schema 常量双源风险（裁决：B1 临时自带 + S5-2 强制收敛 `from core.trace import`，落 IMPL §4.3/§5 + CHECKLIST B2）；**F-S8-5** RESEARCH §13.4.3 `qty_by_side` 仍两方向（F-13 未同步 → 改四方向 + 补 signed 恒等式）。**P3×3** —— **F-S8-2** CHECKLIST F1 漏 B3 的 web 5 处修改（改 6 新增 + 8 修改）；**F-S8-3** DESIGN §11.3 T-C03 补 F-18 两级产物显式化；**F-S8-4** RESEARCH §13.4.2 `retry_count` 来源改 collector 自计数（F-20 同步）。三处一致（两级产物 / retry_count / out_dir）复核通过；64 项计数与零预填状态不变。零代码变更。
- **Step 9 TDD 实现与门禁（2026-11-24）**：按 S5-1→S5-5 落码，**37 例全绿**。新增 `core/trace.py`（采集器 + 两闭集 + alignment）、`scripts/trace_report.py`（CLI 0/1 + 两级产物 + 单文件 HTML）、4 个测试文件；生产 seam 仅 `core/config.py`（+2 字段）/ `core/engine_v2.py`（S1-S8 + run 末终扫 + `try/except OSError`）/ `cli.py`（+2 参数）+ `web/streamlit_app/pages/01..05` 各 +1 行 demo 标注。**读数**：collect **1594**（1593 passed + 1 skipped）/ `-k p061` **37** / golden **22** / p059 **63** / mypy **162·0** / black **336** / 四包 **89.82 / 87.95 / 74.54 / 93.54%** / `core/trace.py` **94.53%** / 不变式 11 / 契约 6 / 场景 18 条 7 层 / lint-imports 3 kept / `uv lock --check` exit 0 / T-B01 三 CSV sha256 一致 / T-D01 residual 0。**Step 9 观察 2×P3**：F-S9-P061-1 T-B03 函数名含 `p059` 使 G3 变 64 → 改名后复跑 63；F-S9-P061-2 T-D04 长进程漂移致「中位数」假超限（finalize 实测 5-15ms）→ 口径改 `engine.run()` + 3 轮取最小值。CHECKLIST 实测列已回填 **61 ✅ + 3 `[待 Step 10]`**（§11）。**本批未 commit**（F1 待用户授权）。零新增依赖 / 未改 `pending.py` / 未重录 golden。
- **Step 10 验收与异构复审 PASS-WITH-COMMENTS（2026-11-24，GLM-5.3-Flash ≠ 批次作者，[REVIEW_p061_step9](REVIEW_p061_step9.md)）**：门禁**独立复跑**全部吻合（p061+golden 59 / p059 63 / 不变式+契约 17 / mypy 162·0 / black 336 / lint-imports 3 kept / uv exit 0 / 场景 18·7）；DoD §15 六条全 ✅；实现 vs 冻结规格逐点核验（S1-S8 位置 / §7.1 列序闭集 / §8 四方向 signed 公式 / F-18 两级产物 / F-20 collector 自计数 / DD3-DD5 注入与指纹）全部成立。**1×P3 当轮闭合**：F-S10-P061-1 T-B14 注释声称 run 末终扫但实际走日末差分、终扫 PENDING→dropped 无直接断言 → T-A04 追加终扫断言（不增例数）+ T-B14 docstring 修正，复跑 37 绿 / black 336。**F 组 3 项保持 `[待 Step 10]`**：F1 待用户明确授权 commit（6 新增 + 8 修改，B1/B2/B3 独立 commit）；F2 待用户指示 push；F3 随关闭 commit 回填。**本批未 commit**。
- **F1/F3 关闭（2026-11-24，用户授权「三批 + docs 关闭」）**：按依赖序三批独立 commit `7bf6b38`（B2 采集器 + engine S1-S8 seam）/ `64552d6`（B1 报告脚本）/ `cc36422`（B3 视图 + e2e），每批前 black + 子集验证（25 / 8 / 4 passed）；docs 关闭 commit 完成 F3——CHECKLIST **64/64 ✅**（F2 push 分支待指示）+ CHANGELOG [Unreleased] P-061 条目 + 四份文档状态头。
- **F2 关闭（2026-11-24，用户指示 push）**：push `4367775..05f627b`；CI run **45412361688** 四 job 全绿（arch-check 51s / test 3.11 4m7s / lock-check 8s / test 3.12 5m7s）；run id 已回填 CHECKLIST F2 + 状态头 + CHANGELOG。**P-061 批次关闭**。

---

### 3.113 P-061 关闭后台账清理 + U-P060-10 修复（T3 文档 + P3 缺陷，2026-11-25）

- **触发**：用户 2026-11-25「结合待办事项 分析下一步任务」→ 四组候选（P-060b/c 测试收尾 / U-P061-7 stops 接入 / P-056·057 F8 / 台账清理）→ 用户裁决「**先做台账清理**」。
- **Step 1 机械取证**：§1.4 未完成事项表 **158 行**（pending 45 / done 90 / 其余为历史注记行）；逐项核对 P-060 与 P-061 全链路在表内的落位。
- **缺口 1（P2，同型第 8 次）**：**P-060a/b/c、P-061 及双方遗留项全部未在 §1.4 建行**——仅散落于 §3.111/§3.112 正文与各自 CHECKLIST §7，后续待办分析会漏跟踪（沿 P-030 / P-032 / P-034 / P-035 同一教训）。**处置**：补建 **11 行**：
  - `P-060a`（done，62/62 ✅ / 54 例 / collect 1557 / `4bb9eaa` + `fdd3adf` / CI 45325309685）
  - `P-060b`（pending，services/live 38 例，DESIGN §5 已冻结）/ `P-060c`（pending，12 例 + 覆盖率脚本 + 分类清单 + 分支覆盖首采；**标注「P-061 已改变覆盖率分母，重采须基于当前 HEAD」**）
  - `G-P060-13`（pending，factor 76.7%，关闭路径 2 例待裁决）/ `U-P060-7`（pending，CI 覆盖率 artifact）
  - `P-061`（done，64/64 ✅ / 37 例 / collect 1594 / `7bf6b38`+`64552d6`+`cc36422`+`05f627b`+`03222e3` / CI 45412361688）
  - `U-P061-6`（pending，CI trace 自检）/ **`U-P061-7`（pending，P2）** / `U-P061-10`（已裁决不引入）/ `G-09`（pending，Streamlit demo）
- **缺口 2（P2，状态失真）**：**U-P031-1** 题干写「实现完整做空需改 `core/tracker.py` / `core/execution.py`」，但 **P-050 已改毕**（期货保证金 / 逐日结算 / 强平 / 换月 + 股票负持仓研究模式 + `BUY_TO_COVER` 双路径）→ 原 `pending` 会让后续把已完成项当未开工。**处置**：改 **partial** 并列出真实剩余——① **借券**成本模型未做；② `agents/multi_strategy_engine.py` 中性腿仍显式禁用（L118-122 warning / L313-315 `_record_failure("neutral_short_leg_skipped")` / 结果标 `neutral_short_leg=unsupported`），触发条件不变。
- **P3 缺陷修复（U-P060-10，已由 P-060a Step 6 登记、本次确证并修复）**：`execution_price_type` 传入非枚举（如 `"unknown"`）时，`_get_execution_price` L236-278 分支正确走 `else` 回退开盘价，但**日志读 `.value` 抛 `AttributeError`** → `execute_order` 被 except 捕获 → **订单失败**（本应正常成交）。两处硬读均修：构造日志（L201-205）+ 成功日志（L368-373）改 `getattr(..., "value", ...)`；`tests/test_p060a_execution_cost.py` T-A03b 由「仅解析层断言」扩展为**实走 `execute_order` 成功路径**（原注释「已登记 P3 候选」同步删除）。
- **门禁**：`-k p060a` **54 passed** / 全量 **1593 passed + 1 skipped**（collect 1594，零新增例）/ mypy CI 同款十四目录 **162 files 0 error** / black **336 unchanged** / golden **22 零重录**；零新增依赖，正常路径零行为变更（仅非法配置分支消除崩溃）。
- **提交与 CI**：`bd041c1`（fix U-P060-10，2 文件 +12/−4）+ `82db741`（docs 台账收口，2 文件 +31/−1）已推送（`03222e3..82db741`）；CI run **45579001763** 四 job 全绿（arch-check 53s / test 3.11 5m2s / test 3.12 5m18s / lock-check 14s）。
- **状态**：**批次关闭（2026-11-25）**；本批作为 P-061 关闭后的台账维护批，不新增批次号。

---

### 3.114 TSP 调研立项 + 开源 Vibe Research 调研（2026-11-27）

- **触发**：用户「调研一下 GitHub TSP A股智能量化工作台项目 详细分析可吸收复用的部分」→ 交付 [APPENDIX_tsp_reuse_analysis](APPENDIX_tsp_reuse_analysis.md)（18 项能力矩阵 + 可吸收清单 + 不吸收清单）→ 用户「先立项登记，然后再调研一下开源 vibe research 项目」。
- **TSP 画像**：[shy3130/tick-stock-panel](https://github.com/shy3130/tick-stock-panel) —— 自托管 A 股量化工作台，约 4.5-5.1k stars，FastAPI + Polars 1.44 + DuckDB + Parquet / React 18 + Lightweight Charts；自研 **Tivelo Data**（数据校验/版本发布/快照）+ **Tivelo Backtest**（撮合记账）；**主体 MIT，但 Tivelo 自有实现为 PolyForm Noncommercial 1.0.0（商用需授权）→ 设计思想可学，代码不可复制**。
- **TSP 立项登记（3 行 + 2 处并注）**：
  - **U-TSP-1（P1）**：未来数据检查器（截点删除 + 数值扰动重算比对；六态结论；`rtol=1e-6, atol=1e-7`）。**我方唯一实质缺口**——`core/validation.py` 仅声明式能力常量，P-051b I12 仅单场景实证，无通用机械化检测器。建议独立 T1 批次（`core/lookahead.py` + `trace_report.py` 第五段 + P-059 场景 oracle）。
  - **U-TSP-2（P2）**：便携快照 / `available_at` 修订选择。我方 `input_fingerprint` 明确「不可恢复旧数据」；数据平台级改造，条件触发，暂不做。
  - **U-TSP-3（P3）**：信号-成交时序断言 + 运行期数据变化检查（P-061 加固小批）。
  - 并注：嵌套 walk-forward（inner/outer + purge/embargo + `selected`/`cross`/`benchmark` 三类证据行 + 稳健分）→ **U-P051b-11 升 P2**；trial 登记范式（算法版本进指纹 + 周度 claim 幂等）→ **U-P051b-8** 补注。
- **Vibe Research 调研**：交付 [APPENDIX_vibe_research_analysis](APPENDIX_vibe_research_analysis.md)。须区分三类同名项目：
  - **A（最相关）** `simonlin1212/Vibe-Research` —— A/港/美股投研工作台，TypeScript + Python，**MIT**，约 3.9k stars；**研究运行产物六件套**（`report.md` / `evidence.json` / **`calculations.json`（计算 DAG）** / **`conflicts.json`（跨来源冲突不静默取舍）** / `manifest.json` / `viewer.html`）+ **三态退出码**（0 complete / 2 incomplete-stale / 3 failed）+ 三级约束（研究宪法 / 受控工具白名单 + 收工检查 / orchestrator+validator+calc+gate）。
  - **B** `vibe-research`（PyPI 终端多智能体 crew）—— Planner → 并行 Researchers → 对抗式 Verifiers 投票 → Editor 覆盖度判定 → gap re-plan 循环 → Synthesizer；与我方 **RULE-5 异构复审**同源，价值以方法论印证为主。
  - **C** 学术侧「vibe researching」—— `scholar-skill`（26 skills / 18 phases / **53 quality gates**）与我方十步 + 各批 CHECKLIST 规模相当。
- **Vibe Research 立项登记（4 行 + 2 处并入）**：
  - **U-VR-1（P2）**：计算 DAG 登记（`calculations.json` 式）——我方 `alignment.json` 是**事后三源对账**，缺「事前登记计算链」，两者互补；建议并入 U-TSP-1 载体。
  - **U-VR-2（P2）**：跨来源冲突登记 —— 我方 P-039 adj 缺日 ffill、U-P038-1 辅助文件名回退均为**静默降级**，无结构化冲突产物。
  - **U-VR-3（P3）**：A 股事件回看口径模板（七类事件 × 四档窗口 × 分组 × 样本 <8 不给平均）→ 作 **U-P051b-13** 立项时的 DESIGN 输入。
  - **U-VR-4（P3）**：`docs/GATES.md` 常设门禁注册表（G1-G14 统一编号 + 命令），解决门禁散落各批 CHECKLIST 的问题。
  - 并入：证据编号 + 可信度四档（已披露证实 / 有依据推断 / 未核实线索 / 被反证）→ **U-TSP-1**；三态退出码 + 展示层「缺口不当 0」→ **U-TSP-3**（避免双跟踪源）。
- **核心判断**：TSP 补「**回测可复核性**」（前视检测 / 快照 / 嵌套 walk-forward）；Vibe-Research 补「**研究产物可审计性**」（计算 DAG / 冲突登记 / 证据-可信度标注）。二者共同指向「让 AI 参与的产出可被机械核验」——正是我方 Spec Workflow 已在**内部文档**层做的事，缺的是延伸到**运行产物**层。
- **不吸收**：Tivelo 代码（许可）、168 数据端点、React 前端、AI 研究助手、自动 re-plan 循环（会绕过用户裁决）。
- **状态**：**台账登记完成，未开工**；两份 APPENDIX 已落盘并入库（本批 docs commit）。

---

### 3.115 UI 与功能升级对标调研（FinceptTerminal / OpenBB / FINOS）（2026-11-27）

- **触发**：用户「针对本框架 UI 以及其他功能 有什么可以借鉴升级的 结合当前框架实际 搜索一下社区优秀的开源项目 例如 FinceptTerminal Gloomberb（= Bloomberg）」。
- **库内取证（UI 现状）**：`web/index.html` **203 KB** 单文件 Quant Dashboard（暖色暗色主题 `#0f0f0e` + `#6ab0a3`/`#d97757`）**数据全为 demo**；`web/cli.html` 80 KB；`web/streamlit_app/` **5 页**（Bloomberg 风格 `#0a0e1a` + `#00d4ff`）**数据全为 demo**（G-09）；`web/server.py` 仅 9000 端口静态托管；`services/` 13 模块（FastAPI + WS + auth + bus + metrics + outbox + 2 worker）**后端就绪但无前端消费**；`scripts/trace_report.py` 是**唯一接真数据的视图**。
- **核心判断**：**第一性问题是「接通真数据」而非「换框架」**——数据是假的，换框架只会把假数据做得更漂亮。
- **社区画像（文档级）**：
  - **FinceptTerminal**：**AGPL-3.0（强 copyleft，只可学设计不可复制代码）**；C++20 + Qt6 + 嵌入 Python 3.11 单二进制、无 Node/浏览器；20+ 模块（Dashboard / Markets / Equity Research / Portfolio / News / Economics / Backtesting / Algo / **Node Editor** / Code Editor / **AI Quant Lab** / QuantLib 18 模块 / Screener / **Relationship Map** / Derivatives / **Surface Analytics** / Geopolitics / M&A）；**37 个 AI agent**；**100+ 数据连接器**；16 券商 + paper trading；可视化 node editor + **MCP**；每月一版（主力在企业版）。
  - **OpenBB**：**Apache-2.0（ODP 开源）/ Workspace 闭源商业**；定位 **「connect once, consume everywhere」**——一个数据层 → Python SDK / Workspace UI / **Excel** / **MCP servers** / REST 五消费面；100+ providers 归一化；约 65k-75k stars。
  - **FINOS Perspective**（Apache-2.0）：WASM 列式可视化引擎，虚拟滚动 datagrid + pivot + charts，支持流式/订单簿；**FINOS Vuu**：资本市场实时数据 UI 平台（服务端数据引擎 + 客户端高性能 grid）。
- **立项登记（3 行）**：
  - **U-UI-1（P1）**：Streamlit 5 页接真数据 + `index.html` 定位收敛 —— 复用 P-061 `analyze()` + run 选择器，**不引入新依赖/不换框架**，可关闭 **G-09**。
  - **U-UI-2（P2）**：`Ctrl+K` 命令面板（学 Bloomberg 命令式导航 / Vibe-Research `⌘K`）+ 表格原生排序筛选 —— **纯原生 JS 约 100 行，无依赖**，**不引入 Perspective/AG Grid**。
  - **U-UI-3（P2）**：单一数据契约（`docs/REPORT_CONTRACT.md`）+ `services/mcp_server.py` 四只读工具 —— 学 OpenBB 多消费面，解决「四条路径各读各的」。
- **明确不做**：Fincept 的 C++/Qt 桌面与 AGPL 代码、37 个 AI agent / 地缘 / 航运、Node Editor（与「配置即代码」及 `code_hash` 可追溯性冲突）、React/Node 构建链（与单文件离线约束冲突）、Lightweight Charts（U-P061-10 已裁决）、OpenBB Workspace（闭源）。
- **交付**：[APPENDIX_ui_upgrade_analysis](APPENDIX_ui_upgrade_analysis.md)（我方实证 + 社区画像 + 可借鉴/不借鉴清单 + 三步路线）。
- **状态**：**台账登记完成**；U-UI-1 已实施（commit `550b2ba`，G-09 关闭）；APPENDIX 随本批 docs commit 入库。

### 3.116 U-UI-1 Streamlit 接真数据（G-09 关闭，2026-12-02）

- **触发**：用户「先执行 P1 步骤：Streamlit 接入真实数据」。
- **约束**：接线不换框架 / 零新增依赖（`streamlit` 属 pyproject 已声明 `[web]` extra，仅用 `uv pip install` 装入本地 venv 做运行时验证，`pyproject.toml` 零改动）/ 缺口不当 0 / 不重录 golden。
- **交付（9 个代码文件 + 1 个配置文件）**：
  - `web/__init__.py`：使 `web.streamlit_app` 成为 mypy 合法包路径。
  - `web/streamlit_app/data.py`（新增，纯 pandas 只读层，不 import streamlit）：`find_runs`（默认扫描 `outputs`/`output`/`demo_output`，深度 3，嵌套去重，mtime 倒序）/ `_locate`（根 + `out`/`audit`/`output`/`outputs`——引擎产物与 trace 产物子目录不同）/ `load_run`（manifest + 快照 + 成交 + `scripts/trace_report.analyze()` 按文件路径加载以规避第三方 `scripts` 包遮蔽；只并入 trace **核心四文件**缺失，避免 aux 误报）/ `RunData`（name / has_data / residual / alignment_ok / date_range / git_commit / fingerprint）/ `metrics_of`（复用 `core.metrics.compute_metrics`）/ `drawdown_series` / `monthly_returns` / `top_drawdowns` / `rolling_sharpe` / `trade_stats` / `concentration` / `exposure_by_stock` / `signal_summary` / `mask_stats` / `order_summary` / `list_missing`。
  - `web/streamlit_app/run_context.py`（新增）：`current_run` / `require_run` / `show_gaps` + `fmt_pct|fmt_num|fmt_money|fmt_exp`（None → `—`）+ `metric_card`。
  - `web/streamlit_app/main.py`（重写）：侧边栏「Run 目录」（自动发现 + 手动路径优先 + 快照/成交/区间/残差/commit 摘要），保留暗色 CSS 与 radio 路由。
  - 5 页重写：Overview（8 指标卡 + Run 身份表 + 订单/拒单分布）/ Runner（CLI 命令生成 + 已发现 run 表，不做长任务）/ Factor（信号分布 + 目标权重/持仓数时序 + 最新暴露 Top15 + 掩码表；因子 IC/相关/衰减显式未采集）/ Risk（回撤曲线 + 资金部署 + 换手近似 + 成本 + 快照明细；实盘 Guard 显式未采集）/ Performance（Sharpe/Sortino/Calmar/年化/波动/回撤 + 净值 + 月度热力 + 回撤区间 Top3 + 滚动 Sharpe + 交易统计；Brinson 显式未采集）。
  - `web/index.html`：顶部加「静态视觉样例」横幅，声明数据为硬编码演示值并给出 Streamlit 真实入口。
  - `.streamlit/config.toml`（新增）：`[client] showSidebarNavigation = false`——`pages/` 5 文件由 main.py 手动路由，否则侧边栏双入口，且直点自动页会以脚本方式执行页面文件（`render()` 不执行、缺仓库根 `sys.path`）。
- **口径决策（缺口不当 0）**：
  - Sortino 无下行样本 / Calmar 无回撤 → `None`（显示 `—`），不写 0。
  - 末日强平追加同日第二快照 → `concentration` 按 `date` 去重 `keep="last"`。
  - 强平后末日 `position_qty=0` → `exposure_by_stock` 从最新日期向前找第一个非零持仓日。
  - `target_weight` 跨票求和无意义 → 改 `target_weight_mean_per_day`。
  - `mask_stats` 拆分 `true/false/recorded/blank`，空值（非目标行）不冒充「已记录」。
  - trace 缺失只报核心四文件；`analyze()` 在 `audit/` 视角对 `trades.csv` 的缺失不并入 `RunData.missing`。
- **验证**：
  - mypy `web`（CI 同一命令）：**Success: no issues found in 12 source files**。
  - black `web`：**12 files unchanged**（首轮 6 reformatted）。
  - AppTest 冒烟（临时脚本 `%TEMP%\p_ui1_apptest.py`，不入库；streamlit **1.67.0** 由 `uv pip install --python .venv\Scripts\python.exe "streamlit>=1.28.0"` 装入，来源 = 已声明的 `[web]` extra）：
    - 场景 1 未选择 run：`exception=[]`（自动发现 `demo_output/p061_trace_demo` 已生效）。
    - 场景 2 demo run 5 页：全部 `exception=[]`（Overview markdown 17 / dataframe 2；Runner 11/1 + info 1；Factor 16/2 + info 1；Risk 20/1 + info 1；Performance 23 + slider + warning 1 = 样本 10 日 < 20 的放大警告）。
    - 场景 3 无效路径：`exception=[]`，缺失产物折叠面板 2 处。
  - 数据层探针（前序）：11 快照 / 8 成交 / `residual 0.0` / `alignment_ok True` / 订单 `filled 6, expired 1, dropped 1` / 拒单 `suspended 2` / 信号 3 票 × 10 日。
- **已知边界**：
  - demo run 仅 10 个交易日 → 年化 923% / Sharpe 112.96 属数学事实，页面以 `n_periods < 20` 显式警告，不作策略结论。
  - demo 单月 → `monthly_returns` 空；无回撤 → `top_drawdowns` 空；页面显示「未采集/不足」。
  - Streamlit 1.67 对 9 处 `use_container_width` 报弃用预告 → 登记 **U-UI-4（P3）**，与版本下限提升合并决策。
  - 「因子 IC / 相关矩阵 / 衰减」「Brinson 归因」「实盘 Guard」三类数据不在 run 产物中，页面显式「未采集」，不以随机数或 0 代替。
- **状态**：**G-09 关闭**；mypy / black / AppTest 三口径通过；代码与台账 commit `550b2ba`。

### 3.117 U-P061-7 止损接入回测主链（2026-12-02）

- **触发**：用户「分析下一步任务」→ 候选对比后裁决「U-P061-7 止损接入主链（推荐）」。
- **问题**：`core/stops.py`（P-045）在 `engine_v2` 零引用——用户配置的止损/止盈/移动止损/时间止损全部不生效；`CLOSE_REASONS` 仅 4 值，四类 stop 原因永不出现。
- **交付（6 个 core 文件 + cli + 1 新测试）**：
  - `core/config.py`：`BacktestConfig.stops: StopConfig | None = None`（默认 None 零行为）；`create_from_dict` 前置 `pop("stops")` → dict 构造 `StopConfig`（frozen dataclass 不能被通用递归 setattr），非法阈值沿 `__post_init__` 抛 `ValueError`。
  - `cli.py`：5 个 flags `--stop-loss/--trailing-stop/--take-profit/--time-stop-days/--trailing-activate`；`_build_stops` 全空 → None。
  - `core/engine_v2.py`：`setup()` 三段 fail-fast（`allow_negative_stock_positions` / `futures_symbols` / dict 归一化）+ `StopEngine` 构建；日循环 `_evaluate_stops`（收盘 bar，SL→trailing→TP→time；建仓日只建状态；非再平衡日 `sellable=False` → 保留状态次日重试；再平衡日闩锁优先）→ `_execute_rebalance(stop_reasons)` 在行业上限之后把闩锁标的权重置 0 → `_submit_stop_exits`（非再平衡日/提前返回兜底，双订单簿 `_has_inflight_sell` 去重）→ MTM 后 `_sync_stop_states`（持仓清零才删除状态）；`_tag_exit_order` 仅给 SELL/BUY_TO_COVER 打 `reason`；`_record_close_reason` 在成交回调后持仓清零写 trace。
  - `core/pending.py`：`PendingOrder.reason`（默认 `""`，未启用零变化）。
  - `core/trace.py`：`CLOSE_REASONS` 4 → 8（+stop_loss/trailing_stop/take_profit/time_stop）。
  - `core/engine_v3_vector.py`：`stops` 非空 → `ValueError`（V3 不支持）。
  - `core/interfaces.py`：`get_pending_orders(stock, side)` 协议扩参（去重查询用）。
- **行为语义**：触发 ≠ 成交——触发日收盘闩锁并把当日目标权重归 0（再平衡日）或生成全量清仓单（非再平衡日），T+1 开盘成交，无前视；同 bar 优先级 SL → trailing → TP → time；exit 日禁止同日重建；再平衡日开始撤单范围扩为「信号域 ∪ 持仓域」（避免域外止损单重复）。
- **测试**：`tests/test_p061_7_stops_wiring.py` **31 例**（A 配置 6 / B 状态机 8 / C 订单 8 / D trace 4 / E 零行为 3 / F 范围 2），闭式价格夹具零录制；既有 `tests/test_p061_trace_collector.py` 闭集断言同步 8 值。
- **门禁（2026-12-02）**：collect **1594 → 1625** / 全量 **1624 passed + 1 skipped**（`MPLBACKEND=Agg`；本机 uv Python 缺 Tk，未设该变量时首个 import pyplot 的用例抛 `_tkinter.TclError`，与 P-004/P-011 历史口径一致）/ `-k golden` **22 零重录** / `-k p059` **63** / mypy 14 目录 **165 files 0** / black **340 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0（139 packages）；零新增依赖。
- **余留**：`risk_manager` 的 `StopLossConfig`（诊断型，负号阈值）保持只读诊断、不执行，与本批 `core/stops.py` 并存；`stops` 与 sizing/overlay 叠加顺序 = 行业上限之后、`build_target_positions` 之前（最终权重归 0）；逐 bar 止损评估为 O(持仓数)/日。
- **状态**：Step 1-10 全通过；CHECKLIST 31/31 ✅（[CHECKLIST_p061_7](CHECKLIST_p061_7_stops_wiring.md)）；代码与文档待提交。

### 3.118 U-TSP-1 未来数据检查器（look-ahead 检测，2026-12-02）

- **触发**：用户「继续 U-TSP-1 前视检查器 P1」。
- **问题**：`core/validation.py` 仅声明式能力常量；P-051b M7 / P-051c O11 仅单点实证；自定义策略/因子函数无通用机械化前视检测。
- **交付**：
  - `core/lookahead.py`（新增，纯函数）：`check_lookahead(data, signal_fn, cut_points, ...)`；`data` 必须含 `close`（DatetimeIndex 升序唯一、数值列）；每次调用传独立副本；两变体 **delete**（截断未来行）/ **perturb**（未来行有限非零 ×1.5）；索引并集 + NaN=NaN + `rtol=1e-6, atol=1e-7`；差异每（截点×变体）≤5；差异出现时同输入复算基线区分非确定性；六态（`no_difference`/`detected`/`insufficient_data`/`error`/`partial`/`cancelled`）；**只有 `no_difference` 通过**；报告含 `boundary`、`confidence` 四档（Vibe 并入：detected→confirmed / no_difference→inferred / 非确定性→refuted / 其余→unverified）、`calculations` C0-C4 DAG（U-VR-1 载体）。
  - `scripts/lookahead_check.py`（新增）：`--data-dir/--signal module:fn/--cut/--max-points/--out/--json`；退出码 0/1/2/130；只读内存副本，不写回数据。
  - `scripts/trace_report.py`：第五段「未来数据检查」只读 `lookahead.json`；缺失「未采集」/ 损坏 `invalid_json` + `degraded`；不进 `missing[]`、不改 `exit_code`；不渲染 `recomputed_at`；HTML 字节确定性保持。
- **测试**：`tests/test_u_tsp_1_lookahead.py` **27 例**（A 契约 6 / B 语义 8 / C 报告 4 / D CLI 4 / E 集成 3 / F oracle 2）；oracle 用 P-059 `S01`（安全→`no_difference`、泄漏→`detected`）。
- **门禁**：collect **1625 → 1652** / 全量 **1651 passed + 1 skipped**（`MPLBACKEND=Agg`）/ golden **22 零重录** / p059 **63**（测试名避开 `p059` 关键词）/ mypy **167 files 0** / black **343** / lint-imports **3 kept** / `uv lock --check` exit 0；零新增依赖，引擎零 diff。
- **余留/边界**：闭包/全局/磁盘绕过入参不在覆盖范围；argparse 阶段中断不产 cancelled 报告；U-VR-2 冲突登记仍留 U-VR 批。
- **状态**：Step 1-10 全通过；CHECKLIST 27/27 ✅（[CHECKLIST_u_tsp_1](CHECKLIST_u_tsp_1_lookahead.md)）；commit `cb8b1a5`；CI run **46719032545** 四 job 全绿，批次关闭。

### 3.119 P-060b services/live 集成层 38 例（2026-12-02）

- **触发**：用户「分析后续任务优先级」→ 选择 **P-060b**（DESIGN 已冻结、零设计成本，P-060c 硬前置）。
- **交付**：5 个测试文件 **38 例**——`test_p060b_market_gateway.py` 13（T-B01..B05）/ `test_p060b_bus_protocol.py` 7（T-B06..B09）/ `test_p060b_trading_worker.py` 5（T-B10..B12）/ `test_p060b_ws_api.py` 6（T-B13..B16）/ `test_p060b_adapters_frames.py` 7（T-B17..B19）；全部测试侧替身（monkeypatch / fake Redis / fake bus / 注入 clock），零生产改动、零新依赖。
- **设计偏差（P3，已登记）**：**D-B1** `services/api.py` 无全局 exception handler / `event_log` 落账 → T-B16 只测默认 500，登记 **U-P060b-1**；**D-B2** `broker_api.py` 无帧解析 → T-B18a 用 `mock.FakeTransport`、T-B18b 验占位降级；**D-B3** `trading_worker.main` 无独立配置校验 → T-B11a argparse `SystemExit(2)` + T-B11b `sqlite3.OperationalError` 透传。
- **门禁**：collect **1652 → 1690** / 全量 **1689 passed + 1 skipped**（`MPLBACKEND=Agg`，182.06s）/ `-k p060` **92** / `-k p060b` **38**（复跑 3 次一致）/ golden **22 零重录** / p059 **63** / mypy **167 files 0** / black **343 → 348** / lint-imports **3 kept** / `uv lock --check` exit 0 / 场景 **18 条 7 层**；covA 四包 **11633/12931 = 89.96%**（core 89.95 / live **91.91** / services **86.17** / strategies 93.54；`market_gateway` **100%**）。
- **复审**：Step 6 IMPL **PASS-WITH-COMMENTS**（0 P1/P2 / 3 P3 已回写）；Step 8 一致性 **PASS-WITH-COMMENTS**（0 P1/P2 / 3 P3 已回写）。
- **状态**：Step 1-10 验收 PASS；CHECKLIST **50/50 ✅**（[CHECKLIST_p060b](CHECKLIST_p060b_module_verification.md)）；commit `7aae4d2`；CI run **46814693177** 四 job 全绿（lock-check / test 3.11 / test 3.12 / arch-check），批次关闭。

### 3.120 框架级架构与正确性审计（2026-12-04）

- **触发**：用户「对当前框架进行专业的 review，指出问题、依据并给出改进意见」→ 要求完整落档立项（含 subagent 取证过程）。
- **方法**：三维并行只读取证——① 回测内核（engine_v2 / engine_v3_vector / execution / tracker / futures_accounting / data / filter）；② 架构工程（pyproject / services / live / config / interfaces / cli）；③ 数据与复现（manifest / validation / data_provider / universe_data / factor_library / batch_backtest / scripts / tests / CI）。三个 Explore agent 均**只返回证据索引、未返回结论**；主审对每一条重新读码/检索复核（见 [REVIEW §5](REVIEW_framework_audit_2026-12-04.md)）。
- **结论（初版）**：**4 P1 / 9 P2 / 6 P3**（共 19 项）。P1 为：① V3 向量引擎成交语义高估收益且与能力声明矛盾；② 服务层 relay/consumer/market 守护线程遇瞬时故障静默死亡、readiness 仍可能报健康；③ 打包声明只含根包与 core，安装后 live/services/strategies/filter/agents 不可导入（console script `cli:main` 同样不可用）；④ 依赖分层与 `services > live > strategies > core` 契约方向相反。
- **独立复核（同日）**：[REVIEW_framework_audit_recheck_2026-12-04](REVIEW_framework_audit_recheck_2026-12-04.md)——逐条重读源码，结论 **PASS-WITH-COMMENTS**：维持 13 / 降级 3（A-04→P2、A-06/A-13→P3）/ 修正 3（A-10 默认密钥实为 17 位公开常量；A-16 实为两套栈，V2 已走 `PklDataProvider`；A-17 golden/p059 已由全量 pytest 覆盖，真缺口是 black/覆盖率）/ 新增 2（**A-20** WS/API 快照持仓忽略 `corporate_action`，P2；**A-21** manifest 环境缺 `scipy/sklearn/cvxpy`，P3）。修订后 **3 P1 / 9 P2 / 9 P3（21 项）**。
- **强项**（同报告 §1）：偏差声明显式化（`validation.py` 三能力 false + 五 limitation）、`next_day_tradable_mode` 默认 `ignored` 且写 manifest、V2 两条买入路径共用 `estimate_buy_cash`、manifest 指纹不含时间戳/run_id、golden 22 + P-059 18 + lookahead + trace 四层证据、import-linter 三契约。
- **落档**：[REVIEW_framework_audit_2026-12-04](REVIEW_framework_audit_2026-12-04.md)——含 subagent A/B/C 原始 7/8/8 条证据（逐条标注「成立 / 不构成缺陷 / 事实索引」）、主审 17 组复核动作、P1/P2/P3 详表、A-01..A-19 初版清单与三阶段路线；[独立复核](REVIEW_framework_audit_recheck_2026-12-04.md) 含 21 项修订表与新增漏项。
- **立项**：§1.4 总条目 `A-2026-12-04` + §1.4.1 明细 **A-01..A-21**（3 P1 / 9 P2 / 9 P3）；A-01..A-03 为阻断项，A-04 与 A-03 可合批，A-05 依赖 A-02，A-16 依赖 A-04，A-17 依赖 A-03，A-20 依赖 A-07。
- **边界**：本审计为 E3 静态读码 + 既有 E1 门禁读数；未做 E2 运行时探针，未覆盖性能/优化器数值精度/`agents/`/Web UI/真实 Redis·CTP。A-01/A-02/A-08/A-11/A-20 修复前须补 E2 复现。
- **终审（同日）**：[REVIEW_framework_audit_final_2026-12-04](REVIEW_framework_audit_final_2026-12-04.md)——反证式二次取证（读码 + **E2 探针 1 条** + 独立 agent 证据索引交叉印证），结论 **PASS-WITH-COMMENTS**：确认复核 20 项、**修正 A-01「覆盖」措辞**（`abs` 分支被 `tests/test_engine_v3.py` / `tests/test_numba_jit_performance.py` 执行但无方向断言，golden 未覆盖 → 缺陷不被任何测试捕获、修复后无回归保护）、**0 项升级**、**新增 A-22**（指纹含绝对路径，P3，E2 已证）与 **A-23**（卖出无持仓校验：gateway 仅 BUY reserve、11 个 Guard 均不读 `GuardContext.current_positions`、`ledger._apply_lot` 允许负持仓，P2）。终审后 **3 P1 / 10 P2 / 10 P3（23 项）**。
- **状态**：报告、独立复核、终审与立项已落档；代码整改未开工（23 项均 `pending`）。

### 3.121 A-01a V3 筛选语义 Step 1 调研（2026-12-04）

- **触发**：用户「启动 A-01a 遵守 spec workflow 规范 先执行 step1 调研」。
- **范围**：A-01 的第一个子项（A-01a）——V3 `abs` 选股方向修正 + 结果限制标记；同日 lag、掩码缺失拒绝、现金守卫、整手/成本模型拆 A-01b。
- **交付**：[RESEARCH_a_01a_v3_screening_semantics](RESEARCH_a_01a_v3_screening_semantics.md)——C1-C20 代码事实（@`916825a`）、S1-S5 外部来源（T1，DOI/arXiv 已解析；S1 为预印本、S2 仅 SSRN 版）、G-A01a-1..9、M-A..M-D、U-A01a-1..8、O-A01a-1..4。
- **关键结论**：① `_rebalance_kernel` 的 `abs_signal >= threshold` 会把负信号等权买入（手工最小反例 `signal=[2,-3,1,0.5], top_n=2`）；② `signal[i]` 与 `close[i]` 同索引日成交，默认动量信号又由 `close[i]` 计算，属 decision-time 不一致（arXiv:2605.23959v1 的 `EXEC_CLOSE`）；③ `_generate_results` 不包含 `purpose`/`unsupported_features`/任何限制标记；④ `abs` 分支被单测执行但无方向断言，golden G4/G5 只覆盖 `signal > 0` 分支；⑤ 并列 `>=` 可超选 `top_n`，现有随机测试无确定性用例。
- **证据边界**：E3 静态读码 + T1 文献；**E2 未执行**（本 session 工作区未受信任，禁止仓内脚本）；Step 9 必须补 F5 红→绿。最近门禁基线（P-060b，2026-12-02，非本 session 复跑）：collect 1690 / 1689 passed + 1 skipped / golden 22 / p059 63 / mypy 167 / black 348 / lint-imports 3 kept / uv lock exit 0。
- **Step 2 复审（同日，独立 agent）**：**PASS-WITH-COMMENTS**——**0 P1 / 1 P2 / 3 P3**。基线确认（`916825a`→`8868aa9` 仅 docs，核心零改动）；C1-C20 **20/20 确认**；§2.1 两例推演成立（负信号入选 / 并列超选）；S1/S3/S4/S5 复核通过，**S2 修正**（期刊版 DOI `10.3905/jfds.2019.1.064`，*JFDS* 1(1):64-74, 2019 经同通道检索可解析 → Step 1「标题检索返回空/期刊版未解析」读数不可复现，已回写来源表与降级链，维持只引 SSRN 版）；K1-K6 无 E3 误标；A-01a/A-01b 切分与上游一致；3 P3（S5 双通道补注已回写、推演前提登记、H-A01a-3 保留至 Step 3）。复审未执行仓内代码（E3 只读）。门禁五项全勾选（RESEARCH §10），无 FALSIFIED / CONFLICT。
- **状态**：**Step 1-2 完成**（Step 3 见 §3.122）；未写代码、未提交。

### 3.122 A-01a V3 筛选语义 Step 3 DESIGN（2026-12-04）

- **触发**：用户「继续执行 Step 3 DESIGN」。
- **交付**：[DESIGN_a_01a_v3_screening_semantics](DESIGN_a_01a_v3_screening_semantics.md)——D1-D9 决策、M1-M11 拒绝方案、I1-I12 不变式、T-A01a-01..09 测试映射、ADR-0010 三问、U-A01a-9..12 未决项。
- **核心裁决**：① V3 `n_stocks > top_n` 改为 **long-only `signal>0` top_n**；正信号不足时全选正信号，超过时按 signal 降序取恰好 top_n；② 并列按**股票索引升序**确定性截断（修 `>=` 超选）；③ `buyable` 仍**先选后过滤、不补位**；④ `top_n<=0` → 不产生新目标（维持持仓/现金）；⑤ 结果新增 `limitations`（11 键：`schema_version/purpose/unsupported_features/selection_rule/tie_break/execution_timing/signal_timing/cost_model/lot_rounding/cash_guard/masks_applied`）；⑥ `masks_applied` 用 `{"buyable":bool,"sellable":bool}` dict；⑦ **两处镜像**同步：`tests/_reference_impl.py::ref_rebalance_kernel` 与 `scripts/external_benchmark/_spec.py::select_top`，并加 parity 测试；⑧ 历史文档只加 superseded 注记。
- **兼容性**：golden G4/G5 零重录；cross-engine 5 例不变；P-015 B1-B5 因子全正互异、输出不变；`metrics_method` 键集不变；新增键 additive。行为变更 = `n_stocks > top_n` 且存在负信号（或并列）的 V3 选股；另有 `top_n<=0` 边界从“旧实现全选”改为“不产生新目标”。
- **测试计划**：新增 9 例（方向 / tie / 引擎 / limitations schema / masks_applied / 非 abs 守卫 / top_n<=0 / 镜像 parity+期望 mask / spec 语义）；红→绿顺序与两处红读数（新测试红 + 参考实现更新后的差分红）已写入 DESIGN §12.3；T-A01a-08 经 Step 4 P2-1 修正为附新语义期望 mask（步骤 1 即红）。
- **边界**：同日 lag/T+1、掩码缺失拒绝、现金守卫、整手/成本模型、sellable 语义、无效价格稀释、±inf 均不在本批；U-A01a-9..12 登记。
- **Step 4 复审（同日，独立 agent）**：**PASS-WITH-COMMENTS**——**0 P1 / 1 P2 / 2 P3**，可进 Step 5。D1-D9 / M1-M11 / I1-I12 / T-A01a 全部判定确认；**兼容性四链闭合**（golden `top_n=n_codes` / cross-engine 2 股 / P-015 B4 旧 `abs>=3`≡新 {3}+补{2} 输出不变 / reference-diff variant 0 含负 7 组 case 更新参考后必红）；复审补充算法正确性证明（`a < top_n ≤ a+c` 保证 tie 补齐恰好、`-inf` 哨兵不误入、argpartition 规避 kth=0 退化）；**全仓无既有测试依赖 `top_n=0` 全选旧行为**。回写：**P2-1** T-A01a-08 补新语义期望 mask（步骤 1 即红，原“纯 parity 步骤 1 绿”标注不成立）；P3-1 §2.1 两行引用补正；P3-2 T-A01a-05 红源标注（limitations KeyError，非行为转红）。SPEC_PROCESS Step 4 五门禁全勾选（DESIGN §20.5）。
- **状态**：**Step 1-4 完成**（可进 Step 5 IMPLEMENTATION）；未写代码、未提交。

### 3.123 A-01a V3 筛选语义 Step 5 IMPLEMENTATION（2026-12-04）

- **触发**：用户「继续执行 Step 5 IMPLEMENTATION」。
- **交付**：[IMPL_a_01a_v3_screening_semantics](IMPL_a_01a_v3_screening_semantics.md)——C1-C7 变更清单、S0-S6 实施顺序、接口签名/回退点、低效操作排除表（10 项）、D-IMPL-1..5 派生实施决策、门禁预期。
- **实施拆解**：C1 `core/engine_v3_vector.py`（8 常量 + kernel 选股块 + `limitations`）；C2 `tests/_reference_impl.py` 镜像；C3 `scripts/external_benchmark/_spec.py::select_top` 镜像；C4 `tests/test_reference_diff.py` +1 并列 case；C5 新增 `tests/test_a01a_v3_direction_semantics.py` 9 例；C6 口径表/3 份历史注记/CHANGELOG/PROGRESS；C7 不修改清单（V2/config/data_v3/factory/cli/live/services/filter/strategies/golden/cross-engine）。
- **关键实施决策**：D-IMPL-1 T08 单函数循环 7 组（不 parametrize，保持 `-k a01a`=9）；D-IMPL-2 内核用 `np.zeros`（float64/`np.bool_`）而非 `np.empty`（**Step 8 勘误**：本条原文写反为「用 bool 而非 np.bool_」，以 IMPL §12 现行为准——Step 6 P2-2 修正）；D-IMPL-3 内核用标量循环填 `work`（参考/规格侧用 `np.where`）；D-IMPL-4 `limitations` 只在结果层构造一次；D-IMPL-5 reference-diff 加并列 case 不改测试函数数。
- **红绿顺序**：S1 写 9 例（T01/02/03/04/05/07/08/09 红，T06 守卫绿）→ S2 参考镜像（`test_reference_diff` 红）→ S3 内核（T01/02/03/06/07/08 绿）→ S4 结果限制块（T04/05 绿）→ S5 规格镜像（T08/09 绿）→ S6 文档+门禁。
- **门禁预期（Step 9 实测）**：collect **1690→1699** / 全量 **1689→1698 passed + 1 skipped** / `-k a01a` **9** / golden **22 零重录** / p059 **63** / mypy **167·0** / black **348→349** / lint-imports **3 kept** / `uv lock --check` exit 0 / `verify_p015` 手动 exit 0。
- **Step 6 复审（同日，独立 agent）**：**PASS-WITH-COMMENTS**——**0 P1 / 2 P2 / 3 P3**，可进 Step 7。IMPL §14 八项全确认：依赖无新增（pyproject 逐项核对）、4 接口签名逐参一致、T08 七组期望 mask 桌面推演全对、门禁算术/`-k` 模块名匹配机制/mypy 面不含 tests/（workflows L46 逐字核对）均成立。回写：**P2-1** S3 行 T08 改「仍红」（parity 含 spec，S5 才转绿）；**P2-2** `dtype=bool` → `np.bool_`（撤回「JIT 内已有 bool 先例」失实引证，Step 9 首跑验证编译）；P3-1 `> 0` 恢复与现行 L113 逐字一致（D2 承诺）；P3-2 B2「32 组」裁决不强制加注（现网格 26 组系 P-011 后去重，A-01a 后 27 组）；P3-3 测试函数名带 ID 前缀登记。复审记录落档 [IMPL §16](IMPL_a_01a_v3_screening_semantics.md)。
- **状态**：**Step 1-6 完成**（可进 Step 7 CHECKLIST）；未写代码、未执行门禁、未提交。

### 3.124 A-01a V3 筛选语义 Step 7 CHECKLIST（2026-12-04）

- **触发**：用户「继续执行 Step 7 CHECKLIST」。
- **交付**：[CHECKLIST_a_01a_v3_screening_semantics](CHECKLIST_a_01a_v3_screening_semantics.md)——A-L 组 **88 项**，每项含 DoR / DoD / 证据出口 / 状态；不预填通过。
- **分组**：A 功能与语义 8 / B 接口 7 / C 不变式 12 / D 测试 9 / X 兼容性 8（**Step 8 勘误**：原写 E 兼容性，组名已由 E 改 X）/ F 结果 schema 6 / G 文档 6 / H 门禁 11 / I Step 8 一致性 7 / J 错误处理 6 / K 性能 3 / L Step 10 ADD 5。
- **关键判据**：方向负信号不买（T01/T03）；并列精确 top_n（T02/T08）；非 abs 分支逐字不变（T06/golden/cross）；`limitations` 11 键（T04）；`masks_applied` 三态（T04/T05）；`top_n<=0` 原样（T07）；镜像 parity（T08/T09）；reference-diff JIT + 无 JIT（X4/X5）；golden 22 零重录 / cross 5 / P-015 28+1 豁免（X1-X3）（**Step 8 勘误**：原括号为改名前旧组号 E4/E5、E1-E3）。
- **门禁预期**：collect **1699** / 全量 **1698 passed + 1 skipped** / `-k a01a` **9** / golden **22** / p059 **63** / mypy **167·0** / black **349** / lint **3 kept** / uv lock **0** / `verify_p015` **exit 0**。
- **Step 9 红→绿记录**：S0-S6 表已留“实测（Step 9 填）”，未执行任何命令；F5 红/绿两读数形态已定义。
- **Step 8/10 占位**：I 组一致性 7 项、L 组 ADD 5 项、§14.2 验收统计与 §14.3 取证矩阵均留待 Step 8/10 填写，禁止从 pytest 总数推算（RULE-2）。
- **状态**：Step 7 完成，待 Step 8 一致性；未写代码、未执行门禁、未提交。

### 3.125 A-01a V3 筛选语义 Step 8 一致性复审（2026-12-04）

- **触发**：用户「执行step8」。
- **方式**：主审自查声明（RULE-4）——两次独立 agent 调用（Explore）均仅返回片段索引、未产出 I1-I7 裁决报告（降级如实记录于 CHECKLIST §15）；主审按 I1-I7 逐项读码核对四文档 + PROGRESS。
- **结论**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 3 P3（全部回写）；I1-I7 全过，可进 Step 9。
- **回写**：[CHECKLIST_a_01a](CHECKLIST_a_01a_v3_screening_semantics.md) §9 I 组 7 项置 ✅、新增 §15 Step 8 复审记录（15.1 裁决表 / 15.2 P3 处置 / 15.3 交叉核对）、§14.3 残留 `E7`→`X7`、原 §15/16 顺延为 §16/17；RESEARCH U-A01a-3 加「以 DESIGN D5 为准」注记；RESEARCH/DESIGN/IMPL/CHECKLIST 四文档头部状态行更新。
- **勘误**（P3-2/P3-3）：§3.123 D-IMPL-2 行与 Step 6 P2-2 修正后 IMPL 相反、§3.124 分组/判据行残留改名前旧词表——已在原行内加勘误注（不重写历史结论）。
- **I7 派生需求映射**：D-IMPL-1→D8/H3、D-IMPL-2→A1/K1、D-IMPL-3→K2、D-IMPL-4→K3、D-IMPL-5→X4。
- **证据边界**：纯文档静态核对（E3/E4）；未执行任何命令；未写代码。
- **状态**：Step 8 完成；Step 9 TDD（需工作区可执行权限，S0-S6 红绿链）与 Step 10 验收待执行。

### 3.126 A-01a V3 筛选语义 Step 9 TDD（2026-12-04）

- **触发**：用户「好的，执行吧」。
- **代码变更**：C1 `core/engine_v3_vector.py`（kernel 选股块 long-only top_n + 索引升序 tie-break；8 常量；`limitations` 11 键；模块 docstring）；C2 `tests/_reference_impl.py::ref_rebalance_kernel`；C3 `scripts/external_benchmark/_spec.py::select_top`（+ mypy 类型标注）；C4 `tests/test_reference_diff.py` +1 确定性并列 case；C5 新增 `tests/test_a01a_v3_direction_semantics.py` 9 例；C6 口径表 + 3 份历史注记 + CHANGELOG + PROGRESS。
- **红→绿（S0-S6，E1）**：S0 基线 collect 1690 / golden 22 / p059 63 → S1 新测试 **8 failed / 1 passed**（T06 守卫绿；红源 = 负信号 50000 / 并列 25000 / 引擎列 500 / `KeyError: 'limitations'` / top_n=0 旧全选 12.5 / 期望 mask 不符），`test_reference_diff` 9 passed → S2 参考镜像后 **2 failed / 7 passed**（镜像漂移红）→ S3 内核后 **5 passed / 4 failed**（T04/05/08/09 红），reference-diff + numba 性能 16 passed（`np.bool_` JIT 编译通过）→ S4 limitations 后仅 T08/T09 红（16 passed 含 metrics）→ S5 规格后 **9 passed**、`verify_p015` **28 断言 + 1 豁免 exit 0** → S6 全绿。
- **门禁（E1）**：collect **1699** / 全量 **1698 passed + 1 skipped**（207.03s，`MPLBACKEND=Agg`）/ `-k a01a` **10**（9 新增 + 1 既有名称碰撞）/ golden **22 零重录** / `-k p059` **63** / mypy **167 files 0** / black **349 unchanged** / lint-imports **3 kept 0 broken** / `uv lock --check` exit 0（139 packages）/ `NUMBA_DISABLE_JIT=1` reference-diff **9 passed**。
- **偏差登记**：**D-S9-1** `-k a01a` 实测 10（既有 `test_p060a_a01a_commission_floor_applies` 名称含 a01a；不改既有测试）；**D-S9-2** `_spec.select_top` 首版 mypy `no-any-return` 1 条 → 加 `work: np.ndarray` + `threshold = float(...)` 后 167·0；**D-S9-3** Step 5/6 静态推演遗漏名称碰撞，归入 D-S9-1。
- **零变更面**：`tests/golden/`、`pyproject.toml`、V2/config/data_v3/factory/cli/live/services/filter/strategies 均零 diff（`git status` 核对）。
- **证据边界**：E1 = 本 session 实际执行命令（全量/定向/mypy/black/lint/uv/verify_p015）；工作区本轮已获用户授权执行仓内脚本。
- **状态**：Step 9 完成；Step 10 验收（CHECKLIST §14.2 统计 / §14.3 取证矩阵 / §14.4 Iron Law / §14.5 决定 / L 组 ADD）待执行；未提交。

### 3.127 A-01a V3 筛选语义 Step 10 验收（2026-12-04）

- **触发**：用户「好的，执行 Step 10 验收」。
- **方式**：主审自查（RULE-4 降级声明——独立 agent 前次两度未产出裁决报告）；88 项逐项核对，不从 pytest 总数推算（RULE-2）。
- **补充证据（E1/E3/E4）**：cross-engine 定向复跑 **5 passed**；`inspect.signature` 四接口同构（kernel/ref 9 参、`select_top`、`_generate_results`）；`_reference_impl.py` 无 core import（oracle 独立）；口径表 abs 提及仅存 A-01a 勘误性注记；内核无 `np.argsort`/`abs_signal`/超选残留。
- **逐项核对（CHECKLIST §14.2）**：A 8/8、B 7/7、C 12/12、D 9/9、**X 7/8（X8 CI 待办）**、F 6/6、G 6/6、H 11/11、I 7/7、J 6/6、K 3/3、L 5/5 → **总计 88 = 87 通过 + 0 失败 + 1 待办**；逐行 `总数=通过+失败+待办` 与列和均满足。
- **取证矩阵（§14.3）**：九行全部填毕（E1 命令读数 ×6 / E2 verify_p015 / E3 静态 / E4 grep）。
- **Iron Law（§14.4）**：四项全部勾选（断言非恒真 / 盲区已扫描 / 独有约束有测试 / 阻断修正有回归）。
- **L 组 ADD**：L1-L5 全过（Spec 质量门 / 完整性 / 忠实度 / 必要性 / 语义）。
- **验收决定（§14.5）**：**有条件通过**——唯一条件 = 提交推送后 CI 四 job 全绿（Python 3.11/3.12，X8 待办）；建议提交前独立 code review 补强。
- **台账收口**：§1.4.1 A-01 → **partial**（A-01a done、A-01b pending）；CHANGELOG Added 条目补门禁读数。
- **状态**：**A-01a 批次关闭**——commit `0e3ea6e` 已推送（master，2026-12-04）；CI run 47321054216 **四 job 全绿**（test 3.11 5m48s / test 3.12 6m11s / arch-check 50s / lock-check 9s），§14.5 唯一条件满足，X8 收口 → **88/88 验收通过**。

### 3.128 A-01b V3 执行语义 Step 1 调研（2026-12-04）

- **触发**：用户「执行 A-01b step1 调研」。
- **范围**：A-01a 明确切出的四项——① 决策滞后/信号与执行时点；② 掩码缺失拒绝运行；③ 现金守卫；④ 整手与成本模型。
- **交付**：[RESEARCH_a_01b_v3_execution_semantics](RESEARCH_a_01b_v3_execution_semantics.md)——代码事实 C-A01b-1..29（@`16e3d1a`）、外部来源 S1-S9（S1 arXiv:2605.23959v1；S3 SSE Trading Mechanism；S5 gov.cn 印花税；S7 新华社过户费；S4/S6 SAC；S8 vectorbt.pro；S9 SSE 2026 规则未逐页读取）、K1-K7、G-A01b-1..10、M-A..M-E、U-A01b-1..10、O-A01b-1..7。
- **推荐**：M-B + M-D（拆 A-01b1 时点+掩码、A-01b2 现金+整手+成本）；掩码默认 `reject`（带 `allow_missing_masks` 逃生口）；`signal_lag` 默认值、`cash_guard`/`round_lot`/`cost_model` 是否翻默认留 Step 3 裁决；`limitations` 升 schema `1.1`。
- **证据边界**：E3 静态读码 + T1/T2 文献与官方页面；**E2 未执行**（本 session 未跑 pytest/仓内脚本）；Step 9 必须补 F5 红→绿。门禁基线沿用 A-01a 关闭读数（collect 1699 / 1698+1 skipped / golden 22 / mypy 167·0 / black 349 / lint 3 kept / uv exit 0）。
- **状态**：**Step 1-2 完成**（Step 2 异构复审 PASS-WITH-COMMENTS——0 P1 / 2 P2 / 5 P3 已回写，见 [RESEARCH_a_01b §13](RESEARCH_a_01b_v3_execution_semantics.md)）；未写代码、未改 fixture、未提交。

### 3.129 A-01b1 V3 信号时点与掩码 DESIGN（2026-12-04）

- **触发**：用户「执行step3」。
- **范围裁决**：A-01b 拆 **A-01b1**（时点 + 掩码，本设计）与 **A-01b2**（现金守卫 + 整手 + 成本成分，后续子批）；理由见 DESIGN §2 D1/§7 M10。
- **交付**：[DESIGN_a_01b_v3_execution_semantics](DESIGN_a_01b_v3_execution_semantics.md)——D1-D12（`signal_lag=1` 默认、`mask_policy="reject"` 默认、schema 1.1、P-015 spec 1.1）、I1-I12、M1-M12、T-A01b-01..12、ADR-0010 三问、U-A01b-4..12。
- **预期门禁**：golden G4/G5 零重录；cross-engine 零变化；P-015 B4 翻转日后移一天（spec 1.1 同步，G1 parity 成立）；`test_a01a` T04/T05 升 1.1；20 处调用补全 True 掩码。
- **状态**：**Step 3-4 完成**（Step 4 独立复审 PASS-WITH-COMMENTS——0 P1 / 1 P2 / 4 P3 已回写，见 [DESIGN_a_01b §16](DESIGN_a_01b_v3_execution_semantics.md)，**可进 Step 5**）；未写代码、未改 fixture、未提交。

### 3.130 A-01b1 V3 信号时点与掩码 IMPL（2026-12-04）

- **触发**：用户「执行step5」。
- **交付**：[IMPL_a_01b_v3_execution_semantics](IMPL_a_01b_v3_execution_semantics.md)——C1-C8 变更清单、§5 每接口签名+回退点、§6 低效排除表、§11 S0-S6 先红后绿、D-IMPL-1..10、T-A01b-01..12 映射、§10.2 预期门禁（collect 1711 / 全量 1710+1 / `-k a01b` 12 / golden 22 零重录）。
- **范围**：C1 engine（`signal_lag=1` + `mask_policy="reject"` + schema 1.1）；C2 `_spec` 1.1；C3 `export_case` 掩码+lag；C4 12 例新测试；C5 A-01a 测试升 1.1；C6 20 处调用补 True 掩码；C7 文档；C8 不修改（kernel/ref/V2/config/data_v3/factory/cli/golden JSON/verify_p015）。
- **状态**：**Step 5-6 完成**（Step 6 独立复审 PASS-WITH-COMMENTS——1 P1 / 2 P2 / 4 P3 已回写，见 [IMPL_a_01b §16](IMPL_a_01b_v3_execution_semantics.md)，**可进 Step 7**）；未写代码、未改 fixture、未提交。

### 3.131 A-01b1 V3 信号时点与掩码 CHECKLIST（2026-12-04）

- **触发**：用户「执行step7」。
- **交付**：[CHECKLIST_a_01b_v3_execution_semantics](CHECKLIST_a_01b_v3_execution_semantics.md)——**100 项**（A8 / B7 / C12 / D12 / X10 / F7 / G6 / H12 / I7 / J10 / K4 / L5）；每项 DoR/DoD + 证据出口；Step 8/9/10 预留区（§13-§15）。
- **关键验收**：默认 `signal_lag=1` / `mask_policy="reject"`；schema 1.1 恰 12 键；T-A01b-01..12；golden 22 零重录；cross-engine 零变化；P-015 B4 翻转日 i=4；`test_a01a` T03/T04/T05 升 1.1；collect 1711 / 全量 1710+1（待实测）。
- **状态**：**Step 7-8 完成**（Step 8 一致性复审 PASS-WITH-COMMENTS——0 P1 / 0 P2 / 4 P3 已回写，见 [CHECKLIST_a_01b §15](CHECKLIST_a_01b_v3_execution_semantics.md)，**可进 Step 9**）；未写代码、未改 fixture、未提交。

### 3.132 A-01b1 V3 信号时点与掩码 Step 9 TDD（2026-12-04）

- **触发**：用户「执行step9」。
- **实现**：C1 `core/engine_v3_vector.py`——`signal_lag` 默认 1（`np.integer` 归一为 `int`，拒 bool/负数）、`mask_policy` 默认 `"reject"`、`_rebalance_vectorized` 改 `signal_idx=date_idx-lag`（`<0` 早退）与缺失掩码拒绝/逃生、`_generate_results` limitations 升 **1.1**（12 键，`signal_timing` 随 lag 派生）；C2 `scripts/external_benchmark/_spec.py`——`SPEC_VERSION="1.1"`、`CaseSpec.signal_lag=1`、`_simulate` 用 `factor[i-lag]`、`meta.json` 读写 `signal_lag`；C3 `export_case.py` 补 True 掩码 + 透传 `signal_lag`；C4 新增 `tests/test_a01b_v3_execution_semantics.py` 12 例；C5 `test_a01a` T03/T04/T05 升 1.1；C6 9 个文件 20 处调用点补 True 掩码（`_golden_cases` / `cross_engine` / `engine_v3` / `v3_engine_integration` / `metrics_single_source` / `p2_v3_alignment` / `numba_jit` / `benchmark.py`；`test_data_v3_compatibility` 纯 loader 零改动）；C7 文档同批回写。
- **先红后绿**：`git stash push -- core/engine_v3_vector.py` 取证 S1 **10 failed, 2 passed**（T05/T08 守卫例先行通过）→ 恢复后 **11 passed + T12 failed**（T12 暴露 `_simulate` 仍用 `factor[i]`）→ 修 `_spec` 后 **12 passed**。
- **门禁实测（E1）**：collect **1711** / 全量 **1710 passed + 1 skipped**（174.46s）/ `-k a01b` **13**（12 新例 + p060a 子串命中 1）/ `-k a01a` **11**（9 + p060a 1 + 新 T08 名称 1）/ golden **22 零重录** / `-k p059` **63** / mypy **167 files 0** / black **350 unchanged**（首检 4 个需格式化，格式化后复审）/ lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0 / `verify_p015` **28 断言 0 失败 + 1 豁免**（B1-B5 重录后读数与升级前一致）/ `NUMBA_DISABLE_JIT=1` reference-diff **30 passed**。
- **文档**：`CHANGELOG.md`（新增 Changed 段）、`docs/BACKTEST_CALIBER_MAPPING.md`（信号/成交时点、掩码、A-01b1 变更注、差异表）、`docs/APPENDIX_p015_external_calibration.md`（规格 1.1 重录注）、`docs/PROGRESS.md` 本节、`CHECKLIST_a_01b` §13/§13.1 红→绿与门禁实测、engine 类 Example。
- **状态**：**Step 9 完成**——**可进 Step 10 验收**；工作区含实现+测试+文档改动，未提交。

### 3.133 A-01b1 V3 信号时点与掩码 Step 10 验收（2026-12-04）

- **触发**：用户「执行step10」。
- **验收**：[CHECKLIST_a_01b §14](CHECKLIST_a_01b_v3_execution_semantics.md)——**有条件通过 98 / 0 / 2**（RULE-2 逐项核对，100 项全绑定取证矩阵）。
- **取证要点**：B1-B6 签名 `inspect.signature` 实测；C9 以 `git diff -U0` hunk 行号证明 `_rebalance_kernel`（新行 104-212）/`_metrics_kernel`（213-251）零 hunk；H12 C8 九路径 `git diff --stat` 空输出；X10 E2 实测旧 1.0 meta → `ValueError`、B1 meta 1.1 可载入；J2 E2 `np.int64` 接受 + `json.dumps` 成功；F6/J10 引擎 `:517-518` 空早退 `{}`；X8 全仓 grep 严格键集仅 a01a（已升 1.1）+ a01b；G6 活文档无「信号与执行同一 bar」残留。
- **条件项（2）**：X9 / L4 同源——代码面证据（`pyproject.toml` 零 diff）已闭环，仅剩**提交后 CI 四 job 全绿**待实测（与 A-01a X8 同构）。
- **提交与 CI（2026-12-05 回填）**：提交 `a798c71`（21 files, +2663/−41）推送 master；CI run **47377932247** 四 job 全绿——arch-check 52s / test(3.11) 5m51s / lock-check 8s / test(3.12) 6m41s。条件项闭环 → **通过 100/0/0，批次关闭**（CHECKLIST §14.2/§14.4/§14.5 已回填）。
- **状态**：**A-01b1 批次关闭**（十步全链完成，验收通过）。遗留：A-01b2（cash_guard / round_lot / cost_model 成分 + `limitations` 升 1.2）。

### 3.134 A-01b2 V3 账务与成本边界 Step 1-2 调研与复审（2026-12-05）

- **触发**：用户「开A-01b2 执行step1 调研」「执行step2」。
- **产出**：[RESEARCH_a_01b2](RESEARCH_a_01b2_v3_cash_lot_cost.md)（v1.1）——C-A01b2-1..34 代码事实、S3-S8 外部来源（2026-12-05 复核）、K1-K8、G-A01b2-1..9、M-A..M-F、U-A01b2-1..11、H-A01b2-1..5、O-A01b2-1..7；§13 Step 2 异构复审记录。
- **核心结论**：负现金无下限（10M×0.001 ≈ −10k；G5 同场景）；整手单独不能消除负现金（G5 推演 −10k → −7,235）；价格下跌补仓二次放大（−10% → cash=−1,001,000）；V3 flat 成本未建模佣金下限/印花税/过户费/滑点；`limitations` 三项为模块常量；默认值是否翻转是唯一爆炸半径开关。
- **建议范围（待 Step 3 冻结）**：M-B「显式配置 + opt-in 实现」——新增 `cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`，**默认保持 `False/False/"flat_rate"`**；`limitations` 升 schema **1.2**（14 键：+`lot_size`、+`cost_components`）；kernel 扩展参数并同步 `_reference_impl`/`_spec`；`execution_price="open"` 不纳入。
- **Step 2 异构复审**（独立 agent）：**PASS-WITH-COMMENTS——0 P1 / 2 P2 / 6 P3 已回写**。C-series 34/34 确认、S3-S8 独立重取逐字命中、§2.6 推演独立重算全中（附加 G5 全程 20 日复算与 G5.json **逐位一致 diff=0.0**）；P2-1 K 编号统一（§0 为准）、P2-2 补 §2.6 推演块；6 P3 为行号/措辞/上游 ID 勘误。
- **证据等级**：代码 E3（`a798c71`）、调用点 E4 grep、外部 T1/T2（S3-S8 全文复核 ×2）；Step 1-2 均**未跑 pytest**（E2 留 Step 9）。
- **状态**：**Step 1-2 完成**——可进 **Step 3 DESIGN**；未写代码、未改 fixture、未提交。

### 3.135 A-01b2 V3 账务与成本边界 Step 3 DESIGN（2026-12-05）

- **触发**：用户「执行step3」。
- **产出**：[DESIGN_a_01b2](DESIGN_a_01b2_v3_cash_lot_cost.md)（v1.0）——D1-D14、I1-I14、M1-M12、T-A01b2-01..16、ADR-0010 三问、U-A01b2-1..11、Step 5 输入与回退点。
- **冻结决策**：
  - **默认值全保持**：`cash_guard=False`、`lot_rounding=False`、`lot_size=100`、`cost_model="flat_rate"`；默认路径数值与 A-01b1 逐位一致。
  - **现金守卫**：只缩买入（卖出不缩），二分 20 次；先目标整手→拆买卖→缩买单（每次按 lot 取整）→重算费用；可用现金 = `cash + 卖出回款 − 卖出费用`。
  - **整手**：多头目标与买入增量 `floor(qty/lot)*lot`；卖出不整手（A 股允许零股）。
  - **成本成分**：`commission_rate=0.0003`、`commission_min=5.0`（逐股票每交易日一笔）、`stamp_tax_rate=0.0005`（卖出）、`transfer_fee_rate=0.00001`（双边）、`slippage_pct=0.001`（双边）。
  - **内核**：`_rebalance_kernel` 9→18 参数；新增模块级 `_trade_cost`（flat 分支同序 → G5 零重录）；`ref_rebalance_kernel` 同步。
  - **schema 1.2**：14 键（+`lot_size`、+`cost_components`），三项改运行时值；`cost_components` 按 mode 嵌套。
  - **P-015 1.2**：`CaseSpec` 新增 5 项（默认关闭）；`_simulate` 启用新语义时 `NotImplementedError`；B1-B5 读数零变化。
  - `execution_price="open"` 不纳入（U-A01b2-11 继续挂起）。
- **状态**：**Step 3-4 完成**（Step 4 异构复审 **PASS-WITH-COMMENTS——0 P1 / 0 P2 / 7 P3 已回写**，见 DESIGN §16）——可进 **Step 5 实施**；未写代码、未改 fixture、未提交。
- **Step 4 复审要点**（独立 agent）：守卫二分单调性数学论证成立；残差场景数值验证（cash=0、3 股@1 元全卖 → −2.00453，仅 components 触发）；flat 逐位一致前提验证（`(abs×price)×rate` 同序）；12 调用点逐行号命中；14 键差集精确；**16 例红绿标注逐例复核**（A-01b1 已加 `lot_rounding`/`cash_guard` 键值恒 False，T05/T10 标绿正确）。7 P3：挂起清单/锚点行号/断言行号/D2 拒绝清单/V2 结构差异声明/伪代码 None 放行/浮点重构注记，全部回写。

### 3.136 A-01b2 V3 账务与成本边界 Step 5 IMPLEMENTATION（2026-12-05）

- **触发**：用户「执行step5」。
- **产出**：[IMPL_a_01b2](IMPL_a_01b2_v3_cash_lot_cost.md)（v1.0）——C1-C8、文件级落码细节、18 参数内核、`_trade_cost`、S0-S7 实施顺序、低效排除表、回退点、预期门禁。
- **落码要点**：
  - C1 `engine_v3_vector.py`：schema 常量 1.2；`__init__` 5 键校验（`cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`）；模块级 `@njit _trade_cost`（先于内核定义）；`_rebalance_kernel` 9→18 参数；目标整手 + 守卫二分（只缩买入，每次按 lot 重取整）；limitations 14 键。
  - C2 `_reference_impl.py`：`_ref_trade_cost` + 18 参数逐字镜像（守卫用嵌套 `def _apply`，Python 允许）。
  - C3 `_spec.py`：`SPEC_VERSION="1.2"`；`CaseSpec` +9 字段；`_simulate` 开头 `NotImplementedError` fail-fast；`write_meta`/`load_meta` 读写新字段。
  - C4 `export_case.py`：透传 5 项配置。
  - C5 新增 16 例；C6 迁移 7 处直接内核调用 + 5 处 ref + 2 个精确键集测试。
  - C8 明确零改动：V2/config/data_v3/factory/cli、golden JSON、`test_validation_declaration`、`validation.py`、`verify_p015.py`、`pyproject.toml`。
- **关键实施红线**：flat 分支 `amount=abs(delta)×price; total+=amount×rate` 同序（G5 零重录唯一依赖）；`_trade_cost` 必须先于 `_rebalance_kernel` 定义；签名变更与全部调用点同一批次落地。
- **预期门禁**：collect 1711→1727；全量 1726+1；`-k a01b2` 16；golden 22 零重录；P-015 28+1 读数一致；NUMBA reference-diff 30。
- **状态**：**Step 5 完成**；复审见 §3.137——IMPL 已升级 v1.1；未写代码、未改 fixture、未提交。

### 3.137 A-01b2 V3 账务与成本边界 Step 6 实施复审（2026-12-05）

- **触发**：用户「执行step6」。
- **方法**：独立 agent 异构全文复审 IMPL v1.0，逐项对照 DESIGN v1.1 / RESEARCH v1.1 / 现有代码锚点 / A-01b1 基线门禁实测值。
- **判定**：**PASS-WITH-COMMENTS——0 P1 / 1 P2 / 4 P3**，无阻断项。八组核对（基线/忠实性/锚点/可行性/门禁/完整性/红线/一致性）全部 ✅。
- **发现与处置**（全部回写至 IMPL v1.1 §14）：
  - **P2-1**：§4.6/§10.1 调用点清点遗漏 a01a L73 `_ref_positions` 内 ref 调用，且「5 处 ref」归属错误 → 修正为「a01a = 2 处内核（L56/L214）+ 1 处 ref（L73）；ref_diff 4 处（L128/L149/L167/L188）经 helper 传参无需逐处改」。修正后与「12 调用点」清单闭合。
  - **P3-1**：§4.7 C7 口径表补「含 DESIGN §3.5 三条 V2 结构差异声明」。
  - **P3-2**：§4.3.2 `_simulate` fail-fast 插入位精确到「docstring 之后、`t, n = close.shape`（L137）之前」。
  - **P3-3**：§4.2.2 `_seq_sum` 行号 L17-20 → L15-20（实测核对 `tests/_reference_impl.py`）。
  - **P3-4**：§9 I3 实施位置补双处——内核 §4.1.6b（二分/试算内 floor）+ ref §4.2.2（`_apply`）。
- **边界声明**：复审为文档级（未执行代码）；全部发现为文档修正，不触及冻结决策（默认值 / 二分 20 次 / 14 键 / golden 零重录）；Step 9 实测前门禁数字均为预期值。
- **状态**：**Step 6 完成**——可进 **Step 7 CHECKLIST**；未写代码、未改 fixture、未提交。

### 3.138 A-01b2 V3 账务与成本边界 Step 7 CHECKLIST（2026-12-05）

- **触发**：用户「执行step7」。
- **产出**：[CHECKLIST_a_01b2](CHECKLIST_a_01b2_v3_cash_lot_cost.md)（v1.0）——**111 项**验收清单（A8 / B8 / C14 / D16 / X11 / F7 / G6 / H14 / I7 / J11 / K4 / L5），每项含 DoR / DoD / 证据出口 / 状态。
- **分组要点**：
  - A 范围与变更面：5 个配置键（`cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`）+ schema 1.2 + P-015 1.2 + 行为变更登记。
  - B 接口：`__init__`/`_rebalance_vectorized`/`_generate_results` 签名不变；`_trade_cost` 新签名；内核与 ref 18 参数（前 9 保持原序）；`CaseSpec` 9 字段。
  - C 不变式：DESIGN I1-I14 一一对应（守卫只缩买入、整手 floor、成分成本规则、flat 逐位、14 键、运行时值、golden/P-015 零变化）。
  - D 测试：T-A01b2-01..16 逐例红→绿预期（14 红 / 05·10 守卫绿）。
  - X 兼容性：golden 零重录、cross-engine 零变化、P-015 读数不变 + 旧 meta 拒绝、JIT/无 JIT 双路径、a01a/a01b 升 1.2、**12 调用点全量迁移**。
  - F 结果 schema：14 键精确、flat 2 键 / components 6 键形状、运行时值、JSON 基础类型、空结果 `{}`、单一真相源。
  - H 门禁 14 项：collect 1727 / 全量 1726+1 / `-k a01b2` 16 / `-k a01a` 11 / `-k a01b` 29（参考）/ golden 22 / p059 63 / mypy 167·0 / black 351 / lint 3 / uv 0 / NUMBA 30 / verify_p015 28+1 / C8 零 diff。
  - I/J/K/L：Step 8 一致性 7 项、错误处理 11 项（含守卫 `_apply(0)` 残差边界、目标<1 手清 0、卖出不整手）、性能 4 项、ADD 5 项。
- **不预填原则**：全部状态为 `待Step9`/`待Step10`；§13 红→绿与 §14 取证矩阵留空待 Step 9/10 填写。
- **状态**：**Step 7 完成**——可进 **Step 8 文档一致性复审**；未写代码、未改 fixture、未提交。

### 3.139 A-01b2 V3 账务与成本边界 Step 8 一致性复审（2026-12-05）

- **触发**：用户「执行 Step 8」。
- **方法**：独立 agent 异构复审（RULE-5，未参与 Step 1-7），四文档全文 + 真实代码 Grep/Read 机械核对 CHECKLIST §9 I1-I7 + 顺带 a-e（门禁数字 / 回退点 / RESEARCH 溯源 / 行号锚点 / 项数自洽）。
- **判定**：**PASS-WITH-COMMENTS——0 P1 / 1 P2 / 4 P3**，无阻断项。
- **I1-I7 全部通过**（要点）：
  - I1 D↔C：14/14 有落点，无悬空、无越界。
  - I2 I↔C：14/14 一一对应，判据可机械核验。
  - I3 T↔D：16/16 用例/红读数/守卫绿例对应；转绿步骤双处一致（F-1 回写后闭合）。
  - I4 键集：DESIGN §3.6 ↔ IMPL §4.1.8 逐字逐序；差集恰 `{lot_size, cost_components}`；形状三处一致。
  - I5 P-015：SPEC_VERSION / 9 字段 / fail-fast / 旧 meta 拒绝逐字一致。
  - I6 调用点：grep 实测内核 7 处（engine L500 / a01a L56·L214 / numba L82·L135·L143 / ref_diff `_run_kernel` helper）+ ref 5 处（a01a L73 / ref_diff L128·L149·L167·L188）；helper 参数化覆盖完整，无遗漏。
  - I7 默认零变化：四文档 + RESEARCH 无矛盾；flat 红线公式旧内核 L204 逐字命中。
- **顺带核对**：a) 门禁预期 13 项逐数一致；b) 回退点 B1-B7 逐接口对应；c) D1-D14 全部可溯源至 RESEARCH（U/G/K/C/M 裁决）；d) 13 组行号锚点 100% 命中；e) CHECKLIST 12 组项数合计 111 自洽。
- **发现与处置**（全部回写）：
  - **F-1（P2）**：IMPL §11 S2a/S2b/S3 预期列漏 T07/T08/T09 落位 → S2a 补「T06/T07/T08/T09/T15 转绿（T07-T09 经 §4.5 内核直调）」，与 CHECKLIST D7-D9 / DESIGN §8.3 对齐（IMPL v1.2）。
  - **F-2（P3）**：CHECKLIST F1 引「DESIGN §3.4」→ 改 §3.6（14 键实际位置）。
  - **F-3（P3）**：CHECKLIST I5 DoR 引「DESIGN §3.5」→ 改 §3.7（P-015 实际位置）。
  - **F-4（P3）**：RESEARCH C-A01b2-24 断言块行号 L149-160/L203-213 → L148-160/L202-213（RESEARCH v1.2）。
  - **F-5（P3）**：IMPL §14.4「内核 9 处 + ref 5 处 + a01a 3 处」加法口径混乱 → 改「内核 7 处 + ref 5 处」。
- **台账同步**：CHECKLIST v1.1——§9 I1-I7 判「通过（2026-12-05）」、新增 §15 复审记录（判定汇总/发现处置/顺带核对/边界声明）、§16 更新、变更记录 v1.1；IMPL v1.2 + 头部状态；RESEARCH v1.2 + 头部状态。
- **边界声明**：复审为静态交叉核对（E3/E4）；未跑 pytest/mypy/black/verify_p015 等，门禁数字为文档间预期一致性；numba 18 参数编译可行性与「默认零变化」实测留待 Step 9。
- **状态**：**Step 8 完成**——可进 **Step 9 TDD 实施**；未写代码、未改 fixture、未提交。

### 3.140 A-01b2 V3 账务与成本边界 Step 9 TDD 实施（2026-12-05）

- **触发**：用户「执行step9」。
- **S0 基线**：collect **1711** / 全量 1710+1 / golden 22 / `-k a01a` 11 / `-k a01b` 13 / mypy 167 / black 350 / lint 3 / uv 0（代码 `a798c71`）。
- **S1 红**：新增 `tests/test_a01b2_v3_cash_lot_cost.py`（16 函数，参数化展开 31 项）→ **收集失败** `ImportError: cannot import name '_trade_cost'`（1 error / 0 项运行）。属 TDD 正常红（导入期引用未实现符号）；与 IMPL §11 预想的「14 failed / 2 passed」形态不同，已在 CHECKLIST §13 注记。
- **S2-S5 绿（落码）**：
  - `core/engine_v3_vector.py`：schema 常量 1.2 + components/lot 常量；`__init__` 5 键严格校验（`cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`，含 bool/正整数/枚举/未知键/负值/NaN 拒绝）；模块级 `@njit _trade_cost`（先于内核定义，flat 分支 `amount=abs×price; total+=amount×rate` 与旧 L204 同序）；`_rebalance_kernel` 9→18 参数 + 多头目标整手 + 只缩买入的二分守卫（20 次，每次按 lot 重取整）；`_rebalance_vectorized` 全量透传；`limitations` 14 键（三项改运行时值）。
  - `tests/_reference_impl.py`：`_ref_trade_cost` + `ref_rebalance_kernel` 18 参数逐字镜像（嵌套 `_apply(scale)` 用 `_seq_sum` 保序）。
  - `scripts/external_benchmark/_spec.py`：`SPEC_VERSION="1.2"`；`CaseSpec` +9 字段；`_simulate` 新语义 fail-fast；`write_meta`/`load_meta` 读写 9 键。
  - `scripts/external_benchmark/export_case.py`：透传 5 配置（含 `cost_components` 五字段）。
  - 调用点迁移 12 处：内核 7（engine L500 / a01a L56·L214 / numba L82·L135·L143 / ref_diff `_run_kernel` helper）+ ref 5（a01a L73 / ref_diff L128·L149·L167·L188 经 helper）；a01a/a01b 键集升 1.2。
- **S6 文档**：`BACKTEST_CALIBER_MAPPING` §2.1（整手/费用行改可配置 + A-01b2 变更注含 V2 三条结构差异）、`APPENDIX_p015`（1.2 重录注，§2 与 1.1 逐行一致）、`CHANGELOG`（Changed/Added 两条）、PROGRESS、engine docstring。
- **S7 门禁实测（全绿）**：

| 门禁 | 实测 |
|---|---|
| collect | **1742**（16 函数参数化展开 31 项） |
| 全量 | **1741 passed, 1 skipped**（195.65s） |
| `-k a01b2` / `-k a01a` / `-k a01b` | **31 / 11 / 44** |
| golden | **22 零重录**（`-k golden` 23 含新例名子串；`tests/golden/` 零 diff） |
| `-k p059` | **63** |
| mypy 14 目录 | **167 files, 0 errors** |
| black | 首检 2 reformat → **351 unchanged** |
| lint-imports / uv lock | **3 kept, 0 broken** / **exit 0** |
| NUMBA_DISABLE_JIT reference-diff | **30 passed** |
| verify_p015 | **28 断言 0 失败 + 1 豁免**（B1-B5 与 1.1 逐行一致） |

- **偏差与处置**：collect/`-k` 读数高于「+16」原推算，因 `parametrize`（T06 5 / T15 8 / T16 4）；已回填 IMPL §10.2、CHECKLIST §8 与 §13.1，验收以逐例全绿为准（RULE-2）。
- **红线核验**：golden JSON 零 diff；C8 不修改清单（engine_v2/config/data_v3/factory/cli/verify_p015/pyproject）零 diff；flat 分支同序逐位（T10 直接断言 `==`）。
- **状态**：**Step 9 完成**——可进 **Step 10 审查验收（ADD 取证矩阵 + CI 收口）**；未提交。

### 3.141 A-01b2 V3 账务与成本边界 Step 10 审查验收（2026-12-05）

- **触发**：用户「执行step10」。
- **方法**：RULE-2 逐项勾选 111 项（非 pytest 总数推算）；补跑 Step 10 核验脚本（临时脚本，用后即删）补齐 pytest 未覆盖的 E1/E2 证据。
- **核验脚本实测**（新增证据）：
  - B1-B7 签名：`__init__(config=None)` / `_trade_cost` 9 参数 / 内核与 ref 均 18 参数且 first9 原序 / `_rebalance_vectorized(self, date_idx, top_n)` / `_generate_results(self)` / `CaseSpec` 9 字段默认值逐项命中。
  - **J8 守卫残差边界**：3 股 @1 元全卖、佣金下限 5 元 → `new_cash = -2.00453`（与 RESEARCH 推演值逐位一致），无异常——接受残差为登记边界。
  - J9 sub-lot 目标清 0（50 股 → floor → 0，现金不变）；J10 卖出不取整（150 股清仓至 0，非留 50；买入 250→200 floor）。
  - X4 新旧 meta 拒绝：`ValueError: spec_version 不匹配: 1.1 != 1.2`（1.0 同）。
  - G6 grep `无整手|无现金约束|不支持整手` → 0 matches。
- **验收统计**（CHECKLIST §14.2）：**111 项 = 109 通过 + 2 条件挂起（X9 CI 双 job、L4 CI 收口——均为推送后项，本地等价全绿）+ 0 不通过**；§14.3 取证矩阵按组绑定 E1-E4 读数。
- **状态**：**Step 10 完成（待提交）**——A-01b2 全部十个 Spec Workflow 步骤闭环；等用户确认后 commit + push，CI 四 job 转绿后挂起项闭合。

### 3.142 A-01b2 提交推送与批次关闭（2026-12-05）

- **触发**：用户「执行提交」→「先执行异构审查」→「检查ci进度」。
- **提交前异构代码审查**（独立 agent，RULE-5）：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3）**，7 条红线全部 ✅——flat 分支 2000 组随机参数 `==` 对拍 0 失配、guard 镜像 265 组对拍 0 失配、J8 残差 `-2.00453` 内核/ref 双侧一致、卖出不整手 5 股实测、scope 无混入、golden 零 diff。4 项 P3 均为测试覆盖补强建议（fail-fast 三条件 / 费率互换区分性 / T16 guard+lot 组合 / bool 值拒绝），不阻断，留后续小提交。
- **提交**：`46be0c1`（17 文件，+3528/−26）推送至 `origin/master`（`2cf9ebc..46be0c1`）。
- **CI**：run **47487497896** 四 job 全绿——`test (3.11)` 5m50s / `test (3.12)` 3m55s / `lock-check` 7s / `arch-check` 51s（仅 Node.js 20 deprecation 通告，与本批无关）。
- **收尾**：CHECKLIST v1.4——X9/L4 闭合，§14.2 改 **111/111 = 100%**，头部状态改「批次关闭」；4 项 P3 补强登记 §16 后续。
- **状态**：**A-01b2 批次关闭**——RESEARCH v1.2 / DESIGN v1.1 / IMPL v1.3 / CHECKLIST v1.4，Spec Workflow 十步 + 提交 + CI 全链闭环。

### 3.143 A-01b2 收尾轻批（4 项 P3 测试补强 + PROGRESS 快照刷新，2026-12-05）

- **触发**：用户「先做『收尾轻批』」。
- **范围**（T3 轻批，零生产代码变更）：
  - **F-1**：[test_a01b2](tests/test_a01b2_v3_cash_lot_cost.py) 的 `_simulate` fail-fast 从单条件拆为 `test_t14_simulate_fail_fast_on_new_semantics`，三条件（`cash_guard` / `lot_rounding` / `cost_model="components"`）各测一次（+3 收集项）。
  - **F-2**：**判定不成立**——过户费与滑点同为二边线性项，互换在数学上不可观测（首次编写的「互换应可区分」断言按预期失败，证明前提有误）；改为 `test_t09b_transfer_and_slippage_are_bilateral`：非默认费率下买入/卖出成本差仍只等于印花税，验证二者在卖出侧同样计费。
  - **F-3**：`_T16_CASES` 追加 `{cash_guard: True, lot_rounding: True}`，覆盖守卫二分内 floor 与 ref `_apply` 的内核级对拍。
  - **F-4**：T15 参数化追加 `{cost_components: {commission_rate: True}}`，覆盖 bool 值拒绝分支。
  - **快照刷新**：PROGRESS §1.1/§1.2 从 `6ad7678`（2026-11-10，635 passed / 71 文件）更新至 `d95f2a5`（1747+1 / 169 文件 / collect 1748 / CI 四 job）。
- **门禁实测**：collect **1748** / 全量 **1747 passed + 1 skipped**（165.77s）/ `-k a01b2` **37** / `-k a01a` 11 / `-k a01b` **50** / mypy **167·0** / black **351** / NUMBA_DISABLE_JIT **30**；golden 零 diff、生产代码零改动。
- **口径**：17 个测试函数经参数化展开为 37 项；`-k` 读数随之上移，验收仍以逐例全绿 + 既有零失败为准。
- **状态**：**收尾轻批完成**——CHECKLIST v1.5；A-01b2 遗留项清零（P3 全处置，1 项判定不成立并留证）。


### 3.144 A-01b3 V3 成交价 `execution_price="open"`（opt-in，2026-12-05）

- **触发**：用户「执行A-01b3」；沿用 `SPEC_PROCESS` v1.7.3 十步。
- **范围**：生产 3 文件（[engine_v3_vector.py](core/engine_v3_vector.py) / [_spec.py](scripts/external_benchmark/_spec.py) / [export_case.py](scripts/external_benchmark/export_case.py)）+ 测试 4 文件（新增 [test_a01b3](tests/test_a01b3_v3_execution_price.py)，改 a01a/a01b/a01b2 的 schema 断言）+ 四文档（RESEARCH / DESIGN / IMPL / CHECKLIST）。
- **语义**：
  - `execution_price ∈ {"close","open"}`，默认 `"close"`；`"open"` 时再平衡日 i 用 `open[i]` 撮合与计费，估值仍用 `close[i]` 盯市（与 vectorbt / V2 语义对齐）。
  - 校验顺序：先 `isinstance(str)` → 枚举 → `open` 需 `signal_lag>=1`；`signal_lag=0 + open` 属前视，直接 `ValueError`；`setup()` 检查 `dl.price_data["open"]` 存在。
  - 内核 `_rebalance_kernel` / `_trade_cost` / `ref_rebalance_kernel` **零改动**（`prices` 已是入参），既有调用点零迁移。
- **声明**：`limitations` schema **1.3**（恰 15 键）；`execution_timing` 改为相对信号 bar 的二维派生——close/0=`same_close`、close/1=`next_close`（**默认声明由旧 `same_close` 更正**，数值不变）、close/≥2=`lagged_close`、open/1=`next_open`、open/≥2=`lagged_open`、open/0 拒绝。
- **P-015**：`SPEC_VERSION="1.3"`、`CaseSpec.execution_price="close"`、`write_meta`/`load_meta` 读写；`load_meta` 先版本校验（1.2→`ValueError`），再对非 close 抛 `NotImplementedError`；`_simulate` 同款 fail-fast；`export_case` 透传。B1-B5 重导出 + vbt 重跑，读数不变。
- **TDD 证据**：S1 新文件 **27 failed / 1 passed**（T-16 默认零漂移先绿）、既有三文件 **4 failed / 54 passed**；S2a（C1-C3）t09/t10/t13 **8 passed**；S2b+C7 后全绿。
- **门禁实测**：collect **1776**（1748 + 28）/ 全量 **1775 passed + 1 skipped**（166.21s）/ `-k a01b` **78** / `-k golden` **24** / mypy **167 files 0** / black **352** / lint-imports **3 kept / 0 broken** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **58 passed** / `verify_p015` **28 断言 + 1 豁免** 全 PASS。
- **零漂移**：golden 零重录；P-015 §2 逐行一致（`SECTION2_ROWS_IDENTICAL`）；cross-engine 5 例含在全量中通过。
- **状态**：十步完成；已提交 `cc282b4` 并推送（见 §3.145）；CHECKLIST 全部 ✅，残留 0 P1/0 P2。

### 3.145 A-01b3 提交推送与批次关闭（2026-12-06）

- **触发**：用户「提交推送」→「等 CI 结果」→「把 CI run 号回填…单独一个 docs 提交关闭批次」。
- **提交**：`cc282b4`（15 文件，+1629/−32）推送至 `origin/master`（`e78e581..cc282b4`）；含生产 3 / 测试 4 / 文档 8（4 份新文档）。
- **CI**：run **47510107947** 四 job 全绿——`test (3.11)` 4m24s / `test (3.12)` 6m9s / `lock-check` 10s / `arch-check` 47s（仅 Node.js 20 deprecation 通告，与本批无关）。
- **收尾**：CHECKLIST X7/§11 未取证项闭合（远端 CI 标 E1），§5 补 G17 CI 行；PROGRESS §1.1/§1.2 快照更新至 `cc282b4` + run `47510107947`。
- **状态**：**A-01b3 批次关闭**——Spec Workflow 十步 + 提交 + CI 全链闭环。

### 3.146 A-01c V3 执行价格有效性与价格矩阵契约（2026-12-06）

- **触发**：用户「好的，执行 A-01c」；沿用 `SPEC_PROCESS` v1.7.3 十步。
- **范围**：生产 3 文件（[data_v3.py](core/data_v3.py) / [engine_v3_vector.py](core/engine_v3_vector.py) / [_reference_impl.py](tests/_reference_impl.py)）+ 测试 5 文件（新增 [test_a01c](tests/test_a01c_v3_price_validity.py)，a01a/a01b/a01b2/a01b3 键集与 schema 同步）+ 四文档 + CALIBER/APPENDIX/CHANGELOG。
- **语义**：
  - 无效执行价（NaN/±inf/≤0）逐标的不可交易：买入剔除且权重留现金不补位、卖出持仓保留至下次再平衡；`_trade_cost` 跳过；`cash_guard` 三处现金净额 + 无 guard 分支改用 `np.where(valid_prices, ..., 0.0)` 屏蔽无效价，有效数据逐位不变。
  - 形状契约三入口 fail-fast：构造 `_validate_frames`（open/high/low/volume/factor/mask 的 index/columns/dtype）、`load()`/`setup()` 的 `validate_arrays`（`close.shape` 为唯一尺寸真相源）；掩码不强制 dtype；close 值域不校验（O-A01c-1）。
- **声明**：`limitations` schema **1.4**（16 键，新增 `price_guard` 4 字段）；4 个既有测试同步；P-015 保持 `SPEC_VERSION="1.3"`。
- **TDD 证据**：S1 红 **21 failed / 87 passed**（baseline `39fd02e` worktree 复跑）；终态新文件 **22 passed**、相关 5 文件 **108 passed**、全量 **1797 passed + 1 skipped**（221.44s）。
- **门禁实测**：collect **1798** / `-k a01a` 11 / `-k a01b` 78 / `-k a01b2` 37 / `-k a01c` 22 / `-k golden` **25** / mypy **167 files 0** / black **353**（首检 2 reformat）/ lint-imports **3 kept** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **80 passed** / P-015 **28 断言 + 1 豁免** 且 §2 归一化逐行一致 / cross-engine **5 passed**。
- **零漂移**：golden 零重录、`tests/golden/` 零 diff、P-015 §2 逐行一致；无效价语义仅作用于 `price ≤ 0 / 非有限` 数据。
- **提交前异构复审（RULE-5，独立 agent）**：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3）**——E1 八项门禁全复现、E2 语义逐分支 file:line 对照、X1-X8 全 ✅；P3-1（CALIBER 估值行号漂移）本批已改 `:720-721`，P3-2（np.where 先乘后掩蔽的 RuntimeWarning，数值正确）与 P3-3（a01b2/a01b3 测试名 `_1_3` 后缀）观察级登记，见 CHECKLIST §12。
- **提交**：`2323241`（16 文件，+1528/−37）推送至 `origin/master`（`39fd02e..2323241`）；CI run **47621654504** 四 job 全绿——`test (3.11)` 3m13s / `test (3.12)` 6m4s / `lock-check` 7s / `arch-check` 47s。
- **状态**：**A-01c 批次关闭**——Spec Workflow 十步 + 异构复审 + 提交 + CI 全链闭环。

### 3.147 A-02 服务层守护线程容错 + 存活监控 + readiness（2026-12-06）

- **触发**：用户「启动 A-02 Step 1」；沿用 `SPEC_PROCESS` v1.7.4 十步；架构审计 P1-2 立项（§1.4.1 A-02）。
- **范围**：新增 [runtime.py](../services/runtime.py)（LoopGuard/ThreadHealth/DEFAULT_BACKOFF/THREAD_STALL_SECONDS，仅 stdlib）+ 6 服务文件（outbox_relay / market_gateway / trading_worker / api_worker / api / config）+ 测试（新增 [test_a02](../tests/test_a02_thread_resilience.py) T-A02-01..14 + p060b `_FakeThread` kwargs 微调）+ 四文档 + PROGRESS/CHANGELOG。
- **语义**：
  - 四守护循环（relay/consumer/market/heartbeat）统一「每轮异常隔离 + 指数退避 (1,2,4,8,16,30) + 失败计数 + `thread_fault` 结构化日志」，瞬时 store/Redis 异常不再杀线程；relay `PublisherFailure` 既有退避语义保持（guard `delay=0` 不二次等待）。
  - `Heartbeat.beat_once` 先写线程存活快照 key `p054:threads:trading`（JSON `{ts,threads}` 6 字段 + TTL=heartbeat ttl）再写 trading 心跳（fail-closed）；既有 `<ts>:<int>` 格式不变。
  - `/health/ready` 新增 `thread_dead:<name>` / `thread_stalled:<name>`（30s 无成功，heartbeat 排除）/ `threads_unavailable`（仅 required=True）；body 回显 `threads` 存活映射 + `relay_last_unsent`（仅观测）。
  - `shutdown` 返回卡死线程列表；`main` 卡死/关停异常 `SystemExit(1)`；`run_main_loop` 守护线程巡检 fail-fast；`threads_snapshot_required` 默认 False（滚动升级不误红）。
- **TDD 证据**：S1 红 **14 failed**（缺 `services.runtime` / `threads` 参数 / `shutdown` 返回值）→ S2 **1** → S3 **3**（夹具补 `health.register` + try/finally）→ S4 **5** → S5 新文件 **14 passed**。
- **门禁实测**：collect **1798 → 1812** / 全量 **1811 passed + 1 skipped**（216.08s）/ `-k a02` **18** / `-k p060b` **38** / HM **8** / `-k golden` **25**（零 diff）/ mypy **167 → 168 files 0** / black **353 → 355** / lint-imports **3 kept** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **80 passed** / P-015 **28 断言 + 1 豁免** 读数与 APPENDIX §2 一致 / 导入 smoke exit 0。
- **ADD 四阶段审计**：Phase 0 PASS（Step 8 两轮复审）；Phase 1 D1-D12 全落地；Phase 2 双向对照无静默偏离；Phase 3 两项 P3 实施级防御登记（LoopGuard 空 backoff 兜底 / `_parse_snapshot` 逐项校验加严），观察级不修；Phase 4 语义达成（无假绿 / fail-closed / 关停不掩盖主异常）。
- **提交前异构复审（RULE-5，独立 agent 只读重放）**：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3）**——E1 八项门禁全复现一致（a02+HM 22 / p060b 38 / golden 25 零 diff / black 355 / lint 3 kept / mypy CI 口径 168·0 / a02 18 / 全量 1811+1）；E2 四项全过（fail-closed / readiness 分支 / p055 兼容 / 回退点可逆）；3 P3 观察级登记（reader GET 无日志、required 默认 fail-open、快照内层 schema 不校验——均为设计声明内行为，留 A-05），见 [CHECKLIST_a_02 §12](CHECKLIST_a_02_service_thread_resilience.md)。
- **提交**：`69430df`（15 文件，+2989/−63）推送至 `origin/master`（`c0920e3..69430df`）；CI run **47651776661** 四 job 全绿——`test (3.12)` 6m15s / `test (3.11)` 5m53s / `lock-check` 7s / `arch-check` 49s；D8/X8 闭环，验收统计 63/63 全通过。
- **状态**：**A-02 批次关闭**——Spec Workflow 十步 + ADD 四阶段审计 + 提交前异构复审（0 P1/0 P2/3 P3 观察级登记）+ 提交 + CI 全链闭环。3 项 P3 观察留 A-05 观测增强（reader GET 日志 / required 显式启用 / 快照内层 schema 校验）。

### 3.148 A-05 服务配置贯通（bus/loop/settings；stream/group/channel/autoclaim）（2026-12-07）

- **触发**：用户「开A 05」；沿用 `SPEC_PROCESS` v1.7.4 十步；架构审计 P2-1/P2-2 立项（§1.4.1 A-05）；依赖 A-02 关闭。
- **范围**：5 生产文件（[config.py](../services/config.py) 拆 `LoopSettings`（21 字段基类，`from_env -> Self`）+ `ServiceSettings(LoopSettings)` / [bus.py](../services/bus.py) `SyncRedisBus(stream_key, group)` + `_group_ready: set[str]` + `_ensure_group(stream)` + 7 处字面量清零 / [outbox_relay.py](../services/outbox_relay.py) `ConsumerLoop.autoclaim_idle_ms` / [trading_worker.py](../services/trading_worker.py) `assemble` None 哨兵 + `main` 同源装配 + 删 `_env_i` / [market_gateway.py](../services/market_gateway.py) `_build_from_env(settings=)` + `run_embedded(settings=)`）+ 测试（新增 [test_a05](../tests/test_a05_service_config_wiring.py) T-A05-01..08 共 212 行 + p060b `_embedded(**kwargs)` 微调 +2/−1）+ 四文档 + PROGRESS/CHANGELOG。生产 diff **+143/−81**。
- **语义**：
  - 配置贯通：`P054_ORDERS_STREAM_KEY` / `P054_CONSUMER_GROUP` / `P054_CONSUMER_NAME` / `P054_AUTOCLAIM_IDLE_MS` / `P054_OUTBOX_BATCH_SIZE` / `P054_ORDERS_CHANNEL` / `P054_MARKET_*` 等由 trading/market 实际读取（修复 E2 探针实证的「配置无效」：custom stream 消息 `run_once` 0 → 1）。
  - 分层：trading/market 走无鉴权 `LoopSettings.from_env()`，`P054_API_KEY` 对其仍非必需；API 侧 `ServiceSettings` 字段/env 名/validators 逐字不变。
  - bus 真值源（D7）：`main` 单一 settings 同源构造 bus 与 assemble；显式流 `stream_add/read` 各自建组，`ack/autoclaim/pending` 恒用实例流；非默认流消费须独立 bus 实例（DESIGN §4.3 约束）。
  - 行为收紧：非法数值 env（如 `P054_OUTBOX_BATCH_SIZE=abc`）由静默默认改启动 `ValidationError`；`P054_MARKET_SOURCE` 校验但不消费（O-A05-2）；`stream_pending` 10k 上限不动（A-06）；心跳 key 不参数化（D9）。
- **TDD 证据**：S1 红 **1 error**（`ImportError: LoopSettings`；既有 service 子集 30 passed）→ S2 T-A05-08 **1** → S3 T-A05-01 **1**（p060b bus 7）→ S4/S5 新文件 **8 passed**（首跑 1 失败为测试自身 `bus._stream` 误用，改 `.stream` 后全绿）。
- **门禁实测**：collect **1812 → 1820** / 全量 **1819 passed + 1 skipped**（终态复跑 162.57s）/ `-k a05` **11** / `-k p060b` **38** / HM **8** / service 子集 **25** / `-k golden` **25**（零 diff）/ mypy **168 files 0** / black **356** / lint-imports **3 kept** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **80 passed** / P-015 **28 断言 + 1 豁免**（B4 `G2.qty max|Δ|=5.821e-11`、`I5 offset=-10000.000000` 与 APPENDIX §2 一致）/ 导入 smoke exit 0。执行注：全量与 collect 并发曾触发 MemoryError（环境内存压力），串行后全绿。
- **ADD 四阶段审计**：Phase 0 PASS（Step 8 两轮复审，0 P1/0 P2/8 P3 全处置）；Phase 1 D1-D10 全落地；Phase 2 双向对照无静默偏离（2 项实施级 P3 登记：测试骨架 `bus._stream`→`.stream` 属性口径 / §10「22 字段」笔误更正 21）；Phase 3 行为收紧 5 项均设计声明内（fail-fast / 显式流 ack 边界 / 10k 留 A-06 / market_source / 心跳 key）；Phase 4 语义达成（配置贯通 + 默认零漂移 T-A05-07 + 无假绿）。
- **提交前异构复审（RULE-5，独立 agent 只读重放）**：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 1 P3）**——E1 11 项门禁全复现一致（含全量重放 1819+1 / 164.25s）；E3 静态对照全过（bus 零字面量 / main 同源 / config 字段逐字相等 / 文档读数一致）；1 P3 已补注（X5 grep 口径漏列 `InMemoryBusAdapter` 既有默认），见 [CHECKLIST_a_05 §12](CHECKLIST_a_05_service_config_wiring.md)。
- **提交**：`f2e6a9b`（13 文件，+1884/−90）推送至 `origin/master`（`6a4e197..f2e6a9b`）；CI run **47676111461** 四 job 全绿——`test (3.12)` 4m45s / `test (3.11)` 3m38s / `lock-check` 9s / `arch-check` 53s；D7/X8 闭环，验收统计 62/62 全通过。
- **状态**：**A-05 批次关闭**——Spec Workflow 十步 + ADD 四阶段审计 + 提交前异构复审（0 P1/0 P2/1 P3 已处置）+ 提交 + CI 全链闭环。未决承接：O-A05-1..5 观察项记录不实现；A-06（`stream_pending` >10k）/ A-18（产物路径）/ A-19（键前缀）后续批次。

### 3.149 A-03 + A-04 合批：打包声明补全 / 安装态 CI + 依赖分层修正（2026-12-07）

- **触发**：用户「执行A-03 + A-04 合批 执行step1 遵守spec workflow规范」；沿用 `SPEC_PROCESS` v1.7.4 十步（T1 档：packaging = 契约/真值源级改动）；架构审计 P1-3 / P1-4 立项（§1.4.1 A-03/A-04）；E2 探针先行（RESEARCH §3 P1-P5）。
- **范围**：[pyproject.toml](../pyproject.toml)（依赖段删 `celery/sqlalchemy/pymysql/psycopg2-binary/pytest` 5 行 + `[tool.setuptools]` 改 `py-modules=["cli"]` + `packages.find` 白名单 11 顶层包，删 `packages` 数组与 `package-dir`）+ [uv.lock](../uv.lock)（`uv lock` 再生，139 → **124** packages）+ [.github/workflows/tests.yml](../.github/workflows/tests.yml)（新增独立 `install-check` job）+ [README.md](../README.md)（安装节 + Python 3.11+ 对齐）+ [DECISIONS.md](DECISIONS.md)（ADR-016 决策②修订）+ [CHANGELOG.md](CHANGELOG.md)（两条）+ 根/core `__init__.py` docstring。**生产业务代码零改动**；diff **8 文件 +82/−343**。
- **语义**：
  - 打包修复（A-03）：wheel 顶层由单命名空间 `Factor_Trading_v3_0/`（55 文件）变为 **12 项**（11 顶层包 + `cli.py`，145 文件，递归含 `live.adapters` / `web.streamlit_app` / `web.streamlit_app.pages`）；安装态 12 项 import 与 `factor-trading --help` 全部可用（修复 E2 实证的 console exit 1）。
  - 安装态门禁（防假绿三要素）：`install-check` job = build wheel → zipfile 白名单断言 → 干净 venv **全依赖**安装 → `working-directory: runner.temp` + `python -I` import smoke → console `--help`（杜绝现有 CI 三 job 仓库根 cwd 兜底的假绿根因）。
  - 依赖收缩（A-04）：必装不含 DB/队列驱动与 pytest；`redis` 保留（services 真实使用）；lock 删除 15 项独占闭包（`click`/`python-dateutil`/`typing-extensions`/`tzdata` 等共用者保留）。
- **TDD 证据（红→绿）**：S1 红——wheel 断言失败（顶层 `['Factor_Trading_v3_0']`，`HAS_CLI/HAS_LIVE=False`）+ `import cli` / `--help` 均 **exit 1** `ModuleNotFoundError: No module named 'cli'`；S2 绿——12 顶层 / 145 文件（首跑 13 项为 stale `build/lib` 残留，清理后复现，登记 **DR-2 构建卫生**）、`install-import-ok`、console exit 0；S3 绿——lock diff **317 删除 / 0 新增** 恰为白名单、重装后安装态仍绿；S4/S5 文档与全门禁绿。
- **门禁实测**：collect **1820**（Δ=0）/ 全量 **1819 passed + 1 skipped**（355.42s）/ `-k a05` **11** / `-k p060b` **38** / HM **8** / `-k golden` **25**（零 diff）/ mypy **168 files 0** / black **356** / lint-imports **3 kept** / `uv lock --check` exit 0 / `NUMBA_DISABLE_JIT` **80 passed** / P-015 **28 断言 + 1 豁免** exit 0 / editable 探针（仓库外 venv `-e .` → cwd 外 import + `--help`）全成功 / 全仓 `Factor_Trading_v3_0` 引用 **0**。
- **ADD 四阶段审计 + 提交前异构复审（RULE-5，独立 agent 只读重放）**：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 2 P3）**——Phase 0-4 全 PASS（D1-D11 逐条落实、无静默偏离、防假绿三要素真实成立）；E1 重放全过：子集 **11/38/8/25**（golden 零 diff）/ mypy **168·0** / black **356** / lint **3 kept** / lock **124** 且删除集恰 15 项 / pyproject diff 恰删 5 行 / `Factor_Trading_v3_0` 全仓 **0** / **全量重放 1819+1**（177.27s）；E3 静态对照一致（YAML 可解析、CHANGELOG 读数、CHECKLIST §13 算术、PROGRESS 三处）。2 P3：CHECKLIST 定稿滞后（已处置）+ tests.yml 缺尾换行（已补）。
- **提交**：`2739b92`（13 文件，+1233/−346）推送至 `origin/master`（`5949581..2739b92`）；CI run **47818024883** 五 job 全绿——`install-check` **49s**（首跑即绿：wheel 白名单断言 + 干净 venv 全依赖安装 + cwd 外 import smoke + console） / `test (3.12)` 5m27s / `test (3.11)` 4m22s / `lock-check` 7s / `arch-check` 49s（总 5m31s）；D7/X8 闭环，验收统计 **62/62** 全通过。
- **状态**：**A-03+A-04 批次关闭**——Spec Workflow 十步 + E2 探针先行 + ADD 四阶段审计 + 提交前异构复审（0 P1/0 P2/2 P3 已处置）+ 提交 + CI 全链闭环。未决承接：O-A03-1..4 / O-A04-1..3 观察项记录不实现；A-16（数据栈收敛，依赖 A-04）/ A-17（black/覆盖率门禁，依赖 A-03）后续批次。

### 3.150 A-23 卖出持仓校验（2026-12-07，Step 1-9）

- **触发**：用户「执行 A-23 执行 step1 遵守 spec workflow 规范」→ Step 1-9 顺序执行；终审 §A-23（P2，关联 P2-3）立项；E2 探针先行（RESEARCH §3 L1/L2/G1/G2/G3）。
- **范围**：[live/gateway.py](../live/gateway.py#L258-L280)（`submit` 步⑤ coid 后、步⑥ BUY reserve 前插入 SELL 预检 21 行）+ [live/ledger.py](../live/ledger.py#L130-L138)（`apply_fill` SELL 分支 store append 前插入守卫 6 行）+ 新增 [tests/test_a23_sell_position_guard.py](../tests/test_a23_sell_position_guard.py)（10 例）+ CHANGELOG/PROGRESS。**生产代码净增约 27 行**；无新增依赖、无 API 签名变更、`_apply_lot`/`replay`/`resume` 零改动。
- **语义**：
  - gateway 第一层：`SELL` 以 `ledger.snapshot().positions` 为权威源（`ctx.current_positions` 不参与判定），`qty > held + 1e-9` → `SubmitResult(False, REJECTED, reasons=("position_insufficient",))` + `AUDIT_ORDER rejected`（`available/requested`）；零发单、不耗 flow 槽。
  - ledger 第二层：`apply_fill` SELL 分支 `fill.quantity > held + _EPS` → `raise LedgerError("sell exceeds position ...")`；守卫早于 store 单事务与内存更新 → 失败不改现金/持仓/分录/`_seen`；`_seen` 幂等检查仍在最前。
  - 覆盖全部 fill 入口：`poll()` / `ingest_fills()` / `start()` 启动回放（D4=a 传播，worker 进程级 fail-closed）；合法卖出（精确平仓/容差/部分成交/重复幂等）行为不变。
- **E2 探针（Step 1）**：Ledger 层 BUY 100@10 → SELL 150@11 ⇒ `qty=-50, realized=150, cash=100650, equity=100150`，`replay` 复现；Gateway 层 SELL 150 被 `accepted=True`，`poll()` 后负持仓**已持久化**（`store.entries()` 含 `fill:s1 -150`），`Ledger.resume` 恢复仍 `-50`。
- **TDD 证据（红→绿）**：S1 仅落测试文件 **8 failed / 2 passed**（T-A23-03/05 为防回归锁本就通过；失败原文：T-A23-01/02/06/07/08/10 `DID NOT RAISE`、T-A23-04/09 `assert True is False`）→ S2 落 ledger 守卫 **8 passed / 2 failed**（仅 gateway 04/09 红）→ S3 落 gateway 预检 **10 passed**。
- **门禁实测**：collect **1830**（+10）/ 全量 **1829 passed + 1 skipped**（427.68s）/ 目标文件 **10 passed** / `-k a05` **11** / `-k p060b` **38** / HM **8** / `-k golden` **25**（零 diff）/ p053+p054 三文件 **26 passed** / mypy **168 files 0** / black **357** / lint-imports **3 kept** / `uv lock --check` exit 0（124 packages）/ `NUMBA_DISABLE_JIT` **80 passed** / P-015 **28 断言 + 1 豁免** exit 0。
- **复审链**：Step 2 RESEARCH 两轮（PASS-WITH-COMMENTS，P1/P2 清零，3+1 P3 处置）；Step 4 DESIGN 两轮（第一轮 0 P1 / 1 P2 / 10 P3 → 第二轮 0 P1 / 0 P2 / 5 P3，全部处置）；Step 6 IMPL 两轮（第一轮 0 P1 / 1 P2 / 11 P3 → 第二轮 0 P1 / 1 P2 / 1 P3，全部处置，含 DR-1 DESIGN 红态修正）；Step 8 四文档一致性两轮（PASS-WITH-COMMENTS → PASS，5 P3 处置，机械读数入档）。
- **状态**：**A-23 批次关闭**——Spec Workflow 十步 + E2 探针先行 + TDD 红绿 + ADD 四阶段审计 + 提交前异构复审（0 P1/0 P2/4 P3 已处置）+ 提交 + CI 全链闭环。**提交**：`9b70e40`（9 文件，+1667/−1）推送 `origin/master`（`3fa32f7..9b70e40`）；CI run **`47842382333`** 五 job 全绿（lock-check 7s / install-check 53s / arch-check 1m6s / test 3.12 3m21s / test 3.11 4m25s，总 4m29s）；X8 闭环，验收统计 **56/56** 全通过。未决承接：U-A23-1..6 / O-A23-1..5（DESIGN §10，观察项记录不实现）。

### 3.151 A-07 + A-20 合批：只读快照权益估值与公司行为（2026-12-07 起，Step 1-10）

- **触发**：用户「执行 A-07 + A-20 合批，执行 step1 遵守 spec workflow 规范」；终审 §6 整改顺序第 5 位「A-07 + A-20（快照估值与公司行为，合批）」；A-20 依赖 A-07（PROGRESS §1.4.1）。
- **范围**：WS `snapshot` / `snapshot_and_stream`、REST `_snapshot` 及 `/api/snapshot`、`/api/account`、`/api/positions`；`ConnectionHub` 最新价缓存与 `market_hub` 注入；持仓聚合纳入 `corporate_action`；测试与契约文档回写（DESIGN_p054 L398-400/L427）。
- **E3 事实（HEAD `3263de3`）**：`ws_hub.snapshot` L119-153 与 `api._snapshot` L219-242 各自重建现金/持仓，`equity_estimate = cash`、`market = {}`，持仓只统计 `kind=="fill"`；`ledger.apply_corporate_action` L185-207 产生 `quantity` 增量且已持久化；`Ledger.replay` L262-295 已正确处理 CA，但 C3（pyproject L123-136）禁止 services 直接导入 `live.ledger`；`ConnectionHub` 无 latest 缓存，`orders_hub` / `market_hub` 为两个独立实例（api_worker L154-172）；行情 tick 仅 `{symbol,last,ts}`（market_gateway L63-74）。
- **E2 探针**：`%TEMP%\a07_probe\probe_a07.py`（仓库外）exit 0。BUY 100@10 → SPLIT 2:1：账本 `qty=200, cash=99000`，store 含 `corporate_action +100`；WS/API 快照 `qty=100`、`equity_estimate=99000`、`market={}`；推送 `last=12.0` 后无变化（应为 `market_value=2400, equity=101400`）；现金分红场景现金 99050 正确、数量不变；无行情持仓时 `degraded=false`（缺陷）。
- **外部取证（T1）**：Alpaca `equity = cash + long_market_value + short_market_value`；SEC Investor.gov 拆股 100→200 股；上交所《交易规则（2026 修订）》§4.3.1/§4.3.2 权益分派/转增/配股除权除息；IBKR `NetLiquidation` = 现金 + 股票/期权/债券市值。
- **产出**：[RESEARCH_a_07_a_20_snapshot_equity.md](RESEARCH_a_07_a_20_snapshot_equity.md)（§0 结论、§2 C-A07-01..08 / C-A20-01..06、§3 E2 读数、§4 F4 引用验证、§5 M-A..M-D、§6 D1-D9、§7 TA/T、§9 U/O）。推荐 M-A（共享只读投影 + latest 注入），否决 M-B/M-C/M-D。
- **门禁基线**：collect **1830**（4.11s）/ 全量 **1829 passed + 1 skipped** / mypy **168 files 0** / black **357** / lint-imports **3 kept** / `uv lock --check` exit 0（124 packages）→ 本步零代码，无读数变化。
- **复审链（Step 2）**：两轮异构复审闭环（异构基座 agent，未参与写作）——第一轮 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3：J4 断言范围表述、M-D「既有消费方」缺仓内证据、M-A 类型引用约束缺口，全部处置）；第二轮 PASS（0 P1 / 0 P2 / 0 P3，3 项 P3 全部落回，全文重扫无误改）。详见 RESEARCH §10。
- **Step 3 设计（DESIGN）**：[DESIGN_a_07_a_20_snapshot_equity.md](DESIGN_a_07_a_20_snapshot_equity.md)。裁决 D1-D9：M-A（新增 `services/account_snapshot.py` 共享纯投影 `build_account_view` + `ConnectionHub` latest 缓存）；`normalize_tick` 只接受有限正数 last、pause 前更新缓存（D6）；持仓白名单 `fill + corporate_action`（D7）；账户增量 `market_value`/`equity`/`equity_estimate`（=equity 兼容别名）/`pricing_degraded`/`missing_prices`，顶层 `degraded` 保持恢复态语义（D3/D4）；`market` 仅持仓标的 `{last,ts}`，WS 与 REST `/api/snapshot` 同含（D5）；`SnapshotDTO` 增 `market` 默认字段；DESIGN_p054 L398-400/L423/L427 口径回写留 Step 9（D9）。测试 10 例（T-A07-01..05 / T-A20-01..05），S1 预期 **8 failed / 2 passed** → S2 **8 passed / 2 failed** → S3 **10 passed**；S4 预期 collect **1840** / 全量 **1839+1** / mypy **169·0** / black **359**。
- **复审链（Step 4）**：两轮异构复审闭环——第一轮 PASS-WITH-COMMENTS（0 P1 / **1 P2** / 7 P3；P2-1：T-A20-03 断言含 `market_value=0` 与「防回归锁」矛盾，收窄为仅既有键，S1 算术修复；7 P3 含 D8「arch-check 可拦」失实改「约定 + 评审把关」+ R-11、T-A07-01/04 红态首错机理两阶段化、夹具简写说明等，全部处置）；第二轮 PASS（0 P1 / 0 P2 / 0 P3，8 项全部落回，零代码触碰复证）。详见 DESIGN §11。
- **Step 5 实施设计（IMPL）**：[IMPL_a_07_a_20_snapshot_equity.md](IMPL_a_07_a_20_snapshot_equity.md)。改动清单 C1-C7（新增 `services/account_snapshot.py` / `SnapshotDTO.market` / `ConnectionHub` latest 缓存与快照投影 / `ws_routes` 注入 / `api._snapshot` 与 `/api/snapshot` / 10 例测试 / 三处文档）；接口 I-1..I-9 均带回退点，回退顺序 api→ws_routes→ws_hub→contracts→删模块→删测试→文档；S0-S6 TDD 顺序与 S1 **8 failed / 2 passed** → S2 **8 passed / 2 failed** → S3 **10 passed**；门禁预期 collect **1840** / 全量 **1839+1** / mypy **169·0** / black **359**；派生需求 DR-1（REST `/api/snapshot` 增 `market`）/ DR-2（非法 tick 边界细化）/ DR-3（`latest_ticks` 用 `list()` 快照消除 dict 迭代竞态）显式登记。
- **复审链（Step 6）**：两轮异构复审闭环——第一轮 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3：black 引用错位改 L104-105、T-A07-03/04 S1 首错机理更正 AssertionError（计数 8/2 不变）、collect 基线核验局限如实登记（以 Step 9 正确环境实测为准）、`latest_ticks` 改 `list()` 快照 + DR-3）；第二轮 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 1 P3：PROGRESS/IMPL 链补记 DR-3，已同步）；4+1 项全部落回，零代码触碰复证。详见 IMPL §10。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_07_a_20_snapshot_equity.md](CHECKLIST_a_07_a_20_snapshot_equity.md)。DoR 9 项（R1-R8 已核，R9 Step 8 待勾）+ DoD 11 项（D1-D11，待 Step 9/10）+ C1-C7 + T 15 项（T-A07-01..05 / T-A20-01..05 / T-C1..C5）+ G1-G12 + F5-S0..S6 + DOC1-DOC7 + X1-X10，合计 **78** 项；每项含 DoR/DoD 并保持待验证，不预填通过；ADD 矩阵与 RULE-5 复审节留 Step 9/10 回填。
- **复审链（Step 8）**：四文档一致性两轮异构复审闭环（独立 agent 只读 → 落修订 → resume 同 agent 复核）。机械读数：互引 0 断链、D/C/T/U/O/DR 六组编号对齐、数字锚点与 11 组数学读数逐处一致、43 处源码锚点抽查 42 处全部精确成立。第一轮 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3：DESIGN T-A07-01 红态「S2 后转 KeyError」与 IMPL 矛盾、T-A07-03/04 首错机理未对齐、T 编号映射注缺失、`/api/account` 与 `/api/positions` 合并表述、RESEARCH L1 读数名 `equity_cost_basis` 加括注即 `LedgerSnapshot.equity`），全部处置；第二轮 resume 复核第一轮落位全过 + 新发现 5 P3 表述层（CHECKLIST 表头 IMPL 结论字面、IMPL S0 文档数 3→4、IMPL §3.5 positions 拆分、DESIGN §8 夹具对齐 IMPL `_buy(*, quantity=)`/`_latest()`、DOC2「DR 承接」改「D/T 编号映射承接」），全部处置；P1/P2 清零、10 P3 无未决；零代码触碰复证（`git diff --stat HEAD -- ':!docs'` 零输出）。详见 CHECKLIST §10。
- **Step 9 实施（TDD 红→绿 + 全量门禁，代码未提交）**：落 C1 `services/account_snapshot.py`（新增，仅 stdlib；`AccountView` 八字段 / `build_account_view` / `normalize_tick` / `LedgerEntryLike` Protocol）/ C2 `SnapshotDTO.market` 末尾默认字段 / C3 `ws_hub`（`_latest` + `latest_ticks()` 副本 + `_remember()` 在 pause 前 + `snapshot`/`snapshot_and_stream` 注入共享投影与 account 八键）/ C4 `/ws/orders` 注入 `market_hub.latest_ticks()`（None→`{}`）/ C5 `api._snapshot` 改共享投影 + `/api/snapshot` 增 `market` / C6 新测试 10 例。红绿实测：**S0** collect **1830**、工作树 4 文档 + PROGRESS、目标文件不存在 → **S1（只落 C6）8 failed / 2 passed**（T-A07-01 `TypeError: snapshot() got an unexpected keyword argument 'latest_ticks'`、T-A07-02 `KeyError: 'market_value'`、T-A07-03/04 首错 `AssertionError`（positions 100≠200/150）、T-A07-05 `AttributeError: latest_ticks`、T-A20-01/02 断言失败、T-A20-05 `ModuleNotFoundError: services.account_snapshot`；T-A20-03/04 防回归锁 passed）→ **S2（C1+C3）8 passed / 2 failed**（T-A07-03/04 路由未接线仍红）→ **S3（C2+C4+C5）10 passed**。门禁实测：全量 **1839 passed + 1 skipped**（219.67s）/ collect **1840** / mypy **169 files 0** / black **359 unchanged**（新测试文件经 `black` 格式化 1 次后复检 359）/ lint-imports **3 kept 0 broken** / `uv lock --check` exit 0（124 packages）/ `-k a05` **11** / `-k p060b` **38** / HM（`test_p054_health_metrics`）**8** / `-k golden` **25**（`tests/golden/` 零 diff）/ `NUMBA_DISABLE_JIT` 子集（reference+a01a+a01b+a01b3+a01c）**80 passed** / P-015 B1-B5 verify **28 断言 0 失败 + 1 豁免**（B4 `G2.qty max|Δ|=5.821e-11`、`I5 offset=-10000.000000` 不变）/ p053/p054 三文件 **26 passed**。G12：`git diff --stat HEAD -- ':!docs'` = 4 文件 **+63/−34**（api/contracts/ws_hub/ws_routes）+ 新增 `services/account_snapshot.py`、`tests/test_a07_a20_snapshot_equity.py`；`account_snapshot.py` 无 `live.ledger`/`live.` 导入（grep 空），C3 契约 3 kept 未弱化；`api.py` 既有 `live.ledger_store` 懒导入（L32）未变。C7 文档三处同步：CHANGELOG 一条（A-07+A-20，读数已回填）/ DESIGN_p054 L398-400（account 八键示例 + `market` 去 `tick_seq`）/ L423（同 DTO 含 `market`）/ L427（市值口径 + `reserved_cash` 只读边界）。
- **Step 10 验收定稿与提交前复审**：IMPL §5/§7 Step 9 读数回填（DOC3）；**RULE-5 提交前异构复审**（新独立 agent 只读重放，未参与写作）**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 3 P3（P3-1 PROGRESS §3.151 标题 Step 1-7→Step 1-9；P3-2 CHECKLIST §13 Step 7 旧状态残留随定稿消除；P3-3 IMPL §3.5 `create_app` L163→**L164**（L163 为 `orders_hub`），IMPL §10 历史记录保留原样不追溯改写），全部处置。重放读数 7 项门禁全部与 Step 9 入档一致（目标 10 passed / collect 1840 / black 359 / lint 3 kept / lock 0 / mypy 169·0 / **全量 1839+1 复跑 256.85s**）+ E2 探针六边界（bool/NaN last→None、NaN ts→0.0、空 symbol→None、非 Mapping→缺价降级、CA 入持仓、cash_adjust 仅现金）。CHECKLIST 定稿：§11 ADD 矩阵、§12 RULE-5 记录、§13 统计 **74/78**（余 D10/X10/DOC4/DOC5 于 CI 后 docs 提交闭环至 78/78）。
- **状态**：**批次关闭（2026-12-08）**——Step 1-10 全通过；feat 提交 `80c8b82`（13 文件，+2232/−40）推送 master，CI run `47897021854` 五 job 全绿（test 3.11 4m16s / test 3.12 5m25s / install-check 45s / lock-check 8s / arch-check 50s）；CHECKLIST 验收 78/78。

### 3.152 A-15 + A-21 + A-22 合批：manifest 指纹稳定化 / 环境补全 / 路径归一（2026-12-08，Step 1-10 完成，批次关闭）

- **触发**：用户「执行 A-15 + A-21 + A-22 合批，执行 step1 遵守 spec workflow 规范」；终审 §6 整改顺序第 6 位「A-15 + A-21 + A-22（manifest 小批）」；A-22 台账声明依赖 A-15/A-21（PROGRESS §1.4.1）。
- **范围**：`core/manifest.py` 的 `_jsonable` / `_git_info` / `_environment` / `_fingerprint` / `build_manifest`；`MANIFEST_SCHEMA_VERSION`；测试面 `tests/test_manifest.py`（环境键集）与新增专项用例；DESIGN_backtest_validation §4.4/§5.2 口径回写（Step 3/9）。不改 `DataManager.data_fingerprint()`、不改 universe `manifest.json`、不引第三方依赖。
- **E3 事实（HEAD `27302d5`）**：callable 统一折叠 `"<callable>"`（L49-50）；未知对象退 `repr` 含地址（L55-56）；`_git_info` 已算 dirty（L92-93）但 `_fingerprint` 调用只传 commit（L162）；指纹 payload 仅 `{git_commit, data.name→sha256, config}`（L119-125）；`_environment` 仅五键（L99-112）而 `pyproject.toml` L30/L33/L38 把 scipy/cvxpy/scikit-learn 列为必需依赖；`_jsonable(cfg)` 全字段入指纹含 5 个 `Path` 字段绝对路径（L37-38 / L157 / L165）；`MANIFEST_SCHEMA_VERSION="1.0"`（L29）。消费面：唯一生产方 `engine_v2` L2449-2479，唯一读值方 `web/streamlit_app/data.py` L218-224（仅展示），无 golden 存值。
- **E2 探针**：`%TEMP%\a15_probe\probe_manifest.py`（仓库外）exit 0。P1 临时 git 仓库：`dirty=true`（含未跟踪文件）与干净树**指纹相同**；P2 环境键集 `["numba","numpy","pandas","platform","python"]`，venv 实装 scipy 1.17.1 / sklearn 1.9.0 / cvxpy 1.9.1 均未记录；P3 同字节 `close.pkl` 两目录 → 指纹 `a86e…` ≠ `9387…`；P4 两不同 lambda → 指纹相同；P5 未知对象两实例 → 指纹不同（`repr` 含 `0x…` 地址）。
- **外部取证（T1，2026-12-08 实抓）**：MLflow Tracking API 自动标签仅 `source.git.commit/branch`（无 dirty）；Azure ML git 集成记 `azureml.git.dirty`（`git status --porcelain .`）；DVC `.dvc` 规范为 `md5` + 相对 `wdir` 路径（不记绝对路径）；Python `importlib.metadata.version` 标准库读取发行版版本。
- **产出**：[RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md)（§0 结论、§2 C-A15-01..05 / C-A21-01..03 / C-A22-01..07、§3 E2 P1-P5、§4 R1-R4、§5 M-A/M-B/M-C、§6 D1-D8、§7 T-A15/A21/A22/S、§8 门禁、§9 U/O）。推荐 M-A（双模式 `_jsonable` + 路径存在标记 + dirty 入 payload + 环境补三键 + schema 1.1）；否决 M-B（破坏 T-B01 off/on 语义）/ M-C（A-15/A-22 不闭环）。
- **门禁基线**：collect **1840**（3.99s）/ mypy **169 files 0** / black **359 unchanged** / lint-imports **3 kept 0 broken**（93 files / 196 deps）/ `uv lock --check` exit 0；全量读数取 A-07+A-20 收口 **1839 passed + 1 skipped**（CI run `47897021854` 全绿）——本步零代码，无读数变化。
- **复审链（Step 2）**：两轮异构复审闭环（独立 general-purpose agent，只读，未参与写作，两轮互不知晓）——第一轮 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 3 P3：P2-1 `BacktestConfig` 路径字段 5→6 漏计 `settlement_file`（config.py L530）；P3 终审确认表链接截断 A-21 行 L45-L58→L45-L59、dirty 行号 L91-93→L92-93、§4 R3 删去超出抓页证据范围的 dvc.yaml 断言），全部落回；第二轮 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 2 P3：D7① 补同行双 lambda getsource 碰撞边角 + T-A15-02 补用例；M-B 黑名单措辞改写），第 1 轮 4 项落位 **4/4** 核验通过。两轮均重放 E2 探针（布尔读数与 P1-P5 表逐项一致）并复核 collect **1840** / black **359**。详见 [RESEARCH §10](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md)。
- **Step 3 设计（DESIGN）**：[DESIGN_a_15_a_21_a_22_manifest_fingerprint.md](DESIGN_a_15_a_21_a_22_manifest_fingerprint.md)。裁决 D1-D8：M-A1（指纹内 `Path→"<path>"`，保留 None/set 语义）；payload 增 `git_dirty`；callable 仅指纹侧用说明符（`module.qualname + src/code/consts` 三段哈希），display 保持 `"<callable>"`；未知对象统一 `<unserializable:module.QualName>`；`environment` 补 `scipy/sklearn/cvxpy`（`importlib.metadata`，缺失 None）；schema **1.0→1.1**；既有测试仅改 `test_manifest_fields`（L91）。改动面 `core/manifest.py` + 1 行既有测试 + 新测试文件 9 例（T-A15-01/02/03、T-A21-01/02、T-A22-01/02/03、T-S01）；S1 预期 **8 failed / 10 passed** → S2 **18 passed** → S3 collect **1849** / 全量 **1848+1** / mypy **169·0** / black **360**；风险 R-1..R-10、未决 U-1..U-4 / O-1..O-3 已登记。
- **复审链（Step 4，DESIGN）**：两轮异构复审闭环（独立 agent 只读、互不知晓）——第一轮 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3：§4.1 frozenset 分支说明、§5 caliber 保持 display 契约行、§4.2 嵌套尖括号观感注），全部落回；第二轮 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3：caliber 证据更正（含 `price_modes` 纯 Literal dataclass，结论不变）、D7「闭包」弱化 + 残留边界补记（同行且常量亦同的双 lambda 碰撞，行为等价可接受）、§4.5 锚点 L444→L442；备注 T-A21-02 红态失败原因更正），第 1 轮 3 项落位 **3/3** 核验通过。两轮均实证 D7 三段哈希必要性（同行双 lambda co_code 逐字节相同仅 consts 可区分）与 D1 off/on 护栏保持。详见 [DESIGN §11](DESIGN_a_15_a_21_a_22_manifest_fingerprint.md)。
- **Step 5 实施方案（IMPL）**：[IMPL_a_15_a_21_a_22_manifest_fingerprint.md](IMPL_a_15_a_21_a_22_manifest_fingerprint.md)。改动清单 C1（`core/manifest.py`：`_jsonable` 双模式 + `_callable_descriptor`/`_stable_const`/`_dist_version` + 环境 8 键 + `_fingerprint` 增 `git_dirty` + schema 1.1）/ C2（`test_manifest.py` L91 一处 8 键）/ C3（新测试文件 9 例）/ C4（CHANGELOG / DESIGN_backtest_validation §4.4·§5.2·L458 / PROGRESS）；S0-S4 执行序 + S1 红态逐用例（**8 failed / 10 passed**）+ S2 预期 18 passed + 门禁目标（collect **1849** / 全量 **1848+1** / mypy **169·0** / black **360**）+ 故障处置 F-1..F-6 + 整体回退点。
- **Step 6 落码（TDD 红→绿 + 两轮异构复审闭环）**：S1 红（C2+C3 先行）**8 failed / 10 passed** 逐用例命中预期（T-A21-02 失败原因与 Step 4 备注一致）；S2 绿（C1 落 `core/manifest.py`）**18 passed**；S3 门禁——collect **1849** / 全量 **1848 passed + 1 skipped**（209.98s，exit 0）/ mypy **169 files 0** / black **360 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0。改动面：`core/manifest.py`（**+84/−16**，C1-a..f 与 IMPL §3.1 一一对应）、`tests/test_manifest.py`（L91 一处，+10/−1）、新测试文件 9 例；零越界、消费面零破坏。两轮复审：第 1 轮 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 2 P3，%TEMP% 探针实证同行双 lambda consts `472993db` vs `be6f0c04` 与 Step 4 实证逐字一致）；第 2 轮 PASS-WITH-COMMENTS（0 P1 / **2 P2** / 3 P3）。**P2-1（流程教训）**：Step 3-5 用 `replace_all` 更新 §1.4.1 时误伤 4 处历史段「Step 1-x 完成」状态行（L3742/L3753/L3819/L3869，出现「Step 1-5 完成——可进 Step 3 DESIGN」自相矛盾）→ 已逐行还原 HEAD 原值并 diff 复核收敛至计划内 3 行；**登记规则：§1.4.1 等含历史同构文本的状态行更新禁用 replace_all，必须唯一上下文定点编辑**。P2-2（§3.152 快照滞后）由本记录消除；P3 全部落回（DESIGN §8 夹具更名贯彻 + `_manifest` 签名对齐；测试文件 docstring 微差记录为可接受）。详见 [IMPL §10](IMPL_a_15_a_21_a_22_manifest_fingerprint.md)。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md)。DoR 9（四文档链 + 三轮复审闭环 + 基线/E2 入档）；DoD 10（A-15 三子项 / A-21 / A-22 / schema 1.1 / 零意外改动 / 门禁 / 回退点 / 文档同步待 Step 9）；改动验收 C1-C3 与 C4c 已验、C4a/C4b 待 Step 9；测试 12（9 新例 + T-R1 既有 9 例 + T-R2 trace_seams 护栏 + T-R3 全量）；门禁 G1-G7 全绿；红→绿 F1-F3 留证；红线 X1-X4 满足、X5（RULE-5）待 Step 10；ADD 取证矩阵 5 行全闭环。验收统计 **48/58**（10 项待 Step 8-10：DOC1-DOC4、C4a/C4b、D10、X5、Step 8 一致性复审、RULE-5）。
- **Step 8 四文档一致性复审（独立 agent，只读，闭环）**：六条主线全部闭合——编号系统跨文档无漂移、读数四处同值、状态时序互洽、落码与文档逐行命中、链接全有效、E3 基线行号回归成立。结论 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 5 P3）：P2-1 diff 统计失实（§3.152「+100/−24」→ `--numstat` 实测 **+84/−16**，系把 `--stat` 总变更 100 误读为插入数，已更正并加 `tests/test_manifest.py` +10/−1）；P3 五项（dirty 行号 L91-93→L92-93、RESEARCH 表头下游链接时滞、IMPL §4 `_jsonable` 缺下划线 + 调用点计数矛盾（基线 6 处/落码后 7 处）、DESIGN §10 O-3 补「设计阶段新增源于 D7」、DESIGN §5「现行 L167」→「基线 L167」行号口径）全部落回。详见 [CHECKLIST §10](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md)。
- **Step 9 C4 文档 + 门禁实测回填**：① **C4a** CHANGELOG 新增 `### Changed` 首条（schema 1.1、dirty 入指纹、路径归一 `"<path>"`、callable 三段说明符、unknown 稳定标记、environment 8 键、TDD 读数、门禁读数、CHECKLIST 链接）；② **C4b** [DESIGN_backtest_validation](DESIGN_backtest_validation.md) §4.4 `build_manifest` docstring 与 schema 1.1、§5.2 示例（schema/environment 8 键）、L458 确定性声明（同 dirty、路径无关、环境不入指纹 O-1）回写 + 补注；③ 门禁复测（Step 9）：collect **1849**（3.92s）/ 全量 **1848 passed + 1 skipped**（239.60s；同机无关 Anaconda pytest 进程竞争致较 Step 6 的 209.98s 变慢，读数一致）/ mypy **169 files 0** / black **360 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0；④ [CHECKLIST](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md) D10/C4a/C4b/DOC1-DOC4 勾选、G1-G7 实测回填、§13 统计 **56/58**（仅剩 X5 RULE-5 与 §12 记录，属 Step 10）。
- **Step 10 提交 + 关闭**：RULE-5 提交前异构复审（独立 agent，只读）**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 2 P3）——git 实测（numstat manifest.py **84/16**、test_manifest.py **10/1** 单 hunk、CHANGELOG 1/0、DESIGN_backtest_validation 10/6、PROGRESS 22/3）、core 语义逐行抽查、9 例 ID 一一对应且无十六进制断言、跨文档读数与语义一致性、门禁独立实测（定向 pytest **18 passed** 6.04s / mypy **169 files 0** / black **360** / lint-imports **3 kept** / `uv lock --check` exit 0；全量/collect 未重跑守红线）全部命中声明。处置：**P2-1** CHECKLIST §13 分区行时点混杂（Step 7 快照与合计 56/2 不闭合，分区实加 49≠56）→ 已统一刷新定稿 **58/58**；**P3-1** `_jsonable` 指纹侧 set→list 不排序（PYTHONHASHSEED 敏感；当前 config 无 set 字段，实测零影响）→ 登记 CHECKLIST §9 U-5；**P3-2** collect/全量未独立重放 → CI 终验闭环。CHECKLIST §12 回填 + X5 勾选 + 头部状态更新。**feat 提交 `82bf5ab`**（10 files，+1614/−26；代码 + 四批次 docs + CHANGELOG + DESIGN_backtest_validation + PROGRESS 同提交）推送 `27302d5..82bf5ab`；**CI run `48002285215` 五 job 全绿**（test 3.11 4m18s / test 3.12 6m10s / install-check 1m5s / lock-check 8s / arch-check 50s）；§1.4.1 A-15/A-21/A-22 翻 done + 本节标题 Step 1-10（本 docs 关闭提交）。**批次关闭（2026-12-08）**。

### 3.153 A-08 + A-09 + A-12 合批：服务层静默降级（2026-12-08，Step 1-10 完成，批次关闭）

- **触发**：用户「分析下一步任务」→ AskUserQuestion 选定「A-08 + A-09 + A-12（推荐）」→「执行 step1」。批次主题：静默降级三连（丢单不报 / pause 空操作 / 健康检查说谎）。
- **范围**：`services/ws_hub.py`（订单广播 gap 可见性与丢弃计数）、`services/api.py`（broadcast-pause 无 publisher 生效语义与响应诚实性）、`services/api_worker.py`（`_fresh` 非时间戳负载 fail-closed + 计数）；不改行情丢旧/合并语义、不改 `resume_last_seq` 回显与 stale_snapshot、不改鉴权、不改 `_parse_snapshot`/`_parse_unsent`。
- **E3 事实（HEAD `0f8774c`）**：`broadcast_orders` 满队列未超时 `continue`（新事件不入队、`last_seq` 不推进、零信号；ws_hub L78-L90）；`ErrorCode.QUEUE_OVERFLOW`（contracts L13）与 `Metrics.ws_slow_consumers`（metrics L40-L42）声明后全仓零使用/零自增；DESIGN_p054 D13 明文「绝不静默丢」（L508）；`app.state.paused` 只写不读（api L345/L362，全仓零读取点），跨进程生效仅靠 `publisher`（api L346-L348）→ `admin_subscriber`（ws_routes L158-L162）；`_fresh` 解析失败 `return True`（api_worker L100-L103），readiness 返回体 5 键无解析计数；三类生产心跳写者均写 `<ts>:<int>`（trading_worker L360-L374 / outbox_relay L173 / market_gateway L93-L97），`write_heartbeat()` helper 零调用；DESIGN_a_02 §1.2 明示 A-12 非其范围；DESIGN_p055 L224（F-D5）已记录同缺陷但只修写者。
- **E2 探针**：`%TEMP%\a08_probe\probe_degradation.py`（仓库外，只读，exit 0，8/8 OK）——P1a 宽限期内丢事件（`delivered=0 queue_seq=[1,2] last_seq=2`）；P1b 无 gap 帧/无 dropped 计数；P1c 追平后 1,2→4 永久缺口且无提示；P1d 仅超时后 close 1013；P2 无 publisher 时 200 但 `market_hub.paused=False` 且行情推送=1；P3a `"ok"`/`"not-a-timestamp"` 均判 fresh；P3b 无解析失败计数；P3c 数字 ts 语义正常（对照）。
- **外部取证（T1，2026-12-08 实抓）**：IANA WebSocket Close Code `1013 Try Again Later`；WHATWG HTML §9.2.4 `Last-Event-ID`（重连补发缺失事件的标准模式）；Kubernetes readiness（失败即摘流量，健康判定须 fail-closed）；MDN 200 OK（POST 200 = 动作已成功）；Redis SET（EX/PX 可选，无 TTL 即永久存在 → 「以 TTL 存在为准」假设不成立）。
- **产出**：[RESEARCH_a_08_a_09_a_12_silent_degradation.md](RESEARCH_a_08_a_09_a_12_silent_degradation.md)（§0 结论、§2 C-A08-01..06 / C-A09-01..04 / C-A12-01..05、§3 E2 P1a-d/P2/P3a-c、§4 R1-R5、§5 M-A08/M-A09/M-A12 三选一、§6 D1-D7、§7 T- 预留 12 例、§8 门禁预估、§9 U/O）。推荐 M-A08-A（gap 帧在下一个可写时机补发 + `dropped_total`，保留 ≤5s 宽限与 1013）/ M-A09-A（无 publisher 本地 `set_paused` + 响应 `effective` 增量，publish 载荷形状不变）/ M-A12-A（解析失败判 stale + `heartbeat_parse_errors` 仅 >0 曝光）；否决 M-A08-B（破坏 D13 宽限）/ M-A09-B（禁用合法嵌入式部署）/ M-A12-B/C（核心缺陷不闭环或保留错误假设）。
- **复审链（Step 2）**：两轮异构复审闭环（独立 agent 只读，第 2 轮为同 agent 落位核验）——第 1 轮 **PASS-WITH-COMMENTS**（**1 P1** / 0 P2 / 7 P3：**P1-1** §5.1「gap 帧被 snapshot_and_stream 自然淘汰」与代码语义相反——实为不进 pending 但保留在 orders_q 由 _pump 常规下发，且与 §2.4 自相矛盾、T-A08-05 前提不可构造（真实重连新 conn 空队列 + 旧 conn 注销，gap 区间不跨连接存续）；P3 七项：台账时点漂移 / gap 与 last_seq 关系 / 两个入队子变体风险 / gap 生命周期 / §8 缺子集读数 / 计数可见性局限 / D5 两方向分析），全部落回（§5.1 约束重写 + T-A08-05 重写 + D1/D5 建议更新 + §8 补录）；第 2 轮 9 项落位核验 + 交叉检查 **PASS**（0 P1/0 P2/0 P3，无新矛盾）。第 1 轮重放 E2 探针 **8/8** 一致、定向 pytest 5 文件 **55 passed + 1 skipped**、外部取证抽查 R1（IANA 1013）/ R3（K8s readiness L234 逐字）命中。详见 [RESEARCH §10](RESEARCH_a_08_a_09_a_12_silent_degradation.md)。
- **门禁基线（Step 1 实测）**：collect **1849**（6.08s）/ mypy **169 files 0** / black **360 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0；本批相关子集 `test_p054_ws_protocol + test_p060b_ws_api + test_p055_runtime + test_a02_thread_resilience` = **43 passed + 1 skipped**（2.17s）；全量读数取上批 CI run `48002285215` **1848 passed + 1 skipped**（本步零代码）。
- **Step 3 设计（DESIGN）**：[DESIGN_a_08_a_09_a_12_silent_degradation.md](DESIGN_a_08_a_09_a_12_silent_degradation.md)。裁决 D1-D7：**D1** 新增非致命帧 `{"type":"gap","from_seq","to_seq"}`（连接级待发区间，连续/多次丢弃合并，下一个可写时机先于 delta 补发；gap 不推进 `last_seq`；不采用 error 帧承载因 error=致命语义）；**D2** 丢弃计数落 `ConnectionHub.dropped_orders`（零构造签名破坏；/metrics 曝光延后 O-5）；**D3** 超时 `close(1013)` + `slow_consumer` 语义逐字节保持；**D4** 无 publisher 且 market_hub 非空 → 本地 `set_paused` + 响应 `effective: published|local|none`；**D5** 有 publisher 时 publish 载荷不变（f4 精确断言）并同时本地同步（幂等，补订阅重建窗口）；**D6** `_fresh` 解析失败改 `False`（fail-closed），数字 ts 口径不变；**D7** reader 增 `heartbeat_parse_errors`（异常分支返回当前累计值、不清零），readiness body 仅 >0 输出 + warning 日志。落码清单 I-1..I-9（ws_hub 3 处 / api 4 处 / api_worker 2 处，零新增文件、`ws_routes` 零改动）；对外契约变更 6 项（gap 帧 / `effective` / `heartbeat_parse_errors` / 两处行为变更 / `dropped_orders` 属性）；测试设计 **14 例**（T-A08-01..06、T-A09-01..03、T-A12-01..05）+ 4 回归（T-R1..4）；风险 R-1..R-6；回退点 I-1..I-3 + 整体 `git checkout 0f8774c -- services/`；未决承接 U-1..U-4 全部定稿、O-1..O-6（新增 O-4 queue_overflow 预留 / O-5 metrics 曝光 / O-6 日志限流）。目标门禁：collect **1863**（+14）/ 全量 **1862+1** / mypy **169·0** / black **361** / lint 3 / lock 0。
- **复审链（Step 4）**：第 1 轮独立 agent 只读复审 **FAIL**（**2 P1** / 5 P2 / 6 P3；定向 pytest 4 文件 39 passed 全绿）——**P1-1** 测试计数链（§6 实为 13 例但全文按 12 例推导门禁）→ 统一 14 例并重算 collect **1863** / 全量 **1862+1**；**P1-2** INV-A08-4 上界不完备（`slow_since` 不复位 + 超时判定仅在满队列分支 → gap+delta 与 error 帧叠加 **max+2 可达**）→ INV-A08-4/R-2 更正；P2-1 I-5 行号更正、P2-2 `_fresh` 增 key 形参（日志含 key）、P2-3 Redis 异常分支不清零返回累计值、P2-4 INV-A08-2 显式 seq 单调前提 + min/max 防御合并、P2-5 T-A09-01 补 register + 前后对照防空断言；P3-1/4/5/6 采纳（补 T-A12-05、isinstance 守卫、文档同步清单行、RESEARCH 命名同步），P3-2/3 登记 Step 5 细化。第 2 轮落位核验 **PASS-WITH-COMMENTS**（13/13 落位无新矛盾；0 P1/0 P2/2 P3 连带项：P3-A PROGRESS D7 半句同步、P3-B 伪代码 snapshot_key 定义行补齐——均已即时处置）。详见 [DESIGN §11](DESIGN_a_08_a_09_a_12_silent_degradation.md)。
- **Step 5 实施方案（IMPL）**：[IMPL_a_08_a_09_a_12_silent_degradation.md](IMPL_a_08_a_09_a_12_silent_degradation.md)。改动清单 C1（`services/ws_hub.py`：`ConnectionState` +gap 双字段 / hub +`dropped_orders` / `broadcast_orders` 记计数+区间+min/max 防御+D1 gap 前置）/ C2（`services/api.py`：pause 三路径 + `effective` / `_readiness_body` 与 `evaluate_readiness` +`parse_errors` / `health_ready` isinstance 透传）/ C3（`services/api_worker.py`：`import logging`+`_log` / `_fresh(raw,key)` fail-closed+计数+warning / reader +`heartbeat_parse_errors` 异常分支不清零）/ C4（新测试文件 **14 例**：T-A08-01..06、T-A09-01..03、T-A12-01..05）/ C5（CHANGELOG + DESIGN_p054 §3.6/L422/D13 + PROGRESS，Step 9）；S0-S4 执行序 + S1 红态 **12 failed / 2 passed**（T-A08-04 与 T-A12-02 为防回归锁基线即绿）+ S2 预期 **14 passed** + 门禁目标（collect **1863** / 全量 **1862+1** / mypy **169·0** / black **361**）+ 故障处置 F-1..F-7 + 整体回退点。P3-2（warning caplog 断言）与 P3-3（gap 帧 WS 端到端）登记 Step 6 可选补。
- **Step 6 落码（TDD 红→绿 + 两轮异构复审闭环）**：S1 红（仅 C4 测试文件）**12 failed / 2 passed** 逐用例命中 IMPL §5 预期（T-A08-04 超时语义与 T-A12-02 数字 ts 为防回归锁基线即绿）；S2 绿（C1+C2+C3 落码）**14 passed**；S3 门禁——collect **1863**（4.28s）/ 全量 **1862 passed + 1 skipped**（274.11s，exit 0）/ mypy **169 files 0** / black **361 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0 / 本批定向 **14 passed** / 回归子集（ws_protocol+p055_ws+p060b_ws_api+api_auth+p055_runtime+a02）**60 passed + 1 skipped**——G1-G8 全绿与目标精确一致。改动面：`services/api.py`（**+23/−3**）/ `services/api_worker.py`（**+13/−4**）/ `services/ws_hub.py`（**+13/−0**）/ 新测试文件 `tests/test_a08_a09_a12_silent_degradation.py`（14 例，未跟踪）；零越界（ws_routes/contracts/metrics/config 零改动）。两轮复审：第 1 轮 **PASS**（0 P1 / 0 P2 / 3 P3：INV-A08-1..7 七条不变式逐条核验通过、isinstance bool 边缘与 IMPL 夹具命名微偏差均记录级、caplog 断言维持可选）；第 2 轮 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 1 P3：IMPL 用例表两处旧替身命名残留已即时同步 `_SnapshotStore`/`_RecordingBus`；六项新视角盲区扫描全 ✅）。详见 [IMPL §10](IMPL_a_08_a_09_a_12_silent_degradation.md)。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_08_a_09_a_12_silent_degradation.md](CHECKLIST_a_08_a_09_a_12_silent_degradation.md)。DoR 9（四文档链 + 三轮复审闭环 + 基线/E2 入档）；DoD 10（A-08 三子项 / A-09 两子项 / A-12 两子项 / 门禁 / 回退点 / 文档同步待 Step 9）；改动验收 C1a-C4 已验（C5 待 Step 9）；测试 18（14 新例 + T-R1..4 回归）；门禁 G1-G8 全绿实测回填；红→绿 F1-F3 留证；红线 X1-X4 满足、X5（行为变更明示待 Step 9）/X6（RULE-5 待 Step 10）；ADD 取证矩阵 3 行全闭环。验收统计 **61/71**（10 项待 Step 8-10：D10/C5/DOC1-DOC4/X5/§10/X6/§12）。
- **Step 8 一致性复审（四文档，两轮闭环）**：第 1 轮独立 agent 只读 **PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 5 P3；六主线：①编号系统 ✅ ②读数同值 ✅ ③状态时序 ⚠️ ④落码抽查 ✅ ⑤链接锚点 ⚠️ ⑥E3 回归 9/9 ✅）——**P2-1** IMPL §2.1 pyproject 锚点 L150→L10（实测 L10=`requires-python`，L150 为 mypy `python_version`，数值巧合）；**P2-2** 本节标题进度时滞→即时改「Step 1-8」（Step 10 DOC3 定稿关闭态）；**P3-1** IMPL `evaluate_readiness` 调用面补全（api 2 + a02 9 + p054_health 3 = 14 处既有调用，§4 兼容性行同步）；**P3-2** C5 PROGRESS 部分时点拆注 Step 9/10（IMPL C5 行 + CHECKLIST C5，DOC3=Step 10）；**P3-3** IMPL §3.4 `_reader` 夹具示意对齐落码（CHECKLIST C4「夹具一致」随之成立）；**P3-4** DESIGN §9 回退序号 R-I1..R-I3 与 IMPL §4 对齐；**P3-5** R/F/D 前缀跨文档重叠登记惯例不改。第 2 轮落位核验 **PASS**（7/7 落位 + 3/3 交叉检查，无新矛盾）。[CHECKLIST §10](CHECKLIST_a_08_a_09_a_12_silent_degradation.md) 回填，验收 61→**62/71**（剩 9 项属 Step 9-10）。
- **Step 9 文档同步（C5 / DOC1-DOC2 / X5）**：`CHANGELOG.md` 增一条「A-08 + A-09 + A-12 服务层静默降级三连（行为变更 + WS 协议增量）」（gap 帧协议 + `dropped_orders` / `effective` / `heartbeat_parse_errors` 增量 + 两处行为变更 + 红绿 12F2P→14P + 门禁读数 + CHECKLIST 链接）；`DESIGN_p054_service_layer.md` 四处**原位回写、零行号漂移**（历史批次锚点 L398-L430 / L460-475 全部保持有效）——§3.6 语义行（L412）补 `{"type":"gap","from_seq":int,"to_seq":int}` 帧契约（连接内 FIFO / 连续丢弃合并 / 不推进 `last_seq` / 未知帧类型忽略）、§3.7 readiness 行（L422）补「心跳值须为数字时间戳 + 非时间戳判 stale（fail-closed）+ `heartbeat_parse_errors` 仅 >0 曝光」、§3.7 broadcast-pause 行（L430）补 `effective: published|local|none` 三态语义、D13（L508）修订为「宽限期内丢弃按连接合并 gap 区间 + 恢复可写先补 gap 帧 + `dropped_orders` 累计，绝不静默丢」。CHECKLIST DOC1/DOC2/X5 勾选，验收 62→**65/71**（剩 D10/C5/DOC3/DOC4/X6/§12 属 Step 10）。
- **Step 10 提交与关闭（RULE-5 + feat + CI + docs 关闭）**：RULE-5 提交前异构复审（独立 agent 只读）**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3，可提交；门禁 7 条实测命中——本批 14 passed / collect 1863 / mypy 169·0 / black 361 / lint 3 kept / lock 0 / 回归子集 7 文件 68 passed + 1 skipped；D1-D7 契约逐条成立 + INV-A08-4 max+2 独立复算 + 基线超时分支逐字节一致；工作树恰 6M+5??、无敏感信息/残留物）——P3-1 回填先于提交（已执行）、P3-2 不采纳（§1.4.1 翻 done 属本提交动作，feat 树中不含）、P3-3 命令形态登记备查（lint-imports 用控制台脚本 / mypy 子串需 `--explicit-package-bases`）。CHECKLIST §12 回填 + X6 勾选（67/71）→ feat 提交 **`bedda40`**（11 files +1626/−14，含生产 3 文件 +49/−7 + 新测试 14 例 + 四文档 + CHANGELOG + DESIGN_p054 四处原位回写 + PROGRESS §3.153）→ CI run **`48031860247`** 五 job 全绿（test 3.11 4m31s / test 3.12 6m12s / install-check 45s / lock-check 8s / arch-check 44s）→ docs 关闭提交（本提交）：§1.4.1 三行翻 done + §3.153 批次关闭 + CHECKLIST D10/C5/DOC3/DOC4 勾选定稿 **71/71**。
- **下一步**：批次已关闭；剩余 P2 残差 A-10 + A-11（与 P3 配置组 A-14+A-18+A-19）待用户选定下一批次。

### 3.154 A-10 + A-11 合批：启动凭据 fail-fast / 账本锁 stale 恢复（2026-12-08，**批次关闭**）

- **触发**：用户「执行分析下一批次，先处理 P2 残差 A-10 和 A-11」→「执行 step1」。批次主题：服务部署卫生（公开默认凭据 / 崩溃后锁残留）。
- **范围**：`services/api.py`（`create_app(settings=None)` 默认凭据语义 + 显式 opt-in）、`services/config.py`（校验器与文档口径，预计零代码）、`live/ledger_store.py`（写者 `.lock` stale 恢复机制）；不改 `KeySet`/`_auth`/角色模型、不改 WAL/`synchronous=FULL`/读者 `mode=ro`+`_preflight`、不改 `.lock` 文件名与位置、`P054_WORKERS=1` 不变、零新增第三方依赖。
- **E3 事实（HEAD `b0cdfbd`）**：`create_app(*, settings: ServiceSettings | None = None, ...)`（api L136-L147）；`settings is None` 时安装公开 17 位常量 `reader-key-000000`/`admin-key-0000000`（api L177-L192）；`ServiceSettings.api_key` 必填 + `_key_length` ≥16 位仅约束显式 settings（config L62-L67/L86-L91）；生产入口 `api_worker.main` 强制 `from_env()`（缺 `P054_API_KEY` → `ValidationError`）+ TLS 缺失 `SystemExit`（api_worker L158-L193）；全仓无模块级 app / 无 `services.api:app` 启动串（grep 0）；依赖 `settings=None` 的测试 5 处/2 文件（test_a07_a20 L99、test_a08 L182/L194/L202/L256）。A-11：写者锁 `os.open(O_CREAT|O_EXCL|O_WRONLY)` 且零写入（ledger_store L179，E2 实测 size=0）；`close()` 关连接→关 fd→`unlink`（L484-L494）；读者不拿锁（L171-L176/L191-L222 `_preflight`）；正常关停删锁链 `trading_worker.shutdown → gateway.shutdown → store.close`（gateway L185-L189）；既有护栏 T4 ⑤ 第二实例 `OSError`、T4 ⑥ close 后重开（test_p053 L84-L107）；全 `live/` 无 stale 检测（grep 0）；写者构造点 trading_worker L240 + scripts/p055_bench_e2e L145。
- **E2 探针**：`%TEMP%\a10_a11_probe\probe.py`（仓库外，只读，exit 0，**9/9 OK**）——P1a 零参 `create_app()` 安装公开 17 位键；P1b 公开 reader 键 `ws-ticket=200`/`snapshot=200`、公开 admin 键 `pause=200`、无键 401、reader 越权 admin 403；P1c `"short"` → `ValidationError` 而 17 位默认值 accepted（校验器被绕过）；P1d 零参工厂签名可达（uvicorn `--factory` 形态）；P2a 锁文件 `size=0`；P2b 子进程 `os._exit(0)` 后重启 `FileExistsError: [Errno 17]`；P2c 读者不受 stale 锁影响；P2d 手工删锁可重开 + close 删锁；P2e 正常关停删锁。
- **外部取证（T1，2026-12-08 实抓）**：man7 open(2) `O_EXCL`+`O_CREAT` → `EEXIST`，NFS 仅 NFSv3+ 且否则含竞态；man7 flock(2) 锁在全部 fd 关闭（进程终止）时释放；Python `msvcrt.locking` `LK_NBLCK` 拿不到锁即 `OSError`、锁定区可超出 EOF；Python `os.kill` Windows 上非 CTRL_C/CTRL_BREAK 的 sig 直接 `TerminateProcess`（**`os.kill(pid,0)` 不可作存活探测**）；uvicorn `--factory` 将 APP 视为 `() -> ASGI app`；CWE-798 硬编码凭据；Microsoft LockFileEx 进程终止/句柄关闭时由 OS 解锁。
- **产出**：[RESEARCH_a_10_a_11_startup_and_lock.md](RESEARCH_a_10_a_11_startup_and_lock.md)（§0 结论、§2 C-A10-01..07 / C-A11-01..06、§3 E2 P1a-d/P2a-e、§4 R1-R7、§5 M-A10-A/B/C/D 与 M-A11-A/B/C/D 取舍、§6 D1-D6、§7 T-A10-01..05 / T-A11-01..06 共 11 例、§8 门禁预估 collect **1874±1**、§9 U-1..U-3/O-1..O-5）。推荐 **M-A10-A**（`settings=None` 默认 `RuntimeError` fail-fast + 显式 `allow_insecure_defaults=True` 仅测试/本地）与 **M-A11-B**（OS 级非阻塞独占锁替代「文件存在」判定：POSIX `fcntl.flock(LOCK_EX|LOCK_NB)` / Windows `msvcrt.locking(LK_NBLCK,1)`；崩溃即自愈、保留第二实例 `OSError` 语义）；否决 M-A10-D（随机默认键）、M-A11-C（仅错误提示）、M-A11-D（SQLite 行锁），M-A11-A（PID+启动时间接管）降为备选（Windows `os.kill` 不可用 + PID 复用）。
- **复审链（Step 2）**：两轮异构复审闭环（独立 agent 只读）——第 1 轮 **FAIL**（**1 P1** / 3 P2 / 6 P3）：**P1-1** C-A10-07 漏计 `test_p060b_ws_api.py L58-59` 的 `settings=None` 调用（实为 6 处/3 文件，若按 5 处执行 Step 5 CI 必挂）→ C-A10-07 + §0.3/§0.6/§2.3/§5.1 五处连带修正；P2-1 R4 补 `sig=0==CTRL_C_EVENT` 引文精确性注 + oskill_probe 实证（死 PID `kill(pid,0)` 静默成功——结论不变、论证更稳）；P2-2 T-A11-01 补 Windows OS 解锁时机护栏（R7）+ O-6；P2-3 §7 表注补防回归锁来源四分法；P3×6 全落回（grep 限 `*.py` / msvcrt `seek(0)` 三细节与两项实证〔第二 fd `OSError errno=13`、0 字节锁超 EOF OK——**M-A11-B 核心前提实证成立**〕/ 探针临时目录登记 / §8 collect 增量 9±1 / R2 锚点 ±3 / O-7 docs 伪代码同步）。第 2 轮落位核验：第 1 次发现 2 处「5 处」残留（§0.6/§5.1 M-A10-B）→ 即时修正 → 机械判据 `grep "5 处"` = 0 → **PASS**（0/0/0）。详见 [RESEARCH §10](RESEARCH_a_10_a_11_startup_and_lock.md)。
- **Step 3 设计（DESIGN）**：[DESIGN_a_10_a_11_startup_and_lock.md](DESIGN_a_10_a_11_startup_and_lock.md)。裁决 D1-D6：**D1** A-10 取 M-A10-A（fail-fast + 显式 opt-in）；**D2** `allow_insecure_defaults: bool = False` + `RuntimeError` + 三要素消息（`ServiceSettings`/`P054_API_KEY`/`allow_insecure_defaults`），guard 置于函数体首条；**D3** A-11 取 M-A11-B（OS 级非阻塞排他锁：POSIX `fcntl.flock(LOCK_EX|LOCK_NB)` / Windows `msvcrt.locking(LK_NBLCK,1)`，`os.open(O_CREAT|O_RDWR)`，`__init__` 调 `_acquire_lock`）；**D4** `close()` 释放锁但**保留** `.lock` 文件（避免 unlink/重建竞态）；**D5** 锁冲突保持 `OSError` 不包装（T4⑤ 兼容）；**D6** 旧 0 字节残留锁天然兼容，滚动升级「先停旧写者」为部署前提（R-1）。落码 I-1..I-7（api.py 2 处 / ledger_store.py 4 处，docstring 补注）；契约变更 5 项（签名参数 / 锁机制 / 锁文件生命周期 / 旧残留兼容 / 异常类型不变）；测试 **11 例**（T-A10-01..05、T-A11-01..06，S1 红态预测 **5 红/6 绿**）+ 回归 T-R1..T-R4；风险 R-1..R-6（滚动升级双写者 / NFS / Windows 解锁时延 / CI 平台盲区 / 调用面 / 运维误读）；回退 R-I1..R-I3 + 整体 `git checkout b0cdfbd -- services/api.py live/ledger_store.py tests/`。目标门禁：collect **1874**（+11）/ 全量 **1873+1** / mypy **169·0** / black **362** / lint 3 / lock 0。
- **复审链（Step 4）**：第 1 轮独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 2 P3，复审员判定无需第 2 轮）——**S1 红态预测 11/11 实证成立**（实测 10 探针 + 引证 1；附加 I-5-lock-sim 5 步全 OK：同进程第二 fd `msvcrt.locking` → `OSError errno=13` 互斥、close 即释放锁、`.lock` 保留后可再加锁——D3/D4/D6 落码语义实证）；**P2-1** O-7 锚点更正为 IMPL_a_08 **L311·L317·L396·L397**（补 L396/F-4，口径含省略 settings 的调用；上游 RESEARCH §9 O-7 同步）；**P3-1** I-6 补显式 unlock 省略取舍注（close 即释放，R2/R7）；**P3-2** R-4 补「仓内 live/ 层首例平台分支，IMPL 后实测 mypy/black」。锚点抽查 20 处全命中（含 C4 八处主锚点实读吻合）；关键补充验证：全 tests grep `.lock`/`_lock_path`/`_lock_fd`/`unlink` = 0 → I-6 行为变更不破坏任何既有测试断言。详见 [DESIGN §11](DESIGN_a_10_a_11_startup_and_lock.md)。
- **Step 5 实施方案（IMPL）**：[IMPL_a_10_a_11_startup_and_lock.md](IMPL_a_10_a_11_startup_and_lock.md)。§1 C1-C4；§2 技术栈（含平台模块 mypy 双平台实测）/ 文件结构 / 调用面与护栏；§3.1 api.py 落码（I-1 签名 + I-2 首条 guard 完整代码）；§3.2 ledger_store.py 落码（I-4 `__init__` 改调 `_acquire_lock` / I-8 `import importlib` / I-5 OS 锁方法完整代码 / I-6 `close()` 释放锁保留文件 / I-7 docstring）；§3.3 既有测试改造表（6 处/3 文件）；§3.4 新测试文件 **11 例完整源码**（含 `_CRASH_CHILD` 崩溃子进程、Windows `_open_with_retry` 5×0.1s、`_seeded_settings`）；§3.5 C4 文档同步表；§4 接口与回退点；§5 执行序 S0-S4 + S1 红态逐用例（**5 红/6 绿**）；§6 F-1..F-8 故障处置；§7 回归 T-R1..T-R4；§8 目标门禁 collect **1874** / 全量 1873+1 / mypy **169·0** / black **362** / lint 3 kept / lock 0 / 本批 11 passed。
- **Step 5 实测发现（平台垫片）**：直接 `import msvcrt` / `import fcntl` 会使 mypy 在 **win32 与 `--platform linux` 双平台各报 `attr-defined`**（win32：`fcntl.LOCK_EX/LOCK_NB` 2-3 错；linux：`msvcrt.locking/LK_NBLCK` 2 错）→ 改用 `importlib.import_module("msvcrt"|"fcntl")` 平台垫片（返回 `Any`、零 `type: ignore`）；仓外探针 `%TEMP%\lockprobe\probe_mod.py` 双平台 mypy 均 `Success` + 运行时 `acquired_fd 3 / closed_ok`。已回写 DESIGN：新增 **I-8** + §3.3 落码位置清单 + §11 变更记录（C2 行数估算 **+25/−3**）。
- **落码 TDD（红→绿，S0-S4；执行于"Step 6"时点，规范归属 Step 9——订正见下条）**：S0 基线复核（collect 1863 / mypy 169·0 / black 361 / lint 3 kept / lock 0，HEAD `b0cdfbd`）；S1 仅新增 `tests/test_a10_a11_startup_and_lock.py`（11 例）→ 红态 **5 failed / 6 passed** 与 DESIGN §6 预测精确一致（A10-01 DID NOT RAISE / A10-02 TypeError unexpected kwarg / A11-01·05 `FileExistsError [Errno 17]` / A11-06 `lock.exists=False`；回归锁 6 例绿）；S2 落 C1（api.py I-1/I-2，+6）+ C2（ledger_store.py I-4/I-5/I-6/I-7/I-8，+25/−7）→ 本批 **11 passed**；S3 改 C3a 6 处（test_a07_a20 L98-L101 / test_a08 L182-L191·L199·L207-L214·L262-L267 / test_p060b L58-L66）+ black 6 files unchanged → **41 passed**；S4 门禁 **G1-G8 全绿**：collect **1874** / 全量 **1873 passed + 1 skipped**（470s）/ mypy CI 串 **169·0**（win32）+ `--platform linux` live+services **34 files 0**（fcntl 分支模拟实证）/ black **362** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0 / 回归子集 T-R1..T-R4 **56 passed**。静态复核：ledger_store `grep O_EXCL` = 0；全 tests `create_app(` 21 处中仅 6 处 opt-in 用 `settings=None`，其余显式 settings（F-3/F-7 关闭）。
- **复审链（落码后代码复审，Step 9 证据；执行时误标 Step 6——订正见下条）**：第 1 轮独立 agent 只读复审 **PASS**（0 P1 / 0 P2 / 3 P3，复审员判定**无需第 2 轮**）——guard 为函数体首条语句（api L149-L153）、keys 公开键分支逐字未动、`allow_insecure_defaults=True` 全仓仅 4 个测试文件、api_worker 显式 settings、I-5 失败路径无 fd 泄漏、`0o644` Windows 无害、`_CRASH_CHILD` 传递依赖纯 stdlib 可导入、IMPL 锚点抽查全命中。P3-1 PROGRESS §1.4.1 状态行滞后（Step 9 C4 统一）/ P3-2 os.lseek 防御性冗余（保留）/ P3-3 inspect.getsource 文本断言守护面局限（登记）。详见 [IMPL §10](IMPL_a_10_a_11_startup_and_lock.md)。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_10_a_11_startup_and_lock.md](CHECKLIST_a_10_a_11_startup_and_lock.md)。10 区块 **70 条**：§1 DoR 9（四文档链 / RESEARCH 两轮 / DESIGN 一轮 / Step 6 复审 / U-O 承接 / 基线+探针 / 改动面 / 命名 / 红绿证据）、§2 DoD 10（A-10 四条 / A-11 四条 / 门禁 / 文档同步）、§3 改动验收 11（C1a-C1c / C2a-C2e 含**实际行号** api L139·L149-L153 / ledger_store L3·L9·L180·L190-L208·L505-L512 / C3a-C3b / C4）、§4 测试 15（11 例 + T-R1..T-R4）、§5 门禁 G1-G8（实测读数）、§6 红→绿 F1-F4、§7 文档同步 DOC1-DOC5（Step 9/10）、§8 红线 X1-X6、§9 未决 U/O + Step 6 P3×3、§10 Step 8 占位、§11 ADD 矩阵（A-10/A-11 根因→落码→测试→门禁）、§12 RULE-5 占位、§13 统计。创建时 **59/70 已验收**，剩余 11 项属 Step 8/9/10（一致性复审 / 文档同步 / RULE-5）。
- **Step 8 四文档一致性复审**：第 1 轮独立 agent 只读 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / **2 P3**）——六主线核查：①编号系统连续无漂移（三套 R 编号语境可辨）②读数五文档+PROGRESS 同值 ③状态时序一致无超前记载 ④落码抽查逐行命中 ⑤链接锚点 22 处全命中 ⑥E3 事实回归 ≥10 条成立。**P2-1** ledger_store 实测 numstat **+25/−7**（CHECKLIST R7 与本台账 Step 6 误记 +26/−6，拆分笔误）→ 两处修正；**P3-1** DESIGN/IMPL 估算回写实测（api **+6/−0**、ledger **+25/−7**、I-2 guard **5 行**）；**P3-2** 行号微差修正（`_acquire_lock` L190-L208、test_p060b L58-L66）。第 2 轮机械判据落位核验 **PASS**（`grep` 六判据全清零）。CHECKLIST §10/§13 已回填（59→**60/70**），DESIGN §11 追加变更痕。详见 [CHECKLIST §10](CHECKLIST_a_10_a_11_startup_and_lock.md)。
- **Step 9 文档同步（C4 / DOC1-DOC4）**：**DOC1** [CHANGELOG.md](../CHANGELOG.md) `[Unreleased]`→`### Changed` 首条新增 A-10+A-11 条目（+1/−0：fail-fast + opt-in / OS 排他锁 + 保留 `.lock` + 崩溃自愈 / 两处行为变更 + 部署前提 + 门禁读数 + CHECKLIST 链接）；**DOC2** [DESIGN_p053](DESIGN_p053_trading_gateway.md) 四处**原位回写零行号漂移**（numstat 4/4）：L27 U-P053-6、L332 `__init__` 注释、L351 `.lock` 连接参数（`RuntimeError("ledger already open")` → 实际 `OSError`）、L542 D6 行；**DOC3** [IMPL_p053](IMPL_p053_trading_gateway.md) L84 C-12 生命周期（1/1：删「O_EXCL 残留阻断…运维手工删锁」→「内核释放、崩溃自愈、保留文件」）；**DOC4** [IMPL_p054](IMPL_p054_service_layer.md) L404 `create_app` 签名口径（1/1：`settings=None` 缺省 fail-fast + opt-in）。残留核验：`grep O_EXCL|ledger already open|运维手工删锁|os.unlink(lock_path)` 在四文件 = **0**；`create_app(settings=None)` 在 IMPL_p054 = **0**。CHECKLIST §7 DOC1-DOC4 + X5 勾选，**65/70**。（步次归属订正见下条：DOC 同步属 Step 10 验收项，本批于 Step 9 时点提前执行）
- **步次误标订正（2026-12-08，用户指正）**：复盘确认本批把 **Step 6（实施文档 review）误标为「落码 TDD」**、把「文档同步」误标为 Step 9——规范本体 SPEC_PROCESS.md（F:\Spec_Workflow，仓外权威源）十步图：Step 6 = 实施 review（依赖版本 / stdlib 下限 / 签名可实现 / 无虚构 / 兼容性 / 低效排除 + v1.8.0 外部复用七条），**Step 9 = TDD 实现**，Step 10 = 审查验收（文档同步属其验收项）。**根因**：① 会话摘要的步次映射被当作规范本体（全程未打开 SPEC_PROCESS 核对）；② 历史批次文档（A-08 CHECKLIST 等）的「IMPL（Step 6）/文档同步（Step 9/10）」表述被当作先例权威——**输出物 ≠ 规范**；③ 缺「开工前契约自检」（未按 §工具与提示词契约表核对每步输入/产物/证据出口）；④ 指令歧义（step6 双语义）被默会消解未显式澄清。**处置（追加式订正，不掩盖历史）**：① **补做 Step 6**——IMPL §10.1 原落码复审改标「Step 9 证据」、新增 §10.2 独立 agent 只读复审 **PASS**（0 P1/0 P2/1 P3：版本核验表 12 行全 ✅〔全部 stdlib API 引入 ≤3.7，无 3.12+ 隐患；fcntl/msvcrt 分平台〕+ 外部复用 **§11 N/A** 合法性成立；P3-4 §2.1 基线行号标注即时已修）；② IMPL 新增 **§11 外部复用声明**（N/A + 理由：零第三方，fcntl/msvcrt 分平台 stdlib，man7/LockFileEx 为手册取证非代码复用）；③ CHECKLIST R4（双复审）/ R9（Step 9 提前）/ §6 标题 / §7 标题 / 表头状态 / §13 订正注；④ 本条订正记录。**时序重述**：Step 1-5 → 落码 TDD（=Step 9 内容提前）→ Step 7 → Step 8 → DOC1-DOC4（=Step 10 验收项提前）→ **Step 6 补做** → 待 Step 10 剩余（DOC5/D10/C4/§12 RULE-5/X6）。落码证据真实有效（红 5F/6P → 绿 11P 逐用例命中、门禁 G1-G8 实测、三轮独立复审成立），偏差如实登记。**防再犯**：每步开工第一动作 = 引 SPEC_PROCESS §工具与提示词契约表写下「输入/产物/证据出口」三要素；摘要与历史文档仅作线索，冲突以 SPEC_PROCESS 为准（AGENTS.md：权威源指针）；指令歧义一律显式澄清。
- **Step 10 审查验收（RULE-5 + ADD + 取证矩阵，feat 提交前）**：门禁独立重跑全绿（本批 **11 passed** / collect **1874** / 回归子集 **56 passed** / mypy **169·0** + `--platform linux` **34·0** / black **362** / lint **3 kept** / lock **0** / 全量 **1873 passed + 1 skipped**〔Step 10 重跑 238.48s〕）。RULE-5 独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / **2 P2** / **4 P3**，可提交）——ADD 四阶段全 PASS（Phase 2 唯一偏离 = 重试次数 DESIGN「≤3」vs 落码 5×0.1s）；**P2-1** DESIGN §6/§7 重试次数同步 5×0.1s（已修）；**P2-2** CHECKLIST §5 表头残留「Step 6 S4」→ 订正（已修）；**P3-1** §13 历史注补指引（已修）/ **P3-2** IMPL §10.1 grep 措辞收紧「调用点」（已修）/ **P3-3** DESIGN_p053 L351 `check_same_thread=True` 基线既有不准 → 登记 **O-8** 后续批（不扩围）/ **P3-4** commit message 补本地磁盘前提 + T-A10-05 归因收紧（提交时采纳）。CHECKLIST §11.1 ADD 四阶段 + §11.2 取证矩阵（RULE-6，E1-E4 绑定、零静默降级、零发现项声明扫描范围）+ §12 回填 + X6 勾选 → **67/70**（剩 DOC5/D10/C4 属 docs 关闭提交）。提交就绪：工作树恰 10M+5??、敏感信息 0、残留物 0（探针均在仓外 %TEMP%）。
- **Step 10 提交与关闭（RULE-5 + feat + CI + docs 关闭）**：RULE-5 复审 P2×2 + P3×4 全处置（P2-1 DESIGN 重试次数同步 5×0.1s / P2-2 CHECKLIST §5 表头订正 / P3-3 登记 O-8 不扩围 / P3-4 commit message 采纳）→ CHECKLIST §11.1 ADD 四阶段 + §11.2 取证矩阵 + §12 回填 + X6 勾选（67/70）→ feat 提交 **`3a4398d`**（15 files +1414/−19：生产 2 文件 +31/−7 + 新测试 11 例 + 四批次文档 + CHANGELOG + DESIGN_p053 四处 / IMPL_p053 / IMPL_p054 原位回写 + PROGRESS §3.154）→ CI run **`48063776487`** 五 job 全绿（test 3.11 4m11s / test 3.12 6m8s / install-check 56s / lock-check 8s / arch-check 51s）→ docs 关闭提交（本提交）：§1.4.1 两行翻 done（定点编辑）+ §3.154 批次关闭 + CHECKLIST DOC5/D10/C4 勾选定稿 **70/70**。
- **下一步**：批次已关闭；剩余 P2 残差 = 无（A-10/A-11 为 P2 末组）；P3 配置组 A-14+A-18+A-19 待用户选定下一批次。

### 3.155 A-14 + A-18 + A-19 合批：死配置清理 / 运行产物路径环境化 / Redis 键前缀环境化（2026-12-08 起，已关闭）

- **触发**：用户「按这个方案执行 A-14+A-18+A-19 批次」。批次主题：P3 配置组（配置真值面收敛）。
- **范围**：`core/config.py`（删除 `enable_parallel`/`max_workers`/`cache_size_mb`）、`services/config.py`（A-18 三 Path 字段 + A-19 `namespace` 派生）、`services/trading_worker.py`（三产物接线）、`services/auth.py`/`api_worker.py`/`outbox_relay.py`/`market_gateway.py`/`ws_routes.py`（键前缀收敛）；不改 bus 协议 / 心跳 TTL / 并发模型 / `config_v2.py`（冻结）/ `batch_backtest`；零新增依赖。
- **E3 事实（HEAD `c8fdfbd`，21 条 C-*：C-A14-01..06 / C-A18-01..08 / C-A19-01..07 + 调用链 4 条）**：A-14 三字段仅 `config.py L508-L512` + `config_v2.py L217-L220`（冻结）+ `tests/_scenarios_builder.py L119` 纯赋值，`core/` AST 消费点 0，唯一接线性能开关 `enable_cache`（data.py L51）；A-18 `trading_worker.main` 仅 sqlite 来自 settings（L240），`events.jsonl`/`orders.csv`/`safety_state.json` 为字面量或裸 env（L241/L243/L333）；A-19 settings 已有 stream/channel 字段但默认固定 `p054:*`，无 namespace 字段，ticket 前缀（auth.py L100）与三类心跳（trading_worker L360 / outbox_relay L157 / market_gateway L83）未注入；A-05 回归锁锁定「无 settings/env 时默认 `p054:*`」（test_a05 L250-L275）。
- **E2 探针**：`%TEMP%\a14_a18_a19_probe\probe.py`（仓库外，只读，CWD = 探针 run 空目录，**19/19 OK**）——A-14 三字段可构造回读、AST 消费 0、`config_v2` 生产 import 0（P-A14-3 首轮判据过宽命中 portfolio.py L1196 注释，修正为 import 级后 PASS，原始 FAIL 已如实登记）；A-18 四产物均相对 CWD、三个新 env 零效果、同 CWD 两实例同名碰撞；A-19 六字段默认 `p054:*`、无 namespace 字段、ticket 键 `p054:ticket:<token>`、三类心跳字面量、api_worker 未注入 prefix、混合命名空间实证（stream 改而 channel 未改）。
- **外部取证（T1×7 + T2×1，2026-12-08 实抓，无降级）**：12-Factor III config（deploy 差异→env）/ Redis SELECT（DB index 仅同应用内分隔、Cluster 仅 DB 0）/ Redis Keys and values（无原生命名空间、冒号分段惯例）/ Docker Storage（writable layer per-container）/ Docker Volumes（持久化首选卷）/ Python os.path.abspath（相对路径 = join(os.getcwd())）/ Python dataclasses（字段仅生成 `__init__` 赋值）/ Redis 官方博客（T2，namespace 惯例，摘要级）。
- **产出**：[RESEARCH_a_14_a_18_a_19_config_and_namespace.md](RESEARCH_a_14_a_18_a_19_config_and_namespace.md)（§0 结论、§2 C-A14/C-A18/C-A19 事实 21 条、§3 E2 19/19、§4 T1/T2 来源 + 结论-来源映射、§5 M 方案取舍、§6 D-A14/D-A18/D-A19 建议 + 测试设计 13-15 例、§7 门禁预估 collect **1888±2**、§8 U-1..U-4 / O-1..O-5）。推荐：**A-14 M-B 删除**（config_v2 冻结不动）/ **A-18 M-A 三 Path 字段 + `P054_ORDER_CSV` 兼容** / **A-19 M-A 单一 `namespace="p054"` + 派生（默认逐字不变）**；否决接线并行/缓存上限（M-A14-A）、runtime_dir 单字段（M-A18-B）、逐字段注入（M-A19-B）与三个「仅文档」方案。
- **复审链（Step 2，2026-12-09）**：独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / **2 P2** / 3 P3 + 1 登记）——引用核验四步：抽取 8 条 → WebFetch 实抓 8/8 命中 → 元数据错配 0（仅 R6 一处形式级转写差异）→ 未验证 0；锚点抽查 19/19 全 hit；结论-来源映射 5 行均 ≥2 独立来源且 ≥1 T1。**P2-1** probe.py 磁盘版未回写 import 级判据（读数不可机械重放）→ 脚本回写 + 重放 **19/19 OK / exit 0**；**P2-2** 复核文档锚点错位（A-18/A-19 汇总行实为 L279-L280、`p054:ticket:` 补充在 L101/L212）→ 三处更正；P3×3（幽灵 env 名措辞 / §9 版本信息 / D-A19-3 范围补 trading_worker L52/L77/L79）全落回；复审附加确认 U-3 在 frozen 模型下须 `model_copy(update=...)` 实现（已补入 §8）。落位核验机械判据 3/3 清零。另：复审启动前自查落回 2 处（探针 env 名笔误、C-A14-03 补 test_batch_backtest L62）。详见 [RESEARCH §10](RESEARCH_a_14_a_18_a_19_config_and_namespace.md)。
- **Step 3 设计（DESIGN）**：[DESIGN_a_14_a_18_a_19_config_and_namespace.md](DESIGN_a_14_a_18_a_19_config_and_namespace.md)。D1-D7 定稿：**D1** A-14 删除生产配置三字段（`config_v2` 冻结不动，O-1；拒接线/仅注释，代价=外部 kwargs 构造 TypeError 而仓内 0 处、`create_from_dict` 有 hasattr 守卫）；**D2** A-18 三 Path 字段（默认逐字）+ `_build_gate(event_log, *, settings)`（拒 runtime_dir 派生/仅文档）；**D3** 旧 `P054_ORDER_CSV` fallback（新 env > 旧 env > 默认，空串视为未设）；**D4** A-19 单字段 `namespace="p054"` + `model_validator(mode="after")` 派生（仅改写等于 legacy 默认的 6 字段；frozen 用 `model_copy(update=...)`）+ 4 属性出口（ticket/三类心跳）；**D5** 接线点 6 文件（trading_worker / outbox_relay / api_worker / market_gateway）；**D6** 默认逐字不变 + 显式覆盖优先 + 非法 namespace 启动 fail-fast；**D7** 仅 2 处既有 monkeypatch 签名适配（test_a02 L493 / test_p060b L96）。契约不变量 INV-1..INV-8；测试 **18 例**（T-A14-01..02 / T-A18-01..06 / T-A19-01..10），红态预测 **18 failed / 0 passed**；风险 R-1..R-8；回退点 R-I1..R-I5；ADR-0010 三问全过（Layer-0、启动即生效、未激活副作用 0）；门禁预估 collect **1892±2** / mypy 169·0 / black 363 / lint 3 / lock 0。未写业务代码、未提交。
- **复审链（Step 4，2026-12-09）**：独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 4 P3）——D1-D7/I-1..I-8/INV-1..INV-8 引用编号逐条实测命中；**归因扭曲未发现**；红态预测 **18/18 必红成立**（T-A19-04 先断言合法值设计有效）；兼容性独立 grep（beat_once/Heartbeat 构造点逐字兜底 ✓、p054 字面量唯一漏项 bench 脚本、mypy 无需 ignore）。**P2-1** C6 影响面低估（test_p055_runtime L94 / test_a08 L68-L73 SimpleNamespace 缺新心跳键属性，直接访问必 AttributeError）→ **采纳方案② getattr 防御**（与现状 L115/L119 同型、鸭子 fixture 兼容、ticket_prefix 直接访问〔唯一构造点 main〕）→ **第 2 轮单点复核 PASS 放行 Step 5**；P3×4：O-8 bench 脚本三处键字面量限默认命名空间 / D1 补 create_from_dict 静默忽略语义 / T-A18-06 补捕获型 fake + 16 项打桩清单 / O-9 新 env 空串语义登记。详见 [DESIGN §12](DESIGN_a_14_a_18_a_19_config_and_namespace.md)。
- **Step 5 实施方案（IMPL）**：[IMPL_a_14_a_18_a_19_config_and_namespace.md](IMPL_a_14_a_18_a_19_config_and_namespace.md)。§1 改动清单 C1-C9（core/config −3 / _scenarios_builder −1 / services/config +55〔I-1..I-6〕/ trading_worker +14/−8〔I-7..I-10〕/ outbox_relay +6/−3〔I-11〕/ api_worker +6/−3〔I-12..I-13 getattr 防御〕/ market_gateway +8/−5〔I-14..I-15〕/ 新测试 18 例 + 2 行适配 / 文档同步）；§2 技术栈版本核验（pydantic≥2.9 model_copy 等核心 API、SafetyGate keyword-only 实测）/ 文件结构 / 调用面护栏；§3 文件级完整落码（18 例测试源码全文）；§4 接口-回退点汇总（R-I1..R-I4）；§5 执行序 S0-S4 + **S1 红态 18/18 逐用例预测**（Step 4 复审实证无意外 PASS）；§6 故障处置 F-1..F-8；§7 回归 T-R1..T-R4；§8 门禁 G1-G7（collect **1892** / 全量 1891+1 / mypy 169·0 / black 363 / lint 3 / lock 0）；§12 低效排除表 6 行（非空，契约）。未落码、未提交。
- **复审链（Step 6，2026-12-09）**：独立 agent 只读实施复审第 1 轮 **FAIL**（**1 P1** / 5 P3）——复审员以等价最小模型在 .venv（pydantic 锁定 2.13.4）实跑验证：**P1-1** IMPL I-4 原 `model_validator(mode="after")` 返回 `model_copy(update=...)` 不生效（`__init__` 校验路径忽略返回值 + UserWarning，字段保持 p054；wrap 同败），S2 后将 13 passed/5 failed → 改 **`mode="before"` 输入 dict 派生**（复审员实测三态全对），语义微调为「键未显式传入」（T-A19-03 补 legacy 等值边界）；DESIGN D4/I-2/R-1/R-2/§12.4 + IMPL I-4/§2.1/F-2/§12 全链同步。P3×5：T-A19-09 membership 断言防竞态 / T-A19-07 补 snapshot 键捕获 / T-A18-06 打桩计数 14 项 / I-1 import 表述 / §2.3 L95→L94。无虚构抽查 20/20 hit；兼容性/S1 红 18/18/低效排除/外部复用均核验通过。第 2 轮结果见下条。
- **复审链（Step 6 第 2 轮，2026-12-09）**：同一复审员较完整复核 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 4 P3）→ **放行 Step 7**——11 项实证矩阵闭环：I-4 before 机制最小模型实跑全绿（派生 / 显式覆盖 / legacy 等值边界 / 默认逐字 + frozen / 多段 / 5 组非法值 / ServiceSettings 继承链三共存）；红态 18/18 维持；P3-2 断言经 `_parse_snapshot` 核验可实现；P3-1 风险低。P3 残留 4 项即时落回：I-1 fence 闭合 / F-1 与 §12 第 1 行改 before 措辞 / **P3-d None 守卫**（`namespace=None` 原在 before 阶段 TypeError，I-4/I-2 加 `isinstance(namespace, str)` 守卫交 field_validator 拦截，fail-fast 不变）。Step 6 关闭。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_14_a_18_a_19_config_and_namespace.md](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md)。**79 验收项**：§1 DoR 9（四文档链 / Step 2 复审 / Step 4 两轮 / Step 6 两轮 / U-O 承接 / 基线+探针 / 改动面 / 命名 / S1 红态+S2 顺序）+ §2 DoD 10（A-14 三条 / A-18 三条 / A-19 四条 / 兼容 / 门禁+文档）+ §3 改动验收 17（C1/C2 + C3a-d + C4a-d + C5 + C6a-b + C7a-b + C8a-b + C9，逐项 DoR→IMPL / DoD→测试）+ §4 测试 22（18 例 + T-R1..T-R4）+ §5 门禁 G1-G7（基线列实测：collect 1874 / a05 8 / p060b 5 / p055 8 / a02 14 / golden 25）+ §6 红→绿 F1-F4 + §7 文档同步 DOC1-DOC4 + §8 红线 X1-X6；另 **13 承接登记**（U-1..U-4 已裁决 + O-1..O-9）+ **6 占位**（S8-1 + ADD×4 + RULE-5）= **98 条**。创建时已验收 13（DoR 9 + U 4），其余 85 待 Step 8/9/10。未落码、未提交。
- **复审链（Step 8，2026-12-09）**：独立 agent 只读一致性复审 **PASS-WITH-COMMENTS**（0 P1 / **3 P2** / 6 P3）——六主线：编号连续（四文档 98 条算术复核）✅ / 读数同值（collect 1874→1892、18 例、19/19、before 口径）✅ / 时序无超前（「已落码」grep=0）✅ / **锚点 38/38 hit**（含 DESIGN I-2 vs IMPL I-4 代码块 diff 逐字一致）✅ / 链接 24 处全存在 ✅ / **E3 事实回归 20/20** ✅。**P2×3 全落回**：U-3 机制残留（DESIGN §9 L436 + 表头 L9）改 before 口径 + §12.4 指针〔IMPL §9 经 grep 复核无残留，复审指认不成立，如实记录〕/ IMPL T-R1 目标 11→**8 passed**（`-k a05` 口径混用更正）/ DESIGN §1 C4/C6 行数对齐 IMPL（+14/−8、+6/−3）。P3×6：F-5 改写 / RESEARCH §10.4 计数 2→3 / RESEARCH 冻结期表述不修 / C1 口径补注 / golden 25 已实测闭环 / PROGRESS 时序台账不修。机械判据复验三项达标（IMPL grep "11 passed"=0 等）→ **放行 Step 9**。详见 [CHECKLIST §10](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md)。
- **Step 9 TDD 落码（2026-12-09）**：按 IMPL S0-S4 执行。**S0** 基线 collect **1874**；**S1 红** 仅落新测试文件（C8a）→ **18 failed / 0 passed**（exit 1，逐用例红因与 IMPL §5 预测一致）；**S2 绿** 按 C3→C4-C7 顺序落实现 → **18 passed / 0 failed**（exit 0，0.77s）；**S3 回归** `test_a05_service_config_wiring.py` 8 + `test_p060b_trading_worker.py` 5 + `test_p055_runtime.py` 8 + `test_a02_thread_resilience.py` 14 = **34 passed + 1 skipped**（numba 模块级 importorskip），`-k golden` **25 passed**（零重录），black 对 10 个改动文件格式化后全仓 **363 unchanged**；**S4 门禁** collect **1892**（+18）/ 全量 **1891 passed + 1 skipped**（473.84s，exit 0）/ mypy **169 files 0** / black **363** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0（Resolved 124 packages）。派生机制按 Step 6 P1-1 更正后的 `model_validator(mode="before")` 落码（无 `model_copy`）。改动面：`core/config.py`（三字段删除）、`services/config.py`（四字段 + 校验/派生 + 四属性 + 旧 env fallback）、`trading_worker`/`outbox_relay`/`api_worker`/`market_gateway` 接线、新测试 18 例 + 2 处 monkeypatch 签名适配；`core/config_v2.py` 与 golden 零 diff。
- **Step 9 文档同步（C9 / DOC1-DOC3）**：CHANGELOG `[Unreleased] → ### Changed` 首条（三缺陷行为 + 门禁读数 + CHECKLIST 链接）；`DESIGN_p054_service_layer.md` §3.8 原位补 4 字段 + 「A-18/A-19 增量」说明段（其余既有行不动）；四文档表头状态收口（RESEARCH 下游链 → DESIGN / IMPL / CHECKLIST 状态行均回写 Step 9 实测）。CHECKLIST：§4 全勾（18 例 + T-R1..R4）/ §5 G1-G7 实测回填 / §6 F1-F4 状态 / §7 DOC1-DOC3 勾选（DOC4 部分：翻 done 与批次关闭待 Step 10）→ 已验收 **50/98**（此前 14 + 测试 22 + 门禁 7 + 红绿 4 + DOC 3）。`docs/IMPL_p054_service_layer.md` 经 grep 复核**无需回写**（其 `p054:trading:heartbeat` 等字面口径在默认 namespace 下仍成立，A-19 为 opt-in 派生）。
- **Step 10 审查验收（RULE-5 + ADD + 取证矩阵，feat 提交前，2026-12-09）**：门禁独立重跑全绿（本批 **18 passed**（0.93s）/ 回归 **34 passed + 1 skipped** / golden **25 passed** / collect **1892**（5.80s）/ mypy **169 files 0** / black **363 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` **exit 0** / 全量 **1891 passed + 1 skipped**〔Step 10 重跑 557.26s，exit 0〕）。红线 X1-X6 机械核验（config_v2/event_log/pyproject/uv.lock/bench 五文件 `git diff --stat` 全空；2 处测试适配仅 lambda 签名；trading_worker settings-None fallback L52/L77/L79 逐字在位）；敏感信息/残留物扫描 **发现 0 项**（命中均为公开默认键 `p054:*` 字面量；探针均在仓外 %TEMP%）。RULE-5 独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **3 P3**，可提交）——ADD 四阶段全 PASS（完整性/忠实度/必要性/语义），复审员对抗抽查（非法 6/6 ValidationError 含 None、显式优先合并次序、ServiceSettings 子类 before+after 共存、from_env Path 化）全过；P3×3 全落回（**P3-1** IMPL I-2 注释旧口径对齐落码 / **P3-2** IMPL T-A19-04 源码块同步循环 6 组 + CHECKLIST §4 行订正 / **P3-3** INV-4/INV-5 弱守护备注注于 §8）。CHECKLIST §2 D1-D9 + §3 C1-C8b + §8 X1-X6 + §11 ADD 取证矩阵 + §12 RULE-5 回填 → **83/86**（Step 10 复盘：§3 实为 18 行，checkbox 总数 86；剩 D10/C9/DOC4 属 docs 关闭提交）。
- **Step 10 提交与关闭（feat + CI + docs，2026-12-09）**：feat 提交 **`915d605`**（17 files +2385/−24：生产 6 文件 + 测试 3 文件〔1 新增 18 例 + 2 适配〕+ 四批次文档 + CHANGELOG + DESIGN_p054 §3.8 + PROGRESS §3.155）→ push `c8fdfbd..915d605` → CI run **`48238543556`** 五 job 全绿（test 3.11 5m53s / test 3.12 6m13s / install-check 1m1s / lock-check 7s / arch-check 50s）→ docs 关闭提交（本提交）：§1.4.1 三行翻 done（定点编辑）+ §3.155 批次关闭 + CHECKLIST D10/C9/DOC4 勾选定稿 **86/86**。
- **批次关闭**：A-14 + A-18 + A-19 关闭，**P3 配置组完成**；终审整改剩余 = A-13（P3）/ A-16（P3）/ A-17（P3）。O-1..O-9 登记随批保留（config_v2 冻结 / EventLog 双口径 / bench 脚本字面量 / 新 env 空串等，见 CHECKLIST §9）。

### 3.156 A-16 + A-17 合批：数据栈收敛 / CI 门禁补齐（2026-12-09，Step 1-10 完成，批次关闭）

- **触发**：用户「执行 step11」经显式澄清后选择「A-16 + A-17 合批 Step 1」（SPEC_PROCESS 仅定义 Step 1-10，无 step11；歧义澄清记录见对话）。依赖 A-04/A-03 均已 done。
- **范围**：A-16 V3 数据栈语义补齐（复权/停牌/ST/行业）；A-17 CI 门禁补齐（black / 覆盖率 / 安装路径统一）。非目标：V3 优化器/行业上限、golden 重录、CI 缓存重构、V2 默认口径变更。
- **E3 事实（HEAD `7f41c81`，23 条）**：A-16 —— V3 `DataLoaderV3` 入口仅 8 个矩阵参数（无 adj/suspend/st/industry/universe）；kernel 无 industry/adj 参数；`unsupported_features` 已声明 `universe_filter (停牌/涨跌停/ST 过滤)` 但未声明复权/行业；V2 默认路径 = CLI → `create_default_engine` → DataManager(PklDataProvider) + UniverseFilter；V2 收益默认 hfq、执行 raw（P-012 D2）、`legacy_adjustment` 可恢复；V2 掩码聚合 suspend/limit/ST/industry；行业上限在 optimizer 层；V3 无行业实现；`BACKTEST_ENGINE_UPGRADE_PLAN.md` L41「复权处理 ✅」与实现不符。A-17 —— 唯一 workflow `tests.yml` 无 black/coverage/uv sync；dev 依赖已含 black~=26.0 + pytest-cov>=4.1.0；test/arch 用 pip、lock-check 用 uv 双路径；无 `[tool.coverage]`；golden/p059 已由全量 pytest 覆盖；CI 耗时基线 test 3.11 5m53s / 3.12 6m13s。
- **E2 探针**：`%TEMP%\a16_a17_probe\probe.py`（仓外只读）**19/19 OK / exit 0**。关键读数：拆股夹具 V3 `total_return=-0.5000` vs V2 hfq `[10,10,10,10]`；V3 入口 8 参数；limitations 复权/行业命中 0；CI black/coverage/--cov/uv sync 命中 0；black 26.10.1 / pytest-cov 7.1.0 可用；uv sync 支持 --frozen/--extra/--dry-run。首轮 2 条判据修正（rebalance_freq=20 假绿、ST 子串误伤）已如实登记。
- **覆盖率基线（E2）**：全量 `--cov=core,live,services,strategies` → **TOTAL 90.34%**（12,283/13,596；core 89.55% / live 92.52% / services 92.74% / strategies 93.54%），全量 **1891 passed + 1 skipped**（435.59s）；阈值建议 85-88%。
- **外部取证（T1×4，2026-12-09 实抓）**：Black 官方 `--check` 语义（exit 0/1/123）/ pytest-cov `--cov-fail-under` 与 JSON 报告 / uv `--frozen` vs `--locked` 与 `uv lock --check` / Qlib 数据层 adjusted OHLCV+factor、停牌 NaN、Filter 组件。无检索降级。
- **产出**：[RESEARCH_a_16_a_17_data_stack_ci_gates.md](RESEARCH_a_16_a_17_data_stack_ci_gates.md)（§0 结论 / §2 E3 23 条 / §3 E2 19/19 + 覆盖率 / §4 T1×4 + 结论映射 / §5 M 方案 / §6 D 建议 + 18 例 / §7 门禁预估 / §8 U-A16-1..2、U-A17-1..2、O-A16-1..3、O-A17-1..2〔Step 3 扩容至 O-A16-1..4 / O-A17-1..4，见 DESIGN §8——Step 8 P3-1 注记〕）。
- **推荐**：A-16 **M-A** 新增 V3 数据适配器（复用 DataManager/UniverseFilter，V3 引擎零改动，默认 hfq）；A-17 **M-A** 独立 quality job（3.11：black + coverage）+ test/arch 切 `uv sync --frozen --extra dev --extra services`，lock-check/install-check 保留。
- **复审链（Step 2，2026-12-09）**：独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **4 P3**）——文献验证 F4 表 **4/4 实抓命中**（black `--check` 三档 exit / pytest-cov `--cov-fail-under` / uv `--frozen` vs `--locked` / Qlib adjusted+停牌 NaN，元数据错配 0）；锚点抽查 **15/15 hit** 零漂移（C-A16×9 + C-A17×6）；结论映射 7 条均 ≥2 来源且 ≥1 T1 无单来源；探针重放 **19/19 OK / exit 0** + coverage.json 复算逐值一致（TOTAL 90.34%，percent_covered=90.3427）；CI run 实抓 Success 五 job；批判性审查 4/4 无反例（拆股 -50% 稳健 / V3 生产引用零反例〔仅 tests + tools/benchmark + export_case〕/ M-A 无遗漏〔pickle 5 键不动、C2 不含 filter、factory.py 先例〕/ 阈值合理）。**P3×4 全落回**：P3-1 §7 lint-imports 措辞收紧为 C2 契约原文口径（已修）；P3-2 black 独立复跑留痕（Step 9/10）；P3-3 CI run `48238543556` 触发 commit 为 `915d605` 注记（承接 Step 3）；P3-4 覆盖率阈值取下限侧 85-86% 优先 + 首跑回读（承接 Step 3）。详见 [RESEARCH §10](RESEARCH_a_16_a_17_data_stack_ci_gates.md)。
- **Step 3 设计（DESIGN）**：[DESIGN_a_16_a_17_data_stack_ci_gates.md](DESIGN_a_16_a_17_data_stack_ci_gates.md)。**D-A16-1..6**：M-A 新增 `core/v3_data_adapter.py`（`build_v3_loader(dm, cfg, *, adjustment="hfq", factor=None, masks=True, include_open=False)`）复用 DataManager/UniverseFilter 语义、V3 内核零改动；默认 hfq（raw/qfq 可选）；掩码 reindex+fillna(False)；因子调用方显式传入；行业=排除掩码、上限 unsupported；limitations **schema 1.4→1.5** + `data_provenance` 3 键（5 个 A-01 测试同步 key/版本）。**D-A17-1..6**：独立 `quality` job（3.11）black + coverage **--cov-fail-under=85**；test/arch 切 `uv sync --frozen --extra dev --extra services` + `uv run`；coverage 单版本、无 artifact；lock-check/install-check 保留。每个决策含被拒方案 + 理由 + 代价；INV-A16-1..6 / INV-A17-1..4；18 例测试设计；R-A16-1..5 / R-A17-1..4 + 回退点 R-I1..R-I9；ADR-0010 三问全过（Layer-1 显式激活、未激活副作用 0）；门禁预估 collect **1910** / mypy **170** / black **365** / CI **6 job**。未写业务代码、未提交。
- **复审链（Step 4，2026-12-09）**：独立 agent 只读复审 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 4 P3）→ 放行 Step 5——D→RESEARCH 追溯 **12/12** 基于已验证结论；归因扭曲未发现；反方证伪（limitations 消费者穷举 + tests.yml 承载力 + `uv sync --frozen --dry-run` exit 0）；签名可实现性实证（build_masks 缺失数据不抛错：suspend/st→0 填充、industry/mktcap→None+warning、na 静默跳过）；数值预估全 ✓；INV→T 全守护。**P2-1** black 锁版本 26.5.1 vs 本地 26.10.1 漂移风险 → `uv tool run --from black==26.5.1 black --check .` 隔离实跑 **363 unchanged / exit 0** 同值消解（Step 9 留痕沿用，勿用 `uv run` 以免 prune 本地 .venv）；**P3×4**：C6 补 test_a01c L371 `len==16`→17（第 11 行）/ D-A17-4 setup-uv「新增 3 个（共 5）」/ T-A17-04 计数口径 `--cov-fail-under` 恰 1 次 / C6 写全 5 文件名——全部已修。详见 [DESIGN §9](DESIGN_a_16_a_17_data_stack_ci_gates.md)。
- **Step 5 实施方案（IMPL）**：[IMPL_a_16_a_17_data_stack_ci_gates.md](IMPL_a_16_a_17_data_stack_ci_gates.md)。C1-C9：C1 新建 `core/v3_data_adapter.py`（`build_v3_loader` 全签名 + 非法 adjustment / factor 对齐 / open 缺失 fail-fast）；C2 `DataLoaderV3.data_provenance` + save/load `.get` 兼容；C3 limitations schema **1.5** + `data_provenance`；C4 UPGRADE_PLAN L41 回写；C5 18 例测试**全文**（A-16 12 / A-17 6，含 fixtures/闭式断言）；C6 5 个 A-01 文件 **11 行**（key +schema + a01c L371 16→17）；C7 workflow 3 处 hunk（quality job + uv sync test/arch + 删 pip cache）；C8/C9 文档。§2 版本核验（black 26.5.1/26.10.1 同值、pytest-cov 7.1.0、uv 0.11.14、UniverseFilter/DataManager API）；§4 签名清单 + R-I1..R-I6；§5 S0-S4 + **S1 红 18/18 逐例红因**；§6 F-1..F-8（含本地禁用 `uv run` 防 prune）；§7 T-R1..T-R5 + G1-G8（collect **1910** / 18 passed / 全量 1909+1 / mypy **170** / black **365** / lint 3 / lock 0 / coverage 85）；§9 低效排除 8 行。未落码、未提交。
- **复审链（Step 6，2026-12-09）**：独立 agent 只读实施复审 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **3 P3**）→ 放行 Step 7——**运行时原型五场景实证**（`%TEMP%\a16_a17_step6\probe.py` 逐字复制 IMPL §3.1 实现 + 临时 pkl 数据）：hfq 拆股 **total_return=0.0** / raw **-0.5** / suspend 排除 / 行业排除 / 辅助全缺不抛错 + 掩码全 True，legacy 5 键 pickle load 回退默认 ✓；版本核验 9/9（black 26.5.1 锁 + 26.10.1 本地同值 363 unchanged / pytest-cov 7.1.0 / uv 0.11.14 / import-linter 2.17）；签名可实现 8 项 API 逐字比对；无虚构 **25/25 hit**（C6 全 11 行 + tests.yml/data_v3/engine/pyproject 锚点）；S1 红 18/18 成立（C5 ast.parse OK，T-A17-05/06 确认先断言失败不跑子进程）；兼容性全 ✓（factory.py L31 core→filter 先例、uv sync --frozen --dry-run exit 0 且证实 prune 本地 web extra 佐证 F-6）。**P3×3 落回**：pandas「2.x」→锁 **3.0.3**（已订正）/ T-A16-11 首败点改懒导入 ModuleNotFoundError（已订正）/ build_masks DeprecationWarning 噪声备注（已补 §3.5）。详见 [IMPL §11](IMPL_a_16_a_17_data_stack_ci_gates.md)。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_16_a_17_data_stack_ci_gates.md](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)。结构：DoR 9（已核 9/9）+ DoD 10 + 改动 C1-C9 细分 **16 行** + 测试 **23**（18 例 + T-R1..T-R5）+ 门禁 **G1-G8**（基线 `7f41c81` 实测 / 目标终态两列）+ 红绿 F1-F4 + 文档同步 DOC1-DOC4 + 红线 X1-X6 + U×4（已裁决）/ O×8 登记 + 占位 S8-1/ADD×4/RULE-5；合计 **98 条**（创建时已验收 13 = DoR 9 + U 4；机械 grep 逐节计数 9+10+16+23+8+4+4+6=80 + 12 + 6）。**Step 7 实测复核**：collect **1892**（4.58s，同基线）；T-R1 六文件 **119**（a01a 9 / a01b 12 / a01b2 37 / a01b3 28 / a01c 22 / p2_v3_alignment 11）；`-k golden` **25**；a05 文件 **8**（`-k a05` 选择器 = 11，口径差异已注明，与 A-14 Step 8 P2-2 同类，目标以文件口径 8 为准）；p060b 5 + 7 / p055 8 / a02 14 = **34 collected → 33 passed + 1 skipped**（skip = `test_p055_runtime.py:211` 需真实 Redis env；IMPL T-R4「34 passed + 1 skipped」口径混用已订正，Step 8 复核）；新测试文件名冲突 Glob = 0；工作树 = 3 新文档 + PROGRESS（HEAD `7f41c81`）。未落码、未提交。
- **复审链（Step 8，2026-12-09）**：独立 agent 只读四文档一致性复审 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **4 P3**）→ 全落回 → 放行 Step 9。六主线：**A** 编号连续 + CHECKLIST 算术 98=80+12+6 成立（grep [x]=9/[ ]=65）；**B** 读数同值（基线/目标/18 例/C6 11 行/schema 1.5/provenance 3 键/T-R1 119/T-R4 34→33+1 全链同值；Step 7 订正后旧口径残留 grep = 0）；**C** 时序无超前（「已落码」grep 0、勾选态合规 [x]=9+U4）；**D** 锚点 **26/26 hit** 零漂移（schema 仍 1.4 / save 仍 5 键 / workflow 仍无 quality job——「未落码」E3 现场一致）；**E** 链接 17/17 broken 0；**F** E3 回归 collect 复跑 1892 / git status 与 HEAD 声明一致。**P3×4 落回**：O 扩容注记（RESEARCH §8 表后 + PROGRESS 产出行）/ RESEARCH·DESIGN 表头状态滞后回写至 Step 7 完成态 / IMPL §7 T-R1 补 119 读数 / §1.4.1 两行补 CHECKLIST 链接（第四链接）。详见 [CHECKLIST §10](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)。
- **Step 9 TDD 落码（2026-12-09）**：S0 collect **1892**（4.94s）→ **S1 仅落 C5 红 18 failed / 0 passed**（1.03s，逐例红因与 IMPL §5 一致；原始记录 `%TEMP%\a16_a17_step9\s1_red.txt`）→ **S2 落 C1/C2/C3/C4/C6/C7 绿 18 passed**（20.73s）→ **S3 回归** T-R1 **119 passed**（25.68s）/ golden **25**（22.67s）/ a05 **8**（0.27s）/ T-R4 **33 passed + 1 skipped**（1.45s）+ black **365 unchanged**（锁 26.5.1 隔离复跑 exit 0）→ **S4 门禁全达标**：G1 **1910**（4.18s）/ G2 **18 passed**（workflow 改后复跑 21.44s）/ G3 **1909 passed + 1 skipped**（254.73s）/ G4 **170 files 0** / G5 **365 unchanged** / G6 **3 kept, 0 broken** / G7 **exit 0**（Resolved 124 packages）/ G8 **90.33% ≥ 85**（1908 passed + 1 skipped + 1 deselected，303.63s，exit 0）。**G8 首轮诊断与落回（O-A17-5）**：覆盖率 90.33% 本身达标但 exit 1——`test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` 计时 micro-benchmark 在 coverage 插桩下失真（baseline 1.060s / enabled 1.222s，+15.3%；普通全量通过）；quality/G8 显式 `--deselect` 该用例（普通 test matrix 仍运行，性能守护不丢），workflow / DESIGN §3.3 / IMPL §3.7 / CHECKLIST 已同步，G2 复跑 18 passed。落码：C1 新增 `core/v3_data_adapter.py`（110 行）；C2 +12/−0；C3 +3/−2（3 处 hunk）；C6 五文件恰 **11 行**；C7 workflow +45/−18（5 job；test matrix 双版本 → CI **6 job**）+ O-A17-5 deselect；C4 单行；C8 CHANGELOG 首条已写。工作树 = **11 M + 6 ??**（C1/C5 新增 + 四批次文档）。未提交。
- **Step 10 审查验收 + 批次关闭（2026-12-09）**：门禁独立重跑 G1-G8 全同值（collect **1910** 6.91s / 本批 **18 passed** 19.00s / 全量 **1909+1** 252.75s / mypy **170·0** / black **365** / lint **3 kept** / lock **exit 0** / coverage **90.33%≥85** 1908+1+1 deselected 352.96s）；回归 T-R1 **119** / golden **25** / a05 **8** / T-R4 **33+1**。**RULE-5 异构复审**（独立 agent 只读）：**PASS-WITH-COMMENTS**（0 P1/0 P2/**4 P3** 全落回，可提交）——ADD 四阶段全 PASS（Phase 1 越界 0 / Phase 2 语义逐字 / Phase 3 numstat 逐行 / Phase 4 ast 比对内核零改动）；红线 X1-X6 机械核验全 ✅（八路径零 diff、lock/install 逐字、C6 恰 11 行）；对抗探针 hfq 0.0/raw -0.5/非法值/legacy pickle/masks=False/include_open 全 ✅；独立小重跑 18/119/25/8/33+1 同值；敏感扫描 0。**P3×4 落回**：IMPL 行数预估→numstat 订正（110/+12−0/+3−2/333/+45−18）/ IMPL §3 源码 black 归一化注记 / RESEARCH 复现命令绝对 Temp 路径→%TEMP% / PROGRESS §3.156 标题同步关闭。**feat 提交 `b62eac9`**（17 files +2106/−29）推送 → **CI run `48300359670` 六 job 全绿**（lock-check 8s / install-check 53s / **quality 4m30s** / arch-check 1m8s / test 3.12 3m57s / test 3.11 3m48s）——新增 quality job 在 CI 实证 black + coverage 门禁通过。**docs 关闭提交**：PROGRESS §1.4.1 两行翻 done + §3.156 关闭 + CHECKLIST D10/C9/DOC3/DOC4 收口 + 四文档状态收口。验收定稿 **86/86**（80 验收项 + 6 占位；U/O 13 登记）。详见 [CHECKLIST §10](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)。
- **批次关闭**：A-16 + A-17 done（feat `b62eac9` + CI run `48300359670` 六 job 全绿）。遗留登记随批：O-A16-1..4 / O-A17-1..5（含 O-A17-5 quality deselect 计时 micro-benchmark）。

### 3.157 A-13：研究内参水印硬化（2026-12-09，Step 1-10 完成，批次关闭）

- **立项与范围裁决**：终审整改最后一项。初版审计 P2（无基准/无多重检验 → 绩效不可对外）→ 复核**降级 P3**（`validation.py` 三能力常量 False + 5 条 `KNOWN_LIMITATIONS` 已披露，属能力边界非隐藏缺陷）；审计建议 = 缺 benchmark/trials 时报告强制「研究内参」水印 + 排期 U-P051b-8/基准链路。**用户裁决本批 = 水印硬化**（基准与多重检验不实现）。
- **Step 1-2 调研（[RESEARCH_a_13_research_watermark.md](RESEARCH_a_13_research_watermark.md)）**：E3 事实 13 条（声明面已有/报告面无水印/`benchmark` 占位/`attribution.create_benchmark_from_universe` 未接入）+ E2 探针 **12/12 OK**（`%TEMP%\a13_probe`，报告产物与签名现状取证）+ T1×4（Deflated Sharpe JPM 40(5) / White Reality Check Econometrica 68(5) / Harvey-Liu-Zhu RFS 29(1) / AMS Notices 61(5)——DOI 3/3 CrossRef 命中；AMS PDF 正文抽取失败按 F3 如实登记「URL 命中/正文未抽取」）。**Step 2 复审 PASS-WITH-COMMENTS**（0 P1/1 P2/3 P3 全落回）：S3 DOI 直解析通道重验失灵经同源 search 证实（P2-1 通道注记）/ CI run 双值注记 / agents 措辞订正 / **U-A13-5 新增（examples 直调豁免面待 DESIGN 裁决）**。
- **Step 3-4 设计（[DESIGN_a_13_research_watermark.md](DESIGN_a_13_research_watermark.md)）**：D-A13-1..8 定稿——水印常量+派生构造置 `validation.py`（单真值源）/ 条件 `not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)` / 载体 = txt banner + CSV 首数据行 + `report_data` + `additional_info`（**声明 10 键/schema 1.0 不动**）/ **D-A13-5 不新增参数（examples 无豁免面，收口 U-A13-5）** / 引擎独立调用不读 report_data（mock 兼容）/ 文本无时间戳。**Step 4 复审 PASS-WITH-COMMENTS**（0 P1/1 P2/2 P3 全落回）：**P2-1 限制文案提取常量共用 + T-A13-01 交叉断言**（消双真值源）/ P3-1 红态语义订正 collection error / P3-2 mock 行号备忘；反方三点：D-A13-5 维持 / D-A13-8 维持（全仓无按行位置读者）/ D-A13-7 修订（即 P2-1）。
- **Step 5-6 实施（[IMPL_a_13_research_watermark.md](IMPL_a_13_research_watermark.md)）**：C-A13-1..7（validation +34/−5 预估 / analytics +30/−4 / engine +3/−1 / 新测试 10 例全文 / CODE_WIKI / CHANGELOG / PROGRESS）+ S0-S4 + 回退点 + 低效排除 8 条 + T-R1..T-R5 + G1-G8。**Step 6 复审 PASS-WITH-COMMENTS**（0 P1/0 P2/2 P3 全落回）：版本核验 4 依赖零新增（numpy 2.4.6/pandas 3.0.3/pytest 9.0.3/black 26.5.1）/ 测试源码提取件 ast.parse exit 0 / **P3-1 测试源码 9 行超 88 列 → S2 后先锁版本 black 归一化** / P3-2 S0 工作树口径订正。
- **Step 7 验收清单（CHECKLIST）**：[CHECKLIST_a_13_research_watermark.md](CHECKLIST_a_13_research_watermark.md)。58 验收项（DoR 8 + DoD 8 + C 7 + T 15 + G 8 + F 3 + DOC 4 + X 5）+ U/O 9 + 占位 6 = **73 条**（创建时已验收 13 = DoR 8 + U 5）。**Step 7 实测基线**：collect **1910**（11.27s）/ T-R1 **4**（11.43s）/ golden **25**（1885 deselected）/ T-R3 **45**（6.01s）/ T-R4 **11**（25.63s）/ T-R5 **6**（3.42s）/ 工作树 3 a_13 文档 + 零源码改动 / `tests/test_a13*` Glob 0 / 红线八路径零 diff。未落码、未提交。
- **复审链（Step 8，2026-12-09）**：独立 agent 四文档一致性复审 **PASS-WITH-COMMENTS**（0 P1/0 P2/**1 P3**）→ 放行 Step 9。六主线：A 编号连续 + §11 算术逐数字自验（58=8+8+7+15+8+3+4+5；73=58+9+6；grep [x]=8/[ ]=45 交叉自洽）；B **18 组读数**四文档同值（S1 红态统一 collection error）；C 时序无超前（[x] 恰 8 + G/F 全 ⏳）；D 锚点 **13/13 hit**（core 无水印符号 grep=0＝未落码一致）；E 链接 **27/27** broken 0；F collect 复跑 1910。**P3-1** 工作树口径过期（4 个未跟踪含 CHECKLIST）→ S0 现场收口 + ADD-4 登记。详见 [CHECKLIST §10](CHECKLIST_a_13_research_watermark.md)。
- **Step 9 TDD 落码（2026-12-09）**：**S0 现场**：HEAD `b38364e`；工作树 **4 个未跟踪 = 批次四文档**（Step 8 P3-1 现场收口）+ collect **1910**（4.88s；`%TEMP%\a13_step9\s0_baseline.txt`）。**S1 仅落 C-A13-4 红**：**collection error**（1 error / 0 collected，2.79s，exit 2；实测首缺名 `RESEARCH_WATERMARK_TEXT`——import 块字母序更早先触发，同一 import 语句失败、语义与 IMPL 预测一致；`s1_red.txt`）。**S2 落 C-A13-1/2/3 绿 10 passed**（9.36s，1 既有 DeprecationWarning 噪声；`s2_green.txt`）。**S3 回归 + black**：T-R1 **4**（5.94s）/ golden **25**（1895 deselected，33.53s）/ T-R3 **45**（4.66s）/ T-R4 **11**（12.62s）/ T-R5 **6**（2.71s）；black 首跑 **1 file would reformat `core/analytics.py`** → 锁版本 26.5.1 归一化（折行，语义不变，Step 6 P3-1 落回执行）→ 复跑 **366 unchanged** exit 0。**S4 门禁全达标**：G1 **1920**（4.55s）/ G2 **10 passed** / G3 **1919 passed + 1 skipped**（268.75s，exit 0，恰预注册目标）/ G4 **170 files 0** / G5 **366** / G6 **3 kept, 0 broken** / G7 **exit 0**（Resolved 124）/ G8 **90.35% ≥ 85**（13,668 stmts / 1,319 miss；1918+1+1 deselected，366.17s，exit 0；较基线 +0.02pp——新增代码全覆盖；仓外 COVERAGE_FILE 零污染）。落码：`core/validation.py` +48/−5（5 常量提取 + 2 函数）/ `core/analytics.py` +32/−5（banner + CSV 行 + report_data 第 4 键）/ `core/engine_v2.py` +4/−1（import + additional_info 1 行）/ 新测试 **270 行 10 例** / DOC1 CHANGELOG 首条 + DOC2 CODE_WIKI 水印行。工作树 = **5 M + 5 ??**。未提交。
- **Step 10 验收与批次关闭（2026-12-09）**：门禁**独立重跑全同值**——快门禁一轮 G1 **1920**（5.53s）/ G2 **10 passed**（11.21s）/ G4 **170 files 0** / G5 **366 unchanged** / G6 **3 kept, 0 broken** / G7 **exit 0**（Resolved 124）/ T-R **4·25（1895 deselected）·45·11·6** + 后台 G3 **1919 passed + 1 skipped**（264.97s exit 0）/ G8 **90.35% ≥ 85**（384.27s exit 0）。**RULE-5 异构复审 PASS-WITH-COMMENTS 可提交**（0 P1/0 P2/**2 P3** 均落回：P3-1 任务口径「5 M」vs 实测 6 M——PROGRESS.md 为 C-A13-7 载体、归属合法；P3-2 CSV 行标记内联 analytics 属 D-A13-8 行标记裁决）——ADD 四阶段全 PASS + 取证矩阵 12 行 + 红线 X1-X5 双跑全空 + 对抗探针 ①-⑤ ALL_PASS + 敏感扫描 0（`%TEMP%\a13_rule5`）。红线九路径零 diff（engine_v3_vector / config / data / filter / services / live / pyproject / uv.lock / golden / test_validation_declaration）。**feat `2c06a02`**（11 files +1478/−11：3 源码 + 1 测试 + 4 批次文档 + CHANGELOG + CODE_WIKI + PROGRESS）推送 → **CI run `48336352419` 六 job 全绿**（install-check 57s / quality 6m29s / test 3.11 5m20s / lock-check 14s / test 3.12 6m8s / arch-check 13s）。docs 关闭提交：PROGRESS A-13 行翻 done + 本段 + [CHECKLIST](CHECKLIST_a_13_research_watermark.md) 表头 / C-A13-7 / DOC3 / DOC4 / 统计定稿回填 + RESEARCH / DESIGN / IMPL 表头收口。**批次关闭**：遗留 O-A13-1..4（基准链路 / trials ledger / V3 载体 / 合规声明）沿 U-P051b-8 / 基准数据链路排期；**终审整改 P 清单全部收口**。

### 3.158 A-06：`stream_pending` 精确计数 + 积压阈值告警（2026-12-13，Step 1-10 完成，批次关闭）

- **立项与范围裁决**：终审整改 A-01..A-23 最后一项。初版审计 P2 → 复核**降级 P3**（`SyncRedisBus.stream_pending` 的 `xpending_range(count=10_000)` 在积压 >1 万时读数封顶，属监控读数失真非资金路径）；**用户裁决本批 = 精确计数 + 阈值告警 + 台账订正 2 处**（IMPL §9：PROGRESS L245 总行翻 done + L237 U-VR-1 过期注记）。
- **Step 1-2 调研（[RESEARCH_a_06_stream_pending_count.md](RESEARCH_a_06_stream_pending_count.md)）**：E3 事实 12 条（F-A06-01..12）+ E2 探针 P01 OK / **P02 FAIL 降级**（本机无 Redis：6379 timeout、Docker `com.docker.service` Stopped、fakeredis 未装 → 行为面按 F3 三段式降级，O-A06-3 登记）+ T1×3（Redis XPENDING/XINFO CONSUMERS 官方文档 + redis-py 8.0.0 本地源码）。**Step 2 复审 PASS-WITH-COMMENTS**（0 P1/0 P2/1 P3 落回 §7）+ **Step 3 前置自主订正 F-A06-07 类归属（P1，Step 2 漏检）**：原「L262-263 `AsyncRedisBus.stream_pending`」实为 `InMemoryBusAdapter`，`AsyncRedisBus` 无该方法；漏检归因 = 复审复述原文未独立验证。
- **Step 3-4 设计（[DESIGN_a_06_stream_pending_count.md](DESIGN_a_06_stream_pending_count.md)）**：D-A06-1..8 定稿——**读数原语由审计建议的 XPENDING 汇总/分页累加升级为 `XINFO CONSUMERS` 的 `pending` 字段**（O(1)、per-consumer 精确、无上限、Redis 5.0.0+）/ 未知消费者返 0（与 InMemoryBus 同语义）/ 仅按 name 精确匹配 / `pending_warn_threshold=10_000`（≤0 关闭）+ 去抖状态机 / 告警落常驻 `run`（非 bus、非 run_once）/ 心跳格式不变 / InMemoryBus/Adapter/AsyncRedisBus 零改动 / `run_once` getattr 兜底保留。**Step 4 复审 PASS-WITH-COMMENTS**（0 P1/2 P2/7 P3 全落回：两点维持一点修订）。
- **Step 5-6 实施（[IMPL_a_06_stream_pending_count.md](IMPL_a_06_stream_pending_count.md)）**：C-A06-1..7（bus.py 读数 2 行替换 + outbox_relay 四处 + config 1 字段 + trading_worker 装配 + 新测试 10 例全文 + 两个既有 fake 补 `xinfo_consumers`）+ S0-S4 + 回退点 R-A06-1..4 + 低效排除 8 条 + T-R1..5 + G1-G8。**Step 6 复审 PASS-WITH-COMMENTS**（0 P1/2 P2/4 P3 全落回）：**P2-1 测试影响漏项**（`test_p060b_bus_protocol.py` 第二个 `_FakeRedis` 未登记 → 补 DESIGN R-A06-4/F-10）/ **P2-2 红态预测订正**（T-02/T-04 现实现对空 `xpending_range` 天然通过 → 红态 = 8 failed + 2 passed 非 10 failed）。**Step 8 机械校验 8 项全通过**：标识符 F12/D8/INV8/T10/C7/G8/T-R5 全等 + collect 1920 + **golden 实测 25 推翻 Step 6 静态推算 22**（`--collect-only -k golden` = 25/1920，教训：keyword 匹配含 fixture/参数化展开，静态清点不可替代实跑）+ old_string 2/2 唯一命中 + §3.158 无占用。
- **Step 7+9 验收清单与 TDD 落码（2026-12-13）**：CHECKLIST **65 项**（验收 54 + U 5 + O 6）。**S0**：HEAD `beb7564`，工作树 9 M + 5 ??，collect **1920**（31.42s）。**S1 红**：**8 failed + 2 passed in 0.36s**（T-01/03/05/06 `assert 0 == N`；T-07..10 `TypeError: unexpected keyword 'pending_warn_threshold'`；T-02/T-04 天然通过；`%TEMP%\a06_step9\s1_red.txt`）。**S2 绿**：新文件 **10 passed**；三文件联跑 **25 passed in 0.45s**（`s2_green.txt`）。**S3 回归**：`-k a05` **11** / `-k "p054 or p055"` **140 passed, 1 skipped** / `-k golden` **25** / 全量 **1929 passed + 1 skipped in 213.90s**；black 首检 2 文件需格式化（新测试 + outbox_relay，纯空行换行）→ 归一化后 **367 unchanged**；mypy **170 files 0**。**S4 门禁全达标**：G1 **1930** / G2 **10 passed** / G3 **1929+1** / G4 **170·0** / G5 **367** / G6 **3 kept, 0 broken** / G7 **exit 0** / G8 **90.36% ≥ 85**（13,685 stmts / 1,319 miss；1928+1+1 deselected，265.73s；仓外 COVERAGE_FILE 零污染）。落码：`services/bus.py` +10/−4 / `services/outbox_relay.py` +21 / `services/config.py` +1 / `services/trading_worker.py` +3 / 两个 fake 各 +6 / 新测试 **268 行 10 例** / DOC1 CHANGELOG 首条 + DOC2 CODE_WIKI §2.4 + PROGRESS 两处订正。工作树 = **9 M + 5 ??**。未提交。
- **Step 10 验收与批次关闭（2026-12-14）**：门禁**独立重跑全同值**——快门禁 G1 **1930**（4.54s）/ G2 **10 passed**（0.14s）/ G4 **170 files 0** / G5 **367 unchanged** / G6 **3 kept, 0 broken** / G7 **EXIT=0** + 后台 G3 **1929 passed + 1 skipped**（279.46s）/ G8 **90.36% ≥ 85**（13,685 stmts / 1,319 miss；1928+1+1 deselected，341.65s）。**RULE-5 异构复审 PASS-WITH-COMMENTS 可提交**（0 P1/0 P2/**2 P3** 均落回：P3-1 主张口径 9 M vs 6 M——多出 3 文档为 O-A06-6 声明台账动作、无代码面越界；P3-2 DESIGN 行号陈旧已订正落回）；8 项核查全 PASS + redis-py 真实签名 `xinfo_consumers(name, groupname)`（core.py L7339-7349）实参次序源码对照正确 + E1 重放三文件 **25 passed**。**ADD 四阶段全 PASS**（0 P1/0 P2/**6 P3**：3-1 多 episode 重武装无测试绑定 → **O-A06-7 登记**（配方 `seq [10_000, 9_000, 10_000]` → 2 high + 2 recovered，下个测试批）；3-2/3-5/3-6 提示级登记；3-4 伪码形态差异真值表等价无需修复；3-3 DOC 登记面 → 后续批次纪律）；IMPL §3 源码块与实际文件逐字符一致（Phase 2）+ 逐 hunk 均有设计依据（Phase 3）+ redis-py XINFO 回调四表（RESP2 L271 / RESP3 L315/L469）形状零差核对 + E4 盲区扫描 27 处命中 0 未登记消费点 + E5 仅进未覆盖清单。红线：diff 恰 9 文件 + `core/filter/strategies/live/web/batch_backtest/pyproject.toml/uv.lock/tests/golden` 定向 diff **空输出**（65 insertions / 6 deletions）。**feat `48eb0e6`**（14 files +1249/−6：4 源码 + 3 测试 + 4 批次文档 + CHANGELOG + CODE_WIKI + PROGRESS）推送 → **CI run `49324080518` 六 job 全绿**（quality 6m21s / test 3.11 5m19s / test 3.12 4m9s / lock-check 8s / arch-check 12s / install-check 56s）。docs 关闭提交：PROGRESS A-06 行翻 done + 本段 + [CHECKLIST](CHECKLIST_a_06_stream_pending_count.md) 表头 / D8 / DOC4 / §10.3 取证矩阵 / 统计定稿回填。**批次关闭**：遗留 O-A06-3（行为面 P03-P13 无真实 Redis 未实测）+ O-A06-7（多 episode 测试绑定）随批登记；**审计整改 A-01..A-23 全部关闭**。

### 3.159 O-A13-1：基准数据链路（2026-12-15，Step 1-10 完成，批次关闭）

- **立项与范围裁决**：A-13 关闭时登记的「基准数据链路独立批次」（原登记含「指数 pkl 加载」）。用户裁决「不夹带上批遗留，专注单批」→ **范围收窄**：官方指数点位 pkl 接入不在本批（O-OA13-2，仅留注册表 seam）；多重检验校正 / trials ledger（U-P051b-8）、P-046d 换手 L1/TE 实现、V3、图表叠加基准（O-OA13-1）、自定义权重基准（O-OA13-3）均不在本批。
- **Step 1-2 调研（[RESEARCH_o_a13_1](RESEARCH_o_a13_1_benchmark_link.md)）**：E3 事实 **16** 条 + E2 探针 **7/7 OK** + 外部来源 **14 行**（独立外部一手 12）；Step 2 独立复审 **PASS-WITH-COMMENTS**（0 P1 / 2 P2 / 12 P3 全落回）。
- **Step 3-4 设计（[DESIGN_o_a13_1](DESIGN_o_a13_1_benchmark_link.md)）**：D-OA13-1..14 / INV-OA13-1..11 / T-OA13-1..12 / R-OA13-1..9；契约锁 **7 处**（5 保持 / 2 更新）；Step 4 复审 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3 全落回）。
- **Step 5-6 实施（[IMPL_o_a13_1](IMPL_o_a13_1_benchmark_link.md)）**：C-OA13-1..10 + S0-S4 + T-R1..T-R6 + G1-G8；Step 6 复审 **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 7 P3 全落回；P2-1 = 源码块 88 列 vs 仓内 black 100 列 → S3c 归一化 + G5 改写）。
- **Step 7-8 验收清单与一致性（[CHECKLIST_o_a13_1](CHECKLIST_o_a13_1_benchmark_link.md)）**：DoR **9/9**；Step 8 机械校验 S8-1..S8-7 全绿——4 处差异全部落回（补链 ×2 / IMPL 编号映射 / CHECKLIST 术语全集）+ 2 处探针口径修正如实披露。
- **Step 9 TDD 落码（2026-12-15）**：S0 collect **1930**（HEAD `d88646a`，工作树 3 个未跟踪文档）→ **S1 红** collection error（`ModuleNotFoundError: No module named 'core.benchmark'`；1 error / 0 collected，exit 2）→ **S2 部分绿** **5 passed / 7 failed**（T-1/2/3/4/10 绿）→ **S3a** 新文件 **12 passed** + 既有 3 处契约锁按设计翻红 → **S3b** 既有契约 **14 passed**（`test_a13` 10 + `test_validation_declaration` 4）→ **S3c** 锁定版 black 26.5.1 归一化（4 files reformatted → **369 unchanged**）→ **S4** 门禁全达标：1942 / 12 / 1941+1 / 171·0 / 369 / 3 kept / exit 0 / **90.37%**，golden **25** 零 diff。落码：`core/benchmark.py` **116 行** + `tests/test_o_a13_1_benchmark_link.py` **403 行 / 13 例**（Step 10 追加 T-OA13-13）+ `core/validation.py` **+6/−4** + `core/analytics.py` **+65/−0** + `core/engine_v2.py` **+62/−1** + `core/config.py` **+2/−1** + 两个既有测试（**+3/−5**、**+6/−6**）。
- **Step 10 审查验收 + 批次关闭（2026-12-15）**：门禁**独立重跑**（P2-2 修复后）G1 **1943** / G2 **13 passed** / G3 **1942 passed + 1 skipped**（191.63s）/ G4 **171 files 0** / G5 **369 unchanged** / G6 **3 kept, 0 broken** / G7 **exit 0** / G8 **90.41%**（1941 passed + 1 skipped + 1 deselected）。**两轮独立审计（只读 + 反方角色）**：第一轮 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 3 P3）**——P2-2「退化 TE 浮点近零（≈1e-16）致 IR 放大到 4.88e16 且声明仍 `comparable: True`」已修（`IR_TE_EPSILON = 1e-12` + T-OA13-13 三态用例）、P2-1「审计窗口内 DOC1/DOC2 落笔致 CHECKLIST 状态失同步」已登记、P3-1/2/3（DESIGN §3.3 注解 / IMPL §1 numstat 订正 / CHECKLIST §5 行号漂移口径）全落回；第二轮**定点复验 PASS-WITH-COMMENTS（0 P1 / 1 P2 / 2 P3）**——新增 P2「G8 未跑完即标 `[x]` + CHANGELOG 占位符 `COVERAGE_PENDING`」已按实测收口（90.41%，占位符替换）、新增 P3「绝对阈值量纲与误判方向未披露」已补 DESIGN R-OA13-6 / IMPL §7。**ADD 四阶段全 PASS**（Phase 0 零发现 / Phase 1 D-1..14 + INV-1..11 全实现 / Phase 2 无静默偏离 / Phase 3 零设计外派生 / Phase 4 per-run 语义成立）。**取证矩阵**：E1 八门禁 + T-R1..6 + `git diff`；E2 实现侧引擎 mktcap 真实装配三场景 `failures=0`（S1 `7/0`、S2 单只缺失重归一 `7/0`、S3 全市场缺失 `6/1`）+ 审计侧 6 组内联探针；E3 契约锁 **7/7**（审计时点未绑 hash，feat 后按 `5d69221` 复核）；E4 盲区扫描（tests/ 下游消费点 63 行 + 报告读取点 6 行 + token 爆炸半径 13 行 + `_golden_cases.py`）**发现 0 项**、X10 关键词扫 **发现 0 处**违规；E5 仅列未覆盖项 8 条（不进结论）。**红线 X1-X10 全成立**（含 X5 零新增依赖 / X6 不实现官方指数且 V3 零 diff / X9 不夹带遗留）。**feat `5d69221`**（10 files **+680/−20**）推送 → **CI run `49369312373` 六 job 全绿**（test 3.11 5m31s / test 3.12 5m46s / quality 4m11s / install-check 59s / lock-check 8s / arch-check 12s）。docs 关闭提交：本段 + §1.4 L210 翻 done + 四文档状态收口。**批次关闭**：遗留 O-OA13-1（图表叠加）/ O-OA13-2（官方指数 pkl 接入与 token）/ O-OA13-3（自定义固定权重基准）/ O-OA13-4（per-run「无基准」水印原因）/ **O-OA13-5（`sharpe_ratio` 同族退化判据，需统一口径另立批次）/ O-OA13-6（引擎 mktcap 装配路径用例绑定，本批仅 E2 探针覆盖）**；U-P051b-8 / P-046d / P-060c / U-VR-4 零改动。

### 3.160 U-P051b-8：trials 登记 + DSR 多重检验校正（2026-12-15，Step 1-10 完成，批次关闭）

- **立项与范围裁决**：P-051b 关闭时登记的「trial 登记（`n_trials`）归属 = 独立批次」。范围**只做 DSR（选择偏差）**：p 值族 FWER/FDR（O-4）、PBO/CSCV、逐条 trial ledger（O-2）、`batch_backtest` 自动登记（O-1）、有效独立试验数相关性修正（O-3）、walk-forward 折登记（O-5）均不在本批。核心不变式：`MULTIPLE_TESTING_SUPPORTED` 语义收窄为「**能力具备**」，真值由 **per-run** `corrected` 承担——**未登记 trials 的 run 保留水印（fail-safe）**，已登记且 DSR 有限才归零。
- **Step 1-2 调研（[RESEARCH_u_p051b_8](RESEARCH_u_p051b_8_trials_multiple_testing.md)）**：E3 事实 F-01..F-16 / 关键判断 K-1..K-8 / 备选 A1..A12 / 守卫 G-1..G-16；公式口径以 skfolio 官方文档为单源（DSR = `PSR(SR₀)`、`SR₀` 用 Euler-Mascheroni γ=0.5772156649015329、PSR 用 Pearson kurtosis 正态=3）。Step 2 独立复审 **PASS-WITH-COMMENTS**（0 阻断 / 2 P1 / 3 P2 / 5 P3 全落回；P1-1 来源独立性标注、P1-2 补 B2e 候选）。
- **Step 3-4 设计（[DESIGN_u_p051b_8](DESIGN_u_p051b_8_trials_multiple_testing.md)）**：D-1..D-14 / INV-1..INV-12 / T-1..T-16 / R-1..R-6 / N-1..N-8 / L1..L10；`TrialsContext` 收敛 **6 标量**（frozen dataclass）、`method` **五值**（`None` / `dsr` / `none_single_trial` / `insufficient_trials` / `no_dispersion`）、声明 `multiple_testing` **6 键** + `additional_info["trials"]` **7 键**（+`sr0`）、**免水印判据 `n_attempts == 1`**（真无搜索）。Step 4 复审 **PASS-WITH-COMMENTS**（0 阻断 / 4 P1 / 6 P2 / 5 P3 全落回；P1 含 per-run 判据、L10 补锁、便捷函数传参）。
- **Step 5-6 实施（[IMPL_u_p051b_8](IMPL_u_p051b_8_trials_multiple_testing.md)）**：C-1..C-9 + S0-S4 + DV-1..DV-3 + T-R1..T-R8 + G1-G9 + §13 映射表。Step 6 复审 **PASS-WITH-COMMENTS**（0 阻断 / 1 P1 / 1 P2 / 4 P3 全落回；P1-1 发现第二处 L10 → 破锁面 3→4）。
- **Step 7-8 验收清单与一致性（[CHECKLIST](CHECKLIST_u_p051b_8_trials_multiple_testing.md)）**：DoR **9/9**；S8-1..S8-9 全绿——**8 处差异全部落回**（互引补链 3 / DV-2·DV-3 回改 / black 目标 369+1→369+2=371 订正 / Pearson 逐字统一 / CHECKLIST 术语补 `sr0` / 现场时点注 / O-7 登记）+ **2 处探针口径修正**如实披露（DoR 为 bullet 被表格解析器漏计；O 期望值 6→7）。
- **Step 9 TDD 落码（2026-12-15）**：S0 HEAD `5cbb11d`、collect **1943**（3.85s）→ **S1 红** `exit 2 / 1 error / 0 collected`（`ModuleNotFoundError: No module named 'core.trials'`）→ **S2 部分绿** **10 passed / 6 failed**（T-8/T-9 只依赖纯函数故提前转绿，与 IMPL 预测偏差登记 DV-7）→ **S3a** 新文件 **16 passed** + 三契约文件按设计翻红 **6 failed / 21 passed** → **S3b** 既有契约 **27 passed**（4+10+13）→ **S3c** 锁定版 black 26.5.1 归一化（5 files reformatted → **371 unchanged**）→ **S4 全达标**：1959 / 16 / 1958+1（227.63s）/ 172·0 / 371 / 3 kept / exit 0 / **90.45%**，golden **25** 零 diff。落码 `git diff --numstat`：`core/analytics.py` 57/11 + `core/config.py` 25/0 + `core/engine_v2.py` 62/3 + `core/validation.py` 42/12 + `tests/test_a13_research_watermark.py` 27/10 + `tests/test_o_a13_1_benchmark_link.py` 1/0 + `tests/test_validation_declaration.py` 10/2（**224/38**）+ 新增 `core/trials.py` 282 行 / `tests/test_u_p051b_8_trials_multiple_testing.py` 594 行 **16 例**。DV-4..DV-9 登记于 IMPL §9.1（DSR 字段措辞 / 范围守卫改 import 作用域 / 常数序列 `np.ptp` 零离散守卫（S4 警告 6→4）/ S2 预测偏差 / T-5 样本饱和假红 / T-10·T-13·T-14 断言写法）。
- **Step 10 审查验收 + 批次关闭（2026-12-15）**：门禁**独立重跑** G1 **1959**（4.15s）/ G2 **16 passed**（9.02s）/ G3 **1958 passed + 1 skipped**（352.01s）/ G4 **172 files 0** / G5 **371 unchanged** / G6 **3 kept, 0 broken**（96 files / 210 deps）/ G7 **exit 0**（Resolved 124）/ G8 **90.42%**（13,965 stmts / 1,338 miss；1957 passed + 1 skipped + 1 deselected，442.94s）/ G9 并入 T-1/T-4/T-6；T-R1 **4** / T-R2 **25**（1934 deselected）/ T-R3 **10** / T-R4 **13** / T-R5 **6** / T-R6 **11** / T-R7 **9** / T-R8 读回通过。**ADD 四阶段全 PASS（0 P1 / 0 P2 / 0 P3）**：11 文件改动面闭合、DESIGN↔IMPL 逐项对齐、零新增依赖、DOC1-DOC4 落笔读回。**RULE-5 定点复审（独立只读子代理，反方角色）有条件放行：0 P1 / 5 P2 / 2 P3**——P2「`create_from_dict` 缺 `trial_sharpe_ratio_std` 静默默认 0.0」判为**真缺陷**已修（缺即 `ValueError` + T-11 `pytest.raises`，DV-10）、P2「T-14 只比 `len()`」判为**覆盖不足**已补 txt 读回断言（DV-11）、其余 3 项 P2（`none_single_trial` 命名与 `corrected` 语义 / `n_attempts` 自报 fail-open / 零离散等价性）判为**披露不足**在 DESIGN §3.1 + §9 O-2 与 IMPL §9.2 显式披露（DV-12）；P3「审计链未取证」用 **E2 探针证伪**（真实引擎跑后 `manifest.config.trials` 为 6 键 dict、`additional_info["trials"]["sr0"]=0.031491966026915` 与按 manifest 重算 **逐位相等**，`s10_manifest_chain.txt`）、P3「旧文案」仅存历史文档且 `tests/ web/ scripts/` 零命中故不改写。**取证矩阵**：E1 九门禁 + 七回归原始输出落仓外 `%TEMP%\up051b8_step10\`；E2 见上（首跑 `ModuleNotFoundError: _synth_fixture` → 补 `sys.path.insert(...\tests)` 后成功，如实披露）；E3 契约锁 **10/10** 定位绑 `d350cd7`，`generate_report` 第 6 参数 keyword-only（`core/analytics.py:599-602`）且 26 处调用点零破坏；E4 盲区扫描 `.py` **158 处 / 126 行 / 9 文件**（全部落改动面内，**未登记消费点 0**）+ 非 `.py` 运行时面 **0 命中**（474 处全在 docs/CHANGELOG）+ 既存旧文案 1 项登记；E5 未覆盖 8 条仅登记（O-6 单源 / O-2 明细 / O-3 相关性 / O-1 自动登记 / O-7 徽章 / 历史文案 / G4 解释器口径 / `n_attempts` 自报）。**异质性如实披露**：两轮复审均为同会话独立只读子代理（基座 DeepSeek-V4.1-Flash），成立为「无共享上下文 + 无写权」，**非同模型异构，真独立性待人工判**。**feat `d350cd7`**（11 files **+1153 / −42**）推送 → **CI run `49507814274` 六 job 全绿**（quality 7m03s / test 3.11 4m05s / test 3.12 3m31s / install-check 53s / lock-check 9s / arch-check 12s）。docs 关闭提交：§1.4 L203 翻 done + 本段 + CHECKLIST 表头 / §2-§9 全项 / §12 取证矩阵 + RESEARCH / DESIGN / IMPL 表头收口。**批次关闭**：遗留 O-1（`batch_backtest` 自动登记）/ O-2（逐条 trial ledger 与并发口径）/ O-3（有效独立试验数）/ O-4（p 值族）/ O-5（walk-forward 折登记）/ O-6（DSR 原文未回读，公式单源）/ O-7（README 测试数徽章陈旧）沿后续批次排期；P-046d / U-P051b-11 / U-P051b-12..14 / P-060c / O-OA13-1..6 / U-VR-4 零改动。

### 3.161 P-062：search 自动登记 + trial ledger（2026-12-15，Step 1-10 完成，批次关闭）

- **立项与范围裁决**：U-P051b-8 关闭时登记的 **O-1（`batch_backtest` 自动登记）/ O-2（逐条 trial ledger）承接批**。范围 = 两阶段搜索编排（首遍逐组合真实跑保留 engine + 二遍按 `TrialsContext` 回填 `refresh_results`）+ `core/trial_ledger.py` 载体（JSONL 主档 + CSV 视图 + summary.json 原子写）+ 三入口 opt-in `search` 关键字（默认 `None` 零行为，INV-1）。口径：`n_attempts` 含失败、`n_trials` 仅「成功且 per-period Sharpe 有限」、成功但 NaN → `status=success + error_kind="invalid_returns"`（计入 `n_success_but_invalid`）；`n_trials=0` → `skipped_no_valid_trials` 跳过注入（D-4 保 U-P051b-8 `1<=n_trials` 契约）；trial σ 用 **ddof=0**；`backfill[param_id]` 扁平 5 键两代哈希；失败 attempt 也占 backfill 行（F-2）。O-1..O-5 显式不做（X8 不越界）。
- **Step 1-6 四文档**（[RESEARCH](RESEARCH_p062_search_trial_registration.md) / [DESIGN](DESIGN_p062_search_trial_registration.md) / [IMPL](IMPL_p062_search_trial_registration.md)）：Step 2 复审 **0 P1 / 2 P2 / 4 P3** 全落回；Step 4 反方复审 **0 P1 / 6 P2 / 6 P3** 全落回（内存预算 / sanitize / backfill schema / 错误归类 / factors 路径绝对重设 / summary 键集）；Step 5-6 复审 **0 P1 / 3 P2 / 4 P3** 当轮落盘（backfill 扁平 5 键统一 / 失败 attempt 占行 / R 编号跨映射 + import 补齐 / L 行映射 / 映射计数 52 更正）；Step 8 一致性 **0 P1 / 1 P2 / 1 P3**（O-9 补列 DESIGN §9 真值源；编号对读 0 悬空 / 五术语逐字一致 / 基线读数四文档逐字一致）。
- **Step 7-9 验收与落码**（[CHECKLIST](CHECKLIST_p062_search_trial_registration.md)）：DoR **R1..R11 逐条实测**（基线 `b10fa63`：collect 1959 / mypy 172·0 / black 371 / 全量 1958+1 / coverage 90.42%）；**Step 9 TDD**：S1 红 `exit 2 / 1 error / 0 collected`（`ModuleNotFoundError: core.trial_ledger`）→ S2 `4 passed / 12 failed` → S3a 首发 15+1（T-8(b) 断言与 F-2 冲突 → 改「2 条 failed」）→ **16 passed**；落码 C-1 `core/trial_ledger.py` 244 行 / C-2 `batch_backtest/engine.py` +280−5 / C-3 `core/engine_v2.py` +34−2（`refresh_results` seam + manifest 三元组）/ C-4 `core/manifest.py` +7−2（`run_id` 加法式）/ C-5 新测试 734 行 16 例；门禁 G1..G9 全达标（**1975 / 16 / 1974+1 / 173·0 / 373 / 3 kept / exit 0 / 90.52%（`trial_ledger` 95%，133 stmts）/ 25 零 diff**）；DV-5（`run_factors` params={} 避免覆写 `FactorConfig.factor`）/ DV-6（N-7 grep 口径订正为改动面 0 命中）/ DV-7（同 base 第二次 search 须显式 `ledger_dir`）。
- **Step 10 审查验收 + 批次关闭（2026-12-15）**：**RULE-5 反方定点复审**（general-purpose 子代理：无共享上下文 / 无写权 / 自带 4 组 `%TEMP%` 探针实证）**有条件放行：0 P1 / 2 P2 / 5 P3 当轮落盘**——F-R5-1（P2）「`param_id` 撞键时隔离承诺失效」判为披露不足 → DESIGN §9 O-8 补后果 + IMPL §9 **DV-8**（不改码，D-3 不去重维持）；F-R5-2（P2）invalid trial 注入路径零覆盖 → 补 **T-8 场景 (d)**（三数据目录混合 → `(3,1,1)` + `insufficient_trials` 注入含 invalid + backfill `applied/applied/failed`）；P3 ×5（`refresh_results` 守卫两边界 docstring / T-11 判别力注释 / 空 units `ValueError("搜索单元为空：无参数组合可执行")` 守卫 + T-9 / O-9 注释 / T-16 AST alias 补强）。**验证轮新发现（复跑 T-8 新路径）**：S10-F1（P2）`TrialLedger.append` 未走 `_normalize` → params 含 `Path` 即 `TypeError`（与 `param_fingerprint` 的 D-14 归一口径不一致）→ **修生产侧** append 归一（`core/trial_ledger.py:189-193`）+ T-8 补断言；S10-F2（P3）T-8 场景 (c) 漏 `monkeypatch.undo()` → 场景 (d) 被注入污染 `(3,0,0)` → (c) 尾补 undo；修复后 **G2 16 passed（59.99s）/ G3 1974 passed + 1 skipped（270.19s）/ G4 173 files 0 / G5 373 unchanged**（G1/G6/G7/G9 零 collect / import 图 / 锁 / golden 面沿用 S4 读数，E5 披露）。**ADD 四阶段全 PASS**（7 文件 feat 口径闭合 / D-INV-T-L 全落地 / 零新增依赖 / DOC1-DOC4）。**取证矩阵**：E1 命令原始输出落 `%TEMP%\p062_step10\`（仓外）；E2 运行时读回（jsonl 三行 failed/success+invalid/success + summary `(3,1,1)` + `params["data_dir"]` 归一 str；NaN→零离散 NAV→`invalid_returns` 与两 trial ctx→`dsr/corrected=True` 探针双臂实证）；E3 修复锚点绑 `773d1b9`；E4 盲区扫描（新符号面 **70 处/3 文件** + `data_fingerprint` 改动面 9 处 + `refresh_results` 12 处全落改动面；非改动面命中 8 处/3 文件全为 **P-042 既有** `DataManager.data_fingerprint()` 同名方法，`core/data.py:646` + `test_p042_*`）→ **零未登记消费点**；E5 未覆盖 4 条仅登记（G1/G6/G7/G9 沿用 S4 / G8 未重跑 / O-1..O-5 不做 / DV-8 无专门测试）。**异质性披露**：复审臂 general-purpose 子代理与执行会话同基座（GLM-5.3-Flash），跨基座由作者链成立（Step 1-4 DeepSeek-V4.1-Flash / Step 5-10 GLM）；Step 8 两轮 Explore 未出判定、Step 10 改 general-purpose 成功（探索型 vs 分析型差异，如实登记）。**feat `773d1b9`**（7 files **+1406 / −9**：新建 `core/trial_ledger.py` 246 行 + `tests/test_p062_search_trial_registration.py` 796 行 16 例）推送 `b10fa63..773d1b9` → **CI run `49576717858` 六 job 全绿**（quality 6m36s / test 3.11 5m10s / test 3.12 5m17s / install-check 59s / arch-check 12s / lock-check 9s）。docs 关闭提交：§1.4 P-062 行翻 done（定点编辑）+ 本段 + CHECKLIST 状态行 / §12 回填 / D10 / DOC3-DOC4 + RESEARCH / DESIGN / IMPL 表头收口。**批次关闭**：遗留 O-1 resume / O-2 并发写 / O-3 `data_fingerprint` 大 pkl 启动成本 / O-4 回填重绘 charts / O-5 有效独立试验数 / O-6 `isolate_outputs=False` 覆盖残余 / O-7 内存 O(N) / O-8 撞键隔离失效（披露面）/ O-9 `factor_data` 未使用（承接下批）沿 [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) 排期；P-046d / U-P051b-11..14 / P-060c / O-OA13-1..6 / U-VR-4 / U-UI-2..4 零改动。

### 3.162 P-063：P-062 遗留 O-1..O-9 排期登记（T3 轻批，2026-12-16）

- **触发与判档**：P-062 关闭后待办分析发现 [CHECKLIST_p062 §10](CHECKLIST_p062_search_trial_registration.md) 的遗留 O-1..O-9（及同表 U-P062-1）**未在 §1.4 建行**——仅散落于 CHECKLIST 正文，后续待办分析会漏跟踪（沿 P-030 / P-032 / P-034 / P-035「遗留未建行」同型教训）。**T3**（Layer-0 纯文档：`docs/PROGRESS.md` + `docs/CHECKLIST_p062_search_trial_registration.md` + `CHANGELOG.md`；零代码 / 零测试 / 零门禁 / 零依赖；裁剪理由 = 仅补台账行与现状锚点，不改运行时 / 公开接口 / 真值源 / 门禁）。
- **处理（按 §10 处置列逐项落行，@`df2b75c`）**：§1.4 新增 **O-P062-1..O-P062-9** 九行 + **U-P062-1** 一行（紧跟 P-062 行）：
  - **pending 5 项**：O-P062-1 search resume（`batch_backtest/engine.py:307-308` `NotImplementedError`、`core/trial_ledger.py:136,185`；前置 = 幂等语义 + 崩溃恢复设计）/ O-P062-3 `data_fingerprint` 缓存（`core/trial_ledger.py:88-105` 每次 search 对 9-10 文件逐个 sha256 未缓存）/ O-P062-4 回填轻量刷新（`core/engine_v2.py:2395-2411` `refresh_results` → `_generate_results` → `generate_report` 重绘 charts；D-11 接受）/ O-P062-5 有效独立试验数（`core/trials.py:53-68` 仅标量 `TrialsContext`、`:269` 直接以 `n_trials` 校正；逐 trial 收益未落 ledger）/ O-P062-9 `_create_factor_config` 的 `factor_data` 未使用（`batch_backtest/engine.py:152-155,167-176`；候选 = 删未用参数（纯清理）或接线 factor_data（行为变更），先裁决方向）。
  - **观察（不立项）4 项**：O-P062-2 并发写 ledger（`batch_backtest/engine.py:70,83` 仅存储 `max_workers` + `:135-146` 循环串行；`core/trial_ledger.py:189-196` JSONL 追加无锁；条件触发 = 接线并行时须落文件锁）/ O-P062-6 `isolate_outputs=False` 覆盖残余（T-10 显式断言 `tests/test_p062_search_trial_registration.py:588-610`）/ O-P062-7 内存 O(N)（`batch_backtest/engine.py:304-305` docstring 警告；契约 = 大批量须共享 `data_manager`）/ O-P062-8 `param_id` 撞键（D-3 不去重；Step 10 F-R5-1 披露同目录覆盖，见 [DESIGN_p062 §9](DESIGN_p062_search_trial_registration.md) O-8）。
  - **U-P062-1**：TSP `docs/mining.md` 不在仓内（S7 降 T3）——观察（触发 = 后续需 T1 支撑时回 Step 1 补源）。
- **不改代码**：O-6 / O-7 / O-8 维持已接受残余；O-1 / O-5 属独立批次（需设计 / 研究）；O-9 承接下批或独立 P3 行。**回退点** = 删除新增 P-063 + O-P062-1..9 + U-P062-1 共 11 行、还原 CHECKLIST §10 注记与 CHANGELOG 条目即可（无运行时面）。
- **证据**：E3 现状锚点绑 `df2b75c`（行号见上）；文档改动 3 文件（PROGRESS / CHECKLIST_p062 / CHANGELOG），零源码 / 零测试改动；未运行测试（纯文档，E5 披露）。

### 3.163 P-064：选择偏差机制（§14 M1-M8）+ 嵌套 walk-forward 增量（Step 1 调研，2026-12-16）

- **触发与判档**：用户「按推荐方案执行 U-P051b-11，立项 P-064 并开始 Step 1 调研」。**T1**（拟改 `core/` 运行时：`oos.py` / `walk_forward.py` / `lifecycle.py` / `trials.py` / `validation.py` / `trial_ledger.py` / `batch_backtest` 等；本步零代码改动）。基线 `f6eb4b0`（P-063 收口后干净树）；collect **1975**（E1，2026-12-16 实测 `1975 tests collected in 30.28s`）。
- **Step 1 产出（[RESEARCH_p064](RESEARCH_p064_selection_bias_mechanisms.md)）**：
  - **E3 事实 25 条（F-01..F-25，@`f6eb4b0`）**：`WalkForwardSplitter` 仅 train→test 单向 purge、无 embargo / 无 nested（F-02/F-03）；`WalkForwardEngine` 空壳占位（F-05）；`evaluate_strategy` 单次 `run_engine` + 切段（F-07/F-20）；`OOSReport` 9 字段 / `StageEvidence` 11 字段 / `ReadinessCriteria` 7 参均无稳健分·证据类别·折门槛（F-06/F-10/F-11）；`TrialsContext` 6 标量、`evaluate_trials` 直消费 `n_trials` 无 `N_eff`（F-12）；`TrialRecord` 12 字段无 provenance（F-13）；`param_schema` 仅 `asdict(config)` 现值（F-16）；`validation.py` `out_of_sample.used_in_this_run` 恒 False（F-18）；core 词边界 grep `n_eff/pbo/cscv/embargo/placebo/nested` 零实现（F-19）。
  - **E2 探针 4 组（仓外 `%TEMP%\p064_step1\probe_p064.py`，仓内零写入）**：**P01** 300 交易日 / 60-20-5 → 11 窗，`w1.train ∩ w0.test` 重叠 **15 日**、`unused_tail=15` 静默丢弃；**P02** `run_engine_calls=1`，6 条 `w{i}_test`/`w{i}_train` 标签，`has_robustness=False`/`has_nested=False`；**P03** 纯噪声（seed 20261216，60 日×4 标的）`run_param_grid` 3 尝试 → `summary (3,3,0)`、三条 `corrected=True` / `method='dsr'` / `sr0=0.09831498221406304` / `dsr=0.0003298843917574762, 0.0009017831520894387, 0.020331831912384326`、**水印全部 `False`**；**P04** `WalkForwardEngine` 8 窗全 `0.0` 占位。
  - **外部来源 10 行（9 T1 + 1 T3）**：S1 Cawley & Talbot 2010 JMLR 11(70):2079−2107；S2 scikit-learn nested CV 官方示例；S3 skfolio Model Selection 官方文档（Purge / Embargo 原文句）；S4 López de Prado 2018 Wiley（目录命中 7.4 Purged K-Fold CV / 7.4.2 Embargo / 12.4 CPCV，**目录级**）；S5 Hansen 2005 SPA DOI `10.1198/073500105000000063`（元数据/摘要级）；S6-S9 复用上批已核（DSR DOI `10.3905/jpm.2014.40.5.094` / PBO DOI `10.1090/noti1105` / HLZ DOI `10.1093/rfs/hhv059` / arXiv `2608.27734v1`）；S10 TSP P1-C 为 **T3 转引**（上游 `docs/mining.md` 不在仓内，U-P062-1）。
  - **关键结论 K-1..K-7（每条 ≥2 独立来源且 ≥1 T1）**：嵌套验证防选择偏差（K-1）；purge + embargo 必需（K-2）；试验数 N 与离散度须记账并校正（K-3）；选但校正是必要非充分、M5 三路线须显式选路（K-4）；无负对照无法证明机制生效（K-5）；现有 OOS 非嵌套且折间重叠（K-6）；多折稳健分与门槛是工程选择、不得照抄 T3（K-7）。独立性口径与降级注已逐条披露（S2↔S1 转述、S4 目录级、S5 摘要级、S10 T3）。
  - **缺口 G-1..G-14**（P1：G-7 无 M7 负对照 / G-9 无嵌套 walk-forward / G-10 purge-embargo 不足与折间泄漏 / G-11 无三类证据行·稳健分·五项门槛）；**方案 B1-B10**（B1a-d 拆批：倾向 B1c 三批「固定 N 最小集 → 嵌套 + 证据行/门槛/稳健分 → 校正深化」）；**未决 U-1..U-12**（拆批与顺序 / 执行器落点 / purge-embargo 默认值 / 门槛阈值与稳健分权重 / M1-M8 承载 / 声明联动 / T3 约束等，全部留 Step 3 裁决）。
- **检索降级链（F3）**：`mcp_paper-search_search_papers` 对 Cawley & Talbot 返回不相关 → 改用 WebSearch + WebFetch 取 JMLR 官方页（0 跳升级）；未取项 = 书正文 / 摘要级 / Nosek 2018 / ONC / TSP 原文（E5 披露）。
- **零代码**：本步仅新增 `docs/RESEARCH_p064_selection_bias_mechanisms.md` + 本段 + §1.4 P-064 行（并注记 U-P051b-11 行承接）；未运行测试（纯文档，E5 披露）；**Step 2 独立复审待用户授权**。

### 3.164 P-064a：U-1 裁决（B1c 三批）+ Step 2 独立复审（2026-12-16）

- **U-1 用户裁决（2026-12-16）**：**B1c 三批**——**P-064a 固定 N 最小集先行**（M1 有界假设类 → M3 账本补齐 → M7 负对照 → M2 预注册/确认集）→ P-064b 嵌套 walk-forward → P-064c 校正深化（M4/M5/M6/M8）。已落回 [RESEARCH_p064 头部 / §1.4 / §7 B1 / §8 U-1](RESEARCH_p064_selection_bias_mechanisms.md)，§1.4 新建 **P-064a** 行；P-064a 范围严格限定固定 N 最小集，P-064b/c 不夹带。
- **Step 2 独立复审（PASS-WITH-COMMENTS：0 P1 / 1 P2 / 11 P3 全落回）**：独立 general-purpose 只读子代理（未读作者探针 `%TEMP%\p064_step1\`，自写探针 `%TEMP%\p064_step2\`；异质性如实披露——同会话独立子代理，未获证据证明与作者基座不同）。E3 **25/25 实质成立 / 0 行号指向错误**；E2 独立重放 P01 **完全一致**（15 日重叠 / unused_tail=15）、P02 **逐位一致**（calls=1 / sharpe 4.92238228588419 / decay 0.02013215481686083）、P04 一致（全占位 0.0）、P03 **结构/结论一致**（summary `(3,3,0)`、3 条 `corrected=True`、水印全 False；数值差异因夹具欠定——已补全 §3 夹具参数）；collect **1975** 独立复测一致。F4 引用 **11/11 命中**（S1-S10 + 补源 **S11 Varma & Simon 2006 BMC Bioinformatics 7:91 DOI `10.1186/1471-2105-7-91`**）。
  - **P2-1（已落回）**：K-1 独立性口径——S3（skfolio）无 nested/inner/outer 表述、S2 明引 S1 → 补独立 T1 **S11**（摘要「nested CV … almost unbiased estimate」），K-1 改由 S1+S11 双独立 T1 支撑，§4/§5/§9/§10 同步；外部来源 **10 行 → 11 行（10 T1 + 1 T3）**。
  - **P3 ×11（全落回）**：F-21 例数 5→6；F-23 golden 计数口径 + 补列 `test_walk_forward_engine.py`；F-11「立即返回」措辞；F-07/F-08 定义行 vs 调用行；F-15 区间 296-320→296-474；K-5 改「完全通过 DSR/PBO 检验」；S1 发布改「2010（月份未取证）」/ S5 改 `2005-10`；§9 降级口径改「来源层级 0 降级（通道回退 1 次）」；§10 自检更新 U-1 裁决；§3 补全 P02/P03/P04 夹具参数；P01 注明索引步 5 / 日历天差 8。
- **放行判定**：**放行 Step 3**（范围 = P-064a 固定 N 最小集）；本步零代码，仅文档改动（`docs/RESEARCH_p064_selection_bias_mechanisms.md` + `docs/PROGRESS.md`）；未提交。

### 3.165 P-064a：Step 3 DESIGN + Step 4 反方复审（3 轮 PASS，2026-12-16）

- **Step 3 DESIGN（[DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)）**：固定 N 最小集（M1→M3 补齐→M7→M2）落码设计——
  - **M1** 新 `core/selection.py`：`ParamDomain` / `HypothesisSpec`（离散域 + `max_candidates` + `max_rounds=1`；确定性枚举、超限展开前拒绝、16 hex 指纹）；绑定 `run_param_grid` 时与 `HypothesisSpec.expand_candidates()` 全等校验（重数敏感）；旁路拒绝**窗口键** `PREREG_FORBIDDEN_PARAM_KEYS=("start_date","end_date")`（防 `_apply_params` 绕过确认集守卫）；因子批绑定显式拒绝。
  - **M2** 同模块：`Preregistration`（假设类 + N 预算 + 指标 + 确认集区间 + 创建日）+ `prereg_fingerprint`（64 hex）/ `write_preregistration`（不可覆盖 + tmp+replace）/ `load_preregistration`（schema+hash 重算，篡改/损坏/缺键→`PreregError`）/ `ensure_search_before_confirmation`（严格 ISO 日期；`end_date` 必须显式；`end_date < confirm_set.start`；`start_date` 可 None）/ `ConfirmationLedger`（`confirm_access.jsonl` 每次读盘、`consume` 一次性、二次同 hash→`ConfirmationAlreadyUsedError`、坏行→`PreregError`）。
  - **M3** `core/trial_ledger.py` 加法：`SearchProvenance`；`SearchOptions` +`provenance`/`prereg_path`；`TrialRecord` +6 可选字段（`code_hash`/`model_version`/`prompt_hash`/`temperature`/`data_slice`/`prereg_hash`）；`append` 仅在非 None 时写新键；`provenance_active` 门控（旧 `SearchOptions()` 路径仍 12 键）；`data_slice` 按 trial cfg + `data_fp` 缓存派生（网格改 `factor_files`/`data_dir` 不失真）；CSV 9 列/summary 9 键不变。
  - **M7** 新 `core/negative_control.py`：`run_leakage_oracle`（复用 `core.lookahead.check_lookahead`：leaky=`detected` & safe=`no_difference` → `passed`；全 0/全 NaN 退化 → fail-closed；非零常数 10.0 经 perturb×1.5 仍 detected 披露；perturb 变体即「未来扰动测试」）；`run_placebo_audit`（零漂移正态收益 + 选最优 + `deflated_sharpe_ratio`；假阳性=DSR≥1−α；`n_finite==n_experiments` 且 rate ≤ α+3√(α(1−α)/n)；0<α≤0.5；默认 200×8×250 实测 0/200、0.19s）。
  - 规模：`core/selection.py`≈330 行、`core/negative_control.py`≈210 行、`trial_ledger.py` +70/−5、`batch_backtest/engine.py` +90/−8；新测试 2 文件 19 例（T-1..T-19，14+5）；**零新依赖**；不改 `core/trials.py` / `validation.py` / `oos.py` / `lifecycle.py` / `walk_forward.py` / `engine_v2.py` / `lookahead.py`。门禁目标：collect **1994** / T-2 **19 passed** / 全量 **1993+1** / mypy **175·0** / black **377** / golden 25 / lint 3 kept / lock 0。
- **Step 4 反方独立复审（3 轮，只读 general-purpose 子代理 + 仓外自写探针 `%TEMP%\p064a_step4\`）**：
  - 第 1 轮 **FAIL**：**3 P1 / 2 P2 / 12 P3**（P1-1 旧 `SearchOptions()` 多 `data_slice` 键；P1-2 非零常数并非 fail-closed（零/NaN 才是）；P1-3 网格 `end_date` 覆盖绕过窗口守卫；P2-1 `data_fp` base 级失真；P2-2 placebo 全 NaN fail-open；P3×12 含日期严格性/关键字名/读盘/预检/夹具等）。
  - 作者全落回 → 第 2 轮实质修订全过，但发现编辑残留 **NEW-P1**（§3.2 旧段重复矛盾）+ 5 新 P3 → 删除重复段并落回 5 P3 → 第 3 轮 **PASS（0 P1 / 0 P2 / 0 P3，放行 Step 5）**。详见 [DESIGN_p064a §12](DESIGN_p064a_selection_bias_fixed_n.md)。
- **零代码**：本步仅新增 `docs/DESIGN_p064a_selection_bias_fixed_n.md` + 本段 + §1.4 P-064/P-064a 行状态更新；未运行测试（文档层，E5 披露）；未提交。

### 3.166 P-064a：Step 5-10 实施、TDD、审计与收口（2026-12-16；代码未提交）

- **Step 5-6 IMPL**：[IMPL_p064a](IMPL_p064a_selection_bias_fixed_n.md)（C-1..C-5 / S0-S4 / 13 接口 / 测试映射 / 10 行低效排除 / DV-1..3 / N-1..8）；Step 6 实施复审 PASS-WITH-COMMENTS（0 P1 / 1 P2 / 6 P3 全落回 §12）。
- **Step 7-8**：[CHECKLIST_p064a](CHECKLIST_p064a_selection_bias_fixed_n.md)（R1-R7 / C-1..C-5 / INV-12 / T-19 / L10 / T-R8 / G1-G9 / N-8 / DOC4）；Step 8 一致性 0 P1 / 0 P2。
- **Step 9 TDD 落码（S1 红 → S3 绿）**：
  - C-1 `core/selection.py` **518 行**（M1 有界假设类 + M2 预注册/确认集/账本；仅 stdlib+numpy）；C-2 `core/negative_control.py` **185 行**（M7 泄漏 oracle + 安慰剂审计；复用 `core.lookahead` / `core.trials`）；C-3 `core/trial_ledger.py` **+44/−0**（`SearchProvenance` / `SearchOptions` +2 / `TrialRecord` +6 可选字段 / `append` 省略 None 新键）；C-4 `batch_backtest/engine.py` **+94/−4**（`_run_search(..., kind)` / `prereg_path` fail-fast / `provenance_active` 门控 / per-trial `data_fp` 缓存）；C-5 `tests/test_p064a_fixed_n_selection.py` **880 行 / 14 例** + `tests/test_p064a_negative_control.py` **190 行 / 5 例**。
  - S1 红态：**2 errors / 0 collected / exit 2**（`ModuleNotFoundError: No module named 'core.selection'` / `'core.negative_control'`）；落码后 **19 passed**（首跑 34.30s；断言增强后 51.84s；Step 10 修复后复跑 44.96s）；DV-4 如实登记未单独运行 S2 中间态。
  - 门禁：collect **1975 → 1994** / 本批 **19 passed**（Step 10 修复后 44.96s）/ **全量首跑 1993 passed + 1 skipped（374.24s）；Step 10 修复后终态复跑 1993 passed, 1 skipped, 410 warnings in 523.86s** / mypy **175 files 0** / black **377 unchanged**（锁定 26.5.1）/ lint **3 kept, 0 broken** / `uv lock --check` exit 0（Resolved 124）/ 新模块覆盖 **selection 98%**（324 stmts / 8 miss）、**negative_control 98%**（100 stmts / 2 miss）（Step 10 修复后复测）/ `-k golden` **25 passed** 零重录（Step 10 修复后 25.37s）；T-R 回归（p062 16 / batch 6 / u_p051b_8 16 / p051c_oos 11 / lookahead 27 / validation 4 + watermark 10 / walk_forward 6 + engine 6）全绿；禁改核心文件 diff 空（`core/trials.py` / `validation.py` / `oos.py` / `lifecycle.py` / `walk_forward.py` / `walk_forward_engine.py` / `lookahead.py` / `engine_v2.py` 零改动）。
- **Step 10 独立审计（ADD 四阶段 + RULE-5 定点复审）**：只读 general-purpose 子代理 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 10 P3）**；2 P2 全修（`_HASH_RE`/`_DATE_RE` 改 `\A...\Z` 堵 `consume` 尾随换行绕过；`load_preregistration` 捕获 `UnicodeDecodeError` 统一转 `PreregError`）；P3 全落回（`ParamDomain` 仅 list/tuple、`metric` 先 `isinstance(str)`、`kind` 循环变量改名 `error_category`、非 grid 检查前移至 `if not units` 之前 + T-4 空列表断言、测试断言补强、文档/CODE_WIKI 收口、建行 U-P064a-1/2 与 O-P064a-3）；终态读数见 [CHECKLIST_p064a §10/§10.1/§12](CHECKLIST_p064a_selection_bias_fixed_n.md)。
- **诚实边界**：泄漏 oracle 为抽样（继承 `core.lookahead.BOUNDARY`，非全时点无泄漏证明）；安慰剂为统计层（端到端仅 T-19 单夹具）；确认集 `consume` 尚未接入生产 holdout 入口（U-P064a-1，留 P-064b）；`code_hash` 等 4 字段由调用方提供（U-P064a-2）；混型域 `_param_id` 撞键残余（O-P064a-3，与 O-P062-8 同型）。
- **范围**：P-064b（嵌套 walk-forward / purge / embargo / 三类证据行 / 稳健分 / 五项门槛）与 P-064c（M4/M5/M6/M8）未建行、零实现；零新依赖。
- **提交**：未提交（提交/推送需用户显式授权）；工作树改动 = `CHANGELOG.md` / `batch_backtest/engine.py` / `core/trial_ledger.py` / `docs/CODE_WIKI.md` / `docs/PROGRESS.md` + 新文件 `core/selection.py` / `core/negative_control.py` / 四份 P-064 文档 / 两份新测试。
- **RULE-5 异构独立复审（用户指令 2026-12-16）**：独立只读子代理（未读作者探针、自写探针 `%TEMP%\p064a_review\` 12 组、门禁独立重放逐项一致；异质性局限如实披露 = 同会话同基座）裁定 **PASS-WITH-COMMENTS（0 P1 / 1 新 P2 / 3 P3）**；**F1**（新 P2）`ConfirmationLedger.records()` 非 UTF-8 读入 `UnicodeDecodeError` 逃逸 → `except (OSError, UnicodeDecodeError)` 修复 + T-10 双断言，修复后 19 passed（36.07s）/ mypy 175·0 / collect 1994 / black 377 复测全绿；**F2/F3/F4**（P3）→ [DESIGN_p064a §9 O-4/O-5/O-6](DESIGN_p064a_selection_bias_fixed_n.md)（prereg 域键未验可应用 / 残留 prereg.json 目录混合态 / write_preregistration TOCTOU）；详见 [CHECKLIST_p064a §12.1](CHECKLIST_p064a_selection_bias_fixed_n.md)。
- **提交与推送（2026-12-16，用户显式授权）**：提交 `eefb781`（feat(p064a)，13 files +4460/−8，含 F1 修复与四文档）并推送 `origin/master`（`f6eb4b0..eefb781`）；工作区干净。

### 3.167 P-064b：嵌套 walk-forward 增量 Step 1 调研（2026-12-16）

- **触发与判档**：用户「继续 P-064b」。**T1**（拟改 `core/` 运行时：新嵌套执行器 + splitter/证据/发布门槛；本步零代码改动）。基线 `eefb781`（P-064a 收口后干净树；collect 1994 / 全量 1993+1 / mypy 175·0 / black 377 / golden 25）。
- **Step 1 产出（[RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)）**：
  - **E3 事实 24 条（F-01..F-24，@`eefb781`）**：`WalkForwardSplitter` 仅 train→test purge、无 embargo/折间互斥（F-02/F-03）；滚动 train 覆盖前折 test、尾部 break 静默丢弃、`train_dates` 用 `freq="B"` 重建（F-01/F-03）；`WalkForwardEngine` 空壳（F-05）；`OOSReport` 9 字段、`evaluate_strategy` 单次 `run_engine` + 切段、`WindowOutcome` 未使用、`skipped_windows` 只有 label 无原因（F-06..F-09）；`run_engine` 只返回 `portfolio_value`，`additional_info["execution_stats"]["total_trades"]` 未回传、`trades.csv` 临时目录销毁（F-10/F-12）；`MetricsResult` 无交易数（F-11）；`StageEvidence` 11 字段/`ReadinessCriteria` 7 参默认 0.8/0.25/50/`evaluate_gate` 仅 aggregate（F-13..F-15）；`out_of_sample.used_in_this_run` 恒 False 无 nested 声明（F-16）；P-064a `core/selection.py` 518 行可复用（F-17）；`SearchOptions`/`TrialRecord` 无 fold/evidence 字段、`ConfirmationLedger` 生产零调用（F-18）；全局 `run_param_grid` 无 fold 语义（F-19）；`Strategy` Protocol 无按折 fit/select（F-20）；`core/` grep `nested/embargo/robust_score/ReleaseGate/FoldEvidence` **0 命中**（F-21）；测试面计数（F-22）；TSP P1-C T3 附录（F-23）；既有契约锁 L1-L8（F-24）。
  - **E2 探针 5 组（仓外 `%TEMP%\p064b_step1\probe_p064b.py`，零仓内写入）**：**P01** 300 日 60/20/5/step20 → 11 窗，`w1.train ∩ w0.test`=15 日，purge 5 索引步=8 日历日，尾部丢 15 日，非规则日历重建 33 vs 实际 30；**P02** 120 日×12 标的 40/20/2 → `run_engine_calls=1`，9 字段，无 robust/evidence，引擎 `total_trades=767` 未暴露；**P03** outer 120/30/5 → 5 窗且 w1.train∩w0.test=25 日，inner 60/20/5 → 2 窗重叠 15 日，非重叠 step155 → 仅 1 窗；全局 search 记录 12 键无 fold/evidence；**P04** lifecycle gate sharpe 0.9→GO target paper、0.6→RECYCLE reason oos_sharpe，无 fold/trades 字段；**P05** `HypothesisSpec` 2×2→4 候选、prereg 往返相等、`ConfirmationLedger.consume` 一次后二次抛 `ConfirmationAlreadyUsedError`。
  - **外部来源 10 行（9 T1 + 1 T3）**：S1 Cawley & Talbot 2010；S2 sklearn nested CV（明引 S1，不计独立）；S3 skfolio Model Selection；S4 López de Prado 2018（目录级）；S11 Varma & Simon 2006 DOI `10.1186/1471-2105-7-91`；S12 Wright 2026 `arXiv:2601.07852v1`（nested walk-forward 三角色）；S13 Pham et al. 2026 `arXiv:2603.09219v1`（purged rolling WFA / majority-pass + catastrophic veto / trade-count filter / drawdown cliff）；S14 Sheppert 2026 `arXiv:2602.00080v1` + JRFM 19(1):60 DOI `10.3390/jrfm19010060`（一致性/下行风险/9 段 walk-forward）；S15 sklearn `TimeSeriesSplit` gap 官方文档；S10 TSP P1-C 为 **T3 转引**（上游 `docs/mining.md` 不在仓内，U-P062-1）。**F3**：无通道失败；S12/S13 正文部分回读/S14 摘要级/S4 目录级已披露。
  - **关键结论 K-1..K-7**（每条 ≥2 独立来源且 ≥1 T1）：嵌套 CV 减偏（K-1）；时间序列 gap/purge/embargo（K-2）；嵌套 walk-forward 三角色与 OOS 锁参（K-3）；fold 级门 + majority-pass + 灾难否决（K-4）；稳健目标/排序反转（K-5）；交易数属执行层统计且当前 OOS 未暴露（K-6）；默认值/权重/门槛为协议参数、T3 不照抄（K-7）。
  - **缺口 G-1..G-12**（P1：G-1 嵌套执行器 / G-2 splitter 泄漏与 embargo / G-3 三类证据行与稳健分 / G-4 五项门槛；P2：G-5 跳过/null / G-6 声明不联动 / G-7 cross+fold ledger / G-8 P-064a 接口 / G-9 按折选择协议 / G-10 交易数出口 / G-11 测试零覆盖；P3：G-12 性能成本）；**方案 B-1..B-9**（倾向 B-1a 新模块、B-2a 新 purged splitter、B-3a 通用候选协议、B-4a FoldEvidence/NestedReport/robust_score、B-5a 独立 ReleaseGate、B-6a skipped+null、B-7a 不改声明层、B-8 待裁决、B-9a 参数化不照抄 T3）；**未决 U-P064b-1..11**。
  - **Step 2 独立复审（PASS-WITH-COMMENTS：0 P1 / 0 P2 / 4 P3 全落回）**：独立只读子代理（未读作者探针 `%TEMP%\p064b_step1\`，自写探针 `%TEMP%\p064b_step2\`；同会话同基座非异构如实披露）逐条核对 E3 **24/24 命中**、重放 E2 P01-P05 **零差异**、F4 **10/10 已验证**（无元数据错配、无摘要级冒充全文、T3 未当 T1）；4 P3 全落回：R-1 `_run_search` 行号 `336-474→336-564`；R-2 §3 结论 G 编号与 §6 对齐（G-2/G-1·G-3·G-4·G-10/G-1·G-2·G-7/G-4）；R-3 U-P064a-1 引用改 `PROGRESS §1.4` + `DESIGN_p064a §9`（保留 CHECKLIST §12.1 建行源）；R-4 B-4a/B-5a 标注「候选默认（T3/协议参数，待 U-P064b-4/5 + B-9a 裁决）」并清 `R-?` 占位。放行 Step 3（见 [RESEARCH_p064b §11](RESEARCH_p064b_nested_walk_forward.md)）。
  - **零代码**：本步仅新增 `docs/RESEARCH_p064b_nested_walk_forward.md` + 本段 + §1.4 P-064b 行 + [RESEARCH_p064 §1.4/下游](RESEARCH_p064_selection_bias_mechanisms.md) 状态同步；未运行测试（纯文档，E5 披露）；未提交。
- **Step 3 DESIGN（[DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)）**：单一新模块 `core/nested_walk_forward.py`（splitter/证据/稳健分/orchestrator/默认评估器/ReleaseGate）+ `core/oos.py` 加法 `run_engine_with_trades`（`_execute_engine(include_trades=False)` 保旧 `run_engine` 轨迹不变）；D-1..D-14 / INV-1..INV-12 / 接口 16 项 / T-1..T-20（2 测试文件 20 例）/ L1..L10 / R-1..R-8 / N-1..N-8 / O-1..O-5 + U-P064b-1..11 映射表；目标终态 collect **2014** / 全量 **2013 passed + 1 skipped** / mypy **176 files 0** / black **380 unchanged** / 本批 **20/20** / golden **25**。
- **Step 4 反方复审（PASS-WITH-COMMENTS 0 P1 / 6 P2 / 8 P3 全落回）**：独立只读子代理（未读作者探针 `%TEMP%\p064b_step1/2`，自写探针 `%TEMP%\p064b_step4\`；同会话同基座非异构披露）。6 P2 全落回：P2-A `NestedReport` 证据事实源/快照字段/派生属性唯一语义；P2-B `FoldEvidence` 跨字段约束（metrics None ⇔ skipped_reason 非空，trades=None）与 `_interpret` 统一；P2-C `ReleaseDecision.to_dict()` 非有限归一 None + report aggregate 有限性；P2-D INV-3 限定 orchestrator 协议边界 + 默认评估器全样本切片边界披露；P2-E 修正 D-14/B-7a 引用、L1-L10 统一、补 O-5 与 U 映射表；P2-F `BacktestFoldEvaluator` 使用 `signal` 参数 + strategies 校验。8 P3 全落回（尾部 n=84/85/90 精确语义、`skipped_folds` 派生去重、`skipped_reason` 词表约定、valid=0 reasons 精确元组、`_execute_engine(include_trades=False)` 旧路径零触碰、测试补 invalid_metrics/total_return/partial trades/NaN 序列化/小夹具、非 Series pv 协议错误等）。放行 Step 5（详见 DESIGN §12）。
- **Step 5 IMPL（[IMPL_p064b](IMPL_p064b_nested_walk_forward.md)）**：C-1 `core/nested_walk_forward.py`（≈520 行，16 接口）；C-2 `core/oos.py` 加法出口 `run_engine_with_trades` + `_execute_engine(include_trades=False)` 内部委托（旧 `run_engine` 行为/异常逐字不变）；C-3 两测试文件 20 例（T-1..T-20）；S0-S4；低效排除 10 行；DV-1..DV-4；N-1..N-8 完整机械检查表（§9）；版本核验表（§10，Python 3.12.11 / numpy 2.4.6 / pandas 3.0.3 / scipy 1.17.1 / pytest 9.0.3 / mypy 2.4.1 / black 26.5.1 / uv 0.11.14，基线 `eefb781`）；外部复用 §11。目标终态 collect 2014 / 全量 2013+1 / mypy 176·0 / black 380 / 本批 20/20 / golden 25。
- **Step 6 实施复审首轮 FAIL（1 P1 / 9 P2 / P3）→ 全部落回**：独立只读子代理（未读作者探针，自写探针 `%TEMP%\p064b_step6\`；同会话同基座非异构披露）。P1-1 `_eval_cached` 缓存键缺 `candidate_id`（跨候选串用）→ inner/outer/cross/benchmark 键全部含 `cid`；P2-1 `FoldEvidence` frozen `kind` 用 `object.__setattr__`；P2-2 `FoldEvaluation.__post_init__` 校验；P2-3 定义 `_validate_weights` + values 拒 bool/NaN/Inf；P2-4 aggregate 非有限抛 `NestedWalkForwardError` + `NestedReport.evaluate_release_gate` 方法体；P2-5 类型收窄/`_extract_trades` 防御/移除未用 import；P2-6 评估器 `pv.index` 单调校验、`__call__` 先 `_prepare`、`trade_dates` 一次解析缓存、T-13 patch 目标；P2-7 T-14 夹具固定 `min_history=5` + 2 策略 + 去零成本断言；P2-8 T-15/T-18/T-19 精确口径；P2-9 §9 完整守卫表 + §10 版本核验表 + 编号 §11/§12 收口；P3（低效表 #2/#7/#9、`FoldEvidence.to_dict` 有限校验、`FoldSkip.to_dict` 键、交叉引用）同步落回并同步 DESIGN §3.2/§3.3/§3.5。**第 2 轮复验 PASS（0 P1 / 0 P2）**：确认 P1-1/P2-1..P2-9 真实落回且自洽；剩余 3 P3（DESIGN T-19 负 trades 矛盾、IMPL 低效表 #1 旧元组、`skipped_tail_count` 0 窗措辞）+ 3 对齐注记（DESIGN T-6 命名、`SKIPPED_REASONS` 用途注记、`_execute_engine` 签名一致）已即时修齐 → 放行 Step 7（详见 IMPL §12.4）。
- **Step 7 CHECKLIST（[CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)）**：DoR R1-R7；C-1..C-4；INV-1..INV-12；T-1..T-20（文件 A 16 + 文件 B 4）；L1..L10；T-R1..T-R9；G1..G9（collect 2014 / 全量 2013+1 / mypy 176·0 / black 380 / 本批 20/20 / golden 25）；N-1..N-8 命令化（与 DESIGN §9 逐字一致）；DOC1..DOC5；DV-1..DV-4；§10 实测记录待 Step 9-10 回填（RULE-1 禁预填）。
- **Step 8 一致性校验（PASS 0 P1 / 0 P2 / 1 P3 落回）**：四文档交叉对齐（RESEARCH_p064b → DESIGN D-1..D-14/INV-1..INV-12/接口 16/T-1..T-20/L1..L10/R-1..R-8/N-1..N-8/O-1..O-5 → IMPL C-1..C-4/S0-S4/接口 16/低效 10/DV-1..DV-4/N-1..N-8/版本核验表 → CHECKLIST 100 匹配行 = 标题 12 + 表行 88）；计数 57=14+12+10+8+5+8（DESIGN 表行）与 T 20、IMPL 21（C4+DV4+N8+S5）自洽；算术 1994+20=2014 / 1993+20=2013(+1 skipped) / 175+1=176 / 377+3=380 / 20/20 / golden 25 四文档一致；派生需求登记（`DEFAULT_ROBUST_WEIGHTS`/`SKIPPED_REASONS` + 私有辅助均源自 DESIGN 已声明行为）；P3 落回：DESIGN §7 T-14 补 `min_history=5`（warmup=6，inner test idx 22–31 有效）+ 2 个简单等权策略，与 IMPL/CHECKLIST 对齐。放行 Step 9（详见 CHECKLIST §11）。
- **Step 9 TDD 落码**：S1 先落两测试文件 → `pytest tests/test_p064b_nested_walk_forward.py tests/test_p064b_release_gate.py -q -p no:cacheprovider` **2 errors / 0 collected / exit 2（1.06s；`ModuleNotFoundError: core.nested_walk_forward` ×2，DV-1 吻合）**。S2 落 C-2 `core/oos.py`（`_execute_engine(include_trades=False)` 保持旧 `run_engine` 调用轨迹/异常面；`_extract_trades` 空表 8 列/非 DataFrame 抛 `LifecycleError`；`run_engine_with_trades`；`__all__` 追加）+ C-1 `core/nested_walk_forward.py`（15 接口：splitter 真实切片 + purge/embargo + 尾部状态；FoldEvidence/FoldSkip/robust_score/NestedReport；ReleaseGate 五项 inclusive/fail-closed；orchestrator inner→outer 一次 + cross + benchmark + skipped；BacktestFoldEvaluator 全样本因果回测切片基准）。S3 首跑 11 failed/9 passed（本地迭代：FoldEvidence 跨字段判等写反、T-1 索引写法、T-14 `pv` 索引触发 DV-3）→ 修正后 **20 passed in 13.76s**。**DV-3 触发并处置**：真实引擎 `pv` 在末交易日追加重复快照（180 日夹具 `len=181`，尾部两行同日）→ `_prepare` 改为「单调递增 + 前 `len(dates)` 项逐位等于 `trade_dates` + 尾部仅允许与末日相等的重复（Step 10 P3-1 收紧至至多 1 条，见下）」，T-13 增尾部重复用例、T-15 增索引断言，DESIGN §3.5/§7 + IMPL §3.2/§5/DV-3 同步。S4 门禁：collect **2014**（+20）；本批 **20 passed**；全量 **2013 passed + 1 skipped**（396.17s；首次与并发测试同跑出现 pytest `INTERNALERROR` 于 `test_p059_metamorphic`，单测 17 passed、独立重跑全量全绿）；mypy **176 files 0**；black **380 unchanged**（锁定 26.5.1）；lint **3 kept, 0 broken**（100 files/216 deps）；`uv lock --check` exit 0（124 packages）；新模块覆盖 **96%**（554 stmts/21 miss；全量未重采，E5 披露）；golden **25 passed** 零重录；T-R 合并 **117 passed**（151.88s）；N-1..N-8 全通过（禁改 12 路径 diff 空、`core/oos.py` 仅加法、依赖 diff 空、grep 0、改动面仅 C-1..C-4+文档、既有测试零 diff、无占位）。**未提交**。
- **Step 10 ADD 四阶段审计 + RULE-5 定点复审（PASS-WITH-COMMENTS：0 P1 / 0 P2 / 5 P3 全落回）**：独立只读 general-purpose 子代理（未读作者探针，自写探针仅 `%TEMP%\p064b_step10\`；仓内零修改）裁定 PASS-WITH-COMMENTS；独立重放 collect **2014** / 本批 **20 passed** / golden **25** / mypy **176·0** / black **380** / lint **3 kept** / lock exit 0 / T-R **117 passed** / 新模块覆盖 **96%**（与作者读数一致）；全量未重放（如实披露，作者终态 2013+1 skipped 416.97s）。ADD 四阶段：需求追溯（D-1..D-14/INV-1..INV-12/接口 16/T-1..T-20/L1..L10/N-1..N-8/O-1..O-5 全落地、签名逐项一致）；不变式独立探针（splitter fuzz、聚合对拍 50 组、cache 键隔离、gate fail-closed、多 cross 顺序、全 skip benchmark）0 违约；测试非空壳/非自证；范围守卫 grep 0、禁改面 diff 空、`core/oos.py` 仅加法+委托、旧路径不触碰 executor/trade_log。5 P3 落回：**P3-1** DV-3 尾部重复收紧为至多 1 条且=末日（`core/nested_walk_forward.py:1003-1005`），非日期索引/非末日额外项/>1 重复均域错误，切片与 `_segment` 同口径说明入 DESIGN §3.5/IMPL §3.2；**P3-2** 测试加固（不新增测试函数，保持 20 例）：T-8 增 4 折×3 候选多 cross 声明顺序（8 条 cross 精确顺序 + 24 唯一调用）、T-7 自定义 `robust_weights=(0.5,0.5)`、T-13 `tradable` 透传与尾部越界拒绝、T-6 `NestedReport` 非法类型、T-11 `FoldEvaluation` 构造校验、T-17 gate 非法 data/criteria、T-20 `ReleaseDecision` 非法类型；**P3-3** `robust_score` 非可迭代包装、`ReleaseDecision.__post_init__` 轻量类型校验、`_prepare` 索引/date 解析域错误（DESIGN §3.4/IMPL §3.2 同步）；**P3-4** IMPL `_validate_candidate_inputs` 伪码去多余 `robust_weights` 参数（实际 6 参）、DESIGN §3.6 补 `_extract_trades` 非 DataFrame → `LifecycleError`；**P3-5** 文档收口（CHANGELOG / CODE_WIKI §13.5 / PROGRESS / RESEARCH_p064 §1.4 / 四文档头部 / CHECKLIST §10-§12）。**Step 10 修复后复跑**：本批 **20 passed**（8.71s；带覆盖 18.16s）；golden **25 passed**（22.52s）；collect **2014**；mypy **176 files 0**；black **380 unchanged**；lint **3 kept, 0 broken**；lock exit 0；T-R **117 passed**（200.31s）；新模块覆盖 **98%**（580 stmts/13 miss：66-67, 97, 152, 260, 262, 450, 554, 633, 742, 745, 988, 993；全量未重采，E5 披露）；全量 **2013 passed + 1 skipped**（416.97s）；终态行数 `core/nested_walk_forward.py` **1029** / `tests/test_p064b_nested_walk_forward.py` **1960** / `tests/test_p064b_release_gate.py` **393** / `core/oos.py` +71/−8。**提交状态：已提交 `0097f7a` 并推送（2026-12-16 用户授权，见下条）**；P-064c / P-064a 修复零夹带；放行 Step 10 完成，P-064b 已收口。
- **提交与推送（2026-12-16，用户显式授权）**：提交 `0097f7a`（feat(p064b)，12 files +5314/−12，含 5 P3 落回与四文档/台账）并推送 `origin/master`（`eefb781..0097f7a`）；工作区干净；终态门禁与上条一致（collect **2014** / 全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / lock exit 0 / 新模块覆盖 **98%** / golden **25** / T-R **117 passed**）。

### 3.168 P-064c：校正深化 Step 1 调研（2026-12-16）

- **触发与判档**：用户「启动 P-064c 立项与 Step 1 调研」。**T1**（拟改 `core/` 运行时：`core/trials.py` / `core/trial_ledger.py` / `core/selection.py` / `batch_backtest/` / 可能新统计件；本步零代码改动）。基线 `25c4ab2`（P-064b 文档收口提交后干净树；代码同 `0097f7a`）；E1 collect **2014**（`pytest tests/ --collect-only -q -p no:cacheprovider` → `2014 tests collected in 15.04s`）；全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / `uv lock --check` exit 0 / golden **25** 沿用 P-064b 终态（纯文档步未重跑全量门禁，E5 披露）。
- **立项**：PROGRESS §1.4 新增 **P-064c** 行；[RESEARCH_p064 §1.4](RESEARCH_p064_selection_bias_mechanisms.md) P-064c 行状态更新为「已建行；Step 1 完成（待 Step 2 复审）」（现状 = Step 1-2 完成，见下条）；RESEARCH_p064 头部下游链补 P-064c 链接；新文档 [RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)。
- **Step 1 产出（[RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)）**：
  - **E3 事实 25 条（F-01..F-25，@`25c4ab2`）**：`core/trials.py` `TrialsContext` 6 标量（manifest 膨胀约束 `:57-60`）/ `evaluate_trials` 直接以 `context.n_trials` 调 `expected_max_sharpe_ratio`（`:269`）/ `TRIALS_METHOD` 9 键注明 `n_trials` 由调用方提供（`:41`）；`core/trial_ledger.py` `TrialRecord` 12+6 字段、`trials.jsonl` 无 returns、CSV 9 列/summary 9 键；`batch_backtest/engine.py` `_run_search` 已算 `snapshot_returns`（`:440`）但只留标量 Sharpe；`core/nested_walk_forward.py` `NestedReport`/`FoldEvidence` 无收益序列、`FoldEvaluation.pv` 私有缓存；`core/oos.py` `run_engine_with_trades` 可产出 `(pv, trades_df)`；`core/selection.py` `HypothesisSpec.max_rounds=1` 文案指向 P-064c M6（`:153-160`）、`ConfirmationLedger` 仍无生产调用（D-14）；`agents/strategy_allocator.py` 四类在线分配器可用但 `core/` 无 import；`core/validation.py` 声明 6 键/限制 5 条/水印不变；L1/L5/L6/L7 测试锁 16/4/10/16 例 + `test_p064a` 14+5 + `test_p064b` 16+4 + `test_strategy_allocator` 13；全仓 collect 2014 / golden 25。
  - **E2 探针 6 组（P01-P06，仓外 `%TEMP%\p064c_step1\probe_p064c.py` / `probe_out.txt`，仓内零写入）**：**P01** `evaluate_trials` 无 `N_eff`，`n_trials=2/10` → sr0 0.025987767214/0.078729915067、dsr 0.618001548129/0.389667940030、`n_trials=1`→`insufficient_trials`；**P02** ledger 12 键/9 列/9 键无 returns，真实 3-trial 搜索 6.27s 后 `has_per_trial_returns_in_ledger=False`、`additional_info["trials"]` 7 键；**P03** hedge/ftrl/ucb/thompson 均权重和 1.0、report 5 键（路线②现成）；**P04** `HypothesisSpec(max_rounds=2)` 抛 `HypothesisError`「P-064a 仅支持 max_rounds=1（自适应多轮属 P-064c M6）」；**P05** `run_engine_with_trades` pv_len 41（日历 40+末日重复）、returns_len 40、trades 154×8 列；`NestedReport.to_dict()` 9 键无收益；`FoldEvidence` 8 字段；**P06** 声明 10 键/`multiple_testing` 6 键/`out_of_sample.used_in_this_run=False`/限制 5/水印 applied→required False。警告（universe 快照缺失、BUY 现金不足、未指定因子文件）均已披露。
  - **外部来源 16 行（**16 T1**；S1/S2 复用 P-064/P-062 已核，S3-S16 本批新增）**：S1 DSR (Bailey & López de Prado 2014, DOI 10.3905/jpm.2014.40.5.094)；S2 SPA (Hansen 2005, DOI 10.1198/073500105000000063)；S3 López de Prado & Lewis 2019 (DOI 10.1080/14697688.2019.1622311)；S4 White 2000 (DOI 10.1111/1468-0262.00152)；S5 Romano & Wolf 2005 (DOI 10.1111/j.1468-0262.2005.00615.x)；S6 MCS Hansen-Lunde-Nason 2011 (DOI 10.3982/ECTA5771)；S7 Cover 1991 (DOI 10.1111/j.1467-9965.1991.tb00002.x)；S8 Arora-Hazan-Kale 2012 (DOI 10.4086/toc.2012.v008a006)；S9 SAVI Ramdas et al. 2023 (Stat Sci 38(4):576-601, DOI 10.1214/23-STS894 / arXiv:2210.01948v2)；S10 Vovk & Wang 2021 (DOI 10.1214/20-AOS2020)；S11 Ramdas et al. 2017 (arXiv:1710.00499v1)；S12 SAFFRON (arXiv:1802.09098v2)；S13 Javanmard & Montanari 2018 (DOI 10.1214/17-AOS1559)；S14 Kapoor & Narayanan 2023 (DOI 10.1016/j.patter.2023.100804)；S15 Nosek et al. 2018 (DOI 10.1073/pnas.1708274114)；S16 Mitchell et al. 2019 (DOI 10.1145/3287560.3287596)。深度限制（元数据/摘要/片段级；S14 Cell captcha；S8 Crossref 题名空已用官方页补）逐条披露；F3 通道回退记于 §9（来源层级 0 降级）。
  - **关键结论 K-1..K-7**（每条 ≥2 独立来源且 ≥1 T1）：K-1 M4 有效独立试验数折减与依赖感知检验互补；K-2 M5 三路线成熟且代价不同；K-3 路线②在线集成理论保证（Universal Portfolios/MWU）；K-4 路线③数据窥探检验 + DSR 互补且依赖相关结构；K-5 M6 anytime-valid/online FDR 对可选停止的必要性与代价；K-6 M8 组织门禁/文档化与统计校正互补；K-7 本仓 M4/M5/M6/M8 全缺且前置各异（E3/E2+外部对照）。
  - **缺口 12（G-1..G-12）、方案 9（B-1..B-9，均含 ≥2 T1 锚点覆盖 ≥3 维度）、未决 11（U-P064c-1..U-P064c-11 四元块）**：U-P064c-1 范围（承接 U-8/U-9）、U-2 M4 DSR 加法接口、U-3 收益序列落盘、U-4 `N_eff` 口径、U-5 M5 路线、U-6 M5 输入/输出契约、U-7 M6 时机、U-8 M8 范围、U-9 声明/水印、U-10 依赖/性能/门禁、U-11 与 P-064a/b 接线边界。
  - **范围与诚实边界**：P-064a/b 不重开；PBO/CSCV 与 DSR 公式重写不在范围；TSP 仅思想零代码复制；U-8/U-9 未擅自裁决，留 Step 3 用户/设计裁决；本步仅新增 `docs/RESEARCH_p064c_calibration_deepening.md` + 本段 + PROGRESS §1.4 P-064c 行 + RESEARCH_p064 §1.4/下游；未提交。
  - **Step 2 独立复审（PASS-WITH-COMMENTS：0 P1 / 0 P2 / 7 P3 全落回）**：独立只读子代理（未读作者探针 `%TEMP%\p064c_step1\`，自写探针 `%TEMP%\p064c_step2\`；同会话子代理非异构如实披露）。**E3 25/25 命中**（3 处行号微瑕全落回）；**E2 P01-P06 独立重放一致**（P02b `sr0=0.09831498221406304`/`dsr=0.0003298843917574762` 逐位复现；P03 thompson 因 `ThompsonSamplingAllocator` 用全局 `np.random`（`agents/strategy_allocator.py:567`）夹具欠定 → 归因并补 §3 P03 夹具注记）；**F4 16/16 命中零元数据错配**（arXiv 批量 API 限流 → 降级 abs 页，如实披露）；E1 collect **2014** / golden **25** 复现一致；全量未重放（如实披露）。7 P3 落回：P3-1 F-16 prereg 写入行号拆注（校验 :361-372/写入 :383-387）；P3-2 F-09 返回段止于 :282；P3-3 F-21 区间补 `MeanVarianceAllocator`（:354-655）；P3-4 F-20 测试文件名精确化；P3-5 S15 双日期标注；P3-6 S4/S5/S7 降为月精度；P3-7 §7 B-3c 所引 Berk et al. 2013 补入 §4 **S17**（DOI `10.1214/12-AOS1077`，主会话 Crossref 已核）+ B-3c 引用改 S17 + §9 落回说明（Meucci 注记「未采用」）；附加披露：S11 proceedings 页码补注。详见 [RESEARCH_p064c §11](RESEARCH_p064c_calibration_deepening.md)。**放行 Step 3 DESIGN**。
- **§8 关键未决项补充调研（Step 3 前置，2026-12-16，用户指令）**：新增 [RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（零代码/零测试改动/未提交；基线仍 `25c4ab2`；工作树 4 个文档项）。**外部来源 S18-S30（13 条全 T1，F4 13/13 核验）**：S18 `arch` 9.0.0（PyPI 2026-11-12，NCSA；SPA/RealityCheck、StepM、MCS；默认 `reps=1000`/`block_size=sqrt(T)`/stationary bootstrap；MCS 输入 `T×k` 损失、SPA/StepM 需 benchmark；不在仓依赖）；S19 R `MCS` 0.2.1（CRAN canonical 2026-10-19，GPL-2；index 残留 0.2.0 已披露；Bernardi & Catania arXiv:1410.8504）；S20 OpenQuant `onc` 官方文档（López de Prado & Lewis ONC；页面自述未经人工审阅；seed 依赖/`O(N^3)`/无结构也返回≥2簇/partition 非证据）；S21 Khanna ACM 2026（DOI `10.1145/3858063.3858869`，pp.339-347，2026-11-13；名义 7,776 → 有效 20/160 → DSR 0.995/0.390/0.072；摘要/片段级）；S22 Fed/OCC/FDIC **SR 26-2**（2026-04-17，取代 SR 11-7/SR 21-8；effective challenge/validation 评可靠性+局限/审查 rigor 重于组织结构/局限披露与监控）；S23 MLflow Model Registry 文档（version/alias/tag/annotation；`pre_deploy_checks` 示例）；S24 TF Model Card Toolkit（`model_card.schema.json`；last updated 2023-10-03）；S25 Bioconductor `onlineFDR` 2.22.0（Release 3.24，GPL-3）；S26 PyPI `confseq` 0.0.11（2023-01-26，MIT，自述 early-stage 不稳定，C++14+Boost）；S27 CRAN `safestats` 0.8.9（2026-10-05，LGPL-3）；S28 NumPy `savez_compressed` 文档；S29 pandas `to_parquet` 文档（需 pyarrow/fastparquet）；S30 Li & Ji 2005（*Heredity* 95(3):221-227，DOI `10.1038/sj.hdy.6800717`，`Meff=Σf(|λ|)`）。**补充关键结论 K-8..K-11**（N_eff 无单一 ground truth/外部实现不在零依赖核心/M6 生态 R 主且 Python alpha/组织门禁以 SR 26-2 与文档流程为主）。**仓外探针 Q1-Q3**（`%TEMP%\p064c_supplement\probe_p064c_supplement.py` / `probe_out.txt`，仓内零写入）：Q1 场景A K=60/T=250（offdiag mean 0.3366）名义 60/PR 5.041/Li-Ji 20.0/avg_corr 2.876/ONC 3（3 seeds 一致；ONC 耗时 7.122s→复跑 11.161s，repeat=2×3 seeds，约 2.4-3.7s/seed），同一 best 收益仅改 N_eff：DSR **0.522499→0.669118（Li-Ji）→0.850852（PR）→0.909151（ONC）→0.913467（avg_corr）**；场景B K=20 近同质 PR 1.546/Li-Ji 5.0/ONC 恒 2 但 q 随 seed 变；Q2 100×250 npz_compressed 188.7 KiB/0.010s vs csv 532.0 KiB vs jsonl 901.5 KiB vs parquet(local) 280.8 KiB/0.953s；1000×500 npz_compressed 3745.5 KiB/0.168s vs npz_raw 3965.6 KiB vs csv 10577.5 KiB；`allow_pickle=False` 对 object dtype（strftime 直接转 array）报 ValueError → 要求显式 dtype；Q3 `arch` 缺、`fastparquet` 缺、`pyarrow 26.0.1` 仅可选 `web` 组 `streamlit 1.67.0` 传递（core deps 未声明；pandas 3.0.3 的 pyarrow 仅 extras）→ parquet 排除出核心。**§8.1 修订建议**：U-1 维持 B-8b（M4 收益 sidecar+显式 N_eff 接口、M5 路线② core 协议+调用层适配、M6 延后、M8 流程）；U-2 独立新纯函数保 L1；U-3 sidecar `.npz` compressed+显式 dtype+`allow_pickle=False`（仅有效 trial/不补零；旧 JSONL/CSV/summary 锁不动）；U-4 显式 `n_eff∈[1,n_valid]` fail-loud 最小契约 + Li-Ji/PR/ONC 风格 opt-in 且记录 method/参数/seed + 敏感性披露；U-5 **core 不反向 import agents**（C2 未列 agents 是盲区；Thompson 全局 RNG 需注入/排除）；①/③仅接口预留（SPA/StepM 缺 benchmark 流）；U-6 新独立输入输出；U-7 维持延后；U-8 维持 B-6a 以 SR 26-2 为流程锚点；U-9 默认 B-7a/公开 n_eff 走 B-7b；U-10 零新依赖+新测试独立；U-11 不动 P-064a/b；登记 F-R3-U3-1/U4-1/U5-1/U7-1/U8-1/U9-1 与 O-U-1..6。回写 [RESEARCH_p064c 头部/§8.1/§9/§12](RESEARCH_p064c_calibration_deepening.md)、[RESEARCH_p064 §1.4/下游](RESEARCH_p064_selection_bias_mechanisms.md)、PROGRESS §1.4 P-064c 行；未回改 Step 1-2 的 E3/E2/F4/§11 记录；未重跑全量门禁（纯文档步，E5 披露）；**可选 Step 2b 定点复审，或等待用户裁决 U 项后进入 Step 3 DESIGN**。
- **U-P064c-1..9 裁决（2026-12-16，用户指示）**：逐项采纳补充调研修订建议（[RESEARCH_p064c §8.2](RESEARCH_p064c_calibration_deepening.md)）——U-1 = B-8b（M4+M5 核心、M6 延后、M8 流程；M5 路线② core 协议+调用层适配）；U-2 = 独立新纯函数保 L1；U-3 = opt-in sidecar `.npz` compressed+显式 dtype+`allow_pickle=False`（仅有效 trial/不补零；parquet 排除）；U-4 = 显式 `n_eff` fail-loud + 可插拔估计器（记录方法/参数/seed+敏感性）；U-5 = 路线② core 不反向 import agents/Thompson 注入或排除、①/③仅接口；U-6 = 新独立输入输出不改 NestedReport/ReleaseGate；U-7 = B-5a 延后；U-8 = B-6a（SR 26-2 锚点）；U-9 = B-7a 默认/公开 n_eff 走 B-7b；U-10/U-11 未在本轮裁决、留 Step 3。同步 [RESEARCH_p064c §8.2/§12](RESEARCH_p064c_calibration_deepening.md)、[supplement 头部/§10](RESEARCH_p064c_step3_supplement.md)、[RESEARCH_p064 §1.4/下游](RESEARCH_p064_selection_bias_mechanisms.md)、PROGRESS §1.4 P-064c 行；零代码/未提交；下一步 Step 3 DESIGN。
- **Step 3 DESIGN（2026-12-16，用户指令「执行 Step 3 DESIGN」）**：新增 [DESIGN_p064c_calibration_deepening.md](DESIGN_p064c_calibration_deepening.md)（零代码/未提交；基线 `25c4ab2`；工作树 5 个文档项）。设计核心：**D-1..D-14 / INV-1..INV-12 / 接口 18 项 / T-1..T-24（2 文件 24 例）/ L1..L10 / N-1..N-8 / R-1..R-8 / O-1..O-8**；新 `core/calibration.py`（`CalibrationError`、`TrialReturns`、`trial_returns_from_series`、`write_trial_returns`/`read_trial_returns`、`NeffEstimate`、`estimate_neff`（`li_ji`/`participation_ratio`/`onc` 基聚类）、`compare_neff_estimators`、`deflated_sharpe_ratio_effective`、`NoRegretPolicy`、`NoRegretEnsembleResult`、`run_no_regret_ensemble`）+ 新 `agents/calibration_adapter.py`（`StrategyAllocatorPolicy`，allowlist `hedge/ftrl/ucb/mean_variance`，显式拒绝 thompson/未知）+ `core/trial_ledger.py` 加法 `SearchOptions.persist_returns: bool = False` + `batch_backtest/engine.py` opt-in 捕获有效 trial `returns` 写 `ledger_dir/returns.npz`（compressed、显式 dtype、`allow_pickle=False`、原子写、仅有效 trial/不补零、失败包装 RuntimeError、`n_trials=0` 无 sidecar）；M5 路线①/③仅 §3.8 预留契约不落码；M6/M8/声明水印/P-064a/b 零改。目标终态：collect **2038**（+24）/ 全量 **2037 passed + 1 skipped** / mypy **178·0**（+2 新 py）/ black **384**（+4 新 py）/ lint 3 kept / lock 0 / 新模块覆盖 ≥90% / golden 25 零重录；Q1/Q2/Q3/S18-S30 落入 D-2/D-4/D-5/D-12。回写 [RESEARCH_p064c 头部/§12](RESEARCH_p064c_calibration_deepening.md)、[supplement §10](RESEARCH_p064c_step3_supplement.md)、[RESEARCH_p064 §1.4/下游](RESEARCH_p064_selection_bias_mechanisms.md)、PROGRESS §1.4；未跑门禁（纯文档步，E5 披露）；**待 Step 4 反方复审**（不得预填通过）。
- **Step 4 反方独立复审（2026-12-16，用户指令；PASS-WITH-COMMENTS：0 P1 / 0 P2 / 4 P3 全落回）**：独立只读 general-purpose 子代理（同会话同基座 GLM-5.3-Flash **非异构**如实披露；未读作者探针 `%TEMP%\p064c_supplement\`/`p064c_step1\`/`p064c_step2\`，自写探针仅 `%TEMP%\p064c_step4\`，仓内零修改）。**A-G 清单全过**：A 裁决承接（U-1..9 忠实落地、U-10/11 未被错误关闭）；B E3 事实引用逐一命中（engine `:440/497-498/499/512/539`、allocator `:567/788/806-839`、trial_ledger `:127-134`、trials `:185-196`、lifecycle `:496`、C2 未列 agents、agents 14 文件、pyarrow 仅 streamlit 传递）；C 可实现性探针 7 组全过（npz 句柄写/5 键 roundtrip/object dtype 拒绝；SearchOptions 末尾字段位置参不变+bool 校验；INV-3 等价逐位 n=5/10.0/5.5×rf=0/0.03/252；谱夹具 λ=[3.7,0.1,0.1,0.1] Li-Ji=2.0 PR=16/13.72 精确恢复；KMeans n_init=1/random_state 合法；适配器对拍 hedge/ftrl/ucb/mean_variance 逐位相等；setflags(write=False)）；D 契约锁实测 collect 16/11/29/6/4/10/16/9+25/6/39 与 2038/2037+1/178/384 计数自洽；E 守卫可机械执行；F 无归因扭曲（T4 线索仅作拒绝理由）、D 表被拒替代 ≥2 全达标、M5 权重序列不冒充回测净值；G 内部一致（接口 18/裁决表=承接表/schema↔T-10/T-11/目标三处一致）。**4 P3 当轮全落回**：P3-1 T-5 ONC 预期值改「固定夹具+seed 在 Step 9 实测校准，不作跨 seed 硬断言」（探针 seed=0/20261216→k=2、seed=42→k=4）；P3-2 §2 scipy 依赖改「仅 `spatial.distance.cdist`，特征值用 `numpy.linalg.eigvalsh`」；P3-3 N-3 grep 词表统一加 `\b` 词边界（防 `search_id` 含 arch 误报）；P3-4 T-3 改 pytest.approx 容差（浮点 2.0000000000000004 量级）。登记于 [DESIGN_p064c §13](DESIGN_p064c_calibration_deepening.md)；复审复现 collect **2014**/golden **25** 一致；全量/mypy/black/lint/lock 未重放（如实披露）。**放行 Step 5 IMPL**。
- **Step 5 IMPL（2026-12-16，用户指令「执行 Step 5 IMPL」）**：新增 [IMPL_p064c_calibration_deepening.md](IMPL_p064c_calibration_deepening.md)（零代码/未提交；基线 `25c4ab2`；工作树 6 个文档项；collect 实测 2014/5.06s）。C-1 `core/calibration.py`（≈430 行：`TrialReturns`/`NeffEstimate`/`NoRegretEnsembleResult` + sidecar 读写 + `estimate_neff`（li_ji/participation_ratio/onc 懒加载 sklearn）/`compare_neff_estimators`/`deflated_sharpe_ratio_effective` + `NoRegretPolicy`/`run_no_regret_ensemble`）；C-2 `agents/calibration_adapter.py`（≈90 行：`StrategyAllocatorPolicy` allowlist hedge/ftrl/ucb/mean_variance，拒绝 thompson/未知）；C-3 `core/trial_ledger.py` 加法 `SearchOptions.persist_returns: bool = False` + `__post_init__`；C-4 `batch_backtest/engine.py` opt-in（`:444-449` 收集有限 trial `returns`，`:497-498` 后写 `returns.npz`，失败 `RuntimeError` 前缀、失败在 finalize 前、`n_trials=0` 无 sidecar）；C-5 两测试文件 24 例。S0-S4 TDD；接口 18 项含签名+回退点；T-1..T-24 映射+夹具表（谱夹具 DCT-II/固定 seed/engine 小夹具 20 日×4 标的）；T-R L1-L10；G1..G9 目标 collect 2038/全量 2037+1/mypy 178·0/black 384/lint 3/lock 0/覆盖≥90%/golden 25；低效排除 10 行；DV-1..DV-5；N-1..N-8 保真；§10 版本核验（Python 3.12.11 / numpy 2.4.6 / pandas 3.0.3 / scipy 1.17.1 / sklearn 1.9.0 / pytest 9.0.3 / mypy 2.4.1 / black 26.5.1 / uv 0.11.14）；§11 外部复用五节（`决策: Build` ONC 基聚类、`决策: Adopt` 既有依赖 API、`决策: Adapter` 仓内 manager；arch/R MCS/OpenQuant 扫描拒绝）；§12 Step 6 待执行（未预填）。回写 DESIGN/RESEARCH/supplement/PROGRESS；未跑全量门禁（纯文档步，E5 披露）；**待 Step 6 实施复审**。
- **Step 6 实施复审（2026-12-16，用户指令；PASS-WITH-COMMENTS：0 P1 / 0 P2 / 3 P3 全落回）**：独立只读 general-purpose 子代理（同会话同基座 GLM-5.3-Flash **非异构**如实披露；未读作者探针 `p064c_supplement/step1/step2/step4`，自写探针仅 `%TEMP%\p064c_step6\`，仓内零修改）。**A-G 清单全过**：A 接口 18 签名逐字一致/T-1..T-24 映射一致（含 Step 4 P3-1/P3-4 承接）/目标终态三处一致/L1-L10 计数一致；B 探针 9 组全过（frozen TrialReturns 只读/SearchOptions 末尾字段位置参兼容+bool 校验/npz 句柄写+5 键 roundtrip+object 拒/KMeans+cdist+eigvalsh/浮点 n_eff SR0+新旧 DSR 逐位等价+短样本 NaN/真实 manager 对拍 portfolio_returns max_abs_diff=0/ONC k 可达；探针初版 2 处 FAIL 系探针笔误，按 IMPL 伪码顺序复验通过）；C 版本逐项一致+mypy/black 命令与 tests.yml 逐字+178/384 算术+pyproject 行号命中；D 外部复用七条全过（决策行合法/Build 证据齐/锚点抽 10 条全命中/许可证声明齐）；E 低效 10 行可实现+DV 覆盖五类风险+N 词表可机械执行；F S1 红态实测 **2 errors during collection / exit 2** 与 IMPL 预期一致+F5 无预填+collect 重放 **2014** 一致；G E5 披露如实+内部数字自洽。**3 P3 当轮全落回**：P3-1 §5 夹具表补 `write_price_fixture(tmp_path, ...)` 首参（`_synth_fixture.py:38`）；P3-2 §9 标题改「语义一致（N-3 省略溯源括注，词表与 `\b` 词边界完整保留）」；P3-3 DV-3 改「T-5 预期值以 Step 9 实测为准，不沿用 Step 4 探针读数」（复审独立复现 seed 读数不同、不可交叉复核）。登记于 [IMPL_p064c §12](IMPL_p064c_calibration_deepening.md)；全量/mypy/black/lint/lock/golden 未重放（如实披露）。**放行 Step 7 CHECKLIST**。
- **Step 7 CHECKLIST（2026-12-16，用户指令「执行 Step 7 CHECKLIST」）**：新增 [CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)（零代码/未提交；基线 `25c4ab2`；工作树 7 文档项）。DoR R1-R8；C-1..C-5+DOC；INV-1..INV-12；T-1..T-24（14+10，不参数化）；L1..L10；T-R1..T-R10（既有回归 137+golden25）；G1..G9（collect 2038/全量 2037+1/mypy 178·0/black 384/lint 3/lock 0/覆盖≥90%/golden 25）；N-1..N-8 命令化；DOC1..DOC5；DV-1..DV-5；**§10/§10.1/§11/§12 全部占位待 Step 8-10 回填（RULE-1 未预填，实测列均 ☐）**。回写 DESIGN/IMPL/RESEARCH/supplement 下游与状态；未跑门禁（纯文档步，E5 披露）；**待 Step 8 一致性校验**。
- **Step 8 一致性校验（2026-12-16，用户指令「执行 Step 8 一致性校验」；PASS：0 P1 / 0 P2 / 3 P3 全落回）**：机械校验探针 `%TEMP%\p064c_step8\check_consistency.py`（仓外 8 节脚本，工作目录仓内 `-B` 运行）——v1 初跑 6 项 FAIL 全部甄别（3 项 regex 形态不符系探针笔误：DESIGN/CHECKLIST 用 `**L1**` 无连字符形态、IMPL 测试映射为行内散文 `T-1..T-14`、接口/低效表行需按节截取 → v2 双形态正则重写），v2 首跑 3 FAIL 甄别落回：**F8-1** 探针检查串「裁决落回」系探针字符串错误（DESIGN §8.2 实为「采纳补充调研修订建议」；探针修正、文档零改）；**F8-2** CHECKLIST 头部上游行缺 U-10/11 注记（真实缺口）→ 补「U-P064c-1..9 已裁决采纳修订建议、U-P064c-10/11 留设计约束承接未关闭」；**F8-3** DESIGN T-5「不作跨 seed 硬断言」措辞不一（真实缺口）→ 统一「不跨 seed 硬断言」并注 Step 8（§13 P3-1 历史记录保留原文）。修正后重跑 **8 节全 PASS、FAILS=0**：编号完整（DESIGN D14/INV12/L10/N8/O8/R8/T24；IMPL C5/DV5/N8/T24 行内形态/低效 10/接口 18；CHECKLIST R8/L10/C5/INV12/T24/T-R10/G9/N8/DOC5/DV5）/ 接口 18 三文档对齐 / 算术 2038·178·384·137·24=14+10 / 17 术语三文档一致（`compute_trial_stats` 仅 RESEARCH/IMPL，CHECKLIST 行为口径可接受）/ 互引与断言延续（U-1..9 已裁决、U-10..11 未关闭）/ 派生需求登记（13 私有辅助 + 2 常量均 IMPL §3 声明，DESIGN 未逐名属实现细节）/ RULE-1 零预填（IMPL §12 已回填 Step 6 合法）/ 头部目标行数值集一致（标签措辞略异语义等价）。回填 CHECKLIST §11（标题改执行完毕，V1-V8 读数 + F8-1..F8-3 落回表 + 放行判定）+ 头部状态 Step 7-8；回写 DESIGN/IMPL/RESEARCH_p064c/supplement/RESEARCH_p064/PROGRESS 下游；零代码/未提交；**放行 Step 9 TDD 落码**。
- **Step 9 TDD 落码（2026-12-16，用户指令「执行 Step 9 TDD 落码」；门禁全绿）**：S0 基线：HEAD `25c4ab2`、7 文档项、collect 2014（4.57s）、L7/L10 契约锁 46 passed（88.27s）、锚点与 IMPL §3.5–§3.6 一致。S1 红态：先落 `tests/test_p064c_calibration.py`（14 例）+ `tests/test_p064c_ensemble.py`（10 例）→ **2 errors during collection / 0 collected / exit 2**（`ModuleNotFoundError: core.calibration` / `agents.calibration_adapter`，逐字符合预期）。S2 落码：C-1 `core/calibration.py`（706 行，含 `CalibrationError`/`TrialReturns`/sidecar I/O/`NeffEstimate`/`estimate_neff`（li_ji·participation_ratio·onc 基聚类，sklearn 仅 `_estimate_onc_k` 懒加载）/`compare_neff_estimators`/`deflated_sharpe_ratio_effective`（n_eff==n_trials 与旧 DSR 逐位等价）/`NoRegretPolicy`/`NoRegretEnsembleResult`/`run_no_regret_ensemble`）；C-2 `agents/calibration_adapter.py`（152 行，`ALLOWED_ALLOCATOR_TYPES` / `StrategyAllocatorPolicy`，allowlist hedge·ftrl·ucb·mean_variance，显式拒绝 thompson 与未知类型，parameters 深拷贝，update simplex 校验）；C-3 `core/trial_ledger.py`（`SearchOptions.persist_returns: bool = False` 末尾字段 + `__post_init__`，+7/−0）；C-4 `batch_backtest/engine.py`（opt-in：有限 Sharpe 分支收集 `(param_id, returns.copy())`；`compute_trial_stats` 后、`n_trials==0`/finalize 前 `trial_returns_from_series`+`write_trial_returns(ledger_dir/RETURNS_SIDECAR)`；失败 `(CalibrationError, OSError)` 包装 `RuntimeError("trial returns sidecar 写入失败（登记即承诺，中止）: ...")`；+18/−0）。S3 绿态：`pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q -p no:cacheprovider` → **`24 passed, 12 warnings in 28.15s`**（14+10，一次通过）；T-20 覆盖率补强（`agents/calibration_adapter.py` 84% → 100%，不新增函数/不改既有断言）后复跑 24 passed（24.88s）。S3c `uv tool run --from black==26.5.1 black` 仅格式化 4 新文件。S4 门禁实测：**collect 2038**（`2038 tests collected in 4.45s`）/ 本批 **24 passed** / 全量 **2037 passed + 1 skipped, 427 warnings in 454.77s** / mypy **178 files 0**（`--explicit-package-bases --check-untyped-defs` CI 全串）/ black **384 files would be left unchanged** / lint-imports **3 kept, 0 broken**（101 files, 217 deps）/ `uv lock --check` exit 0 / 新模块覆盖 **`core/calibration.py` 93%（482 stmts/33 miss）、`agents/calibration_adapter.py` 100%（98/0）**（全量覆盖率未重采，E5 披露）/ golden **25 passed**（2013 deselected，18.56s，零重录）；T-R **137 passed**：16/11/29/6/16/14(4+10)/6/19(14+5)/20(16+4) 逐文件独立跑。N-1..N-8 全过（敏感词 grep 0 命中；12 核心文件 + pyproject/uv.lock/.github/workflows/tests diff 空；无 pickle/`allow_pickle=True`/eval/exec；无 pass 占位/TODO/NotImplementedError 公开函数；`write_trial_returns` 仅 `except OSError: pass` 清理分支；sklearn 仅函数体懒加载）。DV 实际：DV-1 2 collection errors；DV-2 未触发（5 键 dtypes 一致 + allow_pickle=False roundtrip）；DV-3 锁定 ONC 夹具 K=6 块内 0.8/块间 0.1 + repeat=5 seed=42 → `n_eff=2.0`（Step 4 探针因夹具细节报 k=4，按 Step 6 P3-3 以 Step 9 实测为准；不跨 seed 硬断言）；DV-4 engine 夹具 n_trials=2、sidecar 行 2 列 19（=len(DATES)−1=snapshot_returns 期数），失败 trial 不进 sidecar（1 行）、全失败 n_trials=0 无 sidecar；DV-5 环境披露（`uv run python -m mypy` 触发 uv 同步清理不在 lock 的本机 numba → collect 2031、7 个 numba 模块 skip、anyio 漂移致 7 个 services 模块一度 collection error；`uv sync --frozen --extra dev --extra services` + 自本机兄弟 venv `.venv-vbt` 复制 `numba 0.68.1`/`llvmlite 0.50.0` 回 `.venv` 后 collect 2038、numba JIT 7 passed、全量 2037+1 skipped；有 numba 时既有 `core/engine_v3_vector.py:94` 条件导入触发 mypy 既有 `no-redef`（该文件零 diff、非本批引入）→ 按基线无 numba 口径临时移出复跑 mypy 178·0，随后恢复 numba）。文档：CHECKLIST §10 实测回填 + §2-§9 实测列 ✅ + 头部 Step 7-9；CHANGELOG P-064c 条目（DOC1）；CODE_WIKI §13.6（DOC2）；DESIGN/IMPL/RESEARCH_p064c/supplement/RESEARCH_p064/PROGRESS 状态链回写；**未提交（待用户授权）**。
- **Step 10 独立审查验收（2026-12-16，用户指令「执行 Step 10 独立审查验收」；PASS-WITH-COMMENTS：0 P1 / 2 P2 / 8 P3）**：独立只读 general-purpose 子代理（同会话同基座**非异构**如实披露；审计者只标记不改实现，自写探针仅 `%TEMP%\p064c_step10\`，仓内零写入）。**ADD 四阶段**：Phase 0 Spec 质量门 PASS；Phase 1 完整性 PASS-WITH-COMMENTS（设计独有约束缺测试）；Phase 2 忠实度 PASS-WITH-COMMENTS（门禁独立重放全部一致：collect 2038 / 本批 24 / 全量 2037+1 skipped 429.09s / black 384 / lint 3 kept / lock 0 / 覆盖 93%·100% / golden 25；P2-1/P2-2 为实现与设计条文不符）；Phase 3 必要性 PASS；Phase 4 语义 PASS-WITH-COMMENTS。**RULE-5 定点复审**：P2-1 拒绝范围（6 类数值/布尔索引全拒、DatetimeIndex/日期字符串仍接受）、P2-2 吸附容差与方向（退化全同 T=8/20/60/120 → `1.0`；ρ=0.9/0.5 非整数特征值不受影响）、P3-3 冻结不可达（pandas 3.0 CoW 下 `setflags(write=False)` 不阻止 DataFrame 写入）三点独立复核通过。**落回**：P2-1 `_validate_ts_index` 数值/布尔索引拒绝 + T-8/T-9；P2-2 `_snap_eigenvalues`（`_EIGENVALUE_SNAP_TOL=1e-9`，公式不变）+ T-3 跨 T 加固；P3-1 读侧强制 `int64` 0-d / `datetime64[ns]` / `float64` 2D + T-11；P3-2 `_reject_bool_elements` 逐元素拒绝 + T-8/T-9；P3-3 撤回只读尝试 + 文档化边界；P3-4 manager 收原始 kwargs 深拷贝 + T-20 `__init__` spy；P3-5 补 T-3/T-5/T-10/T-11 并披露两项不可达防御分支；P3-6 断言保留为不变式；P3-7 skip 归因改正为 `tests/test_p055_runtime.py`（需 `P054_TEST_REDIS_URL`）；P3-8 规模实测回写。**修复后复跑**（CHECKLIST §10.1）：本批 **24 passed**（23.51s）/ 修复探针 `%TEMP%\p064c_step10_fix2\probe_fix.py` **OK=33·BAD=0** / collect **2038**（5.12s）/ 全量 **2037 passed + 1 skipped, 429 warnings in 317.94s** / mypy as-is 仅既有 `core/engine_v3_vector.py:94` `no-redef`（零 diff、非本批引入）、无 numba 基线口径 **178 files 0**（numba 已恢复 0.68.1）/ black **384 unchanged** / lint **3 kept, 0 broken**（101 files/217 deps）/ `uv lock --check` exit 0 / 覆盖 **`core/calibration.py` 512 stmts·30 miss·94%（复核补丁后 514·30·94%）、`agents/calibration_adapter.py` 98·0·100%** / golden **25 passed**（21.38s）/ T-R **137 passed**（105.78s）；终态行数 771 / 154 / 919 / 867（2026-12-17 复核补丁后）；`core/trial_ledger.py` +7/−0、`batch_backtest/engine.py` +18/−0 未被 Step 10 触及；一次 T-12 Windows 临时目录瞬态 ENOENT 如实披露（单跑/复跑/全量均通过，未改代码）。**诚实边界**：全量覆盖率未重采（E5）；外部文献仅公式层引用；异构模型复审未执行；U-P064c-10/11 当时仍未关闭；**提交当时未获用户授权（DOC5 保持未提交）**（后续：2026-12-17 用户授权提交并关闭 U-P064c-10/11，见下条）。契约回写 [DESIGN §14](DESIGN_p064c_calibration_deepening.md) / [IMPL §13](IMPL_p064c_calibration_deepening.md) / [CHECKLIST §10.1+§12](CHECKLIST_p064c_calibration_deepening.md) / CHANGELOG / CODE_WIKI §13.6。
- **审查意见复核（2026-12-17）**：逐项复核 Step 10 审查意见与落回，发现两处需订正/补漏并已修复：① **方向表述错误**——原回写「DSR 偏不保守」「吸附方向恒为保守侧」方向说反：DSR 随 `n_eff` 增大而减小（探针 `DSR(1)=0.997094 > DSR(2)=0.990726 > DSR(4)=0.973873`），故 `li_ji` 噪声放大 `n_eff` 属过度惩罚 DSR；`_snap_eigenvalues` 使 `Σf` 单调不增（`1.9999999999999998 → 1.0`），是还原精确 Li-Ji 公式值而非保守化；已订正 `core/calibration.py` docstring、DESIGN §3.2/§14、IMPL §3.2/§13、CHECKLIST §12.2/§12.4、CHANGELOG、CODE_WIKI §13.6、PROGRESS。② **P2-1 残余漏**——`object` 容器内数值/布尔索引（`np.array([1,2], dtype=object)` / `pd.Index([1,2], dtype=object)` / object 索引 Series）此前仍被静默解释为 1970 epoch ns，`_validate_ts_index` 已补拒（`kind == "O"` 且元素含 bool/数值；合法日期对象仍接受），T-8/T-9 增用例；复核探针 `%TEMP%\p064c_step10_fix2\probe_rereview.py` **OK=11/BAD=0**。终态行数 `core/calibration.py` 771 / `tests/test_p064c_calibration.py` 919；复跑读数见 CHECKLIST §10.1 / §12.7；结论仍为 PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）；**后续于 2026-12-17 用户授权提交并关闭 U-P064c-10/11（见下条）**。
- **U-P064c-10/11 关闭与提交（2026-12-17，用户指令「提交并关闭 U-P064c-10/11」）**：两项原为 Step 3 设计约束承接项，本轮按用户指令正式关闭：**U-P064c-10（依赖/性能/门禁）**——零新依赖（`pyproject.toml` / `uv.lock` / `.github/` 相对 `25c4ab2` 零 diff，无 `arch` / `pyarrow` / `fastparquet`）；成本与估计器敏感性披露已落（DESIGN §3.2 Q1/Q2、§3.4 Q2、D-4/D-5/D-12）；新测试独立 2 文件 24 例（14+10，低规模合成夹具）；门禁终态全绿（collect **2038** / 全量 **2037 passed + 1 skipped** / mypy **178 files 0**（无 numba 基线口径）/ black **384** / lint-imports **3 kept** / `uv lock --check` exit 0 / 覆盖 **94%·100%** / golden **25** 零重录 / T-R **137 passed**）。**U-P064c-11（P-064a/b 契约与接线边界）**——`core/selection.py`、`core/negative_control.py`、`core/nested_walk_forward.py`、`core/oos.py`、`core/trials.py` 等零 diff；`NestedReport` / `FoldEvidence` / `ReleaseGate` / `ConfirmationLedger` / `HypothesisSpec` 零改；M4 sidecar 仅从 `batch_backtest/engine.py` `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；M5 共享 `read_trial_returns` / 直接矩阵、未使用 `NestedReport` 逐折 pv；旧观察项 U-P064a-1 / O-P064a-3 / O-P064b-1..5 保持原状态。关闭记录：RESEARCH_p064c §8.3 / DESIGN §15 / IMPL §13 / CHECKLIST §12.8；同步更新 CHANGELOG / CODE_WIKI §13.6 / RESEARCH_p064 表 / supplement §10。**已执行本地 git commit 并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12；提交范围 = P-064c 全量 15 项 6 M + 9 ??）**。

### 3.169 P-064c 收口 T3：推送状态回写 + O-P064c-1..8 建行 + 伞形项关闭 + O-P062-5 状态更新（2026-12-17，纯文档）

- **触发与判档**：用户「先执行 T3 台账收口」（P-064c 关闭与推送后的下一步分析建议）。**T3**（Layer-0 纯文档：`docs/PROGRESS.md` / `docs/CHECKLIST_p064c_calibration_deepening.md` / `docs/DESIGN_p064c_calibration_deepening.md` / `docs/IMPL_p064c_calibration_deepening.md` / `docs/RESEARCH_p064c_calibration_deepening.md` / `docs/RESEARCH_p064c_step3_supplement.md` / `docs/RESEARCH_p064_selection_bias_mechanisms.md` / `CHANGELOG.md` / `docs/CODE_WIKI.md`；零代码 / 零测试 / 零门禁 / 零依赖）。
- **处理 1：推送状态回写**：提交 `8951e12`（`feat(p064c)`，15 files +5524/−2）已于 2026-12-17 由用户指令「推送到远程」推送 `origin/master`（`0097f7a..8951e12`）；回写上述文档中**当前状态**的「本地 commit，未 push / 未 push（未显式要求）」→「已提交并推送 origin/master（提交 `8951e12`，`0097f7a..8951e12`）」；历史步骤记录（Step 8/9/10 当时状态、supplement §10 Step 3 历史「未提交、未推送」等）不复改。
- **处理 2：O-P064c-1..8 建行（@`8951e12`）**：§1.4 紧跟 P-064c 行新增 **O-P064c-1..O-P064c-8** 共 8 行（均 **观察 / P3**，逐项对应 [DESIGN_p064c §10](DESIGN_p064c_calibration_deepening.md) O-1..O-8）：O-1 M5 路线①（MCS）/③（SPA/StepM/winner's curse）仅设计预留、`arch`/R `MCS` 不可零依赖核心、触发 = 依赖裁决或自研 bootstrap + benchmark 损失流设计；O-2 M8 仅 B-6a 文档/流程、无审核 sidecar（触发 = 可机检需求另开 B-6c）；O-3 M6 维持 B-5a 延后、`max_rounds=1` 仍拒多轮（触发 = 自适应/多轮立项，先 B-5b 再 B-5c）；O-4 allowlist 排除 `thompson`（`agents/strategy_allocator.py:567` 全局 `np.random`）、未注入 rng；O-5 ONC 简化版 / Li-Ji genomics / PR 谱秩均非 DSR 唯一真理、K 百级以上成本显著；O-6 sidecar 仅 `n_trials>=1`、无变长日期/schema 迁移/resume、`SearchSummary` 无路径字段；O-7 声明/水印保持 B-7a（无 `n_eff`/method 键）、公开需 B-7b；O-8 M5 路线②结果不接 `NestedReport`/`ReleaseGate`/报告、非引擎净值。
- **处理 3：伞形项关闭**：`U-P051b-11`（选择偏差机制 M1-M8 落地批次）状态 `pending` → **done（2026-12-17）**（三批：P-064a `eefb781` / P-064b `0097f7a` / P-064c `8951e12`）；`P-064` 行状态追加「三批全部落地并推送，本伞形项关闭（§3.169）」（原 Step 1/Step 3-4 记录保留）。
- **处理 4：`O-P062-5` 状态更新**：`pending` → **pending / 部分承接（2026-12-17 更新）**——P-064c M4 已交付核心能力（`core/calibration.py` `TrialReturns`、`returns.npz` sidecar（`SearchOptions.persist_returns` opt-in）、`estimate_neff`（li_ji/PR/ONC）、`deflated_sharpe_ratio_effective`（显式 `n_eff`））；`evaluate_trials` 仍直接消费 `n_trials`、声明/水印未接线（B-7a 保持，待 B-7b，见 O-P064c-7）。
- **证据**：E3 锚点 @`8951e12`（DESIGN §10 O-1..O-8；`core/validation.py:29`；`agents/strategy_allocator.py:567`；`core/selection.py` `max_rounds=1`）；文档改动 9 文件，零源码 / 零测试改动；未运行门禁（纯文档，E5 披露；基线读数沿 P-064c 终态 collect 2038 / 全量 2037 passed + 1 skipped / mypy 178·0 / black 384 / golden 25）。
- **回退点**：还原 9 文档对应行、删除新增 O-P064c-1..8 八行与本节即可（无运行时面）。

