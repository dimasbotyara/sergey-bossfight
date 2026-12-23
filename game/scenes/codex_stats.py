# -*- coding: utf-8 -*-
"""Кодекс атак Сергея, Достижения и Статистика игрока."""
from __future__ import annotations

import pygame

from game.core.utils import apply_alpha_cached, draw_bar, draw_round_panel, draw_text, draw_text_lines, format_clock, get_smooth_scaled
from game.data.achievements import ACHIEVEMENT_DEFS, STAT_ACHIEVEMENTS
from game.data.codex_data import CODEX_LIST
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons, fit_font
from game.scenes.common import BaseScene, PagedButtonsMixin, draw_bg


def _dark_silhouette(im: pygame.Surface, color=(72, 78, 108)) -> pygame.Surface:
    out = im.copy().convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() is not None else im.copy()
    out.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return out


class CodexScene(PagedButtonsMixin, BaseScene):
    name = "codex"

    def __init__(self, app, on_back=None) -> None:
        BaseScene.__init__(self, app, title=f"Кодекс атак Сергея — {len(CODEX_LIST)} приёмов", on_back=on_back)
        self.entries = list(CODEX_LIST)
        self._init_pager(len(self.entries), per_page=4, y=658)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self._update_pager(inp)
        handle_buttons([self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        disc = set(self.app.profile.data.get("discovered_attacks", []))

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        from game.ui.widgets import fit_font as _fitf_c
        t_cx = "Кодекс босса Сергея"
        draw_text(surf, _fitf_c(fm, t_cx, 24, 390, bold=True), t_cx, (166, 22), th["text"])
        draw_text(surf, fm.current(13), "Стрелки ← → — листать", (578, 28), (180, 200, 236))
        draw_text(surf, fit_font(fm, f"Открыто в боях: {len(disc)} / {len(CODEX_LIST)}", 14, 300, bold=True), f"Открыто в боях: {len(disc)} / {len(CODEX_LIST)}", (1250, 28), (255, 222, 122), anchor="topright")
        start = self.page * self.per_page
        page_items = self.entries[start:start + self.per_page]
        for idx, e in enumerate(page_items):
            col, row = idx % 2, idx // 2
            cx = 22 + col * 620
            cy = 82 + row * 284
            r = pygame.Rect(cx, cy, 608, 272)
            cid = e["id"]
            unlocked = cid in disc

            draw_round_panel(surf, r, fill=th["panel"] if unlocked else (20, 22, 36), border=(120, 238, 156) if unlocked else (86, 94, 122), radius=14, width=2, shadow=True)
            # Рамка стикера слева (чистый стикер Сергея без квадратной заливки на граунде):
            st_surf = a.sergey.get(e["sticker"]) or a.sergey.get("areyouserious")
            pad_r = pygame.Rect(r.x + 10, r.y + 10, 128, 224)
            draw_round_panel(surf, pad_r, fill=(26, 32, 52), border=(80, 100, 140), radius=10, width=1, shadow=False)
            if st_surf is not None:
                im = st_surf if unlocked else _dark_silhouette(st_surf)
                sc = min(1.0, 190.0 / max(1, im.get_height()), 110.0 / max(1, im.get_width()))
                im2 = get_smooth_scaled(im, (max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc)))) if sc < 1 else im
                surf.blit(im2, im2.get_rect(center=(pad_r.centerx, pad_r.centery)))
            if not unlocked:
                draw_text(surf, fm.get("pixeloid_bold", 32), "?", (pad_r.centerx, pad_r.bottom - 40), (220, 230, 255), anchor="center", outline=3)

            # Эмоция в правом верхнем углу карточки:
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

            # Значок режима:
            mode_col = (140, 226, 255) if e["mode"] == "both" else ((255, 168, 214) if e["mode"] == "anya" else (236, 158, 255))
            draw_text(surf, fm.current(13, bold=True), f"Режим: {e['mode_label']}", (tx, r.y + 42), mode_col)

            hint_txt = e["hint"] if unlocked else (
                "В кодекс пишутся только те атаки, которые Сергей реально применил в бою против вас! "
                f"Сыграйте в режиме «{e['mode_label']}», увидьте этот приём вживую и переживите его — и страница откроется."
            )
            draw_text_lines(surf, fm.current(14), hint_txt, (tx, r.y + 70), tw + 26, color=th["text"] if unlocked else (176, 186, 212),
                            line_height=19, max_lines=9)
            if unlocked:
                draw_text(surf, fm.current(12, bold=True), "ОТКРЫТО ЧЕСТНО В БОЮ ✓", (tx, r.bottom - 24), (120, 240, 150))

        self._draw_pager(surf)


