# -*- coding: utf-8 -*-
"""Визуальные эффекты боя: взрывы (шрапнель, ударные волны, дым и искры), тряска камеры,
числа урона, трассеры выстрелов, предупреждения о наземных бомбах и кратеры."""
from __future__ import annotations

import math
import random

import pygame

from game.core.utils import draw_text
from game.core.config import asset


class Spark:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "drag", "grav", "kind")

    def __init__(self, x, y, vx, vy, life, color, size=3.0, drag=2.5, grav=0.0, kind="spark"):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = max(0.05, life)
        self.color = color
        self.size = size
        self.drag = drag
        self.grav = grav
        self.kind = kind


class Shockwave:
    __slots__ = ("x", "y", "radius", "max_radius", "life", "max_life", "color", "width")

    def __init__(self, x, y, max_radius, duration, color, width=6):
        self.x, self.y = x, y
        self.radius = 4.0
        self.max_radius = max_radius
        self.life = self.max_life = max(0.05, duration)
        self.color = color
        self.width = width


class DamageNumber:
    __slots__ = ("x", "y", "value", "life", "max_life", "color", "crit", "text")

    def __init__(self, x, y, text, color, crit=False):
        self.x, self.y = x, y
        self.text = str(text)
        self.value = 0
        self.life = self.max_life = (1.05 if crit else 0.75)
        self.color = color
        self.crit = crit


class Crater:
    __slots__ = ("x", "y", "radius", "life", "max_life", "scorch")

    def __init__(self, x, y, radius, life=16.0):
        self.x, self.y = x, y
        self.radius = radius
        self.life = self.max_life = life
        self.scorch = random.Random(int(x * 7 + y)).random()


