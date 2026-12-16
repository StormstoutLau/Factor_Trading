# CHECKLIST — P-064b：嵌套 walk-forward 增量（purge/embargo + 三类证据行 + 稳健分 + 五项发布门槛）（Step 7）

> **批次**：P-064b（P-064 三批第二批；U-1 用户裁决 2026-12-16 = B1c）
> **日期**：2026-12-16
> **状态**：**Step 7-10 完成**（2026-12-16）：Step 9 TDD 落码 20/20 passed、门禁全绿；**Step 10 独立 ADD 审计 + RULE-5 复审 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3 全落回，§12）**；终态 collect **2014** / 全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / lock exit 0 / golden **25** / 新模块覆盖 **98%**（全量未重采，E5 披露）。实测列按 RULE-1 在执行后回填（§10 / §10.1）。**已提交 `0097f7a` 并推送 `origin/master`（`eefb781..0097f7a`，2026-12-16 用户授权）**；工作区干净。
> **上游**：[DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)（Step 4 反方复审 **PASS-WITH-COMMENTS 0 P1/6 P2/8 P3 全落回**）／[IMPL_p064b](IMPL_p064b_nested_walk_forward.md)（Step 6 首轮 FAIL 1 P1/9 P2/P3 全落回 → 第 2 轮复验 **PASS 0 P1/0 P2**，§12.4）
> **基线（`eefb781`；2026-12-16 实测）**：collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175 files 0** / black **377 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit **0** / `-k golden` **25**
> **目标终态**：collect **2014**（+20）；全量 **2013 passed + 1 skipped**；mypy **176 files 0**；black **380 unchanged**（377 + 3 新 `.py`）；lint 3 kept；lock exit 0；本批 **20/20**；`core/nested_walk_forward.py` 覆盖率 ≥90%；T-R 全绿；golden **25** 零重录。
> **档案位**：T1（新 `core/nested_walk_forward.py` + `core/oos.py` 加法 + 新测试 2 文件 20 例；零新依赖/零网络/零 TSP 代码复制）。

---

## 1. 就绪检查（DoR，Step 7 现场）

| # | 检查 | 读数 | 结果 |
|---|---|---|---|
| **R1** | 上游三文档（RESEARCH / DESIGN / IMPL）均完成复审并放行 | RESEARCH_p064b Step 2 **PASS-WITH-COMMENTS**（0 P1/0 P2/4 P3 全落回）；DESIGN_p064b Step 4 **PASS-WITH-COMMENTS**（0 P1/6 P2/8 P3 全落回）；IMPL_p064b Step 6 第 2 轮 **PASS**（0 P1/0 P2；3 P3 + 3 注记全落回） | ✅ |
| **R2** | 基线可复现 | 基线 `eefb781`（P-064a 收口干净树；2026-12-16 实测）：collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175 files 0** / black **377 unchanged** / lint **3 kept** / lock exit 0 / golden **25** | ✅ |
| **R3** | 基线回归面例数 | `test_u_p051b_8` **16** / `test_p051c_oos` **11** / `test_p051c_lifecycle` **29** / `test_walk_forward` **6** / `test_p062` **16** / `test_validation_declaration` **4** + `test_a13_research_watermark` **10** / `test_walk_forward_engine` **6** / `test_p064a_fixed_n_selection` **14** + `test_p064a_negative_control` **5** / `-k golden` **25** | ✅ |
| **R4** | 无新依赖 / 无新环境变量 / 无网络 | `pyproject.toml` / `uv.lock` / `.github/workflows/` 零改动；零新依赖 | ✅ |
| **R5** | 接口签名与落点可核对 | IMPL §4 接口 16 项（新模块 15 + `core/oos.py` 1）+ §3 代码块；Step 6 复审已核实 `MetricsResult` 8 字段、`TradeLog.get_trades_df` 8 列、`engine.executor.trade_log`、`additional_info["execution_stats"]["total_trades"]`、`_segment`/`_chain_segments` 口径、`BacktestAdapter.views_from_data` 签名 | ✅ |
| **R6** | 范围守卫已知 | N-1..N-8 命令化（IMPL §9 = DESIGN §9 逐字一致，含机械检查命令） | ✅ |
| **R7** | 文档链齐备 | 四文档（RESEARCH_p064b / DESIGN_p064b / IMPL_p064b / 本文件）+ RESEARCH_p064 §1.4 + PROGRESS §3.167 互相引用 | ✅ |

---

## 2. 实施项验收（C-1..C-4）

| # | 验收项（DoD） | 证据出口 | 实测 |
|---|---|---|---|
| **C-1** | `core/nested_walk_forward.py` 新建（≈520 行）：`NestedWalkForwardError` / `PurgedWalkForwardWindow` / `PurgedWalkForwardSplitter` / `EvidenceKind` / `FoldEvidence` / `FoldSkip` / `robust_score` / `NestedReport` / `ReleaseGateInput` / `ReleaseGateCriteria` / `ReleaseDecision` / `evaluate_release_gate` / `FoldEvaluation` / `run_nested_walk_forward` / `BacktestFoldEvaluator`（15 接口）；依赖方向仅 stdlib + numpy + pandas + `core.oos`/`core.metrics`/`core.strategy`/`core.interfaces`（TYPE_CHECKING）；无 `batch_backtest`/`core.lifecycle`/`core.validation`/`core.trials`/`core.engine_v2` import | 文件存在 / grep import / T-1..T-14 / T-16 / N-1 / N-8 | ✅（见 §10） |
| **C-2** | `core/oos.py` 加法（+45/−15 预估）：`_execute_engine(dm, weights, *, initial_capital=..., include_trades=False)` 抽出旧 `run_engine` 逻辑；`run_engine_with_trades(dm, weights, *, initial_capital=...) -> tuple[pd.Series, pd.DataFrame]`；`_extract_trades(engine)`（空/无 executor → 8 列空表；非 DataFrame → `LifecycleError`）；旧 `run_engine` 委托 `include_trades=False`（不触碰 executor/trade_log，返回值/异常/数值逐字不变）；`evaluate_strategy`/`to_evidence`/`_segment`/`_chain_segments` 零改；`__all__` 增 `run_engine_with_trades` | `git diff -- core/oos.py` / T-15 / T-R2 | ✅（见 §10） |
| **C-3** | 新测试 2 文件 20 例（文件 A `tests/test_p064b_nested_walk_forward.py` 16 例 T-1..T-16 + 文件 B `tests/test_p064b_release_gate.py` 4 例 T-17..T-20）全绿 | `pytest tests/test_p064b_nested_walk_forward.py tests/test_p064b_release_gate.py -q -p no:cacheprovider` | ✅（见 §10） |
| **C-4** | 文档收口：IMPL_p064b / CHECKLIST_p064b / CHANGELOG / CODE_WIKI / PROGRESS / RESEARCH_p064 §1.4 | diff（DOC1..DOC4） | ✅（见 §10.1/§12） |

