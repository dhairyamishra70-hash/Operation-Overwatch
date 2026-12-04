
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
            arrows.append(Arrow(muzzle_x, self.y - 4, target, self.damage))
            play_sound(arrow_sound)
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

