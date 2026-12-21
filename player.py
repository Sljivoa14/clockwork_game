"""
player.py
---------
The player: keyboard movement with sprinting, fighting, and everything you
carry: money, weapons, ultras gear and stock to sell. Walking physics come
from actor.py, the rules of a fight from combat.py.

Fighting:
    light attack   SPACE / left click. Tap again while the last swing ends
                   for a COMBO (jab, jab, FINISHER with fists)
    heavy attack   F / right click: a kick, or a power swing with a weapon.
                   Slow to start, but it breaks blocks
    block / parry  hold Q. Start blocking just before a hit lands: PARRY
    dodge          C: a roll, nothing can hit you
Pressing attack a moment too early still works: it waits until you're ready.
"""

import math

import pygame

from actor import Actor
import combat
from data.economy import ITEMS, DEALING
from data.weapons import WEAPONS, WEAPON_ORDER, DODGE, COMBO_WINDOW, INPUT_BUFFER, HEAVY_ACTIVE
from settings import (
    FPS, INK, PLAYER_SPEED, SPRINT_MULTIPLIER, STAMINA_DRAIN, STAMINA_REGEN, RANKS,
)
from sprites import load_image, blit_rotated

ANGLES = {"right": 0, "up": 90, "left": 180, "down": -90}