---

## 3. 不变式验收（INV-1..INV-12）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **INV-1** | 新 splitter 折间零重叠：任意 `window[i].test_dates` 与 `window[j].train_dates`（j≠i）不相交；任意两折 test 不相交；`train_dates/test_dates` 是输入 `dates` 精确切片（非单调/重复日期拒绝） | T-1 / T-2 / T-12 | ✅（见 §10） |
| **INV-2** | purge/embargo 精确：窗内 `test_start_idx - train_end_idx - 1 == purge_gap`；下一折 `train_start_idx >= 前一折 test_end_idx + 1 + embargo`；`step_size < min_step` → `NestedWalkForwardError`；`method != "rolling"` → 抛错 | T-1 / T-2 / T-3 | ✅（见 §10） |
| **INV-3** | 嵌套隔离（orchestrator 协议边界）：inner windows 仅基于 `outer_window.train_dates`；每个 inner 窗 train/test ⊆ outer train（与 outer test 零交集）；传 evaluator 的 inner window 不含 outer test/未来日期；默认评估器全样本切片边界披露（O-1） | T-11 / T-12 / T-14 | ✅（见 §10） |
| **INV-4** | outer test 仅一次：每个 outer fold selected 行来自所选候选的一次缓存评估；同候选同折 evaluate 最多 1 次（键含 `candidate_id`）；cross 仅其他折胜出候选、不重复同折胜出者；benchmark 独立不占名额 | T-7 / T-8 / T-9 / T-12 | ✅（见 §10） |
| **INV-5** | 稳健分：`robust_score` 仅接受有限值与合法权重（len 2、非负、和≈1 容差 1e-9）；公式 `w_med*median + w_worst*min`（偶数中位取均值、worst=min）；空→None；非法（bool/非数值/NaN/Inf/负权重/和≠1）→ `NestedWalkForwardError` | T-4 / T-7 / T-14 | ✅（见 §10） |
| **INV-6** | 证据完整性/诚实：每个 outer fold 恰一条 selected 行；`FoldEvidence` 跨字段约束 `(metrics is None) == (skipped_reason != "")` 且 `metrics is None` 时 `trades is None`；`_interpret` 跳过/过短/无效指标统一 `trades=None`；cross/benchmark 跳过保留原因；`to_dict()` 固定 8 键、缺失 metrics 为 `None`、非有限 metrics 抛错 | T-5 / T-6 / T-10 | ✅（见 §10） |
| **INV-7** | 聚合一致：`aggregate` 仅由 selected 有效折 pv 段按 fold 升序串联（段首归一、跳过首点，同 `_chain_segments` 口径）；`valid_folds`=selected 有效折数；`positive_folds`=total_return>0；`total_trades` 仅全部 selected 有效折 trades 非 None 时求和，否则 None；cross/benchmark 不影响这些字段 | T-7 / T-8 / T-9 / T-16 | ✅（见 §10） |
| **INV-8** | ReleaseGate：五项比较全部 inclusive；`valid_folds==0` 时 ratio None，reasons 精确含 `("valid_folds","positive_fold_ratio")` 在前并按需追加其余；None/NaN/Inf/负回撤 fail-closed；reason 顺序 `valid_folds`→`positive_fold_ratio`→`oos_sharpe`→`oos_max_drawdown`→`trades`；`passed == (reasons==())`；criteria 可覆盖；`ReleaseDecision.to_dict()` 非有限归一 None | T-16 / T-17 / T-18 / T-19 / T-20 | ✅（见 §10） |
| **INV-9** | 旧契约零回归：`core/oos.py` 旧 `run_engine` 签名/返回/异常/数值不变（L2 11 例）；`OOSReport` 9 字段 / `StageEvidence` 11 字段 / `ReadinessCriteria` 7 参 / `WalkForwardSplitter` 6 例 / 声明/水印 / ledger 16 例 / golden 25 全保；禁改核心文件零 diff | T-R1..T-R9 / N-2 / N-7 | ✅（见 §10） |
| **INV-10** | 确定性：候选选择平分按声明顺序（strict `>`）；窗口按 `window_index` 升序；evidence 顺序 selected→cross→benchmark，组内 fold 升序 / candidate 声明顺序；同输入报告/决策逐位可复现 | T-7 / T-11 / T-20 | ✅（见 §10） |
| **INV-11** | 依赖方向/隔离：新模块仅 import stdlib + numpy + pandas + `core.oos`/`core.metrics`/`core.strategy`/`core.interfaces`（TYPE_CHECKING）；不直接 import `batch_backtest`/`core.lifecycle`/`core.validation`/`core.trials`/`core.engine_v2`；零新依赖/零网络/零仓库 I/O（临时目录由 `run_engine_with_trades` 管理） | grep import / N-3 / G6 | ✅（见 §10） |
| **INV-12** | 契约锁与范围：`core/oos.py` 仅加法（`run_engine_with_trades` + 内部委托）；不改 `evaluate_strategy`/`to_evidence`；P-064c 语义零混入；TSP 代码零复制；P-064a `ConfirmationLedger`/`HypothesisSpec` 不接线（D-14）；`code_hash` 等 provenance 不在本批 | N-1..N-8 / L1..L10 | ✅（见 §10） |

