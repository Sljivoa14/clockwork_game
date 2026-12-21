"""
characters.py
-------------
Who you can play as, and what everybody looks like.

"look" is used by assets_gen.py to draw the sprite sheet.
The stats are used by the character screen (menu.py) and by player.py.

job  : where they work in their home city ("office" or "warehouse",
       data/economy.py). Nobody lives from football alone.
perk : what they are best at. game.py and player.py look at perk["id"]:
       voice      chants come back faster and the end sings louder
       artist     tifos are made twice as fast, tifo kits cost less
       iron_chin  takes less damage
       smooth     buyers pay more and say yes more often

To add your own character: copy one block in PLAYABLE, change the id and the
colors, then run `python assets_gen.py` once to draw it.

look options
    hair_style : "short", "long", "bun", "bald"
    headwear   : None, "cap", "beanie", "hat", "hood", "bucket"
    sleeves    : "long" or "short"
    extras     : any of "beard", "shades", "coat", "badge",
                 "mask" (a bandana over the face, color: "mask"),
                 "stripes" (a track jacket, stripe color: "stripe")

Your club scarf isn't part of the picture: the game draws it around your
neck once you buy one at the fan shop.

Every character lives in their own apartment in the city of the club you
choose, and has their own save (savegame.py).
"""

from data.clubs import CLUBS

SKIN_LIGHT = (240, 194, 154)
SKIN_TAN   = (214, 156, 112)
SKIN_BROWN = (158, 104, 74)
SKIN_DARK  = (112, 72, 56)

