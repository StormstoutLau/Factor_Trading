# IMPL — P-062：search 自动登记 + trial ledger（Step 5）

> **批次**：P-062（承接 U-P051b-8 的 O-1 / O-2）
> **日期**：2026-12-15
> **状态**：**Step 5-6 完成**（2026-12-15）。C-1..C-7 改动清单 + S0-S4 + 接口签名 + 回退点 R-1..R-8 + T-R1..T-R8 基线实测 + G1-G9 目标 + 低效排除表 12 行 + §13 映射表；Step 6 复审 **PASS-WITH-COMMENTS**（0 P1 / 3 P2 / 4 P3，P2 当轮修复落盘，见 §12）→ 待 Step 7；批次关闭（Step 1-10 完成）：Step 10 增补 DV-8（撞键隔离失效披露，F-R5-1）；feat `773d1b9` / CI run `49576717858` 六 job 全绿，见 [CHECKLIST §12](CHECKLIST_p062_search_trial_registration.md)。
> **上游**：[RESEARCH](RESEARCH_p062_search_trial_registration.md)（Step 2 PASS-WITH-COMMENTS）/ [DESIGN](DESIGN_p062_search_trial_registration.md)（Step 4 反方复审 **PASS-WITH-COMMENTS** 0 P1 / 6 P2 / 6 P3 全落回，§12）
> **下游**：[CHECKLIST](CHECKLIST_p062_search_trial_registration.md)（Step 7-10）
> **基线（`b10fa63`，2026-12-15 实测）**：collect **1959** / 全量 **1958 passed + 1 skipped** / mypy **172 files 0** / black **371** / lint **3 kept** / lock exit 0 / coverage **90.42%** / golden **25**
> **契约**：SPEC_PROCESS L135（每个接口写 **签名 + 回退点**；**低效排除表非空**）｜L136（Step 6 版本存在性核验）

---

## 1. 改动清单（C-1..C-7）

| ID | 文件 | 动作 | 规模预估 | 依据 |
|---|---|---|---|---|
| **C-1** | `core/trial_ledger.py` | **新建** | ≈ 300 行 | DESIGN §3.1 |
| **C-2** | `batch_backtest/engine.py` | 改：`search` 关键字 + `_run_search` + `_apply_params` + `_search_factor_config` + `last_search` | +175 / −18 | DESIGN §3.2 |
| **C-3** | `core/engine_v2.py` | 改：`refresh_results` 公开 seam + manifest 三元组保存复用 | +45 / −6 | DESIGN §3.3 |
| **C-4** | `core/manifest.py` | 改：`build_manifest(..., run_id=None)` | +3 / −1 | DESIGN §3.4 |
| **C-5** | `tests/test_p062_search_trial_registration.py` | **新建** 16 例 | ≈ 580 行 | DESIGN §5 |
| **C-6** | `CHANGELOG.md` / `docs/CODE_WIKI.md` | 改（DOC1 / DOC2） | — | Step 9 DOC |
| **C-7** | `docs/PROGRESS.md` | 改（台账行 + §3 段） | — | Step 9/10 DOC |

**零改动面**（N-1..N-8）：`core/trials.py` / `core/validation.py` / `core/metrics.py` / `core/walk_forward*.py` / `core/lifecycle.py` / `pyproject.toml` / `uv.lock` / `tests/golden/` / `services/` / `live/` / `web/` / `strategies/`。

---

## 2. 实施步骤（S0-S4，TDD）

| 阶段 | 动作 | 目标读数 |
|---|---|---|
| **S0** | 现场记录：HEAD / 工作树 / collect | HEAD `b10fa63`；4 文档 + 0 源码；collect **1959** |
| **S1 红** | **仅落 C-5**（新测试文件） | `collection error`：`ModuleNotFoundError: No module named 'core.trial_ledger'`（1 error / 0 collected，exit 2） |
| **S2 部分绿** | **仅落 C-1**（ledger 纯函数 + 类） | 纯函数/账本用例转绿（T-1..T-5），引擎接线用例仍红（T-6..T-16） |
| **S3a** | 落 C-2 / C-3 / C-4 | 新文件 **16 passed** |
| **S3b** | 回归五文件（L1..L10 锁） | 6 / 16 / 10 / 13 / 4 全绿 |
| **S3c** | 锁定版 black 归一化 | `371 + 2 = 373 unchanged` |
| **S4** | G1..G9 + T-R1..T-R8 | 目标见 §7 / §6 |

---

## 3. 逐处代码（含落点 / 回退点）

### 3.1 C-1：`core/trial_ledger.py`（新建）

**模块骨架**（实现须与此一致；`≈300` 行含 docstring 与守卫）

