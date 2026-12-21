"""
npc.py
------
Everybody in the city who isn't you or a cop.

kind
    "civ"     normal people. They walk to real places (a shop, an office,
              home, the park), cross roads at zebra crossings when the light
              lets them, go inside buildings, and phone the police when they
              see you commit a crime.
    "ultra"   fans of a club, with its scarf. They hang around in their own
              zone, walk to the stadium on matchdays, attack anyone who shows
              the colors of another club, and fight hostile ultras on sight
              (who is hostile: factions.py).
    "keeper"  shopkeepers and bartenders: they stay behind their counter.
    "capo"    the boss of an ultras group, in its pub.

Anybody can become part of your crew ("leader" is then the player): crew
members follow you and fight whoever fights you.

NPCs walk from the middle of one tile to the middle of the next one.
That keeps them from scraping along walls.
"""

import math

from actor import Actor
import combat
import factions
from data.clubs import CLUBS
from data.factions import CHECK_EVERY
from data.life import CHAT, REPLIES, CHAT_RATE, CHAT_DISTANCE
from data.weapons import NPC_PUNCH, NPC_HEAVY, NPC_HEAVY_CHANCE
from pixelfont import draw_text
from settings import (
    TILE_SIZE, FPS, NPC_MAX_HP, NPC_SPEED, NPC_FLEE_SPEED, NPC_CHASE_SPEED,
    NPC_BRAVE_CHANCE, ULTRA_BRAVE_CHANCE, CHASE_WANTED,
    ATTACK_DISTANCE, CALL_TIME, INK, CREAM, GOLD, RED, BLUE,
)
from world import tile_center

TIMERS = ("bubble_timer", "block_timer", "ask_timer", "repath_timer", "flee_timer",
          "hostile_checked")