---

## 4. 测试验收（T-1..T-20）

**文件 A** `tests/test_p064b_nested_walk_forward.py`（16 例）：

| # | 验收项 | 断言要点（详见 DESIGN §7 / IMPL §5） | 实测 |
|---|---|---|---|
| **T-1** | splitter 正常几何 | 300 交易日、`60/20/5/5`：窗数、首窗起止、purge 索引步 5、下折 train start = `prev.test_end+1+embargo`、相邻折零交集、`train_dates`/`test_dates` 与输入切片逐位一致 | ✅（见 §10） |
| **T-2** | splitter 参数非法 | 非单调/重复日期、size<=0、purge/embargo 负、bool、`method="expanding"`、`step_size < min_step` → `NestedWalkForwardError` | ✅（见 §10） |
| **T-3** | splitter 默认值/尾部/边界 | 默认 `252/63/5/5`；`n=84`→0 窗/tail=84/`insufficient_dates`；`n=85`→1 窗/tail=0/`""`；`n=90`→1 窗/tail=5/`tail_too_short`；空日历 0 窗 `""`；`get_n_splits`/`get_window`（越界 `IndexError`） | ✅（见 §10） |
| **T-4** | `robust_score` | 奇数/偶数 median、min worst、公式 0.6/0.4、自定义权重、空→None、非有限值/错误权重（长度/负/和≠1/NaN/bool）→ `NestedWalkForwardError` | ✅（见 §10） |
| **T-5** | `FoldEvidence`/`EvidenceKind` | kind 字符串/枚举归一；非法 kind/fold/trades(bool/负)/metrics 报错；跨字段约束（metrics None ⇔ skipped_reason 非空且 trades None；metrics 非 None 时 candidate_id 非空）；`to_dict()` 固定 8 键、metrics None 保持 None（非 0）、有 metrics 为 8 字段 dict | ✅（见 §10） |
| **T-6** | `NestedReport` 属性与序列化 | selected/cross/benchmark/skip 证据 + `global_skips`：`selected_evidences`、`valid_folds`、`positive_folds`、`positive_fold_ratio`（0 有效→None）、派生 `skipped_folds`（selected 跳过行按 fold 升序 + global_skips，无重复存储）、`to_dict()` 键集与 `FoldSkip` 映射、非有限 aggregate 序列化抛 `NestedWalkForwardError`、`evaluate_release_gate()` 委托 | ✅（见 §10） |
| **T-7** | orchestrator happy path | 2 outer × 2 inner × 2 候选（synthetic evaluator）：最佳候选 selected；selected 行 metrics/trades；`aggregate` 链式 total_return；`robust_score` 公式；`total_trades` 求和；valid/positive/ratio；positive 用 `total_return>0` 与 `sharpe>0` 分离夹具；部分 trades=None → `total_trades=None`；无 cross/benchmark | ✅（见 §10） |
| **T-8** | cross 补评与缓存去重 | 3 outer 折使折 0/1 胜出不同候选 c1/c2：cross 行仅其他折胜出候选、按候选声明顺序、同折胜出者不重复、cross 不影响 aggregate/robust/valid/total_trades；evaluate 调用计数（同候选同折一次；不同候选/内外层缓存键隔离） | ✅（见 §10） |
| **T-9** | benchmark | `benchmark_id` 每 outer 折一行 BENCHMARK；不影响 inner 选择、valid/aggregate/robust/total_trades/gate；跳过时 metrics=None + 原因保留；benchmark id 与候选重复被拒 | ✅（见 §10） |
| **T-10** | skipped folds | inner 无窗 → selected 跳过行 `insufficient_inner_windows`（`skipped_folds` 派生可见）；全部候选 inner 跳过 → `no_valid_candidate`；winner outer 跳过 → `window_too_short`/自定义原因；非有限 pv（NaN）→ `invalid_metrics`；跳过行统一 `trades=None`；report valid=0、aggregate/robust/total_trades None、to_dict metrics None | ✅（见 §10） |
| **T-11** | orchestrator 校验/确定性 | 候选空/重复/非 str、selector 非法、evaluate 返回非 FoldEvaluation、evaluator 异常传播、outer 无窗 → `insufficient_outer_windows`（`global_skips`/`skipped_folds` 含 `FoldSkip(None, ...)`）、inner 窗含 outer test 日期 → 报错、平局按声明顺序、`selector="total_return"` 可用、evaluate 返回非 Series pv → `NestedWalkForwardError` | ✅（见 §10） |
| **T-12** | 泄漏/透视断言（synthetic） | evaluator 记录每折收到 window 日期集合：inner train/test ⊆ outer train、与所有 outer test 零交集；每 outer 折仅对 winner 请求 outer 评估（除 cross/benchmark）；不规则交易日历窗口日期严格来自输入（非 `freq="B"` 重建） | ✅（见 §10） |
| **T-13** | `BacktestFoldEvaluator` 单元 | 未知候选/空 `strategies`/非法键/`min_history` 校验、样本不足报错、自定义 `signal` 实际使用；monkeypatch 目标 `core.nested_walk_forward.run_engine_with_trades` 返回固定 pv + trades_df：切片（左锚点/预热 clamp）、pv 索引不一致报错、trades 按 test 窗口过滤、空 trades_df→0、非空缺 date 列报错、每候选只运行一次（缓存 parsed trade_dates） | ✅（见 §10） |
| **T-14** | 端到端真实集成 | 合成 dm 180 日 × 6 标的；outer `50/20/2/2`（2 折）、inner `20/10/2/2`（每外折 1 折）、**`min_history=5`**（warmup=6，inner test idx 22–31 有效）、2 个简单等权策略；selected metrics 有限、trades 非负、aggregate 有限、robust_score 等于公式、`evaluate_release_gate` 跑通、`json.dumps(report.to_dict(), allow_nan=False)` 成功；真实 `run_engine` 路径未回归 | ✅（见 §10） |
| **T-15** | `run_engine_with_trades` 对拍 | 同 dm/weights/capital：pv 与 `run_engine` 逐位相等；trades_df 8 列且行数与 `additional_info["execution_stats"]["total_trades"]` 一致（wrapper 捕获）；monkeypatch `core.oos._extract_trades` 断言旧 `run_engine` 不调用、with_trades 调用；旧 `run_engine` 返回仍 Series；非法 capital 仍 `LifecycleError` | ✅（见 §10） |
| **T-16** | gate 与报告联动 | synthetic evaluator 构造 3 折中 2 折有效且 2 折正收益；`report.evaluate_release_gate()` 默认/自定义 criteria 通过/失败、reasons 顺序正确、cross/benchmark 不改变判定；override `min_valid_folds=3` 后失败 | ✅（见 §10） |

