"""
bullet.py
---------
A single bullet fired by the player.
Travels in a straight line until it hits an NPC or a wall, or goes too far.

A bullet has two positions: x, y is on the ground (for hitting things), and
it is drawn a bit higher, at the height of the gun.
"""

import pygame

from settings import BULLET_SPEED, BULLET_MAX_RANGE, FPS


class Bullet:
    def __init__(self, ground_pos, direction, muzzle):
        self.x, self.y = float(ground_pos[0]), float(ground_pos[1])
        self.dx, self.dy = direction
        self.prev_x, self.prev_y = self.x, self.y    # where it was last frame
        # From the ground position to where we draw it
        self.draw_x, self.draw_y = muzzle[0] - self.x, muzzle[1] - self.y
        self.distance_travelled = 0.0
        self.stopped = False    # True once it reached a wall or its max range
        self.hit_wall = False
        self.alive = True

    def update(self, dt, world):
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
                self.stopped = self.hit_wall = True
                break
            self.x, self.y = new_x, new_y
            self.distance_travelled += step
            if self.distance_travelled >= BULLET_MAX_RANGE:
                self.stopped = True

    def get_rect(self):
        """The whole line covered this frame, so no NPC can be skipped."""
        left, right = sorted((int(self.prev_x), int(self.x)))
        top, bottom = sorted((int(self.prev_y), int(self.y)))
        return pygame.Rect(left, top, right - left + 1, bottom - top + 1)

    def draw(self, surface, camera_x, camera_y):
        """A bright dot with a fading trail."""
        x = round(self.x + self.draw_x - camera_x)
        y = round(self.y + self.draw_y - camera_y)
        trail = min(10, self.distance_travelled)
        tail = (x - round(self.dx * trail), y - round(self.dy * trail))
        pygame.draw.line(surface, (240, 140, 64), tail, (x, y))
        pygame.draw.rect(surface, (255, 244, 190), (x - 1, y - 1, 2, 2))
