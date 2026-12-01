"""回测引擎核心接口定义

实现插拔式架构的基础，所有核心模块通过接口解耦。
支持依赖注入、Mock测试和模块替换。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional, Protocol

import numpy as np
import pandas as pd

from core.config import CostConfig, FactorConfig, UniverseConfig

if TYPE_CHECKING:
    from core.tracker import PortfolioSnapshot
    from core.universe_data import UniverseSnapshot

# =============================================================================
# 数据层接口
# =============================================================================


class IDataManager(Protocol):
    """数据管理器接口

    抽象数据访问层，支持本地数据、API数据、模拟数据等多种实现。
    """

    @property
    def trade_dates(self) -> pd.DatetimeIndex:
        """交易日序列"""
        ...

    @property
    def stock_codes(self) -> list[str]:
        """股票代码列表"""
        ...

    @property
    def n_stocks(self) -> int:
        """股票数量"""
        ...

    @property
    def universe_status(self) -> dict[str, Any]:
        """股票池快照状态（报告字段；缺失时降级，P-012 D5）"""
        ...

    @property
    def close(self) -> pd.DataFrame:
        """收盘价矩阵 (dates x stocks)"""
        ...

    @property
    def open(self) -> pd.DataFrame:
        """开盘价矩阵"""
        ...

    @property
    def high(self) -> pd.DataFrame:
        """最高价矩阵"""
        ...

    @property
    def low(self) -> pd.DataFrame:
        """最低价矩阵"""
        ...

    @property
    def adj_factor(self) -> pd.DataFrame:
        """复权因子矩阵"""
        ...

    @property
    def suspend(self) -> Optional[pd.DataFrame]:
        """停牌矩阵（1=停牌，0=正常；未配置时为 None）"""
        ...

    @property
    def st(self) -> Optional[pd.DataFrame]:
        """ST 矩阵（1=ST，0=正常）"""
        ...

    @property
    def industry(self) -> Optional[pd.DataFrame]:
        """行业矩阵（缺失时为 None）"""
        ...

    @property
    def mktcap(self) -> Optional[pd.DataFrame]:
        """市值矩阵（缺失时为 None）"""
        ...

    @property
    def universe(self) -> Optional[UniverseSnapshot]:
        """股票池快照（缺失时降级快照）"""
        ...

    @property
    def returns(self) -> pd.DataFrame:
        """收益率矩阵"""
        ...

    def get_adj_price(
        self, price_type: str = "close", adjustment_type: str = "hfq"
    ) -> pd.DataFrame:
        """获取复权价格

        Args:
            price_type: 价格类型 ('open' | 'high' | 'low' | 'close')
            adjustment_type: 复权类型 ('raw' | 'hfq' | 'qfq'；旧名 forward/backward/none 已弃用)

        Returns:
            价格DataFrame (dates x stocks)
        """
        ...

    def load_factor(self, factor_file: str) -> pd.DataFrame:
        """加载因子数据

        Args:
            factor_file: 因子文件名

        Returns:
            因子DataFrame (dates x stocks)
        """
        ...

    def get_data_info(self) -> dict[str, Any]:
        """获取数据信息摘要"""
        ...

    def get_asset_info(self, symbol: str) -> Any:  # AssetInfo
        """获取资产基本信息 (P3.2)

        Args:
            symbol: 资产代码

        Returns:
            AssetInfo 实例，包含 asset_type, multiplier, margin_ratio 等
        """
        ...


class IUniverseFilter(Protocol):
    """股票池过滤器接口

    定义可交易股票集合，支持多种过滤规则。
    """

    def build_masks(self) -> None:
        """构建过滤掩码"""
        ...

    @property
    def buyable(self) -> pd.DataFrame:
        """可买入掩码 (dates x stocks)"""
        ...

    @property
    def sellable(self) -> pd.DataFrame:
        """可卖出掩码 (dates x stocks)"""
        ...

    @property
    def tradable(self) -> pd.DataFrame:
        """可交易掩码 (dates x stocks)"""
        ...

    def get_mask_summary(self) -> dict[str, Any]:
        """获取掩码统计信息"""
        ...

    def get_layer_masks(
        self, date: pd.Timestamp
    ) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
        """返回当日 L1（停牌+涨跌停）与 L2（最终可交易）四个掩码"""
        ...


# =============================================================================
# 因子层接口
# =============================================================================


class IFactorPipeline(Protocol):
    """因子处理管道接口

    因子预处理流程：去极值 -> 缺失值填充 -> 中性化 -> 标准化
    """

    def process(self, raw_factor: pd.DataFrame) -> pd.DataFrame:
        """处理原始因子

        Args:
            raw_factor: 原始因子DataFrame

        Returns:
            处理后的因子DataFrame
        """
        ...


class IFactorCombiner(Protocol):
    """因子合成器接口

    将多个因子合成为单一信号。
    """

    def combine(self, factors: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """合成因子

        Args:
            factors: {因子名: 因子DataFrame}

        Returns:
            合成信号DataFrame
        """
        ...


# =============================================================================
# 组合优化层接口
# =============================================================================


class IOptimizer(Protocol):
    """组合优化器接口

    根据因子信号生成目标权重。
    """

    def optimize(
        self, signals: pd.Series, returns_data: Optional[pd.DataFrame] = None
    ) -> pd.Series:
        """执行优化

        Args:
            signals: 因子信号 (stock -> score)
            returns_data: 历史收益数据（用于风险模型）

        Returns:
            目标权重 (stock -> weight)
        """
        ...


# =============================================================================
# 交易执行层接口
# =============================================================================


class ITradeLog(Protocol):
    """交易日志最小契约（结果生成所需）"""

    def get_trades(self) -> list[Any]:
        """获取交易记录列表（P-011 不变量校验所需）"""
        ...

    def get_trades_df(self) -> pd.DataFrame:
        """获取交易记录 DataFrame"""
        ...


class IExecutionSimulator(Protocol):
    """交易执行模拟器接口

    模拟订单执行，包含成本计算和滑点。
    """

    def execute_order(
        self,
        stock: str,
        side: Any,  # OrderSide
        quantity: int,
        date: pd.Timestamp,
        open_price: float,
        close_price: Optional[float] = None,
        high_price: Optional[float] = None,
        low_price: Optional[float] = None,
        volume: Optional[float] = None,
    ) -> tuple[bool, Optional[Any]]:  # (success, Trade)
        """执行订单

        Args:
            stock: 股票代码
            side: 买卖方向
            quantity: 数量
            date: 交易日期
            open_price: 开盘价（作为基准执行价）
            close_price: 收盘价（可选，用于对比校验）
            high_price: 最高价（可选，VWAP）
            low_price: 最低价（可选，VWAP）
            volume: 成交量（可选，VWAP）

        Returns:
            (是否成功, 交易记录)
        """
        ...

    def execute_pending_order(
        self,
        order: Any,  # PendingOrder
        date: pd.Timestamp,
        open_price: float,
        close_price: Optional[float] = None,
    ) -> tuple[bool, Optional[Any]]:
        """执行待执行订单"""
        ...

    def get_execution_stats(self) -> dict[str, Any]:
        """获取执行统计"""
        ...

    @property
    def trade_log(self) -> ITradeLog:
        """交易日志（只读）"""
        ...


class IPositionTracker(Protocol):
    """持仓跟踪器接口

    跟踪持仓、现金、市值变化。
    """

    def execute_trade(self, trade: Any) -> None:
        """执行交易更新持仓"""
        ...

    def update_market_values(self, date: pd.Timestamp, prices: pd.Series) -> None:
        """更新持仓市值"""
        ...

    def get_position(self, stock: str) -> Optional[Any]:
        """获取单个持仓"""
        ...

    def get_all_positions(self) -> dict[str, Any]:
        """获取所有持仓"""
        ...

    def get_cash(self) -> float:
        """获取现金余额"""
        ...

    def get_available_cash(self) -> float:
        """获取可用资金（期货 = 已扣保证金；P-050）"""
        ...

    def settle(
        self,
        date: pd.Timestamp,
        settlements: Any,
        specs: Any = None,
        fallback_prices: Any = None,
        margin_model: Any = None,
    ) -> Any:
        """逐日结算（仅期货；股票实现可为 no-op，P-050）"""
        ...

    def get_total_value(self) -> float:
        """获取总资产"""
        ...

    def get_snapshots(self) -> list[PortfolioSnapshot]:
        """获取持仓快照"""
        ...

    def get_snapshots_df(self) -> pd.DataFrame:
        """获取快照DataFrame"""
        ...


# =============================================================================
# 再平衡触发层接口
# =============================================================================


class IRebalanceTrigger(Protocol):
    """再平衡触发器接口

    决定是否执行再平衡。
    """

    def should_trigger(self, date: pd.Timestamp, **kwargs) -> bool:
        """检查是否触发再平衡

        Args:
            date: 当前日期
            **kwargs: 额外参数（如信号变化、组合价值等）

        Returns:
            是否触发
        """
        ...


# =============================================================================
# 订单管理层接口
# =============================================================================


class IPendingOrderQueue(Protocol):
    """待执行订单队列接口"""

    def add_order(self, order: Any) -> None:
        """添加订单"""
        ...

    def get_pending_orders(self, stock: Any | None = None, side: Any | None = None) -> list[Any]:
        """获取待执行订单（可按标的/方向过滤）"""
        ...

    def mark_executed(self, order: Any, date: pd.Timestamp, price: float) -> None:
        """标记订单已执行"""
        ...

    def mark_expired(self, date: pd.Timestamp) -> None:
        """标记过期订单"""
        ...

    def cancel_orders(self, stock: str, date: pd.Timestamp) -> None:
        """取消股票的所有订单"""
        ...

    def cancel_order(self, order: Any, date: pd.Timestamp) -> bool:
        """取消单个待执行订单（P-014 D4）；非 PENDING 返回 False"""
        ...

    def get_order_stats(self) -> dict[str, Any]:
        """获取订单统计"""
        ...

    def get_event_log(self) -> pd.DataFrame:
        """获取事件日志"""
        ...


# =============================================================================
# 风险监控层接口
# =============================================================================


class IRiskMonitor(Protocol):
    """风险监控器接口"""

    def monitor(self, symbol: str, **kwargs) -> Any:  # RiskSignal
        """监控风险"""
        ...


class IRiskEngine(Protocol):
    """综合风控引擎接口"""

    def evaluate(self, **kwargs) -> tuple[Any, list[Any]]:  # (signal, actions)
        """评估风险并生成动作"""
        ...


# =============================================================================
# 归因分析层接口
# =============================================================================


class IAttributionAnalyzer(Protocol):
    """归因分析器接口"""

    def calculate_attribution(self) -> dict[str, Any]:
        """计算归因"""
        ...

    def generate_report(self) -> dict[str, Any]:
        """生成报告"""
        ...


# =============================================================================
# 报告生成层接口
# =============================================================================


class IReportGenerator(Protocol):
    """报告生成器接口"""

    def generate(
        self, snapshots: list[dict], trades: pd.DataFrame, output_dir: Any  # Path
    ) -> dict[str, Any]:
        """生成报告

        Args:
            snapshots: 持仓快照
            trades: 交易记录
            output_dir: 输出目录

        Returns:
            报告数据
        """
        ...


# =============================================================================
# 抽象基类（提供默认实现）
# =============================================================================


class AbstractUniverseFilter(ABC):
    """股票池过滤器抽象基类"""

    def __init__(self, data_manager: IDataManager, config: UniverseConfig):
        self.dm = data_manager
        self.cfg = config

    @abstractmethod
    def build_masks(self) -> None: ...


class AbstractFactorPipeline(ABC):
    """因子处理管道抽象基类"""

    def __init__(self, data_manager: IDataManager, config: FactorConfig):
        self.dm = data_manager
        self.cfg = config

    @abstractmethod
    def process(self, raw_factor: pd.DataFrame) -> pd.DataFrame: ...


class AbstractExecutionSimulator(ABC):
    """交易执行模拟器抽象基类"""

    def __init__(self, config: CostConfig):
        self.cfg = config

    @abstractmethod
    def execute_order(
        self,
        stock: str,
        side: Any,
        quantity: int,
        date: pd.Timestamp,
        open_price: float,
        close_price: Optional[float] = None,
        high_price: Optional[float] = None,
        low_price: Optional[float] = None,
        volume: Optional[float] = None,
    ) -> tuple[bool, Optional[Any]]: ...


class AbstractPositionTracker(ABC):
    """持仓跟踪器抽象基类"""

    def __init__(self, n_stocks: int, initial_capital: float):
        self.n_stocks = n_stocks
        self.initial_capital = initial_capital

    @abstractmethod
    def execute_trade(self, trade: Any) -> None: ...

    @abstractmethod
    def get_total_value(self) -> float: ...

    def settle(
        self,
        date: pd.Timestamp,
        settlements: Any,
        specs: Any = None,
        fallback_prices: Any = None,
        margin_model: Any = None,
    ) -> Any:
        """逐日结算（P-050）：默认 no-op，股票实现无需覆盖。"""
        return None


# =============================================================================
# 安全契约（P-052 S5）
# =============================================================================


@dataclass(frozen=True)
class AuthConfig:
    """S5 鉴权与传输安全契约（本批只定契约；中间件实现归 P-054）。"""

    mode: str = "local"  # "local" | "api_key" | "jwt"
    api_key_env: str = "FT_API_KEY"  # 密钥只经环境注入，不落配置文件
    bind_host: str = "127.0.0.1"  # 仅本机/内网
    require_tls: bool = False  # TLS 由 P-054 承载
    allowed_origins: tuple[str, ...] = ()
    enable_401_403: bool = True
