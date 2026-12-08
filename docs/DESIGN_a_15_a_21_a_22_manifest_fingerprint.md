# DESIGN — A-15 + A-21 + A-22：manifest 指纹稳定化 / 环境补全 / 路径归一（Step 3-4）

> **批次**：A-15 + A-21 + A-22（P3，合批；终审 §6 整改顺序第 6 位，manifest 小批）
> **日期**：2026-12-08
> **上游**：[RESEARCH](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md)（Step 2 两轮异构复审：PASS-WITH-COMMENTS → PASS-WITH-COMMENTS，0 P1 / 0 P2 未决，P3 全部落回）
> **下游**：[IMPL](IMPL_a_15_a_21_a_22_manifest_fingerprint.md)（Step 5-6，已创建）← 本文件
> **基线**：`27302d5`；collect 1840 / 全量 1839+1 / mypy 169·0 / black 359 / lint 3 kept / uv lock exit 0
> **状态**：Step 3-4 完成；未写业务代码、未提交。§11 已回填两轮异构复审记录。

---

## 1. 目标与非目标

### 1.1 目标

1. **A-15③ dirty 入指纹**：`input_fingerprint` 的 payload 增 `git_dirty`（`True/False/None`），同 commit 下工作树变脏必须改变指纹。
2. **A-15① callable 可区分**：进入指纹的 callable 改为稳定说明符（模块 + 限定名 + 源码哈希 + 代码/常量哈希），不同实现不再碰撞；落盘 `config` 仍保持人类可读的 `"<callable>"`。
3. **A-15② 未知对象稳定化**：不可序列化对象改为 `<unserializable:module.QualName>` 稳定标记，指纹中不再出现内存地址。
4. **A-21 环境补全**：`environment` 块增 `scipy` / `sklearn` / `cvxpy` 版本（`importlib.metadata`，缺失记 `None`，不抛异常）。
5. **A-22 路径归一**：指纹内所有 `Path` 值归一为固定标记 `"<path>"`（`None` 保持 `null`），同字节数据在不同目录/机器得到相同指纹；`data.dir`、`config` 块、`git` 块继续落盘绝对路径/原值。
6. **契约标记**：`MANIFEST_SCHEMA_VERSION` 1.0 → 1.1，显式声明指纹语义断裂。
7. **回归保护**：新增 `tests/test_a15_a21_a22_manifest_fingerprint.py` 9 例（TDD 红→绿）；更新 `test_manifest_fields` 环境键集（5→8）。

### 1.2 非目标

- `DataManager.data_fingerprint()`（P-042 矩阵级指纹）不动；universe 数据目录的 `manifest.json`（`core/universe_data.py`）不动。
- `environment` 入指纹（D5，另立 O-1）；`dirty_files` 明细（O-2）；跨 Python 版本的说明符可比性（U-1）；未知对象标记碰撞（U-2）；`dirty=True` 的脏内容刻画（U-3）。
- 不改 `build_manifest` 的公开签名、不改 manifest 顶层键集、不改 `run_id`/时间戳语义、不改 `OSError` 降级策略（`engine_v2` L2476-2477）。
- 不新增第三方依赖（版本读取用标准库 `importlib.metadata`）；不新增模块/文件（除测试文件）。
- 不改 `git status` 超时 2s 行为（U-4）。

---

## 2. 依据与职责边界

