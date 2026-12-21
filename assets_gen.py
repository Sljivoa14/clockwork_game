"""
assets_gen.py
-------------
Draws all the pixel art in the game, using Pillow (PIL).

Why generate art instead of drawing it by hand in an image editor?
- It's reproducible: anyone can run this script and get the same assets.
- Pixel art is really just a grid of colored squares. Below you can literally
  SEE the characters as text: every letter is one pixel of a certain color.
- Zero copyright concerns since every pixel is drawn by code.

Run this whenever you change the art or add a character:
    python assets_gen.py

It writes into assets/characters, assets/city, assets/items, assets/rooms
and assets/vehicles (the room furniture is in assets_rooms.py, the new city
art, cars and weapons in assets_city.py). Older images that sit directly
inside assets/ are not touched.
"""

import os
import random

from PIL import Image, ImageDraw

from characters import EVERYONE

TILE = 16
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
OUTLINE = (30, 22, 38)      # a dark purple looks softer than pure black


# ── Small helpers ─────────────────────────────────────────────────────────────

def shade(color, amount):
    """
    A darker (amount < 0) or lighter (amount > 0) version of a color.
    Shadows drift to blue and highlights to yellow: an old pixel-art trick.
    """
    r, g, b = color[:3]
    if amount < 0:
        k = 1 + amount
        return int(r * k), int(g * k), int(min(255, b * k - 10 * amount))
    return (int(r + (255 - r) * amount),
            int(g + (250 - g) * amount),
            int(b + (max(b, 220) - b) * amount * 0.8))


def blank(w=TILE, h=TILE):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def draw_text_art(rows, palette):
    """Turn a list of text rows into an image. '.' is transparent."""
    img = blank(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter in palette:
                img.putpixel((x, y), palette[letter] + (255,))
    return img


def add_outline(img):
    """Put a dark outline around everything that isn't transparent."""
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3]:
                continue
            for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                inside = 0 <= nx < img.width and 0 <= ny < img.height
                if inside and img.getpixel((nx, ny))[3]:
                    out.putpixel((x, y), OUTLINE + (255,))
                    break
    return out


def speckled(base, spots, rng, w=TILE, h=TILE):
    """A flat color with random pixels: spots = [(color, how_many), ...]"""
    img = Image.new("RGBA", (w, h), base + (255,))
    for color, count in spots:
        for _ in range(count):
            img.putpixel((rng.randrange(w), rng.randrange(h)), color + (255,))
    return img


def save(img, folder, name):
    os.makedirs(os.path.join(OUT_DIR, folder), exist_ok=True)
    img.save(os.path.join(OUT_DIR, folder, name + ".png"))


# ── Characters (16x24 pixels per frame) ───────────────────────────────────────
# h/H hair      s/S skin     e eyes      j/J jacket    t shirt
# a/A/n = the arm that holds the weapon (sleeve, sleeve shadow, hand)
# b/B/m = the other arm      g belt      p/P pants     o/O boots
# c/C/K/k = headwear (color, shadow, shine, brim)
# q/Q = face mask (bandana)   w/x = track jacket stripes (x is on the weapon arm)

HEADS = {
    "down": ["................",
             ".....hhhhhh.....",
             "....hhHHHhhh....",
             "....hhhhhhhh....",
             "....hhsshhsh....",
             "....hsessesh....",
             "....ssessess....",
             ".....ssssss.....",
             ".....SSssSS....."],
    "up":   ["................",
             ".....hhhhhh.....",
             "....hhHHHhhh....",
             "....hhhhhhhh....",
             "....hhhhhhhh....",
             "....hhhhhhhh....",
             "....hhhhhhhh....",
             ".....hhhhhh.....",
             "......SSSS......"],
    "side": ["................",
             ".....hhhhhh.....",
             "....hhhHHHhh....",
             "....hhhhhhhh....",
             "....hhhhhsss....",
             "....hhhssses....",
             "....hhhsssess...",
             ".....hSsssss....",
             ".....SSssss....."],
}

BODIES = {
    "down": [".....jjSSjj.....",
             "...ajjjttjjjb...",
             "..aaJjjttjjJbb..",
             "..aaJjjttjjJbb..",
             "..aaJjjttjjJbb..",
             "..AAJjjjjjjJBB..",
             "..nnJJJJJJJJmm..",
             "....gggggggg...."],
    "up":   [".....jjjjjj.....",
             "...bjjjjjjjja...",
             "..bbJjjjjjjJaa..",
             "..bbJjjjjjjJaa..",
             "..bbJjjjjjjJaa..",
             "..BBJjjJJjjJAA..",
             "..mmJJJJJJJJnn..",
             "....gggggggg...."],
    "side": ["......jjjj......",
             ".....jjjjjt.....",
             ".....JaaaJt.....",
             ".....JaaaJj.....",
             ".....JaaaJj.....",
             ".....JAAAJj.....",
             ".....JJnnJJ.....",
             ".....gggggg....."],
}

