from football_predictor.scrapers.fbref import FBrefScraper
from football_predictor.scrapers.understat import UnderstatScraper
from football_predictor.scrapers.transfermarkt import TransfermarktScraper
from football_predictor.scrapers.weather import WeatherScraper


def test_scrapers_basic():
    assert FBrefScraper().fetch()["status"] == "ok"
    assert UnderstatScraper().fetch()["status"] == "ok"
    assert TransfermarktScraper().fetch()["status"] == "ok"
    assert WeatherScraper().fetch()["temperature_c"] >= 0
