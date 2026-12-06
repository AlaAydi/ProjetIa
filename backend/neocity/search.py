"""Mission 3 : Algorithmes de recherche (BFS, DFS, UCS, Greedy Best-First, A*) avec traces."""

from __future__ import annotations

import heapq
import math
import time
from collections import deque
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .city import Pos, get_cost, get_energy_cost, get_neighbors, is_goal
from .constants import DIRECTIONS


def manhattan(a: Pos, b: Pos) -> float:
    """Distance de Manhattan : |x_a - x_b| + |y_a - y_b|."""
    return float(abs(a[0] - b[0]) + abs(a[1] - b[1]))


def euclidean(a: Pos, b: Pos) -> float:
    """Distance euclidienne : sqrt((x_a - x_b)^2 + (y_a - y_b)^2)."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


HEURISTICS: Dict[str, Callable[[Pos, Pos], float]] = {
    "manhattan": manhattan,
    "euclidean": euclidean,
}


def _reconstruct_path(parent: Dict[Pos, Optional[Pos]], goal: Pos) -> List[Pos]:
    path: List[Pos] = []
    cur: Optional[Pos] = goal
    while cur is not None:
        path.append(cur)
        cur = parent.get(cur)
    path.reverse()
    return path


def _compute_path_metrics(
    grid: Sequence[Sequence[str]],
    path: Sequence[Pos],
    uniform_cost: bool = False,
) -> Tuple[int, int]:
    total_cost = 0
    total_energy = 0
    for pos in path[1:]:
        total_cost += get_cost(grid, pos, uniform=uniform_cost)
        total_energy += get_energy_cost(grid, pos)
    return total_cost, total_energy


def run_search(
    env: Dict[str, Any],
    algorithm: str,
    start: Optional[Pos] = None,
    goal: Optional[Pos] = None,
    heuristic_name: str = "manhattan",
    record_frames: bool = True,
) -> Dict[str, Any]:
    """Exécute un algorithme de recherche sur la grille NeoCity (énergie illimitée)."""
    grid = env["grid"]
    uniform_cost = bool(env.get("uniform_cost", False))
    s: Pos = tuple(start if start is not None else env["nova"])  # type: ignore[assignment]
    if goal is not None:
        g: Pos = tuple(goal)  # type: ignore[assignment]
    else:
        g = tuple(env["victims"][0]["pos"])  # type: ignore[assignment]

    algo = algorithm.upper()
    if algo in ("ASTAR", "A*"):
        algo = "A*"
    elif algo in ("GREEDY", "GBFS"):
        algo = "Greedy"

    h_fn = HEURISTICS.get(heuristic_name.lower(), manhattan)
    used_heuristic = heuristic_name.lower() if algo in ("Greedy", "A*") else None

    t0 = time.perf_counter()
    explored_order: List[Pos] = []
    frames: List[Dict[str, Any]] = []
    found_path: List[Pos] = []
    found = False

    if algo == "BFS":
        queue = deque([s])
        visited = {s}
        parent: Dict[Pos, Optional[Pos]] = {s: None}
        while queue:
            cur = queue.popleft()
            explored_order.append(cur)
            if record_frames:
                frames.append({
                    "current": list(cur),
                    "frontier": [list(x) for x in queue],
                    "explored": [list(x) for x in explored_order],
                })
            if is_goal(cur, g):
                found = True
                found_path = _reconstruct_path(parent, cur)
                break
            for nxt in get_neighbors(grid, cur):
                if nxt not in visited:
                    visited.add(nxt)
                    parent[nxt] = cur
                    queue.append(nxt)

    elif algo == "DFS":
        stack: List[Pos] = [s]
        closed = set()
        parent = {s: None}
        while stack:
            cur = stack.pop()
            if cur in closed:
                continue
            closed.add(cur)
            explored_order.append(cur)
            if record_frames:
                frames.append({
                    "current": list(cur),
                    "frontier": [list(x) for x in stack],
                    "explored": [list(x) for x in explored_order],
                })
            if is_goal(cur, g):
                found = True
                found_path = _reconstruct_path(parent, cur)
                break
            # Empiler en ordre inverse pour préserver la priorité Haut, Bas, Gauche, Droite
            neighbors = get_neighbors(grid, cur)
            for nxt in reversed(neighbors):
                if nxt not in closed:
                    if nxt not in parent:
                        parent[nxt] = cur
                    stack.append(nxt)

    elif algo in ("UCS", "Greedy", "A*"):
        counter = 0
        pq: List[Tuple[float, int, Pos]] = []
        g_cost: Dict[Pos, float] = {s: 0.0}
        parent = {s: None}
        closed = set()

        def priority_for(node: Pos, g_val: float) -> float:
            if algo == "UCS":
                return g_val
            if algo == "Greedy":
                return h_fn(node, g)
            return g_val + h_fn(node, g)

        heapq.heappush(pq, (priority_for(s, 0.0), counter, s))
        counter += 1

        while pq:
            _prio, _cnt, cur = heapq.heappop(pq)
            if cur in closed:
                continue
            closed.add(cur)
            explored_order.append(cur)
            if record_frames:
                frontier_nodes = [list(item[2]) for item in pq if item[2] not in closed]
                frames.append({
                    "current": list(cur),
                    "frontier": frontier_nodes,
                    "explored": [list(x) for x in explored_order],
                })
            if is_goal(cur, g):
                found = True
                found_path = _reconstruct_path(parent, cur)
                break

            for nxt in get_neighbors(grid, cur):
                if nxt in closed:
                    continue
                step_cost = get_cost(grid, nxt, uniform=uniform_cost)
                new_g = g_cost[cur] + step_cost
                if algo == "Greedy":
                    if nxt not in parent:
                        g_cost[nxt] = new_g
                        parent[nxt] = cur
                        heapq.heappush(pq, (priority_for(nxt, new_g), counter, nxt))
                        counter += 1
                else:
                    if nxt not in g_cost or new_g < g_cost[nxt]:
                        g_cost[nxt] = new_g
                        parent[nxt] = cur
                        heapq.heappush(pq, (priority_for(nxt, new_g), counter, nxt))
                        counter += 1
    else:
        raise ValueError(f"Algorithme inconnu : {algorithm}")

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    total_cost, total_energy = _compute_path_metrics(grid, found_path, uniform_cost=uniform_cost)

    return {
        "algorithm": algo,
        "heuristic": used_heuristic,
        "found": found,
        "start": list(s),
        "goal": list(g),
        "path": [list(p) for p in found_path],
        "explored_order": [list(p) for p in explored_order],
        "explored_count": len(explored_order),
        "total_cost": total_cost if found else None,
        "energy_consumed": total_energy if found else None,
        "steps": max(0, len(found_path) - 1) if found else 0,
        "execution_time_ms": round(elapsed_ms, 4),
        "frames": frames if record_frames else [],
        "energy_constrained": False,
    }


def run_search_battle(
    env: Dict[str, Any],
    goal: Optional[Pos] = None,
    start: Optional[Pos] = None,
) -> Dict[str, Any]:
    """Mission 3 : Compare BFS, DFS, UCS, Greedy et A* (Manhattan & Euclidienne)."""
    target = tuple(goal if goal is not None else env["victims"][0]["pos"])
    origin = tuple(start if start is not None else env["nova"])

    configs = [
        ("BFS", "manhattan"),
        ("DFS", "manhattan"),
        ("UCS", "manhattan"),
        ("Greedy", "manhattan"),
        ("Greedy", "euclidean"),
        ("A*", "manhattan"),
        ("A*", "euclidean"),
    ]
    results = []
    for algo, heur in configs:
        res = run_search(
            env,
            algorithm=algo,
            start=origin,  # type: ignore[arg-type]
            goal=target,   # type: ignore[arg-type]
            heuristic_name=heur,
            record_frames=False,
        )
        results.append(res)

    return {
        "start": list(origin),
        "goal": list(target),
        "seed": env.get("seed"),
        "mode": env.get("mode"),
        "results": results,
    }