# Each list is: standing, one step, the other step
LEGS_FRONT = [
    ["....pppppppp....",
     "....pppPPppp....",
     "....ppp..ppp....",
     "....PPp..pPP....",
     "....ooo..ooo....",
     "....ooo..ooo...."],
    ["....pppppppp....",
     "....pppPPppp....",
     "....ppp..PPP....",
     "....ppp..OOO....",
     "....ooo.........",
     "....ooo........."],
    ["....pppppppp....",
     "....pppPPppp....",
     "....PPP..ppp....",
     "....OOO..ppp....",
     ".........ooo....",
     ".........ooo...."],
]
LEGS_SIDE = [
    [".....pppppp.....",
     ".....Pppppp.....",
     "......pppp......",
     "......Pppp......",
     "......oooo......",
     "......ooooo....."],
    [".....pppppp.....",
     ".....PPpppp.....",
     "....PPP.pppp....",
     "....PP...ppp....",
     "...OOO...oooo...",
     "...OO....oooo..."],
    [".....pppppp.....",
     ".....ppPPPP.....",
     "....ppp.PPPP....",
     "....pp...PPP....",
     "...ooo...OOOO...",
     "...oo....OOOO..."],
]


def put_row(rows, y, text):
    """Stamp `text` over row y, where '.' means 'keep what was there'."""
    rows[y] = "".join(new if new != "." else old
                      for new, old in zip(text, rows[y]))


def style_head(view, look):
    """The head rows for this view, with hair style, beard, hat..."""
    rows = list(HEADS[view])
    style = look.get("hair_style", "short")
    extras = look.get("extras", [])
    wear = look.get("headwear")

    if style == "bald":
        rows = [r.replace("h", "s").replace("H", "s") for r in rows]
    if style == "bun":
        if view == "side":
            put_row(rows, 3, "..hh............")
            put_row(rows, 4, "..hhh...........")
        elif view == "up":
            put_row(rows, 3, "......HHHH......")
            put_row(rows, 4, "......HHHH......")

    if "beard" in extras and view == "down":
        put_row(rows, 7, ".....hssssh.....")
        put_row(rows, 8, ".....hhhhhh.....")
    elif "beard" in extras and view == "side":
        put_row(rows, 7, "......hhssh.....")
        put_row(rows, 8, "......hhhhh.....")

    if "mask" in extras:                     # a bandana over nose and mouth
        if view == "down":
            put_row(rows, 6, "....qqqqqqqq....")
            put_row(rows, 7, ".....qqQqqq.....")
            put_row(rows, 8, ".....QQqqQQ.....")
        elif view == "side":
            put_row(rows, 6, ".......qqqqq....")
            put_row(rows, 7, "......qqqqqq....")
            put_row(rows, 8, ".....QQqqqq.....")
        else:                                 # the knot at the back
            put_row(rows, 7, ".......qq.......")
            put_row(rows, 8, "......qQQq......")

    if "shades" in extras and view == "down":
        put_row(rows, 5, ".....eeeeee.....")
        put_row(rows, 6, ".....eesSee.....")
    elif "shades" in extras and view == "side":
        put_row(rows, 5, ".......eeeee....")

    if wear:
        put_row(rows, 1, ".....cccccc.....")
        put_row(rows, 2, "....ccKKKccc....")
        put_row(rows, 3, "....cccccccc....")
    if wear == "cap":
        put_row(rows, 4, {"down": "....kkkkkkkk....",
                          "up":   "....CCCCCCCC....",
                          "side": "....CCCCkkkkkk.."}[view])
    elif wear == "bucket":                    # bucket hat with a soft brim
        put_row(rows, 3, "....cccccccc....")
        put_row(rows, 4, "...kCCCCCCCCk...")
    elif wear == "beanie":
        put_row(rows, 4, "....CCCCCCCC....")
    elif wear == "hat":
        put_row(rows, 3, "....kkkkkkkk....")
        put_row(rows, 4, "..CccccccccccC..")
    elif wear == "hood":
        put_row(rows, 4, {"down": "....ccCCCCcc....",
                          "up":   "....cccccccc....",
                          "side": "....cccccCC....."}[view])
        for y in (5, 6, 7):
            put_row(rows, y, {"down": "....C......C....",
                              "up":   "....cccccccc....",
                              "side": "....ccC........."}[view])
        put_row(rows, 8, {"down": "....Cc....cC....",
                          "up":   "....CCCCCCCC....",
                          "side": "....cccC........"}[view])
    return rows


