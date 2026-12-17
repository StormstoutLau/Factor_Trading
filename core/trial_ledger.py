"""trial 登记账本（P-062）：search 级计数 + 逐条 trial + 两代 manifest 审计。

设计依据：DESIGN_p062_search_trial_registration.md §3.1 / IMPL §3.1。

- **纯函数核**（``sanitize_token`` / ``data_fingerprint`` / ``param_fingerprint`` /
  ``compute_trial_stats``）无全局状态；显式 I/O 集中在 ``TrialLedger`` 的
  ``append`` / ``records`` / ``finalize`` 三方法。
- **依赖方向（INV-10 / D-14）**：只依赖标准库与 numpy；**不** import
  ``core.engine_v2`` / ``core.analytics`` / ``batch_backtest`` / ``core.manifest``
  （防循环依赖，不复用 manifest 私有函数）。
- **密钥错误处理（D-9）**：``append`` / ``finalize`` 的 ``OSError`` 向上抛，
  由 batch 层决定中止语义，本模块不静默吞。
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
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
_OPTIONAL_RECORD_KEYS = (
    "code_hash",
    "model_version",
    "prompt_hash",
    "temperature",
    "data_slice",
    "prereg_hash",
)
_TOKEN_SAFE = re.compile(r"[^A-Za-z0-9._-]")
_CSV_FIELDS = (
    "param_id",
    "status",
    "sharpe",
    "error_kind",
    "param_applied",
    "param_fingerprint",
    "output_dir",
    "started_at",
    "finished_at",
)


def utc_now_iso() -> str:
    """UTC 秒级 ISO 时间戳（全账本统一）。"""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sanitize_token(token: str) -> str:
    """路径安全 token（DESIGN §3.2 C-4）：非法字符 → ``_``；发生替换则追加 ``~<sha8>``。"""
    cleaned = _TOKEN_SAFE.sub("_", token)
    if cleaned == token and cleaned:
        return cleaned
    return f"{cleaned}~{hashlib.sha256(token.encode('utf-8')).hexdigest()[:8]}"


def _sha256_file(path: Path) -> str:
    """文件内容 sha256；不存在记 ``<missing>``（参与 hash，不抛）。"""
    if not path.is_file():
        return "<missing>"
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalize(value: Any) -> Any:
    """JSON 归一：np 标量 / Path / 不可序列化 → 稳定表示（D-14 自实现，不复用 manifest 私有函数）。"""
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
    """数据文件内容指纹（缺失记 ``<missing>``）；用于 search_id 短哈希（D-6）。"""
    names = [
        cfg.close_file,
        cfg.open_file,
        cfg.high_file,
        cfg.low_file,
        cfg.adj_factor_file,
        cfg.suspend_file,
        cfg.industry_file,
        cfg.st_file,
        *list(cfg.factor_files),
    ]
    if getattr(cfg, "mktcap_file", None):
        names.append(cfg.mktcap_file)
    base = Path(getattr(cfg, "data_dir", "."))
    parts = [f"{name}:{_sha256_file(base / name)}" for name in names]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def param_fingerprint(params: Mapping[str, Any], *, data_fp: str = "") -> str:
    """参数组合指纹：sha256(规范化 JSON{params, data_fp})[:12]。"""
    payload = json.dumps(
        {"params": _normalize(dict(params)), "data": data_fp},
        sort_keys=True,
        ensure_ascii=False,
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


@dataclass(frozen=True)
class SearchOptions:
    """一次搜索的登记选项（调用方显式传入；``None`` = 不启用登记）。"""

    search_id: str | None = None
    ledger_dir: Path | None = None
    isolate_outputs: bool = True
    prefix: str = "search"
    resume: bool = False
    provenance: SearchProvenance | None = None  # P-064a 加法
    prereg_path: Path | None = None  # P-064a 加法（由 batch 层 load/校验）
    persist_returns: bool = False  # P-064c M4 加法（末尾字段；默认关闭）

    def __post_init__(self) -> None:
        if not isinstance(self.persist_returns, bool):
            raise ValueError(
                f"SearchOptions.persist_returns 必须为 bool，当前={self.persist_returns!r}"
            )


@dataclass(frozen=True)
class TrialRecord:
    """逐条 trial 记录（JSONL 一行）。"""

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
    code_hash: str | None = None
    model_version: str | None = None
    prompt_hash: str | None = None
    temperature: float | None = None
    data_slice: str | None = None
    prereg_hash: str | None = None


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
    """一次 search 的登记账本（JSONL 主档 + CSV 视图 + summary）。"""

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
        """追加一行 JSONL（flush 落盘）；``params`` 走 ``_normalize``（D-14，与指纹同口径）。"""
        payload = asdict(record)
        payload["params"] = _normalize(payload["params"])
        for key in _OPTIONAL_RECORD_KEYS:
            if payload.get(key) is None:
                payload.pop(key, None)
        line = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
            handle.flush()

    def records(self) -> list[TrialRecord]:
        """回读全部记录（按写入顺序）。"""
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
        """写 ``trials.csv``（由 jsonl 重建）+ ``summary.json``（tmp + replace 原子落盘）。"""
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
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8"
        )
        tmp.replace(self.summary_path)  # 原子落盘
        return self.summary_path

    def _write_csv(self, records: Sequence[TrialRecord]) -> None:
        with self.csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(_CSV_FIELDS))
            writer.writeheader()
            for record in records:
                writer.writerow({name: getattr(record, name) for name in _CSV_FIELDS})
