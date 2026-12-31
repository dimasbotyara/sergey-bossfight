# -*- coding: utf-8 -*-
"""Настройки игры: громкость, шрифт (Pixeloid по умолчанию), видео, управление, курсоры."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .config import FONT_OPTIONS, MODE_ANYA, MODE_FAMSUL, UI_THEMES, get_data_dir, get_config_dir
from .input_state import make_default_bindings

SETTINGS_FILENAME = "settings.json"

DEFAULT_SETTINGS: dict = {
    "version": 2,
    # Звук (0..1)
    "master_volume": 0.85,
    "music_volume": 0.62,
    "sfx_volume": 0.78,
    "meme_volume": 0.78,
    "ui_volume": 0.72,
    "video_volume": 0.78,
    # Громкость плеера Mommy ASMR (вкладка автора в настройках):
    "asmr_volume": 0.8,
    # Шрифт и субтитры (по умолчанию Pixeloid!)
    "font_id": "pixeloid",
    "ui_scale": 1.0,
    "show_subtitles": True,
    "subtitle_size": 1.0,
    # Экран и графика (холст остаётся 1280×720, окно масштабирует его с сохранением пропорций):
    "display_mode": "windowed",       # windowed | fullscreen | borderless
    "resolution_auto": True,          # размер окна определяется по монитору
    "resolution": [1280, 720],        # ручной выбор: размер окна / разрешение fullscreen
    "fullscreen": False,              # обратная совместимость со старыми settings.json
    "fps_limit": 0,                   # 0 — без лимита (по умолчанию); отдельно от оверлея show_fps
    "smooth_scaling": False,          # сглаживание при масштабировании canvas
    "show_fps": False,
    "dynamic_window_title": True,     # менять заголовок окна под текущий экран / бой / настройки / смерть
    "vsync": False,
    "hw_accel": True,                 # аппаратный SDL2/GPU вывод (pygame.SCALED с авто-fallback)
    # Доступность и эффекты
    "screen_shake": 1.0,
    "drop_fx_intensity": 1.0,
    "reduce_flashes": False,
    "show_damage_numbers": True,
    # Кровь: спрайты димаса с ранами по мере потери HP и брызги при уроне. По умолчанию ВЫКЛ.
    "show_blood": False,
    "sergey_background": True,  # эксперимент: оригинальные фотографии с фоном
    "emote_density": 1.0,
    # Курсоры
    "custom_cursor": True,
    "cursor_menu_id": 26,
    "cursor_crosshair_id": 122,
    "cursor_scale": 1.0,
    "cursor_trail": False,
    # Видео-мемы
    "tiktok_enabled": True,
    "tiktok_intensity": 1.0,
    # Диалоги
    "dialogue_text_speed": 58,  # символов в секунду; 0 — сразу вся строка
    "show_intro_on_retry": False,
    # Тема интерфейса и сложность по умолчанию
    "ui_theme": "bar",
    "audio_setup_done": False,
    "font_setup_done": False,
    "blood_setup_done": False,   # первичное меню «показывать ли кровь» пройдено
    "tutorial_completed": False,
    "console_language": "ru",  # пока интерфейс игры существует только на русском
    # Новичкам по умолчанию — самая первая и щадящая сложность «Прогулка».
    "difficulty": "story",
    # Последний выбранный в главном меню компаньон («Сергей + Аня / Фам Суль»).
    # Без этого ключа `load()` отбрасывал значение из settings.json при перезапуске.
    "companion_choice": MODE_ANYA,
    # Управление
    "bindings": make_default_bindings(),
}


def _safe_float(value, default: float) -> float:
    """Безопасно приводит значение настроек к float; при любой ошибке возвращает `default`.

    Настройки лежат в JSON, который может быть испорчен или отредактирован вручную.
    Любой нечисловой/неподходящий элемент НЕ должен ронять загрузку игры.
    """
    import math

    try:
        f = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    return f if math.isfinite(f) else float(default)


class SettingsManager:
    """Хранит словарь `data`, грузит и сохраняет его в JSON."""

    def __init__(self, path: Path | None = None, autosave: bool = True) -> None:
        self.path = path or (get_config_dir() / SETTINGS_FILENAME)
        if path is None and not self.path.exists():
            old = get_data_dir() / SETTINGS_FILENAME
            if old.exists() and old != self.path:
                import shutil
                try:
                    shutil.copy2(old, self.path)
                except OSError:
                    pass  # Старый файл недоступен: останутся настройки по умолчанию.
        self.autosave = autosave
        self.data = copy.deepcopy(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> None:
        merged = copy.deepcopy(DEFAULT_SETTINGS)
        display_mode_was_saved = False
        resolution_auto_was_saved = False
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    display_mode_was_saved = "display_mode" in raw
                    resolution_auto_was_saved = "resolution_auto" in raw
                    for k, v in raw.items():
                        if k == "bindings" and isinstance(v, dict):
                            base = make_default_bindings()
                            for act, binds in v.items():
                                if act in base and isinstance(binds, list) and binds:
                                    clean = []
                                    for b in binds:
                                        if not isinstance(b, dict):
                                            continue
                                        try:
                                            if b.get("kind") == "mouse":
                                                clean.append({"kind": "mouse", "button": int(b.get("button", 1))})
                                            elif "scancode" in b:
                                                clean.append({
                                                    "kind": "key",
                                                    "key": int(b.get("key", 0)),
                                                    "scancode": int(b.get("scancode", 0)),
                                                })
                                        except (TypeError, ValueError, OverflowError):
                                            # Одна битая биндинг-запись не должна отменять остальные настройки
                                            continue
                                    if clean:
                                        merged["bindings"][act] = clean
                        elif k in merged and k != "version":
                            merged[k] = v
        except (OSError, ValueError, TypeError) as exc:
            print(f"[настройки] не удалось прочитать {self.path}: {exc}")
        # Санитизация значений
        for key in (
            "master_volume", "music_volume", "sfx_volume", "meme_volume",
            "ui_volume", "video_volume", "asmr_volume", "emote_density",
        ):
            merged[key] = max(0.0, min(1.0, _safe_float(merged.get(key, DEFAULT_SETTINGS[key]), DEFAULT_SETTINGS[key])))
        merged["tiktok_intensity"] = max(0.5, min(2.5, _safe_float(merged.get("tiktok_intensity", 1.0), 1.0)))
        for key in ("screen_shake", "drop_fx_intensity"):
            merged[key] = max(0.0, min(1.5, _safe_float(merged.get(key, 1.0), 1.0)))
        merged["cursor_scale"] = max(0.75, min(2.0, _safe_float(merged.get("cursor_scale", 1.0), 1.0)))
        merged["subtitle_size"] = max(0.75, min(1.4, _safe_float(merged.get("subtitle_size", 1.0), 1.0)))
        merged["ui_scale"] = max(0.85, min(1.25, _safe_float(merged.get("ui_scale", 1.0), 1.0)))
        # Миграция старого переключателя fullscreen и проверка новых графических значений:
        if not display_mode_was_saved:
            merged["display_mode"] = "fullscreen" if bool(merged.get("fullscreen", False)) else "windowed"
        if merged.get("display_mode") not in ("windowed", "fullscreen", "borderless"):
            merged["display_mode"] = "windowed"
        merged["fullscreen"] = merged["display_mode"] == "fullscreen"
        raw_resolution = merged.get("resolution", [1280, 720])
        if isinstance(raw_resolution, str):
            try:
                raw_resolution = [int(p.strip()) for p in raw_resolution.lower().replace("×", "x").split("x", 1)]
            except (ValueError, TypeError):
                raw_resolution = [1280, 720]
        if not isinstance(raw_resolution, (list, tuple)) or len(raw_resolution) != 2:
            raw_resolution = [1280, 720]
        try:
            rw, rh = int(raw_resolution[0]), int(raw_resolution[1])
        except (TypeError, ValueError, OverflowError):
            rw, rh = 1280, 720
        merged["resolution"] = [max(640, min(7680, rw)), max(360, min(4320, rh))]
        if not resolution_auto_was_saved:
            # Старый файл: авто — только тем, кто разрешение не менял.
            merged["resolution_auto"] = merged["resolution"] == DEFAULT_SETTINGS["resolution"]
        merged["resolution_auto"] = bool(merged["resolution_auto"])
        try:
            fps_limit = int(merged.get("fps_limit", 0))
        except (TypeError, ValueError, OverflowError):
            fps_limit = 0
        merged["fps_limit"] = 0 if fps_limit == 0 else max(15, min(360, fps_limit))
        merged["smooth_scaling"] = bool(merged.get("smooth_scaling", False))
        merged["vsync"] = bool(merged.get("vsync", False))
        merged["hw_accel"] = bool(merged.get("hw_accel", True))
        merged["audio_setup_done"] = bool(merged.get("audio_setup_done", False))
        merged["show_blood"] = bool(merged.get("show_blood", False))
        merged["blood_setup_done"] = bool(merged.get("blood_setup_done", False))
        if merged.get("font_id") not in FONT_OPTIONS:
            merged["font_id"] = "pixeloid"
        if merged.get("ui_theme") not in UI_THEMES:
            merged["ui_theme"] = "bar"
        if merged.get("companion_choice") not in (MODE_ANYA, MODE_FAMSUL):
            merged["companion_choice"] = MODE_ANYA
        self.data = merged

    def save(self) -> bool:
        if not self.autosave:
            return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
            return True
        except OSError as exc:
            print(f"[настройки] не удалось сохранить: {exc}")
            return False

    def get(self, key: str, default=None):
        return self.data.get(key, DEFAULT_SETTINGS.get(key, default))

    def __getitem__(self, key: str):
        return self.get(key)

    def set(self, key: str, value, save: bool = True) -> None:
        self.data[key] = value
        if save:
            self.save()

    def adjust(self, key: str, delta: float, lo: float = 0.0, hi: float = 1.0) -> float:
        val = max(lo, min(hi, round(float(self.data.get(key, 0.0)) + delta, 3)))
        self.set(key, val)
        return val

    @property
    def bindings(self) -> dict:
        return self.data["bindings"]

    def bindings_for(self, action: str) -> list[dict]:
        return self.data["bindings"].get(action, DEFAULT_SETTINGS["bindings"].get(action, []))

    def reset_bindings(self, action: str | None = None) -> None:
        fresh = make_default_bindings()
        if action is None:
            self.data["bindings"] = fresh
        elif action in fresh:
            self.data["bindings"][action] = fresh[action]
        self.save()

    def reset_settings(self, section: str = "all") -> None:
        defaults = copy.deepcopy(DEFAULT_SETTINGS)
        groups = {
            "audio": (
                "master_volume", "music_volume", "sfx_volume", "meme_volume", "ui_volume", "video_volume",
            ),
            "video": ("display_mode", "resolution_auto", "resolution", "fullscreen", "fps_limit", "vsync", "hw_accel", "smooth_scaling", "show_fps", "dynamic_window_title", "screen_shake", "reduce_flashes"),
            "font": ("font_id", "ui_scale", "show_subtitles", "subtitle_size"),
            "cursor": ("custom_cursor", "cursor_menu_id", "cursor_crosshair_id", "cursor_scale", "cursor_trail"),
            "fx": ("drop_fx_intensity", "show_damage_numbers", "show_blood", "emote_density"),
            "dialogue": ("dialogue_text_speed", "show_intro_on_retry"),
            "tiktok": ("tiktok_enabled", "tiktok_intensity"),
            "bindings": ("bindings",),
            "all": tuple(DEFAULT_SETTINGS.keys()),
        }
        for k in groups.get(section, groups["all"]):
            if k == "version":
                continue
            self.data[k] = copy.deepcopy(defaults[k])
        self.save()
