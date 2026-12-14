# DESIGN — O-A13-1：基准数据链路（benchmark）

> **批次**：O-A13-1（观察项承接；A-13 关闭时登记为「基准数据链路独立批次」，观察派生 ID 沿用 U-TSP-1 / U-UI-1 先例）
> **日期**：2026-12-15
> **上游**：[RESEARCH](RESEARCH_o_a13_1_benchmark_link.md)（Step 1-2 完成；Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1 / 2 P2 / 12 P3 全落回，见 RESEARCH §10）
> **下游**：[IMPL_o_a13_1_benchmark_link.md](IMPL_o_a13_1_benchmark_link.md)（Step 5-6）→ [CHECKLIST_o_a13_1_benchmark_link.md](CHECKLIST_o_a13_1_benchmark_link.md)（Step 7-10）
> **基线**：`d88646a`（A-06 关闭；工作树仅本批 RESEARCH 未跟踪）；collect **1930** / 全量 **1929 passed + 1 skipped** / mypy **170 files 0** / black **367** / lint-imports **3 kept** / `uv lock --check` exit 0 / 覆盖率 **90.36%**
> **档案位**：T1（Layer-1：`core/` 指标/引擎/报告 + `tests/`；含配置语义变更）
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 3-4 结论（Step 4 独立复审 **PASS-WITH-COMMENTS** 0 P1 / 0 P2 / 3 P3 全落回，见 §11）已由 IMPL / CHECKLIST 承接；**Step 10 落回**：D-OA13-6 / R-OA13-6 退化 TE 判据由「精确 0」修订为 `<= IR_TE_EPSILON(1e-12)`（审计 P2-2，含绝对量纲与误判方向披露）、§3.3 `active_metrics` 注解订正为 `dict[str, float | int]`（P3-1）、§5.1 追加 T-OA13-13（13 例）。门禁实测 collect **1943** / 全量 **1942 passed + 1 skipped** / mypy **171·0** / black **369** / coverage **90.41%**；feat `5d69221` + CI run `49369312373` 六 job 全绿。
> **契约**：SPEC_PROCESS L133（Step 3）｜L512-516（ADR-0010 三问全文）｜F4 来源表见 RESEARCH §4.3

---

## 1. 结论先行与变更清单

**结论**：O-A13-1 采用 **「universe 代理基准 + 相对指标独立模块」**——`core/benchmark.py` 新增基准构造与主动指标（算术/几何超额、跟踪误差、信息比率）；`cfg.benchmark` 从占位字符串升级为 **基准源 token**（`universe_equal_weight` / `universe_mktcap_weight`），官方指数点位只保留**注册表 seam + setup 期显式拒绝**；`BENCHMARK_SUPPORTED` 真值化为 `True` 使水印 reasons 自动减项；`comparable` 改为 **per-run**（`BENCHMARK_SUPPORTED and benchmark_applied`）。

**契约面保持**：`validation_declaration` 10 键 / schema `"1.0"` / `known_limitations` **5 条**；`benchmark` 子字典仍 **2 键**；`METRICS_METHOD` **6 键**；`report_data` 顶层 **4 键**；golden 16 个 JSON 零重录。

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C-OA13-1** | `core/benchmark.py` | 新增：2 个源 token + `SUPPORTED_BENCHMARK_SOURCES` + `BENCHMARK_METHOD` + `validate_benchmark_source` / `build_benchmark_returns` / `compute_active_metrics` | 新增（约 +150 行） |
| **C-OA13-2** | `core/validation.py` | `BENCHMARK_SUPPORTED=True`；`_LIMITATION_NO_BENCHMARK` 文案改写；`build_validation_declaration` 增 `benchmark_applied` 关键字 | 修改（约 +6/−4） |
| **C-OA13-3** | `core/analytics.py` | `PerformanceAnalyzer` 增 `benchmark_returns` 属性 + `set_benchmark_returns`；`calculate_performance_metrics` 先按日期去重快照（keep last）再算主动指标并合并；txt/CSV 增「基准与超额指标」节；便捷 `generate_report` 增可选关键字 | 修改（约 +60/−3） |
| **C-OA13-4** | `core/engine_v2.py` | setup 期基准源校验；`_generate_results` 构造基准序列、传报告、`additional_info["benchmark"]`、声明传 `benchmark_applied` | 修改（约 +35/−2） |
| **C-OA13-5** | `core/config.py` | `benchmark` 字段注释改为 token 语义（**字段类型/默认值不变**） | 注释（±1） |
| **C-OA13-6** | `tests/test_o_a13_1_benchmark_link.py` | 新建 12 例（见 §5）；**Step 10 追加 T-OA13-13**（退化 TE，P2-2 落回）→ 13 例 | 新增（约 +330 行；Step 10 后实测 403 行） |
| **C-OA13-7** | `tests/test_a13_research_watermark.py` | T-A13-01 reasons 期望改为 1 项；T-A13-10 签名锁扩为含 `benchmark_returns` | 修改（2 处） |
| **C-OA13-8** | `tests/test_validation_declaration.py` | `test_rf_and_benchmark_passed_through` 改用 supported token 并断言 `comparable is True`；新增「未支持 token 抛 ValueError」覆盖在新文件 | 修改（1 例） |
| **C-OA13-9** | `docs/CODE_WIKI.md` / `CHANGELOG.md` | 基准 token 表 + 相对指标口径 + 报告新节；`[Unreleased] → Changed` 一条 | 文档 |
| **C-OA13-10** | `docs/PROGRESS.md` | §1.4 O-A13-1 行 + §3.xxx 台账 + 批次关闭（Step 10） | 文档 |

**非目标**（继承 RESEARCH §1）：多重检验校正 / trials ledger（U-P051b-8）；官方指数 pkl 数据采购与加载；自定义固定权重基准；图表叠加基准曲线；V3；golden 重录；声明 schema / `METRICS_METHOD` / `report_data` 键集变更。

---

## 2. 决策表（D-OA13-1..14）

