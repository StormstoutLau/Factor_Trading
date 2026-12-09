# DESIGN — A-13：研究内参水印硬化（Step 3）

> **批次**：A-13（P3；终审整改最后一项）
> **日期**：2026-12-09
> **上游**：[RESEARCH](RESEARCH_a_13_research_watermark.md)（Step 1-2 完成；Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/3 P3 全落回——DOI 3/3 元数据命中、锚点 13/13、探针重放 12/12，见 RESEARCH §9）
> **下游**：IMPL（Step 5）→ CHECKLIST（Step 7）
> **基线**：`b38364e`（A-16+A-17 关闭提交，工作树干净）；collect **1910**；全量 **1909 passed + 1 skipped**；mypy **170 files 0**；black **365**；lint-imports **3 kept, 0 broken**；`uv lock --check` exit 0；覆盖率 **90.33%**。
> **档案位**：T1（Layer-1：`core/` 报告运行时 + `tests/`）。
> **状态**：**Step 3-4 完成**（D-A13-1..8 定稿，U-A13-3/4/5 全部裁决；Step 4 独立复审 **PASS-WITH-COMMENTS** 0 P1/**1 P2**/2 P3 全落回——签名可实现 / import 无环 / mock 兼容实测 / 归因扭曲零 / 反方三点：两点维持一点修订，见 §9）。**批次关闭（2026-12-09）**：feat `2c06a02` 推送，CI run `48336352419` 六 job 全绿；下游 IMPL → CHECKLIST 全链完成，见 [CHECKLIST](CHECKLIST_a_13_research_watermark.md)。

---

## 1. 结论先行与变更清单

**结论**：A-13 采用 **M-A「报告产物水印」**——在 `core/validation.py` 新增水印常量与派生构造函数（能力常量驱动），`core/analytics.py` 在生成文本报告 / CSV / `report_data` 时自动注入水印，`core/engine_v2.py` 在 `additional_info` 挂结构化水印。**公共签名零变更、声明 schema 零变更、数值口径零变更**；包括 examples 在内的所有 `generate_report` 调用方都获得水印（无豁免面）。

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C-A13-1** | `core/validation.py` | 新增 `RESEARCH_WATERMARK_TEXT` / `_WATERMARK_REASON_TEXT` / `requires_research_watermark()` / `build_research_watermark()` | 新增（约 +30 行） |
| **C-A13-2** | `core/analytics.py` | `generate_report` 内部派生水印；`_generate_text_report` / `_generate_csv_report` 增 watermark 参数并写水印；`report_data` 增 `research_watermark` 键 | 修改（约 +22/−4） |
| **C-A13-3** | `core/engine_v2.py` | `additional_info["research_watermark"] = build_research_watermark()`（独立调用，**不**从 `report_data` 取） | 修改（+2） |
| **C-A13-4** | `tests/test_a13_research_watermark.py` | 新建 10 例（见 §5） | 新增（约 +260 行） |
| **C-A13-5** | `docs/CODE_WIKI.md` | 报告产物表补「研究内参水印」一行 + 便捷函数说明 | 文档 |
| **C-A13-6** | `CHANGELOG.md` | `[Unreleased] → ### Changed` 新增 A-13 一条 | 文档 |
| **C-A13-7** | `docs/PROGRESS.md` | §1.4.1 A-13 行 + §3.157 台账 + 批次关闭 | 文档 |

**非目标**（继承 RESEARCH §1）：基准指数数据链路、trials ledger / 多重检验校正、声明 schema 变更、V3、golden 重录、任何数值口径改动。

---

## 2. 决策表（D-A13-1..8，含拒绝方案与代价）

