"""
cop.py file
-
COP NPC behavior. cop appears when we did crimes (hurt npcs, and more will be added).
"""

import pygame
from npc import NPC
from settings import (
    TILE_SIZE,
    COP_SPEED,
    COP_CHASE_RANGE,
    COP_CONTACT_DAMAGE_CD,

)

class Cop(NPC):
    def __init__(self, x, y, sprite_path, rng):
        super().__init__(x, y, sprite_path, rng)
        self.is_cop = True
        self.speed = COP_SPEED
        self.chase_range = COP_CHASE_RANGE
        self.contact_damage_cd  = COP_CONTACT_DAMAGE_CD

    def _chase_step(self, world, player_rect):
        """Return (dx, dy) in pixels: this frame's step toward the player."""
        my_cx = self.x + TILE_SIZE / 2
        my_cy = self.y + TILE_SIZE / 2
        tx, ty = int(my_cx // TILE_SIZE), int(my_cy // TILE_SIZE)
        player_tile = (player_rect.centerx // TILE_SIZE, player_rect.centery // TILE_SIZE)

        gap_x = player_rect.centerx - my_cx
        gap_y = player_rect.centery - my_cy
        horizontal_first = abs(gap_x) >= abs(gap_y)

        distances = world.distances_to(*player_tile)
        if (tx, ty) != player_tile and (tx, ty) in distances:
            # Follow the path: pick a neighbour tile that is one step closer
            sideways = [(1, 0), (-1, 0)]
            updown = [(0, 1), (0, -1)]
            # Compare whole tiles, not pixels, so the choice stays the same until
            # the cop enters a new tile (otherwise it wobbles back and forth)
            wide = abs(player_tile[0] - tx) >= abs(player_tile[1] - ty)
            options = sideways + updown if wide else updown + sideways
            for step_x, step_y in options:
                if distances.get((tx + step_x, ty + step_y), 99999) < distances[(tx, ty)]:
                    break
            gap_x = (tx + step_x) * TILE_SIZE - self.x
            gap_y = (ty + step_y) * TILE_SIZE - self.y
            # Line up with the tile first, so we don't catch on corners
            if step_x != 0:
                horizontal_first = gap_y == 0
            else:
                horizontal_first = gap_x != 0

        # Move along one axis, without overshooting the goal
        if horizontal_first:
            return max(-self.speed, min(self.speed, gap_x)), 0
        return 0, max(-self.speed, min(self.speed, gap_y))

    def update(self, dt, world, player_rect, wanted_level):
        if not self.alive:
            return
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= dt
        if self.contact_dmg_timer > 0:
            self.contact_dmg_timer -= dt

        px, py = player_rect.centerx, player_rect.centery
        my_cx = self.x + TILE_SIZE / 2
        my_cy = self.y + TILE_SIZE / 2
        dist = ((my_cx - px)**2 + (my_cy - py)**2) ** 0.5 
        chasing = wanted_level > 0 or dist < self.chase_range

        if chasing:
            dx, dy = self._chase_step(world, player_rect)
        else:
            self.move_timer  -= dt
            if self.move_timer <= 0:
                self._pick_direction()
            dx = self.direction[0] * self.speed * 0.5
            dy = self.direction[1] * self.speed * 0.5

        moving = (dx, dy) != (0, 0)
        if dx < 0:
            self.facing_left = True
        elif dx > 0:
            self.facing_left = False

        if dx != 0:
            r = pygame.Rect(int(self.x + dx), int(self.y), self.width, self.height)
            if not world.rect_collides(r): 
                self.x += dx
            else:
                self._pick_direction()

        if dy != 0:
            r = pygame.Rect(int(self.x), int(self.y + dy), self.width, self.height)
            if not world.rect_collides(r):
                self.y += dy
            else:
                self._pick_direction()

        if chasing and self.contact_dmg_timer <= 0  and self.get_rect().colliderect(player_rect):
            self.contact_dmg_timer = self.contact_damage_cd
            self._wants_to_damage_player = True
        else:
            self._wants_to_damage_player = False

        self._update_animation(dt, moving)

    def take_hit(self, damage = 34):
        self.hp -= damage
        self.hit_flash_timer = 0.15
        if self.hp <= 0:
            self.alive = False


