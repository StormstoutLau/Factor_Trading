# DESIGN — U-P051b-8：trials 登记 + 多重检验校正（Step 3）

> **批次**：U-P051b-8（观察项承接；P-051b 关闭时登记的「trial 登记归属 = 独立批次」）
> **日期**：2026-12-15
> **状态**：**批次关闭（Step 1-10 完成，2026-12-15）**。Step 3 定稿 D-1..D-14 / INV-1..INV-12 / T-1..T-16 / R-1..R-6 / N-1..N-8；Step 4 独立 agent 只读复审 **PASS-WITH-COMMENTS**（**0 阻断 / 4 P1 / 6 P2 / 5 P3**，全落回 §12）→ 放行 Step 5。**Step 4 关键修订**：`TrialsContext` 收敛为 6 标量（P1-1）、单次运行判据改 `n_attempts == 1`（P1-2）、补契约锁 **L10** 使破锁面据实为 3 处（P1-3）、engine `generate_report` 调用补传 trials（P1-4）、新增门禁 **G9 手算对拍**（P2-5）。**Step 10 收口**：D-1..D-14 / INV-1..INV-12 / L1..L10 全部落地（ADD 四阶段全 PASS）；本轮复审提出的 3 项 P2 处置为 DV-10（`trial_sharpe_ratio_std` 必填）/ DV-11（T-14 读回断言）/ DV-12（§3.1 三条披露 + §9 O-2 审计链补记）；feat `d350cd7` → CI run `49507814274` 六 job 全绿。
> **上游**：[RESEARCH](RESEARCH_u_p051b_8_trials_multiple_testing.md)（Step 1-2 完成；Step 2 复审 **PASS-WITH-COMMENTS** 0 阻断 / 2 P1 / 3 P2 / 5 P3 全落回，§10）
> **下游**：[IMPL](IMPL_u_p051b_8_trials_multiple_testing.md)（Step 5-6）→ [CHECKLIST](CHECKLIST_u_p051b_8_trials_multiple_testing.md)（Step 7-10）
> **基线**：`5cbb11d`；collect **1943** / 全量 **1942 passed + 1 skipped** / mypy **171 files 0** / black **369** / lint **3 kept** / lock exit 0 / coverage **90.41%** / golden **25**
> **档案位**：T1（Layer-1：`core/` 计算核 + `tests/`；含配置语义与声明契约变更）
> **契约**：SPEC_PROCESS L133（每个关键决策写 **被拒绝的替代方案 + 拒绝理由 + 代价**；新增面须过 ADR-0010 三问）｜L512-516（ADR-0010 三问全文内联于 §0）

---

## 0. ADR-0010 三问（新增面准入；SPEC_PROCESS L512-516 全文内联）

> **① ADR-0010 三问**——任何候选吸收（社区框架 / skill / MCP / 外部服务 / 本仓新增工具）前强制回答：
> 1. **放哪层？** Layer-0（纯文档 / 文件）还是 Layer-1（工具 / 服务）？
> 2. **激活条件？** 什么触发它从「登记」变「实现」？无触发即不实现（触发驱动不排队）。
> 3. **未激活副作用 = 0？** 不 import / 不启动 / 不扫描 / 文档层无感知（Layer-1 单向依赖 Layer-0）。

| 新增面 | ① 放哪层 | ② 激活条件 | ③ 未激活副作用 |
|---|---|---|---|
| `core/trials.py`（新模块） | **Layer-1**（`core/` 纯函数计算核；无 I/O、无全局写、无服务） | `cfg.trials is not None`（调用方显式注入试验上下文）**且**本 run 产出可用收益序列 | 默认 `cfg.trials = None` → 不构造上下文、不计算 DSR、不写报告节、`additional_info` 无 `trials` 键、声明与水印走默认分支。模块级 `import scipy.stats` 属**依赖加载**（scipy 已是运行时依赖且 `core/` 广泛使用），不构成行为副作用 |
| `BacktestConfig.trials` 字段 | Layer-1（配置） | 同上 | 默认 `None`，与既有可选字段（`risk_overlay` / `sizing` / `stops` / `benchmark`）同范式 |
| 报告「多重检验」节 | Layer-1（`core/analytics.py` 产物） | `trials_result.corrected is True` | `corrected=False` → txt / CSV 不出现该节，`report_data` 仍 4 键 |

---

## 1. 目标与范围（对 RESEARCH §1 的**修正**）

### 1.1 目标（Step 2 复审后修订）

**原目标**「把 `MULTIPLE_TESTING_SUPPORTED` 翻成 True 使水印 reasons 归零」**不成立**：复审 F1 指出只做 DSR 就翻这个统计学通名常量属**命名虚报**（学界默认该名指 p 值族 FWER/FDR）；复审 F2(b) 指出「无试验 = 无需校正」的默认语义是 fail-open，会让水印静默消失。

**修订后的目标**：

1. `MULTIPLE_TESTING_SUPPORTED = True` 的语义收窄为「**能力具备**（DSR 已实现）」，真值由 **per-run `corrected`** 承担；
2. **已登记 trials 的 run**：完成校正后水印 reasons 归零（里程碑）；
3. **未登记 trials 的 run**：水印**保留**（fail-safe），且声明如实写 `corrected: False`；
4. 声明字段与限制文案显式限定族别：**「仅覆盖 DSR（选择偏差），不覆盖 p 值族 FWER/FDR 与 PBO/CSCV」**。

### 1.2 范围内

`core/trials.py`（新，纯函数）｜`core/validation.py`（能力常量 + 文案 + per-run 声明 + 水印参数）｜`core/analytics.py`（setter + 报告节 + 便捷函数关键字）｜`core/engine_v2.py`（解析 + `additional_info["trials"]` + 双派生点传参）｜`core/config.py`（`trials` 字段）｜新测试文件 `tests/test_u_p051b_8_trials_multiple_testing.py`｜三处既有契约测试的断言更新。

### 1.3 明确不在范围（范围守卫 N-1..N-8 机械可检）

`batch_backtest/` 自动登记（两阶段回填语义需独立设计）｜`core/manifest.py` schema 升版与 trials 落盘｜PBO / CSCV｜p 值族 Holm/BH｜第三方运行时依赖（skfolio / deflated-sharpe）｜walk-forward 折自动登记｜`core/metrics.py`（含 `METRICS_METHOD`）改动。

---

## 2. 架构与改动面

```
core/trials.py            新增：纯函数（per_period_sharpe / expected_max_sharpe_ratio /
                          probabilistic_sharpe_ratio / deflated_sharpe_ratio / evaluate_trials）
                          + TrialsContext / TrialsResult + TRIALS_METHOD 口径声明
core/config.py            +trials: TrialsContext | None = None
core/validation.py        能力常量语义收窄；限制文案改写（仍 5 条）；声明子字典 2→6 键 + per-run 入参；
                          requires_research_watermark / build_research_watermark 增 multiple_testing_applied
core/analytics.py         +set_trials_context；txt / CSV「多重检验」条件节；便捷 generate_report +trials_context
core/engine_v2.py         +_resolve_trials_result；additional_info["trials"]；声明与水印双点传参（G-15）
tests/                    新增 test_u_p051b_8_trials_multiple_testing.py（16 例）+ 三处契约断言更新
```