| ID | 决策 | 拒绝的替代方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-OA13-1** | 基准源 = **universe 代理**（等权默认 / 市值加权可选）；官方指数点位**不实现**，仅在 `SUPPORTED_BENCHMARK_SOURCES` 注册表留 seam | ① 指数 pkl 直读；② 外部指数服务；③ 全市场等权（非 universe） | ① F-14/F-15：数据层无指数入口、仓内 0 个指数文件；② 联网违反离线可复现；③ 全市场等权与策略可投资域不同，K-2 的「同期同域」不成立 | 与官方指数**不可直接比较**（K-2）；须在 limitation 文案与报告节标题显式写「代理基准」 |
| **D-OA13-2** | `cfg.benchmark` 语义 = token：`None` / `universe_equal_weight` / `universe_mktcap_weight`；其他非 None 值在 `setup()` 抛 `ValueError` | ① 保持占位、配置了也不算；② 接受任意字符串并静默跳过；③ 新增 `benchmark_source` 配置字段 | ① 批次目标未达成；② 静默降级（O-A06 纪律）；③ 双字段语义冲突；既有 `sizing.method` setup 期校验（engine_v2 L277-282）是仓内先例 | 既有 `benchmark="000300.SH"` 从「仅登记」变为「报错」→ 1 例契约测试更新 + CHANGELOG 迁移说明 |
| **D-OA13-3** | 加权口径 = **按日市值加权**（`cfg.mktcap_file` 必须存在），权重只在当日「有有效收益且可买」的成分内归一。**「可买」口径披露（Step 4 P3-1）**：`universe.buyable` 随 `next_day_tradable_mode` 漂移——`oracle` 模式下含次日可交易语义（`universe_filter_clean.py` L494-495），默认 `ignored` 仅当日口径；基准成分集随之同步，不另行定义独立口径 | ① `create_benchmark_from_universe(weights=dict)` 固定权重；② 同时输出等权与加权两条基准 | ① 无配置面承载固定权重；② 报告/声明/测试面翻倍，且 K-1 只需一条同期基准 | 无 mktcap 数据时加权模式**直接报错**（不可用），不做等权回退；oracle 模式下基准与实际可执行域一致、与「当日收盘口径」的直觉有偏差 |
| **D-OA13-4** | 日期对齐 = **组合快照按日期去重（keep last）→ 与基准取日期交集 + 任一侧 NaN 期剔除 + 不 ffill**；有效对齐期 `<2` 时不算相对指标，状态 `insufficient_overlap` | ① 求交后静默丢弃（不计数）；② 基准 ffill；③ 拒绝运行；④ 按快照原始列表直接对齐（含同日重复） | ① 无法审计样本量；② ffill 制造虚假收益（U-OA13-2 反向）；③ 部分缺失即拒绝过严；④ 末日重复快照使索引重复，`concat/reindex` 歧义（Step 3 探针实测 9 条快照 / 8 个唯一日期） | 指标样本可能小于组合期数；须在 `additional_info["benchmark"]` 暴露 `periods` / `excluded_periods`；相对指标与绝对指标的年化窗口可能不同（须在报告节写「对齐期数」） |
| **D-OA13-5** | 超额口径 = **算术逐期差**（用于 TE/IR）+ **几何链接**（区间可比）两者并列 | ① 仅算术；② 仅几何；③ 对数超额 | ① 单算术在长期区间不可比；② 单几何无法给出逐期主动收益分布；③ 无锚点支持且解释成本高 | 报告两行、方法声明两条；消费方须明确取哪一口径 |
| **D-OA13-6** | TE = `std(active, ddof=1)*sqrt(252)`；IR = `mean(active)*252 / TE`（TE=0 → `0.0`）；年化 252 复用 `ANNUALIZATION_DAYS` | ① 仅超额不实现 TE/IR（归 P-046d）；② `ddof=0`；③ 不年化 | ① U-OA13-7 倾向 (a)，外部锚点已补强；② OS-1 `information_ratio` 函数体为 `ddof=1`；③ 不年化无法跨策略比较（AC-4 分子分母同口径） | ffn 的 std `ddof` 未逐字取证（RESEARCH §10.5 E5-②），对拍时须声明潜在口径差。**Step 10 P2-2 落回（口径收窄）**：退化判据由「精确 0」改为「`<= IR_TE_EPSILON`（1e-12 年化 TE）」——恒定主动收益下 `std` 的浮点残差约 1e-16，精确判零会让 IR 放大到 1e16 并写入声明为 `comparable: True` 的报告；`sharpe_ratio` 的 `vol<=0` 同类近零问题未修（不在本批，登记 O-OA13-5） |
| **D-OA13-7** | 能力常量 `BENCHMARK_SUPPORTED=True`（universe 代理能力已具备）+ **per-run** `comparable = BENCHMARK_SUPPORTED and benchmark_applied` | ① 常量保持 False（水印 reasons 不减，与批次目标冲突）；② `comparable` 恒 True（配置即声称可比）；③ 声明 `benchmark` 子字典扩键 | ① 批次范围「真值化」未达成；② 违背 K-2/K-4；③ schema 形态变更超出本批范围 | 无基准的 run 不再因「基准未实现」打水印，改由 `declaration.benchmark.configured/comparable` 表达（D-14） |
| **D-OA13-8** | `KNOWN_LIMITATIONS` **保持 5 条**，仅改写基准文案为「基准仅支持股票池代理（等权/市值加权），不支持官方指数点位」 | ① 删 1 条变 4 条；② 新增第 6 条；③ 保留旧文案 | ① 要同步改 2 处条数锁，属契约弱化；② 同样破锁；③ 旧文案与事实不符 | 文案变长；`benchmark_unsupported` 原因在生产态不可达（仅 monkeypatch 能力 False 时出现） |
| **D-OA13-9** | 报告接线 = 相对指标写入 `report_data["metrics"]`（新增键）；txt/CSV 增「基准与超额指标」节；**`report_data` 顶层保持 4 键** | ① 新增 `report_data["benchmark"]` 键；② 图表叠加基准曲线；③ 另写独立 CSV | ① 破 4 键锁（test_a13 L167）；② 展示层扩展无测试承载，非本批必需；③ 产物清单/manifest 面扩大 | 图表看不到基准曲线（登记 O-OA13-1）；`metrics` 键集变为条件性，消费方须按键存在性判断 |
| **D-OA13-10** | 公共签名**加法式**扩展：`generate_report(..., *, benchmark_returns=None)`；`PerformanceAnalyzer` 增 `set_benchmark_returns`（`generate_report(self, output_dir)` 不变） | ① 保持签名零变更，由引擎自行渲染基准节（重复报告逻辑）；② 把基准序列塞进 snapshots/trades；③ 全局状态 | ① 库调用方永远得不到基准报告；② 污染数据契约；③ 不可重入 | 更新 T-A13-10 签名锁（A-13「零变更」约束在本批**显式解除**，须在 CHECKLIST 记录） |
| **D-OA13-11** | 声明 API：`build_validation_declaration(..., benchmark_configured=False, benchmark_applied=False)`；`benchmark` 子字典仍 2 键 | ① 引擎直接传 `comparable`；② 子字典加 `source/applied/periods`；③ 升 schema 版本 | ① 破坏「字段来自运行时状态或能力常量」的模块契约；② 超出批次范围、破精确断言；③ 无必要 | 细节（source/periods/method）须到 `additional_info["benchmark"]` 查看 |
| **D-OA13-12** | 复用决策：**Build** 自建 `core/benchmark.py`；等权分支**复用** `create_benchmark_from_universe`（闭 G-OA13-2）；**Adapter** 以公式级对拍（empyrical/ffn 未安装，见 §10） | ① Adopt 生产依赖；② Fork 其实现；③ 改造 `create_benchmark_from_universe` 签名承载 mask/按日权重 | ① 第二真值源 + 6 年无发布（RESEARCH §8）；② 公式公开、Fork 引入许可证/维护负担；③ attribution 固定权重语义与新按日权重混杂，且影响其 2 例测试 | 无运行时库对拍，只有公式级对拍（诚实降级）；等权公式与 attribution 函数保持单源 |
| **D-OA13-13** | V3 不纳入本批 | V3 同步接线 | F-06：`cfg.benchmark` 在 V3 零命中；O-A13-3 已登记 V3 无报告产物 | V3 仍无基准能力 |
| **D-OA13-14** | 水印 reasons **只随能力常量真值化减项**，不新增 per-run 原因（如 `benchmark_not_configured`） | 给 `build_research_watermark` 增 per-run 参数 / 引擎传入 configured | 会改零参签名并影响所有报告产物；per-run 缺席已由 `declaration.benchmark.configured=False` 表达（K-4） | 无基准 run 的水印不再提基准，须读声明 |

