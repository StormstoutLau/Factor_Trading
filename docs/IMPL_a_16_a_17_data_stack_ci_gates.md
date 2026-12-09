# IMPL — A-16 + A-17：数据栈收敛 / CI 门禁补齐（Step 5）

> **批次**：A-16 + A-17（P3×2 合批；「P3 数据与门禁组」）
> **日期**：2026-12-09
> **上游**：[RESEARCH](RESEARCH_a_16_a_17_data_stack_ci_gates.md)（Step 2 复审 PASS）/ [DESIGN](DESIGN_a_16_a_17_data_stack_ci_gates.md)（Step 3-4 完成；Step 4 复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/4 P3 全落回，见 DESIGN §9）
> **下游**：[CHECKLIST](CHECKLIST_a_16_a_17_data_stack_ci_gates.md)（Step 7 已创建：80 验收项 / **13 登记**（Step 9 增补 O-A17-5）/ 6 占位 = **99 条**；创建时 DoR 9/9 + U 裁决 4 已验收；本文件 C1-C9 / S0-S4 / T-R / G1-G8 为输入）。
> **基线**：`7f41c81`；collect **1892** / 全量 **1891 passed + 1 skipped** / mypy **169 files 0** / black **363**（锁版本 26.5.1 与本地 26.10.1 同值）/ lint-imports **3 kept** / `uv lock --check` exit 0 / 覆盖率 TOTAL **90.34%**。
> **状态**：**Step 5-6 完成**（实施复审 **PASS-WITH-COMMENTS** 0 P1/0 P2/3 P3 全落回——运行时原型五场景实证通过（hfq 0.0 / raw -0.5 / 掩码语义 / 缺失安全 / pickle 兼容），见 §11）；**Step 9 落码完成**（S1 红 **18 failed / 0 passed** → S2 绿 **18 passed**；回归 119 / 25 / 8 / 33+1；S4 门禁 **G1-G8 全达标**，含 G8 coverage **90.33% ≥ 85**；O-A17-5 已登记）；**Step 10 审查验收 + 批次关闭**（门禁独立重跑 G1-G8 同值；RULE-5 **PASS-WITH-COMMENTS** 0 P1/0 P2/4 P3 全落回；ADD 四阶段 PASS；feat `b62eac9` 推送，CI run `48300359670` **六 job 全绿**；验收定稿 86/86，见 CHECKLIST §10/§11）。

---

## 1. 改动清单（C1-C9）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/v3_data_adapter.py` | **新建**：`build_v3_loader(dm, cfg, *, adjustment="hfq", factor=None, factor_name="factor", masks=True, include_open=False)` + provenance 写入 | 新增（110 行） |
| **C2** | `core/data_v3.py` | 模块常量 `DEFAULT_DATA_PROVENANCE`；`__init__` 增 `self.data_provenance`；`save` 增键；`load` `.get` 兼容 | 修改（+12/−0） |
| **C3** | `core/engine_v3_vector.py` | `V3_LIMITATION_SCHEMA_VERSION` **1.4→1.5**；limitations 增 `data_provenance`；docstring L74 同步 | 修改（+3/−2） |
| **C4** | `docs/BACKTEST_ENGINE_UPGRADE_PLAN.md` | L41「复权处理 ✅」→ 调用方责任 + A-16 回链 | 修改（1 行） |
| **C5** | `tests/test_a16_a17_data_stack_ci_gates.py` | **新建 18 例**（T-A16-01..12 / T-A17-01..06） | 新增（333 行） |
| **C6** | 5 个 A-01 测试文件 | `LIMITATION_KEYS` +`data_provenance`（5 行）；schema 1.4→1.5（5 行）；`test_a01c` L371 `16→17`（1 行） | 修改（11 行） |
| **C7** | `.github/workflows/tests.yml` | 新增 `quality` job；test/arch 切 `uv sync --frozen --extra dev --extra services` + `uv run`；移除 pip cache | 修改（+45/−18） |
| **C8** | `CHANGELOG.md` | Step 9/10 一条 | 修改 |
| **C9** | `docs/PROGRESS.md` | §1.4.1 两行 + §3.156 Step 5-10 台账 | 修改 |

> 零新增依赖；零 golden 重录；不改 `core/config.py` / `core/data.py` / `filter/` / `services/` / `live/` / `pyproject.toml` / `uv.lock`。
>
> **行数口径（Step 10 RULE-5 P3-1 订正）**：上表行数为 `git diff --numstat 7f41c81` 实测（C1/C5 为新文件总行数）；原预估（+96/+13−2/+4−2/+330/+37−20）已按实测订正。
>
> **源码归一化（Step 10 RULE-5 P3-2）**：§3 各代码块为落码前源文本；实际落码经 `black`（line-length=100）归一化（折行/空行/注释微调），语义逐字一致，以仓内落码文件为准。

---

## 2. 技术栈与版本核验

