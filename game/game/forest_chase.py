# -*- coding: utf-8 -*-
"""Погоня за Святым Тун Тун Тун Сахуром (конец дня 1).

Игрок — слабый Сергей, за ним две девушки. Лес — фиксированная карта
(без рандома: один и тот же путь всегда), тропа с поворотами, выйти из леса
нельзя. Впереди стоит Святой Тун Тун Тун Сахур — подойди к нему, и начнётся погоня.

Музыки до погони НЕТ: только когда Святой взлетает и пускается прочь, включается
`assets/music/Flow-x-Last-Sahur.mp3` (один раз, без повтора).

Дроп 1 — 7.5 с; дроп 2 (сильнее, изнутри первого) — 22.675 с;
на 37.730 с блум утихает и Святой садится на землю.
Если трек закончился и в течение 5 секунд игрок не поговорит с ним — Святой улетает,
день проигран: экран «Начать заново».
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.config import SPEAKER_ANYA, SPEAKER_FAMSUL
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
TRACK_LEN = 46.472           # длина «Flow x Last Sahur.mp3» (без повтора!)
LOSS_GRACE = 5.0             # секунд тишины после конца трека, чтобы подойти и поговорить

SAINT_ENCOUNTER_DIST = 300.0   # подошёл близко — начинается погоня (+ музыка)
SAINT_TALK_DIST = 200.0        # дистанция начала разговора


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
        self.saint_s = 620.0                 # стоящий впереди Святой
        self.saint_pos = trail_pos(self.saint_s)
        self.saint_land_t = 0.0
        self.song_t = None                   # None — музыка ещё НЕ играет (погоня не началась)
        self.phase = "approach"              # approach → chase → landed → dialogue → power → done | gone → lost
        self.dialogue = DialogueController(app)
        self.dialogue.suppress_achievements = True
        self.power_t = 0.0
        self.gone_t = 0.0
        self.loss_btn_rects = []
        self.saint_sprite = self._load_saint()
        self.tree_surf = app.assets.tree_surf
        self.pine_surf = getattr(app.assets, "tree_pine_surf", None)
        self._glow_cache: dict[int, pygame.Surface] = {}
        self._tree_scaled: dict[tuple[int, int, int, int], pygame.Surface] = {}  # (variant, zoom-independent size)
        self.anya_surf = getattr(app.assets, "anya_battle", None)
        self._scale_cache: dict[tuple[int, int, int], "pygame.Surface"] = {}
        self._famsul_t = 0.0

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
        # Музыки в лесу СНАЧАЛА нет — она появляется только с погоней.
        try:
            self.app.music.stop()
        except Exception:
            pass
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        try:
            self.app.music.stop()
        except Exception:
            pass

    def _bindings(self) -> dict:
        from game.core.input_state import make_default_bindings
        return make_default_bindings()

    def _start_chase(self) -> None:
        """Святой взлетает — начинается погоня: музыка играет ОДИН раз."""
        self.phase = "chase"
        self.song_t = 0.0
        self.app.music.start_sahur_music(restart=True)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self._famsul_t += dt
        if self.song_t is not None and self.phase in ("chase", "landed", "dialogue", "power"):
            self.song_t += dt
        if self.dialogue.active:
            self.dialogue.update(dt, inp)
            if self.phase == "dialogue" and not self.dialogue.active:
                self._start_power()
            return

        if self.phase == "approach":
            self._update_approach(dt, inp)
        elif self.phase == "chase":
            self._update_chase(dt, inp)
        elif self.phase == "landed":
            self._update_landed(dt, inp)
        elif self.phase == "gone":
            self.gone_t += dt
            if self.gone_t > 1.8:
                self.phase = "lost"
        elif self.phase == "lost":
            self._update_lost(dt, inp)
        elif self.phase == "power":
            self.power_t += dt
            if self.power_t > 2.6:
                self._finish()

    def _update_approach(self, dt: float, inp) -> None:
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

        # Святой стоит и ждёт на тропе (чуть парит на месте):
        self.saint_pos = trail_pos(self.saint_s)

        # Камера:
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

        # Подошёл близко — погоня началась:
        if self.pos.distance_to(self.saint_pos) < SAINT_ENCOUNTER_DIST:
            self._start_chase()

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

        # Святой летит по тропе, но на 37.730 с от начала песни садится:
        if self.song_t is not None and self.song_t < LAND_T:
            self.saint_s = min(_TOTAL, self.saint_s + SAINT_SPEED * dt)
            self.saint_pos = trail_pos(self.saint_s)
        else:
            self.saint_pos = trail_pos(self.saint_s)
            self.phase = "landed"
            self.saint_land_t = 0.0
            self.app.sounds.play_synth("ui_click", volume=0.8)

        # Камера:
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

    def _update_landed(self, dt: float, inp) -> None:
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

        # Компаньоны догоняют:
        s_self, _ = closest_s(self.pos)
        for i, cp in enumerate(self.companion_pos):
            target_s = max(0.0, s_self - 150.0 - i * 70.0)
            tp = trail_pos(target_s) + pygame.Vector2((-1 if i == 0 else 1) * 70.0, 60.0)
            cp += (tp - cp) * min(1.0, 6.0 * dt)

        self.saint_pos = trail_pos(self.saint_s)
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

        # Разговор: рядом и E:
        d = self.pos.distance_to(self.saint_pos)
        if d < SAINT_TALK_DIST and inp.scancode_pressed(pygame.KSCAN_E):
            self.phase = "dialogue"
            self.dialogue.start(SAINT_DIALOGUE, on_complete=lambda info: self._start_power())
            return

        # Песня кончилась? 5 секунд тишины — и Святой улетает:
        if self.song_t is not None and self.song_t > TRACK_LEN + LOSS_GRACE:
            self.phase = "gone"
            self.gone_t = 0.0
            self.app.sounds.play_synth("ui_back", volume=0.9)

    def _update_lost(self, dt: float, inp) -> None:
        # Кнопка «Начать заново» / R / Esc:
        from game.ui.widgets import Button, handle_buttons
        if not getattr(self, "_lost_buttons", None):
            def _retry():
                self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))
            self._lost_buttons = [
                Button((440, 452, 400, 56), "Начать заново", _retry, style="primary", font_size=22, button_id="forest_retry"),
                Button((440, 520, 400, 48), "В главное меню", self.app.go_main_menu, font_size=18, button_id="forest_menu"),
            ]
        handle_buttons(self._lost_buttons, self.app)
        if inp.scancode_pressed(pygame.KSCAN_R):
            self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))
        elif inp.esc_pressed():
            self.app.go_main_menu()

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
        """Интенсивность блума по времени трека (0 вне погони)."""
        if self.song_t is None:
            return 0.0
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
        if self.phase == "lost":
            self._draw_lost(surf, th, fm)
            return
        self._draw_hud(surf, th, fm)
        if self.dialogue.active:
            self.dialogue.draw(surf)

    def _draw_ground(self, surf: pygame.Surface) -> None:
        """Тропа: светлая земляная полоса, вокруг — тёмный лес."""
        cam = self.camera
        sw, sh = surf.get_size()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        w = max(6, int(TRAIL_HALF_WIDTH * 2 * z))
        margin = w  # отрезок с толщиной линии может задевать экран дальше своих концов
        for i, (a, b) in enumerate(zip(_PTS, _PTS[1:])):
            ax, ay = cam.world_to_screen_xy(a.x, a.y)
            bx, by = cam.world_to_screen_xy(b.x, b.y)
            if max(ax, bx) < -margin or min(ax, bx) > sw + margin:
                continue
            if max(ay, by) < -margin or min(ay, by) > sh + margin:
                continue
            pygame.draw.line(surf, (104, 84, 58), (ax, ay), (bx, by), w)
            pygame.draw.line(surf, (126, 104, 72), (ax, ay), (bx, by), max(3, int(w * 0.72)))

    def _draw_trees(self, surf: pygame.Surface) -> None:
        cam = self.camera
        sw, sh = surf.get_size()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        # Размер дерева в пикселях — одинаковый при фиксированном zoom камеры: кэшируем масштаб!
        for pos, variant in _TREES:
            surf_ = self.pine_surf if (variant == 1 and self.pine_surf is not None) else self.tree_surf
            if surf_ is None:
                continue
            w = max(1, int(surf_.get_width() * z))
            h = max(1, int(surf_.get_height() * z))
            sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
            # sy — «ноги» дерева; низ картинки на sy, верх на sy - h:
            if sx + w // 2 < -20 or sx - w // 2 > sw + 20:
                continue
            if sy < -20 or sy - h > sh + 20:
                continue
            key = (variant, w, h)
            img = self._tree_scaled.get(key)
            if img is None:
                img = pygame.transform.smoothscale(surf_, (w, h))
                if len(self._tree_scaled) < 32:
                    self._tree_scaled[key] = img
            surf.blit(img, (sx - w // 2, sy - h))

    def _scaled(self, src: "pygame.Surface", w: int, h: int) -> "pygame.Surface":
        key = (id(src), w, h)
        cached = self._scale_cache.get(key)
        if cached is not None:
            return cached
        img = pygame.transform.smoothscale(src, (w, h))
        if len(self._scale_cache) > 24:
            self._scale_cache.clear()
        self._scale_cache[key] = img
        return img

    def _draw_companion(self, surf: pygame.Surface, cp: pygame.Vector2, idx: int, z: float) -> None:
        """Аня и Фам Суль (настоящие спрайты компаньонов, не димас!)."""
        cx, cy = self.camera.world_to_screen_xy(cp.x, cp.y)
        if idx == 0 and self.anya_surf is not None:
            iw, ih = max(1, int(self.anya_surf.get_width() * z)), max(1, int(self.anya_surf.get_height() * z))
            surf.blit(self._scaled(self.anya_surf, iw, ih), (cx - iw // 2, cy - ih))
            return
        im = self.app.assets.famsul_sprite_frame(self._famsul_t + idx)
        iw, ih = max(1, int(im.get_width() * z)), max(1, int(im.get_height() * z))
        surf.blit(self._scaled(im, iw, ih), (cx - iw // 2, cy - ih))

    def _draw_actors(self, surf: pygame.Surface) -> None:
        cam = self.camera
        bloom = self.bloom()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0

        # Компаньоны:
        for i, cp in enumerate(self.companion_pos):
            self._draw_companion(surf, cp, i, z)

        # Игрок (слабый Сергей):
        px, py = cam.world_to_screen_xy(self.pos.x, self.pos.y)
        sprite = self.sergey_sprites.sprite(self.dir, self.moving, self.time)
        surf.blit(sprite, (px - sprite.get_width() // 2, py - sprite.get_height()))

        # Святой:
        if self.saint_sprite is not None:
            sx, sy = cam.world_to_screen_xy(self.saint_pos.x, self.saint_pos.y)
            bob = math.sin(self.time * 1.6) * 14.0
            if self.phase in ("landed", "dialogue", "power", "gone", "lost"):
                bob = 0.0
            gone_frac = 0.0
            if self.phase in ("gone", "lost"):
                gone_frac = min(1.0, self.gone_t / 1.8)
                sy = int(sy - gone_frac * 620.0)          # улетает вверх
                bloom = max(0.0, bloom * (1.0 - gone_frac))
            w = max(1, int(self.saint_sprite.get_width() * z * (1.0 - 0.55 * gone_frac)))
            h = max(1, int(self.saint_sprite.get_height() * z * (1.0 - 0.55 * gone_frac)))
            img = pygame.transform.smoothscale(self.saint_sprite, (w, h))
            if gone_frac > 0.0:
                img.set_alpha(int(255 * (1.0 - gone_frac)))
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
        for i, cp in enumerate(self.companion_pos):
            sx, sy = self.camera.world_to_screen_xy(cp.x, cp.y)
            r = int((40 + 90 * t) * (float(getattr(self.camera, "zoom", 1.0)) or 1.0))
            glow = self._glow(max(4, r), alpha)
            surf.blit(glow, (sx - glow.get_width() // 2, sy - r), special_flags=pygame.BLEND_RGBA_ADD)
        # Лучи вверх:
        for k in range(10):
            ang = (k / 10.0) * math.tau + self.time * 0.8
            ex = px + int(math.cos(ang) * 150 * t)
            ey = py - 40 + int(math.sin(ang) * 90 * t)
            pygame.draw.line(surf, (255, 250, 200, min(200, alpha)), (px, py - 40), (ex, ey), 3)

    def _song_left(self) -> float:
        if self.song_t is None:
            return TRACK_LEN
        return max(0.0, TRACK_LEN - self.song_t)

    def _draw_hud(self, surf: pygame.Surface, th: dict, fm) -> None:
        sw = surf.get_width()
        # Подсказка по фазе:
        if self.phase == "approach":
            panel = pygame.Rect(24, 20, 460, 54)
            draw_round_panel(surf, panel, fill=th["panel"], border=(255, 232, 96), radius=12, width=2, shadow=True)
            draw_text(surf, fm.current(15, bold=True), "Святой впереди — иди к нему!", (40, 30), (255, 232, 96))
            draw_text(surf, fm.current(12), "WASD — движение.", (40, 50), th["muted"])
        elif self.phase == "chase":
            panel = pygame.Rect(24, 20, 460, 54)
            draw_round_panel(surf, panel, fill=th["panel"], border=(255, 232, 96), radius=12, width=2, shadow=True)
            draw_text(surf, fm.current(15, bold=True), "Иди за Святым Тун Тун Тун Сахуром!", (40, 30), (255, 232, 96))
            draw_text(surf, fm.current(12), "WASD — движение. Не отставай!", (40, 50), th["muted"])
            # Полоса трека (не зацикливаем — время погони тикает):
            rem = self._song_left()
            bw, bh = 300, 7
            bx, by = 40, 74
            pygame.draw.rect(surf, (40, 46, 70), (bx, by, bw, bh), border_radius=3)
            if TRACK_LEN > 0:
                pygame.draw.rect(surf, (120, 224, 255), (bx, by, int(bw * rem / TRACK_LEN), bh), border_radius=3)
        elif self.phase == "landed":
            draw_text(surf, fm.current(24, bold=True), "Святой сел на землю!", (sw // 2, 34),
                      (255, 240, 160), anchor="midtop", shadow=True)
            d = self.pos.distance_to(self.saint_pos)
            if d < SAINT_TALK_DIST:
                draw_text(surf, fm.current(19, bold=True), "E — поговорить", (sw // 2, 66),
                          (170, 255, 190), anchor="midtop", shadow=True)
            else:
                draw_text(surf, fm.current(16), "Подойди ближе", (sw // 2, 68),
                          (232, 238, 252), anchor="midtop", shadow=True)
            # После конца песни — мигающий отсчёт до улёта:
            if self.song_t is not None and self.song_t > TRACK_LEN:
                left = max(0.0, TRACK_LEN + LOSS_GRACE - self.song_t)
                blink = int(self.time * 3) % 2 == 0
                col = (255, 120, 120) if blink else (255, 190, 190)
                draw_text(surf, fm.current(26, bold=True), f"Святой улетит через {left:.0f}…", (sw // 2, 100),
                          col, anchor="midtop", shadow=True)
        elif self.phase == "power":
            draw_text(surf, fm.current(28, bold=True), "СИЛА!", (sw // 2, 60),
                      (255, 250, 190), anchor="midtop", shadow=True)

    def _draw_lost(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Проигрыш: Святой улетел — день проигран."""
        sw, sh = surf.get_size()
        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((24, 10, 12, 165))
        surf.blit(veil, (0, 0))
        draw_text(surf, fm.current(34, bold=True), "Святой улетел…", (sw // 2, 292), (255, 210, 210), anchor="center", shadow=True)
        draw_text(surf, fm.current(16), "Ты не успел поговорить с ним вовремя.", (sw // 2, 330), (236, 220, 226), anchor="center", shadow=True)
        from game.ui.widgets import draw_buttons
        draw_buttons(surf, getattr(self, "_lost_buttons", []) or [], self.app)

