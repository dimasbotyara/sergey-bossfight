# -*- coding: utf-8 -*-
"""Экранный оверлей шот-рулетки «Бар Пандемониум» поверх боя с Фам Суль.

Пока открыт оверлей, часы боя, Сергей и `music.song_time` стоят.
Гарантии правил:
- В бокалах ровно 3 РАЗНЫХ напитка из набора (`water` −3, `hellmouth` 1, `hellquila` 5, `hellspirytus` 9).
- Цвет жидкости, бокал, лёд и дым ВСЕГДА честные (`g['liquid']`); только этикетки запахов
  в 50% раундов перепутаны (поэтому стратегия «верить запаху» даёт ~0.667, а по цвету — 1.0).
- На этикетке запаха НЕ пишется ABV и НЕ пишется название настоящего напитка!
- Справка ABV напитков дана ВНИЗУ оверлея.
- Эффекты применяются РОВНО ОДИН РАЗ — через поток событий `round.drain_events()` ->
  `battle.handle_roulette_events(...)`.
"""
from __future__ import annotations

import math
import random

import pygame

from game.core.utils import draw_bar, draw_round_panel, draw_text, draw_text_lines, get_glow_surface
from game.data.drink_data import DRINKS
from game.game.sobriety import required_drinks
from game.game.roulette import FAMSUL_DRUNK_MAX, PLAYER_DRUNK_MAX, REFERENCE_DRINKS, SIN_CARDS, RouletteRound
from game.ui.widgets import fit_font, Button, current_theme, draw_buttons, handle_buttons