| 依据 | 用途 |
|---|---|
| [RESEARCH §2](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md) C-A15-01..05 / C-A21-01..03 / C-A22-01..07 | callable 折叠、未知对象 repr、dirty 未消费、环境五键、六路径字段、测试/消费面 |
| [RESEARCH §3](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md) P1-P5 | E2 读数：dirty 不改指纹、环境缺三键、路径过敏、callable 碰撞、unknown 不稳定 |
| [RESEARCH §4](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md) R1-R4 | MLflow / AzureML dirty、DVC 内容哈希+相对路径、`importlib.metadata` |
| [RESEARCH §5/§6](RESEARCH_a_15_a_21_a_22_manifest_fingerprint.md) M-A/M-A1、D1-D8 | 方案与裁决输入 |
| [终审 §3.2/§4](REVIEW_framework_audit_final_2026-12-04.md#L77-L98) | 指纹路径敏感 E2、A-22 整改建议（相对化或仅数据 sha256） |
| [复核 §3 A-15](REVIEW_framework_audit_recheck_2026-12-04.md#L175-L181)、[§3 A-21](REVIEW_framework_audit_recheck_2026-12-04.md#L231-L241) | 指纹三子项扩展、环境缺优化器依赖 |
| [DESIGN_backtest_validation L368-L458](DESIGN_backtest_validation.md#L368-L458) | 现行 manifest 契约（`schema_version` / 签名 / 确定性声明） |

**职责边界**：只改 `core/manifest.py`；测试改 `tests/test_manifest.py` 一行（L91）+ 新增一个测试文件；
文档三处（CHANGELOG / PROGRESS / DESIGN_backtest_validation §4.4/§5.2）。
**不改** `core/config.py`、`core/engine_v2.py`、`core/data.py`、`core/trace.py`、`web/streamlit_app/**`、`live/**`、`services/**`。

---

## 3. 决策（D1-D8）

| ID | 决策 | 采纳 | 被拒绝替代方案 + 理由 + 代价 |
|---|---|---|---|
| **D1** | 指纹内路径归一 | **M-A1**：`mode="fingerprint"` 下任意 `Path` → `"<path>"`；`None` → `null` | ① **M-A2 仓内相对化/仓外绝对**：pytest tmp 与挂载盘仍在仓外 → 跨机器仍不可比，A-22 未闭环 → 拒绝；② **M-A3 路径 sha256**：位置仍敏感，等同未修 → 拒绝；③ **M-B 整体排除路径键**：`audit_trace_dir=None vs <tmp>` 差异被抹平，[trace_seams.py L150](../tests/test_p061_trace_seams.py#L150) 开关护栏失效 → 拒绝。**采纳代价**=「同数据不同目录」指纹相同（设计意图），须在 DESIGN_backtest_validation 明示 |
| **D2** | dirty 入指纹形式 | **payload 增 `git_dirty`**（顶层结构化字段，与 `git_commit` 并列；`None`=git 不可用） | ① 指纹前缀 `dirty:`：解析成本、与 `sha256:` 前缀风格冲突 → 拒绝；② 把 `dirty` 混入 data/config：语义错位、差异源不可定位 → 拒绝；③ 维持仅 `git` 块记录：A-15③ 未闭环 → 拒绝。**采纳代价**=payload 结构变更（schema 1.1 已声明） |
| **D3** | callable 编码落点 | **仅指纹侧用说明符**；`display` 模式（落盘 `manifest.config`）保持 `"<callable>"` | ① 两侧都改说明符：破坏 `manifest.config` 的人类可读性，且使 [test_callable_serialized L139](../tests/test_manifest.py#L139) 需改（非必要 churn）→ 拒绝；② 维持 `"<callable>"` 两侧一致：A-15① 未闭环 → 拒绝。**采纳代价**=同一 callable 在 `config` 与指纹中的表示不同（文档明示） |
| **D4** | 未知对象策略 | **稳定标记** `<unserializable:{module}.{QualName}>`，两模式共用；保留 `logger.warning` | ① 显式抛错：manifest 写失败会连带回测失败（现有降级哲学为 warning），且未知对象属边界输入 → 拒绝；② 保持 `repr`：地址噪声使指纹不稳定（P5）→ 拒绝；③ 静默 `null`：丢失类型信息、与「字段存在」混淆 → 拒绝。**采纳代价**=不同未知对象可能同标记（碰撞）→ U-2 |
| **D5** | environment 是否入指纹 | **不入**；`environment` 仅落盘 | ① 入指纹：库版本变化会改变指纹，属另一个契约级变更（可复现性 vs 可比较性取舍），超出本批 A-21 范围 → 拒绝并登记 O-1。**采纳代价**=「同代码同数据不同库版本」指纹相同（文档明示） |
| **D6** | schema 版本 | **1.0 → 1.1** | ① 保持 1.0：环境键集与指纹 payload 语义均变，消费方无法识别断裂 → 拒绝。**采纳代价**=历史 manifest 与新 manifest 版本号不同（消费方仅展示，无解析分支） |
| **D7** | callable 说明符构成 | `module.qualname` + `src:{sha8}`（`inspect.getsource` 可得时）+ `code:{sha8}`（`co_code`）+ `consts:{sha8}`（递归规范化 `co_consts`，嵌套 code 用其 `co_code` 哈希） | ① 仅 `module.qualname`：所有 lambda 同为 `<lambda>` → 碰撞 → 拒绝；② 仅源码哈希：同行双 lambda（第 2 轮复审边角）同文本 → 碰撞 → 拒绝；③ 仅 `co_code`：常量不同而字节码相同（`lambda: 1.0` vs `lambda: 9.9`）→ 碰撞 → 拒绝。**采纳代价**=说明符跨 Python 版本不承诺可比（U-1）；对 closure/大常量有 O(常量规模) 哈希成本（可忽略）；残留边界=同行且常量亦相同的双 lambda 三段全同 → 碰撞（行为等价，可接受，见 §4.2） |
| **D8** | 既有测试更新边界 | 仅改 [test_manifest.py L91](../tests/test_manifest.py#L91) 环境键集；其余既有断言不动；新增专项文件 | ① 不动 L91：A-21 落地即红 → 必须更新；② 顺带重构 `test_manifest.py`：超出 P3 边界、增加复审面 → 拒绝。**采纳代价**=1 行既有测试改动（Step 9 明示） |

> **编号映射（对 RESEARCH §6）**：D1-D8 同号同义；RESEARCH D7 的「①为主 + ②兜底」在本设计落为「src + code + consts 三者**同时**纳入」，以解同行双 lambda 与常量差异两类碰撞；U-3（dirty 内容刻画）与 O-1/O-2 原样承接。

---

## 4. 实施细节（`core/manifest.py`）

### 4.1 `_jsonable` 双模式

```python
_FINGERPRINT_PATH_MARKER = "<path>"


def _jsonable(value: Any, *, mode: str = "display") -> Any:
    """把任意配置值转成 JSON 可序列化对象。

    mode="display"：落盘 `manifest.config`——Path 保留字符串、callable 记 `<callable>`；
    mode="fingerprint"：进入 `input_fingerprint`——Path 归一为 `<path>`（保留 set/unset 语义）、
    callable 记稳定说明符（§4.2）。未知对象两模式共用稳定标记（A-15②）。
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

- 递归全部透传 `mode`，保证 dataclass / Mapping / list 内的 `Path`、callable、未知对象一致处理。
- 未知对象标记**两模式共用**：落盘 `config` 也不再出现 `0x…` 地址（P5 的根因同时消除）。
- **不设 frozenset 专分支**（第 1 轮复审）：`frozenset` 不是 `set` 的实例，配置值中的 frozenset 将落「未知对象」稳定标记——与现行代码落 `repr` 分支行为一致，且 `BacktestConfig` 无 set/frozenset 字段（grep 实证），实际影响为零。注意与 §4.2 `_stable_const` 区分：后者处理的是 **code 常量**中的 frozenset（`co_consts` 路径），已规范化。

### 4.2 callable 说明符（A-15①，D7）

```python
def _stable_const(value: Any) -> Any:
    """把 code.co_consts 规范化为可 JSON 化的稳定结构（嵌套 code 用 co_code 哈希）。"""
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

- 三类碰撞的区分：**不同函数** → `qualname`/`src` 不同；**同行双 lambda（常量不同）** → `src` 行文本相同仍由 `consts` 区分；**动态生成（`eval`/REPL）** → `src` 缺失，由 `code`+`consts` 区分。**残留边界（DESIGN 第 2 轮复审实证）**：同行且常量亦相同的双 lambda（如 `f1, f2 = (lambda: 1), (lambda: 1)`）三段全同 → 说明符碰撞；此时两函数行为等价，指纹相同可接受（并入 U-2 语义记录）。
- 无 `__code__` 的可调用对象（如 `functools.partial`、内建函数）只保留 `module.qualname`（U-1 记录边界）。
- 说明符可能含**嵌套尖括号**（第 1 轮复审实测：`<callable:mod.f.<locals>.inner#…>`）；无解析方（web 仅截 `input_fingerprint` 前缀展示），属观感问题，不改。
- `mode="display"` 不受影响：`config` 仍写 `"<callable>"`（D3）。

### 4.3 `environment` 补全（A-21）

```python
def _dist_version(distribution: str) -> str | None:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None
```

```python
def _environment() -> dict[str, Any]:
    ...  # python / platform / numpy / pandas / numba 保持现状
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

- 键名用**导入名**（与现有 `numpy`/`pandas`/`numba` 风格一致）；`sklearn` 对应发行版名 `scikit-learn`。
- 文件头新增 `import importlib.metadata`、`import inspect`、`import types`（均标准库，`hashlib` 已存在）。
- 仅在分发元数据缺失时 `None`；其他异常不吞（保持 fail-loud，边界极窄）。

### 4.4 指纹构造（A-15③ + A-22）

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

```python
# build_manifest 内
git = _git_info(root)
config = _jsonable(cfg)                          # display：落盘，保留绝对路径
fingerprint_config = _jsonable(cfg, mode="fingerprint")  # Path→"<path>"，callable→说明符
...
"input_fingerprint": _fingerprint(
    git.get("commit"), git.get("dirty"), files, fingerprint_config
),
```

- `data.dir`（L165）与 `config` 块、`git` 块**落盘不变**（绝对路径/原值保留，供本地排查）。
- `MANIFEST_SCHEMA_VERSION = "1.1"`（L29）。
- `_fingerprint` 为私有函数，无外部调用方（RESEARCH C-A22-05），形参扩展零兼容成本。

### 4.5 契约文档同步（Step 9 执行）

- [DESIGN_backtest_validation.md §4.4](DESIGN_backtest_validation.md#L368-L393)：`build_manifest` 签名不变；补注 `_fingerprint` 现覆盖 `git_commit + git_dirty + data.sha256 + config(fingerprint 模式)`，路径归一为 `"<path>"`。
- §5.2 示例（L442-L456）：`schema_version` → `"1.1"`；`environment` 补三键。
- L458 确定性声明改写为：「同一 commit **且同 dirty 状态**、同数据 sha256、同语义配置 → 指纹相同；路径位置不影响指纹；环境版本不入指纹（O-1）」。
- CHANGELOG 一条（manifest schema 1.1 + 指纹语义变化，行为变更、无数值影响）；PROGRESS §3.152 + §1.4.1。

---

## 5. 接口与契约

| 契约 | 内容 |
|---|---|
| `build_manifest(cfg, *, data_dir, data_files, caliber, started_at, finished_at, outputs=None, benchmark=None, repo_root=None)` | **签名不变**；输出键集不变；`schema_version` 值变 `"1.1"` |
| `input_fingerprint` | `"sha256:" + sha256(canonical_json({git_commit, git_dirty, data:{name→sha256}, config}))`；`canonical_json` = `sort_keys=True, ensure_ascii=False, separators=(",",":")` 不变 |
| 指纹内 `config` | `_jsonable(cfg, mode="fingerprint")`：`Path → "<path>"`，`None → null`，callable → 说明符，未知对象 → 稳定标记 |
| `manifest.config` | `_jsonable(cfg)`（display）：`Path → str`（绝对/原样）、callable → `"<callable>"`，未知对象 → 稳定标记 |
| `caliber`（基线 L167 `_jsonable(caliber)`） | **保持 display 默认，不改调用**（第 2 轮复审更正证据：caliber 含 `price_modes: PriceModeConfig` 纯 Literal 字段 dataclass，叶值仅 str/None → display/fingerprint 输出一致，不改调用正确）；IMPL 不得顺手改指纹模式 |
| `manifest.environment` | 8 键：`python/platform/numpy/pandas/numba/scipy/sklearn/cvxpy`；后三者缺失为 `None` |
| `manifest.git` | `{"commit": str|null, "dirty": bool|null}` 不变（dirty 现同时进指纹） |
| `manifest.data` | `{"dir": 绝对路径, "files": [{name, exists, sha256, bytes}]}` 不变 |
| `_jsonable(value, *, mode="display")` | 私有；新增仅关键字 `mode`；既有调用（L157）语义不变 |
| `_fingerprint(commit, dirty, data_files, config)` | 私有；新增 `dirty` 形参；唯一调用点 L162 同步 |
| `_environment()` | 私有；键集 5 → 8 |
| 既有消费方 | `web/streamlit_app/data.py` L218-224（只读 `git.commit` / `input_fingerprint` 前缀）零改动；`core/trace.py` L575 占位不受影响 |

---

## 6. 数据流

```
engine_v2._generate_results（write_manifest=True）
  ├─ build_manifest(cfg, data_dir, data_files, ...)
  │    ├─ files = [{name, exists, sha256, bytes}]           # 不变
  │    ├─ git = _git_info(root)                             # commit + dirty
  │    ├─ config_display      = _jsonable(cfg)              # 落盘（绝对路径）
  │    ├─ config_fingerprint  = _jsonable(cfg, "fingerprint")  # "<path>" + callable 说明符
  │    ├─ input_fingerprint   = sha256(canonical_json(
  │    │        {git_commit, git_dirty, data:{name→sha256}, config_fingerprint}))
  │    └─ manifest = {schema_version:"1.1", git, config:config_display,
  │                   data:{dir, files}, environment(8 键), caliber, timestamps, outputs}
  └─ write_manifest(manifest, [output_dir, dump_layers_dir?])
       └─ manifest.json（indent=2）

消费：web/streamlit_app/data.py → git.commit / input_fingerprint 前缀（零改动）
```

---

## 7. 风险与缓解

| ID | 风险 | 概率 | 缓解 |
|---|---|---|---|
| R-1 | 全部历史指纹与新指纹不可横向比较 | 确定 | 属预期断裂：`schema_version` 1.1 + CHANGELOG 明示；仓内无 golden/快照存值（RESEARCH C-A22-05） |
| R-2 | callable 说明符跨 Python 版本变化（`co_code`/`consts`） | 中 | 文档声明「同一 Python 大版本内可比」（U-1）；`src` 哈希在源码可得时跨版本稳定 |
| R-3 | 未知对象标记碰撞（不同对象同 `module.QualName`） | 低 | U-2 记录；仅影响指纹区分度，不影响 manifest 结构 |
| R-4 | 环境键集变化使 `test_manifest_fields` 红 | 确定 | D8 计划内更新（L91）；TDD S1 记录红态 |
| R-5 | `importlib.metadata.version` 在损坏环境抛其他异常 | 低 | 只捕获 `PackageNotFoundError`（标准语义）；其他异常 fail-loud，边界极窄 |
| R-6 | 路径标记使「同数据不同目录」指纹相同，被误读为「配置相同」 | 中 | 设计意图（A-22）；`manifest.config` 保留绝对路径，排查不受影响；DESIGN_backtest_validation 明示 |
| R-7 | T-B01「off/on 指纹必异」护栏回归 | 低 | `audit_trace_dir=None → null` vs `"<path>"` 仍异；T-A22-02 单测直锁 + 既有 trace_seams L150 保留 |
| R-8 | `inspect.getsource` 在打包/冻结环境抛非预期异常 | 低 | 捕获 `(OSError, TypeError)`；失败即退化为 `code`+`consts` |
| R-9 | 新增测试文件触发 black 计数变化 | 确定 | 预期 black 359→360；mypy 目标不含 tests → 169 不变；Step 9 实测入档 |
| R-10 | `_stable_const` 递归遇超深嵌套 code 常量 | 极低 | code 常量嵌套深度受 CPython 限制，递归规模有界；无用户可控无限结构 |

---

## 8. 测试设计（`tests/test_a15_a21_a22_manifest_fingerprint.py`，9 例）

**夹具（本地 helper，复用 `test_manifest.py` 形态；命名以 [IMPL §3.3](IMPL_a_15_a_21_a_22_manifest_fingerprint.md) 落码为准——第 1 轮落码复审 P3-2）**：

- `_config_at(data_dir, **overrides)`：`BacktestConfig(data_dir=data_dir, output_dir=data_dir/"out", factor_files=["factor_value.pkl"], optimizer=..., rebalance=..., initial_capital=1_000_000.0, **overrides)`；回调用例用模块级 `_callback_one`/`_callback_two`（DESIGN 草案期曾名 `_config`/`_cb_one`，落码统一为现名）。
- `_manifest(data_dir, cfg=None, data_files=("close.pkl",), **overrides)`：调 `build_manifest`（`caliber={"ruleset_version":"test"}`、固定 `started_at/finished_at`；落码签名以 IMPL §3.3 为准）。
- `_write_close(dir_path, payload=b"probe-bytes")`：写同字节 `close.pkl`。
- 指纹断言一律**比较相等/不等**，不断言十六进制原值（跨运行稳定）。

| ID | 用例 | 断言 | S1 红态（当前代码） |
|---|---|---|---|
| **T-A15-01** | dirty 入指纹：`monkeypatch.setattr("core.manifest._git_info", lambda root: {"commit":"abc123","dirty":False})`，再分别注入 `dirty=True`、`dirty=None` | `dirty=False` vs `True` 指纹**必异**；`dirty=None` 可构建且指纹与 `False` 不同；`manifest["git"]["dirty"]` 与注入值一致 | 三指纹相同 → fail |
| **T-A15-02** | callable 区分：① 两个模块级函数 `_callback_one`/`_callback_two`（返回 1.0 / 9.9）；② 同函数引用两次；③ 运行时写入临时模块文件 `L1 = lambda *a: 1.0; L2 = lambda *a: 9.9`（同一行）后 `spec_from_file_location` 导入 | ① 指纹必异；② 指纹相同；③ 同行双 lambda 指纹**必异**；`manifest["config"]["execution_price_custom_callback"] == "<callable>"`（display 不破） | ①③ 指纹相同 → fail；② 通过 |
| **T-A15-03** | 未知对象稳定：`class _UnknownValue: pass`，两次构建各传一个新实例 | 两指纹**相同**；`config` 值 `startswith("<unserializable:")`；`json.dumps(manifest)` 成功且不含 `"0x"` | 指纹不同 → fail |
| **T-A21-01** | 环境键集与版本：`_environment()` / manifest | 键集 == `{python, platform, numpy, pandas, numba, scipy, sklearn, cvxpy}`；`scipy` == `importlib.metadata.version("scipy")`；`sklearn` == `version("scikit-learn")`；`cvxpy` == `version("cvxpy")` | 键缺失 → `KeyError`/`AssertionError` → fail |
| **T-A21-02** | 包缺失边界：`monkeypatch.setattr("core.manifest.importlib.metadata.version", _raise_pkg_not_found)` | `_environment()` 不抛异常；`scipy/sklearn/cvxpy` 均为 `None`；`numpy` 等仍为字符串 | monkeypatch 目标 `core.manifest.importlib` 属性在当前代码不存在 → 测试体内 AttributeError → fail（第 2 轮复审备注：S1 计数不变，落码后 patch 链有效） |
| **T-A22-01** | 路径无关：同字节 `close.pkl` 写入 `loc_a`/`loc_b`，两配置仅路径不同 | 两指纹**相同**；两 `data.files[0].sha256` 相同 | 指纹不同 → fail |
| **T-A22-02** | set/unset 语义保持：`audit_trace_dir=None` vs `tmp_path/"audit"` | 指纹**必异**（护栏：D1 不抹平开关差异） | 通过（防回归锁） |
| **T-A22-03** | 落盘保留绝对路径：`data.dir` 与 `config.data_dir` | `manifest["data"]["dir"] == str(tmp_path)`；`manifest["config"]["data_dir"] == str(tmp_path)`；`manifest["config"]["output_dir"] == str(tmp_path/"out")` | 通过（防回归锁） |
| **T-S01** | schema 版本：`manifest["schema_version"]` | 等于 `MANIFEST_SCHEMA_VERSION` 且 == `"1.1"` | 现为 `"1.0"` → fail |

**既有测试更新（D8）**：[test_manifest.py L91](../tests/test_manifest.py#L91) 环境键集 `{python, platform, numpy, pandas, numba}` → 增 `{scipy, sklearn, cvxpy}`。

**红→绿设计（Step 9 TDD）**：

- **S1 红（仅测试）**：更新 L91 + 落新测试文件 → 预期 **8 failed / 10 passed**——新文件 **7 failed**（T-A15-01/02/03、T-A21-01/02、T-A22-01、T-S01）+ `test_manifest_fields` **1 failed**；T-A22-02/03 两个防回归锁通过，T-A15-02 为单用例（其「同函数引用两次」子断言通过但整体仍因①③失败）。
- **S2 绿（`core/manifest.py` 落 §4.1-§4.4）**：新文件 **9 passed**、`test_manifest.py` **9 passed**。
- **S3 全量门禁**：collect `1840 + 9 = 1849`；全量 `1839 + 9 = 1848 passed + 1 skipped`；mypy **169 files 0**（`tests/` 不在 CI 目标串）；black **359 → 360**（新测试文件）；lint-imports **3 kept**；`uv lock --check` exit 0；`-k golden` 25 / `-k a05` 11 / `-k p060b` 38 / HM 8 / `NUMBA_DISABLE_JIT` 80 / P-015 28+1 全部不变（manifest 不被任何数值路径消费）。

> 覆盖说明：`_stable_const` 的 `opaque`/`frozenset` 分支无专测（仅由 T-A15-02③ 的常量路径间接覆盖），登记为无专测分支；`dirty=None` 仅 T-A15-01 断言可构建，`git` 不可用主路径由既有 `test_git_unavailable_returns_null` 覆盖。

---

## 9. ADR-0010 三问

1. **放哪层？** Layer-1（`core/manifest.py` 核心工具，纯序列化改造）；无新模块、无新依赖、无新 I/O 路径（`_git_info` 既有 subprocess 不变）。
2. **激活条件？** 仅当 `write_manifest=True`（默认）且 `engine_v2._generate_results` 执行；每条 run 一次 `_jsonable` 两遍 + `_environment` 一次 + sha256。无后台线程、无网络、无持久化新增。
3. **未激活副作用 = 0？** `write_manifest=False` 时 `build_manifest` 不被调用，零开销；回测数值路径不读取 manifest（RESEARCH C-A22-06），golden/快照零影响。

---

## 10. 未决与观察承接

| ID | 事项 | 本批处置 |
|---|---|---|
| U-1 | 说明符跨 Python 版本稳定性 | 不承诺；`src` 哈希跨版本稳定，`code`/`consts` 随字节码/常量表示变化，文档声明「同大版本内可比」 |
| U-2 | 未知对象标记碰撞 | 接受；仅影响指纹区分度，CHANGELOG/DESIGN 明示 |
| U-3 | `dirty=True` 无法刻画脏内容 | 不实现；仅标记布尔；O-2 候选（工作树 diff 哈希） |
| U-4 | `git status` 2s 超时 → `dirty=None` 与「干净」不可区分 | 保持现状；三态语义在契约文档注明 |
| O-1 | `environment` 入指纹 | 不实现（D5）；登记观察，若后续要求「库版本影响指纹」另批裁决 |
| O-2 | `dirty_files` 明细（哪些文件脏） | 不实现；登记备查 |
| O-3 | `_stable_const` 对 `opaque` 常量仅记类型名 | 不实现更深编码；碰撞风险并入 U-2（**O-3 为设计阶段新增，源于 D7**——RESEARCH §9 仅 O-1/O-2） |

---

## 11. Step 4 复审记录（2026-12-08，两轮闭环）

| 轮次 | 复审范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（异构 agent A，独立只读，未参与写作） | §3 裁决 vs RESEARCH §6 同号同义；§4.1-§4.4 对照现行 manifest.py 逐段核（%TEMP% 探针实证：同行双 lambda 三段哈希闭环、嵌套 code 常量 JSON 化跨进程一致、frozenset(str) 规范化救回 hash 随机化、getsource 异常面、patch 点有效性）；§8 红态算术（8 failed / 10 passed 成立、collect 1849 / black 360）；§5 vs §1.2（_jsonable 全仓 6 处调用点 grep）；D1/T-B01、D3 无漏改点、D7 非过度设计、R-6 正交；U/O 承接；链接完整性 | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3） | **P3-1** §4.1 补「frozenset 配置值落未知对象标记」说明（与 §4.2 code 常量 frozenset 区分），已落；**P3-2** §5 补「caliber（L167）保持 display 不改」契约行，已落；**P3-3** §4.2 补「说明符含嵌套尖括号，无解析方不改」，已落 |
| 第 2 轮（异构 agent B，独立只读，与第 1 轮互不知晓） | 第 1 轮 3 项落位逐项核验（**3/3 通过**，未引入新矛盾）；全文重扫（§4 vs 现行代码行号全对、§3 映射自洽、U/O 全承接）；§8 算术复算（test_manifest.py 实读 9 例、collect **1840 实测**）；monkeypatch 点有效性复核；挑战项 D1（off/on 必异保持、L499 相等保持）/ D3（无漏改点）/ D7（三段必要性实证：同行双 lambda co_code 逐字节相同仅 consts 可区分）/ R-6（data 相对名→sha256 与路径归一正交）；引用完整性 | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 3 P3） | **P3-1** §5 caliber 证据失实更正（含 `price_modes: PriceModeConfig` 纯 Literal dataclass，结论不变），已落；**P3-2** §4.2「闭包」措辞弱化 + 残留边界补记（同行且常量亦同的双 lambda 三段全同 → 碰撞，行为等价可接受），已落；**P3-3** §4.5 锚点 L444→L442，已落；备注：T-A21-02 红态失败原因更正（monkeypatch 目标属性不存在 AttributeError，S1 计数不变），已落 |

> 复审合规：两轮均为独立 agent 只读复审（探针脚本仓库外、用后清理）；本批工作树仅 docs 三文件。P1/P2 清零、全部 P3 落回，Step 4 闭环，可进入 Step 5（IMPL）。
