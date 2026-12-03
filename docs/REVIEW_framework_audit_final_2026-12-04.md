# REVIEW FINAL：对独立复核的终审确认（2026-12-04）

> **终审对象**: [REVIEW_framework_audit_recheck_2026-12-04](REVIEW_framework_audit_recheck_2026-12-04.md)（复核后 21 项：3 P1 / 9 P2 / 9 P3）
> **终审人**: 主审独立复核（反证式二次取证：读码 E3 + 运行时探针 E2 ×1 + 独立 agent 证据索引交叉印证）
> **基线**: HEAD `916825a`
> **结论**: **PASS-WITH-COMMENTS**——复核 21 项中 **20 项确认、1 项措辞修正（A-01 覆盖说法）**、**0 项升级**；**新增 2 项**。终审后 **3 P1 / 10 P2 / 10 P3（23 项）**。
> **效力**: 立项唯一有效来源为 [PROGRESS §1.4.1](PROGRESS.md)（23 项）；初版审计与复核文件保留为过程底稿。

---

## 0. 终审摘要

| 类别 | 数量 | 明细 |
|---|---|---|
| 确认复核结论 | 20 | A-02..A-21 全部维持级别与证据 |
| 措辞修正（级别不变） | 1 | A-01「abs 分支无 golden/测试覆盖」→ 修正为「golden 未覆盖；单测已执行该分支但无方向断言」 |
| 升级为 P1 | 0 | 无 |
| 新增 | 2 | **A-22**（P3，指纹含绝对路径，E2 已证）、**A-23**（P2，卖出无持仓校验，三层皆无） |
| **终审后合计** | **23** | **3 P1 / 10 P2 / 10 P3** |

**核心判断**：复核报告的降级与修正判断全部成立，无一项需要升级；复核唯一的实质性偏差是 A-01 的「覆盖」措辞——该分支**有单测执行但无方向断言**，这反而使缺陷更隐蔽（修复后无回归保护）。终审另发现一条复核未覆盖的**实盘账目防线缺失**（A-23），以及一条**指纹跨机器不可比**（A-22，已用 E2 探针实证）。

---

## 1. 终审方法

- **反证式**：对每条待确认结论先假设为假，再检索反证；仅在找不到反证时判成立。
- **证据链**：
  - E3 读码：`core/manifest.py`、`core/config.py`、`core/guard_pipeline.py`、`live/gateway.py`、`live/ledger.py`、`core/engine_v3_vector.py`、`tests/test_engine_v3.py`、`tests/test_numba_jit_performance.py`、`tests/_golden_cases.py`、`services/ws_hub.py`、`services/api.py`。
  - E2 探针（1 条）：指纹路径敏感性——构造两个仅 `data_dir/output_dir` 不同的 `BacktestConfig`，比较 `input_fingerprint`。
  - 独立 agent：反证式核验 C1/C2/C3，返回**证据索引**（未给结论），其行号与终审读码一致，作为交叉印证而非结论来源。

---

## 2. 复核结论确认表（21 项）

