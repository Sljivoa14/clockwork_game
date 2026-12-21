"""
interior.py
-----------
The inside of buildings. Every room is drawn below as text: one letter is
one tile. You can redesign a room by moving the letters around!

    .  floor               M  doormat (where you come in and go out)
    @  shopkeeper          &  the capo (boss) of an ultras group
    _  right half of a wide piece of furniture
    |  lower half of a bed

    b bed      o sofa     O old sofa  t table    v tv       p plant
    f fridge   s stove    h shelf     c counter  r register l stool
    d desk     n cabinet  k crate     a barrel   x stash table
    y YOUR desk (at your job)
    P pool table          T beer taps g club flag
    C cell bars           H hospital bed         R gear rack
    S scarf rack          B departure board      e waiting seats

Pool tables, sofas, shelves, desks, racks, boards and seats are two tiles
wide, so they need a _ to their right. Under "spots" it says what you can
do at a letter (game.py does it when you press E).
"""

import random

import pygame

from characters import CIVILIANS, ultra_looks
from cop import Cop
from data.clubs import CLUBS
from data.countries import CITIES
from npc import NPC
from pixelfont import draw_text, text_width
from settings import TILE_SIZE, INK, BLACK, CREAM
from sprites import load_image
from world import TileMap

FURNITURE = {
    "b": "bed", "o": "sofa", "O": "sofa_old", "t": "table", "v": "tv",
    "p": "plant", "f": "fridge", "s": "stove", "h": "shelf", "c": "counter",
    "r": "register", "l": "stool", "d": "desk", "n": "cabinet", "k": "crate",
    "a": "barrel", "x": "stash", "P": "pool", "T": "taps", "g": "flagstand",
    "C": "cell", "H": "hospital_bed", "R": "gear_rack", "S": "scarf_rack",
    "B": "board", "e": "seats", "y": "desk",
}
WIDE = set("ohdxPRSBey")
TALL = set("bH")
WALL_ROWS = 2        # the back wall is two tiles high

