"""
main.py
-------
Start the game with:
    python main.py

This file only switches between the menus (menu.py) and the game (game.py):

    main menu -> PLAY -> character -> CONTINUE ............ -> game
                                   -> NEW STORY -> country -> club -> intro -> game

The controls are listed in the README and in the game (ABOUT -> CONTROLS,
or CONTROLS in the pause menu). The list itself is data/controls.py.
"""

import pygame

from characters import get_playable
from display import Display
from game import Game
from menu import QuitGame, main_menu, character_screen, country_screen, club_screen, intro_screen
from options import load_options
from savegame import new_save, write_save
from skyline import Skyline
import sound


def new_story(display, skyline, char_id):
    """Pick a country and a club. Returns a fresh save, or None for back."""
    while True:
        country = country_screen(display, skyline)
        if country is None:
            return None
        club = club_screen(display, skyline, country)
        if club is None:
            continue                       # ESC: choose the country again
        character = get_playable(char_id)
        intro_screen(display, skyline, character, club)
        save = new_save(char_id, country, club, character)
        write_save(save)
        return save


def main():
    pygame.init()
    options = load_options()
    sound.enabled = options["sound"]
    display = Display(options)
    skyline = Skyline()

    try:
        while main_menu(display, options, skyline) == "play":
            choice = character_screen(display, options, skyline)
            if choice is None:
                continue                   # ESC: back to the main menu
            kind, value = choice
            save = value if kind == "continue" else new_story(display, skyline, value)
            if save is None:
                continue
            Game(display, options, save).run()
    except QuitGame:
        pass                               # the window was closed
    pygame.quit()


if __name__ == "__main__":
    main()
