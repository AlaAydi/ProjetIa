"""Constantes de la grille NeoCity : types de terrain, coûts, énergie et directions."""

GRID_SIZE = 10
MAX_ENERGY = 100

NORMAL = "."
DAMAGED = "3"
DANGER = "!"
FLOOD = "~"
RECHARGE = "R"
OBSTACLE = "#"

# Marqueurs logiques (posés sur route normale)
NOVA = "N"
HOSPITAL = "H"
VICTIM = "V"

TERRAIN_INFO = {
    NORMAL: {"label": "Route normale", "cost": 1, "energy": 2, "symbol": "."},
    DAMAGED: {"label": "Route endommagée", "cost": 3, "energy": 5, "symbol": "3"},
    DANGER: {"label": "Zone dangereuse", "cost": 5, "energy": 10, "symbol": "!"},
    FLOOD: {"label": "Zone inondée", "cost": 10, "energy": 15, "symbol": "~"},
    RECHARGE: {"label": "Station de recharge", "cost": 1, "energy": 2, "symbol": "R"},
    OBSTACLE: {"label": "Obstacle", "cost": None, "energy": None, "symbol": "#"},
}

# Déplacements : haut, bas, gauche, droite
DIRECTIONS = [
    ("Haut", (-1, 0)),
    ("Bas", (1, 0)),
    ("Gauche", (0, -1)),
    ("Droite", (0, 1)),
]

PRIORITY_WEIGHTS = {
    "Critique": 3,
    "Moyenne": 2,
    "Faible": 1,
}
