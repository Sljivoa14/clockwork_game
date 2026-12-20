"""
assets_rooms.py
---------------
Draws floors, walls and furniture for the inside of buildings.
You don't run this file yourself: assets_gen.py calls make_rooms().

Furniture is seen a little from above, so most pieces are a box with a
lighter top surface. That's what the box() helper draws.
"""

import random

from PIL import Image, ImageDraw

from assets_gen import (TILE, OUTLINE, shade, blank, speckled, add_outline,
                        save, window)

WOOD = (158, 102, 70)
DARK_WOOD = (112, 70, 56)
CREAM = (236, 226, 204)
RED = (190, 84, 76)
METAL = (130, 140, 156)
SCREEN = (60, 62, 80)
GREEN_LIGHT = (120, 250, 160)
YELLOW = (250, 214, 120)


def box(d, x0, y0, x1, y1, color, top=0):
    """An outlined box. `top` is the height of the lighter top surface."""
    d.rectangle((x0, y0, x1, y1), fill=OUTLINE)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=color)
    if top:
        d.rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + top), fill=shade(color, 0.25))
        d.line((x0 + 1, y0 + top + 1, x1 - 1, y0 + top + 1), fill=shade(color, -0.3))
    d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=shade(color, -0.35))


# ── Floors and walls ──────────────────────────────────────────────────────────

def make_floors():
    rng = random.Random(8)

    img = blank()                                         # wooden planks
    d = ImageDraw.Draw(img)
    for row, c in enumerate(((172, 116, 78), (164, 108, 74), (178, 122, 82), (160, 106, 72))):
        y = row * 4
        d.rectangle((0, y, 15, y + 3), fill=c)
        d.line((0, y + 3, 15, y + 3), fill=(136, 86, 64))
        d.line(((row * 7 + 3) % 16, y, (row * 7 + 3) % 16, y + 3), fill=(136, 86, 64))
    save(img, "rooms", "floor_wood")

    img = blank()                                         # diner checkerboard
    d = ImageDraw.Draw(img)
    for x, y, c in ((0, 0, CREAM), (8, 8, CREAM), (8, 0, (196, 92, 84)), (0, 8, (196, 92, 84))):
        d.rectangle((x, y, x + 7, y + 7), fill=c)
        d.line((x, y, x + 7, y), fill=shade(c, 0.2))
    save(img, "rooms", "floor_check")

    save(speckled((84, 98, 130), [((92, 108, 140), 26), ((76, 88, 120), 26)], rng),
         "rooms", "floor_carpet")

    img = Image.new("RGBA", (TILE, TILE), (206, 208, 206, 255))      # shop tiles
    d = ImageDraw.Draw(img)
    d.line((0, 0, 15, 0), fill=(180, 182, 188))
    d.line((0, 0, 0, 15), fill=(180, 182, 188))
    d.line((1, 1, 15, 1), fill=(224, 226, 222))
    save(img, "rooms", "floor_tiles")

    img = speckled((120, 116, 126), [((130, 126, 136), 18), ((108, 104, 116), 18)], rng)
    ImageDraw.Draw(img).line((0, 15, 15, 15), fill=(102, 98, 112))
    save(img, "rooms", "floor_concrete")


def make_walls():
    walls = [                # name, color, skirting board, striped wallpaper?
        ("home",     (206, 178, 134), (126, 80, 62),   True),
        ("diner",    (116, 182, 182), (236, 226, 204), True),
        ("office",   (190, 198, 210), (84, 96, 126),   False),
        ("shop",     (234, 212, 160), (150, 90, 66),   False),
        ("tenement", (146, 136, 108), (92, 72, 62),    True),
        ("bunker",   (128, 124, 136), (76, 72, 88),    False),
    ]
    for name, color, board, striped in walls:
        img = Image.new("RGBA", (TILE, 32), color + (255,))
        d = ImageDraw.Draw(img)
        if striped:
            for x in (2, 10):
                d.rectangle((x, 0, x + 3, 31), fill=shade(color, 0.12))
        d.rectangle((0, 0, 15, 2), fill=shade(color, -0.3))
        d.rectangle((0, 25, 15, 31), fill=board)
        d.line((0, 25, 15, 25), fill=shade(board, 0.3))
        d.line((0, 31, 15, 31), fill=shade(board, -0.4))
        save(img, "rooms", "wall_" + name)


