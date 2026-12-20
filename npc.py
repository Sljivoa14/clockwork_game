"""
npc.py
------
Civilians. They stroll along the sidewalks, run away from danger, and a few
brave ones fight back when your wanted level is high enough.

NPCs always walk from the middle of one tile to the middle of the next one.
That keeps them from scraping along walls.
"""

import math

from actor import Actor
from settings import (
    TILE_SIZE, FPS, NPC_MAX_HP, NPC_SPEED, NPC_FLEE_SPEED, NPC_CHASE_SPEED,
    NPC_BRAVE_CHANCE, NPC_CONTACT_DAMAGE_CD, CHASE_WANTED, CHASE_RANGE,
    ATTACK_DISTANCE,
)


def tile_center(tile):
    """Where an actor's feet go to stand in the middle of a tile."""
    return tile[0] * TILE_SIZE + TILE_SIZE / 2, tile[1] * TILE_SIZE + 10


class NPC(Actor):
    is_cop = False

    def __init__(self, tile, char_id, rng, stays=False):
        super().__init__(*tile_center(tile), char_id)
        self.rng = rng
        self.stays = stays                  # shopkeepers stay at their counter
        self.brave = rng.random() < NPC_BRAVE_CHANCE
        self.hp = NPC_MAX_HP
        self.target = tile                  # the tile we're walking to
        self.heading = (0, 1)               # the direction we came from
        self.idle_timer = rng.uniform(0, 2)
        self.flee_timer = 0.0
        self.contact_dmg_timer = 0.0        # time until it can hurt you again
        self.wants_to_damage_player = False

    def take_hit(self, damage):
        self.hp -= damage
        self.hit_flash_timer = 0.12
        if self.hp <= 0:
            self.alive = False
        else:
            self.flee_timer = 3.0

    def scare(self):
        """Something violent happened nearby."""
        if not self.brave:
            self.flee_timer = max(self.flee_timer, self.rng.uniform(2.0, 4.0))

    def update(self, dt, world, player, wanted_level):
        self.contact_dmg_timer = max(0, self.contact_dmg_timer - dt)
        self.flee_timer = max(0, self.flee_timer - dt)

        distance = self.distance_to(player)
        attacking = (self.brave and self.flee_timer <= 0
                     and wanted_level >= CHASE_WANTED and distance < CHASE_RANGE)
        if self.flee_timer > 0:
            self._flee(dt, world, player)
        elif attacking:
            self.walk_toward(player.x, player.y, NPC_CHASE_SPEED, dt)
        else:
            self.wander(dt, world, NPC_SPEED)
        self.move(dt, world)
        self.try_to_hurt(player, attacking, NPC_CONTACT_DAMAGE_CD)

    # ── Building blocks, also used by cop.py ──────────────────────────────────

    def walk_toward(self, x, y, speed, dt):
        """Walk straight to a point. Returns True when we're there."""
        dx, dy = x - self.x, y - self.y
        distance = math.hypot(dx, dy)
        if distance < 2:
            self.steer(0, 0, dt)
            return True
        pace = speed * FPS * min(1, distance / 4 + 0.3)    # slow down at the end
        self.steer(dx / distance * pace, dy / distance * pace, dt)
        self.face(dx, dy)
        return False

    def wander(self, dt, world, speed):
        if self.idle_timer > 0 or self.stays:
            self.idle_timer -= dt
            self.steer(0, 0, dt)
            return
        # Got pushed off course? Start again from where we are.
        here = self.tile()
        if abs(here[0] - self.target[0]) + abs(here[1] - self.target[1]) > 1:
            self.target = here
        if self.walk_toward(*tile_center(self.target), speed, dt):
            if self.rng.random() < 0.04:
                self.idle_timer = self.rng.uniform(0.8, 2.5)
            self._pick_next_tile(world)

    def _pick_next_tile(self, world):
        """Prefer sidewalks and walking straight on, avoid turning around."""
        x, y = self.target
        options = world.neighbours((x, y))
        if not options:
            return
        weights = []
        for nx, ny in options:
            weight = world.walk_weight((nx, ny))
            if (nx - x, ny - y) == self.heading:
                weight *= 6
            elif (x - nx, y - ny) == self.heading:
                weight *= 0.1
            weights.append(weight)
        self.target = self.rng.choices(options, weights)[0]
        self.heading = (self.target[0] - x, self.target[1] - y)

    def _flee(self, dt, world, player):
        """Run to whichever tile next to us is the farthest from the player."""
        here = self.tile()
        px, py = player.tile()
        # A little bonus for going straight on, so we don't zigzag
        def how_good(tile):
            same_way = (tile[0] - here[0], tile[1] - here[1]) == self.heading
            return math.hypot(tile[0] - px, tile[1] - py) + (0.3 if same_way else 0)

        options = world.neighbours(here)
        if options:
            best = max(options, key=how_good)
            self.heading = (best[0] - here[0], best[1] - here[1])
            self.target = best
            self.walk_toward(*tile_center(best), NPC_FLEE_SPEED, dt)
        else:
            self.steer(0, 0, dt)

    def try_to_hurt(self, player, attacking, cooldown):
        self.wants_to_damage_player = False
        if attacking and self.contact_dmg_timer <= 0 and self.distance_to(player) < ATTACK_DISTANCE:
            self.contact_dmg_timer = cooldown
            self.wants_to_damage_player = True
            self.face(player.x - self.x, player.y - self.y)
            self.push(player.x - self.x, player.y - self.y, 50)    # throws a punch
