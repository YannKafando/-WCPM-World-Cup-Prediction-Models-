from __future__ import annotations

import argparse
from typing import Optional

from football_predictor.core.predictor import MatchPredictor
from football_predictor.core.team import Team
from football_predictor.visual import UpcomingMatchAnalyzer


def parse_match_input(text: str) -> dict:
    parts = [p.strip() for p in text.split(",")]
    if len(parts) < 4:
        raise ValueError("Format attendu : EquipeA vs EquipeB, date, competition, venue")
    teams = parts[0].split("vs")
    return {
        "home_team": teams[0].strip(),
        "away_team": teams[1].strip() if len(teams) > 1 else teams[0].strip(),
        "date": parts[1],
        "competition": parts[2],
        "venue": parts[3],
    }


def build_demo_teams() -> tuple[Team, Team]:
    home = Team(id="home", name="Maroc", short_name="MAR", country="Maroc", league="World Cup")
    away = Team(id="away", name="Canada", short_name="CAN", country="Canada", league="World Cup")
    home.xg_avg = 1.6
    home.xga_avg = 0.9
    home.possession_avg = 55.0
    home.ppda = 9.0
    home.elo_rating = 1650.0
    away.xg_avg = 1.2
    away.xga_avg = 1.1
    away.possession_avg = 45.0
    away.ppda = 11.0
    away.elo_rating = 1580.0
    return home, away


def main() -> None:
    parser = argparse.ArgumentParser(description="Football predictor CLI")
    parser.add_argument("--input", type=str, default=None, help="Match au format: Maroc vs Canada, 2026-07-04, Coupe du Monde, NRG Stadium")
    parser.add_argument("--visual", action="store_true", help="Générer un rapport visuel pour les matchs à venir")
    args = parser.parse_args()

    print("SYSTÈME DE PRÉDICTION FOOTBALLISTIQUE")
    predictor = MatchPredictor()
    if args.input:
        payload = parse_match_input(args.input)
        home = Team(id="home", name=payload["home_team"], short_name=payload["home_team"][:3].upper(), country=payload["home_team"], league=payload["competition"])
        away = Team(id="away", name=payload["away_team"], short_name=payload["away_team"][:3].upper(), country=payload["away_team"], league=payload["competition"])
        report = predictor.predict_match(home, away, payload["date"], payload["competition"], payload["venue"])
    else:
        home, away = build_demo_teams()
        report = predictor.predict_match(home, away, "2026-07-04", "Coupe du Monde", "home")

    print(report)

    if args.visual:
        analyzer = UpcomingMatchAnalyzer()
        results = analyzer.analyze_upcoming_matches()
        print(f"Rapport visuel généré dans {analyzer.output_dir}")
        for item in results:
            print(f"- {item['home_team']} vs {item['away_team']} : {item['probabilities']}")


if __name__ == "__main__":
    main()
