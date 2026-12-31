# -*- coding: utf-8 -*-
"""Движок плеера Mommy ASMR (`assets/гунбейт/mommy-asmr`).

Играет готовые `.opus` через `pygame.mixer.music` (pygame-ce / SDL_mixer умеет
Opus и точный seek `play(start=...)`), поэтому музыка главного меню на время
прослушивания ЗАГЛУШАЕТСЯ: тот же канал микшера отдаётся mommy, а Sketchbook
возвращается с той же секунды, когда плеер останавливают.

Никаких ffmpeg/subprocess в рантайме: длительность Opus читается прямо из
гранулы последней Ogg-страницы (`opus_duration_seconds`) — без декодирования
файла в память.

Ачивка «Гунслоп»: секунды прослушивания копятся в статистике профиля
`mommy_asmr_seconds` за ВСЕ сессии суммарно, но только когда громкость
самого плеера не ниже 1% (общая громкость игры на плеер не влияет).
"""
from __future__ import annotations

import re
import struct
from functools import lru_cache
from pathlib import Path

import pygame

from game.core.config import asset

ASMR_DIR = asset("гунбейт", "mommy-asmr")
ASMR_EXTENSIONS = {".opus", ".ogg", ".mp3", ".wav", ".flac"}

# Ключ суммарной статистики прослушивания и порог слышимости для ачивки «Гунслоп»:
GUNSLOP_STAT_KEY = "mommy_asmr_seconds"
MIN_AUDIBLE_VOLUME = 0.01
GUNSLOP_TARGET_SECONDS = 600.0

_TRAILING_ID_RE = re.compile(r"\s*\[\d{6,}\]\s*$")


def list_asmr_tracks(directory: Path | None = None) -> list[Path]:
    """Все аудиофайлы mommy asmr, отсортированные по имени (стабильный плейлист)."""
    d = Path(directory) if directory is not None else ASMR_DIR
    if not d.is_dir():
        return []
    tracks = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in ASMR_EXTENSIONS]
    return sorted(tracks, key=lambda p: p.stem.lower())


def track_display_name(path: Path | str) -> str:
    """Человеческое имя трека: без расширения, без хвостового Discord-id `[123…]`."""
    stem = Path(path).stem
    stem = _TRAILING_ID_RE.sub("", stem)
    return " ".join(stem.split()) or Path(path).name


@lru_cache(maxsize=128)
def _opus_duration_cached(path_str: str, size: int, mtime_ns: int) -> float:
    """Длительность Opus по granulepos последней Ogg-страницы (48 kHz всегда).

   granulepos = число PCM-сэмплов до конца страницы; pre-skip из заголовка
    OpusHead — сколько стартовых сэмплов декодер выбрасывает. Чтение последних
    ~64 КБ файла: ни декодирования, ни загрузки звука в память.
    """
    try:
        with open(path_str, "rb") as f:
            head = f.read(4096)
            i = head.find(b"OpusHead")
            pre_skip = struct.unpack_from("<H", head, i + 10)[0] if 0 <= i <= len(head) - 12 else 0
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 65536 - 27))
            tail = f.read()
    except OSError:
        return 0.0
    pos = len(tail)
    while pos > 0:
        pos = tail.rfind(b"OggS", 0, pos)
        if pos < 0 or pos + 14 > len(tail):
            return 0.0
        granule = struct.unpack_from("<q", tail, pos + 6)[0]
        if granule > 0:
            return max(0.0, (granule - pre_skip) / 48000.0)
        pos -= 1
    return 0.0


def track_duration(path: Path | str) -> float:
    """Длительность трека в секундах (0.0 — не удалось определить)."""
    p = Path(path)
    try:
        st = p.stat()
    except OSError:
        return 0.0
    if p.suffix.lower() == ".opus":
        return _opus_duration_cached(str(p), st.st_size, st.st_mtime_ns)
    # Прочие форматы — запасной путь через Sound (только если микшер жив):
    if pygame.mixer.get_init():
        try:
            return float(pygame.mixer.Sound(str(p)).get_length())
        except (pygame.error, OSError, ValueError):
            return 0.0
    return 0.0