| ID | 决策 | 拒绝的替代方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-A13-1** | 范围 = 水印硬化；基准/多重检验不实现，排期 U-P051b-8 + 基准数据链路 | ① 最小基准接入（`create_benchmark_from_universe`）；② 全量基准 + trials | 复核已降级为已披露边界；审计建议原文即「水印 + 排期」；P3 档位 | 对外可比性仍缺（水印如实披露） |
| **D-A13-2** | 水印文本/原因常量置于 `core/validation.py`，调用处禁止硬编码字面量 | 在 analytics / engine 各写一份 | 双真值源，能力升级时易漏改 | 多一次函数调用 |
| **D-A13-3** | 触发条件 = `requires_research_watermark()` = `not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)` | 硬编码 `True` / 读 `cfg.benchmark` | 硬编码在能力落地后需再改；`cfg.benchmark` 只是配置表面，非实现能力 | 无 |
| **D-A13-4** | 载体 = 文本报告首部 banner + CSV 表头后首数据行 + `report_data["research_watermark"]` + `additional_info["research_watermark"]`；**声明 10 键 / schema "1.0" 不动** | 在 `validation_declaration` 增 `research_use_only` 键 | 破坏 10 键契约锁（`test_validation_declaration`）+ schema 版本 | 机器可读声明与报告水位两处，字段名需一致（用同一构造函数） |
| **D-A13-5** | **不新增任何函数参数**：水印在 `generate_report` 内部自动派生，所有调用方（含 examples / 便捷函数）强制生效 | ① `research_watermark: str | None = None` 关键字参数；② 默认 `None` 仅引擎传值 | ①/② 都会给 examples 直调留豁免面，与审计「报告**强制**水印」不符（Step 2 P3-3） | 无法按单次调用关闭水印（如确需，未来另立开关并走设计复审） |
| **D-A13-6** | 引擎**独立**调用 `build_research_watermark()`，不从 `report_data` 取值 | `additional_info["research_watermark"] = report_data["research_watermark"]` | 4 个既有引擎测试 mock `generate_report` 返回 `{metrics, charts, reports}`，取值会 KeyError（`test_p023/test_p025/test_p050/test_rebalance_exits`） | 同一函数两次调用（纯函数，结果相等） |
| **D-A13-7** | 水印文本 = 固定中文常量 + 动态原因列表（`reasons` ASCII 键 + `reasons_text` 中文句）；**不含时间戳 / commit / 绝对路径** | 水印含生成时间或 commit | 破坏产物可复现 diff；golden/对拍面引入噪声 | 无法从水印直接定位生成源（manifest 已承担） |
| **D-A13-8** | CSV 水印行 = **表头后第一数据行**（3 列：`研究内参（不可对外发布）` / 空 / 原因汇总） | ① 末行；② 新增第 4 列；③ 不改 CSV | ① 易被忽略；② 破坏 3 列结构；③ 报告面无水印 | 严格按位置解析首行的外部脚本会读到水印行（仓内无此类解析，E3 C-A13-10） |

**ADR-0010 三问**（新增面 = validation 两个 helper + analytics 内部注入）：
1. **放哪层？** Layer-1（`core/` 运行时报告路径）；不新增服务 / 工具 / 配置项。
2. **激活条件？** 无条件常开，由能力常量派生；当 `BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED` 变 `True` 时自动关闭（无悬空登记面）。
3. **未激活副作用 = 0？** 不新增外部依赖、不启动进程、不扫描文件；未激活（双能力 True）时仅多一次纯函数调用，报告产物与现状逐字相同。

---

## 3. 接口与数据流

### 3.1 `core/validation.py`（C-A13-1）

