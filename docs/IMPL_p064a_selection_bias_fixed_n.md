# IMPL — P-064a：选择偏差固定 N 最小集（M1→M3→M7→M2）（Step 5）

> **批次**：P-064a（P-064 三批第一批；U-1 用户裁决 2026-12-16 B1c）
> **日期**：2026-12-16
> **状态**：**Step 5-10 完成**（2026-12-16；Step 9 TDD 落码 19 passed、门禁达标，Step 10 独立审计 PASS-WITH-COMMENTS 0 P1 / 2 P2 / 10 P3 全落回，见 [CHECKLIST_p064a §10/§12](CHECKLIST_p064a_selection_bias_fixed_n.md)）。C-1..C-5 / S0-S4 / R-1..R-8 / T-1..T-19 / G1..G9 / DV-1..DV-3 / N-1..N-8 定稿；Step 6 实施复审 **PASS-WITH-COMMENTS**（0 P1 / 1 P2 / 6 P3 全落回 §12）。
> **上游**：[DESIGN_p064a](DESIGN_p064a_selection_bias_fixed_n.md)（Step 3-4 完成；Step 4 反方复审 3 轮 **PASS 0 P1/0 P2/0 P3**，§12）／[RESEARCH_p064](RESEARCH_p064_selection_bias_mechanisms.md)（Step 1-2 PASS-WITH-COMMENTS，§11）
> **下游**：[CHECKLIST_p064a](CHECKLIST_p064a_selection_bias_fixed_n.md)（Step 7-10 完成）
> **基线**：`f6eb4b0`（工作树含 P-064 文档改动）；collect **1975** / 全量 1974+1 / mypy 173·0 / black 373 / lint 3 kept / lock exit 0 / golden 25
> **外部复用**：N/A（理由：本批零新增/变更外部依赖与外部源码；仅复用仓内已冻结模块 `core.lookahead`（U-TSP-1）与 `core.trials`（U-P051b-8）的公开 API，不涉及 Adopt/Adapter/Fork/Build 决策；无新版本 pin、无许可证变更）。

---

## 1. 改动清单（C-1..C-5 + DOC）

| # | 文件 | 动作 | 规模（预估） | 对应 DESIGN |
|---|---|---|---|---|
| **C-1** | `core/selection.py` | **新建** | **518 行**（落码终态；含 Step 10 P2/P3 修正） | §3.1 M1 `ParamDomain` / `HypothesisSpec` + M2 `ConfirmationSet` / `Preregistration` / `write/load_preregistration` / `validate_candidates_against_prereg` / `ensure_search_before_confirmation` / `ConfirmationLedger` |
| **C-2** | `core/negative_control.py` | **新建** | **185 行**（落码终态） | §3.2 M7 `run_leakage_oracle`（复用 lookahead）+ `run_placebo_audit` |
| **C-3** | `core/trial_ledger.py` | 改（加法） | +70 / −5 | §3.3 M3 `SearchProvenance`；`SearchOptions` +2；`TrialRecord` +6 可选字段；`append` 省略 None 新键 |
| **C-4** | `batch_backtest/engine.py` | 改（opt-in） | +90 / −8 | §3.4 `kind` 参数 / 预注册校验与落盘 / `provenance_active` 门控 / per-trial `data_slice` |
| **C-5** | `tests/test_p064a_fixed_n_selection.py`（新，14 例）+ `tests/test_p064a_negative_control.py`（新，5 例） | **新建** | **880 + 190 行**（落码终态） | §5 T-1..T-19 |
| **DOC1/2** | `CHANGELOG.md` / `docs/CODE_WIKI.md` | 改（Step 9/10） | — | 文档收口（Step 10） |

---

## 2. 实施步骤（S0-S4，TDD）

| 步 | 动作 | 期望读数 |
|---|---|---|
| **S0** | 基线确认（不改码） | collect **1975**（2026-12-16 实测 30.28s）；`-k golden` **25**；mypy **173 files 0**；black **373 unchanged**；lint 3 kept；lock exit 0 |
| **S1（红）** | 先落 C-5 两个测试文件（不落实现）→ `pytest tests/test_p064a_fixed_n_selection.py tests/test_p064a_negative_control.py -q -p no:cacheprovider` | **collection error ×2**（`ModuleNotFoundError: No module named 'core.selection'` / `'core.negative_control'`），exit **2**，`0 collected`/`2 errors` |
| **S2（部分绿）** | 落 C-1 `core/selection.py` + C-3 `core/trial_ledger.py` 加法字段 → 复跑 | T-1/T-2/T-5/T-6/T-7/T-8(直接函数部分)/T-9/T-10/T-11/T-12(a-c) 转绿；需引擎接线的 T-3/T-4/T-12(d)/T-13/T-14 仍红；T-15..T-19 仍 collection error |
| **S3a（全绿）** | 落 C-2 `core/negative_control.py` + C-4 `batch_backtest/engine.py` → 复跑本批 | **19 passed**；T-R1..T-R6 全绿（P-062 16 / batch 6 / lookahead 27 / u_p051b_8 16 / p051c_oos 11 / golden 25） |
| **S3b（契约回归）** | 运行 `tests/test_p062_search_trial_registration.py tests/test_batch_backtest.py tests/test_u_p051b_8_trials_multiple_testing.py tests/test_p051c_oos.py tests/test_u_tsp_1_lookahead.py` | 16 + 6 + 16 + 11 + 27 全绿（T-R） |
| **S3c（格式化）** | `black` 锁定版归一化新文件 | `black --check .` → **377 unchanged**（373 + 4 新文件） |
| **S4（全门禁）** | G1..G9 全跑 | collect **1994** / 本批 **19** / 全量 **1993 passed + 1 skipped** / mypy **175·0** / black **377** / lint **3 kept** / lock exit 0 / 覆盖率全量 ≥85%、两新模块 ≥90% / golden **25 零 diff** |

---

## 3. 逐处代码（含落点 / 回退点）

### 3.1 C-1：`core/selection.py`（新建）

**落点**：仓库根 `core/selection.py`，新建。**依赖**：仅标准库 + numpy（`np.generic` 归一）；不 import `batch_backtest` / `core.engine_v2` / `core.manifest` / `core.trial_ledger`。

