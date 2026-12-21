"""
data/stadium.py
---------------
The inside of the stadium: where the stands are, how many fans fill them,
and how the curva moves. stadium.py does the drawing.

The layout is in tiles (16 pixels). The pitch is at the top, the terraces
(where you stand with your group) at the bottom, a fence splits home and away.

    NO FIGHTING inside: the stewards don't allow it. Fights happen outside,
    at the organized clashes (see data/territory.py).
"""

WIDTH, HEIGHT = 20, 15          # tiles
FENCE_X = 10                    # the fence between the home end and the away end
STAND_TOP, STAND_BOTTOM = 9, 13 # the terrace rows you can walk on
EXIT_TILES = {"left": (4, 14), "right": (15, 14)}

NO_FIGHTING = True

# ── The crowd ────────────────────────────────────────────────────────────────
# Fans stand in a grid on the terraces (they're drawn, not real people, so
# hundreds of them stay fast).
CROWD_SPACING = (9, 7)          # pixels between two fans (x, y)
HOME_FILL = 0.9                 # part of the spots that has a fan
AWAY_FILL = 0.72
FLAG_CARRIERS = 0.06            # part of the fans waving a big flag on a pole
FAR_STAND_ROWS = 6              # rows of tiny fans on the other side of the pitch
MAKE_ROOM = 13                  # pixels: fans step aside for you

# What the curva does. Every mode lasts a few seconds, then the capo starts
# the next one. Everybody moves on the same beat.
BEATS_PER_SECOND = 2.2
MODES = {
    "idle":    "standing, a little sway",
    "clap":    "clapping above their heads on the beat",
    "jump":    "jumping up and down together",
    "scarves": "holding their scarves up high",
    "poznan":  "turning their backs to the pitch, arms linked, bouncing",
    "sad":     "arms down (the other team scored)",
}
# How the capo picks the next mode: (mode, weight). More atmosphere = more jumping.
PROGRAM = [("clap", 3), ("jump", 3), ("scarves", 2), ("poznan", 1)]
MODE_TIME = (7, 13)             # seconds one mode lasts
IDLE_TIME = (3, 7)              # seconds of rest in between
CHANTS = ["OLE!", "ALLEZ!", "FORZA!", "VAMOS!", "AUF!", "OLA!"]

# Pyro the fans light themselves while the match is on (seconds between two)
CROWD_FLARE_EVERY = (9, 22)
CROWD_SMOKE_EVERY = (14, 30)
MAX_PYRO = 5                    # at most this many burning at once

STEWARD_FINE_CHANCE = 0.3       # chance the stewards see your flare
