# -*- coding: utf-8 -*-
"""Модальная настройка громкости при первом запуске игры (до вопроса об обучении)."""
from __future__ import annotations

import math

import pygame

from game.core.utils import draw_round_panel, draw_text
from game.ui.modal_anim import draw_animated_panel, ease_out_cubic
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons

AUDIO_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("master_volume", "Общая громкость", "Влияет сразу на весь звук в игре", "master"),
    ("music_volume", "Музыка (.ogg)", "Играет прямо сейчас — слышно сразу", "music"),
    ("sfx_volume", "Эффекты боя", "Выстрелы, удары, парирование и рывок", "sfx"),
    ("meme_volume", "Мем-звуки", "Смешные вставки во время сражений", "meme"),
    ("ui_volume", "Интерфейс", "Клики, переключения и уведомления", "ui"),
    ("video_volume", "Видео и Влад", "Ролики в ТикТоке, музеях и голос Влада", "video"),
)

PRESETS: tuple[tuple[str, str, float], ...] = (
    ("mute", "Без звука", 0.0),
    ("quiet", "Тихо (40%)", 0.40),
    ("comfort", "Комфорт (75%)", 0.75),
    ("max", "Максимум (100%)", 1.0),
)


class AudioSetupOverlay:
    """Красивое первое окно настройки звука с живыми ползунками, пресетами и кнопками «Тест»."""

    def __init__(self, app, on_done=None) -> None:
        self.app = app
        self.on_done = on_done
        self.closed = False
        self.time = 0.0
        self.open_t = 0.0
        self.open_duration = 0.34
        self.dragging_key: str | None = None
        self.active_test_key: str | None = None
        self.active_test_t: float = 0.0
        self._test_cycle: dict[str, int] = {}
        self.status_text = "Перетащи любой ползунок или нажми «Тест», чтобы послушать звук"
        self.status_t = 0.0
        self._veil: pygame.Surface | None = None

        self.panel_rect = pygame.Rect(140, 44, 1000, 632)
        self.row_rects: dict[str, pygame.Rect] = {}
        self.slider_rects: dict[str, pygame.Rect] = {}
        self.preset_buttons: list[tuple[float, Button]] = []
        self.row_buttons: list[Button] = []

        for i, (pid, label, val) in enumerate(PRESETS):
            b = Button(
                (330 + i * 196, 158, 184, 36),
                label,
                self._preset_cb(val, label),
                style="dark",
                font_size=14,
                button_id=f"audio_preset_{pid}",
            )
            self.preset_buttons.append((val, b))

        for i, (key, _label, _desc, _cat) in enumerate(AUDIO_ROWS):
            y = 212 + i * 62
            self.row_rects[key] = pygame.Rect(176, y, 928, 54)
            self.slider_rects[key] = pygame.Rect(524, y + 17, 290, 20)
            minus = Button(
                (476, y + 9, 36, 36), "−", self._step_cb(key, -0.05),
                style="dark", font_size=22, button_id=f"audio_setup_{key}_minus",
            )
            plus = Button(
                (826, y + 9, 36, 36), "+", self._step_cb(key, +0.05),
                style="dark", font_size=22, button_id=f"audio_setup_{key}_plus",
            )
            test_btn = Button(
                (938, y + 9, 148, 36), "▶ Тест", self._test_cb(key),
                style="normal", font_size=15, button_id=f"audio_setup_{key}_test",
            )
            self.row_buttons.extend([minus, plus, test_btn])

        self.done_btn = Button(
            (810, 604, 294, 48), "Готово — продолжить!", self.confirm,
            style="primary", font_size=17, button_id="audio_setup_done",
        )
        self.all_buttons: list[Button] = [b for _, b in self.preset_buttons] + self.row_buttons + [self.done_btn]

    # ------------------------------------------------------------------
    def _set_volume(self, key: str, value: float, *, save: bool = True) -> None:
        v = round(max(0.0, min(1.0, float(value))), 2)
        if save:
            self.app.settings.set(key, v)
        else:
            self.app.settings.data[key] = v
        if key in ("master_volume", "music_volume"):
            self.app.music._apply_volume()

    def _preset_cb(self, value: float, label: str):
        def _run() -> None:
            self._set_volume("master_volume", value)
            if value <= 0.0:
                self._set_status("Звук выключен — вернуть можно в любой момент в настройках.")
            else:
                self.app.sounds.play_synth("ui_toggle", volume=0.9)
                self._set_status(f"Выбран пресет «{label}» — общая громкость {int(round(value * 100))}%.")
        return _run

    def _step_cb(self, key: str, delta: float):
        def _run() -> None:
            cur = float(self.app.settings.get(key, 0.8))
            nxt = round(max(0.0, min(1.0, cur + delta)), 2)
            self._set_volume(key, nxt)
            self._play_preview(key, quiet=True)
            label = next(lbl for k, lbl, _d, _c in AUDIO_ROWS if k == key)
            self._set_status(f"{label}: {int(round(nxt * 100))}%")
        return _run

    def _test_cb(self, key: str):
        def _run() -> None:
            self._play_preview(key, quiet=False)
        return _run

    def _set_status(self, msg: str) -> None:
        self.status_text = msg
        self.status_t = 3.5

    def _play_preview(self, key: str, *, quiet: bool = False) -> None:
        idx = self._test_cycle.get(key, 0)
        self._test_cycle[key] = idx + 1
        self.active_test_key = key
        self.active_test_t = 0.95

        sb = self.app.sounds
        vol_pct = int(round(float(self.app.settings.get(key, 0.8)) * 100))
        master_pct = int(round(float(self.app.settings.get("master_volume", 0.85)) * 100))

        if key == "music_volume":
            if self.app.music.paused:
                self.app.music.resume()
            elif not self.app.music.playing:
                self.app.music.start_menu_music()
            self.app.music._apply_volume()
            if not quiet:
                self._set_status(f"♪ Музыка звучит прямо сейчас ({vol_pct}% × общая {master_pct}%)")
        elif key == "master_volume":
            sample = ("hit_mana", "parry_ping", "achievement")[idx % 3]
            sb.play_synth(sample, volume=0.9, cooldown=0.0)
            if not quiet:
                self._set_status(f"♪ Проверка общей громкости ({master_pct}%)")
        elif key == "sfx_volume":
            sample = ("hit_mana", "slash", "parry_ping", "dash")[idx % 4]
            sb.play_synth(sample, volume=0.95, cooldown=0.0)
            if not quiet:
                self._set_status(f"♪ Проверка эффектов боя ({vol_pct}%)")
        elif key == "meme_volume":
            sample = ("correct", "roblox-death-sound_1")[idx % 2]
            sb.play_meme(sample, volume=0.9, cooldown=0.0)
            if not quiet:
                self._set_status(f"♪ Проверка мем-звуков ({vol_pct}%)")
        elif key == "video_volume":
            sb.play_meme("correct", volume=0.9, cooldown=0.0, category="video")
            if not quiet:
                self._set_status(f"♪ Проверка громкости видео и Влада ({vol_pct}%)")
        else:
            sample = ("ui_click", "ui_toggle", "ui_tab")[idx % 3]
            sb.play_synth(sample, volume=1.0, cooldown=0.0, category="ui")
            if not quiet:
                self._set_status(f"♪ Проверка звуков интерфейса ({vol_pct}%)")

    def confirm(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.app.settings.set("audio_setup_done", True)
        self.app.sounds.play_synth("ui_click", volume=0.85, category="ui")
        if self.on_done is not None:
            self.on_done()

    # ------------------------------------------------------------------
    def _slider_value_at(self, rect: pygame.Rect, mx: int) -> float:
        return max(0.0, min(1.0, (mx - rect.x) / float(max(1, rect.w))))

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.open_t = min(self.open_duration + 1.0, self.open_t + max(0.0, float(dt)))
        if self.active_test_t > 0.0:
            self.active_test_t = max(0.0, self.active_test_t - dt)
            if self.active_test_t <= 0.0:
                self.active_test_key = None
        if self.status_t > 0.0:
            self.status_t = max(0.0, self.status_t - dt)

        mx, my = inp.mouse_pos

        # Перетаскивание ползунка мышкой
        if self.dragging_key is not None:
            if inp.mouse_down(1):
                srect = self.slider_rects[self.dragging_key]
                val = self._slider_value_at(srect, mx)
                self._set_volume(self.dragging_key, val, save=False)
                label = next(lbl for k, lbl, _d, _c in AUDIO_ROWS if k == self.dragging_key)
                self._set_status(f"{label}: {int(round(val * 100))}%")
                return
            else:
                key = self.dragging_key
                self.dragging_key = None
                self.app.settings.save()
                self._play_preview(key, quiet=True)

        if inp.mouse_pressed(1):
            for key, srect in self.slider_rects.items():
                hit = srect.inflate(14, 14)
                if hit.collidepoint(mx, my):
                    self.dragging_key = key
                    val = self._slider_value_at(srect, mx)
                    self._set_volume(key, val, save=False)
                    label = next(lbl for k, lbl, _d, _c in AUDIO_ROWS if k == key)
                    self._set_status(f"{label}: {int(round(val * 100))}%")
                    return

        if inp.esc_pressed() or inp.scancode_pressed(pygame.KSCAN_RETURN) or inp.scancode_pressed(pygame.KSCAN_KP_ENTER):
            self.confirm()
            return

        handle_buttons(self.all_buttons, self.app)

    # ------------------------------------------------------------------
    def _draw_equalizer(self, surf: pygame.Surface, cx: int, cy: int, col1, col2, master: float) -> None:
        bar_w = 10
        gap = 6
        n = 7
        start_x = cx - ((n * bar_w + (n - 1) * gap) // 2)
        for i in range(n):
            wave = 0.35 + 0.65 * abs(math.sin(self.time * (2.8 + i * 0.35) + i * 0.9))
            boost = 1.0 + (0.28 if self.active_test_t > 0 else 0.0)
            h = max(4, int(round(42 * wave * max(0.06, master) * min(1.0, boost))))
            bx = start_x + i * (bar_w + gap)
            by = cy - h // 2
            c = col2 if i % 2 == 0 else col1
            if master <= 0.01:
                c = (96, 104, 128)
            pygame.draw.rect(surf, c, (bx, by, bar_w, h), border_radius=4)

    def _draw_body(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        pr = self.panel_rect
        mx, my = self.app.input.mouse_pos
        master = float(self.app.settings.get("master_volume", 0.85))

        draw_round_panel(surf, pr, fill=th["panel"], border=th["accent2"], radius=22, width=3, shadow=True)

        # --- Шапка с живым эквалайзером по бокам ---
        self._draw_equalizer(surf, pr.x + 122, pr.y + 52, th["accent"], th["accent2"], master)
        self._draw_equalizer(surf, pr.right - 122, pr.y + 52, th["accent2"], th["accent"], master)

        title = "Настройка звука"
        draw_text(surf, fm.current(30, bold=True), title, (pr.centerx, pr.y + 22), th["text"], anchor="midtop")
        sub = "Отрегулируй громкость и проверь звуки перед началом игры"
        draw_text(surf, fit_font(fm, sub, 15, 620), sub, (pr.centerx, pr.y + 66), th["muted"], anchor="midtop")
        div_e = ease_out_cubic(self.open_t / max(0.01, self.open_duration))
        half_w = int(((pr.w - 72) // 2) * div_e)
        if half_w > 2:
            pygame.draw.line(surf, th["border"], (pr.centerx - half_w, pr.y + 98), (pr.centerx + half_w, pr.y + 98), 2)

        # --- Быстрые пресеты ---
        draw_text(surf, fm.current(13, bold=True), "Быстрый выбор:", (pr.x + 38, 176), th["accent2"], anchor="midleft")
        for val, b in self.preset_buttons:
            b.style = "accent" if abs(master - val) <= 0.015 else "dark"
        draw_buttons(surf, [b for _, b in self.preset_buttons], self.app)

        # --- 6 строк с ползунками и тестом ---
        for key, label, desc, _cat in AUDIO_ROWS:
            rr = self.row_rects[key]
            sr = self.slider_rects[key]
            val = float(self.app.settings.get(key, 0.8))
            is_testing = (self.active_test_key == key and self.active_test_t > 0)
            is_drag = (self.dragging_key == key)
            hov = rr.collidepoint(mx, my)

            row_fill = th["panel_hover"] if (hov or is_drag or is_testing) else th["bg"]
            row_border = th["accent"] if is_testing else (th["accent2"] if is_drag else th["border"])
            draw_round_panel(surf, rr, fill=row_fill, border=row_border, radius=12, width=2 if (is_testing or is_drag) else 1, shadow=False)

            draw_text(surf, fit_font(fm, label, 16, 260, bold=True), label, (rr.x + 18, rr.y + 9), th["text"])
            desc_col = th["accent"] if is_testing else th["muted"]
            desc_txt = "♪ Звучит пример!" if is_testing else desc
            draw_text(surf, fit_font(fm, desc_txt, 11, 272), desc_txt, (rr.x + 18, rr.y + 32), desc_col)

            # Трек ползунка
            track = pygame.Rect(sr.x, sr.centery - 5, sr.w, 10)
            pygame.draw.rect(surf, (24, 28, 44), track, border_radius=5)
            pygame.draw.rect(surf, th["border"], track, width=1, border_radius=5)
            fill_w = int(round(track.w * val))
            if fill_w > 0:
                fill_col = th["accent"] if is_testing else (th["accent2"] if val > 0.01 else (110, 116, 138))
                pygame.draw.rect(surf, fill_col, (track.x, track.y, fill_w, track.h), border_radius=5)

            # Бегунок (ручка)
            kx = track.x + fill_w
            ky = track.centery
            if is_drag or is_testing:
                pygame.draw.circle(surf, th["accent"] if is_testing else th["accent2"], (kx, ky), 14)
            pygame.draw.circle(surf, (248, 252, 255), (kx, ky), 10)
            pygame.draw.circle(surf, row_border, (kx, ky), 10, width=2)

            pct = f"{int(round(val * 100))}%"
            pct_col = th["muted"] if val <= 0.005 else (th["accent"] if is_testing else th["text"])
            draw_text(surf, fm.current(15, bold=True), pct, (898, rr.centery), pct_col, anchor="center")

        draw_buttons(surf, self.row_buttons, self.app)

        # --- Подвал ---
        pygame.draw.line(surf, th["border"], (pr.x + 36, pr.y + 544), (pr.right - 36, pr.y + 544), 1)
        hint_col = th["accent2"] if self.status_t > 0 else th["muted"]
        draw_text(surf, fit_font(fm, self.status_text, 13, 600), self.status_text, (pr.x + 38, 628), hint_col, anchor="midleft")
        draw_buttons(surf, [self.done_btn], self.app)

    def draw(self, surf: pygame.Surface) -> None:
        draw_animated_panel(
            surf, self.panel_rect, self.open_t, self.open_duration, self._draw_body,
            veil_alpha=205, veil_color=(6, 6, 16), start_scale=0.89, slide_y=22.0, cache_key=self,
        )
