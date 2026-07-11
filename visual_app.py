from __future__ import annotations

import argparse
from football_predictor.visual import UpcomingMatchAnalyzer


def _format_fixture(fixture: dict) -> str:
    return f"{fixture['home_team']} vs {fixture['away_team']} | {fixture.get('date', 'N/A')} | {fixture.get('competition', 'N/A')}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Interface visuelle simple pour les prédictions")
    parser.add_argument("--headless", action="store_true", help="Afficher un résumé textuel sans ouvrir de fenêtre")
    parser.add_argument("--search", type=str, default=None, help="Rechercher un match par nom d'équipe ou date")
    args = parser.parse_args()

    analyzer = UpcomingMatchAnalyzer(output_dir="data/visuals")
    fixtures = analyzer.find_upcoming_matches()
    if not fixtures:
        fixtures = [
            {"home_team": "Maroc", "away_team": "Canada", "date": "2026-07-11", "competition": "Coupe du Monde", "venue": "home"}
        ]

    if args.search:
        q = args.search.lower()
        fixtures = [fixture for fixture in fixtures if q in fixture['home_team'].lower() or q in fixture['away_team'].lower() or q in fixture.get('date', '').lower() or q in fixture.get('competition', '').lower()]

    print("=== PRÉDICTIONS FOOTBALL ===")
    print("Matches disponibles de la journée :")
    for idx, fixture in enumerate(fixtures, 1):
        print(f"{idx}. {_format_fixture(fixture)}")

    if args.headless:
        for idx, fixture in enumerate(fixtures, 1):
            result = analyzer.analyze_fixture(fixture)
            print(f"\n[{idx}] {_format_fixture(fixture)}")
            print("Probabilités de résultat:", result["probabilities"])
            print("Score probable:", result["score"])
            print("Scoreline probable:", result["probable_scoreline"])
            print("Buteurs probables:", result["probable_scorers"])
            print("État de jeu probable:", result["game_state"])
            print("Stats attendues:", result["expected_stats"])
            print("Graphique:", result["plot_path"])
        return

    print("\nLancez le programme avec --headless pour une version texte simple.")
    print("Le module Matplotlib générera aussi un graphe dans data/visuals.")


if __name__ == "__main__":
    main()