```python
"""trial 登记账本（P-062）：search 级计数 + 逐条 trial + 两代 manifest 审计。

依赖方向（INV-10）：仅标准库；**不** import engine_v2 / analytics / batch_backtest。
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

SEARCH_STATUS = ("completed", "skipped_no_valid_trials", "failed")
TRIAL_STATUS = ("success", "failed")
ERROR_KINDS = ("exception", "no_snapshots", "invalid_returns", "unknown")
BACKFILL_STATUS = ("applied", "skipped", "failed")
LEDGER_JSONL = "trials.jsonl"
LEDGER_CSV = "trials.csv"
LEDGER_SUMMARY = "summary.json"
_TOKEN_SAFE = re.compile(r"[^A-Za-z0-9._-]")
_CSV_FIELDS = (
    "param_id", "status", "sharpe", "error_kind", "param_applied",
    "param_fingerprint", "output_dir", "started_at", "finished_at",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sanitize_token(token: str) -> str:
    """路径安全 token（DESIGN §3.2 C-4）：非法字符 → ``_``；发生替换则追加 ``~<sha8>``。"""
    cleaned = _TOKEN_SAFE.sub("_", token)
    if cleaned == token and cleaned:
        return cleaned
    return f"{cleaned}~{hashlib.sha256(token.encode('utf-8')).hexdigest()[:8]}"


def _sha256_file(path: Path) -> str:
    if not path.is_file():
        return "<missing>"
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalize(value: Any) -> Any:
    """JSON 归一：np 标量 / Path / 不可序列化 → 稳定表示（DESIGN D-14 自实现）。"""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        return {str(k): _normalize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_normalize(v) for v in value]
    return repr(value)


def data_fingerprint(cfg: Any) -> str:
    """数据文件内容指纹（缺失记 ``<missing>``）；用于 search_id 短哈希（DESIGN D-6）。"""
    names = [
        cfg.close_file, cfg.open_file, cfg.high_file, cfg.low_file,
        cfg.adj_factor_file, cfg.suspend_file, cfg.industry_file, cfg.st_file,
        *list(cfg.factor_files),
    ]
    if getattr(cfg, "mktcap_file", None):
        names.append(cfg.mktcap_file)
    base = Path(getattr(cfg, "data_dir", "."))
    parts = [f"{name}:{_sha256_file(base / name)}" for name in names]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def param_fingerprint(params: Mapping[str, Any], *, data_fp: str = "") -> str:
    payload = json.dumps(
        {"params": _normalize(dict(params)), "data": data_fp},
        sort_keys=True, ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def compute_trial_stats(sharpes: Iterable[float]) -> tuple[float, float]:
    """``(mean, std_ddof0)``；仅有限值参与；空 → ``(0.0, 0.0)``；单样本 → ``(x, 0.0)``。"""
    vals = [float(s) for s in sharpes if s is not None and np.isfinite(float(s))]
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return vals[0], 0.0
    return float(np.mean(vals)), float(np.std(vals, ddof=0))


@dataclass(frozen=True)
class SearchOptions:
    search_id: str | None = None
    ledger_dir: Path | None = None
    isolate_outputs: bool = True
    prefix: str = "search"
    resume: bool = False


@dataclass(frozen=True)
class TrialRecord:
    search_id: str
    param_id: str
    params: dict[str, Any]
    status: str
    sharpe: float | None
    error_kind: str | None
    error_message: str | None
    param_applied: bool
    param_fingerprint: str
    output_dir: str | None
    started_at: str
    finished_at: str


@dataclass(frozen=True)
class SearchSummary:
    """``last_search`` 只读视图（DESIGN §3.2 C-11）。"""

    search_id: str
    n_attempts: int
    n_trials: int
    n_success_but_invalid: int
    mean: float
    std: float
    status: str
    ledger_dir: str
    summary_path: str | None


class TrialLedger:
    def __init__(self, search_id: str, ledger_dir: Path) -> None:
        self.search_id = search_id
        self.ledger_dir = Path(ledger_dir)
        self.jsonl_path = self.ledger_dir / LEDGER_JSONL
        self.csv_path = self.ledger_dir / LEDGER_CSV
        self.summary_path = self.ledger_dir / LEDGER_SUMMARY
        # D-7：重复 / 崩溃残留一律拒绝（jsonl 或 summary 任一存在）
        if self.jsonl_path.exists() or self.summary_path.exists():
            raise ValueError(
                f"ledger 已存在：{self.ledger_dir}（重复 search_id 或崩溃残留）；"
                "请更换 search_id（resume 未实现，见 O-1）"
            )
        self.ledger_dir.mkdir(parents=True, exist_ok=True)

    def append(self, record: TrialRecord) -> None:
        line = json.dumps(asdict(record), ensure_ascii=False, sort_keys=True)
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
            handle.flush()

    def records(self) -> list[TrialRecord]:
        if not self.jsonl_path.exists():
            return []
        out: list[TrialRecord] = []
        for line in self.jsonl_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(TrialRecord(**json.loads(line)))
        return out

    def finalize(
        self,
        *,
        n_attempts: int,
        n_trials: int,
        n_success_but_invalid: int,
        mean: float,
        std: float,
        status: str,
        backfill: Mapping[str, Any],
    ) -> Path:
        if status not in SEARCH_STATUS:
            raise ValueError(f"未知 search status: {status}")
        self._write_csv(self.records())
        payload = {
            "search_id": self.search_id,
            "n_attempts": int(n_attempts),
            "n_trials": int(n_trials),
            "n_success_but_invalid": int(n_success_but_invalid),
            "trial_sharpe_ratio_mean": float(mean),
            "trial_sharpe_ratio_std": float(std),
            "status": status,
            "backfill": dict(backfill),
            "created_at": utc_now_iso(),
        }
        tmp = self.summary_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
        tmp.replace(self.summary_path)  # 原子落盘
        return self.summary_path

    def _write_csv(self, records: Sequence[TrialRecord]) -> None:
        with self.csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(_CSV_FIELDS))
            writer.writeheader()
            for record in records:
                writer.writerow({name: getattr(record, name) for name in _CSV_FIELDS})
```

**回退点 R-1**：ledger 若被判定过度设计 → 删 CSV 视图与 `summary.json` 的 `backfill` 明细，保留 JSONL + 计数。

### 3.2 C-2：`batch_backtest/engine.py`

**（a）import 与状态**（L6-21 import 区、L63-68 `__init__` 体）

```python
import hashlib
import json
from datetime import datetime, timezone

import numpy as np

from core.metrics import ANNUALIZATION_DAYS
from core.trial_ledger import (
    SearchOptions, SearchSummary, TrialLedger, TrialRecord,
    compute_trial_stats, data_fingerprint, param_fingerprint,
    sanitize_token, utc_now_iso,
)
from core.trials import per_period_sharpe, snapshot_returns, TrialsContext
```

（现文件已有 `copy` / `logging` / `itertools.product` / `pathlib.Path` / `typing.Any, Optional` / `pandas as pd`，上块仅列**新增**项——Step 6 F-4。）

```python
        self.results: dict[str, Any] = {}
        self.last_search: SearchSummary | None = None  # C-11：最近一次启用 search 的视图
```

**（b）三入口签名**（L72 / L89 / L147）