**ADR-0010 三问**（新增面 = `core/benchmark.py` + `cfg.benchmark` token 语义 + 声明新关键字）：

1. **放哪层？** **Layer-1**（`core/` 运行时指标/引擎/报告）。不新增服务、工具、CLI 或配置字段；官方指数源只在**代码注册表** `SUPPORTED_BENCHMARK_SOURCES` 留 seam（未激活零实现）。
2. **激活条件？** universe 代理基准：`cfg.benchmark` 非 None 即激活（显式配置才计算）；官方指数源：需指数 pkl 数据接入后注册新 token —— **当前无触发，不实现**（登记 O-OA13-2）。
3. **未激活副作用 = 0？** `cfg.benchmark=None`（默认）时：不调用基准构造函数、不加载 mktcap、不访问 `universe.buyable`、`metrics` / `report_data` / `additional_info` 键集不变、不新增 I/O；`core/benchmark.py` 仅被 import，模块级零副作用。**唯一全局变化** = `BENCHMARK_SUPPORTED` 真值化导致水印 reasons 减项 —— 这是批次显式目标，不是未激活副作用。

---

## 3. 接口与数据流

### 3.1 `core/benchmark.py`（C-OA13-1，新建）

```python
"""基准数据链路（O-A13-1）。

口径来源：RESEARCH K-3（逐期主动收益）+ OS-1/OS-2（双实现锚点）。
官方指数点位未实现：不在 SUPPORTED_BENCHMARK_SOURCES 内的 token 在 setup 期
显式 ValueError，不静默降级（D-OA13-1 / D-OA13-2）。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from core.attribution import create_benchmark_from_universe
from core.metrics import ANNUALIZATION_DAYS

BENCHMARK_UNIVERSE_EQUAL = "universe_equal_weight"
BENCHMARK_UNIVERSE_MKTCAP = "universe_mktcap_weight"
SUPPORTED_BENCHMARK_SOURCES = frozenset(
    {BENCHMARK_UNIVERSE_EQUAL, BENCHMARK_UNIVERSE_MKTCAP}
)
# 预留：官方指数源（如 "index:000300.SH"）待指数 pkl 数据接入后在此注册（O-OA13-2）
# Step 10 P2-2 落回：年化 TE 低于该阈值视为退化（恒定主动收益的浮点噪声），IR 返回 0.0
IR_TE_EPSILON = 1e-12

BENCHMARK_METHOD: dict[str, object] = {
    "annualization_days": ANNUALIZATION_DAYS,
    "equal_weight": "mean(daily returns of buyable constituents), skipna",
    "mktcap_weight": "sum(r_i*mktcap_i)/sum(mktcap_i) over valid constituents",
    "alignment": "date intersection; drop NaN either side; no ffill; require >=2",
    "active_return": "portfolio_return - benchmark_return (per period, arithmetic)",
    "tracking_error": "std(active_return, ddof=1)*sqrt(252)",
    "information_ratio": "mean(active_return)*252/tracking_error (TE<=1e-12 -> 0.0)",
    "benchmark_total_return": "(1+b).prod()-1 over aligned periods",
    "excess_return_geometric": "(1+portfolio_aligned)/(1+benchmark)-1",
}


def validate_benchmark_source(source: str | None, *, mktcap_available: bool) -> None:
    """setup 期校验（D-OA13-2）：未支持 token / 缺 mktcap → ValueError。"""
    if source is None:
        return
    if source not in SUPPORTED_BENCHMARK_SOURCES:
        raise ValueError(
            "benchmark 仅支持 universe 代理基准 "
            f"{sorted(SUPPORTED_BENCHMARK_SOURCES)}；官方指数点位未实现（接口预留）"
        )
    if source == BENCHMARK_UNIVERSE_MKTCAP and not mktcap_available:
        raise ValueError("benchmark=universe_mktcap_weight 需要配置 mktcap_file")


def build_benchmark_returns(
    source: str,
    universe_returns: pd.DataFrame,
    *,
    buyable: pd.DataFrame | None = None,
    mktcap: pd.DataFrame | None = None,
) -> pd.Series:
    """构造基准日收益（D-OA13-1/3）：mask 外与缺失成分不参与；不 ffill。

    「可买」语义随 next_day_tradable_mode：oracle 模式下 buyable 含次日
    可交易口径（universe_filter_clean.py L494-495），默认 ignored 仅当日
    （Step 4 P3-1 披露；本函数不做口径改写，与掩码原样一致）。
    """
    eligible = universe_returns.where(buyable) if buyable is not None else universe_returns
    if source == BENCHMARK_UNIVERSE_EQUAL:
        # 复用既有函数（闭 G-OA13-2）：weights=None → 逐行均值
        return create_benchmark_from_universe(eligible)
    if source == BENCHMARK_UNIVERSE_MKTCAP:
        if mktcap is None:  # setup 已拦截；此处为防御性契约
            raise ValueError("市值加权基准需要 mktcap 面板")
        weights = mktcap.where(eligible.notna())
        denom = weights.sum(axis=1).replace(0.0, np.nan)
        normalized = weights.div(denom, axis=0)
        return (eligible * normalized).sum(axis=1, min_count=1)
    raise ValueError(f"未支持的 benchmark 源: {source!r}")


def compute_active_metrics(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    *,
    periods: int = ANNUALIZATION_DAYS,
) -> dict[str, float | int]:
    """逐期主动收益指标（D-OA13-4/5/6）。

    对齐 = 日期交集 + 双侧 dropna；``benchmark_excluded_periods`` 按组合侧期数计。
    有效期 <2 时只返回计数字段（不伪造指标）。
    """
    frame = pd.DataFrame(
        {"portfolio": portfolio_returns, "benchmark": benchmark_returns}
    ).dropna()
    n = int(len(frame))
    result: dict[str, float | int] = {
        "benchmark_periods": n,
        "benchmark_excluded_periods": int(len(portfolio_returns) - n),
    }
    if n < 2:
        return result
    active = frame["portfolio"] - frame["benchmark"]
    portfolio_total = float((1.0 + frame["portfolio"]).prod() - 1.0)
    benchmark_total = float((1.0 + frame["benchmark"]).prod() - 1.0)
    tracking_error = float(active.std(ddof=1) * np.sqrt(periods))
    active_annual = float(active.mean() * periods)
    result.update(
        {
            "benchmark_total_return": benchmark_total,
            "portfolio_aligned_total_return": portfolio_total,
            "excess_return_arithmetic": float(active.sum()),
            "excess_return_geometric": float(
                (1.0 + portfolio_total) / (1.0 + benchmark_total) - 1.0
            ),
            "active_return_annual": active_annual,
            "tracking_error": tracking_error,
            "information_ratio": (
                active_annual / tracking_error if tracking_error > IR_TE_EPSILON else 0.0
            ),
        }
    )
    return result
```

