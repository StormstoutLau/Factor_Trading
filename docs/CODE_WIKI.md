# Factor Trading v3.0 - Code Wiki

> ⚠️ **需更新** — 本文件引用 V1 架构，部分内容已过时。权威架构信息请参考 [ARCHITECTURE.md](ARCHITECTURE.md)。本文件保留用于模块级代码细节参考。

> 基于 Backtest_Opus_2.0 架构重构的专业量化回测框架，专为 A 股市场设计。
> 版本: v3.0.0 | 代码规模: ~170KB (14 个核心模块)

---

## 目录

1. [项目整体架构](#1-项目整体架构)
2. [模块职责与依赖关系](#2-模块职责与依赖关系)
3. [核心配置系统](#3-核心配置系统)
4. [数据管理模块 (data.py)](#4-数据管理模块-datapy)
5. [股票池过滤模块 (filter/)](#5-股票池过滤模块-filter)
6. [因子处理模块 (factor.py)](#6-因子处理模块-factorpy)
7. [组合优化模块 (portfolio.py)](#7-组合优化模块-portfoliopy)
8. [交易执行模块 (execution.py)](#8-交易执行模块-executionpy)
9. [待执行订单管理 (pending.py)](#9-待执行订单管理-pendingpy)
10. [持仓跟踪模块 (tracker.py)](#10-持仓跟踪模块-trackerpy)
11. [再平衡触发模块 (rebalance.py)](#11-再平衡触发模块-rebalancepy)
12. [回测引擎 (engine_v2.py)](#12-回测引擎-enginev2py)
13. [性能分析模块 (analytics.py)](#13-性能分析模块-analyticspy)
    - [13.2 试验登记与多重检验校正 (core/trials.py)](#132-试验登记与多重检验校正-coretrialspyu-p051b-8)
    - [13.3 批量搜索登记账本 (core/trial_ledger.py)](#133-批量搜索登记账本-coretrial_ledgerpy-p-062)
    - [13.4 选择偏差固定 N 最小集 (core/selection.py + core/negative_control.py)](#134-选择偏差固定-n-最小集coreselectionpy--corenegative_controlpy-p-064a)
14. [项目运行方式](#14-项目运行方式)
15. [依赖关系汇总](#15-依赖关系汇总)

---

## 1. 项目整体架构

### 1.1 架构概览

```
Factor_Trading_v3.0/
|
|-- 核心引擎层
|   ├── engine_v2.py       # 回测引擎核心 (BacktestEngineV2)
|   ├── config.py          # 全局配置管理 (BacktestConfig)
|   └── data.py            # 数据管理器 (DataManager)
|
|-- 策略处理层
|   ├── factor.py          # 因子处理管道 (FactorPipeline, FactorCombiner)
|   ├── portfolio.py       # 组合优化器 (BaseOptimizer 及子类)
|   └── filter/            # 股票池过滤器 (UniverseFilter)
|       ├── __init__.py
|       ├── base.py
|       ├── universe_filter_clean.py
|       ├── extended.py
|       ├── na_factor.py
|       ├── prefix.py
|       ├── market_cap.py
|       ├── industry.py
|       └── custom.py
|
|-- 交易执行层
|   ├── execution.py       # 交易执行模拟 (ExecutionSimulator)
|   ├── pending.py         # 待执行订单队列 (PendingOrderQueue)
|   ├── tracker.py         # 持仓跟踪器 (PositionTracker)
|   └── rebalance.py       # 再平衡触发器 (BaseTrigger 及子类)
|
|-- 分析输出层
|   ├── analytics.py       # 性能分析 (PerformanceAnalyzer)
|   └── demo.py            # 演示程序与合成数据生成
|
|-- 数据与输出
|   ├── demo_data/         # 演示数据 (pkl 格式)
|   ├── demo_output/       # 回测输出 (图表、CSV、报告)
|   └── data_analysis/     # 数据分析工具
|
|-- 辅助与测试
|   ├── analysis/          # 分析脚本集合
|   ├── debug/             # 调试工具
|   ├── test/              # 测试目录
|   └── requirements.txt   # 依赖包列表
```

### 1.2 核心数据流

```
原始数据 (pkl)
    │
    ▼
┌─────────────┐
│ DataManager │  ← 懒加载 + 智能缓存
└──────┬──────┘
       │
       ├──────────────┬──────────────┐
       ▼              ▼              ▼
┌────────────┐  ┌───────────┐  ┌──────────────┐
│UniverseFilter│  │FactorPipeline│  │PortfolioManager│
│ 股票池过滤  │  │ 因子预处理  │  │ 组合优化      │
└──────┬─────┘  └─────┬─────┘  └──────┬───────┘
       │              │               │
       └──────────────┼───────────────┘
                      ▼
            ┌──────────────────┐
            │ BacktestEngineV2 │  ← 核心回测循环
            │  (engine_v2.py)  │
            └────────┬─────────┘
                     │
       ┌─────────────┼─────────────┐
       ▼             ▼             ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│Execution │  │Rebalance │  │Analytics │
│Simulator │  │Trigger   │  │Engine    │
│(execution)│  │(rebalance)│  │(analytics)│
└──────────┘  └──────────┘  └──────────┘
```

---

## 2. 模块职责与依赖关系

### 2.1 模块职责矩阵

| 模块 | 核心职责 | 关键类/函数 | 代码量 |
|------|---------|------------|--------|
| `config.py` | 全局配置管理，所有子系统的配置参数定义 | `BacktestConfig`, `CostConfig`, `UniverseConfig`, `FactorConfig`, `OptimizerConfig`, `RebalanceConfig` | ~10KB |
| `data.py` | 数据加载、缓存、预处理、复权计算 | `DataManager` | ~15KB |
| `factor.py` | 因子去极值、填充、中性化、标准化、多因子合成 | `FactorPipeline`, `FactorCombiner` | ~14KB |
| `portfolio.py` | 组合优化：等权重、最小方差、均值方差、风险平价 | `BaseOptimizer`, `EqualWeightOptimizer`, `MinVarianceOptimizer`, `MeanVarianceOptimizer`, `RiskParityOptimizer` | ~14KB |
| `execution.py` | 交易执行模拟、成本计算、交易日志 | `ExecutionSimulator`, `TradeLog`, `Trade` | ~11KB |
| `pending.py` | 待执行订单队列、失败重试、备选替补 | `PendingOrderQueue`, `PendingOrder`, `OrderStatus`, `OrderSide` | ~13KB |
| `tracker.py` | 持仓跟踪、市值更新、收益计算、快照记录 | `PositionTracker`, `Position`, `PortfolioSnapshot` | ~14KB |
| `rebalance.py` | 再平衡触发：固定间隔、条件触发、混合模式 | `BaseTrigger`, `FixedIntervalTrigger`, `ConditionalTrigger`, `HybridTrigger`, `RebalanceCalendar` | ~14KB |
| `engine_v2.py` | 回测主循环（依赖注入 + factory 装配） | `BacktestEngineV2` | ~31KB |
| `analytics.py` | 性能指标计算、可视化图表、报告生成 | `PerformanceAnalyzer`, `generate_report` | ~18KB |
| `filter/universe_filter_clean.py` | 股票池过滤掩码构建 | `UniverseFilter`, `UniverseFilterConfig` | ~22KB |

### 2.2 模块依赖关系

```
                    ┌─────────────────┐
                    │   DataManager   │
                    │   (data.py)     │
                    └────────┬────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ UniverseFilter  │ │  FactorHandler  │ │ PortfolioManager│
│(universe_filter)│ │  (factor.py)    │ │ (portfolio.py)  │
└────────┬────────┘ └────────┬────────┘ └────────┬────────┘
         │                   │                   │
         └───────────────────┼───────────────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │ BacktestEngineV2 │
                    │  (engine_v2.py)  │
                    └────────┬─────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ExecutionHandler │ │RebalanceHandler │ │AnalyticsEngine │
│ (execution.py)  │ │ (rebalance.py)  │ │ (analytics.py)  │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

### 2.3 依赖耦合度分析

| 模块 | 依赖模块 | 被依赖模块 | 耦合度 |
|------|----------|------------|--------|
| `data.py` | - | universe_filter, factor, portfolio, engine | **高** (核心) |
| `config.py` | - | 所有模块 | **高** (配置中心) |
| `universe_filter_clean.py` | data.py, config.py | engine, portfolio | 中 |
| `factor.py` | data.py, config.py | engine | 中 |
| `portfolio.py` | data.py, config.py, universe_filter | engine, rebalance | 中 |
| `engine_v2.py` | data, config, universe_filter, factor, portfolio, execution, rebalance, analytics | - | **高** (核心，注入装配) |
| `execution.py` | config | engine | 低 |
| `rebalance.py` | config, portfolio | engine | 中 |
| `analytics.py` | data, config | engine | 低 |
| `tracker.py` | data, config | - | 低 |

### 2.4 服务层总线与积压观测（`services/bus.py` + `services/outbox_relay.py`，A-06）

`services/bus.py` 的 `SyncRedisBus` 是 trading / market 进程的 Redis 总线实现（`InMemoryBus` 与 `InMemoryBusAdapter` 为内存替身，`AsyncRedisBus` 只有 publish / subscribe / close）；消费侧 `ConsumerLoop`（`services/outbox_relay.py`）每轮把「本消费者 PEL 未确认条数」写入心跳 key，格式 `<epoch秒>:<pending>`。

- `SyncRedisBus.stream_pending(consumer)`：A-06 起改读 `XINFO CONSUMERS <stream> <group>` 的 `pending` 字段（O(1)、单次往返、无上限），替换原 `XPENDING ... count=10_000` 明细分页——后者在积压 >1 万时读数被封顶（`XINFO CONSUMERS` 需 Redis 5.0.0+）。按消费者 `name` 精确匹配；未知/未创建消费者返回 `0`，与 `InMemoryBus` 同语义。
- 积压阈值告警：`ConsumerLoop(pending_warn_threshold=...)` 默认 `10_000`，`≤0` 关闭；生产装配源为 `LoopSettings.consumer_pending_warn_threshold`（env `P054_CONSUMER_PENDING_WARN_THRESHOLD`）。仅在常驻 `run()` 轮次判定（`run_once()` 不告警，避免测试噪声），去抖状态机保证一个超阈 episode 恰好 1 条 `consumer_pending_high` + 1 条 `consumer_pending_recovered`（JSON 落 `stderr`，字段 `event` / `pending` / `threshold`）。心跳格式与 readiness 判定口径不变；`pending` 尚未进 `/health/ready`（O-A06-1）。

---

## 3. 核心配置系统

### 3.1 配置类层次

```
BacktestConfig (总配置)
├── CostConfig          # 交易成本模型
├── UniverseConfig      # 股票池过滤配置
├── FactorConfig        # 因子处理管道配置
├── OptimizerConfig     # 组合优化器配置
└── RebalanceConfig     # 再平衡触发配置
```

### 3.2 关键配置类详解

#### `CostConfig` - 交易成本模型配置

```python
@dataclass
class CostConfig:
    commission_rate: float = 0.0003      # 佣金率（万三）
    commission_min: float = 5.0          # 最低佣金
    stamp_tax_rate: float = 0.001        # 印花税率（卖出单边）
    slippage_pct: float = 0.001          # 滑点（单边）
```

#### `UniverseConfig` - 股票池过滤配置

```python
@dataclass
class UniverseConfig:
    exclude_suspended: bool = True           # 排除停牌
    exclude_limit_up: bool = True            # 排除涨停（无法买入）
    exclude_limit_down: bool = True          # 排除跌停（无法卖出）
    exclude_st: bool = True                  # 排除ST股票
    check_next_day_tradable: bool = True     # 检查下一日可交易性
    limit_up_threshold: float = 0.095        # 涨停判定阈值（普通股票）
    st_limit_up_threshold: float = 0.048     # ST股票涨停阈值
    # ... 市值过滤、行业过滤、前缀过滤等
```

#### `FactorConfig` - 因子处理管道配置

```python
@dataclass
class FactorConfig:
    winsorize_method: str = "mad"            # 去极值方法: mad | percentile | sigma | none
    winsorize_n: float = 5.0                 # MAD倍数或sigma倍数
    neutralize: bool = False                 # 是否进行行业市值中性化
    standardize_method: str = "zscore"       # 标准化方法: zscore | rank | minmax | none
    fill_method: str = "median"              # 缺失值填充: median | mean | zero | none
    combine_method: str = "weighted_sum"     # 合成方法: weighted_sum | rank_weighted
```

#### `OptimizerConfig` - 组合优化器配置

```python
@dataclass
class OptimizerConfig:
    method: str = "equal_weight"             # 优化方法: equal_weight | min_variance | mvo | risk_parity
    max_weight: float = 0.10                 # 个股最大权重
    target_count: int = 50                   # 目标持股数
    round_lot: bool = True                   # 整手数优化（100股）
    cov_method: str = "ledoit_wolf"          # 协方差估计方法: sample | ledoit_wolf | ewma
    cov_lookback: int = 60                   # 协方差估计回看期
```

#### `RebalanceConfig` - 再平衡触发配置

```python
@dataclass
class RebalanceConfig:
    method: str = "fixed"                    # 触发方法: fixed | conditional | hybrid
    frequency: str = "monthly"               # 频率: daily | weekly | monthly | N_days
    signal_change_threshold: float = 0.3     # 信号变化超过此比例触发
    drawdown_trigger: float | None = None    # 回撤超过此值触发
```

---

## 4. 数据管理模块 (data.py)

### 4.1 核心类: `DataManager`

负责所有市场数据和因子数据的加载、缓存和预处理。采用**懒加载策略**，只在需要时加载数据。

#### 关键属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `trade_dates` | `pd.DatetimeIndex` | 交易日期索引（懒加载） |
| `stock_codes` | `pd.Index` | 股票代码索引（懒加载） |
| `close` / `open` / `high` / `low` | `pd.DataFrame` | 价格数据（懒加载） |
| `adj_factor` | `pd.DataFrame` | 复权因子 |
| `suspend` | `pd.DataFrame` | 停牌状态: 1=停牌, 0=正常 |
| `industry` | `pd.DataFrame` | 行业分类 |
| `st` | `pd.DataFrame` | ST标记: 1=ST, 0=正常 |
| `mktcap` | `pd.DataFrame` | 市值数据 |
| `returns` | `pd.DataFrame` | 日收益率（自动计算） |

#### 关键方法

```python
class DataManager:
    def __init__(self, config: BacktestConfig)
    
    # 数据加载
    def _load_price_data(self, price_type: str) -> pd.DataFrame
    def _load_auxiliary_data(self) -> None
    def _load_and_align_data(self, file_path: Path) -> pd.DataFrame
    
    # 数据获取
    def get_adj_price(self, price_type: str = 'close', adjustment_type: str = 'forward') -> pd.DataFrame
    def load_factor(self, factor_file: str) -> pd.DataFrame
    
    # 缓存管理
    def clear_cache(self) -> None
    def preload_data(self) -> None
    def get_data_info(self) -> dict[str, Any]
```

#### 复权价格计算逻辑

```
前复权（默认）: adj_price = price * adj_factor
后复权: adj_price = price * adj_factor / latest_factor
```

---

## 5. 股票池过滤模块 (filter/)

### 5.1 核心类: `UniverseFilter`

构建多种过滤掩码，支持向量化操作，避免循环。

#### 掩码类型

| 掩码 | 说明 | 构建方法 |
|------|------|---------|
| `_suspend_mask` | 停牌过滤 | `_build_suspend_mask()` |
| `_limit_up_mask` | 涨停过滤（无法买入） | `_build_limit_masks()` |
| `_limit_down_mask` | 跌停过滤（无法卖出） | `_build_limit_masks()` |
| `_st_mask` | ST股票过滤 | `_build_st_mask()` |
| `_next_day_tradable_mask` | 下一交易日可交易性 | `_build_next_day_tradable_mask()` |
| `_na_factor_mask` | 因子NA过滤 | `_build_na_factor_mask()` |
| `_stock_prefix_mask` | 股票代码前缀过滤 | `_build_stock_prefix_mask()` |
| `_market_cap_mask` | 市值过滤 | `_build_market_cap_mask()` |
| `_industry_mask` | 行业过滤 | `_build_industry_mask()` |

#### 最终掩码

| 属性 | 说明 | 计算方式 |
|------|------|---------|
| `buyable` | 可买入掩码 | suspend & limit_up & st & ... & next_day_tradable |
| `sellable` | 可卖出掩码 | suspend & limit_down & st & ... |
| `tradable` | 可交易掩码 | buyable & sellable |

#### 预定义配置

```python
get_conservative_config()   # 保守配置（严格过滤）
get_aggressive_config()     # 激进配置（宽松过滤）
get_balanced_config()       # 平衡配置（适中过滤）
```

### 5.2 Filter 子模块

| 文件 | 核心类 | 功能 |
|------|--------|------|
| `base.py` | `BaseFilter`, `CompositeFilter`, `FilterChain` | 过滤器基类和组合 |
| `extended.py` | `ExtendedFilter`, `DateRangeFilter`, `TurnoverFilter` | 扩展过滤器 |
| `na_factor.py` | `NAFactorFilter`, `NAFactorDropFilter`, `NAFactorFillFilter` | NA值处理 |
| `prefix.py` | `PrefixFilter`, `BoardFilter` | 股票前缀/板块过滤 |
| `market_cap.py` | `MarketCapFilter`, `LargeCapFilter`, `SmallCapFilter` | 市值过滤 |
| `industry.py` | `IndustryFilter`, `SectorFilter` | 行业分类过滤 |
| `custom.py` | `CustomFunctionFilter`, `ExpressionFilter` | 自定义过滤 |

---

## 6. 因子处理模块 (factor.py)

### 6.1 核心类: `FactorPipeline`

负责单个因子的预处理流程，支持完整的因子清洗管道。

#### 处理流程

```
原始因子
    │
    ├──→ [可选] 因子反转 (reverse_factor)
    │
    ├──→ [可选] 去极值处理 (winsorize_method)
    │       ├── mad: MAD去极值 + tanh软截断
    │       ├── percentile: 百分位去极值
    │       └── sigma: 标准差去极值
    │
    ├──→ [可选] 缺失值填充 (fill_method)
    │       ├── median: 中位数填充
    │       ├── mean: 均值填充
    │       └── zero: 零值填充
    │
    ├──→ [可选] 中性化处理 (neutralize)
    │       ├── 行业中性化 (回归残差)
    │       └── 市值中性化 (对数市值回归)
    │
    └──→ [可选] 标准化处理 (standardize_method)
            ├── zscore: Z-score标准化
            ├── rank: 排序标准化
            └── minmax: 最小最大标准化
```

#### 关键方法

```python
class FactorPipeline:
    def process(self, raw_factor: pd.DataFrame, tradable_mask: Optional[pd.DataFrame] = None) -> pd.DataFrame
    def _winsorize_mad(self, factor: pd.DataFrame) -> pd.DataFrame
    def _winsorize_percentile(self, factor: pd.DataFrame) -> pd.DataFrame
    def _winsorize_sigma(self, factor: pd.DataFrame) -> pd.DataFrame
    def _neutralize(self, factor: pd.DataFrame, tradable_mask: Optional[pd.DataFrame] = None) -> pd.DataFrame
    def _standardize(self, factor: pd.DataFrame, tradable_mask: Optional[pd.DataFrame] = None) -> pd.DataFrame
```

### 6.2 核心类: `FactorCombiner`

负责将多个处理后的因子合成为一个综合因子。

```python
class FactorCombiner:
    def combine(self, processed_factors: dict[str, pd.DataFrame]) -> pd.DataFrame
    def get_factor_info(self) -> dict[str, Any]
```

#### 合成方法

| 方法 | 说明 |
|------|------|
| `weighted_sum` | 加权求和合成 |
| `rank_weighted` | 排序加权合成 |

---

## 7. 组合优化模块 (portfolio.py)

### 7.1 优化器类层次

```
BaseOptimizer (基类)
├── EqualWeightOptimizer      # 等权重优化
├── MinVarianceOptimizer      # 最小方差优化
├── MeanVarianceOptimizer     # 均值方差优化（马科维茨）
└── RiskParityOptimizer       # 风险平价优化
```

### 7.2 各优化器详解

#### `EqualWeightOptimizer` - 等权重优化

```python
def optimize(self, factor_scores, returns=None, cov_matrix=None) -> pd.Series:
    # 选择目标数量的股票
    selected = factor_scores.nlargest(target_count).index
    # 等权重分配
    weights = pd.Series(1.0 / len(selected), index=selected)
    # 应用约束
    return self._apply_constraints(weights)
```

#### `MinVarianceOptimizer` - 最小方差优化

使用 `cvxpy` 求解二次规划问题：

```
minimize:   w^T * Σ * w
subject to: sum(w) = 1
            min_weight <= w <= max_weight
```

#### `MeanVarianceOptimizer` - 均值方差优化

```
maximize:   μ^T * w - λ * w^T * Σ * w
subject to: sum(w) = 1
            min_weight <= w <= max_weight
```

#### `RiskParityOptimizer` - 风险平价优化

使用迭代算法使各资产风险贡献相等：

```python
for iteration in range(max_iter):
    portfolio_vol = sqrt(w^T * Σ * w)
    marginal_contrib = Σ * w / portfolio_vol
    risk_contrib = w * marginal_contrib
    target = risk_contrib.mean()
    w_new = w * target / risk_contrib
    if converged: break
```

### 7.3 协方差估计方法

| 方法 | 函数 | 说明 |
|------|------|------|
| `sample` | `returns.cov()` | 样本协方差 |
| `ledoit_wolf` | `_ledoit_wolf_shrinkage()` | Ledoit-Wolf压缩估计 |
| `ewma` | `_ewma_covariance()` | 指数加权移动平均 |

### 7.4 整手数优化

```python
def round_lot_optimize(weights: pd.Series, prices: pd.Series, 
                      total_value: float, lot_size: int = 100) -> pd.Series:
    target_values = weights * total_value
    target_shares = target_values / prices
    rounded_shares = floor(target_shares / lot_size) * lot_size  # 100股整数倍
    actual_weights = rounded_shares * prices / sum(rounded_shares * prices)
    return actual_weights
```

---

## 8. 交易执行模块 (execution.py)

### 8.1 核心类: `ExecutionSimulator`

模拟真实的交易执行过程，包括价格获取、成本计算等。

#### 交易执行流程

```
订单输入
    │
    ├──→ 价格验证（开盘价与收盘价差异检查）
    │
    ├──→ 计算交易金额: amount = quantity * price
    │
    ├──→ 计算交易成本
    │       ├── 佣金: max(amount * commission_rate, commission_min)
    │       ├── 印花税（卖出）: amount * stamp_tax_rate
    │       └── 滑点: amount * slippage_pct
    │
    └──→ 创建交易记录并记录到日志
```

#### 关键方法

```python
class ExecutionSimulator:
    def execute_order(self, stock, side, quantity, date, open_price, close_price=None) -> tuple[bool, Optional[Trade]]
    def execute_pending_order(self, order, date, open_price, close_price=None) -> tuple[bool, Optional[Trade]]
    def _calculate_cost(self, amount: float, side: OrderSide) -> float
    def calculate_liquidation_value(self, stock, quantity, date, close_price) -> float
    def get_execution_stats(self) -> dict[str, Any]
```

### 8.2 交易记录类: `Trade`

```python
@dataclass
class Trade:
    date: pd.Timestamp        # 交易日期
    stock: str                # 股票代码
    side: OrderSide           # 买入/卖出
    quantity: int             # 数量
    price: float              # 成交价格
    amount: float             # 交易金额
    cost: float               # 交易成本
    net_amount: float         # 净金额
```

---

## 9. 待执行订单管理 (pending.py)

### 9.1 核心类: `PendingOrderQueue`

管理所有待执行订单，支持失败交易自动重试和备选替补机制。

#### 订单状态机

```
┌─────────┐    创建     ┌─────────┐    执行成功    ┌─────────┐
│  初始   │ ─────────→ │ PENDING │ ────────────→ │EXECUTED │
└─────────┘            └────┬────┘               └─────────┘
                            │
                            │ 过期
                            ▼
                       ┌─────────┐
                       │ EXPIRED │
                       └─────────┘
                            ▲
                            │ 取消
                            │
                       ┌─────────┐
                       │CANCELLED│
                       └─────────┘
```

#### 关键方法

```python
class PendingOrderQueue:
    def add_order(self, order: PendingOrder) -> None
    def get_pending_orders(self, stock=None, side=None) -> list[PendingOrder]
    def mark_executed(self, order, execute_date, execute_price) -> None
    def mark_expired(self, current_date: pd.Timestamp) -> None
    def cancel_orders(self, stock: str, cancel_date: pd.Timestamp) -> None
    def get_order_stats(self) -> dict[str, Any]
    def get_event_log(self) -> pd.DataFrame
```

#### 备选替补机制

```python
def select_fallback_stocks(factor_scores: pd.Series, excluded_stocks: list[str], depth: int = 10) -> list[str]:
    # 1. 过滤已排除的股票
    available = factor_scores.index.difference(excluded_stocks)
    # 2. 按因子得分排序
    # 3. 选择得分最高的 depth 个股票作为备选
    return available_scores.nlargest(depth).index.tolist()
```

---

## 10. 持仓跟踪模块 (tracker.py)

### 10.1 核心类: `PositionTracker`

负责跟踪持仓变化、计算组合价值和收益。

#### 核心数据结构

```python
@dataclass
class Position:
    stock: str                # 股票代码
    quantity: int             # 持仓数量
    avg_cost: float           # 平均成本
    market_value: float       # 市值
    unrealized_pnl: float     # 未实现盈亏
    realized_pnl: float       # 已实现盈亏

@dataclass
class PortfolioSnapshot:
    date: pd.Timestamp        # 日期
    cash: float               # 现金
    total_value: float        # 总价值
    positions: dict           # 持仓字典
    daily_return: float       # 日收益
    cumulative_return: float  # 累计收益
```

#### 关键方法

```python
class PositionTracker:
    def execute_trade(self, trade: Trade) -> None
    def update_market_values(self, date: pd.Timestamp, prices: pd.Series) -> None
    def get_total_value(self) -> float
    def get_position_weights(self, prices: pd.Series) -> pd.Series
    def get_sector_exposure(self, industry_data: pd.Series) -> dict[str, float]
    def get_snapshots_df(self) -> pd.DataFrame
    def get_performance_metrics(self) -> dict[str, Any]
```

---

## 11. 再平衡触发模块 (rebalance.py)

### 11.1 触发器类层次

```
BaseTrigger (基类)
├── FixedIntervalTrigger    # 固定间隔触发
├── ConditionalTrigger      # 条件触发
└── HybridTrigger           # 混合模式触发
```

### 11.2 各触发器详解

#### `FixedIntervalTrigger` - 固定间隔触发

支持频率: `daily`, `weekly`, `monthly`, `N_days`

```python
def _calculate_rebalance_dates(self) -> set[pd.Timestamp]:
    # daily: 所有交易日
    # weekly: 每周最后一个交易日
    # monthly: 每月最后一个交易日
    # N_days: 每N个交易日
```

#### `ConditionalTrigger` - 条件触发

| 触发条件 | 参数 | 说明 |
|---------|------|------|
| 信号变化 | `signal_change_threshold` | 持仓权重变化的L2范数 |
| 回撤触发 | `drawdown_trigger` | 组合价值回撤比例 |
| 波动率触发 | `volatility_trigger` | 波动率超过阈值 |

#### `HybridTrigger` - 混合触发

```
触发条件 = 固定间隔触发 
         OR 条件触发 
         OR 超过最大间隔天数
         
约束: 距离上次再平衡 >= hybrid_min_days
```

### 11.3 再平衡日历

```python
class RebalanceCalendar:
    def is_rebalance_date(self, date: pd.Timestamp) -> bool
    def get_next_rebalance_date(self, current_date: pd.Timestamp) -> Optional[pd.Timestamp]
    def get_rebalance_stats(self) -> dict[str, Any]
```

---

## 12. 回测引擎 (engine_v2.py)

> **V1 已移除**：`core/engine.py` 已于 P-001（TD-3 Stage 3）删除；等价性证据见 `CHANGELOG.md` 的 R-1 受控对比（关闭因子处理后最大差异 0.000000）与 `docs/DIFF_REPORT_2026-10-23.md`。

### 12.1 核心类: `BacktestEngineV2`

依赖注入 + 插拔式架构：`setup()` 优先使用注入组件，缺省时按配置构建 `dm / universe / pipeline / combiner / optimizer / trigger / executor / tracker / pending_queue`。

### 12.2 装配入口与结果

| 入口 | 说明 |
|------|------|
| `create_default_engine(config)` | `core/factory.py`：`ComponentFactory` 装配后构造 V2（CLI 与 5 个 examples） |
| `BacktestEngineV2(config, **injections)` | 手动装配（`examples/full_backtest_2020_2026_simple.py`） |
| `run()` | 返回 `portfolio_value` / `performance_metrics` / `charts` / `reports` / `additional_info` / `unclosed_positions` |

---

## 13. 性能分析模块 (analytics.py)

### 13.1 核心类: `PerformanceAnalyzer`

负责计算和分析回测的各项性能指标，生成可视化报告。

#### 性能指标分类

| 类别 | 指标 | 说明 |
|------|------|------|
| **收益指标** | `total_return` | 累计收益率 |
| | `annual_return` | 年化收益率 |
| | `win_rate` | 胜率 |
| | `win_loss_ratio` | 盈亏比 |
| **风险指标** | `annual_volatility` | 年化波动率 |
| | `max_drawdown` | 最大回撤 |
| | `max_drawdown_duration` | 最大回撤持续期 |
| | `downside_volatility` | 下行波动率 |
| **风险调整收益** | `sharpe_ratio` | 夏普比率 |
| | `sortino_ratio` | 索提诺比率 |
| | `calmar_ratio` | 卡尔玛比率 |
| **交易指标** | `total_trades` | 总交易次数 |
| | `turnover_rate` | 换手率 |
| | `avg_trade_cost` | 平均交易成本 |

#### 可视化输出

| 图表 | 方法 | 输出文件 |
|------|------|---------|
| 净值曲线 | `generate_performance_chart()` | `performance_chart.png` |
| 月度收益热图 | `generate_monthly_returns_heatmap()` | `monthly_returns_heatmap.png` |
| 文本报告 | `_generate_text_report()` | `performance_report.txt` |
| CSV报告 | `_generate_csv_report()` | `performance_metrics.csv` |
| 研究内参水印 | `core.validation.build_research_watermark()`（A-13） | txt 首部 banner + csv 表头后首数据行 + `report_data["research_watermark"]` |
| 基准与超额指标 | `core.benchmark.compute_active_metrics()`（O-A13-1） | txt/csv「基准与超额指标」节（仅配置基准且对齐 ≥2 期时出现） |
| 多重检验校正 | `core.trials.evaluate_trials()`（U-P051b-8） | txt/csv「多重检验校正」节（仅本 run `corrected=True` 时出现：搜索标识 / 试验次数 / 有效试验数 / SR₀ / DSR / 方法） |

> **研究内参水印（A-13，U-P051b-8 起为 per-run）**：`build_research_watermark(multiple_testing_applied=...)`
> 的能力因子为 `BENCHMARK_SUPPORTED` 与 `MULTIPLE_TESTING_SUPPORTED`（语义 = **能力具备**），
> 但「免水印」还要求本 run 的 `multiple_testing_applied` 为真（= `TrialsResult.corrected`）。
> **未登记 trials 的 run 仍带水印**（fail-safe）；reason 键名保持 `multiple_testing_unsupported`，
> 其文案已改写为「仅覆盖 DSR…未登记 trials 的 run 不视为已校正」。
> `validation_declaration`（仍 10 键）中 `multiple_testing` 为 **6 键**：
> `corrected` / `n_trials` / `n_attempts` / `method` / `dsr` / `search_id`。

> **基准与超额指标（O-A13-1）**：`BacktestConfig.benchmark` 取 `universe_equal_weight` /
> `universe_mktcap_weight` 时，报告追加基准与同期组合收益、算术/几何超额、年化主动收益、
> 跟踪误差、信息比率与对齐期数；`validation_declaration.benchmark.comparable` 为 per-run
> （能力具备且本次真正产出相对指标）。官方指数点位未实现，其他 token 在 `setup()` 期 `ValueError`。
> 机器可读结果见 `results.additional_info["benchmark"]`（`configured` / `source` / `applied` /
> `status` / `periods` / `excluded_periods` / `method`），`status` 取 `applied` 或
> `insufficient_overlap`（对齐有效期 <2 时只回报期数，不产出 TE/IR）。
> 退化保护：年化跟踪误差 `<= 1e-12`（恒定主动收益的浮点噪声）时信息比率记 `0.0`，
> 不产出天文数字。

#### 便捷函数

```python
def generate_report(snapshots: list[PortfolioSnapshot], trades_df: pd.DataFrame,
                    output_dir: Path, *,
                    risk_free_rate: float = 0.03,
                    benchmark_returns: pd.Series | None = None,
                    trials_context: TrialsContext | None = None) -> dict[str, Any]:
    """一站式生成完整回测报告（可选基准序列 → 相对指标；可选试验上下文 → 多重检验校正）"""
```

### 13.2 试验登记与多重检验校正（`core/trials.py`，U-P051b-8）

纯函数核（无 I/O / 无全局写 / 无随机源）。输入是**调用方自报的汇总统计**，不是逐条试验明细
（逐条 ledger 属 O-1/O-2）。全部量为 **per-period（非年化）**，与 `core/metrics.py` 的年化口径不同名不同量级。

| 符号 | 口径（`TRIALS_METHOD` 9 键逐条可查） |
|---|---|
| `snapshot_returns` | `nav(date, keep="last").pct_change().dropna()`——analytics 基准分支与 trials 路径**共用**（DV-2） |
| `per_period_sharpe` | `mean(r - rf_p) / std(r, ddof=1)`；`rf_p = risk_free_rate_annual / annualization_days`；**非** `METRICS_METHOD.sharpe_ratio` |
| `expected_max_sharpe_ratio`（SR₀） | `μ + σ[(1-γ)Z⁻¹(1-1/N) + γZ⁻¹(1-1/(N·e))]`，γ = Euler-Mascheroni = `0.5772156649015329`；**`N==1` 或 `σ==0` 先返回 μ**（否则 `Z⁻¹(0) = -inf`） |
| `probabilistic_sharpe_ratio`（PSR） | `Z[(sr - sr_bench)·√(T-1) / √(1 - γ₃·sr + (γ₄-1)/4·sr²)]`；`γ₃=skew(bias=False)`、`γ₄=**Pearson** kurtosis(fisher=False, bias=False, 正态=3)`；`T<3` / 零离散 / 方差调整 ≤0 → `NaN` |
| `deflated_sharpe_ratio`（DSR） | `PSR(SR₀)`，`SR₀` 恒用 `trial_sharpe_ratio_mean=0.0`（DSR 调用约定） |
| `trial_sharpe_ratio_std` | **ddof=0**（总体标准差；试验集合为穷举）；该口径敏感（同一数据 ddof=0/1 的 SR₀ 差 41.4%） |
| `n_trials` / `n_attempts` | 有效试验数 / 审计次数（含失败）；`1 ≤ n_trials ≤ n_attempts` 由守卫强制 |

`evaluate_trials(returns, context, *, risk_free_rate_annual)` 的七分支（`method` 五值）：

| 条件 | `n_trials` | `sr0` | `method` | `corrected` |
|---|---|---|---|---|
| `context is None`（未登记） | `None` | `None` | `None` | **False** |
| `n_attempts == 1`（真无搜索）且 PSR 有限 | `1` | `0.0` | `none_single_trial` | True |
| `n_attempts >= 2` 且 `n_trials == 1` | `1` | `None` | `insufficient_trials` | **False**（fail-safe） |
| `n_trials >= 2` 且 `σ > 0` 且 DSR 有限 | `N` | `f(N,σ,μ=0)` | `dsr` | True |
| `n_trials >= 2` 且 `σ == 0` | `N` | `0.0` | `no_dispersion` | True（校正在数值上恒等） |
| 有效试验数为 0 | `0` | `None` | `None` | **False** |
| 任一分支 `NaN` | 按分支 | 按分支 | 按分支 | **False** |

> **`corrected=True` 的边界**：只表示「本 run 已完成校正计算并得到有限 DSR」，**不表示**校正后显著
> （判据是 `np.isfinite(dsr)`，DSR=0.02 与 0.98 在布尔面无差别）。显著与否看 `dsr` 数值与 0.95 门槛。
> **接入**：`BacktestConfig.trials`（`create_from_dict` 的 dict 分支**强制** `trial_sharpe_ratio_std`）→
> 引擎 `setup()` 校验 → `generate_report(..., trials_context=...)` + `additional_info["trials"]`（7 键）。

### 13.3 批量搜索登记账本（`core/trial_ledger.py`，P-062）

承接 13.2 的「`n_attempts` / `n_trials` 由调用方自报」缺口（U-P051b-8 O-1/O-2）：`batch_backtest`
三入口在启用 `search` 时**由执行层测量**试验数并逐条落账，再把汇总统计回填进各 trial 的产物。

| 符号 | 口径 |
|---|---|
| `SearchOptions` | `search_id`（None → 自动 `<prefix>-<UTC>-<grid_fp[:8]>`）/ `ledger_dir`（None → `cfg.output_dir`；同 base 多次 search 须显式指定）/ `isolate_outputs`（默认 True → `base/<search_id>/<param_id>`）/ `resume`（True → `NotImplementedError`，O-1）/ **P-064a 加法**：`provenance: SearchProvenance \| None`、`prereg_path: Path \| None` |
| `TrialLedger` | `trials.jsonl`（append-only 逐条 `TrialRecord`）+ `trials.csv`（finalize 由 jsonl 重建）+ `summary.json`（9 键，tmp+replace 原子写）；构造时 jsonl 或 summary 任一已存在 → `ValueError`（D-7 拒绝重复与崩溃残留）；P-064a：`append` 对 6 个可选 provenance 键**仅在非 None 时写入**（旧路径 12 键不变） |
| `TrialRecord` | `param_id` / `params` / `status`（success/failed）/ `sharpe`（per-period）/ `error_kind`（exception/no_snapshots/invalid_returns/unknown）/ `param_applied` / `param_fingerprint` / `output_dir` / 起止时间；**P-064a 加法（默认 None）**：`code_hash` / `model_version` / `prompt_hash` / `temperature` / `data_slice` / `prereg_hash` |
| 计数口径 | `n_attempts` = 实际执行组合数（**含失败**）；`n_trials` = 成功且 per-period Sharpe 有限；成功但 Sharpe 非有限 → `status="success"` + `error_kind="invalid_returns"`，计入 `summary.n_success_but_invalid` 而不计入 `n_trials` |
| `summary.backfill` | 扁平 `backfill[param_id]` 5 键：`status`（applied/skipped/failed）+ `manifest_sha256_pre/post` 与 `input_fingerprint_pre/post` **两代哈希**（回填前后各一次；`write_manifest=False` 时全 None 不伪造） |
| 纯函数 | `sanitize_token`（非 `[A-Za-z0-9._-]` → `_`，发生替换追加 `~<sha8>` 防碰撞）/ `data_fingerprint`（8 数据文件内容 sha256 → 16 hex，缺失记 `<missing>`）/ `param_fingerprint`（规范化 JSON → 12 hex）/ `compute_trial_stats`（仅有限值，σ 用 **ddof=0**） |

```python
from pathlib import Path
from batch_backtest.engine import BatchBacktestEngine
from core.trial_ledger import SearchOptions

batch = BatchBacktestEngine(config, data_manager=shared_dm)  # 大网格必须共享 dm（O-7 内存预算）
results = batch.run_param_grid(
    {"lookback": [5, 10], "top_n": [10, 20]},
    search=SearchOptions(ledger_dir=Path("output/ledger")),
)
print(batch.last_search)  # SearchSummary：search_id / n_attempts / n_trials / mean / std / status / ledger_dir
# 每个组合产物独立目录 base/<search_id>/<param_id>/；summary.json.backfill 记录回填两代 manifest 哈希
```

**层次关系**：`trial_ledger`（测量：谁跑了几次、各自 Sharpe、产物在哪）→ 构造
`TrialsContext(search_id, n_attempts, n_trials, μ, σ)` → `engine.refresh_results(trials_context=...)`
回填 → `core/trials` 判定表产出 DSR → 声明 / 水印按 per-run `corrected` 收敛（13.2）。
`refresh_results` 复用 `_generate_results` 单真值源（报告 / 声明 / 水印 / manifest 全部二次生成），
保留首跑 `run_id` / `started_at` / `finished_at`（D-10），`input_fingerprint` 因 `config.trials`
变化而变——两代指纹由 ledger 记录。`search=None`（默认）时三入口行为逐字不变（INV-1）。

### 13.4 选择偏差固定 N 最小集（`core/selection.py` + `core/negative_control.py`，P-064a）

承接 U-P051b-11 的固定 N 最小集（§14.6 顺序 **M1 → M3 补齐 → M7 → M2**）；P-064b（嵌套 walk-forward）与 P-064c（M4/M5/M6/M8）不在本批。

| 符号 | 口径 |
|---|---|
| `ParamDomain` / `HypothesisSpec`（M1） | 离散标量域：`1`/`1.0`/`True` 互异；`expand_candidates()` 按声明顺序笛卡尔积确定枚举；`max_candidates` 先在 `__post_init__` 以 `math.prod` 校验（不物化）；`max_rounds` 仅接受 `1`；`fingerprint` = canonical JSON sha256 前 16 hex |
| `Preregistration` / `write_preregistration` / `load_preregistration`（M2） | 假设类 + `n_budget` + `metric`（`dsr` / `per_period_sharpe` / `annualized_sharpe`）+ `ConfirmationSet(start,end)` + `created_at`；`prereg.json` 含 `schema_version` + `content_hash`（sha256 64 hex，覆盖全部字段）；写**不可覆盖**（存在即 `PreregError`）；读重算 hash，篡改/损坏/缺键/未知 schema → `PreregError`；搜索绑定（`SearchOptions.prereg_path`，仅 `run_param_grid`）要求候选集与 `expand_candidates()` 全等（顺序无关/重数敏感）、禁窗口键 `start_date`/`end_date`、`end_date` 必填且严格 `< confirm_set.start`（日期严格 `YYYY-MM-DD`）；校验全部先于 `TrialLedger`（fail-fast，零残骸） |
| `ConfirmationLedger`（M2） | `confirm_access.jsonl` append-only；`consume(prereg_hash, *, actor, at)` 每次读盘；同 hash 二次 → `ConfirmationAlreadyUsedError`（日志不追加）；坏行/缺键 → `PreregError`；`used()` / `records()` 回读；单进程无锁（O-1） |
| `SearchProvenance` / `TrialRecord` 加法字段（M3） | `SearchProvenance(code_hash, model_version, prompt_hash, temperature, data_slice)` 全可选（默认 None 不伪造）；`TrialRecord` +6 可选字段（含 `prereg_hash`）；`provenance_active = search.provenance is not None or prereg_path 绑定` 门控（旧 `SearchOptions()` JSONL 仍 12 键）；`data_slice` 缺省格式为日期区间 + 分号 + `data_fp=<16hex>`（即 `{start or '*'}..{end or '*'};data_fp=...`，无管道符），`data_fp` 按 trial cfg + 缓存计算；CSV 9 列 / summary 9 键不变；未提升 ledger `schema_version`（旧行兼容 + 新键可选，U-7） |
| `run_leakage_oracle`（M7①） | 复用 `core.lookahead.check_lookahead`（`delete` 截断未来 + `perturb` 未来行 ×1.5 = 未来扰动测试）：leaky 信号 `data["close"].iloc[-1]` 必须 `detected` 且因果信号（≤cut 尾 3 行均值）必须 `no_difference` 才 `passed=True`；**全 0 / 全 NaN** 退化 → `passed=False`（fail-closed）；非零常数 10.0 被 perturb ×1.5 仍 detected（不属退化）；默认 12 日 × 2 标的 ramp 夹具 |
| `run_placebo_audit`（M7②） | `n_experiments` × `n_trials` × `n_days` 的零漂移正态收益（`std=0.01`，`default_rng(seed+i)`）→ 每候选 `per_period_sharpe(rf=0)` → 选最大者 → `deflated_sharpe_ratio(...)`；假阳性 = `DSR ≥ 1−alpha`（不是 `corrected`）；`max_rate = min(1.0, alpha + 3·sqrt(alpha(1-alpha)/n))`；`passed = (n_finite == n_experiments) and rate <= max_rate`；`0 < alpha <= 0.5`；默认 200×8×250（实测 0/200、0.19s） |
| 边界（诚实） | 泄漏 oracle 为抽样检查（继承 `core.lookahead.BOUNDARY`，非全时点无泄漏证明）；安慰剂为统计层，端到端仅 T-19 单夹具（非分布性覆盖）；`ConfirmationSet` 仅区间声明 + 哈希 + 一次性账本，LLM 不可见属流程约束；`code_hash` 等 4 字段由调用方提供（不自动抓 git；U-P064a-2）；确认集 `consume` 接入 holdout 评估入口属 P-064b/后续（U-P064a-1） |

```python
from pathlib import Path
from core.selection import (
    ParamDomain, HypothesisSpec, ConfirmationSet, Preregistration,
    write_preregistration, ConfirmationLedger,
)
from core.trial_ledger import SearchOptions, SearchProvenance

spec = HypothesisSpec(
    "grid-tc", (ParamDomain("target_count", (1, 2)),), max_candidates=2,
)
prereg = Preregistration(
    "reg-1", spec, n_budget=2, metric="dsr",
    confirm_set=ConfirmationSet("2025-01-01", "2025-06-30"), created_at="2026-12-16",
)
write_preregistration(Path("research/prereg.json"), prereg)
batch.run_param_grid(
    {"target_count": [1, 2]},
    search=SearchOptions(
        ledger_dir=Path("output/ledger"), prereg_path=Path("research/prereg.json"),
        provenance=SearchProvenance(code_hash="abc123"),
    ),
)
# 确认集评估前仅一次：ConfirmationLedger(Path("confirm_access.jsonl")).consume(prereg.fingerprint, actor="reviewer", at="2026-12-16")
```

### 13.5 嵌套 walk-forward 增量（`core/nested_walk_forward.py` + `core/oos.py` 加法，P-064b）

承接 U-P051b-11 / U-1 B1c 第二批（P-064a 固定 N 最小集之后；P-064c M4/M5/M6/M8 不在本批）。

| 符号 | 口径 |
|---|---|
| `PurgedWalkForwardSplitter` / `PurgedWalkForwardWindow` | rolling-only（`method != "rolling"` 拒绝）；`dates` 须单调递增无重复（真实交易日历切片，非 `freq="B"` 重建）；`min_step = train_size+purge_gap+test_size+embargo`，`step_size < min_step` 拒绝；窗内 purge 精确 `test_start_idx - train_end_idx - 1 == purge_gap`，下折 train start ≥ 前折 test_end+1+embargo；尾部 `skipped_tail_count` / `tail_skip_reason`（`insufficient_dates` / `tail_too_short`）；`split()` / `get_n_splits()` / `get_window(i)` |
| `EvidenceKind` / `FoldEvidence` / `FoldSkip` | 三类证据行 `selected`/`cross`/`benchmark`；`FoldEvidence` 跨字段约束 `(metrics is None) == (skipped_reason != "")` 且跳过时 `trades=None`；`to_dict` 固定 8 键（metrics None 保持 None；非有限 → `NestedWalkForwardError`）；`FoldSkip(fold_index|None, reason)` |
| `robust_score` | `w_median×median + w_worst×min`（默认 `(0.6, 0.4)` 参数化；权重 len 2/非 bool 有限非负/和≈1 容差 1e-9）；空 → None；非法（含非可迭代）→ `NestedWalkForwardError` |
| `NestedReport` | `evidences` 事实源 + orchestrator 快照字段（`aggregate`/`robust_score`/`robust_weights`/`total_trades`/`global_skips`）+ 派生 `selected_evidences`/`valid_folds`/`positive_folds`（`total_return>0`）/`positive_fold_ratio`/`skipped_folds`；`aggregate` 按 fold 升序 `_chain_segments` 同口径串联；`total_trades` 仅全部有效折非 None 求和否则 None；`evaluate_release_gate(criteria=None)` 便捷委托；`to_dict` JSON 安全（非有限 fail loud） |
| `ReleaseGateInput` / `ReleaseGateCriteria` / `ReleaseDecision` / `evaluate_release_gate` | 五项门槛默认 `min_valid_folds=2` / `min_positive_fold_ratio=2/3` / `min_oos_sharpe=0.5` / `max_oos_max_drawdown=0.25` / `min_trades=60`（全部参数化）；全部 inclusive；固定顺序 `valid_folds → positive_fold_ratio → oos_sharpe → oos_max_drawdown → trades`；None/NaN/Inf/负回撤 fail-closed；`valid_folds==0` 精确产出 `("valid_folds","positive_fold_ratio")`；`ReleaseDecision.to_dict` 非有限归一 None；`ReleaseDecision.__post_init__` 轻量类型校验 |
| `FoldEvaluation` / `run_nested_walk_forward` | `FoldEvaluation(pv: Series|None, trades: int|None, skipped_reason)`；orchestrator：inner 折仅基于 outer train（越界即 `NestedWalkForwardError`）；内层候选得分 = 有效 inner 折 `getattr(metrics, selector)` 均值（`selector ∈ {"sharpe_ratio","total_return"}`），strict `>` 平分按声明顺序；`winners[j]` 记录后 outer 仅评估胜出者一次；cross 仅其他折胜出候选（声明顺序，排除同折胜出者）；benchmark 独立不参与选择/聚合/门槛；跳过原因 `insufficient_inner_windows` / `no_valid_candidate` / `window_too_short` / `invalid_metrics` / 自定义；缓存键必含 `candidate_id`（inner `("inner", cid, j, k, test_start, test_end)`；outer/cross `("outer", cid, j)`；benchmark `("outer", benchmark_id, j)`）；无 outer 窗 → 空报告 + `global_skips=(FoldSkip(None,"insufficient_outer_windows"),)` |
| `BacktestFoldEvaluator` | 默认评估器：每候选一次全样本因果回测并缓存 `(pv, trades_df, trade_dates, warmup)`；`warmup=min_history+1`；`signal` 缺省全 True、`tradable` 透传；切片同 `core.oos._segment`（左锚点 clamp 到 warmup，`searchsorted(test_end, side="right")`）；trades 统计 test 窗闭区间成交行数（空表→0，非空缺 date 列/不可解析 → 域错误）；pv 索引：单调递增 + 前 `len(dates)` 项等于交易日历 + 尾部至多 1 条末日重复快照（DV-3 引擎收尾快照，与 `_segment` 同口径） |
| `core/oos.py` 加法：`run_engine_with_trades` | 与 `run_engine` 共享 `_execute_engine(..., include_trades=False)`（旧路径不触碰 executor/trade_log，配置/临时目录/异常逐字不变）；`_extract_trades` 取 `engine.executor.trade_log.get_trades_df()`（缺失→8 列空表；非 DataFrame→`LifecycleError`）；`evaluate_strategy`/`to_evidence` 零改 |
| 边界（诚实） | 默认评估器复用单次全样本因果回测 + 切片，非逐折独立资金重置/策略重训（`Strategy` 协议无 fit，O-1）；splitter 仅 rolling（O-3）；报告/证据不落盘（O-2）；不接 P-064a `ConfirmationLedger`/`HypothesisSpec`（D-14，U-P064a-1 继续 pending 且触发条件收窄为首个确认集/holdout 入口）；不改声明层/水印（O-5）；TSP 仅思想、零代码复制（Tivelo PolyForm Noncommercial）；默认值/权重/门槛为参数化协议参数（D-11） |

```python
from core.nested_walk_forward import (
    BacktestFoldEvaluator, FoldEvaluation, PurgedWalkForwardSplitter,
    run_nested_walk_forward,
)

outer = PurgedWalkForwardSplitter(dates, train_size=252, test_size=63, purge_gap=5, embargo=5)
evaluator = BacktestFoldEvaluator(dm, {"base": strategy}, min_history=20)
report = run_nested_walk_forward(
    ["base", "candidate"],
    outer_splitter=outer,
    inner_splitter_factory=lambda train: PurgedWalkForwardSplitter(
        train, train_size=126, test_size=63, purge_gap=5, embargo=5
    ),
    evaluate=evaluator,
    benchmark_id="benchmark",  # 可选：独立对照，不占候选名额
)
decision = report.evaluate_release_gate()  # 五项门槛默认/自定义 criteria
```

### 13.6 校正深化：收益 sidecar + `N_eff` + M5 路线② no-regret 集成（`core/calibration.py` + `agents/calibration_adapter.py`，P-064c）

承接 U-P051b-11 / U-1 B1c 第三批（M4+M5 核心；M6 延后 B-5a、M8 文档流程 B-6a、声明/水印 B-7a 不动；P-064a/b 不重开）。

| 符号 | 口径 |
|---|---|
| `CalibrationError` / `RETURNS_SIDECAR` / `RETURNS_SCHEMA_VERSION` / `NEFF_METHODS` | `CalibrationError(ValueError)` 新模块统一域错误；sidecar 文件名 `"returns.npz"`、schema 版本 `1`；估计器方法元组 `("li_ji","participation_ratio","onc")`（method 必填无默认） |
| `TrialReturns` | frozen dataclass：`search_id`/`param_ids`（非空唯一 str tuple）/`dates`/`values`（K×T float64、finite、C-contiguous 只读副本）；行=trial、列=时间；不补零/不截断。**Step 10**：`dates` 必须为日期索引（`DatetimeIndex`/`datetime64`/日期字符串）——数值/布尔索引（含 `pd.Series` 默认 `RangeIndex` 与 `object` 容器内数值/布尔元素，后者 2026-12-17 复核补漏）一律 `CalibrationError`（否则被 pandas 静默解释为 1970 epoch ns）；`values` **逐元素拒绝 bool**（纯 bool 数组 / object 混 bool / 嵌套 list 含 bool） |
| `trial_returns_from_series` / `write_trial_returns` / `read_trial_returns` | 纯构造（`(param_id, Series)` 序列，索引逐位一致）；compressed npz 恰 5 键（`schema_version` int64 0-d / `search_id` 0-d Unicode / `param_ids` 1-d Unicode / `dates` `datetime64[ns]` / `values` float64），`allow_pickle=False`、tmp+replace、拒绝覆盖、失败清理 tmp；缺文件 `FileNotFoundError`、schema 不符 `CalibrationError`。**Step 10**：读侧**强制存储 dtype**（`int64` 0-d / `datetime64[ns]` / `float64` 2D；`int32`·`datetime64[s]`·`int64`·`float32`·`bool` 一律拒绝，不再宽松转 float64） |
| `NeffEstimate` / `estimate_neff` / `compare_neff_estimators` | `n_eff ∈ [1, n_trials]`、`to_dict()` JSON-safe；`estimate_neff(returns, *, method, repeat=5, seed=42)`：`li_ji`=Σf(\|λ\|)（`f(x)=I(x≥1)+(x−floor x)`；**Step 10** 先做特征值取整吸附 `\|λ−round(λ)\|<1e-9 → round(λ)`，因 `f` 在整数左侧有 ≈1 阶跃，退化输入会被静默放大 `n_eff`（偏离精确公式值、DSR 被过度惩罚），吸附使 `Σf` 单调不增、还原精确公式值（非保守化），公式不变）、`participation_ratio`=(Σλ)²/Σλ²、`onc`=ONC 风格基聚类简化版（`D=sqrt(0.5(1−ρ))`、`KMeans(n_init=1, random_state=(seed*7919+k*1009+r*13)%(2**32−1))`、手算 silhouette `q=E[S]/sqrt(V[S])`、k=2..K−1、无高层再聚类；**sklearn 仅 `_estimate_onc_k` 函数体内懒加载**）；`compare_neff_estimators` 按传入顺序并列、相关矩阵只算一次 |
| `deflated_sharpe_ratio_effective` | `(returns, *, n_eff, n_trials, trial_sharpe_ratio_std, risk_free_rate=0.0) -> float`；`n_eff∈[1,n_trials]` fail-loud（不 clamp）；`SR0=expected_max_sharpe_ratio(n_eff, sigma, 0.0)`；`n_eff==n_trials` 时与旧 `deflated_sharpe_ratio` 逐位相等；旧 `core/trials.py` 零改 |
| `NoRegretPolicy` / `NoRegretEnsembleResult` / `run_no_regret_ensemble` | M5 路线②：Protocol（`name`/`parameters`/`update(period_returns, *, date=None)`）；结果 frozen 七字段（`param_ids`/`dates`/`weights_history`(T,K)/`portfolio_returns`/`final_weights`/`policy_name`/`parameters`）+ `to_dict()` JSON-safe；司机无前视（`weights_history[t]=w_t`、`portfolio_returns[t]=w_t·r_t`、`update(r_t)` 后产 `w_{t+1}`、update 恰 T 次、`initial_weights=None`→均匀 1/K）；权重 simplex 校验 1±1e-6；`policy.update` 异常原样传播。**Step 10 边界**：结果持有独立副本（输入隔离），但**不承诺结果自身不可变**（pandas 3.0 CoW 下底层只读标记不阻止 `DataFrame`/`Series` 写入）——调用方不得改写结果 |
| `ALLOWED_ALLOCATOR_TYPES` / `StrategyAllocatorPolicy`（`agents/calibration_adapter.py`） | allowlist `("hedge","ftrl","ucb","mean_variance")`；`StrategyAllocatorPolicy(strategy_names, *, allocator_type="hedge", adapt_meta=True, **allocator_kwargs)`；显式拒绝 `thompson`（全局 `np.random`，O-4）与未知类型（防 manager 静默回退 FTRL）；`name=f"strategy_allocator:{allocator_type}"`；`parameters` 深拷贝（含 `allocator_type`/`adapt_meta`/`allocator_kwargs`；**Step 10**：manager 收**原始 kwargs 深拷贝**，`tuple` 等类型不被 JSON 归一改写，归一副本仅用于对外 `parameters`）；`update` 校验 1D len K/有限/日期 ISO/返回 simplex；agents→core 单向（core 不 import agents） |
| `SearchOptions.persist_returns` + `_run_search` opt-in | `core/trial_ledger.py`：`persist_returns: bool = False`（末尾字段 + `__post_init__` bool 校验；旧 JSONL 12 键/CSV 9 列/summary 9 键不变）；`batch_backtest/engine.py`：仅有限 Sharpe trial 收集 `returns.copy()`，`compute_trial_stats` 后、finalize 前写 `ledger_dir/returns.npz`；失败包装 `RuntimeError("trial returns sidecar 写入失败（登记即承诺，中止）: ...")`；`n_trials==0` 不写；默认 False 零行为 |
| 边界（诚实） | M6/M8/M5 路线①③不落码（路线①③仅设计预留契约无代码符号）；`N_eff` 三估计器非 DSR 唯一真理（Li-Ji genomics、PR 谱秩、ONC 简化基聚类 seed 依赖/O-5）；M5 结果非引擎回测净值、不接 `NestedReport`/`ReleaseGate`/报告（O-8）；sidecar 仅 `n_trials>=1`，不支持变长日期/schema 迁移/resume；`N_eff`/method 未写入声明/水印（B-7a，O-7）。**Step 10 独立审查验收**：ADD 四阶段 + RULE-5 复审 PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3），P2-1/P2-2 与 P3-1..P3-5 落回、P3-6..P3-8 文档化处置；契约回写见 DESIGN §14 / IMPL §13，复跑读数见 CHECKLIST §10.1；U-P064c-10/11 已于 2026-12-17 关闭（RESEARCH §8.3 / DESIGN §15）；已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12） |

```python
from pathlib import Path

from agents.calibration_adapter import StrategyAllocatorPolicy
from core.calibration import (
    deflated_sharpe_ratio_effective,
    estimate_neff,
    read_trial_returns,
    run_no_regret_ensemble,
)
from core.trial_ledger import SearchOptions

# 1) opt-in 搜索落 sidecar（默认 False 零行为）
batch.run_param_grid({"target_count": [1, 2]}, search=SearchOptions(
    search_id="sid-demo", ledger_dir=Path("outputs/ledger"), persist_returns=True
))

# 2) 回读 → N_eff → 有效试验数 DSR → M5 路线②（策略名顺序 = param_ids）
tr = read_trial_returns(Path("outputs/ledger/returns.npz"))
est = estimate_neff(tr, method="li_ji")  # method 必填；亦可 compare_neff_estimators 并列
dsr = deflated_sharpe_ratio_effective(
    tr.values[0], n_eff=est.n_eff, n_trials=len(tr.param_ids), trial_sharpe_ratio_std=0.02
)
result = run_no_regret_ensemble(tr, policy=StrategyAllocatorPolicy(list(tr.param_ids), allocator_type="hedge"))
```

---

## 14. 项目运行方式

### 14.1 环境安装

```bash
# 安装依赖
pip install -r requirements.txt
```

**依赖包列表:**

| 包名 | 版本 | 用途 |
|------|------|------|
| numpy | >=1.21.0 | 数值计算 |
| pandas | >=1.3.0 | 数据处理 |
| scipy | >=1.7.0 | 科学计算 |
| matplotlib | >=3.4.0 | 可视化 |
| seaborn | >=0.11.0 | 统计可视化 |
| cvxpy | >=1.2.0 | 凸优化 |

### 14.2 快速开始

```python
from pathlib import Path
from core.config import BacktestConfig, CostConfig, UniverseConfig, FactorConfig, OptimizerConfig, RebalanceConfig
from core.factory import create_default_engine

# 创建配置
config = BacktestConfig(
    data_dir=Path("./data"),
    factor_files=["factor_value.pkl", "factor_momentum.pkl"],
    factor_weights={"factor_value": 0.6, "factor_momentum": 0.4},
    cost=CostConfig(commission_rate=0.0003),
    universe=UniverseConfig(exclude_suspended=True),
    factor=FactorConfig(winsorize_method="mad"),
    optimizer=OptimizerConfig(method="equal_weight", target_count=30),
    rebalance=RebalanceConfig(method="fixed", frequency="monthly"),
    initial_capital=10_000_000.0
)

# 运行回测
engine = create_default_engine(config)
engine.setup()
results = engine.run()

# 查看结果
metrics = results['performance_metrics']
print(f"累计收益率: {metrics['total_return']:.2%}")
print(f"夏普比率: {metrics['sharpe_ratio']:.3f}")
```

### 14.3 运行演示程序

```bash
# 运行完整演示（生成合成数据并回测）
python demo.py
```

演示程序将：
1. 生成 200 只股票 500 天的合成数据
2. 运行完整回测
3. 生成详细报告和图表
4. 输出到 `demo_output/` 目录

### 14.4 数据格式要求

所有数据文件为 **pkl 格式** (pandas DataFrame)，行索引为日期，列索引为股票代码。

| 文件 | 格式 | 说明 |
|------|------|------|
| `close.pkl` | DataFrame | 收盘价 |
| `open.pkl` | DataFrame | 开盘价 |
| `high.pkl` / `low.pkl` | DataFrame | 最高/最低价 |
| `stock_adj.pkl` | DataFrame | 复权因子 |
| `suspend.pkl` | DataFrame | 停牌状态 (1=停牌, 0=正常) |
| `industry.pkl` | DataFrame | 行业分类代码 |
| `st.pkl` | DataFrame | ST标记 (1=ST, 0=正常) |
| `mktcap.pkl` | DataFrame | 市值（元） |
| `factor_*.pkl` | DataFrame | 因子数据 |

---

## 15. 依赖关系汇总

### 15.1 完整依赖图

```
config.py
    │
    ├──→ data.py (BacktestConfig)
    │       │
    │       ├──→ filter/universe_filter_clean.py (DataManager)
    │       │       └──→ engine_v2.py (UniverseFilter)
    │       │
    │       ├──→ factor.py (DataManager)
    │       │       └──→ engine_v2.py (FactorPipeline, FactorCombiner)
    │       │
    │       └──→ portfolio.py (DataManager - 间接)
    │               └──→ engine_v2.py (BaseOptimizer)
    │
    ├──→ execution.py (CostConfig)
    │       └──→ engine_v2.py (ExecutionSimulator)
    │
    ├──→ pending.py (BacktestConfig)
    │       └──→ engine_v2.py (PendingOrderQueue)
    │
    ├──→ rebalance.py (RebalanceConfig)
    │       └──→ engine_v2.py (BaseTrigger)
    │
    ├──→ tracker.py (无直接依赖)
    │       └──→ engine_v2.py (PositionTracker)
    │
    └──→ analytics.py (无直接依赖)
            └──→ engine_v2.py (generate_report)
```

> 注：原 V1 `engine.py` 已于 P-001（TD-3 Stage 3）移除，上图为 V2 装配关系。

### 15.2 运行时序

```
1. BacktestEngineV2.__init__(config)
   │
2. BacktestEngineV2.setup()
   ├──→ DataManager 初始化
   ├──→ UniverseFilter 构建掩码
   ├──→ FactorPipeline 预计算因子
   ├──→ Optimizer 构建
   ├──→ Trigger 构建
   ├──→ ExecutionSimulator 初始化
   ├──→ PositionTracker 初始化
   └──→ PendingOrderQueue 初始化
   │
3. BacktestEngineV2.run()
   └──→ 遍历每个交易日
        ├──→ 执行次日开盘订单
        ├──→ 处理待执行订单
        ├──→ 检查再平衡触发
        ├──→ 执行再平衡（如触发）
        └──→ 更新持仓市值
   │
4. BacktestEngineV2._generate_results()
   ├──→ 获取快照和交易记录
   ├──→ 生成性能分析报告
   ├──→ 保存交易记录 CSV
   ├──→ 保存持仓快照 CSV
   └──→ 保存待执行订单事件日志
```

---

## 附录

### A. 关键设计模式

| 模式 | 应用位置 | 说明 |
|------|---------|------|
| **策略模式** | `portfolio.py` | `BaseOptimizer` + 子类实现不同优化策略 |
| **策略模式** | `rebalance.py` | `BaseTrigger` + 子类实现不同触发方式 |
| **工厂模式** | `portfolio.py` | `build_optimizer()` 根据配置创建优化器 |
| **工厂模式** | `rebalance.py` | `build_trigger()` 根据配置创建触发器 |
| **工厂模式** | `filter/__init__.py` | `create_filter()` 统一创建过滤器 |
| **单例模式** | `data.py` | 每个 `DataManager` 实例管理独立缓存 |
| **观察者模式** | `pending.py` | 事件日志记录订单生命周期 |
| **模板方法** | `factor.py` | `FactorPipeline.process()` 定义处理流程 |

### B. 性能优化策略

| 策略 | 实现位置 | 说明 |
|------|---------|------|
| 懒加载 | `data.py` | 属性访问时才加载数据 |
| 智能缓存 | `data.py` | `_cache` 字典缓存已加载数据 |
| 向量化计算 | `factor.py`, `filter/` | 使用 pandas/numpy 避免 Python 循环 |
| 预计算掩码 | `filter/universe_filter_clean.py` | 一次性构建所有过滤掩码 |
| 整手数优化 | `portfolio.py` | 向下取整到 100 股整数倍 |

### C. A股特殊处理

| 特性 | 实现 | 说明 |
|------|------|------|
| 涨跌停限制 | `UniverseFilter._build_limit_masks()` | 普通股 ±10%, ST股 ±5% |
| 整手交易 | `portfolio.py round_lot_optimize()` | 100股整数倍 |
| 印花税单边 | `execution.py _calculate_cost()` | 仅卖出收取 |
| 佣金最低5元 | `execution.py _calculate_cost()` | 不足5元按5元收取 |
| 停牌处理 | `UniverseFilter._build_suspend_mask()` | 停牌日不可交易 |
| 前复权价格 | `data.py get_adj_price()` | 价格 × 复权因子 |

---

*文档生成时间: 2026-05-10*  
*基于 Factor Trading v3.0 代码库分析生成*
