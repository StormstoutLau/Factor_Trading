# CHECKLIST — A-13：研究内参水印硬化

> **批次**：A-13（P3；终审整改最后一项）
> **日期**：2026-12-09
> **状态**：**批次关闭（Step 7-10 完成，2026-12-09）**——Step 9 TDD 落码：S1 红 **collection error（1 error / 0 collected）** → S2 绿 **10 passed**；S4 门禁 **G1-G8 全达标**（coverage **90.35% ≥ 85**）+ Step 10 独立重跑**全同值**；RULE-5 异构复审 **PASS-WITH-COMMENTS**（0 P1/0 P2/2 P3 落回，§10.1-10.3）；feat `2c06a02` 推送，**CI run `48336352419` 六 job 全绿**；docs 关闭提交 = 本文件 C-A13-7 / DOC3 / DOC4 / 统计定稿回填 + 三上游表头收口 + [PROGRESS §3.157](PROGRESS.md)。
> **上游**：[RESEARCH](RESEARCH_a_13_research_watermark.md)（Step 2 复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/3 P3 全落回，DOI 3/3 + 锚点 13/13 + 探针重放 12/12）/ [DESIGN](DESIGN_a_13_research_watermark.md)（Step 4 复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/2 P3 全落回，import 无环 + mock 兼容实测）/ [IMPL](IMPL_a_13_research_watermark.md)（Step 6 复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/2 P3 全落回，测试源码 ast.parse exit 0 + 版本核验 4 依赖零新增）
> **基线（`b38364e`，2026-12-09 实测）**：collect **1910**（11.27s）；全量 **1909 passed + 1 skipped**；mypy **170 files 0**；black **365**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；覆盖率 **90.33%**。
> **目标终态**：collect **1920**（+10）；全量 **1919 passed + 1 skipped**；mypy **170 files 0**；black **366**；lint 3 kept；lock exit 0；coverage **≥85**；本批 **10/10**；CI **6 job**。

---

## 1. DoR（进入 Step 7 前置）

- [x] **R1** 四文档链齐全且引用链完整：RESEARCH（§2 E3 13 条 / §3 E2 12 项 / §4 T1×4 / §5 M-A..M-D / §6 D-A13-1..6 / §7 U-O）→ DESIGN（D-A13-1..8 / INV-A13-1..7 / T-A13-01..10 / R-A13-1..6）→ IMPL（C-A13-1..7 / S0-S4 / T-R1..T-R5 / G1-G8）→ CHECKLIST（本文件回链三文档）。**证据**：三文件存在 + 表头互引（RESEARCH §9 → DESIGN §9 → IMPL §12）。
- [x] **R2** RESEARCH Step 2 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 3 P3）→ 全落回；S2/S4 DOI 直解析命中、S3 直解析失灵经同源 search 通道证实、S1 URL 命中正文未抽取如实标注；E3 锚点 **13/13 hit**；探针重放 **12/12 OK exit 0**。**证据**：RESEARCH §9。
- [x] **R3** DESIGN Step 4 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 2 P3）→ 全落回；签名可实现（三文件注入点逐点吻合）、import 无环、4 mock return_value 三键实测、归因扭曲单列（D-A13-5 如实标修订）。**证据**：DESIGN §9。
- [x] **R4** IMPL Step 6 复审闭环：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **2 P3**）→ 全落回；测试源码提取件 `ast.parse` **exit 0**、10 例与 DESIGN 逐例映射、版本核验 4 依赖零新增、S1 红态语义复核。**证据**：IMPL §12。
- [x] **R5** 无未决 P1/P2；U-A13-1..5 全裁决（D-A13-4/3/8/7/5）；O-A13-1..4 登记（基准链路 / trials ledger / V3 / 合规声明）。**证据**：DESIGN §7、IMPL §10。
- [x] **R6** 基线读数与回归计数入档并复核（2026-12-09 实测）：collect **1910**（11.27s）/ T-R1 **4**（11.43s）/ golden **25**（1885 deselected，23.92s）/ T-R3 **45**（6.01s）/ T-R4 **11**（25.63s）/ T-R5 **6**（3.42s）。**证据**：本文件表头 + 本节读数。
- [x] **R7** 落码前基线与改动面：HEAD `b38364e`；工作树仅 3 个未跟踪 a_13 文档（RESEARCH/DESIGN/IMPL）；零源码改动。**证据**：`git log -1` / `git status --short`（Step 7 实测）。
- [x] **R8** 新测试文件 `tests/test_a13_research_watermark.py` 命名无冲突（Glob `tests/test_a13*` = **0**）；水印常量仅落 `core/validation.py`，不污染其他命名空间。**证据**：Glob 实测（2026-12-09）。

