"""Missions 1 & 2 : Génération de NeoCity, perception, validation, coûts et affichage Matplotlib."""

from __future__ import annotations

import io
import random
from collections import deque
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .constants import (
    DAMAGED,
    DANGER,
    DIRECTIONS,
    FLOOD,
    GRID_SIZE,
    MAX_ENERGY,
    NORMAL,
    OBSTACLE,
    RECHARGE,
    TERRAIN_INFO,
)

Pos = Tuple[int, int]


def is_valid(grid: Sequence[Sequence[str]], pos: Pos) -> bool:
    """Vérifie la validité d'une position (dans les limites et sans obstacle)."""
    r, c = pos
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0
    return 0 <= r < rows and 0 <= c < cols and grid[r][c] != OBSTACLE


def get_neighbors(grid: Sequence[Sequence[str]], pos: Pos) -> List[Pos]:
    """Identifie les déplacements possibles (haut, bas, gauche, droite)."""
    r, c = pos
    neighbors: List[Pos] = []
    for _, (dr, dc) in DIRECTIONS:
        nxt = (r + dr, c + dc)
        if is_valid(grid, nxt):
            neighbors.append(nxt)
    return neighbors


def get_cost(grid: Sequence[Sequence[str]], pos: Pos, uniform: bool = False) -> int:
    """Calcule le coût d'entrée dans la cellule d'arrivée."""
    r, c = pos
    cell = grid[r][c]
    if cell == OBSTACLE:
        raise ValueError(f"Position {pos} est un obstacle inaccessible.")
    if uniform:
        return 1
    return int(TERRAIN_INFO[cell]["cost"])


def get_energy_cost(grid: Sequence[Sequence[str]], pos: Pos) -> int:
    """Calcule l'énergie consommée pour entrer dans la cellule pos."""
    r, c = pos
    cell = grid[r][c]
    if cell == OBSTACLE:
        raise ValueError(f"Position {pos} est un obstacle inaccessible.")
    return int(TERRAIN_INFO[cell]["energy"])


def is_goal(pos: Pos, goal: Pos) -> bool:
    """Vérifie si l'objectif est atteint."""
    return (pos[0], pos[1]) == (goal[0], goal[1])


def move_robot(
    env: Dict[str, Any],
    new_pos: Pos,
    energy: Optional[int] = None,
) -> Dict[str, Any]:
    """Exécute un déplacement de NOVA vers new_pos et met à jour son état."""
    grid = env["grid"]
    nr, nc = new_pos
    if not is_valid(grid, (nr, nc)):
        raise ValueError(f"Déplacement invalide vers ({nr}, {nc}).")

    cur = tuple(env["nova"])
    if abs(cur[0] - nr) + abs(cur[1] - nc) != 1:
        raise ValueError(f"Déplacement non adjacent de {cur} vers {(nr, nc)}.")

    e_cost = get_energy_cost(grid, (nr, nc))
    energy_before = MAX_ENERGY if energy is None else energy
    if energy is not None and energy_before < e_cost:
        raise ValueError(
            f"Énergie insuffisante ({energy_before}) pour entrer dans {(nr, nc)} (coût {e_cost})."
        )

    energy_after = energy_before - e_cost
    recharged = False
    if grid[nr][nc] == RECHARGE:
        energy_after = MAX_ENERGY
        recharged = True

    env["nova"] = [nr, nc]
    return {
        "from": list(cur),
        "to": [nr, nc],
        "terrain": grid[nr][nc],
        "cost": get_cost(grid, (nr, nc), uniform=env.get("uniform_cost", False)),
        "energy_before": energy_before,
        "energy_consumed": e_cost,
        "energy_after": energy_after,
        "recharged": recharged,
    }


def check_initial_accessibility(
    grid: Sequence[Sequence[str]],
    start: Pos,
    targets: Sequence[Pos],
) -> Tuple[bool, Dict[str, bool]]:
    """Vérifie par BFS que tous les objectifs (victimes, hôpital, stations) sont accessibles."""
    visited = {start}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in get_neighbors(grid, cur):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)

    status = {f"{t[0]},{t[1]}": (tuple(t) in visited) for t in targets}
    return all(status.values()), status


