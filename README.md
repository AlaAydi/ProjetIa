# Operation Blackout — Console Tactique NOVA

Implémentation complète du challenge **AI Challenge – Operation Blackout** (Partie I théorique & Partie II Missions 1 à 7) avec un **backend 100 % Python pur** (bibliothèque standard `http.server` + `matplotlib` pour `display_city()`) et un **frontend React + Vite**.

## Structure du projet

- `backend/neocity/` : moteur IA en Python pur (`city.py`, `search.py`, `energy.py`, `events.py`, `utility.py`, `simulation.py`, `graph_exercise.py`, `theory.py`)
- `backend/server.py` : serveur HTTP JSON en Python pur (`ThreadingHTTPServer`) servant également le build React si présent
- `backend/cli_demo.py` : exécution autonome en ligne de commande des Missions 1 à 7
- `backend/tests/test_missions.py` : suite de tests unitaires `pytest`
- `frontend/` : console interactive React (Simulateur 10×10 pas à pas, Search Battle, Priorisation $U(v)$, Graphe interactif Exercice 4 & Rapport)
- `RAPPORT_OPERATION_BLACKOUT.md` : rapport détaillé expliquant chaque partie du challenge

## Démarrage rapide

```powershell
# Terminal 1 : Backend Python pur (http://127.0.0.1:8000)
backend\.venv\Scripts\python.exe backend\server.py

# Terminal 2 : Frontend React (http://127.0.0.1:5173)
Set-Location frontend; npm.cmd run dev
```