**零改动面**（N-1..N-8）：`batch_backtest/`、`core/manifest.py`、`core/metrics.py`、`core/walk_forward*.py`、`core/lifecycle.py`、`pyproject.toml`、`uv.lock`、`tests/golden/`。

---

## 3. 模块设计

### 3.1 `core/trials.py`（新增，纯函数）

```python
EULER_MASCHERONI = 0.5772156649015329
MIN_PSR_OBSERVATIONS = 3

TRIALS_METHOD: dict[str, str] = {
    "per_period_risk_free_rate": "risk_free_rate_annual / annualization_days",
    "per_period_sharpe": "mean(r - rf_p) / std(r, ddof=1)",
    "expected_max_sharpe_ratio": (
        "mu + sigma*[(1-gamma)*Zinv(1-1/N) + gamma*Zinv(1-1/(N*e))]; "
        "N=1 or sigma=0 -> mu"
    ),
    "probabilistic_sharpe_ratio": (
        "Z[(sr - sr_benchmark)*sqrt(T-1)/sqrt(1 - g3*sr + (g4-1)/4*sr^2)]; "
        "g3=skew(bias=False), g4=kurtosis(fisher=False, bias=False); "
        "T<3 or no dispersion or non-positive variance adjustment -> NaN"
    ),
    "deflated_sharpe_ratio": "PSR(SR0) with SR0 = expected_max_sharpe_ratio(N, std(trials), mu=0.0)",
    "trial_sharpe_ratio_std": "总体标准差 ddof=0（试验集合为穷举）；SR0 对该口径敏感（Step 4 探针 ddof=0/1 差 41.4%）",
    "snapshot_returns": "nav(date, keep='last').pct_change().dropna()（公开函数，analytics 与 engine 共用）",
    "n_trials": "count of finite trial sharpe ratios (NaN/inf dropped)；由调用方提供",
    "n_attempts": "recorded attempts incl. failures (>= n_trials)",
}


@dataclass(frozen=True)
class TrialsContext:
    """一次搜索的试验上下文（由调用方注入）。

    **仅携带汇总统计**（Step 4 复审 P1-1 落回）：``TrialsContext`` 会随
    ``BacktestConfig`` 进入 ``manifest.config``（``core/manifest.py:53-57`` 对
    dataclass 逐字段递归序列化），若携带全量 ``trial_sharpe_ratios``，N=5000 时
    manifest 膨胀约 72 KB 且写双份。DSR 数学上只需 ``N`` / ``σ`` / ``μ``。
    """
    search_id: str
    n_attempts: int                     # 审计次数（含失败）
    n_trials: int                       # 有效试验数（有限 Sharpe 的条数）
    trial_sharpe_ratio_mean: float      # per-period
    trial_sharpe_ratio_std: float       # per-period、ddof=0（总体标准差，见下）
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


def per_period_sharpe(returns, *, risk_free_rate_per_period: float) -> float: ...
def expected_max_sharpe_ratio(n_trials: float, trial_sharpe_ratio_std: float,
                              trial_sharpe_ratio_mean: float = 0.0) -> float: ...
def probabilistic_sharpe_ratio(returns, *, benchmark_sharpe_ratio: float = 0.0,
                               risk_free_rate: float = 0.0) -> float: ...
def deflated_sharpe_ratio(returns, *, n_trials: float, trial_sharpe_ratio_std: float,
                          risk_free_rate: float = 0.0) -> float: ...
def snapshot_returns(snapshots) -> pd.Series: ...   # 公开；analytics 与 engine 共用（DV-2）
def evaluate_trials(returns, context: TrialsContext | None, *,
                    risk_free_rate_annual: float) -> TrialsResult: ...
```

**关键口径（Step 2 复审 U-7 / K-5 + Step 4 复审 P2-1/P3-2/P3-3 落回）**：

- **per-period**：`risk_free_rate_per_period = risk_free_rate_annual / annualization_days`；试验 Sharpe 与本 run Sharpe 均用 `per_period_sharpe` 计算。**禁止**用年化 Sharpe ÷√252 反推——《A4》Notes 只规定「per-period」；「年化值无 γ₃/γ₄ 与 T」是本仓事实 **F-12**（`MetricsResult` 8 字段无 skew/kurt）加本设计的推论，**不归因给 A4**（Step 4 复审 G①）。
- **returns 来源**：抽取无条件 helper（Step 4 复审 P2-6）——**公开函数 `snapshot_returns(snapshots)`（置于 `core/trials.py`，DV-2）**：按 `date` 建 Series → 唯一日期 `keep="last"` → `pct_change().dropna()`。**现状**该构造嵌在 `core/analytics.py:134-137` 的 `if self.benchmark_returns is not None:` 分支内，本批把它提为无条件公开函数，基准路径与本批路径**共用**；engine 侧也只经此 helper 取组合收益，**不复制**。**不读** `PortfolioSnapshot.daily_return`，**不**用 `np.diff(pv)/pv[:-1]`（不去重，T 虚增 —— Step 4 探针：去重 T=58 vs 不去重 T=62）。
- **标准差口径写死**：`per_period_sharpe` 内部 `std(..., ddof=1)`（样本）；`trial_sharpe_ratio_std` 由调用方按 **ddof=0（总体）** 提供——试验集合是**穷举**而非抽样。**该选择敏感**：Step 4 探针同一数据 `SR₀(ddof=0)=0.025988` vs `SR₀(ddof=1)=0.036752`（差 **41.4%**），故必须在 `TRIALS_METHOD` 与测试中锁死。
- **峰度口径写死**：`scipy.stats.kurtosis(..., fisher=False, bias=False)` = **Pearson kurtosis（正态=3）**，与 skfolio 公式 `(γ₄-1)/4` 配套（Step 4 探针：正态样本 `fisher=False → 3.1230` / `fisher=True → 0.1230`；若误用 excess，`sr=0.5` 时 PSR 标准化因子偏差 9.5%）。
- **不伪造**：PSR 分母方差调整为非正、样本 `<3`、无离散 → `NaN`（A4 Notes）；`NaN` 一律使 `corrected=False`。
- **与 `METRICS_METHOD` 区分**：`TRIALS_METHOD.per_period_sharpe` 与 `METRICS_METHOD.sharpe_ratio`（`core/metrics.py:22-29`）**同名不同量级**（Step 4 探针：per-period `×√252 = -0.0269` vs `metrics.sharpe_ratio = -0.3060`，差异来自 rf 与复利年化口径），`TRIALS_METHOD` 内显式注「非 `METRICS_METHOD.sharpe_ratio`」。

**`evaluate_trials` 判定表（穷举；Step 4 复审 P1-2 / §E 落回）**：