- **导入方向**：`benchmark → attribution`（attribution 只 import numpy/pandas/logging，无回边）与 `benchmark → metrics`（只取 `ANNUALIZATION_DAYS`），无环、不违反 C1/C2。
- **几何超额分母**：日收益边界使 `benchmark_total > -1`；不额外加不可能的防御分支。

### 3.2 `core/validation.py`（C-OA13-2）

```python
BENCHMARK_SUPPORTED = True  # universe 代理基准已实现；官方指数点位未实现（core/benchmark.py）

_LIMITATION_NO_BENCHMARK = "基准仅支持股票池代理（等权/市值加权），不支持官方指数点位"


def build_validation_declaration(
    *,
    risk_free_rate: float,
    universe_report: Mapping[str, Any],
    execution_timing: str,
    benchmark_configured: bool = False,
    benchmark_applied: bool = False,
) -> dict[str, Any]:
    ...
        "benchmark": {
            "configured": bool(benchmark_configured),
            # per-run：能力具备 **且** 本次真的算出可对齐的主动指标（D-OA13-7）
            "comparable": bool(BENCHMARK_SUPPORTED and benchmark_applied),
        },
```

- `requires_research_watermark` / `build_research_watermark` **实现零改动**：常量真值化后 reasons 自动只剩 `multiple_testing_unsupported`（F-11 已覆盖的四组合真值表不变）。
- `KNOWN_LIMITATIONS` 仍 **5 条**、顺序不变；`_WATERMARK_REASON_TEXT` 仍 2 键（`benchmark_unsupported` 在生产态不可达，保留以支持能力 False 的 monkeypatch 语义）。
- `SCHEMA_VERSION` / 其余 9 个顶层键逐字不变。

### 3.3 `core/analytics.py`（C-OA13-3）

```python
from core.benchmark import compute_active_metrics

class PerformanceAnalyzer:
    def __init__(self, risk_free_rate: float = DEFAULT_RISK_FREE_RATE):
        ...
        self.benchmark_returns: Optional[pd.Series] = None  # 新增属性，不改构造签名

    def set_benchmark_returns(self, returns: pd.Series) -> None:
        """注入基准日收益（可选；None = 现状路径）。"""
        self.benchmark_returns = returns

    def calculate_performance_metrics(self) -> dict[str, Any]:
        ...
        active_metrics: dict[str, float | int] = {}
        if self.benchmark_returns is not None:
            nav = pd.Series(total_values, index=pd.DatetimeIndex(dates))
            # Step 3 探针：引擎末日会出现同日第 2 条快照（9 条 / 8 个唯一日期）；
            # 保留最后一条（收盘结算值），否则重复索引在 concat 对齐时歧义
            nav = nav[~nav.index.duplicated(keep="last")]
            portfolio_returns = nav.pct_change().dropna()
            active_metrics = compute_active_metrics(portfolio_returns, self.benchmark_returns)

        return {
            ...现有键逐字不变...,
            **active_metrics,   # 仅注入时出现；无基准时键集不变（INV-OA13-3）
        }
```

> **Step 3 补充取证（E2，仓外 `%TEMP%\o_a13_1_step3_probe_*`，2026-12-15）**：同一 8 交易日引擎夹具实测 `snapshots=9`、`unique_dates=8`、末日 `2024-01-11` 重复；`daily_return` 序列 9 项（末项为同日盘中差）。因此组合侧必须先 `duplicated(keep="last")` 去重，再与基准（`trade_dates` 每日唯一）对齐。既有 `compute_metrics` 仍消费原始 9 点列表 → **绝对指标零变化**；相对指标按 7 个差分期计算，报告节显式写「对齐期数」，避免把两套年化窗口混读（R-OA13-9）。

- txt：在「风险调整收益指标」之后、「交易指标」之前，仅当 `metrics.get("benchmark_periods", 0) >= 2` 时写：

```
基准与超额指标
--------------------
基准累计收益率: {benchmark_total_return:.2%}
组合同期累计收益率: {portfolio_aligned_total_return:.2%}
超额收益（算术）: {excess_return_arithmetic:.2%}
超额收益（几何）: {excess_return_geometric:.2%}
年化主动收益: {active_return_annual:.2%}
跟踪误差（年化）: {tracking_error:.2%}
信息比率: {information_ratio:.3f}
对齐期数: {benchmark_periods}（剔除 {benchmark_excluded_periods} 期）
```

- CSV：同一位置插入「基准与超额指标」分组行（3 列结构不变）。
- 便捷函数：

```python
def generate_report(
    snapshots, trades_df, output_dir, *,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    benchmark_returns: pd.Series | None = None,
) -> dict[str, Any]:
    analyzer = PerformanceAnalyzer(risk_free_rate)
    analyzer.set_data(snapshots, trades_df)
    if benchmark_returns is not None:
        analyzer.set_benchmark_returns(benchmark_returns)
    return analyzer.generate_report(output_dir)
```

- `report_data` 仍 **4 键**（`metrics` 内部扩键，D-OA13-9）；水印/图表路径零改动。

### 3.4 `core/engine_v2.py`（C-OA13-4）

```python
from core.benchmark import (
    BENCHMARK_METHOD,
    BENCHMARK_UNIVERSE_MKTCAP,
    build_benchmark_returns,
    validate_benchmark_source,
)

# setup()：第 1 步 DataManager 之后（仅配置基准时才触达 mktcap；默认路径零 I/O）
if self.cfg.benchmark is not None:
    mktcap_available = (
        self.dm.mktcap is not None
        if self.cfg.benchmark == BENCHMARK_UNIVERSE_MKTCAP
        else False
    )
    validate_benchmark_source(self.cfg.benchmark, mktcap_available=mktcap_available)

# _generate_results()：generate_report 之前
benchmark_returns = None
if self.cfg.benchmark is not None:
    buyable = getattr(self.universe, "buyable", None)
    if buyable is None:
        raise RuntimeError("benchmark 需要 universe.buyable 掩码；注入的 universe 未提供")
    benchmark_returns = build_benchmark_returns(
        self.cfg.benchmark,
        self.dm.returns,
        buyable=buyable,
        mktcap=(
            self.dm.mktcap if self.cfg.benchmark == BENCHMARK_UNIVERSE_MKTCAP else None
        ),
    )

report_data = generate_report(
    snapshots, trades_df, output_dir,
    risk_free_rate=self.cfg.risk_free_rate,
    benchmark_returns=benchmark_returns,
)

# 声明与 additional_info 区块（generate_report 之后）
benchmark_metrics = report_data["metrics"]
benchmark_periods = int(benchmark_metrics.get("benchmark_periods", 0))
benchmark_applied = benchmark_periods >= 2

additional_info["validation_declaration"] = build_validation_declaration(
    ...,
    benchmark_configured=self.cfg.benchmark is not None,
    benchmark_applied=benchmark_applied,
)

if self.cfg.benchmark is not None:
    additional_info["benchmark"] = {
        "configured": True,
        "source": self.cfg.benchmark,
        "applied": benchmark_applied,
        "status": "applied" if benchmark_applied else "insufficient_overlap",
        "periods": benchmark_periods,
        "excluded_periods": int(benchmark_metrics.get("benchmark_excluded_periods", 0)),
        "method": dict(BENCHMARK_METHOD),
    }
```

