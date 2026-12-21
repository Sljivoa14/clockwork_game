"""
citygen.py
----------
Decides what goes in every block of a city. The result is a "plan": a list
of text rows with one letter per city block, like a map you can read:

    python citygen.py munich

prints the plan of Munich. The letters mean:

    h homes          o old town (shops, diners, flats)   t downtown (offices)
    i industry       p park        l parking lot          b beach
    w water          S stadium (always 2x2 blocks)

and one letter for every special building, there's one of each per city:

    T station   F fan shop   G gear shop   P police   H hospital
    Y hotel     O office     R garage      D supplier (dealing)
    1 pub of the west club   2 pub of the east club
    3 supplier in the west   4 supplier in the east

The west part of the city (left of the stadium) belongs to the first club
of the city, the east part to the second club. The middle is neutral.
world.py turns the plan into tiles.
"""

import random
import sys

from data.countries import CITIES
from settings import CITY_BLOCKS_X, CITY_BLOCKS_Y

BX, BY = CITY_BLOCKS_X, CITY_BLOCKS_Y
STADIUM = (8, 5)              # top-left block of the stadium
WEST_END = 5                  # blocks with bx <= this are the west turf
EAST_START = 12               # blocks with bx >= this are the east turf


def turf_side(bx, by):
    """"west", "east" or None for the middle of the city."""
    if bx <= WEST_END:
        return "west"
    if bx >= EAST_START:
        return "east"
    return None


def make_plan(city_id):
    city = CITIES[city_id]
    rng = random.Random(city["seed"])
    plan = [["h"] * BX for _ in range(BY)]

    def put(bx, by, letter):
        plan[by][bx] = letter

    # The middle of the city: old town at the top, downtown in the middle,
    # industry at the bottom
    for by in range(BY):
        for bx in range(WEST_END + 1, EAST_START):
            put(bx, by, "o" if by <= 2 else "t" if by <= 8 else "i")
    # Some old town blocks in the turfs too, so they aren't all homes
    for by in range(BY):
        for bx in range(BX):
            if plan[by][bx] == "h" and rng.random() < 0.18:
                put(bx, by, "o")

    if city["coastal"]:
        for bx in range(BX):
            put(bx, BY - 1, "w")
            if bx <= 2 or bx >= BX - 3:
                put(bx, BY - 2, "b")
    else:
        for bx in range(WEST_END + 1, EAST_START):
            put(bx, BY - 1, "i")

    # The stadium and its parking lots
    sx, sy = STADIUM
    for dx in (0, 1):
        for dy in (0, 1):
            put(sx + dx, sy + dy, "S")
    for bx, by in ((sx + 2, sy), (sx + 2, sy + 1), (sx, sy + 2), (sx + 1, sy + 2)):
        put(bx, by, "l")

    # Parks: one by the stadium, and a few in the neighbourhoods
    put(sx - 2, sy, "p")
    put(sx - 2, sy + 1, "p")
    put(sx + 3, sy + 2, "p")
    homes = [(bx, by) for by in range(BY) for bx in range(BX) if plan[by][bx] in "ho"]
    for bx, by in rng.sample(homes, len(homes) // 9):
        put(bx, by, "p")
    for bx, by in rng.sample([b for b in homes if plan[b[1]][b[0]] == "h"], 3):
        put(bx, by, "l")

    # The special buildings in the middle
    put(sx + 2, sy - 1, "F")          # fan shop: right next to the stadium
    put(sx, sy - 3, "T")              # station
    put(sx + 3, sy - 2, "P")          # police
    put(sx - 2, sy + 3, "H")          # hospital
    put(sx - 1, sy - 2, "Y")          # hotel
    middle = [(bx, by) for by in range(1, BY - 2) for bx in range(WEST_END + 1, EAST_START)
              if plan[by][bx] in "ot"]
    rng.shuffle(middle)
    put(*middle.pop(), "G")           # gear shop
    put(*middle.pop(), "O")           # an office that is always open
    industry = [(bx, by) for by in range(BY) for bx in range(BX) if plan[by][bx] == "i"]
    put(*rng.choice(industry), "R")   # garage

    # Every club has a pub and a supplier in its own turf
    for side, pub, supplier in (("west", "1", "3"), ("east", "2", "4")):
        spots = [(bx, by) for by in range(1, BY - 2) for bx in range(BX)
                 if turf_side(bx, by) == side and plan[by][bx] in "ho"]
        rng.shuffle(spots)
        put(*spots.pop(), pub)
        put(*spots.pop(), supplier)
    return ["".join(row) for row in plan]


def home_block(plan, city_id, side, char_id):
    """
    The block with the player's apartment: a home block in the turf of
    the club they support. Every character gets a different one.
    """
    rng = random.Random(f"{city_id}-{char_id}")
    spots = [(bx, by) for by, row in enumerate(plan) for bx, letter in enumerate(row)
             if letter == "h" and turf_side(bx, by) == side and 0 < by < BY - 2]
    return rng.choice(spots)


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "munich"
    for row in make_plan(name):
        print(row)
