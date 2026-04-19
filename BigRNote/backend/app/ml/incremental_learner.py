"""
增量学习模块
支持时间衰减权重和增量模型更新
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import lightgbm as lgb
import joblib
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import Lock
import asyncio

from app.ml.lightgbm_trainer import LightGBMModelTrainer, ModelEnsemble

logger = logging.getLogger("bigrnote.incremental")


@dataclass
class TrainingConfig:
    """训练配置"""
    decay_lambda: float = 0.01
    incremental_lr: float = 0.1
    full_retrain_threshold: int = 1000
    min_data_for_update: int = 100
    max_retrain_interval_days: int = 7
    max_incremental_updates: int = 10


@dataclass
class TrainingStats:
    """训练统计"""
    last_full_retrain: Optional[datetime] = None
    last_incremental_update: Optional[datetime] = None
    incremental_update_count: int = 0
    total_samples_trained: int = 0
    model_version: str = "v1.0"
    metrics_history: List[Dict] = field(default_factory=list)


class TimeDecayCalculator:
    """
    时间衰减计算器
    实现指数衰减权重
    """

    def __init__(self, lambda_: float = 0.01):
        self.lambda_ = lambda_

    def calculate_weight(self, published_at: datetime) -> float:
        """
        计算单条数据的时间衰减权重

        公式: weight = e^(-λ * days_ago)

        参数：
        - λ=0.01 → 30天权重约0.74（衰减较慢）
        - λ=0.02 → 30天权重约0.55（衰减适中）
        - λ=0.03 → 30天权重约0.41（衰减较快）
        """
        days_ago = (datetime.now() - published_at).days
        return np.exp(-self.lambda_ * max(0, days_ago))

    def calculate_weights(self, published_ats: List[datetime]) -> np.ndarray:
        """批量计算权重"""
        weights = []
        for dt in published_ats:
            if isinstance(dt, str):
                dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
            weights.append(self.calculate_weight(dt))
        return np.array(weights)

    def get_decay_curve(self, max_days: int = 365) -> List[Dict]:
        """获取衰减曲线数据"""
        curve = []
        for day in range(0, max_days + 1, 7):
            weight = np.exp(-self.lambda_ * day)
            curve.append({
                "day": day,
                "weight": round(weight, 4),
                "percentage": round(weight * 100, 2)
            })
        return curve


class IncrementalLearner:
    """
    增量学习器

    核心功能：
    1. 增量训练 - 新数据来了，只用新数据微调
    2. 时间衰减权重 - 近期数据获得更高权重
    3. 智能重训练 - 定期或达到阈值时全量重训练
    """

    def __init__(
        self,
        model_path: str,
        config: Optional[TrainingConfig] = None
    ):
        self.model_path = Path(model_path)
        self.model_path.parent.mkdir(parents=True, exist_ok=True)

        self.config = config or TrainingConfig()
        self.decay_calculator = TimeDecayCalculator(self.config.decay_lambda)

        self.model = None
        self.base_model = None
        self.stats = TrainingStats()

        self._lock = Lock()

        self._load_stats()

    def _load_stats(self):
        """加载训练统计"""
        stats_path = self.model_path.parent / "training_stats.json"
        if stats_path.exists():
            import json
            with open(stats_path, "r") as f:
                data = json.load(f)
                self.stats = TrainingStats(
                    last_full_retrain=datetime.fromisoformat(data["last_full_retrain"]) if data.get("last_full_retrain") else None,
                    last_incremental_update=datetime.fromisoformat(data["last_incremental_update"]) if data.get("last_incremental_update") else None,
                    incremental_update_count=data.get("incremental_update_count", 0),
                    total_samples_trained=data.get("total_samples_trained", 0),
                    model_version=data.get("model_version", "v1.0"),
                    metrics_history=data.get("metrics_history", [])
                )

    def _save_stats(self):
        """保存训练统计"""
        stats_path = self.model_path.parent / "training_stats.json"
        import json
        with open(stats_path, "w") as f:
            json.dump({
                "last_full_retrain": self.stats.last_full_retrain.isoformat() if self.stats.last_full_retrain else None,
                "last_incremental_update": self.stats.last_incremental_update.isoformat() if self.stats.last_incremental_update else None,
                "incremental_update_count": self.stats.incremental_update_count,
                "total_samples_trained": self.stats.total_samples_trained,
                "model_version": self.stats.model_version,
                "metrics_history": self.stats.metrics_history[-10:]
            }, f, indent=2)

    def load_model(self) -> bool:
        """加载已有模型"""
        if self.model_path.exists():
            try:
                data = joblib.load(str(self.model_path))
                self.model = data["model"]
                self.base_model = data.get("model")
                logger.info(f"模型加载成功: {self.model_path}")
                return True
            except Exception as e:
                logger.error(f"模型加载失败: {e}")
                return False
        return False

    def save_model(self, model: Any, metrics: Dict):
        """保存模型"""
        joblib.dump({
            "model": model,
            "metrics": metrics,
            "saved_at": datetime.now().isoformat(),
            "version": self.stats.model_version
        }, str(self.model_path))

        self._save_stats()
        logger.info(f"模型已保存: {self.model_path}")

    def incremental_train(
        self,
        new_df: pd.DataFrame,
        base_df: Optional[pd.DataFrame] = None
    ) -> Dict:
        """
        增量训练

        参数：
        - new_df: 新增的训练数据
        - base_df: 基础数据集（可选）

        返回：
        - 训练结果
        """
        with self._lock:
            logger.info(f"开始增量训练，新增 {len(new_df)} 条数据")

            trainer = LightGBMModelTrainer("incremental")

            X_new = trainer.prepare_features(new_df)
            y_new = trainer.prepare_target(new_df)

            new_weights = self._calculate_sample_weights(new_df)

            if base_df is not None and self.model is not None:
                X_base = trainer.prepare_features(base_df)
                y_base = trainer.prepare_target(base_df)
                base_weights = self._calculate_sample_weights(base_df)

                X_combined = np.vstack([X_base, X_new])
                y_combined = np.concatenate([y_base, y_new])
                w_combined = np.concatenate([base_weights, new_weights])
            elif self.model is not None:
                X_combined = np.vstack([self.model.train_data.data, X_new])
                y_combined = np.concatenate([self.model.train_data.label, y_new])
                w_combined = np.concatenate([
                    self._calculate_sample_weights_from_array(self.model.train_data.data.shape[0]),
                    new_weights
                ])
            else:
                X_combined = X_new
                y_combined = y_new
                w_combined = new_weights

            train_data = lgb.Dataset(
                X_combined, label=y_combined, weight=w_combined
            )

            params = {
                "objective": "regression",
                "metric": ["rmse", "mae", "r2"],
                "boosting_type": "gbdt",
                "num_leaves": 31,
                "learning_rate": self.config.incremental_lr,
                "feature_fraction": 0.8,
                "bagging_fraction": 0.8,
                "bagging_freq": 5,
                "reg_alpha": 0.1,
                "reg_lambda": 0.1,
                "verbose": -1
            }

            init_model = self.base_model if self.base_model else None

            self.model = lgb.train(
                params,
                train_data,
                num_boost_round=50,
                init_model=init_model,
                callbacks=[lgb.log_evaluation(period=0)]
            )

            self.stats.incremental_update_count += 1
            self.stats.last_incremental_update = datetime.now()
            self.stats.total_samples_trained += len(new_df)

            metrics = trainer.evaluate(X_new, y_new)

            self._save_stats()

            logger.info(f"增量训练完成: R²={metrics.get('r2', 0):.4f}")

            return {
                "type": "incremental",
                "new_samples": len(new_df),
                "total_samples": self.stats.total_samples_trained,
                "metrics": metrics
            }

    def _calculate_sample_weights(self, df: pd.DataFrame) -> np.ndarray:
        """计算样本权重"""
        weights = []
        for _, row in df.iterrows():
            published_at = row.get("published_at")
            if published_at:
                if isinstance(published_at, str):
                    published_at = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                weight = self.decay_calculator.calculate_weight(published_at)
            else:
                weight = 1.0
            weights.append(weight)
        return np.array(weights)

    def _calculate_sample_weights_from_array(self, n: int) -> np.ndarray:
        """从数组长度计算权重（全为1）"""
        return np.ones(n)

    def full_retrain(
        self,
        df: pd.DataFrame,
        categories: Optional[List[str]] = None
    ) -> Dict:
        """
        全量重训练

        参数：
        - df: 全部训练数据
        - categories: 类别列表（用于训练多类别模型）

        返回：
        - 训练结果
        """
        with self._lock:
            logger.info(f"开始全量重训练，共 {len(df)} 条数据")

            df["weight"] = self._calculate_sample_weights(df)

            results = {}
            category_list = categories or [None]

            if len(category_list) == 1 and category_list[0] is None:
                trainer = LightGBMModelTrainer("global")
                trainer.prepare_features(df)
                metrics = trainer.train(df, save_path=str(self.model_path))
                results["global"] = metrics
            else:
                for category in category_list:
                    if category:
                        category_df = df[df.get("category") == category]
                    else:
                        category_df = df

                    if len(category_df) < 50:
                        continue

                    trainer = LightGBMModelTrainer(category)
                    trainer.prepare_features(category_df)
                    metrics = trainer.train(
                        category_df,
                        save_path=str(self.model_path.parent / f"{category}_model.pkl")
                    )
                    results[category] = metrics

            self.base_model = joblib.load(str(self.model_path))["model"]
            self.stats.incremental_update_count = 0
            self.stats.last_full_retrain = datetime.now()

            version_parts = self.stats.model_version.split(".")
            major = int(version_parts[0][1:])
            minor = int(version_parts[1]) + 1
            self.stats.model_version = f"v{major}.{minor}"

            self._save_stats()

            logger.info(f"全量重训练完成，版本: {self.stats.model_version}")

            return {
                "type": "full_retrain",
                "total_samples": len(df),
                "categories": len(results),
                "results": results,
                "new_version": self.stats.model_version
            }

    def should_full_retrain(self) -> tuple[bool, str]:
        """
        判断是否需要全量重训练

        返回：
        - (是否需要, 原因)
        """
        if self.stats.incremental_update_count >= self.config.max_incremental_updates:
            return True, f"增量更新次数达到上限({self.config.max_incremental_updates})"

        if self.stats.total_samples_trained >= self.config.full_retrain_threshold:
            return True, f"新增数据量达到阈值({self.stats.total_samples_trained})"

        if self.stats.last_full_retrain:
            days_since = (datetime.now() - self.stats.last_full_retrain).days
            if days_since >= self.config.max_retrain_interval_days:
                return True, f"距离上次全量训练已超过{self.config.max_retrain_interval_days}天"

        if self.stats.metrics_history:
            current_r2 = self.stats.metrics_history[-1].get("r2", 0)
            if len(self.stats.metrics_history) >= 3:
                recent_r2 = np.mean([m.get("r2", 0) for m in self.stats.metrics_history[-3:]])
                if current_r2 < recent_r2 - 0.05:
                    return True, "模型效果持续下降"

        return False, ""

    def get_stats(self) -> Dict:
        """获取训练统计"""
        return {
            "model_version": self.stats.model_version,
            "last_full_retrain": self.stats.last_full_retrain.isoformat() if self.stats.last_full_retrain else None,
            "last_incremental_update": self.stats.last_incremental_update.isoformat() if self.stats.last_incremental_update else None,
            "incremental_update_count": self.stats.incremental_update_count,
            "total_samples_trained": self.stats.total_samples_trained,
            "should_retrain": self.should_full_retrain()[0],
            "retrain_reason": self.should_full_retrain()[1],
            "decay_curve": self.decay_calculator.get_decay_curve(90)
        }


class ModelUpdateScheduler:
    """
    模型更新调度器

    定时检查并更新模型
    """

    def __init__(
        self,
        learner: IncrementalLearner,
        collector: Any,
        check_interval_hours: int = 6
    ):
        self.learner = learner
        self.collector = collector
        self.check_interval_hours = check_interval_hours
        self._running = False
        self._task = None

    async def start(self):
        """启动调度器"""
        self._running = True
        logger.info(f"模型更新调度器启动，检查间隔: {self.check_interval_hours}小时")

        while self._running:
            try:
                await self.check_and_update()
            except Exception as e:
                logger.error(f"模型更新失败: {e}")

            await asyncio.sleep(self.check_interval_hours * 3600)

    def stop(self):
        """停止调度器"""
        self._running = False
        logger.info("模型更新调度器已停止")

    async def check_and_update(self):
        """检查并更新模型"""
        logger.info("开始检查模型更新...")

        new_data = await self._fetch_new_data()

        if len(new_data) < self.learner.config.min_data_for_update:
            logger.info(f"新数据量不足({len(new_data)})，跳过更新")
            return

        should_retrain, reason = self.learner.should_full_retrain()

        if should_retrain:
            logger.info(f"触发全量重训练: {reason}")
            await self._full_retrain(new_data)
        else:
            logger.info("执行增量更新")
            await self._incremental_update(new_data)

    async def _fetch_new_data(self) -> pd.DataFrame:
        """获取新数据"""
        try:
            data = await self.collector.collect_notes(
                category="all",
                limit=500
            )

            if not data:
                return pd.DataFrame()

            records = []
            for note in data:
                records.append({
                    "note_id": note.note_id,
                    "title": note.title,
                    "content": note.content,
                    "category": note.category,
                    "published_at": note.published_at,
                    "likes_count": note.likes_count,
                    "collects_count": note.collects_count,
                    "comments_count": note.comments_count,
                    "shares_count": note.shares_count
                })

            return pd.DataFrame(records)

        except Exception as e:
            logger.error(f"获取新数据失败: {e}")
            return pd.DataFrame()

    async def _incremental_update(self, new_data: pd.DataFrame):
        """执行增量更新"""
        result = self.learner.incremental_train(new_data)
        logger.info(f"增量更新完成: {result}")

    async def _full_retrain(self, new_data: pd.DataFrame):
        """执行全量重训练"""
        base_data = await self._fetch_all_data()

        if len(base_data) > 0:
            combined_data = pd.concat([base_data, new_data], ignore_index=True)
        else:
            combined_data = new_data

        result = self.learner.full_retrain(combined_data)
        logger.info(f"全量重训练完成: {result}")

    async def _fetch_all_data(self) -> pd.DataFrame:
        """获取所有历史数据"""
        try:
            data = await self.collector.collect_notes(
                category="all",
                limit=5000
            )

            if not data:
                return pd.DataFrame()

            records = []
            for note in data:
                records.append({
                    "note_id": note.note_id,
                    "title": note.title,
                    "content": note.content,
                    "category": note.category,
                    "published_at": note.published_at,
                    "likes_count": note.likes_count,
                    "collects_count": note.collects_count,
                    "comments_count": note.comments_count,
                    "shares_count": note.shares_count
                })

            return pd.DataFrame(records)

        except Exception as e:
            logger.error(f"获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_status(self) -> Dict:
        """获取调度器状态"""
        return {
            "running": self._running,
            "check_interval_hours": self.check_interval_hours,
            "learner_stats": self.learner.get_stats()
        }
