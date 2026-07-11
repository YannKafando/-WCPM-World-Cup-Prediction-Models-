"""
core/match.py
Gestion des matchs, des confrontations directes (H2H) et des métriques associées.
Contient les classes Match, HeadToHead, MatchStatsCalculator et StreakManager.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Set
from collections import defaultdict, Counter
import math
import json
import hashlib
import numpy as np
import pandas as pd

from core.team import Team, Player, MatchResult


@dataclass
class Match:
    """
    Structure complète pour un match à venir ou passé.
    """
    id: str
    home_team: Team
    away_team: Team
    date: datetime
    competition: str
    venue: str
    referee: Optional[str] = None
    home_goals: Optional[int] = None
    away_goals: Optional[int] = None
    is_finished: bool = False

    # Métriques pré-match
    home_xg_expected: float = 0.0
    away_xg_expected: float = 0.0
    home_win_prob: float = 0.0
    draw_prob: float = 0.0
    away_win_prob: float = 0.0

    # Métriques post-match
    home_xg: float = 0.0
    away_xg: float = 0.0
    home_possession: float = 0.0
    away_possession: float = 0.0
    home_shots: int = 0
    away_shots: int = 0
    home_shots_on_target: int = 0
    away_shots_on_target: int = 0
    home_corners: int = 0
    away_corners: int = 0
    home_fouls: int = 0
    away_fouls: int = 0
    home_yellow_cards: int = 0
    away_yellow_cards: int = 0
    home_red_cards: int = 0
    away_red_cards: int = 0

    # Événements
    goals: List[Dict] = field(default_factory=list)  # [{minute, player, assist, team}]
    substitutions: List[Dict] = field(default_factory=list)
    cards: List[Dict] = field(default_factory=list)

    def outcome(self) -> int:
        """0 = home win, 1 = draw, 2 = away win"""
        if self.home_goals is None or self.away_goals is None:
            return -1
        if self.home_goals > self.away_goals:
            return 0
        elif self.home_goals == self.away_goals:
            return 1
        else:
            return 2

    def home_team_win(self) -> bool:
        return self.outcome() == 0

    def away_team_win(self) -> bool:
        return self.outcome() == 2

    def draw(self) -> bool:
        return self.outcome() == 1

    def total_goals(self) -> int:
        if self.home_goals is None or self.away_goals is None:
            return 0
        return self.home_goals + self.away_goals

    def btts(self) -> bool:
        if self.home_goals is None or self.away_goals is None:
            return False
        return self.home_goals > 0 and self.away_goals > 0

    def clean_sheet_home(self) -> bool:
        return self.away_goals == 0

    def clean_sheet_away(self) -> bool:
        return self.home_goals == 0

    def first_goal_minute(self) -> Optional[int]:
        if not self.goals:
            return None
        return min(g["minute"] for g in self.goals)

    def first_goal_team(self) -> Optional[str]:
        if not self.goals:
            return None
        return self.goals[0]["team"]

    def goal_timeline(self) -> Dict[int, Dict]:
        """Retourne un dictionnaire minute -> événement"""
        return {g["minute"]: g for g in self.goals}

    def minutes_goals_scored(self, team: str) -> List[int]:
        """Minutes où l'équipe a marqué"""
        return [g["minute"] for g in self.goals if g["team"] == team]

    def minutes_goals_conceded(self, team: str) -> List[int]:
        """Minutes où l'équipe a encaissé"""
        opponent = self.away_team if team == self.home_team else self.home_team
        return [g["minute"] for g in self.goals if g["team"] == opponent]

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "home_team": self.home_team.name,
            "home_team_id": self.home_team.id,
            "away_team": self.away_team.name,
            "away_team_id": self.away_team.id,
            "date": self.date.isoformat(),
            "competition": self.competition,
            "venue": self.venue,
            "referee": self.referee,
            "home_goals": self.home_goals,
            "away_goals": self.away_goals,
            "is_finished": self.is_finished,
            "home_xg_expected": self.home_xg_expected,
            "away_xg_expected": self.away_xg_expected,
            "home_win_prob": self.home_win_prob,
            "draw_prob": self.draw_prob,
            "away_win_prob": self.away_win_prob,
            "home_xg": self.home_xg,
            "away_xg": self.away_xg,
            "home_possession": self.home_possession,
            "away_possession": self.away_possession,
            "home_shots": self.home_shots,
            "away_shots": self.away_shots,
            "home_shots_on_target": self.home_shots_on_target,
            "away_shots_on_target": self.away_shots_on_target,
            "home_corners": self.home_corners,
            "away_corners": self.away_corners,
            "home_fouls": self.home_fouls,
            "away_fouls": self.away_fouls,
            "home_yellow_cards": self.home_yellow_cards,
            "away_yellow_cards": self.away_yellow_cards,
            "home_red_cards": self.home_red_cards,
            "away_red_cards": self.away_red_cards,
            "goals": self.goals,
            "substitutions": self.substitutions,
            "cards": self.cards,
        }


