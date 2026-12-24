# -*- coding: utf-8 -*-
"""Экран настроек и переназначения управления: боковые вкладки, иконки rpgiab, ползунки, тумблеры и выпадающие списки."""
from __future__ import annotations

import math

import pygame

from game import __version__
from game.core.config import FONT_OPTIONS, UI_THEMES
from game.core.display import resolution_options
from game.core.input_state import InputState
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.scenes.codex_stats import SmoothScrollbar
from game.scenes.common import BaseScene, draw_bg
from game.ui.difficulty import DifficultyOverlay
from game.ui.resolution import ResolutionOverlay
from game.ui.widgets import Button, Dropdown, current_theme, fit_font, handle_buttons, load_rpg_icon

ACTION_LABELS = [
    ("up", "Движение вверх", "arrow_up"),
    ("down", "Движение вниз", "arrow_down"),
    ("left", "Движение влево", "arrow_left"),
    ("right", "Движение вправо", "arrow_right"),
    ("dash", "Рывок (неуязвимость)", "arrow_speed"),
    ("attack", "Выстрел маной", "laser"),
    ("slash", "Клинок (отражает)", "sword"),
    ("parry", "Парирование", "shield"),
    ("shield", "Щит (20 маны)", "star"),
    ("blink", "Блинк (12 маны)", "script_lightning"),
    ("ult", "Фембой-ульта", "heart"),
]

TABS = [
    ("Звук", "Громкость и каналы", "sound", "Настрой баланс музыки, эффектов и мем-звуков."),
    ("Управление", "Клавиши и мышь", "keyboard", "Привязки по скан-кодам — работает и на русской ЦФЫВ."),
    ("Геймплей", "Сложность и HUD", "swords", "Сложность босса, субтитры и визуальные эффекты."),
    ("Графика", "Экран и FPS", "fullscreen", "Режим окна, разрешение, VSync и аппаратный вывод."),
    ("Тема", "Стиль и курсор", "palette", "Цветовая палитра меню, шрифт интерфейса и указатель."),
]

TAB_NAMES = [t[0] for t in TABS]

VOL_CHANNELS = [
    ("master_volume", "Общая громкость", "Главный регулятор всех звуков игры", "sound"),
    ("music_volume", "Музыка (.ogg)", "Саундтрек меню и боёв", "music"),
    ("sfx_volume", "Звуковые эффекты", "Удары, выстрелы, щит и парирование", "sword_hit"),
    ("meme_volume", "Мем-звуки (80 шт.)", "Реакции, вставки и звуковые мемы", "dice"),
    ("ui_volume", "Интерфейс", "Клики, переключатели и вкладки", "ui"),
    ("video_volume", "Видео-клипы", "Громкость видео-вставок и TikTok", "camera"),
]

DISPLAY_MODE_LABELS = {
    "windowed": "Оконный",
    "fullscreen": "На весь экран",
    "borderless": "Без рамки",
}
DISPLAY_MODE_DESCS = {
    "windowed": "Свободное окно",
    "fullscreen": "Эксклюзивный режим",
    "borderless": "Весь рабочий стол",
}
DISPLAY_MODE_ICONS = {
    "windowed": "window_compact_on",
    "fullscreen": "fullscreen",
    "borderless": "window_frame_show",
}

FPS_OPTIONS = (30, 45, 60, 75, 90, 120, 144, 165, 240, 0)
DIFFICULTY_LABELS = {
    "story": ("Прогулка", (130, 232, 168)),
    "easy": ("Легко", (118, 214, 255)),
    "normal": ("Обычная", (255, 216, 112)),
    "hard": ("Хардкор", (255, 138, 92)),
    "nightmare": ("Кошмар", (255, 86, 128)),
}
SUB_SIZE_OPTIONS = [
    (0.80, "×0.80 — Мелко"),
    (1.00, "×1.00 — Обычно"),
    (1.25, "×1.25 — Крупно"),
    (1.40, "×1.40 — Максимум"),
]
CURSOR_SCALE_OPTIONS = [
    (1.00, "×1.00 — Стандарт"),
    (1.25, "×1.25 — Крупнее"),
    (1.50, "×1.50 — Большой"),
    (1.75, "×1.75 — Очень большой"),
    (2.00, "×2.00 — Огромный"),
]

# Геометрия макета 1280×720:
SIDEBAR_RECT = pygame.Rect(18, 16, 274, 688)
CONTENT_RECT = pygame.Rect(308, 16, 954, 688)
WORK_X = 328
WORK_W = 914
# Область прокрутки тела вкладки (под шапкой, над низом панели) и её полоска справа:
BODY_VIEW = pygame.Rect(WORK_X - 6, 112, WORK_W + 12, 584)
SCROLL_TRACK = pygame.Rect(1250, 118, 8, 572)
# Ниже этой отметки контент не считается «выходящим за экран», полоска не появляется:
BODY_BASE_BOTTOM = 686


class _WheelGate:
    """Колёсико мыши действует только над областью вкладки, остальной ввод — как есть."""

    def __init__(self, inp, wheel: int) -> None:
        self._inp = inp
        self.wheel_y = wheel

    def __getattr__(self, name):
        return getattr(self._inp, name)


def _blend(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(c1[0] * (1.0 - t) + c2[0] * t))),
        max(0, min(255, int(c1[1] * (1.0 - t) + c2[1] * t))),
        max(0, min(255, int(c1[2] * (1.0 - t) + c2[2] * t))),
    )


def _draw_icon_badge(
    surf: pygame.Surface,
    rect: pygame.Rect,
    icon_name: str,
    th: dict,
    *,
    accent: tuple[int, int, int] | None = None,
    icon_size: int | None = None,
) -> None:
    ac = accent or th["accent2"]
    bg = _blend(th["bg"], ac, 0.14)
    br = _blend(th["border"], ac, 0.50)
    pygame.draw.rect(surf, bg, rect, border_radius=10)
    pygame.draw.rect(surf, br, rect, width=1, border_radius=10)
    sz = icon_size or min(28, rect.w - 10, rect.h - 10)
    ic = load_rpg_icon(icon_name, sz)
    if ic is not None:
        surf.blit(ic, ic.get_rect(center=rect.center))


def _draw_toggle_pill(
    surf: pygame.Surface,
    rect: pygame.Rect,
    on: bool,
    th: dict,
    fm,
    hovered: bool = False,
) -> None:
    """Аккуратный переключатель-тумблер (ВКЛ / ВЫКЛ) с круглым бегунком."""
    pill = pygame.Rect(rect.right - 64, rect.centery - 15, 64, 30)
    track_col = th["accent"] if on else _blend(th["bg"], th["muted"], 0.18)
    border_col = th["accent2"] if hovered else (th["accent"] if on else th["border"])
    pygame.draw.rect(surf, track_col, pill, border_radius=15)
    pygame.draw.rect(surf, border_col, pill, width=2, border_radius=15)
    knob_x = pill.right - 15 if on else pill.x + 15
    knob_col = (24, 24, 36) if on else th["muted"]
    if on:
        knob_col = (255, 250, 245)
    pygame.draw.circle(surf, knob_col, (knob_x, pill.centery), 10)
    if on:
        pygame.draw.circle(surf, _blend(th["accent"], (255, 255, 255), 0.35), (knob_x, pill.centery), 10, 1)
    lbl = "ВКЛ" if on else "ВЫКЛ"
    lbl_col = th["accent2"] if on else th["muted"]
    draw_text(surf, fm.current(13, bold=True), lbl, (pill.x - 10, rect.centery), lbl_col, anchor="midright")


