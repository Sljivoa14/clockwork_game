"""
citymap.py
----------
The city map (M, or click the minimap): the whole city with the fan zones
painted in the colors of the club that owns them, and every place that
matters (what the map shows is in data/territory.py, MAP_PLACES).

    arrows / mouse   pick a place (its name and what you do there are shown)
    ENTER / click    set a WAYPOINT there: an arrow on the screen leads you
    Z                zones on / off
    + / - / wheel    zoom
    M / ESC / TAB    close

The phone's MAP app draws the same map (draw_map), without the controls.
"""

import pygame

from data.clubs import CLUBS
from data.territory import MAP_PLACES
from factions import relation
from menu import QuitGame, draw_help
from pixelfont import draw_text, text_width, wrap
from settings import RENDER_WIDTH, INK, CREAM, MUTED, GOLD, GREEN, RED
from ui import draw_panel, darken
from world import tile_center

PLACE = {kind: (letter, color, label, info) for kind, letter, color, label, info in MAP_PLACES}
BUILDING_PLACES = ["stadium", "supplier", "gearshop", "fanshop", "station",
                   "hospital", "police", "garage"]
ZOOMS = [1.0, 2.0, 3.0]
MAP_AREA = pygame.Rect(4, 16, 216, 156)


def places(game):
    """Everything to show on the map: a list of {"kind", "x", "y", "label", "info"}."""
    city = game.city
    found = []

    def add(kind, x, y, label=None, info=None):
        letter, color, name, text = PLACE[kind]
        found.append({"kind": kind, "x": x, "y": y, "label": label or name, "info": info or text,
                      "letter": letter, "color": color})

    target = game.mission_target_any()
    if target:
        mission = game.story.current()
        add("mission", *target, "MISSION: " + mission["title"] if mission else None)
    if game.waypoint:
        add("waypoint", game.waypoint[0], game.waypoint[1])
    clash = game.population.clash_info()
    if clash:
        point, rival, meet = clash
        add("clash", *point, meet["name"], f"{CLUBS[rival]['group']} WAIT HERE. BRING YOUR CREW")
    home = game.home_building()
    if home:
        add("home", *tile_center(home["front"]))
    job = game.job_building()
    if job:
        add("work", *tile_center(job["front"]), "YOUR JOB: " + game.job()["place"])
    for building in city.buildings:
        style = building["style"]
        x, y = tile_center(building["front"])
        if style == "pub" and building.get("club"):
            club = building["club"]
            if club == game.club:
                add("pub", x, y, CLUBS[club]["short"] + " PUB", f"{CLUBS[club]['group']}: THE CAPO, CREW, TIFOS")
            else:
                mood = {"ally": "FRIENDS OF YOURS", "hostile": "HOSTILE: STAY AWAY OR COME TO FIGHT",
                        "neutral": "THEY LEAVE YOU ALONE WITHOUT YOUR SCARF"}[relation(game.club, club)]
                add("rival_pub", x, y, f"{CLUBS[club]['short']} PUB ({CLUBS[club]['group']})", mood)
        elif style in BUILDING_PLACES:
            add(style, x, y)
    return found


def zone_info(game):
    """Per zone: (club, center tile, how many tags, how many of them are yours)."""
    city = game.city
    rows = []
    for club, center in city.zones:
        spots = [s for tile, s in city.tag_spots.items() if city.zone_of(tile) == club]
        mine = sum(1 for s in spots if s["owner"] == game.club)
        rows.append((club, center, len(spots), mine))
    return rows


class MapView:
    """Which part of the city is shown, and how big."""

    def __init__(self, city, area, zoom=1.0, center=None):
        self.city, self.area = city, area
        fit = min(area.width / city.width, area.height / city.height)
        self.scale = fit * zoom
        w, h = area.width / self.scale, area.height / self.scale
        cx, cy = center if center else (city.width / 2, city.height / 2)
        self.left = max(0.0, min(city.width - w, cx - w / 2))
        self.top = max(0.0, min(city.height - h, cy - h / 2))
        self.w, self.h = min(w, city.width), min(h, city.height)

    def to_screen(self, px, py):
        """A point in the city (pixels) -> a point on the map."""
        return (round(self.area.x + (px / 16 - self.left) * self.scale),
                round(self.area.y + (py / 16 - self.top) * self.scale))

    def to_city(self, sx, sy):
        return ((sx - self.area.x) / self.scale + self.left) * 16, ((sy - self.area.y) / self.scale + self.top) * 16

    def blit(self, canvas, picture):
        part = pygame.Rect(int(self.left), int(self.top), max(1, int(self.w + 1)), max(1, int(self.h + 1)))
        part = part.clip(picture.get_rect())
        image = pygame.transform.scale(picture.subsurface(part),
                                       (round(part.width * self.scale), round(part.height * self.scale)))
        x = self.area.x - round((self.left - part.x) * self.scale)
        y = self.area.y - round((self.top - part.y) * self.scale)
        canvas.set_clip(self.area)
        canvas.blit(image, (x, y))
        canvas.set_clip(None)


