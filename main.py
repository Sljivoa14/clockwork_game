"""
main.py
_______

The entry point. This is where the actual "game loop" lives:

    while running:
        1. handle input/events
        2. update game state
        3. draw everything

Run with:
    python main.py
        Game loop: input → update → draw
Controls:
    WASD / arrows  move
    1              equip sword
    2              equip gun
    SPACE          sword swing
    F              shoot (gun)
    ESC            quit
"""
import random
import pygame

from settings import (
    RENDER_WIDTH, RENDER_HEIGHT, WINDOW_WIDTH, WINDOW_HEIGHT,
    FPS, MAX_DT, BLACK, TILE_SIZE, NPC_COUNT,
    PLAYER_MAX_HP, WANTED_MAX, WANTED_DECAY_TIME,
    NPC_CONTACT_DAMAGE, BULLET_DAMAGE,
    MONEY_SPAWN_CHANCE_PER_SECOND, MONEY_PICKUP_SIZE, MONEY_VALUE,
    MONEY_COLOR, XP_BAR_WIDTH, XP_BAR_HEIGHT, XP_BAR_COLOR,
    XP_PER_KILL, XP_PER_PICKUP, XP_TO_LEVEL,
    COP_SPEED, COP_SPAWN_ON_CRIME, COP_LEAVE_DISTANCE,
    COP_SPAWN_MAX_STEPS, SWORD_DAMAGE,
)

from world import (
    World, find_open_tile, ROAD, SIDEWALK,
    BUILDING_OFFICE, BUILDING_SHOP,
    BUILDING_TENEMENT, BUILDING_BRUTALIST,
)

from player import Player
from npc import NPC
from cop import Cop

CIVILIAN_SPRITES = [
    "assets/npc_0.png",
    "assets/npc_1.png",
    "assets/npc_2.png",
    "assets/npc_4.png",
]
COP_SPRITE = "assets/cop.png"

JOB_SITE_DEFS = {
    BUILDING_OFFICE:   {"name": "Office Shift",        "type": "normal",  "pay": 40, "xp": 10, "wanted": 0},
    BUILDING_SHOP:     {"name": "Store Job",           "type": "normal",  "pay": 30, "xp":  8, "wanted": 0},
    BUILDING_TENEMENT: {"name": "Weed Deal",           "type": "illegal", "pay": 55, "xp": 12, "wanted": 1},
    BUILDING_BRUTALIST:{"name": "Black Market Run",    "type": "illegal", "pay": 70, "xp": 15, "wanted": 1},
}
JOB_PROMPT_KEY = "E"
JOB_MESSAGE_DURATION = 3.0

# Wanted star colors for the HUD
STAR_FULL  = (255, 210,  0)
STAR_EMPTY = ( 60,  60, 60)

def compute_camera(player, World):
    cam_x = player.x + TILE_SIZE / 2 - RENDER_WIDTH  / 2
    cam_y = player.y + TILE_SIZE / 2 - RENDER_HEIGHT / 2
    cam_x = max(0, min(cam_x, World.pixel_width()  - RENDER_WIDTH))
    cam_y = max(0, min(cam_y, World.pixel_height() - RENDER_HEIGHT))
    return cam_x, cam_y


def spawn_npcs(world, rng):
    npcs = []
    for _ in range(NPC_COUNT):
        tx, ty = find_open_tile(world.map_data, rng)
        sprite  = rng.choice(CIVILIAN_SPRITES)
        npcs.append(NPC(tx * TILE_SIZE, ty * TILE_SIZE, sprite, rng))
    return npcs

