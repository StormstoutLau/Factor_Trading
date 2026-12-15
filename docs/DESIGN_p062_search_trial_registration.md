# DESIGN — P-062：search 自动登记 + trial ledger（Step 3）

> **批次**：P-062（承接 U-P051b-8 的 O-1 / O-2）
> **日期**：2026-12-15
> **状态**：**Step 3-4 完成**（2026-12-15）。D-1..D-14 / INV-1..INV-12 / T-1..T-16 / L1..L10 / R-1..R-6 / N-1..N-8 定稿；承接 Step 2 复审输入 4 项（幂等语义仓内自定 / manifest run_id 保持 / 哈希输入定义 / G-5 opt-in 残余声明）；Step 4 反方复审 **PASS-WITH-COMMENTS**（0 P1 / 6 P2 / 6 P3 全落回 §12：内存预算 / sanitize / schema 统一 / 错误归类定义 / factors 路径 / summary 键集；归因扭曲 0；覆盖缺口 10 项并入既有 16 例）→ 可放行 Step 5；Step 6 复审修正 §3.1 backfill 形态为扁平（IMPL §12 F-1）；Step 8 补列 §9 O-9（编号悬空修复，CHECKLIST §11）；批次关闭（Step 1-10 完成）：Step 10 补 O-8 隔离失效披露（F-R5-1 / IMPL DV-8）；feat `773d1b9` / CI run `49576717858` 六 job 全绿，见 [CHECKLIST §12](CHECKLIST_p062_search_trial_registration.md)。
> **上游**：[RESEARCH_p062](RESEARCH_p062_search_trial_registration.md)（Step 2 **PASS-WITH-COMMENTS** 0 P1 / 2 P2 / 4 P3 全落回，§11）
> **下游**：[IMPL](IMPL_p062_search_trial_registration.md)（Step 5-6）→ [CHECKLIST](CHECKLIST_p062_search_trial_registration.md)（Step 7-10）
> **基线**：`b10fa63`；collect **1959** / 全量 **1958 passed + 1 skipped** / mypy **172 files 0** / black **371** / lint **3 kept** / lock exit 0 / coverage **90.42%** / golden **25**
> **档案位**：T1（Layer-1：`core/` 新纯函数模块 + `batch_backtest/` 行为变更（opt-in）+ 引擎回填 seam）
> **契约**：SPEC_PROCESS L133（每个关键决策写 **被拒绝的替代方案 + 拒绝理由 + 代价**；新增面过 ADR-0010 三问）｜L512-516（三问全文内联于 §0）

---

## 0. ADR-0010 三问（新增面准入）

| 问 | 答 |
|---|---|
| **① 放哪层？** | **Layer-1**：新增 `core/trial_ledger.py`（纯函数 + 显式 I/O 方法）+ `batch_backtest/engine.py` 行为变更（opt-in）+ `core/engine_v2.refresh_results` 公开 seam。不改服务层、不改 `core/` 计算核语义。 |
| **② 激活条件？** | 调用方**显式**传 `search=SearchOptions(...)`（`run_param_grid` / `run_factors` / `run_all_factors`）。**无触发即不实现**：不建 ledger、不隔离目录、不注入 `TrialsContext`、不二次生成结果。 |
| **③ 未激活副作用 = 0？** | 文件系统：零 ledger / 零新目录 / 产物路径逐字不变；行为：声明 6 键默认形态、水印 `required=True`、`report_data` 4 键、`additional_info` 无 `trials` 键；性能：一次 `SearchOptions is None` 判断。**模块级 `import core.trial_ledger` 存在**，但该模块只含标准库 + `core.trials.TrialsContext`，import 本身零 I/O、零全局状态、零网络（如实披露，不是「不 import」）。 |

---

## 1. 目标与范围（对 RESEARCH §1 的**落地收敛**）

### 1.1 目标

让「我试了多少次」由系统测量而非调用方自报：

1. `batch_backtest` 三入口在**启用搜索登记**时产出 `search_id` / `n_attempts`（含失败）/ `n_trials`（有效）/ trial per-period Sharpe 的 μ 与 σ（ddof=0）；
2. 搜索结束后**两阶段回填**：每条成功 run 的声明 / 水印 / txt / CSV / manifest 全部按同一 `TrialsContext` 刷新；
3. 逐条 `TrialRecord` 落盘（JSONL 主档 + CSV 视图 + summary），失败可分类、可回读；
4. 每条 trial 独立产物目录，杜绝「后跑覆盖前跑」。

### 1.2 范围内

- `core/trial_ledger.py`（新）：`SearchOptions` / `TrialRecord` / `TrialLedger` / `compute_trial_stats` / `param_fingerprint` / `data_fingerprint`；
- `batch_backtest/engine.py`：`run_param_grid` / `run_factors` / `run_all_factors` 增关键字 `search`，两阶段执行 + 回填；
- `core/engine_v2.py`：新增公开 `refresh_results(*, trials_context)`；`_generate_results` 保存并复用 `run_id` / `started_at` / `finished_at`；
- `core/manifest.py`：`build_manifest(..., run_id=None)` 加法式关键字；
- 新测试 `tests/test_p062_search_trial_registration.py`（**16 例**）。

### 1.3 明确不在范围（见 §10 范围守卫）

U-P051b-11（嵌套 walk-forward / purge / embargo / 稳健分）；O-3 有效独立试验数（相关性修正）；O-4 p 值族；O-5 walk-forward 折登记；O-6 DSR 原文；O-7 README 徽章；PBO/CSCV；并发写（`max_workers` 接线）；搜索续跑（resume）；`core/trials.py` 数学面；`core/validation.py` 语义；P-046d；O-OA13-1..6；U-VR-1/2/4；U-UI-2..4。

---

## 2. 架构与改动面

