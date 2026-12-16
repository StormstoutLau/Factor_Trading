# DESIGN — P-064a：选择偏差固定 N 最小集（M1→M3→M7→M2）（Step 3）

> **批次**：P-064a（P-064 三批拆分之第一批；U-1 用户裁决 2026-12-16 = B1c：P-064a 固定 N 最小集 → P-064b 嵌套 walk-forward → P-064c 校正深化）
> **日期**：2026-12-16
> **状态**：**Step 3-10 完成**（2026-12-16；Step 5-9 落码与门禁、Step 10 独立审计 PASS-WITH-COMMENTS 0 P1 / 2 P2 / 10 P3 全落回，见 [CHECKLIST_p064a §10/§12](CHECKLIST_p064a_selection_bias_fixed_n.md)）。D-1..D-14 / INV-1..INV-12 / T-1..T-19 / L1..L10 / R-1..R-8 / N-1..N-8 / O-1..O-3 定稿；承接 Step 2 复审输入 3 项（K-1 双独立 T1 / §3 夹具补全 / U-1 范围收敛）。**Step 4 反方独立复审（3 轮）**：第 1 轮 **FAIL**（**3 P1 / 2 P2 / 12 P3**）→ 全落回 → 第 2 轮实质修订全过、发现编辑残留 1 P1（§3.2 旧段重复）+ 5 P3 → 清理 → 第 3 轮 **PASS（0 P1 / 0 P2 / 0 P3）**；详见 §12。
> **上游**：[RESEARCH_p064](RESEARCH_p064_selection_bias_mechanisms.md)（Step 1-2 **PASS-WITH-COMMENTS** 0 P1 / 1 P2 / 11 P3 全落回，§11；§1.4 子批边界；§7 B7b/B7c/B8a/B9a/B6b 调研倾向）
> **下游**：[IMPL_p064a](IMPL_p064a_selection_bias_fixed_n.md)（Step 5-6 完成）→ [CHECKLIST_p064a](CHECKLIST_p064a_selection_bias_fixed_n.md)（Step 7-10 完成）
> **基线**：`f6eb4b0`（P-064 Step 1-2 文档改动未提交）；collect **1975** / 全量 **1974 passed + 1 skipped** / mypy **173 files 0** / black **373** / lint **3 kept** / lock exit 0 / golden **25**
> **档案位**：T1（Layer-1：新 `core/selection.py` + 新 `core/negative_control.py` + `core/trial_ledger.py` 加法字段 + `batch_backtest/engine.py` opt-in 接线 + 新测试）
> **契约**：SPEC_PROCESS L133（每个关键决策写 **被拒绝的替代方案 + 拒绝理由 + 代价**；新增面过 ADR-0010 三问）｜L131（关键结论引用已核 T1）｜F1-F5｜**许可红线**：TSP Tivelo 为 PolyForm Noncommercial 1.0.0 → 本批零 TSP 代码复制（TSP 嵌套属 P-064b，另批评估）。

---

## 0. ADR-0010 三问（新增面准入）

| 问 | 答 |
|---|---|
| **① 放哪层？** | **Layer-1**：新增纯函数/显式 I/O 模块 `core/selection.py`（M1 有界假设类 + M2 预注册/确认集保管）与 `core/negative_control.py`（M7 负对照 harness，复用 `core.lookahead`）；`core/trial_ledger.py` 加法式 provenance 字段（M3）；`batch_backtest/engine.py` 在 **opt-in** 路径（`SearchOptions.prereg_path` / `SearchOptions.provenance`）接线。不改 `core/engine_v2.py` / `core/oos.py` / `core/lifecycle.py` / `core/walk_forward.py` / `core/validation.py` / `core/trials.py` / 服务层。 |
| **② 激活条件？** | M1/M2：调用方**显式**传 `SearchOptions(prereg_path=...)` 且入口为 `run_param_grid`（因子批拒绝）；M3：调用方显式传 `SearchOptions(provenance=...)` 或 `prereg_path`（`data_slice` 自动派生）；M7：显式调用 `run_leakage_oracle` / `run_placebo_audit`（测试与审计入口）。**无触发即不实现**：`search=None` 路径逐字不变；`search=SearchOptions()` 旧行为不变（JSONL 记录仍不含新键，见 D-6）。 |
| **③ 未激活副作用 = 0？** | 文件系统：不建 `prereg.json` / `confirm_access.jsonl` / 新目录；行为：不校验窗口、不改结果 / 声明 / 水印 / 目录结构；性能：`SearchOptions` 两次 `is None` 判断（`provenance is None and prereg_path is None` → 新字段全 `None`、零派生）。**模块级 `import core.selection` / `core.negative_control` 存在**（纯标准库 + numpy/pandas/scipy，import 零 I/O、零全局状态、零网络；`negative_control` import `core.lookahead` / `core.trials`，无副作用）。 |

---

## 1. 目标与范围（对 RESEARCH §1.4 的**落地收敛**）

### 1.1 目标（固定 N 最小集，按 §14.6 顺序 M1 → M3 → M7 → M2）

1. **M1 有界假设类**：预注册声明 `HypothesisSpec`（参数离散域 + 候选上限 + 轮数固定 1）→ 确定性枚举全部候选（N 可复算）；绑定到 `run_param_grid` 时，实际候选集必须与声明完全一致，任何多余/缺失/重复候选在**执行前**拒绝。
2. **M3 试验账本补齐**：`TrialRecord` 加法式携带 provenance（`code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice`），并由预注册绑定写入 `prereg_hash`；保留 P-062 的 summary 9 键与 CSV 9 列契约。**非确定性重跑记为新试验**由既有「一项 search 一个全新 ledger」机制承担（重复 ledger 仍拒绝）。
3. **M7 负对照 / 泄漏审计**：纯函数 harness —— ① **泄漏 oracle**：复用 `core.lookahead.check_lookahead`（其 delete=截断未来 / perturb=未来扰动×1.5 两变体即 M7「未来扰动测试」的载体），故意泄漏的信号必须 `detected`、因果信号必须 `no_difference`，二者同时满足才 `passed=True`；**全 0 / 全 NaN 退化数据**下 leaky 不触发 → `passed=False`（fail-closed；非零常数序列被 perturb ×1.5 改变仍判 `detected`，不属退化，见 §3.2）；② **安慰剂搜索**：零漂移合成收益上重跑选择 + DSR 校正层，以 `DSR ≥ 1−α` 为"假阳性"，其比例不得高于名义 α 的统计上界（`α + 3·sqrt(α(1−α)/n)`），且**所有实验 DSR 必须有限**（非有限即不通过）。
4. **M2 预注册 + 确认集保管**：不可覆盖、带内容哈希的 `prereg.json`（假设类 + N 预算 + 指标 + 确认集区间 + 创建日）；篡改/损坏/缺键即拒绝加载；搜索窗口必须显式早于确认集（`cfg.end_date < confirm_set.start`，严格），且**禁止网格候选参数覆盖窗口键** `start_date`/`end_date`（防 `_apply_params` 绕过）；确认集访问账本 `confirm_access.jsonl` 一次性消费（同一 `prereg_hash` 二次 `consume` 抛错）。
5. 默认路径零行为变更、零新增依赖、零改动既有契约锁（§6）。

### 1.2 范围内（落码清单）

- `core/selection.py`（新）：`ParamDomain` / `HypothesisSpec` / `ConfirmationSet` / `Preregistration` / `prereg_fingerprint` / `write_preregistration` / `load_preregistration` / `validate_candidates_against_prereg` / `ensure_search_before_confirmation` / `ConfirmationLedger`；
- `core/negative_control.py`（新）：`LeakageOracleReport` / `PlaceboAuditResult` / `run_leakage_oracle` / `run_placebo_audit`；
- `core/trial_ledger.py`（改，加法）：`SearchProvenance` / `SearchOptions` +2 字段 / `TrialRecord` +6 可选字段（JSONL 仅在非 None 时写入新键）；
- `batch_backtest/engine.py`（改，opt-in）：`_run_search(..., kind=...)`；预注册加载 / 候选校验 / 窗口校验 / `prereg.json` 落盘 / provenance 填充；
- 新测试 2 文件 **19 例**（`tests/test_p064a_fixed_n_selection.py` T-1..T-14 + `tests/test_p064a_negative_control.py` T-15..T-19）；
- 文档：`CHANGELOG.md` / `docs/CODE_WIKI.md`（Step 9/10 DOC 项，本步不写）。

### 1.3 明确不在范围（见 §10 范围守卫）

P-064b（嵌套 walk-forward / purge / embargo / `selected`·`cross`·`benchmark` / 稳健分 / 五项发布门槛）；P-064c（M4 `N_eff` / M5 MCS·no-regret·SPA / M6 anytime-valid / M8 组织门禁其余流程）；PBO/CSCV；DSR 公式修改（`core/trials.py` 零改）；`core/validation.py` 声明 / 水印接线（U-11 维持 pending）；`core/oos.py` / `core/lifecycle.py` / `core/walk_forward.py` / `core/walk_forward_engine.py`；`run_factors` / `run_all_factors` 的预注册绑定（仅 provenance 可用；`prereg_path` 显式拒绝）；并发写 ledger 锁（O-P062-2）；search resume（O-P062-1）；LLM 接入 / 真实模型调用 / prompt 执行；CLI / CI job；P-046d / U-VR-4 / U-UI-2..4 / P-060c / O-OA13-1..6 / O-P062-* / U-P051b-12..14。

---

## 2. 架构与改动面