def spawn_cop(world, rng, player):
    """Spawn a cop close to the player, but just outside the screen."""
    cam_x, cam_y = compute_camera(player, world)
    screen = pygame.Rect(int(cam_x), int(cam_y), RENDER_WIDTH, RENDER_HEIGHT)
    screen.inflate_ip(TILE_SIZE, TILE_SIZE)

    center_x, center_y = player.get_rect().center
    distances = world.distances_to(center_x // TILE_SIZE, center_y // TILE_SIZE)
    spots = [
        (x, y) for (x, y), steps in distances.items()
        if steps <= COP_SPAWN_MAX_STEPS
        and not screen.colliderect((x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE))
    ]
    if spots:
        tx, ty = rng.choice(spots)
    else:
        tx, ty = find_open_tile(world.map_data, rng)
    return Cop(tx * TILE_SIZE, ty * TILE_SIZE, COP_SPRITE, rng)

def spawn_money_random(world, rng): # we have a 1% chance to find money randomly on the floor
    while True:
        tx, ty  = find_open_tile(world.map_data, rng)
        tile = world.tile_at(tx, ty)
        if tile in (ROAD, SIDEWALK):
            break
    return {
        "x": tx * TILE_SIZE + TILE_SIZE // 2,
        "y": ty * TILE_SIZE + TILE_SIZE // 2,
        "value": MONEY_VALUE
    }


def find_adjacent_job_sites(world, player):
    cx = player.x + player.width / 2
    cy = player.y + player.height / 2
    tx = int(cx // TILE_SIZE)
    ty = int(cy // TILE_SIZE)

    sites = []
    for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
        job = JOB_SITE_DEFS.get(world.tile_at(tx + dx, ty + dy))
        if job is not None:
            sites.append(job)
    return sites


def job_prompt_text(job):
    if job["type"] == "illegal":
        return f"Press {JOB_PROMPT_KEY} to do illegal job: {job['name']} (+${job['pay']}, +{job['wanted']} wanted)"
    return f"Press {JOB_PROMPT_KEY} to do job: {job['name']} (+${job['pay']})"


def draw_hud(surface, player, wanted_level):
    """
    Draw the HUD directly onto the small render_surface (before scaling),
    so it stays crisp at native resolution.

    Layout (top-left corner):
      ♥ health bar (green → red as HP drops)
      ★ wanted stars (1-5)
      weapon indicator text
    """
    pad = 3

    # ── Health bar ───────────────────────────────────────────────────────────
    bar_w  = 60
    bar_h  = 6
    bar_x  = pad
    bar_y  = pad

    # Background (dark red)
    pygame.draw.rect(surface, (120, 20, 20), (bar_x, bar_y, bar_w, bar_h))

    # Foreground (bright green → orange → red based on HP %)
    hp_pct  = player.hp / player.max_hp
    fill_w  = int(bar_w * hp_pct)
    if hp_pct > 0.5:
        bar_color = (50, 200, 50)
    elif hp_pct > 0.25:
        bar_color = (220, 160, 0)
    else:
        bar_color = (220, 40, 40)

    if fill_w > 0:
        pygame.draw.rect(surface, bar_color, (bar_x, bar_y, fill_w, bar_h))
    # Thin white border
    pygame.draw.rect(surface, (200, 200, 200), (bar_x, bar_y, bar_w, bar_h), 1)

    # ── Wanted stars ─────────────────────────────────────────────────────────
    star_y   = bar_y + bar_h + 3
    star_size = 5
    star_gap  = 2
    for i in range(WANTED_MAX):
        color = STAR_FULL if i < wanted_level else STAR_EMPTY
        sx = pad + i * (star_size + star_gap)
        pygame.draw.rect(surface, color, (sx, star_y, star_size, star_size))

    weapon_color = (255, 255, 100) if player.weapon == "gun" else (200, 200, 200)
    wx = pad
    wy = star_y + star_size + 3
    pygame.draw.rect(surface, weapon_color, (wx, wy, 5, 5))

    # Top-right money + xp
    font = pygame.font.Font(None, 16)
    money_text = font.render(f"${player.money}", True, MONEY_COLOR)
    mx = RENDER_WIDTH - money_text.get_width() - pad
    my = pad
    surface.blit(money_text, (mx, my))

    xp_x = RENDER_WIDTH - XP_BAR_WIDTH - pad
    xp_y = my + money_text.get_height() + 4
    level_text = font.render(f"LV {player.level}", True, (230, 230, 230))
    surface.blit(level_text, (xp_x, my))
    xp_pct = min(1.0, player.xp / player.xp_to_next_level)
    pygame.draw.rect(surface, (40, 40, 40), (xp_x, xp_y, XP_BAR_WIDTH, XP_BAR_HEIGHT))
    pygame.draw.rect(surface, XP_BAR_COLOR, (xp_x, xp_y, int(XP_BAR_WIDTH * xp_pct), XP_BAR_HEIGHT))
    pygame.draw.rect(surface, (200, 200, 200), (xp_x, xp_y, XP_BAR_WIDTH, XP_BAR_HEIGHT), 1)


def show_game_over(window, clock, player):
    surface = pygame.Surface((RENDER_WIDTH, RENDER_HEIGHT))
    title_font = pygame.font.Font(None, 36)
    body_font = pygame.font.Font(None, 20)
    small_font = pygame.font.Font(None, 16)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_r, pygame.K_SPACE):
                    return True
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    return False

        surface.fill((12, 14, 24))
        panel = pygame.Rect(35, 42, RENDER_WIDTH - 70, RENDER_HEIGHT - 84)
        pygame.draw.rect(surface, (34, 38, 54), panel)
        pygame.draw.rect(surface, (190, 55, 55), panel, 2)

        title = title_font.render("GAME OVER", True, (245, 90, 80))
        stats = body_font.render(
            f"Money: ${player.money}   Level: {player.level}   XP: {player.xp}", True, (230, 230, 230)
        )
        restart = small_font.render("ENTER / R  -  Restart", True, (120, 230, 150))
        quit_text = small_font.render("ESC / Q  -  Quit", True, (190, 195, 210))

        surface.blit(title, title.get_rect(center=(RENDER_WIDTH // 2, 78)))
        surface.blit(stats, stats.get_rect(center=(RENDER_WIDTH // 2, 116)))
        surface.blit(restart, restart.get_rect(center=(RENDER_WIDTH // 2, 151)))
        surface.blit(quit_text, quit_text.get_rect(center=(RENDER_WIDTH // 2, 174)))

        scaled = pygame.transform.scale(surface, (WINDOW_WIDTH, WINDOW_HEIGHT))
        window.blit(scaled, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)


def run_game(window, clock):
    render_surface = pygame.Surface((RENDER_WIDTH, RENDER_HEIGHT))

    world = World()
    rng   = random.Random(123)

    tx, ty = find_open_tile(world.map_data, random.Random(1))
    player = Player(tx * TILE_SIZE, ty * TILE_SIZE)
    player.money =  50
    player.xp = 0
    player.xp_to_next_level = XP_TO_LEVEL   
    npcs   = spawn_npcs(world, rng)
    money_pickups = []
    job_message = ""
    job_message_timer = 0.0

    def spawn_cops_4_crime():
        # At most one living cop per wanted star
        cops = sum(1 for n in npcs if n.is_cop and n.alive)
        for _ in range(min(COP_SPAWN_ON_CRIME, wanted_level - cops)):
            npcs.append(spawn_cop(world, rng, player))

    def cop_is_leaving(npc):
        """True for cops that are off screen once the player is forgiven."""
        if not npc.is_cop or wanted_level > 0:
            return False
        dx, dy = npc.x - player.x, npc.y - player.y
        return dx * dx + dy * dy > COP_LEAVE_DISTANCE ** 2

    # Wanted system state
    wanted_level       = 0          # 0-5 stars
    wanted_decay_timer = 0.0        # counts up; resets when player hits someone

    running = True
    while running:
        # Cap dt so a lag spike can't move the player through a wall
        dt = min(clock.tick(FPS) / 1000.0, MAX_DT)

        # ── Events ────────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    player.try_attack()
                elif event.key == pygame.K_f:
                    player.try_shoot()
                elif event.key == pygame.K_e:
                    job_sites = find_adjacent_job_sites(world, player)
                    if job_sites:
                        job = job_sites[0]
                        if player.can_do_job():
                            player.do_job(job)
                            if job["type"] == "illegal":
                                wanted_level = min(WANTED_MAX, wanted_level + job["wanted"])
                                wanted_decay_timer = 0.0
                                spawn_cops_4_crime()
                            job_message = f"{job['name']} earned ${job['pay']}"
                        else:
                            job_message = "Wait before working again"
                        job_message_timer = JOB_MESSAGE_DURATION

        # ── Update ────────────────────────────────────────────────────────────
        keys = pygame.key.get_pressed()
        player.handle_input(keys, dt, world)

        player_rect = player.get_rect()

        # Sword hits
        if player.is_attacking:
            attack_rect = player.get_attack_rect()
            for npc in list(npcs):   # a copy, because hits add cops to npcs
                # Each swing can hit the same NPC only once
                if npc.alive and npc not in player.hit_this_swing:
                    if attack_rect.colliderect(npc.get_rect()):
                        player.hit_this_swing.append(npc)
                        npc.take_hit(SWORD_DAMAGE)
                        # Each sword hit adds to the chaos meter
                        wanted_level       = min(WANTED_MAX, wanted_level + 1)
                        wanted_decay_timer = 0.0   # reset decay clock
                        # XP only for a kill, but every hit alerts the cops
                        if not npc.alive:
                            player.earn_xp(XP_PER_KILL)
                        spawn_cops_4_crime()

        # Bullet hits
        for bullet in player.bullets:
            if not bullet.alive:
                continue
            for npc in npcs:
                if npc.alive and bullet.get_rect().colliderect(npc.get_rect()):
                    npc.take_hit(BULLET_DAMAGE)
                    bullet.alive = False
                    wanted_level       = min(WANTED_MAX, wanted_level + 1)
                    wanted_decay_timer = 0.0
                    # XP only for a kill, but every hit alerts the cops
                    if not npc.alive:
                        player.earn_xp(XP_PER_KILL)
                    spawn_cops_4_crime()
                    break

        # Update NPCs; collect any contact damage they want to deal
        for npc in npcs:
            npc.update(dt, world, player_rect, wanted_level)
            if npc._wants_to_damage_player:
                player.take_damage(NPC_CONTACT_DAMAGE)

        # Remove dead NPCs, and cops that have given up on you
        npcs = [n for n in npcs if n.alive and not cop_is_leaving(n)]

        # Money spawn (random on roads/sidewalks) and pickup handling
        if rng.random() < MONEY_SPAWN_CHANCE_PER_SECOND * dt:
            money_pickups.append(spawn_money_random(world, rng))

        new_money_pickups = []
        for pickup in money_pickups:
            pickup_rect = pygame.Rect(
                int(pickup["x"] - MONEY_PICKUP_SIZE / 2),
                int(pickup["y"] - MONEY_PICKUP_SIZE / 2),
                MONEY_PICKUP_SIZE, MONEY_PICKUP_SIZE
            )
            if player_rect.colliderect(pickup_rect):
                player.earn_money(pickup["value"])
                player.earn_xp(XP_PER_PICKUP)
            else:
                new_money_pickups.append(pickup)
        money_pickups = new_money_pickups

        # Wanted decay: reduce one star if player lays low long enough
        if wanted_level > 0:
            wanted_decay_timer += dt
            if wanted_decay_timer >= WANTED_DECAY_TIME:
                wanted_level       = max(0, wanted_level - 1)
                wanted_decay_timer = 0.0

        if job_message_timer > 0:
            job_message_timer -= dt
            if job_message_timer <= 0:
                job_message = ""

        # Check player death
        if not player.alive:
            running = False

        cam_x, cam_y = compute_camera(player, world)

        # ── Draw ──────────────────────────────────────────────────────────────
        render_surface.fill(BLACK)
        world.draw(render_surface, cam_x, cam_y)

        # Draw money pickups
        for pickup in money_pickups:
            px = int(pickup["x"] - cam_x)
            py = int(pickup["y"] - cam_y)
            pygame.draw.rect(render_surface, MONEY_COLOR,
                             (px - MONEY_PICKUP_SIZE//2, py - MONEY_PICKUP_SIZE//2,
                              MONEY_PICKUP_SIZE, MONEY_PICKUP_SIZE))

        for npc in npcs:
            npc.draw(render_surface, cam_x, cam_y)
        player.draw(render_surface, cam_x, cam_y)

        draw_hud(render_surface, player, wanted_level)

        font = pygame.font.Font(None, 16)
        prompt_y = RENDER_HEIGHT - 18
        job_sites = find_adjacent_job_sites(world, player)
        if job_sites:
            prompt_text = font.render(job_prompt_text(job_sites[0]), True, (255, 255, 255))
            render_surface.blit(prompt_text, (4, prompt_y - prompt_text.get_height()))
            prompt_y -= prompt_text.get_height() + 4

        if job_message:
            message_text = font.render(job_message, True, (180, 220, 255))
            render_surface.blit(message_text, (4, prompt_y - message_text.get_height()))

        scaled = pygame.transform.scale(render_surface, (WINDOW_WIDTH, WINDOW_HEIGHT))
        window.blit(scaled, (0, 0))
        pygame.display.flip()

    if not player.alive:
        return show_game_over(window, clock, player)
    return False


def main():
    pygame.init()
    pygame.display.set_caption("Pixel City")
    window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    while run_game(window, clock):
        pass

    pygame.quit()


if __name__ == "__main__":
    main()