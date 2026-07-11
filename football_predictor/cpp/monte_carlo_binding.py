from __future__ import annotations

try:
    from football_predictor.cpp.football_cpp import simulate_match_fast
except Exception:  # pragma: no cover
    def simulate_match_fast(lambda_a: float, lambda_b: float, n_simulations: int = 100000):
        import numpy as np
        rng = np.random.default_rng(42)
        home_goals = rng.poisson(lambda_a, size=n_simulations)
        away_goals = rng.poisson(lambda_b, size=n_simulations)
        return {
            "home_win": float(np.mean(home_goals > away_goals)),
            "draw": float(np.mean(home_goals == away_goals)),
            "away_win": float(np.mean(home_goals < away_goals)),
        }
