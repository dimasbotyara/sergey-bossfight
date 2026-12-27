# -*- coding: utf-8 -*-
"""Устойчивость загрузки настроек к битым/вручную испорченным значениям.

Регрессионный тест: ранее любой нечисловой примитив (строка, список, None, True)
в числовом поле settings.json ронял загрузку игры (ValueError из `float(...)`),
а один битый «binding»-ключ отменял загрузку ВСЕХ остальных ключей.
"""
from __future__ import annotations

import json

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.core.settings import DEFAULT_SETTINGS, SettingsManager


def _load(tmp_path, raw):
    p = tmp_path / "settings.json"
    p.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    return SettingsManager(path=p, autosave=False)


def test_corrupt_numeric_fields_fall_back_to_default(tmp_path):
    sm = _load(tmp_path, {
        "master_volume": "high",           # строка вместо числа
        "music_volume": None,              # null вместо числа
        "sfx_volume": [0.5],               # список вместо числа
        "emote_density": "bad",
        "tiktok_intensity": "x",
        "screen_shake": None,
        "cursor_scale": [1, 2],
        "subtitle_size": True,
        "ui_scale": "nope",
    })
    # Повреждённые поля не роняют загрузку и откатываются к безопасным значениям
    assert sm.data["master_volume"] == DEFAULT_SETTINGS["master_volume"]
    assert sm.data["music_volume"] == DEFAULT_SETTINGS["music_volume"]
    assert sm.data["sfx_volume"] == DEFAULT_SETTINGS["sfx_volume"]
    assert sm.data["emote_density"] == DEFAULT_SETTINGS["emote_density"]
    assert sm.data["tiktok_intensity"] == DEFAULT_SETTINGS["tiktok_intensity"]
    assert sm.data["screen_shake"] == DEFAULT_SETTINGS["screen_shake"]
    assert sm.data["cursor_scale"] == DEFAULT_SETTINGS["cursor_scale"]
    assert sm.data["subtitle_size"] == DEFAULT_SETTINGS["subtitle_size"]
    assert sm.data["ui_scale"] == DEFAULT_SETTINGS["ui_scale"]


def test_in_range_values_are_preserved(tmp_path):
    sm = _load(tmp_path, {"master_volume": 0.42, "fps_limit": 120})
    assert sm.data["master_volume"] == 0.42
    assert sm.data["fps_limit"] == 120


def test_out_of_range_values_clamped(tmp_path):
    sm = _load(tmp_path, {"master_volume": 42.0, "cursor_scale": 99.0, "subtitle_size": 0.01})
    assert sm.data["master_volume"] == 1.0
    assert sm.data["cursor_scale"] == 2.0
    assert sm.data["subtitle_size"] == 0.75


def test_bad_binding_does_not_abort_other_keys(tmp_path):
    sm = _load(tmp_path, {
        "bindings": {
            "up": [
                {"kind": "key", "key": "x", "scancode": "y"},   # битая запись
                {"kind": "key", "key": 1, "scancode": 2},      # валидная
                {"kind": "mouse", "button": "z"},              # битая мышь
            ],
        },
        "master_volume": 0.77,   # ключ ПОСЛЕ bindings в перечислении, должен всё равно загрузиться
    })
    # Битая binding-запись отброшена, но валидная — сохранена
    assert sm.data["bindings"]["up"] == [{"kind": "key", "key": 1, "scancode": 2}]
    # Ключи после bindings продолжают загружаться (раньше весь блок глотался при сбое в bindings)
    assert sm.data["master_volume"] == 0.77


def test_last_companion_choice_survives_reload(tmp_path):
    path = tmp_path / "settings.json"
    settings = SettingsManager(path=path)
    settings.set("companion_choice", MODE_FAMSUL)

    reloaded = SettingsManager(path=path, autosave=False)
    assert reloaded.get("companion_choice") == MODE_FAMSUL
    assert DEFAULT_SETTINGS["companion_choice"] == MODE_ANYA


def test_invalid_companion_choice_falls_back_to_anya(tmp_path):
    sm = _load(tmp_path, {"companion_choice": "unknown-companion"})
    assert sm.get("companion_choice") == MODE_ANYA


def test_nan_and_inf_fall_back_to_default(tmp_path):
    # NaN/Inf не могут попасть в JSON напрямую, но `_safe_float` их защищает:
    sm = _load(tmp_path, {"master_volume": float("nan"), "ui_scale": float("inf")})
    assert sm.data["master_volume"] == DEFAULT_SETTINGS["master_volume"]
    assert sm.data["ui_scale"] == DEFAULT_SETTINGS["ui_scale"]
