"""
menu.py
-------
All the screens around the game: main menu, character select, settings,
about, pause and game over.

Every screen is a function with its own small loop. It returns what the
player chose. You can use the arrow keys (or WASD) with Enter, or the mouse.
"""

import pygame

from characters import PLAYABLE, get_playable
from options import change_option, save_options
from pixelfont import draw_text, wrap
from settings import (
    FPS, MAX_DT, RENDER_WIDTH, RENDER_HEIGHT, VERSION, GAME_TITLE,
    INK, CREAM, MUTED, GOLD, RED, GREEN, BLUE,
)
from sprites import load_character
from ui import draw_panel, draw_button, draw_bar, draw_key, darken

CENTER = RENDER_WIDTH // 2

KEYS = {
    pygame.K_UP: "up", pygame.K_w: "up", pygame.K_DOWN: "down", pygame.K_s: "down",
    pygame.K_LEFT: "left", pygame.K_a: "left", pygame.K_RIGHT: "right", pygame.K_d: "right",
    pygame.K_RETURN: "ok", pygame.K_KP_ENTER: "ok", pygame.K_SPACE: "ok", pygame.K_e: "ok",
    pygame.K_ESCAPE: "back",
}


class QuitGame(Exception):
    """Raised when the player closes the window, from anywhere in the game."""


