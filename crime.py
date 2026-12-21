"""
crime.py
--------
Stars, witnesses and the police. The numbers are in data/police.py.

The police ignore you until you commit a crime that somebody sees:

    - a cop who can SEE it (close, and no building in between) gives you
      the stars right away
    - otherwise the nearest civilian takes out a phone. If they finish the
      call (CALL_TIME seconds), you get the stars. Knock them down first and
      nobody will know...

The chase:
    - on foot  : cops chase you on foot
    - in a car : police cars chase you, and ram you once they're close.
                 Slow down next to them and the cops jump out to arrest you.
    - every cop and police car knows where you were LAST SEEN. Out of their
      sight they drive or walk there and search around it, and your stars
      fade one by one (LOSE_STAR_TIME seconds per star). Hide!

With 1-2 stars a cop who stands next to you long enough arrests you
(BUSTED). With more stars they fight.
"""

import math

import pygame

from cop import Cop
from data.police import (
    CRIMES, REPEAT_TIME, SIGHT, CAR_SIGHT, LOSE_STAR_TIME, FOOT_COPS, CARS_PER_STAR, MAX_CARS,
    CAR_PURSUIT_RANGE, CAR_PURSUIT_SPEED,
)
from settings import (
    WANTED_MAX, WITNESS_RANGE, BUST_TIME, BUST_MAX_STARS, ATTACK_DISTANCE, COP_SPAWN_MAX_STEPS,
    RENDER_WIDTH, RENDER_HEIGHT, TILE_SIZE,
)
from traffic import spawn_car, PursuitAI


