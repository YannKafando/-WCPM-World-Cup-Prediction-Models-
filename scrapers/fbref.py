"""
scrapers/fbref.py
Scraper pour FBref.com.
Récupère les statistiques d'équipe, les résultats de matchs, les données de joueurs,
et les métriques avancées (xG, xGA, possession, etc.).
"""

import re
import time
import json
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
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
            """Fallback minimal pour une exécution standalone."""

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
                import time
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
                    return float(str(value).replace(",", ""))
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
                    return datetime.strptime(str(value), "%Y-%m-%d").isoformat()
                except:
                    return None

            def _extract_team_id_from_url(self, url):
                import re
                m = re.search(r"/squads/([a-f0-9]+)/", url)
                return m.group(1) if m else None

            def _extract_match_id_from_url(self, url):
                import re
                m = re.search(r"/matches/([a-f0-9]+)", url)
                return m.group(1) if m else None


class FBrefScraper(Scraper):
    """
    Scraper pour FBref.com.
    Récupère les données suivantes :
        - Statistiques d'équipe (xG, xGA, possession, tirs, etc.)
        - Résultats de matchs (score, xG, métriques détaillées)
        - Données de joueurs (statistiques individuelles)
        - Classements et formes récentes
    """

    BASE_URL = "https://fbref.com"
    LEAGUE_CODES = {
        "Premier League": "EPL",
        "La Liga": "La-Liga",
        "Bundesliga": "Bundesliga",
        "Serie A": "Serie-A",
        "Ligue 1": "Ligue-1",
        "Ligue des Champions": "Champions-League",
        "Europa League": "Europa-League",
        "World Cup": "World-Cup",
    }

    # Sélecteurs CSS pour les différentes tables
    TABLE_SELECTORS = {
        "team_stats": "#stats_standard",
        "match_results": "#matchlogs_for",
        "player_stats": "#stats_standard",
        "shooting": "#stats_shooting",
        "passing": "#stats_passing",
        "defense": "#stats_defense",
        "possession": "#stats_possession",
        "keeper": "#stats_keeper",
        "misc": "#stats_misc",
    }

    def __init__(
        self,
        use_cloudscraper: bool = True,
        **kwargs
    ):
        """
        Args:
            use_cloudscraper: Utiliser cloudscraper pour bypass Cloudflare
        """
        super().__init__(name="fbref", **kwargs)

        self.use_cloudscraper = use_cloudscraper
        if use_cloudscraper:
            try:
                import cloudscraper
                self.cloudscraper = cloudscraper.create_scraper()
                logger.info("cloudscraper initialisé pour bypass Cloudflare")
            except ImportError:
                logger.warning("cloudscraper non disponible, utilisation de requests standard")
                self.use_cloudscraper = False

    # ========================================================================
    # Méthodes principales
    # ========================================================================

    def fetch(self, **kwargs) -> Dict[str, Any]:
        """
        Point d'entrée principal pour la collecte de données.
        kwargs possibles :
            - team_id: ID de l'équipe sur FBref (ex: "206d90db" pour Barca)
            - team_name: Nom de l'équipe (alternative à team_id)
            - league: Ligue (ex: "Premier League")
            - season: Saison (ex: "2025-2026")
            - match_id: ID d'un match spécifique
            - fetch_players: Booléen pour récupérer les données des joueurs
        """
        result = {}

        # Récupération des données d'équipe
        if "team_id" in kwargs or "team_name" in kwargs:
            team_id = kwargs.get("team_id")
            team_name = kwargs.get("team_name")
            league = kwargs.get("league", "Premier League")
            season = kwargs.get("season", "2025-2026")

            if not team_id:
                team_id = self._find_team_id(team_name, league)

            if team_id:
                result["team"] = self.fetch_team_stats(team_id, season)
                result["matches"] = self.fetch_match_results(team_id, season)

                if kwargs.get("fetch_players", False):
                    result["players"] = self.fetch_player_stats(team_id, season)

        # Récupération d'un match spécifique
        if "match_id" in kwargs:
            result["match"] = self.fetch_match_details(kwargs["match_id"])

        # Récupération des classements
        if "league" in kwargs and "standings" in kwargs.get("fetch", []):
            result["standings"] = self.fetch_standings(
                kwargs["league"],
                kwargs.get("season", "2025-2026")
            )

        return result

    # ========================================================================
    # Données d'équipe
    # ========================================================================

    def fetch_team_stats(self, team_id: str, season: str = "2025-2026") -> Optional[Dict]:
        """
        Récupère les statistiques d'une équipe pour une saison donnée.
        """
        url = f"{self.BASE_URL}/en/squads/{team_id}/stats"
        cache_key = self._cache_key(team_id=team_id, season=season, type="team_stats")

        return self._fetch_with_cache(cache_key, self._fetch_team_stats_impl, url, season)

    def _fetch_team_stats_impl(self, url: str, season: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Trouver la table des statistiques
        table = soup.find("table", {"id": "stats_standard"})
        if table is None:
            logger.warning(f"Table stats_standard non trouvée pour {url}")
            return None

        # Extraire les données avec pandas
        try:
            df = pd.read_html(str(table))[0]
            # Nettoyer les colonnes
            df.columns = [c[1] if isinstance(c, tuple) else c for c in df.columns]
            # Filtrer les lignes de total
            df = df[~df["Rk"].str.contains("Team Total", na=False)]
            df = df[~df["Rk"].str.contains("Opponent", na=False)]

            if len(df) > 0:
                row = df.iloc[0]
                return {
                    "source": "fbref",
                    "team_id": self._extract_team_id_from_url(url),
                    "season": season,
                    "matches_played": self._safe_int(row.get("MP")),
                    "wins": self._safe_int(row.get("W")),
                    "draws": self._safe_int(row.get("D")),
                    "losses": self._safe_int(row.get("L")),
                    "goals_scored": self._safe_int(row.get("GF")),
                    "goals_conceded": self._safe_int(row.get("GA")),
                    "goal_difference": self._safe_int(row.get("GD")),
                    "points": self._safe_int(row.get("Pts")),
                    "xg": self._safe_float(row.get("xG")),
                    "xga": self._safe_float(row.get("xGA")),
                    "xg_diff": self._safe_float(row.get("xGD")),
                    "xg_per_shot": self._safe_float(row.get("xG/Sh")),
                    "shots": self._safe_float(row.get("Sh")),
                    "shots_on_target": self._safe_float(row.get("SoT")),
                    "shots_on_target_pct": self._safe_float(row.get("SoT%")),
                    "possession": self._safe_float(row.get("Poss")),
                    "passes_completed": self._safe_float(row.get("Cmp")),
                    "passes_attempted": self._safe_float(row.get("Att")),
                    "passes_accuracy": self._safe_float(row.get("Cmp%")),
                    "passes_total_distance": self._safe_float(row.get("TotDist")),
                    "progressive_passes": self._safe_float(row.get("PrgDist")),
                    "key_passes": self._safe_float(row.get("KP")),
                    "crosses": self._safe_float(row.get("Crs")),
                    "corners": self._safe_float(row.get("CK")),
                    "fouls": self._safe_float(row.get("Fls")),
                    "fouls_drawn": self._safe_float(row.get("Fld")),
                    "offsides": self._safe_float(row.get("Off")),
                    "yellow_cards": self._safe_float(row.get("CrdY")),
                    "red_cards": self._safe_float(row.get("CrdR")),
                    "tackles": self._safe_float(row.get("Tkl")),
                    "tackles_won": self._safe_float(row.get("TklW")),
                    "interceptions": self._safe_float(row.get("Int")),
                    "clearances": self._safe_float(row.get("Clr")),
                    "blocks": self._safe_float(row.get("Blk")),
                    "aerial_duels_won": self._safe_float(row.get("AerWon")),
                    "aerial_duels_total": self._safe_float(row.get("Aer")),
                    "aerial_duels_pct": self._safe_float(row.get("Aer%")),
                    "fouled_penalties": self._safe_int(row.get("PKwon")),
                    "penalties_scored": self._safe_int(row.get("PK")),
                    "penalties_attempted": self._safe_int(row.get("PKatt")),
                }
        except Exception as e:
            logger.error(f"Erreur lors de l'extraction des stats d'équipe: {e}")
            return None

    # ========================================================================
    # Résultats de matchs
    # ========================================================================

    def fetch_match_results(self, team_id: str, season: str = "2025-2026") -> List[Dict]:
        """
        Récupère les résultats de matchs d'une équipe pour une saison donnée.
        """
        url = f"{self.BASE_URL}/en/squads/{team_id}/matchlogs"
        cache_key = self._cache_key(team_id=team_id, season=season, type="match_results")

        return self._fetch_with_cache(cache_key, self._fetch_match_results_impl, url, season) or []

    def _fetch_match_results_impl(self, url: str, season: str) -> Optional[List[Dict]]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Trouver la table des matchs
        table = soup.find("table", {"id": "matchlogs_for"})
        if table is None:
            logger.warning(f"Table matchlogs_for non trouvée pour {url}")
            return None

        try:
            df = pd.read_html(str(table))[0]
            # Nettoyer les colonnes
            df.columns = [c[1] if isinstance(c, tuple) else c for c in df.columns]

            matches = []
            for _, row in df.iterrows():
                # Vérifier que c'est une ligne de match valide
                if pd.isna(row.get("Date")):
                    continue

                match = {
                    "date": self._safe_date(row.get("Date")),
                    "competition": self._safe_str(row.get("Comp")),
                    "round": self._safe_str(row.get("Round")),
                    "venue": self._safe_str(row.get("Venue")),
                    "result": self._safe_str(row.get("Result")),
                    "home_team": self._safe_str(row.get("Home")),
                    "away_team": self._safe_str(row.get("Away")),
                    "goals_for": self._safe_int(row.get("GF")),
                    "goals_against": self._safe_int(row.get("GA")),
                    "xg_for": self._safe_float(row.get("xG")),
                    "xg_against": self._safe_float(row.get("xGA")),
                    "possession": self._safe_float(row.get("Poss")),
                    "attendance": self._safe_int(row.get("Attendance")),
                    "referee": self._safe_str(row.get("Referee")),
                    "match_report": self._safe_str(row.get("Match Report")),
                }

                # Extraire le match_id de l'URL du rapport
                if match["match_report"]:
                    match["match_id"] = self._extract_match_id_from_url(match["match_report"])

                matches.append(match)

            logger.info(f"Récupéré {len(matches)} matchs pour {season}")
            return matches

        except Exception as e:
            logger.error(f"Erreur lors de l'extraction des matchs: {e}")
            return None

    # ========================================================================
    # Détails d'un match spécifique
    # ========================================================================

    def fetch_match_details(self, match_id: str) -> Optional[Dict]:
        """
        Récupère les détails d'un match spécifique.
        """
        url = f"{self.BASE_URL}/en/matches/{match_id}"
        cache_key = self._cache_key(match_id=match_id, type="match_details")

        return self._fetch_with_cache(cache_key, self._fetch_match_details_impl, url)

    def _fetch_match_details_impl(self, url: str) -> Optional[Dict]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        result = {
            "match_id": self._extract_match_id_from_url(url),
            "url": url,
        }

        # Extraire les informations de base
        # Score et équipes
        score_div = soup.find("div", {"class": "score"})
        if score_div:
            score_text = score_div.get_text(strip=True)
            scores = re.findall(r"\d+", score_text)
            if len(scores) >= 2:
                result["home_goals"] = int(scores[0])
                result["away_goals"] = int(scores[1])

        # Extraire les statistiques xG
        xg_section = soup.find("div", {"id": "expected_goals"})
        if xg_section:
            xg_items = xg_section.find_all("div", {"class": "xg_summary"})
            for item in xg_items:
                text = item.get_text(strip=True)
                if "Home" in text or "Away" in text:
                    numbers = re.findall(r"\d+\.\d+", text)
                    if numbers:
                        if "Home" in text:
                            result["home_xg"] = float(numbers[0])
                        else:
                            result["away_xg"] = float(numbers[0])

        # Extraire les statistiques de la table "Match Summary"
        summary_table = soup.find("table", {"id": "summary"})
        if summary_table:
            try:
                df = pd.read_html(str(summary_table))[0]
                summary_stats = {}
                for _, row in df.iterrows():
                    if len(row) >= 2:
                        key = str(row.iloc[0]).strip()
                        values = [str(v).strip() for v in row.iloc[1:]]
                        summary_stats[key] = values
                result["summary_stats"] = summary_stats
            except Exception as e:
                logger.warning(f"Erreur lors de l'extraction du summary: {e}")

        # Extraire les buteurs
        goalscorers = []
        goals_table = soup.find("table", {"id": "goals"})
        if goals_table:
            try:
                df = pd.read_html(str(goals_table))[0]
                for _, row in df.iterrows():
                    if len(row) >= 4:
                        goalscorers.append({
                            "player": self._safe_str(row.iloc[0]),
                            "team": self._safe_str(row.iloc[1]),
                            "assist": self._safe_str(row.iloc[2]),
                            "minute": self._safe_str(row.iloc[3]),
                        })
                result["goalscorers"] = goalscorers
            except Exception as e:
                logger.warning(f"Erreur lors de l'extraction des buteurs: {e}")

        return result

    # ========================================================================
    # Données des joueurs
    # ========================================================================

    def fetch_player_stats(self, team_id: str, season: str = "2025-2026") -> List[Dict]:
        """
        Récupère les statistiques des joueurs d'une équipe.
        """
        url = f"{self.BASE_URL}/en/squads/{team_id}/stats"
        cache_key = self._cache_key(team_id=team_id, season=season, type="player_stats")

        return self._fetch_with_cache(cache_key, self._fetch_player_stats_impl, url) or []

    def _fetch_player_stats_impl(self, url: str) -> Optional[List[Dict]]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Trouver la table des joueurs
        table = soup.find("table", {"id": "stats_standard"})
        if table is None:
            logger.warning(f"Table stats_standard non trouvée pour {url}")
            return None

        try:
            df = pd.read_html(str(table))[0]
            # Nettoyer les colonnes
            df.columns = [c[1] if isinstance(c, tuple) else c for c in df.columns]

            players = []
            for _, row in df.iterrows():
                # Ignorer les lignes de total
                if "Total" in str(row.get("Player", "")):
                    continue

                player = {
                    "name": self._safe_str(row.get("Player")),
                    "nationality": self._safe_str(row.get("Nation")),
                    "position": self._safe_str(row.get("Pos")),
                    "age": self._safe_int(row.get("Age")),
                    "minutes_played": self._safe_int(row.get("Min")),
                    "matches_played": self._safe_int(row.get("MP")),
                    "starts": self._safe_int(row.get("Starts")),
                    "goals": self._safe_int(row.get("Gls")),
                    "assists": self._safe_int(row.get("Ast")),
                    "xg": self._safe_float(row.get("xG")),
                    "xa": self._safe_float(row.get("xAG")),
                    "shots": self._safe_float(row.get("Sh")),
                    "shots_on_target": self._safe_float(row.get("SoT")),
                    "shots_on_target_pct": self._safe_float(row.get("SoT%")),
                    "passes_completed": self._safe_float(row.get("Cmp")),
                    "passes_attempted": self._safe_float(row.get("Att")),
                    "passes_accuracy": self._safe_float(row.get("Cmp%")),
                    "key_passes": self._safe_float(row.get("KP")),
                    "crosses": self._safe_float(row.get("Crs")),
                    "tackles": self._safe_float(row.get("Tkl")),
                    "interceptions": self._safe_float(row.get("Int")),
                    "clearances": self._safe_float(row.get("Clr")),
                    "yellow_cards": self._safe_int(row.get("CrdY")),
                    "red_cards": self._safe_int(row.get("CrdR")),
                    "fouls": self._safe_int(row.get("Fls")),
                    "fouls_drawn": self._safe_int(row.get("Fld")),
                    "penalties_scored": self._safe_int(row.get("PK")),
                    "penalties_attempted": self._safe_int(row.get("PKatt")),
                    "aerial_duels_won": self._safe_int(row.get("AerWon")),
                    "aerial_duels_total": self._safe_int(row.get("Aer")),
                    "aerial_duels_pct": self._safe_float(row.get("Aer%")),
                }
                players.append(player)

            logger.info(f"Récupéré {len(players)} joueurs")
            return players

        except Exception as e:
            logger.error(f"Erreur lors de l'extraction des stats joueurs: {e}")
            return None

    # ========================================================================
    # Classements
    # ========================================================================

    def fetch_standings(self, league: str, season: str = "2025-2026") -> Optional[pd.DataFrame]:
        """
        Récupère le classement d'une ligue.
        """
        league_code = self.LEAGUE_CODES.get(league)
        if not league_code:
            logger.warning(f"Ligue non reconnue: {league}")
            return None

        url = f"{self.BASE_URL}/en/comps/{league_code}/{season}/standings"
        cache_key = self._cache_key(league=league, season=season, type="standings")

        return self._fetch_with_cache(cache_key, self._fetch_standings_impl, url)

    def _fetch_standings_impl(self, url: str) -> Optional[pd.DataFrame]:
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Trouver la table du classement
        table = soup.find("table", {"id": "results"})
        if table is None:
            table = soup.find("table", {"class": "standings"})

        if table is None:
            logger.warning("Table de classement non trouvée")
            return None

        try:
            df = pd.read_html(str(table))[0]
            # Nettoyer les colonnes
            df.columns = [c[1] if isinstance(c, tuple) else c for c in df.columns]
            logger.info(f"Classement récupéré: {len(df)} équipes")
            return df

        except Exception as e:
            logger.error(f"Erreur lors de l'extraction du classement: {e}")
            return None

    # ========================================================================
    # Méthodes utilitaires
    # ========================================================================

    def _find_team_id(self, team_name: str, league: str) -> Optional[str]:
        """
        Trouve l'ID FBref d'une équipe à partir de son nom.
        """
        league_code = self.LEAGUE_CODES.get(league)
        if not league_code:
            logger.warning(f"Ligue non reconnue: {league}")
            return None

        # Chercher dans la page de la ligue
        url = f"{self.BASE_URL}/en/comps/{league_code}/stats"
        soup = self._get_soup(url)
        if soup is None:
            return None

        # Chercher le lien de l'équipe
        for link in soup.find_all("a"):
            href = link.get("href", "")
            if "/squads/" in href and team_name.lower() in link.get_text(strip=True).lower():
                # Extraire l'ID
                match = re.search(r"/squads/([a-f0-9]+)/", href)
                if match:
                    return match.group(1)

        logger.warning(f"Équipe non trouvée: {team_name} dans {league}")
        return None

    def _extract_team_id_from_url(self, url: str) -> Optional[str]:
        """Extrait l'ID d'équipe d'une URL FBref."""
        match = re.search(r"/squads/([a-f0-9]+)/", url)
        return match.group(1) if match else None

    def _extract_match_id_from_url(self, url: str) -> Optional[str]:
        """Extrait l'ID d'un match d'une URL FBref."""
        match = re.search(r"/matches/([a-f0-9]+)", url)
        return match.group(1) if match else None

    def _safe_int(self, value) -> int:
        """Convertit une valeur en entier de manière sécurisée."""
        if pd.isna(value):
            return 0
        if isinstance(value, (int, float)):
            return int(value)
        try:
            return int(float(str(value).replace(",", "")))
        except (ValueError, TypeError):
            return 0

    def _safe_float(self, value) -> float:
        """Convertit une valeur en float de manière sécurisée."""
        if pd.isna(value):
            return 0.0
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(str(value).replace(",", ""))
        except (ValueError, TypeError):
            return 0.0

    def _safe_str(self, value) -> str:
        """Convertit une valeur en chaîne de caractères."""
        if pd.isna(value):
            return ""
        return str(value).strip()

    def _safe_date(self, value) -> Optional[str]:
        """Convertit une valeur en date ISO."""
        if pd.isna(value):
            return None
        try:
            if isinstance(value, datetime):
                return value.isoformat()
            dt = datetime.strptime(str(value), "%Y-%m-%d")
            return dt.isoformat()
        except (ValueError, TypeError):
            return None

    def _parse(self, raw_data: Any) -> Dict[str, Any]:
        """Implémentation de la méthode abstraite _parse."""
        # Déjà géré dans les méthodes spécifiques
        return raw_data

    def _validate(self, data: Dict[str, Any]) -> bool:
        """Validation des données."""
        if not data:
            return False
        if "team" in data and data["team"] is None:
            return False
        return True


# ============================================================================
# Fonction utilitaire pour une utilisation rapide
# ============================================================================

def get_team_stats(team_name: str, league: str = "Premier League", season: str = "2025-2026") -> Optional[Dict]:
    """
    Fonction rapide pour récupérer les stats d'une équipe.
    """
    scraper = FBrefScraper()
    team_id = scraper._find_team_id(team_name, league)
    if not team_id:
        logger.error(f"Équipe non trouvée: {team_name}")
        return None
    return scraper.fetch_team_stats(team_id, season)


def get_match_results(team_name: str, league: str = "Premier League", season: str = "2025-2026") -> Optional[List[Dict]]:
    """
    Fonction rapide pour récupérer les résultats de matchs d'une équipe.
    """
    scraper = FBrefScraper()
    team_id = scraper._find_team_id(team_name, league)
    if not team_id:
        logger.error(f"Équipe non trouvée: {team_name}")
        return None
    return scraper.fetch_match_results(team_id, season)


def get_match_details(match_id: str) -> Optional[Dict]:
    """
    Fonction rapide pour récupérer les détails d'un match.
    """
    scraper = FBrefScraper()
    return scraper.fetch_match_details(match_id)