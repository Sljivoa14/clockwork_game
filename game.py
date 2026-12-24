"""
game.py
-------
One story, from leaving your apartment until you go back to the menu.

    while playing:
        1. handle the keys
        2. update everything (clock, people, cars, fights, matches)
        3. draw everything

The "scene" is the place you are in right now: the city (world.py), a room
(interior.py) or the stadium (stadium.py). Only that place moves; rooms
wait for you. When you travel, a new city is built and the old one is
forgotten (it is the same again when you come back: every city is made
from its own seed).

What happens where:
    population.py  people and traffic around you
    crime.py       stars, witnesses and the police
    combat.py      light and heavy attacks, combos, blocking, parrying, dodging
    factions.py    who fights whom (NPCs fight each other too)
    citymap.py     the city map with the fan zones (M)
    league.py      the clock, the matches and the table
    story.py       the missions
"""

import math
import random

import pygame

import combat
import factions
import sound
import ui
from characters import get_playable
from citymap import map_screen
from crime import Crime
from data.clubs import CLUBS, the_group
from data.countries import COUNTRIES, CITIES, TRAVEL_MODES, travel_options, travel_price, country_of
from data.economy import (
    ITEMS, ITEM_ORDER, PRODUCTS, PRODUCT_ORDER, DEALING, FOOD, JOBS, WORK_HOURS, STREAK_BONUS, STREAK_MAX,
    TIFO_HOURS, HOSPITAL_PRICE, HOSPITAL_BILL, HOTEL_PRICE, FINE_PER_STAR, TICKET_PRICE,
    REPAIR_PRICE, CAR_PRICES, REP,
)
from data.missions import FAIL_REASONS
from data.stadium import NO_FIGHTING, STEWARD_FINE_CHANCE
from data.territory import MEETUPS
from data.weapons import WEAPONS, WEAPON_ORDER
from effects import Effects
from interior import Interior
from league import Clock, League, fixtures
from lighting import Lighting, is_night
from menu import QuitGame, pause_menu, message_box, choice_menu
from minigames import work_shift
from npc import NPC
from options import DAMAGE_MULTIPLIER
from phone import phone_screen
from pixelfont import draw_text
from player import Player
from population import Population
from savegame import write_save
from settings import (
    FPS, TILE_SIZE, RENDER_WIDTH, RENDER_HEIGHT, CAMERA_SMOOTHNESS, CAR_LOOK_AHEAD,
    PANIC_RANGE, COP_LEAVE_DISTANCE, COP_FOLLOW_STEPS, COP_SPEED, RIOT_STARS,
    CAR_HIT_DAMAGE, CAR_ENTER_REACH, STADIUM_OPENS, STADIUM_CLOSES, KICKOFF, MATCH_LENGTH,
    CHANT_COOLDOWN, INK, CREAM, GOLD, GREEN, RED, BLUE, ORANGE, MUTED,
)
from sprites import load_image
from stadium import Stadium
from story import Story
from traffic import Lights
from vehicle import Vehicle, push_apart
from world import City, BUILDING_STYLES, tile_center

T = TILE_SIZE
MESSAGE_TIME = 3.0
FADE_TIME = 0.22            # seconds to fade to black at a door
PERSONAL_SPACE = 10         # pixels people keep between each other
CAR_SEATS = 3               # friends that fit in a car with you
CYAN = (110, 230, 230)      # the waypoint you set on the map
SOUND_RANGE = 260           # pixels: fights farther away than this are silent
TARGET_NAMES = {"fanshop": "FAN SHOP", "pub": "PUB", "work": "YOUR JOB", "supplier": "ROOMS",
                "gearshop": "GEAR SHOP", "stadium": "STADIUM", "station": "STATION",
                "rival": "THEIR STREETS"}


