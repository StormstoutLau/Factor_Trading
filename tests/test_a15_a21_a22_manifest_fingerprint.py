"""A-15 + A-21 + A-22：manifest 指纹稳定化 / 环境补全 / 路径归一。

DESIGN §8：T-A15-01..03 / T-A21-01..02 / T-A22-01..03 / T-S01，共 9 例。
指纹断言一律比较相等/不等，不断言十六进制原值。
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

from core.config import BacktestConfig, OptimizerConfig, RebalanceConfig
from core.manifest import MANIFEST_SCHEMA_VERSION, _environment, build_manifest

_T0 = datetime(2024, 1, 2, 9, 30, 0)
_T1 = datetime(2024, 1, 2, 15, 0, 0)


def _config_at(data_dir, **overrides) -> BacktestConfig:
    data_dir = Path(data_dir)
    return BacktestConfig(
        data_dir=data_dir,
        output_dir=data_dir / "out",
        factor_files=["factor_value.pkl"],
        optimizer=OptimizerConfig(method="equal_weight", target_count=2, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="N_days", n_days=3),
        initial_capital=1_000_000.0,
        **overrides,
    )


def _write_close(data_dir, payload: bytes = b"probe-bytes") -> None:
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "close.pkl").write_bytes(payload)


def _manifest(data_dir, cfg=None, data_files=("close.pkl",), **overrides) -> dict:
    data_dir = Path(data_dir)
    cfg = cfg or _config_at(data_dir, **overrides)
    return build_manifest(
        cfg,
        data_dir=data_dir,
        data_files=list(data_files),
        caliber={"ruleset_version": "test"},
        started_at=_T0,
        finished_at=_T1,
    )


def _callback_one(*args):
    return 1.0


def _callback_two(*args):
    return 9.9


class _UnknownValue:
    pass


def test_t_a15_01_dirty_enters_fingerprint(tmp_path, monkeypatch):
    """A-15③：同 commit 下 dirty 状态变化必须改变指纹。"""
    _write_close(tmp_path)
    fingerprints = {}
    for dirty in (False, True, None):
        monkeypatch.setattr(
            "core.manifest._git_info",
            lambda root, _dirty=dirty: {"commit": "abc123", "dirty": _dirty},
        )
        manifest = _manifest(tmp_path)
        assert manifest["git"]["dirty"] is dirty
        fingerprints[dirty] = manifest["input_fingerprint"]

    assert fingerprints[False] != fingerprints[True]
    assert fingerprints[None] != fingerprints[False]
    assert fingerprints[None] != fingerprints[True]


def test_t_a15_02_callable_distinguished(tmp_path):
    """A-15①：不同实现（含同行双 lambda）指纹必异；display 仍为 ``"<callable>"``。"""
    _write_close(tmp_path)
    cfg_one = _config_at(tmp_path, execution_price_custom_callback=_callback_one)
    cfg_two = _config_at(tmp_path, execution_price_custom_callback=_callback_two)

    first = _manifest(tmp_path, cfg=cfg_one)
    again = _manifest(tmp_path, cfg=cfg_one)
    other = _manifest(tmp_path, cfg=cfg_two)
    assert first["input_fingerprint"] == again["input_fingerprint"]
    assert first["input_fingerprint"] != other["input_fingerprint"]
    assert first["config"]["execution_price_custom_callback"] == "<callable>"

    module_path = tmp_path / "same_line_lambdas.py"
    module_path.write_text("L1 = lambda *a: 1.0; L2 = lambda *a: 9.9\n", encoding="utf-8")
    spec = importlib.util.spec_from_file_location("same_line_lambdas", module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["same_line_lambdas"] = module
    try:
        spec.loader.exec_module(module)
        fp_a = _manifest(
            tmp_path, cfg=_config_at(tmp_path, execution_price_custom_callback=module.L1)
        )["input_fingerprint"]
        fp_b = _manifest(
            tmp_path, cfg=_config_at(tmp_path, execution_price_custom_callback=module.L2)
        )["input_fingerprint"]
    finally:
        sys.modules.pop("same_line_lambdas", None)
    assert fp_a != fp_b


def test_t_a15_03_unknown_marker_stable(tmp_path):
    """A-15②：未知对象用稳定标记，同逻辑输入两实例指纹相同，且不含内存地址。"""
    _write_close(tmp_path)
    first = _manifest(
        tmp_path, cfg=_config_at(tmp_path, execution_price_custom_callback=_UnknownValue())
    )
    second = _manifest(
        tmp_path, cfg=_config_at(tmp_path, execution_price_custom_callback=_UnknownValue())
    )

    assert first["input_fingerprint"] == second["input_fingerprint"]
    marker = first["config"]["execution_price_custom_callback"]
    assert marker.startswith("<unserializable:")
    assert marker.endswith("._UnknownValue>")
    assert " object at 0x" not in json.dumps(first)


def test_t_a21_01_environment_contains_optimizer_deps():
    """A-21：环境块必须记录 scipy / sklearn / cvxpy（与 pyproject 必需依赖一致）。"""
    env = _environment()
    assert set(env) == {
        "python",
        "platform",
        "numpy",
        "pandas",
        "numba",
        "scipy",
        "sklearn",
        "cvxpy",
    }
    assert env["scipy"] == importlib.metadata.version("scipy")
    assert env["sklearn"] == importlib.metadata.version("scikit-learn")
    assert env["cvxpy"] == importlib.metadata.version("cvxpy")


def test_t_a21_02_missing_distribution_is_none(monkeypatch):
    """A-21 边界：发行版元数据缺失 → 对应键为 ``None``，不抛异常。"""

    def _missing(name):
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr("core.manifest.importlib.metadata.version", _missing)
    env = _environment()
    assert env["scipy"] is None
    assert env["sklearn"] is None
    assert env["cvxpy"] is None
    assert isinstance(env["numpy"], str)


def test_t_a22_01_fingerprint_path_independent(tmp_path):
    """A-22：同字节数据放在不同目录 → 指纹相同。"""
    manifests = []
    for name in ("loc_a", "loc_b"):
        directory = tmp_path / name
        _write_close(directory)
        manifests.append(_manifest(directory))

    assert manifests[0]["data"]["files"][0]["sha256"] == manifests[1]["data"]["files"][0]["sha256"]
    assert manifests[0]["input_fingerprint"] == manifests[1]["input_fingerprint"]


def test_t_a22_02_set_unset_path_still_distinguishes(tmp_path):
    """A-22 护栏：``audit_trace_dir`` 未设 vs 已设 → 指纹必异（off/on 语义保持）。"""
    _write_close(tmp_path)
    off = _manifest(tmp_path, cfg=_config_at(tmp_path, audit_trace_dir=None))
    on = _manifest(tmp_path, cfg=_config_at(tmp_path, audit_trace_dir=tmp_path / "audit"))
    assert off["input_fingerprint"] != on["input_fingerprint"]


def test_t_a22_03_absolute_paths_kept_in_manifest(tmp_path):
    """A-22 护栏：落盘 ``data.dir`` / ``config`` 仍保留绝对路径。"""
    _write_close(tmp_path)
    manifest = _manifest(tmp_path)
    assert manifest["data"]["dir"] == str(tmp_path)
    assert manifest["config"]["data_dir"] == str(tmp_path)
    assert manifest["config"]["output_dir"] == str(tmp_path / "out")


def test_t_s01_schema_version_bumped(tmp_path):
    """D6：指纹语义与环境键集变更 → schema 1.0 → 1.1。"""
    _write_close(tmp_path)
    manifest = _manifest(tmp_path)
    assert MANIFEST_SCHEMA_VERSION == "1.1"
    assert manifest["schema_version"] == "1.1"
