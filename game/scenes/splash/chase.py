# -*- coding: utf-8 -*-
"""Вариант 4 «Погоня»: буквы на ножках убегают от огромного Сергея, на дропе разлетаются и собираются снова."""
from __future__ import annotations

import math

import pygame

from game.core.utils import ease_in_out, ease_out_cubic, make_vertical_gradient
from game.scenes.splash.art import (DROP, SplashVariant, beat, load_sticker,
                                    progress, shake, veil)

RUN_SCALE, FINAL_SCALE = 8, 12
GROUND = 650
LEG = 36
BASE = GROUND - LEG                 # базовая линия букв во время бега
RUN_FROM = 0.75                     # Сергей врывается на сильный удар
SLOW_FROM = 3.12                    # тишина перед дропом — слоу-мо
LEAP_FROM = 4.06
REGROUP = 4.64
ARRIVALS = (4.95, 5.09, 5.30)       # буквы возвращаются под удары трека
FINAL_CENTER = (640, 330)
COLORS = ((255, 248, 196), (255, 168, 56))
OUTLINE = (44, 10, 32)
LEG_COLOR = (255, 206, 130)


def _fold(v: float, lo: float, hi: float) -> float:
    """Отражает координату внутрь отрезка — буквы отскакивают от краёв экрана."""
    span = hi - lo
    k = (v - lo) % (2 * span)
    return lo + (2 * span - k if k > span else k)


def _ease_out_back(p: float) -> float:
    q = p - 1.0
    return 1.0 + 2.70158 * q ** 3 + 1.70158 * q ** 2


