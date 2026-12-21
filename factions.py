"""
factions.py
-----------
Who fights whom. The numbers and lists are in data/factions.py.

Every ultra belongs to a club. You and your crew belong to your club. Two
clubs are ALLIES (the same club, or friends), HOSTILE (rivals, or two clubs
of the same city) or NEUTRAL.

    - hostile ultras can fight each other: NPCs against NPCs too, not only
      against you, so a street fight becomes a real group brawl. But it is
      rare (one at a time, with long calm breaks): life is mostly normal
    - rival ultras come for you only in their own streets (TURF_ONLY)
    - whoever gets into a fight calls their friends close by (BACKUP)
    - a fighter picks the closest enemy, but people who are already being
      beaten up by others count as farther away: the fight spreads out
    - at an organized clash (and a raid) both firms are there to fight, so
      even neutral clubs go at each other
    - inside the stadium nobody fights
"""

from data.clubs import CLUBS
from data.factions import (
    FRIENDSHIPS, SIGHT, BACKUP_RANGE, GANG_LIMIT, NEXT_TARGET_RANGE, CROWD_PENALTY,
    STREET_FIGHT_CHANCE, STREET_FIGHT_COOLDOWN, TURF_ONLY,
)

FRIENDS = {frozenset(pair) for pair in FRIENDSHIPS}
FIGHTERS = ("ultra", "capo")


def relation(a, b):
    """"ally", "hostile" or "neutral": how the ultras of two clubs get along."""
    if a is None or b is None:
        return "neutral"
    if a == b or frozenset((a, b)) in FRIENDS:
        return "ally"
    if CLUBS[a]["rival"] == b or CLUBS[b]["rival"] == a:
        return "hostile"
    if CLUBS[a]["city"] == CLUBS[b]["city"]:
        return "hostile"
    return "neutral"


def side(person, game):
    """The club someone fights for, or None."""
    if person is game.player or getattr(person, "leader", None) is game.player:
        return game.club
    if getattr(person, "kind", None) in FIGHTERS:
        return person.club
    return None


def no_fighting_here(game):
    return game.stadium is not None and game.scene is game.stadium


def hostile(npc, other, game):
    """Would this ultra fight `other` right now?"""
    if other is npc or not other.alive or no_fighting_here(game):
        return False
    if getattr(other, "in_car", None) or getattr(other, "is_cop", False):
        return other in npc.grudges and not getattr(other, "in_car", None)
    if other in npc.grudges:
        return True
    mine, theirs = npc.club, side(other, game)
    if mine is None or theirs is None:
        return False
    rel = relation(mine, theirs)
    if rel == "ally":
        return False
    organized = npc.clash or npc.raid
    if other is game.player:
        return organized or game.player.wearing_colors()
    if getattr(other, "leader", None) is game.player:        # your crew
        return organized or rel == "hostile" and (other.kind in FIGHTERS or game.player.wearing_colors())
    if organized and (other.clash or other.raid):           # both firms came to fight
        return True
    return rel == "hostile"


def attackers(game):
    """How many people go for each person right now: {id(person): count}."""
    counts = {}
    for n in game.scene.npcs:
        if n.enemy is not None and n.alive:
            counts[id(n.enemy)] = counts.get(id(n.enemy), 0) + 1
    return counts


def everybody(game):
    people = [n for n in game.scene.npcs if n.alive]
    if game.player.alive and not game.player.in_car:
        people.append(game.player)
    return people


def choose_target(npc, game, radius=NEXT_TARGET_RANGE, counts=None):
    """
    The best person for this ultra to fight, or None: close, and not
    already beaten up by many others.
    """
    if counts is None:
        counts = attackers(game)
    best, best_score = None, None
    for other in everybody(game):
        distance = npc.distance_to(other)
        if distance > radius or not hostile(npc, other, game):
            continue
        busy = counts.get(id(other), 0) - (1 if npc.enemy is other else 0)
        if busy >= GANG_LIMIT:
            continue
        score = distance + CROWD_PENALTY * busy
        if best_score is None or score < best_score:
            best, best_score = other, score
    return best


def look_for_trouble(npc, game):
    """
    An ultra looks around (every few tenths of a second, see NPC.update).
    Returns True if he starts a fight.
    """
    if npc.stays or npc.leader or no_fighting_here(game):
        return False
    organized = npc.clash or npc.raid
    if getattr(npc, "peaceful", False) and not organized:      # on the way to the match
        return False
    target = choose_target(npc, game, SIGHT)
    if target is None:
        return False
    if target is game.player:
        their_turf = game.scene.is_city and game.scene.zone_of(game.player.tile()) == npc.club
        if organized or target in npc.grudges or (
                (their_turf or not TURF_ONLY) and (npc.brave or game.friends_nearby(npc) >= 1)):
            npc.say("OI!", 1.0)
            npc.fight(target)
            game.rivals_spotted_you(npc)
            return True
        if npc.rng.random() < 0.1:
            npc.say(npc.rng.choice(("WRONG COLORS, MATE", "NOT HERE...", "WE SEE YOU")), 1.5)
        return False
    if organized or target in npc.grudges:
        start = True
    else:
        # Two groups that hate each other met by chance: usually just stares
        # and words. Only once in a while it really kicks off.
        start = (game.time >= getattr(game, "street_fight_ready", 0.0)
                 and npc.rng.random() < STREET_FIGHT_CHANCE)
        if start:
            game.street_fight_ready = game.time + STREET_FIGHT_COOLDOWN
        elif npc.rng.random() < 0.04:
            npc.say(npc.rng.choice(("WHAT ARE YOU LOOKING AT?", "LATER...", "YOUR TIME WILL COME")), 1.5)
    if start:
        npc.say("OI!", 1.0)
        npc.fight(target)
        call_backup(game, npc.club, npc.x, npc.y)
        if side(target, game) == game.club:
            game.crew_join_fight(npc)
        return True
    return False


def call_backup(game, club, x, y, radius=BACKUP_RANGE):
    """Friends of `club` close to (x, y) who aren't busy join the fight."""
    if club is None or no_fighting_here(game):
        return
    counts = attackers(game)
    for friend in game.scene.npcs:
        if friend.enemy or not friend.alive or friend.stays or friend.leader \
                or friend.kind not in FIGHTERS or relation(friend.club, club) != "ally":
            continue
        if abs(friend.x - x) > radius or abs(friend.y - y) > radius:
            continue
        target = choose_target(friend, game, radius + 60, counts)
        if target is not None:
            friend.fight(target)
            counts[id(target)] = counts.get(id(target), 0) + 1
            if friend.rng.random() < 0.3:
                friend.say(friend.rng.choice(("COME ON!", "LET'S GO!", "OI!")), 1.0)


def next_target(npc, old, game):
    """npc's opponent went down or got away: who's next? (None: the fight is over.)"""
    if npc.is_cop or no_fighting_here(game):
        return None
    if npc.leader is game.player:              # a crew member helps the others
        enemies = [h for h in game.hostiles() if h.distance_to(npc) < NEXT_TARGET_RANGE]
        return min(enemies, key=npc.distance_to) if enemies else None
    if npc.kind in FIGHTERS:
        return choose_target(npc, game)
    return None
