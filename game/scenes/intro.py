# -*- coding: utf-8 -*-
"""Сюжетное интро перед боем (режим Ани или режим Фам Суль) с 3 вариантами ответа.

Музыка здесь — ТОЛЬКО меню-трек `Sketchbook 2024-08-01_EXTENDED.ogg` (`music.start_menu_music()`)!
Трек босса (`fireflies.ogg` или `demons_shot.ogg`) включается ТОЛЬКО при создании/входе `BattleScene`.
"""
from __future__ import annotations

import math

import pygame

from game.core.config import MODE_ANYA, MODE_FAMSUL, SPEAKER_PLAYER, SPEAKER_SERGEY
from game.core.utils import draw_round_panel, draw_text, get_smooth_scaled
from game.data.dialogue_lines import INTRO_ANYA, INTRO_CHOICES, INTRO_FAMSUL
from game.game.dialogue_system import DialogueController
from game.ui.widgets import fit_font,  Button, draw_buttons, handle_buttons
from game.scenes.common import BaseScene, draw_bg

MOOD_STEM = {
    "smug": "chill2",
    "serious": "areyouserious",
    "angry": "areyouserious",
    "crazy": "lasers",
    "nervous": "sybau-shutyourbitchassup",
    "scared": "shocked",
    "drunk": "tryingnottolaugh",
    "smirk": "tryingnottolaugh",
    "soft": "ohhiunderstanditnow",
    "default": "areyouserious",
}

CHOICE_REACTIONS = {
    0: dict(who=SPEAKER_SERGEY, text="Ладно, уважаю прямоту! Тогда без слов — смотри на арену, димас ботяра!", mood="angry", emotes=["VERYangry", "wink"]),
    1: dict(who=SPEAKER_SERGEY, text="А ты всё-таки лох пузатый!! Всё, лови лазеры из глаз и бургеры с неба!", mood="angry", emotes=["VERYangry", "veryangryswearing", "evil"]),
    2: dict(who=SPEAKER_SERGEY, text="ОКАКЪ?! Серьёзно? Ты про сообщение про «окакъ» сейчас вспомнил перед боем?!", mood="nervous", emotes=["shocked", "nerd", "laughing"]),
}