```python
"""选择偏差固定 N 最小集（P-064a）：M1 有界假设类 + M2 预注册/确认集保管。

设计依据：DESIGN_p064a_selection_bias_fixed_n.md §3.1 / IMPL_p064a §3.1。
纯函数核 + 显式 I/O；依赖仅标准库 + numpy。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping as ABCMapping
from dataclasses import dataclass
from datetime import date
from itertools import product
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

PREREG_SCHEMA_VERSION = "1.0"
PREREG_FILENAME = "prereg.json"
CONFIRM_ACCESS_FILENAME = "confirm_access.jsonl"
PREREG_METRICS = ("dsr", "per_period_sharpe", "annualized_sharpe")
PREREG_FORBIDDEN_PARAM_KEYS = ("start_date", "end_date")
SUPPORTED_MAX_ROUNDS = 1
PREREG_HASH_LEN = 64
HYPOTHESIS_FP_LEN = 16
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
_ACCESS_KEYS = frozenset({"prereg_hash", "actor", "at"})


class SelectionError(ValueError):
    """选择偏差最小集异常基类。"""


class HypothesisError(SelectionError):
    """M1 假设类 / 候选域 / 候选上限非法。"""


class PreregError(SelectionError):
    """M2 预注册读写 / 校验 / schema / 篡改 / 访问账本非法。"""


class PreregViolationError(PreregError):
    """M2 搜索与预注册绑定冲突（候选集不匹配 / 窗口重叠 / 入口不支持）。"""


class ConfirmationAlreadyUsedError(PreregError):
    """M2 同一 prereg_hash 的确认集已被消费（一次性）。"""


def canonical_json(value: Any) -> str:
    """确定性 JSON（sort_keys / 紧凑分隔符 / 不转义非 ASCII / 拒绝 NaN）。"""
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )


def _validate_date_str(value: Any, field: str, exc_type: type[SelectionError] = PreregError) -> str:
    """严格 YYYY-MM-DD：正则 + date.fromisoformat + roundtrip（拒绝 20261216）。"""
    if not isinstance(value, str) or not _DATE_RE.match(value):
        raise exc_type(f"{field} 必须为 YYYY-MM-DD 日期: {value!r}")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise exc_type(f"{field} 不是合法日期: {value!r}") from exc
    if parsed.isoformat() != value:
        raise exc_type(f"{field} 日期格式不严格: {value!r}")
    return value


def _normalize_scalar(value: Any) -> Any:
    """标量归一：numpy 标量 → python；仅 None/bool/int/float/str；浮点须有限；拒绝容器/Path。"""
    if isinstance(value, np.generic):
        value = value.item()
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"浮点参数值必须有限: {value!r}")
        return float(value)
    raise ValueError(f"参数值必须为标量（None/bool/int/float/str；Path 需转 str）: {value!r}")


@dataclass(frozen=True)
class ParamDomain:
    """离散参数域（M1）：有限值集合，声明顺序即展开顺序。"""

    name: str
    values: tuple[Any, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise HypothesisError("ParamDomain.name 必须为非空字符串")
        if isinstance(self.values, (str, bytes)):
            raise HypothesisError(f"ParamDomain({self.name}).values 必须为标量序列")
        try:
            raw_values = tuple(self.values)
        except TypeError as exc:
            raise HypothesisError(f"ParamDomain({self.name}).values 必须为可迭代序列") from exc
        if not raw_values:
            raise HypothesisError(f"ParamDomain({self.name}) 的值域不能为空")
        normalized: list[Any] = []
        seen: set[str] = set()
        for raw in raw_values:
            try:
                value = _normalize_scalar(raw)
            except ValueError as exc:
                raise HypothesisError(f"ParamDomain({self.name}) 值非法: {exc}") from exc
            key = canonical_json(value)
            if key in seen:
                raise HypothesisError(f"ParamDomain({self.name}) 存在重复值: {value!r}")
            seen.add(key)
            normalized.append(value)
        object.__setattr__(self, "values", tuple(normalized))

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "values": list(self.values)}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ParamDomain":
        if not isinstance(data, ABCMapping) or set(data) != {"name", "values"}:
            raise HypothesisError("ParamDomain 必须为仅含 name/values 的映射")
        raw_values = data["values"]
        if not isinstance(raw_values, (list, tuple)):
            raise HypothesisError("ParamDomain.values 必须为列表")
        return cls(name=data["name"], values=tuple(raw_values))


@dataclass(frozen=True)
class HypothesisSpec:
    """有界假设类（M1）：给定声明可枚举全部候选（N 可复算）。"""

    spec_id: str
    domains: tuple[ParamDomain, ...]
    max_candidates: int
    max_rounds: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.spec_id, str) or not self.spec_id.strip():
            raise HypothesisError("HypothesisSpec.spec_id 必须为非空字符串")
        if not isinstance(self.domains, (tuple, list)) or not self.domains:
            raise HypothesisError("HypothesisSpec.domains 必须为非空序列")
        domains = tuple(self.domains)
        for domain in domains:
            if not isinstance(domain, ParamDomain):
                raise HypothesisError("HypothesisSpec.domains 元素必须为 ParamDomain")
        names = [domain.name for domain in domains]
        if len(set(names)) != len(names):
            raise HypothesisError(f"HypothesisSpec 域名重复: {names}")
        if (
            isinstance(self.max_rounds, bool)
            or not isinstance(self.max_rounds, int)
            or self.max_rounds != SUPPORTED_MAX_ROUNDS
        ):
            raise HypothesisError(
                f"P-064a 仅支持 max_rounds=1（自适应多轮属 P-064c M6），当前={self.max_rounds!r}"
            )
        if (
            isinstance(self.max_candidates, bool)
            or not isinstance(self.max_candidates, int)
            or self.max_candidates < 1
        ):
            raise HypothesisError(
                f"HypothesisSpec.max_candidates 必须为正整数: {self.max_candidates!r}"
            )
        total = int(math.prod(len(domain.values) for domain in domains))
        if total > self.max_candidates:
            raise HypothesisError(f"候选总数 {total} 超过 max_candidates={self.max_candidates}")
        object.__setattr__(self, "domains", domains)

    @property
    def candidate_count(self) -> int:
        return int(math.prod(len(domain.values) for domain in self.domains))

    @property
    def fingerprint(self) -> str:
        payload = canonical_json(self.to_dict()).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()[:HYPOTHESIS_FP_LEN]

    def expand_candidates(self) -> tuple[dict[str, Any], ...]:
        combos = product(*(domain.values for domain in self.domains))
        return tuple(
            {domain.name: value for domain, value in zip(self.domains, values)}
            for values in combos
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "domains": [domain.to_dict() for domain in self.domains],
            "max_candidates": self.max_candidates,
            "max_rounds": self.max_rounds,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HypothesisSpec":
        expected = {"spec_id", "domains", "max_candidates", "max_rounds"}
        if not isinstance(data, ABCMapping) or set(data) != expected:
            raise HypothesisError("HypothesisSpec 必须为含 spec_id/domains/max_candidates/max_rounds 的映射")
        raw_domains = data["domains"]
        if not isinstance(raw_domains, (list, tuple)) or not raw_domains:
            raise HypothesisError("HypothesisSpec.domains 必须为非空序列")
        domains = tuple(ParamDomain.from_dict(item) for item in raw_domains)
        return cls(
            spec_id=data["spec_id"],
            domains=domains,
            max_candidates=data["max_candidates"],
            max_rounds=data["max_rounds"],
        )


@dataclass(frozen=True)
class ConfirmationSet:
    """确认集区间（闭区间，YYYY-MM-DD；仅声明，不含价格）。"""

    start: str
    end: str

    def __post_init__(self) -> None:
        start = _validate_date_str(self.start, "confirm_set.start", PreregError)
        end = _validate_date_str(self.end, "confirm_set.end", PreregError)
        if start > end:
            raise PreregError(f"确认集区间非法: {start} > {end}")

    def to_dict(self) -> dict[str, str]:
        return {"start": self.start, "end": self.end}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConfirmationSet":
        if not isinstance(data, ABCMapping) or set(data) != {"start", "end"}:
            raise PreregError("ConfirmationSet 必须为仅含 start/end 的映射")
        return cls(start=data["start"], end=data["end"])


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
        if not isinstance(self.registration_id, str) or not self.registration_id.strip():
            raise PreregError("registration_id 必须为非空字符串")
        if not isinstance(self.hypothesis, HypothesisSpec):
            raise PreregError("hypothesis 必须为 HypothesisSpec")
        if (
            isinstance(self.n_budget, bool)
            or not isinstance(self.n_budget, int)
            or self.n_budget < 1
        ):
            raise PreregError(f"n_budget 必须为正整数: {self.n_budget!r}")
        if self.n_budget < self.hypothesis.candidate_count:
            raise PreregError(
                f"n_budget({self.n_budget}) 小于候选数({self.hypothesis.candidate_count})"
            )
        if self.metric not in PREREG_METRICS:
            raise PreregError(f"metric 必须为 {PREREG_METRICS} 之一: {self.metric!r}")
        if not isinstance(self.confirm_set, ConfirmationSet):
            raise PreregError("confirm_set 必须为 ConfirmationSet")
        _validate_date_str(self.created_at, "created_at", PreregError)

    @property
    def candidate_count(self) -> int:
        return self.hypothesis.candidate_count

    @property
    def fingerprint(self) -> str:
        return prereg_fingerprint(self)

    def to_dict(self) -> dict[str, Any]:
        return {
            "registration_id": self.registration_id,
            "hypothesis": self.hypothesis.to_dict(),
            "n_budget": self.n_budget,
            "metric": self.metric,
            "confirm_set": self.confirm_set.to_dict(),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Preregistration":
        expected = {
            "registration_id",
            "hypothesis",
            "n_budget",
            "metric",
            "confirm_set",
            "created_at",
        }
        if not isinstance(data, ABCMapping) or set(data) != expected:
            raise PreregError("Preregistration 键集非法")
        try:
            hypothesis = HypothesisSpec.from_dict(data["hypothesis"])
        except HypothesisError as exc:
            raise PreregError(f"hypothesis 非法: {exc}") from exc
        return cls(
            registration_id=data["registration_id"],
            hypothesis=hypothesis,
            n_budget=data["n_budget"],
            metric=data["metric"],
            confirm_set=ConfirmationSet.from_dict(data["confirm_set"]),
            created_at=data["created_at"],
        )


def prereg_fingerprint(prereg: Preregistration) -> str:
    """sha256(canonical_json({schema_version, **to_dict})) → 64 hex。"""
    payload = {"schema_version": PREREG_SCHEMA_VERSION, **prereg.to_dict()}
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def write_preregistration(path: Path, prereg: Preregistration) -> Path:
    """不可覆盖 + tmp+replace 原子写；已存在 → PreregError；OSError 上抛。"""
    target = Path(path)
    if target.exists():
        raise PreregError(f"预注册文件已存在，拒绝覆盖: {target}")
    payload = {
        "schema_version": PREREG_SCHEMA_VERSION,
        **prereg.to_dict(),
        "content_hash": prereg_fingerprint(prereg),
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    try:
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8"
        )
        tmp.replace(target)
    except OSError:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise
    return target


def load_preregistration(path: Path) -> Preregistration:
    """schema + 键集 + content_hash 重算校验；任何失败 → PreregError。"""
    source = Path(path)
    if not source.is_file():
        raise PreregError(f"预注册文件不存在: {source}")
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PreregError(f"预注册文件不可读或 JSON 损坏: {source}") from exc
    if not isinstance(raw, dict):
        raise PreregError("预注册文件顶层必须为 JSON 对象")
    expected = {
        "schema_version",
        "content_hash",
        "registration_id",
        "hypothesis",
        "n_budget",
        "metric",
        "confirm_set",
        "created_at",
    }
    if set(raw) != expected:
        raise PreregError(f"预注册文件键集非法: {sorted(raw)}")
    if raw.get("schema_version") != PREREG_SCHEMA_VERSION:
        raise PreregError(f"不支持的预注册 schema_version: {raw.get('schema_version')!r}")
    content_hash = raw.get("content_hash")
    if not isinstance(content_hash, str) or not _HASH_RE.match(content_hash):
        raise PreregError("预注册 content_hash 缺失或格式非法")
    prereg = Preregistration.from_dict(
        {
            key: raw[key]
            for key in (
                "registration_id",
                "hypothesis",
                "n_budget",
                "metric",
                "confirm_set",
                "created_at",
            )
        }
    )
    if content_hash != prereg_fingerprint(prereg):
        raise PreregError("预注册 content_hash 不匹配（疑似篡改或损坏）")
    return prereg


def validate_candidates_against_prereg(
    prereg: Preregistration, candidates: Sequence[Mapping[str, Any]]
) -> None:
    """候选集与声明全等（顺序无关/重数敏感）；禁窗口键；标量归一；不一致 → PreregViolationError。"""
    expected = sorted(canonical_json(item) for item in prereg.hypothesis.expand_candidates())
    actual: list[str] = []
    for candidate in candidates:
        if not isinstance(candidate, ABCMapping):
            raise PreregViolationError("候选参数必须为映射")
        normalized: dict[str, Any] = {}
        for key, value in candidate.items():
            if not isinstance(key, str) or not key:
                raise PreregViolationError(f"候选参数键必须为非空字符串: {key!r}")
            if key in PREREG_FORBIDDEN_PARAM_KEYS:
                raise PreregViolationError(f"绑定预注册的搜索禁止候选参数键: {key}")
            try:
                normalized[key] = _normalize_scalar(value)
            except ValueError as exc:
                raise PreregViolationError(f"候选参数 {key} 非法: {exc}") from exc
        actual.append(canonical_json(normalized))
    actual.sort()
    if actual == expected:
        return
    expected_count: dict[str, int] = {}
    for item in expected:
        expected_count[item] = expected_count.get(item, 0) + 1
    actual_count: dict[str, int] = {}
    for item in actual:
        actual_count[item] = actual_count.get(item, 0) + 1
    missing = [
        item
        for item, count in expected_count.items()
        for _ in range(max(0, count - actual_count.get(item, 0)))
    ]
    extra = [
        item
        for item, count in actual_count.items()
        for _ in range(max(0, count - expected_count.get(item, 0)))
    ]
    raise PreregViolationError(
        f"候选集与预注册假设类不一致: 期望 {len(expected)} 条、实际 {len(actual)} 条；"
        f"缺失样例={missing[:5]}；多余样例={extra[:5]}"
    )


def ensure_search_before_confirmation(
    prereg: Preregistration,
    *,
    start_date: str | None,
    end_date: str | None,
) -> None:
    """end_date 必须显式严格 ISO；start_date 可 None；end_date < confirm_set.start。"""
    if end_date is None:
        raise PreregViolationError("绑定预注册的搜索必须显式设置 cfg.end_date，以便校验与确认集不重叠")
    end_value = _validate_date_str(end_date, "end_date", PreregViolationError)
    if start_date is not None:
        start_value = _validate_date_str(start_date, "start_date", PreregViolationError)
        if start_value > end_value:
            raise PreregViolationError(f"start_date 晚于 end_date: {start_value} > {end_value}")
    if end_value >= prereg.confirm_set.start:
        raise PreregViolationError(
            f"搜索窗口与确认集重叠: end_date={end_value} >= confirm_set.start={prereg.confirm_set.start}"
        )


class ConfirmationLedger:
    """确认集一次性访问账本：append-only JSONL；每次读盘；坏行 → PreregError；单进程无锁。"""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @staticmethod
    def _validate_hash(prereg_hash: Any) -> str:
        if not isinstance(prereg_hash, str) or not _HASH_RE.match(prereg_hash):
            raise PreregError("prereg_hash 必须为 64 位小写十六进制")
        return prereg_hash

    def records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise PreregError(f"确认集访问日志不可读: {self.path}") from exc
        out: list[dict[str, Any]] = []
        for line_no, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise PreregError(f"确认集访问日志第 {line_no} 行不是合法 JSON") from exc
            if not isinstance(payload, dict) or set(payload) != _ACCESS_KEYS:
                raise PreregError(f"确认集访问日志第 {line_no} 行键集非法")
            hash_value = payload.get("prereg_hash")
            actor = payload.get("actor")
            at = payload.get("at")
            if not isinstance(hash_value, str) or not _HASH_RE.match(hash_value):
                raise PreregError(f"确认集访问日志第 {line_no} 行 prereg_hash 非法")
            if not isinstance(actor, str) or not actor.strip():
                raise PreregError(f"确认集访问日志第 {line_no} 行 actor 非法")
            _validate_date_str(at, f"confirm_access 第 {line_no} 行 at", PreregError)
            out.append({"prereg_hash": hash_value, "actor": actor, "at": at})
        return out

    def used(self, prereg_hash: str) -> bool:
        target = self._validate_hash(prereg_hash)
        return any(item["prereg_hash"] == target for item in self.records())

    def consume(self, prereg_hash: str, *, actor: str, at: str) -> dict[str, Any]:
        target = self._validate_hash(prereg_hash)
        if not isinstance(actor, str) or not actor.strip():
            raise PreregError("actor 必须为非空字符串")
        at_value = _validate_date_str(at, "at", PreregError)
        if any(item["prereg_hash"] == target for item in self.records()):
            raise ConfirmationAlreadyUsedError(f"确认集已使用，禁止二次访问: prereg_hash={target}")
        record = {"prereg_hash": target, "actor": actor, "at": at_value}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            handle.flush()
        return record
```