```python
RESEARCH_WATERMARK_TEXT = "研究内参，仅供内部研究，不可对外发布"

# 已知限制文案提取为模块级常量（Step 4 P2-1 落回）：
# KNOWN_LIMITATIONS 与水印原因共用同一真值源，消除双真值源漂移风险；
# 渲染值逐字不变（既有 len==5 断言与字符串值不受影响）
_LIMITATION_NO_MULTI_TESTING = "未做多重检验校正（无 trials 登记）"
_LIMITATION_NO_BENCHMARK = "基准指数未实现（benchmark 为占位字段）"
# KNOWN_LIMITATIONS 同步改写为：[_LIMITATION_NO_MULTI_TESTING, "数据层无 point-in-time 版本轴",
#   _LIMITATION_NO_BENCHMARK, "V2 目标持仓为整数股且含 0.985 现金缓冲系数",
#   "V3 为筛选器定位：同日收盘成交、无风控/待执行队列"]

_WATERMARK_REASON_TEXT: dict[str, str] = {
    "benchmark_unsupported": _LIMITATION_NO_BENCHMARK,
    "multiple_testing_unsupported": _LIMITATION_NO_MULTI_TESTING,
}


def requires_research_watermark() -> bool:
    """缺基准实现或缺多重检验校正 → 报告必须带研究内参水印。"""
    return not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)


def build_research_watermark() -> dict[str, Any]:
    """结构化水印（报告产物与 additional_info 共用同一真值源）。"""
    reasons = []
    if not BENCHMARK_SUPPORTED:
        reasons.append("benchmark_unsupported")
    if not MULTIPLE_TESTING_SUPPORTED:
        reasons.append("multiple_testing_unsupported")
    return {
        "required": bool(reasons),
        "text": RESEARCH_WATERMARK_TEXT if reasons else None,
        "reasons": reasons,
        "reasons_text": [_WATERMARK_REASON_TEXT[r] for r in reasons],
    }
```

- 返回键集固定 **4 键**；`required=False` 时 `text=None`、`reasons=[]`。
- **不改** `SCHEMA_VERSION` / 能力常量 / `build_validation_declaration`；`KNOWN_LIMITATIONS` 仅把两条字面量替换为常量引用（渲染值逐字不变，Step 4 P2-1 落回）。

### 3.2 `core/analytics.py`（C-A13-2）

```python
from core.validation import build_research_watermark  # 新增 import（无环：validation → metrics 单向）

def generate_report(self, output_dir: Path) -> dict[str, Any]:
    ...
    watermark = build_research_watermark()
    self._generate_text_report(metrics, report_path, watermark)
    self._generate_csv_report(metrics, csv_report_path, watermark)
    report_data = {
        "metrics": metrics,
        "charts": {...},
        "reports": {...},
        "research_watermark": watermark,   # 仅新增此键
    }
```

- `_generate_text_report(self, metrics, output_path, watermark: Mapping[str, Any] | None = None)`：`watermark["required"]` 为真时在首行前写 5 行 banner（分隔线 / `[研究内参] 研究内参，仅供内部研究，不可对外发布` / `原因：<reasons_text 以「；」连接>` / `详见 results.additional_info.validation_declaration` / 分隔线 + 空行），随后原报告内容逐字不变。
- `_generate_csv_report(..., watermark=None)`：`required` 为真时 `csv_data` 首插入 `["研究内参（不可对外发布）", "", "；".join(reasons_text)]`；表头 `指标名称,数值,备注` 与其余行逐字不变。
- 公共签名 `generate_report(snapshots, trades_df, output_dir, *, risk_free_rate=...)` 与 `PerformanceAnalyzer.generate_report(output_dir)` **零变更**。

### 3.3 `core/engine_v2.py`（C-A13-3）

```python
from core.validation import build_research_watermark, build_validation_declaration

additional_info["research_watermark"] = build_research_watermark()
```

- 位置紧随 `validation_declaration` 之后（同一披露区块）；**不读** `report_data`（D-A13-6）。
- `results` 其余键与顺序不变；4 个 mock `generate_report` 的既有测试零改动。

### 3.4 数据流

```
能力常量 (BENCHMARK_SUPPORTED / MULTIPLE_TESTING_SUPPORTED)
        │
        └─► build_research_watermark() ──┬─► analytics.generate_report
                                          │      ├─► performance_report.txt（首部 banner）
                                          │      ├─► performance_metrics.csv（表头后首行）
                                          │      └─► report_data["research_watermark"]
                                          └─► engine_v2._generate_results
                                                 └─► additional_info["research_watermark"]

validation_declaration（10 键，schema 1.0）── 不变 ──► additional_info
```

---

## 4. 不变量（INV-A13-1..7）

