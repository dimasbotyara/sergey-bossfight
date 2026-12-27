# -*- coding: utf-8 -*-
"""Парсер LRC и отрисовщик субтитров Фам Суль строго по ТЗ.

Правила (проверяются тестами):
1. Берём каждый непустой таймкод из LYRICS-DEMON'S-SHOT: строка 1 — оригинал EN,
   строка 2 — мой русский перевод.
2. Чёрный прямоугольник снизу по центру, на нём две строки обычным белым шрифтом
   БЕЗ стиля (без обводки, без теней, без курсива и цветных градиентов).
3. Появление и исчезновение МГНОВЕННО (никаких плавных fade!).
4. Пока строка висит, она ПЛАВНО растягивается по ширине в пределах 1.0 → 1.5,
   а новая строка МГНОВЕННО обнуляется обратно до 1.0.
5. Пустой маркер LRC (`01:48.57`, `04:15.22`) — сигнал «выключить субтитры»!
   Например инструментальный участок с 108.57 с до «So, how 'bout another round?»
   на 123.74 с идёт с расслабленным инструментальным дропом БЕЗ субтитров!
"""
from __future__ import annotations

import re
from pathlib import Path

import pygame

from game.core.config import asset
from game.core.pixel_font import load_font
from game.core.utils import clamp, lerp, wrap_text
from game.data.lyrics_translation import LYRIC_TRANSLATIONS

LRC_LINE_RE = re.compile(r"^\s*\[(\d{1,3}):(\d{1,2}(?:[.:]\d{1,3})?)\](.*)$")

# По умолчанию — если следующая метка слишком далеко (например проигрыш 14 секунд),
# обычная строка висит до ближайшей пустой метки или разумного предела по её длине,
# но важный инструментальный дроп (108.57..123.74) явно задан в файле пустой меткой,
# поэтому мы всегда обрываем строку на ЛЮБОЙ следующей LRC-метке (даже пустой)!
# И для длинных пауз до следующей НЕпустой строки (но без пустой метки) мы держим
# текст не дольше max_hold_by_length. Подробности в parse_lrc_entries.


def time_to_sec(mm: str, ss: str) -> float:
    ss_clean = ss.replace(":", ".")
    return int(mm) * 60.0 + float(ss_clean)


