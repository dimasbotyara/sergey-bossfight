# -*- coding: utf-8 -*-
"""Погоня за Святым Тун Тун Тун Сахуром (конец дня 1).

Игрок — слабый Сергей, за ним две девушки. Лес — фиксированная карта
(без рандома: один и тот же путь всегда), тропа с поворотами, выйти из леса
нельзя. Впереди летает Святой Тун Тун Тун Сахур — за ним надо идти.

Музыка: `assets/music/Flow-x-Last-Sahur.mp3`.
  дроп 1 — 7.5 с, дроп 2 (сильнее, изнутри первого) — 22.675 с,
  на 37.730 с блум утихает и Святой садится на землю.
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.data.story_day1 import SAINT_DIALOGUE
from game.game.dialogue_system import DialogueController
from game.game.story_sprites import WeakSergeySprites
from game.scenes.common import BaseScene
from game.ui.widgets import current_theme

# ---------------------------------------------------------------------------
# Тропа (одна и та же всегда — никаких сидов)
# ---------------------------------------------------------------------------
TRAIL: tuple[tuple[float, float], ...] = (
    (0.0, 0.0), (0.0, -520.0), (240.0, -880.0), (620.0, -1020.0), (900.0, -820.0),
    (1080.0, -1120.0), (980.0, -1560.0), (640.0, -1760.0), (260.0, -1700.0),
    (-60.0, -1900.0), (-120.0, -2300.0), (160.0, -2560.0), (560.0, -2620.0),
    (880.0, -2420.0), (1120.0, -2660.0), (1180.0, -3080.0), (900.0, -3360.0),
    (520.0, -3380.0), (220.0, -3600.0), (-120.0, -3820.0), (-520.0, -3760.0),
    (-820.0, -3480.0), (-900.0, -3060.0), (-700.0, -2700.0), (-980.0, -2380.0),
    (-1360.0, -2300.0), (-1620.0, -2600.0), (-1560.0, -3040.0), (-1200.0, -3300.0),
    (-1400.0, -3700.0), (-1300.0, -4160.0), (-960.0, -4400.0), (-520.0, -4380.0),
    (-220.0, -4620.0), (-260.0, -5060.0), (60.0, -5320.0), (460.0, -5300.0),
    (760.0, -5540.0), (740.0, -5980.0), (420.0, -6240.0), (0.0, -6260.0),
)

TRAIL_HALF_WIDTH = 210.0
TREE_RADIUS = 26.0
PLAYER_SPEED = 330.0
SAINT_SPEED = 268.0          # чуть медленнее игрока: отстать можно только стоя/в сторону

# Моменты трека (секунды):
DROP1_T = 7.5
DROP2_T = 22.675
LAND_T = 37.730


def _build_trail() -> tuple[list[pygame.Vector2], list[float], float]:
    pts = [pygame.Vector2(x, y) for x, y in TRAIL]
    segs = []
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        L = (b - a).length()
        segs.append(total)
        total += L
    segs.append(total)
    return pts, segs, total


_PTS, _SEGS, _TOTAL = _build_trail()


def trail_pos(s: float) -> pygame.Vector2:
    """Точка тропы по пройденной дуге s."""
    s = max(0.0, min(_TOTAL, s))
    for i, (a, b) in enumerate(zip(_PTS, _PTS[1:])):
        if s <= _SEGS[i + 1]:
            L = (b - a).length()
            t = 0.0 if L < 1e-6 else (s - _SEGS[i]) / L
            return a + (b - a) * t
    return _PTS[-1]


def trail_dir(s: float) -> pygame.Vector2:
    a = trail_pos(max(0.0, s - 8.0))
    b = trail_pos(min(_TOTAL, s + 8.0))
    d = b - a
    return d.normalize() if d.length_squared() > 1e-6 else pygame.Vector2(0, -1)


def closest_s(pos: pygame.Vector2) -> tuple[float, float]:
    """Ближайшая точка тропы: возвращает (дуга s, расстояние в метрах)."""
    best_s, best_d = 0.0, float("inf")
    for i, (a, b) in enumerate(zip(_PTS, _PTS[1:])):
        ab = b - a
        L2 = ab.length_squared()
        if L2 < 1e-6:
            continue
        t = max(0.0, min(1.0, (pos - a).dot(ab) / L2))
        p = a + ab * t
        d = (pos - p).length()
        if d < best_d:
            best_d = d
            best_s = _SEGS[i] + (b - a).length() * t
    return best_s, best_d


def clamp_to_trail(pos: pygame.Vector2) -> pygame.Vector2:
    s, d = closest_s(pos)
    if d <= TRAIL_HALF_WIDTH:
        return pos
    p = trail_pos(s)
    off = pos - p
    return p + off.normalize() * TRAIL_HALF_WIDTH


def _build_trees() -> list[tuple[pygame.Vector2, int]]:
    """Деревья по обеим сторонам тропы (детерминированно)."""
    trees: list[tuple[pygame.Vector2, int]] = []
    for side in (-1.0, 1.0):
        s = 0.0
        while s < _TOTAL:
            p = trail_pos(s)
            d = trail_dir(s)
            n = pygame.Vector2(-d.y, d.x) * side
            jitter = (s * 0.37) % 1.0
            off = TRAIL_HALF_WIDTH + TREE_RADIUS + 6.0 + jitter * 26.0
            trees.append((p + n * off, int(s) % 3))
            s += 74.0
    return trees


_TREES = _build_trees()


class ForestChaseScene(BaseScene):
    name = "forest_chase"
    opaque_bg = True

    def __init__(self, app, on_done=None) -> None:
        super().__init__(app, title="", on_back=app.go_main_menu)
        self.esc_to_back = False
        self.on_done = on_done
        self.sergey_sprites = WeakSergeySprites()
        self.camera = Camera(view_radius=520.0)
        self.pos = pygame.Vector2(0.0, 120.0)
        self.dir = "up"
        self.moving = False
        self.companion_pos = [self.pos + pygame.Vector2(-80, 90), self.pos + pygame.Vector2(80, 90)]
        self.saint_s = 620.0                 # впереди по тропе
        self.saint_pos = trail_pos(self.saint_s)
        self.saint_land_t = 0.0
        self.song_t = 0.0
        self.phase = "chase"                 # chase → landed → dialogue → power → done
        self.dialogue = DialogueController(app)
        self.power_t = 0.0
        self.saint_sprite = self._load_saint()
        self.tree_surf = app.assets.tree_surf
        self.pine_surf = getattr(app.assets, "tree_pine_surf", None)
        self._glow_cache: dict[int, pygame.Surface] = {}

    def _load_saint(self) -> pygame.Surface | None:
        from game.core.config import asset
        p = asset("SAINT-TRIPPLE-T", "SAINT-TRIPPLE-T.png")
        if not p.exists():
            return None
        try:
            s = pygame.image.load(str(p)).convert_alpha()
        except Exception:
            return None
        h = 190
        w = max(1, int(s.get_width() * h / s.get_height()))
        return pygame.transform.smoothscale(s, (w, h))

    # ------------------------------------------------------------------ цикл
    def enter(self) -> None:
        self.app.music.start_sahur_music(restart=True)
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        try:
            self.app.music.stop()
        except Exception:
            pass

    def _bindings(self) -> dict:
        from game.core.input_state import make_default_bindings
        return make_default_bindings()

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.song_t += dt
        if self.dialogue.active:
            self.dialogue.update(dt, inp)
            if self.phase == "dialogue" and not self.dialogue.active:
                self._start_power()
            return

        if self.phase == "chase":
            self._update_chase(dt, inp)
        elif self.phase == "landed":
            self.saint_land_t += dt
            if self.saint_land_t > 1.4:
                self.phase = "dialogue"
                self.dialogue.start(SAINT_DIALOGUE, on_complete=lambda info: self._start_power())
        elif self.phase == "power":
            self.power_t += dt
            if self.power_t > 2.6:
                self._finish()

    def _update_chase(self, dt: float, inp) -> None:
        b = self._bindings()
        mv = inp.movement_vector(b)
        self.moving = mv.length_squared() > 0.01
        if self.moving:
            self.pos += mv.normalize() * PLAYER_SPEED * dt
            if abs(mv.x) > abs(mv.y) * 1.15:
                self.dir = "right" if mv.x > 0 else "left"
            else:
                self.dir = "down" if mv.y > 0 else "up"
        self.pos = clamp_to_trail(self.pos)

        # Компаньоны идут следом (по тропе, чуть позади):
        s_self, _ = closest_s(self.pos)
        for i, cp in enumerate(self.companion_pos):
            target_s = max(0.0, s_self - 150.0 - i * 70.0)
            tp = trail_pos(target_s) + pygame.Vector2((-1 if i == 0 else 1) * 70.0, 60.0)
            cp += (tp - cp) * min(1.0, 6.0 * dt)

        # Святой летит по тропе, но на 37.730 с садится:
        if self.song_t < LAND_T:
            self.saint_s = min(_TOTAL, self.saint_s + SAINT_SPEED * dt)
            self.saint_pos = trail_pos(self.saint_s)
        else:
            self.saint_pos = trail_pos(self.saint_s)
            self.phase = "landed"
            self.saint_land_t = 0.0
            self.app.sounds.play_synth("ui_click", volume=0.8)

        # Камера:
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

    def _start_power(self) -> None:
        self.phase = "power"
        self.power_t = 0.0
        self.app.sounds.play_synth("ui_toggle", volume=1.0)

    def _finish(self) -> None:
        cb = self.on_done
        self.on_done = None
        if cb is not None:
            cb()
        else:
            self.app.go_main_menu()

    # ------------------------------------------------------------------ эффекты
    def bloom(self) -> float:
        """Интенсивность блума по времени трека."""
        t = self.song_t
        if t < DROP1_T:
            return 0.0
        if t < DROP2_T:
            return min(1.0, (t - DROP1_T) / 1.2)
        if t < LAND_T:
            return 1.0 + min(0.7, (t - DROP2_T) / 2.0)
        if t < LAND_T + 2.4:
            return max(0.0, 1.7 * (1.0 - (t - LAND_T) / 2.4))
        return 0.0

    def _glow(self, size: int, alpha: int) -> pygame.Surface:
        key = (size, alpha)
        g = self._glow_cache.get(key)
        if g is None:
            g = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            for i in range(size, 0, -2):
                a = int(alpha * (i / float(size)) ** 2)
                pygame.draw.circle(g, (255, 246, 190, a), (size, size), i)
            self._glow_cache[key] = g
        return g

    # ------------------------------------------------------------------ отрисовка
    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        cam.setup_surface(surf)
        surf.fill((30, 52, 34))
        self._draw_ground(surf)
        self._draw_trees(surf)
        self._draw_actors(surf)
        self._draw_hud(surf, th, fm)
        if self.dialogue.active:
            self.dialogue.draw(surf)

    def _draw_ground(self, surf: pygame.Surface) -> None:
        """Тропа: светлая земляная полоса, вокруг — тёмный лес."""
        cam = self.camera
        sw, sh = surf.get_size()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        w = max(6, int(TRAIL_HALF_WIDTH * 2 * z))
        for i, (a, b) in enumerate(zip(_PTS, _PTS[1:])):
            ax, ay = cam.world_to_screen_xy(a.x, a.y)
            bx, by = cam.world_to_screen_xy(b.x, b.y)
            if max(ax, bx) < -w or min(ax, bx) > sw + w:
                continue
            if max(ay, by) < -w or min(ay, by) > sh + w:
                continue
            pygame.draw.line(surf, (104, 84, 58), (ax, ay), (bx, by), w)
            pygame.draw.line(surf, (126, 104, 72), (ax, ay), (bx, by), max(3, int(w * 0.72)))

    def _draw_trees(self, surf: pygame.Surface) -> None:
        cam = self.camera
        sw, sh = surf.get_size()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        for pos, variant in _TREES:
            sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
            if sx < -140 or sx > sw + 140 or sy < -200 or sy > sh + 60:
                continue
            surf_ = self.pine_surf if (variant == 1 and self.pine_surf is not None) else self.tree_surf
            if surf_ is None:
                continue
            w = max(1, int(surf_.get_width() * z))
            h = max(1, int(surf_.get_height() * z))
            img = pygame.transform.smoothscale(surf_, (w, h))
            surf.blit(img, (sx - w // 2, sy - h))

    def _draw_actors(self, surf: pygame.Surface) -> None:
        cam = self.camera
        bloom = self.bloom()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0

        # Компаньоны:
        for i, cp in enumerate(self.companion_pos):
            cx, cy = cam.world_to_screen_xy(cp.x, cp.y)
            sprite = self.app.assets.bob_sprite("down", True, self.time + i)
            surf.blit(sprite, (cx - sprite.get_width() // 2, cy - sprite.get_height()))

        # Игрок (слабый Сергей):
        px, py = cam.world_to_screen_xy(self.pos.x, self.pos.y)
        sprite = self.sergey_sprites.sprite(self.dir, self.moving, self.time)
        surf.blit(sprite, (px - sprite.get_width() // 2, py - sprite.get_height()))

        # Святой:
        if self.saint_sprite is not None:
            sx, sy = cam.world_to_screen_xy(self.saint_pos.x, self.saint_pos.y)
            bob = math.sin(self.time * 1.6) * 14.0
            if self.phase in ("landed", "dialogue", "power"):
                bob = 0.0
            w = max(1, int(self.saint_sprite.get_width() * z))
            h = max(1, int(self.saint_sprite.get_height() * z))
            img = pygame.transform.smoothscale(self.saint_sprite, (w, h))
            if bloom > 0.01:
                glow = self._glow(int(120 * z), int(min(200, 90 * bloom)))
                surf.blit(glow, (sx - glow.get_width() // 2, sy - h // 2 + int(bob) - glow.get_height() // 2),
                          special_flags=pygame.BLEND_RGBA_ADD)
                # Яркость: раздутая копия поверх
                big = pygame.transform.smoothscale(img, (int(w * 1.12), int(h * 1.12)))
                big.set_alpha(int(min(160, 90 * bloom)))
                surf.blit(big, (sx - big.get_width() // 2, sy - h + int(bob)), special_flags=pygame.BLEND_RGBA_ADD)
            surf.blit(img, (sx - w // 2, sy - h + int(bob)))

        # Эффект наделения силой:
        if self.phase == "power":
            self._draw_power(surf, px, py)

    def _draw_power(self, surf: pygame.Surface, px: int, py: int) -> None:
        t = min(1.0, self.power_t / 2.6)
        alpha = int(200 * (1.0 - abs(t - 0.5) * 1.4))
        alpha = max(0, min(220, alpha))
        for i, (cx, cy) in enumerate(((px, py), (self.companion_pos[0], None), (self.companion_pos[1], None))):
            if cy is None:
                continue
            sx, sy = self.camera.world_to_screen_xy(cx.x, cx.y)
            r = int((40 + 90 * t) * (float(getattr(self.camera, "zoom", 1.0)) or 1.0))
            glow = self._glow(max(4, r), alpha)
            surf.blit(glow, (sx - glow.get_width() // 2, sy - r), special_flags=pygame.BLEND_RGBA_ADD)
        # Лучи вверх:
        for k in range(10):
            ang = (k / 10.0) * math.tau + self.time * 0.8
            ex = px + int(math.cos(ang) * 150 * t)
            ey = py - 40 + int(math.sin(ang) * 90 * t)
            pygame.draw.line(surf, (255, 250, 200, min(200, alpha)), (px, py - 40), (ex, ey), 3)

    def _draw_hud(self, surf: pygame.Surface, th: dict, fm) -> None:
        # Подсказка про погоню:
        if self.phase == "chase":
            panel = pygame.Rect(24, 20, 430, 54)
            draw_round_panel(surf, panel, fill=th["panel"], border=(255, 232, 96), radius=12, width=2, shadow=True)
            draw_text(surf, fm.current(15, bold=True), "Иди за Святым Тун Тун Тун Сахуром!", (40, 30), (255, 232, 96))
            draw_text(surf, fm.current(12), "WASD — движение. Не отставай!", (40, 50), th["muted"])
        elif self.phase == "landed":
            draw_text(surf, fm.current(26, bold=True), "Святой Тройной Т сел на землю!", (surf.get_width() // 2, 40),
                      (255, 240, 160), anchor="midtop", shadow=True)
        elif self.phase == "power":
            draw_text(surf, fm.current(28, bold=True), "СИЛА!", (surf.get_width() // 2, 60),
                      (255, 250, 190), anchor="midtop", shadow=True)
