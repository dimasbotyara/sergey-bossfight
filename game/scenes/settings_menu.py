# -*- coding: utf-8 -*-
"""Экран настроек и переназначения управления (полностью на русском, привязки по скан-кодам)."""
from __future__ import annotations

import pygame

from game.core.config import FONT_OPTIONS, UI_THEMES
from game.core.display import resolution_options
from game.core.input_state import InputState
from game.core.utils import draw_bar, draw_round_panel, draw_text, draw_text_lines
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons, fit_font
from game.scenes.common import BaseScene, draw_bg
from game.ui.difficulty import DifficultyOverlay
from game.ui.resolution import ResolutionOverlay

ACTION_LABELS = [
    ("up", "Движение вверх"),
    ("down", "Движение вниз"),
    ("left", "Движение влево"),
    ("right", "Движение вправо"),
    ("dash", "Рывок (неуязвимость)"),
    ("attack", "Выстрел маной"),
    ("slash", "Клинок (отражает)"),
    ("parry", "Парирование"),
    ("shield", "Щит (20 маны)"),
    ("blink", "Блинк (12 маны)"),
    ("ult", "Фембой-ульта"),
]

TAB_NAMES = ["Звук", "Управление", "Геймплей", "Графика", "Тема и шрифт"]
DISPLAY_MODE_LABELS = {
    "windowed": "Оконный",
    "fullscreen": "На весь экран",
    "borderless": "Оконный без рамки",
}
FPS_OPTIONS = (30, 45, 60, 75, 90, 120, 144, 165, 240, 0)


