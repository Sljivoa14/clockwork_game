"""
savegame.py
-----------
Every character has their own story, saved in saves/<character>.json.
Starting a NEW STORY with a character replaces only that character's save.

The game saves itself when you sleep in your bed or a hotel, when you finish
a mission, when you travel, and when you go back to the main menu.
"""

import json
import os

from data.clubs import CLUBS
from data.economy import START_MONEY
from data.missions import MISSIONS
from league import new_league_data, new_respect
from settings import SAVE_DIR, START_MINUTE

VERSION = 2
# Version 2 added two missions (FIRST SHIFT and WRONG STREETS). An older save
# is moved to the same mission in the new list, found by its title. HONEST
# MONEY is gone (FIRST SHIFT replaced it, earlier on): those saves go on with
# DIRTY MONEY. A renamed mission makes .index() fail loudly instead of quietly
# moving saves to the wrong mission.
OLD_TITLES = ["NEW IN TOWN", "SHOW YOUR COLORS", "THE GROUP", "DIRTY MONEY", "DIRTY MONEY", "GEAR UP",
              "MATCHDAY", "THE TIFO", "AWAY DAY", "THE CLASH", "DERBY NIGHT", "EUROPEAN NIGHTS"]


def save_path(char_id):
    return os.path.join(SAVE_DIR, f"{char_id}.json")


def new_save(char_id, country, club, character=None):
    """A fresh story."""
    extra = (character or {}).get("start", {})
    return {
        "version": VERSION,
        "character": char_id,
        "country": country,
        "club": club,
        "home_city": CLUBS[club]["city"],
        "city": CLUBS[club]["city"],
        "day": 1,
        "minute": START_MINUTE,
        "money": START_MONEY + extra.get("money", 0),
        "rep": 0,
        "hp": 9999,                        # = full health
        "weapons": dict(extra.get("weapons", {})),
        "items": dict(extra.get("items", {})),
        "stock": {},
        "show_colors": True,
        "mission": 0,
        "progress": 0,
        "mission_since": 0,                # when you got the current mission (clock.total())
        "mission_failed_day": -1,          # a matchday mission failed on this day
        "tags": {},
        "league": new_league_data(country),
        "respect": new_respect(),
        "stats": {"matches": 0, "away": 0, "kos": 0, "clashes": 0, "tifos": 0, "pyro": 0,
                  "earned_legal": 0, "earned_illegal": 0, "arrests": 0, "hospital": 0},
        "work": {"day": -99, "streak": 0},     # the last day you worked, days in a row
        "next_rest": 0,
        "car": {"kind": extra.get("car", "hatch"), "color": 0},
    }


def load_save(char_id):
    """The saved story of this character, or None if there is none (or it's broken)."""
    try:
        with open(save_path(char_id), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("club") not in CLUBS:
        return None
    if data.get("version", 1) < 2:
        old = data.get("mission", 0)
        titles = [m["title"] for m in MISSIONS]
        data["mission"] = titles.index(OLD_TITLES[old]) if old < len(OLD_TITLES) else len(MISSIONS)
        if old == 3:
            data["progress"] = 0
    # Fill in anything an older save doesn't have yet
    fresh = new_save(char_id, data.get("country", "germany"), data["club"])
    for key, value in fresh.items():
        if key not in data or isinstance(value, dict) != isinstance(data[key], dict):
            data[key] = value
    data["version"] = VERSION
    return data


def write_save(data):
    try:
        os.makedirs(SAVE_DIR, exist_ok=True)
        with open(save_path(data["character"]), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
    except OSError as error:
        print("Could not save the game:", error)


def save_summary(char_id):
    """A short description for the character screen, or None."""
    data = load_save(char_id)
    if data is None:
        return None
    return data