| 项 | 版本 / 事实 | 核验方式 |
|---|---|---|
| Python | CI matrix 3.11/3.12；本地 3.12.11 | tests.yml L16；`python -V` |
| black | 锁 **26.5.1**（uv.lock L221）/ 本地 26.10.1；两者 `--check .` 均 **363 unchanged** | Step 4 隔离复跑 `uv tool run --from black==26.5.1` |
| pytest-cov | **7.1.0**；支持 `--cov/--cov-report/--cov-fail-under` | 探针 P-A17；RESEARCH S2 |
| uv | CI **0.11.14**；`sync --frozen/--extra` 可用，`--dry-run` exit 0 | tests.yml L54/L86；Step 4 复跑 |
| pandas | **3.0.x（锁 3.0.3，本地同）**；reindex/fillna/astype 已在 3.0.3 原型实测无碍（Step 6 P3-1 订正，原记 2.x 失真） | uv.lock L1965；`importlib.metadata` |
| UniverseFilter API | `UniverseFilter(dm, UniverseFilterConfig)`；`buyable/sellable` property；`build_masks()` | `filter/universe_filter_clean.py` L96/L620/L627 |
| DataManager API | `get_adj_price(kind, adj)` 支持 raw/hfq/qfq；`trade_dates/stock_codes` | `core/data.py` L104-120/L501-548 |
| import-linter | C2 `forbidden_modules` 仅 live/services/strategies（不含 filter）；C1 layers 不含 filter | `pyproject.toml` L112-136 |
| 新增模块可入包 | `core*` 在 `[tool.setuptools.packages.find].include` | `pyproject.toml` L90-102 |

**文件结构（新增/修改后）**：

```
core/
├── v3_data_adapter.py        # C1（新增）
├── data_v3.py                # C2
└── engine_v3_vector.py       # C3
.github/workflows/tests.yml   # C7
tests/
├── test_a16_a17_data_stack_ci_gates.py  # C5（新增）
├── test_a01a_v3_direction_semantics.py  # C6
├── test_a01b_v3_execution_semantics.py  # C6
├── test_a01b2_v3_cash_lot_cost.py       # C6
├── test_a01b3_v3_execution_price.py     # C6
└── test_a01c_v3_price_validity.py       # C6
docs/BACKTEST_ENGINE_UPGRADE_PLAN.md     # C4
```

---

## 3. 文件级完整落码

### 3.1 C1 `core/v3_data_adapter.py`（新建，全文）

```python
"""V3 数据适配器（A-16）：复用 V2 数据语义组装 DataLoaderV3。

- 价格：``DataManager.get_adj_price``（raw/hfq/qfq），与 V2 收益口径同源；
- 掩码：``UniverseFilter`` 的 buyable/sellable（停牌/涨跌停/ST/行业排除）；
- 因子：调用方显式传入，适配器不重跑 FactorPipeline（避免隐式二次预处理）。

设计依据：DESIGN D-A16-1..6；V3 数值内核零改动。
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from core.config import BacktestConfig
from core.data import DataManager
from core.data_v3 import DataLoaderV3
from filter.universe_filter_clean import UniverseFilter, UniverseFilterConfig

Adjustment = Literal["hfq", "qfq", "raw"]

_ALLOWED_ADJUSTMENTS: tuple[str, ...] = ("hfq", "qfq", "raw")


def _validate_factor(factor: pd.DataFrame, close: pd.DataFrame) -> None:
    """因子矩阵必须与 close 同索引/同列（形状校验交给 DataLoaderV3）。"""
    if not isinstance(factor, pd.DataFrame):
        raise ValueError(f"factor 必须是 pandas.DataFrame，当前为 {type(factor).__name__}")
    if not factor.index.equals(close.index):
        raise ValueError("factor 的 index 与 close 不一致")
    if not factor.columns.equals(close.columns):
        raise ValueError("factor 的 columns 与 close 不一致")


def build_v3_loader(
    dm: DataManager,
    cfg: BacktestConfig,
    *,
    adjustment: Adjustment = "hfq",
    factor: pd.DataFrame | None = None,
    factor_name: str = "factor",
    masks: bool = True,
    include_open: bool = False,
) -> DataLoaderV3:
    """从 V2 语义源组装 V3 数据加载器（A-16）。

    Args:
        dm: 已装配的 DataManager（经 DataProvider 读取）。
        cfg: 回测配置（使用 universe 过滤配置）。
        adjustment: 价格口径；默认 hfq（与 V2 收益默认一致）。
        factor: 已处理因子矩阵；None 时沿用 V3 动量回退。
        factor_name: 因子字典键名。
        masks: True 时从 UniverseFilter 构建 buyable/sellable。
        include_open: True 时额外装载 open（execution_price="open" 需要）。

    Raises:
        ValueError: adjustment 非法 / factor 未对齐 / include_open 但 open 缺失。
    """
    if adjustment not in _ALLOWED_ADJUSTMENTS:
        raise ValueError(
            f"adjustment 必须为 'hfq'/'qfq'/'raw'，当前为 {adjustment!r}"
        )

    close = dm.get_adj_price("close", adjustment)

    open_frame: pd.DataFrame | None = None
    if include_open:
        try:
            open_frame = dm.get_adj_price("open", adjustment)
        except FileNotFoundError as exc:
            raise ValueError(
                "include_open=True 但 open 价格文件缺失；"
                "请提供 open.pkl 或设置 include_open=False"
            ) from exc

    factor_dict: dict[str, pd.DataFrame] | None = None
    if factor is not None:
        _validate_factor(factor, close)
        factor_dict = {factor_name: factor}

    buyable: pd.DataFrame | None = None
    sellable: pd.DataFrame | None = None
    masks_source = "caller"
    if masks:
        universe = UniverseFilter(
            dm, UniverseFilterConfig.from_universe_config(cfg.universe)
        )
        universe.build_masks()
        buyable = (
            universe.buyable.reindex(index=close.index, columns=close.columns)
            .fillna(False)
            .astype(bool)
        )
        sellable = (
            universe.sellable.reindex(index=close.index, columns=close.columns)
            .fillna(False)
            .astype(bool)
        )
        masks_source = "data_manager"

    loader = DataLoaderV3.from_pandas_dataframes(
        close=close,
        open=open_frame,
        factor_dict=factor_dict,
        buyable=buyable,
        sellable=sellable,
    )
    loader.data_provenance = {
        "price_adjustment": adjustment,
        "masks_source": masks_source,
        "industry_cap": "unsupported",
    }
    return loader
```