ROOMS = {
    "home": {
        "name": "HOME", "floor": "floor_wood", "wall": "wall_home",
        "map": ["sf.t..h_..pb",
                "...........|",
                "............",
                "p..o_.......",
                "............",
                "...v.....t.l",
                ".....M......"],
        "rug": ("rug", 7, 2), "windows": [3, 8], "posters": [5], "banner": 1,
        "spots": {"b": {"type": "sleep"}, "f": {"type": "fridge"}}, "people": 0,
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
        "windows": [8, 11], "posters": [5],
        "spots": {"r": {"type": "food", "food": "meal"}}, "people": 3,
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
        "windows": [10], "posters": [4, 5],
        "spots": {"r": {"type": "food", "food": "snack"}}, "people": 3,
    },
    "office": {
        "name": "OFFICE", "floor": "floor_carpet", "wall": "wall_office",
        "map": ["nn..p....nnn.p",
                "....@.........",
                "d_..d_..d_..y_",
                "..............",
                "d_..d_..d_..d_",
                "..............",
                "p.....M......p"],
        "windows": [2, 5], "posters": [8, 12],
        "spots": {"y": {"type": "shift", "job": "office"}}, "people": 4,
    },
    "warehouse": {
        "name": "WAREHOUSE", "floor": "floor_concrete", "wall": "wall_bunker",
        "map": ["kk.kk.y_.kk.",
                "...@........",
                "k.aa......a.",
                "...kk..kk...",
                "a...........",
                "kk.......kkk",
                ".....M......"],
        "windows": [], "posters": [4],
        "spots": {"y": {"type": "shift", "job": "warehouse"}}, "people": 3,
    },
    "supplier": {
        "name": "BACK ROOM", "floor": "floor_wood", "wall": "wall_tenement",
        "map": ["k.f...x_..ka",
                "......@...k.",
                "............",
                ".O_.........",
                "........O_..",
                ".t..v.......",
                ".....M....a."],
        "rug": ("rug_blue", 4, 3), "windows": [], "posters": [4, 9],
        "spots": {"x": {"type": "supplier"}}, "people": 1,
    },
    "pub": {
        "name": "PUB", "floor": "floor_wood", "wall": "wall_pub",
        "map": ["n.f..@...g.h_",
                "ccTTcc.......",
                "l.l.l...P_...",
                ".............",
                "t..t..&..t...",
                ".............",
                "O_....M....p."],
        "windows": [], "posters": [], "banner": 3,
        "spots": {"T": {"type": "bar"}, "t": {"type": "craft_tifo"}}, "people": 3,
    },
    "fanshop": {
        "name": "FAN SHOP", "floor": "floor_tiles", "wall": "wall_shop",
        "map": ["S_S_..S_.p.f",
                "..........@.",
                ".........rcc",
                "S_.S_.......",
                "............",
                "S_.S_...h_..",
                "......M....."],
        "windows": [8], "posters": [], "banner": 2,
        "spots": {"r": {"type": "shop", "shop": "fan"}}, "people": 2,
    },
    "gearshop": {
        "name": "GEAR SHOP", "floor": "floor_concrete", "wall": "wall_tenement",
        "map": ["R_R_..R_.n.a",
                "..........@.",
                ".........rcc",
                "k.R_.R_.....",
                "............",
                "a........k.k",
                "......M....."],
        "windows": [], "posters": [5],
        "spots": {"r": {"type": "shop", "shop": "gear"}}, "people": 1,
    },
    "police": {
        "name": "POLICE STATION", "floor": "floor_tiles", "wall": "wall_police",
        "map": ["C.C.C..n.nn.",
                "..@.........",
                "cccrcc..d_..",
                "............",
                "e_..e_.....p",
                "............",
                "p.....M....."],
        "windows": [9], "posters": [7],
        "spots": {"r": {"type": "police"}}, "people": 0, "cops": 2,
    },
    "hospital": {
        "name": "HOSPITAL", "floor": "floor_tiles", "wall": "wall_white",
        "map": ["H.H.H..n.p.f",
                "|.|.|.......",
                "..@.........",
                "cccrcc......",
                "............",
                "e_..e_..e_.p",
                "......M....."],
        "windows": [8, 10], "posters": [6],
        "spots": {"r": {"type": "hospital"}}, "people": 2,
    },
    "station": {
        "name": "STATION", "floor": "floor_concrete", "wall": "wall_police",
        "map": ["B_..B_..p..n",
                "..........@.",
                ".........rcc",
                "............",
                "e_.e_.e_....",
                "............",
                "p.....M....p"],
        "windows": [7], "posters": [],
        "spots": {"r": {"type": "travel"}, "B": {"type": "travel"}}, "people": 4,
    },
    "hotel": {
        "name": "HOTEL", "floor": "floor_carpet", "wall": "wall_home",
        "map": ["p.h_...v.b.p",
                ".........|..",
                "..@.........",
                "crcc........",
                "............",
                "o_...t..o_..",
                "......M....."],
        "windows": [5, 10], "posters": [],
        "spots": {"r": {"type": "hotel"}, "b": {"type": "hotel"}}, "people": 1,
    },
}


