from __future__ import annotations

from typing import Dict, List
import numpy as np

from football_predictor.core.team import Team


class MonteCarloSimulator:
    def __init__(self, n_simulations: int = 100000, seed: int = 42):
        self.n = n_simulations
        self.rng = np.random.default_rng(seed)

    def simulate_match(self, lambda_a: float, lambda_b: float, lambda_a_std: float = 0.2, lambda_b_std: float = 0.2) -> Dict:
        home_goals = self.rng.poisson(lambda_a, size=self.n)
        away_goals = self.rng.poisson(lambda_b, size=self.n)
        return {
            "home_win": float(np.mean(home_goals > away_goals)),
            "draw": float(np.mean(home_goals == away_goals)),
            "away_win": float(np.mean(home_goals < away_goals)),
        }

    def simulate_group_stage(self, teams: List[Team], groups: Dict) -> Dict:
        return {"teams": [t.name for t in teams], "groups": groups}