- 默认路径（`benchmark=None`）：不触 `buyable` / `mktcap` / 基准函数，`additional_info` **不新增** `benchmark` 键 —— 未激活副作用为 0（ADR-0010 ③）。
- manifest `benchmark=self.cfg.benchmark` 保持原样（token 字符串落到 `input_fingerprint` 清单，不改变结构）。

### 3.5 数据流

```
cfg.benchmark (token)
   │
   ├─ None ──────────────────────────────► 现状路径（无 benchmark 键、无相对指标）
   │
   ├─ universe_equal_weight ─┐
   └─ universe_mktcap_weight ┴─► build_benchmark_returns(dm.returns, buyable, mktcap)
                                      │  pd.Series（trade_dates）
                                      ▼
                            generate_report(..., benchmark_returns=)
                                      │
                    PerformanceAnalyzer.calculate_performance_metrics
                                      │  compute_active_metrics（交集/剔除/不 ffill）
                                      ├─► report_data["metrics"]（新增相对指标键）
                                      ├─► performance_report.txt / performance_metrics.csv（新节）
                                      └─► engine_v2：
                                            ├─ validation_declaration.benchmark.comparable（per-run）
                                            └─ additional_info["benchmark"]（source/status/periods/method）
```

### 3.6 配置语义表

| `cfg.benchmark` | setup 行为 | 声明 `benchmark` | `metrics` 相对键 | `additional_info["benchmark"]` |
|---|---|---|---|---|
| `None`（默认） | 不校验、不计算 | `{configured: False, comparable: False}` | 不出现 | 不出现 |
| `universe_equal_weight` | 通过 | `{configured: True, comparable: applied}` | 出现（<2 期仅计数） | 出现 |
| `universe_mktcap_weight` | 需 `mktcap_file`，否则 ValueError | 同上 | 同上 | 出现 |
| 其他任意字符串 | **ValueError**（官方指数未实现） | 运行不成立 | — | — |

> **旁路声明**：`core/config_v2.py` 的 `benchmark: Optional[str]` 属 Pydantic 影子配置，**生产代码零引用**（仅 `tests/test_config_v2.py` 使用，见该模块 docstring）；本批不接线、不校验，避免双配置面语义冲突。

---

## 4. 不变量（INV-OA13-1..11）

| ID | 不变量 | 核验方式 |
|---|---|---|
| **INV-OA13-1** | `validation_declaration` 恰 10 键、`schema_version=="1.0"`、`len(known_limitations)==5`、`benchmark` 恰 2 键 | 除 L109 一例按 D-OA13-7 语义更新外，`test_validation_declaration` 其余原样通过 |
| **INV-OA13-2** | `METRICS_METHOD` 恰 6 键逐字不变；`report_data` 顶层恰 4 键 | `test_validation_declaration` L63-70；`test_a13` T-07 |
| **INV-OA13-3** | `benchmark=None` 时 `metrics` 键集/数值不变；txt/CSV 除水印原因文案外逐字不变；`additional_info` 无 `benchmark` 键 | 新旧输出对比 + T-OA13-6 |
| **INV-OA13-4** | 有基准时 `benchmark_periods + benchmark_excluded_periods == len(去重后的组合收益序列)`（对齐守恒） | T-OA13-4 手算用例 |
| **INV-OA13-5** | `comparable == BENCHMARK_SUPPORTED and benchmark_applied`；`benchmark_applied == (benchmark_periods >= 2)` | T-OA13-5/6/9 |
| **INV-OA13-6** | 水印 reasons 由能力常量派生：默认仅 `multiple_testing_unsupported`；双能力 True → 无；单缺 → 需 | T-A13-02/03 原样 + T-OA13-6 |
| **INV-OA13-7** | 基准计算只读：`dm.returns` / `universe.buyable` / `mktcap` 不被原地修改（`where`/`div` 均返回新对象） | T-OA13-1/2 输入快照对比 |
| **INV-OA13-8** | 可复现：无时间戳/随机源；同输入两次运行相对指标逐值相等 | T-OA13-4 重复调用 |
| **INV-OA13-9** | golden 16 个 JSON 零重录（默认配置无 benchmark → 指标键集不变） | Step 9 全量 golden + RESEARCH P04 |
| **INV-OA13-10** | `create_benchmark_from_universe` 的既有行为与 2 例测试不变（新模块只调用、不改签名） | `tests/test_attribution.py` L253/L270 原样 |
| **INV-OA13-11** | 组合侧同日重复快照只保留最后一条（keep last），不重复计期；绝对指标仍消费原始快照列表 | T-OA13-12 |

---

## 5. 测试设计

### 5.1 新建 `tests/test_o_a13_1_benchmark_link.py`（12 例；Step 10 追加 T-OA13-13 = 13 例）

| ID | 用例 | 断言要点 |
|---|---|---|
| **T-OA13-1** | 等权基准（含 mask 缺失） | 已知 3×3 收益矩阵 + 首日 C 不可买 → 逐行均值手算一致；与 `create_benchmark_from_universe(returns.where(buyable))` 逐值相等（复用锁） |
| **T-OA13-2** | 市值加权 + NaN 重归一 | A/B 市值 100/300 → 0.25/0.75；B 收益缺失当日权重归一为 A=1.0；结果与手算一致；输入 `returns/mktcap` 未被修改 |
| **T-OA13-3** | 源校验 | `None` 通过；两 token 通过；`"000300.SH"` → `ValueError`（含「官方指数」）；`universe_mktcap_weight` + `mktcap_available=False` → `ValueError` |
| **T-OA13-4** | 主动指标手算 | 5 期已知序列：`tracking_error == std(active,ddof=1)*sqrt(252)`、`information_ratio == mean*252/TE`、算术/几何超额与手算一致；重复调用逐值相等；`periods+excluded == len(portfolio_returns)` |
| **T-OA13-5** | 引擎集成（等权） | `benchmark="universe_equal_weight"`：`additional_info["benchmark"]["applied"] is True`、`periods>=2`、`status=="applied"`；声明 `{"configured": True, "comparable": True}`；`performance_metrics` 含相对键 |
| **T-OA13-6** | 引擎无基准 | 不配置：`additional_info` 无 `benchmark` 键；声明 `{"configured": False, "comparable": False}`；`performance_metrics` 无 `benchmark_total_return`；水印 reasons == `["multiple_testing_unsupported"]` |
| **T-OA13-7** | 报告双路径 | 有基准：txt 含「基准与超额指标」「跟踪误差（年化）」「信息比率」，CSV 含同名行；无基准：两节均不出现，水印行仍在 |
| **T-OA13-8** | 契约锁 | 声明 10 键/5 条 limitation；`set(METRICS_METHOD)` 6 键；`set(report_data)` 4 键；`inspect.signature(generate_report)` 参数列表含 `benchmark_returns`；`PerformanceAnalyzer.generate_report` 仍 `["self","output_dir"]` |
| **T-OA13-9** | 对齐不足（analytics + 引擎双路径，Step 4 P3-2 落回） | analytics 层：基准仅 1 期与组合重叠 → `benchmark_periods==1`、无 `benchmark_total_return`。引擎层：① 注入仅 1 日可买的 universe → `additional_info["benchmark"]["status"]=="insufficient_overlap"`、声明 `comparable False`；② 注入无 `buyable` 的 universe → `RuntimeError` |
| **T-OA13-10** | 公式对拍（OS-1/OS-2 口径） | 以 empyrical 0.1.10 函数体公式复算：`TE == std(ddof=1)*sqrt(252)`、`IR == mean(active)*252/TE`；**显式注明非运行时库调用**（empyrical/ffn 未安装，见 §10） |
| **T-OA13-11** | setup 拒绝 | 引擎 `benchmark="000300.SH"` → `ValueError`；`universe_mktcap_weight` + 无 `mktcap_file` → `ValueError`（均在 `setup()` 阶段） |
| **T-OA13-12** | 同日重复快照去重 | 构造 9 条快照 / 8 个唯一日期（末日重复）→ 相对指标按 7 期计；`benchmark_periods+excluded==7`；绝对 `n_periods` 仍为 9（去重只作用于相对路径） |
| **T-OA13-13** | **Step 10 追加**（P2-2 落回）退化 TE | 三态：① `portfolio == benchmark` → `tracking_error == 0.0` 且 `information_ratio == 0.0`；② 恒定主动收益（`benchmark + 0.1`）→ `tracking_error <= IR_TE_EPSILON` 且 `information_ratio == 0.0`（拦截 1e16 量级放大）；③ 非退化序列 → IR 仍 `== mean(active)*252/TE` |