### 3.2 C2 `core/data_v3.py`（4 处 hunk）

```python
# ── hunk 1：模块常量（logger 之后、_validate_frames 之前）
DEFAULT_DATA_PROVENANCE: dict[str, str] = {
    "price_adjustment": "caller",
    "masks_source": "caller",
    "industry_cap": "unsupported",
}
```

```python
# ── hunk 2：__init__（self._asset_info 之后）
        # A-16：数据来源披露（adapter 会覆盖）；默认调用方自备
        self.data_provenance: dict[str, str] = dict(DEFAULT_DATA_PROVENANCE)
```

```python
# ── hunk 3：save()（save_dict 增第 6 键）
        save_dict = {
            "price_data": self.price_data,
            "factor_data": self.factor_data,
            "mask_data": self.mask_data,
            "dates": self.dates,
            "stocks": self.stocks,
            "data_provenance": self.data_provenance,
        }
```

```python
# ── hunk 4：load()（stocks 之后 + 默认兼容）
        dl.stocks = save_dict["stocks"]
        dl.data_provenance = dict(
            save_dict.get("data_provenance", DEFAULT_DATA_PROVENANCE)
        )
```

### 3.3 C3 `core/engine_v3_vector.py`（3 处 hunk）

```python
# ── hunk 1：L74 docstring
    - limitations schema 1.5 新增 data_provenance（1.4 新增 price_guard）；无效 close 的估值仍由调用方负责。
```

```python
# ── hunk 2：L111 常量
V3_LIMITATION_SCHEMA_VERSION: str = "1.5"
```

```python
# ── hunk 3：limitations dict（masks_applied 之后）
            "masks_applied": {
                "buyable": "buyable" in dl.mask_data,
                "sellable": "sellable" in dl.mask_data,
                "policy": self._mask_policy,
            },
            "data_provenance": dict(dl.data_provenance),
```

### 3.4 C4 `docs/BACKTEST_ENGINE_UPGRADE_PLAN.md` L41

```markdown
| **复权处理** | ⚠️ 调用方提供复权价（A-16 适配器可复用 V2 `DataManager.get_adj_price`） | ✅ | ✅ | P0 |
```

### 3.5 C5 `tests/test_a16_a17_data_stack_ci_gates.py`（新建，18 例全文）