def draw_map(canvas, area, game, time, zoom=1.0, center=None, zones=True, selected=None, labels=True):
    """The map with zones and places. Returns (view, places)."""
    city = game.city
    view = MapView(city, area, zoom, center)
    canvas.fill(INK, area.inflate(2, 2))
    view.blit(canvas, city.minimap)
    found = places(game)
    if zones:
        view.blit(canvas, city.zone_picture())
        # Your tags: little dots in your colors
        for tile, spot in city.tag_spots.items():
            if spot["owner"]:
                sx, sy = view.to_screen(*tile_center(tile))
                if area.collidepoint(sx, sy):
                    canvas.fill(CLUBS[spot["owner"]]["colors"][0], (sx, sy, 2, 2))
        if labels:
            for club, center_tile, _, _ in zone_info(game):
                sx, sy = view.to_screen(*tile_center(center_tile))
                if area.collidepoint(sx, sy):
                    _draw_zone_name(canvas, area, CLUBS[club]["short"], sx, sy,
                                    [view.to_screen(p["x"], p["y"]) for p in found])
    canvas.set_clip(area)
    for i, place in enumerate(found):
        sx, sy = view.to_screen(place["x"], place["y"])
        _draw_marker(canvas, sx, sy, place, i == selected, time)
    px, py = view.to_screen(*game.player_point())
    if int(time * 4) % 2:
        canvas.fill(INK, (px - 3, py - 3, 7, 7))
        canvas.fill(CREAM, (px - 2, py - 2, 5, 5))
    canvas.set_clip(None)
    return view, found


def _draw_zone_name(canvas, area, name, sx, sy, markers):
    """The club's name on a dark box, above its pub (below it if a place is in the way)."""
    box = pygame.Rect(0, 0, text_width(name) + 4, 11)
    for y in (sy - 12, sy + 13):
        box.center = (sx, y)
        box.clamp_ip(area)
        if not any(box.colliderect((mx - 5, my - 5, 11, 11)) for mx, my in markers):
            break
    canvas.fill(INK, box)
    draw_text(canvas, name, box.x + 2, box.y + 2, CREAM)


def _draw_marker(canvas, sx, sy, place, selected, time):
    color, letter = place["color"], place["letter"]
    if place["kind"] in ("mission", "clash", "waypoint") and int(time * 3) % 2:
        color = CREAM
    if letter:
        box = pygame.Rect(sx - 4, sy - 4, 9, 9)
        canvas.fill(INK, box.inflate(2, 2))
        canvas.fill(color, box)
        draw_text(canvas, letter, sx + 1, sy - 3, INK, align="center")
    else:
        canvas.fill(INK, (sx - 3, sy - 3, 7, 7))
        canvas.fill(color, (sx - 2, sy - 2, 5, 5))
    if selected:
        pygame.draw.rect(canvas, GOLD if int(time * 6) % 2 else CREAM, (sx - 7, sy - 7, 15, 15), 1)


def _legend(canvas, game, found):
    """The right column: zones (with how many tags are yours) and the place letters."""
    panel = pygame.Rect(224, 16, RENDER_WIDTH - 228, 204)
    draw_panel(canvas, panel)
    y = panel.y + 4
    draw_text(canvas, "ZONES", panel.x + 4, y, GOLD)
    draw_text(canvas, "TAGS", panel.right - 4, y, MUTED, align="right")
    y += 10
    # A club can have two pubs in its city: one line per club is enough
    for club, tags, mine in dict.fromkeys((club, tags, mine) for club, _, tags, mine in zone_info(game)):
        main, second = CLUBS[club]["colors"]
        canvas.fill(second, (panel.x + 4, y, 7, 7))
        canvas.fill(main, (panel.x + 5, y + 1, 5, 5))
        rel = "YOURS" if club == game.club else relation(game.club, club).upper()
        color = GREEN if club == game.club else RED if rel == "HOSTILE" else MUTED
        draw_text(canvas, CLUBS[club]["short"], panel.x + 14, y, color)
        y += 9
        draw_text(canvas, rel, panel.x + 14, y, MUTED)
        if tags:
            draw_text(canvas, f"{mine}/{tags}", panel.right - 4, y, MUTED, align="right")
        y += 9
    if not game.city.zones:
        draw_text(canvas, "NO GROUPS HERE", panel.x + 4, y, MUTED)
        y += 9
    y += 4
    draw_text(canvas, "PLACES", panel.x + 4, y, GOLD)
    y += 10
    shown = []
    for place in found:
        if place["kind"] in shown or not place["letter"]:
            continue
        shown.append(place["kind"])
        letter, color, label, _ = PLACE[place["kind"]]
        if y > panel.bottom - 9:
            break
        draw_text(canvas, letter, panel.x + 8, y, color, align="center")
        draw_text(canvas, label, panel.x + 14, y, CREAM)
        y += 9