### 5.2 既有测试更新（4 处，均为语义跟随，不删断言）

| 文件 / 用例 | 现状 | 更新后 |
|---|---|---|
| `test_a13_research_watermark.py::test_t_a13_01_default_watermark_structure` | reasons 2 项 | reasons == `["multiple_testing_unsupported"]`；`len(reasons_text)==1`；交叉锁循环保留 |
| `test_a13_research_watermark.py::test_t_a13_10_..._signature_stable` | 参数列表 4 项 | 参数列表 5 项（含 `benchmark_returns`）；`PerformanceAnalyzer.generate_report` 断言不变 |
| `test_validation_declaration.py::test_rf_and_benchmark_passed_through` | `benchmark="000300.SH"` → `{True, False}` | `benchmark="universe_equal_weight"` → `{True, True}`；docstring 改为「配置代理基准 → per-run 可比」 |
| `test_validation_declaration.py::test_capability_flags_are_false` | docstring「未实现的能力一律 false」 | **仅改 docstring** 为「PIT / 多重检验未实现；基准能力见 benchmark 声明」；断言零改动 |

**预注册红态（F5）**：S1 只落新测试文件 → **collection error**（模块不存在时为 `ModuleNotFoundError: No module named 'core.benchmark'`，属 ImportError 族；1 error / 0 collected；**Step 6 P3-1 订正**，原文写 `ImportError: cannot import name ...`）；S2 落 `core/benchmark.py` 后 T-1/2/3/4/10 转绿；S3 落 validation/analytics/engine 后 T-5/6/7/8/9/11/12 转绿。既有 A-13 两例在 S2 前保持旧断言（先红后改）。

---

## 6. 契约锁处置（7 处）

| # | 锁 | 位置 | 本批处置 | 是否弱化 |
|---|---|---|---|---|
| 1 | `len(known_limitations)==5` | `test_validation_declaration.py` L59 | **保持**（只改文案） | 否 |
| 2 | `len(known_limitations)==5` | `test_a13_research_watermark.py` L178 | **保持** | 否 |
| 3 | 无基准时 `comparable is False` | `test_validation_declaration.py` L81 | **保持**（per-run 派生在该输入下仍 False） | 否 |
| 4 | `benchmark="000300.SH"` → `{"configured": True, "comparable": False}` | `test_validation_declaration.py` L116 | **更新**：token 改为 `universe_equal_weight`、期望 `comparable True`；非法 token 抛错由 T-OA13-11 覆盖 | **语义强化**（配置即承诺计算；不再「配置了也不算」） |
| 5 | `set(METRICS_METHOD)=={6 键}` | `test_validation_declaration.py` L63-70 | **保持**（新口径落 `BENCHMARK_METHOD`） | 否。注（Step 8 S8-3）：测试经 `additional_info["metrics_method"]` 断言（engine_v2 L2389-2390 以 `{**METRICS_METHOD, ...}` 展开），测试体内 `method` 为其别名 |
| 6 | `set(report_data)=={metrics, charts, reports, research_watermark}` | `test_a13_research_watermark.py` L167 | **保持**（相对指标并入 `metrics`） | 否 |
| 7 | `generate_report` 参数列表 4 项 | `test_a13_research_watermark.py` L202-206 | **更新**为 5 项（加法式可选关键字） | **显式解除**（D-OA13-10，批次目标；非删除断言） |

---

## 7. 风险与回退

| ID | 风险 | 缓解 / 回退 |
|---|---|---|
| **R-OA13-1** | `benchmark="000300.SH"` 从静默登记变为报错 | CHANGELOG + CODE_WIKI 给迁移示例（改 `universe_equal_weight`）；回退 = 放宽为「声明不支持」（代价：静默面回归） |
| **R-OA13-2** | 对齐剔除导致样本变小、指标与组合指标区间不一致 | 暴露 `periods`/`excluded_periods` + 报告显示「对齐期数」；T-OA13-4/9 覆盖 |
| **R-OA13-3** | 代理基准被误读为官方指数 | `KNOWN_LIMITATIONS` 文案 + 报告节标题「基准（universe 代理）」+ `additional_info.benchmark.source`；K-2 已披露结构性偏离 |
| **R-OA13-4** | `generate_report` 签名扩展影响外部调用 | 仅加法式关键字（默认 None）；T-A13-10 更新为显式新锁；回退 = 引擎改走 `PerformanceAnalyzer` 直连（库调用方失去能力） |
| **R-OA13-5** | 注入 universe 无 `buyable` 时崩溃 | 仅在配置基准时 `RuntimeError`，默认路径零影响；T-OA13-11 覆盖未支持 token / 缺 mktcap；T-OA13-9 覆盖注入替身缺 `buyable` → `RuntimeError` 与 `insufficient_overlap` 引擎分支（Step 4 P3-2 落回，不再属「测试替身责任」豁免） |
| **R-OA13-6** | TE=0 / 几何分母极端 | TE=0 → IR 0.0（与 `sharpe_ratio` 同约定）；几何分母由日收益边界保证 >0，不加防御分支。**Step 10 P2-2 落回**：判据改为 `TE <= IR_TE_EPSILON(1e-12) → 0.0`（浮点近零拦截），新增 T-OA13-13 绑定。**阈值量纲披露（第二轮复验 P3 落回）**：1e-12 是**年化 TE 绝对值**（等效日 std ≈ 6.3e-14；对实测 float64 噪声 5.2e-16 / 2.8e-17 约 3 个数量级余量）；误判方向有二——① 真实但极小的主动收益波动（年化 TE < 1e-12）会被静默记为 IR 0.0；② TE 略高于阈值时 IR 仍可放大（如 active 恒 0.1、日 std ≈ 6.9e-14 → IR ≈ 2.3e13）。改相对容差与 O-OA13-5（`sharpe_ratio` 同族问题）一并另立批次 |
| **R-OA13-7** | 性能：日×股矩阵逐行计算 | 仅在 run 结束后一次、不入日循环；输入规模与 `dm.returns` 同阶 |
| **R-OA13-8** | golden 意外受影响 | 默认配置无 benchmark → 键集/数值不变；Step 9 全量 golden 作为门禁；回退 = 撤销 C-OA13-3 注入（保留结构化字段） |
| **R-OA13-9** | 绝对指标与相对指标年化窗口不同（原始 9 快照点 vs 去重后 7 个差分期）被误读为矛盾 | 报告节显式写「对齐期数 / 剔除期数」；`BENCHMARK_METHOD["alignment"]` 声明口径；T-OA13-12 锁死计数；不回改 `compute_metrics`（会动 golden） |