PLAYABLE = [
    {
        "id": "vic", "name": "VIC", "role": "THE OLD SCHOOL",
        "bio": "Twenty years on the terraces. Knows every song.",
        "hp": 100, "speed": 1.00, "stamina": 100, "power": 1.0,
        "start": {"money": 20, "items": {"flag": 1}, "car": "hatch"},
        "job": "warehouse",
        "perk": {"id": "voice", "name": "THE VOICE", "about": "Chants come back faster. The end sings louder."},
        "story": ["Twenty years ago you stood on the terrace for the first time.",
                  "Now you load trucks at the warehouse all week,",
                  "and live for the ninety minutes on the weekend.",
                  "The group has new faces, new rules and new enemies.",
                  "Time to show them how it's done."],
        "look": {"skin": SKIN_LIGHT, "hair": (92, 58, 40), "hair_style": "short",
                 "jacket": (78, 88, 62), "shirt": (226, 222, 210),
                 "pants": (70, 84, 120), "boots": (236, 234, 226),
                 "headwear": "bucket", "hat": (206, 190, 150),
                 "extras": ["coat", "beard"]},
    },
    {
        "id": "roxy", "name": "ROXY", "role": "THE ORGANIZER",
        "bio": "Paints the biggest tifos in the country.",
        "hp": 80, "speed": 1.15, "stamina": 120, "power": 0.85,
        "start": {"money": 60, "items": {"tifo_kit": 1}, "car": "sports"},
        "job": "office",
        "perk": {"id": "artist", "name": "THE ARTIST", "about": "Tifos are made twice as fast. Tifo kits cost less."},
        "story": ["You make the choreos that make the news.",
                  "Two thousand flags, one perfect moment.",
                  "By day you design boring adverts in an office.",
                  "Paint costs money, and the rivals want your banners.",
                  "Make this season the one they remember."],
        "look": {"skin": SKIN_TAN, "hair": (196, 70, 62), "hair_style": "long",
                 "jacket": (36, 36, 46), "shirt": (240, 138, 48),
                 "pants": (44, 44, 56), "boots": (236, 234, 226),
                 "headwear": "beanie", "hat": (240, 138, 48),
                 "extras": ["stripes"], "stripe": (240, 240, 236)},
    },
    {
        "id": "bruno", "name": "BRUNO", "role": "THE FIGHTER",
        "bio": "Retired boxer. Hits like a train.",
        "hp": 140, "speed": 0.90, "stamina": 85, "power": 1.35,
        "start": {"money": 0, "weapons": {"knuckles": None}, "car": "van"},
        "job": "warehouse",
        "perk": {"id": "iron_chin", "name": "IRON CHIN", "about": "Takes 20% less damage in every fight."},
        "story": ["The ring didn't want you any more.",
                  "The terraces did.",
                  "You lift boxes at the warehouse now, and you hate it.",
                  "The group needs someone at the front when the rivals come.",
                  "That someone is you."],
        "look": {"skin": SKIN_DARK, "hair": (40, 30, 34), "hair_style": "bald",
                 "jacket": (34, 34, 40), "shirt": (34, 34, 40),
                 "pants": (86, 94, 70), "boots": (40, 34, 36),
                 "sleeves": "short", "extras": ["beard"]},
    },
    {
        "id": "juno", "name": "JUNO", "role": "THE HUSTLER",
        "bio": "Sells anything to anyone. Always has cash.",
        "hp": 90, "speed": 1.05, "stamina": 150, "power": 0.95,
        "start": {"money": 120, "car": "pickup"},
        "job": "office",
        "perk": {"id": "smooth", "name": "SMOOTH TALKER", "about": "Buyers pay 25% more and say yes more often."},
        "story": ["Your phone never stops buzzing.",
                  "Call center by day, street corner by night.",
                  "The group runs on money, and you know how to get it.",
                  "Just don't let the police catch you."],
        "look": {"skin": SKIN_BROWN, "hair": (54, 34, 60), "hair_style": "short",
                 "jacket": (44, 44, 54), "shirt": (44, 44, 54),
                 "pants": (40, 40, 50), "boots": (236, 234, 226),
                 "headwear": "hood", "hat": (44, 44, 54),
                 "extras": ["shades", "mask", "stripes"], "mask": (126, 84, 196),
                 "stripe": (150, 104, 220)},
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
    {"id": "civ_6",
     "look": {"skin": SKIN_BROWN, "hair": (24, 20, 26), "hair_style": "long",
              "jacket": (196, 120, 160), "shirt": (246, 236, 220),
              "pants": (40, 40, 52), "boots": (30, 28, 34)}},
    {"id": "civ_7",
     "look": {"skin": SKIN_LIGHT, "hair": (150, 96, 50), "hair_style": "bun",
              "jacket": (90, 90, 104), "shirt": (220, 200, 120),
              "pants": (120, 100, 80), "boots": (70, 50, 40),
              "extras": ["shades"]}},
]

COP = {"id": "cop",
       "look": {"skin": SKIN_LIGHT, "hair": (70, 48, 40), "hair_style": "short",
                "jacket": (52, 76, 150), "shirt": (242, 204, 84),
                "pants": (36, 44, 84), "boots": (26, 24, 34),
                "headwear": "cap", "hat": (40, 56, 116), "extras": ["badge"]}}


def ultra_looks(club_id):
    """The ids of the two sprite sheets for the ultras of a club."""
    return [f"ultra_{club_id}_0", f"ultra_{club_id}_1"]


def make_ultras():
    """
    Two looks for the fans of every club, in the club's colors:
        0 : black track jacket, hood up and a bandana in the club color
        1 : jacket in the club color, bucket hat
    """
    skins = [SKIN_LIGHT, SKIN_TAN, SKIN_BROWN, SKIN_DARK]
    looks = []
    for i, (club_id, club) in enumerate(CLUBS.items()):
        main, second = club["colors"]
        bright = second if sum(second) > 200 else (240, 240, 236)   # stripes must show
        looks.append({"id": f"ultra_{club_id}_0",
                      "look": {"skin": skins[i % 4], "hair": (40, 30, 30), "hair_style": "short",
                               "jacket": (34, 34, 42), "shirt": main, "pants": (44, 44, 56),
                               "boots": (236, 234, 226), "headwear": "hood", "hat": (34, 34, 42),
                               "extras": ["mask", "stripes"], "mask": main, "stripe": main}})
        looks.append({"id": f"ultra_{club_id}_1",
                      "look": {"skin": skins[(i + 2) % 4], "hair": (90, 60, 40), "hair_style": "short",
                               "jacket": main, "shirt": second, "pants": (70, 76, 96),
                               "boots": (30, 30, 34), "headwear": "bucket", "hat": (206, 196, 168),
                               "extras": ["stripes"] + (["shades"] if i % 2 else []), "stripe": bright}})
    return looks


ULTRAS = make_ultras()
EVERYONE = PLAYABLE + CIVILIANS + [COP] + ULTRAS


def get_playable(char_id):
    """Find a playable character by id (falls back to the first one)."""
    for char in PLAYABLE:
        if char["id"] == char_id:
            return char
    return PLAYABLE[0]
