"""
sprites.py
----------
Loads images from the assets folder. Every image is loaded only once and
then reused, no matter how many NPCs share it.
"""

import math
import os

import pygame

from settings import ASSET_DIR, TILE_SIZE, SPRITE_HEIGHT

_images = {}
_characters = {}


def load_image(folder, name):
    """Load assets/<folder>/<name>.png"""
    key = (folder, name)
    if key not in _images:
        path = os.path.join(ASSET_DIR, folder, name + ".png")
        _images[key] = pygame.image.load(path).convert_alpha()
    return _images[key]


def load_character(char_id):
    """
    Return a dictionary of frames: frames[(facing, column)]
    Columns 0-2 are standing / step / other step. Columns 3-5 are the same
    without the weapon arm. See make_character_sheet() in assets_gen.py.
    """
    if char_id not in _characters:
        sheet = load_image("characters", char_id)
        frames = {}
        for row, facing in enumerate(("down", "up", "right")):
            for column in range(6):
                area = (column * TILE_SIZE, row * SPRITE_HEIGHT, TILE_SIZE, SPRITE_HEIGHT)
                frames[(facing, column)] = sheet.subsurface(area)
        for column in range(6):
            frames[("left", column)] = pygame.transform.flip(frames[("right", column)], True, False)
        _characters[char_id] = frames
    return _characters[char_id]


def tinted(image, color):
    """A copy of the image, colored in. Used for the flash when hit."""
    copy = image.copy()
    copy.fill(color + (0,), special_flags=pygame.BLEND_RGBA_ADD)
    return copy


def blit_rotated(surface, image, pos, pivot, angle):
    """
    Draw an image turned by `angle` degrees (counter-clockwise), so that the
    point `pivot` on the image ends up exactly at `pos`. That's how a weapon
    keeps its handle in the hand while it swings.
    """
    center_x, center_y = image.get_width() / 2, image.get_height() / 2
    offset_x, offset_y = center_x - pivot[0], center_y - pivot[1]
    a = math.radians(angle)
    turned_x = offset_x * math.cos(a) + offset_y * math.sin(a)
    turned_y = -offset_x * math.sin(a) + offset_y * math.cos(a)
    rotated = pygame.transform.rotate(image, angle)
    rect = rotated.get_rect(center=(round(pos[0] + turned_x), round(pos[1] + turned_y)))
    surface.blit(rotated, rect)