def map_screen(display, game):
    """The interactive map. Returns when it's closed."""
    backdrop = display.canvas.copy()
    darken(backdrop, 200)
    zoom_level, zones, selected, time = 0, True, None, 0.0
    hint = ""
    view = None
    found = places(game)
    # Start on the mission (or the clash), else nothing
    for i, place in enumerate(found):
        if place["kind"] in ("mission", "clash"):
            selected = i
            break
    while True:
        time += display.frame()
        mouse_click = None
        step = 0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise QuitGame
            if event.type == pygame.KEYDOWN:
                key = event.key
                if key in (pygame.K_ESCAPE, pygame.K_m, pygame.K_TAB):
                    display.clock.tick()
                    return
                if key in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s):
                    step = 1
                elif key in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w):
                    step = -1
                elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    zoom_level = min(len(ZOOMS) - 1, zoom_level + 1)
                elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    zoom_level = max(0, zoom_level - 1)
                elif key == pygame.K_z:
                    zones = not zones
                elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE):
                    if selected is not None:
                        hint = _set_waypoint(game, found[selected])
            elif event.type == pygame.MOUSEWHEEL:
                zoom_level = max(0, min(len(ZOOMS) - 1, zoom_level + (1 if event.y > 0 else -1)))
            elif event.type == pygame.MOUSEMOTION:
                spot = display.mouse_pos(event.pos)
                near = _place_at(found, view, spot) if view else None
                if near is not None:
                    selected = near
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_click = display.mouse_pos(event.pos)
        if step and found:
            selected = 0 if selected is None else (selected + step) % len(found)
        center = None
        if selected is not None and ZOOMS[zoom_level] > 1:
            center = (found[selected]["x"] / 16, found[selected]["y"] / 16)
        elif ZOOMS[zoom_level] > 1:
            px, py = game.player_point()
            center = (px / 16, py / 16)

        canvas = display.canvas
        canvas.blit(backdrop, (0, 0))
        view, found = draw_map(canvas, MAP_AREA, game, time, ZOOMS[zoom_level], center, zones, selected)
        if mouse_click and MAP_AREA.collidepoint(mouse_click):
            near = _place_at(found, view, mouse_click)
            if near is not None:
                selected = near
                hint = _set_waypoint(game, found[near])
            else:
                x, y = view.to_city(*mouse_click)
                game.waypoint = (x, y, "WAYPOINT")
                hint = "WAYPOINT SET"
            found = places(game)
        draw_text(canvas, f"{game.city.name} - TERRITORY MAP", 6, 5, GOLD, shadow=INK)
        draw_text(canvas, f"ZOOM X{ZOOMS[zoom_level]:.0f}", RENDER_WIDTH - 6, 5, MUTED, align="right")
        _legend(canvas, game, found)
        # The place you picked: what it is
        info = pygame.Rect(4, 176, 216, 44)
        draw_panel(canvas, info)
        if selected is not None and selected < len(found):
            place = found[selected]
            draw_text(canvas, place["label"], info.x + 6, info.y + 5, place["color"])
            for i, line in enumerate(wrap(place["info"], info.width - 12)[:2]):
                draw_text(canvas, line, info.x + 6, info.y + 14 + i * 9, CREAM)
            distance = int(((place["x"] - game.player_point()[0]) ** 2 + (place["y"] - game.player_point()[1]) ** 2) ** 0.5 / 16)
            draw_text(canvas, f"{distance} M AWAY", info.right - 6, info.y + 34, MUTED, align="right")
        else:
            draw_text(canvas, "PICK A PLACE: ARROWS OR MOUSE", info.x + 6, info.y + 5, MUTED)
            draw_text(canvas, "COLORED SQUARES: ULTRAS ZONES", info.x + 6, info.y + 16, CREAM)
        if hint:
            draw_text(canvas, hint, info.x + 6, info.y + 34, GREEN)
        draw_help(canvas, [("<", ""), (">", "PICK"), ("ENTER", "WAYPOINT"), ("Z", "ZONES"),
                           ("+", "ZOOM"), ("M", "CLOSE")])
        display.show()


def _place_at(found, view, spot):
    best, best_distance = None, 7
    for i, place in enumerate(found):
        sx, sy = view.to_screen(place["x"], place["y"])
        distance = max(abs(sx - spot[0]), abs(sy - spot[1]))
        if distance < best_distance:
            best, best_distance = i, distance
    return best


def _set_waypoint(game, place):
    if place["kind"] == "waypoint":
        game.waypoint = None
        return "WAYPOINT REMOVED"
    game.waypoint = (place["x"], place["y"], place["label"])
    return "WAYPOINT SET"
