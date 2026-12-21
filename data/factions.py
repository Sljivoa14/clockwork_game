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

SIGHT = 80              # pixels: hostile ultras notice each other this far away
CHECK_EVERY = 0.4       # seconds between two looks around (keeps it fast)
BACKUP_RANGE = 120      # pixels: friends this close join a fight
GANG_LIMIT = 3          # at most this many go for the same person at once
NEXT_TARGET_RANGE = 170 # pixels: after a win, look for the next fight this close
CROWD_PENALTY = 45      # people already being attacked count as this much farther away
STREET_FIGHT_CHANCE = 0.6  # chance a hostile ultra really starts a fight when he sees one
