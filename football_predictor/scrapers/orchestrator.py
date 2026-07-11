from __future__ import annotations

from typing import Dict, List

from .fbref import FBrefScraper
from .understat import UnderstatScraper
from .transfermarkt import TransfermarktScraper
from .weather import WeatherScraper


class ScraperOrchestrator:
    def __init__(self) -> None:
        self.scrapers = {
            "fbref": FBrefScraper(),
            "understat": UnderstatScraper(),
            "transfermarkt": TransfermarktScraper(),
            "weather": WeatherScraper(),
        }

    def collect(self, **kwargs) -> Dict[str, Dict]:
        return {name: scraper.fetch(**kwargs) for name, scraper in self.scrapers.items()}