class NPC(Actor):
    is_cop = False

    def __init__(self, tile, char_id, rng, kind="civ", club=None, stays=False):
        super().__init__(*tile_center(tile), char_id)
        self.rng = rng
        self.kind = kind
        self.club = club
        self.stays = stays or kind in ("keeper", "capo")
        chance = ULTRA_BRAVE_CHANCE if kind == "ultra" else NPC_BRAVE_CHANCE
        self.brave = rng.random() < chance
        self.hp = self.max_hp = NPC_MAX_HP
        if kind in ("ultra", "capo") and club:
            self.scarf = CLUBS[club]["colors"]
        self.move_set = dict(NPC_PUNCH)
        self.path = []              # tiles still to walk
        self.goal = None            # {"door": bool, "stay": seconds}
        self.wait = rng.uniform(0.3, 3.0)
        self.flee_timer = 0.0
        self.flee_from = (0.0, 0.0)
        self.heading = (0, 0)
        self.call_timer = 0.0       # > 0 while phoning the police
        self.report = 0             # stars the phone call will give
        self.enemy = None           # who we fight
        self.heavy_set = dict(NPC_HEAVY)
        self.leader = None          # the player, if we're in the crew
        self.gone = False           # walked into a building
        self.bubble, self.bubble_timer = None, 0.0
        self.reply = None               # (seconds, words): answering someone who talked to us
        self.stuck_timer, self.repath_timer = 0.0, 0.0
        self.block_timer = 0.0
        self.ask_timer = 0.0        # dealing: time before you can ask again
        self.hostile_checked = 0.0
        self.clash = False          # part of a planned fight between groups
        self.raid = False           # part of a rival firm raiding your zone
        self.home = None            # ultras: the middle of their zone

    # ── Things that happen to us ──────────────────────────────────────────────

    def take_damage(self, amount):
        self.hp -= amount
        self.hit_flash_timer = 0.12
        self.call_timer = 0.0                    # no time for the phone now
        if self.hp <= 0:
            self.alive = False

    def say(self, text, time=1.5):
        self.bubble, self.bubble_timer = text, time

    def scare(self, x, y):
        """Something violent happened nearby."""
        if self.leader or self.enemy or self.stays or self.call_timer > 0:
            return
        if self.kind == "civ" or not self.brave:
            self.flee_timer = max(self.flee_timer, self.rng.uniform(2.5, 5.0))
            self.flee_from = (x, y)
            self.path, self.goal = [], None

    def start_call(self, stars):
        """We saw a crime: phone the police."""
        if self.call_timer <= 0 and not self.leader and not self.enemy:
            self.call_timer = CALL_TIME
            self.report = stars
            self.flee_timer = 0.0
            self.say("PHONE", CALL_TIME)

    def fight(self, enemy):
        if enemy is not self and enemy is not self.leader:
            self.enemy = enemy
            self.flee_timer = 0.0
            self.call_timer = 0.0

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt, game):
        scene, player = game.scene, game.player
        for name in TIMERS:
            value = getattr(self, name)
            if value > 0:
                setattr(self, name, max(0.0, value - dt))
        self.blocking = self.block_timer > 0

        old = self.enemy
        if old and (not old.alive or self.distance_to(old) > 240 or getattr(old, "in_car", None)
                    or (old is not player and old not in scene.npcs)):
            self.enemy = None
            # Their man went down: in a group fight, take the next one
            self.enemy = factions.next_target(self, old, game)
        if self.enemy:
            self._fight(dt)
        elif self.leader:
            self._follow_leader(dt, game)
        elif self.call_timer > 0:
            self.steer(0, 0, dt)
            self.call_timer -= dt
            if self.call_timer <= 0:
                game.crime.report(self.report, self)
                self.flee_timer = 4.0
                self.flee_from = (player.x, player.y)
        elif self.flee_timer > 0:
            self._flee(dt, scene)
        else:
            self._look_for_trouble(game)
            if not self.enemy:
                self._routine(dt, game)
        self.move(dt, scene)

    def _look_for_trouble(self, game):
        """Ultras fight hostile colors (you, or other ultras). Brave civilians
        attack wanted criminals."""
        if self.hostile_checked > 0:
            return
        self.hostile_checked = CHECK_EVERY * self.rng.uniform(0.8, 1.2)
        if self.kind in ("ultra", "capo"):
            factions.look_for_trouble(self, game)
            return
        player = game.player
        if self.kind == "civ" and self.brave and game.crime.stars >= CHASE_WANTED and player.alive \
                and not player.in_car and self.distance_to(player) < 70:
            self.fight(player)

    # ── What we do on a normal day ────────────────────────────────────────────

    def _routine(self, dt, game):
        if self.stays:
            self.steer(0, 0, dt)
            return
        scene = game.scene
        if not scene.is_city:
            self._wander_room(dt, scene)
            return
        if self.path:
            self._walk_path(dt, game)
            return
        if self.wait > 0:
            self.wait -= dt
            self.steer(0, 0, dt)
            if not self._chat(dt, game) and self.rng.random() < 0.4 * dt:     # look around
                self.facing = self.rng.choice(("down", "left", "right", "up"))
            return
        if self.goal is not None:                        # we arrived
            if self.goal["door"]:
                self.gone = True
                return
            self.wait = self.goal["stay"]
            self.goal = None
            return
        goal_tile, door, stay = game.population.pick_goal(self)
        path = scene.find_path(self.tile(), goal_tile)
        if path is None:
            self.wait = self.rng.uniform(1, 3)
        else:
            self.path = path
            self.goal = {"door": door, "stay": stay}

    def _chat(self, dt, game):
        """Standing around: answer, or say something to someone close by.
        Returns True if we are talking."""
        if self.reply:
            seconds, words = self.reply
            seconds -= dt
            self.reply = (seconds, words) if seconds > 0 else None
            if seconds <= 0:
                self.say(words, 1.6)
            return True
        if self.bubble_timer > 0 or self.kind not in ("civ", "ultra") or self.rng.random() > CHAT_RATE * dt:
            return False
        friend = None
        for other in game.scene.npcs:
            if other is not self and other.alive and other.wait > 1.5 and other.kind == self.kind \
                    and not other.enemy and not other.path and other.bubble_timer <= 0 \
                    and abs(other.x - self.x) < CHAT_DISTANCE and abs(other.y - self.y) < CHAT_DISTANCE:
                friend = other
                break
        if friend is None:
            return False
        minute = game.clock.minute
        if self.kind == "ultra":
            topic = "ultra"
        elif game.match_here() and 10 * 60 <= minute < 18 * 60:
            topic = "matchday"
        elif minute >= 22 * 60 or minute < 4 * 60:
            topic = "night"
        else:
            topic = "civ"
        short = CLUBS[self.club]["short"] if self.club else ""
        self.say(self.rng.choice(CHAT[topic]).format(short=short), 1.8)
        self.face(friend.x - self.x, friend.y - self.y)
        friend.face(self.x - friend.x, self.y - friend.y)
        friend.reply = (1.7, self.rng.choice(REPLIES))
        self.wait = max(self.wait, 3.5)
        friend.wait = max(friend.wait, 3.5)
        return True

    def _walk_path(self, dt, game):
        scene = game.scene
        here, nxt = self.tile(), self.path[0]
        # Wait at the curb until the light lets us cross
        if nxt in scene.crosswalks and here not in scene.crosswalks:
            axis = scene.crosswalks[nxt]
            cx, cy = tile_center(nxt)
            car_near = any(abs(car.x - cx) < 40 and abs(car.y - cy) < 40 and car.speed() > 25
                           for car in scene.vehicles)
            if not game.lights.walk_ok(axis) or car_near:
                self.steer(0, 0, dt)
                self.face(cx - self.x, cy - self.y)
                return
        speed = NPC_SPEED * (1.3 if here in scene.crosswalks else 1)
        if self.walk_toward(*tile_center(nxt), speed, dt):
            self.path.pop(0)
            self.stuck_timer = 0.0
        elif math.hypot(self.vx, self.vy) < 6:
            self.stuck_timer += dt
            if self.stuck_timer > 1.5:                   # blocked: think again
                self.path, self.goal = [], None
                self.wait, self.stuck_timer = self.rng.uniform(0.3, 1.0), 0.0

    def _wander_room(self, dt, room):
        """Inside: stand around, sometimes take a few steps."""
        if self.wait > 0:
            self.wait -= dt
            self.steer(0, 0, dt)
            return
        if not self.path:
            options = room.neighbours(self.tile())
            if options:
                self.path = [self.rng.choice(options)]
        if self.path and self.walk_toward(*tile_center(self.path[0]), NPC_SPEED * 0.7, dt):
            self.path = []
            self.wait = self.rng.uniform(1, 4)

    # ── Fighting and running ──────────────────────────────────────────────────

    def _fight(self, dt):
        enemy = self.enemy
        distance = self.distance_to(enemy)
        # Brave fighters sometimes block a swing that's coming
        if enemy.attack and distance < 26 and self.block_timer <= 0 and self.brave:
            if self.rng.random() < (0.3 if self.kind in ("ultra", "cop") else 0.12):
                self.block_timer = 0.45
                self.face(enemy.x - self.x, enemy.y - self.y)
            else:
                self.block_timer = 0.01               # don't roll the dice every frame
        if distance > ATTACK_DISTANCE:
            self.walk_toward(enemy.x, enemy.y, NPC_CHASE_SPEED, dt)
        else:
            self.steer(0, 0, dt)
            self.face(enemy.x - self.x, enemy.y - self.y)
            if not self.blocking and self.attack_cooldown <= 0 and self.stun_timer <= 0:
                heavy = self.kind in ("ultra", "capo", "cop") and self.rng.random() < NPC_HEAVY_CHANCE
                move = self.heavy_set if heavy else self.move_set
                if not heavy:
                    move["cooldown"] = self.rng.uniform(0.7, 1.15)
                combat.start_move(self, move)

    def _follow_leader(self, dt, game):
        leader = self.leader
        distance = self.distance_to(leader)
        scene = game.scene
        if distance > 30:
            if scene.is_city and distance > 48:
                if not self.path or self.repath_timer <= 0:
                    self.path = scene.find_path(self.tile(), leader.tile(), limit=1500) or []
                    self.repath_timer = 1.0
                if self.path:
                    if self.walk_toward(*tile_center(self.path[0]), 1.6, dt):
                        self.path.pop(0)
                    return
            self.walk_toward(leader.x, leader.y, 1.6 if distance > 60 else 1.1, dt)
        else:
            self.path = []
            self.steer(0, 0, dt)

    def _flee(self, dt, scene):
        """Run to whichever tile next to us is the farthest from the danger."""
        here = self.tile()
        fx, fy = self.flee_from[0] / TILE_SIZE, self.flee_from[1] / TILE_SIZE

        def how_good(tile):
            same_way = (tile[0] - here[0], tile[1] - here[1]) == self.heading
            return math.hypot(tile[0] - fx, tile[1] - fy) + (0.3 if same_way else 0)

        options = scene.neighbours(here)
        if options:
            best = max(options, key=how_good)
            self.heading = (best[0] - here[0], best[1] - here[1])
            self.walk_toward(*tile_center(best), NPC_FLEE_SPEED, dt)
        else:
            self.steer(0, 0, dt)
        if self.flee_timer <= dt:
            self.path, self.goal = [], None

    # ── Building blocks, also used by cop.py ──────────────────────────────────

    def walk_toward(self, x, y, speed, dt):
        """Walk straight to a point. Returns True when we're there."""
        dx, dy = x - self.x, y - self.y
        distance = math.hypot(dx, dy)
        if distance < 2.5:
            self.steer(0, 0, dt)
            return True
        pace = speed * FPS * min(1, distance / 4 + 0.3)    # slow down at the end
        if self.stun_timer > 0:
            pace *= 0.3
        self.steer(dx / distance * pace, dy / distance * pace, dt)
        self.face(dx, dy)
        return False

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw(self, surface, camera_x, camera_y):
        super().draw(surface, camera_x, camera_y)
        sx, sy = round(self.x - camera_x), round(self.y - camera_y)
        skin = self.frames[("down", 0)].get_at((7, 6))[:3]
        self.draw_fist(surface, sx, sy, skin)
        if self.blocking:
            surface.fill(skin, (sx - 3, sy - 14, 2, 2))
            surface.fill(skin, (sx + 2, sy - 14, 2, 2))
        if combat.winding_up(self):                       # a big swing is coming!
            draw_text(surface, "!", sx, sy - 34 - int(self.attack_timer * 8) % 2, RED,
                      align="center", shadow=INK)
            return
        if self.leader:                                   # a crew member
            surface.fill(INK, (sx - 2, sy - 28, 5, 4))
            surface.fill(GOLD, (sx - 1, sy - 27, 3, 2))
        if self.bubble_timer > 0 and self.bubble:
            color = {"PHONE": BLUE, "OI!": RED, "$": GOLD}.get(self.bubble, CREAM)
            draw_text(surface, self.bubble, sx, sy - 34, color, align="center", shadow=INK)
