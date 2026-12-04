import pygame
import math
import os
import sys


class Enemy:
    def __init__(self, kind, wave, game_map, sprite_frames):
        stats = ENEMY_TYPES[kind]
        scale_factor = 1 + 0.20 * (wave - 1)
        self.kind = kind
        self.frames = sprite_frames
        self.lane = game_map.pick_lane(wave)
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

    def update(self, dt, base, game_map):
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
        surface.blit(frame, rect)

        if self.health < self.max_health:
            bw = self.radius * 2 + 8
            bar = pygame.Rect(int(self.x) - bw // 2, rect.top - 8, bw, 5)
            pygame.draw.rect(surface, (20, 18, 22), bar)
            fill = bar.copy()
            fill.width = max(0, int(bw * self.health / self.max_health))
            pygame.draw.rect(surface, GREEN if self.health > self.max_health * 0.4 else RED, fill)
            pygame.draw.rect(surface, HUD_BRONZE, bar, 1)


