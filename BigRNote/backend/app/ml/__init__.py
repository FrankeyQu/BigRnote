"""ML package exports with optional training dependencies."""

from app.ml.feature_extractor import FeatureExtractor, NoteFeatures

try:  # pragma: no cover - optional heavy training stack
    from app.ml.lightgbm_trainer import LightGBMModelTrainer, ModelEnsemble
except ImportError:  # pragma: no cover
    LightGBMModelTrainer = None
    ModelEnsemble = None

__all__ = [
    "FeatureExtractor",
    "NoteFeatures",
    "LightGBMModelTrainer",
    "ModelEnsemble",
]
