"""
scrapers/base.py
Base scraper utilities pour les modules de scraping.
"""

import hashlib
import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import pandas as pd
import requests
from bs4 import BeautifulSoup
from loguru import logger


class Scraper:
    """Classe de base pour les scrapers FBref et autres."""

    def __init__(
        self,
        name: str,
        cache_dir: str = "data/raw/cache",
        cache_ttl_hours: int = 6,
        timeout: int = 10,
        retries: int = 3,
        delay: float = 0.5,
    ):
        self.name = name
        self.cache_dir = Path(cache_dir) / name
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl = timedelta(hours=cache_ttl_hours)
        self.timeout = timeout
        self.retries = retries
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            }
        )
        self._last_request_time = 0.0

    def _get(self, url: str, params: Optional[Dict[str, Any]] = None):
        for attempt in range(1, self.retries + 1):
            try:
                now = time.time()
                sleep_seconds = max(0.0, self.delay - (now - self._last_request_time))
                if sleep_seconds > 0:
                    time.sleep(sleep_seconds)

                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                self._last_request_time = time.time()
                return response
            except Exception as e:
                logger.warning(f"Requête échouée ({attempt}/{self.retries}) pour {url}: {e}")
                if attempt == self.retries:
                    logger.error(f"Échec définitif de la requête pour {url}")
                    return None
                time.sleep(self.delay)

    def _get_soup(self, url: str, params: Optional[Dict[str, Any]] = None):
        response = self._get(url, params)
        if response is None:
            return None
        return BeautifulSoup(response.text, "html.parser")

    def _cache_key(self, **kwargs) -> str:
        sorted_items = sorted(kwargs.items())
        key_string = f"{self.name}_{hashlib.md5(str(sorted_items).encode()).hexdigest()}"
        return key_string

    def _cache_path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def _is_cache_valid(self, path: Path) -> bool:
        if not path.exists():
            return False
        mtime = datetime.fromtimestamp(path.stat().st_mtime)
        return datetime.now() - mtime < self.cache_ttl

    def _read_cache(self, key: str):
        path = self._cache_path(key)
        if not self._is_cache_valid(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Impossible de lire le cache {path}: {e}")
            return None

    def _write_cache(self, key: str, data: Any):
        path = self._cache_path(key)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            logger.warning(f"Impossible d'écrire le cache {path}: {e}")

    def _fetch_with_cache(self, key: str, fetch_func: Callable, *args, **kwargs):
        cached = self._read_cache(key)
        if cached is not None:
            return cached
        result = fetch_func(*args, **kwargs)
        if result is not None:
            self._write_cache(key, result)
        return result

    def _safe_int(self, value) -> int:
        if pd.isna(value):
            return 0
        if isinstance(value, (int, float)):
            return int(value)
        try:
            return int(float(str(value).replace(",", "")))
        except (ValueError, TypeError):
            return 0

    def _safe_float(self, value) -> float:
        if pd.isna(value):
            return 0.0
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(str(value).replace(",", ""))
        except (ValueError, TypeError):
            return 0.0

    def _safe_str(self, value) -> str:
        if pd.isna(value):
            return ""
        return str(value).strip()

    def _safe_date(self, value) -> Optional[str]:
        if pd.isna(value):
            return None
        if isinstance(value, datetime):
            return value.isoformat()
        try:
            dt = datetime.strptime(str(value), "%Y-%m-%d")
            return dt.isoformat()
        except (ValueError, TypeError):
            return None

    def _extract_team_id_from_url(self, url: str) -> Optional[str]:
        match = re.search(r"/squads/([a-f0-9]+)/", url)
        return match.group(1) if match else None

    def _extract_match_id_from_url(self, url: str) -> Optional[str]:
        match = re.search(r"/matches/([a-f0-9]+)", url)
        return match.group(1) if match else None
