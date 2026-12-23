# -*- coding: utf-8 -*-
"""Модальный оверлей «Музеи»: выбор между Кодексом атак, Музеем Сергея, Галереей концовок и Музеем курсоров."""
from __future__ import annotations

import pygame

from game.core.config import asset
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, get_smooth_scaled
from game.data.codex_data import CODEX_LIST
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons


class MuseumsOverlay:
    """Единый выбор музеев и галерей поверх главного меню."""

    _ICON_CACHE: dict[str, pygame.Surface | None] = {}

    def __init__(self, app) -> None:
        self.app = app
        self.closed = False
        self.selected_key: str | None = None

        prof = app.profile.data
        c_cod = len(prof.get("discovered_attacks", []))
        c_end = len(prof.get("endings", {}))

        self.items = [
            {
                "key": "codex",
                "title": "Кодекс атак",
                "badge": f"{c_cod}/{len(CODEX_LIST)}",
                "desc": "Приёмы Сергея, режимы и советы по увороту.",
                "icon": "book",
                "sticker": "lasers",
                "accent": (118, 214, 255),
            },
            {
                "key": "sergey",
                "title": "Музей Сергея",
                "badge": "17 стикеров",
                "desc": "Все стикеры босса, лор и фирменные цитаты.",
                "icon": "character",
                "sticker": "areyouserious",
                "accent": (255, 162, 206),
            },
            {
                "key": "endings",
                "title": "Галерея концовок",
                "badge": f"{c_end}/6",
                "desc": "Открытые финалы боёв с Аней и Фам Суль.",
                "icon": "flag_blue",
                "sticker": "shocked",
                "accent": (255, 212, 118),
            },
            {
                "key": "cursors",
                "title": "Музей курсоров",
                "badge": "220 слотов",
                "desc": "Выбери курсор для меню и прицел для боя.",
                "icon": "cursor",
                "sticker": None,
                "accent": (176, 240, 168),
            },
        ]

        self.panel_rect = pygame.Rect(180, 86, 920, 548)
        self.close_btn = Button(
            (self.panel_rect.right - 144, self.panel_rect.y + 26, 112, 42),
            "Назад",
            self.close,
            style="dark",
            font_size=15,
            button_id="museums_close",
        )

        # Сетка 2×2: карточки шириной 422, высотой 178
        self.card_rects: list[pygame.Rect] = []
        self.buttons: list[Button] = []
        start_x = self.panel_rect.x + 28
        start_y = self.panel_rect.y + 118
        cw, ch = 422, 178
        gx, gy = 20, 18
        for idx, item in enumerate(self.items):
            col, row = idx % 2, idx // 2
            r = pygame.Rect(start_x + col * (cw + gx), start_y + row * (ch + gy), cw, ch)
            self.card_rects.append(r)
            # Невидимая кнопка-хитбокс на всю карточку (рисуется самой карточкой в draw).
            b = Button(
                (r.x, r.y, r.w, r.h),
                item["title"],
                lambda k=item["key"]: self.choose(k),
                style="normal",
                font_size=18,
                button_id=f"museums_{item['key']}",
            )
            self.buttons.append(b)
        self.all_buttons = self.buttons + [self.close_btn]

    @classmethod
    def _get_icon(cls, name: str) -> pygame.Surface | None:
        if name not in cls._ICON_CACHE:
            path = asset("rpgiab_icon_pack_v1.3", "16x16", name + ".png")
            cls._ICON_CACHE[name] = pygame.image.load(str(path)).convert_alpha() if path.exists() else None
        return cls._ICON_CACHE[name]

    def choose(self, key: str) -> None:
        self.selected_key = key
        self.closed = True
        self.app.sounds.play_synth("ui_click", volume=0.8)
        self.app.open_section(key)

    def close(self) -> None:
        self.closed = True
        self.app.sounds.play_synth("ui_tab", volume=0.7)

    def update(self, inp) -> None:
        if inp.esc_pressed():
            self.close()
            return
        if handle_buttons([self.close_btn], self.app):
            return
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, item in zip(self.card_rects, self.items):
                if r.collidepoint(mx, my):
                    self.choose(item["key"])
                    return
        if self.app.cursor_ctrl is not None:
            self.app.cursor_ctrl.hover_button = (
                self.close_btn.contains(inp.mouse_pos)
                or any(r.collidepoint(inp.mouse_pos) for r in self.card_rects)
            )

    def draw(self, surf: pygame.Surface) -> None:
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((6, 6, 16, 204))
        surf.blit(veil, (0, 0))

        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        pr = self.panel_rect

        draw_round_panel(surf, pr, fill=th["panel"], border=th["accent"], radius=20, width=2, shadow=True)
        draw_text(surf, fm.get("pixeloid_bold", 28), "Музеи", (pr.x + 32, pr.y + 22), th["text"])
        draw_text(
            surf,
            fm.current(14),
            "Кодекс атак, стикеры Сергея, галерея концовок и музей курсоров",
            (pr.x + 32, pr.y + 62),
            th["muted"],
        )
        # Тонкий разделитель под заголовком
        pygame.draw.line(surf, th["border"], (pr.x + 28, pr.y + 100), (pr.right - 28, pr.y + 100), 1)

        mx, my = self.app.input.mouse_pos
        for r, item in zip(self.card_rects, self.items):
            hov = r.collidepoint(mx, my)
            accent = item["accent"]
            card_fill = th["panel_hover"] if hov else th["bg"]
            card_border = accent if hov else th["border"]
            draw_round_panel(surf, r, fill=card_fill, border=card_border, radius=14, width=2 if hov else 1, shadow=hov)

            # Превью-рамка справа
            prev = pygame.Rect(r.right - 122, r.y + 16, 106, r.h - 32)
            draw_round_panel(surf, prev, fill=th["panel"], border=accent if hov else th["border"], radius=10, width=1, shadow=False)

            sticker = item["sticker"]
            if sticker is not None:
                im = a.sergey.get(sticker) or a.sergey.get("areyouserious")
                if im is not None:
                    sc = min(90.0 / max(1, im.get_width()), 132.0 / max(1, im.get_height()))
                    sw, sh = max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc))
                    surf.blit(get_smooth_scaled(im, (sw, sh)), pygame.Rect(0, 0, sw, sh).move(prev.centerx - sw // 2, prev.bottom - sh - 6))
            else:
                # Превью курсоров из пака Kenney (несколько иконок в аккуратной сетке)
                ids = (26, 122, 15, 72)
                positions = [
                    (prev.centerx - 24, prev.centery - 28),
                    (prev.centerx + 24, prev.centery - 28),
                    (prev.centerx - 24, prev.centery + 24),
                    (prev.centerx + 24, prev.centery + 24),
                ]
                for cid, pos in zip(ids, positions):
                    cim = a.cursor_surface(cid, size_px=34) if hasattr(a, "cursor_surface") else None
                    if cim is not None:
                        surf.blit(cim, cim.get_rect(center=pos))

            # Иконка раздела и заголовок слева
            tx = r.x + 20
            icon = self._get_icon(item["icon"])
            if icon is not None:
                surf.blit(pygame.transform.scale(icon, (26, 26)), (tx, r.y + 20))
                title_x = tx + 36
            else:
                title_x = tx

            avail_w = prev.x - title_x - 14
            draw_text(
                surf,
                fit_font(fm, item["title"], 20, avail_w, bold=True),
                item["title"],
                (title_x, r.y + 22),
                accent if hov else th["text"],
            )

            # Бейдж прогресса / количества
            bf = fm.current(12, bold=True)
            bw = bf.size(item["badge"])[0] + 20
            badge_r = pygame.Rect(tx, r.y + 58, bw, 24)
            draw_round_panel(surf, badge_r, fill=th["panel"], border=accent, radius=8, width=1, shadow=False)
            draw_text(surf, bf, item["badge"], badge_r.center, accent, anchor="center")

            # Короткое описание
            draw_text_lines(
                surf,
                fm.current(13),
                item["desc"],
                (tx, r.y + 94),
                prev.x - tx - 14,
                color=th["muted"],
                line_height=19,
                max_lines=2,
            )

            # Подсказка действия внизу карточки
            draw_text(
                surf,
                fm.current(13, bold=True),
                "Открыть ›" if hov else "Выбрать",
                (tx, r.bottom - 28),
                accent if hov else th["muted"],
            )

        draw_buttons(surf, [self.close_btn], self.app)
        draw_text(
            surf,
            fm.current(12),
            "Esc — вернуться в главное меню",
            (pr.centerx, pr.bottom - 26),
            th["muted"],
            anchor="center",
        )
