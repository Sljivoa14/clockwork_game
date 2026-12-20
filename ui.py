"""
ui.py
-----
Building blocks for everything that isn't the game world: panels, buttons,
bars, little icons, and the HUD you see while playing.
"""

import pygame

from pixelfont import draw_text, text_width
from settings import (
    RENDER_WIDTH, RENDER_HEIGHT, WANTED_MAX, MEAL_PRICE, MEAL_HEAL,
    INK, NIGHT, CREAM, MUTED, GOLD, RED, GREEN, BLUE, ORANGE,
)
from sprites import load_image, load_character

ICONS = {
    "star": ["...#...",
             "..###..",
             "#######",
             ".#####.",
             ".#####.",
             ".##.##.",
             "##...##"],
    "heart": [".##.##.",
              "#######",
              "#######",
              ".#####.",
              "..###..",
              "...#..."],
    "bolt": ["...##",
             "..##.",
             ".####",
             "...#.",
             "..#..",
             ".#..."],
    "hand": [".#.#.#.",
             ".#.#.#.",
             ".#####.",
             "#.####.",
             "######.",
             ".####..",
             "..###.."],
}


def draw_icon(surface, name, x, y, color):
    for row, line in enumerate(ICONS[name]):
        for column, letter in enumerate(line):
            if letter == "#":
                surface.set_at((x + column, y + row), color)


def draw_panel(surface, rect, color=NIGHT, border=MUTED, alpha=235):
    """A box with cut-off corners, like in old role-playing games."""
    rect = pygame.Rect(rect)
    box = pygame.Surface(rect.size, pygame.SRCALPHA)
    w, h = rect.size
    box.fill(color + (alpha,), (1, 1, w - 2, h - 2))
    pygame.draw.rect(box, INK + (255,), (0, 0, w, h), 1)
    pygame.draw.rect(box, border + (255,), (1, 1, w - 2, h - 2), 1)
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        box.set_at((x, y), (0, 0, 0, 0))
    for x, y in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
        box.set_at((x, y), INK + (255,))
    surface.blit(box, rect)


def draw_button(surface, rect, label, selected, time=0.0):
    rect = pygame.Rect(rect)
    if selected:
        draw_panel(surface, rect, color=(196, 70, 74), border=GOLD, alpha=255)
        surface.fill((232, 112, 92), (rect.x + 2, rect.y + 2, rect.w - 4, 2))
        # A little arrow that bounces next to the label
        bounce = int(time * 4) % 2
        half = text_width(label) // 2
        draw_text(surface, ">", rect.centerx - half - 10 + bounce, rect.centery - 3, GOLD)
        draw_text(surface, "<", rect.centerx + half + 6 - bounce, rect.centery - 3, GOLD)
    else:
        draw_panel(surface, rect, border=(96, 82, 112))
    draw_text(surface, label, rect.centerx, rect.centery - 3,
              CREAM if selected else MUTED, align="center", shadow=INK)


def draw_bar(surface, x, y, w, h, part, color):
    """A bar that is filled for `part` (0.0 to 1.0)."""
    part = max(0, min(1, part))
    surface.fill(INK, (x, y, w, h))
    surface.fill((70, 56, 84), (x + 1, y + 1, w - 2, h - 2))
    filled = round((w - 2) * part)
    if filled > 0:
        surface.fill(color, (x + 1, y + 1, filled, h - 2))
        shine = tuple(min(255, c + 50) for c in color)
        surface.fill(shine, (x + 1, y + 1, filled, 1))


