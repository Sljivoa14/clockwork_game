"""
phone.py
--------
Your phone (TAB). Five apps:

    MAP      the whole city, with the fan zones and the places (M: the big map)
    MISSION  what to do now
    MATCHES  your club's next matches and the league table
    GROUPS   the ranking of all the ultras groups by respect
    BAG      what you carry, and your story so far
"""

import pygame

from citymap import draw_map
from data.clubs import CLUBS, country_of_club
from data.countries import CITIES, COUNTRIES
from data.economy import ITEMS, PRODUCTS
from data.weapons import WEAPONS
from menu import read_input, tick, hovered
from pixelfont import draw_text, wrap
from settings import RENDER_WIDTH, RENDER_HEIGHT, CREAM, MUTED, GOLD, GREEN, RED, ACTIVE
from ui import draw_panel, darken, draw_scarf_icon, money

APPS = ["MAP", "MISSION", "MATCHES", "GROUPS", "BAG"]
PHONE = pygame.Rect(18, 8, RENDER_WIDTH - 36, RENDER_HEIGHT - 16)


def phone_screen(display, game, start="MAP"):
    backdrop = display.canvas.copy()
    darken(backdrop, 170)
    app, time = APPS.index(start), 0.0
    tab_w = (PHONE.width - 12) // len(APPS)
    tabs = [pygame.Rect(PHONE.x + 6 + i * tab_w, PHONE.y + 6, tab_w - 2, 14) for i in range(len(APPS))]
    while True:
        time += tick(display)
        actions, _, clicked = read_input(display)
        if "back" in actions or "tab" in actions:
            display.clock.tick()
            return
        app = (app + actions.count("right") - actions.count("left")) % len(APPS)
        over = hovered(tabs, clicked)
        if over is not None:
            app = over

        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        draw_panel(canvas, PHONE.inflate(6, 6), color=(24, 22, 30), border=(120, 110, 140), alpha=255)
        canvas.fill((34, 30, 46), PHONE)
        for i, tab in enumerate(tabs):
            active = i == app
            draw_panel(canvas, tab, color=ACTIVE if active else (46, 40, 60),
                       border=GOLD if active else (90, 80, 110), alpha=255)
            draw_text(canvas, APPS[i], tab.centerx, tab.y + 4, CREAM if active else MUTED, align="center")
        area = pygame.Rect(PHONE.x + 8, PHONE.y + 26, PHONE.width - 16, PHONE.height - 34)
        {"MAP": _map, "MISSION": _mission, "MATCHES": _matches, "GROUPS": _groups, "BAG": _bag}[APPS[app]](
            canvas, area, game, time)
        display.show()


def _map(canvas, area, game, time):
    """The city with the fan zones and the places (the same map as M)."""
    city = game.city
    draw_map(canvas, pygame.Rect(area.x, area.y, area.width, area.height - 12), game, time)
    draw_text(canvas, f"{city.name}  ({COUNTRIES[CITIES[city.city_id]['country']]['name']})",
              area.x, area.bottom - 9, GOLD)
    draw_text(canvas, "M: THE BIG MAP", area.right, area.bottom - 9, MUTED, align="right")


def _mission(canvas, area, game, time):
    mission = game.story.current()
    y = area.y + 4
    if mission:
        draw_text(canvas, "FROM: " + game.story.sender(), area.x + 4, y, MUTED)
        draw_text(canvas, mission["title"], area.x + 4, y + 12, GOLD, scale=2)
        y += 34
        for line in wrap(game.story.text(), area.width - 10):
            draw_text(canvas, line, area.x + 4, y, CREAM)
            y += 10
        progress = game.story.progress_text()
        if progress:
            draw_text(canvas, "DONE: " + progress, area.x + 4, y + 6, GREEN)
            y += 12
        rep, cash = mission["reward"]
        draw_text(canvas, f"REWARD: {rep} RESPECT" + (f"  {money(cash)}" if cash else ""), area.x + 4, y + 10, MUTED)
        y += 24
    else:
        draw_text(canvas, "NO MORE MISSIONS", area.x + 4, y, GOLD, scale=2)
        y += 24
        for line in wrap(game.story.text(), area.width - 10):
            draw_text(canvas, line, area.x + 4, y, CREAM)
            y += 10
    done = game.save["mission"]
    draw_text(canvas, f"STORY: {done} MISSIONS DONE", area.x + 4, area.bottom - 10, MUTED)


