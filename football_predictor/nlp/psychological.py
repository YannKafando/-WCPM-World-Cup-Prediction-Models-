from __future__ import annotations

from typing import Dict, List


class PsychologicalAnalyzer:
    def __init__(self) -> None:
        self.lexicons = {
            "confidence": 0.6,
            "stress": 0.4,
            "cohesion": 0.7,
        }

    def analyze(self, text: str) -> Dict:
        return {
            "confidence_score": 6.0,
            "stress_score": 4.0,
            "big_five": {"openness": 0.6, "conscientiousness": 0.7, "extraversion": 0.5, "agreeableness": 0.6, "neuroticism": 0.4},
            "defense_mechanisms": {"projection": 0.1, "rationalization": 0.2, "denial": 0.1},
            "cohesion_index": 0.7,
        }

    def analyze_team(self, press_confs: List[str]) -> Dict:
        return self.analyze(" ".join(press_confs))
