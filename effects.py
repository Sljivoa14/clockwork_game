"""
effects.py
----------
Things that only look nice and never change the game: sparks, dust, floating
text, the muzzle flash, people falling over, and the screen shake.
"""

import math
import random

import pygame

from pixelfont import draw_text
from settings import INK

BODY_TIME = 6.0     # seconds before a fallen NPC fades away


class Effects:
    def __init__(self):
        self.particles = []
        self.texts = []
        self.flashes = []
        self.bodies = []
        self.shake = 0.0

    def clear(self):
        """Forget everything, for example when entering another place."""
        self.__init__()

    # ── Making effects ────────────────────────────────────────────────────────

    def burst(self, x, y, color, count=8, speed=60, direction=(0, 0), life=0.4):
        """Little squares flying in all directions (or mostly one way)."""
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            power = random.uniform(0.3, 1) * speed
            self.particles.append({
                "x": x, "y": y, "color": color, "life": random.uniform(0.5, 1) * life,
                "vx": math.cos(angle) * power + direction[0] * speed,
                "vy": math.sin(angle) * power + direction[1] * speed,
                "size": random.choice((1, 2)),
            })

    def text(self, x, y, message, color):
        # Don't print two messages on top of each other
        while any(abs(t["y"] - y) < 8 and abs(t["x"] - x) < 30 for t in self.texts):
            y -= 8
        self.texts.append({"x": x, "y": y, "text": message, "color": color, "life": 1.1})

    def muzzle_flash(self, x, y):
        self.flashes.append({"x": x, "y": y, "life": 0.05})

    def fall_over(self, actor, dir_x):
        """Leave a lying body where an NPC was defeated."""
        image = pygame.transform.rotate(actor.frames[("down", 0)], -90 if dir_x >= 0 else 90)
        self.bodies.append({"x": actor.x, "y": actor.y, "image": image, "life": BODY_TIME})

    def add_shake(self, amount):
        self.shake = min(6, max(self.shake, amount))

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt):
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vx"] *= 1 - 4 * dt
            p["vy"] = p["vy"] * (1 - 4 * dt) + 120 * dt      # gravity
        for t in self.texts:
            t["y"] -= 18 * dt
        for group in (self.particles, self.texts, self.flashes, self.bodies):
            for item in group:
                item["life"] -= dt
            group[:] = [item for item in group if item["life"] > 0]
        self.shake = max(0, self.shake - 14 * dt)

    def shake_offset(self):
        if self.shake <= 0:
            return 0, 0
        return (round(random.uniform(-self.shake, self.shake)),
                round(random.uniform(-self.shake, self.shake)))

    def draw_ground(self, surface, camera_x, camera_y):
        """Bodies lie on the floor, so they're drawn before everyone else."""
        for body in self.bodies:
            image = body["image"]
            image.set_alpha(min(255, int(body["life"] * 200)))
            surface.blit(image, (round(body["x"] - camera_x) - 12, round(body["y"] - camera_y) - 10))

    def draw(self, surface, camera_x, camera_y):
        for p in self.particles:
            surface.fill(p["color"], (round(p["x"] - camera_x), round(p["y"] - camera_y),
                                      p["size"], p["size"]))
        for f in self.flashes:
            x, y = round(f["x"] - camera_x), round(f["y"] - camera_y)
            pygame.draw.circle(surface, (255, 180, 80), (x, y), 5)
            pygame.draw.circle(surface, (255, 246, 200), (x, y), 3)
        for t in self.texts:
            draw_text(surface, t["text"], round(t["x"] - camera_x), round(t["y"] - camera_y),
                      t["color"], align="center", shadow=INK)
