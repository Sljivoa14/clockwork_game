"""
assets_city.py
--------------
Draws the art that came with the big cities: water, beaches, squares,
parking lots and docks, street lamps and traffic lights, the new building
fronts, every car, the melee weapons, the ultras gear and the furniture of
the new rooms (pub, police, hospital, station...).

You don't run this file yourself: assets_gen.py calls make_city_art().
"""

import random

from PIL import Image, ImageDraw

from assets_gen import TILE, OUTLINE, shade, blank, speckled, add_outline, save, window, make_building
from assets_rooms import box, WOOD, DARK_WOOD, CREAM, METAL, SCREEN, YELLOW
from data.clubs import CLUBS
from vehicle import CAR_TYPES


# ── Ground tiles ──────────────────────────────────────────────────────────────

def make_tiles():
    rng = random.Random(21)
    for i in range(3):                                    # water with little waves
        img = speckled((58, 110, 178), [((66, 122, 190), 20), ((50, 98, 164), 20)], rng)
        d = ImageDraw.Draw(img)
        for k in range(2):
            x, y = rng.randrange(1, 11), rng.randrange(2, 14)
            d.line((x, y, x + 3, y), fill=(120, 170, 220))
        save(img, "city", f"water_{i}")
    for i in range(2):                                    # sand
        img = speckled((226, 204, 146), [((236, 216, 162), 18), ((206, 184, 130), 18)], rng)
        if i == 1:
            img.putpixel((5, 9), (244, 240, 230, 255))    # a shell
            img.putpixel((6, 9), (240, 180, 170, 255))
        save(img, "city", f"sand_{i}")
    img = speckled((176, 144, 102), [((188, 156, 112), 16), ((156, 126, 92), 16)], rng)
    save(img, "city", "path")                             # park path
    for i in range(2):                                    # plaza stones (tinted per city)
        img = Image.new("RGBA", (TILE, TILE), (186, 180, 172, 255))
        d = ImageDraw.Draw(img)
        d.line((0, 0, 15, 0), fill=(160, 154, 150))
        d.line((0, 0, 0, 15), fill=(160, 154, 150))
        d.line((8, 0, 8, 15), fill=(168, 162, 158))
        d.line((0, 8, 15, 8), fill=(168, 162, 158))
        if i == 1:
            d.point([(3, 4), (12, 11), (11, 3)], fill=(150, 144, 142))
        save(img, "city", f"plaza_{i}")
    img = speckled((88, 88, 100), [((96, 96, 108), 14), ((80, 80, 92), 14)], rng)
    save(img, "city", "parking")
    img = blank()                                         # wooden planks on the water
    d = ImageDraw.Draw(img)
    for x in range(0, 16, 4):
        d.rectangle((x, 0, x + 3, 15), fill=(150, 108, 74))
        d.line((x + 3, 0, x + 3, 15), fill=(104, 72, 56))
        d.point([(x + 1, 3), (x + 1, 12)], fill=(90, 60, 50))
    save(img, "city", "dock")


# ── Things standing in the city ───────────────────────────────────────────────

