# APPENDIX：UI 与功能升级可借鉴性分析（社区开源对标）

> **核验时间**：2026-11-27
> **我方现状**：库内实证（文件清单 + 主题变量 + 数据来源）
> **社区侧**：文档级核验（README / 官网 / FINOS 项目页），**未读源码**
> **用途**：给出可落地的 UI 与功能升级建议。非立项文档。

---

## 1. 我方 UI 现状（实证）

| 载体 | 规模 | 内容 | 数据来源 | 判定 |
|------|------|------|---------|------|
| `web/index.html` | **203 KB** 单文件 | 「Quant Dashboard」，暖色深色主题（`#0f0f0e` + `#6ab0a3` 青绿 + `#d97757` 橙红），JetBrains Mono + Noto Sans SC | **硬编码 demo** | 视觉尚可，数据假 |
| `web/cli.html` | **80 KB** 单文件 | CLI 文档/演示页 | 静态 | 可保留 |
| `web/streamlit_app/` | 5 页 + `main.py` | Overview / Backtest Runner / Factor Analysis / Risk Monitor / Performance；Bloomberg 风格暗色 CSS（`#0a0e1a` + `#00d4ff`） | **硬编码 demo**（G-09） | 结构完整，数据假 |
| `web/server.py` | 315 B | 9000 端口 `SimpleHTTPRequestHandler` | — | 仅静态托管 |
| `services/` | 13 模块 | FastAPI + WS Hub + auth + bus + metrics + outbox relay + 2 worker | **真实**（P-054） | 后端已就绪，**无前端消费** |
| `scripts/trace_report.py` | ~550 行 | P-061 单文件 HTML（摘要 / 热力 / 日视图 / 单票 SVG 时间轴） | **真实**（trace CSV） | **唯一接真数据的视图** |

**核心矛盾**：后端（`services/` + P-061 产物）已能提供真实数据，**前端三个载体全部是假数据或未接线**。UI 升级的第一性问题不是「换框架」，而是**接通真数据**。

---

## 2. 社区对标画像

### 2.1 FinceptTerminal（AGPL-3.0 · C++20 + Qt6 + 嵌入 Python 3.11 · 单二进制）

| 维度 | 事实 |
|------|------|
| 形态 | 原生桌面单二进制，**无 Node.js / 无浏览器运行时** |
| 模块（20+） | Dashboard / Markets / Equity Research / Trading / Portfolio / News / AI Chat / Economics / Backtesting / Algo Trading / **Node Editor** / Code Editor / **AI Quant Lab** / QuantLib Suite（18 模块）/ Screener / **Relationship Map** / Derivatives / **Surface Analytics** / Geopolitics / M&A |
| 分析 | DCF、组合优化、VaR/Sharpe、衍生品定价、固定收益 |
| AI | **37 个 agent**（巴菲特/格雷厄姆/林奇/芒格/克拉尔曼/马克斯 + 宏观 + 地缘），BYO key |
| 数据 | **100+ 连接器**（FRED / IMF / World Bank / DBnomics / AkShare / Polygon / Kraken / Yahoo / 政府 API） |
| 交易 | 加密 + 股票、paper trading、**16 券商** |
| 自动化 | **可视化 node editor** + **MCP 工具** + AI Quant Lab（ML / 因子发现 / RL） |
| 许可 | **AGPL-3.0（强 copyleft）** → 分发修改版须开源；SaaS 亦受约束 → **只可学设计，不可复制代码** |
| 维护 | 每月一版（主力在企业版），开源版承诺不删库 |

### 2.2 OpenBB（Apache-2.0 · ODP 开源 + Workspace 闭源）

| 维度 | 事实 |
|------|------|
| 定位 | **「connect once, consume everywhere」数据基础设施层** |
| 五个消费面 | Python SDK（quant）/ **Workspace UI**（analyst，闭源商业）/ **Excel Add-in** / **MCP servers（AI agent）** / **REST API** |
| 数据 | 100+ providers 归一化；本地后端 `127.0.0.1:6900` 供 Workspace 连 |
| 规模 | GitHub 约 **65k–75k stars**；SOC 2 Type II |
| 可复用 | Apache-2.0 部分可用（须保留声明）；Workspace 不可用 |

