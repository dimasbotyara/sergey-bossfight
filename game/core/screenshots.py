# -*- coding: utf-8 -*-
"""Сохранение скриншотов игры (`F12`, команда `screenshot` в консоли и внешний скрипт).

Кадры берутся с игрового холста (`App.canvas`, всегда 1280×720) через `pygame.image.save`,
поэтому работают и в настоящем окне, и в headless-режиме (`SDL_VIDEODRIVER=dummy`) без единой
дополнительной зависимости (никаких PIL, pyautogui, mss или scrot).
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import pygame

from game.core.config import get_data_dir

_SAFE_NAME_RE = re.compile(r"[^\w\- .]+", flags=re.UNICODE)


def get_screenshots_dir(data_dir: str | Path | None = None) -> Path:
    """Папка для пользовательских скриншотов в каталоге данных игры (`.../screenshots/`)."""
    base = Path(data_dir) if data_dir is not None else get_data_dir()
    p = base / "screenshots"
    p.mkdir(parents=True, exist_ok=True)
    return p


def sanitize_filename(name: str | None, prefix: str = "screenshot") -> str:
    """Оставляет безопасное имя файла без переходов вверх по каталогам (`..`, `/` и т.п.)."""
    raw = str(name or "").strip()
    if not raw:
        stamp = time.strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{stamp}"
    # Отсекаем любые пути — берём только последний компонент после / или \:
    raw = re.split(r"[\\/]", raw)[-1]
    raw = raw.rstrip(". ")
    raw = _SAFE_NAME_RE.sub("_", raw)
    while raw.startswith("."):
        raw = raw[1:]
    if raw.lower().endswith(".png"):
        raw = raw[:-4].rstrip(" .")
    raw = raw[:64].strip(" .")
    if not raw:
        raw = f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}"
    return raw


def save_screenshot(
    surface: pygame.Surface,
    *,
    data_dir: str | Path | None = None,
    name: str | None = None,
    directory: str | Path | None = None,
) -> Path:
    """Сохраняет `surface` в PNG и возвращает путь к созданному файлу.

    Пользовательские скриншоты никогда не перезаписывают друг друга: если имя занято,
    к нему добавляется суффикс `_2`, `_3`, … .
    """
    out_dir = Path(directory) if directory is not None else get_screenshots_dir(data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base_name = sanitize_filename(name)
    path = out_dir / f"{base_name}.png"
    n = 2
    while path.exists():
        path = out_dir / f"{base_name}_{n}.png"
        n += 1
    pygame.image.save(surface, str(path))
    return path
