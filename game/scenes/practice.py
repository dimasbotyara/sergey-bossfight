# -*- coding: utf-8 -*-
"""Лаунчер «Практика дропов» — запускает бой против Сергея + Фам Суль сразу с нужной секунды песни.

Использует готовые пресеты `PRACTICE_DROP_PRESETS` из `game.audio.music_timing` и передаёт
`start_song_offset` в `BattleScene`, который запускает `demons_shot.ogg` через `start_battle_music(..., start_offset=...)`.
"""
from __future__ import annotations

import pygame

from game.audio.music_timing import DROP_WINDOWS, PRACTICE_DROP_PRESETS
from game.core.config import MODE_FAMSUL
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, format_clock
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons, fit_font
from game.scenes.common import BaseScene, draw_bg


class PracticeDropsScene(BaseScene):
    name = "practice_drops"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Практика дропов DEMON'S-SHOT", on_back=on_back)
        self.presets = list(PRACTICE_DROP_PRESETS)   # список пар (название, секунды)
        self.offset_sec = 104.0
        self.preset_buttons: list[Button] = []
        for i, (label, sec) in enumerate(self.presets):
            y = 118 + i * 66
            b = Button((24, y, 824, 56), label, self._preset_cb(i), style="normal", font_size=19,
                       button_id=f"practice_preset_{i}")
            self.preset_buttons.append(b)

        # Кнопки ручного смещения секунд и старта:
        self.minus15 = Button((24, 604, 92, 48), "−15с", lambda: self._shift(-15.0), style="dark", font_size=17, button_id="prac_m15")
        self.minus5 = Button((124, 604, 86, 48), "−5с", lambda: self._shift(-5.0), style="dark", font_size=17, button_id="prac_m5")
        self.plus5 = Button((368, 604, 86, 48), "+5с", lambda: self._shift(5.0), style="dark", font_size=17, button_id="prac_p5")
        self.plus15 = Button((462, 604, 92, 48), "+15с", lambda: self._shift(15.0), style="dark", font_size=17, button_id="prac_p15")
        self.custom_go = Button((564, 604, 284, 48), "Тренировать с этой секунды!", self._custom_go, style="primary", font_size=17, button_id="prac_go_custom")
        self.custom_buttons = [self.minus15, self.minus5, self.plus5, self.plus15, self.custom_go]

    def _preset_cb(self, idx: int):
        def _run():
            label, sec = self.presets[idx]
            self.launch(float(sec), label)
        return _run

    def launch_preset(self, index: int) -> None:
        label, sec = self.presets[index]
        self.launch(float(sec), label)

    def launch(self, seconds: float, label: str) -> None:
        self.app.start_battle(MODE_FAMSUL, skip_intro=True, start_song_offset=float(seconds), practice_label=label)

    def _shift(self, delta: float) -> None:
        self.offset_sec = max(0.0, min(255.0, self.offset_sec + delta))
        self.app.sounds.play_synth("ui_hover", volume=0.7)

    def _custom_go(self) -> None:
        self.launch(self.offset_sec, f"Тренировка с секунды {format_clock(self.offset_sec)}")

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons(self.preset_buttons + self.custom_buttons, self.app)
        handle_buttons([self.back_btn], self.app)
        if inp.scancode_pressed(pygame.KSCAN_PAGEUP):
            self._shift(-10.0)
        if inp.scancode_pressed(pygame.KSCAN_PAGEDOWN):
            self._shift(10.0)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="bar")
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        draw_round_panel(surf, (14, 8, 1252, 94), fill=th["panel"], border=(236, 118, 210), radius=14, width=2, shadow=True)
        title_pr = "Практика дропов — DEMON'S-SHOT"
        draw_text(surf, fit_font(fm, title_pr, 25, 860, bold=True), title_pr, (196, 22), (255, 204, 245))
        sub_pr = "Выбирай секунду ниже — бой Фам Суль стартует сразу с этого места трека (126 BPM, 255.28 с)!"
        draw_text(surf, fit_font(fm, sub_pr, 14, 1030, bold=False), sub_pr, (196, 64), (228, 220, 248))
        draw_buttons(surf, self.preset_buttons + self.custom_buttons, self.app)
        draw_buttons(surf, [self.back_btn], self.app)

        # Подписи внутри кастомного ряда слайдера секунд (в свободном окне между кнопками x=210 и x=368, без перекрытий):
        draw_text(surf, fm.current(17, bold=True), f"{format_clock(self.offset_sec)}", (289, 614), (255, 232, 130), anchor="midtop")
        draw_text(surf, fm.current(12), f"({self.offset_sec:.0f} с)", (289, 636), (216, 200, 240), anchor="midtop")

        # Правая панель: расписание ВСЕХ дропов трека с точными секундами из DROP_WINDOWS:
        rp = pygame.Rect(862, 112, 402, 480)
        draw_round_panel(surf, rp, fill=th["panel"], border=(140, 190, 255), radius=14, width=2, shadow=True)
        t_rp = "Расписание дропов (126 BPM):"
        draw_text(surf, fit_font(fm, t_rp, 16, rp.w - 28, bold=True), t_rp, (rp.x + 16, rp.y + 13), (165, 224, 255))
        for i, w in enumerate(DROP_WINDOWS):
            wy = rp.y + 44 + i * 70
            draw_round_panel(surf, (rp.x + 10, wy, rp.w - 20, 64), fill=(24, 20, 44), border=(88, 96, 150), radius=9, width=1, shadow=False)
            t0, t1 = float(w["start"]), float(w["end"])
            draw_text(surf, fm.current(12, bold=True), f"{format_clock(t0)} – {format_clock(t1)}", (rp.x + 20, wy + 5), (255, 226, 126))
            draw_text_lines(surf, fm.current(12), w["title"], (rp.x + 20, wy + 24), rp.w - 44, color=(238, 236, 255), line_height=15, max_lines=2)

        draw_text_lines(surf, fm.current(12),
                        "Здесь музыка меню стоит на паузе только в самом бою. При входе в бой трек demons_shot.ogg запускается строго с выбранной секунды, часы песни и субтитры идут синхронно!",
                        (24, 664), 1220, color=(255, 232, 250), line_height=17, max_lines=2)