def generate_city(
    seed: int = 12345,
    mode: str = "dangerous_city",
    grid_size: int = GRID_SIZE,
) -> Dict[str, Any]:
    """Génère l'environnement NeoCity 10x10 sans superposition à partir du seed étudiant.

    Modes supportés :
    - 'training' : coûts uniformes (1) et peu d'obstacles (8)
    - 'dangerous_city' : >=15 obstacles (16), 5 zones dangereuses, 3 inondées, 5 routes endommagées
    - 'energy_crisis' : même structure que dangerous_city, batterie limitée à 100
    - 'blackout' : même structure avec événements dynamiques et priorités victimes
    """
    rng = random.Random(int(seed))
    uniform_cost = mode == "training"

    n_obstacles = 8 if mode == "training" else 16
    n_danger = 0 if mode == "training" else 5
    n_flood = 0 if mode == "training" else 3
    n_damaged = 0 if mode == "training" else 5

    all_cells = [(r, c) for r in range(grid_size) for c in range(grid_size)]

    for _attempt in range(250):
        grid = [[NORMAL for _ in range(grid_size)] for _ in range(grid_size)]
        chosen = rng.sample(
            all_cells,
            1 + 1 + 3 + 2 + n_obstacles + n_danger + n_flood + n_damaged,
        )
        idx = 0
        nova = chosen[idx]; idx += 1
        hospital = chosen[idx]; idx += 1
        victim_coords = chosen[idx : idx + 3]; idx += 3
        stations = chosen[idx : idx + 2]; idx += 2
        obstacles = chosen[idx : idx + n_obstacles]; idx += n_obstacles
        dangers = chosen[idx : idx + n_danger]; idx += n_danger
        floods = chosen[idx : idx + n_flood]; idx += n_flood
        damaged = chosen[idx : idx + n_damaged]; idx += n_damaged

        for r, c in stations:
            grid[r][c] = RECHARGE
        for r, c in obstacles:
            grid[r][c] = OBSTACLE
        for r, c in dangers:
            grid[r][c] = DANGER
        for r, c in floods:
            grid[r][c] = FLOOD
        for r, c in damaged:
            grid[r][c] = DAMAGED

        targets = [hospital] + list(victim_coords) + list(stations)
        ok, accessibility = check_initial_accessibility(grid, nova, targets)
        if ok:
            priorities = ["Faible", "Critique", "Moyenne"]
            victims = [
                {
                    "id": f"V{i + 1}",
                    "pos": [victim_coords[i][0], victim_coords[i][1]],
                    "priority": priorities[i],
                    "rescued": False,
                }
                for i in range(3)
            ]
            return {
                "grid_size": grid_size,
                "seed": int(seed),
                "mode": mode,
                "uniform_cost": uniform_cost,
                "grid": grid,
                "nova": [nova[0], nova[1]],
                "initial_nova": [nova[0], nova[1]],
                "hospital": [hospital[0], hospital[1]],
                "victims": victims,
                "stations": [[s[0], s[1]] for s in stations],
                "accessible": True,
                "accessibility": accessibility,
                "counts": {
                    "obstacles": n_obstacles,
                    "danger": n_danger,
                    "flood": n_flood,
                    "damaged": n_damaged,
                    "stations": len(stations),
                    "victims": len(victims),
                },
            }

    raise RuntimeError("Impossible de générer une carte NeoCity entièrement accessible.")


def display_city(
    env: Dict[str, Any],
    path: Optional[Sequence[Sequence[int]]] = None,
    explored: Optional[Sequence[Sequence[int]]] = None,
    title: Optional[str] = None,
    save_path: Optional[str] = None,
) -> bytes:
    """Affiche la ville NeoCity avec Matplotlib et retourne les octets PNG."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt

    grid = env["grid"]
    size = len(grid)
    fig, ax = plt.subplots(figsize=(6.4, 6.4), dpi=150)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    color_map = {
        NORMAL: "#f1f5f9",
        OBSTACLE: "#334155",
        DAMAGED: "#fde047",
        DANGER: "#fecaca",
        FLOOD: "#93c5fd",
        RECHARGE: "#86efac",
    }

    explored_set = {(p[0], p[1]) for p in (explored or [])}
    nova = tuple(env["nova"])
    hospital = tuple(env["hospital"])
    victim_map = {tuple(v["pos"]): v for v in env["victims"] if not v.get("rescued", False)}

    for r in range(size):
        for c in range(size):
            cell = grid[r][c]
            bg = color_map.get(cell, "#f1f5f9")
            label = ""
            txt_color = "#0f172a"

            if (r, c) == nova:
                bg = "#0284c7"
                label = "N"
                txt_color = "#ffffff"
            elif (r, c) == hospital:
                bg = "#16a34a"
                label = "H"
                txt_color = "#ffffff"
            elif (r, c) in victim_map:
                bg = "#f87171"
                label = victim_map[(r, c)]["id"]
                txt_color = "#ffffff"
            elif cell == RECHARGE:
                label = "R"
                txt_color = "#14532d"
            elif cell == DANGER:
                label = "!"
                txt_color = "#991b1b"
            elif cell == FLOOD:
                label = "~"
                txt_color = "#1e3a8a"
            elif cell == DAMAGED:
                label = "3"
                txt_color = "#713f12"

            rect = patches.Rectangle(
                (c, size - 1 - r),
                1,
                1,
                linewidth=1.2,
                edgecolor="#cbd5e1",
                facecolor=bg,
            )
            ax.add_patch(rect)

            if (r, c) in explored_set and cell != OBSTACLE and (r, c) not in (nova, hospital):
                overlay = patches.Rectangle(
                    (c + 0.08, size - 1 - r + 0.08),
                    0.84,
                    0.84,
                    linewidth=1.5,
                    edgecolor="#0ea5e9",
                    facecolor="#38bdf8",
                    alpha=0.28,
                )
                ax.add_patch(overlay)

            if label:
                ax.text(
                    c + 0.5,
                    size - 1 - r + 0.5,
                    label,
                    ha="center",
                    va="center",
                    fontsize=11 if len(label) <= 2 else 9,
                    fontweight="bold",
                    color=txt_color,
                )

    if path and len(path) >= 2:
        xs = [p[1] + 0.5 for p in path]
        ys = [size - 1 - p[0] + 0.5 for p in path]
        ax.plot(xs, ys, color="#10b981", linewidth=3.0, marker="o", markersize=4, zorder=5)

    ax.set_xlim(0, size)
    ax.set_ylim(0, size)
    ax.set_xticks(range(size))
    ax.set_yticks(range(size))
    ax.set_xticklabels(range(size), color="#94a3b8", fontsize=8)
    ax.set_yticklabels(reversed(range(size)), color="#94a3b8", fontsize=8)
    ax.tick_params(length=0)
    ax.set_title(
        title or f"NeoCity (seed={env.get('seed')}, mode={env.get('mode')})",
        color="#f8fafc",
        fontsize=12,
        fontweight="bold",
        pad=10,
    )

    buf = io.BytesIO()
    plt.tight_layout()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    if save_path:
        fig.savefig(save_path, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()