class SettingsScene(BaseScene):
    name = "settings"

    def __init__(self, app, on_back=None, from_battle: bool = False) -> None:
        super().__init__(app, title="Настройки и управление", on_back=on_back)
        self.from_battle = from_battle
        self.difficulty_overlay = None
        self.resolution_overlay = None
        self.esc_to_back = False  # Esc: сначала закрывает dropdown/listening, потом выходит!
        self.tab = 1 if from_battle else 0
        self.tab_buttons: list[Button] = []
        self.body_buttons: list[Button] = []
        self.dropdowns: list[Dropdown] = []
        self.reset_tab_btn: Button | None = None
        self.listening: tuple[str, int] | None = None
        self.listen_delay = 0.0
        self.notice_msg = ""
        self.notice_t = 0.0
        self._dragging_vol: str | None = None
        self._vol_slider_rects: dict[str, pygame.Rect] = {}
        self._last_tab_hover: int = -1
        self.scrollbar = SmoothScrollbar(BODY_VIEW, SCROLL_TRACK, wheel_step=90.0, key_step=80.0)
        self._vol_base: dict[str, pygame.Rect] = {}

        for i, (nm, _sub, ic, _desc) in enumerate(TABS):
            btn = Button(
                (30, 114 + i * 76, 250, 66),
                nm,
                self._make_tab_cb(i),
                style="normal",
                font_size=16,
                button_id=f"set_tab_{i}",
                icon=ic,
            )
            self.tab_buttons.append(btn)

        self.reset_tab_btn = Button(
            (30, 586, 250, 42),
            "Сбросить вкладку",
            self._reset_current_tab,
            style="dark",
            font_size=14,
            button_id="set_reset_tab",
            icon="arrow_refresh",
        )
        self.back_btn = Button(
            (30, 638, 250, 46),
            "Назад · Esc",
            self.go_back,
            style="normal",
            font_size=15,
            button_id="back_btn",
            icon="arrow_left",
        )
        self._rebuild_body()

    # ------------------------------------------------------------------
    def enter(self) -> None:
        if not self.from_battle:
            self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        self.listening = None
        self._dragging_vol = None
        for dd in self.dropdowns:
            dd.close()

    def _make_tab_cb(self, idx: int):
        def _cb():
            self.tab = idx
            self.listening = None
            self._dragging_vol = None
            for dd in self.dropdowns:
                dd.close()
            self.app.sounds.play_synth("ui_tab", volume=0.8)
            self.scrollbar.reset()
            self._rebuild_body()
        return _cb

    def _flash(self, msg: str) -> None:
        self.notice_msg = msg
        self.notice_t = 3.5

    def _reset_current_tab(self) -> None:
        if self.tab == 0:
            self.app.settings.reset_settings("audio")
            self.app.music._apply_volume()
            self._flash("Звук сброшен к значениям по умолчанию.")
        elif self.tab == 1:
            self._reset_bindings()
            return
        elif self.tab == 2:
            for k, v in (
                ("difficulty", "normal"),
                ("show_subtitles", True),
                ("subtitle_size", 1.0),
                ("show_damage_numbers", True),
                ("reduce_flashes", False),
                ("sergey_background", True),
            ):
                self.app.settings.set(k, v, save=False)
            self.app.settings.save()
            self.app.assets.set_sergey_background(True)
            self._flash("Параметры геймплея сброшены.")
        elif self.tab == 3:
            self.app.settings.reset_settings("video")
            self.app.apply_display_settings()
            self._flash("Настройки графики сброшены.")
        else:
            self.app.settings.set("ui_theme", "bar", save=False)
            self.app.settings.set("font_id", "pixeloid", save=False)
            self.app.settings.reset_settings("cursor")
            self._flash("Тема, шрифт и курсор сброшены.")
        self.app.sounds.play_synth("ui_toggle", volume=0.85)
        self._rebuild_body()

    # ------------------------------------------------------------------
    def _rebuild_body(self) -> None:
        self.body_buttons = []
        self.dropdowns = []
        self._vol_slider_rects = {}
        st = self.app.settings

        if self.tab == 0:
            for i, (key, _label, _desc, _ic) in enumerate(VOL_CHANNELS):
                y = 120 + i * 78
                minus = Button(
                    (658, y + 17, 36, 36), "−", self._vol_cb(key, -0.1),
                    style="dark", font_size=22, button_id=f"vol_{key}_minus",
                )
                self._vol_slider_rects[key] = pygame.Rect(704, y + 21, 266, 28)
                plus = Button(
                    (980, y + 17, 36, 36), "+", self._vol_cb(key, +0.1),
                    style="dark", font_size=22, button_id=f"vol_{key}_plus",
                )
                test = Button(
                    (1030, y + 16, 196, 38), "Проверить", self._test_sound_cb(key),
                    style="normal", font_size=14, button_id=f"vol_{key}_test", icon="play",
                )
                self.body_buttons.extend([minus, plus, test])
            self.body_buttons.extend([
                Button((WORK_X, 598, 294, 46), "Тихо (50%)", self._vol_preset_cb(0.5),
                       style="dark", font_size=14, button_id="vol_preset_quiet", icon="arrow_lower"),
                Button((WORK_X + 310, 598, 294, 46), "Норма (80%)", self._vol_preset_cb(0.8),
                       style="dark", font_size=14, button_id="vol_preset_normal", icon="sound"),
                Button((WORK_X + 620, 598, 294, 46), "Максимум (100%)", self._vol_preset_cb(1.0),
                       style="dark", font_size=14, button_id="vol_preset_max", icon="music_play"),
            ])

        elif self.tab == 1:
            for i, (act, _label, _ic) in enumerate(ACTION_LABELS):
                y = 138 + i * 48
                b1 = Button(
                    (560, y + 5, 170, 33), "", self._listen_cb(act, 0),
                    style="normal", font_size=13, button_id=f"bind_{act}_0",
                )
                b2 = Button(
                    (740, y + 5, 170, 33), "", self._listen_cb(act, 1),
                    style="normal", font_size=13, button_id=f"bind_{act}_1",
                )
                self.body_buttons.extend([b1, b2])
            self.body_buttons.append(Button(
                (936, 606, 306, 50), "Сброс на стандарт", self._reset_bindings,
                style="danger", font_size=15, button_id="bind_reset_all", icon="undo",
            ))
            self._refresh_binding_labels()

        elif self.tab == 2:
            # Сложность открывает существующую модалку DifficultyOverlay:
            self.body_buttons.append(Button(
                (936, 134, 288, 46), "", self._open_difficulty,
                style="primary", font_size=16, button_id="gameplay_difficulty", icon="shield",
            ))
            toggles = [
                ("show_subtitles", ["True", "False"]),
                ("show_damage_numbers", ["True", "False"]),
                ("reduce_flashes", ["True", "False"]),
                ("sergey_background", ["True", "False"]),
            ]
            for i, (key, _v) in enumerate(toggles):
                y = 206 + i * 74
                self.body_buttons.append(Button(
                    (WORK_X, y, WORK_W, 66), "", self._cycle_setting_cb(key, [True, False]),
                    style="normal", font_size=15, button_id=f"gameplay_{key}",
                ))
            # Выпадающий список размера субтитров (на всю ширину строки):
            cur_sub = float(st.get("subtitle_size", 1.0))
            sub_dd_val = min((v for v, _ in SUB_SIZE_OPTIONS), key=lambda v: abs(v - cur_sub))
            self.dropdowns.append(Dropdown(
                (912, 534, 312, 42),
                SUB_SIZE_OPTIONS,
                sub_dd_val,
                self._sub_size_set,
                font_size=15,
                dropdown_id="gameplay_sub_size_dd",
                icon="font_size",
                max_visible=4,
            ))

        elif self.tab == 3:
            for i, mode in enumerate(("windowed", "fullscreen", "borderless")):
                self.body_buttons.append(Button(
                    (WORK_X + i * 310, 140, 294, 74), DISPLAY_MODE_LABELS[mode],
                    self._display_mode_cb(mode), style="normal", font_size=16,
                    button_id=f"graphics_mode_{mode}", icon=DISPLAY_MODE_ICONS[mode],
                ))
            self.body_buttons.extend([
                Button((912, 244, 312, 44), "", self._open_resolution,
                       style="normal", font_size=15, button_id="graphics_resolution", icon="image_dimensions"),
                Button((912, 326, 40, 42), "−", self._fps_cycle_cb(-1),
                       style="dark", font_size=21, button_id="graphics_fps_prev"),
                Button((1184, 326, 40, 42), "+", self._fps_cycle_cb(1),
                       style="dark", font_size=21, button_id="graphics_fps_next"),
                Button((WORK_X, 396, 449, 98), "", self._vsync_toggle_cb,
                       style="normal", font_size=15, button_id="graphics_vsync"),
                Button((WORK_X + 465, 396, 449, 98), "", self._hw_accel_toggle_cb,
                       style="normal", font_size=15, button_id="graphics_hw_accel"),
                Button((WORK_X, 510, 449, 98), "", self._smooth_scaling_toggle_cb,
                       style="normal", font_size=15, button_id="graphics_smooth_scaling"),
                Button((WORK_X + 465, 510, 449, 98), "", self._simple_toggle_cb("show_fps"),
                       style="normal", font_size=15, button_id="graphics_show_fps"),
            ])
            fps_opts = [(v, "Без лимита" if v == 0 else f"{v} FPS") for v in FPS_OPTIONS]
            cur_fps = int(st.get("fps_limit", 0))
            if cur_fps not in FPS_OPTIONS:
                cur_fps = 0
            self.dropdowns.append(Dropdown(
                (960, 326, 216, 42),
                fps_opts,
                cur_fps,
                self._fps_set,
                font_size=15,
                dropdown_id="graphics_fps_dd",
                icon="clock",
                max_visible=6,
            ))

        else:
            # 2×2 карточки цветовых тем
            for i, tid in enumerate(list(UI_THEMES.keys())):
                col, row = i % 2, i // 2
                self.body_buttons.append(Button(
                    (WORK_X + col * 465, 140 + row * 94, 449, 82),
                    UI_THEMES[tid]["name"],
                    self._theme_cb(tid),
                    style="normal",
                    font_size=16,
                    button_id=f"theme_{tid}",
                ))
            # Переключатель кастомного курсора
            self.body_buttons.append(Button(
                (WORK_X + 465, 338, 449, 54), "", self._simple_toggle_cb("custom_cursor"),
                style="normal", font_size=15, button_id="tg_custom_cursor",
            ))
            # Выпадающий список шрифта интерфейса
            font_opts = [(fid, meta["name"]) for fid, meta in FONT_OPTIONS.items()]
            self.dropdowns.append(Dropdown(
                (WORK_X + 18, 390, 413, 42),
                font_opts,
                st.get("font_id", "pixeloid"),
                self._font_select,
                font_size=15,
                dropdown_id="font_dropdown",
                icon="font",
                max_visible=5,
            ))
            # Выпадающий список масштаба курсора
            cur_cs = float(st.get("cursor_scale", 1.0))
            cs_val = min((v for v, _ in CURSOR_SCALE_OPTIONS), key=lambda v: abs(v - cur_cs))
            self.dropdowns.append(Dropdown(
                (WORK_X + 483, 400, 413, 40),
                CURSOR_SCALE_OPTIONS,
                cs_val,
                self._cursor_scale_set,
                font_size=14,
                dropdown_id="cursor_scale_dd",
                icon="magnifier",
                max_visible=5,
            ))

        self._remember_body_layout()

    def _remember_body_layout(self) -> None:
        """Запоминает «базовые» прямоугольники виджетов тела (без прокрутки) и высоту контента."""
        for b in self.body_buttons:
            b.base_rect = pygame.Rect(b.rect)
        for dd in self.dropdowns:
            dd.base_rect = pygame.Rect(dd.rect)
        self._vol_base = {k: pygame.Rect(r) for k, r in self._vol_slider_rects.items()}
        bottoms = [b.base_rect.bottom for b in self.body_buttons] + [dd.base_rect.bottom for dd in self.dropdowns]
        bottoms += [r.bottom for r in self._vol_base.values()]
        bottom = max([BODY_BASE_BOTTOM, *bottoms])
        self.scrollbar.set_content_height(bottom - BODY_VIEW.y + 8)
        self._apply_scroll()

    def _apply_scroll(self, dy: int | None = None) -> None:
        """Сдвигает прямоугольники виджетов на текущую прокрутку: рисование и клики идут по ним же.

        `dy=0` ставит базовые координаты (для отрисовки в буфер, который сдвигается при копировании).
        """
        if dy is None:
            dy = -int(round(self.scrollbar.scroll_y))
        for b in self.body_buttons:
            base = getattr(b, "base_rect", None)
            if base is not None:
                b.rect = base.move(0, dy)
        for dd in self.dropdowns:
            base = getattr(dd, "base_rect", None)
            if base is not None:
                dd.rect = base.move(0, dy)
        for key, base in self._vol_base.items():
            self._vol_slider_rects[key] = base.move(0, dy)

    # --- Графика / дисплей ----------------------------------------------
    def _desktop_sizes(self) -> list[tuple[int, int]]:
        primary = self.app._desktop_size(fallback=self.app.screen.get_size())
        sizes = [primary]
        try:
            for w, h in pygame.display.get_desktop_sizes()[1:]:
                if 800 <= int(w) <= 7680 and 450 <= int(h) <= 4320:
                    sizes.append((int(w), int(h)))
        except (AttributeError, pygame.error, TypeError, ValueError):
            pass
        return sizes

    def _available_resolutions(self) -> list[tuple[int, int]]:
        raw = self.app.settings.get("resolution", [1280, 720])
        try:
            current = (int(raw[0]), int(raw[1]))
        except (TypeError, ValueError, IndexError):
            current = (1280, 720)
        return resolution_options(self._desktop_sizes(), current)

    def _display_mode_cb(self, mode: str):
        def _run():
            self.app.settings.data["display_mode"] = mode
            self.app.settings.data["fullscreen"] = mode == "fullscreen"
            if self.app.apply_display_settings():
                self.app.settings.save()
                self._flash(f"Режим экрана: {DISPLAY_MODE_LABELS[mode]}")
                self.app.sounds.play_synth("ui_toggle", volume=0.85)
            else:
                self._flash("Не получилось переключить экран — оставил прежнее окно.")
        return _run

    def _open_resolution(self) -> None:
        self.resolution_overlay = ResolutionOverlay(
            self.app, self._available_resolutions(), self._desktop_sizes()[0], self._pick_resolution
        )

    def _pick_resolution(self, size: tuple[int, int] | None) -> None:
        st = self.app.settings
        st.data["resolution_auto"] = size is None
        if size is not None:
            st.data["resolution"] = list(size)
        st.save()
        mode = st.get("display_mode", "windowed")
        if mode == "borderless":
            self._flash("Запомнил. Сработает в оконном режиме или на весь экран.")
        elif not self.app.apply_display_settings():
            self._flash("Не удалось применить разрешение — попробуй другое.")
        elif size is None:
            w, h = self.app.auto_resolution(mode)
            self._flash(f"Разрешение: авто по экрану ({w}×{h}).")
        else:
            self._flash(f"Разрешение окна: {size[0]}×{size[1]}")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _fps_set(self, val) -> None:
        nxt = int(val)
        self.app.settings.set("fps_limit", nxt)
        label = "без лимита" if nxt == 0 else f"{nxt} FPS"
        self._flash(f"Ограничение FPS: {label}")

    def _fps_cycle_cb(self, direction: int):
        def _run():
            cur = int(self.app.settings.get("fps_limit", 0))
            try:
                idx = FPS_OPTIONS.index(cur)
            except ValueError:
                idx = FPS_OPTIONS.index(0)
            nxt = FPS_OPTIONS[(idx + direction) % len(FPS_OPTIONS)]
            self._fps_set(nxt)
            for dd in self.dropdowns:
                if dd.id == "graphics_fps_dd":
                    dd.set_value(nxt)
            self.app.sounds.play_synth("ui_toggle", volume=0.8)
        return _run

    def _vsync_toggle_cb(self) -> None:
        nxt = not bool(self.app.settings.get("vsync", False))
        self.app.settings.set("vsync", nxt)
        self.app.apply_display_settings()
        self._flash(f"VSync: {'ВКЛ' if nxt else 'ВЫКЛ'}")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _hw_accel_toggle_cb(self) -> None:
        nxt = not bool(self.app.settings.get("hw_accel", True))
        self.app.settings.set("hw_accel", nxt)
        self.app.apply_display_settings()
        self._flash(f"Аппаратный вывод: {'ВКЛ (GPU/SDL2)' if nxt else 'ВЫКЛ (CPU)'}")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _smooth_scaling_toggle_cb(self) -> None:
        nxt = not bool(self.app.settings.get("smooth_scaling", False))
        self.app.settings.set("smooth_scaling", nxt)
        if getattr(self.app, "_scaled_active", False):
            self.app.apply_display_settings()
        self._flash(f"Сглаживание: {'ВКЛ' if nxt else 'ВЫКЛ'}")
        self.app.sounds.play_synth("ui_toggle", volume=0.85)

    def _open_difficulty(self):
        self.difficulty_overlay = DifficultyOverlay(self.app)

    # --- Звук / привязки / геймплей / темы ------------------------------
    def _vol_cb(self, key: str, delta: float):
        def _run():
            self.app.settings.adjust(key, delta, 0.0, 1.0)
            self.app.music._apply_volume()
            self.app.sounds.play_synth("ui_hover", volume=0.6)
        return _run

    def _vol_preset_cb(self, value: float):
        def _run():
            for key, _lbl, _desc, _ic in VOL_CHANNELS:
                self.app.settings.set(key, value, save=False)
            self.app.settings.save()
            self.app.music._apply_volume()
            self.app.sounds.play_synth("ui_toggle", volume=0.8)
            self._flash(f"Все каналы громкости установлены на {int(round(value * 100))}%.")
        return _run

    def _apply_slider_pos(self, key: str, mx: int) -> None:
        r = self._vol_slider_rects.get(key)
        if r is None:
            return
        val = max(0.0, min(1.0, (mx - r.x) / max(1, r.w)))
        val = round(val * 20) / 20.0  # шаг 5% для чёткой плавной настройки
        if abs(float(self.app.settings.get(key, 0.8)) - val) > 1e-4:
            self.app.settings.set(key, val)
            if key in ("master_volume", "music_volume"):
                self.app.music._apply_volume()

    def _test_sound_cb(self, key: str):
        def _run():
            if key == "music_volume":
                self._flash("Громкость музыки сразу слышно на текущем треке!")
            elif key in ("master_volume", "sfx_volume"):
                self.app.sounds.play_synth("hit_mana", volume=0.9)
            elif key == "meme_volume":
                self.app.sounds.play_meme("correct", volume=0.9, cooldown=0.0)
            elif key == "video_volume":
                self._flash("Громкость видео применяется ко всем клипам и TikTok-вставкам.")
            else:
                self.app.sounds.play_synth("ui_click", volume=1.0)
        return _run

    def _listen_cb(self, act: str, slot: int):
        def _run():
            self.listening = (act, slot)
            self.listen_delay = 0.2
            self.app.sounds.play_synth("ui_click", volume=0.8)
            lbl = next((l for a, l, _ic in ACTION_LABELS if a == act), act)
            self._flash(f"Назначаем «{lbl}» ({'основная' if slot == 0 else 'доп.'}) — нажми клавишу или кнопку мыши! Esc — отмена.")
            self._refresh_binding_labels()
        return _run

    def _reset_bindings(self) -> None:
        self.app.settings.reset_bindings()
        self.listening = None
        self._refresh_binding_labels()
        self._flash("Управление сброшено: WASD / ЦФЫВ, R — парирование, Q — щит, E — блинк, F — фембой.")

    def _refresh_binding_labels(self) -> None:
        if self.tab != 1:
            return
        bl = self.app.settings.bindings
        for i, (act, _lbl, _ic) in enumerate(ACTION_LABELS):
            b1, b2 = self.body_buttons[i * 2], self.body_buttons[i * 2 + 1]
            lst = bl.get(act) or []
            if self.listening == (act, 0):
                b1.text = "Нажми клавишу…"
                b1.style = "accent"
            else:
                b1.text = InputState.describe_binding(lst[0], compact=False) if len(lst) > 0 else "— пусто —"
                b1.style = "normal"
            if self.listening == (act, 1):
                b2.text = "Нажми клавишу…"
                b2.style = "accent"
            else:
                b2.text = InputState.describe_binding(lst[1], compact=False) if len(lst) > 1 else "+ доп. клавиша"
                b2.style = "dark"

    def _cycle_setting_cb(self, key: str, vals: list):
        def _run():
            cur = self.app.settings.get(key)
            try:
                idx = vals.index(cur)
            except ValueError:
                idx = 0
            nxt = vals[(idx + 1) % len(vals)]
            self.app.settings.set(key, nxt)
            if key == "sergey_background":
                self.app.assets.set_sergey_background(bool(nxt))
            self.app.sounds.play_synth("ui_toggle", volume=0.85)
        return _run

    def _sub_size_set(self, val) -> None:
        v = float(val)
        self.app.settings.set("subtitle_size", v)
        self._flash(f"Размер субтитров: ×{v:.2f}")

    def _theme_cb(self, tid: str):
        def _run():
            self.app.settings.set("ui_theme", tid)
            self.app.sounds.play_synth("ui_toggle", volume=0.9)
            self._flash(f"Тема изменена: {UI_THEMES[tid]['name']}")
        return _run

    def _font_select(self, fid) -> None:
        fid_s = str(fid)
        if fid_s in FONT_OPTIONS:
            self.app.settings.set("font_id", fid_s)
            self._flash(f"Шрифт выбран: {FONT_OPTIONS[fid_s]['name']}")

    def _simple_toggle_cb(self, key: str):
        def _run():
            v = not bool(self.app.settings.get(key, True))
            self.app.settings.set(key, v)
            self.app.sounds.play_synth("ui_toggle", volume=0.85)
        return _run

    def _cursor_scale_set(self, val) -> None:
        v = float(val)
        self.app.settings.set("cursor_scale", v)
        self._flash(f"Масштаб курсора: ×{v:.2f}")

    # ------------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.notice_t = max(0.0, self.notice_t - dt)

        if self.difficulty_overlay is not None:
            self.difficulty_overlay.update(inp, dt=dt)
            if self.difficulty_overlay.closed:
                self.difficulty_overlay = None
            return
        if self.resolution_overlay is not None:
            self.resolution_overlay.update(inp, dt=dt)
            if self.resolution_overlay.closed:
                self.resolution_overlay = None
            return

        # 1) Если открыт выпадающий список — он ловит события первым!
        open_dd = next((dd for dd in self.dropdowns if dd.is_open), None)
        if open_dd is not None:
            open_dd.handle(inp, self.app.sounds, screen_h=720)
            return

        # 2) Прослушивание переназначения клавиши
        if self.listening is not None:
            if inp.esc_pressed() and self.listen_delay < 0.05:
                self.listening = None
                self._refresh_binding_labels()
                self._flash("Назначение отменено.")
            elif self.listen_delay <= 0:
                self._capture_rebind_input(inp)
            else:
                self.listen_delay -= dt
            return

        # 3) Перетаскивание ползунков громкости на вкладке «Звук»
        if self.tab == 0:
            if inp.mouse_pressed(1) and BODY_VIEW.collidepoint(inp.mouse_pos):
                for key, sr in self._vol_slider_rects.items():
                    if sr.inflate(8, 12).collidepoint(inp.mouse_pos):
                        self._dragging_vol = key
                        self._apply_slider_pos(key, inp.mouse_pos[0])
                        self.app.sounds.play_synth("ui_hover", volume=0.45, cooldown=0.05)
                        return
            if self._dragging_vol is not None:
                if inp.mouse_down(1):
                    self._apply_slider_pos(self._dragging_vol, inp.mouse_pos[0])
                    return
                self._dragging_vol = None

        # 4) Прокрутка тела вкладки (колёсико — только над областью, клавиши ↑↓ PgUp/PgDn — всегда)
        mouse_in_body = BODY_VIEW.collidepoint(inp.mouse_pos)
        wheel = int(getattr(inp, "wheel_y", 0)) if mouse_in_body else 0
        self.scrollbar.update(dt, _WheelGate(inp, wheel))
        self._apply_scroll()

        # 5) Открытие закрытых выпадающих списков (только видимые в области тела)
        for dd in self.dropdowns:
            if mouse_in_body or dd.is_open:
                if dd.handle(inp, self.app.sounds, screen_h=720):
                    for other in self.dropdowns:
                        if other is not dd:
                            other.close()
                    return

        if handle_buttons(self.tab_buttons, self.app):
            return
        if self.reset_tab_btn is not None and handle_buttons([self.reset_tab_btn], self.app):
            return
        if handle_buttons([self.back_btn], self.app):
            return
        if mouse_in_body:
            handle_buttons(self.body_buttons, self.app)
        if self.tab == 1:
            self._refresh_binding_labels()
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def _capture_rebind_input(self, inp) -> None:
        assert self.listening is not None
        act, slot = self.listening
        bl = self.app.settings.bindings.setdefault(act, [])
        lbl = next((l for a, l, _ic in ACTION_LABELS if a == act), act)
        for key, sc, _uni in list(inp.key_presses):
            if int(sc) == pygame.KSCAN_ESCAPE:
                continue
            new_b = {"kind": "key", "key": int(key), "scancode": int(sc)}
            while len(bl) <= slot:
                bl.append(dict(new_b))
            bl[slot] = new_b
            self.app.settings.save()
            self.app.sounds.play_synth("ui_toggle", volume=0.95)
            self.listening = None
            self._refresh_binding_labels()
            self._flash(f"Готово! «{lbl}» → {InputState.describe_binding(new_b)} (работает и в русской раскладке).")
            return
        for mb in sorted(inp.pressed_mouse):
            new_b = {"kind": "mouse", "button": int(mb)}
            while len(bl) <= slot:
                bl.append(dict(new_b))
            bl[slot] = new_b
            self.app.settings.save()
            self.app.sounds.play_synth("ui_toggle", volume=0.95)
            self.listening = None
            self._refresh_binding_labels()
            self._flash(f"Кнопка мыши назначена на «{lbl}»: {InputState.describe_binding(new_b)}")
            return

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts

        # Мягкая затемняющая вуаль, чтобы интерфейс читался дорого и контрастно:
        from game.ui.modal_anim import _veil_surface
        surf.blit(_veil_surface(surf.get_size(), (6, 6, 16), 108), (0, 0))

        self._draw_sidebar(surf, th, fm)
        self._draw_content_shell(surf, th, fm)

        # Тело вкладки рисуем в абсолютных координатах на буфер, затем копируем его в область
        # прокрутки со сдвигом: так все подписи и карточки едут вместе, а вылезшее обрезается.
        scroll = int(round(self.scrollbar.scroll_y))
        buf_h = max(surf.get_height(), BODY_VIEW.bottom + int(self.scrollbar.max_scroll) + 8)
        body = self._body_buffer(surf.get_width(), buf_h)
        body.fill(th["panel"])
        self._apply_scroll(0)                  # в буфер — базовые координаты, сдвиг сделает blit ниже
        if self.tab == 0:
            self._draw_sound_tab(body, th, fm)
        elif self.tab == 1:
            self._draw_controls_tab(body, th, fm)
        elif self.tab == 2:
            self._draw_gameplay_tab(body, th, fm)
        elif self.tab == 3:
            self._draw_graphics_tab(body, th, fm)
        else:
            self._draw_theme_tab(body, th, fm)
        self._apply_scroll()
        surf.blit(body, BODY_VIEW.topleft, area=pygame.Rect(BODY_VIEW.x, BODY_VIEW.y + scroll, BODY_VIEW.w, BODY_VIEW.h))
        self.scrollbar.draw(surf, th, self.app.input.mouse_pos)

        # Выпадающие списки — всегда поверх карточек и кнопок!
        for dd in self.dropdowns:
            dd.draw_popup(surf, self.app)

        # Плавающий тост-уведомление внизу справа (не перекрывает элементы):
        if self.notice_t > 0:
            self._draw_notice(surf, th, fm)

        if self.difficulty_overlay is not None:
            self.difficulty_overlay.draw(surf)
        if self.resolution_overlay is not None:
            self.resolution_overlay.draw(surf)

    def _body_buffer(self, w: int, h: int) -> pygame.Surface:
        """Буфер тела вкладки переиспользуется между кадрами (пересоздаётся только при смене размера)."""
        buf = getattr(self, "_body_buf", None)
        if buf is None or buf.get_size() != (w, h):
            buf = pygame.Surface((w, h))
            self._body_buf = buf
        return buf

    def _draw_sidebar(self, surf: pygame.Surface, th: dict, fm) -> None:
        sb = SIDEBAR_RECT
        draw_round_panel(surf, sb, fill=th["panel"], border=th["border"], radius=18, width=2, shadow=True)

        # Логотип / заголовок сайдбара
        _draw_icon_badge(surf, pygame.Rect(sb.x + 14, sb.y + 16, 46, 46), "settings_gear", th, accent=th["accent"], icon_size=30)
        draw_text(surf, fit_font(fm, "НАСТРОЙКИ", 20, 176, bold=True), "НАСТРОЙКИ", (sb.x + 70, sb.y + 20), th["text"])
        badge_txt = "ПАУЗА БОЯ" if self.from_battle else f"v{__version__}"
        badge_col = (255, 206, 98) if self.from_battle else th["accent2"]
        bf = fm.current(11, bold=True)
        bw = bf.size(badge_txt)[0] + 16
        br = pygame.Rect(sb.x + 70, sb.y + 46, bw, 20)
        pygame.draw.rect(surf, _blend(th["bg"], badge_col, 0.16), br, border_radius=6)
        pygame.draw.rect(surf, badge_col, br, width=1, border_radius=6)
        draw_text(surf, bf, badge_txt, br.center, badge_col, anchor="center")

        pygame.draw.line(surf, _blend(th["border"], th["bg"], 0.45), (sb.x + 16, sb.y + 82), (sb.right - 16, sb.y + 82), 1)

        # Вертикальные вкладки с иконками и подзаголовками
        mx, my = self.app.input.mouse_pos
        any_modal = self.difficulty_overlay is not None or self.resolution_overlay is not None or any(d.is_open for d in self.dropdowns)
        for i, tb in enumerate(self.tab_buttons):
            nm, sub, ic, _desc = TABS[i]
            active = i == self.tab
            hov = (not any_modal) and tb.contains((mx, my))
            r = tb.rect
            if active:
                fill = _blend(th["panel"], th["accent"], 0.24)
                border = th["accent"]
            elif hov:
                fill = th["panel_hover"]
                border = th["accent2"]
            else:
                fill = _blend(th["bg"], th["panel"], 0.42)
                border = _blend(th["border"], th["bg"], 0.50)
            draw_round_panel(surf, r, fill=fill, border=border, radius=12, width=2 if active else 1, shadow=active)
            # Светящаяся вертикальная полоска у активной вкладки:
            if active:
                pygame.draw.rect(surf, th["accent"], (r.x + 4, r.y + 11, 5, r.h - 22), border_radius=3)
            ib = pygame.Rect(r.x + (15 if active else 12), r.centery - 20, 40, 40)
            _draw_icon_badge(surf, ib, ic, th, accent=th["accent"] if active else (th["accent2"] if hov else th["muted"]), icon_size=24)
            tx = ib.right + 12
            draw_text(
                surf,
                fit_font(fm, nm, 16, r.right - tx - 26, bold=True),
                nm,
                (tx, r.y + 13),
                th["text"] if (active or hov) else _blend(th["text"], th["muted"], 0.2),
            )
            draw_text(
                surf,
                fit_font(fm, sub, 12, r.right - tx - 22),
                sub,
                (tx, r.y + 37),
                th["accent2"] if active else th["muted"],
            )
            if active:
                cx, cy = r.right - 14, r.centery
                pygame.draw.lines(surf, th["accent"], False, [(cx - 4, cy - 6), (cx + 2, cy), (cx - 4, cy + 6)], 3)

        # Статус звука/паузы внизу сайдбара
        st_r = pygame.Rect(sb.x + 12, 520, sb.w - 24, 52)
        pygame.draw.rect(surf, _blend(th["bg"], th["panel"], 0.35), st_r, border_radius=10)
        pygame.draw.rect(surf, _blend(th["border"], th["bg"], 0.45), st_r, width=1, border_radius=10)
        s_ic = load_rpg_icon("pause" if self.from_battle else "music", 22)
        if s_ic is not None:
            surf.blit(s_ic, s_ic.get_rect(midleft=(st_r.x + 10, st_r.centery)))
        s_line1 = "Бой на паузе" if self.from_battle else "Фоновая музыка"
        s_line2 = "Таймеры остановлены" if self.from_battle else "Sketchbook (.ogg)"
        draw_text(surf, fm.current(12, bold=True), s_line1, (st_r.x + 40, st_r.y + 9), (255, 214, 132) if self.from_battle else th["text"])
        draw_text(surf, fm.current(11), s_line2, (st_r.x + 40, st_r.y + 28), th["muted"])

        if self.reset_tab_btn is not None:
            self.reset_tab_btn.draw(surf, self.app, hovered=(not any_modal) and self.reset_tab_btn.contains((mx, my)))
        self.back_btn.draw(surf, self.app, hovered=(not any_modal) and self.back_btn.contains((mx, my)))

    def _draw_content_shell(self, surf: pygame.Surface, th: dict, fm) -> None:
        cr = CONTENT_RECT
        draw_round_panel(surf, cr, fill=th["panel"], border=th["accent"], radius=18, width=2, shadow=True)

        nm, _sub, ic, desc = TABS[self.tab]
        _draw_icon_badge(surf, pygame.Rect(WORK_X, 34, 52, 52), ic, th, accent=th["accent"], icon_size=32)
        draw_text(surf, fm.current(26, bold=True), nm, (WORK_X + 66, 33), th["text"])
        draw_text(surf, fit_font(fm, desc, 13, 620), desc, (WORK_X + 66, 66), th["muted"])

        # Правая статусная плашка в шапке активной вкладки:
        if self.tab == 0:
            mv = int(round(float(self.app.settings.get("master_volume", 0.85)) * 100))
            pill_txt, pill_col, pill_ic = f"Общая: {mv}%", th["accent2"], "sound"
        elif self.tab == 1:
            pill_txt, pill_col, pill_ic = "Скан-коды ЦФЫВ", (152, 245, 178), "accept"
        elif self.tab == 2:
            dk = self.app.settings.get("difficulty", "normal")
            dn, dc = DIFFICULTY_LABELS.get(dk, ("Обычная", th["accent2"]))
            pill_txt, pill_col, pill_ic = dn, dc, "shield"
        elif self.tab == 3:
            cap = int(self.app.settings.get("fps_limit", 0))
            gpu = "SCALED GPU" if getattr(self.app, "_scaled_active", False) else "CPU"
            pill_txt, pill_col, pill_ic = f"{gpu} · {'Без лим.' if cap == 0 else f'{cap} FPS'}", th["accent2"], "computer"
        else:
            tid = self.app.settings.get("ui_theme", "bar")
            pill_txt, pill_col, pill_ic = UI_THEMES.get(tid, UI_THEMES["bar"])["name"], th["accent"], "palette"

        pf = fm.current(13, bold=True)
        pw = pf.size(pill_txt)[0] + 46
        pr = pygame.Rect(WORK_X + WORK_W - pw, 42, pw, 36)
        pygame.draw.rect(surf, _blend(th["bg"], pill_col, 0.16), pr, border_radius=10)
        pygame.draw.rect(surf, pill_col, pr, width=1, border_radius=10)
        pic = load_rpg_icon(pill_ic, 18)
        if pic is not None:
            surf.blit(pic, pic.get_rect(midleft=(pr.x + 10, pr.centery)))
        draw_text(surf, pf, pill_txt, (pr.x + 34, pr.centery), pill_col, anchor="midleft")

        pygame.draw.line(surf, _blend(th["border"], th["bg"], 0.45), (WORK_X, 102), (WORK_X + WORK_W, 102), 1)

    def _draw_notice(self, surf: pygame.Surface, th: dict, fm) -> None:
        alpha_k = min(1.0, self.notice_t / 0.4) if self.notice_t < 0.4 else 1.0
        nr = pygame.Rect(WORK_X + 120, 626, WORK_W - 120, 56)
        panel_s = pygame.Surface((nr.w, nr.h), pygame.SRCALPHA)
        draw_round_panel(panel_s, (0, 0, nr.w, nr.h), fill=(*th["bg"], 242), border=(255, 214, 110), radius=12, width=2, shadow=False)
        ic = load_rpg_icon("information", 24)
        if ic is not None:
            panel_s.blit(ic, ic.get_rect(midleft=(14, nr.h // 2)))
        draw_text_lines(
            panel_s, fm.current(13), self.notice_msg, (48, 10), nr.w - 64,
            color=(255, 246, 212), line_height=18, max_lines=2,
        )
        if alpha_k < 1.0:
            from game.core.utils import apply_alpha_safe
            panel_s = apply_alpha_safe(panel_s, int(255 * alpha_k))
        surf.blit(panel_s, nr.topleft)

    # --- Вкладка 0: Звук ------------------------------------------------
    def _draw_sound_tab(self, surf: pygame.Surface, th: dict, fm) -> None:
        mx, my = self.app.input.mouse_pos
        for i, (key, label, desc, ic_name) in enumerate(VOL_CHANNELS):
            y = 120 + i * 78
            card = pygame.Rect(WORK_X, y, WORK_W, 70)
            val = float(self.app.settings.get(key, 0.8))
            sr = self._vol_slider_rects[key]
            hov = card.collidepoint((mx, my))
            draw_round_panel(
                surf, card,
                fill=_blend(th["bg"], th["panel_hover"], 0.45 if hov else 0.15),
                border=th["accent2"] if self._dragging_vol == key else _blend(th["border"], th["bg"], 0.35),
                radius=12, width=2 if self._dragging_vol == key else 1, shadow=False,
            )
            _draw_icon_badge(surf, pygame.Rect(card.x + 14, card.y + 13, 44, 44), ic_name, th, accent=th["accent2"] if val > 0.01 else th["muted"], icon_size=26)
            draw_text(surf, fit_font(fm, label, 16, 245, bold=True), label, (card.x + 70, card.y + 15), th["text"])
            draw_text(surf, fit_font(fm, desc, 12, 245), desc, (card.x + 70, card.y + 40), th["muted"])

            # Красивый интерактивный слайдер:
            rail = pygame.Rect(sr.x, sr.centery - 6, sr.w, 12)
            pygame.draw.rect(surf, th["bg"], rail, border_radius=6)
            pygame.draw.rect(surf, th["border"], rail, width=1, border_radius=6)
            fw = int(round(rail.w * max(0.0, min(1.0, val))))
            if fw > 2:
                fill_c = th["accent"] if key == "master_volume" else th["accent2"]
                pygame.draw.rect(surf, fill_c, (rail.x, rail.y, fw, rail.h), border_radius=6)
            knob_x = rail.x + fw
            knob_c = (255, 255, 255) if (self._dragging_vol == key or sr.collidepoint((mx, my))) else th["text"]
            pygame.draw.circle(surf, knob_c, (knob_x, rail.centery), 10)
            pygame.draw.circle(surf, th["accent"] if key == "master_volume" else th["accent2"], (knob_x, rail.centery), 10, 2)
            draw_text(surf, fm.current(12, bold=True), f"{int(round(val * 100))}%", (sr.centerx, card.y + 10), th["text"], anchor="midtop")

        for b in self.body_buttons:
            b.draw(surf, self.app, hovered=b.contains((mx, my)))

        info_ic = load_rpg_icon("information", 18)
        if info_ic is not None:
            surf.blit(info_ic, (WORK_X + 2, 658))
        draw_text(surf, fm.current(13), "Тяни любой ползунок мышкой или жми «− / +». Музыка меняется сразу без перезапуска.",
                  (WORK_X + 28, 659), th["muted"])

    # --- Вкладка 1: Управление ------------------------------------------
    def _draw_controls_tab(self, surf: pygame.Surface, th: dict, fm) -> None:
        mx, my = self.app.input.mouse_pos
        draw_text(surf, fm.current(12, bold=True), "ДЕЙСТВИЕ В БОЮ", (WORK_X + 46, 117), th["accent2"])
        draw_text(surf, fm.current(12, bold=True), "ОСНОВНАЯ КЛАВИША", (564, 117), th["accent2"])
        draw_text(surf, fm.current(12, bold=True), "ДОП. / МЫШЬ", (744, 117), th["accent2"])

        for i, (act, label, ic_name) in enumerate(ACTION_LABELS):
            y = 138 + i * 48
            is_active = self.listening is not None and self.listening[0] == act
            row_r = pygame.Rect(WORK_X, y, 594, 43)
            draw_round_panel(
                surf, row_r,
                fill=_blend(th["panel"], th["accent"], 0.22) if is_active else _blend(th["bg"], th["panel"], 0.42),
                border=(255, 214, 110) if is_active else _blend(th["border"], th["bg"], 0.42),
                radius=10, width=2 if is_active else 1, shadow=False,
            )
            ib = pygame.Rect(row_r.x + 8, row_r.centery - 14, 28, 28)
            _draw_icon_badge(surf, ib, ic_name, th, accent=(255, 214, 110) if is_active else th["accent2"], icon_size=18)
            draw_text(surf, fit_font(fm, label, 14, 180, bold=True), label, (ib.right + 10, row_r.centery), th["text"], anchor="midleft")

        # Правая колонка: памятка про скан-коды + быстрые клавиши
        info_r = pygame.Rect(936, 138, 306, 224)
        draw_round_panel(surf, info_r, fill=_blend(th["bg"], (86, 210, 142), 0.12), border=(126, 222, 150), radius=14, width=2, shadow=False)
        _draw_icon_badge(surf, pygame.Rect(info_r.x + 14, info_r.y + 14, 38, 38), "keyboard", th, accent=(126, 222, 150), icon_size=24)
        draw_text(surf, fit_font(fm, "Почему работает ЦФЫВ?", 16, info_r.w - 72, bold=True), "Почему работает ЦФЫВ?", (info_r.x + 62, info_r.y + 23), (170, 255, 196))
        guide = (
            "Игра сохраняет физический скан-код клавиши, а не букву.\n\n"
            "Поэтому русские Ц Ф Ы В работают точно так же, как W A S D — переключать раскладку не нужно!"
        )
        draw_text_lines(surf, fm.current(13), guide, (info_r.x + 16, info_r.y + 68), info_r.w - 32, color=(232, 244, 238), line_height=19, max_lines=8)

        hk_r = pygame.Rect(936, 376, 306, 214)
        draw_round_panel(surf, hk_r, fill=_blend(th["bg"], th["panel"], 0.45), border=th["border"], radius=14, width=1, shadow=False)
        hk_ic = load_rpg_icon("script_text", 20)
        if hk_ic is not None:
            surf.blit(hk_ic, (hk_r.x + 14, hk_r.y + 14))
        draw_text(surf, fm.current(14, bold=True), "Горячие клавиши", (hk_r.x + 42, hk_r.y + 15), th["accent2"])
        hotkeys = [
            ("B / И", "Шот-рулетка Фам Суль"),
            ("V / М", "Позвать Влада из войса"),
            ("Esc", "Пауза / закрыть окно"),
            ("F11", "Оконный / весь экран"),
            ("F12", "Скриншот экрана"),
            ("Ё / `", "Консоль разработчика"),
        ]
        for j, (key_txt, desc_txt) in enumerate(hotkeys):
            hy = hk_r.y + 46 + j * 27
            kr = pygame.Rect(hk_r.x + 14, hy, 72, 22)
            pygame.draw.rect(surf, th["panel_hover"], kr, border_radius=5)
            pygame.draw.rect(surf, th["border"], kr, width=1, border_radius=5)
            draw_text(surf, fm.current(11, bold=True), key_txt, kr.center, th["accent2"], anchor="center")
            draw_text(surf, fit_font(fm, desc_txt, 12, hk_r.w - 104), desc_txt, (kr.right + 10, kr.centery), th["text"], anchor="midleft")

        for b in self.body_buttons:
            b.draw(surf, self.app, hovered=b.contains((mx, my)))

    # --- Вкладка 2: Геймплей --------------------------------------------
    def _draw_gameplay_tab(self, surf: pygame.Surface, th: dict, fm) -> None:
        mx, my = self.app.input.mouse_pos
        any_dd = any(d.is_open for d in self.dropdowns)

        # Карточка сложности босса
        hero = pygame.Rect(WORK_X, 120, WORK_W, 74)
        dk = self.app.settings.get("difficulty", "normal")
        dn, dc = DIFFICULTY_LABELS.get(dk, ("Обычная", th["accent2"]))
        draw_round_panel(surf, hero, fill=_blend(th["bg"], dc, 0.12), border=dc, radius=14, width=2, shadow=False)
        _draw_icon_badge(surf, pygame.Rect(hero.x + 16, hero.y + 15, 44, 44), "shield", th, accent=dc, icon_size=28)
        draw_text(surf, fm.current(18, bold=True), "Сложность босса", (hero.x + 74, hero.y + 16), th["text"])
        draw_text(surf, fm.current(12), "Влияет на HP Сергея, скорость атак и урон. Открывает окно сравнения.", (hero.x + 74, hero.y + 42), th["muted"])
        diff_btn = next((b for b in self.body_buttons if b.id == "gameplay_difficulty"), None)
        if diff_btn is not None:
            diff_btn.text = f"{dn}  ▼"
            diff_btn.draw(surf, self.app, hovered=(not any_dd) and diff_btn.contains((mx, my)))

        # 4 переключателя-тумблера
        toggles = [
            ("show_subtitles", "Субтитры песни EN/RU", "Отображаются в бою с Фам Суль под трек DEMON'S-SHOT", "dialogue"),
            ("show_damage_numbers", "Цифры урона над Сергеем", "Всплывающие значения попаданий и критов", "number"),
            ("reduce_flashes", "Мягкий режим (меньше вспышек)", "Смягчает резкие стробоскопы и белые вспышки экрана", "light_off"),
            ("sergey_background", "Фон на спрайтах Сергея", "Оригинальные стикеры с фоном или вырезанные силуэты", "image"),
        ]
        for i, (key, title, desc, ic_name) in enumerate(toggles):
            y = 206 + i * 74
            r = pygame.Rect(WORK_X, y, WORK_W, 66)
            on = bool(self.app.settings.get(key, True))
            hov = (not any_dd) and r.collidepoint((mx, my))
            draw_round_panel(
                surf, r,
                fill=th["panel_hover"] if hov else _blend(th["bg"], th["panel"], 0.42),
                border=th["accent2"] if hov else _blend(th["border"], th["bg"], 0.42),
                radius=12, width=2 if hov else 1, shadow=False,
            )
            _draw_icon_badge(surf, pygame.Rect(r.x + 14, r.y + 12, 42, 42), ic_name, th, accent=th["accent"] if on else th["muted"], icon_size=24)
            draw_text(surf, fm.current(16, bold=True), title, (r.x + 70, r.y + 14), th["text"])
            draw_text(surf, fit_font(fm, desc, 12, 620), desc, (r.x + 70, r.y + 39), th["muted"])
            _draw_toggle_pill(surf, pygame.Rect(r.right - 140, r.y, 122, r.h), on, th, fm, hovered=hov)

        # Карточка с выпадающим списком размера субтитров
        sub_r = pygame.Rect(WORK_X, 514, WORK_W, 82)
        draw_round_panel(surf, sub_r, fill=_blend(th["bg"], th["panel"], 0.42), border=th["border"], radius=12, width=1, shadow=False)
        _draw_icon_badge(surf, pygame.Rect(sub_r.x + 14, sub_r.y + 19, 44, 44), "font_size", th, accent=th["accent2"], icon_size=26)
        draw_text(surf, fm.current(16, bold=True), "Размер субтитров", (sub_r.x + 70, sub_r.y + 21), th["text"])
        draw_text(surf, fm.current(12), "Масштаб текста песни EN/RU в бою с Фам Суль.", (sub_r.x + 70, sub_r.y + 47), th["muted"])

        for dd in self.dropdowns:
            dd.draw(surf, self.app)

        # Подсказка внизу
        note_r = pygame.Rect(WORK_X, 628, WORK_W, 50)
        draw_round_panel(surf, note_r, fill=_blend(th["bg"], (255, 198, 120), 0.10), border=_blend(th["border"], (255, 198, 120), 0.45), radius=10, width=1, shadow=False)
        wic = load_rpg_icon("warning", 22)
        if wic is not None:
            surf.blit(wic, wic.get_rect(midleft=(note_r.x + 14, note_r.centery)))
        draw_text_lines(
            surf, fm.current(12),
            "В мега-дропе DEMON'S-SHOT (108.57 – 123.5 с) субтитры намеренно скрываются — это инструментальный проигрыш.",
            (note_r.x + 46, note_r.y + 17), note_r.w - 60, color=(255, 224, 186), line_height=16, max_lines=2,
        )

    # --- Вкладка 3: Графика ---------------------------------------------
    def _draw_graphics_tab(self, surf: pygame.Surface, th: dict, fm) -> None:
        mx, my = self.app.input.mouse_pos
        any_dd = any(d.is_open for d in self.dropdowns)
        mode = self.app.settings.get("display_mode", "windowed")

        draw_text(surf, fm.current(13, bold=True), "РЕЖИМ ОТОБРАЖЕНИЯ", (WORK_X + 2, 117), th["accent2"])
        for i, m in enumerate(("windowed", "fullscreen", "borderless")):
            b = next((x for x in self.body_buttons if x.id == f"graphics_mode_{m}"), None)
            if b is None:
                continue
            active = mode == m
            hov = (not any_dd) and b.contains((mx, my))
            r = b.rect
            fill = _blend(th["panel"], th["accent"], 0.24) if active else (th["panel_hover"] if hov else _blend(th["bg"], th["panel"], 0.42))
            border = th["accent"] if active else (th["accent2"] if hov else th["border"])
            draw_round_panel(surf, r, fill=fill, border=border, radius=12, width=2 if active else 1, shadow=active)
            _draw_icon_badge(surf, pygame.Rect(r.x + 14, r.centery - 22, 44, 44), DISPLAY_MODE_ICONS[m], th, accent=th["accent"] if active else th["accent2"], icon_size=26)
            draw_text(surf, fm.current(16, bold=True), DISPLAY_MODE_LABELS[m], (r.x + 70, r.y + 18), th["text"])
            draw_text(surf, fm.current(12), DISPLAY_MODE_DESCS[m], (r.x + 70, r.y + 43), th["accent2"] if active else th["muted"])
            if active:
                ck = load_rpg_icon("checkmark", 18)
                if ck is not None:
                    surf.blit(ck, (r.right - 28, r.y + 12))

        # Строка разрешения экрана
        res_r = pygame.Rect(WORK_X, 232, WORK_W, 68)
        draw_round_panel(surf, res_r, fill=_blend(th["bg"], th["panel"], 0.42), border=th["border"], radius=12, width=1, shadow=False)
        _draw_icon_badge(surf, pygame.Rect(res_r.x + 14, res_r.y + 13, 42, 42), "image_dimensions", th, accent=th["accent2"], icon_size=24)
        draw_text(surf, fm.current(16, bold=True), "Разрешение экрана", (res_r.x + 70, res_r.y + 15), th["text"])
        draw_text(surf, fm.current(12), "«Авто» подбирается под монитор; холст игры всегда 1280×720.", (res_r.x + 70, res_r.y + 40), th["muted"])
        res_btn = next((b for b in self.body_buttons if b.id == "graphics_resolution"), None)
        if res_btn is not None:
            if self.app.settings.get("resolution_auto", True):
                rw, rh = self.app.auto_resolution(mode)
                res_btn.text = f"Авто: {rw} × {rh}  ▼"
            else:
                raw = self.app.settings.get("resolution", [1280, 720])
                res_btn.text = f"{int(raw[0])} × {int(raw[1])}  ▼"
            res_btn.draw(surf, self.app, hovered=(not any_dd) and res_btn.contains((mx, my)))

        # Строка лимита FPS с настоящим выпадающим списком + шаговыми кнопками −/+
        fps_r = pygame.Rect(WORK_X, 312, WORK_W, 68)
        draw_round_panel(surf, fps_r, fill=_blend(th["bg"], th["panel"], 0.42), border=th["border"], radius=12, width=1, shadow=False)
        _draw_icon_badge(surf, pygame.Rect(fps_r.x + 14, fps_r.y + 13, 42, 42), "clock", th, accent=th["accent2"], icon_size=24)
        draw_text(surf, fm.current(16, bold=True), "Ограничение FPS", (fps_r.x + 70, fps_r.y + 15), th["text"])
        draw_text(surf, fm.current(12), "Выбери пресет из выпадающего списка или шагай «− / +».", (fps_r.x + 70, fps_r.y + 40), th["muted"])
        for bid in ("graphics_fps_prev", "graphics_fps_next"):
            b = next((x for x in self.body_buttons if x.id == bid), None)
            if b is not None:
                b.draw(surf, self.app, hovered=(not any_dd) and b.contains((mx, my)))

        # Сетка 2×2 тумблеров
        hw_on = bool(self.app.settings.get("hw_accel", True))
        if getattr(self.app, "_scaled_active", False):
            hw_desc = "Активен GPU-рендерер SDL2 (SCALED)."
        elif hw_on:
            hw_desc = "Включён; на этом драйвере CPU fallback."
        else:
            hw_desc = "Выключен: программный вывод на CPU."
        grid_items = [
            ("graphics_vsync", "Вертикальная синхронизация", "Убирает разрывы картинки в движении", "arrow_refresh", bool(self.app.settings.get("vsync", False))),
            ("graphics_hw_accel", "Аппаратный вывод (GPU)", hw_desc, "computer", hw_on),
            ("graphics_smooth_scaling", "Сглаживание масштаба", "Пиксельно (чётко) или плавно (мягче)", "glow", bool(self.app.settings.get("smooth_scaling", False))),
            ("graphics_show_fps", "Счётчик FPS на экране", "Отображает кадры/с поверх меню и боя", "progress_bar", bool(self.app.settings.get("show_fps", False))),
        ]
        for idx, (bid, title, desc, ic_name, on) in enumerate(grid_items):
            b = next((x for x in self.body_buttons if x.id == bid), None)
            if b is None:
                continue
            r = b.rect
            hov = (not any_dd) and b.contains((mx, my))
            draw_round_panel(
                surf, r,
                fill=th["panel_hover"] if hov else _blend(th["bg"], th["panel"], 0.42),
                border=th["accent"] if on else (th["accent2"] if hov else th["border"]),
                radius=12, width=2 if hov else 1, shadow=False,
            )
            _draw_icon_badge(surf, pygame.Rect(r.x + 14, r.y + 14, 40, 40), ic_name, th, accent=th["accent"] if on else th["muted"], icon_size=24)
            draw_text(surf, fit_font(fm, title, 15, r.w - 82, bold=True), title, (r.x + 66, r.y + 16), th["text"])
            draw_text(surf, fit_font(fm, desc, 12, r.w - 82), desc, (r.x + 66, r.y + 40), th["muted"])
            _draw_toggle_pill(surf, pygame.Rect(r.x + 16, r.bottom - 40, r.w - 32, 32), on, th, fm, hovered=hov)

        for dd in self.dropdowns:
            dd.draw(surf, self.app)

        # Подсказка внизу
        desktop = self.app._desktop_size(fallback=self.app.screen.get_size())
        note_r = pygame.Rect(WORK_X, 624, WORK_W, 54)
        draw_round_panel(surf, note_r, fill=_blend(th["bg"], th["accent2"], 0.10), border=_blend(th["border"], th["accent2"], 0.45), radius=10, width=1, shadow=False)
        iic = load_rpg_icon("information", 22)
        if iic is not None:
            surf.blit(iic, iic.get_rect(midleft=(note_r.x + 14, note_r.centery)))
        draw_text_lines(
            surf, fm.current(12),
            f"Рабочий стол: {desktop[0]}×{desktop[1]} (используется в режиме «Без рамки»). F11 мгновенно переключает оконный / на весь экран.",
            (note_r.x + 46, note_r.y + 18), note_r.w - 60, color=th["text"], line_height=16, max_lines=2,
        )

    # --- Вкладка 4: Тема ----------------------------------------
    def _draw_theme_tab(self, surf: pygame.Surface, th: dict, fm) -> None:
        mx, my = self.app.input.mouse_pos
        any_dd = any(d.is_open for d in self.dropdowns)
        cur_tid = self.app.settings.get("ui_theme", "bar")

        draw_text(surf, fm.current(13, bold=True), "ЦВЕТОВАЯ ТЕМА ИНТЕРФЕЙСА", (WORK_X + 2, 117), th["accent2"])
        for tid in UI_THEMES:
            b = next((x for x in self.body_buttons if x.id == f"theme_{tid}"), None)
            if b is None:
                continue
            meta = UI_THEMES[tid]
            active = cur_tid == tid
            hov = (not any_dd) and b.contains((mx, my))
            r = b.rect
            draw_round_panel(
                surf, r,
                fill=meta["panel_hover"] if hov else meta["panel"],
                border=meta["accent"] if active else (meta["accent2"] if hov else meta["border"]),
                radius=12, width=3 if active else 1, shadow=active,
            )
            # Мини-палитра из 4 цветов темы:
            for si, skey in enumerate(("bg", "border", "accent", "accent2")):
                sw = pygame.Rect(r.x + 16 + si * 28, r.centery - 14, 22, 28)
                pygame.draw.rect(surf, meta[skey], sw, border_radius=6)
                pygame.draw.rect(surf, (255, 255, 255) if si == 2 and active else meta["bg"], sw, width=1, border_radius=6)
            draw_text(surf, fit_font(fm, meta["name"], 16, r.w - 180, bold=True), meta["name"], (r.x + 140, r.y + 20), meta["text"])
            draw_text(surf, fm.current(11), "Активная тема" if active else "Нажми, чтобы применить", (r.x + 140, r.y + 46), meta["accent2"] if active else meta["muted"])
            if active:
                ck = load_rpg_icon("checkmark", 22)
                if ck is not None:
                    surf.blit(ck, ck.get_rect(midright=(r.right - 16, r.centery)))

        # Карточка выбора шрифта (выпадающий список!)
        font_card = pygame.Rect(WORK_X, 338, 449, 108)
        draw_round_panel(surf, font_card, fill=_blend(th["bg"], th["panel"], 0.42), border=th["border"], radius=12, width=1, shadow=False)
        fic = load_rpg_icon("font", 22)
        if fic is not None:
            surf.blit(fic, (font_card.x + 18, font_card.y + 14))
        draw_text(surf, fm.current(15, bold=True), "Шрифт интерфейса", (font_card.x + 48, font_card.y + 14), th["text"])
        cur_fid = self.app.settings.get("font_id", "pixeloid")
        f_desc = FONT_OPTIONS.get(cur_fid, FONT_OPTIONS["pixeloid"]).get("desc", "")
        draw_text(surf, fit_font(fm, f_desc, 11, font_card.w - 64), f_desc, (font_card.x + 48, font_card.y + 37), th["muted"])

        # Карточка курсора: тумблер + выпадающий список масштаба
        cur_btn = next((b for b in self.body_buttons if b.id == "tg_custom_cursor"), None)
        cur_card = pygame.Rect(WORK_X + 465, 338, 449, 108)
        cur_on = bool(self.app.settings.get("custom_cursor", True))
        cur_hov = (not any_dd) and cur_btn is not None and cur_btn.contains((mx, my))
        draw_round_panel(surf, cur_card, fill=th["panel_hover"] if cur_hov else _blend(th["bg"], th["panel"], 0.42), border=th["accent2"] if cur_hov else th["border"], radius=12, width=2 if cur_hov else 1, shadow=False)
        cic = load_rpg_icon("cursor", 22)
        if cic is not None:
            surf.blit(cic, (cur_card.x + 18, cur_card.y + 16))
        draw_text(surf, fm.current(15, bold=True), "Курсор из пака", (cur_card.x + 48, cur_card.y + 17), th["text"])
        _draw_toggle_pill(surf, pygame.Rect(cur_card.right - 134, cur_card.y + 8, 118, 36), cur_on, th, fm, hovered=cur_hov)

        for dd in self.dropdowns:
            dd.draw(surf, self.app)

        # Живое превью темы и шрифта с мини-HUD
        prev = pygame.Rect(WORK_X, 464, WORK_W, 214)
        draw_round_panel(surf, prev, fill=th["bg"], border=th["accent"], radius=14, width=2, shadow=True)
        tic = load_rpg_icon("eye_show", 24)
        if tic is not None:
            surf.blit(tic, (prev.x + 18, prev.y + 15))
        draw_text(surf, fm.current(13, bold=True), "ЖИВОЕ ПРЕВЬЮ ШРИФТА И ТЕМЫ", (prev.x + 48, prev.y + 19), th["accent2"])

        cur_fname = FONT_OPTIONS.get(cur_fid, FONT_OPTIONS["pixeloid"])["name"]
        badge_f = fm.current(12, bold=True)
        bt = f"{UI_THEMES.get(cur_tid, UI_THEMES['bar'])['name']} · {cur_fname}"
        bw = badge_f.size(bt)[0] + 20
        br = pygame.Rect(prev.right - bw - 16, prev.y + 14, bw, 26)
        pygame.draw.rect(surf, th["panel"], br, border_radius=8)
        pygame.draw.rect(surf, th["border"], br, width=1, border_radius=8)
        draw_text(surf, badge_f, bt, br.center, th["accent"], anchor="center")

        sample1 = "Сергей сказал «А ты лох пузатый», а димас ботяра ответил «окакъ»!"
        draw_text(surf, fit_font(fm, sample1, 20, prev.w - 40, bold=True), sample1, (prev.x + 20, prev.y + 56), th["text"])
        sample2 = "Ёлки, мёд и цыбульки — проверка кириллицы: Ё, Й, Щ, Ъ, Ы, Э, Ю, Я."
        draw_text(surf, fit_font(fm, sample2, 16, prev.w - 40), sample2, (prev.x + 20, prev.y + 92), th["muted"])

        # Мини-макет HUD внизу превью, чтобы видеть цвета в деле:
        mini = pygame.Rect(prev.x + 20, prev.y + 132, prev.w - 40, 64)
        draw_round_panel(surf, mini, fill=th["panel"], border=th["border"], radius=10, width=1, shadow=False)
        # Мини-HP и мини-мана
        hp_w = 240
        pygame.draw.rect(surf, th["bg"], (mini.x + 16, mini.y + 15, hp_w, 14), border_radius=7)
        pulse = 0.72 + 0.08 * math.sin(self.time * 2.4)
        pygame.draw.rect(surf, th["accent"], (mini.x + 16, mini.y + 15, int(hp_w * pulse), 14), border_radius=7)
        pygame.draw.rect(surf, th["bg"], (mini.x + 16, mini.y + 37, hp_w, 12), border_radius=6)
        pygame.draw.rect(surf, th["accent2"], (mini.x + 16, mini.y + 37, int(hp_w * 0.64), 12), border_radius=6)
        draw_text(surf, fm.current(11, bold=True), "HP · МАНА", (mini.x + hp_w + 30, mini.centery), th["muted"], anchor="midleft")
        # Мини-кнопки в стиле текущей темы
        mb1 = pygame.Rect(mini.right - 290, mini.y + 14, 134, 36)
        mb2 = pygame.Rect(mini.right - 146, mini.y + 14, 130, 36)
        draw_round_panel(surf, mb1, fill=th["accent"], border=th["border"], radius=8, width=1, shadow=False)
        draw_text(surf, fm.current(13, bold=True), "Играть!", mb1.center, (20, 22, 34), anchor="center")
        draw_round_panel(surf, mb2, fill=th["panel_hover"], border=th["accent2"], radius=8, width=1, shadow=False)
        draw_text(surf, fm.current(13, bold=True), "В бар", mb2.center, th["text"], anchor="center")