def make_props():
    # Palm tree
    img = blank(28, 40)
    d = ImageDraw.Draw(img)
    for y in range(14, 39):
        x = 13 + int((y - 14) * 0.08)
        d.rectangle((x, y, x + 2, y), fill=(150, 108, 70) if y % 3 else (120, 84, 58))
    leaves = (78, 162, 84)
    for dx, dy in ((-11, 4), (11, 4), (-8, -2), (8, -2), (-12, 9), (12, 9), (0, -4)):
        d.line((14, 13, 14 + dx, 13 + dy), fill=leaves, width=3)
        d.line((14, 12, 14 + dx, 12 + dy), fill=(130, 206, 110))
    d.ellipse((11, 11, 17, 16), fill=(100, 80, 50))
    save(add_outline(img), "city", "palm")

    # Shipping containers, two tiles wide
    for i, color in enumerate(((196, 72, 62), (62, 118, 168), (90, 150, 92))):
        img = blank(32, 26)
        d = ImageDraw.Draw(img)
        box(d, 0, 0, 31, 25, color, top=7)
        for x in range(3, 30, 3):
            d.line((x, 9, x, 23), fill=shade(color, -0.25))
        d.rectangle((26, 11, 28, 22), fill=shade(color, -0.4))
        save(img, "city", f"container_{i}")

    img = blank(12, 9)                                    # park bench
    d = ImageDraw.Draw(img)
    box(d, 0, 0, 11, 5, WOOD, top=1)
    d.line((1, 6, 1, 8), fill=OUTLINE)
    d.line((10, 6, 10, 8), fill=OUTLINE)
    save(img, "city", "bench")

    img = blank(24, 26)                                   # beach umbrella
    d = ImageDraw.Draw(img)
    d.line((12, 8, 12, 25), fill=(120, 110, 120), width=1)
    for k in range(6):
        color = (230, 80, 70) if k % 2 else (244, 240, 228)
        d.pieslice((0, 0, 23, 16), 180 + k * 30, 210 + k * 30, fill=color)
    save(add_outline(img), "city", "umbrella")

    img = blank(20, 58)                                   # stadium floodlight
    d = ImageDraw.Draw(img)
    d.rectangle((9, 12, 10, 57), fill=(150, 150, 166))
    box(d, 0, 0, 19, 12, (90, 90, 106))
    for x in range(3, 18, 4):
        for y in (3, 7):
            d.rectangle((x, y, x + 1, y + 1), fill=(255, 250, 220))
    save(img, "city", "floodlight")

    img = blank(8, 28)                                    # street lamp
    d = ImageDraw.Draw(img)
    d.rectangle((3, 5, 4, 27), fill=(60, 58, 74))
    d.rectangle((1, 0, 6, 4), fill=(60, 58, 74))
    d.rectangle((2, 2, 5, 4), fill=(255, 230, 150))
    d.rectangle((2, 26, 5, 27), fill=(40, 38, 52))
    save(img, "city", "lamp")

    img = blank(5, 22)                                    # traffic light (the lamp is drawn by game.py)
    d = ImageDraw.Draw(img)
    d.rectangle((2, 7, 2, 21), fill=(60, 58, 74))
    d.rectangle((0, 0, 4, 7), fill=OUTLINE)
    d.rectangle((1, 1, 3, 6), fill=(40, 38, 50))
    save(img, "city", "signal")


def make_more_buildings():
    cream = (236, 222, 190)
    make_building("tower", (110, 130, 166), "panel", (100, 108, 130), (60, 70, 100), "glass", (60, 72, 104))
    make_building("warehouse", (140, 132, 120), "concrete", (120, 112, 104), (92, 80, 70), "slits", (110, 90, 70))
    make_building("pub", (64, 92, 70), "wood", (120, 70, 60), (200, 170, 110), "shop", (120, 60, 50))
    make_building("fanshop", (230, 220, 200), "panel", (150, 100, 82), (60, 60, 80), "shop", (196, 60, 60))
    make_building("gearshop", (96, 90, 96), "brick", (80, 76, 84), (60, 56, 64), "boarded", (70, 60, 66))
    make_building("police", (96, 116, 168), "panel", (84, 96, 130), (230, 230, 236), "glass", (52, 64, 120))
    make_building("hospital", (232, 234, 236), "panel", (200, 204, 210), (200, 70, 70), "glass", (130, 170, 196))
    make_building("station", (178, 120, 92), "brick", (120, 108, 112), cream, "glass", (90, 70, 60))
    make_building("hotel", (200, 140, 110), "brick", (130, 90, 96), cream, "home", (120, 60, 90))
    make_building("garage", (150, 150, 156), "concrete", (120, 120, 128), (220, 180, 60), "slits", (90, 90, 100))


# ── Cars, seen from above, pointing right ────────────────────────────────────

CAR_COLORS = {
    "hatch":  [(206, 72, 66), (72, 120, 196), (236, 232, 220), (96, 168, 100)],
    "taxi":   [(244, 196, 56)],
    "sports": [(232, 60, 60), (250, 200, 60), (40, 40, 52)],
    "van":    [(236, 236, 230), (90, 110, 160), (180, 120, 70)],
    "pickup": [(160, 60, 50), (70, 90, 80), (200, 190, 170)],
    "police": [(240, 240, 246)],
}