```python
    def run_all_factors(self, *, search: SearchOptions | None = None, **engine_kwargs) -> dict[str, Any]:
        ...
        return self.run_factors(factor_names, search=search, **engine_kwargs)

    def run_factors(self, factor_names: list[str], *, search: SearchOptions | None = None,
                    **engine_kwargs) -> dict[str, Any]:
        if search is None:
            ...  # 现有 L102-115 逐字保留
        units = [
            (name, {}, (lambda n=name: self._search_factor_config(n)))
            for name in factor_names
        ]
        return self._run_search(units, search, engine_kwargs)

    def run_param_grid(self, param_grid: dict[str, list], *, search: SearchOptions | None = None,
                       **engine_kwargs) -> dict[str, Any]:
        if search is None:
            ...  # 现有 L157-176 逐字保留
        names = list(param_grid.keys())
        units = [
            (self._param_id(dict(zip(names, values))), dict(zip(names, values)),
             (lambda p=dict(zip(names, values)): self._param_config(p)))
            for values in product(*param_grid.values())
        ]
        return self._run_search(units, search, engine_kwargs)
```

- `_param_id(params)` = 现 L165 的 `"_".join(f"{k}={v}" ...)`（抽函数，**字符串逐字一致**）。
- **Step 9 订正（DV-5）**：`run_factors` 的 `params` 由骨架 `{"factor": name}` 改为 `{}`——`BacktestConfig.factor` 是 `FactorConfig` dataclass 字段，`_apply_params` 三级回落 `hasattr(cfg, "factor")` 为真会把 `cfg.factor` 覆写成字符串令 `setup()` 崩；因子名仅入 `param_id`（T-15 只断言 record 的 `param_id` 与产物路径）。
- `_param_config(params)` = `deepcopy(self.base_config)` + `_apply_params`（见下），**不设 output_dir**（由 `_prepare_trial_config` 绝对重设）。
- `_search_factor_config(name)` = `deepcopy(self.base_config)`（不落 factor 子目录；`factor_db` 取值在 `_run_search` 内先行，失败计入 attempts）。
- **非 search 路径**：`run_factors` / `run_param_grid` 的旧循环体与 `_run_single_factor` / `_run_with_params` / `_create_factor_config` **零改动**（INV-1）。

**（c）`_apply_params` 与 `_prepare_trial_config`**

```python
    def _apply_params(self, config: BacktestConfig, params: dict[str, Any]) -> list[str]:
        """与 `_run_with_params` 的三级回落同规则；**返回未命中键**（D-8，只用于登记路径）。"""
        unmatched: list[str] = []
        for key, value in params.items():
            if hasattr(config.optimizer, key):
                setattr(config.optimizer, key, value)
            elif hasattr(config.rebalance, key):
                setattr(config.rebalance, key, value)
            elif hasattr(config, key):
                setattr(config, key, value)
            else:
                unmatched.append(key)
        return unmatched

    def _prepare_trial_config(self, cfg: BacktestConfig, *, search_id: str,
                              param_id: str, isolate: bool) -> BacktestConfig:
        """绝对重设 output_dir（C-9）：base/<search_id>/<token>；不隔离时保留原值。"""
        if isolate:
            token = sanitize_token(param_id)
            cfg.output_dir = Path(self.base_config.output_dir) / sanitize_token(search_id) / token
            cfg.output_dir.mkdir(parents=True, exist_ok=True)
        return cfg
```

**（d）`_run_search` 主体**（两阶段，DESIGN §2 流程图逐行对应）

```python
    def _run_search(self, units, search: SearchOptions, engine_kwargs: dict[str, Any]):
        if search.resume:
            raise NotImplementedError("search resume 未实现（O-1）：请更换 search_id")
        base_dir = Path(self.base_config.output_dir)
        data_fp = data_fingerprint(self.base_config)
        grid_fp = param_fingerprint(
            {param_id: params for param_id, params, _ in units}, data_fp=data_fp
        )
        search_id = search.search_id or (
            f"{search.prefix}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{grid_fp[:8]}"
        )
        ledger = TrialLedger(search_id, Path(search.ledger_dir or base_dir))

        engines: dict[str, Any] = {}
        results: dict[str, Any] = {}
        sharpes: list[float] = []
        backfill: dict[str, dict[str, Any]] = {}
        invalid = 0

        for param_id, params, factory in units:
            started = utc_now_iso()
            status, sharpe, error_kind, error_msg, applied = "success", None, None, None, True
            pre_sha, pre_fp, out_dir = None, None, None
            try:
                cfg = factory()
                unmatched = self._apply_params(cfg, params)
                if unmatched:
                    logger.warning("参数未命中（param_applied=False）: %s", unmatched)
                    applied = False
                cfg = self._prepare_trial_config(
                    cfg, search_id=search_id, param_id=param_id,
                    isolate=search.isolate_outputs,
                )
                out_dir = str(cfg.output_dir)
                engine = (BacktestEngineV2(cfg, data_manager=self.shared_dm, **engine_kwargs)
                          if self.shared_dm else BacktestEngineV2(cfg, **engine_kwargs))
                engine.setup()
                results[param_id] = engine.run()
                returns = snapshot_returns(engine.tracker.get_snapshots())
                value = per_period_sharpe(
                    returns, risk_free_rate_per_period=cfg.risk_free_rate / ANNUALIZATION_DAYS
                )
                if np.isfinite(value):
                    sharpes.append(float(value))
                    sharpe = float(value)
                else:
                    invalid += 1
                    error_kind = "invalid_returns"       # status 仍 success（D-3）
                engines[param_id] = engine
                pre_sha, pre_fp = self._manifest_snapshot(cfg.output_dir)
            except Exception as exc:  # noqa: BLE001 —— 失败必须记账（D-3）
                status = "failed"
                kind = (
                    "no_snapshots"
                    if isinstance(exc, RuntimeError) and "未产生任何组合快照" in str(exc)
                    else "exception"
                )
                error_kind, error_msg = kind, str(exc)
                results[param_id] = {"error": str(exc)}
                logger.error("参数组合 %s 回测失败: %s", param_id, exc)
                backfill[param_id] = {  # T-7：失败 attempt 也占一行（永不回填，C-7 语义；Step 6 F-2）
                    "status": "failed", "error": str(exc),
                    "manifest_sha256_pre": None, "manifest_sha256_post": None,
                    "input_fingerprint_pre": None, "input_fingerprint_post": None,
                }

            record = TrialRecord(
                search_id=search_id, param_id=param_id, params=params,
                status=status, sharpe=sharpe, error_kind=error_kind,
                error_message=error_msg, param_applied=applied,
                param_fingerprint=param_fingerprint(params, data_fp=data_fp),
                output_dir=out_dir, started_at=started, finished_at=utc_now_iso(),
            )
            try:
                ledger.append(record)
            except OSError as exc:
                raise RuntimeError(f"trial ledger 写入失败（登记即承诺，中止）: {exc}") from exc

        n_attempts, n_trials = len(units), len(sharpes)
        mean, std = compute_trial_stats(sharpes)
        if n_trials == 0:
            status = "skipped_no_valid_trials"
            for pid in engines:  # 成功但无效 → skipped；失败行已在循环内登记（Step 6 F-2，不重建整表）
                backfill[pid] = {"status": "skipped", "error": None,
                                 "manifest_sha256_pre": None, "manifest_sha256_post": None,
                                 "input_fingerprint_pre": None, "input_fingerprint_post": None}
        else:
            ctx = TrialsContext(search_id, n_attempts, n_trials, mean, std)
            for pid, engine in engines.items():
                try:
                    results[pid] = engine.refresh_results(trials_context=ctx)
                    post_sha, post_fp = self._manifest_snapshot(Path(engine.cfg.output_dir))
                    pre_sha, pre_fp = self._manifest_snapshot(Path(engine.cfg.output_dir))
                    backfill[pid] = {"status": "applied", "error": None,
                                     "manifest_sha256_pre": None, "manifest_sha256_post": post_sha,
                                     "input_fingerprint_pre": None, "input_fingerprint_post": post_fp}
                except Exception as exc:  # noqa: BLE001 —— 保留原产物（D-9）
                    backfill[pid] = {"status": "failed", "error": str(exc),
                                     "manifest_sha256_pre": None, "manifest_sha256_post": None,
                                     "input_fingerprint_pre": None, "input_fingerprint_post": None}
            status = "completed"

        summary_path = ledger.finalize(
            n_attempts=n_attempts, n_trials=n_trials, n_success_but_invalid=invalid,
            mean=mean, std=std, status=status, backfill=backfill,
        )
        self.results.update(results)
        self.last_search = SearchSummary(
            search_id=search_id, n_attempts=n_attempts, n_trials=n_trials,
            n_success_but_invalid=invalid, mean=mean, std=std, status=status,
            ledger_dir=str(ledger.ledger_dir), summary_path=str(summary_path),
        )
        return results

    def _manifest_snapshot(self, output_dir: Path) -> tuple[str | None, str | None]:
        """返回 (manifest.json 的 sha256, input_fingerprint)；缺失 → (None, None)。"""
        path = Path(output_dir) / "manifest.json"
        if not path.is_file():
            return None, None
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return sha, None
        return sha, payload.get("input_fingerprint")
```

