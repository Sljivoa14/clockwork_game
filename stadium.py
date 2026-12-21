"""
stadium.py
----------
Inside the stadium on matchday. You stand on the terrace with your group
(the home fans on the left, the away fans on the right, a fence between
them) and look down on the pitch. The layout and the crowd numbers are in
data/stadium.py.

What you can do during the match:
    E at the drum      lead a chant (raises the atmosphere, the end jumps)
    E at the fence     hang one of your flags
    T                  raise a tifo: a giant choreography over the whole stand
    G                  light a flare (stewards may see it: a fine)
    H                  throw a smoke bomb in your colors
There is NO FIGHTING in here: the stewards don't allow it.

THE CROWD: the terraces are packed with fans. They aren't real people (that
would be far too slow): every fan is only a position and a picture, and the
whole end moves together on one beat. Each end has a MODE (clapping, jumping,
scarves up, the poznan...) that its capo changes every few seconds. So the
work for hundreds of fans is: work out the pose of each end once per frame,
then draw every fan in it.

A good atmosphere helps your team score (league.py).
"""

import math
import random

import pygame

from characters import ultra_looks
from data.clubs import CLUBS
from data.stadium import (
    WIDTH, HEIGHT, FENCE_X, STAND_TOP, STAND_BOTTOM, EXIT_TILES, CROWD_SPACING, HOME_FILL,
    AWAY_FILL, FLAG_CARRIERS, FAR_STAND_ROWS, MAKE_ROOM, BEATS_PER_SECOND, PROGRAM, MODE_TIME,
    IDLE_TIME, CHANTS, CROWD_FLARE_EVERY, CROWD_SMOKE_EVERY, MAX_PYRO,
)
from pixelfont import draw_text, text_width
from settings import TILE_SIZE, INK, CREAM, GOLD, RENDER_WIDTH
from sprites import load_character
from world import TileMap

T = TILE_SIZE
PITCH = pygame.Rect(8, 2 * T + 2, WIDTH * T - 16, 6 * T - 4)
ADS = ["PIXEL COLA", "BIG BURGER", "TURBO BET", "SUPER TV", "ULTRA GAS"]
GROUPS = 4              # fans move in 4 groups, a tiny bit after each other (a wave)
SKIN = (220, 178, 140)


