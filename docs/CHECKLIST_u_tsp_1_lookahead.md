# CHECKLIST — U-TSP-1 未来数据检查器

> 批次：U-TSP-1 | 日期：2026-12-02 | 状态：Step 9 完成；门禁全绿（27/27 例 + 全量 1651+1）
> 依据：[DESIGN_u_tsp_1](DESIGN_u_tsp_1_lookahead.md) / [IMPL_u_tsp_1](IMPL_u_tsp_1_lookahead.md)

---

## A 变更面（5）

| ID | 断言 | 实测 |
|---|---|---|
| A1 | `core/lookahead.py`：常量 / `LookaheadDifference` / `LookaheadReport` / `check_lookahead` | ✅ 静态核对 + A/B/C 组 27 例 |
| A2 | `scripts/lookahead_check.py`：`--data-dir/--signal/--cut/--max-points/--out/--json` + `main()->int` | ✅ D1-D4 |
| A3 | `scripts/trace_report.py`：`LOOKAHEAD_FILE` 不加入 CORE/AUX；第五段只读渲染 | ✅ E1-E3 + 既有 P-061 报告 8 例回归 |
| A4 | `tests/test_u_tsp_1_lookahead.py`：27 例 | ✅ 27/27 passed（4.57s） |
| A5 | 零引擎改动：`core/engine_v2.py` / `core/config.py` / `cli.py` / `core/trace.py` 零 diff | ✅ `git status` 仅 4 个目标文件 + 文档 |

## B 语义断言（12）

| ID | 断言 | 实测 |
|---|---|---|
| B1 | `signal_fn` 支持 Series / Mapping / None；索引统一转 str | ✅ A1（含 `as_none`） |
| B2 | 每次调用收到独立数据副本（`_copy/_truncate/_perturb`） | ✅ L269-293 静态核对 |
| B3 | delete = 截断 `index > cut`；perturb = 仅有限非零未来值 ×1.5 | ✅ B2（perturb）/ B3（delete）+ L283-291 静态核对 |
| B4 | 默认截点 = 等距最多 3 个，排除最后一日；显式非法截点记 `not_eligible` | ✅ A5 / A6 |
| B5 | `cut_points/checked/failed` 一致性不变量 | ✅ A6 / B5 / B6 |
| B6 | 索引并集 + NaN=NaN + 缺失 code 视为 NaN | ✅ A2 / A4 |
| B7 | `rtol/atol` 容差边界正确 | ✅ A3（宽松 no_difference / 严格 detected） |
| B8 | 差异出现时同输入复算 → 非确定性 → `error` 而非 `detected` | ✅ B8 |
| B9 | 六态优先级：nondeterministic > detected > all_failed/insufficient > partial > no_difference | ✅ B3/B5/B6/B8 + `_decide_status` 静态核对 |
| B10 | 只有 `no_difference` 记为通过（CLI 非零退出） | ✅ D1（0）/ D2（1）/ D3（2） |
| B11 | 每个「截点 × 变体」差异上限 5（可配置） | ✅ C3（max_differences=3 → 每变体 3 条） |
| B12 | 报告 `boundary` 固定文案含「不是全时点无泄漏证明」 | ✅ C1 |
| B13 | 可信度四档（confirmed/inferred/unverified/refuted）+ `calculations` DAG C0-C4 | ✅ C1（四态映射 + DAG 依赖） |

## C 报告集成（5）

| ID | 断言 | 实测 |
|---|---|---|
| C1 | `lookahead.json` 缺失 → 第五段「未采集」，`payload["lookahead"] is None`，exit 0 | ✅ E2 |
| C2 | `lookahead.json` 存在 → 第五段渲染状态/截点/差异/边界，无外链 | ✅ E1 |
| C3 | 损坏 JSON → `{"status":"error","reason":"invalid_json"}` + `degraded`，exit 0 | ✅ E2 子场景 |
| C4 | `status=detected` 不改变 `trace_report` 退出码（仍只看 alignment） | ✅ E3 |
| C5 | 两次渲染 HTML 字节一致（不渲染 `recomputed_at`） | ✅ E3 |

## D 测试（27 例）

| ID | 断言 | 实测 |
|---|---|---|
| D1 | A1-A6 契约与比较 6 例 | ✅ 6/6 passed |
| D2 | B1-B8 检测语义 8 例 | ✅ 8/8 passed |
| D3 | C1-C4 报告与采样 4 例 | ✅ 4/4 passed |
| D4 | D1-D4 CLI 4 例 | ✅ 4/4 passed |
| D5 | E1-E3 trace_report 3 例 | ✅ 3/3 passed |
| D6 | F1-F2 P-059 oracle 2 例 | ✅ 2/2 passed |

合计：`tests/test_u_tsp_1_lookahead.py` **27 passed**（4.57s）。

## E 门禁（7）

| ID | 断言 | 实测 |
|---|---|---|
| E1 | collect **1652**（1625 + 27） | ✅ 1652 |
| E2 | 全量 **1651 passed + 1 skipped**（`MPLBACKEND=Agg`） | ✅ 1651 passed + 1 skipped（167s） |
| E3 | `-k golden` **22 零重录** | ✅ 22 passed（1630 deselected），`tests/golden/` 零 diff |
| E4 | `-k p059` **63** | ✅ 63 passed（1589 deselected；oracle 测试名已避开 `p059` 关键词） |
| E5 | mypy 14 目录 **167 files 0** | ✅ 167 files 0 |
| E6 | black **343** | ✅ 343 unchanged（+3 新文件） |
| E7 | lint-imports 3 kept / `uv lock --check` exit 0 | ✅ 3 kept, 0 broken / Resolved 139 packages |

## F 零行为与边界（3）

| ID | 断言 | 实测 |
|---|---|---|
| F1 | 引擎 / 回测产物 / golden / P-059 场景声明零改动 | ✅ `core/engine_v2.py` / `core/config.py` / `cli.py` / `core/trace.py` / `tests/_scenarios_*.py` 零 diff；golden 22 零重录 |
| F2 | 无 `lookahead.json` 时 `trace_report --check` 退出码与旧版一致 | ✅ 既有 `test_p061_trace_report.py` 8/8 passed；E2 验证 exit 0 |
| F3 | 能力边界登记：不覆盖闭包/全局/磁盘绕过入参；argparse 阶段中断不产 cancelled 报告 | ✅ RESEARCH §9 O-UT1-1 / DESIGN §8 R1 / IMPL §7.4 |

## G Step 10 验收记录（2026-12-02）

| 项 | 结果 |
|---|---|
| 变更面 | 新增 2 文件（`core/lookahead.py` / `scripts/lookahead_check.py`）+ 修改 `scripts/trace_report.py` + 新增 27 例测试 + 文档 5 份（RESEARCH/DESIGN/IMPL/CHECKLIST/PROGRESS/CHANGELOG） |
| 测试 | 新增 **27/27**；全量 **1651 passed + 1 skipped**（collect 1652）；golden **22 零重录**；p059 **63** |
| 类型 / 格式 | mypy 14 目录 **167 files 0**；black **343 unchanged** |
| 边界 / 锁文件 | lint-imports **3 kept / 0 broken**；`uv lock --check` exit 0 |
| 台账 | PROGRESS §1.4（U-TSP-1 → done）+ §3.118；CHANGELOG Unreleased/Added |
| 判定 | **PASS**（纯增量；默认零行为；能力边界已声明）；commit `cb8b1a5`；CI run 46719032545 四 job 全绿，批次关闭 |
