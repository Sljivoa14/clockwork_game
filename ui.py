"""
ui.py
-----
Building blocks for everything that isn't the game world: panels, buttons,
bars, little icons, the HUD you see while playing, and the minimap.
"""

import math

import pygame

from data.clubs import CLUBS
from data.countries import CURRENCY
from data.economy import ITEMS
from data.police import LOSE_STAR_TIME
from data.weapons import WEAPONS
from pixelfont import draw_text, text_width
from settings import (
    RENDER_WIDTH, RENDER_HEIGHT, WANTED_MAX, BUST_TIME,
    INK, NIGHT, CREAM, MUTED, GOLD, RED, GREEN, BLUE, ORANGE,
    BORDER, ACTIVE, PORTRAIT,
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
    "fist": [".####.",
             "######",
             "######",
             "#####.",
             ".###..",
             ".###.."],
    "fire": ["..#...",
             ".##.#.",
             ".####.",
             "######",
             "######",
             ".####."],
}


def money(amount):
    return f"{CURRENCY}{amount}"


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
        draw_panel(surface, rect, color=ACTIVE, border=GOLD, alpha=255)
        surface.fill((232, 112, 92), (rect.x + 2, rect.y + 2, rect.w - 4, 2))
        # A little arrow that bounces next to the label
        bounce = int(time * 4) % 2
        half = text_width(label) // 2
        draw_text(surface, ">", rect.centerx - half - 10 + bounce, rect.centery - 3, GOLD)
        draw_text(surface, "<", rect.centerx + half + 6 - bounce, rect.centery - 3, GOLD)
    else:
        draw_panel(surface, rect, border=BORDER)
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


