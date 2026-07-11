from football_predictor.visual import UpcomingMatchAnalyzer


def test_visual_report_generation(tmp_path):
    analyzer = UpcomingMatchAnalyzer(output_dir=str(tmp_path))
    fixture = {
        "home_team": "Maroc",
        "away_team": "Canada",
        "date": "2026-07-11",
        "competition": "Coupe du Monde",
        "venue": "home",
    }

    report = analyzer.analyze_fixture(fixture)

    assert report["home_team"] == "Maroc"
    assert report["away_team"] == "Canada"
    assert set(report["probabilities"].keys()) == {"home", "draw", "away"}
    assert report["probable_scoreline"].count("-") == 1
    assert set(report["expected_stats"].keys()) >= {"shots_home", "shots_away", "possession_home", "possession_away"}
    assert report["plot_path"].endswith(".png")


def test_animation_export(tmp_path):
    analyzer = UpcomingMatchAnalyzer(output_dir=str(tmp_path))
    path = analyzer.export_animation([0.4, 0.3, 0.3], "demo")
    assert path.exists()
