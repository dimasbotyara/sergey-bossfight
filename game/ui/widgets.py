# -*- coding: utf-8 -*-
"""UI-виджеты: кнопки с подгонкой текста, темы, тосты достижений и свой курсор пака ×2."""
from __future__ import annotations

from collections import OrderedDict
from typing import Callable

import pygame

from game.core.config import UI_THEMES, asset
from game.core.utils import draw_round_panel, draw_text, draw_text_lines


def current_theme(settings) -> dict:
    tid = settings.get("ui_theme", "bar") if settings is not None else "bar"
    return UI_THEMES.get(tid, UI_THEMES["bar"])


_FIT_FONT_CACHE: OrderedDict[tuple, int] = OrderedDict()
_RPG_ICON_CACHE: dict[tuple[str, int, str], pygame.Surface | None] = {}


def load_rpg_icon(name: str, size: int = 24, folder: str = "32x32") -> pygame.Surface | None:
    """Загружает и кэширует пиксельную иконку из `assets/rpgiab_icon_pack_v1.3`."""
    sz = max(8, int(size))
    key = (name, sz, folder)
    if key in _RPG_ICON_CACHE:
        return _RPG_ICON_CACHE[key]
    path = asset("rpgiab_icon_pack_v1.3", folder, f"{name}.png")
    if not path.exists() and folder != "16x16":
        path = asset("rpgiab_icon_pack_v1.3", "16x16", f"{name}.png")
    if not path.exists():
        _RPG_ICON_CACHE[key] = None
        return None
    try:
        raw = pygame.image.load(str(path)).convert_alpha()
        surf = raw if raw.get_size() == (sz, sz) else pygame.transform.scale(raw, (sz, sz))
    except pygame.error:
        surf = None
    _RPG_ICON_CACHE[key] = surf
    return surf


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
        icon: str | None = None,
        enabled: bool = True,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.text = text
        self.callback = callback
        self.style = style
        self.font_size = font_size
        self.tooltip = tooltip
        self.id = button_id or text
        self.icon = icon
        self.enabled = bool(enabled)

    def contains(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(int(pos[0]), int(pos[1]))

    def handle(self, input_state, sounds=None) -> bool:
        if not self.enabled:
            return False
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
        draw_round_panel(surf, self.rect, fill, border=border, radius=10, width=2, shadow=self.enabled)
        text_col = (22, 24, 38) if self.style in ("primary", "accent") else th["text"]
        if not self.enabled:
            text_col = th["muted"]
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
            # Сюжетные паузы — те же иконки, что и в основной игре:
            "pause_restart_story": "arrow_refresh", "pause_story_exit": "arrow_left",
            "day1_pause_resume": "arrow_play", "day1_pause_restart": "arrow_refresh",
            "day1_pause_settings": "settings_gear", "day1_pause_menu": "arrow_left",
            "day2_pause_resume": "arrow_play", "day2_pause_restart": "arrow_refresh",
            "day2_pause_settings": "settings_gear", "day2_pause_menu": "arrow_left",
            "day3_pause_resume": "arrow_play", "day3_pause_restart": "arrow_refresh",
            "day3_pause_settings": "settings_gear", "day3_pause_menu": "arrow_left",
            "forest_pause_resume": "arrow_play", "forest_pause_restart": "arrow_refresh",
            "forest_pause_settings": "settings_gear", "forest_pause_menu": "arrow_left",
            "death_retry": "arrow_rotate_clockwise", "death_menu": "arrow_left",
            "win_endings": "flag_blue", "win_replay": "arrow_refresh", "win_menu": "arrow_left",
        }
        icon_name = self.icon or icon_map.get(self.id)
        if not hasattr(Button, "_icons"):
            Button._icons = {}
        icon_px = min(28, max(12, self.rect.h - 10), max(12, self.rect.w // 5)) if icon_name else 0
        # Для иконки без подписи (например, кнопки закрытия) не оставляем её
        # прижатой к левому краю: центрируем и используем доступное место.
        icon_only = bool(icon_name and not self.text)
        if icon_only:
            icon_px = min(28, max(12, self.rect.h - 10), max(12, self.rect.w - 12))
        icon = load_rpg_icon(icon_name, icon_px, folder="32x32") if icon_name else None
        if icon_name:
            Button._icons[icon_name] = icon
        if icon is None:
            icon_px = 0
            icon_only = False
        gap = icon_px + 12 if icon_px and not icon_only else 0
        if icon is not None:
            icon_rect = icon.get_rect(center=self.rect.center) if icon_only else icon.get_rect(midleft=(self.rect.x + 10, self.rect.centery))
            surf.blit(icon, icon_rect)
        if not icon_only:
            f = fit_font(app.fonts, self.text, self.font_size, max(1, self.rect.w - gap - 20), bold=self.style in ("primary", "accent"))
            draw_text(surf, f, self.text, (self.rect.centerx + gap // 2, self.rect.centery), text_col, anchor="center")


def draw_buttons(surf: pygame.Surface, buttons: list[Button], app) -> None:
    mx, my = app.input.mouse_pos
    for b in buttons:
        b.draw(surf, app, hovered=b.enabled and b.contains((mx, my)))


def handle_buttons(buttons: list[Button], app) -> bool:
    for b in buttons:
        if b.handle(app.input, app.sounds):
            return True
    return False


# ---------------------------------------------------------------------------
# Выпадающий список (Dropdown) с иконками из пака, прокруткой и тенью
# ---------------------------------------------------------------------------
class Dropdown:
    """Компактный выпадающий список с выбором, галочкой активного пункта и прокруткой."""

    def __init__(
        self,
        rect: tuple[int, int, int, int] | pygame.Rect,
        options: list[tuple[object, str]],
        value: object,
        on_change: Callable[[object], None] | None = None,
        *,
        font_size: int = 15,
        dropdown_id: str = "",
        icon: str | None = None,
        max_visible: int = 6,
        row_h: int = 36,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.options = list(options)
        self.value = value
        self.on_change = on_change
        self.font_size = font_size
        self.id = dropdown_id or "dropdown"
        self.icon = icon
        self.max_visible = max(2, int(max_visible))
        self.row_h = max(28, int(row_h))
        self.is_open = False
        self.scroll = 0

    def selected_label(self) -> str:
        for val, lbl in self.options:
            if val == self.value:
                return lbl
        return self.options[0][1] if self.options else "—"

    def set_value(self, value: object) -> None:
        self.value = value

    def select_index(self, idx: int, *, notify: bool = True) -> None:
        if not (0 <= idx < len(self.options)):
            return
        val, _lbl = self.options[idx]
        self.value = val
        self.is_open = False
        if notify and self.on_change is not None:
            self.on_change(val)

    def open(self) -> None:
        self.is_open = True
        # Прокручиваем так, чтобы выбранный пункт сразу был виден:
        cur_i = next((i for i, (v, _l) in enumerate(self.options) if v == self.value), 0)
        max_scroll = max(0, len(self.options) - self.max_visible)
        self.scroll = max(0, min(max_scroll, cur_i - self.max_visible // 2))

    def close(self) -> None:
        self.is_open = False

    def _popup_rect(self, screen_h: int = 720) -> pygame.Rect:
        vis = min(len(self.options), self.max_visible)
        ph = vis * self.row_h + 10
        py = self.rect.bottom + 5
        if py + ph > screen_h - 14 and self.rect.top - 5 - ph >= 14:
            py = self.rect.top - 5 - ph
        return pygame.Rect(self.rect.x, py, self.rect.w, ph)

    def _visible_range(self) -> tuple[int, int]:
        vis = min(len(self.options), self.max_visible)
        max_scroll = max(0, len(self.options) - vis)
        self.scroll = max(0, min(max_scroll, self.scroll))
        return self.scroll, self.scroll + vis

    def contains(self, pos: tuple[int, int]) -> bool:
        if self.rect.collidepoint(pos):
            return True
        if self.is_open and self._popup_rect().collidepoint(pos):
            return True
        return False

    def handle(self, inp, sounds=None, screen_h: int = 720) -> bool:
        """Возвращает True, если событие было поглощено этим списком (клик/скролл/Esc)."""
        mx, my = inp.mouse_pos
        if self.is_open:
            pr = self._popup_rect(screen_h)
            if inp.esc_pressed():
                self.close()
                if sounds is not None:
                    sounds.play_synth("ui_tab", volume=0.6, cooldown=0.03, category="ui")
                return True
            wheel = getattr(inp, "wheel_y", 0)
            if wheel and pr.collidepoint(mx, my):
                max_scroll = max(0, len(self.options) - self.max_visible)
                self.scroll = max(0, min(max_scroll, self.scroll - int(wheel)))
                return True
            if inp.mouse_pressed(1):
                if self.rect.collidepoint(mx, my):
                    self.close()
                    if sounds is not None:
                        sounds.play_synth("ui_click", volume=0.75, cooldown=0.03, category="ui")
                    return True
                if pr.collidepoint(mx, my):
                    start, end = self._visible_range()
                    idx = start + int((my - (pr.y + 5)) // self.row_h)
                    if start <= idx < end:
                        if sounds is not None:
                            sounds.play_synth("ui_toggle", volume=0.85, cooldown=0.03, category="ui")
                        self.select_index(idx, notify=True)
                    return True
                # Клик мимо списка — аккуратно закрываем:
                self.close()
                return True
            return False

        if inp.mouse_pressed(1) and self.rect.collidepoint(mx, my):
            self.open()
            if sounds is not None:
                sounds.play_synth("ui_click", volume=0.8, cooldown=0.03, category="ui")
            return True
        return False

    def draw(self, surf: pygame.Surface, app, mouse_pos: tuple[int, int] | None = None) -> None:
        """Рисует закрытое/активное поле выпадающего списка (сама панель — через draw_popup).

        `mouse_pos` — позиция мыши в координатах поверхности `surf`; нужна, когда
        поле рисуется в буфер прокручиваемой вкладки (координаты буфера отличаются
        от экранных на величину прокрутки).
        """
        th = current_theme(app.settings)
        pos = app.input.mouse_pos if mouse_pos is None else mouse_pos
        hov = self.rect.collidepoint(pos) or self.is_open
        fill = th["panel_hover"] if hov else th["bg"]
        border = th["accent"] if self.is_open else (th["accent2"] if hov else th["border"])
        draw_round_panel(surf, self.rect, fill=fill, border=border, radius=10, width=2, shadow=True)

        left_pad = 12
        if self.icon:
            ic = load_rpg_icon(self.icon, min(22, self.rect.h - 12))
            if ic is not None:
                surf.blit(ic, ic.get_rect(midleft=(self.rect.x + 10, self.rect.centery)))
                left_pad = 38

        lbl = self.selected_label()
        max_w = max(20, self.rect.w - left_pad - 36)
        f = fit_font(app.fonts, lbl, self.font_size, max_w, bold=True)
        draw_text(surf, f, lbl, (self.rect.x + left_pad, self.rect.centery), th["text"], anchor="midleft")

        # Аккуратная векторная стрелка-шеврон справа (переворачивается при открытии):
        cx, cy = self.rect.right - 20, self.rect.centery
        if self.is_open:
            pts = [(cx - 6, cy + 3), (cx, cy - 4), (cx + 6, cy + 3)]
        else:
            pts = [(cx - 6, cy - 3), (cx, cy + 4), (cx + 6, cy - 3)]
        pygame.draw.lines(surf, th["accent"] if self.is_open else th["accent2"], False, pts, 3)

    def draw_popup(self, surf: pygame.Surface, app) -> None:
        if not self.is_open:
            return
        th = current_theme(app.settings)
        pr = self._popup_rect(surf.get_height())
        # Мягкая тень под выпадающим меню:
        sh = pygame.Surface((pr.w + 10, pr.h + 10), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 140), (4, 6, pr.w, pr.h), border_radius=12)
        surf.blit(sh, (pr.x - 4, pr.y - 2))
        draw_round_panel(surf, pr, fill=th["panel"], border=th["accent"], radius=11, width=2, shadow=False)

        mx, my = app.input.mouse_pos
        start, end = self._visible_range()
        has_scroll = len(self.options) > self.max_visible
        check_ic = load_rpg_icon("checkmark", 16)
        row_w = pr.w - (18 if has_scroll else 10)
        for slot, idx in enumerate(range(start, end)):
            val, lbl = self.options[idx]
            rr = pygame.Rect(pr.x + 5, pr.y + 5 + slot * self.row_h, row_w, self.row_h - 2)
            active = val == self.value
            hov = rr.collidepoint(mx, my)
            if hov:
                pygame.draw.rect(surf, th["panel_hover"], rr, border_radius=7)
            elif active:
                pygame.draw.rect(surf, (*th["accent"][:3], 42) if surf.get_flags() & pygame.SRCALPHA else tuple(int(th["panel"][i] * 0.72 + th["accent"][i] * 0.28) for i in range(3)), rr, border_radius=7)
            if active and check_ic is not None:
                surf.blit(check_ic, check_ic.get_rect(midleft=(rr.x + 8, rr.centery)))
                tx = rr.x + 30
            else:
                tx = rr.x + 12
            f = fit_font(app.fonts, lbl, max(12, self.font_size - 1), max(20, rr.right - tx - 10), bold=active)
            col = th["accent2"] if active else th["text"]
            draw_text(surf, f, lbl, (tx, rr.centery), col, anchor="midleft")

        if has_scroll:
            track = pygame.Rect(pr.right - 9, pr.y + 8, 4, pr.h - 16)
            pygame.draw.rect(surf, th["bg"], track, border_radius=2)
            vis = end - start
            thumb_h = max(18, int(track.h * vis / len(self.options)))
            max_scroll = max(1, len(self.options) - vis)
            thumb_y = track.y + int((track.h - thumb_h) * (self.scroll / max_scroll))
            pygame.draw.rect(surf, th["accent"], (track.x, thumb_y, track.w, thumb_h), border_radius=2)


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
            # В бою по умолчанию перекрестие из настроек, если игрок не выбрал свой в Музее курсоров
            if self.chosen_battle_cursor is not None:
                return int(self.chosen_battle_cursor)
            cid = int(self.settings.get("cursor_crosshair_id", self.BATTLE_DEFAULT)) if self.settings else self.BATTLE_DEFAULT
            return cid
        # Меню, настройки, диалоги, музеи: кнопки показывают системную стрелку (или выбор игрока)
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

    def draw(self, surf: pygame.Surface, *, scale: float = 1.0, offset: tuple[int, int] = (0, 0)) -> None:
        if self.assets is None:
            return
        if self.settings is not None and not self.settings.get("custom_cursor", True):
            pygame.mouse.set_visible(True)
            return
        pygame.mouse.set_visible(False)
        scale_mul = float(self.settings.get("cursor_scale", 1.0)) if self.settings else 1.0
        # Базовый размер курсора — РОВНО ×2 к тайлу 16x16, то есть 32x32 px (масштабируется на Hi-DPI)!
        base_px = max(16, int(round(32.0 * scale_mul * scale)))
        cid = self.current_cursor_id()
        # Прицел и «запрещено» центрируем по острию/центру, стрелку привязываем остриём в левом верхнем углу!
        mx, my = self.last_mouse if hasattr(self, "last_mouse") else (0, 0)
        sx = int(round(offset[0] + mx * scale))
        sy = int(round(offset[1] + my * scale))
        img = self.assets.cursor_surface(cid, base_px)
        rect = img.get_rect()
        if cid == self.BATTLE_DEFAULT or cid == self.FORBIDDEN:
            rect.center = (sx, sy)
        else:
            rect.topleft = (sx, sy)
        # Мягкая тень под курсором, чтобы стрелка/прицел читался на любом фоне
        sh = pygame.Surface(img.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 55), (2, 3, max(4, base_px - 6), max(4, base_px - 6)), border_radius=6)
        if cid == self.BATTLE_DEFAULT or cid == self.FORBIDDEN:
            # Прицел не получает прямоугольную тень — он уже с чёрной обводкой в паке
            pass
        else:
            surf.blit(sh, (rect.x + max(1, int(round(scale))), rect.y + max(1, int(round(2 * scale)))))
        surf.blit(img, rect)
