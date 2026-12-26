# -*- coding: utf-8 -*-
"""Кодекс атак Сергея, Достижения и Статистика игрока с плавным скроллом."""
from __future__ import annotations

import pygame

from game.core.config import DIFFICULTY_LABELS, MODE_ANYA, MODE_FAMSUL, MODE_LABELS
from game.core.native_text import active_overlay_for
from game.core.utils import (
    apply_alpha_cached,
    draw_bar,
    draw_round_panel,
    draw_text,
    draw_text_lines,
    format_clock,
    get_smooth_scaled,
)
from game.data.achievements import ACHIEVEMENT_DEFS, STAT_ACHIEVEMENTS
from game.data.codex_data import CODEX_LIST
from game.scenes.common import BaseScene, draw_bg
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons


def _dark_silhouette(im: pygame.Surface, color=(72, 78, 108)) -> pygame.Surface:
    out = im.copy().convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() is not None else im.copy()
    out.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return out


class SmoothScrollbar:
    """Плавный вертикальный скролл: колёсико мыши, перетаскивание ЛКМ ползунка и клавиши."""

    def __init__(
        self,
        view_rect: pygame.Rect,
        track_rect: pygame.Rect,
        *,
        wheel_step: float = 110.0,
        key_step: float = 96.0,
    ) -> None:
        self.view_rect = pygame.Rect(view_rect)
        self.track_rect = pygame.Rect(track_rect)
        self.wheel_step = float(wheel_step)
        self.key_step = float(key_step)
        self.content_h: float = float(view_rect.h)
        self.scroll_y: float = 0.0
        self.target_y: float = 0.0
        self.dragging: bool = False
        self.drag_offset: float = 0.0

    @property
    def max_scroll(self) -> float:
        return max(0.0, self.content_h - float(self.view_rect.h))

    def set_content_height(self, height: float) -> None:
        self.content_h = max(float(self.view_rect.h), float(height))
        mx = self.max_scroll
        if self.target_y > mx:
            self.target_y = mx
        if self.scroll_y > mx:
            self.scroll_y = mx

    def reset(self) -> None:
        self.scroll_y = 0.0
        self.target_y = 0.0
        self.dragging = False
        self.drag_offset = 0.0

    def thumb_rect(self) -> pygame.Rect:
        tr = self.track_rect
        mx = self.max_scroll
        if mx <= 0.5:
            return pygame.Rect(tr.x, tr.y, tr.w, tr.h)
        ratio = float(self.view_rect.h) / max(1.0, self.content_h)
        th = max(44, min(tr.h, int(round(tr.h * ratio))))
        travel = max(1, tr.h - th)
        frac = max(0.0, min(1.0, self.scroll_y / mx))
        ty = tr.y + int(round(frac * travel))
        return pygame.Rect(tr.x, ty, tr.w, th)

    def _hit_track_area(self) -> pygame.Rect:
        return self.track_rect.inflate(14, 4)

    def _mouse_held(self, inp) -> bool:
        if hasattr(inp, "mouse_down") and callable(inp.mouse_down):
            return bool(inp.mouse_down(1))
        held = getattr(inp, "held_mouse", None)
        if isinstance(held, (set, frozenset)):
            return 1 in held
        return bool(pygame.mouse.get_pressed()[0])

    def update(self, dt: float, inp) -> None:
        mx = self.max_scroll
        if mx <= 0.5:
            self.dragging = False
            self.target_y = 0.0
            self.scroll_y = 0.0
            return

        mpos = getattr(inp, "mouse_pos", (0, 0))
        mouse_x, mouse_y = int(mpos[0]), int(mpos[1])
        thumb = self.thumb_rect()
        hit_track = self._hit_track_area()

        # Колёсико мыши:
        wheel = int(getattr(inp, "wheel_y", 0))
        if wheel != 0:
            self.target_y = max(0.0, min(mx, self.target_y - wheel * self.wheel_step))

        # Клавиатура:
        if inp.scancode_pressed(pygame.KSCAN_DOWN):
            self.target_y = min(mx, self.target_y + self.key_step)
        if inp.scancode_pressed(pygame.KSCAN_UP):
            self.target_y = max(0.0, self.target_y - self.key_step)
        if inp.scancode_pressed(pygame.KSCAN_PAGEDOWN):
            self.target_y = min(mx, self.target_y + self.view_rect.h * 0.85)
        if inp.scancode_pressed(pygame.KSCAN_PAGEUP):
            self.target_y = max(0.0, self.target_y - self.view_rect.h * 0.85)
        if inp.scancode_pressed(pygame.KSCAN_HOME):
            self.target_y = 0.0
        if inp.scancode_pressed(pygame.KSCAN_END):
            self.target_y = mx

        # Начало перетаскивания ползунка ЛКМ (или клик по треку):
        if inp.mouse_pressed(1) and hit_track.collidepoint(mouse_x, mouse_y):
            self.dragging = True
            if thumb.collidepoint(mouse_x, mouse_y):
                self.drag_offset = float(mouse_y - thumb.y)
            else:
                self.drag_offset = float(thumb.h) * 0.5
                self._apply_drag_y(mouse_y, thumb.h)
        elif self.dragging:
            if self._mouse_held(inp):
                self._apply_drag_y(mouse_y, thumb.h)
            else:
                self.dragging = False

        # Плавная интерполяция:
        self.target_y = max(0.0, min(mx, self.target_y))
        speed = 26.0 if self.dragging else 14.0
        k = min(1.0, max(0.0, float(dt) * speed))
        self.scroll_y += (self.target_y - self.scroll_y) * k
        if abs(self.target_y - self.scroll_y) < 0.25:
            self.scroll_y = self.target_y
        self.scroll_y = max(0.0, min(mx, self.scroll_y))

    def _apply_drag_y(self, mouse_y: int, thumb_h: int) -> None:
        tr = self.track_rect
        travel = max(1, tr.h - thumb_h)
        frac = (float(mouse_y) - self.drag_offset - float(tr.y)) / float(travel)
        frac = max(0.0, min(1.0, frac))
        self.target_y = frac * self.max_scroll
        self.scroll_y = self.target_y

    def draw(self, surf: pygame.Surface, th: dict, mouse_pos: tuple[int, int]) -> None:
        if self.max_scroll <= 0.5:
            return
        tr = self.track_rect
        thumb = self.thumb_rect()
        hovered = self._hit_track_area().collidepoint(mouse_pos)
        pygame.draw.rect(surf, (18, 20, 32), tr, border_radius=6)
        pygame.draw.rect(surf, th["border"], tr, width=1, border_radius=6)
        if self.dragging:
            col = (255, 255, 255)
            border = th["accent"]
        elif hovered:
            col = th["accent"]
            border = (255, 255, 255)
        else:
            col = th["accent2"]
            border = th["accent"]
        pygame.draw.rect(surf, col, thumb, border_radius=6)
        pygame.draw.rect(surf, border, thumb, width=1, border_radius=6)


