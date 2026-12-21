"""
combat.py
---------
The rules of a street fight, shared by the player and everybody else.
All the numbers are in data/weapons.py.

A move (a jab, a kick, a bat swing) is a dictionary. Doing a move:

    1. start_move()  : the swing starts, the cooldown starts
    2. while the swing is in its ACTIVE part, everything inside attack_rect()
       gets hit, but each person only once per swing. A HEAVY move winds up
       first, so its active part comes later (and you can be hit out of it).
    3. hit()         : dodge, parry, block, guard break, damage, knockback
                       and the stagger ("flinch") of whoever got hit

What a hit can be:
    dodged       the target was rolling: nothing happens
    parried      the target started blocking just in time: no damage and
                 the ATTACKER is stunned
    blocked      less damage, costs the target stamina
    guard_break  a heavy hit on a block: the guard breaks, the target is stunned
    hit          full damage, the target staggers and gets pushed away
"""

import math

import pygame

from data.weapons import (
    WEAPONS, KICK, HEAVY, LIGHT_ACTIVE, HEAVY_ACTIVE, BLOCK_REDUCTION, BLOCK_STAMINA,
    GUARD_BREAK_STAMINA, GUARD_BREAK_DAMAGE, GUARD_BREAK_STUN, PARRY_WINDOW, PARRY_STUN,
)
from settings import HURT_STUN


def light_move(weapon_id, step=0):
    """Hit number `step` of a weapon's combo (0 = the first)."""
    weapon = WEAPONS[weapon_id]
    combo = weapon["combo"]
    step = step % len(combo)
    finisher = len(combo) > 1 and step == len(combo) - 1
    move = dict(weapon)
    move["damage"] = round(weapon["damage"] * combo[step])
    move["step"], move["finisher"], move["heavy"] = step, finisher, False
    move["weapon"] = weapon_id
    if finisher:                           # the last hit of a combo: big and slow
        move["knockback"] = round(weapon["knockback"] * 1.8)
        move["flinch"] = weapon["flinch"] * 1.8
        move["hitstop"] = weapon["hitstop"] * 1.6
        move["cooldown"] = weapon["cooldown"] * 1.5
    return move


def heavy_move(weapon_id):
    """The heavy attack: a kick with bare hands, a power swing with a weapon."""
    if WEAPONS[weapon_id]["image"] is None:
        move = dict(KICK)
    else:
        weapon = WEAPONS[weapon_id]
        move = dict(weapon)
        for key, times in HEAVY.items():
            move[key] = weapon[key] * times
        move["damage"] = round(move["damage"])
        move["name"] = "POWER " + weapon["name"]
    move["heavy"], move["finisher"], move["step"] = True, False, 0
    move["weapon"] = weapon_id
    return move


def start_move(actor, move):
    """Start a fight move. Returns False if the actor isn't ready yet."""
    if actor.attack_cooldown > 0 or actor.stun_timer > 0 or actor.dodge_timer > 0:
        return False
    actor.attack = move
    actor.attack_timer = move["swing"]
    actor.attack_cooldown = move["cooldown"]
    actor.hit_this_swing = []
    dx, dy = actor.facing_vector()
    lean = 25 if move.get("heavy") else 40
    actor.push(dx, dy, lean)                  # lean into it
    return True


def progress(actor):
    """How far the current swing is: 0 at the start, 1 at the end."""
    return 1 - actor.attack_timer / actor.attack["swing"]


def winding_up(actor):
    """True while a heavy move is still being wound up (before it hurts)."""
    return bool(actor.attack) and actor.attack.get("heavy") and progress(actor) < HEAVY_ACTIVE[0]


def move_is_active(actor):
    """True during the part of the swing that can hurt."""
    if not actor.attack:
        return False
    start, end = HEAVY_ACTIVE if actor.attack.get("heavy") else LIGHT_ACTIVE
    return start <= progress(actor) <= end


def attack_rect(actor):
    """The area the current move reaches, starting at the feet."""
    reach = actor.attack["reach"]
    x, y = math.floor(actor.x), math.floor(actor.y)
    if actor.facing == "right":
        return pygame.Rect(x, y - 13, reach + 5, 18)
    if actor.facing == "left":
        return pygame.Rect(x - reach - 5, y - 13, reach + 5, 18)
    if actor.facing == "up":
        return pygame.Rect(x - 8, y - 11 - reach, 16, reach + 8)
    return pygame.Rect(x - 8, y - 4, 16, reach + 4)


def faces_toward(actor, x, y):
    """Is the actor looking roughly at this point?"""
    dx, dy = actor.facing_vector()
    to_x, to_y = x - actor.x, y - actor.y
    length = math.hypot(to_x, to_y) or 1
    return (dx * to_x + dy * to_y) / length > 0.3


def stagger(actor, seconds):
    """Staggered: can't attack for a moment, and a swing being made stops."""
    actor.stun_timer = max(actor.stun_timer, seconds)
    actor.attack = None


def hit(attacker, target, damage, move):
    """
    Hit someone with a move. Returns (result, damage done); result is one of
    "dodged", "parried", "blocked", "guard_break" or "hit" (see the top).
    """
    if target.dodge_timer > 0:
        return "dodged", 0
    knockback = move["knockback"]
    heavy = move.get("heavy", False)
    guarding = target.blocking and faces_toward(target, attacker.x, attacker.y)
    if guarding and getattr(target, "can_parry", False) and target.block_age <= PARRY_WINDOW:
        stagger(attacker, PARRY_STUN)
        attacker.push(attacker.x - target.x, attacker.y - target.y, 120)
        return "parried", 0
    result = "hit"
    if guarding:
        cost = BLOCK_STAMINA * (GUARD_BREAK_STAMINA if heavy else 1)
        stamina = getattr(target, "stamina", None)
        if stamina is not None:
            target.stamina = max(0, stamina - cost)
        broken = heavy and (stamina is None or target.stamina == 0 or target.stamina < cost)
        if broken:
            damage = round(damage * GUARD_BREAK_DAMAGE)
            target.blocking = False
            if hasattr(target, "block_timer"):
                target.block_timer = 0.0
            stagger(target, GUARD_BREAK_STUN)
            result = "guard_break"
        else:
            damage = round(damage * (1 - BLOCK_REDUCTION))
            knockback *= 0.35
            result = "blocked"
            if stamina is not None and target.stamina == 0:
                target.blocking = False          # out of breath: the guard drops
    target.take_damage(damage)
    target.push(target.x - attacker.x, target.y - attacker.y, knockback)
    if result == "hit":
        flinch = move.get("flinch", 0.15)
        if knockback > 150:
            flinch = max(flinch, HURT_STUN)
        stagger(target, flinch)
    return result, damage