class IntroScene(BaseScene):
    name = "intro"

    def __init__(self, app, mode: str = MODE_ANYA) -> None:
        super().__init__(app, title="", on_back=app.go_main_menu)
        self.mode = mode if mode in (MODE_ANYA, MODE_FAMSUL) else MODE_ANYA
        self.esc_to_back = False
        self.dialogue = DialogueController(app)
        self.reaction_dialogue = DialogueController(app)
        self.choice_index: int | None = None
        self.finished = False
        self.back_btn = Button((18, 14, 150, 44), "В меню (не бить)", self.go_back, style="dark", font_size=15, button_id="intro_menu")

    def enter(self) -> None:
        # Строго Sketchbook до момента входа в бой!
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"
        lines = [dict(x) for x in (INTRO_ANYA if self.mode == MODE_ANYA else INTRO_FAMSUL)]
        lines.append(dict(
            who=SPEAKER_PLAYER,
            text="Сергей уже разминул пальцы на клавиатуре... Как димас ботяра ответит ему напоследок перед боем?",
            mood="serious", emotes=["pissedoff", "shocked"],
            is_choice_prompt=True, choices=list(INTRO_CHOICES),
        ))
        self.dialogue.start(lines, on_complete=self._on_intro_complete, allow_skip=True, allow_choices=True)

    def _on_intro_complete(self, info: dict) -> None:
        if self.finished:
            return
        idx = info.get("choice_index")
        self.choice_index = idx if isinstance(idx, int) else None
        self.app.session.last_intro_choice = self.choice_index
        if info.get("skipped") or self.choice_index not in (0, 1, 2):
            # Простой финал без выбора — сразу в бой. Скип (Esc/Tab) сюда уже
            # не приводит: контроллер ведёт его на реплику выбора, и выбор
            # делает сам игрок (ачивку skip_dialogue при этом всё равно начисляет).
            self.launch_battle()
            return
        # Показываем короткую реакцию Сергея ровно на выбранный вариант ответа — и только потом бой:
        self.reaction_dialogue.start([dict(CHOICE_REACTIONS[self.choice_index])],
                                    on_complete=lambda _info: self.launch_battle(), allow_skip=True, allow_choices=False)

    def launch_battle(self) -> None:
        if self.finished:
            return
        self.finished = True
        info = {"choice_index": self.choice_index, "skipped": self.choice_index is None}
        self.app.start_battle(self.mode, skip_intro=True, intro_info=info)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons([self.back_btn], self.app)
        if self.finished:
            return
        if self.dialogue.active:
            self.dialogue.update(dt, inp)
        elif self.reaction_dialogue.active:
            self.reaction_dialogue.update(dt, inp)
            if not self.reaction_dialogue.active:
                self.launch_battle()
        else:
            self.launch_battle()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="meadow" if self.mode == MODE_ANYA else "bar")
        fm = self.app.fonts
        a = self.app.assets
        is_anya = self.mode == MODE_ANYA

        # Сцена над диалоговым окном (диалоговое окно занимает низ 330px -> y=390..720):
        stage = pygame.Rect(24, 70, 1232, 328)
        draw_round_panel(surf, stage, fill=(16, 24, 42), border=(120, 195, 255) if is_anya else (232, 118, 206), radius=20, width=2, shadow=True)

        # Декорации сцены (светлячки на небе для Ани / барная стойка и лампы для Фам Суль):
        if is_anya:
            dot_cache = getattr(self, "_firefly_dots", None)
            if dot_cache is None:
                dot_cache = {}
                self._firefly_dots = dot_cache
            for i in range(34):
                fx = stage.x + 40 + ((i * 137) % (stage.w - 80)) + int(14 * math.sin(self.time * 0.9 + i))
                fy = stage.y + 36 + ((i * 61) % 210) + int(9 * math.cos(self.time * 1.1 + i * 2))
                glow_r = 5 + int(2 * math.sin(self.time * 3 + i))
                dot = dot_cache.get(glow_r)
                if dot is None:
                    dot = pygame.Surface((glow_r * 4, glow_r * 4), pygame.SRCALPHA)
                    pygame.draw.circle(dot, (190, 255, 120, 55), (glow_r * 2, glow_r * 2), glow_r * 2)
                    pygame.draw.circle(dot, (235, 255, 170, 190), (glow_r * 2, glow_r * 2), max(2, glow_r // 2))
                    dot_cache[glow_r] = dot
                surf.blit(dot, (int(fx - glow_r * 2), int(fy - glow_r * 2)))
            draw_text(surf, fm.current(15, bold=True), "Огород Сергея под светлячками — перед боем «Сергей + Аня»", (stage.centerx, stage.y + 12), (190, 240, 255), anchor="midtop")
        else:
            # Неоновые плашки и бутылочки в дальнем плане (декор фона бара, не перекрывают лица!):
            for k in range(6):
                bx = stage.x + 70 + k * 195
                by = stage.y + 54
                pygame.draw.line(surf, (140, 70, 170), (bx, by + 36), (bx + 120, by + 36), 4)
                for j in range(4):
                    cx_b = bx + 12 + j * 28
                    col_b = ((120, 255, 170), (255, 170, 110), (140, 195, 255), (240, 110, 210))[(k + j) % 4]
                    pygame.draw.rect(surf, col_b, (cx_b, by, 14, 30), border_radius=3)
                    pygame.draw.rect(surf, col_b, (cx_b + 4, by - 9, 6, 12), border_radius=2)
            from game.ui.widgets import fit_font as _fit_intro
            line_bar = "Бар «ПАНДЕМОНИУМ» — предбоевые разговоры под Sketchbook (DEMON'S-SHOT включится только в бою!)"
            draw_text(surf, _fit_intro(fm, line_bar, 15, stage.w - 80, bold=True), line_bar,
                      (stage.centerx, stage.y + 12), (255, 202, 244), anchor="midtop")

        # Определяем текущего говорящего для акцентов на сцене:
        active_d = self.dialogue if self.dialogue.active else (self.reaction_dialogue if self.reaction_dialogue.active else None)
        cur_who = active_d.current_line.get("who", SPEAKER_SERGEY) if (active_d is not None and active_d.current_line) else SPEAKER_SERGEY
        cur_mood = active_d.current_line.get("mood", "default") if (active_d is not None and active_d.current_line) else "default"

        # Персонажи сцену стоят на «полу» (y≈372), над их головами плашка имени говорящего:
        floor_y = 376
        # 1. димас ботяра слева — спрайт Боба в мирном порядке (увеличен аккуратно с сохранением пропорций ~37×56):
        bob_im = a.bob_sprite("right", False, self.time, femboy=False)
        # Не фембой в интро — обычный Боб 37x56 -> аккуратный x3 (111x168) без размытия:
        bob_big = pygame.transform.scale(bob_im, (bob_im.get_width() * 3, bob_im.get_height() * 3))
        surf.blit(bob_big, bob_big.get_rect(midbottom=(195, floor_y)))
        draw_text(surf, fm.current(13, bold=True), SPEAKER_PLAYER, (195, floor_y - bob_big.get_height() - 22),
                  (120, 230, 255) if cur_who == SPEAKER_PLAYER else (170, 198, 224), anchor="center", outline=3)

        # 2. Сергей справа в центре — большой чистый стикер (`sergey_big`):
        stem = MOOD_STEM.get(cur_mood, "default")
        s_im = a.sergey_big.get(stem) or a.sergey_big["areyouserious"]
        # Ограничиваем высоту 215px, чтобы вся фигура помещалась между заголовком сцены и низом поля:
        sc = min(1.0, 214.0 / max(1, s_im.get_height()))
        s_draw = get_smooth_scaled(s_im, (max(1, int(s_im.get_width() * sc)), max(1, int(s_im.get_height() * sc))))
        sx_pos = 665 if is_anya else 640
        surf.blit(s_draw, s_draw.get_rect(midbottom=(sx_pos, floor_y)))
        draw_text(surf, fm.current(14, bold=True), SPEAKER_SERGEY, (sx_pos, floor_y - s_draw.get_height() - 24),
                  (255, 148, 168) if cur_who == SPEAKER_SERGEY else (215, 192, 205), anchor="center", outline=3)

        # 3. Компаньонка рядом с Сергеем:
        if is_anya:
            c_draw = get_smooth_scaled(a.anya_cut, (int(a.anya_cut.get_width() * 1.22), int(a.anya_cut.get_height() * 1.22)))
        else:
            fb = a.famsul_battle_surface(self.time)
            h_target = 186
            w_target = max(1, int(fb.get_width() * (h_target / max(1, fb.get_height()))))
            c_draw = get_smooth_scaled(fb, (w_target, h_target))
        cx_pos = 880 if is_anya else 868
        surf.blit(c_draw, c_draw.get_rect(midbottom=(cx_pos, floor_y)))
        draw_text(surf, fm.current(14, bold=True), "Аня" if is_anya else "Фам Суль", (cx_pos, floor_y - c_draw.get_height() - 22),
                  (255, 168, 212) if cur_who in ("Аня", "Фам Суль") else (215, 192, 210), anchor="center", outline=3)

        # Эмоции интро (рисует app в конце кадра единым проходом).

        # Верхняя мини-кнопка выхода в меню (без влияния на честный пропуск):
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.current(13), "[Esc/Tab] — пропустить реплики до выбора   ·   [Space/Enter] — следующая реплика   ·   [1/2/3] — выбор ответа",
                  (640, 46), (220, 232, 255), anchor="center", outline=2)

        if self.dialogue.active:
            self.dialogue.draw(surf)
        elif self.reaction_dialogue.active:
            self.reaction_dialogue.draw(surf)