**回退点**：R-4（日期校验）、R-7（写盘原子替换）。

### 3.2 C-2：`core/negative_control.py`（新建）

**落点**：仓库根 `core/negative_control.py`，新建。**依赖**：numpy / pandas / `core.lookahead` / `core.trials`；纯函数/显式 seed/now，零 I/O。

```python
"""负对照 / 泄漏审计 harness（P-064a M7）。

设计依据：DESIGN_p064a §3.2 / IMPL_p064a §3.2。
- 泄漏 oracle：复用 core.lookahead.check_lookahead（delete + perturb；perturb 即未来扰动测试）；
- 安慰剂搜索：零漂移正态收益上重跑「选最优 + DSR」统计层；假阳性 = DSR >= 1-alpha。
纯函数/确定性（显式 seed/now），不写盘、不联网。
"""

from __future__ import annotations

import math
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
        return {
            "passed": self.passed,
            "leaky_status": self.leaky_status,
            "safe_status": self.safe_status,
            "leaky": self.leaky_report.to_dict(),
            "safe": self.safe_report.to_dict(),
        }


def _default_oracle_frames() -> dict[str, pd.DataFrame]:
    dates = pd.bdate_range("2024-01-02", periods=ORACLE_DATES)
    rows = np.arange(ORACLE_DATES, dtype=float)[:, None]
    cols = np.arange(len(ORACLE_CODES), dtype=float)[None, :]
    close = 10.0 + rows + 0.1 * cols
    return {"close": pd.DataFrame(close, index=dates, columns=list(ORACLE_CODES))}


def _leaky_signal(data: Mapping[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    return data["close"].iloc[-1]


def _safe_signal(data: Mapping[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    frame = data["close"]
    return frame.loc[frame.index <= cut].tail(3).mean()


def run_leakage_oracle(
    data: Optional[Mapping[str, pd.DataFrame]] = None,
    *,
    cut_points: Optional[Sequence[Any]] = None,
    now: Optional[datetime] = None,
) -> LeakageOracleReport:
    """泄漏 oracle（M7①）：leaky 必须 detected 且 safe 必须 no_difference 才 passed。"""
    frames = _default_oracle_frames() if data is None else data
    leaky_report = check_lookahead(frames, _leaky_signal, cut_points, now=now)
    safe_report = check_lookahead(frames, _safe_signal, cut_points, now=now)
    passed = leaky_report.status == "detected" and safe_report.status == "no_difference"
    return LeakageOracleReport(
        passed=passed,
        leaky_status=leaky_report.status,
        safe_status=safe_report.status,
        leaky_report=leaky_report,
        safe_report=safe_report,
    )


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_experiments": self.n_experiments,
            "n_trials": self.n_trials,
            "n_days": self.n_days,
            "alpha": self.alpha,
            "seed": self.seed,
            "false_positives": self.false_positives,
            "n_finite": self.n_finite,
            "false_positive_rate": self.false_positive_rate,
            "max_rate": self.max_rate,
            "passed": self.passed,
        }


def _require_int(value: Any, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} 必须为 >= {minimum} 的整数: {value!r}")
    return value


def _require_alpha(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"alpha 必须为 (0, 0.5] 内的数: {value!r}")
    alpha = float(value)
    if not math.isfinite(alpha) or not 0.0 < alpha <= 0.5:
        raise ValueError(f"alpha 必须为 (0, 0.5] 内的有限数: {value!r}")
    return alpha


def run_placebo_audit(
    *,
    n_experiments: int = DEFAULT_PLACEBO_EXPERIMENTS,
    n_trials: int = DEFAULT_PLACEBO_TRIALS,
    n_days: int = DEFAULT_PLACEBO_DAYS,
    alpha: float = DEFAULT_PLACEBO_ALPHA,
    seed: int = DEFAULT_PLACEBO_SEED,
) -> PlaceboAuditResult:
    """安慰剂搜索（M7②，纯统计层）：零漂移正态收益 → 选最大 Sharpe → DSR；n_finite 守退化。"""
    n_exp = _require_int(n_experiments, "n_experiments", 1)
    n_tr = _require_int(n_trials, "n_trials", 2)
    n_d = _require_int(n_days, "n_days", 3)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"seed 必须为整数: {seed!r}")
    alpha_v = _require_alpha(alpha)
    false_positives = 0
    n_finite = 0
    for index in range(n_exp):
        rng = np.random.default_rng(seed + index)
        returns = rng.normal(0.0, PLACEBO_RETURN_STD, size=(n_tr, n_d))
        pairs: list[tuple[float, int]] = []
        for trial_index in range(n_tr):
            sr = per_period_sharpe(returns[trial_index], risk_free_rate_per_period=0.0)
            if np.isfinite(sr):
                pairs.append((float(sr), trial_index))
        if len(pairs) < 2:
            continue
        best_index = max(pairs, key=lambda item: item[0])[1]
        trial_std = float(np.std([item[0] for item in pairs], ddof=0))
        dsr = deflated_sharpe_ratio(
            returns[best_index],
            n_trials=len(pairs),
            trial_sharpe_ratio_std=trial_std,
            risk_free_rate=0.0,
        )
        if not np.isfinite(dsr):
            continue
        n_finite += 1
        if float(dsr) >= 1.0 - alpha_v:
            false_positives += 1
    rate = false_positives / n_exp
    max_rate = min(
        1.0, alpha_v + Z_CRITICAL_BOUND * math.sqrt(alpha_v * (1.0 - alpha_v) / n_exp)
    )
    passed = n_finite == n_exp and rate <= max_rate
    return PlaceboAuditResult(
        n_experiments=n_exp,
        n_trials=n_tr,
        n_days=n_d,
        alpha=alpha_v,
        seed=seed,
        false_positives=false_positives,
        n_finite=n_finite,
        false_positive_rate=rate,
        max_rate=max_rate,
        passed=passed,
    )
```