def _occlude_outside_view(surf: pygame.Surface, view_rect: pygame.Rect) -> None:
    ov = active_overlay_for(surf)
    if ov is None:
        return
    sw, sh = surf.get_size()
    if view_rect.y > 0:
        ov.occlude_rect((0, 0, sw, view_rect.y))
    if view_rect.bottom < sh:
        ov.occlude_rect((0, view_rect.bottom, sw, sh - view_rect.bottom))


class CodexScene(BaseScene):
    name = "codex"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title=f"Кодекс атак Сергея — {len(CODEX_LIST)} приёмов", on_back=on_back)
        self.entries = list(CODEX_LIST)
        self.view_rect = pygame.Rect(14, 78, 1230, 628)
        self.scrollbar = SmoothScrollbar(
            self.view_rect,
            pygame.Rect(1252, 82, 14, 620),
            wheel_step=120.0,
            key_step=110.0,
        )
        rows = (len(self.entries) + 1) // 2
        self.scrollbar.set_content_height(10 + rows * 284 + 12)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.scrollbar.update(dt, inp)
        handle_buttons([self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        disc = set(self.app.profile.data.get("discovered_attacks", []))

        # Сначала рисуем прокручиваемую сетку с клиппингом, затем шапку поверх!
        vr = self.view_rect
        sy = self.scrollbar.scroll_y
        surf.set_clip(vr)
        try:
            for idx, e in enumerate(self.entries):
                col, row = idx % 2, idx // 2
                cx = 22 + col * 614
                cy = vr.y + 8 + row * 284 - int(round(sy))
                r = pygame.Rect(cx, cy, 602, 272)
                if r.bottom < vr.top or r.top > vr.bottom:
                    continue
                cid = e["id"]
                unlocked = cid in disc

                draw_round_panel(
                    surf, r,
                    fill=th["panel"] if unlocked else (20, 22, 36),
                    border=(120, 238, 156) if unlocked else (86, 94, 122),
                    radius=14, width=2, shadow=True,
                )
                st_surf = a.sergey.get(e["sticker"]) or a.sergey.get("areyouserious")
                pad_r = pygame.Rect(r.x + 10, r.y + 10, 128, 224)
                draw_round_panel(surf, pad_r, fill=(26, 32, 52), border=(80, 100, 140), radius=10, width=1, shadow=False)
                if st_surf is not None:
                    im = st_surf if unlocked else _dark_silhouette(st_surf)
                    sc = min(1.0, 190.0 / max(1, im.get_height()), 110.0 / max(1, im.get_width()))
                    im2 = get_smooth_scaled(im, (max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc)))) if sc < 1 else im
                    surf.blit(im2, im2.get_rect(center=(pad_r.centerx, pad_r.centery)))
                if not unlocked:
                    draw_text(surf, fm.current(32, bold=True), "?", (pad_r.centerx, pad_r.bottom - 40), (220, 230, 255), anchor="center", outline=3)

                em = a.emote_surf(e["emote"], 2) if e.get("emote") in a.emotes else a.emote_surf("wink", 2)
                surf.blit(em, (r.right - em.get_width() - 12, r.y + 12))

                tx = r.x + 150
                tw = r.w - 212
                if unlocked:
                    title = e["title"]
                    t_col = (255, 236, 158)
                else:
                    title = "Приём ещё не открыт (??)"
                    t_col = (182, 192, 220)
                draw_text(surf, fit_font(fm, title, 18, tw, bold=True), title, (tx, r.y + 12), t_col)

                mode_col = (140, 226, 255) if e["mode"] == "both" else ((255, 168, 214) if e["mode"] == "anya" else (236, 158, 255))
                mode_lbl = f"Режим: {e['mode_label']}"
                draw_text(surf, fit_font(fm, mode_lbl, 13, tw, bold=True), mode_lbl, (tx, r.y + 42), mode_col)

                hint_txt = e["hint"] if unlocked else (
                    "В кодекс пишутся только те атаки, которые Сергей реально применил в бою против вас! "
                    f"Сыграйте в режиме «{e['mode_label']}», увидьте этот приём вживую и переживите его — и страница откроется."
                )
                draw_text_lines(
                    surf, fm.current(14), hint_txt, (tx, r.y + 70), tw + 26,
                    color=th["text"] if unlocked else (176, 186, 212),
                    line_height=19, max_lines=9,
                )
                if unlocked:
                    draw_text(surf, fm.current(12, bold=True), "ОТКРЫТО ЧЕСТНО В БОЮ ✓", (tx, r.bottom - 24), (120, 240, 150))
        finally:
            surf.set_clip(None)
        _occlude_outside_view(surf, vr)

        # Шапка поверх прокручиваемой области:
        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        t_cx = "Кодекс босса Сергея"
        draw_text(surf, fit_font(fm, t_cx, 24, 390, bold=True), t_cx, (166, 22), th["text"])
        draw_text(surf, fm.current(13), "Колёсико мыши или ползунок справа · ↑ ↓", (560, 28), (180, 200, 236))
        draw_text(
            surf,
            fit_font(fm, f"Открыто в боях: {len(disc)} / {len(CODEX_LIST)}", 14, 300, bold=True),
            f"Открыто в боях: {len(disc)} / {len(CODEX_LIST)}",
            (1250, 28), (255, 222, 122), anchor="topright",
        )

        self.scrollbar.draw(surf, th, self.app.input.mouse_pos)


