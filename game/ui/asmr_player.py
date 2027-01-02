# -*- coding: utf-8 -*-
"""Оверлей «Mommy ASMR плеер» (настройки → вкладка dimasbotyara).

Модалка поверх настроек: название файла сверху, полоска проигрывания с
перемоткой мышкой, быстрые кнопки −10/+10 сек, громкость, повтор, prev/next
и прокручиваемый плейлист. Движок — `game.audio.asmr_player.AsmrPlayer`:
пока играет mommy, музыка главного меню заглушается и возвращается после.
"""
from __future__ import annotations

from collections import OrderedDict

import pygame

from game.audio.asmr_player import (
    GUNSLOP_STAT_KEY,
    GUNSLOP_TARGET_SECONDS,
    MIN_AUDIBLE_VOLUME,
    AsmrPlayer,
    track_display_name,
    track_duration,
)
from game.core.utils import draw_round_panel, draw_text, format_clock
from game.scenes.codex_stats import SmoothScrollbar
from game.ui.modal_anim import draw_animated_panel
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons, load_rpg_icon

# Акцент плеера — «mommy pink» поверх текущей темы интерфейса:
ASMR_ACCENT = (255, 120, 180)

PANEL_RECT = pygame.Rect(150, 54, 980, 612)
ROW_PITCH, ROW_H = 46, 42

# Имена файлов полны эмодзи и иероглифов, которых нет в пиксельных шрифтах игры —
# показываем только глифы, которые шрифт реально умеет рисовать (кэш на шрифт+текст).
_FONT_SAFE_CACHE: OrderedDict[tuple[str, str], str] = OrderedDict()


def _glyph_bytes(surf: pygame.Surface) -> bytes:
    try:
        return pygame.image.tobytes(surf, "RGBA")
    except (AttributeError, pygame.error):
        return pygame.image.tostring(surf, "RGBA")


def font_safe_text(fm, text: str) -> str:
    """Текст без глифов, которых нет в шрифте (эмодзи, иероглифы, «♡» и т.п.).

    Пиксельные шрифты игры рисуют для недостающих символов одинаковый «notdef»-
    прямоугольник, причём `metrics` считает его настоящим глифом. Поэтому
    сравниваем именно картинку глифа с картинкой заведомо отсутствующего
    символа (U+0378 не назначен в Unicode) — так кириллица и цифры не страдают.
    """
    fid = fm.settings.get("font_id", "pixeloid") if getattr(fm, "settings", None) is not None else "pixeloid"
    key = (fid, text)
    cached = _FONT_SAFE_CACHE.get(key)
    if cached is not None:
        _FONT_SAFE_CACHE.move_to_end(key)
        return cached
    font = fm.current(14)
    nd = font.render("\u0378", False, (255, 255, 255))
    nd_size, nd_bytes = nd.get_size(), _glyph_bytes(nd)
    out: list[str] = []
    for ch in text:
        if ch.isspace():
            out.append(" ")
            continue
        try:
            metrics = font.metrics(ch)
        except (pygame.error, TypeError):
            metrics = None
        if not metrics or metrics[0] is None:
            continue
        glyph = font.render(ch, False, (255, 255, 255))
        if glyph.get_size() == nd_size and _glyph_bytes(glyph) == nd_bytes:
            continue   # это notdef-квадратик, а не настоящий символ
        out.append(ch)
    cleaned = " ".join("".join(out).split()) or "···"
    if len(_FONT_SAFE_CACHE) >= 1024:
        _FONT_SAFE_CACHE.popitem(last=False)
    _FONT_SAFE_CACHE[key] = cleaned
    return cleaned


class _WheelGate:
    """Колёсико действует только над плейлистом; остальной ввод проходит как есть."""

    def __init__(self, inp, wheel: int) -> None:
        self._inp = inp
        self.wheel_y = wheel

    def __getattr__(self, name):
        return getattr(self._inp, name)


