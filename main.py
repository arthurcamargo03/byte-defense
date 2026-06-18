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


TOWER_TYPES = [
    TowerType("Firewall", 80, 20, 145, 0.65, CYAN, "1"),
    TowerType("Debugger", 120, 45, 125, 1.15, PURPLE, "2"),
    TowerType("Patch", 95, 12, 165, 0.32, GREEN, "3"),
]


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
    def __init__(self, health, speed, reward, color=RED):
        self.x, self.y = PATH_POINTS[0]
        self.health = health
        self.max_health = health
        self.speed = speed
        self.reward = reward
        self.color = color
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

        remaining = self.speed * dt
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

    def draw(self, surface):
        wobble = random.randint(-1, 1)
        rect = pygame.Rect(0, 0, 28, 24)
        rect.center = (int(self.x), int(self.y + wobble))
        pygame.draw.rect(surface, self.color, rect, border_radius=6)
        pygame.draw.rect(surface, WHITE, rect, 2, border_radius=6)
        pygame.draw.line(surface, BLACK, (rect.left + 6, rect.top + 7), (rect.right - 6, rect.top + 7), 2)

        health_width = 34
        health_ratio = max(0, self.health / self.max_health)
        bar_bg = pygame.Rect(rect.centerx - health_width // 2, rect.top - 10, health_width, 5)
        bar_fill = pygame.Rect(bar_bg.x, bar_bg.y, int(health_width * health_ratio), 5)
        pygame.draw.rect(surface, BLACK, bar_bg)
        pygame.draw.rect(surface, GREEN, bar_fill)


class Projectile:
    def __init__(self, start, target, damage, color):
        self.x, self.y = start
        self.target = target
        self.damage = damage
        self.color = color
        self.speed = 430
        self.active = True

    def update(self, dt):
        if not self.active or not self.target.alive:
            self.active = False
            return

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        if dist < 12:
            self.target.take_damage(self.damage)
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
        self.cooldown_left = 0

    @property
    def pos(self):
        return (self.x, self.y)

    def update(self, dt, enemies, projectiles):
        self.cooldown_left = max(0, self.cooldown_left - dt)
        if self.cooldown_left > 0:
            return

        target = self.find_target(enemies)
        if target:
            projectiles.append(Projectile(self.pos, target, self.type.damage, self.type.color))
            self.cooldown_left = self.type.cooldown

    def find_target(self, enemies):
        in_range = [
            enemy for enemy in enemies
            if enemy.alive and distance(self.pos, enemy.pos) <= self.type.range
        ]
        if not in_range:
            return None
        return max(in_range, key=lambda enemy: enemy.travel)

    def draw(self, surface):
        pygame.draw.circle(surface, self.type.color, (int(self.x), int(self.y)), 23)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 23, 2)
        pygame.draw.circle(surface, PANEL, (int(self.x), int(self.y)), 9)

    def draw_range(self, surface):
        range_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(
            range_surface,
            (*self.type.color, 32),
            (int(self.x), int(self.y)),
            self.type.range,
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
        self.selected_tower = 0
        self.towers = []
        self.enemies = []
        self.projectiles = []
        self.spawn_queue = []
        self.spawn_timer = 0
        self.spawning = False
        self.victory = False
        self.message = "Pressione Espaco para iniciar a onda"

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

        tower_type = TOWER_TYPES[self.selected_tower]
        if self.money < tower_type.cost:
            self.message = f"Creditos insuficientes para {tower_type.name}"
            return

        if is_on_path(pos):
            self.message = "Nao da para construir na trilha de dados"
            return

        if any(distance(pos, tower.pos) < 58 for tower in self.towers):
            self.message = "Torres precisam de mais espaco"
            return

        self.towers.append(Tower(pos, tower_type))
        self.money -= tower_type.cost
        self.message = f"{tower_type.name} instalada"

    def start_wave(self):
        if self.spawning or self.enemies:
            self.message = "Defenda a onda atual primeiro"
            return

        if self.wave >= self.max_waves:
            return

        self.wave += 1
        self.spawn_queue = self.build_wave(self.wave)
        self.spawn_timer = 0
        self.spawning = True
        self.message = f"Onda {self.wave} iniciada"

    def build_wave(self, wave_number):
        enemies = []
        amount = 5 + wave_number * 3
        for index in range(amount):
            health = 45 + wave_number * 18 + index * 2
            speed = 55 + wave_number * 8
            reward = 12 + wave_number * 3
            color = RED if index % 3 else ORANGE
            enemies.append(Enemy(health, speed, reward, color))

        if wave_number == self.max_waves:
            enemies.append(Enemy(210, 52, 80, PURPLE))
        return enemies

    def update_spawning(self, dt):
        if not self.spawning:
            return

        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and self.spawn_queue:
            self.enemies.append(self.spawn_queue.pop(0))
            self.spawn_timer = max(0.35, 0.9 - self.wave * 0.08)

        if not self.spawn_queue:
            self.spawning = False

    def handle_enemy_results(self):
        for enemy in self.enemies:
            if not enemy.alive and enemy.reached_base:
                self.lives -= 1
                self.message = "Um bug invadiu o servidor"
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
        subtitle = self.font.render("Proteja o servidor contra bugs digitais.", True, TEXT)
        hint = self.small_font.render("Projeto em PyGame com ondas, torres, tiros e condicao de vitoria.", True, MUTED)

        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 210)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 275)))
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 315)))
        self.start_button.draw(self.screen, self.font, mouse_pos)
        self.quit_button.draw(self.screen, self.font, mouse_pos)

    def draw_game(self):
        for tower in self.towers:
            if distance(pygame.mouse.get_pos(), tower.pos) < 26:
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

    def draw_build_preview(self):
        pos = pygame.mouse.get_pos()
        if pos[1] < 82 or pos[1] > HEIGHT - 82:
            return

        tower_type = TOWER_TYPES[self.selected_tower]
        blocked = is_on_path(pos) or any(distance(pos, tower.pos) < 58 for tower in self.towers)
        can_buy = self.money >= tower_type.cost
        color = tower_type.color if can_buy and not blocked else RED
        alpha = 90 if can_buy and not blocked else 55

        preview = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(preview, (*color, 26), pos, tower_type.range)
        pygame.draw.circle(preview, (*color, alpha), pos, 23)
        self.screen.blit(preview, (0, 0))

    def draw_server(self):
        pygame.draw.rect(self.screen, CYAN, (920, 252, 54, 96), border_radius=8)
        pygame.draw.rect(self.screen, WHITE, (920, 252, 54, 96), 2, border_radius=8)
        for y in (272, 300, 328):
            pygame.draw.circle(self.screen, GREEN, (947, y), 6)

    def draw_hud(self):
        items = [
            f"Vidas: {self.lives}",
            f"Creditos: {self.money}",
            f"Pontos: {self.score}",
            f"Onda: {self.wave}/{self.max_waves}",
        ]
        x = 24
        for item in items:
            text = self.font.render(item, True, TEXT)
            self.screen.blit(text, (x, 24))
            x += text.get_width() + 34

        msg = self.small_font.render(self.message, True, MUTED)
        self.screen.blit(msg, (24, HEIGHT - 45))
        help_text = self.small_font.render("Espaco: onda | Mouse: construir | 1/2/3: torre | Esc: sair", True, MUTED)
        self.screen.blit(help_text, (24, HEIGHT - 24))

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