| 文件 | 动作 | 规模（预估） | 说明 |
|---|---|---|---|
| `core/trial_ledger.py` | **新建** | ≈ 300 行 | 纯函数 + 显式 I/O（`append` / `finalize`）；不依赖 engine / analytics / batch |
| `batch_backtest/engine.py` | 改 | +160 / −20 | `search` 关键字 + `_run_search` 两阶段编排 + `_prepare_trial_config` |
| `core/engine_v2.py` | 改 | +45 / −6 | `refresh_results` 公开 seam；manifest 三元组（run_id / started_at / finished_at）保存复用 |
| `core/manifest.py` | 改 | +6 / −2 | `build_manifest(..., run_id=None)` 加法式关键字 |
| `tests/test_p062_search_trial_registration.py` | **新建** | ≈ 560 行 / 16 例 | T-1..T-16 |
| `CHANGELOG.md` / `docs/CODE_WIKI.md` | 改 | — | DOC1 / DOC2 |

**数据流（启用登记时）**

```
run_param_grid(grid, search=SearchOptions(...))
  │
  ├─ 0. search_id 解析（显式 or  auto = f"{prefix}-{utc:%Y%m%dT%H%M%S}-{fp[:8]}"）
  │     └─ fp = param_fingerprint(grid, data_fingerprint(cfg))     ← 防「同 id 异数据」(P3-3)
  ├─ 1. 第一遍：逐组合真实跑（每组合 output_dir = base/<search_id>/<param_id>）
  │     ├─ 成功 → 保留 engine 引用 + 记 per-period Sharpe + ledger.append(record)
  │     └─ 失败 → ledger.append(failed, error_kind)  ← 计入 n_attempts，不计入 n_trials
  ├─ 2. 汇总：μ / σ(ddof=0)，只取「成功且 Sharpe 有限」的 trial
  ├─ 3. 分支：
  │     ├─ n_trials == 0 → 不注入（跳过回填）+ 水印保留 + summary.status="skipped_no_valid_trials"
  │     ├─ n_trials >= 1 → ctx = TrialsContext(search_id, n_attempts, n_trials, μ, σ)
  │     │     └─ 每条成功 run：engine.refresh_results(trials_context=ctx)（保留 run_id / 时间戳）
  │     └─ 回填异常 → 保留原产物 + ledger 标 backfill_failed（不静默）
  └─ 4. ledger.finalize()：trials.csv + summary.json（含两代 manifest 哈希）
```

---

## 3. 模块设计

### 3.1 `core/trial_ledger.py`（新增）

```python
SEARCH_STATUS = ("completed", "skipped_no_valid_trials", "failed")
# SEARCH_STATUS 赋值条件（Step 4 C-7 落回）：
#   completed              = finalize 成功写盘
#   skipped_no_valid_trials = n_trials == 0（D-4 跳过注入）
#   failed                 = finalize 前异常中止（含 ledger OSError / 回填层中止）；
#                            此时 summary.json 可能缺失，逐条 record 仍可辨
TRIAL_STATUS = ("success", "failed")
ERROR_KINDS = ("exception", "no_snapshots", "invalid_returns", "unknown")
# ERROR_KINDS 赋值条件（Step 4 C-7 落回；仅失败或成功但无效的 record 携带）：
#   no_snapshots     = RuntimeError 且消息含「未产生任何组合快照」
#   exception        = 其余一切异常（兜底主类；本批 except Exception 全归此类）
#   invalid_returns  = run 成功但 per_period_sharpe 为 NaN（零离散 / 有效样本 <2 / 非有限）
#                      → record.status 仍为 "success"、sharpe=None，仅不计入 n_trials（D-3）
#   unknown          = 预留兜底（本批不触发；保留常量位以稳定枚举）
BACKFILL_STATUS = ("applied", "skipped", "failed")
# skipped = 该 trial 成功但 ctx 未注入（仅 n_trials == 0 场景下出现，D-4）

@dataclass(frozen=True)
class SearchOptions:
    search_id: str | None = None      # None → 自动生成
    ledger_dir: Path | None = None    # None → cfg.output_dir
    isolate_outputs: bool = True      # True → base/<search_id>/<param_id>
    prefix: str = "search"
    resume: bool = False              # 本批仅支持 False（True → NotImplementedError）

@dataclass(frozen=True)
class TrialRecord:
    search_id: str
    param_id: str
    params: dict[str, Any]           # 已 JSON 归一（np 标量 → python）
    status: str                       # TRIAL_STATUS
    sharpe: float | None              # per-period；失败/非有限 → None
    error_kind: str | None            # ERROR_KINDS
    error_message: str | None
    param_applied: bool               # F-09 静默跳过的登记（U-4）
    param_fingerprint: str            # 短哈希（同参同指纹）
    output_dir: str | None
    started_at: str                   # ISO 秒
    finished_at: str

def data_fingerprint(cfg: Any) -> str:
    """对 cfg 的数据文件（close/open/high/low/adj/suspend/st/industry/factor_files/mktcap）
    **按内容 sha256** 汇总；缺失文件记 "<missing>"。用于 search_id 短哈希，防「同 id 异数据」。"""

def param_fingerprint(params: Mapping[str, Any], *, data_fp: str = "") -> str:
    """sha256(规范化 JSON{params, data_fp})[:12]。规范化 = sort_keys + 不可 JSON 值 → repr。"""

def compute_trial_stats(sharpes: Sequence[float]) -> tuple[float, float]:
    """返回 (mean, std_ddof0)。规则：先剔除 NaN/inf；空 → (0.0, 0.0)；
    单样本 → (x, 0.0)；否则 (mean, std(ddof=0))。与 TrialsContext 口径一致（INV-3）。"""

class TrialLedger:
    def __init__(self, search_id: str, ledger_dir: Path) -> None: ...
    def append(self, record: TrialRecord) -> None:      # 追加一行 JSONL（flush）
    def records(self) -> list[TrialRecord]: ...          # 回读（T-1）
    def finalize(self, *, n_attempts: int, n_trials: int,
                 mean: float, std: float, status: str,
                 backfill: Mapping[str, Any]) -> Path:   # 写 trials.csv + summary.json
        ...
```