| # | 输入条件 | `n_trials` | `sr0` | `dsr` | `method` | `corrected` |
|---|---|---|---|---|---|---|
| 1 | `context is None`（未登记） | `None` | `None` | `None` | `None` | **False** |
| 2 | `n_attempts == 1`（**无搜索**，单次运行）且 PSR(0) 有限 | `1` | `0.0` | `PSR(0)` | `"none_single_trial"` | **True** |
| 3 | `n_attempts >= 2` 但 `n_trials == 1`（搜了但只有一条有效） | `1` | `None` | `None` | `"insufficient_trials"` | **False**（fail-safe） |
| 4 | `n_trials >= 2` 且 `std > 0` 且 DSR 有限 | `N` | `SR₀=f(N,σ,μ)` | `PSR(SR₀)` | `"dsr"` | **True** |
| 5 | `n_trials >= 2` 且 `std == 0`（零离散） | `N` | **`0.0`**（A3 调用约定：DSR 恒用 `trial_sharpe_ratio_mean=0.0`；A2 的「返回 μ」是**函数级**退化，DSR **调用级**固定 0.0——Step 6 复审 P3-4 订正） | `PSR(0.0)` | `"no_dispersion"` | **True** |
| 6 | 有效 Sharpe 数为 0（`n_attempts >= 1`） | `0` | `None` | `None` | `None` | **False** |
| 7 | 上述任一分支中 `sr0` / `dsr` 得 `NaN`（样本 `<3`、非正方差调整、非有限） | 按分支 | 按分支 | `NaN` | 按分支 | **False**（覆盖优先于 2/4/5） |

> **与初稿的差异**：初稿用 `n_trials == 1` 判「单 trial」，属 **fail-open**——「跑 20 个组合、19 个失败」会落入「单 trial → 免水印」。现改为 **`n_attempts == 1`**（真无搜索），并新增分支 3（`insufficient_trials` → 保留水印）。分支 5 补初稿缺失的零离散行。

**守卫（`ValueError`）**：`n_trials < 1`、`n_trials > n_attempts`、`trial_sharpe_ratio_std < 0`、任一非有限、`search_id` 为空、`annualization_days <= 0`。

> **`corrected` 的语义边界（Step 10 审计 P2-3 披露）**：`corrected=True` 表示「**本 run 已完成校正计算并得到有限 DSR**」，**不表示**「校正后结论显著」。判定条件就是 `np.isfinite(dsr)`（`core/trials.py` 常规分支），DSR 取值 0.02 与 0.98 在布尔面上无区别；显著与否须由读者看 `dsr` 数值与 0.95 门槛。
> **零离散分支的等价性（P2-4）**：`std == 0` → `SR0 = 0.0` → `DSR = PSR(0)`，在数值上等价于「不做选择偏差校正」；该分支仍记 `corrected=True` 的理由是「试验集合无离散 ⇒ 期望最大 Sharpe 等于单试验 Sharpe（μ≡0）」，校正项恒等，**不是**漏算。风险是读者可能误读为「已实质惩罚」，故 `method="no_dispersion"` 单独可辨。
> **`n_attempts` / `n_trials` 由调用方自报（P2-2，残留风险）**：本批不持有逐条试验记录（D-3），`evaluate_trials` 仅校验 `n_attempts >= 1` 且 `n_trials <= n_attempts`，**无法独立发现**调用方把 20 次搜索报成 1 次；谎报会落入分支 2（`none_single_trial` → 免水印）。独立核对需 trial ledger（O-1 / O-2），不在本批。

### 3.2 `core/validation.py`

| 改动 | 内容 |
|---|---|
| 能力常量 | `MULTIPLE_TESTING_SUPPORTED = True`，注释写明语义 = **能力具备（仅 DSR）**，真值由 per-run `corrected` 承担 |
| 限制文案 | `_LIMITATION_NO_MULTI_TESTING` 改写为「多重检验校正仅覆盖 DSR（选择偏差），未覆盖 p 值族 FWER/FDR 与 PBO/CSCV；未登记 trials 的 run 不视为已校正」。**条目数仍 5**（不改列表长度） |
| 声明 | `build_validation_declaration(..., multiple_testing_applied: bool = False)`；`multiple_testing` 子字典 **2 → 6 键**：`corrected` / `n_trials` / `n_attempts` / `method` / `dsr` / `search_id` |
| 水印 | `requires_research_watermark(*, multiple_testing_applied: bool = False)` = `not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED and multiple_testing_applied)`；`build_research_watermark(*, multiple_testing_applied: bool = False)` 同参。**reason 键名保持 `multiple_testing_unsupported`**（见 D-6） |

> **单真值源保持**：`_WATERMARK_REASON_TEXT["multiple_testing_unsupported"]` 仍指向改写后的 `_LIMITATION_NO_MULTI_TESTING`，交叉锁（`test_a13_research_watermark.py:97-98`）继续成立。

### 3.3 `core/analytics.py`

- **抽取无条件 returns helper**（Step 4 复审 P2-6 / Step 8 复审 Q3）：调用 `core.trials.snapshot_returns(snapshots)`（**公开函数**，按 `date` 建 Series → 唯一日期 `keep="last"` → `pct_change().dropna()`），把现嵌在 `core/analytics.py:134-137` `if self.benchmark_returns is not None:` 分支内的构造**提为无条件调用**；基准路径（`compute_active_metrics`）与本批路径共用（口径单一真值源）。
- `self.trials_context: TrialsContext | None = None` + `set_trials_context(context)`（**不改** `PerformanceAnalyzer.generate_report(self, output_dir)` 签名，仿 `set_benchmark_returns`）。
- `PerformanceAnalyzer.generate_report` 内：`trials_result = evaluate_trials(snapshot_returns(self.snapshots), self.trials_context, risk_free_rate_annual=self.risk_free_rate)`；`watermark = build_research_watermark(multiple_testing_applied=trials_result.corrected)`（**水印派生点 ①**）。
- txt / CSV 增「多重检验」节，**仅 `corrected=True` 时出现**：字段 = `search_id` / `试验次数 n_attempts` / `有效试验数 n_trials` / `期望最大 Sharpe（SR₀）` / `DSR` / `方法`。
- 便捷 `generate_report(..., trials_context=None)`（第 6 个关键字，加法式）→ 内部调 `analyzer.set_trials_context(...)`。
- **`report_data` 仍 4 键**；**DSR 不进 `performance_metrics`**（D-9）。

### 3.4 `core/engine_v2.py`

- `import`：`evaluate_trials` / `TrialsContext`。
- `_resolve_trials_result()`（仿 `_resolve_benchmark_returns` 的收敛点）：由 `self.cfg.trials` + 组合收益序列产出 `TrialsResult`；`cfg.trials is None` → 全 `None` / `corrected=False`。
- **必须把 `trials_context` 传给报告层**（Step 4 复审 P1-4）：现 `core/engine_v2.py:2364-2370` 调 `generate_report(...)` 只传 `risk_free_rate` / `benchmark_returns`，**未传** trials；本批在该调用补 `trials_context=self.cfg.trials`，否则 txt banner 与 `additional_info` 水印会不一致（G-15 闭合点）。
- `additional_info["trials"]`：仅当 `cfg.trials is not None` 时插入，键 = `search_id` / `n_attempts` / `n_trials` / `sr0` / `dsr` / `method` / `corrected`（**已是汇总标量**，无全量数组，见 §3.1 `TrialsContext` 改型）。
- 声明传 `multiple_testing_applied=trials_result.corrected`；水印 `build_research_watermark(multiple_testing_applied=trials_result.corrected)`（**水印派生点 ②**；声明点仅此一处，`grep build_validation_declaration` 全仓只命中 `engine_v2.py:2438`）。
- **落盘事实（Step 4 复审 P1-1）**：`manifest.config` 由 `build_manifest(self.cfg, ...)`（`engine_v2.py:2515-2516`）经 `_jsonable(cfg)` 递归序列化，**`TrialsContext` 会随之写入 `manifest.json`**（且 `write_manifest` 在 `dump_layers_dir` 存在时写双份）。因 §3.1 已改为 6 个标量字段，体积可忽略；**不存在「trials 上下文完全不落盘」的事实**——O-2 的准确表述是「**逐条试验明细**（每条 trial 的 Sharpe）不落盘」。
- `setup()` 期校验：`cfg.trials` 非 `None` 时 `search_id` 非空、`n_attempts >= 1`、`n_trials >= 1`、`n_trials <= n_attempts`、`trial_sharpe_ratio_std >= 0`（非法 → `ValueError`，不静默降级）。

