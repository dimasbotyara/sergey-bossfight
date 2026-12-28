# -*- coding: utf-8 -*-
"""Чёткий (не «мыльный») текст без изменения кегля и вёрстки.

Pixeloid нарисован на сетке 9 пикселей на кегль. На других
размерах FreeType сглаживает буквы в серую кашу, а без сглаживания рвёт тонкие штрихи.
`PixelFont` берёт каждую букву в родном размере (там она идеальна) и растягивает
пиксельную сетку до нужного кегля только целыми пикселями, подбирая ширину столбцов
и строк так, чтобы штрихи выходили одинаковой толщины. Позиции букв, `size()` и
`get_height()` берутся у FreeType, поэтому переносы строк и вёрстка не меняются.

`SharpFont` — сглаживание с усиленным контрастом, без широкой серой каймы: для
векторных шрифтов (Fira Code) и как запасной вариант для пиксельных.
"""
from __future__ import annotations

from collections import OrderedDict
from itertools import count, product
from pathlib import Path

try:
    import numpy as np
except ImportError:  # старый CPU без рабочего NumPy
    np = None
import pygame

# Родной размер пиксельной сетки шрифта (кегль, при котором 1 пиксель дизайна = 1 пиксель экрана).
PIXEL_GRIDS = {
    "PixeloidSans.ttf": 9,
    "PixeloidSans-Bold.ttf": 9,
}

# Буквы, по которым считается, в каких строках сетки проходят горизонтальные штрихи.
_STROKE_SAMPLE = (
    "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдежзиклмнопрстуфхцчшщъыьэюя"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
)
_CACHE_BYTES = 24 * 1024 * 1024    # готовые строки всех кеглей вместе (это несколько экранов сплошного текста)
_EDGE_LUT = (
    np.clip((np.arange(256) - 51) * 255 / 153, 0, 255).astype(np.uint8)
    if np is not None else None
)  # 0.2..0.8 → 0..1


def snap_pixel_size(size: int, grid: int) -> int:
    """Ближайший кегль, кратный сетке шрифта (9, 18, 27…): каждый пиксель сетки = целое число пикселей.

    Так штрихи всегда одной толщины, а текст не «дышит» по высоте. Минимум — сама сетка.
    Мелкий текст (до 11) — одна клетка сетки; от 12 и крупнее — минимум две клетки,
    иначе подписи на 12–13 стали бы вдвое мельче соседних.
    Например, 8–11 → 9, 12–16 → 18, 22 → 18, 23–31 → 27.
    """
    n = round(int(size) / grid)
    if int(size) < 12:
        return grid
    return grid * max(2, n)


def load_font(path: str | Path, size: int) -> pygame.font.Font:
    """Единственная точка создания шрифтов игры: все надписи выходят чёткими."""
    grid = PIXEL_GRIDS.get(Path(path).name)
    if grid is not None and np is not None:
        return PixelFont(path, snap_pixel_size(size, grid), grid)
    if grid is not None:
        # Без NumPy остаётся честный FreeType: текст читаемый, просто не пиксельный.
        return SharpFont(path, size, sharpen_edges=False)
    # Векторные шрифты (Fira Code) рендерим чистым сглаживанием FreeType без
    # пиксельного `_EDGE_LUT`, который рвёт тонкие кривые на лесенку.
    return SharpFont(path, size, sharpen_edges=False)


class _LineCache:
    """Готовые строки с потолком по памяти, а не по числу записей: реплики печатаются
    по буквам и плодят сотни почти одинаковых картинок. Давно не нужные вытесняются.
    """

    def __init__(self, budget: int) -> None:
        self.budget, self.used = budget, 0
        self.items: OrderedDict = OrderedDict()

    def get(self, key):
        entry = self.items.get(key)
        if entry is None:
            return None
        self.items.move_to_end(key)
        return entry[0]

    def put(self, key, value, cost: int):
        self.items[key] = (value, cost)
        self.used += cost
        while self.used > self.budget and len(self.items) > 1:
            self.used -= self.items.popitem(last=False)[1][1]
        return value


