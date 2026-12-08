class Arrow:
    SPEED = 580

    def __init__(self, x, y, target, damage):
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
        pygame.draw.line(surface, (218, 198, 158), tail, tip, 3)
        pygame.draw.circle(surface, WHITE, tip, 2)