### 3.5 `core/config.py`

`trials: "TrialsContext | None" = None  # 试验上下文（U-P051b-8）；None = 未登记 → 水印保留`。类型 / 默认值与既有可选字段一致；**不新增 `validate()` 规则**（校验在 `setup()`，避免两处真值源）。

---

## 4. 不变式（INV-1..INV-12）

| # | 不变式 | 机械判据 |
|---|---|---|
| **INV-1** | **无 trials 上下文 = 零新增行为**：声明 10 键、`additional_info` 无 `trials` 键、txt/CSV 无「多重检验」节、`performance_metrics` 键集与数值不变、golden 25 零重录 | T-10 + G3 + golden diff 空 |
| **INV-2** | 单真值源：`corrected ⟺ multiple_testing_applied ⟺ 水印 reasons 不含 `multiple_testing_unsupported`` | T-11 / T-14 |
| **INV-3** | `n_trials` = **有效试验数**（调用方提供，已剔除 NaN/inf）；`1 <= n_trials <= n_attempts`；本批**不持有逐条数组**（D-3 / Step 4 P1-1），故不再校验「数组长度 == n_trials」 | T-7 |
| **INV-4** | `SR₀` 退化：`n_trials == 1` **或** `σ == 0` → 返回 μ（**必须先判退化再求值**：`Z⁻¹(1-1/1) = -inf`，Step 4 探针 N=1 σ=0.5 无守卫 → `-inf`，进而 `PSR(-inf)=0.0` 被误判为有效 DSR） | T-2（含 N=1 且 σ>0） |
| **INV-5** | DSR / PSR ∈ [0,1] 或 `NaN`；`NaN` 一律 `corrected=False`（不伪造） | T-5 / T-9 |
| **INV-6** | per-period 口径：试验 Sharpe 与 returns 同频；年化值不进入 DSR | T-3 / T-15 |
| **INV-7** | 派生点一致：同一 `TrialsContext` 下 analytics 生成的水印与 engine 写入的声明/水印逐字一致，且两侧**同一 returns helper、同 T**（Step 4 复审 C4：仅比声明一致性抓不到构造漂移） | T-14 |
| **INV-8** | 契约面不弱化：声明 10 键 / `report_data` 4 键 / `METRICS_METHOD` 6 键 / `KNOWN_LIMITATIONS` 5 条 / `generate_report` 仅加法式关键字 | T-15 + 锁表 §6 |
| **INV-9** | 纯函数核：`core/trials.py` 无 I/O、无全局写、无随机源 | T-16（AST 扫描） |
| **INV-10** | 零新增依赖：`pyproject.toml` / `uv.lock` 零 diff，`uv lock --check` exit 0 | N-3 / G7 |
| **INV-11** | fail-safe：默认与异常路径一律 `corrected=False`（保留水印），不得 fail-open | T-9 / T-10 |
| **INV-12** | 失败 trial 不进 `n_trials`、但计入 `n_attempts`（口径分离） | T-7 |

---

## 5. 测试设计（T-1..T-16）

| ID | 用例 | 目标形态 | 反例 / 边界形态 |
|---|---|---|---|
| **T-1** | `expected_max_sharpe_ratio` 公式 | N=2 / 10 / 1000 与手算极值一致 | N 非整数（有效试验数可为小数，A2） |
| **T-2** | 退化与守卫 | N=1、σ=0 → 返回 μ；**N=1 且 σ>0 → 仍返回 μ**（守卫必须先于公式求值，否则 `-inf`） | N<1 / σ<0 / 非有限 → `ValueError` |
| **T-3** | `per_period_sharpe` 口径 | ddof=1；与年化口径的量级差异显式断言（不复用 `METRICS_METHOD.sharpe_ratio`） | 零方差 → `NaN` |
| **T-4** | `probabilistic_sharpe_ratio` | 正态样本对拍 + 偏度 / 峰度修正方向 | 极端偏度使方差调整为负 |
| **T-5** | PSR 不伪造 | T≥3 且有离散 → 有限值 ∈[0,1]；**Pearson kurtosis（正态=3）**锁死 | T<3 / 无离散 / 非正方差调整 → `NaN` |
| **T-6** | `deflated_sharpe_ratio` 恒等 | `DSR == PSR(SR₀)` 逐位；`SR₀` 用 ddof=0 的 `trial_sharpe_ratio_std` | 非有限输入 → `NaN`（不抛） |
| **T-7** | 计数分离与守卫 | `n_attempts > n_trials` 成立；`n_attempts == n_trials` 亦合法 | `n_trials > n_attempts` / `n_trials < 1` → `ValueError` |
| **T-8** | 单次运行（无搜索） | `n_attempts == 1` → `method="none_single_trial"` + `corrected=True` | `n_attempts >= 2` 且 `n_trials == 1` → `"insufficient_trials"` + **False** |
| **T-9** | 不伪造 | DSR 有限 → `corrected=True` | DSR `NaN` → `corrected=False` |
| **T-10** | 引擎无 trials（INV-1） | 声明 / `additional_info` / 报告逐字同基线 | 误出现 `trials` 键或报告节 |
| **T-11** | 引擎有 trials（N≥2） | `additional_info["trials"]` 7 键 + 声明 `corrected=True` + 水印 `required=False` / `reasons=[]` | `trials` 键缺失或水印仍在 |
| **T-12** | 引擎单次运行（无搜索） | `n_attempts == 1` → `corrected=True` + `method="none_single_trial"` | 引擎 `n_attempts=20 / n_trials=1` → `"insufficient_trials"` + 水印**保留**（fail-open 回归守卫） |
| **T-13** | 报告双路径 | `corrected=True` → txt / CSV 出现「多重检验」节；`report_data` 仍 4 键 | `corrected=False` → 节不出现 |
| **T-14** | 派生点一致（INV-7） | analytics 与 engine 同 ctx → 声明 / 水印逐字相同；两侧 returns 由**同一 helper** 构造且 T 相等 | 漏传 `trials_context` 致 txt banner 与 `additional_info` 不一致 |
| **T-15** | 契约锁更新后全绿 | 三文件（`test_validation_declaration` / `test_a13_research_watermark` / `test_o_a13_1_benchmark_link`）全绿；**含 L10 签名锁**（`generate_report` 参数由 5 → 6） | 断言删除或弱化 |
| **T-16** | 纯函数核 + 零依赖 | `core/trials.py` AST 无 open / 网络 / 全局写；`pyproject` / `uv.lock` 零 diff | 出现 I/O 或新依赖 |

