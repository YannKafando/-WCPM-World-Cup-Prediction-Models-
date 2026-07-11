from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from .team import Team


@dataclass
class MatchResult:
    id: str
    home_team_id: str
    away_team_id: str
    home_goals: int
    away_goals: int
    date: datetime
    competition: str = ""
    venue: str = ""

    def outcome(self) -> int:
        if self.home_goals > self.away_goals:
            return 0
        if self.home_goals == self.away_goals:
            return 1
        return 2

    def total_goals(self) -> int:
        return self.home_goals + self.away_goals

    def btts(self) -> bool:
        return self.home_goals > 0 and self.away_goals > 0


@dataclass
class Match:
    id: str
    home_team: Team
    away_team: Team
    date: datetime
    competition: str
    venue: str
    home_goals: Optional[int] = None
    away_goals: Optional[int] = None
    is_finished: bool = False

    def outcome(self) -> int:
        if self.home_goals is None or self.away_goals is None:
            return -1
        if self.home_goals > self.away_goals:
            return 0
        if self.home_goals == self.away_goals:
            return 1
        return 2


@dataclass
class HeadToHead:
    team_a: Team
    team_b: Team
    matches: List[MatchResult] = field(default_factory=list)

    def total_matches(self) -> int:
        return len(self.matches)

    def team_a_wins(self) -> int:
        return sum(1 for m in self.matches if m.outcome() == 0)

    def team_b_wins(self) -> int:
        return sum(1 for m in self.matches if m.outcome() == 2)

    def draws(self) -> int:
        return sum(1 for m in self.matches if m.outcome() == 1)