```python
"""A-16 + A-17：V3 数据适配器 / CI 门禁（18 例，TDD 红→绿）。

对应 [IMPL §3](../docs/IMPL_a_16_a_17_data_stack_ci_gates.md)：T-A16-01..12、T-A17-01..06。

> **已知噪声（Step 6 P3-3）**：`UniverseFilterConfig.from_universe_config` 会传入 4 个弃用阈值字段，`build_masks()` 每次调用发 1 条 `DeprecationWarning`（P-012 D3 预期行为）；pytest 未启用 `-W error`，仅入 warnings summary，不影响通过。原型已实测确认。
"""

from __future__ import annotations

import os
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from core.config import BacktestConfig, UniverseConfig
from core.data import DataManager
from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"

DATES = pd.date_range("2024-01-02", periods=4, freq="B")
CODES = ["AAA", "BBB"]


def _frame(values, columns=CODES, dates=DATES) -> pd.DataFrame:
    return pd.DataFrame(np.asarray(values, dtype=np.float64), index=dates, columns=columns)


def _write_data_dir(
    tmp_path: Path,
    *,
    close: pd.DataFrame,
    adj: pd.DataFrame,
    suspend: pd.DataFrame | None = None,
    st: pd.DataFrame | None = None,
    industry: pd.DataFrame | None = None,
    open_frame: pd.DataFrame | None = None,
) -> Path:
    d = tmp_path / "data"
    d.mkdir()
    close.to_pickle(d / "close.pkl")
    adj.to_pickle(d / "stock_adj.pkl")
    if suspend is not None:
        suspend.to_pickle(d / "suspend.pkl")
    if st is not None:
        st.to_pickle(d / "st.pkl")
    if industry is not None:
        industry.to_pickle(d / "industry.pkl")
    if open_frame is not None:
        open_frame.to_pickle(d / "open.pkl")
    return d


def _adapter():
    """S1 红态：模块不存在 → 每例 ModuleNotFoundError（懒导入）。"""
    from core.v3_data_adapter import build_v3_loader

    return build_v3_loader


def _run(loader: DataLoaderV3, cfg: dict | None = None) -> dict:
    config = {
        "initial_capital": 10_000.0,
        "rebalance_freq": 1,
        "top_n": 1,
        "signal_lag": 1,
        "cost_rate": 0.0,
    }
    if cfg:
        config.update(cfg)
    engine = VectorBacktestEngine(config)
    engine.setup(loader)
    return engine.run()


# ---------------- A-16：适配器语义 ----------------

def test_ta16_01_adapter_hfq_removes_split_gap(tmp_path):
    close = _frame([[10.0], [10.0], [5.0], [5.0]], columns=["AAA"])
    adj = _frame([[1.0], [1.0], [2.0], [2.0]], columns=["AAA"])
    factor = _frame([[1.0], [1.0], [1.0], [1.0]], columns=["AAA"])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    result = _run(loader)
    assert abs(result["total_return"]) < 1e-9


def test_ta16_02_adapter_raw_keeps_split_gap(tmp_path):
    close = _frame([[10.0], [10.0], [5.0], [5.0]], columns=["AAA"])
    adj = _frame([[1.0], [1.0], [2.0], [2.0]], columns=["AAA"])
    factor = _frame([[1.0], [1.0], [1.0], [1.0]], columns=["AAA"])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, adjustment="raw", factor=factor)
    result = _run(loader)
    assert result["total_return"] == pytest.approx(-0.5, abs=1e-9)


def test_ta16_03_suspend_mask_excludes_stock(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    suspend = _frame([[1.0, 0.0]] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj, suspend=suspend)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert not loader.mask_data["buyable"][:, 0].any()
    assert loader.mask_data["buyable"][:, 1].all()


def test_ta16_04_st_mask_and_provenance(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    st = _frame([[1.0, 0.0]] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj, st=st)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert not loader.mask_data["buyable"][:, 0].any()
    assert loader.data_provenance["masks_source"] == "data_manager"


def test_ta16_05_industry_exclusion_mask(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    industry = pd.DataFrame(
        [["X", "Y"]] * 4, index=DATES, columns=CODES
    )
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj, industry=industry)
    cfg = BacktestConfig(
        data_dir=d,
        universe=UniverseConfig(exclude_industries=True, excluded_industries=["X"]),
    )
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert not loader.mask_data["buyable"][:, 0].any()
    assert loader.mask_data["buyable"][:, 1].all()


def test_ta16_06_missing_aux_defaults_are_safe(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    assert loader.mask_data["buyable"].all()
    assert loader.data_provenance["masks_source"] == "data_manager"


def test_ta16_07_misaligned_factor_fails_fast(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4, columns=["BBB", "AAA"])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    with pytest.raises(ValueError, match="factor 的 columns 与 close 不一致"):
        _adapter()(DataManager(cfg), cfg, factor=factor)


def test_ta16_08_factor_passthrough(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[0.1, 0.2], [0.3, 0.4], [0.5, 0.6], [0.7, 0.8]])
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    np.testing.assert_allclose(loader.factor_data["factor"], factor.to_numpy())


def test_ta16_09_default_entry_provenance_unchanged(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    loader = DataLoaderV3.from_pandas_dataframes(close=close, factor_dict={"factor": factor})
    assert loader.data_provenance == {
        "price_adjustment": "caller",
        "masks_source": "caller",
        "industry_cap": "unsupported",
    }
    result = _run(loader, {"mask_policy": "allow_missing"})
    assert result["limitations"]["data_provenance"] == loader.data_provenance


def test_ta16_10_pickle_backward_compatible(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    loader = DataLoaderV3.from_pandas_dataframes(close=close, factor_dict={"factor": factor})
    loader.data_provenance = {
        "price_adjustment": "hfq",
        "masks_source": "data_manager",
        "industry_cap": "unsupported",
    }
    path = tmp_path / "loader.pkl"
    loader.save(path)
    loaded = DataLoaderV3.load(path)
    assert loaded.data_provenance == loader.data_provenance

    legacy = {
        "price_data": loader.price_data,
        "factor_data": loader.factor_data,
        "mask_data": loader.mask_data,
        "dates": loader.dates,
        "stocks": loader.stocks,
    }
    legacy_path = tmp_path / "legacy.pkl"
    with open(legacy_path, "wb") as f:
        pickle.dump(legacy, f)
    legacy_loaded = DataLoaderV3.load(legacy_path)
    assert legacy_loaded.data_provenance == {
        "price_adjustment": "caller",
        "masks_source": "caller",
        "industry_cap": "unsupported",
    }


def test_ta16_11_limitations_provenance_contract(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    factor = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    loader = _adapter()(DataManager(cfg), cfg, factor=factor)
    result = _run(loader)
    limitations = result["limitations"]
    assert limitations["schema_version"] == "1.5"
    assert limitations["data_provenance"] == {
        "price_adjustment": "hfq",
        "masks_source": "data_manager",
        "industry_cap": "unsupported",
    }
    assert set(limitations) == {
        "schema_version",
        "purpose",
        "unsupported_features",
        "selection_rule",
        "tie_break",
        "execution_timing",
        "execution_price",
        "signal_timing",
        "signal_lag",
        "cost_model",
        "cost_components",
        "lot_rounding",
        "lot_size",
        "cash_guard",
        "masks_applied",
        "price_guard",
        "data_provenance",
    }


def test_ta16_12_invalid_adjustment_fails_fast(tmp_path):
    close = _frame([[10.0] * 2] * 4)
    adj = _frame([[1.0] * 2] * 4)
    d = _write_data_dir(tmp_path, close=close, adj=adj)
    cfg = BacktestConfig(data_dir=d)
    for bad in ("adj", "", None):
        with pytest.raises(ValueError, match="adjustment"):
            _adapter()(DataManager(cfg), cfg, adjustment=bad)  # type: ignore[arg-type]


# ---------------- A-17：CI 门禁契约 ----------------

def _workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_ta17_01_workflow_has_black_gate():
    assert "black --check ." in _workflow()


def test_ta17_02_workflow_has_coverage_flags():
    text = _workflow()
    assert "--cov-fail-under=85" in text
    for source in ("--cov=core", "--cov=live", "--cov=services", "--cov=strategies"):
        assert source in text


def test_ta17_03_uv_sync_locked_and_critical_jobs_preserved():
    text = _workflow()
    assert text.count("uv sync --frozen --extra dev --extra services") >= 2
    assert "uv lock --check" in text
    assert "install-check:" in text


def test_ta17_04_quality_single_version():
    text = _workflow()
    assert "quality:" in text
    assert text.count("--cov-fail-under") == 1
    quality = text.split("\n  quality:", 1)[1].split("\n  lock-check:", 1)[0]
    assert "matrix:" not in quality


def test_ta17_05_black_gate_passes():
    assert "black --check ." in _workflow()
    proc = subprocess.run(
        [sys.executable, "-m", "black", "--check", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_ta17_06_coverage_gate_executable(tmp_path):
    assert "--cov-fail-under=85" in _workflow()
    env = {**os.environ, "COVERAGE_FILE": str(tmp_path / ".coverage")}
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/test_a14_a18_a19_config_namespace.py",
            "-q",
            "--cov=services",
            "--cov-fail-under=1",
            "-p",
            "no:cacheprovider",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stdout[-2000:]
```

