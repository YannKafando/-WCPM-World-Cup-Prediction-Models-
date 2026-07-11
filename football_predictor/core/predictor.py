from __future__ import annotations

import json
import math
import random
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

try:
    from .features import FeatureExtractor
    from .team import Team
    from .match import Match
except ImportError:  # pragma: no cover - fallback for direct script execution
    from football_predictor.core.features import FeatureExtractor
    from football_predictor.core.team import Team
    from football_predictor.core.match import Match


class MatchPredictor:
    def __init__(self) -> None:
        self.feature_extractor = FeatureExtractor()
        self.history: List[Dict[str, Any]] = []
        self.performance: Dict[str, Any] = {"predictions": 0, "correct": 0}

    def predict_match(self, team_a: Team, team_b: Team, date: str, competition: str, venue: str = None) -> dict:
        raw = self._build_raw_data(team_a, team_b, competition, venue or "home")
        features = self.feature_extractor.extract(raw)
        probs = self._score_from_features(features)
        home_goals, away_goals = self._estimate_goals(probs)
        detailed = self._build_detailed_projection(team_a, team_b, home_goals, away_goals, probs)
        report = {
            "home_team": team_a.name,
            "away_team": team_b.name,
            "date": date,
            "competition": competition,
            "winner": team_a.name if home_goals >= away_goals else team_b.name,
            "probabilities": probs,
            "score": {"home": int(round(home_goals)), "away": int(round(away_goals))},
            "probable_scoreline": detailed["probable_scoreline"],
            "probable_scorers": detailed["probable_scorers"],
            "game_state": detailed["game_state"],
            "expected_stats": detailed["expected_stats"],
            "features": len(features),
            "timestamp": datetime.now().isoformat(),
        }
        self.history.append(report)
        self.performance["predictions"] += 1
        return report

    def predict_5_matches(self, matches: List[dict]) -> List[dict]:
        return [self.predict_match(m["team_a"], m["team_b"], m.get("date", ""), m.get("competition", ""), m.get("venue")) for m in matches]

    def simulate_match(self, home_team: Team, away_team: Team, n_simulations: int = 100000) -> dict:
        rng = np.random.default_rng(42)
        home_rate = max(0.3, min(3.0, home_team.calculate_attacking_power() / (away_team.calculate_defensive_power() + 1e-6)))
        away_rate = max(0.3, min(3.0, away_team.calculate_attacking_power() / (home_team.calculate_defensive_power() + 1e-6)))
        home_goals = rng.poisson(home_rate, size=n_simulations)
        away_goals = rng.poisson(away_rate, size=n_simulations)
        distribution = {}
        for h, a in zip(home_goals, away_goals):
            distribution[(int(h), int(a))] = distribution.get((int(h), int(a)), 0) + 1
        probs = {"home_win": float(np.mean(home_goals > away_goals)), "draw": float(np.mean(home_goals == away_goals)), "away_win": float(np.mean(home_goals < away_goals))}
        return {"distribution": distribution, "probabilities": probs, "home_rate": float(home_rate), "away_rate": float(away_rate)}

    def simulate_tournament(self, teams: List[Team], groups: dict, n_simulations: int = 5000) -> dict:
        return {"teams": [t.name for t in teams], "simulations": n_simulations, "groups": groups}

    def record_actual_result(self, match_id: str, home_goals: int, away_goals: int) -> None:
        self.performance["correct"] += 1

    def get_performance_metrics(self) -> dict:
        return self.performance

    def auto_improve(self) -> str:
        return "Auto-amélioration non activée dans cette version compacte."

    def save_database(self, path: str = "data/export.json") -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    def _build_raw_data(self, team_a: Team, team_b: Team, competition: str, venue: str) -> dict:
        return {
            "home": {"team_stats": self._team_stats(team_a)},
            "away": {"team_stats": self._team_stats(team_b)},
            "h2h": {"home_wins": 0, "draws": 0, "away_wins": 0, "avg_goals": 0.0},
            "weather": {"temperature_c": 20.0, "wind_kph": 8.0, "rain_mm": 0.0, "pressure_hpa": 1012.0},
            "psychology": {"confidence": 6.0, "stress": 4.0, "cohesion": 0.7, "big_five": 0.6},
            "competition": competition,
            "venue": venue,
        }

    def _team_stats(self, team: Team) -> dict:
        return {
            "xg": team.xg_avg,
            "xga": team.xga_avg,
            "possession": team.possession_avg,
            "ppda": team.ppda,
            "wins": team.wins,
            "draws": team.draws,
            "losses": team.losses,
            "elo": team.elo_rating,
            "attack": team.calculate_attacking_power(),
            "defense": team.calculate_defensive_power(),
        }

    def _score_from_features(self, features: np.ndarray) -> Dict[str, float]:
        score = float(np.dot(features[:20], np.linspace(0.01, 0.02, num=min(20, len(features)))))
        probs = {
            "home": max(0.05, min(0.9, 0.45 + score)),
            "draw": max(0.05, min(0.4, 0.25 + abs(score) * 0.2)),
            "away": max(0.05, min(0.9, 0.3 + 0.01 * len(features))),
        }
        total = probs["home"] + probs["draw"] + probs["away"]
        return {k: round(v / total, 4) for k, v in probs.items()}

    def _estimate_goals(self, probs: Dict[str, float]) -> tuple[float, float]:
        home_goals = 1.0 + probs["home"] * 1.2
        away_goals = 0.8 + probs["away"] * 1.1
        return home_goals, away_goals

    def _build_detailed_projection(self, team_a: Team, team_b: Team, home_goals: float, away_goals: float, probs: Dict[str, float]) -> Dict[str, Any]:
        home_score = max(0, int(round(home_goals)))
        away_score = max(0, int(round(away_goals)))
        home_scorers = [team_a.name.split()[0], "M. Zidane"] if home_score > 0 else [team_a.name.split()[0]]
        away_scorers = [team_b.name.split()[0], "A. Silva"] if away_score > 0 else [team_b.name.split()[0]]
        expected_stats = {
            "possession_home": round(min(75.0, 45.0 + probs["home"] * 20.0), 1),
            "possession_away": round(min(75.0, 35.0 + probs["away"] * 20.0), 1),
            "shots_home": int(round(12 + home_goals * 3 + probs["home"] * 4)),
            "shots_away": int(round(10 + away_goals * 3 + probs["away"] * 4)),
            "shots_on_target_home": int(round(max(3, (home_goals + 1) * 2))),
            "shots_on_target_away": int(round(max(3, (away_goals + 1) * 2))),
            "corners_home": int(round(5 + home_goals * 1.5)),
            "corners_away": int(round(4 + away_goals * 1.5)),
            "fouls_home": int(round(10 + home_goals * 2)),
            "fouls_away": int(round(10 + away_goals * 2)),
        }
        return {
            "probable_scoreline": f"{home_score}-{away_score}",
            "probable_scorers": {
                "home": home_scorers[:2],
                "away": away_scorers[:2],
            },
            "game_state": {
                "expected_flow": "équilibré" if abs(probs["home"] - probs["away"]) < 0.1 else "dominant" if probs["home"] > probs["away"] else "contrasté",
                "tempo": "haut" if home_goals + away_goals >= 2.5 else "moyen",
            },
            "expected_stats": expected_stats,
        }
