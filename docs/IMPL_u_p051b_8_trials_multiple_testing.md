# IMPL — U-P051b-8：trials 登记 + 多重检验校正（Step 5）

> **批次**：U-P051b-8（观察项承接；P-051b 关闭时登记的「trial 登记归属 = 独立批次」）
> **日期**：2026-12-15
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 5 定稿 C-1..C-9 / S0-S4 / 接口签名 + 回退点 / T-R1..T-R8 / G1-G9 / 低效排除表 10 行；Step 6 独立 agent 只读复审 **PASS-WITH-COMMENTS**（**0 阻断 / 1 P1 / 1 P2 / 4 P3**，全落回 §12）→ 放行 Step 7。**Step 6 关键修订**：C-9 由「零改动」改为「+1 处签名锁」（P1-1，破锁面 3→4）、C-5 增 `trials` dict 反序列化分支（P2-2）、偏差编号改 **DV-1..DV-3**（P3-5）、新增 §13 DESIGN→IMPL 落点映射。实测 `core/trials.py` 尚不存在、`lint-imports` 3 kept、collect **1943**。**Step 10 收口**：C-1..C-9 全部落地并验收（实测 numstat 合计 **224/38** + 新增 `core/trials.py` 282 行 / 新测试 594 行 16 例）；新增 DV-10（`trial_sharpe_ratio_std` 必填 fail-fast）/ DV-11（T-14 读回断言）/ DV-12（§9.2 三条披露加固），S4 门禁全达标，feat `d350cd7` → CI run `49507814274` 六 job 全绿。
> **上游**：[RESEARCH](RESEARCH_u_p051b_8_trials_multiple_testing.md)（Step 1-2 完成）/ [DESIGN](DESIGN_u_p051b_8_trials_multiple_testing.md)（Step 3-4 完成；Step 4 复审 **PASS-WITH-COMMENTS** 0 阻断 / 4 P1 / 6 P2 / 5 P3 全落回，§12）
> **下游**：[CHECKLIST](CHECKLIST_u_p051b_8_trials_multiple_testing.md)（Step 7-10）
> **基线**：`5cbb11d`；collect **1943** / 全量 **1942 passed + 1 skipped** / mypy **171 files 0** / black **369** / lint **3 kept** / lock exit 0 / coverage **90.41%** / golden **25**
> **契约**：SPEC_PROCESS L135（每个接口写 **签名 + 回退点**；**低效排除表非空**）｜L136（Step 6 版本存在性核验）｜F5 红→绿两读数见 §2

---

## 1. 改动清单（C-1..C-9）

| ID | 文件 | 改动 | 类型 / 行数预估 |
|---|---|---|---|
| **C-1** | `core/trials.py` | **新建**：常量 + `TRIALS_METHOD` + `TrialsContext` / `TrialsResult` + 6 个函数（`snapshot_returns` / `per_period_sharpe` / `expected_max_sharpe_ratio` / `probabilistic_sharpe_ratio` / `deflated_sharpe_ratio` / `evaluate_trials`） | 新增约 **+170** |
| **C-2** | `core/validation.py` | `MULTIPLE_TESTING_SUPPORTED=True`（语义=能力具备）；限制文案改写（仍 5 条）；声明 `multiple_testing` 2→6 键 + `multiple_testing_result` 入参；`requires_research_watermark` / `build_research_watermark` 增 `multiple_testing_applied` 关键字 | 修改约 **+30/−8** |
| **C-3** | `core/analytics.py` | `set_trials_context`；基准分支改用 `snapshot_returns`（行为不变）；txt / CSV「多重检验」条件节；便捷 `generate_report` 增 `trials_context` 关键字 | 修改约 **+45/−4** |
| **C-4** | `core/engine_v2.py` | import 4 符号；`_resolve_trials_result`；`generate_report` 调用补传 `trials_context`；`additional_info["trials"]`；声明与水印传 `multiple_testing_applied`；`setup()` 校验 | 修改约 **+45/−3** |
| **C-5** | `core/config.py` | `trials: "TrialsContext | None" = None`（`TYPE_CHECKING` 导入，零运行期循环） | 修改 **+3** |
| **C-6** | `tests/test_u_p051b_8_trials_multiple_testing.py` | **新建 16 例**（T-1..T-16，§5） | 新增约 **+380** |
| **C-7** | `tests/test_validation_declaration.py` | L3 断言更新为 6 键默认形态 | 修改 **1 处** |
| **C-8** | `tests/test_a13_research_watermark.py` | L6 改 8 行真值表（含 `(T,T,T)` 精确形态）；L10 签名 5→6 参数 | 修改约 **+30/−12** |
| **C-9** | `tests/test_o_a13_1_benchmark_link.py` | **+1 处**：`L278-285` 的第二处 `generate_report` 5 参数锁 → 追加 `trials_context`（Step 6 复审 P1-1 订正；该文件**不是零改动**） | 修改 **1 处** |

> 行数口径：Step 9 落码后以 `git diff --numstat` 订正（沿用 O-A13-1 Step 10 P3-2 教训）。

---

## 2. 任务拆解（S0-S4，TDD 顺序）

| 阶段 | 动作 | 目标读数 |
|---|---|---|
| **S0** | 基线复核：`git log -1` / `git status --porcelain` / collect | HEAD `5cbb11d`；工作树仅 **2 个未跟踪文档**（RESEARCH / DESIGN）+ 零源码改动；collect **1943** |
| **S1** | **仅落 C-6**（新测试文件） | **collection error**（`ModuleNotFoundError: No module named 'core.trials'`；1 error / 0 collected；16 例 0 执行） |
| **S2** | 仅落 **C-1**（`core/trials.py`） | 纯函数用例绿（T-1..T-7 + T-16）；**T-8..T-15 红**（validation / analytics / engine 未接线） |
| **S3a** | 落 **C-2 → C-5** | 新文件 **16 passed**；同时 **L3 / L6 / L10 三处契约锁按设计翻红**（预期） |
| **S3b** | 落 **C-7 / C-8 / C-9** | `test_validation_declaration` **4 passed**；`test_a13_research_watermark` **10 passed**；`test_o_a13_1_benchmark_link` **13 passed** |
| **S3c** | 锁定版 black 归一化：`uv tool run --from black==26.5.1 black core/trials.py core/validation.py core/analytics.py core/engine_v2.py core/config.py tests/test_u_p051b_8_trials_multiple_testing.py tests/test_validation_declaration.py tests/test_a13_research_watermark.py` | 纯格式化；归一化后 `black --check .` **371 unchanged** |
| **S4** | 门禁 G1-G9 + 回归 T-R1..T-R8 | 见 §7；全绿且 golden 零 diff |

