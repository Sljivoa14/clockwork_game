"""
cop.py
------
Cops. Without stars they walk their round and ignore you: only a crime
they can SEE gives you stars (crime.py). With stars:

    - a cop who sees you follows the shortest path to you, even through doors
    - a cop who doesn't see you walks to where you were last seen (if it's
      close enough to hear it on the radio) and searches around there
    - with one or two stars they try to arrest you (stand next to you and
      hold you); with more stars they use their batons

They go home once you have no stars left.
"""

import math

import combat
from data.police import RADIO_RANGE, SEARCH_RADIUS
from npc import NPC, NPC_PUNCH
from settings import (
    COP_SPEED, COP_PUNCH_DAMAGE, BUST_MAX_STARS, RIOT_STARS, ATTACK_DISTANCE, TILE_SIZE,
)
from world import tile_center

BATON = dict(NPC_PUNCH, name="BATON", damage=COP_PUNCH_DAMAGE, reach=14, knockback=120)


class Cop(NPC):
    is_cop = True

    def __init__(self, tile, rng, patrol=False):
        super().__init__(tile, "cop", rng, kind="cop")
        self.brave = True
        self.patrol = patrol        # a cop doing his round (not called for you)
        self.wait = 0
        self.gone_home = False
        self.move_set = dict(BATON)
        self.search_spot = None     # where we look for you when we lost you

    def scare(self, x, y):
        pass        # cops don't run

    def start_call(self, stars):
        pass        # cops don't need a phone

    def update(self, dt, game):
        for name in ("bubble_timer", "block_timer", "repath_timer"):
            value = getattr(self, name)
            if value > 0:
                setattr(self, name, max(0.0, value - dt))
        scene, player, stars = game.scene, game.player, game.crime.stars
        self.blocking = self.block_timer > 0
        if self.enemy and (not self.enemy.alive or self.distance_to(self.enemy) > 200):
            self.enemy = None

        if self.enemy and self.enemy is not player:
            self._fight(dt)                             # someone from your crew hit us
        elif stars > 0 and player.alive and game.crime.cop_sees(self, *self._target_point(player)):
            self.search_spot = None
            target = player.in_car or player
            reach = ATTACK_DISTANCE + (10 if player.in_car else 0)
            if self.distance_to(target) > reach:
                tile = (int(target.x // TILE_SIZE), int(target.y // TILE_SIZE))
                self._follow_path(tile, (target.x, target.y), scene, COP_SPEED, dt)
            else:
                self.steer(0, 0, dt)
                self.face(target.x - self.x, target.y - self.y)
                hard = 1.3 if stars >= RIOT_STARS else 1.0
                self.move_set["damage"] = round(COP_PUNCH_DAMAGE * hard)
                if stars > BUST_MAX_STARS and not player.in_car and self.attack_cooldown <= 0:
                    combat.start_move(self, self.move_set)
        elif stars > 0 and player.alive and self._search(game, dt):
            pass
        elif scene.exit_tile is not None and not self.patrol:
            # Inside a building and you're forgiven: walk out of the door
            self._follow_path(scene.exit_tile, tile_center(scene.exit_tile), scene, COP_SPEED * 0.6, dt)
            self.gone_home = self.tile() == scene.exit_tile
        elif scene.is_city:
            self._routine(dt, game)
        else:
            self.steer(0, 0, dt)
        self.move(dt, scene)

    @staticmethod
    def _target_point(player):
        target = player.in_car or player
        return target.x, target.y

    def _search(self, game, dt):
        """We lost you: go to where you were last seen and look around there.
        Returns False if that's too far away (we didn't hear it on the radio)."""
        seen = game.crime.last_seen
        scene = game.scene
        if seen is None or math.hypot(seen[0] - self.x, seen[1] - self.y) > RADIO_RANGE:
            return False
        if not scene.is_city:
            self._follow_path((int(seen[0] // TILE_SIZE), int(seen[1] // TILE_SIZE)), seen, scene, COP_SPEED, dt)
            return True
        if self.search_spot is None or math.hypot(self.search_spot[0] - seen[0], self.search_spot[1] - seen[1]) > SEARCH_RADIUS * TILE_SIZE * 1.5:
            self.search_spot = seen                       # first go to the spot itself
        spot_tile = (int(self.search_spot[0] // TILE_SIZE), int(self.search_spot[1] // TILE_SIZE))
        if self.tile() == spot_tile or math.hypot(self.search_spot[0] - self.x, self.search_spot[1] - self.y) < 10:
            near = (int(seen[0] // TILE_SIZE), int(seen[1] // TILE_SIZE))
            self.search_spot = tile_center(scene.random_walk_tile(self.rng, near, SEARCH_RADIUS))
            if self.rng.random() < 0.3:
                self.say("?", 1.0)
            return True
        self._follow_path(spot_tile, self.search_spot, scene, COP_SPEED * 0.8, dt)
        return True

    def _follow_path(self, goal_tile, goal_point, world, speed, dt):
        """Walk to the neighbour tile that is one step closer to the goal."""
        here = self.tile()
        distances = world.distances_to(*goal_tile, max_steps=45)
        if here == goal_tile or here not in distances:
            self.walk_toward(*goal_point, speed, dt)
            return
        # Compare whole tiles, not pixels, so the choice stays the same until
        # we enter a new tile (otherwise the cop wobbles back and forth)
        wide = abs(goal_tile[0] - here[0]) >= abs(goal_tile[1] - here[1])

        def sort_key(tile):
            sideways = tile[1] == here[1]
            return distances.get(tile, 99999), sideways != wide

        self.path = []
        nxt = min(world.neighbours(here), key=sort_key)
        self.walk_toward(*tile_center(nxt), speed, dt)