| ID | 不变量 | 核验方式 |
|---|---|---|
| **INV-A13-1** | `validation_declaration` 恰 10 键、`schema_version == "1.0"`、`len(known_limitations) == 5` 逐字不变 | 既有 `test_validation_declaration.py` 原样通过（零改动） |
| **INV-A13-2** | 绩效数值零变化：水印不触碰 `calculate_performance_metrics` / `compute_metrics` 路径 | T-A13-09 + 全量回归 |
| **INV-A13-3** | 公共签名零变更：`generate_report(snapshots, trades_df, output_dir, *, risk_free_rate=...)` 与 `PerformanceAnalyzer.generate_report(output_dir)` | `inspect.signature` 断言 |
| **INV-A13-4** | 水印条件由能力常量派生；monkeypatch 双能力 True 后水印自动消失 | T-A13-02 / T-A13-03 |
| **INV-A13-5** | `report_data` 仅新增 `research_watermark` 1 键，原 `metrics/charts/reports` 三键不变 | T-A13-07 |
| **INV-A13-6** | 水印文本可复现：不含时间戳 / commit / 绝对路径；连续两次构造逐值相等 | T-A13-10 |
| **INV-A13-7** | `additional_info` 仅新增 `research_watermark` 1 键；不依赖 `report_data`（mock 兼容） | T-A13-08 + 4 个既有 mock 测试原样通过 |

---

## 5. 测试设计（`tests/test_a13_research_watermark.py`，10 例）

| ID | 用例 | 断言要点 |
|---|---|---|
| **T-A13-01** | 默认水印结构 | `build_research_watermark()`：`required=True`、`text==RESEARCH_WATERMARK_TEXT`、`reasons==["benchmark_unsupported","multiple_testing_unsupported"]`、`reasons_text` 两条、键集恰 4 键；另断言 `_WATERMARK_REASON_TEXT` 每值 ∈ `KNOWN_LIMITATIONS`（Step 4 P2-1 交叉锁） |
| **T-A13-02** | 能力翻转 → 水印消失 | monkeypatch `BENCHMARK_SUPPORTED=True` + `MULTIPLE_TESTING_SUPPORTED=True` → `required=False`、`text=None`、`reasons==[]` |
| **T-A13-03** | 单能力缺失 → 仍需要 | 四组合（F/F、T/F、F/T、T/T）逐一断言 `requires_research_watermark()` |
| **T-A13-04** | 文本报告 banner | 便捷 `generate_report(...)`（无额外参数）→ txt 前 5 行含 `[研究内参]` / `原因：` / 分隔线；`回测性能报告` 仍在；**证明 examples 路径无豁免** |
| **T-A13-05** | 能力翻转 → txt 无 banner | 同 T-A13-02 的 monkeypatch 下生成 → 首行 == `回测性能报告` |
| **T-A13-06** | CSV 水印行位置 | 读 `performance_metrics.csv`：line0 == `指标名称,数值,备注`；line1 以 `研究内参（不可对外发布）` 开头；列数仍 3 |
| **T-A13-07** | `report_data` 结构 | 键集 == `{metrics, charts, reports, research_watermark}`；水印 dict == `build_research_watermark()` |
| **T-A13-08** | 引擎接线 | 小样本引擎运行：`additional_info["research_watermark"]["required"] is True`；且 `validation_declaration` 仍 10 键 / schema "1.0"（INV-A13-1/7 同测） |
| **T-A13-09** | 数值零变化 | 同一快照序列：`report_data["metrics"]` 与 `compute_metrics(total_values, risk_free_rate=...)` 的 `total_return/annual_return/sharpe_ratio/max_drawdown` 逐值相等 |
| **T-A13-10** | 可复现性 | 两次 `build_research_watermark()` 相等；`text`/`reasons_text` 不含 `\d{4}-\d{2}-\d{2}`、`commit`、`C:\\`/`/tmp`；`inspect.signature` 断言 INV-A13-3 |