def style_body(view, look):
    """The body rows for this view, with badge, long hair, short sleeves."""
    rows = list(BODIES[view])
    if "badge" in look.get("extras", []):
        rows = [r.replace("t", "j") for r in rows]
        if view == "down":
            put_row(rows, 2, ".........t......")
            put_row(rows, 3, ".........t......")
    if look.get("hair_style") == "long":
        if view == "down":
            put_row(rows, 0, "....h......h....")
            put_row(rows, 1, "....h......h....")
        elif view == "up":
            put_row(rows, 0, "....hhhhhhhh....")
            put_row(rows, 1, "....hhHhhHhh....")
            put_row(rows, 2, ".....hhhhhh.....")
        else:
            put_row(rows, 0, "....hhh.........")
            put_row(rows, 1, "....hh..........")
    if "stripes" in look.get("extras", []):   # a track jacket: stripes down the sleeves
        if view == "side":
            for y in (2, 3, 4, 5):
                rows[y] = rows[y][:7] + "x" + rows[y][8:]
        else:
            weapon_col, other_col = (2, 13) if view == "down" else (13, 2)
            for y in (1, 2, 3, 4, 5):
                row = list(rows[y])
                if row[weapon_col] in "aA":
                    row[weapon_col] = "x"
                if row[other_col] in "bB":
                    row[other_col] = "w"
                rows[y] = "".join(row)
    if look.get("sleeves") == "short":        # bare forearms
        for y in (4, 5):
            for sleeve, skin in (("a", "n"), ("A", "n"), ("b", "m"), ("B", "m")):
                rows[y] = rows[y].replace(sleeve, skin)
    return rows


def make_palette(look):
    """Which color each letter stands for, for this character."""
    hat = look.get("hat", (0, 0, 0))
    jacket = look["jacket"]
    return {
        "h": look["hair"],           "H": shade(look["hair"], 0.22),
        "s": look["skin"],           "S": shade(look["skin"], -0.22),
        "j": jacket,                 "J": shade(jacket, -0.28),
        "a": shade(jacket, 0.10),    "A": shade(jacket, -0.16),
        "b": shade(jacket, 0.04),    "B": shade(jacket, -0.20),
        "n": look["skin"],           "m": shade(look["skin"], -0.1),
        "p": look["pants"],          "P": shade(look["pants"], -0.28),
        "o": look["boots"],          "O": shade(look["boots"], -0.35),
        "c": hat,                    "C": shade(hat, -0.28),
        "K": shade(hat, 0.25),       "k": shade(hat, -0.5),
        "t": look["shirt"],          "e": (34, 26, 40),
        "g": shade(look["pants"], -0.45),
        "q": look.get("mask", (36, 34, 44)), "Q": shade(look.get("mask", (36, 34, 44)), -0.3),
        "w": look.get("stripe", (240, 240, 236)), "x": look.get("stripe", (240, 240, 236)),
    }


def make_character_frame(look, view, step, armed):
    """Draw one 16x24 picture of a character."""
    pal = make_palette(look)
    upper = style_head(view, look) + style_body(view, look)

    if armed:
        # Remove the weapon arm: the game draws that one itself.
        # Behind the arm there's jacket (side view) or nothing (front, back).
        behind = "j" if view == "side" else "."
        for letter in "aAnx":
            upper = [r.replace(letter, behind) for r in upper]
    elif step and view != "side":
        # Swing the arms: one hand comes up as the opposite leg goes forward
        hand, sleeve = ("n", "A") if step == 1 else ("m", "B")
        upper[15] = upper[15].replace(hand, ".")
        upper[14] = upper[14].replace(sleeve, hand)

    img = blank(TILE, 24)
    legs = draw_text_art((LEGS_SIDE if view == "side" else LEGS_FRONT)[step], pal)
    img.paste(legs, (0, 17), legs)

    if "coat" in look.get("extras", []):          # coat tails over the legs
        d = ImageDraw.Draw(img)
        x0, x1 = (5, 10) if view == "side" else (4, 11)
        d.rectangle((x0, 17, x1, 19), fill=pal["j"])
        d.line((x0, 19, x1, 19), fill=pal["J"])
        if view == "down":
            d.rectangle((7, 18, 8, 19), fill=pal["P"])

    body = draw_text_art(upper, pal)
    img.paste(body, (0, 1 if step else 0), body)   # bob up and down while walking
    return add_outline(img)


