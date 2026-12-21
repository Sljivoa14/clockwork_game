"""
traffic.py
----------
Cars driven by the computer, and the traffic lights.

Computer cars don't use the car physics. They follow a line through the
city, like a train on invisible rails:

    - Each road has two lanes. Cars drive on the right side of the road.
    - At every crossing a car picks where to go next (straight, left or
      right) and the rail bends through the crossing in a smooth curve.
    - It stops at red lights, and brakes for anything in front of it: other
      cars, people on a zebra crossing, you.

When something knocks a car off its rail (you crash into it, or steal it)
the computer lets go and the normal car physics take over (vehicle.py).

Police cars use the same rails, but they ignore red lights, and at every
crossing they take the road that gets them closer to you.
"""

import bisect
import math
import random

from settings import TILE_SIZE
from world import DIRECTIONS, EAST, WEST, SOUTH, NORTH
from vehicle import Vehicle, CIVIL_TYPES, TRAFFIC_WEIGHTS, CAR_TYPES

T = TILE_SIZE
TURN_LEAD = 6           # the curve through a crossing starts this far before it
STOP_BRAKE = 220        # how hard computer drivers like to brake
CITY_SPEED = (125, 160) # pixels per second: how fast normal drivers go (you sprint ~145)
CHASE_SPEED = 230       # police cars on the way to you
CURVE_SPEED = 70        # how fast drivers take a corner (police: a bit faster)
ACCELERATE = 135
CYCLE = 17.0            # seconds for one full round of the traffic lights


class Lights:
    """
    All traffic lights in the city switch together:
        0.0 -  7.0  up/down green
        7.0 -  8.5  all red (so the crossing can empty)
        8.5 - 15.5  left/right green
       15.5 - 17.0  all red
    """
    def __init__(self):
        self.time = 0.0

    def update(self, dt):
        self.time = (self.time + dt) % CYCLE

    def green(self, axis):
        if axis == "v":
            return self.time < 7.0
        return 8.5 <= self.time < 15.5

    def green_left(self, axis):
        """Seconds of green left for this axis (0 if it's red)."""
        if not self.green(axis):
            return 0.0
        return (7.0 if axis == "v" else 15.5) - self.time

    def walk_ok(self, axis):
        """Can people start crossing a road whose cars drive along `axis`?"""
        if axis == "v":
            return 7.0 <= self.time <= 14.5
        return self.time >= 15.5 or self.time <= 6.0

    def color(self, axis):
        if not self.green(axis):
            return "red"
        return "yellow" if self.green_left(axis) < 1.5 else "green"


# ── Lane geometry ─────────────────────────────────────────────────────────────

def opposite(d):
    return (-d[0], -d[1])


def entry_point(node, d):
    """Where a car driving in direction d enters the crossing at `node`."""
    px, py = node[0] * T, node[1] * T
    return {SOUTH: (px + 8, py), NORTH: (px + 24, py + 32),
            EAST: (px, py + 24), WEST: (px + 32, py + 8)}[d]


def exit_point(node, d):
    """Where a car leaving the crossing in direction d crosses its edge."""
    px, py = node[0] * T, node[1] * T
    return {SOUTH: (px + 8, py + 32), NORTH: (px + 24, py),
            EAST: (px + 32, py + 24), WEST: (px, py + 8)}[d]


def bezier(p0, p1, p2, p3, steps=10):
    """Points on a smooth curve from p0 to p3 that is pulled toward p1 and p2."""
    points = []
    for i in range(1, steps + 1):
        t = i / steps
        u = 1 - t
        points.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                       u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return points