class CrowdFan:
    """One fan on the terrace: just where they stand and what they look like."""
    __slots__ = ("stadium", "x", "y", "club", "group", "frames", "flag", "bubble", "bubble_timer")

    def __init__(self, stadium, x, y, club, group, look, flag):
        self.stadium, self.x, self.y, self.club, self.group = stadium, x, y, club, group
        self.frames = load_character(look)
        self.flag = flag
        self.bubble, self.bubble_timer = None, 0.0

    def draw(self, surface, camera_x, camera_y):
        stand = self.stadium.stands[self.club]
        mode = stand["mode"]
        jump, beat = stand["pose"][self.group]
        sx, sy = round(self.x - camera_x), round(self.y - camera_y) - jump
        facing = "down" if mode == "poznan" else "up"
        surface.blit(self.frames[(facing, 0)], (sx - 8, sy - 22))
        main, second = stand["colors"]
        top = sy - 21
        if mode in ("clap", "jump", "scarves"):            # arms up
            spread = 3 if (mode == "clap" and beat < 0.5) else 6
            for side in (-1, 1):
                surface.fill(INK, (sx + side * spread - 1, top - 5, 2, 7))
                surface.fill(SKIN, (sx + side * spread - 1, top - 6, 2, 2))
            if mode == "scarves":                          # the scarf held up high
                surface.fill(INK, (sx - 7, top - 9, 14, 4))
                for i in range(12):
                    surface.fill(main if i // 2 % 2 == 0 else second, (sx - 6 + i, top - 8, 1, 2))
        elif mode == "poznan":                             # arms on the neighbours' shoulders
            surface.fill(SKIN, (sx - 8, top + 7, 16, 1))
        if self.flag:
            self._draw_flag(surface, sx, top, main, second, stand["time"])
        if self.bubble_timer > 0:
            draw_text(surface, self.bubble, sx, top - 14, CREAM, align="center", shadow=INK)

    def _draw_flag(self, surface, sx, top, main, second, time):
        """A big flag on a pole, waving."""
        pole_x = sx + 5
        surface.fill(INK, (pole_x, top - 22, 1, 24))
        for col in range(14):
            wave = round(math.sin(time * 7 + col * 0.55 + self.x) * 1.5)
            color = main if col < 5 or col > 9 else second
            surface.fill(color, (pole_x + 1 + col, top - 22 + wave, 1, 9))


class Stadium(TileMap):
    def __init__(self, building, match, player_club):
        self.building = building
        self.match = match                      # today's match here (league.py)
        self.home, self.away = match["home"], match["away"]
        self.side = "right" if player_club == self.away else "left"
        self.player_club = player_club
        self.solid = []
        for y in range(HEIGHT):
            row = []
            for x in range(WIDTH):
                walkable = STAND_TOP <= y <= STAND_BOTTOM and x != FENCE_X
                row.append(not walkable)
            self.solid.append(row)
        for mx, my in EXIT_TILES.values():
            self.solid[my][mx] = False
        drum = (1, STAND_TOP) if self.side == "left" else (WIDTH - 2, STAND_TOP)
        self.solid[drum[1]][drum[0]] = True
        self.finish()
        self.exit_tile = EXIT_TILES[self.side]
        self.drum = drum
        self.spots = {drum: {"type": "chant"}}
        xs = range(0, FENCE_X) if self.side == "left" else range(FENCE_X + 1, WIDTH)
        for x in xs:
            self.spots.setdefault((x, STAND_TOP - 1), {"type": "hang_flag"})
        self.rng = random.Random(match["day"])
        self.flags = []                         # (x, club) flags on the fence
        self.tifo_timer = 0.0
        self.tifo_club = None
        self.flares = []                        # {"x", "y", "life", "color"}
        self.goal_flash = 0.0
        self.goal_club = None
        self.chant = 0.0                        # how loud our end is right now
        self.energy = 0.5                       # our end's atmosphere, 0-1 (game.py sets it)
        self.time = 0.0
        self.player_spot = (-999, -999)         # fans step aside for you
        self._make_players()
        self._make_crowd()
        self.ground = None

    @property
    def name(self):
        return "STADIUM"

    # ── The crowd ─────────────────────────────────────────────────────────────

    def _make_crowd(self):
        """Painted dots on the far stand, and the packed terraces (CrowdFan)."""
        self.crowd = []
        for y in range(3, 2 * T - 2, max(3, (2 * T - 4) // FAR_STAND_ROWS)):
            for x in range(3, WIDTH * T - 3, 5):
                club = self.home if x < WIDTH * T // 2 else self.away
                self.crowd.append((x + (y // 4) % 3, y, club, self.rng.random()))
        self.fans = []
        step_x, step_y = CROWD_SPACING
        drum = ((self.drum[0] + 0.5) * T, (self.drum[1] + 0.5) * T)
        for club, x0, x1, fill in ((self.home, 0, FENCE_X * T, HOME_FILL),
                                   (self.away, (FENCE_X + 1) * T, WIDTH * T, AWAY_FILL)):
            looks = ultra_looks(club)
            for row, y in enumerate(range(STAND_TOP * T + 10, (STAND_BOTTOM + 1) * T + 4, step_y)):
                for x in range(x0 + 5 + (row % 2) * step_x // 2, x1 - 3, step_x):
                    if self.rng.random() > fill:
                        continue
                    if abs(x - drum[0]) < 12 and abs(y - drum[1]) < 14:
                        continue                      # room for the drum
                    fx = x + self.rng.randint(-1, 1)
                    group = min(GROUPS - 1, int((fx - x0) / max(1, x1 - x0) * GROUPS))
                    flag = self.rng.random() < FLAG_CARRIERS
                    self.fans.append(CrowdFan(self, fx, y, club, group, self.rng.choice(looks), flag))
        self.stands = {}
        for club in (self.home, self.away):
            self.stands[club] = {"mode": "idle", "timer": self.rng.uniform(*IDLE_TIME), "colors": CLUBS[club]["colors"],
                                 "pose": [(0, 0.0)] * GROUPS, "time": 0.0,
                                 "flare": self.rng.uniform(*CROWD_FLARE_EVERY),
                                 "smoke": self.rng.uniform(*CROWD_SMOKE_EVERY)}
        self.shouting = []

    def crowd_things(self, view):
        """The fans to draw this frame, for game.draw_standing_things: (y, kind, fan, None)."""
        px, py = self.player_spot
        things = []
        for fan in self.fans:
            if not view.collidepoint(fan.x, fan.y):
                continue
            if abs(fan.x - px) < MAKE_ROOM and abs(fan.y - py) < MAKE_ROOM * 0.8:
                continue                               # they step aside for you
            things.append((fan.y, 3, fan, None))
        return things

    def set_mode(self, club, mode, seconds=None):
        stand = self.stands[club]
        stand["mode"] = mode
        stand["timer"] = seconds if seconds is not None else self.rng.uniform(*MODE_TIME)

    def shout(self, club, count=8, texts=CHANTS):
        """Some fans of an end shout something."""
        fans = [f for f in self.fans if f.club == club]
        for fan in self.rng.sample(fans, min(count, len(fans))):
            fan.bubble, fan.bubble_timer = self.rng.choice(texts), self.rng.uniform(1.2, 2.2)
            self.shouting.append(fan)

    def _next_mode(self, club, live):
        stand = self.stands[club]
        if stand["mode"] not in ("idle", "sad"):
            self.set_mode(club, "idle", self.rng.uniform(*IDLE_TIME))
            return
        energy = self.energy if club == self.player_club else 0.5
        if not live and self.rng.random() < 0.6:
            self.set_mode(club, "idle", self.rng.uniform(*IDLE_TIME))
            return
        weights = [w * (1 + energy if mode in ("jump", "poznan") else 1) for mode, w in PROGRAM]
        mode = self.rng.choices([m for m, _ in PROGRAM], weights)[0]
        self.set_mode(club, mode)
        if self.rng.random() < 0.5:
            self.shout(club, 5)

    def _update_crowd(self, dt, live):
        self.time += dt
        for club, stand in self.stands.items():
            stand["time"] = self.time
            stand["timer"] -= dt
            if stand["timer"] <= 0:
                self._next_mode(club, live)
            # One pose for every group of the end: everybody on the same beat
            mode, poses = stand["mode"], []
            for group in range(GROUPS):
                beat = (self.time * BEATS_PER_SECOND - group * 0.08) % 1.0
                if mode == "jump":
                    jump = round(abs(math.sin(beat * math.pi)) * 4)
                elif mode in ("poznan", "scarves", "clap"):
                    jump = 1 if beat < 0.5 else 0
                elif mode == "idle":
                    jump = 1 if math.sin(self.time * 1.5 + group) > 0.6 else 0
                else:
                    jump = 0
                poses.append((jump, beat))
            stand["pose"] = poses
            # The fans light their own pyro during the match
            if live:
                for kind, every in (("flare", CROWD_FLARE_EVERY), ("smoke", CROWD_SMOKE_EVERY)):
                    stand[kind] -= dt
                    if stand[kind] <= 0:
                        stand[kind] = self.rng.uniform(*every)
                        self._crowd_pyro(club, kind)
        for fan in self.shouting:
            fan.bubble_timer -= dt
        self.shouting = [f for f in self.shouting if f.bubble_timer > 0]

    def _crowd_pyro(self, club, kind):
        if len(self.flares) >= MAX_PYRO:
            return
        fans = [f for f in self.fans if f.club == club]
        if not fans:
            return
        fan = self.rng.choice(fans)
        color = None if kind == "flare" else CLUBS[club]["colors"][self.rng.randint(0, 1)]
        self.light(fan.x, fan.y - 4, color, 6.0 if kind == "flare" else 5.0)

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt, live):
        """live: the match while it's being played (or None before/after)."""
        self.tifo_timer = max(0.0, self.tifo_timer - dt)
        self.goal_flash = max(0.0, self.goal_flash - dt)
        self.chant = max(0.0, self.chant - dt * 0.15)
        for flare in self.flares:
            flare["life"] -= dt
        self.flares = [f for f in self.flares if f["life"] > 0]
        self._update_crowd(dt, live)
        if not live:
            return
        self.ball_timer -= dt
        if self.ball_timer <= 0:                 # a pass
            self.ball_timer = self.rng.uniform(0.5, 1.3)
            team = self.rng.choice((self.home, self.away))
            mates = [p for p in self.players if p["team"] == team]
            target = self.rng.choice(mates)
            self.ball_to = [target["x"], target["y"]]
        for i in (0, 1):
            self.ball[i] += (self.ball_to[i] - self.ball[i]) * min(1, dt * 3)
        for p in self.players:
            pull = 0.35 if abs(p["bx"] - self.ball[0]) < 0.3 else 0.15
            goal_x = p["bx"] + (self.ball[0] - 0.5) * 0.4
            goal_y = p["by"] + (self.ball[1] - p["by"]) * pull
            p["x"] += (goal_x - p["x"]) * min(1, dt * 1.5) + self.rng.uniform(-0.002, 0.002)
            p["y"] += (goal_y - p["y"]) * min(1, dt * 1.5) + self.rng.uniform(-0.002, 0.002)

    def goal(self, club):
        self.goal_flash, self.goal_club = 3.0, club
        self.ball = [1.0 if club == self.home else 0.0, 0.5]
        self.ball_to = [0.5, 0.5]
        self.ball_timer = 2.5
        for p in self.players:
            p["x"], p["y"] = p["bx"], p["by"]
        other = self.away if club == self.home else self.home
        self.set_mode(club, "jump", 7.0)
        self.set_mode(other, "sad", 6.0)
        self.shout(club, 9, ["GOAL!", "GOOOL!", "YES!"])

    def lead_chant(self, club):
        """You led a chant at the drum: the whole end goes."""
        self.chant = 1.0
        self.set_mode(club, self.rng.choice(("jump", "clap", "scarves", "poznan")), 10.0)
        self.shout(club, 8)

    def in_my_section(self, tile):
        x, y = tile
        if not STAND_TOP <= y <= STAND_BOTTOM:
            return False
        return x < FENCE_X if self.side == "left" else x > FENCE_X

    def raise_tifo(self, club):
        self.tifo_timer, self.tifo_club = 7.0, club
        self.set_mode(club, "scarves", 7.0)

    def light(self, x, y, color, life=5.0):
        self.flares.append({"x": x, "y": y, "life": life, "color": color})

    def hang_flag(self, tile_x, club):
        self.flags.append((tile_x, club))

    def _make_players(self):
        """22 little players that run after the ball."""
        self.players = []
        rows = [(0.08, [0.5]), (0.25, [0.2, 0.4, 0.6, 0.8]), (0.42, [0.25, 0.5, 0.75]),
                (0.62, [0.2, 0.5, 0.8])]
        for team, direction in ((self.home, 1), (self.away, -1)):
            for depth, spots in rows:
                for spot in spots:
                    base_x = depth if direction == 1 else 1 - depth
                    self.players.append({"team": team, "bx": base_x, "by": spot,
                                         "x": base_x, "y": spot, "dir": direction})
        self.ball = [0.5, 0.5]
        self.ball_to = [0.5, 0.5]
        self.ball_timer = 0.0

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw_ground(self, surface, camera_x, camera_y, time=0.0):
        ox, oy = -camera_x, -camera_y
        surface.fill((30, 26, 40))
        live = self.match
        # The far stand with its crowd
        surface.fill((70, 66, 84), (ox, oy, WIDTH * T, 2 * T))
        for x, y, club, phase in self.crowd:
            busy = self.stands[club]["mode"] in ("jump", "clap", "scarves", "poznan")
            jump = int(abs(math.sin(time * 6 + phase * 6)) * 2) if busy or self.goal_flash else 0
            main, second = CLUBS[club]["colors"]
            surface.fill(main if phase < 0.6 else second, (ox + x, oy + y - jump, 3, 3))
            surface.fill((220, 180, 150), (ox + x + 1, oy + y - 2 - jump, 1, 1))
        # The pitch
        pitch = PITCH.move(ox, oy)
        for i, x in enumerate(range(pitch.left, pitch.right, 16)):
            surface.fill((72, 150, 74) if i % 2 else (84, 166, 82), (x, pitch.top, min(16, pitch.right - x), pitch.height))
        white = (236, 240, 230)
        pygame.draw.rect(surface, white, pitch, 1)
        pygame.draw.line(surface, white, (pitch.centerx, pitch.top), (pitch.centerx, pitch.bottom - 1))
        pygame.draw.circle(surface, white, pitch.center, 12, 1)
        for side in (0, 1):
            box = pygame.Rect(0, 0, 26, 50)
            box.centery = pitch.centery
            box.left = pitch.left if side == 0 else pitch.right - 26
            pygame.draw.rect(surface, white, box, 1)
            goal = pygame.Rect(0, 0, 4, 18)
            goal.centery = pitch.centery
            goal.right = pitch.left + 1 if side == 0 else pitch.right + 3
            pygame.draw.rect(surface, (250, 250, 250), goal, 1)
        for p in self.players:
            px = pitch.left + p["x"] * pitch.width
            py = pitch.top + p["y"] * pitch.height
            main, second = CLUBS[p["team"]]["colors"]
            surface.fill(INK, (round(px) - 2, round(py) - 4, 5, 7))
            surface.fill(main, (round(px) - 1, round(py) - 3, 3, 3))
            surface.fill(second, (round(px) - 1, round(py), 3, 2))
        bx = pitch.left + self.ball[0] * pitch.width
        by = pitch.top + self.ball[1] * pitch.height
        surface.fill((250, 250, 250), (round(bx) - 1, round(by) - 1, 2, 2))

        # Advertising boards and the fence
        board_y = oy + 8 * T
        for i, x in enumerate(range(0, WIDTH * T, 64)):
            surface.fill(((200, 60, 60), (60, 110, 200), (240, 190, 60), (60, 160, 90), (150, 80, 180))[i % 5],
                         (ox + x, board_y, 64, 9))
            draw_text(surface, ADS[i % len(ADS)], ox + x + 32, board_y + 1, CREAM, align="center")
        surface.fill((50, 46, 60), (ox, board_y + 9, WIDTH * T, 7))
        for x in range(0, WIDTH * T, 3):
            surface.fill((120, 120, 136), (ox + x, board_y + 9, 1, 7))
        for tile_x, club in self.flags:
            main, second = CLUBS[club]["colors"]
            for k in range(0, 30, 6):
                surface.fill(main if k // 6 % 2 == 0 else second, (ox + tile_x * T - 7 + k, board_y + 9, 6, 7))

        # The terraces: concrete steps
        for ty in range(STAND_TOP, HEIGHT):
            color = (112, 108, 124) if ty % 2 else (100, 96, 112)
            surface.fill(color, (ox, oy + ty * T, WIDTH * T, T))
            surface.fill((80, 76, 92), (ox, oy + ty * T + T - 2, WIDTH * T, 2))
        surface.fill((40, 36, 50), (ox, oy + (HEIGHT - 1) * T, WIDTH * T, T))
        for mx, my in EXIT_TILES.values():
            surface.fill((140, 104, 80), (ox + mx * T, oy + my * T, T, T))
        # The fence between home and away
        fx = ox + FENCE_X * T
        surface.fill((50, 46, 60), (fx, oy + STAND_TOP * T, T, (HEIGHT - STAND_TOP) * T))
        for y in range(STAND_TOP * T, HEIGHT * T, 3):
            surface.fill((130, 130, 146), (fx, oy + y, T, 1))
        # The drum: where the capo leads the chants
        dx, dy = self.drum
        drum = pygame.Rect(ox + dx * T + 2, oy + dy * T + 2, 12, 12)
        pygame.draw.ellipse(surface, INK, drum)
        pygame.draw.ellipse(surface, (200, 60, 50), drum.inflate(-2, -2))
        pygame.draw.ellipse(surface, (240, 230, 210), drum.inflate(-6, -8))

        self._draw_tifo(surface, ox, oy, time)
        self._draw_scoreboard(surface, ox, oy)

    def _draw_tifo(self, surface, ox, oy, time):
        if self.tifo_timer <= 0:
            return
        club = self.tifo_club
        main, second = CLUBS[club]["colors"]
        x0 = 0 if self.side == "left" else FENCE_X + 1
        x1 = FENCE_X if self.side == "left" else WIDTH
        area = pygame.Rect(ox + x0 * T, oy + STAND_TOP * T, (x1 - x0) * T, (STAND_BOTTOM - STAND_TOP + 1) * T)
        rise = min(1.0, (7.0 - self.tifo_timer) * 1.5, self.tifo_timer * 1.5)
        visible = area.copy()
        visible.height = int(area.height * rise)
        visible.bottom = area.bottom
        surface.set_clip(visible)
        for i, x in enumerate(range(area.left, area.right, 10)):
            surface.fill(main if i % 2 == 0 else second, (x, area.top, 10, area.height))
        name = CLUBS[club]["group"]
        scale = 2 if text_width(name, 2) < area.width - 8 else 1
        band = pygame.Rect(area.left, area.centery - 10, area.width, 20)
        surface.fill(second, band)
        surface.fill(main, band.inflate(0, -4))
        draw_text(surface, name, area.centerx, band.centery - 3 * scale, second, scale=scale,
                  align="center", shadow=INK)
        # Sparkles where the flags move
        for k in range(12):
            sx = area.left + (k * 37 + int(time * 40)) % area.width
            sy = area.top + (k * 23) % area.height
            surface.fill(CREAM, (sx, sy, 1, 1))
        surface.set_clip(None)

    def _draw_scoreboard(self, surface, ox, oy):
        match = self.match
        home, away = CLUBS[self.home]["short"], CLUBS[self.away]["short"]
        hg, ag = match.get("hg", 0), match.get("ag", 0)
        text = f"{home} {hg} - {ag} {away}"
        width = text_width(text) + 14
        box = pygame.Rect(RENDER_WIDTH // 2 - width // 2 + ox, oy + 2 * T + 22, width, 12)   # under the HUD
        surface.fill(INK, box)
        pygame.draw.rect(surface, GOLD, box, 1)
        draw_text(surface, text, box.centerx, box.y + 3, CREAM, align="center")
        if self.goal_flash > 0 and int(self.goal_flash * 6) % 2:
            main = CLUBS[self.goal_club]["colors"][0]
            draw_text(surface, "GOAL!", RENDER_WIDTH // 2 + ox, oy + 4 * T + 8, main, scale=3, align="center", shadow=INK)

    def draw_lights(self, surface, camera_x, camera_y, time):
        """Flares and smoke, drawn after the people."""
        for flare in self.flares:
            x, y = flare["x"] - camera_x, flare["y"] - camera_y
            if flare["color"] is None:                # a flare: red glow
                glow = pygame.Surface((48, 48), pygame.SRCALPHA)
                strength = 70 + int(30 * math.sin(time * 30))
                pygame.draw.circle(glow, (255, 80, 40, strength), (24, 24), 22)
                pygame.draw.circle(glow, (255, 200, 120, strength + 60), (24, 24), 6)
                surface.blit(glow, (x - 24, y - 40))
            else:                                     # smoke in club colors
                cloud = pygame.Surface((40, 40), pygame.SRCALPHA)
                alpha = int(min(1, flare["life"] / 2) * 120)
                for k in range(5):
                    rise = (5 - flare["life"]) * 8
                    pygame.draw.circle(cloud, flare["color"] + (alpha,), (20 + (k - 2) * 5, 26 - k * 4), 9)
                surface.blit(cloud, (x - 20, y - 40 - (5 - flare["life"]) * 6))
