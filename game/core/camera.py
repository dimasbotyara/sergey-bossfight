# -*- coding: utf-8 -*-
"""Камера боя с обзором Ø1280 мировых единиц (CAMERA_VIEW_RADIUS = 640)."""
from __future__ import annotations

import math
import random

import pygame

from game.core.config import CAMERA_VIEW_RADIUS


class Camera:
    def __init__(self, view_radius: float = CAMERA_VIEW_RADIUS) -> None:
        self.view_radius = float(view_radius)
        self.center = pygame.Vector2(0.0, 0.0)
        self.zoom = 1.0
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
        self.zoom = self.sw / (self.view_radius * 2.0)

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
