"""
world.py
--------
A city: its tiles, roads, buildings, collision, path finding and drawing.

TileMap has everything that cities and rooms (interior.py) share.
City builds one city from its plan (citygen.py).

How a city is made:
    1. Every 12 tiles there is a road, 2 tiles wide. Between the roads are
       the blocks. The plan says what goes in every block.
    2. Next to every road is a sidewalk. Where two roads meet there are
       zebra crossings and traffic lights.
    3. Each block gets its buildings, park, parking lot, beach...
    4. Everything is painted once on one big picture (the "ground").
"""

import heapq
import math
import random
from collections import deque

import pygame

from citygen import make_plan, home_block, turf_side, STADIUM
from data.clubs import CLUBS
from data.countries import CITIES
from data.territory import ZONE_RADIUS, ZONE_ALPHA     # tiles around a pub that belong to its fans
from pixelfont import draw_text, text_width
from settings import TILE_SIZE, BLOCK_SIZE, INK, CREAM
from sprites import load_image

T = TILE_SIZE

# ── What a tile can be ────────────────────────────────────────────────────────
(GRASS, ROAD, SIDEWALK, BUILDING, TREE, BORDER, WATER,
 SAND, PATH, PLAZA, PARKING, DOCK, PROP) = range(13)
SOLID_TILES = {BUILDING, TREE, BORDER, WATER, PROP}

# The four directions cars can drive in
EAST, WEST, SOUTH, NORTH = (1, 0), (-1, 0), (0, 1), (0, -1)
DIRECTIONS = (EAST, WEST, SOUTH, NORTH)

# Every kind of building. "room" is the inside (interior.py), None = locked.
# "art" is the picture sheet in assets/city.
BUILDING_STYLES = {
    "flat":      {"sign": "FLATS",     "room": None,        "art": "flat",      "awning": None},
    "tenement":  {"sign": "FLATS",     "room": None,        "art": "tenement",  "awning": None},
    "diner":     {"sign": "DINER",     "room": "diner",     "art": "diner",     "awning": (206, 70, 66)},
    "shop":      {"sign": "MARKET",    "room": "shop",      "art": "shop",      "awning": (72, 140, 110)},
    "office":    {"sign": "OFFICE",    "room": "office",    "art": "office",    "awning": None},
    "tower":     {"sign": "TOWER",     "room": None,        "art": "tower",     "awning": None},
    "warehouse": {"sign": "WAREHOUSE", "room": "warehouse", "art": "warehouse", "awning": None},
    "depot":     {"sign": "DEPOT",     "room": None,        "art": "brutalist", "awning": None},
    "supplier":  {"sign": "ROOMS",     "room": "supplier",  "art": "tenement",  "awning": None},
    "pub":       {"sign": "PUB",       "room": "pub",       "art": "pub",       "awning": "club"},
    "fanshop":   {"sign": "FAN SHOP",  "room": "fanshop",   "art": "fanshop",   "awning": (226, 180, 60)},
    "gearshop":  {"sign": "GEAR SHOP", "room": "gearshop",  "art": "gearshop",  "awning": None},
    "police":    {"sign": "POLICE",    "room": "police",    "art": "police",    "awning": None},
    "hospital":  {"sign": "HOSPITAL",  "room": "hospital",  "art": "hospital",  "awning": None},
    "station":   {"sign": "STATION",   "room": "station",   "art": "station",   "awning": None},
    "hotel":     {"sign": "HOTEL",     "room": "hotel",     "art": "hotel",     "awning": (120, 60, 90)},
    "garage":    {"sign": "GARAGE",    "room": None,        "art": "garage",    "awning": None},
    "home":      {"sign": "FLATS",     "room": "home",      "art": "flat",      "awning": None},
    "stadium":   {"sign": "STADIUM",   "room": "stadium",   "art": None,        "awning": None},
}
SPECIALS = {"T": "station", "F": "fanshop", "G": "gearshop", "P": "police", "H": "hospital",
            "Y": "hotel", "O": "office", "R": "garage", "1": "pub", "2": "pub",
            "3": "supplier", "4": "supplier"}

MINIMAP_COLORS = {
    GRASS: (74, 128, 74), ROAD: (64, 62, 78), SIDEWALK: (150, 146, 150), BUILDING: (176, 120, 96),
    TREE: (42, 92, 56), BORDER: (60, 40, 46), WATER: (52, 96, 168), SAND: (222, 200, 140),
    PATH: (168, 138, 98), PLAZA: (176, 168, 158), PARKING: (92, 92, 104), DOCK: (140, 102, 72),
    PROP: (120, 110, 100),
}


def tile_center(tile):
    """Where an actor's feet go to stand in the middle of a tile."""
    return tile[0] * T + T / 2, tile[1] * T + 10


