"""
data/weapons.py
---------------
Everything you can fight with. There are no guns in this game: ultras
fight with fists, boots and whatever they can carry.

WEAPON fields
    name       : shown in the shop and the HUD
    damage     : health taken from whoever gets hit (people have 70)
    reach      : pixels in front of you that the hit covers
    swing      : seconds one swing takes
    cooldown   : seconds before you can swing again
    knockback  : how hard the hit pushes people away
    stamina    : stamina one swing costs
    price      : what the gear shop asks for it (before the country's prices)
    durability : hits before it breaks, or None if it never breaks
    image      : the picture in assets/items, None for bare hands
    grip       : the point of the picture that sits in the hand
    illegal    : cops give you a star if they see you carrying it in your hand
    combo      : damage of each hit in a combo (tap attack again in time).
                 [1.0, 1.0, 1.6] = jab, jab, and a big third hit (the FINISHER)
    flinch     : seconds someone you hit is staggered (can't attack)
    hitstop    : seconds the game freezes when you land a hit (makes it feel heavy)
    sound      : the sound of a hit (sound.py)

The HEAVY attack (F / right click) is a kick with your fists, or a slow power
swing with a weapon (see HEAVY): it hits harder and breaks blocks, but you
can be hit out of it while you wind up.

To add a weapon: add it here, draw it in assets_gen.py (make_items) and run
`python assets_gen.py`. The gear shop sells everything with a price.
"""

WEAPONS = {
    "fists": {"name": "FISTS", "damage": 13, "reach": 11, "swing": 0.18, "cooldown": 0.26,
              "knockback": 90, "stamina": 4, "price": 0, "durability": None,
              "image": None, "grip": (0, 0), "illegal": False,
              "combo": [1.0, 1.0, 1.7], "flinch": 0.2, "hitstop": 0.035, "sound": "punch"},
    "belt": {"name": "BELT", "damage": 16, "reach": 20, "swing": 0.26, "cooldown": 0.38,
             "knockback": 80, "stamina": 6, "price": 25, "durability": None,
             "image": "belt", "grip": (2, 2), "illegal": False,
             "combo": [1.0, 1.4], "flinch": 0.22, "hitstop": 0.04, "sound": "whip"},
    "stick": {"name": "STICK", "damage": 20, "reach": 19, "swing": 0.28, "cooldown": 0.42,
              "knockback": 130, "stamina": 7, "price": 20, "durability": 14,
              "image": "stick", "grip": (2, 1.5), "illegal": False,
              "combo": [1.0, 1.35], "flinch": 0.28, "hitstop": 0.05, "sound": "whack"},
    "bottle": {"name": "BOTTLE", "damage": 28, "reach": 13, "swing": 0.22, "cooldown": 0.4,
               "knockback": 120, "stamina": 5, "price": 6, "durability": 2,
               "image": "bottle", "grip": (2, 2), "illegal": False,
               "combo": [1.0], "flinch": 0.4, "hitstop": 0.06, "sound": "glass"},
    "knuckles": {"name": "BRASS KNUCKLES", "damage": 21, "reach": 11, "swing": 0.17, "cooldown": 0.26,
                 "knockback": 130, "stamina": 4, "price": 60, "durability": None,
                 "image": "knuckles", "grip": (3, 2.5), "illegal": True,
                 "combo": [1.0, 1.0, 1.6], "flinch": 0.25, "hitstop": 0.045, "sound": "punch"},
    "bat": {"name": "BASEBALL BAT", "damage": 32, "reach": 23, "swing": 0.34, "cooldown": 0.56,
            "knockback": 210, "stamina": 10, "price": 90, "durability": None,
            "image": "bat", "grip": (2, 2), "illegal": True,
            "combo": [1.0], "flinch": 0.4, "hitstop": 0.07, "sound": "whack"},
}
WEAPON_ORDER = ["fists", "belt", "stick", "bottle", "knuckles", "bat"]

# A kick (the heavy attack with fists): slower than a punch, but it hurts
# more, pushes people far away and breaks their guard
KICK = {"name": "KICK", "damage": 20, "reach": 15, "swing": 0.36, "cooldown": 0.6,
        "knockback": 230, "stamina": 14, "flinch": 0.45, "hitstop": 0.07, "sound": "heavy"}

# A power swing with a weapon (the heavy attack while armed): the weapon's
# numbers multiplied by these
HEAVY = {"damage": 1.6, "swing": 1.7, "cooldown": 1.4, "knockback": 1.5, "stamina": 2.0,
         "flinch": 1.6, "hitstop": 1.5}

# The part of a swing that can hurt (0 = start, 1 = end). A heavy attack
# winds up first, so it hurts later.
LIGHT_ACTIVE = (0.25, 0.8)
HEAVY_ACTIVE = (0.5, 0.85)

# Combos: press attack again within this many seconds after a swing ends
COMBO_WINDOW = 0.45
# Pressing attack a little before you're ready still counts (feels responsive)
INPUT_BUFFER = 0.18

# Blocking (hold the block key) takes this part of the damage away, if the
# hit comes from the front. Every blocked hit costs some stamina.
BLOCK_REDUCTION = 0.75
BLOCK_STAMINA = 8
# A heavy attack on someone who blocks does this much more to their stamina,
# and lets this part of the damage through
GUARD_BREAK_STAMINA = 3.0
GUARD_BREAK_DAMAGE = 0.5
GUARD_BREAK_STUN = 0.6

# PARRY: start blocking just before a hit lands (this many seconds before) and
# you take nothing, and the attacker is stunned for PARRY_STUN seconds
PARRY_WINDOW = 0.2
PARRY_STUN = 0.8

# The dodge roll: a quick dash during which nothing can hit you
DODGE = {"speed": 230, "time": 0.28, "cooldown": 0.8, "stamina": 22}

# What other people fight with
NPC_PUNCH = {"name": "PUNCH", "damage": 7, "reach": 12, "swing": 0.25, "cooldown": 0.85,
             "knockback": 90, "stamina": 0, "flinch": 0.14, "hitstop": 0.02, "sound": "punch"}
# Ultras sometimes wind up a big swing: you see a "!" above them. Dodge it,
# parry it, or hit them first to stop it.
NPC_HEAVY = {"name": "HAYMAKER", "damage": 13, "reach": 14, "swing": 0.6, "cooldown": 1.3,
             "knockback": 200, "stamina": 0, "flinch": 0.35, "hitstop": 0.05, "sound": "heavy",
             "heavy": True}
NPC_HEAVY_CHANCE = 0.22      # how often an ultra (or a cop) goes for the big one
