# -*- coding: utf-8 -*-
"""6 концовок: выбор после победы над Сергеем, экран просмотра и галерея в главном меню."""
from __future__ import annotations

import math

import pygame

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, get_smooth_scaled, wrap_text
from game.data.dialogue_lines import ENDINGS, ENDING_MAP
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons, fit_font
from game.scenes.common import BaseScene, draw_bg


def draw_paragraphs(surf: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int, max_w: int,
                    line_height: int, color=(238, 244, 255)) -> int:
    """Честный перенос по абзацам (`\n\n` даёт пустую строку между абзацами — иначе `wrap_text` склеивает их!)."""
    cur_y = y
    for para in text.split("\n"):
        p = para.strip()
        if not p:
            cur_y += line_height // 2 + 3
            continue
        lines = wrap_text(font, p, max_w)
        for ln in lines:
            draw_text(surf, font, ln, (x, cur_y), color)
            cur_y += line_height
        cur_y += line_height // 3
    return cur_y - y


class EndingChoiceScene(BaseScene):
    """Открывается по кнопке «Выбрать концовку истории!» после победы (`app.open_ending_choice(source_battle=...)`).

    Здесь выбор из всех 6 концовок владельца — так игрок сам решает, какая версия параллельного чата станет каноном,
    а выбранная концовка сразу записывается в профиль и открывает ачивки `ending_1` / `ending_3` / `ending_6`.
    """

    name = "ending_choice"

    def __init__(self, app, source_battle=None, mode: str | None = None) -> None:
        super().__init__(app, title="Победа! Выбери концовку этой истории", on_back=None)
        self.source_battle = source_battle
        self.mode = mode or getattr(source_battle, "mode", MODE_FAMSUL) or MODE_FAMSUL
        self.esc_to_back = False
        self.buttons: list[Button] = []
        for i, e in enumerate(ENDINGS):
            col, row = i % 3, i // 3
            r = pygame.Rect(22 + col * 412, 122 + row * 262, 402, 252)
            b = Button((r.x + 12, r.bottom - 52, r.w - 24, 40), "Выбрать эту концовку →",
                       self._make_pick(i), style="primary" if i == self._recommended_idx() else "normal",
                       font_size=15, button_id=f"pick_{e['id']}")
            self.buttons.append(b)
        self.back_menu_btn = Button((22, 666, 300, 44), "В главное меню", self.app.return_to_main_menu, style="dark", font_size=16, button_id="ec_menu")
        self.replay_btn = Button((338, 666, 310, 44), "Ещё раз в тот же бой!", self.replay, style="accent", font_size=16, button_id="ec_replay")

    def enter(self) -> None:
        # После победы музыка боя остановлена `battle._enter_victory` — в экране выбора концовки звучит спокойный Sketchbook.
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def _recommended_idx(self) -> int:
        src = self.source_battle
        if self.mode == MODE_FAMSUL:
            return 2  # «Закрытие бара Пандемониум»
        if src is not None and getattr(src, "femboy_timer", 0.0) > 0:
            return 1  # «Розовый ультиматум»
        return 0  # «Лох пузатый и его огород»

    def _make_pick(self, idx: int):
        def _run():
            self.choose(ENDINGS[idx]["id"])
        return _run

    def choose(self, ending_id: str) -> None:
        self.app.start_ending(ending_id, from_battle_mode=self.mode)

    def replay(self) -> None:
        self.app.start_battle(self.mode, skip_intro=True)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons(self.buttons + [self.back_menu_btn, self.replay_btn], self.app)

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="bar" if self.mode == MODE_FAMSUL else "meadow")
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        draw_round_panel(surf, (14, 8, 1252, 104), fill=th["panel"], border=(255, 214, 92), radius=14, width=3, shadow=True)
        t_ec = "ПОБЕДА! Выбери, чем закончится история:"
        draw_text(surf, fit_font(fm, t_ec, 26, 1150, bold=True), t_ec, (640, 18), (255, 226, 112), anchor="midtop")
        sub_ec = "Любую из 6 концовок можно открыть прямо сейчас — у каждой своя история, стикер и ачивки за сбор (1, 3 и все 6)!"
        draw_text(surf, fit_font(fm, sub_ec, 14, 1150), sub_ec, (640, 62), (232, 240, 255), anchor="midtop")

        rec = self._recommended_idx()
        for i, e in enumerate(ENDINGS):
            col, row = i % 3, i // 3
            r = pygame.Rect(22 + col * 412, 122 + row * 262, 402, 252)
            is_rec = i == rec
            opened = self.app.profile.data.get("endings", {}).get(e["id"]) is not None or e["id"] in self.app.profile.data.get("endings", {})
            bcol = (255, 216, 92) if is_rec else (130, 226, 255)
            draw_round_panel(surf, r, fill=th["panel"], border=bcol, radius=14, width=3 if is_rec else 2, shadow=True)

            draw_text(surf, fit_font(fm, e["title"], 17, r.w - 24, bold=True), e["title"], (r.x + 12, r.y + 10), bcol)
            if is_rec:
                draw_text(surf, fm.current(11, bold=True), "Совет после этого боя!", (r.right - 10, r.y + 34), (255, 216, 92), anchor="topright")

            # Стикер-арт слева, описание справа от него — строго по разным полям!
            art = a.sergey_big.get(e["art"]) or a.sergey_card.get(e["art"]) or a.sergey.get(e["art"])
            if art is not None:
                sc = min(112.0 / max(1, art.get_width()), 112.0 / max(1, art.get_height()))
                w2, h2 = max(1, int(art.get_width() * sc)), max(1, int(art.get_height() * sc))
                surf.blit(get_smooth_scaled(art, (w2, h2)), (r.x + 18 + (112 - w2) // 2, r.y + 54 + (112 - h2) // 2))

            draw_text_lines(surf, fm.current(12), e["short"], (r.x + 140, r.y + 58), r.w - 152,
                            color=(232, 240, 255), line_height=17, max_lines=5)
            draw_text(surf, fm.current(11), "Открыта ранее ✓" if e["id"] in self.app.profile.data.get("endings", {}) else "Новая концовка!",
                      (r.x + 140, r.y + 162), (132, 246, 168) if e["id"] in self.app.profile.data.get("endings", {}) else (255, 214, 128))

        draw_buttons(surf, self.buttons + [self.back_menu_btn, self.replay_btn], self.app)
        draw_text(surf, fm.current(13), f"Уже собрано в профиле: {len(self.app.profile.data.get('endings', {}))} из 6",
                  (1230, 680), (255, 224, 130), anchor="midright")


class EndingScene(BaseScene):
    """Красивый экран одной открытой концовки с её полным текстом из `ENDINGS`, стикером-артом и парящими эмоциями."""

    name = "ending"

    def __init__(self, app, ending_id: str, on_close=None) -> None:
        super().__init__(app, title="", on_back=on_close)
        self.ending_id = ending_id if ending_id in ENDING_MAP else ENDINGS[0]["id"]
        self.entry = ENDING_MAP[self.ending_id]
        self.esc_to_back = False
        self.to_choice_btn = Button((456, 586, 380, 50), "Выбрать другую из 6 концовок", self._to_choice, style="normal", font_size=16, button_id="end_choice")
        self.to_menu_btn = Button((852, 586, 380, 50), "В главное меню", self.app.return_to_main_menu, style="primary", font_size=17, button_id="end_menu")

    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"
        # Сохраняем концовку в профиль и сразу обновляем достижения (`ending_1`, `ending_3`, `ending_6`):
        self.app.profile.mark_ending(self.ending_id)
        self.app.profile.save()
        self.app.achievements.refresh(silent=False)
        em = [nm for nm in self.entry.get("emotes", []) if nm in self.app.assets.emotes]
        if em:
            self.app.emote_sys.emit(em, 250, 300, count=18, spread_x=80, speed=180, up_bias=-130, life=3.2, scale=1.1, world_space=False)

    def _to_choice(self) -> None:
        # Если попали из боя — покажем выбор концовок с рекомендацией по тому режиму:
        from game.game.battle import BattleScene
        src = None
        b = self.app.last_battle if isinstance(getattr(self.app, "last_battle", None), BattleScene) else None
        self.app.open_ending_choice(source_battle=None, mode=self.app.profile.data.get("last_win_mode", MODE_FAMSUL))

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons([self.to_choice_btn, self.to_menu_btn, self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.2:
            self.app.return_to_main_menu()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="meadow")
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        e = self.entry

        panel = pygame.Rect(24, 16, 1232, 688)
        draw_round_panel(surf, panel, fill=th["panel"], border=(255, 214, 92), radius=20, width=3, shadow=True)
        draw_text(surf, fit_font(fm, e["title"], 30, panel.w - 60, bold=True), e["title"], (panel.centerx, panel.y + 16), (255, 226, 112), anchor="midtop")
        draw_text(surf, fit_font(fm, e["short"], 16, panel.w - 80), e["short"], (panel.centerx, panel.y + 62), (220, 234, 255), anchor="midtop")

        # Левая иллюстрация с чистым стикером и кружком его фирменных эмоций:
        lp = pygame.Rect(50, 124, 380, 444)
        draw_round_panel(surf, lp, fill=(26, 38, 62), border=th["accent"], radius=16, width=2, shadow=True)

        # Мягкое сияние за спиной стикера (овалы с альфой — никаких прямоугольных фонов вокруг PNG!):
        glow = getattr(self, "_glow_surf", None)
        if glow is None:
            glow = pygame.Surface((340, 340), pygame.SRCALPHA)
            for rad, alpha in ((150, 28), (115, 40), (80, 50)):
                pygame.draw.circle(glow, (255, 206, 104, alpha), (170, 170), rad)
            self._glow_surf = glow
        surf.blit(glow, glow.get_rect(center=(lp.centerx, lp.y + 204)))

        art = a.sergey_big.get(e["art"]) or a.sergey_card.get(e["art"]) or a.sergey.get(e["art"])
        if art is not None:
            sc = min(240.0 / max(1, art.get_width()), 250.0 / max(1, art.get_height()))
            w2, h2 = max(1, int(art.get_width() * sc)), max(1, int(art.get_height() * sc))
            im = get_smooth_scaled(art, (w2, h2))
            surf.blit(im, im.get_rect(midbottom=(lp.centerx, lp.y + 330)))

        # Три фирменные эмоции концовки аккуратным рядом НАД макушкой стикера (никогда не на его лице!):
        em_names = [nm for nm in e.get("emotes", []) if nm in a.emotes]
        n_em = len(em_names)
        for i, nm in enumerate(em_names):
            es = a.emote_surf(nm, 2)
            if es is not None and es.get_size() != (34, 34):
                es = get_smooth_scaled(es, (34, 34))
            ex = int(round(lp.centerx + (i - (n_em - 1) / 2.0) * 52))
            ey = int(round(lp.y + 38 + math.sin(self.time * 3.0 + i * 0.9) * 2.0))
            if es is not None:
                surf.blit(es, es.get_rect(center=(ex, ey)))

        draw_text(surf, fit_font(fm, f"В твоей коллекции: {len(self.app.profile.data.get('endings', {}))} / 6", 16, lp.w - 24, bold=True),
                  f"В коллекции: {len(self.app.profile.data.get('endings', {}))} / 6", (lp.centerx, lp.bottom - 64), (255, 222, 128), anchor="midtop")
        draw_text(surf, fit_font(fm, "✓ Записано в сохранение профиля", 14, lp.w - 24), "✓ Записано в сохранение профиля", (lp.centerx, lp.bottom - 34), (134, 246, 168), anchor="midtop")

        # Правая текстовая часть — весь текст из `ENDINGS` с абзацами:
        tp = pygame.Rect(452, 124, 780, 444)
        draw_round_panel(surf, tp, fill=(18, 24, 42), border=th["border"], radius=16, width=2, shadow=False)
        # При размере 16 на строку и ширине 720 максимум 15 строк → помещается с огромным запасом в 444px!
        draw_text_lines(surf, fm.current(16), e["text"], (tp.x + 22, tp.y + 18), tp.w - 44, color=(238, 244, 255), line_height=24, max_lines=17)

        draw_buttons(surf, [self.to_choice_btn, self.to_menu_btn], self.app)


class EndingsGalleryScene(BaseScene):
    """Галерея 6 концовок из главного меню: честно показывает только уже открытые игроком концовки."""

    name = "endings_gallery"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Галерея концовок — 6 версий истории", on_back=on_back)
        self.hint = "Победи любого Сергея в бою — после победы откроется выбор одной из 6 концовок!"
        self._cards: list[tuple[pygame.Rect, str, bool]] = []

    def open_entry(self, ending_id: str) -> None:
        if ending_id in self.app.profile.data.get("endings", {}):
            self.app.set_scene(EndingScene(self.app, ending_id, on_close=lambda: self.app.open_section("endings")))
        else:
            self.hint = "Эта концовка ещё не открыта! Победи Сергея — после победы можно выбрать ЛЮБУЮ из 6 концовок."
            self.app.sounds.play_synth("ui_error", volume=0.5, cooldown=0.2)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons([self.back_btn], self.app)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, eid, _ in self._cards:
                if r.collidepoint(mx, my):
                    self.open_entry(eid)
                    break
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        endings_done = self.app.profile.data.get("endings", {})

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.get("pixeloid_bold", 24), "Галерея концовок (6 историй)", (164, 20), th["text"])
        draw_text(surf, fm.current(15, bold=True), f"Собрано: {len(endings_done)} / 6", (1246, 26), (255, 222, 120), anchor="topright")

        self._cards = []
        for i, e in enumerate(ENDINGS):
            col, row = i % 3, i // 3
            r = pygame.Rect(22 + col * 412, 84 + row * 270, 402, 258)
            eid = e["id"]
            unlocked = eid in endings_done
            self._cards.append((r, eid, unlocked))
            draw_round_panel(surf, r, fill=th["panel"] if unlocked else (18, 20, 32),
                             border=(255, 216, 96) if unlocked else (66, 72, 100), radius=14, width=2, shadow=True)

            title = e["title"] if unlocked else f"Концовка №{i + 1} — ещё не открыта"
            draw_text(surf, fit_font(fm, title, 18, r.w - 24, bold=True), title, (r.x + 14, r.y + 10),
                      (255, 226, 120) if unlocked else (168, 180, 214))

            art = a.sergey.get(e["art"]) or a.sergey_big.get(e["art"])
            if art is not None:
                if unlocked:
                    im = art
                else:
                    dark_cache = getattr(self, "_dark_art_cache", None)
                    if dark_cache is None:
                        dark_cache = {}
                        self._dark_art_cache = dark_cache
                    im = dark_cache.get(art)
                    if im is None:
                        im = art.copy()
                        im.fill((66, 76, 108, 255), special_flags=pygame.BLEND_RGBA_MULT)
                        dark_cache[art] = im
                sc = min(132.0 / max(1, im.get_width()), 132.0 / max(1, im.get_height()))
                w2, h2 = max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc))
                surf.blit(get_smooth_scaled(im, (w2, h2)), (r.x + 22 + (132 - w2) // 2, r.y + 50))

            body = e["short"] if unlocked else "Неизвестная ветка реальности. Победи Сергея — и после победы выбери эту историю на экране концовок!"
            draw_text_lines(surf, fm.current(13), body, (r.x + 168, r.y + 52), r.w - 180,
                            color=(234, 240, 255) if unlocked else (158, 170, 202), line_height=19, max_lines=6)

            br = pygame.Rect(r.x + 14, r.bottom - 48, r.w - 28, 34)
            draw_round_panel(surf, br, fill=(48, 44, 24) if unlocked else (30, 34, 50), border=(255, 216, 96) if unlocked else (74, 84, 118), radius=8, width=1, shadow=False)
            draw_text(surf, fm.current(14, bold=True), "Перечитать концовку →" if unlocked else "🔒 Пока закрыто — в бой за победой!",
                      (br.centerx, br.y + 9), (255, 226, 130) if unlocked else (170, 184, 216), anchor="midtop")

        draw_round_panel(surf, (22, 632, 1236, 74), fill=th["panel"], border=th["border"], radius=10, width=1, shadow=False)
        hint_show = self.hint
        if len(endings_done) >= 6 and hint_show.startswith("Победи любого Сергея"):
            hint_show = "Все 6 концовок собраны в твоей коллекции! Кликни по любой карточке выше, чтобы перечитать её историю ещё раз."
        draw_text_lines(surf, fm.current(13), hint_show, (38, 648), 1204, color=(255, 232, 164), line_height=20, max_lines=2)