@dataclass
class HeadToHead:
    """
    Historique des confrontations directes entre deux équipes.
    """
    team_a: Team
    team_b: Team
    matches: List[MatchResult] = field(default_factory=list)

    def total_matches(self) -> int:
        return len(self.matches)

    def team_a_wins(self) -> int:
        return sum(1 for m in self.matches if m.outcome() == 0)

    def draws(self) -> int:
        return sum(1 for m in self.matches if m.outcome() == 1)

    def team_b_wins(self) -> int:
        return sum(1 for m in self.matches if m.outcome() == 2)

    def team_a_goals(self) -> int:
        return sum(m.home_goals for m in self.matches if m.home_team_id == self.team_a.id)

    def team_b_goals(self) -> int:
        return sum(m.away_goals for m in self.matches if m.away_team_id == self.team_b.id)

    def team_a_win_rate(self) -> float:
        if self.total_matches() == 0:
            return 0.0
        return self.team_a_wins() / self.total_matches()

    def draw_rate(self) -> float:
        if self.total_matches() == 0:
            return 0.0
        return self.draws() / self.total_matches()

    def team_b_win_rate(self) -> float:
        if self.total_matches() == 0:
            return 0.0
        return self.team_b_wins() / self.total_matches()

    def avg_goals_a(self) -> float:
        if self.total_matches() == 0:
            return 0.0
        return self.team_a_goals() / self.total_matches()

    def avg_goals_b(self) -> float:
        if self.total_matches() == 0:
            return 0.0
        return self.team_b_goals() / self.total_matches()

    def btts_rate(self) -> float:
        if self.total_matches() == 0:
            return 0.0
        return sum(1 for m in self.matches if m.home_goals > 0 and m.away_goals > 0) / self.total_matches()

    def over_rate(self, threshold: float = 2.5) -> float:
        if self.total_matches() == 0:
            return 0.0
        return sum(1 for m in self.matches if m.total_goals() > threshold) / self.total_matches()

    def home_advantage(self) -> float:
        """
        Calcule l'avantage de l'équipe jouant à domicile dans les H2H.
        Retourne le ratio buts marqués à domicile / buts marqués à l'extérieur.
        """
        home_matches = [m for m in self.matches if m.home_team_id == self.team_a.id]
        away_matches = [m for m in self.matches if m.away_team_id == self.team_a.id]

        if not home_matches or not away_matches:
            return 1.0

        home_goals = sum(m.home_goals for m in home_matches)
        away_goals = sum(m.away_goals for m in away_matches)

        home_avg = home_goals / len(home_matches)
        away_avg = away_goals / len(away_matches)

        if away_avg == 0:
            return 1.5

        return home_avg / away_avg

    def recent_n_matches(self, n: int = 5) -> List[MatchResult]:
        """Retourne les n derniers matchs."""
        return self.matches[-n:]

    def to_dict(self) -> Dict:
        return {
            "total_matches": self.total_matches(),
            "team_a_wins": self.team_a_wins(),
            "draws": self.draws(),
            "team_b_wins": self.team_b_wins(),
            "team_a_goals": self.team_a_goals(),
            "team_b_goals": self.team_b_goals(),
            "team_a_win_rate": self.team_a_win_rate(),
            "draw_rate": self.draw_rate(),
            "team_b_win_rate": self.team_b_win_rate(),
            "avg_goals_a": self.avg_goals_a(),
            "avg_goals_b": self.avg_goals_b(),
            "btts_rate": self.btts_rate(),
            "over_rate_2_5": self.over_rate(2.5),
            "home_advantage": self.home_advantage(),
        }