> **实现期必读**：上面的 `backfill` 片段里 `pre_sha/pre_fp` 必须来自**第一遍结束时的快照**（在循环里已取），回填循环只取 `post`；骨架为占位，Step 9 落码时以「循环内保存 `pre_snapshots[pid]`，回填后取 `post`」为准（登记 DV-1）。

**回退点 R-2**：若 `refresh_results` 被否决 → `_run_search` 改调 `engine._generate_results()`（私有，封装破坏，需登记）。
**回退点 R-3**：产物隔离 → `SearchOptions(isolate_outputs=False)`。

### 3.3 C-3：`core/engine_v2.py`

**（a）状态**（L227-228 之后）

```python
        # 运行清单复用（P-062）：搜索回填保留首跑 run_id / 时间戳
        self._manifest_run_id: Optional[str] = None
        self._manifest_started_at: Optional[datetime] = None
        self._manifest_finished_at: Optional[datetime] = None
```

**（b）`run()` 重置**（L807 之后）

```python
        self._run_started_at = datetime.now()
        self._manifest_run_id = None            # 新一次回测 = 新 run_id（DESIGN §3.3）
        self._manifest_started_at = None
        self._manifest_finished_at = None
```

**（c）`_generate_results` 的 manifest 调用**（L2574-2594）

```python
                manifest = build_manifest(
                    self.cfg,
                    ...,
                    repo_root=None,
                    run_id=self._manifest_run_id,        # 回填复用（D-10）
                    started_at=self._manifest_started_at or self._run_started_at or finished_at,
                    finished_at=self._manifest_finished_at or finished_at,
                )
```

写盘成功后（L2598 之后）：

```python
                self._manifest_run_id = manifest["run_id"]
                self._manifest_started_at = datetime.fromisoformat(
                    manifest["timestamps"]["started_at"]
                )
                self._manifest_finished_at = datetime.fromisoformat(
                    manifest["timestamps"]["finished_at"]
                )
```

**（d）新公开方法**（置于 `_generate_results` 之前）

```python
    def refresh_results(self, *, trials_context: TrialsContext | None = None) -> dict[str, Any]:
        """以新 trials 上下文重新生成结果与产物（P-062 搜索回填）。

        - ``trials_context`` 非 None → 覆盖 ``self.cfg.trials``；None → 沿用；
        - 保留首次写盘的 ``run_id`` / ``started_at`` / ``finished_at``（D-10）；
        - 前置：``_generate_results`` 已成功过一次，否则 ``RuntimeError``；
        - **未定义**：refresh 后再调 ``run()``（会重置三元组并重跑回测，属语义泄漏）。
        """
        if self._manifest_run_id is None and self.cfg.write_manifest:
            raise RuntimeError("refresh_results 需在 run() 成功后调用（无首跑 manifest 可复用）")
        if trials_context is not None:
            self.cfg.trials = trials_context
        return self._generate_results()
```

**回退点 R-4**：删 `refresh_results`，batch 改调私有 `_generate_results()`（封装破坏）。
**回退点 R-5**：manifest 复用 → `run_id=None`（新 uuid；P2-2 引用链断裂，须登记）。

### 3.4 C-4：`core/manifest.py`