**测试夹具**：`PortfolioSnapshot` 合成序列（≥60 交易日，跨月）+ 空 trades；`MPLBACKEND=Agg`。**预注册红态**：S1 仅落测试文件 → **collection error**（`ImportError: cannot import name 'build_research_watermark'`；1 error / 0 collected，10 例 0 执行——模块级 import 失败属 pytest 收集失败语义，非「10 failed」，Step 4 P3-1 订正）；部分实现态（validation 已落而 analytics/engine 未落）另列：T-A13-04/06/07/08 因无 banner/水印行/键失败。

---

## 6. 风险与回退

| ID | 风险 | 缓解 / 回退 |
|---|---|---|
| **R-A13-1** | CSV 首数据行影响外部解析 | 仓内无解析（E3 C-A13-10：streamlit 仅用文件名 marker）；CODE_WIKI 标注行位置；回退 = 删 `csv_data` 首插入一行（单行 diff） |
| **R-A13-2** | 引擎 mock 测试 KeyError | D-A13-6 独立调用，不读 `report_data`；回退 = 引擎侧改回读取并同步 4 个 mock（不采用） |
| **R-A13-3** | import 环 | `validation → metrics` 单向（E3 已核 `metrics.py` 仅 numpy/dataclasses）；回退 = analytics 内延迟导入 |
| **R-A13-4** | 中文编码 | 既有 txt 以 utf-8 写、csv 以 utf-8-sig 写；沿用，不新增编码面 |
| **R-A13-5** | golden / 数值 | 水印不触碰 metrics；golden 25 零重录；回退 = 仅撤销 C-A13-2 的 txt/csv 注入（保留结构化字段） |
| **R-A13-6** | 能力升级后水印残留 | T-A13-02/03 覆盖派生逻辑；回退 = 改常量即自动关闭 |

---

## 7. U/O 收口

| ID | 裁决 |
|---|---|
| **U-A13-1** | 已裁决（D-A13-4）：声明 10 键 / schema 1.0 不动 |
| **U-A13-2** | 已裁决（D-A13-3）：条件由能力常量派生 |
| **U-A13-3** | **已裁决（D-A13-8）**：CSV 水印行 = 表头后第一数据行 |
| **U-A13-4** | **已裁决（D-A13-7）**：固定文本 + 动态 `reasons_text` 中文原因列表 |
| **U-A13-5** | **已裁决（D-A13-5）**：不新增参数，所有调用方（含 examples）强制生效，无豁免面 |
| **O-A13-1** | 承接：基准数据链路独立批次（`create_benchmark_from_universe` 未接入） |
| **O-A13-2** | 承接：trials ledger / 多重检验校正沿 U-P051b-8 |
| **O-A13-3** | 承接：V3 无报告产物，水印不覆盖 V3 |
| **O-A13-4** | 承接：水印为工程控制，非监管/合规声明 |

---

## 8. 与 RESEARCH 对照（防归因扭曲）

| RESEARCH 结论/决策 | DESIGN 落点 | 一致性 |
|---|---|---|
| §0-3 / D-A13-1：水印硬化，不实现基准/多重检验 | §1 非目标 + D-A13-1 | ✅ |
| D-A13-2：常量置于 validation.py | C-A13-1 §3.1 | ✅ |
| D-A13-3：`requires_research_watermark()` 派生 | §3.1 + T-A13-03 | ✅ |
| D-A13-4：声明不动、水印落报告与 additional_info | C-A13-2/3 + INV-A13-1 | ✅ |
| D-A13-5：默认向后兼容 | **修订为更强形态**：不新增参数（D-A13-5 in §2）——原「默认 None」会留 examples 豁免面（Step 2 P3-3/U-A13-5），DESIGN 显式升级为强制生效 | ✅（有据修订，已登记） |
| D-A13-6：无新依赖 / 不重录 golden / 文本无时间戳 | D-A13-7 + R-A13-5 + T-A13-10 | ✅ |

---

## 9. Step 4 复审记录（独立 agent 只读 + 反方角色，2026-12-09）

