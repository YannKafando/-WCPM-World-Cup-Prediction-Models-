from __future__ import annotations

from typing import Dict, List, Tuple
import matplotlib.pyplot as plt


class Dashboard:
    def __init__(self) -> None:
        self.fig, self.ax = plt.subplots(1, 2, figsize=(10, 4))

    def plot_probabilities(self, probs: Dict[str, float]) -> None:
        labels = list(probs.keys())
        values = list(probs.values())
        self.ax[0].bar(labels, values)
        self.ax[0].set_title("Probabilités")

    def plot_score_distribution(self, distribution: Dict[Tuple[int, int], float]) -> None:
        self.ax[1].bar([str(k) for k in distribution.keys()], list(distribution.values()))
        self.ax[1].set_title("Distribution des scores")

    def save(self, path: str = "prediction_report.png") -> None:
        self.fig.tight_layout()
        self.fig.savefig(path)

    def show(self) -> None:
        plt.show()
