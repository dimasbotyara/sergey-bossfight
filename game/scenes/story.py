# -*- coding: utf-8 -*-
"""Сюжетная сценка «Дача димаса ботяры» — хаб между боями.

Здесь видно участок сверху: круглая арена, проход в южной кромке (одно дерево
вырвано — туда ведёт дорожка к дому) и дом димаса ботяры с крышей. Сбоку — задания,
как в обучении, только посложнее и без кнопки «Далее»: они закрываются сами,
когда игрок делает нужное.

В бою проход «зарастает» обратно: деревья возвращаются (`path_open=False`).
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.config import MODE_ANYA
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.game.arena import ArenaWorld
from game.game.house import draw_house
from game.scenes.common import BaseScene
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

# Задания дня. Закрываются сами: «осмотреть» — по кнопке, «поговорить» — при старте
# боя, «отстоять» — после победы.
STORY_DAYS: tuple[dict, ...] = (
    {
        "day": 1,
        "title": "День 1 · Дача димаса ботяры",
        "subtitle": "Сергей приехал на дачу димаса ботяры и хочет забрать её для двух своих девушек.",
        "objectives": (
            ("Осмотреть дачу", "Пройдись по участку димаса ботяры: Сергей уже разбил бочки и вырыл ямы."),
            ("Поговорить с Сергеем", "Он считает, что дача димаса ботяры идеально подходит его двум девушкам."),
            ("Отстоять дачу", "Победи Сергея и Аню на арене — дача останется у димаса ботяры."),
        ),
    },
)


class StoryScene(BaseScene):
    name = "story"
    opaque_bg = True

    def __init__(self, app, day: int = 1) -> None:
        super().__init__(app, title="", on_back=app.go_main_menu)
        self.esc_to_back = True
        self.day = max(1, int(day))
        self.arena = ArenaWorld(app.assets, ground_cache=getattr(app, "_shared_ground_cache", None), path_open=True)
        app._shared_ground_cache = self.arena.ground_cache
        self.camera = Camera(view_radius=980.0)
        # Центр ниже центра арены: в кадр входят и южная кромка с проходом,
        # и крыша дома (в проёме между деревьями).
        self.camera.center.update(0.0, 900.0)
        self.fight_btn = Button((430, 630, 420, 56), "Начать бой", self.start_fight, style="primary", font_size=20, button_id="story_fight")
        self.look_btn = Button((150, 630, 250, 56), "Осмотреть дачу", self.look_around, style="dark", font_size=18, button_id="story_look")
        self.buttons = [self.look_btn, self.fight_btn]

    # ------------------------------------------------------------------ прогресс
    def _story(self) -> dict:
        """Прогресс сюжета (профиль сам его хранит)."""
        prog = self.app.profile.data.get("story")
        if not isinstance(prog, dict):
            prog = {"day": 1, "done": []}
            self.app.profile.data["story"] = prog
        return prog

    def _progress(self) -> dict:
        data = self.app.profile.data
        prog = data.get("story")
        if not isinstance(prog, dict):
            prog = {"day": 1, "done": []}
            data["story"] = prog
        prog.setdefault("day", 1)
        prog.setdefault("done", [])
        return prog

    def _is_done(self, key: str) -> bool:
        return key in self._progress().get("done", [])

    def _mark(self, key: str) -> None:
        prog = self._progress()
        if key not in prog["done"]:
            prog["done"].append(key)
            self.app.profile.save()

    # ------------------------------------------------------------------ действия
    def look_around(self) -> None:
        self._mark("look")

    def start_fight(self) -> None:
        self._mark("talk")
        # Помечаем бой как сюжетный: после победы сцена закроет задание «отстоять дачу».
        self.app._story_battle = True
        self.app.start_story(MODE_ANYA)

    # ------------------------------------------------------------------ цикл
    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def update(self, dt: float, inp) -> None:
        self.time += dt
        # Камера медленно «дышит» над участком.
        self.camera.center.update(0.0, 900.0 + math.sin(self.time * 0.35) * 30.0)
        self.camera.drift.update(math.sin(self.time * 0.21) * 26.0, math.cos(self.time * 0.17) * 18.0)
        handle_buttons(self.buttons, self.app)
        if inp.esc_pressed() and self.time > 0.12:
            self.go_back()

    # ------------------------------------------------------------------ отрисовка
    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        cam.setup_surface(surf)
        self.arena.draw_ground(surf, cam)
        draw_house(surf, cam, smoke_t=self.time)

        day = STORY_DAYS[min(self.day - 1, len(STORY_DAYS) - 1)]
        draw_text(surf, fm.current(30, bold=True), "ДАЧА ДИМАСА БОТЯРЫ", (28, 20), (255, 232, 118), shadow=True)
        draw_text(surf, fm.current(15, bold=True), day["title"], (30, 62), th["accent2"])
        draw_text_lines(surf, fm.current(14), day["subtitle"], (30, 88), 420, color=th["muted"], line_height=20, max_lines=3)

        self._draw_objectives(surf, day, th, fm)
        draw_buttons(surf, self.buttons, self.app)
        draw_buttons(surf, [self.back_btn], self.app)

    def _draw_objectives(self, surf: pygame.Surface, day: dict, th: dict, fm) -> None:
        panel = pygame.Rect(982, 130, 282, 300)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(14, bold=True), "ЗАДАНИЯ", (1000, 146), th["accent2"])
        y = 178
        keys = ("look", "talk", "fight")
        for (title, desc), key in zip(day["objectives"], keys):
            done = self._is_done(key)
            mark = "✓" if done else "○"
            col = (120, 220, 140) if done else th["text"]
            draw_text(surf, fm.current(16, bold=True), f"{mark} {title}", (1000, y), col)
            y += 24
            draw_text_lines(surf, fm.current(13), desc, (1014, y), 230, color=th["muted"], line_height=18, max_lines=3)
            y += 20 * min(3, max(1, (len(desc) // 34) + 1)) + 12