**文件 B** `tests/test_p064b_release_gate.py`（4 例）：

| # | 验收项 | 断言要点（详见 DESIGN §7 / IMPL §5） | 实测 |
|---|---|---|---|
| **T-17** | Criteria/Input 校验与默认值 | 默认值精确（2, 2/3, 0.5, 0.25, 60）；非法 bounds/负值/bool/`trades<0`/positive>valid → `NestedWalkForwardError` | ✅（见 §10） |
| **T-18** | 五项 inclusive 边界 + valid=0 | 恰好等于阈值通过；低于/高于各失败；`valid_folds=0` → ratio None 且 `reasons == ("valid_folds","positive_fold_ratio")`（其余三项给通过值）；`valid_folds>0, positive=0` 仅单 reason；固定顺序 | ✅（见 §10） |
| **T-19** | fail-closed | `oos_sharpe=None/NaN/inf`、`oos_max_drawdown=None/NaN/负/超限`、`trades=None/低于` → 对应失败；`passed == (reasons==())`（负 trades 属构造期错误，归 T-17） | ✅（见 §10） |
| **T-20** | 自定义 criteria + JSON 安全 | 自定义 criteria 覆盖；`ReleaseDecision.to_dict()` None 保持 None、NaN/Inf 归一 None、`json.dumps(..., allow_nan=False)` 成功 | ✅（见 §10） |

**夹具**：全部 `tmp_path` + `tests/_synth_fixture.py` 合成价格/因子（不读仓内 `data/`）；T-14 不依赖零成本/具体正负收益。

---

## 5. 契约锁验收（L1..L10）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **L1** | U-P051b-8 `test_u_p051b_8_trials_multiple_testing.py` 16 例（`core/trials.py` 零改） | T-R1 | ✅（见 §10） |
| **L2** | `test_p051c_oos.py` 11 例（`core/oos.py` 加法不改旧行为） | T-R2 + `git diff` | ✅（见 §10） |
| **L3** | `test_p051c_lifecycle.py` 29 例（`core/lifecycle.py` 零改；新 ReleaseGate 独立） | T-R3 | ✅（见 §10） |
| **L4** | `test_walk_forward.py` 6 例（`core/walk_forward.py` 零改） | T-R4 | ✅（见 §10） |
| **L5** | `test_validation_declaration.py` 4 例（`core/validation.py` 零改，O-5） | T-R6 | ✅（见 §10） |
| **L6** | `test_a13_research_watermark.py` 10 例（零改） | T-R6 | ✅（见 §10） |
| **L7** | `test_p062_search_trial_registration.py` 16 例（`core/trial_ledger.py` 零改） | T-R5 | ✅（见 §10） |
| **L8** | golden 25 零重录（`test_golden_baseline.py` 9 + `-k golden` 25） | T-R9 / G9 | ✅（见 §10） |
| **L9** | `test_walk_forward_engine.py` 6 例（`core/walk_forward_engine.py` 零改） | T-R7 | ✅（见 §10） |
| **L10** | P-064a 两测试文件 19 例（`core/selection.py`/`core/negative_control.py` 零改） | T-R8 | ✅（见 §10） |

---

## 6. 回归与门禁（T-R / G）

