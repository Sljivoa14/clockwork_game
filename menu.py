"""
menu.py
-------
All the screens around the game: main menu, character select (with the
character's save), country and club select, the story intro, settings,
about, pause, and the small pop-up windows used in the game (messages,
shops, the travel desk).

Every screen is a function with its own small loop. It returns what the
player chose. You can use the arrow keys (or WASD) with Enter, or the mouse.
"""

import pygame

from characters import PLAYABLE, get_playable
from data.clubs import CLUBS, clubs_of_country
from data.controls import CONTROLS
from data.countries import COUNTRIES, COUNTRY_ORDER, CITIES
from options import change_option, save_options
from pixelfont import draw_text, wrap, text_width
from savegame import load_save
import sound
from settings import (
    RENDER_WIDTH, RENDER_HEIGHT, VERSION, GAME_TITLE, RANKS,
    INK, CREAM, MUTED, GOLD, RED, GREEN, BLUE,
)
from sprites import load_character
from ui import draw_panel, draw_button, draw_bar, draw_key, darken, draw_flag, draw_scarf_icon, money

CENTER = RENDER_WIDTH // 2

KEYS = {
    pygame.K_UP: "up", pygame.K_w: "up", pygame.K_DOWN: "down", pygame.K_s: "down",
    pygame.K_LEFT: "left", pygame.K_a: "left", pygame.K_RIGHT: "right", pygame.K_d: "right",
    pygame.K_RETURN: "ok", pygame.K_KP_ENTER: "ok", pygame.K_SPACE: "ok", pygame.K_e: "ok",
    pygame.K_ESCAPE: "back", pygame.K_TAB: "tab",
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


def choose_button(rects, selected, actions, moved, clicked, keys=("up", "down")):
    """Shared by all button menus. Returns (selected, was it pressed?)."""
    selected = (selected + actions.count(keys[1]) - actions.count(keys[0])) % len(rects)
    over = hovered(rects, moved)
    if over is not None:
        selected = over
    over = hovered(rects, clicked)
    if over is not None:
        return over, True
    return selected, "ok" in actions


def tick(display):
    return display.frame()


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
    draw_text(surface, "ULTRAS", CENTER, y + 34, CREAM, scale=2, align="center", shadow=INK)


def draw_heading(surface, text):
    draw_text(surface, text, CENTER, 12, GOLD, scale=2, align="center", shadow=INK)


def draw_help(surface, parts):
    """A line at the bottom such as: [ENTER] START  [ESC] BACK"""
    surface.fill(INK, (0, RENDER_HEIGHT - 17, RENDER_WIDTH, 17))
    x = 8
    for key, text in parts:
        x += draw_key(surface, x, RENDER_HEIGHT - 15, key) + 4
        if text:
            x += draw_text(surface, text, x, RENDER_HEIGHT - 12, MUTED) + 12


def backdrop_screen(skyline, display, dt, alpha=130):
    skyline.update(dt)
    skyline.draw(display.canvas)
    darken(display.canvas, alpha)


# ── Main menu ─────────────────────────────────────────────────────────────────

def main_menu(display, options, skyline):
    """Returns "play" or "quit"."""
    labels = ["PLAY", "SETTINGS", "ABOUT", "QUIT"]
    rects = button_list(labels, CENTER, 100)
    selected, time = 0, 0.0
    while True:
        dt = tick(display)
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
    """
    Pick who you play as. Every character has their own save.
    Returns ("continue", save) or ("new", character id), or None for back.
    """
    ids = [char["id"] for char in PLAYABLE]
    saves = {char_id: load_save(char_id) for char_id in ids}
    selected, time = ids.index(options["character"]), 0.0
    card_w, gap = 70, 6
    left = CENTER - (len(ids) * (card_w + gap) - gap) // 2
    cards = [pygame.Rect(left + i * (card_w + gap), 34, card_w, 98) for i in range(len(ids))]

    while True:
        dt = tick(display)
        time += dt
        actions, moved, clicked = read_input(display)
        selected = (selected + actions.count("right") - actions.count("left")) % len(ids)
        over = hovered(cards, clicked)
        start = "ok" in actions
        if over is not None:
            start = start or over == selected      # click again to start
            selected = over
        options["character"] = ids[selected]
        if "back" in actions:
            save_options(options)
            return None
        if start:
            save_options(options)
            save = saves[ids[selected]]
            if save is None:
                return "new", ids[selected]
            choice = small_menu(display, "WHAT NOW?", ["CONTINUE", "NEW STORY", "BACK"])
            if choice == 0:
                return "continue", save
            if choice == 1 and small_menu(display, "DELETE THE OLD STORY?", ["NO", "YES, START OVER"]) == 1:
                return "new", ids[selected]

        canvas = display.canvas
        backdrop_screen(skyline, display, dt)
        draw_heading(canvas, "CHOOSE YOUR CHARACTER")
        for i, card in enumerate(cards):
            _draw_card(canvas, card, PLAYABLE[i], i == selected, time, saves[ids[i]] is not None)
        _draw_stats(canvas, PLAYABLE[selected], saves[ids[selected]])
        draw_help(canvas, [("<", ""), (">", "CHOOSE"), ("ENTER", "START"), ("ESC", "BACK")])
        display.show()


def _draw_card(canvas, card, char, active, time, has_save):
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
    if has_save:
        draw_text(canvas, "SAVE", card.right - 4, card.y + 4, GREEN, align="right", shadow=INK)


def _draw_stats(canvas, char, save):
    draw_panel(canvas, (11, 140, RENDER_WIDTH - 22, 80))
    draw_text(canvas, char["role"], 22, 147, GOLD)
    lines = wrap(char["bio"], 136)[:2]
    for i, line in enumerate(lines):
        draw_text(canvas, line, 22, 158 + i * 9, CREAM)
    y = 158 + len(lines) * 9 + 1
    draw_text(canvas, "SKILL: " + char["perk"]["name"], 22, y, GREEN)
    y += 10
    if save:
        club = CLUBS[save["club"]]
        rank = [name for need, name in RANKS if save["rep"] >= need][-1]
        draw_scarf_icon(canvas, 22, y + 1, save["club"])
        draw_text(canvas, f"{club['short']}  DAY {save['day']}  {money(save['money'])}", 40, y, CREAM)
        draw_text(canvas, f"{rank}, {CITIES[save['city']]['name']}", 22, y + 10, MUTED)
    else:
        draw_text(canvas, "WORKS AT: " + char["job"].upper(), 22, y, MUTED)
        draw_text(canvas, "NO SAVE YET: A NEW STORY", 22, y + 10, MUTED)
    stats = (("HEALTH", char["hp"] / 150, RED),
             ("SPEED", (char["speed"] - 0.6) / 0.6, GREEN),
             ("STAMINA", char["stamina"] / 160, BLUE),
             ("POWER", char["power"] / 1.5, (226, 140, 60)))
    for i, (name, part, color) in enumerate(stats):
        y = 150 + i * 16
        draw_text(canvas, name, 168, y, MUTED)
        draw_bar(canvas, 214, y - 1, 84, 9, part, color)


def small_menu(display, title, labels):
    """A little pop-up with a few buttons. Returns the number, or None for ESC."""
    backdrop = display.canvas.copy()
    darken(backdrop, 140)
    rects = button_list(labels, CENTER, 104, width=150)
    selected, time = 0, 0.0
    while True:
        time += tick(display)
        actions, moved, clicked = read_input(display)
        if "back" in actions:
            return None
        selected, pressed = choose_button(rects, selected, actions, moved, clicked)
        if pressed:
            return selected
        display.canvas.blit(backdrop, (0, 0))
        draw_panel(display.canvas, (CENTER - 90, 78, 180, 30 + len(labels) * 19))
        draw_text(display.canvas, title, CENTER, 88, GOLD, align="center")
        for i, rect in enumerate(rects):
            draw_button(display.canvas, rect, labels[i], i == selected, time)
        display.show()


# ── New story: country and club ───────────────────────────────────────────────

def country_screen(display, skyline):
    """Pick the country your story starts in. Returns its id or None."""
    selected, time = 0, 0.0
    rects = [pygame.Rect(20, 40 + i * 30, 120, 26) for i in range(len(COUNTRY_ORDER))]
    while True:
        dt = tick(display)
        time += dt
        actions, moved, clicked = read_input(display)
        if "back" in actions:
            return None
        selected, pressed = choose_button(rects, selected, actions, moved, clicked)
        if pressed:
            return COUNTRY_ORDER[selected]

        canvas = display.canvas
        backdrop_screen(skyline, display, dt)
        draw_heading(canvas, "CHOOSE YOUR COUNTRY")
        for i, rect in enumerate(rects):
            country = COUNTRIES[COUNTRY_ORDER[i]]
            active = i == selected
            draw_panel(canvas, rect, color=(110, 58, 92) if active else (36, 28, 50),
                       border=GOLD if active else (96, 82, 112), alpha=245)
            draw_flag(canvas, rect.x + 6, rect.y + 7, country["flag"])
            draw_text(canvas, country["name"], rect.x + 32, rect.y + 10, GOLD if active else CREAM)
        country = COUNTRIES[COUNTRY_ORDER[selected]]
        panel = pygame.Rect(150, 40, RENDER_WIDTH - 162, 146)
        draw_panel(canvas, panel)
        draw_flag(canvas, panel.x + 10, panel.y + 10, country["flag"], 30, 20)
        draw_text(canvas, country["name"], panel.x + 48, panel.y + 12, GOLD, scale=2)
        y = panel.y + 40
        for line in wrap(country["about"], panel.width - 20):
            draw_text(canvas, line, panel.x + 10, y, CREAM)
            y += 10
        y += 6
        draw_text(canvas, "CITIES", panel.x + 10, y, MUTED)
        for city in country["cities"]:
            y += 10
            draw_text(canvas, CITIES[city]["name"], panel.x + 18, y, CREAM)
        y += 16
        draw_text(canvas, "PRICES", panel.x + 10, y, MUTED)
        draw_bar(canvas, panel.x + 56, y - 1, 80, 8, (country["price_level"] - 0.7) / 0.6, (226, 140, 60))
        draw_text(canvas, f"MONEY: EURO   SAY: {country['greeting']}", panel.x + 10, y + 14, MUTED)
        draw_help(canvas, [("W", ""), ("S", "CHOOSE"), ("ENTER", "OK"), ("ESC", "BACK")])
        display.show()


def club_screen(display, skyline, country):
    """Pick the club you support. Returns its id or None."""
    clubs = clubs_of_country(country)
    selected, time = 0, 0.0
    rects = [pygame.Rect(14, 40 + i * 36, 140, 32) for i in range(len(clubs))]
    while True:
        dt = tick(display)
        time += dt
        actions, moved, clicked = read_input(display)
        if "back" in actions:
            return None
        selected, pressed = choose_button(rects, selected, actions, moved, clicked)
        if pressed:
            return clubs[selected]

        canvas = display.canvas
        backdrop_screen(skyline, display, dt)
        draw_heading(canvas, "CHOOSE YOUR CLUB")
        for i, rect in enumerate(rects):
            club = CLUBS[clubs[i]]
            active = i == selected
            draw_panel(canvas, rect, color=(110, 58, 92) if active else (36, 28, 50),
                       border=GOLD if active else (96, 82, 112), alpha=245)
            draw_scarf_icon(canvas, rect.x + 6, rect.y + 7, clubs[i])
            draw_text(canvas, club["short"], rect.x + 24, rect.y + 6, GOLD if active else CREAM)
            draw_text(canvas, CITIES[club["city"]]["name"], rect.x + 24, rect.y + 18, MUTED)
        club_id = clubs[selected]
        club = CLUBS[club_id]
        main, second = club["colors"]
        panel = pygame.Rect(162, 40, RENDER_WIDTH - 174, 150)
        draw_panel(canvas, panel)
        for k in range(0, panel.width - 20, 8):                  # a big scarf
            canvas.fill(main if k // 8 % 2 == 0 else second, (panel.x + 10 + k, panel.y + 8, 8, 6))
        draw_text(canvas, club["name"], panel.centerx, panel.y + 18, GOLD, align="center")
        draw_text(canvas, "ULTRAS: " + club["group"] if text_width("ULTRAS: " + club["group"]) < panel.width - 12
                  else club["group"], panel.centerx, panel.y + 30, CREAM, align="center")
        rows = (("CITY", CITIES[club["city"]]["name"]), ("TURF", _turf_text(club)),
                ("RIVAL", CLUBS[club["rival"]]["short"]))
        for i, (label, value) in enumerate(rows):
            draw_text(canvas, label, panel.x + 10, panel.y + 46 + i * 12, MUTED)
            draw_text(canvas, value, panel.x + 56, panel.y + 46 + i * 12, CREAM)
        draw_text(canvas, "TEAM", panel.x + 10, panel.y + 86, MUTED)
        draw_bar(canvas, panel.x + 56, panel.y + 85, 80, 8, (club["strength"] - 0.75) / 0.45, GREEN)
        note = "THE DERBY AGAINST " + CLUBS[club["rival"]]["short"] + " IS THE BIGGEST MATCH OF YOUR YEAR."
        for i, line in enumerate(wrap(note, panel.width - 20)):
            draw_text(canvas, line, panel.x + 10, panel.y + 104 + i * 10, CREAM)
        draw_help(canvas, [("W", ""), ("S", "CHOOSE"), ("ENTER", "OK"), ("ESC", "BACK")])
        display.show()


def _turf_text(club):
    """Which part of the city belongs to the club's fans."""
    if len(CITIES[club["city"]]["clubs"]) == 1:
        return "THE WHOLE CITY"
    return club["turf"].upper() + " SIDE"


def intro_screen(display, skyline, character, club_id):
    """The character's story, letter by letter."""
    club = CLUBS[club_id]
    perk = character["perk"]
    lines = list(character["story"]) + ["", f"You support {club['name']}. Your group: the {club['group']}.",
                                         f"Your skill, {perk['name']}: {perk['about']}"]
    text = "\n".join(lines)
    time, shown = 0.0, 0
    while True:
        dt = tick(display)
        time += dt
        actions, _, clicked = read_input(display)
        shown = min(len(text), int(time * 40))
        if ("ok" in actions or clicked or "back" in actions):
            if shown < len(text):
                time = 999
            else:
                return
        canvas = display.canvas
        backdrop_screen(skyline, display, dt, 180)
        draw_heading(canvas, character["name"] + ": " + character["role"])
        y = 50
        for line in text[:shown].split("\n"):
            for part in wrap(line, RENDER_WIDTH - 60) if line else [""]:
                draw_text(canvas, part, 30, y, CREAM)
                y += 12
            y += 2
        if shown >= len(text):
            draw_help(canvas, [("ENTER", "START THE STORY")])
        display.show()


# ── Pop-ups during the game ───────────────────────────────────────────────────

def message_box(display, title, text, portrait=None, color=GOLD):
    """A message on the frozen game, like a text message on your phone."""
    backdrop = display.canvas.copy()
    darken(backdrop, 110)
    lines = wrap(text, RENDER_WIDTH - 90)
    time = 0.0
    while True:
        time += tick(display)
        actions, _, clicked = read_input(display)
        if time > 0.35 and (actions or clicked):
            display.clock.tick()
            return
        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        height = 34 + len(lines) * 10
        box = pygame.Rect(24, RENDER_HEIGHT - height - 26, RENDER_WIDTH - 48, height)
        draw_panel(canvas, box, border=color)
        x = box.x + 10
        if portrait:
            canvas.fill((92, 74, 112), (box.x + 8, box.y + 8, 20, 20))
            canvas.blit(load_character(portrait)[("down", 0)], (box.x + 10, box.y + 9), (0, 0, 16, 19))
            x += 26
        draw_text(canvas, title, x, box.y + 9, color)
        for i, line in enumerate(lines):
            draw_text(canvas, line, x, box.y + 23 + i * 10, CREAM)
        if int(time * 3) % 2:
            draw_text(canvas, ">", box.right - 10, box.bottom - 10, GOLD)
        display.show()


def choice_menu(display, title, rows, subtitle=None):
    """
    A list to pick from (shops, the travel desk).
    rows: list of (label, right side text, can be picked?)
    Returns the number of the row, or None for ESC.
    """
    backdrop = display.canvas.copy()
    darken(backdrop, 140)
    height = min(9, len(rows))
    top_row, selected, time = 0, 0, 0.0
    while True:
        time += tick(display)
        actions, moved, clicked = read_input(display)
        if "back" in actions:
            display.clock.tick()
            return None
        selected = (selected + actions.count("down") - actions.count("up")) % len(rows)
        if selected < top_row:
            top_row = selected
        elif selected >= top_row + height:
            top_row = selected - height + 1
        visible = list(range(top_row, min(len(rows), top_row + height)))
        rects = [pygame.Rect(30, 52 + i * 17, RENDER_WIDTH - 60, 15) for i in range(len(visible))]
        over = hovered(rects, moved)
        if over is not None:
            selected = visible[over]
        over = hovered(rects, clicked)
        pressed = "ok" in actions or over is not None
        if over is not None:
            selected = visible[over]
        if pressed and rows[selected][2]:
            display.clock.tick()
            return selected

        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        draw_panel(canvas, (20, 24, RENDER_WIDTH - 40, 32 + height * 17 + 14))
        draw_text(canvas, title, CENTER, 31, GOLD, align="center")
        if subtitle:
            draw_text(canvas, subtitle, CENTER, 41, MUTED, align="center")
        for i, row_index in enumerate(range(top_row, min(len(rows), top_row + height))):
            label, right, enabled = rows[row_index]
            rect = pygame.Rect(30, 52 + i * 17, RENDER_WIDTH - 60, 15)
            active = row_index == selected
            if active:
                draw_panel(canvas, rect, color=(110, 58, 92), border=GOLD, alpha=255)
            color = (CREAM if active else (200, 190, 200)) if enabled else (110, 100, 120)
            draw_text(canvas, label, rect.x + 6, rect.y + 4, color)
            draw_text(canvas, right, rect.right - 6, rect.y + 4, GOLD if enabled else (110, 100, 120),
                      align="right")
        draw_help(canvas, [("W", ""), ("S", "CHOOSE"), ("ENTER", "OK"), ("ESC", "CLOSE")])
        display.show()


# ── Settings ──────────────────────────────────────────────────────────────────

SETTING_ROWS = [
    ("difficulty", "DIFFICULTY", "HOW HARD ENEMIES HIT YOU."),
    ("window_scale", "WINDOW SIZE", "HOW BIG THE GAME WINDOW IS."),
    ("fullscreen", "FULLSCREEN", "FILL THE WHOLE SCREEN."),
    ("scanlines", "TV SCANLINES", "DARK LINES, LIKE AN OLD TELEVISION."),
    ("screen_shake", "SCREEN SHAKE", "SHAKE ON HITS AND CRASHES."),
    ("show_fps", "SHOW FPS", "SHOW FRAMES PER SECOND IN THE CORNER."),
    ("sound", "SOUND", "HITS, BLOCKS AND THE CROWD."),
]


def _setting_text(key, value):
    if key == "window_scale":
        return f"{RENDER_WIDTH * value}X{RENDER_HEIGHT * value}"
    if isinstance(value, bool):
        return "ON" if value else "OFF"
    return str(value)


def settings_screen(display, options, skyline=None, backdrop=None):
    """Change options. They are applied right away and saved when you leave."""
    rects = [pygame.Rect(30, 40 + i * 19, RENDER_WIDTH - 60, 17) for i in range(len(SETTING_ROWS))]
    rects.append(pygame.Rect(CENTER - 50, 194, 100, 16))
    selected, time = 0, 0.0
    while True:
        dt = tick(display)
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
            if key == "sound":
                sound.enabled = options["sound"]
                sound.play("punch")

        canvas = display.canvas
        if skyline:
            backdrop_screen(skyline, display, dt)
        else:
            canvas.blit(backdrop, (0, 0))
        draw_heading(canvas, "SETTINGS")
        for i, (key, label, _) in enumerate(SETTING_ROWS):
            active, rect = i == selected, rects[i]
            draw_panel(canvas, rect, color=(110, 58, 92) if active else (36, 28, 50),
                       border=GOLD if active else (96, 82, 112))
            draw_text(canvas, label, rect.x + 10, rect.y + 5, CREAM if active else MUTED)
            value = options[key]
            color = GREEN if value is True else MUTED if value is False else GOLD
            draw_text(canvas, _setting_text(key, value), 244, rect.y + 5, color, align="center")
            if active:
                bounce = int(time * 4) % 2
                draw_text(canvas, "<", 206 - bounce, rect.y + 5, GOLD)
                draw_text(canvas, ">", 277 + bounce, rect.y + 5, GOLD)
        draw_button(canvas, rects[-1], "BACK", on_back, time)
        if not on_back:
            draw_text(canvas, SETTING_ROWS[selected][2], CENTER, 180, CREAM, align="center", shadow=INK)
        draw_help(canvas, [("<", ""), (">", "CHANGE"), ("ESC", "SAVE AND GO BACK")])
        display.show()


# ── About ─────────────────────────────────────────────────────────────────────

ABOUT_PAGES = [
    ("THE GAME", [
        "Pixel City Ultras is a small open world about life on the terraces.",
        "",
        "Pick a country and a club. Earn money, buy scarves, flags and pyro, "
        "make tifos, follow your team home and away, and fight the rival firms.",
        "",
        "Every character has their own apartment and their own save.",
    ]),
    ("CONTROLS", "controls"),            # the whole list from data/controls.py
    ("MONEY", [
        "LEGAL: work shifts at an OFFICE or a WAREHOUSE. Press the arrow keys the screen asks for.",
        "",
        "ILLEGAL: buy stock from the supplier in the ROOMS. Walk up to people and press E to sell. "
        "Every sale makes you hotter: watch the heat bar, cops and undercover buyers.",
        "",
        "Prices are different in every country.",
    ]),
    ("MATCHDAY", [
        "League matches every other day, cup nights abroad every fourth day. Kickoff 18:00.",
        "",
        "Before: buy gear at the FAN SHOP, make tifos at your pub. Before kickoff and after "
        "the match the two firms meet OUTSIDE the stadium (X on the map): bring your crew.",
        "",
        "In the stadium: no fighting. Chant at the drum, hang flags, raise the tifo, light pyro.",
        "Use the STATION to travel to away matches.",
    ]),
    ("CREDITS", [
        "Game by Sljivoa14.",
        "",
        "Made with Python and Pygame.",
        "",
        "Every picture is pixel art drawn by code, with Pillow. The city maps are made up.",
        "",
        f"Version {VERSION}. Still in progress!",
    ]),
]


def about_screen(display, skyline):
    page, scroll = 0, 0
    tab_w = 58
    tabs = [pygame.Rect(CENTER - len(ABOUT_PAGES) * tab_w // 2 + i * tab_w, 34, tab_w - 3, 16)
            for i in range(len(ABOUT_PAGES))]
    panel = pygame.Rect(16, 54, RENDER_WIDTH - 32, 166)
    while True:
        dt = tick(display)
        actions, _, clicked = read_input(display)
        old = page
        page = (page + actions.count("right") - actions.count("left")) % len(ABOUT_PAGES)
        over = hovered(tabs, clicked)
        if over is not None:
            page = over
        if page != old:
            scroll = 0
        scroll += (actions.count("down") - actions.count("up")) * 20
        if "back" in actions or "ok" in actions:
            return

        canvas = display.canvas
        backdrop_screen(skyline, display, dt)
        draw_heading(canvas, "ABOUT")
        for i, tab in enumerate(tabs):
            active = i == page
            draw_panel(canvas, tab, color=(196, 70, 74) if active else (36, 28, 50),
                       border=GOLD if active else (96, 82, 112))
            draw_text(canvas, ABOUT_PAGES[i][0], tab.centerx, tab.y + 5,
                      CREAM if active else MUTED, align="center")
        draw_panel(canvas, panel)
        content = ABOUT_PAGES[page][1]
        if content == "controls":
            scroll = draw_controls(canvas, panel, scroll)
            draw_help(canvas, [("<", ""), (">", "PAGE"), ("W", ""), ("S", "SCROLL"), ("ESC", "BACK")])
        else:
            y = 62
            for item in content:
                if item:
                    for line in wrap(item, RENDER_WIDTH - 56):
                        draw_text(canvas, line, 26, y, CREAM)
                        y += 10
                    y += 2
                else:
                    y += 5
            draw_help(canvas, [("<", ""), (">", "NEXT PAGE"), ("ESC", "BACK")])
        display.show()


def draw_controls(canvas, panel, scroll):
    """
    Every key of the game (data/controls.py) in a scrolling list inside panel.
    Returns the scroll position, kept inside the list.
    """
    rows = []                                   # (kind, key, text)
    for group, keys in CONTROLS:
        rows.append(("group", group, ""))
        for key, text in keys:
            lines = wrap(text, panel.width - 118)
            rows.append(("key", key, lines[0]))
            rows.extend(("more", "", line) for line in lines[1:])
        rows.append(("gap", "", ""))
    heights = {"group": 13, "key": 12, "more": 9, "gap": 4}
    total = sum(heights[r[0]] for r in rows)
    view = panel.height - 10
    scroll = max(0, min(scroll, total - view))
    canvas.set_clip(panel.inflate(-4, -4))
    y = panel.y + 6 - scroll
    for kind, key, text in rows:
        if kind == "group":
            draw_text(canvas, key, panel.x + 8, y + 2, GOLD)
            canvas.fill((96, 82, 112), (panel.x + 8, y + 10, panel.width - 16, 1))
        elif kind == "key":
            width = draw_key(canvas, panel.x + 10, y, key)
            draw_text(canvas, text, max(panel.x + 112, panel.x + 10 + width + 6), y + 3, CREAM)
        elif kind == "more":
            draw_text(canvas, text, panel.x + 112, y, CREAM)
        y += heights[kind]
    canvas.set_clip(None)
    if total > view:                            # a scroll bar
        bar_h = max(12, int(view * view / total))
        bar_y = panel.y + 5 + int((view - bar_h) * scroll / (total - view))
        canvas.fill((60, 50, 76), (panel.right - 5, panel.y + 5, 2, view))
        canvas.fill(GOLD, (panel.right - 5, bar_y, 2, bar_h))
    return scroll


def controls_screen(display, backdrop):
    """All the controls, over the paused game."""
    scroll = 0
    panel = pygame.Rect(16, 30, RENDER_WIDTH - 32, 188)
    while True:
        tick(display)
        actions, _, _ = read_input(display)
        if "back" in actions or "ok" in actions or "tab" in actions:
            return
        scroll += (actions.count("down") - actions.count("up")) * 20
        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        draw_heading(canvas, "CONTROLS")
        draw_panel(canvas, panel)
        scroll = draw_controls(canvas, panel, scroll)
        draw_help(canvas, [("W", ""), ("S", "SCROLL"), ("ESC", "BACK")])
        display.show()


# ── Pause ─────────────────────────────────────────────────────────────────────

def pause_menu(display, options):
    """Returns "resume", "phone" or "menu". The frozen game stays visible behind it."""
    backdrop = display.canvas.copy()
    darken(backdrop, 150)
    labels = ["RESUME", "PHONE", "CONTROLS", "SETTINGS", "SAVE AND QUIT"]
    rects = button_list(labels, CENTER, 96)
    selected, time = 0, 0.0
    while True:
        time += display.frame()
        actions, moved, clicked = read_input(display)
        if "back" in actions:
            return "resume"
        selected, pressed = choose_button(rects, selected, actions, moved, clicked)
        if pressed and selected == 0:
            return "resume"
        if pressed and selected == 1:
            return "phone"
        if pressed and selected == 2:
            controls_screen(display, backdrop)
        if pressed and selected == 3:
            settings_screen(display, options, backdrop=backdrop)
        if pressed and selected == 4:
            return "menu"

        display.canvas.blit(backdrop, (0, 0))
        draw_text(display.canvas, "PAUSED", CENTER, 60, GOLD, scale=3, align="center", shadow=INK)
        for i, rect in enumerate(rects):
            draw_button(display.canvas, rect, labels[i], i == selected, time)
        display.show()