def draw_key(surface, x, y, label):
    """A keyboard key. Returns its width."""
    width = max(11, text_width(label) + 6)
    surface.fill(INK, (x, y, width, 12))
    surface.fill((150, 140, 160), (x + 1, y + 1, width - 2, 10))
    surface.fill(CREAM, (x + 1, y + 1, width - 2, 8))
    draw_text(surface, label, x + (width - text_width(label)) // 2, y + 2, INK)
    return width


def darken(surface, alpha):
    veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    veil.fill((14, 8, 26, alpha))
    surface.blit(veil, (0, 0))


# ── The HUD while playing ─────────────────────────────────────────────────────

def draw_hud(surface, player, wanted_level, time):
    # Portrait, health and stamina (top left)
    draw_panel(surface, (4, 4, 100, 26))
    surface.fill((92, 74, 112), (7, 7, 20, 20))
    face = load_character(player.character["id"])[("down", 0)]
    surface.blit(face, (9, 8), (0, 0, 16, 19))

    hp_part = player.hp / player.max_hp
    hp_color = GREEN if hp_part > 0.5 else ORANGE if hp_part > 0.25 else RED
    blink = hp_part <= 0.25 and int(time * 5) % 2      # low health: heart blinks
    draw_icon(surface, "heart", 30, 9, CREAM if blink else RED)
    draw_bar(surface, 39, 8, 61, 8, hp_part, hp_color)
    draw_icon(surface, "bolt", 31, 19, MUTED if player.exhausted else GOLD)
    draw_bar(surface, 39, 19, 61, 6, player.stamina / player.max_stamina,
             MUTED if player.exhausted else BLUE)

    # Wanted stars (top middle)
    if wanted_level > 0:
        left = RENDER_WIDTH // 2 - WANTED_MAX * 10 // 2
        draw_panel(surface, (left - 4, 4, WANTED_MAX * 10 + 7, 13))
        for i in range(WANTED_MAX):
            color = (84, 70, 98)
            if i < wanted_level:
                color = GOLD if int(time * 3) % 2 else ORANGE
            draw_icon(surface, "star", left + i * 10, 7, color)

    # Money, level and XP (top right)
    draw_panel(surface, (RENDER_WIDTH - 78, 4, 74, 26))
    draw_text(surface, f"LV {player.level}", RENDER_WIDTH - 73, 9, CREAM)
    draw_text(surface, f"${player.money}", RENDER_WIDTH - 9, 9, GREEN, align="right")
    draw_bar(surface, RENDER_WIDTH - 73, 20, 64, 6, player.xp / player.xp_to_next_level, GOLD)

    # Weapon slots (bottom left)
    for i, weapon in enumerate(("knife", "gun", None)):
        x, y = 4 + i * 23, RENDER_HEIGHT - 24
        active = player.weapon == weapon
        draw_panel(surface, (x, y, 21, 20), border=GOLD if active else (96, 82, 112))
        if weapon is None:
            draw_icon(surface, "hand", x + 8, y + 7, player.skin)
        else:
            image = load_image("items", "knife" if weapon == "knife" else "pistol")
            surface.blit(image, image.get_rect(center=(x + 11, y + 11)))
        draw_text(surface, str(i + 1), x + 3, y + 2, GOLD if active else MUTED)


def draw_prompt(surface, text):
    """'[E] do something' at the bottom of the screen."""
    width = text_width(text) + 24
    x, y = RENDER_WIDTH // 2 - width // 2 + 24, RENDER_HEIGHT - 22
    x = min(x, RENDER_WIDTH - width - 4)
    draw_panel(surface, (x, y, width, 18), border=GOLD)
    draw_key(surface, x + 4, y + 3, "E")
    draw_text(surface, text, x + 19, y + 6, CREAM)


def draw_message(surface, text):
    width = text_width(text) + 14
    x, y = RENDER_WIDTH // 2 - width // 2, RENDER_HEIGHT - 44
    draw_panel(surface, (x, y, width, 15))
    draw_text(surface, text, x + 7, y + 4, CREAM)


def prompt_for(spot):
    """What the prompt says for something you can do in a room."""
    if spot["type"] == "rest":
        return "SLEEP (FULL HEALTH)"
    if spot["type"] == "meal":
        return f"EAT (${MEAL_PRICE}, +{MEAL_HEAL} HEALTH)"
    star = " +1 STAR" if spot["wanted"] else ""
    return f"{spot['name']} +${spot['pay']}{star}"


def draw_hurt(surface, strength):
    """A red glow at the edges of the screen."""
    if strength <= 0:
        return
    glow = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    for i in range(6):
        alpha = int(min(1, strength) * (130 - i * 20))
        pygame.draw.rect(glow, (220, 40, 50, alpha), glow.get_rect().inflate(-i * 8, -i * 8), 4)
    surface.blit(glow, (0, 0))