### 2.3 FINOS 系（资本市场标准件，均 Apache-2.0）

| 项目 | 能力 | 与我对位 |
|------|------|---------|
| **Perspective** | WebAssembly 列式可视化引擎：**虚拟滚动 datagrid + pivot + charts**，支持**流式 / 订单簿**结构，静态与流式统一 | 我方 DataFrame → 静态 `<table>`，无排序/筛选/虚拟滚动 |
| **Vuu** | 资本市场实时数据 UI 平台：服务端数据引擎 + 客户端高性能 grid | 我方 `services/bus.py` + WS 已有骨架，缺可视层 |

---

## 3. 可借鉴清单（按「成本 ÷ 收益」排序）

### P1｜接通真数据（关闭 G-09）—— 成本最低、收益最大

**现状**：三个前端载体全是 demo 假数据；`services/` 与 P-061 产物已就绪。

**做法**（不引入任何新框架）：
1. Streamlit 5 页的数据层改为「读 run 产物」：`trades.csv` / `portfolio_snapshots.csv` / `trace_day.csv` / `trace_order.csv` / `manifest.json`；
2. 复用 `scripts/trace_report.py` 的 `analyze()` —— **P-061 已经写好了「产物 → 结构化 payload」这一层**，Streamlit 只需渲染；
3. 增加「run 选择器」（下拉选 `outputs/<run>/`），替代硬编码；
4. `web/index.html` 保持静态展示定位（或直接删除，避免双份假数据）。

**收益**：G-09 关闭；用户第一次能在浏览器里看到**自己真实回测**的结果；不需要新依赖。

**风险**：Streamlit 的表格交互弱（无排序/筛选），先用「筛选条件 → 服务端过滤」规避。

---

### P1｜`Ctrl+K` 命令面板（学 Bloomberg / Vibe-Research）

**为什么**：Bloomberg 的核心交互不是菜单，而是**命令输入**（如 `AAPL US Equity DES`）；Vibe-Research 用 `⌘K`；Fincept 用 AI Chat。我方 P-061 单票时间轴是「按票 + 按日」的二维导航，**命令面板天然契合**。

**做法**（纯原生 JS，约 40-60 行，无依赖）：
- `Ctrl+K` 唤起 → 输入 `000001` / `2024-01-15` / `run:20261127` → 跳对应锚点；
- 候选列表由已渲染的 `trace_id` 列表生成（P-061 HTML 里已有全部 trace_id）；
- 无需后端。

**收益**：交互体验从中「滚动找」变成「直达」，是单文件 HTML 能做到的最高性价比升级。

---

### P2｜一数据层多消费面（学 OpenBB）

**现状**：`core/`（计算）→ `scripts/*.py`（离线报告）→ `services/`（在线 API）→ 前端，**四条路径各读各的**，无统一契约。

**做法**：
1. 把「run 产物」定义为唯一数据契约（P-061 的 `alignment.json` + 三 CSV 已是雏形）；
2. 所有消费面（CLI / Streamlit / trace.html / MCP）只读该契约；
3. 明确「写侧唯一」= 引擎，与 P-054 单 writer 一致。

**收益**：未来加任何视图（Web / Excel / MCP）都不需要改引擎。

**注意**：这是**架构约束**，不是代码工程；建议以文档形式落地（`docs/REPORT_CONTRACT.md`），避免抽象层膨胀。

---

### P2｜MCP 接口（学 OpenBB / Fincept）

**现状**：`services/api.py` 有 REST，无 MCP。OpenBB 把 MCP 列为**一等消费面**；TSP 也有 `mcp-server/`。

**做法**：`services/mcp_server.py`，暴露四类只读工具：
- `list_runs()` → run 列表 + 指纹 + 状态
- `get_metrics(run_id)` → 指标摘要
- `get_trace(run_id, stock=None, date=None)` → trace 行
- `check_alignment(run_id)` → residual + 一致性

**收益**：Claude Code / Cursor 可直接查回测结果，符合「AI 辅助分析但不自动决策」的定位。

**成本**：中等（需新增依赖 `mcp` 或纯 JSON-RPC 手写），建议排在 P1 之后。

---

