# -*- coding: utf-8 -*-
"""Модальный оверлей «Музеи»: выбор между Кодексом атак, Музеем Сергея, Галереей концовок и Музеем курсоров."""
from __future__ import annotations

import math

import pygame

from game.core.config import COIN_RED, asset
from game.core.utils import (colorize_surface, draw_round_panel, draw_text,
                             draw_text_lines, get_smooth_scaled)
from game.data.codex_data import CODEX_LIST
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.45
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


class MuseumsOverlay:
    """Единый выбор музеев и галерей поверх главного меню."""

    _ICON_CACHE: dict[str, pygame.Surface | None] = {}

    def __init__(self, app) -> None:
        self.app = app
        self.closed = False
        self.selected_key: str | None = None
        # Состояние анимации открытия (веил, вылет панели, каскад карточек 2×3):
        self.open_t: float = 0.0
        self.open_duration: float = 0.36
        self._card_stagger: float = 0.045
        self._card_anim_dur: float = 0.24
        self._card_hover_t: list[float] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        self._panel_buf: pygame.Surface | None = None
        # Красная монетка для превью карточки «Магазин» (COIN_RED #e6482e —
        # обязательный цвет монет, см. core/config.py); строится лениво.
        self._shop_coin_red: pygame.Surface | None = None

        from game.video_player import TIKTOK_VIDEO_IDS

        prof = app.profile.data
        c_cod = len(prof.get("discovered_attacks", []))
        c_end = len(prof.get("endings", {}))
        c_tiktok = len(set(prof.get("tiktok_videos_seen", {})) & set(TIKTOK_VIDEO_IDS))
        shop_unlocked = bool(app.is_shop_unlocked())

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
            {
                "key": "tiktok",
                "title": "Музей ТикТоков",
                "badge": f"{c_tiktok}/{len(TIKTOK_VIDEO_IDS)}",
                "desc": "Ролики, собранные во время ТикТок-вторжений в бою.",
                "icon": "tiktok",
                "sticker": None,
                "accent": (255, 112, 180),
            },
            {
                "key": "shop",
                "title": "Магазин",
                "badge": "Зелья за монеты" if shop_unlocked else "Пройдите День 3",
                "desc": "Магазин Алексея Навального",
                "tooltip": ("Вход прямо в магазин: обратно в больницу двери закрыты" if shop_unlocked
                            else "Откроется после прохождения 3-го дня сюжета"),
                "icon": "coins",
                "sticker": None,
                # Обводка карточки и надпись плашки «Зелья за монеты» —
                # обязательный COIN_RED #e6482e, как все монеты (core/config.py).
                "accent": COIN_RED,
                "enabled": shop_unlocked,
            },
        ]

        self.panel_rect = pygame.Rect(180, 40, 920, 620)
        self.close_btn = Button(
            (self.panel_rect.right - 144, self.panel_rect.y + 26, 112, 42),
            "Назад",
            self.close,
            style="dark",
            font_size=15,
            button_id="museums_close",
        )

        # Сетка 2×3: карточки шириной 422, высотой 140; магазин закрывает последнюю ячейку.
        self.card_rects: list[pygame.Rect] = []
        self.buttons: list[Button] = []
        start_x = self.panel_rect.x + 28
        start_y = self.panel_rect.y + 118
        cw, ch = 422, 140
        gx, gy = 20, 14
        for idx, item in enumerate(self.items):
            col, row = idx % 2, idx // 2
            r = pygame.Rect(start_x + col * (cw + gx), start_y + row * (ch + gy), cw, ch)
            self.card_rects.append(r)
            # Невидимая кнопка-хитбокс на всю карточку (рисуется самой карточкой в draw).
            b = Button(
                (r.x, r.y, r.w, r.h),
                item["title"],
                (lambda k=item["key"]: self.choose(k)) if item.get("enabled", True) else None,
                style="normal",
                font_size=18,
                tooltip=item.get("tooltip", ""),
                button_id=f"museums_{item['key']}",
                enabled=item.get("enabled", True),
            )
            self.buttons.append(b)
        self.all_buttons = self.buttons + [self.close_btn]

    @classmethod
    def _get_icon(cls, name: str) -> pygame.Surface | None:
        if name not in cls._ICON_CACHE:
            path = (asset("videos", "TikTok.png") if name == "tiktok"
                    else asset("rpgiab_icon_pack_v1.3", "16x16", name + ".png"))
            raw = pygame.image.load(str(path)).convert_alpha() if path.exists() else None
            # TikTok.png уже имеет родные 24×24: не растягиваем его и не раздуваем интерфейс.
            cls._ICON_CACHE[name] = raw if raw is not None and name == "tiktok" else (
                pygame.transform.scale(raw, (24, 24)) if raw is not None else None
            )
        return cls._ICON_CACHE[name]

    def choose(self, key: str) -> None:
        if key == "shop" and not self.app.is_shop_unlocked():
            self.app.sounds.play_synth("ui_error", volume=0.7)
            return
        self.selected_key = key
        self.closed = True
        self.app.sounds.play_synth("ui_click", volume=0.8)
        self.app.open_section(key)

    def close(self) -> None:
        self.closed = True
        self.app.sounds.play_synth("ui_tab", volume=0.7)

    def update(self, inp, dt: float = 1.0 / 60.0) -> None:
        dt = max(0.0, min(0.05, float(dt)))
        self.open_t += dt
        mx, my = inp.mouse_pos
        for i, r in enumerate(self.card_rects):
            enabled = self.items[i].get("enabled", True)
            target = 1.0 if enabled and r.collidepoint(mx, my) else 0.0
            self._card_hover_t[i] += (target - self._card_hover_t[i]) * min(1.0, dt * 16.0)
        if inp.esc_pressed():
            self.close()
            return
        if handle_buttons([self.close_btn], self.app):
            return
        if inp.mouse_pressed(1):
            for r, item in zip(self.card_rects, self.items):
                if r.collidepoint(mx, my):
                    if item.get("enabled", True):
                        self.choose(item["key"])
                    return
        if self.app.cursor_ctrl is not None:
            self.app.cursor_ctrl.hover_button = (
                self.close_btn.contains(inp.mouse_pos)
                or any(item.get("enabled", True) and r.collidepoint(inp.mouse_pos)
                       for r, item in zip(self.card_rects, self.items))
            )

    def _draw_panel_contents(self, surf: pygame.Surface, pr: pygame.Rect, mx: int, my: int, *, card_progress: list[float]) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        draw_round_panel(surf, pr, fill=th["panel"], border=th["accent"], radius=20, width=2, shadow=True)
        draw_text(surf, fm.current(28, bold=True), "Музеи", (pr.x + 32, pr.y + 22), th["text"])
        draw_text(
            surf,
            fm.current(14),
            "Кодекс, Сергей, концовки, курсоры, ТикТоки и магазин",
            (pr.x + 32, pr.y + 62),
            th["muted"],
        )
        # Тонкий разделитель под заголовком (раскрывается от центра к краям!)
        line_p = _ease_out_cubic(self.open_t / 0.28)
        cx_line = pr.centerx
        half_w = int((pr.w - 56) * 0.5 * line_p)
        if half_w > 2:
            pygame.draw.line(surf, th["border"], (cx_line - half_w, pr.y + 100), (cx_line + half_w, pr.y + 100), 1)

        for idx, (r_base, item) in enumerate(zip(self.card_rects, self.items)):
            cp = card_progress[idx]
            if cp <= 0.01:
                continue
            enabled = item.get("enabled", True)
            hov = enabled and r_base.collidepoint(mx, my)
            hov_amt = self._card_hover_t[idx] if idx < len(self._card_hover_t) else (1.0 if hov else 0.0)
            if not enabled:
                hov_amt = 0.0
            # Каскадный подъём при открытии + мягкий подъём на 3 px при наведении:
            offset_y = int(round((1.0 - _ease_out_back(cp)) * 28.0 - hov_amt * 3.0))
            r = r_base.move(0, offset_y)
            card_layer = pygame.Surface((r.w + 16, r.h + 16), pygame.SRCALPHA)
            lr = pygame.Rect(8, 8, r.w, r.h)
            accent = item["accent"] if enabled else th["muted"]
            card_fill = th["panel_hover"] if hov else (th["bg"] if enabled else th["panel"])
            # Обводка карточки «Магазин» — всегда красная COIN_RED (#e6482e),
            # у остальных карточек рамка подсвечивается только при наведении.
            card_border = accent if enabled and (hov or item["key"] == "shop") else th["border"]
            draw_round_panel(card_layer, lr, fill=card_fill, border=card_border, radius=14, width=2 if hov else 1, shadow=hov)

            # Компактное превью-рамка справа — место для всех шести карточек без перегруза.
            prev = pygame.Rect(lr.right - 100, lr.y + 12, 84, lr.h - 24)
            draw_round_panel(card_layer, prev, fill=th["panel"], border=accent if hov else th["border"], radius=10, width=1, shadow=False)

            sticker = item["sticker"]
            if sticker is not None:
                im = a.sergey.get(sticker) or a.sergey.get("areyouserious")
                if im is not None:
                    sc = min(68.0 / max(1, im.get_width()), 88.0 / max(1, im.get_height()))
                    sw, sh = max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc))
                    bob = int(round(math.sin(self.open_t * 3.5 + idx) * 2.0 * hov_amt))
                    card_layer.blit(
                        get_smooth_scaled(im, (sw, sh)),
                        pygame.Rect(0, 0, sw, sh).move(prev.centerx - sw // 2, prev.bottom - sh - 6 + bob),
                    )
            elif item["key"] == "tiktok":
                # Узнаваемый телефон и родная иконка 24×24 — без чужеродной крупной обёртки.
                phone = pygame.Rect(prev.centerx - 22, prev.y + 10, 44, 72)
                draw_round_panel(card_layer, phone, fill=(16, 16, 26), border=(244, 100, 186), radius=9, width=2, shadow=False)
                icon = self._get_icon("tiktok")
                if icon is not None:
                    bob = int(round(math.sin(self.open_t * 4.0) * 2.0 * hov_amt))
                    card_layer.blit(icon, icon.get_rect(center=(prev.centerx, prev.centery - 4 + bob)))
                pygame.draw.polygon(card_layer, (255, 214, 128),
                                    [(prev.centerx - 5, prev.bottom - 22), (prev.centerx - 5, prev.bottom - 12),
                                     (prev.centerx + 5, prev.bottom - 17)])
            elif item["key"] == "shop":
                coins = self._get_icon("coins")
                if coins is not None:
                    # Монетка превью — обязательно красная COIN_RED (#e6482e),
                    # как и все монеты в Дне 3 и магазине.
                    if self._shop_coin_red is None:
                        self._shop_coin_red = colorize_surface(coins, COIN_RED)
                    card_layer.blit(self._shop_coin_red,
                                    self._shop_coin_red.get_rect(center=(prev.centerx, prev.centery)))
            else:
                # Превью курсоров из пака Kenney (несколько иконок в аккуратной сетке)
                ids = (26, 122, 15, 72)
                positions = [
                    (prev.centerx - 20, prev.centery - 22),
                    (prev.centerx + 20, prev.centery - 22),
                    (prev.centerx - 20, prev.centery + 22),
                    (prev.centerx + 20, prev.centery + 22),
                ]
                for ci, (cid, pos) in enumerate(zip(ids, positions)):
                    cim = a.cursor_surface(cid, size_px=30) if hasattr(a, "cursor_surface") else None
                    if cim is not None:
                        bob = int(round(math.sin(self.open_t * 4.5 + ci * 1.1) * 2.5 * hov_amt))
                        card_layer.blit(cim, cim.get_rect(center=(pos[0], pos[1] + bob)))

            # Иконка раздела и заголовок слева: единый размер 24×24 для всего ряда.
            tx = lr.x + 20
            icon = self._get_icon(item["icon"])
            if icon is not None and item["key"] == "shop":
                # Иконка монет у заголовка «Магазин» — тоже обязательно красная.
                if self._shop_coin_red is None:
                    self._shop_coin_red = colorize_surface(icon, COIN_RED)
                icon = self._shop_coin_red
            if icon is not None:
                card_layer.blit(icon, (tx, lr.y + 20))
                title_x = tx + 34
            else:
                title_x = tx

            avail_w = prev.x - title_x - 14
            draw_text(
                card_layer,
                fit_font(fm, item["title"], 20, avail_w, bold=True),
                item["title"],
                (title_x, lr.y + 22),
                accent if hov else (th["text"] if enabled else th["muted"]),
            )

            # Бейдж прогресса / количества: ровно по центру между заголовком
            # (низ ~lr.y+44) и описанием (верх lr.y+76) — центр плашки на +60.
            bf = fm.current(12, bold=True)
            bw = bf.size(item["badge"])[0] + 20
            badge_r = pygame.Rect(tx, lr.y + 49, bw, 22)
            draw_round_panel(card_layer, badge_r, fill=th["panel"], border=accent, radius=8, width=1, shadow=False)
            draw_text(card_layer, bf, item["badge"], badge_r.center, accent, anchor="center")

            # Короткое описание — приподнято и компактнее (меньше свободного места).
            draw_text_lines(
                card_layer,
                fm.current(13),
                item["desc"],
                (tx, lr.y + 76),
                prev.x - tx - 14,
                color=th["muted"],
                line_height=14,
                max_lines=2,
            )

            # Подсказка действия — тоже приподнята ближе к описанию.
            draw_text(
                card_layer,
                fm.current(12, bold=True),
                ("Открыть ›" if hov else "Выбрать") if enabled else "Недоступно",
                (tx, lr.bottom - 30),
                accent if hov else th["muted"],
            )

            alpha = int(round(255 * _ease_out_cubic(cp)))
            if alpha < 255:
                from game.core.utils import apply_alpha_safe
                card_layer = apply_alpha_safe(card_layer, alpha)
            surf.blit(card_layer, (r.x - 8, r.y - 8))

        draw_buttons(surf, [self.close_btn], self.app)
        draw_text(
            surf,
            fm.current(12),
            "Esc — вернуться в главное меню",
            (pr.centerx, pr.bottom - 26),
            th["muted"],
            anchor="center",
        )

    def draw(self, surf: pygame.Surface) -> None:
        raw_p = self.open_t / max(0.01, self.open_duration)
        from game.ui.modal_anim import draw_modal_veil
        draw_modal_veil(surf, 204, min(1.0, raw_p * 1.25), color=(6, 6, 16))

        mx, my = self.app.input.mouse_pos
        pr = self.panel_rect
        card_progress = [
            max(0.0, min(1.0, (self.open_t - 0.04 - i * self._card_stagger) / self._card_anim_dur))
            for i in range(len(self.items))
        ]
        all_done = raw_p >= 1.0 and all(cp >= 1.0 for cp in card_progress)
        if all_done:
            # После завершения открытия рисуем напрямую — ноль лишних копирований буфера!
            self._draw_panel_contents(surf, pr, mx, my, card_progress=card_progress)
            return

        # Во время открытия: рисуем панель в offscreen-буфер и масштабируем от центра с ease-out-back!
        pad = 24
        bw, bh = pr.w + pad * 2, pr.h + pad * 2
        if self._panel_buf is None or self._panel_buf.get_size() != (bw, bh):
            self._panel_buf = pygame.Surface((bw, bh), pygame.SRCALPHA)
        buf = self._panel_buf
        buf.fill((0, 0, 0, 0))

        # Сдвигаем координаты рисования в локальное пространство буфера:
        local_pr = pygame.Rect(pad, pad, pr.w, pr.h)
        orig_pr = self.panel_rect
        orig_cards = self.card_rects
        orig_close = self.close_btn.rect
        dx, dy = pr.x - pad, pr.y - pad
        self.panel_rect = local_pr
        self.card_rects = [r.move(-dx, -dy) for r in orig_cards]
        self.close_btn.rect = orig_close.move(-dx, -dy)
        try:
            self._draw_panel_contents(buf, local_pr, mx - dx, my - dy, card_progress=card_progress)
        finally:
            self.panel_rect = orig_pr
            self.card_rects = orig_cards
            self.close_btn.rect = orig_close

        scale = 0.88 + 0.12 * _ease_out_back(min(1.0, raw_p))
        drop_y = int(round((1.0 - _ease_out_cubic(min(1.0, raw_p))) * 22.0))
        sw_t = max(1, int(round(bw * scale)))
        sh_t = max(1, int(round(bh * scale)))
        scaled = pygame.transform.smoothscale(buf, (sw_t, sh_t))
        a = int(round(255 * _ease_out_cubic(min(1.0, raw_p * 1.4))))
        if a < 255:
            from game.core.utils import apply_alpha_safe
            scaled = apply_alpha_safe(scaled, a)
        from game.core.native_text import active_overlay_for
        ov = active_overlay_for(surf)
        if ov is not None:
            panel_dst = pygame.Rect(0, 0, int(round(pr.w * scale)), int(round(pr.h * scale)))
            panel_dst.center = (pr.centerx, pr.centery + drop_y)
            ov.fade_rect(panel_dst, a, radius=20)
        surf.blit(scaled, scaled.get_rect(center=(pr.centerx, pr.centery + drop_y)))
