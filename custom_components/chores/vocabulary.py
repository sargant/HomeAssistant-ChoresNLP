"""Curated semantic aliases and allowed chores.

Add observed aliases here rather than creating duplicate MQTT sensors.
Canonical identifiers are deliberately stable: changing one creates a new sensor.
"""

VERB_ALIASES = {
    "clean": "clean",
    "scrub": "clean",
    "vacuum": "vacuum",
    "hoover": "vacuum",
    "change": "change",
    "replace": "change",
    "descale": "descale",
    "sweep": "sweep",
    "make": "make",
}

OBJECT_ALIASES = {
    "shower": "shower",
    "shower cubicle": "shower",
    "stairs": "stairs",
    "staircase": "stairs",
    "bed": "bed",
    "bedding": "bedding",
    "bed sheets": "bedding",
    "bedsheets": "bedding",
    "sheets": "bedding",
    "downstairs toilet": "downstairs toilet",
    "downstairs loo": "downstairs toilet",
    "kettle": "kettle",
    "kitchen floor": "kitchen floor",
}

# A bed being made is not the same as bedding being changed or washed.
OBJECT_ACTION_ALIASES = {
    ("bed", "change"): ("bedding", "change"),
}

ALLOWED_CHORES = {
    ("shower", "clean"),
    ("stairs", "vacuum"),
    ("bedding", "change"),
    ("bed", "make"),
    ("downstairs toilet", "clean"),
    ("kettle", "descale"),
    ("kitchen floor", "sweep"),
}
