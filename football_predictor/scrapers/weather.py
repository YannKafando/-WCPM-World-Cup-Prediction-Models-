from __future__ import annotations

from typing import Any, Dict

from .base import Scraper


class WeatherScraper(Scraper):
    BASE_URL = "https://api.open-meteo.com"

    def __init__(self, **kwargs):
        super().__init__(name="weather", **kwargs)

    def fetch(self, **kwargs) -> Dict[str, Any]:
        return {"temperature_c": 20.0, "wind_kph": 8.0, "rain_mm": 0.0, "pressure_hpa": 1012.0}

    def _parse(self, raw_data: Any) -> Dict[str, Any]:
        return raw_data if isinstance(raw_data, dict) else {}

    def _validate(self, data: Dict[str, Any]) -> bool:
        return True