class AsmrPlayerOverlay:
    def __init__(self, app) -> None:
        self.app = app
        self.closed = False
        self.open_t = 0.0
        self.open_duration = 0.28
        self.player = AsmrPlayer(app)
        self.panel_rect = pygame.Rect(PANEL_RECT)
        px, py = self.panel_rect.x, self.panel_rect.y

        # «Сейчас играет»: имя файла, время и полоска проигрывания:
        self.np_rect = pygame.Rect(px + 24, py + 64, self.panel_rect.w - 48, 96)
        self.progress_rail = pygame.Rect(self.np_rect.x + 14, self.np_rect.y + 62, self.np_rect.w - 28, 14)
        self._drag_seek = False
        self._seek_preview: float | None = None

        # Транспорт: prev / −10 / play / +10 / next / повтор + громкость:
        ty = py + 176
        self.prev_btn = Button((px + 24, ty, 56, 44), "", self.player.prev,
                               style="dark", font_size=14, button_id="asmr_prev", icon="arrow_blue_first")
        self.back10_btn = Button((px + 88, ty, 112, 44), "−10 сек", lambda: self.player.seek_by(-10.0),
                                 style="dark", font_size=14, button_id="asmr_back10", icon="arrow_rotate_anticlockwise")
        self.play_btn = Button((px + 208, ty, 150, 44), "Играть", self.player.toggle,
                               style="primary", font_size=16, button_id="asmr_play", icon="play")
        self.fwd10_btn = Button((px + 366, ty, 112, 44), "+10 сек", lambda: self.player.seek_by(+10.0),
                                style="dark", font_size=14, button_id="asmr_fwd10", icon="arrow_rotate_clockwise")
        self.next_btn = Button((px + 486, ty, 56, 44), "", self.player.next,
                               style="dark", font_size=14, button_id="asmr_next", icon="arrow_blue_last")
        self.repeat_btn = Button((px + 550, ty, 148, 44), "Повтор: ВЫКЛ", self._toggle_repeat,
                                 style="dark", font_size=13, button_id="asmr_repeat", icon="arrow_refresh")
        self.vol_minus_btn = Button((px + 712, ty + 4, 36, 36), "−", lambda: self._nudge_volume(-0.1),
                                    style="dark", font_size=20, button_id="asmr_vol_minus")
        self.vol_plus_btn = Button((px + 912, ty + 4, 36, 36), "+", lambda: self._nudge_volume(+0.1),
                                   style="dark", font_size=20, button_id="asmr_vol_plus")
        self.vol_rail = pygame.Rect(px + 756, ty + 16, 148, 12)
        self.vol_label_pos = (self.vol_rail.centerx, ty + 1)
        self._drag_vol = False

        self.close_btn = Button((self.panel_rect.right - 158, py + 14, 138, 36), "Назад · Esc", self.close,
                                style="dark", font_size=14, button_id="asmr_close", icon="arrow_left")
        self.buttons = [
            self.prev_btn, self.back10_btn, self.play_btn, self.fwd10_btn,
            self.next_btn, self.repeat_btn, self.vol_minus_btn, self.vol_plus_btn, self.close_btn,
        ]

        # Плейлист со своей прокруткой:
        self.list_view = pygame.Rect(px + 24, py + 252, self.panel_rect.w - 68, 296)
        self.list_track = pygame.Rect(self.panel_rect.right - 38, py + 256, 8, 288)
        self.scrollbar = SmoothScrollbar(self.list_view, self.list_track, wheel_step=92.0, key_step=92.0)
        self.scrollbar.set_content_height(len(self.player.tracks) * ROW_PITCH + 6)
        self._durations: dict[str, float] = {}

    # ------------------------------------------------------------------
    def _toggle_repeat(self) -> None:
        self.player.repeat = not self.player.repeat

    def _nudge_volume(self, delta: float) -> None:
        self.player.set_volume(self.player.volume + delta)

    def _row_duration(self, path) -> float:
        key = str(path)
        if key not in self._durations:
            self._durations[key] = track_duration(path)
        return self._durations[key]

    def _pos_from_x(self, x: float) -> float:
        rail = self.progress_rail
        frac = max(0.0, min(1.0, (float(x) - rail.x) / max(1, rail.w)))
        return frac * max(0.0, self.player.duration)

    def _apply_vol_x(self, x: float) -> None:
        rail = self.vol_rail
        frac = max(0.0, min(1.0, (float(x) - rail.x) / max(1, rail.w)))
        self.player.set_volume(frac, save=False)

    def close(self) -> None:
        """Закрыть плеер: остановить mommy, досчитать ачивку и вернуть музыку меню."""
        if not self.closed:
            self.player.stop()
            self.closed = True

    # ------------------------------------------------------------------
    def update(self, inp, dt: float = 1.0 / 60.0) -> None:
        dt = max(0.0, float(dt))
        self.open_t = min(self.open_duration + 1.0, self.open_t + dt)
        # Время прослушивания идёт всегда, пока плеер открыт (даже если тянем ползунок):
        self.player.update(dt)
        if inp.esc_pressed():
            self.close()
            return

        # Горячие клавиши: Пробел — пауза, стрелки — ±10 секунд:
        if inp.space_pressed():
            self.player.toggle()
        if inp.scancode_pressed(pygame.KSCAN_LEFT):
            self.player.seek_by(-10.0)
        if inp.scancode_pressed(pygame.KSCAN_RIGHT):
            self.player.seek_by(+10.0)

        mp = inp.mouse_pos
        # Перетаскивание полоски проигрывания: во время drag — превью, на отпускании — seek:
        if self._drag_seek:
            if inp.mouse_down(1):
                self._seek_preview = self._pos_from_x(mp[0])
            else:
                self._drag_seek = False
                if self._seek_preview is not None:
                    self.player.seek_to(self._seek_preview)
                self._seek_preview = None
            return
        if self._drag_vol:
            if inp.mouse_down(1):
                self._apply_vol_x(mp[0])
            else:
                self._drag_vol = False
                self.app.settings.save()
            return
        if inp.mouse_pressed(1):
            if self.player.playing and self.progress_rail.inflate(10, 16).collidepoint(mp):
                self._drag_seek = True
                self._seek_preview = self._pos_from_x(mp[0])
                self.app.sounds.play_synth("ui_hover", volume=0.45, cooldown=0.05)
                return
            if self.vol_rail.inflate(10, 16).collidepoint(mp):
                self._drag_vol = True
                self._apply_vol_x(mp[0])
                self.app.sounds.play_synth("ui_hover", volume=0.45, cooldown=0.05)
                return

        if handle_buttons(self.buttons, self.app):
            return

        # Клик по строке плейлиста — сразу играть этот трек:
        if inp.mouse_pressed(1) and self.list_view.collidepoint(mp):
            idx = int((mp[1] - self.list_view.y + self.scrollbar.scroll_y) // ROW_PITCH)
            if 0 <= idx < len(self.player.tracks):
                self.player.play(idx)
                return

        wheel = int(getattr(inp, "wheel_y", 0)) if self.list_view.collidepoint(mp) else 0
        self.scrollbar.update(dt, _WheelGate(inp, wheel))

    # ------------------------------------------------------------------
    def _draw_body(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        p = self.player
        pr = self.panel_rect
        px, py = pr.x, pr.y
        mx, my = self.app.input.mouse_pos

        draw_round_panel(surf, pr, fill=th["panel"], border=ASMR_ACCENT, radius=18, width=3, shadow=True)
        draw_text(surf, fm.current(22, bold=True), "Mommy ASMR плеер", (px + 24, py + 12), th["text"])
        draw_text(surf, fm.current(12), "пока играет mommy — музыка главного меню заглушена",
                  (px + 24, py + 40), th["muted"])

        # --- Сейчас играет: имя файла, время, полоска проигрывания ---
        np = self.np_rect
        draw_round_panel(surf, np, fill=th["bg"], border=th["border"], radius=12, width=1, shadow=False)
        if p.playing:
            name = font_safe_text(fm, p.current_name)
            draw_text(surf, fit_font(fm, name, 16, np.w - 28, bold=True), name, (np.x + 14, np.y + 10), th["text"])
        else:
            draw_text(surf, fm.current(15, bold=True), "Ничего не играет — выбери трек в плейлисте ниже",
                      (np.x + 14, np.y + 10), th["muted"])
        pos = self._seek_preview if (self._drag_seek and self._seek_preview is not None) else p.position
        dur = p.duration
        draw_text(surf, fm.current(13, bold=True), format_clock(pos), (np.x + 14, np.y + 44), ASMR_ACCENT, anchor="midleft")
        draw_text(surf, fm.current(13, bold=True), format_clock(dur) if dur > 0 else "--:--",
                  (np.right - 14, np.y + 44), th["muted"], anchor="midright")
        if p.paused:
            draw_text(surf, fm.current(12, bold=True), "ПАУЗА", (np.centerx, np.y + 44), th["accent2"], anchor="center")
        rail = self.progress_rail
        pygame.draw.rect(surf, th["panel"], rail, border_radius=7)
        pygame.draw.rect(surf, th["border"], rail, width=1, border_radius=7)
        frac = max(0.0, min(1.0, pos / dur)) if dur > 0 else 0.0
        fw = int(round(rail.w * frac))
        if fw > 2:
            pygame.draw.rect(surf, ASMR_ACCENT, (rail.x, rail.y, fw, rail.h), border_radius=7)
        knob_x = rail.x + fw
        knob_c = (255, 255, 255) if (self._drag_seek or rail.inflate(10, 16).collidepoint((mx, my))) else th["text"]
        pygame.draw.circle(surf, knob_c, (knob_x, rail.centery), 9)
        pygame.draw.circle(surf, ASMR_ACCENT, (knob_x, rail.centery), 9, 2)

        # --- Транспорт и громкость ---
        self.play_btn.text = "Пауза" if (p.playing and not p.paused) else "Играть"
        self.play_btn.icon = "pause" if (p.playing and not p.paused) else "play"
        self.repeat_btn.text = "Повтор: ВКЛ" if p.repeat else "Повтор: ВЫКЛ"
        self.repeat_btn.style = "accent" if p.repeat else "dark"
        draw_buttons(surf, self.buttons, self.app)

        vr = self.vol_rail
        vol = p.volume
        pygame.draw.rect(surf, th["bg"], vr, border_radius=6)
        pygame.draw.rect(surf, th["border"], vr, width=1, border_radius=6)
        vfw = int(round(vr.w * vol))
        if vfw > 2:
            pygame.draw.rect(surf, th["accent2"], (vr.x, vr.y, vfw, vr.h), border_radius=6)
        vkx = vr.x + vfw
        vknob = (255, 255, 255) if (self._drag_vol or vr.inflate(10, 16).collidepoint((mx, my))) else th["text"]
        pygame.draw.circle(surf, vknob, (vkx, vr.centery), 8)
        pygame.draw.circle(surf, th["accent2"], (vkx, vr.centery), 8, 2)
        eff = p.effective_volume()
        vol_col = (255, 170, 90) if eff < MIN_AUDIBLE_VOLUME else th["text"]
        draw_text(surf, fm.current(11, bold=True), f"Громкость {int(round(vol * 100))}%",
                  self.vol_label_pos, vol_col, anchor="midtop")

        # --- Плейлист ---
        n = len(p.tracks)
        draw_text(surf, fm.current(13, bold=True), f"ПЛЕЙЛИСТ · {n} треков", (px + 24, py + 230), th["accent2"])
        lv = self.list_view
        scroll = int(round(self.scrollbar.scroll_y))
        clip = surf.get_clip()
        surf.set_clip(lv)
        first = max(0, scroll // ROW_PITCH)
        last = min(n, (scroll + lv.h) // ROW_PITCH + 2)
        for i in range(first, last):
            path = p.tracks[i]
            r = pygame.Rect(lv.x, lv.y + i * ROW_PITCH - scroll, lv.w, ROW_H)
            current = i == p.index and p.playing
            hov = r.collidepoint((mx, my))
            fill = th["panel_hover"] if (current or hov) else th["bg"]
            border = ASMR_ACCENT if current else (th["accent2"] if hov else th["border"])
            draw_round_panel(surf, r, fill=fill, border=border, radius=9, width=2 if current else 1, shadow=False)
            if current:
                ic = load_rpg_icon("play", 16)
                if ic is not None:
                    surf.blit(ic, ic.get_rect(center=(r.x + 20, r.centery)))
            else:
                draw_text(surf, fm.current(12, bold=True), f"{i + 1:02d}", (r.x + 20, r.centery), th["muted"], anchor="center")
            name = font_safe_text(fm, track_display_name(path))
            name_col = th["text"] if current else (th["text"] if hov else th["muted"])
            draw_text(surf, fit_font(fm, name, 14, lv.w - 130, bold=current), name, (r.x + 40, r.centery), name_col, anchor="midleft")
            d = self._row_duration(path)
            draw_text(surf, fm.current(12, bold=True), format_clock(d) if d > 0 else "--:--",
                      (r.right - 12, r.centery), ASMR_ACCENT if current else th["muted"], anchor="midright")
        surf.set_clip(clip)
        self.scrollbar.draw(surf, th, (mx, my))
        if n == 0:
            draw_text(surf, fm.current(14), "Файлы не найдены: assets/гунбейт/mommy-asmr",
                      (lv.x + 8, lv.y + 8), th["muted"])

        # --- Прогресс ачивки «Гунслоп» и подсказки ---
        stat = float(self.app.profile.stat(GUNSLOP_STAT_KEY))
        if self.app.profile.is_unlocked("gunslop"):
            gun_line = "Ачивка «Гунслоп» уже открыта — слушай в удовольствие!"
            gun_col = th["accent2"]
        else:
            gun_line = (f"Гунслоп: {format_clock(min(stat, GUNSLOP_TARGET_SECONDS))} / 10:00"
                        " — время идёт за все сессии при громкости не ниже 1%")
            gun_col = (255, 170, 90) if eff < MIN_AUDIBLE_VOLUME else th["text"]
        draw_text(surf, fit_font(fm, gun_line, 13, pr.w - 48, bold=True), gun_line, (px + 24, py + 560), gun_col)
        draw_text(surf, fm.current(12), "Пробел — пауза · стрелки влево/вправо — ±10 сек · колёсико — список · Esc — закрыть",
                  (px + 24, py + 582), th["muted"])

    def draw(self, surf: pygame.Surface) -> None:
        draw_animated_panel(
            surf, self.panel_rect, self.open_t, self.open_duration, self._draw_body,
            veil_alpha=190, veil_color=(12, 4, 14), start_scale=0.9, slide_y=18.0, cache_key=self,
        )
