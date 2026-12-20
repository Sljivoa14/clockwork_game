"""
game.py
-------
One playthrough, from the first step until game over:

    while playing:
        1. handle input/events
        2. update everything
        3. draw everything

The "scene" is the place you are in right now: the city (world.py) or a
room (interior.py). Only that place moves; the other ones wait for you.
"""

import math
import random

import pygame

from characters import CIVILIANS, get_playable
from cop import Cop
from effects import Effects
from interior import Interior
from menu import QuitGame, pause_menu, game_over_screen
from npc import NPC, tile_center
from options import DAMAGE_MULTIPLIER
from pixelfont import draw_text
from player import Player
import ui
from settings import (
    FPS, MAX_DT, TILE_SIZE, RENDER_WIDTH, RENDER_HEIGHT, CAMERA_SMOOTHNESS,
    NPC_COUNT, NPC_CONTACT_DAMAGE, PANIC_RANGE,
    KNIFE_DAMAGE, KNIFE_KNOCKBACK, BULLET_DAMAGE, BULLET_KNOCKBACK,
    WANTED_MAX, WANTED_DECAY_TIME, COP_SPAWN_ON_CRIME, COP_LEAVE_DISTANCE,
    COP_SPAWN_MAX_STEPS, COP_FOLLOW_STEPS, COP_SPEED,
    MONEY_SPAWN_CHANCE_PER_SECOND, MONEY_PICKUP_SIZE, MONEY_VALUE,
    XP_PER_KILL, XP_PER_PICKUP, REST_COOLDOWN, MEAL_PRICE, MEAL_HEAL,
    CREAM, GOLD, GREEN, RED,
)
from sprites import load_image
from world import World, ROAD, SIDEWALK, BUILDING_STYLES

MESSAGE_TIME = 3.0
FADE_TIME = 0.22            # seconds to fade to black at a door
PERSONAL_SPACE = 10         # pixels people keep between each other


