# -*- coding: utf-8 -*-
"""Сюжетный режим «Дача димаса ботяры»: выбор дня.

Три дня, проходятся строго по очереди — сразу на третий не попасть.
Выбранная сложность на сюжет НЕ влияет (в сюжете своя балансировка).
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.game.arena import (ArenaWorld, MeadowLayer, build_plot_decor, build_plot_meadow,
                             draw_grass_everywhere)
from game.game.day1 import PLOT_BOTTOM, PLOT_LEFT, PLOT_RIGHT, PLOT_TOP
from game.game.house import (basin_rect, basement_rect, bed_rects, draw_beds, draw_house,
                             draw_path, house_world_rect, shed_rect)
from game.scenes.common import BaseScene, draw_bg
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

# Фон экрана выбора дня — «открытка» с дачей: та же бесшовная трава и тот же луг,
# что в бою и в первый день сюжета, плюс дом, грядки и кусты.
# Раньше здесь рисовалась запечённая земля АРЕНЫ (сетка тайлов + обрезанный кусок
# дорожки внизу) — на таком зуме это читалось как чужая старая картинка.
STORY_BG_CENTER = (0.0, 1805.0)       # дом по центру верхней полосы, между шапкой и карточками
STORY_BG_VIEW_RADIUS = 640.0
STORY_BG_VEIL_ALPHA = 120             # затемнение, чтобы панели читались поверх
# Дорожка от арены к дому: сверху растворяется в траве и сужается — «уходит» к арене
# за верхний край кадра, а не обрывается ровной доской.
STORY_PATH_FADE_TOP = 70.0
STORY_PATH_TAPER = 0.45
STORY_VIGNETTE_ALPHA = 96             # мягкая виньетка по краям «открытки»
_VIGNETTE_CACHE: dict[tuple[int, int], pygame.Surface] = {}


def _build_vignette(size: tuple[int, int]) -> pygame.Surface:
    """Лёгкая виньетка: рисуется на маленьком буфере и растягивается — копейки по времени.

    Собирается один раз вместе с фоном и живёт в нём же (в кадре — только blit фона).
    """
    cached = _VIGNETTE_CACHE.get(size)
    if cached is not None:
        return cached
    sw, sh = max(1, int(size[0])), max(1, int(size[1]))
    bw, bh = 96, 54
    small = pygame.Surface((bw, bh), pygame.SRCALPHA)
    cx, cy = (bw - 1) / 2.0, (bh - 1) / 2.0
    max_d = max(1e-6, math.hypot(cx, cy))
    for y in range(bh):
        for x in range(bw):
            d = math.hypot(x - cx, y - cy) / max_d
            k = max(0.0, min(1.0, (d - 0.52) / 0.48))
            a = int(round(STORY_VIGNETTE_ALPHA * (k ** 1.7)))
            if a > 0:
                small.set_at((x, y), (6, 8, 16, a))
    vig = pygame.transform.smoothscale(small, (sw, sh))
    if len(_VIGNETTE_CACHE) > 4:
        _VIGNETTE_CACHE.clear()
    _VIGNETTE_CACHE[size] = vig
    return vig


STORY_DAYS: tuple[dict, ...] = (
    {
        "day": 1,
        "title": "День 1 · Участок",
        "sub": "Поливка, грядки и визит Сергея с двумя девушками.",
        "color": (255, 232, 118),
    },
    {
        "day": 2,
        "title": "День 2 · Питбайк и гонка",
        "sub": "Полив грядок, урожай в ящики, гонка на питбайке по участку. Сергей уже в сильной форме.",
        "color": (160, 220, 255),
    },
    {
        "day": 3,
        "title": "День 3 · Подвал больницы",
        "sub": "После смерти в Дне 2 димас очнулся в своём подвале, который вырос "
               "в целый комплекс. Все жители замерли. Остаётся дойти до выхода.",
        "color": (255, 150, 170),
    },
)


class StoryDaySelectScene(BaseScene):
    """Экран выбора дня сюжета."""

    name = "story_day_select"
    opaque_bg = True

    def __init__(self, app) -> None:
        super().__init__(app, title="СЮЖЕТ · ДАЧА ДИМАСА БОТЯРЫ", on_back=app.go_main_menu)
        self.esc_to_back = True
        self.arena = ArenaWorld(app.assets, ground_cache=getattr(app, "_shared_ground_cache", None), path_open=True)
        app._shared_ground_cache = self.arena.ground_cache
        # Фон рисуется один раз и кэшируется (потом только blit):
        self._bg_surf: pygame.Surface | None = None
        self._bg_plot_rect = pygame.Rect(int(PLOT_LEFT), int(PLOT_TOP),
                                        int(PLOT_RIGHT - PLOT_LEFT), int(PLOT_BOTTOM - PLOT_TOP))
        self._bg_meadow: MeadowLayer | None = None
        self._bg_decor: list = []
        self._bg_tile_cache: dict = {}
        self.day_buttons: list[Button] = []
        for i, d in enumerate(STORY_DAYS):
            x = 130 + i * 350
            btn = Button((x, 318, 320, 244), "", lambda day=d["day"]: self._choose(day),
                         style="dark", font_size=20, button_id=f"story_day_{d['day']}")
            self.day_buttons.append(btn)

    # ------------------------------------------------------------------ прогресс
    def _story(self) -> dict:
        prog = self.app.profile.data.get("story")
        if not isinstance(prog, dict):
            prog = {"day": 1, "done": [], "completed": []}
            self.app.profile.data["story"] = prog
        prog.setdefault("completed", [])
        prog.setdefault("done", [])
        return prog

    def _unlocked(self) -> int:
        """Сколько дней открыто: 1 + количество пройденных (по порядку)."""
        done = set(self._story().get("completed", []))
        n = 1
        while n + 1 in done or (n in done and n < len(STORY_DAYS)):
            if n + 1 <= len(STORY_DAYS) and (n + 1) in done:
                n += 1
            else:
                break
        # Последовательность: день k открыт, если пройден k-1
        unlocked = 1
        for k in range(1, len(STORY_DAYS)):
            if k in done:
                unlocked = k + 1
            else:
                break
        return min(unlocked, len(STORY_DAYS))

    # Дни, которые уже написаны (3 появится позже).
    READY_DAYS = (1, 2, 3)

    def _choose(self, day: int) -> None:
        if day > self._unlocked():
            self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        if day not in self.READY_DAYS:
            self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        self.app.sounds.play_synth("ui_click", volume=0.8)
        self.app.start_story_day(day)

    # ------------------------------------------------------------------ цикл
    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons(self.day_buttons + [self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.12:
            self.go_back()

    # ------------------------------------------------------------------ фон
    def _bg_avoid_rects(self) -> tuple[pygame.Rect, ...]:
        """Где лугу нельзя расти: дом, подвал, сарай, тазик и грядки."""
        return tuple(
            [house_world_rect().inflate(160, 160), basement_rect().inflate(120, 120),
             shed_rect().inflate(140, 140), basin_rect().inflate(120, 120)]
            + [b.inflate(90, 90) for b in bed_rects()]
        )

    def _build_background(self, size: tuple[int, int]) -> pygame.Surface:
        """Собирает статичную «открытку» с дачей (один раз — потом только blit)."""
        surf = pygame.Surface(size)
        cam = Camera(view_radius=STORY_BG_VIEW_RADIUS)
        cam.setup_surface(surf)
        cam.center.update(*STORY_BG_CENTER)
        grass = getattr(self.app.assets, "grass_base", None)
        if grass is None:
            grass = (getattr(self.app.assets, "grass_chunks", [None]) or [None])[0]
        draw_grass_everywhere(surf, cam, grass, self._bg_tile_cache)
        if self._bg_meadow is None:
            avoid = self._bg_avoid_rects()
            self._bg_meadow = MeadowLayer(build_plot_meadow(self._bg_plot_rect, avoid=avoid))
            self._bg_decor = build_plot_decor(self._bg_plot_rect, self.app.assets, avoid=avoid)
        self._bg_meadow.draw(surf, cam, 0.0)
        self.arena.meadow_layer.draw(surf, cam, 0.0)
        self.arena.draw_ring(surf, cam)
        # Тропинка от арены к крыльцу: сверху растворяется в траве (камера смотрит на дом,
        # кромка арены за кадром — без фейда дорожка обрывалась ровной «доской»).
        draw_path(surf, cam, fade_top=STORY_PATH_FADE_TOP, taper=STORY_PATH_TAPER)
        draw_beds(surf, cam, t=0.0, dug=set(), highlight=set(), watered=set())
        draw_house(surf, cam, smoke_t=0.0, with_path=False)
        # Деревья и кусты участка — по y: что ниже на экране, то ближе к камере.
        props = []
        for pr in list(self.arena.props) + list(self._bg_decor):
            if not pr.alive or getattr(pr, "no_draw", False):
                continue
            sx, sy = cam.world_to_screen_xy(pr.x, pr.y)
            props.append((pr.y, pr, sx, sy))
        props.sort(key=lambda it: it[0])
        for _y, pr, sx, sy in props:
            surf.blit(pr.surf, (sx - pr.surf.get_width() // 2,
                                sy - pr.surf.get_height() + 12))
        veil = pygame.Surface(size, pygame.SRCALPHA)
        veil.fill((8, 12, 24, STORY_BG_VEIL_ALPHA))
        surf.blit(veil, (0, 0))
        # Виньетка — последний слой «открытки» (тоже запекается в кэш фона).
        surf.blit(_build_vignette(size), (0, 0))
        return surf

    def _background(self, surf: pygame.Surface) -> pygame.Surface:
        """Готовый фон: собирается один раз и живёт в кэше приложения (переживает переоткрытие)."""
        size = surf.get_size()
        if self._bg_surf is not None and self._bg_surf.get_size() == size:
            return self._bg_surf
        cached = getattr(self.app, "_story_select_bg", None)
        if cached is None or cached.get_size() != size:
            cached = self._build_background(size)
            self.app._story_select_bg = cached
        self._bg_surf = cached
        return cached

    # ------------------------------------------------------------------ отрисовка
    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        # Градиент — страховка, если фон почему-то не совпал по размеру поверхности.
        draw_bg(surf, self.app, variant="meadow")
        surf.blit(self._background(surf), (0, 0))

        # Шапка
        draw_round_panel(surf, (14, 10, 1252, 56), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(24, bold=True), "СЮЖЕТ · ДАЧА ДИМАСА БОТЯРЫ", (168, 24), th["text"])
        draw_buttons(surf, [self.back_btn], self.app)

        # Подсказка про очередь — внизу: сверху она ложилась прямо на крышу дома.
        draw_text(surf, fm.current(14), "Дни проходятся строго по очереди. Сложность на сюжет не влияет.",
                  (640, 700), th["muted"], anchor="midbottom")

        unlocked = self._unlocked()
        done = set(self._story().get("completed", []))
        for i, (d, btn) in enumerate(zip(STORY_DAYS, self.day_buttons)):
            locked = d["day"] > unlocked
            passed = d["day"] in done
            r = btn.rect
            hov = r.collidepoint(self.app.input.mouse_pos) and not locked
            draw_round_panel(surf, r, fill=th["panel_hover"] if hov else th["panel"],
                             border=(90, 96, 116) if locked else d["color"], radius=16, width=3, shadow=True)
            draw_text(surf, fm.current(20, bold=True), f"ДЕНЬ {d['day']}", (r.centerx, r.y + 20),
                      (120, 128, 146) if locked else d["color"], anchor="midtop")
            draw_text_lines(surf, fm.current(15, bold=True), d["title"].split("·", 1)[-1].strip(),
                            (r.x + 20, r.y + 62), r.w - 40,
                            color=(120, 128, 146) if locked else th["text"], line_height=20, max_lines=2)
            draw_text_lines(surf, fm.current(13), d["sub"], (r.x + 20, r.y + 112), r.w - 40,
                            color=(96, 104, 120) if locked else th["muted"], line_height=18, max_lines=4)
            if passed:
                draw_text(surf, fm.current(16, bold=True), "✓ ПРОЙДЕН", (r.centerx, r.bottom - 44),
                          (120, 220, 140), anchor="midtop")
            elif locked:
                draw_text(surf, fm.current(15, bold=True), "🔒 ЗАКРЫТ", (r.centerx, r.bottom - 44),
                          (140, 148, 164), anchor="midtop")
            elif d["day"] not in self.READY_DAYS:
                draw_text(surf, fm.current(15, bold=True), "В РАЗРАБОТКЕ", (r.centerx, r.bottom - 44),
                          (180, 170, 120), anchor="midtop")
            else:
                draw_text(surf, fm.current(16, bold=True), "НАЧАТЬ", (r.centerx, r.bottom - 44),
                          d["color"], anchor="midtop")
