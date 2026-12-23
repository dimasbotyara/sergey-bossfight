# -*- coding: utf-8 -*-
"""Эмоции из `assets/emotes/*.png` — реально ЛЕТАЮТ ЧАСТИЦАМИ по игре!

Где используются (по обещанию пользователю «эмоции везде и должны быть частицами»):
- в диалогах (из уголка портрета говорящего разлетаются эмоции его тона: злость,
  клоун, череп, сердца, «охренеть», слёзы, мимика);
- над головой Сергея при фазах, попаданиях по игроку, промахах ближней атаки и
  перехватах ударов по компаньону;
- над компаньоном, когда она прячется за Сергея от близости игрока (`scared`,
  `red-tired-eyes`, `smilingwithsweat`), или смущается;
- при дропах музыки Фам Суль — вокруг димаса кружит радужный вихрь эмоций
  (`drunk`, `yay`, `smileupsidedown`, `laughing`, `hot`, `evil`...);
- на экране смерти и на экране разочарованного Сергея (взлетают эмоции `judging`,
  `tireed`, `nerd`, `clown`, `suspicious` и падают с черепами);
- праздничный фонтан в главном меню и празднование победы/концовки!
"""
from __future__ import annotations

import math
import random
from collections import OrderedDict

import pygame

from game.assets.sprite_lib import ensure_srcalpha


class EmoteParticle:
    __slots__ = ("surf", "x", "y", "vx", "vy", "life", "max_life", "scale0", "scale1", "spin", "rot", "grav", "orbit_cx", "orbit_cy", "orbit_r", "orbit_ang", "orbit_speed", "orbiting", "flicker")

    def __init__(
        self,
        surf: pygame.Surface,
        x: float,
        y: float,
        vx: float = 0.0,
        vy: float = -90.0,
        life: float = 1.8,
        scale0: float = 0.6,
        scale1: float = 1.0,
        grav: float = 80.0,
        spin: float = 0.0,
    ) -> None:
        self.surf = surf
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = max(0.05, life)
        self.scale0, self.scale1 = scale0, scale1
        self.grav = grav
        self.spin = spin
        self.rot = 0.0
        self.orbiting = False
        self.orbit_cx = self.orbit_cy = 0.0
        self.orbit_r = 60.0
        self.orbit_ang = 0.0
        self.orbit_speed = 2.0
        self.flicker = False


