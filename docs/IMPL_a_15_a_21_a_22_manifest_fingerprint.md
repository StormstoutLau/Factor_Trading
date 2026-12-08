# IMPL — A-15 + A-21 + A-22：manifest 指纹稳定化 / 环境补全 / 路径归一（Step 5-6）

> **批次**：A-15 + A-21 + A-22（P3，合批；终审 §6 整改顺序第 6 位，manifest 小批）
> **日期**：2026-12-08
> **上游**：[RESEARCH](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md)（Step 2 两轮复审闭环）/ [DESIGN](DESIGN_a_15_a_21_a_22_manifest_fingerprint.md)（Step 4 两轮复审闭环，见 §11）
> **下游**：[CHECKLIST](CHECKLIST_a_15_a_21_a_22_manifest_fingerprint.md)（Step 7，已创建）
> **基线**：`27302d5`；collect 1840 / 全量 1839+1 / mypy 169·0 / black 359 / lint 3 kept / `uv lock --check` exit 0
> **状态**：Step 5-6 完成（落码 TDD 红→绿 + 两轮异构复审闭环，见 §10）；C4 文档留 Step 9；未提交。

---

## 1. 改动清单（C1-C4）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/manifest.py` | `_jsonable` 双模式（display/fingerprint）；新增 `_callable_descriptor` / `_stable_const` / `_dist_version`；`_environment` 5→8 键；`_fingerprint` 增 `git_dirty`；`build_manifest` 双份 config 装配；`MANIFEST_SCHEMA_VERSION` 1.0→1.1；模块 docstring 同步 | 修改 |
| **C2** | `tests/test_manifest.py` | L91 环境键集 `{python, platform, numpy, pandas, numba}` → 8 键（black 多行） | 修改（1 处） |
| **C3** | `tests/test_a15_a21_a22_manifest_fingerprint.py` | 新增 9 例：T-A15-01/02/03、T-A21-01/02、T-A22-01/02/03、T-S01 | 新增 |
| **C4** | `CHANGELOG.md` / `docs/DESIGN_backtest_validation.md` / `docs/PROGRESS.md` | CHANGELOG 一条；DESIGN §4.4/§5.2 口径回写 + L458 确定性声明；PROGRESS §3.152 + §1.4.1 | 修改 |

> **无新增依赖**（`importlib.metadata` / `inspect` / `types` 均标准库）、**无新模块**（除测试文件）、**无数据迁移**、**无 import-linter 契约变更**。
> **不改**：`core/config.py`、`core/engine_v2.py`、`core/data.py`、`core/trace.py`、`core/oos.py`、`web/**`、`live/**`、`services/**`、`pyproject.toml`。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 版本 | 验证方式 | 状态 |
|---|---|---|---|---|
| Python | `requires-python >=3.11`；CI 3.11/3.12 | 3.12.11（本机） | pyproject L150 `python_version="3.11"` | ✅ E3 |
| 新增三方依赖 | — | **无** | 仅 `importlib.metadata` / `inspect` / `types`（3.11+ 标准库） | N/A |
| scipy / scikit-learn / cvxpy | `pyproject.toml` L30/L33/L38 必需依赖 | 1.17.1 / 1.9.0 / 1.9.1（本机） | `.venv` 实读（E2 P2） | ✅ E2 |
| mypy | CI 目标含 `core`、不含 `tests` | 仓内锁定 | `.github/workflows/tests.yml` L46 | ✅ E3 |
| black | `line-length=100` | 仓内既有 | pyproject L104-105 | ✅ E3 |
| `_jsonable` 调用点 | 全仓仅 `core/manifest.py` 内 6 处（L40/43/46/48/157/167），无外部引用 | — | `Grep "_jsonable"`（Step 4 复审实证） | ✅ E3 |

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── core/
│   └── manifest.py                              # C1（约 +70/−25 行）
├── tests/
│   ├── test_manifest.py                         # C2（L91 一处）
│   └── test_a15_a21_a22_manifest_fingerprint.py # C3（新增，9 例，约 170 行）
├── CHANGELOG.md                                 # C4
└── docs/
    ├── DESIGN_backtest_validation.md            # C4（§4.4 / §5.2 / L458）
    └── PROGRESS.md                              # C4