```python
def build_manifest(
    cfg: Any,
    *,
    data_dir: Path,
    data_files: Sequence[str],
    caliber: Mapping[str, Any],
    started_at: datetime,
    finished_at: datetime,
    outputs: Mapping[str, str] | None = None,
    benchmark: str | None = None,
    repo_root: Path | None = None,
    run_id: str | None = None,          # P-062 加法式：None → uuid4（默认行为不变）
) -> dict[str, Any]:
```

```python
        "run_id": run_id or str(uuid.uuid4()),      # 原 L227
```

**回退点 R-6**：删 `run_id` 关键字（回填功能随之失效，须回退 C-3d）。

---

## 4. 接口签名与回退点总表

| # | 接口 | 签名 | 回退点 |
|---|---|---|---|
| 1 | `BatchBacktestEngine.run_param_grid` | `(self, param_grid, *, search=None, **engine_kwargs)` | 不传 `search` → 旧路径 |
| 2 | `BatchBacktestEngine.run_factors` | `(self, factor_names, *, search=None, **engine_kwargs)` | 同上 |
| 3 | `BatchBacktestEngine.run_all_factors` | `(self, *, search=None, **engine_kwargs)` | 同上 |
| 4 | `BatchBacktestEngine._run_search` | `(self, units, search, engine_kwargs) -> dict` | 私有；删则搜索登记失效 |
| 5 | `BacktestEngineV2.refresh_results` | `(self, *, trials_context=None) -> dict` | **R-4** 改调私有 |
| 6 | `build_manifest` | `(..., run_id: str | None = None)` | **R-6** 删关键字 |
| 7 | `TrialLedger.__init__ / append / records / finalize` | 见 §3.1 | **R-1** 精简为 JSONL |
| 8 | `compute_trial_stats` | `(sharpes: Iterable[float]) -> tuple[float, float]` | 独立纯函数，可单独回退 |
| 9 | `data_fingerprint` | `(cfg: Any) -> str` | 退化为 `""`（search_id 仅靠参数+时间） |
| 10 | `param_fingerprint` | `(params, *, data_fp="") -> str` | 同上 |
| 11 | `sanitize_token` | `(token: str) -> str` | 退化为恒等（Windows 保留字符风险复现） |

---

## 5. 测试设计（T-1..T-16 ↔ fixture）

**fixture**：`tests/_synth_fixture.py`（`write_price_fixture` / `write_factor`）造 20 交易日 × 4 标的；`BacktestConfig(data_dir=tmp, output_dir=tmp/"out", factor_files=["factor_value.pkl"], optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0), rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3), initial_capital=1e6)`。**真实引擎**（非 MagicMock）。

| ID | 对应 DESIGN | 断言要点 |
|---|---|---|
| T-1 | ledger | `append` 后 jsonl 一行；`records()` 逐字段相等；`finalize` 产 CSV 头 + summary 9 键 |
| T-2 | INV-1 | `search=None`：无 `trials.jsonl`/`summary.json`；产物仍在 `base`；声明 6 键默认；水印 required |
| T-3 | INV-3 | 3 值（含 NaN）→ μ/σ 只按 2 个有限值；σ 与 `np.std(ddof=0)` **逐位相等** |
| T-4 | D-6 | 同参同数据同指纹；改参数 / 改数据内容 → 变；**缺失文件 → `<missing>` 参与 hash 不抛** |
| T-5 | D-7 | 自动 id 形态；显式 id 原样；重复（jsonl 或 summary 存在）→ `ValueError`；`resume=True` → `NotImplementedError` |
| T-6 | INV-4 | 2 组合全成功 → 2/2、7 键、`method="dsr"`、`corrected=True`、水印灭；**非法字符参数 → 目录安全 + results 键原始**；`run_all_factors` 薄委托 |
| T-7 | INV-4 | 1 失败 → 2/1；失败行 `error_kind="exception"`；`no_snapshots` 归类；`param_applied=False`；`summary.backfill` 两条（失败行 `failed` + 成功行 `applied`，C-5 逐键；Step 6 F-2） |
| T-8 | INV-5/6 | `n_trials=1` → `insufficient_trials` + 水印留；全失败 → 无 trials 键 + `skipped_no_valid_trials`；混合（零离散成功）→ `n_success_but_invalid=1` + `n_trials=0` + backfill `skipped` |
| T-9 | INV-11 | `refresh_results` 抛错 → 原产物保留 + backfill `failed`；ledger 目录预置 jsonl → `ValueError`；未跑过 → `RuntimeError` |
| T-10 | INV-9 | `base/<sid>/<pid>/manifest.json` 各自参数正确；`isolate_outputs=False` → 产物在 base + ledger 同路径 |
| T-11 | INV-7 | 回填前后 run_id / timestamps 逐字相同；两代 fingerprint 记录；`write_manifest=False` → 四字段 None |
| T-12 | INV-12 | 两次 refresh → trials 段 / 水印 / txt / manifest.trials 逐字相同；PNG 只断言存在（豁免内容） |
| T-13 | INV-6 | 单组合 + search → `none_single_trial` + `corrected=True` + 水印灭 |
| T-14 | INV-8 | 五文件全绿；`report_data` 4 键；`additional_info` 除 `trials` 外键集不变 |
| T-15 | factors | `run_factors([...], search=...)` 2 条 record；产物 `base/<sid>/<factor>` |
| T-16 | INV-10 | `pyproject`/`uv.lock` 零 diff；`trial_ledger` AST 无 engine_v2/analytics/batch import |

---

## 6. 回归（T-R1..T-R8；2026-12-15 基线实测）

| ID | 命令 | 基线 | 目标 |
|---|---|---|---|
| **T-R1** | `pytest tests/test_batch_backtest.py -q` | **6 passed**（4.02s） | 6 passed（零改动） |
| **T-R2** | `pytest tests/test_u_p051b_8_trials_multiple_testing.py -q` | **16 passed**（9.82s） | 16 passed |
| **T-R3** | `pytest tests/test_a13_research_watermark.py -q` | **10 passed**（8.63s） | 10 passed |
| **T-R4** | `pytest tests/test_o_a13_1_benchmark_link.py -q` | **13 passed**（12.00s） | 13 passed |
| **T-R5** | `pytest tests/test_validation_declaration.py -q` | **4 passed**（6.72s） | 4 passed |
| **T-R6** | `pytest tests/test_metrics_single_source.py tests/test_phase4_analytics.py -q` | **11 passed**（9+2） | 11 passed |
| **T-R7** | `pytest tests/test_a15_a21_a22_manifest_fingerprint.py -q` | **9 passed**（1.60s） | 9 passed（`run_id` 关键字默认不变） |
| **T-R8** | `pytest tests/test_manifest.py -q` | **9 passed**（5.48s） | 9 passed（`run_id` 默认唯一锁） |

