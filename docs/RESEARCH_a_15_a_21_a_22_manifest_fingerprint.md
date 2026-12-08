# RESEARCH — A-15 + A-21 + A-22：manifest 指纹稳定化、环境补全与路径归一（Step 1）

> **批次**：A-15 + A-21 + A-22（P3，合批；终审 §6 整改顺序第 6 位，manifest 小批）
> **日期**：2026-12-08
> **状态**：Step 1-2 完成（E3 静态取证 + E2 运行时探针 + 外部 T1 核验 + Step 2 两轮异构复审闭环）；未写任何业务代码、未提交。
> **下游**：[DESIGN](DESIGN_a_15_a_21_a_22_manifest_fingerprint.md)（Step 3-4，已创建）← 本文件
> **基线**：`27302d5`（A-07+A-20 关闭提交，工作树干净）；collect **1840**；mypy **169 files 0**；black **359**；lint-imports **3 kept**；`uv lock --check` exit 0；CI run `47897021854` 五 job 全绿。
> **档案位**：T1（manifest 为审计取证产物，指纹语义属对外可复现契约）。

---

## 0. 结论（先行）

1. **三缺陷均 E2 复现**（§3）：同 commit 下修改已跟踪文件后 `git.dirty=true`，但 `input_fingerprint` 与干净工作树**完全相同**（P1）；环境块键集仅 5 项，缺 `scipy/sklearn/cvxpy`（P2）；同字节数据放在两个目录 → 指纹不等（P3）。
2. **A-15 实为三子项**，且全部 E2 实证：① 不同 callable 折叠为同一 `"<callable>"` → 指纹碰撞（P4 两回调取值 1.0 vs 9.9 指纹相同）；② 未知对象 `repr` 含内存地址 → 指纹不稳定（P5 同一输入两次构建指纹不同）；③ `dirty` 已由 `_git_info` 计算但**从未进入指纹**（dirty 赋值 `manifest.py` L92-93，`build_manifest` L162 只传 `git.get("commit")`）。
3. **A-21 是契约缺口而非可选项**：`pyproject.toml` L30/L33/L38 把 `scipy`/`cvxpy`/`scikit-learn` 声明为**必需依赖**，环境块却只记 numpy/pandas/numba，与环境自证目标不符。
4. **A-22 与 A-15③ 同源**：`_jsonable(cfg)`（L157）把 `data_dir/output_dir/dump_layers_dir/audit_trace_dir/event_log_path/settlement_file` 六个 `Path` 字段原样 `str()` 后整体入哈希（L119-125），位置信息污染语义指纹；`data.dir` 也以绝对路径落盘（L165，落盘保留合理）。
5. **路径归一口径存在唯一真正的设计分叉**：若在指纹中**直接排除**全部路径字段，会连带抹掉 `audit_trace_dir=None vs <tmp>` 的开关差异，导致 [test_p061_trace_seams.py L150](../tests/test_p061_trace_seams.py#L150) 的「开/关指纹必异」护栏失效。建议归一为**「路径存在标记」**（`None` 保持 null，任何具体路径 → 同一稳定标记），既做到跨机器位置无关，又保留 off/on 语义（D1）。
6. **测试面影响面可枚举**：[test_manifest.py L91](../tests/test_manifest.py#L91) 断言环境键集（**必须**随 A-21 更新）；[L139](../tests/test_manifest.py#L139) 断言 config 内 callable 字面量为 `"<callable>"`（D3 若只改指纹侧则**无需改**）；[L132](../tests/test_manifest.py#L132) 键集断言与 dataclass 自适应（不受影响）；[trace_seams L150](../tests/test_p061_trace_seams.py#L150)/[L499](../tests/test_p061_trace_seams.py#L499) 为不等/相等属性断言（方案需保持成立）。全仓无 golden 存值、无固定指纹快照。
7. **消费面窄**：`build_manifest` 唯一生产调用方是 [engine_v2.py L2449-L2479](../core/engine_v2.py#L2449-L2479)；唯一读取方是 [web/streamlit_app/data.py L218-L224](../web/streamlit_app/data.py#L218-L224)，只读 `git.commit` 与 `input_fingerprint` 前缀展示。无外部存储/接口依赖指纹原值。
8. **推荐路线 M-A**（§5）：`_jsonable` 增加 `mode="display"|"fingerprint"`——display 保持 `"<callable>"`（人类可读、测试不变），fingerprint 用 `module.qualname(+源码 hash)` 说明符；路径统一归一为存在标记；`dirty` 入指纹 payload；`environment` 增 `scipy/sklearn/cvxpy`（缺失记 `None`）；`MANIFEST_SCHEMA_VERSION` 1.0 → 1.1。否决 M-B（全排除路径字段，破坏 T-B01 语义）/ M-C（仅补环境块，A-15/A-22 不闭环）。
9. **决策点收敛 D1-D8**（§6），其中 D1（路径归一方式）/ D3（callable 编码位置）/ D5（环境是否入指纹）/ D6（schema 版本）为方案级分叉，Step 3 显式裁决。

---

## 1. 背景与范围

- **来源**：[终审 §2 确认表](REVIEW_framework_audit_final_2026-12-04.md#L45-L59)（A-15/A-21 确认；A-22 终审新增）；A-15 复核扩展见[复核 §3 A-15](REVIEW_framework_audit_recheck_2026-12-04.md#L175-L181)，A-21 见[复核 §3 A-21](REVIEW_framework_audit_recheck_2026-12-04.md#L231-L241)，A-22 见[终审 §4](REVIEW_framework_audit_final_2026-12-04.md#L92-L98)；[PROGRESS §1.4.1](PROGRESS.md#L273-L280) 立项 `A-15 | P3 | —`、`A-21 | P3 | —`、`A-22 | P3 | A-15 / A-21`。
- **合批理由**：三项改动同落 `core/manifest.py`，共用同一指纹 payload 与同一组测试；A-22 台账显式声明依赖 A-15/A-21；终审 §6 第 6 位即「A-15 + A-21 + A-22（manifest 小批）」。
- **A-15 范围**：`input_fingerprint` 对 callable 的区分度、未知对象编码稳定性、`git.dirty` 入指纹。
- **A-21 范围**：`environment` 块补 `scipy`/`sklearn`/`cvxpy` 版本（缺失时 `None` 而非抛错）。
- **A-22 范围**：指纹内路径归一（位置无关）；`data.dir` 与 `config` 块的绝对路径**保留**（本地排查价值，审计建议明确保留）。
- **非目标**：`DataManager.data_fingerprint()`（P-042 矩阵级指纹，[core/data.py](../core/data.py)）不动；universe 数据目录的 `manifest.json`（[core/universe_data.py](../core/universe_data.py#L41-L56)）是另一契约，不动；`run_id`/时间戳语义不动；manifest 写入失败降级策略（`OSError` warning，[engine_v2.py L2476-L2477](../core/engine_v2.py#L2476-L2477)）不动；不引入新第三方依赖（版本读取用标准库 `importlib.metadata`）。
- **证据级别标注**：缺陷事实 = **E3 静态读码**（行号绑定 `27302d5`）+ 本批 **E2 探针**（§3）；外部事实 R1-R4 = **T1 官方一手**（§4，2026-12-08 实抓核验）。

---

## 2. 代码事实（E3，行号基于 HEAD `27302d5`）

### 2.1 A-15 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A15-01** | `_jsonable` 对所有 callable 统一返回 `"<callable>"`，不区分函数/方法/lambda/不同实现 → 两个语义不同的回调配置得到同一 config 块与同一指纹 | [manifest.py L49-L50](../core/manifest.py#L49-L50) |
| **C-A15-02** | 未知类型退化为 `repr(value)`；默认 `object.__repr__` 含内存地址（E2 P5：`<__main__.Unknown object at 0x0000022D...>`），同一逻辑输入两次构建指纹不同 → **不稳定** | [manifest.py L55-L56](../core/manifest.py#L55-L56)、§3 P5 |
| **C-A15-03** | `_git_info` 已计算 `dirty`（`git status --porcelain`，L84-93），但 `build_manifest` 组装 payload 时只取 `git.get("commit")`，`dirty` 不进指纹；`git` 块本身落盘保留 `dirty` | [manifest.py L70-L96](../core/manifest.py#L70-L96)、[L162](../core/manifest.py#L162) |
| **C-A15-04** | 指纹 payload 仅 `{git_commit, data:{name→sha256}, config}`；`config` 为 `_jsonable(cfg)` 全字段结果；不含 `environment`/`caliber`/时间戳/run_id | [manifest.py L119-L125](../core/manifest.py#L119-L125)、[L157-L162](../core/manifest.py#L157-L162) |
| **C-A15-05** | 既有测试不断言具体指纹值，只断言属性：同输入相等（[L117-L126](../tests/test_manifest.py#L117-L126)）、callable 字面量（[L135-L145](../tests/test_manifest.py#L135-L145)）、config 键集 == dataclass 字段（[L129-L132](../tests/test_manifest.py#L129-L132)） | 同左 |

### 2.2 A-21 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A21-01** | `_environment()` 仅返回 `python/platform/numpy/pandas/numba` 五键；numba 为可选导入（`ImportError` → `None`） | [manifest.py L99-L112](../core/manifest.py#L99-L112)；E2 P2 键集 `["numba","numpy","pandas","platform","python"]` |
| **C-A21-02** | `scipy`、`cvxpy`、`scikit-learn` 在 `pyproject.toml` 的 `dependencies`（必需依赖）中，不是 extras → 环境块缺失属契约不完整，而非可选信息 | [pyproject.toml L30](../pyproject.toml#L30)、[L33](../pyproject.toml#L33)、[L38](../pyproject.toml#L38) |
| **C-A21-03** | 环境块**不进入**指纹（C-A15-04），故补键不会改变既有指纹语义；但补键会改变 `environment` 键集 → [test_manifest.py L91](../tests/test_manifest.py#L91) 的精确键集断言必然红，属预期变更 | 同左 |

### 2.3 A-22 相关

| ID | 事实 | 证据 |
|---|---|---|
| **C-A22-01** | `_jsonable` 把 `Path` 原样 `str()`；`BacktestConfig` 含 6 个路径字段：`data_dir`/`output_dir`（非空默认）、`dump_layers_dir`/`audit_trace_dir`/`event_log_path`/`settlement_file`（默认 `None`） | [manifest.py L37-L38](../core/manifest.py#L37-L38)、[config.py L454-L459](../core/config.py#L454-L459)、[L530](../core/config.py#L530) |
| **C-A22-02** | `build_manifest` 用完整 `_jsonable(cfg)` 作为 payload.config（L157），并把 `data.dir` 以绝对路径落盘（L165）；无任何相对化/哈希化/排除逻辑 | [manifest.py L157-L166](../core/manifest.py#L157-L166) |
| **C-A22-03** | 设计文档对指纹的承诺是「同一输入两次运行指纹相同」——本地同输入成立（E2 P1 干净/脏相同反证其严格性不足），跨机器/跨挂载不成立（E2 P3）；DESIGN 未声明路径归一规则 | [DESIGN_backtest_validation.md L458](DESIGN_backtest_validation.md#L458) |
| **C-A22-04** | 测试面中**依赖路径语义存在**的断言：[trace_seams.py L150](../tests/test_p061_trace_seams.py#L150) 要求 `audit_trace_dir=None vs <tmp>` 指纹不等（差异源为 config，不是 data_dir——两 run 的 data 根目录也不同，但该用例不以路径为断言对象）；[trace_e2e.py L114](../tests/test_p061_trace_e2e.py#L114) 断言 `config.audit_trace_dir` 非空（落盘保留绝对路径即可满足） | 同左 |
| **C-A22-05** | 无任何 golden/快照存 `input_fingerprint` 原值；`tests/` 全量 grep 仅上述属性断言 + `test_manifest.py` 键集断言 | `Grep "input_fingerprint" tests/`（2026-12-08，`27302d5`） |
| **C-A22-06** | 消费方唯一读值是展示用途（`git.commit` 截 12 位、`input_fingerprint` 截 19 位 + 省略号），不解析、不比较、不落库 | [web/streamlit_app/data.py L218-L224](../web/streamlit_app/data.py#L218-L224) |
| **C-A22-07** | `MANIFEST_SCHEMA_VERSION = "1.0"`；本次改指纹语义 + 环境键集 → 需版本裁决（D6）。测试只断言 `manifest["schema_version"] == MANIFEST_SCHEMA_VERSION`（常量比较），无固定字符串断言 | [manifest.py L29](../core/manifest.py#L29)、[test_manifest.py L67](../tests/test_manifest.py#L67) |

### 2.4 调用/生产/消费链

| 环节 | 事实 | 证据 |
|---|---|---|
| 生产 | 唯一调用方 `engine_v2._generate_results`：`write_manifest=False` 时整体跳过；`OSError` 仅 warning | [engine_v2.py L2448-L2479](../core/engine_v2.py#L2448-L2479) |
| 生产（禁用） | `core/oos.py` 走 `write_manifest=False`（不产 manifest） | [core/oos.py L106](../core/oos.py#L106) |
| 落盘 | `write_manifest` 写 `manifest.json`（indent=2，UTF-8），可写 0..n 目录 | [manifest.py L177-L187](../core/manifest.py#L177-L187) |
| 其他 | `core/trace.py L575` 仅占位 `{"run_id": None, "input_fingerprint": None}`，不参与指纹构造 | [core/trace.py L575](../core/trace.py#L575) |

---

## 3. E2 探针（2026-12-08，基线 `27302d5`）

探针脚本：`%TEMP%\a15_probe\probe_manifest.py`（仓库外，工作区零污染），`.venv\Scripts\python.exe` + `PYTHONPATH` 运行 **exit 0**。环境：Python 3.12.11 / numpy 2.4.6 / pandas 3.0.3 / numba 0.65.1 / scipy 1.17.1 / sklearn 1.9.0 / cvxpy 1.9.1。

| # | 场景 | 读数 |
|---|---|---|
| **P1** | 临时 git 仓库：干净提交 → 构建 manifest；修改已跟踪文件 `a.py` → 再构建；新增未跟踪文件 `b.py` → 再构建 | `clean_dirty=false`、`dirty_dirty=true`、`untracked_dirty=true`；**clean vs dirty 指纹相同 = true**；**clean vs untracked 指纹相同 = true** → dirty 状态完全不影响指纹 |
| **P2** | `_environment()` 键集与值 | `keys=["numba","numpy","pandas","platform","python"]`；值 `numba=0.65.1`、`numpy=2.4.6`、`pandas=3.0.3`、`python=3.12.11` → **无 scipy/sklearn/cvxpy**，而三者均已安装（见上） |
| **P3** | 同一字节 `close.pkl` 复制到 `loc_a` / `loc_b`；两配置仅路径不同 | data sha256 相同 = true；`config.data_dir` 分别为两绝对路径；`data.dir` 为绝对路径；**指纹相同 = false**（`sha256:a86e…` vs `sha256:9387…`）→ A-22 复现 |
| **P4** | 同目录、仅回调不同：`lambda *a: 1.0` vs `lambda *a: 9.9` | 两侧 config 值均 `"<callable>"`；**指纹相同 = true** → A-15 碰撞复现 |
| **P5** | 同目录、仅未知对象实例不同（`class Unknown` 两实例） | `repr` 分别 `<__main__.Unknown object at 0x0000022DF8E90800>` / `…0x0000022DF87F78F0>`；**指纹相同 = false** → 同一逻辑输入不稳定 |

> **互证**：终审 §3.2 在 `916825a` 上已用 E2 证「两路径不同 → 指纹不等」；本批在 `27302d5` 复核一致，并把 A-15 的三个子项全部运行时化，补足复核报告仅静态读码的缺口。
> **场景选择理由（E2 合规）**：P1 覆盖「已跟踪修改 / 未跟踪新增」两类 dirty 来源；P3 控制数据字节一致，只变路径，排除 sha 差异干扰；P4 控制目录与数据一致，只变回调实现；P5 使用无自定义 `repr` 的类，确保命中 L55-56 回退分支。

---

## 4. 外部事实（T1 官方一手，2026-12-08 实抓核验）

| ID | 来源 | 事实摘要 | 对本批的支持 | 核验方式 |
|---|---|---|---|---|
| **R1** | [MLflow Tracking APIs（官方）](https://www.mlflow.org/docs/latest/ml/tracking/tracking-api) | 自动标签含 `mlflow.source.git.commit`（git 仓库内自动采集）与 `mlflow.source.git.branch`（仅 MLflow Projects）；**无 dirty 标签** | 业界主流实现确实把 commit 作为运行身份，但对「工作树是否脏」覆盖不足 → 支持 A-15③ 的整改方向（补 dirty），同时说明「仅 commit」是常见但不充分的实践 | WebFetch 实抓，抓取片段见 tags 表（L660-665） |
| **R2** | [Azure Machine Learning — Git integration（官方）](https://learn.microsoft.com/en-us/azure/machine-learning/concept-train-model-git-integration?view=azureml-api-2) | 训练作业记录 `azureml.git.commit`（`git rev-parse HEAD`）与 **`azureml.git.dirty`（`git status --porcelain .`，dirty 为 true）** | 直接支持「dirty 状态应作为运行身份的一部分被记录」；本批进一步把 dirty 纳入**指纹**，比肩/强于该实践 | WebFetch 实抓，L160-165 属性表 |
| **R3** | [DVC `.dvc` Files 规范（官方）](https://dvc.org/doc/user-guide/project-structure/dvc-files) | 数据占位文件记录 `md5`（内容哈希）与 `path`（**相对 `wdir`，默认相对 `.dvc` 文件位置**），不记绝对路径 | 支持 A-22：可复现身份应由**内容哈希 + 相对路径**构成，绝对路径不进入可复现标识 | WebFetch 实抓，输出条目 `path`/`md5` 字段说明 |
| **R4** | [Python `importlib.metadata`（官方）](https://docs.python.org/3/library/importlib.metadata.html#distribution-versions) | `importlib.metadata.version(name)` 返回已安装分发版本；标准库提供，无需新增依赖 | 支持 A-21 的实现选型：用 `version("scipy")`/`version("scikit-learn")`/`version("cvxpy")` 读取版本，缺失时 `PackageNotFoundError` → `None` | WebFetch 实抓，Distribution versions 节 |

> **降级说明**：R1 只能证明「commit 被记录、dirty 未被 MLflow 标准标签覆盖」，不能证明 MLflow 内部没有其他 dirty 机制；R2 是 AzureML 特有标签，不代表通用标准。外部事实仅用于佐证方向，最终口径以本仓 DESIGN 裁决为准。未逐字验证「跨机器指纹可比」的行业标准，故该命题只以 R3 的相对路径 + 内容哈希实践作为间接支持（E5 不作为结论）。

---

## 5. 方案候选

### M-A（推荐）：双模式序列化 + 路径存在标记 + dirty 入指纹 + 环境补全

- `_jsonable(value, *, mode: Literal["display", "fingerprint"] = "display")`：
  - **display**（落盘 `manifest.config`）：保持现状 `Path→str`、callable→`"<callable>"`；
  - **fingerprint**：`Path → "<path>"`（`None` 保持 null）；callable → `"<callable:module.qualname#sha256[:8]>（源码可得时）"`，源码不可得时退化为 `"<callable:module.qualname#code:…>"`（基于 `__code__.co_code` 哈希）；未知对象 → `"<unserializable:module.QualName>"`（两个模式共用，消除内存地址）。
- `_fingerprint(git_commit, git_dirty, data_files, config)`：payload 增 `git_dirty`；`config` 用 fingerprint 模式结果；`data` 仍为 `name→sha256`。
- `_environment()`：新增 `scipy`/`sklearn`/`cvxpy`（`importlib.metadata.version` + `try/except PackageNotFoundError` → `None`）。
- `MANIFEST_SCHEMA_VERSION` → `"1.1"`；`data.dir`、`config` 块、`git` 块继续保留绝对路径/原值。
- **优点**：三项缺陷一次闭环；位置无关且保留 off/on 语义（T-B01 L150 仍绿）；`test_manifest_fields` 仅环境键集一处预期更新；`test_callable_serialized` 无需改（display 模式不变）。
- **代价**：`_jsonable` 增一个参数与两处分叉；指纹 payload 结构变化 → 所有历史指纹不可与新指纹横向比较（schema 版本已标记，属可接受断裂）。

### M-B：指纹内整体排除路径字段

- 直接从 payload.config 删除 6 个路径键（或按字段名黑名单置 `"<path>"` 标记 / 或删除）。
- **否决理由**：`audit_trace_dir=None vs <tmp>` 的差异被抹平，[trace_seams.py L150](../tests/test_p061_trace_seams.py#L150) 的「开关必异」护栏失效；且需改既有测试语义，远超 P3 整改边界。

### M-C：仅补环境块（A-21），指纹保持现状

- **否决理由**：A-15/A-22 完全未闭环；终审 §6 已把三项合批，分期无收益。

### M-A 的可选变体（Step 3 可权衡）

| 变体 | 路径归一 | 优点 | 风险 |
|---|---|---|---|
| **M-A1**（建议） | 任意 `Path` → `"<path>"` | 实现最简、位置完全无关、保留 set/unset | 两个不同路径但同内容的配置指纹相同（符合 A-22 意图） |
| **M-A2** | 仓库根内→相对路径，仓库外→绝对路径 | 保留仓内路径可读性 | 仓外路径（pytest tmp、挂载盘）仍跨机器不可比，A-22 未真正闭环 |
| **M-A3** | 路径 → `sha256(路径字符串)[:8]` | 位置敏感但不可逆 | 跨机器仍不等，等同未修 |

---

## 6. 决策点（Step 3 显式裁决）

| ID | 决策 | 选项 | 建议 |
|---|---|---|---|
| **D1** | 指纹内路径归一方式 | M-A1 / M-A2 / M-A3 / M-B 排除 | **M-A1**（`"<path>"` 标记）：位置无关且保留 off/on 语义 |
| **D2** | dirty 入指纹的形式 | ① payload 增 `git_dirty`；② 指纹前缀 `dirty:`；③ 仅 manifest 记录不变 | **①**：结构化、可直接定位差异源；`None`（git 不可用）保持 `None` |
| **D3** | callable 编码落点 | ① 仅指纹侧用说明符，display 保持 `"<callable>"`；② 两侧都改说明符 | **①**：`test_callable_serialized` 不变，落盘可读性不降 |
| **D4** | 未知对象策略 | ① 稳定标记 `<unserializable:module.QualName>`；② 显式抛错 | **①**：manifest 不应让回测失败（现有降级哲学），同时消除地址噪声；碰撞风险在 U-2 记录 |
| **D5** | environment 是否入指纹 | ① 不入（现状）；② 入 | **①**：A-21 只要求记录；入指纹会让「同代码同数据不同库版本」指纹不同，属另一个契约级变更，另立 O 项 |
| **D6** | schema 版本 | ① 1.0→1.1；② 保持 1.0 | **①**：键集与指纹语义均变，1.1 明确断裂 |
| **D7** | callable 源码哈希的取法 | ① `inspect.getsource` + sha256；② `__code__.co_code`（+co_consts）哈希；③ 仅 module+qualname | **①为主 + ②兜底**：既有测试均为文件内定义的 lambda/函数，①可得；REPL/IPython 场景走②；③单独使用区分度不足（两个 lambda qualname 均为 `<lambda>`）。**已知边角（第 2 轮复审）**：同一源码行定义的多个 lambda（如 `f1, f2 = lambda: 1, lambda: 2`）getsource 返回同一行文本 → 说明符碰撞，①需并入 `co_firstlineno`/列偏移或改用 `ast.get_source_segment` 区分（T-A15-02 补同行双 lambda 用例） |
| **D8** | 既有测试更新边界 | 仅改 `test_manifest_fields` 环境键集 + 新增专项用例；其余不动 | 依 C-A22-05，无其他存值断言需要更新 |

---

## 7. 测试候选（Step 5-6 落地）

### 7.1 新增（红 → 绿）

| ID | 断言 | 对应缺陷 | 预期红态（当前代码） |
|---|---|---|---|
| **T-A15-01** | 同 commit、`_git_info` 返回 `dirty=False vs True`（monkeypatch 注入）→ 指纹必异；`dirty=None` 可构造 | A-15③ | 指纹相同 → fail |
| **T-A15-02** | 两个语义不同的模块级函数（或不同 lambda）→ 指纹必异；同函数引用两次 → 相同；**同行双 lambda**（`f1, f2 = lambda: 1, lambda: 2`）→ 指纹必异 | A-15① | 指纹相同 → fail |
| **T-A15-03** | 未知对象两实例 → 指纹相同；config 值不含 `0x` 地址片段 | A-15② | 指纹不同 → fail |
| **T-A21-01** | `environment` 键集含 `scipy/sklearn/cvxpy`；版本字符串与 `importlib.metadata.version` 一致 | A-21 | 缺键 → fail |
| **T-A21-02** | 模拟包缺失（monkeypatch `version` 抛 `PackageNotFoundError`）→ 对应键为 `None`，不抛异常 | A-21 边界 | 键不存在 → fail |
| **T-A22-01** | 同字节数据放两目录、配置仅路径不同 → 指纹相同 | A-22 | 指纹不同 → fail |
| **T-A22-02** | `audit_trace_dir=None vs 某路径` → 指纹必异（替代/加强 trace_seams L150 的语义，单测直接覆盖） | A-22 + D1 | 现状成立（护栏，防回归） |
| **T-A22-03** | `data.dir` 与 `config.data_dir` 仍为绝对路径字符串（落盘不归一） | A-22 边界 | 成立（护栏） |
| **T-S01** | `MANIFEST_SCHEMA_VERSION == "1.1"` | D6 | 现为 1.0 → fail |

### 7.2 既有测试影响

| 用例 | 影响 | 处置 |
|---|---|---|
| [test_manifest_fields L91](../tests/test_manifest.py#L91) | 环境键集 5 → 8 | 更新为 `{python, platform, numpy, pandas, numba, scipy, sklearn, cvxpy}` |
| [test_callable_serialized L139](../tests/test_manifest.py#L139) | display 模式不变 → 仍 `"<callable>"` | 不动（D3①） |
| [test_config_keys_match_dataclass L132](../tests/test_manifest.py#L132) | 键集由 `dataclasses.fields` 自适应 | 不动 |
| [test_fingerprint_stable L124](../tests/test_manifest.py#L124) | 同输入两次相等 | 不动 |
| [trace_seams L150](../tests/test_p061_trace_seams.py#L150) | off/on 指纹必异 | 不动（M-A1 保持 config 差异） |
| [trace_seams L499](../tests/test_p061_trace_seams.py#L499) | 同 cfg 两次相等 | 不动 |
| [trace_e2e L114](../tests/test_p061_trace_e2e.py#L114) | `config.audit_trace_dir` 非空 | 不动 |

---

## 8. 门禁基线（`27302d5`，2026-12-08 实测）

| 项 | 读数 | 命令 |
|---|---|---|
| collect | **1840** | `pytest tests --collect-only -q` |
| 全量 | 1839 passed + 1 skipped（A-07+A-20 收口读数；CI run `47897021854` 全绿） | `pytest tests/` |
| mypy | **169 files, 0 errors** | CI 目标串（[tests.yml L46](../.github/workflows/tests.yml#L46)） |
| black | **359 files unchanged** | `black --check .` |
| lint-imports | **3 kept, 0 broken**（93 files / 196 deps） | `lint-imports` |
| uv lock | **exit 0** | `uv lock --check` |

> 本批不改数值路径、不改 services/live，门禁预期不变；若 `_jsonable` 签名扩展导致类型面变化，mypy 复跑为必经项。

---

## 9. 未决与盲区（U / O）

| ID | 类型 | 内容 | 处置 |
|---|---|---|---|
| **U-1** | 未决 | callable 说明符跨 Python 版本是否稳定（源码哈希稳定，`co_code` 兜底随字节码变化） | 文档声明「说明符在同一 Python 大版本内可比」；跨版本可比性不在本批承诺 |
| **U-2** | 未决 | 未知对象稳定标记会碰撞（不同未知对象 `module.QualName` 相同 → 指纹相同） | 记录为已知限制；若后续出现真实需求，另立「显式失败模式」 |
| **U-3** | 未决 | `dirty=True` 时指纹只能标记「脏」，不能刻画脏内容 | 不在本批范围；可选 O 项（工作树 diff 哈希）留档 |
| **U-4** | 未决 | `git status` 2s 超时（[L87-L92](../core/manifest.py#L87-L92)）在大仓库可能得到 `dirty=None`，与「干净」不可区分 | 现状保留；如需区分需三态（True/False/None）语义文档化，纳入 D2 讨论 |
| **O-1** | 超出范围 | `environment` 入指纹（会让库版本影响指纹） | 另立待办候选，Step 3 若裁决 D5② 再纳入 |
| **O-2** | 超出范围 | manifest 增加 `dirty_files` 明细（哪些文件脏） | 不在 P3 范围，记录备查 |

---

## 10. 两轮异构复审记录（2026-12-08，Step 2 闭环）

| 轮次 | 复审范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（异构 agent A，独立只读，未参与写作） | §2 E3 行号逐条核对（manifest / config / engine_v2 / 测试面 / pyproject / data.py / tests.yml）；§3 探针重放（布尔读数比对，十六进制按 tempfile 预期不比对）；§4 R1-R4 实抓核验；§5/§6 重点挑战 D1（M-A1 保 T-B01 L150 语义）、D3①（test_callable_serialized 无需改）、P5 稳定性结论；§7 红态抽查（test_manifest **9 passed**、trace_seams T-B01/T-B15 **2 passed**）；编号/链接；§8 抽查（collect **1840** / black **359**） | **PASS-WITH-COMMENTS**（0 P1 / **1 P2** / 3 P3） | **P2-1** `BacktestConfig` 路径字段 5→6（`settlement_file` @ [config.py L530](../core/config.py#L530) 漏计）→ §0 结论 4 / §2.3 C-A22-01 / §5 M-B 已补；**P3-1** 终审确认表链接 L45-L58→L45-L59（A-21 行在 L59）；**P3-2** dirty 赋值行号 L91-93→L92-93；**P3-3** §4 R3 删去超出所抓页面证据范围的「dvc.yaml 制品路径相对仓库根」。四项全部落回 |
| 第 2 轮（异构 agent B，独立只读，与第 1 轮互不知晓） | 第 1 轮 4 项落位逐项核验（**4/4 通过**）；全文重扫（行号重扫全对、探针重放一致、venv 版本核验一致、编号/链接无冲突、「五键」残留仅 A-21 语境属正确表述）；M-A1 / D3① / T-A22-02/03 推演复核；门禁抽查（collect **1840** / black **359**） | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 2 P3） | **P3-1** D7① 补记「同一源码行双 lambda → getsource 同文本 → 说明符碰撞」边角（D7 mitigation + T-A15-02 补同行双 lambda 用例，已落）；**P3-2** §5 M-B 黑名单措辞歧义改写（已落）。P1/P2 清零，无未决 |

> 复审合规：两轮均为独立 agent 只读复审（未修改任何文件、未触碰业务代码）；本批工作树仅 `docs/PROGRESS.md`（状态与工作记录）与本文件。两轮异构复审已闭环，可进入 Step 3。