def sec_to_lrc_key(t: float) -> str:
    t = max(0.0, float(t))
    mm = int(t // 60)
    ss = t - mm * 60
    return f"{mm:02d}:{ss:05.2f}"


class SubtitleCue:
    __slots__ = ("index", "start", "end", "en", "ru", "key", "is_empty_marker_end")

    def __init__(
        self,
        index: int,
        start: float,
        end: float,
        en: str,
        ru: str,
        key: str,
        is_empty_marker_end: bool = False,
    ) -> None:
        self.index = index
        self.start = float(start)
        self.end = float(end)
        self.en = en
        self.ru = ru
        self.key = key
        self.is_empty_marker_end = is_empty_marker_end

    @property
    def duration(self) -> float:
        return max(0.01, self.end - self.start)

    def scale_x_at(self, clock: float) -> float:
        """Коэффициент растягивания по ширине: плавно 1.0 -> 1.5 на протяжении cue."""
        p = clamp((float(clock) - self.start) / self.duration, 0.0, 1.0)
        return 1.0 + 0.5 * p


def parse_lrc_entries(path: Path | None = None, *, translate: bool = True) -> list[dict]:
    """Парсит LRC-файл в список `SubtitleCue`.

    ``translate=True`` (по умолчанию) — боевой режим «Сергей + Фам Суль»:
    строка 1 — оригинал EN, строка 2 — русский перевод из `LYRIC_TRANSLATIONS`.
    ``translate=False`` — одноязычный текст (гонка Дня 2, «ГАЗЯВА»): перевод НЕ
    подмешивается, в плашке остаётся только строка как она есть в файле (русская).
    """
    p = path or asset("drunk-woman", "LYRICS-DEMON'S-SHOT")
    markers: list[tuple[float, str, str]] = []
    raw_text = p.read_text(encoding="utf-8") if p.exists() else ""
    for raw in raw_text.splitlines():
        m = LRC_LINE_RE.match(raw)
        if not m:
            continue
        t = time_to_sec(m.group(1), m.group(2))
        key = f"{int(m.group(1)):02d}:{m.group(2).replace(':', '.')}"
        text = m.group(3).strip()
        markers.append((t, key, text))

    cues: list[SubtitleCue] = []
    cue_info: list[dict] = []
    for i, (t, key, txt) in enumerate(markers):
        is_empty = (txt == "")
        t_next = markers[i + 1][0] if i + 1 < len(markers) else 255.28
        if is_empty:
            # Пустая метка сама по себе cue НЕ создаёт, она закрывает предыдущую!
            cue_info.append({"time": t, "key": key, "text": "", "is_empty": True, "next_time": t_next})
            continue
        # Конец показа строки:
        # - строго не позже следующей метки LRC (включая пустую!) — иначе пустая метка не выключила бы;
        # - но если между строками большая пауза (больше 7 с) и нет пустой метки, не висим 10+ с:
        #   предел по длине реплики, при этом никогда не перешагиваем пустую метку, идущую раньше next_nonempty!
        next_empty_t = None
        for tj, kj, tj_txt in markers[i + 1:]:
            if tj_txt == "":
                next_empty_t = tj
                break
            if tj > t:
                break
        text_dur = max(1.55, min(6.2, len(txt) * 0.058 + 1.1))
        end = min(t_next, t + text_dur)
        # Если следующая метка идёт скоро (типичный плотный рэп 1.8–2.5 с), держим текст до неё
        if t_next - t <= text_dur + 0.45:
            end = t_next
        if next_empty_t is not None:
            end = min(end, next_empty_t)
        # Особый гарант для куплета 1:46.56 ("Turn up... tomorrow") — там потом идёт пустая 1:48.57
        end = max(t + 0.25, end) if end > t else t + 0.25
        en = txt
        ru = LYRIC_TRANSLATIONS.get(key, "") if translate else ""
        idx = len(cues)
        c = SubtitleCue(idx, t, end, en, ru, key, is_empty_marker_end=(next_empty_t is not None and end <= next_empty_t + 0.01))
        cues.append(c)
        cue_info.append({"time": t, "key": key, "text": txt, "ru": ru, "is_empty": False, "next_time": end})

    return cues


class SubtitleRenderer:
    """Хранит распарсенные строки и рисует активную на момент часов песни."""

    def __init__(self, font_manager=None, settings=None, lrc_path: Path | None = None,
                 *, single_line: bool = False, loop_duration: float | None = None) -> None:
        """Рендерер субтитров по LRC-файлу.

        По умолчанию (`lrc_path=None`) — боевой `LYRICS-DEMON'S-SHOT` с EN+RU.
        `single_line=True` — одноязычный режим (гонка Дня 2): только строка из
        файла, без перевода второй строкой. `loop_duration` включает позицию
        внутри лупа (нужно для «ГАЗЯВЫ» после повтора песни). Отсутствующий файл
        не падает: cues просто пуст (субтитров нет, гонка едет дальше).
        """
        self.lrc_path = lrc_path or asset("drunk-woman", "LYRICS-DEMON'S-SHOT")
        self.single_line = bool(single_line)
        self.loop_duration = float(loop_duration) if loop_duration and float(loop_duration) > 0 else None
        self.cues: list[SubtitleCue] = parse_lrc_entries(self.lrc_path, translate=not self.single_line)
        self.font_manager = font_manager
        self.settings = settings
        self._font_cache: dict[int, pygame.font.Font] = {}
        # Интервалы [от_пустой_метки, до_следующей_непустой), где субтитры гарантированно выключены.
        self.hidden_intervals: list[tuple[float, float]] = []
        raw_text = self.lrc_path.read_text(encoding="utf-8") if self.lrc_path.exists() else ""
        marks: list[tuple[float, bool]] = []
        for raw in raw_text.splitlines():
            m = LRC_LINE_RE.match(raw)
            if m:
                marks.append((time_to_sec(m.group(1), m.group(2)), m.group(3).strip() == ""))
        for i, (t, is_empty) in enumerate(marks):
            if is_empty:
                next_non_empty = next((t2 for t2, e2 in marks[i + 1:] if not e2), 999999.0)
                self.hidden_intervals.append((t, next_non_empty))

    def cue_time(self, song_time: float) -> float:
        """Время внутри LRC с учётом повтора песни, если задан `loop_duration`."""
        t = float(song_time)
        if self.loop_duration is not None:
            t %= self.loop_duration
        return t

    def active_cue(self, song_time: float) -> SubtitleCue | None:
        """Возвращает активную строку или None.

        ВАЖНО: во временном окне после пустой метки (`01:48.57` = 108.57 с и
        до 123.74 с, а также `04:15.22` = 255.22 с) здесь строго None.
        """
        t = self.cue_time(song_time)
        # Быстрый бинарный поиск
        lo, hi = 0, len(self.cues) - 1
        found: SubtitleCue | None = None
        while lo <= hi:
            mid = (lo + hi) // 2
            c = self.cues[mid]
            if t < c.start:
                hi = mid - 1
            elif t >= c.end:
                lo = mid + 1
            else:
                found = c
                break
        if found is not None:
            for a, b in self.hidden_intervals:
                if a <= t < b:
                    return None
            return found
        return None

    def _font_for(self, size: int) -> pygame.font.Font:
        if size in self._font_cache:
            return self._font_cache[size]
        # Fira Code (статический Medium) для оригинала и перевода; шрифт интерфейса остаётся независимым.
        path = asset("fonts", "fira-code", "FiraCode-Medium.ttf")
        if not path.exists():
            path = asset("fonts", "fira-code", "FiraCode-Regular.ttf")
        f = load_font(path, size) if path.exists() else None
        if f is None and self.font_manager is not None:
            f = self.font_manager.get("pixeloid", size)
        if f is None:
            f = pygame.font.Font(None, size)
        self._font_cache[size] = f
        return f

    def render_to(self, surf: pygame.Surface, song_time: float, position_y: int | None = None, scale_boost: float = 1.0, max_box_w: int | None = None, bottom_margin: int | None = None) -> bool:
        settings = self.settings
        if settings is not None and not settings.get("show_subtitles", True):
            return False
        cue = self.active_cue(song_time)
        if cue is None:
            return False
        clock = self.cue_time(song_time)

        base_size = int(round(22 * float(settings.get("subtitle_size", 1.0) if settings else 1.0) * scale_boost))
        font = self._font_for(max(12, base_size))
        line_gap = 4
        # Текст внутри строки МЫСЛЕННО растягивается через растягивание итоговой плашки,
        # чтобы вместе с прямоугольником расширялись обе строки в 1.0..1.5, а высота
        # и позиция оставались стабильными, и между буквами было просторно при 1.5.
        if max_box_w is not None:
            pad_x, pad_y = 16, 8
            box_cap = max(120, int(max_box_w))
            wrap_w = max(100, box_cap - pad_x * 2)
            en_lines = wrap_text(font, cue.en, wrap_w)
            ru_lines = wrap_text(font, cue.ru, wrap_w) if cue.ru else []
            text_lines = en_lines + ru_lines
            lh = font.get_height()
        else:
            max_w_box = int(surf.get_width() * 0.74)
            en_lines = wrap_text(font, cue.en, int(max_w_box / 1.5))
            ru_lines = wrap_text(font, cue.ru, int(max_w_box / 1.5)) if cue.ru else []
            text_lines = en_lines + ru_lines

            lh = font.get_height()
            pad_x, pad_y = 26, 10
        text_w = max((font.size(s)[0] for s in text_lines), default=60)
        box_w = max(120, text_w + pad_x * 2)
        box_h = lh * len(text_lines) + line_gap * max(0, len(text_lines) - 1) + pad_y * 2

        # Рисуем плашку по натуральной ширине и растягиваем её вместе с текстом по X!
        tmp = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        tmp.fill((0, 0, 0, 255))  # чистый чёрный прямоугольник
        y = pad_y
        for i, ln in enumerate(text_lines):
            # Белый обычный текст без обводки и тени!
            img = font.render(ln, True, (255, 255, 255))
            tmp.blit(img, ((box_w - img.get_width()) // 2, y))
            y += lh + line_gap

        sx = cue.scale_x_at(clock)
        draw_w = min(int(surf.get_width() - 20), int(round(box_w * sx)))
        if abs(sx - 1.0) > 0.005 or draw_w != box_w:
            final = pygame.transform.smoothscale(tmp, (max(10, draw_w), box_h))
        else:
            final = tmp

        if bottom_margin is not None:
            py = surf.get_height() - int(bottom_margin) - box_h
        else:
            py = position_y if position_y is not None else (surf.get_height() - box_h - 18)
        py = min(py, surf.get_height() - box_h - 6)
        rect = final.get_rect(center=(surf.get_width() // 2, py + box_h // 2))
        surf.blit(final, rect)
        return True


# Кэш списка пустых таймкодов (для тестов и для функции active_cue)
def _collect_empty_markers() -> list[float]:
    p = asset("drunk-woman", "LYRICS-DEMON'S-SHOT")
    out: list[float] = []
    if p.exists():
        for raw in p.read_text(encoding="utf-8").splitlines():
            m = LRC_LINE_RE.match(raw)
            if m and m.group(3).strip() == "":
                out.append(time_to_sec(m.group(1), m.group(2)))
    return out


EMPTY_MARKER_TIMES: list[float] = _collect_empty_markers()