- 文件布局（`ledger_dir`）：`trials.jsonl`（append-only）→ `trials.csv`（人读视图，finalize 时由 jsonl 重建）→ `summary.json`（汇总 + `backfill[param_id] = {status: applied|skipped|failed, error: str|None, manifest_sha256_pre: str|None, manifest_sha256_post: str|None, input_fingerprint_pre: str|None, input_fingerprint_post: str|None}`——**schema 以此为唯一真值源**（Step 4 C-5 落回；Step 6 F-1 由 `backfill.per_trial[...]` 嵌套改扁平，与 T-9 记法 / IMPL §3.2(d) 骨架一致），§2 流程图与 T-9/T-11 引用此形态）。
- **summary.json 键**（Step 4 C-6 落回）：`search_id` / `n_attempts` / `n_trials` / `n_success_but_invalid`（成功但 Sharpe 非有限的计数）/ `trial_sharpe_ratio_mean` / `trial_sharpe_ratio_std` / `status` / `backfill` / `created_at`。
- **两代 fingerprint 可回读（Step 4 C-12 落回）**：`input_fingerprint_pre/post` 为**值本身**（非仅文件哈希），第三方无旧拷贝也可比对两代指纹；`cfg.write_manifest is False` 时四项 manifest 字段全 `None`（**不伪造**）。
- **重复检测（D-7）**：`TrialLedger.__init__` 时若 `ledger_dir` 下已存在 `trials.jsonl` **或** `summary.json` → `ValueError`（不静默追加/覆盖；崩溃残留同样拒绝，避免半个 search 混写）。
- 依赖方向：`trial_ledger → core.trials`（仅 `TrialsContext` 类型注解）；**不** import `engine_v2` / `analytics` / `batch_backtest`（防循环，INV-10）。
- 错误处理：`append` / `finalize` 的 `OSError` **向上抛**（由 batch 层决定降级），不在本模块静默吞。

### 3.2 `batch_backtest/engine.py`

```python
def run_param_grid(self, param_grid, *, search: SearchOptions | None = None,
                   **engine_kwargs) -> dict[str, Any]
def run_factors(self, factor_names, *, search: SearchOptions | None = None,
                **engine_kwargs) -> dict[str, Any]
def run_all_factors(self, *, search: SearchOptions | None = None, **engine_kwargs) -> dict[str, Any]
```

- `search is None` → **走现有代码路径，逐字不变**（INV-1）；`search` 非 None → `_run_search(units, search, engine_kwargs)`。
- `units` 抽象：`[(param_id, params, cfg_factory)]`；`run_param_grid` 用 `product(*param_values)` 生成（复用现 `param_id` 规则），`run_factors` 用因子名 + `_create_factor_config`。
- `_prepare_trial_config(cfg, search, search_id, param_id)`：**绝对重设**（非追加）——`cfg.output_dir = base_dir / search_id / param_id` + `mkdir(parents=True, exist_ok=True)`，其中 `base_dir = cfg.output_dir`（进入本函数前的原值）。**factors 入口同理**（Step 4 C-9 落回）：启用 search 时 `_create_factor_config` 的 `output_dir / factor_name` 追加逻辑被本函数取代，三入口统一为 `base/<search_id>/<param_id>`（因子批的 `param_id = sanitize(因子名)`），与 T-15 预期一致；不隔离时（`isolate_outputs=False`）保留原 `output_dir`（G-5 残余，见 O-6）。
- **param_id sanitize（Step 4 C-4 落回）**：`_sanitize_token(token)` = 非 `[A-Za-z0-9._-]` 字符替换为 `_`；若发生过替换则追加 `~` + `sha256(原 token)[:8]` 防碰撞。网格片段 `f"{k}={v}"` 与因子名**均过此规则**——防 `/` 目录逃逸与 Windows 保留字符（如 `:`）令 `mkdir` 失败被误归 `exception`。`results` 字典键仍用 sanitize **前**的原始 param_id（显示层不变），仅路径用 sanitize 后的 token。
- **内存预算（Step 4 C-1 落回）**：启用登记时保留全部成功 engine 引用——不传 `shared_dm` 时每 engine 自建 `DataManager`（≈ 一份全量数据），N 组合 = N × 数据集；**大批量网格必须传 `shared_dm`**（此时为 N × (snapshots + trades + cfg deepcopy)）。本批**不强制**（不拒无 shared_dm 的大网格），登记 O-7；docstring 警告 + ledger `summary` 不承载内存信息。
- `param_applied` 判定：`_apply_params` 返回未命中的键集；非空 → `logger.warning` + `param_applied=False`（**不 fail-fast**，D-8）。
- 第一遍：`engine = BacktestEngineV2(cfg, ...)` → `setup()` → `run()`；成功后 `snapshot_returns(engine.tracker.get_snapshots())` → `per_period_sharpe(..., risk_free_rate_per_period=cfg.risk_free_rate / ANNUALIZATION_DAYS)`（复用 `core.trials` 口径与 `core.metrics.ANNUALIZATION_DAYS`，**不硬编码 252**）。**保留 engine 引用**（回填需要）。
- 失败：`except Exception as exc` → `error_kind="exception"` + `error_message=str(exc)`；`no_snapshots`（`RuntimeError` 且消息含「未产生任何组合快照」）单独归类。
- 回填：`results[param_id] = engine.refresh_results(trials_context=ctx)`；逐条 try/except，失败 → `backfill[param_id] = {"status": "failed", "error": ...}`，**不中断其他 trial**。
- `self.results.update(results)` 语义保持（INV-8）；新增 `self.last_search: SearchSummary | None`（只读视图：`search_id` / 计数 / ledger 路径），供调用方查询——**契约（Step 4 C-11 落回）**：`last_search` 为「最近一次**启用 search** 的 run_* 调用」的视图，多次调用互相覆盖（不累积、不进 `results` 键集）；`search=None` 调用**不清空**上一值。不写入 `results` 键集。
- ledger 写失败：`OSError` → `logger.error` + 抛 `RuntimeError`（**不静默**，D-9 反向：登记本身是承诺，失败即中止并保留已写产物）。