---

## 2. DoD（批次关闭条件）

- [x] **D1** 水印结构契约：`build_research_watermark()` 键集恰 4 键；`required=True`、`text==RESEARCH_WATERMARK_TEXT`、`reasons` 两条、`reasons_text` 两条；原因文案 ∈ `KNOWN_LIMITATIONS`（单真值源交叉锁）。**DoD**：T-A13-01 通过。
- [x] **D2** 水印派生性：能力常量双 True → `required=False` / `text=None` / 空 reasons；四组合 `requires_research_watermark()` 逐组正确。**DoD**：T-A13-02 / T-A13-03 通过。
- [x] **D3** 文本报告 banner：默认路径（含 examples 便捷函数）首部 5 行 banner；能力翻转后首行回到「回测性能报告」。**DoD**：T-A13-04 / T-A13-05 通过。
- [x] **D4** CSV 水印行：表头 `指标名称,数值,备注` 不变，表头后第一数据行以「研究内参（不可对外发布）」开头，列数仍 3。**DoD**：T-A13-06 通过。
- [x] **D5** `report_data` 契约：键集 `{metrics, charts, reports, research_watermark}`；水印 dict 与构造函数逐值相等。**DoD**：T-A13-07 通过。
- [x] **D6** 引擎接线与声明不变：`additional_info["research_watermark"]` 存在且等于构造函数输出；`validation_declaration` 仍 10 键 / schema "1.0" / limitations 5 条。**DoD**：T-A13-08 + T-R1 **4 passed**。
- [x] **D7** 数值零变化 + 签名零变更 + 可复现：四项指标与 `compute_metrics` 逐值相等；两公共签名参数表零变化；水印文本无日期/commit/绝对路径。**DoD**：T-A13-09 / T-A13-10 通过 + T-R2 golden **25**。
- [x] **D8** 门禁 G1-G8 达目标读数；DOC1-DOC2 文档同步完成（DOC3/DOC4 待 Step 10 docs 关闭）；CI 首次推送 6 job（含 quality）全绿。**DoD**：§5/§7 全勾（Step 9 实测 + Step 10 独立重跑 + docs 关闭提交）。

---

## 3. 改动验收（C-A13-1..7）