---

## 7. 门禁（G1..G9）

| ID | 命令 | 目标 |
|---|---|---|
| G1 | `pytest tests/ --collect-only -q -p no:cacheprovider` | **1975**（1959+16） |
| G2 | `pytest tests/test_p062_search_trial_registration.py -q` | **16 passed** |
| G3 | `$env:MPLBACKEND="Agg"; pytest tests/ --tb=short -q -p no:cacheprovider` | **1974 passed + 1 skipped** |
| G4 | mypy CI 全串（`scripts/spec_runner_adapter.py:67`，用 `.venv` 解释器） | **173 files 0** |
| G5 | `uv tool run --from black==26.5.1 black --check .` | **373 unchanged**（371+2） |
| G6 | `.venv\Scripts\lint-imports.exe` | **3 kept, 0 broken** |
| G7 | `uv lock --check` | **exit 0**（Resolved 124） |
| G8 | 覆盖率串（仓外 `COVERAGE_FILE`） | **≥85%**；`core/trial_ledger.py` **≥95%** |
| G9 | `pytest tests/ -k golden -q` | **25 passed**，`tests/golden/` 零 diff |

---

## 8. 低效排除表（12 行；非空）

| # | 本可做但本批不做 | 理由 | 代价 / 登记 |
|---|---|---|---|
| 1 | 合并 `_apply_params` 与 `_run_with_params` 的参数应用逻辑 | 合并会动非 search 路径（INV-1 逐字零行为） | 7 行重复（可读性） |
| 2 | 复用 `core.manifest._jsonable` / `_sha256_file` | 私有符号跨模块复用 = 隐式契约（D-14） | 本模块自实现 ≈25 行 |
| 3 | `data_fingerprint` 缓存 / 增量 | 每次 search 只算一次；大仓才痛 | O-3；大 pkl 启动延迟 |
| 4 | 回填跳过 charts 重绘 | 需拆 `_generate_results`，改动面翻倍（D-11） | O-4；O(N) 次图表重绘 |
| 5 | 并发执行 trial（接 `max_workers`） | ledger 并发写需锁；串行是现状（F-06） | O-2 |
| 6 | search resume / 断点续跑 | 幂等语义与崩溃恢复需独立设计（D-7） | O-1 |
| 7 | 参数指纹去重（RESEARCH B3 子句） | 去重会改变 `n_attempts` 语义（D-3） | O-8；重复参数双记 |
| 8 | ledger 轮转 / 压缩 | 单次 search 行数有限（网格规模） | 无 |
| 9 | JSONL 原子写 | append-only 单行写天然抗半损；summary 才需原子 | summary 已 tmp+replace |
| 10 | `SearchOptions` 用 pydantic 校验 | 引入运行期依赖与序列化复杂度 | dataclass + 运行时守卫 |
| 11 | 修 `_create_factor_config` 的 `factor_data` 未使用 | 既有事实、与登记面无关（本批不夹带） | 登记 O-9 |
| 12 | 把 `last_search` 写入 `results` 键集 | 会破 `results` 6 键契约（INV-8） | 调用方读 `batch.last_search` |

---

## 9. 实现期预测偏差（DV-1..DV-4，Step 9 前预登记）

| # | 预测 | 若偏差的处置 |
|---|---|---|
| **DV-1** | §3.2 骨架中 `backfill` 的 `pre_*` 取值位置为占位；实装须在循环内 `pre_snapshots[pid] = (sha, fp)`，回填后取 post | 以「循环内保存 pre」为准；本表已声明 |
| **DV-2** | 非 search 路径零改动 → `test_batch_backtest` 6 例应逐字通过 | 若红，说明误动了旧路径（回退） |
| **DV-3** | `refresh_results` 复用 `_generate_results` → charts 被重绘（PNG 内容不保证逐字节一致） | T-12 已豁免 PNG 内容，只断言存在 |
| **DV-4** | 因子批 `_search_factor_config` 不改 `output_dir` → 与 `_create_factor_config` 行为分叉 | 若因子批语义需保留 per-factor 子目录，改为 `base/<sid>/<factor>`（与 C-9 一致） |
| **DV-5**（Step 9 新增） | 骨架 `run_factors` 的 `params={"factor": name}` 经 `_apply_params` 会命中 `BacktestConfig.factor`（`FactorConfig` dataclass 字段）→ `setattr(cfg,"factor","fac_a")` 覆写成字符串 → `setup()` 崩 | 已订正为 `params={}`（因子名只入 `param_id`）；§3.2(b) 同步改动。与 T-15 断言兼容 |
| **DV-6**（Step 9 新增） | §10 N-7 grep 命令（`core\*.py,batch_backtest\*.py`）在**批次基线即存在**命中：`core/walk_forward.py` / `walk_forward_engine.py` / `oos.py` 的 `purge` 字样（既有 walk-forward 能力，非本批引入） | 守卫正确口径 = **改动文件与新增行** 0 命中（`core/trial_ledger.py` / `batch_backtest/engine.py` 零命中；`git diff b10fa63 ... 新增行` 0 命中） |
| **DV-7**（Step 9 新增） | `ledger_dir` 默认 = `base_dir`（`cfg.output_dir`）→ 同一 `output_dir` 的第二次 search 因已有 `summary.json` 被 D-7 拒绝（TrialLedger 重复检测的副产品） | 属 DESIGN §3.1 / D-7 既有语义，非缺陷；使用契约：同 base 多次 search 须显式传 `search.ledger_dir`（16 例测试均显式 ledger_dir，除 T-5 自动 id 首次） |
| **DV-8**（Step 10 新增，F-R5-1） | 网格重复参数值 → `param_id` 撞键时 `_prepare_trial_config` 的隔离承诺失效：同 `param_id` 两个 trial 落同一 `base/<sid>/<token>` 目录，第二跑覆盖首跑 manifest/产物；`engines`/`results`/`backfill`/声明面只收末条 | 不改码：D-3 裁决 batch 层不去重、撞键防护 = 调用方契约；DESIGN §9 O-8 已补披露「隔离承诺同步失效」（Step 10 当轮落盘）。ledger 仍如实双记（N 行 jsonl），可回读产物只有末条 |

