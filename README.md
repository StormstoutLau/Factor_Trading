# Factor Trading v3.2

<div align="center">

**[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)**
**[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)**
**[![Tests](https://img.shields.io/badge/Tests-1144%20passed-brightgreen.svg)](tests/)**
**[![CI](https://github.com/StormstoutLau/Factor_Trading/actions/workflows/tests.yml/badge.svg)](https://github.com/StormstoutLau/Factor_Trading/actions)**

**专业量化回测框架  ·  Multi-Agent 投研  ·  五维风控  ·  Walk-Forward 分析**

</div>

---

## 📰 News

- **[2026-11]** **策略能力扩展** — P-051a 波动原语（ATR / vol-target）+ `apply_sizing` 引擎接线；P-051b `strategies/` 四模板（网格 / 趋势突破 / 时序动量 / 均值回归）+ registry 自动注册；P-051c 策略生命周期（`core/lifecycle.py` 晋级门 / 退役 / 重放、`core/oos.py` OOS 绩效产出器、`core/virtual_account.py` 多策略虚拟子账户）；测试基线 654 → **1144 passed**
- **[2026-11]** **质量加固** — CI 门禁去假（移除 mypy `|| true`、CI 与本地同口径 + 越界声明）、依赖与锁维护、Factor_DB 实现缺陷修复、文档一致性收尾；测试基线 245 → **654 passed**
- **[2026-06]** **v3.2** — 架构清理：根目录桥接文件全部移除，导入路径统一为 `from core.xxx`，245 测试全部通过
- **[2026-05]** **v3.1** — 模块化升级：新增 EventLog、GuardPipeline、PluginRegistry、Agent风格化反思、蒸馏隔离审计
- **[2026-01]** **v3.0** — 重构自 Backtest_Opus_2.0，模块化设计、配置驱动、多策略支持

---

## 🏗️ Framework Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              APPLICATION LAYER                                │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────────────┐│
│  │   CLI Runner      │  │  Streamlit Dash  │  │  Jupyter Notebooks            ││
│  │  factor-trading    │  │  (5-page panel)  │  │  (research / tutorials)       ││
│  └────────┬─────────┘  └────────┬─────────┘  └──────────────┬───────────────┘│
├───────────┼─────────────────────┼────────────────────────────┼────────────────┤
│           ▼                     ▼                            ▼                │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                        ANALYTICS & AGENTS LAYER                          │ │
│  │  ┌───────────────┐  ┌───────────────┐  ┌────────────────────────────────┐│ │
│  │  │ Multi-Agent    │  │ Walk-Forward  │  │  Performance Analytics          ││ │
│  │  │ · Guru Agents  │  │ · Rolling/Exp │  │  · Sharpe / Sortino / Calmar     ││ │
│  │  │ · ResearchTeam │  │ · Purge Gap   │  │  · Brinson Attribution           ││ │
│  │  │ · Bayes Agent  │  │ · Multi-Window│  │  · Monthly Heatmap               ││ │
│  │  └───────────────┘  └───────────────┘  └────────────────────────────────┘│ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                    │                                         │
│                                    ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                            CORE ENGINE LAYER                             │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────────────┐ │ │
│  │  │ Engine V2 │  │ Factor   │  │ Portfolio│  │  Risk Monitor (5-dim)     │ │ │
│  │  │ (DI)      │  │ Pipeline │  │ Optimizer│  │  · Fundamental / Industry │ │ │
│  │  │           │  │ · MAD    │  │ · EqualW │  │  · Macro / CapitalFlow     │ │ │
│  │  │           │  │ · Neutral│  │ · MinVar │  │  · Sentiment              │ │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────────────────────┘ │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────────────┐ │ │
│  │  │ Execution │  │ Tracker  │  │ Guard    │  │  Plugin System            │ │ │
│  │  │ Simulator │  │          │  │ Pipeline │  │  · Registry / Factory     │ │ │
│  │  │ · VWAP    │  │          │  │ · PreChk │  │  · EventLog (JSONL+Buf)   │ │ │
│  │  │ · TWAP    │  │          │  │ · Limits │  │  · Global Contagion       │ │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                    │                                         │
│                                    ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                            DATA LAYER                                    │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────────────┐│ │
│  │  │ Data Manager │  │ Factor_DB    │  │  Stock Filter                     ││ │
│  │  │ · Daily K    │  │ · Parquet    │  │  · Suspended / Limit-up/down      ││ │
│  │  │ · Level 1    │  │ · Metadata   │  │  · Industry / MarketCap           ││ │
│  │  │ · Factor     │  │ · Lineage    │  │  · ST / Custom                    ││ │
│  │  └──────────────┘  └──────────────┘  └──────────────────────────────────┘│ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## ⚡ Quick Start

```bash
# 1. Clone & Install
git clone https://github.com/StormstoutLau/Factor_Trading.git
cd Factor_Trading
pip install -e ".[web]"

# 2. Generate demo data (pkl files are git-ignored, not shipped with the repo)
python examples/demo.py    # writes ./demo_data/*.pkl and runs a demo backtest

# 3. CLI quick run
python cli.py info
python cli.py run --factors factor_value.pkl

# 4. Launch Dashboard
python cli.py dashboard
# or: streamlit run web/streamlit_app/main.py

# 5. Run all tests
python cli.py test
# Output: 1144 passed ✓
```

```python
from core.config import BacktestConfig, FactorConfig, OptimizerConfig
from core.factory import create_default_engine

config = BacktestConfig(
    data_dir="./demo_data",
    factor_files=["factor_value.pkl", "factor_momentum.pkl"],
    factor_weights={"factor_value": 0.6, "factor_momentum": 0.4},
    factor=FactorConfig(winsorize_method="mad"),
    optimizer=OptimizerConfig(method="equal_weight", target_count=30),
    initial_capital=10_000_000,
)

engine = create_default_engine(config)
engine.setup()
results = engine.run()

print(f"Sharpe: {results['performance_metrics']['sharpe_ratio']:.3f}")
```

---

## 🎯 Core Features

### 🤖 Multi-Agent Trading System

| Agent | Style | Key Factors | Description |
|-------|-------|------------|-------------|
| **Guru Agent** | 巴菲特/索罗斯/芒格/达里奥 | 价值/动量/质量/风险平价 | 投资大师理念模拟 |
| **Research Team** | 6-role team | Multi-factor | 宏观/财务/技术/量化/风控/情绪 |
| **Bayesian Agent** | Hierarchical | Belief-based | 3层分层贝叶斯推断 |
| **Style Engine** | Reflection | Style-aware | 风格化反思 + 锚定评估 |

```python
from agents.guru_agent_v2 import GuruAgentV2
from agents.research_team_v2 import ResearchTeamV2

buffett = GuruAgentV2(guru_id="buffett", initial_capital=10_000_000)
team = ResearchTeamV2(team_id="alpha_team", target_count=30)
```

### 📊 Factor Pipeline

```
Raw Factor → [Winsorize] → [Fill Missing] → [Neutralize] → [Standardize] → Combined Signal
```

| Stage | Methods | Description |
|-------|---------|-------------|
| **Winsorize** | MAD / Percentile / Std | 去极值处理 |
| **Fill** | Median / Mean / Industry | 缺失值填充 |
| **Neutralize** | Industry + MarketCap | 截面回归去残差 |
| **Standardize** | Z-score / Rank / MinMax | 标准化处理 |
| **Combine** | Weighted / Rank-Weighted | 多因子合成 |

### 🛡️ Five-Dimensional Risk Monitoring

```
        Fundamental
           ╱╲
          ╱  ╲
  Sentiment    Industry
         ╲    ╱
          ╲  ╱
     CapitalFlow ──── Macro
```

| Level | Trigger | Action |
|-------|---------|--------|
| 🟢 L3 | score ≥ 0.3 | 加强监控 |
| 🟡 L2 | score ≥ 0.6 | 仓位降至50% |
| 🔴 L1 | score ≥ 0.85 | 不计成本清仓 |

### 🔍 Analysis & Optimization

| Module | Function |
|--------|----------|
| **Walk-Forward** | Rolling/Expanding + Purge Gap + Multi-Window |
| **Brinson Attribution** | Industry Allocation + Stock Selection + Interaction |
| **Global Contagion** | Cross-market correlation + Volatility spillover + CoVaR |
| **Guard Pipeline** | Pre-trade checks: position limit / drawdown / cooldown / turnover |
| **EventLog** | JSONL persistence + ring buffer + subscription/query |
| **Plugin System** | Registry + Factory + auto-registration decorators |

### ♻️ Strategy Lifecycle（P-051c）

| Module | Function |
|--------|----------|
| `core/lifecycle.py` | 阶段状态机（draft → backtest → paper → gray → live → retired）+ 晋级门（Go / Kill / Hold / Recycle）+ 归档快照 + 迁移重放 |
| `core/oos.py` | OOS 绩效产出器：Walk-Forward 切窗 → 复用 `BacktestEngineV2` 跑段 → 聚合指标 / IC 衰减 → `StageEvidence` |
| `core/virtual_account.py` | 多策略虚拟子账户纯账本：`cash + reserved + Σpositions == total` 守恒 + 资金占用校验 |

**策略模板（P-051b）**：`strategies/` 提供 `grid_atr` / `trend_breakout` / `ts_momentum` / `mean_reversion` 四模板，经 `core/registry.py` 自动注册，可经 CLI / 配置按名调用。

### 🩺 Run Diagnostics（P-025）

每次回测结果 `additional_info["run_diagnostics"]` 都会记录日级异常（日循环 / 组合优化 / 订单执行三处统一汇入），按 `(阶段, 异常类型)` 分为 `data` / `execution` / `solver` / `internal` 四类：

| 字段 | 含义 |
|------|------|
| `mode` | `off` / `report`（默认）/ `raise` |
| `degraded` | 存在 `data`/`solver`/`internal` 类错误（`execution` 属业务可恢复，不计入） |
| `counts` | 按阶段计数（`day_loop` / `rebalance` / `execution`），不受明细上限影响 |
| `samples` | 最多 50 条明细（日期 / 阶段 / 类别 / 异常类名 / 截断 200 字符的消息 / 可重试标记） |
| `truncated` | 明细超过 50 条被截断 |

策略由 `BacktestConfig.day_error_mode` 控制（与 `invariant_mode` 同形）：`off` 零分配、`report` 记录并继续（默认）、`raise` 首个 `data`/`internal` 错误即抛 `ExceptionGroup`（3.11+）。另：协方差类优化方法在 `交易日数 ≤ cov_lookback` 时 `setup()` 直接抛错（不再产出 0 成交的假成功结果）。

### 🗄️ Factor_DB (Parquet · ⚠️ 骨架)

Lightweight local factor storage：`metadata.json` 存元数据 + 每因子一个 `.parquet` 文件（`pyarrow`/`fastparquet` 不可用时降级 `.csv`）：

| 能力 | 实现 |
|------|------|
| 因子存取 | `add_factor` / `get_factor` / `delete_factor` / `list_factors` |
| 元数据与检索 | `metadata.json`；`query(category/tags/ic_ir_min/author)` |
| 版本与血缘 | `FactorMetadata.version` / `parent_factors`；`get_lineage` |
| 统计回写 | `update_stats(ic_mean/ic_std/ir/half_life/turnover)` |

**能力边界**：无 SQL 查询层、无多源表（Price/Macro/Sentiment 等）、无并发写；多因子联合检索为内存过滤。SQL 查询层为**规划方向**（见 [ARCHITECTURE](docs/ARCHITECTURE.md) 缺口表与 [U-P005-1](docs/RESEARCH_p005_factor_db_alignment.md)）。

---

## 📦 Installation

### Pip

```bash
pip install .                    # 安装发行包：11 个顶层包 + factor-trading CLI
pip install ".[dev,services]"    # 开发 + 服务层
pip install -e .                 # core only（editable）
pip install -e ".[web]"          # with Streamlit dashboard
pip install -e ".[dev]"          # with dev tools (pytest, mypy, black)
```

> `pytest` 不再随必装依赖安装；源码目录内直接 `python -m pytest` 仍按 `testpaths` 生效，
> 测试环境请用 `pip install -e ".[dev]"`（或 `uv sync --all-extras`）。

### Docker (Recommended)

```bash
docker compose run --rm test
docker compose run --rm backtest
```

### uv

```bash
uv sync --all-extras
```

### Requirements

- Python 3.11+
- Core: numpy, pandas, scipy, matplotlib, seaborn
- Optimization: cvxpy
- Storage: JSON metadata + Parquet per factor (needs `pyarrow` or `fastparquet`; CSV fallback)
- Validation: pydantic
- Full list: [pyproject.toml](pyproject.toml)

---

## 🧪 Testing

Tests run headless: matplotlib uses the non-interactive `Agg` backend, which only writes
image files and never opens a window. CI sets `MPLBACKEND: Agg` at job level — do the same
locally.

### Choose the interpreter explicitly (Windows)

The project supports Python 3.11+; CI runs 3.11 / 3.12. If `python` on your PATH
resolves to another install (e.g. an Anaconda environment without the project dependencies),
pick the version explicitly:

```powershell
py -0p                        # list installed versions and their paths
py -3.12 -m pip install -e ".[dev]"
py -3.12 -m pytest            # run tests with that interpreter
```

### Run tests

```powershell
$env:MPLBACKEND = "Agg"; python -m pytest
```

```bash
MPLBACKEND=Agg python -m pytest
```

`python -m pytest` reads `testpaths = ["tests"]` from `pyproject.toml`, so no path argument
is needed. Current baseline: **1144 passed** (Python 3.12, `MPLBACKEND=Agg`).

> `python cli.py test` wraps whatever `pytest` is on PATH. If `python` is not the
> interpreter you installed into (see above), prefix the commands accordingly,
> e.g. `py -3.12 -m pytest`.

---

## 🚀 Usage Scenarios

### Single Factor Backtest

```python
from core.config import BacktestConfig, FactorConfig, OptimizerConfig, RebalanceConfig
from core.factory import create_default_engine

config = BacktestConfig(
    data_dir="./demo_data",
    factor_files=["factor_value.pkl"],
    factor=FactorConfig(winsorize_method="mad", standardize_method="zscore"),
    optimizer=OptimizerConfig(method="equal_weight", target_count=30),
    rebalance=RebalanceConfig(method="fixed", frequency="monthly"),
    initial_capital=10_000_000,
)
engine = create_default_engine(config)
engine.setup()
results = engine.run()
```

### Multi-Agent Strategy

```python
from agents.agent_framework import MultiAgentBacktestEngine
from agents.guru_agent_v2 import GuruAgentV2

engine = MultiAgentBacktestEngine(config)
engine.register_agent(GuruAgentV2(guru_id="buffett"))
engine.register_agent(GuruAgentV2(guru_id="soros"))
engine.setup()
results = engine.run()
```

> 多策略（long / short / neutral 三腿并行）请用 `agents.multi_strategy_engine.MultiStrategyEngine`：
> 构造后调 `run_sequential()` / `run_parallel(n_workers=3)` / `run_vectorized(...)`（该引擎固定按策略方向内建三条腿，无 `register_agent` API）。

### Multi-Source Fusion Analysis

```python
from analytics.multi_source_analysis import MultiSourceAnalysis

msa = MultiSourceAnalysis("market.db")
scores = msa.combine_score(
    date="2024-06-30",
    weights={"factor": 0.4, "sentiment": 0.3, "macro": 0.3},
)
```

### Batch Parameter Scan

```python
from batch_backtest.engine import BatchBacktestEngine

batch = BatchBacktestEngine(config, factor_db=db)
results = batch.run_all_factors()
comparison = batch.compare_results(results)
```

### CLI Quick Commands

```bash
# System info
python cli.py info

# Run backtest
python cli.py run --factors factor_value.pkl,factor_momentum.pkl --target-count 30

# Analyze results
python cli.py analyze --results output/portfolio.csv

# Run tests
python cli.py test --verbose

# Launch dashboard
python cli.py dashboard --port 8501
```

### Streamlit Dashboard

```bash
streamlit run web/streamlit_app/main.py
```

5-page dashboard: Overview · Backtest Runner · Factor Analysis · Risk Monitor · Performance

---

## 📁 Project Structure

```
Factor_Trading_v3.0/
├── core/                          # 核心引擎 (48 files)
│   ├── engine_v2.py               # 回测引擎 (V2 with DI)
│   ├── engine_v3_vector.py        # 向量化引擎 (high-performance)
│   ├── config.py / config_v2.py   # 配置系统 (dataclass / Pydantic)
│   ├── data.py / data_v3.py       # 数据管理器
│   ├── factor.py                  # 因子处理管道 (Pipeline + Combiner)
│   ├── portfolio.py               # 组合优化 (EqualW / MinVar / MeanVar / RiskParity)
│   ├── execution.py               # 交易执行模拟 (VWAP / TWAP / Close)
│   ├── tracker.py / pending.py    # 持仓跟踪 + 待执行订单
│   ├── rebalance.py               # 再平衡触发 (Fixed / Conditional / Hybrid)
│   ├── analytics.py               # 绩效分析 (Sharpe / Sortino / Calmar)
│   ├── attribution.py             # Brinson 归因
│   ├── walk_forward.py            # Walk-Forward 框架
│   ├── lifecycle.py               # 策略生命周期状态机 (晋级门 / 退役 / 重放)
│   ├── oos.py                     # OOS 绩效产出器 (切窗 → 回测 → 证据)
│   ├── virtual_account.py         # 多策略虚拟子账户 (纯账本)
│   ├── sizing.py / stops.py       # 仓位管理 + 止损状态机
│   ├── volatility.py              # 波动原语 (ATR / vol-target)
│   ├── metrics.py                 # 统一指标口径 (Sharpe / 回撤 / 年化)
│   ├── risk_monitor.py            # 五维风控引擎
│   ├── global_contagion.py        # 全球市场传染分析
│   ├── event_log.py               # 事件日志 (JSONL + Ring Buffer)
│   ├── guard_pipeline.py          # 风控管道 (Pre-trade checks)
│   ├── engine_plugins.py          # 插件系统
│   ├── factory.py / registry.py   # 工厂 + 注册中心
│   └── interfaces.py              # 核心接口定义
│
├── agents/                        # Multi-Agent 投研框架 (14 files)
│   ├── agent_framework.py         # Agent 基类 + 信念/信号/反思
│   ├── guru_agent_v2.py           # 投资大师 Agent (巴菲特/索罗斯/芒格/达里奥)
│   ├── research_team_v2.py        # 6角色投研团队
│   ├── hierarchical_bayesian_agent.py  # 分层贝叶斯 Agent
│   ├── multi_strategy_engine.py   # 多策略并行引擎
│   ├── strategy_allocator.py      # 策略分配器
│   ├── style_profile.py           # 风格画像
│   ├── style_reflection_engine.py # 风格化反思引擎
│   ├── assumption_monitor.py      # 假设监控
│   └── sentiment_framework.py     # 情感分析框架
│
├── strategies/                    # 策略模板 (6 files)
│   ├── grid.py / trend.py         # 网格 / 趋势突破
│   ├── ts_momentum.py / mean_reversion.py  # 时序动量 / 均值回归
│   └── base.py                    # 公共历史 / 权重工具
│
├── filter/                        # 股票池过滤器 (10 files)
│   ├── universe_filter_clean.py   # 主过滤器
│   ├── industry.py / market_cap.py # 行业/市值过滤
│   └── custom.py / extended.py    # 自定义扩展
│
├── factor_library/                # 因子库管理
├── batch_backtest/                # 批量回测引擎
├── strategy_evaluation/           # 策略评估
├── order_strategy/                # 下单策略
│
├── web/                           # Web Dashboard
│   ├── streamlit_app/             # Streamlit 5-page dashboard
│   │   ├── main.py                # Entry point + navigation
│   │   └── pages/                 # 01_Overview / 02_Backtest / 03_Factor
│   │                             # 04_Risk / 05_Performance
│   ├── server.py                  # Static HTTP server
│   ├── index.html                 # Quant Dashboard (manual HTML)
│   └── cli.html                   # CLI-style interface
├── assets/                        # 静态资源 (架构图等)
├── examples/                      # 示例脚本 (7 files)
├── tests/                         # 测试套件 (1144 tests, 124 files)
├── docs/                          # 文档（架构 / 批次台账 / 规范）
├── tools/                         # 工具脚本 (benchmark / audit / ui)
├── data/                          # 事件日志存储
├── demo_data/                     # Demo 数据
├── gurus/                         # Guru 配置 (JSON)
│
├── cli.py                         # CLI 命令行入口 (run/test/analyze/info/dashboard)
├── pyproject.toml                 # 项目配置 + 依赖
├── Dockerfile                     # Docker 支持
├── docker-compose.yml             # 一键启动
├── CHANGELOG.md                   # 版本日志
└── README.md                      # 本文件
```

---

## 📚 Documentation

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) — **架构权威文档**（替代所有旧版架构分析文件）
- [PROGRESS.md](docs/PROGRESS.md) — 批次台账与进度（P-001 ~ P-051c）
- [CODE_WIKI.md](docs/CODE_WIKI.md) — 模块级代码细节参考（部分内容基于 V1 架构，已标注需更新）
- [WALK_FORWARD_PLAN.md](docs/WALK_FORWARD_PLAN.md) — Walk-Forward 设计
- [INTEGRATION_PROPOSAL.md](docs/INTEGRATION_PROPOSAL.md) — Factor_DB 集成方案
- [BACKTEST_ENGINE_UPGRADE_PLAN.md](docs/BACKTEST_ENGINE_UPGRADE_PLAN.md) — 引擎升级方案（v4.0 规划）
- [ARCHITECTURE_ANALYSIS.md](docs/ARCHITECTURE_ANALYSIS.md) — ⚠️ 历史存档（内容已并入 ARCHITECTURE.md）

---

## 🤝 Contributing

Contributions are welcome!

Areas where help is especially welcome:
- New factor implementations
- Additional Agent styles
- Risk monitor dimensions
- Documentation improvements
- Performance benchmarks

---

## 📄 Citation

If you use this framework in your research, please cite:

```bibtex
@software{factor_trading_v3,
  author = {Factor Trading v3.0 Team},
  title = {Factor Trading v3.0: A Professional Quantitative Backtesting Framework},
  year = {2026},
  url = {https://github.com/StormstoutLau/Factor_Trading}
}
```

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Factor Trading v3.2** — 专业、模块化、可扩展的 A 股量化回测框架

</div>