### 3.3 `core/engine_v2.py`

```python
def refresh_results(self, *, trials_context: TrialsContext | None = None) -> dict[str, Any]:
    """以新 trials 上下文重新生成结果与产物（P-062 搜索回填）。

    - ``trials_context`` 非 None → 覆盖 ``self.cfg.trials``；None → 沿用现有；
    - **保留** 首次写盘的 ``run_id`` / ``started_at`` / ``finished_at``（P2-2：防引用链断裂）；
    - 返回与 ``run()`` 同形的 results（6 键，F-11）；
    - 前置：``_generate_results`` 已成功过一次（否则 RuntimeError）；
    - **边界（Step 4 C-3 落回）**：本方法不意图与后续 ``run()`` 混用——refresh 覆盖
      ``self.cfg.trials``，而 ``run()`` 会重置 manifest 三元组并重跑回测（新 run 被记入
      旧 search ctx 属语义泄漏）。refresh 后再 run() 的行为**未定义**，docstring 显式声明。
    """
```

- 新增实例状态：`_manifest_run_id: str | None` / `_manifest_started_at: datetime | None` / `_manifest_finished_at: datetime | None`。**`run()` 开头重置为 `None`**（新一次回测 = 新 run_id）；`refresh_results` **不重置**（复用上一代）。
- `_generate_results` 内 `build_manifest(...)` 增 `run_id=self._manifest_run_id`；`started_at=self._manifest_started_at or self._run_started_at or finished_at`；`finished_at=self._manifest_finished_at or finished_at`；写盘成功后回填上述三元组。
- `refresh_results` 只做「设 ctx + 调 `_generate_results`」，不重跑回测、不动 tracker / executor；`_generate_results` 的其余语义（报告 / 声明 / 水印 / manifest）逐字复用 → 避免第二处真值源（INV-2）。

### 3.4 `core/manifest.py`

```python
def build_manifest(cfg, *, data_dir, data_files, caliber, started_at, finished_at,
                   outputs=None, benchmark=None, repo_root=None,
                   run_id: str | None = None) -> dict[str, Any]:
    ...
    "run_id": run_id or str(uuid.uuid4()),
```

- 默认 `None` → 现行为逐字不变（`test_manifest` / `test_a15_a21_a22` 零改动，L6）。
- 回填时由引擎传原 `run_id`；`input_fingerprint` 因 `config.trials` 变化而变——**这是语义正确的**（配置确实变了），两代哈希由 ledger 记录（P2-2）。

---

## 4. 不变式（INV-1..INV-12）

| # | 不变式 | 机械判据 |
|---|---|---|
| **INV-1** | **`search is None` = 零行为**：无 ledger 文件、`output_dir` 不变、声明 6 键默认、水印 `required=True`、`additional_info` 无 `trials`、txt/CSV 无「多重检验校正」节 | T-2 + T-14 + golden 零 diff |
| **INV-2** | 单真值源：回填复用 `_generate_results`（不另写声明 / 水印 / manifest 逻辑） | T-9 AST/grep + T-11 |
| **INV-3** | 统计口径：μ / σ 只取「成功且 Sharpe 有限」的 trial；σ 用 **ddof=0**；与 `TrialsContext` 校验一致 | T-3 + T-8 |
| **INV-4** | 计数分离：`n_attempts` = 实际执行组合数（含失败）；`n_trials` = 有效数；`n_trials <= n_attempts` | T-7 / T-8 |
| **INV-5** | `n_trials == 0` → **不注入**（不构造非法 ctx）+ 水印保留 + `summary.status="skipped_no_valid_trials"` | T-9 |
| **INV-6** | `n_attempts == 1`（单组合搜索）→ `none_single_trial` + `corrected=True` + 水印消失（真无搜索）；`n_attempts>=2 & n_trials==1` → `insufficient_trials` + 水印保留 | T-8 / T-15 |
| **INV-7** | 回填保真：`run_id` / `started_at` / `finished_at` 三次写盘逐字相同；manifest 除 `config.trials` / `input_fingerprint` 外键值不变 | T-11 |
| **INV-8** | 契约面不弱化：声明 6 键 / `report_data` 4 键 / `METRICS_METHOD` 6 键 / `KNOWN_LIMITATIONS` 5 条 / `generate_report` 6 参数 / `PerformanceAnalyzer.generate_report(self, output_dir)` / `results` 6 键 / `self.results` 合并语义 | T-14 + §6 |
| **INV-9** | 产物隔离：启用登记且 `isolate_outputs=True` → 每 trial 独立目录，manifest 各自参数正确（不再覆盖） | T-10 |
| **INV-10** | 依赖方向：`trial_ledger` 只依赖标准库 + `core.trials`；零新增第三方依赖 | T-16 + `lint-imports` |
| **INV-11** | fail-safe：失败 trial 不污染统计；回填失败保留原产物并显式登记；ledger 写失败中止并抛错 | T-8 / T-9 |
| **INV-12** | 幂等：同一 search 重复 `refresh_results` 结果逐字一致（声明 / 水印 / txt / manifest 的 trials 段） | T-12 |

