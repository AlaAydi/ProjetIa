"""Tests unitaires et d'intégration pour Operation Blackout (Python pur)."""

from __future__ import annotations

import json
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from neocity.city import (  # noqa: E402
    display_city,
    generate_city,
    get_cost,
    get_neighbors,
    is_goal,
    is_valid,
    move_robot,
)
from neocity.constants import MAX_ENERGY, OBSTACLE, RECHARGE  # noqa: E402
from neocity.energy import compare_energy_vs_unlimited, run_energy_search  # noqa: E402
from neocity.events import handle_unexpected_event  # noqa: E402
from neocity.graph_exercise import check_heuristic_properties, get_full_graph_exercise  # noqa: E402
from neocity.search import run_search, run_search_battle  # noqa: E402
from neocity.simulation import run_final_simulation  # noqa: E402
from neocity.utility import evaluate_pdf_victims  # noqa: E402
from server import NeoCityHandler  # noqa: E402


def test_exercice4_graph_and_heuristic() -> None:
    ex4 = get_full_graph_exercise()
    res = ex4["results"]
    # UCS et A* doivent trouver un coût optimal de 9 (S->B->D->G ou S->B->E->G)
    assert res["UCS"]["cost"] == 9
    assert res["A*"]["cost"] == 9
    assert res["BFS"]["path"]  # Chemin valide trouvé
    assert res["DFS"]["path"]
    assert res["Greedy"]["path"]

    ha = check_heuristic_properties()
    assert ha["admissible"] is True
    assert ha["consistent"] is True


def test_mission1_and_2_city_functions() -> None:
    env = generate_city(seed=12345, mode="dangerous_city")
    assert env["grid_size"] == 10
    assert env["accessible"] is True
    assert len(env["victims"]) == 3
    assert len(env["stations"]) == 2
    assert env["counts"]["obstacles"] >= 15
    assert env["counts"]["danger"] == 5
    assert env["counts"]["flood"] == 3
    assert env["counts"]["damaged"] == 5

    grid = env["grid"]
    nova = tuple(env["nova"])
    assert is_valid(grid, nova)
    assert not is_valid(grid, (-1, 0))
    nbrs = get_neighbors(grid, nova)
    assert len(nbrs) >= 1
    assert get_cost(grid, nbrs[0]) >= 1
    assert is_goal(nova, nova)

    move_info = move_robot(env, nbrs[0], energy=100)
    assert env["nova"] == list(nbrs[0])
    assert move_info["energy_after"] <= 100

    png = display_city(env)
    assert png.startswith(b"\x89PNG")


def test_mission3_search_battle() -> None:
    env = generate_city(seed=54321, mode="dangerous_city")
    battle = run_search_battle(env)
    assert len(battle["results"]) == 7
    ucs = next(r for r in battle["results"] if r["algorithm"] == "UCS")
    astar_m = next(r for r in battle["results"] if r["algorithm"] == "A*" and r["heuristic"] == "manhattan")
    astar_e = next(r for r in battle["results"] if r["algorithm"] == "A*" and r["heuristic"] == "euclidean")
    assert ucs["found"] and astar_m["found"] and astar_e["found"]
    assert ucs["total_cost"] == astar_m["total_cost"] == astar_e["total_cost"]


def test_mission4_energy_constraint_and_recharge() -> None:
    # Grille simple 1x5 : N(0,0) -> R(0,1) -> ~(0,2) -> ~(0,3) -> V(0,4)
    # Énergie initiale = 4 : impossible sans recharger à R (car ~ coûte 15), faisable via R (recharge à 100)
    env = {
        "grid_size": 1,
        "seed": 1,
        "mode": "energy_crisis",
        "uniform_cost": False,
        "grid": [[".", RECHARGE, "~", "~", "."]],
        "nova": [0, 0],
        "hospital": [0, 4],
        "victims": [{"id": "V1", "pos": [0, 4], "priority": "Critique", "rescued": False}],
        "stations": [[0, 1]],
    }
    res_ok = run_energy_search(env, algorithm="A*", start=(0, 0), goal=(0, 4), initial_energy=4)
    assert res_ok["found"] is True
    assert res_ok["recharges_used"] == [[0, 1]]
    assert res_ok["remaining_energy"] == 100 - 15 - 15 - 2

    res_fail = run_energy_search(env, algorithm="A*", start=(0, 0), goal=(0, 4), initial_energy=1)
    assert res_fail["found"] is False

    city_env = generate_city(seed=12345, mode="energy_crisis")
    cmp_e = compare_energy_vs_unlimited(city_env)
    assert len(cmp_e["comparisons"]) == 2


def test_mission5_unexpected_events() -> None:
    env = generate_city(seed=12345, mode="blackout")
    plan = run_energy_search(env, algorithm="A*", initial_energy=MAX_ENERGY)
    assert plan["found"]

    # Effondrement sur la 2e cellule du chemin -> doit déclencher une replanification
    if len(plan["path"]) > 2:
        target_cell = tuple(plan["path"][1])
        ev = handle_unexpected_event(
            env,
            remaining_path=plan["path"],
            goal=env["victims"][0]["pos"],
            current_energy=100,
            event_type="effondrement",
            target_pos=target_cell,
        )
        assert ev["env"]["grid"][target_cell[0]][target_cell[1]] == OBSTACLE
        assert ev["decision"]["replanned"] is True

    ev_panne = handle_unexpected_event(
        env,
        remaining_path=plan["path"],
        goal=env["victims"][0]["pos"],
        current_energy=50,
        event_type="panne_energetique",
    )
    assert ev_panne["energy"] == 30


def test_mission6_utility_vs_nearest() -> None:
    pdf_eval = evaluate_pdf_victims(available_energy=100)
    assert pdf_eval["utility_order"][0] == "V2"  # Critique prioritaire
    assert pdf_eval["nearest_order"][0] == "V1"  # Faible mais plus proche


def test_mission7_final_simulation_and_pure_python_http_server() -> None:
    sim = run_final_simulation(seed=12345)
    assert len(sim["scenarios"]) == 4

    server = ThreadingHTTPServer(("127.0.0.1", 0), NeoCityHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health") as resp:
            health = json.loads(resp.read().decode("utf-8"))
            assert health["backend"] == "python-stdlib-http"

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/city?seed=12345&mode=dangerous_city") as resp:
            city = json.loads(resp.read().decode("utf-8"))
            assert city["accessible"] is True
    finally:
        server.shutdown()
        server.server_close()