def make_character_sheet(look):
    """
    One sheet per character: 6 columns x 3 rows of 16x24 frames.
        columns 0-2 : standing, step, other step
        columns 3-5 : the same, but without the weapon arm
        rows        : facing down, up, right (left is a mirror image)
    """
    sheet = blank(TILE * 6, 24 * 3)
    for row, view in enumerate(("down", "up", "side")):
        for column in range(6):
            frame = make_character_frame(look, view, column % 3, armed=column >= 3)
            sheet.paste(frame, (column * TILE, row * 24))
    return sheet


# ── Weapons and cash ──────────────────────────────────────────────────────────

def make_items():
    """Money. The weapons and gear are drawn in assets_city.py."""
    cash = {"g": (96, 184, 104), "G": (58, 132, 78), "l": (190, 236, 170)}
    save(add_outline(draw_text_art([
        "............",
        ".gggggggggg.",
        ".gGGGllGGGg.",
        ".gGGlggllGg.",
        ".gGGGllGGGg.",
        ".gggggggggg.",
        "............"], cash)), "items", "cash")


# ── City ground and trees ─────────────────────────────────────────────────────

def make_ground():
    rng = random.Random(4)
    grass, light, dark = (78, 138, 78), (94, 158, 84), (62, 116, 74)
    for i in range(4):
        img = speckled(grass, [(light, 12), (dark, 12)], rng)
        for _ in range(3):                                # little blades
            x, y = rng.randrange(1, 14), rng.randrange(2, 15)
            for dx, dy, c in ((0, 0, dark), (-1, -1, light), (1, -1, light)):
                img.putpixel((x + dx, y + dy), c + (255,))
        if i == 3:                                        # flowers
            for c in ((250, 226, 120), (240, 130, 140), (244, 240, 230)):
                x, y = rng.randrange(2, 14), rng.randrange(2, 14)
                img.putpixel((x, y), c + (255,))
                img.putpixel((x, y + 1), dark + (255,))
        save(img, "city", f"grass_{i}")

    for i in range(3):
        img = speckled((72, 70, 86), [((80, 78, 94), 14), ((64, 62, 78), 14)], rng)
        if i == 2:                                        # a crack
            x, y = 3, 4
            for _ in range(9):
                img.putpixel((x, y), (50, 48, 64, 255))
                x, y = x + 1, max(0, min(15, y + rng.choice((-1, 0, 1, 1))))
        save(img, "city", f"road_{i}")

    for i in range(2):
        img = speckled((178, 172, 170), [((188, 182, 178), 12), ((166, 160, 162), 12)], rng)
        d = ImageDraw.Draw(img)
        line = (150, 144, 150)
        for y in (0, 8):
            d.line((0, y, 15, y), fill=line)
            d.line((0, y + 1, 15, y + 1), fill=(192, 188, 182))
        d.line((0, 0, 0, 7), fill=line)
        d.line((8, 8, 8, 15), fill=line)
        if i == 1:
            d.point([(4, 4), (5, 5), (6, 5), (12, 12)], fill=(140, 134, 142))
        save(img, "city", f"sidewalk_{i}")

    # The brick wall around the city
    img = Image.new("RGBA", (TILE, TILE), (150, 84, 74, 255))
    d = ImageDraw.Draw(img)
    for row in range(4):
        y = row * 4
        d.line((0, y, 15, y), fill=(172, 102, 86))
        d.line((0, y + 3, 15, y + 3), fill=(104, 58, 62))
        for x in range(4 if row % 2 else 0, 16, 8):
            d.line((x, y, x, y + 3), fill=(104, 58, 62))
    save(img, "city", "border")