- [x] **C-A13-1** `core/validation.py`：5 条 `KNOWN_LIMITATIONS` 文案提取为模块级常量（渲染值逐字不变）+ `RESEARCH_WATERMARK_TEXT` / `_WATERMARK_REASON_TEXT` / `requires_research_watermark()` / `build_research_watermark()`。**DoR**：IMPL §3.1、DESIGN §3.1；**DoD**：T-A13-01..03 + mypy 170·0 + black。
- [x] **C-A13-2** `core/analytics.py`：imports 增 `Mapping` + `build_research_watermark`；`generate_report` 派生水印并传两个私有方法；`report_data` 增第 4 键；`_generate_text_report` / `_generate_csv_report` 增可选 watermark 参数与写入逻辑。**DoR**：IMPL §3.2；**DoD**：T-A13-04..07/09 + T-R4 **11 passed**。
- [x] **C-A13-3** `core/engine_v2.py`：import 增 `build_research_watermark`；`additional_info["research_watermark"] = build_research_watermark()`（独立调用，不读 report_data）。**DoR**：IMPL §3.3；**DoD**：T-A13-08 + T-R3 **45 passed**。
- [x] **C-A13-4** 新建 `tests/test_a13_research_watermark.py` **10 例**（全文见 IMPL §5）。**DoR**：IMPL §5、DESIGN §5；**DoD**：S1 collection error → S2 **10 passed**。
- [x] **C-A13-5** `docs/CODE_WIKI.md`：报告产物表补「研究内参水印」行 + `generate_report` 说明补指针。**DoR**：IMPL §1；**DoD**：DOC2 读回。
- [x] **C-A13-6** `CHANGELOG.md`：`[Unreleased] → ### Changed` 首条 A-13（读数 + CHECKLIST 链接）。**DoR**：IMPL §1；**DoD**：DOC1 单条 diff 实测。
- [x] **C-A13-7** `docs/PROGRESS.md`：§1.4.1 A-13 行（定点编辑）+ §3.157 Step 7-10 台账 + 批次关闭。**DoR**：IMPL §1；**DoD**：DOC4。**证据**：A-13 行 done（绑 feat `2c06a02` + CI run `48336352419`）+ §3.157 Step 10 段 + 批次关闭行（docs 关闭提交）。

---

## 4. 测试/契约验收（10 例 + 5 回归）

- [x] **T-A13-01** 默认水印结构：4 键、required/text/reasons/reasons_text 逐值 + 原因文案 ∈ `KNOWN_LIMITATIONS`。**DoD**：S2 通过。
- [x] **T-A13-02** 双能力 True → 水印消失（`required=False` / `text=None` / 空 reasons）。**DoD**：S2 通过。
- [x] **T-A13-03** 四组合派生：F/F、T/F、F/T → True；T/T → False。**DoD**：S2 通过。
- [x] **T-A13-04** 文本报告 banner：首行分隔线 + `[研究内参]` + 原因行 + 声明指针；便捷函数直调（无参数）同样生效。**DoD**：S2 通过。
- [x] **T-A13-05** 能力翻转 → txt 首行 = `回测性能报告`，无 banner。**DoD**：S2 通过。
- [x] **T-A13-06** CSV：表头不变；首数据行以「研究内参（不可对外发布）」开头；列数 3。**DoD**：S2 通过。
- [x] **T-A13-07** `report_data` 键集恰 4 键；水印 dict == 构造函数输出。**DoD**：S2 通过。
- [x] **T-A13-08** 引擎：`additional_info["research_watermark"]` 正确；声明 10 键 / schema "1.0" / limitations 5 条。**DoD**：S2 通过。
- [x] **T-A13-09** 数值零变化：total_return / annual_return / sharpe_ratio / max_drawdown 与 `compute_metrics` 逐值 `approx` 相等。**DoD**：S2 通过。
- [x] **T-A13-10** 可复现 + 签名：两次构造相等；无日期/commit/绝对路径；两公共签名参数表断言。**DoD**：S2 通过。
- [x] **T-R1** `pytest tests/test_validation_declaration.py -q` → **4 passed**（零改动；INV-A13-1）。**基线实测**：4（11.43s）。
- [x] **T-R2** `pytest tests/ -k golden -q` → **25 passed**（1885 deselected），`tests/golden/` 零 diff（INV-A13-2）。**基线实测**：25（23.92s）。
- [x] **T-R3** 四 mock 引擎文件 `-q` → 全绿（INV-A13-7）；**基线实测：45 passed**（6.01s）。
- [x] **T-R4** `test_metrics_single_source.py + test_phase4_analytics.py` → 全绿；**基线实测：11 passed**（25.63s）。
- [x] **T-R5** `test_compatibility.py` → 全绿（导入兼容）；**基线实测：6 passed**（3.42s）。

---

## 5. 门禁（G1-G8）

