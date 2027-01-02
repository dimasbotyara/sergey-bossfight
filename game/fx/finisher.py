# -*- coding: utf-8 -*-
"""Ультрасупер-эпичное добивание Сергея после победы.

Таймлайн (время от момента победы):
- 0 с: включается одна из двух песен ровно за 5 секунд до её дропа
  (DARK AURA FUNK — дроп 9.975 с, старт с 4.975 с; MONTAGEM PIRANHA — дроп
  8.90 с, старт с 3.90 с). Игрок носится по карте, проходя сквозь Сергея с
  разных сторон, и чем ближе к дропу — тем быстрее; компаньонка в это время
  сбегает вниз за пределы экрана; камера умеренно отдалена и сфокусирована
  на Сергее.
- 4.0 с (за 1 с до дропа): «димас ботяра» (игрок) встаёт слева от Сергея.
- 4.9 с (за 0.1 с до дропа): весь мир становится белым, игрок и Сергей —
  чёрными силуэтами.
- 5.0 с (момент дропа): мир мгновенно инвертируется (чёрный фон, белые
  силуэты) на 0.2 с; в этот же момент Сергей рассыпается на стеклянные
  осколки. Осколки плавно и недалеко отлетают друг от друга, мелко трясутся,
  не разлетаются совсем и не исчезают.
- 5.2 с: возврат к «белый мир, чёрные игрок и Сергей» (осколки — чёрные).
- 10.0 с (через 5 с после эффекта): меню победы появляется с плавной
  анимацией (всплытие + проявление). Чёрно-белый мир остаётся до выхода
  игрока из меню победы (сцена покидается).
- Когда файл песни добивания доигрывает до конца, ч/б мир плавно (4 с)
  растворяется в обычных цветах — даже если игрок всё ещё сидит в меню победы.
"""
from __future__ import annotations

import math
import random

import pygame

from game.assets.sprite_lib import ensure_srcalpha
from game.audio.music_timing import (
    FINISHER_DROP_TIMING,
    FINISHER_INVERT_DURATION,
    FINISHER_LEAD,
    FINISHER_MENU_AFTER_DROP,
    FINISHER_SHATTER_DELAY,
    FINISHER_STAND_BEFORE_DROP,
    FINISHER_WHITE_BEFORE_DROP,
)
from game.core.config import PLAYER_DRAW_HEIGHT, PLAYER_FEMBOY_HEIGHT
from game.core.utils import get_smooth_scaled, zoom_scaled

# Публичные алиасы (в т.ч. для тестов/внешнего кода).
DROP_TIMING = dict(FINISHER_DROP_TIMING)
PRE_DROP_DELAY = FINISHER_LEAD
PRE_DROP_APPEAR_DELAY = FINISHER_STAND_BEFORE_DROP
PRE_DROP_WHITEN_DELAY = FINISHER_WHITE_BEFORE_DROP
INVERT_DURATION = FINISHER_INVERT_DURATION
SHATTER_DELAY = FINISHER_SHATTER_DELAY
MENU_DELAY_AFTER_DROP = FINISHER_MENU_AFTER_DROP

FINISHER_ZOOM = 1.0              # камера вплотную к Сергею во время добивания
RUSH_RADIUS = 430.0              # радиус, по которому игрок проносится сквозь Сергея
RUSH_START_SPEED = 1150.0        # стартовая мировая скорость «быстро-быстро» (px/с)
RUSH_END_SPEED = 3400.0          # скорость к моменту, когда пора вставать слева от Сергея
RUSH_SPEED = RUSH_END_SPEED      # совместимый алиас пиковой скорости
STAND_OFFSET = pygame.Vector2(-74.0, 4.0)   # «рядом с Сергеем слева»
SHARD_COUNT = 34
SHARD_SHAKE_MIN = 0.25           # лёгкая дрожь осколков (px), чтобы не «прыгали»
SHARD_SHAKE_MAX = 0.7
SHARD_SPIN_MIN = 0.4
SHARD_SPIN_MAX = 0.75
SHARD_SPREAD_MAX = 0.85          # насколько далеко (доля от радиуса) осколки отлетают друг от друга
SHARD_SPREAD_TAU = 0.75          # плавность разлёта (секунды)
COMPANION_FLEE_START_SPEED = 230.0  # компаньонка сбегает вниз (px/с)
COMPANION_FLEE_END_SPEED = 560.0
MENU_ANIM_DURATION = 0.55        # длительность появления меню победы (секунды)
MENU_ANIM_SLIDE = 44.0           # на сколько px меню всплывает снизу
COLOR_RETURN_DURATION = 4.0      # плавный возврат цветов после конца песни добивания (секунды)


