# -*- coding: utf-8 -*-
"""Общие кирпичики заставок: пиксельный ник, тайминги песни и мелкие эффекты.

Ник рисуется не готовой надписью, а по клеткам пиксельной сетки шрифта PixeloidSans-Bold
(родной размер 9 px), поэтому любую букву можно крупно масштабировать без мыла,
разбить на блоки, уронить, покрутить или «собрать» из пикселей.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from game.core.config import CANVAS_H, CANVAS_W, asset
from game.core.utils import clamp

NICK = "dimasbotyara"

# Тайминги `sasha-tania-smeshnoi-zvuk.ogg`, замеренные по самому файлу:
DURATION = 5.6947          # 251136 семплов при 44100 Гц
DROP = 4.34                # дроп мелодии: атака с 4.334 с, полный удар на 4.352 с
FADE_FROM = 5.40           # последние ~0.3 с уходим в чёрное перед меню

# (секунда, сила) — слышимые удары трека, под них «дышат» анимации
HITS = (
    (0.244, 0.5), (0.36, 1.0), (0.45, 0.6), (0.53, 0.6), (0.75, 1.2),
    (2.25, 0.8), (2.77, 0.6), (2.83, 0.6),
    (DROP, 1.6), (4.73, 0.8), (5.09, 0.8), (5.30, 0.7),
)

Color = tuple[int, int, int]


def beat(t: float, decay: float = 9.0) -> float:
    """Затухающая огибающая ударов: 0 в тишине, около силы удара сразу после него."""
    best = 0.0
    for at, power in HITS:
        if at <= t:
            best = max(best, power * math.exp(-(t - at) * decay))
    return best


def progress(t: float, start: float, end: float) -> float:
    """Доля пройденного отрезка [start, end] в пределах 0..1."""
    if end <= start:
        return 1.0 if t >= start else 0.0
    return clamp((t - start) / (end - start), 0.0, 1.0)


def shake(t: float, kicks) -> tuple[int, int]:
    """Тряска экрана: сумма затухающих толчков `(секунда, амплитуда_px)`."""
    amp = sum(a * math.exp(-(t - at) * 7.0) for at, a in kicks if at <= t)
    if amp < 0.6:
        return 0, 0
    return int(round(math.sin(t * 83.0) * amp)), int(round(math.cos(t * 97.0) * amp * 0.7))


def mix(a: Color, b: Color, k: float) -> Color:
    k = clamp(k, 0.0, 1.0)
    return (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k), int(a[2] + (b[2] - a[2]) * k))


_VEILS: dict[tuple, pygame.Surface] = {}


def veil(surf: pygame.Surface, color: Color, alpha: float) -> None:
    """Полупрозрачная заливка всего кадра (вспышка или уход в чёрное)."""
    a = int(clamp(alpha, 0, 255))
    if a <= 0:
        return
    key = (surf.get_size(), color)
    layer = _VEILS.get(key)
    if layer is None:
        layer = pygame.Surface(surf.get_size())
        layer.fill(color)
        _VEILS[key] = layer
    layer.set_alpha(a)
    surf.blit(layer, (0, 0))


def blurred_glow(shape: pygame.Surface, spread: int = 8) -> pygame.Surface:
    """Дешёвое свечение: уменьшаем и растягиваем обратно (для `BLEND_RGB_ADD`).

    `shape` — фигура на чёрном фоне; чёрное при сложении ничего не добавляет.
    """
    w, h = shape.get_size()
    small = pygame.transform.smoothscale(shape, (max(1, w // spread), max(1, h // spread)))
    small = pygame.transform.smoothscale(small, (max(1, w // (spread // 2 or 1)), max(1, h // (spread // 2 or 1))))
    return pygame.transform.smoothscale(small, (w, h))


def load_sticker(stem: str, height: int) -> pygame.Surface:
    """Вырезанный стикер Сергея (без фона), обрезанный по контуру и приведённый к высоте `height`."""
    img = pygame.image.load(str(asset("processed", "sergey", f"{stem}_cut.png"))).convert_alpha()
    img = img.subsurface(img.get_bounding_rect(min_alpha=18)).copy()
    width = max(1, round(img.get_width() * height / img.get_height()))
    return pygame.transform.smoothscale(img, (width, height))


@dataclass(frozen=True)
class Letter:
    index: int
    char: str
    cells: tuple[tuple[int, int], ...]   # клетки в сетке всего ника

    @property
    def left(self) -> int:
        return min(x for x, _ in self.cells)

    @property
    def right(self) -> int:
        return max(x for x, _ in self.cells) + 1

    @property
    def top(self) -> int:
        return min(y for _, y in self.cells)

    @property
    def bottom(self) -> int:
        return max(y for _, y in self.cells) + 1


class NickArt:
    """Ник «dimasbotyara» как набор букв из клеток пиксельной сетки."""

    def __init__(self, font: pygame.font.Font, text: str = NICK) -> None:
        raw: list[tuple[str, list[tuple[int, int]]]] = []
        for i, ch in enumerate(text):
            x0 = font.size(text[:i])[0]
            glyph = font.render(ch, False, (255, 255, 255), (0, 0, 0))
            w, h = glyph.get_size()
            raw.append((ch, [(x0 + x, y) for y in range(h) for x in range(w) if glyph.get_at((x, y))[0] > 127]))
        min_x = min(x for _, cells in raw for x, _ in cells)
        min_y = min(y for _, cells in raw for _, y in cells)
        self.letters = [
            Letter(i, ch, tuple((x - min_x, y - min_y) for x, y in cells))
            for i, (ch, cells) in enumerate(raw)
        ]
        self.cols = max(letter.right for letter in self.letters)
        self.rows = max(letter.bottom for letter in self.letters)
        self.body_rows = self.letters[0].bottom      # базовая линия (без хвостика «y»)
        self._surfaces: dict[tuple, pygame.Surface] = {}

    # --- геометрия ---------------------------------------------------------
    def origin(self, scale: float, center: tuple[float, float] = (CANVAS_W / 2, CANVAS_H / 2)) -> tuple[float, float]:
        """Левый верхний угол сетки, при котором ник стоит по центру `center`."""
        return center[0] - self.cols * scale / 2, center[1] - self.body_rows * scale / 2

    def letter_rect(self, letter: Letter, scale: int, origin: tuple[float, float]) -> pygame.Rect:
        """Прямоугольник поверхности буквы (по высоте — вся сетка, чтобы базовые линии совпадали)."""
        return pygame.Rect(round(origin[0] + letter.left * scale), round(origin[1]),
                           (letter.right - letter.left) * scale, self.rows * scale)

    def row_color(self, colors, row: int) -> Color:
        """Один цвет или вертикальный градиент `(верх, низ)` по строке сетки."""
        if len(colors) == 2:
            return mix(colors[0], colors[1], row / max(1, self.rows - 1))
        return colors

    # --- отрисовка ---------------------------------------------------------
    def paint(self, surf: pygame.Surface, scale: int, origin: tuple[float, float], colors, letters=None) -> None:
        ox, oy = round(origin[0]), round(origin[1])
        for letter in self.letters if letters is None else letters:
            for x, y in letter.cells:
                surf.fill(self.row_color(colors, y), (ox + x * scale, oy + y * scale, scale, scale))

    def letter_surface(self, letter: Letter, scale: int, colors) -> pygame.Surface:
        key = (letter.index, scale, tuple(colors))
        surf = self._surfaces.get(key)
        if surf is None:
            surf = pygame.Surface(((letter.right - letter.left) * scale, self.rows * scale), pygame.SRCALPHA)
            self.paint(surf, scale, (-letter.left * scale, 0), colors, [letter])
            self._surfaces[key] = surf
        return surf


class SplashVariant:
    """Одна вариация заставки. `draw(surf, t)` зависит только от времени `t` от начала трека."""

    key = ""
    title = ""
    own_ending = False          # True — вариант сам уводит экран в чёрное

    def __init__(self, nick: NickArt, rng: random.Random, fonts) -> None:
        self.nick = nick
        self.rng = rng
        self.fonts = fonts

    def sound_cues(self) -> list[tuple[float, str, float]]:
        """Дополнительные звуки поверх трека: `(секунда, ключ синтез-эффекта, громкость)`."""
        return []

    def draw(self, surf: pygame.Surface, t: float) -> None:  # pragma: no cover - интерфейс
        raise NotImplementedError
