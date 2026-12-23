# -*- coding: utf-8 -*-
"""Вариант 1: ник плавно печатается, на дропе сверху пузом падает Сергей,
выбивает половину букв и летит дальше вниз."""
from __future__ import annotations

import math

import pygame

from game.core.utils import apply_alpha_safe, ease_out_cubic, make_vertical_gradient
from game.scenes.splash.art import (DROP, SplashVariant, beat, load_sticker,
                                    progress, shake, veil)

SCALE = 12
TYPE_FROM = 0.40              # первая буква (сильный удар трека на 0.36)
TYPE_STEP = 0.13              # дальше по букве каждые 0.13 с
SHADOW_FROM = 3.20            # в тишине перед дропом растёт тень
FALL_FROM = 3.72
HIT_ANGLE = -79.0             # падает почти плашмя, пузом
BROKEN = tuple(range(3, 9))   # «asboty» — ровно половина букв, которых он касается
DEBRIS_G = 2100.0
COLORS = ((255, 238, 160), (255, 134, 52))
SHADE = (92, 20, 44)


class CrusherVariant(SplashVariant):
    key = "crusher"
    title = "Сергей-крушитель"

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        self.origin = nick.origin(SCALE, (640, 440))
        self.sprite = load_sticker("sybau-shutyourbitchassup", 570)   # в полный рост: белая футболка, рот открыт
        first = nick.letter_rect(nick.letters[BROKEN[0]], SCALE, self.origin)
        last = nick.letter_rect(nick.letters[BROKEN[-1]], SCALE, self.origin)
        self.cx = (first.left + last.right) / 2
        self._plan_fall()
        self.debris = self._make_debris()
        self.dust = [(rng.uniform(-300, 300), rng.uniform(-420, -40), rng.uniform(3, 9)) for _ in range(46)]
        self.letter_imgs = [self._letter_with_shade(letter) for letter in nick.letters]
        self.bg = make_vertical_gradient((1280, 720), (14, 10, 34), (52, 18, 60))
        self._rotations: dict[int, pygame.Surface] = {}

    # ------------------------------------------------------------------
    def _letter_with_shade(self, letter) -> pygame.Surface:
        face = self.nick.letter_surface(letter, SCALE, COLORS)
        shade = self.nick.letter_surface(letter, SCALE, SHADE)
        img = pygame.Surface((face.get_width() + 6, face.get_height() + 6), pygame.SRCALPHA)
        img.blit(shade, (6, 6))
        img.blit(face, (0, 0))
        return img

    def _plan_fall(self) -> None:
        """Траектория падения и момент касания каждой выбиваемой буквы (по маске стикера)."""
        hit = pygame.transform.rotate(self.sprite, HIT_ANGLE)
        mask = pygame.mask.from_surface(hit, 40)
        width, height = hit.get_size()
        left = self.cx - width / 2

        def column_bottom(x: int) -> int | None:
            for y in range(height - 1, -1, -1):
                if mask.get_at((x, y)):
                    return y
            return None

        contact: dict[int, float] = {}
        for i in BROKEN:
            letter = self.nick.letters[i]
            rect = self.nick.letter_rect(letter, SCALE, self.origin)
            columns = range(max(0, int(rect.left - left)), min(width, int(rect.right - left)), 3)
            bottoms = [b for b in (column_bottom(x) for x in columns) if b is not None]
            reach = (max(bottoms) if bottoms else height / 2) - height / 2
            top = self.origin[1] + letter.top * SCALE
            contact[i] = top - reach

        self.start_y = -height / 2 - 30
        self.first_y = min(contact.values())
        duration = DROP - FALL_FROM
        self.gravity = 2 * (self.first_y - self.start_y) / duration ** 2
        self.after_speed = 0.8 * self.gravity * duration
        self.break_at = {}
        for i, target in contact.items():
            extra = max(0.0, target - self.first_y)
            tau = (-self.after_speed + math.sqrt(self.after_speed ** 2 + 2 * self.gravity * extra)) / self.gravity
            self.break_at[i] = DROP + tau

    def sergey_y(self, t: float) -> float:
        if t < DROP:
            return self.start_y + 0.5 * self.gravity * max(0.0, t - FALL_FROM) ** 2
        tau = t - DROP
        return self.first_y + self.after_speed * tau + 0.5 * self.gravity * tau * tau

    def _make_debris(self) -> list[tuple]:
        rng = self.rng
        pieces = []
        half = SCALE // 2
        for i in BROKEN:
            letter = self.nick.letters[i]
            for x, y in letter.cells:
                for dx in (0, half):
                    for dy in (0, half):
                        px = self.origin[0] + x * SCALE + dx
                        py = self.origin[1] + y * SCALE + dy
                        vx = (px - self.cx) * rng.uniform(1.0, 2.8) + rng.uniform(-90, 90)
                        vy = rng.uniform(-520, 40)
                        color = self.nick.row_color(COLORS, y)
                        pieces.append((self.break_at[i] + rng.uniform(0.0, 0.025), px, py, vx, vy, color, half))
        return pieces

    def _neighbour_tilt(self, i: int, t: float) -> tuple[float, float]:
        """Уцелевшие буквы шатаются, крайние к дырке — заваливаются в неё."""
        if t < DROP:
            return 0.0, 0.0
        tau = t - DROP
        dist = BROKEN[0] - i if i < BROKEN[0] else i - BROKEN[-1]
        wobble = 20.0 / dist * math.exp(-tau * 3.0) * math.sin(tau * 17.0)
        lean = 0.0
        if dist == 1:
            lean = (-15.0 if i < BROKEN[0] else 17.0) * ease_out_cubic(progress(t, DROP, DROP + 0.35))
        hop = -34.0 / dist * math.exp(-tau * 6.0) * abs(math.sin(tau * 13.0))
        return wobble + lean, hop

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface, t: float) -> None:
        surf.blit(self.bg, (0, 0))
        sx, sy = shake(t, ((DROP, 24.0), (4.73, 6.0), (5.09, 5.0)))
        ox, oy = self.origin[0] + sx, self.origin[1] + sy

        last_right = ox
        for letter in self.nick.letters:
            i = letter.index
            appear = TYPE_FROM + i * TYPE_STEP
            if t < appear:
                continue
            rect = self.nick.letter_rect(letter, SCALE, (ox, oy))
            last_right = rect.right
            if i in BROKEN and t >= self.break_at[i]:
                continue
            p = ease_out_cubic(progress(t, appear, appear + 0.18))
            dx, dy, angle = 0.0, (1.0 - p) * -24.0, 0.0
            if 2.0 < t < DROP:
                dy -= 7.0 * beat(t)
            if 3.55 < t < DROP:                       # буквы дрожат — чуют Сергея
                amp = 3.5 * progress(t, 3.55, DROP)
                dx += math.sin(t * 91 + i * 7) * amp
                dy += math.cos(t * 83 + i * 5) * amp * 0.6
            if i not in BROKEN:
                angle, hop = self._neighbour_tilt(i, t)
                dy += hop
            img = self.letter_imgs[i]
            if abs(angle) > 0.3:
                img = pygame.transform.rotate(img, angle)
            if p < 1.0:
                img = apply_alpha_safe(img, int(255 * p))
            surf.blit(img, img.get_rect(center=(rect.centerx + 3 + dx, rect.centery + 3 + dy)))

        # Курсор набора
        if TYPE_FROM - 0.25 <= t < 3.0 and (t < 1.95 or int(t * 3.2) % 2 == 0):
            caret_x = (last_right + SCALE // 2) if t >= TYPE_FROM else ox
            surf.fill((255, 238, 160), (caret_x, oy, SCALE // 2 + 2, self.nick.body_rows * SCALE))

        # Тень Сергея накрывает буквы, по которым он сейчас прилетит
        if SHADOW_FROM <= t < DROP:
            p = progress(t, SHADOW_FROM, DROP)
            w, h = int(140 + 470 * p), int(40 + 90 * p)
            shadow = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (4, 2, 10, int(40 + 130 * p)), shadow.get_rect())
            surf.blit(shadow, shadow.get_rect(center=(self.cx + sx, oy + 4 * SCALE)))

        # Осколки выбитых букв
        for t0, px, py, vx, vy, color, size in self.debris:
            tau = t - t0
            if tau < 0:
                continue
            y = py + vy * tau + 0.5 * DEBRIS_G * tau * tau
            if y < 730:
                surf.fill(color, (int(px + vx * tau + sx), int(y + sy), size, size))

        # Сам Сергей: заваливается на бок и проламывает строку
        if t >= FALL_FROM:
            y = self.sergey_y(t)
            if y - 320 < 720:
                if t < DROP:
                    angle = HIT_ANGLE * progress(t, FALL_FROM, DROP) ** 0.7
                else:
                    angle = HIT_ANGLE - 75.0 * (t - DROP)
                key = int(round(angle / 3.0))
                img = self._rotations.get(key)
                if img is None:
                    img = self._rotations[key] = pygame.transform.rotate(self.sprite, key * 3.0)
                surf.blit(img, img.get_rect(center=(int(self.cx + sx), int(y + sy))))

        # Пыль удара и вспышка
        if DROP <= t < DROP + 0.7:
            tau = t - DROP
            k = 1.0 - tau / 0.7
            for vx, vy, size in self.dust:
                s = max(1, int(size * k))
                x = self.cx + vx * (tau + 0.08) * 1.3
                y = self.origin[1] + 10 + vy * tau + 600 * tau * tau
                surf.fill((255, 244, 214), (int(x), int(y), s, s))
            veil(surf, (255, 255, 255), 220 * math.exp(-tau * 13))