---

## 8. U/O 收口

| ID | 裁决 |
|---|---|
| **U-OA13-1** | **已裁决（D-OA13-1）**：(a) universe 等权/加权落地；(b) 官方指数仅注册表 seam，不实现 |
| **U-OA13-2** | **已裁决（D-OA13-4）**：日期交集 + 双侧 NaN 剔除 + 计数 + 不 ffill；<2 期 → `insufficient_overlap` |
| **U-OA13-3** | **已裁决（D-OA13-5）**：算术差 + 几何链接并列 |
| **U-OA13-4** | **已裁决（D-OA13-7，修订倾向）**：常量 `True` + per-run `comparable`；原倾向 (b)「常量保持 False」与批次「真值化」冲突，显式修订（见 §9） |
| **U-OA13-5** | **已裁决（D-OA13-8）**：5 条不变、只改文案；依赖 U-OA13-1(a) 已满足；`_WATERMARK_REASON_TEXT` 交叉锁仍成立 |
| **U-OA13-6** | **已裁决（D-OA13-13）**：V3 不纳入 |
| **U-OA13-7** | **已裁决（D-OA13-6）**：TE/IR 本批实现（解锁 P-046d 前置，不实现 P-046d 本身） |
| **O-OA13-1** | 新登记：图表叠加基准曲线（展示层，非本批） |
| **O-OA13-2** | 新登记：官方指数 pkl 数据接入与 token（需数据采购/格式定义） |
| **O-OA13-3** | 新登记：自定义固定权重基准（需新配置字段与校验面） |
| **O-OA13-4** | 新登记：per-run「无基准」水印原因（若未来要求水印覆盖单次缺席） |

---

## 9. 与 RESEARCH 对照（防归因扭曲）

| RESEARCH 结论 / 倾向 | DESIGN 落点 | 一致性 |
|---|---|---|
| K-1 同期并列披露 | txt 同时写 `benchmark_total_return` 与 `portfolio_aligned_total_return`；metrics 同窗口 | ✅ |
| K-2 代理与官方指数结构性偏离 | `KNOWN_LIMITATIONS` 文案 + 报告/`source` 明确「universe 代理」；不声称官方指数 | ✅ |
| K-3 IR = 平均主动收益 / 主动收益标准差（逐期） | D-OA13-5/6 + `compute_active_metrics` | ✅ |
| K-4 无基准须显式声明不可比 | `comparable` per-run；无基准 `{configured: False, comparable: False}` | ✅ |
| U-OA13-1 倾向 (a)+(b) | D-OA13-1：proxy + 注册表 seam（不实现） | ✅ |
| U-OA13-2 倾向 (b) 显式缺失标记 | D-OA13-4：剔除 + 计数（强化为可审计形态） | ✅ |
| U-OA13-3 倾向 (c) | D-OA13-5 | ✅ |
| U-OA13-4 倾向 (b)「常量保持 False」 | **修订为 hybrid**：常量 True + per-run `applied`；理由 = 批次范围「`BENCHMARK_SUPPORTED` 真值化 / 水印 reasons 减项」与 (b) 互斥 | ✅（显式修订，未伪装一致） |
| U-OA13-5 倾向 (b) 5 条改文案 | D-OA13-8 | ✅ |
| U-OA13-6 不纳入 V3 | D-OA13-13 | ✅ |
| U-OA13-7 倾向 (a) | D-OA13-6 | ✅ |
| RESEARCH §8 Adopt 拒绝 / Adapter 采纳 / Fork 不必要 / Build 采纳 | D-OA13-12 + §10（Adapter 诚实降级为公式级） | ✅ |
| G-OA13-1 无基准数据源 | universe 代理闭合；官方指数仍未闭合 → O-OA13-2 | **部分闭合（显式）** |
| G-OA13-2 `create_benchmark_from_universe` 零接线 | 等权分支复用该函数 | ✅ |
| G-OA13-3 无超额/TE/IR | C-OA13-1 | ✅ |
| G-OA13-4 `comparable` 恒 False | per-run 派生 | ✅ |
| G-OA13-5 条数锁 | D-OA13-8 | ✅ |
| G-OA13-6 无对齐语义 | D-OA13-4 | ✅ |
| G-OA13-7 报告无基准列 | C-OA13-3 txt/CSV 新节 | ✅（图表除外 → O-OA13-1） |
| G-OA13-8 水印 reasons 减项 | 常量真值化自动闭合 | ✅ |
| PROGRESS L210 原登记「指数 pkl 加载」 | 本批按用户裁决只做 universe 代理 + 接口预留；指数加载登记 O-OA13-2 | **范围收窄（显式）** |

**归因扭曲单列（自检）**：① 不把「universe 代理」表述为「指数基准」；② 不把「公式级对拍」表述为「与 empyrical/ffn 运行时对拍」；③ 不把 `BENCHMARK_SUPPORTED=True` 表述为「官方指数能力已具备」；④ 不把 U-OA13-4 的修订写成「与研究一致」；⑤ P-046d 仅「前置解锁」，不声称换手 L1/TE 已完成。

---

## 10. 外部复用决策（Step 5 §11 预注册）

| 候选 | 决策陈述行 | 源码级锚点 | 集成与回退 | 验证锚点 |
|---|---|---|---|---|
| **Adopt** empyrical / ffn | `决策: 拒绝 Adopt` | — | 不新增生产依赖 | RESEARCH §8：末版 0.5.5（2020-10-13），约 6 年无发布 |
| **Adapter** 口径对拍 | `决策: Adapter（公式级）` | OS-1 `information_ratio(returns, factor_returns)`（0.1.10 sdist）；OS-2 `calc_information_ratio(returns, benchmark_returns)`（0.3.6/1.4.1 sdist） | tests 内以函数体公式复算（T-OA13-10）；**empyrical/ffn 未安装**（实测 `find_spec=None`），运行时对拍归 `scripts/external_benchmark/` 后续环境，不阻塞本批 | T-OA13-10 + RESEARCH §4.3 |
| **Fork** 其实现 | `决策: 不 Fork` | — | — | 公式公开（AC-1/AC-2），Fork 引入许可证/维护负担 |
| **Build** 自建 | `决策: Build` | 本仓 `core/metrics.py` 单真值源先例 | `core/benchmark.py` 3 函数；等权复用 `create_benchmark_from_universe` | T-OA13-1..4 |

