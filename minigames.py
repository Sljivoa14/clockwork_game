"""
minigames.py
------------
The work shift: a little game on a computer screen (or on a clipboard in
the warehouse). An arrow appears; press the same arrow key before the time
bar runs out. Every right answer earns money, a wrong key or running out
of time earns nothing for that task.
"""

import random

import pygame

from menu import QuitGame, tick
from pixelfont import draw_text
from settings import RENDER_WIDTH, RENDER_HEIGHT, INK, CREAM, MUTED, GOLD, GREEN, RED
from ui import draw_panel, draw_bar, darken, money

ARROWS = {
    pygame.K_UP: "up", pygame.K_w: "up", pygame.K_DOWN: "down", pygame.K_s: "down",
    pygame.K_LEFT: "left", pygame.K_a: "left", pygame.K_RIGHT: "right", pygame.K_d: "right",
}
SHAPES = {   # little arrows drawn with rectangles
    "up": [(6, 0, 2, 2), (4, 2, 6, 2), (2, 4, 10, 2), (5, 6, 4, 8)],
    "down": [(5, 0, 4, 8), (2, 8, 10, 2), (4, 10, 6, 2), (6, 12, 2, 2)],
    "left": [(0, 6, 2, 2), (2, 4, 2, 6), (4, 2, 2, 10), (6, 5, 8, 4)],
    "right": [(12, 6, 2, 2), (10, 4, 2, 6), (8, 2, 2, 10), (0, 5, 8, 4)],
}


def draw_arrow_shape(surface, x, y, direction, color, scale=3):
    for ax, ay, w, h in SHAPES[direction]:
        surface.fill(color, (x + ax * scale, y + ay * scale, w * scale, h * scale))


def work_shift(display, job, pay_per_task, title):
    """
    Play one shift. Returns (tasks done right, money earned).
    ESC stops early (you keep what you earned).
    """
    backdrop = display.canvas.copy()
    darken(backdrop, 160)
    rng = random.Random()
    tasks = job["tasks"]
    done, number = 0, 0
    wanted = rng.choice(list(SHAPES))
    timer, result, result_timer = job["task_time"], None, 0.0
    while number < tasks:
        dt = tick(display)
        pressed = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise QuitGame
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return done, done * pay_per_task
                pressed = ARROWS.get(event.key)
        if result_timer > 0:
            result_timer -= dt
            if result_timer <= 0:
                number += 1
                wanted = rng.choice(list(SHAPES))
                timer = job["task_time"] * (1 - 0.03 * number)      # it gets faster
        else:
            timer -= dt
            if pressed:
                result = pressed == wanted
                done += result
                result_timer = 0.35
            elif timer <= 0:
                result, result_timer = False, 0.35

        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        screen = pygame.Rect(RENDER_WIDTH // 2 - 90, 40, 180, 130)
        draw_panel(canvas, screen.inflate(10, 10), color=(60, 62, 80), border=(150, 150, 170), alpha=255)
        canvas.fill((26, 60, 64), screen)
        draw_text(canvas, title, screen.centerx, screen.y + 6, (150, 250, 220), align="center")
        draw_text(canvas, f"TASK {min(number + 1, tasks)}/{tasks}", screen.x + 6, screen.bottom - 12, (110, 200, 180))
        draw_text(canvas, money(done * pay_per_task), screen.right - 6, screen.bottom - 12, GREEN, align="right")
        color = (150, 250, 220)
        if result_timer > 0:
            color = GREEN if result else RED
        draw_arrow_shape(canvas, screen.centerx - 21, screen.y + 30, wanted, color)
        if result_timer <= 0:
            draw_bar(canvas, screen.x + 20, screen.y + 88, screen.width - 40, 6, timer / job["task_time"], GOLD)
        else:
            draw_text(canvas, "GOOD!" if result else "MISS", screen.centerx, screen.y + 86,
                      GREEN if result else RED, align="center")
        draw_text(canvas, "PRESS THE ARROW KEY SHOWN. ESC: STOP", RENDER_WIDTH // 2, 190, MUTED,
                  align="center", shadow=INK)
        display.show()
    display.clock.tick()
    return done, done * pay_per_task
