"""
player.py
---------
The player: keyboard movement with sprinting, the knife, the gun, health,
money, XP and jobs. Walking physics come from actor.py.
"""

import math

import pygame

from actor import Actor
from bullet import Bullet
from settings import (
    FPS, INK, PLAYER_SPEED, SPRINT_MULTIPLIER, STAMINA_DRAIN, STAMINA_REGEN,
    ATTACK_DURATION, ATTACK_COOLDOWN, ATTACK_REACH_MELEE, GUN_COOLDOWN,
    GUN_RECOIL, XP_TO_LEVEL, JOB_COOLDOWN, ILLEGAL_JOB_COOLDOWN,
)
from sprites import load_image, blit_rotated

# For every direction you can face: which way that is, and the angle to
# turn a weapon picture by (the pictures point to the right).
DIRECTIONS = {
    "right": ((1, 0), 0),
    "up":    ((0, -1), 90),
    "left":  ((-1, 0), 180),
    "down":  ((0, 1), -90),
}


class Player(Actor):
    def __init__(self, x, y, character):
        super().__init__(x, y, character["id"])
        self.character = character
        self.skin = character["look"]["skin"]
        bare = character["look"].get("sleeves") == "short"
        self.sleeve = self.skin if bare else character["look"]["jacket"]

        # --- Health and stamina ---
        self.max_hp = self.hp = character["hp"]
        self.max_stamina = self.stamina = character["stamina"]
        self.exhausted = False     # True after running out, until half recovered
        self.sprinting = False

        # --- Weapons: None (hands free), "knife" or "gun" ---
        self.weapon = None
        self.attack_timer = 0.0
        self.attack_cooldown_timer = 0.0
        self.hit_this_swing = []   # NPCs already hit by the current swing
        self.gun_cooldown_timer = 0.0
        self.bullets = []

        # --- Progress ---
        self.money = 50
        self.xp = 0
        self.level = 1
        self.xp_to_next_level = XP_TO_LEVEL
        self.job_cooldown_timer = 0.0
        self.rest_cooldown_timer = 0.0

    # ── Input & update ────────────────────────────────────────────────────────

    def handle_input(self, keys, dt, world):
        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1
        moving = dx != 0 or dy != 0

        # Walking diagonally keeps the direction you already had
        if dx and not dy:
            self.facing = "right" if dx > 0 else "left"
        elif dy and not dx:
            self.facing = "down" if dy > 0 else "up"
        elif moving:
            kept = {"right": dx > 0, "left": dx < 0, "down": dy > 0, "up": dy < 0}
            if not kept[self.facing]:
                self.facing = "right" if dx > 0 else "left"

        wants_sprint = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        self._update_stamina(moving and wants_sprint, dt)

        speed = PLAYER_SPEED * FPS * self.character["speed"]
        if self.sprinting:
            speed *= SPRINT_MULTIPLIER
        if self.attack_timer > 0:
            speed *= 0.5                       # you can't run and stab
        length = math.hypot(dx, dy) or 1       # diagonals aren't faster
        self.steer(dx / length * speed, dy / length * speed, dt)
        self.move(dt, world)

        self.attack_timer = max(0, self.attack_timer - dt)
        self.attack_cooldown_timer = max(0, self.attack_cooldown_timer - dt)
        self.gun_cooldown_timer = max(0, self.gun_cooldown_timer - dt)
        self.job_cooldown_timer = max(0, self.job_cooldown_timer - dt)
        self.rest_cooldown_timer = max(0, self.rest_cooldown_timer - dt)

        for bullet in self.bullets:
            bullet.update(dt, world)
        self.bullets = [b for b in self.bullets if b.alive]

    def _update_stamina(self, wants_sprint, dt):
        self.sprinting = wants_sprint and not self.exhausted
        if self.sprinting:
            self.stamina = max(0, self.stamina - STAMINA_DRAIN * dt)
            if self.stamina == 0:
                self.exhausted = True
        else:
            self.stamina = min(self.max_stamina, self.stamina + STAMINA_REGEN * dt)
            if self.stamina >= self.max_stamina / 2:
                self.exhausted = False

    # ── Fighting ──────────────────────────────────────────────────────────────

    @property
    def is_attacking(self):
        return self.weapon == "knife" and self.attack_timer > 0

    def switch_weapon(self, weapon):
        if weapon != self.weapon:
            self.weapon = weapon
            self.attack_timer = 0

    def try_attack(self):
        """SPACE: stab. Draws the knife first if needed."""
        self.switch_weapon("knife")
        if self.attack_cooldown_timer > 0:
            return False
        self.attack_timer = ATTACK_DURATION
        self.attack_cooldown_timer = ATTACK_COOLDOWN
        self.hit_this_swing = []   # new swing: everyone can be hit again
        (dir_x, dir_y), _ = DIRECTIONS[self.facing]
        self.push(dir_x, dir_y, 60)            # a small lunge forward
        return True

    def try_shoot(self):
        """F: shoot. Draws the gun first if needed. Returns the bullet or None."""
        self.switch_weapon("gun")
        if self.gun_cooldown_timer > 0:
            return None
        self.gun_cooldown_timer = GUN_COOLDOWN
        (dir_x, dir_y), _ = DIRECTIONS[self.facing]
        bullet = Bullet(self.get_rect().center, (dir_x, dir_y), self.muzzle())
        self.bullets.append(bullet)
        self.push(-dir_x, -dir_y, GUN_RECOIL)
        return bullet

    def get_attack_rect(self):
        """The area the knife reaches, starting at your feet."""
        feet_x, feet_y = math.floor(self.x), math.floor(self.y)
        reach = ATTACK_REACH_MELEE
        if self.facing == "right":
            return pygame.Rect(feet_x, feet_y - 11, reach + 5, 16)
        if self.facing == "left":
            return pygame.Rect(feet_x - reach - 5, feet_y - 11, reach + 5, 16)
        if self.facing == "up":
            return pygame.Rect(feet_x - 8, feet_y - 11 - reach, 16, reach + 8)
        return pygame.Rect(feet_x - 8, feet_y - 4, 16, reach + 4)

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)
        self.hit_flash_timer = 0.12
        if self.hp == 0:
            self.alive = False

    # ── Progress ──────────────────────────────────────────────────────────────

    def earn_money(self, amount):
        self.money += amount

    def earn_xp(self, amount):
        """Returns True if you gained a level."""
        old_level = self.level
        self.xp += amount
        # Level up, and carry the leftover XP into the next level
        while self.xp >= self.xp_to_next_level:
            self.xp -= self.xp_to_next_level
            self.level += 1
        return self.level > old_level

    def can_do_job(self):
        return self.job_cooldown_timer <= 0

    def do_job(self, job):
        illegal = job["type"] == "illegal"
        self.job_cooldown_timer = ILLEGAL_JOB_COOLDOWN if illegal else JOB_COOLDOWN

    # ── Drawing ───────────────────────────────────────────────────────────────

    def _hand_pose(self):
        """
        Where the weapon hand is (measured from the feet) and how the weapon
        is turned. Returns (shoulder, hand, angle).
        """
        (dir_x, dir_y), angle = DIRECTIONS[self.facing]
        shoulder = {"right": (-1, -11), "left": (0, -11),
                    "down": (-6, -11), "up": (5, -11)}[self.facing]

        if self.weapon == "gun":
            hand = {"right": (7, -11), "left": (-8, -11),
                    "down": (-5, -5), "up": (7, -14)}[self.facing]
            # Recoil: right after a shot the gun kicks back and up
            kick = max(0, self.gun_cooldown_timer / GUN_COOLDOWN - 0.5) * 2
            hand = (hand[0] - dir_x * 3 * kick, hand[1] - dir_y * 3 * kick)
            tilt = {"right": 22, "left": -22}.get(self.facing, 0)
            return shoulder, hand, angle + tilt * kick

        hand = {"right": (3, -6), "left": (-4, -6),
                "down": (-7, -5), "up": (6, -8)}[self.facing]
        side = -1 if self.facing in ("left", "up") else 1
        if self.attack_timer <= 0:
            return shoulder, hand, angle + 15 * side
        # Stab: the hand shoots forward and comes back, the blade sweeps
        progress = 1 - self.attack_timer / ATTACK_DURATION
        thrust = math.sin(progress * math.pi) * 6
        lift = 5 if dir_x else 0
        hand = (hand[0] + dir_x * thrust, hand[1] + dir_y * thrust - lift * math.sin(progress * math.pi))
        if self.facing == "down":
            hand = (hand[0] + thrust * 0.5, hand[1])
        sweep = 65 - 110 * progress
        return shoulder, hand, angle + sweep * side

    def muzzle(self):
        """Where bullets and the muzzle flash appear, in the world."""
        (dir_x, dir_y), _ = DIRECTIONS[self.facing]
        _, hand, _ = self._hand_pose()
        lift = 3 if dir_x else 0               # the barrel sits above the grip
        return self.x + hand[0] + dir_x * 10, self.y + hand[1] + dir_y * 10 - lift

    def _draw_weapon_arm(self, surface, sx, sy):
        shoulder, hand, angle = self._hand_pose()
        start = (sx + shoulder[0], sy + shoulder[1])
        end = (round(sx + hand[0]), round(sy + hand[1]))
        # The arm: a thick dark line with a thinner colored line on top
        pygame.draw.line(surface, INK, start, end, 5)
        pygame.draw.line(surface, self.sleeve, start, end, 3)
        pygame.draw.rect(surface, INK, (end[0] - 2, end[1] - 2, 5, 5))

        if self.weapon == "knife":
            image, pivot = load_image("items", "knife"), (2.5, 2)
        elif self.facing in ("left", "right"):
            image, pivot = load_image("items", "pistol"), (2.5, 6)
        else:
            image, pivot = load_image("items", "pistol_top"), (2, 2)
        if self.facing == "left":              # mirror it, so it isn't upside down
            image = pygame.transform.flip(image, False, True)
            pivot = (pivot[0], image.get_height() - pivot[1])
        blit_rotated(surface, image, end, pivot, angle)
        # The fingers go around the handle
        pygame.draw.rect(surface, self.skin, (end[0] - 1, end[1] - 1, 3, 3))

    def draw(self, surface, camera_x, camera_y):
        sx, sy = round(self.x - camera_x), round(self.y - camera_y)
        self.draw_shadow(surface, sx, sy)
        armed = self.weapon is not None
        # Facing away from us, the weapon is behind the body
        if armed and self.facing == "up":
            self._draw_weapon_arm(surface, sx, sy)
        surface.blit(self.current_frame(armed), (sx - 8, sy - 22))
        if armed and self.facing != "up":
            self._draw_weapon_arm(surface, sx, sy)
