"""
数据层 V3 - Qlib 风格向量化数据加载器
为高性能向量回测提供 NumPy 数组存储
"""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Any, Optional, Dict, List

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# A-16：数据来源默认披露（适配器会覆盖）；默认调用方自备
DEFAULT_DATA_PROVENANCE: dict[str, str] = {
    "price_adjustment": "caller",
    "masks_source": "caller",
    "industry_cap": "unsupported",
}


def _validate_frames(
    close: pd.DataFrame,
    open: Optional[pd.DataFrame],
    high: Optional[pd.DataFrame],
    low: Optional[pd.DataFrame],
    volume: Optional[pd.DataFrame],
    factor_dict: Optional[Dict[str, pd.DataFrame]],
    buyable: Optional[pd.DataFrame],
    sellable: Optional[pd.DataFrame],
) -> None:
    """A-01c：矩阵形状/索引/列/数值 dtype 契约（构造入口单一校验）。"""
    if not isinstance(close, pd.DataFrame):
        raise ValueError(f"close 必须是 pandas.DataFrame，当前为 {type(close).__name__}")
    if close.empty:
        raise ValueError("close 不能为空（至少 1 行 × 1 列）")
    if not np.issubdtype(close.values.dtype, np.number):
        raise ValueError(f"close 必须为数值 dtype，当前为 {close.values.dtype}")

    def _check(name: str, frame: Optional[pd.DataFrame], *, numeric: bool) -> None:
        if frame is None:
            return
        if not isinstance(frame, pd.DataFrame):
            raise ValueError(f"{name} 必须是 pandas.DataFrame，当前为 {type(frame).__name__}")
        if not frame.index.equals(close.index):
            raise ValueError(f"{name} 的 index 与 close 不一致")
        if not frame.columns.equals(close.columns):
            raise ValueError(f"{name} 的 columns 与 close 不一致")
        if numeric and not np.issubdtype(frame.values.dtype, np.number):
            raise ValueError(f"{name} 必须为数值 dtype，当前为 {frame.values.dtype}")

    _check("open", open, numeric=True)
    _check("high", high, numeric=True)
    _check("low", low, numeric=True)
    _check("volume", volume, numeric=True)
    _check("buyable", buyable, numeric=False)
    _check("sellable", sellable, numeric=False)
    if factor_dict:
        for name, frame in factor_dict.items():
            _check(f"factor_dict[{name!r}]", frame, numeric=True)