| # | 项 | 目标 | 实测 |
|---|---|---|---|
| **T-R1** | `test_u_p051b_8_trials_multiple_testing.py` | 16 passed | ✅（见 §10） |
| **T-R2** | `test_p051c_oos.py` | 11 passed | ✅（见 §10） |
| **T-R3** | `test_p051c_lifecycle.py` | 29 passed | ✅（见 §10） |
| **T-R4** | `test_walk_forward.py` | 6 passed | ✅（见 §10） |
| **T-R5** | `test_p062_search_trial_registration.py` | 16 passed | ✅（见 §10） |
| **T-R6** | `test_validation_declaration.py` 4 + `test_a13_research_watermark.py` 10 | 14 passed | ✅（见 §10） |
| **T-R7** | `test_walk_forward_engine.py` | 6 passed | ✅（见 §10） |
| **T-R8** | `test_p064a_fixed_n_selection.py` 14 + `test_p064a_negative_control.py` 5 | 19 passed | ✅（见 §10） |
| **T-R9** | `-k golden` | 25 passed 零重录 | ✅（见 §10） |
| **G1** | collect | **2014**（1994+20） | ✅（见 §10） |
| **G2** | 本批两测试文件 | **20 passed** | ✅（见 §10） |
| **G3** | 全量 pytest | **2013 passed + 1 skipped** | ✅（见 §10） |
| **G4** | mypy CI 全串 | **176 files 0**（175+1） | ✅（见 §10） |
| **G5** | black `--check .`（锁定 26.5.1） | **380 unchanged**（377+3 新 `.py`） | ✅（见 §10） |
| **G6** | lint-imports | **3 kept, 0 broken** | ✅（见 §10） |
| **G7** | `uv lock --check` | **exit 0** | ✅（见 §10） |
| **G8** | 覆盖率 | `core/nested_walk_forward.py` ≥90%（全量不重采则披露） | ✅（见 §10） |
| **G9** | golden | **25** 零重录 | ✅（见 §10） |

---

## 7. 范围守卫（N-1..N-8）

| # | 验收项 | 命令（与 DESIGN §9 / IMPL §9 逐字一致） | 实测 |
|---|---|---|---|
| **N-1** | 不实现 P-064c（M4 N_eff / M5 MCS·SPA / M6 e-process·online FDR / M8 组织门禁 / PBO·CSCV） | 新源码 grep `\bn_eff\b|\bmcs\b|\bspa\b|e-process|online_fdr|\bpbo\b|\bcscv\b` → 0；`core/trials.py` diff 空 | ✅（见 §10） |
| **N-2** | 不改既有核心行为 | `git diff --name-only -- core/walk_forward.py core/walk_forward_engine.py core/lifecycle.py core/validation.py core/trials.py core/engine_v2.py core/lookahead.py core/metrics.py core/strategy.py core/selection.py core/negative_control.py core/trial_ledger.py batch_backtest/` → 空；`core/oos.py` diff 限定 `run_engine_with_trades` + 内部 `_execute_engine(..., include_trades=...)` 委托（旧 API 签名/行为零改） | ✅（见 §10） |
| **N-3** | 零新依赖/零网络 | `git diff -- pyproject.toml uv.lock .github/workflows/` 空；新源码 grep `\brequests\b|\bhttpx\b|\bopenai\b|\banthropic\b|urllib\.request` → 0 | ✅（见 §10） |
| **N-4** | 不复制 TSP 代码 | 新源码无 TSP 标识/无外部代码粘贴（仅仓内复用 `core.oos`/`metrics`/`strategy`） | ✅（见 §10） |
| **N-5** | 声明/水印/P-064a 不夹带修复 | `core/validation.py` 零 diff；`core/selection.py` 零 diff；`O-P064a-3`/`O-4..O-6` 未修（仅文档引用） | ✅（见 §10） |
| **N-6** | 改动面限定 | `git status --porcelain` 仅 `core/nested_walk_forward.py`、`core/oos.py`、两份新测试、文档（IMPL/CHECKLIST/CHANGELOG/CODE_WIKI/PROGRESS/RESEARCH_p064 状态） | ✅（见 §10） |
| **N-7** | 旧契约/测试零改 | L1-L10 全部既有测试文件零 diff；`-k golden` 25 零重录 | ✅（见 §10） |
| **N-8** | 禁止空壳/占位实现 | 新模块无 `pass` 占位/TODO 主路径；所有公开函数有真实逻辑（Test 覆盖） | ✅（见 §10） |

---

## 8. 文档与提交（DOC）

| # | 验收项 | 证据出口 | 实测 |
|---|---|---|---|
| **DOC1** | `CHANGELOG.md` 追加 P-064b 条目 | diff | ✅（见 §10.1/§12） |
| **DOC2** | `docs/CODE_WIKI.md` 增补 `core/nested_walk_forward.py` / `run_engine_with_trades` 等条目 | diff | ✅（见 §10.1/§12） |
| **DOC3** | `docs/PROGRESS.md` §1.4 P-064b 行翻 Step 9-10 完成 + §3.167 追加 Step 7-10 记录；`docs/RESEARCH_p064_selection_bias_mechanisms.md` §1.4 状态同步 | diff | ✅（见 §10.1/§12） |
| **DOC4** | 四文档头部状态收口（RESEARCH_p064b / DESIGN_p064b / IMPL_p064b / CHECKLIST_p064b） | diff | ✅（见 §10.1/§12） |
| **DOC5** | 提交状态：**已提交 `0097f7a` 并推送 `origin/master`**（2026-12-16 用户授权；零夹带） | `git status` / 对话记录 | ✅（见 §10.1/§12） |

---

## 9. 实施偏差预登记（DV）

| # | 预测 | 触发 / 处置 |
|---|---|---|
| **DV-1** | S1 红态可能是 2 collection errors 或 1 error + 空收集 | 按实际输出记录，不改预期（同 P-064a DV-1） |
| **DV-2** | T-14 真实集成夹具运行时间/快照数量差异 | 夹具 180 日×6 标的、2 折×1 内折×2 策略；若超时改 120–160 日/5–6 标的并记 DV；不改断言口径 |
| **DV-3** | `run_engine_with_trades` 的 `engine.executor` 属性/交易 df 行为与设计假设偏差 | Step 9 实测；若属性名不同以实际为准并同步 IMPL/DESIGN；T-15 对拍兜底 |
| **DV-4** | T-20 `ReleaseDecision.to_dict` 对 NaN/Inf 归一细节 | 若实现选择保留原始值会破 `allow_nan=False`；按 DESIGN 归一 None；若发现测试边界差异补 DV |