> **诚实边界**：Adapter 本次**没有**运行时库调用；T-OA13-10 只验证「我们的公式与 OS-1/OS-2 函数体逐字一致」，不得在 IMPL/CHECKLIST/CHANGELOG 写成「已与 empyrical/ffn 对拍通过」。

---

## 11. Step 4 复审记录（2026-12-15，独立 agent 只读 + 反方角色）

- **判定**：**PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3；P3 全部落回后放行 Step 5）。复审 agent 与作者异构、全程只读、仓内零写入。
- **现场核实**：HEAD `d88646a`；porcelain 恰为 RESEARCH + DESIGN 两个未跟踪文档。✅
- **必核清单读数**：
  - **A. 契约锁 7 处**：逐处读原文全部对上（test_validation_declaration L59/L63-70/L81/L116；test_a13 L101/L167/L178/L202-206）。反向扫雷（tests/ 全目录 `000300|benchmark|comparable|reasons|performance_report.txt|performance_metrics.csv`）**未发现 §5.2 四处之外会红的既有断言**（其余命中属 thread-resilience/sizing/lifecycle 等无关子系统；golden p047 `reasons:{}` 无关）。✅
  - **B. 接口可实现性**：validation.py 与 §3.2 兼容（monkeypatch 调用时读模块属性语义保住）；attribution 仅 numpy/pandas/logging 无 core 回边 → 无环；analytics dates/total_values 可得、便捷函数一致；`build_validation_declaration` 全仓仅 engine L2378 + 3 测试调用 → 新增关键字零破坏；engine sizing 先例 L277-282、dm 段 L314-331、`_generate_results` L2326→L2378 顺序支持 `benchmark_applied` 从 `report_data["metrics"]` 读取；data.py mktcap 懒加载 None 语义、returns 首行 NaN。✅
  - **C. E2 探针**（`%TEMP%\o_a13_1_step4_probe`）：P-A 独立复现 **9 快照 / 8 唯一日期 / 2024-01-11×2**；P-D `buyable (8,4) bool` 与 `returns (8,4) float64` 轴 equals=True、首行全 NaN、mktcap=None；P-C empyrical/ffn `find_spec=None`、.venv-vbt 仅 vectorbt。✅
  - **D. 机械计数**：D=14 / INV=11 / T=12 / R=9 / U=7+O=4 / C=10 逐一数行吻合；C-OA13-6「12 例」= §5.1「12 例」；S1/S2/S3 红态划分（5+7=12 用例）无遗漏；§3.3（9/8/7）= T-OA13-12 = R-OA13-9 自洽。✅（**Step 10 注**：追加 T-OA13-13 后 T=13、§5.1 为 13 行；Step 4 时点计数不变）
  - **E. RESEARCH 对照**：见归因扭曲扫描。✅
- **反方裁决表（5 条全部维持）**：

| ID | 裁决 | 理由（一句） |
|---|---|---|
| D-OA13-2 | **维持** | 全仓 `benchmark="…"` 字面量仅 tests L111 一处、配置样例零命中（实测），爆炸半径 1 测试 + CHANGELOG；静默降级违反 O-A06 纪律 |
| D-OA13-4 | **维持** | 重复快照第二条为强平结算值（tv 1006104.2 < 日终 1008372.47），代码顺序（run 内两次 update_market_values 调用点）确定性保证 keep="last" 取日终结算值；重复仅末交易日、仅剩持仓时出现 |
| D-OA13-7 | **维持** | RESEARCH §1 批次范围本身含「`BENCHMARK_SUPPORTED` 真值化」，原倾向 (b) 与范围互斥；per-run comparable 保留 K-4 |
| D-OA13-10 | **维持** | 加法式关键字默认 None；全仓 6 调用点（engine L2326、test_a13×4、examples 走 analyzer 方法）逐点核兼容；A-13 锁解除显式登记 |
| D-OA13-12 | **维持** | attribution 无回边 + 等权复用单源；empyrical/ffn `find_spec=None` 实测 → 公式级对拍为唯一诚实选项 |

- **归因扭曲扫描（逐面，零伪装一致发现）**：① §9 K-1..K-4 对照 RESEARCH §5 原文一致；② U-OA13-4 修订在三处（D-OA13-7 / §8 / §9）显式标注且理由成立（RESEARCH §1 范围行与 §7 倾向自相矛盾，修订消解矛盾）；③ U-OA13-2「剔除+计数」标注为强化非一致；④ §10 Adapter 诚实降级「公式级」且明令禁写「已对拍通过」；⑤ G-OA13-1「部分闭合」显式；⑥ PROGRESS L210 原文确为「指数 pkl 加载 + 日期对齐 + 超额收益率」，「范围收窄」标注属实；⑦ 全文无把 universe 代理表述为官方指数之处。
- **发现与落回（3 条 P3 全收口）**：

| 编号 | 级别 | 发现 | 落回 |
|---|---|---|---|
| **P3-1** | P3 | D-OA13-3「可买」口径未披露模式依赖：`next_day_tradable_mode=oracle` 下 `universe.buyable` 含次日可交易语义（universe_filter_clean.py L494-495），默认 `ignored` 仅当日口径；基准成分集随该配置漂移而 DESIGN 未披露 | D-OA13-3 决策格 + §3.1 `build_benchmark_returns` docstring 已补披露（本函数不做口径改写，与掩码原样一致） |
| **P3-2** | P3 | `insufficient_overlap` 引擎分支（status + configured=True/comparable=False 契约行 §3.6）与「注入 universe 缺 buyable → RuntimeError」分支均无测试承载（T-9 仅 analytics 层） | T-OA13-9 扩为 analytics + 引擎双路径断言；R-OA13-5 缓解改指 T-OA13-9（撤销「测试替身责任」豁免表述） |
| **P3-3** | P3 | `compute_active_metrics` 返回注解 `dict[str, float]` 与运行时 int 计数键不一致（mypy 数值塔可过，属精度问题） | 注解改 `dict[str, float \| int]`（签名 + result 局部变量两处） |

- **复审诚实边界（复审员自报）**：读码覆盖 DESIGN/RESEARCH 全文、validation/test 两文件全文、analytics L325-512、attribution L1-30/L410-440、engine L265-340/L745-815/L885-915/L982-1000/L1020-1170/L2300-2500、tracker L375-412、universe_filter L235-252/L431-505/L608-632、data L172-199/L475-504、metrics/config/config_v2 关键段、PROGRESS L203-217、_golden_cases L125-155（`_metrics_block_v2` 固定键子集 → F-13 复核成立）；探针 P-A/P-C/P-D 三项。**未覆盖**：未跑 pytest；未重放 Step 3 全部 7 探针；empyrical 0.1.10 sdist 公式沿用 RESEARCH 已复审锚点未重新解包；analytics L1-60 未逐行读。
