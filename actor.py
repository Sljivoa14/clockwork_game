"""
actor.py
--------
Everything the player, civilians, ultras and cops have in common: a
position, momentum, bumping into walls and cars, being pushed, getting
hit, the walking animation and the club scarf.

x, y is the point between the feet. That makes it easy to tell who stands
in front of whom: the one with the bigger y is drawn later, so on top.
"""

import math

import pygame

from settings import TILE_SIZE, ACCELERATION, FRICTION, KNOCKBACK_FADE, HIT_FLASH
from sprites import load_character, tinted

FOOT_WIDTH, FOOT_HEIGHT = 10, 8     # only the feet bump into walls
STRIDE = 9                          # pixels walked per animation frame
WALK_CYCLE = (1, 0, 2, 0)           # step, stand, other step, stand
FACING_VECTORS = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}


class Actor:
    def __init__(self, x, y, char_id):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0             # walking speed, pixels per second
        self.push_x = self.push_y = 0.0     # knockback, wears off quickly
        self.facing = "down"
        self.char_id = char_id
        self.frames = load_character(char_id)
        self.walked = 0.0                   # distance, for the animation
        self.hit_flash_timer = 0.0
        self.alive = True                   # False = knocked out
        self.hp = self.max_hp = 70
        self.scarf = None                   # (main color, second color) or None
        # Fighting (see combat.py)
        self.attack = None                  # the move being done, or None
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.hit_this_swing = []
        self.blocking = False
        self.block_age = 0.0                # seconds since the block started (parry!)
        self.can_parry = False              # only the player can parry
        self.dodge_timer = 0.0
        self.stun_timer = 0.0               # staggered: can't attack
        self.grudges = set()                # people who hit us: we fight them back

    # ── Where am I? ───────────────────────────────────────────────────────────

    def get_rect(self):
        """The box around the feet, used for walls."""
        return pygame.Rect(math.floor(self.x) - FOOT_WIDTH // 2,
                           math.floor(self.y) - FOOT_HEIGHT + 2,
                           FOOT_WIDTH, FOOT_HEIGHT)

    def hit_rect(self):
        """The box that fists and bats have to touch."""
        return pygame.Rect(math.floor(self.x) - 6, math.floor(self.y) - 11, 12, 16)

    def tile(self):
        center_x, center_y = self.get_rect().center
        return center_x // TILE_SIZE, center_y // TILE_SIZE

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)

    def facing_vector(self):
        return FACING_VECTORS[self.facing]

    # ── Movement ──────────────────────────────────────────────────────────────

    def steer(self, want_x, want_y, dt):
        """
        Change speed gradually toward the wanted speed (pixels per second).
        This is what gives people weight: they speed up and slide to a stop.
        """
        stopping = want_x == 0 and want_y == 0
        # 1 - e^(-rate * dt) gives the same feeling at any frame rate
        blend = 1 - math.exp(-(FRICTION if stopping else ACCELERATION) * dt)
        self.vx += (want_x - self.vx) * blend
        self.vy += (want_y - self.vy) * blend

    def push(self, dir_x, dir_y, strength):
        """Knock this actor in a direction."""
        length = math.hypot(dir_x, dir_y) or 1
        self.push_x += dir_x / length * strength
        self.push_y += dir_y / length * strength

    def move(self, dt, world):
        """Move by the current speed, sliding along walls."""
        step_x = (self.vx + self.push_x) * dt
        step_y = (self.vy + self.push_y) * dt
        old_x, old_y = self.x, self.y
        # Split big moves into small steps, so nobody can skip over a wall
        steps = max(1, math.ceil(max(abs(step_x), abs(step_y)) / 4))
        for _ in range(steps):
            if not self.move_by(step_x / steps, 0, world):
                self.vx = self.push_x = step_x = 0
            if not self.move_by(0, step_y / steps, world):
                self.vy = self.push_y = step_y = 0

        fade = math.exp(-KNOCKBACK_FADE * dt)
        self.push_x *= fade
        self.push_y *= fade
        for name in ("hit_flash_timer", "attack_timer", "attack_cooldown", "dodge_timer", "stun_timer"):
            value = getattr(self, name)
            if value > 0:
                setattr(self, name, max(0.0, value - dt))
        if self.attack and self.attack_timer <= 0:
            self.attack = None
        self.block_age = self.block_age + dt if self.blocking else 0.0

        # The legs follow the distance really walked, so feet don't slide
        if math.hypot(self.vx, self.vy) > 12:
            self.walked += math.hypot(self.x - old_x, self.y - old_y)
        else:
            self.walked = 0.0

    def move_by(self, dx, dy, world):
        """Try to move. Returns False (and stays put) if a wall or car is in the way."""
        if dx == 0 and dy == 0:
            return True
        old = self.get_rect()
        self.x += dx
        self.y += dy
        new = self.get_rect()
        if world.rect_collides(new) or (world.vehicles and world.car_blocks(old, new)):
            self.x -= dx
            self.y -= dy
            return False
        return True

    def face(self, dx, dy):
        """Look in the direction that is the strongest."""
        if abs(dx) > abs(dy):
            self.facing = "right" if dx > 0 else "left"
        elif dy != 0:
            self.facing = "down" if dy > 0 else "up"

    # ── Drawing ───────────────────────────────────────────────────────────────

    def current_frame(self, armed=False):
        column = 0
        if self.walked > 0:
            column = WALK_CYCLE[int(self.walked / STRIDE) % len(WALK_CYCLE)]
        image = self.frames[(self.facing, column + (3 if armed else 0))]
        if self.hit_flash_timer > 0:
            image = tinted(image, HIT_FLASH)
        return image

    def draw_shadow(self, surface, sx, sy):
        shadow = pygame.Surface((14, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (20, 10, 40, 80), shadow.get_rect())
        surface.blit(shadow, (sx - 7, sy - 2))

    def draw_scarf(self, surface, sx, sy):
        """
        A striped scarf in club colors: wrapped around the neck, with one
        end hanging down the chest (or flying behind you when you walk).
        """
        if not self.scarf:
            return
        main, second = self.scarf
        ink = (24, 18, 32)
        bob = 1 if self.walked and int(self.walked / STRIDE) % 2 == 0 else 0
        top = sy - 15 + bob
        stripe = lambda k: main if k // 2 % 2 == 0 else second
        if self.facing in ("down", "up"):
            surface.fill(ink, (sx - 6, top - 1, 12, 5))
            for i in range(10):
                surface.fill(stripe(i), (sx - 5 + i, top, 1, 3))
            if self.facing == "down":                 # the end hangs on the chest
                end_x = sx + 1
                surface.fill(ink, (end_x - 1, top + 3, 5, 8))
                for k in range(6):
                    surface.fill(stripe(k), (end_x, top + 3 + k, 3, 1))
                surface.fill(second, (end_x, top + 9, 1, 1))     # fringe
                surface.fill(second, (end_x + 2, top + 9, 1, 1))
        else:
            back = -1 if self.facing == "right" else 1
            surface.fill(ink, (sx - 5, top - 1, 10, 5))
            for i in range(8):
                surface.fill(stripe(i), (sx - 4 + i, top, 1, 3))
            # The end flies out behind you, a little more when you move
            wave = 1 if self.walked and int(self.walked / STRIDE) % 2 else 0
            for k in range(5):
                x = sx + back * (5 + k)
                y = top + 1 + k // 2 + (wave if k > 2 else 0)
                surface.fill(ink, (x - 1 if back < 0 else x, y - 1, 2, 4))
                surface.fill(stripe(k), (x, y, 1, 2))

    def draw_fist(self, surface, sx, sy, color):
        """A punch or a kick: a hand or a foot that shoots forward."""
        if not self.attack:
            return
        progress = 1 - self.attack_timer / self.attack["swing"]
        reach = math.sin(progress * math.pi) * (9 if self.attack["name"] == "KICK" else 7)
        dx, dy = self.facing_vector()
        if self.attack["name"] == "KICK":
            x, y = sx + dx * (5 + reach), sy - 3 + dy * (2 + reach * 0.6)
            surface.fill((30, 24, 36), (round(x) - 2, round(y) - 2, 5, 4))
        else:
            x, y = sx + dx * (4 + reach), sy - 11 + dy * (2 + reach * 0.6)
            surface.fill((30, 24, 36), (round(x) - 2, round(y) - 2, 5, 5))
            surface.fill(color, (round(x) - 1, round(y) - 1, 3, 3))

    def wobble(self):
        """Staggered people shake a little (a hit reaction)."""
        if self.stun_timer <= 0:
            return 0
        return 1 if int(self.stun_timer * 30) % 2 else -1

    def draw(self, surface, camera_x, camera_y):
        sx, sy = round(self.x - camera_x), round(self.y - camera_y)
        self.draw_shadow(surface, sx, sy)
        sx += self.wobble()
        surface.blit(self.current_frame(), (sx - 8, sy - 22))
        self.draw_scarf(surface, sx, sy)