# ── Furniture ─────────────────────────────────────────────────────────────────
# Every function below gets a blank image `img` and a pen `d`.

def bed(img, d):
    box(d, 0, 2, 15, 38, DARK_WOOD)
    d.rectangle((2, 4, 13, 34), fill=(240, 236, 224))
    d.rectangle((3, 6, 12, 11), fill=(255, 252, 240))     # pillow
    d.line((3, 12, 12, 12), fill=(200, 196, 196))
    d.rectangle((2, 15, 13, 34), fill=(72, 116, 168))     # blanket
    d.rectangle((2, 15, 13, 17), fill=(120, 164, 204))
    for y in (22, 28):
        d.line((2, y, 13, y), fill=(58, 92, 144))


def sofa(color):
    def paint(img, d):
        box(d, 0, 0, 31, 21, color)
        d.rectangle((1, 1, 30, 3), fill=shade(color, 0.2))
        d.rectangle((4, 11, 27, 16), fill=shade(color, 0.12))
        d.line((4, 10, 27, 10), fill=shade(color, -0.3))
        d.line((16, 4, 16, 16), fill=shade(color, -0.3))
        d.line((4, 17, 27, 17), fill=shade(color, -0.35))
        for x in (1, 28):
            d.rectangle((x, 7, x + 2, 19), fill=shade(color, 0.25))
    return paint


def table(img, d):
    for x in (2, 12):
        d.rectangle((x, 12, x + 1, 17), fill=OUTLINE)
    box(d, 0, 2, 15, 12, WOOD, 7)


def desk(img, d):
    box(d, 0, 10, 31, 27, WOOD, 7)
    d.rectangle((19, 20, 29, 23), fill=shade(WOOD, 0.12))  # drawer
    d.point((24, 21), fill=YELLOW)
    box(d, 4, 0, 17, 11, SCREEN)                           # computer
    d.rectangle((6, 2, 15, 8), fill=(70, 190, 180))
    d.line((7, 4, 12, 4), fill=(200, 250, 230))
    d.line((7, 6, 10, 6), fill=(200, 250, 230))
    d.rectangle((8, 12, 13, 13), fill=OUTLINE)
    d.rectangle((5, 14, 15, 16), fill=(206, 208, 214))     # keyboard
    d.rectangle((21, 12, 27, 16), fill=(244, 240, 228))    # paper
    d.line((22, 14, 26, 14), fill=(150, 150, 170))


def shelf(img, d):
    rng = random.Random(3)
    goods = [(220, 84, 74), (240, 184, 72), (92, 164, 100),
             (90, 130, 204), CREAM, (180, 100, 180)]
    box(d, 0, 0, 31, 33, DARK_WOOD)
    for y in (3, 12, 21):
        d.rectangle((2, y, 29, y + 7), fill=shade(DARK_WOOD, -0.45))
        x = 3
        while x < 27:
            c, w, h = rng.choice(goods), rng.choice((2, 3)), rng.randint(4, 6)
            d.rectangle((x, y + 7 - h, x + w - 1, y + 7), fill=c)
            d.point((x, y + 7 - h), fill=shade(c, 0.5))
            x += w + 1
        d.line((1, y + 8, 30, y + 8), fill=shade(DARK_WOOD, 0.3))


def counter(img, d):
    d.rectangle((0, 0, 15, 23), fill=OUTLINE)
    d.rectangle((0, 1, 15, 8), fill=CREAM)
    d.rectangle((0, 10, 15, 22), fill=RED)
    d.line((0, 15, 15, 15), fill=CREAM)
    d.line((0, 22, 15, 22), fill=(120, 50, 58))


