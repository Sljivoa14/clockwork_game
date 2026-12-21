"""
population.py
-------------
Keeps the streets around you alive.

The city is far too big to move every person and car in it, so only the
part around you lives (that's how GTA does it too): new people step out of
doors or appear a bit outside the screen, and people far away disappear.
Who appears depends on where and when you are:

    - every club's ultras live in their ZONE around their pub (world.py),
      and stay there. The rest of the city is normal people.
    - fewer people at night
    - on matchday, fans of the two clubs walk to the stadium
    - before and after your club's match, the two firms meet at a fixed
      spot OUTSIDE the stadium: THE CLASH (an organized fight; there is no
      fighting inside the stadium). Your own group turns up too.
    - at night, while you are in your own zone, a hostile firm may come in
      to fight (at most once a night): A RAID. Beat them all to defend your
      streets.
The times and places are in data/territory.py.
"""

import math

import pygame

from characters import CIVILIANS, ultra_looks
from cop import Cop
from data.clubs import CLUBS
from data.territory import (
    MEETUPS, MEETUP_TRIGGER, MEETUP_CHARGE, RIVAL_FIRM, OWN_FIRM, RAID_WAIT, RAID_RANGE, RAID_GIVE_UP,
    RAID_HOURS, RAIDS_PER_DAY,
)
from data.factions import ULTRA_SHARE, MATCH_FAN_SHARE
from data.life import MEET_FRIEND_CHANCE
import factions
from npc import NPC
from settings import (
    TILE_SIZE, PEDESTRIANS, PATROL_COPS, ACTIVE_RADIUS, DESPAWN_RADIUS, TRAFFIC_CARS,
    CAR_SPAWN_MIN, CAR_SPAWN_MAX, CAR_DESPAWN, RENDER_WIDTH, RENDER_HEIGHT,
    STADIUM_OPENS, KICKOFF,
)
from traffic import spawn_car
from vehicle import Vehicle, CIVIL_TYPES, CAR_TYPES
from world import tile_center, SIDEWALK, PLAZA, PATH, GRASS, ZONE_RADIUS

T = TILE_SIZE