_CACHE = _LineCache(_CACHE_BYTES)
_SERIALS = count()      # различает шрифты в общем кэше (`id()` после удаления повторяется)


def _run_mask(design: np.ndarray, axis: int, min_len: int = 3) -> np.ndarray:
    """Пиксели, входящие в непрерывный отрезок длиной ≥`min_len` вдоль оси (то есть в штрих)."""
    lines = design if axis == 1 else design.T
    out = np.zeros_like(lines)
    for y, line in enumerate(lines):
        start = None
        for x, on in enumerate(list(line) + [False]):
            if on and start is None:
                start = x
            elif not on and start is not None:
                if x - start >= min_len:
                    out[y, start:x] = True
                start = None
    return out if axis == 1 else out.T


def _stems(runs: np.ndarray) -> list[tuple[list[int], float]]:
    """Вертикальные штрихи буквы (группы столбцов) по маске длинных отрезков.

    Соседние столбцы — один толстый штрих, только если их отрезки идут бок о бок:
    ступеньки диагонали («у») и лапки («д», «ц») штрих не утолщают.
    """
    weights = runs.sum(axis=0)
    groups: list[list[int]] = []
    for i in map(int, np.flatnonzero(weights)):
        if groups and groups[-1][-1] == i - 1 and (runs[:, i] & runs[:, i - 1]).sum() >= 2:
            groups[-1].append(i)
        else:
            groups.append([i])
    return [(group, float(weights[group].sum())) for group in groups]


def _fit_widths(count: int, scale: float, strokes, *, symmetric: bool,
                limit: int | None = None, anchors=()) -> tuple[int, ...]:
    """Сколько экранных пикселей отдать каждому из `count` пикселей сетки.

    Каждый получает floor(scale) или ceil(scale). Главное — штрихи (`strokes`:
    группы пикселей и их вес) выходят одной толщины `round(n * scale)`; затем
    границы `anchors` (высота строчных и прописных) остаются на месте, а общий
    размер — ближе к идеальному.
    """
    options = (int(scale),) if scale == int(scale) else (int(scale), int(scale) + 1)
    free = (count + 1) // 2 if symmetric else count
    widths = np.array(list(product(options, repeat=free)), dtype=np.int64)
    if symmetric:
        widths = np.hstack([widths, widths[:, ::-1][:, count % 2:]])
    ends = widths.cumsum(axis=1)                      # правая граница каждого пикселя сетки
    total_weight = sum(weight for _group, weight in strokes) or 1.0
    cost = ((ends - np.arange(1, count + 1) * scale) ** 2).mean(axis=1) * 0.35
    cost += (ends[:, -1] - count * scale) ** 2 * 0.12
    for group, weight in strokes:
        target = int(len(group) * scale + 0.5)
        cost += (widths[:, group].sum(axis=1) - target) ** 2 * (4.0 * weight / total_weight)
    for n, share in anchors:
        cost += (ends[:, n - 1] - int(n * scale + 0.5)) ** 2 * share
    if limit is not None:
        cost[ends[:, -1] > limit] = np.inf
    best = int(np.argmin(cost))
    if not np.isfinite(cost[best]):
        return (options[0],) * count
    return tuple(int(v) for v in widths[best])


