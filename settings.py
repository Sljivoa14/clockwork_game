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
VERSION = "0.5.0"

# Full paths, so the game also starts when run from another folder
GAME_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(GAME_DIR, "assets")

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
WORLD_WIDTH = 130
WORLD_HEIGHT = 100
BLOCK_SIZE = 12

# --- Time ---
FPS = 60
MAX_DT = 0.05        # longest time step (seconds) one frame may simulate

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

# --- NPCs ---
NPC_COUNT = 90
NPC_MAX_HP = 70
NPC_SPEED = 0.7
NPC_FLEE_SPEED = 1.7
NPC_CHASE_SPEED = 1.3
NPC_BRAVE_CHANCE = 0.25  # this many civilians fight back instead of running
CHASE_WANTED = 2         # stars needed before brave civilians attack you
CHASE_RANGE = 80         # pixels: how close before they do
PANIC_RANGE = 110        # pixels: who hears a gunshot or sees a fight
ATTACK_DISTANCE = 15     # pixels: how close an enemy must be to hurt you

# --- Combat ---
ATTACK_DURATION = 0.28
ATTACK_COOLDOWN = 0.38
ATTACK_REACH_MELEE = 15
KNIFE_DAMAGE = 35        # NPCs have 70 HP, so two hits kill
KNIFE_KNOCKBACK = 150

GUN_COOLDOWN = 0.28
BULLET_SPEED = 6         # must be faster than NPC_FLEE_SPEED, or bullets never catch them
BULLET_DAMAGE = 40
BULLET_MAX_RANGE = 220
BULLET_KNOCKBACK = 190
GUN_RECOIL = 45

# --- Player health ---
NPC_CONTACT_DAMAGE = 8
NPC_CONTACT_DAMAGE_CD = 0.6     # seconds between hits from a civilian
COP_CONTACT_DAMAGE_CD = 0.45    # seconds between hits from a cop

# --- Wanted level ---
WANTED_MAX = 5
WANTED_DECAY_TIME = 8.2

# --- Cops ---
COP_SPEED = 1.4
COP_LEAVE_DISTANCE = 220   # with 0 stars, cops this far away (off screen) disappear
COP_SPAWN_MAX_STEPS = 30   # new cops start at most this many tiles' walk from you
COP_SPAWN_ON_CRIME = 1
COP_FOLLOW_STEPS = 25      # cops this close follow you through doors

# --- Money, XP and jobs ---
MONEY_SPAWN_CHANCE_PER_SECOND = 0.01
MONEY_PICKUP_SIZE = 12
MONEY_VALUE = 5

XP_PER_KILL = 15
XP_PER_PICKUP = 3
XP_TO_LEVEL = 100

JOB_COOLDOWN = 50.5
ILLEGAL_JOB_COOLDOWN = 10.5

REST_COOLDOWN = 60       # seconds before you can sleep in a bed again
MEAL_PRICE = 15
MEAL_HEAL = 40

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
HIT_FLASH = (255, 120, 110)