class TrafficAI:
    """Drives one car along the lanes."""

    def __init__(self, world, car, node, direction, rng, chase=None):
        """
        node, direction: the car comes from `node` and drives in `direction`.
        chase: a function that returns the point to drive to (police), or None.
        """
        self.world, self.car, self.rng = world, car, rng
        self.node, self.dir = node, direction
        self.chase = chase
        top = car.spec["top"]
        self.cruise = CHASE_SPEED if chase else min(0.8 * top, rng.uniform(*CITY_SPEED))
        self.v = self.cruise * 0.6
        self.blocked = 0.0       # seconds we've been stuck behind another car
        self.ghost = 0.0         # seconds we ignore other cars (gets us unstuck)
        self.arrived = False     # police: close enough to the player
        self.honk = 0.0
        self._plan_leg()

    # ── Planning the next stretch of road ─────────────────────────────────────

    def _plan_leg(self):
        world, d = self.world, self.dir
        here = (self.car.x, self.car.y)
        nxt = world.edges.get((self.node, d))
        if nxt is None:                 # shouldn't happen: just stop
            self.points, self.cum = [here, here], [0.0, 0.0]
            self.stop_s = self.curve_s = None
            self.s = 0.0
            return
        options = [o for o in DIRECTIONS if (nxt, o) in world.edges and o != opposite(d)]
        if not options:
            options = [opposite(d)]
        if self.chase:
            tx, ty = self.chase()
            def far(o):
                c, r = nxt[0] + o[0] * 12, nxt[1] + o[1] * 12
                return math.hypot(c * T + 16 - tx, r * T + 16 - ty) + self.rng.uniform(0, 30)
            turn = min(options, key=far)
        else:
            turn = self.rng.choices(options, [3 if o == d else 1 for o in options])[0]

        p0 = entry_point(nxt, d)
        p0 = (p0[0] - d[0] * TURN_LEAD, p0[1] - d[1] * TURN_LEAD)
        p3 = exit_point(nxt, turn)
        p3 = (p3[0] + turn[0] * TURN_LEAD, p3[1] + turn[1] * TURN_LEAD)
        if turn == d:
            curve = [p3]
        else:
            if turn == opposite(d):
                k1 = k2 = 26
            else:
                corner = (p0[0] if d[0] == 0 else p3[0], p0[1] if d[1] == 0 else p3[1])
                k1 = 0.55 * math.hypot(corner[0] - p0[0], corner[1] - p0[1])
                k2 = 0.55 * math.hypot(corner[0] - p3[0], corner[1] - p3[1])
            p1 = (p0[0] + d[0] * k1, p0[1] + d[1] * k1)
            p2 = (p3[0] - turn[0] * k2, p3[1] - turn[1] * k2)
            curve = bezier(p0, p1, p2, p3)
        self.points = [here, p0] + curve
        self.cum = [0.0]
        for a, b in zip(self.points, self.points[1:]):
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.s = 0.0
        self.curve_s = self.cum[1] if turn != d else None
        # The stop line is just before the zebra crossing
        entry = entry_point(nxt, d)
        stop = (entry[0] - d[0] * 18, entry[1] - d[1] * 18)
        along = (stop[0] - here[0]) * d[0] + (stop[1] - here[1]) * d[1]
        self.stop_s = along if along > 0 else None
        self.axis = "v" if d in (NORTH, SOUTH) else "h"
        self.next_node, self.next_dir = nxt, turn

    def _point_at(self, s):
        i = max(1, min(len(self.cum) - 1, bisect.bisect_left(self.cum, s)))
        a, b = self.points[i - 1], self.points[i]
        length = self.cum[i] - self.cum[i - 1]
        part = 0 if length == 0 else (s - self.cum[i - 1]) / length
        x, y = a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part
        angle = math.atan2(b[1] - a[1], b[0] - a[0]) if length else self.car.angle
        return x, y, angle

    # ── Every frame ───────────────────────────────────────────────────────────

    def update(self, dt, lights, obstacles):
        car = self.car
        target = self.cruise
        if self.curve_s is not None and self.s > self.curve_s - 26:
            target = min(target, CURVE_SPEED * (1.35 if self.chase else 1))

        # Red (or almost red) light ahead?
        if self.stop_s is not None:
            to_line = self.stop_s - car.length / 2 - self.s
            if to_line < -2:
                self.stop_s = None
            elif not self.chase and lights.green_left(self.axis) < 1.2:
                can_stop = to_line > self.v * self.v / (2 * 300) - 1 or self.v < 15
                if can_stop:
                    target = min(target, math.sqrt(2 * STOP_BRAKE * max(0.0, to_line)))

        # Something in front of us?
        distance, is_car = self.look_ahead(obstacles)
        if distance is not None:
            target = min(target, math.sqrt(2 * STOP_BRAKE * max(0.0, distance - 3)))
            if self.v < 4:
                self.blocked += dt
                self.honk -= dt
        else:
            self.blocked = 0.0
        if self.blocked > 5 and is_car:
            self.ghost, self.blocked = 1.5, 0.0
        self.ghost = max(0.0, self.ghost - dt)

        if self.v < target:
            self.v = min(target, self.v + ACCELERATE * dt)
        else:
            self.v = max(target, self.v - 320 * dt)
        car.braking = self.v < target - 5 or target < 5
        self.s += self.v * dt
        while self.s >= self.cum[-1] and self.cum[-1] > 0:
            extra = self.s - self.cum[-1]
            car.x, car.y = self.points[-1]
            self.node, self.dir = self.next_node, self.next_dir
            self._plan_leg()
            self.s = extra
        car.x, car.y, angle = self._point_at(self.s)
        car.angle = angle
        car.vx, car.vy = math.cos(angle) * self.v, math.sin(angle) * self.v

        if self.chase:
            tx, ty = self.chase()
            if math.hypot(tx - car.x, ty - car.y) < 90:
                self.arrived = True

    def look_ahead(self, obstacles):
        """
        Distance to the nearest thing in our lane, and whether it's a car.
        obstacles: a list of (x, y, radius, thing) close to us.
        """
        car = self.car
        fx, fy = car.forward()
        look = 20 + self.v * 0.8
        best, best_is_car = None, False
        for x, y, radius, thing in obstacles:
            if thing is car or (self.ghost > 0 and hasattr(thing, "ai")):
                continue
            dx, dy = x - car.x, y - car.y
            ahead = dx * fx + dy * fy
            if ahead <= 0 or ahead > look + car.length:
                continue
            side = -dx * fy + dy * fx
            if abs(side) < car.width / 2 + radius + 1:
                gap = ahead - car.length / 2 - radius
                if best is None or gap < best:
                    best, best_is_car = gap, hasattr(thing, "ai")
        return best, best_is_car


