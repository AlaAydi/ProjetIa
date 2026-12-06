"""Partie I - Exercice 4 : Solveur exact du graphe pondéré S -> G selon les règles du sujet."""

from __future__ import annotations

import heapq
from collections import deque
from typing import Any, Dict, List, Optional, Tuple


GRAPH: Dict[str, List[Tuple[str, int]]] = {
    "S": [("A", 2), ("B", 4)],
    "A": [("C", 3), ("D", 5), ("S", 2)],
    "B": [("D", 1), ("E", 3), ("S", 4)],
    "C": [("A", 3), ("G", 7)],
    "D": [("A", 5), ("B", 1), ("G", 4)],
    "E": [("B", 3), ("G", 2)],
    "G": [("C", 7), ("D", 4), ("E", 2)],
}

HEURISTIC: Dict[str, int] = {
    "S": 7,
    "A": 6,
    "B": 4,
    "C": 5,
    "D": 3,
    "E": 2,
    "G": 0,
}

NODE_POSITIONS: Dict[str, Tuple[int, int]] = {
    "S": (70, 140),
    "A": (210, 50),
    "B": (210, 230),
    "C": (350, 50),
    "D": (350, 140),
    "E": (350, 230),
    "G": (490, 140),
}


def _reconstruct(parent: Dict[str, Optional[str]], goal: str) -> List[str]:
    path: List[str] = []
    cur: Optional[str] = goal
    while cur is not None:
        path.append(cur)
        cur = parent.get(cur)
    path.reverse()
    return path


def _path_cost(path: List[str]) -> int:
    cost = 0
    for u, v in zip(path, path[1:]):
        for nbr, w in GRAPH[u]:
            if nbr == v:
                cost += w
                break
    return cost


def solve_graph_algorithm(algorithm: str) -> Dict[str, Any]:
    """Applique BFS, DFS, UCS, Greedy ou A* sur le graphe de l'Exercice 4 avec trace complète."""
    algo = algorithm.upper()
    if algo in ("ASTAR", "A*"):
        algo = "A*"
    elif algo in ("GREEDY", "GBFS"):
        algo = "Greedy"

    steps: List[Dict[str, Any]] = []
    explored_order: List[str] = []
    final_path: List[str] = []

    if algo == "BFS":
        queue = deque(["S"])
        visited = {"S"}
        parent: Dict[str, Optional[str]] = {"S": None}
        step_idx = 0
        while queue:
            cur = queue.popleft()
            explored_order.append(cur)
            if cur == "G":
                final_path = _reconstruct(parent, "G")
                steps.append({
                    "step": step_idx,
                    "removed": cur,
                    "frontier_after": list(queue),
                    "explored": list(explored_order),
                    "note": "Objectif G atteint au retrait de la frontière.",
                })
                break
            added = []
            for nbr, _w in sorted(GRAPH[cur], key=lambda x: x[0]):
                if nbr not in visited:
                    visited.add(nbr)
                    parent[nbr] = cur
                    queue.append(nbr)
                    added.append(nbr)
            steps.append({
                "step": step_idx,
                "removed": cur,
                "added": added,
                "frontier_after": list(queue),
                "explored": list(explored_order),
                "note": f"Successeurs alphabétiques ajoutés : {added}" if added else "Aucun nouveau successeur.",
            })
            step_idx += 1

    elif algo == "DFS":
        stack: List[str] = ["S"]
        closed = set()
        parent = {"S": None}
        step_idx = 0
        while stack:
            cur = stack.pop()
            if cur in closed:
                continue
            closed.add(cur)
            explored_order.append(cur)
            if cur == "G":
                final_path = _reconstruct(parent, "G")
                steps.append({
                    "step": step_idx,
                    "removed": cur,
                    "frontier_after": list(reversed(stack)),
                    "explored": list(explored_order),
                    "note": "Objectif G atteint au retrait de la pile.",
                })
                break
            nbrs = [n for n, _w in sorted(GRAPH[cur], key=lambda x: x[0]) if n not in closed]
            for nbr in reversed(nbrs):
                parent[nbr] = cur
                stack.append(nbr)
            steps.append({
                "step": step_idx,
                "removed": cur,
                "added": nbrs,
                "frontier_after": list(reversed(stack)),
                "explored": list(explored_order),
                "note": f"Empilage inverse de {nbrs} (sommet à droite/haut).",
            })
            step_idx += 1

    elif algo in ("UCS", "Greedy", "A*"):
        counter = 0
        # frontier_map garde la meilleure entrée active dans la file de priorité
        pq: List[Tuple[int, int, str]] = []
        g_best: Dict[str, int] = {"S": 0}
        in_frontier: Dict[str, Tuple[int, int]] = {}  # node -> (prio, seq)
        parent = {"S": None}
        closed = set()

        def prio_fn(node: str, g_val: int) -> int:
            if algo == "UCS":
                return g_val
            if algo == "Greedy":
                return HEURISTIC[node]
            return g_val + HEURISTIC[node]

        p0 = prio_fn("S", 0)
        heapq.heappush(pq, (p0, counter, "S"))
        in_frontier["S"] = (p0, counter)
        counter += 1
        step_idx = 0

        while pq:
            prio, seq, cur = heapq.heappop(pq)
            if cur in closed or in_frontier.get(cur) != (prio, seq):
                continue
            del in_frontier[cur]
            closed.add(cur)
            explored_order.append(cur)

            if cur == "G":
                final_path = _reconstruct(parent, "G")
                steps.append({
                    "step": step_idx,
                    "removed": f"{cur} ({'g' if algo == 'UCS' else 'h' if algo == 'Greedy' else 'f'}={prio})",
                    "frontier_after": [],
                    "explored": list(explored_order),
                    "note": "Objectif G atteint au retrait de la file de priorité.",
                })
                break

            updates = []
            for nbr, w in sorted(GRAPH[cur], key=lambda x: x[0]):
                if nbr in closed:
                    continue
                new_g = g_best[cur] + w
                new_prio = prio_fn(nbr, new_g)
                if algo == "Greedy":
                    if nbr not in in_frontier:
                        g_best[nbr] = new_g
                        parent[nbr] = cur
                        heapq.heappush(pq, (new_prio, counter, nbr))
                        in_frontier[nbr] = (new_prio, counter)
                        counter += 1
                        updates.append(f"{nbr}(h={new_prio})")
                else:
                    if nbr not in g_best or new_g < g_best[nbr]:
                        action = "maj" if nbr in g_best else "ajout"
                        g_best[nbr] = new_g
                        parent[nbr] = cur
                        heapq.heappush(pq, (new_prio, counter, nbr))
                        in_frontier[nbr] = (new_prio, counter)
                        counter += 1
                        updates.append(f"{nbr}({'g' if algo == 'UCS' else 'f'}={new_prio}, {action})")

            active_sorted = sorted(
                [(p_val, seq_val, n) for n, (p_val, seq_val) in in_frontier.items()],
                key=lambda x: (x[0], x[1]),
            )
            label_key = "g" if algo == "UCS" else "h" if algo == "Greedy" else "f"
            frontier_labels = [f"{n}({label_key}={p_val})" for p_val, _s, n in active_sorted]

            steps.append({
                "step": step_idx,
                "removed": f"{cur} ({label_key}={prio})",
                "added": updates,
                "frontier_after": frontier_labels,
                "explored": list(explored_order),
                "note": ", ".join(updates) if updates else "Aucune amélioration sur la frontière.",
            })
            step_idx += 1
    else:
        raise ValueError(f"Algorithme inconnu : {algorithm}")

    cost = _path_cost(final_path)
    return {
        "algorithm": algo,
        "explored_order": explored_order,
        "path": final_path,
        "cost": cost,
        "steps": steps,
    }