---

## 10. 实测记录（2026-12-16 Step 9-10 回填）

> 按 RULE-1 禁预填：以下读数均在 Step 9 执行后回填（Step 10 修复后复跑见 §10.1）。

- **S0 基线确认**：基线 `eefb781` 干净树读数见头部 R2（collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175·0** / black **377** / lint **3 kept** / lock exit 0 / golden **25**）；Step 9 开工时 `git status --short` 仅既有 docs 改动。
- **S1 红态（先落两测试文件、未落实现）**：`pytest tests/test_p064b_nested_walk_forward.py tests/test_p064b_release_gate.py -q -p no:cacheprovider` → **2 errors / 0 collected / exit 2（1.06s）**（`ModuleNotFoundError: No module named 'core.nested_walk_forward'` ×2，DV-1 吻合）。
- **S2/S3 绿态（落码后）**：首跑 11 failed / 9 passed（本地迭代：`FoldEvidence` 跨字段判等写反、T-1 测试索引写法错误、T-14 `pv` 索引与设计假设不一致触发 DV-3）；修正实现/测试后 **20 passed in 13.76s**（最终）。
- **DV-3 实际登记**：真实引擎 `run_engine_with_trades` 返回的 `pv` 在末交易日追加一条重复快照（180 日夹具实测 `len(pv.index)=181`，尾部两项均 `2023-09-08`）→ `_prepare` 校验改为「单调递增 + 前 `len(dates)` 项逐位等于 `trade_dates` + 尾部仅允许等于末日的重复」；T-13 增尾部重复用例、T-15 增索引断言；DESIGN §3.5/§7、IMPL §3.2/§5/DV-3 已同步。
- **落码落盘**（`git status --porcelain`；行数实测）：`core/nested_walk_forward.py` **989** 行（预估 ≈520，含校验与文档串）；`core/oos.py` **+71/−8**（`git diff --numstat`；预估 +45/−15，仅加法出口 + 内部委托）；`tests/test_p064b_nested_walk_forward.py` **1774** 行 / 16 例；`tests/test_p064b_release_gate.py` **332** 行 / 4 例。
- **门禁读数（E1）**：
  - **G1** collect：`collected 2014 items`（1994+20）✅
  - **G2** 本批：**20 passed**（13.76s；带覆盖 13.31s）✅
  - **G3** 全量：`pytest tests/ -q -p no:cacheprovider` → **2013 passed, 1 skipped, 416 warnings in 396.17s（0:06:36）**（exit 0；1 skip 为既有 numba `importorskip`；1993+20）✅（首次与并发测试同跑曾出现一次 pytest `INTERNALERROR`（test_p059_metamorphic 单测 17 passed），独立重跑全绿，以本次为准）
  - **G4** mypy CI 全串：`Success: no issues found in 176 source files` ✅（175+1）
  - **G5** black：`380 files would be left unchanged`（锁定 26.5.1；377+3）✅
  - **G6** lint-imports：`Contracts: 3 kept, 0 broken.`（Analyzed 100 files, 216 dependencies）✅
  - **G7** `uv lock --check`：`Resolved 124 packages` exit 0 ✅
  - **G8** 覆盖率（`--cov=core.nested_walk_forward`，本批两测试文件）：**96%**（554 stmts / 21 miss：66-67, 97, 152, 260, 262, 452, 455, 512, 514, 519, 532, 598, 625, 629, 631, 707, 710, 953, 958, 967）≥90% ✅（全量覆盖率未重采，E5 披露）
  - **G9** golden：`-k golden` → **25 passed, 1989 deselected**（18.85s，零重录）✅
- **回归 T-R（E1）**：合并命令 `test_u_p051b_8 16 + test_p051c_oos 11 + test_p051c_lifecycle 29 + test_walk_forward 6 + test_p062 16 + test_validation_declaration 4 + test_a13_research_watermark 10 + test_walk_forward_engine 6 + test_p064a_fixed_n_selection 14 + test_p064a_negative_control 5` → **117 passed in 151.88s**（全部零失败/零改）；golden 25 见 G9。
- **范围守卫（E1，含 untracked 源/测文件）**：N-1 词边界 grep（`n_eff|mcs|spa|e-process|online_fdr|pbo|cscv`）→ **0**；N-2 `git diff --name-only -- <12 禁改路径>` → **空**，`core/oos.py` 仅 `_execute_engine`/`_extract_trades`/`run_engine_with_trades` 加法 + 旧 `run_engine` 委托；N-3 `git diff -- pyproject.toml uv.lock .github/workflows/` → **空**、网络/LLM grep → **0**；N-4 新源码无 TSP 标识/粘贴；N-5 validation/selection/negative_control 零 diff；N-6 `git status --porcelain` = `core/oos.py`(M)、`core/nested_walk_forward.py`(新)、两份新测试(新)、4 份 P-064b 文档(新)、`docs/PROGRESS.md`(M)、`docs/RESEARCH_p064_selection_bias_mechanisms.md`(M)（Step 10 文档收口追加 `CHANGELOG.md`(M)、`docs/CODE_WIKI.md`(M)）；N-7 既有测试文件零 diff + golden 25 零重录；N-8 新模块无 `pass`/TODO/NotImplemented 主路径（grep 0）→ 全部通过。
- **测试质量**：20/20 通过；T-8 断言 evaluate 调用恰 12 次全不重复（含 `candidate_id` 缓存键隔离）；T-10 覆盖 `insufficient_inner_windows`/`no_valid_candidate`/`invalid_metrics`/`custom_skip`/`window_too_short`/`trades=None`；T-12 不规则日历断言 inner ⊆ outer train 且与所有 outer test 零交集、gamma 从未 outer 评估；T-15 对拍旧/新 pv 逐位相等 + `execution_stats.total_trades` 行数一致；T-18/T-19 边界/fail-closed。
- **DV 实际登记**：DV-1（S1 确为 2 errors/0 collected/exit 2）；DV-2（T-14 未超时，夹具保持 180 日×6 标的/2 策略）；DV-3（触发并已处置，见上）；DV-4（T-20 归一行为按设计实现，无额外边界差异）。