**回退点**：R-5（耗时）、R-6（默认 ramp 夹具）。

### 3.3 C-3：`core/trial_ledger.py`（改，加法）

**落点**：
1. import 区增 `import math`（`core/trial_ledger.py:17-24` 区）。
2. 在 `SearchOptions`（L128）前插入 `SearchProvenance`：

```python
@dataclass(frozen=True)
class SearchProvenance:
    """搜索 provenance（P-064a M3；全部可选，未知 → None，不伪造）。"""

    code_hash: str | None = None
    model_version: str | None = None
    prompt_hash: str | None = None
    temperature: float | None = None
    data_slice: str | None = None

    def __post_init__(self) -> None:
        for name in ("code_hash", "model_version", "prompt_hash", "data_slice"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"SearchProvenance.{name} 必须为非空字符串或 None: {value!r}")
        temp = self.temperature
        if temp is not None:
            if isinstance(temp, bool) or not isinstance(temp, (int, float)):
                raise ValueError(f"SearchProvenance.temperature 必须为有限非负数或 None: {temp!r}")
            if not math.isfinite(float(temp)) or float(temp) < 0.0:
                raise ValueError(f"SearchProvenance.temperature 必须为有限非负数或 None: {temp!r}")
            object.__setattr__(self, "temperature", float(temp))
```

3. `SearchOptions`（L129-136）追加：

```python
    provenance: SearchProvenance | None = None   # P-064a 加法
    prereg_path: Path | None = None              # P-064a 加法（由 batch 层 load/校验）
```

4. `TrialRecord`（L140-154）末尾追加（六字段均有默认，旧调用不受影响）：

```python
    code_hash: str | None = None
    model_version: str | None = None
    prompt_hash: str | None = None
    temperature: float | None = None
    data_slice: str | None = None
    prereg_hash: str | None = None
```

5. 文件顶部常量区增：

```python
_OPTIONAL_RECORD_KEYS = (
    "code_hash",
    "model_version",
    "prompt_hash",
    "temperature",
    "data_slice",
    "prereg_hash",
)
```

6. `TrialLedger.append`（L189-196）：在 `payload["params"] = _normalize(...)` 后增：

```python
        for key in _OPTIONAL_RECORD_KEYS:
            if payload.get(key) is None:
                payload.pop(key, None)
```

**不改**：`_CSV_FIELDS`（9 列）、`finalize` payload 键集（9 键）、`records()`（默认值自动兼容旧行）。
**U-7 口径（DESIGN D-6 承接）**：不提升 ledger `schema_version`——旧 JSONL 行无新键；新字段默认 `None` 且 `append` 只在非 `None` 时写入；旧行由 `records()` 以默认 `None` 回读（兼容），新行新键为可选字段（可解析）；T-12(a)/(d) 锁定。
**回退点**：R-1、R-2。