def _expand(bitmap: np.ndarray, widths, heights, stroke: int) -> np.ndarray:
    """Растягивает пиксели сетки в клетки экрана.

    Диагональный пиксель (отдельный или прижатый к вертикальной ножке, как в
    «и», «М», «4») в клетке крупнее штриха превратился бы в квадратный «узелок»,
    поэтому он рисуется тонкой диагональю.
    """
    ys, xs = np.cumsum((0, *heights)), np.cumsum((0, *widths))
    out = np.zeros((ys[-1], xs[-1]), dtype=bool)
    on = np.pad(bitmap, 1)
    stem = np.pad(_run_mask(bitmap, axis=0), 1)                  # вертикальные ножки от 3 пикселей
    for row, col in zip(*np.nonzero(bitmap)):
        height, width = heights[row], widths[col]
        cell = out[ys[row]:ys[row + 1], xs[col]:xs[col + 1]]
        r, c = row + 1, col + 1
        sides = [p for p in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if on[p]]

        # r/c связываются значениями по умолчанию: замыкание не должно зависеть
        # от того, что diagonal вызовут до следующего витка цикла (латентный B023).
        def diagonal(dr: int, dc: int, r: int = r, c: int = c) -> bool:  # сосед только по углу
            return on[r + dr, c + dc] and not on[r + dr, c] and not on[r, c + dc]

        falling = diagonal(-1, -1) or diagonal(1, 1)             # «\»
        rising = diagonal(-1, 1) or diagonal(1, -1)              # «/»
        junction = not sides or (not stem[r, c] and all(stem[p] for p in sides))
        if not (junction and (falling or rising)) or max(height, width) <= stroke:
            cell[:] = True
            continue
        thick_h, thick_w = min(stroke, height), min(stroke, width)
        steps = max(height - thick_h, width - thick_w) + 1
        for i in range(steps):
            t = i / max(1, steps - 1)
            y, x = int(t * (height - thick_h) + 0.5), int(t * (width - thick_w) + 0.5)
            if falling:
                cell[y:y + thick_h, x:x + thick_w] = True
            if rising:
                cell[y:y + thick_h, width - thick_w - x:width - x] = True
    return out


class _Design:
    """Эталонные пиксели букв в родном размере (общие для всех кеглей одного файла).

    Хранит только массивы: сам `Font` живёт у `PixelFont`, чтобы кэш переживал `pygame.quit()`.
    """

    _cache: dict[str, "_Design"] = {}

    def __init__(self, font: pygame.font.Font) -> None:
        self.ascent = font.get_ascent()
        self.glyphs: dict[str, tuple[np.ndarray, int, int, int] | None] = {}
        rows = np.zeros(self.ascent)
        for ch in _STROKE_SAMPLE:
            glyph = self.glyph(font, ch)
            if glyph is None:
                continue
            bitmap, _lsb, top, _advance = glyph
            share = 4 if ch.islower() else 1        # в тексте почти всё строчными
            for i, weight in enumerate(_run_mask(bitmap, axis=1).sum(axis=1)):
                row = top - 1 - i            # номер строки над базовой линией
                if 0 <= row < len(rows):
                    rows[row] += weight * share
        self.row_weights = rows
        upper, lower = self.glyph(font, "Н"), self.glyph(font, "н")
        self.cap_height = upper[2] if upper else 0
        self.x_height = lower[2] if lower else 0

    def glyph(self, font: pygame.font.Font, ch: str) -> tuple[np.ndarray, int, int, int] | None:
        """(пиксели, отступ слева, верх над базовой линией, шаг) или None для пустой буквы."""
        if ch not in self.glyphs:
            metrics = font.metrics(ch)
            advance = metrics[0][4] if metrics and metrics[0] else font.size(ch)[0]
            image = font.render(" " + ch + " ", False, (255, 255, 255), (0, 0, 0))
            pen = font.size(" " + ch)[0] - advance
            ink = pygame.surfarray.array3d(image)[:, :, 0].T > 127
            ys, xs = np.nonzero(ink)
            if xs.size == 0:
                self.glyphs[ch] = None
            else:
                bitmap = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
                self.glyphs[ch] = (bitmap, int(xs.min()) - pen, self.ascent - int(ys.min()), advance)
        return self.glyphs[ch]


