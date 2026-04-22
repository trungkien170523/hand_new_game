import os
import math
import random
import pygame
from settings import WIDTH, HEIGHT, BOSS_MAX_HP


def load_image(path, size=None, fallback_color=(255, 0, 0), fallback_size=(100, 100)):
    try:
        image = pygame.image.load(path)
        try:
            image = image.convert_alpha()
        except pygame.error:
            image = image.convert()
    except Exception as e:
        print(f"Loi load anh: {path}")
        print(e)
        image = pygame.Surface(fallback_size, pygame.SRCALPHA)
        image.fill(fallback_color)

    if size is not None:
        image = pygame.transform.smoothscale(image, size)

    return image


def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except Exception as e:
        print(f"Loi load am thanh: {path}")
        print(e)
        return None


def play_sound(sound):
    if sound is not None:
        sound.play()


def draw_text(screen, text, font, color, x, y, center=False):
    surf = font.render(text, True, color)
    rect = surf.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(surf, rect)


def draw_button(screen, rect, text, font, bg_color, text_color, border_color=(255, 255, 255)):
    pygame.draw.rect(screen, bg_color, rect, border_radius=14)
    pygame.draw.rect(screen, border_color, rect, 2, border_radius=14)
    surf = font.render(text, True, text_color)
    text_rect = surf.get_rect(center=rect.center)
    screen.blit(surf, text_rect)


def wrap_text(text, max_chars=42):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = word if current == "" else current + " " + word
        if len(test) <= max_chars:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def load_high_score(filepath):
    if not os.path.exists(filepath):
        return 0
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def save_high_score(filepath, score):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(str(score))


def load_save_data(filepath):
    if not os.path.exists(filepath):
        return 0
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def save_progress(filepath, value):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(str(value))


class FlyingObject:
    def __init__(self, image, radius, kind="fruit", chapter=1):
        self.image = image
        self.radius = radius
        self.kind = kind
        self.chapter = chapter

        self.x = random.randint(120, WIDTH - 120)
        self.y = HEIGHT + random.randint(40, 120)

        speed_bonus = min(3.0, (chapter - 1) * 0.6)
        self.vx = random.uniform(-3.8 - speed_bonus, 3.8 + speed_bonus)
        self.vy = random.uniform(-16.0 - speed_bonus, -11.5 - speed_bonus / 2)

        self.rotation = random.uniform(-8, 8)
        self.angle = 0

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.30
        self.angle += self.rotation

    def draw(self, screen, offset=(0, 0)):
        ox, oy = offset
        rotated = pygame.transform.rotate(self.image, self.angle)
        rect = rotated.get_rect(center=(int(self.x + ox), int(self.y + oy)))
        screen.blit(rotated, rect)

    def is_offscreen(self):
        return self.y - self.radius > HEIGHT + 120


class Fruit(FlyingObject):
    def __init__(self, image, radius, chapter=1):
        super().__init__(image, radius, kind="fruit", chapter=chapter)


class Bomb(FlyingObject):
    def __init__(self, image, radius, chapter=1):
        super().__init__(image, radius, kind="bomb", chapter=chapter)


class Boss:
    def __init__(self, image):
        self.image = image
        self.max_hp = BOSS_MAX_HP
        self.hp = BOSS_MAX_HP
        self.x = WIDTH // 2
        self.y = 170
        self.vx = 5
        self.radius = 90
        self.hit_cooldown = 0
        self.phase = 1
        self.spawn_timer = 0

    def update(self):
        self.x += self.vx
        if self.x < 140 or self.x > WIDTH - 140:
            self.vx *= -1

        if self.hp <= self.max_hp * 0.66:
            self.phase = 2
        if self.hp <= self.max_hp * 0.33:
            self.phase = 3

        if self.hit_cooldown > 0:
            self.hit_cooldown -= 1

        self.spawn_timer += 1

    def draw(self, screen, offset=(0, 0)):
        ox, oy = offset
        pulse = 1.0 + (0.04 if self.hit_cooldown > 0 else 0)
        w = int(self.image.get_width() * pulse)
        h = int(self.image.get_height() * pulse)
        img = pygame.transform.smoothscale(self.image, (w, h))
        rect = img.get_rect(center=(int(self.x + ox), int(self.y + oy)))
        screen.blit(img, rect)

    def can_take_hit(self):
        return self.hit_cooldown == 0

    def take_hit(self, damage):
        if self.can_take_hit():
            self.hp = max(0, self.hp - damage)
            self.hit_cooldown = 8

    def defeated(self):
        return self.hp <= 0


