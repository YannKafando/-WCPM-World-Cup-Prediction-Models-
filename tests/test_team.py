from football_predictor.core.team import Team, Player


def test_team_creation():
    team = Team(id="1", name="Maroc", short_name="MAR", country="Maroc", league="World Cup")
    player = Player(id="p1", name="Hakimi", position="RB", age=25)
    team.add_player(player)
    assert team.name == "Maroc"
    assert len(team.players) == 1
