"""
skyline.py
----------
The moving background of the menus: a city at sunset. The buildings far away
scroll slower than the ones nearby, which makes it look deep ("parallax").
"""

import math
import random

import pygame

from settings import RENDER_WIDTH, RENDER_HEIGHT, TILE_SIZE, SPRITE_HEIGHT
from actor import WALK_CYCLE, STRIDE
from sprites import load_character, load_image

STREET_Y = 206
SKY = [(38, 26, 66), (60, 34, 88), (94, 44, 106), (142, 58, 112),
       (192, 80, 104), (230, 116, 92), (246, 160, 96), (250, 198, 122)]


class Skyline:
    def __init__(self):
        rng = random.Random(21)
        self.time = 0.0
        self.sky = self._paint_sky(rng)
        # (picture, speed): far, middle and near buildings
        self.layers = [
            (self._paint_buildings(rng, (112, 52, 108), (250, 176, 110), 45, 85, 12, 24, 0.10), 5),
            (self._paint_buildings(rng, (70, 38, 90), (250, 196, 110), 35, 110, 18, 34, 0.22), 12),
            (self._paint_buildings(rng, (36, 24, 58), (255, 214, 120), 20, 72, 26, 46, 0.30), 26),
        ]
        self.street = self._paint_street()

    # ── Painting the pictures once ────────────────────────────────────────────

    def _paint_sky(self, rng):
        sky = pygame.Surface((RENDER_WIDTH, RENDER_HEIGHT)).convert()
        band = 190 / len(SKY)
        for y in range(RENDER_HEIGHT):
            exact = min(len(SKY) - 1.001, y / band)
            index, part = int(exact), exact % 1
            for x in range(RENDER_WIDTH):
                # Dithering: mix two colors in a checker pattern, as old
                # consoles did when they had only a few colors
                step = (0.25, 0.75, 1.0, 0.5)[(y % 2) * 2 + x % 2]
                sky.set_at((x, y), SKY[min(len(SKY) - 1, index + (part >= step))])
        for _ in range(60):
            x, y = rng.randrange(RENDER_WIDTH), rng.randrange(80)
            sky.set_at((x, y), rng.choice(((255, 240, 220), (200, 170, 210))))
        # The sun, with a few gaps near the bottom
        pygame.draw.circle(sky, (255, 220, 130), (232, 128), 34)
        pygame.draw.circle(sky, (255, 238, 170), (232, 128), 30)
        for i, y in enumerate((126, 135, 143, 150)):
            pygame.draw.rect(sky, SKY[min(7, 5 + i // 2)], (196, y, 74, 1 + i // 2))
        return sky

    def _paint_buildings(self, rng, color, light, low, high, thin, wide, lit):
        """A strip of houses, twice as wide as the screen, that can repeat."""
        width = RENDER_WIDTH * 2
        strip = pygame.Surface((width, RENDER_HEIGHT), pygame.SRCALPHA)
        edge = tuple(min(255, c + 22) for c in color)
        x = 0
        while x < width:
            w = min(rng.randint(thin, wide), width - x)
            top = STREET_Y - rng.randint(low, high)
            pygame.draw.rect(strip, color, (x, top, w, RENDER_HEIGHT - top))
            pygame.draw.line(strip, edge, (x, top), (x + w - 1, top))
            pygame.draw.line(strip, edge, (x, top), (x, RENDER_HEIGHT))
            extra = rng.random()
            if extra < 0.25:                                    # antenna
                pygame.draw.line(strip, color, (x + w // 2, top), (x + w // 2, top - 12))
            elif extra < 0.45 and w > 16:                       # water tank
                pygame.draw.rect(strip, color, (x + w // 2 - 4, top - 9, 9, 7))
                pygame.draw.polygon(strip, color, [(x + w // 2 - 5, top - 9), (x + w // 2 + 5, top - 9), (x + w // 2, top - 13)])
            for wy in range(top + 5, STREET_Y - 6, 7):
                for wx in range(x + 4, x + w - 4, 6):
                    if rng.random() < lit:
                        strip.fill(light, (wx, wy, 2, 3))
            x += w
        return strip

    def _paint_street(self):
        """Pavement, road and street lamps. Repeats every 160 pixels."""
        street = pygame.Surface((160, RENDER_HEIGHT), pygame.SRCALPHA)
        for x in range(0, 160, TILE_SIZE):
            street.blit(load_image("city", "sidewalk_0"), (x, STREET_Y))
        pygame.draw.rect(street, (206, 200, 194), (0, STREET_Y + 14, 160, 2))
        pygame.draw.rect(street, (60, 56, 76), (0, STREET_Y + 16, 160, 40))
        for x in (10, 90):
            pygame.draw.rect(street, (222, 184, 88), (x, STREET_Y + 25, 40, 2))
        # A lamp with a soft cone of light
        glow = pygame.Surface((60, 80), pygame.SRCALPHA)
        pygame.draw.polygon(glow, (255, 220, 130, 46), [(26, 0), (34, 0), (58, 74), (2, 74)])
        street.blit(glow, (36, STREET_Y - 66))
        pygame.draw.rect(street, (24, 18, 32), (50, STREET_Y - 72, 2, 78))
        pygame.draw.rect(street, (24, 18, 32), (48, STREET_Y + 3, 6, 4))
        pygame.draw.rect(street, (24, 18, 32), (50, STREET_Y - 73, 20, 2))
        pygame.draw.rect(street, (24, 18, 32), (60, STREET_Y - 71, 12, 4))
        pygame.draw.rect(street, (255, 240, 180), (61, STREET_Y - 68, 10, 2))
        return street

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt):
        self.time += dt

    def draw(self, surface, char_id=None):
        surface.blit(self.sky, (0, 0))
        for strip, speed in self.layers:
            x = -int(self.time * speed) % strip.get_width()
            surface.blit(strip, (x - strip.get_width(), 0))
            surface.blit(strip, (x, 0))
        offset = -int(self.time * 48) % 160
        for x in range(offset - 160, RENDER_WIDTH, 160):
            surface.blit(self.street, (x, 0))
        if char_id:
            # The character stands still and the city moves: same thing!
            column = WALK_CYCLE[int(self.time * 48 / STRIDE) % len(WALK_CYCLE)]
            shadow = pygame.Surface((28, 8), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (20, 10, 40, 90), shadow.get_rect())
            surface.blit(shadow, (38, STREET_Y + 8))
            image = load_character(char_id)[("right", column)]
            image = pygame.transform.scale(image, (TILE_SIZE * 2, SPRITE_HEIGHT * 2))
            surface.blit(image, (36, STREET_Y + 13 - SPRITE_HEIGHT * 2))
        # A faint breathing glow, so even a still picture feels alive
        glow = 8 + int(6 * math.sin(self.time * 1.5))
        surface.fill((glow, glow // 2, 0), special_flags=pygame.BLEND_RGB_ADD)