class MatchStatsCalculator:
    """
    Calcule des métriques avancées à partir des matchs.
    """

    @staticmethod
    def calculate_xg_efficiency(match: Match) -> float:
        """
        Efficacité xG : buts / xG total.
        """
        if match.home_xg + match.away_xg == 0:
            return 0.0
        total_goals = (match.home_goals or 0) + (match.away_goals or 0)
        return total_goals / (match.home_xg + match.away_xg)

    @staticmethod
    def calculate_goal_conversion_rate(match: Match, team: str) -> float:
        """
        Taux de conversion des tirs en buts.
        """
        if team == match.home_team.name:
            shots = match.home_shots
            goals = match.home_goals or 0
        else:
            shots = match.away_shots
            goals = match.away_goals or 0

        if shots == 0:
            return 0.0
        return goals / shots

    @staticmethod
    def calculate_dominance_index(match: Match) -> float:
        """
        Indice de domination (0 = domination away, 1 = domination home).
        """
        factors = []

        # Possession
        total_poss = match.home_possession + match.away_possession
        if total_poss > 0:
            factors.append(match.home_possession / total_poss)

        # Tirs
        total_shots = match.home_shots + match.away_shots
        if total_shots > 0:
            factors.append(match.home_shots / total_shots)

        # xG
        total_xg = match.home_xg + match.away_xg
        if total_xg > 0:
            factors.append(match.home_xg / total_xg)

        # Corners
        total_corners = match.home_corners + match.away_corners
        if total_corners > 0:
            factors.append(match.home_corners / total_corners)

        if not factors:
            return 0.5

        return np.mean(factors)

    @staticmethod
    def calculate_pressure_index(match: Match) -> float:
        """
        Indice de pression (score de pressing exercé).
        Basé sur les tirs concédés par rapport à la possession.
        """
        # Pression = nombre de tirs adverses divisé par leur possession
        # Plus l'indice est élevé, plus l'équipe a pressé
        if match.away_possession > 0:
            away_pressure = match.home_shots / match.away_possession
        else:
            away_pressure = 0

        if match.home_possession > 0:
            home_pressure = match.away_shots / match.home_possession
        else:
            home_pressure = 0

        return max(0.0, min(1.0, (away_pressure + home_pressure) / 2))

    @staticmethod
    def calculate_efficiency_vs_xg(match: Match, team: str) -> float:
        """
        Compare les buts réels au xG attendu.
        > 1 = surperformance, < 1 = sous-performance.
        """
        if team == match.home_team.name:
            goals = match.home_goals or 0
            xg = match.home_xg
        else:
            goals = match.away_goals or 0
            xg = match.away_xg

        if xg == 0:
            return 0.0
        return goals / xg

    @staticmethod
    def calculate_match_importance(match: Match, competition_stage: str = "") -> float:
        """
        Calcule un score d'importance du match (0 à 1).
        """
        importance = 0.0

        # Compétition
        if match.competition == "World Cup":
            importance += 0.4
        elif match.competition in ["Champions League", "Europa League"]:
            importance += 0.3
        elif "Cup" in match.competition:
            importance += 0.2
        else:
            importance += 0.1

        # Stade de la compétition
        if competition_stage in ["Final", "Semi-finals", "Quarter-finals"]:
            importance += 0.3
        elif competition_stage in ["Group Stage"]:
            importance += 0.05

        # Enjeu pour les équipes (à ajouter via d'autres paramètres)
        return min(1.0, importance)