```

---

## 3. 文件级落码

### 3.1 `core/manifest.py`（C1）

#### C1-a 模块头与常量

```python
# L6-L7 docstring 替换
``input_fingerprint`` 覆盖 ``git.commit + git.dirty`` / 数据 sha256 / 规范化配置（路径位置
无关），**不含**时间戳、``run_id`` 与环境版本。
```

```python
# L12-L22 导入区：新增三个标准库导入（保持字典序，black/isort 口径）
import importlib.metadata
import inspect
import types
```

```python
# L29
MANIFEST_SCHEMA_VERSION = "1.1"
```

#### C1-b `_jsonable` 双模式（替换 L33-L56）

```python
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
```

#### C1-c 新增 `_stable_const` / `_callable_descriptor`（紧随 `_jsonable` 之后）

```python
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
    """指纹用 callable 说明符：模块 + 限定名 + 源码/字节码/常量三段哈希。"""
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
```

> `_canonical_json` 定义在后方（L115），调用时解析，模块导入无副作用；不改其位置。

#### C1-d 环境补全（替换 L99-L112，新增 `_dist_version`）

```python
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
```

#### C1-e 指纹构造（替换 L119-L125）

```python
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
```

#### C1-f `build_manifest` 装配（替换 L156-L162）

```python
    git = _git_info(root)
    config = _jsonable(cfg)  # display：落盘保留绝对路径
    fingerprint_config = _jsonable(cfg, mode="fingerprint")  # Path→"<path>"、callable→说明符

    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "run_id": str(uuid.uuid4()),
        "input_fingerprint": _fingerprint(
            git.get("commit"), git.get("dirty"), files, fingerprint_config
        ),
```

> L163-L173 其余键（`git` / `config` / `data` / `environment` / `caliber` / `benchmark` / `timestamps` / `outputs`）**一字不改**；`caliber=_jsonable(caliber)`（L167）保持 display 默认（DESIGN §5 契约）。

### 3.2 `tests/test_manifest.py`（C2，仅 L91）

```python
    assert set(manifest["environment"]) == {
        "python",
        "platform",
        "numpy",
        "pandas",
        "numba",
        "scipy",
        "sklearn",
        "cvxpy",
    }
