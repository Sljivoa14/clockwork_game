"""
lighting.py
-----------
Day and night.

At night the whole picture is multiplied by a dark blue color, which makes
it darker. Before that, round spots of light (street lamps, headlights,
flares) are added on top of the dark color, so those places stay bright.
Inside buildings the lights are always on.
"""

import pygame

from settings import RENDER_WIDTH, RENDER_HEIGHT

NIGHT = (64, 70, 128)
DAY = (255, 255, 255)
# (minute of the day, color): the colors in between are mixed
SKY = [(0, NIGHT), (300, NIGHT), (360, (196, 150, 164)), (420, DAY), (1080, DAY),
       (1140, (255, 196, 160)), (1230, NIGHT), (1440, NIGHT)]


def ambient(minute):
    """The color of the light at this time of day."""
    for (m0, c0), (m1, c1) in zip(SKY, SKY[1:]):
        if m0 <= minute <= m1:
            part = (minute - m0) / (m1 - m0)
            return tuple(round(a + (b - a) * part) for a, b in zip(c0, c1))
    return DAY


def is_night(minute):
    return minute < 390 or minute > 1170


class Lighting:
    def __init__(self):
        self.map = pygame.Surface((RENDER_WIDTH, RENDER_HEIGHT))
        self.spots = {}

    def _spot(self, radius, color):
        """A round light that is bright in the middle and fades out."""
        key = (radius, color)
        if key not in self.spots:
            spot = pygame.Surface((radius * 2, radius * 2))
            for r in range(radius, 0, -2):
                strength = (1 - r / radius) ** 0.8
                pygame.draw.circle(spot, tuple(int(c * strength) for c in color), (radius, radius), r)
            self.spots[key] = spot
        return self.spots[key]

    def draw(self, canvas, minute, lights):
        """
        lights: list of (x, y, radius, color) on the screen.
        Does nothing during the day.
        """
        color = ambient(minute)
        if color == DAY:
            return
        self.map.fill(color)
        for x, y, radius, light in lights:
            spot = self._spot(radius, light)
            self.map.blit(spot, (round(x) - radius, round(y) - radius), special_flags=pygame.BLEND_RGB_ADD)
        canvas.blit(self.map, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
