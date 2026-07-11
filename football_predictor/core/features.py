from __future__ import annotations

import math
from typing import Dict, List, Tuple
import numpy as np


class FeatureExtractor:
    """Extracteur de features compact mais extensible pour la prédiction."""

    def __init__(self) -> None:
        self.feature_names: List[str] = []

    def extract(self, raw_data: dict) -> np.ndarray:
        base: Dict[str, float] = {}
        home = raw_data.get("home", {})
        away = raw_data.get("away", {})

        home_stats = home.get("team_stats", {})
        away_stats = away.get("team_stats", {})
        base.update(self._team_stats_features(home_stats, "home"))
        base.update(self._team_stats_features(away_stats, "away"))
        base.update(self._differential_features(raw_data))
        base.update(self._h2h_features(raw_data.get("h2h", {})))
        base.update(self._weather_features(raw_data.get("weather", {})))
        base.update(self._psychological_features(raw_data.get("psychology", {})))
        base.update(self._contextual_features(raw_data))

        ordered = [k for k, _ in sorted(base.items())]
        self.feature_names = ordered
        vector = []
        for name in ordered:
            vector.append(float(base.get(name, 0.0)))

        polynomial = self._polynomial_features(base)
        for name, value in polynomial.items():
            self.feature_names.append(name)
            vector.append(float(value))

        return np.asarray(vector, dtype=float)

    def _team_stats_features(self, stats: dict, prefix: str) -> dict:
        result = {}
        for key, value in stats.items():
            if isinstance(value, (int, float)):
                result[f"{prefix}_{key}"] = float(value)
        return result

    def _differential_features(self, raw: dict) -> dict:
        home = raw.get("home", {}).get("team_stats", {})
        away = raw.get("away", {}).get("team_stats", {})
        result = {}
        for key in sorted(set(home.keys()) | set(away.keys())):
            if isinstance(home.get(key), (int, float)) and isinstance(away.get(key), (int, float)):
                h = float(home.get(key, 0.0))
                a = float(away.get(key, 0.0))
                result[f"diff_{key}"] = h - a
                result[f"ratio_{key}"] = (h / (a + 1e-6)) if a else h
        return result

    def _h2h_features(self, h2h: dict) -> dict:
        return {
            "h2h_home_wins": float(h2h.get("home_wins", 0)),
            "h2h_draws": float(h2h.get("draws", 0)),
            "h2h_away_wins": float(h2h.get("away_wins", 0)),
            "h2h_avg_goals": float(h2h.get("avg_goals", 0.0)),
        }

    def _weather_features(self, weather: dict) -> dict:
        return {
            "weather_temp": float(weather.get("temperature_c", 20.0)),
            "weather_wind": float(weather.get("wind_kph", 0.0)),
            "weather_rain": float(weather.get("rain_mm", 0.0)),
            "weather_pressure": float(weather.get("pressure_hpa", 1010.0)),
        }

    def _psychological_features(self, psych: dict) -> dict:
        return {
            "psych_confidence": float(psych.get("confidence", 5.0)),
            "psych_stress": float(psych.get("stress", 5.0)),
            "psych_cohesion": float(psych.get("cohesion", 0.5)),
            "psych_big_five": float(psych.get("big_five", 0.5)),
        }

    def _contextual_features(self, raw: dict) -> dict:
        competition = raw.get("competition", "")
        venue = raw.get("venue", "")
        return {
            "context_competition": 1.0 if competition else 0.0,
            "context_home": 1.0 if venue.lower() == "home" else 0.0,
            "context_important": 1.0 if "world" in competition.lower() else 0.0,
        }

    def _polynomial_features(self, base: dict) -> dict:
        features = {}
        selected = [k for k in sorted(base.keys()) if isinstance(base[k], (int, float))][:50]
        for idx, left in enumerate(selected):
            for right in selected[idx:idx + 40]:
                if len(features) >= 2000:
                    return features
                name = f"poly_{left}__{right}"
                value = float(base[left] * base[right])
                features[name] = value
        return features