---

## 5. 测试设计（T-1..T-16）

| ID | 用例 | 目标形态 |
|---|---|---|
| **T-1** | ledger 落盘与回读 | `TrialRecord` → `trials.jsonl` 一行；`records()` 回读逐字段相等；`finalize` 生成 CSV 头 + `summary.json` 键集 |
| **T-2** | 默认零行为（INV-1） | `search=None` 跑 2 组合：无 `trials.jsonl` / `summary.json`、产物仍在 `base`、声明 6 键默认、水印 `required=True` |
| **T-3** | 统计口径（INV-3） | 3 个 Sharpe（含 1 个 NaN）→ μ/σ 只按 2 个有限值算；σ 与 `np.std(ddof=0)` 逐位一致 |
| **T-4** | 指纹（P3-3） | 同参同数据 → 同指纹；改任一参数 → 变；改数据文件内容 → 变（`data_fingerprint`）；**缺失文件 → `<missing>` 参与 hash（不抛）** |
| **T-5** | `search_id` 生成/覆盖/重复 | None → `search-<UTC>-<8 hex>` 形态；显式值原样使用；重复（目录已有 `trials.jsonl` 或 `summary.json`）→ `ValueError`；`resume=True` → `NotImplementedError` |
| **T-6** | 成功路径（N≥2） | 2 组合全成功 → `n_attempts=2 / n_trials=2`；每条 `additional_info["trials"]` 7 键同 `search_id`；`method="dsr"`；`corrected=True`；水印 `required=False`；**含非法字符参数（`/` `:`）→ 目录安全、`results` 键仍为原始 param_id**；`run_all_factors` 为薄委托（1 例断言与 `run_factors` 同 record 集） |
| **T-7** | 失败口径（INV-4） | 注入 1 次异常 → `n_attempts=2 / n_trials=1`；ledger 失败行 `status="failed"` + `error_kind="exception"`；**`no_snapshots` 归类断言（RuntimeError 快照消息）；`param_applied=False` 断言（未命中键集非空 → warning + 登记不 fail-fast）**；`summary.backfill` 含两条（C-5 schema 逐键） |
| **T-8** | 不足/全失败/混合（INV-5/6） | `n_trials=1 & n_attempts=2` → `insufficient_trials` + 水印保留；全失败 → 无 `trials` 键 + 水印保留 + `skipped_no_valid_trials`；**混合场景（1 成功但零离散收益 → `invalid_returns` + Sharpe None + 1 失败）→ `n_success_but_invalid=1`、`n_trials=0` → 跳过注入**；`backfill` 中成功 trial 的条目 `status="skipped"` |
| **T-9** | 回填失败降级（INV-11） | monkeypatch `refresh_results` 抛错 → 原产物保留 + `summary.backfill[pid].status="failed"` + 其余 trial 仍完成；**ledger 目录预置 `trials.jsonl` → `ValueError`（D-7）；`_generate_results` 未跑过 → `RuntimeError`** |
| **T-10** | 产物隔离（INV-9） | `base/<search_id>/<param_id>/manifest.json` 均存在，且各自 `config.optimizer.target_count` 与参数一致；**`isolate_outputs=False` → 产物仍在 `base`（O-6 残余如实发生，后跑覆盖前跑）+ ledger `output_dir` 指向同一路径（可辨）**；**factors 入口路径 = `base/<search_id>/<factor>`（C-9）** |
| **T-11** | 回填保真（INV-7） | 回填前后 `manifest.run_id` / `timestamps` 逐字相同；`input_fingerprint` 变化被 `summary.backfill` 两代哈希记录；`write_manifest=False` 时两代哈希为 `None`（不伪造） |
| **T-12** | 幂等（INV-12） | 连续两次 `refresh_results` → `additional_info["trials"]` / 水印 / txt 段落 / **manifest 的 `config.trials`** 逐字相同；**PNG 显式豁免**：matplotlib 二进制含元数据，跨平台不保证逐字节一致 → 只断言文件存在且重新写盘（mtime 变化），不比对内容 |
| **T-13** | 单组合搜索（INV-6） | 1 组合 + `search` → `n_attempts=1` → `none_single_trial` + `corrected=True` + 水印消失 |
| **T-14** | 契约锁回归（INV-8） | 五文件全绿；`report_data` 4 键；`additional_info` 键集不新增（除 `trials`） |
| **T-15** | 因子批登记 | `run_factors([...], search=...)` 2 因子 → 同一 search 下 2 条 record；产物在 `base/<search_id>/<factor>` |
| **T-16** | 零依赖 + 依赖方向（INV-10） | `pyproject` / `uv.lock` 零 diff；`core/trial_ledger.py` AST 无 `engine_v2` / `analytics` / `batch_backtest` import |

---

## 6. 契约锁处置（L1..L10）