class AchievementsScene(PagedButtonsMixin, BaseScene):
    name = "achievements"

    def __init__(self, app, on_back=None) -> None:
        BaseScene.__init__(self, app, title=f"Достижения — {len(ACHIEVEMENT_DEFS)} штук", on_back=on_back)
        self.defs = list(ACHIEVEMENT_DEFS)
        self._init_pager(len(self.defs), per_page=12, y=658)
        self.filter_mode = 0   # 0 — все, 1 — только открытые, 2 — только закрытые
        self.filter_btn = Button((582, 16, 330, 44), "", self._cycle_filter, style="dark", font_size=15, button_id="ach_filter")
        self._apply_filter()

    def _cycle_filter(self) -> None:
        self.filter_mode = (self.filter_mode + 1) % 3
        self._apply_filter()
        self.page = 0

    def _apply_filter(self) -> None:
        prof = self.app.profile
        if self.filter_mode == 1:
            flt = [d for d in self.defs if prof.is_unlocked(d["id"])]
        elif self.filter_mode == 2:
            flt = [d for d in self.defs if not prof.is_unlocked(d["id"])]
        else:
            flt = list(self.defs)
        self.filtered = flt
        self.total_items = len(flt)
        self.page = max(0, min(self.max_page(), self.page))

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self._update_pager(inp)
        handle_buttons([self.filter_btn, self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        prof = self.app.profile

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.get("pixeloid_bold", 25), "Достижения", (166, 22), th["text"])
        draw_text(surf, fit_font(fm, f"Открыто: {prof.unlocked_achievements_count()} / {len(self.defs)}", 16, 270, bold=True), f"Открыто: {prof.unlocked_achievements_count()} / {len(self.defs)}", (1250, 28), (255, 222, 116), anchor="topright")

        fl_names = [f"Фильтр: все {len(self.defs)}", "Фильтр: только открытые", "Фильтр: только закрытые"]
        self.filter_btn.text = fl_names[self.filter_mode]
        draw_buttons(surf, [self.filter_btn], self.app)

        page_items = self.filtered[self.page * self.per_page:(self.page + 1) * self.per_page]
        if not page_items:
            draw_text(surf, fm.current(22), "В этой категории пока пусто — в бой!", (640, 330), (220, 230, 255), anchor="center")
        for i, d in enumerate(page_items):
            col, row = i % 3, i // 3
            r = pygame.Rect(22 + col * 418, 82 + row * 140, 406, 128)
            unlocked = prof.is_unlocked(d["id"])
            draw_round_panel(surf, r, fill=(42, 36, 22) if unlocked else th["panel"], border=(255, 208, 82) if unlocked else (78, 92, 128), radius=12, width=2, shadow=True)
            # Эмоция ачивки:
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
                title = f"Секрет #{d['id'][-6:]}" if d.get("secret") else d["title"]
                title = "??? (Секретное достижение)"
                desc = "Условие держится в секрете — проявите любопытство в игре!"
            else:
                title = d["title"]
                desc = d["desc"]
            draw_text(surf, fit_font(fm, title, 17, tw, bold=True), title, (tx, r.y + 10), (255, 224, 110) if unlocked else th["text"])

            draw_text_lines(surf, fm.current(12), desc, (tx, r.y + 36), tw, color=(232, 234, 246) if unlocked else th["muted"],
                            line_height=16, max_lines=3)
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
            draw_bar(surf, (tx, r.bottom - 32, tw - 64, 12), min(1.0, prog / max(1.0, tgt)),
                     (255, 200, 60) if unlocked else th["accent2"], (32, 36, 56), radius=4, border_w=1)
            if unlocked:
                ptxt = "✓"
            elif d.get("secret"):
                ptxt = "?"
            elif tgt >= 100:
                ptxt = f"{int(prog)}"
            else:
                ptxt = f"{int(prog)}/{int(tgt)}"
            draw_text(surf, fm.current(11, bold=True), ptxt, (r.right - 12, r.bottom - 33), (255, 224, 110) if unlocked else (210, 224, 255), anchor="topright")
            # Звание-награда маленькой строкой под иконкой:
            draw_text(surf, fm.current(10), d.get("category", "")[:11], (r.x + 34, r.y + 62), (180, 196, 232), anchor="center")

        self._draw_pager(surf)


class StatsScene(BaseScene):
    name = "stats"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Статистика и рекорды димаса ботяра", on_back=on_back)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons([self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        self.back_btn.rect = pygame.Rect(18, 12, 130, 44)
        draw_round_panel(surf, (14, 8, 1252, 64), fill=current_theme(self.app.settings)["panel"], border=current_theme(self.app.settings)["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        fm = self.app.fonts
        draw_text(surf, fm.get("pixeloid_bold", 24), "Статистика димаса ботяра", (166, 20), (230, 244, 255))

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
        cols = [(22, left_rows, (255, 170, 196)), (438, mid_rows, (150, 226, 255)), (854, right_rows, (190, 245, 168))]
        for cx, rows, col in cols:
            p = pygame.Rect(cx, 86, 404, 556)
            draw_round_panel(surf, p, fill=current_theme(self.app.settings)["panel"], border=col, radius=14, width=2, shadow=True)
            for i, (k, v) in enumerate(rows):
                ry = p.y + 16 + i * 66
                draw_text(surf, fit_font(fm, k, 13, p.w - 28), k, (p.x + 14, ry), (196, 210, 240))
                draw_text(surf, fit_font(fm, v, 19, p.w - 30, bold=True), v, (p.x + 14, ry + 23), col)
        draw_text(surf, fm.current(13, bold=True), f"Кодекс: {len(prof.data.get('discovered_attacks', []))}/{len(CODEX_LIST)}  ·  Ачивки: {prof.unlocked_achievements_count()}/{len(ACHIEVEMENT_DEFS)}  ·  Концовки: {len(prof.data.get('endings', {}))}/6",
                  (640, 680), (255, 226, 130), anchor="midtop")