- **判定**：**PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 2 P3；P2-1/P3-1 落回后放行 Step 5）。复审基座异构（与作者不同模型）。
- **七主线读数**：
  - **git 现场**：HEAD `b38364e`；未跟踪文件恰为 RESEARCH + DESIGN 两个 a_13 文档。✅
  - **契约形态**：D-A13-1..8 逐行三要素（拒绝方案/理由/代价）齐备；ADR-0010 三问答案具体。✅
  - **签名可实现**：validation 常量 L17/L18 调用时读取（monkeypatch 可行）；analytics 注入点（L330/L360-367/L379-381/L428/L465-485）与提议逐点吻合；engine 插入点 L2378-2383 + L79 既有 import；**import 无环**（metrics 仅 numpy/dataclasses/typing、tracker 仅 config/execution/futures_accounting，无回边；pyproject 三条 lint-imports 契约均不约束 intra-core 边）。✅
  - **mock 兼容**：4 文件 return_value 实测均为 `{"metrics": {}, "charts": {}, "reports": {}}`（p023 L151 / p050 L149 / p025 L219 / rebalance L280），patch 目标 `core.engine_v2.generate_report`；engine 仅读 3 键（L2426-2428）→ D-A13-6 推理成立。✅
  - **测试设计**：T×10 断言可机械执行；INV×7 承载齐；tests/ 对 txt 首行/CSV 表头/两处键集均无既有断言（grep 0 命中），注入无隐性破坏面。✅（红态计数 P3-1 订正）
  - **归因扭曲**：单列核验——D-A13-5 冲突如实标「修订为更强形态」并引 Step 2 P3-3，未伪装一致；设计新增事实断言 4 条（utf-8/utf-8-sig、mock 键集、仓内无 CSV 位置解析、engine 读 3 键）经独立验证全部为真。✅
  - **内部一致性**：D8/INV7/T10/R6/U5/O4/C7 计数相符；基线读数与 RESEARCH 逐值一致。✅
- **反方施压三点独立裁决**：
  - **D-A13-5（无参数、永远强制）→ 维持**：豁免面恰是 Step 2 P3-3 禁止项；水印是诚实性标记而非防篡改机制，对外演示走 O-A13-4 流程级评估（可选增强：CODE_WIKI 补对外发布流程指针，不阻塞）。
  - **D-A13-8（CSV 表头后首行）→ 维持**：全仓 `performance_metrics.csv` 仅 6 类命中（生成点/manifest 映射/streamlit 文件名 marker 实读不解析/demo 日志/docs），无按行位置读取者；P-061 sha256 对比双侧同规则重生成不受影响。
  - **D-A13-7 双真值源 → 修订**（即 P2-1）：文案提取常量共用 + 交叉断言，Step 5 前落定（已落回 §3.1 + T-A13-01）。
- **发现与落回（3 条全收口）**：
  - **P2-1** `_WATERMARK_REASON_TEXT` 两条文案与 `KNOWN_LIMITATIONS[0]/[2]` 逐字重复（双真值源，与 D-A13-2 自身拒绝理由矛盾；既有测试链无法捕获漂移）→ §3.1 提取 `_LIMITATION_NO_MULTI_TESTING` / `_LIMITATION_NO_BENCHMARK` 模块级常量共用 + T-A13-01 增交叉断言（已修）。
  - **P3-1** 红态预测「10 failed / 0 passed」不符 pytest 语义（模块级 ImportError = collection error，1 error / 0 collected）且混写两场景 → §5 预注册改写为 collection error + 部分实现态另列（已修）。
  - **P3-2** mock 行号偏 1（设计「约 L150/218/148/279」vs 实测 L151/219/149/280）→ 在「约」容差内，备忘不落回。
- **复审诚实边界**（复审员自报）：validation/analytics/engine 关键区段、metrics/tracker 全部 import、pyproject 契约区、4 个 mock 文件、test_validation_declaration.py、data.py 实读实测；RESEARCH/DESIGN 全文精读；未运行 pytest（只读约束）。