class SettingsScene(BaseScene):
    name = "settings"

    def __init__(self, app, on_back=None, from_battle: bool = False) -> None:
        super().__init__(app, title="Настройки и управление", on_back=on_back)
        self.from_battle = from_battle
        self.difficulty_overlay = None
        self.resolution_overlay = None
        self.esc_to_back = False   # Esc обрабатываем сами: сначала отменяет прослушивание клавиши, потом выходит!
        self.tab = 1 if from_battle else 0   # Из паузы боя — сразу клавиши, из меню — вкладка «Звук».
        self.tab_buttons: list[Button] = []
        self.body_buttons: list[Button] = []
        self.listening: tuple[str, int] | None = None   # (action, slot) или None
        self.listen_delay = 0.0
        self.notice_msg = ""
        self.notice_t = 0.0
        self._vol_buttons: dict[str, list[Button]] = {}

        for i, nm in enumerate(TAB_NAMES):
            btn = Button((186 + i * 211, 78, 204, 44), nm, self._make_tab_cb(i), style="normal", font_size=15,
                         button_id=f"set_tab_{i}")
            self.tab_buttons.append(btn)
        self.back_btn.rect = pygame.Rect(18, 78, 158, 44)
        self.back_btn.text = "← Назад"
        self._rebuild_body()

    # ------------------------------------------------------------------
    def enter(self) -> None:
        if not self.from_battle:
            # В главном меню/из обычного меню — строго Sketchbook; поверх паузы боя музыка боя остаётся на паузе!
            self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        self.listening = None

    def _make_tab_cb(self, idx: int):
        def _cb():
            self.tab = idx
            self.listening = None
            self.app.sounds.play_synth("ui_tab", volume=0.8)
            self._rebuild_body()
        return _cb

    def _flash(self, msg: str) -> None:
        self.notice_msg = msg
        self.notice_t = 3.5

    # ------------------------------------------------------------------
    def _rebuild_body(self) -> None:
        self.body_buttons = []
        self._vol_buttons = {}
        fm = self.app.fonts
        st = self.app.settings

        if self.tab == 0:
            # Громкости: ползунки с кнопками − и + (координаты совпадают с _draw_sound_tab!):
            vols = [
                ("master_volume", "Общая громкость"),
                ("music_volume", "Громкость музыки (.ogg)"),
                ("sfx_volume", "Звуковые эффекты"),
                ("meme_volume", "Мем-звуки (80 шт.)"),
                ("ui_volume", "Звуки интерфейса"),
                ("video_volume", "Громкость видео в музеях"),
            ]
            for i, (key, _label) in enumerate(vols):
                y = 150 + i * 76
                minus = Button((590, y + 13, 40, 40), "−", self._vol_cb(key, -0.1), style="dark", font_size=24,
                               button_id=f"vol_{key}_minus")
                plus = Button((980, y + 13, 40, 40), "+", self._vol_cb(key, +0.1), style="dark", font_size=24,
                              button_id=f"vol_{key}_plus")
                test = Button((1032, y + 13, 204, 40), "Проверить", self._test_sound_cb(key), style="normal", font_size=15,
                              button_id=f"vol_{key}_test")
                self.body_buttons.extend([minus, plus, test])

        elif self.tab == 1:
            # 11 действий × 2 слота биндов: начинаем на y=158 (под заголовками колонок на y=132 и ниже вкладок на y<=122!):
            for i, (act, _label) in enumerate(ACTION_LABELS):
                y = 158 + i * 42
                b1 = Button((292, y + 2, 226, 34), "", self._listen_cb(act, 0), style="normal", font_size=13,
                            button_id=f"bind_{act}_0")
                b2 = Button((532, y + 2, 226, 34), "", self._listen_cb(act, 1), style="normal", font_size=13,
                            button_id=f"bind_{act}_1")
                self.body_buttons.extend([b1, b2])
            reset_b = Button((786, 524, 458, 48), "Сброс на стандарт (WASD / ЦФЫВ)", self._reset_bindings,
                             style="danger", font_size=15, button_id="bind_reset_all")
            self.body_buttons.append(reset_b)
            self._refresh_binding_labels()

        elif self.tab == 2:
            rows = [
                ("difficulty", "Сложность босса", ["story", "easy", "normal", "hard", "nightmare"], ["Прогулка", "Легко", "Обычная", "Хардкор", "Кошмар"]),
                ("show_subtitles", "Субтитры песни EN/RU (Фам Суль)", [True, False], ["Включены", "Выключены"]),
                ("show_damage_numbers", "Цифры урона над Сергеем", [True, False], ["Показываются", "Скрыты"]),
                ("reduce_flashes", "Меньше вспышек (мягкий режим)", [True, False], ["Включено (бережно)", "Стандартные"]),
                ("sergey_background", "Спрайты Сергея", [True, False], ["С фоном", "Вырезанные"]),
            ]
            for i, (key, _label, vals, _names) in enumerate(rows):
                y = 150 + i * 70
                btn = Button((660, y + 6, 280, 46), "", (self._open_difficulty if key == "difficulty" else self._cycle_setting_cb(key, vals)), style="primary" if i == 0 else "normal",
                             font_size=16, button_id=f"gameplay_{key}")
                self.body_buttons.append(btn)
            # Размер субтитров — на строке СУБТИТРОВ (y=226, строка i=1: y=220), частота тиктоков — на строке ТикТок (y=436, строка i=4):
            b_sub = Button((960, 226, 272, 46), "Размер субтитров", self._sub_size_cycle, style="normal", font_size=15,
                           button_id="gameplay_sub_size")
            b_tik = Button((960, 506, 272, 46), "Частота тиктоков", self._tiktok_int_cb, style="normal", font_size=15,
                           button_id="gameplay_tik_int")
            self.body_buttons.extend([b_sub, b_tik])

        elif self.tab == 3:
            # Выбор режима окна (разрешение холста игры при этом остаётся 1280×720):
            for i, mode in enumerate(("windowed", "fullscreen", "borderless")):
                self.body_buttons.append(Button(
                    (36 + i * 408, 166, 392, 56), DISPLAY_MODE_LABELS[mode],
                    self._display_mode_cb(mode), style="normal", font_size=17,
                    button_id=f"graphics_mode_{mode}"))
            self.body_buttons.extend([
                Button((842, 235, 368, 42), "", self._open_resolution, style="normal", font_size=16,
                       button_id="graphics_resolution"),
                Button((824, 297, 52, 42), "−", self._fps_cycle_cb(-1), style="dark", font_size=21,
                       button_id="graphics_fps_prev"),
                Button((1110, 297, 52, 42), "+", self._fps_cycle_cb(1), style="dark", font_size=21,
                       button_id="graphics_fps_next"),
                Button((842, 359, 368, 42), "", self._vsync_toggle_cb, style="normal", font_size=16,
                       button_id="graphics_vsync"),
                Button((842, 421, 368, 42), "", self._hw_accel_toggle_cb, style="normal", font_size=16,
                       button_id="graphics_hw_accel"),
                Button((842, 483, 368, 42), "", self._smooth_scaling_toggle_cb, style="normal", font_size=16,
                       button_id="graphics_smooth_scaling"),
                Button((842, 545, 368, 42), "", self._simple_toggle_cb("show_fps"), style="normal", font_size=16,
                       button_id="graphics_show_fps"),
            ])

        elif self.tab == 4:
            # 4 цветовые темы интерфейса:
            for i, tid in enumerate(list(UI_THEMES.keys())):
                b = Button((34 + i * 304, 156, 292, 54), UI_THEMES[tid]["name"], self._theme_cb(tid), style="normal",
                           font_size=17, button_id=f"theme_{tid}")
                self.body_buttons.append(b)
            # Варианты шрифта (в ряд, как и 4 темы выше):
            for i, fid in enumerate(list(FONT_OPTIONS.keys())):
                b = Button((34 + i * 304, 260, 292, 54), FONT_OPTIONS[fid]["name"], self._font_cb(fid), style="normal",
                           font_size=16, button_id=f"font_{fid}")
                self.body_buttons.append(b)
            # Настройки указателя мыши остаются рядом с темами:
            self.body_buttons.append(Button((34, 440, 390, 50), "", self._simple_toggle_cb("custom_cursor"), style="dark",
                                            font_size=16, button_id="tg_custom_cursor"))
            self.body_buttons.append(Button((446, 440, 390, 50), "Масштаб курсора 1.0× → 1.5×", self._cursor_scale_cb, style="dark",
                                            font_size=16, button_id="tg_cursor_scale"))

    def _desktop_sizes(self) -> list[tuple[int, int]]:
        """Размеры мониторов (первый — основной)."""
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
        """Обычные размеры + разрешения мониторов; текущий custom size тоже не теряется."""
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
            self.app, self._available_resolutions(), self._desktop_sizes()[0], self._pick_resolution)

    def _pick_resolution(self, size: tuple[int, int] | None) -> None:
        """`None` — «Авто по экрану»."""
        st = self.app.settings
        st.data["resolution_auto"] = size is None
        if size is not None:
            st.data["resolution"] = list(size)
        st.save()
        mode = st.get("display_mode", "windowed")
        if mode == "borderless":
            self._flash("Запомнил. Сработает в оконном режиме или на весь экран — без рамки всегда весь монитор.")
        elif not self.app.apply_display_settings():
            self._flash("Не удалось применить разрешение — попробуй другое.")
        elif size is None:
            w, h = self.app.auto_resolution(mode)
            self._flash(f"Разрешение: авто по экрану ({w}×{h}).")
        else:
            self._flash(f"Разрешение окна: {size[0]}×{size[1]}")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _fps_cycle_cb(self, direction: int):
        def _run():
            cur = int(self.app.settings.get("fps_limit", 0))
            try:
                idx = FPS_OPTIONS.index(cur)
            except ValueError:
                idx = FPS_OPTIONS.index(0)
            nxt = FPS_OPTIONS[(idx + direction) % len(FPS_OPTIONS)]
            self.app.settings.set("fps_limit", nxt)
            label = "без лимита" if nxt == 0 else f"{nxt} FPS"
            self._flash(f"Ограничение частоты кадров: {label}")
            self.app.sounds.play_synth("ui_toggle", volume=0.8)
        return _run

    def _vsync_toggle_cb(self) -> None:
        nxt = not bool(self.app.settings.get("vsync", False))
        self.app.settings.set("vsync", nxt)
        self.app.apply_display_settings()
        self._flash(f"Вертикальная синхронизация (VSync): {'ВКЛ' if nxt else 'ВЫКЛ'}")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _hw_accel_toggle_cb(self) -> None:
        nxt = not bool(self.app.settings.get("hw_accel", True))
        self.app.settings.set("hw_accel", nxt)
        self.app.apply_display_settings()
        mode_txt = "ВКЛ (GPU/SDL2)" if nxt else "ВЫКЛ (CPU)"
        self._flash(f"Аппаратный вывод: {mode_txt}")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _smooth_scaling_toggle_cb(self) -> None:
        nxt = not bool(self.app.settings.get("smooth_scaling", False))
        self.app.settings.set("smooth_scaling", nxt)
        if getattr(self.app, "_scaled_active", False):
            self.app.apply_display_settings()
        self.app.sounds.play_synth("ui_toggle", volume=0.85)

    def _open_difficulty(self):
        self.difficulty_overlay = DifficultyOverlay(self.app)

    # --- Колбеки кнопок -------------------------------------------------
    def _vol_cb(self, key: str, delta: float):
        def _run():
            self.app.settings.adjust(key, delta, 0.0, 1.0)
            self.app.music._apply_volume()
            self.app.sounds.play_synth("ui_hover", volume=0.6)
        return _run

    def _test_sound_cb(self, key: str):
        def _run():
            if key == "music_volume":
                self._flash("Громкость музыки уже регулирует трек, который играет сейчас!")
            elif key in ("master_volume", "sfx_volume"):
                self.app.sounds.play_synth("hit_mana", volume=0.9)
            elif key == "meme_volume":
                self.app.sounds.play_meme("correct", volume=0.9, cooldown=0.0)
            elif key == "video_volume":
                self._flash("Громкость видео настраивается в режиме мем-звуков или плеера.")
            else:
                self.app.sounds.play_synth("ui_click", volume=1.0)
        return _run

    def _listen_cb(self, act: str, slot: int):
        def _run():
            self.listening = (act, slot)
            self.listen_delay = 0.2
            self.app.sounds.play_synth("ui_click", volume=0.8)
            self._flash(f"Назначаем «{dict(ACTION_LABELS)[act]}» ({'основная' if slot == 0 else 'доп.'} клавиша) — нажмите клавишу или кнопку мыши! Esc — отмена.")
            self._refresh_binding_labels()
        return _run

    def _reset_bindings(self) -> None:
        self.app.settings.reset_bindings()
        self.listening = None
        self._refresh_binding_labels()
        self._flash("Управление сброшено: WASD / стрелки (работает и на ЦФЫВ!), R — парирование, Q — щит, E — блинк, F — фембой.")

    def _refresh_binding_labels(self) -> None:
        if self.tab != 1:
            return
        bl = self.app.settings.bindings
        for i, (act, _lbl) in enumerate(ACTION_LABELS):
            b1, b2 = self.body_buttons[i * 2], self.body_buttons[i * 2 + 1]
            if self.listening == (act, 0):
                b1.text = "Нажмите клавишу…"
            else:
                lst = bl.get(act) or []
                b1.text = InputState.describe_binding(lst[0], compact=False) if len(lst) > 0 else "— не назначено —"
            if self.listening == (act, 1):
                b2.text = "Нажмите клавишу…"
            else:
                lst = bl.get(act) or []
                b2.text = InputState.describe_binding(lst[1], compact=False) if len(lst) > 1 else "+ вторую клавишу"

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

    def _sub_size_cycle(self) -> None:
        cur = float(self.app.settings.get("subtitle_size", 1.0))
        nxt = round(cur + 0.25, 2)
        if nxt > 1.4:
            nxt = 0.8
        self.app.settings.set("subtitle_size", nxt)
        self._flash(f"Размер субтитров: ×{nxt:.2f}")

    def _tiktok_int_cb(self) -> None:
        cur = float(self.app.settings.get("tiktok_intensity", 1.0))
        nxt = round(cur + 0.5, 2)
        if nxt > 2.5:
            nxt = 0.5
        self.app.settings.set("tiktok_intensity", nxt)
        self._flash(f"Частота ТикТок-вторжений: ×{nxt:.1f}")

    def _theme_cb(self, tid: str):
        def _run():
            self.app.settings.set("ui_theme", tid)
            self.app.sounds.play_synth("ui_toggle", volume=0.9)
            self._flash(f"Тема изменена: {UI_THEMES[tid]['name']}")
        return _run

    def _font_cb(self, fid: str):
        def _run():
            self.app.settings.set("font_id", fid)
            self.app.sounds.play_synth("ui_toggle", volume=0.9)
            self._flash(f"Шрифт выбран: {FONT_OPTIONS[fid]['name']}")
        return _run

    def _simple_toggle_cb(self, key: str):
        def _run():
            v = not bool(self.app.settings.get(key, True))
            self.app.settings.set(key, v)
            self.app.sounds.play_synth("ui_toggle", volume=0.85)
        return _run

    def _cursor_scale_cb(self) -> None:
        cur = float(self.app.settings.get("cursor_scale", 1.0))
        nxt = round(cur + 0.25, 2)
        if nxt > 2.0:
            nxt = 1.0
        self.app.settings.set("cursor_scale", nxt)

    # ------------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.notice_t = max(0.0, self.notice_t - dt)

        if self.difficulty_overlay is not None:
            self.difficulty_overlay.update(inp)
            if self.difficulty_overlay.closed:
                self.difficulty_overlay = None
            return
        if self.resolution_overlay is not None:
            self.resolution_overlay.update(inp)
            if self.resolution_overlay.closed:
                self.resolution_overlay = None
            return
        handle_buttons(self.tab_buttons, self.app)
        if self.listening is not None:
            # Во время прослушивания клавиши не пропускаем клики в другие кнопки!
            if inp.esc_pressed() and self.listen_delay < 0.05:
                self.listening = None
                self._refresh_binding_labels()
                self._flash("Назначение отменено.")
            elif self.listen_delay <= 0:
                self._capture_rebind_input(inp)
            else:
                self.listen_delay -= dt
            self.back_btn.rect = pygame.Rect(18, 78, 158, 44)
            return

        handle_buttons(self.body_buttons, self.app)
        handle_buttons([self.back_btn], self.app)
        if self.tab == 1:
            self._refresh_binding_labels()
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def _capture_rebind_input(self, inp) -> None:
        assert self.listening is not None
        act, slot = self.listening
        bl = self.app.settings.bindings.setdefault(act, [])
        # 1) Клавиши клавиатуры из свежих событий `key_presses` (содержат (key, scancode, unicode)):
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
            self._flash(f"Готово! Теперь «{dict(ACTION_LABELS)[act]}» привязано к {InputState.describe_binding(new_b)} — работает и в русской раскладке!")
            return
        # 2) Кнопки мыши из `pressed_mouse`:
        for mb in sorted(inp.pressed_mouse):
            new_b = {"kind": "mouse", "button": int(mb)}
            while len(bl) <= slot:
                bl.append(dict(new_b))
            bl[slot] = new_b
            self.app.settings.save()
            self.app.sounds.play_synth("ui_toggle", volume=0.95)
            self.listening = None
            self._refresh_binding_labels()
            self._flash(f"Кнопка мыши назначена на «{dict(ACTION_LABELS)[act]}»: {InputState.describe_binding(new_b)}")
            return

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts

        draw_round_panel(surf, (14, 8, 1252, 58), fill=th["panel"], border=th["accent"], radius=14, width=2, shadow=True)
        draw_text(surf, fm.get("pixeloid_bold", 28), "Настройки и управление", (24, 20), th["text"])
        if self.from_battle:
            draw_text(surf, fm.current(14), "Бой на паузе — часы музыки, босса и битов стоят!", (1256, 30), (255, 214, 132), anchor="topright")
        else:
            draw_text(surf, fm.current(14), "Звучит Sketchbook из пака (только .ogg)", (1256, 30), (255, 196, 236), anchor="topright")

        for i, tb in enumerate(self.tab_buttons):
            tb.style = "primary" if i == self.tab else "normal"
        draw_buttons(surf, self.tab_buttons, self.app)

        if self.tab == 0:
            self._draw_sound_tab(surf, th, fm)
        elif self.tab == 1:
            self._draw_controls_tab(surf, th, fm)
        elif self.tab == 2:
            self._draw_gameplay_tab(surf, th, fm)
        elif self.tab == 3:
            self._draw_graphics_tab(surf, th, fm)
        else:
            self._draw_theme_tab(surf, th, fm)

        # Кнопку «← Назад» рисуем поверх фона, но не затирая левые карточки вкладки «Управление»:
        self.back_btn.draw(surf, self.app, hovered=self.back_btn.contains(self.app.input.mouse_pos))
        # В строке «Движение влево» (индекс 2, y=226) кнопка «Назад» на x=18 не попадает — но мы переставили её на y=78!
        if self.notice_t > 0:
            nr = pygame.Rect(176, 618 if self.tab != 1 else 638, 1080, 52)
            # Для вкладки «Управление» плашка не перекрывает нижние действия — рисуем в справа-внизу свободном окне или сверху под табами:
            if self.tab == 1:
                nr = pygame.Rect(786, 584, 458, 84)
            elif self.tab == 3:
                nr = pygame.Rect(176, 650, 1080, 52)
            draw_round_panel(surf, nr, fill=th["panel"], border=(255, 216, 110), radius=12, width=2, shadow=True)
            draw_text_lines(surf, fm.current(14), self.notice_msg, (nr.x + 12, nr.y + 10), nr.w - 24,
                            color=(255, 246, 210), line_height=20, max_lines=3)

        if self.difficulty_overlay is not None:
            self.difficulty_overlay.draw(surf)
        if self.resolution_overlay is not None:
            self.resolution_overlay.draw(surf)

    def _draw_sound_tab(self, surf, th, fm) -> None:
        vols = [
            ("master_volume", "Общая громкость"),
            ("music_volume", "Громкость музыки (.ogg)"),
            ("sfx_volume", "Звуковые эффекты"),
            ("meme_volume", "Мем-звуки (80 шт.)"),
            ("ui_volume", "Звуки интерфейса"),
            ("video_volume", "Громкость видео в музеях"),
        ]
        for i, (key, label) in enumerate(vols):
            y = 150 + i * 76
            draw_round_panel(surf, (32, y, 1220, 66), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=False)
            draw_text(surf, fm.current(18, bold=True), label, (54, y + 22), th["text"])
            val = float(self.app.settings.get(key, 0.8))
            draw_bar(surf, (640, y + 23, 330, 20), val, th["accent2"], (30, 34, 52), border=th["border"], radius=5)
            draw_text(surf, fm.current(14, bold=True), f"{int(round(val * 100))}%", (805, y + 33), (255, 255, 255), anchor="center", outline=2)
        draw_buttons(surf, self.body_buttons, self.app)
        draw_text(surf, fm.current(14), "Подсказка: общая громкость и громкость музыки сразу меняют звучание .ogg треков без перезапуска.",
                  (44, 626), (200, 224, 255))

    def _draw_controls_tab(self, surf, th, fm) -> None:
        # Заголовки колонок — строго на y=132 (между вкладками до y=122 и первой строкой кнопок на y=158):
        draw_text(surf, fit_font(fm, "Действие в бою", 13, 235, bold=True), "Действие в бою", (46, 132), (255, 214, 124))
        draw_text(surf, fit_font(fm, "Основная клавиша", 13, 220, bold=True), "Основная клавиша", (296, 132), (255, 214, 124))
        draw_text(surf, fit_font(fm, "Доп. (или мышь)", 13, 220, bold=True), "Доп. (или мышь)", (536, 132), (255, 214, 124))

        for i, (act, label) in enumerate(ACTION_LABELS):
            y = 158 + i * 42
            bg = th["panel_hover"] if self.listening and self.listening[0] == act else th["panel"]
            draw_round_panel(surf, (32, y, 734, 38), fill=bg, border=th["border"] if (self.listening and self.listening[0] == act) else (68, 80, 112), radius=9, width=1, shadow=False)
            draw_text(surf, fit_font(fm, label, 14, 232, bold=True), label, (46, y + 10), th["text"])
        draw_buttons(surf, self.body_buttons, self.app)

        # Правая информационная колонка — все строки читаются целиком, без многоточия и не перекрывая кнопку сброса:
        ip = pygame.Rect(786, 158, 458, 348)
        draw_round_panel(surf, ip, fill=th["panel"], border=(126, 222, 150), radius=14, width=2, shadow=True)
        t_ip = "Почему работает русская ЦФЫВ?"
        draw_text(surf, fit_font(fm, t_ip, 20, ip.w - 28, bold=True), t_ip, (ip.x + 14, ip.y + 12), (160, 255, 186))
        rules = (
            "Кликни по кнопке клавиши в таблице слева, а затем нажми физическую клавишу или кнопку мыши.\n"
            "Игра хранит скан-код клавиши (позицию на клавиатуре), а не её букву!\n"
            "Поэтому русская Ц Ф Ы В работает так же, как W A S D, и переключать язык не надо.\n"
            "Парирование R — рус. «К», щит Q — «Й», блинк E — «У», фембой F — «А», рывок — Пробел / Shift.\n"
            "Ещё в бою по скан-кодам: B — рулетка Фам Суль, V (рус. «М») — Влад, Esc — пауза."
        )
        draw_text_lines(surf, fm.current(13), rules, (ip.x + 14, ip.y + 48), ip.w - 28, color=(232, 242, 255), line_height=18, max_lines=15)

    def _draw_gameplay_tab(self, surf, th, fm) -> None:
        rows = [
            ("difficulty", "Сложность босса", ["story", "easy", "normal", "hard", "nightmare"], ["Прогулка", "Легко", "Обычная", "Хардкор", "Кошмар"]),
            ("show_subtitles", "Субтитры песни EN/RU (Фам Суль)", [True, False], ["Включены", "Выключены"]),
            ("show_damage_numbers", "Цифры урона над Сергеем", [True, False], ["Показываются", "Скрыты"]),
            ("reduce_flashes", "Меньше вспышек (мягкий режим)", [True, False], ["Включено (бережно)", "Стандартные"]),
            ("sergey_background", "Спрайты Сергея", [True, False], ["С фоном", "Вырезанные"]),
        ]
        for i, (key, label, vals, names) in enumerate(rows):
            y = 150 + i * 70
            draw_round_panel(surf, (32, y, 1220, 58), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
            draw_text(surf, fm.current(18, bold=True), label, (54, y + 17), th["text"])
            cur = self.app.settings.get(key)
            try:
                vname = names[vals.index(cur)]
            except ValueError:
                vname = str(cur)
            for b in self.body_buttons:
                if b.id == f"gameplay_{key}":
                    b.text = vname
                    b.rect = pygame.Rect(660, y + 6, 280, 46)
        draw_round_panel(surf, (32, 500, 1220, 58), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(18, bold=True), "Частота ТикТок-вторжений", (54, 517), th["text"])
        for b in self.body_buttons:
            if b.id == "gameplay_sub_size":
                b.text = f"Размер субтитров: ×{self.app.settings.get('subtitle_size', 1.0):.2f}"
            if b.id == "gameplay_tik_int":
                b.text = f"Частота тиктоков: ×{self.app.settings.get('tiktok_intensity', 1.0):.1f}"
        draw_buttons(surf, self.body_buttons, self.app)
        draw_text_lines(surf, fm.current(14), "Заметь: в мега-дропе DEMON'S-SHOT с 108.57 до ~123.5 секунды субтитры ВЫКЛЮЧАЮТСЯ полностью — это канонный инструментальный проигрыш!",
                       (44, 620), 1180, color=(255, 216, 240), line_height=20, max_lines=2)

    def _draw_graphics_tab(self, surf, th, fm) -> None:
        mode = self.app.settings.get("display_mode", "windowed")
        draw_text(surf, fm.current(17, bold=True), "Режим отображения", (36, 137), (255, 214, 124))
        for b in self.body_buttons:
            if b.id.startswith("graphics_mode_"):
                b.style = "primary" if b.id == f"graphics_mode_{mode}" else "normal"

        # Разрешение применяется к оконному и полноэкранному режимам; borderless всегда берёт desktop.
        draw_round_panel(surf, (32, 228, 1220, 56), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(16, bold=True), "Разрешение экрана", (54, 236), th["text"])
        draw_text(surf, fm.current(12), "«Авто» подбирает размер под твой монитор. Нажми кнопку, чтобы выбрать самому.",
                  (54, 259), th["muted"])
        button = next((b for b in self.body_buttons if b.id == "graphics_resolution"), None)
        if button is not None:
            if self.app.settings.get("resolution_auto", True):
                rw, rh = self.app.auto_resolution(mode)
                button.text = f"Авто: {rw} × {rh}  ▼"
            else:
                raw = self.app.settings.get("resolution", [1280, 720])
                button.text = f"{int(raw[0])} × {int(raw[1])}  ▼"

        draw_round_panel(surf, (32, 290, 1220, 56), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(16, bold=True), "Ограничение FPS", (54, 298), th["text"])
        draw_text(surf, fm.current(12), "0 — без лимита; частота измеряется по реальному циклу кадров.", (54, 321), th["muted"])
        cap = int(self.app.settings.get("fps_limit", 0))
        draw_text(surf, fm.current(17, bold=True), "Без лимита" if cap == 0 else f"{cap} FPS",
                  (993, 318), th["text"], anchor="center")

        draw_round_panel(surf, (32, 352, 1220, 56), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(16, bold=True), "Вертикальная синхронизация (VSync)", (54, 360), th["text"])
        draw_text(surf, fm.current(12), "Синхронизирует кадры с частотой монитора и убирает разрывы картинки.", (54, 383), th["muted"])

        draw_round_panel(surf, (32, 414, 1220, 56), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(16, bold=True), "Аппаратный вывод (GPU / SDL2)", (54, 422), th["text"])
        hw_on = bool(self.app.settings.get("hw_accel", True))
        if getattr(self.app, "_scaled_active", False):
            hw_sub = "Активен GPU-рендерер SDL2 (SCALED): масштабирование идёт на видеокарте."
        elif hw_on:
            hw_sub = "Включено; на текущем драйвере автоматически используется CPU fallback."
        else:
            hw_sub = "Выключено: используется программное масштабирование на CPU."
        draw_text(surf, fm.current(12), hw_sub, (54, 445), th["muted"])

        draw_round_panel(surf, (32, 476, 1220, 56), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(16, bold=True), "Фильтр масштабирования", (54, 484), th["text"])
        draw_text(surf, fm.current(12), "Пиксельное — чётче; плавное — мягче на больших разрешениях.", (54, 507), th["muted"])
        vsync_on = bool(self.app.settings.get("vsync", False))
        smooth = bool(self.app.settings.get("smooth_scaling", False))
        for b in self.body_buttons:
            if b.id == "graphics_vsync":
                b.text = f"VSync: {'ВКЛ' if vsync_on else 'ВЫКЛ'}"
                b.style = "primary" if vsync_on else "normal"
            elif b.id == "graphics_hw_accel":
                b.text = f"GPU-вывод: {'ВКЛ' if hw_on else 'ВЫКЛ'}"
                b.style = "primary" if hw_on else "normal"
            elif b.id == "graphics_smooth_scaling":
                b.text = f"Сглаживание: {'ВКЛ' if smooth else 'ВЫКЛ'}"
                b.style = "primary" if smooth else "normal"
            elif b.id == "graphics_show_fps":
                show = bool(self.app.settings.get("show_fps", False))
                b.text = f"Счётчик FPS: {'ВКЛ' if show else 'ВЫКЛ'}"
                b.style = "primary" if show else "normal"

        draw_round_panel(surf, (32, 538, 1220, 56), fill=th["panel"], border=th["border"], radius=11, width=1, shadow=False)
        draw_text(surf, fm.current(16, bold=True), "Счётчик производительности", (54, 546), th["text"])
        draw_text(surf, fm.current(12), "FPS рисуется поверх игры и меню; лимит кадров настраивается выше.", (54, 569), th["muted"])

        desktop = self.app._desktop_size(fallback=self.app.screen.get_size())
        note = (f"Без рамки использует размер рабочего стола: {desktop[0]}×{desktop[1]}. "
                "F11 переключает оконный / fullscreen; кнопки применяются сразу.")
        draw_text_lines(surf, fm.current(13), note, (44, 604), 1180, color=(200, 224, 255), line_height=18, max_lines=2)
        draw_buttons(surf, self.body_buttons, self.app)

    def _draw_theme_tab(self, surf, th, fm) -> None:
        draw_text(surf, fit_font(fm, "Цветовая тема меню и панелей:", 14, 700, bold=True), "Цветовая тема меню и панелей:", (34, 130), (255, 214, 124))
        draw_text(surf, fit_font(fm, "Шрифт интерфейса (у всех есть русские буквы!):", 14, 800, bold=True), "Шрифт интерфейса (у всех есть русские буквы!):", (34, 230), (255, 214, 124))
        for i, tid in enumerate(UI_THEMES.keys()):
            if i < len(self.body_buttons):
                self.body_buttons[i].style = "primary" if self.app.settings.get("ui_theme") == tid else "normal"
        for j, fid in enumerate(FONT_OPTIONS.keys()):
            idx = 4 + j
            if idx < len(self.body_buttons):
                self.body_buttons[idx].style = "primary" if self.app.settings.get("font_id") == fid else "normal"

        # Сначала обновляем подписи ВСЕХ кнопок, а потом рисуем их ОДИН раз (никаких двойных наложенных текстов на кнопках!):
        labels_map = {
            "tg_custom_cursor": f"Курсор из пака (220 шт.): {'ДА' if self.app.settings.get('custom_cursor') else 'НЕТ (системный)'}",
            "tg_cursor_scale": f"Масштаб курсора: ×{self.app.settings.get('cursor_scale', 1.0):.2f}",
        }
        for b in self.body_buttons:
            if b.id in labels_map:
                b.text = labels_map[b.id]
        draw_buttons(surf, self.body_buttons, self.app)

        sample_r = pygame.Rect(34, 514, 1210, 130)
        draw_round_panel(surf, sample_r, fill=th["panel"], border=th["accent"], radius=12, width=2, shadow=False)
        sample_t = "Пример текста: Сергей сказал «А ты лох пузатый», а димас ботяра ответил «окакъ»!"
        draw_text(surf, fit_font(fm, sample_t, 20, sample_r.w - 44, bold=True), sample_t, (sample_r.x + 22, sample_r.y + 22), th["text"])
        cur_fid = self.app.settings.get("font_id", "pixeloid")
        cur_fname = FONT_OPTIONS.get(cur_fid, FONT_OPTIONS["pixeloid"])["name"]
        sample_t2 = f"Ёлки, мёд и цыбульки — проверка букв Ё, Щ, Ъ, Ы и всей кириллицы ({cur_fname})."
        draw_text(surf, fit_font(fm, sample_t2, 17, sample_r.w - 44), sample_t2, (sample_r.x + 22, sample_r.y + 68), th["muted"])
