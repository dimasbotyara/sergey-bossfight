# -*- coding: utf-8 -*-
"""Главный класс приложения игры «Сергей Боссфайт» (`game.app.App`).

Задачи `App`:
  * держит холст 1280×720 (`self.canvas`) и выводит его на окно SDL с сохранением пропорций (letterbox),
    переводя все координаты мыши в координаты холста ДО отдачи событий `InputState` и кнопкам;
  * владеет профилем (`ProfileData`), настройками (`SettingsManager`), службой ачивок (`AchievementService`),
    библиотекой ассетов (`AssetLibrary`), звуковой картой мемов (`SoundBank`), музыкой (`MusicDirector`), шрифтами (`FontManager`),
    эмоциями (`EmoteSystem`) и курсором из пака (`CursorController`);
  * управляет активной сценой (`self.scene`) и стеком временных сцен поверх паузы (`self.scene_stack`), чтобы настройки
    или выбор практики из меню паузы НЕ пересоздавали бой, НЕ сбрасывали `battle_time` и НЕ запускали музыку меню поверх трека боя;
  * запускает видеоплеер (`VideoOverlay` в режиме `'cinema'`) для кинотеатра (26 видео) и для `z.mp4` в музее Влада —
    строго с паузой музыки и восстановлением её после конца показа.
"""
from __future__ import annotations

import copy
import os
import time
from collections import deque
from pathlib import Path

import pygame

from game.core.config import (
    CANVAS_H,
    CANVAS_W,
    FPS,
    MODE_ANYA,
    MODE_FAMSUL,
    MODE_LABELS,
    WINDOW_TITLE_BASE,
    asset,
    get_data_dir,
)
from game.core.display import auto_window_size, enable_dpi_awareness, windows_usable_area
from game.core.logger import Colors, get_logger
from game.core.fonts import FontManager
from game.core.input_state import InputState
from game.core.save_manager import ProfileData
from game.core.session import SessionState
from game.core.settings import SettingsManager
from game.core.achievements import AchievementService
from game.assets.sprite_lib import AssetLibrary
from game.audio.music_director import MusicDirector
from game.audio.sound_bank import SoundBank
from game.fx.emote_particles import EmoteSystem
from game.ui.widgets import CursorController, ToastQueue
from game.video_player import VideoOverlay


SLIDE_MENU_SCENE_NAMES = frozenset({
    "settings",
    "achievements",
    "stats",
    "codex",
    "endings_gallery",
    "sergey_museum",
    "cursors_museum",
})


def _is_slide_scene(scene) -> bool:
    if scene is None:
        return False
    return getattr(scene, "name", "") in SLIDE_MENU_SCENE_NAMES