### 3.4 C-4：`batch_backtest/engine.py`（改，opt-in）

**落点**：
1. import（L24-35）追加：

```python
from core.selection import (
    PREREG_FILENAME,
    PreregError,
    PreregViolationError,
    ensure_search_before_confirmation,
    load_preregistration,
    prereg_fingerprint,
    validate_candidates_against_prereg,
    write_preregistration,
)
```
`core.trial_ledger` import 列表（L24-34）追加 `SearchProvenance`。

2. 两处 `_run_search` 调用（L131 / L206）追加 `kind`：
- `run_factors`：`return self._run_search(units, search, engine_kwargs, kind="factors")`
- `run_param_grid`：`return self._run_search(units, search, engine_kwargs, kind="grid")`

3. `_run_search` 签名（L296-301）追加 `*, kind: str = "grid"`：

```python
    def _run_search(
        self,
        units: list[tuple[str, dict[str, Any], Any]],
        search: SearchOptions,
        engine_kwargs: dict[str, Any],
        *,
        kind: str = "grid",
    ) -> dict[str, Any]:
```

4. `_run_search` 开头（L307-310 既有守卫之后、L312 `base_dir = ...` 之前）插入：

```python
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
```

5. `ledger = TrialLedger(...)`（L320）之后追加预注册落盘 + provenance 初始化：

```python
        if prereg is not None:
            try:
                write_preregistration(ledger.ledger_dir / PREREG_FILENAME, prereg)
            except OSError as exc:
                raise RuntimeError(f"预注册写入失败（登记即承诺，中止）: {exc}") from exc

        provenance_active = search.provenance is not None or prereg_hash is not None
        provenance = search.provenance or SearchProvenance()
        base_data_slice: str | None = None
        if provenance_active:
            base_data_slice = (
                provenance.data_slice
                if provenance.data_slice is not None
                else self._format_data_slice(self.base_config, data_fp)
            )
        data_fp_cache: dict[tuple[Any, ...], str] = {
            self._data_fp_cache_key(self.base_config): data_fp
        }
```

6. 循环（L329 `for param_id, params, factory in units:`）首行（`started = utc_now_iso()` 前/同段）：

```python
            data_slice = base_data_slice if provenance_active else None
```

在 try 内 `cfg = factory(); unmatched = self._apply_params(cfg, params)` 且 `applied` 处理之后、`_prepare_trial_config` 之前插入：

```python
                if provenance_active and provenance.data_slice is None:
                    trial_fp = self._trial_data_fp(cfg, data_fp_cache)
                    data_slice = self._format_data_slice(cfg, trial_fp)
```

7. `record = TrialRecord(...)`（L387-400）末尾追加：

```python
                code_hash=provenance.code_hash if provenance_active else None,
                model_version=provenance.model_version if provenance_active else None,
                prompt_hash=provenance.prompt_hash if provenance_active else None,
                temperature=provenance.temperature if provenance_active else None,
                data_slice=data_slice if provenance_active else None,
                prereg_hash=prereg_hash if provenance_active else None,
```

8. 类内 helper（放在 `_manifest_snapshot` 附近）：

```python
    @staticmethod
    def _format_data_slice(cfg: BacktestConfig, data_fp: str) -> str:
        return f"{cfg.start_date or '*'}..{cfg.end_date or '*'};data_fp={data_fp}"

    @staticmethod
    def _data_fp_cache_key(cfg: BacktestConfig) -> tuple[Any, ...]:
        return (
            str(cfg.data_dir),
            cfg.close_file,
            cfg.open_file,
            cfg.high_file,
            cfg.low_file,
            cfg.adj_factor_file,
            cfg.suspend_file,
            cfg.industry_file,
            cfg.st_file,
            cfg.mktcap_file,
            tuple(cfg.factor_files),
        )

    @classmethod
    def _trial_data_fp(cls, cfg: BacktestConfig, cache: dict[tuple[Any, ...], str]) -> str:
        key = cls._data_fp_cache_key(cfg)
        if key not in cache:
            cache[key] = data_fingerprint(cfg)
        return cache[key]
```

**回退点**：R-3（`kind` 签名）、R-1（字段）、R-2（SearchOptions）。

### 3.5 C-5：测试文件（新建）

见 §5 映射；测试夹具：`tests/_synth_fixture.py` 的 `write_price_fixture` / `write_factor`（闭式合成，不读 `data/`）；`FactorDatabase` 仅 T-4/T-13 因子批用例构造。

---

## 4. 接口签名与回退点总表（13 行）

| # | 符号 | 签名（摘要） | 回退点 |
|---|---|---|---|
| 1 | `ParamDomain` | `(name: str, values: tuple[Any, ...])` | R-4 |
| 2 | `HypothesisSpec` | `(spec_id, domains, max_candidates, max_rounds=1)` + `candidate_count` / `fingerprint` / `expand_candidates()` / `to_dict()` / `from_dict()` | — |
| 3 | `ConfirmationSet` | `(start: str, end: str)` | R-4 |
| 4 | `Preregistration` | `(registration_id, hypothesis, n_budget, metric, confirm_set, created_at)` + `fingerprint` / `to_dict()` / `from_dict()` | — |
| 5 | `prereg_fingerprint` | `(prereg: Preregistration) -> str` | — |
| 6 | `write_preregistration` | `(path: Path, prereg: Preregistration) -> Path` | R-7 |
| 7 | `load_preregistration` | `(path: Path) -> Preregistration` | R-7 |
| 8 | `validate_candidates_against_prereg` | `(prereg, candidates: Sequence[Mapping[str, Any]]) -> None` | — |
| 9 | `ensure_search_before_confirmation` | `(prereg, *, start_date: str \| None, end_date: str \| None) -> None` | R-4 |
| 10 | `ConfirmationLedger` | `__init__(path)` / `records()` / `used(prereg_hash)` / `consume(prereg_hash, *, actor, at)` | O-1 |
| 11 | `run_leakage_oracle` / `run_placebo_audit` | `(data=None, *, cut_points=None, now=None) -> LeakageOracleReport` / `(*, n_experiments=200, n_trials=8, n_days=250, alpha=0.05, seed=20261216) -> PlaceboAuditResult` | R-5 / R-6 |
| 12 | `SearchProvenance` / `SearchOptions` / `TrialRecord` | frozen dataclasses（`SearchOptions` +2 / `TrialRecord` +6 默认字段） | R-1 / R-2 |
| 13 | `BatchBacktestEngine._run_search` | `(units, search, engine_kwargs, *, kind: str = "grid")` | R-3 / R-8（门禁超目标：最小修类型注解，不以改门禁命令代替） |

---

## 5. 测试设计（T-1..T-19 ↔ fixture）

> 两测试文件：`tests/test_p064a_fixed_n_selection.py`（T-1..T-14）+ `tests/test_p064a_negative_control.py`（T-15..T-19）。
> 公共夹具文件 A：`DATES=pd.bdate_range("2024-01-02", periods=20)`；`CODES=[f"00000{i}" for i in range(1,5)]`；`_write_fixture(root)` 写随机价格（`np.random.default_rng(20261216)`，`normal(0,0.01,(20,4))`→`10*cumprod(1+rets)`）+ `factor_value.pkl`（= prices）+ `factor_alt.pkl`（= prices*2.0）；`_cfg(root, out="out", **extra)` = `BacktestConfig(data_dir=root, output_dir=root/out, factor_files=["factor_value.pkl"], optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0), rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3), initial_capital=1_000_000.0, **extra)`；测试记录读取用 `json.loads(lines)`（同 P-062 `_records`）。