def draw_scarf_icon(surface, x, y, club):
    main, second = CLUBS[club]["colors"]
    surface.fill(INK, (x - 1, y - 1, 14, 6))
    for k in range(12):
        surface.fill(main if k // 3 % 2 == 0 else second, (x + k, y, 1, 4))


def draw_flag(surface, x, y, colors, w=18, h=12):
    surface.fill(INK, (x - 1, y - 1, w + 2, h + 2))
    for i, color in enumerate(colors):
        surface.fill(color, (x + i * w // 3, y, w // 3 + (1 if i == 2 else 0), h))


def darken(surface, alpha):
    veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    veil.fill((14, 8, 26, alpha))
    surface.blit(veil, (0, 0))


# ── The HUD while playing ─────────────────────────────────────────────────────

def draw_hud(surface, game):
    player, time = game.player, game.time

    # Portrait, health, stamina and heat (top left)
    draw_panel(surface, (4, 4, 100, 26 + (8 if player.heat > 0 else 0)))
    surface.fill(PORTRAIT, (7, 7, 20, 20))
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
    if player.heat > 0:
        draw_icon(surface, "fire", 31, 28, ORANGE)
        draw_bar(surface, 39, 28, 61, 5, player.heat / 100, ORANGE if player.heat < 45 else RED)

    # Wanted stars (top middle) and the arrest bar
    stars = game.crime.stars
    if stars > 0:
        left = RENDER_WIDTH // 2 - WANTED_MAX * 10 // 2
        draw_panel(surface, (left - 4, 4, WANTED_MAX * 10 + 7, 13))
        crime = game.crime
        for i in range(WANTED_MAX):
            color = (84, 70, 98)
            if i < stars:
                if crime.seen:
                    color = GOLD if int(time * 3) % 2 else ORANGE
                else:                                        # they lost sight of you
                    color = (150, 140, 160) if int(time * 2) % 2 else MUTED
            draw_icon(surface, "star", left + i * 10, 7, color)
        if not crime.seen and crime.bust <= 0:
            draw_text(surface, "HIDING", RENDER_WIDTH // 2, 20, MUTED, align="center", shadow=INK)
            draw_bar(surface, left, 29, WANTED_MAX * 10, 3, crime.decay / LOSE_STAR_TIME, BLUE)
        if game.crime.bust > 0:
            draw_text(surface, "BUSTED?", RENDER_WIDTH // 2, 20, RED, align="center", shadow=INK)
            draw_bar(surface, left, 29, WANTED_MAX * 10, 5, game.crime.bust / BUST_TIME, RED)

    # Money, time and respect (top right)
    draw_panel(surface, (RENDER_WIDTH - 88, 4, 84, 36))
    draw_text(surface, f"DAY {game.clock.day}", RENDER_WIDTH - 83, 9, MUTED)
    draw_text(surface, game.clock.text(), RENDER_WIDTH - 9, 9, CREAM, align="right")
    draw_text(surface, money(player.money), RENDER_WIDTH - 9, 19, GREEN, align="right")
    _, rank, following = player.rank()
    draw_text(surface, rank, RENDER_WIDTH - 83, 19, GOLD)
    part = 1.0 if following is None else player.rep / following
    draw_bar(surface, RENDER_WIDTH - 83, 30, 74, 5, part, GOLD)
    if player.wearing_colors():
        draw_scarf_icon(surface, RENDER_WIDTH - 102, 9, game.club)

    if player.in_car:
        _draw_car(surface, player.in_car)
    else:
        _draw_weapons(surface, player)
    _draw_items(surface, player)


def _draw_weapons(surface, player):
    """Bottom left: fists and every weapon you own, with its key."""
    for i, weapon in enumerate(player.owned_weapons()):
        x, y = 4 + i * 23, RENDER_HEIGHT - 24
        active = player.weapon == weapon
        draw_panel(surface, (x, y, 21, 20), border=GOLD if active else BORDER)
        image = WEAPONS[weapon]["image"]
        if image is None:
            draw_icon(surface, "fist", x + 8, y + 8, player.skin)
        else:
            picture = load_image("items", image)
            if picture.get_width() > 17:
                picture = pygame.transform.rotate(picture, 45)
            surface.blit(picture, picture.get_rect(center=(x + 11, y + 11)))
        hits = player.weapons.get(weapon)
        if hits is not None and weapon != "fists":
            draw_text(surface, str(hits), x + 18, y + 12, CREAM, align="right", shadow=INK)
        draw_text(surface, str(i + 1), x + 3, y + 2, GOLD if active else MUTED)


def _draw_car(surface, car):
    draw_panel(surface, (4, RENDER_HEIGHT - 24, 92, 20), border=GOLD)
    draw_text(surface, car.spec["name"], 9, RENDER_HEIGHT - 20, CREAM)
    color = GREEN if car.hp > car.spec["hp"] * 0.5 else ORANGE if car.hp > car.spec["hp"] * 0.25 else RED
    draw_bar(surface, 9, RENDER_HEIGHT - 11, 60, 4, car.hp / car.spec["hp"], color)
    speed = int(car.speed() * 0.5)
    draw_text(surface, f"{speed}", 90, RENDER_HEIGHT - 13, GOLD, align="right")


def _draw_items(surface, player):
    """Next to the weapons: pyro, tifos, flags and stock to sell."""
    x = 8 + len(player.owned_weapons()) * 23 if not player.in_car else 102
    y = RENDER_HEIGHT - 22
    for item in ("flare", "smoke", "tifo", "flag"):
        count = player.items.get(item, 0)
        if count:
            surface.blit(load_image("items", item), (x, y))
            draw_text(surface, str(count), x + 13, y + 9, CREAM, shadow=INK)
            x += 22
    for product, count in player.stock.items():
        if count:
            surface.blit(load_image("items", "bag"), (x, y))
            draw_text(surface, str(count), x + 13, y + 9, GREEN, shadow=INK)
            x += 22


MINIMAP = pygame.Rect(RENDER_WIDTH - 78, RENDER_HEIGHT - 58, 72, 52)    # click it: the big map


def draw_minimap(surface, city, center, markers, time, zones=None):
    """
    The little map in the bottom right corner. One pixel is one tile.
    markers: list of (x, y, color, blink) in pixels on the city map.
    zones: the city's zone picture (world.zone_picture), or None.
    """
    box = MINIMAP
    size_w, size_h = box.size
    draw_panel(surface, box.inflate(4, 4), border=BORDER, alpha=255)
    cx, cy = int(center[0] // 16), int(center[1] // 16)
    left = max(0, min(city.width - size_w, cx - size_w // 2))
    top = max(0, min(city.height - size_h, cy - size_h // 2))
    surface.blit(city.minimap, box.topleft, (left, top, size_w, size_h))
    if zones is not None:
        surface.blit(zones, box.topleft, (left, top, size_w, size_h))
    for x, y, color, blink in markers:
        mx, my = int(x // 16) - left, int(y // 16) - top
        if blink and int(time * 4) % 2:
            continue
        mx, my = max(1, min(size_w - 2, mx)), max(1, min(size_h - 2, my))
        surface.fill(INK, (box.x + mx - 2, box.y + my - 2, 5, 5))
        surface.fill(color, (box.x + mx - 1, box.y + my - 1, 3, 3))
    px, py = cx - left, cy - top
    surface.fill(INK, (box.x + px - 2, box.y + py - 2, 5, 5))
    surface.fill(CREAM, (box.x + px - 1, box.y + py - 1, 3, 3))
    draw_key(surface, box.x - 2, box.y - 13, "M")
    draw_text(surface, "MAP", box.x + 9, box.y - 10, MUTED, shadow=INK)


def draw_arrow(surface, sx, sy, color, time, label=None):
    """An arrow at the edge of the screen that points to something off screen."""
    cx, cy = RENDER_WIDTH / 2, RENDER_HEIGHT / 2
    if 12 < sx < RENDER_WIDTH - 12 and 40 < sy < RENDER_HEIGHT - 30:
        bob = int(math.sin(time * 6) * 2)               # on screen: a marker above it
        points = [(sx, sy - 22 + bob), (sx - 4, sy - 28 + bob), (sx + 4, sy - 28 + bob)]
        pygame.draw.polygon(surface, INK, [(p[0], p[1] + 1) for p in points])
        pygame.draw.polygon(surface, color, points)
        return
    angle = math.atan2(sy - cy, sx - cx)
    edge_x = cx + math.cos(angle) * (RENDER_WIDTH / 2 - 16)
    edge_y = cy + math.sin(angle) * (RENDER_HEIGHT / 2 - 34)
    edge_y = max(62, edge_y)            # stay below the stars and the mission name
    if edge_x > MINIMAP.left - 12:
        edge_y = min(edge_y, MINIMAP.top - 24)      # stay above the minimap, which is drawn on top
    tip = (edge_x + math.cos(angle) * 7, edge_y + math.sin(angle) * 7)
    left = (edge_x + math.cos(angle + 2.4) * 6, edge_y + math.sin(angle + 2.4) * 6)
    right = (edge_x + math.cos(angle - 2.4) * 6, edge_y + math.sin(angle - 2.4) * 6)
    pygame.draw.polygon(surface, INK, [tip, left, right], 0)
    pygame.draw.polygon(surface, color, [(tip[0], tip[1]), left, right], 0)
    if label:
        half = text_width(label) // 2 + 3
        label_x = max(half, min(RENDER_WIDTH - half, edge_x))
        label_y = edge_y + 7 if edge_y < RENDER_HEIGHT / 2 else edge_y - 14
        draw_text(surface, label, label_x, label_y, color, align="center", shadow=INK)


def draw_objective(surface, title, text, progress):
    """The current mission, small, under the stars."""
    line = title + (f" {progress}" if progress else "")
    width = text_width(line) + 12
    draw_panel(surface, (RENDER_WIDTH // 2 - width // 2, 36, width, 13), border=GOLD)
    draw_text(surface, line, RENDER_WIDTH // 2, 39, GOLD, align="center")


def draw_prompt(surface, text):
    """'[E] do something' at the bottom of the screen."""
    width = text_width(text) + 24
    x, y = RENDER_WIDTH // 2 - width // 2, RENDER_HEIGHT - 46
    draw_panel(surface, (x, y, width, 18), border=GOLD)
    draw_key(surface, x + 4, y + 3, "E")
    draw_text(surface, text, x + 19, y + 6, CREAM)


def draw_message(surface, text):
    lines = [text] if text_width(text) < RENDER_WIDTH - 30 else _split(text)
    for i, line in enumerate(lines):
        width = text_width(line) + 14
        x, y = RENDER_WIDTH // 2 - width // 2, RENDER_HEIGHT - 66 - (len(lines) - 1 - i) * 14
        draw_panel(surface, (x, y, width, 15))
        draw_text(surface, line, x + 7, y + 4, CREAM)


def _split(text):
    from pixelfont import wrap
    return wrap(text, RENDER_WIDTH - 40)


def draw_big_text(surface, text, color, sub=None):
    darken(surface, 120)
    draw_text(surface, text, RENDER_WIDTH // 2, 90, color, scale=4, align="center", shadow=INK)
    if sub:
        draw_text(surface, sub, RENDER_WIDTH // 2, 128, CREAM, align="center", shadow=INK)


def draw_banner(surface, text, sub, color, seconds_left):
    """MISSION PASSED / MISSION FAILED: big letters on a dark band, fading out."""
    alpha = min(1.0, seconds_left / 0.6)
    band = pygame.Surface((RENDER_WIDTH, 46), pygame.SRCALPHA)
    band.fill((10, 4, 20, int(170 * alpha)))
    surface.blit(band, (0, 58))
    if alpha > 0.25:
        draw_text(surface, text, RENDER_WIDTH // 2, 64, color, scale=3, align="center", shadow=INK)
        draw_text(surface, sub, RENDER_WIDTH // 2, 91, CREAM, align="center", shadow=INK)


def draw_atmosphere(surface, value, time):
    """In the stadium: how loud your end is."""
    x, y = RENDER_WIDTH // 2 - 50, RENDER_HEIGHT - 12
    draw_text(surface, "ATMOSPHERE", x - 4, y, MUTED, align="right", shadow=INK)
    color = GOLD if value > 60 and int(time * 6) % 2 else ORANGE
    draw_bar(surface, x, y, 100, 7, value / 100, color)


def draw_hurt(surface, strength):
    """A red glow at the edges of the screen."""
    if strength <= 0:
        return
    glow = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    for i in range(6):
        alpha = int(min(1, strength) * (130 - i * 20))
        pygame.draw.rect(glow, (220, 40, 50, alpha), glow.get_rect().inflate(-i * 8, -i * 8), 4)
    surface.blit(glow, (0, 0))
