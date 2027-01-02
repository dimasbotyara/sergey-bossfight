# -*- coding: utf-8 -*-
"""Иконка «карты старого музея» и оверлей «Суперсекретный музей аниме девочек».

Карточка музея живёт в настройках на вкладке «dimasbotyara». Внутри — галерея
фотографий из `assets/гунбейт/` (папку `mommy-asmr` музей не трогает): картинки
открываются по одной картой, которая с шансом 10% выпадает из кармана Сергея,
когда он в стане. Иконка предмета — тайл `old-map` (767) из пака kenney 1-bit.
"""
from __future__ import annotations

from collections import OrderedDict

import pygame

from game.core.config import asset
from game.core.utils import draw_round_panel, draw_text
from game.data import anime_museum as museum
from game.scenes.codex_stats import SmoothScrollbar
from game.ui.modal_anim import draw_animated_panel
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons

# «Карта» — тёплый золотисто-бумажный акцент поверх любой темы интерфейса:
MUSEUM_ACCENT = (255, 186, 92)

PANEL_RECT = pygame.Rect(150, 54, 980, 612)

TILE_W, TILE_H, TILE_GAP = 100, 118, 10
# 3 колонки в сетке: справа остаётся максимум места под крупное превью
# выбранного фото — оно показывается в лучшем качества (HD с суперсэмплингом),
# а не как миниатюра из сетки.
GRID_COLS = 3
ROW_PITCH = TILE_H + 10
COL_PITCH = TILE_W + TILE_GAP

_ICON_CACHE: dict[tuple[int, int], pygame.Surface | None] = {}
_SHEET_CACHE: dict[str, pygame.Surface | None] = {}
_THUMB_CACHE: "OrderedDict[tuple[str, int, int], pygame.Surface | None]" = OrderedDict()


# ---------------------------------------------------------------------------
# Иконка предмета: тайл 767 (old-map) из kenney 1-bit
# ---------------------------------------------------------------------------
def _kenney_sheet() -> pygame.Surface | None:
    key = "::".join(museum.ICON_SHEET)
    if key in _SHEET_CACHE:
        return _SHEET_CACHE[key]
    sheet: pygame.Surface | None = None
    try:
        raw = pygame.image.load(str(asset(*museum.ICON_SHEET)))
        sheet = raw.convert_alpha()
    except (pygame.error, OSError):
        sheet = None
    _SHEET_CACHE[key] = sheet
    return sheet


def old_map_icon(size: int = 16) -> pygame.Surface | None:
    """Пиксельная иконка `old-map` нужного размера (None, если пак недоступен)."""
    sz = max(4, int(size))
    key = (sz, museum.ITEM_TILE)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    sheet = _kenney_sheet()
    surf: pygame.Surface | None = None
    if sheet is not None:
        ts = museum.ICON_TILE_SIZE
        col = museum.ITEM_TILE % museum.ICON_SHEET_COLS
        row = museum.ITEM_TILE // museum.ICON_SHEET_COLS
        rect = pygame.Rect(col * ts, row * ts, ts, ts)
        if rect.right <= sheet.get_width() and rect.bottom <= sheet.get_height():
            try:
                tile = sheet.subsurface(rect).copy()
                surf = tile if sz == ts else pygame.transform.scale(tile, (sz, sz))
            except (pygame.error, ValueError):
                surf = None
    _ICON_CACHE[key] = surf
    return surf


# ---------------------------------------------------------------------------
# Картинки галереи: превью-плитки и большой предпросмотр (ленивые кэши)
# ---------------------------------------------------------------------------
def _decode(path) -> pygame.Surface | None:
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, OSError):
        return None


def _remember(key, surf) -> pygame.Surface | None:
    _THUMB_CACHE[key] = surf
    _THUMB_CACHE.move_to_end(key)
    while len(_THUMB_CACHE) > 96:
        _THUMB_CACHE.popitem(last=False)
    return surf