def _matches(canvas, area, game, time):
    league = game.league
    y = area.y + 2
    draw_text(canvas, "NEXT MATCHES", area.x + 4, y, GOLD)
    y += 11
    for match in league.next_matches(game.clock.day, 4):
        home, away = CLUBS[match["home"]]["short"], CLUBS[match["away"]]["short"]
        kind = "DERBY" if match["derby"] else match["kind"].upper()
        where = CITIES[match["city"]]["name"]
        color = RED if match["derby"] else CREAM
        draw_text(canvas, f"DAY {match['day']}", area.x + 4, y, MUTED)
        draw_text(canvas, f"{home} - {away}", area.x + 44, y, color)
        draw_text(canvas, f"{kind} {where}", area.right - 4, y, MUTED, align="right")
        y += 10
    y += 6
    draw_text(canvas, "LEAGUE TABLE", area.x + 4, y, GOLD)
    draw_text(canvas, "P  W  D  L  PTS", area.right - 4, y, MUTED, align="right")
    y += 11
    for i, (club, row) in enumerate(league.sorted_table()):
        color = GOLD if club == game.club else CREAM
        draw_text(canvas, f"{i + 1}. {CLUBS[club]['name']}", area.x + 4, y, color)
        draw_text(canvas, f"{row[0]:<2} {row[1]:<2} {row[2]:<2} {row[3]:<2} {row[6]:>3}",
                  area.right - 4, y, color, align="right")
        y += 10
    y += 6
    if league.results:
        draw_text(canvas, "LAST RESULTS", area.x + 4, y, GOLD)
    for i, result in enumerate(league.results[:4]):
        draw_text(canvas, result, area.x + 4 + (i % 2) * (area.width // 2), y + 11 + (i // 2) * 10, CREAM)


def _groups(canvas, area, game, time):
    respect = game.save["respect"]
    ranking = sorted(respect.items(), key=lambda item: -item[1])
    draw_text(canvas, "ULTRAS RANKING", area.x + 4, area.y + 2, GOLD)
    mine = [club for club, _ in ranking].index(game.club)
    first = max(0, min(mine - 6, len(ranking) - 14))
    for row, (club, value) in enumerate(ranking[first:first + 14]):
        y = area.y + 14 + row * 10
        color = GOLD if club == game.club else CREAM
        draw_scarf_icon(canvas, area.x + 4, y + 1, club)
        draw_text(canvas, f"{first + row + 1}. {CLUBS[club]['group']}", area.x + 20, y, color)
        flag = COUNTRIES[country_of_club(club)]["name"][:3]
        draw_text(canvas, f"{flag}  {value}", area.right - 4, y, color, align="right")


def _bag(canvas, area, game, time):
    player = game.player
    y = area.y + 2
    draw_text(canvas, "WEAPONS", area.x + 4, y, GOLD)
    names = [WEAPONS[w]["name"] + ("" if player.weapons.get(w) is None else f" ({player.weapons[w]})")
             for w in player.owned_weapons()]
    for i, line in enumerate(wrap(", ".join(names), area.width - 10)):
        draw_text(canvas, line, area.x + 4, y + 11 + i * 10, CREAM)
    y += 34
    draw_text(canvas, "GEAR", area.x + 4, y, GOLD)
    gear = [f"{ITEMS[i]['name']} X{n}" for i, n in player.items.items() if n]
    for i, line in enumerate(wrap(", ".join(gear) or "NOTHING", area.width - 10)):
        draw_text(canvas, line, area.x + 4, y + 11 + i * 10, CREAM)
    y += 34
    draw_text(canvas, "STOCK", area.x + 4, y, GOLD)
    stock = [f"{PRODUCTS[p]['name']} X{n}" for p, n in player.stock.items() if n]
    draw_text(canvas, ", ".join(stock) or "NOTHING", area.x + 4, y + 11, CREAM)
    y += 28
    stats = game.save["stats"]
    lines = [f"MATCHES {stats['matches']}   AWAY DAYS {stats['away']}   CLASHES WON {stats['clashes']}",
             f"KNOCKOUTS {stats['kos']}   TIFOS {stats['tifos']}   PYRO {stats['pyro']}",
             f"EARNED LEGAL {money(stats['earned_legal'])}   ILLEGAL {money(stats['earned_illegal'])}",
             f"ARRESTED {stats['arrests']}   HOSPITAL {stats['hospital']}   RESPECT {player.rep}"]
    draw_text(canvas, "YOUR STORY", area.x + 4, y, GOLD)
    for i, line in enumerate(lines):
        draw_text(canvas, line, area.x + 4, y + 11 + i * 10, CREAM)