def make_tree(colors, balls, seed):
    """Leaves are overlapping balls, each lit from the top-left."""
    rng = random.Random(seed)
    img = blank(28, 36)
    d = ImageDraw.Draw(img)
    d.rectangle((12, 25, 15, 34), fill=(116, 78, 58))
    d.line((12, 25, 12, 34), fill=(146, 102, 70))
    d.line((15, 25, 15, 34), fill=(80, 52, 48))
    d.point([(11, 34), (16, 34)], fill=(80, 52, 48))
    for cx, cy, r in balls:
        for y in range(max(1, cy - r), min(35, cy + r + 1)):
            for x in range(max(1, cx - r), min(27, cx + r + 1)):
                dx, dy = x - cx, y - cy
                if dx * dx + dy * dy > r * r + 1:
                    continue
                light = (-dx - dy * 1.3) / (r * 1.6) + rng.uniform(-0.22, 0.22)
                tone = 0 if light > 0.55 else 1 if light > 0 else 2 if light > -0.6 else 3
                img.putpixel((x, y), colors[tone] + (255,))
    return add_outline(img)


def make_trees():
    green = [(150, 200, 96), (88, 158, 82), (54, 118, 74), (36, 82, 66)]
    autumn = [(250, 196, 92), (226, 136, 64), (180, 88, 62), (122, 56, 60)]
    save(make_tree(green, [(8, 16, 7), (19, 16, 7), (14, 20, 8), (13, 9, 8)], 1), "city", "tree_0")
    save(make_tree(autumn, [(9, 17, 7), (19, 15, 6), (15, 19, 7), (14, 10, 8)], 2), "city", "tree_1")


# ── Building fronts ───────────────────────────────────────────────────────────
# One 64x32 sheet per style:
#   (0,0)  roof                  (0,16) wall, dark window   (16,16) wall, lit window
#   (32,0) ground floor, 16x32   (48,0) door, 16x32

def window(d, x, y, w, h, lit, frame):
    """A window with its frame. Lit windows glow yellow."""
    glass = (250, 214, 120) if lit else (74, 104, 140)
    shine = (255, 244, 190) if lit else (130, 170, 196)
    d.rectangle((x - 1, y - 1, x + w, y + h), fill=frame)
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=glass)
    d.line((x, y, x + w - 2, y), fill=shine)
    d.line((x, y, x, y + h - 2), fill=shine)


def make_wall(color, pattern, w, h, rng):
    """A plain piece of wall: brick, panel, concrete or wood."""
    img = Image.new("RGBA", (w, h), color + (255,))
    d = ImageDraw.Draw(img)
    dark, light = shade(color, -0.25), shade(color, 0.14)
    if pattern == "brick":
        for row in range(h // 4):
            y = row * 4
            d.line((0, y + 3, w, y + 3), fill=dark)
            for x in range(4 if row % 2 else 0, w, 8):
                d.line((x, y, x, y + 3), fill=dark)
    elif pattern == "panel":
        d.line((0, 0, w, 0), fill=light)
        d.line((0, h - 1, w, h - 1), fill=dark)
        d.line((0, 0, 0, h), fill=dark)
    elif pattern == "concrete":
        for _ in range(w * h // 12):
            img.putpixel((rng.randrange(w), rng.randrange(h)),
                         rng.choice((dark, light)) + (255,))
        d.rectangle((0, h - 2, w, h - 1), fill=dark)
    elif pattern == "wood":
        for y in range(0, h, 4):
            d.line((0, y, w, y), fill=light)
            d.line((0, y + 3, w, y + 3), fill=dark)
    return img


def make_building(name, wall, pattern, roof, trim, front, door):
    rng = random.Random(name)
    sheet = blank(64, 32)
    sheet.paste(speckled(roof, [(shade(roof, 0.08), 12), (shade(roof, -0.12), 12)], rng), (0, 0))

    # Upper floor, once with dark and once with lit windows
    for i, lit in enumerate((False, True)):
        img = make_wall(wall, pattern, 16, 16, rng)
        d = ImageDraw.Draw(img)
        if front == "glass":
            window(d, 2, 3, 13, 9, lit, trim)
            d.line((8, 3, 8, 11), fill=trim)
        elif front == "slits":
            window(d, 3, 3, 3, 9, lit, trim)
            window(d, 10, 3, 3, 9, False, trim)
        else:
            window(d, 4, 3, 8, 9, lit, trim)
            d.line((8, 3, 8, 11), fill=trim)
            d.line((4, 7, 11, 7), fill=trim)
            d.line((2, 13, 13, 13), fill=shade(trim, 0.3))
            d.line((2, 14, 13, 14), fill=shade(wall, -0.25))
        sheet.paste(img, (i * 16, 16))

    # Ground floor
    img = make_wall(wall, pattern, 16, 32, rng)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 29, 15, 31), fill=shade(wall, -0.45))
    if front == "shop":
        window(d, 1, 12, 14, 14, True, trim)
        goods = ((220, 80, 70), (90, 160, 90), (90, 120, 200), (236, 160, 60))
        for k, c in enumerate(goods):
            d.rectangle((2 + k * 3, 21, 3 + k * 3, 24), fill=c)
        d.line((1, 25, 14, 25), fill=(150, 100, 60))
    elif front == "glass":
        window(d, 1, 8, 14, 20, False, trim)
        d.line((8, 8, 8, 27), fill=trim)
        d.line((10, 13, 13, 10), fill=(190, 216, 226))
    elif front == "boarded":
        window(d, 3, 11, 10, 12, False, trim)
        for y in (12, 17, 21):
            d.rectangle((2, y, 13, y + 1), fill=(156, 112, 72))
            d.point([(3, y), (12, y)], fill=(70, 50, 50))
    elif front == "slits":
        window(d, 3, 10, 3, 15, False, trim)
        window(d, 10, 10, 3, 15, False, trim)
    else:                                                 # home with flowers
        window(d, 4, 11, 8, 12, True, trim)
        d.line((8, 11, 8, 22), fill=trim)
        d.line((4, 16, 11, 16), fill=trim)
        d.rectangle((3, 25, 12, 26), fill=(120, 76, 56))
        d.point([(4, 24), (7, 24), (10, 24)], fill=(236, 110, 120))
        d.point([(5, 24), (8, 24), (11, 24)], fill=(90, 160, 90))
    sheet.paste(img, (32, 0))

    # Door
    img = make_wall(wall, pattern, 16, 32, rng)
    d = ImageDraw.Draw(img)
    d.rectangle((1, 6, 14, 31), fill=trim)
    d.rectangle((3, 8, 12, 30), fill=door)
    d.line((3, 8, 3, 30), fill=shade(door, 0.25))
    d.line((12, 8, 12, 30), fill=shade(door, -0.3))
    if front in ("shop", "glass"):
        d.rectangle((5, 10, 10, 24), fill=(74, 104, 140))
        d.line((5, 10, 5, 23), fill=(150, 186, 206))
    else:
        d.rectangle((5, 10, 10, 16), fill=shade(door, -0.25))
        d.rectangle((5, 19, 10, 27), fill=shade(door, -0.25))
    d.point([(11, 18), (11, 19)], fill=(250, 214, 120))
    d.line((1, 31, 14, 31), fill=(150, 144, 150))
    sheet.paste(img, (48, 0))
    save(sheet, "city", f"building_{name}")