class DataLoaderV3:
    """Qlib 风格向量化数据加载器

    设计目标：
        1. 预加载所有必要数据到内存中
        2. 统一对齐到同一交易日历
        3. NumPy 数组化存储，避免 pandas 开销
        4. 日期位置映射 {date_str: idx}
        5. 向后兼容 DataManager 接口
    """

    def __init__(self, data_dir: Optional[Path] = None):
        """初始化数据加载器

        Args:
            data_dir: 数据目录（可选，用于文件加载）
        """
        self.data_dir = data_dir

        # 核心数据结构 - NumPy 数组 (n_dates, n_stocks)
        self.price_data: Dict[str, np.ndarray] = {}  # 'open' / 'close' / 'high' / 'low' / 'volume'
        self.factor_data: Dict[str, np.ndarray] = {}  # 因子数据
        self.mask_data: Dict[str, np.ndarray] = {}  # 可交易掩码

        # 元数据
        self.dates: Optional[np.ndarray] = None  # shape (n_dates,) - datetime64 或字符串
        self.stocks: Optional[np.ndarray] = None  # shape (n_stocks,)
        self.date_map: Dict[str, int] = {}  # 日期名 -> 索引
        self.stock_map: Dict[str, int] = {}  # 股票名 -> 索引
        self.n_dates: int = 0
        self.n_stocks: int = 0

        # 资产信息 (P3.2)
        self._asset_info: dict = {}

        # A-16：数据来源披露（adapter 会覆盖）；默认调用方自备
        self.data_provenance: dict[str, str] = dict(DEFAULT_DATA_PROVENANCE)

        logger.info("DataLoaderV3 初始化完成")

    @classmethod
    def from_pandas_dataframes(
        cls,
        close: pd.DataFrame,
        open: Optional[pd.DataFrame] = None,
        high: Optional[pd.DataFrame] = None,
        low: Optional[pd.DataFrame] = None,
        volume: Optional[pd.DataFrame] = None,
        factor_dict: Optional[Dict[str, pd.DataFrame]] = None,
        buyable: Optional[pd.DataFrame] = None,
        sellable: Optional[pd.DataFrame] = None,
    ) -> "DataLoaderV3":
        """从 pandas DataFrame 构造

        Args:
            close: 收盘价 DataFrame (dates x stocks)
            open: 开盘价
            high: 最高价
            low: 最低价
            volume: 成交量
            factor_dict: 因子字典 {factor_name: factor_df}
            buyable: 可买入掩码
            sellable: 可卖出掩码

        Returns:
            DataLoaderV3 实例
        """
        dl = cls()
        dl._load_from_pandas(close, open, high, low, volume, factor_dict, buyable, sellable)
        return dl

    def _load_from_pandas(
        self,
        close: pd.DataFrame,
        open: Optional[pd.DataFrame],
        high: Optional[pd.DataFrame],
        low: Optional[pd.DataFrame],
        volume: Optional[pd.DataFrame],
        factor_dict: Optional[Dict[str, pd.DataFrame]],
        buyable: Optional[pd.DataFrame],
        sellable: Optional[pd.DataFrame],
    ) -> None:
        """从 pandas DataFrame 加载（内部方法）"""
        logger.info("从 pandas DataFrame 加载数据...")

        _validate_frames(close, open, high, low, volume, factor_dict, buyable, sellable)

        self.price_data["close"] = close.values
        if open is not None:
            self.price_data["open"] = open.values
        if high is not None:
            self.price_data["high"] = high.values
        if low is not None:
            self.price_data["low"] = low.values
        if volume is not None:
            self.price_data["volume"] = volume.values

        self.dates = close.index.values.astype(str)
        self.stocks = close.columns.values.astype(str)
        self.n_dates, self.n_stocks = self.price_data["close"].shape

        self._build_maps()

        if buyable is not None:
            self.mask_data["buyable"] = buyable.values
        if sellable is not None:
            self.mask_data["sellable"] = sellable.values

        if factor_dict:
            for name, df in factor_dict.items():
                self.factor_data[name] = df.values

        logger.info(f"DataLoaderV3 加载完成: {self.n_dates} 天 × {self.n_stocks} 股票")

    def _build_maps(self):
        """构建日期/股票到索引的映射"""
        dates = self.dates
        stocks = self.stocks
        assert dates is not None and stocks is not None
        self.date_map = {date_str: i for i, date_str in enumerate(dates)}
        self.stock_map = {stock_code: i for i, stock_code in enumerate(stocks)}

    def get_slice(self, start: int, end: int) -> dict[str, np.ndarray]:
        """获取日期切片

        Args:
            start: 起始索引（包含）
            end: 结束索引（不包含）

        Returns:
            价格数据字典
        """
        return {k: v[start:end] for k, v in self.price_data.items()}

    def get_date_index(self, date: str) -> Optional[int]:
        """获取日期对应的索引

        Args:
            date: 日期字符串

        Returns:
            索引或 None
        """
        return self.date_map.get(date)

    def get_stock_index(self, stock: str) -> Optional[int]:
        """获取股票对应的索引

        Args:
            stock: 股票代码

        Returns:
            索引或 None
        """
        return self.stock_map.get(stock)

    def validate_arrays(self) -> None:
        """A-01c：校验已装载数组的 shape/dtype（load 与 engine.setup 共用）。

        尺寸真相源 = ``close.shape``；``n_dates`` / ``n_stocks`` 只做交叉校验。
        """
        close = self.price_data.get("close")
        if close is None:
            raise ValueError("DataLoaderV3 缺少 close 价格矩阵")
        if getattr(close, "ndim", 0) != 2:
            raise ValueError(f"close 必须为二维矩阵，当前 ndim={getattr(close, 'ndim', None)}")
        expected = close.shape
        if expected[0] <= 0 or expected[1] <= 0:
            raise ValueError(f"DataLoaderV3 为空：close.shape={expected}")
        if self.n_dates != expected[0] or self.n_stocks != expected[1]:
            raise ValueError(
                f"n_dates/n_stocks=({self.n_dates},{self.n_stocks}) "
                f"与 close.shape={expected} 不一致"
            )
        for name, arr in self.price_data.items():
            if arr.shape != expected:
                raise ValueError(f"price_data[{name!r}] shape={arr.shape}，期望 {expected}")
            if not np.issubdtype(arr.dtype, np.number):
                raise ValueError(f"price_data[{name!r}] 必须为数值 dtype，当前为 {arr.dtype}")
        for name, arr in self.factor_data.items():
            if arr.shape != expected:
                raise ValueError(f"factor_data[{name!r}] shape={arr.shape}，期望 {expected}")
            if not np.issubdtype(arr.dtype, np.number):
                raise ValueError(f"factor_data[{name!r}] 必须为数值 dtype，当前为 {arr.dtype}")
        for name, arr in self.mask_data.items():
            if arr.shape != expected:
                raise ValueError(f"mask_data[{name!r}] shape={arr.shape}，期望 {expected}")

    def save(self, path: Path) -> None:
        """保存到二进制文件

        Args:
            path: 保存路径
        """
        save_dict = {
            "price_data": self.price_data,
            "factor_data": self.factor_data,
            "mask_data": self.mask_data,
            "dates": self.dates,
            "stocks": self.stocks,
            "data_provenance": self.data_provenance,
        }
        with open(path, "wb") as f:
            pickle.dump(save_dict, f)
        logger.info(f"DataLoaderV3 已保存到: {path}")

    @classmethod
    def load(cls, path: Path) -> "DataLoaderV3":
        """从二进制文件加载

        Args:
            path: 文件路径

        Returns:
            DataLoaderV3 实例
        """
        with open(path, "rb") as f:
            save_dict = pickle.load(f)

        dl = cls()
        dl.price_data = save_dict["price_data"]
        dl.factor_data = save_dict["factor_data"]
        dl.mask_data = save_dict["mask_data"]
        dl.dates = save_dict["dates"]
        dl.stocks = save_dict["stocks"]
        dl.data_provenance = dict(save_dict.get("data_provenance", DEFAULT_DATA_PROVENANCE))
        dl.n_dates = len(dl.dates)
        dl.n_stocks = len(dl.stocks)
        dl._build_maps()
        dl.validate_arrays()

        logger.info(f"DataLoaderV3 已从 {path} 加载")
        return dl

    def __repr__(self) -> str:
        return f"DataLoaderV3(n_dates={self.n_dates}, n_stocks={self.n_stocks})"

    # ── P3.2: 多资产信息 ──────────────────────────────────────

    def get_asset_info(self, symbol: str):
        """获取资产基本信息

        Args:
            symbol: 资产代码

        Returns:
            AssetInfo 实例，未知代码返回默认股票配置
        """
        from core.config import AssetInfo, AssetType

        if symbol in self._asset_info:
            return self._asset_info[symbol]
        return AssetInfo(asset_type=AssetType.STOCK)

    def configure_asset(self, symbol: str, info) -> None:
        """配置单个资产信息

        Args:
            symbol: 资产代码
            info: AssetInfo 实例
        """
        self._asset_info[symbol] = info