---

## 10. 范围守卫命令（N-1..N-8）

```powershell
git diff --name-only b10fa63 -- core/trials.py core/validation.py core/metrics.py `
  core/walk_forward.py core/walk_forward_engine.py core/lifecycle.py `
  pyproject.toml uv.lock tests/golden services live web strategies   # 期望空
Select-String -Path core\*.py,batch_backtest\*.py -Pattern 'purge|embargo|cscv|pbo|holm|fdr_bh|correlation_adjust'  # 期望 0 命中
uv lock --check                                                       # 期望 exit 0
```

---

## 11. 版本核验表（Step 6 输入）

| 项 | 约束 / 实测 | 来源 |
|---|---|---|
| Python | `requires-python = ">=3.11"`；本地 **3.12.11** | `pyproject.toml:10`；`sys.version` |
| numpy | `>=1.23.0`；本地 **2.4.6**（`np.std(ddof=0)` / `np.isfinite` / `np.generic` 均存在） | `pyproject.toml:28`；import 实测 |
| pandas | `>=2.0.0`；本地 **3.0.3** | `pyproject.toml:29` |
| scipy | `>=1.10.0`；本地 **1.17.1**（本批不直接使用） | `pyproject.toml:30` |
| csv / json / hashlib / re / dataclasses | 标准库 | Python 3.11+ |
| mypy | **2.4.1**（沿用上批门禁口径） | 上批 PROGRESS §3.160 |
| black | 门禁 **26.5.1**（venv 26.10.1，读数同口径） | 上批 CHECKLIST §6 |

**零新增依赖**：C-1..C-5 只用上述既有基础库；`pyproject.toml` / `uv.lock` 零 diff。

---

## 12. Step 6 复审记录（2026-12-15 执行完毕）

> **复审形态**：异构复审——IMPL/DESIGN 作者基座 = DeepSeek-V4.1-Flash（Step 1/3/5），复审者基座 = GLM-5.3-Flash（跨基座成立）。**如实披露**：复审在本链延续上下文中执行（读全链文档），非 Step 4 那种无共享上下文的独立子代理，对抗性弱于 Step 4；以机械验证补强，全部读数为本复审现场实测。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 3 P2 / 4 P3**；3 项 P2 当轮修复落盘，P3 记录处置）。接口签名可实现性全过、锚点行号全部命中、映射无悬空（计数更正见 F-6）、门禁算术全对、低效排除表 12 行完备、版本存在性核验全过。

### 12.1 机械验证读数（2026-12-15，HEAD `b10fa63`，工作树仅 4 文档、零源码改动）

| 项 | 读数 | 对账 |
|---|---|---|
| collect | **1959 tests collected**（4.50s） | G1 目标 **1975** = 1959+16 ✓ |
| black 26.5.1（uv tool run） | **371 files would be left unchanged** | G5 目标 **373** = 371+2 ✓ |
| mypy 2.4.1（CI 全串，`.venv` 解释器） | **Success: no issues found in 172 source files** | G4 目标 **173** = 172+1 ✓ |
| lint-imports | **3 kept, 0 broken** | G6 ✓ |
| uv lock --check | **exit 0**（Resolved 124，11ms） | G7 ✓ |
| 全量 / golden | 1958+1 / 25（批次基线，与 `b10fa63` 提交信息一致） | G3 目标 **1974+1** = 1958+16 ✓；G9 ✓ |
| 版本探针 | python **3.12.11** / numpy **2.4.6** / pandas **3.0.3** / scipy **1.17.1**；`np.std(ddof=0)` / `np.isfinite` / `np.generic` / `np.ptp` / `dataclasses.fields` / `csv.DictWriter` / `hashlib` / `json` / `re` / `datetime.fromisoformat` 往返 / `Path.replace` / `timezone.utc` / `itertools.product` 全部存在 | §11 全部真实存在；**stdlib API 下限 3.11 无违规**（无 3.12-only API，M6 教训复查过） |

### 12.2 发现项（当轮处置）

| # | 级别 | 发现 | 处置（已落盘） |
|---|---|---|---|
| F-1 | P2 | backfill schema 形态：DESIGN §3.1（唯一真值源）写嵌套 `backfill.per_trial[param_id]`，但 DESIGN T-9 记法与 IMPL §3.2(d) 骨架均为扁平 `backfill[param_id]`——C-5 统一后仍残留二义 | 统一为**扁平**：DESIGN §3.1 措辞改为 `backfill[param_id] = {...5 键}`（与 T-9/T-11/IMPL 一致）；5 键 schema 本体不变 |
| F-2 | P2 | DESIGN T-7 期望「summary.backfill 含两条」，但 IMPL §3.2(d) 骨架只对成功 trial 登记 backfill，失败 attempt 无行 | 骨架 except 块补失败行（`status:"failed"` + error + 四 manifest 字段 None）；`n_trials==0` 分支由「整表重建」改为「仅对 engines 补 skipped 行」保留失败行；与 C-7「skipped = 成功但 ctx 未注入」语义一致；IMPL T-7 断言列已同步 |
| F-3 | P2 | 回退点编号：DESIGN §7 R-1..R-6 与 IMPL §4 R-1..R-8 **同名不同义**（如 DESIGN R-2 = ledger 精简 ↔ IMPL R-1；DESIGN R-1 = seam 回退 ↔ IMPL R-2/R-4） | §13 R 行改为显式跨映射（编号不同义声明 + 逐条对应）；落码契约以 IMPL §4 为准 |
| F-4 | P3 | §3.2(a) import 块缺 `hashlib` / `json` / `numpy as np` / `datetime, timezone`（骨架 `_run_search` / `_manifest_snapshot` 实际用到，现文件均无） | import 块已补四项并加「仅列新增」注记 |
| F-5 | P3 | §13 L 行映射不完整：L9（golden）实际由 G9 承载、L10（计数）由 G1/G4/G5 承载，原表只写 §6 | §13 L 行已补全三段映射 |
| F-6 | P3 | 原 §12 待办「39 项映射」计数失实——实为 **52 项 / 28 行**（D 14 + INV 12 + L 10 + R 8 + N 8）；映射本体无悬空 | 计数以 52 为准；§13 逐行核对无悬空（F-3/F-5 为映射精确化，非缺失） |
| F-7 | P3 | 措辞级差异（不整改，落码以 IMPL §4 为准）：DESIGN §3.2 `_prepare_trial_config(cfg, search, search_id, param_id)` ↔ IMPL `(cfg, *, search_id, param_id, isolate)`（search 对象 → isolate bool 化）；DESIGN「网格片段过 sanitize」↔ IMPL 整 param_id sanitize（安全性质等价：无 `/` `:` 入路径，`~<8hex>` 防碰撞不变） | 记录备查 |