### 3.6 C6 既有测试适配（11 行）

| 文件 | 位置 | 改动 |
|---|---|---|
| `tests/test_a01a_v3_direction_semantics.py` | L35 键集尾部 | `+ "data_provenance",` |
| 同上 | L158 | `"1.4"` → `"1.5"` |
| `tests/test_a01b_v3_execution_semantics.py` | L40 键集尾部 | `+ "data_provenance",` |
| 同上 | L207 | `"1.4"` → `"1.5"` |
| `tests/test_a01b2_v3_cash_lot_cost.py` | L50 键集尾部 | `+ "data_provenance",` |
| 同上 | L297 | `"1.4"` → `"1.5"` |
| `tests/test_a01b3_v3_execution_price.py` | L63 键集尾部 | `+ "data_provenance",` |
| 同上 | L264 | `"1.4"` → `"1.5"` |
| `tests/test_a01c_v3_price_validity.py` | L48 键集尾部 | `+ "data_provenance",` |
| 同上 | L266 | `"1.4"` → `"1.5"` |
| 同上 | L371 | `== 16` → `== 17` |

> 断言强度不变：仍逐键集合 + 精确版本号；不删任何既有键。

### 3.7 C7 `.github/workflows/tests.yml`（3 处 hunk）

**hunk 1：test job（L18-46 替换）**

```yaml
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Set up uv
        uses: astral-sh/setup-uv@v10.3.3
        with:
          version: "0.11.14"

      - name: Install dependencies (locked)
        run: uv sync --frozen --extra dev --extra services

      - name: Prepare test fixture
        run: uv run python scripts/prepare_test_fixture.py

      - name: Run tests
        run: uv run python -m pytest tests/ --tb=short -q

      - name: Type check (mypy)
        run: uv run python -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services
```