---

## 6. 契约锁处置（RESEARCH §2.1 的 9 条 → 本批逐条处置）

| # | 锁 | 位置 | 处置 | 理由与代价 |
|---|---|---|---|---|
| L1 | 声明键集含 `multiple_testing` | `test_validation_declaration.py:48` | **保持** | 键不删 |
| L2 | `len(known_limitations)==5` | `test_validation_declaration.py:59` | **保持** | 文案改写、条目数不变（D-7） |
| L3 | `multiple_testing == {"corrected": False, "n_trials": None}` | `test_validation_declaration.py:80` | **更新**为 6 键默认形态 | 加法式扩张（2→6），无断言删除；代价 = 下游若按 2 键解析需适配（全仓仅本文件与 `validation.py` 消费，已核） |
| L4 | `reasons == ["multiple_testing_unsupported"]` | `test_a13_research_watermark.py:94` | **保持**（reason 键名不变，D-6） | 默认路径水印形态零变化；语义扩展写入 docstring |
| L5 | 水印原因文案必须来自 `KNOWN_LIMITATIONS` | `test_a13_research_watermark.py:97-98` | **保持** | 文案改写后映射仍成立 |
| L6 | monkeypatch 两常量 → 四键空水印 / 四组合 | `test_a13_research_watermark.py:101-110,113-122,139-148` | **更新**为「能力 × applied」**8 行真值表**（见下） | 原断言假定「能力具备即免水印」，与 fail-safe 设计冲突。**非弱化要求**：`(B=True, M=True, A=True)` 分支必须保留原**精确形态**断言 `{"required": False, "text": None, "reasons": [], "reasons_text": []}`，不得只断言 `required` |
| L7 | `len(known_limitations)==5` | `test_a13_research_watermark.py:175` | **保持** | 同 L2 |
| L8 | 无基准路径 `reasons == ["multiple_testing_unsupported"]` | `test_o_a13_1_benchmark_link.py:227` | **保持** | O-A13-1 刚立的锁不破 |
| L9 | golden 只比固定路径 | `test_golden_baseline.py:23-44` | **保持** | 本批不改 golden 比对面 |
| **L10** | `generate_report` 参数**恰 5 名**（`snapshots/trades_df/output_dir/risk_free_rate/benchmark_returns`） | **两处**：`test_a13_research_watermark.py:199-205` + `test_o_a13_1_benchmark_link.py:278-285` | **更新**为 6 名（+`trials_context`，加法式） | **Step 6 复审 P1-1 补记**：初稿只记第一处，第二处（`test_o_a13_1`）同样锁 5 参数 → 该文件**不是零改动**。断言不得删除或改为 `in` 判断 |

**L6 真值表（8 行，写死；`B` = `BENCHMARK_SUPPORTED`、`M` = `MULTIPLE_TESTING_SUPPORTED`、`A` = `multiple_testing_applied`）**：

| B | M | A | `required` | `reasons` |
|---|---|---|---|---|
| T | T | **T** | **False** | `[]`（**精确形态断言**：`text=None`、`reasons_text=[]`） |
| T | T | F | True | `["multiple_testing_unsupported"]` |
| T | F | T | True | `["multiple_testing_unsupported"]` |
| T | F | F | True | `["multiple_testing_unsupported"]` |
| F | T | T | True | `["benchmark_unsupported"]` |
| F | T | F | True | `["benchmark_unsupported", "multiple_testing_unsupported"]` |
| F | F | T | True | `["benchmark_unsupported", "multiple_testing_unsupported"]` |
| F | F | F | True | `["benchmark_unsupported", "multiple_testing_unsupported"]` |

> **非弱化判据**：L3 为加法式扩张（6 键含原 2 键语义）；L6 的重写不是删除，而是把「能力 → 免水印」的隐含假设显式化为 per-run 判据，并新增 `multiple_testing_applied` 维度（原 4 组合语义全部保留在上表 8 行内）；L10 为加法式第 6 参数，断言列表仅追加一项。**破锁面 = 4 处（L3 / L6 / L10 两处测试文件）**——比 RESEARCH §2.1 预判的 4 处少 1（D-6 保住 L4/L8、D-7 保住 L2/L7），但**测试文件数**为 4（其中 L10 横跨两个文件）；Step 4 复审记为 3 处、Step 6 复审补出第二处 L10（`test_o_a13_1_benchmark_link.py:278-285`）后订正为 4 处。

---

## 7. 回退点（R-1..R-6）

| # | 回退点 | 触发 | 动作 |
|---|---|---|---|
| **R-1** | `cfg.trials = None` | 任何异常或用户不需要 | 全链路回到基线行为（INV-1），单字段可关 |
| **R-2** | 声明子字典形态 | 下游不接受 6 键 | `core/validation.py` 单点改回 2 键 + 三处测试同步（可逆） |
| **R-3** | 水印判定 | per-run 参数引入回归 | `multiple_testing_applied` 默认 `False` 即恢复保守语义，无需改调用点 |
| **R-4** | DSR 实现 | 与对拍基准不一致 | `core/trials.py` 三个纯函数单点替换；`TRIALS_METHOD` 同步 |
| **R-5** | 限制文案 | 文案改写引发交叉锁失败 | 文案与 `_WATERMARK_REASON_TEXT` 同源改一处即可 |
| **R-6** | 能力常量 | 复审判「命名仍虚报」 | `MULTIPLE_TESTING_SUPPORTED` 回 `False`（保留全部 per-run 能力与字段），仅水印恒保留 |

---

## 8. 决策表（D-1..D-14；每条含被拒方案 + 拒绝理由 + 代价）

