"""Mission 4 : Recherche avec contrainte énergétique S = (x, y, E) et stations de recharge."""

from __future__ import annotations

import heapq
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .city import Pos, get_cost, get_energy_cost, get_neighbors, is_goal
from .constants import MAX_ENERGY, RECHARGE
from .search import HEURISTICS, manhattan, run_search


State = Tuple[int, int, int]  # (row, col, energy)


def _is_dominated(pareto_list: List[Tuple[float, int]], g_val: float, energy: int) -> bool:
    """Vérifie si un état (g_val, energy) est dominé par un état déjà atteint sur la même cellule."""
    for prev_g, prev_e in pareto_list:
        if prev_g <= g_val and prev_e >= energy:
            return True
    return False


def _add_pareto(pareto_list: List[Tuple[float, int]], g_val: float, energy: int) -> None:
    """Insère (g_val, energy) et supprime les anciennes entrées strictement dominées."""
    pareto_list[:] = [
        (pg, pe) for (pg, pe) in pareto_list if not (g_val <= pg and energy >= pe)
    ]
    pareto_list.append((g_val, energy))


def run_energy_search(
    env: Dict[str, Any],
    algorithm: str = "A*",
    start: Optional[Pos] = None,
    goal: Optional[Pos] = None,
    initial_energy: int = MAX_ENERGY,
    heuristic_name: str = "manhattan",
    record_frames: bool = True,
) -> Dict[str, Any]:
    """Adapte UCS ou A* avec l'état S = (x, y, E) et recharge automatique sur les stations R."""
    grid = env["grid"]
    uniform_cost = bool(env.get("uniform_cost", False))
    s_pos: Pos = tuple(start if start is not None else env["nova"])  # type: ignore[assignment]
    if goal is not None:
        g_pos: Pos = tuple(goal)  # type: ignore[assignment]
    else:
        g_pos = tuple(env["victims"][0]["pos"])  # type: ignore[assignment]

    algo = algorithm.upper()
    if algo in ("ASTAR", "A*"):
        algo = "A*"
    if algo not in ("UCS", "A*"):
        raise ValueError("Mission 4 supporte uniquement UCS et A* avec contrainte énergétique.")

    h_fn = HEURISTICS.get(heuristic_name.lower(), manhattan)
    used_heuristic = heuristic_name.lower() if algo == "A*" else None

    start_state: State = (s_pos[0], s_pos[1], int(initial_energy))
    t0 = time.perf_counter()

    counter = 0
    pq: List[Tuple[float, int, float, State]] = []
    h0 = 0.0 if algo == "UCS" else h_fn(s_pos, g_pos)
    heapq.heappush(pq, (h0, counter, 0.0, start_state))
    counter += 1

    parent: Dict[State, Optional[State]] = {start_state: None}
    pareto: Dict[Pos, List[Tuple[float, int]]] = {}
    explored_states: List[State] = []
    explored_cells: List[Pos] = []
    frames: List[Dict[str, Any]] = []

    found_state: Optional[State] = None

    while pq:
        _f, _cnt, g_val, cur = heapq.heappop(pq)
        r, c, energy = cur
        pos = (r, c)

        cell_pareto = pareto.setdefault(pos, [])
        if _is_dominated(cell_pareto, g_val, energy):
            continue
        _add_pareto(cell_pareto, g_val, energy)

        explored_states.append(cur)
        if pos not in explored_cells:
            explored_cells.append(pos)

        if record_frames:
            frames.append({
                "current": [r, c],
                "energy": energy,
                "frontier": [[item[3][0], item[3][1]] for item in pq[:30]],
                "explored": [list(p) for p in explored_cells],
            })

        if is_goal(pos, g_pos):
            found_state = cur
            break

        for nr, nc in get_neighbors(grid, pos):
            e_cost = get_energy_cost(grid, (nr, nc))
            if e_cost > energy:
                # Déplacement interdit : énergie disponible insuffisante
                continue
            next_e = energy - e_cost
            if grid[nr][nc] == RECHARGE:
                next_e = MAX_ENERGY

            step_cost = get_cost(grid, (nr, nc), uniform=uniform_cost)
            new_g = g_val + step_cost

            nxt_pareto = pareto.get((nr, nc), [])
            if _is_dominated(nxt_pareto, new_g, next_e):
                continue

            nxt_state: State = (nr, nc, next_e)
            if nxt_state not in parent or new_g < g_val:
                parent[nxt_state] = cur

            h_val = 0.0 if algo == "UCS" else h_fn((nr, nc), g_pos)
            heapq.heappush(pq, (new_g + h_val, counter, new_g, nxt_state))
            counter += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    path: List[Pos] = []
    energy_trace: List[Dict[str, Any]] = []
    recharges_used: List[List[int]] = []
    total_cost = 0
    total_energy_spent = 0

    if found_state is not None:
        state_seq: List[State] = []
        cur_s: Optional[State] = found_state
        while cur_s is not None:
            state_seq.append(cur_s)
            cur_s = parent.get(cur_s)
        state_seq.reverse()

        for idx, st in enumerate(state_seq):
            pos = (st[0], st[1])
            path.append(pos)
            recharged_here = idx > 0 and grid[pos[0]][pos[1]] == RECHARGE
            if recharged_here:
                recharges_used.append([pos[0], pos[1]])
            if idx > 0:
                total_cost += get_cost(grid, pos, uniform=uniform_cost)
                total_energy_spent += get_energy_cost(grid, pos)
            energy_trace.append({
                "step": idx,
                "pos": [st[0], st[1]],
                "energy": st[2],
                "recharged": recharged_here,
            })

    return {
        "algorithm": algo,
        "heuristic": used_heuristic,
        "found": found_state is not None,
        "start": list(s_pos),
        "goal": list(g_pos),
        "initial_energy": int(initial_energy),
        "remaining_energy": found_state[2] if found_state is not None else 0,
        "energy_consumed": total_energy_spent if found_state is not None else None,
        "recharges_used": recharges_used,
        "energy_trace": energy_trace,
        "path": [list(p) for p in path],
        "explored_order": [list(p) for p in explored_cells],
        "explored_count": len(explored_states),
        "explored_unique_cells": len(explored_cells),
        "total_cost": total_cost if found_state is not None else None,
        "steps": max(0, len(path) - 1) if found_state is not None else 0,
        "execution_time_ms": round(elapsed_ms, 4),
        "frames": frames if record_frames else [],
        "energy_constrained": True,
    }