class TileMap:
    """
    A grid of tiles you can walk on or not.
    Subclasses must fill in self.solid, a list of rows with True/False.
    """
    exit_tile = None        # rooms have one, the city doesn't
    is_city = False

    def finish(self):
        """Call this once self.solid is ready."""
        self.height = len(self.solid)
        self.width = len(self.solid[0])
        self.npcs = []
        self.vehicles = []
        self.sprites = []   # standing things: (y of their foot, image, x, y)

        # For every walkable tile: the walkable tiles right next to it.
        # Worked out once here, so the path search stays fast during play.
        self._neighbours = {}
        for y in range(self.height):
            for x in range(self.width):
                if not self.solid[y][x]:
                    self._neighbours[(x, y)] = [
                        tile for tile in ((x+1, y), (x-1, y), (x, y+1), (x, y-1))
                        if not self.is_solid(*tile)
                    ]
        # Saved result of distances_to(), so it's only redone when needed
        self._dist_key = None
        self._dist_map = {}

    def is_solid(self, tile_x, tile_y):
        """Everything outside the map counts as solid."""
        if 0 <= tile_x < self.width and 0 <= tile_y < self.height:
            return self.solid[tile_y][tile_x]
        return True

    def is_solid_pixel(self, px, py):
        return self.is_solid(int(px // T), int(py // T))

    def rect_collides(self, rect):
        corners = ((rect.left, rect.top), (rect.right - 1, rect.top),
                   (rect.left, rect.bottom - 1), (rect.right - 1, rect.bottom - 1))
        return any(self.is_solid_pixel(x, y) for x, y in corners)

    def car_blocks(self, old_rect, new_rect):
        """True if a car stands where an actor wants to go."""
        for car in self.vehicles:
            if abs(car.x - new_rect.centerx) < 26 and abs(car.y - new_rect.centery) < 26:
                if car.overlaps_rect(new_rect) and not car.overlaps_rect(old_rect):
                    return True
        return False

    def neighbours(self, tile):
        return self._neighbours.get(tile, [])

    def spot_near(self, tile):
        """
        What can you do from this tile (rooms and the stadium have "spots",
        see interior.py)? Returns None if nothing.
        """
        spots = getattr(self, "spots", {})
        x, y = tile
        for near in ((x, y), (x - 1, y), (x + 1, y), (x, y + 1), (x, y - 1)):
            if near in spots:
                return spots[near]
        return None

    def line_of_sight(self, x1, y1, x2, y2):
        """Can someone at x1, y1 see x2, y2? Buildings, trees and walls block it."""
        distance = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(distance // 8))
        for i in range(1, steps):
            part = i / steps
            if self.is_solid_pixel(x1 + (x2 - x1) * part, y1 + (y2 - y1) * part - 8):
                return False
        return True

    def distances_to(self, tile_x, tile_y, max_steps=60):
        """
        Return {(x, y): steps} for every tile that can reach the target tile
        in at most max_steps steps.

        This is a "breadth-first search": start at the target and spread out
        one tile at a time, like water, never entering solid tiles. A cop then
        just steps to whichever neighbour tile has the smaller number.
        All cops share the result until the player enters a new tile.
        """
        key = (tile_x, tile_y, max_steps)
        if key != self._dist_key:
            target = (tile_x, tile_y)
            dist = {target: 0}
            queue = deque([target])
            while queue:
                tile = queue.popleft()
                steps = dist[tile] + 1
                if steps > max_steps:
                    continue
                for nxt in self._neighbours.get(tile, ()):
                    if nxt not in dist:
                        dist[nxt] = steps
                        queue.append(nxt)
            self._dist_key = key
            self._dist_map = dist
        return self._dist_map

    def sprites_near(self, rect):
        return self.sprites

    def pixel_width(self):
        return self.width * T

    def pixel_height(self):
        return self.height * T

    def draw_ground(self, surface, camera_x, camera_y, time=0.0):
        """The floor was painted once on one big picture: copy a piece of it."""
        surface.blit(self.ground, (-camera_x, -camera_y))


# ── Small helpers for the road grid ───────────────────────────────────────────

def road_line(i, size):
    """True if column (or row) i is part of a road."""
    return BLOCK_SIZE <= i <= size - 11 and i % BLOCK_SIZE < 2


def block_of(i):
    """Which block a column (or row) that is not a road belongs to."""
    return (i - 2) // BLOCK_SIZE if i >= 2 else 0


def block_range(b, blocks, size):
    """(first, last) column of block b, including its sidewalks."""
    first = BLOCK_SIZE * b + (2 if b > 0 else 1)
    last = BLOCK_SIZE * b + 11 if b < blocks - 1 else size - 2
    return first, last


def lot_range(b, blocks, size):
    """(first, last) column of block b without its sidewalks."""
    first, last = block_range(b, blocks, size)
    return first + (1 if b > 0 else 0), last - (1 if b < blocks - 1 else 0)


# ── The city ──────────────────────────────────────────────────────────────────

class City(TileMap):
    is_city = True

    def __init__(self, city_id, home=None, tags=None):
        """
        home: (character id, club id) to put an apartment in the city, or None
        tags: {"x,y": club id} graffiti that was sprayed before (from the save)
        """
        self.city_id = city_id
        self.data = CITIES[city_id]
        self.name = self.data["name"]
        clubs = self.data["clubs"]                    # one club owns the whole city,
        self.clubs = {"west": clubs[0], "east": clubs[-1]}   # two clubs share it
        self.rng = random.Random(self.data["seed"])
        self.plan = make_plan(city_id)
        self.blocks_x, self.blocks_y = len(self.plan[0]), len(self.plan)
        self.home_block = None
        self.home_car_spot = None
        if home and CLUBS[home[1]]["city"] == city_id:
            side = CLUBS[home[1]]["turf"]
            self.home_block = home_block(self.plan, city_id, side, home[0])

        self._generate()
        self._make_zones()
        self.solid = [[tile in SOLID_TILES for tile in row] for row in self.map]
        self.finish()
        self._find_roads()
        self._make_pedestrian_paths()
        self.tags = dict(tags or {})
        self._paint()
        self._make_minimap()

    # ── 1-3. Tiles ─────────────────────────────────────────────────────────────

    def _generate(self):
        W, H = self.blocks_x * BLOCK_SIZE, self.blocks_y * BLOCK_SIZE
        self.map = [[GRASS] * W for _ in range(H)]
        self.buildings = []
        self.doors = {}              # tile in front of a door -> its building
        self.parking_spots = []      # (x, y, angle) for parked cars
        self.tag_spots = {}          # tile -> graffiti spot
        self.containers = []         # (x, y, color) of shipping containers
        self.trees = []              # (tile, kind)
        self.decor = []              # (image name, x, y, foot)

        # Roads, unless both sides are stadium or water
        for y in range(H):
            for x in range(W):
                vertical, horizontal = road_line(x, W), road_line(y, H)
                if not (vertical or horizontal):
                    continue
                xs = [x // BLOCK_SIZE - 1, x // BLOCK_SIZE] if vertical else [block_of(x)]
                ys = [y // BLOCK_SIZE - 1, y // BLOCK_SIZE] if horizontal else [block_of(y)]
                kinds = {self.plan[by][bx] for by in ys for bx in xs}
                if kinds == {"S"}:
                    self.map[y][x] = PLAZA
                elif kinds == {"w"}:
                    self.map[y][x] = WATER
                else:
                    self.map[y][x] = ROAD
        # Sidewalks: everything right next to a road
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if self.map[y][x] != ROAD and any(
                        self.map[y + dy][x + dx] == ROAD for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    self.map[y][x] = SIDEWALK

        # The blocks
        for by, row in enumerate(self.plan):
            for bx, letter in enumerate(row):
                self._fill_block(bx, by, letter, W, H)
        self._add_stadium(W, H)

        for x in range(W):
            self.map[0][x] = self.map[H - 1][x] = BORDER
        for y in range(H):
            self.map[y][0] = self.map[y][W - 1] = BORDER

    def _fill_block(self, bx, by, letter, W, H):
        x0, x1 = lot_range(bx, self.blocks_x, W)
        y0, y1 = lot_range(by, self.blocks_y, H)
        rng = self.rng
        side = turf_side(bx, by)
        club = self.clubs.get(side)
        info = {"block": (bx, by), "club": club}

        if (bx, by) == self.home_block:
            self._fill_lot(x0, y0, x1, y1, GRASS)
            self._add_building("home", x0 + 1, y0 + 1, x1 - 1, y1 - 1, info)
            # A driveway for your own car next to the door
            for x in (x0, x0 + 1, x0 + 2):
                self.map[y1][x] = PARKING
            self.home_car_spot = ((x0 + 1.5) * T, y1 * T + 8, 0.0)
            return

        if letter == "S" or letter == "w":
            if letter == "w":
                self._fill_lot(x0, y0, x1, y1, WATER, keep={SIDEWALK})
                if bx % 4 == 1:                   # a pier
                    for y in range(y0, y0 + 6):
                        self.map[y][x0 + 3] = self.map[y][x0 + 4] = DOCK
            return
        if letter == "p":
            self._add_park(x0, y0, x1, y1, pond=rng.random() < 0.3)
        elif letter == "l":
            self._add_parking(x0, y0, x1, y1)
        elif letter == "b":
            self._add_beach(x0, y0, x1, y1)
        elif letter == "h":
            self._fill_lot(x0, y0, x1, y1, GRASS)
            styles = ["flat", "flat", "tenement", "flat", "diner", "shop"]
            if rng.random() < 0.45:
                self._two_buildings(rng.choice(styles), rng.choice(styles), x0, y0, x1, y1, info)
            else:
                self._add_building(rng.choice(styles[:4]), x0 + 1, y0 + 1, x1 - 1, y1 - 1, info)
            self._yard_trees(x0, y0, x1, y1)
        elif letter == "o":
            self._fill_lot(x0, y0, x1, y1, PLAZA)
            styles = ["diner", "shop", "flat", "tenement", "office", "flat"]
            if rng.random() < 0.6:
                self._two_buildings(rng.choice(styles), rng.choice(styles), x0, y0, x1, y1, info)
            else:
                self._add_building(rng.choice(styles), x0 + 1, y0 + 1, x1 - 1, y1 - 1, info)
        elif letter == "t":
            self._fill_lot(x0, y0, x1, y1, PLAZA)
            style = rng.choice(("tower", "tower", "office"))
            self._add_building(style, x0, y0, x1, y1 - 1, info)
        elif letter == "i":
            self._fill_lot(x0, y0, x1, y1, PARKING)
            style = "warehouse" if rng.random() < 0.6 else "depot"
            self._add_building(style, x0, y0, x1, y0 + 4, info)
            for k in range(rng.randint(1, 3)):        # shipping containers
                cx, cy = x0 + 1 + k * 2 + rng.randint(0, 1), y0 + 6
                if cx + 1 <= x1 and self.map[cy][cx] == PARKING:
                    self.map[cy][cx] = self.map[cy][cx + 1] = PROP
                    self.containers.append((cx, cy, rng.randint(0, 2)))
        elif letter in SPECIALS:
            self._fill_lot(x0, y0, x1, y1, PLAZA)
            style = SPECIALS[letter]
            if letter == "1":
                info["club"] = self.clubs["west"]
            elif letter == "2":
                info["club"] = self.clubs["east"]
            if style == "garage":
                self._add_building(style, x0 + 1, y0 + 1, x1 - 1, y1 - 2, info)
                for x in range(x0, x1 + 1):
                    for y in (y1 - 1, y1):
                        self.map[y][x] = PARKING
            else:
                building = self._add_building(style, x0 + 1, y0 + 1, x1 - 1, y1 - 1, info)
                if letter == "O":
                    building["main"] = True          # the office where people can work

    def _fill_lot(self, x0, y0, x1, y1, tile, keep=()):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if self.map[y][x] not in keep:
                    self.map[y][x] = tile

    def _two_buildings(self, left, right, x0, y0, x1, y1, info):
        middle = (x0 + x1 + 1) // 2
        self._add_building(left, x0, y0 + 1, middle - 1, y1 - 1, info)
        self._add_building(right, middle, y0 + 1, x1, y1 - 1, info)

    def _add_building(self, style, x0, y0, x1, y1, info):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.map[y][x] = BUILDING
        door_x = (x0 + x1 + 1) // 2
        front = (door_x, y1 + 1)
        if self.map[front[1]][front[0]] in (GRASS, TREE):
            self.map[front[1]][front[0]] = PATH
        building = {"style": style, "rect": (x0, y0, x1, y1), "front": front,
                    "number": len(self.buildings), "club": info["club"],
                    "block": info["block"], "city": self.city_id}
        self.buildings.append(building)
        self.doors[front] = building
        # Graffiti spots on the wall next to the door, in a club's turf
        if info["club"] and style not in ("pub", "home") and self.rng.random() < 0.45:
            spots = [x for x in range(x0, x1 + 1) if abs(x - door_x) >= 1]
            if spots:
                x = self.rng.choice(spots)
                self.tag_spots[(x, y1 + 1)] = {"tile": (x, y1 + 1), "wall": (x, y1),
                                               "owner": info["club"]}
        return building

    def _yard_trees(self, x0, y0, x1, y1):
        for y in range(y0, y1):            # never on the bottom row, where the doors are
            for x in range(x0, x1 + 1):
                if self.map[y][x] == GRASS and self.rng.random() < 0.12:
                    self.map[y][x] = TREE
                    self.trees.append(((x, y), "tree"))

    def _add_park(self, x0, y0, x1, y1, pond):
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if x == cx or y == cy:
                    self.map[y][x] = PATH
                elif pond and abs(x - cx) <= 2 and abs(y - cy) <= 2 and (x - cx) ** 2 + (y - cy) ** 2 <= 6:
                    self.map[y][x] = WATER
                elif self.rng.random() < 0.16:
                    self.map[y][x] = TREE
                    self.trees.append(((x, y), "tree"))
                else:
                    self.map[y][x] = GRASS
        for x, y in ((cx - 1, cy - 1), (cx + 1, cy + 1)):
            if self.map[y][x] == GRASS:
                self.decor.append(("bench", x * T + 2, y * T + 6, y * T + 14))

    def _add_parking(self, x0, y0, x1, y1):
        self._fill_lot(x0, y0, x1, y1, PARKING)
        for row in (y0, y1 - 1):
            for x in range(x0, x1 + 1):
                self.parking_spots.append((x * T + 8, row * T + 16, math.pi / 2))

    def _add_beach(self, x0, y0, x1, y1):
        self._fill_lot(x0, y0, x1, y1, SAND)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                roll = self.rng.random()
                if roll < 0.06:
                    self.map[y][x] = TREE
                    self.trees.append(((x, y), "palm"))
                elif roll < 0.12:
                    self.decor.append(("umbrella", x * T - 4, y * T - 12, y * T + 12))

    def _add_stadium(self, W, H):
        sx, sy = STADIUM
        x0 = lot_range(sx, self.blocks_x, W)[0]
        x1 = lot_range(sx + 1, self.blocks_x, W)[1]
        y0 = lot_range(sy, self.blocks_y, H)[0]
        y1 = lot_range(sy + 1, self.blocks_y, H)[1]
        self._fill_lot(x0, y0, x1, y1, PLAZA)
        self.stadium = self._add_building("stadium", x0 + 1, y0 + 1, x1 - 1, y1 - 2,
                                          {"block": (sx, sy), "club": None})
        self.stadium["clubs"] = list(self.data["clubs"])
        for x, y in ((x0, y0), (x1, y0), (x0, y1 - 1), (x1, y1 - 1)):
            self.decor.append(("floodlight", x * T - 2, y * T - 44, y * T + 14))

    # ── Roads for cars, crossings for people ──────────────────────────────────

    def _find_roads(self):
        """Crossings (where two roads meet), the roads between them, and zebras."""
        W, H = self.width, self.height
        cols = [x for x in range(W) if road_line(x, W) and x % BLOCK_SIZE == 0]
        rows = [y for y in range(H) if road_line(y, H) and y % BLOCK_SIZE == 0]
        self.road_cols, self.road_rows = cols, rows
        is_road = lambda x, y: 0 <= x < W and 0 <= y < H and self.map[y][x] == ROAD
        self.nodes = {(c, r) for c in cols for r in rows
                      if all(is_road(c + dx, r + dy) for dx in (0, 1) for dy in (0, 1))}
        self.edges = {}
        for c, r in self.nodes:
            for d in DIRECTIONS:
                nxt = (c + d[0] * BLOCK_SIZE, r + d[1] * BLOCK_SIZE)
                if nxt not in self.nodes:
                    continue
                if d in (EAST, WEST):
                    tiles = [(x, y) for x in range(min(c, nxt[0]) + 2, max(c, nxt[0])) for y in (r, r + 1)]
                else:
                    tiles = [(x, y) for y in range(min(r, nxt[1]) + 2, max(r, nxt[1])) for x in (c, c + 1)]
                if all(is_road(*t) for t in tiles):
                    self.edges[((c, r), d)] = nxt
        # Zebra crossings on every road leaving a crossing. The axis is the
        # direction of the cars on that road: "v" = up/down, "h" = left/right
        self.crosswalks = {}
        for c, r in self.nodes:
            for tiles, axis in ((((c, r - 1), (c + 1, r - 1)), "v"), (((c, r + 2), (c + 1, r + 2)), "v"),
                                (((c - 1, r), (c - 1, r + 1)), "h"), (((c + 2, r), (c + 2, r + 1)), "h")):
                if all(is_road(*t) for t in tiles):
                    for t in tiles:
                        self.crosswalks[t] = axis
        # Light posts on two corners of every crossing
        self.signals = []
        for c, r in self.nodes:
            self.signals.append(((c - 1) * T + 11, (r - 1) * T + 14, "h"))
            self.signals.append(((c + 2) * T + 3, (r + 2) * T + 14, "v"))

    def _make_zones(self):
        """
        Every club's fans live around its pub: that's their ZONE. Ultras hang
        out only there; rival fans only come in to fight.
        zones: list of (club, center tile)
        """
        self.zones = [(b["club"], b["front"]) for b in self.buildings if b["style"] == "pub" and b["club"]]

    def zone_of(self, tile):
        """Whose zone is this tile in? The club id, or None (neutral streets)."""
        best, best_distance = None, ZONE_RADIUS + 1
        for club, (cx, cy) in self.zones:
            distance = max(abs(tile[0] - cx), abs(tile[1] - cy))
            if distance < best_distance:
                best, best_distance = club, distance
        return best

    def zone_picture(self):
        """One pixel per tile, painted in the color of the club that owns it
        (for the city map). Made once per city."""
        if getattr(self, "_zone_picture", None) is None:
            picture = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            for club, (cx, cy) in self.zones:
                main, second = CLUBS[club]["colors"]
                r = ZONE_RADIUS
                for y in range(max(0, cy - r), min(self.height, cy + r + 1)):
                    for x in range(max(0, cx - r), min(self.width, cx + r + 1)):
                        if self.zone_of((x, y)) != club:
                            continue
                        edge = max(abs(x - cx), abs(y - cy)) == r or \
                            any(self.zone_of(n) != club for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
                        picture.set_at((x, y), second + (230,) if edge else main + (ZONE_ALPHA,))
            self._zone_picture = picture
        return self._zone_picture

    def zone_center(self, club, near=None):
        """The middle of a club's zone (the closest one, if it has two)."""
        centers = [c for owner, c in self.zones if owner == club]
        if not centers:
            return None
        if near is None:
            return centers[0]
        return min(centers, key=lambda c: abs(c[0] - near[0]) + abs(c[1] - near[1]))

    def tile_at(self, tile):
        x, y = tile
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.map[y][x]
        return BORDER

    def turf_at(self, x, y):
        """Which club owns the turf at this pixel, or None."""
        return self.zone_of((int(x // T), int(y // T)))

    # ── Paths for people ──────────────────────────────────────────────────────

    def _make_pedestrian_paths(self):
        """
        People walk on everything except roads, and only cross roads on zebra
        crossings. For every tile, the tiles a pedestrian can step to.
        """
        W = self.width
        ok = lambda t: t in self._neighbours and (self.tile_at(t) != ROAD or t in self.crosswalks)
        self._walk = {}
        for tile, near in self._neighbours.items():
            if ok(tile):
                self._walk[tile] = [n for n in near if ok(n)]
        self.walk_tiles = [t for t, near in self._walk.items() if near]
        self.sidewalks = [t for t in self.walk_tiles if self.tile_at(t) == SIDEWALK]

    def can_walk(self, tile):
        return bool(self._walk.get(tile))

    def find_path(self, start, goal, limit=4000):
        """
        The shortest walk from start to goal for a pedestrian, as a list of
        tiles (without the start), or None.

        This is "A*" (say: A star): like the water search in distances_to, but
        it tries the tiles that point toward the goal first, so it is much
        faster for one trip.
        """
        if start == goal:
            return []
        if start not in self._walk or goal not in self._walk:
            return None
        gx, gy = goal
        came = {start: None}
        cost = {start: 0}
        todo = [(0, 0, start)]
        tried = 0
        while todo:
            _, steps, tile = heapq.heappop(todo)
            if tile == goal:
                path = []
                while tile != start:
                    path.append(tile)
                    tile = came[tile]
                return path[::-1]
            tried += 1
            if tried > limit:
                return None
            if steps > cost[tile]:
                continue
            for nxt in self._walk[tile]:
                new = steps + 1
                if new < cost.get(nxt, 1 << 30):
                    cost[nxt] = new
                    came[nxt] = tile
                    guess = abs(nxt[0] - gx) + abs(nxt[1] - gy)
                    heapq.heappush(todo, (new + guess * 1.2, new, nxt))
        return None

    def random_walk_tile(self, rng, near=None, radius=20):
        """A random tile people can walk on, close to `near` if given."""
        if near is None:
            return rng.choice(self.walk_tiles)
        for _ in range(40):
            tile = (near[0] + rng.randint(-radius, radius), near[1] + rng.randint(-radius, radius))
            if self.can_walk(tile):
                return tile
        return rng.choice(self.walk_tiles)

    def job_building(self, job):
        """Where someone with this job ("office" or "warehouse") works here:
        the big office, or the warehouse closest to the middle of the city."""
        if job == "warehouse":
            middle = (self.width / 2, self.height / 2)
            houses = [b for b in self.buildings if b["style"] == "warehouse"]
            if houses:
                return min(houses, key=lambda b: abs(b["front"][0] - middle[0]) + abs(b["front"][1] - middle[1]))
        for building in self.buildings:
            if building["style"] == "office" and building.get("main"):
                return building
        return self.building_of("office")

    def building_of(self, style, club=None):
        """The first building of a kind (and of a club), or None."""
        for building in self.buildings:
            if building["style"] == style and (club is None or building["club"] == club):
                return building
        return None

    # ── 4. Painting (once, when the city is made) ─────────────────────────────

    def _paint(self):
        self.ground = pygame.Surface((self.pixel_width(), self.pixel_height())).convert()
        self.sprite_cells = {}
        look = random.Random(5)
        self._tinted = {}
        self._spot_tiles = {(int(sx // T), int(sy // T) + dy) for sx, sy, _ in self.parking_spots for dy in (-1, 0)}
        for y in range(self.height):
            for x in range(self.width):
                self._paint_tile(x, y, look)
        for building in self.buildings:
            if building["style"] == "stadium":
                self._paint_stadium(building)
            else:
                self._paint_building(building, look)
        for cx, cy, color in self.containers:
            image = load_image("city", f"container_{color}")
            self._add_sprite(cy * T + 15, image, cx * T, cy * T + 16 - image.get_height())
        for (x, y), kind in self.trees:
            self._add_tree(x, y, kind, look)
        for name, x, y, foot in self.decor:
            self._add_sprite(foot, load_image("city", name), x, y)
        self._add_lamps()
        for tile, club in self.tags.items():
            spot = self.tag_spots.get(tuple(int(v) for v in tile.split(",")))
            if spot:
                self.paint_tag(spot, club)

    def _add_sprite(self, foot, image, x, y):
        key = (int(x) // 128, int(y) // 128)
        self.sprite_cells.setdefault(key, []).append((foot, image, x, y))

    def sprites_near(self, rect):
        found = []
        for cx in range((rect.left - 64) // 128, rect.right // 128 + 1):
            for cy in range((rect.top - 64) // 128, rect.bottom // 128 + 1):
                found.extend(self.sprite_cells.get((cx, cy), ()))
        return found

    def _tint(self, folder, name):
        """A picture colored for this city (sidewalks and squares)."""
        if name not in self._tinted:
            image = load_image(folder, name).copy()
            mult = tuple(min(255, int(c / 186 * 255)) for c in self.data["ground"])
            image.fill(mult, special_flags=pygame.BLEND_RGB_MULT)
            self._tinted[name] = image
        return self._tinted[name]

    def _paint_tile(self, x, y, look):
        tile = self.map[y][x]
        px, py = x * T, y * T
        blit = self.ground.blit
        if tile == ROAD:
            blit(load_image("city", f"road_{look.choice((0, 0, 0, 1, 1, 2))}"), (px, py))
            self._paint_road_lines(x, y, px, py)
        elif tile == SIDEWALK:
            blit(self._tint("city", f"sidewalk_{look.choice((0, 0, 0, 1))}"), (px, py))
            self._paint_edges(x, y, px, py)
        elif tile == BORDER:
            blit(load_image("city", "border"), (px, py))
        elif tile == WATER:
            blit(load_image("city", f"water_{look.choice((0, 0, 1, 2))}"), (px, py))
        elif tile == SAND:
            blit(load_image("city", f"sand_{look.choice((0, 0, 1))}"), (px, py))
        elif tile == PATH:
            blit(load_image("city", "path"), (px, py))
        elif tile in (PLAZA, BUILDING):
            blit(self._tint("city", f"plaza_{look.choice((0, 0, 1))}"), (px, py))
        elif tile in (PARKING, PROP):
            blit(load_image("city", "parking"), (px, py))
        elif tile == DOCK:
            blit(load_image("city", "water_0"), (px, py))
            blit(load_image("city", "dock"), (px, py))
        else:
            blit(load_image("city", f"grass_{look.choice((0, 0, 1, 1, 2, 2, 3))}"), (px, py))
        if (x, y) in self._spot_tiles:          # white lines between parking spots
            self.ground.fill((214, 208, 200), (px, py + 1, 1, 15))

    def _paint_road_lines(self, x, y, px, py):
        white, yellow = (214, 208, 206), (222, 184, 88)
        fill = self.ground.fill
        upright, flat = road_line(x, self.width), road_line(y, self.height)
        axis = self.crosswalks.get((x, y))
        if upright and flat:
            return                                   # the middle of a crossing
        if axis == "v":                              # zebra crossing
            for k in (1, 6, 11):
                fill(white, (px + k, py + 2, 3, 12))
        elif axis == "h":
            for k in (1, 6, 11):
                fill(white, (px + 2, py + k, 12, 3))
        elif upright:                                # dashes in the middle
            first = x % BLOCK_SIZE == 0
            fill(yellow, (px + (15 if first else 0), py + 3, 1, 10))
        else:
            first = y % BLOCK_SIZE == 0
            fill(yellow, (px + 3, py + (15 if first else 0), 10, 1))

    def _paint_edges(self, x, y, px, py):
        """Stone curbs next to the road, a quay wall next to the water."""
        for dx, dy, outer, inner in (
                (1, 0, (15, 0, 1, 16), (13, 0, 2, 16)), (-1, 0, (0, 0, 1, 16), (1, 0, 2, 16)),
                (0, 1, (0, 15, 16, 1), (0, 13, 16, 2)), (0, -1, (0, 0, 16, 1), (0, 1, 16, 2))):
            near = self.tile_at((x + dx, y + dy))
            if near == ROAD:
                self.ground.fill((206, 200, 194), (px + inner[0], py + inner[1], inner[2], inner[3]))
                self.ground.fill((112, 106, 122), (px + outer[0], py + outer[1], outer[2], outer[3]))
            elif near == WATER:
                self.ground.fill((120, 112, 116), (px + inner[0], py + inner[1], inner[2], inner[3]))
                self.ground.fill((50, 44, 60), (px + outer[0], py + outer[1], outer[2], outer[3]))
                if dy == 1 and x % 4 == 0:                        # a bollard
                    self.ground.fill(INK, (px + 6, py + 6, 4, 4))
                    self.ground.fill((80, 76, 90), (px + 7, py + 6, 2, 2))

    def _add_tree(self, x, y, kind, look):
        px, py = x * T, y * T
        image = load_image("city", "palm" if kind == "palm" else f"tree_{look.choice((0, 0, 0, 1))}")
        foot = py + 13
        shadow = pygame.Surface((24, 9), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (20, 10, 40, 70), shadow.get_rect())
        self.ground.blit(shadow, (px - 2, foot - 4))
        self._add_sprite(foot, image, px + 8 - image.get_width() // 2, foot + 2 - image.get_height())

    def _add_lamps(self):
        """Street lamps along the sidewalks. They also light up the night."""
        self.lamps = []
        lamp = load_image("city", "lamp")
        for x, y in self.sidewalks:
            if x % BLOCK_SIZE == 6 and self.tile_at((x, y + 1)) == ROAD or \
               y % BLOCK_SIZE == 6 and self.tile_at((x + 1, y)) == ROAD:
                foot = y * T + 12
                self._add_sprite(foot, lamp, x * T + 4, foot - lamp.get_height())
                self.lamps.append((x * T + 8, foot - lamp.get_height() + 3))

    def _roof_tile(self, color):
        key = ("roof", color)
        if key not in self._tinted:
            rng = random.Random(str(color))
            tile = pygame.Surface((T, T)).convert()
            tile.fill(color)
            light = tuple(min(255, c + 14) for c in color)
            dark = tuple(int(c * 0.86) for c in color)
            for y in range(0, T, 4):                    # rows of roof tiles
                tile.fill(dark, (0, y + 3, T, 1))
                for x in range((y // 4 % 2) * 4, T, 8):
                    tile.fill(dark, (x, y, 1, 3))
            for _ in range(10):
                tile.set_at((rng.randrange(T), rng.randrange(T)), light)
            self._tinted[key] = tile
        return self._tinted[key]

    def _paint_building(self, building, look):
        x0, y0, x1, y1 = building["rect"]
        style = BUILDING_STYLES[building["style"]]
        ground = self.ground
        sheet = load_image("city", "building_" + style["art"])
        left, top = x0 * T, y0 * T
        width, height = (x1 - x0 + 1) * T, (y1 - y0 + 1) * T
        wall_rows = 2 if height >= 7 * T else 1
        wall_top = top + height - 2 * T - wall_rows * T

        # Shadow on the ground, to the right and below
        shadow = pygame.Surface((width, height), pygame.SRCALPHA)
        shadow.fill((20, 10, 40, 90))
        ground.blit(shadow, (left + 7, top + 5))

        # Roof in one of the city's roof colors, with a raised edge
        base = look.choice(self.data["roofs"])
        if building["style"] in ("tower", "office", "station", "hospital", "police", "warehouse"):
            base = sheet.get_at((5, 5))[:3]                  # flat modern roofs
        roof_tile = self._roof_tile(tuple(base))
        for y in range(top, wall_top, T):
            for x in range(left, left + width, T):
                ground.blit(roof_tile, (x, y), (0, 0, T, min(T, wall_top - y)))
        roof = pygame.Rect(left, top, width, wall_top - top)
        edge_light = tuple(min(255, c + 46) for c in base[:3])
        edge_dark = tuple(int(c * 0.6) for c in base[:3])
        pygame.draw.rect(ground, edge_light, roof, 3)
        pygame.draw.rect(ground, edge_dark, roof.inflate(-6, -6), 1)
        pygame.draw.rect(ground, INK, roof, 1)
        if wall_top - top >= 3 * T:
            # Wide roofs get one thing on each half, narrow ones only one
            count = 2 if width >= 6 * T else 1
            part = width // count
            for i, name in enumerate(look.sample(("roof_ac", "roof_skylight"), count)):
                image = load_image("city", name)
                x = left + 9 + i * part
                spot = (look.randint(x, max(x, x + part - 38)), look.randint(top + 9, max(top + 9, wall_top - 26)))
                ground.fill(edge_dark, (spot[0] + 3, spot[1] + 4, *image.get_size()))
                ground.blit(image, spot)

        # Upper floors, then the ground floor with the door
        for row in range(wall_rows):
            for x in range(left, left + width, T):
                lit = look.random() < 0.35
                ground.blit(sheet, (x, wall_top + row * T), (T if lit else 0, T, T, T))
        street = top + height - 2 * T
        door_x = building["front"][0] * T
        for x in range(left, left + width, T):
            ground.blit(sheet, (x, street), (48 if x == door_x else 32, 0, T, 2 * T))
        pygame.draw.rect(ground, INK, (left, wall_top, width, top + height - wall_top), 1)
        ground.fill((20, 10, 40), (left + 1, wall_top, width - 2, 2))

        awning = style["awning"]
        if awning == "club":
            awning = CLUBS[building["club"]]["colors"][0]
        if awning:
            self._paint_awning(left + 2, street + 5, width - 4, awning)
        sign = style["sign"]
        if building["style"] == "pub":
            sign = CLUBS[building["club"]]["short"] + " PUB"
        self._paint_sign(door_x + T // 2, street - 5, sign, left, width)

    def _paint_stadium(self, building):
        """The stadium seen from above: stands all around and the pitch."""
        x0, y0, x1, y1 = building["rect"]
        outer = pygame.Rect(x0 * T, y0 * T, (x1 - x0 + 1) * T, (y1 - y0 + 1) * T)
        g = self.ground
        shadow = pygame.Surface(outer.size, pygame.SRCALPHA)
        pygame.draw.rect(shadow, (20, 10, 40, 100), shadow.get_rect(), border_radius=40)
        g.blit(shadow, outer.move(8, 6))
        pygame.draw.rect(g, INK, outer, border_radius=40)
        pygame.draw.rect(g, (150, 148, 160), outer.inflate(-2, -2), border_radius=39)
        # Rows of seats in the colors of the two clubs of the city
        clubs = self.data["clubs"]
        west, east = CLUBS[clubs[0]]["colors"][0], CLUBS[clubs[-1]]["colors"][-1 if len(clubs) == 1 else 0]
        stands = outer.inflate(-14, -14)
        for i in range(0, stands.width // 2, 3):
            ring = stands.inflate(-i * 2, -i * 2)
            if ring.width < 140:
                break
            shade = 0.85 if (i // 3) % 2 else 1.0
            left_half = pygame.Rect(ring.left, ring.top, ring.width // 2, ring.height)
            for half, color in ((left_half, west), (ring, east)):
                if half is ring:
                    g.set_clip(pygame.Rect(ring.centerx, ring.top, ring.width // 2, ring.height))
                else:
                    g.set_clip(half)
                pygame.draw.rect(g, tuple(int(c * shade) for c in color), ring, 2, border_radius=34)
            g.set_clip(None)
        pitch = outer.inflate(-96, -96)
        pygame.draw.rect(g, INK, pitch.inflate(4, 4))
        for i, x in enumerate(range(pitch.left, pitch.right, 12)):
            g.fill((72, 150, 74) if i % 2 else (84, 166, 82), (x, pitch.top, min(12, pitch.right - x), pitch.height))
        white = (236, 240, 230)
        pygame.draw.rect(g, white, pitch.inflate(-6, -6), 1)
        pygame.draw.line(g, white, (pitch.centerx, pitch.top + 3), (pitch.centerx, pitch.bottom - 4))
        pygame.draw.circle(g, white, pitch.center, 14, 1)
        for side in (-1, 1):
            box = pygame.Rect(0, 0, 22, 46)
            box.center = (pitch.centerx + side * (pitch.width // 2 - 14), pitch.centery)
            pygame.draw.rect(g, white, box, 1)
        # The front with the gates
        front = pygame.Rect(outer.left + 30, outer.bottom - 2 * T, outer.width - 60, 2 * T)
        g.fill((118, 116, 132), front)
        pygame.draw.rect(g, INK, front, 1)
        for x in range(front.left + 6, front.right - 8, 22):
            g.fill((60, 58, 76), (x, front.top + 10, 12, 20))
            for k in range(x + 1, x + 12, 3):
                g.fill((140, 140, 156), (k, front.top + 10, 1, 20))
        door_x = building["front"][0] * T
        g.fill((44, 40, 56), (door_x, front.top + 6, T, 2 * T - 6))
        self._paint_sign(door_x + T // 2, front.top - 6, "STADIUM", outer.left, outer.width)

    def _paint_awning(self, x, y, width, color):
        for k in range(0, width, 6):
            stripe = color if k // 6 % 2 == 0 else CREAM
            w = min(6, width - k)
            self.ground.fill(stripe, (x + k, y, w, 6))
            self.ground.fill(stripe, (x + k + 1, y + 6, max(1, w - 2), 1))
        self.ground.fill(INK, (x, y - 1, width, 1))

    def _paint_sign(self, center_x, y, text, left, width):
        plate_w = text_width(text) + 8
        x = max(left + 1, min(center_x - plate_w // 2, left + width - plate_w - 1))
        plate = pygame.Rect(x, y, plate_w, 11)
        pygame.draw.rect(self.ground, INK, plate)
        pygame.draw.rect(self.ground, (236, 200, 110), plate, 1)
        draw_text(self.ground, text, plate.x + 4, plate.y + 2, (255, 226, 140))

    def paint_tag(self, spot, club):
        """Spray a graffiti tag in a club's colors on a wall."""
        main, second = CLUBS[club]["colors"]
        wx, wy = spot["wall"]
        x, y = wx * T + 1, wy * T + 4
        self.ground.fill((150, 140, 140), (x - 1, y - 1, 16, 10))     # clean wall
        initials = "".join(word[0] for word in CLUBS[club]["group"].split())[:3]
        draw_text(self.ground, initials, x + 1, y + 1, INK)
        draw_text(self.ground, initials, x, y, main)
        self.ground.fill(second, (x, y + 8, 14, 1))
        spot["owner"] = club

    # ── The little map in the corner ──────────────────────────────────────────

    def _make_minimap(self):
        self.minimap = pygame.Surface((self.width, self.height)).convert()
        pixels = pygame.PixelArray(self.minimap)
        for y, row in enumerate(self.map):
            for x, tile in enumerate(row):
                pixels[x, y] = MINIMAP_COLORS[tile]
        del pixels
        for building in self.buildings:
            x0, y0, x1, y1 = building["rect"]
            color = (196, 140, 112)
            if building["style"] == "stadium":
                color = (230, 230, 236)
            elif BUILDING_STYLES[building["style"]]["room"]:
                color = (214, 168, 120)
            self.minimap.fill(color, (x0, y0, x1 - x0 + 1, y1 - y0 + 1))

    # ── Every frame ───────────────────────────────────────────────────────────

    def draw_ground(self, surface, camera_x, camera_y, time=0.0):
        surface.blit(self.ground, (-camera_x, -camera_y))
        # Little waves that move over the water
        first_x, first_y = int(camera_x // T), int(camera_y // T)
        for ty in range(first_y, first_y + 17):
            if not 0 <= ty < self.height:
                continue
            row = self.map[ty]
            for tx in range(first_x, first_x + 22):
                if 0 <= tx < self.width and row[tx] == WATER:
                    phase = (time * 0.6 + tx * 0.37 + ty * 0.71) % 2
                    if phase < 1:
                        x = tx * T - camera_x + int(phase * 10)
                        surface.fill((140, 186, 226), (x, ty * T - camera_y + 5 + (tx % 3) * 3, 4, 1))