| # | 决策 | 被拒方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-1** | 校正方法 = **DSR 单方法**（Sharpe 族） | B2b 仅 Holm/BH｜B2c 双方法｜B2d 只登记｜B2e 引入第三方实现 | B2b 需把绩效转 p 值，引入额外分布假设且与「Sharpe 虚高」不同族（K-8）；B2c 范围膨胀且声明语义需二选一；B2d 无法诚实翻能力常量；B2e 违反「核心自研、第三方仅对拍」（`UPGRADE_MASTER_PLAN.md:262`）且新增运行时依赖面 | **真代价**：本仓自此只覆盖选择偏差族，`MULTIPLE_TESTING_SUPPORTED=True` 与业界「FWER/FDR 已控」的通名读法不一致 → 必须靠 D-5 的 `method` 字段 + D-7 的文案双重限定；任何只读常量的第三方仍会误读（残留风险，Step 4 复审 H1） |
| **D-2** | per-period 口径 = **按日收益重算** | 年化 Sharpe ÷√252 换算 | 年化值不供给 PSR 所需的 γ₃/γ₄ 与样本数 T（**本仓 F-12**：`MetricsResult` 8 字段无 skew/kurt）+ 本设计推论；A4 仅规定「per-period」，**不承担此论证**（Step 4 复审 G① 订正归因） | 需新增 `per_period_sharpe` 并约束调用方用它算试验 Sharpe；该值与 `METRICS_METHOD.sharpe_ratio` 同名不同量级（探针差约 11 倍） |
| **D-3** | **不落盘逐条试验明细**；`TrialsContext` 收敛为 **6 个标量汇总**（改自初稿的「全量数组 + 声称不落盘」） | B1a `trials.jsonl`｜B1e manifest 加 `trials` 段（schema 1.2）｜初稿的「全量 `trial_sharpe_ratios` 且不落盘」 | Step 4 复审 P1-1 实证：`build_manifest(self.cfg, ...)`（`engine_v2.py:2515-2516`）经 `_jsonable` 递归序列化 dataclass（`manifest.py:53-57`），**全量数组必然落盘**且 N=5000 约 72 KB、`dump_layers_dir` 存在时写双份；B1a/B1e 另有并发写（G-11）、重复计数（G-12）、写失败静默降级（G-14）三缺口 | 逐条试验 Sharpe **明细**不可复核（只有汇总统计），第三方只能验证 DSR 计算而不能重算 σ/μ → 登记 **O-2**；调用方必须自己算好 `n_trials` / `σ` / `μ` 再填 |
| **D-4** | 判定粒度 = **per-run `corrected`**，默认 `False`（fail-safe） | B3b 全局常量｜B3c 双字段并存 | B3b 已被 RESEARCH **P02 探针**证伪（`corrected=True` + `n_trials=None`）——**该证据为本仓自证、无外部锚点**（RESEARCH K-7 标 `[无外部锚点-自证]`，Step 4 复审 P2-4 要求限定）；B3c 语义冗余易漂移 | 两处水印派生点 + 一处声明点都必须传参（G-15），漏传即不一致 → T-14 绑定 |
| **D-5** | 声明 `multiple_testing` 子字典 **6 键**（统一形态） | 保持 2 键｜仅在有上下文时扩键 | 2 键无法表达 `n_attempts` / `method` / `dsr` / `search_id`；条件扩键会产生两种形态，下游更难解析 | L3 断言更新；下游解析面需适配（已核仅 1 处消费 + 2 处测试） |
| **D-6** | 水印 reason 键名**保持** `multiple_testing_unsupported` | 双键方案（`…_unsupported` + `…_not_applied`） | 双键会让**默认路径**的 `reasons` 列表变化，连带破 L4 / L8（O-A13-1 刚立的锁）；单键 + docstring 说明语义扩展即可 | 键名与「能力已具备」的事实不再逐字对应：机器读 `reasons` 会得到「不支持」，而真相是「本 run 未应用」。**人可见文本不受影响**（`reasons_text` 走改写后文案，无「不支持」字样，Step 4 复审 H2 实测），爆炸半径限于 3 处代码/测试 |
| **D-7** | `KNOWN_LIMITATIONS` **改写不删条**（仍 5 条） | 删条（5→4） | 删条会同时破 L2 / L7 两处计数锁，且丢失能力边界披露 | **真代价**：改写后的文案必须同时承载「族别边界」与「未登记不视为已校正」两层语义，而它同时是**水印 `reasons_text` 的唯一来源**（`_WATERMARK_REASON_TEXT` 交叉锁 L5）——改一处即同时影响声明、报告 banner、CSV 首行三个可见面，文案回退会一处崩三处 |
| **D-8** | `MULTIPLE_TESTING_SUPPORTED = True`，语义 = **能力具备** | 不翻｜翻但无 per-run | 不翻则水印永远保留，批次无价值；翻而无 per-run 即复审 F1 的命名虚报 | 常量名与族别不逐字对应 → 由声明 `method` 与限制文案限定；**残留**：只读常量的第三方仍会误读（无彻底消解手段，除非改名，改名会破更多消费点） |
| **D-9** | 指标落点 = **`additional_info` + 报告节**，不进 `performance_metrics` | B5b 进 metrics 新键 | `performance_metrics` 现有键均可由 snapshots + trades 独立复算（`compute_metrics`），DSR 依赖外部 trials 上下文，混入会破「metrics 可复算」性质 | `report_data` 消费者需读 `additional_info` 或报告文件（不进 4 键结构） |
| **D-10** | analytics 用 **setter**（不改 `PerformanceAnalyzer.generate_report(self, output_dir)` 签名），engine 用 `cfg.trials` | 给 `PerformanceAnalyzer.generate_report` 加关键字 | 加关键字会破 `test_a13_research_watermark.py:206-207` 的方法签名锁；setter 与 `set_benchmark_returns` 同范式 | 两个入口形态不同（setter vs 配置字段），须在 T-14 绑定一致性；**模块级便捷 `generate_report` 仍要加第 6 关键字 → 破 L10**（Step 4 复审 P1-3） |
| **D-11** | 失败 trial：`n_attempts`（含失败）与 `n_trials`（有效 Sharpe 数）**分离** | 失败计入 N｜失败不计入任何计数 | A3 要求按非 NaN 试验数计 N，与「失败计入 N」不可同时成立（复审 P2-2） | 声明多一个字段；调用方需同时提供两个数，且 `n_trials <= n_attempts` 由守卫强制 |
| **D-12** | **`n_attempts == 1`**（真无搜索）才免水印（`method="none_single_trial"`） | 默认免｜以 `n_trials == 1` 判单 trial（初稿） | A2 Notes 只说「N=1 或零离散**无需校正**（返回 μ）」，**不等于免水印**——免水印是本设计的产品决策（Step 4 复审 G② 归因订正）；初稿以 `n_trials == 1` 判定属 **fail-open**：「跑 20 个组合、19 个失败」会被放行（Step 4 复审 P1-2） | 手工单次回测仍需显式构造上下文才能免水印（诚实但不便）；`n_attempts>=2 & n_trials==1` 保留水印（分支 3） |
| **D-13** | 范围守卫写死：不改 `batch_backtest`、不实现 PBO/CSCV/p 值族、不引第三方运行时依赖、walk-forward 不自动登记 | 本批顺带接 batch 自动登记 | batch 需两阶段回填（搜索结束才知全部 Sharpe），与引擎 per-run 声明模型冲突；本批先把能力 + 契约 + 报告做实 | 普通用户暂不能自动获得校正 → 登记 **O-1** |
| **D-14** | 零新增依赖（numpy / scipy）；**不出测试期对拍门** | statsmodels 做 Holm（本批不用）｜引入 skfolio | 本批不用 p 值族；DSR 只需 `scipy.stats`（`pyproject.toml:30` 已有）。skfolio **未安装**，且 N-7 禁 `core` 内 import，故「Step 9 与 skfolio 逐位对拍」**没有落地路径**（Step 4 复审 P2-5） | 数值锚定改为 **§11 G9 仓内手算样例对拍**（闭式小样本，可重放）；外部公式一致性只做到「与 skfolio 文档公式逐项静态对照」，**不声称运行时对拍** |

---

## 9. 观察项与遗留（O-1..O-6）

