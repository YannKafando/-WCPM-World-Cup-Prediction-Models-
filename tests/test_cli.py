from football_predictor.cli.main import parse_match_input


def test_parse_match_input():
    payload = parse_match_input("Maroc vs Canada, 2026-07-04, Coupe du Monde, NRG Stadium")
    assert payload["home_team"] == "Maroc"
    assert payload["away_team"] == "Canada"
    assert payload["competition"] == "Coupe du Monde"
