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

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, format_clock
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons
from game.scenes.common import BaseScene, draw_bg

SERGEY_POKE_STEMS = (
    "areyouserious", "shocked", "chill2", "nerd", "tryingnottolaugh",
    "sybau-shutyourbitchassup", "burgers", "ohhiunderstanditnow", "lasers",
)

POKE_PHRASES = (
    "А ты лох пузатый!",
    "окакъ",
    "Ты чего меня тыкаешь, король нейронки?!",
    "Да не кликай по мне мышкой!",
    "Это пиздец..... (с) Данила",
    "Я сейчас Аню позову, честно!",
    "нейронка не заменит родителей",
    "ты хоть раз видел что бы с этой шутки хоть кто то смеяйца",
    "Чо за хуйня ебаня...",
)


class MainMenuScene(BaseScene):
    name = "main_menu"

    def __init__(self, app) -> None:
        super().__init__(app, title="", on_back=None)
        self.esc_to_back = False
        self.rng = random.Random()

        # Кнопки старта боссов (ведут в сюжетное интро с 3 вариантами ответа на Sketchbook!):
        self.play_anya_btn = Button((36, 274, 310, 48), "Играть: Сергей + Аня!", self.start_anya_story,
                                    style="primary", font_size=19, button_id="play_anya")
        self.play_famsul_btn = Button((374, 274, 310, 48), "Играть: Сергей + Фам Суль!", self.start_famsul_story,
                                      style="accent", font_size=18, button_id="play_famsul")

        items = [
            ("Кодекс атак Сергея (23)", "codex"),
            ("Достижения (52)", "achievements"),
            ("Музей Сергея (17 стикеров)", "sergey"),
            ("Альбом Ани («фотошоп/ИИ»)", "anya"),
            ("Музей Влада и z.mp4", "vlad"),
            ("Галерея эмоций (48)", "emotes"),
            ("Музей курсоров (220)", "cursors"),
            ("Музей звуков (80 мемов)", "sounds"),
            ("Вещдоки: 5 скринов чата", "evidence"),
            ("Галерея концовок (6)", "endings"),
            ("Практика дропов музыки", "practice"),
            ("Статистика и рекорды", "stats"),
            ("Настройки и управление", "settings"),
            ("Как играть и правила", "help"),
        ]
        self.menu_items = items
        self.grid_buttons: list[Button] = []
        for idx, (label, key) in enumerate(items):
            col = idx // 7
            row = idx % 7
            bx = 24 + col * 342
            by = 336 + row * 52
            style = "dark"
            b = Button((bx, by, 326, 44), label, lambda k=key: self.open_section(k),
                       style=style, font_size=16, button_id=f"menu_{key}")
            self.grid_buttons.append(b)

        self.difficulty_btn = Button((712, 602, 250, 34), "", self.toggle_difficulty, style="dark", font_size=14, button_id="quick_diff")
        self.all_buttons = [self.play_anya_btn, self.play_famsul_btn] + self.grid_buttons + [self.difficulty_btn]

        # Большой кликабельный Сергей на правом постаменте:
        self.sergey_stem = "areyouserious"
        self.poke_flash = 0.0
        self.poke_bubble = "Кликни по мне — получишь фирменную цитату!"
        self.poke_rect = pygame.Rect(878, 288, 224, 294)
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
        self.difficulty_btn.text = "Сложность: " + ("ХАРДКОР «лох пузатый»" if app.settings.get("difficulty") == "hard" else "Обычная")

    # ------------------------------------------------------------------
    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def start_anya_story(self) -> None:
        self.app.start_story(MODE_ANYA)

    def start_famsul_story(self) -> None:
        self.app.start_story(MODE_FAMSUL)

    def start_mode(self, mode: str) -> None:
        """Удобный метод для тестов и кнопок — запускает сюжетный путь выбранного режима."""
        self.app.start_story(mode)

    def open_section(self, key: str) -> None:
        self.app.open_section(key)

    def toggle_difficulty(self) -> None:
        cur = self.app.settings.get("difficulty", "normal")
        nxt = "hard" if cur != "hard" else "normal"
        self.app.settings.set("difficulty", nxt)
        self.difficulty_btn.text = "Сложность: " + ("ХАРДКОР «лох пузатый»" if nxt == "hard" else "Обычная")
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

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
        for (key, sc, uni) in list(getattr(inp, "key_presses", [])):
            matched = False
            if sc:
                self.okak_seq.append(int(sc))
                matched = True
            if not self.okak_seq and key:
                self.okak_seq.append(int(key))
            # Отслеживаем последние 5 скан-кодов:
            self.okak_seq = self.okak_seq[-5:]
            if len(self.okak_seq) == 5 and tuple(self.okak_seq) == self.okak_target:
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

        # Верхняя шапка с логотипом:
        draw_round_panel(surf, (18, 12, 1244, 92), fill=th["panel"], border=th["accent"], radius=16, width=3, shadow=True)
        draw_text(surf, fm.get("pixeloid_bold", 44), "СЕРГЕЙ БОССФАЙТ", (44, 24), (255, 230, 112), shadow=True)
        draw_text(surf, fm.current(15), "Ты — димас ботяра (140 HP, 100 маны). Два босса в одном — Сергей! Бей маной, отражай снаряды, не трогай компаньонок.",
                  (46, 74), (218, 232, 255))
        draw_text(surf, fm.current(13, bold=True), "Музыка меню: Sketchbook", (1244, 24), (255, 176, 226), anchor="topright")
        draw_text(surf, fm.current(13), "Босс победим? Он 4800 HP — юмором не обойдёшься!", (1244, 52), (195, 214, 245), anchor="topright")

        # Две большие карточки режимов:
        cards = [
            (pygame.Rect(24, 114, 334, 214), "Сергей + Аня", "«Светлячки в небе»", MODE_ANYA, (255, 160, 210)),
            (pygame.Rect(362, 114, 334, 214), "Сергей + Фам Суль", "DEMON'S-SHOT · 126 BPM", MODE_FAMSUL, (236, 118, 224)),
        ]
        for r, title, sub, mode, col in cards:
            hov = r.collidepoint(self.app.input.mouse_pos)
            draw_round_panel(surf, r, fill=th["panel_hover"] if hov else th["panel"], border=col, radius=14, width=2, shadow=True)
            # Стикер Сергея слева карточки:
            sim = self.app.assets.sergey["areyouserious" if mode == MODE_ANYA else "tryingnottolaugh"]
            sim2 = pygame.transform.smoothscale(sim, (int(sim.get_width() * 0.86), int(sim.get_height() * 0.86)))
            surf.blit(sim2, sim2.get_rect(midbottom=(r.x + 58, r.y + 154)))
            # Компаньонка справа:
            if mode == MODE_ANYA:
                cim = self.app.assets.anya_battle or self.app.assets.anya_cut
            else:
                cim = self.app.assets.famsul_battle_surface(self.time)
            if cim is not None:
                surf.blit(cim, cim.get_rect(midbottom=(r.x + 148, r.y + 152)))
            draw_text(surf, fm.get("pixeloid_bold", 20), title, (r.right - 14, r.y + 10), col, anchor="topright")
            draw_text(surf, fm.current(12, bold=True), sub, (r.right - 14, r.y + 37), (245, 238, 255), anchor="topright")
            desc_lines = [
                "Аня кидает помидоры, а её нельзя трогать!" if mode == MODE_ANYA else "Дропы, субтитры EN/RU, эмоции и шот-рулетка.",
            ]
            draw_text(surf, fm.current(11), desc_lines[0][:22], (r.right - 14, r.y + 62), (210, 222, 248), anchor="topright")

        draw_buttons(surf, self.all_buttons, self.app)

        # Правая панель — Сергей (можно тыкать!), его фразы и прогресс профиля:
        rp = pygame.Rect(712, 114, 552, 578)
        draw_round_panel(surf, rp, fill=th["panel"], border=th["accent2"], radius=18, width=3, shadow=True)
        draw_text(surf, fm.get("pixeloid_bold", 21), "Сергей — главный босс (можно тыкать!)", (rp.centerx, rp.y + 14), (255, 170, 190), anchor="midtop")

        # Пузырь фразы Сергея:
        bub = pygame.Rect(rp.x + 24, rp.y + 50, rp.w - 48, 96)
        draw_round_panel(surf, bub, fill=(20, 24, 40), border=(255, 118, 148), radius=14, width=2, shadow=False)
        draw_text_lines(surf, fm.current(18, bold=True), f"«{self.poke_bubble}»", (bub.x + 16, bub.y + 14), bub.w - 32,
                        color=(250, 244, 255), line_height=26, max_lines=3)
        draw_text(surf, fm.current(12), "Сергей, из чата (настоящий, не ИИ):", (bub.right - 12, bub.bottom - 22), (175, 196, 235), anchor="topright")

        # Большой Сергей со световым кругом на травяном лежбище (чистый эллипс, без квадрата):
        glow = pygame.Surface((360, 200), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 92, 175, 34), (10, 40, 340, 140))
        pygame.draw.ellipse(glow, (140, 220, 255, 24), (40, 20, 280, 170))
        surf.blit(glow, glow.get_rect(center=(self.poke_rect.centerx, self.poke_rect.bottom - 34)))
        grass_oval = pygame.Surface((280, 64), pygame.SRCALPHA)
        pygame.draw.ellipse(grass_oval, (56, 118, 66, 255), (0, 0, 280, 64))
        pygame.draw.ellipse(grass_oval, (104, 186, 98, 255), (14, 8, 252, 46))
        surf.blit(grass_oval, grass_oval.get_rect(center=(self.poke_rect.centerx, self.poke_rect.bottom - 8)))

        sim = self.app.assets.sergey_big.get(self.sergey_stem) or self.app.assets.sergey_big["areyouserious"]
        draw_im = sim
        if self.poke_flash > 0.05:
            sc = 1.0 + 0.06 * self.poke_flash
            draw_im = pygame.transform.smoothscale(sim, (int(sim.get_width() * sc), int(sim.get_height() * sc)))
        dx = int(math.sin(self.time * 6.0) * 3) if self.poke_flash > 0 else int(math.sin(self.time * 1.4) * 2)
        surf.blit(draw_im, draw_im.get_rect(midbottom=(self.poke_rect.centerx + dx, self.poke_rect.bottom)))

        # Эмоции над Сергеем по празднику/секрету:
        # Счётчик тычек и прогресс профиля:
        pokes = int(self.app.profile.stat("menu_sergey_pokes"))
        draw_text(surf, fm.current(14, bold=True), f"Тычков по Сергею: {min(20, pokes)}/20 до ачивки", (rp.centerx, 586), (255, 214, 132), anchor="center")

        prof = self.app.profile.data
        c_ach = self.app.profile.unlocked_achievements_count()
        c_cod = len(prof.get("discovered_attacks", []))
        c_end = len(prof.get("endings", {}))
        line_prog = f"Ачивки: {c_ach}/52    Кодекс: {c_cod}/23    Концовки: {c_end}/6"
        draw_text(surf, fm.current(14, bold=True), line_prog, (rp.centerx, 646), (185, 236, 255), anchor="center")
        draw_text(surf, fm.current(12), "Подсказка: набери его фирменное «окакъ» прямо в этом окне!", (rp.centerx, 668), (215, 196, 245), anchor="center")

        # Баннер секрета «окакъ»:
        if self.okak_banner_t > 0:
            r = pygame.Rect(300, 290, 680, 90)
            draw_round_panel(surf, r, fill=(44, 18, 62), border=(255, 220, 100), radius=18, width=3, shadow=True)
            draw_text(surf, fm.get("pixeloid_bold", 32), "СЕКРЕТ ПОЙМАН: «ОКАКЪ»!", (640, 306), (255, 232, 120), anchor="midtop")
            draw_text(surf, fm.current(16), "Открыто секретное достижение! Сергей в шоке.", (640, 348), (255, 236, 255), anchor="midtop")