```

### 3.3 `tests/test_a15_a21_a22_manifest_fingerprint.py`（C3，新增 9 例）

```python
"""A-15 + A-21 + A-22：manifest 指纹稳定化 / 环境补全 / 路径归一。

DESIGN §8：T-A15-01..03 / T-A21-01..02 / T-A22-01..03 / T-S01，共 9 例。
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

    assert (
        manifests[0]["data"]["files"][0]["sha256"]
        == manifests[1]["data"]["files"][0]["sha256"]
    )
    assert manifests[0]["input_fingerprint"] == manifests[1]["input_fingerprint"]


def test_t_a22_02_set_unset_path_still_distinguishes(tmp_path):
    """A-22 护栏：`audit_trace_dir` 未设 vs 已设 → 指纹必异（off/on 语义保持）。"""
    _write_close(tmp_path)
    off = _manifest(tmp_path, cfg=_config_at(tmp_path, audit_trace_dir=None))
    on = _manifest(tmp_path, cfg=_config_at(tmp_path, audit_trace_dir=tmp_path / "audit"))
    assert off["input_fingerprint"] != on["input_fingerprint"]


def test_t_a22_03_absolute_paths_kept_in_manifest(tmp_path):
    """A-22 护栏：落盘 `data.dir` / `config` 仍保留绝对路径。"""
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
```

> 指纹断言一律比较相等/不等，不断言十六进制原值；`tmp_path` 与被测配置同根，避免跨目录噪声。

### 3.4 文档（C4，Step 9 执行）

| 文件 | 改动 |
|---|---|
| `CHANGELOG.md` | 新增一条：manifest schema **1.1**；`input_fingerprint` 纳入 `git.dirty`、路径位置无关、callable 说明符化；`environment` 增 `scipy/sklearn/cvxpy`（行为变更、无数值影响） |
| `docs/DESIGN_backtest_validation.md` §4.4（L368-L393） | 补注：指纹 = `git_commit + git_dirty + data.sha256 + config(fingerprint 模式)`；路径归一 `"<path>"`；`build_manifest` 签名不变 |
| 同文件 §5.2 示例（L442-L456） | `schema_version` → `"1.1"`；`environment` 补三键 |
| 同文件 L458 | 确定性声明改写：「同 commit 且同 dirty 状态、同数据 sha256、同语义配置 → 指纹相同；路径位置不影响；环境版本不入指纹（O-1）」 |
| `docs/PROGRESS.md` | §3.152 追加 Step 5-6 记录；§1.4.1 三行状态推进；Step 10 关闭时翻 done |

---

## 4. 接口签名与回退点

| 接口 | 变化 | 兼容性 | 回退点 |
|---|---|---|---|
| `build_manifest(...)` | **不变** | 公开签名零改动 | 无 |
| `_jsonable(value, *, mode="display")` | 新增仅关键字参数 | 基线 6 处调用（L40/43/46/48/157/167）默认 display 语义不变；落码后 7 处（新增 fingerprint 模式调用） | 恢复旧函数体 |
| `_fingerprint(commit, dirty, data_files, config)` | 新增第 2 形参 | 私有，唯一调用点 L162 同步 | 恢复旧签名 |
| `_environment()` | 键集 5→8 | 私有；消费方无解析 | 删三键 + `_dist_version` |
| `MANIFEST_SCHEMA_VERSION` | `"1.0"`→`"1.1"` | 消费方仅展示（`web/streamlit_app/data.py` L218-224） | 改回 `"1.0"` |
| manifest JSON 键集 | **不变**（仅 environment 内键增 3） | `test_manifest_fields` 顶层键集断言仍成立 | — |

**整体回退**：`git checkout -- core/manifest.py tests/test_manifest.py` + 删除新测试文件即可回到 `27302d5` 行为；无数据/无持久化/无外部状态需要清理。

---

## 5. 实施顺序（S0-S4，TDD 红→绿）

| 步骤 | 动作 | 命令（PowerShell 5，cwd=仓库根） | 预期读数 |
|---|---|---|---|
| **S0** | 前置复核：HEAD/工作树；collect；三依赖版本 | `git rev-parse HEAD`；`git status --short`；`$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -m pytest tests --collect-only -q`；`.venv\Scripts\python.exe -c "import scipy, sklearn, cvxpy; print(scipy.__version__, sklearn.__version__, cvxpy.__version__)"` | `27302d5`；仅 docs 三文件；**1840**；`1.17.1 1.9.0 1.9.1` |
| **S1** | 落 C2（L91 8 键）+ C3（新测试文件 9 例），**不碰 C1** | `.venv\Scripts\python.exe -m pytest tests/test_manifest.py tests/test_a15_a21_a22_manifest_fingerprint.py -q`（`MPLBACKEND=Agg`） | **8 failed / 10 passed**（新文件 7 fail + `test_manifest_fields` 1 fail；T-A22-02/03 两防回归锁通过） |
| **S2** | 落 C1（§3.1 全部子项），运行同一命令 | 同 S1 | 新文件 **9 passed**；`test_manifest.py` **9 passed**（合计 18 passed） |
| **S3** | 格式化 + 门禁全量 | `.venv\Scripts\python.exe -m black core/manifest.py tests/test_manifest.py tests/test_a15_a21_a22_manifest_fingerprint.py`；随后按下表逐项 | 见 §6 |
| **S4** | 落 C4 文档（Step 9 执行）；Step 6 记录回填本文件 §10 | — | — |

**S1 红态核对（逐用例）**：T-A15-01 fail（三态指纹相同）、T-A15-02 fail（`fp_one == fp_two`）、T-A15-03 fail（含地址 → 指纹不同）、T-A21-01 fail（键集不等）、T-A21-02 fail（`core.manifest.importlib` 属性不存在 → AttributeError）、T-A22-01 fail（指纹不同）、T-A22-02 pass、T-A22-03 pass、T-S01 fail（`"1.0"`）。

**S2 绿态边界确认**：T-A15-02 同行双 lambda 在 `src` 文本相同、`co_code` 逐字节相同（仅常量索引同位）下靠 `consts` 区分（Step 4 复审实证 `472993db` vs `be6f0c04`）；若该断言在 S2 意外红，按 §7 F-1 处置。

---

## 6. 预期门禁（Step 6/9 目标值）

| 项 | 目标 | 命令 |
|---|---|---|
| collect | **1849**（1840+9） | `.venv\Scripts\python.exe -m pytest tests --collect-only -q` |
| 全量 | **1848 passed + 1 skipped** | `.venv\Scripts\python.exe -m pytest tests/`（`MPLBACKEND=Agg`，不与 collect 并发） |
| 本批定向 | 18 passed | `pytest tests/test_manifest.py tests/test_a15_a21_a22_manifest_fingerprint.py -q` |
| mypy | **169 files, 0 errors**（tests 不在目标串） | CI 目标串（`tests.yml` L46） |
| black | **360 files unchanged**（+1 新文件） | `black --check .` |
| lint-imports | **3 kept, 0 broken** | `lint-imports` |
| uv lock | exit 0 | `uv lock --check` |
| 数值子集回归 | `-k golden` 25 / `-k a05` 11 / `-k p060b` 38 / HM 8 / `NUMBA_DISABLE_JIT` 80 / P-015 28+1 | 各自不变（manifest 不被数值路径消费） |

---

## 7. 故障处理（若红/绿态不符）

| ID | 症状 | 处置 |
|---|---|---|
| **F-1** | T-A15-02 同行双 lambda 在 S2 仍相同 | 检查 `_stable_const` 是否对 `co_consts` 的 float 常量正常序列化（`_canonical_json` 对 float 输出）；若 `co_consts` 被 `opaque` 吞掉，改为对 `float` 显式分支 |
| **F-2** | T-A21-02 patch 无效（`AttributeError: module 'core.manifest' has no attribute 'importlib'`） | 确认 C1 落的是 `import importlib.metadata`（顶层），不是 `from importlib.metadata import version` |
| **F-3** | `test_git_unavailable_returns_null` 回归（既有用例） | `_git_info` 未被改；若红，检查 monkeypatch 是否误伤 `subprocess.run` 全局 |
| **F-4** | T-A22-02 意外通过但 T-B01（trace_seams L150）红 | 说明路径归一未保持 None/set 区分；检查 `_jsonable` Path 分支是否先判 `None`（`None` 已在首行原样返回） |
| **F-5** | black 计数 ≠ 360 | `git status --short` 核对是否有多余中间文件（探针/备份） |
| **F-6** | 全量出现与 manifest 无关的失败 | 先 `git stash` 复核基线是否本就红；基线 1839+1 已 E1 确认，若复现按「环境/并发」排查（不与 collect 并发） |

---

## 8. 与 DESIGN 风险对照

| DESIGN 风险 | 实施方案中的落点 |
|---|---|
| R-1 指纹全量变更 | C4 CHANGELOG + DESIGN_backtest_validation L458 明示；无 golden |
| R-2 说明符跨版本 | U-1 承接；`src` 哈希优先 |
| R-3 未知标记碰撞 | U-2 / O-3 承接 |
| R-4 环境键集破测试 | C2 计划内更新；S1 记录红态 |
| R-5 元数据异常 | 仅捕获 `PackageNotFoundError` |
| R-6 路径标记语义 | T-A22-01 正向 + T-A22-03 落盘保留 |
| R-7 T-B01 回归 | T-A22-02 单测锁 + 既有 trace_seams L150 |
| R-8 getsource 异常 | `(OSError, TypeError)` 捕获 + `code`/`consts` 兜底 |
| R-9 black 计数 | §6 目标 360 |
| R-10 深嵌套常量 | `_stable_const` 递归有界（CPython 常量结构） |

---

## 9. 未决与派生需求承接

U-1..U-4 / O-1..O-3 与 DESIGN §10 一致，本实施方案不新增未决；F-1..F-6 为实施期故障处置，不进入台账。

---

## 10. Step 6 复审记录（2026-12-08，两轮闭环）

| 轮次 | 复审范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（异构 agent A，独立只读，未参与写作） | C1 落码 vs IMPL §3.1/DESIGN §4 逐段核对；C2/C3 diff 比对；越界扫描（git status 零越界、C4 留 Step 9 确认）；重点挑战 %TEMP% 探针实证——同行双 lambda consts 哈希 `472993db` vs `be6f0c04`（与 Step 4 实证逐字一致）、T-A15-01 三态默认参绑定、T-A15-03 `endswith` 与 pytest 导入模式无关（`__main__` 场景仍成立）、callable 类实例/frozenset 分支与 DESIGN §4.1-4.2 声明一致、`_jsonable` 全仓 8 处引用无漏传 mode | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 2 P3） | **P3-1** PROGRESS §3.152 时点快照滞后 → 本轮 S6-7 回填消除；**P3-2** DESIGN §8 夹具命名与落码不一致 → DESIGN §8 已改「以 IMPL §3.3 落码为准」并更名 |
| 第 2 轮（异构 agent B，独立只读，与第 1 轮互不知晓） | 第 1 轮 2 项落位核验；diff 全量重扫（C1-a..f 一一对应、无静默改动）；语义探针复现（Enum(Path)/dataclass(Path)/Mapping/list 双模式递归、同行双 lambda 三段哈希区分、`_dist_version` 与 metadata 一致、两目录同字节→指纹相同）；消费面零破坏（data.py / engine_v2 L2476-2477 / oos.py / trace.py）；门禁读数复核 | **PASS-WITH-COMMENTS**（0 P1 / **2 P2** / 3 P3） | **P2-1** PROGRESS 4 处历史段状态行被 Step 3-5 的 `replace_all` 误伤（L3742/L3753/L3819/L3869，HEAD 原值 Step 1-2/1-4，出现「Step 1-5 完成——可进 Step 3 DESIGN」自相矛盾）→ **已逐行还原 HEAD 原值**，diff 复核仅剩 §1.4.1 三行计划内变更；**P2-2** P3-1 处置声明落空（§3.152 无 Step 6 记录）→ 本轮回填消除；**P3-1** DESIGN §8 T-A15-02 行残留 `_cb_one`/`_cb_two` 旧名 + `_manifest` 签名简化 → 已落回；**P3-2/P3-3** 测试文件 docstring 微差、`_callable_descriptor` 注记差异 → 记录为可接受微差，不回改代码 |

> **复审合规**：两轮均为独立 agent 只读复审（探针仓库外、用后清理）。P1 清零、P2 全部落回。**流程教训（第 2 轮 P2-1）**：`PROGRESS §1.4.1` 等含历史同构文本的登记文件，状态行更新禁用 `replace_all`，必须用唯一上下文定点编辑。
> **落码最终读数**：红态 8 failed / 10 passed（逐用例符合 §5 预期）→ 绿态 18 passed → collect **1849** / 全量 **1848 passed + 1 skipped**（209.98s，exit 0）/ mypy **169 files 0** / black **360 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0。C4（CHANGELOG / DESIGN_backtest_validation / PROGRESS 收口）按 §5 S4 留待 Step 9。