| # | 文件 | 覆盖 | 断言要点 |
|---|---|---|---|
| **T-1** | fixed_n | M1 校验与枚举 | 2×2 域 `expand_candidates` 顺序/内容/计数；重复域名/重复值/空域/`max_rounds=2`/`max_candidates=3`(2×2)/`max_candidates=1`(100×100，验证不物化) → `HypothesisError`；`max_candidates==count` 允许 |
| **T-2** | fixed_n | M1 往返与指纹 | `to_dict`→`from_dict` 相等；`fingerprint` 16 hex 且改值/改上限/交换域顺序变化；`from_dict` 归一 `np.int64`；`validate_candidates_against_prereg` 对 `np.int64` 通过、对 `1.0`/list/dict/NaN 拒绝（`PreregViolationError`）；`1`/`1.0`/`True` canonical 互异 |
| **T-3** | fixed_n | M1+M2 绑定 happy path | 夹具 + `HypothesisSpec("spec-t3",(ParamDomain("target_count",(1,2)),),2)` + `Preregistration("reg-t3",...,n_budget=2,metric="dsr",confirm_set=ConfirmationSet("2025-01-01","2025-06-30"),created_at="2026-12-16")` 写 `tmp_path/"prereg-t3.json"`；`_cfg(root,end_date="2024-01-31")` + `run_param_grid({"target_count":[1,2]}, search=SearchOptions(search_id="sid-t3", ledger_dir=root/"ledger-t3", prereg_path=path))`：2 结果键、`ledger_dir/prereg.json` 可 `load_preregistration` 相等、2 条 records `prereg_hash==prereg.fingerprint` 且 `data_slice` 以 `*..2024-01-31;data_fp=` 开头、`rec.get("code_hash") is None`（JSONL 无该键，勿用 `rec["code_hash"]`）、summary 9 键 `status=completed` |
| **T-4** | fixed_n | M1/M2 绑定拒绝 | 候选多/少（`[1,2,3]`/`[1]`）→ `PreregViolationError`、`ledger_dir` 不存在；窗口键：prereg 域 `ParamDomain("end_date",("2025-06-30",))` + 同网格 → `PreregViolationError`（禁键优先）；`run_factors(["fac_a"], search=SearchOptions(prereg_path=...))` 与 `run_all_factors(search=...)`（`FactorDatabase` 加 1 因子）→ `PreregViolationError` |
| **T-5** | fixed_n | M2 预注册校验 | 非法 metric / `n_budget=1`(候选 2) / `ConfirmationSet("2025-06-30","2025-01-01")` / `ConfirmationSet("20261216","2026-12-31")` / `created_at="20261216"` → `PreregError`；`n_budget=3` 合法 |
| **T-6** | fixed_n | M2 写读与不可覆盖 | `write_preregistration` 文件含 `schema_version`/`content_hash`、`load` 往返相等；二次写 → `PreregError` 且文件字节不变；`ledger_dir` 预置 `prereg.json` → `run_param_grid` 抛 `PreregError`（match `ledger_dir 已含 prereg.json`）且无 `trials.jsonl` |
| **T-7** | fixed_n | M2 篡改/损坏拒绝 | 篡改 `n_budget` → `PreregError`；删 `content_hash`；删 `created_at`；加未知键；坏 JSON；缺文件；`schema_version="9.9"` → 全部 `PreregError` |
| **T-8** | fixed_n | M2 搜索窗口守卫 | `ensure_search_before_confirmation`：`end_date=None`、`end_date="20261216"`、`end_date="2025-01-01"`（=start）、`"2025-06-30"`（>start）、`start_date="2025-01-02", end_date="2024-01-31"` → `PreregViolationError`；`start_date=None,end_date="2024-01-31"` 通过；`run_param_grid` 配 `_cfg(root, end_date=None)` → `PreregViolationError` 且 `ledger_dir` 不存在 |
| **T-9** | fixed_n | M2 确认集一次性 | `ConfirmationLedger(path)`：`records()==[]`、`used(h)==False`；`consume(h, actor="reviewer", at="2026-12-16")`（keyword-only）返回记录、`records()`1 行、`used` True；二次 `consume(h, actor=..., at=...)` → `ConfirmationAlreadyUsedError` 且行数仍 1；新实例 `ConfirmationLedger(path).consume(h, actor=..., at=...)` 仍抛；另一 hash `"b"*64` 可消费；非法 hash `"abc"`、空 actor、`at="20261216"` → `PreregError` |
| **T-10** | fixed_n | M2 账本回读与边界 | 不存在路径 `records()==[]` 且不创建文件；嵌套路径 `consume` 自动建父目录；坏 JSON 行/缺键行/非 dict 行（直接写入文件）→ `PreregError`；`at` 格式错误拒绝；`CONFIRM_ACCESS_FILENAME` 不在 search ledger_dir 自动生成 |
| **T-11** | fixed_n | M3 `SearchProvenance` | 默认全 None；合法值；frozen（`FrozenInstanceError`）；`code_hash=""` / `prompt_hash=" "` / `data_slice=""` / `temperature=-0.1` / `nan` / `inf` / `True` → `ValueError`；`SearchOptions()` 两新字段默认 None |
| **T-12** | fixed_n | M3 ledger JSONL 加法与契约保持 | (a) legacy 12 参 record → JSONL 键恰 12 个（无 6 新键）、`records()==[record]`；(b) 带 6 新值 record → JSONL 含键、回读相等；(c) `finalize` 后 CSV 表头 9 列、summary 9 键；(d) 引擎旧路径 `run_param_grid({"target_count":[1,2]}, search=SearchOptions(search_id="sid-old", ledger_dir=root/"ledger-old"))` → 每行 JSONL 键恰 12 个（无 `data_slice`） |
| **T-13** | fixed_n | M3 引擎 provenance 注入 | ① factor_grid `{"factor_files":[["factor_value.pkl"],["factor_alt.pkl"]]}` + `SearchOptions(provenance=SearchProvenance(code_hash="abc", model_version="m1", prompt_hash="p1", temperature=0.2))` → 2 条 records 字段等于给定值、两 `data_slice` 不同且等于 `*..*;data_fp=<data_fingerprint(cfg_i)>`（独立 deepcopy cfg 计算）；② 显式 `data_slice="custom-slice"` 覆盖（target_count [1]）；③ monkeypatch `BacktestEngineV2.run` 对 `target_count==2` 抛 `RuntimeError("probe-fail")`，`run_param_grid({"target_count":[1,2]}, provenance=...)` → 失败 record 仍带 `code_hash="abc"` 且 `data_slice` 非空；④ `run_factors(["fac_a"], provenance=...)` → record 带 provenance 且 `data_slice` 派生 |
| **T-14** | fixed_n | M1-M3 端到端组合 | prereg（T-3 同款）+ provenance（`code_hash="abc"`）同时启用 `run_param_grid({"target_count":[1,2]}, ...)` → `prereg.json`/`trials.jsonl`/`trials.csv`/`summary.json` 齐备；summary 9 键；records 2 条均带 `prereg_hash` + `code_hash="abc"` + `data_slice` 含 `data_fp`；`batch.last_search.search_id == "sid-both"` |
| **T-15** | negative | M7 泄漏 oracle（默认） | `run_leakage_oracle()`：`passed is True`、`leaky_status=="detected"`、`safe_status=="no_difference"`、`leaky_report.checked > 0`、`"抽样检查" in leaky_report.boundary`；`json.dumps(report.to_dict())` 成功且键集为 `{passed, leaky_status, safe_status, leaky, safe}`（5 键） |
| **T-16** | negative | M7 oracle 边界 | 12×2 全 0 close → leaky/safe 均 `no_difference`、`passed is False`；全 10.0 常数 close → leaky `detected`、`passed is True`；显式 `cut_points=[dates[3]]` + `now=datetime(2026,12,16,tzinfo=timezone.utc)` → `recomputed_at=="2026-12-16T00:00:00+00:00"`；自定义 20 日 ramp → `passed is True` |
| **T-17** | negative | M7 安慰剂默认与判别力 | `run_placebo_audit()` 两次相等；`passed is True`；`n_finite==n_experiments==200`；`false_positive_rate == false_positives/n_experiments`；`<= max_rate`；`max_rate == min(1.0, alpha+3*sqrt(alpha*(1-alpha)/n_experiments))`（approx）；monkeypatch `core.negative_control.deflated_sharpe_ratio`：恒 `0.99`（小参数 10×3×10）→ `false_positives==10` & `passed is False`；恒 `NaN` → `n_finite==0` & `passed is False`；交替 `1-alpha` / `1-alpha-1e-12`（4×2×5）→ `false_positives==2`、`false_positive_rate==0.5` |
| **T-18** | negative | M7 安慰剂参数与复现 | `n_experiments=0`/`n_trials=1`/`n_days=2`/`alpha=0.0`/`alpha=1.0`/`alpha=0.6`/`alpha=nan`/`seed=True` → `ValueError`；`(50,5,120,alpha=0.05,seed=1)` 两次相等且 `passed is True`；`(200,8,250,seed=20261216)` 默认参数小跑（可省）|
| **T-19** | negative | M7 端到端噪声（corrected ≠ 显著） | 按 RESEARCH §3 P03 夹具：`rng=default_rng(20261216)`；`dates=bdate_range("2024-01-02",periods=60)`；`codes=["000001".."000004"]`；`rets=rng.normal(0.0,0.01,(60,4))`；`prices=10*np.cumprod(1+rets, axis=0)`；`factor_random=rng.normal(size=(60,4))`；`write_price_fixture(root, dates, codes, prices)` + `write_factor(root, "factor_random", factor_random, dates, codes)`；`BacktestConfig(data_dir=root, output_dir=root/"out", factor_files=["factor_random.pkl"], optimizer=equal_weight target_count=2 max_weight=1.0, rebalance=fixed N_days=3, initial_capital=1_000_000, write_manifest=False)`；`run_param_grid({"target_count":[1,2]}, search=SearchOptions(search_id="probe-placebo", ledger_dir=root/"ledger"))` → 两结果 `additional_info["trials"]["dsr"]` 有限且 `< 0.95`、`corrected is True`、`research_watermark["required"] is False` |