class StreakManager:
    """
    Gère les séries (streaks) d'une équipe : victoires, défaites, nuls, buts.
    """

    def __init__(self, team: Team, match_results: List[MatchResult]):
        self.team = team
        self.results = match_results

    def win_streak(self) -> int:
        """Nombre de victoires consécutives."""
        streak = 0
        for match in reversed(self.results):
            if match.outcome() == 0:
                streak += 1
            else:
                break
        return streak

    def loss_streak(self) -> int:
        """Nombre de défaites consécutives."""
        streak = 0
        for match in reversed(self.results):
            if match.outcome() == 2:
                streak += 1
            else:
                break
        return streak

    def draw_streak(self) -> int:
        """Nombre de nuls consécutifs."""
        streak = 0
        for match in reversed(self.results):
            if match.outcome() == 1:
                streak += 1
            else:
                break
        return streak

    def unbeaten_streak(self) -> int:
        """Nombre de matchs sans défaite."""
        streak = 0
        for match in reversed(self.results):
            if match.outcome() != 2:
                streak += 1
            else:
                break
        return streak

    def scoring_streak(self) -> int:
        """Nombre de matchs consécutifs avec au moins un but marqué."""
        streak = 0
        for match in reversed(self.results):
            if match.home_team_id == self.team.id:
                goals = match.home_goals
            else:
                goals = match.away_goals
            if goals > 0:
                streak += 1
            else:
                break
        return streak

    def clean_sheet_streak(self) -> int:
        """Nombre de matchs consécutifs sans encaisser de but."""
        streak = 0
        for match in reversed(self.results):
            if match.home_team_id == self.team.id:
                conceded = match.away_goals
            else:
                conceded = match.home_goals
            if conceded == 0:
                streak += 1
            else:
                break
        return streak

    def form_last_n(self, n: int = 5) -> List[str]:
        """Retourne les résultats des n derniers matchs (W, D, L)."""
        form = []
        for match in self.results[-n:]:
            if match.home_team_id == self.team.id:
                if match.home_goals > match.away_goals:
                    form.append("W")
                elif match.home_goals == match.away_goals:
                    form.append("D")
                else:
                    form.append("L")
            else:
                if match.away_goals > match.home_goals:
                    form.append("W")
                elif match.away_goals == match.home_goals:
                    form.append("D")
                else:
                    form.append("L")
        return form

    def points_last_n(self, n: int = 5) -> int:
        """Points pris sur les n derniers matchs."""
        form = self.form_last_n(n)
        points_map = {"W": 3, "D": 1, "L": 0}
        return sum(points_map.get(r, 0) for r in form)

    def goals_scored_last_n(self, n: int = 5) -> int:
        """Buts marqués sur les n derniers matchs."""
        total = 0
        for match in self.results[-n:]:
            if match.home_team_id == self.team.id:
                total += match.home_goals
            else:
                total += match.away_goals
        return total

    def goals_conceded_last_n(self, n: int = 5) -> int:
        """Buts encaissés sur les n derniers matchs."""
        total = 0
        for match in self.results[-n:]:
            if match.home_team_id == self.team.id:
                total += match.away_goals
            else:
                total += match.home_goals
        return total


def generate_match_id(home_team_id: str, away_team_id: str, date: datetime) -> str:
    """Génère un ID unique pour un match."""
    raw = f"{home_team_id}_{away_team_id}_{date.isoformat()}"
    return hashlib.md5(raw.encode()).hexdigest()


def calculate_h2h_advantage(h2h: HeadToHead, team_a_is_home: bool = True) -> float:
    """
    Calcule l'avantage d'une équipe dans les confrontations directes.
    """
    if h2h.total_matches() == 0:
        return 1.0

    # Ratio de victoires
    win_ratio = h2h.team_a_win_rate() / max(0.01, h2h.team_b_win_rate())

    # Ratio de buts
    goal_ratio = h2h.avg_goals_a() / max(0.01, h2h.avg_goals_b())

    # Combinaison
    advantage = (win_ratio * 0.6 + goal_ratio * 0.4)

    # Ajustement pour l'avantage du terrain
    if team_a_is_home:
        advantage *= h2h.home_advantage()

    return max(0.3, min(3.0, advantage))


def calculate_momentum_after_match(match: Match, team: Team) -> float:
    """
    Calcule le changement de momentum après un match.
    """
    if not match.is_finished:
        return 0.0

    if team.id == match.home_team.id:
        goals_scored = match.home_goals or 0
        goals_conceded = match.away_goals or 0
    else:
        goals_scored = match.away_goals or 0
        goals_conceded = match.home_goals or 0

    if match.outcome() == 0 and team.id == match.home_team.id:
        return 0.15 * (goals_scored - goals_conceded)
    elif match.outcome() == 2 and team.id == match.away_team.id:
        return 0.15 * (goals_scored - goals_conceded)
    elif match.outcome() == 1:
        return 0.0
    else:
        return -0.15 * (goals_conceded - goals_scored)