### 12.3 锚点命中清单（全部逐一回读验证）

`core/trials.py` 53-68（TrialsContext 字段序 = 五参位置构造合法）/ 86-98（snapshot_returns）/ 101-115（per_period_sharpe kwarg 名）/ 228-282（evaluate_trials 七行判定）｜`core/config.py` 447-448（BacktestConfig 非 frozen → `cfg.trials` 赋值合法）/ 463（risk_free_rate）/ 464（write_manifest）/ 528（trials 字段）｜`core/engine_v2.py` 227-228 / 355-359（引擎守卫 `1 <= n_trials`）/ 807 / 2386（`_generate_results` 无参签名）/ 2394-2395（「未产生任何组合快照」原文命中 → no_snapshots 归类可实现）/ 2404-2412 / 2462-2471 / 2494-2501 / 2503-2506 / 2547-2554（results 6 键）/ 2572-2598（manifest 块）｜`core/manifest.py` 193（签名）/ 227（run_id 行）｜`core/metrics.py` 17（ANNUALIZATION_DAYS=252）｜`core/tracker.py` 522（get_snapshots）｜`tests/test_manifest.py` 127-134｜`batch_backtest/engine.py` 32/35/42（docstring）/ 63-68 / 72 / 89 / 102-115 / 136-145 / 147 / 157-176 / 163 / 165 / 178-197（183-189 三级回落）｜`pyproject.toml` 10 / 28 / 29 / 30｜`scripts/spec_runner_adapter.py` 67（mypy 门禁命令）。

---

## 13. DESIGN → IMPL 落点映射（无悬空检查用）

| DESIGN 项 | IMPL 落点 |
|---|---|
| D-1 / D-11（回填 = 二次生成） | C-3d `refresh_results`；C-2 `_run_search` 回填循环 |
| D-2（ledger 三件套） | C-1 `TrialLedger` / `_write_csv` / `finalize` |
| D-3（计数口径） | C-2 `_run_search`（`sharpes` / `invalid`）；C-1 `compute_trial_stats` |
| D-4（n_trials=0 跳过） | C-2 `if n_trials == 0:` 分支 + backfill `skipped` |
| D-5（隔离 opt-in） | C-2 `_prepare_trial_config` |
| D-6（search_id / 指纹） | C-1 `data_fingerprint` / `param_fingerprint`；C-2 `grid_fp` |
| D-7（重复拒绝 / resume） | C-1 `TrialLedger.__init__`；C-2 `if search.resume` |
| D-8（未命中不 fail-fast） | C-2 `_apply_params` 返回 `unmatched` + warning |
| D-9（回填失败 / ledger 失败） | C-2 回填 try/except + `RuntimeError` |
| D-10（run_id 复用） | C-3a/b/c + C-4 |
| D-12（入口关键字） | C-2 三入口签名 |
| D-13（不做 O-3..O-5） | §10 守卫命令 |
| D-14（依赖方向） | C-1 docstring + T-16 |
| INV-1 | C-2「非 search 路径零改动」+ T-2 |
| INV-2 | C-3d 复用 `_generate_results`（不复制逻辑） |
| INV-3 | C-1 `compute_trial_stats`（ddof=0） |
| INV-4 | C-2 计数分离 |
| INV-5 | C-2 `n_trials == 0` 分支 |
| INV-6 | 引擎既有判定表（`core/trials.py` 零改动） |
| INV-7 | C-3a/b/c；T-11 |
| INV-8 | C-2 非 search 路径 + T-14 |
| INV-9 | C-2 `_prepare_trial_config` |
| INV-10 | C-1 依赖方向 + T-16 |
| INV-11 | C-2 回填/ledger 错误路径 |
| INV-12 | C-3d 幂等 + T-12 |
| L1..L10 | L1..L6 → §6 T-R1..T-R8（五文件 + manifest 两文件）；L7/L8（`generate_report` 6 参数 / `PerformanceAnalyzer`）→ 随 T-R3/T-R4 文件覆盖；L9（golden）→ G9；L10（collect/black/mypy 计数）→ G1/G4/G5（Step 6 F-5 补全） |
| DESIGN R-1..R-6 ↔ IMPL R-1..R-8 | §4 总表。**编号不同义，跨映射**（Step 6 F-3）：DESIGN R-1（seam→私有）↔ IMPL R-2/R-4；DESIGN R-2（ledger 仅 JSONL）↔ IMPL R-1；DESIGN R-3（隔离关闭）↔ IMPL R-3；DESIGN R-4（σ ddof 口径）↔ IMPL §4 行 8（`compute_trial_stats` 独立回退）；DESIGN R-5（`run_id=None`）↔ IMPL R-5；DESIGN R-6（整批回滚 = 不传 `search`）↔ IMPL §4 行 1-3；IMPL 另增 R-6（删 `run_id` 关键字）/ R-7（sanitize 退化）/ R-8（`data_fingerprint` 退化） |
| N-1..N-8 | §10 命令 |
