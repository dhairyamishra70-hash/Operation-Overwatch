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

