"""
settings.py
-----------
All the "tunable knobs" for the game live here. Keeping constants in one
place means if you want to make the player faster, or the window bigger,
you change ONE number instead of hunting through every file.

5
"""

# --- Pixel art resolution ---
TILE_SIZE = 16          # every tile and the player sprite are 16x16 pixels
SCALE = 3                # we draw everything tiny, then blow it up by this
                         # factor so it looks like a chunky retro game

# --- "Camera" / internal resolution ---
# This is the size of the surface we actually draw the game onto.
# Think of it as the resolution of an old console.
VIEW_TILES_X = 20
VIEW_TILES_Y = 15
RENDER_WIDTH = VIEW_TILES_X * TILE_SIZE    # 320
RENDER_HEIGHT = VIEW_TILES_Y * TILE_SIZE   # 240

# --- Real window size shown on your screen ---
WINDOW_WIDTH = RENDER_WIDTH * SCALE        # 960
WINDOW_HEIGHT = RENDER_HEIGHT * SCALE      # 720

# --- World size (in tiles) ---
WORLD_WIDTH = 130
WORLD_HEIGHT = 100
BLOCK_SIZE = 12

# --- Misc ---
FPS = 60
MAX_DT = 0.05        # longest time step (seconds) one frame may simulate
PLAYER_SPEED = 1.5   # pixels per frame, at native (16px) resolution

#---NPC----
NPC_COUNT = 30
NPC_SPEED = 0.9
NPC_FLEE_SPEED = 2

#---COMBAT---
ATTACK_DURATION= 0.3
ATTACK_REACH_MELEE = 5
ATTACK_REACH_GUN = 30
ATTACK_COOLDOWN = 0.25
SWORD_DAMAGE = 35    # NPCs have 70 HP, so two hits kill


# --- Colors (used for things we don't load as images, e.g. background) ---
BLACK = (0, 0, 0)
RED_FLASH = (220, 60, 60)

#Player health
PLAYER_MAX_HP   = 100
NPC_CONTACT_DAMAGE = 8

#WANTED 
WANTED_MAX = 5
WANTED_DECAY_TIME = 8.2

#GUN
BULLET_SPEED = 6         # must be faster than NPC_FLEE_SPEED, or bullets never catch them
BULLET_DAMAGE= 40
BULLET_MAX_RANGE = 220  

# Backward-compatible aliases kept 
NPC_CONACT_DAMAGE = NPC_CONTACT_DAMAGE
BULLET_MQX_RANGE = BULLET_MAX_RANGE

# --- Money, XP, jobs, and cops ---
MONEY_SPAWN_CHANCE_PER_SECOND = 0.01
MONEY_PICKUP_SIZE = 8
MONEY_VALUE = 5
MONEY_COLOR = (80, 220, 80)

XP_PER_KILL = 15
XP_PER_PICKUP = 3
XP_TO_LEVEL = 100
XP_BAR_WIDTH = 100
XP_BAR_HEIGHT = 8
XP_BAR_COLOR = (50, 220, 80)

JOB_COOLDOWN = 50.5
ILLEGAL_JOB_COOLDOWN = 10.5

COP_SPEED = 1.4
COP_LEAVE_DISTANCE = 220   # with 0 stars, cops this far away (off screen) disappear
COP_SPAWN_MAX_STEPS = 30   # new cops start at most this many tiles' walk from you
COP_CONTACT_DAMAGE_CD = 0.35
COP_SPAWN_ON_CRIME = 1