> S1 红态必须在任何 C-1..C-5 落码前执行并留存原始输出（落码后基线变化不可重放）。
> S3a 的三处红是**契约锁按设计翻转**，不是缺陷；S3b 落码后必须复跑确认。

---

## 3. 实施规格（逐项：签名 + 关键实现 + 回退点）

### C-1 `core/trials.py`（新建）

```python
"""试验登记与多重检验校正（U-P051b-8）。

纯函数核：无 I/O、无全局写、无随机源。全部量为 **per-period（非年化）**，
与 ``core.metrics`` 的年化口径**不同**（见 ``TRIALS_METHOD``）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew

from core.metrics import ANNUALIZATION_DAYS

EULER_MASCHERONI = 0.5772156649015329
MIN_PSR_OBSERVATIONS = 3
_EULER_E = float(np.e)

TRIALS_METHOD: dict[str, str] = {
    "snapshot_returns": "nav(date, keep='last').pct_change().dropna()",
    "per_period_risk_free_rate": "risk_free_rate_annual / annualization_days",
    "per_period_sharpe": "mean(r - rf_p) / std(r, ddof=1)  # 非 METRICS_METHOD.sharpe_ratio",
    "trial_sharpe_ratio_std": "总体标准差 ddof=0（试验集合为穷举）；SR0 对该口径敏感",
    "expected_max_sharpe_ratio": (
        "mu + sigma*[(1-gamma)*Zinv(1-1/N) + gamma*Zinv(1-1/(N*e))]; "
        "N==1 or sigma==0 -> mu（守卫先于求值：Zinv(0) = -inf）"
    ),
    "probabilistic_sharpe_ratio": (
        "Z[(sr - sr_benchmark)*sqrt(T-1)/sqrt(1 - g3*sr + (g4-1)/4*sr^2)]; "
        "g3=skew(bias=False), g4=Pearson kurtosis(fisher=False, bias=False, 正态=3); "
        "T<3 or 无离散 or 方差调整<=0 -> NaN"
    ),
    "deflated_sharpe_ratio": "PSR(SR0)，SR0 = expected_max_sharpe_ratio(N, sigma, mu=0.0)",
    "n_trials": "有效试验数（调用方提供；本模块不再清洗数组）",
    "n_attempts": "审计次数（含失败）；n_trials <= n_attempts",
}


@dataclass(frozen=True)
class TrialsContext:
    search_id: str
    n_attempts: int
    n_trials: int
    trial_sharpe_ratio_mean: float   # per-period；仅报告展示，**不参与 SR0**（DSR 约定 mu≡0）
    trial_sharpe_ratio_std: float    # per-period、ddof=0
    annualization_days: int = ANNUALIZATION_DAYS


@dataclass(frozen=True)
class TrialsResult:
    search_id: str | None
    n_attempts: int | None
    n_trials: int | None
    sr0: float | None
    dsr: float | None
    method: str | None   # "dsr" | "none_single_trial" | "insufficient_trials" | "no_dispersion" | None
    corrected: bool


def snapshot_returns(snapshots: Sequence["SnapshotLike"]) -> pd.Series:
    """组合日收益（唯一口径）：按 ``date`` 建 Series → 唯一日期 ``keep="last"`` → ``pct_change().dropna()``。

    ``SnapshotLike`` 为 ``Protocol``（Step 6 复审 P3-6：原写 ``Sequence[object]`` 过弱），
    仅要求两个字段：``date``（可转 ``DatetimeIndex``）与 ``total_value``（float）。

    **回退点**：若该函数行为与原分支不一致，回退为保留原分支并在本模块另建副本（须同步 T-R6）。
    """


def per_period_sharpe(returns: Sequence[float] | np.ndarray, *,
                      risk_free_rate_per_period: float) -> float:
    """``mean(r - rf_p) / std(r, ddof=1)``；非有限值剔除后样本 < 2 或零方差 → ``NaN``。"""


def expected_max_sharpe_ratio(n_trials: float, trial_sharpe_ratio_std: float,
                              trial_sharpe_ratio_mean: float = 0.0) -> float:
    """期望最大 Sharpe（SR0）。

    Raises:
        ValueError: ``n_trials < 1`` 或非有限；``trial_sharpe_ratio_std < 0`` 或非有限；
            ``trial_sharpe_ratio_mean`` 非有限。
    """


def probabilistic_sharpe_ratio(returns: Sequence[float] | np.ndarray, *,
                               benchmark_sharpe_ratio: float = 0.0,
                               risk_free_rate: float = 0.0) -> float:
    """PSR（per-period；``risk_free_rate`` 为**每期**无风险利率）。不满足条件 → ``NaN``（不抛）。"""


def deflated_sharpe_ratio(returns: Sequence[float] | np.ndarray, *,
                          n_trials: float, trial_sharpe_ratio_std: float,
                          risk_free_rate: float = 0.0) -> float:
    """``PSR(SR0)``，``SR0`` 恒用 ``trial_sharpe_ratio_mean=0.0``（A3 调用约定）。"""


def evaluate_trials(returns: Sequence[float] | np.ndarray,
                    context: TrialsContext | None, *,
                    risk_free_rate_annual: float) -> TrialsResult:
    """按 DESIGN §3.1 七行判定表产出 ``TrialsResult``（fail-safe：默认与异常一律 ``corrected=False``）。"""
```

**关键实现要点**：

