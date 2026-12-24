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
    # Буфер рисуем в тех же экранных координатах (сдвиг = ox, oy), чтобы координаты кнопок совпадали 1:1.
    full = pygame.Surface((sw, sh), pygame.SRCALPHA)
    draw_content(full)

    crop = panel_rect.inflate(pad * 2, pad * 2).clip(pygame.Rect(0, 0, sw, sh))
    if crop.w <= 0 or crop.h <= 0:
        return
    sub = full.subsurface(crop).copy()
    nw = max(1, int(round(sub.get_width() * scale)))
    nh = max(1, int(round(sub.get_height() * scale)))
    scaled = pygame.transform.smoothscale(sub, (nw, nh))
    if alpha < 255:
        from game.core.utils import apply_alpha_safe
        scaled = apply_alpha_safe(scaled, alpha)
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