| ID | 门禁 | 命令 | 目标 | 基线 | 状态 |
|---|---|---|---|---|---|
| **G1** | collect | `pytest tests/ --collect-only -q` | **1920**（1910+10） | 1910（11.27s） | ✅ **1920**（4.55s） |
| **G2** | 本批用例 | `pytest tests/test_a13_research_watermark.py -q` | **10 passed** | — | ✅ **10 passed**（9.36s，1 DeprecationWarning 为既有 build_masks 弃用噪声） |
| **G3** | 全量 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q` | **1919 passed + 1 skipped**（预注册，以实测为准） | 1909+1 | ✅ **1919 passed + 1 skipped**（268.75s，exit 0） |
| **G4** | mypy | 既有 CI 全串 | **170 files 0** | 170·0 | ✅ **170 files 0** |
| **G5** | black | `uv tool run --from black==26.5.1 black --check .` | **366 unchanged**（365+1 新测试文件；先按 Step 6 P3-1 归一化） | 365 | ✅ **366 unchanged**（S2 后首跑 1 file would reformat `core/analytics.py` → 锁版本归一化（折行，语义不变）→ 复跑 366 unchanged exit 0） |
| **G6** | lint-imports | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** | 3 kept | ✅ **3 kept, 0 broken** |
| **G7** | lock | `uv lock --check` | **exit 0** | exit 0 | ✅ **exit 0**（Resolved 124 packages） |
| **G8** | 覆盖率 | `pytest tests/ … --cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` | **≥85%** | 90.33% | ✅ **90.35% ≥ 85**（13,668 stmts / 1,319 miss；1918 passed + 1 skipped + 1 deselected，366.17s，exit 0；较基线 +0.02pp——新增代码全覆盖） |

> **G5 执行纪律**：本地用锁版本 black 隔离运行，**禁用 `uv run`**（会 prune 本地 web extra）。
> **G8 执行纪律**：本地 `COVERAGE_FILE` 指仓外 + `-p no:cacheprovider`（避免写仓库 `.coverage`）。
> **S2 前置**：测试文件落盘后先 `uv tool run --from black==26.5.1 black tests/test_a13_research_watermark.py` 归一化（Step 6 P3-1，9 行超 88 列）。

---

## 6. 红→绿证据（TDD；Step 9 执行）

| ID | 步骤 | 命令 | 目标读数 | 状态 |
|---|---|---|---|---|
| **F1** | S1 红（仅落 C-A13-4） | `pytest tests/test_a13_research_watermark.py -q` | **collection error**（`ImportError: cannot import name 'build_research_watermark'`；1 error / 0 collected；10 例 0 执行） | ✅ **collection error**（1 error / 0 collected，2.79s，exit 2；实测首缺名为 `RESEARCH_WATERMARK_TEXT`——import 块内字母序更早的名字先触发，与 IMPL 预测同一 import 语句失败、语义一致；原始记录 `%TEMP%\a13_step9\s1_red.txt`） |
| **F2** | S2 绿（C-A13-1→2→3） | 同 F1 | **10 passed** | ✅ **10 passed**（9.36s，exit 0；原始记录 `%TEMP%\a13_step9\s2_green.txt`） |
| **F3** | S3 回归 + black | T-R1..T-R5 + 锁版本 black | T-R 全绿（4/25/45/11/6）+ black **366 unchanged** | ✅ T-R1 **4**（5.94s）/ golden **25**（1895 deselected，33.53s）/ T-R3 **45**（4.66s）/ T-R4 **11**（12.62s）/ T-R5 **6**（2.71s）/ black 首跑 1 file would reformat → 归一化 → **366 unchanged**（exit 0） |

> S1 红态必须先于任何 C-A13-1..3 落码执行并留存原始读数；落码后基线变化不可重放。**S0 现场（Step 8 P3-1 处置执行）**：HEAD `b38364e`；工作树 **4 个未跟踪 = 批次四文档**（3 上游 + CHECKLIST）+ collect **1910**（4.88s）；原始记录 `%TEMP%\a13_step9\s0_baseline.txt`。

---

## 7. 文档同步验收（Step 9/10 时点）

- [x] **DOC1** `CHANGELOG.md`：`[Unreleased] → ### Changed` 首条 A-13（txt banner / CSV 行 / `report_data` 与 `additional_info` 字段 / 10 键声明不变）+ 门禁读数 + CHECKLIST 链接。**证据**：单条 diff 实测。
- [x] **DOC2** `docs/CODE_WIKI.md`：报告产物表补「研究内参水印」行（txt 首部 / csv 表头后首行）+ `generate_report` 说明补「缺基准/trials 时强制水印」。**证据**：读回。
- [x] **DOC3** 批次四文档状态收口：RESEARCH/DESIGN/IMPL 表头状态与下游链接、本 CHECKLIST 状态行，全部回写至 Step 9/10 实测。**证据**：四文件状态行 diff（docs 关闭提交）。
- [x] **DOC4** `docs/PROGRESS.md`：§1.4.1 A-13 行翻 done（**定点编辑，禁 replace_all**）+ §3.157 Step 7-10 记录 + 批次关闭（feat `2c06a02` + CI run `48336352419` 六 job 全绿）。**证据**：done 行 + §3.157 关闭段（docs 关闭提交）。

