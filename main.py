import math
import random
import sys
from dataclasses import dataclass

import pygame


WIDTH = 1000
HEIGHT = 650
FPS = 60

BG = (12, 17, 28)
PANEL = (22, 31, 48)
GRID = (31, 42, 62)
PATH = (56, 74, 105)
PATH_EDGE = (93, 122, 170)
TEXT = (230, 237, 246)
MUTED = (143, 159, 184)
CYAN = (67, 210, 255)
GREEN = (83, 220, 132)
YELLOW = (255, 204, 92)
ORANGE = (255, 139, 79)
RED = (255, 84, 102)
PURPLE = (169, 117, 255)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


PATH_POINTS = [
    (0, 230),
    (170, 230),
    (170, 430),
    (390, 430),
    (390, 170),
    (620, 170),
    (620, 500),
    (820, 500),
    (820, 300),
    (1000, 300),
]


@dataclass
class TowerType:
    name: str
    cost: int
    damage: int
    range: int
    cooldown: float
    color: tuple[int, int, int]
    hotkey: str
    slow_factor: float = 1.0
    slow_duration: float = 0.0


TOWER_TYPES = [
    TowerType("Firewall", 105, 20, 135, 0.76, CYAN, "1"),
    TowerType("Debugger", 130, 36, 128, 1.18, PURPLE, "2", 0.45, 1.25),
    TowerType("Patch", 125, 11, 155, 0.34, GREEN, "3"),
]


ENEMY_TYPES = {
    "bug": {
        "name": "Bug",
        "health": 54,
        "speed": 70,
        "reward": 11,
        "color": RED,
        "leak_damage": 1,
        "radius": 13,
    },
    "runner": {
        "name": "Script",
        "health": 40,
        "speed": 122,
        "reward": 15,
        "color": YELLOW,
        "leak_damage": 2,
        "radius": 11,
    },
    "tank": {
        "name": "Malware",
        "health": 150,
        "speed": 48,
        "reward": 28,
        "color": ORANGE,
        "leak_damage": 2,
        "radius": 16,
    },
    "boss": {
        "name": "Kernel Panic",
        "health": 430,
        "speed": 42,
        "reward": 105,
        "color": PURPLE,
        "leak_damage": 3,
        "radius": 22,
    },
}


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def point_to_segment_distance(point, start, end):
    px, py = point
    sx, sy = start
    ex, ey = end
    dx = ex - sx
    dy = ey - sy
    if dx == 0 and dy == 0:
        return distance(point, start)

    t = ((px - sx) * dx + (py - sy) * dy) / (dx * dx + dy * dy)
    t = max(0, min(1, t))
    closest = (sx + t * dx, sy + t * dy)
    return distance(point, closest)


def is_on_path(point, margin=54):
    return any(
        point_to_segment_distance(point, start, end) < margin
        for start, end in zip(PATH_POINTS, PATH_POINTS[1:])
    )


