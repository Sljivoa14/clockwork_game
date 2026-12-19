"""
bullet.py
---------
A single bullet fired by the player.
Travels in a straight line until it hits an NPC or travels too far.
"""

import pygame
from settings import BULLET_SPEED, BULLET_MAX_RANGE, FPS

DIR_VECTORS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}
class Bullet:
    def __init__(self, x, y, facing):
        self.x = float(x)
        self.y = float(y)
        self.dx, self.dy = DIR_VECTORS[facing]
        self.prev_x = self.x    # where the bullet was last frame
        self.prev_y = self.y
        self.distance_travelled = 0.0
        self.stopped = False    # True once it reached a wall or its max range
        self.alive = True

        # Visual: a tiny 3x3 bright rectangle
        self.size = 1 #or 2

    def update(self, dt, world):
        if not self.alive:
            return
        # A stopped bullet is removed one frame later, so its last bit of
        # movement still gets checked against NPCs
        if self.stopped:
            self.alive = False
            return

        self.prev_x, self.prev_y = self.x, self.y
        remaining = BULLET_SPEED * FPS * dt    # pixels to travel this frame

        # Move in small steps so a slow frame can't skip over a wall
        while remaining > 0 and not self.stopped:
            step = min(remaining, 4)
            remaining -= step
            new_x = self.x + self.dx * step
            new_y = self.y + self.dy * step
            if world.is_solid_pixel(new_x, new_y):
                self.stopped = True
                break
            self.x, self.y = new_x, new_y
            self.distance_travelled += step
            if self.distance_travelled >= BULLET_MAX_RANGE:
                self.stopped = True

    def get_rect(self):
        """The whole line covered this frame, so no NPC can be skipped."""
        left, right = sorted((int(self.prev_x), int(self.x)))
        top, bottom = sorted((int(self.prev_y), int(self.y)))
        return pygame.Rect(left, top, right - left + self.size, bottom - top + self.size)

    def draw(self, surface, camera_x, camera_y):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        pygame.draw.rect(surface, (255, 230, 80), (sx, sy, self.size, self.size))
