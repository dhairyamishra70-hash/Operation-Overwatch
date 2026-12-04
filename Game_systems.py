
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
        self.game_surface = pygame.Surface((width, height))
        self.reset()

    def reset(self):
        self.state = "playing"
        self.base = Base()
        self.shake = 0.0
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
        if self.wave_active or self.state != "playing":
            return
        self.wave += 1
        self.wave_active = True
        count = 4 + 2 * self.wave
        kinds = ["Shadows"]
        weights = [15]

        if self.wave >= 2:
            kinds.append("Konni")
            weights.append(4)
        if self.wave >= 3:
            kinds.append("Kortac")
            weights.append(2 + self.wave // 3)

        self.spawn_queue = random.choices(kinds, weights=weights, k=count)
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
                self.enemies.append(Enemy(kind, self.wave, self.map, self.enemy_sprites[kind]))
                self.spawn_timer = max(0.38, 1.25 - 0.045 * self.wave)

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
                play_sound(explosion_sound)
                self.funds += enemy.reward
                self.kills += 1
                self.killstreak += 1
            else:
                survivors.append(enemy)
        self.enemies = survivors

    def use_volley(self):
        if self.killstreak < KILLSTREAK_NEEDED:
            self.say(f"VOLLEY NOT READY  {self.killstreak}/{KILLSTREAK_NEEDED}")
            return

        for enemy in self.enemies:
            enemy.health -= VOLLEY_DAMAGE

        self.collect_dead_enemies()
        self.killstreak = 0
        self.flash = 0.45
        self.shake = 25.0
        self.say("DIVINE VOLLEY RELEASED")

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
            if self.state == "playing":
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

        if self.state != "playing":
            return

        self.update_waves(dt)

        survivors = []
        for enemy in self.enemies:
            enemy.update(dt, self.base, self.map)
            if enemy.reached_base(self.base):
                self.shake = 15.0
                self.base.take_damage(enemy.damage)
                self.killstreak = 0
                self.say(f"FORTRESS HIT  -{enemy.damage} HP")
            else:
                survivors.append(enemy)
        self.enemies = survivors

        for archer in self.archers:
            archer.update(dt, self.enemies, self.arrows)

        for arrow in self.arrows:
            arrow.update(dt)
        self.arrows = [arrow for arrow in self.arrows if arrow.alive]

        self.collect_dead_enemies()

        if self.base.is_destroyed():
            self.state = "game over"
            self.say("THE FORTRESS HAS FALLEN")

    def draw_text_center(self, surface, text, font, color, y):
        shadow = font.render(text, True, (8, 8, 12))
        rendered = font.render(text, True, color)
        rect = rendered.get_rect(center=(width // 2, y))
        surface.blit(shadow, (rect.x + 2, rect.y + 2))
        surface.blit(rendered, rect)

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
            info = (f"ARCHER LV.{a.level}{tag}   DAMAGE {a.damage}   RANGE {a.range}   "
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
        offset_x = 0
        offset_y = 0

        if self.shake > 0:
            shake_int = int(self.shake)
            if shake_int > 0:
                offset_x = random.randint(-shake_int, shake_int)
                offset_y = random.randint(-shake_int, shake_int)
            self.shake *= 0.85
            if self.shake < 0.5:
                self.shake = 0.0

        game_surface = self.game_surface
        self.map.draw_backdrop(game_surface, t, dt, self.killstreak, KILLSTREAK_NEEDED, hp_ratio, self.wave_active)

        if self.state == "playing":
            self.map.draw_perch_hints(game_surface, pygame.mouse.get_pos(), t, self.funds >= ARCHER_COST)

        self.base.draw_health_bar(game_surface)
        for archer in self.archers:
            archer.draw(game_surface, self.footer_font, archer is self.selected)
        for enemy in self.enemies:
            enemy.draw(game_surface)
        for arrow in self.arrows:
            arrow.draw(game_surface)

        self.map.draw_foreground(game_surface, t, dt, self.wave_active, self.flash)

        surface.fill(bg_color)
        surface.blit(game_surface, (offset_x, offset_y))
        surface.blit(self.map.hud_frame, (0, 0))
        self.draw_hud(surface)

        if self.flash > 0:
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            alpha = min(255, int(80 * self.flash / 0.24))
            overlay.fill((255, 230, 165, alpha))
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

    def dim_screen(self, surface):
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 165))
        surface.blit(overlay, (0, 0))