```python
# expected_max_sharpe_ratio —— 守卫必须先于公式求值（Step 4 探针：无守卫 N=1 σ=0.5 → -inf）
n = float(n_trials); sigma = float(trial_sharpe_ratio_std); mu = float(trial_sharpe_ratio_mean)
if not np.isfinite(n) or n < 1: raise ValueError(...)
if not np.isfinite(sigma) or sigma < 0: raise ValueError(...)
if not np.isfinite(mu): raise ValueError(...)
if n == 1 or sigma == 0: return mu
return mu + sigma * ((1 - EULER_MASCHERONI) * norm.ppf(1 - 1 / n)
                     + EULER_MASCHERONI * norm.ppf(1 - 1 / (n * _EULER_E)))

# probabilistic_sharpe_ratio
r = np.asarray(returns, dtype=float); r = r[np.isfinite(r)]
if r.size < MIN_PSR_OBSERVATIONS: return float("nan")
sd = float(np.std(r, ddof=1))
if sd <= 0: return float("nan")
sr = (float(np.mean(r)) - risk_free_rate) / sd
g3 = float(skew(r, bias=False)); g4 = float(kurtosis(r, fisher=False, bias=False))
var_adj = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr * sr
if not np.isfinite(var_adj) or var_adj <= 0: return float("nan")
return float(norm.cdf((sr - benchmark_sharpe_ratio) * np.sqrt(r.size - 1) / np.sqrt(var_adj)))

# evaluate_trials —— 分支顺序（None → 0 → 单次运行 → 不足 → 常规）
if context is None:
    return TrialsResult(None, None, None, None, None, None, False)
_validate_context(context)                     # n_trials>=1 / <=n_attempts / std>=0 / search_id / days>0
rf_p = risk_free_rate_annual / context.annualization_days
if context.n_trials == 0:
    return TrialsResult(context.search_id, context.n_attempts, 0, None, None, None, False)
if context.n_attempts == 1:                    # 真无搜索（Step 4 P1-2：不用 n_trials==1 判）
    dsr = probabilistic_sharpe_ratio(returns, risk_free_rate=rf_p)
    return TrialsResult(context.search_id, 1, context.n_trials, 0.0, dsr,
                        "none_single_trial", bool(np.isfinite(dsr)))
if context.n_trials == 1:                      # 搜了但只有一条有效 → 保留水印
    return TrialsResult(context.search_id, context.n_attempts, 1, None, None,
                        "insufficient_trials", False)
sr0 = expected_max_sharpe_ratio(context.n_trials, context.trial_sharpe_ratio_std, 0.0)
dsr = probabilistic_sharpe_ratio(returns, benchmark_sharpe_ratio=sr0, risk_free_rate=rf_p)
method = "no_dispersion" if context.trial_sharpe_ratio_std == 0 else "dsr"
return TrialsResult(context.search_id, context.n_attempts, context.n_trials, sr0, dsr,
                    method, bool(np.isfinite(dsr)))
```

**回退点**：①`core/trials.py` 三个数学函数可单点替换（R-4）；②`evaluate_trials` 判据集中在末段，可整体退回「仅登记不校正」（`corrected` 恒 False）；③`TRIALS_METHOD` 与实现同步改。

### C-2 `core/validation.py`

| 接口 | 签名（改后） | 回退点 |
|---|---|---|
| 常量 | `MULTIPLE_TESTING_SUPPORTED = True  # 能力具备（仅 DSR）；真值由 per-run corrected 承担` | 回 `False`（R-6）：水印恒保留，其余字段与能力不变 |
| 限制文案 | `_LIMITATION_NO_MULTI_TESTING = "多重检验校正仅覆盖 DSR（选择偏差），未覆盖 p 值族 FWER/FDR 与 PBO/CSCV；未登记 trials 的 run 不视为已校正"` | 文案与 `_WATERMARK_REASON_TEXT` 同源，改一处即可（R-5） |
| 声明 | `build_validation_declaration(*, risk_free_rate, universe_report, execution_timing, benchmark_configured=False, benchmark_applied=False, multiple_testing_result: "TrialsResult | None" = None) -> dict[str, Any]` | 去掉 `multiple_testing_result` 形参即回到 2 键形态（R-2） |
| 水印判定 | `requires_research_watermark(*, multiple_testing_applied: bool = False) -> bool` | 默认 `False` 即恢复保守语义（R-3） |
| 水印构造 | `build_research_watermark(*, multiple_testing_applied: bool = False) -> dict[str, Any]` | 同上 |

**子字典构造（6 键）**：

```python
result = multiple_testing_result
"multiple_testing": {
    "corrected": bool(MULTIPLE_TESTING_SUPPORTED and result.corrected) if result else False,
    "n_trials": result.n_trials if result else None,
    "n_attempts": result.n_attempts if result else None,
    "method": result.method if result else None,
    "dsr": result.dsr if result else None,
    "search_id": result.search_id if result else None,
},
```

**水印原因构造（对齐 DESIGN §6 八行真值表）**：

```python
reasons: list[str] = []
if not BENCHMARK_SUPPORTED:
    reasons.append("benchmark_unsupported")
if not (MULTIPLE_TESTING_SUPPORTED and multiple_testing_applied):
    reasons.append("multiple_testing_unsupported")
```

> `core/validation.py` 需 `from core.trials import TrialsResult`（`trials` 不 import `validation`，无循环）；或用 `TYPE_CHECKING` + 字符串注解（**取后者**，与 `config.py` 同范式）。

> **必须绑死的一致性（Step 6 复审 B1 附带风险）**：`core/validation.py:111` 的 `build_research_watermark` 内部调用 `requires_research_watermark()`。改造后**必须把 `multiple_testing_applied` 原样透传**：
> ```python
> "required": requires_research_watermark(multiple_testing_applied=multiple_testing_applied),
> ```
> 否则会出现 `reasons == []` 但 `required == True` 的脱钩（两处真值源分叉）。T-14 须覆盖该断言。

### C-3 `core/analytics.py`

| 接口 | 签名（改后） | 回退点 |
|---|---|---|
| setter | `def set_trials_context(self, context: "TrialsContext | None") -> None` | 不调用即 `None` → 全链路基线行为（R-1） |
| 基准分支 | 改用 `snapshot_returns(self.snapshots)` 替换 `analytics.py:135-137` 三行 | 若行为不一致，回退为保留原三行（须同步 T-R6） |
| 方法报告 | `def generate_report(self, output_dir: Path) -> dict[str, Any]`（**签名不变**） | — |
| 便捷函数 | `def generate_report(snapshots, trades_df, output_dir, *, risk_free_rate=DEFAULT_RISK_FREE_RATE, benchmark_returns=None, trials_context=None) -> dict[str, Any]` | 删第 6 关键字即回到 5 参数（R-2 同型） |

**报告节（仅 `corrected=True` 时出现）**：

```
多重检验校正
  搜索标识：<search_id>
  试验次数（含失败）：<n_attempts>
  有效试验数：<n_trials>
  期望最大 Sharpe（SR₀）：<sr0>
  亏损校正后 Sharpe 概率（DSR）：<dsr>
  方法：<method>
```
CSV 同名节，列格式沿用「指标名称,数值,备注」。

### C-4 `core/engine_v2.py`

