"""
core/team.py
Définit les structures de données pour les équipes, les joueurs et les matchs.
Contient également des méthodes pour le calcul des métriques de base.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import json
import math
import numpy as np


@dataclass
class Player:
    """
    Structure de données pour un joueur.
    """
    id: str
    name: str
    position: str  # GK, CB, LB, RB, CM, AM, LW, RW, ST
    age: int
    nationality: str
    height_cm: int
    weight_kg: int
    preferred_foot: str  # left, right, both

    # Statistiques de la saison
    matches_played: int = 0
    minutes_played: int = 0
    goals: int = 0
    assists: int = 0
    yellow_cards: int = 0
    red_cards: int = 0

    # Métriques avancées (par 90 minutes)
    xg_per_90: float = 0.0
    xa_per_90: float = 0.0
    shots_per_90: float = 0.0
    shots_on_target_pct: float = 0.0
    passes_accuracy_pct: float = 0.0
    key_passes_per_90: float = 0.0
    dribbles_success_pct: float = 0.0
    tackles_per_90: float = 0.0
    interceptions_per_90: float = 0.0
    clearances_per_90: float = 0.0
    aerial_duels_won_pct: float = 0.0

    # État physique
    is_injured: bool = False
    injury_return_date: Optional[datetime] = None
    fatigue_index: float = 0.5  # 0 = reposé, 1 = épuisé

    # Value
    market_value_euros: int = 0

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "position": self.position,
            "age": self.age,
            "nationality": self.nationality,
            "height_cm": self.height_cm,
            "weight_kg": self.weight_kg,
            "preferred_foot": self.preferred_foot,
            "matches_played": self.matches_played,
            "minutes_played": self.minutes_played,
            "goals": self.goals,
            "assists": self.assists,
            "yellow_cards": self.yellow_cards,
            "red_cards": self.red_cards,
            "xg_per_90": self.xg_per_90,
            "xa_per_90": self.xa_per_90,
            "shots_per_90": self.shots_per_90,
            "shots_on_target_pct": self.shots_on_target_pct,
            "passes_accuracy_pct": self.passes_accuracy_pct,
            "key_passes_per_90": self.key_passes_per_90,
            "dribbles_success_pct": self.dribbles_success_pct,
            "tackles_per_90": self.tackles_per_90,
            "interceptions_per_90": self.interceptions_per_90,
            "clearances_per_90": self.clearances_per_90,
            "aerial_duels_won_pct": self.aerial_duels_won_pct,
            "is_injured": self.is_injured,
            "injury_return_date": self.injury_return_date.isoformat() if self.injury_return_date else None,
            "fatigue_index": self.fatigue_index,
            "market_value_euros": self.market_value_euros,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Player":
        return cls(
            id=data["id"],
            name=data["name"],
            position=data["position"],
            age=data["age"],
            nationality=data["nationality"],
            height_cm=data["height_cm"],
            weight_kg=data["weight_kg"],
            preferred_foot=data["preferred_foot"],
            matches_played=data.get("matches_played", 0),
            minutes_played=data.get("minutes_played", 0),
            goals=data.get("goals", 0),
            assists=data.get("assists", 0),
            yellow_cards=data.get("yellow_cards", 0),
            red_cards=data.get("red_cards", 0),
            xg_per_90=data.get("xg_per_90", 0.0),
            xa_per_90=data.get("xa_per_90", 0.0),
            shots_per_90=data.get("shots_per_90", 0.0),
            shots_on_target_pct=data.get("shots_on_target_pct", 0.0),
            passes_accuracy_pct=data.get("passes_accuracy_pct", 0.0),
            key_passes_per_90=data.get("key_passes_per_90", 0.0),
            dribbles_success_pct=data.get("dribbles_success_pct", 0.0),
            tackles_per_90=data.get("tackles_per_90", 0.0),
            interceptions_per_90=data.get("interceptions_per_90", 0.0),
            clearances_per_90=data.get("clearances_per_90", 0.0),
            aerial_duels_won_pct=data.get("aerial_duels_won_pct", 0.0),
            is_injured=data.get("is_injured", False),
            injury_return_date=datetime.fromisoformat(data["injury_return_date"]) if data.get("injury_return_date") else None,
            fatigue_index=data.get("fatigue_index", 0.5),
            market_value_euros=data.get("market_value_euros", 0),
        )

    def goals_per_90(self) -> float:
        if self.minutes_played == 0:
            return 0.0
        return self.goals / (self.minutes_played / 90.0)

    def assists_per_90(self) -> float:
        if self.minutes_played == 0:
            return 0.0
        return self.assists / (self.minutes_played / 90.0)

    def goal_contribution_per_90(self) -> float:
        return self.goals_per_90() + self.assists_per_90()

    def is_available(self) -> bool:
        return not self.is_injured and self.fatigue_index < 0.85


@dataclass
class Team:
    """
    Structure de données pour une équipe.
    """
    id: str
    name: str
    short_name: str
    country: str
    league: str
    fifa_ranking: int = 0
    elo_rating: float = 1500.0

    # Joueurs
    players: List[Player] = field(default_factory=list)

    # Statistiques de la saison
    matches_played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_scored: int = 0
    goals_conceded: int = 0
    clean_sheets: int = 0

    # Métriques avancées (moyennes par match)
    xg_avg: float = 0.0
    xga_avg: float = 0.0
    possession_avg: float = 0.0
    shots_avg: float = 0.0
    shots_on_target_avg: float = 0.0
    shots_on_target_pct: float = 0.0
    passes_avg: float = 0.0
    passes_accuracy_pct: float = 0.0
    key_passes_avg: float = 0.0
    corners_avg: float = 0.0
    fouls_avg: float = 0.0
    yellow_cards_avg: float = 0.0
    red_cards_avg: float = 0.0
    ppda: float = 0.0  # Passes par action défensive
    high_press_success_pct: float = 0.0
    set_piece_goals_avg: float = 0.0
    counter_attack_goals_avg: float = 0.0

    # Historique des matchs récents
    recent_matches: List["MatchResult"] = field(default_factory=list)
    max_recent_matches: int = 15

    # Squad value
    total_market_value: int = 0

    # Home / Away
    home_wins: int = 0
    home_draws: int = 0
    home_losses: int = 0
    home_goals_scored: int = 0
    home_goals_conceded: int = 0
    away_wins: int = 0
    away_draws: int = 0
    away_losses: int = 0
    away_goals_scored: int = 0
    away_goals_conceded: int = 0

    # World Cup specific
    world_cup_appearances: int = 0
    world_cup_best_result: str = ""  # ex: "Winner", "Finalist", "Semi-finals"
    current_world_cup_group: str = ""
    current_world_cup_points: int = 0
    current_world_cup_goal_diff: int = 0

    def __post_init__(self):
        self.update_recent_form()

    def points(self) -> int:
        return self.wins * 3 + self.draws * 1

    def goal_difference(self) -> int:
        return self.goals_scored - self.goals_conceded

    def points_per_game(self) -> float:
        if self.matches_played == 0:
            return 0.0
        return self.points() / self.matches_played

    def win_rate(self) -> float:
        if self.matches_played == 0:
            return 0.0
        return self.wins / self.matches_played

    def xg_diff(self) -> float:
        return self.xg_avg - self.xga_avg

    def add_player(self, player: Player):
        self.players.append(player)

    def get_players_by_position(self, position: str) -> List[Player]:
        return [p for p in self.players if p.position == position]

    def get_starting_xi(self, formation: str = "4-3-3") -> List[Player]:
        """
        Retourne une composition probable basée sur une formation donnée.
        """
        # Ordre de priorité : meilleurs joueurs disponibles
        available = sorted(
            [p for p in self.players if p.is_available()],
            key=lambda p: p.matches_played,
            reverse=True
        )

        # Mapping position -> formation
        position_map = {
            "4-3-3": {
                "GK": 1, "LB": 1, "CB": 2, "RB": 1,
                "CM": 3, "LW": 1, "RW": 1, "ST": 1
            },
            "4-2-3-1": {
                "GK": 1, "LB": 1, "CB": 2, "RB": 1,
                "CDM": 2, "CAM": 1, "LW": 1, "RW": 1, "ST": 1
            },
            "3-5-2": {
                "GK": 1, "CB": 3,
                "RM": 1, "CM": 3, "LM": 1,
                "ST": 2
            },
            "5-3-2": {
                "GK": 1, "LB": 1, "CB": 3, "RB": 1,
                "CM": 3, "ST": 2
            },
        }

        needed = position_map.get(formation, position_map["4-3-3"])
        xi = []
        for pos, count in needed.items():
            candidates = [p for p in available if p.position == pos]
            xi.extend(candidates[:count])

        # Compléter avec les meilleurs disponibles si besoin
        if len(xi) < 11:
            used_ids = {p.id for p in xi}
            remaining = [p for p in available if p.id not in used_ids]
            xi.extend(remaining[:11 - len(xi)])

        return xi

    def get_recent_form(self, n: int = 5) -> List[str]:
        """
        Retourne les résultats des n derniers matchs (W, D, L).
        """
        results = []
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

    def recent_form_points(self, n: int = 5) -> int:
        form = self.get_recent_form(n)
        points_map = {"W": 3, "D": 1, "L": 0}
        return sum(points_map.get(r, 0) for r in form)

    def recent_form_momentum(self, n: int = 5) -> float:
        """
        Calcule un score de momentum basé sur les n derniers matchs.
        Les matchs récents sont plus pondérés.
        """
        form = self.get_recent_form(n)
        weights = [i / n for i in range(1, n + 1)]
        points_map = {"W": 3, "D": 1, "L": 0}
        weighted_sum = sum(points_map.get(r, 0) * w for r, w in zip(form, weights))
        total_weight = sum(weights)
        return weighted_sum / total_weight if total_weight > 0 else 0.0

    def add_recent_match(self, match: "MatchResult"):
        self.recent_matches.append(match)
        if len(self.recent_matches) > self.max_recent_matches:
            self.recent_matches = self.recent_matches[-self.max_recent_matches:]

    def update_recent_form(self):
        """
        Met à jour les statistiques de forme basées sur les récents matchs.
        """
        n = min(5, len(self.recent_matches))
        if n == 0:
            return

        form = self.get_recent_form(n)
        self.wins = form.count("W")
        self.draws = form.count("D")
        self.losses = form.count("L")

        # Mise à jour des buts sur les récents matchs
        goals_scored = 0
        goals_conceded = 0
        for match in self.recent_matches[-n:]:
            if match.home_team_id == self.id:
                goals_scored += match.home_goals
                goals_conceded += match.away_goals
            else:
                goals_scored += match.away_goals
                goals_conceded += match.home_goals
        self.goals_scored = goals_scored
        self.goals_conceded = goals_conceded
        self.matches_played = n

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "short_name": self.short_name,
            "country": self.country,
            "league": self.league,
            "fifa_ranking": self.fifa_ranking,
            "elo_rating": self.elo_rating,
            "players": [p.to_dict() for p in self.players],
            "matches_played": self.matches_played,
            "wins": self.wins,
            "draws": self.draws,
            "losses": self.losses,
            "goals_scored": self.goals_scored,
            "goals_conceded": self.goals_conceded,
            "clean_sheets": self.clean_sheets,
            "xg_avg": self.xg_avg,
            "xga_avg": self.xga_avg,
            "possession_avg": self.possession_avg,
            "shots_avg": self.shots_avg,
            "shots_on_target_avg": self.shots_on_target_avg,
            "shots_on_target_pct": self.shots_on_target_pct,
            "passes_avg": self.passes_avg,
            "passes_accuracy_pct": self.passes_accuracy_pct,
            "key_passes_avg": self.key_passes_avg,
            "corners_avg": self.corners_avg,
            "fouls_avg": self.fouls_avg,
            "yellow_cards_avg": self.yellow_cards_avg,
            "red_cards_avg": self.red_cards_avg,
            "ppda": self.ppda,
            "high_press_success_pct": self.high_press_success_pct,
            "set_piece_goals_avg": self.set_piece_goals_avg,
            "counter_attack_goals_avg": self.counter_attack_goals_avg,
            "total_market_value": self.total_market_value,
            "home_wins": self.home_wins,
            "home_draws": self.home_draws,
            "home_losses": self.home_losses,
            "home_goals_scored": self.home_goals_scored,
            "home_goals_conceded": self.home_goals_conceded,
            "away_wins": self.away_wins,
            "away_draws": self.away_draws,
            "away_losses": self.away_losses,
            "away_goals_scored": self.away_goals_scored,
            "away_goals_conceded": self.away_goals_conceded,
            "world_cup_appearances": self.world_cup_appearances,
            "world_cup_best_result": self.world_cup_best_result,
            "current_world_cup_group": self.current_world_cup_group,
            "current_world_cup_points": self.current_world_cup_points,
            "current_world_cup_goal_diff": self.current_world_cup_goal_diff,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Team":
        team = cls(
            id=data["id"],
            name=data["name"],
            short_name=data["short_name"],
            country=data["country"],
            league=data["league"],
            fifa_ranking=data.get("fifa_ranking", 0),
            elo_rating=data.get("elo_rating", 1500.0),
            matches_played=data.get("matches_played", 0),
            wins=data.get("wins", 0),
            draws=data.get("draws", 0),
            losses=data.get("losses", 0),
            goals_scored=data.get("goals_scored", 0),
            goals_conceded=data.get("goals_conceded", 0),
            clean_sheets=data.get("clean_sheets", 0),
            xg_avg=data.get("xg_avg", 0.0),
            xga_avg=data.get("xga_avg", 0.0),
            possession_avg=data.get("possession_avg", 0.0),
            shots_avg=data.get("shots_avg", 0.0),
            shots_on_target_avg=data.get("shots_on_target_avg", 0.0),
            shots_on_target_pct=data.get("shots_on_target_pct", 0.0),
            passes_avg=data.get("passes_avg", 0.0),
            passes_accuracy_pct=data.get("passes_accuracy_pct", 0.0),
            key_passes_avg=data.get("key_passes_avg", 0.0),
            corners_avg=data.get("corners_avg", 0.0),
            fouls_avg=data.get("fouls_avg", 0.0),
            yellow_cards_avg=data.get("yellow_cards_avg", 0.0),
            red_cards_avg=data.get("red_cards_avg", 0.0),
            ppda=data.get("ppda", 0.0),
            high_press_success_pct=data.get("high_press_success_pct", 0.0),
            set_piece_goals_avg=data.get("set_piece_goals_avg", 0.0),
            counter_attack_goals_avg=data.get("counter_attack_goals_avg", 0.0),
            total_market_value=data.get("total_market_value", 0),
            home_wins=data.get("home_wins", 0),
            home_draws=data.get("home_draws", 0),
            home_losses=data.get("home_losses", 0),
            home_goals_scored=data.get("home_goals_scored", 0),
            home_goals_conceded=data.get("home_goals_conceded", 0),
            away_wins=data.get("away_wins", 0),
            away_draws=data.get("away_draws", 0),
            away_losses=data.get("away_losses", 0),
            away_goals_scored=data.get("away_goals_scored", 0),
            away_goals_conceded=data.get("away_goals_conceded", 0),
            world_cup_appearances=data.get("world_cup_appearances", 0),
            world_cup_best_result=data.get("world_cup_best_result", ""),
            current_world_cup_group=data.get("current_world_cup_group", ""),
            current_world_cup_points=data.get("current_world_cup_points", 0),
            current_world_cup_goal_diff=data.get("current_world_cup_goal_diff", 0),
        )
        team.players = [Player.from_dict(p) for p in data.get("players", [])]
        return team


@dataclass
class MatchResult:
    """
    Structure de données pour un résultat de match.
    """
    id: str
    home_team_id: str
    away_team_id: str
    home_goals: int
    away_goals: int
    date: datetime
    competition: str
    venue: str
    attendance: int = 0

    # Statistiques avancées du match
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
    home_penalties: int = 0
    away_penalties: int = 0

    # Buteurs et passeurs
    goalscorers: List[Tuple[str, int, str]] = field(default_factory=list)  # (player_id, minute, assist_player_id)
    substitutions: List[Tuple[str, str, int]] = field(default_factory=list)  # (player_in, player_out, minute)

    def outcome(self) -> int:
        """Retourne 0 si home win, 1 si draw, 2 si away win."""
        if self.home_goals > self.away_goals:
            return 0
        elif self.home_goals == self.away_goals:
            return 1
        else:
            return 2

    def total_goals(self) -> int:
        return self.home_goals + self.away_goals

    def is_over(self, threshold: float) -> bool:
        return self.total_goals() > threshold

    def btts(self) -> bool:
        return self.home_goals > 0 and self.away_goals > 0

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "home_team_id": self.home_team_id,
            "away_team_id": self.away_team_id,
            "home_goals": self.home_goals,
            "away_goals": self.away_goals,
            "date": self.date.isoformat(),
            "competition": self.competition,
            "venue": self.venue,
            "attendance": self.attendance,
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
            "home_penalties": self.home_penalties,
            "away_penalties": self.away_penalties,
            "goalscorers": self.goalscorers,
            "substitutions": self.substitutions,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "MatchResult":
        return cls(
            id=data["id"],
            home_team_id=data["home_team_id"],
            away_team_id=data["away_team_id"],
            home_goals=data["home_goals"],
            away_goals=data["away_goals"],
            date=datetime.fromisoformat(data["date"]),
            competition=data["competition"],
            venue=data["venue"],
            attendance=data.get("attendance", 0),
            home_xg=data.get("home_xg", 0.0),
            away_xg=data.get("away_xg", 0.0),
            home_possession=data.get("home_possession", 0.0),
            away_possession=data.get("away_possession", 0.0),
            home_shots=data.get("home_shots", 0),
            away_shots=data.get("away_shots", 0),
            home_shots_on_target=data.get("home_shots_on_target", 0),
            away_shots_on_target=data.get("away_shots_on_target", 0),
            home_corners=data.get("home_corners", 0),
            away_corners=data.get("away_corners", 0),
            home_fouls=data.get("home_fouls", 0),
            away_fouls=data.get("away_fouls", 0),
            home_yellow_cards=data.get("home_yellow_cards", 0),
            away_yellow_cards=data.get("away_yellow_cards", 0),
            home_red_cards=data.get("home_red_cards", 0),
            away_red_cards=data.get("away_red_cards", 0),
            home_penalties=data.get("home_penalties", 0),
            away_penalties=data.get("away_penalties", 0),
            goalscorers=data.get("goalscorers", []),
            substitutions=data.get("substitutions", []),
        )
    
    """
