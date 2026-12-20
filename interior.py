"""
interior.py
-----------
The inside of buildings. Every room is drawn below as text: one letter is
one tile. You can redesign a room by moving the letters around!

    .  floor               M  doormat (where you come in and go out)
    @  shopkeeper          _  right half of a wide piece of furniture
    |  lower half of a bed

    b bed   o sofa    O old sofa  t table  v tv       p plant   f fridge
    s stove h shelf   c counter   r register          l stool   d desk
    n cabinet         k crate     a barrel x stash table

Sofas, shelves, desks and stash tables are two tiles wide, so they need a _
to their right. Below the map, "spots" says what you can do at a letter.
"""

import random

import pygame

from npc import NPC
from characters import CIVILIANS
from settings import TILE_SIZE, INK, BLACK
from sprites import load_image
from world import TileMap

FURNITURE = {
    "b": "bed", "o": "sofa", "O": "sofa_old", "t": "table", "v": "tv",
    "p": "plant", "f": "fridge", "s": "stove", "h": "shelf", "c": "counter",
    "r": "register", "l": "stool", "d": "desk", "n": "cabinet", "k": "crate",
    "a": "barrel", "x": "stash",
}
WALL_ROWS = 2        # the back wall is two tiles high

# What you can do inside. "type" is job, rest or meal.
OFFICE_JOB = {"type": "normal", "name": "OFFICE SHIFT", "pay": 40, "xp": 10, "wanted": 0}
STORE_JOB = {"type": "normal", "name": "STORE JOB", "pay": 30, "xp": 8, "wanted": 0}
WEED_DEAL = {"type": "illegal", "name": "WEED DEAL", "pay": 55, "xp": 12, "wanted": 1}
BLACK_MARKET = {"type": "illegal", "name": "BLACK MARKET RUN", "pay": 70, "xp": 15, "wanted": 1}

ROOMS = {
    "flat": {
        "name": "APARTMENT", "floor": "floor_wood", "wall": "wall_home",
        "map": ["sf.t..h_..pb",
                "...........|",
                "............",
                "p..o_.......",
                "............",
                "...v.....t.l",
                ".....M......"],
        "rug": ("rug", 7, 2), "windows": [3, 8], "posters": [5], "spots": {"b": {"type": "rest"}},
        "people": 1,
    },
    "diner": {
        "name": "DINER", "floor": "floor_check", "wall": "wall_diner",
        "map": ["fs.s.n.p.....p",
                "...@..........",
                "cccrcc....t.t.",
                "l.l..l........",
                "..........t.t.",
                "..............",
                "t..t..M...p..p"],
        "windows": [8, 11], "posters": [5], "spots": {"r": {"type": "meal"}}, "people": 3,
    },
    "office": {
        "name": "OFFICE", "floor": "floor_carpet", "wall": "wall_office",
        "map": ["nn..p....nnn.p",
                "..............",
                "d_..d_..d_..d_",
                "..............",
                "d_..d_..d_..d_",
                "..............",
                "p.....M......p"],
        "windows": [2, 5], "posters": [8, 12], "spots": {"d": OFFICE_JOB}, "people": 4,
    },
    "shop": {
        "name": "MARKET", "floor": "floor_tiles", "wall": "wall_shop",
        "map": ["h_h_..h_h_.p.f",
                "..........@..f",
                ".........rccc.",
                "h_.h_.........",
                "..............",
                "h_.h_....h_...",
                "......M......p"],
        "windows": [10], "posters": [4, 5], "spots": {"r": STORE_JOB}, "people": 3,
    },
    "tenement": {
        "name": "BACK ROOM", "floor": "floor_wood", "wall": "wall_tenement",
        "map": ["k.f...x_..ka",
                "......@...k.",
                "............",
                ".O_.........",
                "........O_..",
                ".t..v.......",
                ".....M....a."],
        "rug": ("rug_blue", 4, 3), "windows": [], "posters": [4, 9], "spots": {"x": WEED_DEAL}, "people": 2,
    },
    "brutalist": {
        "name": "DEPOT", "floor": "floor_concrete", "wall": "wall_bunker",
        "map": ["kk.aa...kkk.h_",
                "k...........@.",
                "....kk....x_..",
                "a...k.........",
                "......a..kk...",
                "kk........k.aa",
                "k.....M......a"],
        "windows": [], "posters": [6], "spots": {"x": BLACK_MARKET}, "people": 2,
    },
}


