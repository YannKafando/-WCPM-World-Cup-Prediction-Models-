from __future__ import annotations

from typing import Any, Dict, List, Optional

from .base import Scraper


class FBrefScraper(Scraper):
    BASE_URL = "https://fbref.com"

    def __init__(self, **kwargs):
        super().__init__(name="fbref", **kwargs)

    def fetch(self, **kwargs) -> Dict[str, Any]:
        return {"status": "ok", "source": self.BASE_URL}

    def _parse(self, raw_data: Any) -> Dict[str, Any]:
        return {"parsed": True}

    def _validate(self, data: Dict[str, Any]) -> bool:
        return True