| ID | 复核级别 | 终审 | 依据（要点） |
|---|---|---|---|
| A-01 | P1 | **确认，措辞修正** | 见 §3.1；级别维持 |
| A-02 | P1 | 确认 | `outbox_relay.py` L69-77 / L140-154；`market_gateway.py` L85-89；`trading_worker.py` L79-80 / L147-160；`api_worker.py` L67-73 |
| A-03 | P1 | 确认 | `pyproject.toml` L87-98（两包）+ L55-56（console script 依赖未打包的 `cli`） |
| A-04 | P2 | 确认 | 四依赖零导入；tushare/akshare 仅 `scripts/fetch_universe.py` 延迟导入 |
| A-05 | P2 | 确认 | `bus.py` L118/L147/L152/L169/L183；`trading_worker.py` L43-44；`outbox_relay.py` L105 |
| A-06 | P3 | 确认 | `bus.py` L181-185 上限仅影响监控读数 |
| A-07 | P2 | 确认 | `ws_hub.py` L124-153 / `api.py` L164-187；现金重建正确，权益缺市值 |
| A-08 | P2 | 确认 | `ws_hub.py` L75-87 满队列静默丢弃且不推进 `last_seq` |
| A-09 | P2 | 确认 | `api.py` L267-274 写 `app.state.paused`，全仓无读取点 |
| A-10 | P2 | 确认 | 两默认密钥均 17 位公开常量，绕过 `ServiceSettings` 校验 |
| A-11 | P2 | 确认 | `ledger_store.py` L179 / L484-494，无 stale 检测 |
| A-12 | P2 | 确认 | `api_worker.py` L56-65 解析失败判新鲜 |
| A-13 | P3 | 确认 | `validation.py` L16-27 已披露能力边界 |
| A-14 | P3 | 确认 | `config.py` L509-512 无消费点 |
| A-15 | P3 | 确认 | `manifest.py` L49-56 / L119-125；dirty 未入指纹 |
| A-16 | P3 | 确认 | `data.py` L47 / L82-102 → 两套栈 |
| A-17 | P3 | 确认 | `tests.yml` 缺 black/覆盖率；pip 与 uv 双路径 |
| A-18 | P3 | 确认 | `trading_worker.py` L175-182 / L248 |
| A-19 | P3 | 确认 | `bus.py` 前缀 + `RedisTicketStore` `p054:ticket:` |
| A-20 | P2 | 确认 | `ws_hub.py` L131 / `api.py` L176-177 仅统计 `kind=="fill"`；`ledger.py` L179-201 公司行为产生股数变动 |
| A-21 | P3 | 确认 | `manifest.py` L99-112 环境块缺 scipy/sklearn/cvxpy |

---

## 3. 修正项

### 3.1 A-01「覆盖」措辞修正（级别不变）

复核称「`abs` 分支无 golden/测试覆盖」。终审确认：

- **golden 未覆盖**：`tests/_golden_cases.py` L167-173 使用 `top_n=n_codes`，只触发 `n_stocks <= top_n` 的 `signal > 0` 分支。
- **单测已执行该分支**：`tests/test_engine_v3.py` L24-58（100 股 / `top_n=10`）与 L169-192（500 股 / `top_n=50`）均走 `n_stocks > top_n`；`tests/test_numba_jit_performance.py` L72 / L127 直接调用 `_rebalance_kernel`，`signal = np.random.randn(...)` 含负值。
- **但无方向断言**：上述测试的断言只覆盖形状、不可买过滤与持仓数量（L107-109），**没有任何断言检验「负信号不应被买入」**。

**修正后的准确表述**：`abs` 选股分支**被单测执行但无方向语义断言**，golden 未覆盖；因此「负信号被等权买入」这一缺陷当前不会被任何测试捕获，修复后也**没有回归保护**。

**对整改的影响**：A-01 拆分为 A-01a（结果免责声明 + **先补方向断言** + 修正 `abs` 分支）与 A-01b（若统一 `signal > 0` 分支或目标仓位语义，需按 I1 走 golden 裁决）。级别维持 **P1**。

### 3.2 A-15 补充：指纹对绝对路径敏感（E2 实证）

探针（venv Python，HEAD `916825a`）：

```
BacktestConfig(data_dir=C:/x, output_dir=C:/o) vs (data_dir=D:/y, output_dir=D:/o)
→ input_fingerprint 不相等
```

原因：`build_manifest` 用 `_jsonable(cfg)`（`manifest.py` L157）把 `data_dir/output_dir` 等 `Path` 字段原样 `str()` 纳入 `_fingerprint`（L119-125），无相对化/哈希化/排除逻辑。→ 立项 **A-22**。

---

## 4. 新增项

### A-22 指纹含绝对路径，跨机器/目录不可比（P3）