class RouletteOverlay:
    ENTER_DURATION = 0.65
    EXIT_DURATION = 0.35
    RESULT_DURATION = 2.0

    def __init__(self, app, battle, on_finish=None) -> None:
        self.app = app
        self.battle = battle
        self.on_finish = on_finish
        self.rng = random.Random()
        self.drinks_required = required_drinks(battle.sobriety) if battle is not None else 1
        self.drinks_completed = 0
        self.round = RouletteRound(
            strong_bias=battle is not None and battle.sobriety <= 35,
            rng=self.rng,
            player_drunk=battle.player_drunk if battle is not None else 0.0,
            famsul_drunk=battle.famsul_drunk if battle is not None else 0.0,
        )
        self.t = 0.0
        self.closed = False
        self.info_msg = "Выбери рюмку! Цвет жидкости — ВСЕГДА честный. А вот запаху верь только наполовину!"
        self.info_timer = 6.0
        self.result_shown_t = 0.0
        self._buttons: list[Button] = []
        self._sin_rects: list[tuple[pygame.Rect, dict]] = []
        # Три НЕперекрывающихся слота: ширина рамки 300, шаг между центрами 316 (зазор 16px!):
        self._card_centers = [452, 768, 1084]
        self._card_w = 300
        self._card_top = 156
        self._card_h = 314
        self._plank_y = 340
        # Hover-состояния (курсор над бокалом / картой греха) — для живой подсветки в draw():
        self._hovered_glass: int | None = None
        self._hovered_sin: dict | None = None
        self._ice_cache: dict[int, pygame.Surface] = {}
        self._build_buttons()

    # ------------------------------------------------------------------
    def _build_buttons(self) -> None:
        if not self.round.locked:
            ccost = self.round.change_cost()
            c_label = "Change — БЕСПЛАТНО [C]" if ccost == 0 else f"Change (+{ccost:.0f} хмеля) [C]"
            self._buttons = [
                Button((302, 484, 356, 56), c_label, self.do_change, font_size=20, button_id="roulette_change"),
                Button((814, 484, 424, 56), "LOCK IN — ПИТЬ! [Enter]", self.do_lock_in, style="primary", font_size=22, button_id="roulette_lockin"),
            ]
        else:
            self._buttons = []

    def _apply_live_events(self) -> None:
        evs = self.round.drain_events()
        if evs and self.battle is not None:
            self.battle.handle_roulette_events(evs, in_overlay=True)

    def _sync_bars_to_battle(self) -> None:
        if self.battle is not None:
            self.battle.player_drunk = max(0.0, min(100.0, self.round.player_drunk))
            self.battle.famsul_drunk = max(0.0, min(FAMSUL_DRUNK_MAX, self.round.famsul_drunk))

    def _check_drunk_death(self) -> bool:
        if self.battle is not None and self.battle.mode == "famsul" and self.round.player_drunk >= 100:
            # Смерть немедленная: нельзя сначала отрезветь за счёт следующей рюмки.
            self.battle.player_drunk = 100.0
            self.battle.player_hp = 0.0
            self.round.drain_events()
            self.battle._enter_death()
            return True
        return False

    def _next_round(self) -> None:
        old = self.round
        self.round = RouletteRound(rng=self.rng, player_drunk=old.player_drunk,
                                   famsul_drunk=old.famsul_drunk,
                                   strong_bias=self.battle is not None and self.battle.sobriety <= 35)
        # Новая стойка должна отличаться от предыдущей, а не просто перемешать её.
        previous = set(old.drink_ids())
        for _ in range(8):
            if set(self.round.drink_ids()) != previous:
                break
            self.round.deal()
        if set(self.round.drink_ids()) == previous:
            replacement = self.rng.choice([k for k in DRINKS if k not in previous])
            ids = list(self.round.drink_ids())
            ids[0] = replacement
            self.round.deal(fixed_ids=ids)
        self.round.used_sins = set(old.used_sins)
        self.t = 0.0
        self.result_shown_t = 0.0
        self.info_msg = f"Новые напитки! Выбор {self.drinks_completed + 1} из {self.drinks_required}."
        self.info_timer = 6.0
        self._build_buttons()

    def do_change(self) -> None:
        if self.closed or self.round.locked:
            return
        res = self.round.change()
        if res.get("ok"):
            self.app.sounds.play_synth("potion", volume=0.9)
            if res.get("free"):
                self.info_msg = "БЕСПЛАТНЫЙ Change! Рюмки переставлены местами (цвет и бокал едут вместе с напитком!)."
            else:
                self.info_msg = f"Платный Change: Фам Суль дунула тебе в лицо перегаром! Опьянение: {self.round.player_drunk:.0f}/100."
        else:
            self.app.sounds.play_synth("ui_error", volume=0.7)
        self.info_timer = 4.5
        if self._check_drunk_death():
            return
        self._apply_live_events()
        self._sync_bars_to_battle()
        self._build_buttons()

    def do_lock_in(self) -> None:
        if self.closed or self.round.locked:
            return
        self.round.lock_in(self.round.selected)
        self.result_shown_t = 0.0
        if self._check_drunk_death():
            return
        self._apply_live_events()
        self._sync_bars_to_battle()
        if self.battle is not None:
            self.drinks_required = max(self.drinks_required, required_drinks(self.battle.sobriety))
        self.app.sounds.play_synth("clink", volume=0.95)
        self._build_buttons()
        if self.battle is not None:
            res = self.round.last_result or {}
            self.info_msg = res.get("player_effect", "")
        self.info_timer = 8.0

    def do_sin(self, sin_id: str) -> None:
        if self.closed:
            return
        if self.round.locked:
            self.app.sounds.play_synth("ui_error", volume=0.6)
            self.info_msg = "Выбор уже зафиксирован — карты грехов применяются до Lock In!"
            self.info_timer = 3.0
            return
        res = self.round.use_sin(sin_id)
        if res.get("ok"):
            self.app.sounds.play_synth("ui_toggle", volume=0.95)
            card_em = next((c["emote"] for c in SIN_CARDS if c["id"] == sin_id), "drunk")
            # Эмоция летит в координатах ЭКРАНА (screen=False у world_space -> world_space=False!):
            self.app.emote_sys.emit([card_em], self._card_centers[self.round.selected], self._card_top + 70,
                                   count=8, speed=150, up_bias=-150, life=1.6, scale=1.05, world_space=False)
            self.info_msg = res["msg"]
        else:
            self.app.sounds.play_synth("ui_error", volume=0.7)
            self.info_msg = res.get("msg", "Грех уже использован!")
        self.info_timer = 6.0
        self._apply_live_events()
        self._sync_bars_to_battle()

    def close(self, reason: str = "done") -> None:
        if self.closed:
            return
        # Доливаем все незакрытые события раунда перед выходом:
        self._apply_live_events()
        self._sync_bars_to_battle()
        self.closed = True
        cb = self.on_finish
        self.on_finish = None
        if cb is not None:
            cb(self, reason)

    # ------------------------------------------------------------------
    def update(self, dt: float, inp) -> bool:
        if self.closed:
            return True
        self.t += dt
        self.info_timer = max(0.0, self.info_timer - dt)
        # Пока меню движется, его кликабельные области ещё не на месте.
        if self.t < self.ENTER_DURATION and not self.round.locked:
            return False

        # Мышь и горячие клавиши: карточки бокалов (156..470) и кнопки (492+) не пересекаются!
        handle_buttons(self._buttons, self.app)
        if self.closed:
            return True

        if not self.round.locked:
            for i, sc in enumerate((pygame.KSCAN_1, pygame.KSCAN_2, pygame.KSCAN_3)):
                if inp.scancode_pressed(sc):
                    self.round.select(i)
                    self.do_lock_in()
                    break
            if inp.scancode_pressed(pygame.KSCAN_LEFT):
                self.round.select((self.round.selected - 1) % 3)
            if inp.scancode_pressed(pygame.KSCAN_RIGHT):
                self.round.select((self.round.selected + 1) % 3)
            if inp.scancode_pressed(pygame.KSCAN_C):
                self.do_change()
            if inp.enter_pressed() or inp.space_pressed():
                self.do_lock_in()
            for k in range(7):
                sc_f = getattr(pygame, f"KSCAN_F{k + 1}", None)
                if sc_f is not None and inp.scancode_pressed(sc_f):
                    self.do_sin(SIN_CARDS[k]["id"])

            if not self.closed and inp.mouse_pressed(1):
                mx, my = inp.mouse_pos
                handled = False
                for i in range(3):
                    cx = self._card_centers[i]
                    card_r = pygame.Rect(cx - self._card_w // 2, self._card_top, self._card_w, self._card_h)
                    if card_r.collidepoint(mx, my):
                        self.round.select(i)
                        self.do_lock_in()
                        handled = True
                        break
                if not handled:
                    for r, sin in self._sin_rects:
                        if r.collidepoint(mx, my):
                            self.do_sin(sin["id"])
                            break

            if not self.closed and not self.round.locked:
                self.round.update(dt)
                if self._check_drunk_death():
                    return True
                self._apply_live_events()
                self._sync_bars_to_battle()
                if self.round.locked:
                    self.result_shown_t = 0.0
                    if self.battle is not None:
                        self.drinks_required = max(self.drinks_required, required_drinks(self.battle.sobriety))
                    self.app.sounds.play_synth("clink", volume=0.95)
                    self._build_buttons()
        else:
            self.result_shown_t += dt
            if self.result_shown_t >= self.RESULT_DURATION:
                self.drinks_completed += 1
                if self.battle is not None:
                    self.drinks_required = max(self.drinks_required, required_drinks(self.battle.sobriety))
                if self.drinks_completed < self.drinks_required and self.battle is not None and self.battle.state == "fight":
                    self._next_round()
                else:
                    self.close("auto_done")
                    return True

        return self.closed

    # ------------------------------------------------------------------
    def _draw_glass(self, surf: pygame.Surface, g: dict, cx: int, base_y: int, selected: bool, hovered: bool = False) -> None:
        liquid = g["liquid"]
        rim = g["rim"]
        glow = g["glow"]
        shape = g["glass"]
        t = self.t

        halo = get_glow_surface(78 if g["steam"] > 0.8 else 60, glow)
        hal = halo.copy()
        hal.set_alpha(95 if selected else (88 if hovered else 60))
        surf.blit(hal, hal.get_rect(center=(cx, base_y - 56)))

        sh = pygame.Surface((112, 26), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (10, 6, 18, 135), (0, 0, 112, 26))
        surf.blit(sh, (cx - 56, base_y - 7))

        if shape == "tumbler":
            gw, gh, topr = 86, 112, 38
        elif shape == "shot":
            gw, gh, topr = 74, 96, 33
        elif shape == "glencairn":
            gw, gh, topr = 80, 116, 28
        else:  # flask_shot
            gw, gh, topr = 64, 134, 28

        bot_y = base_y
        top_y = bot_y - gh
        if shape == "glencairn":
            body_poly = [
                (cx - topr - 4, top_y), (cx - gw // 2 - 6, top_y + 30),
                (cx - gw // 2, bot_y - 22), (cx - gw // 2 + 8, bot_y),
                (cx + gw // 2 - 8, bot_y), (cx + gw // 2, bot_y - 22),
                (cx + gw // 2 + 6, top_y + 30), (cx + topr + 4, top_y),
            ]
        else:
            body_poly = [
                (cx - gw // 2 - 2, top_y), (cx - gw // 2 + 4, bot_y),
                (cx + gw // 2 - 4, bot_y), (cx + gw // 2 + 2, top_y),
            ]

        # Раньше тут создавалась ПОЛНОЭКРАННАЯ поверхность на каждый бокал каждый кадр —
        # теперь маленькая по bbox стакана (быстрее и без мусора в GC):
        _xs = [p[0] for p in body_poly]; _ys = [p[1] for p in body_poly]
        _x0, _y0 = int(min(_xs)) - 4, int(min(_ys)) - 4
        glass_bg = pygame.Surface((int(max(_xs)) - _x0 + 5, int(max(_ys)) - _y0 + 5), pygame.SRCALPHA)
        pygame.draw.polygon(glass_bg, (205, 225, 248, 52), [(x - _x0, y - _y0) for x, y in body_poly])
        surf.blit(glass_bg, (_x0, _y0))

        pre_drunk = bool(g.get("pre_drunk"))
        lvl_frac = 0.0 if pre_drunk else 0.80
        if lvl_frac > 0:
            ly = top_y + gh * (1.0 - lvl_frac)
            top_half = (gw // 2 + 2) * 0.92
            bot_half = (gw // 2) - 5
            k = (ly - top_y) / float(gh)
            lx_half = top_half + (bot_half - top_half) * k
            lpts = [(cx - lx_half, ly), (cx + lx_half, ly), (cx + bot_half - 1, bot_y - 4), (cx - bot_half + 1, bot_y - 4)]
            # Тоже маленькая поверхность по bbox жидкости вместо полноэкранной:
            _lx0, _ly0 = int(min(p[0] for p in lpts)) - 4, int(min(p[1] for p in lpts)) - 8
            lsurf = pygame.Surface((int(max(p[0] for p in lpts)) - _lx0 + 5, int(max(p[1] for p in lpts)) - _ly0 + 5), pygame.SRCALPHA)
            lc = tuple(int(c) for c in liquid)
            lcol_a = (*lc, 235) if sum(lc) < 330 else (*lc, 220)
            pygame.draw.polygon(lsurf, lcol_a, [(x - _lx0, y - _ly0) for x, y in lpts])
            pygame.draw.ellipse(lsurf, rim, (int(cx - lx_half) - _lx0, int(ly - 5) - _ly0, int(lx_half * 2), 11))
            surf.blit(lsurf, (_lx0, _ly0))

            if g.get("ice") and not pre_drunk:
                for dx, dy, rot in ((-13, 30, -12), (12, 36, 18), (0, 58, 8)):
                    # Кубики льда кэшируем по углу поворота (раньше создавались каждый кадр):
                    ice = self._ice_cache.get(rot)
                    if ice is None:
                        ice0 = pygame.Surface((24, 24), pygame.SRCALPHA)
                        pygame.draw.rect(ice0, (238, 252, 255, 185), (2, 2, 20, 20), border_radius=5)
                        pygame.draw.rect(ice0, (255, 255, 255, 235), (2, 2, 20, 20), width=2, border_radius=5)
                        ice = self._ice_cache[rot] = pygame.transform.rotate(ice0, rot)
                    surf.blit(ice, ice.get_rect(center=(cx + dx, int(ly + dy))))

        steam_power = float(g.get("steam", 0.0))
        if steam_power > 0.3 and not pre_drunk:
            for i in range(5):
                phase = (t * 0.55 + i * 0.21) % 1.0
                sy = top_y - 8 - phase * 54
                sx = cx + math.sin(phase * 7.0 + i * 2.3) * (8 + phase * 16)
                rr = int(6 + phase * 10)
                p = pygame.Surface((rr * 4, rr * 4), pygame.SRCALPHA)
                pygame.draw.circle(p, (176, 92, 255, int(95 * (1.0 - phase))), (rr * 2, rr * 2), rr)
                surf.blit(p, p.get_rect(center=(int(sx), int(sy))))

        pygame.draw.polygon(surf, (222, 238, 255), body_poly, width=3)
        pygame.draw.ellipse(surf, (245, 252, 255), (cx - gw // 2 - 3, top_y - 5, gw + 6, 12), width=3)
        pygame.draw.line(surf, (255, 255, 255), (cx - gw // 2 + 10, top_y + 14), (cx - gw // 2 + 13, bot_y - 16), 3)
        pygame.draw.line(surf, (160, 185, 220), (cx - gw // 2 + 8, bot_y - 3), (cx + gw // 2 - 8, bot_y - 3), 3)

        if pre_drunk:
            draw_text(surf, self.app.fonts.current(15, bold=True), "ПУСТО!", (cx, top_y + 44), (255, 215, 110), anchor="center", outline=3)

    # ------------------------------------------------------------------
    def _visual_offset(self, height: int) -> int:
        if self.round.locked and self.result_shown_t >= self.RESULT_DURATION - self.EXIT_DURATION:
            p = min(1.0, (self.result_shown_t - (self.RESULT_DURATION - self.EXIT_DURATION)) / self.EXIT_DURATION)
            return -round(height * p * p)
        if self.t < self.ENTER_DURATION:
            p = max(0.0, self.t / self.ENTER_DURATION)
            # Ease-out-back: лёгкий отскок ниже конечного положения.
            q = p - 1.0
            eased = 1.0 + 1.65 * q ** 3 + 0.65 * q ** 2
            return round(-height * (1.0 - eased))
        return 0

    def draw(self, surf: pygame.Surface) -> None:
        offset = self._visual_offset(surf.get_height())
        if offset == 0:
            self._draw_content(surf)
        else:
            layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            self._draw_content(layer)
            surf.blit(layer, (0, offset))

    def _draw_content(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        sw, sh = surf.get_width(), surf.get_height()
        mx, my = self.app.input.mouse_pos

        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((24, 10, 38, 222))
        surf.blit(veil, (0, 0))

        # Шапка:
        bar_header = pygame.Rect(16, 10, sw - 32, 70)
        draw_round_panel(surf, bar_header, fill=(44, 20, 66), border=(236, 110, 186), radius=14, width=3, shadow=True)
        draw_text(surf, self.app.fonts.current(26, bold=True), "ШОТ-РУЛЕТКА БОГИНИ ПАНДЕМОНИУМ", (bar_header.x + 22, 18), (255, 214, 110))
        draw_text(surf, self.app.fonts.current(14), f"Выбор {self.drinks_completed + 1} из {self.drinks_required} · ты пьёшь одну рюмку, Фам Суль — остальные!", (bar_header.x + 24, 52), (236, 224, 255))
        t_col = (120, 245, 150) if self.round.time_left > 10 else (255, 92, 92)
        draw_text(surf, self.app.fonts.current(22, bold=True), f"Таймер: {max(0, int(math.ceil(self.round.time_left)))}с", (bar_header.right - 22, 18), t_col, anchor="topright")
        draw_text(surf, self.app.fonts.current(13), "Клик / 1–3 — пить · C — перемешать · F1–F7 — грехи", (bar_header.right - 22, 52), (210, 200, 240), anchor="topright")

        # Левая боковая панель шкал (без ABV — ABV только в самом низу экрана!):
        left_panel = pygame.Rect(14, 88, 248, 486)
        draw_round_panel(surf, left_panel, fill=th["panel"], border=(186, 110, 226), radius=14, width=2, shadow=True)
        y = left_panel.y + 12
        draw_text(surf, self.app.fonts.current(16, bold=True), "Шкала Фам Суль (0–40)", (left_panel.x + 14, y), (255, 172, 226))
        draw_bar(surf, (left_panel.x + 14, y + 28, left_panel.w - 28, 22), self.round.famsul_drunk / FAMSUL_DRUNK_MAX, (216, 74, 196), (44, 22, 52), border=(255, 170, 240))
        draw_text(surf, self.app.fonts.current(16, bold=True), f"{self.round.famsul_drunk:.1f} / 40", (left_panel.centerx, y + 64), (255, 230, 250), anchor="center")
        draw_text_lines(surf, self.app.fonts.current(12), "Переполнение 40/40 оглушает и бьёт ТОЛЬКО Сергея. Тебе от перегара Фам Суль ничего не будет!", (left_panel.x + 14, y + 84), left_panel.w - 28, color=(232, 210, 250), line_height=15, max_lines=4)

        y = y + 162
        pygame.draw.line(surf, (90, 68, 120), (left_panel.x + 12, y), (left_panel.right - 12, y), 2)
        draw_text(surf, self.app.fonts.current(17, bold=True), "Твоя трезвость", (left_panel.x + 14, y + 10), (130, 228, 255))
        draw_bar(surf, (left_panel.x + 14, y + 38, left_panel.w - 28, 22), (100 - self.round.player_drunk) / PLAYER_DRUNK_MAX, (110, 190, 255), (24, 34, 50), border=(170, 235, 255))
        draw_text(surf, self.app.fonts.current(16, bold=True), f"Трезвость: {math.ceil(100 - self.round.player_drunk)}%", (left_panel.centerx, y + 74), (220, 246, 255), anchor="center")
        draw_text_lines(surf, self.app.fonts.current(12), "Ледяная вода лечит и восстанавливает трезвость на 9%.", (left_panel.x + 14, y + 92), left_panel.w - 28, color=(210, 228, 246), line_height=15, max_lines=4)

        # Маленькая стоящая Фам Суль внизу левой панели + эмоция состояния:
        fam_surf = self.app.assets.famsul_battle_surface(self.t)
        if fam_surf is not None:
            fs = pygame.transform.smoothscale(fam_surf, (82, int(82 * fam_surf.get_height() / fam_surf.get_width())))
            surf.blit(fs, fs.get_rect(midbottom=(left_panel.centerx - 36, left_panel.bottom - 8)))
        em_name = "SOshocked" if self.round.famsul_drunk >= 32 else ("kiss" if self.round.famsul_drunk >= 20 else "drunk")
        em = self.app.assets.emote_surf(em_name, 2)
        surf.blit(em, em.get_rect(midbottom=(left_panel.centerx + 40, left_panel.bottom - 46)))

        # Центральная барная стойка и 3 неперекрывающиеся рамки бокалов:
        counter_r = pygame.Rect(272, 88, 992, 486)
        draw_round_panel(surf, counter_r, fill=(52, 26, 48), border=(210, 118, 166), radius=16, width=2, shadow=True)

        msg_r = pygame.Rect(counter_r.x + 14, counter_r.y + 10, counter_r.w - 28, 48)
        draw_round_panel(surf, msg_r, fill=(32, 16, 36), border=(130, 80, 130), radius=9, width=1, shadow=False)

        # 1) Фоны слотов бокалов (+ HOVER: бокал под курсором светится и чуть приподнимается):
        self._hovered_glass = None
        for i in range(3):
            _cx0 = self._card_centers[i]
            _box0 = pygame.Rect(_cx0 - self._card_w // 2, self._card_top, self._card_w, self._card_h)
            if not self.round.locked and _box0.collidepoint(mx, my):
                self._hovered_glass = i
        for i in range(3):
            cx = self._card_centers[i]
            sel = (self.round.selected == i)
            hov = (self._hovered_glass == i)
            slot_box = pygame.Rect(cx - self._card_w // 2, self._card_top, self._card_w, self._card_h)
            if sel and not self.round.locked:
                _fill, _border, _bw = (66, 32, 72), (255, 216, 96), 3
            elif hov:
                _fill, _border, _bw = (94, 50, 110), (255, 190, 230), 3
            else:
                _fill, _border, _bw = (40, 22, 48), (108, 72, 126), 2
            draw_round_panel(surf, slot_box, fill=_fill, border=_border, radius=14, width=_bw, shadow=False)

        # 2) Деревянная столешница под бокалами (поверх фонов слотов, ПОД бокалами):
        plank_y = self._plank_y
        pygame.draw.rect(surf, (104, 58, 36), (counter_r.x + 12, plank_y, counter_r.w - 24, 46), border_radius=7)
        pygame.draw.rect(surf, (136, 82, 50), (counter_r.x + 12, plank_y, counter_r.w - 24, 10), border_radius=5)
        for py in (plank_y + 18, plank_y + 32):
            pygame.draw.line(surf, (76, 42, 26), (counter_r.x + 16, py), (counter_r.right - 16, py), 2)

        # 3) Бокалы, подписи и этикетки запахов:
        for i, g in enumerate(self.round.glasses):
            cx = self._card_centers[i]
            sel = (self.round.selected == i)
            slot_box = pygame.Rect(cx - self._card_w // 2, self._card_top, self._card_w, self._card_h)

            hov_g = (self._hovered_glass == i)
            tag_col = (255, 230, 120) if sel else ((255, 200, 240) if hov_g else (220, 205, 235))
            tag = f"Рюмка №{i + 1}" + (" — ВЫБРАНА!" if sel and not self.round.locked else (" — ТВОЯ РЮМКА" if sel else ("  · клик — пить!" if hov_g else "  (клик — пить)")))
            draw_text(surf, self.app.fonts.current(15, bold=True), tag, (cx, slot_box.y + 7), tag_col, anchor="center")

            if i in self.round.revealed_abv:
                draw_text(surf, self.app.fonts.current(14, bold=True), f"ГОРДЫНЯ: ABV = {g['abv']}", (cx, slot_box.y + 28), (120, 255, 150), anchor="center", outline=2)
            if i in self.round.marked_danger:
                draw_round_panel(surf, (cx - 112, slot_box.y + 47, 224, 22), fill=(150, 26, 40), border=(255, 160, 140), radius=6, width=1, shadow=False)
                draw_text(surf, self.app.fonts.current(12, bold=True), "ЗАВИСТЬ: ЗДЕСЬ САМАЯ КРЕПКАЯ!", (cx, slot_box.y + 51), (255, 255, 255), anchor="center")

            # Hover-«приподнимание» бокала под курсором на 10px:
            base_y = plank_y + 34 - (10 if hov_g else 0)
            self._draw_glass(surf, g, cx, base_y, sel, hovered=hov_g)

            # Бумажная этикетка ПОД столешницей: ДО Lock In — ТОЛЬКО запах (без имени и ABV); ПОСЛЕ Lock In — ТОЛЬКО имя и ABV!
            lab_r = pygame.Rect(cx - 138, plank_y + 54, 276, 78)
            draw_round_panel(surf, lab_r, fill=(244, 234, 206), border=(186, 156, 96), radius=8, width=2, shadow=True)
            if self.round.locked:
                name_real = DRINKS[g["drink_id"]]["name"]
                col_name = (46, 96, 36) if g["abv"] < 0 else (112, 34, 82)
                draw_text(surf, fit_font(self.app.fonts, name_real, 16, lab_r.w - 20, bold=True), name_real, (lab_r.x + 10, lab_r.y + 12), col_name)
                abv_s = f"{g['abv']} ABV"
                draw_text(surf, fit_font(self.app.fonts, abv_s, 18, lab_r.w - 20, bold=True), abv_s, (lab_r.x + 10, lab_r.y + 40), (36, 28, 44))
            else:
                hdr = "ЭТИКЕТКА ЗАПАХА (подсказка):"
                draw_text(surf, fit_font(self.app.fonts, hdr, 11, lab_r.w - 18, bold=True), hdr, (lab_r.x + 9, lab_r.y + 5), (110, 44, 110))
                draw_text_lines(surf, self.app.fonts.current(11), g["smell_text"], (lab_r.x + 9, lab_r.y + 23), lab_r.w - 18,
                                color=(46, 32, 34), line_height=14, max_lines=4)

        # Сообщение в msg_r (или всплывающая карта греха при наведении — рисуем ниже, после цикла карточек грехов):
        draw_text_lines(surf, self.app.fonts.current(14), self.info_msg, (msg_r.x + 12, msg_r.y + 6), msg_r.w - 24, color=(255, 240, 210), line_height=18, max_lines=2)

        # Нижняя часть стойки: кнопки ДО Lock In, итоги ПОСЛЕ Lock In (не перекрывают бокалы!):
        if self.round.locked:
            res = self.round.last_result or {}
            rr_box = pygame.Rect(counter_r.x + 16, 480, counter_r.w - 32, 86)
            draw_round_panel(surf, rr_box, fill=(30, 18, 44), border=(255, 180, 90), radius=12, width=2, shadow=True)
            if res.get("overflow"):
                title, col = "ПЕРЕПОЛНЕНИЕ ФАМ СУЛЬ (40/40)! СЕРГЕЮ ХАНА!", (255, 132, 224)
            elif res.get("good_for_player"):
                title, col = "Отличный выбор — минимальная крепость!", (130, 255, 155)
            else:
                title, col = "Попался на крепком! Хмель стучит в висках.", (255, 156, 120)
            draw_text(surf, self.app.fonts.current(18, bold=True), title, (rr_box.x + 16, rr_box.y + 8), col)
            draw_text(surf, self.app.fonts.current(13), res.get("player_effect", ""), (rr_box.x + 16, rr_box.y + 33), (238, 232, 255))
            fd = res.get("famsul_details", [])
            ftxt = "Фам Суль допила: " + ", ".join(f"{DRINKS[f['drink_id']]['name']} ({f['abv']})" for f in fd) if fd else "Фам Суль уже всё допила раньше!"
            draw_text(surf, self.app.fonts.current(12), ftxt[:86], (rr_box.x + 16, rr_box.y + 56), (255, 190, 238))


        # Панель 7 карт грехов (внизу над справкой ABV):
        hovered_sin = None
        self._sin_rects = []
        card_w, card_h, gap = 172, 84, 6
        total_w = 7 * card_w + 6 * gap
        start_x = (sw - total_w) // 2
        y0 = 580
        for k, sin in enumerate(SIN_CARDS):
            r = pygame.Rect(start_x + k * (card_w + gap), y0, card_w, card_h)
            self._sin_rects.append((r, sin))
            used = sin["id"] in self.round.used_sins
            hov = r.collidepoint(mx, my) and not used and not self.round.locked
            if hov:
                hovered_sin = sin
            col = sin["color"] if not used else (92, 88, 104)
            # Hover: карта приподнимается на 4px и светлеет (хитбокс остаётся исходный rect!):
            rd = r.move(0, -4) if hov else r
            _fill = (92, 64, 132) if hov else ((36, 30, 54) if not used else (24, 22, 34))
            draw_round_panel(surf, rd, fill=_fill, border=col, radius=9, width=3 if hov else (2 if not used else 1), shadow=hov)
            pygame.draw.rect(surf, col, (rd.x + 3, rd.y + 3, rd.w - 6, 22), border_radius=6)
            lbl_sin = f"{sin['num']}. {sin['name']}"
            draw_text(surf, fit_font(self.app.fonts, lbl_sin, 12, rd.w - 48, bold=True), lbl_sin, (rd.x + 8, rd.y + 6), (22, 18, 30))
            em = self.app.assets.emote_surf(sin["emote"], 1)
            # Смайлик греха живёт на цветной шапке справа в светлой круглой подложке — НЕ в полосе текста описания!
            ecx, ecy = rd.right - 17, rd.y + 14
            pygame.draw.circle(surf, (244, 242, 250), (ecx, ecy), 11)
            if em is not None:
                em2 = pygame.transform.smoothscale(em, (16, 16)) if em.get_width() != 16 else em
                surf.blit(em2, em2.get_rect(center=(ecx, ecy)))
            draw_text_lines(surf, self.app.fonts.current(11), sin["short"], (rd.x + 7, rd.y + 28), rd.w - 14,
                            color=(255, 244, 255) if hov else ((230, 228, 245) if not used else (150, 146, 165)), line_height=14, max_lines=3)
            if used:
                veil_c = pygame.Surface((rd.w - 6, rd.h - 26), pygame.SRCALPHA)
                veil_c.fill((18, 14, 30, 182))
                surf.blit(veil_c, (rd.x + 3, rd.y + 25))
                draw_round_panel(surf, (rd.centerx - 50, rd.centery - 11, 100, 24), fill=(54, 24, 40), border=(255, 110, 110), radius=8, width=1, shadow=False)
                draw_text(surf, self.app.fonts.current(11, bold=True), "УЖЕ БЫЛО", (rd.centerx, rd.centery + 1), (255, 142, 142), anchor="center")
        self._hovered_sin = hovered_sin

        if hovered_sin is not None and not self.round.locked:
            draw_round_panel(surf, msg_r, fill=(26, 14, 34), border=hovered_sin["color"], radius=9, width=2, shadow=False)
            draw_text(surf, self.app.fonts.current(12, bold=True), f"Грех «{hovered_sin['name']}» ([F{hovered_sin['num']}] или клик) — раз за раунд:", (msg_r.x + 10, msg_r.y + 4), hovered_sin["color"])
            draw_text_lines(surf, self.app.fonts.current(12), hovered_sin["desc"], (msg_r.x + 10, msg_r.y + 22), msg_r.w - 20, color=(248, 244, 255), line_height=16, max_lines=2)

        # ЕДИНСТВЕННАЯ справка ABV — строго В САМОМ НИЗУ оверлея, одной широкой строкой:
        ref_bar = pygame.Rect(16, 670, sw - 32, 44)
        draw_round_panel(surf, ref_bar, fill=(26, 20, 42), border=(176, 140, 220), radius=10, width=2, shadow=True)
        # Две строки по пять позиций: все напитки и их честные цвета видны сразу.
        cols = 5
        cell_w = (ref_bar.w - 20) // cols
        for i, did in enumerate(REFERENCE_DRINKS):
            d = DRINKS[did]
            x = ref_bar.x + 10 + (i % cols) * cell_w
            y = ref_bar.y + 2 + (i // cols) * 20
            pygame.draw.circle(surf, d["liquid"], (x + 6, y + 9), 6)
            pygame.draw.circle(surf, d["rim"], (x + 6, y + 9), 6, 1)
            label = f"{d['name']}: {d['abv']} ABV"
            draw_text(surf, fit_font(self.app.fonts, label, 12, cell_w - 22, bold=True),
                      label, (x + 17, y + 2), (240, 244, 255))

        draw_buttons(surf, self._buttons, self.app)
        if not self.round.locked:
            draw_text(surf, self.app.fonts.current(13), "Клик по рюмке — выпить. Стрелки и Enter тоже работают; внизу — памятка крепости!",
                      (counter_r.centerx, 561), (248, 240, 255), anchor="center")
