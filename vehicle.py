"""
vehicle.py
----------
Cars: how they drive, crash and look.

A car is a rectangle that can turn. Its "angle" says where the front points:
0 is right, a quarter turn (pi / 2) is down. Every frame the car's speed is
split in two parts:

    forward speed : along the car. The engine and the brakes change this.
    sideways speed: across the car. The tyres' grip eats this up quickly.
                    Less grip (or the handbrake) = the car slides. Drifting!

Steering only works while the car moves, and works the other way round
when you drive backwards, just like a real car.

The cars driven by the computer are steered by traffic.py.
"""

import math

import pygame

from settings import INK
from sprites import load_image

# Speeds in pixels per second (you walk 90 and sprint about 145, so even a
# van is clearly faster than running). "turn" is how fast it steers
# (radians per second).
CAR_TYPES = {
    "hatch":  {"name": "HATCHBACK",  "length": 22, "width": 12, "top": 240, "accel": 165,
               "grip": 9.5, "turn": 3.0, "hp": 100, "colors": 4},
    "taxi":   {"name": "TAXI",       "length": 24, "width": 12, "top": 255, "accel": 175,
               "grip": 9.5, "turn": 2.8, "hp": 120, "colors": 1},
    "sports": {"name": "SPORTS CAR", "length": 24, "width": 12, "top": 340, "accel": 260,
               "grip": 8.0, "turn": 3.1, "hp": 90, "colors": 3},
    "van":    {"name": "VAN",        "length": 28, "width": 14, "top": 205, "accel": 120,
               "grip": 11.0, "turn": 2.3, "hp": 180, "colors": 3},
    "pickup": {"name": "PICKUP",     "length": 26, "width": 13, "top": 260, "accel": 185,
               "grip": 9.0, "turn": 2.6, "hp": 150, "colors": 3},
    "police": {"name": "POLICE CAR", "length": 24, "width": 12, "top": 300, "accel": 230,
               "grip": 9.5, "turn": 3.0, "hp": 150, "colors": 1},
}
CIVIL_TYPES = ["hatch", "taxi", "sports", "van", "pickup"]
TRAFFIC_WEIGHTS = [5, 3, 1, 2, 2]

BRAKE = 380            # how hard the brakes stop the car
AIR_DRAG = 0.1         # slows a car a little even with the gas pressed
COAST_DRAG = 1.1       # slows a car with no gas (rolling to a stop)
STRAIGHTEN = 3.0       # how fast a car you don't steer lines up with the road
ROTATIONS = 64         # pictures for one full turn
BURN_TIME = 4.0        # seconds a wrecked car burns before it explodes

_rotated = {}


def rotated_image(kind, color, angle, wrecked=False, shadow=False):
    """The car picture turned to an angle. Made once, then remembered."""
    step = round(angle / math.tau * ROTATIONS) % ROTATIONS
    key = (kind, color, step, wrecked, shadow)
    if key not in _rotated:
        image = load_image("vehicles", f"{kind}_{color}")
        if wrecked or shadow:
            image = image.copy()
            image.fill((20, 14, 26) if shadow else (90, 76, 76), special_flags=pygame.BLEND_RGB_MULT)
            if shadow:
                image.set_alpha(90)
        _rotated[key] = pygame.transform.rotate(image, -step * 360 / ROTATIONS)
    return _rotated[key]


