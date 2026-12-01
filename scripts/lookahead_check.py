#!/usr/bin/env python3
"""未来数据检查 CLI（U-TSP-1）：数据目录 + 信号函数 → lookahead.json / 退出码。

用法：
    python scripts/lookahead_check.py --data-dir DIR --signal "module:fn" \\
        [--cut 2024-01-05 ...] [--max-points 3] [--out DIR] [--json]

退出码：0 = no_difference / 1 = detected / 2 = 其余非通过或输入错误 / 130 = 取消。

`signal_fn` 契约：``fn(data: Mapping[str, pd.DataFrame], cut: pd.Timestamp)``
返回 ``pd.Series`` / ``Mapping[str, float]`` / ``None``；只允许依赖入参。
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
for _path in (REPO_ROOT, Path.cwd()):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from core.lookahead import (  # noqa: E402
    BOUNDARY,
    DEFAULT_ATOL,
    DEFAULT_MAX_DIFFERENCES,
    DEFAULT_MAX_POINTS,
    DEFAULT_RTOL,
    PERTURB_FACTOR,
    LookaheadReport,
    check_lookahead,
)

DATA_FILES = ("close", "open", "high", "low", "returns")


def _load_data(root: Path) -> dict[str, pd.DataFrame]:
    data: dict[str, pd.DataFrame] = {}
    if not root.is_dir():
        raise FileNotFoundError(f"数据目录不存在: {root}")
    for name in DATA_FILES:
        path = root / f"{name}.pkl"
        if path.is_file():
            data[name] = pd.read_pickle(path)
    if "close" not in data:
        raise FileNotFoundError(f"缺少 close.pkl: {root}")
    return data


def _resolve_signal(spec: str) -> Any:
    module_name, separator, function_name = spec.partition(":")
    if not separator or not module_name.strip() or not function_name.strip():
        raise ValueError(f"--signal 需要 'module:function' 形式，实际 {spec!r}")
    module = importlib.import_module(module_name.strip())
    function = getattr(module, function_name.strip())
    if not callable(function):
        raise TypeError(f"--signal 目标不可调用: {spec!r}")
    return function


def _write_report(report: LookaheadReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)
    (out_dir / "lookahead.json").write_text(payload + "\n", encoding="utf-8")


def _cancelled_report(max_points: int) -> LookaheadReport:
    return LookaheadReport(
        status="cancelled",
        cut_points=(),
        checked=0,
        failed=0,
        skipped=(),
        differences=(),
        tolerance={"rtol": DEFAULT_RTOL, "atol": DEFAULT_ATOL},
        method={
            "variants": ["delete", "perturb"],
            "perturb_factor": PERTURB_FACTOR,
            "max_points": int(max_points),
            "max_differences": DEFAULT_MAX_DIFFERENCES,
            "error_reason": "keyboard_interrupt",
        },
        boundary=BOUNDARY,
        recomputed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="未来数据检查器（U-TSP-1，抽样检查）")
    parser.add_argument("--data-dir", required=True, help="含 close.pkl（及可选 OHLC）的目录")
    parser.add_argument("--signal", required=True, help="信号函数，形式 'module:function'")
    parser.add_argument("--cut", action="append", default=None, help="显式截点（可重复）")
    parser.add_argument("--max-points", type=int, default=DEFAULT_MAX_POINTS, help="默认截点数")
    parser.add_argument("--out", default=None, help="输出目录（写 lookahead.json）")
    parser.add_argument("--json", action="store_true", help="把完整报告打印到 stdout")
    args = parser.parse_args(argv)

    try:
        data = _load_data(Path(args.data_dir))
        signal_fn = _resolve_signal(args.signal)
        cuts = [pd.Timestamp(value) for value in args.cut] if args.cut else None
        report = check_lookahead(data, signal_fn, cuts, max_points=args.max_points)
    except KeyboardInterrupt:
        report = _cancelled_report(args.max_points)
        if args.out:
            _write_report(report, Path(args.out))
        return 130
    except (OSError, ValueError, TypeError, ImportError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.out:
        _write_report(report, Path(args.out))
    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"lookahead: {report.status} cuts={len(report.cut_points)} "
            f"checked={report.checked} failed={report.failed}"
        )
    return {"no_difference": 0, "detected": 1}.get(report.status, 2)


if __name__ == "__main__":
    sys.exit(main())
