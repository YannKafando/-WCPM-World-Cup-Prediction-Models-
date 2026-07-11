# Football Predictor

Système compact de prédiction footballistique avec :
- collecte de données via scrapers
- extraction de features
- moteur de prédiction simple
- simulation Monte Carlo
- interface visuelle simple
- modules C++ de base pour l’optimisation future

## Démarrage rapide

```bash
python main.py
```

## Interface visuelle

Le module visuel est disponible dans [football_predictor/visual/upcoming.py](football_predictor/visual/upcoming.py) et peut être lancé via :

```bash
python visual_app.py --headless
```

Cette commande affiche les matchs disponibles, leurs prédictions textuelles et les graphiques générés dans [data/visuals](data/visuals).

## Tests

```bash
pytest -q
```