### 10.1 最终复跑（Step 10 修复后，2026-12-16）

- **本批**：**20 passed**（无覆盖 8.71s；带覆盖 18.16s）✅
- **全量**：`pytest tests/ -q -p no:cacheprovider` → **2013 passed, 1 skipped, 416 warnings in 416.97s（0:06:56）**（exit 0；1 skip 为既有 numba `importorskip`）✅
- **golden**：`-k golden` → **25 passed, 1989 deselected in 22.52s**（零重录）✅
- **门禁复测**：collect **2014**（4.27s）；mypy **176 files 0**；black **380 files unchanged**（锁定 26.5.1）；lint-imports **3 kept, 0 broken**（Analyzed 100 files, 216 dependencies）；`uv lock --check` exit 0（Resolved 124 packages）✅
- **T-R**：合并 10 文件 → **117 passed in 200.31s** ✅
- **覆盖率**：`core/nested_walk_forward.py` **98%**（580 stmts / 13 miss：66-67, 97, 152, 260, 262, 450, 554, 633, 742, 745, 988, 993）≥90% ✅（全量覆盖率未重采，E5 披露）
- **落码终态行数**：`core/nested_walk_forward.py` **1029** 行；`core/oos.py` **+71/−8**（`git diff --numstat`）；`tests/test_p064b_nested_walk_forward.py` **1960** 行 / 16 例；`tests/test_p064b_release_gate.py` **393** 行 / 4 例。
- **结论**：Step 10 修复后终态全绿，与 Step 9 通过数一致；G1..G9 / T-R 终态读数以本小节为准。

---

## 11. Step 8 一致性校验（2026-12-16 执行完毕）

> 执行时点：四份文档（RESEARCH_p064b / DESIGN_p064b / IMPL_p064b / 本文件）全部完稿后独立 pass 执行（v1.1，未在实现前预填结论）。

- **四文档交叉一致**：
  - RESEARCH_p064b（E3 24 条 / E2 P01-P05 / 外部来源 10 行含 9 T1+1 T3 / K-1..K-7 / G-1..G-12 / B-1..B-9 / U-P064b-1..11 / §11 Step 2 PASS）→ DESIGN_p064b 全部承接：B-1a/B-2a/B-3a/B-4a/B-5a/B-6a/B-7a/B-9a 落为 D-1..D-14（B-8 按 D-14 延后）；U-P064b-1..11 映射表（DESIGN §4）；T3 红线（K-7/D-11/契约行）。
  - DESIGN_p064b（D-14 / INV-12 / 接口 16 / T-20 / L10 / R-8 / N-8 / O-5）→ IMPL_p064b（C-1..C-4 / S0-S4 / 接口 16 项逐项对齐 §4 / 低效 10 行 / DV-1..DV-4 / N-1..N-8 与 DESIGN §9 逐字一致 / §10 版本核验表）→ 本 CHECKLIST（§2 C-1..C-4 / §3 INV-12 / §4 T-20 / §5 L10 / §6 T-R9 + G9 / §7 N-8 / §8 DOC5 / §9 DV-4）。
  - RESEARCH_p064 §1.4 子批边界 / PROGRESS §1.4 P-064b 行 / DESIGN O-4（U-P064a-1 延后且触发条件收窄）三处一致。
- **机械检查（计数）**：
  - DESIGN 表行 **57** = D14 + INV12 + L10 + N8 + O5 + R8；DESIGN T 列表 **20**；
  - IMPL C **4** + DV **4** + N **8** + S **5** = 21；
  - 本 CHECKLIST 匹配行 **100** = 章节标题 12 + 表行 88（R7 + C4 + INV12 + T20 + L10 + T-R9 + G9 + N8 + DOC5 + DV4）。
- **基线/目标算术**：1994 + 20 = **2014**；1993 + 20 = **2013**（+1 skipped）；175 + 1 = **176**；377 + 3 = **380**（1 新模块 + 2 新测试）；本批 **20/20**（16+4）；golden **25** 零重录；lint **3 kept**；lock exit 0 —— 四文档逐字一致。
- **术语一致**：`PurgedWalkForwardSplitter` / `PurgedWalkForwardWindow` / `EvidenceKind` / `FoldEvidence` / `FoldSkip` / `robust_score` / `NestedReport` / `ReleaseGateInput` / `ReleaseGateCriteria` / `ReleaseDecision` / `evaluate_release_gate` / `FoldEvaluation` / `run_nested_walk_forward` / `BacktestFoldEvaluator` / `run_engine_with_trades` 四文档同名；`skipped_folds`（派生属性）与 `global_skips`（字段）、`skipped_tail_count`/`tail_skip_reason` 口径一致。
- **派生需求登记**：模块常量 `DEFAULT_ROBUST_WEIGHTS`（D-11 参数化默认）与 `SKIPPED_REASONS`（D-12 约定词表，不强校验）、私有辅助 `_validate_weights`/`_metrics_finite`/`_iso`/`_validate_candidate_inputs`/`_selected_skip`/`_aggregate_from_pvs`/`_interpret`/`_eval_cached`（§3.2）及 `_execute_engine`/`_extract_trades`（§3.1）均源自 DESIGN 已声明行为，不构成新增设计决策、无需新增验收项。**Step 10 P3 追加登记**：`ReleaseDecision.__post_init__` 轻量类型校验（P3-3，DESIGN §3.4 / IMPL §3.2 已补）、`robust_score` 非可迭代包装、`BacktestFoldEvaluator._prepare` 索引/date 解析失败包装、DV-3 尾部至多 1 条重复（P3-1，DESIGN §3.5 / IMPL §3.2 已补）——均为既有契约的健壮性收紧，不改变正常路径语义。
- **双向引用完整**：RESEARCH_p064b ↔ DESIGN_p064b ↔ IMPL_p064b ↔ 本文件 ↔ RESEARCH_p064 §1.4 / DESIGN_p064a §9 / CHECKLIST_p064a §12.1 / PROGRESS §1.4+§3.167；无悬空链接。
- **断言延续**：RESEARCH_p064b 的 B-1..B-9 状态在 DESIGN §1.3/§4 已按裁决标注（B-1a..B-7a、B-9a 采纳；B-8 延后 D-14）；K-7/T3 许可红线保留在 DESIGN 契约行。
- **一致性发现（1 P3，已落回）**：DESIGN §7 T-14 未写 `min_history=5` 与「2 个简单等权策略」，与 IMPL §5 T-14 不一致 → 已补齐 DESIGN T-14（`min_history=5`，warmup=6，inner test idx 22–31 有效；2 个简单等权策略）。
- **放行**：Step 8 **PASS**（0 P1 / 0 P2 / 1 P3 已落回）→ 进入 Step 9 TDD 落码。