class Player(Actor):
    def __init__(self, x, y, character, save):
        super().__init__(x, y, character["id"])
        self.character = character
        self.skin = character["look"]["skin"]
        bare = character["look"].get("sleeves") == "short"
        self.sleeve = self.skin if bare else character["look"]["jacket"]
        self.power = character.get("power", 1.0)     # how hard you hit

        # --- Health and stamina ---
        self.max_hp = character["hp"]
        self.hp = max(1, min(self.max_hp, save.get("hp", self.max_hp)))
        self.max_stamina = self.stamina = character["stamina"]
        self.exhausted = False     # True after running out, until half recovered
        self.sprinting = False

        # --- What you carry (copied back into the save by game.py) ---
        self.money = save["money"]
        self.rep = save["rep"]
        self.weapons = dict(save["weapons"])       # weapon id -> hits left (None = forever)
        self.weapon = "fists"
        self.items = dict(save["items"])           # item id -> how many
        self.stock = dict(save["stock"])           # product id -> how many
        self.show_colors = save.get("show_colors", True)
        self.in_car = None
        self.heat = 0.0                            # dealing heat, 0 to 100
        self.club_colors = None                    # set by game.py: your scarf's colors
        self.can_parry = True
        self.combo_step = 0                        # which hit of the combo comes next
        self.combo_timer = 0.0                     # > 0: the next light attack continues the combo
        self.buffered, self.buffer_timer = None, 0.0   # an attack pressed a bit too early

    # ── Input & update ────────────────────────────────────────────────────────

    def handle_input(self, keys, dt, world):
        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1
        moving = dx != 0 or dy != 0
        self.blocking = bool(keys[pygame.K_q]) and self.stamina > 0 and self.stun_timer <= 0

        # Walking diagonally keeps the direction you already had
        if not self.blocking and self.dodge_timer <= 0 and not self.attack:
            if dx and not dy:
                self.facing = "right" if dx > 0 else "left"
            elif dy and not dx:
                self.facing = "down" if dy > 0 else "up"
            elif moving:
                kept = {"right": dx > 0, "left": dx < 0, "down": dy > 0, "up": dy < 0}
                if not kept[self.facing]:
                    self.facing = "right" if dx > 0 else "left"

        wants_sprint = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        self._update_stamina(moving and wants_sprint and not self.blocking, dt)

        speed = PLAYER_SPEED * FPS * self.character["speed"]
        if self.sprinting:
            speed *= SPRINT_MULTIPLIER
        if self.attack or self.blocking:
            speed *= 0.45                      # you can't run and swing
        if self.stun_timer > 0:
            speed *= 0.3
        length = math.hypot(dx, dy) or 1       # diagonals aren't faster
        if self.dodge_timer <= 0:              # a roll keeps its own speed
            self.steer(dx / length * speed, dy / length * speed, dt)
        self.move(dt, world)
        self.heat = max(0.0, self.heat - DEALING["heat_decay"] * dt)
        # Combos and attacks pressed a little too early
        self.combo_timer = max(0.0, self.combo_timer - dt)
        if self.stun_timer > 0:
            self.combo_timer = 0.0
        if self.buffered:
            self.buffer_timer -= dt
            if self.buffer_timer <= 0:
                self.buffered = None
            elif self.attack_cooldown <= 0 and self.stun_timer <= 0:
                kind, self.buffered = self.buffered, None
                self.try_attack() if kind == "light" else self.try_heavy()

    def _update_stamina(self, wants_sprint, dt):
        self.sprinting = wants_sprint and not self.exhausted
        if self.sprinting:
            self.stamina = max(0, self.stamina - STAMINA_DRAIN * dt)
            if self.stamina == 0:
                self.exhausted = True
        elif not self.blocking:
            self.stamina = min(self.max_stamina, self.stamina + STAMINA_REGEN * dt)
            if self.stamina >= self.max_stamina / 2:
                self.exhausted = False

    # ── Fighting ──────────────────────────────────────────────────────────────

    def try_attack(self):
        """SPACE: a light attack. In time after the last one: the next hit of the combo."""
        step = self.combo_step + 1 if self.combo_timer > 0 else 0
        move = combat.light_move(self.weapon, step)
        return self._start(move, "light")

    def try_heavy(self):
        """F: a kick, or a power swing with your weapon. Breaks blocks."""
        return self._start(combat.heavy_move(self.weapon), "heavy")

    def _start(self, move, kind):
        if self.blocking or self.stamina < move["stamina"] / 2:
            return False
        if self.attack_cooldown > 0 or self.stun_timer > 0 or self.dodge_timer > 0:
            self.buffered, self.buffer_timer = kind, INPUT_BUFFER   # do it as soon as you can
            return False
        if not combat.start_move(self, move):
            return False
        self.stamina = max(0, self.stamina - move["stamina"])
        if kind == "light" and not move["finisher"]:
            self.combo_step = move["step"]
            self.combo_timer = move["cooldown"] + COMBO_WINDOW
        else:
            self.combo_step, self.combo_timer = 0, 0.0
        return True

    def try_dodge(self, keys):
        """C: a quick roll in the direction you walk (or backwards)."""
        if self.dodge_timer > 0 or self.stamina < DODGE["stamina"] or self.stun_timer > 0:
            return False
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        if dx == 0 and dy == 0:
            fx, fy = self.facing_vector()
            dx, dy = -fx, -fy                      # step back
        length = math.hypot(dx, dy)
        self.vx, self.vy = dx / length * DODGE["speed"], dy / length * DODGE["speed"]
        self.dodge_timer = DODGE["time"]
        self.attack = None
        self.combo_timer = 0.0
        self.stamina -= DODGE["stamina"]
        return True

    def damage_of(self, move):
        return round(move["damage"] * self.power)

    def used_weapon(self):
        """
        A swing hit someone: weapons that wear out lose a hit.
        Returns the id of the weapon if it just broke.
        """
        if self.attack is None or self.attack["name"] == "KICK":
            return None
        hits = self.weapons.get(self.weapon)
        if hits is None:
            return None
        hits -= 1
        if hits <= 0:
            broken = self.weapon
            del self.weapons[broken]
            self.weapon = "fists"
            return broken
        self.weapons[self.weapon] = hits
        return None

    def owned_weapons(self):
        return ["fists"] + [w for w in WEAPON_ORDER if w in self.weapons]

    def switch_weapon(self, number):
        """Keys 1-6: fists and then every weapon you own, in shop order."""
        owned = self.owned_weapons()
        if number - 1 < len(owned):
            self.weapon = owned[number - 1]
            self.attack = None

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)
        self.hit_flash_timer = 0.12
        if self.hp == 0:
            self.alive = False

    # ── Things you carry ──────────────────────────────────────────────────────

    def has(self, item, amount=1):
        return self.items.get(item, 0) >= amount

    def add_item(self, item, amount=1):
        """Returns False if you can't carry more."""
        if self.items.get(item, 0) + amount > ITEMS[item]["max"]:
            return False
        self.items[item] = self.items.get(item, 0) + amount
        return True

    def use_item(self, item):
        if not self.has(item):
            return False
        self.items[item] -= 1
        return True

    def add_stock(self, product, amount):
        if self.stock.get(product, 0) + amount > DEALING["max_stock"]:
            return False
        self.stock[product] = self.stock.get(product, 0) + amount
        return True

    def wearing_colors(self):
        return self.has("scarf") and self.show_colors and self.in_car is None

    def rank(self):
        """(rank number, rank name, respect needed for the next rank or None)."""
        number = 0
        for i, (needed, _) in enumerate(RANKS):
            if self.rep >= needed:
                number = i
        following = RANKS[number + 1][0] if number + 1 < len(RANKS) else None
        return number, RANKS[number][1], following

    def crew_size(self):
        """How many friends follow you: more with a higher rank."""
        return min(5, self.rank()[0] + 1)

    # ── Drawing ───────────────────────────────────────────────────────────────

    def _hand_pose(self):
        """
        Where the weapon hand is (measured from the feet) and how the weapon
        is turned. Returns (shoulder, hand, angle).
        """
        dir_x, dir_y = self.facing_vector()
        angle = ANGLES[self.facing]
        shoulder = {"right": (-1, -11), "left": (0, -11),
                    "down": (-6, -11), "up": (5, -11)}[self.facing]
        hand = {"right": (3, -6), "left": (-4, -6),
                "down": (-7, -5), "up": (6, -8)}[self.facing]
        side = -1 if self.facing in ("left", "up") else 1
        long_weapon = WEAPONS[self.weapon]["reach"] > 16
        rest = 55 if long_weapon else 15                 # bats rest on the shoulder
        if self.blocking:
            return shoulder, (hand[0] + dir_x * 3, hand[1] - 4), angle + 80 * side
        if not self.attack or self.attack["name"] == "KICK":
            return shoulder, hand, angle + rest * side
        # Swing: the hand moves forward and back, the weapon sweeps through
        progress = 1 - self.attack_timer / self.attack["swing"]
        if self.attack.get("heavy"):
            start = HEAVY_ACTIVE[0]
            if progress < start:                         # winding up: the weapon goes far back
                pull = progress / start
                return shoulder, (hand[0] - dir_x * 3 * pull, hand[1] - 4 * pull - (2 if dir_x else 0)), \
                    angle + (100 + 50 * pull) * side
            progress = (progress - start) / (1 - start)
        thrust = math.sin(progress * math.pi) * 6
        lift = 5 if dir_x else 0
        hand = (hand[0] + dir_x * thrust, hand[1] + dir_y * thrust - lift * math.sin(progress * math.pi))
        if self.facing == "down":
            hand = (hand[0] + thrust * 0.5, hand[1])
        sweep = (100 - 170 * progress) if long_weapon else (65 - 110 * progress)
        return shoulder, hand, angle + sweep * side

    def _draw_weapon_arm(self, surface, sx, sy):
        shoulder, hand, angle = self._hand_pose()
        start = (sx + shoulder[0], sy + shoulder[1])
        end = (round(sx + hand[0]), round(sy + hand[1]))
        # The arm: a thick dark line with a thinner colored line on top
        pygame.draw.line(surface, INK, start, end, 5)
        pygame.draw.line(surface, self.sleeve, start, end, 3)
        pygame.draw.rect(surface, INK, (end[0] - 2, end[1] - 2, 5, 5))
        weapon = WEAPONS[self.weapon]
        image, pivot = load_image("items", weapon["image"]), weapon["grip"]
        if self.facing == "left":              # mirror it, so it isn't upside down
            image = pygame.transform.flip(image, False, True)
            pivot = (pivot[0], image.get_height() - pivot[1])
        blit_rotated(surface, image, end, pivot, angle)
        # The fingers go around the handle
        pygame.draw.rect(surface, self.skin, (end[0] - 1, end[1] - 1, 3, 3))

    def draw(self, surface, camera_x, camera_y):
        if self.in_car:
            return
        # The scarf shows once you bought it (X hides it)
        self.scarf = self.club_colors if self.wearing_colors() else None
        sx, sy = round(self.x - camera_x), round(self.y - camera_y)
        self.draw_shadow(surface, sx, sy)
        sx += self.wobble()
        armed = WEAPONS[self.weapon]["image"] is not None
        if armed and self.facing == "up":
            self._draw_weapon_arm(surface, sx, sy)
        image = self.current_frame(armed)
        if self.dodge_timer > 0:                     # a quick roll: see-through
            image = image.copy()
            image.set_alpha(150)
        surface.blit(image, (sx - 8, sy - 22))
        self.draw_scarf(surface, sx, sy)
        if armed and self.facing != "up":
            self._draw_weapon_arm(surface, sx, sy)
        if not armed or (self.attack and self.attack["name"] == "KICK"):
            self.draw_fist(surface, sx, sy, self.skin)
        if combat.winding_up(self) and int(self.attack_timer * 20) % 2:   # gathering power
            dx, dy = self.facing_vector()
            surface.fill((255, 250, 220), (sx + dx * 7 - 1, sy - 12 + dy * 3, 2, 2))
        if self.blocking and not armed:              # fists up
            dx, _ = self.facing_vector()
            for side in (-3, 2):
                surface.fill(INK, (sx + side + dx * 3 - 1, sy - 15, 4, 4))
                surface.fill(self.skin, (sx + side + dx * 3, sy - 14, 2, 2))