**hunk 2：新增 `quality` job（插在 test job 之后、lock-check 之前）**

```yaml
  quality:
    runs-on: ubuntu-latest
    env:
      MPLBACKEND: Agg
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Set up uv
        uses: astral-sh/setup-uv@v10.3.3
        with:
          version: "0.11.14"

      - name: Install dependencies (locked)
        run: uv sync --frozen --extra dev --extra services

      - name: Format check (black)
        run: uv run black --check .

      - name: Prepare test fixture
        run: uv run python scripts/prepare_test_fixture.py

      - name: Coverage gate
        run: uv run python -m pytest tests/ --tb=short -q --cov=core --cov=live --cov=services --cov=strategies --cov-report=term-missing --cov-fail-under=85 --deselect tests/test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent
```

> **Step 9 G8 实测追加（O-A17-5）**：`test_p061_trace_e2e.py::test_t_d04_trace_overhead_below_ten_percent` 是「trace 开销 <10%」计时 micro-benchmark，coverage 插桩对 trace 路径额外拖慢（实测 +15.3%）→ coverage 门禁 deselect 该用例；普通 test matrix 仍运行，性能守护不丢。

**hunk 3：arch-check 安装与执行（L61-77 替换）**

```yaml
  arch-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Set up uv
        uses: astral-sh/setup-uv@v10.3.3
        with:
          version: "0.11.14"

      - name: Install dependencies (locked)
        run: uv sync --frozen --extra dev --extra services

      - name: Dependency direction contracts
        run: uv run lint-imports
```

> `lock-check` 与 `install-check` 逐字保留。删除原 `Cache pip` 步骤（L26-32）。

### 3.8 C8/C9 文档（Step 9/10 时点）

- CHANGELOG：A-16（适配器 + schema 1.5 + `data_provenance` + 默认 hfq / raw 可选 / 行业上限仍 unsupported）+ A-17（quality job / 阈值 85 / uv sync --frozen / lock-check·install-check 保留）+ 门禁读数 + CHECKLIST 链接。
- PROGRESS：§1.4.1 两行 + §3.156 Step 5-10 记录 + 批次关闭。

---

## 4. 接口与回退点

| ID | 接口 / 改动 | 回退点 |
|---|---|---|
| **I-1** | `build_v3_loader(...)`（C1） | R-I1 删除模块即可；V3 默认路径零影响 |
| **I-2** | `DataLoaderV3.data_provenance` / save/load 键（C2） | R-I2 删除属性与 save 键、load `.get` 回退；旧 pickle 兼容 |
| **I-3** | limitations `data_provenance` + schema 1.5（C3） | R-I3 常量回 1.4、删键、回退 C6 11 行 |
| **I-4** | `BACKTEST_ENGINE_UPGRADE_PLAN` L41（C4） | R-I4 恢复原文 ✅ |
| **I-5** | workflow quality job + uv sync（C7） | R-I5 回退 `.github/workflows/tests.yml` 到 `7f41c81` 版本 |
| **I-6** | C6 契约锁适配 | R-I6 回退 5 文件 11 行（与 I-3 同步） |

**签名清单（Step 6 逐项核验）**：

```python
build_v3_loader(dm: DataManager, cfg: BacktestConfig, *, adjustment: Adjustment = "hfq",
                factor: pd.DataFrame | None = None, factor_name: str = "factor",
                masks: bool = True, include_open: bool = False) -> DataLoaderV3
DataLoaderV3.data_provenance: dict[str, str]
DataLoaderV3.save(path: Path) -> None      # 增 data_provenance 键
DataLoaderV3.load(path: Path) -> DataLoaderV3  # .get 兼容
VectorBacktestEngine._generate_results() -> dict[str, Any]  # limitations 增键
```

---

## 5. 执行序 S0-S4 与 S1 红态预测

| 步骤 | 动作 | 预期读数 |
|---|---|---|
| **S0** | 基线：`pytest --collect-only -q` | **1892 collected** |
| **S1** | 仅落 C5（新测试）；C1-C7 未落 | **18 failed / 0 passed**（逐例红因见下表） |
| **S2** | 落 C1/C2/C3（适配器 + provenance + limitations）→ 再落 C6（既有锁）→ 最后 C7（workflow） | **18 passed**；A-01 5 文件全绿 |
| **S3** | 回归：V3 五个 A-01 文件 + `test_p2_v3_alignment` + golden + a05 + p060b + p055 + a02 | 全绿；golden **25 零重录** |
| **S4** | 门禁 G1-G8 + 全量 | 见 §7 |

**S1 逐例红因预测**：

