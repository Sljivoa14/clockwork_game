"""
data/clubs.py
-------------
Every football club in the game, and its best-known ultras group.

CLUB fields
    name      : full name of the club
    short     : short name for signs, the HUD and the league table
    city      : the city id (see countries.py)
    group     : the name of its ultras group
    colors    : (main color, second color) for scarves, shirts and banners
    strength  : how good the team is, about 0.8 to 1.2
    rival     : the club its fans hate most. A match between two clubs is a
                DERBY when one of them is the other's rival.
    turf      : "west" or "east": the half of the city its fans live in
                (only matters when two clubs share a city)

To add a club: add it here and put its id in a city's "clubs" in countries.py.
Then run `python assets_gen.py` once to draw its ultras.
"""

from data.countries import CITIES, COUNTRIES, COUNTRY_ORDER

CLUBS = {
    # ── Germany ──────────────────────────────────────────────────────────────────
    "bayern": {"name": "FC BAYERN MUNICH", "short": "BAYERN", "city": "munich",
        "group": "SCHICKERIA", "colors": ((214, 30, 50), (244, 244, 240)),
        "strength": 1.2, "rival": "dortmund", "turf": "west"},
    "dortmund": {"name": "BORUSSIA DORTMUND", "short": "DORTMUND", "city": "dortmund",
        "group": "THE UNITY", "colors": ((250, 220, 20), (26, 26, 30)),
        "strength": 1.1, "rival": "schalke", "turf": "west"},
    "frankfurt": {"name": "EINTRACHT FRANKFURT", "short": "FRANKFURT", "city": "frankfurt",
        "group": "ULTRAS FRANKFURT", "colors": ((30, 30, 34), (220, 34, 44)),
        "strength": 0.95, "rival": "bayern", "turf": "west"},
    "schalke": {"name": "FC SCHALKE 04", "short": "SCHALKE", "city": "gelsenkirchen",
        "group": "ULTRAS GELSENKIRCHEN", "colors": ((20, 80, 170), (244, 244, 240)),
        "strength": 0.85, "rival": "dortmund", "turf": "west"},
    # ── Italy ────────────────────────────────────────────────────────────────────
    "roma": {"name": "AS ROMA", "short": "ROMA", "city": "rome",
        "group": "CURVA SUD ROMA", "colors": ((140, 24, 44), (244, 172, 32)),
        "strength": 1.0, "rival": "lazio", "turf": "west"},
    "lazio": {"name": "SS LAZIO", "short": "LAZIO", "city": "rome",
        "group": "ULTRAS LAZIO", "colors": ((130, 196, 236), (244, 244, 240)),
        "strength": 0.98, "rival": "roma", "turf": "east"},
    "acmilan": {"name": "AC MILAN", "short": "MILAN", "city": "milan",
        "group": "CURVA SUD MILANO", "colors": ((206, 26, 36), (26, 26, 30)),
        "strength": 1.07, "rival": "inter", "turf": "west"},
    "inter": {"name": "INTER MILAN", "short": "INTER", "city": "milan",
        "group": "CURVA NORD MILANO", "colors": ((20, 84, 176), (26, 26, 30)),
        "strength": 1.15, "rival": "acmilan", "turf": "east"},
    # ── Spain ────────────────────────────────────────────────────────────────────
    "realmadrid": {"name": "REAL MADRID", "short": "REAL MADRID", "city": "madrid",
        "group": "GRADA FANS", "colors": ((244, 244, 240), (250, 190, 20)),
        "strength": 1.2, "rival": "barca", "turf": "west"},
    "atletico": {"name": "ATLETICO MADRID", "short": "ATLETICO", "city": "madrid",
        "group": "FRENTE ATLETICO", "colors": ((206, 50, 40), (244, 244, 240)),
        "strength": 1.08, "rival": "realmadrid", "turf": "east"},
    "barca": {"name": "FC BARCELONA", "short": "BARCA", "city": "barcelona",
        "group": "GRADA D'ANIMACIO", "colors": ((166, 20, 70), (20, 78, 156)),
        "strength": 1.15, "rival": "realmadrid", "turf": "west"},
    "sevilla": {"name": "SEVILLA FC", "short": "SEVILLA", "city": "seville",
        "group": "BIRIS NORTE", "colors": ((244, 244, 240), (214, 24, 34)),
        "strength": 0.92, "rival": "realmadrid", "turf": "west"},
    # ── France ───────────────────────────────────────────────────────────────────
    "psg": {"name": "PARIS SAINT-GERMAIN", "short": "PSG", "city": "paris",
        "group": "COLLECTIF ULTRAS PARIS", "colors": ((20, 40, 92), (220, 40, 36)),
        "strength": 1.2, "rival": "marseille", "turf": "west"},
    "marseille": {"name": "OLYMPIQUE DE MARSEILLE", "short": "MARSEILLE", "city": "marseille",
        "group": "COMMANDO ULTRA 84", "colors": ((50, 176, 230), (244, 244, 240)),
        "strength": 1.0, "rival": "psg", "turf": "west"},
    "lyon": {"name": "OLYMPIQUE LYONNAIS", "short": "LYON", "city": "lyon",
        "group": "BAD GONES", "colors": ((30, 70, 160), (220, 40, 50)),
        "strength": 0.95, "rival": "marseille", "turf": "west"},
    "lille": {"name": "LOSC LILLE", "short": "LILLE", "city": "lille",
        "group": "DOGUES VIRAGE EST", "colors": ((220, 24, 44), (24, 34, 84)),
        "strength": 0.95, "rival": "psg", "turf": "west"},
    # ── Portugal ─────────────────────────────────────────────────────────────────
    "benfica": {"name": "SL BENFICA", "short": "BENFICA", "city": "lisbon",
        "group": "NO NAME BOYS", "colors": ((226, 30, 40), (244, 244, 240)),
        "strength": 1.12, "rival": "sporting", "turf": "west"},
    "sporting": {"name": "SPORTING CP", "short": "SPORTING", "city": "lisbon",
        "group": "JUVENTUDE LEONINA", "colors": ((0, 128, 72), (244, 244, 240)),
        "strength": 1.1, "rival": "benfica", "turf": "east"},
    "porto": {"name": "FC PORTO", "short": "PORTO", "city": "porto",
        "group": "SUPER DRAGOES", "colors": ((20, 84, 170), (244, 244, 240)),
        "strength": 1.08, "rival": "benfica", "turf": "west"},
    "braga": {"name": "SC BRAGA", "short": "BRAGA", "city": "braga",
        "group": "RED BOYS", "colors": ((200, 24, 34), (244, 244, 240)),
        "strength": 0.9, "rival": "porto", "turf": "west"},
}


def clubs_of_country(country_id):
    """The clubs that play in this country's league."""
    return [club for city in COUNTRIES[country_id]["cities"] for club in CITIES[city]["clubs"]]


def country_of_club(club_id):
    return CITIES[CLUBS[club_id]["city"]]["country"]


def all_clubs():
    """Every club, country by country."""
    return [club for country in COUNTRY_ORDER for club in clubs_of_country(country)]


def the_group(club_id):
    """The group's name in a sentence: "the BAD GONES", but not "the THE UNITY"."""
    return "the " + CLUBS[club_id]["group"].removeprefix("THE ")


def is_derby(club_a, club_b):
    return CLUBS[club_a]["rival"] == club_b or CLUBS[club_b]["rival"] == club_a
