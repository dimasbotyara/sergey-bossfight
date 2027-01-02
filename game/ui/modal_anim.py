# -*- coding: utf-8 -*-
"""Общие хелперы плавных анимаций появления модальных окон и панелей."""
from __future__ import annotations

from typing import Callable

from collections import OrderedDict

import pygame


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float, overshoot: float = 1.45) -> float:
    t = max(0.0, min(1.0, float(t)))
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + overshoot * ((t - 1.0) ** 2)


_VEIL_CACHE: "OrderedDict[tuple[tuple[int, int], tuple[int, int, int], int], pygame.Surface]" = OrderedDict()


def _veil_surface(size: tuple[int, int], color: tuple[int, int, int], a: int) -> pygame.Surface:
    """Готовая вуаль нужного уровня: в установившемся состоянии (пауза, меню) уровень не меняется — берём из кэша."""
    key = (size, color, a)
    veil = _VEIL_CACHE.get(key)
    if veil is None:
        veil = pygame.Surface(size, pygame.SRCALPHA)
        veil.fill((color[0], color[1], color[2], a))
        _VEIL_CACHE[key] = veil
        while len(_VEIL_CACHE) > 12:
            _VEIL_CACHE.popitem(last=False)
    else:
        _VEIL_CACHE.move_to_end(key)
    return veil


def draw_modal_veil(
    surf: pygame.Surface,
    alpha_target: int,
    progress: float,
    color: tuple[int, int, int] = (4, 4, 12),
) -> None:
    """Плавно затемняет фон позади модального окна."""
    e = ease_out_cubic(progress)
    a = max(0, min(255, int(round(alpha_target * e))))
    if a <= 0:
        return
    surf.blit(_veil_surface(surf.get_size(), (color[0], color[1], color[2]), a), (0, 0))
    from game.core.native_text import active_overlay_for
    ov = active_overlay_for(surf)
    if ov is not None:
        ov.dim(a)


# Переиспользуемый прозрачный буфер для короткой анимации открытия модалок:
# выделять полноэкранную поверхность каждый кадр дорого, а содержимое панели
# рисуется всегда в одних и тех же экранных координатах.
_SCRATCH: "OrderedDict[tuple[int, int], pygame.Surface]" = OrderedDict()
# Снимок содержимого панели на время короткой анимации: содержимое модалок почти
# не меняется за ~0.3 с, поэтому перерисовываем его не каждый кадр, а 4 раза за
# анимацию (остаётся плавный отклик на разделители/наведение без перегрузки CPU).
_CONTENT_CACHE: "OrderedDict[tuple, pygame.Surface]" = OrderedDict()
_LAST_OPEN_T: "OrderedDict[object, float]" = OrderedDict()
_CONTENT_STEPS = 4
_CONTENT_CACHE_MAX = 12


def _scratch_surface(size: tuple[int, int]) -> pygame.Surface:
    full = _SCRATCH.get(size)
    if full is None:
        from game.core.utils import allow_panel_cache
        full = pygame.Surface(size, pygame.SRCALPHA)
        allow_panel_cache(full)
        _SCRATCH[size] = full
        while len(_SCRATCH) > 2:
            _SCRATCH.popitem(last=False)
    else:
        _SCRATCH.move_to_end(size)
    return full


