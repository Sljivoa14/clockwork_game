"""
data/territory.py
-----------------
Fan zones, the city map (M) and the organized fights.

ZONES: every club's ultras live in a square around their pub (world.py uses
ZONE_RADIUS). On the map the zone is painted in the club's colors.

MAP_PLACES: what the map shows. Each kind of place has a letter, a color
and a short line about what you do there.

MEETUPS: organized clashes. The two firms meet at a fixed spot OUTSIDE the
stadium, before or after the match. Both firms turn up: you fight next to
your own group against theirs.

RAIDS: while you hang around your zone, a hostile firm sometimes comes in.
"""

ZONE_RADIUS = 18                # tiles around a pub
ZONE_ALPHA = 105                # how strongly zones are painted on the map (0-255)

MAP_PLACES = [
    # (kind,       letter, color,            label,          what you do there)
    ("you",        "",  (246, 236, 212), "YOU",          "THAT'S YOU"),
    ("waypoint",   "",  (110, 230, 230), "WAYPOINT",     "WHERE YOU WANT TO GO"),
    ("mission",    "!", (255, 208, 92),  "MISSION",      "YOUR MISSION"),
    ("home",       "H", (110, 208, 116), "HOME",         "SLEEP, EAT AND SAVE"),
    ("pub",        "P", (92, 168, 226),  "YOUR PUB",     "YOUR GROUP: THE CAPO, CREW, TIFOS"),
    ("rival_pub",  "R", (226, 74, 76),   "RIVAL PUB",    "WHERE THE OTHER FIRM HANGS OUT"),
    ("stadium",    "S", (240, 240, 240), "STADIUM",      "MATCHDAY: CHANTS, TIFO, PYRO"),
    ("clash",      "X", (255, 90, 60),   "MEETUP",       "TODAY'S ORGANIZED CLASH"),
    ("work",       "W", (180, 200, 220), "YOUR JOB",     "WORK A SHIFT 07:00-16:00, ONCE A DAY"),
    ("supplier",   "D", (200, 110, 210), "THE ROOMS",    "BUY STOCK TO DEAL (ILLEGAL)"),
    ("gearshop",   "G", (240, 140, 64),  "GEAR SHOP",    "MELEE WEAPONS"),
    ("fanshop",    "F", (250, 200, 80),  "FAN SHOP",     "SCARVES, FLAGS, PYRO"),
    ("station",    "T", (150, 150, 255), "STATION",      "TRAVEL: BUS, TRAIN, PLANE"),
    ("hospital",   "+", (255, 140, 150), "HOSPITAL",     "HEAL UP"),
    ("police",     "C", (92, 120, 226),  "POLICE",       "PAY YOUR FINES"),
    ("garage",     "M", (170, 170, 180), "GARAGE",       "BUY AND REPAIR CARS"),
]

MEETUPS = [
    # name, from, until (minutes of the day), where: tiles from the stadium door
    {"id": "pre", "name": "PRE-MATCH CLASH", "start": 16 * 60, "end": 17 * 60 + 55,
     "offset": (-16, 16, 6, 16)},
    {"id": "post", "name": "AFTER-MATCH CLASH", "start": 20 * 60 + 5, "end": 21 * 60 + 30,
     "offset": (-24, 24, -22, -10)},
]
MEETUP_TRIGGER = 380            # pixels: the firms show up when you come this close
MEETUP_CHARGE = 120             # pixels: closer than this, everybody charges
RIVAL_FIRM = (5, 7)             # rivals at a normal match, at a derby
OWN_FIRM = 4                    # your own group's fighters who turn up (besides your crew)

# A raid is a big event: a rival firm comes into your streets at night.
RAID_WAIT = (300, 600)          # seconds you must spend in your zone before a raid can come
RAID_HOURS = (19, 2)            # raids only happen between these hours (19:00 - 02:00)
RAIDS_PER_DAY = 1               # at most this many raids in one game day
RAID_RANGE = 130                # pixels: raiders this close start fighting
RAID_GIVE_UP = 700              # pixels: if you run this far, the raid ends