class Enemy:
    def __init__(self, enemy_type, wave_number):
        data = ENEMY_TYPES[enemy_type]
        self.x, self.y = PATH_POINTS[0]
        health_scale = 1 + wave_number * 0.22
        self.name = data["name"]
        self.health = int(data["health"] * health_scale)
        self.max_health = self.health
        self.speed = data["speed"] + wave_number * 6
        self.reward = data["reward"] + wave_number * 2
        self.color = data["color"]
        self.leak_damage = data["leak_damage"]
        self.radius = data["radius"]
        self.slow_timer = 0
        self.slow_factor = 1
        self.segment = 1
        self.alive = True
        self.reached_base = False
        self.travel = 0

    @property
    def pos(self):
        return (self.x, self.y)

    def update(self, dt):
        if not self.alive:
            return

        if self.slow_timer > 0:
            self.slow_timer = max(0, self.slow_timer - dt)

        current_speed = self.speed * (self.slow_factor if self.slow_timer > 0 else 1)
        remaining = current_speed * dt
        while remaining > 0 and self.segment < len(PATH_POINTS):
            target = PATH_POINTS[self.segment]
            dx = target[0] - self.x
            dy = target[1] - self.y
            dist = math.hypot(dx, dy)

            if dist <= remaining:
                self.x, self.y = target
                self.travel += dist
                remaining -= dist
                self.segment += 1
            else:
                self.x += dx / dist * remaining
                self.y += dy / dist * remaining
                self.travel += remaining
                remaining = 0

        if self.segment >= len(PATH_POINTS):
            self.alive = False
            self.reached_base = True

    def take_damage(self, amount):
        self.health -= amount
        if self.health <= 0:
            self.alive = False

    def apply_slow(self, factor, duration):
        if duration <= 0:
            return
        self.slow_factor = min(self.slow_factor, factor)
        self.slow_timer = max(self.slow_timer, duration)

    def draw(self, surface):
        wobble = random.randint(-1, 1)
        size = self.radius * 2
        rect = pygame.Rect(0, 0, size + 2, size)
        rect.center = (int(self.x), int(self.y + wobble))
        pygame.draw.rect(surface, self.color, rect, border_radius=6)
        pygame.draw.rect(surface, WHITE, rect, 2, border_radius=6)
        pygame.draw.line(surface, BLACK, (rect.left + 6, rect.top + 7), (rect.right - 6, rect.top + 7), 2)
        if self.slow_timer > 0:
            pygame.draw.circle(surface, CYAN, rect.center, self.radius + 7, 2)

        health_width = 34
        health_ratio = max(0, self.health / self.max_health)
        bar_bg = pygame.Rect(rect.centerx - health_width // 2, rect.top - 10, health_width, 5)
        bar_fill = pygame.Rect(bar_bg.x, bar_bg.y, int(health_width * health_ratio), 5)
        pygame.draw.rect(surface, BLACK, bar_bg)
        pygame.draw.rect(surface, GREEN, bar_fill)


class Projectile:
    def __init__(self, start, target, damage, color, slow_factor=1.0, slow_duration=0.0):
        self.x, self.y = start
        self.target = target
        self.damage = damage
        self.color = color
        self.slow_factor = slow_factor
        self.slow_duration = slow_duration
        self.speed = 430
        self.active = True

    def update(self, dt):
        if not self.active or not self.target.alive:
            self.active = False
            return

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        if dist < self.target.radius + 5:
            self.target.take_damage(self.damage)
            self.target.apply_slow(self.slow_factor, self.slow_duration)
            self.active = False
            return

        self.x += dx / dist * self.speed * dt
        self.y += dy / dist * self.speed * dt

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), 5)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 5, 1)


class Tower:
    def __init__(self, pos, tower_type):
        self.x, self.y = pos
        self.type = tower_type
        self.level = 1
        self.total_spent = tower_type.cost
        self.cooldown_left = 0

    @property
    def pos(self):
        return (self.x, self.y)

    @property
    def damage(self):
        return int(self.type.damage * (1 + (self.level - 1) * 0.35))

    @property
    def range(self):
        return int(self.type.range + (self.level - 1) * 12)

    @property
    def cooldown(self):
        return max(0.20, self.type.cooldown * (1 - (self.level - 1) * 0.08))

    @property
    def upgrade_cost(self):
        return int(self.type.cost * (0.80 + self.level * 0.48))

    def update(self, dt, enemies, projectiles):
        self.cooldown_left = max(0, self.cooldown_left - dt)
        if self.cooldown_left > 0:
            return

        target = self.find_target(enemies)
        if target:
            projectiles.append(
                Projectile(
                    self.pos,
                    target,
                    self.damage,
                    self.type.color,
                    self.type.slow_factor,
                    self.type.slow_duration,
                )
            )
            self.cooldown_left = self.cooldown

    def find_target(self, enemies):
        in_range = [
            enemy for enemy in enemies
            if enemy.alive and distance(self.pos, enemy.pos) <= self.range
        ]
        if not in_range:
            return None
        return max(in_range, key=lambda enemy: enemy.travel)

    def draw(self, surface):
        pygame.draw.circle(surface, self.type.color, (int(self.x), int(self.y)), 23)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 23, 2)
        pygame.draw.circle(surface, PANEL, (int(self.x), int(self.y)), 9)
        level_font = pygame.font.SysFont("arial", 14, bold=True)
        label = level_font.render(str(self.level), True, WHITE)
        surface.blit(label, label.get_rect(center=(self.x, self.y)))

    def draw_range(self, surface):
        range_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(
            range_surface,
            (*self.type.color, 32),
            (int(self.x), int(self.y)),
            self.range,
        )
        surface.blit(range_surface, (0, 0))