class Game:
    def __init__(self, display, options):
        self.display = display
        self.options = options
        self.rng = random.Random()

        self.world = World()
        self.rooms = {}                 # building number -> Interior
        self.scene = self.world
        self.building = None            # the building we're inside of
        self.building_front = None      # the door we came out of last

        start = self.world.random_tile(random.Random(1), {SIDEWALK})
        self.player = Player(*tile_center(start), get_playable(options["character"]))
        for _ in range(NPC_COUNT):
            tile = self.world.random_tile(self.rng, {SIDEWALK})
            self.world.npcs.append(NPC(tile, self.rng.choice(CIVILIANS)["id"], self.rng))

        self.effects = Effects()
        self.pickups = []               # money lying on the street
        self.followers = []             # cops on their way through a door
        self.wanted_level = 0           # 0-5 stars
        self.wanted_decay_timer = 0.0   # counts up; resets with every crime
        self.message, self.message_timer = "", 0.0
        self.darkness = 1.0             # 1 = black screen, 0 = clear
        self.after_fade = None          # what to do once the screen is black
        self.stay_dark = 0.0            # seconds to keep it black
        self.hurt = 0.0                 # red glow when you get hit
        self.death_timer = 0.0
        self.time = 0.0
        self.cam_x, self.cam_y = self.camera_goal()

    # ── The main loop ─────────────────────────────────────────────────────────

    def run(self):
        """Returns "restart" or "menu"."""
        while True:
            # Cap dt so a lag spike can't make everything jump
            dt = min(self.display.clock.tick(FPS) / 1000, MAX_DT)
            self.time += dt
            if self.handle_events() == "menu":
                return "menu"

            if self.after_fade:
                self.update_fade(dt)
            else:
                self.darkness = max(0, self.darkness - dt / FADE_TIME)
                self.update(dt)
            self.draw()
            self.display.show()

            if self.death_timer > 1.4:
                return game_over_screen(self.display, self.player)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise QuitGame
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                choice = pause_menu(self.display, self.options)
                self.display.clock.tick()        # forget the time spent in the menu
                if choice == "menu":
                    return "menu"
            elif self.after_fade or not self.player.alive:
                continue
            elif event.key == pygame.K_SPACE:
                self.player.try_attack()
            elif event.key == pygame.K_f:
                self.shoot()
            elif event.key == pygame.K_1:
                self.player.switch_weapon("knife")
            elif event.key == pygame.K_2:
                self.player.switch_weapon("gun")
            elif event.key == pygame.K_3:
                self.player.switch_weapon(None)
            elif event.key == pygame.K_e:
                self.interact()
        return None

    def update(self, dt):
        player, scene = self.player, self.scene
        if player.alive:
            player.handle_input(pygame.key.get_pressed(), dt, scene)
            self.check_knife()
            self.check_bullets()
            if player.sprinting and self.rng.random() < 8 * dt:      # dust
                self.effects.burst(player.x, player.y, (206, 196, 180), 2, 18, life=0.35)
        else:
            self.death_timer += dt

        for npc in scene.npcs:
            npc.update(dt, scene, player, self.wanted_level)
            if npc.wants_to_damage_player and player.alive:
                self.hurt_player(npc)
        self.keep_distance()
        scene.npcs = [n for n in scene.npcs if n.alive and not self.is_leaving(n)]

        self.update_followers(dt)
        self.update_wanted(dt)
        if scene is self.world:
            self.update_money(dt)
        self.effects.update(dt)
        self.hurt = max(0, self.hurt - 2.5 * dt)
        if self.message_timer > 0:
            self.message_timer -= dt

        # The camera glides after the player instead of being glued to them
        goal_x, goal_y = self.camera_goal()
        blend = 1 - math.exp(-CAMERA_SMOOTHNESS * dt)
        self.cam_x += (goal_x - self.cam_x) * blend
        self.cam_y += (goal_y - self.cam_y) * blend

    def camera_goal(self):
        """The camera position that centers the player, but stays on the map."""
        def along(position, view, size):
            if size < view:                      # small room: center the room
                return (size - view) / 2
            return max(0, min(position - view / 2, size - view))
        return (along(self.player.x, RENDER_WIDTH, self.scene.pixel_width()),
                along(self.player.y - 8, RENDER_HEIGHT, self.scene.pixel_height()))

    def say(self, message):
        self.message, self.message_timer = message, MESSAGE_TIME

    def keep_distance(self):
        """Gently move people apart when they stand on top of each other."""
        people = self.scene.npcs + ([self.player] if self.player.alive else [])
        for i, a in enumerate(people):
            for b in people[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                if abs(dx) >= PERSONAL_SPACE or abs(dy) >= PERSONAL_SPACE:
                    continue
                distance = math.hypot(dx, dy)
                if distance >= PERSONAL_SPACE:
                    continue
                if distance < 0.01:
                    dx, dy, distance = 1, 0, 1
                shift = (PERSONAL_SPACE - distance) * 0.15 / distance
                for person, sign in ((a, -1), (b, 1)):
                    person.move_by(dx * shift * sign, 0, self.scene)
                    person.move_by(0, dy * shift * sign, self.scene)

    # ── Fighting ──────────────────────────────────────────────────────────────

    def shoot(self):
        if self.player.try_shoot():
            x, y = self.player.muzzle()
            self.effects.muzzle_flash(x, y)
            self.effects.burst(x, y, (236, 190, 90), 1, 40)          # empty shell
            self.effects.add_shake(1.6)
            self.scare_people()

    def check_knife(self):
        player = self.player
        if not player.is_attacking:
            return
        area = player.get_attack_rect()
        for npc in self.scene.npcs:
            # Each swing can hit the same NPC only once
            if npc.alive and npc not in player.hit_this_swing and area.colliderect(npc.hit_rect()):
                player.hit_this_swing.append(npc)
                direction = (npc.x - player.x, npc.y - player.y)
                self.hit_npc(npc, KNIFE_DAMAGE, direction, KNIFE_KNOCKBACK)

    def check_bullets(self):
        for bullet in self.player.bullets:
            line = bullet.get_rect()
            # When a bullet passes several people, it hits the first one
            hit = [n for n in self.scene.npcs if n.alive and line.colliderect(n.hit_rect())]
            if hit:
                first = min(hit, key=lambda n: abs(n.x - bullet.prev_x) + abs(n.y - bullet.prev_y))
                bullet.alive = False
                self.hit_npc(first, BULLET_DAMAGE, (bullet.dx, bullet.dy), BULLET_KNOCKBACK)
            elif bullet.hit_wall:
                bullet.hit_wall = False
                self.effects.burst(bullet.x + bullet.draw_x, bullet.y + bullet.draw_y,
                                   (230, 216, 190), 5, 50, (-bullet.dx * 0.5, -bullet.dy * 0.5))
        self.player.bullets = [b for b in self.player.bullets if b.alive]

    def hit_npc(self, npc, damage, direction, strength):
        npc.take_hit(damage)
        npc.push(*direction, strength)
        length = math.hypot(*direction) or 1
        spray = (direction[0] / length * 0.6, direction[1] / length * 0.6)
        self.effects.burst(npc.x, npc.y - 10, RED, 8, 70, spray)
        self.effects.add_shake(2)
        # XP only for a kill, but every hit alerts the cops
        if not npc.alive:
            self.effects.fall_over(npc, direction[0])
            self.gain_xp(XP_PER_KILL, npc.x, npc.y - 20)
        self.commit_crime(1)
        self.scare_people()

    def hurt_player(self, npc):
        damage = max(1, round(NPC_CONTACT_DAMAGE * DAMAGE_MULTIPLIER[self.options["difficulty"]]))
        self.player.take_damage(damage)
        self.player.push(self.player.x - npc.x, self.player.y - npc.y, 90)
        self.effects.burst(self.player.x, self.player.y - 10, RED, 4, 50)
        self.effects.add_shake(2.5)
        self.hurt = 1.0
        if not self.player.alive:
            self.effects.fall_over(self.player, self.player.x - npc.x)

    def scare_people(self):
        for npc in self.scene.npcs:
            if npc.distance_to(self.player) < PANIC_RANGE:
                npc.scare()

    def gain_xp(self, amount, x, y):
        self.effects.text(x, y, f"+{amount} XP", GOLD)
        if self.player.earn_xp(amount):
            self.say(f"LEVEL UP! YOU ARE LEVEL {self.player.level}")
            self.effects.burst(self.player.x, self.player.y - 12, GOLD, 24, 90, life=0.8)

    # ── Cops and stars ────────────────────────────────────────────────────────

    def commit_crime(self, stars):
        self.wanted_level = min(WANTED_MAX, self.wanted_level + stars)
        self.wanted_decay_timer = 0.0
        # At most one living cop per wanted star
        cops = sum(1 for n in self.scene.npcs if n.is_cop and n.alive) + len(self.followers)
        for _ in range(min(COP_SPAWN_ON_CRIME, self.wanted_level - cops)):
            if self.scene is self.world:
                self.scene.npcs.append(Cop(self.find_cop_spot(), self.rng))
            else:                      # inside, they come through the door
                cop = Cop(self.scene.exit_tile, self.rng)
                self.followers.append({"cop": cop, "time": self.rng.uniform(3, 6)})

    def find_cop_spot(self):
        """A tile close to the player, but just outside the screen."""
        goal_x, goal_y = self.camera_goal()
        screen = pygame.Rect(int(goal_x), int(goal_y), RENDER_WIDTH, RENDER_HEIGHT)
        screen.inflate_ip(TILE_SIZE * 2, TILE_SIZE * 3)
        T = TILE_SIZE
        spots = [
            (x, y) for (x, y), steps in self.world.distances_to(*self.player.tile()).items()
            if steps <= COP_SPAWN_MAX_STEPS and not screen.colliderect((x * T, y * T, T, T))
        ]
        return self.rng.choice(spots) if spots else self.world.random_tile(self.rng, {SIDEWALK})

    def is_leaving(self, npc):
        """True for cops that went off screen (or out the door) after forgiving you."""
        if not npc.is_cop or self.wanted_level > 0:
            return False
        return npc.gone_home or npc.distance_to(self.player) > COP_LEAVE_DISTANCE

    def update_wanted(self, dt):
        # One star fades if you lay low long enough
        if self.wanted_level > 0:
            self.wanted_decay_timer += dt
            if self.wanted_decay_timer >= WANTED_DECAY_TIME:
                self.wanted_level -= 1
                self.wanted_decay_timer = 0.0
        if self.wanted_level == 0:
            self.followers = []

    def update_followers(self, dt):
        """Cops that saw you go through a door come after you."""
        for follower in self.followers:
            follower["time"] -= dt
            if follower["time"] <= 0:
                door = self.scene.exit_tile or self.building_front
                cop = follower["cop"]
                cop.x, cop.y = tile_center(door)
                cop.target = door
                self.scene.npcs.append(cop)
        self.followers = [f for f in self.followers if f["time"] > 0]

    # ── Doors ─────────────────────────────────────────────────────────────────

    def go_through_door(self, building):
        """Fade out, change the place, fade in. building=None means outside."""
        self.after_fade = lambda: self.change_scene(building)

    def update_fade(self, dt):
        """The game stands still while the screen goes black."""
        if self.darkness < 1:
            self.darkness = min(1, self.darkness + dt / FADE_TIME)
        elif self.stay_dark > 0:
            self.stay_dark -= dt
        else:
            action, self.after_fade = self.after_fade, None
            action()

    def change_scene(self, building):
        self.take_cops_along()
        player = self.player
        if building is None:
            self.building_front = self.building["front"]
            self.scene, self.building = self.world, None
            player.x, player.y = tile_center(self.building_front)
            player.facing = "down"
        else:
            number = building["number"]
            if number not in self.rooms:
                self.rooms[number] = Interior(building)
            self.scene, self.building = self.rooms[number], building
            player.x, player.y = tile_center(self.scene.exit_tile)
            player.facing = "up"
            self.say(self.scene.design["name"])
        player.vx = player.vy = player.push_x = player.push_y = 0
        player.bullets = []
        self.effects.clear()
        self.cam_x, self.cam_y = self.camera_goal()

    def take_cops_along(self):
        """Cops near you follow, and arrive after the time they need to walk."""
        for follower in self.followers:
            follower["time"] += 0.8
        if self.wanted_level == 0:
            return
        distances = self.scene.distances_to(*self.player.tile())
        for npc in list(self.scene.npcs):
            steps = distances.get(npc.tile(), 999)
            if npc.is_cop and steps <= COP_FOLLOW_STEPS:
                self.scene.npcs.remove(npc)
                walk_time = steps * TILE_SIZE / (COP_SPEED * FPS)
                self.followers.append({"cop": npc, "time": walk_time + 0.8})

    # ── The E key ─────────────────────────────────────────────────────────────

    def nearby(self):
        """What E would do here: (text for the prompt, function) or None."""
        tile = self.player.tile()
        if self.scene is self.world:
            building = self.world.doors.get(tile)
            if building:
                sign = BUILDING_STYLES[building["style"]]["sign"]
                return f"ENTER {sign}", lambda: self.go_through_door(building)
            return None
        if tile == self.scene.exit_tile:
            return "GO OUTSIDE", lambda: self.go_through_door(None)
        spot = self.scene.spot_near(tile)
        if spot:
            action = {"rest": self.rest, "meal": self.eat}.get(spot["type"], lambda: self.work(spot))
            return ui.prompt_for(spot), action
        return None

    def interact(self):
        found = self.nearby()
        if found:
            found[1]()

    def work(self, job):
        player = self.player
        if not player.can_do_job():
            self.say(f"TOO TIRED. WAIT {math.ceil(player.job_cooldown_timer)} SECONDS")
            return
        player.do_job(job)
        player.earn_money(job["pay"])
        self.effects.text(player.x, player.y - 26, f"+${job['pay']}", GREEN)
        self.gain_xp(job["xp"], player.x, player.y - 34)
        self.say(f"{job['name']} DONE")
        if job["wanted"]:
            self.commit_crime(job["wanted"])

    def rest(self):
        player = self.player
        if self.wanted_level > 0:
            self.say("YOU CAN'T SLEEP WHILE THE POLICE LOOK FOR YOU")
        elif player.rest_cooldown_timer > 0:
            self.say(f"NOT SLEEPY. WAIT {math.ceil(player.rest_cooldown_timer)} SECONDS")
        else:
            def wake_up():
                player.hp, player.stamina = player.max_hp, player.max_stamina
                player.rest_cooldown_timer = REST_COOLDOWN
                self.say("YOU SLEPT WELL")
            self.after_fade, self.stay_dark = wake_up, 0.7

    def eat(self):
        player = self.player
        if player.hp >= player.max_hp:
            self.say("YOU ARE NOT HUNGRY")
        elif player.money < MEAL_PRICE:
            self.say("NOT ENOUGH MONEY")
        else:
            player.money -= MEAL_PRICE
            player.hp = min(player.max_hp, player.hp + MEAL_HEAL)
            self.effects.text(player.x, player.y - 26, f"+{MEAL_HEAL}", GREEN)
            self.say("DELICIOUS")

    # ── Money on the street ───────────────────────────────────────────────────

    def update_money(self, dt):
        if self.rng.random() < MONEY_SPAWN_CHANCE_PER_SECOND * dt:
            x, y = tile_center(self.world.random_tile(self.rng, {ROAD, SIDEWALK}))
            self.pickups.append({"x": x, "y": y, "value": MONEY_VALUE})

        size, left_over = MONEY_PICKUP_SIZE, []
        for pickup in self.pickups:
            area = pygame.Rect(0, 0, size, size)
            area.center = (int(pickup["x"]), int(pickup["y"]))
            if self.player.alive and area.colliderect(self.player.get_rect()):
                self.player.earn_money(pickup["value"])
                self.effects.text(pickup["x"], pickup["y"] - 12, f"+${pickup['value']}", GREEN)
                self.gain_xp(XP_PER_PICKUP, pickup["x"], pickup["y"] - 20)
            else:
                left_over.append(pickup)
        self.pickups = left_over

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw(self):
        canvas = self.display.canvas
        shake_x, shake_y = self.effects.shake_offset() if self.options["screen_shake"] else (0, 0)
        cam_x, cam_y = round(self.cam_x) + shake_x, round(self.cam_y) + shake_y

        canvas.fill((0, 0, 0))
        self.scene.draw_ground(canvas, cam_x, cam_y)
        self.effects.draw_ground(canvas, cam_x, cam_y)
        if self.scene is self.world:
            for pickup in self.pickups:
                bob = round(math.sin(self.time * 4 + pickup["x"]) * 1.5)
                canvas.blit(load_image("items", "cash"),
                            (round(pickup["x"]) - 6 - cam_x, round(pickup["y"]) - 6 - cam_y + bob))
        self.draw_standing_things(canvas, cam_x, cam_y)
        for bullet in self.player.bullets:
            bullet.draw(canvas, cam_x, cam_y)
        self.effects.draw(canvas, cam_x, cam_y)
        ui.draw_hurt(canvas, self.hurt)

        ui.draw_hud(canvas, self.player, self.wanted_level, self.time)
        nearby = self.nearby() if self.player.alive else None
        if nearby:
            ui.draw_prompt(canvas, nearby[0])
        if self.message_timer > 0:
            ui.draw_message(canvas, self.message)
        if self.options["show_fps"]:
            draw_text(canvas, f"{self.display.clock.get_fps():.0f} FPS", RENDER_WIDTH - 5, 34, CREAM, align="right")

        if self.darkness > 0:
            veil = pygame.Surface(canvas.get_size())
            veil.set_alpha(int(255 * self.darkness))
            canvas.blit(veil, (0, 0))

    def draw_standing_things(self, canvas, cam_x, cam_y):
        """
        Trees, furniture and people, from back to front. Whoever stands lower
        on the screen is closer to us, so they're drawn last.
        """
        things = []
        for foot, image, x, y in self.scene.sprites:
            if (-40 < x - cam_x < RENDER_WIDTH and -40 < y - cam_y < RENDER_HEIGHT):
                things.append((foot, image, x - cam_x, y - cam_y))
        people = self.scene.npcs + ([self.player] if self.player.alive else [])
        for person in people:
            if (-20 < person.x - cam_x < RENDER_WIDTH + 20
                    and -20 < person.y - cam_y < RENDER_HEIGHT + 40):
                things.append((person.y, person, None, None))
        for _, thing, x, y in sorted(things, key=lambda t: t[0]):
            if x is None:
                thing.draw(canvas, cam_x, cam_y)
            else:
                canvas.blit(thing, (x, y))
