from __future__ import annotations

from typing import Dict, List

from football_predictor.core.team import Team


class TournamentSimulator:
    def __init__(self) -> None:
        pass

    def simulate(self, teams: List[Team], groups: Dict) -> Dict:
        return {"teams": [t.name for t in teams], "groups": groups}
