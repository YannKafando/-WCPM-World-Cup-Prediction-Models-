"""
scrapers/understat.py
Scraper pour Understat.com.
Récupère les données de xG (expected goals) détaillées pour les matchs,
les équipes et les joueurs.
"""

import re
import json
import time
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
from loguru import logger

try:
    from .base import Scraper
except ImportError:
    try:
        from scrapers.base import Scraper
    except ImportError:
        class Scraper:
            """Fallback minimal pour exécution standalone."""

            def __init__(self, name, cache_dir="data/raw/cache/", cache_ttl_hours=6, timeout=10, retries=3, delay=0.5):
                import requests
                self.name = name
                self.cache_dir = Path(cache_dir) / name
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                self.cache_ttl = timedelta(hours=cache_ttl_hours)
                self.timeout = timeout
                self.retries = retries
                self.delay = delay
                self.session = requests.Session()
                self.session.headers.update({
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                })
                self._last_request_time = 0

            def _get(self, url, params=None):
                try:
                    response = self.session.get(url, params=params, timeout=self.timeout)
                    response.raise_for_status()
                    return response
                except Exception as e:
                    logger.error(f"Erreur GET {url}: {e}")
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

            def _safe_int(self, value):
                try:
                    if pd.isna(value):
                        return 0
                    return int(float(str(value).replace(",", "")))
                except:
                    return 0

            def _safe_float(self, value):
                try:
                    if pd.isna(value):
                        return 0.0
                    return float(str(value).replace(",", ""))
                except:
                    return 0.0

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
                    return datetime.strptime(str(value), "%Y-%m-%d").isoformat()
                except:
                    return None

            def _extract_team_id_from_url(self, url):
                import re
                m = re.search(r"/team/(\d+)", url)
                return int(m.group(1)) if m else None

            def _extract_match_id_from_url(self, url):
                import re
                m = re.search(r"/match/(\d+)", url)
                return int(m.group(1)) if m else None