class App:
    def __init__(
        self,
        data_dir: str | Path | None = None,
        *,
        auto_music: bool = True,
        headless: bool | None = None,
        initial_scene: str | None = "menu",
        screen_size: tuple[int, int] | None = None,
        log_boot: bool = True,
    ) -> None:
        _boot_t0 = time.perf_counter()
        self.headless = bool(headless) if headless is not None else (os.environ.get("SDL_VIDEODRIVER") == "dummy")
        if self.headless:
            os.environ["SDL_VIDEODRIVER"] = "dummy"
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

        # Папка сохранений (может быть задана явно тестом — тогда обновляем и переменную окружения!):
        if data_dir is not None:
            self.data_dir = Path(data_dir)
            self.data_dir.mkdir(parents=True, exist_ok=True)
            os.environ["SERGEY_BOSSFIGHT_DATA_DIR"] = str(self.data_dir)
        else:
            self.data_dir = get_data_dir()

        enable_dpi_awareness()      # до инициализации видео, иначе Windows растянет окно с размытием
        if not pygame.get_init():
            pygame.init()
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except pygame.error:
            pass
        pygame.font.init()

        # Настройки читаем ДО создания окна, чтобы сохранённый режим/размер применялись при запуске:
        self.settings = SettingsManager(path=self.data_dir / "settings.json" if data_dir is not None else None)

        # Окно и холст: логика/интерфейс живут на фиксированном canvas 1280×720,
        # а эта поверхность получает оконный/полноэкранный размер из графических настроек.
        icon_path = asset("icon", "game_icon.png")
        if icon_path.exists():
            try:
                pygame.display.set_icon(pygame.image.load(str(icon_path)))
            except pygame.error:
                pass
        if screen_size is not None:
            # Явный размер — тестовый/встроенный экран; сохраняем прежнее поведение без оконных флагов.
            initial_size, initial_flags = tuple(screen_size), 0
        else:
            mode = self.settings.get("display_mode", "windowed")
            raw_res = self.settings.get("resolution", [CANVAS_W, CANVAS_H])
            try:
                initial_size = (int(raw_res[0]), int(raw_res[1]))
            except (TypeError, ValueError, IndexError):
                initial_size = (CANVAS_W, CANVAS_H)
            initial_size = self.window_size_for(mode, initial_size)
            if mode == "fullscreen":
                initial_flags = pygame.FULLSCREEN
            elif mode == "borderless":
                initial_flags = pygame.NOFRAME
            else:
                initial_flags = pygame.RESIZABLE
        try:
            self.screen = self._set_display_mode(initial_size, initial_flags)
        except pygame.error:
            self.settings.data["display_mode"] = "windowed"
            self.settings.data["fullscreen"] = False
            self.settings.data["resolution"] = [CANVAS_W, CANVAS_H]
            self.screen = self._set_display_mode((CANVAS_W, CANVAS_H), pygame.RESIZABLE)
        self._applied_size = initial_size if getattr(self, "_scaled_active", False) else self.screen.get_size()
        self._blit_rect = self._compute_blit_rect()
        self._current_window_title = f"{WINDOW_TITLE_BASE} — димас ботяра против Сергея"
        pygame.display.set_caption(self._current_window_title)
        self.window_title_override: str | None = None
        self.canvas = pygame.Surface((CANVAS_W, CANVAS_H))
        # Прогрев тяжёлого импорта шахмат (python-chess строит таблицы атак ~150 мс) — до первой атаки, а не в бою.
        try:
            import game.game.chess_attack  # noqa: F401
        except Exception:
            pass
        self.clock = pygame.time.Clock()
        self.running = True
        self.time = 0.0
        self.fps_real = float(FPS)
        # Журнал отладочных событий (для консоли/тестов) и контроль контекста окна/переходов:
        self.debug_events: deque[tuple[str, str, str]] = deque(maxlen=200)
        self._last_context_key = None
        self._last_context_log_label = ""
        self._dbg_prev: dict = {}
        self._shot_notice = ""
        self._shot_notice_until = 0.0

        # Остальные менеджеры данных:
        self.profile = ProfileData(path=self.data_dir / "profile.json")
        self.session = SessionState()
        self.fonts = FontManager(self.settings)
        self._draw_startup_progress(0.04, "Загрузка шрифтов…")
        self.assets = self._load_assets_animated()
        self._draw_startup_progress(0.90, "Подготовка фонов Сергея…")
        self.assets.set_sergey_background(bool(self.settings.get("sergey_background", True)))
        self._draw_startup_progress(0.94, "Загрузка звуков и музыки…")
        self.sounds = SoundBank(self.settings)
        self.music = MusicDirector(self.settings)
        self._auto_music_enabled = bool(auto_music)
        self.toasts = ToastQueue(self)
        self.achievements = AchievementService(self.profile, on_unlock=self._on_achievement_unlock)
        self.emote_sys = EmoteSystem(self.assets)
        self.cursor_ctrl = CursorController(self.settings, self.assets)
        self.cursor_ctrl.last_mouse = (CANVAS_W // 2, CANVAS_H // 2)
        from game.core.native_text import NativeTextOverlay
        self._native_text = NativeTextOverlay()
        # Прогрев доски шахмат: первая сборка растеризует шрифты подписей и спрайты (~40 мс) — на старте, а не в момент атаки.
        try:
            import random as _rnd
            from game.game.chess_attack import ChessAttack as _ChessAttack
            _ChessAttack(anchor=pygame.Vector2(0, 0), rng=_rnd.Random(0), duration=1.0)._static_layer(self.fonts, -1)
        except Exception:
            pass
        # Прогрев звуков шахмат: MP3 декодируются и усиливаются синхронно при первом проигрывании —
        # без прогрева это давало проседание FPS ровно в момент появления доски и на первых ходах.
        try:
            from game.game import chess_attack as _ca
            for _fn, _md, _gain in (
                (_ca.SOUND_INTRO, _ca.INTRO_SOUND_MAX_DUR, _ca.CHESS_INTRO_GAIN),
                (_ca.SOUND_MOVE, None, _ca.CHESS_MOVE_GAIN),
                *((_f, None, _ca.CHESS_VOICE_GAIN) for _f in _ca.BRILLIANT_SOUNDS),
                *((_f, None, _ca.CHESS_VOICE_GAIN) for _f in _ca.PIECE_SOUNDS.values()),
            ):
                self.sounds.load_chess_sound(_fn, max_duration=_md, gain=_gain)
        except Exception:
            pass
        # Прогрев голосовых фраз Сергея (короткие .ogg клипы из манифеста) — чтобы первая
        # фраза в бою не фризила кадр синхронным декодированием.
        try:
            self.sounds.preload_sergey_voices()
        except Exception:
            pass
        self._defer_cursor_to_present = False
        self.input = InputState()
        self._draw_startup_progress(0.98, "Запуск консоли и меню…")
        from game.ui.console import GameConsole
        self.console = GameConsole(self)
        self._draw_startup_progress(1.0, "Готово!")

        # Разделяемый кэш травы арены, чтобы при рестартах боя 2560×2560 не перепекалась заново:
        self._shared_ground_cache: pygame.Surface | None = None

        # Состояние сцен и плеера:
        self.scene = None
        self.scene_stack: list = []
        self.video_overlay: VideoOverlay | None = None
        self.wipe_confirm_overlay = None
        self._skip_save_on_quit = False
        self.last_battle = None
        self._audio_setup_seen = False
        self._font_setup_seen = False
        self._tutorial_prompt_seen = False
        # Плавные переходы при переключении экранов (включаются после первого реального кадра):
        self._transition_surf: pygame.Surface | None = None
        self._transition_t: float = 0.0
        self._transition_dur: float = 0.24
        self._transition_mode: str = "fade"
        self._has_drawn_frame: bool = False

        # Цветной стартовый отчёт в терминал: CPU, GPU, ОЗУ, ОС/дистрибутив, SDL, настройки, профиль:
        if log_boot and not (os.environ.get("SERGEY_BOSSFIGHT_QUIET", "") not in ("", "0")):
            try:
                from game.core.sysinfo import log_startup_report

                log_startup_report(get_logger(), self)
            except Exception as exc:
                get_logger().debug(f"Не удалось собрать часть системной информации: {exc}", tag="BOOT")

        self._suppress_context_log_once = not log_boot
        if initial_scene is not None:
            if initial_scene == "menu":
                self.go_main_menu()
            elif initial_scene == "splash":
                self.show_splash()
            elif initial_scene == "famsul":
                self.start_battle(MODE_FAMSUL, skip_intro=True)
            elif initial_scene == "anya":
                self.start_battle(MODE_ANYA, skip_intro=True)
        self.refresh_window_context(force=True)
        self._suppress_context_log_once = False
        if log_boot:
            self._emit_debug(
                f"Инициализация игры завершена за {time.perf_counter() - _boot_t0:.2f} с. Заголовок окна: «{self._current_window_title}»",
            tag="BOOT",
            level="ok",
            tag_color=Colors.BRIGHT_GREEN,
        )

    # ------------------------------------------------------------------
    # Цветной отладочный вывод, заголовок окна и скриншоты
    # ------------------------------------------------------------------
    def _emit_debug(
        self,
        msg: str,
        *,
        tag: str = "INFO",
        level: str = "info",
        tag_color: str = "",
        text_color: str = "",
    ) -> None:
        """Пишет отладочное событие в терминал (цветно) и в кольцевой буфер `app.debug_events`."""
        try:
            self.debug_events.append((time.strftime("%H:%M:%S"), tag, str(msg)))
        except Exception:
            pass
        try:
            get_logger().emit(
                msg,
                level=level,
                tag=tag,
                tag_color=tag_color,
                text_color=text_color,
            )
        except Exception:
            pass

    def refresh_window_context(self, *, force: bool = False) -> str:
        """Обновляет заголовок окна под текущий экран/бой/ситуацию и пишет переходы в терминал.

        Заголовок меняется только когда изменилась его строка (поэтому нет лишних вызовов SDL),
        а лог переходов пишется только когда меняется стабильный `key` контекста (без секундомера).
        """
        try:
            from game.core.context import build_window_title, describe_context

            ctx = describe_context(self)
        except Exception:
            return self._current_window_title

        # Дополнительные важные события внутри текущего контекста (фаза босса и сложность):
        try:
            diff = self.settings.get("difficulty")
            prev_diff = self._dbg_prev.get("difficulty", diff)
            if diff != prev_diff:
                from game.core.config import DIFFICULTY_LABELS

                self._emit_debug(
                    f"Сложность изменена: {DIFFICULTY_LABELS.get(prev_diff, prev_diff)} → {DIFFICULTY_LABELS.get(diff, diff)}",
                    tag="DIFF",
                    tag_color=Colors.BRIGHT_YELLOW,
                    text_color=Colors.BRIGHT_YELLOW,
                )
            self._dbg_prev["difficulty"] = diff

            from game.game.battle import BattleScene

            if isinstance(self.scene, BattleScene) and ctx.get("kind") == "battle":
                bp = int(getattr(self.scene, "boss_phase", 1) or 1)
                prev_bp = self._dbg_prev.get("boss_phase", bp)
                if bp != prev_bp:
                    self._emit_debug(
                        f"Сергей переходит в фазу {bp} (HP босса: {self.scene.boss_hp:.0f}/{self.scene.boss_max_hp:.0f})",
                        tag="BOSS",
                        tag_color=Colors.BRIGHT_RED,
                        text_color=Colors.BRIGHT_WHITE,
                    )
                self._dbg_prev["boss_phase"] = bp
            else:
                self._dbg_prev.pop("boss_phase", None)
        except Exception:
            pass

        try:
            dynamic_on = bool(self.settings.get("dynamic_window_title", True))
        except Exception:
            dynamic_on = True
        override = getattr(self, "window_title_override", None)
        if override or dynamic_on or not self._current_window_title:
            title = build_window_title(self, ctx)
        else:
            title = self._current_window_title

        if force or title != self._current_window_title:
            self._current_window_title = title
            try:
                pygame.display.set_caption(title)
            except Exception:
                pass

        if ctx["key"] != self._last_context_key and not getattr(self, "_suppress_context_log_once", False):
            prev_key = self._last_context_key
            prev_label = self._last_context_log_label
            self._last_context_key = ctx["key"]
            self._last_context_log_label = ctx["log_label"]
            k = ctx["kind"]
            style_map = {
                "menu": ("MENU", Colors.BRIGHT_MAGENTA, ""),
                "settings": ("SETT", Colors.BRIGHT_CYAN, ""),
                "museum": ("MENU", Colors.BRIGHT_MAGENTA, ""),
                "cinema": ("MENU", Colors.BRIGHT_MAGENTA, ""),
                "endings": ("END", Colors.BRIGHT_MAGENTA, ""),
                "intro": ("INTRO", Colors.BRIGHT_CYAN, ""),
                "tutorial": ("TUTOR", Colors.BRIGHT_CYAN, ""),
                "overlay": ("MENU", Colors.BRIGHT_CYAN, ""),
                "battle": ("BATTLE", Colors.BRIGHT_YELLOW, Colors.BRIGHT_WHITE),
                "pause": ("PAUSE", Colors.BRIGHT_YELLOW, Colors.BRIGHT_YELLOW),
                "roulette": ("BAR", Colors.BRIGHT_MAGENTA, Colors.BRIGHT_WHITE),
                "tiktok": ("TIKTOK", Colors.BRIGHT_MAGENTA, Colors.BRIGHT_WHITE),
                "death": ("DEATH", Colors.BRIGHT_RED, Colors.BRIGHT_RED),
                "retry": ("RE:ZERO", Colors.BRIGHT_GREEN, Colors.BRIGHT_GREEN),
                "victory": ("WIN", Colors.BRIGHT_GREEN, Colors.BRIGHT_GREEN),
                "video": ("VIDEO", Colors.BRIGHT_MAGENTA, Colors.BRIGHT_WHITE),
            }
            tag, tcol, mcol = style_map.get(k, ("SCENE", Colors.CYAN, ""))
            if prev_key is None:
                msg = f"Открыт экран: {ctx['log_label']}"
            else:
                msg = f"Переход: {prev_label} → {ctx['log_label']}"
            self._emit_debug(msg, tag=tag, tag_color=tcol, text_color=mcol)
        return self._current_window_title

    def set_window_title_override(self, text: str | None) -> None:
        """Задаёт свой заголовок окна (`title <текст>` в консоли) или возвращает автоматический (`None`/пусто)."""
        s = (str(text or "").strip()) if text is not None else ""
        self.window_title_override = s or None
        self.refresh_window_context(force=True)

    def take_screenshot(self, name: str | None = None) -> Path:
        """Сохраняет текущий кадр в `<папка данных>/screenshots/` (с нативным Fira Code при Hi-DPI) и сообщает путь."""
        from game.core.screenshots import save_screenshot

        src = self.canvas
        nt = getattr(self, "_native_text", None)
        if nt is not None and nt.used:
            # На Hi-DPI сохраняем собранный снимок, чтобы Fira Code не терялся и оставался чётким.
            try:
                br = getattr(self, "_blit_rect", None)
                pbuf = getattr(self, "_present_buf", None)
                if br is not None and br.w > CANVAS_W and pbuf is not None and pbuf.get_size() == (br.w, br.h):
                    src = pbuf.copy()
                elif br is not None and br.w > CANVAS_W:
                    src = self.screen.subsurface(br).copy()
                else:
                    snap = self.canvas.copy()
                    nt.composite_onto(snap)
                    src = snap
            except pygame.error:
                snap = self.canvas.copy()
                nt.composite_onto(snap)
                src = snap
        path = save_screenshot(src, data_dir=self.data_dir, name=name)
        self._shot_notice = f"Скриншот сохранён: {path.name}"
        self._shot_notice_until = time.monotonic() + 3.5
        self._emit_debug(f"Скриншот сохранён: {path}", tag="SCREEN", level="ok", tag_color=Colors.BRIGHT_GREEN)
        try:
            self.console.log(f"Скриншот сохранён: {path}")
        except Exception:
            pass
        return path

    # ------------------------------------------------------------------
    # Звук и ачивки
    # ------------------------------------------------------------------
    def _on_achievement_unlock(self, info: dict) -> None:
        self.toasts.push(info)
        try:
            title = str(info.get("title", info.get("id", "")))
            self._emit_debug(f"Открыто достижение: «{title}»", tag="ACH", tag_color=Colors.BRIGHT_YELLOW, text_color=Colors.BRIGHT_GREEN)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Переходы сцен
    # ------------------------------------------------------------------
    def _cleanup_overlays_now(self) -> None:
        if self.video_overlay is not None:
            try:
                self.video_overlay.close("app_reset_overlays")
            except Exception:
                pass
            self.video_overlay = None
        for sc in list(self.scene_stack):
            try:
                sc.leave()
            except Exception:
                pass
        self.scene_stack.clear()

    def _begin_scene_transition(self, duration: float = 0.24, mode: str = "fade") -> None:
        if not getattr(self, "_has_drawn_frame", False):
            return
        canvas = getattr(self, "canvas", None)
        if canvas is None:
            return
        old_t = self._transition_t
        old_surf = self._transition_surf
        old_mode = getattr(self, "_transition_mode", "fade")
        old_skip = getattr(self, "_skip_hud_for_snap", False)
        snap: pygame.Surface | None = None
        try:
            # Снимаем чистый кадр без FPS, курсора, тостов и консоли, чтобы они не дублировались при слайде/фейде.
            from game.game.battle import BattleScene
            from game.core.native_text import NativeTextOverlay

            snap = pygame.Surface(canvas.get_size(), 0, canvas)
            self._transition_t = 0.0
            self._transition_surf = None
            self._skip_hud_for_snap = True
            snap_nt: NativeTextOverlay | None = None
            screen_size = self.screen.get_size() if getattr(self, "screen", None) is not None else (CANVAS_W, CANVAS_H)
            if screen_size != (CANVAS_W, CANVAS_H):
                br = self._compute_blit_rect()
                snap_nt = NativeTextOverlay()
                if not snap_nt.begin(snap, (br.w, br.h), CANVAS_W):
                    snap_nt = None
            # Главное меню не должно оставлять имя компаньона в snapshots
            # переходов: иначе оно видно ещё несколько кадров после выхода.
            snapshot_scene = getattr(self, "scene", None)
            hide_name_hook = getattr(snapshot_scene, "_set_companion_name_hidden", None)
            old_hide_name = getattr(snapshot_scene, "_hide_companion_name", False)
            if callable(hide_name_hook):
                hide_name_hook(True)
            try:
                self._draw_frame(snap, BattleScene, snap_nt)
                if snap_nt is not None and snap_nt.used:
                    snap_nt.composite_onto(snap)
            finally:
                if snap_nt is not None:
                    snap_nt.end()
                if callable(hide_name_hook):
                    hide_name_hook(old_hide_name)
        except pygame.error:
            snap = None
        except Exception:
            snap = None
        finally:
            self._skip_hud_for_snap = old_skip
            self._transition_t = old_t
            self._transition_surf = old_surf
            self._transition_mode = old_mode
        if snap is None:
            try:
                snap = canvas.copy()
                nt = getattr(self, "_native_text", None)
                if nt is not None and nt.used:
                    nt.composite_onto(snap)
            except pygame.error:
                self._transition_surf = None
                self._transition_t = 0.0
                self._transition_mode = "fade"
                return
        self._transition_surf = snap
        self._transition_dur = max(0.05, float(duration))
        self._transition_t = self._transition_dur
        self._transition_mode = str(mode or "fade")

    def set_scene(self, scene) -> None:
        """Полная замена базовой сцены (старую выводим через `.leave()`, новую подключаем через `.enter()`)."""
        self._cleanup_overlays_now()
        old = self.scene
        if old is not None and old is not scene:
            old_slide = _is_slide_scene(old)
            new_slide = _is_slide_scene(scene)
            if new_slide and not old_slide:
                self._begin_scene_transition(0.32, mode="slide_in_left")
            elif old_slide and not new_slide:
                self._begin_scene_transition(0.26, mode="slide_out_left")
            else:
                self._begin_scene_transition(0.24, mode="fade")
            old.leave()
        self.scene = scene
        scene.enter()
        self.refresh_window_context()

    def show_splash(self, variant: str | None = None):
        """Заставка с анимированным ником «dimasbotyara»; после трека или любой кнопки — главное меню."""
        from game.scenes.splash import SplashScene
        s = SplashScene(self, variant=variant)
        self.set_scene(s)
        return s

    def _moon_loader_frames(self) -> list:
        """Кадры фаз Луны (assets/Moon_Phases_128x128) для экрана загрузки; грузятся один раз."""
        frames = getattr(self, "_moon_frames_cache", None)
        if frames is None:
            from game.core.config import ASSETS_DIR
            frames = []
            for i in range(1, 9):
                path = ASSETS_DIR / "Moon_Phases_128x128" / f"Moon_Phase_{i}.png"
                if path.exists():
                    try:
                        frames.append(pygame.image.load(str(path)).convert_alpha())
                    except Exception:
                        pass
            self._moon_frames_cache = frames
        return frames

    def _load_assets_animated(self):
        """Грузит ассеты в фоновом потоке, а главный поток пока перерисовывает экран загрузки.

        Так анимация Луны не замирает внутри долгих шагов загрузки (каждый шаг — синхронный
        большой блок кода). Все вызовы pygame-отрисовки остаются в главном потоке.
        """
        import threading

        lib = AssetLibrary()
        state = {"pct": 0.04, "stage": "Загрузка шрифтов…"}
        err: list[BaseException] = []
        out: list = []

        def _progress(pct: float, stage: str) -> None:
            state["pct"], state["stage"] = pct, stage

        def _worker() -> None:
            try:
                out.append(lib.load_all(progress_cb=_progress))
            except BaseException as exc:  # перебрасываем в главный поток
                err.append(exc)

        t = threading.Thread(target=_worker, name="asset-loader", daemon=True)
        t.start()
        while t.is_alive():
            self._draw_startup_progress(state["pct"], state["stage"])
            t.join(1.0 / 30.0)
        if err:
            raise err[0]
        return out[0] if out else lib

    def _draw_startup_progress(self, pct: float, stage: str) -> None:
        """Рисует экран загрузки с прогресс-баром, чтобы окно не выглядело зависшим при первом запуске."""
        if self.headless or getattr(self, "canvas", None) is None or getattr(self, "screen", None) is None:
            return
        p = max(0.0, min(1.0, float(pct)))
        try:
            c = self.canvas
            c.fill((16, 18, 34))
            # Неоновая карточка загрузки по центру 1280×720:
            card = pygame.Rect(300, 200, 680, 320)
            pygame.draw.rect(c, (26, 30, 56), card, border_radius=18)
            pygame.draw.rect(c, (124, 214, 255), card, width=3, border_radius=18)

            # Анимация Луны: смена кадра каждые 0.25 с (по реальному времени, не по числу вызовов):
            moon_frames = self._moon_loader_frames()
            if moon_frames:
                frame_idx = int(time.monotonic() / 0.25) % len(moon_frames)
                moon = moon_frames[frame_idx]
                c.blit(moon, moon.get_rect(center=(640, 282)))

            f_title = self.fonts.current(30, bold=True)
            f_sub = self.fonts.current(16)
            f_pct = self.fonts.current(16, bold=True)

            t_surf = f_title.render("СЕРГЕЙ БОССФАЙТ", True, (255, 224, 128))
            c.blit(t_surf, t_surf.get_rect(center=(640, 390)))

            s_surf = f_sub.render(stage, True, (214, 232, 255))
            c.blit(s_surf, s_surf.get_rect(center=(640, 430)))

            bar_bg = pygame.Rect(360, 452, 560, 28)
            pygame.draw.rect(c, (14, 16, 30), bar_bg, border_radius=12)
            fill_w = max(0, int(round((bar_bg.w - 6) * p)))
            if fill_w > 0:
                pygame.draw.rect(c, (108, 220, 255), (bar_bg.x + 3, bar_bg.y + 3, fill_w, bar_bg.h - 6), border_radius=9)
            pygame.draw.rect(c, (166, 228, 255), bar_bg, width=2, border_radius=12)

            p_surf = f_pct.render(f"{int(round(p * 100))}%", True, (255, 255, 255))
            c.blit(p_surf, p_surf.get_rect(center=(640, 502)))

            self.present()
            pygame.event.pump()
        except Exception:
            pass

    def go_main_menu(self):
        """Возврат в главное меню (идёт под `Sketchbook` — меню-трек стартует в `MainMenuScene.enter`)."""
        from game.scenes.main_menu import MainMenuScene
        if getattr(self, "achievements", None) is not None:
            self.achievements.unlock_battle_lock()
        self.go_main_menu_count = getattr(self, "go_main_menu_count", 0) + 1
        m = MainMenuScene(self)
        self.set_scene(m)
        return m

    def return_to_main_menu(self):
        """Синоним `go_main_menu()` — этот метод вызывают `BattleScene` (пауза/победа) и `EndingScene`."""
        return self.go_main_menu()

    def start_tutorial(self):
        from game.game.tutorial import TutorialScene
        tutorial = TutorialScene(self)
        self.set_scene(tutorial)
        return tutorial

    def start_story_scene(self):
        """Сюжет: экран выбора дня (3 дня, строго по очереди)."""
        from game.scenes.story import StoryDaySelectScene
        s = StoryDaySelectScene(self)
        self.set_scene(s)
        return s

    # ------------------------------------------------------------------ сюжетный бой
    def start_story_fight(self, day1, day: int = 1):
        """Настоящий бой для сюжета: тот же BattleScene (механики/урон/HUD как в
        основной игре), но без записей в профиль/достижения.

        День 1 — «слабый» Сергей (500 HP, только ближний удар). День 2 —
        скриптованная смерть: настоящий бой на параметрах последней сложности
        (21600 HP), 8 атак разом, реген 20 HP/с, читы и зона сдачи отключены.
        """
        from game.core.config import MODE_ANYA, MODE_FAMSUL
        from game.game.battle import BattleScene
        mode = self.settings.get("companion_choice", MODE_ANYA)
        mode = MODE_ANYA if mode == MODE_ANYA else MODE_FAMSUL
        # Сюжетный бой получает изолированную копию профиля и достижения.
        # Важно не оставлять фасад с общим `data`: прямой записи в stats/achievements
        # иначе всё равно попадают в реальный профиль и в файл сохранения.
        if not hasattr(self, "_story_real_stats"):
            self._story_real_stats = (self.profile, self.achievements)
        real_profile, _real_achievements = self._story_real_stats
        story_profile = copy.deepcopy(real_profile)
        story_profile.autosave = False
        story_profile.listeners = []
        self.profile = story_profile
        self.achievements = AchievementService(story_profile)
        # Музыка боя — та же, что и в основной игре (по режиму выбранного компаньона):
        scene = BattleScene(self, mode=mode, start_song_offset=0.0, intro_info={}, auto_music=True)
        scene.story_mode = True
        scene.story_day1 = day1
        scene.story_day = int(day)
        if int(day) == 2:
            from game.core.config import difficulty_preset
            nightmare = difficulty_preset("nightmare")
            scene.scripted_death = True
            scene.boss_regen_per_sec = 20.0
            scene.boss_max_hp = float(nightmare["boss_hp"])
            scene.boss_hp = float(nightmare["boss_hp"])
        else:
            scene.boss_max_hp = 500.0
            scene.boss_hp = 500.0
        self.set_scene(scene)
        return scene

    def _story_fight_exit(self, day1, result: str) -> None:
        """Выход из сюжетного боя обратно на участок («win» / «abort»).

        Скриптованная смерть дня 2 сама завершает день и открывает выбор дня.
        Поэтому не перезаписываем сцену, которую callback уже сменил: иначе сразу
        после меню оказался бы снова участник дня 2.
        """
        battle_scene = self.scene
        if hasattr(self, "_story_real_stats"):
            self.profile, self.achievements = self._story_real_stats
            del self._story_real_stats
        day1.on_story_fight_return(result)
        if result == "scripted_death":
            if self.scene is battle_scene:
                # Callback не сменил сцену: не возвращаемся в игровой день 2,
                # а завершаем день и открываем выбор сюжетных дней.
                self.story_day_completed(2)
        else:
            self.set_scene(day1)

    def start_story_day(self, day: int):
        """Запуск конкретного дня сюжета. Сложность на сюжет не влияет.

        Дни открываются строго по очереди: День 2 — только после Дня 1,
        День 3 — только после Дня 2 (проверка и здесь, не только на экране выбора).
        """
        day = max(1, min(3, int(day)))
        if day > 1:
            prog = self.profile.data.get("story") or {}
            completed = set(prog.get("completed", []) if isinstance(prog, dict) else [])
            if (day - 1) not in completed:
                from game.scenes.story import StoryDaySelectScene
                s = StoryDaySelectScene(self)
                self.set_scene(s)
                return s
        if day == 1:
            from game.game.day1 import StoryDay1Scene
            s = StoryDay1Scene(self, on_done=self.story_day_completed)
            self.set_scene(s)
            return s
        if day == 2:
            from game.game.day2 import StoryDay2Scene
            s = StoryDay2Scene(self, on_done=self.story_day_completed)
            self.set_scene(s)
            return s
        if day == 3:
            from game.game.day3 import StoryDay3Scene
            s = StoryDay3Scene(self, on_done=self.story_day_completed)
            self.set_scene(s)
            return s
        # День 3 пока не написан — возвращаемся на выбор дня.
        from game.scenes.story import StoryDaySelectScene
        s = StoryDaySelectScene(self)
        self.set_scene(s)
        return s

    def is_story_day_completed(self, day: int) -> bool:
        """День сюжета уже пройден (отметка в профиле после финала дня)."""
        prog = self.profile.data.get("story")
        return isinstance(prog, dict) and day in (prog.get("completed") or [])

    def is_shop_unlocked(self) -> bool:
        """Магазин из главного меню доступен только после прохождения Дня 3 сюжета."""
        return self.is_story_day_completed(3)

    def start_navalniy_shop(self):
        """Прямой вход в магазин Алексея Навального из оверлея «Музеи» главного меню.

        До прохождения Дня 3 сюжета вход закрыт. После открытия игрок оказывается
        сразу у Навального; двери больницы закрыты, поэтому обратно в подвал
        пройти нельзя — только магазин и выход в меню.
        """
        if not self.is_shop_unlocked():
            try:
                self.sounds.play_synth("ui_error", volume=0.7)
            except Exception:
                pass
            self._emit_debug("Магазин из главного меню закрыт: пройдите День 3 сюжета",
                             tag="LOCK", tag_color=Colors.BRIGHT_YELLOW)
            from game.scenes.main_menu import MainMenuScene
            if not isinstance(getattr(self, "scene", None), MainMenuScene):
                return self.go_main_menu()
            return self.scene
        from game.game.day3 import StoryDay3Scene
        s = StoryDay3Scene(self, on_done=self.story_day_completed, shop_entry=True)
        self.set_scene(s)
        return s

    def story_day_completed(self, day: int = 1) -> None:
        """День сюжета пройден: отмечаем и возвращаемся к выбору дня."""
        prog = self.profile.data.get("story")
        if not isinstance(prog, dict):
            prog = {"day": 1, "done": [], "completed": []}
            self.profile.data["story"] = prog
        prog.setdefault("completed", [])
        if day not in prog["completed"]:
            prog["completed"].append(day)
        prog["day"] = max(int(prog.get("day", 1)), day + 1)
        self.profile.save()
        self.start_story_scene()

    def start_story(self, mode: str):
        """Сюжетный путь из меню: интро на Sketchbook с выбором 1 из 3 ответов → бой выбранного босса."""
        from game.scenes.intro import IntroScene
        mode = MODE_ANYA if mode == MODE_ANYA else MODE_FAMSUL
        s = IntroScene(self, mode=mode)
        self.set_scene(s)
        return s

    def start_battle(
        self,
        mode: str = MODE_FAMSUL,
        *,
        skip_intro: bool = True,
        start_song_offset: float = 0.0,
        intro_info: dict | None = None,
        retry: bool = False,
    ):
        """Стартует `BattleScene` (или интро, если явно попросили `skip_intro=False`).

        `BattleScene` принимает в себя `start_song_offset` и при `enter()` запускает боевую песню
        (`fireflies.ogg` для режима Ани или `demons_shot.ogg` для режима Фам Суль) С НУЛЯ (или с `start_song_offset`),
        а не меню-трек!

        `retry=True` — это НЕ новый заход, а ещё одна попытка внутри текущего (рестарт из паузы):
        счётчик попыток растёт, а мемы, уже выпавшие за заход, повторно не выпадают.
        """
        from game.game.battle import BattleScene
        mode = MODE_ANYA if mode == MODE_ANYA else MODE_FAMSUL
        # Последний сыгранный компаньон становится выбором главного меню
        # (сохраняется в settings.json и переживает перезапуск игры).
        if self.settings.get("companion_choice", MODE_ANYA) != mode:
            self.settings.set("companion_choice", mode)
        # Заход из меню («Играть») начинает счёт попыток сначала; рестарт — продолжает его.
        if retry:
            self.session.next_attempt()
        else:
            self.session.begin_run()
        # Новый бой отменяет непоказанный чек предыдущего: считаем награду заново в его конце.
        self._pending_coin_reward = None
        # Картинка музея, которую открыла карта из кармана Сергея (её подсветит
        # галерея на вкладке dimasbotyara, а настройки скажут о ней тостом):
        self._pending_anime_unlock = None
        if not skip_intro:
            self.start_story(mode)
            return self.scene

        old = self.scene
        b = BattleScene(
            self,
            mode=mode,
            start_song_offset=float(start_song_offset),
            intro_info=intro_info,
            auto_music=True,
        )
        # Аккуратно снимаем старые сцены стека и старую сцену боя (если рестарт из паузы или выбора концовки):
        self._cleanup_overlays_now()
        if old is not None and old is not b:
            self._begin_scene_transition(0.28)
            old.leave()
        self.scene = b
        self.last_battle = b
        # Бой стартует только по настоящему треку режима — Sketchbook здесь уже оборван.
        b.enter()
        prev_key = self._last_context_key
        self.refresh_window_context()
        if prev_key == self._last_context_key:
            # Рестарт в том же самом режиме (например «Начать заново» из паузы) — тоже отмечаем в логе:
            track = "fireflies.ogg" if mode == MODE_ANYA else "demons_shot.ogg"
            self._emit_debug(
                f"Новая попытка / старт боя «{MODE_LABELS.get(mode, mode)}» (трек {track}, оффсет {start_song_offset:.2f} с, сложность {self.settings.get('difficulty')})",
                tag="BATTLE",
                tag_color=Colors.BRIGHT_YELLOW,
            )
        return b

    def open_section(self, key: str):
        """Открывает экран раздела главного меню по короткому ключу (`codex`, `anya`, `cursors`, `settings` и т.д.)."""
        from game.scenes.codex_stats import AchievementsScene, CodexScene, StatsScene
        from game.scenes.settings_menu import SettingsScene
        from game.scenes.museums import (
            AnyaMuseumScene,
            CinemaScene,
            CursorsScene,
            EmotesScene,
            EvidenceScene,
            SergeyStickersScene,
            SoundsMuseumScene,
            VladMuseumScene,
        )
        from game.scenes.endings import EndingsGalleryScene
        from game.scenes.tiktok_museum import TikTokMuseumScene

        # Магазин из оверлея «Музеи» — это тот же магазин Алексея Навального
        # из Дня 3 (вход сразу внутрь, обратно в больницу двери закрыты).
        if key == "shop":
            return self.start_navalniy_shop()

        mapping = {
            "codex": CodexScene,
            "achievements": AchievementsScene,
            "sergey": SergeyStickersScene,
            "sergey_museum": SergeyStickersScene,
            "anya": AnyaMuseumScene,
            "anya_museum": AnyaMuseumScene,
            "vlad": VladMuseumScene,
            "vlad_museum": VladMuseumScene,
            "emotes": EmotesScene,
            "emotes_gallery": EmotesScene,
            "cursors": CursorsScene,
            "cursors_museum": CursorsScene,
            "sounds": SoundsMuseumScene,
            "sounds_museum": SoundsMuseumScene,
            "evidence": EvidenceScene,
            "evidence_museum": EvidenceScene,
            "endings": EndingsGalleryScene,
            "endings_gallery": EndingsGalleryScene,
            "cinema": CinemaScene,
            "tiktok": TikTokMuseumScene,
            "tiktok_museum": TikTokMuseumScene,
            "stats": StatsScene,
            "settings": SettingsScene,
        }
        cls = mapping.get(key)
        if cls is None:
            raise KeyError(f"Неизвестный раздел меню: {key}")
        scene = cls(self)
        self.set_scene(scene)
        return scene

    # Сюжетные сцены с собственной паузой (`paused`) — настройки открываются
    # ПОВЕРХ такой сцены и по «Назад» возвращают в ту же паузу, а не в меню.
    @staticmethod
    def _story_pause_scene_types() -> tuple:
        from game.game.day1 import StoryDay1Scene
        from game.game.day2 import StoryDay2Scene
        from game.game.day3 import StoryDay3Scene
        return (StoryDay1Scene, StoryDay2Scene, StoryDay3Scene)

    def open_settings_overlay(self, origin=None):
        """Открывает настройки поверх паузы боя/сюжета (`origin` — сцена) либо отдельным экраном из меню."""
        from game.game.battle import BattleScene
        from game.scenes.settings_menu import SettingsScene

        from game.game.forest_chase import ForestChaseScene
        story_types = self._story_pause_scene_types()
        b = origin if isinstance(origin, BattleScene) else (self.scene if isinstance(self.scene, BattleScene) else None)
        story = origin if isinstance(origin, story_types) else (self.scene if isinstance(self.scene, story_types) else None)
        chase = origin if isinstance(origin, ForestChaseScene) else (self.scene if isinstance(self.scene, ForestChaseScene) else None)
        if chase is not None:
            # Как в Дне 1: погоня замирает, настройки выезжают поверх —
            # по возврату игрок снова видит меню паузы погони (музыка леса на паузе).
            chase.paused = True
            self._begin_scene_transition(0.32, mode="slide_in_left")
            s = SettingsScene(self, on_back=self._close_settings_overlay_chase, from_battle=True)
            s.enter()
            self.scene_stack.append(s)
            self.refresh_window_context()
            return s
        if story is not None:
            story.paused = True
            self._begin_scene_transition(0.32, mode="slide_in_left")
            s = SettingsScene(self, on_back=self._close_settings_overlay_story, from_battle=True)
            s.enter()
            self.scene_stack.append(s)
            self.refresh_window_context()
            return s
        if b is not None:
            b.paused = True
            b._apply_world_music_freeze(True)
            self._begin_scene_transition(0.32, mode="slide_in_left")
            s = SettingsScene(self, on_back=self._close_overlay_scene, from_battle=True)
            s.enter()   # при `from_battle=True` `enter()` НЕ запускает меню-трек — проверено в `SettingsScene`!
            self.scene_stack.append(s)
            self.refresh_window_context()
            return s
        s = SettingsScene(self, on_back=None, from_battle=False)
        self.set_scene(s)
        return s

    def _close_settings_overlay_story(self) -> None:
        """Закрывает настройки из паузы сюжетного дня (День 1/2/3) — возврат В ИГРУ.

        Раньше это работало только для Дня 1: из Дней 2 и 3 настройки были
        отдельным экраном без `on_back`, поэтому «Назад» выбрасывало в главное
        меню, а прогресс дня терялся.
        """
        from game.scenes.settings_menu import SettingsScene
        if self.scene_stack:
            top = self.scene_stack[-1]
            if isinstance(top, SettingsScene):
                self._begin_scene_transition(0.26, mode="slide_out_left")
            top = self.scene_stack.pop()
            try:
                top.leave()
            except Exception:
                pass
        if not self.scene_stack and isinstance(self.scene, self._story_pause_scene_types()):
            self.scene.paused = True
        self.refresh_window_context()

    def _close_overlay_scene(self) -> None:
        """Закрывает верхнюю сцену стека паузы, возвращая игрока в то же самое меню паузы боя (на паузе!)."""
        from game.game.battle import BattleScene
        from game.scenes.settings_menu import SettingsScene
        if self.scene_stack:
            top = self.scene_stack[-1]
            if isinstance(top, SettingsScene):
                self._begin_scene_transition(0.26, mode="slide_out_left")
            top = self.scene_stack.pop()
            try:
                top.leave()
            except Exception:
                pass
        if not self.scene_stack and isinstance(self.scene, BattleScene):
            b = self.scene
            b.paused = True
            b._apply_world_music_freeze(True)
        self.refresh_window_context()

    def _close_settings_overlay_chase(self) -> None:
        """Закрывает настройки, открытые из паузы погони (ForestChaseScene)."""
        from game.game.forest_chase import ForestChaseScene
        from game.scenes.settings_menu import SettingsScene
        if self.scene_stack:
            top = self.scene_stack[-1]
            if isinstance(top, SettingsScene):
                self._begin_scene_transition(0.26, mode="slide_out_left")
            top = self.scene_stack.pop()
            try:
                top.leave()
            except Exception:
                pass
        if not self.scene_stack and isinstance(self.scene, ForestChaseScene):
            self.scene.paused = True
        self.refresh_window_context()

    def open_ending_choice(self, source_battle=None, mode: str | None = None):
        """Вызывается из `BattleScene._open_endings_from_win` — открывает выбор одной из 6 концовок после победы."""
        from game.scenes.endings import EndingChoiceScene
        m = mode or (getattr(source_battle, "mode", None)) or getattr(self.last_battle, "mode", MODE_FAMSUL) or MODE_FAMSUL
        self.profile.data["last_win_mode"] = m
        self.profile.save()
        scene = EndingChoiceScene(self, source_battle=None, mode=m)
        self.set_scene(scene)
        return scene

    def start_ending(self, ending_id: str, from_battle_mode: str | None = None):
        from game.scenes.endings import EndingScene
        if from_battle_mode:
            self.profile.data["last_win_mode"] = from_battle_mode
        s = EndingScene(self, ending_id, on_close=self.go_main_menu)
        self.set_scene(s)
        return s

    def open_video(self, vid_id: str, on_close=None, origin_scene=None, mode: str = "cinema"):
        """Открывает `VideoOverlay` в режиме `'cinema'` поверх текущей сцены.

        Внимание про звук:
          * `VideoOverlay.__init__` ставит музыку на паузу (`md.pause()`) и запоминает, играла ли она;
          * для `homelander` (`audio is None`) звук НЕ включается вообще, канал видео обнуляется — полная тишина;
          * для `vlad_z` звук включается с `loud=True` (`audio/vlad_z.ogg`);
          * при закрытии `VideoOverlay` вызывает `self.on_close(ov, reason)` — при этом важно, что `VladMuseumScene._after_vlad_video`
            получает callback из своего замыкания и работает даже поверх любой текущей сцены.
        """
        if self.video_overlay is not None:
            try:
                self.video_overlay.close("replaced_by_new_video")
            except Exception:
                pass
            self.video_overlay = None
        ov = VideoOverlay(self, vid_id, mode=mode, on_close=on_close)
        self.video_overlay = ov
        self.refresh_window_context()
        return ov

    # ------------------------------------------------------------------
    # Графика окна / координаты мыши и кадры
    # ------------------------------------------------------------------
    @staticmethod
    def _desktop_size(fallback: tuple[int, int] = (CANVAS_W, CANVAS_H)) -> tuple[int, int]:
        """Возвращает размер рабочего стола основного монитора (с безопасным fallback для SDL dummy)."""
        try:
            sizes = pygame.display.get_desktop_sizes()
            if sizes:
                w, h = int(sizes[0][0]), int(sizes[0][1])
                if w >= 640 and h >= 360:
                    return (w, h)
        except (AttributeError, pygame.error, TypeError, ValueError, IndexError):
            pass
        try:
            info = pygame.display.Info()
            if info.current_w >= 640 and info.current_h >= 360:
                return (int(info.current_w), int(info.current_h))
        except (pygame.error, AttributeError):
            pass
        return (int(fallback[0]), int(fallback[1]))

    def auto_resolution(self, mode: str) -> tuple[int, int]:
        """Что выберет «Авто»: в окне — крупнейший влезающий 16:9, на весь экран — сам монитор."""
        if self.headless:
            return (CANVAS_W, CANVAS_H)     # у dummy-драйвера нет настоящего монитора
        desktop = self._desktop_size()
        if mode != "windowed":
            return desktop
        return auto_window_size(desktop, windows_usable_area())

    def window_size_for(self, mode: str, manual: tuple[int, int]) -> tuple[int, int]:
        """Размер окна для режима `mode` с учётом «Авто» и ручного выбора `manual`."""
        if mode == "borderless":
            return self._desktop_size(fallback=manual)
        return self.auto_resolution(mode) if self.settings.get("resolution_auto", True) else manual

    def _use_scaled_renderer(self) -> bool:
        """Можно ли использовать аппаратный SDL2/GPU вывод (`pygame.SCALED`)."""
        if not bool(self.settings.get("hw_accel", True)) or self.headless:
            return False
        try:
            driver = pygame.display.get_driver()
        except pygame.error:
            return False
        return driver != "dummy"

    def _apply_render_scale_quality(self) -> None:
        # "1" = аппаратное билинейное сглаживание GPU, "0" = чёткий nearest.
        os.environ["SDL_RENDER_SCALE_QUALITY"] = "1" if self.settings.get("smooth_scaling", False) else "0"

    @staticmethod
    def _call_set_mode(size: tuple[int, int], flags: int, vsync: int) -> pygame.Surface:
        try:
            return pygame.display.set_mode(size, flags, vsync=vsync)
        except (pygame.error, TypeError):
            if vsync:
                return pygame.display.set_mode(size, flags)
            raise

    def _resize_sdl_window(self, size: tuple[int, int], center: bool = False) -> None:
        try:
            from pygame._sdl2.video import Window
            win = Window.from_display_module()
            win.size = (int(size[0]), int(size[1]))
            if center:
                dw, dh = self._desktop_size(fallback=size)
                win.position = (max(0, (dw - size[0]) // 2), max(0, (dh - size[1]) // 2))
        except Exception:
            pass

    def _set_display_mode(self, size: tuple[int, int], flags: int) -> pygame.Surface:
        vsync = 1 if bool(self.settings.get("vsync", False)) else 0
        self._scaled_active = False
        if flags != 0 and self._use_scaled_renderer():
            self._apply_render_scale_quality()
            try:
                surf = self._call_set_mode((CANVAS_W, CANVAS_H), flags | pygame.SCALED, vsync)
            except (pygame.error, TypeError):
                surf = None
            if surf is not None and (surf.get_flags() & pygame.SCALED):
                self._scaled_active = True
                # В оконном режиме выставляем физический размер окна, оставляя логический холст 1280×720 на GPU:
                if (flags & pygame.RESIZABLE) and tuple(size) != (CANVAS_W, CANVAS_H):
                    self._resize_sdl_window(size, center=True)
                return surf
        return self._call_set_mode(size, flags, vsync)

    def apply_display_settings(self) -> bool:
        """Применяет сохранённые режим окна/разрешение/vsync без пересоздания сцен и холста игры."""
        mode = self.settings.get("display_mode", "windowed")
        if mode not in ("windowed", "fullscreen", "borderless"):
            mode = "windowed"
        raw_res = self.settings.get("resolution", [CANVAS_W, CANVAS_H])
        try:
            size = (max(640, int(raw_res[0])), max(360, int(raw_res[1])))
        except (TypeError, ValueError, IndexError):
            size = (CANVAS_W, CANVAS_H)
        size = self.window_size_for(mode, size)
        if mode == "fullscreen":
            flags = pygame.FULLSCREEN
        elif mode == "borderless":
            flags = pygame.NOFRAME
        else:
            flags = pygame.RESIZABLE

        try:
            self.screen = self._set_display_mode(size, flags)
        except pygame.error:
            # Не оставляем игрока с чёрным экраном при неподдержанном эксклюзивном режиме:
            try:
                self.screen = self._set_display_mode((CANVAS_W, CANVAS_H), pygame.RESIZABLE)
            except pygame.error:
                return False
            self.settings.data["display_mode"] = "windowed"
            self.settings.data["fullscreen"] = False
            self.settings.data["resolution"] = [CANVAS_W, CANVAS_H]
            self.settings.save()
            mode = "windowed"

        self._applied_size = size if getattr(self, "_scaled_active", False) else self.screen.get_size()
        self._blit_rect = self._compute_blit_rect()
        backend = "GPU/SDL2 SCALED" if getattr(self, "_scaled_active", False) else "CPU software"
        self._emit_debug(
            f"Применены настройки экрана: режим {mode}, размер окна {size[0]}x{size[1]}, "
            f"VSync {'вкл' if self.settings.get('vsync', False) else 'выкл'}, вывод: {backend} (холст игры 1280x720)",
            tag="VIDEO",
            tag_color=Colors.CYAN,
            text_color=Colors.BRIGHT_WHITE,
        )
        self.refresh_window_context(force=True)
        return True

    def _toggle_fullscreen(self) -> None:
        """F11 переключает fullscreen/windowed, синхронно обновляя настройки графики."""
        old_mode = self.settings.get("display_mode", "windowed")
        new_mode = "windowed" if old_mode == "fullscreen" else "fullscreen"
        self.settings.data["display_mode"] = new_mode
        self.settings.data["fullscreen"] = new_mode == "fullscreen"
        if self.apply_display_settings():
            self.settings.save()

    def _compute_blit_rect(self) -> pygame.Rect:
        sw, sh = self.screen.get_size()
        sc = min(sw / CANVAS_W, sh / CANVAS_H)
        dw = max(1, int(round(CANVAS_W * sc)))
        dh = max(1, int(round(CANVAS_H * sc)))
        return pygame.Rect((sw - dw) // 2, (sh - dh) // 2, dw, dh)

    def _screen_to_canvas(self, pos: tuple[float, float]) -> tuple[int, int]:
        r = self._blit_rect
        lx = pos[0] - r.x
        ly = pos[1] - r.y
        cx = int(lx * CANVAS_W / max(1, r.w))
        cy = int(ly * CANVAS_H / max(1, r.h))
        return (max(0, min(CANVAS_W - 1, cx)), max(0, min(CANVAS_H - 1, cy)))

    def handle_window_events(self) -> None:
        """Обрабатывает настоящие события окна `pygame.event.get()` (вызывается в живом цикле `main.py`)."""
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.input.quit_requested = True
                self.running = False
                continue
            if getattr(ev, "key", None) == pygame.K_F12 and ev.type in (pygame.KEYDOWN, pygame.KEYUP):
                if ev.type == pygame.KEYDOWN:
                    self.take_screenshot()
                continue
            if self.wipe_confirm_overlay is None and self.console.handle_event(ev):
                continue
            if ev.type == pygame.WINDOWLEAVE:
                self.mouse_in_window = False
            elif ev.type == pygame.WINDOWENTER:
                self.mouse_in_window = True
            if ev.type == pygame.VIDEORESIZE:
                # Устаревшие события (после смены режима) пропускаем: у окна уже другой размер.
                current = tuple(ev.size) == tuple(pygame.display.get_window_size())
                if current and self.settings.get("display_mode", "windowed") == "windowed":
                    w, h = ev.size
                    w, h = max(640, int(w)), max(360, int(h))
                    if (w, h) != self._applied_size:
                        # Игрок сам растянул окно: это его размер, автоподбор выключаем.
                        # Запись на диск будет при выходе/следующем выборе.
                        self.settings.data["resolution"] = [w, h]
                        self.settings.data["resolution_auto"] = False
                    # В режиме SCALED нельзя вызывать set_mode((w, h)), иначе сменится логический холст 1280×720.
                    if not getattr(self, "_scaled_active", False):
                        self.screen = self._set_display_mode((w, h), pygame.RESIZABLE)
                    self._applied_size = (w, h)
                self._blit_rect = self._compute_blit_rect()
                self.refresh_window_context(force=True)
            elif ev.type == pygame.KEYDOWN and getattr(ev, "key", 0) == pygame.K_F11:
                self._toggle_fullscreen()
            if ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and hasattr(ev, "pos"):
                cpos = self._screen_to_canvas(ev.pos)
                ev = pygame.event.Event(ev.type, {**ev.dict, "pos": cpos})
                self.input.feed_event(ev)
                self.input.mouse_pos = cpos
                self.input.window_mouse_pos = cpos
            else:
                self.input.feed_event(ev)
        # Текущая позиция мыши в координатах холста (работает и без движения мыши):
        mpos = self._screen_to_canvas(pygame.mouse.get_pos())
        if self.input.mouse_pos != (0, 0) or mpos != (0, 0):
            self.input.mouse_pos = mpos
            self.input.window_mouse_pos = mpos

    def step(self, dt: float = 1.0 / FPS, *, clear_input: bool = True) -> None:
        """Один шаг логики игры длительностью `dt` секунд.

        Критические правила времени:
          * внутри `BattleScene.update` он САМ продвигает `music.update(dt)` когда нет паузы/рулетки/тиктока;
          * в меню и музеях (`не BattleScene`) `App` продвигает `music.update(dt)` сам — чтобы `music.song_time` рос;
          * когда открыт `video_overlay` или стек сцен поверх паузы боя — бой и музыка НЕ продвигаются!
        """
        from game.game.battle import BattleScene

        # Курсор обновляем ДО ранних выходов (консоль/подтверждение удаления):
        # иначе внутри консоли он замирает на последней позиции.
        b_now = self.scene if isinstance(self.scene, BattleScene) else None
        # Пока в бою открыто окошко подтверждения сдачи — курсор как в меню (стрелка по кнопкам),
        # а не прицел: иначе по «Да/Нет» нечем целиться.
        modal_in_battle = b_now is not None and getattr(b_now, "surrender_ask", False)
        if b_now is not None and self.video_overlay is None and not self.scene_stack and not modal_in_battle:
            self.cursor_ctrl.mode = "battle"
        else:
            self.cursor_ctrl.mode = "menu"
        mpos = tuple(self.input.mouse_pos)
        self.cursor_ctrl.last_mouse = mpos
        self.cursor_ctrl.update(dt, mpos)

        if self.console.is_open:
            # ЗАДУМАНО (не баг): при открытой консоли намеренно НЕ вызываем
            # console.update(dt) — игра на паузе, поэтому таймер `sleep` в консоли
            # и очередь команд после него стоят на месте и оживляются только после
            # закрытия консоли, когда update() снова зовётся ниже в step().
            # Не «чинить» обратным вызовом здесь — это осознанная семантика sleep.
            self.refresh_window_context()
            if clear_input:
                self.input.begin_frame()
            return
        if self.wipe_confirm_overlay is not None:
            if self.wipe_confirm_overlay.closed or self.wipe_confirm_overlay.update(self.input):
                self.wipe_confirm_overlay = None
            if clear_input:
                self.input.begin_frame()
            return
        if self.video_overlay is not None and self.video_overlay.closed:
            self.video_overlay = None
        self.time += dt
        self.toasts.update(dt)

        if self.scene is not None:
            if self.video_overlay is not None and not self.video_overlay.closed:
                # Плеер идёт поверх — базовая сцена заморожена, музыка на паузе (`VideoOverlay` сам её вернёт в `close`).
                closed = self.video_overlay.update(dt, self.input)
                self.emote_sys.update(dt)
                if closed or self.video_overlay.closed:
                    self.video_overlay = None
            elif self.scene_stack:
                # Сцена поверх паузы (настройки / практика): логика идёт только ей, музыка остаётся на паузе.
                top = self.scene_stack[-1]
                top.update(dt, self.input)
                self.emote_sys.update(dt)
            else:
                is_battle = isinstance(self.scene, BattleScene)
                self.scene.update(dt, self.input)
                if not (is_battle and (getattr(self.scene, "paused", False) or getattr(self.scene, "state", "") == "paused")):
                    self.console.update(dt)
                # Если сцена во время `update` сама переключилась (`go_main_menu`, `start_battle`):
                # сменившаяся меню-сцена обновит музыку на следующем кадре, а `enter()` уже поставил правильный трек.
                if not is_battle and self.video_overlay is None and not self.scene_stack:
                    self.music.update(dt)
                    self.emote_sys.update(dt)

        self.refresh_window_context()
        if self._transition_t > 0.0:
            self._transition_t = max(0.0, self._transition_t - dt)
            if self._transition_t <= 0.0:
                self._transition_surf = None
                self._transition_mode = "fade"
        if clear_input:
            self.input.begin_frame()

    def draw(self, surf: pygame.Surface | None = None) -> pygame.Surface:
        """Рисует один кадр на `surf` (по умолчанию на `self.canvas`). Курсор и тосты — всегда поверх."""
        target = self.canvas if surf is None else surf
        from game.game.battle import BattleScene

        nt = getattr(self, "_native_text", None)
        nt_active = False
        if nt is not None and target is self.canvas:
            screen_size = self.screen.get_size() if getattr(self, "screen", None) is not None else (CANVAS_W, CANVAS_H)
            if screen_size != (CANVAS_W, CANVAS_H):
                br = self._compute_blit_rect()
                self._blit_rect = br
                nt_active = nt.begin(target, (br.w, br.h), CANVAS_W)
            else:
                nt.begin(target, screen_size, CANVAS_W)
        self._defer_cursor_to_present = False

        try:
            return self._draw_frame(target, BattleScene, nt if nt_active else None)
        finally:
            if nt is not None:
                nt.end()

    def _composite_slide_left(
        self,
        dst: pygame.Surface,
        left_src: pygame.Surface,
        right_src: pygame.Surface,
        edge_x: int,
        dim_alpha: int,
        shadow_width: int = 22,
    ) -> None:
        """Собирает кадр слайд-анимации слева через прямой доступ к пикселям `numpy`.

        Полностью избегает `SRCALPHA`-вуалей, `SRCALPHA`-тени и `blit(..., area=src_rect)`
        во время перехода: на Linux (SDL 2.32 / sdl2-compat / SDL3) именно эти операции
        могли прятать элементы настроек до окончания анимации.
        """
        tw_c, th_c = dst.get_size()
        ex = max(0, min(tw_c, int(edge_x)))
        dim_a = max(0, min(255, int(dim_alpha)))
        try:
            import numpy as np
            dst_px = pygame.surfarray.pixels2d(dst)
            left_is_dst = left_src is dst
            right_is_dst = right_src is dst
            left_slice = None
            if ex > 0:
                if left_is_dst:
                    left_slice = dst_px[tw_c - ex :, :].copy()
                else:
                    left_px = pygame.surfarray.pixels2d(left_src)
                    left_slice = left_px[tw_c - ex :, :].copy()
                    del left_px
            del dst_px
            if ex < tw_c:
                dst_rgb = pygame.surfarray.pixels3d(dst)
                if right_is_dst:
                    bg_slice = dst_rgb[ex:, :, :].astype(np.uint16)
                else:
                    right_rgb = pygame.surfarray.pixels3d(right_src)
                    bg_slice = right_rgb[ex:, :, :].astype(np.uint16)
                    del right_rgb
                if dim_a > 0:
                    keep = np.uint16(255 - dim_a)
                    bg_slice = (bg_slice * keep) >> 8
                sh_w = min(int(shadow_width), tw_c - ex)
                if sh_w > 0:
                    sh_curve = getattr(self, "_slide_sh_curve", None)
                    if sh_curve is None or len(sh_curve) != int(shadow_width):
                        xs = np.arange(int(shadow_width), dtype=np.float32) / float(max(1, int(shadow_width)))
                        sh_curve = np.round(256.0 * (1.0 - (125.0 / 255.0) * (1.0 - xs) ** 2)).astype(np.uint16)
                        self._slide_sh_curve = sh_curve
                    bg_slice[:sh_w, :, :] = (bg_slice[:sh_w, :, :] * sh_curve[:sh_w, None, None]) >> 8
                dst_rgb[ex:, :, :] = bg_slice.astype(np.uint8)
                del dst_rgb
            if left_slice is not None:
                dst_px = pygame.surfarray.pixels2d(dst)
                dst_px[:ex, :] = left_slice
                del dst_px
            if dst.get_masks()[3] != 0:
                dst_a = pygame.surfarray.pixels_alpha(dst)
                dst_a[:] = 255
                del dst_a
            return
        except (ImportError, ValueError, pygame.error):
            pass
        # Резервный путь через blit (если numpy/surfarray недоступен).
        if left_src is dst:
            left_src = dst.copy()
        if right_src is not dst:
            dst.blit(right_src, (0, 0))
        if dim_a > 0:
            dim_s = getattr(self, "_slide_dim_buf", None)
            if dim_s is None or dim_s.get_size() != (tw_c, th_c):
                dim_s = pygame.Surface((tw_c, th_c), pygame.SRCALPHA)
                self._slide_dim_buf = dim_s
            dim_s.fill((4, 6, 14, dim_a))
            dst.blit(dim_s, (0, 0))
        if ex > 0:
            sh_full = self._slide_shadow_surface(th_c, shadow_width)
            sh_w = min(shadow_width, tw_c - ex)
            if sh_w > 0:
                dst.blit(sh_full, (ex, 0), pygame.Rect(0, 0, sh_w, th_c))
            dst.blit(left_src, (0, 0), pygame.Rect(tw_c - ex, 0, ex, th_c))

    def _slide_shadow_surface(self, height: int, width: int = 22) -> pygame.Surface:
        cache = getattr(self, "_slide_shadow_cache", None)
        if cache is not None and cache.get_size() == (width, height):
            return cache
        sh_s = pygame.Surface((width, height), pygame.SRCALPHA)
        for sx in range(width):
            a_s = int(round(125 * (1.0 - sx / float(width)) ** 2))
            pygame.draw.line(sh_s, (0, 0, 0, a_s), (sx, 0), (sx, height))
        self._slide_shadow_cache = sh_s
        return sh_s

    def _draw_frame(self, target: pygame.Surface, BattleScene, nt) -> pygame.Surface:
        # В бою и в сценах с полным непрозрачным фоном (`draw_bg`) экономим лишний fill 1280×720.
        if not isinstance(self.scene, BattleScene) and not getattr(self.scene, "opaque_bg", False):
            target.fill((14, 18, 30))

        if self.scene is not None:
            self.scene.draw(target)

        # Слои стека поверх паузы боя (каждый рисует свой собственный фон поверх замороженного боя):
        for s in self.scene_stack:
            s.draw(target)

        # Эмоции рисуем поверх сцен (в бою разделяя мировые через камеру и экранные).
        # Субтитры Фам Суль — ПОВЕРХ эмоций: отдельным слоем сразу после частиц,
        # чтобы летящие эмоции не накрывали читаемый текст снизу экрана:
        b_now = self.scene if isinstance(self.scene, BattleScene) else None
        from game.game.death_timing import phase_at, white_alpha_at
        hidden_fx = b_now is not None and (
            (b_now.state == "dead" and phase_at(b_now.death_t) == "vhs") or
            (b_now.state == "retry" and b_now.retry_tl is not None and (
                white_alpha_at(b_now.retry_t, b_now.retry_tl) > 0 or
                (b_now.retry_respawned and b_now.retry_t < float(b_now.retry_tl.get(
                    "ui_reveal_end", b_now.retry_tl["white_fade_out_end"])))
            ))
        )
        if b_now is not None and self.video_overlay is None and not self.scene_stack and not hidden_fx:
            self.emote_sys.draw(target, b_now.camera, screen_layer=False)
            self.emote_sys.draw(target, None, screen_layer=True)
            b_now.draw_subtitles_layer(target)
        elif b_now is None and self.video_overlay is None and not self.scene_stack:
            # Мировые эмоции-частицы для сцен с собственной камерой (лес, погоня за Сахуром):
            # сцена сама объявляет `emote_camera`, иначе эмоции просто некуда проецировать.
            cam_scene = getattr(self.scene, "emote_camera", None)
            if cam_scene is not None:
                self.emote_sys.draw(target, cam_scene, screen_layer=False)
            # Вне боя показываем экранные эмоции, летящие от кликов в музеях, меню и на концовках:
            self.emote_sys.draw(target, None, screen_layer=True)
            self.emote_sys.draw(target, None, screen_layer=False)

        # Видеоплеер поверх всего (сам рисует тёмную вуаль, окно, кадры и свои кнопки):
        if self.video_overlay is not None and not self.video_overlay.closed:
            self.video_overlay.draw(target)
            self.emote_sys.draw(target, None, screen_layer=True)

        # Плавный переход между экранами: слайд слева для настроек, кросс-фейд для остальных сцен.
        if self._transition_surf is not None and self._transition_t > 0.0:
            frac = max(0.0, min(1.0, self._transition_t / max(0.01, self._transition_dur)))
            t_mode = getattr(self, "_transition_mode", "fade")
            prev = self._transition_surf
            if prev.get_size() != target.get_size():
                prev = pygame.transform.smoothscale(prev, target.get_size())
            tw_c, th_c = target.get_size()
            if t_mode == "slide_in_left":
                progress = 1.0 - frac
                eased = 1.0 - (1.0 - progress) ** 3
                dx = -int(round((1.0 - eased) * tw_c))
                edge_x = tw_c + dx
                if edge_x < tw_c:
                    dim_a = int(round(90 * eased))
                    self._composite_slide_left(target, target, prev, edge_x, dim_a, shadow_width=22)
                    if nt is not None and nt.used and nt.surf is not None:
                        dx_nt = -int(round((1.0 - eased) * nt.surf.get_width()))
                        nt.shift_x(dx_nt)
            elif t_mode == "slide_out_left":
                progress = 1.0 - frac
                eased = 1.0 - (1.0 - progress) ** 3
                dx = -int(round(eased * tw_c))
                edge_x = tw_c + dx
                if edge_x > 0:
                    if nt is not None and nt.used:
                        nt.occlude_rect((0, 0, edge_x, th_c))
                    dim_a = int(round(80 * (1.0 - eased)))
                    self._composite_slide_left(target, prev, target, edge_x, dim_a, shadow_width=22)
            else:
                # Квадратичное затухание: старт мягкий, уходит быстро и без «мыльного» хвоста.
                t_alpha = int(round(255 * (frac * frac)))
                if t_alpha > 0:
                    if nt is not None:
                        nt.dim(t_alpha)
                    if (prev.get_flags() & pygame.SRCALPHA) or prev.get_masks()[3] != 0:
                        from game.core.utils import apply_alpha_safe
                        target.blit(apply_alpha_safe(prev, t_alpha), (0, 0))
                    else:
                        prev.set_alpha(t_alpha)
                        target.blit(prev, (0, 0))
        if getattr(self, "_skip_hud_for_snap", False):
            return target
        if target is self.canvas:
            self._has_drawn_frame = True

        # Полноэкранный эдит (шахматы): ни тостов, ни курсора поверх кадра.
        clean_video = self.video_overlay is not None and not self.video_overlay.closed \
            and getattr(self.video_overlay, "mode", "") == "fullscreen"

        # Тосты ачивок:
        if not hidden_fx and not clean_video:
            self.toasts.draw(target)

        # Мини-FPS если включён в настройках:
        if self.settings.get("show_fps", False):
            from game.core.utils import draw_text
            draw_text(target, self.fonts.current(13), f"{self.fps_real:.0f} FPS", (CANVAS_W - 10, 8), (170, 255, 170), anchor="topright", outline=2)

        if self.console.is_open:
            self.console.draw(target)
        if self.wipe_confirm_overlay is not None:
            self.wipe_confirm_overlay.draw(target)
        # Плашка подтверждения сохранения скриншота (F12 или команда `screenshot`):
        if self._shot_notice and time.monotonic() < self._shot_notice_until:
            from game.core.utils import draw_round_panel, draw_text

            f_nt = self.fonts.current(13)
            label = self._shot_notice[:90]
            tw, th_h = f_nt.size(label)
            box = pygame.Rect(16, CANVAS_H - th_h - 26, tw + 26, th_h + 14)
            draw_round_panel(target, box, fill=(16, 28, 22), border=(90, 230, 130), radius=10, width=2, shadow=True)
            draw_text(target, f_nt, label, (box.x + 13, box.y + 7), (170, 255, 190))

        # Курсор виден и поверх консоли/подтверждения удаления. На заставке его прячем, чтобы не мешал анимации.
        show_over = self.console.is_open or self.wipe_confirm_overlay is not None
        if (getattr(self.scene, "hide_cursor", False) or clean_video) and not show_over:
            pygame.mouse.set_visible(False)
        elif (not hidden_fx or show_over) and not clean_video and getattr(self, "mouse_in_window", True):
            if nt is not None and nt.used:
                # Курсор рисуем в present() поверх нативного текста!
                self._defer_cursor_to_present = True
            else:
                self.cursor_ctrl.draw(target)
        return target

    def present(self) -> None:
        """Выводит холст 1280×720 на окно с сохранением пропорций и вызывает `pygame.display.flip()`."""
        screen_size = self.screen.get_size()
        if screen_size != (CANVAS_W, CANVAS_H):
            br = self._compute_blit_rect()
            self._blit_rect = br
            sw, sh = screen_size
            # Заливаем чёрным только полосы letterbox/pillarbox, если они вообще есть:
            if br.x > 0:
                self.screen.fill((0, 0, 0), (0, 0, br.x, sh))
                self.screen.fill((0, 0, 0), (br.right, 0, sw - br.right, sh))
            if br.y > 0:
                self.screen.fill((0, 0, 0), (0, 0, sw, br.y))
                self.screen.fill((0, 0, 0), (0, br.bottom, sw, sh - br.bottom))
            # При уменьшении «пиксельный» режим выбрасывает строки и рвёт тонкие буквы — тогда сглаживаем всегда.
            # Исключение — День 3: его пиксель-мир (тайлы 64px и мелкий спрайт
            # Димаса) сглаживание превращает в мыло, особенно в магазине у
            # Навального. Для него всегда nearest, настройка сглаживания —
            # для остальных сцен.
            smooth = (self.settings.get("smooth_scaling", False) or br.w < CANVAS_W) \
                and getattr(self.scene, "name", "") != "story_day3"
            scaler = pygame.transform.smoothscale if smooth else pygame.transform.scale
            target_size = (br.w, br.h)
            nt = getattr(self, "_native_text", None)
            nt_used = bool(nt is not None and nt.used)
            defer_cur = bool(getattr(self, "_defer_cursor_to_present", False))
            if not nt_used and not defer_cur and br.x == 0 and br.y == 0 and target_size == screen_size:
                # Быстрый прямой путь без оверлея: масштабируем сразу в экранный буфер.
                try:
                    scaler(self.canvas, target_size, self.screen)
                except (ValueError, pygame.error):
                    scaled = getattr(self, "_present_buf", None)
                    if scaled is None or scaled.get_size() != target_size or scaled.get_bitsize() != self.canvas.get_bitsize():
                        scaled = pygame.Surface(target_size, 0, self.canvas)
                        self._present_buf = scaled
                    scaler(self.canvas, target_size, scaled)
                    self.screen.blit(scaled, br)
            else:
                # Когда наложен нативный Hi-DPI текст (`Fira Code`) или отложенный курсор,
                # собираем весь кадр на непрозрачном XRGB-буфере (`flags=0`, `Amask=0`) и
                # выводим одним blit на `self.screen`: на Linux (SDL 2.32 / sdl2-compat / SDL3)
                # прямой blit `SRCALPHA` поверх `self.screen` при `dst_A == 0` заменяет
                # пиксели спрайтов чёрными/цветными прямоугольниками.
                scaled = getattr(self, "_present_buf", None)
                if scaled is None or scaled.get_size() != target_size or scaled.get_bitsize() != self.canvas.get_bitsize():
                    scaled = pygame.Surface(target_size, 0, self.canvas)
                    self._present_buf = scaled
                scaler(self.canvas, target_size, scaled)
                if nt_used:
                    nt.composite_onto(scaled, scaled.get_rect())
                if defer_cur:
                    self._defer_cursor_to_present = False
                    sc = br.w / float(max(1, CANVAS_W))
                    self.cursor_ctrl.draw(scaled, scale=sc, offset=(0, 0))
                self.screen.blit(scaled, br)
        else:
            self.screen.blit(self.canvas, (0, 0))
            if getattr(self, "_defer_cursor_to_present", False):
                self._defer_cursor_to_present = False
                self.cursor_ctrl.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        """Живой цикл игры 60 FPS (`python main.py` → здесь)."""
        dt = 1.0 / FPS
        self.music.use_audio_clock = True
        try:
            self._run_loop(dt)
        except KeyboardInterrupt:
            pass
        finally:
            self.quit()

    def _run_loop(self, dt: float) -> None:
        while self.running:
            fps_cap = max(0, int(self.settings.get("fps_limit", 0)))
            # Не даём логике прыгать на секунды после долгого кадра (загрузка/драйвер):
            # иначе таймеры атак и покачивания могут прокрутиться слишком большим шагом.
            dt = min(self.clock.tick(fps_cap) / 1000.0, 0.1)  # 0 = без ограничения
            measured = self.clock.get_fps()
            if measured > 0.0:
                self.fps_real = measured
            self.handle_window_events()
            if self.input.quit_requested:
                break
            self.step(dt, clear_input=True)
            self.draw(self.canvas)
            self.present()


    def quit(self) -> None:
        """Аккуратное закрытие: сохраняем профиль и настройки, глушим звуки и музыку (выполняется один раз)."""
        if getattr(self, "_quitted", False):
            return
        self._quitted = True
        if not getattr(self, "_skip_save_on_quit", False):
            try:
                self.profile.save()
                self.settings.save()
                self._emit_debug("Профиль и настройки сохранены на диск. Завершение работы игры.", tag="QUIT", tag_color=Colors.GRAY, text_color=Colors.GRAY)
            except Exception:
                pass
            try:
                self.console.save_history()
            except Exception:
                pass
        else:
            self._emit_debug("Данные игры удалены; сохранение при выходе пропущено.", tag="QUIT", tag_color=Colors.YELLOW, text_color=Colors.YELLOW)
        self._cleanup_overlays_now()
        if self.scene is not None:
            try:
                self.scene.leave()
            except Exception:
                pass
        try:
            self.sounds.stop_all_effects()
            self.sounds.stop_vhs_noise()
            self.sounds.stop_rezero()
            self.music.stop()
        except Exception:
            pass
        self.running = False