| # | 内容 | 处置 |
|---|---|---|
| **O-1** | `batch_backtest` 自动登记 trials（两阶段回填 + `n_attempts` 统计 + 失败 trial 归类） | 另批；本批零改动（N-1） |
| **O-2** | **逐条试验明细**（每条 trial 的 Sharpe、失败原因）不落盘：`TrialsContext` 只带 6 个标量，随 `manifest.config` 落盘（Step 4 复审 P1-1 订正——初稿「不落盘」表述失真）；细粒度 ledger 与并发写 / 重复计数 / 写失败口径（G-11/G-12/G-14）。**Step 10 审计 P2-5 补记**：① `n_attempts` / `n_trials` / σ 全部**由调用方自报**，本批无独立核对（谎报即免水印，见 §3.1 披露）；② 审计链**已闭合**但不完整——σ/μ/N 可从 `manifest.json` 的 `config.trials` 取回并重算 SR0（E2 探针：`config.trials` 为 6 键 dict，重算 SR0 与 `additional_info["trials"]["sr0"]` **逐位相等** 0.031491966026915），而 `additional_info["trials"]` 只含 7 键汇总（不含 σ/μ），第三方须读 manifest 才能复核 | 另批；本批第三方可验证 DSR 计算（读 manifest 取 σ/N），但**不能重算逐条试验统计**（μ/σ 的可信度依赖调用方） |
| **O-3** | 有效独立试验数（试验相关性修正）：**A2 / A3 同库两页（单源，非双源，Step 4 复审 P2-3 订正）** 提示可传有效试验数 | 另批；本批按独立试验计数（可能偏保守） |
| **O-4** | p 值族（Holm/BH）与 DSR 并列声明 | 另批 |
| **O-5** | walk-forward 各折登记为同一 `search_id` 下的 trial | 另批（N-8 守卫） |
| **O-6** | DSR 原文（Bailey & López de Prado 2014）付费墙未回读；**公式口径来自 skfolio 官方文档（单源，非独立第二源）** | **Step 4 复审 P2-5 订正承诺**：不再声称「Step 9 与 skfolio 运行时对拍」（skfolio 未安装 + N-7 禁 import，无落地路径）。改为：① 与 skfolio **文档公式逐项静态对照**（已做，附公式）；② **§11 G9 仓内手算样例对拍**（闭式小样本，可重放）；Step 10 如实披露「公式来源单一实现文档，未回原文」 |

---

## 10. 范围守卫（N-1..N-8；机械可检）

| # | 守卫 | 判据 |
|---|---|---|
| N-1 | `batch_backtest/` 零 diff | `git diff --stat -- batch_backtest/` 空 |
| N-2 | `core/manifest.py` 零 diff（schema 不升版） | `git diff --stat -- core/manifest.py` 空 |
| N-3 | `pyproject.toml` / `uv.lock` 零 diff | `git diff --stat` 两文件空 + `uv lock --check` exit 0 |
| N-4 | `tests/golden/` 零 diff + golden 25 零重录 | `git diff -- tests/golden/` 空 + `-k golden` 25 passed |
| N-5 | `core/metrics.py` 零 diff（`METRICS_METHOD` 6 键不变） | `git diff --stat -- core/metrics.py` 空 |
| N-6 | 不实现 p 值族 / PBO / CSCV | `core/` 内 `multipletests\|pbo\|cscv` grep 零命中 |
| N-7 | 不引第三方运行时依赖 | `skfolio\|deflated_sharpe\|mlfinlab` import 零命中 |
| N-8 | `core/walk_forward*.py` / `core/lifecycle.py` 零 diff | `git diff --stat` 空 |

---

## 11. 门禁目标（Step 9 实测 / Step 10 独立重跑）

| ID | 门禁 | 基线 | 目标 |
|---|---|---|---|
| G1 | collect | 1943 | **1959**（+16） |
| G2 | 本批用例 | — | **16 passed** |
| G3 | 全量 | 1942 passed + 1 skipped | **1958 passed + 1 skipped** |
| G4 | mypy | 171 files 0 | **172 files 0**（+`core/trials.py`） |
| G5 | black | 369 unchanged | **371 unchanged**（369 + `core/trials.py` + 新测试文件，各 1；Step 8 复审 Q4 订正） |
| G6 | lint-imports | 3 kept, 0 broken | **3 kept, 0 broken** |
| G7 | `uv lock --check` | exit 0 | **exit 0** |
| G8 | coverage | 90.41% | **≥85%** |
| **G9** | **手算对拍（新增，Step 4 复审 P2-5）**：`expected_max_sharpe_ratio` / `PSR` / `DSR` 与闭式小样本（N=2、SR 已知、正态 + 已知偏度峰度）逐值比对，参数与期望值写入测试文件注释 | — | **G9 passed**（仓内可重放，不依赖第三方） |

---

## 12. Step 4 复审记录（2026-12-15 执行）