class ChaseVariant(SplashVariant):
    key = "chase"
    title = "Погоня"

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        self.sergey = load_sticker("lasers2", 640)     # «пузатый» с лазерами из глаз
        self.images = [self._outlined(letter) for letter in nick.letters]
        self.word_w = nick.cols * RUN_SCALE
        self.final_origin = nick.origin(FINAL_SCALE, FINAL_CENTER)
        self.scatter_params = [
            (rng.uniform(-260, 260) + (letter.index - 5.5) * 85, rng.uniform(-980, -360),
             rng.choice((-1, 1)) * rng.uniform(260, 700))
            for letter in nick.letters
        ]
        self.streaks = [(rng.uniform(0, 1500), rng.uniform(60, 560), rng.uniform(50, 150)) for _ in range(14)]
        self.hills = [(i * 330 + rng.uniform(-60, 60), rng.uniform(120, 230), rng.uniform(170, 260)) for i in range(6)]
        self.sky = make_vertical_gradient((1280, 720), (30, 12, 54), (196, 90, 66))

    def _outlined(self, letter) -> pygame.Surface:
        face = self.nick.letter_surface(letter, FINAL_SCALE, COLORS)
        dark = self.nick.letter_surface(letter, FINAL_SCALE, OUTLINE)
        img = pygame.Surface((face.get_width() + 12, face.get_height() + 12), pygame.SRCALPHA)
        for dx, dy in ((0, 6), (12, 6), (6, 0), (6, 12), (12, 12)):
            img.blit(dark, (dx, dy))
        img.blit(face, (6, 6))
        return img

    # --- движение ----------------------------------------------------------
    @staticmethod
    def stride(t: float) -> float:
        """Фаза бега; в тишине перед дропом время «замедляется»."""
        warped = t if t < SLOW_FROM else SLOW_FROM + (t - SLOW_FROM) * 0.34
        return warped * 12.5

    @staticmethod
    def scroll(t: float) -> float:
        fast = max(0.0, min(t, SLOW_FROM) - RUN_FROM) * 780
        slow = max(0.0, min(t, DROP) - SLOW_FROM) * 230
        return fast + slow

    def word_left(self, t: float) -> float:
        start = 640 - self.word_w / 2
        x = start + (566 - start) * ease_in_out(progress(t, RUN_FROM, 1.7))
        if t > 1.7:
            x += 26 * math.sin((min(t, SLOW_FROM) - 1.7) * 3.3)
        return x

    def sergey_pos(self, t: float) -> tuple[float, float]:
        if t < 1.3:
            return -280 + 370 * ease_out_cubic(progress(t, RUN_FROM, 1.3)), GROUND
        if t < SLOW_FROM:
            return 90 + 150 * progress(t, 1.3, SLOW_FROM), GROUND
        if t < LEAP_FROM:
            return 240 + 110 * progress(t, SLOW_FROM, LEAP_FROM), GROUND
        if t < DROP:
            p = progress(t, LEAP_FROM, DROP)
            return 350 + 330 * p * p, GROUND - 150 * math.sin(math.pi * 0.7 * p)
        tau = t - DROP
        return 680 + 1500 * tau, GROUND - 150 * math.sin(math.pi * 0.7) + 500 * tau

    def _run_state(self, i: int, t: float) -> tuple[float, float, float]:
        """Центр буквы и наклон до дропа."""
        letter = self.nick.letters[i]
        x = self.word_left(t) + (letter.left + letter.right) / 2 * RUN_SCALE
        y = BASE - self.nick.body_rows * RUN_SCALE + self.nick.rows * RUN_SCALE / 2
        if t < RUN_FROM:
            return x, y - 30 * beat(t) * (1 if i % 2 == int(t * 9) % 2 else 0.6), 0.0
        ph = self.stride(t) * 1.25 + i * 0.9
        angle = -10 + 7 * math.sin(ph)
        return x, y - abs(math.sin(ph)) * 20, angle

    def _scatter_state(self, i: int, t: float) -> tuple[float, float, float]:
        x0, y0, _ = self._run_state(i, DROP)
        vx, vy, spin = self.scatter_params[i]
        tau = t - DROP
        x = _fold(x0 + vx * tau, 50, 1230)
        y = _fold(y0 + vy * tau + 0.5 * 1500 * tau * tau, 40, 660)
        return x, y, spin * tau

    # --- отрисовка ---------------------------------------------------------
    def _blit_letter(self, surf, i: int, x: float, y: float, angle: float, scale: float) -> None:
        img = self.images[i]
        if abs(scale - FINAL_SCALE) > 0.01:
            k = scale / FINAL_SCALE
            img = pygame.transform.scale(img, (round(img.get_width() * k), round(img.get_height() * k)))
        if abs(angle) > 0.5:
            img = pygame.transform.rotate(img, angle)
        surf.blit(img, img.get_rect(center=(round(x), round(y))))

    def _draw_legs(self, surf, i: int, x: float, y: float, t: float, sx: int) -> None:
        hip_y = y - self.nick.rows * RUN_SCALE / 2 + self.nick.body_rows * RUN_SCALE - 2
        running = t >= RUN_FROM
        for side, shift in ((-1, 0.0), (1, math.pi)):
            ph = self.stride(t) * 1.25 + i * 0.9 + shift
            hip = (x + side * 9 + sx, hip_y)
            foot_x = hip[0] + (17 * math.sin(ph) if running else 0)
            foot_y = GROUND - (max(0.0, math.cos(ph)) * 18 if running else 0)
            pygame.draw.line(surf, OUTLINE, hip, (foot_x, foot_y), 10)
            pygame.draw.line(surf, LEG_COLOR, hip, (foot_x, foot_y), 4)
            surf.fill(OUTLINE, (int(foot_x - 3), int(foot_y - 6), 17, 9))
            surf.fill(LEG_COLOR, (int(foot_x), int(foot_y - 4), 11, 4))

    def _draw_world(self, surf, t: float, sx: int, sy: int) -> None:
        surf.blit(self.sky, (0, 0))
        dist = self.scroll(t)
        for base, height, width in self.hills:
            x = (base - dist * 0.18) % 1980 - 300
            pygame.draw.ellipse(surf, (72, 30, 70), (x, GROUND - height / 2, width, height))
        surf.fill((36, 18, 36), (0, GROUND + sy, 1280, 720 - GROUND + 20))
        surf.fill((110, 66, 84), (0, GROUND + sy, 1280, 5))
        offset = dist % 160
        for k in range(10):
            surf.fill((88, 50, 68), (int(k * 160 - offset), GROUND + 34 + sy, 70, 8))
        if RUN_FROM <= t < DROP:
            speed = 1.0 if t < SLOW_FROM else 0.35
            for x0, y, length in self.streaks:
                x = (x0 - dist * 2.1) % 1500 - 110
                surf.fill((255, 214, 200), (int(x), int(y), int(length * speed), 3))

    def draw(self, surf: pygame.Surface, t: float) -> None:
        sx, sy = shake(t, ((RUN_FROM, 12.0), (2.25, 8.0), (2.77, 6.0), (2.83, 6.0), (DROP, 24.0), (5.30, 5.0)))
        self._draw_world(surf, t, sx, sy)

        # Огромный Сергей
        if t >= RUN_FROM:
            x, feet = self.sergey_pos(t)
            if x - self.sergey.get_width() < 1280:
                ph = self.stride(t) * 0.72
                bob = -abs(math.sin(ph)) * 30 if t < LEAP_FROM else 0.0
                lean = -7 + 5 * math.sin(ph) if t < LEAP_FROM else -18.0
                img = pygame.transform.rotate(self.sergey, lean)
                surf.blit(img, img.get_rect(midbottom=(int(x + sx), int(feet + bob + sy + 24))))
                if t < LEAP_FROM and abs(math.sin(ph)) < 0.35:
                    for k in range(4):
                        pygame.draw.circle(surf, (170, 130, 130), (int(x - 90 - k * 26 + sx), GROUND - 4 - k * 5),
                                           12 - k * 2)

        # Буквы
        for letter in self.nick.letters:
            i = letter.index
            if t < DROP:
                x, y, angle = self._run_state(i, t)
                self._draw_legs(surf, i, x, y, t, sx)
                self._blit_letter(surf, i, x + sx, y + sy, angle, RUN_SCALE)
            elif t < REGROUP:
                x, y, angle = self._scatter_state(i, t)
                self._blit_letter(surf, i, x + sx, y + sy, angle, RUN_SCALE)
            else:
                x0, y0, a0 = self._scatter_state(i, REGROUP)
                fx = self.final_origin[0] + (letter.left + letter.right) / 2 * FINAL_SCALE
                fy = self.final_origin[1] + self.nick.rows * FINAL_SCALE / 2
                arrive = ARRIVALS[i % 3]
                p = progress(t, REGROUP, arrive)
                e = _ease_out_back(p)
                a0 = (a0 + 180) % 360 - 180
                self._blit_letter(surf, i, x0 + (fx - x0) * e + sx, y0 + (fy - y0) * e + sy,
                                  a0 * (1 - ease_out_cubic(p)),
                                  RUN_SCALE + (FINAL_SCALE - RUN_SCALE) * ease_out_cubic(p))
                if arrive <= t < arrive + 0.18:
                    k = 1 - (t - arrive) / 0.18
                    size = max(2, int(10 * k))
                    for dx, dy in ((-40, -62), (34, -70), (44, 40), (-36, 52)):
                        surf.fill((255, 255, 255), (int(fx + dx * (1.4 - k)), int(fy + dy * (1.4 - k)), size, size))

        if DROP <= t < DROP + 0.3:
            veil(surf, (255, 240, 220), 230 * math.exp(-(t - DROP) * 14))