def register(img, d):
    part = blank(16, 24)
    counter(part, ImageDraw.Draw(part))
    img.paste(part, (0, 8))
    box(d, 2, 4, 13, 14, (110, 114, 134))
    box(d, 4, 0, 11, 5, SCREEN)
    d.line((5, 2, 10, 2), fill=GREEN_LIGHT)
    for x in (4, 6, 8, 10):
        d.point([(x, 9), (x, 11)], fill=(240, 240, 230))


def stove(img, d):
    box(d, 0, 4, 15, 27, (200, 202, 208), 8)
    for x in (4, 11):
        d.ellipse((x - 2, 6, x + 2, 9), fill=(50, 48, 62))
        d.point((x, 7), fill=(250, 130, 70))
    d.rectangle((3, 17, 12, 23), fill=SCREEN)
    d.line((4, 18, 11, 18), fill=(250, 170, 90))
    d.line((3, 15, 12, 15), fill=(120, 120, 136))


def fridge(img, d):
    box(d, 0, 0, 15, 33, (214, 222, 226))
    d.line((1, 1, 14, 1), fill=(246, 250, 248))
    d.line((1, 12, 14, 12), fill=(140, 150, 166))
    d.line((12, 5, 12, 9), fill=(110, 116, 134))
    d.line((12, 15, 12, 21), fill=(110, 116, 134))
    d.rectangle((4, 16, 6, 18), fill=YELLOW)


def plant(img, d):
    dark, light = (54, 118, 74), (88, 158, 82)
    d.polygon([(7, 17), (2, 9), (5, 8)], fill=dark)
    d.polygon([(8, 17), (13, 8), (10, 7)], fill=dark)
    d.polygon([(7, 17), (6, 2), (9, 2), (8, 17)], fill=light)
    d.polygon([(7, 16), (1, 14), (3, 12)], fill=light)
    d.polygon([(8, 16), (14, 14), (12, 12)], fill=light)
    d.rectangle((5, 17, 10, 24), fill=(190, 104, 72))
    d.rectangle((4, 16, 11, 18), fill=(224, 140, 96))
    img.paste(add_outline(img), (0, 0))


def tv(img, d):
    box(d, 0, 14, 15, 25, DARK_WOOD, 3)
    box(d, 1, 1, 14, 14, (70, 62, 74))
    d.rectangle((3, 3, 12, 11), fill=(92, 150, 200))
    d.rectangle((3, 8, 12, 11), fill=(96, 170, 100))
    d.line((3, 3, 8, 3), fill=(210, 236, 244))
    d.point((10, 5), fill=(255, 240, 160))


def crate(img, d):
    box(d, 0, 0, 15, 21, (186, 136, 84), 6)
    d.rectangle((2, 9, 13, 18), outline=(130, 88, 62))
    d.line((3, 17, 12, 10), fill=(130, 88, 62))
    d.line((2, 3, 13, 3), fill=(160, 112, 72))


def barrel(img, d):
    color = (80, 130, 120)
    d.ellipse((1, 14, 14, 23), fill=OUTLINE)
    d.rectangle((1, 4, 14, 19), fill=OUTLINE)
    d.ellipse((2, 14, 13, 22), fill=color)
    d.rectangle((2, 4, 13, 18), fill=color)
    d.rectangle((2, 4, 4, 18), fill=shade(color, 0.25))
    d.rectangle((11, 4, 13, 18), fill=shade(color, -0.3))
    d.line((2, 12, 13, 12), fill=shade(color, -0.3))
    d.ellipse((1, 0, 14, 7), fill=OUTLINE)
    d.ellipse((2, 1, 13, 6), fill=shade(color, 0.2))


def cabinet(img, d):
    box(d, 0, 0, 15, 31, METAL, 4)
    for y in (7, 15, 23):
        d.rectangle((2, y, 13, y + 5), outline=shade(METAL, -0.35))
        d.line((6, y + 2, 9, y + 2), fill=(226, 230, 232))