### P2｜表格体验（学 Perspective，但**不引入**）

**现状**：`pandas.DataFrame` → 静态 HTML `<table>`（P-061 日视图 15 列 × N 行）。

**判断**：
- **Perspective**（WASM）能力最强（虚拟滚动 + pivot + 流式），但引入 WASM + 前端资产，与「单文件离线」冲突；
- **不建议**直接引入。

**折中方案**（保持单文件）：
- 表格加**原生 JS 排序 + 列筛选**（约 60 行）；
- 行数 >500 时**默认折叠 + 按日分组**（P-061 已按日分组，符合）；
- 若未来需要 pivot，再单独立项复议 Perspective。

---

### P3｜可视化流程编排（学 Fincept Node Editor）—— 建议**不做**

**理由**：我方策略是 Python 类（P-044 Protocol）+ JSON 配置（P-051b 模板），「配置即代码」已足够；node editor 需引入前端框架 + 状态管理 + 序列化格式，与「单文件离线 + 无构建链」冲突，且与 `code_hash` 可追溯性冲突（图形化后源码指纹难以稳定）。

### P3｜关系图谱（Relationship Map）—— 降级为 matplotlib

因子相关性 / 行业暴露图用现有 matplotlib 或 P-046c 的协方差矩阵即可；Web 图谱（D3/Cytoscape）收益低。

### P3｜Excel Add-in（学 OpenBB）—— 暂不做

我方数据是本地 Parquet/CSV，用户直接用 pandas 读即可；Excel 插件收益低。

### 不建议借鉴

| 项 | 原因 |
|----|------|
| Fincept 的 **C++/Qt 桌面** | 技术栈完全不匹配（我方 Python），且 AGPL 传染 |
| Fincept 的 37 个 AI agent / 地缘 / 航运 / M&A | 与量化回测定位无关 |
| Fincept 的 16 券商 / 实时行情 | 我方 P-053 已有三桥，无需外部 |
| OpenBB **Workspace**（闭源商业） | 不可复用 |
| 引入 React/Node 构建链 | 与「无前端工程、单文件离线」现有约束冲突；维护成本远超收益 |
| Lightweight Charts | **U-P061-10 已裁决不引入** |

---

## 4. 建议的三步路线

| 步 | 内容 | 成本 | 关联 |
|----|------|------|------|
| **第 1 步** | Streamlit 5 页接真数据（复用 `trace_report.analyze()` + run 选择器）+ `web/index.html` 定位收敛 | 小 | 关闭 **G-09** |
| **第 2 步** | P-061 HTML 加 `Ctrl+K` 命令面板 + 表格原生排序/筛选 | 小 | P-061 后续加固 |
| **第 3 步** | `docs/REPORT_CONTRACT.md`（单一数据契约）+ `services/mcp_server.py`（四只读工具） | 中 | 新建台账 |

**不建议**在第 1 步之前做任何框架级替换（Streamlit → React / 单文件 → SPA）：数据是假的，换框架只会把假数据做得更漂亮。

---

## 5. 一句话结论

**Fincept 与 OpenBB 的价值不在「做一个更漂亮的终端」，而在两条工程纪律：① 一个数据层、多个消费面（OpenBB）；② 模块化页面 + 命令式导航（Fincept/Bloomberg）。我方缺的不是 UI 框架，而是「真实数据 → 视图」的接线；接通之后，P-061 的单文件 HTML 加一个 `Ctrl+K` 就足以达到「个人研究工作台」的体验线。**

---

## 附：外部来源

- FinceptTerminal：`https://github.com/Fincept-Corporation/FinceptTerminal`（README「What's in the open build / Where the data comes from」）；`https://fincept.in/faq`
- OpenBB：`https://github.com/OpenBB-finance/OpenBB`（README「Open Data Platform / Workspace」）；`https://pro.openbb.co`
- FINOS Perspective：`https://perspective.finos.org`；FINOS 案例研究 PDF
- FINOS Vuu：`https://github.com/finos/vuu`
- 我方现状：`web/index.html`（203 KB）/ `web/cli.html`（80 KB）/ `web/streamlit_app/pages/01..05` / `web/server.py` / `services/*.py` / `scripts/trace_report.py`