def make_buildings():
    cream = (236, 222, 190)
    make_building("flat", (172, 84, 70), "brick", (104, 92, 104), cream, "home", (70, 110, 104))
    make_building("diner", (96, 160, 168), "wood", (188, 92, 84), (244, 236, 214), "shop", (206, 70, 66))
    make_building("office", (92, 112, 146), "panel", (96, 104, 126), (52, 60, 88), "glass", (60, 72, 104))
    make_building("shop", (226, 190, 130), "wood", (150, 100, 82), (120, 70, 58), "shop", (120, 70, 58))
    make_building("tenement", (150, 124, 96), "brick", (92, 80, 80), (92, 70, 62), "boarded", (104, 70, 54))
    make_building("brutalist", (136, 134, 142), "concrete", (112, 110, 120), (70, 68, 82), "slits", (66, 62, 76))

    img = blank(18, 16)                                   # rooftop air conditioner
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 17, 15), fill=OUTLINE)
    d.rectangle((1, 1, 16, 9), fill=(196, 200, 206))
    d.rectangle((1, 10, 16, 14), fill=(136, 140, 154))
    d.ellipse((5, 2, 12, 8), fill=(86, 90, 108))
    d.line((6, 5, 11, 5), fill=(196, 200, 206))
    d.line((3, 12, 14, 12), fill=(96, 100, 116))
    save(img, "city", "roof_ac")

    img = blank(20, 14)                                   # skylight
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 19, 13), fill=OUTLINE)
    d.rectangle((1, 1, 18, 12), fill=(206, 204, 200))
    window(d, 3, 3, 6, 8, True, (120, 118, 126))
    window(d, 11, 3, 6, 8, True, (120, 118, 126))
    save(img, "city", "roof_skylight")


def main():
    from assets_rooms import make_rooms
    for char in EVERYONE:
        save(make_character_sheet(char["look"]), "characters", char["id"])
    make_items()
    make_ground()
    make_trees()
    make_buildings()
    make_rooms()
    from assets_city import make_city_art
    make_city_art()
    print(f"Done! All art was written to {OUT_DIR}")


if __name__ == "__main__":
    main()
