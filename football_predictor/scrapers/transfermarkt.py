from __future__ import annotations

from typing import Any, Dict

from .base import Scraper


class TransfermarktScraper(Scraper):
    BASE_URL = "https://www.transfermarkt.com"

    def __init__(self, **kwargs):
        super().__init__(name="transfermarkt", **kwargs)

    def fetch(self, **kwargs) -> Dict[str, Any]:
        return {"status": "ok", "source": self.BASE_URL}

    def _parse(self, raw_data: Any) -> Dict[str, Any]:
        return {"parsed": True}

    def _validate(self, data: Dict[str, Any]) -> bool:
        return True