class Game:
    def __init__(self, display, options, save):
        self.display = display
        self.options = options
        self.save = save
        self.rng = random.Random()
        self.club = save["club"]
        self.character = get_playable(save["character"])

        self.clock = Clock(save["day"], save["minute"])
        self.league = League(save)
        self.league.update(self.clock)           # finish matches of days already gone
        self.story = Story(save)
        self.effects = Effects()
        self.lights = Lights()
        self.lighting = Lighting()
        self.crime = Crime(self)
        self.population = Population(self)

        self.player = Player(0, 0, self.character, save)
        self.player.club_colors = CLUBS[self.club]["colors"]
        self.crew = []                  # friends who follow you
        self.followers = []             # cops on their way through a door
        self.message, self.message_timer = "", 0.0
        self.banner = None              # big "MISSION PASSED / FAILED" text: [text, sub, color, seconds]
        self.street_fight_ready = 0.0   # no street fight between NPCs before this time (factions.py)
        self.popups = []                # messages that stop the game, shown after drawing
        self.darkness = 1.0             # 1 = black screen, 0 = clear
        self.after_fade = None          # what to do once the screen is black
        self.hurt = 0.0                 # red glow when you get hit
        self.death_timer = 0.0
        self.time = 0.0
        self.scene_time = 0.0           # seconds since you came into this place
        self.chant_timer = 0.0
        self.weapon_check = 0.0
        self.attended = None            # the day you were in the stadium during your match
        self.quit_to_menu = False
        self.cam_x = self.cam_y = 0.0
        self.cam_hold = [0, 0]                # see draw()
        self.view_x = self.view_y = 0        # the camera of the last drawn frame (for the mouse)
        self.hitstop = 0.0              # > 0: the world freezes for a moment (a heavy hit)
        self.waypoint = None            # (x, y, label) set on the map
        self.no_fight_said = 0.0

        sound.enabled = options["sound"]
        sound.prepare()                 # make the sounds now, not in the middle of a fight
        self.load_city(save["city"], arrive="home")
        if save["mission"] == 0 and save["progress"] == 0:
            self.show_mission()

    # ── Places ────────────────────────────────────────────────────────────────

    def load_city(self, city_id, arrive="station"):
        """Build a city and put the player in it (at home, or at the station)."""
        save = self.save
        self.city = City(city_id, home=(save["character"], self.club), tags=save["tags"].get(city_id, {}))
        self.save["city"] = city_id
        self.city.zone_picture()        # paint the fan zones now (for the minimap and the map)
        self.rooms = {}                 # building number -> Interior
        self.stadium = None
        self.building = None            # the building we're inside of
        self.building_front = None      # the door we came out of last
        self.effects.clear()
        self.crime.clear()
        self.followers = []
        self.population.clash = None
        self.player.in_car = None
        self.scene = self.city
        self.cam_x, self.cam_y = 0, 0

        home = self.home_building()
        self.job_building()
        if home and save["car"] and self.city.home_car_spot:
            x, y, angle = self.city.home_car_spot
            car = Vehicle(save["car"]["kind"], x, y, angle, save["car"]["color"])
            car.owner = "player"
            car.hp = save["car"].get("hp", car.hp)
            self.city.vehicles.append(car)

        if arrive == "home" and home:
            self.enter_room(home)
        else:
            station = self.city.building_of("station")
            self.place_player(tile_center(station["front"]), "down")
        self.population.fill(self.city)
        for friend in self.crew:                 # friends travel with you
            friend.x, friend.y = self.player.x + self.rng.uniform(-8, 8), self.player.y + 6
            self.scene.npcs.append(friend)
        self.cam_x, self.cam_y = self.camera_goal()

    def job_building(self):
        """Where you work (only in your home city), or None."""
        if self.city.city_id != self.save["home_city"]:
            return None
        building = self.city.job_building(self.character["job"])
        if building:
            building["job"] = True
        return building

    def home_building(self):
        """Your apartment, if you are in your home city."""
        for building in self.city.buildings:
            if building["style"] == "home":
                building["fan_of"] = self.club
                return building
        return None

    def place_player(self, point, facing):
        player = self.player
        player.x, player.y = point
        player.facing = facing
        player.vx = player.vy = player.push_x = player.push_y = 0

    def enter_room(self, building):
        """Go into a building (no fade: change_scene does the fading)."""
        if building["style"] == "stadium":
            match = self.league.is_live(self.clock) or self.match_here()
            self.stadium = Stadium(building, match, self.club)
            room = self.stadium
        else:
            number = building["number"]
            if number not in self.rooms:
                self.rooms[number] = Interior(building)
            room = self.rooms[number]
        self.move_crew(room, tile_center(room.exit_tile))
        self.scene, self.building = room, building
        self.place_player(tile_center(room.exit_tile), "up")
        self.player.y -= 2
        self.scene_time = 0.0
        self.say(room.name)
        self.cam_x, self.cam_y = self.camera_goal()

    def leave_room(self):
        self.building_front = self.building["front"]
        point = tile_center(self.building_front)
        self.move_crew(self.city, point)
        self.scene, self.building, self.stadium = self.city, None, None
        self.place_player(point, "down")
        self.player.y += 3
        self.scene_time = 0.0
        self.cam_x, self.cam_y = self.camera_goal()
        if self.home_building() and self.building_front == self.home_building()["front"]:
            self.story_event("left_home")

    def change_scene(self, building):
        """Fade out, change the place, fade in. building=None means outside."""
        def action():
            self.take_cops_along()
            self.effects.clear()
            if building is None:
                self.leave_room()
            else:
                self.enter_room(building)
        self.after_fade = action

    def move_crew(self, room, point):
        """Your friends come with you through doors."""
        for friend in self.crew:
            if friend in self.scene.npcs:
                self.scene.npcs.remove(friend)
            friend.x, friend.y = point[0] + self.rng.uniform(-6, 6), point[1]
            friend.path, friend.enemy = [], None
            room.npcs.append(friend)

    def take_cops_along(self):
        """Cops near you follow, and arrive after the time they need to walk."""
        for follower in self.followers:
            follower["time"] += 0.8
        if self.crime.stars == 0:
            self.followers = []
            return
        distances = self.scene.distances_to(*self.player.tile(), max_steps=COP_FOLLOW_STEPS + 2)
        for npc in list(self.scene.npcs):
            steps = distances.get(npc.tile(), 999)
            if npc.is_cop and npc.alive and not npc.patrol and steps <= COP_FOLLOW_STEPS:
                self.scene.npcs.remove(npc)
                walk_time = steps * T / (COP_SPEED * FPS)
                self.followers.append({"npc": npc, "time": walk_time + 0.8})

    def update_followers(self, dt):
        """Cops that saw you go through a door come after you."""
        for follower in self.followers:
            follower["time"] -= dt
            if follower["time"] <= 0:
                door = self.scene.exit_tile or self.building_front
                if door is None:
                    continue
                cop = follower["npc"]
                cop.x, cop.y = tile_center(door)
                cop.path = []
                self.scene.npcs.append(cop)
        self.followers = [f for f in self.followers if f["time"] > 0]

    # ── Things other files ask the game ───────────────────────────────────────

    def player_point(self):
        car = self.player.in_car
        return (car.x, car.y) if car else (self.player.x, self.player.y)

    def camera_limits(self):
        """The smallest and biggest camera x and y that stay on the map."""
        def limits(view, size):
            if size < view:                      # small room: center the room
                return (size - view) / 2, (size - view) / 2
            return 0, size - view
        return limits(RENDER_WIDTH, self.scene.pixel_width()), limits(RENDER_HEIGHT, self.scene.pixel_height())

    def camera_goal(self):
        """The camera position that centers the player, but stays on the map."""
        x, y = self.player_point()
        car = self.player.in_car
        if car:
            # Look ahead where you're driving, so you see what is coming
            x += max(-CAR_LOOK_AHEAD, min(CAR_LOOK_AHEAD, car.vx * 0.4))
            y += max(-CAR_LOOK_AHEAD * 0.7, min(CAR_LOOK_AHEAD * 0.7, car.vy * 0.4))
        (x_lo, x_hi), (y_lo, y_hi) = self.camera_limits()
        return (max(x_lo, min(x - RENDER_WIDTH / 2, x_hi)),
                max(y_lo, min(y - 8 - RENDER_HEIGHT / 2, y_hi)))

    def say(self, message):
        self.message, self.message_timer = message, MESSAGE_TIME

    def price(self, base):
        """A price from data/economy.py in the country you are in now."""
        level = COUNTRIES[country_of(self.city.city_id)]["price_level"]
        return max(1, round(base * level))

    def matches_today(self):
        return fixtures(self.save["country"], self.club, self.clock.day)

    def match_here(self):
        """Today's match in the city you are in, or None."""
        for match in self.matches_today():
            if match["city"] == self.city.city_id:
                return match
        return None

    def my_match_here(self):
        match = self.match_here()
        if match and self.club in (match["home"], match["away"]):
            return match
        return None

    def friends_nearby(self, npc):
        """How many fans of the same club stand close to this one."""
        return sum(1 for other in self.scene.npcs if other is not npc and other.alive
                   and other.club == npc.club and other.kind == "ultra" and npc.distance_to(other) < 80)

    def rivals_spotted_you(self, npc):
        """One rival saw your scarf: his friends join him, and yours join you."""
        factions.call_backup(self, npc.club, npc.x, npc.y)
        self.crew_join_fight(npc)

    def my_side(self):
        """You and your crew members that are here (the people rivals can go for)."""
        side = [f for f in self.crew if f.alive and f in self.scene.npcs]
        if self.player.alive and not self.player.in_car:
            side.insert(0, self.player)
        return side

    def pick_target(self, npc):
        """
        Who an enemy goes for: the closest person of the other side (you, your
        crew, or the fans of your club), but people who are already being
        attacked count as farther away. So a firm spreads out over everybody.
        """
        return factions.choose_target(npc, self, 400)

    def hostiles(self):
        """Everybody who is fighting you or your crew."""
        side = {id(p) for p in self.my_side()}
        return [n for n in self.scene.npcs if n.alive and n.enemy is not None and id(n.enemy) in side]

    def crew_join_fight(self, enemy):
        """Your friends each take on one of the people fighting you, and the
        fans of your club close by come to help too."""
        if self.no_fighting():
            return
        factions.call_backup(self, self.club, self.player.x, self.player.y)
        enemies = self.hostiles() or [enemy]
        for friend in self.crew:
            if friend.alive and not friend.enemy and friend in self.scene.npcs:
                taken = {id(f.enemy) for f in self.crew if f.enemy}
                free = [e for e in enemies if id(e) not in taken] or enemies
                friend.fight(min(free, key=friend.distance_to))

    def raid_won(self):
        self.gain_rep(REP["raid_win"])
        self.save["respect"][self.club] += 10
        self.say("YOU DEFENDED YOUR STREETS!")

    def clash_won(self):
        rival = self.population.clash["rival"] if self.population.clash else None
        self.save["stats"]["clashes"] += 1
        self.gain_rep(REP["clash_win"])
        if rival:
            self.save["respect"][rival] = max(0, self.save["respect"][rival] - 30)
        self.say("YOU WON THE CLASH!")
        self.story_event("clash_win")

    # ── The main loop ─────────────────────────────────────────────────────────

    def run(self):
        """Plays until you go back to the menu. Returns "menu"."""
        while not self.quit_to_menu:
            # Cap dt so a lag spike can't make everything jump
            dt = self.display.frame()
            self.time += dt
            self.handle_events()
            if self.quit_to_menu:
                break
            if self.after_fade:
                self.update_fade(dt)
            elif self.hitstop > 0:
                self.hitstop -= dt                   # a big hit: the world stands still for a moment
            else:
                self.darkness = max(0, self.darkness - dt / FADE_TIME)
                self.update(dt)
            self.draw()
            self.display.show()
            while self.popups:
                title, text, color = self.popups.pop(0)
                message_box(self.display, title, text, color=color)
        self.write_back()
        return "menu"

    def handle_events(self):
        player = self.player
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.write_back()
                raise QuitGame
            if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                self.mouse_click(event)
                continue
            if event.type != pygame.KEYDOWN:
                continue
            key = event.key
            if key == pygame.K_ESCAPE:
                choice = pause_menu(self.display, self.options)
                if choice == "phone":
                    phone_screen(self.display, self)
                elif choice == "menu":
                    self.quit_to_menu = True
                self.display.clock.tick()        # forget the time spent in the menu
                return
            if key == pygame.K_TAB:
                phone_screen(self.display, self)
                self.display.clock.tick()
                return
            if key == pygame.K_m:
                self.open_map()
                return
            if self.after_fade or not player.alive:
                continue
            if key == pygame.K_e:
                action = self.nearby()
                if action:
                    action[1]()
            elif player.in_car:
                continue
            elif key == pygame.K_SPACE:
                self.attack("light")
            elif key == pygame.K_f:
                self.attack("heavy")
            elif key == pygame.K_c:
                player.try_dodge(pygame.key.get_pressed())
            elif pygame.K_1 <= key <= pygame.K_6:
                player.switch_weapon(key - pygame.K_0)
            elif key == pygame.K_x:
                if player.has("scarf"):
                    player.show_colors = not player.show_colors
                    self.say("SCARF ON" if player.show_colors else "SCARF HIDDEN")
                else:
                    self.say("YOU HAVE NO SCARF. BUY ONE AT THE FAN SHOP")
            elif key == pygame.K_t:
                self.use_tifo()
            elif key == pygame.K_g:
                self.use_pyro("flare")
            elif key == pygame.K_h:
                self.use_pyro("smoke")

    def mouse_click(self, event):
        """Click the minimap: the city map. Left click: light attack. Right
        click: heavy attack. You turn toward the mouse pointer first."""
        player = self.player
        mx, my = self.display.mouse_pos(event.pos)
        if event.button == 1 and self.scene.is_city and ui.MINIMAP.collidepoint(mx, my):
            self.open_map()
            return
        if self.after_fade or not player.alive or player.in_car:
            return
        if self.no_fighting(say=True):
            return
        player.face(mx + self.view_x - player.x, my + self.view_y - (player.y - 10))
        self.attack("light" if event.button == 1 else "heavy")

    def attack(self, kind):
        """SPACE / F (or the mouse): a light or a heavy attack."""
        if self.no_fighting(say=True):
            return
        started = self.player.try_attack() if kind == "light" else self.player.try_heavy()
        if started:
            sound.play("swing", 0.7 if kind == "light" else 1.0)

    def no_fighting(self, say=False):
        """Inside the stadium nobody fights (data/stadium.py)."""
        banned = NO_FIGHTING and self.stadium is not None and self.scene is self.stadium
        if banned and say and self.time >= self.no_fight_said:
            self.say("NO FIGHTING IN THE STADIUM: THE STEWARDS ARE WATCHING")
            self.no_fight_said = self.time + 3
        return banned

    def open_map(self):
        """M: the city map with the fan zones (from anywhere, also inside)."""
        map_screen(self.display, self)
        self.display.clock.tick()                # forget the time spent on the map

    def noise(self, name, x, y):
        """A sound from somewhere in the world: quieter when it's far from you."""
        px, py = self.player_point()
        distance = math.hypot(x - px, y - py)
        if distance < SOUND_RANGE:
            sound.play(name, max(0.15, 1 - distance / SOUND_RANGE))

    def update_fade(self, dt):
        """The game stands still while the screen goes black."""
        if self.darkness < 1:
            self.darkness = min(1, self.darkness + dt / FADE_TIME)
        else:
            action, self.after_fade = self.after_fade, None
            action()

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt):
        player, scene = self.player, self.scene
        self.scene_time += dt
        self.message_timer = max(0, self.message_timer - dt)
        if self.banner:
            self.banner[3] -= dt
            if self.banner[3] <= 0:
                self.banner = None
        self.hurt = max(0, self.hurt - dt * 2)
        self.chant_timer = max(0, self.chant_timer - dt)
        self.clock.update(dt)
        self.lights.update(dt)
        self.update_matches(dt)
        self.check_matchday_mission()

        if player.alive:
            if player.in_car:
                self.drive(dt)
            else:
                keys = pygame.key.get_pressed()
                player.handle_input(keys, dt, scene)
                # Walk down off the doormat to go outside
                down = keys[pygame.K_DOWN] or keys[pygame.K_s]
                if scene.exit_tile and player.tile() == scene.exit_tile and down and self.scene_time > 0.4:
                    self.change_scene(None)
        else:
            player.steer(0, 0, dt)
            player.move(dt, scene)
            self.death_timer += dt
            if self.death_timer > 2.2:
                self.after_fade = self.wake_in_hospital

        for npc in list(scene.npcs):
            npc.update(dt, self)
        if scene.is_city:
            self.update_cars(dt)
        self.fights()
        self.remove_people()
        self.keep_distance()
        self.crime.update(dt)
        self.population.update(dt)
        self.update_followers(dt)
        self.check_weapon_in_hand(dt)
        self.check_money_missions()
        if self.waypoint and math.hypot(self.waypoint[0] - player.x, self.waypoint[1] - player.y) < 40 \
                and scene.is_city:
            self.say("YOU REACHED YOUR WAYPOINT")
            self.waypoint = None
        if self.stadium is scene:
            scene.energy = self.league.atmosphere / 100
            scene.player_spot = (player.x, player.y)
            scene.update(dt, self.league.is_live(self.clock))
            if scene.match.get("day") == self.clock.day and self.clock.minute > STADIUM_CLOSES:
                self.say("THE STADIUM IS CLOSING")
                self.change_scene(None)
        self.effects.update(dt)

        # The camera glides after you
        goal_x, goal_y = self.camera_goal()
        blend = 1 - math.exp(-CAMERA_SMOOTHNESS * dt)
        self.cam_x += (goal_x - self.cam_x) * blend
        self.cam_y += (goal_y - self.cam_y) * blend

    # ── Fighting ──────────────────────────────────────────────────────────────

    def fights(self):
        player, scene = self.player, self.scene
        if self.no_fighting():
            player.attack = None
            return
        # Your punches, kicks and swings
        if player.alive and not player.in_car and combat.move_is_active(player):
            reach = combat.attack_rect(player)
            for npc in scene.npcs:
                if not npc.alive or npc in player.hit_this_swing or npc.leader is player:
                    continue
                if npc.hit_rect().colliderect(reach):
                    player.hit_this_swing.append(npc)
                    self.player_hits(npc)
        # Everybody else's
        for npc in scene.npcs:
            if not npc.alive or not combat.move_is_active(npc):
                continue
            target = npc.enemy or (player if npc.is_cop else None)
            if target is None or target in npc.hit_this_swing or not target.alive:
                continue
            if target is player and player.in_car:
                continue
            if target.hit_rect().colliderect(combat.attack_rect(npc)):
                npc.hit_this_swing.append(target)
                self.npc_hits(npc, target)

    def player_hits(self, npc):
        player = self.player
        move = player.attack
        result, damage = combat.hit(player, npc, player.damage_of(move), move)
        x, y = npc.x, npc.y - 12
        if result == "dodged":
            return
        npc.last_hit_by = player
        npc.grudges.add(player)
        fx, fy = player.facing_vector()
        if result == "blocked":
            self.effects.burst(x, y, CREAM, 4, 40)
            self.effects.text(x, y - 6, "BLOCK", MUTED)
            sound.play("block")
        else:
            big = move.get("heavy") or move.get("finisher")
            self.effects.burst(x, y, (220, 60, 60), 12 if big else 8, 70 if big else 60, (fx, fy))
            self.effects.impact(x - fx * 4, y - fy * 4, size=9 if big else 6)
            self.effects.text(x, y - 6, str(damage), GOLD if big else CREAM)
            if result == "guard_break":
                self.effects.text(x, y - 16, "GUARD BREAK!", ORANGE)
                sound.play("break")
            elif move.get("finisher"):
                self.effects.text(x, y - 16, "FINISHER!", GOLD)
            elif move.get("step"):
                self.effects.text(x + 12, y - 14, f"X{move['step'] + 1}", MUTED)
            if move["knockback"] > 150:
                self.effects.dust(npc.x, npc.y)
            self.effects.add_shake(3 if big else 2)
            self.hitstop = max(self.hitstop, move.get("hitstop", 0.03))
            sound.play(move.get("sound", "punch"))
        broken = player.used_weapon()
        if broken:
            self.say(f"YOUR {WEAPONS[broken]['name']} BROKE!")
            self.effects.burst(x, y, (200, 200, 220), 10, 70)
            sound.play("glass" if broken == "bottle" else "break")
        # How do they react?
        if npc.is_cop:
            npc.enemy = None
            self.crime.raise_to(RIOT_STARS)          # hitting a cop: they all know at once
        elif npc.kind in ("ultra", "capo") and npc.club != self.club:
            npc.fight(player)
            self.crime.commit("street_fight", npc.x, npc.y)
            factions.call_backup(self, npc.club, npc.x, npc.y)      # his friends come...
        else:
            if npc.brave or npc.kind in ("ultra", "capo", "keeper"):
                npc.fight(player)
            else:
                npc.scare(player.x, player.y)
            self.crime.commit("assault", npc.x, npc.y)
        self.crew_join_fight(npc)                                   # ...and so do yours
        self.scare_people(npc.x, npc.y)

    def npc_hits(self, npc, target):
        player = self.player
        move = npc.attack
        damage = move["damage"]
        if target is player:
            damage = damage * DAMAGE_MULTIPLIER[self.options["difficulty"]]
            if self.perk() == "iron_chin":
                damage *= 0.8
            damage = max(1, round(damage))
        result, done = combat.hit(npc, target, damage, move)
        x, y = target.x, target.y - 12
        if result == "dodged":
            if target is player:
                self.effects.text(x, y - 10, "DODGE", MUTED)
            return
        target.last_hit_by = npc
        target.grudges.add(npc)
        if result == "parried":
            self.effects.impact(x, y, GOLD, 10, 0.15)
            self.effects.text(x, y - 12, "PARRY!", GOLD, 2 if target is player else 1)
            self.noise("parry", x, y)
            if target is player:
                self.hitstop = max(self.hitstop, 0.09)
                self.effects.add_shake(2)
            return
        if result in ("blocked", "guard_break"):
            self.effects.burst(x, y, CREAM, 3, 30)
            self.noise("block", x, y)
            if result == "guard_break":
                self.effects.text(x, y - 12, "GUARD BROKEN!", ORANGE)
                self.noise("break", x, y)
        else:
            self.effects.burst(x, y, (220, 60, 60), 6, 50, npc.facing_vector())
            self.effects.impact(x, y, size=7 if move.get("heavy") else 4)
            self.noise(move.get("sound", "punch"), x, y)
            if move["knockback"] > 150:
                self.effects.dust(target.x, target.y)
        if target is player:
            self.hurt = 1.0 if result == "hit" else 0.4
            self.effects.add_shake(3 if move.get("heavy") else 2)
            if result == "hit":
                self.hitstop = max(self.hitstop, move.get("hitstop", 0.02))
            if not npc.is_cop:
                self.crew_join_fight(npc)
            if not player.alive:
                self.say("YOU ARE KNOCKED OUT")
        else:
            if not target.enemy and not target.is_cop:
                if target.brave or target.kind in factions.FIGHTERS or target.leader:
                    target.fight(npc)
                    if target.kind in factions.FIGHTERS and not target.leader:
                        factions.call_backup(self, target.club, target.x, target.y)
                else:
                    target.scare(npc.x, npc.y)
            if self.rng.random() < 0.25:                       # people run from a brawl
                self.scare_people(target.x, target.y)

    def scare_people(self, x, y):
        for npc in self.scene.npcs:
            if npc.kind == "civ" and not npc.leader and math.hypot(npc.x - x, npc.y - y) < PANIC_RANGE:
                npc.scare(x, y)

    def remove_people(self):
        """Knocked out people fall over, cops that forgave you go home."""
        scene, player = self.scene, self.player
        keep = []
        for npc in scene.npcs:
            if not npc.alive:
                attacker = getattr(npc, "last_hit_by", None)
                self.effects.fall_over(npc, npc.x - (attacker.x if attacker else npc.x - 1))
                self.effects.dust(npc.x, npc.y, 6)
                self.noise("ko", npc.x, npc.y)
                if npc in self.crew:
                    self.crew.remove(npc)
                    self.say("A FRIEND WENT DOWN")
                if attacker is player or (attacker is not None and getattr(attacker, "leader", None) is player):
                    self.knocked_out(npc)
                continue
            if npc.gone:
                continue
            if npc.is_cop and self.crime.stars == 0 and not npc.patrol and (
                    getattr(npc, "gone_home", False) or npc.distance_to(player) > COP_LEAVE_DISTANCE):
                continue
            keep.append(npc)
        scene.npcs[:] = keep

    def knocked_out(self, npc):
        """You (or your crew) knocked someone out."""
        self.save["stats"]["kos"] += 1
        if npc.kind == "ultra" and npc.club != self.club:
            self.gain_rep(REP["ko_rival"], npc.x, npc.y)
            self.save["respect"][npc.club] = max(0, self.save["respect"][npc.club] - 2)

    def check_weapon_in_hand(self, dt):
        """Cops don't like seeing a bat or brass knuckles in your hand."""
        self.weapon_check -= dt
        player = self.player
        if self.weapon_check > 0 or player.in_car or not player.alive:
            return
        self.weapon_check = 1.0
        if WEAPONS[player.weapon]["illegal"] and self.crime.stars == 0 \
                and self.crime.cops_see(player.x, player.y):
            self.say("A COP SAW YOUR WEAPON!")
            self.crime.commit("weapon", player.x, player.y)

    def keep_distance(self):
        """
        Gently move people apart when they stand on top of each other.
        The player is never pushed (that felt like shaking): people step
        out of your way instead.
        """
        people = [n for n in self.scene.npcs if n.alive]
        player = self.player
        if player.alive and not player.in_car:
            people.append(player)
        for i, a in enumerate(people):
            for b in people[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                if abs(dx) < PERSONAL_SPACE and abs(dy) < PERSONAL_SPACE * 0.6:
                    distance = math.hypot(dx, dy) or 0.1
                    push = (PERSONAL_SPACE - distance) * 3
                    if b is player:
                        a.push(-dx, -dy, push * 2)
                    else:
                        a.push(-dx, -dy, push)
                        b.push(dx, dy, push)

    # ── Cars ──────────────────────────────────────────────────────────────────

    def drive(self, dt):
        player, car = self.player, self.player.in_car
        keys = pygame.key.get_pressed()
        want_x = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        want_y = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        handbrake = keys[pygame.K_SPACE]
        throttle, steer = car.steer_toward(want_x, want_y, handbrake)
        crash = car.drive(dt, self.scene, throttle, steer, handbrake, assist=True)
        if crash > 90:
            self.effects.add_shake(min(5, crash / 50))
            self.effects.burst(car.x, car.y, (200, 200, 210), 6, 50)
            self.noise("heavy", car.x, car.y)
            if crash > 190:
                player.take_damage(round((crash - 190) * 0.1))
                self.hurt = 0.6
        fx, fy = car.forward()
        sideways = abs(-car.vx * fy + car.vy * fx)
        if (handbrake and car.speed() > 50) or sideways > 45:
            for side in (-1, 1):
                self.effects.skid(car.x - fx * car.length * 0.35 - fy * 4 * side,
                                  car.y - fy * car.length * 0.35 + fx * 4 * side)
        player.x, player.y = car.x, car.y
        player.heat = max(0.0, player.heat - DEALING["heat_decay"] * dt)
        if car.wrecked and not car.exploded and self.rng.random() < dt:
            self.say("THE CAR IS ON FIRE! GET OUT (E)")

    def update_cars(self, dt):
        city, player = self.scene, self.player
        px, py = self.player_point()
        # Things the computer drivers have to stop for
        obstacles = [(c.x, c.y, c.width / 2, c) for c in city.vehicles
                     if abs(c.x - px) < 700 and abs(c.y - py) < 700]
        obstacles += [(n.x, n.y, 5, n) for n in city.npcs if abs(n.x - px) < 600 and abs(n.y - py) < 600]
        if player.alive and not player.in_car:
            obstacles.append((player.x, player.y, 5, player))
        for car in list(city.vehicles):
            if car.ai:
                if abs(car.x - px) < 800 and abs(car.y - py) < 800:
                    car.ai.update(dt, self.lights, obstacles)
            elif car is not player.in_car:
                car.roll(dt, city)
            if car.update_burning(dt):
                self.explode(car)

        # Cars bumping into each other (only where one of them is free; a
        # police car chasing you is free too: it rams you)
        moving = [c for c in city.vehicles if (not c.ai or getattr(c.ai, "free", False)) and c.speed() > 1]
        for a in moving:
            for b in city.vehicles:
                if b is a or abs(a.x - b.x) > 34 or abs(a.y - b.y) > 34:
                    continue
                impact = push_apart(a, b)
                if impact > 40:
                    a.take_damage(impact * 0.15)
                    b.take_damage(impact * 0.15)
                    self.effects.burst((a.x + b.x) / 2, (a.y + b.y) / 2, (230, 220, 200), 6, 50)
                    if player.in_car in (a, b):
                        self.effects.add_shake(min(5, impact / 40))
                        self.noise("heavy", a.x, a.y)
                    if b.ai and impact > 70 and not getattr(b.ai, "free", False):
                        b.ai = None              # the other driver stops, shocked
                        b.vx, b.vy = a.vx * 0.5, a.vy * 0.5
                        if a is player.in_car:
                            self.crime.commit("crash", b.x, b.y)

        # Cars hitting people
        for car in city.vehicles:
            speed = car.speed()
            if speed < 30:
                continue
            people = [n for n in city.npcs if n.alive and abs(n.x - car.x) < 24 and abs(n.y - car.y) < 24]
            if player.alive and not player.in_car and abs(player.x - car.x) < 24 and abs(player.y - car.y) < 24:
                people.append(player)
            for person in people:
                if person in car.hit_cooldown or not car.overlaps_rect(person.hit_rect()):
                    continue
                car.hit_cooldown[person] = 1.0
                if car.ai and person is not player:
                    # A computer driver brushes someone: they jump out of the way,
                    # nobody gets hurt (and the screen doesn't shake)
                    fx, fy = car.forward()
                    side = 1 if (person.x - car.x) * -fy + (person.y - car.y) * fx > 0 else -1
                    person.push(-fy * side, fx * side, 120)
                    continue
                damage = round(speed * CAR_HIT_DAMAGE)
                person.take_damage(damage)
                person.push(car.vx, car.vy, speed * 1.1)
                person.stun_timer = 0.5
                self.effects.burst(person.x, person.y - 10, (220, 60, 60), 10, 70)
                if person is player or car is player.in_car:      # only shake when it's about you
                    self.effects.add_shake(3)
                car.vx *= 0.8
                car.vy *= 0.8
                if person is player:
                    self.hurt = 1.0
                    continue
                if car is player.in_car:
                    person.last_hit_by = player
                    self.crime.commit("hit_cop" if person.is_cop else "run_over", person.x, person.y)
                    self.scare_people(person.x, person.y)

    def explode(self, car):
        self.effects.explosion(car.x, car.y)
        car.temporary = True
        if car.owner == "player":
            self.save["car"] = None
            self.say("YOUR CAR IS GONE")
        targets = [n for n in self.scene.npcs if n.alive]
        if self.player.alive:
            targets.append(self.player)
        for person in targets:
            distance = math.hypot(person.x - car.x, person.y - car.y)
            if distance < 44:
                person.take_damage(round(60 * (1 - distance / 60)))
                person.push(person.x - car.x, person.y - car.y, 260)
                if person is not self.player:
                    person.last_hit_by = self.player if car is self.player.in_car else None
        if car is self.player.in_car:
            self.get_out()
            self.player.take_damage(999)
        self.scare_people(car.x, car.y)

    def car_near(self):
        player = self.player
        best, best_distance = None, 999
        for car in self.scene.vehicles:
            if car.exploded:
                continue
            distance = math.hypot(car.x - player.x, car.y - player.y)
            if distance < car.length / 2 + CAR_ENTER_REACH + 6 and car.contains_point(player.x, player.y - 4, CAR_ENTER_REACH):
                if distance < best_distance:
                    best, best_distance = car, distance
        return best

    def get_in(self, car):
        player = self.player
        if car.driver == "npc":                      # carjacking!
            x, y = car.door_spot(1)
            look = car.driver_look or "civ_0"
            tile = (int(x // T), int(y // T))
            if not self.scene.can_walk(tile):
                tile = player.tile()
            driver = NPC(tile, "cop" if car.kind == "police" else look, self.rng)
            driver.flee_timer, driver.flee_from = 4.0, (car.x, car.y)
            self.scene.npcs.append(driver)
            self.crime.commit("steal_police" if car.kind == "police" else "steal_car", car.x, car.y)
            self.say("YOU STOLE A CAR!")
        elif car.owner != "player" and car.speed() < 5:
            self.crime.commit("break_in", car.x, car.y)       # breaking into a parked car
        car.ai = None
        car.driver = "player"
        car.temporary = False
        player.in_car = car
        player.attack, player.blocking = None, False
        if car in self.crime.police_cars:
            self.crime.police_cars.remove(car)
        # Friends close by get in too
        for friend in self.crew:
            if len(car.passengers) < CAR_SEATS and friend.distance_to(player) < 70 and friend in self.scene.npcs:
                self.scene.npcs.remove(friend)
                car.passengers.append(friend)

    def get_out(self):
        player, car = self.player, self.player.in_car
        spots = [car.door_spot(1), car.door_spot(-1)]
        spot = next((s for s in spots if not self.scene.is_solid_pixel(*s)), spots[0])
        player.in_car = None
        car.driver = None
        if car.owner != "player":
            car.temporary = True
        self.place_player(spot, player.facing)
        for i, friend in enumerate(car.passengers):
            friend.x, friend.y = spot[0] + (i - 1) * 8, spot[1] + 4
            friend.vx = friend.vy = 0
            self.scene.npcs.append(friend)
        car.passengers = []

    # ── Matches ───────────────────────────────────────────────────────────────

    def update_matches(self, dt):
        for event in self.league.update(self.clock, dt):
            kind, match = event[0], event[1]
            mine = self.stadium is self.scene and self.stadium.match.get("day") == match["day"] \
                and self.stadium.home == match["home"]
            if kind == "kickoff":
                if mine:
                    self.stadium.match = match
                    self.say("KICK OFF! CHANT AT THE DRUM, RAISE THE TIFO (T)")
                    self.attended = match["day"]
            elif kind == "goal":
                club = event[2]
                if mine:
                    self.stadium.goal(club)
                    sound.play("crowd")
                    self.league.atmosphere = min(100, self.league.atmosphere + 15)
                score = f"{CLUBS[match['home']]['short']} {match['hg']}-{match['ag']} {CLUBS[match['away']]['short']}"
                self.say(("GOAL! " if club == self.club else "THEY SCORED. ") + score)
            elif kind == "halftime" and mine:
                self.say("HALF TIME")
            elif kind == "fulltime":
                self.match_over(match, mine)

    def match_over(self, match, was_there):
        mine = match["hg"] if match["home"] == self.club else match["ag"]
        theirs = match["ag"] if match["home"] == self.club else match["hg"]
        score = f"{CLUBS[match['home']]['short']} {match['hg']}-{match['ag']} {CLUBS[match['away']]['short']}"
        result = "WIN" if mine > theirs else "DRAW" if mine == theirs else "LOSS"
        respect = self.save["respect"]
        respect[self.club] += {"WIN": 6, "DRAW": 2, "LOSS": 0}[result]
        if not (was_there or self.attended == match["day"]):
            self.say(f"FULL TIME: {score}")
            return
        stats = self.save["stats"]
        stats["matches"] += 1
        rep = REP["attend"]
        away = match["away"] == self.club
        abroad = country_of(match["city"]) != self.save["country"]
        if away:
            rep += REP["away"]
            stats["away"] += 1
        if result == "WIN":
            rep += REP["win"]
        respect[self.club] += round(self.league.atmosphere / 10)
        self.gain_rep(rep)
        self.popups.append(("FULL TIME: " + result, f"{score}. You were there. +{rep} RESPECT."
                            f" Atmosphere: {int(self.league.atmosphere)}.", GOLD))
        if away and not abroad:
            self.story_event("attend_away")
        if abroad:
            self.story_event("attend_abroad")

    def use_tifo(self):
        stadium = self.stadium
        if stadium is not self.scene:
            self.say("RAISE THE TIFO IN THE STADIUM")
            return
        if not stadium.in_my_section(self.player.tile()):
            self.say("STAND WITH YOUR GROUP")
            return
        if stadium.tifo_timer > 0:
            return
        if not self.player.use_item("tifo"):
            self.say("NO TIFO. MAKE ONE AT YOUR PUB WITH A TIFO KIT")
            return
        stadium.raise_tifo(self.club)
        self.league.atmosphere = min(100, self.league.atmosphere + 35)
        stadium.chant = 1.0
        sound.play("crowd")
        self.save["stats"]["tifos"] += 1
        self.gain_rep(REP["tifo"])
        self.save["respect"][self.club] += 15
        self.say("WHAT A TIFO!")
        self.story_event("deploy_tifo")

    def use_pyro(self, item):
        """G / H: a flare or a smoke bomb. In the stadium it's for the
        atmosphere; in the street it's a crime (data/police.py)."""
        stadium, player = self.stadium, self.player
        if stadium is not self.scene and not self.scene.is_city:
            self.say("NOT IN HERE!")
            return
        if not player.use_item(item):
            self.say(f"NO {ITEMS[item]['name']}S. BUY THEM AT THE FAN SHOP")
            return
        color = None if item == "flare" else CLUBS[self.club]["colors"][0]
        fx, fy = player.facing_vector()
        sound.play("flare")
        if stadium is not self.scene:
            # Pyro in the street: your fans love it, the police don't
            self.effects.burner(player.x + fx * 10, player.y + fy * 6, color, 6.0 if item == "flare" else 5.0)
            for npc in self.scene.npcs:
                if npc.kind == "ultra" and npc.club == self.club and npc.distance_to(player) < 140:
                    npc.say(self.rng.choice(("FORZA!", "OLE!", "YES!")), 1.5)
            if self.crime.stars == 0:
                self.say("PYRO IN THE STREET! THE POLICE WON'T LIKE THAT")
            self.crime.commit("pyro", player.x, player.y)
            self.scare_people(player.x, player.y)
            return
        stadium.light(player.x + fx * 6, player.y, color, 6.0 if item == "flare" else 5.0)
        self.league.atmosphere = min(100, self.league.atmosphere + (18 if item == "flare" else 10))
        stadium.chant = 1.0
        stadium.shout(self.club, 6)
        self.save["stats"]["pyro"] += 1
        self.gain_rep(REP[item])
        if item == "flare":
            match = stadium.match
            if match.get("derby"):
                self.story_event("pyro_derby")
            if self.rng.random() < STEWARD_FINE_CHANCE:      # the stewards saw it
                fine = self.price(20)
                player.money = max(0, player.money - fine)
                self.say(f"STEWARDS FINED YOU {ui.money(fine)}")

    # ── The E key ─────────────────────────────────────────────────────────────

    def nearby(self):
        """What E would do here: (text for the prompt, function) or None."""
        player, scene = self.player, self.scene
        if not player.alive:
            return None
        if player.in_car:
            garage = self.city.building_of("garage")
            if garage and math.hypot(player.x - tile_center(garage["front"])[0],
                                     player.y - tile_center(garage["front"])[1]) < 40 \
                    and player.in_car.speed() < 20:
                return "GARAGE", self.garage
            return "GET OUT", self.get_out

        if scene.is_city:
            car = self.car_near()
            if car:
                if car.owner == "player":
                    text = "GET IN YOUR CAR"
                elif car.driver == "npc":
                    text = "PULL THE DRIVER OUT"
                else:
                    text = "STEAL " + car.spec["name"]
                return text, lambda: self.get_in(car)
            building = scene.doors.get(player.tile())
            if building:
                action = self.door_action(building)
                if action:
                    return action
            spot = scene.tag_spots.get(player.tile())
            if spot and spot["owner"] != self.club:
                return "SPRAY A TAG", lambda: self.spray_tag(spot)
        else:
            if player.tile() == scene.exit_tile:
                return "GO OUTSIDE", lambda: self.change_scene(None)
            spot = scene.spot_near(player.tile())
            if spot:
                action = self.spot_action(spot)
                if action:
                    return action

        npc = self.person_near()
        if npc:
            return self.person_action(npc)
        return None

    def door_action(self, building):
        style = building["style"]
        if style == "stadium":
            return "STADIUM", self.enter_stadium
        if style == "garage":
            return None
        if BUILDING_STYLES[style]["room"] is None:
            return None
        name = BUILDING_STYLES[style]["sign"]
        if style in ("office", "warehouse"):
            if not building.get("job"):
                return None                       # locked: you don't work there
            return "GO TO WORK", lambda: self.change_scene(building)
        if style == "pub":
            name = CLUBS[building["club"]]["short"] + " PUB"
        if style == "home":
            if building.get("fan_of") != self.club:
                return None
            name = "HOME"
        return "ENTER " + name, lambda: self.change_scene(building)

    def enter_stadium(self):
        match = self.my_match_here()
        minute = self.clock.minute
        if not match:
            self.say("NO " + CLUBS[self.club]["short"] + " MATCH HERE TODAY. CHECK YOUR PHONE (TAB)")
            return
        if minute < STADIUM_OPENS:
            self.say("THE GATES OPEN AT 16:00")
            return
        if minute > KICKOFF + MATCH_LENGTH:
            self.say("THE MATCH IS OVER")
            return
        ticket = self.price(TICKET_PRICE)
        if self.player.money < ticket:
            self.say(f"A TICKET COSTS {ui.money(ticket)}")
            return
        if WEAPONS[self.player.weapon]["illegal"]:
            self.say("THE STEWARDS TAKE YOUR WEAPON AWAY!")
            del self.player.weapons[self.player.weapon]
            self.player.weapon = "fists"
        self.player.money -= ticket
        self.change_scene(self.city.stadium)

    def person_near(self):
        player = self.player
        best, best_distance = None, 20
        for npc in self.scene.npcs:
            if not npc.alive or npc.is_cop or npc.enemy:
                continue
            distance = npc.distance_to(player)
            if distance < best_distance:
                best, best_distance = npc, distance
        return best

    def person_action(self, npc):
        player = self.player
        if npc.kind == "capo":
            return "TALK TO THE CAPO", lambda: self.talk_capo(npc)
        if npc.kind == "keeper" and self.building and self.building.get("job"):
            return "TALK TO YOUR BOSS", self.talk_boss
        if npc.leader is player:
            return "SEND HOME", lambda: self.dismiss(npc)
        if npc.kind == "ultra" and npc.club == self.club and not npc.clash:
            if len(self.crew) < player.crew_size():
                return "ASK TO JOIN YOU", lambda: self.recruit(npc)
            return None
        if npc.kind == "civ" and self.scene.is_city and any(player.stock.values()):
            return "SELL", lambda: self.sell(npc)
        return None

    def spot_action(self, spot):
        kind = spot["type"]
        player = self.player
        if kind == "sleep":
            return "SLEEP AND SAVE", lambda: self.sleep(home=True)
        if kind == "fridge":
            return "EAT SOMETHING", self.eat_at_home
        if kind == "food":
            name, price, heal = FOOD[spot["food"]]
            return f"BUY A {name} {ui.money(self.price(price))}", lambda: self.buy_food(spot["food"])
        if kind == "bar":
            name, price, heal = FOOD["beer"]
            return f"BUY A BEER {ui.money(self.price(price))}", lambda: self.buy_food("beer")
        if kind == "shift":
            return "WORK A SHIFT", self.work
        if kind == "supplier":
            return "BUY STOCK", self.supplier
        if kind == "craft_tifo":
            if player.has("tifo_kit"):
                return "MAKE A TIFO", self.make_tifo
            return None
        if kind == "shop":
            return ("FAN SHOP" if spot["shop"] == "fan" else "GEAR SHOP"), lambda: self.shop(spot["shop"])
        if kind == "police":
            if self.crime.stars:
                fine = self.price(FINE_PER_STAR * self.crime.stars)
                return f"PAY YOUR FINE {ui.money(fine)}", self.pay_fine
            return None
        if kind == "hospital":
            if player.hp < player.max_hp:
                return f"GET PATCHED UP {ui.money(self.price(HOSPITAL_PRICE))}", self.heal
            return None
        if kind == "travel":
            return "BUY A TICKET", self.travel_desk
        if kind == "hotel":
            return f"STAY THE NIGHT {ui.money(self.price(HOTEL_PRICE))}", lambda: self.sleep(home=False)
        if kind == "chant":
            return "LEAD A CHANT", self.chant
        if kind == "hang_flag":
            if player.has("flag") and self.player.tile()[0] not in [x for x, _ in self.stadium.flags]:
                return "HANG YOUR FLAG", self.hang_flag
            return None
        return None

    # ── What E does ───────────────────────────────────────────────────────────

    def talk_capo(self, npc):
        if npc.club != self.club:
            npc.say("GET OUT OF MY PUB!", 2)
            npc.fight(self.player)
            return
        self.story_event("talk_capo")
        mission = self.story.current()
        text = self.story.text() if mission else "Keep it up. The whole city knows " + the_group(self.club) + "."
        next_match = self.league.next_matches(self.clock.day, 1)
        if next_match:
            m = next_match[0]
            text += f" Next match: day {m['day']}, {CLUBS[m['home']]['short']} - {CLUBS[m['away']]['short']} in {CITIES[m['city']]['name']}."
        self.popups.append(("THE CAPO", text, GOLD))

    def recruit(self, npc):
        npc.leader = self.player
        npc.path, npc.goal, npc.stays = [], None, False
        self.crew.append(npc)
        npc.say("LET'S GO!", 1.5)
        self.say(f"CREW: {len(self.crew)}/{self.player.crew_size()}")

    def dismiss(self, npc):
        npc.leader = None
        if npc in self.crew:
            self.crew.remove(npc)
        npc.say("SEE YOU", 1.2)

    def sell(self, npc):
        player = self.player
        if npc.ask_timer > 0:
            return
        npc.ask_timer = DEALING["ask_cooldown"]
        product = next(p for p in PRODUCT_ORDER if player.stock.get(p, 0) > 0)
        smooth = self.perk() == "smooth"
        chance = DEALING["buy_chance"] + (DEALING["night_bonus"] if is_night(self.clock.minute) else 0)
        chance += 0.15 if smooth else 0
        if self.rng.random() < DEALING["undercover_chance"]:
            npc.say("POLICE!", 2)
            self.say("UNDERCOVER COP!")
            self.crime.add(2)
            return
        if self.rng.random() > chance:
            npc.say("NO THANKS", 1.2)
            if player.heat > DEALING["report_heat"] and self.rng.random() < 0.4:
                npc.start_call(1)
            return
        low, high = PRODUCTS[product]["sell"]
        money = self.price(self.rng.randint(low, high))
        if smooth:
            money = round(money * 1.25)
        player.stock[product] -= 1
        player.money += money
        player.heat = min(100, player.heat + PRODUCTS[product]["heat"])
        self.save["stats"]["earned_illegal"] += money
        npc.say("$", 1.0)
        self.effects.text(player.x, player.y - 26, "+" + ui.money(money), GREEN)
        self.story_event("sell_drugs")
        self.crime.commit("dealing", player.x, player.y)        # a cop who sees it
        if player.heat > DEALING["report_heat"] and self.rng.random() < 0.3:
            self.crime.commit("dealing_heat", player.x, player.y)
        # Dealing in another group's turf makes them angry
        owner = self.city.turf_at(player.x, player.y)
        if owner and owner != self.club and self.rng.random() < 0.35:
            for other in self.scene.npcs:
                if other.kind == "ultra" and other.club == owner and other.distance_to(player) < 160:
                    other.say("OUR STREETS!", 1.5)
                    other.fight(self.pick_target(other) or player)
                    factions.call_backup(self, owner, other.x, other.y)

    def spray_tag(self, spot):
        city = self.city
        rival = spot["owner"] not in (None, self.club)
        city.paint_tag(spot, self.club)
        key = f"{spot['tile'][0]},{spot['tile'][1]}"
        self.save["tags"].setdefault(city.city_id, {})[key] = self.club
        self.gain_rep(REP["tag_rival"] if rival else REP["tag"])
        if rival:
            self.story_event("tag_rival")
        self.effects.puff(self.player.x, self.player.y - 20, CLUBS[self.club]["colors"][0], 3, 0.8)
        self.crime.commit("graffiti", self.player.x, self.player.y)

    def sleep(self, home):
        player = self.player
        if self.crime.stars:
            self.say("NOT WITH THE POLICE AFTER YOU")
            return
        if not home:
            cost = self.price(HOTEL_PRICE)
            if player.money < cost:
                self.say(f"A ROOM COSTS {ui.money(cost)}")
                return
            player.money -= cost
        self.clock.sleep_until(8)
        player.hp = player.max_hp
        player.stamina = player.max_stamina
        player.heat = 0.0
        self.league.update(self.clock)
        self.write_back()
        self.darkness = 1.0
        self.say(f"GOOD MORNING. DAY {self.clock.day}. GAME SAVED")

    def eat_at_home(self):
        player = self.player
        if player.hp >= player.max_hp:
            self.say("YOU ARE NOT HUNGRY")
            return
        player.hp = min(player.max_hp, player.hp + 20)
        self.clock.advance(20)
        self.say("YOU ATE SOMETHING. +20 HEALTH")

    def buy_food(self, food):
        name, price, heal = FOOD[food]
        price = self.price(price)
        player = self.player
        if player.money < price:
            self.say(f"YOU NEED {ui.money(price)}")
            return
        player.money -= price
        player.hp = min(player.max_hp, player.hp + heal)
        self.effects.text(player.x, player.y - 26, f"+{heal}", GREEN)

    # ── Your job ──────────────────────────────────────────────────────────────

    def job(self):
        return JOBS[self.character["job"]]

    def perk(self):
        """What your character is best at (characters.py)."""
        return self.character["perk"]["id"]

    def item_price(self, item):
        price = self.price(ITEMS[item]["price"])
        if item == "tifo_kit" and self.perk() == "artist":
            price = round(price * 0.7)
        return price

    def work_state(self):
        """("early" | "late" | "done" | "open", streak of days in a row)."""
        work = self.save["work"]
        day, hour = self.clock.day, self.clock.minute // 60
        streak = work["streak"] if work["day"] >= day - 1 else 0
        if work["day"] == day:
            return "done", streak
        if hour < WORK_HOURS[0]:
            return "early", streak
        if hour >= WORK_HOURS[1]:
            return "late", streak
        return "open", streak

    def work_bonus(self, streak):
        return min(STREAK_MAX, STREAK_BONUS * streak)

    def talk_boss(self):
        job = self.job()
        state, streak = self.work_state()
        start, end = WORK_HOURS
        text = {
            "early": f"We open at {start:02d}:00. Coffee is in the kitchen.",
            "late": f"Shifts start between {start:02d}:00 and {end:02d}:00. Come back tomorrow morning.",
            "done": "Good work today. Go home, see you tomorrow.",
            "open": "Your desk is waiting. Sit down and press E to start your shift.",
        }[state]
        if streak >= 2:
            text += f" {streak} days in a row: you get +{round(self.work_bonus(streak) * 100)}% pay."
        else:
            text += f" Come every day: every day in a row pays {round(STREAK_BONUS * 100)}% more."
        self.popups.append((job["boss"], text, CREAM))

    def work(self):
        job = self.job()
        state, streak = self.work_state()
        start, end = WORK_HOURS
        if state == "done":
            self.say("YOU ALREADY WORKED TODAY. COME BACK TOMORROW")
            return
        if state == "early":
            self.say(f"WORK STARTS AT {start:02d}:00")
            return
        if state == "late":
            self.say(f"TOO LATE: SHIFTS START BETWEEN {start:02d}:00 AND {end:02d}:00")
            return
        if self.crime.stars:
            self.say("NOT WITH THE POLICE AFTER YOU")
            return
        pay = self.price(job["pay_per_task"])
        done, earned = work_shift(self.display, job, pay, job["name"])
        if done == 0:
            self.say("YOU DID NOTHING. NO PAY")
            return
        streak += 1
        bonus = round(earned * self.work_bonus(streak - 1))
        earned += bonus
        self.player.money += earned
        self.save["stats"]["earned_legal"] += earned
        self.save["work"] = {"day": self.clock.day, "streak": streak}
        self.clock.advance(job["hours"] * 60)
        extra = f" (+{ui.money(bonus)} BONUS)" if bonus else ""
        self.say(f"SHIFT DONE: {done}/{job['tasks']} TASKS, +{ui.money(earned)}{extra}")
        self.story_event("work_shift")

    def supplier(self):
        player = self.player
        while True:
            rows = []
            for product in PRODUCT_ORDER:
                info = PRODUCTS[product]
                price = self.price(info["buy"]) * 5
                have = player.stock.get(product, 0)
                rows.append((f"5 {info['unit']}S OF {info['name']} (YOU HAVE {have})", ui.money(price),
                             player.money >= price and have + 5 <= DEALING["max_stock"]))
            choice = choice_menu(self.display, "THE SUPPLIER", rows,
                                 f"YOU HAVE {ui.money(player.money)}. SELL ON THE STREET WITH E")
            if choice is None:
                return
            product = PRODUCT_ORDER[choice]
            player.money -= self.price(PRODUCTS[product]["buy"]) * 5
            player.add_stock(product, 5)

    def make_tifo(self):
        if self.crime.stars:
            self.say("NOT WITH THE POLICE AFTER YOU")
            return
        self.player.use_item("tifo_kit")
        if not self.player.add_item("tifo"):
            self.player.add_item("tifo_kit")
            self.say("YOU CAN'T CARRY MORE TIFOS")
            return
        self.clock.advance(TIFO_HOURS * 60 / (2 if self.perk() == "artist" else 1))
        self.darkness = 1.0
        self.say(f"THE TIFO IS READY! RAISE IT IN THE STADIUM WITH T")

    def shop(self, kind):
        player = self.player
        while True:
            rows, ids = [], []
            if kind == "fan":
                for item in ITEM_ORDER:
                    info = ITEMS[item]
                    if not info["price"]:
                        continue
                    price = self.item_price(item)
                    have = player.items.get(item, 0)
                    can = player.money >= price and have < info["max"]
                    label = f"{info['name']}" + (f" ({have}/{info['max']})" if info["max"] > 1 else (" (OWNED)" if have else ""))
                    if item == "scarf":
                        label = CLUBS[self.club]["short"] + " SCARF" + (" (OWNED)" if have else "")
                    rows.append((label, ui.money(price), can))
                    ids.append(item)
                title = "FAN SHOP"
            else:
                for weapon in WEAPON_ORDER:
                    info = WEAPONS[weapon]
                    if not info["price"]:
                        continue
                    price = self.price(info["price"])
                    owned = weapon in player.weapons
                    full = owned and (info["durability"] is None or player.weapons[weapon] >= info["durability"])
                    label = info["name"] + (" (OWNED)" if full else "") + (" *" if info["illegal"] else "")
                    rows.append((label, ui.money(price), player.money >= price and not full))
                    ids.append(weapon)
                title = "GEAR SHOP"
            note = f"YOU HAVE {ui.money(player.money)}"
            if kind == "gear":
                note += ". * = COPS DON'T LIKE IT"
            choice = choice_menu(self.display, title, rows, note)
            if choice is None:
                return
            thing = ids[choice]
            if kind == "fan":
                player.money -= self.item_price(thing)
                player.add_item(thing)
                if thing == "scarf":
                    player.show_colors = True
                    self.gain_rep(REP["scarf"])
                    self.story_event("buy_scarf")
            else:
                player.money -= self.price(WEAPONS[thing]["price"])
                player.weapons[thing] = WEAPONS[thing]["durability"]
                player.weapon = thing
                self.story_event("buy_weapon")

    def pay_fine(self):
        fine = self.price(FINE_PER_STAR * self.crime.stars)
        if self.player.money < fine:
            self.say(f"YOU NEED {ui.money(fine)}")
            return
        self.player.money -= fine
        self.crime.clear()
        self.say("FINE PAID. THE POLICE FORGET YOU")

    def heal(self):
        cost = self.price(HOSPITAL_PRICE)
        if self.player.money < cost:
            self.say(f"YOU NEED {ui.money(cost)}")
            return
        self.player.money -= cost
        self.player.hp = self.player.max_hp
        self.clock.advance(60)
        self.say("ALL PATCHED UP")

    def travel_desk(self):
        here = self.city.city_id
        options = travel_options(here)
        upcoming = {m["city"]: m for m in self.league.next_matches(self.clock.day, 4)}
        rows = []
        for city_id, mode in options:
            price = travel_price(here, mode)
            name = CITIES[city_id]["name"]
            country = COUNTRIES[country_of(city_id)]["name"]
            label = f"{TRAVEL_MODES[mode]['name']} TO {name}"
            if country_of(city_id) != country_of(here):
                label += f" ({country[:3]})"
            if city_id in upcoming:
                label += f" - MATCH DAY {upcoming[city_id]['day']}"
            rows.append((label, f"{ui.money(price)} {TRAVEL_MODES[mode]['hours']}H", self.player.money >= price))
        choice = choice_menu(self.display, "DEPARTURES", rows,
                             f"YOU HAVE {ui.money(self.player.money)}. IT IS {self.clock.text()}, DAY {self.clock.day}")
        if choice is None:
            return
        city_id, mode = options[choice]
        if self.crime.stars:
            self.say("NOT WITH THE POLICE AFTER YOU")
            return
        self.player.money -= travel_price(here, mode)
        self.clock.advance(TRAVEL_MODES[mode]["hours"] * 60)
        self.after_fade = lambda: self.arrive(city_id)

    def arrive(self, city_id):
        canvas = self.display.canvas
        canvas.fill(INK)
        draw_text(canvas, "TRAVELLING TO " + CITIES[city_id]["name"] + "...", RENDER_WIDTH // 2,
                  RENDER_HEIGHT // 2, CREAM, align="center")
        self.display.show()
        crew = [f for f in self.crew]
        for friend in crew:
            if friend in self.scene.npcs:
                self.scene.npcs.remove(friend)
        self.load_city(city_id, arrive="station")
        self.league.update(self.clock)
        self.write_back()
        self.display.clock.tick()
        country = COUNTRIES[country_of(city_id)]
        self.say(f"WELCOME TO {CITIES[city_id]['name']}, {country['name']}. {country['greeting']}")

    def garage(self):
        car = self.player.in_car
        player = self.player
        rows = [(f"REPAIR THE {car.spec['name']}", ui.money(self.price(REPAIR_PRICE)),
                 car.hp < car.spec["hp"] and player.money >= self.price(REPAIR_PRICE))]
        stolen = car.owner != "player"
        if stolen:
            rows.append(("SELL IT, NO QUESTIONS", ui.money(self.price(CAR_PRICES[car.kind])), car.kind != "police"))
            rows.append(("KEEP IT AS YOUR CAR", "FREE", car.kind != "police"))
        choice = choice_menu(self.display, "GARAGE", rows, f"YOU HAVE {ui.money(player.money)}")
        if choice == 0:
            player.money -= self.price(REPAIR_PRICE)
            car.hp, car.wrecked, car.burn_timer = car.spec["hp"], False, 0.0
            self.say("GOOD AS NEW")
        elif choice == 1:
            money = self.price(CAR_PRICES[car.kind])
            player.money += money
            self.save["stats"]["earned_illegal"] += money
            self.get_out()
            self.scene.vehicles.remove(car)
            self.say(f"SOLD FOR {ui.money(money)}")
        elif choice == 2:
            for other in self.scene.vehicles:
                if other.owner == "player" and other is not car:
                    other.owner, other.temporary = None, True
            car.owner = "player"
            self.save["car"] = {"kind": car.kind, "color": car.color}
            self.say("IT'S YOUR CAR NOW. IT WAITS AT HOME WHEN YOU SLEEP")

    def chant(self):
        stadium = self.stadium
        live = self.league.is_live(self.clock)
        if not live:
            self.say("WAIT FOR THE KICK OFF")
            return
        if self.chant_timer > 0:
            self.say("CATCH YOUR BREATH")
            return
        voice = self.perk() == "voice"
        self.chant_timer = CHANT_COOLDOWN * (0.6 if voice else 1)
        stadium.lead_chant(self.club)
        sound.play("crowd")
        self.league.atmosphere = min(100, self.league.atmosphere + (18 if voice else 12))
        self.gain_rep(REP["chant"])
        self.save["respect"][self.club] += 2
        self.say("THE WHOLE END SINGS WITH YOU!")
        self.story_event("chant_match")

    def hang_flag(self):
        self.player.use_item("flag")
        self.stadium.hang_flag(self.player.tile()[0], self.club)
        self.league.atmosphere = min(100, self.league.atmosphere + 8)
        self.gain_rep(REP["flag"])
        self.say("YOUR FLAG HANGS ON THE FENCE")

    # ── Respect, missions and saving ──────────────────────────────────────────

    def gain_rep(self, amount, x=None, y=None):
        if amount <= 0:
            return
        player = self.player
        before = player.rank()[1]
        player.rep += amount
        self.save["respect"][self.club] += max(1, amount // 4)
        px, py = self.player_point()
        self.effects.text(x if x is not None else px, (y if y is not None else py) - 30,
                          f"+{amount} RESPECT", GOLD)
        after = player.rank()[1]
        if after != before:
            self.popups.append(("NEW RANK: " + after, f"The group calls you {after} now. "
                                f"Up to {player.crew_size()} friends follow you.", GOLD))

    def story_event(self, name, amount=1):
        finished = self.story.event(name, amount)
        if not finished:
            return
        rep, money = finished["reward"]
        self.player.money += money
        self.gain_rep(rep)
        reward = f"+{rep} RESPECT" + (f", +{ui.money(money)}" if money else "")
        self.banner = ["MISSION PASSED", finished["title"] + "   " + reward, GREEN, 3.0]
        self.save["mission_since"] = self.clock.total()
        after = self.story.after(finished)
        if after:
            self.popups.append(after + (CREAM,))
        self.show_mission()
        self.write_back()

    def check_money_missions(self):
        """Missions about earning money are skipped while you have enough."""
        mission = self.story.current()
        need = mission.get("skip_money") if mission else None
        if need is None or self.player.money < need or self.popups:
            return
        self.story.skip()
        self.save["mission_since"] = self.clock.total()
        self.popups.append(("SKIPPED: " + mission["title"],
                            f"You already have {ui.money(self.player.money)}, you don't need to earn more"
                            " right now. You can still work or deal any time you want.", MUTED))
        self.show_mission()

    # ── Matchday missions can fail ────────────────────────────────────────────

    def mission_match(self, mission, day):
        """The match of your club on `day` that counts for this matchday
        mission (data/missions.py: "match"), or None."""
        kind = mission.get("match")
        match = self.league.my_match(day) if kind else None
        if match is None:
            return None
        abroad = country_of(match["city"]) != self.save["country"]
        if kind == "away" and (match["away"] != self.club or abroad):
            return None
        if kind == "abroad" and not abroad:
            return None
        if kind == "derby" and not match.get("derby"):
            return None
        return match

    def mission_deadline(self, mission):
        """The minute of the match day when the chance is gone."""
        if mission["match"] == "clash":
            return max(meet["end"] for meet in MEETUPS)
        return KICKOFF + MATCH_LENGTH + 2           # just after the final whistle

    def next_mission_match(self, mission, after_day):
        """Text for the next match that counts for this mission, or None."""
        for day in range(after_day, after_day + 40):
            match = self.mission_match(mission, day)
            if match and (day > self.clock.day or self.clock.minute <= self.mission_deadline(mission)) \
                    and self.save.get("mission_failed_day") != day:
                when = "TODAY" if day == self.clock.day else f"DAY {day}"
                return f"{when}, {CLUBS[match['home']]['short']} - {CLUBS[match['away']]['short']} " \
                       f"IN {CITIES[match['city']]['name']}"
        return None

    def check_matchday_mission(self, reason=None, hours_lost=0):
        """
        A matchday mission fails when its match is over and you didn't do it,
        or when you lose the match day in a cell or a hospital bed (reason
        "busted" / "hospital", hours_lost: how long you are away).
        """
        mission = self.story.current()
        if not mission or not mission.get("match"):
            return
        today = self.clock.day
        checks = [(today, self.clock.minute)]
        if reason is None and self.save.get("mission_checked_day", today) < today:
            checks.insert(0, (today - 1, 24 * 60))       # the clock jumped over midnight (sleep, travel)
        self.save["mission_checked_day"] = today
        for day, minute in checks:
            if self._mission_failed_on(mission, day, minute, reason, hours_lost):
                return

    def _mission_failed_on(self, mission, day, minute, reason, hours_lost):
        """check_matchday_mission for one day. Returns True if the mission failed."""
        if self.save.get("mission_failed_day") == day or not self.mission_match(mission, day):
            return False
        # Only a match day that began after you got the mission counts
        if self.save.get("mission_since", 0) > day * 24 * 60 + STADIUM_OPENS - 120:
            return False
        deadline = self.mission_deadline(mission)
        if reason is None:
            if minute <= deadline:
                return False
            reason = "clash" if mission["match"] == "clash" else "missed"
        elif minute > deadline or minute + hours_lost * 60 <= STADIUM_OPENS - 60:
            return False                             # it didn't cost you the match
        self.story.fail(day)
        chance = self.next_mission_match(mission, day + 1)
        text = FAIL_REASONS[reason] + " Try again at the next match" + (f": {chance}." if chance else ".")
        self.banner = ["MISSION FAILED", mission["title"], RED, 3.5]
        self.popups.append(("MISSION FAILED: " + mission["title"], text, RED))
        return True

    def show_mission(self):
        mission = self.story.current()
        if mission:
            text = self.story.text()
            if mission.get("match"):
                chance = self.next_mission_match(mission, self.clock.day)
                if chance:
                    text += " NEXT CHANCE: " + chance
            self.popups.append((self.story.sender() + ": " + mission["title"], text, GOLD))
        else:
            self.popups.append(("THE END?", self.story.text(), GOLD))

    def mission_target(self):
        """The point the arrow points at, or None."""
        mission = self.story.current()
        if not mission or not mission["target"] or not self.scene.is_city:
            return None
        target = mission["target"]
        if target == "stadium":
            building = self.city.stadium
        elif target == "pub":
            building = self.city.building_of("pub", self.club)
        elif target == "work":
            building = self.job_building()
        elif target == "rival":
            # Their pub is in their streets. Not in this city: go to the station and travel
            building = self.city.building_of("pub", CLUBS[self.club]["rival"]) or self.city.building_of("station")
        else:
            building = self.city.building_of(target)
        if building is None:
            return None
        return tile_center(building["front"])

    def mission_target_any(self):
        scene, self.scene = self.scene, self.city
        try:
            return self.mission_target()
        finally:
            self.scene = scene

    def write_back(self):
        """Copy everything into the save and write it to disk."""
        save, player = self.save, self.player
        save["money"], save["rep"] = player.money, player.rep
        save["hp"] = player.hp if player.alive else player.max_hp
        save["weapons"], save["items"], save["stock"] = player.weapons, player.items, player.stock
        save["show_colors"] = player.show_colors
        save["day"], save["minute"] = self.clock.day, self.clock.minute
        save["league"] = self.league.save_data()
        for car in self.city.vehicles:
            if car.owner == "player" and save["car"]:
                save["car"]["hp"] = car.hp
        write_save(save)

    # ── Knocked out, busted ───────────────────────────────────────────────────

    def wake_in_hospital(self):
        self.check_matchday_mission("hospital", 6)
        player = self.player
        bill = self.price(HOSPITAL_BILL)
        player.money = max(0, player.money - bill)
        self.respawn("hospital", 6)
        self.save["stats"]["hospital"] += 1
        self.popups.append(("HOSPITAL", f"You were knocked out. The doctors patched you up. "
                            f"The bill: {ui.money(bill)}.", RED))

    def busted(self):
        self.check_matchday_mission("busted", 8)
        player = self.player
        fine = self.price(FINE_PER_STAR * max(1, self.crime.stars))
        player.money = max(0, player.money - fine)
        lost = [w for w in player.weapons if WEAPONS[w]["illegal"]]
        for weapon in lost:
            del player.weapons[weapon]
        had_stock = any(player.stock.values())
        player.stock = {}
        player.weapon = "fists" if player.weapon not in player.weapons else player.weapon
        self.save["stats"]["arrests"] += 1
        text = f"A night in the cell and a fine of {ui.money(fine)}."
        if lost or had_stock:
            text += " They took your " + ("weapons and " if lost else "") + ("stock." if had_stock else "weapons.")
        self.popups.append(("BUSTED", text, BLUE))
        self.after_fade = lambda: self.respawn("police", 8)
        self.darkness = 0.5

    def respawn(self, style, hours):
        """Start again in front of the hospital or the police station."""
        player = self.player
        if player.in_car:
            self.get_out()
        for friend in self.crew:
            friend.leader = None
        self.crew = []
        building = self.city.building_of(style)
        if self.scene is not self.city:
            self.scene, self.building, self.stadium = self.city, None, None
        self.crime.clear()
        self.followers = []
        self.clock.advance(hours * 60)
        player.alive = True
        player.hp = player.max_hp
        player.stamina = player.max_stamina
        player.heat = 0.0
        player.attack, player.stun_timer = None, 0.0
        self.death_timer = 0.0
        self.city.npcs = [n for n in self.city.npcs if not n.is_cop or n.patrol]
        self.place_player(tile_center(building["front"]), "down")
        self.effects.clear()
        self.cam_x, self.cam_y = self.camera_goal()
        self.write_back()

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw(self):
        canvas = self.display.canvas
        shake_x, shake_y = self.effects.shake_offset() if self.options["screen_shake"] else (0, 0)
        # The screen shows whole pixels, so the camera must be a whole number.
        # It is placed a fixed whole number of pixels away from the player
        # (`cam_hold`), and that number only changes when the real distance
        # moved a full pixel away from it. Rounding the distance every frame
        # made it flip between two numbers while walking: the screen shook.
        # At the edge of the map the camera stands still: then it is simply rounded.
        camera = []
        for axis, (p, cam, (lo, hi)) in enumerate(zip(self.player_point(), (self.cam_x, self.cam_y),
                                                      self.camera_limits())):
            hold = self.cam_hold
            if abs((p - cam) - hold[axis]) > 0.8:
                hold[axis] = round(p - cam)
            whole = round(p) - hold[axis]
            if cam < lo + 0.5 or cam > hi - 0.5 or not lo <= whole <= hi:
                whole = round(max(lo, min(cam, hi)))
                hold[axis] = round(p) - whole
            camera.append(whole)
        cam_x, cam_y = camera[0] + shake_x, camera[1] + shake_y
        self.view_x, self.view_y = cam_x, cam_y
        scene = self.scene

        canvas.fill((0, 0, 0))
        scene.draw_ground(canvas, cam_x, cam_y, self.time)
        self.effects.draw_ground(canvas, cam_x, cam_y)
        self.draw_standing_things(canvas, cam_x, cam_y)
        if self.stadium is scene:
            scene.draw_lights(canvas, cam_x, cam_y, self.time)
        self.effects.draw(canvas, cam_x, cam_y)
        if scene.is_city:
            self.draw_night(canvas, cam_x, cam_y)
        ui.draw_hurt(canvas, self.hurt)
        self.draw_hud(canvas, cam_x, cam_y)

        if self.darkness > 0:
            veil = pygame.Surface(canvas.get_size())
            veil.set_alpha(int(255 * self.darkness))
            canvas.blit(veil, (0, 0))

    def draw_standing_things(self, canvas, cam_x, cam_y):
        """
        Trees, furniture, cars and people, from back to front. Whoever stands
        lower on the screen is closer to us, so they're drawn last.
        """
        scene = self.scene
        view = pygame.Rect(cam_x - 40, cam_y - 40, RENDER_WIDTH + 80, RENDER_HEIGHT + 100)
        things = []
        sprites = scene.sprites_near(view) if scene.is_city else scene.sprites
        for foot, image, x, y in sprites:
            if -64 < x - cam_x < RENDER_WIDTH + 8 and -80 < y - cam_y < RENDER_HEIGHT + 8:
                things.append((foot, 0, image, (x - cam_x, y - cam_y)))
        if scene is self.stadium:
            things.extend(scene.crowd_things(view))         # the packed curva
        if scene.is_city:
            signal = load_image("city", "signal")
            for x, y, axis in scene.signals:
                if view.collidepoint(x, y):
                    things.append((y, 1, ("signal", axis, signal), (x - cam_x, y - cam_y)))
            for car in scene.vehicles:
                if view.collidepoint(car.x, car.y):
                    things.append((car.y + 4, 2, car, None))
        people = scene.npcs + ([self.player] if not self.player.in_car else [])
        for person in people:
            if view.collidepoint(person.x, person.y):
                things.append((person.y, 3, person, None))
        for _, kind, thing, pos in sorted(things, key=lambda t: (t[0], t[1])):
            if kind == 0:
                canvas.blit(thing, pos)
            elif kind == 1:
                _, axis, image = thing
                x, y = round(pos[0]), round(pos[1])
                canvas.blit(image, (x - image.get_width() // 2, y - image.get_height()))
                color = {"red": (240, 60, 60), "yellow": (250, 200, 60), "green": (80, 230, 110)}[
                    self.lights.color(axis)]
                canvas.fill(color, (x - 1, y - image.get_height() + 2, 3, 3))
            elif kind == 2:
                thing.draw(canvas, cam_x, cam_y, self.time)
            else:
                thing.draw(canvas, cam_x, cam_y)

    def draw_night(self, canvas, cam_x, cam_y):
        minute = self.clock.minute
        if not is_night(minute) and 400 < minute < 1110:
            return
        lights = []
        for x, y in self.city.lamps:
            if -60 < x - cam_x < RENDER_WIDTH + 60 and -60 < y - cam_y < RENDER_HEIGHT + 60:
                lights.append((x - cam_x, y - cam_y + 10, 38, (255, 214, 150)))
        for car in self.city.vehicles:
            if car.driver and -60 < car.x - cam_x < RENDER_WIDTH + 60 and -60 < car.y - cam_y < RENDER_HEIGHT + 60:
                hx, hy = car.light_spots()
                lights.append((hx - cam_x, hy - cam_y, 26, (255, 240, 200)))
                lights.append((car.x - cam_x, car.y - cam_y, 14, (120, 110, 100)))
                if car.kind == "police":
                    color = (90, 120, 255) if int(self.time * 6) % 2 else (255, 80, 80)
                    lights.append((car.x - cam_x, car.y - cam_y, 30, color))
        for flash in self.effects.flashes:
            lights.append((flash["x"] - cam_x, flash["y"] - cam_y, 60, (255, 190, 120)))
        for burner in self.effects.burners:
            if burner["color"] is None:
                lights.append((burner["x"] - cam_x, burner["y"] - cam_y - 8, 50, (255, 110, 70)))
        px, py = self.player_point()
        lights.append((px - cam_x, py - cam_y - 8, 22, (90, 80, 90)))     # you can always see yourself
        self.lighting.draw(canvas, minute, lights)

    def draw_hud(self, canvas, cam_x, cam_y):
        player = self.player
        ui.draw_hud(canvas, self)
        mission = self.story.current()
        if mission:
            ui.draw_objective(canvas, mission["title"], "", self.story.progress_text())
        if self.scene.is_city:
            markers = []
            target = self.mission_target()
            if target:
                markers.append((*target, GOLD, True))
                ui.draw_arrow(canvas, target[0] - cam_x, target[1] - cam_y - 8, GOLD, self.time,
                              TARGET_NAMES.get(mission["target"]))
            clash = self.population.clash_info()
            if clash:
                markers.append((*clash[0], RED, True))
                if not target:
                    ui.draw_arrow(canvas, clash[0][0] - cam_x, clash[0][1] - cam_y, RED, self.time, "CLASH")
            if self.waypoint:
                wx, wy, label = self.waypoint
                markers.append((wx, wy, CYAN, True))
                ui.draw_arrow(canvas, wx - cam_x, wy - cam_y, CYAN, self.time,
                              None if target or clash else label[:14])
            home = self.home_building()
            if home:
                markers.append((*tile_center(home["front"]), GREEN, False))
            for npc in self.scene.npcs:
                if npc.is_cop and npc.alive and self.crime.stars:
                    markers.append((npc.x, npc.y, BLUE, False))
            for car in self.crime.police_cars:
                markers.append((car.x, car.y, BLUE, True))
            ui.draw_minimap(canvas, self.city, self.player_point(), markers, self.time,
                            self.city.zone_picture())
        if self.building and self.building.get("job") and self.work_state()[0] == "open":
            desk = min(tile for tile, spot in self.scene.spots.items() if spot["type"] == "shift")
            x, y = tile_center(desk)
            sx, sy = x + 8 - cam_x, y - cam_y
            ui.draw_arrow(canvas, sx, sy, GOLD, self.time)
            draw_text(canvas, "YOUR DESK", sx, sy - 38, GOLD, align="center", shadow=INK)
        if self.stadium is self.scene:
            ui.draw_atmosphere(canvas, self.league.atmosphere, self.time)
        action = self.nearby() if player.alive and not self.after_fade else None
        if action:
            ui.draw_prompt(canvas, action[0])
        if self.message_timer > 0:
            ui.draw_message(canvas, self.message)
        if not player.alive:
            ui.draw_big_text(canvas, "KNOCKED OUT", RED)
        elif self.banner:
            ui.draw_banner(canvas, *self.banner)
        if self.options["show_fps"]:
            draw_text(canvas, f"{self.display.clock.get_fps():.0f} FPS", 5, 48, CREAM, shadow=INK)
