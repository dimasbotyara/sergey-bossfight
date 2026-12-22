# -*- coding: utf-8 -*-
"""Главное меню «Сергей Боссфайт».

Музыка: строго `Sketchbook 2024-08-01_EXTENDED.ogg` через `music.start_menu_music()` — здесь, в настройках,
музеях и интро; меняется на трек босса ТОЛЬКО при входе в сам бой.
Секреты меню:
  * 20 кликов по стоящему Сергею (`menu_sergey_pokes`) -> `poke_20`;
  * печатание фирменного слова «окакъ» (скан-коды клавиш О-К-А-К-Ъ или англ. O-K-A-K-'[' — любая раскладка!) -> `okak_secret`.
"""
from __future__ import annotations

import math
import random

import pygame

from game.core.config import MODE_ANYA, MODE_FAMSUL, DIFFICULTIES, DIFFICULTY_LABELS, difficulty_preset
from game.data.codex_data import CODEX_LIST
from game.data.achievements import ACHIEVEMENT_DEFS
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, format_clock
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons
from game.scenes.common import BaseScene, draw_bg
from game.ui.difficulty import DifficultyOverlay

SERGEY_POKE_STEMS = (
    "areyouserious", "shocked", "chill2", "nerd", "tryingnottolaugh",
    "sybau-shutyourbitchassup", "burgers", "ohhiunderstanditnow", "lasers",
)

POKE_PHRASES = (
    "А ты лох пузатый!",
    "окакъ",
    "Ты чего меня тыкаешь, король нейронки?!",
    "Да не кликай по мне мышкой!",
    "Я сейчас Аню позову, честно!",
    "нейронка не заменит родителей",
    "ты хоть раз видел что бы с этой шутки хоть кто то смеяйца",
    "Чо за хуйня ебаня...",
)


def fit_font_menu(fm, text: str, size: int, max_w: int, bold: bool = False):
    from game.ui.widgets import fit_font
    return fit_font(fm, text, size, max_w, bold=bold)


