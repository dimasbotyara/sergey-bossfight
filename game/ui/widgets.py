# -*- coding: utf-8 -*-
"""UI-виджеты: кнопки с подгонкой текста, темы, тосты достижений и свой курсор пака ×2."""
from __future__ import annotations

import math
from collections import OrderedDict
from typing import Callable

import pygame

from game.core.config import UI_THEMES, asset
from game.core.utils import clamp, draw_round_panel, draw_text, draw_text_lines, wrap_text


def current_theme(settings) -> dict:
    tid = settings.get("ui_theme", "bar") if settings is not None else "bar"
    return UI_THEMES.get(tid, UI_THEMES["bar"])


_FIT_FONT_CACHE: OrderedDict[tuple, int] = OrderedDict()


def fit_font(fonts, text: str, base_size: int, max_w: int, bold: bool = False) -> pygame.font.Font:
    fid = fonts.settings.get("font_id", "pixeloid") if getattr(fonts, "settings", None) is not None else "pixeloid"
    bsize = int(base_size)
    key = (fid, text, bsize, int(max_w), bool(bold))
    cached_size = _FIT_FONT_CACHE.get(key)
    if cached_size is not None:
        _FIT_FONT_CACHE.move_to_end(key)
        return fonts.current(cached_size, bold=bold)
    size = bsize
    f = fonts.current(size, bold=bold)
    while size > 10 and f.size(text)[0] > max_w:
        size -= 1
        f = fonts.current(size, bold=bold)
    if len(_FIT_FONT_CACHE) >= 2048:
        _FIT_FONT_CACHE.popitem(last=False)
    _FIT_FONT_CACHE[key] = size
    return f