class Vehicle:
    def __init__(self, kind, x, y, angle=0.0, color=0):
        self.kind = kind
        self.spec = CAR_TYPES[kind]
        self.color = color % self.spec["colors"]
        self.length, self.width = self.spec["length"], self.spec["width"]
        self.x, self.y, self.angle = float(x), float(y), angle
        self.vx = self.vy = 0.0
        self.spin = 0.0                 # turning speed, for drifting
        self.hp = self.spec["hp"]
        self.driver = None              # "player", "npc" or None (parked)
        self.driver_look = None         # what the computer driver looks like
        self.ai = None                  # set by traffic.py for computer drivers
        self.owner = None               # "player" for your own car
        self.temporary = False          # True = disappears when you are far away
        self.passengers = []            # your friends riding with you
        self.braking = False
        self.wrecked = False
        self.burn_timer = 0.0
        self.exploded = False
        self.hit_cooldown = {}          # person -> seconds before they can be hit again

    # ── Geometry ──────────────────────────────────────────────────────────────

    def forward(self):
        return math.cos(self.angle), math.sin(self.angle)

    def speed(self):
        return math.hypot(self.vx, self.vy)

    def forward_speed(self):
        fx, fy = self.forward()
        return self.vx * fx + self.vy * fy

    def points(self, x=None, y=None, angle=None):
        """The corners and the middle of every side, for hitting walls."""
        x = self.x if x is None else x
        y = self.y if y is None else y
        angle = self.angle if angle is None else angle
        fx, fy = math.cos(angle), math.sin(angle)
        rx, ry = -fy, fx
        hl, hw = self.length / 2, self.width / 2
        return [(x + fx * a * hl + rx * b * hw, y + fy * a * hl + ry * b * hw)
                for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1), (1, 0), (-1, 0), (0, 1), (0, -1))]

    def hits_world(self, world, x, y, angle):
        return any(world.is_solid_pixel(px, py) for px, py in self.points(x, y, angle))

    def to_local(self, px, py):
        """A point measured along (forward) and across (side) the car."""
        dx, dy = px - self.x, py - self.y
        fx, fy = self.forward()
        return dx * fx + dy * fy, -dx * fy + dy * fx

    def contains_point(self, px, py, margin=0):
        along, side = self.to_local(px, py)
        return abs(along) <= self.length / 2 + margin and abs(side) <= self.width / 2 + margin

    def overlaps_rect(self, rect):
        """
        Does the turned car touch a straight rectangle? This uses the
        "separating axis" test: two boxes don't touch if you can find a line
        between them, and you only need to try the sides of both boxes.
        """
        corners = self.points()[:4]
        box = ((rect.left, rect.top), (rect.right, rect.top),
               (rect.left, rect.bottom), (rect.right, rect.bottom))
        fx, fy = self.forward()
        for ax, ay in ((1, 0), (0, 1), (fx, fy), (-fy, fx)):
            a = [px * ax + py * ay for px, py in corners]
            b = [px * ax + py * ay for px, py in box]
            if max(a) < min(b) or max(b) < min(a):
                return False
        return True

    def door_spot(self, side=1):
        """Where you stand after getting out (side 1 = left of the driver)."""
        fx, fy = self.forward()
        rx, ry = -fy, fx
        distance = self.width / 2 + 7
        return self.x - rx * distance * side, self.y - ry * distance * side + 4

    # ── Driving ───────────────────────────────────────────────────────────────

    def drive(self, dt, world, throttle=0.0, steer=0.0, handbrake=False, assist=False):
        """
        Move the car for one frame. throttle: 1 = gas, -1 = brake/reverse.
        assist: help a human driver: when you don't steer, the car gently
        lines up with the street (the city's streets all run straight).
        Returns how hard it crashed into something (0 if it didn't).
        """
        spec = self.spec
        if self.wrecked:
            throttle, steer = 0.0, steer * 0.3
        fx, fy = self.forward()
        rx, ry = -fy, fx
        along = self.vx * fx + self.vy * fy
        side = self.vx * rx + self.vy * ry

        self.braking = False
        if throttle > 0:
            if along < -5:
                along = min(0, along + BRAKE * dt)
                self.braking = True
            else:
                # Full power when slow, less and less near top speed
                along += spec["accel"] * throttle * dt * max(0.0, 1 - (along / spec["top"]) ** 2)
        elif throttle < 0:
            if along > 5:
                along = max(0, along - BRAKE * dt)
                self.braking = True
            else:
                along = max(-spec["top"] * 0.35, along - spec["accel"] * 0.6 * dt)
        along -= along * (AIR_DRAG if throttle else COAST_DRAG) * dt
        grip = spec["grip"]
        if handbrake:
            along -= math.copysign(min(abs(along), 150 * dt), along)
            grip = 1.8
            self.braking = True
        side *= math.exp(-grip * dt)

        # Steering works better when moving, a bit worse at top speed
        moving = max(-1.0, min(1.0, along / 60))
        fast = min(1.0, abs(along) / spec["top"])
        wanted_spin = steer * spec["turn"] * moving * (1 - 0.3 * fast) * (1.4 if handbrake else 1)
        if assist and not steer and not handbrake and abs(along) > 40:
            # Not steering: turn softly toward the closest straight direction
            quarter = math.pi / 2
            off = (self.angle + quarter / 2) % quarter - quarter / 2
            if abs(off) < 0.35:
                wanted_spin = -off * STRAIGHTEN
        self.spin += (wanted_spin - self.spin) * min(1, 12 * dt)
        new_angle = self.angle + self.spin * dt

        self.vx = fx * along + rx * side
        self.vy = fy * along + ry * side
        return self._move(dt, world, new_angle)

    def roll(self, dt, world):
        """No driver: the car slows down and stops."""
        if self.vx == 0 and self.vy == 0:
            return 0.0
        crash = self.drive(dt, world)
        if self.speed() < 3:
            self.vx = self.vy = self.spin = 0.0
        return crash

    def _move(self, dt, world, new_angle):
        before = self.speed()
        steps = max(1, math.ceil(before * dt / 5))
        for _ in range(steps):
            nx, ny = self.x + self.vx * dt / steps, self.y + self.vy * dt / steps
            if not self.hits_world(world, nx, ny, new_angle):
                self.x, self.y, self.angle = nx, ny, new_angle
            elif not self.hits_world(world, nx, self.y, self.angle):
                self.x = nx
                self.vy *= -0.25
            elif not self.hits_world(world, self.x, ny, self.angle):
                self.y = ny
                self.vx *= -0.25
            else:
                self.vx *= -0.3
                self.vy *= -0.3
                self.spin *= -0.5
                break
        crash = max(0.0, before - self.speed())
        if crash > 70:
            self.take_damage((crash - 60) * 0.25)
        return crash

    def take_damage(self, amount):
        if self.wrecked:
            return
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.wrecked = True
            self.burn_timer = BURN_TIME

    def update_burning(self, dt):
        """Returns True in the frame the car explodes."""
        for person in list(self.hit_cooldown):
            self.hit_cooldown[person] -= dt
            if self.hit_cooldown[person] <= 0:
                del self.hit_cooldown[person]
        if self.wrecked and not self.exploded:
            self.burn_timer -= dt
            if self.burn_timer <= 0:
                self.exploded = True
                return True
        return False

    def light_spots(self):
        """Where the headlights shine, for the night (lighting.py)."""
        fx, fy = self.forward()
        reach = self.length / 2 + 22
        return self.x + fx * reach, self.y + fy * reach

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw(self, surface, camera_x, camera_y, time=0.0):
        sx, sy = self.x - camera_x, self.y - camera_y
        shadow = rotated_image(self.kind, self.color, self.angle, shadow=True)
        surface.blit(shadow, shadow.get_rect(center=(round(sx + 2), round(sy + 3))))
        image = rotated_image(self.kind, self.color, self.angle, wrecked=self.exploded)
        surface.blit(image, image.get_rect(center=(round(sx), round(sy))))

        fx, fy = self.forward()
        rx, ry = -fy, fx
        hl, hw = self.length / 2 - 1, self.width / 2 - 2
        if self.braking and not self.wrecked:                   # brake lights
            for side in (-1, 1):
                x, y = sx - fx * hl + rx * hw * side, sy - fy * hl + ry * hw * side
                surface.fill((255, 70, 70), (round(x) - 1, round(y) - 1, 2, 2))
        if self.kind == "police" and self.driver:              # flashing siren
            blue = int(time * 6) % 2
            for side, color in ((-1, (60, 120, 255) if blue else (60, 40, 80)),
                                (1, (255, 60, 60) if not blue else (80, 40, 60))):
                x, y = sx + rx * 3 * side, sy + ry * 3 * side
                surface.fill(color, (round(x) - 1, round(y) - 1, 3, 3))
        if self.hp < self.spec["hp"] * 0.3 and not self.exploded:   # a hot engine
            x, y = sx + fx * hl * 0.6, sy + fy * hl * 0.6
            flicker = int(time * 10) % 2
            color = (255, 150, 60) if self.wrecked and flicker else (120, 110, 120)
            surface.fill(color, (round(x) - 1, round(y) - 2, 3, 3))