| 文件 | 动作 | 规模（预估） | 说明 |
|---|---|---|---|
| `core/selection.py` | **新建** | ≈ 330 行 | M1 + M2：纯函数核 + 显式 I/O（`write_preregistration` / `load_preregistration` / `ConfirmationLedger`）；只依赖标准库 + numpy（标量归一用） |
| `core/negative_control.py` | **新建** | ≈ 210 行 | M7：`run_leakage_oracle`（复用 `core.lookahead`）+ `run_placebo_audit`（复用 `core.trials.deflated_sharpe_ratio` / `per_period_sharpe`）；纯函数/确定性 RNG |
| `core/trial_ledger.py` | 改（加法） | +70 / −5 | `SearchProvenance`；`SearchOptions` +`provenance`/`prereg_path`；`TrialRecord` +6 可选字段；`append` 仅写入非 None 新键（保 P-062 JSONL 逐字面） |
| `batch_backtest/engine.py` | 改（opt-in） | +90 / −8 | `_run_search(..., kind="grid"/"factors")`；预注册加载/校验/落盘；provenance 填充（失败 trial 也带） |
| `tests/test_p064a_fixed_n_selection.py` | **新建** | ≈ 520 行 / 14 例 | T-1..T-14（M1 4 / M2 6 / M3 4） |
| `tests/test_p064a_negative_control.py` | **新建** | ≈ 230 行 / 5 例 | T-15..T-19（M7） |
| `CHANGELOG.md` / `docs/CODE_WIKI.md` | 改 | — | DOC1 / DOC2（Step 9/10） |

**依赖方向**：`batch_backtest/engine.py` → `core.selection` + `core.trial_ledger`；`core.selection` 不 import `batch_backtest` / `core.engine_v2` / `core.manifest` / `core.trial_ledger`（保持独立，无循环）；`core.negative_control` → `core.lookahead` + `core.trials`（只读复用）；`core.trial_ledger` **不** import `core.selection`（`SearchOptions.prereg_path` 用 `Path` 传递，由 batch 层加载校验）。

**数据流（预注册 + 搜索 + 确认集）**

```
[离线，一次性]
HypothesisSpec(domains, max_candidates, max_rounds=1)
  └─ expand_candidates() → N 个确定性候选（顺序 = 声明顺序笛卡尔积）
Preregistration(registration_id, hypothesis, n_budget, metric, confirm_set, created_at)
  └─ write_preregistration(path, prereg)  → prereg.json（含 content_hash；存在即拒绝覆盖）

[搜索时，opt-in]
run_param_grid(grid, search=SearchOptions(prereg_path=..., ledger_dir=..., provenance=...))
  │
  ├─ 0. load_preregistration(prereg_path)  → 校验 schema/hash；失败 → PreregError（零副作用）
  ├─ 1. validate_candidates_against_prereg(prereg, units.params)
  │        └─ 候选与声明不全等 / 含窗口键 start_date·end_date / 非标量 / 类型不符 → PreregViolationError
  ├─ 2. 预检 ledger_dir/prereg.json 不存在；ensure_search_before_confirmation(prereg, start_date, end_date)
  │        └─ end_date 缺失 / end_date >= confirm_set.start → PreregViolationError
  ├─ 3. TrialLedger(search_id, ledger_dir)（区域不存在才可建）
  ├─ 4. write_preregistration(ledger_dir / "prereg.json", prereg)  ← 绑定副本（同 hash）
  ├─ 5. 逐 trial 执行（同 P-062 两阶段）→ 每条 TrialRecord 带 provenance + prereg_hash
  └─ 6. finalize（summary.json 9 键 / trials.csv 9 列不变；prereg.json + trials.jsonl 新增）

[确认集评估前（最后，仅一次）]
ConfirmationLedger(confirm_access.jsonl).consume(prereg_hash, actor=..., at=...)
  ├─ 首次 → 追加一行 {prereg_hash, actor, at} 并返回
  └─ 再次同 hash → ConfirmationAlreadyUsedError（log 不变）
```

---

## 3. 模块设计

### 3.1 `core/selection.py`（M1 + M2，新建）

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from itertools import product
from pathlib import Path
from typing import Any, Mapping, Sequence

PREREG_SCHEMA_VERSION = "1.0"
PREREG_FILENAME = "prereg.json"
CONFIRM_ACCESS_FILENAME = "confirm_access.jsonl"
PREREG_METRICS = ("dsr", "per_period_sharpe", "annualized_sharpe")
PREREG_FORBIDDEN_PARAM_KEYS = ("start_date", "end_date")
SUPPORTED_MAX_ROUNDS = 1
PREREG_HASH_LEN = 64
HYPOTHESIS_FP_LEN = 16


class SelectionError(ValueError):
    """选择偏差最小集异常基类（继承 ValueError，便于调用方统一捕获）。"""

class HypothesisError(SelectionError):
    """M1 假设类 / 候选域 / 候选上限非法。"""

class PreregError(SelectionError):
    """M2 预注册读写 / 校验 / schema / 篡改 / 访问账本非法。"""

class PreregViolationError(PreregError):
    """M2 搜索与预注册绑定冲突（候选集不匹配 / 窗口重叠 / 入口不支持）。"""

class ConfirmationAlreadyUsedError(PreregError):
    """M2 同一 prereg_hash 的确认集已被消费（一次性）。"""


def canonical_json(value: Any) -> str:
    """确定性 JSON：sort_keys、紧凑分隔符、不转义非 ASCII（与 core.strategy.canonical_json 同语义）。"""

def _normalize_scalar(value: Any) -> Any:
    """标量归一：numpy 标量 → python；仅接受 None/bool/int/float/str；浮点须有限；拒绝容器。"""


@dataclass(frozen=True)
class ParamDomain:
    """离散参数域（M1）：有限取值集合，顺序即声明顺序。"""

    name: str
    values: tuple[Any, ...]

    def __post_init__(self) -> None:
        ...  # name 非空 str；values 归一为 tuple；非空；元素为标量且有限；
             # 去重检查（重复按 canonical_json 判定 → HypothesisError）

    def to_dict(self) -> dict[str, Any]: ...          # {"name": ..., "values": [...]}
    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ParamDomain": ...


@dataclass(frozen=True)
class HypothesisSpec:
    """有界假设类（M1）：给定 manifest 可枚举全部候选（N 可复算）。"""

    spec_id: str
    domains: tuple[ParamDomain, ...]
    max_candidates: int
    max_rounds: int = 1

    def __post_init__(self) -> None:
        ...  # spec_id 非空；domains 非空 tuple；域名唯一；
             # max_rounds 必须 == SUPPORTED_MAX_ROUNDS（否则 HypothesisError：
             #   「P-064a 仅支持 max_rounds=1（自适应多轮属 P-064c M6）」）；
             # max_candidates int（非 bool）>= 1；
             # 先算 total = prod(len(d.values))，若 total > max_candidates → HypothesisError（不物化）

    @property
    def candidate_count(self) -> int: ...            # 产品计数（int，已在 __post_init__ 校验 ≤ cap）
    @property
    def fingerprint(self) -> str: ...                # sha256(canonical_json(self.to_dict()))[:16]
    def expand_candidates(self) -> tuple[dict[str, Any], ...]:
        """按 domains 声明顺序笛卡尔积 → tuple[dict[name, value]]（确定性）。"""
    def to_dict(self) -> dict[str, Any]: ...
    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HypothesisSpec": ...


@dataclass(frozen=True)
class ConfirmationSet:
    """确认集区间（闭区间，YYYY-MM-DD；仅声明，不含价格）。"""

    start: str
    end: str

    def __post_init__(self) -> None: ...             # ISO 日期；start <= end；否则 PreregError
    def to_dict(self) -> dict[str, Any]: ...
    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConfirmationSet": ...


@dataclass(frozen=True)
class Preregistration:
    """预注册清单（M2）：假设类 + N 预算 + 指标 + 确认集区间 + 创建日。"""

    registration_id: str
    hypothesis: HypothesisSpec
    n_budget: int
    metric: str
    confirm_set: ConfirmationSet
    created_at: str

    def __post_init__(self) -> None:
        ...  # registration_id 非空；n_budget int（非 bool）>= 1 且 >= hypothesis.candidate_count；
             # metric ∈ PREREG_METRICS；created_at 为 ISO 日期

    @property
    def candidate_count(self) -> int: ...           # hypothesis.candidate_count
    @property
    def fingerprint(self) -> str: ...               # prereg_fingerprint(self)（64 hex）
    def to_dict(self) -> dict[str, Any]: ...        # 不含 content_hash 的 canonical 载荷
    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Preregistration": ...


def prereg_fingerprint(prereg: Preregistration) -> str:
    """sha256(canonical_json({schema_version, **prereg.to_dict()})) → 64 hex。"""

def write_preregistration(path: Path, prereg: Preregistration) -> Path:
    """写 prereg.json（含 schema_version + content_hash）。
    已存在 → PreregError（不可覆盖）；父目录不存在则创建；tmp + replace 原子落盘；
    OSError 向上抛由调用方包装。返回写入路径。
    """

def load_preregistration(path: Path) -> Preregistration:
    """读 + schema_version 校验 + content_hash 重算比对 + from_dict 重建。
    缺文件 / JSON 损坏 / 缺键 / 未知 schema / hash 不匹配 → PreregError（不静默降级）。
    """

def validate_candidates_against_prereg(
    prereg: Preregistration, candidates: Sequence[Mapping[str, Any]]
) -> None:
    """候选集必须与 hypothesis.expand_candidates() 完全一致（顺序无关、重数敏感）。
    先对每个 candidate 的键值做 _normalize_scalar + 禁止键/类型校验：
    - 任一键 ∈ PREREG_FORBIDDEN_PARAM_KEYS = ("start_date", "end_date") → PreregViolationError
      （防网格通过 _apply_params 覆盖搜索窗口、绕过确认集守卫）；
    - 值非标量（dict/list/tuple/set）或非有限浮点 → PreregViolationError（M1 仅标量域）；
    - numpy 标量经 _normalize_scalar 归一后参与 canonical_json；1 / 1.0 / True 视为不同候选。
    比对 sorted(canonical_json(...))；不一致 → PreregViolationError（列多/缺/重数摘要，截断 5 条）。
    """

