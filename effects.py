"""
effects.py
----------
Things that only look nice and never change the game: sparks, dust, smoke,
fire, floating text, skid marks, people falling over, hit flashes ("impacts"),
burning flares, and the screen shake.
"""

import math
import random

import pygame

from pixelfont import draw_text
from settings import INK

BODY_TIME = 6.0     # seconds before a knocked out person fades away


class Effects:
    def __init__(self):
        self.particles = []
        self.texts = []
        self.flashes = []
        self.bodies = []
        self.marks = []
        self.smoke = []
        self.impacts = []
        self.burners = []          # flares and smoke bombs burning on the ground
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

    def text(self, x, y, message, color, scale=1):
        # Don't print two messages on top of each other
        while any(abs(t["y"] - y) < 8 and abs(t["x"] - x) < 30 for t in self.texts):
            y -= 8
        self.texts.append({"x": x, "y": y, "text": message, "color": color, "life": 1.1, "scale": scale})

    def flash(self, x, y, life=0.05):
        self.flashes.append({"x": x, "y": y, "life": life})

    def puff(self, x, y, color=(120, 114, 124), size=4, life=1.0):
        """A cloud of smoke that rises and grows."""
        self.smoke.append({"x": x, "y": y, "color": color, "size": size, "life": life, "start": life})

    def explosion(self, x, y):
        self.burst(x, y, (255, 200, 90), 30, 120, life=0.6)
        self.burst(x, y, (240, 90, 50), 20, 80, life=0.8)
        for _ in range(8):
            self.puff(x + random.uniform(-10, 10), y + random.uniform(-8, 8), (70, 64, 72), 6, 1.6)
        self.flash(x, y, 0.15)
        self.add_shake(6)

    def skid(self, x, y):
        """A dark tyre mark on the ground."""
        if len(self.marks) > 300:
            self.marks.pop(0)
        self.marks.append({"x": x, "y": y, "life": 6.0})

    def fall_over(self, actor, dir_x):
        """Leave a lying body where an NPC was defeated."""
        image = pygame.transform.rotate(actor.frames[("down", 0)], -90 if dir_x >= 0 else 90)
        self.bodies.append({"x": actor.x, "y": actor.y, "image": image, "life": BODY_TIME})

    def impact(self, x, y, color=(255, 246, 200), size=6, life=0.09):
        """A white star where a hit lands (bigger for heavy hits)."""
        self.impacts.append({"x": x, "y": y, "color": color, "size": size, "life": life, "start": life})

    def dust(self, x, y, count=4):
        """Dust kicked up at someone's feet (pushed far away)."""
        for _ in range(count):
            self.puff(x + random.uniform(-5, 5), y + random.uniform(-2, 2), (150, 140, 130), 2, 0.5)

    def burner(self, x, y, color=None, life=6.0):
        """A flare (color None: red fire) or a smoke bomb in a color, burning on the spot."""
        self.burners.append({"x": x, "y": y, "color": color, "life": life, "timer": 0.0})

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
        for puff in self.smoke:
            puff["y"] -= 14 * dt
            puff["size"] += 6 * dt
        for b in self.burners:
            b["timer"] -= dt
            if b["timer"] <= 0:
                b["timer"] = 0.12
                if b["color"] is None:            # a flare: sparks and grey smoke
                    self.burst(b["x"], b["y"] - 6, (255, 150, 60), 3, 30, (0, -0.6), 0.5)
                    self.puff(b["x"] + random.uniform(-3, 3), b["y"] - 10, (130, 110, 110), 4, 1.4)
                else:                             # a smoke bomb: thick colored smoke
                    self.puff(b["x"] + random.uniform(-5, 5), b["y"] - 6, b["color"], 7, 2.0)
        for group in (self.particles, self.texts, self.flashes, self.bodies, self.marks, self.smoke,
                      self.impacts, self.burners):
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
        """Bodies and skid marks lie on the floor, so they're drawn before everyone else."""
        for mark in self.marks:
            surface.fill((40, 36, 46), (round(mark["x"] - camera_x), round(mark["y"] - camera_y), 2, 2))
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
            big = 12 if f["life"] > 0.06 else 5
            pygame.draw.circle(surface, (255, 180, 80), (x, y), big)
            pygame.draw.circle(surface, (255, 246, 200), (x, y), big - 2)
        for puff in self.smoke:
            cloud = pygame.Surface((32, 32), pygame.SRCALPHA)
            alpha = int(150 * puff["life"] / puff["start"])
            pygame.draw.circle(cloud, puff["color"] + (alpha,), (16, 16), min(15, int(puff["size"])))
            surface.blit(cloud, (round(puff["x"] - camera_x) - 16, round(puff["y"] - camera_y) - 16))
        for b in self.burners:
            x, y = round(b["x"] - camera_x), round(b["y"] - camera_y)
            if b["color"] is None:
                glow = pygame.Surface((30, 30), pygame.SRCALPHA)
                pygame.draw.circle(glow, (255, 90, 40, 70 + random.randint(0, 40)), (15, 15), 14)
                surface.blit(glow, (x - 15, y - 21))
                surface.fill((255, 240, 200), (x - 1, y - 8, 2, 3))
        for hit in self.impacts:
            x, y = round(hit["x"] - camera_x), round(hit["y"] - camera_y)
            size = max(2, round(hit["size"] * (0.6 + hit["life"] / hit["start"] * 0.6)))
            for dx, dy in ((1, 0), (0, 1), (0.7, 0.7), (0.7, -0.7)):
                pygame.draw.line(surface, hit["color"], (x - dx * size, y - dy * size),
                                 (x + dx * size, y + dy * size), 1)
            surface.fill((255, 255, 255), (x - 1, y - 1, 3, 3))
        for t in self.texts:
            draw_text(surface, t["text"], round(t["x"] - camera_x), round(t["y"] - camera_y),
                      t["color"], scale=t["scale"], align="center", shadow=INK)