class Interior(TileMap):
    def __init__(self, building):
        self.building = building
        self.design = ROOMS[building["style"]]
        self.rows = self.design["map"]
        columns = len(self.rows[0])
        self.solid = [[True] * columns for _ in range(WALL_ROWS)]
        self.solid += [[letter not in ".M@" for letter in row] for row in self.rows]
        self.finish()

        self.rng = random.Random(building["number"])   # same people every visit
        self.exit_tile = self._find("M")
        self.spots = {}             # tile -> what you can do there
        self._paint_room()
        self._place_furniture()
        self._invite_people()

    def _find(self, wanted):
        for y, row in enumerate(self.rows):
            if wanted in row:
                return row.index(wanted), y + WALL_ROWS
        return None

    # ── Building the room ─────────────────────────────────────────────────────

    def _paint_room(self):
        T = TILE_SIZE
        self.ground = pygame.Surface((self.pixel_width(), self.pixel_height())).convert()
        floor, wall = load_image("rooms", self.design["floor"]), load_image("rooms", self.design["wall"])
        for x in range(self.width):
            self.ground.blit(wall, (x * T, 0))
            for y in range(WALL_ROWS, self.height):
                self.ground.blit(floor, (x * T, y * T))
        # Soft shadow where the wall meets the floor
        shadow = pygame.Surface((self.pixel_width(), 5), pygame.SRCALPHA)
        shadow.fill((20, 10, 40, 70))
        self.ground.blit(shadow, (0, WALL_ROWS * T))

        if "rug" in self.design:
            name, x, y = self.design["rug"]
            self.ground.blit(load_image("rooms", name), (x * T, (y + WALL_ROWS) * T))
        # Windows throw light on the floor
        light = pygame.Surface((26, 22), pygame.SRCALPHA)
        pygame.draw.polygon(light, (255, 236, 170, 45), [(4, 0), (22, 0), (25, 21), (0, 21)])
        for x in self.design["windows"]:
            self.ground.blit(load_image("rooms", "window"), (x * T - 2, 6))
            self.ground.blit(light, (x * T - 5, (WALL_ROWS + 1) * T))
        for x in self.design["posters"]:
            self.ground.blit(load_image("rooms", "poster"), (x * T + 2, 7))
        mat_x, mat_y = self.exit_tile
        self.ground.blit(load_image("rooms", "mat"), (mat_x * T, mat_y * T))

    def _place_furniture(self):
        T = TILE_SIZE
        for row, letters in enumerate(self.rows):
            for x, letter in enumerate(letters):
                if letter not in FURNITURE:
                    continue
                y = row + WALL_ROWS
                image = load_image("rooms", FURNITURE[letter])
                wide = 2 if letters[x + 1:x + 2] == "_" else 1
                tall = 2 if letter == "b" else 1
                foot = (y + tall) * T
                left = x * T + (wide * T - image.get_width()) // 2
                self.sprites.append((foot - 3, image, left, foot - image.get_height()))
                if letter in self.design["spots"]:
                    for dx in range(wide):
                        for dy in range(tall):
                            self.spots[(x + dx, y + dy)] = self.design["spots"][letter]

    def _invite_people(self):
        looks = [char["id"] for char in CIVILIANS]
        self.rng.shuffle(looks)      # deal them out, so nobody is dressed the same
        keeper = self._find("@")
        if keeper:
            self.npcs.append(NPC(keeper, looks.pop(), self.rng, stays=True))
        # Everyone else stands somewhere you can walk to
        reachable = [tile for tile, steps in self.distances_to(*self.exit_tile).items() if steps > 3]
        for tile in self.rng.sample(reachable, self.design["people"]):
            self.npcs.append(NPC(tile, looks.pop(), self.rng))

    # ── While playing ─────────────────────────────────────────────────────────

    def spot_near(self, tile):
        """What can you do from this tile? Returns None if nothing."""
        x, y = tile
        for near in ((x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)):
            if near in self.spots:
                return self.spots[near]
        return None

    def draw_ground(self, surface, camera_x, camera_y):
        surface.fill(BLACK)
        frame = pygame.Rect(-camera_x, -camera_y, self.pixel_width(), self.pixel_height())
        pygame.draw.rect(surface, (74, 58, 78), frame.inflate(12, 12))
        pygame.draw.rect(surface, INK, frame.inflate(12, 12), 1)
        pygame.draw.rect(surface, INK, frame.inflate(2, 2))
        super().draw_ground(surface, camera_x, camera_y)
        # The door opening below the mat
        door = pygame.Rect(frame.x + self.exit_tile[0] * TILE_SIZE, frame.bottom, TILE_SIZE, 6)
        surface.fill((140, 104, 80), door)