> **复审形态**：独立 agent **只读**（无 Edit/Write、无 git 写操作），自写数值探针（`%TEMP%\up051b8_step4\`）复核公式与口径，逐条回读 9 处契约锁原文，并扮演反方。
> **契约文件位置**：`F:\Spec_Workflow\SPEC_PROCESS.md`（**仓外**，仓内不存在——复审 P3-4 提示无法在仓内解析，故 §0 已内联 ADR-0010 三问全文）。
> **结论**：**PASS-WITH-COMMENTS**（**0 阻断 / 4 P1 / 6 P2 / 5 P3**，全部已落回本文件）。
> **异质性披露**：复审为子代理新会话，与设计侧**同模型基座**——只消除记忆污染，未消除同分布盲区；真独立性仍待人工判。

### 12.1 复审复核读数（供第三方重放）

| 复核项 | 复审读数 | 对本设计的影响 |
|---|---|---|
| `Z⁻¹(1-1/1)` | `-inf`；N=1 σ=0.5 无守卫 → `-inf`；N=1 σ=0 无守卫 → `nan`；`PSR(-inf) = 0.0`（**有限值**，会被误判为有效 DSR） | INV-4 / T-2 改为「守卫必须先于公式求值」 |
| Pearson vs excess kurtosis | 正态样本 `fisher=False → 3.1230` / `fisher=True → 0.1230`；误用 excess 时 `sr=0.5` 的标准化因子偏差 **9.5%** | 确认 `fisher=False` 正确；`TRIALS_METHOD` 补「Pearson（正态=3）」 |
| `trial_sharpe_ratio_std` 的 ddof | `SR₀(ddof=0)=0.025988` vs `SR₀(ddof=1)=0.036752`（差 **41.4%**） | 口径写死为 **ddof=0（总体）** 并锁进测试 |
| per-period vs 年化 | `per-period×√252 = -0.0269` vs `metrics.sharpe_ratio = -0.3060` | `TRIALS_METHOD` 注明「非 `METRICS_METHOD.sharpe_ratio`」 |
| returns 去重影响 | 去重 keep last `T=58` vs 不去重 `T=62`（T 虚增 4） | 抽 `snapshot_returns` 公开函数（`core/trials.py`），多入口共用 |
| `TrialsContext` 落盘体积 | N=2000 → **27898 B**；N=5000 → **72284 B**（且 `dump_layers_dir` 存在时写双份） | `TrialsContext` 改 6 标量；D-3 事实订正 |
| scipy.stats 边际 import | `import core.portfolio` 后 `scipy.stats` 已在 `sys.modules`；`import core.engine_v2` 亦已加载，边际耗时 `0.0000s` | ADR-0010 ③「未激活副作用=0」成立，不违规 |

### 12.2 问题清单与落回状态

| 编号 | 级别 | 复审证据 | 处置 | 落回位置 |
|---|---|---|---|---|
| **P1-1** | P1 | `engine_v2.py:2515-2516` → `manifest.py:222` + `:53-57` 递归序列化；探针 N=5000 → 72 KB | **已落回**：`TrialsContext` 由「全量数组」改为 **6 标量汇总**；D-3 / O-2 / §3.4 事实订正（初稿「不落盘」失真） | §3.1 / §3.4 / D-3 / O-2 |
| **P1-2** | P1 | 判定表初稿用 `n_trials == 1` 判单 trial；「跑 20 个组合、19 个失败」会被放行 | **已落回**：判据改 **`n_attempts == 1`**；新增分支 3（`insufficient_trials` → False）；D-12 / T-8 / T-12 同步 | §3.1 判定表 / D-12 / §5 |
| **P1-3** | P1 | `test_a13_research_watermark.py:199-205` 断言 `generate_report` 恰 5 参数；§3.3 计划加第 6 关键字 | **已落回**：§6 补 **L10**；本步（Step 4）读数破锁面「2 处 → **3 处**」（L3 / L6 / L10）；**Step 6 复审补出第二处 L10，终值 4 处（见 §6 非弱化判据）**；T-15 纳入 | §6 / §5 T-15 |
| **P1-4** | P1 | `engine_v2.py:2364-2370` 调 `generate_report` 未传 trials；`grep build_validation_declaration` 仅 `engine_v2.py:2438` | **已落回**：§3.4 明确该调用补 `trials_context=self.cfg.trials`；G-15 闭合点写明 | §3.4 |
| **P2-1** | P2 | ddof 敏感度 41.4%（见 12.1） | **已落回**：`trial_sharpe_ratio_std` 口径写死 ddof=0 并进 `TRIALS_METHOD` / T-6 | §3.1 / §5 |
| **P2-2** | P2 | L6 初稿只写「8 种组合」，矩阵欠定义且未要求保留精确形态断言 | **已落回**：§6 写出 **8 行真值表**，并要求 `(T,T,T)` 保留 `text=None` / `reasons_text=[]` 精确形态 | §6 |
| **P2-3** | P2 | O-3 写「A2/A3 均提示」，而 RESEARCH §5 标 K-4 为**单源** | **已落回**：O-3 改为「同库两页（单源）」 | O-3 |
| **P2-4** | P2 | D-4 引 K-7（标 `[无外部锚点-自证]`）未加限定 | **已落回**：D-4 明确「本仓自证、无外部锚点」 | D-4 |
| **P2-5** | P2 | O-6 承诺「Step 9 对拍」，但 skfolio 未安装 + N-7 禁 import + §11 无对拍门 | **已落回**：删除运行时对拍承诺；新增 **G9 仓内手算对拍**；D-14 同步 | O-6 / §11 G9 / D-14 |
| **P2-6** | P2 | `analytics.py:134-137` 的 dedup+pct_change 只在 `if benchmark_returns is not None` 分支内；engine 无法复用 | **已落回**：§3.3 抽 `snapshot_returns` **公开函数**（Step 8 Q3 订正：原写私有 helper）；INV-7 增「同 returns、同 T」 | §3.3 / INV-7 / T-14 |
| **P3-1** | P3 | skfolio DSR 页「using `trial_sharpe_ratio_mean=0.0`」；DESIGN 归因「A2：单试验返回 μ=0」不精确 | **已落回**：判定表分支 2 的 `sr0=0.0` 归因改指 **A3 的 μ≡0 调用约定** | §3.1 判定表 |
| **P3-2** | P3 | per-period 与 `metrics.sharpe_ratio` 量级差（见 12.1） | **已落回**：`TRIALS_METHOD` 注明「非 `METRICS_METHOD.sharpe_ratio`」 | §3.1 |
| **P3-3** | P3 | `fisher=False → 3.1230` | **已落回**：写明「Pearson kurtosis（正态=3）」 | §3.1 |
| **P3-4** | P3 | 仓内与用户目录均无 `SPEC_PROCESS*` | **已部分落回**：§12 顶部写明契约文件在 `F:\Spec_Workflow\`；§0 已内联三问全文（可接受） | §12 / §0 |
| **P3-5** | P3 | T-2 只测 N=1 且 σ=0，未测 σ>0 | **已落回**：T-2 增「N=1 且 σ>0 → 仍返回 μ」 | §5 T-2 |

### 12.3 归因扭曲（单列）

| # | 初稿表述 | 复审判定 | 订正 |
|---|---|---|---|
| ① | D-2「年化值不供给 γ₃/γ₄ 与 T（A4 Notes + F-12）」 | **部分错归**：A4 Notes 只写「per-period」与 NaN 规则，未提「不能由年化反推」 | 改归 **本仓 F-12 + 本设计推论**，A4 仅承担「必须 per-period」 |
| ② | D-12「A2 Notes：N=1 或零离散无需校正」→ 直接推出免水印 | **语义放大**：A2 是数学退化结论（返回 μ），「免水印」是产品决策 | D-12 明确区分「无需校正」（A2）与「免水印」（本设计决策） |
| ③ | O-6 把 skfolio 当公式唯一规范源，D-14/R-4 又依赖「与第三方对拍」 | **自相矛盾 + 无落地路径** | O-6 改为「静态公式对照 + 仓内 G9 手算对拍」；D-14 删除运行时对拍 |

### 12.4 反方三点结论（复审判定）

- **H1**：仅做 DSR 就置 `MULTIPLE_TESTING_SUPPORTED=True` **仍属轻度命名虚报**，D-5 `method` + D-7 文案只能降低不能消除；因 R-6 回退点存在、爆炸半径限于 3 处代码/测试，**不构成阻断**。
- **H2**：人可见文本**不误导**（`reasons_text` 走改写后文案，无「不支持」字样）；误导面仅机器串 `"multiple_testing_unsupported"`，全仓除 `validation.py` 与 2 个测试外无消费者 → **可接受**，但须在 docstring 明示「该键表示未应用或不具备」。
- **H3**：D-3 初稿前提本身不成立（context 会落盘）→ 已改为「标量进 manifest、明细不落盘」，冲突消解。

### 12.5 放行判定

- **D-1..D-14 三元组 14/14 具备**（复审 §A），其中 D-1 / D-7 的代价已由「范围声明」改写为「真代价」；
- **ADR-0010 三问 3/3 回答**，`scipy.stats` 边际 import 经探针证明净副作用为 0；
- **契约锁 9 条**判定全部属实，漏记的 L10 已补，破锁面据实改为 **4 处**（Step 4 结论为 3 处；Step 6 复审补出第二处 L10 `test_o_a13_1_benchmark_link.py:278-285` 后订正，见 §6）；
- **判定表**由 5 行扩为 7 行，初稿的 fail-open 与零离散缺口已闭；
- **放行 Step 5**：4 P1 全部落回本文件，无需回 Step 3 重做设计。
