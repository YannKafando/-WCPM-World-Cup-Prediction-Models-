"""
scrapers/transfermarkt.py
Scraper pour Transfermarkt.com.
Récupère :
    - Valeurs marchandes des joueurs
    - Compositions probables
    - Blessures et suspensions
    - Statistiques de joueurs (buts, passes, etc.)
    - Historique des transferts
"""

import re
import json
import time
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
from loguru import logger

# ============================================================================
# Import flexible de la classe Scraper
# ============================================================================

try:
    from .base import Scraper
except ImportError:
    try:
        from scrapers.base import Scraper
    except ImportError:
        # Fallback minimal pour exécution standalone
        class Scraper:
            def __init__(self, name, cache_dir="data/raw/cache/", cache_ttl_hours=24, timeout=15, retries=3, delay=1):
                self.name = name
                self.cache_dir = Path(cache_dir) / name
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                self.cache_ttl = timedelta(hours=cache_ttl_hours)
                self.timeout = timeout
                self.retries = retries
                self.delay = delay
                self.session = requests.Session()
                self.session.headers.update({
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                })
                self._last_request_time = 0

            def _get(self, url, params=None):
                for attempt in range(self.retries):
                    try:
                        now = time.time()
                        elapsed = now - self._last_request_time
                        if elapsed < self.delay:
                            time.sleep(self.delay - elapsed)
                        response = self.session.get(url, params=params, timeout=self.timeout)
                        self._last_request_time = time.time()
                        response.raise_for_status()
                        return response
                    except Exception as e:
                        logger.warning(f"[{self.name}] Tentative {attempt+1} échouée pour {url}: {e}")
                        time.sleep(2 * (attempt + 1))
                return None

            def _get_soup(self, url, params=None):
                response = self._get(url, params)
                if response is None:
                    return None
                return BeautifulSoup(response.text, "html.parser")

            def _cache_key(self, **kwargs):
                import hashlib
                sorted_items = sorted(kwargs.items())
                key_string = f"{self.name}_{hashlib.md5(str(sorted_items).encode()).hexdigest()}"
                return key_string

            def _cache_path(self, key):
                return self.cache_dir / f"{key}.json"

            def _is_cache_valid(self, path):
                if not path.exists():
                    return False
                mtime = datetime.fromtimestamp(path.stat().st_mtime)
                return datetime.now() - mtime < self.cache_ttl

            def _read_cache(self, key):
                path = self._cache_path(key)
                if not self._is_cache_valid(path):
                    return None
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        return json.load(f)
                except:
                    return None

            def _write_cache(self, key, data):
                path = self._cache_path(key)
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
                except:
                    pass

            def _fetch_with_cache(self, key, fetch_func, *args, **kwargs):
                cached = self._read_cache(key)
                if cached is not None:
                    return cached
                result = fetch_func(*args, **kwargs)
                if result is not None:
                    self._write_cache(key, result)
                return result

            def _safe_float(self, value):
                try:
                    if pd.isna(value):
                        return 0.0
                    return float(str(value).replace(",", "").replace("€", "").replace("m", "").replace("k", ""))
                except:
                    return 0.0

            def _safe_int(self, value):
                try:
                    if pd.isna(value):
                        return 0
                    return int(float(str(value).replace(",", "")))
                except:
                    return 0

            def _safe_str(self, value):
                if pd.isna(value):
                    return ""
                return str(value).strip()

            def _safe_date(self, value):
                if pd.isna(value):
                    return None
                try:
                    if isinstance(value, datetime):
                        return value.isoformat()
                    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y"):
                        try:
                            return datetime.strptime(str(value), fmt).isoformat()
                        except:
                            continue
                    return None
                except:
                    return None

            def _clean_text(self, text):
                if not text:
                    return ""
                return " ".join(text.strip().split())

# ============================================================================
# Fin de l'import flexible
# ============================================================================