class SliceTrail:
    def __init__(self, max_points=14):
        self.max_points = max_points
        self.points = []

    def update(self, hand_pos):
        if hand_pos is not None:
            self.points.append(hand_pos)
            if len(self.points) > self.max_points:
                self.points.pop(0)
        else:
            if self.points:
                self.points.pop(0)

    def draw(self, screen, offset=(0, 0)):
        if len(self.points) < 2:
            return

        ox, oy = offset
        for i in range(1, len(self.points)):
            alpha = int(255 * (i / len(self.points)))
            width = max(2, int(10 * (i / len(self.points))))
            surf = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            pygame.draw.line(
                surf,
                (80, 220, 255, alpha),
                (self.points[i - 1][0] + ox, self.points[i - 1][1] + oy),
                (self.points[i][0] + ox, self.points[i][1] + oy),
                width
            )
            screen.blit(surf, (0, 0))


class FloatingText:
    def __init__(self, text, x, y, color, size=28, life=30):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.life = life

    def update(self):
        self.y -= 1.4
        self.life -= 1

    def draw(self, screen, offset=(0, 0)):
        ox, oy = offset
        font = pygame.font.SysFont("arial", self.size, bold=True)
        surf = font.render(self.text, True, self.color)
        rect = surf.get_rect(center=(int(self.x + ox), int(self.y + oy)))
        screen.blit(surf, rect)

    def alive(self):
        return self.life > 0


class SlashEffect:
    def __init__(self, x, y, critical=False, color=None):
        self.x = x
        self.y = y
        self.life = 14
        self.critical = critical
        self.radius = 18 if not critical else 28
        self.color = color

    def update(self):
        self.life -= 1
        self.radius += 4 if self.critical else 3

    def draw(self, screen, offset=(0, 0)):
        ox, oy = offset
        alpha = max(0, int(255 * (self.life / 14)))
        surf = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        ring_color = self.color if self.color is not None else ((255, 255, 255) if not self.critical else (255, 220, 0))
        pygame.draw.circle(surf, (*ring_color, alpha), (int(self.x + ox), int(self.y + oy)), self.radius, 3)

        pygame.draw.line(
            surf,
            (80, 220, 255, alpha),
            (self.x - self.radius + ox, self.y - self.radius + oy),
            (self.x + self.radius + ox, self.y + self.radius + oy),
            3
        )
        pygame.draw.line(
            surf,
            (80, 220, 255, alpha),
            (self.x + self.radius + ox, self.y - self.radius + oy),
            (self.x - self.radius + ox, self.y + self.radius + oy),
            3
        )
        screen.blit(surf, (0, 0))

    def alive(self):
        return self.life > 0


def check_collision(obj, hand_pos):
    if hand_pos is None:
        return False
    hx, hy = hand_pos
    return math.hypot(obj.x - hx, obj.y - hy) < obj.radius + 18


def check_boss_collision(boss, hand_pos):
    if hand_pos is None:
        return False
    hx, hy = hand_pos
    return math.hypot(boss.x - hx, boss.y - hy) < boss.radius + 24


def spawn_object(fruit_images, bomb_image, score, chapter):
    bomb_rate = 0.10 + min(0.18, score * 0.0035 + chapter * 0.02)

    if random.random() < bomb_rate:
        return Bomb(bomb_image, 30, chapter=chapter)

    img = random.choice(fruit_images)
    return Fruit(img, 34, chapter=chapter)


def current_spawn_delay(score, base_delay, min_delay, chapter):
    reduced = base_delay - score * 7 - (chapter - 1) * 55
    return max(min_delay, reduced)


def get_combo_bonus(combo):
    if combo >= 15:
        return 3
    if combo >= 10:
        return 2
    if combo >= 5:
        return 1
    return 0