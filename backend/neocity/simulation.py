"""Mission 7 : Simulation finale multi-scénarios (Training, Dangerous City, Energy Crisis, Blackout)."""

from __future__ import annotations

import copy
import time
from typing import Any, Dict, List, Optional

from .city import Pos, generate_city
from .constants import MAX_ENERGY
from .energy import run_energy_search
from .events import handle_unexpected_event
from .search import run_search
from .utility import compare_victim_strategies


SCENARIO_MODES = [
    {
        "id": "training",
        "name": "Training Mode",
        "conditions": "Coûts uniformes (1) et peu d'obstacles (8)",
        "energy_limit": False,
        "dynamic_events": False,
    },
    {
        "id": "dangerous_city",
        "name": "Dangerous City",
        "conditions": "Obstacles (16) et coûts variables (., 3, !, ~)",
        "energy_limit": False,
        "dynamic_events": False,
    },
    {
        "id": "energy_crisis",
        "name": "Energy Crisis",
        "conditions": "Batterie limitée (100) et stations de recharge (R)",
        "energy_limit": True,
        "dynamic_events": False,
    },
    {
        "id": "blackout",
        "name": "Blackout Mode",
        "conditions": "Événements dynamiques et objectifs multiples priorisés",
        "energy_limit": True,
        "dynamic_events": True,
    },
]


def _simulate_algo_on_scenario(
    env: Dict[str, Any],
    algorithm: str,
    mode_cfg: Dict[str, Any],
) -> Dict[str, Any]:
    """Exécute un algorithme sur les objectifs d'un scénario donné et collecte les métriques."""
    sim_env = copy.deepcopy(env)
    cur_pos: Pos = tuple(sim_env["nova"])  # type: ignore[assignment]
    energy = MAX_ENERGY
    energy_limit = mode_cfg["energy_limit"]
    dynamic = mode_cfg["dynamic_events"]

    # Ordre des objectifs : victimes (triées par priorité en Blackout Mode, sinon V1..V3) + hôpital
    victims = list(sim_env["victims"])
    if dynamic:
        prio_rank = {"Critique": 0, "Moyenne": 1, "Faible": 2}
        victims.sort(key=lambda v: prio_rank.get(v["priority"], 3))

    targets: List[Pos] = [tuple(v["pos"]) for v in victims] + [tuple(sim_env["hospital"])]  # type: ignore[misc]

    total_cost = 0
    total_explored = 0
    total_time_ms = 0.0
    total_energy_spent = 0
    objectives_reached = 0
    recharges = 0
    applicable = True
    note = "Applicable"

    if energy_limit and algorithm not in ("UCS", "A*"):
        applicable = False
        note = "Non adapté sans adaptation énergétique (exécuté en référence illimitée)"

    t0 = time.perf_counter()
    for idx, tgt in enumerate(targets):
        if energy_limit and algorithm in ("UCS", "A*"):
            res = run_energy_search(
                sim_env,
                algorithm=algorithm,
                start=cur_pos,
                goal=tgt,
                initial_energy=energy,
                heuristic_name="manhattan",
                record_frames=False,
            )
            if dynamic and idx == 1 and res["found"] and len(res["path"]) > 2:
                # Injecter un événement imprévu (ex: inondation ou panne) en Blackout Mode
                ev_type = "inondation" if algorithm == "A*" else "panne_energetique"
                mid = res["path"][1]
                sim_env["nova"] = list(mid)
                cur_pos = tuple(mid)  # type: ignore[assignment]
                ev_res = handle_unexpected_event(
                    sim_env,
                    remaining_path=res["path"][1:],
                    goal=tgt,
                    current_energy=max(0, energy - 2),
                    event_type=ev_type,
                    algorithm=algorithm,
                    heuristic="manhattan",
                    energy_constrained=True,
                    seed=int(sim_env["seed"]) + idx,
                )
                sim_env = ev_res["env"]
                res = ev_res["search_result"]
                energy = ev_res["energy"]
        else:
            res = run_search(
                sim_env,
                algorithm=algorithm,
                start=cur_pos,
                goal=tgt,
                heuristic_name="manhattan",
                record_frames=False,
            )

        total_explored += int(res["explored_count"])
        total_time_ms += float(res["execution_time_ms"])

        if not res["found"]:
            note = "Échec d'atteinte sur au moins un objectif"
            break

        objectives_reached += 1
        total_cost += int(res["total_cost"] or 0)
        total_energy_spent += int(res["energy_consumed"] or 0)
        if energy_limit and algorithm in ("UCS", "A*"):
            energy = int(res["remaining_energy"])
            recharges += len(res.get("recharges_used", []))
        cur_pos = tgt
        sim_env["nova"] = list(cur_pos)

    elapsed = round((time.perf_counter() - t0) * 1000.0, 3)

    return {
        "algorithm": algorithm,
        "applicable": applicable,
        "note": note,
        "cost": total_cost,
        "explored_states": total_explored,
        "time_ms": round(max(total_time_ms, elapsed), 3),
        "energy_consumed": total_energy_spent,
        "remaining_energy": energy if (energy_limit and algorithm in ("UCS", "A*")) else None,
        "recharges": recharges,
        "objectives_reached": objectives_reached,
        "objectives_total": len(targets),
    }


def run_final_simulation(seed: int = 12345) -> Dict[str, Any]:
    """Mission 7 : Génère les résultats complets des 4 modes et la comparaison UCS vs A* énergétique."""
    algos = ["BFS", "DFS", "UCS", "Greedy", "A*"]
    scenarios_out = []

    for mode_cfg in SCENARIO_MODES:
        env = generate_city(seed=seed, mode=mode_cfg["id"])
        rows = [_simulate_algo_on_scenario(env, algo, mode_cfg) for algo in algos]
        scenarios_out.append({
            "mode": mode_cfg["id"],
            "name": mode_cfg["name"],
            "conditions": mode_cfg["conditions"],
            "energy_limit": mode_cfg["energy_limit"],
            "dynamic_events": mode_cfg["dynamic_events"],
            "results": rows,
        })

    # Comparaison spécifique UCS vs A* sous contrainte énergétique (Energy Crisis)
    energy_env = generate_city(seed=seed, mode="energy_crisis")
    energy_ucs = _simulate_algo_on_scenario(energy_env, "UCS", SCENARIO_MODES[2])
    energy_astar = _simulate_algo_on_scenario(energy_env, "A*", SCENARIO_MODES[2])

    # Comparaison Mission 6 sur cette carte
    utility_cmp = compare_victim_strategies(energy_env, available_energy=MAX_ENERGY)

    return {
        "seed": int(seed),
        "scenarios": scenarios_out,
        "energy_comparison": {
            "UCS": energy_ucs,
            "A*": energy_astar,
        },
        "utility_summary": {
            "utility_cost": utility_cmp["city_simulation"]["utility"]["total_rescue_cost"],
            "nearest_cost": utility_cmp["city_simulation"]["nearest"]["total_rescue_cost"],
            "utility_weighted_delay": utility_cmp["city_simulation"]["utility"]["weighted_priority_delay"],
            "nearest_weighted_delay": utility_cmp["city_simulation"]["nearest"]["weighted_priority_delay"],
        },
    }
