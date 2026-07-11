from football_predictor.simulations.monte_carlo import MonteCarloSimulator


def test_simulation():
    sim = MonteCarloSimulator(n_simulations=100)
    result = sim.simulate_match(1.2, 1.0)
    assert set(result.keys()) == {"home_win", "draw", "away_win"}