class SharpFont(pygame.font.Font):
    """Обычный шрифт с кэшем строк; при `sharpen_edges=True` усиливает контраст краёв."""

    def __init__(self, path: str | Path, size: int, *, sharpen_edges: bool = True) -> None:
        super().__init__(str(path), size)
        self._serial = next(_SERIALS)
        self._path = str(path)
        self._px_size = int(size)
        self._sharpen_edges = bool(sharpen_edges)
        self._size_cache: dict[str, tuple[int, int]] = {}

    def size(self, text: str) -> tuple[int, int]:
        cached = self._size_cache.get(text)
        if cached is not None:
            return cached
        res = super().size(text)
        if len(self._size_cache) >= 4096:
            self._size_cache.clear()
        self._size_cache[text] = res
        return res

    @staticmethod
    def _color_key(color) -> tuple:
        if isinstance(color, tuple):
            n = len(color)
            if n == 3:
                return (color[0], color[1], color[2], 255)
            if n == 4:
                return color
        return tuple(pygame.Color(color))

    def _key(self, text, color, background) -> tuple:
        return (self._serial, text, self._color_key(color),
                None if background is None else self._color_key(background))

    def _keep(self, key: tuple, image: pygame.Surface) -> pygame.Surface:
        """Кладёт строку в кэш и отдаёт готовую поверхность (read-only для внутренних вызовов)."""
        return _CACHE.put(key, image, image.get_width() * image.get_height() * 4)

    def render_cached(self, text, antialias, color, background=None) -> pygame.Surface:
        """Быстрый рендер без `.copy()` для внутренних вызовов, которые не меняют поверхность."""
        if not antialias:
            if background is None:
                return super().render(text, False, color)
            return super().render(text, False, color, background)
        key = self._key(text, color, background)
        cached = _CACHE.get(key)
        if cached is not None:
            return cached
        image = super().render(text, True, color)
        if self._sharpen_edges and _EDGE_LUT is not None and image.get_masks()[3]:
            alpha = pygame.surfarray.pixels_alpha(image)
            alpha[:] = _EDGE_LUT[alpha]
            del alpha
        if background is not None:
            flat = pygame.Surface(image.get_size())
            flat.fill(background)
            flat.blit(image, (0, 0))
            image = flat
        return self._keep(key, image)

    def render(self, text, antialias, color, background=None) -> pygame.Surface:
        if not antialias:
            if background is None:
                return super().render(text, False, color)
            return super().render(text, False, color, background)
        return self.render_cached(text, antialias, color, background).copy()