def push_apart(a, b):
    """
    Two cars bumped into each other. Every car is seen as two circles (front
    and back). Overlapping circles push the cars apart and bounce their speed.
    Returns how hard they hit, or 0.
    """
    def circles(car):
        fx, fy = car.forward()
        off = car.length / 2 - car.width / 2
        return [(car.x + fx * off, car.y + fy * off), (car.x - fx * off, car.y - fy * off)], car.width / 2 + 1

    hardest = 0.0
    a_circles, ra = circles(a)
    b_circles, rb = circles(b)
    for ax, ay in a_circles:
        for bx, by in b_circles:
            dx, dy = bx - ax, by - ay
            distance = math.hypot(dx, dy)
            if distance >= ra + rb or distance < 0.01:
                continue
            nx, ny = dx / distance, dy / distance
            depth = ra + rb - distance
            # Cars driven by the computer don't move unless they get hit hard
            # (a police car chasing you is driven like a real car: it can be pushed)
            a_free = 0.0 if a.ai and not getattr(a.ai, "free", False) else 1.0
            b_free = 0.0 if b.ai and not getattr(b.ai, "free", False) else 1.0
            if a_free + b_free == 0:
                continue
            share_a = a_free / (a_free + b_free)
            a.x -= nx * depth * share_a
            a.y -= ny * depth * share_a
            b.x += nx * depth * (1 - share_a)
            b.y += ny * depth * (1 - share_a)
            closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
            if closing > 0:
                push = closing * 1.3 / (a_free + b_free)
                a.vx -= nx * push * a_free
                a.vy -= ny * push * a_free
                b.vx += nx * push * b_free
                b.vy += ny * push * b_free
                hardest = max(hardest, closing)
    return hardest


def draw_rotated_outline(surface, car, camera_x, camera_y, color=INK):
    """Only for testing: the car's box."""
    points = [(x - camera_x, y - camera_y) for x, y in car.points()[:4]]
    pygame.draw.polygon(surface, color, [points[0], points[1], points[3], points[2]], 1)
