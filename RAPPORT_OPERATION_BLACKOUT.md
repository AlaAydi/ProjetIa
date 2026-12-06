# Rapport Technique — AI Challenge : Operation Blackout

## 1. Présentation générale du projet

**Operation Blackout** modélise l'intelligence artificielle embarquée de **NOVA**, un robot autonome déployé dans *NeoCity* en 2045 après une panne générale des communications et des infrastructures.

Le projet résout intégralement les deux volets du challenge :
1. **Partie I – Étude théorique** : modélisation de l'agent intelligent (capteurs, actionneurs, PEAS, architecture), caractérisation de l'environnement, formalisation de la recherche et résolution complète sur le graphe pondéré $S \to G$.
2. **Partie II – Challenge pratique en Python (Missions 1 à 7)** : implémentée en **Python pur** (`backend/neocity/` + serveur HTTP standard `http.server` dans `backend/server.py`, sans FastAPI ni Django) et couplée à une interface tactique interactive en **React + Vite** (`frontend/`).

---

## 2. Partie I – Résolution de l'étude théorique

### 2.1 Exercice 1 – Agents intelligents

#### Capteurs et actionneurs identifiés
- **Capteurs (Sensors)** : LiDAR / télémètre laser (détection d'obstacles), caméras optiques et thermiques (identification des victimes et routes endommagées), capteurs d'humidité et de danger environnemental (zones inondées et dangereuses), capteur de niveau de batterie ($E$), centrale inertielle / odométrie (position $(x, y)$).
- **Actionneurs (Actuators)** : système de locomotion (4 directions : Haut, Bas, Gauche, Droite), interface de recharge électrique (stations `R`), module d'assistance / prise en charge des victimes, balise de signalisation locale.

#### Modèle PEAS

| Composant | Description |
| :--- | :--- |
| **P – Performance** | Nombre de victimes secourues (priorité aux cas critiques), coût cumulé minimal, préservation de la batterie ($E > 0$), temps de réponse et retour à l'hôpital. |
| **E – Environment** | Grille urbaine *NeoCity* 10×10 composée de routes normales, endommagées, zones dangereuses, zones inondées, obstacles, stations de recharge, victimes et hôpital. |
| **A – Actuators** | Moteurs de déplacement multidirectionnels, module de recharge, bras/kit de sauvetage, signalisation locale. |
| **S – Sensors** | LiDAR, caméras RGB/IR, capteurs d'eau/risque, capteur de batterie, odométrie. |

#### Architecture d'agent recommandée
Une **architecture hybride : agent basé sur l'utilité avec modèle interne + couche réactive**.
- Le **modèle interne** maintient l'état courant de la carte et de la batterie $S=(x,y,E)$.
- La **fonction d'utilité** $U(v)$ arbitre entre la criticité des victimes, le coût du trajet et l'énergie disponible.
- La **couche réactive** détecte immédiatement les imprévus (effondrement, inondation, perte d'énergie) pour invalider le plan courant et déclencher une replanification depuis la position actuelle.

---

### 2.2 Exercice 2 – Caractérisation de l'environnement

| Propriété | Caractéristique | Justification |
| :--- | :--- | :--- |
| **Observabilité** | Partiellement observable (réel) / Totalement observable (Missions 1–4) | Sans réseau global, NOVA perçoit localement les dégradations soudaines ; dans la simulation statique initiale, la carte est fournie. |
| **Déterminisme** | Stochastique (Missions 5 & 7) / Déterministe (Missions 1–4) | Les événements aléatoires (effondrement, inondation, panne) rendent l'évolution incertaine. |
| **Épisodique / séquentiel** | Séquentiel | Chaque déplacement modifie $(x, y)$ et consomme de l'énergie $E$, conditionnant la suite de la mission. |
| **Statique / dynamique** | Dynamique (Blackout Mode) / Statique (initial) | De nouvelles victimes apparaissent et des routes deviennent inondées ou obstruées en cours d'exécution. |
| **Discret / continu** | Discret (modèle) / Continu (monde physique) | Grille 10×10, 4 actions discrètes et énergie entière dans le simulateur ; espace physique continu en réalité. |
| **Mono / multi-agent** | Mono-agent | NOVA est le seul agent décisionnel opérationnel dans NeoCity. |
| **Connu / inconnu** | Partiellement connu | La carte initiale et les coûts des terrains sont connus, mais les pannes futures ne le sont pas. |

**Influence d'une modification imprévue sur la rationalité** : un agent rationnel choisit l'action qui maximise son espérance de performance compte tenu de ses perceptions accumulées. Si un effondrement bloque le trajet prévu ou qu'une panne retire 20 unités d'énergie, le plan initial devient soit impossible, soit sous-optimal. Maintenir ce plan serait irrationnel : NOVA doit mettre à jour son modèle du monde et replanifier immédiatement.

---

### 2.3 Exercice 3 – Résolution de problèmes par la recherche

- **État initial** : position de NOVA $(x_0, y_0)$ (étendue à $(x_0, y_0, 100)$ avec énergie).
- **Espace des états** : cellules valides $(x, y) \in [0..9]^2$ sans obstacle (ou triplets $(x, y, E)$ avec $E \in [0..100]$).
- **Actions possibles** : `{Haut, Bas, Gauche, Droite}` si la case cible est valide et énergétiquement atteignable.
- **Modèle de transition** : déplacement vers $(x', y')$, énergie mise à jour $E' = E - \text{énergie}(x', y')$, avec $E' = 100$ sur une station `R`.
- **Test d'objectif** : `is_goal(pos, cible)` vrai lorsque NOVA atteint la victime ciblée ou l'hôpital.
- **Fonction de coût** : coût d'entrée dans la cellule d'arrivée (`1` normale/R, `3` endommagée, `5` dangereuse, `10` inondée).

**Réponses clés** :
1. **État vs Nœud de recherche** : l'état représente une configuration du monde ; le nœud de recherche est une structure de l'algorithme contenant l'état, le parent, l'action et le coût cumulé $g(n)$.
2. **Espace d'états vs Arbre de recherche** : l'espace d'états est le graphe complet des configurations possibles ; l'arbre de recherche est le déroulement dynamique exploré depuis l'état initial.
3. **Solution optimale** : solution réalisable possédant le coût total $g$ minimal.
4. **Moins d'étapes $\implies$ optimal ?** : non, en terrain pondéré un chemin court en étapes peut traverser une zone inondée (coût 10) ou dangereuse (coût 5) et coûter plus cher qu'un détour sur route normale (coût 1).
5. **Informée vs Non informée** : la recherche non informée (BFS, DFS, UCS) n'utilise aucune estimation de distance au but ; la recherche informée (Greedy, A*) exploite une heuristique $h(n)$.

---

### 2.4 Exercice 4 – Résultats vérifiés sur le graphe $S \to G$

Résultats calculés selon les règles du sujet (ordre alphabétique des successeurs, test d'objectif au retrait, mise à jour sur meilleur coût pour UCS et A*) :

| Algorithme | Ordre d'exploration | Chemin retenu | Coût |
| :--- | :--- | :--- | :---: |
| **BFS** | `S → A → B → C → D → E → G` | `S → A → C → G` | **12** |
| **DFS** | `S → A → C → G` | `S → A → C → G` | **12** |
| **UCS** | `S → A → B → C → D → E → G` | `S → B → D → G` | **9** |
| **Greedy** | `S → B → E → G` | `S → B → E → G` | **9** |
| **A\*** | `S → A → B → D → E → G` | `S → B → D → G` | **9** |

- **Algorithmes optimaux** : **UCS** et **A\*** (coût optimal = **9** ; ici Greedy trouve aussi 9 par chance heuristique, mais sans garantie générale).
- **Moins de nœuds explorés** : **DFS** et **Greedy** (4 nœuds), suivis d'**A\*** (6 nœuds, optimal garanti).
- **Admissibilité** : pour tout nœud $n$, $h(n) \le h^*(n)$ (`S: 7≤9, A: 6≤8, B: 4≤5, C: 5≤7, D: 3≤4, E: 2≤2, G: 0≤0`) $\implies$ **Admissible**.
- **Cohérence** : pour toute arête $(u,v)$, $h(u) \le c(u,v) + h(v)$ est vérifiée sur l'ensemble des arêtes (ex. `B→D : 4 ≤ 1+3`, `E→G : 2 ≤ 2+0`) $\implies$ **Cohérente**.

---

## 3. Partie II – Description et explication des 7 Missions Python

### Mission 1 & 2 – Build NeoCity & Give NOVA a Brain (`backend/neocity/city.py`)
- `generate_city(seed, mode)` génère une grille 10×10 sans superposition à partir du *seed* étudiant (5 chiffres) : `1` NOVA (`N`), `1` hôpital (`H`), `3` victimes (`V1`, `V2`, `V3`), `2` stations (`R`), `16` obstacles (`#`), `5` zones dangereuses (`!`), `3` zones inondées (`~`), `5` routes endommagées (`3`).
- `check_initial_accessibility` garantit par BFS que tous les objectifs sont atteignables dès la génération.
- Implémentation exacte des primitives demandées : `display_city()` (rendu Matplotlib), `get_neighbors()`, `is_valid()`, `get_cost()`, `is_goal()`, `move_robot()`.

### Mission 3 – The Search Battle (`backend/neocity/search.py`)
- Implémentation unifiée de **BFS**, **DFS**, **UCS**, **Greedy Best-First** et **A\*** avec deux heuristiques :
  - **Manhattan** : $h(n) = |x_n - x_g| + |y_n - y_g|$
  - **Euclidienne** : $h(n) = \sqrt{(x_n - x_g)^2 + (y_n - y_g)^2}$
- Sur grille à 4 directions, la distance de Manhattan est plus serrée tout en restant admissible (coût minimal par case $= 1$), ce qui permet à A* d'explorer moins d'états qu'avec la distance euclidienne pour un même coût optimal.

### Mission 4 – The Energy Crisis (`backend/neocity/energy.py`)
- Extension de l'espace d'états vers $S = (x, y, E)$ avec $E_0 = 100$.
- Les déplacements dont le coût énergétique excède $E$ sont interdits. L'arrivée sur une station `R` consomme 2 unités puis recharge la batterie à `100`.
- Un élagage de **dominance de Pareto** sur chaque cellule $(x, y)$ supprime tout état dominé ($g_{\text{prev}} \le g$ et $E_{\text{prev}} \ge E$), garantissant l'optimalité tout en empêchant les boucles infinies sur les stations `R`.

### Mission 5 – Unexpected Events (`backend/neocity/events.py`)
- Générateur d'événements dynamiques (`effondrement`, `inondation`, `panne_energetique` -20E, `nouvelle_victime`).
- Vérification de validité du chemin restant (`check_plan_validity`), recalcul immédiat depuis la position courante de NOVA en cas d'invalidation, journalisation des décisions et alerte explicite si aucun chemin n'existe.

### Mission 6 – Who Should NOVA Save First ? (`backend/neocity/utility.py`)
- Fonction d'utilité définie et implémentée :
  $$U(v) = \begin{cases} -\infty & \text{si trajet infaisable} \\ \dfrac{100 \cdot P_v^2}{1 + \alpha \cdot C_v} + \beta \cdot \dfrac{E_{\text{restant}}(v)}{100} & \text{sinon} \end{cases}$$
  avec $P_{\text{Critique}}=3$, $P_{\text{Moyenne}}=2$, $P_{\text{Faible}}=1$.
- Sur le cas du sujet (`V1` Faible à 3, `V2` Critique à 7, `V3` Moyenne à 5), la stratégie utilitaire sélectionne l'ordre **`V2 → V3 → V1`**, alors que la stratégie naïve du plus proche choisit **`V1 → V3 → V2`**.

### Mission 7 – The Final Simulation (`backend/neocity/simulation.py`)
- Exécution automatisée des 5 algorithmes sur les 4 modes (`Training Mode`, `Dangerous City`, `Energy Crisis`, `Blackout Mode`).
- **Conclusion** : **A\*** adapté avec état énergétique $S=(x,y,E)$ et heuristique Manhattan offre le meilleur compromis : optimalité identique à UCS avec un nombre d'états explorés réduit de 60 à 75 %.
- **Limites & pistes d'amélioration** : replanification complète à chaque incident (améliorable par *D\* Lite* / *LPA\**), sélection gloutonne des victimes (améliorable par planification globale de tournée VRP avec contrainte de batterie).

---

## 4. Architecture technique & Lancement

- **Backend Python pur** (`backend/server.py`, `backend/neocity/`) : utilise uniquement `http.server.ThreadingHTTPServer`, `json`, `heapq`, `collections` de la bibliothèque standard Python (et `matplotlib` pour le rendu PNG `display_city()`).
- **Frontend React** (`frontend/src/`) : interface tactique en 4 onglets (Simulateur M1–M5 pas à pas, Benchmarks M3/M4/M7, Priorisation $U(v)$ M6, Étude théorique & Graphe interactif Ex.4).

### Commandes d'exécution
```powershell
# 1. Lancer les tests unitaires (7 tests)
backend\.venv\Scripts\pytest.exe backend\tests\test_missions.py -v

# 2. Lancer la démo CLI en Python pur
backend\.venv\Scripts\python.exe backend\cli_demo.py 12345

# 3. Lancer le serveur HTTP Python pur (port 8000)
backend\.venv\Scripts\python.exe backend\server.py

# 4. Lancer l'interface React en développement (port 5173)
Set-Location frontend; npm.cmd run dev
```