class PixelFont(SharpFont):
    """Пиксельный шрифт любого кегля с ровными штрихами и без серых краёв."""

    def __init__(self, path: str | Path, size: int, grid: int) -> None:
        super().__init__(path, size)
        self.grid = grid
        self.px_size = int(size)
        if np is None:
            # Прямой вызов PixelFont без NumPy: работаем как обычный FreeType.
            self._row_edges = None
            return
        self._native = pygame.font.Font(str(path), grid)
        if str(path) not in _Design._cache:
            _Design._cache[str(path)] = _Design(self._native)
        self._design = _Design._cache[str(path)]
        self._scale = self.px_size / grid
        self._advances: dict[str, int | None] = {}
        self._kerning: dict[str, int] = {}
        self._glyphs: dict[str, tuple[np.ndarray, int, int] | None] = {}
        self._row_edges = self._fit_rows() if self._scale >= 1 else None

    # -- подгонка сетки -------------------------------------------------
    def _fit_rows(self) -> dict[int, int]:
        """Экранные высоты границ строк сетки относительно базовой линии."""
        design = self._design
        above = design.ascent
        # Горизонтальные штрихи: строки, где их заметно много (у разных букв это разные строки).
        heaviest = design.row_weights.max()
        strokes = [([row], weight) for row, weight in enumerate(design.row_weights)
                   if weight > heaviest * 0.15]
        anchors = [(n, share) for n, share in ((design.cap_height, 1.5), (design.x_height, 1.0)) if n]
        widths = _fit_widths(above, self._scale, strokes, symmetric=False, limit=self.get_ascent(),
                             anchors=anchors)
        edges = {0: 0}
        for row, width in enumerate(widths):
            edges[row + 1] = edges[row] + width
        for row in range(above + 1, above + 8):     # редкие значки выше прописных
            edges[row] = edges[above] + int((row - above) * self._scale + 0.5)
        for row in range(1, 8):                     # хвосты под базовой линией
            edges[-row] = -int(row * self._scale + 0.5)
        return edges

    def _advance(self, ch: str) -> int | None:
        if ch not in self._advances:
            metrics = super().metrics(ch)
            self._advances[ch] = metrics[0][4] if metrics and metrics[0] else None
        return self._advances[ch]

    def _pens(self, text: str) -> list[int] | None:
        """Позиции букв в точности как у FreeType (или None, если какой-то буквы нет)."""
        measure = super().size
        advances = [self._advance(ch) for ch in text]
        if None in advances:
            return None
        pens = [measure(text[0])[0] - advances[0]]
        for i in range(1, len(text)):
            pair = text[i - 1:i + 1]
            if pair not in self._kerning:
                self._kerning[pair] = measure(pair)[0] - measure(pair[0])[0] - advances[i]
            pens.append(pens[-1] + advances[i - 1] + self._kerning[pair])
        if pens[-1] + advances[-1] != measure(text)[0]:        # редкое округление в длинной строке
            pens = [measure(text[:i + 1])[0] - advance for i, advance in enumerate(advances)]
        return pens

    def _glyph(self, ch: str) -> tuple[np.ndarray, int, int] | None:
        """(растянутые пиксели, отступ слева, верх над базовой линией) для этого кегля."""
        if ch not in self._glyphs:
            source = self._design.glyph(self._native, ch)
            if source is None:
                self._glyphs[ch] = None
            else:
                bitmap, lsb, top, design_advance = source
                rows, cols = bitmap.shape
                limit = None
                if cols < design_advance:
                    limit = max(cols, (self._advance(ch) or 0) - 1)     # буквы не слипаются
                # В столбцах штрихом считается уже отрезок в 2 пикселя (лапки «Ж», «К»).
                stems = _stems(_run_mask(bitmap, axis=0, min_len=2))
                widths = _fit_widths(cols, self._scale, stems, symmetric=True, limit=limit)
                heights = [self._row_edges[top - i] - self._row_edges[top - i - 1] for i in range(rows)]
                scaled = _expand(bitmap, widths, heights, max(1, int(self._scale + 0.5)))
                offset = int(abs(lsb) * self._scale + 0.5) * (1 if lsb >= 0 else -1)
                self._glyphs[ch] = (scaled, offset, self._row_edges[top])
        return self._glyphs[ch]

    # -- отрисовка ------------------------------------------------------
    def _line_mask(self, text: str) -> np.ndarray | None:
        """Маска всей строки (высота × ширина) или None, если нужен обычный FreeType."""
        cached = _CACHE.get((self._serial, text))
        if cached is not None:
            return cached
        pens = self._pens(text)
        if pens is None:
            return None
        width, height = super().size(text)
        baseline = self.get_ascent()
        placed = []
        for pen, ch in zip(pens, text):
            glyph = self._glyph(ch)
            if glyph is not None:
                bitmap, offset, top = glyph
                placed.append((max(0, pen + offset), baseline - top, bitmap))
        width = max([width] + [x + b.shape[1] for x, _y, b in placed])
        mask = np.zeros((height, width), dtype=bool)
        for x, y, bitmap in placed:
            top, bottom = max(0, y), min(height, y + bitmap.shape[0])
            if bottom > top:
                mask[top:bottom, x:x + bitmap.shape[1]] |= bitmap[top - y:bottom - y]
        return _CACHE.put((self._serial, text), mask, mask.nbytes)

    def render_cached(self, text, antialias, color, background=None) -> pygame.Surface:
        key = self._key(text, color, background)
        cached = _CACHE.get(key)
        if cached is not None:
            return cached
        mask = self._line_mask(text) if text and self._row_edges is not None and isinstance(text, str) else None
        if mask is None:                # меньше родного кегля или редкий значок
            return super().render_cached(text, antialias, color, background)
        height, width = mask.shape
        image = pygame.Surface((width, height), pygame.SRCALPHA)
        image.fill((*key[2][:3], 0))
        alpha = pygame.surfarray.pixels_alpha(image)
        alpha[:] = mask.T * np.uint8(255)
        del alpha
        if background is not None:
            flat = pygame.Surface((width, height))
            flat.fill(background)
            flat.blit(image, (0, 0))
            image = flat
        return self._keep(key, image)

    def render(self, text, antialias, color, background=None) -> pygame.Surface:
        return self.render_cached(text, antialias, color, background).copy()
