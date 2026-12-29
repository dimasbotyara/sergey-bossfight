# -*- coding: utf-8 -*-
"""Камера боя с обзором Ø1280 мировых единиц (CAMERA_VIEW_RADIUS = 640)."""
from __future__ import annotations

import math
import random

import pygame

from game.core.config import CAMERA_VIEW_RADIUS


# Shift отдаляет мир в два раза, не затрагивая интерфейс. Значение — множитель
# к обычному масштабу камеры; тот же контролор используется в бою и сюжетных днях.
ZOOM_OUT = 0.5
ZOOM_SPEED = 7.0


def smooth_shift_zoom(current: float, dt: float, inp) -> float:
    """Плавно менять масштаб камеры, пока удерживается левый или правый Shift."""
    shift = inp.scancode_down(pygame.KSCAN_LSHIFT) or inp.scancode_down(pygame.KSCAN_RSHIFT)
    target = ZOOM_OUT if shift else 1.0
    k = 1.0 - math.exp(-ZOOM_SPEED * max(0.0, dt))
    value = float(current) + (target - float(current)) * k
    if abs(target - value) < 0.001:
        value = target
    return value


class Camera:
    def __init__(self, view_radius: float = CAMERA_VIEW_RADIUS) -> None:
        self.view_radius = float(view_radius)
        self.center = pygame.Vector2(0.0, 0.0)
        self.zoom = 1.0
        self.base_zoom = 1.0
        # Множитель отдаления относительно обычного обзора. setup_surface()
        # не должен сбрасывать его при каждом кадре или изменении разрешения.
        self.zoom_factor = 1.0
        self.offset = pygame.Vector2(0.0, 0.0)      # тряска камеры (мировые единицы -> px)
        self.shake_amp = 0.0
        self.shake_time = 0.0
        self.shake_dur = 0.01
        self.rng = random.Random()
        self.sw = 1280
        self.sh = 720
        self.drift = pygame.Vector2(0.0, 0.0)       # плавное смещение (например опьянение)

    def setup_surface(self, surf: pygame.Surface) -> None:
        self.sw, self.sh = surf.get_size()
        # Видимый горизонтальный размер мира = ровно 2 * view_radius (1280 мировых единиц = Ø1280!)
        self.base_zoom = self.sw / (self.view_radius * 2.0)
        self.zoom = self.base_zoom * self.zoom_factor

    def update_zoom(self, dt: float, inp) -> None:
        """Shift плавно отдаляет камеру в два раза; отпускание возвращает её."""
        self.zoom_factor = smooth_shift_zoom(self.zoom_factor, dt, inp)
        self.zoom = self.base_zoom * self.zoom_factor

    def follow(self, target: pygame.Vector2, dt: float, stiffness: float = 5.5) -> None:
        k = 1.0 - math.exp(-stiffness * max(0.0, dt))
        self.center += (target - self.center) * k

    def add_shake(self, amp: float, duration: float = 0.25) -> None:
        self.shake_amp = max(self.shake_amp, amp)
        self.shake_time = max(self.shake_time, duration)
        self.shake_dur = max(0.01, self.shake_time)

    def update_shake(self, dt: float) -> None:
        if self.shake_time > 0.0:
            self.shake_time = max(0.0, self.shake_time - dt)
            k = self.shake_time / max(0.01, self.shake_dur)
            self.offset.update(self.rng.uniform(-1, 1) * self.shake_amp * k, self.rng.uniform(-1, 1) * self.shake_amp * k)
        else:
            self.shake_amp = 0.0
            self.offset.update(0.0, 0.0)

    def world_to_screen_xy(self, x: float, y: float) -> tuple[int, int]:
        sx = (x - self.center.x - self.drift.x) * self.zoom + self.sw * 0.5 + self.offset.x
        sy = (y - self.center.y - self.drift.y) * self.zoom + self.sh * 0.5 + self.offset.y
        return int(round(sx)), int(round(sy))

    def screen_to_world_xy(self, sx: float, sy: float) -> tuple[float, float]:
        wx = (sx - self.sw * 0.5 - self.offset.x) / self.zoom + self.center.x + self.drift.x
        wy = (sy - self.sh * 0.5 - self.offset.y) / self.zoom + self.center.y + self.drift.y
        return float(wx), float(wy)

    def world_to_screen(self, pos: pygame.Vector2) -> tuple[int, int]:
        return self.world_to_screen_xy(pos.x, pos.y)