class Button:
    def __init__(
        self,
        rect: tuple[int, int, int, int] | pygame.Rect,
        text: str,
        callback: Callable[[], None] | None = None,
        style: str = "normal",
        font_size: int = 20,
        tooltip: str = "",
        button_id: str = "",
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.text = text
        self.callback = callback
        self.style = style
        self.font_size = font_size
        self.tooltip = tooltip
        self.id = button_id or text

    def contains(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(int(pos[0]), int(pos[1]))

    def handle(self, input_state, sounds=None) -> bool:
        if input_state.mouse_pressed(1) and self.contains(input_state.mouse_pos):
            if sounds is not None:
                sounds.play_synth("ui_click", volume=0.9, cooldown=0.03, category="ui")
            if self.callback is not None:
                self.callback()
            return True
        return False

    def draw(self, surf: pygame.Surface, app, hovered: bool = False) -> None:
        th = current_theme(app.settings)
        colors = {
            "normal": (th["panel_hover"], th["panel"]),
            "primary": (th["accent"], tuple(int(c * 0.55) for c in th["accent"])),
            "accent": (th["accent2"], tuple(int(c * 0.45) for c in th["accent2"])),
            "danger": ((214, 62, 96), (120, 24, 46)),
            "dark": (th["panel_hover"], th["bg"]),
        }
        hi, base = colors.get(self.style, colors["normal"])
        fill = hi if (hovered or self.style in ("primary", "accent")) else base
        if self.style in ("primary", "accent") and not hovered:
            fill = tuple(max(0, int(c * 0.86)) for c in hi)
        border = th["accent2"] if hovered else th["border"]
        draw_round_panel(surf, self.rect, fill, border=border, radius=10, width=2, shadow=True)
        text_col = (22, 24, 38) if self.style in ("primary", "accent") else th["text"]
        # Иконки привязаны к назначению кнопки, а не к случайному тексту.
        icon_map = {
            "play_anya": "sword", "play_famsul": "swords", "menu_museums": "chest",
            "menu_codex": "book", "menu_achievements": "star", "menu_sergey": "character",
            "menu_cursors": "cursor", "menu_endings": "flag_blue", "menu_stats": "script_text",
            "menu_settings": "settings_gear", "quick_diff": "shield",
            "menu_tutorial": "book", "tutorial_yes": "accept", "tutorial_no": "delete",
            "tutorial_exit": "arrow_left", "tutorial_resume": "arrow_play",
            "pause_resume": "arrow_play", "pause_restart": "arrow_refresh",
            "pause_settings": "settings_gear", "pause_menu": "arrow_left",
            "death_retry": "arrow_rotate_clockwise", "death_menu": "arrow_left",
            "win_endings": "flag_blue", "win_replay": "arrow_refresh", "win_menu": "arrow_left",
        }
        icon_name = icon_map.get(self.id)
        if icon_name:
            if not hasattr(Button, "_icons"):
                Button._icons = {}
            if icon_name not in Button._icons:
                path = asset("rpgiab_icon_pack_v1.3", "16x16", icon_name + ".png")
                Button._icons[icon_name] = pygame.image.load(str(path)).convert_alpha() if path.exists() else None
            icon = Button._icons[icon_name]
        else:
            icon = None
        icon_px = min(28, self.rect.h - 10, self.rect.w // 5) if icon is not None else 0
        gap = icon_px + 12 if icon_px else 0
        if icon is not None:
            img = pygame.transform.scale(icon, (icon_px, icon_px))
            surf.blit(img, img.get_rect(midleft=(self.rect.x + 10, self.rect.centery)))
        f = fit_font(app.fonts, self.text, self.font_size, max(1, self.rect.w - gap - 20), bold=self.style in ("primary", "accent"))
        draw_text(surf, f, self.text, (self.rect.centerx + gap // 2, self.rect.centery), text_col, anchor="center")


def draw_buttons(surf: pygame.Surface, buttons: list[Button], app) -> None:
    mx, my = app.input.mouse_pos
    for b in buttons:
        b.draw(surf, app, hovered=b.contains((mx, my)))


def handle_buttons(buttons: list[Button], app) -> bool:
    for b in buttons:
        if b.handle(app.input, app.sounds):
            return True
    return False


# ---------------------------------------------------------------------------
# Тосты ачивок с эмоциями из пака и звуком achievement
# ---------------------------------------------------------------------------
class ToastQueue:
    def __init__(self, app) -> None:
        self.app = app
        self.items: list[dict] = []
        self.history_count = 0

    def push(self, ach: dict) -> None:
        self.items.append({"ach": ach, "t": 0.0, "life": 4.8})
        if len(self.items) > 4:
            self.items = self.items[-4:]
        self.history_count += 1
        if self.app.sounds is not None:
            self.app.sounds.play_synth("achievement", volume=0.85, cooldown=0.12)

    def clear(self) -> None:
        self.items.clear()

    def update(self, dt: float) -> None:
        keep = []
        for it in self.items:
            it["t"] += dt
            if it["t"] < it["life"]:
                keep.append(it)
        self.items = keep

    def draw(self, surf: pygame.Surface) -> None:
        w = surf.get_width()
        th = current_theme(self.app.settings)
        y = 14.0
        for it in self.items[-3:]:
            age = it["t"]
            # Плавно въезжает справа за 0.28 с и плавно уходит последние 0.45 с
            in_k = min(1.0, age / 0.28)
            out_k = min(1.0, (it["life"] - age) / 0.45) if age > it["life"] - 0.45 else 1.0
            ease = 1.0 - (1.0 - in_k) ** 3
            pw, ph = 336, 92
            x = w + 20 - (pw + 22) * ease
            if out_k < 1.0:
                x = (w - pw - 16) + (1.0 - out_k) * (pw + 40)
            box = pygame.Rect(int(x), int(y), pw, ph)
            a = it["ach"]
            draw_round_panel(surf, box, fill=th["panel"], border=th["accent"], radius=14, width=3, shadow=True)
            # Эмоция достижения — 38x38 (×2) или 57x57 (×3) чётким пиксельным масштабом
            em = self.app.assets.emote_surf(a.get("emote", "yay"), 2)
            er = em.get_rect(center=(box.x + 36, box.y + 46))
            # Рамочка вокруг эмоции
            pygame.draw.rect(surf, th["panel_hover"], (box.x + 12, box.y + 22, 48, 48), border_radius=10)
            pygame.draw.rect(surf, th["border"], (box.x + 12, box.y + 22, 48, 48), width=2, border_radius=10)
            surf.blit(em, er)
            tx = box.x + 72
            draw_text(surf, self.app.fonts.current(14, bold=True), "ДОСТИЖЕНИЕ ОТКРЫТО!", (tx, box.y + 11), th["accent"])
            f_title = fit_font(self.app.fonts, a.get("title", ""), 20, box.w - 86, bold=True)
            draw_text(surf, f_title, a.get("title", ""), (tx, box.y + 28), th["text"])
            draw_text_lines(surf, self.app.fonts.current(13), a.get("desc", ""), (tx, box.y + 54), box.w - 86, color=th["muted"], line_height=16, max_lines=2)
            y += ph + 10


# ---------------------------------------------------------------------------
# Свой курсор из kenney_cursor-pixel-pack — ровно ×2 вместо системного!
# ---------------------------------------------------------------------------
class CursorController:
    """Управляет текущим курсором, временными показами «запрещено» (15) и выбранными игроком иконками."""

    MENU_DEFAULT = 26      # стрелка в меню (проверено: тайл 26 — аккуратная белая стрелка)
    BATTLE_DEFAULT = 122   # перекрестие прицела в бою
    FORBIDDEN = 15         # знак «запрещено» при попытке ударить компаньона!
    HAND = 86              # рука при наведении на интерактивные элементы

    def __init__(self, settings, assets=None) -> None:
        self.settings = settings
        self.assets = assets
        self.mode = "menu"            # 'menu' | 'battle' | 'cinema'
        self.hover_button = False     # при наведении на кнопку можно показывать руку 86 (мягко: только в музеях/по выбору)
        self.override_id: int | None = None
        self.override_timer: float = 0.0
        self.chosen_menu_cursor: int | None = None   # выбранный игроком курсор из Музея курсоров (по умолчанию 26)
        self.chosen_battle_cursor: int | None = None
        self.trail: list[tuple[int, int, float]] = []
        self._last_trail_pos = (0, 0)

    def show_forbidden(self, duration: float = 0.75) -> None:
        """Мгновенно меняет курсор на «запрещено» (`tile_0015`) при попытке ударить компаньона."""
        self.override_id = self.FORBIDDEN
        self.override_timer = float(duration)

    def force_forbidden_active(self, active: bool) -> None:
        if active:
            self.override_id = self.FORBIDDEN
            self.override_timer = max(self.override_timer, 0.1)

    def current_cursor_id(self) -> int:
        if self.override_timer > 0.0 and self.override_id is not None:
            return self.override_id
        if self.mode == "battle":
            if self.chosen_battle_cursor is not None and self.chosen_battle_cursor not in ():
                pass
            # В бою по умолчанию перекрестие из настроек, если игрок не выбрал свой в Музее курсоров
            if self.chosen_battle_cursor is not None:
                return int(self.chosen_battle_cursor)
            cid = int(self.settings.get("cursor_crosshair_id", self.BATTLE_DEFAULT)) if self.settings else self.BATTLE_DEFAULT
            return cid
        # Меню, настройки, диалоги, музеи
        if self.hover_button:
            # Рука из пака на кнопках — приятный живой отклик (только если разрешена и не выбран особый)
            pass
        if self.chosen_menu_cursor is not None:
            return int(self.chosen_menu_cursor)
        cid = int(self.settings.get("cursor_menu_id", self.MENU_DEFAULT)) if self.settings else self.MENU_DEFAULT
        return cid

    def update(self, dt: float, mouse_pos: tuple[int, int]) -> None:
        self.override_timer = max(0.0, self.override_timer - dt)
        if self.override_timer <= 0.0:
            self.override_id = None
        # След курсора отключён для всех настроек, включая старые сохранения.
        self.trail.clear()

    def draw(self, surf: pygame.Surface) -> None:
        if self.assets is None:
            return
        if self.settings is not None and not self.settings.get("custom_cursor", True):
            pygame.mouse.set_visible(True)
            return
        pygame.mouse.set_visible(False)
        scale_mul = float(self.settings.get("cursor_scale", 1.0)) if self.settings else 1.0
        # Базовый размер курсора — РОВНО ×2 к тайлу 16x16, то есть 32x32 px!
        base_px = max(16, int(round(32.0 * scale_mul)))
        cid = self.current_cursor_id()
        # Прицел и «запрещено» центрируем по острию/центру, стрелку привязываем остриём в левом верхнем углу!
        mx, my = self.last_mouse if hasattr(self, "last_mouse") else (0, 0)
        img = self.assets.cursor_surface(cid, base_px)
        rect = img.get_rect()
        if cid == self.BATTLE_DEFAULT or cid == self.FORBIDDEN:
            rect.center = (int(self.last_mouse[0]), int(self.last_mouse[1]))
        else:
            rect.topleft = (int(self.last_mouse[0]), int(self.last_mouse[1]))
        # Мягкая тень под курсором, чтобы стрелка/прицел читался на любом фоне
        sh = pygame.Surface(img.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 55), (2, 3, max(4, base_px - 6), max(4, base_px - 6)), border_radius=6)
        if cid == self.BATTLE_DEFAULT or cid == self.FORBIDDEN:
            # Прицел не получает прямоугольную тень — он уже с чёрной обводкой в паке
            pass
        else:
            surf.blit(sh, (rect.x + 1, rect.y + 2))
        surf.blit(img, rect)
