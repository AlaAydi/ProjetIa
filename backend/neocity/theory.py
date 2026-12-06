"""Partie I : Données structurées de l'étude théorique (Exercices 1 à 4) et synthèse."""

from __future__ import annotations

from typing import Any, Dict


def get_theory_content() -> Dict[str, Any]:
    """Retourne les réponses complètes et structurées à la Partie I et l'analyse de la Partie II."""
    return {
        "exercice_1": {
            "title": "Exercice 1 – Agents intelligents",
            "sensors": [
                "LiDAR / télémètre laser (détection des obstacles et cartographie locale)",
                "Caméras RGB/infrarouges (identification des victimes, panneaux, routes endommagées)",
                "Capteurs d'humidité / niveau d'eau et thermique (zones inondées et zones dangereuses)",
                "Capteur de niveau de batterie (suivi de l'énergie restante E)",
                "IMU / odométrie / GPS local (localisation (x, y) et orientation)",
            ],
            "actuators": [
                "Moteurs de locomotion / roues ou chenilles (déplacements Haut, Bas, Gauche, Droite)",
                "Interface de recharge inductive / connecteur (rechargement aux stations R)",
                "Bras robotisé / kit de secours (assistance et prise en charge des victimes)",
                "Balise lumineuse / signal sonore local (alerte et guidage en l'absence de réseau)",
            ],
            "peas": [
                {
                    "component": "P – Performance",
                    "description": "Nombre de victimes secourues (en priorisant les cas critiques), coût total de déplacement minimal, survie énergétique (E > 0), temps de réponse et retour sécurisé à l'hôpital.",
                },
                {
                    "component": "E – Environment",
                    "description": "NeoCity en panne générale : grille urbaine avec routes normales, routes endommagées, zones dangereuses, zones inondées, obstacles fixes/dynamiques, stations de recharge, hôpital et victimes.",
                },
                {
                    "component": "A – Actuators",
                    "description": "Système de locomotion multidirectionnelle, module de recharge électrique, dispositif d'intervention médicale/sauvetage, signalisation locale.",
                },
                {
                    "component": "S – Sensors",
                    "description": "LiDAR, caméras optiques/thermiques, capteurs d'eau/danger, capteur de batterie, odomètre/centrale inertielle.",
                },
            ],
            "architecture": {
                "choice": "Agent hybride basé sur l'utilité avec modèle interne (Model-Based Utility-Based Agent) couplé à une couche réactive.",
                "justification": "Un simple agent réflexe est incapable de planifier un itinéraire optimal ou d'anticiper un passage par une station de recharge. Un agent basé sur l'utilité avec modèle interne mémorise l'état de la ville, arbitre entre priorité des victimes, coût et énergie via U(v), tout en conservant une couche réactive pour replanifier immédiatement lors d'événements imprévus (effondrement, inondation, panne).",
            },
        },
        "exercice_2": {
            "title": "Exercice 2 – Caractérisation de l'environnement",
            "table": [
                {
                    "property": "Observabilité",
                    "characteristic": "Partiellement observable (réel) / Totalement observable (simulation statique)",
                    "justification": "Sans communications globales, NOVA ne perçoit en temps réel que sa zone locale et peut découvrir de nouveaux obstacles ; dans le simulateur initial (Missions 1–4), toute la grille est fournie.",
                },
                {
                    "property": "Déterminisme",
                    "characteristic": "Stochastique (en Blackout Mode) / Déterministe (Missions 1–4)",
                    "justification": "Dans la réalité et en Mission 5/7, des événements aléatoires (effondrement, inondation, panne) rendent l'issue d'une séquence incertaine.",
                },
                {
                    "property": "Épisodique ou séquentiel",
                    "characteristic": "Séquentiel",
                    "justification": "Chaque déplacement modifie la position (x, y) et consomme de l'énergie E, influençant directement les choix et la faisabilité futurs.",
                },
                {
                    "property": "Statique ou dynamique",
                    "characteristic": "Dynamique (Mission 5 & 7) / Statique (Missions 1–4)",
                    "justification": "L'environnement évolue pendant l'exécution (nouvelles victimes, routes effondrées, montée des eaux).",
                },
                {
                    "property": "Discret ou continu",
                    "characteristic": "Discret (modèle) / Continu (monde physique)",
                    "justification": "Le simulateur modélise NeoCity sur une grille 10×10 à 4 actions et énergie entière ; physiquement le robot évolue dans un espace continu.",
                },
                {
                    "property": "Mono-agent ou multi-agent",
                    "characteristic": "Mono-agent",
                    "justification": "NOVA est le seul système autonome opérationnel dans NeoCity ; les victimes et obstacles sont des éléments de l'environnement.",
                },
                {
                    "property": "Connu ou inconnu",
                    "characteristic": "Partiellement connu",
                    "justification": "La topologie initiale et les lois de coût/énergie sont connues, mais les dégradations soudaines sont inconnues avant leur apparition.",
                },
            ],
            "unexpected_impact": "Une modification imprévue (effondrement, perte de 20 unités d'énergie, inondation) remet en cause l'hypothèse de validité du plan initial. Un agent rationnel maximise son espérance de performance en fonction de ses perceptions accumulées : s'il persistait dans un plan devenu infaisable ou sous-optimal, il cesserait d'être rationnel. NOVA doit donc mettre à jour sa représentation interne, invalider son plan courant et replanifier depuis sa position et son énergie actuelles.",
        },
        "exercice_3": {
            "title": "Exercice 3 – Résolution de problèmes par la recherche",
            "formalization": [
                {"component": "État initial", "description": "Position de départ de NOVA (x0, y0) — étendu à (x0, y0, E0=100) avec contrainte énergétique."},
                {"component": "Espace des états", "description": "Ensemble des positions accessibles (x, y) ∈ [0..9]² sans obstacle (ou triplets (x, y, E) avec E ∈ [0..100])."},
                {"component": "Actions possibles", "description": "Déplacements orthogonaux : Haut (-1,0), Bas (+1,0), Gauche (0,-1), Droite (0,+1) si la cible est valide (et E >= coût_énergie)."},
                {"component": "Modèle de transition", "description": "Result((x,y,E), a) -> (x', y', E') où E' = 100 si (x',y') est une station R, sinon E - énergie(x',y')."},
                {"component": "Test d'objectif", "description": "is_goal(état) : vrai lorsque (x, y) == position de la victime cible (ou hôpital)."},
                {"component": "Fonction de coût", "description": "Coût de la cellule d'arrivée : 1 (normale/R), 3 (endommagée), 5 (dangereuse), 10 (inondée)."},
            ],
            "questions": [
                {
                    "q": "1. Quelle est la différence entre un état et un nœud de recherche ?",
                    "a": "Un état décrit une configuration du monde (ex. position (x, y, E)). Un nœud de recherche est une structure de données de l'algorithme contenant l'état, un pointeur vers le nœud parent, l'action appliquée et le coût cumulé g(n).",
                },
                {
                    "q": "2. Quelle est la différence entre un espace d'états et un arbre de recherche ?",
                    "a": "L'espace d'états est le graphe de toutes les configurations atteignables du problème. L'arbre de recherche est la structure déroulée dynamiquement par l'algorithme à partir de l'état initial (où un même état peut apparaître via plusieurs chemins si l'on n'évite pas les cycles).",
                },
                {
                    "q": "3. Qu'est-ce qu'une solution optimale ?",
                    "a": "C'est une séquence d'actions menant de l'état initial à un état objectif dont le coût de chemin total g(but) est minimal parmi toutes les solutions existantes.",
                },
                {
                    "q": "4. Un chemin contenant moins d'étapes est-il nécessairement optimal ?",
                    "a": "Non. Dans un graphe ou une grille pondérée, un chemin court en nombre d'étapes peut traverser des zones très coûteuses (ex. zone inondée coût 10 ou dangereuse coût 5), alors qu'un détour sur route normale (coût 1) aura un coût total moindre.",
                },
                {
                    "q": "5. Quelle est la différence entre recherche informée et non informée ?",
                    "a": "La recherche non informée (BFS, DFS, UCS) explore sans indication sur la proximité du but. La recherche informée (Greedy, A*) utilise une fonction heuristique h(n) estimant le coût restant vers l'objectif pour guider l'exploration.",
                },
            ],
        },
        "exercice_4_complexity": [
            {"algorithm": "BFS", "completeness": "Oui (b fini)", "optimality": "Oui si coûts uniformes (Non en pondéré)", "time": "O(b^d)", "space": "O(b^d)"},
            {"algorithm": "DFS", "completeness": "Oui sur graphe fini (Non en arbre infini)", "optimality": "Non", "time": "O(b^m)", "space": "O(b·m)"},
            {"algorithm": "UCS", "completeness": "Oui (coûts >= ε > 0)", "optimality": "Oui", "time": "O(b^(1 + ⌊C*/ε⌋))", "space": "O(b^(1 + ⌊C*/ε⌋))"},
            {"algorithm": "Greedy", "completeness": "Oui sur graphe fini avec détection de cycles", "optimality": "Non", "time": "O(b^m) (souvent rapide)", "space": "O(b^m)"},
            {"algorithm": "A*", "completeness": "Oui (coûts >= ε > 0)", "optimality": "Oui (si h admissible en arbre, cohérente en graphe)", "time": "Exponentiel pire cas (réduit par h)", "space": "Exponentiel (garde la frontière/fermés)"},
        ],
    }