class AchievementsScene(BaseScene):
    name = "achievements"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title=f"Достижения — {len(ACHIEVEMENT_DEFS)} штук", on_back=on_back)
        self.defs = list(ACHIEVEMENT_DEFS)
        self.view_rect = pygame.Rect(14, 78, 1230, 628)
        self.scrollbar = SmoothScrollbar(
            self.view_rect,
            pygame.Rect(1252, 82, 14, 620),
            wheel_step=110.0,
            key_step=100.0,
        )
        self.filter_mode = 0   # 0 — все, 1 — только открытые, 2 — только закрытые
        self.filter_btn = Button((566, 16, 330, 44), "", self._cycle_filter, style="dark", font_size=15, button_id="ach_filter")
        self._apply_filter()

    def _cycle_filter(self) -> None:
        self.filter_mode = (self.filter_mode + 1) % 3
        self._apply_filter()
        self.scrollbar.reset()

    def _apply_filter(self) -> None:
        prof = self.app.profile
        if self.filter_mode == 1:
            flt = [d for d in self.defs if prof.is_unlocked(d["id"])]
        elif self.filter_mode == 2:
            flt = [d for d in self.defs if not prof.is_unlocked(d["id"])]
        else:
            flt = list(self.defs)
        self.filtered = flt
        rows = (len(flt) + 2) // 3
        self.scrollbar.set_content_height(10 + rows * 140 + 16)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.scrollbar.update(dt, inp)
        handle_buttons([self.filter_btn, self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        prof = self.app.profile

        vr = self.view_rect
        sy = self.scrollbar.scroll_y
        surf.set_clip(vr)
        try:
            if not self.filtered:
                draw_text(surf, fm.current(22), "В этой категории пока пусто — в бой!", (640, 360), (220, 230, 255), anchor="center")
            for i, d in enumerate(self.filtered):
                col, row = i % 3, i // 3
                r = pygame.Rect(22 + col * 410, vr.y + 8 + row * 140 - int(round(sy)), 398, 128)
                if r.bottom < vr.top or r.top > vr.bottom:
                    continue
                unlocked = prof.is_unlocked(d["id"])
                draw_round_panel(
                    surf, r,
                    fill=(42, 36, 22) if unlocked else th["panel"],
                    border=(255, 208, 82) if unlocked else (78, 92, 128),
                    radius=12, width=2, shadow=True,
                )
                em = self.app.assets.emote_surf(d.get("emote", "yay"), 2)
                if not unlocked:
                    em = apply_alpha_cached(em, 115)
                surf.blit(em, (r.x + 12, r.y + 14))

                tx = r.x + 70
                tw = r.w - 84
                if unlocked:
                    title = d["title"]
                    desc = d["desc"]
                elif d.get("secret"):
                    title = "??? (Секретное достижение)"
                    desc = "Условие держится в секрете — проявите любопытство в игре!"
                else:
                    title = d["title"]
                    desc = d["desc"]
                draw_text(surf, fit_font(fm, title, 17, tw, bold=True), title, (tx, r.y + 10), (255, 224, 110) if unlocked else th["text"])
                draw_text_lines(
                    surf, fm.current(12), desc, (tx, r.y + 36), tw,
                    color=(232, 234, 246) if unlocked else th["muted"],
                    line_height=16, max_lines=3,
                )
                tgt = float(d.get("target", 1))
                if unlocked:
                    prog = tgt
                elif d.get("secret"):
                    prog = 0.0
                else:
                    st_pair = STAT_ACHIEVEMENTS.get(d["id"])
                    if st_pair and st_pair[0]:
                        sk = st_pair[0]
                        prog = float(self.app.achievements.total_wins() if sk == "total_wins" else prof.stat(sk))
                    else:
                        prog = float(prof.progress_of(d["id"]))
                draw_bar(
                    surf, (tx, r.bottom - 32, tw - 64, 12), min(1.0, prog / max(1.0, tgt)),
                    (255, 200, 60) if unlocked else th["accent2"], (32, 36, 56), radius=4, border_w=1,
                )
                if unlocked:
                    ptxt = "✓"
                elif d.get("secret"):
                    ptxt = "?"
                elif tgt >= 100:
                    ptxt = f"{int(prog)}"
                else:
                    ptxt = f"{int(prog)}/{int(tgt)}"
                draw_text(surf, fm.current(11, bold=True), ptxt, (r.right - 12, r.bottom - 33), (255, 224, 110) if unlocked else (210, 224, 255), anchor="topright")
                draw_text(surf, fm.current(10), d.get("category", "")[:11], (r.x + 34, r.y + 62), (180, 196, 232), anchor="center")
        finally:
            surf.set_clip(None)
        _occlude_outside_view(surf, vr)

        # Шапка поверх прокрутки:
        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.current(25, bold=True), "Достижения", (166, 22), th["text"])
        draw_text(
            surf,
            fit_font(fm, f"Открыто: {prof.unlocked_achievements_count()} / {len(self.defs)}", 16, 270, bold=True),
            f"Открыто: {prof.unlocked_achievements_count()} / {len(self.defs)}",
            (1250, 28), (255, 222, 116), anchor="topright",
        )
        fl_names = [f"Фильтр: все {len(self.defs)}", "Фильтр: только открытые", "Фильтр: только закрытые"]
        self.filter_btn.text = fl_names[self.filter_mode]
        draw_buttons(surf, [self.filter_btn], self.app)

        self.scrollbar.draw(surf, th, self.app.input.mouse_pos)


class StatsScene(BaseScene):
    name = "stats"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Статистика и рекорды димаса ботяра", on_back=on_back)
        self.view_rect = pygame.Rect(14, 78, 1230, 594)
        self.scrollbar = SmoothScrollbar(
            self.view_rect,
            pygame.Rect(1252, 82, 14, 586),
            wheel_step=100.0,
            key_step=90.0,
        )
        # 8 строк * 80 + нижняя карточка рекордов (по каждой сложности) = ~980 px (комфортный скролл!)
        self.scrollbar.set_content_height(980)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.scrollbar.update(dt, inp)
        handle_buttons([self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        prof = self.app.profile
        st = prof.data.get("stats", {})

        left_rows = [
            ("Боёв начато", f"{int(st.get('battles_started', 0))}"),
            ("Побед над «Сергей + Аня»", f"{int(st.get('wins_anya', 0))}"),
            ("Побед над «Сергей + Фам Суль»", f"{int(st.get('wins_famsul', 0))}"),
            ("Смертей (тела упало)", f"{int(st.get('deaths', 0))}"),
            ("Лучшее время (режим Ани)", format_clock(float(prof.data.get("best_time_anya", 0.0))) if prof.data.get("best_time_anya") else "— ещё нет —"),
            ("Лучшее время (режим Фам Суль)", format_clock(float(prof.data.get("best_time_famsul", 0.0))) if prof.data.get("best_time_famsul") else "— ещё нет —"),
            ("Потрачено секунд в боях", f"{int(st.get('battle_seconds', 0))} с"),
            ("Убито секунд кислым лимоном", f"{float(st.get('lemon_seconds', 0)):.1f} / 20 с"),
        ]
        mid_rows = [
            ("Урона нанесено Сергею", f"{int(st.get('damage_dealt', 0))}"),
            ("Выстрелов маной (мана-шаров)", f"{int(st.get('shots_fired', 0))}"),
            ("Махов клинком (отражений)", f"{int(st.get('melee_swings', 0))}"),
            ("Добиваний отражённым снарядом", f"{int(st.get('reflect_kills', 0))}"),
            ("Ульт «Фембой-прилив»", f"{int(st.get('femboy_ults', 0))}"),
            ("Ящиков и бочек разбито", f"{int(st.get('crates_broken', 0))}"),
            ("Зелий маны собрано", f"{int(st.get('potions_collected', 0))}"),
            ("Бургеров пережито на земле", f"{int(st.get('burgers_dodged', 0))}"),
        ]
        right_rows = [
            ("Дропов пережито", f"{int(st.get('drops_survived', 0))}"),
            ("Верных раундов шот-рулетки", f"{int(st.get('drinks_won', 0))} (серия: {int(st.get('best_roulette_streak', 0))})"),
            ("Ошибок в шот-рулетке", f"{int(st.get('drinks_lost', 0))}"),
            ("Перегаров Фам Суль 40/40 (бьёт Сергея)", f"{int(st.get('famsul_drunk_out', 0))}"),
            ("Пик хмеля игрока (шкала 100)", f"{int(st.get('max_intoxication_reached', 0))}"),
            ("Перехватов ударов Сергеем", f"{int(st.get('intercepts_by_sergey', 0))} (прячется: {int(st.get('companion_hides', 0))})"),
            ("Промахов Сергея в ближнем", f"{int(st.get('sergey_melee_misses', 0))}"),
            ("Тиктоков в бою / мемов в музее", f"{int(st.get('tiktoks_watched', 0))} / разных {int(st.get('museum_distinct_sounds', 0))}"),
        ]

        vr = self.view_rect
        sy = int(round(self.scrollbar.scroll_y))
        base_y = vr.y + 8 - sy
        cols = [(22, left_rows, (255, 170, 196)), (432, mid_rows, (150, 226, 255)), (842, right_rows, (190, 245, 168))]
        surf.set_clip(vr)
        try:
            col_h = 20 + 8 * 80 + 10
            for cx, rows, col in cols:
                p = pygame.Rect(cx, base_y, 398, col_h)
                draw_round_panel(surf, p, fill=th["panel"], border=col, radius=14, width=2, shadow=True)
                for i, (k, v) in enumerate(rows):
                    ry = p.y + 18 + i * 80
                    if ry + 64 < vr.top or ry > vr.bottom:
                        continue
                    draw_text(surf, fit_font(fm, k, 13, p.w - 28), k, (p.x + 14, ry), (196, 210, 240))
                    draw_text(surf, fit_font(fm, v, 21, p.w - 30, bold=True), v, (p.x + 14, ry + 26), col)

            # Нижняя карточка лучших попыток: снос HP ОТДЕЛЬНО по каждой сложности
            # (как бейдж «Лучший прогресс» на экране смерти — без рекордов «за всё время»).
            summary_r = pygame.Rect(22, base_y + col_h + 16, 1218, 286)
            if summary_r.bottom >= vr.top and summary_r.top <= vr.bottom:
                draw_round_panel(surf, summary_r, fill=th["panel"], border=(255, 222, 122), radius=14, width=2, shadow=True)
                draw_text(surf, fm.current(15, bold=True), "РЕКОРДЫ ПРОГРЕССА В ПОПЫТКАХ", (summary_r.x + 18, summary_r.y + 14), (255, 226, 130))
                draw_text(surf, fm.current(12), "лучший снос HP — отдельно для каждой сложности",
                          (summary_r.right - 18, summary_r.y + 17), (186, 200, 232), anchor="topright")
                diffs = list(DIFFICULTY_LABELS.items())
                chip_w = (summary_r.w - 36 - (len(diffs) - 1) * 10) // len(diffs)
                modes = [
                    (MODE_ANYA, str(MODE_LABELS.get(MODE_ANYA, MODE_ANYA)), (255, 170, 196)),
                    (MODE_FAMSUL, str(MODE_LABELS.get(MODE_FAMSUL, MODE_FAMSUL)), (236, 158, 255)),
                ]
                for mi, (mode_key, mode_name, col) in enumerate(modes):
                    row_y = summary_r.y + 44 + mi * 86
                    draw_text(surf, fit_font(fm, mode_name, 14, summary_r.w - 36, bold=True),
                              mode_name, (summary_r.x + 18, row_y), col)
                    for di, (diff_key, diff_label) in enumerate(diffs):
                        cr = pygame.Rect(summary_r.x + 18 + di * (chip_w + 10), row_y + 24, chip_w, 52)
                        draw_round_panel(surf, cr, fill=(22, 24, 38), border=col, radius=10, width=1, shadow=False)
                        draw_text(surf, fit_font(fm, diff_label, 12, cr.w - 16), diff_label,
                                  (cr.x + 10, cr.y + 6), (196, 210, 240))
                        best = prof.best_progress(mode_key, diff_key)
                        value = f"{best:.1f}%" if best > 0.0 else "—"
                        draw_text(surf, fit_font(fm, value, 19, cr.w - 16, bold=True), value,
                                  (cr.x + 10, cr.y + 24), col)
                tiles = [
                    ("Кодекс открыт", f"{len(prof.data.get('discovered_attacks', []))} / {len(CODEX_LIST)}", (150, 226, 255)),
                    ("Достижения и концовки", f"{prof.unlocked_achievements_count()}/{len(ACHIEVEMENT_DEFS)} · {len(prof.data.get('endings', {}))}/6", (190, 245, 168)),
                ]
                tw_tile = (summary_r.w - 36 - 12) // 2
                for ti, (tk, tv, tc) in enumerate(tiles):
                    tr = pygame.Rect(summary_r.x + 18 + ti * (tw_tile + 12), summary_r.y + 216, tw_tile, 56)
                    draw_round_panel(surf, tr, fill=(22, 24, 38), border=tc, radius=10, width=1, shadow=False)
                    draw_text(surf, fit_font(fm, tk, 12, tr.w - 16), tk, (tr.x + 10, tr.y + 8), (196, 210, 240))
                    draw_text(surf, fit_font(fm, tv, 18, tr.w - 16, bold=True), tv, (tr.x + 10, tr.y + 27), tc)
        finally:
            surf.set_clip(None)
        _occlude_outside_view(surf, vr)

        # Шапка поверх прокрутки:
        self.back_btn.rect = pygame.Rect(18, 12, 130, 44)
        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.current(24, bold=True), "Статистика димаса ботяра", (166, 20), (230, 244, 255))
        draw_text(surf, fm.current(13), "Колёсико мыши или ползунок справа · ↑ ↓", (1246, 28), (180, 200, 236), anchor="topright")

        # Нижняя сводка (вне скролла, поверх обрезанного контента):
        draw_round_panel(surf, (14, 676, 1252, 36), fill=th["panel"], border=th["border"], radius=10, width=1, shadow=False)
        draw_text(
            surf, fm.current(13, bold=True),
            f"Кодекс: {len(prof.data.get('discovered_attacks', []))}/{len(CODEX_LIST)}  ·  Ачивки: {prof.unlocked_achievements_count()}/{len(ACHIEVEMENT_DEFS)}  ·  Концовки: {len(prof.data.get('endings', {}))}/6",
            (640, 686), (255, 226, 130), anchor="midtop",
        )

        self.scrollbar.draw(surf, th, self.app.input.mouse_pos)
