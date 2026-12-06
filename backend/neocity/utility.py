"""Mission 6 : Fonction d'utilité U(v) = f(P_v, C_v, E_v) et sélection des victimes."""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Tuple

from .city import Pos
from .constants import MAX_ENERGY, PRIORITY_WEIGHTS
from .energy import run_energy_search
from .search import manhattan


def compute_utility(
    priority_label: str,
    travel_cost: float,
    available_energy: int,
    energy_required: Optional[float] = None,
    alpha: float = 0.25,
    beta: float = 10.0,
) -> Dict[str, Any]:
    """Calcule l'utilité U(v) = f(P_v, C_v, E_v).

    Formule :
      U(v) = (100 * P_v^2) / (1 + alpha * C_v) + beta * (E_restant / 100)
    Si le trajet est infaisable (énergie insuffisante même via stations), U(v) = -1e9.
    """
    p_val = PRIORITY_WEIGHTS.get(priority_label, 1)
    est_energy = float(energy_required) if energy_required is not None else float(travel_cost * 2)
    feasible = available_energy >= est_energy or energy_required is not None

    if energy_required is not None and energy_required < 0:
        feasible = False

    if not feasible:
        return {
            "priority_weight": p_val,
            "cost": round(float(travel_cost), 2),
            "energy_required": round(est_energy, 2),
            "energy_remaining": 0.0,
            "feasible": False,
            "utility": -1e9,
        }

    e_rem = max(0.0, float(available_energy) - est_energy)
    urgency_term = (100.0 * (p_val ** 2)) / (1.0 + alpha * float(travel_cost))
    energy_term = beta * (e_rem / float(MAX_ENERGY))
    utility_score = urgency_term + energy_term

    return {
        "priority_weight": p_val,
        "cost": round(float(travel_cost), 2),
        "energy_required": round(est_energy, 2),
        "energy_remaining": round(e_rem, 2),
        "feasible": True,
        "urgency_term": round(urgency_term, 2),
        "energy_term": round(energy_term, 2),
        "utility": round(utility_score, 2),
    }


def evaluate_pdf_victims(
    available_energy: int = MAX_ENERGY,
    alpha: float = 0.25,
    beta: float = 10.0,
) -> Dict[str, Any]:
    """Évalue les 3 victimes du tableau Mission 6 (V1 Faible 3, V2 Critique 7, V3 Moyenne 5)."""
    pdf_victims = [
        {"id": "V1", "priority": "Faible", "distance": 3},
        {"id": "V2", "priority": "Critique", "distance": 7},
        {"id": "V3", "priority": "Moyenne", "distance": 5},
    ]

    evaluated = []
    for v in pdf_victims:
        req_energy = v["distance"] * 2
        if available_energy < req_energy:
            u_info = compute_utility(
                v["priority"],
                v["distance"],
                available_energy,
                energy_required=-1,
                alpha=alpha,
                beta=beta,
            )
            u_info["energy_required"] = req_energy
        else:
            u_info = compute_utility(
                v["priority"],
                v["distance"],
                available_energy,
                energy_required=req_energy,
                alpha=alpha,
                beta=beta,
            )
        evaluated.append({**v, **u_info})

    by_utility = sorted(evaluated, key=lambda x: x["utility"], reverse=True)
    by_nearest = sorted(evaluated, key=lambda x: x["distance"])

    return {
        "available_energy": available_energy,
        "formula": "U(v) = (100 * P_v^2) / (1 + alpha * C_v) + beta * (E_restant / 100)",
        "parameters": {"alpha": alpha, "beta": beta},
        "victims": evaluated,
        "utility_order": [v["id"] for v in by_utility],
        "nearest_order": [v["id"] for v in by_nearest],
        "utility_selected": by_utility[0]["id"],
        "nearest_selected": by_nearest[0]["id"],
    }