---

## 6. 回归（T-R1..T-R8；基线实测 2026-12-16）

| 组 | 命令 / 范围 | 基线期望 |
|---|---|---|
| **T-R1** | `pytest tests/test_p062_search_trial_registration.py -q -p no:cacheprovider` | **16 passed**（P-062 契约锁） |
| **T-R2** | `pytest tests/test_batch_backtest.py -q -p no:cacheprovider` | **6 passed** |
| **T-R3** | `pytest tests/test_u_p051b_8_trials_multiple_testing.py -q -p no:cacheprovider` | **16 passed**（DSR 零改动） |
| **T-R4** | `pytest tests/test_p051c_oos.py -q -p no:cacheprovider` | **11 passed** |
| **T-R5** | `pytest tests/test_u_tsp_1_lookahead.py -q -p no:cacheprovider` | **27 passed**（lookahead 零改动） |
| **T-R6** | `pytest tests/ -q -p no:cacheprovider -k golden` | **25 passed**（零重录） |
| **T-R7** | `pytest tests/test_validation_declaration.py tests/test_a13_research_watermark.py -q -p no:cacheprovider` | 4 + 10 全部 passed（validation/水印零改动） |
| **T-R8** | `pytest tests/test_walk_forward.py tests/test_walk_forward_engine.py -q -p no:cacheprovider` | 6 + 6 passed（P-064b 面零改） |

> **L1..L10 契约锁映射**：L1 → T-R1 + T-12(a)(c)(d)；L2 → T-R3；L3 → T-R4；L4 → T-R8；L5 → T-R7（validation 4）；L6 → T-R7（watermark 10）；L7 → T-R5；L8 → T-R6 / G9；L9 → G1/G4/G5；L10 → T-R2 + T-12(d)。回退 R-8（black/mypy 超目标）对应 §2 S3c/G4/G5：最小修注解/格式，禁止改门禁命令。

---

## 7. 门禁（G1..G9；Step 9 实测 / Step 10 重跑）

| 门 | 命令 | 目标 |
|---|---|---|
| **G1** | `.venv\Scripts\python.exe -B -m pytest tests/ --collect-only -q -p no:cacheprovider` | **1994**（1975+19） |
| **G2** | `.venv\Scripts\python.exe -B -m pytest tests/test_p064a_fixed_n_selection.py tests/test_p064a_negative_control.py -q -p no:cacheprovider` | **19 passed** |
| **G3** | `.venv\Scripts\python.exe -B -m pytest tests/ -q -p no:cacheprovider` | **1993 passed + 1 skipped** |
| **G4** | mypy CI 全串（`--explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services`，`.venv` 解释器） | **175 files 0** |
| **G5** | `uv tool run --from black==26.5.1 black --check .` | **377 unchanged** |
| **G6** | `lint-imports` | **3 kept, 0 broken** |
| **G7** | `uv lock --check` | **exit 0** |
| **G8** | 覆盖率（`pytest --cov=core --cov=batch_backtest ...` 或既有 covA 命令） | 全量 **≥85%**；`core/selection.py` / `core/negative_control.py` 各 **≥90%**（Step 9 实测） |
| **G9** | `-k golden` | **25** 零重录 |

---

## 8. 低效排除表（非空）

| # | 潜在低效 | 排除措施 |
|---|---|---|
| 1 | `HypothesisSpec` 展开超大笛卡尔积才报错 | `__post_init__` 用 `math.prod(len(values))` 先算总数并与 `max_candidates` 比较，超限不物化 |
| 2 | `validate_candidates_against_prereg` 重复展开/规范化 | `expected` 只展开一次；候选排序 O(N log N)；diff 仅在实际不一致时构造 |
| 3 | 每 trial 重复 sha256 数据文件（grid 改 `data_dir` 时才不同） | `data_fp_cache` 按 `_data_fp_cache_key(cfg)` 缓存；首 trial 复用 base `data_fp` |
| 4 | `negative_control` 默认安慰剂耗时 | 纯 numpy + 已冻结 DSR 函数，默认 200×8×250 实测 0.19s；无需回测引擎 |
| 5 | `lookahead` oracle 数据拷贝 | 直接复用 `check_lookahead`（内部已按截点拷贝），默认 12×2 极小夹具 |
| 6 | `Preregistration` 每次属性访问重算 hash | 仅 `write/load` 与显式 `.fingerprint` 访问时计算；不在 property 缓存避免 frozen 复杂化（单次 64 hex sha256 极小） |
| 7 | `TrialLedger.append` 对旧路径多写 6 个 None 键 | `_OPTIONAL_RECORD_KEYS` 仅非 None 才写；旧路径 JSONL 12 键不变（体积/兼容双保） |
| 8 | `ConfirmationLedger.records()` 每次读盘 | 账本极小（每确认集 1 行）；代价可接受（正确性优先，避免跨实例缓存漏判） |
| 9 | 测试重复写大夹具 | 20 日 × 4 标的极小夹具；同一测试内复用 `tmp_path`/已有 fixture；T-13/T-19 控制回测次数 |
| 10 | 候选标量归一产生深拷贝 | 仅顶层标量 `_normalize_scalar`，无递归容器（容器直接拒绝） |

---

## 9. 实现期预测偏差（DV-1..DV-3，Step 9 前预登记）

| # | 预测 | 触发条件 / 处理 |
|---|---|---|
| **DV-1** | S1 红态可能不是「2 collection errors」而是「1 error + 1 file with 0 tests」：取决于 pytest 是整文件收集失败还是按文件报错 | 以实际输出记录；不修改预期（Step 9 实测为准） |
| **DV-2** | T-13 的 `factor_files` 网格 `param_id` 含列表 repr（`factor_files=['factor_value.pkl']`）→ 隔离目录经 `sanitize_token` 加 `~sha8`，`results` 键保持原始字符串 | 若 `sanitize_token` 对超长 token 生成超长目录（Windows 路径长限制），改为用短参数场景（例如 `target_count` + 自定义 `data_slice`），并在 IMPL 记 DV；不改变 DESIGN 语义 |
| **DV-3** | T-17 默认 `run_placebo_audit()` 的 `false_positives` / `n_finite` 与复审探针（0/200）可能因 `np.random.default_rng` 序列/调用顺序差异出现不同（如 1/200） | 断言用公式/上限（`passed True`、`rate<=max_rate`、`n_finite==n_experiments`）而非固定 `false_positives==0`，除非实测确实为 0 |

---

## 10. 范围守卫命令（N-1..N-8）

