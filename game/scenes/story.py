# -*- coding: utf-8 -*-
"""Сюжетный режим «Дача димаса ботяры»: выбор дня.

Три дня, проходятся строго по очереди — сразу на третий не попасть.
Выбранная сложность на сюжет НЕ влияет (в сюжете своя балансировка).
"""
from __future__ import annotations

import pygame

from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.game.arena import ArenaWorld
from game.game.house import draw_house
from game.scenes.common import BaseScene, draw_bg
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

STORY_DAYS: tuple[dict, ...] = (
    {
        "day": 1,
        "title": "День 1 · Участок",
        "sub": "Поливка, грядки и визит Сергея с двумя девушками.",
        "color": (255, 232, 118),
    },
    {
        "day": 2,
        "title": "День 2 · Восстановление",
        "sub": "Сергей в сильной форме возвращается на дачу.",
        "color": (160, 220, 255),
    },
    {
        "day": 3,
        "title": "День 3 · Разборки",
        "sub": "Финальный день на участке димаса ботяры.",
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
        self.day_buttons: list[Button] = []
        for i, d in enumerate(STORY_DAYS):
            x = 130 + i * 350
            btn = Button((x, 300, 320, 250), "", lambda day=d["day"]: self._choose(day),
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

    # Дни, которые уже написаны (2 и 3 появятся позже).
    READY_DAYS = (1,)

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

    # ------------------------------------------------------------------ отрисовка
    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        draw_bg(surf, self.app, variant="meadow")

        # Фон: участок сверху (арена + дом), приглушённый.
        from game.core.camera import Camera
        cam = Camera(view_radius=1500.0)
        cam.center.update(0.0, 700.0)
        cam.setup_surface(surf)
        from game.game.arena import draw_grass_everywhere
        a_grass = getattr(self.app.assets, "grass_base", None)
        if a_grass is None:
            a_grass = (getattr(self.app.assets, "grass_chunks", [None]) or [None])[0]
        if not hasattr(self, "_grass_tile_cache"):
            self._grass_tile_cache = {}
        draw_grass_everywhere(surf, cam, a_grass, self._grass_tile_cache)
        self.arena.draw_ground(surf, cam, clear=False)
        # Цветы и трава по всей арене — как в бою и сюжетке (фон выбора дня):
        self.arena.meadow_layer.draw(surf, cam, self.time)
        from game.game.house import draw_path
        draw_path(surf, cam)
        draw_house(surf, cam, smoke_t=self.time, with_path=False)
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((8, 12, 24, 150))
        surf.blit(veil, (0, 0))

        # Шапка
        draw_round_panel(surf, (14, 10, 1252, 56), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(24, bold=True), "СЮЖЕТ · ДАЧА ДИМАСА БОТЯРЫ", (168, 24), th["text"])
        draw_buttons(surf, [self.back_btn], self.app)

        draw_text(surf, fm.current(15), "Дни проходятся строго по очереди. Сложность на сюжет не влияет.",
                  (130, 92), th["muted"])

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
