"""
world.py
--------
The city: generating the map, collision, path finding and drawing.

TileMap has everything that the city and the rooms (interior.py) share.
World is the city itself.
"""

import random
from collections import deque

import pygame

from pixelfont import draw_text, text_width
from settings import (
    TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT, RENDER_WIDTH, RENDER_HEIGHT,
    BLOCK_SIZE, INK, CREAM,
)
from sprites import load_image

# ── What a tile can be ────────────────────────────────────────────────────────
GRASS, ROAD, SIDEWALK, BUILDING, TREE, BORDER = range(6)
SOLID_TILES = {BUILDING, TREE, BORDER}

# The kinds of buildings. The sign is what's written above the door.
BUILDING_STYLES = {
    "flat":      {"sign": "FLATS",  "awning": None},
    "diner":     {"sign": "DINER",  "awning": (206, 70, 66)},
    "office":    {"sign": "OFFICE", "awning": None},
    "shop":      {"sign": "MARKET", "awning": (72, 140, 110)},
    "tenement":  {"sign": "ROOMS",  "awning": None},
    "brutalist": {"sign": "DEPOT",  "awning": None},
}


class TileMap:
    """
    A grid of tiles you can walk on or not.
    Subclasses must fill in self.solid, a list of rows with True/False.
    """
    exit_tile = None        # rooms have one, the city doesn't

    def finish(self):
        """Call this once self.solid is ready."""
        self.height = len(self.solid)
        self.width = len(self.solid[0])
        self.npcs = []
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
        self._dist_target = None
        self._dist_map = {}

    def is_solid(self, tile_x, tile_y):
        """Everything outside the map counts as solid."""
        if 0 <= tile_x < self.width and 0 <= tile_y < self.height:
            return self.solid[tile_y][tile_x]
        return True

    def is_solid_pixel(self, px, py):
        return self.is_solid(int(px // TILE_SIZE), int(py // TILE_SIZE))

    def rect_collides(self, rect):
        corners = ((rect.left, rect.top), (rect.right - 1, rect.top),
                   (rect.left, rect.bottom - 1), (rect.right - 1, rect.bottom - 1))
        return any(self.is_solid_pixel(x, y) for x, y in corners)

    def neighbours(self, tile):
        return self._neighbours.get(tile, [])

    def walk_weight(self, tile):
        """How much NPCs like to stroll here."""
        return 1

    def distances_to(self, tile_x, tile_y):
        """
        Return {(x, y): steps} for every tile that can reach the target tile.

        This is a "breadth-first search": start at the target and spread out
        one tile at a time, like water, never entering solid tiles. A cop then
        just steps to whichever neighbour tile has the smaller number.
        All cops share the result until the player enters a new tile.
        """
        target = (tile_x, tile_y)
        if target != self._dist_target:
            dist = {target: 0}
            queue = deque([target])
            while queue:
                tile = queue.popleft()
                steps = dist[tile] + 1
                for nxt in self._neighbours.get(tile, ()):
                    if nxt not in dist:
                        dist[nxt] = steps
                        queue.append(nxt)
            self._dist_target = target
            self._dist_map = dist
        return self._dist_map

    def pixel_width(self):
        return self.width * TILE_SIZE

    def pixel_height(self):
        return self.height * TILE_SIZE

    def draw_ground(self, surface, camera_x, camera_y):
        """The floor was painted once on one big picture: copy a piece of it."""
        surface.blit(self.ground, (-camera_x, -camera_y))


# ── Generating the city ───────────────────────────────────────────────────────

def free_bands(blocked, length):
    """Return (start, end) inclusive index ranges NOT in `blocked`."""
    bands, start = [], None
    for i in range(length + 1):
        is_free = i < length and i not in blocked
        if is_free and start is None:
            start = i
        elif not is_free and start is not None:
            bands.append((start, i - 1))
            start = None
    return bands


def road_lines(length):
    """Columns (or rows) that are road, and those that are sidewalk."""
    roads, walks = set(), set()
    for i in range(BLOCK_SIZE, length - 4, BLOCK_SIZE):
        roads.update((i, i + 1))
        walks.update((i - 1, i + 2))
    return roads, walks


class World(TileMap):
    def __init__(self):
        self.rng = random.Random(99)    # fixed seed = same map every run
        self._generate()
        self.solid = [[tile in SOLID_TILES for tile in row] for row in self.map_data]
        self.finish()
        self._paint()

    def _generate(self):
        """
        1. Roads (2 tiles wide, with sidewalks) every BLOCK_SIZE tiles.
        2. Each city block becomes a building with a small yard, or a park.
        3. A wall around everything.
        """
        W, H = WORLD_WIDTH, WORLD_HEIGHT
        self.map_data = [[GRASS] * W for _ in range(H)]
        self.buildings = []
        self.doors = {}              # tile in front of a door -> its building
        self.road_xs, self.walk_xs = road_lines(W)
        self.road_ys, self.walk_ys = road_lines(H)

        for y in range(H):
            for x in range(W):
                if x in self.road_xs or y in self.road_ys:
                    self.map_data[y][x] = ROAD
                elif x in self.walk_xs or y in self.walk_ys:
                    self.map_data[y][x] = SIDEWALK

        # The border columns and rows are blocked too, so nothing covers the wall
        x_bands = free_bands(self.road_xs | self.walk_xs | {0, W - 1}, W)
        y_bands = free_bands(self.road_ys | self.walk_ys | {0, H - 1}, H)
        styles = []
        for x0, x1 in x_bands:
            for y0, y1 in y_bands:
                big_enough = x1 - x0 >= 5 and y1 - y0 >= 5
                if big_enough and self.rng.random() < 0.6:
                    if not styles:   # deal them like cards, so all are used
                        styles = list(BUILDING_STYLES)
                        self.rng.shuffle(styles)
                    self._add_building(styles.pop(), x0 + 1, y0 + 1, x1 - 1, y1 - 1)
                else:
                    self._add_park(x0, y0, x1, y1)

        for x in range(W):
            self.map_data[0][x] = self.map_data[H - 1][x] = BORDER
        for y in range(H):
            self.map_data[y][0] = self.map_data[y][W - 1] = BORDER

    def _add_building(self, style, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.map_data[y][x] = BUILDING
        door_x = (x0 + x1 + 1) // 2
        front = (door_x, y1 + 1)
        building = {"style": style, "rect": (x0, y0, x1, y1), "front": front,
                    "number": len(self.buildings)}
        self.map_data[y1 + 1][door_x] = SIDEWALK      # a little path to the door
        self.buildings.append(building)
        self.doors[front] = building

    def _add_park(self, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if self.rng.random() < 0.13:
                    self.map_data[y][x] = TREE

    # ── Questions about the map ───────────────────────────────────────────────

    def tile_at(self, tile):
        x, y = tile
        if 0 <= x < WORLD_WIDTH and 0 <= y < WORLD_HEIGHT:
            return self.map_data[y][x]
        return BORDER

    def walk_weight(self, tile):
        return {SIDEWALK: 12, GRASS: 1.5}.get(self.tile_at(tile), 1)

    def random_tile(self, rng, kinds):
        """A random tile of one of these kinds, that the player could reach."""
        reachable = self._neighbours
        while True:
            tile = (rng.randint(1, self.width - 2), rng.randint(1, self.height - 2))
            if self.tile_at(tile) in kinds and reachable.get(tile):
                return tile

    # ── Painting the ground (once, at the start) ──────────────────────────────

    def _paint(self):
        self.ground = pygame.Surface((self.pixel_width(), self.pixel_height())).convert()
        look = random.Random(5)
        for y in range(self.height):
            for x in range(self.width):
                self._paint_tile(x, y, look)
        for building in self.buildings:
            self._paint_building(building, look)

    def _paint_tile(self, x, y, look):
        tile = self.tile_at((x, y))
        px, py = x * TILE_SIZE, y * TILE_SIZE
        if tile == ROAD:
            self.ground.blit(load_image("city", f"road_{look.choice((0, 0, 0, 1, 1, 2))}"), (px, py))
            self._paint_road_lines(x, y, px, py)
        elif tile == SIDEWALK:
            self.ground.blit(load_image("city", f"sidewalk_{look.choice((0, 0, 0, 1))}"), (px, py))
            self._paint_curb(x, y, px, py)
        elif tile == BORDER:
            self.ground.blit(load_image("city", "border"), (px, py))
        else:
            self.ground.blit(load_image("city", f"grass_{look.choice((0, 0, 1, 1, 2, 2, 3))}"), (px, py))
        if tile == TREE:
            image = load_image("city", f"tree_{look.choice((0, 0, 0, 1))}")
            foot = py + 13
            shadow = pygame.Surface((24, 9), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (20, 10, 40, 70), shadow.get_rect())
            self.ground.blit(shadow, (px - 2, foot - 4))
            self.sprites.append((foot, image, px - 6, foot - 35))

    def _paint_road_lines(self, x, y, px, py):
        white, yellow = (214, 208, 206), (222, 184, 88)
        fill = self.ground.fill
        upright, flat = x in self.road_xs, y in self.road_ys
        if upright and flat:
            return                                   # the middle of a crossing
        if upright and y in self.walk_ys:            # zebra crossings
            for k in (1, 6, 11):
                fill(white, (px + k, py + 2, 3, 12))
        elif flat and x in self.walk_xs:
            for k in (1, 6, 11):
                fill(white, (px + 2, py + k, 12, 3))
        elif upright:                                # dashes in the middle
            first = x - 1 not in self.road_xs
            fill(yellow, (px + (15 if first else 0), py + 3, 1, 10))
        else:
            first = y - 1 not in self.road_ys
            fill(yellow, (px + 3, py + (15 if first else 0), 10, 1))

    def _paint_curb(self, x, y, px, py):
        """A stone edge where the sidewalk meets the road."""
        light, dark = (206, 200, 194), (112, 106, 122)
        for dx, dy, outer, inner in (
                (1, 0, (15, 0, 1, 16), (13, 0, 2, 16)), (-1, 0, (0, 0, 1, 16), (1, 0, 2, 16)),
                (0, 1, (0, 15, 16, 1), (0, 13, 16, 2)), (0, -1, (0, 0, 16, 1), (0, 1, 16, 2))):
            if self.tile_at((x + dx, y + dy)) == ROAD:
                self.ground.fill(light, (px + inner[0], py + inner[1], inner[2], inner[3]))
                self.ground.fill(dark, (px + outer[0], py + outer[1], outer[2], outer[3]))

    def _paint_building(self, building, look):
        x0, y0, x1, y1 = building["rect"]
        T, ground = TILE_SIZE, self.ground
        sheet = load_image("city", "building_" + building["style"])
        left, top = x0 * T, y0 * T
        width, height = (x1 - x0 + 1) * T, (y1 - y0 + 1) * T
        wall_rows = 2 if height >= 8 * T else 1
        wall_top = top + height - 2 * T - wall_rows * T

        # Shadow on the ground, to the right and below
        shadow = pygame.Surface((width, height), pygame.SRCALPHA)
        shadow.fill((20, 10, 40, 90))
        ground.blit(shadow, (left + 7, top + 5))

        # Roof, with a raised edge
        for y in range(top, wall_top, T):
            for x in range(left, left + width, T):
                ground.blit(sheet, (x, y), (0, 0, T, T))
        roof = pygame.Rect(left, top, width, wall_top - top)
        base = sheet.get_at((5, 5))
        edge_light = tuple(min(255, c + 46) for c in base[:3])
        edge_dark = tuple(int(c * 0.6) for c in base[:3])
        pygame.draw.rect(ground, edge_light, roof, 4)
        pygame.draw.rect(ground, edge_dark, roof.inflate(-8, -8), 1)
        pygame.draw.rect(ground, INK, roof, 1)
        # Wide roofs get one thing on each half, narrow ones only one
        count = 2 if width >= 6 * T else 1
        part = width // count
        for i, name in enumerate(look.sample(("roof_ac", "roof_skylight"), count)):
            image = load_image("city", name)
            x = left + 9 + i * part
            spot = (look.randint(x, x + part - 38), look.randint(top + 9, wall_top - 26))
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

        style = BUILDING_STYLES[building["style"]]
        if style["awning"]:
            self._paint_awning(left + 2, street + 5, width - 4, style["awning"])
        self._paint_sign(door_x + T // 2, street - 5, style["sign"])

    def _paint_awning(self, x, y, width, color):
        for k in range(0, width, 6):
            stripe = color if k // 6 % 2 == 0 else CREAM
            w = min(6, width - k)
            self.ground.fill(stripe, (x + k, y, w, 6))
            self.ground.fill(stripe, (x + k + 1, y + 6, max(1, w - 2), 1))
        self.ground.fill(INK, (x, y - 1, width, 1))

    def _paint_sign(self, center_x, y, text):
        width = text_width(text) + 8
        plate = pygame.Rect(center_x - width // 2, y, width, 11)
        pygame.draw.rect(self.ground, INK, plate)
        pygame.draw.rect(self.ground, (236, 200, 110), plate, 1)
        draw_text(self.ground, text, plate.x + 4, plate.y + 2, (255, 226, 140))
