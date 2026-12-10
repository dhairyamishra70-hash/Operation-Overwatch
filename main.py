import os
import pygame
import math
import random
import sys
from array import array

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

# Game resolution
width = 1920
height = 1080
screen = pygame.display.set_mode((width, height), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption("Operation: Overwatch")
clock = pygame.time.Clock()

# Shared colors
bg_color = (4, 6, 10)
cream = (244, 236, 218)
silver = (214, 220, 226)

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def make_radial_glow(radius, color, power=2.4):
    """Pre-renders a smooth black-to-color radial light for BLEND_RGB_ADD (zero hard edges)."""
    surf = pygame.Surface((radius * 2, radius * 2))
    surf.fill((0, 0, 0))
    step = max(1, radius // 40)
    for r in range(radius, 0, -step):
        falloff = (1.0 - r / radius) ** power
        c = (
            min(255, int(color[0] * falloff)),
            min(255, int(color[1] * falloff)),
            min(255, int(color[2] * falloff)),
        )
        pygame.draw.circle(surf, c, (radius, radius), r)
    return surf


def make_soft_puff(radius, color, max_alpha=55):
    """Pre-renders a soft alpha smoke puff so smoke never looks like flat circles."""
    small_r = max(8, radius // 4)
    small = pygame.Surface((small_r * 2, small_r * 2), pygame.SRCALPHA)
    for r in range(small_r, 0, -1):
        falloff = (1.0 - r / small_r) ** 1.8
        a = int(max_alpha * falloff)
        pygame.draw.circle(small, (*color, a), (small_r, small_r), r)
    return pygame.transform.smoothscale(small, (radius * 2, radius * 2))


def try_load_image(filename, size=None, alpha=True):
    """Loads an optional PNG from assets/ if present; returns None otherwise."""
    path = os.path.join(ASSETS_DIR, filename)
    if not os.path.exists(path):
        return None
    img = pygame.image.load(path)
    img = img.convert_alpha() if alpha else img.convert()
    if size is not None:
        img = pygame.transform.smoothscale(img, size)
    return img


# ------------------------------------------------------------
# SOUND (generated in code, so no audio files are needed)
# ------------------------------------------------------------

SOUNDS = {}


def make_sound(seconds, wave_at, volume=0.5, fade=True):
    """Builds a sound from wave_at(t, p), where p runs from 0 to 1."""
    rate, _, channels = pygame.mixer.get_init()
    total = int(rate * seconds)
    data = array("h")
    for i in range(total):
        p = i / total
        envelope = min(1.0, p * 25) * (1 - p) if fade else 1.0
        value = max(-1.0, min(1.0, wave_at(i / rate, p))) * envelope * volume
        data.extend([int(value * 32767)] * channels)
    return pygame.mixer.Sound(buffer=data.tobytes())


def load_sounds():
    if not pygame.mixer.get_init() or pygame.mixer.get_init()[1] != -16:
        return
    pygame.mixer.set_num_channels(24)
    tau = math.tau
    noise = lambda: random.uniform(-1, 1)

    SOUNDS["arrow"] = make_sound(0.12, lambda t, p: 0.6 * math.sin(tau * (420 - 900 * t) * t) + 0.3 * noise(), 0.18)
    SOUNDS["horn"] = make_sound(1.4, lambda t, p: math.sin(tau * 110 * t) + 0.5 * math.sin(tau * 165 * t)
                                + 0.3 * math.sin(tau * 221 * t), 0.35)
    SOUNDS["roar"] = make_sound(1.8, lambda t, p: (math.sin(tau * (85 - 20 * t) * t) + 0.7 * noise())
                                * (0.7 + 0.3 * math.sin(tau * 23 * t)), 0.7)
    SOUNDS["thud"] = make_sound(0.3, lambda t, p: math.sin(tau * (90 - 120 * t) * t) + 0.3 * noise(), 0.5)
    SOUNDS["scream"] = make_sound(0.6, lambda t, p: math.sin(tau * (700 - 380 * t) * t
                                  + 4 * math.sin(tau * 11 * t)), 0.3)
    SOUNDS["collapse"] = make_sound(3.0, lambda t, p: 0.8 * noise() * (0.6 + 0.4 * math.sin(tau * 7 * t))
                                    + math.sin(tau * 42 * t), 0.8)
    SOUNDS["volley"] = make_sound(0.9, lambda t, p: math.sin(tau * (300 + 500 * t) * t) + 0.4 * noise(), 0.35)
    SOUNDS["howl"] = make_sound(2.6, lambda t, p: math.sin(tau * 330 * t + 70 * math.sin(math.pi * p)
                                + 3 * math.sin(tau * 5 * t)), 0.18)
    SOUNDS["screech"] = make_sound(0.35, lambda t, p: math.sin(tau * 2400 * t + 9 * math.sin(tau * 38 * t)), 0.12)
    SOUNDS["boom"] = make_sound(1.6, lambda t, p: math.sin(tau * (62 - 14 * t) * t) + 0.5 * noise() * (1 - p) ** 3, 0.9)
    SOUNDS["thunder"] = make_sound(2.2, lambda t, p: noise() * (0.35 + 0.35 * math.sin(tau * 6 * t) ** 2)
                                   + 0.6 * math.sin(tau * 38 * t), 0.5)
    SOUNDS["heartbeat"] = make_sound(0.55, lambda t, p: math.sin(tau * 52 * t)
                                     * (math.exp(-((t - 0.07) / 0.04) ** 2) + 0.8 * math.exp(-((t - 0.32) / 0.04) ** 2)),
                                     0.9, fade=False)
    # Low, uneasy drone that loops forever (whole cycles, so no click)
    SOUNDS["drone"] = make_sound(4.0, lambda t, p: 0.5 * math.sin(tau * 55 * t) + 0.3 * math.sin(tau * 58.25 * t)
                                 + 0.2 * math.sin(tau * 82.5 * t) * math.sin(tau * 0.25 * t), 0.25, fade=False)


def play_sound(name):
    if name in SOUNDS:
        SOUNDS[name].play()


INTRO_FILES = ("intro.mp3", "intro.mpeg", "WhatsApp_Audio_2026-12-10_at_8_32_37_PM.mpeg")


def start_intro_music():
    """Plays the intro track once. It starts with the eye and carries on into the menu."""
    if not pygame.mixer.get_init():
        return
    here = os.path.dirname(os.path.abspath(__file__))
    for folder in (ASSETS_DIR, here):
        for name in INTRO_FILES:
            path = os.path.join(folder, name)
            if os.path.exists(path):
                try:
                    pygame.mixer.music.load(path, "mp3")
                    pygame.mixer.music.play()
                    return
                except pygame.error as error:
                    print("Could not play intro audio:", error)
    print("Intro audio not found. Put intro.mp3 inside the assets folder.")


load_sounds()
if "drone" in SOUNDS:
    SOUNDS["drone"].play(-1)


# ------------------------------------------------------------
# THE EYE (FIRST PAGE)
# ------------------------------------------------------------

def make_glyphs(font, levels, dark, bright):
    result = []
    for i in range(len(levels)):
        amount = i / (len(levels) - 1)
        r = int(dark[0] + (bright[0] - dark[0]) * amount)
        g = int(dark[1] + (bright[1] - dark[1]) * amount)
        b = int(dark[2] + (bright[2] - dark[2]) * amount)
        images = [font.render(c, True, (r, g, b)) for c in levels[i]]
        result.append(images)
    return result


class Eye:
    def __init__(self):
        self.cell = 12
        self.cols = width // self.cell
        self.rows = height // self.cell
        self.cx = self.cols / 2
        self.cy = self.rows / 2
        self.eye_w = 40
        self.eye_h = 17

        levels = [" ", ".,'", ":;", "-=~", "+*", "xX", "#%", "&8", "@W"]
        font = pygame.font.SysFont("couriernew", self.cell + 2, bold=True)

        copper = make_glyphs(font, levels, (40, 22, 12), (190, 100, 45))
        silver_set = make_glyphs(font, levels, (45, 50, 58), (228, 232, 236))
        amber = make_glyphs(font, levels, (55, 26, 12), (238, 140, 52))
        self.sets = [copper, silver_set, amber]

        self.noise = [
            [random.random() for _ in range(self.cols)]
            for _ in range(self.rows)
        ]
        self.iris_x = self.cx
        self.iris_y = self.cy

    def update(self, offset_x, offset_y, speed=0.1):
        want_x = self.cx + max(-14, min(14, offset_x))
        want_y = self.cy + max(-5, min(5, offset_y))
        self.iris_x += (want_x - self.iris_x) * speed
        self.iris_y += (want_y - self.iris_y) * speed

    def look(self, x, y, t, n):
        dx = (x - self.cx) / self.eye_w
        dy = (y - self.cy) / self.eye_h

        if abs(dx) > 1 or abs(dy) > 1 - dx * dx:
            value = 0.28 + (n - 0.5) * 0.16
            if y < self.cy + 6:
                return value, 1
            return value, 0

        if abs(dy) > 0.85 * (1 - dx * dx):
            return 0.95, 1

        dist = math.hypot(x - self.iris_x, y - self.iris_y)
        if dist < 4:
            return 0.0, 2
        if dist < 5.5:
            return 0.25, 2
        if dist < 11:
            angle = math.atan2(y - self.iris_y, x - self.iris_x)
            return 0.55 + 0.35 * abs(math.sin(angle * 8 + t)), 2
        return 0.55 + (n - 0.5) * 0.2, 1

    def draw(self, surface):
        t = pygame.time.get_ticks() / 1000
        for y in range(self.rows):
            for x in range(self.cols):
                n = self.noise[y][x]
                value, which = self.look(x, y, t, n)
                level = max(0, min(8, int(value * 8.99)))
                if level == 0:
                    continue
                choices = self.sets[which][level]
                pick = int(n * 100 + t * 4) % len(choices)
                surface.blit(choices[pick], (x * self.cell, y * self.cell))


# ------------------------------------------------------------
# THE NIGHT SIEGE (MENU BACKGROUND)
# ------------------------------------------------------------

scale = 3
low_w = width // scale
low_h = height // scale
temple_floor = int(low_h * 0.62)

low_surface = pygame.Surface((low_w, low_h))


def scaled(points):
    return [(fx * low_w, fy * low_h) for fx, fy in points]


column_heights = [34, 34, 34, 34, 34, 22, 34, 10]
column_left = low_w * 0.62
column_gap = low_w * 0.32 / 7

torches = [
    (int(column_left + column_gap * i + column_gap / 2 + 3), temple_floor - 9)
    for i in (0, 2, 4, 6)
]


def make_scenery():
    surface = pygame.Surface((low_w, low_h))

    for y in range(low_h):
        a = min(y / (low_h * 0.8), 1.0)
        fire = max(0, (a - 0.55) / 0.45) ** 2
        r = 4 + 20 * a + 70 * fire
        g = 6 + 16 * a + 28 * fire
        b = 16 + 36 * a + 10 * fire
        pygame.draw.line(surface, (int(min(r, 255)), int(min(g, 255)), int(min(b, 255))),
                         (0, y), (low_w, y))

    moon_x = int(low_w * 0.70)
    moon_y = int(low_h * 0.22)
    for i in range(14):
        amount = i / 13
        radius = int(44 - 22 * amount)
        color = (int(16 + 58 * amount), int(22 + 64 * amount), int(46 + 82 * amount))
        pygame.draw.circle(surface, color, (moon_x, moon_y), radius)
    pygame.draw.circle(surface, (226, 231, 241), (moon_x, moon_y), 20)
    for dx, dy, r in ((-7, -4, 5), (6, 5, 4), (-2, 9, 3), (8, -8, 2)):
        pygame.draw.circle(surface, (204, 211, 226), (moon_x + dx, moon_y + dy), r)

    far = [(0, 1.0), (0, 0.80), (0.2, 0.72), (0.4, 0.78), (0.55, 0.70),
           (0.8, 0.72), (1.0, 0.66), (1.0, 1.0)]
    pygame.draw.polygon(surface, (14, 18, 34), scaled(far))

    hill = [(0.45, 1.0), (0.50, 0.76), (0.57, 0.66), (0.60, 0.62),
            (0.97, 0.62), (1.0, 0.66), (1.0, 1.0)]
    dark = (7, 9, 18)
    pygame.draw.polygon(surface, dark, scaled(hill))

    pygame.draw.rect(surface, dark, (int(low_w * 0.59), temple_floor - 4, int(low_w * 0.39), 6))
    for i in range(8):
        x = int(column_left + column_gap * i)
        pygame.draw.rect(surface, dark, (x, temple_floor - column_heights[i], 6, column_heights[i]))
    roof_left = int(column_left - 4)
    roof_right = int(column_left + column_gap * 4 + 10)
    beam_y = temple_floor - 34 - 5
    pygame.draw.rect(surface, dark, (roof_left, beam_y, roof_right - roof_left, 5))
    pygame.draw.polygon(surface, dark, [(roof_left, beam_y),
                                        ((roof_left + roof_right) // 2, beam_y - 16),
                                        (roof_right, beam_y)])

    for x, y in torches:
        pygame.draw.rect(surface, dark, (x, y, 1, 9))

    front_color = (3, 4, 9)
    front = [(0, 1.0), (0, 0.92), (0.15, 0.89), (0.3, 0.93), (0.5, 0.90),
             (0.7, 0.94), (0.85, 0.91), (1.0, 0.93), (1.0, 1.0)]
    pygame.draw.polygon(surface, front_color, scaled(front))
    base_y = int(0.92 * low_h)
    for fx, spear_h in ((0.60, 40), (0.64, 34), (0.69, 46), (0.73, 36),
                        (0.88, 42), (0.92, 33), (0.96, 44)):
        x = int(fx * low_w)
        pygame.draw.line(surface, front_color, (x, base_y), (x, base_y - spear_h))
        pygame.draw.polygon(surface, front_color, [(x - 2, base_y - spear_h),
                                                   (x + 2, base_y - spear_h),
                                                   (x, base_y - spear_h - 7)])
    return surface


scenery = make_scenery()

stars = [
    [random.randint(0, low_w - 2), random.randint(1, int(low_h * 0.36)),
     random.uniform(0, 6.28), i % 9 == 0]
    for i in range(120)
]

cx = int(low_w * 0.44)
cy = int(low_h * 0.30)
archer_stars = [(cx, cy - 30), (cx + 14, cy - 14), (cx + 18, cy), (cx + 14, cy + 14),
                (cx, cy + 30), (cx - 26, cy), (cx + 30, cy), (cx, cy)]
archer_lines = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (5, 6)]


def draw_sky_extras(surface, t):
    for x, y, phase, big in stars:
        b = 0.5 + 0.5 * math.sin(t * 1.5 + phase)
        v = int(90 + 150 * b)
        surface.set_at((x, y), (v, v, min(255, v + 20)))
        if big:
            dim = v // 2
            surface.set_at((x - 1, y), (dim, dim, dim))
            surface.set_at((x + 1, y), (dim, dim, dim))
            surface.set_at((x, y - 1), (dim, dim, dim))
            surface.set_at((x, y + 1), (dim, dim, dim))

    for a, b in archer_lines:
        pygame.draw.line(surface, (50, 66, 110), archer_stars[a], archer_stars[b])
    for i in range(len(archer_stars)):
        glow = 0.6 + 0.4 * math.sin(t * 2 + i)
        v = int(255 * glow)
        pygame.draw.circle(surface, (v, v, 255), archer_stars[i], 1)


shot = {"life": 0.0, "x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0, "next": 4.0}


def draw_shooting_star(surface, t, dt):
    if shot["life"] <= 0 and t > shot["next"]:
        shot["life"] = 0.8
        shot["x"] = random.uniform(low_w * 0.45, low_w * 0.95)
        shot["y"] = random.uniform(low_h * 0.03, low_h * 0.2)
        shot["vx"] = -140.0
        shot["vy"] = 55.0
        shot["next"] = t + random.uniform(5, 9)

    if shot["life"] > 0:
        shot["life"] -= dt
        shot["x"] += shot["vx"] * dt
        shot["y"] += shot["vy"] * dt
        fade = max(0, shot["life"] / 0.8)
        for k in range(8):
            v = int(255 * fade * (1 - k / 8))
            tail_x = shot["x"] - shot["vx"] * 0.012 * k
            tail_y = shot["y"] - shot["vy"] * 0.012 * k
            pygame.draw.circle(surface, (v, v, min(255, v + 10)), (int(tail_x), int(tail_y)), 1)


def draw_torches(surface, t):
    for x, y in torches:
        flick = 0.7 + 0.3 * math.sin(t * 9 + x) + 0.15 * math.sin(t * 23 + x * 2)
        pygame.draw.circle(surface, (110, 46, 18), (x, y), 5)
        pygame.draw.circle(surface, (255, 140, 40), (x, y), 2 + int(flick))
        pygame.draw.circle(surface, (255, 220, 120), (x, y), 1)


fog_w = low_w * 2
fog_h = 60


def make_fog():
    fog_surf = pygame.Surface((fog_w, fog_h))
    fog_surf.fill((0, 0, 0))
    for _ in range(10):
        blob_x = random.randint(0, fog_w)
        rx = random.randint(40, 90)
        ry = random.randint(10, 20)
        strength = random.uniform(0.5, 1.0)

        blob = pygame.Surface((rx * 2, ry * 2))
        for step in range(6):
            shrink = 1 - step / 6
            level = strength * (step + 1) / 6
            color = (int(22 * level), int(28 * level), int(44 * level))
            w = int(rx * 2 * shrink)
            h = int(ry * 2 * shrink)
            pygame.draw.ellipse(blob, color, (rx - w // 2, ry - h // 2, w, h))

        for shift in (-fog_w, 0, fog_w):
            fog_surf.blit(blob, (blob_x - rx + shift, fog_h // 2 - ry), special_flags=pygame.BLEND_RGB_ADD)
    return fog_surf


fog = make_fog()


def draw_fog(surface, t):
    for y, speed in ((int(low_h * 0.70), 6), (int(low_h * 0.84), -9)):
        offset = int((t * speed) % fog_w)
        surface.blit(fog, (-offset, y), special_flags=pygame.BLEND_RGB_ADD)
        surface.blit(fog, (fog_w - offset, y), special_flags=pygame.BLEND_RGB_ADD)


embers = [
    [random.uniform(0, width), random.uniform(0, height),
     random.uniform(25, 70), random.uniform(0, 6.28), random.uniform(0.5, 1.6)]
    for _ in range(60)
]


class Bat:
    """A small flapping bat that flies across the night sky."""

    def __init__(self):
        self.reset()
        self.x = random.uniform(0, width)

    def reset(self):
        self.direction = random.choice((-1, 1))
        self.x = -60.0 if self.direction == 1 else width + 60.0
        self.y = random.uniform(100, 460)
        self.speed = random.uniform(90, 190)
        self.size = random.uniform(11, 22)
        self.phase = random.uniform(0, 6.28)

    def update(self, dt):
        self.x += self.speed * self.direction * dt
        if self.x < -70 or self.x > width + 70:
            self.reset()

    def draw(self, surface, t):
        s = self.size
        x = self.x
        y = self.y + math.sin(t * 2.5 + self.phase) * 18
        flap = math.sin(t * 13 + self.phase) * s * 0.8

        for side in (-1, 1):
            wing = [
                (x, y - s * 0.2),
                (x + side * s * 0.9, y - s * 0.4 - flap * 0.6),
                (x + side * s * 2.1, y - flap),
                (x + side * s * 1.5, y + s * 0.1 - flap * 0.5),
                (x + side * s * 1.1, y + s * 0.5 - flap * 0.4),
                (x + side * s * 0.7, y + s * 0.2 - flap * 0.2),
                (x, y + s * 0.4),
            ]
            pygame.draw.polygon(surface, (8, 8, 14), wing)
            pygame.draw.aalines(surface, (96, 108, 140), False, wing)

        pygame.draw.ellipse(surface, (8, 8, 14), (x - s * 0.3, y - s * 0.4, s * 0.6, s * 0.9))
        for side in (-1, 1):
            pygame.draw.polygon(surface, (8, 8, 14), [
                (x + side * s * 0.08, y - s * 0.3),
                (x + side * s * 0.32, y - s * 0.7),
                (x + side * s * 0.34, y - s * 0.2),
            ])


bats = [Bat() for _ in range(10)]


def draw_bats(surface, t, dt):
    for bat in bats:
        bat.update(dt)
        bat.draw(surface, t)


def draw_menu_background(t, dt):
    low_surface.blit(scenery, (0, 0))
    draw_sky_extras(low_surface, t)
    draw_shooting_star(low_surface, t, dt)
    draw_torches(low_surface, t)
    draw_fog(low_surface, t)

    screen.blit(pygame.transform.smoothscale(low_surface, (width, height)), (0, 0))

    tiny = pygame.transform.smoothscale(low_surface, (low_w // 8, low_h // 8))
    glow = pygame.transform.smoothscale(tiny, (width, height))
    glow.fill((110, 110, 110), special_flags=pygame.BLEND_RGB_MULT)
    screen.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    draw_bats(screen, t, dt)

    for p in embers:
        p[1] -= p[2] * dt
        p[0] += (12 + 10 * math.sin(t + p[3])) * dt
        if p[1] < 0:
            p[1] = height + 5
            p[0] = random.uniform(0, width)
        b = 0.5 + 0.5 * math.sin(t * 4 + p[3])
        color = (255, int(110 + 90 * b), int(30 + 40 * b))
        pygame.draw.circle(screen, color, (int(p[0]), int(p[1])), 1 + int(p[4] * b))


# ------------------------------------------------------------
# DARK SMOKY PANEL + MENU TEXT
# ------------------------------------------------------------

def make_panel():
    ink = (5, 7, 12)
    panel = pygame.Surface((width, height), pygame.SRCALPHA)

    strip = pygame.Surface((160, 1), pygame.SRCALPHA)
    for x in range(160):
        alpha = int(255 * (1 - x / 160) ** 1.5)
        strip.set_at((x, 0), (ink[0], ink[1], ink[2], alpha))

    edges = []
    for y in range(height):
        edge = 430 + 28 * math.sin(y * 0.021 + 1) + 18 * math.sin(y * 0.057 + 2) \
               + 10 * math.sin(y * 0.13) + random.uniform(-8, 8)
        edge = int(edge)
        edges.append(edge)
        pygame.draw.line(panel, (ink[0], ink[1], ink[2], 255), (0, y), (edge - 160, y))
        panel.blit(strip, (edge - 160, y))

    for _ in range(45):
        y = random.randint(0, height - 1)
        x = edges[y] + random.randint(-10, 90)
        pygame.draw.circle(panel, (ink[0], ink[1], ink[2], 110), (x, y), random.randint(12, 36))

    small = pygame.transform.smoothscale(panel, (width // 4, height // 4))
    return pygame.transform.smoothscale(small, (width, height))


def spaced_text(text, font, color, spacing):
    images = []
    total = 0
    for c in text:
        image = font.render(c, True, color)
        images.append(image)
        total += image.get_width() + spacing
    result = pygame.Surface((total, images[0].get_height()), pygame.SRCALPHA)
    x = 0
    for image in images:
        result.blit(image, (x, 0))
        x += image.get_width() + spacing
    return result


class MenuItem:
    def __init__(self, text, y, font):
        self.text = text
        self.light = spaced_text(text, font, (205, 212, 218), 3)
        self.dark = spaced_text(text, font, (10, 14, 22), 3)
        self.rect = pygame.Rect(70, y, 300, 48)
        self.glow = 0.0

    def draw(self, surface, selected, dt):
        if selected:
            self.glow = min(1.0, self.glow + dt * 8)
        else:
            self.glow = max(0.0, self.glow - dt * 8)

        if self.glow > 0:
            full_w = self.light.get_width() + 40
            pill_w = int(full_w * (0.4 + 0.6 * self.glow))
            pill = pygame.Surface((pill_w, self.rect.height), pygame.SRCALPHA)
            pygame.draw.rect(pill, (236, 240, 242), pill.get_rect(), border_radius=10)
            pill.set_alpha(int(255 * self.glow))
            surface.blit(pill, (self.rect.x, self.rect.y))

        self.light.set_alpha(int(255 * (1 - self.glow)))
        self.dark.set_alpha(int(255 * self.glow))
        text_y = self.rect.y + (self.rect.height - self.light.get_height()) // 2
        surface.blit(self.light, (self.rect.x + 20, text_y))
        surface.blit(self.dark, (self.rect.x + 20, text_y))


# ------------------------------------------------------------
# NATIVE 1920x1080 GAMEPLAY PALETTE & CONSTANTS
# ------------------------------------------------------------

HUD_HEIGHT = 56
FOOTER_HEIGHT = 56
GROUND_Y = 1008

WHITE = (242, 238, 228)
PARCHMENT = (228, 210, 174)
HUD_GOLD = (182, 148, 84)
HUD_BRONZE = (98, 76, 44)
HUD_BG = (15, 14, 18)
GREEN = (88, 190, 112)
RED = (212, 76, 72)
GOLD = (244, 192, 82)

START_FUNDS = 200
BASE_MAX_HEALTH = 150
ARCHER_COST = 50
MAX_ARCHER_LEVEL = 5
KILLSTREAK_NEEDED = 10
VOLLEY_DAMAGE = 80
INTERMISSION_TIME = 4.0
BOSS_WAVES = {5}
BOSS_WARNING_TIME = 4.0
QUAKE_TIME = 1.4          # Divine Volley shake length (seconds)
QUAKE_STRENGTH = 60       # Divine Volley shake size (pixels)

ENEMY_TYPES = {
    "Titan": {
        "health": 600,
        "speed": 24,
        "damage": 60,
        "reward": 150,
        "radius": 46,
        "color": (52, 44, 56)
    },

    "Shadows": {
        "health": 35,
        "speed": 65,
        "damage": 15,
        "reward": 5,
        "radius": 20,
        "color": (162, 168, 178)
    },

    "Konni": {
        "health": 28,
        "speed": 115,
        "damage": 25,
        "reward": 8,
        "radius": 18,
        "color": (205, 138, 68)
    },

    "Kortac": {
        "health": 105,
        "speed": 34,
        "damage": 35,
        "reward": 18,
        "radius": 28,
        "color": (82, 76, 86)
    }
}

def distance(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


# ------------------------------------------------------------
# NATIVE HIGH-RES SPRITE FACTORY (WITH PNG AUTO-OVERRIDE)
# ------------------------------------------------------------

def make_hud_icons():
    """Sharp native-resolution medieval HUD icons (coin pile, heraldic shield, crossed swords)."""
    coin = try_load_image("icon_coin.png", (26, 26))
    if coin is None:
        coin = pygame.Surface((26, 26), pygame.SRCALPHA)
        for cx, cy in ((9, 17), (17, 17), (13, 10), (9, 13), (17, 13)):
            pygame.draw.circle(coin, (132, 88, 22), (cx, cy), 6)
            pygame.draw.circle(coin, (238, 192, 72), (cx, cy), 5)
            pygame.draw.circle(coin, (255, 240, 162), (cx - 1, cy - 1), 2)

    shield = try_load_image("icon_shield.png", (26, 26))
    if shield is None:
        shield = pygame.Surface((26, 26), pygame.SRCALPHA)
        pts = [(4, 3), (22, 3), (22, 13), (13, 24), (4, 13)]
        pygame.draw.polygon(shield, (42, 46, 56), pts)
        pygame.draw.polygon(shield, (196, 172, 120), pts, 2)
        pygame.draw.line(shield, (150, 158, 172), (13, 5), (13, 21), 2)
        pygame.draw.line(shield, (150, 158, 172), (6, 11), (20, 11), 2)

    swords = try_load_image("icon_swords.png", (26, 26))
    if swords is None:
        swords = pygame.Surface((26, 26), pygame.SRCALPHA)
        pygame.draw.line(swords, (212, 220, 232), (4, 4), (20, 20), 3)
        pygame.draw.line(swords, (212, 220, 232), (22, 4), (6, 20), 3)
        pygame.draw.line(swords, (196, 148, 62), (4, 16), (11, 23), 3)
        pygame.draw.line(swords, (196, 148, 62), (22, 16), (15, 23), 3)
        pygame.draw.circle(swords, (158, 52, 46), (5, 21), 2)
        pygame.draw.circle(swords, (158, 52, 46), (21, 21), 2)

    return {"coin": coin, "shield": shield, "swords": swords}


def make_archer_sprites():
    """High-res hooded medieval archers (auto-loads assets/archer.png if present)."""
    custom = try_load_image("archer.png", (68, 76))
    sprites = {}
    for lvl in range(1, MAX_ARCHER_LEVEL + 1):
        if custom is not None:
            left_img = custom.copy()
            right_img = pygame.transform.flip(left_img, True, False)
            sprites[lvl] = (left_img, right_img)
            continue

        s = pygame.Surface((70, 78), pygame.SRCALPHA)
        cloak = (54, 74, 50) if lvl < 3 else ((46, 68, 90) if lvl < 5 else (88, 52, 40))
        cloak_hi = (88, 116, 78) if lvl < 3 else ((82, 116, 146) if lvl < 5 else (138, 88, 62))
        trim = (188, 148, 76) if lvl >= 2 else (122, 98, 68)
        ink = (12, 12, 16)

        # Ground contact shadow
        pygame.draw.ellipse(s, (0, 0, 0, 105), (18, 68, 34, 8))

        # Quiver + fletched arrows on back
        pygame.draw.polygon(s, (78, 50, 28), [(44, 24), (52, 22), (56, 44), (48, 46)])
        pygame.draw.polygon(s, ink, [(44, 24), (52, 22), (56, 44), (48, 46)], 2)
        for ax in (46, 50, 54):
            pygame.draw.line(s, (226, 222, 210), (ax, 14), (ax + 2, 23), 2)

        # Boots & greaves
        pygame.draw.polygon(s, (58, 42, 30), [(26, 54), (33, 54), (30, 72), (22, 72)])
        pygame.draw.polygon(s, (58, 42, 30), [(37, 54), (44, 54), (48, 72), (40, 72)])
        pygame.draw.polygon(s, ink, [(26, 54), (33, 54), (30, 72), (22, 72)], 2)
        pygame.draw.polygon(s, ink, [(37, 54), (44, 54), (48, 72), (40, 72)], 2)

        # Tunic, belt & flowing hooded cloak
        pygame.draw.polygon(s, (78, 56, 38), [(25, 29), (44, 29), (46, 57), (24, 57)])
        pygame.draw.polygon(s, cloak, [(30, 28), (45, 28), (54, 59), (33, 59)])
        pygame.draw.line(s, cloak_hi, (42, 30), (50, 56), 3)
        pygame.draw.polygon(s, ink, [(25, 29), (45, 29), (54, 59), (24, 57)], 2)
        pygame.draw.line(s, trim, (25, 48), (45, 48), 3)

        # Hooded head & face profile (facing left)
        pygame.draw.polygon(s, cloak, [(23, 13), (38, 10), (46, 17), (45, 30), (24, 30)])
        pygame.draw.line(s, cloak_hi, (28, 12), (42, 15), 2)
        pygame.draw.polygon(s, (198, 160, 128), [(24, 18), (32, 18), (32, 28), (25, 28)])
        pygame.draw.circle(s, (24, 20, 22), (26, 22), 2)
        pygame.draw.polygon(s, ink, [(23, 13), (38, 10), (46, 17), (45, 30), (24, 30)], 2)
        if lvl >= 4:
            pygame.draw.circle(s, GOLD, (34, 13), 3)

        # Extended bow arm & curved longbow
        pygame.draw.line(s, cloak_hi, (30, 35), (14, 36), 6)
        pygame.draw.line(s, ink, (30, 32), (14, 33), 2)
        pygame.draw.arc(s, (124, 84, 46), (4, 16, 22, 42), math.pi * 0.55, math.pi * 1.45, 4)
        pygame.draw.line(s, (214, 206, 190), (15, 18), (15, 56), 1)
        # Knocked arrow
        pygame.draw.line(s, (236, 224, 192), (4, 36), (26, 36), 2)
        pygame.draw.polygon(s, WHITE, [(2, 36), (8, 33), (8, 39)])

        left_img = s
        right_img = pygame.transform.flip(left_img, True, False)
        sprites[lvl] = (left_img, right_img)
    return sprites

TITAN_SIZE = (230, 250)
TITAN_EYES = ((101, 62), (129, 62), (108, 49), (122, 49))   # inside the sprite


def make_titan_sprites():
    custom = try_load_image("titan.png", (198, 213))
    if custom is not None:
        return [custom, custom]
    frames = []
    for step in (0, 1):
        s = pygame.Surface(TITAN_SIZE, pygame.SRCALPHA)
        ink = (4, 2, 4)
        hide = (30, 22, 28)
        iron = (48, 38, 46)
        rim = (128, 40, 36)
        bone = (196, 182, 156)
        lava = (255, 72, 20)

        def shape(color, points, edge=3):
            pygame.draw.polygon(s, color, points)
            pygame.draw.polygon(s, ink, points, edge)

        pygame.draw.ellipse(s, (0, 0, 0, 170), (30, 232, 170, 18))

        # Tattered cape
        shape((44, 8, 12), [(62, 80), (168, 80), (206, 222), (184, 204), (172, 236), (150, 200),
                            (116, 228), (84, 200), (62, 238), (48, 204), (22, 226)])

        # Clawed legs
        for x in ((78, 152) if step == 0 else (94, 136)):
            shape(hide, [(x - 22, 160), (x + 22, 160), (x + 15, 236), (x - 15, 236)])
            for c in (-14, 0, 14):
                shape(bone, [(x + c - 5, 232), (x + c + 5, 232), (x + c, 249)], 1)

        # Hunched torso with glowing cracks
        shape(iron, [(52, 78), (115, 64), (178, 78), (160, 176), (115, 190), (70, 176)], 4)
        for crack in ([(115, 98), (104, 118), (118, 136), (106, 170)],
                      [(104, 118), (80, 112), (70, 128)], [(118, 136), (142, 142), (150, 164)]):
            pygame.draw.lines(s, (130, 22, 8), False, crack, 7)
            pygame.draw.lines(s, lava, False, crack, 3)
        for y in (118, 136, 154):                      # exposed ribs
            pygame.draw.arc(s, bone, (74, y - 14, 38, 24), 3.5, 5.6, 4)
            pygame.draw.arc(s, bone, (118, y - 14, 38, 24), 3.8, 5.9, 4)

        # Spiked pauldrons
        for side, x in ((-1, 62), (1, 168)):
            for dx, tall in ((-18, 34), (2, 46), (20, 30)):
                px = x + side * dx
                shape(bone, [(px - 8, 78), (px + 8, 78), (px + side * 12, 78 - tall)], 2)
            pygame.draw.ellipse(s, hide, (x - 36, 66, 72, 46))
            pygame.draw.ellipse(s, rim, (x - 36, 66, 72, 46), 4)
            pygame.draw.circle(s, bone, (x, 92), 11)    # skull trophy
            pygame.draw.circle(s, ink, (x - 4, 91), 3)
            pygame.draw.circle(s, ink, (x + 4, 91), 3)

        # Left arm with long claws
        hand = 160 if step == 0 else 148
        pygame.draw.line(s, ink, (54, 100), (28, hand), 28)
        pygame.draw.line(s, hide, (54, 100), (28, hand), 22)
        for dx in (-16, -4, 8):
            shape(bone, [(24 + dx, hand), (34 + dx, hand), (18 + dx, hand + 34)], 1)

        # Right arm with a huge blood-stained cleaver
        grip = (196, 128 if step == 0 else 146)
        pygame.draw.line(s, ink, (174, 100), grip, 28)
        pygame.draw.line(s, hide, (174, 100), grip, 22)
        pygame.draw.line(s, (84, 58, 40), (grip[0] - 6, grip[1] + 26), (grip[0] + 6, grip[1] - 40), 9)
        gy = grip[1]
        blade = [(192, gy - 100), (228, gy - 86), (224, gy - 40), (200, gy - 26), (204, gy - 52), (190, gy - 60)]
        shape((112, 116, 126), blade)
        pygame.draw.lines(s, (150, 18, 18), False, [(227, gy - 84), (223, gy - 42), (202, gy - 28)], 5)

        # Great curved horns
        shape(bone, [(96, 48), (66, 40), (48, 22), (46, 2), (60, 20), (78, 26), (100, 32)])
        shape(bone, [(134, 48), (164, 40), (182, 22), (184, 2), (170, 20), (152, 26), (130, 32)])

        # Skull-like head, four eyes, open fanged jaw
        shape(hide, [(90, 36), (115, 28), (140, 36), (146, 70), (134, 100), (115, 108), (96, 100), (84, 70)], 4)
        pygame.draw.lines(s, rim, False, [(88, 56), (110, 66), (115, 74), (120, 66), (142, 56)], 4)
        for i, (ex, ey) in enumerate(TITAN_EYES):
            r = 7 if i < 2 else 4
            pygame.draw.circle(s, (120, 8, 8), (ex, ey), r)
            pygame.draw.circle(s, (255, 40, 24), (ex, ey), r - 2)
            pygame.draw.circle(s, (255, 220, 160), (ex, ey), 2 if i < 2 else 1)
        drop = 4 if step == 0 else 10
        pygame.draw.polygon(s, (90, 6, 6), [(96, 78), (134, 78), (126, 96 + drop), (104, 96 + drop)])
        for x in range(98, 132, 8):
            pygame.draw.polygon(s, WHITE, [(x, 78), (x + 7, 78), (x + 3, 89)])
        for x in range(104, 124, 7):
            pygame.draw.polygon(s, WHITE, [(x, 96 + drop), (x + 6, 96 + drop), (x + 3, 85 + drop)])

        frames.append(s)
    return frames

def make_enemy_sprites():
    """High-res animated medieval enemies (auto-loads assets/shadows.png, konni.png, kortac.png if present)."""
    out = {}

    # 1. Shadows: Armored knight with sword & round shield
    custom_s = try_load_image("shadows.png", (68, 76))
    if custom_s is not None:
        out["Shadows"] = [custom_s, custom_s]
    else:
        frames = []
        for step in (0, 1):
            s = pygame.Surface((72, 78), pygame.SRCALPHA)
            ink = (12, 12, 16)
            steel = (128, 136, 150)
            steel_hi = (192, 202, 218)

            pygame.draw.ellipse(s, (0, 0, 0, 110), (16, 68, 38, 8))

            # Marching armored legs
            l_foot = (22, 72) if step == 0 else (34, 72)
            r_foot = (46, 72) if step == 0 else (30, 72)
            pygame.draw.line(s, ink, (30, 52), l_foot, 9)
            pygame.draw.line(s, ink, (36, 52), r_foot, 9)
            pygame.draw.line(s, (78, 72, 68), (30, 52), l_foot, 5)
            pygame.draw.line(s, (78, 72, 68), (36, 52), r_foot, 5)

            # Raised sword arm
            sy = 24 if step == 0 else 16
            pygame.draw.line(s, (168, 178, 192), (44, 36), (62, sy), 4)
            pygame.draw.line(s, WHITE, (45, 35), (62, sy), 1)
            pygame.draw.line(s, (176, 136, 68), (42, 34), (49, 40), 3)

            # Armored torso & crimson surcoat
            pygame.draw.polygon(s, steel, [(22, 26), (44, 26), (46, 54), (20, 54)])
            pygame.draw.rect(s, (96, 46, 44), (26, 36, 16, 16))
            pygame.draw.line(s, steel_hi, (24, 28), (42, 28), 3)
            pygame.draw.polygon(s, ink, [(22, 26), (44, 26), (46, 54), (20, 54)], 2)

            # Iron helmet with visor slit
            pygame.draw.ellipse(s, steel, (24, 8, 22, 22))
            pygame.draw.arc(s, steel_hi, (25, 9, 20, 18), 0.3, 2.7, 2)
            pygame.draw.line(s, (18, 16, 20), (32, 18), (44, 18), 3)
            pygame.draw.ellipse(s, ink, (24, 8, 22, 22), 2)

            # Round iron-rimmed wooden shield
            pygame.draw.circle(s, (108, 72, 44), (40, 42), 14)
            pygame.draw.circle(s, steel, (40, 42), 14, 3)
            pygame.draw.circle(s, ink, (40, 42), 15, 2)
            pygame.draw.circle(s, steel_hi, (40, 42), 4)

            frames.append(s)
        out["Shadows"] = frames

    out["Titan"] = make_titan_sprites()

    # 2. Konni: Fast horned-helm raider in bronze armor
    custom_k = try_load_image("konni.png", (68, 72))
    if custom_k is not None:
        out["Konni"] = [custom_k, custom_k]
    else:
        frames = []
        for step in (0, 1):
            s = pygame.Surface((70, 74), pygame.SRCALPHA)
            ink = (14, 12, 14)
            bronze = (176, 114, 52)
            bronze_hi = (232, 172, 92)

            pygame.draw.ellipse(s, (0, 0, 0, 105), (16, 64, 36, 8))

            l_foot = (18, 68) if step == 0 else (34, 68)
            r_foot = (48, 68) if step == 0 else (26, 68)
            pygame.draw.line(s, ink, (32, 48), l_foot, 8)
            pygame.draw.line(s, ink, (36, 48), r_foot, 8)
            pygame.draw.line(s, (104, 68, 38), (32, 48), l_foot, 4)
            pygame.draw.line(s, (104, 68, 38), (36, 48), r_foot, 4)

            # Leaning sprinting torso
            pygame.draw.polygon(s, bronze, [(24, 24), (46, 22), (44, 50), (22, 50)])
            pygame.draw.line(s, bronze_hi, (26, 26), (44, 24), 3)
            pygame.draw.polygon(s, ink, [(24, 24), (46, 22), (44, 50), (22, 50)], 2)

            # Horned helmet
            pygame.draw.ellipse(s, (108, 104, 116), (26, 7, 22, 20))
            pygame.draw.ellipse(s, ink, (26, 7, 22, 20), 2)
            pygame.draw.polygon(s, (226, 214, 188), [(27, 13), (20, 4), (31, 10)])
            pygame.draw.polygon(s, (226, 214, 188), [(45, 13), (52, 4), (42, 10)])
            pygame.draw.circle(s, (245, 152, 56), (41, 16), 2)

            # Battle axe
            ay = 22 if step == 0 else 32
            pygame.draw.line(s, (118, 78, 42), (40, 36), (60, ay), 4)
            pygame.draw.polygon(s, (198, 208, 222), [(55, ay - 6), (64, ay - 2), (61, ay + 8), (54, ay + 3)])
            pygame.draw.polygon(s, ink, [(55, ay - 6), (64, ay - 2), (61, ay + 8), (54, ay + 3)], 2)

            frames.append(s)
        out["Konni"] = frames

    # 3. Kortac: Hulking dark-iron siege brute
    custom_b = try_load_image("kortac.png", (86, 94))
    if custom_b is not None:
        out["Kortac"] = [custom_b, custom_b]
    else:
        frames = []
        for step in (0, 1):
            s = pygame.Surface((88, 96), pygame.SRCALPHA)
            ink = (8, 8, 12)
            plate = (46, 48, 58)
            plate_hi = (98, 104, 120)

            pygame.draw.ellipse(s, (0, 0, 0, 130), (16, 84, 54, 10))

            lx = 28 if step == 0 else 34
            rx = 52 if step == 0 else 44
            pygame.draw.rect(s, plate, (lx - 7, 62, 14, 26), border_radius=3)
            pygame.draw.rect(s, plate, (rx - 7, 62, 14, 26), border_radius=3)
            pygame.draw.rect(s, ink, (lx - 7, 62, 14, 26), 2, border_radius=3)
            pygame.draw.rect(s, ink, (rx - 7, 62, 14, 26), 2, border_radius=3)

            # Massive pauldrons & dark breastplate
            pygame.draw.rect(s, plate, (16, 24, 50, 42), border_radius=8)
            pygame.draw.ellipse(s, plate_hi, (12, 22, 22, 18))
            pygame.draw.ellipse(s, plate_hi, (48, 22, 22, 18))
            pygame.draw.rect(s, (78, 38, 44), (30, 36, 22, 26))
            pygame.draw.rect(s, ink, (16, 24, 50, 42), 3, border_radius=8)

            # Heavy greathelm + ember eyes
            pygame.draw.rect(s, plate, (28, 6, 26, 22), border_radius=5)
            pygame.draw.line(s, plate_hi, (30, 8), (52, 8), 2)
            pygame.draw.rect(s, ink, (28, 6, 26, 22), 2, border_radius=5)
            pygame.draw.circle(s, (240, 118, 42), (42, 16), 2)
            pygame.draw.circle(s, (240, 118, 42), (49, 16), 2)

            # Heavy war-mace
            my = 34 if step == 0 else 46
            pygame.draw.line(s, (88, 62, 42), (58, 48), (78, my), 5)
            pygame.draw.circle(s, plate_hi, (78, my), 9)
            pygame.draw.circle(s, ink, (78, my), 9, 2)

            frames.append(s)
        out["Kortac"] = frames

    return out


# ------------------------------------------------------------
# MAP: THE MOONLIT RIDGE (NATIVE 1920x1080 EDITION)
# ------------------------------------------------------------

class Perch:
    """Elevated defensive post where archers snap cleanly for bonus range."""

    def __init__(self, x, y, slot_w=72, range_bonus=1.25, label="HIGH GROUND"):
        self.x = int(x)
        self.y = int(y)
        self.width = slot_w
        self.range_bonus = range_bonus
        self.label = label
        self.occupied_by = None

    @property
    def archer_pos(self):
        return (self.x, self.y)

    def contains(self, mx, my, snap_radius=58):
        return math.hypot(mx - self.x, my - (self.y - 28)) <= snap_radius


class MoonlitRidgeMap:
    """Native 1920x1080 medieval Moonlit Ridge with soft lighting and optional PNG map loading."""

    name = "THE MOONLIT RIDGE"
    num_lanes = 2

    # Key coordinates in native 1920x1080 screen space
    SLOPE_LEFT_Y = 486
    SLOPE_END_X = 462
    BRIDGE_Y = 702
    BRIDGE_END_X = 1284
    STAIR_END_X = 1614
    LOWER_Y = GROUND_Y               # 1008
    FORTRESS_X = 1686
    FORTRESS_TOP_Y = 582
    WATCHTOWER_X = 1512
    WATCHTOWER_Y = 810

    def __init__(self):
        self.width = width
        self.height = height

        # Optional custom full-res PNG map layers (assets/map_bg.png & assets/map_fg.png)
        self.custom_bg = try_load_image("map_bg.png", (width, height), alpha=False)
        self.custom_fg = try_load_image("map_fg.png", (width, height), alpha=True)

        self.perches = [
            Perch(612, self.BRIDGE_Y, 72, 1.25, "BRIDGE BARRICADE"),
            Perch(1026, self.BRIDGE_Y, 72, 1.25, "BRIDGE PARAPET"),
            Perch(1176, self.BRIDGE_Y, 72, 1.25, "STAIR HEAD"),
            Perch(912, 843, 76, 1.25, "ARCH SCAFFOLD"),
            Perch(1104, 882, 76, 1.25, "VALLEY SCAFFOLD"),
            Perch(self.WATCHTOWER_X, self.WATCHTOWER_Y, 76, 1.25, "RAMP WATCHTOWER"),
            Perch(1742, self.FORTRESS_TOP_Y, 76, 2.45, "FORTRESS WALL"),
        ]

        # Braziers & siege fire points: (x, y, flame_size, glow_radius)
        self.flames = [
            (54, 465, 13, 120),       # Far-left ridge fire
            (378, 516, 15, 135),      # Ridge trebuchet fire
            (252, 594, 9, 85),        # Left slope wall brazier
            (750, 712, 10, 95),       # Central aqueduct brazier
            (1650, 950, 9, 85),       # Fortress courtyard brazier
            (1719, 540, 9, 85),       # Fortress battlement brazier
        ]

        # Pre-rendered smooth additive glows (NO hard orange circles!)
        self.glow_cache = {
            rad: make_radial_glow(rad, (115, 48, 12), power=2.6)
            for rad in {f[3] for f in self.flames}
        }
        self.smoke_puff_img = make_soft_puff(58, (28, 30, 38), max_alpha=24)
        self.mist_puff_img = make_soft_puff(150, (38, 58, 96), max_alpha=16)

        self.smoke_puffs = [
            [random.uniform(10, 440), random.uniform(140, 520),
             random.uniform(18, 38), random.uniform(0, 6.28)]
            for _ in range(18)
        ]
        self.embers = [
            [random.uniform(0, width), random.uniform(HUD_HEIGHT, self.LOWER_Y),
             random.uniform(26, 68), random.uniform(0, 6.28), random.uniform(0.7, 1.8)]
            for _ in range(52)
        ]

        self._init_sky()

        # Pre-rendered native 1920x1080 static layers
        self.sky_layer = self._make_sky_and_clouds()
        self.bg_ruins_layer = self._make_bg_ruins_layer()
        self.architecture_layer = self._make_architecture_layer()
        self.fore_spikes_layer = self._make_fore_spikes_layer()
        self.hud_frame = self._make_gothic_hud_frame()

    def _init_sky(self):
        rng = random.Random(42)
        self.stars = [
            [rng.randint(24, width - 24), rng.randint(HUD_HEIGHT + 12, 495),
             rng.uniform(0, 6.28), i % 7 == 0]
            for i in range(135)
        ]
        ccx, ccy = 912, 258
        self.constellation_pts = [
            (ccx - 30, ccy - 78), (ccx + 3, ccy - 42), (ccx + 18, ccy),
            (ccx + 3, ccy + 42), (ccx - 30, ccy + 78), (ccx - 102, ccy),
            (ccx + 60, ccy), (ccx - 30, ccy), (ccx + 39, ccy - 18), (ccx + 39, ccy + 18),
        ]
        self.constellation_edges = [
            (0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (5, 6), (6, 8), (6, 9),
        ]

    # --- Lane Pathing & Placement API ---
    def pick_lane(self, wave):
        if wave < 2:
            return 0
        return random.choices([0, 1], weights=[6, 4])[0]

    def get_lane_y(self, lane, screen_x):
        if lane == 1:
            return float(self.LOWER_Y)
        if screen_x <= self.SLOPE_END_X:
            frac = max(0.0, screen_x / self.SLOPE_END_X)
            return self.SLOPE_LEFT_Y + (self.BRIDGE_Y - self.SLOPE_LEFT_Y) * frac
        if screen_x <= self.BRIDGE_END_X:
            return float(self.BRIDGE_Y)
        if screen_x <= self.STAIR_END_X:
            frac = (screen_x - self.BRIDGE_END_X) / (self.STAIR_END_X - self.BRIDGE_END_X)
            return self.BRIDGE_Y + (self.LOWER_Y - self.BRIDGE_Y) * frac
        return float(self.LOWER_Y)

    def reset_perches(self):
        for p in self.perches:
            p.occupied_by = None

    def find_perch(self, mx, my):
        best = None
        best_d = 9999
        for p in self.perches:
            if p.occupied_by is None and p.contains(mx, my):
                d = math.hypot(mx - p.x, my - (p.y - 26))
                if d < best_d:
                    best = p
                    best_d = d
        return best

    def get_ground_snap(self, x, y, base_left):
        if x < 180 or x >= base_left - 40:
            return None
        if 480 <= x <= 1270 and abs(y - (self.BRIDGE_Y - 28)) <= 50:
            return (x, self.BRIDGE_Y)
        if abs(y - (self.LOWER_Y - 28)) <= 52:
            return (x, self.LOWER_Y)
        return None

    # --- Pre-rendered Native 1920x1080 Layers ---
    def _make_sky_and_clouds(self):
        surf = pygame.Surface((width, height))
        for y in range(height):
            a = min(1.0, y / (height * 0.85))
            r = int(6 + 16 * a)
            g = int(10 + 26 * a)
            b = int(24 + 52 * a)
            pygame.draw.line(surf, (r, g, b), (0, y), (width, y))

        # Faint warm siege glow, low on the left horizon only
        left_glow = make_radial_glow(340, (50, 20, 8), power=2.6)
        surf.blit(left_glow, (-170, 250), special_flags=pygame.BLEND_RGB_ADD)

        # Moon + soft halo
        mx, my, rad = 1314, 204, 88
        moon_halo = make_radial_glow(240, (60, 86, 130), power=2.6)
        surf.blit(moon_halo, (mx - 240, my - 240), special_flags=pygame.BLEND_RGB_ADD)

        m_small = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(m_small, (222, 233, 248), (32, 32), 30)
        for dx, dy, cr, col in (
            (-9, -8, 8, (186, 201, 224)), (-12, 4, 6, (176, 193, 218)),
            (8, -6, 7, (190, 205, 226)), (12, 6, 5, (180, 197, 220)),
            (-2, 10, 5, (194, 208, 228)),
        ):
            pygame.draw.circle(m_small, (*col, 150), (32 + dx, 32 + dy), cr)
        surf.blit(pygame.transform.smoothscale(m_small, (rad * 2, rad * 2)),
                  (mx - rad, my - rad))

        # Thin, soft, drifting wisps (many small flat puffs, NOT big banks)
        rng = random.Random(7)
        k = 6
        cl = pygame.Surface((width // k, height // k), pygame.SRCALPHA)
        for _ in range(55):
            px = rng.randint(0, width)
            py = rng.randint(70, 380)
            rx = rng.randint(10, 26)
            ry = rng.randint(2, 4)
            d = math.hypot(px - mx, py - my)
            lit = max(0.0, 1.0 - d / 520)          # brighter near the moon
            col = (int(24 + 70 * lit), int(34 + 80 * lit), int(60 + 90 * lit))
            alpha = rng.randint(22, 48)
            pygame.draw.ellipse(cl, (*col, alpha),
                                (px // k - rx, py // k - ry, rx * 2, ry * 2))
        surf.blit(pygame.transform.smoothscale(cl, (width, height)), (0, 0))

        return surf

    def _make_bg_ruins_layer(self):
        surf = pygame.Surface((width, height), pygame.SRCALPHA)

        # Distant mountain range
        far_mtn = [
            (0, height), (0, 474), (204, 426), (435, 492), (708, 360),
            (975, 510), (1230, 402), (1494, 516), (1704, 444), (1920, 498), (1920, height)
        ]
        pygame.draw.polygon(surf, (15, 23, 42, 255), far_mtn)

        # Closer silhouetted ridge
        near_mtn = [
            (0, height), (0, 528), (336, 468), (585, 552), (864, 498),
            (1122, 564), (1392, 522), (1680, 576), (1920, 534), (1920, height)
        ]
        pygame.draw.polygon(surf, (11, 17, 32, 255), near_mtn)

        # Distant ruined keep & twin-turret castle in valley mist
        keep_col = (13, 21, 37, 255)
        pygame.draw.rect(surf, keep_col, (1272, 486, 78, 225))
        for i in range(4):
            pygame.draw.rect(surf, keep_col, (1266 + i * 24, 468, 15, 18))
        pygame.draw.rect(surf, keep_col, (1554, 582, 90, 150))
        pygame.draw.rect(surf, keep_col, (1548, 552, 24, 36))
        pygame.draw.rect(surf, keep_col, (1620, 558, 24, 30))

        # Far-left burning siege silhouettes & trebuchets
        siege = (12, 13, 20, 255)
        pygame.draw.rect(surf, siege, (132, 354, 90, 210))
        pygame.draw.rect(surf, siege, (264, 396, 66, 168))

        # Trebuchet 1
        pygame.draw.polygon(surf, siege, [(144, 495), (186, 354), (228, 495)])
        pygame.draw.line(surf, siege, (132, 384), (276, 306), 6)
        pygame.draw.line(surf, siege, (270, 312), (270, 432), 2)
        pygame.draw.circle(surf, siege, (270, 438), 14)

        # Trebuchet 2
        pygame.draw.polygon(surf, siege, [(408, 555), (438, 426), (468, 555)])
        pygame.draw.line(surf, siege, (402, 456), (504, 402), 5)
        pygame.draw.line(surf, siege, (498, 408), (498, 498), 2)
        pygame.draw.circle(surf, siege, (498, 504), 11)

        return surf

    def _draw_stone_blocks(self, surf, rect, base_col, hi_col, sh_col, bw=34, bh=18, seed=1):
        """High-res ashlar stonework with subtle variation, crisp mortar, and moonlit bevels."""
        rng = random.Random(seed)
        pygame.draw.rect(surf, sh_col, rect)
        for row_idx, y in enumerate(range(rect.top, rect.bottom, bh)):
            offset = (bw // 2) if (row_idx % 2 == 1) else 0
            for x in range(rect.left - offset, rect.right, bw):
                bx = max(rect.left, x)
                ex = min(rect.right, x + bw - 2)
                ey = min(rect.bottom, y + bh - 2)
                if ex <= bx or ey <= y:
                    continue
                delta = rng.randint(-10, 10)
                col = tuple(max(0, min(255, c + delta)) for c in base_col)
                pygame.draw.rect(surf, col, (bx, y, ex - bx, ey - y))
                if ey - y >= 4:
                    pygame.draw.line(surf, hi_col, (bx, y), (ex - 1, y), 1)
                    pygame.draw.line(surf, sh_col, (bx, ey - 1), (ex - 1, ey - 1), 1)

    def _draw_wood_stakes(self, surf, x, y, count=7, height_px=72):
        for i in range(count):
            sx = x + i * 16
            lean = -22 if i % 2 == 0 else -12
            h = height_px + (i % 3) * 9
            pygame.draw.line(surf, (16, 11, 9), (sx, y), (sx + lean, y - h), 8)
            pygame.draw.line(surf, (88, 58, 34), (sx, y), (sx + lean, y - h), 4)
            pygame.draw.line(surf, (148, 114, 76), (sx + lean, y - h), (sx + lean // 2, y - h // 2), 1)
        pygame.draw.line(surf, (38, 24, 16), (x - 12, y - 26), (x + count * 16 - 8, y - 26), 6)
        pygame.draw.line(surf, (112, 78, 46), (x - 12, y - 28), (x + count * 16 - 8, y - 28), 2)

    def _draw_banner(self, surf, cx, top_y, col, emblem_col):
        pts = [(cx - 21, top_y), (cx + 21, top_y), (cx + 18, top_y + 90),
               (cx + 6, top_y + 72), (cx, top_y + 102), (cx - 9, top_y + 75), (cx - 18, top_y + 93)]
        pygame.draw.polygon(surf, (10, 10, 14, 170), [(p[0] + 4, p[1] + 4) for p in pts])
        pygame.draw.polygon(surf, col, pts)
        pygame.draw.polygon(surf, (26, 24, 30), pts, 2)
        pygame.draw.line(surf, (148, 128, 92), (cx - 26, top_y), (cx + 26, top_y), 3)
        pygame.draw.polygon(surf, emblem_col, [(cx - 9, top_y + 24), (cx + 9, top_y + 24),
                                               (cx + 9, top_y + 45), (cx, top_y + 54), (cx - 9, top_y + 45)])

    def _draw_brazier_stand(self, surf, x, y, mounted=True):
        if mounted:
            pygame.draw.line(surf, (20, 18, 24), (x, y + 12), (x, y + 42), 5)
            pygame.draw.line(surf, (58, 54, 62), (x - 14, y + 26), (x, y + 38), 3)
        else:
            pygame.draw.line(surf, (20, 18, 24), (x - 12, y + 36), (x, y + 12), 4)
            pygame.draw.line(surf, (20, 18, 24), (x + 12, y + 36), (x, y + 12), 4)
        pygame.draw.polygon(surf, (34, 30, 36), [(x - 20, y), (x + 20, y), (x + 12, y + 15), (x - 12, y + 15)])
        pygame.draw.line(surf, (124, 96, 64), (x - 20, y), (x + 20, y), 2)

    def _make_architecture_layer(self):
        surf = pygame.Surface((width, height), pygame.SRCALPHA)

        stone_mid = (64, 70, 82)
        stone_hi = (112, 122, 136)
        stone_sh = (22, 26, 34)

        # 1. Left Upper Approach Stone Slope
        slope_poly = [(0, self.SLOPE_LEFT_Y), (self.SLOPE_END_X, self.BRIDGE_Y),
                      (self.SLOPE_END_X, self.BRIDGE_Y + 42), (0, self.SLOPE_LEFT_Y + 78)]
        pygame.draw.polygon(surf, (44, 50, 60), slope_poly)
        pygame.draw.line(surf, (132, 144, 160), (0, self.SLOPE_LEFT_Y), (self.SLOPE_END_X, self.BRIDGE_Y), 4)
        for sx in range(0, self.SLOPE_END_X, 24):
            frac = sx / self.SLOPE_END_X
            sy = int(self.SLOPE_LEFT_Y + (self.BRIDGE_Y - self.SLOPE_LEFT_Y) * frac)
            if sx % 48 == 0:
                pygame.draw.ellipse(surf, (48, 72, 42, 210), (sx, sy + 6, 16, 7))

        # 2. Central 5-Arch Stone Aqueduct Bridge
        arch_span = 216
        arch_starts = [84, 300, 516, 732, 948]
        bridge_top = self.BRIDGE_Y
        deck_rect = pygame.Rect(0, bridge_top, self.BRIDGE_END_X, 72)
        self._draw_stone_blocks(surf, deck_rect, stone_mid, stone_hi, stone_sh, bw=36, bh=18, seed=11)

        # Cornice trim + ambient shadow line
        pygame.draw.line(surf, (152, 162, 178), (0, bridge_top), (self.BRIDGE_END_X, bridge_top), 4)
        pygame.draw.line(surf, stone_sh, (0, bridge_top + 5), (self.BRIDGE_END_X, bridge_top + 5), 2)

        # Crumbling waist-high stone parapet wall on right half of bridge
        parapet = pygame.Rect(852, bridge_top - 36, 414, 36)
        self._draw_stone_blocks(surf, parapet, (56, 62, 74), (98, 108, 122), stone_sh, bw=32, bh=15, seed=22)
        pygame.draw.polygon(surf, (74, 82, 94), [(798, bridge_top), (825, bridge_top - 21), (852, bridge_top - 33), (852, bridge_top)])

        # Arches & Fluted Piers
        pier_xs = [84, 300, 516, 732, 948, 1164]
        for ax in arch_starts:
            spandrel = pygame.Rect(ax, bridge_top + 48, arch_span, 102)
            self._draw_stone_blocks(surf, spandrel, (48, 54, 66), (82, 92, 104), stone_sh, bw=30, bh=18, seed=ax)
            center = (ax + arch_span // 2, bridge_top + 156)
            pygame.draw.circle(surf, (0, 0, 0, 0), center, 84)
            pygame.draw.rect(surf, (0, 0, 0, 0), (center[0] - 84, center[1], 168, 180))
            # Carved stone arch ring + keystone
            pygame.draw.arc(surf, stone_hi, (center[0] - 90, center[1] - 90, 180, 180), 0, math.pi, 7)
            pygame.draw.arc(surf, stone_sh, (center[0] - 84, center[1] - 84, 168, 168), 0, math.pi, 3)
            pygame.draw.rect(surf, stone_hi, (center[0] - 9, center[1] - 96, 18, 20))
            pygame.draw.rect(surf, stone_sh, (center[0] - 9, center[1] - 96, 18, 20), 2)

        for px in pier_xs:
            pier = pygame.Rect(px - 21, bridge_top + 78, 42, self.LOWER_Y - (bridge_top + 78))
            pygame.draw.rect(surf, (56, 62, 74), pier)
            # Fluted grooves + directional moonlight rim
            for fx in range(pier.left + 8, pier.right - 6, 10):
                pygame.draw.line(surf, (36, 40, 50), (fx, pier.top + 14), (fx, pier.bottom - 14), 2)
            pygame.draw.line(surf, stone_hi, (pier.right - 3, pier.top), (pier.right - 3, pier.bottom), 3)
            pygame.draw.line(surf, stone_sh, (pier.left, pier.top), (pier.left, pier.bottom), 3)
            pygame.draw.rect(surf, stone_hi, (px - 30, bridge_top + 72, 60, 14))
            pygame.draw.rect(surf, stone_sh, (px - 30, bridge_top + 86, 60, 5))
            pygame.draw.rect(surf, (74, 80, 92), (px - 30, self.LOWER_Y - 22, 60, 22))
            pygame.draw.rect(surf, stone_sh, (px - 30, self.LOWER_Y - 22, 60, 22), 2)

        # Draped iron chains under arches
        for ax in (300, 516, 732):
            pts = []
            for step in range(13):
                f = step / 12
                x = ax + 42 + f * (arch_span - 84)
                y = bridge_top + 114 + int(54 * math.sin(f * math.pi))
                pts.append((x, y))
            pygame.draw.lines(surf, (18, 20, 26), False, pts, 4)
            pygame.draw.lines(surf, (76, 84, 98), False, [(p[0], p[1] - 1) for p in pts], 1)
            pygame.draw.line(surf, (18, 20, 26), (ax + 162, bridge_top + 84), (ax + 162, bridge_top + 192), 3)

        # Hanging medieval banners
        self._draw_banner(surf, 108, bridge_top + 42, (72, 76, 86), (138, 118, 78))
        self._draw_banner(surf, 1032, bridge_top + 42, (56, 64, 78), (156, 128, 72))
        self._draw_banner(surf, 1140, bridge_top + 42, (92, 54, 46), (176, 148, 102))

        # 3. Under-Bridge Wooden Scaffolding, Ladders, Crates & Barrels
        wood_d = (34, 22, 16)
        wood_m = (84, 56, 32)
        wood_h = (132, 94, 56)

        # Arch 3 scaffold (perch at x=912, y=843)
        pygame.draw.rect(surf, wood_m, (822, 843, 174, 12))
        pygame.draw.line(surf, wood_h, (822, 843), (996, 843), 3)
        pygame.draw.rect(surf, wood_d, (822, 843, 174, 12), 2)
        for sx in (840, 978):
            pygame.draw.rect(surf, wood_d, (sx, 855, 9, self.LOWER_Y - 855))
            pygame.draw.line(surf, wood_m, (sx + 3, 855), (sx + 3, self.LOWER_Y), 3)
        pygame.draw.line(surf, wood_m, (844, 858), (978, 975), 4)

        # Ladder left of arch 3
        pygame.draw.line(surf, wood_m, (786, 816), (798, self.LOWER_Y), 5)
        pygame.draw.line(surf, wood_m, (813, 816), (825, self.LOWER_Y), 5)
        for ry in range(834, self.LOWER_Y, 21):
            pygame.draw.line(surf, wood_h, (789, ry), (822, ry), 3)

        # Wooden crates
        for cx, cy, cw, ch in ((888, 942, 48, 66), (936, 966, 42, 42)):
            pygame.draw.rect(surf, wood_m, (cx, cy, cw, ch))
            pygame.draw.rect(surf, wood_d, (cx, cy, cw, ch), 2)
            pygame.draw.line(surf, wood_d, (cx, cy), (cx + cw, cy + ch), 2)
            pygame.draw.line(surf, wood_h, (cx + 2, cy + 2), (cx + cw - 2, cy + 2), 2)

        # Arch 4 valley scaffold (perch at x=1104, y=882) + oak barrels
        pygame.draw.rect(surf, wood_m, (1008, 882, 204, 12))
        pygame.draw.line(surf, wood_h, (1008, 882), (1212, 882), 3)
        pygame.draw.rect(surf, wood_d, (1008, 882, 204, 12), 2)
        for sx in (1020, 1194):
            pygame.draw.rect(surf, wood_d, (sx, 894, 9, self.LOWER_Y - 894))
            pygame.draw.line(surf, wood_m, (sx + 3, 894), (sx + 3, self.LOWER_Y), 3)

        for bx, by in ((1116, 834), (1086, 954), (1128, 954), (1230, 954)):
            pygame.draw.rect(surf, (94, 60, 32), (bx, by, 34, 52), border_radius=7)
            pygame.draw.rect(surf, wood_d, (bx, by, 34, 52), 2, border_radius=7)
            pygame.draw.line(surf, (56, 60, 68), (bx + 1, by + 14), (bx + 33, by + 14), 3)
            pygame.draw.line(surf, (56, 60, 68), (bx + 1, by + 38), (bx + 33, by + 38), 3)

        # Ladder against staircase masonry
        pygame.draw.line(surf, wood_m, (1242, 858), (1254, self.LOWER_Y), 5)
        pygame.draw.line(surf, wood_m, (1266, 858), (1278, self.LOWER_Y), 5)
        for ry in range(876, self.LOWER_Y, 21):
            pygame.draw.line(surf, wood_h, (1245, ry), (1275, ry), 3)

        # 4. Stone Staircase Descending to Courtyard
        stair_poly = [
            (self.BRIDGE_END_X, self.BRIDGE_Y),
            (self.STAIR_END_X, self.LOWER_Y),
            (self.STAIR_END_X, self.LOWER_Y + 18),
            (1185, self.LOWER_Y + 18),
            (1185, self.BRIDGE_Y + 78),
        ]
        stair_surf = pygame.Surface((width, height), pygame.SRCALPHA)
        self._draw_stone_blocks(stair_surf, pygame.Rect(1185, self.BRIDGE_Y, 450, 330),
                                (50, 56, 68), (88, 98, 112), stone_sh, bw=30, bh=18, seed=77)
        mask = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), stair_poly)
        stair_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(stair_surf, (0, 0))

        steps = 22
        for i in range(steps):
            f = i / steps
            sx = int(self.BRIDGE_END_X + (self.STAIR_END_X - self.BRIDGE_END_X) * f)
            sy = int(self.BRIDGE_Y + (self.LOWER_Y - self.BRIDGE_Y) * f)
            pygame.draw.rect(surf, stone_hi, (sx, sy, 18, 6))
            pygame.draw.line(surf, stone_sh, (sx, sy + 6), (sx + 18, sy + 6), 2)

        # 5. Standalone Wooden Ramp Watchtower
        wx, wy = self.WATCHTOWER_X, self.WATCHTOWER_Y
        pygame.draw.rect(surf, wood_d, (wx - 24, wy + 12, 12, self.LOWER_Y - wy - 12))
        pygame.draw.rect(surf, wood_d, (wx + 14, wy + 12, 12, self.LOWER_Y - wy - 12))
        pygame.draw.rect(surf, wood_m, (wx - 21, wy + 12, 6, self.LOWER_Y - wy - 12))
        pygame.draw.rect(surf, wood_m, (wx + 17, wy + 12, 6, self.LOWER_Y - wy - 12))
        pygame.draw.line(surf, wood_m, (wx - 20, wy + 34), (wx + 20, wy + 80), 5)
        pygame.draw.line(surf, wood_m, (wx + 20, wy + 34), (wx - 20, wy + 80), 5)
        pygame.draw.rect(surf, wood_d, (wx - 60, wy, 120, 14))
        pygame.draw.rect(surf, wood_h, (wx - 58, wy, 116, 5))

        # 6. Spiked Wooden Barricades on Bridge Deck
        self._draw_wood_stakes(surf, 438, self.BRIDGE_Y, count=8, height_px=72)
        self._draw_wood_stakes(surf, 636, self.BRIDGE_Y, count=7, height_px=72)

        # 7. Iron Brazier Stands
        self._draw_brazier_stand(surf, 252, 600, mounted=True)
        self._draw_brazier_stand(surf, 750, 720, mounted=True)
        self._draw_brazier_stand(surf, 1650, 960, mounted=False)

        # 8. Lower Cobblestone Valley Road
        ground_rect = pygame.Rect(0, self.LOWER_Y, width, height - self.LOWER_Y)
        self._draw_stone_blocks(surf, ground_rect, (42, 46, 56), (86, 94, 106), (16, 18, 24), bw=42, bh=16, seed=99)
        pygame.draw.line(surf, (132, 140, 154), (0, self.LOWER_Y), (width, self.LOWER_Y), 3)

        return surf

    def _make_fore_spikes_layer(self):
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        self._draw_wood_stakes(surf, 168, self.LOWER_Y, count=9, height_px=68)
        self._draw_wood_stakes(surf, 564, self.LOWER_Y, count=9, height_px=68)
        return surf

    def _make_gothic_hud_frame(self):
        """Crisp native 1920x1080 medieval bronze-and-gold gothic HUD border (no glowing yellow diamond)."""
        frame = pygame.Surface((width, height), pygame.SRCALPHA)
        top_h = HUD_HEIGHT
        bot_y = height - FOOTER_HEIGHT

        pygame.draw.rect(frame, HUD_BG, (0, 0, width, top_h))
        pygame.draw.rect(frame, HUD_BG, (0, bot_y, width, FOOTER_HEIGHT))

        pygame.draw.rect(frame, HUD_BRONZE, (0, 0, width, height), 3)
        pygame.draw.line(frame, HUD_GOLD, (0, top_h), (width, top_h), 2)
        pygame.draw.line(frame, HUD_BRONZE, (0, top_h + 2), (width, top_h + 2), 2)
        pygame.draw.line(frame, HUD_BRONZE, (0, bot_y - 2), (width, bot_y - 2), 2)
        pygame.draw.line(frame, HUD_GOLD, (0, bot_y), (width, bot_y), 2)

        corners = [
            (0, top_h + 2, 1, 1),
            (width - 1, top_h + 2, -1, 1),
            (0, bot_y - 2, 1, -1),
            (width - 1, bot_y - 2, -1, -1),
        ]
        for cx, cy, dx, dy in corners:
            tri = [(cx, cy), (cx + dx * 82, cy), (cx + dx * 52, cy + dy * 20),
                   (cx + dx * 20, cy + dy * 52), (cx, cy + dy * 82)]
            pygame.draw.polygon(frame, (16, 15, 20), tri)
            pygame.draw.polygon(frame, HUD_GOLD, tri, 2)
            pygame.draw.circle(frame, HUD_BRONZE, (cx + dx * 20, cy + dy * 20), 10, 2)

        return frame

    # --- Per-frame Dynamic Drawing ---
    def _draw_dynamic_sky(self, surf, t, killstreak, killstreak_needed):
        for x, y, phase, big in self.stars:
            b = 0.5 + 0.5 * math.sin(t * 1.8 + phase)
            v = int(95 + 150 * b)
            col = (v, v, min(255, v + 22))
            if big:
                pygame.draw.circle(surf, col, (x, y), 2)
                dim = (v // 2, v // 2, min(255, v // 2 + 25))
                pygame.draw.line(surf, dim, (x - 4, y), (x + 4, y), 1)
                pygame.draw.line(surf, dim, (x, y - 4), (x, y + 4), 1)
            else:
                pygame.draw.circle(surf, col, (x, y), 1)

        # Bow-and-Arrow Constellation (charges toward Divine Volley)
        ratio = min(1.0, killstreak / max(1, killstreak_needed))
        ready = killstreak >= killstreak_needed
        pulse = 0.72 + 0.28 * math.sin(t * (5.5 if ready else 2.2))

        if ready:
            line_col = (int(248 * pulse), int(210 * pulse), int(105 * pulse))
            node_col = (255, 244, 196)
        else:
            line_col = (
                int(70 + 90 * ratio),
                int(105 + 76 * ratio),
                int(170 + 60 * ratio),
            )
            node_col = (224, 242, 255)

        for a, b in self.constellation_edges:
            pygame.draw.aaline(surf, line_col, self.constellation_pts[a], self.constellation_pts[b])

        lit = max(2, int(round(ratio * len(self.constellation_pts))))
        for idx, pt in enumerate(self.constellation_pts):
            if ready or idx < lit:
                pygame.draw.circle(surf, node_col, pt, 3)
                pygame.draw.line(surf, line_col, (pt[0] - 6, pt[1]), (pt[0] + 6, pt[1]), 1)
                pygame.draw.line(surf, line_col, (pt[0], pt[1] - 6), (pt[0], pt[1] + 6), 1)
            else:
                pygame.draw.circle(surf, (108, 134, 182), pt, 2)

    def _draw_fortress(self, surf, t, hp_ratio):
        fx, fy = self.FORTRESS_X, self.FORTRESS_TOP_Y
        fw, fh = width - fx, self.LOWER_Y - fy

        self._draw_stone_blocks(surf, pygame.Rect(fx, fy + 48, fw, fh - 48),
                                (72, 76, 86), (120, 128, 140), (22, 24, 32), bw=34, bh=18, seed=505)

        # Corbelled overhang & crenellated parapet
        pygame.draw.rect(surf, (56, 60, 70), (fx - 9, fy + 30, fw + 9, 21))
        pygame.draw.line(surf, (136, 144, 158), (fx - 9, fy + 30), (width, fy + 30), 2)
        for bx in range(fx - 6, width, 27):
            pygame.draw.rect(surf, (34, 38, 46), (bx, fy + 48, 12, 15))

        merlon_xs = [fx - 9, fx + 45, fx + 99, fx + 153, fx + 207]
        for idx, mx in enumerate(merlon_xs):
            if hp_ratio < 0.35 and idx in (1, 3):
                continue
            if hp_ratio < 0.65 and idx == 2:
                continue
            pygame.draw.rect(surf, (76, 82, 94), (mx, fy - 12, 33, 42))
            pygame.draw.line(surf, (154, 162, 176), (mx, fy - 12), (mx + 33, fy - 12), 2)
            pygame.draw.rect(surf, (22, 24, 32), (mx, fy - 12, 33, 42), 2)

        # Arrow-slit windows
        for wx, wy in ((fx + 66, fy + 114), (fx + 144, fy + 114), (fx + 66, fy + 246), (fx + 144, fy + 246)):
            pygame.draw.rect(surf, (12, 14, 20), (wx, wy, 12, 36))
            pygame.draw.line(surf, (124, 132, 146), (wx + 12, wy), (wx + 12, wy + 36), 2)

        # Structural wear cracks when damaged
        if hp_ratio < 0.70:
            pygame.draw.lines(surf, (12, 12, 18), False,
                              [(fx + 30, fy + 78), (fx + 60, fy + 132), (fx + 42, fy + 192)], 4)
        if hp_ratio < 0.40:
            pygame.draw.lines(surf, (12, 12, 18), False,
                              [(fx + 120, fy + 156), (fx + 84, fy + 252), (fx + 108, fy + 342)], 5)

        self._draw_brazier_stand(surf, 1719, 549, mounted=False)

        # Flagpole & fluttering quartered medieval banner
        pole_x = 1827
        pygame.draw.line(surf, (28, 26, 32), (pole_x, fy - 6), (pole_x, 372), 5)
        pygame.draw.line(surf, (138, 128, 106), (pole_x + 1, fy - 6), (pole_x + 1, 372), 2)
        pygame.draw.circle(surf, HUD_GOLD, (pole_x, 369), 5)

        flag_len = 162
        for i in range(0, flag_len, 2):
            wave = int(math.sin(t * 4.5 - i * 0.055) * (3 + i * 0.05))
            x = pole_x - 3 - i
            top = 396 + wave + (i // 18)
            h = max(12, 64 - int(i * 0.28))
            if i < 72:
                mid = top + h // 2
                c1 = (94, 110, 132) if i < 36 else (178, 158, 112)
                c2 = (178, 158, 112) if i < 36 else (94, 110, 132)
                pygame.draw.line(surf, c1, (x, top), (x, mid), 2)
                pygame.draw.line(surf, c2, (x, mid), (x, top + h), 2)
            else:
                pygame.draw.line(surf, (74, 90, 114), (x, top), (x, top + h), 2)
            pygame.draw.line(surf, (154, 170, 192), (x, top), (x, top + 2), 2)

    def _draw_smoke_and_flames(self, surf, t, dt):
        # Soft volumetric smoke puffs rising from the left burning siege ridge
        for p in self.smoke_puffs:
            p[1] -= p[2] * dt
            p[0] += (12 + 8 * math.sin(t + p[3])) * dt
            if p[1] < HUD_HEIGHT:
                p[1] = random.uniform(440, 535)
                p[0] = random.uniform(12, 420)
            surf.blit(self.smoke_puff_img, (int(p[0]) - 58, int(p[1]) - 58))

        # Subtle flames + smooth BLEND_RGB_ADD radial torchlight (zero opaque orange circles)
        for fx, fy, sz, glow_r in self.flames:
            flick = math.sin(t * 11 + fx) * 2.2 + math.sin(t * 23 + fy) * 1.2
            glow = self.glow_cache[glow_r]
            surf.blit(glow, (fx - glow_r, fy - glow_r), special_flags=pygame.BLEND_RGB_ADD)

            h = int(sz * 2.1 + flick)
            w = max(5, int(sz * 0.9))
            pygame.draw.polygon(surf, (218, 82, 20), [
                (fx - w, fy + 3), (fx + w, fy + 3), (fx + int(flick * 0.8), fy - h)
            ])
            pygame.draw.polygon(surf, (255, 162, 42), [
                (fx - w // 2, fy + 2), (fx + w // 2, fy + 2), (fx + int(flick * 0.5), fy - int(h * 0.72))
            ])
            pygame.draw.circle(surf, (255, 238, 168), (fx, fy), max(2, sz // 3))

    def _draw_valley_mist(self, surf, t):
        for i in range(6):
            mx = int((i * 360 + t * (16 if i % 2 == 0 else -12)) % (width + 320)) - 160
            my = 795 + (i % 3) * 32
            surf.blit(self.mist_puff_img, (mx - 150, my - 150))

    def draw_backdrop(self, surface, t, dt, killstreak, killstreak_needed, hp_ratio, wave_active):
        if self.custom_bg is not None:
            surface.blit(self.custom_bg, (0, 0))
            self._draw_dynamic_sky(surface, t, killstreak, killstreak_needed)
            self._draw_smoke_and_flames(surface, t, dt)
            return

        surface.blit(self.sky_layer, (0, 0))
        self._draw_dynamic_sky(surface, t, killstreak, killstreak_needed)
        surface.blit(self.bg_ruins_layer, (0, 0))
        self._draw_valley_mist(surface, t)
        surface.blit(self.architecture_layer, (0, 0))
        self._draw_fortress(surface, t, hp_ratio)
        self._draw_smoke_and_flames(surface, t, dt)

    def draw_perch_hints(self, surface, mouse_pos, t, can_afford=True):
        """Only shows a clean subtle range preview when hovering an empty perch (no idle glowing logos)."""
        mx, my = mouse_pos
        hovered = self.find_perch(mx, my)
        if hovered is None:
            return

        color = PARCHMENT if can_afford else RED
        preview_r = int(175 * hovered.range_bonus)
        ax, ay = hovered.x, hovered.y - 38
        ring = pygame.Surface((preview_r * 2, preview_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(ring, (*color, 18), (preview_r, preview_r), preview_r)
        pygame.draw.circle(ring, (*color, 95), (preview_r, preview_r), preview_r, 2)
        surface.blit(ring, (ax - preview_r, ay - preview_r))
        pygame.draw.line(surface, color, (hovered.x - hovered.width // 2, hovered.y),
                         (hovered.x + hovered.width // 2, hovered.y), 3)

    def draw_foreground(self, surface, t, dt, wave_active=False, volley_flash=0.0):
        if self.custom_fg is not None:
            surface.blit(self.custom_fg, (0, 0))
        elif self.custom_bg is None:
            surface.blit(self.fore_spikes_layer, (0, 0))

        # Divine Volley streaks falling from the sky constellation
        if volley_flash > 0:
            alpha = int(210 * min(1.0, volley_flash / 0.24))
            streak_surf = pygame.Surface((width, height), pygame.SRCALPHA)
            ccx, ccy = 912, 258
            for i in range(18):
                tx = int(width * (0.06 + 0.048 * i))
                ty = self.BRIDGE_Y if i % 2 == 0 else self.LOWER_Y
                pygame.draw.line(streak_surf, (255, 226, 138, alpha),
                                 (ccx + (i - 9) * 14, ccy), (tx, ty), 3)
            surface.blit(streak_surf, (0, 0))

        # Crisp rising embers
        boost = 1.4 if wave_active else 1.0
        for p in self.embers:
            p[1] -= p[2] * boost * dt
            p[0] += (16 + 12 * math.sin(t + p[3])) * dt
            if p[1] < HUD_HEIGHT:
                p[1] = self.LOWER_Y
                p[0] = random.uniform(0, width)
            b = 0.5 + 0.5 * math.sin(t * 5 + p[3])
            col = (255, int(112 + 95 * b), int(28 + 42 * b))
            pygame.draw.circle(surface, col, (int(p[0]), int(p[1])), 1 + int(p[4] * b))

        surface.blit(self.hud_frame, (0, 0))


# ------------------------------------------------------------
# GAMEPLAY SYSTEMS
# ------------------------------------------------------------

class Base:
    def __init__(self):
        self.rect = pygame.Rect(
            MoonlitRidgeMap.FORTRESS_X,
            MoonlitRidgeMap.FORTRESS_TOP_Y,
            width - MoonlitRidgeMap.FORTRESS_X,
            MoonlitRidgeMap.LOWER_Y - MoonlitRidgeMap.FORTRESS_TOP_Y,
        )
        self.max_health = BASE_MAX_HEALTH
        self.health = BASE_MAX_HEALTH

    @property
    def center(self):
        return self.rect.center

    def take_damage(self, amount):
        self.health = max(0, self.health - amount)

    def is_destroyed(self):
        return self.health <= 0

    def draw_health_bar(self, surface):
        if self.health >= self.max_health:
            return
        bar = pygame.Rect(self.rect.x + 24, self.rect.bottom - 22, 160, 10)
        pygame.draw.rect(surface, (18, 16, 20), bar)
        fill = bar.copy()
        fill.width = int(bar.width * self.health / self.max_health)
        pygame.draw.rect(surface, GREEN if self.health > 50 else RED, fill)
        pygame.draw.rect(surface, HUD_GOLD, bar, 1)


class Enemy:
    def __init__(self, kind, wave, game_map, sprite_frames):
        stats = ENEMY_TYPES[kind]
        scale_factor = 1 + 0.20 * (wave - 1)
        self.kind = kind
        self.frames = sprite_frames
        self.lane = game_map.pick_lane(wave)
        if kind == "Titan":
            self.lane = 0
        self.x = -36.0
        self.radius = stats["radius"]
        self.foot_y = game_map.get_lane_y(self.lane, self.x)
        self.y = self.foot_y - self.radius - 14
        self.max_health = stats["health"] * scale_factor
        self.health = self.max_health
        self.speed = stats["speed"] * (1 + 0.025 * (wave - 1))
        self.damage = stats["damage"] + max(0, wave - 1)
        self.reward = stats["reward"] + wave
        self.anim = random.uniform(0, 6.28)
        self.burn_time = 0.0
        self.burn_dps = 0.0

    def update(self, dt, base, game_map):
        if self.burn_time > 0:
            self.burn_time -= dt
            self.health -= self.burn_dps * dt

        target_x = base.rect.left
        if self.x < target_x:
            self.x = min(target_x, self.x + self.speed * dt)
            self.foot_y = game_map.get_lane_y(self.lane, self.x)
            self.y = self.foot_y - self.radius - 14
            self.anim += dt * (self.speed / 18.0)

    def reached_base(self, base):
        return self.x >= base.rect.left - self.radius

    def is_dead(self):
        return self.health <= 0

    def draw(self, surface):
        frame = self.frames[int(self.anim) % len(self.frames)]
        rect = frame.get_rect(midbottom=(int(self.x), int(self.foot_y) + 2))
        if self.kind == "Titan":
            now = pygame.time.get_ticks() / 1000
            pulse = int(8 * math.sin(now * 4))
            surface.blit(TITAN_AURA, (int(self.x) - 170, rect.centery - 170 + pulse),
                         special_flags=pygame.BLEND_RGB_ADD)
            for i in range(14):             # black smoke pouring off his body
                p = (now * 0.5 + i / 14) % 1
                sx = int(self.x + math.sin(i * 7.3 + now) * 75)
                sy = int(self.foot_y - 20 - p * 220)
                size = int(12 + 22 * p)
                puff = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                pygame.draw.circle(puff, (6, 0, 4, int(110 * (1 - p))), (size, size), size)
                surface.blit(puff, (sx - size, sy - size))
        surface.blit(frame, rect)

        if self.burn_time > 0:
            for _ in range(5):
                fx = int(self.x) + random.randint(-self.radius, self.radius)
                fy = int(self.foot_y) - random.randint(8, self.radius * 2)
                pygame.draw.circle(surface, (255, random.randint(90, 200), 30), (fx, fy), random.randint(2, 4))

        if self.health < self.max_health:
            bw = self.radius * 2 + 8
            bar = pygame.Rect(int(self.x) - bw // 2, rect.top - 8, bw, 5)
            pygame.draw.rect(surface, (20, 18, 22), bar)
            fill = bar.copy()
            fill.width = max(0, int(bw * self.health / self.max_health))
            pygame.draw.rect(surface, GREEN if self.health > self.max_health * 0.4 else RED, fill)
            pygame.draw.rect(surface, HUD_BRONZE, bar, 1)


class Arrow:
    SPEED = 580

    def __init__(self, x, y, target, damage, fire=False, critical=False):
        self.fire = fire
        self.critical = critical
        self.x = float(x)
        self.y = float(y)
        self.target = target
        self.damage = damage
        self.alive = True
        self.angle = math.atan2(target.y - y, target.x - x)

    def update(self, dt):
        if self.target.is_dead():
            self.alive = False
            return

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        self.angle = math.atan2(dy, dx)

        if dist <= self.SPEED * dt + self.target.radius:
            self.target.health -= self.damage
            if self.fire:
                self.target.burn_time = 3.0
                self.target.burn_dps = max(self.target.burn_dps, self.damage * 0.4)
            self.alive = False
        elif dist > 0:
            step = self.SPEED * dt
            self.x += dx / dist * step
            self.y += dy / dist * step

    def draw(self, surface):
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        streak_start = (int(self.x - ca * 34), int(self.y - sa * 34))
        tail = (int(self.x - ca * 11), int(self.y - sa * 11))
        tip = (int(self.x + ca * 11), int(self.y + sa * 11))

        pygame.draw.aaline(surface, (115, 118, 128), streak_start, tail)
        shaft = (255, 130, 30) if self.fire else (218, 198, 158)
        pygame.draw.line(surface, shaft, tail, tip, 5 if self.critical else 3)
        pygame.draw.circle(surface, GOLD if self.critical else WHITE, tip, 5 if self.critical else 2)


class Archer:
    def __init__(self, x, foot_y, sprites, range_bonus=1.0, perch_label=None):
        self.x = int(x)
        self.foot_y = int(foot_y)
        self.y = int(foot_y - 38)
        self.sprites = sprites
        self.level = 1
        self.damage = 12
        self.range = int(175 * range_bonus)
        self.perch_label = perch_label
        self.cooldown = 0.85
        self.timer = 0.15
        self.facing_left = True
        self.max_health = 100
        self.health = self.max_health

    def take_damage(self, amount):
        self.health = max(0, self.health - amount)

    def is_dead(self):
        return self.health <= 0

    def is_in_reach(self, enemy):
        close_x = abs(enemy.x - self.x) <= enemy.radius + 45
        close_y = abs(enemy.foot_y - self.foot_y) <= 200
        return close_x and close_y

    def draw_health_bar(self, surface):
        bar = pygame.Rect(self.x - 25, self.foot_y - 90, 50, 6)
        pygame.draw.rect(surface, (20, 18, 22), bar)
        fill = bar.copy()
        fill.width = int(bar.width * self.health / self.max_health)
        pygame.draw.rect(surface, GREEN if self.health > self.max_health * 0.4 else RED, fill)
        pygame.draw.rect(surface, HUD_BRONZE, bar, 1)

    @property
    def upgrade_cost(self):
        return 40 * self.level

    def upgrade(self):
        if self.level >= MAX_ARCHER_LEVEL:
            return
        self.level += 1
        self.damage = round(self.damage * 1.25)
        self.range += 22
        self.cooldown = max(0.30, self.cooldown * 0.90)
        self.max_health += 25
        self.health = self.max_health      # upgrading also fully heals

    def update(self, dt, enemies, arrows):
        self.timer -= dt
        if self.timer > 0:
            return

        target = None
        nearest_distance = self.range

        for enemy in enemies:
            current_distance = distance(self.x, self.y, enemy.x, enemy.y)
            if current_distance <= nearest_distance:
                nearest_distance = current_distance
                target = enemy

        if target is not None:
            self.facing_left = target.x <= self.x
            muzzle_x = self.x - 18 if self.facing_left else self.x + 18
            targets = [target]
            if self.level >= 4:      # double shot
                others = [e for e in enemies
                          if e is not target and distance(self.x, self.y, e.x, e.y) <= self.range]
                if others:
                    targets.append(min(others, key=lambda e: distance(self.x, self.y, e.x, e.y)))

            for victim in targets:
                critical = self.level >= 2 and random.random() < 0.2
                damage = self.damage * 2 if critical else self.damage
                arrows.append(Arrow(muzzle_x, self.y - 4, victim, damage,
                                    fire=self.level >= 3, critical=critical))
            play_sound("arrow")
            self.timer = self.cooldown

    def draw(self, surface, font, selected=False):
        if selected:
            ring = pygame.Surface((self.range * 2, self.range * 2), pygame.SRCALPHA)
            pygame.draw.circle(ring, (228, 210, 174, 18), (self.range, self.range), self.range)
            pygame.draw.circle(ring, (228, 210, 174, 95), (self.range, self.range), self.range, 2)
            surface.blit(ring, (self.x - self.range, self.y - self.range))

        left_img, right_img = self.sprites[self.level]
        img = left_img if self.facing_left else right_img
        rect = img.get_rect(midbottom=(self.x, self.foot_y + 2))
        surface.blit(img, rect)

        if self.level > 1:
            for i in range(self.level):
                px = self.x - (self.level - 1) * 4 + i * 8
                pygame.draw.circle(surface, PARCHMENT, (px, rect.top - 5), 2)


TITAN_AURA = make_radial_glow(170, (105, 8, 6), power=1.8)


class DreadAtmosphere:
    """Thick fog, darkness, blood moon, lightning and ash while the Titan is near."""

    def __init__(self):
        # Edges nearly black, centre only slightly dimmed
        small = pygame.Surface((96, 54), pygame.SRCALPHA)
        for y in range(54):
            for x in range(96):
                d = math.hypot((x - 47.5) / 48, (y - 26.5) / 27)
                small.set_at((x, y), (8, 0, 4, int(min(225, 70 + 160 * max(0, d - 0.35)))))
        self.darkness = pygame.transform.smoothscale(small, (width, height))
        self.fogs = [self.make_fog_band((62, 52, 62), 520, 130),
                     self.make_fog_band((38, 14, 18), 420, 150)]
        self.moon = make_radial_glow(150, (190, 10, 0), power=0.8)
        self.eye_glow = make_radial_glow(16, (190, 20, 10), power=1.6)
        self.flash_layer = pygame.Surface((width, height))
        self.flash_layer.fill((120, 105, 140))
        self.ash = [[random.uniform(0, width), random.uniform(0, height),
                     random.uniform(30, 90), random.randint(1, 3)] for _ in range(140)]

    def make_fog_band(self, color, band_height, count):
        w, h = width // 8, band_height // 8
        small = pygame.Surface((w, h), pygame.SRCALPHA)
        for _ in range(count):
            r = random.randint(6, 16)
            puff = make_soft_puff(r, color, max_alpha=random.randint(60, 120))
            x = random.randint(0, w)
            y = random.randint(r // 2, h - r)
            for shift in (-w, 0, w):                   # wraps without a seam
                small.blit(puff, (x - r + shift, y - r))
        return pygame.transform.smoothscale(small, (width, band_height))

    def draw_moon(self, surface, amount):
        self.moon.set_alpha(255)
        tint = self.moon.copy()
        level = int(255 * amount)
        tint.fill((level, level, level), special_flags=pygame.BLEND_RGB_MULT)
        surface.blit(tint, (1314 - 150, 204 - 150), special_flags=pygame.BLEND_RGB_ADD)
        if amount > 0.05:
            disc = pygame.Surface((180, 180), pygame.SRCALPHA)
            pygame.draw.circle(disc, (130, 4, 4, int(190 * amount)), (90, 90), 88)
            surface.blit(disc, (1314 - 90, 204 - 90))

    def draw(self, surface, t, dt, amount, lightning):
        self.darkness.set_alpha(int(255 * amount))
        surface.blit(self.darkness, (0, 0))

        for fog_band, y, speed in ((self.fogs[0], height - 540, 38), (self.fogs[1], 230, -55),
                                   (self.fogs[1], height - 400, 80)):
            fog_band.set_alpha(int(255 * amount))
            offset = int(t * speed) % width
            surface.blit(fog_band, (offset, y))
            surface.blit(fog_band, (offset - width, y))

        for p in self.ash:
            p[1] += p[2] * dt
            p[0] -= (60 + p[2]) * dt
            if p[1] > GROUND_Y or p[0] < 0:
                p[0], p[1] = random.uniform(0, width + 500), HUD_HEIGHT
            if amount > 0.3:
                color = (230, 80, 30) if p[3] == 3 else (140, 128, 132)
                pygame.draw.circle(surface, color, (int(p[0]), int(p[1])), p[3])

        if lightning > 0:
            self.flash_layer.set_alpha(int(170 * lightning / 0.25))
            surface.blit(self.flash_layer, (0, 0))
            rng = random.Random(int(t * 8))
            x, y = rng.randint(250, width - 250), HUD_HEIGHT
            points = [(x, y)]
            while y < 520:
                x += rng.randint(-60, 60)
                y += rng.randint(40, 80)
                points.append((x, y))
            pygame.draw.lines(surface, (170, 150, 255), False, points, 7)
            pygame.draw.lines(surface, WHITE, False, points, 3)

    def draw_eyes(self, surface, enemy):
        """Drawn after the fog, so the Titan's eyes burn through the darkness."""
        frame = enemy.frames[int(enemy.anim) % len(enemy.frames)]
        if frame.get_size() != TITAN_SIZE:             # custom titan.png
            return
        rect = frame.get_rect(midbottom=(int(enemy.x), int(enemy.foot_y) + 2))
        for ex, ey in TITAN_EYES[:2]:
            surface.blit(self.eye_glow, (rect.x + ex - 16, rect.y + ey - 16),
                         special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surface, (255, 190, 140), (rect.x + ex, rect.y + ey), 3)


class Game:
    def __init__(self):
        self.hud_font = pygame.font.SysFont("georgia,palatinolinotype,timesnewroman", 24, bold=True)
        self.footer_font = pygame.font.SysFont("consolas,couriernew", 17, bold=True)
        self.banner_font = pygame.font.SysFont("georgia", 24, bold=True)
        self.big_font = pygame.font.SysFont("georgia", 58, bold=True)

        self.hud_icons = make_hud_icons()
        self.archer_sprites = make_archer_sprites()
        self.enemy_sprites = make_enemy_sprites()
        self.map = MoonlitRidgeMap()
        self.atmosphere = DreadAtmosphere()

        # Red screen-edge glow used by the boss warning
        self.vignette = pygame.Surface((width, height), pygame.SRCALPHA)
        for i in range(40):
            a = int(150 * (1 - i / 40) ** 2)
            pygame.draw.rect(self.vignette, (200, 20, 20, a),
                             (i * 8, i * 6, width - i * 16, height - i * 12), 8)

        self.reset()

    def reset(self):
        self.warning_timer = 0.0
        self.warned_wave = 0
        self.shake = 0.0
        self.quake = 0.0
        self.dread = 0.0
        self.lightning = 0.0
        self.lightning_timer = 1.0
        self.heart_timer = 0.0
        self.stomp_timer = 0.0
        self.state = "playing"
        self.base = Base()
        self.map.reset_perches()
        self.enemies = []
        self.archers = []
        self.arrows = []
        self.funds = START_FUNDS
        self.wave = 0
        self.kills = 0
        self.killstreak = 0
        self.wave_active = False
        self.countdown = 1.5
        self.spawn_queue = []
        self.spawn_timer = 0.0
        self.selected = None
        self.message = "THE MOONLIT RIDGE  —  DEPLOY ARCHERS ON PERCHES OR BRIDGE"
        self.message_timer = 3.2
        self.flash = 0.0

    def say(self, message):
        self.message = message
        self.message_timer = 2.4

    def start_wave(self):
        if self.wave_active or self.state != "playing" or self.warning_timer > 0:
            return

        upcoming = self.wave + 1

        if upcoming in BOSS_WAVES and self.warned_wave != upcoming:
            self.warned_wave = upcoming
            self.warning_timer = BOSS_WARNING_TIME
            self.shake = 0.8
            play_sound("horn")
            return

        self.wave += 1
        self.wave_active = True
        play_sound("horn")

        count = 4 + 2 * self.wave
        kinds = ["Shadows"]
        weights = [15]

        if self.wave >= 2:
            kinds.append("Konni")
            weights.append(4)

        if self.wave >= 3:
            kinds.append("Kortac")
            weights.append(2 + self.wave // 3)

        self.spawn_queue = random.choices(
            kinds,
            weights=weights,
            k=count
        )

        if self.wave in BOSS_WAVES:
            self.spawn_queue.append("Titan")

        self.spawn_timer = 0.0

        if self.wave == 2:
            self.say("WAVE 2 INCOMING  —  HOSTILES BREACHING LOWER ARCHES")
        else:
            self.say(f"WAVE {self.wave} INCOMING")

    def update_waves(self, dt):
        if not self.wave_active:
            self.countdown -= dt
            if self.countdown <= 0:
                self.start_wave()
            return

        if self.spawn_queue:
            self.spawn_timer -= dt

            if self.spawn_timer <= 0:
                kind = self.spawn_queue.pop(0)

                self.enemies.append(
                    Enemy(
                        kind,
                        self.wave,
                        self.map,
                        self.enemy_sprites[kind]
                    )
                )

                if kind == "Titan":
                    self.say("THE TITAN HAS ENTERED THE VALLEY")
                    self.shake = 1.0
                    play_sound("roar")

                self.spawn_timer = max(
                    0.38,
                    1.25 - 0.045 * self.wave
                )

        elif not self.enemies:
            self.wave_active = False

            bonus = 20 + 5 * self.wave
            self.funds += bonus

            self.countdown = INTERMISSION_TIME
            self.say(f"WAVE {self.wave} CLEARED  +{bonus} FUNDS")

    def collect_dead_enemies(self):
        survivors = []
        for enemy in self.enemies:
            if enemy.is_dead():
                self.funds += enemy.reward
                self.kills += 1
                self.killstreak += 1
                if enemy.kind == "Titan":
                    self.say(f"THE TITAN IS SLAIN  +{enemy.reward} FUNDS")
                    self.flash = 0.24
                    self.shake = 0.5
            else:
                survivors.append(enemy)
        self.enemies = survivors

    def remove_dead_archers(self):
        for archer in self.archers:
            if archer.is_dead():
                if self.selected is archer:
                    self.selected = None
                for perch in self.map.perches:
                    if perch.occupied_by is archer:
                        perch.occupied_by = None
                self.say("AN ARCHER HAS FALLEN")
                play_sound("scream")
        self.archers = [a for a in self.archers if not a.is_dead()]

    def use_volley(self):
        if self.killstreak < KILLSTREAK_NEEDED:
            self.say(f"VOLLEY NOT READY  {self.killstreak}/{KILLSTREAK_NEEDED}")
            return

        for enemy in self.enemies:
            enemy.health -= VOLLEY_DAMAGE

        self.collect_dead_enemies()
        self.killstreak = 0
        self.flash = 0.24
        self.quake = QUAKE_TIME
        self.say("DIVINE VOLLEY RELEASED")
        play_sound("volley")
        play_sound("boom")

    def handle_click(self, pos):
        x, y = pos
        if y < HUD_HEIGHT or y > height - FOOTER_HEIGHT:
            return

        for archer in self.archers:
            if distance(x, y, archer.x, archer.y) <= 36:
                self.selected = archer
                return

        perch = self.map.find_perch(x, y)
        if perch is not None:
            if self.funds < ARCHER_COST:
                self.say("NOT ENOUGH FUNDS")
                return
            self.funds -= ARCHER_COST
            ax, ay = perch.archer_pos
            self.selected = Archer(ax, ay, self.archer_sprites,
                                   range_bonus=perch.range_bonus, perch_label=perch.label)
            perch.occupied_by = self.selected
            self.archers.append(self.selected)
            bonus_pct = int(round((perch.range_bonus - 1.0) * 100))
            self.say(f"DEPLOYED ON {perch.label} (+{bonus_pct}% RANGE)")
            return

        ground_pos = self.map.get_ground_snap(x, y, self.base.rect.left)
        if ground_pos is None:
            self.say("CLICK A PERCH, BRIDGE DECK, OR VALLEY ROAD TO DEPLOY")
        elif any(distance(ground_pos[0], ground_pos[1], a.x, a.foot_y) < 48 for a in self.archers):
            self.say("ARCHERS NEED MORE SPACE")
        elif self.funds < ARCHER_COST:
            self.say("NOT ENOUGH FUNDS")
        else:
            self.funds -= ARCHER_COST
            self.selected = Archer(ground_pos[0], ground_pos[1], self.archer_sprites)
            self.archers.append(self.selected)
            self.say("ARCHER DEPLOYED")

    def upgrade_selected(self):
        archer = self.selected
        if archer is None:
            self.say("SELECT AN ARCHER FIRST")
        elif archer.level >= MAX_ARCHER_LEVEL:
            self.say("ARCHER ALREADY AT MAX LEVEL")
        elif self.funds < archer.upgrade_cost:
            self.say(f"NEED {archer.upgrade_cost} FUNDS")
        else:
            self.funds -= archer.upgrade_cost
            archer.upgrade()
            self.say(f"ARCHER UPGRADED TO LEVEL {archer.level}")

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p and self.state in ("playing", "paused"):
                self.state = "paused" if self.state == "playing" else "playing"
            elif event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_u and self.state == "playing":
                self.upgrade_selected()
            elif event.key == pygame.K_SPACE and self.state == "playing":
                self.use_volley()
            elif event.key == pygame.K_n and self.state == "playing" and not self.wave_active:
                self.countdown = 0
                self.start_wave()

    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer = max(0, self.message_timer - dt)
        if self.flash > 0:
            self.flash = max(0, self.flash - dt)

        if self.shake > 0:
            self.shake = max(0, self.shake - dt)

        if self.quake > 0 and self.state != "paused":
            self.quake = max(0, self.quake - dt)

        if self.state != "playing":
            return

        self.update_dread(dt)

        if self.warning_timer > 0:
            self.warning_timer -= dt
            if self.warning_timer <= 0:
                self.warning_timer = 0
                self.start_wave()
            return

        self.update_waves(dt)

        survivors = []
        for enemy in self.enemies:
            enemy.update(dt, self.base, self.map)
            if enemy.reached_base(self.base) and not enemy.is_dead():
                self.base.take_damage(enemy.damage)
                play_sound("thud")
                self.killstreak = 0
                self.say(f"FORTRESS HIT  -{enemy.damage} HP")
            else:
                survivors.append(enemy)
        self.enemies = survivors

        # Enemies attack archers they pass close to
        for archer in self.archers:
            for enemy in self.enemies:
                if archer.is_in_reach(enemy):
                    archer.take_damage(enemy.damage * 0.7 * dt)

        self.remove_dead_archers()

        for archer in self.archers:
            archer.update(dt, self.enemies, self.arrows)

        for arrow in self.arrows:
            arrow.update(dt)
        self.arrows = [arrow for arrow in self.arrows if arrow.alive]

        self.collect_dead_enemies()

        if self.base.is_destroyed():
            self.state = "game over"
            self.say("THE FORTRESS HAS FALLEN")
            self.shake = 2.0
            play_sound("collapse")

    def update_dread(self, dt):
        titan = next((e for e in self.enemies if e.kind == "Titan"), None)
        goal = 1.0 if titan else (0.5 if self.warning_timer > 0 else 0.0)
        step = dt * 0.6
        self.dread += max(-step, min(step, goal - self.dread))
        self.lightning = max(0, self.lightning - dt)
        if goal == 0:
            return

        self.lightning_timer -= dt
        if self.lightning_timer <= 0:
            self.lightning = 0.25
            self.lightning_timer = random.uniform(3, 6)
            play_sound("thunder")

        self.heart_timer -= dt
        if self.heart_timer <= 0:
            self.heart_timer = 1.0
            play_sound("heartbeat")

        if titan:
            self.stomp_timer -= dt
            if self.stomp_timer <= 0:
                self.stomp_timer = 1.1
                self.shake = max(self.shake, 0.3)
                play_sound("thud")

    def apply_shake(self, surface):
        if (self.shake <= 0 and self.quake <= 0) or self.state == "paused":
            return
        strength = int(min(self.shake, 2.0) * 16) + 1
        big = int(QUAKE_STRENGTH * self.quake / QUAKE_TIME)
        strength = max(strength, big)
        frame = surface.copy()
        if big > 8:                       # zoom punch during Divine Volley
            grow = 1 + big / 600
            frame = pygame.transform.scale(frame, (int(width * grow), int(height * grow)))
        surface.fill((0, 0, 0))
        x = (width - frame.get_width()) // 2 + random.randint(-strength, strength)
        y = (height - frame.get_height()) // 2 + random.randint(-strength, strength)
        surface.blit(frame, (x, y))

    def draw_text_center(self, surface, text, font, color, y):
        shadow = font.render(text, True, (8, 8, 12))
        rendered = font.render(text, True, color)
        rect = rendered.get_rect(center=(width // 2, y))
        surface.blit(shadow, (rect.x + 2, rect.y + 2))
        surface.blit(rendered, rect)

    def draw_boss_ui(self, surface, t):
        # Warning sequence
        if self.warning_timer > 0:
            pulse = 0.5 + 0.5 * math.sin(t * 9)
            vig = self.vignette.copy()
            vig.set_alpha(int(110 + 145 * pulse))
            surface.blit(vig, (0, 0))

            if int(t * 4) % 2 == 0:
                self.draw_text_center(surface, "WARNING", self.big_font, RED, height // 2 - 70)
            self.draw_text_center(surface, "A TITAN APPROACHES THE RIDGE",
                                  self.hud_font, PARCHMENT, height // 2 - 10)
            self.draw_text_center(surface, f"BRACE FOR IMPACT  {math.ceil(self.warning_timer)}",
                                  self.banner_font, GOLD, height // 2 + 35)

        # Boss health bar
        for e in self.enemies:
            if e.kind == "Titan":
                bw, bh = 700, 18
                bar = pygame.Rect(width // 2 - bw // 2, HUD_HEIGHT + 100, bw, bh)
                pygame.draw.rect(surface, (18, 16, 20), bar)
                fill = bar.copy()
                fill.width = max(0, int(bw * e.health / e.max_health))
                pygame.draw.rect(surface, RED, fill)
                pygame.draw.rect(surface, HUD_GOLD, bar, 2)
                self.draw_text_center(surface, "THE TITAN", self.banner_font, PARCHMENT,
                                      bar.top - 16)
                break  

    def draw_hud(self, surface):
        y_mid = HUD_HEIGHT // 2
        x = 24

        def put_text(txt, col=PARCHMENT):
            nonlocal x
            img = self.hud_font.render(txt, True, col)
            surface.blit(img, (x, y_mid - img.get_height() // 2))
            x += img.get_width()

        def put_sep():
            nonlocal x
            x += 16
            pygame.draw.line(surface, HUD_BRONZE, (x, 12), (x, HUD_HEIGHT - 12), 2)
            x += 18

        def put_icon(key):
            nonlocal x
            ico = self.hud_icons[key]
            surface.blit(ico, (x, y_mid - ico.get_height() // 2))
            x += ico.get_width() + 8

        put_text(self.map.name)
        put_sep()
        put_text(f"WAVE {self.wave}")
        put_sep()
        put_icon("coin")
        put_text(f"FUNDS {self.funds}")
        put_sep()
        put_icon("shield")
        hp_col = PARCHMENT if self.base.health > 50 else RED
        put_text(f"FORTRESS {self.base.health}/{self.base.max_health}", hp_col)
        put_sep()
        put_text(f"KILLS {self.kills}  ")
        put_icon("swords")
        st_col = GOLD if self.killstreak >= KILLSTREAK_NEEDED else PARCHMENT
        put_text(f"STREAK {self.killstreak}/{KILLSTREAK_NEEDED}", st_col)

        if self.killstreak >= KILLSTREAK_NEEDED:
            ready = self.hud_font.render("SPACE: DIVINE VOLLEY READY", True, GOLD)
            surface.blit(ready, (width - ready.get_width() - 28, y_mid - ready.get_height() // 2))

        if self.selected:
            a = self.selected
            tag = f" [{a.perch_label}]" if a.perch_label else ""
            cost = a.upgrade_cost if a.level < MAX_ARCHER_LEVEL else "MAX"
            info = (f"ARCHER LV.{a.level}{tag}   HP {math.ceil(a.health)}/{a.max_health}   DAMAGE {a.damage}   RANGE {a.range}   "
                    f"|   U: UPGRADE ({cost})")
        else:
            info = ("CLICK PERCH, BRIDGE, OR VALLEY TO DEPLOY ARCHER (50)   |   "
                    "P: PAUSE   N: NEXT WAVE   R: RESTART")
        f_img = self.footer_font.render(info, True, PARCHMENT)
        surface.blit(f_img, (22, height - FOOTER_HEIGHT // 2 - f_img.get_height() // 2))

        if not self.wave_active and self.state == "playing":
            countdown_text = f"NEXT WAVE {max(0, math.ceil(self.countdown))}s  |  PRESS N TO START"
            self.draw_text_center(surface, countdown_text, self.banner_font, GOLD, HUD_HEIGHT + 30)

        if self.message_timer > 0:
            self.draw_text_center(surface, self.message, self.banner_font, PARCHMENT, HUD_HEIGHT + 64)

    def draw(self, surface, t, dt):
        hp_ratio = self.base.health / self.base.max_health
        self.map.draw_backdrop(surface, t, dt, self.killstreak, KILLSTREAK_NEEDED, hp_ratio, self.wave_active)

        if self.dread > 0:
            self.atmosphere.draw_moon(surface, self.dread)

        if self.state == "playing":
            self.map.draw_perch_hints(surface, pygame.mouse.get_pos(), t, self.funds >= ARCHER_COST)

        # Bats freeze while the game is paused or over
        draw_bats(surface, t, dt if self.state == "playing" else 0)
        self.base.draw_health_bar(surface)
        for archer in self.archers:
            archer.draw(surface, self.footer_font, archer is self.selected)
            archer.draw_health_bar(surface)
        for enemy in self.enemies:
            enemy.draw(surface)
        if self.dread > 0:
            moving = dt if self.state == "playing" else 0
            self.atmosphere.draw(surface, t, moving, self.dread, self.lightning)
            for enemy in self.enemies:
                if enemy.kind == "Titan":
                    self.atmosphere.draw_eyes(surface, enemy)
        for arrow in self.arrows:
            arrow.draw(surface)

        self.map.draw_foreground(surface, t, dt, self.wave_active, self.flash)
        self.draw_hud(surface)
        self.draw_boss_ui(surface, t)

        if self.flash > 0:
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((255, 230, 165, int(80 * self.flash / 0.24)))
            surface.blit(overlay, (0, 0))

        if self.state == "paused":
            self.dim_screen(surface)
            self.draw_text_center(surface, "PAUSED", self.big_font, PARCHMENT, height // 2 - 15)
            self.draw_text_center(surface, "PRESS P TO RESUME", self.banner_font, GOLD, height // 2 + 44)

        elif self.state == "game over":
            self.dim_screen(surface)
            self.draw_text_center(surface, "THE FORTRESS HAS FALLEN", self.big_font, RED, height // 2 - 35)
            self.draw_text_center(surface, f"WAVE {self.wave}  |  KILLS {self.kills}",
                                  self.banner_font, PARCHMENT, height // 2 + 24)
            self.draw_text_center(surface, "PRESS R TO RESTART  |  ESC FOR MENU",
                                  self.banner_font, GOLD, height // 2 + 68)

        self.apply_shake(surface)

    def dim_screen(self, surface):
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 165))
        surface.blit(overlay, (0, 0))


# ------------------------------------------------------------
# SETUP AND MAIN APPLICATION LOOP
# ------------------------------------------------------------

eye = Eye()
panel = make_panel()

small_font = pygame.font.SysFont("segoeui,arial", 20, bold=True)
item_font = pygame.font.SysFont("segoeui,arial", 32, bold=True)
tiny_font = pygame.font.SysFont("segoeui,arial", 15, bold=True)
logo_small = pygame.font.SysFont("impact,arialblack,arial", 48)
logo_big = pygame.font.SysFont("impact,arialblack,arial", 96)
big_font = pygame.font.SysFont("georgia", 66, bold=True)

logo_1 = spaced_text("OPERATION:", logo_small, cream, 5)
logo_1_shadow = spaced_text("OPERATION:", logo_small, (0, 0, 0), 5)
logo_2 = spaced_text("OVERWATCH", logo_big, cream, 4)
logo_2_shadow = spaced_text("OVERWATCH", logo_big, (0, 0, 0), 4)
tagline = spaced_text("THE PERIMETER MUST HOLD", tiny_font, (150, 160, 170), 4)
esc_hint = spaced_text("[ESC] EXIT", tiny_font, (130, 140, 150), 2)

items = [
    MenuItem("PLAY", 340, item_font),
    MenuItem("HOW TO PLAY", 394, item_font),
    MenuItem("SETTINGS", 448, item_font),
    MenuItem("EXIT", 502, item_font),
]
selected = 0

eye_surface = pygame.Surface((width, height))
cover = pygame.Surface((width, height))
cover.fill((0, 0, 0))

state = "intro"
look_keys = [(-14, -2), (14, 2), (-12, 0), (12, -1), (0, 0)]
look_step = 0.55
look_time = 0.0
zoom_amount = 0.0
zoom_time = 3.0
max_zoom = 25
fade = 0
game = Game()

scare_timer = 6.0
muted = False

running = True
while running:
    dt = min(clock.tick(60) / 1000.0, 0.05)
    choice = None

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            continue

        if event.type == pygame.KEYDOWN and event.key == pygame.K_m and pygame.mixer.get_init():
            muted = not muted

        if state == "game":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                state = "menu"
                continue
            game.handle_event(event)
            continue

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if state in ("how_to_play", "settings"):
                state = "menu"
            else:
                running = False
            continue

        if state == "intro":
            if event.type == pygame.MOUSEBUTTONDOWN:
                state = "look"
                look_time = 0.0
                start_intro_music()
            elif event.type == pygame.KEYDOWN and event.key != pygame.K_ESCAPE:
                state = "look"
                look_time = 0.0
                start_intro_music()

        elif state == "menu":
            if event.type == pygame.MOUSEMOTION:
                for i, item in enumerate(items):
                    if item.rect.collidepoint(event.pos):
                        selected = i
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for item in items:
                    if item.rect.collidepoint(event.pos):
                        choice = item.text
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(items)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(items)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    choice = items[selected].text

        elif state in ("how_to_play", "settings"):
            if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
                state = "menu"

    if choice == "PLAY":
        game.reset()
        state = "game"
        if pygame.mixer.get_init():
            pygame.mixer.music.fadeout(800)
    elif choice == "HOW TO PLAY":
        state = "how_to_play"
    elif choice == "SETTINGS":
        state = "settings"
    elif choice == "EXIT":
        running = False

    t = pygame.time.get_ticks() / 1000.0

    # Keep the drone and howls out of the way while the intro track plays
    music_on = bool(pygame.mixer.get_init()) and pygame.mixer.music.get_busy()
    if "drone" in SOUNDS:
        SOUNDS["drone"].set_volume(0.15 if music_on else 1.0)

    if not music_on and state != "intro" or state == "game":
        scare_timer -= dt
    if scare_timer <= 0:
        if not muted:
            play_sound(random.choice(("howl", "screech")))
        scare_timer = random.uniform(7, 15)

    if state == "intro":
        eye.update(11 * math.sin(t * 0.6) + 4 * math.sin(t * 1.7),
                   3 * math.sin(t * 0.9))
        eye_surface.fill(bg_color)
        eye.draw(eye_surface)
        screen.blit(eye_surface, (0, 0))

        prompt = small_font.render("CLICK ANYWHERE TO ENTER", True, silver)
        prompt.set_alpha(int(140 + 115 * math.sin(t * 3)))
        screen.blit(prompt, prompt.get_rect(center=(width // 2, height - 50)))

    elif state == "look":
        look_time += dt
        index = int(look_time / look_step)
        goal = look_keys[index] if index < len(look_keys) else (0, 0)
        eye.update(goal[0], goal[1], 0.2)
        eye_surface.fill(bg_color)
        eye.draw(eye_surface)
        screen.blit(eye_surface, (0, 0))

        if look_time > look_step * len(look_keys) + 0.5:
            state = "zoom"

    elif state == "zoom":
        eye.update(0, 0, 0.2)
        eye_surface.fill(bg_color)
        eye.draw(eye_surface)

        zoom_amount = min(1, zoom_amount + dt / zoom_time)
        zoom = max_zoom ** zoom_amount
        piece_w = max(1, int(width / zoom))
        piece_h = max(1, int(height / zoom))
        pupil_x = int(eye.iris_x * eye.cell)
        pupil_y = int(eye.iris_y * eye.cell)
        left = max(0, min(width - piece_w, pupil_x - piece_w // 2))
        top = max(0, min(height - piece_h, pupil_y - piece_h // 2))
        piece = eye_surface.subsurface((left, top, piece_w, piece_h))
        screen.blit(pygame.transform.scale(piece, (width, height)), (0, 0))

        if zoom_amount > 0.6:
            cover.set_alpha(int(255 * (zoom_amount - 0.6) / 0.4))
            screen.blit(cover, (0, 0))

        if zoom_amount >= 1:
            state = "menu"
            fade = 255

    elif state == "menu":
        draw_menu_background(t, dt)
        screen.blit(panel, (0, 0))
        screen.blit(logo_1_shadow, (83, 123))
        screen.blit(logo_1, (80, 120))
        screen.blit(logo_2_shadow, (83, 173))
        screen.blit(logo_2, (80, 170))
        screen.blit(tagline, (84, 285))

        for i, item in enumerate(items):
            item.draw(screen, i == selected, dt)

        screen.blit(esc_hint, (width - esc_hint.get_width() - 30, height - 40))

        if fade > 0:
            fade = max(0, fade - 255 * dt)
            cover.set_alpha(int(fade))
            screen.blit(cover, (0, 0))

    elif state == "game":
        game.update(dt)
        game.draw(screen, t, dt)

    elif state == "how_to_play":
        draw_menu_background(t, dt)
        screen.blit(panel, (0, 0))
        screen.blit(logo_1, (80, 100))
        heading = big_font.render("HOW TO PLAY", True, cream)
        screen.blit(heading, (80, 185))
        instructions = [
            "CLICK ELEVATED PERCHES, BRIDGE, OR VALLEY TO DEPLOY ARCHERS - 50 FUNDS",
            "USE THE RAMP WATCHTOWER & ARCH SCAFFOLDS TO COVER BOTH LANES",
            "SELECT AN ARCHER, THEN PRESS U TO UPGRADE",
            "PRESS N TO START THE NEXT WAVE EARLY",
            "EVERY 10 KILLS CHARGES THE CONSTELLATION FOR DIVINE VOLLEY - SPACE",
            "PRESS P TO PAUSE  |  R TO RESTART  |  ESC FOR MENU",
        ]
        for i, line in enumerate(instructions):
            rendered = small_font.render(line, True, silver)
            screen.blit(rendered, (82, 300 + i * 42))
        hint = tiny_font.render("PRESS ANY KEY OR CLICK TO RETURN", True, GOLD)
        screen.blit(hint, (82, 590))

    elif state == "settings":
        draw_menu_background(t, dt)
        screen.blit(panel, (0, 0))
        screen.blit(logo_1, (80, 125))
        heading = big_font.render("SETTINGS", True, cream)
        screen.blit(heading, (80, 210))
        message = small_font.render("DISPLAY: FULLSCREEN   |   FPS: 60", True, silver)
        screen.blit(message, (84, 330))
        hint = tiny_font.render("PRESS ANY KEY OR CLICK TO RETURN", True, GOLD)
        screen.blit(hint, (84, 390))

    if muted:
        pygame.mixer.pause()
        pygame.mixer.music.pause()
    elif pygame.mixer.get_init():
        pygame.mixer.unpause()
        pygame.mixer.music.unpause()

    pygame.display.flip()

pygame.quit()
sys.exit()