---

## 8. 红线（违反即退回）

- [x] **X1** `validation_declaration` 恰 10 键 / schema "1.0" / limitations 5 条逐字不变（INV-A13-1）。**证据**：T-R1 **4 passed**（零改动）+ T-A13-08。
- [x] **X2** 绩效数值零变化：水印不触碰 `calculate_performance_metrics` / `compute_metrics`；golden 零重录（INV-A13-2）。**证据**：T-A13-09 + T-R2 **25 passed** + `tests/golden/` 零 diff。
- [x] **X3** 公共签名零变更：`generate_report(snapshots, trades_df, output_dir, *, risk_free_rate=...)` 与 `PerformanceAnalyzer.generate_report(output_dir)`（INV-A13-3）。**证据**：T-A13-10 签名断言。
- [x] **X4** 零新增依赖：`pyproject.toml` / `uv.lock` 零 diff；`uv lock --check` exit 0（INV）。**证据**：`git diff --stat` 两文件空（Step 7 实测）+ G7。
- [x] **X5** 不实现基准 / 多重检验 / 不改 V3：`core/engine_v3_vector.py` / `core/config.py` / `core/data.py` / `filter/` / `services/` / `live/` / `tests/golden/` 零 diff。**证据**：`git diff --stat` 八路径空（Step 7 实测）。

---

## 9. 未决与承接登记

| ID | 状态 | 说明 |
|---|---|---|
| **U-A13-1** | 已裁决（D-A13-4） | 水印不进 `validation_declaration`，保持 10 键 / schema "1.0" |
| **U-A13-2** | 已裁决（D-A13-3） | 触发条件由能力常量派生，当前恒真 |
| **U-A13-3** | 已裁决（D-A13-8） | CSV 水印行 = 表头后第一数据行 |
| **U-A13-4** | 已裁决（D-A13-7） | 固定文本 + 动态 `reasons_text` 中文原因列表 |
| **U-A13-5** | 已裁决（D-A13-5） | 不新增参数，所有调用方（含 examples）强制生效，无豁免面 |
| **O-A13-1** | 登记 | 基准数据链路（指数 pkl + 对齐 + 超额）排期独立批次；`create_benchmark_from_universe` 未接入 |
| **O-A13-2** | 登记 | trials ledger / 多重检验校正沿 U-P051b-8 独立批次 |
| **O-A13-3** | 登记 | V3 无报告产物，水印不覆盖 V3 |
| **O-A13-4** | 登记 | 水印为工程控制，非监管/合规声明 |

---

## 10. 占位（Step 8/10 执行）