| # | 锁 | 位置 | 处置 | 理由 / 代价 |
|---|---|---|---|---|
| L1 | batch 6 例 | `tests/test_batch_backtest.py:59-105` | **保持** | 新增关键字默认 `None` → 旧调用逐字兼容 |
| L2 | 引擎 16 例（U-P051b-8） | `tests/test_u_p051b_8_trials_multiple_testing.py` | **保持** | 不改判定 / 声明 / 报告语义 |
| L3 | 八行真值表 + per-run 无 banner | `tests/test_a13_research_watermark.py:107-134,151+` | **保持** | `corrected` 语义未变 |
| L4 | 基准链路 13 例 | `tests/test_o_a13_1_benchmark_link.py` | **保持** | 零改动面 |
| L5 | 声明 10 键 / 6 键子字典 / 5 条限制 | `tests/test_validation_declaration.py:48,59,81` | **保持** | `core/validation.py` 零 diff |
| L6 | manifest schema `"1.1"` + 键集 + **run_id 默认唯一** | `tests/test_manifest.py:77-79,127-134,141`；`tests/test_a15_a21_a22_manifest_fingerprint.py` | **保持**（`run_id` 关键字默认 `None` → `uuid4()`；**不得**把默认改成「可复用」） | 仅加法式签名；`test_manifest.py:134` 断言「同输入两次构建 run_id 不同」——只有**显式传值**才复用，锁语义不变 |
| L7 | `generate_report` 6 参数 | `tests/test_a13_research_watermark.py:215-222`、`tests/test_o_a13_1_benchmark_link.py:278-286` | **保持** | 回填走 `_generate_results`，不改便捷函数签名 |
| L8 | `PerformanceAnalyzer.generate_report(self, output_dir)` | 同上两处 | **保持** | 不改分析器签名 |
| L9 | golden `_MONEY_PATHS` | `tests/test_golden_baseline.py:23-44` | **保持** | batch / ledger 不在 golden 面 |
| L10 | collect / black / mypy 计数 | §11 | **增量可对账** | +16 例 / +2 文件 / +1 mypy 文件 |

---

## 7. 回退点（R-1..R-6）

| # | 回退点 | 触发条件 | 回退动作 | 影响 |
|---|---|---|---|---|
| **R-1** | `refresh_results` 公开 seam | seam 被判定越权 | 改为 batch 层直接调私有 `_generate_results` | 可运行但破坏封装；IMPL 需登记 |
| **R-2** | ledger 双写（JSONL + CSV） | CSV 视图无消费方 | 仅保留 JSONL + summary | 人读性下降，程序面不变 |
| **R-3** | 产物隔离 | 用户依赖现有扁平目录 | `SearchOptions(isolate_outputs=False)` | G-5 覆盖风险复现（需声明） |
| **R-4** | σ 取 ddof=0 | `TrialsContext` 口径变更 | 改 `compute_trial_stats` 一处 | 与 DSR 口径可能不一致（须同步改 U-P051b-8 契约） |
| **R-5** | manifest `run_id` 复用 | 第三方按 run_id 去重冲突 | 传 `run_id=None` → 新 uuid | P2-2 引用链断裂（须在 ledger 显式登记） |
| **R-6** | 整个登记能力 | 批次回滚 | 不传 `search`（默认路径） | 回到 `b10fa63` 行为，零残留 |

---

## 8. 决策表（D-1..D-14；每条含被拒方案 + 拒绝理由 + 代价）

| # | 决策 | 被拒方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-1** | 回填 = **保留引擎 → `refresh_results` 二次生成**（B1a） | B1b 事后补 txt/manifest；B1c 预登记；B1d 两遍跑 | B1b 需在 batch 复制声明/水印/报告三处逻辑 → 第二真值源（破 INV-2）；B1c 未解决 fail-open；B1d 计算翻倍 | 保留 N 个引擎（内存 O(N)）；重写 charts（O-4） |
| **D-2** | ledger = **JSONL 主档 + CSV 视图 + summary.json** | 单 JSON 整体重写；仅 CSV | 单 JSON 崩溃即全损、并发差；仅 CSV 无法表达嵌套 `params` | 双写一致性需在 `finalize` 保证（由 jsonl 重建 CSV） |
| **D-3** | 计数 = `n_attempts` 含失败、`n_trials` 仅「成功且 Sharpe 非有限」 | 「所有成功即有效」 | 零离散 / 样本 <2 的成功 run 的 Sharpe 为 NaN，计入会污染 μ/σ 并虚增 N | `n_trials` 可能小于「成功数」；`summary.n_success_but_invalid` 计数（§3.1）；**RESEARCH B3「参数指纹唯一」子句不采纳（Step 4 C-10 落回）**——网格含重复参数值时 `param_id` 撞键 → `results` 按 dict 语义覆盖 + ledger 如实双记（`n_attempts` 反映实际执行数），batch 层**不去重**（静默去重会改变 attempts 语义），登记 O-8 |
| **D-4** | `n_trials == 0` → **跳过注入** | 放宽引擎守卫接受 `n_trials=0` | 会破 U-P051b-8 的 `1 <= n_trials` 契约（L2）与「未登记即保留水印」语义 | 全失败搜索无法自证，只能靠 ledger + 水印 |
| **D-5** | 产物隔离 **opt-in**（`isolate_outputs=True` 默认开启仅当传 `search`） | 一律隔离；一律不隔离 | 一律隔离破 INV-1（默认零行为）；不隔离则覆盖（G-5）使 ledger 指向不可回读 | 传 `search` 时目录层级 +2；旧脚本按扁平路径读产物需适配——**消费方核验（Step 4 落回）**：三入口全仓调用点仅 `batch_backtest/engine.py:32,35,42`（docstring 示例）+ `tests/test_batch_backtest.py:67`（no_db 用例），**无生产消费方**依赖扁平产物路径（E1 grep，2026-12-15） |
| **D-6** | `search_id` 自动生成 = `<prefix>-<UTC 秒>-<短哈希>`；短哈希 = `param_fingerprint(grid, data_fingerprint(cfg))[:8]` | 纯时间戳；纯随机 uuid；纯参数哈希 | 纯时间戳无法区分同参重跑与异参；uuid 不可读；纯参数哈希在同参不同数据时碰撞 | 搜索启动时需 hash 全部数据文件（O-3 成本） |
| **D-7** | 重复 `search_id` → **拒绝**（目录已有 `summary.json` 即 `ValueError`）；`resume=True` → `NotImplementedError` | 静默追加；静默覆盖 | 静默追加会重复计数（正是 K-2 要防的 fail-open）；静默覆盖毁掉前次审计链 | 中断后的续跑需人工换 id（O-1） |
| **D-8** | 参数未命中 → **不 fail-fast**，`param_applied=False` + warning | fail-fast | 会破既有批处理语义（`run_param_grid` 允许参数散落在 optimizer/rebalance/config 三层） | 网格可能含未生效参数（ledger 可查） |
| **D-9** | 回填失败 → **保留原产物 + ledger 标失败**；ledger 写失败 → **抛错中止** | 回填失败回滚整批；ledger 失败静默；**「降级为不登记继续跑」（Step 4 C-8 补列）** | 回滚整批改动面过大；静默则「已登记」承诺不成立；静默降级会产出「看似成功但未登记」的搜索产物，与 D-7 拒绝静默追加同向矛盾（审计承诺优先于沉没算力） | 部分 trial 已回填、部分未回填（summary 可辨）；中止时已沉没算力丢弃——补救路径 = `isolate_outputs` 产物仍在 + 换 `search_id` 重跑（O-1） |
| **D-10** | 回填**保留** `run_id` / `started_at` / `finished_at`；接受 `input_fingerprint` 变化 | 新 `run_id`；冻结 fingerprint | 新 run_id 使第三方引用链断裂（P2-2）；冻结 fingerprint 会让配置与指纹不符 | 同 run_id 对应两代 fingerprint（ledger 记录两代哈希） |
| **D-11** | `refresh_results` 复用 `_generate_results` 全流程（含 charts 重绘） | 只重写 txt/csv/manifest 的「轻量刷新」 | 需把 `_generate_results` 拆成两段 → 改动面翻倍且易漂 | O(N) 次图表重绘（O-4） |
| **D-12** | 入口形态 = 三入口关键字 `search=SearchOptions(...)`（默认 `None`） | 环境变量；全局开关；新类 `SearchEngine` | 环境变量不可见、难测试；全局开关破多实例隔离；新类重复 batch 逻辑 | 调用方需显式传参 |
| **D-13** | 不在本批实现：相关性修正 / p 值族 / 折登记 / 并发 | 顺手实现 | 各自需独立设计与数据面（O-3..O-5） | 独立性假设偏保守（N 高估 → 校正偏严） |
| **D-14** | `core/trial_ledger.py` 只依赖 `core.trials` + 标准库 | 复用 `core.manifest._jsonable` / `_sha256_file` | 私有符号跨模块复用会形成隐式契约 | 需在本模块内实现小型 JSON 归一与 sha256（≈15 行） |