---

## 12. Step 10 审查验收（2026-12-16 执行完毕；已提交 0097f7a）

- **独立审计**：只读 general-purpose 子代理执行 ADD 四阶段审计 + RULE-5 定点复审（未读作者探针，自写探针仅落 `%TEMP%\p064b_step10\`；仓内零修改），裁定 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3）**；独立重放门禁与本方读数逐项一致（collect 2014 / 本批 20 passed / golden 25 / mypy 176·0 / black 380 / lint 3 kept / lock exit 0 / T-R 117 passed / 覆盖 96%）；全量未重放（如实披露，作者终态见 §10.1）。
- **ADD 四阶段结论**：① 需求追溯 D-1..D-14 / INV-1..INV-12 / 接口 16 项 / T-1..T-20 / L1..L10 / N-1..N-8 / O-1..O-5 全落地、签名与 DESIGN §6 逐项一致，无未登记隐藏行为；② 不变式独立探针（splitter fuzz、聚合对拍 50 组、cache 键隔离、gate fail-closed、多 cross 声明顺序、全 skip benchmark 等）0 违约，Step 6 P1/P2 与 DV-3 落回在位；③ 测试非空壳/非自证，仅余覆盖缺口（P3-2）；④ 范围守卫 N-1/N-3/N-4 grep 0、N-2 禁改 12 路径 diff 空且 `core/oos.py` 仅加法 + 委托、N-5/N-6/N-8 通过。
- **P3 落回（5/5）**：
  - **P3-1** DV-3 尾部重复快照收紧为**至多 1 条**且等于日历末日（`core/nested_walk_forward.py:1003-1005`；非日期索引转换失败、非末日额外项、>1 条重复均 `NestedWalkForwardError`）；切片与 `core.oos._segment` 同口径的说明落 DESIGN §3.5 / IMPL §3.2。
  - **P3-2** 测试加固（不新增测试函数，保持 20 例）：T-8 增 4 折 × 3 候选多 cross 声明顺序断言（8 条 cross 精确顺序 + 24 唯一调用）；T-7 增自定义 `robust_weights=(0.5,0.5)` 传播与公式；T-13 增 `tradable` 透传、尾部非末日额外项/>1 重复/非日期索引/不可解析 date 列拒绝；T-6 增 `NestedReport` 非法类型分支；T-11 增 `FoldEvaluation` 构造校验；T-17 增 `evaluate_release_gate` 非法 data/criteria；T-20 增 `ReleaseDecision` 非法类型校验。
  - **P3-3** API 健壮性：`robust_score` 非可迭代 → `NestedWalkForwardError`；`ReleaseDecision.__post_init__` 轻量类型校验（passed bool / reasons str 元组 / valid 非负 int / positive ≤ valid / ratio·sharpe·dd None 或非 bool 数值 / trades None 或非负 int）；`BacktestFoldEvaluator._prepare` 索引转换与 trade `date` 解析失败 → `NestedWalkForwardError`；DESIGN §3.4 / IMPL §3.2 已同步。
  - **P3-4** 文档细节对齐：IMPL §3.2 `_validate_candidate_inputs` 伪码去掉多余 `robust_weights` 参数（实际 6 参，权重独立校验）；DESIGN §3.6 补 `_extract_trades` 非 DataFrame → `LifecycleError`。
  - **P3-5** 文档收口：CHANGELOG / CODE_WIKI §13.5 / PROGRESS §1.4+§3.167 / RESEARCH_p064 §1.4 / 四文档头部状态 / 本 CHECKLIST §10-§12 全部回填。
- **Step 10 修复后复跑**：本批 **20 passed**（8.71s）；golden **25 passed**；collect **2014**；mypy **176 files 0**；black **380 unchanged**；lint **3 kept, 0 broken**；`uv lock --check` exit 0；T-R **117 passed**（200.31s）；新模块覆盖 **98%**（580 stmts / 13 miss）；全量 **2013 passed + 1 skipped**（416.97s）；读数详见 §10.1。
- **提交状态**：**已提交 `0097f7a`**（feat(p064b)，12 files +5314/−12）并推送 `origin/master`（`eefb781..0097f7a`，2026-12-16 用户授权）；P-064c / P-064a 修复零夹带；工作区干净。
- **放行**：Step 10 通过（0 P1 / 0 P2 残留；5 P3 全落回），P-064b 已收口。