| 接口 / 改动 | 内容 | 回退点 |
|---|---|---|
| import | `from core.trials import TrialsContext, evaluate_trials, snapshot_returns` | — |
| 新方法 | `def _resolve_trials_result(self, snapshots: list[PortfolioSnapshot]) -> TrialsResult`（`cfg.trials is None` → 全 `None` / `corrected=False`） | 删调用即回到基线 |
| `generate_report` 调用 | 现 `engine_v2.py:2364-2370` 补 `trials_context=self.cfg.trials`（**G-15 闭合点，Step 4 P1-4**） | 去掉该关键字即恢复（但会致 txt 与 `additional_info` 不一致，仅作临时回退） |
| `additional_info["trials"]` | 仅 `cfg.trials is not None` 时插入，7 键标量 | 不插入即基线 |
| 声明 / 水印 | `build_validation_declaration(..., multiple_testing_result=trials_result)`；`build_research_watermark(multiple_testing_applied=trials_result.corrected)` | 默认 `False` 保守（R-3） |
| `setup()` 校验 | `cfg.trials` 非 `None` 时：`search_id` 非空、`n_attempts >= 1`、`1 <= n_trials <= n_attempts`、`std >= 0`、`annualization_days > 0`；非法 → `ValueError` | 校验只在 `setup()`（不新增 `validate()` 规则，避免两处真值源） |

### C-5 `core/config.py`

```python
if TYPE_CHECKING:
    from core.trials import TrialsContext
...
# 试验上下文（U-P051b-8）；None = 未登记 → 水印保留（fail-safe）
trials: "TrialsContext | None" = None
```

**`create_from_dict` 分支（Step 6 复审 P2-2，照 `stops` 先例 `config.py:591-606`）**：现状 `config.py:579-589` 对「默认 None 的 dataclass 字段」不做构造，直接把 dict `setattr` → 探针实测 `create_from_dict({"risk_overlay": {...}})` 得到 `dict` 类型，随后 `setup()` 校验会抛 `AttributeError` 而非 `ValueError`。故 **C-5 必须增分支**：

```python
elif key == "trials" and isinstance(value, dict):
    from core.trials import TrialsContext          # 运行期局部导入，避免顶层环
    cfg.trials = TrialsContext(
        search_id=str(value["search_id"]),
        n_attempts=int(value["n_attempts"]),
        n_trials=int(value["n_trials"]),
        trial_sharpe_ratio_mean=float(value.get("trial_sharpe_ratio_mean", 0.0)),
        trial_sharpe_ratio_std=float(value.get("trial_sharpe_ratio_std", 0.0)),
        annualization_days=int(value.get("annualization_days", ANNUALIZATION_DAYS)),
    )
```

**回退点**：删字段即回基线；`None` 默认保证零行为。

---

## 4. 回退点汇总（R-1..R-6，DESIGN §7）

| # | 回退点 | 触发 | 动作 | 波及 |
|---|---|---|---|---|
| R-1 | `cfg.trials = None` | 任何异常 / 用户不需要 | 全链路基线 | 无 |
| R-2 | 声明子字典 6 键 | 下游不接受 | `validation.py` 单点改回 2 键 + C-7 同步 | 2 文件 |
| R-3 | 水印 per-run 参数 | 引入回归 | 默认 `False` 即恢复保守 | 无（调用点不变） |
| R-4 | 数学实现 | 与手算对拍不一致 | `core/trials.py` 三函数单点替换 | 1 文件 |
| R-5 | 限制文案 | 交叉锁失败 | 文案与 `_WATERMARK_REASON_TEXT` 同源改一处 | 1 文件 |
| R-6 | 能力常量 | 复审判「命名仍虚报」 | `MULTIPLE_TESTING_SUPPORTED` 回 `False` | 1 行 |

---

## 5. 测试规格（C-6，16 例；编号与 DESIGN §5 一致）

> 断言要点 + 关键片段；完整源码在 Step 9 落盘。fixture：`_snapshots(n=60)`（同 `test_a13_research_watermark.py:35-50` 形态）、引擎夹具复用 `_synth_fixture`（`write_price_fixture` / `write_factor`）。

| ID | 断言要点 | 关键片段 |
|---|---|---|
| T-1 | SR₀ 公式对拍 | `N, sigma = 10, 0.05`；手算 `mu + sigma*((1-γ)*norm.ppf(0.9) + γ*norm.ppf(1-1/(10*e)))` |
| T-2 | 退化与守卫 | `assert expected_max_sharpe_ratio(1, 0.5) == 0.0`；`N=1,σ=0.5` 与 `N=1,σ=0` 均返回 μ；`pytest.raises(ValueError)` 于 `N=0.5` / `σ=-1` / `nan` |
| T-3 | per-period 口径 | `per_period_sharpe(r, risk_free_rate_per_period=0.03/252)` 与手算 `(mean(r)-rf)/std(r,ddof=1)` 一致；断言**不等于** `compute_metrics(...).sharpe_ratio` |
| T-4 | PSR 方向 | 正态样本 `PSR(0) > 0.5` 当 sr>0；负偏度样本的 PSR 低于同 sr 正态样本 |
| T-5 | 不伪造 | `T<3` / 常数序列 / `var_adj<=0` → `math.isnan(psr)`；正常样本 `0 <= psr <= 1`；**Pearson kurtosis** 断言（正态样本 `g4 ≈ 3`） |
| T-6 | DSR 恒等 | `deflated_sharpe_ratio(...) == probabilistic_sharpe_ratio(r, benchmark_sharpe_ratio=expected_max_sharpe_ratio(N, σ, 0.0), risk_free_rate=rf_p)` 逐位 |
| T-7 | 计数与守卫 | `n_attempts=20, n_trials=5` 正常；`n_trials=21 > n_attempts=20` → `ValueError`；`n_trials=0` → `corrected=False` |
| T-8 | 单次运行 | `n_attempts=1` → `method="none_single_trial"` + `corrected=True`；`n_attempts=20, n_trials=1` → `"insufficient_trials"` + **False** |
| T-9 | 不伪造（DSR） | 构造 `T<3` 样本 + `n_trials=10` → `dsr` 为 `NaN` 且 `corrected=False` |
| T-10 | 引擎零行为 | 无 `trials` 的引擎 run：`"trials" not in additional_info`；声明 `multiple_testing == {6 键默认形态}`；txt 无「多重检验」节 |
| T-11 | 引擎有 trials | `n_attempts=50, n_trials=30, σ=0.02` → `additional_info["trials"]` 7 键；声明 `corrected=True`；水印 `required=False` / `reasons=[]` |
| T-12 | 引擎 fail-open 守卫 | `n_attempts=20, n_trials=1` → `method="insufficient_trials"` + 水印**保留** |
| T-13 | 报告双路径 | `corrected=True` → txt/CSV 出现「多重检验」节且含 `search_id`；`corrected=False` → 不出现；`set(report_data) == {4 键}` |
| T-14 | 派生点一致 | 同 ctx 下 `generate_report(...)["research_watermark"]` 与引擎 `additional_info["research_watermark"]` 逐字相等；两侧 `snapshot_returns` 的 `len()` 相等（同 T） |
| T-15 | 契约锁 | 三文件全绿；含 L10：`list(inspect.signature(generate_report).parameters) == [6 名]` |
| T-16 | 纯函数核 + 零依赖 | AST 扫 `core/trials.py` 无 `open(` / `Path.write` / `socket` / 模块级可变赋值；`pyproject.toml` / `uv.lock` 零 diff |