- [x] **S8-1** 判定 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **1 P3**）→ 放行 Step 9。六主线读数（独立 agent 只读，2026-12-09）：
  - **A 编号连续 + 算术**：RESEARCH C-01..13 / U×5 / O×4 / S×4 / D×6；DESIGN D×8 / INV×7 / T×10 / R×6 / C×7；IMPL C×7 / S×5 / T-R×5 / G×8 / R×6 / T×10（源码恰 10 个 `def test_t_a13_XX`）；CHECKLIST R8+D8+C7+T15+G8+F3+DOC4+X5+U/O9+占位6——**§11 算术逐数字自验**：8+8+7+15+8+3+4+5=**58**；58+9+6=**73**；已验收 **13**=DoR 8（grep `[x]` 恰 8 行）+U 5；待 **60**=50+4+6；grep `[ ]`=45 与 45+G/F 表 11+O 4=60 交叉自洽。✅
  - **B 读数同值**：**18 组读数**四文档逐值一致并与实测吻合——HEAD `b38364e` / collect **1910**（实测末行同）/ 全量 1909+1 / mypy 170·0 / black 365→366 / lint 3 / lock exit 0 / 覆盖率 90.33%→≥85 / T-R **4·25·45·11·6** / 目标 collect 1920·全量 1919+1 / 探针 12/12 / S3 通道注记 / S1 红态三文档统一 **collection error（1 error / 0 collected）** / CI 6 job。零不一致。✅
  - **C 时序无超前**：grep「已落码|已提交|已实现|10 failed」仅 2 处命中（均为 Step 4 P3-1 订正说明与复审记录对旧表述的引用）；`[x]` 恰 8 条（DoR R1-R8）；§5 G1-G8 / §6 F1-F3 状态列全 ⏳，无预填 ✅。✅
  - **D 锚点抽查**：**13/13 hit**——validation L16-18 三 False + L21-27 五条字面量、core 无水印符号（grep `RESEARCH_WATERMARK_TEXT|research_watermark` = **0**）＝「未落码」现场一致；analytics L330-370 三键 / L372-418 / L420-462 / L465-485；engine L79 单 import / L2326-2328 / L2378-2383 / L2424-2431 / L2470；test L41-59 / L75-84；config L506 / manifest L202 / attribution L418-437 / demo L814 / multi_strategy_engine L541-543 / data.py L29-35；engine_v3 grep=0；`tests/test_a13*`=0；git status 4 个未跟踪=批次四文档。✅
  - **E 链接**：**27 条**（3 REVIEW 审计 + 20 仓内源码/测试 + 4 互引），broken = **0**。✅
  - **F E3 事实回归**：collect 复跑 **1910** / `git log -1` **b38364e** / `git diff --stat` 空。✅
- **发现与落回（1 P3）**：**P3-1**「工作树仅 3 个 a_13 文档」口径在 Step 8 现场已过期（实为 4 个，含 CHECKLIST 自身；IMPL §2 S0 与本文件 §1 R7 两处相关，与 Step 6 P3-2 同构）→ 处置：不改文档，Step 9 执行 S0 时按现场口径记录「4 个未跟踪＝批次四文档（3 上游 + CHECKLIST）」，并在 ADD-4 登记。
- [x] **ADD-1** 设计意图 → 落码映射（D-A13-1..8 ↔ C-A13-1..7）：RULE-5 复审员逐条核对全落码（D-2 常量在 validation / D-3 派生函数 / D-4 四载体且声明 10 键不动 / D-5 无公共参数 / D-6 引擎独立调用 / D-7 无时间戳 / D-8 CSV 表头后首行）；工作树 11 项全部归属 C-A13-1..7 + 4 批次文档，无设计外文件，越界 **0**。
- [x] **ADD-2** 落码 → 测试覆盖（INV-A13-1..7 ↔ 10 例 + T-R）：INV-1→T-R1+T-A13-08 / INV-2→T-A13-09+T-R2 / INV-3→T-A13-10 / INV-4→T-A13-02+03 / INV-5→T-A13-07 / INV-6→T-A13-10 / INV-7→T-A13-08+T-R3。
- [x] **ADD-3** 测试 → 门禁证据（G1-G8 实测 + Step 10 独立重跑同值）：见 §10.2。
- [x] **ADD-4** 偏离与残留登记：black 归一化（analytics 1 文件折行，Step 6 P3-1 落回执行）/ S1 首缺名 `RESEARCH_WATERMARK_TEXT`（字母序先触发，语义同预测）/ Step 8 P3-1 工作树口径（S0 现场 4 文档已按现场记录）/ RULE-5 P3-1（任务口径 5M→实测 6M，PROGRESS 为 C-A13-7 载体）/ RULE-5 P3-2（CSV 标记「研究内参（不可对外发布）」内联于 analytics——D-A13-8 行标记裁决，非水印文本，备忘）——均文档级/格式级，无未登记的实现-设计偏离。
- [x] **RULE-5** 独立 agent 只读异构复审：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **2 P3**，可提交）。读数与处置见 §10.3。