def read_input(display):
    """Returns (list of actions, mouse position if it moved, click position)."""
    actions, moved, clicked = [], None, None
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            raise QuitGame
        if event.type == pygame.KEYDOWN and event.key in KEYS:
            actions.append(KEYS[event.key])
        elif event.type == pygame.MOUSEMOTION:
            moved = display.mouse_pos(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked = display.mouse_pos(event.pos)
    return actions, moved, clicked


def hovered(rects, pos):
    """The number of the rectangle under the mouse, or None."""
    if pos is not None:
        for i, rect in enumerate(rects):
            if pygame.Rect(rect).collidepoint(pos):
                return i
    return None


def button_list(labels, center_x, top, width=120, gap=19):
    return [pygame.Rect(center_x - width // 2, top + i * gap, width, 16) for i in range(len(labels))]


def choose_button(rects, selected, actions, moved, clicked):
    """Shared by all button menus. Returns (selected, was it pressed?)."""
    selected = (selected + actions.count("down") - actions.count("up")) % len(rects)
    over = hovered(rects, moved)
    if over is not None:
        selected = over
    over = hovered(rects, clicked)
    if over is not None:
        return over, True
    return selected, "ok" in actions


def draw_title(surface, time):
    """The big logo: dark shadow, then two colors."""
    y = 26
    draw_text(surface, GAME_TITLE, CENTER + 3, y + 4, (60, 20, 60), scale=4, align="center")
    draw_text(surface, GAME_TITLE, CENTER, y, (255, 150, 84), scale=4, align="center")
    # Only the top half again in a lighter color: instant retro logo
    surface.set_clip((0, y, RENDER_WIDTH, 12))
    draw_text(surface, GAME_TITLE, CENTER, y, (255, 214, 110), scale=4, align="center")
    # A shine that runs over the letters every few seconds
    shine = int(time * 160) % 900
    surface.set_clip((shine, y, 10, 28))
    draw_text(surface, GAME_TITLE, CENTER, y, (255, 250, 230), scale=4, align="center")
    surface.set_clip(None)


def draw_heading(surface, text):
    draw_text(surface, text, CENTER, 14, GOLD, scale=2, align="center", shadow=INK)


def draw_help(surface, parts):
    """A line at the bottom such as: [ENTER] START  [ESC] BACK"""
    surface.fill(INK, (0, RENDER_HEIGHT - 17, RENDER_WIDTH, 17))
    x = 8
    for key, text in parts:
        x += draw_key(surface, x, RENDER_HEIGHT - 15, key) + 4
        if text:
            x += draw_text(surface, text, x, RENDER_HEIGHT - 12, MUTED) + 12


# ── Main menu ─────────────────────────────────────────────────────────────────

def main_menu(display, options, skyline):
    """Returns "play" or "quit"."""
    labels = ["PLAY", "SETTINGS", "ABOUT", "QUIT"]
    rects = button_list(labels, CENTER, 92)
    selected, time = 0, 0.0
    while True:
        dt = min(display.clock.tick(FPS) / 1000, MAX_DT)
        time += dt
        skyline.update(dt)
        selected, pressed = choose_button(rects, selected, *read_input(display))
        if pressed:
            choice = labels[selected]
            if choice == "SETTINGS":
                settings_screen(display, options, skyline)
            elif choice == "ABOUT":
                about_screen(display, skyline)
            else:
                return choice.lower()

        skyline.draw(display.canvas, options["character"])
        draw_title(display.canvas, time)
        for i, rect in enumerate(rects):
            draw_button(display.canvas, rect, labels[i], i == selected, time)
        draw_text(display.canvas, "V" + VERSION, RENDER_WIDTH - 5, RENDER_HEIGHT - 11,
                  MUTED, align="right", shadow=INK)
        display.show()


# ── Character select ──────────────────────────────────────────────────────────

def character_screen(display, options, skyline):
    """Pick who you play as. Returns True to start, False to go back."""
    ids = [char["id"] for char in PLAYABLE]
    selected, time = ids.index(options["character"]), 0.0
    card_w, gap = 70, 6
    left = CENTER - (len(ids) * (card_w + gap) - gap) // 2
    cards = [pygame.Rect(left + i * (card_w + gap), 38, card_w, 98) for i in range(len(ids))]

    while True:
        dt = min(display.clock.tick(FPS) / 1000, MAX_DT)
        time += dt
        skyline.update(dt)
        actions, moved, clicked = read_input(display)
        selected = (selected + actions.count("right") - actions.count("left")) % len(ids)
        over = hovered(cards, clicked)
        start = "ok" in actions
        if over is not None:
            start = start or over == selected      # click again to start
            selected = over
        options["character"] = ids[selected]
        if start or "back" in actions:
            save_options(options)
            return start

        canvas = display.canvas
        skyline.draw(canvas)
        darken(canvas, 130)
        draw_heading(canvas, "CHOOSE YOUR CHARACTER")
        for i, card in enumerate(cards):
            _draw_card(canvas, card, PLAYABLE[i], i == selected, time)
        _draw_stats(canvas, PLAYABLE[selected])
        draw_help(canvas, [("<", ""), (">", "CHOOSE"), ("ENTER", "START"), ("ESC", "BACK")])
        display.show()


def _draw_card(canvas, card, char, active, time):
    if active:
        card = card.move(0, -3)
        draw_panel(canvas, card, color=(110, 58, 92), border=GOLD, alpha=255)
    else:
        draw_panel(canvas, card, border=(96, 82, 112))
    # A round spotlight, with the chosen one walking and turning around
    pygame.draw.ellipse(canvas, (150, 92, 110) if active else (54, 42, 70),
                        (card.x + 13, card.y + 70, 44, 10))
    facing, column = "down", 0
    if active:
        facing = ("down", "right", "up", "left")[int(time / 1.2) % 4]
        column = (1, 0, 2, 0)[int(time * 7) % 4]
    image = pygame.transform.scale(load_character(char["id"])[(facing, column)], (48, 72))
    if not active:
        image.fill((150, 140, 165), special_flags=pygame.BLEND_RGB_MULT)
    canvas.blit(image, (card.centerx - 24, card.y + 5))
    draw_text(canvas, char["name"], card.centerx, card.bottom - 13,
              GOLD if active else MUTED, align="center", shadow=INK)


def _draw_stats(canvas, char):
    draw_panel(canvas, (11, 144, RENDER_WIDTH - 22, 72))
    draw_text(canvas, char["role"], 22, 153, GOLD)
    for i, line in enumerate(wrap(char["bio"], 120)):
        draw_text(canvas, line, 22, 168 + i * 11, CREAM)
    stats = (("HEALTH", char["hp"] / 150, RED),
             ("SPEED", (char["speed"] - 0.6) / 0.6, GREEN),
             ("STAMINA", char["stamina"] / 160, BLUE))
    for i, (name, part, color) in enumerate(stats):
        y = 154 + i * 19
        draw_text(canvas, name, 164, y, MUTED)
        draw_bar(canvas, 212, y - 1, 86, 9, part, color)


# ── Settings ──────────────────────────────────────────────────────────────────

SETTING_ROWS = [
    ("difficulty", "DIFFICULTY", "HOW HARD ENEMIES HIT YOU."),
    ("window_scale", "WINDOW SIZE", "HOW BIG THE GAME WINDOW IS."),
    ("fullscreen", "FULLSCREEN", "FILL THE WHOLE SCREEN."),
    ("scanlines", "TV SCANLINES", "DARK LINES, LIKE AN OLD TELEVISION."),
    ("screen_shake", "SCREEN SHAKE", "SHAKE ON HITS AND GUNSHOTS."),
    ("show_fps", "SHOW FPS", "SHOW FRAMES PER SECOND IN THE CORNER."),
]


def _setting_text(key, value):
    if key == "window_scale":
        return f"{RENDER_WIDTH * value}X{RENDER_HEIGHT * value}"
    if isinstance(value, bool):
        return "ON" if value else "OFF"
    return str(value)


def settings_screen(display, options, skyline=None, backdrop=None):
    """Change options. They are applied right away and saved when you leave."""
    rects = [pygame.Rect(30, 44 + i * 22, RENDER_WIDTH - 60, 18) for i in range(len(SETTING_ROWS))]
    rects.append(pygame.Rect(CENTER - 50, 194, 100, 16))
    selected, time = 0, 0.0
    while True:
        dt = min(display.clock.tick(FPS) / 1000, MAX_DT)
        time += dt
        actions, moved, clicked = read_input(display)
        selected, pressed = choose_button(rects, selected, actions, moved, clicked)
        on_back = selected == len(SETTING_ROWS)
        if "back" in actions or (pressed and on_back):
            save_options(options)
            return
        change = actions.count("right") - actions.count("left") + (1 if pressed else 0)
        if clicked and pressed and clicked[0] < 225:
            change = -1                            # clicked on the left arrow
        if change and not on_back:
            key = SETTING_ROWS[selected][0]
            change_option(options, key, change)
            if key in ("window_scale", "fullscreen"):
                display.apply_options()

        canvas = display.canvas
        if skyline:
            skyline.update(dt)
            skyline.draw(canvas)
            darken(canvas, 130)
        else:
            canvas.blit(backdrop, (0, 0))
        draw_heading(canvas, "SETTINGS")
        for i, (key, label, _) in enumerate(SETTING_ROWS):
            active, rect = i == selected, rects[i]
            draw_panel(canvas, rect, color=(110, 58, 92) if active else (36, 28, 50),
                       border=GOLD if active else (96, 82, 112))
            draw_text(canvas, label, rect.x + 10, rect.y + 6, CREAM if active else MUTED)
            value = options[key]
            color = GREEN if value is True else MUTED if value is False else GOLD
            draw_text(canvas, _setting_text(key, value), 244, rect.y + 6, color, align="center")
            if active:
                bounce = int(time * 4) % 2
                draw_text(canvas, "<", 206 - bounce, rect.y + 6, GOLD)
                draw_text(canvas, ">", 277 + bounce, rect.y + 6, GOLD)
        draw_button(canvas, rects[-1], "BACK", on_back, time)
        if not on_back:
            draw_text(canvas, SETTING_ROWS[selected][2], CENTER, 180, CREAM, align="center", shadow=INK)
        draw_help(canvas, [("<", ""), (">", "CHANGE"), ("ESC", "SAVE AND GO BACK")])
        display.show()


# ── About ─────────────────────────────────────────────────────────────────────

ABOUT_PAGES = [
    ("THE GAME", [
        "Pixel City is a small open world about getting by in a big city.",
        "",
        "Work an honest job in an office or a market, or take a deal in a back room. "
        "Honest work pays less. Crime brings the police.",
        "",
        "Hurting people gives you stars. More stars, more cops. "
        "Lay low and the stars fade away.",
    ]),
    ("CONTROLS", [
        ("WASD", "OR ARROWS: WALK"), ("SHIFT", "SPRINT (USES STAMINA)"),
        ("SPACE", "STAB WITH THE KNIFE"), ("F", "SHOOT THE GUN"),
        ("1", "KNIFE"), ("2", "GUN"), ("3", "HANDS FREE"),
        ("E", "ENTER, LEAVE, WORK, EAT, SLEEP"), ("ESC", "PAUSE"),
    ]),
    ("PLACES", [
        "FLATS: sleep in the bed to get all your health back.",
        "DINER: buy a meal at the register.",
        "OFFICE and MARKET: honest jobs.",
        "ROOMS and DEPOT: illegal jobs. Better pay, plus a star.",
        "",
        "Every building with a sign has a door you can walk through.",
    ]),
    ("CREDITS", [
        "Game by Sljivoa14.",
        "",
        "Made with Python and Pygame.",
        "",
        "Every picture is pixel art drawn by code, with Pillow. "
        "The pixel font is part of the game too.",
        "",
        f"Version {VERSION}. Still in progress!",
    ]),
]


def about_screen(display, skyline):
    page = 0
    tab_w = 70
    tabs = [pygame.Rect(CENTER - len(ABOUT_PAGES) * tab_w // 2 + i * tab_w, 38, tab_w - 3, 16)
            for i in range(len(ABOUT_PAGES))]
    while True:
        dt = min(display.clock.tick(FPS) / 1000, MAX_DT)
        skyline.update(dt)
        actions, _, clicked = read_input(display)
        page = (page + actions.count("right") - actions.count("left")) % len(ABOUT_PAGES)
        over = hovered(tabs, clicked)
        if over is not None:
            page = over
        if "back" in actions or "ok" in actions:
            return

        canvas = display.canvas
        skyline.draw(canvas)
        darken(canvas, 130)
        draw_heading(canvas, "ABOUT")
        for i, tab in enumerate(tabs):
            active = i == page
            draw_panel(canvas, tab, color=(196, 70, 74) if active else (36, 28, 50),
                       border=GOLD if active else (96, 82, 112))
            draw_text(canvas, ABOUT_PAGES[i][0], tab.centerx, tab.y + 5,
                      CREAM if active else MUTED, align="center")
        draw_panel(canvas, (22, 58, RENDER_WIDTH - 44, 158))
        y = 68
        for item in ABOUT_PAGES[page][1]:
            if isinstance(item, tuple):            # a key and what it does
                width = draw_key(canvas, 34, y - 2, item[0])
                draw_text(canvas, item[1], max(80, 34 + width + 8), y, CREAM)
                y += 16
            elif item:
                for line in wrap(item, RENDER_WIDTH - 68):
                    draw_text(canvas, line, 34, y, CREAM)
                    y += 11
                y += 3
            else:
                y += 6
        draw_help(canvas, [("<", ""), (">", "NEXT PAGE"), ("ESC", "BACK")])
        display.show()


# ── Pause and game over ───────────────────────────────────────────────────────

def pause_menu(display, options):
    """Returns "resume" or "menu". The frozen game stays visible behind it."""
    backdrop = display.canvas.copy()
    darken(backdrop, 150)
    labels = ["RESUME", "SETTINGS", "MAIN MENU"]
    rects = button_list(labels, CENTER, 100)
    selected, time = 0, 0.0
    while True:
        time += display.clock.tick(FPS) / 1000
        actions, moved, clicked = read_input(display)
        if "back" in actions:
            return "resume"
        selected, pressed = choose_button(rects, selected, actions, moved, clicked)
        if pressed and selected == 0:
            return "resume"
        if pressed and selected == 1:
            settings_screen(display, options, backdrop=backdrop)
        if pressed and selected == 2:
            return "menu"

        display.canvas.blit(backdrop, (0, 0))
        draw_text(display.canvas, "PAUSED", CENTER, 62, GOLD, scale=3, align="center", shadow=INK)
        for i, rect in enumerate(rects):
            draw_button(display.canvas, rect, labels[i], i == selected, time)
        display.show()


def game_over_screen(display, player):
    """Returns "restart" or "menu"."""
    backdrop = display.canvas.copy()
    labels = ["TRY AGAIN", "MAIN MENU"]
    rects = button_list(labels, CENTER, 162)
    selected, time = 0, 0.0
    while True:
        time += display.clock.tick(FPS) / 1000
        result = read_input(display)
        if time > 0.8:       # so mashing SPACE in a fight can't skip this screen
            selected, pressed = choose_button(rects, selected, *result)
            if pressed:
                return ("restart", "menu")[selected]

        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        darken(canvas, min(190, int(time * 320)))
        draw_text(canvas, "GAME OVER", CENTER, 44, RED, scale=4, align="center", shadow=INK)
        draw_panel(canvas, (CENTER - 80, 88, 160, 62))
        name = get_playable(player.character["id"])["name"]
        for i, (label, value) in enumerate((("PLAYED AS", name), ("LEVEL", player.level),
                                            ("XP", player.xp), ("MONEY", f"${player.money}"))):
            draw_text(canvas, label, CENTER - 70, 96 + i * 13, MUTED)
            draw_text(canvas, str(value), CENTER + 70, 96 + i * 13, CREAM, align="right")
        for i, rect in enumerate(rects):
            draw_button(canvas, rect, labels[i], i == selected, time)
        display.show()