def _simulate_rescue_sequence(
    env: Dict[str, Any],
    strategy: str,
    initial_energy: int = MAX_ENERGY,
    alpha: float = 0.25,
    beta: float = 10.0,
) -> Dict[str, Any]:
    """Simule l'ordre complet de sauvetage des victimes + retour hôpital selon une stratégie."""
    sim_env = copy.deepcopy(env)
    cur_pos: Pos = tuple(sim_env["nova"])  # type: ignore[assignment]
    energy = int(initial_energy)
    remaining = [v for v in sim_env["victims"] if not v.get("rescued", False)]

    total_cost = 0
    total_steps = 0
    weighted_response = 0
    order: List[Dict[str, Any]] = []

    while remaining:
        candidates = []
        for v in remaining:
            v_pos: Pos = tuple(v["pos"])  # type: ignore[arg-type]
            plan = run_energy_search(
                sim_env,
                algorithm="A*",
                start=cur_pos,
                goal=v_pos,
                initial_energy=energy,
                heuristic_name="manhattan",
                record_frames=False,
            )
            if plan["found"]:
                c_v = float(plan["total_cost"])
                e_req = float(energy - plan["remaining_energy"]) if not plan["recharges_used"] else float(plan["energy_consumed"])
                u_info = compute_utility(
                    v["priority"],
                    c_v,
                    energy,
                    energy_required=max(0.0, float(energy - plan["remaining_energy"])),
                    alpha=alpha,
                    beta=beta,
                )
                # Si une recharge a été nécessaire mais faisable, le trajet est réalisable
                if not u_info["feasible"] and plan["found"]:
                    u_info["feasible"] = True
                    u_info["utility"] = round(
                        (100.0 * (PRIORITY_WEIGHTS[v["priority"]] ** 2)) / (1.0 + alpha * c_v)
                        + beta * (plan["remaining_energy"] / float(MAX_ENERGY)),
                        2,
                    )
            else:
                c_v = manhattan(cur_pos, v_pos)
                u_info = compute_utility(
                    v["priority"],
                    c_v,
                    energy,
                    energy_required=-1,
                    alpha=alpha,
                    beta=beta,
                )

            candidates.append({
                "victim": v,
                "plan": plan,
                "cost": c_v,
                "manhattan": manhattan(cur_pos, v_pos),
                "utility_info": u_info,
            })

        reachable = [c for c in candidates if c["plan"]["found"]]
        if not reachable:
            break

        if strategy == "utility":
            chosen = max(reachable, key=lambda c: c["utility_info"]["utility"])
        else:
            chosen = min(reachable, key=lambda c: (c["cost"], c["manhattan"]))

        p = chosen["plan"]
        total_cost += int(p["total_cost"])
        total_steps += int(p["steps"])
        energy = int(p["remaining_energy"])
        cur_pos = tuple(chosen["victim"]["pos"])  # type: ignore[assignment]
        sim_env["nova"] = list(cur_pos)
        p_weight = PRIORITY_WEIGHTS.get(chosen["victim"]["priority"], 1)
        weighted_response += p_weight * total_cost

        order.append({
            "victim_id": chosen["victim"]["id"],
            "priority": chosen["victim"]["priority"],
            "step_cost": p["total_cost"],
            "cumulative_cost": total_cost,
            "utility": chosen["utility_info"]["utility"],
            "remaining_energy": energy,
            "recharges_used": p["recharges_used"],
            "path": p["path"],
        })
        remaining = [v for v in remaining if v["id"] != chosen["victim"]["id"]]

    # Retour à l'hôpital après sauvetage
    hosp_pos: Pos = tuple(sim_env["hospital"])  # type: ignore[assignment]
    hosp_plan = run_energy_search(
        sim_env,
        algorithm="A*",
        start=cur_pos,
        goal=hosp_pos,
        initial_energy=energy,
        heuristic_name="manhattan",
        record_frames=False,
    )

    return {
        "strategy": strategy,
        "rescued_count": len(order),
        "rescue_order": order,
        "total_rescue_cost": total_cost,
        "total_steps": total_steps,
        "weighted_priority_delay": weighted_response,
        "hospital_return_feasible": hosp_plan["found"],
        "hospital_return_cost": hosp_plan["total_cost"],
        "final_energy": hosp_plan["remaining_energy"] if hosp_plan["found"] else energy,
    }


def compare_victim_strategies(
    env: Dict[str, Any],
    available_energy: int = MAX_ENERGY,
    alpha: float = 0.25,
    beta: float = 10.0,
) -> Dict[str, Any]:
    """Compare la fonction d'utilité U(v) vs stratégie du plus proche sur la carte NeoCity."""
    pdf_eval = evaluate_pdf_victims(available_energy=available_energy, alpha=alpha, beta=beta)
    utility_sim = _simulate_rescue_sequence(env, "utility", initial_energy=available_energy, alpha=alpha, beta=beta)
    nearest_sim = _simulate_rescue_sequence(env, "nearest", initial_energy=available_energy, alpha=alpha, beta=beta)

    return {
        "pdf_scenario": pdf_eval,
        "city_simulation": {
            "utility": utility_sim,
            "nearest": nearest_sim,
        },
    }