def museum_thumb(path, w: int, h: int) -> pygame.Surface | None:
    """Плитка галереи: фото обрезается по центру (сверху) и масштабируется в `w`×`h`."""
    key = (str(path), int(w), int(h))
    if key in _THUMB_CACHE:
        _THUMB_CACHE.move_to_end(key)
        return _THUMB_CACHE[key]
    img = _decode(path)
    if img is None:
        return _remember(key, None)
    iw, ih = img.get_size()
    aspect = float(w) / max(1.0, float(h))
    if iw / max(1, ih) > aspect:               # фото шире плитки — режем бока
        side_w = min(iw, max(1, int(round(ih * aspect))))
        crop = pygame.Rect((iw - side_w) // 2, 0, side_w, ih)
    else:                                      # фото выше плитки — режем сверху/снизу
        side_h = min(ih, max(1, int(round(iw / aspect))))
        crop = pygame.Rect(0, max(0, (ih - side_h) // 3), iw, side_h)
    try:
        piece = img.subsurface(crop)
    except (pygame.error, ValueError):
        piece = img
    try:
        return _remember(key, pygame.transform.smoothscale(piece, (int(w), int(h))))
    except (pygame.error, ValueError):
        return _remember(key, None)


def museum_preview(path, max_w: int, max_h: int) -> pygame.Surface | None:
    """Фото целиком, вписанное в `max_w`×`max_h` (без обрезки)."""
    key = (str(path), -int(max_w), -int(max_h))
    if key in _THUMB_CACHE:
        _THUMB_CACHE.move_to_end(key)
        return _THUMB_CACHE[key]
    img = _decode(path)
    if img is None:
        return _remember(key, None)
    iw, ih = img.get_size()
    k = min(max_w / max(1, iw), max_h / max(1, ih))
    size = (max(1, int(round(iw * k))), max(1, int(round(ih * k))))
    try:
        return _remember(key, pygame.transform.smoothscale(img, size))
    except (pygame.error, ValueError):
        return _remember(key, None)


def museum_preview_hd(path, max_w: int, max_h: int) -> pygame.Surface | None:
    """Качественное превью выбранного фото: суперсэмплинг при уменьшении.

    Сначала рендерим вдвое больше нужного размера (но не больше исходника), а
    потом единовременно уменяем `smoothscale` — так сильное уменьшение фото
    смотрится заметно чище (одноуровневый большущий фильтр чуть «мутит»).
    Используется для крупного превью справа: выбор фото должен показать
    картинку в лучшем качества, а не «как с тумбочки».
    """
    key = (str(path), -2 * int(max_w), -2 * int(max_h))
    if key in _THUMB_CACHE:
        _THUMB_CACHE.move_to_end(key)
        return _THUMB_CACHE[key]
    img = _decode(path)
    if img is None:
        return _remember(key, None)
    iw, ih = img.get_size()
    k = min(max_w / max(1, iw), max_h / max(1, ih))
    size = (max(1, int(round(iw * k))), max(1, int(round(ih * k))))
    mid = (min(iw, size[0] * 2), min(ih, size[1] * 2))
    try:
        big = pygame.transform.smoothscale(img, mid) if mid != (iw, ih) else img
        out = pygame.transform.smoothscale(big, size) if big is not img else pygame.transform.smoothscale(img, size)
        return _remember(key, out)
    except (pygame.error, ValueError):
        return _remember(key, None)


class _WheelGate:
    """Колёсико крутит галерею только над сеткой; остальной ввод проходит как есть."""

    def __init__(self, inp, wheel: int) -> None:
        self._inp = inp
        self.wheel_y = wheel

    def __getattr__(self, name):
        return getattr(self._inp, name)


# ---------------------------------------------------------------------------
# Оверлей музея
# ---------------------------------------------------------------------------
class AnimeMuseumOverlay:
    """Галерея открытых картинок. Закрывается Esc/кнопкой, листается колёсиком."""

    def __init__(self, app, highlight: str | None = None) -> None:
        self.app = app
        self.closed = False
        self.open_t = 0.0
        self.open_duration = 0.28
        self.panel_rect = pygame.Rect(PANEL_RECT)
        px, py = self.panel_rect.x, self.panel_rect.y

        self.header_icon_rect = pygame.Rect(px + 22, py + 16, 54, 54)
        self.stats_rect = pygame.Rect(px + 22, py + 78, self.panel_rect.w - 44, 44)
        self.grid_view = pygame.Rect(px + 22, py + 156, GRID_COLS * COL_PITCH - TILE_GAP, 414)
        self.grid_track = pygame.Rect(self.grid_view.right + 8, self.grid_view.y, 8, self.grid_view.h)
        self.preview_rect = pygame.Rect(
            px + 22 + GRID_COLS * COL_PITCH + 22, py + 156,
            self.panel_rect.right - 22 - (px + 22 + GRID_COLS * COL_PITCH + 22),
            self.grid_view.h,
        )

        self.close_btn = Button(
            (self.panel_rect.right - 158, py + 16, 138, 36), "Назад · Esc", self.close,
            style="dark", font_size=14, button_id="museum_close", icon="arrow_left",
        )
        self.buttons = [self.close_btn]
        # Полноэкранный просмотр выбранного фото (открывается кликом по
        # превью справа или кнопкой «На весь экран»).
        self.fullscreen = False
        self.expand_btn = Button(
            (self.preview_rect.right - 170, self.preview_rect.bottom - 46, 154, 32),
            "На весь экран", self.open_fullscreen,
            style="normal", font_size=12, button_id="museum_expand", icon="fullscreen",
        )
        self.fullscreen_close_btn = Button(
            (1280 - 22 - 176, 18, 176, 38), "Закрыть · Esc", self.close_fullscreen,
            style="dark", font_size=14, button_id="museum_fullscreen_close", icon="arrow_left",
        )

        self.scrollbar = SmoothScrollbar(self.grid_view, self.grid_track, wheel_step=ROW_PITCH * 1.2,
                                         key_step=ROW_PITCH)
        self.images = museum.gallery_images()
        self.selected: str | None = None
        if highlight and museum.image_path(highlight) is not None:
            self.selected = str(highlight)
        else:
            unlocked = museum.unlocked_ids(app.profile)
            self.selected = unlocked[-1] if unlocked else None
        self._refresh_content()

    # ------------------------------------------------------------------
    def _refresh_content(self) -> None:
        rows = max(1, (len(self.images) + GRID_COLS - 1) // GRID_COLS)
        self.scrollbar.set_content_height(rows * ROW_PITCH + 4)

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.fullscreen = False
            self.app.sounds.play_synth("ui_back", volume=0.7)

    def open_fullscreen(self) -> None:
        if self.selected and museum.image_path(self.selected) is not None:
            self.fullscreen = True
            self.app.sounds.play_synth("ui_tab", volume=0.75)

    def close_fullscreen(self) -> None:
        if self.fullscreen:
            self.fullscreen = False
            self.app.sounds.play_synth("ui_back", volume=0.65)

    # ------------------------------------------------------------------
    def update(self, inp, dt: float = 1.0 / 60.0) -> None:
        dt = max(0.0, float(dt))
        self.open_t = min(self.open_duration + 1.0, self.open_t + dt)
        if self.fullscreen:
            # Полноэкранный просмотр — отдельный верхний слой: первый Esc/клик
            # закрывает только его, не закрывая сам музей.
            if inp.esc_pressed():
                self.close_fullscreen()
                return
            if handle_buttons([self.fullscreen_close_btn], self.app):
                return
            if inp.mouse_pressed(1) or inp.mouse_pressed(3):
                self.close_fullscreen()
                return
            return
        if inp.esc_pressed():
            self.close()
            return
        mp = inp.mouse_pos
        if handle_buttons(self.buttons, self.app):
            return
        has_photo = bool(self.selected and museum.image_path(self.selected) is not None)
        if has_photo:
            if handle_buttons([self.expand_btn], self.app):
                return
            if inp.mouse_pressed(1) and self.preview_rect.collidepoint(mp):
                self.open_fullscreen()
                return
        if inp.mouse_pressed(1) and self.grid_view.collidepoint(mp):
            idx = self._tile_index_at(mp)
            if 0 <= idx < len(self.images):
                name = museum.image_id(self.images[idx])
                if museum.is_unlocked(self.app.profile, name):
                    if self.selected != name:
                        self.app.sounds.play_synth("ui_click", volume=0.8)
                    self.selected = name
                    return
        wheel = int(getattr(inp, "wheel_y", 0)) if self.grid_view.collidepoint(mp) else 0
        self.scrollbar.update(dt, _WheelGate(inp, wheel))

    def _tile_index_at(self, pos) -> int:
        scroll = int(round(self.scrollbar.scroll_y))
        col = int((pos[0] - self.grid_view.x) // COL_PITCH)
        row = int((pos[1] - self.grid_view.y + scroll) // ROW_PITCH)
        if col < 0 or col >= GRID_COLS or row < 0:
            return -1
        return row * GRID_COLS + col

    # ------------------------------------------------------------------
    def _draw_tile(self, surf: pygame.Surface, th: dict, fm, idx: int, rect: pygame.Rect) -> None:
        path = self.images[idx]
        name = museum.image_id(path)
        unlocked = museum.is_unlocked(self.app.profile, name)
        mx, my = self.app.input.mouse_pos
        hov = rect.collidepoint((mx, my)) and unlocked
        selected = name == self.selected and unlocked
        border = MUSEUM_ACCENT if selected else (th["accent2"] if hov else _mix(th["border"], th["bg"], 0.35))
        draw_round_panel(
            surf, rect,
            fill=_mix(th["bg"], MUSEUM_ACCENT, 0.12) if (selected or hov) else th["bg"],
            border=border, radius=10, width=2 if (selected or hov) else 1, shadow=False,
        )
        inner = rect.inflate(-8, -8)
        if unlocked:
            thumb = museum_thumb(path, inner.w, inner.h)
            if thumb is not None:
                surf.blit(thumb, thumb.get_rect(center=rect.center))
        else:
            icon = old_map_icon(34)
            if icon is not None:
                ghost = icon.copy()
                ghost.set_alpha(46)
                surf.blit(ghost, ghost.get_rect(center=(rect.centerx, rect.centery - 8)))
            draw_text(surf, fm.current(22, bold=True), "?", (rect.centerx, rect.centery + 12),
                      _mix(th["muted"], th["bg"], 0.25), anchor="center")
        # Номер картинки — поверх плитки в углу, чтобы галерея читалась как музей:
        num = path.stem
        badge = pygame.Rect(rect.x + 6, rect.bottom - 22, 34, 16)
        pygame.draw.rect(surf, _mix(th["bg"], MUSEUM_ACCENT, 0.28), badge, border_radius=5)
        draw_text(surf, fm.current(10, bold=True), num, badge.center, th["text"], anchor="center")

    def _draw_body(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        pr = self.panel_rect
        px, py = pr.x, pr.y
        stats = museum.museum_stats(self.app.profile)

        draw_round_panel(surf, pr, fill=th["panel"], border=MUSEUM_ACCENT, radius=18, width=3, shadow=True)
        icon = old_map_icon(44)
        draw_round_panel(surf, self.header_icon_rect, fill=_mix(th["bg"], MUSEUM_ACCENT, 0.18),
                         border=MUSEUM_ACCENT, radius=12, width=2, shadow=False)
        if icon is not None:
            surf.blit(icon, icon.get_rect(center=self.header_icon_rect.center))
        draw_text(surf, fit_font(fm, "Суперсекретный музей аниме девочек", 21, pr.w - 340, bold=True),
                  "Суперсекретный музей аниме девочек", (px + 88, py + 14), th["text"])
        draw_text(surf, fit_font(fm, "У Сергея вечно что-то выпадает из карманов", 12, pr.w - 340),
                  "У Сергея вечно что-то выпадает из карманов", (px + 88, py + 42), th["muted"])

        # Сводка: карты и открытые картинки:
        st_r = self.stats_rect
        draw_round_panel(surf, st_r, fill=th["bg"], border=_mix(th["border"], MUSEUM_ACCENT, 0.45),
                         radius=10, width=1, shadow=False)
        summary = f"Карт найдено: {stats['found']}   ·   Открыто {stats['opened']} из {stats['total']}"
        text_x = st_r.x + 14
        bar_icon = old_map_icon(22)
        if bar_icon is not None:
            surf.blit(bar_icon, bar_icon.get_rect(center=(st_r.x + 24, st_r.centery)))
            text_x = st_r.x + 44
        draw_text(surf, fit_font(fm, summary, 14, st_r.w - 260, bold=True), summary,
                  (text_x, st_r.centery), th["text"], anchor="midleft")
        frac = (stats["opened"] / stats["total"]) if stats["total"] else 0.0
        rail = pygame.Rect(st_r.right - 210, st_r.centery - 7, 196, 14)
        pygame.draw.rect(surf, th["panel"], rail, border_radius=7)
        pygame.draw.rect(surf, th["border"], rail, width=1, border_radius=7)
        fw = int(round(rail.w * max(0.0, min(1.0, frac))))
        if fw > 2:
            pygame.draw.rect(surf, MUSEUM_ACCENT, (rail.x, rail.y, fw, rail.h), border_radius=7)

        draw_text(surf, fm.current(13, bold=True), "ГАЛЕРЕЯ", (self.grid_view.x, self.grid_view.y - 22),
                  th["accent2"])
        self._draw_grid(surf, th, fm)
        self._draw_preview(surf, th, fm)

        if stats["opened"] == 0:
            draw_text(
                surf,
                fit_font(fm, "Оглуши Сергея в бою — и с шансом 10% из его кармана выпадет карта музея!", 13,
                         self.grid_view.w),
                "Оглуши Сергея в бою — и с шансом 10% из его кармана выпадет карта музея!",
                (self.grid_view.x, self.grid_view.bottom + 10), (255, 196, 110),
            )
        hint = "Колёсико — листать · клик по плитке — выбрать · клик по фото — на весь экран · Esc — закрыть"
        draw_text(surf, fit_font(fm, hint, 12, pr.w - 44), hint,
                  (px + 22, pr.bottom - 24), th["muted"])
        draw_buttons(surf, self.buttons, self.app)

    def _draw_grid(self, surf: pygame.Surface, th: dict, fm) -> None:
        gv = self.grid_view
        scroll = int(round(self.scrollbar.scroll_y))
        clip = surf.get_clip()
        surf.set_clip(gv)
        rows = (len(self.images) + GRID_COLS - 1) // GRID_COLS
        first_row = max(0, scroll // ROW_PITCH)
        last_row = min(rows, (scroll + gv.h) // ROW_PITCH + 2)
        for row in range(first_row, last_row):
            for col in range(GRID_COLS):
                idx = row * GRID_COLS + col
                if idx >= len(self.images):
                    break
                rect = pygame.Rect(
                    gv.x + col * COL_PITCH,
                    gv.y + row * ROW_PITCH - scroll,
                    TILE_W, TILE_H,
                )
                if rect.bottom < gv.y - 4 or rect.y > gv.bottom + 4:
                    continue
                self._draw_tile(surf, th, fm, idx, rect)
        surf.set_clip(clip)
        self.scrollbar.draw(surf, th, self.app.input.mouse_pos)

    def _draw_preview(self, surf: pygame.Surface, th: dict, fm) -> None:
        r = self.preview_rect
        draw_round_panel(surf, r, fill=th["bg"], border=_mix(th["border"], MUSEUM_ACCENT, 0.55),
                         radius=14, width=2, shadow=False)
        path = museum.image_path(self.selected) if self.selected else None
        if path is None:
            icon = old_map_icon(64)
            if icon is not None:
                surf.blit(icon, icon.get_rect(center=(r.centerx, r.y + 150)))
            draw_text(surf, fm.current(15, bold=True), "Картинка не выбрана",
                      (r.centerx, r.y + 210), th["muted"], anchor="center")
            draw_text(surf, fit_font(fm, "Открой карту — и здесь появится фото из коллекции", 12, r.w - 32),
                      "Открой карту — и здесь появится фото из коллекции",
                      (r.centerx, r.y + 236), th["muted"], anchor="center")
            return
        # Превью — из полноразмерного исходника с суперсэмплингом (HD): максимально
        # большой по высоте, в лучшем качества — подпись и кнопка полноэкранного
        # режима внизу.
        img = museum_preview_hd(path, r.w - 24, r.h - 66)
        if img is not None:
            surf.blit(img, img.get_rect(midtop=(r.centerx, r.y + 8)))
        else:
            draw_text(surf, fm.current(14), "Файл картинки недоступен",
                      (r.centerx, r.y + 40), th["muted"], anchor="center")
        self.expand_btn.rect = pygame.Rect(r.right - 170, r.bottom - 46, 154, 32)
        self.expand_btn.draw(surf, self.app)
        cap_w = max(80, r.w - 206)
        draw_text(surf, fit_font(fm, f"Фото №{path.stem}", 15, cap_w, bold=True),
                  f"Фото №{path.stem}", (r.x + 16, r.bottom - 46), MUSEUM_ACCENT, anchor="midleft")
        draw_text(surf, fit_font(fm, f"assets/гунбейт/{path.name}", 11, cap_w),
                  f"assets/гунбейт/{path.name}", (r.x + 16, r.bottom - 22), th["muted"], anchor="midleft")

    # ------------------------------------------------------------------
    def _draw_fullscreen(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        path = museum.image_path(self.selected) if self.selected else None
        if path is None:
            self.fullscreen = False
            return
        sw, sh = surf.get_size()
        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((8, 5, 12, 238))
        surf.blit(veil, (0, 0))
        max_w, max_h = max(160, sw - 72), max(150, sh - 104)
        img = museum_preview(path, max_w, max_h)
        if img is not None:
            r = img.get_rect(center=(sw // 2, sh // 2))
            draw_round_panel(surf, r.inflate(16, 16), fill=th["panel"],
                             border=MUSEUM_ACCENT, radius=14, width=3, shadow=True)
            surf.blit(img, r)
        draw_text(surf, fm.current(16, bold=True), f"Фото №{path.stem}",
                  (24, 22), MUSEUM_ACCENT)
        self.fullscreen_close_btn.rect = pygame.Rect(sw - 22 - 176, 18, 176, 38)
        self.fullscreen_close_btn.draw(surf, self.app)
        hint = "Клик в любом месте или Esc — закрыть полноэкранный просмотр"
        draw_text(surf, fit_font(fm, hint, 13, sw - 80), hint,
                  (sw // 2, sh - 14), th["muted"], anchor="midbottom")

    def draw(self, surf: pygame.Surface) -> None:
        draw_animated_panel(
            surf, self.panel_rect, self.open_t, self.open_duration, self._draw_body,
            veil_alpha=190, veil_color=(14, 8, 4), start_scale=0.92, slide_y=16.0, cache_key=self,
        )
        if self.fullscreen:
            self._draw_fullscreen(surf)


def _mix(a, b, t: float) -> tuple[int, int, int]:
    """Смешать два цвета (t=0 — a, t=1 — b)."""
    t = max(0.0, min(1.0, float(t)))
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )
