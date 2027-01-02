# -*- coding: utf-8 -*-
"""Главное меню «Сергей Боссфайт».

Музыка: строго `Sketchbook 2024-08-01_EXTENDED.ogg` через `music.start_menu_music()` — здесь, в настройках,
музеях и интро; меняется на трек босса ТОЛЬКО при входе в сам бой.
Секреты меню:
  * 20 кликов по стоящему Сергею (`menu_sergey_pokes`) -> `poke_20`;
  * печатание фирменного слова «окакъ» (скан-коды клавиш О-К-А-К-Ъ или англ. O-K-A-K-'[' — любая раскладка!) -> `okak_secret`.
"""
from __future__ import annotations

import math
import random
import string
import time

import pygame

from game.core.coin_rewards import red_coin_balance
from game.core.config import COIN_RED, DIFFICULTY_LABELS, MODE_ANYA, MODE_FAMSUL, asset
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.data.achievements import ACHIEVEMENT_DEFS
from game.data.codex_data import CODEX_LIST
from game.scenes.common import BaseScene, draw_bg
from game.ui.audio_setup import AudioSetupOverlay
from game.ui.blood_setup import BloodSetupOverlay
from game.ui.difficulty import DifficultyOverlay
from game.ui.font_setup import FontSetupOverlay
from game.ui.coin_reward import draw_coin_reward_breakdown, reward_title
from game.ui.modal_anim import draw_animated_panel, draw_modal_veil
from game.ui.museums_overlay import MuseumsOverlay
from game.ui.widgets import Button, Dropdown, current_theme, draw_buttons, fit_font, handle_buttons

SERGEY_POKE_STEMS = (
    "areyouserious", "shocked", "chill2", "nerd", "tryingnottolaugh",
    "sybau-shutyourbitchassup", "burgers", "ohhiunderstanditnow", "lasers",
)

# Мем-хомяк: assets/memes/хомяк.m4a -> готовый assets/generated/audio/memes/хомяк.ogg.
# На каждый клик по Сергею — 10% шанс; сыграл — 30 секунд иммунитета (даже если уйти
# из меню и вернуться: срок хранится в `app.session` абсолютным временем).
HAMSTER_MEME = "хомяк"
HAMSTER_CHANCE = 0.10
HAMSTER_IMMUNITY = 30.0

POKE_PHRASES = (
    "А ты лох пузатый!",
    "окакъ",
    "Ты чего меня тыкаешь, король нейронки?!",
    "Да не кликай по мне мышкой!",
    "Я сейчас Аню позову, честно!",
    "нейронка не заменит родителей",
    "ты хоть раз видел что бы с этой шутки хоть кто то смеяйца",
    "Чо за хуйня ебаня...",
    "кликаешь=лох",
)

# Блокировка «Свободного боя»: до прохождения Дня 3 сюжетки кнопка недоступна,
# имена компаньонов состоят из рандомных символов «?»/«#» (меняются раз в секунду),
# спрайты становятся полностью тёмными, а вместо анимации Фам Суль крутится
# анимация из «серой штуковины» (каждый кадр каждые 0.5 сек).
RANDOM_NAME_POOL = "?#"
SERYAG_FRAME_INTERVAL = 0.5   # интервал смены кадра «серой штуковины» (сек)
# В заблокированном состоянии имя и «шифр» — две части одной маскировки.
# Держим их одинаковой длины, чтобы маскировка не выдавала длину реального имени.
LOCKED_CIPHER_LENGTH = 12
FREE_BATTLE_LABEL = "Свободный бой"


def _strip_seryag_black_background(im: pygame.Surface) -> pygame.Surface:
    """Сделать чёрный фон JPEG «серой штуковины» прозрачным.

    Это не PNG с альфа-каналом, поэтому просто `convert_alpha()` не помогает:
    чёрный остаётся непрозрачным. JPEG также оставляет тёмные пиксели вокруг
    линий, поэтому порог не ровно по `(0, 0, 0)`, а плавный: фон исчезает, а
    антииалиас не превращается в чёрную обводку.
    """
    src = im.convert_alpha()
    try:
        import numpy as np

        rgb = pygame.surfarray.pixels3d(src).copy()
        old_alpha = pygame.surfarray.pixels_alpha(src).copy()
        # Уже прозрачный кадр не обрабатываем вторично (loader и кэш кадра
        # могут вызывать эту функцию повторно).
        if np.any(old_alpha < 255):
            return src
        lum = rgb.max(axis=2).astype(np.float32)
        alpha = np.clip((lum - 24.0) * (255.0 / 40.0), 0, 255).astype(np.uint8)
        rgb[alpha == 0] = 0
        rgb_view = pygame.surfarray.pixels3d(src)
        alpha_view = pygame.surfarray.pixels_alpha(src)
        rgb_view[:] = rgb
        alpha_view[:] = alpha
        del rgb_view, alpha_view
        return src
    except (ImportError, ValueError, pygame.error):
        # NumPy необязателен на старых CPU. Медленный, но надёжный fallback.
        out = pygame.Surface(src.get_size(), pygame.SRCALPHA)
        for y in range(src.get_height()):
            for x in range(src.get_width()):
                r, g, b, old_a = src.get_at((x, y))
                lum = max(r, g, b)
                a = int(max(0.0, min(255.0, (lum - 24.0) * (255.0 / 40.0))))
                a = a * old_a // 255
                out.set_at((x, y), (r, g, b, a) if a else (0, 0, 0, 0))
        return out


def _load_seryag_frames() -> list[pygame.Surface]:
    """Кэш кадров анимации из assets/серая-штуковина/*.jpg (по порядку filename)."""
    if getattr(_load_seryag_frames, "_cache", None) is not None:
        return _load_seryag_frames._cache
    folder = asset("серая-штуковина")
    frames: list[pygame.Surface] = []
    try:
        paths = sorted(folder.glob("*.jpg"), key=lambda p: _seryag_sort_key(p))
        for p in paths:
            try:
                im = pygame.image.load(str(p)).convert_alpha()
                frames.append(_strip_seryag_black_background(im))
            except pygame.error:
                continue
    except OSError:
        frames = []
    if not frames:
        # Фолбэк тоже прозрачный: отсутствие ассета не должно рисовать чёрный квадрат.
        s = pygame.Surface((64, 64), pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
        frames = [s]
    _load_seryag_frames._cache = frames
    return frames


def _seryag_sort_key(p):
    """Числовой ключ по filename (1.jpg, 2.jpg, ... 10.jpg)."""
    stem = p.stem
    try:
        return (0, int(stem))
    except ValueError:
        return (1, stem)


def _random_glyph_name(rng: random.Random, length: int = 3) -> str:
    """Рандомное имя из пула «?»/«#» заданной длины."""
    return "".join(rng.choice(RANDOM_NAME_POOL) for _ in range(length))


def _random_letters(rng: random.Random, length: int = 12) -> str:
    """Рандомный набор букв для текста «Свободный бой» в заблокированном состоянии."""
    return "".join(rng.choice(string.ascii_uppercase) for _ in range(length))


def fit_font_menu(fm, text: str, size: int, max_w: int, bold: bool = False):
    return fit_font(fm, text, size, max_w, bold=bold)


class MainMenuScene(BaseScene):
    name = "main_menu"

    def __init__(self, app) -> None:
        super().__init__(app, title="", on_back=None)
        self.esc_to_back = False
        self.rng = random.Random()
        # Отдельный генератор под «шансовые» мемы: тесты подменяют `self.rng` (фразы Сергея),
        # и он умеет только `choice` — бросок 10% не должен от него зависеть.
        self.chance_rng = random.Random()
        self.difficulty_overlay: DifficultyOverlay | None = None
        self.museums_overlay: MuseumsOverlay | None = None
        # Esc и кнопка закрытия не выходят из игры сразу: сначала спрашиваем
        # подтверждение, а «Нет»/Esc просто возвращают в главное меню.
        self.exit_confirm_open = False
        self.exit_confirm_t = 0.0
        self.exit_confirm_duration = 0.24
        self.exit_confirm_panel = pygame.Rect(380, 230, 520, 260)
        self.exit_yes = Button(
            (420, 410, 210, 52), "Да", self.confirm_exit,
            style="danger", font_size=20, button_id="exit_yes", icon="delete",
        )
        self.exit_no = Button(
            (650, 410, 210, 52), "Нет", self.cancel_exit,
            style="primary", font_size=20, button_id="exit_no", icon="arrow_left",
        )
        self.exit_buttons = [self.exit_yes, self.exit_no]
        want_tutorial = not app.settings.get("tutorial_completed", False) and not app._tutorial_prompt_seen
        want_audio_setup = (
            not app.settings.get("audio_setup_done", False)
            and not getattr(app, "_audio_setup_seen", False)
        )
        want_font_setup = (
            not app.settings.get("font_setup_done", False)
            and not getattr(app, "_font_setup_seen", False)
        )
        # Третье первичное окно: кровь (после звука и шрифта, ДО вопроса об обучении).
        want_blood_setup = (
            not app.settings.get("blood_setup_done", False)
            and not getattr(app, "_blood_setup_seen", False)
        )
        self.font_setup_overlay: FontSetupOverlay | None = None
        self.blood_setup_overlay: BloodSetupOverlay | None = None
        self._pending_font_setup = False
        self._pending_blood_setup = False
        self.audio_setup_overlay = None
        if want_audio_setup:
            app._audio_setup_seen = True
            self.audio_setup_overlay = AudioSetupOverlay(app, on_done=self._on_audio_setup_done)
            self._pending_tutorial_prompt = want_tutorial
            self._pending_font_setup = want_font_setup
            self._pending_blood_setup = want_blood_setup
            self.tutorial_prompt = False
        elif want_font_setup or want_blood_setup:
            # Звук уже настроен (или настройка не нужна) — идём по цепочке шрифт → кровь.
            self._pending_tutorial_prompt = want_tutorial
            self._pending_blood_setup = want_blood_setup
            self.tutorial_prompt = False
            if want_font_setup:
                self._open_font_setup()
            else:
                self._open_blood_setup()
        else:
            self._pending_tutorial_prompt = False
            self.tutorial_prompt = want_tutorial
            if self.tutorial_prompt:
                app._tutorial_prompt_seen = True
        self.tutorial_prompt_t = 0.0
        self.tutorial_prompt_duration = 0.30
        self.tutorial_yes = Button((410, 415, 210, 50), "Да, начать!", self.accept_tutorial, style="primary", button_id="tutorial_yes")
        self.tutorial_no = Button((660, 415, 210, 50), "Нет, позже", self.dismiss_tutorial, style="dark", button_id="tutorial_no")

        # Оверлей награды красными монетами за последний бой: BattleScene кладёт
        # результат в `app._pending_coin_reward`, а меню показывает его при
        # возвращении из боя (та же разбивка уже была на экране смерти/победы).
        pending_coin = getattr(app, "_pending_coin_reward", None)
        self.coin_reward = dict(pending_coin) if isinstance(pending_coin, dict) else None
        self.coin_reward_panel = pygame.Rect(310, 150, 660, 400)
        self.coin_reward_close = Button(
            (self.coin_reward_panel.centerx - 110, self.coin_reward_panel.bottom - 66, 220, 48),
            "Понятно", self.dismiss_coin_reward, style="primary", font_size=19,
            button_id="coin_reward_close")
        self._coin_veil = pygame.Surface((1280, 720), pygame.SRCALPHA)
        self._coin_veil.fill((6, 8, 18, 150))

        # Две карточки режимов (x=28..388 и x=410..770, y=128..444):
        # 1) «Сюжет» — защита дачи димаса ботяры; 2) «Сергей + [Аня / Фам Суль]» — свободный бой.
        self.story_btn = Button(
            (48, 382, 320, 46), "Сюжет", self.start_story_mode,
            style="primary", font_size=17, button_id="menu_story",
        )
        self.companion_choice = str(app.settings.get("companion_choice", MODE_ANYA))
        if self.companion_choice not in (MODE_ANYA, MODE_FAMSUL):
            self.companion_choice = MODE_ANYA
        self.companion_btn = Button(
            (430, 382, 132, 46), "Сергей +", self.start_companion_battle,
            style="accent", font_size=16, button_id="menu_companion",
        )
        self.companion_dropdown = Dropdown(
            (570, 382, 180, 46),
            [(MODE_ANYA, "Аня"), (MODE_FAMSUL, "Фам Суль")],
            self.companion_choice,
            on_change=self._on_companion_choice,
            font_size=17,
            dropdown_id="menu_companion_dd",
            row_h=42,
        )

        # Компактная навигация: единая кнопка «Музеи» + ряд из 4 основных разделов:
        self.museums_btn = Button(
            (28, 468, 742, 62),
            "Музеи  ·  Кодекс · Сергей · Курсоры · ТикТоки",
            self.open_museums,
            style="normal",
            font_size=17,
            button_id="menu_museums",
        )

        nav_items = [
            ("Ачивки", "achievements"),
            ("Рекорды", "stats"),
            ("Обучение", "tutorial"),
            ("Настройки", "settings"),
        ]
        self.menu_items = [("Музеи", "museums")] + nav_items
        self.grid_buttons: list[Button] = [self.museums_btn]
        bw, bh, gap = 175, 62, 14
        for idx, (label, key) in enumerate(nav_items):
            bx = 28 + idx * (bw + gap)
            b = Button(
                (bx, 546, bw, bh),
                label,
                lambda k=key: self.open_section(k),
                style="normal",
                font_size=15,
                button_id=f"menu_{key}",
            )
            self.grid_buttons.append(b)

        # Выбор сложности в правой части шапки. Слева от него оставляем место
        # для отдельной кнопки закрытия игры в правом верхнем углу.
        self.difficulty_btn = Button(
            (700, 20, 496, 44), "", self.toggle_difficulty,
            style="dark", font_size=15, button_id="quick_diff",
        )
        self.close_btn = Button(
            (1208, 20, 44, 44), "", self.open_exit_confirm,
            style="dark", font_size=15, button_id="menu_close",
            tooltip="Выйти из игры", icon="delete",
        )
        self.all_buttons = [self.story_btn, self.companion_btn] + self.grid_buttons + [self.difficulty_btn, self.close_btn]

        # Правая сцена с кликабельным Сергеем (x=800..1252, y=128..608):
        self.sergey_stem = "areyouserious"
        self.poke_flash = 0.0
        self.poke_bubble = "ты не выиграешь эту игру из-за своего поведения"
        self.poke_rect = pygame.Rect(910, 268, 232, 268)

        # Секрет «окакъ»: скан-коды О, К, А, К, Ъ (работает на любой раскладке!).
        self.okak_target = (
            pygame.KSCAN_O,
            pygame.KSCAN_K,
            pygame.KSCAN_A,
            pygame.KSCAN_K,
            pygame.KSCAN_RIGHTBRACKET,
        )
        self.okak_seq: list[int] = []
        self.okak_banner_t = 0.0
        self._refresh_difficulty_label()

        # Блокировка «Свободного боя» до прохождения Дня 3 сюжетки:
        # кнопка не запускает бой, имена компаньонов — рандомные «?»/«#»,
        # спрайты тёмные, а вместо анимации Фам Суль — «серая штуковина».
        self.seryag_frames = _load_seryag_frames()
        self._locked_name_t = 0.0
        self._seryag_t = 0.0
        self._darkened_seryag_cache: dict[int, pygame.Surface] = {}
        self._dark_companion_cache: dict[pygame.Surface, pygame.Surface] = {}
        self._hide_companion_name = False
        self._reroll_locked_text()
        # Пересчитываем при каждом enter() — прогресс может измениться между визитами.
        self.refresh_lock_state()

    # ------------------------------------------------------------------
    def _refresh_difficulty_label(self) -> None:
        self.difficulty_btn.text = "Сложность: " + DIFFICULTY_LABELS.get(
            self.app.settings.get("difficulty"), DIFFICULTY_LABELS["normal"]
        )

    def enter(self) -> None:
        self._hide_companion_name = False
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"
        self.refresh_lock_state()

    def leave(self) -> None:
        # После выхода меню больше не должно участвовать в отрисовке с именем.
        self._hide_companion_name = True

    def _sync_locked_dropdown(self) -> None:
        """Сразу маскировать и выпадающий список, а не ждать первого тика."""
        length = max(1, len(self._free_battle_text))
        if len(self._companion_locked_name) != length:
            self._companion_locked_name = _random_glyph_name(self.rng, length)
        if len(self._companion_locked_name_alt) != length:
            self._companion_locked_name_alt = _random_glyph_name(self.rng, length)
        self.companion_dropdown.options = [
            (MODE_ANYA, self._companion_locked_name),
            (MODE_FAMSUL, self._companion_locked_name_alt),
        ]

    def _reroll_locked_text(self) -> None:
        """Обновить имя и шифр одновременно, сохраняя одинаковую длину."""
        self._free_battle_text = _random_letters(self.rng, LOCKED_CIPHER_LENGTH)
        length = len(self._free_battle_text)
        self._companion_locked_name = _random_glyph_name(self.rng, length)
        self._companion_locked_name_alt = _random_glyph_name(self.rng, length)
        self._sync_locked_dropdown()

    def _set_companion_name_hidden(self, hidden: bool) -> None:
        """Скрыть реальное имя только в снимке для анимации перехода."""
        self._hide_companion_name = bool(hidden)

    def refresh_lock_state(self) -> None:
        """Пересчитывает, доступен ли «Свободный бой» (зависит от прохождения Дня 3).

        До прохождения Дня 3 сюжетки «Свободный бой» недоступен: кнопка не
        запускает бой, имена компаньонов состоят из рандомных «?»/«#», спрайты
        тёмные, а вместо анимации Фам Суль крутится «серая штуковина».
        """
        self.day3_completed = bool(self.app.is_story_day_completed(3))
        if self.day3_completed:
            self.companion_dropdown.options = [(MODE_ANYA, "Аня"), (MODE_FAMSUL, "Фам Суль")]
        else:
            # Важный момент: до первого update() список ещё может содержать
            # настоящие имена. Маскируем его сразу при создании и при enter().
            self._sync_locked_dropdown()

    def start_anya_story(self) -> None:
        self.app.start_battle(MODE_ANYA)

    def start_famsul_story(self) -> None:
        self.app.start_battle(MODE_FAMSUL)

    def start_story_mode(self) -> None:
        """Кнопка «Сюжет»: сюжетный хаб «Дача димаса ботяры»."""
        self.app.start_story_scene()

    def start_companion_battle(self) -> None:
        """Кнопка «Сергей +»: свободный бой с выбранной соперницей.

        До прохождения Дня 3 сюжетки «Свободный бой» заблокирован — кнопка не
        запускает бой (имитирует «заглушку» с рандомными буквами).
        """
        # Это НЕ сюжетный бой: прогресс «Дачи димаса ботяры» не двигается.
        self.app._story_battle = False
        # Последний выбранный компаньон сохраняется (и в settings.json, и на
        # случай, если значение поменяли без выпадающего списка).
        self.companion_choice = MODE_ANYA if self.companion_choice == MODE_ANYA else MODE_FAMSUL
        self.app.settings.set("companion_choice", self.companion_choice)
        if not self.day3_completed:
            # «Свободный бой» недоступен до прохождения Дня 3: ничем не реагируем
            # (кнопка уже показывает рандомные символы вместо имени).
            self._reroll_locked_text()
            return
        self.app.start_battle(self.companion_choice)

    def _on_companion_choice(self, value) -> None:
        """Выбор в выпадающем списке сохраняется между запусками."""
        self.companion_choice = MODE_ANYA if value == MODE_ANYA else MODE_FAMSUL
        self.app.settings.set("companion_choice", self.companion_choice)

    def start_mode(self, mode: str) -> None:
        """Удобный метод для тестов и кнопок — запускает сюжетный путь выбранного режима."""
        self.app.start_story(mode)

    def _on_audio_setup_done(self) -> None:
        """Звук настроен — дальше шрифт, потом кровь, и только потом обучение."""
        self.audio_setup_overlay = None
        if self._pending_font_setup:
            self._open_font_setup()
            return
        self._on_font_setup_done()

    def _open_font_setup(self) -> None:
        self._pending_font_setup = False
        self.app._font_setup_seen = True
        self.font_setup_overlay = FontSetupOverlay(self.app, on_done=self._on_font_setup_done)

    def _on_font_setup_done(self) -> None:
        self.font_setup_overlay = None
        if self._pending_blood_setup:
            self._open_blood_setup()
            return
        self._start_tutorial_prompt()

    def _open_blood_setup(self) -> None:
        self._pending_blood_setup = False
        self.app._blood_setup_seen = True
        self.blood_setup_overlay = BloodSetupOverlay(self.app, on_done=self._on_blood_setup_done)

    def _on_blood_setup_done(self) -> None:
        self.blood_setup_overlay = None
        self._start_tutorial_prompt()

    def _start_tutorial_prompt(self) -> None:
        if self._pending_tutorial_prompt:
            self._pending_tutorial_prompt = False
            self.tutorial_prompt = True
            self.tutorial_prompt_t = 0.0
            self.app._tutorial_prompt_seen = True

    def dismiss_audio_setup(self) -> None:
        """Закрыть настройку звука (используется тестами)."""
        if self.audio_setup_overlay is not None:
            self.audio_setup_overlay.confirm()

    def dismiss_font_setup(self) -> None:
        """Закрыть выбор шрифта и следующее за ним окно крови (используется тестами).

        Оба окна — часть одного первичного сетапа: «пропустить настройку» в тестах должно
        доводить до вопроса об обучении, поэтому после шрифта сразу закрываем и кровь.
        """
        if self.font_setup_overlay is not None:
            # skip() помечает выбор как пройденный и сам вызывает _on_font_setup_done.
            self.font_setup_overlay.skip()
        else:
            self._pending_font_setup = False
            self._on_font_setup_done()
        self.dismiss_blood_setup()

    def dismiss_blood_setup(self) -> None:
        """Закрыть окно крови (используется тестами)."""
        if self.blood_setup_overlay is not None:
            self.blood_setup_overlay.skip()
            return
        self._pending_blood_setup = False
        self._start_tutorial_prompt()

    def dismiss_coin_reward(self) -> None:
        """Закрыть оверлей награды за бой и забыть отложенный результат боя."""
        self.coin_reward = None
        try:
            self.app._pending_coin_reward = None
        except Exception:
            pass

    def _update_coin_reward(self, inp) -> bool:
        """Модальный оверлей монет: возвращает True, пока он открыт (меню ждёт)."""
        if self.coin_reward is None:
            return False
        handle_buttons([self.coin_reward_close], self.app)
        if self.coin_reward is not None:
            for name in ("esc_pressed", "enter_pressed", "space_pressed"):
                fn = getattr(inp, name, None)
                if callable(fn) and fn():
                    self.dismiss_coin_reward()
                    break
        return True

    def _draw_coin_reward_overlay(self, surf: pygame.Surface, th: dict, fm) -> None:
        reward = self.coin_reward
        if not isinstance(reward, dict):
            return
        panel = self.coin_reward_panel
        surf.blit(self._coin_veil, (0, 0))
        draw_round_panel(surf, panel, fill=th["panel"], border=COIN_RED, radius=20, width=3, shadow=True)
        draw_text(surf, fm.current(28, bold=True), "Красные монеты за бой", (panel.centerx, panel.y + 22),
                  COIN_RED, anchor="midtop")
        if reward.get("win"):
            outcome = "Победа над Сергеем!"
        elif reward.get("surrendered"):
            outcome = "Сдача — бой не выигран"
        elif int(reward.get("total", 0) or 0) > 0:
            outcome = "Поражение, но Сергей получил урон"
        else:
            outcome = "В этом бою монеты не начислены"
        draw_text(surf, fit_font_menu(fm, outcome, 16, panel.w - 80, bold=True), outcome,
                  (panel.centerx, panel.y + 64), th["muted"], anchor="midtop")
        draw_text(surf, fm.current(32, bold=True), reward_title(reward), (panel.centerx, panel.y + 92),
                  COIN_RED, anchor="midtop")
        breakdown = pygame.Rect(panel.x + 26, panel.y + 146, panel.w - 52, 168)
        draw_coin_reward_breakdown(surf, breakdown, reward, fm)
        balance = red_coin_balance(self.app.profile)
        bal_txt = f"Баланс красных монет: {balance:,}".replace(",", " ")
        draw_text(surf, fm.current(16, bold=True), bal_txt, (panel.centerx, panel.bottom - 94),
                  (255, 196, 178), anchor="midtop")
        draw_buttons(surf, [self.coin_reward_close], self.app)

    def accept_tutorial(self) -> None:
        self.tutorial_prompt = False
        self.app.start_tutorial()

    def dismiss_tutorial(self) -> None:
        self.dismiss_font_setup()
        self.tutorial_prompt = False

    def open_museums(self) -> None:
        # Кнопка всегда открывает старый оверлей с выбором разделов.
        # Вход в магазин не должен перехватывать этот клик и менять сцену.
        self.museums_overlay = MuseumsOverlay(self.app)
        self.app.sounds.play_synth("ui_click", volume=0.75)

    def open_section(self, key: str) -> None:
        if key == "tutorial":
            self.app.start_tutorial()
        elif key == "museums":
            self.open_museums()
        else:
            self.app.open_section(key)

    def toggle_difficulty(self) -> None:
        self.difficulty_overlay = DifficultyOverlay(self.app)

    # -------------------------------------------------- подтверждение выхода
    def _other_menu_overlay_open(self) -> bool:
        """Есть ли поверх меню окно, которому Esc должен принадлежать первым делом."""
        return any((
            self.audio_setup_overlay is not None,
            self.font_setup_overlay is not None,
            self.blood_setup_overlay is not None,
            self.tutorial_prompt,
            self.difficulty_overlay is not None,
            self.museums_overlay is not None,
            self.coin_reward is not None,
            self.companion_dropdown.is_open,
        ))

    def open_exit_confirm(self) -> None:
        """Открыть вопрос «Выйти из игры?» только из чистого главного меню."""
        if self.exit_confirm_open or self._other_menu_overlay_open():
            return
        self.exit_confirm_open = True
        self.exit_confirm_t = 0.0
        self.app.sounds.play_synth("ui_click", volume=0.75, category="ui")

    def _update_exit_confirm(self, inp, dt: float = 0.0) -> None:
        self.exit_confirm_t = min(
            self.exit_confirm_duration + 1.0,
            self.exit_confirm_t + max(0.0, float(dt)),
        )
        # Y/Enter подтверждают, а Esc/N отменяют — как в других модальных окнах.
        if inp.esc_pressed() or inp.scancode_pressed(pygame.KSCAN_N):
            self.cancel_exit()
            return
        if inp.scancode_pressed(pygame.KSCAN_Y) or inp.enter_pressed():
            self.confirm_exit()
            return
        handle_buttons(self.exit_buttons, self.app)

    def cancel_exit(self) -> None:
        if not self.exit_confirm_open:
            return
        self.exit_confirm_open = False
        self.app.sounds.play_synth("ui_back", volume=0.8, category="ui")

    def confirm_exit(self) -> None:
        """«Да»: штатно останавливаем цикл; App.run/quit сохранит данные и закроет звук."""
        if not self.exit_confirm_open:
            return
        self.exit_confirm_open = False
        self.app.running = False
        self.app.input.quit_requested = True

    def _draw_exit_confirm(self, surf: pygame.Surface, th: dict, fm) -> None:
        panel = self.exit_confirm_panel

        def _draw_body(dst: pygame.Surface) -> None:
            draw_round_panel(
                dst, panel, fill=th["panel"], border=(255, 132, 150),
                radius=18, width=3, shadow=True,
            )
            draw_text(
                dst, fm.current(28, bold=True), "Выйти из игры?",
                (panel.centerx, panel.y + 28), (255, 198, 210),
                anchor="midtop", shadow=True,
            )
            draw_text_lines(
                dst, fm.current(17), "Вы уверены, что хотите закрыть «Сергей Боссфайт»?",
                (panel.x + 40, panel.y + 88), panel.w - 80,
                color=th["text"], line_height=24, max_lines=2,
            )
            draw_text(
                dst, fm.current(13), "Y / Enter — да   ·   Esc / N — нет",
                (panel.centerx, panel.y + 150), th["muted"], anchor="midtop",
            )
            draw_buttons(dst, self.exit_buttons, self.app)

        draw_animated_panel(
            surf, panel, self.exit_confirm_t, self.exit_confirm_duration, _draw_body,
            veil_alpha=185, veil_color=(6, 8, 18), start_scale=0.88, slide_y=20.0, overshoot=1.4,
            cache_key=self,
        )

    # ------------------------------------------------------------------
    def poke_sergey(self) -> None:
        self.app.profile.add_stat("menu_sergey_pokes", 1, save=False)
        pokes = int(self.app.profile.stat("menu_sergey_pokes"))
        self.app.achievements.give_progress("poke_20", min(20, pokes))
        self.app.profile.save()
        self.sergey_stem = self.rng.choice(SERGEY_POKE_STEMS)
        self.poke_bubble = POKE_PHRASES[pokes % len(POKE_PHRASES)] if pokes < 3 else self.rng.choice(POKE_PHRASES)
        self.poke_flash = 1.0
        self.app.sounds.play_synth("voice_a" if pokes % 2 else "voice_b", volume=0.75, cooldown=0.06)
        self.app.sounds.play_meme("correct" if pokes % 4 == 0 else "roblox-death-sound_1", volume=0.45, cooldown=1.2)
        self.app.emote_sys.emit(
            ["wink", "showingtongue", "clown", "SOshocked"],
            self.poke_rect.centerx, self.poke_rect.y + 40,
            count=12, spread_x=50, speed=220, up_bias=-160, life=1.9, scale=1.0, world_space=False,
        )
        self._maybe_play_hamster_meme()

    def _roll_chance(self, chance: float) -> bool:
        """Бросок вероятности (0..1) на отдельном генераторе — не трогает `self.rng` фраз."""
        return self.chance_rng.random() < float(chance)

    def _maybe_play_hamster_meme(self) -> bool:
        """10% на клик по Сергею: включается мем-хомяк, после этого 30 секунд он молчит.

        Иммунитет живёт в `app.session` абсолютным временем (`time.monotonic()`), поэтому
        переживает уход из меню в музей/настройки и обратно.
        """
        sess = getattr(self.app, "session", None)
        now = time.monotonic()
        if sess is not None and now < float(getattr(sess, "hamster_meme_muted_until", 0.0)):
            return False
        if not self._roll_chance(HAMSTER_CHANCE):
            return False
        ch = self.app.sounds.play_meme(HAMSTER_MEME, volume=0.9, cooldown=0.0)
        if ch is None:
            return False                      # нет миксера или файла — иммунитет зря не тратим
        if sess is not None:
            sess.hamster_meme_muted_until = now + HAMSTER_IMMUNITY
        return True

    def _darkened_seryag_frame(self) -> pygame.Surface:
        """Прозрачный кадр «серой штуковины» для наложения на компаньона.

        Кадры «серой штуковины» сменяются каждые 0.5 сек (через `_seryag_t`).
        Здесь больше нет непрозрачного чёрного фона: поверх тёмного силуэта
        компаньона виден только сам рисунок и фон меню.
        """
        frames = self.seryag_frames
        idx = int(self._seryag_t / SERYAG_FRAME_INTERVAL) % len(frames) if frames else 0
        cached = self._darkened_seryag_cache.get(idx)
        if cached is not None:
            return cached
        if not frames:
            dark = pygame.Surface((128, 128), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 0))
            self._darkened_seryag_cache[idx] = dark
            return dark
        base = frames[idx]
        w, h = base.get_size()
        dark = pygame.Surface((w, h), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 0))
        # Накладываем только прозрачные пиксели «серой штуковины».
        try:
            dark.blit(base, (0, 0))
        except pygame.error:
            pass
        self._darkened_seryag_cache[idx] = dark
        return dark

    def _darkened_companion_frame(self, source: pygame.Surface) -> pygame.Surface:
        """Тёмный силуэт выбранного компаньона под «серой штуковиной»."""
        cached = self._dark_companion_cache.get(source)
        if cached is not None:
            return cached
        dark = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        dark.blit(source, (0, 0))
        # Умножаем RGB, но сохраняем альфа-канал спрайта: получается тень,
        # а не чёрный прямоугольник вокруг компании.
        dark.fill((24, 24, 32, 255), special_flags=pygame.BLEND_RGB_MULT)
        dark.set_alpha(230)
        if len(self._dark_companion_cache) >= 32:
            self._dark_companion_cache.clear()
        self._dark_companion_cache[source] = dark
        return dark

    def _check_okak_typing(self, inp) -> None:
        for key, sc, uni in list(getattr(inp, "key_presses", [])):
            # Physical keys for Russian ОКАКЪ and Latin OKAK].
            self.okak_seq.append(int(sc or key))
            self.okak_seq = self.okak_seq[-5:]
            ru = (pygame.KSCAN_J, pygame.KSCAN_R, pygame.KSCAN_F, pygame.KSCAN_R, pygame.KSCAN_RIGHTBRACKET)
            if tuple(self.okak_seq) in (self.okak_target, ru):
                self.trigger_okak_secret()
                self.okak_seq.clear()
                break

    def trigger_okak_secret(self) -> None:
        self.app.achievements.grant("okak_secret")
        self.okak_banner_t = 5.0
        self.poke_bubble = "окакъ"
        self.sergey_stem = "nerd"
        self.app.sounds.play_meme("smekhuiatina", volume=0.85, cooldown=0.5)
        self.app.emote_sys.emit_burst(
            ["nerd", "yay", "wink", "drunk"], 640, 320,
            count=36, radius_speed=340, life=2.2, scale=1.1, screen=True,
        )

    # ------------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.poke_flash = max(0.0, self.poke_flash - dt * 2.5)
        self.okak_banner_t = max(0.0, self.okak_banner_t - dt)

        # Пока открыто подтверждение выхода, остальное меню не получает ввод.
        if self.exit_confirm_open:
            self._update_exit_confirm(inp, dt)
            return

        # Блокировка «Свободного боя»: имена компаньонов меняются раз в секунду,
        # кадры «серой штуковины» — каждые 0.5 сек.
        if not self.day3_completed:
            self._locked_name_t += dt
            if self._locked_name_t >= 1.0:
                self._locked_name_t = 0.0
                self._reroll_locked_text()
            # Не сбрасываем таймер на каждом интервале: иначе индекс кадра
            # всегда остаётся нулевым. Храним время внутри полного цикла анимации.
            cycle = SERYAG_FRAME_INTERVAL * max(1, len(self.seryag_frames))
            self._seryag_t = (self._seryag_t + max(0.0, float(dt))) % cycle
        # Если день 3 пройдён — замораживаем «заглушку», оставляем нормальные имена.
        elif self.companion_dropdown.options != [(MODE_ANYA, "Аня"), (MODE_FAMSUL, "Фам Суль")]:
            self.companion_dropdown.options = [(MODE_ANYA, "Аня"), (MODE_FAMSUL, "Фам Суль")]

        if self.audio_setup_overlay is not None:
            self.audio_setup_overlay.update(dt, inp)
            if self.audio_setup_overlay is not None and self.audio_setup_overlay.closed:
                self._on_audio_setup_done()
            return
        if self.font_setup_overlay is not None:
            self.font_setup_overlay.update(dt, inp)
            if self.font_setup_overlay is not None and self.font_setup_overlay.closed:
                self._on_font_setup_done()
            return
        if self.blood_setup_overlay is not None:
            self.blood_setup_overlay.update(dt, inp)
            if self.blood_setup_overlay is not None and self.blood_setup_overlay.closed:
                self._on_blood_setup_done()
            return
        if self.tutorial_prompt:
            self.tutorial_prompt_t = min(self.tutorial_prompt_duration + 1.0, self.tutorial_prompt_t + dt)
            handle_buttons([self.tutorial_yes, self.tutorial_no], self.app)
            if inp.esc_pressed():
                self.dismiss_tutorial()
            return
        if self.difficulty_overlay is not None:
            self.difficulty_overlay.update(inp, dt=dt)
            if self.difficulty_overlay.closed:
                self.difficulty_overlay = None
                self._refresh_difficulty_label()
            return
        if self.museums_overlay is not None:
            self.museums_overlay.update(inp, dt=dt)
            if self.museums_overlay.closed:
                self.museums_overlay = None
            return
        # Чек награды за последний бой поверх меню — до любых кнопок меню.
        if self._update_coin_reward(inp):
            return

        if self.companion_dropdown.handle(inp, self.app.sounds):
            return

        # Esc работает только когда ни один оверлей не перехватил его выше.
        if inp.esc_pressed():
            self.open_exit_confirm()
            return

        handle_buttons(self.all_buttons, self.app)
        if self.exit_confirm_open:
            # Кнопка закрытия тоже открывает подтверждение, а не выходит сразу.
            return

        if inp.mouse_pressed(1) and self.poke_rect.collidepoint(inp.mouse_pos):
            self.poke_sergey()

        self._check_okak_typing(inp)

        if int(self.time * 0.2) != int((self.time - dt) * 0.2) and self.poke_flash <= 0:
            self.sergey_stem = self.rng.choice(("chill2", "areyouserious", "tryingnottolaugh", "withisraelflagsonbg", "burgers"))

        if self.app.cursor_ctrl is not None:
            self.app.cursor_ctrl.hover_button = (
                any(b.contains(inp.mouse_pos) for b in self.all_buttons)
                or self.companion_dropdown.contains(inp.mouse_pos)
                or self.poke_rect.collidepoint(inp.mouse_pos)
            )

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        # Когда список музеев уже полностью открыт, фон меню не рисуем: под вуалью
        # он почти не виден, а его нативный текст (Fira Code) заставлял бы каждый кадр
        # затемнять полноэкранный оверлей и ронять FPS до 20. Во время самой анимации
        # открытия фон оставляем — переход остаётся плавным.
        museums = self.museums_overlay
        if museums is not None and museums.open_t >= museums.open_duration:
            museums.draw(surf)
            return
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        prof = self.app.profile.data
        c_ach = self.app.profile.unlocked_achievements_count()
        c_cod = len(prof.get("discovered_attacks", []))
        mx, my = self.app.input.mouse_pos

        # --- ЧИСТАЯ ШАПКА БЕЗ ТЯЖЁЛОЙ РАМКИ ---
        draw_text(surf, fm.current(42, bold=True), "СЕРГЕЙ БОССФАЙТ", (28, 16), (255, 232, 118), shadow=True)
        # Счётчики коллекций — под названием игры, на месте бывшей подписи про димаса.
        prog_line = f"Ачивки {c_ach}/{len(ACHIEVEMENT_DEFS)}  ·  Кодекс {c_cod}/{len(CODEX_LIST)}  ·  Красные монеты {red_coin_balance(self.app.profile)}"
        draw_text(surf, fm.current(13, bold=True), prog_line, (30, 72), th["accent2"])
        # Верхняя полоска-разделитель (нижнюю убрали по просьбе, а эта — вернули).
        pygame.draw.line(surf, th["border"], (28, 104), (1252, 104), 2)

        # --- ЛЕВАЯ ЗОНА: ДВЕ ПРОСТОРНЫЕ КАРТОЧКИ БОССОВ ---
        # Даже если тест/внешний код поменял day3_completed напрямую, выпадающий
        # список не должен на один кадр показывать настоящие имена.
        if not self.day3_completed:
            self._sync_locked_dropdown()
        # Название режима остаётся читаемым даже на заблокированной карточке;
        # имя компаньона по-прежнему скрыто, а шифр остаётся отдельной строкой.
        free_battle_cipher = None
        if self.day3_completed:
            companion_lbl = "Аня" if self.companion_choice == MODE_ANYA else "Фам Суль"
            free_battle_sub = FREE_BATTLE_LABEL
        else:
            companion_lbl = self._companion_locked_name
            free_battle_sub = FREE_BATTLE_LABEL
            free_battle_cipher = self._free_battle_text
        if self._hide_companion_name:
            # Снимок для перехода не должен содержать ни реального, ни случайно
            # подставленного имени: иначе оно всё равно мелькнёт во время выхода.
            companion_lbl = "?" * max(1, len(self._free_battle_text))
            free_battle_cipher = None
        cards = [
            (pygame.Rect(28, 128, 360, 316), "Сюжет", "Дача димаса ботяры · защити её", None, MODE_ANYA, (255, 232, 118)),
            (pygame.Rect(410, 128, 360, 316), f"Сергей + {companion_lbl}", free_battle_sub, free_battle_cipher, self.companion_choice, (236, 122, 236)),
        ]
        for r, title, sub, cipher, mode, col in cards:
            hov = r.collidepoint(mx, my)
            draw_round_panel(
                surf, r,
                fill=th["panel_hover"] if hov else th["panel"],
                border=col,
                radius=18,
                width=2,
                shadow=True,
            )
            draw_text(surf, fit_font_menu(fm, title, 22, r.w - 28, bold=True), title, (r.centerx, r.y + 16), col, anchor="midtop")
            draw_text(surf, fm.current(13), sub, (r.centerx, r.y + 46), th["muted"], anchor="midtop")
            if cipher:
                draw_text(surf, fm.current(11), cipher, (r.centerx, r.y + 66), th["muted"], anchor="midtop")

            # Постамент под спрайтами (кэш)
            plat = getattr(self, "_plat_cache", None)
            if plat is None:
                plat = pygame.Surface((260, 34), pygame.SRCALPHA)
                pygame.draw.ellipse(plat, (0, 0, 0, 95), (0, 0, 260, 34))
                self._plat_cache = plat
            surf.blit(plat, plat.get_rect(center=(r.centerx, r.y + 230)))

            band_bottom = r.y + 234
            if mode == MODE_ANYA:
                sim = a.sergey.get("areyouserious")
                cim = a.anya_battle or a.anya_cut
            else:
                sim = a.sergey.get("tryingnottolaugh")
                cim = a.famsul_sprite_frame(self.time)

            # Блокировка «Свободного боя»: под прозрачной «серой штуковиной»
            # остаётся отдельный тёмный слой с выбранным компаньоном.
            locked_companion = None
            if not self.day3_completed:
                locked_companion = cim
                cim = self._darkened_seryag_frame()

            sprite_cache = getattr(self, "_sprite_scale_cache", None)
            if sprite_cache is None:
                sprite_cache = {}
                self._sprite_scale_cache = sprite_cache
            if sim is not None:
                sc = min(116.0 / max(1, sim.get_width()), 128.0 / max(1, sim.get_height()))
                sw, sh = max(1, int(sim.get_width() * sc)), max(1, int(sim.get_height() * sc))
                skey = (sim, sw, sh)
                s_scaled = sprite_cache.get(skey)
                if s_scaled is None:
                    if len(sprite_cache) >= 64:
                        sprite_cache.clear()
                    s_scaled = pygame.transform.smoothscale(sim, (sw, sh))
                    sprite_cache[skey] = s_scaled
                surf.blit(s_scaled, (r.centerx - 62 - sw // 2, band_bottom - sh))
            if locked_companion is not None:
                shadow = self._darkened_companion_frame(locked_companion)
                sc = min(108.0 / max(1, shadow.get_width()), 128.0 / max(1, shadow.get_height()))
                sw, sh = max(1, int(shadow.get_width() * sc)), max(1, int(shadow.get_height() * sc))
                shadow_key = (shadow, sw, sh)
                shadow_scaled = sprite_cache.get(shadow_key)
                if shadow_scaled is None:
                    if len(sprite_cache) >= 64:
                        sprite_cache.clear()
                    shadow_scaled = pygame.transform.smoothscale(shadow, (sw, sh))
                    sprite_cache[shadow_key] = shadow_scaled
                # Тень рисуем ПЕРВОЙ, поэтому серая анимация остаётся верхним слоем.
                surf.blit(shadow_scaled, (r.centerx + 64 - sw // 2, band_bottom - sh))
            if cim is not None:
                sc = min(108.0 / max(1, cim.get_width()), 128.0 / max(1, cim.get_height()))
                cw, ch = max(1, int(cim.get_width() * sc)), max(1, int(cim.get_height() * sc))
                ckey = (cim, cw, ch)
                c_scaled = sprite_cache.get(ckey)
                if c_scaled is None:
                    if len(sprite_cache) >= 64:
                        sprite_cache.clear()
                    c_scaled = pygame.transform.smoothscale(cim, (cw, ch))
                    sprite_cache[ckey] = c_scaled
                surf.blit(c_scaled, (r.centerx + 64 - cw // 2, band_bottom - ch))

        # --- ПРАВАЯ ЗОНА: ЧИСТАЯ СЦЕНА ДЛЯ СЕРГЕЯ ---
        rp = pygame.Rect(800, 128, 452, 480)
        draw_round_panel(surf, rp, fill=th["panel"], border=th["border"], radius=20, width=1, shadow=True)

        # Пузырь речи Сергея с аккуратным хвостиком вниз (текст по центру без лишней пустоты):
        bub = pygame.Rect(rp.x + 22, rp.y + 24, rp.w - 44, 86)
        draw_round_panel(surf, bub, fill=th["bg"], border=th["accent"], radius=14, width=2, shadow=False)
        tail = [(rp.centerx - 12, bub.bottom - 1), (rp.centerx + 12, bub.bottom - 1), (rp.centerx, bub.bottom + 14)]
        pygame.draw.polygon(surf, th["bg"], tail)
        pygame.draw.line(surf, th["accent"], tail[0], tail[2], 2)
        pygame.draw.line(surf, th["accent"], tail[1], tail[2], 2)
        quote = f"«{self.poke_bubble}»"
        qf = fm.current(16, bold=True)
        if qf.size(quote)[0] <= bub.w - 36:
            draw_text(surf, qf, quote, bub.center, th["text"], anchor="center")
        else:
            qf = fm.current(15, bold=True)
            words = quote.split()
            lines: list[str] = []
            cur = ""
            for w in words:
                cand = (cur + " " + w).strip()
                if qf.size(cand)[0] <= bub.w - 36 or not cur:
                    cur = cand
                else:
                    lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            lines = lines[:3]
            lh = 22
            y0 = bub.centery - (len(lines) * lh) // 2 + 1
            for i, ln in enumerate(lines):
                draw_text(surf, qf, ln, (bub.centerx, y0 + i * lh + lh // 2), th["text"], anchor="center")

        # Мягкая подсветка за Сергеем (кэш по цвету акцента)
        glow_col = tuple(th["accent2"])
        glow_cache = getattr(self, "_glow_cache", None)
        if glow_cache is None or glow_cache[0] != glow_col:
            glow = pygame.Surface((280, 280), pygame.SRCALPHA)
            for rad, alpha in ((130, 18), (96, 28), (64, 38)):
                pygame.draw.circle(glow, (*glow_col, alpha), (140, 140), rad)
            self._glow_cache = (glow_col, glow)
        surf.blit(self._glow_cache[1], self._glow_cache[1].get_rect(center=(self.poke_rect.centerx, self.poke_rect.centery + 12)))

        # Травяной эллипс под ногами Сергея (кэш)
        grass_oval = getattr(self, "_grass_oval_cache", None)
        if grass_oval is None:
            grass_oval = pygame.Surface((276, 52), pygame.SRCALPHA)
            pygame.draw.ellipse(grass_oval, (42, 92, 54, 235), (0, 0, 276, 52))
            pygame.draw.ellipse(grass_oval, (108, 196, 102, 255), (14, 7, 248, 38))
            self._grass_oval_cache = grass_oval
        surf.blit(grass_oval, grass_oval.get_rect(center=(self.poke_rect.centerx, self.poke_rect.bottom - 2)))

        # Стикер Сергея (кэш по поверхности и размеру)
        sim = a.sergey_big.get(self.sergey_stem) or a.sergey_big["areyouserious"]
        sc = min(232.0 / max(1, sim.get_width()), 256.0 / max(1, sim.get_height()))
        if self.poke_flash > 0.05:
            sc *= 1.0 + 0.07 * self.poke_flash
        dw, dh = max(1, int(sim.get_width() * sc)), max(1, int(sim.get_height() * sc))
        bkey = (sim, dw, dh)
        draw_im = sprite_cache.get(bkey)
        if draw_im is None:
            if len(sprite_cache) >= 64:
                sprite_cache.clear()
            draw_im = pygame.transform.smoothscale(sim, (dw, dh))
            sprite_cache[bkey] = draw_im
        dx = int(math.sin(self.time * 18.0) * 3) if self.poke_flash > 0 else int(math.sin(self.time * 1.4) * 2)
        surf.blit(draw_im, draw_im.get_rect(midbottom=(self.poke_rect.centerx + dx, self.poke_rect.bottom)))

        # Подпись под постаментом (минималистичная)
        pokes = int(self.app.profile.stat("menu_sergey_pokes"))
        poke_hint = f"Тыкни по Сергею! · {pokes}" if pokes > 0 else "Тыкни по Сергею мышкой!"
        draw_text(surf, fm.current(13, bold=True), poke_hint, (rp.centerx, rp.bottom - 28), th["muted"], anchor="center")

        # --- МИНИМАЛИСТИЧНЫЙ ПОДВАЛ ---
        # Подсказку про секрет показываем только пока достижение не открыто.
        if not self.app.profile.is_unlocked("okak_secret"):
            draw_text(surf, fm.current(12), "Секрет: набери «окакъ» на клавиатуре прямо в меню", (1252, 676), th["muted"], anchor="midright")

        # --- ВСЕ КНОПКИ ПОВЕРХ ПАНЕЛЕЙ ---
        draw_buttons(surf, self.all_buttons, self.app)
        if not self._hide_companion_name:
            self.companion_dropdown.draw(surf, self.app)
            self.companion_dropdown.draw_popup(surf, self.app)

        # --- МОДАЛЬНЫЕ ОВЕРЛЕИ ---
        if self.difficulty_overlay is not None:
            self.difficulty_overlay.draw(surf)
        if museums is not None:
            museums.draw(surf)

        if self.audio_setup_overlay is not None:
            self.audio_setup_overlay.draw(surf)
            return

        if self.font_setup_overlay is not None:
            self.font_setup_overlay.draw(surf)
            return

        if self.blood_setup_overlay is not None:
            self.blood_setup_overlay.draw(surf)
            return

        if self.tutorial_prompt:
            panel = pygame.Rect(340, 230, 600, 260)

            def _draw_tut(dst: pygame.Surface) -> None:
                draw_round_panel(dst, panel, fill=th["panel"], border=th["accent2"], radius=18, width=3, shadow=True)
                draw_text(dst, fm.current(25, bold=True), "Пройти обучение?", (640, 258), th["text"], anchor="midtop")
                draw_text_lines(
                    dst, fm.current(17),
                    "Сергей покажет основные приёмы. Здоровье бесконечно, а вернуться к обучению можно из главного меню.",
                    (380, 315), 520, color=th["muted"], line_height=24, max_lines=3,
                )
                draw_buttons(dst, [self.tutorial_yes, self.tutorial_no], self.app)

            draw_animated_panel(
                surf, panel, self.tutorial_prompt_t, self.tutorial_prompt_duration, _draw_tut,
                veil_alpha=185, veil_color=(0, 0, 0), start_scale=0.86, slide_y=24.0, overshoot=1.5,
                cache_key=self,
            )
            return

        if self.okak_banner_t > 0:
            r = pygame.Rect(300, 130, 680, 110)
            draw_round_panel(surf, r, fill=(44, 18, 62), border=(255, 220, 100), radius=18, width=3, shadow=True)
            draw_text(surf, fm.current(30, bold=True), "СЕКРЕТ ПОЙМАН: «ОКАКЪ»!", (640, 150), (255, 232, 120), anchor="midtop")
            draw_text(surf, fm.current(16), "Открыто секретное достижение! Сергей в шоке.", (640, 196), (255, 236, 255), anchor="midtop")

        # Чек награды за последний бой — верхний слой обычного меню.
        self._draw_coin_reward_overlay(surf, th, fm)
        if self.exit_confirm_open:
            self._draw_exit_confirm(surf, th, fm)
