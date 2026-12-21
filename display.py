"""
display.py
----------
The real window. The game draws everything on a small 320x240 picture
(`canvas`), and show() blows it up to fill the window.

Smooth movement needs two things:
    VSYNC   the picture is shown exactly when the monitor is ready for a
            new one (60 times a second on most screens). Without it some
            pictures stay on screen twice as long, and that looks like
            shaking. Not every computer allows it: then we do without.
    EVEN STEPS  the time between two frames is measured a bit unevenly
            (16 ms, then 17, then 15...), even when the monitor shows them
            perfectly evenly. frame() smooths that out, so everything moves
            the same distance every frame.
"""

from collections import deque

import pygame

from settings import RENDER_WIDTH, RENDER_HEIGHT, GAME_TITLE, BLACK, FPS, MAX_DT

# Common monitor speeds. A smoothed frame time close to one of these is
# snapped to it exactly, so steps are perfectly even.
REFRESH_RATES = (30, 50, 60, 75, 90, 100, 120, 144, 165, 180, 240)
SCANLINE = (10, 0, 30)         # the color of the scanlines (drawn see-through)


class Display:
    def __init__(self, options):
        self.options = options
        self.canvas = pygame.Surface((RENDER_WIDTH, RENDER_HEIGHT))
        self.clock = pygame.time.Clock()
        pygame.display.set_caption(GAME_TITLE.title())
        # Remember the monitor size now: later it would give the window size
        info = pygame.display.Info()
        self.monitor = (info.current_w, info.current_h)
        self.vsync = False
        self.recent = deque(maxlen=12)       # the last frame times, for smoothing
        self.apply_options()

    def apply_options(self):
        """(Re)create the window after a setting changed."""
        if self.options["fullscreen"]:
            size, flags = self.monitor, pygame.FULLSCREEN
        else:
            scale = self.options["window_scale"]
            size, flags = (RENDER_WIDTH * scale, RENDER_HEIGHT * scale), 0
        self.window = None
        try:
            # SCALED is needed for vsync. The picture we give it already has
            # the window's size, so it isn't stretched a second time.
            self.window = pygame.display.set_mode(size, flags | pygame.SCALED, vsync=1)
            self.vsync = True
        except pygame.error:
            self.vsync = False
        if self.window is None:
            self.window = pygame.display.set_mode(size, flags)
        self.recent.clear()
        self.fast_frames = 0

        # The biggest whole number that fits, so every pixel stays square
        width, height = self.window.get_size()
        self.scale = max(1, min(width // RENDER_WIDTH, height // RENDER_HEIGHT))
        self.size = (RENDER_WIDTH * self.scale, RENDER_HEIGHT * self.scale)
        self.corner = ((width - self.size[0]) // 2, (height - self.size[1]) // 2)
        # The part of the window the game is drawn in. The canvas is blown
        # up straight into it (no new big picture every frame: that is slow)
        self.window.fill(BLACK)
        self.view = self.window.subsurface(pygame.Rect(self.corner, self.size))
        self._make_scanlines()

    def _make_scanlines(self):
        """Dark lines between the pixel rows, like an old TV. Everything else
        in this picture is see-through (a color key), so showing it only
        touches the line pixels: fast."""
        see_through = (255, 0, 255)
        self.scanlines = pygame.Surface(self.size).convert()
        self.scanlines.fill(see_through)
        self.scanlines.set_colorkey(see_through, pygame.RLEACCEL)
        for y in range(self.scale - 1, self.size[1], self.scale):
            self.scanlines.fill(SCANLINE, (0, y, self.size[0], 1))
        self.scanlines.set_alpha(85, pygame.RLEACCEL)

    def frame(self):
        """
        Wait for the next frame. Returns the seconds it takes, smoothed
        (see the top of this file).
        """
        if self.vsync:
            raw = self.clock.tick(250) / 1000        # the monitor sets the pace
            # Some drivers say yes to vsync and then don't do it: frames come
            # much too fast. Then we set the pace ourselves.
            self.fast_frames = self.fast_frames + 1 if raw < 0.004 else 0
            if self.fast_frames > 30:
                self.vsync = False
        else:
            raw = self.clock.tick(FPS) / 1000
        raw = min(raw, MAX_DT)
        if raw > 0.028 and self.recent and raw > 1.7 * sum(self.recent) / len(self.recent):
            # One slow frame (a hiccup): move by its real time, but don't let
            # it spoil the smoothing of the frames after it
            return raw
        self.recent.append(raw)
        dt = sum(self.recent) / len(self.recent)
        for rate in REFRESH_RATES:
            if abs(dt * rate - 1) < 0.06:
                return 1 / rate
        return dt

    def mouse_pos(self, pos=None):
        """Mouse position on the small canvas instead of the big window."""
        x, y = pos if pos is not None else pygame.mouse.get_pos()
        return (x - self.corner[0]) // self.scale, (y - self.corner[1]) // self.scale

    def show(self):
        """Put the finished canvas on the screen."""
        pygame.transform.scale(self.canvas, self.size, self.view)
        if self.options["scanlines"] and self.scale > 1:
            self.view.blit(self.scanlines, (0, 0))
        pygame.display.flip()
