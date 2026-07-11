from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class Player:
    id: str
    name: str
    position: str
    age: int
    nationality: str = ""
    height_cm: int = 0
    weight_kg: int = 0
    preferred_foot: str = "right"
    matches_played: int = 0
    minutes_played: int = 0
    goals: int = 0
    assists: int = 0
    xg_per_90: float = 0.0
    xa_per_90: float = 0.0
    shots_per_90: float = 0.0
    passes_accuracy_pct: float = 0.0
    tackles_per_90: float = 0.0
    interceptions_per_90: float = 0.0
    is_injured: bool = False
    fatigue_index: float = 0.5
    market_value_euros: int = 0

    def goals_per_90(self) -> float:
        if self.minutes_played == 0:
            return 0.0
        return self.goals / (self.minutes_played / 90.0)

    def assists_per_90(self) -> float:
        if self.minutes_played == 0:
            return 0.0
        return self.assists / (self.minutes_played / 90.0)

    def is_available(self) -> bool:
        return not self.is_injured and self.fatigue_index < 0.85

    def calculate_goal_probability(self, opponent_defense_strength: float) -> float:
        base = 0.05 + self.goals_per_90() * 0.08
        base *= max(0.4, 1.0 - opponent_defense_strength * 0.15)
        return min(0.95, max(0.01, base))


@dataclass
class Team:
    id: str
    name: str
    short_name: str
    country: str
    league: str
    fifa_ranking: int = 0
    elo_rating: float = 1500.0
    players: List[Player] = field(default_factory=list)
    matches_played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_scored: int = 0
    goals_conceded: int = 0
    xg_avg: float = 0.0
    xga_avg: float = 0.0
    possession_avg: float = 0.0
    ppda: float = 0.0
    recent_matches: List["MatchResult"] = field(default_factory=list)

    def points(self) -> int:
        return self.wins * 3 + self.draws

    def points_per_game(self) -> float:
        if self.matches_played == 0:
            return 0.0
        return self.points() / self.matches_played

    def win_rate(self) -> float:
        if self.matches_played == 0:
            return 0.0
        return self.wins / self.matches_played

    def add_player(self, player: Player) -> None:
        self.players.append(player)

    def get_players_by_position(self, position: str) -> List[Player]:
        return [p for p in self.players if p.position == position]

    def get_recent_form(self, n: int = 5) -> List[str]:
        results: List[str] = []
        for match in self.recent_matches[-n:]:
            if match.home_team_id == self.id:
                if match.home_goals > match.away_goals:
                    results.append("W")
                elif match.home_goals == match.away_goals:
                    results.append("D")
                else:
                    results.append("L")
            else:
                if match.away_goals > match.home_goals:
                    results.append("W")
                elif match.away_goals == match.home_goals:
                    results.append("D")
                else:
                    results.append("L")
        return results

    def recent_form_momentum(self, n: int = 5) -> float:
        form = self.get_recent_form(n)
        points_map = {"W": 3, "D": 1, "L": 0}
        if not form:
            return 0.0
        weighted_sum = sum(points_map[result] * (idx + 1) for idx, result in enumerate(form))
        return weighted_sum / sum(range(1, len(form) + 1))

    def get_starting_xi(self, formation: str = "4-3-3") -> List[Player]:
        available = [p for p in self.players if p.is_available()]
        available.sort(key=lambda p: (p.matches_played, p.goals), reverse=True)
        return available[:11]

    def calculate_attacking_power(self) -> float:
        squad = sum(p.goals_per_90() + p.assists_per_90() for p in self.players if p.is_available())
        return max(0.3, min(3.5, 0.2 + self.xg_avg + squad / 10.0))

    def calculate_defensive_power(self) -> float:
        return max(0.3, min(3.5, 0.2 + self.xga_avg * 0.7 + self.ppda * 0.02))

    def calculate_home_advantage(self) -> float:
        return 0.12 + max(0.0, (self.elo_rating - 1500.0) / 10000.0)
