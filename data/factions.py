"""
data/factions.py
----------------
Who fights whom. The rules themselves are in factions.py; here are only the
numbers and lists, so they're easy to change.

How two clubs' ultras treat each other when they meet in the street:
    ally     : the same club, or two groups that are friends
    hostile  : rivals (see "rival" in data/clubs.py) or two clubs of the
               same city: they fight on sight
    neutral  : everybody else: they leave each other alone, unless one
               attacks the other, or they meet at an organized clash
"""

# Groups that are friends (a "gemellaggio"): they never fight each other
FRIENDSHIPS = [
    ("lazio", "inter"),
]

SIGHT = 64              # pixels: hostile ultras notice each other this far away
CHECK_EVERY = 0.5       # seconds between two looks around (keeps it fast)
BACKUP_RANGE = 110      # pixels: friends this close join a fight
GANG_LIMIT = 3          # at most this many go for the same person at once
NEXT_TARGET_RANGE = 150 # pixels: after a win, look for the next fight this close
CROWD_PENALTY = 45      # people already being attacked count as this much farther away

# Street life should feel calm and real: most of the time ultras just hang
# around their pub. A fight between two groups is an EVENT, not the normal.
STREET_FIGHT_CHANCE = 0.06    # chance a hostile ultra really starts a fight when he sees one
STREET_FIGHT_COOLDOWN = 180   # seconds: after one street fight starts, no other for this long
TURF_ONLY = True              # rival ultras only come for you in THEIR streets (or at a clash)
ULTRA_SHARE = 0.28            # of the people who appear in a club's zone, this many are its ultras
MATCH_FAN_SHARE = 0.35        # on matchday, this many new people are fans walking to the stadium
                              # (they are peaceful: they go to the match, not to fight)