class Button:
    def __init__(self, rect, label, color=CYAN):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.color = color

    def draw(self, surface, font, mouse_pos):
        hovered = self.rect.collidepoint(mouse_pos)
        fill = tuple(min(255, channel + 26) for channel in self.color) if hovered else self.color
        pygame.draw.rect(surface, fill, self.rect, border_radius=8)
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=8)
        text = font.render(self.label, True, BLACK)
        surface.blit(text, text.get_rect(center=self.rect.center))

    def was_clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Byte Defense")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22)
        self.big_font = pygame.font.SysFont("arial", 54, bold=True)
        self.small_font = pygame.font.SysFont("arial", 16)

        self.state = "menu"
        self.start_button = Button((390, 365, 220, 54), "Iniciar defesa", GREEN)
        self.quit_button = Button((390, 435, 220, 54), "Sair", RED)
        self.reset()

    def reset(self):
        self.lives = 10
        self.money = 260
        self.score = 0
        self.wave = 0
        self.max_waves = 5
        self.max_towers = 6
        self.selected_tower = 0
        self.selected_built_tower = None
        self.towers = []
        self.enemies = []
        self.projectiles = []
        self.spawn_queue = []
        self.spawn_timer = 0
        self.spawning = False
        self.victory = False
        self.wave_bonus_ready = False
        self.leaks_this_wave = 0
        self.message = "Construa torres e pressione Espaco para iniciar a onda"

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            if self.state == "playing":
                self.update(dt)
            self.draw()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.quit()
                if self.state == "ended" and event.key == pygame.K_r:
                    self.reset()
                    self.state = "playing"
                if self.state == "playing":
                    if event.key == pygame.K_1:
                        self.selected_tower = 0
                    if event.key == pygame.K_2:
                        self.selected_tower = 1
                    if event.key == pygame.K_3:
                        self.selected_tower = 2
                    if event.key == pygame.K_SPACE:
                        self.start_wave()
                    if event.key == pygame.K_u:
                        self.upgrade_selected_tower()
                    if event.key == pygame.K_x:
                        self.sell_selected_tower()

            if self.state == "playing" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_click(event.pos)

            if self.state == "menu":
                if self.start_button.was_clicked(event):
                    self.state = "playing"
                if self.quit_button.was_clicked(event):
                    self.quit()

    def update(self, dt):
        self.update_spawning(dt)

        for enemy in self.enemies:
            enemy.update(dt)

        for tower in self.towers:
            tower.update(dt, self.enemies, self.projectiles)

        for projectile in self.projectiles:
            projectile.update(dt)

        self.handle_enemy_results()
        self.projectiles = [projectile for projectile in self.projectiles if projectile.active]
        self.enemies = [enemy for enemy in self.enemies if enemy.alive]
        self.check_end_conditions()

    def handle_click(self, pos):
        if pos[1] < 82 or pos[1] > HEIGHT - 82:
            return

        clicked_tower = self.get_tower_at(pos)
        if clicked_tower:
            self.selected_built_tower = clicked_tower
            self.message = (
                f"{clicked_tower.type.name} nivel {clicked_tower.level}: "
                "U melhora, X vende"
            )
            return

        if self.spawning or self.enemies:
            self.message = "Ataque em andamento: construcao bloqueada"
            return

        if len(self.towers) >= self.max_towers:
            self.message = f"Limite de {self.max_towers} torres atingido"
            return

        tower_type = TOWER_TYPES[self.selected_tower]
        if self.money < tower_type.cost:
            self.message = f"Creditos insuficientes para {tower_type.name}"
            return

        if is_on_path(pos):
            self.message = "Nao da para construir na trilha de dados"
            return

        if any(distance(pos, tower.pos) < 72 for tower in self.towers):
            self.message = "Torres precisam de mais espaco"
            return

        self.towers.append(Tower(pos, tower_type))
        self.selected_built_tower = self.towers[-1]
        self.money -= tower_type.cost
        self.message = f"{tower_type.name} instalada"

    def get_tower_at(self, pos):
        for tower in reversed(self.towers):
            if distance(pos, tower.pos) <= 26:
                return tower
        return None

    def upgrade_selected_tower(self):
        tower = self.selected_built_tower
        if not tower or tower not in self.towers:
            self.message = "Selecione uma torre para melhorar"
            return
        if self.spawning or self.enemies:
            self.message = "So da para melhorar entre ondas"
            return
        if tower.level >= 3:
            self.message = "Essa torre ja esta no nivel maximo"
            return
        if self.money < tower.upgrade_cost:
            self.message = f"Melhoria custa {tower.upgrade_cost} creditos"
            return

        self.money -= tower.upgrade_cost
        tower.total_spent += tower.upgrade_cost
        tower.level += 1
        self.message = f"{tower.type.name} melhorada para nivel {tower.level}"

    def sell_selected_tower(self):
        tower = self.selected_built_tower
        if not tower or tower not in self.towers:
            self.message = "Selecione uma torre para vender"
            return
        if self.spawning or self.enemies:
            self.message = "So da para vender entre ondas"
            return

        refund = int(tower.total_spent * 0.45)
        self.money += refund
        self.towers.remove(tower)
        self.selected_built_tower = None
        self.message = f"Torre vendida por {refund} creditos"

    def start_wave(self):
        if self.spawning or self.enemies:
            self.message = "Defenda a onda atual primeiro"
            return

        if not self.towers:
            self.message = "Construa ao menos uma torre antes da primeira onda"
            return

        if self.wave >= self.max_waves:
            return

        self.wave += 1
        self.spawn_queue = self.build_wave(self.wave)
        self.spawn_timer = 0
        self.spawning = True
        self.leaks_this_wave = 0
        self.message = f"Onda {self.wave} iniciada"

    def build_wave(self, wave_number):
        plans = {
            1: ["bug", "bug", "runner", "bug", "bug", "runner"],
            2: ["runner", "bug", "runner", "tank", "bug", "runner", "bug", "runner"],
            3: ["runner", "runner", "tank", "bug", "tank", "runner", "bug", "runner", "bug", "runner"],
            4: ["tank", "runner", "tank", "runner", "bug", "tank", "runner", "bug", "tank", "runner"],
            5: ["runner", "tank", "runner", "tank", "bug", "runner", "tank", "runner", "boss"],
        }
        return [Enemy(enemy_type, wave_number) for enemy_type in plans[wave_number]]

    def update_spawning(self, dt):
        if not self.spawning:
            return

        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and self.spawn_queue:
            self.enemies.append(self.spawn_queue.pop(0))
            self.spawn_timer = max(0.22, 0.62 - self.wave * 0.07)

        if not self.spawn_queue:
            self.spawning = False

    def handle_enemy_results(self):
        for enemy in self.enemies:
            if not enemy.alive and enemy.reached_base:
                self.lives -= enemy.leak_damage
                self.leaks_this_wave += enemy.leak_damage
                self.message = f"{enemy.name} causou {enemy.leak_damage} dano ao servidor"
            elif not enemy.alive:
                self.money += enemy.reward
                self.score += enemy.reward * 10

    def check_end_conditions(self):
        if self.lives <= 0:
            self.victory = False
            self.state = "ended"
            return

        wave_finished = self.wave == self.max_waves and not self.spawning and not self.enemies
        if wave_finished:
            self.victory = True
            self.score += self.lives * 100
            self.state = "ended"
            return

        between_waves = self.wave > 0 and not self.spawning and not self.enemies
        if between_waves and not self.wave_bonus_ready:
            bonus = 35 + self.wave * 8 if self.leaks_this_wave == 0 else 18
            self.money += bonus
            self.wave_bonus_ready = True
            if self.leaks_this_wave == 0:
                self.message = f"Onda perfeita: +{bonus} creditos. Prepare a proxima defesa"
            else:
                self.message = f"Onda com vazamento: so +{bonus} creditos"
        if self.spawning or self.enemies:
            self.wave_bonus_ready = False

    def draw(self):
        self.screen.fill(BG)
        self.draw_background()

        if self.state == "menu":
            self.draw_menu()
        elif self.state == "playing":
            self.draw_game()
        elif self.state == "ended":
            self.draw_game()
            self.draw_end_screen()

        pygame.display.flip()

    def draw_background(self):
        for x in range(0, WIDTH, 40):
            pygame.draw.line(self.screen, GRID, (x, 0), (x, HEIGHT), 1)
        for y in range(0, HEIGHT, 40):
            pygame.draw.line(self.screen, GRID, (0, y), (WIDTH, y), 1)

        for start, end in zip(PATH_POINTS, PATH_POINTS[1:]):
            pygame.draw.line(self.screen, PATH_EDGE, start, end, 54)
            pygame.draw.line(self.screen, PATH, start, end, 42)

        pygame.draw.rect(self.screen, PANEL, (0, 0, WIDTH, 78))
        pygame.draw.rect(self.screen, PANEL, (0, HEIGHT - 76, WIDTH, 76))

    def draw_menu(self):
        mouse_pos = pygame.mouse.get_pos()
        title = self.big_font.render("Byte Defense", True, CYAN)
        subtitle = self.font.render("Proteja o servidor contra scripts, malwares e um boss final.", True, TEXT)
        hint = self.small_font.render("Construa, melhore e venda torres antes que a energia do servidor acabe.", True, MUTED)

        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 210)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 275)))
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 315)))
        self.start_button.draw(self.screen, self.font, mouse_pos)
        self.quit_button.draw(self.screen, self.font, mouse_pos)

    def draw_game(self):
        for tower in self.towers:
            if tower == self.selected_built_tower or distance(pygame.mouse.get_pos(), tower.pos) < 26:
                tower.draw_range(self.screen)

        for tower in self.towers:
            tower.draw(self.screen)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        for projectile in self.projectiles:
            projectile.draw(self.screen)

        if self.state == "playing":
            self.draw_build_preview()

        self.draw_server()
        self.draw_hud()
        self.draw_tower_picker()
        self.draw_selected_panel()

    def draw_build_preview(self):
        pos = pygame.mouse.get_pos()
        if pos[1] < 82 or pos[1] > HEIGHT - 82:
            return

        tower_type = TOWER_TYPES[self.selected_tower]
        blocked = (
            is_on_path(pos)
            or any(distance(pos, tower.pos) < 72 for tower in self.towers)
            or len(self.towers) >= self.max_towers
            or self.spawning
            or bool(self.enemies)
        )
        can_buy = self.money >= tower_type.cost
        color = tower_type.color if can_buy and not blocked else RED
        alpha = 90 if can_buy and not blocked else 55

        preview = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(preview, (*color, 26), pos, tower_type.range)
        pygame.draw.circle(preview, (*color, alpha), pos, 23)
        self.screen.blit(preview, (0, 0))

    def draw_server(self):
        color = GREEN if self.lives > 4 else YELLOW if self.lives > 2 else RED
        pygame.draw.rect(self.screen, color, (920, 252, 54, 96), border_radius=8)
        pygame.draw.rect(self.screen, WHITE, (920, 252, 54, 96), 2, border_radius=8)
        for y in (272, 300, 328):
            pygame.draw.circle(self.screen, PANEL, (947, y), 6)

    def draw_hud(self):
        items = [
            f"Vidas: {self.lives}",
            f"Creditos: {self.money}",
            f"Pontos: {self.score}",
            f"Onda: {self.wave}/{self.max_waves}",
            f"Torres: {len(self.towers)}/{self.max_towers}",
        ]
        x = 24
        for item in items:
            text = self.font.render(item, True, TEXT)
            self.screen.blit(text, (x, 24))
            x += text.get_width() + 34

        msg = self.small_font.render(self.message, True, MUTED)
        self.screen.blit(msg, (24, HEIGHT - 45))
        help_text = self.small_font.render("Entre ondas: construir/melhorar/vender | Ataque: apenas defender | U melhora | X vende", True, MUTED)
        self.screen.blit(help_text, (24, HEIGHT - 24))
        preview = self.small_font.render(self.next_wave_text(), True, YELLOW)
        self.screen.blit(preview, (690, 24))

    def draw_tower_picker(self):
        x = 600
        y = HEIGHT - 61
        for index, tower_type in enumerate(TOWER_TYPES):
            rect = pygame.Rect(x, y, 122, 46)
            selected = index == self.selected_tower
            color = tower_type.color if selected else PANEL
            pygame.draw.rect(self.screen, color, rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE if selected else GRID, rect, 2, border_radius=8)
            label = self.small_font.render(f"{tower_type.hotkey} {tower_type.name}", True, BLACK if selected else TEXT)
            cost = self.small_font.render(f"${tower_type.cost}", True, BLACK if selected else MUTED)
            self.screen.blit(label, (rect.x + 10, rect.y + 8))
            self.screen.blit(cost, (rect.x + 10, rect.y + 25))
            x += 132

    def draw_selected_panel(self):
        tower = self.selected_built_tower
        if not tower or tower not in self.towers:
            return

        rect = pygame.Rect(760, 92, 214, 112)
        pygame.draw.rect(self.screen, PANEL, rect, border_radius=8)
        pygame.draw.rect(self.screen, tower.type.color, rect, 2, border_radius=8)
        lines = [
            f"{tower.type.name} nivel {tower.level}",
            f"Dano {tower.damage} | Alcance {tower.range}",
            f"Velocidade {tower.cooldown:.2f}s",
        ]
        if tower.level < 3:
            lines.append(f"U melhora: ${tower.upgrade_cost}")
        else:
            lines.append("Nivel maximo")
        lines.append(f"X vende: ${int(tower.total_spent * 0.55)}")

        for index, line in enumerate(lines):
            color = TEXT if index == 0 else MUTED
            rendered = self.small_font.render(line, True, color)
            self.screen.blit(rendered, (rect.x + 12, rect.y + 12 + index * 19))

        pygame.draw.circle(self.screen, WHITE, (int(tower.x), int(tower.y)), 29, 2)

    def next_wave_text(self):
        if self.wave >= self.max_waves and not self.enemies and not self.spawning:
            return "Ultima onda finalizada"
        if self.spawning or self.enemies:
            return f"Ataque em andamento: onda {self.wave} | construcao bloqueada"

        next_wave = self.wave + 1
        plans = {
            1: "Bug + Script rapido",
            2: "Primeiro Malware",
            3: "Mais resistencia",
            4: "Pressao alta",
            5: "Dois Kernel Panic",
        }
        return f"Proxima onda {next_wave}: {plans.get(next_wave, 'desconhecida')}"

    def draw_end_screen(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        self.screen.blit(overlay, (0, 0))
        title_text = "Servidor protegido" if self.victory else "Servidor invadido"
        detail_text = "Voce venceu todas as 5 ondas" if self.victory else "Os bugs derrubaram a defesa"
        title_color = GREEN if self.victory else RED
        title = self.big_font.render(title_text, True, title_color)
        detail = self.font.render(detail_text, True, TEXT)
        score = self.font.render(f"Pontuacao final: {self.score}", True, CYAN)
        text = self.font.render("Pressione R para jogar novamente", True, TEXT)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 270)))
        self.screen.blit(detail, detail.get_rect(center=(WIDTH // 2, 330)))
        self.screen.blit(score, score.get_rect(center=(WIDTH // 2, 365)))
        self.screen.blit(text, text.get_rect(center=(WIDTH // 2, 410)))

    def quit(self):
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
