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
        self.smoke_puff_img = make_soft_puff(58, (28, 30, 38), max_alpha=46)
        self.mist_puff_img = make_soft_puff(150, (38, 58, 96), max_alpha=32)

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
            r = int(7 + 19 * a)
            g = int(12 + 28 * a)
            b = int(26 + 48 * a)
            pygame.draw.line(surf, (r, g, b), (0, y), (width, y))

        # Subtle warm siege horizon glow on the far left
        left_glow = make_radial_glow(420, (75, 28, 10), power=2.2)
        surf.blit(left_glow, (-120, 140), special_flags=pygame.BLEND_RGB_ADD)

        # Smooth atmospheric full moon at (1314, 204)
        mx, my, rad = 1314, 204, 88
        moon_halo = make_radial_glow(220, (82, 114, 165), power=2.3)
        surf.blit(moon_halo, (mx - 220, my - 220), special_flags=pygame.BLEND_RGB_ADD)

        # Render moon craters on a mini surface then smoothscale for painterly soft shading
        m_small = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(m_small, (220, 232, 248), (32, 32), 30)
        pygame.draw.circle(m_small, (244, 249, 255), (34, 30), 27)
        for dx, dy, cr, col in (
            (-9, -8, 10, (172, 190, 218)), (-12, 4, 8, (158, 178, 210)),
            (-4, -14, 7, (184, 200, 224)), (8, -6, 9, (178, 196, 222)),
            (12, 6, 7, (164, 184, 214)), (-2, 10, 6, (190, 204, 226)),
            (-14, -2, 5, (148, 168, 200)), (4, 14, 5, (172, 190, 216)),
        ):
            pygame.draw.circle(m_small, (*col, 190), (32 + dx, 32 + dy), cr)
        moon_hi = pygame.transform.smoothscale(m_small, (rad * 2, rad * 2))
        surf.blit(moon_hi, (mx - rad, my - rad))

        # Soft blurred night clouds (painted look via 6x smoothscale)
        cl = pygame.Surface((320, 180), pygame.SRCALPHA)
        banks = [
            (42, 44, 42, 12), (82, 38, 36, 10), (118, 43, 28, 8),
            (158, 58, 34, 7), (198, 46, 30, 7), (246, 44, 40, 10),
            (282, 39, 36, 9), (304, 48, 38, 10),
        ]
        for cx, cy, rx, ry in banks:
            pygame.draw.ellipse(cl, (12, 18, 34, 160), (cx - rx, cy - ry, rx * 2, ry * 2))
            pygame.draw.ellipse(cl, (26, 38, 66, 125), (cx - rx + 4, cy - ry + 1, rx * 2 - 8, ry + 3))
            if cx > 175:
                pygame.draw.arc(cl, (124, 152, 196, 130),
                                (cx - rx + 4, cy - ry, rx * 2 - 8, ry * 2 - 2), 0.25, 2.85, 2)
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
        """Crisp native 1920x1080 medieval bronze-and-gold gothic HUD border."""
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
                int(98 + 90 * ratio),
                int(142 + 76 * ratio),
                int(224 + 24 * ratio),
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
        """Only shows a clean subtle range preview when hovering an empty perch."""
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