def compare_energy_vs_unlimited(
    env: Dict[str, Any],
    goal: Optional[Pos] = None,
    start: Optional[Pos] = None,
    initial_energy: int = MAX_ENERGY,
    heuristic_name: str = "manhattan",
) -> Dict[str, Any]:
    """Compare UCS et A* avec et sans contrainte énergétique."""
    target = tuple(goal if goal is not None else env["victims"][0]["pos"])
    origin = tuple(start if start is not None else env["nova"])

    comparisons = []
    for algo in ("UCS", "A*"):
        unlimited = run_search(
            env,
            algorithm=algo,
            start=origin,  # type: ignore[arg-type]
            goal=target,   # type: ignore[arg-type]
            heuristic_name=heuristic_name,
            record_frames=False,
        )
        constrained = run_energy_search(
            env,
            algorithm=algo,
            start=origin,  # type: ignore[arg-type]
            goal=target,   # type: ignore[arg-type]
            initial_energy=initial_energy,
            heuristic_name=heuristic_name,
            record_frames=False,
        )
        comparisons.append({
            "algorithm": algo,
            "unlimited": unlimited,
            "energy_constrained": constrained,
        })

    return {
        "start": list(origin),
        "goal": list(target),
        "initial_energy": initial_energy,
        "comparisons": comparisons,
    }