class Crime:
    def __init__(self, game):
        self.game = game
        self.stars = 0
        self.decay = 0.0          # seconds without being seen
        self.bust = 0.0           # how far an arrest has come (0 to BUST_TIME)
        self.spawn_timer = 0.0
        self.police_cars = []
        self.last_seen = None     # (x, y): where the police saw you last
        self.seen = False         # does any cop see you right now?
        self.recent = {}          # crime -> game time it last gave stars

    def clear(self):
        self.stars, self.decay, self.bust = 0, 0.0, 0.0
        self.last_seen, self.seen = None, False
        for car in self.police_cars:
            self._back_to_road(car)
        self.police_cars = []

    # ── Who sees what ─────────────────────────────────────────────────────────

    def cop_sees(self, cop, x, y, reach=SIGHT):
        """Can this cop (or police car) see the point x, y?"""
        if math.hypot(cop.x - x, cop.y - y) > reach:
            return False
        scene = self.game.scene
        return not scene.is_city or scene.line_of_sight(cop.x, cop.y, x, y)

    def cops_see(self, x, y):
        game = self.game
        if any(n.is_cop and n.alive and self.cop_sees(n, x, y) for n in game.scene.npcs):
            return True
        if game.scene.is_city:
            return any(car.driver and car.ai and self.cop_sees(car, x, y, CAR_SIGHT)
                       for car in self.police_cars if car in game.scene.vehicles)
        return False

    # ── Crimes ────────────────────────────────────────────────────────────────

    def commit(self, crime, x, y):
        """Something illegal (a name from data/police.py CRIMES) happened at x, y. Who saw it?"""
        rule = CRIMES[crime]
        now = self.game.time
        if self.stars and now - self.recent.get(crime, -99) < REPEAT_TIME:
            if self.cops_see(x, y):
                self.last_seen = (x, y)       # still the same fight: no new stars
            return
        if self.cops_see(x, y):
            if self.stars == 0:
                self.game.say("THE POLICE SAW THAT!")
            self.recent[crime] = now
            self.add(rule["stars"], (x, y))
            return
        if not rule["witnesses"]:
            return
        people = [n for n in self.game.scene.npcs
                  if n.kind in ("civ", "keeper") and n.alive and not n.leader and n.call_timer <= 0
                  and math.hypot(n.x - x, n.y - y) < WITNESS_RANGE]
        if people:
            witness = min(people, key=lambda n: math.hypot(n.x - x, n.y - y))
            witness.start_call(rule["stars"])

    def report(self, stars, caller):
        """A witness finished phoning the police: they say where you are."""
        player = self.game.player
        if player.alive:
            self.game.say("SOMEONE CALLED THE POLICE!")
            target = player.in_car or player
            self.add(max(1, stars), (target.x, target.y))

    def add(self, stars, where=None):
        self.stars = min(WANTED_MAX, self.stars + stars)
        self.decay = 0.0
        self.spawn_timer = 0.0
        if where is None:
            target = self.game.player.in_car or self.game.player
            where = (target.x, target.y)
        self.last_seen = where

    def raise_to(self, stars):
        if self.stars < stars:
            self.add(stars - self.stars)

    def chase_point(self):
        """Where the police drive to: you if they see you, else where you were seen."""
        if self.seen or self.last_seen is None:
            return self.game.player_point()
        return self.last_seen

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt):
        game = self.game
        player = game.player
        if self.stars == 0:
            self.bust, self.seen = 0.0, False
            return
        target = player.in_car or player
        self.seen = self.cops_see(target.x, target.y)
        if self.seen:
            self.last_seen = (target.x, target.y)
            self.decay = 0.0
        else:
            self.decay += dt
            if self.decay >= LOSE_STAR_TIME:
                self.stars -= 1
                self.decay = 0.0
                if self.stars == 0:
                    game.say("THE POLICE LOST YOU")
                    self.clear()
                    return
                game.say("THEY'RE LOSING YOU...")

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_timer = 3.5
            self._call_more_cops()
        self._update_police_cars()
        self._update_arrest(dt)

    def foot_cops_wanted(self):
        """One cop per star, at most FOOT_COPS (a riot, 4 or 5 stars, brings a few more)."""
        return min(self.stars, FOOT_COPS + max(0, self.stars - 3))

    def _call_more_cops(self):
        game = self.game
        scene = game.scene
        if not scene.is_city:                 # inside, they come through the door
            cops = sum(1 for n in scene.npcs if n.is_cop and n.alive and not n.patrol)
            cops += sum(1 for f in game.followers if f["npc"].is_cop)
            if cops < self.foot_cops_wanted():
                cop = Cop(scene.exit_tile, game.rng)
                game.followers.append({"npc": cop, "time": game.rng.uniform(3, 6)})
            return
        self.police_cars = [c for c in self.police_cars if c in scene.vehicles and c.ai]
        if game.player.in_car:
            # You drive: they come in cars
            wanted = min(MAX_CARS, self.stars * CARS_PER_STAR)
            if len(self.police_cars) < wanted:
                x, y = self.chase_point()
                car = spawn_car(scene, game.rng, (x, y), 300, 560, scene.vehicles,
                                kind="police", chase=self.chase_point)
                if car:
                    scene.vehicles.append(car)
                    self.police_cars.append(car)
        else:
            # You walk: they come on foot (from where you were last seen)
            cops = sum(1 for n in scene.npcs if n.is_cop and n.alive and not n.patrol)
            if cops < self.foot_cops_wanted():
                spot = self._cop_spot()
                if spot:
                    scene.npcs.append(Cop(spot, game.rng))

    def _cop_spot(self):
        """A tile close to where you were seen, but outside the screen."""
        game = self.game
        goal_x, goal_y = game.camera_goal()
        screen = pygame.Rect(int(goal_x), int(goal_y), RENDER_WIDTH, RENDER_HEIGHT)
        screen.inflate_ip(TILE_SIZE * 2, TILE_SIZE * 3)
        T = TILE_SIZE
        point = self.last_seen or game.player_point()
        here = (int(point[0] // T), int(point[1] // T))
        spots = [(x, y) for (x, y), steps in game.scene.distances_to(*here, max_steps=COP_SPAWN_MAX_STEPS).items()
                 if steps > 8 and not screen.colliderect((x * T, y * T, T, T))]
        return game.rng.choice(spots) if spots else None

    def _pursuit_target(self):
        player = self.game.player
        if player.in_car:
            return player.in_car.x, player.in_car.y, player.in_car.speed()
        x, y = self.chase_point()
        return x, y, None

    def _back_to_road(self, car):
        """A police car that gave up: it parks and disappears later."""
        if isinstance(car.ai, PursuitAI) or not self.stars:
            car.ai = None
            car.temporary = True
            car.vx *= 0.5
            car.vy *= 0.5

    def _update_police_cars(self):
        """Police cars ram you when they're close, and drop cops when you're on foot."""
        game = self.game
        player = game.player
        for car in list(self.police_cars):
            if car.ai is None:
                continue
            close = math.hypot(car.x - player.x, car.y - player.y) < CAR_PURSUIT_RANGE
            if not isinstance(car.ai, PursuitAI) and close and self.seen:
                car.ai = PursuitAI(game.scene, car, self._pursuit_target, CAR_PURSUIT_SPEED)
            if isinstance(car.ai, PursuitAI) and car.ai.lost:
                self._back_to_road(car)
                self.police_cars.remove(car)
                continue
            if car.ai.arrived:
                self._cops_jump_out(car)

    def _cops_jump_out(self, car):
        game = self.game
        car.ai = None
        car.vx = car.vy = 0.0
        car.driver = None
        if car in self.police_cars:
            self.police_cars.remove(car)
        for side in (1, -1):
            x, y = car.door_spot(side)
            tile = (int(x // TILE_SIZE), int(y // TILE_SIZE))
            if not game.scene.is_solid(*tile):
                cop = Cop(tile, game.rng)
                cop.x, cop.y = x, y
                game.scene.npcs.append(cop)

    def _update_arrest(self, dt):
        game = self.game
        player = game.player
        target = player.in_car or player
        close = any(n.is_cop and n.alive and not n.enemy and n.distance_to(target) < ATTACK_DISTANCE + 4 + (10 if player.in_car else 0)
                    for n in game.scene.npcs)
        can_hold = not player.in_car or player.in_car.speed() < 20
        if self.stars <= BUST_MAX_STARS and close and can_hold and not player.attack and player.dodge_timer <= 0:
            self.bust += dt
            if self.bust >= BUST_TIME:
                self.bust = 0.0
                game.busted()
        else:
            self.bust = max(0.0, self.bust - dt * 0.7)
