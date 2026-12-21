"""
options.py
----------
The options the player can change in the settings menu. They are saved to
user_settings.json, so the game remembers them next time.
"""

import json
import os

from characters import PLAYABLE
from settings import GAME_DIR

SAVE_FILE = os.path.join(GAME_DIR, "user_settings.json")

DEFAULTS = {
    "difficulty": "NORMAL",
    "window_scale": 3,
    "fullscreen": False,
    "scanlines": False,
    "screen_shake": True,
    "show_fps": False,
    "sound": True,
    "character": PLAYABLE[0]["id"],
}

# What each option is allowed to be. Anything else in the file is ignored.
CHOICES = {
    "difficulty": ["EASY", "NORMAL", "HARD"],
    "window_scale": [2, 3, 4],
    "fullscreen": [False, True],
    "scanlines": [False, True],
    "screen_shake": [False, True],
    "show_fps": [False, True],
    "sound": [False, True],
    "character": [char["id"] for char in PLAYABLE],
}

# How much damage enemies do to you
DAMAGE_MULTIPLIER = {"EASY": 0.5, "NORMAL": 1.0, "HARD": 1.6}


def load_options():
    """Read the saved options. A missing or broken file just means defaults."""
    options = dict(DEFAULTS)
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return options
    if isinstance(saved, dict):
        for key, allowed in CHOICES.items():
            if saved.get(key) in allowed:
                options[key] = saved[key]
    return options


def save_options(options):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(options, f, indent=2)
    except OSError as error:
        print("Could not save the settings:", error)


def change_option(options, key, direction):
    """Move an option to its next (+1) or previous (-1) choice."""
    choices = CHOICES[key]
    index = (choices.index(options[key]) + direction) % len(choices)
    options[key] = choices[index]