---

## 6. 回归清单（T-R1..T-R8）

| ID | 命令 | 目标 |
|---|---|---|
| T-R1 | `pytest tests/test_validation_declaration.py -q` | **4 passed**（L3 更新） |
| T-R2 | `pytest tests/ -k golden -q` | **25 passed** + `git diff -- tests/golden/` 空 |
| T-R3 | `pytest tests/test_a13_research_watermark.py -q` | **10 passed**（L6 八行真值表 + L10 6 参数） |
| T-R4 | `pytest tests/test_o_a13_1_benchmark_link.py -q` | **13 passed**（**改后**：L8 保持、第二处 L10 追加 `trials_context`） |
| T-R5 | `pytest tests/test_batch_backtest.py -q` | **6 passed**（`batch_backtest/` 零改动） |
| T-R6 | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | 全绿（`core/metrics.py` 零改动） |
| T-R7 | `pytest tests/test_a15_a21_a22_manifest_fingerprint.py -q` | 全绿（manifest schema 未升版，产物消费方不受影响；`scripts/trace_report.py` / `web/streamlit_app/data.py` 读 `manifest.json` 的既有键不变） |
| T-R8 | 产物读回 | txt / CSV「多重检验」节格式与 §3 C-3 一致 |

---

## 7. 门禁（G1-G9）