---

## 10.1 ADD 四阶段结论（RULE-5 复审员独立执行，2026-12-09）

| 阶段 | 结论 | 要点 |
|---|---|---|
| Phase 1 完整性（design→code） | **PASS** | D-A13-1..8 逐条落码核对通过；工作树 11 项全归属，越界 **0** |
| Phase 2 忠实度（双向） | **PASS** | 三 core 文件 vs IMPL §3 语义逐字等价（1 处 black 折行已登记）；探针⑤ python 比对 `KNOWN_LIMITATIONS` 渲染值 HEAD vs 工作树**逐字相等**（5 条顺序一致） |
| Phase 3 必要性（code→design） | **PASS** | numstat 逐行过目（CHANGELOG +1 / analytics +32−5 / engine +4−1 / validation +48−5 / CODE_WIKI +3 / PROGRESS +10），每行对应 D/INV/C，无多余功能行 |
| Phase 4 语义（意图层） | **PASS** | engine_v2 diff 仅 2 hunks（import + watermark 追加）；`_generate_results` 其余零改动；`build_validation_declaration` 函数体零 hunk；metrics 路径零触碰 |

## 10.2 取证矩阵（RULE-6：证据分级 × 覆盖项 × 诚实结果）

| 取证手段（等级） | 覆盖项 | 结果 |
|---|---|---|
| pytest 本批/回归独立重跑（E1，主会话 Step 10） | G1/G2 / T-R1..T-R5 / D1-D7 | ✅ 10 passed（11.21s）/ 1920（5.53s）/ 4（7.35s）/ 25（21.11s，1895 deselected）/ 45（4.49s）/ 11（15.17s）/ 6（3.25s） |
| pytest 全量独立重跑（E1，主会话 Step 10 后台） | G3 | ✅ **1919 passed + 1 skipped**（264.97s，exit 0） |
| pytest 覆盖率独立重跑（E1，主会话 Step 10 后台，deselect t_d04） | G8 | ✅ **90.35% ≥ 85**（1918+1+1 deselected，384.27s，exit 0） |
| mypy / black 锁版本 / lint-imports / uv lock（E1） | G4/G5/G6/G7 | ✅ 170 files 0 / 366 unchanged / 3 kept 0 broken / exit 0（Resolved 124） |
| `git diff` + numstat 逐行读码（E3 @工作树，RULE-5 复审员） | C-A13-1..7 / D×8 / Phase 1-3 | ✅ 6 M + 5 ?? 逐项归属，越界 0 |
| HEAD 渲染值比对（E3，RULE-5 复审员 `git show HEAD:`） | X1 / Phase 2 | ✅ `KNOWN_LIMITATIONS` 渲染值逐字相等；声明函数体零 hunk |
| 红线机械核验 `git diff --stat`（E1，主会话 + 复审员双跑） | X1-X5 | ✅ engine_v3/config/data/filter/services/live/pyproject/uv.lock/golden/test_validation_declaration 九路径零 diff |
| 对抗探针（E2，RULE-5 复审员 `%TEMP%\a13_rule5\probe_a13.py`，ALL_PASS=True） | D-A13-3/4/5/6/7/8 边界 | ✅ txt banner / CSV 首行 3 列 / 能力翻转恢复 / 双调用相等 + mock 三键零 KeyError / KNOWN_LIMITATIONS 逐字 |
| S1 红态原始读数（历史 E1，本文件 F1） | R 预注册 / F5 先失败记录 | ✅ collection error 1 error / 0 collected（不可重放——落码后基线已变，引原始记录非降级） |
| E2 探针（`%TEMP%\a13_probe\probe.py` 12/12 OK） | R 事实面 | ✅ 可重放（Step 1 入档） |
| DOC 回写锚点 + 读数一致（E3） | DOC1-DOC2 | ✅ CHANGELOG 首条读数与 §5 同值（1920/10/1919+1/366/90.35%）；CODE_WIKI 水印行 |
| 敏感信息/残留物扫描（E4，RULE-5 复审员：全部 diff 新增行） | 提交就绪性 | **发现 0 项**（仅 `%TEMP%` 占位引用合规；无密钥/token/绝对路径） |