class TransfermarktScraper(Scraper):
    """
    Scraper pour Transfermarkt.com.
    """

    BASE_URL = "https://www.transfermarkt.fr"
    LEAGUE_IDS = {
        "Premier League": "GB1",
        "La Liga": "ES1",
        "Bundesliga": "L1",
        "Serie A": "IT1",
        "Ligue 1": "FR1",
        "Ligue des Champions": "CL",
        "Europa League": "EL",
        "World Cup": "WM",
    }

    def __init__(self, **kwargs):
        super().__init__(name="transfermarkt", **kwargs)
        self.session.headers.update({
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        })

    # ========================================================================
    # Méthodes principales
    # ========================================================================

    def fetch(self, **kwargs) -> Dict[str, Any]:
        """
        Point d'entrée principal.
        kwargs possibles :
            - team_id: ID de l'équipe sur Transfermarkt
            - team_name: Nom de l'équipe
            - league: Ligue
            - player_id: ID d'un joueur
            - fetch_players: Booléen
        """
        result = {}

        if "team_id" in kwargs or "team_name" in kwargs:
            team_id = kwargs.get("team_id")
            team_name = kwargs.get("team_name")
            league = kwargs.get("league", "Premier League")

            if not team_id and team_name:
                team_id = self._find_team_id(team_name, league)

            if team_id:
                # Récupérer les données de l'équipe
                result["team"] = self.fetch_team_data(team_id)
                result["squad"] = self.fetch_squad_data(team_id)

                if kwargs.get("fetch_players", False):
                    players = []
                    for player in result["squad"]:
                        if player.get("player_id"):
                            players.append(self.fetch_player_data(player["player_id"]))
                    result["players"] = players

        if "player_id" in kwargs:
            result["player"] = self.fetch_player_data(kwargs["player_id"])

        return result

    # ========================================================================
    # Données d'équipe
    # ========================================================================

    def fetch_team_data(self, team_id: str) -> Optional[Dict]:
        """
        Récupère les informations générales d'une équipe.
        """
        url = f"{self.BASE_URL}/verein/{team_id}"
        cache_key = self._cache_key(team_id=team_id, type="team_data")

        return self._fetch_with_cache(cache_key, self._fetch_team_data_impl, url)

    def _fetch_team_data_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        result = {"team_id": self._extract_id_from_url(url, "verein")}

        # Nom de l'équipe
        name_elem = soup.find("h1", {"itemprop": "name"})
        if name_elem:
            result["name"] = self._clean_text(name_elem.get_text())

        # Autres informations
        info_box = soup.find("div", {"class": "data-header__info-box"})
        if info_box:
            items = info_box.find_all("div", {"class": "data-header__info-box-item"})
            for item in items:
                label_elem = item.find("span", {"class": "data-header__info-box-label"})
                value_elem = item.find("span", {"class": "data-header__info-box-value"})
                if label_elem and value_elem:
                    label = self._clean_text(label_elem.get_text())
                    value = self._clean_text(value_elem.get_text())
                    if "Valeur" in label:
                        result["market_value"] = value
                    elif "Âge" in label:
                        result["average_age"] = value
                    elif "Stade" in label:
                        result["stadium"] = value

        # Effectif
        squad_section = soup.find("div", {"id": "tabelle_1"})
        if squad_section:
            rows = squad_section.find_all("tr", {"class": ["odd", "even"]})
            result["squad_size"] = len(rows)

        return result

    # ========================================================================
    # Effectif (squad)
    # ========================================================================

    def fetch_squad_data(self, team_id: str) -> List[Dict]:
        """
        Récupère l'effectif complet d'une équipe.
        """
        url = f"{self.BASE_URL}/verein/{team_id}/kader"
        cache_key = self._cache_key(team_id=team_id, type="squad")

        return self._fetch_with_cache(cache_key, self._fetch_squad_data_impl, url) or []

    def _fetch_squad_data_impl(self, url: str) -> Optional[List[Dict]]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        players = []
        table = soup.find("table", {"class": "items"})
        if table is None:
            logger.warning(f"Table de l'effectif non trouvée pour {url}")
            return None

        rows = table.find_all("tr", {"class": ["odd", "even"]})
        for row in rows:
            cols = row.find_all("td")
            if len(cols) < 7:
                continue

            player = {
                "name": self._clean_text(cols[1].get_text()),
                "position": self._clean_text(cols[2].get_text()),
                "age": self._safe_int(cols[3].get_text()),
                "nationality": self._clean_text(cols[4].get_text()),
                "market_value": self._clean_text(cols[5].get_text()),
            }

            # Extraire l'ID du joueur du lien
            link = cols[1].find("a")
            if link:
                href = link.get("href")
                player["player_id"] = self._extract_id_from_url(href, "spieler")

            # Extraire le numéro de maillot
            number_elem = row.find("span", {"class": "rn_nummer"})
            if number_elem:
                player["squad_number"] = self._safe_int(number_elem.get_text())

            players.append(player)

        logger.info(f"Récupéré {len(players)} joueurs pour {url}")
        return players

    # ========================================================================
    # Données d'un joueur
    # ========================================================================

    def fetch_player_data(self, player_id: str) -> Optional[Dict]:
        """
        Récupère les données d'un joueur.
        """
        url = f"{self.BASE_URL}/spieler/{player_id}"
        cache_key = self._cache_key(player_id=player_id, type="player_data")

        return self._fetch_with_cache(cache_key, self._fetch_player_data_impl, url)

    def _fetch_player_data_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        result = {"player_id": self._extract_id_from_url(url, "spieler")}

        # Nom
        name_elem = soup.find("h1", {"itemprop": "name"})
        if name_elem:
            result["name"] = self._clean_text(name_elem.get_text())

        # Informations de base
        info_table = soup.find("table", {"class": "auflistung"})
        if info_table:
            rows = info_table.find_all("tr")
            for row in rows:
                cells = row.find_all("td")
                if len(cells) >= 2:
                    label = self._clean_text(cells[0].get_text())
                    value = self._clean_text(cells[1].get_text())
                    if "Nationalité" in label:
                        result["nationality"] = value
                    elif "Date de naissance" in label:
                        result["birth_date"] = value
                    elif "Âge" in label:
                        result["age"] = self._safe_int(value)
                    elif "Taille" in label:
                        result["height"] = value
                    elif "Pied" in label:
                        result["preferred_foot"] = value
                    elif "Position" in label:
                        result["position"] = value
                    elif "Valeur marchande" in label:
                        result["market_value"] = value

        # Statistiques (carrière)
        stats_tables = soup.find_all("table", {"class": "items"})
        for table in stats_tables:
            caption = table.find("caption")
            if caption and "Statistiques" in caption.get_text():
                try:
                    df = pd.read_html(str(table))[0]
                    # Nettoyer
                    df.columns = [c[1] if isinstance(c, tuple) else c for c in df.columns]
                    result["career_stats"] = df.to_dict(orient="records")
                except Exception as e:
                    logger.warning(f"Erreur parsing stats carrière: {e}")

        # Blessures
        injury_table = soup.find("table", {"id": "tabelle_verletzungen"})
        if injury_table:
            try:
                df = pd.read_html(str(injury_table))[0]
                result["injuries"] = df.to_dict(orient="records")
            except Exception:
                pass

        return result

    # ========================================================================
    # Blessures et suspensions
    # ========================================================================

    def fetch_injuries(self, team_id: str) -> List[Dict]:
        """
        Récupère la liste des blessés et suspendus d'une équipe.
        """
        url = f"{self.BASE_URL}/verein/{team_id}/verletzungen"
        cache_key = self._cache_key(team_id=team_id, type="injuries")

        return self._fetch_with_cache(cache_key, self._fetch_injuries_impl, url) or []

    def _fetch_injuries_impl(self, url: str) -> Optional[List[Dict]]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        injuries = []
        table = soup.find("table", {"class": "items"})
        if table is None:
            return injuries

        rows = table.find_all("tr", {"class": ["odd", "even"]})
        for row in rows:
            cols = row.find_all("td")
            if len(cols) < 4:
                continue

            injury = {
                "player": self._clean_text(cols[0].get_text()),
                "injury_type": self._clean_text(cols[1].get_text()),
                "return_date": self._clean_text(cols[2].get_text()),
                "status": self._clean_text(cols[3].get_text()),
            }
            injuries.append(injury)

        return injuries

    # ========================================================================
    # Composition probable
    # ========================================================================

    def fetch_probable_lineup(self, team_id: str) -> Optional[Dict]:
        """
        Récupère la composition probable d'une équipe.
        """
        url = f"{self.BASE_URL}/verein/{team_id}/aufstellung"
        cache_key = self._cache_key(team_id=team_id, type="lineup")

        return self._fetch_with_cache(cache_key, self._fetch_probable_lineup_impl, url)

    def _fetch_probable_lineup_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        result = {"formation": "", "starting_xi": [], "substitutes": []}

        # Formation
        formation_elem = soup.find("div", {"class": "aufstellung-formation"})
        if formation_elem:
            result["formation"] = self._clean_text(formation_elem.get_text())

        # Joueurs titulaires
        field = soup.find("div", {"class": "aufstellung-field"})
        if field:
            players = field.find_all("a", {"class": "aufstellung-spieler"})
            for player in players:
                name = player.get_text(strip=True)
                position = player.get("data-position", "")
                result["starting_xi"].append({
                    "name": name,
                    "position": position,
                })

        # Remplaçants
        bench = soup.find("div", {"class": "aufstellung-bank"})
        if bench:
            players = bench.find_all("a", {"class": "aufstellung-spieler"})
            for player in players:
                name = player.get_text(strip=True)
                result["substitutes"].append({"name": name})

        return result

    # ========================================================================
    # Méthodes utilitaires
    # ========================================================================

    def _find_team_id(self, team_name: str, league: str = "Premier League") -> Optional[str]:
        """
        Trouve l'ID Transfermarkt d'une équipe à partir de son nom.
        """
        # Recherche directe
        search_url = f"{self.BASE_URL}/schnellsuche"
        params = {"query": team_name}
        soup = self._get_soup(search_url, params=params)
        if soup is None:
            return None

        # Chercher dans les résultats
        results = soup.find_all("a", {"class": "ergebnis-link"})
        for result in results:
            href = result.get("href", "")
            if "/verein/" in href and team_name.lower() in result.get_text(strip=True).lower():
                return self._extract_id_from_url(href, "verein")

        logger.warning(f"Équipe non trouvée: {team_name}")
        return None

    def _extract_id_from_url(self, url: str, prefix: str) -> Optional[str]:
        """Extrait l'ID d'une URL Transfermarkt."""
        if not url:
            return None
        pattern = rf"/{prefix}/(\d+)"
        match = re.search(pattern, url)
        return match.group(1) if match else None

    def _parse(self, raw_data) -> Dict:
        return raw_data

    def _validate(self, data) -> bool:
        if not data:
            return False
        return True


# ============================================================================
# Fonctions utilitaires rapides
# ============================================================================

def get_team_squad(team_name: str, league: str = "Premier League") -> Optional[List[Dict]]:
    """
    Récupère l'effectif d'une équipe.
    """
    scraper = TransfermarktScraper()
    team_id = scraper._find_team_id(team_name, league)
    if not team_id:
        return None
    return scraper.fetch_squad_data(team_id)


def get_player_info(player_id: str) -> Optional[Dict]:
    """
    Récupère les informations d'un joueur.
    """
    scraper = TransfermarktScraper()
    return scraper.fetch_player_data(player_id)


def get_team_injuries(team_name: str, league: str = "Premier League") -> Optional[List[Dict]]:
    """
    Récupère les blessures d'une équipe.
    """
    scraper = TransfermarktScraper()
    team_id = scraper._find_team_id(team_name, league)
    if not team_id:
        return None
    return scraper.fetch_injuries(team_id)