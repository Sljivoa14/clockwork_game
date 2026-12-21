"""
data/countries.py
-----------------
The countries and cities you can live in and travel to. The cities are
real, their maps are made up (every city is built from its seed).

COUNTRY fields
    name         : shown in menus
    flag         : three colors for the little flag
    price_level  : multiplies every price and wage (1.0 = normal)
    cities       : city ids, the first one is where new stories start
    greeting     : what locals say

CITY fields
    name     : shown on signs and in menus
    country  : the country id
    clubs    : the clubs of this city, one or two. With two, the first one
               owns the west side and the second one the east side.
    seed     : any number; changing it gives the city a different map
    coastal  : True = a harbour with water at the bottom of the map
    roofs    : colors used for the roofs (that's what makes cities look
               different from above)
    ground   : tint for the sidewalks and squares

To add a city: add it to CITIES, add its id to its country's "cities", and
give it one or two clubs in clubs.py. Every league needs exactly 4 clubs.
"""

CURRENCY = "€"     # all five countries pay with the euro

COUNTRIES = {
    "germany": {
        "name": "GERMANY", "flag": ((30, 30, 34), (210, 40, 46), (250, 204, 60)),
        "price_level": 1.15, "cities": ["munich", "dortmund", "frankfurt", "gelsenkirchen"],
        "greeting": "MOIN!",
        "about": "Big terraces, cheap beer, standing room only.",
    },
    "italy": {
        "name": "ITALY", "flag": ((40, 150, 80), (244, 244, 240), (214, 50, 56)),
        "price_level": 1.0, "cities": ["rome", "milan"],
        "greeting": "CIAO!",
        "about": "The home of the curva. Choreos are an art form.",
    },
    "spain": {
        "name": "SPAIN", "flag": ((200, 30, 40), (250, 200, 40), (200, 30, 40)),
        "price_level": 0.95, "cities": ["madrid", "barcelona", "seville"],
        "greeting": "HOLA!",
        "about": "Late kickoffs, hot nights, loud derbies.",
    },
    "france": {
        "name": "FRANCE", "flag": ((40, 70, 160), (244, 244, 240), (220, 50, 60)),
        "price_level": 1.1, "cities": ["paris", "marseille", "lyon", "lille"],
        "greeting": "SALUT!",
        "about": "Huge banners, smoke and drums from the first minute.",
    },
    "portugal": {
        "name": "PORTUGAL", "flag": ((30, 120, 60), (220, 40, 40), (220, 40, 40)),
        "price_level": 0.85, "cities": ["lisbon", "porto", "braga"],
        "greeting": "OLA!",
        "about": "Small country, giant rivalries.",
    },
}
COUNTRY_ORDER = ["germany", "italy", "spain", "france", "portugal"]