> 无「高等级可得却绑低等级」静默降级；零发现项均声明扫描范围（RULE-6c）。

## 10.3 RULE-5 异构复审记录（Step 10，独立 agent 只读）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| RULE-5（独立 agent 只读，2026-12-09；基座异质性按平台默认如实登记） | ADD 四阶段（§10.1）+ INV 映射（ADD-2）+ 红线 X1-X5 机械核验 + 对抗探针 ①-⑤ + 提交就绪性（6 M + 5 ??、CHANGELOG 读数一致、敏感扫描 0） | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **2 P3**，可提交） | **P3-1** 任务口径「工作树 5 M」vs 实测 **6 M**（PROGRESS.md 为 C-A13-7 载体，归属合法）→ 口径订正备忘；**P3-2** CSV 行标记「研究内参（不可对外发布）」内联于 analytics 而非 validation 常量（属 D-A13-8 行标记裁决，非水印文本/原因文案）→ 备忘，未来能力升级扫尾可提为常量。复审员诚实边界：未重跑全量门禁（主会话并行独立重跑承担）；mypy/black/lint/lock 信任 Step 9 + Step 10 主会话重跑同值；探针④以 mock 路径验证 D-A13-6（T-R3 45 passed 已承载） |

---

- **验收项 58 条**：DoR 8 + DoD 8 + 改动 7（C-A13-1..7）+ 测试 15（10 例 + T-R1..T-R5）+ 门禁 8 + 红绿 3 + 文档同步 4 + 红线 5。
- **承接登记 9 条**：U-A13-1..5（5，已裁决）+ O-A13-1..4（4）。
- **占位 6 条**：S8-1 + ADD×4 + RULE-5。
- **合计 73 条**；创建时已验收 **13**（DoR 8 + U 裁决 5），待 Step 8/9/10 **60**（验收项 50 + O 登记 4 + 占位 6）。
- **算术复核（Step 7 机械计数）**：DoR 8 + DoD 8 + C 7 + T 15 + G 8 + F 3 + DOC 4 + X 5 = **58**；58 + U/O 9 + 占位 6 = **73**。
- **Step 10 关闭定稿（2026-12-09）**：待验收 60 条全部完成——占位 6（S8-1 + ADD×4 + RULE-5）回填于 §10 / §10.1-10.3；验收项 50 全勾（C-A13-7 / DOC3 / DOC4 于 docs 关闭提交回填）；O-A13-1..4 承接排期登记完成（沿 U-P051b-8 / 基准数据链路）；**73/73 关闭**；feat `2c06a02` + CI run `48336352419` 六 job 全绿。
