"""Mission 5 : Générateur d'événements imprévus et replanification dynamique de NOVA."""

from __future__ import annotations

import copy
import random
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .city import Pos, get_energy_cost, is_valid
from .constants import DANGER, DAMAGED, FLOOD, MAX_ENERGY, NORMAL, OBSTACLE
from .energy import run_energy_search
from .search import run_search


EVENT_TYPES = ("effondrement", "inondation", "panne_energetique", "nouvelle_victime")


def _protected_positions(env: Dict[str, Any]) -> set[Pos]:
    protected: set[Pos] = {
        tuple(env["nova"]),      # type: ignore[arg-type]
        tuple(env["hospital"]),  # type: ignore[arg-type]
    }
    for s in env.get("stations", []):
        protected.add(tuple(s))  # type: ignore[arg-type]
    for v in env.get("victims", []):
        protected.add(tuple(v["pos"]))  # type: ignore[arg-type]
    return protected


def apply_event(
    env: Dict[str, Any],
    event_type: Optional[str] = None,
    current_energy: int = MAX_ENERGY,
    seed: Optional[int] = None,
    target_pos: Optional[Pos] = None,
) -> Dict[str, Any]:
    """Applique un événement imprévu sur NeoCity et retourne les détails de l'impact."""
    rng = random.Random(seed) if seed is not None else random.Random()
    grid = env["grid"]
    size = len(grid)
    protected = _protected_positions(env)

    chosen_type = event_type if event_type in EVENT_TYPES else rng.choice(EVENT_TYPES)
    new_energy = int(current_energy)
    affected_cells: List[List[int]] = []
    description = ""

    if chosen_type == "effondrement":
        candidates = [
            (r, c)
            for r in range(size)
            for c in range(size)
            if grid[r][c] != OBSTACLE and (r, c) not in protected
        ]
        if target_pos is not None and tuple(target_pos) not in protected and is_valid(grid, target_pos):
            cell = tuple(target_pos)
        elif candidates:
            cell = rng.choice(candidates)
        else:
            cell = None

        if cell is not None:
            grid[cell[0]][cell[1]] = OBSTACLE
            affected_cells.append([cell[0], cell[1]])
            description = f"Effondrement sur ({cell[0]}, {cell[1]}) : route devenue inaccessible."
        else:
            description = "Effondrement signalé mais aucune route candidate disponible."

    elif chosen_type == "inondation":
        candidates = [
            (r, c)
            for r in range(size)
            for c in range(size)
            if grid[r][c] in (NORMAL, DAMAGED, DANGER) and (r, c) not in protected
        ]
        if target_pos is not None and tuple(target_pos) not in protected and is_valid(grid, target_pos):
            chosen_cells = [tuple(target_pos)]
        else:
            k = min(3, len(candidates))
            chosen_cells = rng.sample(candidates, k) if k > 0 else []

        for r, c in chosen_cells:
            grid[r][c] = FLOOD
            affected_cells.append([r, c])
        description = (
            f"Inondation sur {len(affected_cells)} cellule(s) : coût porté à 10 et énergie à 15."
            if affected_cells
            else "Alerte inondation sans nouvelle cellule affectée."
        )

    elif chosen_type == "panne_energetique":
        before = new_energy
        new_energy = max(0, new_energy - 20)
        description = f"Panne énergétique : NOVA perd 20 unités d'énergie ({before} -> {new_energy})."

    elif chosen_type == "nouvelle_victime":
        candidates = [
            (r, c)
            for r in range(size)
            for c in range(size)
            if grid[r][c] == NORMAL and (r, c) not in protected
        ]
        if target_pos is not None and tuple(target_pos) not in protected and is_valid(grid, target_pos):
            v_pos = tuple(target_pos)
            grid[v_pos[0]][v_pos[1]] = NORMAL
        elif candidates:
            v_pos = rng.choice(candidates)
        else:
            v_pos = None

        if v_pos is not None:
            next_idx = len(env["victims"]) + 1
            prio = rng.choice(["Critique", "Moyenne", "Faible"])
            new_victim = {
                "id": f"V{next_idx}",
                "pos": [v_pos[0], v_pos[1]],
                "priority": prio,
                "rescued": False,
            }
            env["victims"].append(new_victim)
            affected_cells.append([v_pos[0], v_pos[1]])
            description = f"Nouvelle victime {new_victim['id']} ({prio}) détectée en ({v_pos[0]}, {v_pos[1]})."
        else:
            description = "Signal de nouvelle victime hors zone accessible."

    return {
        "event_type": chosen_type,
        "description": description,
        "affected_cells": affected_cells,
        "energy_before": int(current_energy),
        "energy_after": new_energy,
    }


