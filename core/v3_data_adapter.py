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
        raise ValueError(f"adjustment 必须为 'hfq'/'qfq'/'raw'，当前为 {adjustment!r}")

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
        universe = UniverseFilter(dm, UniverseFilterConfig.from_universe_config(cfg.universe))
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
