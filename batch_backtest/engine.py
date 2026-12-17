"""批量回测引擎

支持对多个因子/策略进行批量回测，自动聚合结果。
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from core.calibration import (
    RETURNS_SIDECAR,
    CalibrationError,
    trial_returns_from_series,
    write_trial_returns,
)
from core.config import BacktestConfig
from core.engine_v2 import BacktestEngineV2
from core.interfaces import IDataManager
from core.metrics import ANNUALIZATION_DAYS
from core.selection import (
    PREREG_FILENAME,
    PreregError,
    PreregViolationError,
    ensure_search_before_confirmation,
    load_preregistration,
    prereg_fingerprint,
    validate_candidates_against_prereg,
    write_preregistration,
)
from core.trial_ledger import (
    SearchOptions,
    SearchProvenance,
    SearchSummary,
    TrialLedger,
    TrialRecord,
    compute_trial_stats,
    data_fingerprint,
    param_fingerprint,
    sanitize_token,
    utc_now_iso,
)
from core.trials import TrialsContext, per_period_sharpe, snapshot_returns
from factor_library.database import FactorDatabase

logger = logging.getLogger(__name__)


class BatchBacktestEngine:
    """批量回测引擎

    支持对多个因子/策略进行批量回测，自动聚合结果。

    Example:
        # 方式1: 批量回测因子库中的所有因子
        batch = BatchBacktestEngine(config, factor_db)
        results = batch.run_all_factors()

        # 方式2: 批量回测指定因子列表
        results = batch.run_factors(["momentum_20d", "value_pe", "quality_roe"])

        # 方式3: 批量回测不同参数组合
        param_grid = {
            "lookback": [5, 10, 20, 60],
            "top_n": [10, 20, 50],
        }
        results = batch.run_param_grid(param_grid)

        # 获取对比分析
        comparison = batch.compare_results(results)
    """

    def __init__(
        self,
        config: BacktestConfig,
        factor_db: Optional[FactorDatabase] = None,
        data_manager: Optional[IDataManager] = None,
        max_workers: int = 4,
    ):
        """初始化批量回测引擎

        Args:
            config: 基础回测配置
            factor_db: 因子数据库（可选）
            data_manager: 数据管理器（可选，共享数据避免重复加载）
            max_workers: 并行 worker 数量
        """
        self.base_config = config
        self.factor_db = factor_db
        self.shared_dm = data_manager
        self.max_workers = max_workers

        self.results: dict[str, Any] = {}
        self.last_search: SearchSummary | None = None  # P-062：最近一次启用 search 的视图

        logger.info(f"批量回测引擎初始化完成 (max_workers={max_workers})")

    def run_all_factors(
        self, *, search: SearchOptions | None = None, **engine_kwargs
    ) -> dict[str, Any]:
        """回测因子库中的所有因子

        Args:
            search: 启用 search 登记（P-062）；None = 旧路径逐字不变
            **engine_kwargs: 传递给 BacktestEngineV2 的额外参数

        Returns:
            {因子名: 回测结果}
        """
        if self.factor_db is None:
            raise ValueError("未提供因子数据库")

        factor_names = self.factor_db.list_factors()
        logger.info(f"开始批量回测 {len(factor_names)} 个因子")

        return self.run_factors(factor_names, search=search, **engine_kwargs)

    def run_factors(
        self, factor_names: list[str], *, search: SearchOptions | None = None, **engine_kwargs
    ) -> dict[str, Any]:
        """批量回测指定因子

        Args:
            factor_names: 因子名称列表
            search: 启用 search 登记（P-062）；None = 旧路径逐字不变
            **engine_kwargs: 传递给 BacktestEngineV2 的额外参数

        Returns:
            {因子名: 回测结果}
        """
        if self.factor_db is None:
            raise ValueError("未提供因子数据库")

        if search is not None:
            # P-062：因子批登记（param_id = 因子名；params 留空，避免命中 cfg.factor 子配置）
            units: list[tuple[str, dict[str, Any], Any]] = [
                (name, {}, (lambda n=name: self._search_factor_config(n))) for name in factor_names
            ]
            return self._run_search(units, search, engine_kwargs, kind="factors")

        results = {}

        # 串行执行（数据共享，避免多进程问题）
        for name in factor_names:
            try:
                logger.info(f"回测因子: {name}")
                result = self._run_single_factor(name, **engine_kwargs)
                results[name] = result
            except Exception as e:
                logger.error(f"因子 {name} 回测失败: {e}")
                results[name] = {"error": str(e)}

        self.results.update(results)
        return results

    def _run_single_factor(self, factor_name: str, **engine_kwargs) -> Any:
        """回测单个因子"""
        assert self.factor_db is not None
        # 获取因子数据
        factor_data = self.factor_db.get_factor(factor_name)

        # 创建配置副本
        config = self._create_factor_config(factor_name, factor_data)

        # 创建引擎
        if self.shared_dm:
            engine = BacktestEngineV2(config, data_manager=self.shared_dm, **engine_kwargs)
        else:
            engine = BacktestEngineV2(config, **engine_kwargs)

        # 运行回测
        engine.setup()
        return engine.run()

    def _create_factor_config(self, factor_name: str, factor_data: pd.DataFrame) -> BacktestConfig:
        """为单个因子创建配置"""
        # 深拷贝基础配置
        config = copy.deepcopy(self.base_config)

        # 设置因子特定输出目录
        config.output_dir = config.output_dir / factor_name
        config.output_dir.mkdir(parents=True, exist_ok=True)

        return config

    def run_param_grid(
        self, param_grid: dict[str, list], *, search: SearchOptions | None = None, **engine_kwargs
    ) -> dict[str, Any]:
        """参数网格搜索回测

        Args:
            param_grid: 参数网格 {参数名: [参数值列表]}
            search: 启用 search 登记（P-062）；None = 旧路径逐字不变
            **engine_kwargs: 额外参数

        Returns:
            {参数组合标识: 回测结果}
        """
        # 生成参数组合
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())

        if search is not None:
            units: list[tuple[str, dict[str, Any], Any]] = []
            for values in product(*param_values):
                param_dict = dict(zip(param_names, values))
                units.append(
                    (
                        self._param_id(param_dict),
                        param_dict,
                        (lambda p=param_dict: self._param_config(p)),
                    )
                )
            return self._run_search(units, search, engine_kwargs, kind="grid")

        results = {}

        for values in product(*param_values):
            param_dict = dict(zip(param_names, values))
            param_id = self._param_id(param_dict)

            try:
                logger.info(f"回测参数组合: {param_id}")
                result = self._run_with_params(param_dict, **engine_kwargs)
                results[param_id] = result
            except Exception as e:
                logger.error(f"参数组合 {param_id} 回测失败: {e}")
                results[param_id] = {"error": str(e)}

        self.results.update(results)
        return results

    def _run_with_params(self, params: dict, **engine_kwargs) -> Any:
        """使用指定参数运行回测"""
        config = copy.deepcopy(self.base_config)

        # 应用参数
        for key, value in params.items():
            if hasattr(config.optimizer, key):
                setattr(config.optimizer, key, value)
            elif hasattr(config.rebalance, key):
                setattr(config.rebalance, key, value)
            elif hasattr(config, key):
                setattr(config, key, value)

        if self.shared_dm:
            engine = BacktestEngineV2(config, data_manager=self.shared_dm, **engine_kwargs)
        else:
            engine = BacktestEngineV2(config, **engine_kwargs)

        engine.setup()
        return engine.run()

    # ------------------------------------------------------------------ P-062 search 登记
    def _param_id(self, params: dict[str, Any]) -> str:
        """参数组合标识（与旧路径逐字一致）。"""
        return "_".join(f"{k}={v}" for k, v in params.items())

    def _param_config(self, params: dict[str, Any]) -> BacktestConfig:
        """参数组合配置副本；参数应用由 ``_run_search`` 统一执行（返回未命中键）。"""
        return copy.deepcopy(self.base_config)

    def _search_factor_config(self, factor_name: str) -> BacktestConfig:
        """因子批登记配置副本；隔离目录由 ``_prepare_trial_config`` 绝对重设。"""
        return copy.deepcopy(self.base_config)

    def _apply_params(self, config: BacktestConfig, params: dict[str, Any]) -> list[str]:
        """与 ``_run_with_params`` 的三级回落同规则；返回未命中键（D-8，仅登记路径）。"""
        unmatched: list[str] = []
        for key, value in params.items():
            if hasattr(config.optimizer, key):
                setattr(config.optimizer, key, value)
            elif hasattr(config.rebalance, key):
                setattr(config.rebalance, key, value)
            elif hasattr(config, key):
                setattr(config, key, value)
            else:
                unmatched.append(key)
        return unmatched

    def _prepare_trial_config(
        self, cfg: BacktestConfig, *, search_id: str, param_id: str, isolate: bool
    ) -> BacktestConfig:
        """绝对重设 output_dir（C-9）：base/<search_id>/<token>；不隔离时保留原值。"""
        if isolate:
            token = sanitize_token(param_id)
            cfg.output_dir = Path(self.base_config.output_dir) / sanitize_token(search_id) / token
            cfg.output_dir.mkdir(parents=True, exist_ok=True)
        return cfg

    @staticmethod
    def _manifest_snapshot(output_dir: Path) -> tuple[str | None, str | None]:
        """返回 (manifest.json 的 sha256, input_fingerprint)；缺失 → (None, None)。"""
        path = Path(output_dir) / "manifest.json"
        if not path.is_file():
            return None, None
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return sha, None
        return sha, payload.get("input_fingerprint")

    @staticmethod
    def _format_data_slice(cfg: BacktestConfig, data_fp: str) -> str:
        """trial 数据切片标识（P-064a）：date 区间 + 数据文件内容指纹。"""
        return f"{cfg.start_date or '*'}..{cfg.end_date or '*'};data_fp={data_fp}"

    @staticmethod
    def _data_fp_cache_key(cfg: BacktestConfig) -> tuple[Any, ...]:
        """data_fingerprint 的输入键（缓存用；覆盖其全部文件字段）。"""
        return (
            str(cfg.data_dir),
            cfg.close_file,
            cfg.open_file,
            cfg.high_file,
            cfg.low_file,
            cfg.adj_factor_file,
            cfg.suspend_file,
            cfg.industry_file,
            cfg.st_file,
            cfg.mktcap_file,
            tuple(cfg.factor_files),
        )

    @classmethod
    def _trial_data_fp(cls, cfg: BacktestConfig, cache: dict[tuple[Any, ...], str]) -> str:
        key = cls._data_fp_cache_key(cfg)
        if key not in cache:
            cache[key] = data_fingerprint(cfg)
        return cache[key]

    def _run_search(
        self,
        units: list[tuple[str, dict[str, Any], Any]],
        search: SearchOptions,
        engine_kwargs: dict[str, Any],
        *,
        kind: str = "grid",
    ) -> dict[str, Any]:
        """两阶段 search 登记：逐组合真实跑 → 汇总 μ/σ → ``TrialsContext`` 回填 → finalize。

        内存预算（O-7）：启用登记时保留全部成功 engine 引用；未传共享 ``data_manager``
        时每个 engine 自建 DataManager（≈ 一份全量数据），大批量网格必须传共享 dm。

        P-064a：``prereg_path`` 在 TrialLedger 之前校验（候选/窗口/入口），通过后把同一
        预注册副本写入 ``ledger_dir/prereg.json``；``provenance_active`` 门控旧路径零新键。
        """
        if search.resume:
            raise NotImplementedError("search resume 未实现（O-1）：请更换 search_id")
        if search.prereg_path is not None and kind != "grid":
            raise PreregViolationError("prereg 仅支持 run_param_grid 参数网格搜索")
        if not units:
            raise ValueError("搜索单元为空：无参数组合可执行")

        prereg = None
        prereg_hash: str | None = None
        if search.prereg_path is not None:
            prereg = load_preregistration(Path(search.prereg_path))
            validate_candidates_against_prereg(prereg, [params for _, params, _ in units])
            ensure_search_before_confirmation(
                prereg,
                start_date=self.base_config.start_date,
                end_date=self.base_config.end_date,
            )
            prereg_hash = prereg_fingerprint(prereg)
            target_ledger_dir = Path(search.ledger_dir or Path(self.base_config.output_dir))
            if (target_ledger_dir / PREREG_FILENAME).exists():
                raise PreregError("ledger_dir 已含 prereg.json：请更换 ledger_dir")

        base_dir = Path(self.base_config.output_dir)
        data_fp = data_fingerprint(self.base_config)
        grid_fp = param_fingerprint(
            {param_id: params for param_id, params, _ in units}, data_fp=data_fp
        )
        search_id = search.search_id or (
            f"{search.prefix}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{grid_fp[:8]}"
        )
        ledger = TrialLedger(search_id, Path(search.ledger_dir or base_dir))
        if prereg is not None:
            try:
                write_preregistration(ledger.ledger_dir / PREREG_FILENAME, prereg)
            except OSError as exc:
                raise RuntimeError(f"预注册写入失败（登记即承诺，中止）: {exc}") from exc

        provenance_active = search.provenance is not None or prereg_hash is not None
        provenance = search.provenance or SearchProvenance()
        base_data_slice: str | None = None
        if provenance_active:
            base_data_slice = (
                provenance.data_slice
                if provenance.data_slice is not None
                else self._format_data_slice(self.base_config, data_fp)
            )
        data_fp_cache: dict[tuple[Any, ...], str] = {
            self._data_fp_cache_key(self.base_config): data_fp
        }

        engines: dict[str, BacktestEngineV2] = {}
        results: dict[str, Any] = {}
        sharpes: list[float] = []
        backfill: dict[str, dict[str, Any]] = {}
        pre_snapshots: dict[str, tuple[str | None, str | None]] = {}
        invalid = 0
        persisted_returns: list[tuple[str, pd.Series]] = []

        for param_id, params, factory in units:
            started = utc_now_iso()
            status, sharpe, error_kind, error_msg, applied = "success", None, None, None, True
            out_dir: str | None = None
            data_slice = base_data_slice if provenance_active else None
            try:
                cfg = factory()
                unmatched = self._apply_params(cfg, params)
                if unmatched:
                    logger.warning("参数未命中（param_applied=False）: %s", unmatched)
                    applied = False
                if provenance_active and provenance.data_slice is None:
                    trial_fp = self._trial_data_fp(cfg, data_fp_cache)
                    data_slice = self._format_data_slice(cfg, trial_fp)
                cfg = self._prepare_trial_config(
                    cfg,
                    search_id=search_id,
                    param_id=param_id,
                    isolate=search.isolate_outputs,
                )
                out_dir = str(cfg.output_dir)
                engine = (
                    BacktestEngineV2(cfg, data_manager=self.shared_dm, **engine_kwargs)
                    if self.shared_dm
                    else BacktestEngineV2(cfg, **engine_kwargs)
                )
                engine.setup()
                results[param_id] = engine.run()
                tracker = engine.tracker
                if tracker is None:
                    raise RuntimeError("引擎未就绪：tracker 为 None")
                returns = snapshot_returns(tracker.get_snapshots())
                value = per_period_sharpe(
                    returns, risk_free_rate_per_period=cfg.risk_free_rate / ANNUALIZATION_DAYS
                )
                if np.isfinite(value):
                    sharpes.append(float(value))
                    sharpe = float(value)
                    if search.persist_returns:
                        persisted_returns.append((param_id, returns.copy()))
                else:
                    invalid += 1
                    error_kind = "invalid_returns"  # status 仍 success（D-3）
                engines[param_id] = engine
                pre_snapshots[param_id] = self._manifest_snapshot(cfg.output_dir)
            except Exception as exc:  # noqa: BLE001 —— 失败必须记账（D-3）
                status = "failed"
                error_category = (
                    "no_snapshots"
                    if isinstance(exc, RuntimeError) and "未产生任何组合快照" in str(exc)
                    else "exception"
                )
                error_kind, error_msg = error_category, str(exc)
                results[param_id] = {"error": str(exc)}
                logger.error("参数组合 %s 回测失败: %s", param_id, exc)
                backfill[param_id] = {
                    "status": "failed",
                    "error": str(exc),
                    "manifest_sha256_pre": None,
                    "manifest_sha256_post": None,
                    "input_fingerprint_pre": None,
                    "input_fingerprint_post": None,
                }

            record = TrialRecord(
                search_id=search_id,
                param_id=param_id,
                params=params,
                status=status,
                sharpe=sharpe,
                error_kind=error_kind,
                error_message=error_msg,
                param_applied=applied,
                param_fingerprint=param_fingerprint(params, data_fp=data_fp),
                output_dir=out_dir,
                started_at=started,
                finished_at=utc_now_iso(),
                code_hash=provenance.code_hash if provenance_active else None,
                model_version=provenance.model_version if provenance_active else None,
                prompt_hash=provenance.prompt_hash if provenance_active else None,
                temperature=provenance.temperature if provenance_active else None,
                data_slice=data_slice if provenance_active else None,
                prereg_hash=prereg_hash if provenance_active else None,
            )
            try:
                ledger.append(record)
            except OSError as exc:
                logger.error("trial ledger 写入失败: %s", exc)
                raise RuntimeError(f"trial ledger 写入失败（登记即承诺，中止）: {exc}") from exc

        n_attempts, n_trials = len(units), len(sharpes)
        mean, std = compute_trial_stats(sharpes)
        if search.persist_returns and persisted_returns:
            try:
                payload = trial_returns_from_series(search_id, persisted_returns)
                write_trial_returns(ledger.ledger_dir / RETURNS_SIDECAR, payload)
            except (CalibrationError, OSError) as exc:
                logger.error("trial returns sidecar 写入失败: %s", exc)
                raise RuntimeError(
                    f"trial returns sidecar 写入失败（登记即承诺，中止）: {exc}"
                ) from exc
        if n_trials == 0:
            status = "skipped_no_valid_trials"
            # 成功但无效 → skipped；失败行已在循环内登记，不重建整表（D-4）
            for pid in engines:
                backfill[pid] = {
                    "status": "skipped",
                    "error": None,
                    "manifest_sha256_pre": None,
                    "manifest_sha256_post": None,
                    "input_fingerprint_pre": None,
                    "input_fingerprint_post": None,
                }
        else:
            ctx = TrialsContext(search_id, n_attempts, n_trials, mean, std)
            for pid, engine in engines.items():
                try:
                    results[pid] = engine.refresh_results(trials_context=ctx)
                    post_sha, post_fp = self._manifest_snapshot(Path(engine.cfg.output_dir))
                    pre_sha, pre_fp = pre_snapshots.get(pid, (None, None))
                    backfill[pid] = {
                        "status": "applied",
                        "error": None,
                        "manifest_sha256_pre": pre_sha,
                        "manifest_sha256_post": post_sha,
                        "input_fingerprint_pre": pre_fp,
                        "input_fingerprint_post": post_fp,
                    }
                except Exception as exc:  # noqa: BLE001 —— 保留原产物（D-9）
                    logger.error("参数组合 %s 回填失败: %s", pid, exc)
                    backfill[pid] = {
                        "status": "failed",
                        "error": str(exc),
                        "manifest_sha256_pre": None,
                        "manifest_sha256_post": None,
                        "input_fingerprint_pre": None,
                        "input_fingerprint_post": None,
                    }
            status = "completed"

        try:
            summary_path = ledger.finalize(
                n_attempts=n_attempts,
                n_trials=n_trials,
                n_success_but_invalid=invalid,
                mean=mean,
                std=std,
                status=status,
                backfill=backfill,
            )
        except OSError as exc:
            logger.error("trial ledger finalize 失败: %s", exc)
            raise RuntimeError(f"trial ledger 写入失败（登记即承诺，中止）: {exc}") from exc

        self.results.update(results)
        self.last_search = SearchSummary(
            search_id=search_id,
            n_attempts=n_attempts,
            n_trials=n_trials,
            n_success_but_invalid=invalid,
            mean=mean,
            std=std,
            status=status,
            ledger_dir=str(ledger.ledger_dir),
            summary_path=str(summary_path),
        )
        return results

    def compare_results(self, results: Optional[dict[str, Any]] = None) -> pd.DataFrame:
        """对比回测结果

        Args:
            results: 回测结果字典（默认使用self.results）

        Returns:
            对比DataFrame
        """
        if results is None:
            results = self.results

        comparison_data = []

        for name, result in results.items():
            if "error" in result:
                continue

            metrics = result.get("performance_metrics", {})
            row = {
                "name": name,
                "total_return": metrics.get("total_return", 0),
                "annual_return": metrics.get("annual_return", 0),
                "sharpe_ratio": metrics.get("sharpe_ratio", 0),
                "max_drawdown": metrics.get("max_drawdown", 0),
                "volatility": metrics.get("volatility", 0),
                "win_rate": metrics.get("win_rate", 0),
                "trade_count": metrics.get("trade_count", 0),
            }
            comparison_data.append(row)

        return pd.DataFrame(comparison_data)

    def get_best_factor(
        self, metric: str = "sharpe_ratio", results: Optional[dict[str, Any]] = None
    ) -> tuple[str, float]:
        """获取最佳因子

        Args:
            metric: 评估指标
            results: 回测结果（默认self.results）

        Returns:
            (最佳因子名, 指标值)
        """
        df = self.compare_results(results)
        if df.empty:
            return "", 0.0

        best_idx = df[metric].idxmax()
        return df.loc[best_idx, "name"], df.loc[best_idx, metric]