def ensure_search_before_confirmation(
    prereg: Preregistration,
    *,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """绑定预注册的搜索窗口必须严格早于确认集：
    日期严格校验 `^\\d{4}-\\d{2}-\\d{2}$` + date.fromisoformat + isoformat()==原串（拒绝 20261216）；
    end_date 缺失 → PreregViolationError（无法证明未触碰确认集）；
    end_date 格式非法 → PreregViolationError；
    start_date 可为 None（= 数据起点）；若给出则须格式合法且 start_date <= end_date；
    end_date >= confirm_set.start → PreregViolationError（闭区间重叠）。
    """


class ConfirmationLedger:
    """确认集一次性访问账本（append-only JSONL；显式 at / actor；单进程无锁）。
    每次 records()/used()/consume() 都从文件重读（不在内存缓存）；坏 JSON 行 / 缺键 / 非 dict
    → PreregError（不静默跳过）；used()/consume() 均先校验 prereg_hash 为 64 位小写 hex。
    """

    def __init__(self, path: Path) -> None: ...      # 仅存路径；不创建文件
    def records(self) -> list[dict[str, Any]]: ...   # 文件不存在 → []；坏行 → PreregError
    def used(self, prereg_hash: str) -> bool: ...    # 每次重读文件
    def consume(self, prereg_hash: str, *, actor: str, at: str) -> dict[str, Any]:
        """校验 hash 64 hex、actor 非空、at 严格 YYYY-MM-DD；重读文件，已存在同 hash →
        ConfirmationAlreadyUsedError（日志不追加）；否则 mkdir parents + 追加一行并 flush，返回记录。
        """
```

**边界披露（M2）**：`ConfirmationSet` 只保存区间声明与哈希；"LLM 不可见确认集"属**流程约束**（只给 schema 不给价格）——代码层能强制的是「哈希不可篡改 + 搜索窗口不重叠 + 确认集消费一次性 + 审计日志」，不宣称物理隔离。**`ParamDomain` 仅标量域**：容器值（如 `factor_files` 列表）与 `Path` 不可进预注册（`Path` 需先转 `str`）；`1` / `1.0` / `True` 在 canonical JSON 中互异，视为不同候选。**日期严格性**：所有日期字段（`ConfirmationSet.start/end`、`created_at`、`Consume.at`、`cfg.start_date/end_date`）统一用「正则 `^\d{4}-\d{2}-\d{2}$` + `date.fromisoformat` + 回写相等」校验（Python 3.12 的 `date.fromisoformat("20261216")` 会被接受，必须显式拦住）。

### 3.2 `core/negative_control.py`（M7，新建）

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from core.lookahead import LookaheadReport, check_lookahead
from core.trials import deflated_sharpe_ratio, per_period_sharpe

DEFAULT_PLACEBO_EXPERIMENTS = 200
DEFAULT_PLACEBO_TRIALS = 8
DEFAULT_PLACEBO_DAYS = 250
DEFAULT_PLACEBO_ALPHA = 0.05
DEFAULT_PLACEBO_SEED = 20261216
PLACEBO_RETURN_STD = 0.01
Z_CRITICAL_BOUND = 3.0
ORACLE_DATES = 12
ORACLE_CODES = ("000001", "000002")


@dataclass(frozen=True)
class LeakageOracleReport:
    passed: bool
    leaky_status: str
    safe_status: str
    leaky_report: LookaheadReport
    safe_report: LookaheadReport

    def to_dict(self) -> dict[str, Any]:
        ...  # {"passed", "leaky_status", "safe_status", "leaky": report.to_dict(), "safe": report.to_dict()}


def run_leakage_oracle(
    data: Optional[Mapping[str, pd.DataFrame]] = None,
    *,
    cut_points: Optional[Sequence[Any]] = None,
    now: Optional[datetime] = None,
) -> LeakageOracleReport:
    """泄漏 oracle（M7①）：同一数据上跑两个信号函数并复用 core.lookahead.check_lookahead：
    - leaky_fn: data["close"].iloc[-1]（基线取整段远行；delete 截断未来后取截点行 → 值变 → "detected"；
      同时 lookahead 的 perturb 变体对未来行 ×1.5 即「未来扰动测试」）；
    - safe_fn : data["close"].loc[index <= cut].tail(3).mean()（期望 "no_difference"）。
    passed = (leaky_status == "detected" and safe_status == "no_difference")。
    退化数据：**全 0 或全 NaN** 序列下 perturb/delete 均不改变输出 → leaky="no_difference" → passed=False
    （fail-closed）。**非零常数**（如 10.0）会被 perturb ×1.5 改变 → 仍 "detected" → passed=True，
    不属退化反例（Step 4 P1-2 实测）。data=None 时用内置确定性夹具：
    dates=pd.bdate_range("2024-01-02", periods=12)，codes=("000001","000002")，
    close=10.0 + arange(12)[:,None] + 0.1*arange(2)[None,:]（非退化 ramp）。
    边界：继承 core.lookahead 的抽样检查边界（非全时点无泄漏证明）。
    """


@dataclass(frozen=True)
class PlaceboAuditResult:
    n_experiments: int
    n_trials: int
    n_days: int
    alpha: float
    seed: int
    false_positives: int
    n_finite: int
    false_positive_rate: float
    max_rate: float
    passed: bool

    def to_dict(self) -> dict[str, Any]: ...


def run_placebo_audit(
    *,
    n_experiments: int = DEFAULT_PLACEBO_EXPERIMENTS,
    n_trials: int = DEFAULT_PLACEBO_TRIALS,
    n_days: int = DEFAULT_PLACEBO_DAYS,
    alpha: float = DEFAULT_PLACEBO_ALPHA,
    seed: int = DEFAULT_PLACEBO_SEED,
) -> PlaceboAuditResult:
    """安慰剂搜索（M7②，纯统计层）：每实验以 rng=np.random.default_rng(seed+i) 生成
    n_trials × n_days 的零漂移正态收益（std=PLACEBO_RETURN_STD=0.01），逐候选算
    per_period_sharpe(returns, risk_free_rate_per_period=0.0) → 选最大者 → 以全部有限候选
    Sharpe 的 std(ddof=0) 与有限候选数 n_trials 调
    deflated_sharpe_ratio(best_returns, n_trials=…, trial_sharpe_ratio_std=…, risk_free_rate=0.0)。
    假阳性 = DSR 有限且 ≥ 1−alpha（**不是** corrected 布尔；P03 已证 corrected=True 仅表流程）。
    n_finite = DSR 有限（非 NaN）的实验数；**passed = (n_finite == n_experiments) and rate <= max_rate**
    （DSR 全 NaN 的退化实现必须失败，不能因 0 假阳性而绿——Step 4 P2-2）。
    max_rate = min(1.0, alpha + 3·sqrt(alpha·(1−alpha)/n_experiments))；
    校验：n_experiments>=1、n_trials>=2、n_days>=3、0<alpha<=0.5、seed int（非 bool）；否则 ValueError。
    边界：只验证「选择 + DSR 校正」统计层，不替代端到端全流程；端到端单夹具 T-19（非分布性覆盖）。
    """
```

### 3.3 `core/trial_ledger.py`（M3，加法式修改）

新增/修改（保持模块只依赖标准库 + numpy，不 import selection / engine / manifest）：

```python
@dataclass(frozen=True)
class SearchProvenance:
    """搜索 provenance（M3；全部可选，未知 → None，不伪造）。"""

    code_hash: str | None = None        # 非 None 时须非空 str
    model_version: str | None = None    # 非 None 时须非空 str（LLM/模型版本）
    prompt_hash: str | None = None      # 非 None 时须非空 str
    temperature: float | None = None    # 非 None 时须有限、非 bool 且 >= 0.0
    data_slice: str | None = None       # 非 None 时须非空 str；None → batch 层派生默认值

    def __post_init__(self) -> None: ...  # 非法 → ValueError

@dataclass(frozen=True)
class SearchOptions:
    search_id: str | None = None
    ledger_dir: Path | None = None
    isolate_outputs: bool = True
    prefix: str = "search"
    resume: bool = False
    provenance: SearchProvenance | None = None   # P-064a 加法
    prereg_path: Path | None = None              # P-064a 加法（由 batch 层 load/校验）

@dataclass(frozen=True)
class TrialRecord:
    # …（P-062 原 12 字段逐字保留）…
    started_at: str
    finished_at: str
    # P-064a 加法（默认 None；JSONL 仅在非 None 时写入这些键，见 D-6）
    code_hash: str | None = None
    model_version: str | None = None
    prompt_hash: str | None = None
    temperature: float | None = None
    data_slice: str | None = None
    prereg_hash: str | None = None
```

- `TrialLedger.append`：`payload = asdict(record)`；`params` 走 `_normalize`；**对 6 个新键中值为 None 的从 payload 删除**（`_OPTIONAL_RECORD_KEYS = ("code_hash", "model_version", "prompt_hash", "temperature", "data_slice", "prereg_hash")`）→ 旧路径 JSONL 与 P-062 逐字面一致；非 None 保留。`records()` 不变（`TrialRecord(**json.loads(line))` 对缺失新键用默认 None）。
- **不改** `_CSV_FIELDS`（9 列）、`finalize` 的 summary 键集（9 键，`SUMMARY_KEYS` 断言保持）。
- `_CSV_FIELDS` 不变意味着新 provenance 仅在 JSONL/`prereg.json` 可见（披露，见 O-2）。

### 3.4 `batch_backtest/engine.py`（opt-in 接线）

```python
def run_param_grid(self, param_grid, *, search: SearchOptions | None = None, **engine_kwargs):
    ...
    if search is not None:
        ...
        return self._run_search(units, search, engine_kwargs, kind="grid")

def run_factors(self, factor_names, *, search: SearchOptions | None = None, **engine_kwargs):
    ...
    if search is not None:
        ...
        return self._run_search(units, search, engine_kwargs, kind="factors")
```

`_run_search(self, units, search, engine_kwargs, *, kind: str = "grid")` 步骤（在现有 L302 注释后、`TrialLedger` 构造前插入 0-2；`kind` 有默认 `"grid"`，两处内部调用显式传 `"grid"` / `"factors"`）：

```python
if search.resume: raise NotImplementedError(...)          # 既有
if not units: raise ValueError(...)                       # 既有

prereg = None
prereg_hash: str | None = None
if search.prereg_path is not None:
    if kind != "grid":
        raise PreregViolationError("prereg 仅支持 run_param_grid 参数网格搜索")
    prereg = load_preregistration(Path(search.prereg_path))
    validate_candidates_against_prereg(prereg, [params for _, params, _ in units])
    ensure_search_before_confirmation(
        prereg,
        start_date=self.base_config.start_date,
        end_date=self.base_config.end_date,
    )
    prereg_hash = prereg_fingerprint(prereg)
    target_ledger_dir = Path(search.ledger_dir or Path(self.base_config.output_dir))
    if (target_ledger_dir / PREREG_FILENAME).exists():
        raise PreregError("ledger_dir 已含 prereg.json：请更换 ledger_dir")

...  # 既有 base_dir / data_fp / grid_fp / search_id 解析
ledger = TrialLedger(search_id, Path(search.ledger_dir or base_dir))
if prereg is not None:
    try:
        write_preregistration(ledger.ledger_dir / PREREG_FILENAME, prereg)
    except OSError as exc:
        raise RuntimeError(f"预注册写入失败（登记即承诺，中止）: {exc}") from exc

provenance_active = search.provenance is not None or prereg_hash is not None
provenance = search.provenance or SearchProvenance()
base_data_slice = (
    provenance.data_slice
    if provenance.data_slice is not None
    else _format_data_slice(self.base_config, data_fp)
)
data_fp_cache: dict[tuple[Any, ...], str] = {_data_fp_cache_key(self.base_config): data_fp}
```
循环内（现有 try 之前初始化，确保失败 trial 有值）：
- 循环体首行：`data_slice = base_data_slice if provenance_active else None`；
- try 内 `cfg = factory(); unmatched = _apply_params(...)` 之后、`_prepare_trial_config` 之前（或之后均可，`data_fingerprint` 只看 data_dir/文件名）：
  - 若 `provenance_active and provenance.data_slice is None`：
    `trial_fp = _trial_data_fp(cfg, data_fp_cache)`（缓存命中复用；网格改 `data_dir` / `factor_files` 时按 trial cfg 重算）；
    `data_slice = _format_data_slice(cfg, trial_fp)`。
- `TrialRecord(...)` 增参（**门控**：仅在 `provenance_active` 时传非 None 值，否则 6 个新字段全默认 `None`）：
  `code_hash=provenance.code_hash if provenance_active else None`,
  `model_version=provenance.model_version if provenance_active else None`,
  `prompt_hash=provenance.prompt_hash if provenance_active else None`,
  `temperature=provenance.temperature if provenance_active else None`,
  `data_slice=data_slice if provenance_active else None`,
  `prereg_hash=prereg_hash if provenance_active else None`。

`_format_data_slice(cfg, data_fp) -> str`（模块级纯函数或 `@staticmethod`）：
```python
f"{cfg.start_date or '*'}..{cfg.end_date or '*'};data_fp={data_fp}"
```
`_data_fp_cache_key(cfg) -> tuple`（缓存键）：`(str(cfg.data_dir), cfg.close_file, cfg.open_file, cfg.high_file, cfg.low_file, cfg.adj_factor_file, cfg.suspend_file, cfg.industry_file, cfg.st_file, cfg.mktcap_file, tuple(cfg.factor_files))`；`_trial_data_fp(cfg, cache)` 未命中则调 `data_fingerprint(cfg)` 存入 → 每 trial 的 `data_fp` 反映其实际数据配置（Step 4 P2-1），相同数据配置复用不重复 sha256。
→ **门控不变式**：`search.provenance is None and search.prereg_path is None` 时 `provenance_active=False`，不派生 `data_slice`、6 个新字段全 `None` → 旧 `SearchOptions()` 路径 JSONL 仍为 12 键（Step 4 P1-1 落回）。

**失败语义**：预注册加载/校验失败 / 预检目录已有 `prereg.json` 发生在 `TrialLedger` 构造**之前** → 不产生 ledger 目录、不产生任何 trial/输出（fail-fast）。`write_preregistration` 的 `PreregError` 原样上抛；`OSError` 包 `RuntimeError`（与 ledger 写入失败同模式，登记即承诺）。`prereg_path` 应位于 `ledger_dir` 之外（若等于 `ledger_dir/prereg.json` 会被预检拒绝）。

### 3.5 复用面（零修改）

- `core.lookahead.check_lookahead`（U-TSP-1）：M7① 直接复用其 `detected` / `no_difference` 状态与 `LookaheadReport.to_dict()`；不改其容差 / 六态 / 边界。
- `core.trials.per_period_sharpe` / `deflated_sharpe_ratio` / `expected_max_sharpe_ratio`：M7② 直接复用；不改 DSR 公式与判定表。
- `core.trial_ledger.data_fingerprint` / `param_fingerprint` / `sanitize_token` / `compute_trial_stats`：沿用 P-062。

---

## 4. 不变式（INV-1..INV-12）

1. **INV-1 默认零行为**：`search=None` 路径逐字不变；`SearchOptions()` 旧用法（`provenance is None and prereg_path is None`）不新建 `prereg.json`、不校验窗口、`provenance_active=False` → JSONL 记录不含新键（仍 12 键）/ CSV 9 列 / summary 9 键 / results 与 `last_search` 语义不变。
2. **INV-2 P-062 契约保持**：`TrialRecord` 默认构造往返相等（T-1）；`trials.csv` 表头恰 9 列；`summary.json` 恰 9 键；`Backfill` 6 键不变。
3. **INV-3 M1 确定性**：同一 `HypothesisSpec` 的 `expand_candidates()` 顺序与内容确定；`fingerprint` 稳定且对域值/域名/上限敏感；候选总数 `≤ max_candidates` 且在展开前校验；`max_rounds` 仅接受 1。
4. **INV-4 M1/M2 执行前 fail-fast**：预注册加载失败 / 候选集不匹配 / 候选含窗口键 `start_date`·`end_date` / 窗口重叠 / ledger_dir 已存在 `prereg.json` / 因子批绑定 prereg → 在 `TrialLedger` 创建前抛错（零 ledger 目录、零输出目录、零 trial）。
5. **INV-5 预注册不可篡改**：`write_preregistration` 拒绝覆盖已存在文件；`content_hash` 覆盖 `{schema_version, registration_id, hypothesis, n_budget, metric, confirm_set, created_at}`；`load_preregistration` 重算不一致即 `PreregError`。
6. **INV-6 确认集一次性**：同一 `prereg_hash` 第二次 `ConfirmationLedger.consume` 抛 `ConfirmationAlreadyUsedError` 且日志不追加；不同 hash 互不影响；日志只追加不改写。
7. **INV-7 搜索窗口与确认集不重叠**：绑定预注册时 `end_date` 必须显式且严格 `YYYY-MM-DD`，`start_date` 可为 `None`（若给出须合法）；`start_date <= end_date < confirm_set.start`（严格）；且**任何候选参数键不得为 `start_date`/`end_date`**（`_apply_params` 的 `hasattr(config, key)` 回落不可用网格覆盖窗口；Step 4 P1-3）。
8. **INV-8 provenance 诚实**：`provenance_active = (search.provenance is not None or prereg_path 绑定)`；未激活时 6 个新字段全 `None`；激活时未提供的 provenance 字段保持 `None`（不猜测不伪造）；`data_slice` 缺省按 `{start or '*'}..{end or '*'};data_fp={16hex}` 派生，其中 `data_fp` 按**该 trial 的 cfg**（缓存）计算，网格改 `data_dir`/`factor_files` 时反映其真实数据指纹（Step 4 P2-1）；所有 trial（含失败）记录同一 provenance 与 `prereg_hash`（失败 trial 在 cfg 解析前回退 base cfg 的 `data_slice`，解析后使用已解析 cfg 的派生值）。
9. **INV-9 向后兼容回读**：P-062 旧 JSONL 行（无新键）可被 `records()` 回读为新 `TrialRecord`（新字段默认 `None`）。
10. **INV-10 泄漏 oracle 有效性**：默认确定性 ramp 夹具下 `run_leakage_oracle().passed is True`（leaky=`detected`，safe=`no_difference`）；**全 0 / 全 NaN 退化数据**下 leaky 不触发 → `passed=False`（不伪造通过）；非零常数（10.0）经 perturb ×1.5 仍 `detected`（非退化反例，Step 4 P1-2 已披露）；不修改 `core/lookahead.py`。
11. **INV-11 安慰剂确定性与判据**：给定 seed 结果逐位可复现；`false_positive_rate == false_positives / n_experiments`；`passed` 仅当 **`n_finite == n_experiments` 且** 率 ≤ `alpha + 3·sqrt(alpha(1-alpha)/n_experiments)`；假阳性定义为 `DSR ≥ 1−alpha`（不是 `corrected`）；`0 < alpha <= 0.5` 校验；DSR 全 NaN 的退化实现必须 `passed=False`（Step 4 P2-2）。
12. **INV-12 依赖与改动面**：零新依赖；`core/trials.py` / `core/validation.py` / `core/oos.py` / `core/lifecycle.py` / `core/walk_forward.py` / `core/engine_v2.py` / `core/lookahead.py` 零改动；`core/trial_ledger.py` 不 import `core.selection`。

---

## 5. 测试设计（T-1..T-19；2 测试文件）

> 新测试文件：`tests/test_p064a_fixed_n_selection.py`（T-1..T-14）+ `tests/test_p064a_negative_control.py`（T-15..T-19）。夹具沿用 `_synth_fixture` / 闭式合成数据（禁录制）；总例数 **19**。

| # | 文件 | 覆盖 | 断言要点 |
|---|---|---|---|
| **T-1** | fixed_n | M1 校验与枚举 | 正常构造枚举数量/顺序（`tuple[dict]`）；重复域名/重复值/空域/`max_rounds=2`/`max_candidates` 小于乘积 → `HypothesisError`；超限**不物化**（大域乘积 cap=1 → 立即抛）；`max_candidates` 允许等于乘积 |
| **T-2** | fixed_n | M1 往返与指纹 | `to_dict`→`from_dict` 相等；`fingerprint` 为 16 hex 且对域值/上限/域顺序敏感；`ParamDomain.from_dict` 归一 numpy 标量；候选含 `np.int64` 经 `validate_candidates_against_prereg` 通过；含 list/dict 或 NaN → `PreregViolationError`；`1`/`1.0`/`True` 互异 |
| **T-3** | fixed_n | M1+M2 绑定 happy path | 小型夹具（20 日 4 标的，`target_count:[1,2]`）→ `HypothesisSpec(domains=(target_count (1,2),), max_candidates=2)` + `Preregistration` + `run_param_grid(grid, search=SearchOptions(prereg_path=..., ledger_dir=...))`：成功 2 trial、`ledger_dir/prereg.json` 存在且 `load_preregistration` 相等、`records()` 每条 `prereg_hash == prereg.fingerprint`、`summary` 9 键 |
| **T-4** | fixed_n | M1/M2 绑定拒绝 | 网格多一个候选（`[1,2,3]`）/少一个（`[1]`）→ `PreregViolationError`；候选含窗口键 `end_date`（即使 prereg 域也声明 `end_date`）→ `PreregViolationError`；ledger_dir 不存在（零副作用）；`run_factors(..., search=SearchOptions(prereg_path=...))` 与 `run_all_factors(search=SearchOptions(prereg_path=...))` → `PreregViolationError` |
| **T-5** | fixed_n | M2 预注册校验 | 非法 metric / `n_budget < candidate_count` / `confirm_set` 逆序或非法日期（含 `20261216`）/ `created_at` 非法 → `PreregError`；合法 `n_budget > candidate_count` 允许 |
| **T-6** | fixed_n | M2 写读与不可覆盖 | `write_preregistration` 返回路径，文件含 `schema_version` + `content_hash`；二次写同路径 → `PreregError` 且原文件未变；`load_preregistration` 往返相等；若 `ledger_dir/prereg.json` 预先存在 → `run_param_grid` 在 `TrialLedger` 前抛 `PreregError`（不生成 trials） |
| **T-7** | fixed_n | M2 篡改/损坏拒绝 | 修改 JSON 任一字段（如 `n_budget`）→ `PreregError`（hash 不匹配）；删除 `content_hash` / 坏 JSON / 缺文件 / 未知 `schema_version` / 缺键 / 未知多键 → `PreregError` |
| **T-8** | fixed_n | M2 搜索窗口守卫 | `end_date=None` → `PreregViolationError`；`end_date` 非法格式（`"20261216"`）→ `PreregViolationError`；`end_date == confirm_set.start` 或晚于 → `PreregViolationError`；`start_date > end_date` → `PreregViolationError`；`start_date=None` 允许；`end_date < confirm_set.start` → 通过；验证发生在 ledger 创建前（ledger_dir 不存在）；`validate_candidates_against_prereg` 对窗口键拒绝（与 T-4 联动） |
| **T-9** | fixed_n | M2 确认集一次性 | `ConfirmationLedger.consume` 首次返回记录、`records()` 一行；同 hash 二次 → `ConfirmationAlreadyUsedError` 且行数仍 1；**新实例** 再消费同 hash 仍抛错（每次读盘）；另一 hash 可消费；`used()` 真/假；非法 hash/actor/at（含 `"20261216"`）→ `PreregError` |
| **T-10** | fixed_n | M2 账本回读与边界 | 不存在的文件 `records()==[]`、`used() is False`；`consume` 自动建父目录；旧日志行回读为 dict；坏 JSON 行 / 缺键 / 非 dict 行 → `PreregError`；`at` 格式错误拒绝；`confirm_access.jsonl` 不在 search ledger_dir 自动生成（只有显式 consume） |
| **T-11** | fixed_n | M3 `SearchProvenance` | 默认全 None；temperature 负值/NaN/inf/**bool**、空字符串字段 → `ValueError`；合法值冻结不可变；`SearchOptions` 新字段默认 None |
| **T-12** | fixed_n | M3 ledger JSONL 加法与契约保持 | (a) legacy `TrialRecord`（旧 12 参数）append → JSONL 行**不含** 6 个新键、`records()==[record]`；(b) 带 provenance 的 record → JSONL 含对应键、回读相等；(c) `finalize` 后 CSV 表头恰 9 列、summary 恰 9 键；(d) **引擎级旧路径**：`run_param_grid(..., search=SearchOptions(ledger_dir=...))`（无 provenance/prereg）→ JSONL 行键集恰为旧 12 键（无 `data_slice` 等，Step 4 P1-1 门控回归） |
| **T-13** | fixed_n | M3 引擎 provenance 注入 | `run_param_grid(..., search=SearchOptions(provenance=SearchProvenance(code_hash="abc", model_version="m1", prompt_hash="p1", temperature=0.2), ledger_dir=...))` → 全部 records 字段等于给定值；`data_slice` 自动含 `data_fp` 与 `start..end`；显式 `data_slice` 覆盖；网格改 `factor_files`（两个不同因子）→ 两条 `data_slice` 的 `data_fp` 不同且各自等于对应 trial cfg 的 `data_fingerprint`（Step 4 P2-1）；注入一次失败（monkeypatch `BacktestEngineV2.run`）→ 失败 record 同样带 provenance；`run_factors(..., search=SearchOptions(provenance=...))` 也带 provenance |
| **T-14** | fixed_n | M1-M3 端到端组合 | prereg + provenance 同时启用 → `ledger_dir/prereg.json`、`trials.jsonl`、`trials.csv`、`summary.json` 齐备；summary 9 键；records 带 `prereg_hash` + provenance；`batch.last_search` 正常；`SearchOptions(prereg_path=..., provenance=None)` 时 `data_slice` 仍派生、其余 provenance 为 None |
| **T-15** | negative | M7 泄漏 oracle（默认） | 默认夹具（12 日 × 2 标的 ramp，见 §3.2）→ `run_leakage_oracle()`：`passed is True`、`leaky_status == "detected"`、`safe_status == "no_difference"`；`to_dict()` 可 `json.dumps`；`leaky_report.checked > 0`；boundary 文本含「抽样检查」；**不写「oracle 通过 ≡ 无泄漏」断言** |
| **T-16** | negative | M7 oracle 边界 | **全 0 close** 退化数据 → leaky=`no_difference`、safe=`no_difference` → `passed is False`（fail-closed）；非零常数 10.0 数据 → leaky=`detected`（perturb ×1.5 改变）→ `passed is True`（对照，Step 4 P1-2）；显式 `cut_points=[...]` 与 `now` 注入下 `recomputed_at` 确定；自定义合成 ramp 通过 |
| **T-17** | negative | M7 安慰剂默认与判别力 | `run_placebo_audit()` 两次调用结果相等；`passed is True`；`n_finite == n_experiments`；`false_positive_rate == false_positives / n_experiments`；`false_positive_rate <= max_rate`；`max_rate == min(1.0, alpha + 3*sqrt(alpha*(1-alpha)/n_experiments))`；monkeypatch `core.negative_control.deflated_sharpe_ratio` → 恒 `0.99` 时 `passed is False`；恒 `NaN` 时 `n_finite == 0` 且 `passed is False`（Step 4 P2-2 判别力）；恒 `1-alpha` 计入假阳性、`1-alpha-1e-12` 不计入 |
| **T-18** | negative | M7 安慰剂参数与复现 | 非法参数（`n_experiments=0` / `n_trials=1` / `n_days=2` / `alpha=0.0` / `alpha=1.0` / `alpha=0.6` / `alpha=nan` / bool seed）→ `ValueError`；不同 seed 结果可复现且 `passed is True`；`n_experiments=50, n_trials=5, n_days=120` 小规模通过（独立探针：1/50=0.02 ≤ 0.1425，0.04s） |
| **T-19** | negative | M7 端到端噪声（corrected ≠ 显著） | 夹具按 RESEARCH §3 P03：`rng=np.random.default_rng(20261216)`；`dates=bdate_range("2024-01-02", periods=60)`；4 标的 `000001..000004`；`rets=rng.normal(0.0,0.01,(60,4))` → `prices=10*cumprod(1+rets)`；同 RNG 随后 `factor_random=rng.normal(size=(60,4))`；`BacktestConfig(factor_files=["factor_random.pkl"], optimizer=equal_weight target_count=2 max_weight=1.0, rebalance=fixed N_days=3, initial_capital=1_000_000, write_manifest=False)`；`run_param_grid({"target_count":[1,2]}, search=SearchOptions(ledger_dir=...))` → 全部 trial 的 `additional_info["trials"]["dsr"]` 有限且 `< 1 - 0.05`（不宣布假 alpha）；`corrected` 可为 True（流程已校正）但 DSR 阈值未过；`watermark` 行为不变（独立探针 3.5s：dsr=0.00194/0.00485，corrected=True，水印 False） |

---

## 6. 契约锁处置（L1..L10）

| 锁 | 位置 | 现状 | 本批处置 |
|---|---|---|---|
| **L1** | `tests/test_p062_search_trial_registration.py`（16 例） | T-1 record 往返 / CSV 9 列 / summary 9 键 / T-2 默认零行为 / T-6 7 键 trials / T-10 隔离 | **保持**：TrialRecord 新字段默认 None 且 JSONL 省略 None 键；CSV/summary 不变；`search=None` 不变（T-12/T-14 补证；**T-12(d) 引擎级旧路径 JSONL 仍 12 键** 靠 `provenance_active` 门控，Step 4 P1-1） |
| **L2** | `tests/test_u_p051b_8_trials_multiple_testing.py` | `TrialsContext` 6 标量 / 判定表 / 7 键 trials / DSR 数值 | **保持**（`core/trials.py` 零改动） |
| **L3** | `tests/test_p051c_{oos,lifecycle,end_to_end,virtual_account}.py` | OOSReport / StageEvidence / ReadinessCriteria / 四值决策 | **保持**（`core/oos.py` / `core/lifecycle.py` 零改动） |
| **L4** | `tests/test_walk_forward.py`（6 例）+ `tests/test_walk_forward_engine.py`（6 例） | 切窗 / 空壳 | **保持**（P-064b 才动，本批零改） |
| **L5** | `tests/test_validation_declaration.py` | `known_limitations` 5 条 / `multiple_testing` 6 键 / `out_of_sample` | **保持**（`core/validation.py` 零改动；U-11 仍 pending） |
| **L6** | `tests/test_a13_research_watermark.py` | 水印 8 行真值表 + per-run 无 banner | **保持**（水印逻辑零改） |
| **L7** | `tests/test_u_tsp_1_lookahead.py`（27 例） | `check_lookahead` 六态 / 容差 / 边界 / CLI | **保持**（`core/lookahead.py` 零改动；仅被 `core/negative_control.py` 只读复用） |
| **L8** | `tests/test_golden_baseline.py` + `-k golden` 25 例 | golden 固定面 | **安全**（不进主回测路径） |
| **L9** | 门禁计数 | collect **1975** / mypy **173** / black **373** / lint 3 kept / lock exit 0 | **增量可对账**：collect +19 → **1994**；mypy +2 → **175**；black +4 → **377**（2 core + 2 tests）；lint 3 kept；lock 0 |
| **L10** | `batch_backtest/engine.py` 三入口既有行为 + `tests/test_batch_backtest.py`（6 例） | 默认 / 既有 search 路径 | **保持**：新增仅在 `prereg_path` / `provenance` 非 None 时激活（`provenance_active` 门控）；`kind` keyword-only 且有默认 `"grid"`；两处 `_run_search` 调用同步更新，其他路径逐字不变（T-12(d) 回归） |

---

## 7. 回退点（R-1..R-8）

| # | 触发条件 | 回退动作 |
|---|---|---|
| **R-1** | `TrialRecord` 新增字段破坏 P-062 T-1 往返/JSONL 断言 | 保留新字段但 `append` 只对显式非 None 写入（本设计已要求）；若仍冲突，回退为新增独立文件 `provenance.jsonl`（按 param_id 关联）并撤回 `TrialRecord` 新字段，同步 T-12/T-13 |
| **R-2** | `SearchOptions` 新增字段破坏位置构造 / 既有测试 | 确保新字段追加在末尾且有默认值；若仍有调用点按位置传参，回退为在 `_run_search` 侧通过参数传入（不改 dataclass） |
| **R-3** | `batch_backtest` `_run_search` 签名 `kind` 影响外部调用 | `kind` 为 keyword-only 且有默认 `"grid"`（与 §3.4 签名一致），三入口内部传递；若外部直接调用私有方法失败，回退为独立 `_validate_prereg(...)` 并在 `run_param_grid` 内调用（不动 `_run_search` 签名） |
| **R-4** | 日期严格校验 / 时区不一致 | 使用统一 `_validate_date_str`（正则 `^\d{4}-\d{2}-\d{2}$` + `date.fromisoformat` + `isoformat()==原串`），不引入本地时区/now；回退为 `date` 对象字段（不改接口语义） |
| **R-5** | `negative_control` 默认 placebo 耗时显著上升或 CI 超时 | 独立复审实测默认 200×8×250 仅 **0.19s**（50×5×120 为 0.04s），正常不会触发；若未来环境超 2s，先把默认 `n_experiments` 降到 100（同步 INV-11 `max_rate` 公式与 T-17） |
| **R-6** | `run_leakage_oracle` 默认数据退化导致 `passed=False` | 默认 ramp 夹具（12 日 × 2 标的，值互异）已实证 `passed=True`；若 `check_lookahead` 默认切点行为变化，显式 `cut_points` 注入（不改 lookahead） |
| **R-7** | `write_preregistration` 原子替换 / ledger_dir 预置 `prereg.json` 冲突 | 使用 `tmp = path.with_suffix(".json.tmp")` + `tmp.replace(path)`（同 P-062 summary）；`TrialLedger` 前预检 `ledger_dir/prereg.json` 存在即 `PreregError`（不产生残留目录）；若原子替换失败，回退为直接写入（仅在新文件不存在时，失败清理） |
| **R-8** | black/mypy 门禁因新文件超目标 | 以实际工具输出为准，Step 9 记录偏差 DV（不得私下改门禁命令）；若 mypy 报错，最小修复类型注解，不关检查 |

---

## 8. 决策表（D-1..D-14；每条含被拒方案 + 拒绝理由 + 代价）

| # | 决策 | 被拒方案 | 拒绝理由 | 代价 |
|---|---|---|---|---|
| **D-1** | M1 落为**独立** `HypothesisSpec` / `ParamDomain`（`core/selection.py`），**不改** `StrategyMeta.param_schema` | ① 改 `StrategyMeta.param_schema` 为离散域；② 只在调用方校验网格 | ① 破坏四模板 `asdict(config)` 既有形态与 `code_hash` 回退种子，牵连 P-044/P-051b 契约；② 无法从 manifest 复算候选/N | 新对象与策略元数据双轨，需文档说明（`HypothesisSpec` 为搜索假设类，`StrategyMeta` 为策略元信息） |
| **D-2** | M2 落 `core/selection.py` 的 `Preregistration` + `write/load_preregistration`（独立 `prereg.json`）；**不**塞进 `TrialLedger`/summary | ① 扩展 `TrialLedger` 存 prereg 字段；② 放进 run `manifest.json` | ① P-062 summary 键集锁（L1 `SUMMARY_KEYS`）会被破坏，职责耦合（mutable search vs immutable prereg）；② run manifest 是 per-run 的，预注册是 search 前一次性的，且 manifest 由引擎产生（本批不改 engine_v2） | 多一个 `prereg.json` 文件与加载校验步骤；`ledger_dir` 内两组文件职责分离 |
| **D-3** | M2 确认集一次性用**文件账本** `confirm_access.jsonl` + `consume(prereg_hash, actor, at)`；**不**只在文档/提示词声明 | ① 只写在文档/调用约定；② 放数据库/外部服务 | ① 无机械可验（§14.6 验收「二次访问报错」不成立）；② 超出本仓零新依赖与本地研究场景 | 只覆盖调用 `consume` 的路径（非强制拦截所有读取确认集代码）；无并发锁（单进程假设，披露 O-1） |
| **D-4** | 预注册绑定走 `SearchOptions.prereg_path`（路径 → 加载 → hash 校验 → 候选/窗口校验），搜索前 fail-fast | ① 调用方传对象（`prereg=Preregistration`）不经文件；② 仅在结果侧记录 | ① 对象不可证明"写前固定"（可被运行中改写）；② 事后记录无法阻止超域搜索 | 调用方须先写 `prereg.json`；多一次 IO/校验 |
| **D-5** | M1/M2 绑定仅支持 `run_param_grid`；因子批（`run_factors`/`run_all_factors`）**显式拒绝** `prereg_path` | ① 因子批也支持（以 `templates` 枚举因子名）；② 静默忽略因子批 prereg | ① 本批范围固定在参数网格固定 N，因子名假设类需另设计（P-064b/c 再议）；② 静默忽略会产生「以为受约束实际未校验」的假安全 | 因子批仅可用 provenance，不可用 M1/M2；调用方需知晓边界（错误消息明确） |
| **D-6** | M3 `TrialRecord` 6 新字段**默认 None**；`append` **省略 None 新键**；**仅 `provenance_active` 时填充**；不改 CSV 列与 summary 键 | ① 直接 asdict 写入全部 null 键；② 新 CSV 列；③ 新建独立 ledger 文件 | ① 改变旧路径 JSONL 行形态，可能影响下游按行比对（且旧 `SearchOptions()` 也会多 `data_slice` 键，Step 4 P1-1）；② 破坏 P-062 T-1 CSV 9 列表头锁；③ 两套账本需关联、增加复杂度 | provenance 只进 JSONL（人读 CSV 看不到，披露 O-2）；读取方需知新键可选。**U-7 口径**：选加法式而不提升 ledger `schema_version`——旧行无新键 + 新字段默认 None + 非 None 才写入，旧行读取兼容、新行可选键可解析；T-12(a)/(d) 锁定 |
| **D-7** | provenance 的 `data_slice` 缺省在 `provenance_active` 时由 batch 层派生 `start..end;data_fp=16hex`，`data_fp` 按**该 trial 的 cfg**（带缓存）计算；其余 4 字段**仅调用方提供**（None 不伪造） | ① 全部由调用方提供；② 自动抓取 git commit/环境信息进 `code_hash`；③ `data_fp` 只取搜索级 base | ① 缺省空值降低可追溯性；② 引入 subprocess/git 依赖到搜索路径，且可能产生 dirty/不稳定值，超出 P-064a；③ 网格改 `data_dir`/`factor_files` 时 `data_slice` 失真（Step 4 P2-1） | 自动 `data_slice` 是去路径化的摘要，每 trial 可能重算哈希（缓存按数据配置键去重）；`code_hash`/`model_version`/`prompt_hash`/`temperature` 依赖调用方诚实填写（披露 U-P064a-2） |
| **D-8** | M7① 复用 `core.lookahead.check_lookahead` 做泄漏 oracle（`detected` vs `no_difference` 双态判定 `passed`）；其 **perturb 变体**即「未来扰动测试」载体（`delete`=截断未来、`perturb`=未来行×1.5） | ① 另写一套泄漏检测器；② 只测一个 leaky 函数断言 `detected`（不测 safe） | ① 重复实现且违背单真值源；② 没有 safe 对照组无法区分「检测器永远报警」 | 依赖 lookahead 抽样边界（非全证明，披露）；默认 ramp 夹具需保证非退化；全 0/NaN 才 fail-closed（P1-2 已修正表述） |
| **D-9** | M7② 安慰剂 = 纯统计层 DSR 校准（种子化合成零漂移收益，选最优 + DSR），假阳性定义 `DSR ≥ 1−α`，**passed 还要求 `n_finite == n_experiments`**；另用 T-19 做端到端噪声夹具（单夹具，非分布性） | ① 用 `run_param_grid` 反复跑 N 次算率（端到端）；② 用 `corrected=True` 当假阳性判据；③ 只看假阳性率不查 DSR 是否有限 | ① CI 时间不可接受（每次完整回测）；② `corrected` 只表流程已校正（P03 已证纯噪声也得 True），把其当显著性会必然误报；DSR 阈值才是显著判据；③ DSR 全 NaN 时 0 假阳性会 fail-open 假绿（Step 4 P2-2） | 纯统计层不验证回测引擎全链路（端到端仅有单夹具 T-19）；DSR 偏保守（实测率远低于 α，以统计上界判 `passed`）；`n_finite` 守护退化实现 |
| **D-10** | `ConfirmationSet` 用 `start`/`end` 闭区间 YYYY-MM-DD；搜索窗口要求 `end_date < confirm_set.start`（严格），且**候选参数键禁止 `start_date`/`end_date`** | ① 支持任意数据切片描述（路径/股票池/多区间）；② 只记录不校验窗口；③ 允许网格覆盖窗口键 | ① 本批固定 N 最小集不需要复杂选择器；② 不校验则搜索可能提前消费确认集，违反 M2；③ `_apply_params` 的 `hasattr(config,key)` 会把 `end_date` 写进 cfg，绕过 base_config 守卫（Step 4 P1-3 实证） | 仅支持连续日期区间；因子/标的维度确认集留后续；禁止窗口键意味着网格不能跨窗搜索（固定 N 保护所需） |
| **D-11** | 失败/默认路径保持 P-062 语义；预注册校验在 `TrialLedger` 构造前 | ① 先建 ledger 再校验（出错留残骸）；② 校验失败静默忽略继续跑 | ① 产生半成品 ledger/目录，误导审计；② 违反 fail-safe | 校验失败零副作用但调用方需修 prereg 重试 |
| **D-12** | `run_param_grid` 候选比对为**有序无关、重数敏感**的全等（`sorted(canonical_json)`） | ① 子集允许（少于声明候选）；② 顺序敏感比较 | ① 少跑候选破坏 N 可复算/固定 N 语义；② 调用方 dict 顺序不稳定导致误拒 | 调用方必须让 grid 恰为声明候选；少跑/多跑/重复会被拒 |
| **D-13** | M7 用 `max_rate = α + 3·sqrt(α(1−α)/n)` 作为通过上界；默认 `n_experiments=200`；`0<α<=0.5` | ① 要求严格 `rate ≈ α`（如 abs≤0.01）；② 不设通过判据 | ① 小样本随机波动会误杀（α=0.05, n=200 的 SE≈0.015）；② 无可验结论 | 3σ 上界偏宽（约 0.096）；默认 DSR 保守率≈0（校准探针 `%TEMP%\p064_step3\sim_placebo.py` 2026-12-16：200×8×250 → 0/200；Step 4 复审独立复现 0/200、dsr 中位 0.546 / max 0.931、耗时 0.19s），以 `n_finite` 防退化假绿 |
| **D-14** | 新增两个 core 模块（`selection.py` / `negative_control.py`），不新建 CLI / CI job | ① 并入 `trial_ledger.py` 单文件；② CLI 脚本 | ① 文件职责混杂（ledger 需保持独立不 import selection）；② 非本批验收项，增加入口面 | mypy +2 files / black +4 files；门禁增量对账 |

---

## 9. 观察项与遗留（O-1..O-3 / U-P064a-1..2）

| # | 内容 | 处置 |
|---|---|---|
| **O-1** | `TrialLedger` 不是线程/进程安全（P-062 O-P062-2 已登记）；本批 `confirm_access.jsonl` 同样无文件锁（单进程假设） | 观察；条件触发 = 接线 `max_workers` 并行时补锁（不立项） |
| **O-2** | provenance 新字段只在 JSONL 与 `prereg.json` 可见；CSV 视图仍 9 列（保 L1）；`code_hash` 等 4 字段需调用方提供，未自动抓 git/模型信息 | 观察；后续若需要可另立轻量扩展（不本批改契约） |
| **O-3** | 泄漏 oracle 只覆盖 `signal_fn` 对入参数据的依赖（继承 `core.lookahead.BOUNDARY`），不覆盖闭包/全局/磁盘绕过；安慰剂审计为统计层，不代表端到端全流程完全无偏 | 观察 + 在 README/结论中不超范围声明 |
| **O-4**（Step 10 异构复审新增） | prereg 绑定网格的候选键在 cfg/optimizer/rebalance 上不存在时：候选校验全过、搜索以 `status=completed` 完成、trial 记 `param_applied=False` 但仍带 `prereg_hash`——「绑定预注册」不校验声明域键可应用 | 观察；触发条件 = 调用方声明错键时误以为已受约束；处置候选 = prereg 校验时对 dry-run cfg 验证域键可应用（P-064b 再议） |
| **O-5**（Step 10 异构复审新增） | 仅含残留 `prereg.json`（无 `trials.jsonl`/`summary.json`，如 prereg 写盘后崩溃）的 `ledger_dir` 可被**非 prereg** 搜索复用成功 → 目录呈「prereg.json + 无 prereg_hash trials」混合状态（prereg 绑定路径自身受 engine 预检保护） | 观察；触发条件 = 需要目录级自洽审计时；处置候选 = `TrialLedger` 构造对已存在 `prereg.json` 预检/告警 |
| **O-6**（Step 10 异构复审新增） | `write_preregistration` 为 check-then-`os.replace`，跨进程竞态窗口下「不可覆盖」非绝对（单进程假设内成立；与 O-1 同族，O-1 未点名此函数） | 观察；处置候选 = 改 `O_EXCL` 创建或文档披露（低优先） |
| **U-P064a-1** | 确认集访问账本目前是**primitive**：没有生产调用点强制所有 holdout 评估先 `consume`（P-064b 嵌套/最终的 holdout 评估接入时需接线） | 未决（判据：未来有 holdout 评估入口时接入 `consume` 并在测试断言；触发条件：P-064b 或首个确认集评估入口） |
| **U-P064a-2** | `code_hash` 未自动绑定 git commit（由调用方在 `SearchProvenance` 提供；manifest 已另有 git 信息） | 未决（判据：需要跨 run 自动代码版本追踪时接线；证据等级 E3；本批不扩大） |

> 与 RESEARCH §8 的关系：U-5（M1 承载）= D-1 定案 B7b+B7c；U-6（M2 落点）= D-2/D-3/D-4（用 `core/selection.py` 取代 RESEARCH 暂拟的 `core/prereg.py` 名，属命名收敛）；U-7（M3）= D-6；U-10（M7）= D-8/D-9。**延后清单**：U-2（嵌套执行器落点）、U-3（purge/embargo 默认）、U-4（五项门槛/稳健分）、U-8（M4 有效试验数）、U-9（M5/M6/M8 其余）、U-11（声明联动）、U-12（TSP T3 约束）仍留给 P-064b/c 或后续批次（未在本 DESIGN 关闭）。
> **K-4（M5 三路线显式选路）**：本批不选路——U-1 已裁决拆三批，M5（MCS / no-regret 集成 / SPA）属 **P-064c**，届时在 P-064c DESIGN 中显式选路（本批零 M5 代码）。
> **Step 2 复审输入承接（RESEARCH §11.5）**：① K-1 独立 T1 已补 S11（Varma & Simon）；② E2 夹具参数已补全并用于 T-19（RESEARCH §3 P03 参数）；③ U-1 范围收敛严格落地（§1.3 / N-1..N-2 / D-5）。

---

## 10. 范围守卫（N-1..N-8；机械可检）

| # | 守卫 | 机械检查 |
|---|---|---|
| **N-1** | 不实现 P-064b（嵌套 / purge / embargo / 三类证据行 / 稳健分 / 五项门槛） | 新增/修改源码（含未跟踪新文件）grep 词边界 `\bnested\b\|\bpurge\b\|\bembargo\b\|robust_score\|ReleaseGate\|selected.*cross.*benchmark` → 0 命中（文档除外） |
| **N-2** | 不实现 P-064c（M4 `N_eff` / M5 MCS·SPA / M6 e-process·online FDR / M8 组织门禁流程） | `core/trials.py` diff 为空；新源码（含未跟踪新文件）grep `\bn_eff\b\|\bmcs\b\|\bspa\b\|e-process\|online_fdr` → 0 |
| **N-3** | 不改既有核心语义文件 | `git diff` 对 `core/engine_v2.py` / `core/oos.py` / `core/lifecycle.py` / `core/walk_forward.py` / `core/validation.py` / `core/trials.py` / `core/lookahead.py` 为空 |
| **N-4** | `search=None` / `SearchOptions()` 旧路径零行为 | `tests/test_p062_*` 16 例 + `tests/test_batch_backtest.py` 6 例全绿；T-12(a)/(d)/T-14 旧路径 JSONL 12 键断言 |
| **N-5** | 零新依赖、零 CI/CLI 变更 | `pyproject.toml` / `uv.lock` diff 空；`.github/workflows/` diff 空；`git status --porcelain -- scripts/` 为空（含未跟踪） |
| **N-6** | 不碰其他 pending 项（P-046d / U-VR-4 / U-UI-2..4 / P-060c / O-OA13-1..6 / O-P062-1..9 / U-P051b-12..14） | **`git status --porcelain`（含未跟踪新文件）+ `git diff --stat`** 文件清单只含 §2 六项新增/修改（+ docs Step 9/10；Step 1-4 文档改动属本批） |
| **N-7** | 不修改 `core/trial_ledger.py` 的 CSV/summary 契约 | T-12 断言 CSV 9 列表头与 summary 9 键；`tests/test_p062_*` 全绿 |
| **N-8** | 不引入 LLM 调用 / 网络 / prompt 执行 | 新源码（含未跟踪）grep 词边界 `\brequests\b\|\bhttpx\b\|\bopenai\b\|\banthropic\b\|urllib.request` → 0；`temperature` 仅字段 |

---

## 11. 门禁目标（Step 9 实测 / Step 10 独立重跑）

| 门 | 命令 / 口径 | 目标 | 基线（f6eb4b0） |
|---|---|---|---|
| **G1** | `pytest tests/ --collect-only -q -p no:cacheprovider` | **1994**（1975 + 19） | 1975 |
| **G2** | `pytest tests/test_p064a_fixed_n_selection.py tests/test_p064a_negative_control.py -q -p no:cacheprovider` | **19 passed** | — |
| **G3** | `pytest tests/ -q -p no:cacheprovider` | **1993 passed + 1 skipped**（若 `test_p064a` 中跳过项不新增） | 1974 + 1 |
| **G4** | mypy CI 全串（`.venv` 解释器，explicit-package-bases） | **175 files 0** | 173 |
| **G5** | `uv tool run --from black==26.5.1 black --check .` | **377 unchanged** | 373 |
| **G6** | `lint-imports` | **3 kept, 0 broken** | 3 kept |
| **G7** | `uv lock --check` | **exit 0** | exit 0 |
| **G8** | 覆盖率 | 全量 **≥85%**；`core/selection.py` / `core/negative_control.py` 各 **≥90%**（Step 9 实测） | 90.52%（P-062 终态） |
| **G9** | golden | **25 零重录** | 25 |
| **T-R** | 回归面 | `test_p062_*` **16** / `test_batch_backtest.py` **6** / `test_u_tsp_1_lookahead.py` **27** / `test_u_p051b_8_*` **16** / `test_p051c_oos.py` **11** / `-k golden` **25** 全绿 | — |

> 门禁算术：collect 1975 + 19 = 1994；mypy 173 + 2 = 175；black 373 + 4 = 377（2 core + 2 tests；Step 9 需以实际工具输出校准，偏差记 DV）。

---

## 12. Step 4 复审记录（2026-12-16 执行完毕）

> **复审形态**：独立 general-purpose 子代理**反方只读复审**，3 轮（首轮 + 落回核验 + 最终确认）；禁改仓内任何文件；自写探针落仓外 `%TEMP%\p064a_step4\`（`probe_p064a.py` / `probe_p064a_2.py` / `probe3.py` / `probe_round2.py` / `probe_round3.py`），未读作者探针 `%TEMP%\p064_step3\`（除 D-13 归档路径存在性核对）。**异质性披露**：与 Step 2 同型——独立只读子代理（无共享上下文 + 无写权 + 自写探针）；子代理基座未获独立证据证明与作者不同，独立性限于上下文隔离与只读约束。
> **最终结论**：**PASS（0 P1 / 0 P2 / 0 P3）** → **放行 Step 5**。

### 12.1 三轮轨迹与问题落回

**第 1 轮：FAIL（3 P1 / 2 P2 / 12 P3）**（探针实证支撑）

| 编号 | 级别 | 问题（证据） | 落回处置 |
|---|---|---|---|
| **P1-1** | P1 | §3.4 对任意 `search is not None` 无条件派生 `data_slice` → 旧 `SearchOptions()` JSONL 多 `data_slice` 键，违反 INV-1/§0②/D-6（T-1 未覆盖引擎旧路径） | 加 `provenance_active = search.provenance is not None or prereg_hash is not None` 门控（§3.4 循环首行/`TrialRecord` 6 字段）；T-12(d) 引擎级旧路径 JSONL 12 键断言；INV-1/INV-8/D-6/L1/L10/N-4 同步 |
| **P1-2** | P1 | T-16/INV-10「常数序列 fail-closed」与 `core.lookahead` 真实行为不符：非零常数 10.0 经 perturb×1.5 仍 `detected`→`passed=True`（探针：ramp/const10 passed True；zero/nan passed False） | §1.1/§3.2/INV-10/T-16 改「**全 0/全 NaN** 退化才 fail-closed；非零常数 10.0 不属退化」；默认 ramp 夹具数值显式化；T-16 两种对照 |
| **P1-3** | P1 | 窗口守卫只看 `base_config`，`_apply_params` 第三级 `hasattr(config,key)` 可被网格 `end_date` 覆盖（探针：base 2024-01-31 → cfg 2025-06-30，unmatched=[]）→ 绕过 INV-7 | `PREREG_FORBIDDEN_PARAM_KEYS=("start_date","end_date")` 在 `validate_candidates_against_prereg` 拒绝（§3.1 常量 + docstring）；INV-7/D-10/T-4/T-8 同步（含「即使 prereg 域声明 end_date 也拒」） |
| **P2-1** | P2 | `data_slice` 用搜索级 base `data_fp`，网格改 `factor_files`/`data_dir` 时失真（探针 base `0384…` vs trial `aac4…`） | §3.4 改按 trial cfg + `data_fp_cache`（`_data_fp_cache_key` / `_trial_data_fp`）计算；D-7 增被拒方案 ③；INV-8/T-13（两因子不同 data_fp 断言）同步 |
| **P2-2** | P2 | 安慰剂 `passed = rate <= max_rate` 在 DSR 全 NaN 时 0 假阳性 → `passed=True`（fail-open；探针 sabotage_nan 0/200 True） | `PlaceboAuditResult` 增 `n_finite`；`passed = (n_finite == n_experiments) and rate <= max_rate`；INV-11/D-9/D-13/T-17（monkeypatch 0.99/NaN/边界判别力）+ T-18（alpha=0.6 非法）同步；alpha 限制 `0<alpha<=0.5` |
| P3 ×12 | P3 | D-3 引用 O-3→O-1；R-1 草稿残留 + R-3 签名默认；`rf=0` 关键字名错（应为 `risk_free_rate` / `risk_free_rate_per_period`）；日期严格性（`fromisoformat("20261216")` 被接受）；`start_date=None` 语义不一；候选标量归一/容器拒绝/1·1.0·True；ConfirmationLedger 每次读盘/坏行 `PreregError`；ledger_dir 预置 `prereg.json` 预检；M7 未来扰动（perturb）映射；M5 三路线 K-4 延后说明 + U-2 补列；Step 2 输入承接表；T-15/T-19 夹具显式参数；U-7 无 schema_version 说明；D-13 归档位 + R-5 实测 0.19s；N-1/N-2/N-6/N-8 词边界/untracked；§3.1 标量域边界/T-4 run_all_factors/T-11 bool；措辞过度同步 | 全部落回（见 §3.1/§3.2/§3.4/§4/§5/§6/§7/§8/§9/§10/T-2/T-4/T-6/T-8/T-9/T-10/T-11/T-12/T-13/T-15/T-16/T-17/T-18/T-19） |

**第 2 轮：修订实质全部成立**（逐项探针/读码核验），但发现：
- **NEW-P1-1**：作者编辑残留——旧版 §3.2 整段重复（旧 fail-closed / 无 `n_finite` / `rf=0` / `0<alpha<1` 与新规格矛盾）→ **已删除旧段**，`### 3.2` 仅 1 处。
- **NEW-P3-1..5**：`PREREG_FORBIDDEN_PARAM_KEYS` 未入常量清单；INV-8 失败 trial `data_slice` 措辞；`temperature` 非 bool 未写；N-2/N-5 untracked/`scripts/` 检查；`Path` 边界与 ledger_dir 报错消息 → **全部落回**。

**第 3 轮：PASS（0 P1 / 0 P2 / 0 P3）**：确认无重复章节/旧版残留/矛盾规格；5 项新 P3 落回；编号链（D=14 / INV=12 / T=19 / R=8 / N=8 / L=10）与门禁算术（1975+19=1994 / 173+2=175 / 373+4=377）自洽；Markdown 表格仅 N-1/N-2/N-8 合法转义管道。

### 12.2 隐藏假设 / 归因扭曲审查

首轮列出的 10 项隐藏假设（旧路径不自动加键、网格不改窗口、data_fp 代表 trial 数据、非零常数退化、DSR 必然有限、账本每次读盘、prereg 路径独立、ISO 日期、候选标量、统计层覆盖端到端）与 6 项措辞过度均在修订中显式化/修正；第 3 轮复核无残留。
**复审自证探针读数**（支撑修订）：ramp → leaky detected / safe no_difference / passed True（checked=3）；zero/nan → passed False；const10 → detected/passed True；placebo default 0/200（0.19s，med 0.546 / max 0.931）；no_correction 61/200=0.305 passed False；恒 0.99 → 200/200 False；全 NaN → n_finite=0 → False（新判据）；small 50×5×120 → 1/50=0.02 ≤ 0.1425 True；T-19 噪声（P03 参数）dsr=0.00194/0.00485、corrected=True、水印 False（3.5s）；base vs 改 factor_files 的 data_fp 不同；`_apply_params({"end_date": ...})` 绕过实证；`date.fromisoformat("20261216")` 被接受实证；`json.dumps(np.int64)` TypeError 实证；旧 12 参 record append 省略 None 键 & 回读相等实证。

### 12.3 放行判定

**PASS（0 P1 / 0 P2 / 0 P3）→ 放行 Step 5（IMPL）**。Step 5 必须承接的实施输入：① D-1..D-14 / INV-1..INV-12 / T-1..T-19 口径按本文件逐条落码（不得偏离 `provenance_active` 门控、`PREREG_FORBIDDEN_PARAM_KEYS`、`n_finite`、严格日期、per-trial data_fp 缓存）；② 门禁目标 1994 / 19 / 1993+1 / 175·0 / 377 / 3 kept / lock 0 / golden 25；③ 测试 19 例按 §5 T-1..T-19 映射两文件（14 + 5）。
