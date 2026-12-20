"""
actor.py
--------
Everything the player, civilians and cops have in common: a position,
momentum, bumping into walls, being pushed, and the walking animation.

x, y is the point between the feet. That makes it easy to tell who stands
in front of whom: the one with the bigger y is drawn later, so on top.
"""

import math

import pygame

from settings import (
    TILE_SIZE, ACCELERATION, FRICTION, KNOCKBACK_FADE, HIT_FLASH,
)
from sprites import load_character, tinted

FOOT_WIDTH, FOOT_HEIGHT = 10, 8     # only the feet bump into walls
STRIDE = 9                          # pixels walked per animation frame
WALK_CYCLE = (1, 0, 2, 0)           # step, stand, other step, stand


class Actor:
    def __init__(self, x, y, char_id):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0             # walking speed, pixels per second
        self.push_x = self.push_y = 0.0     # knockback, wears off quickly
        self.facing = "down"
        self.frames = load_character(char_id)
        self.walked = 0.0                   # distance, for the animation
        self.hit_flash_timer = 0.0
        self.alive = True

    # ── Where am I? ───────────────────────────────────────────────────────────

    def get_rect(self):
        """The box around the feet, used for walls."""
        return pygame.Rect(math.floor(self.x) - FOOT_WIDTH // 2,
                           math.floor(self.y) - FOOT_HEIGHT + 2,
                           FOOT_WIDTH, FOOT_HEIGHT)

    def hit_rect(self):
        """The box that knives and bullets have to touch."""
        return pygame.Rect(math.floor(self.x) - 6, math.floor(self.y) - 11, 12, 16)

    def tile(self):
        center_x, center_y = self.get_rect().center
        return center_x // TILE_SIZE, center_y // TILE_SIZE

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)

    # ── Movement ──────────────────────────────────────────────────────────────

    def steer(self, want_x, want_y, dt):
        """
        Change speed gradually toward the wanted speed (pixels per second).
        This is what gives people weight: they speed up and slide to a stop.
        """
        stopping = want_x == 0 and want_y == 0
        # 1 - e^(-rate * dt) gives the same feeling at any frame rate
        blend = 1 - math.exp(-(FRICTION if stopping else ACCELERATION) * dt)
        self.vx += (want_x - self.vx) * blend
        self.vy += (want_y - self.vy) * blend

    def push(self, dir_x, dir_y, strength):
        """Knock this actor in a direction."""
        length = math.hypot(dir_x, dir_y) or 1
        self.push_x += dir_x / length * strength
        self.push_y += dir_y / length * strength

    def move(self, dt, world):
        """Move by the current speed, sliding along walls."""
        step_x = (self.vx + self.push_x) * dt
        step_y = (self.vy + self.push_y) * dt
        old_x, old_y = self.x, self.y
        # Split big moves into small steps, so nobody can skip over a wall
        steps = max(1, math.ceil(max(abs(step_x), abs(step_y)) / 4))
        for _ in range(steps):
            if not self.move_by(step_x / steps, 0, world):
                self.vx = self.push_x = step_x = 0
            if not self.move_by(0, step_y / steps, world):
                self.vy = self.push_y = step_y = 0

        fade = math.exp(-KNOCKBACK_FADE * dt)
        self.push_x *= fade
        self.push_y *= fade
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= dt

        # The legs follow the distance really walked, so feet don't slide
        if math.hypot(self.vx, self.vy) > 12:
            self.walked += math.hypot(self.x - old_x, self.y - old_y)
        else:
            self.walked = 0.0

    def move_by(self, dx, dy, world):
        """Try to move. Returns False (and stays put) if a wall is in the way."""
        if dx == 0 and dy == 0:
            return True
        self.x += dx
        self.y += dy
        if world.rect_collides(self.get_rect()):
            self.x -= dx
            self.y -= dy
            return False
        return True

    def face(self, dx, dy):
        """Look in the direction that is the strongest."""
        if abs(dx) > abs(dy):
            self.facing = "right" if dx > 0 else "left"
        elif dy != 0:
            self.facing = "down" if dy > 0 else "up"

    # ── Drawing ───────────────────────────────────────────────────────────────

    def current_frame(self, armed=False):
        column = 0
        if self.walked > 0:
            column = WALK_CYCLE[int(self.walked / STRIDE) % len(WALK_CYCLE)]
        image = self.frames[(self.facing, column + (3 if armed else 0))]
        if self.hit_flash_timer > 0:
            image = tinted(image, HIT_FLASH)
        return image

    def draw_shadow(self, surface, sx, sy):
        shadow = pygame.Surface((14, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (20, 10, 40, 80), shadow.get_rect())
        surface.blit(shadow, (sx - 7, sy - 2))

    def draw(self, surface, camera_x, camera_y):
        sx, sy = round(self.x - camera_x), round(self.y - camera_y)
        self.draw_shadow(surface, sx, sy)
        surface.blit(self.current_frame(), (sx - 8, sy - 22))
