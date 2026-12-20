"""
characters.py
-------------
Who you can play as, and what everybody looks like.

"look" is used by assets_gen.py to draw the sprite sheet.
The stats are used by the character screen (menu.py) and by player.py.

To add your own character: copy one block in PLAYABLE, change the id and the
colors, then run `python assets_gen.py` once to draw it.

look options
    hair_style : "short", "long", "bun", "bald"
    headwear   : None, "cap", "beanie", "hat", "hood"
    sleeves    : "long" or "short"
    extras     : any of "beard", "shades", "coat", "badge"
"""

SKIN_LIGHT = (240, 194, 154)
SKIN_TAN   = (214, 156, 112)
SKIN_BROWN = (158, 104, 74)
SKIN_DARK  = (112, 72, 56)

PLAYABLE = [
    {
        "id": "vic", "name": "VIC", "role": "THE DRIFTER",
        "bio": "Came for one night. Never left.",
        "hp": 100, "speed": 1.00, "stamina": 100,
        "look": {"skin": SKIN_LIGHT, "hair": (92, 58, 40), "hair_style": "short",
                 "jacket": (212, 186, 140), "shirt": (44, 132, 132),
                 "pants": (74, 62, 72), "boots": (92, 56, 40),
                 "headwear": "hat", "hat": (134, 92, 60),
                 "extras": ["coat", "beard"]},
    },
    {
        "id": "roxy", "name": "ROXY", "role": "THE COURIER",
        "bio": "Knows every shortcut in town.",
        "hp": 80, "speed": 1.15, "stamina": 120,
        "look": {"skin": SKIN_TAN, "hair": (196, 70, 62), "hair_style": "long",
                 "jacket": (240, 138, 48), "shirt": (250, 226, 160),
                 "pants": (52, 74, 110), "boots": (232, 232, 224),
                 "headwear": "beanie", "hat": (40, 150, 144)},
    },
    {
        "id": "bruno", "name": "BRUNO", "role": "THE BOXER",
        "bio": "Retired twice. Still swinging.",
        "hp": 140, "speed": 0.90, "stamina": 85,
        "look": {"skin": SKIN_DARK, "hair": (40, 30, 34), "hair_style": "bald",
                 "jacket": (186, 48, 56), "shirt": (240, 232, 214),
                 "pants": (62, 62, 74), "boots": (36, 32, 40),
                 "sleeves": "short", "extras": ["beard"]},
    },
    {
        "id": "juno", "name": "JUNO", "role": "THE HACKER",
        "bio": "Sleeps all day. Runs all night.",
        "hp": 90, "speed": 1.05, "stamina": 150,
        "look": {"skin": SKIN_BROWN, "hair": (54, 34, 60), "hair_style": "short",
                 "jacket": (120, 76, 184), "shirt": (96, 232, 200),
                 "pants": (44, 42, 66), "boots": (96, 232, 200),
                 "headwear": "hood", "hat": (120, 76, 184),
                 "extras": ["shades"]},
    },
]

CIVILIANS = [
    {"id": "civ_0",
     "look": {"skin": SKIN_LIGHT, "hair": (60, 40, 36), "hair_style": "short",
              "jacket": (168, 64, 62), "shirt": (236, 220, 190),
              "pants": (58, 70, 100), "boots": (54, 42, 44)}},
    {"id": "civ_1",
     "look": {"skin": SKIN_TAN, "hair": (226, 182, 96), "hair_style": "long",
              "jacket": (78, 128, 176), "shirt": (240, 240, 232),
              "pants": (88, 72, 92), "boots": (120, 60, 60)}},
    {"id": "civ_2",
     "look": {"skin": SKIN_BROWN, "hair": (38, 28, 34), "hair_style": "bun",
              "jacket": (208, 170, 66), "shirt": (150, 62, 80),
              "pants": (60, 58, 72), "boots": (44, 36, 44)}},
    {"id": "civ_3",
     "look": {"skin": SKIN_DARK, "hair": (30, 24, 30), "hair_style": "short",
              "jacket": (74, 138, 92), "shirt": (222, 214, 180),
              "pants": (96, 84, 70), "boots": (48, 38, 40), "sleeves": "short"}},
    {"id": "civ_4",
     "look": {"skin": SKIN_LIGHT, "hair": (186, 186, 190), "hair_style": "short",
              "jacket": (104, 100, 116), "shirt": (176, 60, 60),
              "pants": (52, 50, 62), "boots": (36, 32, 38),
              "extras": ["coat", "beard"]}},
    {"id": "civ_5",
     "look": {"skin": SKIN_TAN, "hair": (70, 40, 34), "hair_style": "short",
              "jacket": (226, 224, 214), "shirt": (86, 150, 190),
              "pants": (80, 96, 130), "boots": (200, 70, 60),
              "headwear": "cap", "hat": (200, 70, 60), "sleeves": "short"}},
]

COP = {"id": "cop",
       "look": {"skin": SKIN_LIGHT, "hair": (70, 48, 40), "hair_style": "short",
                "jacket": (52, 76, 150), "shirt": (242, 204, 84),
                "pants": (36, 44, 84), "boots": (26, 24, 34),
                "headwear": "cap", "hat": (40, 56, 116), "extras": ["badge"]}}

EVERYONE = PLAYABLE + CIVILIANS + [COP]


def get_playable(char_id):
    """Find a playable character by id (falls back to the first one)."""
    for char in PLAYABLE:
        if char["id"] == char_id:
            return char
    return PLAYABLE[0]