---

## 9. 观察项与遗留（O-1..O-8）

| # | 内容 | 处置 |
|---|---|---|
| **O-1** | 搜索续跑（resume）：中断后同 `search_id` 恢复 | 本批拒绝（D-7）；登记后续批次 |
| **O-2** | 并发写 ledger（`max_workers` 当前串行） | 本批不接线；若将来并行需文件锁 |
| **O-3** | `data_fingerprint` 对大 pkl 的启动成本 | 每次搜索一次；大仓需缓存（未做） |
| **O-4** | 回填重绘 charts 的 O(N) 成本 | 接受（D-11）；大网格可后续做轻量刷新 |
| **O-5** | 有效独立试验数（相关性修正） | 不在本批（O-3 跨批） |
| **O-6** | `isolate_outputs=False` 时 G-5（覆盖）复现 | 显式声明为已知残余风险（P3-4 落回） |
| **O-7** | 内存：启用登记保留全部成功 engine；无 `shared_dm` 时 N × 数据集 | 本批不强制（docstring 警告）；大批量网格必须传 `shared_dm`（Step 4 C-1 落回） |
| **O-8** | 网格重复参数值 → `param_id` 撞键（`results` 覆盖 + ledger 双记） | batch 层不去重（D-3 落回）；调用方契约自负。**隔离承诺同步失效（Step 10 F-R5-1 补披露）**：同 `param_id` 的两个 trial 经 `_prepare_trial_config` 落**同一**隔离目录，第二跑覆盖首跑 manifest/产物，`engines`/`results`/`backfill` 均只留最后一条，声明面（`TrialsContext`）亦只收最后一条——即撞键时登记账本如实双记、但可回读产物只有末条 |
| **O-9** | `_create_factor_config` 的 `factor_data` 参数未使用（既有事实，与本批登记面无关） | 本批不修（不夹带）；Step 8 由 IMPL §8 增补编号回填至此（CHECKLIST §11 F-S8-1）；承接下批或独立 P3 行 |

---

## 10. 范围守卫（N-1..N-8；机械可检）

| # | 守卫 | 命令 / 判据 |
|---|---|---|
| **N-1** | `core/trials.py` 零 diff（不改 DSR / PSR / SR0 数学） | `git diff -- core/trials.py` 空 |
| **N-2** | `core/validation.py` 零 diff（声明 / 水印语义不变） | `git diff -- core/validation.py` 空 |
| **N-3** | `pyproject.toml` / `uv.lock` 零 diff | `git diff -- pyproject.toml uv.lock` 空 + `uv lock --check` exit 0 |
| **N-4** | `tests/golden/` 零 diff | `git diff -- tests/golden/` 空 |
| **N-5** | `core/walk_forward*.py` / `core/metrics.py` / `core/lifecycle.py` 零 diff | 定向 `git diff` 空 |
| **N-6** | `services/` / `live/` / `web/` / `strategies/` 零 diff | 定向 `git diff` 空 |
| **N-7** | 不实现 U-P051b-11 / O-3..O-5 | `core/` grep `purge|embargo|cscv|pbo|holm|fdr|correlation_adjust` 零命中 |
| **N-8** | 不夹带遗留 | P-046d / P-060c / U-VR-1/2/4 / U-UI-2..4 / O-OA13-1..6 / U-P051b-11..14 零改动 |

---

## 11. 门禁目标（Step 9 实测 / Step 10 独立重跑）

