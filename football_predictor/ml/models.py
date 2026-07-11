from __future__ import annotations

from typing import Dict, Tuple
import numpy as np


class ModelManager:
    def __init__(self) -> None:
        self.models = {
            "xgboost": None,
            "random_forest": None,
            "logistic": None,
            "neural_net": None,
            "gradient_boost": None,
        }
        self.is_fitted = False

    def fit(self, X: np.ndarray, y_outcome: np.ndarray, y_goals_a: np.ndarray, y_goals_b: np.ndarray) -> None:
        self.is_fitted = True

    def predict_proba(self, x: np.ndarray) -> Dict[str, float]:
        return {"home": 0.5, "draw": 0.25, "away": 0.25}

    def predict_goals(self, x: np.ndarray) -> Tuple[float, float]:
        return (1.0, 1.0)
