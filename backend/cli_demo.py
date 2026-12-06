"""Démonstration en ligne de commande (Python pur) couvrant les Missions 1 à 7."""

from __future__ import annotations

import sys

from neocity.city import display_city, generate_city
from neocity.energy import compare_energy_vs_unlimited
from neocity.events import handle_unexpected_event
from neocity.graph_exercise import get_full_graph_exercise
from neocity.search import run_search_battle
from neocity.simulation import run_final_simulation
from neocity.utility import compare_victim_strategies


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 12345
    print(f"=== Operation Blackout | Seed = {seed} ===\n")

    # Partie I - Exercice 4
    ex4 = get_full_graph_exercise()
    print("Partie I - Exercice 4 (Graphe S -> G) :")
    for algo, res in ex4["results"].items():
        print(
            f"  {algo:6s} | Exploration: {' -> '.join(res['explored_order']):22s} "
            f"| Chemin: {' -> '.join(res['path']):15s} | Coût: {res['cost']}"
        )
    ha = ex4["heuristic_analysis"]
    print(f"  Heuristique admissible: {ha['admissible']} | Cohérente: {ha['consistent']}\n")

    # Mission 1 & 2
    env = generate_city(seed=seed, mode="dangerous_city")
    print(f"Mission 1 : Grille {env['grid_size']}x{env['grid_size']} générée, accessible={env['accessible']}")
    display_city(env, save_path="neocity_map.png")
    print("  Carte Matplotlib sauvegardée dans neocity_map.png\n")

    # Mission 3
    battle = run_search_battle(env)
    print("Mission 3 - The Search Battle (énergie illimitée) :")
    for r in battle["results"]:
        h_lbl = f"({r['heuristic']})" if r["heuristic"] else ""
        print(
            f"  {r['algorithm']:6s} {h_lbl:11s} | Coût={r['total_cost']} | "
            f"Étapes={r['steps']} | Explorés={r['explored_count']} | Temps={r['execution_time_ms']} ms"
        )

    # Mission 4
    print("\nMission 4 - Contrainte énergétique S=(x,y,E), E0=100 :")
    cmp_e = compare_energy_vs_unlimited(env)
    for item in cmp_e["comparisons"]:
        u = item["unlimited"]
        c = item["energy_constrained"]
        print(
            f"  {item['algorithm']:3s} | Illimité: coût={u['total_cost']} | "
            f"Énergétique: coût={c['total_cost']}, E_restant={c['remaining_energy']}, recharges={len(c['recharges_used'])}"
        )

    # Mission 5
    ev_res = handle_unexpected_event(
        env,
        remaining_path=cmp_e["comparisons"][1]["energy_constrained"]["path"],
        goal=env["victims"][0]["pos"],
        current_energy=80,
        event_type="inondation",
        seed=seed,
    )
    print(f"\nMission 5 - Événement : {ev_res['decision']['event']['description']}")
    print(f"  Décision : {ev_res['decision']['action']}")

    # Mission 6
    u_cmp = compare_victim_strategies(env)
    print("\nMission 6 - Tableau PDF (V1, V2, V3) :")
    print(f"  Ordre Utilitaire U(v) : {u_cmp['pdf_scenario']['utility_order']}")
    print(f"  Ordre Plus Proche     : {u_cmp['pdf_scenario']['nearest_order']}")

    # Mission 7
    sim = run_final_simulation(seed=seed)
    print("\nMission 7 - Simulation finale :")
    for sc in sim["scenarios"]:
        print(f"  [{sc['name']}]")
        for r in sc["results"]:
            print(
                f"    {r['algorithm']:6s} | Coût={r['cost']:3d} | Explorés={r['explored_states']:3d} "
                f"| Énergie={r['energy_consumed']:3d} | Objectifs={r['objectives_reached']}/{r['objectives_total']}"
            )


if __name__ == "__main__":
    main()