CITIES = {
    # --- Germany: grey slate roofs, red brick ---
    "munich": {"name": "MUNICH", "country": "germany", "seed": 11, "coastal": False,
               "clubs": ["bayern"],
               "roofs": [(150, 80, 70), (110, 82, 78), (92, 96, 112)], "ground": (176, 172, 172)},
    "dortmund": {"name": "DORTMUND", "country": "germany", "seed": 12, "coastal": False,
                 "clubs": ["dortmund"],
                 "roofs": [(84, 80, 92), (120, 74, 66), (100, 100, 110)], "ground": (164, 160, 164)},
    "frankfurt": {"name": "FRANKFURT", "country": "germany", "seed": 13, "coastal": False,
                  "clubs": ["frankfurt"],
                  "roofs": [(92, 96, 112), (130, 86, 76), (78, 84, 98)], "ground": (172, 170, 176)},
    "gelsenkirchen": {"name": "GELSENKIRCHEN", "country": "germany", "seed": 14, "coastal": False,
                      "clubs": ["schalke"],
                      "roofs": [(80, 78, 88), (112, 70, 64), (96, 96, 106)], "ground": (160, 158, 162)},
    # --- Italy: ochre walls, orange roofs ---
    "rome": {"name": "ROME", "country": "italy", "seed": 21, "coastal": False,
             "clubs": ["roma", "lazio"],
             "roofs": [(196, 108, 72), (176, 92, 66), (206, 140, 92)], "ground": (196, 182, 160)},
    "milan": {"name": "MILAN", "country": "italy", "seed": 22, "coastal": False,
              "clubs": ["acmilan", "inter"],
              "roofs": [(186, 100, 70), (160, 110, 90), (140, 120, 110)], "ground": (186, 178, 166)},
    # --- Spain: terracotta and white ---
    "madrid": {"name": "MADRID", "country": "spain", "seed": 31, "coastal": False,
               "clubs": ["realmadrid", "atletico"],
               "roofs": [(204, 104, 64), (186, 84, 56), (214, 130, 80)], "ground": (210, 196, 170)},
    "barcelona": {"name": "BARCELONA", "country": "spain", "seed": 32, "coastal": True,
                  "clubs": ["barca"],
                  "roofs": [(210, 112, 70), (196, 92, 62), (226, 150, 96)], "ground": (214, 200, 172)},
    "seville": {"name": "SEVILLE", "country": "spain", "seed": 33, "coastal": False,
                "clubs": ["sevilla"],
                "roofs": [(220, 120, 70), (200, 100, 60), (236, 170, 110)], "ground": (222, 208, 180)},
    # --- France: blue-grey zinc roofs, cream stone ---
    "paris": {"name": "PARIS", "country": "france", "seed": 41, "coastal": False,
              "clubs": ["psg"],
              "roofs": [(104, 116, 136), (90, 100, 122), (128, 134, 148)], "ground": (190, 184, 176)},
    "marseille": {"name": "MARSEILLE", "country": "france", "seed": 42, "coastal": True,
                  "clubs": ["marseille"],
                  "roofs": [(196, 110, 74), (180, 96, 66), (210, 140, 96)], "ground": (206, 196, 176)},
    "lyon": {"name": "LYON", "country": "france", "seed": 43, "coastal": False,
             "clubs": ["lyon"],
             "roofs": [(170, 96, 74), (104, 116, 136), (190, 120, 86)], "ground": (192, 184, 172)},
    "lille": {"name": "LILLE", "country": "france", "seed": 44, "coastal": False,
              "clubs": ["lille"],
              "roofs": [(96, 108, 130), (140, 92, 80), (118, 124, 140)], "ground": (184, 178, 172)},
    # --- Portugal: bright orange roofs, tiled squares ---
    "lisbon": {"name": "LISBON", "country": "portugal", "seed": 51, "coastal": True,
               "clubs": ["benfica", "sporting"],
               "roofs": [(220, 116, 66), (200, 96, 58), (232, 146, 84)], "ground": (216, 206, 186)},
    "porto": {"name": "PORTO", "country": "portugal", "seed": 52, "coastal": True,
              "clubs": ["porto"],
              "roofs": [(208, 108, 64), (180, 90, 60), (222, 136, 80)], "ground": (208, 198, 180)},
    "braga": {"name": "BRAGA", "country": "portugal", "seed": 53, "coastal": False,
              "clubs": ["braga"],
              "roofs": [(200, 104, 66), (176, 92, 62), (214, 132, 84)], "ground": (204, 194, 178)},
}

# How you can travel. "hours" and "price" are for one trip, before the
# country's price level. Planes are the only way to another country.
TRAVEL_MODES = {
    "bus":   {"name": "BUS",   "abroad": False, "price": 18, "hours": 4},
    "train": {"name": "TRAIN", "abroad": False, "price": 35, "hours": 2},
    "plane": {"name": "PLANE", "abroad": True,  "price": 140, "hours": 5},
}


def country_of(city_id):
    return CITIES[city_id]["country"]


def travel_options(from_city):
    """Every (city id, mode id) you can take from this city's station."""
    here = country_of(from_city)
    options = []
    for city_id, city in CITIES.items():
        if city_id == from_city:
            continue
        for mode_id, mode in TRAVEL_MODES.items():
            if mode["abroad"] == (city["country"] != here):
                options.append((city_id, mode_id))
    return options


def travel_price(from_city, mode_id):
    """What a ticket costs, paid in the country you leave from."""
    level = COUNTRIES[country_of(from_city)]["price_level"]
    return round(TRAVEL_MODES[mode_id]["price"] * level)