| ID | 命令 | 目标 |
|---|---|---|
| **G1** | `pytest tests/ --collect-only -q -p no:cacheprovider` | **1959**（1943 + 16） |
| **G2** | `pytest tests/test_u_p051b_8_trials_multiple_testing.py -q` | **16 passed** |
| **G3** | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q -p no:cacheprovider` | **1958 passed + 1 skipped** |
| **G4** | CI 全串 mypy（`scripts/spec_runner_adapter.py:67`） | **172 files 0**（+`core/trials.py`） |
| **G5** | `uv tool run --from black==26.5.1 black --check .` | **371 unchanged**（369 + 2 个新 `.py`） |
| **G6** | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** |
| **G7** | `uv lock --check` | **exit 0** |
| **G8** | 覆盖率串（含 `--deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent`） | **≥85%** |
| **G9** | 手算对拍（并入 T-1 / T-4 / T-6，无独立命令） | **通过**（参数与期望值写入测试注释，可重放） |

---

## 8. 低效排除表（SPEC_PROCESS L135 硬约束）

| # | 排除项 | 理由 |
|---|---|---|
| 1 | 不建 `trials.jsonl` / 不升 manifest schema | D-3；并发写、跨 run 重复计数、写失败口径三缺口需独立设计（O-2）。**注**：`TrialsContext` 6 标量仍会随 `manifest.config` 落盘（`engine_v2.py:2515` → `manifest.py:53-57`），本项排除的是「独立的逐条 ledger 文件」 |
| 2 | 不存逐条 trial Sharpe 明细（与 #1 同源但不同粒度：**#1 = 持久化机制，#2 = 数据粒度**） | D-3；`TrialsContext` 6 标量已足够，N=5000 时全量数组 manifest 达 72 KB |
| 3 | 不改 `batch_backtest/` 自动登记 | D-13；两阶段回填与引擎 per-run 模型冲突（O-1） |
| 4 | 不引入 skfolio / deflated-sharpe 运行时依赖 | D-14；与「核心自研、第三方仅对拍」原则冲突 |
| 5 | 不实现 PBO / CSCV / p 值族 Holm-BH | D-1 / D-13；范围守卫 N-6 |
| 6 | 不做有效独立试验数（相关性修正） | O-3；本批按独立试验计数（可能偏保守） |
| 7 | 不改 `core/metrics.py`（含 `METRICS_METHOD`） | D-9；DSR 不进 `performance_metrics` |
| 8 | 不缓存 DSR 结果 / 不做跨 run 聚合 | 无消费点；聚合属 O-1 |
| 9 | 不为 `trials` 新增 `BacktestConfig.validate()` 规则 | 校验分两层：**用户输入校验**在 `setup()`（C-4）、**库内入参守卫**在 `core/trials.py:_validate_context`（C-1）；`validate()` 不介入，避免第三处真值源 |
| 10 | 不把 `trials_context` 加进 `PerformanceAnalyzer.generate_report` 形参 | D-10；用 setter，保住方法签名锁 |

---

## 9. 偏差声明（DV-1..DV-3；Step 5 发现 / Step 6 裁定）

> **编号说明（Step 6 复审 P3-5）**：初稿用 `D-1..D-3`，与 DESIGN 的决策编号 `D-1..D-14` 撞名 → 改 **DV-**（Deviation）。

| # | 偏差 | 依据 | 处置 | Step 6 裁定 |
|---|---|---|---|---|
| **DV-1** | DESIGN §3.1 判定表分支 5 写「零离散 → `sr0 = μ`」 | A3 原文：DSR 调用 `expected_max_sharpe_ratio(..., trial_sharpe_ratio_mean=0.0)`，SR₀ **恒 μ≡0**；A2 的「返回 μ」是**函数级**退化 | 实现取 `sr0 = 0.0`；`trial_sharpe_ratio_mean` 字段保留但不参与 SR₀（仅报告展示） | **接受**；且 DESIGN 表内自相矛盾（其 `TRIALS_METHOD` 已写 `mu=0.0`）→ 已回改 DESIGN 分支 5（P3-4） |
| **DV-2** | DESIGN §3.3 要求 helper 为 analytics 私有 `_snapshot_returns` | engine 复用需跨模块 import 私有函数 | 改为 `core/trials.py` 公开 `snapshot_returns()`；analytics 基准分支同步改用（行为不变，T-R6 验证） | **接受**；`core→core` 合契约，且 B2 实测新旧构造逐值相等（`len 59==59`、index 相等、`array_equal=True`） |
| **DV-3** | DESIGN §3.1 签名块 `deflated_sharpe_ratio` 含 `trial_sharpe_ratio_mean` 参数 | SR₀ 恒 μ≡0，该参数无消费点 | 签名去掉（避免死参数） | **接受**；skfolio 的 `deflated_sharpe_ratio` 同样不收 mean 参数 |

### 9.1 Step 9 实装期新增偏差（DV-4..DV-9）

| # | 偏差 / 发现 | 依据 | 处置 | 状态 |
|---|---|---|---|---|
| **DV-4** | IMPL §3 C-3 报告节字段名写「**亏损**校正后 Sharpe 概率（DSR）」 | DSR 校正的是**选择偏差**（selection bias），不是亏损；措辞会误导读者 | 实装改为「**偏差校正后 Sharpe 概率（DSR）**」（txt + CSV 同步）；IMPL §3 C-3 字段名待同步回改 | 已实装，待 Step 10 收口 |
| **DV-5** | IMPL §10 的两条范围守卫 grep 是**字面文本扫描**（期望 0 命中），与 DESIGN 强制内容冲突 | 实测 3 命中：`core/validation.py:29`（DESIGN §3.2 强制的限制文案含「PBO/CSCV」）、`core/trials.py:40`（`TRIALS_METHOD` 键 `deflated_sharpe_ratio`）、`core/trials.py:178`（DESIGN §3.1 强制的函数名） | 改用 **import 作用域扫描**：`^\s*(import\|from)\s+(skfolio\|deflated_sharpe\|mlfinlab)` → **0 命中**；`multipletests\|pbo\|cscv` import → **0 命中**（N-6/N-7 原文判据即「import 零命中」，IMPL §10 的字面 grep 需改写） | 已实装，待 Step 10 收口 |
| **DV-6** | 常数序列在浮点下 `std(ddof=1)` 可能只剩舍入噪声（>0），规格的 `sd <= 0` 守卫不足 | 首轮 S4 全量跑实测 2 条 scipy `Precision loss occurred in moment calculation` RuntimeWarning（来自 `core/trials.py` 三/四阶矩） | 增 `np.ptp(arr) == 0` 先判零离散（`per_period_sharpe` / `probabilistic_sharpe_ratio` 各一处）；非恒定数据行为零变化 | 已实装；警告消失（warnings 6→4） |
| **DV-7** | IMPL §2 的 S2 预测为「T-1..T-7 + T-16 绿 / T-8..T-15 红」 | T-8 / T-9 只依赖 C-1 的 `evaluate_trials`，S2 即绿 | 实测 **10 passed / 6 failed**（红集 = T-10..T-15）；属**预测偏差**，非规格偏差，测试内容未改 | 已记录 |
| **DV-8** | T-5 首版样本 `mean=0.005`（sr≈0.57）使 PSR 饱和到 1.0，Pearson / excess 两种峰度口径的差异被压到 **2.59e-13**，断言失效 | 探针实测：mean=0.005 → gap 2.59e-13；mean=0.0005（sr≈0.148）→ gap **7.84e-04** | 样本改 `mean=0.0005`，并在测试内写明饱和原因；首轮 S2 读数 9 passed / 7 failed（含 T-5 假红）→ 修正后 10 passed / 6 failed | 已修正 |
| **DV-9** | S3a 首轮 3 个测试红（T-10 / T-13 / T-14）系**测试断言写法**问题，非实现缺陷 | ① 水印 banner 的限制文案本身含「多重检验校正仅覆盖…」，`"多重检验" not in text` 假阳性；② 引擎 20 个交易日产出 21 条快照（1 个重复日），`len(returns) == len(snapshots)-1` 假 | ① 改按节标题行 / 字段名（`多重检验校正\n` / `有效试验数` / `多重检验校正,`）判定；② 改按唯一日期数判定（21 快照 → 20 唯一日 → 19 期收益，同时正面验证 `keep="last"` 去重） | 已修正（16 passed） |

### 9.2 Step 10 审计落回（DV-10..DV-12）

| # | 审计发现 | 级别 | 处置 | 复审 |
|---|---|---|---|---|
| **DV-10** | `create_from_dict` 的 `trials` 分支把缺失的 `trial_sharpe_ratio_std` 静默默认为 `0.0` → 落入 `no_dispersion` 分支（SR0=0）并仍宣称 `corrected=True`；违反红线 X7「不静默降级」，且与 §3 C-5 的「照 `stops` 先例」不等价（`StopConfig` 的阈值缺失会抛 `TypeError`） | **P2** | `core/config.py`：`trial_sharpe_ratio_std` 改为必填（缺失 → `ValueError`，消息含字段名与理由）；`trial_sharpe_ratio_mean` 仍可缺省（不参与 SR0）。T-11 增反例断言 `pytest.raises(ValueError, match="trial_sharpe_ratio_std")` | 已落回 |
| **DV-11** | T-14 只断言「两侧 `len(returns)` 相等」，无法发现「长度相同但值不同」导致 txt 节的 DSR 与 `additional_info["trials"]["dsr"]` 不一致 | **P2** | T-14 追加读回断言：报告 txt 必须含 `偏差校正后 Sharpe 概率（DSR）: {dsr:.6f}` 与 `期望最大 Sharpe（SR₀）: {sr0:.6f}`，数值逐字等于引擎侧 | 已落回 |
| **DV-12** | `corrected` 的语义（已完成校正计算 ≠ 校正后显著）、零离散分支的恒等性、`n_attempts` 自报的残留风险三处**未在设计层披露**（只在代码里事实成立） | **P2** | DESIGN §3.1 增三条披露段（`corrected` 语义边界 / 零离散等价性 / 自报残留风险）；DESIGN §9 O-2 补记审计链闭合方式（读 `manifest.config.trials` 取 σ/N 重算 SR0，E2 探针逐位相等） | 已落回 |

---

## 10. 范围守卫（机械检查命令）

```
git diff --stat -- batch_backtest/ core/manifest.py core/metrics.py core/walk_forward.py core/walk_forward_engine.py core/lifecycle.py pyproject.toml uv.lock tests/golden/   # 期望：空
Grep "multipletests|pbo|cscv" core/            # 期望：0 命中
Grep "skfolio|deflated_sharpe|mlfinlab" core/  # 期望：0 命中
```

---

## 11. 依赖与版本核验位（Step 6 填写）

| 依赖 | 声明 | 实测版本 | 用途 | 状态 |
|---|---|---|---|---|
| numpy | `pyproject.toml:28` `numpy>=1.23.0` | 2.4.6 | 数组运算 | **已验证**（Step 6） |
| scipy | `pyproject.toml:30` `scipy>=1.10.0` | 1.17.1 | `scipy.stats.norm/skew/kurtosis` | **已验证**（Step 6：`skew(a, axis=0, bias=True, …)` / `kurtosis(a, axis=0, fisher=True, bias=True, …)` 关键字存在；实跑 `kurtosis(fisher=False,bias=False)=3.008` 正态口径成立） |
| pandas | `pyproject.toml:29` `>=2.0.0` | 3.0.3 | `snapshot_returns` | **已验证** |
| pytest | `pyproject.toml:55` `>=7.4.0` | 9.0.3 | 门禁 | **已验证** |
| black | `pyproject.toml:57` `~=26.0` | **门禁口径 `uv tool run --from black==26.5.1` → 26.5.1**；`.venv` 内为 26.10.1 | 格式门禁 | **已验证**（两版本 `black --check .` 同为 **369 unchanged**，读数不受影响；Step 6 复审 P3-3 要求注明口径） |

---

## 12. Step 6 复审记录（2026-12-15 执行）

> **复审形态**：独立 agent **只读**（无 Edit/Write、无 git 写操作）；自写探针核版本 / scipy 签名 / 快照构造等价性 / 导入环 / `create_from_dict` 行为；实跑 `lint-imports`、`uv lock --check`、`pytest --collect-only`。
> **结论**：**PASS-WITH-COMMENTS**（**0 阻断 / 1 P1 / 1 P2 / 4 P3**，全部已落回本文件）。
> **异质性披露**：复审为子代理新会话，与实施侧**同模型基座**——只消除记忆污染，未消除同分布盲区。

### 12.1 版本核验表（L136 硬约束，复审实测）

| 依赖 | 声明 | 实测 | 一致 |
|---|---|---|---|
| numpy | `pyproject.toml:28` `>=1.23.0` | 2.4.6 | ✓ |
| scipy | `pyproject.toml:30` `>=1.10.0` | 1.17.1 | ✓ |
| pandas | `pyproject.toml:29` `>=2.0.0` | 3.0.3 | ✓ |
| pytest | `pyproject.toml:55` `>=7.4.0` | 9.0.3 | ✓ |
| black | `pyproject.toml:57` `~=26.0` | 门禁 `uv tool` **26.5.1**；`.venv` **26.10.1** | ⚠ 读数同（369），口径已注 |

**scipy API 实读**：`norm.ppf(q, *args, **kwds)` / `norm.cdf(x, *args, **kwds)` / `skew(a, axis=0, bias=True, nan_policy='propagate', *, keepdims=False)` / `kurtosis(a, axis=0, fisher=True, bias=True, nan_policy='propagate', *, keepdims=False)`——本 IMPL 用到的 `bias=` / `fisher=` 均为真实关键字；实跑 `norm.ppf(1-1/10)=norm.ppf(0.9)=1.2815515655446004`，正态样本 `skew(bias=False)=-0.0768`、`kurtosis(fisher=False,bias=False)=3.0083`（Pearson 口径成立）。

### 12.2 签名可实现性（复核读数）

| 项 | 判定 | 证据 |
|---|---|---|
| B1 `validation.py` 三处签名与调用点 | **成立** | 行号 46-53 / 91-93 / 96-115 与 IMPL 一致；全仓调用点仅 `engine_v2.py:2438,2447` + `analytics.py:363` + 5 处测试，**全部关键字传参** → 新增 kw-only 默认参数零冲突 |
| B2 `PerformanceAnalyzer.generate_report` 签名未变 / 便捷函数 5 参数 | **成立** | `analytics.py:347` / `:553-560`；`snapshot_returns` 与原三行**逐值等价**（`len 59==59`、index 相等、`array_equal=True`） |
| B3 导入环 | **成立** | AST 扫 96 模块 + 计划边（`trials→metrics`、`analytics/engine_v2→trials`、`validation/config→trials` 仅 TYPE_CHECKING）→ **无新增环**；`pyproject.toml:112-136` 三条契约只禁 `core→上层`，不限 core 内部；实跑 `lint-imports` **3 kept** |
| B4 config 是 dataclass / `_jsonable` 两形态 | **成立但有洞** | `config.py:446` 为 `@dataclass`；`manifest.py:47`（None）/ `:53-57`（dataclass 递归）均可序列化；**洞** = `create_from_dict`（`config.py:579-589`）对默认 None 的 dataclass 字段无构造分支 → 见 P2-2（已落回 C-5 dict 分支） |

### 12.3 问题清单与落回状态

| 编号 | 级别 | 复审证据 | 处置 | 落回位置 |
|---|---|---|---|---|
| **P1-1** | P1 | `tests/test_o_a13_1_benchmark_link.py:278-285` 存在**第二处** `generate_report` 5 参数锁；IMPL C-9 称「零改动」 | **已落回**：C-9 改为「+1 处」；T-R4 目标改「改后 13 passed」；DESIGN §6 破锁面订正为 **4 处**（L10 横跨两文件） | §1 C-9 / §6 T-R4 / DESIGN §6 |
| **P2-2** | P2 | `config.py:579-589` 无 dataclass 分支；探针 `create_from_dict({"risk_overlay": …}) → dict`；`stops` 已在 `:591-606` 特判 | **已落回**：C-5 增 `trials` dict → `TrialsContext` 构造分支（照 `stops` 先例） | §3 C-5 |
| **P3-3** | P3 | `.venv` black 26.10.1 ≠ §11 所称 26.5.1（两者均 369） | **已落回**：§11 注明门禁口径为 `uv tool run --from black==26.5.1` | §11 |
| **P3-4** | P3 | DESIGN §3.1 分支 5「sr0=μ」与其 `TRIALS_METHOD`（`mu=0.0`）自相矛盾 | **已落回**：DESIGN 分支 5 改为 `sr0 = 0.0` 并注明函数级 vs 调用级差异 | DESIGN §3.1 |
| **P3-5** | P3 | IMPL 全文无 `INV-*` / `L1··L9` 引用；偏差编号 `D-1..D-3` 与 DESIGN 决策撞名 | **已落回**：偏差改 **DV-1..DV-3**；新增 §13 映射表 | §9 / §13 |
| **P3-6** | P3 | `snapshot_returns(snapshots: Sequence[object])` 弱类型，实际依赖 `date` / `total_value` | **已落回**：改 `Sequence["SnapshotLike"]` + `Protocol` 说明 | §3 C-1 |

### 12.4 复审额外发现（已并入）

| 发现 | 处理 |
|---|---|
| `validation.py:111` 内部调用 `requires_research_watermark()` 未透传 `multiple_testing_applied` 会产生 `reasons=[]` + `required=True` 脱钩 | C-2 增「必须绑死」代码块；T-14 覆盖 |
| DESIGN §3.4「`TrialsContext` 随 `manifest.config` 落盘」事实未在 IMPL 复述 | §8 #1 补注（排除的是独立 ledger 文件，不是标量落盘） |
| `core/trials.py` 不存在（`Test-Path` ABSENT），等价样例实测确为 **collection error**（`Interrupted: 1 error during collection`，exit 2） | §2 S1 预测保留，无需修订 |
| §8 #1 与 #2 语义相邻（同引 D-3） | 已注明「#1 = 持久化机制，#2 = 数据粒度」，不合并 |
| §8 #9「避免两处真值源」与 C-1 的 `_validate_context` 并存 | 改为「用户输入校验（`setup()`）vs 库内入参守卫（`_validate_context`）」两层分工 |

### 12.5 放行判定

- **版本存在性 5/5 可查**（1 项口径待注已注）；**签名可实现性 4/4 成立**（B4 的内存洞已由 P2-2 补齐）；
- **命名冲突 11/11 符号零冲突**；**门禁算术**：1943+16=1959 ✓ / 171+1=172 ✓ / **369+2=371**（Step 8 复审 Q4 订正：两个新 `.py` 各计 1）；
- **悬空项**：D-1..D-14 与 T-1..T-16 全有落点；L1/L2/L4/L5/L7/L9 与 INV-1..INV-12 的落点由 §13 映射表补齐；
- **放行 Step 7**：1 P1 + 1 P2 已落回，无需回 Step 5 重做。

---

## 13. DESIGN 项 → IMPL 落点映射（Step 6 复审 P3-5 补）

### 13.1 决策 D-1..D-14

| DESIGN | IMPL 落点 |
|---|---|
| D-1 DSR 单方法 | §3 C-1（仅三函数）+ §8 #4/#5；§9 DV-3 |
| D-2 per-period 按日重算 | §3 C-1 `per_period_sharpe` + `TRIALS_METHOD` |
| D-3 不落逐条明细 / context 6 标量 | §3 C-1 `TrialsContext`；§8 #1/#2；§12.4 注 |
| D-4 per-run corrected / fail-safe | §3 C-2 子字典构造 + C-4 传参；§5 T-10/T-11 |
| D-5 声明 6 键 | §3 C-2；C-7 |
| D-6 reason 键名不变 | §3 C-2 水印原因构造（无新键） |
| D-7 限制文案改写不删条 | §3 C-2 文案行 |
| D-8 能力常量翻 True（能力具备） | §3 C-2 常量行 |
| D-9 不进 `performance_metrics` | §3 C-3（仅报告节）+ C-4（仅 `additional_info`） |
| D-10 setter + cfg 双入口 | §3 C-3 setter / C-4 `cfg.trials`；§8 #10 |
| D-11 `n_attempts` / `n_trials` 分离 | §3 C-1 两个字段 + `evaluate_trials` 分支；§5 T-7/T-8 |
| D-12 `n_attempts == 1` 才免水印 | §3 C-1 `evaluate_trials` 分支顺序；§5 T-8/T-12 |
| D-13 范围守卫 | §10 机械命令 + §8 #3/#5/#6 |
| D-14 零新增依赖 / G9 手算对拍 | §11 版本表 + §7 G9 + §8 #4 |

### 13.2 不变式 INV-1..INV-12

| DESIGN | IMPL 落点 |
|---|---|
| INV-1 无上下文零行为 | §5 T-10；§3 C-3/C-4 的 `None` 分支 |
| INV-2 单真值源（corrected ⟺ applied ⟺ reasons） | §3 C-2 构造代码 + §12.4 透传绑定；T-11/T-14 |
| INV-3 计数与守卫（**已随 D-3 修订**） | §3 C-1 `_validate_context`；T-7 |
| INV-4 SR₀ 退化守卫先于求值 | §3 C-1 守卫代码块；T-2 |
| INV-5 DSR/PSR ∈[0,1] 或 NaN | §3 C-1 `probabilistic_sharpe_ratio`；T-5/T-9 |
| INV-6 per-period 不混年化 | §3 C-1 `per_period_sharpe`；T-3 |
| INV-7 派生点一致 + 同 returns/同 T | §3 C-4 补 `trials_context` + `snapshot_returns` 共用；T-14 |
| INV-8 契约面不弱化 | §6 T-R1..T-R8；C-7/C-8/C-9 |
| INV-9 纯函数核（无 I/O） | §3 C-1 docstring + T-16 |
| INV-10 零新增依赖 | §10 机械命令 + §11 版本表 + G7 |
| INV-11 fail-safe | §3 C-1 `corrected=bool(np.isfinite(dsr))`；T-9/T-12 |
| INV-12 失败不进 `n_trials` 但计入 `n_attempts` | §3 C-1 字段语义 + T-7 |

### 13.3 契约锁 L1..L10（含「保持」类）

| 锁 | IMPL 落点 |
|---|---|
| L1 声明键集含 `multiple_testing` | C-2（键不删）；T-R1 覆盖 |
| L2 `len(known_limitations)==5` | C-2（改写不删条）；T-R1 |
| L3 子字典 2→6 键 | C-7（+ §3 C-2 构造）；T-R1 |
| L4 `reasons == ["multiple_testing_unsupported"]`（默认） | C-2 原因构造；T-R3 |
| L5 文案来自 `KNOWN_LIMITATIONS` | C-2 同源改写；T-R3 |
| L6 8 行真值表 | C-8；T-R3 |
| L7 `len==5`（`test_a13`） | C-2；T-R3 |
| L8 无基准 `reasons` | **零改动**；T-R4 |
| L9 golden 固定路径 | **零改动**；T-R2 |
| L10 签名 5→6（**两处**） | C-8 + C-9；T-R3 + T-R4 |