| 用例 | 红因 |
|---|---|
| T-A16-01..08、T-A16-12 | `ModuleNotFoundError: No module named 'core.v3_data_adapter'`（懒导入） |
| T-A16-09 | `AttributeError: 'DataLoaderV3' object has no attribute 'data_provenance'` |
| T-A16-10 | `save` 不写 provenance → `loaded.data_provenance` AttributeError |
| T-A16-11 | `ModuleNotFoundError`（懒导入 `_adapter()`）；schema 1.5 断言仅在 S2 落 C1 后成为首败（Step 6 P3-2 订正） |
| T-A17-01..04 | workflow 无 black/coverage/uv sync → AssertionError |
| T-A17-05 | 先断言 workflow 含 black → AssertionError（未执行 black 子进程） |
| T-A17-06 | 先断言 workflow 含 `--cov-fail-under=85` → AssertionError |

---

## 6. 故障处置（F-*）

| ID | 症状 | 处置 |
|---|---|---|
| F-1 | 适配器 import 循环/层级失败 | 将 `filter.*` 导入下移为函数内局部导入（`core.factory` 已有 module-level 先例，优先 module-level） |
| F-2 | 掩码形状/索引与 close 不一致 | `reindex(index=close.index, columns=close.columns).fillna(False)` 后再交给 `_validate_frames`；对照 T-A16-03..06 |
| F-3 | `build_masks` 因缺 open/aux 抛错 | 复核 `universe_filter_clean.py` L208-218 try/except；如仍有穿透，在适配器调用前显式检查并在错误中提示缺文件 |
| F-4 | schema 1.5 导致 5 个 A-01 红 | 按 C6 表格逐行更新（11 行）；`test_a01c` L371 16→17 |
| F-5 | black 锁版本与本地不一致 | 以 `uv tool run --from black==26.5.1 black --check .` 为准；两版本 Step 4 实证同值 |
| F-6 | 本地 `uv run`  prune `.venv` 的 web extra | **本地验证禁用 `uv run`**；用 `.venv\Scripts\python.exe` 直跑或 `uv tool run` 隔离 |
| F-7 | workflow YAML 语法错误 | Step 9 用 `python -c "import yaml,sys;yaml.safe_load(open(...))"` 校验（PyYAML 存在时）；否则 CI 首跑观察 |
| F-8 | T-A17-06 嵌套 pytest 写 `.coverage` 到仓库 | 已设 `COVERAGE_FILE=tmp_path/.coverage` + `-p no:cacheprovider` |

---

## 7. 回归与门禁

**T-R 回归**

| ID | 范围 | 预期 |
|---|---|---|
| T-R1 | `test_a01a/a01b/a01b2/a01b3/a01c` + `test_p2_v3_alignment.py` | **119 全绿**（基线 9/12/37/28/22/11 = 119 collected，Step 7/8 实测；含 C6 适配） |
| T-R2 | `-k golden` | **25 passed**（零重录） |
| T-R3 | `tests/test_a05_service_config_wiring.py`（文件口径；`-k a05` 选择器为 11 collected） | **8 passed** |
| T-R4 | `test_p060b_trading_worker`（5）+ `test_p060b_bus_protocol`（7）+ `test_p055_runtime`（8）+ `test_a02_thread_resilience`（14） | **33 passed + 1 skipped**（34 collected；skip = p055_runtime L211 需 `P054_TEST_REDIS_URL`） |
| T-R5 | 全量 | 1909 passed + 1 skipped |

**G 门禁**

| ID | 命令 | 目标 |
|---|---|---|
| G1 | `pytest --collect-only -q` | **1910** |
| G2 | `pytest tests/test_a16_a17_data_stack_ci_gates.py -q` | **18 passed** |
| G3 | 全量 `pytest tests/` | **1909 passed + 1 skipped** |
| G4 | mypy CI 目标串 | **170 files 0** |
| G5 | `uv tool run --from black==26.5.1 black --check .` | **365 unchanged** |
| G6 | `lint-imports` | **3 kept, 0 broken** |
| G7 | `uv lock --check` | exit 0 |
| G8 | `pytest … --cov=core --cov=live --cov=services --cov=strategies --cov-fail-under=85` | exit 0（≥85%） |

---

## 8. 未决与承接

- **U-A16-1/2、U-A17-1/2** 已由 DESIGN D-A16-2/D-A16-5/D-A17-2/D-A17-4 定案。
- **O-A16-1..4 / O-A17-1..4** 随批登记（DESIGN §8）。
- **O-A17-3**：quality job 首跑后回读实测覆盖率，逐步上调阈值（85 → 实测下限侧）。
- **O-A17-4**：不上传 coverage artifact（可选后续）。

---

## 9. 低效排除（非空，契约）

| 排除项 | 理由 |
|---|---|
| 适配器内重跑 `FactorPipeline` | 二次预处理会静默改因子语义 + O(N) 复制；因子由调用方显式传入（D-A16-4） |
| 逐股票循环构建掩码 | `UniverseFilter` 已向量化；逐股会慢 2-3 个数量级 |
| V3 内复制涨跌停/ST/行业规则 | 双实现维护成本高且易漂移；复用 V2 单一语义源（D-A16-1） |
| test job matrix 双跑 coverage | 重复 7-9 分钟且引入 3.11/3.12 噪声（D-A17-1） |
| 上传 coverage artifact | 非审计必需；term 报告进日志已可审计（D-A17-3） |
| 新增 `[tool.coverage]` 配置块 | CI 命令单一来源，避免 pytest-cov 配置读取路径歧义（D-A17-5） |
| 本地用 `uv run` 验证 | 会 prune 本地 `.venv` 的 web extra；用 `.venv` 直跑或 `uv tool run`（F-6） |
| 重录 golden | 默认路径零行为变更（INV-A16-1/5） |