core/team.py (Partie 2)
Méthodes avancées pour les classes Player, Team et MatchResult.
Inclut les calculs de métriques prédictives, d'analyse de forme, et de probabilités.
"""

import math
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Set
from collections import defaultdict, Counter
import json
import hashlib


# ============================================================================
# EXTENSIONS DE LA CLASSE PLAYER
# ============================================================================

class PlayerExtended:
    """
    Méthodes statiques et avancées pour les joueurs.
    À utiliser comme extension de la classe Player.
    """

    @staticmethod
    def calculate_xg_per_shot(player: Player) -> float:
        """
        Calcule le xG par tir basé sur la position et l'historique.
        """
        if player.shots_per_90 <= 0:
            return 0.0
        return player.xg_per_90 / player.shots_per_90

    @staticmethod
    def calculate_goal_conversion_rate(player: Player) -> float:
        """
        Taux de conversion des tirs en buts.
        """
        if player.shots_per_90 <= 0 or player.minutes_played == 0:
            return 0.0
        total_shots = player.shots_per_90 * (player.minutes_played / 90.0)
        if total_shots == 0:
            return 0.0
        return player.goals / total_shots

    @staticmethod
    def calculate_non_penalty_xg(player: Player) -> float:
        """
        xG sans les penalties.
        Approximation : les penalties représentent ~0.76 xG chacun.
        """
        penalty_goals = 0
        # En pratique, il faudrait avoir le nombre de penalties marqués
        # Approximation basée sur les statistiques de la saison
        return max(0.0, player.xg_per_90 - penalty_goals * 0.76 / (player.minutes_played / 90.0))

    @staticmethod
    def calculate_injury_impact(player: Player) -> float:
        """
        Score d'impact d'une blessure (0 = aucun impact, 1 = impact maximal).
        """
        if not player.is_injured:
            return 0.0

        # Facteurs : durée estimée, importance du joueur dans l'équipe
        if player.injury_return_date:
            days_remaining = (player.injury_return_date - datetime.now()).days
            if days_remaining > 30:
                return 0.9
            elif days_remaining > 14:
                return 0.6
            elif days_remaining > 7:
                return 0.3
            else:
                return 0.1
        return 0.5

    @staticmethod
    def calculate_fatigue_adjustment(player: Player) -> float:
        """
        Retourne un facteur de réduction de performance basé sur la fatigue.
        """
        # Fatigue index de 0 à 1
        fatigue = player.fatigue_index

        # Réduction de performance : exponentielle
        # fatigue 0.5 → réduction ~10%, fatigue 1.0 → réduction ~40%
        reduction = 1.0 - 0.4 * (fatigue ** 2)
        return max(0.5, min(1.0, reduction))

    @staticmethod
    def calculate_goal_probability(player: Player, opponent_defense_strength: float = 0.5) -> float:
        """
        Probabilité que le joueur marque dans un match donné.
        opponent_defense_strength : 0 = défense faible, 1 = défense forte
        """
        if player.minutes_played == 0:
            return 0.0

        # Base : xG par 90
        base = player.xg_per_90 / 90.0  # par minute

        # Ajustement : forme récente (buts dans les derniers matchs)
        # En pratique, on aurait besoin des données des 5 derniers matchs
        # Pour l'instant, on utilise un facteur basé sur le ratio buts / xG
        efficiency = player.goals / max(1.0, player.xg_per_90 * (player.minutes_played / 90.0))

        # Ajustement : fatigue
        fatigue_factor = PlayerExtended.calculate_fatigue_adjustment(player)

        # Ajustement : qualité de la défense adverse
        defense_adjustment = 1.0 - 0.3 * opponent_defense_strength

        # Probabilité sur 90 minutes
        prob = base * 90 * efficiency * fatigue_factor * defense_adjustment
        return max(0.01, min(0.9, prob))


# ============================================================================
# EXTENSIONS DE LA CLASSE TEAM
# ============================================================================

class TeamExtended:
    """
    Méthodes avancées pour les équipes.
    À utiliser comme extension de la classe Team.
    """

    @staticmethod
    def calculate_elo_change(team: Team, opponent: Team, result: int, goal_diff: int) -> float:
        """
        Calcule le changement d'Elo après un match.
        result : 0 = win, 1 = draw, 2 = loss
        goal_diff : différence de buts (positive pour l'équipe)
        """
        K = 30  # Facteur K pour les matchs internationaux

        expected = 1.0 / (1.0 + 10 ** ((opponent.elo_rating - team.elo_rating) / 400.0))

        if result == 0:  # Win
            actual = 1.0
        elif result == 1:  # Draw
            actual = 0.5
        else:  # Loss
            actual = 0.0

        # Bonus pour la différence de buts (max 1.5)
        goal_bonus = min(1.5, 1.0 + (goal_diff - 1) * 0.1)

        return K * (actual - expected) * goal_bonus

    @staticmethod
    def calculate_attacking_power(team: Team) -> float:
        """
        Calcule un score de puissance offensive (0 à 100).
        """
        factors = []

        # xG
        factors.append(min(100, team.xg_avg * 20))

        # Buts marqués
        factors.append(min(100, (team.goals_scored / max(1, team.matches_played)) * 10))

        # Shots on target
        factors.append(min(100, team.shots_on_target_avg * 8))

        # Key passes
        factors.append(min(100, team.key_passes_avg * 4))

        # Possession (pondérée)
        factors.append(min(100, team.possession_avg * 0.8))

        return np.mean(factors)

    @staticmethod
    def calculate_defensive_power(team: Team) -> float:
        """
        Calcule un score de puissance défensive (0 à 100).
        """
        factors = []

        # xGA (inversé)
        xga_score = max(0, 100 - team.xga_avg * 25)
        factors.append(xga_score)

        # Buts encaissés
        conceded = team.goals_conceded / max(1, team.matches_played)
        conceded_score = max(0, 100 - conceded * 20)
        factors.append(conceded_score)

        # PPDA (pressing)
        ppda_score = min(100, team.ppda * 3)
        factors.append(ppda_score)

        # Clean sheets
        cs_score = (team.clean_sheets / max(1, team.matches_played)) * 100
        factors.append(cs_score)

        return np.mean(factors)

    @staticmethod
    def calculate_goal_differential_expected(team: Team) -> float:
        """
        Différence de buts attendue (xG - xGA).
        """
        return team.xg_avg - team.xga_avg

    @staticmethod
    def calculate_strength_rating(team: Team) -> float:
        """
        Évaluation globale de la force de l'équipe (0 à 100).
        """
        attacking = TeamExtended.calculate_attacking_power(team)
        defensive = TeamExtended.calculate_defensive_power(team)
        return (attacking * 0.55) + (defensive * 0.45)

    @staticmethod
    def calculate_momentum(team: Team, n: int = 5) -> float:
        """
        Calcule un score de momentum basé sur les derniers matchs.
        """
        if len(team.recent_matches) < n:
            n = len(team.recent_matches)

        if n == 0:
            return 0.5

        form = team.get_recent_form(n)
        points_map = {"W": 3, "D": 1, "L": 0}
        points = [points_map.get(r, 0) for r in form]

        # Pondération exponentielle : matchs récents plus importants
        weights = [math.exp(i / n) for i in range(n)]
        total_weight = sum(weights)
        weighted_score = sum(p * w for p, w in zip(points, weights))

        # Normalisation entre 0 et 1
        max_score = 3 * sum(weights)  # 3 points par match
        return weighted_score / max_score if max_score > 0 else 0.5

    @staticmethod
    def calculate_home_advantage(team: Team) -> float:
        """
        Calcule l'avantage à domicile de l'équipe.
        Retourne un facteur multiplicateur pour les buts attendus.
        """
        if team.matches_played == 0:
            return 1.0

        home_ppg = (team.home_wins * 3 + team.home_draws * 1) / max(1, team.home_wins + team.home_draws + team.home_losses)
        away_ppg = (team.away_wins * 3 + team.away_draws * 1) / max(1, team.away_wins + team.away_draws + team.away_losses)

        if away_ppg == 0:
            return 1.15  # Avantage par défaut

        ratio = home_ppg / away_ppg
        # Facteur entre 0.95 et 1.30
        return max(0.95, min(1.30, ratio * 1.05))

    @staticmethod
    def calculate_set_piece_threat(team: Team) -> float:
        """
        Score de menace sur coups de pied arrêtés (0 à 100).
        """
        factors = []

        # Corners
        factors.append(min(100, team.corners_avg * 6))

        # Buts sur CPA
        factors.append(min(100, team.set_piece_goals_avg * 50))

        # Taille des joueurs (proxy : on utilise une valeur par défaut)
        # En pratique, on aurait les tailles des joueurs
        factors.append(50)  # Valeur par défaut

        return np.mean(factors)

    @staticmethod
    def calculate_transition_threat(team: Team) -> float:
        """
        Score de menace en contre-attaque (0 à 100).
        """
        factors = []

        # Contre-attaques
        factors.append(min(100, team.counter_attack_goals_avg * 40))

        # PPDA (pression haute = plus de transitions)
        factors.append(min(100, (team.ppda / 15) * 100))

        return np.mean(factors)

    @staticmethod
    def calculate_key_player_impact(team: Team) -> float:
        """
        Calcule l'impact des joueurs clés sur la performance de l'équipe.
        """
        if not team.players:
            return 0.5

        # Calculer l'importance de chaque joueur
        impacts = []
        for player in team.players:
            if player.is_available():
                # Métrique d'importance : minutes jouées * contribution
                importance = player.minutes_played / max(1, team.matches_played * 90)
                contribution = player.goal_contribution_per_90() * 90  # par match
                impacts.append(importance * contribution)

        if not impacts:
            return 0.5

        # Score normalisé
        max_possible = 2.0  # 2 contributions par match max
        return min(1.0, sum(impacts) / max_possible)

    @staticmethod
    def calculate_fatigue_average(team: Team) -> float:
        """
        Fatigue moyenne de l'équipe (0 = reposé, 1 = épuisé).
        """
        if not team.players:
            return 0.5

        available_players = [p for p in team.players if p.is_available()]
        if not available_players:
            return 0.5

        fatigue_scores = [p.fatigue_index for p in available_players]
        return np.mean(fatigue_scores)

    @staticmethod
    def calculate_squad_depth(team: Team) -> float:
        """
        Calcule la profondeur de l'effectif (0 = faible, 1 = excellent).
        """
        if not team.players:
            return 0.5

        # Compter les joueurs par position avec un certain niveau
        positions = defaultdict(int)
        for player in team.players:
            if player.is_available() and player.matches_played > 5:
                positions[player.position] += 1

        # Score basé sur le nombre de positions couvertes
        required_positions = {"GK": 2, "CB": 4, "LB": 2, "RB": 2, "CM": 5, "AM": 3, "LW": 2, "RW": 2, "ST": 3}

        scores = []
        for pos, required in required_positions.items():
            available = positions.get(pos, 0)
            scores.append(min(1.0, available / required))

        return np.mean(scores) if scores else 0.5


# ============================================================================
# EXTENSIONS DE LA CLASSE MATCHRESULT
# ============================================================================

class MatchResultExtended:
    """
    Méthodes avancées pour les résultats de match.
    À utiliser comme extension de la classe MatchResult.
    """

    @staticmethod
    def calculate_xg_efficiency(match: MatchResult) -> float:
        """
        Efficacité xG : buts marqués divisés par xG total.
        """
        if match.home_xg + match.away_xg == 0:
            return 0.0
        return (match.home_goals + match.away_goals) / (match.home_xg + match.away_xg)

    @staticmethod
    def calculate_dominance_index(match: MatchResult) -> float:
        """
        Indice de domination (0 = totale domination adverse, 1 = totale domination home).
        """
        factors = []

        # Possession
        if match.home_possession + match.away_possession > 0:
            factors.append(match.home_possession / (match.home_possession + match.away_possession))

        # Tirs
        total_shots = match.home_shots + match.away_shots
        if total_shots > 0:
            factors.append(match.home_shots / total_shots)

        # xG
        total_xg = match.home_xg + match.away_xg
        if total_xg > 0:
            factors.append(match.home_xg / total_xg)

        return np.mean(factors) if factors else 0.5

    @staticmethod
    def calculate_upset_index(match: MatchResult, team_a_rating: float, team_b_rating: float) -> float:
        """
        Calcule un score de surprise (0 = résultat attendu, 1 = surprise totale).
        """
        expected_win_prob = 1.0 / (1.0 + 10 ** ((team_b_rating - team_a_rating) / 400.0))

        if match.outcome() == 0 and team_a_rating > team_b_rating:
            return 0.0  # Résultat attendu
        elif match.outcome() == 2 and team_b_rating > team_a_rating:
            return 0.0  # Résultat attendu
        elif match.outcome() == 1:
            return 0.5  # Match nul toujours un peu surprenant
        else:
            # Surprise
            return min(1.0, 1.0 - expected_win_prob)

    @staticmethod
    def calculate_momentum_shift(match: MatchResult, home_team: Team, away_team: Team) -> float:
        """
        Calcule le changement de momentum après le match.
        """
        home_goals_scored = match.home_goals
        away_goals_scored = match.away_goals

        # Momentum avant le match
        home_momentum = TeamExtended.calculate_momentum(home_team)
        away_momentum = TeamExtended.calculate_momentum(away_team)

        # Différence de momentum attendue
        expected_home_goals = home_team.xg_avg
        expected_away_goals = away_team.xg_avg

        # Différence de momentum réelle
        if match.outcome() == 0:  # Home win
            shift = 0.15 * (match.home_goals - match.away_goals)
        elif match.outcome() == 2:  # Away win
            shift = -0.15 * (match.away_goals - match.home_goals)
        else:
            shift = 0.0

        return max(-1.0, min(1.0, shift))


# ============================================================================
# FONCTIONS DE CALCUL DE PROBABILITÉS
# ============================================================================

class ProbabilityCalculator:
    """
    Calcule les probabilités de match à partir des données des équipes.
    """

    @staticmethod
    def estimate_goal_expectations(team_a: Team, team_b: Team, home_advantage: float = 1.0) -> Tuple[float, float]:
        """
        Estime le nombre de buts attendus pour chaque équipe.
        """
        # Force offensive et défensive
        attack_a = TeamExtended.calculate_attacking_power(team_a) / 100.0
        attack_b = TeamExtended.calculate_attacking_power(team_b) / 100.0
        defense_a = TeamExtended.calculate_defensive_power(team_a) / 100.0
        defense_b = TeamExtended.calculate_defensive_power(team_b) / 100.0

        # Buts attendus : attaque A contre défense B
        # Moyenne de la ligue : ~1.4 buts par match pour une équipe moyenne
        league_avg_goals = 1.4

        # Pondération : attaque et défense
        expected_a = league_avg_goals * (attack_a / 0.5) * (1.0 - defense_b / 0.5)
        expected_b = league_avg_goals * (attack_b / 0.5) * (1.0 - defense_a / 0.5)

        # Ajustement pour l'avantage du terrain
        expected_a *= home_advantage
        expected_b *= (1.0 / home_advantage)

        # Ajustement pour la forme récente
        momentum_a = TeamExtended.calculate_momentum(team_a)
        momentum_b = TeamExtended.calculate_momentum(team_b)

        expected_a *= (0.8 + 0.4 * momentum_a)
        expected_b *= (0.8 + 0.4 * momentum_b)

        # Limites
        return max(0.1, expected_a), max(0.1, expected_b)

    @staticmethod
    def estimate_win_probabilities(team_a: Team, team_b: Team, home_advantage: float = 1.0) -> Tuple[float, float, float]:
        """
        Estime les probabilités de victoire, nul, défaite.
        """
        # Buts attendus
        lambda_a, lambda_b = ProbabilityCalculator.estimate_goal_expectations(team_a, team_b, home_advantage)

        # Simuler la distribution de Poisson pour estimer les probabilités
        # Version simplifiée : on utilise une approximation normale
        mean_diff = lambda_a - lambda_b
        std_diff = math.sqrt(lambda_a + lambda_b)

        if std_diff == 0:
            p_a, p_b = 0.33, 0.33
        else:
            z = mean_diff / std_diff
            p_a = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
            p_b = 1.0 - p_a

        # Ajustement pour le match nul
        # On ajoute une probabilité de match nul basée sur la différence attendue
        draw_prob = math.exp(-abs(mean_diff) / 0.5) * 0.2

        # Normalisation
        total = p_a + p_b + draw_prob
        return (p_a / total, draw_prob / total, p_b / total)

    @staticmethod
    def estimate_btts_probability(team_a: Team, team_b: Team, home_advantage: float = 1.0) -> float:
        """
        Estime la probabilité que les deux équipes marquent.
        """
        lambda_a, lambda_b = ProbabilityCalculator.estimate_goal_expectations(team_a, team_b, home_advantage)

        # Probabilité qu'une équipe marque (au moins 1 but)
        p_a_scores = 1.0 - math.exp(-lambda_a)
        p_b_scores = 1.0 - math.exp(-lambda_b)

        return p_a_scores * p_b_scores

    @staticmethod
    def estimate_over_under_probability(team_a: Team, team_b: Team, threshold: float = 2.5, home_advantage: float = 1.0) -> float:
        """
        Estime la probabilité que le total de buts dépasse un seuil.
        """
        lambda_a, lambda_b = ProbabilityCalculator.estimate_goal_expectations(team_a, team_b, home_advantage)
        lambda_total = lambda_a + lambda_b

        # Utilisation de la distribution de Poisson
        prob_under = 0.0
        for k in range(int(threshold) + 1):
            prob_under += (lambda_total ** k) * math.exp(-lambda_total) / math.factorial(k)

        return max(0.0, min(1.0, 1.0 - prob_under))

    @staticmethod
    def estimate_score_distribution(team_a: Team, team_b: Team, max_goals: int = 6, home_advantage: float = 1.0) -> Dict[Tuple[int, int], float]:
        """
        Calcule la distribution complète des scores possibles.
        """
        lambda_a, lambda_b = ProbabilityCalculator.estimate_goal_expectations(team_a, team_b, home_advantage)

        distribution = {}

        for i in range(max_goals + 1):
            for j in range(max_goals + 1):
                p_i = (lambda_a ** i) * math.exp(-lambda_a) / math.factorial(i)
                p_j = (lambda_b ** j) * math.exp(-lambda_b) / math.factorial(j)
                distribution[(i, j)] = p_i * p_j

        # Normalisation
        total = sum(distribution.values())
        for key in distribution:
            distribution[key] /= total

        return distribution


# ============================================================================
# FONCTIONS DE SÉRIALISATION
# ============================================================================

def serialize_team(team: Team) -> str:
    """Sérialise une équipe en JSON."""
    return json.dumps(team.to_dict(), indent=2, default=str)

def deserialize_team(data: str) -> Team:
    """Désérialise une équipe depuis JSON."""
    return Team.from_dict(json.loads(data))

def serialize_match(match: MatchResult) -> str:
    """Sérialise un match en JSON."""
    return json.dumps(match.to_dict(), indent=2, default=str)

def deserialize_match(data: str) -> MatchResult:
    """Désérialise un match depuis JSON."""
    return MatchResult.from_dict(json.loads(data))


# ============================================================================
# FONCTIONS UTILITAIRES
# ============================================================================

def generate_match_id(home_team_id: str, away_team_id: str, date: datetime) -> str:
    """Génère un ID unique pour un match."""
    raw = f"{home_team_id}_{away_team_id}_{date.isoformat()}"
    return hashlib.md5(raw.encode()).hexdigest()

def generate_player_id(name: str, team_id: str) -> str:
    """Génère un ID unique pour un joueur."""
    raw = f"{name}_{team_id}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]

def generate_team_id(name: str, country: str) -> str:
    """Génère un ID unique pour une équipe."""
    raw = f"{name}_{country}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]