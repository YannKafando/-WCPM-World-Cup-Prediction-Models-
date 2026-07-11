from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from bs4 import BeautifulSoup
from loguru import logger


class Scraper(ABC):
    def __init__(self, name: str, cache_ttl_hours: int = 6):
        self.name = name
        self.cache_dir = Path(f"data/raw/cache/{name}")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl = timedelta(hours=cache_ttl_hours)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Mozilla/5.0"})

    @abstractmethod
    def fetch(self, **kwargs) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def _parse(self, raw_data: Any) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def _validate(self, data: Dict[str, Any]) -> bool:
        raise NotImplementedError

    def _get(self, url: str, params: Optional[Dict[str, Any]] = None):
        try:
            return self.session.get(url, params=params, timeout=10)
        except Exception as exc:
            logger.warning(f"[{self.name}] GET failed: {exc}")
            return None

    def _get_soup(self, url: str):
        response = self._get(url)
        if response is None:
            return None
        return BeautifulSoup(response.text, "html.parser")

    def _cache_key(self, **kwargs) -> str:
        import hashlib
        payload = str(sorted(kwargs.items()))
        return hashlib.md5(payload.encode("utf-8")).hexdigest()

    def _read_cache(self, key: str) -> Optional[Dict[str, Any]]:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        if datetime.now() - datetime.fromtimestamp(path.stat().st_mtime) > self.cache_ttl:
            return None
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return None

    def _write_cache(self, key: str, data: Dict[str, Any]) -> None:
        path = self.cache_dir / f"{key}.json"
        path.write_text(str(data), encoding="utf-8")

    def _fetch_with_cache(self, key: str, fetch_func, *args, **kwargs):
        cached = self._read_cache(key)
        if cached is not None:
            return cached
        result = fetch_func(*args, **kwargs)
        if result is not None:
            self._write_cache(key, result)
        return result