class EmoteSystem:
    def __init__(self, assets) -> None:
        self.assets = assets
        self.particles: list[EmoteParticle] = []
        self.rng = random.Random()
        self.max_particles = 180
        self.density = 1.0
        # Кэш преобразованных (масштаб+поворот, premultiplied) базовых поверхностей частиц:
        # раньше каждая частица каждый кадр рождала новые поверхности scale/rotate/copy —
        # на сотнях частиц это заметные спайки кадра. Ключ держит ссылку на базовый спрайт.
        self._xform_cache: OrderedDict[tuple, pygame.Surface] = OrderedDict()
        self._alpha_cache: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    def clear(self) -> None:
        self.particles.clear()

    def _get_surf(self, emote_name: str, size_factor: float = 1.0) -> pygame.Surface:
        s2 = self.assets.emote_surf(emote_name, 2)
        if size_factor <= 1.1:
            return s2
        return pygame.transform.scale(s2, (max(8, int(s2.get_width() * size_factor)), max(8, int(s2.get_height() * size_factor))))

    def emit(
        self,
        names: list[str] | tuple[str, ...],
        x: float,
        y: float,
        count: int = 4,
        spread_x: float = 24.0,
        spread_y: float = 12.0,
        speed: float = 120.0,
        up_bias: float = -95.0,
        life: float = 1.9,
        scale: float = 0.85,
        grav: float = 70.0,
        world_space: bool = True,
    ) -> None:
        """Испустить частицы эмоций.

        world_space=True -> координаты мира (рисуются через камеру в бою).
        world_space=False -> экранные координаты (для диалоговых окон, меню и экрана смерти).
        """
        if self.assets.emote_names is None or not self.assets.emote_names:
            return
        # Строка одной эмоции ("skull") — это ОДНО имя, а не список букв!
        if isinstance(names, str):
            names = [names]
        # Мягко фильтруем несуществующие названия — если передали неизвестное имя, подставляем из словаря
        valid_names = [n for n in names if n in self.assets.emotes]
        if not valid_names:
            valid_names = [self.rng.choice(self.assets.emote_names)]
        count = max(1, int(count * self.density))
        for _ in range(count):
            if len(self.particles) >= self.max_particles:
                break
            nm = self.rng.choice(valid_names)
            s = self._get_surf(nm, 1.0)
            a = self.rng.uniform(-math.pi, math.pi)
            sp = self.rng.uniform(0.25, 1.0) * speed
            p = EmoteParticle(
                s,
                x + self.rng.uniform(-spread_x, spread_x),
                y + self.rng.uniform(-spread_y, spread_y),
                vx=math.cos(a) * sp,
                vy=math.sin(a) * sp * 0.6 + up_bias,
                life=life * self.rng.uniform(0.78, 1.24),
                scale0=scale * 0.65,
                scale1=scale * self.rng.uniform(0.95, 1.2),
                grav=grav,
                spin=self.rng.uniform(-2.2, 2.2),
            )
            p.flicker = not world_space
            self.particles.append(p)

    def emit_burst(self, names, x: float, y: float, count: int = 16, radius_speed: float = 260.0, life: float = 1.7, scale: float = 1.0, screen: bool = True) -> None:
        for p in self._make_burst(names, x, y, count, radius_speed, life, scale):
            p.flicker = screen
            self.particles.append(p)

    def _make_burst(self, names, x: float, y: float, count: int, radius_speed: float, life: float, scale: float):
        if isinstance(names, str):
            names = [names]
        valid = [n for n in names if n in self.assets.emotes] or list(self.assets.emotes.keys())[:5]
        out = []
        for i in range(min(count, 40)):
            s = self._get_surf(valid[i % len(valid)], 1.0)
            a = (math.tau * i / max(1, count)) + self.rng.uniform(-0.18, 0.18)
            sp = radius_speed * self.rng.uniform(0.55, 1.15)
            p = EmoteParticle(
                s, x, y,
                vx=math.cos(a) * sp, vy=math.sin(a) * sp - 30.0,
                life=life * self.rng.uniform(0.8, 1.2),
                scale0=scale * 0.7, scale1=scale * 1.05,
                grav=150.0, spin=self.rng.uniform(-3, 3),
            )
            out.append(p)
        return out

    def spawn_orbit(self, names: list[str], cx: float, cy: float, radius: float, angle: float, speed: float = 2.8, life: float = 3.5, scale: float = 1.0, screen: bool = False) -> None:
        """Добавляет эмоцию на орбиту вокруг точки (например вокруг димаса на дропах)."""
        if len(self.particles) >= self.max_particles or not self.assets.emotes:
            return
        if isinstance(names, str):
            names = [names]
        valid = [n for n in names if n in self.assets.emotes] or ["yay"]
        s = self._get_surf(self.rng.choice(valid))
        p = EmoteParticle(s, cx + math.cos(angle) * radius, cy + math.sin(angle) * radius, life=life, scale0=scale, scale1=scale * 1.15, grav=0.0)
        p.orbiting = True
        p.orbit_cx, p.orbit_cy = cx, cy
        p.orbit_r = radius
        p.orbit_ang = angle
        p.orbit_speed = speed
        p.flicker = screen
        self.particles.append(p)

    def update(self, dt: float, follow_pos: tuple[float, float] | None = None) -> None:
        keep: list[EmoteParticle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            if p.orbiting:
                if follow_pos is not None:
                    p.orbit_cx, p.orbit_cy = follow_pos
                p.orbit_ang += p.orbit_speed * dt
                p.orbit_r *= (1.0 + 0.12 * dt)
                p.x = p.orbit_cx + math.cos(p.orbit_ang) * p.orbit_r
                p.y = p.orbit_cy + math.sin(p.orbit_ang) * p.orbit_r * 0.85
                p.rot = math.sin(p.orbit_ang * 2) * 18.0
            else:
                p.vy += p.grav * dt
                p.vx *= (1.0 - 1.1 * dt)
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.rot += p.spin * dt * 28.0
            keep.append(p)
        self.particles = keep

    def draw(self, surf: pygame.Surface, camera=None, screen_layer: bool | None = None) -> None:
        sw, sh = surf.get_size()
        for p in self.particles:
            # Разделение слоёв: в бою сначала частицы мира (camera != None, flicker False), потом экранные
            if screen_layer is True and not p.flicker:
                continue
            if screen_layer is False and p.flicker:
                continue
            pos = (p.x, p.y)
            if camera is not None and not p.flicker:
                pos = camera.world_to_screen_xy(p.x, p.y)
            px, py = int(pos[0]), int(pos[1])
            life_ratio = max(0.0, min(1.0, p.life / p.max_life))
            # Быстрое появление и мягкое растворение в конце
            appear = min(1.0, (p.max_life - p.life) / 0.15 + 0.05)
            alpha = int(255 * min(1.0, life_ratio * 2.2) * appear)
            if alpha <= 0:
                continue
            sc = p.scale0 + (p.scale1 - p.scale0) * (1.0 - life_ratio)
            # Масштаб/поворот квантуем (0.05 / 1°) и берём из кэша premultiplied-базу:
            sc_q = max(0.05, round(sc * 20) / 20.0)
            ang_q = int(round(p.rot)) if (p.rot and abs(p.rot) > 1.0) else 0
            _bw = max(6, int(p.surf.get_width() * sc_q))
            _bh = max(6, int(p.surf.get_height() * sc_q))
            # Отсекаем частицы за пределами экрана ДО scale/rotate/copy/BLEND_RGBA_MULT:
            margin = max(_bw, _bh)
            if px + margin < 0 or px - margin > sw or py + margin < 0 or py - margin > sh:
                continue
            _key = (p.surf, _bw, _bh, ang_q)
            img = self._xform_cache.get(_key)
            if img is None:
                base = ensure_srcalpha(p.surf)
                if (_bw, _bh) != base.get_size():
                    base = pygame.transform.scale(base, (_bw, _bh))
                if ang_q:
                    base = pygame.transform.rotate(base, float(ang_q))
                # Premultiplied один раз при создании базы: прозрачные чёрные пиксели не темнят фон,
                # а интерполяция scale/rotate не даёт чёрной каймы (главный источник «чёрного фона»).
                img = ensure_srcalpha(base).premul_alpha()
                while len(self._xform_cache) >= 1024:
                    self._xform_cache.popitem(last=False)
                self._xform_cache[_key] = img
            else:
                self._xform_cache.move_to_end(_key)
            if alpha < 255:
                akey = (_key, alpha)
                aimg = self._alpha_cache.get(akey)
                if aimg is None:
                    aimg = img.copy()
                    aimg.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
                    while len(self._alpha_cache) >= 1024:
                        self._alpha_cache.popitem(last=False)
                    self._alpha_cache[akey] = aimg
                else:
                    self._alpha_cache.move_to_end(akey)
                img = aimg
            r = img.get_rect(center=(px, py))
            surf.blit(img, r, special_flags=pygame.BLEND_PREMULTIPLIED)