class UnderstatScraper(Scraper):
    """
    Scraper pour Understat.com.
    Spécialisé dans les données de xG (expected goals).
    
    Récupère :
        - xG et xGA par match
        - xG par tir (position, type, etc.)
        - xG par joueur
        - Statistiques de tir (shots on target, etc.)
        - Heatmaps de tirs (positions)
    """

    BASE_URL = "https://understat.com"
    LEAGUE_IDS = {
        "Premier League": "EPL",
        "La Liga": "La_liga",
        "Bundesliga": "Bundesliga",
        "Serie A": "Serie_A",
        "Ligue 1": "Ligue_1",
        "Ligue des Champions": "Champions_League",
        "Europa League": "Europa_League",
    }

    def __init__(self, **kwargs):
        super().__init__(name="understat", **kwargs)

        # Understat utilise des données JSON embarquées dans le JavaScript
        self.json_pattern = re.compile(r"var\s+(\w+)\s*=\s*JSON\.parse\('([^']+)'\)")
        self.team_json_pattern = re.compile(r"teamsData\s*=\s*JSON\.parse\('([^']+)'\)")

    # ========================================================================
    # Méthodes principales
    # ========================================================================

    def fetch(self, **kwargs) -> Dict[str, Any]:
        """
        Point d'entrée principal.
        kwargs possibles :
            - team_id: ID de l'équipe sur Understat
            - team_name: Nom de l'équipe (alternatif)
            - league: Ligue (ex: "Premier League")
            - season: Saison (ex: "2025")
            - match_id: ID d'un match spécifique
            - player_id: ID d'un joueur spécifique
            - fetch_shots: Booléen pour récupérer les détails des tirs
        """
        result = {}

        # Récupération des données de l'équipe
        if "team_id" in kwargs or "team_name" in kwargs:
            team_id = kwargs.get("team_id")
            team_name = kwargs.get("team_name")
            league = kwargs.get("league", "Premier League")
            season = kwargs.get("season", "2025")

            if not team_id and team_name:
                team_id = self._find_team_id(team_name, league, season)

            if team_id:
                result["team"] = self.fetch_team_stats(team_id, season)
                result["matches"] = self.fetch_team_matches(team_id, season)

        # Récupération d'un match spécifique
        if "match_id" in kwargs:
            result["match"] = self.fetch_match_data(kwargs["match_id"])

        # Récupération des tirs d'un joueur
        if "player_id" in kwargs:
            result["player_shots"] = self.fetch_player_shots(kwargs["player_id"])

        return result

    # ========================================================================
    # Données d'équipe
    # ========================================================================

    def fetch_team_stats(self, team_id: int, season: str = "2025") -> Optional[Dict]:
        """
        Récupère les statistiques xG d'une équipe pour une saison.
        """
        url = f"{self.BASE_URL}/team/{team_id}/{season}"
        cache_key = self._cache_key(team_id=team_id, season=season, type="team_stats")

        return self._fetch_with_cache(cache_key, self._fetch_team_stats_impl, url)

    def _fetch_team_stats_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Extraire les données JSON du JavaScript
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string and "teamsData" in script.string:
                match = self.team_json_pattern.search(script.string)
                if match:
                    try:
                        json_str = match.group(1)
                        # Échapper les caractères spéciaux
                        json_str = json_str.replace("\\'", "'")
                        data = json.loads(json_str)
                        return self._parse_team_data(data)
                    except json.JSONDecodeError as e:
                        logger.warning(f"Erreur de parsing JSON: {e}")
                        continue

        logger.warning(f"Aucune donnée d'équipe trouvée pour {url}")
        return None

    def _parse_team_data(self, data: Dict) -> Dict:
        """
        Parse les données JSON d'une équipe.
        """
        result = {
            "source": "understat",
            "matches": [],
            "total_stats": {
                "matches": 0,
                "goals": 0,
                "goals_conceded": 0,
                "xg": 0.0,
                "xga": 0.0,
                "xg_diff": 0.0,
                "shots": 0,
                "shots_on_target": 0,
                "shots_off_target": 0,
                "shots_blocked": 0,
                "key_passes": 0,
                "assists": 0,
                "big_chances": 0,
                "big_chances_missed": 0,
            }
        }

        # Les données Understat sont structurées différemment selon la page
        # On extrait les informations disponibles

        if "history" in data:
            for match in data["history"]:
                match_data = {
                    "match_id": match.get("id"),
                    "date": match.get("date"),
                    "home_team": match.get("h", {}).get("title"),
                    "away_team": match.get("a", {}).get("title"),
                    "home_goals": match.get("goals", {}).get("h"),
                    "away_goals": match.get("goals", {}).get("a"),
                    "home_xg": match.get("xG", {}).get("h"),
                    "away_xg": match.get("xG", {}).get("a"),
                    "home_shots": match.get("shots", {}).get("h"),
                    "away_shots": match.get("shots", {}).get("a"),
                    "home_shots_on_target": match.get("shotsOnTarget", {}).get("h"),
                    "away_shots_on_target": match.get("shotsOnTarget", {}).get("a"),
                    "home_goalkeeper_saves": match.get("goalkeeper", {}).get("h", {}).get("saves"),
                    "away_goalkeeper_saves": match.get("goalkeeper", {}).get("a", {}).get("saves"),
                }
                result["matches"].append(match_data)

                # Mettre à jour les totaux
                stats = result["total_stats"]
                stats["matches"] += 1
                stats["goals"] += match_data.get("home_goals", 0) + match_data.get("away_goals", 0)
                stats["xg"] += match_data.get("home_xg", 0) + match_data.get("away_xg", 0)

        return result

    # ========================================================================
    # Matchs d'une équipe
    # ========================================================================

    def fetch_team_matches(self, team_id: int, season: str = "2025") -> List[Dict]:
        """
        Récupère tous les matchs d'une équipe avec les données xG.
        """
        url = f"{self.BASE_URL}/team/{team_id}/{season}"
        cache_key = self._cache_key(team_id=team_id, season=season, type="matches")

        data = self._fetch_with_cache(cache_key, self._fetch_team_stats_impl, url)
        return data.get("matches", []) if data else []

    # ========================================================================
    # Données d'un match spécifique
    # ========================================================================

    def fetch_match_data(self, match_id: int) -> Optional[Dict]:
        """
        Récupère les données détaillées d'un match.
        """
        url = f"{self.BASE_URL}/match/{match_id}"
        cache_key = self._cache_key(match_id=match_id, type="match_data")

        return self._fetch_with_cache(cache_key, self._fetch_match_data_impl, url)

    def _fetch_match_data_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        result = {
            "match_id": self._extract_match_id_from_url(url),
            "shots": [],
            "home_team": {},
            "away_team": {},
            "summary": {},
        }

        # Extraire les données du JavaScript
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string:
                # Chercher les données JSON
                json_patterns = [
                    r"var\s+shotsData\s*=\s*JSON\.parse\('([^']+)'\)",
                    r"var\s+matchData\s*=\s*JSON\.parse\('([^']+)'\)",
                ]
                for pattern in json_patterns:
                    match = re.search(pattern, script.string)
                    if match:
                        try:
                            json_str = match.group(1)
                            json_str = json_str.replace("\\'", "'")
                            data = json.loads(json_str)
                            if "shotsData" in pattern:
                                result["shots"] = self._parse_shots_data(data)
                            elif "matchData" in pattern:
                                result.update(self._parse_match_data(data))
                        except json.JSONDecodeError as e:
                            logger.warning(f"Erreur de parsing JSON pour {url}: {e}")
                            continue

        # Extraire les informations de base du match
        self._extract_match_info(soup, result)

        return result

    def _parse_shots_data(self, data: Dict) -> List[Dict]:
        """
        Parse les données de tirs d'un match.
        """
        shots = []
        for shot in data.get("shots", []):
            shot_data = {
                "minute": shot.get("minute"),
                "player": shot.get("player"),
                "player_id": shot.get("player_id"),
                "team": shot.get("team"),
                "team_id": shot.get("team_id"),
                "xg": shot.get("xG"),
                "result": shot.get("result"),  # Goal, Saved, Blocked, Missed
                "situation": shot.get("situation"),  # OpenPlay, SetPiece, CounterAttack
                "position": {
                    "x": shot.get("X"),
                    "y": shot.get("Y"),
                    "zone": self._get_zone(shot.get("X", 0), shot.get("Y", 0))
                },
                "body_part": shot.get("body_part"),  # RightFoot, LeftFoot, Head
                "assist": shot.get("assist"),
                "assist_x": shot.get("assist_x"),
                "assist_y": shot.get("assist_y"),
            }
            shots.append(shot_data)

        return shots

    def _parse_match_data(self, data: Dict) -> Dict:
        """
        Parse les données globales d'un match.
        """
        result = {
            "home_team": {},
            "away_team": {},
            "summary": {},
        }

        # Extraire les statistiques des équipes
        for team_key in ["h", "a"]:
            team_data = data.get(team_key, {})
            prefix = "home" if team_key == "h" else "away"
            result[f"{prefix}_team"] = {
                "name": team_data.get("title"),
                "goals": team_data.get("goals"),
                "xg": team_data.get("xG"),
                "shots": team_data.get("shots"),
                "shots_on_target": team_data.get("shotsOnTarget"),
                "possession": team_data.get("possession"),
                "passes": team_data.get("passes"),
                "passes_accuracy": team_data.get("passes_accuracy"),
                "fouls": team_data.get("fouls"),
                "yellow_cards": team_data.get("yellow_cards"),
                "red_cards": team_data.get("red_cards"),
                "corners": team_data.get("corners"),
                "offside": team_data.get("offside"),
                "saves": team_data.get("goalkeeper", {}).get("saves") if team_data.get("goalkeeper") else None,
            }

        return result

    def _extract_match_info(self, soup: BeautifulSoup, result: Dict):
        """
        Extrait les informations de base d'un match depuis le HTML.
        """
        # Score
        score_element = soup.find("div", {"class": "score"})
        if score_element:
            score_text = score_element.get_text(strip=True)
            scores = re.findall(r"\d+", score_text)
            if len(scores) >= 2:
                result["home_goals"] = int(scores[0])
                result["away_goals"] = int(scores[1])

        # Équipes
        team_elements = soup.find_all("div", {"class": "team"})
        teams = []
        for el in team_elements:
            name = el.get_text(strip=True)
            if name:
                teams.append(name)

        if len(teams) >= 2:
            result["home_team"]["name"] = teams[0]
            result["away_team"]["name"] = teams[1]

        # Date
        date_element = soup.find("div", {"class": "date"})
        if date_element:
            result["date"] = date_element.get_text(strip=True)

        # Stade
        venue_element = soup.find("div", {"class": "venue"})
        if venue_element:
            result["venue"] = venue_element.get_text(strip=True)

    # ========================================================================
    # Tirs d'un joueur
    # ========================================================================

    def fetch_player_shots(self, player_id: int) -> List[Dict]:
        """
        Récupère l'historique des tirs d'un joueur.
        """
        url = f"{self.BASE_URL}/player/{player_id}"
        cache_key = self._cache_key(player_id=player_id, type="player_shots")

        data = self._fetch_with_cache(cache_key, self._fetch_player_shots_impl, url)
        return data.get("shots", []) if data else []

    def _fetch_player_shots_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        result = {"shots": [], "player": {}}

        # Extraire les données JSON du JavaScript
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string and "shotsData" in script.string:
                match = re.search(r"var\s+shotsData\s*=\s*JSON\.parse\('([^']+)'\)", script.string)
                if match:
                    try:
                        json_str = match.group(1)
                        json_str = json_str.replace("\\'", "'")
                        data = json.loads(json_str)
                        result["shots"] = self._parse_shots_data(data)
                        # Extraire les informations du joueur
                        if data.get("player"):
                            result["player"] = {
                                "name": data["player"].get("name"),
                                "team": data["player"].get("team"),
                                "position": data["player"].get("position"),
                            }
                    except json.JSONDecodeError as e:
                        logger.warning(f"Erreur de parsing JSON pour {url}: {e}")

        return result

    # ========================================================================
    # Classements xG
    # ========================================================================

    def fetch_xg_standings(self, league: str, season: str = "2025") -> Optional[pd.DataFrame]:
        """
        Récupère le classement xG d'une ligue.
        """
        league_id = self.LEAGUE_IDS.get(league)
        if not league_id:
            logger.warning(f"Ligue non reconnue: {league}")
            return None

        url = f"{self.BASE_URL}/league/{league_id}/{season}"
        cache_key = self._cache_key(league=league, season=season, type="xg_standings")

        return self._fetch_with_cache(cache_key, self._fetch_xg_standings_impl, url)

    def _fetch_xg_standings_impl(self, url: str) -> Optional[pd.DataFrame]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Extraire les données JSON
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string and "teamsData" in script.string:
                match = self.team_json_pattern.search(script.string)
                if match:
                    try:
                        json_str = match.group(1)
                        json_str = json_str.replace("\\'", "'")
                        data = json.loads(json_str)
                        return self._parse_xg_standings(data)
                    except json.JSONDecodeError as e:
                        logger.warning(f"Erreur de parsing JSON: {e}")
                        continue

        return None

    def _parse_xg_standings(self, data: Dict) -> pd.DataFrame:
        """
        Parse le classement xG en DataFrame.
        """
        rows = []
        for team_id, team_data in data.items():
            row = {
                "team": team_data.get("title"),
                "team_id": team_id,
                "matches": team_data.get("matches"),
                "goals_scored": team_data.get("goals"),
                "goals_conceded": team_data.get("goalsConceded"),
                "xg": team_data.get("xG"),
                "xga": team_data.get("xGA"),
                "xg_diff": team_data.get("xG") - team_data.get("xGA"),
                "shots": team_data.get("shots"),
                "shots_on_target": team_data.get("shotsOnTarget"),
                "key_passes": team_data.get("keyPasses"),
                "assists": team_data.get("assists"),
                "big_chances": team_data.get("bigChances"),
                "big_chances_missed": team_data.get("bigChancesMissed"),
            }
            rows.append(row)

        df = pd.DataFrame(rows)
        df = df.sort_values("xg_diff", ascending=False).reset_index(drop=True)
        return df

    # ========================================================================
    # Méthodes utilitaires
    # ========================================================================

    def _find_team_id(self, team_name: str, league: str, season: str = "2025") -> Optional[int]:
        """
        Trouve l'ID Understat d'une équipe à partir de son nom.
        """
        league_id = self.LEAGUE_IDS.get(league)
        if not league_id:
            logger.warning(f"Ligue non reconnue: {league}")
            return None

        url = f"{self.BASE_URL}/league/{league_id}/{season}"
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Chercher dans les données JSON
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string and "teamsData" in script.string:
                match = self.team_json_pattern.search(script.string)
                if match:
                    try:
                        json_str = match.group(1)
                        json_str = json_str.replace("\\'", "'")
                        data = json.loads(json_str)
                        for team_id, team_data in data.items():
                            if team_name.lower() in team_data.get("title", "").lower():
                                return int(team_id)
                    except json.JSONDecodeError:
                        continue

        logger.warning(f"Équipe non trouvée: {team_name} dans {league}")
        return None

    def _extract_match_id_from_url(self, url: str) -> Optional[int]:
        """Extrait l'ID d'un match d'une URL Understat."""
        match = re.search(r"/match/(\d+)", url)
        return int(match.group(1)) if match else None

    def _get_zone(self, x: float, y: float) -> str:
        """
        Détermine la zone du terrain à partir des coordonnées x,y.
        Understat utilise des coordonnées normalisées (0-100).
        """
        if x < 20:
            return "Left"
        elif x > 80:
            return "Right"
        else:
            return "Center"

    def _parse(self, raw_data: Any) -> Dict[str, Any]:
        """Implémentation de la méthode abstraite _parse."""
        return raw_data

    def _validate(self, data: Dict[str, Any]) -> bool:
        """Validation des données."""
        if not data:
            return False
        if "team" in data and data["team"] is None:
            return False
        return True


# ============================================================================
# Fonctions utilitaires pour une utilisation rapide
# ============================================================================

def get_team_xg(team_name: str, league: str = "Premier League", season: str = "2025") -> Optional[Dict]:
    """
    Récupère les stats xG d'une équipe.
    """
    scraper = UnderstatScraper()
    team_id = scraper._find_team_id(team_name, league, season)
    if not team_id:
        logger.error(f"Équipe non trouvée: {team_name}")
        return None
    return scraper.fetch_team_stats(team_id, season)


def get_match_xg(match_id: int) -> Optional[Dict]:
    """
    Récupère les données xG d'un match.
    """
    scraper = UnderstatScraper()
    return scraper.fetch_match_data(match_id)


def get_player_shots(player_id: int) -> List[Dict]:
    """
    Récupère les tirs d'un joueur.
    """
    scraper = UnderstatScraper()
    return scraper.fetch_player_shots(player_id)


def get_xg_standings(league: str = "Premier League", season: str = "2025") -> Optional[pd.DataFrame]:
    """
    Récupère le classement xG d'une ligue.
    """
    scraper = UnderstatScraper()
    return scraper.fetch_xg_standings(league, season)