class AsmrPlayer:
    """Плейлист + транспорт поверх `MusicDirector` (канал `pygame.mixer.music`).

    Пока играет mommy, трек меню заменён на `"asmr"`; `stop()` возвращает
    Sketchbook с запомненной секунды. Время прослушивания для «Гунслопа»
    копится только при слышимой громкости ≥ 1% и сохраняется в профиль.
    """

    def __init__(self, app) -> None:
        self.app = app
        self.music = app.music
        self.settings = app.settings
        self.tracks: list[Path] = list_asmr_tracks()
        self.index: int = -1
        self.playing: bool = False
        self.paused: bool = False
        self.position: float = 0.0
        self.duration: float = 0.0
        self.repeat: bool = False
        self._menu_backup: float | None = None   # секунда Sketchbook до включения mommy
        self._listen_buffer: float = 0.0         # недосчитанные секунды (< 1 с)
        self._save_accum: float = 0.0

    # --- Громкость ------------------------------------------------------
    @property
    def volume(self) -> float:
        return max(0.0, min(1.0, float(self.settings.get("asmr_volume", 0.8))))

    def set_volume(self, value: float, save: bool = True) -> None:
        v = max(0.0, min(1.0, float(value)))
        self.settings.set("asmr_volume", round(v, 3), save=save)

    def effective_volume(self) -> float:
        """Слышимая громкость: только громкость плеера (именно она решает зачёт ачивки).

        Общая громкость игры (`master_volume`) намеренно НЕ влияет на mommy:
        плеер регулируется исключительно своим ползунком `asmr_volume`.
        """
        return self.volume

    @property
    def current_path(self) -> Path | None:
        if 0 <= self.index < len(self.tracks):
            return self.tracks[self.index]
        return None

    @property
    def current_name(self) -> str:
        p = self.current_path
        return track_display_name(p) if p is not None else ""

    # --- Транспорт ------------------------------------------------------
    def play(self, index: int | None = None, offset: float = 0.0) -> bool:
        """Включить трек (по умолчанию — текущий или первый) с секунды `offset`."""
        if not self.tracks:
            return False
        if index is None:
            index = self.index if self.index >= 0 else 0
        index = int(index) % len(self.tracks)
        path = self.tracks[index]
        # Запоминаем позицию меню ОДИН раз за сессию плеера (до первого play):
        if self._menu_backup is None and self.music.current_track == "menu" and self.music.playing:
            self._menu_backup = float(self.music.song_time)
        duration = track_duration(path)
        start = max(0.0, float(offset))
        if duration > 0.0:
            start = min(start, max(0.0, duration - 0.25))
        ok = self.music.start_asmr(path, start_offset=start)
        self.index = index
        self.playing = True
        self.paused = False
        self.position = start
        self.duration = duration
        return ok

    def toggle(self) -> None:
        if not self.playing:
            self.play()
        elif self.paused:
            self.resume()
        else:
            self.pause()

    def pause(self) -> None:
        if self.playing and not self.paused:
            self.music.pause()
            self.paused = True
            self._flush_listen()

    def resume(self) -> None:
        if self.playing and self.paused:
            self.music.resume()
            self.paused = False

    def seek_to(self, seconds: float) -> None:
        """Перемотка на абсолютную секунду (в пределах трека). Работает и на паузе."""
        if not self.playing or self.current_path is None:
            return
        target = max(0.0, float(seconds))
        if self.duration > 0.0:
            target = min(target, max(0.0, self.duration - 0.25))
        self.music.start_asmr(self.current_path, start_offset=target)
        self.position = target
        if self.paused:
            self.music.pause()

    def seek_by(self, delta: float) -> None:
        """Быстрая перемотка ±10 секунд (от текущей позиции)."""
        self.seek_to(self.position + float(delta))

    def next(self) -> None:
        if self.tracks:
            self.play((self.index + 1) % len(self.tracks))

    def prev(self) -> None:
        if self.tracks:
            self.play((self.index - 1) % len(self.tracks))

    def stop(self, restore_menu: bool = True) -> None:
        """Остановить mommy и вернуть музыку меню с запомненной секунды.

        Если mommy не играла (плеер просто открыли и закрыли) — музыку меню
        НЕ трогаем вовсе: она так и продолжает играть без перезапуска.
        """
        self._flush_listen()
        was_active = self.playing or self._menu_backup is not None
        self.playing = False
        self.paused = False
        self.position = 0.0
        if not was_active:
            return
        self.music.stop()
        if restore_menu:
            offset = self._menu_backup or 0.0
            self._menu_backup = None
            self.music.start_menu_music(start_offset=offset)

    # --- Время и ачивка ---------------------------------------------------
    def _flush_listen(self) -> None:
        """Досчитать недосчитанные секунды в профиль и сохранить прогресс."""
        if self._listen_buffer > 0.05:
            self.app.profile.add_stat(GUNSLOP_STAT_KEY, round(self._listen_buffer, 3))
            self.app.achievements.refresh(silent=False)
        self._listen_buffer = 0.0
        self._save_accum = 0.0
        self.app.profile.save()

    def update(self, dt: float) -> None:
        dt = max(0.0, float(dt))
        if not self.playing or self.paused:
            return
        self.position += dt
        # Конец трека: повтор / следующий / остановка с возвратом меню.
        ended = False
        if pygame.mixer.get_init():
            ended = not pygame.mixer.music.get_busy()
        elif self.duration > 0.0:
            ended = self.position >= self.duration
        if ended:
            if self.repeat:
                self.play(self.index, 0.0)
            elif self.index + 1 < len(self.tracks):
                self.play(self.index + 1)
            else:
                self.stop()
            return
        # «Гунслоп»: считаем только слышимое прослушивание (≥ 1%):
        if self.effective_volume() >= MIN_AUDIBLE_VOLUME:
            self._listen_buffer += dt
            self._save_accum += dt
            if self._listen_buffer >= 1.0:
                whole = int(self._listen_buffer)
                self._listen_buffer -= whole
                self.app.profile.add_stat(GUNSLOP_STAT_KEY, whole)
                self.app.achievements.refresh(silent=False)
            if self._save_accum >= 5.0:
                self._save_accum = 0.0
                self.app.profile.save()