def draw_animated_panel(
    surf: pygame.Surface,
    panel_rect: pygame.Rect,
    open_t: float,
    duration: float,
    draw_content: Callable[[pygame.Surface], None],
    *,
    veil_alpha: int = 190,
    veil_color: tuple[int, int, int] = (4, 4, 12),
    start_scale: float = 0.89,
    slide_y: float = 20.0,
    pad: int = 22,
    overshoot: float = 1.35,
    cache_key: object = None,
) -> None:
    """Рисует вуаль и анимированную панель (pop-in + fade + лёгкий подъём).

    После завершения (`open_t >= duration`) рисует содержимое напрямую в `surf` без буфера.
    """
    p = 1.0 if duration <= 0.0 else max(0.0, min(1.0, open_t / duration))
    draw_modal_veil(surf, veil_alpha, p, color=veil_color)
    if p >= 1.0:
        draw_content(surf)
        return

    e_move = ease_out_cubic(p)
    e_scale = ease_out_back(p, overshoot=overshoot)
    scale = start_scale + (1.0 - start_scale) * e_scale
    drop_y = int(round(slide_y * (1.0 - e_move)))
    alpha = max(0, min(255, int(round(255 * e_move))))

    sw, sh = surf.get_size()
    crop = panel_rect.inflate(pad * 2, pad * 2).clip(pygame.Rect(0, 0, sw, sh))
    if crop.w <= 0 or crop.h <= 0:
        return
    key = None if cache_key is None else (
        cache_key, crop.size, panel_rect.x, panel_rect.y, panel_rect.w, panel_rect.h,
        int(p * _CONTENT_STEPS),
    )
    # Новый цикл открытия (open_t пошёл с начала) обязан один раз нарисовать
    # содержимое «вживую»: так не остаётся снимков прошлого показа и не ломается
    # перехват отрисованного текста в тестах/отладке.
    is_fresh = False
    if cache_key is not None:
        prev_open_t = _LAST_OPEN_T.get(cache_key)
        is_fresh = prev_open_t is None or open_t <= 0.0 or open_t < prev_open_t - 1e-4
        _LAST_OPEN_T[cache_key] = float(open_t)
        _LAST_OPEN_T.move_to_end(cache_key)
        while len(_LAST_OPEN_T) > _CONTENT_CACHE_MAX:
            _LAST_OPEN_T.popitem(last=False)
        if is_fresh:
            for k in [k for k in _CONTENT_CACHE if k[0] == cache_key]:
                _CONTENT_CACHE.pop(k, None)
    snap = None if (key is None or is_fresh) else _CONTENT_CACHE.get(key)
    if snap is None:
        # Буфер рисуем в тех же экранных координатах, чтобы координаты кнопок совпадали 1:1.
        # Чистим только область кропа: она целиком перерисовывается, а буфер живёт между кадрами.
        full = _scratch_surface((sw, sh))
        full.fill((0, 0, 0, 0), crop)
        draw_content(full)
        if key is None:
            sub = full.subsurface(crop)
        else:
            snap = full.subsurface(crop).copy()
            _CONTENT_CACHE[key] = snap
            while len(_CONTENT_CACHE) > _CONTENT_CACHE_MAX:
                _CONTENT_CACHE.popitem(last=False)
            sub = snap
    else:
        _CONTENT_CACHE.move_to_end(key)
        sub = snap
    nw = max(1, int(round(crop.w * scale)))
    nh = max(1, int(round(crop.h * scale)))
    # Пиксельная игра: nearest-scale в ~5 раз быстрее smoothscale и не размывает шрифт.
    scaled = pygame.transform.scale(sub, (nw, nh))
    if alpha < 255:
        from game.core.utils import fade_alpha_inplace
        fade_alpha_inplace(scaled, alpha)
    dst_rect = scaled.get_rect(center=(crop.centerx, crop.centery + drop_y))
    from game.core.native_text import active_overlay_for
    ov = active_overlay_for(surf)
    if ov is not None:
        # Гасим фоновый нативный текст под самой анимируемой панелью (включая fade),
        # чтобы «Фам Суль» / «димас ботяра» не торчали поверх кнопок модалки!
        panel_dst = pygame.Rect(0, 0, int(round(panel_rect.w * scale)), int(round(panel_rect.h * scale)))
        panel_dst.center = (panel_rect.centerx, panel_rect.centery + drop_y)
        ov.fade_rect(panel_dst, alpha, radius=18)
    surf.blit(scaled, dst_rect)