class MainMenuScene(BaseScene):
    name = "main_menu"

    def __init__(self, app) -> None:
        super().__init__(app, title="", on_back=None)
        self.esc_to_back = False
        self.rng = random.Random()
        self.difficulty_overlay = None
        self.tutorial_prompt = not app.settings.get("tutorial_completed", False) and not app._tutorial_prompt_seen
        if self.tutorial_prompt:
            app._tutorial_prompt_seen = True
        self.tutorial_yes = Button((410, 415, 210, 50), "Да, начать!", self.accept_tutorial, style="primary", button_id="tutorial_yes")
        self.tutorial_no = Button((660, 415, 210, 50), "Нет, позже", self.dismiss_tutorial, style="dark", button_id="tutorial_no")

        # Кнопки старта боссов (ведут в сюжетное интро с 3 вариантами ответа на Sketchbook!):
        self.play_anya_btn = Button((30, 270, 312, 46), "Играть: Сергей + Аня!", self.start_anya_story,
                                    style="primary", font_size=18, button_id="play_anya")
        self.play_famsul_btn = Button((372, 270, 312, 46), "Играть: Сергей + Фам Суль!", self.start_famsul_story,
                                      style="accent", font_size=17, button_id="play_famsul")

        items = [
            (f"Кодекс атак Сергея ({len(CODEX_LIST)})", "codex"),
            (f"Достижения ({len(ACHIEVEMENT_DEFS)})", "achievements"),
            ("Музей Сергея (17 стикеров)", "sergey"),
            ("Музей курсоров (220)", "cursors"),
            ("Галерея концовок (6)", "endings"),
            ("Практика дропов музыки", "practice"),
            ("Статистика и рекорды", "stats"),
            ("Настройки и управление", "settings"),
            ("Как играть и правила", "help"),
            ("Обучение с Сергеем", "tutorial"),
        ]
        self.menu_items = items
        self.grid_buttons: list[Button] = []
        for idx, (label, key) in enumerate(items):
            col = idx % 2
            row = idx // 2
            bx = 20 + col * 342
            by = 334 + row * 54
            style = "normal"
            width = 674 if idx == len(items) - 1 and len(items) % 2 else 332
            b = Button((bx, by, width, 48), label, lambda k=key: self.open_section(k),
                       style=style, font_size=16, button_id=f"menu_{key}")
            self.grid_buttons.append(b)

        self.difficulty_btn = Button((732, 606, 512, 48), "", self.toggle_difficulty, style="dark", font_size=15, button_id="quick_diff")
        self.all_buttons = [self.play_anya_btn, self.play_famsul_btn] + self.grid_buttons + [self.difficulty_btn]

        # Большой кликабельный Сергей на правом постаменте:
        self.sergey_stem = "areyouserious"
        self.poke_flash = 0.0
        self.poke_bubble = "ты не выиграешь эту игру из-за своего поведения"
        self.poke_rect = pygame.Rect(882, 268, 212, 260)
        # Секрет «окакъ»: последовательность скан-кодов О, К, А, К, Ъ (работает и на «Цфыв», и на «ЦФЫВ»/EN раскладках!):
        self.okak_target = (
            pygame.KSCAN_O,
            pygame.KSCAN_K,
            pygame.KSCAN_A,
            pygame.KSCAN_K,
            pygame.KSCAN_RIGHTBRACKET,
        )
        self.okak_seq: list[int] = []
        self.okak_banner_t = 0.0
        self.difficulty_btn.text = "Сложность: " + DIFFICULTY_LABELS.get(app.settings.get("difficulty"), DIFFICULTY_LABELS["normal"])

    # ------------------------------------------------------------------
    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def start_anya_story(self) -> None:
        self.app.start_battle(MODE_ANYA)

    def start_famsul_story(self) -> None:
        self.app.start_battle(MODE_FAMSUL)

    def start_mode(self, mode: str) -> None:
        """Удобный метод для тестов и кнопок — запускает сюжетный путь выбранного режима."""
        self.app.start_story(mode)

    def accept_tutorial(self) -> None:
        self.tutorial_prompt = False
        self.app.start_tutorial()

    def dismiss_tutorial(self) -> None:
        self.tutorial_prompt = False

    def open_section(self, key: str) -> None:
        if key == "tutorial":
            self.app.start_tutorial()
        else:
            self.app.open_section(key)

    def toggle_difficulty(self) -> None:
        self.difficulty_overlay = DifficultyOverlay(self.app)

    # ------------------------------------------------------------------
    def poke_sergey(self) -> None:
        self.app.profile.add_stat("menu_sergey_pokes", 1, save=False)
        pokes = int(self.app.profile.stat("menu_sergey_pokes"))
        self.app.achievements.give_progress("poke_20", min(20, pokes))
        self.app.profile.save()
        self.sergey_stem = self.rng.choice(SERGEY_POKE_STEMS)
        self.poke_bubble = POKE_PHRASES[pokes % len(POKE_PHRASES)] if pokes < 3 else self.rng.choice(POKE_PHRASES)
        self.poke_flash = 1.0
        self.app.sounds.play_synth("voice_a" if pokes % 2 else "voice_b", volume=0.75, cooldown=0.06)
        self.app.sounds.play_meme("correct" if pokes % 4 == 0 else "roblox-death-sound_1", volume=0.45, cooldown=1.2)
        self.app.emote_sys.emit(["wink", "showingtongue", "clown", "SOshocked"], self.poke_rect.centerx, self.poke_rect.y + 40,
                               count=12, spread_x=50, speed=220, up_bias=-160, life=1.9, scale=1.0, world_space=False)

    def _check_okak_typing(self, inp) -> None:
        for key, sc, uni in list(getattr(inp, "key_presses", [])):
            # Physical keys for Russian ОКАКЪ and Latin OKAK].
            self.okak_seq.append(int(sc or key))
            self.okak_seq = self.okak_seq[-5:]
            ru = (pygame.KSCAN_J, pygame.KSCAN_R, pygame.KSCAN_F, pygame.KSCAN_R, pygame.KSCAN_RIGHTBRACKET)
            if tuple(self.okak_seq) in (self.okak_target, ru):
                self.trigger_okak_secret()
                self.okak_seq.clear()
                break

    def trigger_okak_secret(self) -> None:
        self.app.achievements.grant("okak_secret")
        self.okak_banner_t = 5.0
        self.poke_bubble = "окакъ"
        self.sergey_stem = "nerd"
        self.app.sounds.play_meme("smekhuiatina", volume=0.85, cooldown=0.5)
        self.app.emote_sys.emit_burst(["nerd", "yay", "wink", "drunk"], 640, 320, count=36, radius_speed=340, life=2.2, scale=1.1, screen=True)

    # ------------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.poke_flash = max(0.0, self.poke_flash - dt * 2.5)
        self.okak_banner_t = max(0.0, self.okak_banner_t - dt)

        if self.tutorial_prompt:
            handle_buttons([self.tutorial_yes, self.tutorial_no], self.app)
            if inp.esc_pressed():
                self.dismiss_tutorial()
            return
        if self.difficulty_overlay is not None:
            self.difficulty_overlay.update(inp)
            if self.difficulty_overlay.closed:
                self.difficulty_overlay = None
                self.difficulty_btn.text = "Сложность: " + DIFFICULTY_LABELS[self.app.settings.get("difficulty", "normal")]
            return

        # Клики по кнопкам:
        handle_buttons(self.all_buttons, self.app)

        # Клик по Сергею — тычка! (не при клике по кнопкам, т.к. `poke_rect` в отдельном правом поле):
        if inp.mouse_pressed(1) and self.poke_rect.collidepoint(inp.mouse_pos):
            self.poke_sergey()

        self._check_okak_typing(inp)

        # Мягкое переключение стикера Сергея в меню раз в ~5 секунд, если его не тыкали:
        if int(self.time * 0.2) != int((self.time - dt) * 0.2) and self.poke_flash <= 0:
            self.sergey_stem = self.rng.choice(("chill2", "areyouserious", "tryingnottolaugh", "withisraelflagsonbg", "burgers"))

        if self.app.cursor_ctrl is not None:
            self.app.cursor_ctrl.hover_button = any(b.contains(inp.mouse_pos) for b in self.all_buttons) or self.poke_rect.collidepoint(inp.mouse_pos)

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        # Верхняя шапка с логотипом (высотой 92px: y=12..104):
        draw_round_panel(surf, (18, 12, 1244, 92), fill=th["panel"], border=th["accent"], radius=16, width=3, shadow=True)
        draw_text(surf, fm.get("pixeloid_bold", 44), "СЕРГЕЙ БОССФАЙТ", (44, 22), (255, 230, 112), shadow=True)
        draw_text(surf, fm.current(14), "Ты — димас ботяра (140 HP, 100 маны). Два босса в одном — Сергей! Бей маной, отражай снаряды, не трогай компаньонок.",
                  (46, 76), (218, 232, 255))
        draw_text(surf, fm.current(13, bold=True), "Музыка меню/музеев/интро: Sketchbook", (1244, 24), (255, 176, 226), anchor="topright")
        boss_hp = difficulty_preset(self.app.settings.get("difficulty", "normal"))["boss_hp"]
        draw_text(surf, fm.current(13), f"Босс на арене: HP Сергея {boss_hp}! Выбери свой режим:", (1244, 54), (195, 214, 245), anchor="topright")

        # Сначала ВСЕ панели (сетка слева x=14..700, правая панель Сергея x=710..1268), потом тексты/спрайты и в конце кнопки!
        left_panel = pygame.Rect(14, 112, 686, 580)
        draw_round_panel(surf, left_panel, fill=th["bg"], border=th["border"], radius=16, width=1, shadow=True)
        rp = pygame.Rect(710, 112, 556, 580)
        draw_round_panel(surf, rp, fill=th["panel"], border=th["accent2"], radius=18, width=3, shadow=True)

        # Две компактные карточки режимов: y=114..320, кнопки старта будут нарисованы внизу на y=270..316 ПОВЕРХ панелей!
        cards = [
            (pygame.Rect(20, 118, 332, 202), "Сергей + Аня", "«Светлячки в небе»", MODE_ANYA, (255, 160, 210)),
            (pygame.Rect(362, 118, 332, 202), "Сергей + Фам Суль", "DEMON'S-SHOT · 126 BPM", MODE_FAMSUL, (236, 118, 224)),
        ]
        for r, title, sub, mode, col in cards:
            hov = r.collidepoint(self.app.input.mouse_pos)
            draw_round_panel(surf, r, fill=th["panel_hover"] if hov else th["panel"], border=col, radius=14, width=2, shadow=True)
            draw_text(surf, fit_font_menu(fm, title, 19, r.w - 20, bold=True), title, (r.centerx, r.y + 8), col, anchor="midtop")
            draw_text(surf, fm.current(12, bold=True), sub, (r.centerx, r.y + 33), (245, 238, 255), anchor="midtop")

            # Фигурки в строго ограниченной полосе y = r.y+52 .. r.y+146 (высотой не более 90px), чтобы не налезать ни на заголовок, ни на кнопку!
            band_bottom = r.y + 148
            if mode == MODE_ANYA:
                sim = a.sergey.get("areyouserious")
                cim = a.anya_battle or a.anya_cut
            else:
                sim = a.sergey.get("tryingnottolaugh")
                cim = a.famsul_sprite_frame(self.time)
            if sim is not None:
                sc = min(76.0 / max(1, sim.get_width()), 90.0 / max(1, sim.get_height()))
                sw, sh = max(1, int(sim.get_width() * sc)), max(1, int(sim.get_height() * sc))
                surf.blit(pygame.transform.smoothscale(sim, (sw, sh)), (r.centerx - 46 - sw // 2, band_bottom - sh))
            if cim is not None:
                sc = min(72.0 / max(1, cim.get_width()), 90.0 / max(1, cim.get_height()))
                cw, ch = max(1, int(cim.get_width() * sc)), max(1, int(cim.get_height() * sc))
                surf.blit(pygame.transform.smoothscale(cim, (cw, ch)), (r.centerx + 48 - cw // 2, band_bottom - ch))

        # Правая панель — Сергей, которого можно тыкать, его цитата и счётчики:
        draw_text(surf, fit_font_menu(fm, "Сергей — босс (тыкай по нему мышкой!)", 20, rp.w - 28, bold=True), "Сергей — босс (тыкай по нему мышкой!)", (rp.centerx, rp.y + 12), (255, 170, 190), anchor="midtop")

        # Пузырь фразы: y=150..246 (96px), только цитата, без наложения подписи внутри пузыря:
        bub = pygame.Rect(rp.x + 24, 150, rp.w - 48, 94)
        draw_round_panel(surf, bub, fill=(20, 24, 40), border=(255, 118, 148), radius=14, width=2, shadow=False)
        draw_text_lines(surf, fit_font_menu(fm, f"«{self.poke_bubble}»", 17, bub.w - 32, bold=True),
                        f"«{self.poke_bubble}»", (bub.x + 16, bub.y + 12), bub.w - 32,
                        color=(250, 244, 255), line_height=23, max_lines=3)

        # Травяной эллипс под Сергеем (рисуем ДО самого стикера, стикер стоит на траве):
        grass_oval = pygame.Surface((280, 56), pygame.SRCALPHA)
        pygame.draw.ellipse(grass_oval, (46, 96, 56, 235), (0, 0, 280, 56))
        pygame.draw.ellipse(grass_oval, (104, 186, 98, 255), (14, 8, 252, 40))
        surf.blit(grass_oval, grass_oval.get_rect(center=(self.poke_rect.centerx, self.poke_rect.bottom - 2)))

        # Стикер Сергея строго вписываем по высоте в `poke_rect` (макс. 250px, ширина до 236px — внутри rp)!
        sim = a.sergey_big.get(self.sergey_stem) or a.sergey_big["areyouserious"]
        sc = min(236.0 / max(1, sim.get_width()), 250.0 / max(1, sim.get_height()))
        if self.poke_flash > 0.05:
            sc *= 1.0 + 0.06 * self.poke_flash
        dw, dh = max(1, int(sim.get_width() * sc)), max(1, int(sim.get_height() * sc))
        draw_im = pygame.transform.smoothscale(sim, (dw, dh))
        dx = int(math.sin(self.time * 6.0) * 3) if self.poke_flash > 0 else int(math.sin(self.time * 1.4) * 2)
        # Обрезаем низ по poke_rect.bottom: центр стикера по нижней точке, а чтобы стикер не перекрывал счётчики ниже (y=548+),
        # его высота <= 250px, bottom=528 -> верх >= 278 (под пузырём 246!):
        surf.blit(draw_im, draw_im.get_rect(midbottom=(min(self.poke_rect.centerx, rp.right - dw // 2 - 10) + dx, self.poke_rect.bottom)))

        # Счётчик тычков и прогресс профиля (между низом Сергея 528 и кнопкой сложности 606 — чистые строки y=544 и y=572):

        prof = self.app.profile.data
        c_ach = self.app.profile.unlocked_achievements_count()
        c_cod = len(prof.get("discovered_attacks", []))
        c_end = len(prof.get("endings", {}))
        line_prog = f"Ачивки {c_ach}/{len(ACHIEVEMENT_DEFS)} · Кодекс {c_cod}/{len(CODEX_LIST)} · Концовки {c_end}/6"
        draw_text(surf, fm.current(14, bold=True), line_prog, (rp.centerx, 573), (185, 236, 255), anchor="center")

        # Подсказка «окакъ» — ВНИЗУ правой панели ПОД кнопкой сложности (difficulty_btn y=606..648, подсказка y=662):
        draw_text(surf, fm.current(12), "Секрет: набери «окакъ» на клавиатуре прямо в меню!", (rp.centerx, 664), (215, 196, 245), anchor="center")

        # Свободная полоса под кнопками разделов:
        draw_text(surf, fm.get("pixeloid_bold", 40), "кликаешь=лох", (left_panel.centerx, 646), (255, 230, 112), shadow=True, anchor="center")

        # КНОПКИ — строго ПОСЛЕ всех фонов и панелей, чтобы ни одна кнопка не была закрашена панелью!
        draw_buttons(surf, self.all_buttons, self.app)
        if self.difficulty_overlay is not None:
            self.difficulty_overlay.draw(surf)

        if self.tutorial_prompt:
            veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 185))
            surf.blit(veil, (0, 0))
            panel = pygame.Rect(340, 230, 600, 260)
            draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=18, width=3, shadow=True)
            draw_text(surf, fm.current(25, bold=True), "Пройти обучение?", (640, 258), th["text"], anchor="midtop")
            draw_text_lines(surf, fm.current(17), "Сергей покажет основные приёмы. Здоровье бесконечно, а вернуться к обучению можно из главного меню.",
                            (380, 315), 520, color=th["muted"], line_height=24, max_lines=3)
            draw_buttons(surf, [self.tutorial_yes, self.tutorial_no], self.app)
            return

        # Баннер секрета «окакъ» поверх центра (только на время празднования):
        if self.okak_banner_t > 0:
            r = pygame.Rect(300, 130, 680, 110)
            draw_round_panel(surf, r, fill=(44, 18, 62), border=(255, 220, 100), radius=18, width=3, shadow=True)
            draw_text(surf, fm.get("pixeloid_bold", 30), "СЕКРЕТ ПОЙМАН: «ОКАКЪ»!", (640, 150), (255, 232, 120), anchor="midtop")
            draw_text(surf, fm.current(16), "Открыто секретное достижение! Сергей в шоке.", (640, 196), (255, 236, 255), anchor="midtop")
