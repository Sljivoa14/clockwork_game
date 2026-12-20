"""
main.py
-------
Start the game with:
    python main.py

This file only switches between the menus (menu.py) and the game (game.py).
The controls are listed in the README and in the game under ABOUT.
"""

import pygame

from display import Display
from game import Game
from menu import QuitGame, main_menu, character_screen
from options import load_options
from skyline import Skyline


def main():
    pygame.init()
    options = load_options()
    display = Display(options)
    skyline = Skyline()

    try:
        while main_menu(display, options, skyline) == "play":
            if not character_screen(display, options, skyline):
                continue                       # ESC: back to the main menu
            while Game(display, options).run() == "restart":
                pass
    except QuitGame:
        pass                                   # the window was closed
    pygame.quit()


if __name__ == "__main__":
    main()