class FXManager:
    def __init__(self, settings=None) -> None:
        self.settings = settings
        self.explosion_frames = []
        for i in range(1, 9):
            path = asset("Explosions pack", "explosion-1-a", "Sprites", f"explosion-{i}.png")
            if path.exists():
                self.explosion_frames.append(pygame.image.load(str(path)).convert_alpha())
        self.explosion_sprites = []
        self.sparks: list[Spark] = []
        self.waves: list[Shockwave] = []
        self.dmg_nums: list[DamageNumber] = []
        self.craters: list[Crater] = []
        self.rings: list[dict] = []  # расширяющиеся лучевые/шлейфовые линии
        self.floating_texts: list[dict] = []
        self.tracers: list[dict] = []
        self.rng = random.Random()
        self.shake_amp = 0.0
        self.shake_dur = 0.0
        self.shake_time = 0.0
        self.flash_alpha = 0
        self.flash_color = (255, 255, 255)
        self.hitstop = 0.0

    def clear(self, clear_craters: bool = True) -> None:
        self.explosion_sprites.clear()
        self.sparks.clear()
        self.waves.clear()
        self.dmg_nums.clear()
        self.rings.clear()
        self.floating_texts.clear()
        self.tracers.clear()
        if clear_craters:
            self.craters.clear()
        self.shake_amp = self.shake_dur = self.shake_time = 0.0

    def shake(self, power: float = 10.0, duration: float = 0.25) -> None:
        scale = float(self.settings.get("screen_shake", 1.0)) if self.settings else 1.0
        p = power * scale
        if p >= self.shake_amp or duration > self.shake_dur:
            self.shake_amp = max(self.shake_amp, p)
            self.shake_dur = self.shake_time = max(self.shake_time, duration)

    def flash(self, color=(255, 255, 255), alpha: int = 70) -> None:
        if self.settings and self.settings.get("reduce_flashes", False):
            alpha = int(alpha * 0.35)
        self.flash_alpha = max(self.flash_alpha, int(alpha))
        self.flash_color = color

    def screen_shake_offset(self) -> tuple[float, float]:
        if self.shake_time <= 0 or self.shake_amp <= 0.1:
            return (0.0, 0.0)
        p = self.shake_amp * (self.shake_time / max(0.01, self.shake_dur))
        return (self.rng.uniform(-p, p), self.rng.uniform(-p, p))

    # ------------------------------------------------------------------
    # Порождение эффектов (все позиции в мировых координатах)
    # ------------------------------------------------------------------
    def explosion(self, x: float, y: float, kind: str = "frag", scale: float = 1.0) -> None:
        """Мощный и разнообразный взрыв фугаса / тротила / кассеты / фосфора."""
        palettes = {
            "frag": [(255, 236, 120), (255, 164, 48), (245, 92, 35), (85, 78, 80)],
            "tnt": [(255, 245, 170), (255, 140, 36), (235, 66, 36), (70, 64, 66)],
            "cluster": [(255, 248, 180), (255, 190, 62), (255, 108, 46), (120, 110, 120)],
            "phosphor": [(255, 255, 230), (255, 255, 140), (180, 255, 130), (165, 255, 155)],
            "mega": [(255, 250, 220), (255, 200, 80), (255, 80, 90), (90, 84, 96)],
        }
        pal = palettes.get(kind, palettes["frag"])
        self.explosion_sprites.append({"x": x, "y": y, "scale": scale, "life": 0.48, "max_life": 0.48})
        max_r = (95 if kind != "mega" else 170) * scale
        dur = (0.45 if kind != "cluster" else 0.32) * (0.9 + 0.2 * scale)
        self.waves.append(Shockwave(x, y, max_r, dur, pal[0], width=max(3, int(8 * scale))))
        self.waves.append(Shockwave(x, y, max_r * 1.32, dur * 1.45, pal[1], width=3))

        n_sparks = int(min(60, (38 if kind != "phosphor" else 50) * scale))
        for _ in range(n_sparks):
            a = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(45, 380) * scale
            life = self.rng.uniform(0.35, 1.05)
            col = self.rng.choice(pal[:3])
            self.sparks.append(Spark(x, y, math.cos(a) * sp, math.sin(a) * sp, life, col, size=self.rng.uniform(2.5, 6.5) * scale, drag=3.0, grav=90))
        # Дымовые клубы (крупные, медленно поднимающиеся кружки)
        for _ in range(int(12 * scale)):
            a = self.rng.uniform(0, math.tau)
            d = self.rng.uniform(0, 24) * scale
            sp = self.rng.uniform(10, 65) * scale
            self.sparks.append(Spark(
                x + math.cos(a) * d, y + math.sin(a) * d,
                math.cos(a) * sp, math.sin(a) * sp - 25.0,
                self.rng.uniform(0.9, 1.9), pal[3], size=self.rng.uniform(12, 25) * scale,
                drag=1.6, grav=-18, kind="smoke",
            ))
        self.craters.append(Crater(x, y, int(26 * scale), life=22.0))
        if len(self.craters) > 70:
            del self.craters[:len(self.craters) - 70]
        self.shake(8 * scale if kind != "phosphor" else 12 * scale, 0.28)

    # Палитра крови: тёмная венозная, алая артериальная и пара промежуточных.
    BLOOD_COLORS = ((150, 12, 24), (188, 20, 34), (118, 8, 18), (214, 46, 54))

    def blood_burst(self, x: float, y: float, count: int = 12, speed: float = 200.0) -> None:
        """Брызги крови игрока при уроне (мировые координаты; включается настройкой `show_blood`).

        Капли летят вверх-в стороны и падают с гравитацией — читается как «кровь», а не искры:
        у них `kind="blood"`, свой цвет и никакого белого блика в отрисовке.
        """
        if count <= 0 or len(self.sparks) > 700:
            return
        for _ in range(int(count)):
            ang = self.rng.uniform(-math.pi * 0.88, -math.pi * 0.12)
            sp = self.rng.uniform(0.35, 1.25) * float(speed)
            self.sparks.append(Spark(
                x + self.rng.uniform(-7.0, 7.0), y + self.rng.uniform(-12.0, 6.0),
                math.cos(ang) * sp, math.sin(ang) * sp,
                self.rng.uniform(0.32, 0.72),
                self.rng.choice(self.BLOOD_COLORS),
                size=self.rng.uniform(2.2, 4.8), drag=1.3, grav=600.0, kind="blood",
            ))

    def hit_burst(self, x: float, y: float, color=(255, 105, 200), count: int = 8, speed: float = 170) -> None:
        for _ in range(count):
            a = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(0.4, 1.2) * speed
            self.sparks.append(Spark(x, y, math.cos(a) * sp, math.sin(a) * sp, self.rng.uniform(0.18, 0.42), color, size=self.rng.uniform(2.2, 4.6), drag=4.0))

    def slash_arc_fx(self, x: float, y: float, angle: float, reach: float, color=(120, 225, 255),
                     half: float = 0.72) -> None:
        self.rings.append({"x": x, "y": y, "angle": angle, "reach": reach, "life": 0.26,
                           "max_life": 0.26, "color": color, "half": half})

    def tracer(self, x1, y1, x2, y2, color=(120, 220, 255), width=3, life=0.18) -> None:
        self.tracers.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": color, "width": width, "life": life, "max_life": life})

    def damage_text(self, x: float, y: float, text, color=(255, 235, 120), crit: bool = False) -> None:
        if self.settings and not self.settings.get("show_damage_numbers", True) and not crit:
            return
        if len(self.dmg_nums) > 90:
            del self.dmg_nums[:25]
        self.dmg_nums.append(DamageNumber(x + self.rng.uniform(-8, 8), y + self.rng.uniform(-6, 6), text, color, crit))

    def notice(self, text: str, color=(255, 235, 120), duration: float = 2.4, sub: str = "") -> None:
        self.floating_texts.append({"text": text, "color": color, "life": duration, "max_life": duration, "sub": sub})

    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        if self.shake_time > 0:
            self.shake_time = max(0.0, self.shake_time - dt)
        self.flash_alpha = max(0, int(self.flash_alpha - 420 * dt))

        keep_s = []
        for p in self.sparks:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vx *= max(0.0, 1.0 - p.drag * dt)
            p.vy *= max(0.0, 1.0 - p.drag * dt)
            p.vy += p.grav * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            keep_s.append(p)
        self.sparks = keep_s

        keep_w = []
        for w in self.waves:
            w.life -= dt
            if w.life > 0:
                p = 1.0 - w.life / w.max_life
                w.radius = w.max_radius * (1.0 - (1.0 - p) ** 3)
                keep_w.append(w)
        self.waves = keep_w

        keep_d = []
        for d in self.dmg_nums:
            d.life -= dt
            if d.life > 0:
                d.y -= (56 if d.crit else 44) * dt
                keep_d.append(d)
        self.dmg_nums = keep_d

        keep_c = []
        for c in self.craters:
            c.life -= dt
            if c.life > 0:
                keep_c.append(c)
        self.craters = keep_c

        self.explosion_sprites = [r for r in self.explosion_sprites if self._tick_dict(r, dt)]
        self.rings = [r for r in self.rings if self._tick_dict(r, dt)]
        self.tracers = [t for t in self.tracers if self._tick_dict(t, dt)]
        self.floating_texts = [f for f in self.floating_texts if self._tick_dict(f, dt)]

    @staticmethod
    def _tick_dict(d: dict, dt: float) -> bool:
        d["life"] -= dt
        return d["life"] > 0

    # ------------------------------------------------------------------
    # Отрисовка (всё в экранных координатах через камеру)
    # ------------------------------------------------------------------
    def draw_ground_fx(self, surf: pygame.Surface, camera) -> None:
        """Рисует следы взрывов и кратеры на земле ДО персонажей и снарядов."""
        for c in self.craters:
            sx, sy = camera.world_to_screen_xy(c.x, c.y)
            rr = max(2, int(c.radius * camera.zoom))
            lr = max(0.0, min(1.0, c.life / max(0.01, c.max_life)))
            surf_patch = pygame.Surface((rr * 2 + 6, rr * 2 + 6), pygame.SRCALPHA)
            alpha = int(120 * min(1.0, lr * 3.0))
            pygame.draw.circle(surf_patch, (48, 38, 42, alpha), (rr + 3, rr + 3), rr)
            pygame.draw.circle(surf_patch, (34, 28, 30, min(255, alpha + 30)), (rr + 3, rr + 3), max(1, int(rr * 0.62)))
            surf.blit(surf_patch, (int(sx - rr - 3), int(sy - int(rr * 0.65))))

    def draw_world(self, surf: pygame.Surface, camera, font_manager) -> None:
        for ex in self.explosion_sprites:
            if not self.explosion_frames:
                break
            frame = min(len(self.explosion_frames) - 1, int((1 - ex["life"] / ex["max_life"]) * len(self.explosion_frames)))
            image = self.explosion_frames[frame]
            size = max(1, int(100 * ex["scale"] * camera.zoom))
            image = pygame.transform.scale(image, (size, size))
            pos = camera.world_to_screen_xy(ex["x"], ex["y"])
            surf.blit(image, image.get_rect(center=pos))
        # Кратеры на земле (под объектами — вызывать draw_ground_fx отдельно до персонажей!)
        for r in self.rings:
            p = r["life"] / r["max_life"]
            alpha = int(220 * p)
            col = tuple(min(255, int(c * (0.5 + 0.5 * p))) for c in r["color"])
            sx, sy = camera.world_to_screen_xy(r["x"], r["y"])
            half = float(r.get("half", 0.72))
            rr = int(r["reach"] * camera.zoom)
            box = pygame.Rect(int(sx - rr), int(sy - rr), rr * 2, rr * 2)
            if box.w > 4 and rr < 600:
                surf.set_clip(pygame.Rect(0, 0, surf.get_width(), surf.get_height()))
                # простая отрисовка дуги многоугольником (точно и без углов направления дуги)
                pts = []
                steps = 48 if half >= 2.0 else 22
                for i in range(steps + 1):
                    a = r["angle"] - half + (2 * half) * i / steps
                    pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
                if len(pts) >= 2:
                    pygame.draw.lines(surf, col, False, [(int(x), int(y)) for x, y in pts], max(3, int(16 * p)))

        # Круги ударных волн
        for w in self.waves:
            sx, sy = camera.world_to_screen_xy(w.x, w.y)
            rr = int(w.radius * camera.zoom)
            p = max(0.0, w.life / w.max_life)
            if rr > 2:
                alpha = int(235 * p)
                ring = pygame.Surface((rr * 2 + 16, rr * 2 + 16), pygame.SRCALPHA)
                col = (*w.color, alpha)
                pygame.draw.circle(ring, col, (rr + 8, rr + 8), rr, max(2, int(w.width * p + 1)))
                surf.blit(ring, (int(sx - rr - 8), int(sy - rr - 8)))

        # Искры и дым
        for p in self.sparks:
            sx, sy = camera.world_to_screen_xy(p.x, p.y)
            if sx < -60 or sx > surf.get_width() + 60 or sy < -60 or sy > surf.get_height() + 60:
                continue
            lr = max(0.0, min(1.0, p.life / p.max_life))
            if p.kind == "smoke":
                rad = max(4, int(p.size * (1.4 - lr * 0.6)))
                ps = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(ps, (*p.color, int(105 * lr)), (rad + 2, rad + 2), rad)
                surf.blit(ps, (int(sx - rad - 2), int(sy - rad - 2)))
            elif p.kind == "blood":
                # Капля крови: тёмный сгусток без искрового блика, слегка вытянутый по полёту.
                rad = max(1, int(round(p.size * (0.55 + 0.45 * lr))))
                sx_i, sy_i = int(sx), int(sy)
                if rad <= 1:
                    surf.fill(p.color, (sx_i, sy_i, 2, 2))
                else:
                    drop_h = rad + max(0, int(abs(p.vy) / 220.0))
                    pygame.draw.ellipse(surf, p.color, (sx_i - rad, sy_i - drop_h, rad * 2, drop_h * 2))
            else:
                rad = max(2, int(p.size * lr))
                sx_i, sy_i = int(sx), int(sy)
                pygame.draw.circle(surf, p.color, (sx_i, sy_i), rad)
                if rad >= 3:
                    pygame.draw.circle(surf, (255, 250, 215), (sx_i, sy_i), max(1, rad // 2))

        # Трассеры и следы выстрелов
        for t in self.tracers:
            p = max(0.0, t["life"] / t["max_life"])
            x1, y1 = camera.world_to_screen_xy(t["x1"], t["y1"])
            x2, y2 = camera.world_to_screen_xy(t["x2"], t["y2"])
            w = max(1, int(t["width"] * p))
            pygame.draw.line(surf, t["color"], (int(x1), int(y1)), (int(x2), int(y2)), w)

    def draw_damage_numbers(self, surf: pygame.Surface, camera, font_manager, avoid_rects: list[pygame.Rect] | None = None) -> None:
        font = font_manager.current(20, bold=True)
        small = font_manager.current(16, bold=True)
        sh = surf.get_height()
        for d in self.dmg_nums:
            sx, sy = camera.world_to_screen_xy(d.x, d.y)
            f = font if d.crit else small
            px_t, py_t = float(sx), float(sy)
            if avoid_rects:
                tw, th = f.size(str(d.text))
                for _ in range(8):
                    moved = False
                    dr = pygame.Rect(0, 0, tw + 12, th + 6)
                    dr.center = (int(px_t), int(py_t))
                    for ar in avoid_rects:
                        if dr.colliderect(ar):
                            py_t = ar.bottom + th / 2.0 + 8
                            dr.center = (int(px_t), int(py_t))
                            moved = True
                    py_t = min(py_t, float(sh - 165))
                    if not moved:
                        break
            draw_text(surf, f, d.text, (px_t, py_t), d.color, anchor="center", outline=2)

    def draw_notices(self, surf: pygame.Surface, font_manager, y_base: int = 132) -> int:
        # Баннеры событий идут одним аккуратным столбиком СТРОГО по центру между боковыми HUD и тостами
        # (ширина ≤ 570px, центр 640 => x внутри [355..925], тосты начинаются с x=928 и их не закрывают!):
        from game.ui.widgets import fit_font
        y = y_base
        for ft in self.floating_texts[-2:]:
            big = fit_font(font_manager, ft["text"], 22, 570, bold=True)
            col = ft["color"]
            rect = draw_text(surf, big, ft["text"], (surf.get_width() // 2, y), col, anchor="midtop", outline=2)
            y = rect.bottom + 2
            if ft["sub"]:
                sub_f = fit_font(font_manager, ft["sub"], 13, 570, bold=False)
                srect = draw_text(surf, sub_f, ft["sub"], (surf.get_width() // 2, y), (238, 242, 255), anchor="midtop", outline=2)
                y = srect.bottom + 12
            else:
                y = rect.bottom + 10
        return y
