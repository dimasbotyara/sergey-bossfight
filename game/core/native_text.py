# -*- coding: utf-8 -*-
"""Нативный (Hi-DPI) слой векторного текста (Fira Code) в разрешении окна.

Игровой холст всегда 1280×720: пиксель-арт и Pixeloid рисуются туда. Но когда окно
больше 1280×720 (например, 1920×1080, 2560×1440, 4K), растягивать векторный `Fira Code`
вместе с холстом нельзя: nearest-neighbor режет буквы в пиксельный забор, а билинейный
`smoothscale` превращает их в мыло.

`NativeTextOverlay` держит одну прозрачную поверхность в точном размере вывода (`br.w × br.h`)
и рендерит туда все вызовы `draw_text()` векторных шрифтов (`SharpFont` с `sharpen_edges=False`)
настоящим FreeType в целевом кегле `round(size * scale)`.
Для честного Z-порядка `draw_round_panel()` и `draw_bar()` стирают область под новой панелью,
а `draw_modal_veil()` затемняет альфу фонового текста.
"""
from __future__ import annotations

import pygame

_ACTIVE: "NativeTextOverlay | None" = None


class NativeTextOverlay:
    """Переиспользуемый слой нативного векторного текста поверх масштабированного холста."""

    def __init__(self) -> None:
        self.surf: pygame.Surface | None = None
        self.canvas: pygame.Surface | None = None
        self.scale: float = 1.0
        self.used: bool = False
        self._font_cache: dict[tuple[str, int], pygame.font.Font] = {}
        # Одна переиспользуемая белая плашка: `blit(..., BLEND_RGBA_MULT)` в ~30 раз
        # быстрее полноэкранного `fill(..., BLEND_RGBA_MULT)` (0,7 мс против 21 мс на 1920×1080).
        self._veil: pygame.Surface | None = None
        self._veil_keep: int | None = None

    def begin(self, canvas: pygame.Surface, target_size: tuple[int, int], canvas_w: int = 1280) -> bool:
        """Открывает кадр нативного текста. Возвращает False, если окно ≤ 1280×720."""
        global _ACTIVE
        tw, th = int(target_size[0]), int(target_size[1])
        scale = tw / float(max(1, canvas_w))
        if scale <= 1.01 or tw <= 0 or th <= 0:
            self.canvas = None
            self.scale = 1.0
            self.used = False
            _ACTIVE = None
            return False
        if self.surf is None or self.surf.get_size() != (tw, th):
            self.surf = pygame.Surface((tw, th), pygame.SRCALPHA)
        else:
            self.surf.fill((0, 0, 0, 0))
        self.canvas = canvas
        self.scale = scale
        self.used = False
        _ACTIVE = self
        return True

    def end(self) -> None:
        global _ACTIVE
        _ACTIVE = None
        self.canvas = None

    def _scaled_font(self, font) -> pygame.font.Font | None:
        path = getattr(font, "_path", None)
        px_size = getattr(font, "_px_size", None)
        if not path or not px_size:
            return None
        hi_size = max(8, min(320, int(round(float(px_size) * self.scale))))
        key = (str(path), hi_size)
        cached = self._font_cache.get(key)
        if cached is not None:
            return cached
        from game.core.pixel_font import SharpFont
        if len(self._font_cache) >= 256:
            self._font_cache.clear()
        f = SharpFont(path, hi_size, sharpen_edges=False)
        self._font_cache[key] = f
        return f

    def is_vector_font(self, font) -> bool:
        return getattr(font, "_sharpen_edges", True) is False and getattr(font, "_path", None) is not None

    def draw_text(
        self,
        font,
        text: str,
        pos: tuple[float, float],
        color,
        anchor: str = "topleft",
        shadow: bool = False,
        outline: int = 0,
        outline_color=(12, 14, 24),
    ) -> bool:
        """Рисует векторную надпись прямо на `self.surf` в разрешении окна."""
        if self.surf is None:
            return False
        hi_font = self._scaled_font(font)
        if hi_font is None:
            return False
        sc = self.scale
        sx = int(round(float(pos[0]) * sc))
        sy = int(round(float(pos[1]) * sc))
        render_fn = getattr(hi_font, "render_cached", hi_font.render)
        img = render_fn(text, True, color)
        rect = img.get_rect()
        setattr(rect, anchor, (sx, sy))
        if shadow:
            sh = render_fn(text, True, (0, 0, 0))
            self.surf.blit(sh, (rect.x + max(1, int(round(2 * sc))), rect.y + max(1, int(round(3 * sc)))))
        if outline > 0:
            from game.core.utils import _outline_offsets
            hi_out = max(1, int(round(outline * sc)))
            oimg = render_fn(text, True, outline_color)
            for dx, dy in _outline_offsets(hi_out):
                self.surf.blit(oimg, (rect.x + dx, rect.y + dy))
        self.surf.blit(img, rect)
        self.used = True
        return True

    def draw_surface_text(
        self,
        font,
        text: str,
        pos: tuple[float, float],
        color,
        anchor: str = "topleft",
    ) -> bool:
        """Прямой хелпер для консоли и прочих мест, зовущих `font.render()` напрямую."""
        return self.draw_text(font, text, pos, color, anchor=anchor, shadow=False, outline=0)

    def occlude_rect(self, rect: pygame.Rect | tuple[int, int, int, int], radius: int = 0) -> None:
        """Стирает ранее нарисованный нативный текст под новой панелью/кнопкой."""
        if not self.used or self.surf is None:
            return
        r = pygame.Rect(rect)
        if r.w <= 0 or r.h <= 0:
            return
        sc = self.scale
        sr = pygame.Rect(
            int(round(r.x * sc)),
            int(round(r.y * sc)),
            max(1, int(round(r.w * sc))),
            max(1, int(round(r.h * sc))),
        )
        # Если скруглённые углы — оставляем чистый скруглённый вырез; иначе быстрый fill.
        if radius > 0:
            pygame.draw.rect(self.surf, (0, 0, 0, 0), sr, border_radius=max(1, int(round(radius * sc))))
        else:
            self.surf.fill((0, 0, 0, 0), sr)

    def fade_rect(self, rect: pygame.Rect | tuple[int, int, int, int], cover_alpha: int, radius: int = 0) -> None:
        """Ослабляет нативный текст под полупрозрачной панелью (например, pop-in модалки).

        `cover_alpha=255` полностью стирает текст под панелью, `cover_alpha=0` ничего не меняет.
        """
        if not self.used or self.surf is None:
            return
        keep = max(0, min(255, 255 - int(cover_alpha)))
        if keep >= 255:
            return
        if keep <= 0:
            self.occlude_rect(rect, radius=radius)
            return
        r = pygame.Rect(rect)
        if r.w <= 0 or r.h <= 0:
            return
        sc = self.scale
        sr = pygame.Rect(
            int(round(r.x * sc)),
            int(round(r.y * sc)),
            max(1, int(round(r.w * sc))),
            max(1, int(round(r.h * sc))),
        ).clip(self.surf.get_rect())
        if sr.w <= 0 or sr.h <= 0:
            return
        veil = self._veil_surface(keep)
        if veil is None:
            return
        if radius > 0:
            mask = pygame.Surface((sr.w, sr.h), pygame.SRCALPHA)
            mask.fill((255, 255, 255, 255))
            pygame.draw.rect(mask, (255, 255, 255, keep), mask.get_rect(), border_radius=max(1, int(round(radius * sc))))
            self.surf.blit(mask, sr.topleft, special_flags=pygame.BLEND_RGBA_MULT)
        else:
            # blit вместо fill: на больших панелях fill(..., BLEND_RGBA_MULT) в ~30 раз медленнее.
            self.surf.blit(veil, sr.topleft, sr)

    def _veil_surface(self, keep: int) -> pygame.Surface | None:
        """Белая плашка с альфой `keep` — множитель для `BLEND_RGBA_MULT`."""
        if self.surf is None or keep <= 0:
            return None
        size = self.surf.get_size()
        veil = self._veil
        if veil is None or veil.get_size() != size:
            veil = pygame.Surface(size, pygame.SRCALPHA)
            self._veil = veil
            self._veil_keep = None
        if keep != self._veil_keep:
            veil.fill((255, 255, 255, keep))
            self._veil_keep = keep
        return veil

    def dim(self, veil_alpha: int) -> None:
        """Плавно затемняет фоновый нативный текст под полупрозрачной вуалью модалки/паузы.

        Важно: используем `blit(..., BLEND_RGBA_MULT)`, а не `fill(..., BLEND_RGBA_MULT)`.
        На большом окне fill занимал ~21 мс на кадр (FPS падал до ~20), а blit той же
        плашки — ~0,7 мс. Результат побайтово тот же: альфа текста умножается на keep.
        """
        if not self.used or self.surf is None:
            return
        alpha = max(0, min(255, int(veil_alpha)))
        if alpha <= 0:
            return
        if alpha >= 255:
            self.surf.fill((0, 0, 0, 0))
            self.used = False
            return
        veil = self._veil_surface(255 - alpha)
        if veil is not None:
            self.surf.blit(veil, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    def shift_x(self, dx: int) -> None:
        """Сдвигает весь нативный текст по горизонтали (для слайд-анимации открытия настроек).

        Использует прямое копирование пиксельных буферов через `numpy` (RGB + Alpha)
        без `Surface.scroll()` и без `SRCALPHA -> SRCALPHA` `SDL_BlitSurface`, чтобы
        слайд гарантированно работал одинаково на Linux (SDL 2.32 / sdl2-compat / SDL3),
        Windows и macOS без пропадания элементов и артефактов альфы.
        """
        if not self.used or self.surf is None:
            return
        dx_i = int(dx)
        if dx_i == 0:
            return
        tw, th = self.surf.get_size()
        if abs(dx_i) >= tw:
            self.surf.fill((0, 0, 0, 0))
            self.used = False
            return
        try:
            # Единый 32-битный сдвиг RGBA через pixels2d (в 4-5x быстрее раздельных pixels3d + pixels_alpha,
            # и без единого вызова SDL_BlitSurface / Surface.scroll()).
            px = pygame.surfarray.pixels2d(self.surf)
            if dx_i < 0:
                shift = -dx_i
                src_slice = px[shift:, :].copy()
                px[: tw - shift, :] = src_slice
                px[tw - shift :, :] = 0
            else:
                shift = dx_i
                src_slice = px[: tw - shift, :].copy()
                px[shift:, :] = src_slice
                px[:shift, :] = 0
            del px
        except (ImportError, ValueError, pygame.error):
            tmp = getattr(self, "_shift_buf", None)
            if tmp is None or tmp.get_size() != (tw, th):
                tmp = pygame.Surface((tw, th), pygame.SRCALPHA)
            tmp.fill((0, 0, 0, 0))
            if dx_i < 0:
                src_rect = pygame.Rect(-dx_i, 0, tw + dx_i, th)
                tmp.blit(self.surf, (0, 0), src_rect)
            else:
                src_rect = pygame.Rect(0, 0, tw - dx_i, th)
                tmp.blit(self.surf, (dx_i, 0), src_rect)
            self._shift_buf = self.surf
            self.surf = tmp

    def composite_onto(self, dst: pygame.Surface, rect: pygame.Rect | None = None) -> None:
        """Накладывает нативный текст поверх `dst` (если масштаб совпадает — прямой blit, иначе smoothscale).

        Для поверхностей с альфа-каналом (`Amask != 0`, как бывает на Linux в SDL 2.32 / sdl2-compat / SDL3
        или на `SRCALPHA`-буферах) использует `BLEND_ALPHA_SDL2`, чтобы прозрачные пиксели с нулевой альфой
        (`dst_A == 0, src_A == 0`) никогда не перезаписывали пиксели под ними чёрными или цветными прямоугольниками.
        """
        if not self.used or self.surf is None:
            return
        target_rect = rect if rect is not None else dst.get_rect()
        src = (
            self.surf
            if self.surf.get_size() == (target_rect.w, target_rect.h)
            else pygame.transform.smoothscale(self.surf, (target_rect.w, target_rect.h))
        )
        if dst.get_masks()[3] != 0:
            dst.blit(src, target_rect.topleft, special_flags=pygame.BLEND_ALPHA_SDL2)
        else:
            dst.blit(src, target_rect.topleft)


def active_overlay_for(surf: pygame.Surface) -> NativeTextOverlay | None:
    """Возвращает активный `NativeTextOverlay`, если `surf` — главный холст текущего кадра."""
    ov = _ACTIVE
    if ov is not None and ov.canvas is surf:
        return ov
    return None
