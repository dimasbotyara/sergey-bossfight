# -*- coding: utf-8 -*-
"""Настройки игры: громкость, шрифт (Pixeloid по умолчанию), видео, управление, курсоры."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .config import FONT_OPTIONS, UI_THEMES, get_data_dir, get_config_dir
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
    # Шрифт и субтитры (по умолчанию Pixeloid!)
    "font_id": "pixeloid",
    "ui_scale": 1.0,
    "show_subtitles": True,
    "subtitle_size": 1.0,
    # Экран
    "fullscreen": False,
    "show_fps": False,
    "vsync": False,
    # Доступность и эффекты
    "screen_shake": 1.0,
    "drop_fx_intensity": 1.0,
    "reduce_flashes": False,
    "show_damage_numbers": True,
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
    "tutorial_completed": False,
    "console_language": "ru",  # пока интерфейс игры существует только на русском
    "difficulty": "normal",
    # Управление
    "bindings": make_default_bindings(),
}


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
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for k, v in raw.items():
                        if k == "bindings" and isinstance(v, dict):
                            base = make_default_bindings()
                            for act, binds in v.items():
                                if act in base and isinstance(binds, list) and binds:
                                    clean = []
                                    for b in binds:
                                        if not isinstance(b, dict):
                                            continue
                                        if b.get("kind") == "mouse":
                                            clean.append({"kind": "mouse", "button": int(b.get("button", 1))})
                                        elif "scancode" in b:
                                            clean.append({
                                                "kind": "key",
                                                "key": int(b.get("key", 0)),
                                                "scancode": int(b.get("scancode", 0)),
                                            })
                                    if clean:
                                        merged["bindings"][act] = clean
                        elif k in merged and k != "version":
                            merged[k] = v
        except (OSError, ValueError, TypeError) as exc:
            print(f"[настройки] не удалось прочитать {self.path}: {exc}")
        # Санитизация значений
        for key in (
            "master_volume", "music_volume", "sfx_volume", "meme_volume",
            "ui_volume", "video_volume", "emote_density",
        ):
            merged[key] = max(0.0, min(1.0, float(merged.get(key, DEFAULT_SETTINGS[key]))))
        merged["tiktok_intensity"] = max(0.5, min(2.5, float(merged.get("tiktok_intensity", 1.0))))
        for key in ("screen_shake", "drop_fx_intensity"):
            merged[key] = max(0.0, min(1.5, float(merged.get(key, 1.0))))
        merged["cursor_scale"] = max(0.75, min(2.0, float(merged.get("cursor_scale", 1.0))))
        merged["subtitle_size"] = max(0.75, min(1.4, float(merged.get("subtitle_size", 1.0))))
        merged["ui_scale"] = max(0.85, min(1.25, float(merged.get("ui_scale", 1.0))))
        if merged.get("font_id") not in FONT_OPTIONS:
            merged["font_id"] = "pixeloid"
        if merged.get("ui_theme") not in UI_THEMES:
            merged["ui_theme"] = "bar"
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
            "video": ("fullscreen", "show_fps", "screen_shake", "reduce_flashes"),
            "font": ("font_id", "ui_scale", "show_subtitles", "subtitle_size"),
            "cursor": ("custom_cursor", "cursor_menu_id", "cursor_crosshair_id", "cursor_scale", "cursor_trail"),
            "fx": ("drop_fx_intensity", "show_damage_numbers", "emote_density"),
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
