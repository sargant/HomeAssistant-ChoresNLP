"""Curated semantic aliases and allowed chores.

Add observed aliases here rather than creating duplicate MQTT sensors.
Canonical identifiers are deliberately stable: changing one creates a new sensor.
"""

# Completed forms only. Values are stable canonical action identifiers.
VERB_ALIASES = {
    "cleaned": "clean",
    "scrubbed": "clean",
    "vacuumed": "vacuum",
    "hoovered": "vacuum",
    "changed": "change",
    "replaced": "change",
    "descaled": "descale",
    "swept": "sweep",
    "made": "make",
}

# Canonical completed forms used in display names.
PARTICIPLES = {
    "clean": "cleaned",
    "vacuum": "vacuumed",
    "change": "changed",
    "descale": "descaled",
    "sweep": "swept",
    "make": "made",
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