def make_car(kind, color):
    spec = CAR_TYPES[kind]
    L, W = spec["length"], spec["width"]
    img = blank(L, W)
    d = ImageDraw.Draw(img)
    dark, light = shade(color, -0.35), shade(color, 0.3)
    for x in (3, L - 7):                                  # wheels
        d.rectangle((x, 0, x + 4, W - 1), fill=(30, 28, 36))
    d.rounded_rectangle((0, 1, L - 1, W - 2), radius=3, fill=OUTLINE)
    d.rounded_rectangle((1, 2, L - 2, W - 3), radius=2, fill=color)
    d.line((2, 2, L - 3, 2), fill=light)
    d.line((2, W - 3, L - 3, W - 3), fill=dark)
    glass, glass_light = (70, 96, 130), (140, 176, 206)
    if kind in ("van",):
        d.rectangle((L - 8, 3, L - 5, W - 4), fill=glass)          # windscreen
        d.line((L - 8, 3, L - 8, W - 4), fill=glass_light)
        d.rectangle((3, 3, L - 10, W - 4), fill=light)              # flat roof
        d.line((3, W // 2, L - 10, W // 2), fill=color)
    elif kind == "pickup":
        d.rectangle((L - 10, 3, L - 7, W - 4), fill=glass)
        d.rectangle((L - 15, 3, L - 11, W - 4), fill=light)        # cab roof
        d.rectangle((2, 3, L - 17, W - 4), fill=dark)              # open bed
        d.rectangle((3, 4, L - 18, W - 5), fill=shade(color, -0.55))
    else:
        front = 7 if kind == "sports" else 8
        d.rectangle((L - front - 3, 3, L - front, W - 4), fill=glass)
        d.line((L - front - 3, 3, L - front - 3, W - 4), fill=glass_light)
        roof_end = L - front - 4
        roof_start = 6 if kind != "sports" else 8
        d.rectangle((roof_start, 3, roof_end, W - 4), fill=light if kind != "police" else color)
        d.rectangle((roof_start - 2, 3, roof_start - 1, W - 4), fill=glass)
    if kind == "taxi":
        d.rectangle((L // 2 - 2, W // 2 - 2, L // 2 + 1, W // 2 + 1), fill=OUTLINE)
        d.rectangle((L // 2 - 1, W // 2 - 1, L // 2, W // 2), fill=(255, 250, 200))
    if kind == "police":
        d.rectangle((2, 3, 5, W - 4), fill=(40, 60, 140))
        d.rectangle((L - 6, 3, L - 3, W - 4), fill=(40, 60, 140))
        d.rectangle((L // 2 - 1, 2, L // 2, W - 3), fill=OUTLINE)    # light bar
    if kind == "sports":
        d.line((2, W // 2, L - 3, W // 2), fill=(250, 250, 250))     # racing stripe
    d.point([(L - 2, 3), (L - 2, W - 4)], fill=(255, 250, 210))     # headlights
    d.point([(1, 3), (1, W - 4)], fill=(200, 50, 50))               # tail lights
    return img


def make_cars():
    for kind, colors in CAR_COLORS.items():
        assert len(colors) == CAR_TYPES[kind]["colors"], kind
        for i, color in enumerate(colors):
            save(make_car(kind, color), "vehicles", f"{kind}_{i}")


# ── Weapons and gear ─────────────────────────────────────────────────────────

def make_items():
    pal = {"b": (60, 40, 34), "B": (110, 76, 54), "s": (210, 200, 180), "g": (90, 150, 100),
           "G": (150, 210, 160), "w": (160, 110, 70), "W": (200, 150, 96), "m": (200, 190, 120),
           "M": (150, 140, 90), "k": (90, 60, 46)}
    save(add_outline(draw([
        ".................",
        ".bbbbbbbbbbbbbbs.",
        ".BBBBBBBBBBBBBbs.",
        "................."], pal)), "items", "belt")
    save(add_outline(draw([
        "..................",
        ".kkwwwwwwwwwwwwww.",
        ".kkWwWwwWwwwWwwW..",
        ".................."], pal)), "items", "stick")
    save(add_outline(draw([
        "............",
        ".gGgggggg...",
        ".gGGGGGGGgg.",
        ".ggggggggg..",
        "............"], pal)), "items", "bottle")
    save(add_outline(draw([
        ".......",
        ".mMmMm.",
        ".mmmmm.",
        ".MmmmM.",
        "......."], pal)), "items", "knuckles")
    save(add_outline(draw([
        "......................",
        ".kkkWWWwwwwwwWWWWWWW..",
        ".kkkwwwwwwwwwWWWWWWWW.",
        ".kkkWWwwwwwwwwwWWWWW..",
        "......................"], pal)), "items", "bat")

    # Little icons for the HUD
    img = blank(12, 12)                                   # flare
    d = ImageDraw.Draw(img)
    d.rectangle((5, 4, 7, 11), fill=(200, 50, 50))
    d.rectangle((5, 4, 7, 5), fill=(240, 230, 220))
    d.ellipse((4, 0, 8, 4), fill=(255, 200, 80))
    d.point((6, 1), fill=(255, 250, 220))
    save(add_outline(img), "items", "flare")
    img = blank(12, 12)                                   # smoke bomb
    d = ImageDraw.Draw(img)
    d.ellipse((2, 4, 9, 11), fill=(90, 90, 104))
    d.rectangle((5, 1, 6, 4), fill=(200, 180, 120))
    d.point([(7, 0), (8, 1)], fill=(220, 220, 230))
    save(add_outline(img), "items", "smoke")
    img = blank(12, 12)                                   # rolled tifo
    d = ImageDraw.Draw(img)
    for x in range(1, 11):
        d.line((x, 3, x, 8), fill=(220, 60, 60) if x % 3 else (250, 230, 120))
    d.ellipse((0, 3, 2, 8), fill=(250, 240, 220))
    save(add_outline(img), "items", "tifo")
    img = blank(12, 12)                                   # flag
    d = ImageDraw.Draw(img)
    d.line((1, 0, 1, 11), fill=(120, 90, 60))
    d.rectangle((2, 1, 10, 6), fill=(80, 140, 220))
    d.rectangle((2, 3, 10, 4), fill=(250, 250, 250))
    save(add_outline(img), "items", "flag")
    img = blank(12, 12)                                   # a little bag of stock
    d = ImageDraw.Draw(img)
    d.rectangle((2, 3, 9, 10), fill=(230, 230, 220))
    d.rectangle((3, 6, 8, 9), fill=(110, 170, 90))
    d.line((2, 3, 9, 3), fill=(200, 60, 60))
    save(add_outline(img), "items", "bag")


def draw(rows, palette):
    img = blank(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter in palette:
                img.putpixel((x, y), palette[letter] + (255,))
    return img


# ── Room furniture and walls ─────────────────────────────────────────────────

def make_room_art():
    walls = [("pub", (70, 96, 74), (96, 60, 46), True),
             ("police", (150, 166, 196), (60, 70, 110), False),
             ("white", (226, 230, 232), (140, 170, 180), False)]
    for name, color, board, striped in walls:
        img = Image.new("RGBA", (TILE, 32), color + (255,))
        d = ImageDraw.Draw(img)
        if striped:
            for x in (2, 10):
                d.rectangle((x, 0, x + 3, 31), fill=shade(color, 0.1))
        d.rectangle((0, 0, 15, 2), fill=shade(color, -0.3))
        d.rectangle((0, 20 if name == "pub" else 25, 15, 31), fill=board)
        d.line((0, 20 if name == "pub" else 25, 15, 20 if name == "pub" else 25), fill=shade(board, 0.3))
        d.line((0, 31, 15, 31), fill=shade(board, -0.4))
        save(img, "rooms", "wall_" + name)

    pieces = {}

    def piece(name, w, h):
        img = blank(w, h)
        pieces[name] = img
        return img, ImageDraw.Draw(img)

    img, d = piece("pool", 32, 24)
    box(d, 0, 2, 31, 21, DARK_WOOD)
    d.rectangle((3, 4, 28, 17), fill=(52, 130, 80))
    for x, y in ((3, 4), (28, 4), (3, 17), (28, 17), (15, 4), (15, 17)):
        d.point((x, y), fill=OUTLINE)
    for x, y, c in ((9, 10, (250, 250, 250)), (20, 9, (220, 60, 60)), (22, 12, (250, 210, 60))):
        d.rectangle((x, y, x + 1, y + 1), fill=c)
    d.line((5, 14, 13, 11), fill=(200, 170, 110))

    img, d = piece("taps", 16, 28)
    box(d, 0, 12, 15, 27, DARK_WOOD, top=3)
    for x in (3, 7, 11):
        d.rectangle((x, 2, x + 1, 12), fill=METAL)
        d.rectangle((x - 1, 1, x + 2, 3), fill=(220, 180, 70))

    img, d = piece("flagstand", 16, 34)
    d.rectangle((7, 1, 8, 33), fill=(130, 100, 70))
    d.ellipse((6, 0, 9, 3), fill=(230, 200, 90))
    d.rectangle((4, 31, 11, 33), fill=OUTLINE)

    img, d = piece("cell", 16, 34)
    box(d, 0, 0, 15, 33, (80, 80, 92))
    d.rectangle((1, 1, 14, 32), fill=(40, 38, 48))
    for x in range(2, 15, 3):
        d.line((x, 1, x, 32), fill=(170, 170, 186))
    d.line((1, 12, 14, 12), fill=(170, 170, 186))

    img, d = piece("hospital_bed", 16, 40)
    box(d, 0, 2, 15, 38, (200, 204, 212))
    d.rectangle((2, 4, 13, 10), fill=(250, 250, 250))
    d.rectangle((2, 12, 13, 35), fill=(140, 190, 210))
    d.line((2, 12, 13, 12), fill=(190, 226, 236))

    for name, goods in (("gear_rack", "weapons"), ("scarf_rack", "scarves")):
        img, d = piece(name, 32, 34)
        box(d, 0, 0, 31, 33, (90, 84, 92) if goods == "weapons" else DARK_WOOD)
        d.rectangle((2, 2, 29, 30), fill=(60, 56, 66))
        rng = random.Random(name)
        if goods == "weapons":
            for k, x in enumerate(range(4, 28, 5)):
                c = ((200, 150, 96), (90, 60, 46), (150, 210, 160), (200, 190, 120), (210, 200, 180))[k % 5]
                d.rectangle((x, 4 + k % 2 * 3, x + 1, 26), fill=c)
        else:
            colors = [club["colors"] for club in CLUBS.values()]
            for k, x in enumerate(range(4, 28, 4)):
                main, second = rng.choice(colors)
                for y in range(4, 27, 2):
                    d.line((x, y, x + 2, y), fill=main if y % 4 else second)

    img, d = piece("board", 32, 30)
    box(d, 0, 0, 31, 22, (40, 40, 52))
    d.rectangle((2, 2, 29, 20), fill=(20, 20, 28))
    for y in range(4, 19, 4):
        d.line((4, y, 18, y), fill=(250, 200, 80))
        d.line((21, y, 27, y), fill=(120, 230, 140))
    d.line((8, 23, 8, 29), fill=(90, 90, 104))
    d.line((23, 23, 23, 29), fill=(90, 90, 104))

    img, d = piece("seats", 32, 20)
    for x in range(0, 32, 8):
        box(d, x, 2, x + 7, 15, (70, 110, 170), top=4)
    d.line((1, 16, 30, 16), fill=OUTLINE)
    d.line((2, 17, 2, 19), fill=OUTLINE)
    d.line((29, 17, 29, 19), fill=OUTLINE)

    for name, img in pieces.items():
        save(img, "rooms", name)


def make_city_art():
    make_tiles()
    make_props()
    make_more_buildings()
    make_cars()
    make_items()
    make_room_art()
