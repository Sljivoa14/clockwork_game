"""
settings.py
-----------
All the "tunable knobs" for the game live here. Keeping constants in one
place means if you want to make the player faster, or the window bigger,
you change ONE number instead of hunting through every file.

(The options the PLAYER can change in the menu are in options.py.)
"""

import os

GAME_TITLE = "PIXEL CITY"
VERSION = "0.8.0"

# Full paths, so the game also starts when run from another folder
GAME_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(GAME_DIR, "assets")
SAVE_DIR = os.path.join(GAME_DIR, "saves")

# --- Pixel art resolution ---
TILE_SIZE = 16          # every tile is 16x16 pixels
SPRITE_HEIGHT = 24      # characters are 16 wide and 24 tall

# --- "Camera" / internal resolution ---
# This is the size of the surface we actually draw the game onto.
# Think of it as the resolution of an old console. It gets blown up to
# the real window size at the end (see display.py).
VIEW_TILES_X = 20
VIEW_TILES_Y = 15
RENDER_WIDTH = VIEW_TILES_X * TILE_SIZE    # 320
RENDER_HEIGHT = VIEW_TILES_Y * TILE_SIZE   # 240

# --- World size (in tiles) ---
# Every city is 18 x 13 blocks. citygen.py decides what goes in each block.
BLOCK_SIZE = 12
CITY_BLOCKS_X = 18
CITY_BLOCKS_Y = 13
WORLD_WIDTH = CITY_BLOCKS_X * BLOCK_SIZE     # 216 tiles = 3456 pixels
WORLD_HEIGHT = CITY_BLOCKS_Y * BLOCK_SIZE    # 156 tiles = 2496 pixels

# --- Time ---
FPS = 60
MAX_DT = 0.05        # longest time step (seconds) one frame may simulate

# --- Clock ---
MINUTES_PER_SECOND = 2.0     # game minutes per real second: a day is 12 minutes
START_MINUTE = 8 * 60        # a new story starts at 08:00
STADIUM_OPENS = 16 * 60      # the stadium lets people in from 16:00...
KICKOFF = 18 * 60            # ...the match starts at 18:00...
MATCH_LENGTH = 105           # ...and lasts 90 minutes plus a 15 minute break
STADIUM_CLOSES = 20 * 60 + 30

# --- Movement ---
# Speeds are in pixels per frame at 60 FPS, so 1.5 means 90 pixels per second.
PLAYER_SPEED = 1.5
ACCELERATION = 11        # how fast people reach full speed (higher = snappier)
FRICTION = 14            # how fast they stop (lower = more sliding)
SPRINT_MULTIPLIER = 1.6
STAMINA_DRAIN = 30       # per second while sprinting
STAMINA_REGEN = 18       # per second while not sprinting
KNOCKBACK_FADE = 9       # how fast a push wears off
CAMERA_SMOOTHNESS = 8    # higher = the camera sticks closer to you
CAR_LOOK_AHEAD = 70      # pixels the camera looks ahead of a fast car

# --- People in the streets ---
# Only the part of the city around you is alive: people appear a bit
# outside the screen and disappear when you are far away (like in GTA).
PEDESTRIANS = 46         # how many people walk around you
PATROL_COPS = 1          # cops walking their round, even without stars
ACTIVE_RADIUS = 26       # tiles: new people appear within this distance
DESPAWN_RADIUS = 36      # tiles: people farther away than this disappear
NPC_MAX_HP = 70
NPC_SPEED = 0.7
NPC_FLEE_SPEED = 1.7
NPC_CHASE_SPEED = 1.35
NPC_BRAVE_CHANCE = 0.2   # this many civilians fight back instead of running
ULTRA_BRAVE_CHANCE = 0.7
CHASE_WANTED = 2         # stars needed before brave civilians attack you
PANIC_RANGE = 110        # pixels: who sees a fight and runs
ATTACK_DISTANCE = 14     # pixels: how close someone must be to punch
# (how hard people hit: data/weapons.py, who fights whom: data/factions.py)

# --- Cars ---
TRAFFIC_CARS = 16        # cars driving around you
CAR_SPAWN_MIN = 230      # pixels: traffic appears at least this far away...
CAR_SPAWN_MAX = 520      # ...and at most this far
CAR_DESPAWN = 680        # pixels: traffic farther away than this disappears
CAR_HIT_DAMAGE = 0.22    # damage to a person per pixel/second of car speed
CAR_ENTER_REACH = 10     # pixels between you and a car to get in

# --- Combat ---
# The weapons themselves (fists, bat, kick...) are in data/weapons.py
HURT_STUN = 0.25         # seconds you can't attack after a heavy hit
KO_TIME = 7.0            # seconds a knocked out person lies on the ground

# --- Player health ---
NPC_CONTACT_DAMAGE_CD = 0.6     # seconds between punches from a civilian
COP_CONTACT_DAMAGE_CD = 0.5     # seconds between hits from a cop
COP_PUNCH_DAMAGE = 9

# --- Wanted level ---
WANTED_MAX = 5
# (what each crime costs, how far cops see, chases: data/police.py)
WITNESS_RANGE = 120       # pixels: civilians see crimes this close
CALL_TIME = 5.0           # seconds a witness needs to phone the police
BUST_TIME = 1.6           # seconds a cop must hold you to arrest you
BUST_MAX_STARS = 2        # with more stars, cops fight instead of arresting
RIOT_STARS = 3            # with this many stars, cops hit harder
COP_SPEED = 1.4
COP_LEAVE_DISTANCE = 260  # with 0 stars, chasing cops this far away disappear
COP_SPAWN_MAX_STEPS = 30  # new cops start at most this many tiles' walk from you
COP_FOLLOW_STEPS = 25     # cops this close follow you through doors

# --- Money lying on the street ---
MONEY_SPAWN_CHANCE_PER_SECOND = 0.02
MONEY_PICKUP_SIZE = 12
MONEY_VALUE = 5
# (all prices and wages are in data/economy.py)

# --- Respect: your name among the ultras ---
RANKS = [
    (0, "NEW FACE"),
    (100, "REGULAR"),
    (300, "SOLDIER"),
    (600, "TOP BOY"),
    (1000, "CAPO"),
    (1600, "LEGEND"),
]
CHANT_COOLDOWN = 12

# --- Colors ---
BLACK = (0, 0, 0)
INK = (24, 18, 32)           # dark outline color
NIGHT = (36, 28, 50)         # panel background
CREAM = (246, 236, 212)      # normal text
MUTED = (164, 150, 170)      # less important text
GOLD = (255, 208, 92)        # selected / highlighted
RED = (226, 74, 76)
GREEN = (110, 208, 116)
BLUE = (92, 168, 226)
ORANGE = (240, 140, 64)
BORDER = (96, 82, 112)        # frame of a panel that is not selected
PICKED = (110, 58, 92)        # background of the selected row or card
ACTIVE = (196, 70, 74)        # background of the selected button or tab
DISABLED = (110, 100, 120)    # text of something you can't pick
PORTRAIT = (92, 74, 112)      # background behind a face
HIT_FLASH = (255, 120, 110)