**证据**：`manifest.py` L33-56（`Path → str`）、L119-125（config 原样入指纹）、L157（`_jsonable(cfg)`）、L162（仅传 `git.commit`，不含 dirty）；`config.py` L454-455（`data_dir` / `output_dir`）；E2 探针两指纹不等。

**影响**：`input_fingerprint` 声称「同一输入两次运行指纹相同」，但同一份数据在不同机器或不同挂载目录会得到不同指纹，跨机器可比性失效；同时 `data.dir` 也以绝对路径落 manifest。

**建议**：指纹内路径改为相对仓库根或仅保留数据文件 sha256 集合；manifest 仍保留绝对路径供本地排查。与 A-15、A-21 同批（manifest 小批）。

### A-23 卖出无持仓校验，网关/风控/账本三层皆无（P2）

**证据**：

1. `live/gateway.py` L259-266：仅 `request.side == "BUY"` 调用 `ledger.reserve`；SELL 分支无任何可用持仓校验（L227-228 仅禁止 `SELL_SHORT`/`BUY_TO_COVER`）。
2. `core/guard_pipeline.py`：`GuardContext.current_positions` 仅在 L40 定义、L592 构造；11 个 Guard（MaxPosition / Cooldown / Drawdown / SymbolWhitelist / Turnover / MinCash / MaxOrderValue / PriceBand / IndustryExposure / OrderRate / SelfTrade，L96-447）**无一读取该字段**。
3. `live/ledger.py` L130-132：SELL 只增加现金；`_apply_lot` L298-308 允许 `quantity` 变负，无防负持仓守卫。

**影响**：现金账户可产生负持仓。券商侧通常会拒单，但 `mock` / `terminal` 适配器与崩溃恢复回放会接受，账目与只读快照随之失真（与 A-20 叠加）。

**建议**：`gateway.submit` 对 SELL 增加 `ctx.current_positions[symbol] >= quantity` 的 fail-closed 校验；`Ledger.apply_fill` 增加负持仓 `LedgerError` 守卫；补「超卖被拒」测试。

---

## 5. 终审后汇总（23 项）

| 级别 | 项 | 计数 |
|---|---|---|
| **P1** | A-01（V3 成交语义 + 方向断言）、A-02（守护线程容错）、A-03（打包与安装态 CI） | **3** |
| **P2** | A-04、A-05、A-07、A-08、A-09、A-10、A-11、A-12、A-20、**A-23** | **10** |
| **P3** | A-06、A-13、A-14、A-15、A-16、A-17、A-18、A-19、A-21、**A-22** | **10** |

---

## 6. 放行与后续

- 文档链：**初版审计**（19 项）→ **独立复核**（21 项）→ **终审**（23 项）；[PROGRESS §1.4.1](PROGRESS.md) 为唯一有效立项表。
- 建议整改顺序：
  1. **A-01a**（先补方向断言，再修 `abs` 分支 + 结果免责声明）
  2. **A-02**（守护线程容错 + readiness）
  3. **A-03 + A-04**（打包与依赖分层，合批）
  4. **A-23**（卖出持仓校验，独立小批）
  5. **A-07 + A-20**（快照估值与公司行为，合批）
  6. **A-15 + A-21 + A-22**（manifest 小批）
- 终审**未发现需升级为 P1 的项**；但 A-01 必须在补方向断言后再改代码，否则无回归保护。

---

## 7. 边界

- 证据级别：E3 静态读码 + **E2 探针 1 条**（指纹路径敏感性）；未做实盘 / 真实 Redis / CTP 复现。
- 未覆盖：性能与内存、优化器数值精度、`agents/` 行为、Web UI 交互、数据供应商合约。
- 独立 agent 仅返回证据索引、未给结论；本文件结论由终审主审基于自身读码与探针给出。
- 行号绑定 `916825a`。

---

## 8. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-04 | 终审：确认 20 / 修正 1（A-01 覆盖措辞）/ 升级 0 / 新增 A-22、A-23；终审后 3 P1 / 10 P2 / 10 P3（23 项） |