class Interior(TileMap):
    def __init__(self, building):
        self.building = building
        self.design = ROOMS[building["style"]]
        self.club = building.get("club")
        self.rows = self.design["map"]
        columns = len(self.rows[0])
        self.solid = [[True] * columns for _ in range(WALL_ROWS)]
        self.solid += [[letter not in ".M@&" for letter in row] for row in self.rows]
        self.finish()

        self.rng = random.Random(building["number"] * 31 + len(building["city"]))
        self.exit_tile = self._find("M")
        self.spots = {}             # tile -> what you can do there
        self._paint_room()
        self._place_furniture()
        self._invite_people()

    @property
    def name(self):
        if self.building["style"] == "pub":
            return CLUBS[self.club]["short"] + " PUB"
        return self.design["name"]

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
        self._paint_banners()
        mat_x, mat_y = self.exit_tile
        self.ground.blit(load_image("rooms", "mat"), (mat_x * T, mat_y * T))

    def _paint_banners(self):
        """Club banners on the wall: in pubs, fan shops and at home."""
        count = self.design.get("banner", 0)
        if not count:
            return
        clubs = [self.club] * count if self.club else []
        if self.building["style"] == "fanshop":
            clubs = list(CITIES[self.building["city"]]["clubs"])
        if self.building["style"] == "home":
            clubs = [self.building.get("fan_of")] if self.building.get("fan_of") else []
        x = TILE_SIZE
        for club in clubs[:count]:
            while x // TILE_SIZE in self.design["windows"] or x // TILE_SIZE + 1 in self.design["windows"]:
                x += TILE_SIZE
            if x > self.pixel_width() - 40:
                break
            self.paint_banner(self.ground, x, 5, club)
            x += 4 * TILE_SIZE

    @staticmethod
    def paint_banner(surface, x, y, club):
        main, second = CLUBS[club]["colors"]
        text = CLUBS[club]["short"]
        width = max(28, text_width(text) + 8)
        pygame.draw.rect(surface, INK, (x - 1, y - 1, width + 2, 17))
        for k in range(0, width, 4):
            surface.fill(main if k // 4 % 2 == 0 else second, (x + k, y, min(4, width - k), 15))
        surface.fill(main, (x, y + 4, width, 7))
        draw_text(surface, text, x + width // 2, y + 4, second, align="center")
        surface.fill(INK, (x + 2, y - 3, 1, 3))
        surface.fill(INK, (x + width - 3, y - 3, 1, 3))

    def _place_furniture(self):
        T = TILE_SIZE
        for row, letters in enumerate(self.rows):
            for x, letter in enumerate(letters):
                if letter not in FURNITURE:
                    continue
                y = row + WALL_ROWS
                image = load_image("rooms", FURNITURE[letter])
                wide = 2 if letter in WIDE else 1
                tall = 2 if letter in TALL else 1
                foot = (y + tall) * T
                left = x * T + (wide * T - image.get_width()) // 2
                self.sprites.append((foot - 3, image, left, foot - image.get_height()))
                if letter in self.design["spots"]:
                    for dx in range(wide):
                        for dy in range(tall):
                            self.spots[(x + dx, y + dy)] = self.design["spots"][letter]
                if letter == "g" and self.club:            # the club's flag
                    main, second = CLUBS[self.club]["colors"]
                    top = foot - image.get_height() + 2
                    self.flag = (x * T + 8, top)
                    for k in range(8):
                        self.sprites.append((foot - 2, self._flag_piece(main if k < 4 else second),
                                             x * T + 9, top + k))

    @staticmethod
    def _flag_piece(color):
        piece = pygame.Surface((7, 1))
        piece.fill(color)
        return piece

    def _invite_people(self):
        looks = [char["id"] for char in CIVILIANS]
        self.rng.shuffle(looks)      # deal them out, so nobody is dressed the same
        keeper = self._find("@")
        if keeper:
            self.npcs.append(NPC(keeper, looks.pop(), self.rng, kind="keeper"))
        capo = self._find("&")
        if capo and self.club:
            self.npcs.append(NPC(capo, ultra_looks(self.club)[0], self.rng, kind="capo", club=self.club))
        # Everyone else stands somewhere you can walk to
        reachable = [tile for tile, steps in self.distances_to(*self.exit_tile).items() if steps > 3]
        self.rng.shuffle(reachable)
        for _ in range(self.design.get("cops", 0)):
            cop = Cop(reachable.pop(), self.rng, patrol=True)
            cop.stays = True
            self.npcs.append(cop)
        for _ in range(self.design["people"]):
            if self.building["style"] == "pub" and self.club:
                look = self.rng.choice(ultra_looks(self.club))
                self.npcs.append(NPC(reachable.pop(), look, self.rng, kind="ultra", club=self.club))
            else:
                self.npcs.append(NPC(reachable.pop(), looks.pop(), self.rng))

    # ── While playing ─────────────────────────────────────────────────────────

    def draw_ground(self, surface, camera_x, camera_y, time=0.0):
        surface.fill(BLACK)
        frame = pygame.Rect(-camera_x, -camera_y, self.pixel_width(), self.pixel_height())
        pygame.draw.rect(surface, (74, 58, 78), frame.inflate(12, 12))
        pygame.draw.rect(surface, INK, frame.inflate(12, 12), 1)
        pygame.draw.rect(surface, INK, frame.inflate(2, 2))
        super().draw_ground(surface, camera_x, camera_y)
        # The door opening below the mat
        door = pygame.Rect(frame.x + self.exit_tile[0] * TILE_SIZE, frame.bottom, TILE_SIZE, 6)
        surface.fill((140, 104, 80), door)