class PursuitAI:
    """
    A police car that left the road to get you: it steers straight at you,
    like a real driver (with the same car physics as yours), and rams you.
    crime.py switches a police car to this when it's close and sees you.
    """
    free = True                  # it can be pushed around (vehicle.push_apart)

    def __init__(self, world, car, target, speed):
        """target: a function that returns (x, y, speed of your car or None if on foot)."""
        self.world, self.car, self.target = world, car, target
        self.top = speed
        self.arrived = False     # close enough for the cops to jump out
        self.lost = False        # you got away: crime.py sends it back to the road
        self.stuck, self.reverse = 0.0, 0.0
        self.chase = target

    def update(self, dt, lights, obstacles):
        car = self.car
        tx, ty, your_speed = self.target()
        dx, dy = tx - car.x, ty - car.y
        distance = math.hypot(dx, dy)
        wanted = math.atan2(dy, dx)
        turn = (wanted - car.angle + math.pi) % math.tau - math.pi
        steer = max(-1.0, min(1.0, turn * 2.2))
        throttle = 1.0 if abs(turn) < 1.9 else -0.6
        if car.speed() > self.top and abs(turn) < 0.6:
            throttle = 0.0
        # Stuck against a wall: back up for a moment
        if car.speed() < 12 and distance > 40:
            self.stuck += dt
        else:
            self.stuck = 0.0
        if self.stuck > 1.2:
            self.reverse, self.stuck = 0.9, 0.0
        if self.reverse > 0:
            self.reverse -= dt
            throttle, steer = -1.0, -steer
        if your_speed is None and distance < 40:          # you're on foot: stop next to you
            throttle = -1.0 if car.forward_speed() > 5 else 0.0
        car.drive(dt, self.world, throttle, steer, False)
        car.braking = throttle < 0
        if your_speed is None:
            self.arrived = distance < 70
        else:
            self.arrived = distance < 50 and your_speed < 25 and car.speed() < 60
        self.lost = distance > 420


# ── Making new traffic ────────────────────────────────────────────────────────

def spawn_car(world, rng, around, min_distance, max_distance, others, kind=None, chase=None):
    """
    Put a new computer car on a random road between min_distance and
    max_distance pixels from `around`. Returns the car, or None.
    """
    edges = list(world.edges.items())
    for _ in range(25):
        (node, d), nxt = rng.choice(edges)
        start = exit_point(node, d)
        end = entry_point(nxt, d)
        part = rng.uniform(0.15, 0.6)
        x = start[0] + (end[0] - start[0]) * part
        y = start[1] + (end[1] - start[1]) * part
        distance = math.hypot(x - around[0], y - around[1])
        if not min_distance <= distance <= max_distance:
            continue
        if any(abs(o.x - x) < 40 and abs(o.y - y) < 40 for o in others):
            continue
        if kind is None:
            car_kind = rng.choices(CIVIL_TYPES, TRAFFIC_WEIGHTS)[0]
        else:
            car_kind = kind
        car = Vehicle(car_kind, x, y, math.atan2(d[1], d[0]),
                      rng.randrange(CAR_TYPES[car_kind]["colors"]))
        car.driver = "npc"
        car.temporary = True
        car.ai = TrafficAI(world, car, node, d, rng, chase)
        return car
    return None