def stash(img, d):
    for x in (2, 28):
        d.rectangle((x, 14, x + 1, 21), fill=OUTLINE)
    box(d, 0, 2, 31, 14, WOOD, 9)
    for x in (4, 10):                                      # little green bags
        d.rectangle((x, 4, x + 4, 8), fill=(110, 170, 96))
        d.line((x, 4, x + 4, 4), fill=(200, 226, 190))
    box(d, 18, 1, 28, 8, (70, 72, 90))                     # a scale
    d.rectangle((20, 3, 26, 5), fill=GREEN_LIGHT)


def stool(img, d):
    d.line((3, 13, 8, 13), fill=OUTLINE)
    d.rectangle((5, 5, 6, 12), fill=(140, 144, 160))
    d.ellipse((0, 0, 11, 6), fill=OUTLINE)
    d.ellipse((1, 1, 10, 5), fill=(206, 80, 74))
    d.line((3, 2, 7, 2), fill=(246, 150, 130))


def rug(color):
    def paint(img, d):
        d.rectangle((0, 0, 47, 31), fill=shade(color, -0.3))
        d.rectangle((2, 2, 45, 29), fill=color)
        d.rectangle((4, 4, 43, 27), outline=(240, 214, 150))
        d.polygon([(24, 7), (36, 16), (24, 25), (12, 16)], fill=shade(color, 0.25))
        d.polygon([(24, 11), (31, 16), (24, 21), (17, 16)], fill=shade(color, -0.2))
    return paint


def mat(img, d):
    d.rectangle((0, 2, 15, 15), fill=(92, 66, 62))
    d.rectangle((1, 3, 14, 14), fill=(140, 104, 80))
    d.polygon([(8, 12), (4, 8), (11, 8)], fill=(246, 226, 160))
    d.rectangle((7, 5, 8, 8), fill=(246, 226, 160))


def wall_window(img, d):
    d.rectangle((0, 0, 19, 15), fill=OUTLINE)
    window(d, 2, 2, 16, 12, False, CREAM)
    for x, h in ((3, 5), (7, 7), (12, 4), (15, 6)):        # skyline outside
        d.rectangle((x, 14 - h, x + 2, 13), fill=(48, 56, 88))
        d.point((x + 1, 16 - h), fill=YELLOW)
    d.line((10, 2, 10, 13), fill=CREAM)


def poster(img, d):
    d.rectangle((0, 0, 11, 14), fill=OUTLINE)
    d.rectangle((1, 1, 10, 13), fill=(238, 222, 180))
    d.ellipse((3, 3, 8, 8), fill=(230, 110, 64))
    d.line((3, 10, 8, 10), fill=SCREEN)
    d.line((4, 12, 7, 12), fill=SCREEN)


FURNITURE = {                # name: (width, height, function that draws it)
    "bed": (16, 40, bed),            "table": (16, 18, table),
    "sofa": (32, 22, sofa((176, 70, 72))),
    "sofa_old": (32, 22, sofa((118, 108, 78))),
    "desk": (32, 28, desk),          "shelf": (32, 34, shelf),
    "counter": (16, 24, counter),    "register": (16, 32, register),
    "stove": (16, 28, stove),        "fridge": (16, 34, fridge),
    "plant": (16, 26, plant),        "tv": (16, 26, tv),
    "crate": (16, 22, crate),        "barrel": (16, 24, barrel),
    "cabinet": (16, 32, cabinet),    "stash": (32, 22, stash),
    "stool": (12, 14, stool),        "mat": (16, 16, mat),
    "rug": (48, 32, rug((176, 74, 76))),
    "rug_blue": (48, 32, rug((70, 96, 150))),
    "window": (20, 16, wall_window), "poster": (12, 15, poster),
}


def make_rooms():
    make_floors()
    make_walls()
    for name, (w, h, paint) in FURNITURE.items():
        img = blank(w, h)
        paint(img, ImageDraw.Draw(img))
        save(img, "rooms", name)