def _silhouette(src: pygame.Surface, color: tuple[int, int, int]) -> pygame.Surface:
    """Одноцветный силуэт исходного спрайта с сохранением альфа-канала."""
    if src is None:
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color, 255), (4, 4, 28, 28))
        return s
    src = ensure_srcalpha(src)
    out = pygame.Surface(src.get_size(), pygame.SRCALPHA)
    out.blit(src, (0, 0))
    try:
        import numpy as np  # noqa: F401
        rgb = pygame.surfarray.pixels3d(out)
        rgb[:, :, 0] = int(color[0])
        rgb[:, :, 1] = int(color[1])
        rgb[:, :, 2] = int(color[2])
        del rgb
    except Exception:
        # Fallback без numpy: маска по альфе -> одноцветная поверхность.
        m = pygame.mask.from_surface(src)
        out = m.to_surface(setcolor=(int(color[0]), int(color[1]), int(color[2]), 255),
                           unsetcolor=(0, 0, 0, 0))
    return out


def _poly_area(poly: list[tuple[float, float]]) -> float:
    if len(poly) < 3:
        return 0.0
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def _clip_polygon(poly: list[tuple[float, float]], px: float, py: float,
                  nx: float, ny: float) -> list[tuple[float, float]]:
    """Отсечение выпуклого многоугольника полуплоскостью dot(p - P, N) >= 0."""
    out: list[tuple[float, float]] = []
    if not poly:
        return out
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        da = (ax - px) * nx + (ay - py) * ny
        db = (bx - px) * nx + (by - py) * ny
        if da >= 0.0:
            out.append((ax, ay))
        if (da >= 0.0) != (db >= 0.0):
            denom = da - db
            if abs(denom) > 1e-9:
                t = da / denom
                out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    return out