def check_plan_validity(
    env: Dict[str, Any],
    remaining_path: Sequence[Sequence[int]],
    current_energy: int,
    energy_constrained: bool = True,
) -> Tuple[bool, str]:
    """Vérifie si le plan restant reste valide et réalisable énergétiquement."""
    if not remaining_path:
        return False, "Aucun chemin actif."

    grid = env["grid"]
    e = int(current_energy)
    for idx, cell in enumerate(remaining_path):
        r, c = int(cell[0]), int(cell[1])
        if not is_valid(grid, (r, c)):
            return False, f"Obstacle détecté sur la cellule ({r}, {c}) du plan."
        if idx > 0 and energy_constrained:
            e_cost = get_energy_cost(grid, (r, c))
            if e < e_cost:
                return False, f"Énergie insuffisante ({e} < {e_cost}) pour franchir ({r}, {c})."
            e -= e_cost
            if grid[r][c] == "R":
                e = MAX_ENERGY
    return True, "Plan toujours valide."


def handle_unexpected_event(
    env: Dict[str, Any],
    remaining_path: Sequence[Sequence[int]],
    goal: Sequence[int],
    current_energy: int = MAX_ENERGY,
    event_type: Optional[str] = None,
    algorithm: str = "A*",
    heuristic: str = "manhattan",
    energy_constrained: bool = True,
    seed: Optional[int] = None,
    target_pos: Optional[Pos] = None,
) -> Dict[str, Any]:
    """Applique un événement imprévu, vérifie le plan, replanifie si nécessaire et journalise."""
    updated_env = copy.deepcopy(env)
    event_info = apply_event(
        updated_env,
        event_type=event_type,
        current_energy=current_energy,
        seed=seed,
        target_pos=target_pos,
    )
    new_energy = event_info["energy_after"]
    cur_pos: Pos = tuple(updated_env["nova"])  # type: ignore[assignment]
    target: Pos = tuple(goal)  # type: ignore[assignment]

    valid, reason = check_plan_validity(
        updated_env,
        remaining_path,
        new_energy,
        energy_constrained=energy_constrained,
    )

    # Si une inondation a augmenté le coût du chemin ou nouvelle victime critique, on vérifie/replanifie
    needs_replan = (not valid) or event_info["event_type"] in ("inondation", "panne_energetique")

    if needs_replan:
        if energy_constrained:
            algo_to_use = algorithm if algorithm.upper() in ("UCS", "A*") else "A*"
            replan = run_energy_search(
                updated_env,
                algorithm=algo_to_use,
                start=cur_pos,
                goal=target,
                initial_energy=new_energy,
                heuristic_name=heuristic,
                record_frames=True,
            )
        else:
            replan = run_search(
                updated_env,
                algorithm=algorithm,
                start=cur_pos,
                goal=target,
                heuristic_name=heuristic,
                record_frames=True,
            )

        decision = {
            "event": event_info,
            "plan_valid_before_replan": valid,
            "reason": reason,
            "replanned": True,
            "feasible": replan["found"],
            "action": (
                f"Itinéraire recalculé depuis {list(cur_pos)} ({replan['steps']} étapes, coût {replan['total_cost']})."
                if replan["found"]
                else f"ALERTE : Aucun trajet réalisable vers {list(target)} depuis {list(cur_pos)} !"
            ),
        }
    else:
        replan = {
            "algorithm": algorithm,
            "heuristic": heuristic,
            "found": True,
            "start": list(cur_pos),
            "goal": list(target),
            "path": [list(p) for p in remaining_path],
            "explored_order": [],
            "explored_count": 0,
            "total_cost": None,
            "steps": max(0, len(remaining_path) - 1),
            "execution_time_ms": 0.0,
            "frames": [],
            "energy_constrained": energy_constrained,
        }
        decision = {
            "event": event_info,
            "plan_valid_before_replan": True,
            "reason": reason,
            "replanned": False,
            "feasible": True,
            "action": "Le plan courant reste valide, poursuite de la trajectoire.",
        }

    return {
        "env": updated_env,
        "energy": new_energy,
        "search_result": replan,
        "decision": decision,
    }
