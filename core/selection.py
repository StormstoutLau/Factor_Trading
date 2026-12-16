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
_DATE_RE = re.compile(r"\A\d{4}-\d{2}-\d{2}\Z")
_HASH_RE = re.compile(r"\A[0-9a-f]{64}\Z")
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
        if not isinstance(self.values, (list, tuple)):
            raise HypothesisError(f"ParamDomain({self.name}).values 必须为 list/tuple 标量序列")
        raw_values = tuple(self.values)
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
            {domain.name: value for domain, value in zip(self.domains, values)} for values in combos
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
            raise HypothesisError(
                "HypothesisSpec 必须为含 spec_id/domains/max_candidates/max_rounds 的映射"
            )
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
        if not isinstance(self.metric, str) or self.metric not in PREREG_METRICS:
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
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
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
        raise PreregViolationError(
            "绑定预注册的搜索必须显式设置 cfg.end_date，以便校验与确认集不重叠"
        )
    end_value = _validate_date_str(end_date, "end_date", PreregViolationError)
    if start_date is not None:
        start_value = _validate_date_str(start_date, "start_date", PreregViolationError)
        if start_value > end_value:
            raise PreregViolationError(f"start_date 晚于 end_date: {start_value} > {end_value}")
    if end_value >= prereg.confirm_set.start:
        raise PreregViolationError(
            f"搜索窗口与确认集重叠: end_date={end_value} "
            f">= confirm_set.start={prereg.confirm_set.start}"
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
        except (OSError, UnicodeDecodeError) as exc:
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