class FinisherState:
    """Состояние и отрисовка добивания Сергея (живёт внутри `BattleScene.state == 'victory'`)."""

    _ALIASES = {
        "dark_aura": "dark_aura_funk",
        "dark_aura_funk": "dark_aura_funk",
        "montagem": "montagem_piranha",
        "montagem_piranha": "montagem_piranha",
    }

    def __init__(self, battle, *, song_key: str | None = None, rng: random.Random | None = None) -> None:
        self.battle = battle
        self.app = getattr(battle, "app", None)
        self.mode = getattr(battle, "mode", "")
        self.rng = rng if rng is not None else random.Random()
        if song_key is None or str(song_key).lower() == "random":
            key = self.rng.choice(list(DROP_TIMING.keys()))
        else:
            key = self._ALIASES.get(str(song_key).strip().lower(), "dark_aura_funk")
        self.song_key = key
        self.song_choice = key  # совместимый псевдоним
        self.song_drop_time = float(DROP_TIMING[key])
        self.start_offset = max(0.0, self.song_drop_time - FINISHER_LEAD)

        # Моменты этапов в секундах от победы (дроп в игре всегда через 5 с).
        self.drop_time = FINISHER_LEAD
        self.stand_at = self.drop_time - FINISHER_STAND_BEFORE_DROP
        self.white_at = self.drop_time - FINISHER_WHITE_BEFORE_DROP
        self.invert_end = self.drop_time + FINISHER_INVERT_DURATION
        self.shatter_at = self.drop_time   # Сергей рассыпается прямо в момент дропа
        self.menu_at = self.drop_time + FINISHER_MENU_AFTER_DROP

        self.elapsed = 0.0
        self.time = 0.0
        # Песня добивания: бой ставит реальную длину файла через
        # `set_song_duration()` сразу после `start_finisher_music()`.
        # До этого (или если длина неизвестна) конец песни не наступает.
        self.song_duration: float = 0.0
        self.song_end_at: float | None = None   # секунда таймлайна, когда файл песни закончится
        self.song_finished: bool = False        # обновляется в `update()`
        self.bw_active = False
        self.shattered = False
        self.shard_spread = 1.0
        self.menu_visible = False
        self.invert_active = False

        # Движение игрока во время «быстро-быстро» (скорость растёт к дропу):
        self.rush_radius = RUSH_RADIUS
        self.rush_speed = RUSH_START_SPEED
        self.rush_speed_start = RUSH_START_SPEED
        self.rush_speed_end = RUSH_END_SPEED
        self.rush_crossings = 0
        self._rush_angle = self.rng.uniform(0.0, math.tau)
        self._rush_target_is_boss = True
        boss_pos = pygame.Vector2(getattr(battle, "boss_pos", pygame.Vector2(0, 0)))
        self._rush_target = boss_pos
        self._prev_phase = "rush"

        # Компаньонка сбегает вниз в начале добивания:
        self.companion_start = pygame.Vector2(getattr(battle, "companion_pos", pygame.Vector2(55.0, -2.0)))
        self.companion_flee_travelled = 0.0

        # Осколки Сергея (создаются один раз в момент `shatter_at`).
        self.shards: list[dict] = []
        self._shatter_im_size: tuple[int, int] = (1, 1)
        self._boss_raw_surface: pygame.Surface | None = None
        self._sil_cache: dict[tuple, pygame.Surface] = {}

    # ------------------------------------------------------------------
    # Свойства/состояние
    # ------------------------------------------------------------------
    @property
    def phase(self) -> str:
        t = self.elapsed
        if t < self.stand_at:
            return "rush"
        if t < self.white_at:
            return "stand"
        if t < self.drop_time:
            return "white"
        if t < self.invert_end:
            return "invert"
        if t < self.shatter_at:
            return "white_after"
        if t < self.menu_at:
            return "shattered"
        return "menu"

    @property
    def player_standing(self) -> bool:
        return self.elapsed >= self.stand_at

    def set_song_duration(self, duration: float, start_offset: float | None = None) -> None:
        """Сообщить таймлайну реальную длину файла песни добивания.

        Песня стартует с `start_offset` секунды файла, поэтому в игровом
        таймлайне она закончится через `duration - start_offset` секунд
        после победы. Именно с этого момента цвета плавно возвращаются
        в норму (см. `bw_blend`).
        """
        duration = float(duration or 0.0)
        self.song_duration = duration
        offset = self.start_offset if start_offset is None else float(start_offset)
        self.song_end_at = max(0.0, duration - offset) if duration > 0.0 else None
        self.song_finished = self._is_song_finished()

    def _is_song_finished(self) -> bool:
        return self.song_end_at is not None and self.elapsed >= self.song_end_at

    @property
    def bw_blend(self) -> float:
        """Насколько мир ещё бело-чёрный: 1.0 — полный ч/б, 0.0 — обычные цвета.

        До конца песни добивания — строго 1.0. После конца песни плавно
        (smoothstep) уходит в 0 за `COLOR_RETURN_DURATION` секунд: игрок,
        долго сидящий в меню победы после тишины, видит, как мир оживает.
        """
        if self.elapsed < self.white_at or self.song_end_at is None:
            return 1.0 if self.elapsed >= self.white_at else 0.0
        t = self.elapsed - self.song_end_at
        if t <= 0.0:
            return 1.0
        p = min(1.0, t / max(1e-6, COLOR_RETURN_DURATION))
        smooth = p * p * (3.0 - 2.0 * p)
        return 1.0 - smooth

    @property
    def menu_anim_t(self) -> float:
        """Сколько секунд прошло с момента появления меню победы (для анимации)."""
        if not self.menu_visible:
            return 0.0
        return max(0.0, self.elapsed - self.menu_at)

    def standing_pos(self) -> pygame.Vector2:
        return pygame.Vector2(self.battle.boss_pos) + STAND_OFFSET

    # ------------------------------------------------------------------
    # Запуск/обновление
    # ------------------------------------------------------------------
    def begin(self) -> None:
        """Сразу отдаляем камеру и фокусируем её на Сергее (старт добивания)."""
        b = self.battle
        cam = getattr(b, "camera", None)
        if cam is not None:
            cam.zoom_factor = FINISHER_ZOOM
            cam.drift.update(0.0, 0.0)
            cam.offset.update(0.0, 0.0)
            cam.center.update(b.boss_pos.x, b.boss_pos.y - 20.0)
            try:
                cam.setup_surface(b.app.canvas)
            except Exception:
                pass
        b.player_moving = True

    def update(self, dt: float, *args, **kwargs) -> None:
        """Продвинуть таймлайн добивания, движение игрока, камеру и эффекты."""
        dt = max(0.0, float(dt))
        self.elapsed += dt
        self.time += dt
        b = self.battle

        # Компаньонка убегает вниз, пока не начнётся бело-чёрный мир.
        self._update_companion_flee(dt)

        # Движение игрока: до -1 с до дропа мчится сквозь Сергея всё быстрее,
        # затем встаёт слева.
        if self.elapsed < self.stand_at:
            progress = max(0.0, min(1.0, self.elapsed / max(1e-6, self.stand_at)))
            self.rush_speed = self.rush_speed_start + (
                self.rush_speed_end - self.rush_speed_start
            ) * (progress ** 1.6)
            self._update_rush(dt)
        else:
            self._place_player_standing()

        # Переход в бело-чёрный мир (за 0.1 с до дропа) и инверсия на 0.2 с.
        # После конца песни добивания ч/б плавно растворяется в обычных цветах;
        # когда растворение закончилось (`bw_blend == 0`), бой рисует обычный мир сам.
        self.song_finished = self._is_song_finished()
        self.bw_active = self.elapsed >= self.white_at and self.bw_blend > 0.0
        self.invert_active = self.drop_time <= self.elapsed < self.invert_end

        # Осколки появляются прямо на дропе и плавно отлетают друг от друга.
        if not self.shattered and self.elapsed >= self.shatter_at:
            self._shatter()
        self.shard_spread = self._current_shard_spread()

        self.menu_visible = self.elapsed >= self.menu_at
        self._apply_camera(dt=None)

    def _update_companion_flee(self, dt: float) -> None:
        """Компаньонка поспешно сбегает вниз (прочь из кадра) во время добивания."""
        b = self.battle
        comp = getattr(b, "companion_pos", None)
        if comp is None or dt <= 0.0:
            return
        if self.elapsed >= self.white_at:
            return
        progress = max(0.0, min(1.0, self.elapsed / max(1e-6, self.stand_at)))
        speed = COMPANION_FLEE_START_SPEED + (
            COMPANION_FLEE_END_SPEED - COMPANION_FLEE_START_SPEED
        ) * (progress ** 1.3)
        dy = speed * dt
        comp.y += dy
        comp.x += math.sin(self.elapsed * 5.0) * 14.0 * dt
        self.companion_flee_travelled += dy
        b.companion_hiding = False

    def _current_shard_spread(self) -> float:
        """Плавный разлёт осколков: стремится к 1 + SHARD_SPREAD_MAX и не улетает бесконечно."""
        if not self.shattered:
            return 1.0
        t = max(0.0, self.elapsed - self.shatter_at)
        return 1.0 + SHARD_SPREAD_MAX * (1.0 - math.exp(-t / max(1e-6, SHARD_SPREAD_TAU)))

    def _next_rush_angle(self) -> float:
        # Золотой угол + небольшой случайный разброс: каждый проход с новой стороны.
        return (self._rush_angle + math.radians(137.5) + self.rng.uniform(-0.45, 0.45)) % math.tau

    def _update_rush(self, dt: float) -> None:
        b = self.battle
        boss_pos = pygame.Vector2(b.boss_pos)
        remaining = self.rush_speed * dt
        start_pos = pygame.Vector2(b.player_pos)
        # Если проверка старта: первый отрезок всегда ведёт к Сергею.
        if self._rush_target_is_boss:
            self._rush_target = pygame.Vector2(boss_pos)
        guard = 0
        while remaining > 1e-9 and guard < 16:
            guard += 1
            target = self._rush_target
            delta = target - b.player_pos
            dist = delta.length()
            if dist <= remaining:
                b.player_pos.update(target)
                remaining -= dist
                if self._rush_target_is_boss:
                    # Прошли сквозь Сергея — выбираем новую сторону и уходим на радиус.
                    self.rush_crossings += 1
                    self._rush_angle = self._next_rush_angle()
                    u = pygame.Vector2(math.cos(self._rush_angle), math.sin(self._rush_angle))
                    self._rush_target = boss_pos + u * self.rush_radius
                    self._rush_target_is_boss = False
                else:
                    # Достигли дальней точки — снова мчимся сквозь Сергея.
                    self._rush_target = pygame.Vector2(boss_pos)
                    self._rush_target_is_boss = True
            else:
                b.player_pos.update(b.player_pos + delta / dist * remaining)
                remaining = 0.0

        disp = pygame.Vector2(b.player_pos) - start_pos
        if disp.length_squared() > 1e-6:
            if abs(disp.x) >= abs(disp.y):
                b.player_dir = "right" if disp.x >= 0 else "left"
            else:
                b.player_dir = "down" if disp.y >= 0 else "up"
        b.player_moving = True

    def _place_player_standing(self) -> None:
        b = self.battle
        pos = self.standing_pos()
        b.player_pos.update(pos)
        b.player_dir = "right"
        b.player_moving = False

    def _apply_camera(self, dt: float | None = None) -> None:
        b = self.battle
        cam = getattr(b, "camera", None)
        if cam is None:
            return
        target = pygame.Vector2(b.boss_pos) + pygame.Vector2(0.0, -20.0)
        if dt is None:
            cam.zoom_factor = FINISHER_ZOOM
            cam.center.update(target)
        else:
            cam.zoom_factor += (FINISHER_ZOOM - cam.zoom_factor) * (1.0 - math.exp(-10.0 * max(0.0, dt)))
            cam.follow(target, dt, stiffness=9.0)
        cam.drift.update(0.0, 0.0)
        cam.offset.update(0.0, 0.0)

    # ------------------------------------------------------------------
    # Осколки Сергея
    # ------------------------------------------------------------------
    def _boss_sprite_raw(self) -> pygame.Surface:
        b = self.battle
        assets = getattr(getattr(b, "app", None), "assets", None)
        stem = getattr(b, "boss_stem", "shocked")
        raw = None
        if assets is not None:
            raw = getattr(assets, "sergey", {}).get(stem)
            if raw is None:
                raw = next(iter(getattr(assets, "sergey", {}).values()), None)
        if raw is None:
            raw = pygame.Surface((120, 120), pygame.SRCALPHA)
            pygame.draw.rect(raw, (120, 120, 120, 255), (12, 12, 96, 96), border_radius=12)
        self._boss_raw_surface = raw
        return raw

    def _split_rect_polygons(self, w: float, h: float, count: int) -> list[list[tuple[float, float]]]:
        polygons: list[list[tuple[float, float]]] = [[
            (0.0, 0.0), (float(w), 0.0), (float(w), float(h)), (0.0, float(h)),
        ]]
        attempts = 0
        while len(polygons) < count and attempts < count * 12:
            attempts += 1
            idx = max(range(len(polygons)), key=lambda i: _poly_area(polygons[i]))
            poly = polygons[idx]
            area = _poly_area(poly)
            if area < 12.0 or len(poly) < 3:
                break
            cx = sum(p[0] for p in poly) / len(poly)
            cy = sum(p[1] for p in poly) / len(poly)
            # Точка внутри выпуклого многоугольника: центроид + сдвиг к случайной вершине.
            vx, vy = poly[self.rng.randrange(len(poly))]
            k = self.rng.uniform(0.0, 0.22)
            px, py = cx + (vx - cx) * k, cy + (vy - cy) * k
            ang = self.rng.uniform(0.0, math.tau)
            nx, ny = math.cos(ang), math.sin(ang)
            p1 = _clip_polygon(poly, px, py, nx, ny)
            p2 = _clip_polygon(poly, px, py, -nx, -ny)
            if len(p1) < 3 or len(p2) < 3 or _poly_area(p1) < 2.0 or _poly_area(p2) < 2.0:
                continue
            polygons.pop(idx)
            polygons.append(p1)
            polygons.append(p2)
        return polygons

    @staticmethod
    def _alpha_array(surf: pygame.Surface):
        """Массив альфы [w, h] (uint8) без numpy-зависимости на уровне модуля."""
        import numpy as np
        if surf.get_flags() & pygame.SRCALPHA or surf.get_masks()[3] != 0:
            pa = pygame.surfarray.pixels_alpha(surf)
            arr = pa.copy()
            del pa
            return arr
        # Нет альфа-канала — считаем всю поверхность непрозрачной.
        return np.full(surf.get_size(), 255, dtype=np.uint8)

    def _make_piece_surface(self, src_alpha, poly: list[tuple[float, float]]) -> tuple[pygame.Surface, pygame.Surface, tuple[float, float]] | None:
        """Создаёт пару (чёрный, белый) вариантов осколка для обычного и инвертированного мира."""
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0 = max(0, int(math.floor(min(xs))))
        y0 = max(0, int(math.floor(min(ys))))
        x1 = min(src_alpha.shape[0], int(math.ceil(max(xs))))
        y1 = min(src_alpha.shape[1], int(math.ceil(max(ys))))
        bw, bh = x1 - x0, y1 - y0
        if bw < 2 or bh < 2:
            return None
        mask = pygame.Surface((bw, bh), pygame.SRCALPHA)
        pts = [(p[0] - x0, p[1] - y0) for p in poly]
        pygame.draw.polygon(mask, (255, 255, 255, 255), pts)
        try:
            import numpy as np
            mask_a = self._alpha_array(mask)
            src_crop = src_alpha[x0:x1, y0:y1]
            comb = ((src_crop.astype(np.uint16) * mask_a.astype(np.uint16)) // 255).astype(np.uint8)
            if int((comb > 8).sum()) < 3:
                return None
            def _tinted(rgb: tuple[int, int, int]) -> pygame.Surface:
                pc = pygame.Surface((bw, bh), pygame.SRCALPHA)
                pc.fill((rgb[0], rgb[1], rgb[2], 255))
                pa = pygame.surfarray.pixels_alpha(pc)
                pa[:, :] = comb
                del pa
                return pc
            dark = _tinted((0, 0, 0))
            light = _tinted((255, 255, 255))
        except Exception:
            # Fallback без numpy: прямоугольные осколки.
            dark = pygame.Surface((bw, bh), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 255))
            light = pygame.Surface((bw, bh), pygame.SRCALPHA)
            light.fill((255, 255, 255, 255))
        center = (x0 + bw * 0.5 - src_alpha.shape[0] * 0.5,
                  y0 + bh * 0.5 - src_alpha.shape[1] * 0.5)
        return dark, light, center

    def _shatter(self) -> None:
        if self.shattered:
            return
        self.shattered = True
        b = self.battle
        try:
            raw = self._boss_sprite_raw()
            z = float(getattr(b.camera, "zoom", 0.0) or FINISHER_ZOOM)
            scaled = zoom_scaled(ensure_srcalpha(raw), z)
            self._shatter_im_size = scaled.get_size()
            alpha = self._alpha_array(scaled)
            w, h = scaled.get_size()
            polys = self._split_rect_polygons(float(w), float(h), SHARD_COUNT)
            pieces: list[dict] = []
            for poly in polys:
                made = self._make_piece_surface(alpha, poly)
                if made is None:
                    continue
                piece, piece_inv, center = made
                pieces.append({
                    "surface": piece,
                    "surface_inv": piece_inv,
                    "offset": center,
                    "phase": self.rng.uniform(0.0, math.tau),
                    "amp": self.rng.uniform(SHARD_SHAKE_MIN, SHARD_SHAKE_MAX),
                    "spin": self.rng.uniform(SHARD_SPIN_MIN, SHARD_SPIN_MAX),
                })
            self.shards = pieces
        except Exception:
            # Аварийный запас: хотя бы несколько прямоугольных осколков, не роняем победу.
            self.shards = []
            raw = self._boss_sprite_raw()
            w, h = max(8, raw.get_width()), max(8, raw.get_height())
            self._shatter_im_size = (w, h)
            for i in range(12):
                px = (i % 4) * (w // 4)
                py = (i // 4) * (h // 3)
                pw, ph = max(3, w // 4), max(3, h // 3)
                piece = pygame.Surface((pw, ph), pygame.SRCALPHA)
                piece.fill((0, 0, 0, 255))
                piece_inv = pygame.Surface((pw, ph), pygame.SRCALPHA)
                piece_inv.fill((255, 255, 255, 255))
                self.shards.append({
                    "surface": piece,
                    "surface_inv": piece_inv,
                    "offset": (px + pw / 2 - w / 2, py + ph / 2 - h / 2),
                    "phase": self.rng.uniform(0.0, math.tau),
                    "amp": self.rng.uniform(SHARD_SHAKE_MIN, SHARD_SHAKE_MAX),
                    "spin": 0.6,
                })
        # Сбрасываем FX-взрыв/волны, чтобы на белом мире не оставалось цветного мусора.
        try:
            b.fx.clear(clear_craters=False)
        except Exception:
            pass
        try:
            b.emote_sys.clear()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Отрисовка бело-чёрного мира (обычный + инвертированный)
    # ------------------------------------------------------------------
    def _cached_silhouette_scaled(self, raw: pygame.Surface, color: tuple[int, int, int],
                                 z: float | None = None, target_h: int | None = None) -> pygame.Surface:
        key = (id(raw), raw.get_size(), color, round(float(z or 0.0), 4), int(target_h or 0))
        cached = self._sil_cache.get(key)
        if cached is not None:
            return cached
        sil = _silhouette(raw, color)
        if target_h is not None:
            tw = max(1, int(round(sil.get_width() * (target_h / float(max(1, sil.get_height()))))))
            out = get_smooth_scaled(sil, (tw, int(target_h))) or ensure_srcalpha(pygame.transform.scale(sil, (tw, int(target_h))))
        else:
            out = zoom_scaled(sil, float(z or 1.0))
        if len(self._sil_cache) > 128:
            self._sil_cache.clear()
        self._sil_cache[key] = out
        return out

    def draw_world(self, surf: pygame.Surface) -> None:
        """Бело-чёрный мир добивания с плавным растворением в обычных цветах.

        Пока песня добивания играет, `bw_blend == 1` и рисуется только ч/б мир
        (как раньше). После её конца ч/б слой постепенно теряет непрозрачность
        поверх обычного мира боя (`battle._draw_world`), пока цвета полностью
        не вернутся. При `bw_blend == 0` сразу рисуется обычный мир.
        """
        blend = float(self.bw_blend)
        battle = self.battle
        draw_normal = getattr(battle, "_draw_world", None)
        if blend <= 0.0:
            if draw_normal is not None:
                draw_normal(surf)
            else:
                self._draw_bw_world(surf)
            return
        if blend >= 1.0 or draw_normal is None:
            self._draw_bw_world(surf)
            return
        bw_layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        self._draw_bw_world(bw_layer)
        draw_normal(surf)
        bw_layer.set_alpha(int(round(255.0 * blend)))
        surf.blit(bw_layer, (0, 0))

    def _draw_bw_world(self, surf: pygame.Surface) -> None:
        """Рисует белый (или инвертированный чёрный) мир с чёрными (белыми) силуэтами."""
        b = self.battle
        cam = b.camera
        assets = getattr(getattr(b, "app", None), "assets", None)
        inverted = bool(self.invert_active)
        bg = (0, 0, 0) if inverted else (255, 255, 255)
        fg = (255, 255, 255) if inverted else (0, 0, 0)
        surf.fill(bg)
        cam.setup_surface(surf)
        z = float(getattr(cam, "zoom", 0.0) or FINISHER_ZOOM)

        sx, sy = cam.world_to_screen_xy(b.boss_pos.x, b.boss_pos.y)
        if not self.shattered:
            raw = self._boss_sprite_raw()
            im = self._cached_silhouette_scaled(raw, fg, z=z)
            # Лёгкое покачивание как у обычного Сергея (но без цветных деталей).
            bob = math.sin(b.time * 5.0) * 5.0 * z
            rect = im.get_rect(midbottom=(sx, int(round(sy + bob))))
            surf.blit(im, rect)
            self._bw_boss_rect = rect
        else:
            im_w, im_h = self._shatter_im_size
            anchor_cx = float(sx)
            anchor_cy = float(sy) - im_h * 0.5
            t = b.time
            spread = float(getattr(self, "shard_spread", 1.0) or 1.0)
            for sh in self.shards:
                piece = sh.get("surface_inv") if inverted else sh["surface"]
                if piece is None:
                    piece = sh["surface"]
                phase = sh["phase"]
                amp = sh["amp"]
                jx = math.sin(t * 41.0 + phase) * amp
                jy = math.cos(t * 37.0 + phase * 1.3) * amp
                ang = math.sin(t * 29.0 + phase * 0.7) * 1.2 * sh.get("spin", 1.0)
                draw_piece = piece
                if abs(ang) > 0.05:
                    draw_piece = pygame.transform.rotate(piece, ang)
                cx = int(round(anchor_cx + sh["offset"][0] * spread + jx))
                cy = int(round(anchor_cy + sh["offset"][1] * spread + jy))
                surf.blit(draw_piece, draw_piece.get_rect(center=(cx, cy)))
            self._bw_boss_rect = pygame.Rect(int(anchor_cx - im_w * 0.5), int(anchor_cy - im_h * 0.5),
                                             int(im_w), int(im_h))

        # Игрок («димас ботяра») — чёрный/белый силуэт слева от Сергея.
        px, py = cam.world_to_screen_xy(b.player_pos.x, b.player_pos.y)
        fem = getattr(b, "femboy_timer", 0.0) > 0.0
        if assets is not None:
            try:
                praw = assets.bob_sprite(b.player_dir, b.player_moving, b.time, femboy=fem,
                                         blood_ratio=None)
            except Exception:
                praw = assets.bob_sprite("right", False, b.time)
        else:
            praw = None
        target_h = int(round((PLAYER_FEMBOY_HEIGHT if fem else PLAYER_DRAW_HEIGHT) * z))
        player_im = self._cached_silhouette_scaled(praw, fg, z=z, target_h=max(1, target_h))
        prect = player_im.get_rect(midbottom=(px, py))
        surf.blit(player_im, prect)
        self._bw_player_rect = prect

    # Совместимый алиас для старых вызовов.
    def draw_overlay(self, surf: pygame.Surface) -> None:
        if self.bw_active:
            self.draw_world(surf)