| 门禁 | 基线 | 目标 |
|---|---|---|
| G1 collect | 1959 | **1975**（+16） |
| G2 本批用例 | — | **16 passed** |
| G3 全量 | 1958 + 1 skipped | **1974 passed + 1 skipped** |
| G4 mypy | 172 files 0 | **173 files 0** |
| G5 black | 371 unchanged | **373 unchanged**（+2 新 `.py`） |
| G6 lint-imports | 3 kept | **3 kept, 0 broken** |
| G7 lock | exit 0 | **exit 0** |
| G8 coverage | 90.42% | **≥85%**（`core/trial_ledger.py` ≥95%） |
| G9 golden | 25 | **25 passed，零 diff** |

---

## 12. Step 4 复审记录（2026-12-15 执行完毕）

> **复审形态**：独立子代理（general-purpose）**反方角色**复审——只读仓内、未读既往现场（`%TEMP%\p062_step1/2/3\`）、自跑机械验证（git / collect / lint-imports / 源码读码）。
> **异质性如实披露**：本批次作者基座链 = Step 1/3（DeepSeek-V4.1-Flash 会话）→ Step 2/4（GLM-5.3-Flash 会话 + 子代理）——**作者与复审者跨基座**，且复审为无共享上下文的新子代理；「真异构」在批次粒度成立，单步内（Step 2 与 Step 4 之间）同基座。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 6 P2 / 6 P3**，全部落回本节与 §2/§3/§5/§8/§9）。D-1..D-14 逐条判定全部「基于已验证结论」；机械验证全过（HEAD `b10fa63` / collect **1959**（3.82s）/ lint-imports **3 kept, 0 broken** / 门禁算术 1975·1974·173·373 全对）；L1..L10 行号逐一命中；**严格意义归因扭曲：无**（两条边缘注记已落回：D-5 自断言补核验记录、D-3 漏裁决补 C-10）。

### 12.1 反方挑战与落回状态

| # | 级别 | 挑战 | 落回 |
|---|---|---|---|
| **C-1** | P2 | 内存 O(N) 未量化：无 `shared_dm` 时每 engine 自建 dm（N × 数据集） | §3.2 增内存预算段 + **O-7**（不强制，docstring 警告） |
| **C-4** | P2 | param_id / 因子名未 sanitize：`/` 目录逃逸、Windows 保留字符致 mkdir 失败被误归 `exception` | §3.2 增 `_sanitize_token`（替换 + `~<8hex>` 防碰撞；`results` 键用原始 param_id）+ T-6 断言 |
| **C-5** | P2 | backfill schema 三处不一致（§3.1 vs §2 vs T-9/T-11） | §3.1 统一为唯一真值源 `{status, error, manifest_sha256_pre/post, input_fingerprint_pre/post}`；T-7/T-9/T-11 引用 |
| **C-6** | P2 | D-3 承诺 `success_but_invalid` 但 summary 键集无此键 | §3.1 summary 键集补 `n_success_but_invalid` |
| **C-7** | P2 | `SEARCH_STATUS="failed"` 与 `invalid_returns`/`unknown` 赋值条件未定义 → 分支不可测 | §3.1 逐常量定义赋值条件（failed = finalize 前中止；invalid_returns = 成功但 Sharpe NaN；unknown 预留不触发） |
| **C-9** | P2 | run_factors 隔离路径歧义（`base/factor/search_id/factor` vs `base/search_id/factor`） | §3.2 明确：启用 search 时 `_prepare_trial_config` **绝对重设** `base/<search_id>/<param_id>`，取代 `_create_factor_config` 的追加逻辑；T-10/T-15 断言 |
| **C-8** | P3 | ledger 写失败中止的「降级为不登记继续跑」未被列为被拒方案 | D-9 被拒方案补列 + 拒绝理由（审计承诺优先于沉没算力） |
| **C-2** | P3 | T-12 幂等断言不含 manifest trials 段；PNG 未显式豁免 | T-12 补 manifest 断言 + PNG 豁免及理由（matplotlib 元数据） |
| **C-3** | P3 | refresh 后再 run() 无守卫（cfg.trials 被覆盖 + run 重置三元组 → 语义泄漏） | §3.3 docstring 显式声明「未定义」 |
| **C-10** | P3 | RESEARCH B3「参数指纹唯一」子句被静默舍弃（网格重复值 → 撞键 + N 虚增） | D-3 显式裁决：不去重，`results` dict 语义覆盖 + ledger 如实双记 + **O-8** |
| **C-11** | P3 | `self.last_search` 覆盖契约未写 | §3.2 契约：最近一次启用 search 调用、互相覆盖、`search=None` 不清空 |
| **C-12** | P3 | 两代 fingerprint 仅存文件哈希，第三方无旧拷贝时不可回读验证 | §3.1 backfill 补 `input_fingerprint_pre/post` **值本身**；`write_manifest=False` 时全 `None` |

### 12.2 覆盖矩阵缺口并入（保持 16 例，扩断言列；门禁算术不变）

复审指出 10 项缺口 → ②③ 随 C-7 定义后可测；①④⑤⑥⑦⑧⑨ 并入既有用例：`no_snapshots` 归类 + `param_applied=False`（T-7）｜混合场景 `invalid_returns` + backfill `skipped` 条目（T-8）｜重复 id 拒绝 + 未跑过 `_generate_results`（T-9）｜`isolate_outputs=False` 显式断言（T-10）｜`data_fingerprint` 缺失文件分支（T-4）｜sanitize 非法字符 + `run_all_factors` 薄委托（T-6）。⑩ `run_all_factors` 无直接入口测试 = 薄委托，接受（T-6 覆盖）。

### 12.3 放行判定

**PASS-WITH-COMMENTS → 放行 Step 5**（6 P2 全部在 DESIGN 内落回，IMPL 可直接落地；0 P1）。
