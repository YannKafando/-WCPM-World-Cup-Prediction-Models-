#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include <random>
#include <vector>

namespace py = pybind11;

py::dict simulate_match_fast(double lambda_a, double lambda_b, int n_simulations) {
    std::mt19937 rng(42);
    std::poisson_distribution<int> dist_a(lambda_a);
    std::poisson_distribution<int> dist_b(lambda_b);
    int home_wins = 0;
    int draws = 0;
    int away_wins = 0;
    for (int i = 0; i < n_simulations; ++i) {
        int ha = dist_a(rng);
        int hb = dist_b(rng);
        if (ha > hb) home_wins++;
        else if (ha < hb) away_wins++;
        else draws++;
    }
    py::dict out;
    out["home_win"] = static_cast<double>(home_wins) / n_simulations;
    out["draw"] = static_cast<double>(draws) / n_simulations;
    out["away_win"] = static_cast<double>(away_wins) / n_simulations;
    return out;
}

PYBIND11_MODULE(football_cpp, m) {
    m.def("simulate_match_fast", &simulate_match_fast, "Fast Monte Carlo simulation");
}
