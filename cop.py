"""
cop.py
------
Cops show up when you commit crimes. They follow the shortest path to you,
even through doors, and go home once you have no stars left.
"""

from npc import NPC, tile_center
from settings import COP_SPEED, COP_CONTACT_DAMAGE_CD


class Cop(NPC):
    is_cop = True

    def __init__(self, tile, rng):
        super().__init__(tile, "cop", rng)
        self.idle_timer = 0
        self.gone_home = False

    def scare(self):
        pass        # cops don't run

    def take_hit(self, damage):
        super().take_hit(damage)
        self.flee_timer = 0

    def update(self, dt, world, player, wanted_level):
        self.contact_dmg_timer = max(0, self.contact_dmg_timer - dt)
        chasing = wanted_level > 0    # no stars = forgiven
        if chasing:
            self._follow_path(player.tile(), (player.x, player.y), world, COP_SPEED, dt)
        elif world.exit_tile is not None:
            # Inside a building: walk out of the door
            self._follow_path(world.exit_tile, tile_center(world.exit_tile), world, COP_SPEED * 0.6, dt)
            self.gone_home = self.tile() == world.exit_tile
        else:
            self.wander(dt, world, COP_SPEED * 0.5)
        self.move(dt, world)
        self.try_to_hurt(player, chasing, COP_CONTACT_DAMAGE_CD)

    def _follow_path(self, goal_tile, goal_point, world, speed, dt):
        """Walk to the neighbour tile that is one step closer to the goal."""
        here = self.tile()
        distances = world.distances_to(*goal_tile)
        if here == goal_tile or here not in distances:
            self.walk_toward(*goal_point, speed, dt)
            return
        # Compare whole tiles, not pixels, so the choice stays the same until
        # we enter a new tile (otherwise the cop wobbles back and forth)
        wide = abs(goal_tile[0] - here[0]) >= abs(goal_tile[1] - here[1])

        def sort_key(tile):
            sideways = tile[1] == here[1]
            return distances.get(tile, 99999), sideways != wide

        self.target = min(world.neighbours(here), key=sort_key)
        self.walk_toward(*tile_center(self.target), speed, dt)
