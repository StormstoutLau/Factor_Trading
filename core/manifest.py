"""运行清单（P-011 D7）。

设计依据：DESIGN_backtest_validation.md §4.4 / §5.2。目标：任何一个输出目录都能
自证"它是用哪个 commit、哪份数据、哪份配置跑出来的"。

``input_fingerprint`` 覆盖 ``git.commit + git.dirty`` / 数据 sha256 / 规范化配置（路径位置
无关），**不含**时间戳、``run_id`` 与环境版本 —— 同一输入两次运行的指纹必须相同。
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.metadata
import inspect
import json
import logging
import platform
import subprocess
import types
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

MANIFEST_SCHEMA_VERSION = "1.1"
_SHA_CHUNK = 1024 * 1024


_FINGERPRINT_PATH_MARKER = "<path>"


def _jsonable(value: Any, *, mode: str = "display") -> Any:
    """把任意配置值转成 JSON 可序列化对象。

    ``mode="display"``：落盘 ``manifest.config``——Path 保留字符串、callable 记
    ``"<callable>"``；``mode="fingerprint"``：进入 ``input_fingerprint``——Path 归一为
    ``"<path>"``（保留 set/unset 语义），callable 记稳定说明符（见 ``_callable_descriptor``）。
    未知对象两个模式共用稳定标记。
    """
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Path):
        return str(value) if mode == "display" else _FINGERPRINT_PATH_MARKER
    if isinstance(value, Enum):
        return _jsonable(value.value, mode=mode)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _jsonable(getattr(value, field.name), mode=mode)
            for field in dataclasses.fields(value)
        }
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item, mode=mode) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(item, mode=mode) for item in value]
    if callable(value):
        return "<callable>" if mode == "display" else _callable_descriptor(value)
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    marker = f"<unserializable:{type(value).__module__}.{type(value).__qualname__}>"
    logger.warning("manifest: 无法序列化的配置值 %r，记为 %s", type(value), marker)
    return marker


def _stable_const(value: Any) -> Any:
    """把 ``code.co_consts`` 规范化为可 JSON 化的稳定结构（嵌套 code 用 co_code 哈希）。"""
    if isinstance(value, types.CodeType):
        return ["code", hashlib.sha256(value.co_code).hexdigest(), _stable_const(value.co_consts)]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, tuple):
        return [_stable_const(item) for item in value]
    if isinstance(value, frozenset):
        return ["frozenset", sorted(repr(_stable_const(item)) for item in value)]
    return ["opaque", type(value).__name__]


def _callable_descriptor(value: Any) -> str:
    """指纹用 callable 说明符：模块 + 限定名 + 源码/字节码/常量三段哈希（A-15①）。"""
    module = getattr(value, "__module__", None) or "?"
    qualname = getattr(value, "__qualname__", None) or type(value).__qualname__
    try:
        source = inspect.getsource(value)
    except (OSError, TypeError):
        source = None
    parts = [f"{module}.{qualname}"]
    if source is not None:
        parts.append("src:" + hashlib.sha256(source.encode("utf-8")).hexdigest()[:8])
    code = getattr(value, "__code__", None)
    if code is not None:
        parts.append("code:" + hashlib.sha256(code.co_code).hexdigest()[:8])
        payload = _canonical_json(_stable_const(code.co_consts)).encode("utf-8")
        parts.append("consts:" + hashlib.sha256(payload).hexdigest()[:8])
    return "<callable:" + "#".join(parts) + ">"


def _sha256_file(path: Path) -> str | None:
    """文件 sha256（1 MiB 分块）；不存在返回 ``None``。"""
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_SHA_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_info(root: Path) -> dict[str, Any]:
    """``{commit, dirty}``；git 不可用或非仓库时返回 ``None`` 值，不抛异常。"""
    info: dict[str, Any] = {"commit": None, "dirty": None}
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if commit.returncode == 0:
            info["commit"] = commit.stdout.strip() or None
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if status.returncode == 0:
            info["dirty"] = bool(status.stdout.strip())
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover - 环境依赖
        logger.warning("manifest: 读取 git 状态失败（%s），commit/dirty 记 null", exc)
    return info


def _dist_version(distribution: str) -> str | None:
    """已安装分发版本；未安装返回 ``None``（A-21）。"""
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None


def _environment() -> dict[str, Any]:
    try:
        import numba

        numba_version: str | None = numba.__version__
    except ImportError:  # pragma: no cover - numba 为可选依赖
        numba_version = None
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "numba": numba_version,
        "scipy": _dist_version("scipy"),
        "sklearn": _dist_version("scikit-learn"),
        "cvxpy": _dist_version("cvxpy"),
    }


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _fingerprint(
    git_commit: str | None,
    git_dirty: bool | None,
    data_files: list[dict[str, Any]],
    config: Any,
) -> str:
    payload = {
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "data": {item["name"]: item["sha256"] for item in data_files},
        "config": config,
    }
    return "sha256:" + hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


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
    run_id: str | None = None,
) -> dict[str, Any]:
    """构造运行清单（键集见 DESIGN §5.2）。

    ``run_id``：P-062 加法式关键字；``None`` → 生成新 uuid4（默认行为逐字不变），
    显式传值 → 复用（搜索回填保留首跑 run_id，D-10）。
    """
    data_dir = Path(data_dir)
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[1]

    files: list[dict[str, Any]] = []
    for name in data_files:
        path = data_dir / name
        files.append(
            {
                "name": name,
                "exists": path.is_file(),
                "sha256": _sha256_file(path),
                "bytes": path.stat().st_size if path.is_file() else None,
            }
        )

    git = _git_info(root)
    config = _jsonable(cfg)  # display：落盘保留绝对路径
    fingerprint_config = _jsonable(cfg, mode="fingerprint")  # Path→"<path>"、callable→说明符

    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "run_id": run_id or str(uuid.uuid4()),
        "input_fingerprint": _fingerprint(
            git.get("commit"), git.get("dirty"), files, fingerprint_config
        ),
        "git": git,
        "config": config,
        "data": {"dir": str(data_dir), "files": files},
        "environment": _environment(),
        "caliber": _jsonable(caliber),
        "benchmark": benchmark,
        "timestamps": {
            "started_at": started_at.isoformat(timespec="seconds"),
            "finished_at": finished_at.isoformat(timespec="seconds"),
        },
        "outputs": dict(outputs or {}),
    }


def write_manifest(manifest: Mapping[str, Any], paths: Sequence[Path]) -> list[Path]:
    """把同一份 manifest 写入 0..n 个目录（目录不存在则创建）。"""
    payload = json.dumps(manifest, ensure_ascii=False, indent=2)
    written: list[Path] = []
    for path in paths:
        directory = Path(path)
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / "manifest.json"
        target.write_text(payload, encoding="utf-8")
        written.append(target)
    return written
