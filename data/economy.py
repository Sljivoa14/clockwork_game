"""
data/economy.py
---------------
Money: what things cost and how you earn it. Every price and wage here is
multiplied by the price level of the country you are in (countries.py),
so beer is cheaper in Portugal than in Germany.

There are two ways to make money:
    LEGAL    your job (office or warehouse): safe, steady, a little boring
    ILLEGAL  street dealing: more money, but heat, cops and rivals
"""

START_MONEY = 80

# ── Legal: your job ──────────────────────────────────────────────────────────
# Every character has ONE job in their home city (characters.py says which):
# an office or a warehouse. All other offices and warehouses are locked.
# Go there in work hours, sit at YOUR DESK and press E for a shift: a row of
# tasks on the screen (press the arrow key that is shown before the time
# runs out). You are paid for every task you get right, plus a bonus for
# every day in a row you came to work.
JOBS = {
    "office": {
        "name": "OFFICE SHIFT", "place": "THE OFFICE", "boss": "MRS. HALE",
        "pay_per_task": 9,     # money for every task done right
        "tasks": 10,           # tasks in one shift
        "task_time": 1.6,      # seconds for one task
        "hours": 4,            # game hours one shift takes
        "rep": 0,
    },
    "warehouse": {
        "name": "WAREHOUSE SHIFT", "place": "THE WAREHOUSE", "boss": "BIG TONY",
        "pay_per_task": 10, "tasks": 8, "task_time": 1.4, "hours": 4, "rep": 0,
    },
}
WORK_HOURS = (7, 16)       # you can start a shift between 07:00 and 16:00, once a day
STREAK_BONUS = 0.05        # +5% pay for every day in a row you worked...
STREAK_MAX = 0.30          # ...up to +30%

# ── Illegal: street dealing ──────────────────────────────────────────────────
# Buy stock from a supplier in a back room, then walk up to people and press
# E to sell. Not everybody buys. Every sale raises your HEAT; with a lot of
# heat people start calling the police. Some buyers are undercover cops,
# and dealing in a rival group's turf makes its ultras come for you.
PRODUCTS = {
    "weed": {"name": "WEED", "unit": "BAG", "buy": 8, "sell": (20, 30), "heat": 9},
    "pills": {"name": "PILLS", "unit": "PACK", "buy": 22, "sell": (50, 72), "heat": 16},
}
PRODUCT_ORDER = ["weed", "pills"]
DEALING = {
    "max_stock": 20,          # how much you can carry of each product
    "buy_chance": 0.45,       # chance that a person wants to buy
    "night_bonus": 0.2,       # extra chance between 20:00 and 04:00
    "undercover_chance": 0.05,
    "heat_decay": 1.2,        # heat lost per second
    "report_heat": 45,        # above this heat, people may phone the police
    "ask_cooldown": 2.0,      # seconds before you can ask the same person again
}

# ── Things you can buy ───────────────────────────────────────────────────────
# "max" is how many you can carry.
ITEMS = {
    "scarf":    {"name": "SCARF", "price": 25, "max": 1,
                 "about": "Shows your colors. Rivals will see it!"},
    "flag":     {"name": "FLAG", "price": 30, "max": 3,
                 "about": "Hang it on the fence at the stadium."},
    "flare":    {"name": "FLARE", "price": 15, "max": 6,
                 "about": "Pyro! Big respect, but stewards may catch you."},
    "smoke":    {"name": "SMOKE BOMB", "price": 12, "max": 6,
                 "about": "Smoke in your colors."},
    "tifo_kit": {"name": "TIFO KIT", "price": 60, "max": 2,
                 "about": "Cloth and paint. Make a tifo at your pub."},
    "tifo":     {"name": "TIFO", "price": 0, "max": 2,
                 "about": "A giant choreography for the whole stand."},
}
ITEM_ORDER = ["scarf", "flag", "flare", "smoke", "tifo_kit", "tifo"]
TIFO_HOURS = 2            # game hours it takes to make a tifo

# Food, drink and care: (name, price, health)
FOOD = {
    "meal":   ("MEAL", 15, 40),
    "beer":   ("BEER", 5, 15),
    "snack":  ("SNACK", 4, 12),
}
HOSPITAL_PRICE = 40       # full health at the hospital desk
HOSPITAL_BILL = 60        # what waking up in the hospital costs
HOTEL_PRICE = 35          # a night in a hotel when you are away from home
FINE_PER_STAR = 50        # what the police desk wants per star
TICKET_PRICE = 10         # a stadium ticket
REPAIR_PRICE = 30         # fixing a car at the garage

# What a garage pays for a stolen car of each type
CAR_PRICES = {"hatch": 120, "taxi": 150, "sports": 420, "van": 140, "pickup": 210, "police": 60}

# ── Respect ──────────────────────────────────────────────────────────────────
# How much respect (REP) things give you and your group.
REP = {
    "scarf": 10, "meet_capo": 20, "tag": 10, "tag_rival": 15, "chant": 5,
    "flare": 15, "smoke": 8, "flag": 12, "tifo": 60, "ko_rival": 10,
    "attend": 20, "away": 25, "win": 10, "clash_win": 60, "raid_win": 40,
}
