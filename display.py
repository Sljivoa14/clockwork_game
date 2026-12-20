"""
display.py
----------
The real window. The game draws everything on a small 320x240 picture
(`canvas`), and show() blows it up to fill the window.
"""

import pygame

from settings import RENDER_WIDTH, RENDER_HEIGHT, GAME_TITLE, BLACK


class Display:
    def __init__(self, options):
        self.options = options
        self.canvas = pygame.Surface((RENDER_WIDTH, RENDER_HEIGHT))
        self.clock = pygame.time.Clock()
        pygame.display.set_caption(GAME_TITLE.title())
        # Remember the monitor size now: later it would give the window size
        info = pygame.display.Info()
        self.monitor = (info.current_w, info.current_h)
        self.apply_options()

    def apply_options(self):
        """(Re)create the window after a setting changed."""
        if self.options["fullscreen"]:
            self.window = pygame.display.set_mode(self.monitor, pygame.FULLSCREEN)
        else:
            scale = self.options["window_scale"]
            self.window = pygame.display.set_mode((RENDER_WIDTH * scale, RENDER_HEIGHT * scale))

        # The biggest whole number that fits, so every pixel stays square
        width, height = self.window.get_size()
        self.scale = max(1, min(width // RENDER_WIDTH, height // RENDER_HEIGHT))
        self.size = (RENDER_WIDTH * self.scale, RENDER_HEIGHT * self.scale)
        self.corner = ((width - self.size[0]) // 2, (height - self.size[1]) // 2)
        self._make_scanlines()

    def _make_scanlines(self):
        """Dark lines between the pixel rows, like an old TV."""
        self.scanlines = pygame.Surface(self.size, pygame.SRCALPHA)
        for y in range(self.scale - 1, self.size[1], self.scale):
            pygame.draw.line(self.scanlines, (10, 0, 30, 85), (0, y), (self.size[0], y))

    def mouse_pos(self, pos=None):
        """Mouse position on the small canvas instead of the big window."""
        x, y = pos if pos is not None else pygame.mouse.get_pos()
        return (x - self.corner[0]) // self.scale, (y - self.corner[1]) // self.scale

    def show(self):
        """Put the finished canvas on the screen."""
        self.window.fill(BLACK)
        self.window.blit(pygame.transform.scale(self.canvas, self.size), self.corner)
        if self.options["scanlines"]:
            self.window.blit(self.scanlines, self.corner)
        pygame.display.flip()
