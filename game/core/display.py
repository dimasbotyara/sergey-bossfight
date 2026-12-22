# -*- coding: utf-8 -*-
"""Размер окна: автоопределение по монитору и список разрешений для выбора.

Холст игры всегда 1280×720; здесь решается только, в окно какого размера его растянуть.
"""
from __future__ import annotations

import os
import sys

from game.core.config import CANVAS_H, CANVAS_W

STANDARD_SIZES = ((960, 540), (1280, 720), (1366, 768), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160))
# Из чего выбирает «Авто» в окне. 1366×768 тут не нужен: почти те же 1280×720, но с искажёнными пикселями.
AUTO_SIZES = ((1280, 720), (1600, 900), (1920, 1080), (2560, 1440))
FRAME_RESERVE = 80          # заголовок окна и панель задач, если система не говорит точнее


def enable_dpi_awareness() -> None:
    """Вызывать до `pygame.init()`.

    Windows с масштабом экрана 125–200% иначе сама растягивает окно игры, и всё мылится,
    а размер монитора определяется неверно. На других системах ничего не делает.
    """
    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")


def windows_usable_area() -> tuple[int, int] | None:
    """Windows: сколько места под содержимое окна без панели задач, заголовка и рамки."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        area = wintypes.RECT()
        if not user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0):   # SPI_GETWORKAREA
            return None
        frame = user32.GetSystemMetrics(33) + user32.GetSystemMetrics(92)         # рамка окна
        caption = user32.GetSystemMetrics(4)                                      # заголовок
        return int(area.right - area.left), int(area.bottom - area.top) - caption - 2 * frame
    except (AttributeError, OSError, ValueError):
        return None


def auto_window_size(desktop: tuple[int, int], usable: tuple[int, int] | None = None) -> tuple[int, int]:
    """Самое большое стандартное окно 16:9, которое целиком помещается на мониторе."""
    width, height = desktop
    max_w, max_h = usable or (width, height - FRAME_RESERVE)
    fitting = [(w, h) for w, h in AUTO_SIZES if w <= max_w and h <= max_h]
    if fitting:
        return fitting[-1]
    if width >= CANVAS_W and height >= CANVAS_H:
        return (CANVAS_W, CANVAS_H)     # ноутбук 1366×768: родной размер холста лучше чуть сжатого
    w = max(640, min(max_w, max_h * 16 // 9)) // 16 * 16
    return (w, w * 9 // 16)


def resolution_options(desktops: list[tuple[int, int]], current: tuple[int, int]) -> list[tuple[int, int]]:
    """Стандартные размеры не больше основного монитора, сами мониторы и текущий выбор."""
    width, height = desktops[0]
    values = {(w, h) for w, h in STANDARD_SIZES if w <= width and h <= height}
    values.update(desktops)
    values.add(current)
    return sorted(values, key=lambda size: (size[0] * size[1], size))
