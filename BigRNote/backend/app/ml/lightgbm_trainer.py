"""
LightGBM training and inference helpers.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
try:
    import joblib
except ImportError:  # pragma: no cover - optional training dependency
    joblib = None

try:
    import lightgbm as lgb
except ImportError:  # pragma: no cover - optional training dependency
    lgb = None

try:
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import LabelEncoder
except ImportError:  # pragma: no cover - optional training dependency
    mean_absolute_error = None
    mean_squared_error = None
    r2_score = None
    train_test_split = None
    LabelEncoder = None

from app.ml.feature_extractor import NoteFeatures

logger = logging.getLogger("bigrnote.lightgbm")


class _IdentityLabelEncoder:
    def fit_transform(self, values):
        mapping: Dict[str, int] = {}
        encoded = []
        for value in values:
            if value not in mapping:
                mapping[value] = len(mapping)
            encoded.append(mapping[value])
        return np.array(encoded, dtype=np.int32)


class LightGBMModelTrainer:
    """Train and serve a score model for note performance."""

    CATEGORIES = [
        "food",
        "fashion",
        "tech",
        "travel",
        "beauty",
        "fitness",
        "lifestyle",
        "home",
    ]

    BASE_FEATURE_COLUMNS = [
        "title_length",
        "title_word_count",
        "content_length",
        "content_word_count",
        "image_count",
        "video_count",
        "tag_count",
        "has_emoji_in_title",
        "emoji_count",
        "has_number_in_title",
        "has_question",
        "has_call_to_action",
        "paragraph_count",
        "avg_paragraph_length",
        "has_list_format",
        "title_sentiment",
        "content_sentiment",
        "readability_score",
        "hook_strength",
        "has_number_hook",
        "has_emotion_hook",
        "has_suspense_hook",
        "has_authority_hook",
        "tag_reach_score",
        "tag_competition",
        "tag_match_score",
        "publish_hour",
        "publish_day",
        "cover_brightness",
        "cover_contrast",
        "cover_saturation",
        "cover_has_text",
        "image_aesthetics_score",
        "title_content_consistency",
        "information_density",
        "originality_score",
        "category_avg_likes",
        "category_avg_collects",
        "competitive_score",
    ]

    DERIVED_FEATURE_COLUMNS = [
        "publish_hour_sin",
        "publish_hour_cos",
        "publish_day_sin",
        "publish_day_cos",
        "category_encoded",
    ]

    def __init__(self, category: str):
        self.category = category
        self.label_encoder = LabelEncoder() if LabelEncoder is not None else _IdentityLabelEncoder()
        self.model: Optional[Any] = None
        self.feature_names: List[str] = []
        self.metrics: Dict[str, float] = {}

    @staticmethod
    def _training_stack_available() -> bool:
        return all(
            dependency is not None
            for dependency in (
                joblib,
                lgb,
                mean_absolute_error,
                mean_squared_error,
                r2_score,
                train_test_split,
            )
        )

    def prepare_features(self, df: pd.DataFrame) -> np.ndarray:
        """Normalize dataframe columns into the training feature matrix."""
        frame = df.copy()

        for column in self.BASE_FEATURE_COLUMNS:
            if column not in frame.columns:
                frame[column] = 0

        if "category" not in frame.columns:
            frame["category"] = self.category

        frame["publish_hour_sin"] = np.sin(2 * np.pi * frame["publish_hour"] / 24)
        frame["publish_hour_cos"] = np.cos(2 * np.pi * frame["publish_hour"] / 24)
        frame["publish_day_sin"] = np.sin(2 * np.pi * frame["publish_day"] / 7)
        frame["publish_day_cos"] = np.cos(2 * np.pi * frame["publish_day"] / 7)
        frame["category_encoded"] = self.label_encoder.fit_transform(frame["category"].astype(str))

        self.feature_names = self.BASE_FEATURE_COLUMNS + self.DERIVED_FEATURE_COLUMNS
        matrix = frame[self.feature_names].astype(np.float32).to_numpy()
        return np.nan_to_num(matrix, nan=0.0, posinf=0.0, neginf=0.0)

    def prepare_target(self, df: pd.DataFrame) -> np.ndarray:
        """Build a normalized engagement target."""
        frame = df.copy()
        for column in ["likes_count", "collects_count", "comments_count", "shares_count"]:
            if column not in frame.columns:
                frame[column] = 0

        def normalize(series: pd.Series) -> pd.Series:
            min_value = series.min()
            max_value = series.max()
            if max_value == min_value:
                return pd.Series(0.5, index=series.index)
            return (series - min_value) / (max_value - min_value)

        likes = normalize(frame["likes_count"])
        collects = normalize(frame["collects_count"])
        comments = normalize(frame["comments_count"])
        target = likes * 0.3 + collects * 0.5 + comments * 0.2
        return target.to_numpy(dtype=np.float32)

    def train(self, df: pd.DataFrame, save_path: Optional[str] = None) -> Dict:
        if not self._training_stack_available():
            raise RuntimeError("Training dependencies are not installed")
        logger.info("Training %s model", self.category)

        X = self.prepare_features(df)
        y = self.prepare_target(df)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        train_data = lgb.Dataset(X_train, label=y_train)
        valid_data = lgb.Dataset(X_test, label=y_test, reference=train_data)
        params = {
            "objective": "regression",
            "metric": ["rmse", "mae"],
            "boosting_type": "gbdt",
            "num_leaves": 31,
            "learning_rate": 0.05,
            "feature_fraction": 0.8,
            "bagging_fraction": 0.8,
            "bagging_freq": 5,
            "min_child_samples": 20,
            "reg_alpha": 0.1,
            "reg_lambda": 0.1,
            "verbose": -1,
            "num_threads": 0,
        }

        self.model = lgb.train(
            params,
            train_data,
            num_boost_round=1000,
            valid_sets=[train_data, valid_data],
            valid_names=["train", "valid"],
            callbacks=[
                lgb.early_stopping(stopping_rounds=50),
                lgb.log_evaluation(period=100),
            ],
        )

        self.metrics = self.evaluate(X_test, y_test)
        if save_path:
            self.save(save_path)

        return {
            "metrics": self.metrics,
            "feature_importance": self.get_feature_importance(),
        }

    def evaluate(self, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, float]:
        if self.model is None:
            return {"rmse": 0.0, "mae": 0.0, "r2": 0.0, "mape": 0.0}

        predictions = self.model.predict(X_test)
        return {
            "rmse": float(np.sqrt(mean_squared_error(y_test, predictions))),
            "mae": float(mean_absolute_error(y_test, predictions)),
            "r2": float(r2_score(y_test, predictions)),
            "mape": float(np.mean(np.abs((y_test - predictions) / (y_test + 1))) * 100),
        }

    def predict(self, features: NoteFeatures) -> Dict:
        if self.model is None:
            return {"score": 50.0, "confidence": 0.5, "model_used": "fallback"}

        vector = self._build_prediction_vector(features)
        raw_score = float(self.model.predict(vector)[0])
        score = float(np.clip(raw_score * 100, 0, 100))
        confidence = min(0.95, 0.5 + self.metrics.get("r2", 0.0) * 0.5)
        return {
            "score": round(score, 1),
            "confidence": round(confidence, 2),
            "model_used": self.category,
        }

    def _build_prediction_vector(self, features: NoteFeatures) -> np.ndarray:
        row = {name: getattr(features, name, 0) for name in self.BASE_FEATURE_COLUMNS}
        row["publish_hour_sin"] = np.sin(2 * np.pi * row["publish_hour"] / 24)
        row["publish_hour_cos"] = np.cos(2 * np.pi * row["publish_hour"] / 24)
        row["publish_day_sin"] = np.sin(2 * np.pi * row["publish_day"] / 7)
        row["publish_day_cos"] = np.cos(2 * np.pi * row["publish_day"] / 7)
        row["category_encoded"] = 0

        if not self.feature_names:
            self.feature_names = self.BASE_FEATURE_COLUMNS + self.DERIVED_FEATURE_COLUMNS

        values = [row.get(name, 0) for name in self.feature_names]
        matrix = np.array(values, dtype=np.float32).reshape(1, -1)
        return np.nan_to_num(matrix, nan=0.0, posinf=0.0, neginf=0.0)

    def get_feature_importance(self) -> List[Dict]:
        if self.model is None or not self.feature_names:
            return []

        importance = self.model.feature_importance(importance_type="gain")
        pairs = sorted(
            zip(self.feature_names, importance),
            key=lambda item: item[1],
            reverse=True,
        )
        return [
            {"feature": name, "importance": float(value)}
            for name, value in pairs[:20]
        ]

    def save(self, path: str) -> None:
        if joblib is None:
            raise RuntimeError("joblib is not installed")
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "model": self.model,
                "label_encoder": self.label_encoder,
                "feature_names": self.feature_names,
                "category": self.category,
                "metrics": self.metrics,
            },
            target,
        )
        logger.info("Saved model to %s", target)

    @classmethod
    def load(cls, path: str) -> "LightGBMModelTrainer":
        if joblib is None:
            raise RuntimeError("joblib is not installed")
        data = joblib.load(path)
        trainer = cls(data["category"])
        trainer.model = data["model"]
        trainer.label_encoder = data["label_encoder"]
        trainer.feature_names = data["feature_names"]
        trainer.metrics = data.get("metrics", {})
        return trainer


class ModelEnsemble:
    """Load and query per-category and global models."""

    def __init__(self, models_dir: str = "models"):
        self.models_dir = Path(models_dir)
        self.models: Dict[str, LightGBMModelTrainer] = {}
        self.global_model: Optional[LightGBMModelTrainer] = None
        self.models_dir.mkdir(exist_ok=True)

    def train_all(self, df: pd.DataFrame) -> Dict:
        if not LightGBMModelTrainer._training_stack_available():
            raise RuntimeError("Training dependencies are not installed")
        results = {}

        self.global_model = LightGBMModelTrainer("global")
        results["global"] = self.global_model.train(
            df,
            save_path=str(self.models_dir / "global_model.pkl"),
        )

        for category in LightGBMModelTrainer.CATEGORIES:
            category_df = df[df["category"] == category]
            if len(category_df) < 50:
                logger.warning(
                    "Skipping %s model because only %s samples are available",
                    category,
                    len(category_df),
                )
                continue

            trainer = LightGBMModelTrainer(category)
            results[category] = trainer.train(
                category_df,
                save_path=str(self.models_dir / f"{category}_model.pkl"),
            )
            self.models[category] = trainer

        return results

    def predict(self, features: NoteFeatures, category: Optional[str] = None) -> Dict:
        if category and category in self.models:
            return self.models[category].predict(features)

        if self.global_model:
            return self.global_model.predict(features)

        return {"score": 50.0, "confidence": 0.3, "model_used": "default"}

    def load_all(self) -> None:
        if joblib is None:
            logger.warning("Skipping model loading because joblib is not installed")
            return
        global_path = self.models_dir / "global_model.pkl"
        if global_path.exists():
            self.global_model = LightGBMModelTrainer.load(str(global_path))
            logger.info("Loaded global model")

        for category in LightGBMModelTrainer.CATEGORIES:
            model_path = self.models_dir / f"{category}_model.pkl"
            if model_path.exists():
                self.models[category] = LightGBMModelTrainer.load(str(model_path))
                logger.info("Loaded %s model", category)

    def get_summary(self) -> Dict:
        summary = {
            "global_model": {
                "r2": self.global_model.metrics.get("r2", 0) if self.global_model else 0,
                "rmse": self.global_model.metrics.get("rmse", 0) if self.global_model else 0,
            },
            "category_models": {},
        }

        for category, model in self.models.items():
            summary["category_models"][category] = {
                "r2": model.metrics.get("r2", 0),
                "rmse": model.metrics.get("rmse", 0),
            }

        return summary