| # | 命令 / 检查 |
|---|---|
| **N-1** | 对新增/修改源码（含 untracked）：`git status --porcelain` 列出文件后，grep `\bnested\b|\bpurge\b|\bembargo\b|robust_score|ReleaseGate` → 0 命中（docs 除外） |
| **N-2** | `git diff -- core/trials.py` 空；新源码（含 untracked）grep `\bn_eff\b|\bmcs\b|\bspa\b|e-process|online_fdr` → 0 |
| **N-3** | `git diff -- core/engine_v2.py core/oos.py core/lifecycle.py core/walk_forward.py core/walk_forward_engine.py core/validation.py core/trials.py core/lookahead.py` 为空 |
| **N-4** | T-R1/T-R2 全绿 + T-12(a)(d) 旧路径 12 键断言通过 |
| **N-5** | `git diff -- pyproject.toml uv.lock .github/workflows/` 为空；`git status --porcelain -- scripts/` 为空 |
| **N-6** | `git status --porcelain` + `git diff --stat` 仅含 §1 清单文件 + docs 更新 |
| **N-7** | T-12(c) CSV 9 列 / summary 9 键断言通过 + T-R1 16 passed |
| **N-8** | 新源码（含 untracked）grep `\brequests\b|\bhttpx\b|\bopenai\b|\banthropic\b|urllib.request` → 0 |

---

## 11. 版本核验表（Step 6 输入）

| 依赖 / 运行时 | 声明（`pyproject.toml`） | 本地 `.venv` 实测（2026-12-16） | 本批用法 | 状态 |
|---|---|---|---|---|
| Python | `requires-python = ">=3.11"` | **3.12.11** | `from __future__ import annotations`、`X \| None` 类型注解（3.11+ 支持） | ✅（CI 3.11/3.12） |
| numpy | `numpy>=1.23.0` | **2.4.6** | `np.generic` / `np.random.default_rng` / `np.isfinite` / `np.std` | ✅ |
| pandas | `pandas>=2.0.0` | **3.0.3** | `pd.DataFrame` / `pd.bdate_range` / `pd.Timestamp`（`negative_control` oracle 夹具） | ✅ |
| scipy | `scipy>=1.10.0` | **1.17.1** | 仅经 `core.trials` 间接使用（未直接 import） | ✅ |
| pytest | `pytest>=7.4.0` | **9.0.3** | 测试运行 | ✅ |

- **无新依赖**：`pyproject.toml` / `uv.lock` 零改动；无 Node/外部服务/API。
- **无虚构库/函数**：所有 import 均来自仓内已存在模块（`core.lookahead` / `core.trials` / `core.trial_ledger` / `core.config`）或标准库/numpy/pandas。

---

## 12. Step 6 实施复审记录（2026-12-16 执行完毕）

> **复审形态**：独立 general-purpose 子代理**只读**复审；在仓外 `%TEMP%\p064a_step6\` 抽取 IMPL §3 代码块生成沙箱模块（`selection.py` 517 行 / `negative_control.py` 187 行 / `trial_ledger_patched.py` / `engine_patched.py`），编译 + mypy（temp）+ 20 项行为探针（含 T-3/T-12(d)/T-13/T-14/T-15/T-16/T-17/T-18/T-19 等价场景）；只读运行 `pytest --collect-only` 与版本读数；未改仓库任何文件（`git status` 前后一致）。
> **异质性披露**：同 Step 2/4——独立只读子代理（无共享上下文 + 无写权 + 自写探针）；基座异质性未获独立证据证明。
> **结论**：**PASS-WITH-COMMENTS**（**0 P1 / 1 P2 / 6 P3**，全部落回本文件）→ **放行 Step 7**。

### 12.1 核验读数

- **DESIGN ↔ IMPL 对齐**：D-1..D-14 / INV-1..INV-12 / T-1..T-19 / N-1..N-8 全部有落点；Step 4 关键修订全带入并经探针验证（`provenance_active` 旧路径 12 键；`PREREG_FORBIDDEN_PARAM_KEYS` 拒绝；`n_finite` 合取与 `alpha<=0.5`；per-trial `data_fp_cache` 两因子 `data_fp` 不同且逐位等于独立 `data_fingerprint(cfg_i)`；严格日期拒绝 `20261216`；ConfirmationLedger 每次读盘/新实例二次消费仍抛/坏行 `PreregError`；ledger_dir 预置 `prereg.json` 预检；M7 perturb 映射；T-19 夹具 `dsr=0.0019435/0.0048515`、`corrected=True`、`watermark=False`、4.0s；默认 placebo `0/200, max_rate=0.096233, passed=True, 0.20s`）。
- **签名/落点核对**：`core.lookahead.check_lookahead`（L112-122）、`LookaheadReport`（L76-109）、`core.trials.per_period_sharpe`（L101-103）/`deflated_sharpe_ratio`（L185-191）关键字一致；`core/trial_ledger.py` L17-24/L128-136/L139-154/L189-196/L198-206 锚点一致；`batch_backtest/engine.py` 调用点 L131/L206、`_run_search` L296-301、守卫 L307-310、`data_fp` L313、`ledger` L320、循环 L329、cfg/apply L334-339、record L387-400 全部一致（`data_fp` 先于插入点已定义，无前向引用）；IMPL 代码块 `ast.parse/compile` 通过；temp mypy `Success: 3 source files`。
- **版本/依赖**：Python 3.12.11 / numpy 2.4.6 / pandas 3.0.3 / scipy 1.17.1 / pytest 9.0.3 与本机实测一致；`pyproject.toml` 声明一致；零新依赖；`core.selection` 不 import batch/engine_v2/manifest/trial_ledger；`core.trial_ledger` 不 import selection。
- **测试/门禁**：T-1..T-19 19 例映射 14+5；T-R 例数独立 collect 实测：p062 **16** / batch **6** / u_p051b_8 **16** / p051c_oos **11** / lookahead **27** / golden **25** / validation **4** + a13 **10** / walk_forward **6** + engine **6**；基线 collect **1975**；门禁算术 1994 / 175 / 377 正确；低效排除 10 行非空；外部复用 N/A 行存在。
- **范围守卫**：抽取源码词边界 grep `nested/purge/embargo/robust_score/ReleaseGate/n_eff/mcs/spa/e-process/online_fdr/requests/httpx/openai/anthropic` 全部 0 命中；工作树无源码改动（Step 5 文档阶段）。

### 12.2 问题清单与落回

| 编号 | 级别 | 问题（证据） | 落回 |
|---|---|---|---|
| **P2-1** | P2 | T-15 写 `to_dict` 含「4 键」，与 §3.2 实现 5 键（`passed/leaky_status/safe_status/leaky/safe`）矛盾（探针 `n_keys=5`） | 已改 T-15 为键集 5 键（不改 `to_dict`） |
| P3-1 | P3 | T-3 若用 `rec["code_hash"]` 会 `KeyError`（D-6 省略 None 键） | 已改 `rec.get("code_hash") is None` |
| P3-2 | P3 | T-19 文字 `cumprod(1+rets)` 缺 `axis=0` | 已补 `axis=0` 并写全 `write_price_fixture`/`write_factor` 参数 |
| P3-3 | P3 | T-9 `consume(h,"actor","2026-12-16")` 与 keyword-only 签名不符 | 已改 `consume(h, actor=..., at=...)` |
| P3-4 | P3 | IMPL 未显式承接 D-6 的 U-7 口径（不提升 schema_version 理由） | 已在 §3.3 末尾补 U-7 口径 |
| P3-5 | P3 | 契约锁 L1..L10 与 R-8 无显式 IMPL 落点 | §4 补 R-8；§6 后补 L1..L10→T-R/T-12 映射行 |
| P3-6 | P3 | 规模预估（330/210）与代码块（517/187）不符 | §1 已按实测更新 |

**未覆盖项（E5）**：Step 6 未实际落码与落测试文件（Step 9）；全量 pytest/golden/mypy CI 全串/black/lint 未跑（Step 9/10）；`engine_patched.py` 仅编译与浅层核对（未单跑 mypy）。

### 12.3 放行判定

**PASS-WITH-COMMENTS（0 P1 / 1 P2 / 6 P3 全落回）→ 放行 Step 7（CHECKLIST）**。