class Population:
    def __init__(self, game):
        self.game = game
        self.rng = game.rng
        self.clash = None          # {"key", "fighters", "allies", "done", "rival", "meet"}
        self.clashes_done = set()  # (day, meetup id) of clashes that are over
        self.raid = None           # {"club", "fighters"} while a rival firm is in your zone
        self.raid_timer = self.rng.uniform(*RAID_WAIT)
        self.raid_days = {}        # day -> raids that day

    # ── Starting a city ───────────────────────────────────────────────────────

    def fill(self, city):
        """People, parked cars and traffic for a city you just arrived in."""
        rng = self.rng
        self.clash, self.raid = None, None
        self.raid_timer = rng.uniform(*RAID_WAIT)
        for x, y, angle in city.parking_spots:
            if rng.random() < 0.55:
                kind = rng.choice(CIVIL_TYPES)
                city.vehicles.append(Vehicle(kind, x, y, angle, rng.randrange(CAR_TYPES[kind]["colors"])))
        for _ in range(PEDESTRIANS):
            self._spawn_person(city, anywhere=True)
        for _ in range(TRAFFIC_CARS):
            self._spawn_traffic(city, 0)

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt):
        game, city = self.game, self.game.scene
        if not city.is_city:
            return
        px, py = game.player_point()
        far = DESPAWN_RADIUS * T
        screen = self._screen_rect()
        city.npcs = [n for n in city.npcs if n.leader or n.clash or not (
            (abs(n.x - px) > far or abs(n.y - py) > far) and not screen.collidepoint(n.x, n.y))]
        city.vehicles = [c for c in city.vehicles if not (
            c.temporary and c is not game.player.in_car and not c.passengers
            and math.hypot(c.x - px, c.y - py) > CAR_DESPAWN and not screen.collidepoint(c.x, c.y))]

        people = sum(1 for n in city.npcs if not n.is_cop and not n.leader and not n.clash)
        wanted = PEDESTRIANS if 7 * 60 <= game.clock.minute <= 23 * 60 else PEDESTRIANS // 2
        for _ in range(2):
            if people < wanted:
                self._spawn_person(city)
                people += 1
        patrol = sum(1 for n in city.npcs if n.is_cop and n.patrol)
        if patrol < PATROL_COPS and self.rng.random() < dt:
            tile = self._spawn_tile(city)
            if tile:
                city.npcs.append(Cop(tile, self.rng, patrol=True))
        traffic = sum(1 for c in city.vehicles if c.ai and c.kind != "police")
        if traffic < TRAFFIC_CARS:
            self._spawn_traffic(city, CAR_SPAWN_MIN)
        self._update_clash(city)
        self._update_raid(city, dt)

    def _screen_rect(self):
        cam_x, cam_y = self.game.cam_x, self.game.cam_y
        return pygame.Rect(int(cam_x) - 24, int(cam_y) - 40, RENDER_WIDTH + 48, RENDER_HEIGHT + 80)

    def _spawn_traffic(self, city, min_distance):
        px, py = self.game.player_point()
        car = spawn_car(city, self.rng, (px, py), min_distance, CAR_SPAWN_MAX, city.vehicles)
        if car:
            car.driver_look = self.rng.choice(CIVILIANS)["id"]
            city.vehicles.append(car)

    def _spawn_tile(self, city, anywhere=False):
        """A walkable tile near the player, but not on the screen."""
        px, py = self.game.player_point()
        here = (int(px // T), int(py // T))
        screen = self._screen_rect()
        for _ in range(20):
            tile = city.random_walk_tile(self.rng, here, ACTIVE_RADIUS)
            if city.tile_at(tile) not in (SIDEWALK, PLAZA, PATH, GRASS):
                continue
            x, y = tile_center(tile)
            if anywhere or not screen.collidepoint(x, y):
                return tile
        return None

    def _spawn_person(self, city, anywhere=False):
        game, rng = self.game, self.rng
        # Sometimes someone comes out of a door that's close by
        door = None
        if not anywhere and rng.random() < 0.35:
            px, py = game.player_point()
            close = [b for b in city.buildings
                     if abs(b["front"][0] * T - px) < ACTIVE_RADIUS * T and abs(b["front"][1] * T - py) < ACTIVE_RADIUS * T]
            if close:
                door = rng.choice(close)
        tile = door["front"] if door else self._spawn_tile(city, anywhere)
        if tile is None:
            return
        x, y = tile_center(tile)
        club = self._local_club(city, x, y)
        minute = game.clock.minute
        match = game.match_here()
        npc = None
        if match and STADIUM_OPENS - 90 <= minute < KICKOFF + 10 and rng.random() < MATCH_FAN_SHARE:
            fan_club = rng.choice((match["home"], match["away"]))
            npc = NPC(tile, rng.choice(ultra_looks(fan_club)), rng, kind="ultra", club=fan_club)
            npc.peaceful = True                  # going to the match, not looking for trouble
            npc.goal = {"door": True, "stay": 0}
            npc.path = city.find_path(tile, city.stadium["front"]) or []
        elif club and 9 * 60 <= minute and rng.random() < ULTRA_SHARE:
            npc = NPC(tile, rng.choice(ultra_looks(club)), rng, kind="ultra", club=club)
            npc.home = city.zone_center(club, tile)
        if npc is None:
            npc = NPC(tile, rng.choice(CIVILIANS)["id"], rng)
        city.npcs.append(npc)

    def _local_club(self, city, x, y):
        """Whose fans live here (None = neutral streets)."""
        return city.zone_of((int(x // T), int(y // T)))

    # ── Where do people go? ───────────────────────────────────────────────────

    def pick_goal(self, npc):
        """Returns (tile, go inside?, seconds to stay there)."""
        game, rng, city = self.game, self.rng, self.game.scene
        here = npc.tile()
        if npc.is_cop:
            return city.random_walk_tile(rng, here, 14), False, rng.uniform(2, 6)
        if getattr(npc, "raid", False):                   # raiders hunt you down
            return game.player.tile(), False, 0
        match = game.match_here()
        if npc.kind == "ultra":
            if match and npc.club in (match["home"], match["away"]) and \
                    STADIUM_OPENS - 90 <= game.clock.minute < KICKOFF + 10:
                return city.stadium["front"], True, 0
            # Ultras stay in their zone: around their pub
            home = getattr(npc, "home", None) or city.zone_center(npc.club, here)
            if home is None:                              # a visitor: go back where you came from
                return city.random_walk_tile(rng, here, 12), True, 0
            if rng.random() < 0.45:
                return city.random_walk_tile(rng, home, 4), False, rng.uniform(6, 16)
            return city.random_walk_tile(rng, home, ZONE_RADIUS - 5), False, rng.uniform(3, 10)
        if npc.kind == "civ" and rng.random() < MEET_FRIEND_CHANCE:
            # Walk over to someone who is standing around, and talk
            for other in city.npcs:
                if other is not npc and other.kind == "civ" and other.wait > 4 and not other.path \
                        and abs(other.x - npc.x) < 160 and abs(other.y - npc.y) < 160:
                    spots = [t for t in city.neighbours(other.tile()) if city.can_walk(t)]
                    if spots:
                        other.wait += 6
                        return rng.choice(spots), False, rng.uniform(6, 12)
        roll = rng.random()
        if roll < 0.35:
            doors = [b["front"] for b in city.buildings if b["style"] != "stadium"
                     and abs(b["front"][0] - here[0]) + abs(b["front"][1] - here[1]) < 24]
            if doors:
                return rng.choice(doors), True, 0
        if roll < 0.8:
            return city.random_walk_tile(rng, here, 16), False, rng.uniform(2, 8)
        return city.random_walk_tile(rng, here, 10), False, rng.uniform(6, 15)

    # ── The clash ─────────────────────────────────────────────────────────────

    def clash_info(self):
        """The clash going on or waiting right now: (point, rival club, meetup), or None."""
        game = self.game
        match = game.match_here()
        if not match or game.club not in (match["home"], match["away"]):
            return None
        rival = match["away"] if match["home"] == game.club else match["home"]
        city = game.scene if game.scene.is_city else game.city
        minute, day = game.clock.minute, game.clock.day
        for meet in MEETUPS:
            key = (day, meet["id"])
            busy = self.clash is not None and self.clash["key"] == key and not self.clash["done"]
            if key in self.clashes_done or not (meet["start"] <= minute < meet["end"] or busy):
                continue
            return tile_center(self.meet_spot(city, meet)), rival, meet
        return None

    def meet_spot(self, city, meet):
        """Where the firms meet: the same spot every time, a bit away from the stadium."""
        import random
        rng = random.Random(f"{city.city_id}-{meet['id']}")
        sx, sy = city.stadium["front"]
        x0, x1, y0, y1 = meet["offset"]
        for _ in range(300):
            tile = (sx + rng.randint(x0, x1), sy + rng.randint(y0, y1))
            if city.can_walk(tile) and city.tile_at(tile) in (SIDEWALK, PLAZA, PATH, GRASS):
                return tile
        return city.stadium["front"]

    def _make_firm(self, city, club, center, count, facing, fallback):
        firm = []
        for i in range(count):
            tile = (center[0] + i % 4 - 1, center[1] + i // 4)
            if not city.can_walk(tile):
                tile = center if city.can_walk(center) else fallback
            npc = NPC(tile, self.rng.choice(ultra_looks(club)), self.rng, kind="ultra", club=club)
            npc.brave, npc.clash, npc.stays = True, True, True
            npc.facing = facing
            firm.append(npc)
            city.npcs.append(npc)
        return firm

    def _update_clash(self, city):
        game = self.game
        info = self.clash_info()
        if info is None:
            return
        (cx, cy), rival, meet = info
        key = (game.clock.day, meet["id"])
        px, py = game.player_point()
        if self.clash is None or self.clash["key"] != key:
            if math.hypot(cx - px, cy - py) < MEETUP_TRIGGER:
                # Both firms line up, a few steps apart
                spot = (int(cx // T), int(cy // T))
                derby = CLUBS[game.club]["rival"] == rival or CLUBS[rival]["rival"] == game.club
                fighters = self._make_firm(city, rival, (spot[0], spot[1] - 2), RIVAL_FIRM[1 if derby else 0], "down", spot)
                own = max(1, OWN_FIRM - len(game.crew) // 2)
                allies = self._make_firm(city, game.club, (spot[0], spot[1] + 2), own, "up", spot)
                self.clash = {"key": key, "fighters": fighters, "allies": allies, "done": False,
                              "rival": rival, "meet": meet, "charged": False}
                game.say(f"{meet['name']}: THE {CLUBS[rival]['group']} ARE HERE!")
            return
        if self.clash["done"]:
            return
        fighters, allies = self.clash["fighters"], self.clash["allies"]
        if not self.clash["charged"] and math.hypot(cx - px, cy - py) < MEETUP_CHARGE and not game.player.in_car:
            # Everybody charges: firm against firm, you and your crew in the middle of it
            self.clash["charged"] = True
            game.say("CHARGE!")
            counts = factions.attackers(game)
            for npc in fighters + allies:
                npc.stays = False
                target = factions.choose_target(npc, game, 300, counts)
                if target is not None:
                    npc.fight(target)
                    counts[id(target)] = counts.get(id(target), 0) + 1
            for npc in allies:
                npc.say(self.rng.choice(("COME ON!", "LET'S GO!", "TOGETHER!")), 1.5)
            if fighters:
                game.crew_join_fight(fighters[0])
        if all(not n.alive or n not in city.npcs for n in fighters):
            self.clash["done"] = True
            self.clashes_done.add(key)
            for npc in allies:                  # your group goes back home
                npc.clash, npc.enemy = False, None
            game.clash_won()
        elif math.hypot(cx - px, cy - py) > MEETUP_TRIGGER * 2.5:
            # You didn't show up (or you ran): both firms leave
            self.clash["done"] = True
            self.clashes_done.add(key)
            for npc in fighters + allies:
                npc.clash, npc.stays, npc.enemy = False, False, None
            game.say("THE FIRMS WENT HOME")

    # ── Raids ─────────────────────────────────────────────────────────────────

    def raid_club(self, city):
        """Which firm would raid your zone here: the other club of the city,
        or your rival travelling in."""
        game = self.game
        others = [c for c in city.data["clubs"] if c != game.club]
        return others[0] if others else CLUBS[game.club]["rival"]

    def _update_raid(self, city, dt):
        game, player = self.game, self.game.player
        if self.raid:
            self._run_raid(city)
            return
        here = player.tile()
        at_home = city.zone_of(here) == game.club and not player.in_car and player.alive
        if not at_home or (self.clash and not self.clash["done"]) or game.crime.stars:
            return
        hour = game.clock.minute // 60
        start, end = RAID_HOURS
        night = hour >= start or hour < end
        day = game.clock.day if hour >= start else game.clock.day - 1      # the night belongs to the evening
        if not night or self.raid_days.get(day, 0) >= RAIDS_PER_DAY:
            return
        self.raid_timer -= dt
        if self.raid_timer > 0:
            return
        self.raid_timer = self.rng.uniform(*RAID_WAIT)
        if self._start_raid(city):
            self.raid_days[day] = self.raid_days.get(day, 0) + 1

    def _start_raid(self, city):
        game, rng = self.game, self.rng
        club = self.raid_club(city)
        px, py = game.player_point()
        here = (int(px // T), int(py // T))
        screen = self._screen_rect()
        spots = [t for t, steps in city.distances_to(*here, max_steps=26).items()
                 if steps >= 16 and city.can_walk(t) and not screen.collidepoint(*tile_center(t))]
        if not spots:
            return False
        start = rng.choice(spots)
        count = 3 + min(3, len(game.crew)) + rng.randint(0, 1)
        fighters = []
        for i in range(count):
            near = [t for t in city.neighbours(start) if city.can_walk(t)] + [start]
            tile = rng.choice(near)
            npc = NPC(tile, rng.choice(ultra_looks(club)), rng, kind="ultra", club=club)
            npc.brave, npc.clash, npc.raid = True, True, True
            fighters.append(npc)
            city.npcs.append(npc)
        self.raid = {"club": club, "fighters": fighters}
        game.say(f"THE {CLUBS[club]['group']} ARE IN YOUR STREETS!")
        return True

    def _run_raid(self, city):
        """Raiders walk to you and fight you, your crew and your local fans."""
        game, player = self.game, self.game.player
        fighters = [n for n in self.raid["fighters"] if n.alive and n in city.npcs]
        if not fighters:
            self.raid = None
            game.raid_won()
            return
        px, py = game.player_point()
        if all(math.hypot(n.x - px, n.y - py) > RAID_GIVE_UP for n in fighters):   # you ran away
            for npc in fighters:
                npc.clash = npc.raid = False
                npc.enemy = None
            self.raid = None
            game.say("THE RAIDERS WENT HOME")
            return
        for npc in fighters:
            if not npc.enemy and npc.distance_to(player) < RAID_RANGE and player.alive and not player.in_car:
                npc.say("OI!", 1.0)
                npc.fight(game.pick_target(npc) or player)
                game.crew_join_fight(npc)
                # Your club's fans in the street come to help you
                factions.call_backup(game, game.club, npc.x, npc.y, 160)