def check_heuristic_properties() -> Dict[str, Any]:
    """Vérifie mathématiquement l'admissibilité et la cohérence de h(n) sur le graphe."""
    # Plus court chemin réel h*(n) vers G via Dijkstra inversé depuis G
    dist_to_g: Dict[str, int] = {"G": 0}
    pq = [(0, "G")]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist_to_g[u]:
            continue
        for v, w in GRAPH[u]:
            if v not in dist_to_g or d + w < dist_to_g[v]:
                dist_to_g[v] = d + w
                heapq.heappush(pq, (d + w, v))

    admissibility_checks = []
    admissible = True
    for n in ["S", "A", "B", "C", "D", "E", "G"]:
        ok = HEURISTIC[n] <= dist_to_g[n]
        if not ok:
            admissible = False
        admissibility_checks.append({
            "node": n,
            "h": HEURISTIC[n],
            "h_star": dist_to_g[n],
            "ok": ok,
        })

    consistency_checks = []
    consistent = True
    for u in ["S", "A", "B", "C", "D", "E", "G"]:
        for v, w in sorted(GRAPH[u]):
            rhs = w + HEURISTIC[v]
            ok = HEURISTIC[u] <= rhs
            if not ok:
                consistent = False
            consistency_checks.append({
                "edge": f"{u} -> {v}",
                "h_u": HEURISTIC[u],
                "cost": w,
                "h_v": HEURISTIC[v],
                "rhs": rhs,
                "ok": ok,
            })

    return {
        "admissible": admissible,
        "consistent": consistent,
        "admissibility_checks": admissibility_checks,
        "consistency_checks": consistency_checks,
    }


def get_full_graph_exercise() -> Dict[str, Any]:
    """Retourne le graphe, les heuristiques, les 5 traces et les preuves d'admissibilité/cohérence."""
    algos = ["BFS", "DFS", "UCS", "Greedy", "A*"]
    results = {algo: solve_graph_algorithm(algo) for algo in algos}
    edges = []
    seen = set()
    for u, nbrs in GRAPH.items():
        for v, w in nbrs:
            key = tuple(sorted((u, v)))
            if key not in seen:
                seen.add(key)
                edges.append({"source": u, "target": v, "weight": w})

    return {
        "nodes": [
            {"id": n, "h": HEURISTIC[n], "x": NODE_POSITIONS[n][0], "y": NODE_POSITIONS[n][1]}
            for n in ["S", "A", "B", "C", "D", "E", "G"]
        ],
        "edges": edges,
        "results": results,
        "heuristic_analysis": check_heuristic_properties(),
    }