---

## 10. 外部复用声明

- **仓内复用**：`DataManager` / `UniverseFilter` / `PklDataProvider` / `DataLoaderV3` / `VectorBacktestEngine`——均为本仓既有组件，非外部代码复制。
- **外部工具复用**：`black`（26.x）、`pytest-cov`（7.x）、`uv`（0.11.14）、`lint-imports`（2.x）——全部为 `dev` extra / CI 既有工具，**零新增依赖**；本批仅调用其 CLI。
- **外部文档**：RESEARCH S1-S3（black / pytest-cov / uv 官方文档）仅作为命令语义依据，**未复制任何第三方源码**；S4（Qlib 文档）仅用于数据层语义旁证。
- **许可证影响**：零新增依赖、零源码复制 → 无新增许可证义务。

---

## 11. Step 6 实施复审（2026-12-09，独立 agent 只读）

- [x] **S6-1** 判定 **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / **3 P3**）→ 全落回 → 放行 Step 7。五主线读数：
  - **A 版本核验表 9/9 ✓**：black 锁 26.5.1（uv.lock L220-221）+ 本地 26.10.1，两版本 `--check .` 均 **363 unchanged**；pytest-cov **7.1.0**（uv.lock L2445）；uv 0.11.14（tests.yml L54/L86-88）；import-linter **2.17**；Python 3.11/3.12 + 本地 3.12.11；UniverseFilter/DataManager/importlinter 契约/packages.find 全 ✓。
  - **B 签名可实现性 ✅（8 项 API 逐字比对）**：`DataManager(cfg)` / `get_adj_price(kind, adj)` 位置参数 + open 在 `_PRICE_KINDS`（data.py L28）/ `BacktestConfig(data_dir=)` + `adj_factor_file` 默认 stock_adj.pkl（config.py L454/L470）/ `UniverseConfig` L234-235 / `from_universe_config` L61-90 / `UniverseFilter(dm,cfg)` L96 / buyable·sellable L620/L627 / `from_pandas_dataframes` 关键字 L98-108——适配器全文在真实 API 上实跑通过。
  - **C 运行时原型五场景实测（放行核心证据，`%TEMP%\a16_a17_step6\probe.py`）**：hfq 拆股 **total_return = 0.0** / raw **-0.5** / suspend=1 → buyable[:,0] 全 False·[:,1] 全 True / 行业 X 排除同形 / 辅助全缺**不抛错**且掩码全 True + `masks_source="data_manager"` / legacy 5 键 pickle load 回退默认 provenance ✓ 往返一致 ✓ / C3 插入点实测正确（masks_applied idx14 / price_guard idx15 相邻）/ **C5 ast.parse OK**。
  - **D 无虚构抽查 25/25 hit**（uv.lock L221、data.py L28/L104-120/L242/L480-499/L501-548、config.py L234-235/L454/L470/L485、data_v3 L79-83/L98-108/L245-260/L272-284、engine L74/L111/L49-50/L858-862、tests.yml L16/L26-32/L34-37/L43/L46/L54/L71-74/L77/L86、pyproject 4 处、C6 全 11 行、factory.py L31 先例）——**0 miss**。
  - **E S1 红态 18/18 成立**：懒导入保证收集不炸；T-A16-01..08/12 = ModuleNotFoundError、09/10 = AttributeError（与预测一致）；T-A17-05/06 确认先断言失败、不真跑 black/pytest 子进程。
- **兼容性**：core→filter 有 factory.py L31 module-level 先例且 C2 forbidden 不含 filter；`uv sync --frozen --dry-run` **exit 0** 且输出证实会 prune 本地 web extra（佐证 F-6）；workflow 三 hunk 与现状衔接吻合；低效排除 8 行非空；§10 零新增依赖与 uv.lock dev 组一致；机械判据自洽（C5=331 行 vs +330 ✓、C7 净 +37 ✓、C1 块 114 行 vs +96，偏差 19% 容差内）。
- **发现与落回**：**P3-1** §2 pandas「2.x」失真 → 实际锁 **3.0.3**（原型已在 3.0.3 实测无碍），已订正；**P3-2** §5 S1 表 T-A16-11 首败点误述（实为懒导入 ModuleNotFoundError）→ 已订正；**P3-3** `from_universe_config` 传 4 个弃用阈值字段 → `build_masks` 每次 1 条 DeprecationWarning（不致败，仅噪声）→ §3.5 补「已知噪声」备注。
