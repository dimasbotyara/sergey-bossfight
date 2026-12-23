# -*- coding: utf-8 -*-
"""Все галереи и музеи «Сергей Боссфайт»:

1. `SergeyStickersScene` — 17 настоящих стикеров Сергея (`assets/sergey/*.jpg`, чистые вырезки без белого квадрата).
2. `AnyaMuseumScene` — Аня: явно подписанное сравнение «Фотошоп / монтаж» vs «ИИ / Нейросеть».
3. `VladMuseumScene` — Влад, просмотр `z.mp4` через модалку предупреждения, разблокировка прихода Влада в бою.
4. `EmotesScene` — 48 эмоций из пака с частицами и секретом 25 нажатий на `skull`.
5. `CursorsScene` — все 220 слотов курсоров из Kenney сразу на одной сетке (38 пустых слотов помечены и подписаны по номерам!).
6. `SoundsMuseumScene` — 80 мем-звуков из пака (запускаются только из `.ogg` через `SoundBank.play_meme`).
7. `EvidenceScene` — 5 реальных скринов переписки Telegram (`fat-лох`, `king-of-ai`, `lowkeyatsundere`, `okak`, `wtf`) с точными цитатами.
8. `CinemaScene` — все видео пака `VIDEO_IDS` (сейчас 26: 24 со звуком + `homelander` строго БЕЗ звука и `vlad_z` с приглушённым звуком и предупреждением; сетка листается страницами по 9).

Во всех музеях (если они открыты из меню, а не поверх паузы боя) играет ТОЛЬКО `Sketchbook` (.ogg).
"""
from __future__ import annotations

import math
import random

import pygame

from game.core.config import MODE_FAMSUL
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, format_clock, get_smooth_scaled
from game.assets.sprite_lib import EMPTY_CURSOR_INDICES
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons, fit_font
import pygame as _pygame_m


def _fit_pb(fm, text: str, size: int, max_w: int):
    """Шрифт pixeloid_bold, подобранный так, чтобы строка `text` гарантированно была шириной <= max_w."""
    f = fm.get("pixeloid_bold", int(size))
    while int(size) > 12 and f.size(text)[0] > max_w:
        size = int(size) - 1
        f = fm.get("pixeloid_bold", int(size))
    return f


def _museum_header_texts(surf, app, title: str, right_hint: str = "", right_col=(255, 222, 120), title_col=(210, 236, 255)) -> None:
    """Две подписи в плашке хедера (слева заголовок, справа подсказка), которые НИКОГДА не наезжают друг на друга.

    Вычисляет реальную ширину правой подсказки и подбирает размер левого заголовка под оставшееся свободное поле
    с обязательным горизонтальным зазором не меньше 28px!
    """
    fm = app.fonts
    if right_hint:
        f_r = fit_font(fm, right_hint, 13, 450, bold=True)
        rw = f_r.size(right_hint)[0]
    else:
        f_r, rw = None, 0
    right_x = 1246
    left_x = 166
    # Свободная ширина слева от правой подсказки:
    avail_left = (right_x - rw - 28 - left_x) if (f_r is not None) else (right_x - left_x)
    avail_left = max(220, avail_left)
    f_l = _fit_pb(fm, title, 23, avail_left)
    draw_text(surf, f_l, title, (left_x, 40), title_col, anchor="midleft")
    if f_r is not None:
        draw_text(surf, f_r, right_hint, (right_x, 40), right_col, anchor="midright")
from game.scenes.common import BaseScene, PagedButtonsMixin, draw_bg


STICKER_NICKS = {
    "areyouserious": "«Ты серьёзно?»",
    "burgers": "Король бургеров",
    "burgers2": "Бургерный дождь",
    "chill2": "Чилл под лучом",
    "lasers": "Лазеры из глаз",
    "lasers2": "Лазеры пошире",
    "lasers3": "Тройной заряд",
    "nerd": "Нерд в очках",
    "ohhiunderstanditnow": "«Ох, понял!»",
    "scaryface": "Страшная рожа",
    "selfie": "Селфи Сергея",
    "shocked": "Шок-контент",
    "sybau-shutyourbitchassup": "SYBAU! Тишина!",
    "tryingnottolaugh": "Сдерживает смех",
    "turn-right": "«Повернись вправо»",
    "withisraelflagsonbg": "С флагами на фоне",
    "withlemon": "Кислый лимон",
}

STICKER_LORE = {
    "areyouserious": "Главная боевая стойка Сергея. Стоит на арене и думает, как бы наказать «лохов пузатых» мана-шарами.",
    "burgers": "Призывает бургерный дождь на сетку поляны! Оттенок неба вокруг Сергея становится угрожающе фастфудным.",
    "burgers2": "Кадр «ещё больше бургеров»: когда Сергей решает перекрыть всё поле ядовито-вкусными залпами.",
    "chill2": "Режим «я вообще-то просто отдыхал» — расслабленная стойка перед перерывом в бою и на карточках.",
    "lasers": "Опасный стикер: лазеры летят СТРОГО из глаз этого самого Сергея! Уворачивайся рывком, блинком или прячься за ящиком.",
    "lasers2": "Продолжение лазерной атаки — два параллельных заряда, которые держат сектор прямо перед Сергеем.",
    "lasers3": "Третья серия лазеров. В бою на смене этого стикера кроется настоящий луч.",
    "nerd": "Сергей-ботаник: поправляет очки и разъясняет, почему урон от маны несбалансирован (не работает, потому что это Сергей сам придумал).",
    "ohhiunderstanditnow": "«Так, стоп, а кто тут понял, что я проигрываю?..» Включается, когда тебе удаётся выбить много хп.",
    "scaryface": "Жуткая морда для напряжённых моментов и мрачных заставок — Сергей пытается тебя напугать. Не получается.",
    "selfie": "Селфи со вспышкой! Спецприём в бою: Сергей фоткается и выставляет селфи в большой светящейся рамке.",
    "shocked": "«Шок! А кто тут наносит 4800 урона?» — обычно на этом стикере Сергей видит свою последнюю каплю HP.",
    "sybau-shutyourbitchassup": "Легендарная вырезка SYBAU («заткнись» в духе кроссвордов) — Сергей орёт на помидоры или на димаса.",
    "tryingnottolaugh": "Пытается не смеяться, глядя на твою попытку спрятаться от лимона в одной и той же яме.",
    "turn-right": "Сергей командует повернуться — и с правой стороны летит настоящая волна!",
    "withisraelflagsonbg": "Тот самый фоновый мем-стикер с флагами — узнаваемый на три комнаты фрагмент переписки.",
    "withlemon": "«Лимон никогда не врал». Лимонные лужи на полу больно щемят — кто проведёт в них 20 секунд, найдёт кислый секрет!",
}

SERGEY_MENU_QUOTES = (
    "А ты лох пузатый",
    "окакъ",
    "король нейронки",
    "нейронка не заменит родителей",
    "ты хоть раз видел что бы с этой шутки хоть кто то смеяйца",
    "Чо за хуйня ебаня",
)


class SergeyStickersScene(BaseScene):
    """Все 17 стикеров Сергея в кликабельной сетке + большая карточка выбранного."""

    name = "sergey_museum"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Музей Сергея — все 17 стикеров", on_back=on_back)
        self.stems = list(app.assets.sergey.keys())
        self.selected = 0
        self.quote_timer = 0.0
        self.quote_text = SERGEY_MENU_QUOTES[0]
        self.say_btn = Button((864, 562, 186, 52), "Сказать фразу!", self.say_phrase, style="primary", font_size=15, button_id="sm_quote")
        self.burst_btn = Button((1062, 562, 188, 52), "Партиклы из эмоций", self.burst_emotes, style="accent", font_size=14, button_id="sm_burst")
        self._cards: list[tuple[pygame.Rect, int]] = []

    def say_phrase(self) -> None:
        self.quote_text = SERGEY_MENU_QUOTES[(SERGEY_MENU_QUOTES.index(self.quote_text) + 1) % len(SERGEY_MENU_QUOTES)] if self.quote_text in SERGEY_MENU_QUOTES else SERGEY_MENU_QUOTES[0]
        self.quote_timer = 5.0
        self.app.sounds.play_synth("voice_b", volume=0.9, cooldown=0.08)

    def burst_emotes(self) -> None:
        a = self.app.assets
        opts = ["wink", "yay", "laughing", "shocked" if "shocked" in a.emotes else "SOshocked", "nerd" if "nerd" in a.emotes else "eyes-hearts"]
        names = [nm for nm in opts if nm in a.emotes] or list(a.emotes.keys())[:4]
        self.app.emote_sys.emit_burst(names, 1068, 268, count=28, radius_speed=300, life=2.0, scale=1.1, screen=True)
        self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.quote_timer = max(0.0, self.quote_timer - dt)
        handle_buttons([self.say_btn, self.burst_btn, self.back_btn], self.app)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, idx in self._cards:
                if r.collidepoint(mx, my):
                    self.selected = idx
                    self.app.sounds.play_synth("ui_click", volume=0.7)
                    break
        if inp.scancode_pressed(pygame.KSCAN_LEFT):
            self.selected = (self.selected - 1) % len(self.stems)
        if inp.scancode_pressed(pygame.KSCAN_RIGHT):
            self.selected = (self.selected + 1) % len(self.stems)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        _museum_header_texts(surf, self.app, "Музей Сергея: 17 стикеров", "← → — листать по стикерам", (190, 210, 240), th["text"])

        self._cards = []
        for i, stem in enumerate(self.stems[:17]):
            col, row = i % 5, i // 5
            r = pygame.Rect(16 + col * 165, 82 + row * 154, 155, 142)
            self._cards.append((r, i))
            sel = (i == self.selected)
            draw_round_panel(surf, r, fill=th["panel_hover"] if sel else th["panel"],
                             border=(255, 214, 96) if sel else th["border"], radius=12, width=3 if sel else 1, shadow=True)
            draw_text(surf, fm.current(12, bold=True), f"{i + 1}/17", (r.x + 9, r.y + 6), (170, 196, 235))
            im = a.sergey.get(stem)
            if im is not None:
                # Стикер строго внутри своей полосы между номером «N/17» сверху и ником снизу:
                sc = min(66.0 / max(1, im.get_height()), 114.0 / max(1, im.get_width()))
                w2, h2 = max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc))
                draw_im = get_smooth_scaled(im, (w2, h2))
                surf.blit(draw_im, draw_im.get_rect(midbottom=(r.centerx, r.bottom - 40)))
            nick = STICKER_NICKS.get(stem, stem)
            draw_text(surf, fit_font(fm, nick, 14, r.w - 14, bold=True), nick, (r.centerx, r.bottom - 20), (255, 234, 160) if sel else (234, 240, 255), anchor="center")

        # Правая большая карточка выбранного стикера:
        rp = pygame.Rect(850, 82, 414, 590)
        draw_round_panel(surf, rp, fill=th["panel"], border=th["accent"], radius=16, width=3, shadow=True)
        stem = self.stems[self.selected]
        draw_text(surf, fm.current(16, bold=True), f"Стикер №{self.selected + 1} из {len(self.stems)}", (rp.centerx, rp.y + 14), (255, 216, 128), anchor="midtop")
        im = a.sergey.get(stem)
        if im is not None:
            sc = min(210.0 / max(1, im.get_width()), 200.0 / max(1, im.get_height()))
            w2, h2 = max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc))
            big = get_smooth_scaled(im, (w2, h2))
            # Мягкая тень-эллипс под ногами (не квадрат!):
            sh = pygame.Surface((h2 + 80, 36), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (8, 12, 24, 100), (0, 0, sh.get_width(), 36))
            surf.blit(sh, sh.get_rect(center=(rp.centerx, rp.y + 248)))
            surf.blit(big, big.get_rect(midbottom=(rp.centerx, rp.y + 252)))

        nick = STICKER_NICKS.get(stem, stem)
        draw_text(surf, fit_font(fm, nick, 22, rp.w - 32, bold=True), nick, (rp.centerx, rp.y + 266), (255, 232, 130), anchor="midtop")
        draw_text(surf, fit_font(fm, stem, 14, rp.w - 32), f"имя файла: {stem}", (rp.centerx, rp.y + 302), (180, 202, 240), anchor="midtop")

        box = pygame.Rect(rp.x + 16, rp.y + 338, rp.w - 32, 124)
        draw_round_panel(surf, box, fill=(20, 26, 44), border=(86, 116, 172), radius=10, width=1, shadow=False)
        if self.quote_timer > 0:
            draw_text_lines(surf, fm.current(19, bold=True), f"«{self.quote_text}»", (box.x + 14, box.y + 16), box.w - 28,
                            color=(255, 224, 124), line_height=28, max_lines=3)
            draw_text(surf, fm.current(12), "— Ведешкин Сергей, из чата (100% цитата)", (box.right - 12, box.bottom - 24), (190, 210, 245), anchor="topright")
        else:
            draw_text_lines(surf, fm.current(14), STICKER_LORE.get(stem, ""), (box.x + 14, box.y + 12), box.w - 28,
                            color=(232, 240, 255), line_height=20, max_lines=6)

        draw_buttons(surf, [self.say_btn, self.burst_btn], self.app)
        note_s = "Вырезки прозрачные (PNG) — без белых квадратов!"
        draw_text(surf, fit_font(fm, note_s, 13, rp.w - 28), note_s, (rp.centerx, rp.bottom - 24), (165, 222, 190), anchor="midtop")


class AnyaMuseumScene(BaseScene):
    """Альбом Ани: два рядом стоящих кадра — слева фото/монтаж («Фотошоп»), справа нейросетевая картинка («ИИ»)."""

    name = "anya_museum"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Альбом Ани — Фотошоп или ИИ?", on_back=on_back)
        self.mode_switch = 0

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons([self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="meadow")
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=(255, 168, 212), radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.get("pixeloid_bold", 23), "Альбом Ани: реальное фото (слева) и арт ИИ (справа) — отдельно", (164, 22), (255, 222, 238))

        cols = [
            (pygame.Rect(22, 82, 606, 588), a.anya_photo_real, (255, 178, 214), "ВАРИАНТ 1 — ФОТОШОП / МОНТАЖ (фото человека)",
             "Это обычное фото Ани: светлая толстовка, окно позади, живой свет и настоящие пропорции лица.\n\n"
             "В бою и на карточках Сергея из такого фото сделали ЧИСТУЮ ВЫРЕЗКУ — в бою Аня стоит рядом с Сергеем, прячется за его спину и бросает помидоры, но урона от игрока не получает (Сергей перехватывает на себя!)."),
            (pygame.Rect(652, 82, 606, 588), a.extra_photo, (140, 232, 255), "ВАРИАНТ 2 — ИИ / НЕЙРОСЕТЬ (арт нейронки)",
             "А это уже космический коллаж, нарисованный нейросетью: планеты, звёздная пыль и характерные рисованные черты.\n\n"
             "Ровно из-за таких картинок в чате и звучало два знаменитых сообщения Сергея:\n"
             "«король нейронки» и «нейронка не заменит родителей» — оба дословно лежат в разделе «Вещдоки»!"),
        ]
        for p, im, col, title, body in cols:
            draw_round_panel(surf, p, fill=th["panel"], border=col, radius=16, width=3, shadow=True)
            draw_text(surf, fit_font(fm, title, 19, p.w - 28, bold=True), title, (p.centerx, p.y + 12), col, anchor="midtop")

            area = pygame.Rect(p.x + 24, p.y + 46, p.w - 48, 348)
            pygame.draw.rect(surf, (14, 18, 30), area, border_radius=12)
            pygame.draw.rect(surf, col, area, width=2, border_radius=12)
            if im is not None:
                sc = min((area.w - 12) / max(1, im.get_width()), (area.h - 12) / max(1, im.get_height()))
                dw, dh = max(1, int(im.get_width() * sc)), max(1, int(im.get_height() * sc))
                pic = get_smooth_scaled(im, (dw, dh))
                surf.blit(pic, pic.get_rect(center=area.center))

            # Большие читаемые бейджи «ФОТОШОП» / «ИИ» ПОД картинкой, чтобы лицо не перекрывать:
            badge_col = (80, 34, 58) if col == (255, 178, 214) else (20, 64, 84)
            br = pygame.Rect(p.x + 24, p.y + 404, p.w - 48, 40)
            draw_round_panel(surf, br, fill=badge_col, border=col, radius=10, width=2, shadow=False)
            label_short = "РЕАЛЬНОЕ ФОТО АНИ" if col == (255, 178, 214) else "ИИ (НЕЙРОСЕТЬ)"
            draw_text(surf, fit_font(fm, label_short, 20, br.w - 20, bold=True), label_short,
                      (br.centerx, br.y + 8), (255, 255, 255), anchor="midtop")

            draw_text_lines(surf, fm.current(13), body, (p.x + 26, p.y + 454), p.w - 52, color=(236, 242, 255), line_height=18, max_lines=8)


class VladMuseumScene(BaseScene):
    """Влад в войс и клип z.mp4: строгое предупреждение о громкости + разблокировка Влада в бою."""

    name = "vlad_museum"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Музей Влада — легенда z.mp4", on_back=on_back)
        self.confirm_modal = False
        self.flash_msg = ""
        self.flash_t = 0.0
        self._thumb: pygame.Surface | None = None
        self._load_thumb()

        self.open_loud_btn = Button((596, 520, 314, 50), "Смотреть z.mp4", self.ask_play, style="danger", font_size=14, button_id="vlad_play_loud")
        self.invite_btn = Button((924, 520, 316, 50), "Подготовить Влада к вызову!", self.invite_vlad, style="primary", font_size=14, button_id="vlad_invite")
        self.battle_now_btn = Button((596, 582, 644, 48), "Сразу в бой с Фам Суль — вызови Влада по V!", self.invite_and_fight, style="accent", font_size=15, button_id="vlad_fight_now")

        # Кнопки модалки:
        self.mod_ok = Button((344, 486, 290, 54), "Я готов — включай!", self.start_vlad_video, style="danger", font_size=17, button_id="vlad_mod_ok")
        self.mod_cancel = Button((650, 486, 286, 54), "Лучше не надо [Esc]", self.cancel_modal, style="dark", font_size=16, button_id="vlad_mod_cancel")

    def _load_thumb(self) -> None:
        try:
            from game.video_player import VideoStream, load_video_manifest
            manifest = load_video_manifest()
            entry = manifest.get("vlad_z")
            if entry:
                st = VideoStream("vlad_z", entry)
                fr = st.frame_at(2.4)
                if fr is not None:
                    self._thumb = fr.copy()
                st.close()
        except Exception:
            self._thumb = None

    def _say(self, msg: str) -> None:
        self.flash_msg = msg
        self.flash_t = 5.0

    def ask_play(self) -> None:
        self.confirm_modal = True
        self.app.sounds.play_synth("ui_toggle", volume=0.9)

    def cancel_modal(self) -> None:
        self.confirm_modal = False
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def start_vlad_video(self) -> None:
        self.confirm_modal = False
        self.app.open_video("vlad_z", on_close=self._after_vlad_video, origin_scene=self)

    def _after_vlad_video(self, overlay=None, reason: str = "closed") -> None:
        # Даже если закрыли досрочно — Влад уже написал о себе в чат, но честнее смотреть до конца:
        if reason == "finished" or (overlay is not None and overlay.t >= overlay.effective_limit_time() - 1.0):
            self.app.profile.data["vlad_video_watched"] = True
            self.app.profile.data["vlad_unlocked"] = True
            self.app.profile.save()
        self.app.session.vlad_ready_for_battle = True
        self.app.profile.data["vlad_unlocked"] = True
        self.app.profile.save()
        self._say("Влад готов! В бою нажми физическую клавишу V (в русской Цфыв это «М») — и z.mp4 ударит Сергея!")
        self.flash_t = 9.0

    def invite_vlad(self) -> None:
        self.app.session.vlad_ready_for_battle = True
        self.app.profile.data["vlad_unlocked"] = True
        self.app.profile.save()
        self.app.sounds.play_synth("ui_toggle", volume=0.9)
        self._say("Влад готов! В бою вызови его клавишей V.")

    def invite_and_fight(self) -> None:
        self.app.session.vlad_ready_for_battle = True
        self.app.profile.data["vlad_unlocked"] = True
        self.app.profile.save()
        self.app.start_battle(MODE_FAMSUL, skip_intro=True)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.flash_t = max(0.0, self.flash_t - dt)
        if self.confirm_modal:
            handle_buttons([self.mod_ok, self.mod_cancel], self.app)
            if inp.esc_pressed():
                self.cancel_modal()
            return
        handle_buttons([self.open_loud_btn, self.invite_btn, self.battle_now_btn, self.back_btn], self.app)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="bar")
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=(130, 222, 255), radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        flash_on = self.flash_t > 0 and bool(self.flash_msg) and not self.confirm_modal
        if not flash_on:
            _museum_header_texts(surf, self.app, "Музей Влада — клип z.mp4 и приход в бой", "z.mp4 — 11.9 секунды", (255, 202, 150), (170, 232, 255))

        # Левая часть: настоящий стикер Влада из пака и его карточка:
        lp = pygame.Rect(22, 84, 542, 586)
        draw_round_panel(surf, lp, fill=th["panel"], border=(120, 220, 255), radius=16, width=3, shadow=True)
        t_lp = "Влад — человек, который скидывает z.mp4"
        draw_text(surf, _fit_pb(fm, t_lp, 20, lp.w - 36), t_lp, (lp.centerx, lp.y + 16), (170, 232, 255), anchor="midtop")

        vs = a.vlad_sticker or a.vlad_card
        if vs is not None:
            sc = min(220.0 / max(1, vs.get_width()), 220.0 / max(1, vs.get_height()))
            w2, h2 = max(1, int(vs.get_width() * sc)), max(1, int(vs.get_height() * sc))
            im = get_smooth_scaled(vs, (w2, h2))
            sh = pygame.Surface((w2 + 50, 30), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (6, 10, 20, 110), (0, 0, sh.get_width(), 30))
            surf.blit(sh, sh.get_rect(center=(lp.centerx - 50, lp.y + 290)))
            surf.blit(im, im.get_rect(midbottom=(lp.centerx - 50, lp.y + 288)))
        if a.vlad_card is not None:
            vc = get_smooth_scaled(a.vlad_card, (160, 160))
            surf.blit(vc, vc.get_rect(center=(lp.right - 112, lp.y + 216)))

        info_y = lp.y + 304
        draw_text_lines(
            surf, fm.current(14),
            "Влад присылает в Telegram клип z.mp4 и подключается в войс. В нашей игре он союзник игрока: 5 секунд орёт Сергею в уши — тот оглушён и теряет 240 здоровья!\n"
            "Позвать Влада в бою можно только клавишей V (по скан-коду; в русской раскладке — «М»). Плашка слева показывает, готов ли он.\n"
            "Сам Влад не приходит.",
            (lp.x + 18, info_y), lp.w - 36, color=(234, 242, 255), line_height=19, max_lines=14)

        # Правая часть: z.mp4 — превью настоящего кадра, характеристики и кнопки:
        rp = pygame.Rect(580, 84, 678, 586)
        draw_round_panel(surf, rp, fill=th["panel"], border=(255, 136, 108), radius=16, width=3, shadow=True)
        t_rp_v = "z.mp4 — оригинальная длительность 11.9 секунды"
        draw_text(surf, _fit_pb(fm, t_rp_v, 20, rp.w - 40), t_rp_v, (rp.x + 20, rp.y + 14), (255, 192, 156))

        prev_area = pygame.Rect(rp.x + 20, rp.y + 48, 404, 250)
        pygame.draw.rect(surf, (12, 14, 22), prev_area, border_radius=10)
        pygame.draw.rect(surf, (255, 150, 120), prev_area, width=2, border_radius=10)
        if self._thumb is not None:
            # Превью в верхней части prev_area — под ним чистая чёрная полоса под подпись кадра:
            sc = min((prev_area.w - 16) / self._thumb.get_width(), (prev_area.h - 46) / self._thumb.get_height())
            tw, thh = int(self._thumb.get_width() * sc), int(self._thumb.get_height() * sc)
            surf.blit(get_smooth_scaled(self._thumb, (tw, thh)), (prev_area.centerx - tw // 2, prev_area.y + 7))
        draw_text(surf, fm.current(12), "Настоящий кадр из z.mp4 (2.4 с)", (prev_area.centerx, prev_area.bottom - 24), (240, 244, 255), anchor="midtop", outline=2)

        # Карточка параметров звука справа от кадра:
        sp = pygame.Rect(prev_area.right + 14, prev_area.y, 216, prev_area.h)
        draw_round_panel(surf, sp, fill=(38, 16, 28), border=(255, 96, 120), radius=12, width=2, shadow=False)
        draw_text(surf, fm.get("pixeloid_bold", 24), "ТИШЕ", (sp.centerx, sp.y + 14), (255, 110, 128), anchor="midtop")
        draw_text(surf, fit_font(fm, "RMS ≈ −1.6 дБ", 17, sp.w - 16, bold=True), "RMS ≈ −1.6 дБ", (sp.centerx, sp.y + 56), (255, 218, 120), anchor="midtop")
        draw_text_lines(surf, fm.current(13), "Это значит: звуковая дорожка уже отнормализована почти к самому потолку (0 дБ). Надкручивать её в коде нельзя — можно порвать уши!",
                        (sp.x + 12, sp.y + 90), sp.w - 24, color=(255, 232, 236), line_height=18, max_lines=7)

        # Блоки ниже превью (`prev_area` заканчивается на y=382): warn на y=388..480, статус на y=490..510, кнопки с y=520 — везде чистые зазоры!
        warn = pygame.Rect(rp.x + 20, 388, rp.w - 40, 92)
        draw_round_panel(surf, warn, fill=(44, 28, 12), border=(255, 204, 86), radius=12, width=2, shadow=False)
        draw_text_lines(surf, fm.current(13),
                        "Пока идёт z.mp4, Sketchbook стоит на паузе. Клип приглушён и учитывает настройки громкости видео и общего звука.",
                        (warn.x + 12, warn.y + 9), warn.w - 24, color=(255, 244, 214), line_height=19, max_lines=4)

        ready = self.app.profile.data.get("vlad_unlocked", False)
        st_msg = f"Статус Влада: {'готов! Вызови клавишей V в бою' if ready else 'ждёт приглашения — пригласи здесь или нажми V в бою'}"
        draw_text(surf, fit_font(fm, st_msg, 13, rp.w - 40, bold=True), st_msg,
                  (rp.x + 20, 492), (130, 248, 168) if ready else (216, 224, 246))

        draw_buttons(surf, [self.open_loud_btn, self.invite_btn, self.battle_now_btn], self.app)

        # Плашка сообщения внизу (под панелями свободного места нет — рисуем поверх затемнённой строки или в хедер? Рисуем аккуратной плашкой внутри lp внизу НЕТ места — рисуем тостом в нижней части lp? Проверим место: правое поле до 672, значит плашку размещаем в свободной зоне хедера при активном сообщении):
        if self.flash_t > 0 and self.flash_msg and not self.confirm_modal:
            # Рисуем аккуратно В СВОБОДНОЙ ПОЛОСЕ ХЕДЕРА (x=166..1248), заголовок там в это время не рисуется:
            draw_text(surf, fm.current(12, bold=True), "Новости от Влада:", (166, 15), (186, 232, 214), anchor="topleft")
            fm_head = fit_font(fm, self.flash_msg, 16, 1060, bold=True)
            draw_text(surf, fm_head, self.flash_msg, (166, 50), (130, 255, 178), anchor="midleft")

        if self.confirm_modal:
            veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            veil.fill((8, 6, 16, 215))
            surf.blit(veil, (0, 0))
            mr = pygame.Rect(290, 166, 700, 390)
            draw_round_panel(surf, mr, fill=(36, 16, 28), border=(255, 110, 110), radius=20, width=4, shadow=True)
            draw_text(surf, fm.get("pixeloid_bold", 28), "ВНИМАНИЕ: ЗВУК ВЛАДА", (mr.centerx, mr.y + 20), (255, 118, 118), anchor="midtop")
            draw_text_lines(
                surf, fm.current(17),
                "Ты запускаешь оригинальный файл z.mp4 Влада (11.9 секунды).\n\n"
                "1) Музыка Sketchbook на это время замолчит.\n"
                "2) Звук приглушён, но исходная дорожка громкая. Проверь громкость наушников.\n\n"
                "Запускаем?",
                (mr.x + 32, mr.y + 78), mr.w - 64, color=(255, 238, 238), line_height=25, max_lines=11)
            draw_buttons(surf, [self.mod_ok, self.mod_cancel], self.app)


class EmotesScene(PagedButtonsMixin, BaseScene):
    """48 эмоций: сетка 12 штук на страницу, клик открывает эмоцию и сыплет частицами; 25 кликов по черепу — секрет."""

    name = "emotes_gallery"

    def __init__(self, app, on_back=None) -> None:
        BaseScene.__init__(self, app, title="Галерея эмоций — 48 смайлов из пака", on_back=on_back)
        self.emote_names = list(app.assets.emote_names) if app.assets.emote_names else sorted(app.assets.emotes.keys())
        self._init_pager(len(self.emote_names), per_page=12, y=658)
        self.selected_key = "skull" if "skull" in self.emote_names else self.emote_names[0]
        # Сразу переключаемся на страницу с черепом или первую? Начнём со страницы черепа, чтобы секрет был на виду,
        # но сохраним порядок списка естественным:
        sk_idx = self.emote_names.index("skull") if "skull" in self.emote_names else 0
        self.page = min(self.max_page(), sk_idx // self.per_page)
        self.burst_btn = Button((864, 500, 382, 40), "Нажать на смайл (пустить частицы)", self.press_selected, style="primary", font_size=15, button_id="emo_press")
        self.skull_btn = Button((864, 554, 382, 40), "Показать череп (skull) и выделить", self.jump_to_skull, style="dark", font_size=14, button_id="emo_jump_skull")
        self._card_rects: list[tuple[pygame.Rect, str]] = []

    def jump_to_skull(self) -> None:
        if "skull" in self.emote_names:
            self.selected_key = "skull"
            self.page = self.emote_names.index("skull") // self.per_page
            self.press_selected()

    def press_selected(self) -> None:
        self.press_emote(self.selected_key)

    def press_emote(self, name: str) -> None:
        prof = self.app.profile
        lst = prof.data.setdefault("viewed_emotes", [])
        is_new = name not in lst
        if is_new:
            lst.append(name)
        self.selected_key = name
        # Счётчик кликов по черепу `skull` (статистика сохраняется в профиле):
        if name == "skull":
            prof.add_stat("emotion_skull_clicks", 1, save=False)
            self.app.sounds.play_synth("hit_mana", volume=0.65, cooldown=0.06)
        else:
            self.app.sounds.play_synth("ui_hover", volume=0.5, cooldown=0.05)
        # Частицы самой эмоции на экране (вне `world_space` — летят в экранных координатах!):
        self.app.emote_sys.emit([name], 1055, 240, count=10 if not is_new else 18, spread_x=40, speed=240, up_bias=-220, life=1.8, scale=1.2, world_space=False)
        prof.save()

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self._update_pager(inp)
        handle_buttons([self.burst_btn, self.skull_btn, self.back_btn], self.app)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, nm in self._card_rects:
                if r.collidepoint(mx, my):
                    self.press_emote(nm)
                    break
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets
        viewed = set(self.app.profile.data.get("viewed_emotes", []))

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.get("pixeloid_bold", 24), "Галерея эмоций (48 смайлов)", (164, 20), th["text"])
        draw_text(surf, fm.current(14, bold=True), f"Открыто эмоций кликом: {len(viewed & set(self.emote_names))} / {len(self.emote_names)}", (1250, 26), (255, 222, 120), anchor="topright")

        self._card_rects = []
        start = self.page * self.per_page
        for i, nm in enumerate(self.emote_names[start:start + self.per_page]):
            idx = start + i
            col, row = i % 4, i // 4
            r = pygame.Rect(20 + col * 206, 86 + row * 188, 194, 176)
            self._card_rects.append((r, nm))
            sel = (nm == self.selected_key)
            special = (nm == "skull")
            bcol = (255, 220, 96) if sel else ((150, 124, 224) if special else th["border"])
            draw_round_panel(surf, r, fill=th["panel_hover"] if sel else th["panel"], border=bcol, radius=12, width=3 if sel else 2, shadow=True)

            im = a.emote_surf(nm, 3)
            # Крупный чёткий пиксельный эмо (высота 57*1.35 -> берём scale_nearest ×4 от оригинала для идеальных кубиков!):
            raw = a.emotes.get(nm) or im
            big = pygame.transform.scale(raw, (raw.get_width() * 3, raw.get_height() * 3))
            bob = int(math.sin(self.time * 3 + idx) * 3)
            surf.blit(big, big.get_rect(center=(r.centerx, r.y + 66 + bob)))

            draw_text(surf, fit_font(fm, nm, 15, r.w - 16, bold=True), nm, (r.centerx, r.y + 118), (255, 228, 130) if special else (240, 244, 255), anchor="center")
            st_txt = "✓ увиден" if nm in viewed else "нажми!"
            draw_text(surf, fm.current(12), st_txt, (r.centerx, r.bottom - 26), (128, 240, 156) if nm in viewed else (180, 198, 232), anchor="center")

        # Правая панель выбранной эмоции:
        rp = pygame.Rect(848, 86, 412, 556)
        draw_round_panel(surf, rp, fill=th["panel"], border=th["accent"], radius=16, width=3, shadow=True)
        nm = self.selected_key
        draw_text(surf, fm.get("pixeloid_bold", 26), nm, (rp.centerx, rp.y + 14), (255, 232, 130), anchor="midtop")

        raw = a.emotes.get(nm)
        if raw is not None:
            big = pygame.transform.scale(raw, (raw.get_width() * 6, raw.get_height() * 6))
            draw_round_panel(surf, pygame.Rect(rp.centerx - 90, rp.y + 62, 180, 180), fill=(22, 28, 48), border=th["accent2"], radius=18, width=2, shadow=False)
            surf.blit(big, big.get_rect(center=(rp.centerx, rp.y + 152)))

        pos_info = f"Эмоция №{self.emote_names.index(nm) + 1} из {len(self.emote_names)} · размер пака 19×19 px"
        draw_text(surf, fit_font(fm, pos_info, 13, rp.w - 24), pos_info, (rp.centerx, rp.y + 254), (190, 210, 240), anchor="center")

        tips_box = pygame.Rect(rp.x + 16, rp.y + 284, rp.w - 32, 122)
        draw_round_panel(surf, tips_box, fill=(20, 26, 44), border=(86, 116, 172), radius=10, width=1, shadow=False)
        if nm == "skull":
            clicks = int(self.app.profile.stat("emotion_skull_clicks"))
            t_tip = (f"Это тот самый череп! Ходят слухи, что он любит, когда по нему кликают много-много раз подряд...\n\n"
                     f"Нажатий на череп: {clicks}")
            draw_text_lines(surf, fm.current(14, bold=True), t_tip, (tips_box.x + 12, tips_box.y + 10), tips_box.w - 24, color=(236, 222, 255), line_height=20, max_lines=6)
        else:
            draw_text_lines(surf, fm.current(14), "Нажимай на любые эмоции в сетке слева — они откроются в профиле и взлетают над окном целым облаком частиц! Но один из смайлов (череп) здесь точно не простой...",
                            (tips_box.x + 12, tips_box.y + 10), tips_box.w - 24, color=(228, 238, 255), line_height=20, max_lines=5)

        draw_buttons(surf, [self.burst_btn, self.skull_btn], self.app)
        draw_text(surf, fm.current(12), "Музыка в галерее — Sketchbook", (rp.centerx, rp.bottom - 32), (182, 210, 240), anchor="midtop")

        self._draw_pager(surf)


class CursorsScene(BaseScene):
    """ВСЕ 220 курсоров Kenney (tile_0000..tile_0219) одной большой сеткой на одном экране!

    В паке ровно 220 слотов, из которых 38 — пустые плитки (`EMPTY_CURSOR_INDICES`). Здесь мы показываем все 220 слотов
    с их настоящими номерами 0..219, явно подписываем пустые слоты и даём выбрать любой НЕпустой курсор в меню или прицел в бой.
    Открытие этой полной сетки честно выполняет описание достижения «Мышиный король» («Открыть полную сетку всех 220 курсоров...»).
    """

    name = "cursors_museum"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Музей курсоров — все 220 слотов пака", on_back=on_back)
        self.selected = int(app.settings.get("cursor_menu_id", 26))
        self.show_only_empty = False
        self.hint = "Кликни по любой ячейке слева — курсор появится в превью справа!"
        self.menu_cur_btn = Button((1038, 404, 214, 46), "Курсором в меню", self.choose_menu, style="primary", font_size=15, button_id="cur_choose_menu")
        self.battle_cur_btn = Button((1038, 458, 214, 46), "Прицелом в бою", self.choose_battle, style="accent", font_size=15, button_id="cur_choose_battle")
        self.reset_cur_btn = Button((1038, 512, 214, 46), "Стандарт (26 / 122)", self.reset_cursors, style="dark", font_size=14, button_id="cur_reset")
        self.filter_empty_btn = Button((1038, 564, 214, 46), "Только 38 пустых", self.toggle_empty_filter, style="dark", font_size=14, button_id="cur_filter_empty")

    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"
        # Полная сетка из 220 слотов действительно открыта и нарисована на экране:
        self.app.achievements.give_progress("cursors_220", 220)

    def choose_menu(self) -> None:
        cid = self.selected
        if cid in EMPTY_CURSOR_INDICES:
            self.hint = f"Слот №{cid} — пустой в исходном паке! У него 0 пикселей — выбери любой нарисованный."
            self.app.sounds.play_synth("ui_error", volume=0.6)
            return
        self.app.settings.set("cursor_menu_id", cid)
        self.app.cursor_ctrl.chosen_menu_cursor = cid
        self.hint = f"Курсор №{cid} теперь стоит в меню (виден прямо сейчас рядом с мышью!)."
        self.app.sounds.play_synth("ui_toggle", volume=0.9)

    def choose_battle(self) -> None:
        cid = self.selected
        if cid in EMPTY_CURSOR_INDICES:
            self.hint = f"Слот №{cid} пустой — бой без прицела не оставим! Выбери непустой слот."
            self.app.sounds.play_synth("ui_error", volume=0.6)
            return
        self.app.settings.set("cursor_crosshair_id", cid)
        self.app.cursor_ctrl.chosen_battle_cursor = cid
        self.hint = f"Прицел №{cid} назначен для боя (проверь — он покажется в бою под мышью)!"
        self.app.sounds.play_synth("ui_toggle", volume=0.9)

    def reset_cursors(self) -> None:
        self.app.settings.set("cursor_menu_id", 26)
        self.app.settings.set("cursor_crosshair_id", 122)
        self.app.cursor_ctrl.chosen_menu_cursor = None
        self.app.cursor_ctrl.chosen_battle_cursor = None
        self.hint = "Возвращены стандартные курсоры пака: стрелка №26 в меню и перекрестие №122 в бою."

    def toggle_empty_filter(self) -> None:
        self.show_only_empty = not self.show_only_empty

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons([self.menu_cur_btn, self.battle_cur_btn, self.reset_cur_btn, self.filter_empty_btn, self.back_btn], self.app)
        if inp.mouse_pressed(1) and not self.show_only_empty:
            mx, my = inp.mouse_pos
            # 20 колонок (шаг 50 от x=16 до 1016), 11 рядов (шаг 46 от y=88 до 594):
            if 16 <= mx < 16 + 20 * 50 and 88 <= my < 88 + 11 * 46:
                col = (mx - 16) // 50
                row = (my - 88) // 46
                cid = row * 20 + col
                if 0 <= cid < 220:
                    self.selected = cid
                    self.app.sounds.play_synth("ui_hover", volume=0.4, cooldown=0.04)
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        a = self.app.assets

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        mcur = int(self.app.settings.get("cursor_menu_id", 26))
        bcur = int(self.app.settings.get("cursor_crosshair_id", 122))
        _museum_header_texts(surf, self.app, "Музей курсоров: 220 слотов (20 × 11)", f"Меню: №{mcur} · Прицел: №{bcur}", (255, 220, 120), th["text"])

        # Рисуем полную сетку 20×11 = 220 слотов в кэшированный слой (перерисовывается только при смене выбора/курсора/шрифта).
        grid_key = (self.selected, mcur, bcur, self.app.settings.get("font_id", "pixeloid"))
        grid_cache = getattr(self, "_grid_cache", None)
        if grid_cache is None or getattr(self, "_grid_cache_key", None) != grid_key:
            grid_w, grid_h = 20 * 50, 11 * 46
            grid_surf = pygame.Surface((grid_w, grid_h), pygame.SRCALPHA)
            for row in range(11):
                for col in range(20):
                    cid = row * 20 + col
                    cx = col * 50
                    cy = row * 46
                    is_empty = cid in EMPTY_CURSOR_INDICES
                    sel = (cid == self.selected)
                    cell_fill = (16, 18, 28) if is_empty else (32, 38, 58)
                    bcol = (255, 224, 96) if sel else ((38, 42, 60) if is_empty else (62, 72, 104))
                    pygame.draw.rect(grid_surf, cell_fill, (cx + 1, cy + 1, 48, 44), border_radius=4)
                    pygame.draw.rect(grid_surf, bcol, (cx + 1, cy + 1, 48, 44), width=2 if sel else 1, border_radius=4)
                    if cid == mcur and cid not in EMPTY_CURSOR_INDICES:
                        pygame.draw.circle(grid_surf, (110, 255, 150), (cx + 7, cy + 8), 3)
                    if cid == bcur and cid not in EMPTY_CURSOR_INDICES:
                        pygame.draw.circle(grid_surf, (120, 210, 255), (cx + 14, cy + 8), 3)
                    if is_empty:
                        pygame.draw.rect(grid_surf, (56, 62, 86), (cx + 17, cy + 6, 16, 16), width=1)
                    else:
                        grid_surf.blit(a.cursor_surface(cid, 28), (cx + 11, cy + 1))
                    draw_text(grid_surf, fm.current(10), str(cid), (cx + 25, cy + 31), (118, 126, 152) if is_empty else (206, 218, 242), anchor="center")
            self._grid_cache = grid_surf
            self._grid_cache_key = grid_key
            grid_cache = grid_surf
        surf.blit(grid_cache, (16, 88))

        # Подписи под сеткой — чётко и без пересечений:
        draw_text(surf, fm.current(13, bold=True),
                  f"Пустых слотов в паке: {len(EMPTY_CURSOR_INDICES)} (38 пустых!) · Непустых: {220 - len(EMPTY_CURSOR_INDICES)} из 220",
                  (520, 602), (255, 214, 132), anchor="center")
        draw_text_lines(surf, fm.current(12),
                        "Жёлтая рамка — выбранный слот · зелёная точка — текущий курсор меню · синяя точка — текущий прицел боя. Пустые слоты (тёмные) содержат полностью прозрачную картинку 16×16 — это пустые места в оригинальном наборе Kenney Cursor Pixel Pack, мы их не выдумываем, а показываем все по-честному с номером слота!",
                        (18, 620), 1000, color=(204, 220, 248), line_height=17, max_lines=3)

        # Правая панель превью:
        rp = pygame.Rect(1030, 84, 230, 588)
        draw_round_panel(surf, rp, fill=th["panel"], border=th["accent"], radius=14, width=2, shadow=True)
        cid = self.selected
        draw_text(surf, fm.current(16, bold=True), f"Слот №{cid}", (rp.centerx, rp.y + 12), (255, 224, 126), anchor="midtop")

        prev_box = pygame.Rect(rp.centerx - 58, rp.y + 44, 116, 116)
        draw_round_panel(surf, prev_box, fill=(18, 22, 36), border=th["border"], radius=12, width=2, shadow=False)
        if cid in EMPTY_CURSOR_INDICES:
            pygame.draw.rect(surf, (110, 118, 150), (prev_box.centerx - 24, prev_box.centery - 24, 48, 48), width=2, border_radius=6)
            draw_text(surf, fm.current(13, bold=True), "ПУСТО", (prev_box.centerx, prev_box.bottom - 30), (160, 170, 206), anchor="center")
        else:
            surf.blit(a.cursor_surface(cid, 80), a.cursor_surface(cid, 80).get_rect(center=prev_box.center))

        status_t = "Пустой слот пака (0 px)" if cid in EMPTY_CURSOR_INDICES else "Рисованный курсор (16×16)"
        draw_text(surf, fit_font(fm, status_t, 13, rp.w - 16, bold=True), status_t, (rp.centerx, rp.y + 172), (255, 170, 170) if cid in EMPTY_CURSOR_INDICES else (150, 248, 182), anchor="center")

        hb = pygame.Rect(rp.x + 8, rp.y + 202, rp.w - 16, 118)
        draw_round_panel(surf, hb, fill=(20, 26, 42), border=(70, 90, 130), radius=10, width=1, shadow=False)
        draw_text_lines(surf, fm.current(11), self.hint, (hb.x + 8, hb.y + 8), hb.w - 16, color=(230, 238, 255), line_height=16, max_lines=7)

        self.filter_empty_btn.text = "Список всех 220" if self.show_only_empty else "Про 38 пустых"
        draw_buttons(surf, [self.menu_cur_btn, self.battle_cur_btn, self.reset_cur_btn, self.filter_empty_btn], self.app)

        # Если включена кнопка «Про 38 пустых» — показываем модалку со списком номеров всех 38 пустых слотов:
        if self.show_only_empty:
            er = pygame.Rect(260, 150, 760, 420)
            draw_round_panel(surf, er, fill=(22, 20, 38), border=(255, 210, 100), radius=18, width=3, shadow=True)
            draw_text(surf, fm.get("pixeloid_bold", 23), "Все 38 пустых слотов курсорного пака", (er.centerx, er.y + 18), (255, 222, 128), anchor="midtop")
            nums = sorted(EMPTY_CURSOR_INDICES)
            # Выводим их читаемой таблицей по 10 штук в строке (4 строки) плюс подпись каждого номера «пусто» не нужна — рисуем сами 38 пустых плиток с подписями «Пустой №...» в сетке 10×4:
            for idx, cid_n in enumerate(nums):
                c_i, r_i = idx % 10, idx // 10
                bx = er.x + 24 + c_i * 72
                by = er.y + 66 + r_i * 68
                draw_round_panel(surf, (bx, by, 64, 60), fill=(12, 14, 24), border=(96, 104, 138), radius=8, width=1, shadow=False)
                draw_text(surf, fm.current(13, bold=True), "∅", (bx + 32, by + 6), (150, 158, 192), anchor="midtop")
                draw_text(surf, fm.current(11), f"№{cid_n}", (bx + 32, by + 34), (228, 232, 250), anchor="midtop")
            draw_text(surf, fm.current(12), "Каждый из этих 38 слотов реально прозрачный — проверено попиксельно!",
                      (er.centerx, er.bottom - 44), (190, 212, 246), anchor="center")


class SoundsMuseumScene(PagedButtonsMixin, BaseScene):
    """80 мем-звуков: сетка 16 карточек (4×4) на 5 страницах. Каждый звук играется из `.ogg` через `SoundBank.play_meme`."""

    name = "sounds_museum"

    PRETTY = {
        "donat-busamu-zadonatili": "Донат Бусаму — «Задонатили?!»",
        "roblox-death-sound_1": "Roblox — классический «Оу!»",
        "parry-ultrakill": "ULTRAKILL — звук парирования!",
        "roko-ata-napa": "Роко ата напа",
        "smekhuiatina": "Смехуятина (смешно по мнению чата)",
        "parry-ultrakill1": "ULTRAKILL — парари №2",
        "vista-error": "Ошибка Windows / Vista",
        "vista-warning": "Предупреждение Windows",
        "duhoy": "Духовой сигнал чата",
        "dua-lipa-hiseni": "Музыкальный мем чата",
    }

    def __init__(self, app, on_back=None) -> None:
        BaseScene.__init__(self, app, title="Музей звуков — 80 мемов (.ogg)", on_back=on_back)
        self.sounds_keys = sorted(app.sounds.meme_keys())
        self._init_pager(max(1, len(self.sounds_keys)), per_page=16, y=658)
        self.last_played = ""
        self.last_t = 0.0
        self.rng = random.Random(2024)
        self.rand_btn = Button((24, 602, 202, 42), "Случайный мем!", self.play_random, style="primary", font_size=16, button_id="snd_random")
        self.stop_btn = Button((238, 602, 192, 42), "Стоп всё (тишина)", self.stop_all, style="danger", font_size=15, button_id="snd_stop")
        self._card_rects: list[tuple[pygame.Rect, str]] = []

    def pretty(self, key: str) -> str:
        return self.PRETTY.get(key, key.replace("-", " ").replace("_", " "))

    def play_key(self, key: str) -> None:
        self.last_played = key
        self.last_t = 3.0
        # `cooldown=0.0` — музей звуков специально обязан играть при каждом клике пользователя!
        self.app.sounds.play_meme(key, volume=1.0, cooldown=0.0)
        self.app.achievements.note_museum_sound(key)
        names = [k for k in ("laughing", "yay", "drunk", "wink") if k in self.app.assets.emotes]
        if names:
            self.app.emote_sys.emit(names, 640, 400, count=6, spread_x=260, speed=170, up_bias=-120, life=1.5, scale=1.0, world_space=False)

    def play_random(self) -> None:
        if self.sounds_keys:
            self.play_key(self.rng.choice(self.sounds_keys))

    def stop_all(self) -> None:
        self.app.sounds.stop_all_effects()
        # Внимание: в музее звуков `stop_all_effects` не трогает `pygame.mixer.music` — Sketchbook продолжает играть!

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.last_t = max(0.0, self.last_t - dt)
        self._update_pager(inp)
        handle_buttons([self.rand_btn, self.stop_btn, self.back_btn], self.app)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, k in self._card_rects:
                if r.collidepoint(mx, my):
                    self.play_key(k)
                    break
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        known = set(self.app.profile.data["stats"].get("museum_sound_names", []))

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=th["border"], radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        draw_text(surf, fm.get("pixeloid_bold", 24), f"Музей звуков: {len(self.sounds_keys)} мемов", (164, 20), th["text"])
        draw_text(surf, fm.current(14, bold=True), f"Услышано разных: {len(known)} / {len(self.sounds_keys)}", (1246, 26), (255, 222, 120), anchor="topright")

        self._card_rects = []
        start = self.page * self.per_page
        for i, key in enumerate(self.sounds_keys[start:start + self.per_page]):
            col, row = i % 4, i // 4
            r = pygame.Rect(18 + col * 312, 82 + row * 128, 300, 118)
            self._card_rects.append((r, key))
            active = (self.last_t > 0 and key == self.last_played)
            draw_round_panel(surf, r, fill=(52, 34, 70) if active else th["panel"], border=(255, 214, 96) if active else th["border"], radius=12, width=3 if active else 2, shadow=True)

            # Иконка динамика, нарисованная векторно (чистая пиксельная иконка, не квадрат):
            sx, sy = r.x + 24, r.y + 24
            draw_round_panel(surf, (r.x + 10, r.y + 10, 38, 38), fill=(26, 32, 54), border=(96, 136, 200), radius=8, width=1, shadow=False)
            pygame.draw.rect(surf, (170, 225, 255), (sx - 4, sy - 4, 7, 8))
            pygame.draw.polygon(surf, (170, 225, 255), [(sx + 2, sy - 4), (sx + 8, sy - 10), (sx + 8, sy + 10), (sx + 2, sy + 4)])
            pygame.draw.arc(surf, (255, 220, 110), (sx + 4, sy - 8, 12, 16), -0.9, 0.9, width=2)

            lbl = self.pretty(key)
            draw_text_lines(surf, fit_font(fm, lbl.split()[0] if lbl else key, 14, 200, bold=True), lbl, (r.x + 58, r.y + 12), 228,
                            color=(245, 244, 255), line_height=19, max_lines=3)

            # Внизу карточки статус прослушивания и номер в паке — НИЖЕ текста (начинается с y+88, а 3 строки заканчиваются на y+12+38=50!):
            st_txt = "✓ уже слушал" if key in known else "▶ нажми, чтобы услышать"
            draw_text(surf, fit_font(fm, st_txt, 12, 184, bold=True), st_txt, (r.x + 12, r.bottom - 24),
                      (128, 246, 158) if key in known else (176, 204, 246))
            draw_text(surf, fm.current(11), f"#{start + i + 1}", (r.right - 10, r.bottom - 22), (158, 176, 214), anchor="topright")

        # Нижняя полоса (y=596..646) строго ВЫШЕ пагинации (пагинация на y=652..692):
        draw_round_panel(surf, (14, 596, 1248, 48), fill=th["panel"], border=th["border"], radius=10, width=1, shadow=False)
        draw_buttons(surf, [self.rand_btn, self.stop_btn], self.app)
        lp_txt = f"Последний запущен: «{self.pretty(self.last_played)}» (клик — ещё раз!)" if self.last_played else "Нажми на карточку мема — прозвучит его .ogg из пака! Громкость меняется в Настройках → Звук."
        draw_text(surf, fit_font(fm, lp_txt, 14, 770, bold=True), lp_txt, (454, 612), (255, 230, 154))

        self._draw_pager(surf)


# Точные расшифровки 5 реальных скриншотов Telegram — сверены попиксельно с `a.telegram_shots`!
EVIDENCE_ITEMS = [
    {
        "stem": "fat-лох",
        "title": "«А ты лох пузатый» — фундамент вселенной босса",
        "author": "Ведешкин Сергей",
        "time": "13:02 (9 просмотров)",
        "quote": "«А ты лох пузатый»",
        "lines": [
            "Ведешкин Сергей пишет сообщение:",
            "«А ты лох пузатый» (13:02).",
            "Слово «пузатый» на скрине написано именно так — без мягкого знака.",
        ],
        "lore": "Эта самая фраза потом перекочевала и в заголовок нашей VHS-смерти («Ну ты и лох пузатый...»), и в название хардкорной сложности!",
    },
    {
        "stem": "king-of-ai",
        "title": "«король нейронки» и «нейронка не заменит родителей»",
        "author": "Ведешкин Сергей (два сообщения подряд)",
        "time": "19:14 (8 просмотров)",
        "quote": "«король нейронки» — «нейронка не заменит родителей»",
        "lines": [
            "Первое сообщение: «король нейронки» (19:14).",
            "Второе сообщение под ним: «нейронка не заменит родителей».",
        ],
        "lore": "Две легендарные реплики Сергея про нейросети. Слова «король нейронки» и «нейронка не заменит родителей» мы сохранили дословно!",
    },
    {
        "stem": "lowkeyatsundere",
        "title": "Твин-реплай про Аню и «смеяйца»",
        "author": "Ведешкин Сергей (ответ на реплай)",
        "time": "19:18 (7 и 8 просмотров)",
        "quote": "«даун ты шутишь про аню под столом уже месяц и думаешь что это кому то смефно» / «ты хоть раз видел что бы с этой шутки хоть кто то смеяйца»",
        "lines": [
            "В цитируемой шапке (реплай): собеседник —",
            "«а нахуя ты шутишь про родителей».",
            "Ответ Сергея, первая реплика: «даун ты шутишь про аню под столом уже месяц и думаешь что это кому то смефно».",
            "Вторая реплика: «ты хоть раз видел что бы с этой шутки хоть кто то смеяйца».",
        ],
        "lore": "ВАЖНО: на скрине в оригинале действительно написано «смефно» (с буквой Ф!) и «смеяйца». Мы не стали это «исправлять», потому что смешно именно в оригинале.",
    },
    {
        "stem": "okak",
        "title": "Великое «окакъ»",
        "author": "Ведешкин Сергей",
        "time": "17:24 (19 просмотров)",
        "quote": "«окакъ»",
        "lines": [
            "Ведешкин Сергей отправляет одно слово:",
            "«окакъ» (17:24, 19 просмотров).",
        ],
        "lore": "Самое короткое и самое частое сообщение Сергея. Оно есть и вариантом вежливого ответа в интро, и секретной пасхалкой «окакъ» в главном меню!",
    },
    {
        "stem": "wtf",
        "title": "Ответ в чате — «Чо за хуйня ебаня»",
        "author": "Ведешкин Сергей (ответ на «Это пиздец.....»)",
        "time": "18:45 (8 просмотров)",
        "quote": "«Чо за хуйня ебаня»",
        "lines": [
            "Реплай на: собеседник — «Это пиздец.....»",
            "(пять точек на скрине — как есть).",
            "Ответ Сергея дословно: «Чо за хуйня ебаня» (18:45).",
        ],
        "lore": "Слова «ебаня» на последнем скрине написано именно с буквой «я» в конце — «ебаня», а не «ебаная»! Сверено по пикселям оригинала.",
    },
]


class EvidenceScene(BaseScene):
    """5 скринов Telegram: и сами оригиналы (клик — модалка с чистым крупным скрином!), и текстовые расшифровки рядом."""

    name = "evidence_museum"

    def __init__(self, app, on_back=None) -> None:
        super().__init__(app, title="Вещдоки — 5 скринов из переписки Telegram", on_back=on_back)
        self.viewing_idx: int | None = None
        self.close_modal_btn = Button((1044, 50, 182, 44), "Закрыть [Esc]", self.close_modal, style="dark", font_size=16, button_id="ev_close")
        self._shot_map = {stem: s for stem, s in app.assets.telegram_shots}
        self._row_rects: list[tuple[pygame.Rect, int]] = []

    def open_modal(self, idx: int) -> None:
        self.viewing_idx = idx
        stem = EVIDENCE_ITEMS[idx]["stem"]
        viewed = self.app.profile.data.setdefault("viewed_evidence", [])
        if stem not in viewed:
            viewed.append(stem)
            self.app.profile.save()
        self.app.sounds.play_synth("ui_toggle", volume=0.85)

    def close_modal(self) -> None:
        self.viewing_idx = None
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        if self.viewing_idx is not None:
            handle_buttons([self.close_modal_btn], self.app)
            if inp.esc_pressed() or inp.mouse_pressed(3):
                self.close_modal()
            if inp.scancode_pressed(pygame.KSCAN_RIGHT) or inp.scancode_pressed(pygame.KSCAN_DOWN):
                self.open_modal((self.viewing_idx + 1) % len(EVIDENCE_ITEMS))
            elif inp.scancode_pressed(pygame.KSCAN_LEFT) or inp.scancode_pressed(pygame.KSCAN_UP):
                self.open_modal((self.viewing_idx - 1) % len(EVIDENCE_ITEMS))
            return
        handle_buttons([self.back_btn], self.app)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, idx in self._row_rects:
                if r.collidepoint(mx, my):
                    self.open_modal(idx)
                    break
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        th = current_theme(self.app.settings)
        fm = self.app.fonts

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=(120, 212, 255), radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        viewed_n = len(set(self.app.profile.data.get("viewed_evidence", [])))
        _museum_header_texts(surf, self.app, "Вещдоки: 5 скринов Telegram", f"Рассмотрено: {viewed_n} / 5 · клик — открыть!", (255, 222, 120), (182, 234, 255))

        self._row_rects = []
        for i, item in enumerate(EVIDENCE_ITEMS):
            r = pygame.Rect(20, 82 + i * 120, 1240, 110)
            self._row_rects.append((r, i))
            seen = item["stem"] in self.app.profile.data.get("viewed_evidence", [])
            draw_round_panel(surf, r, fill=th["panel"], border=(118, 216, 255) if seen else th["border"], radius=12, width=2, shadow=True)

            # Миниатюра скрина — строго в своей рамке (x=30..252, y+10..y+100), НЕ перекрывается текстом:
            s = self._shot_map.get(item["stem"])
            mini_box = pygame.Rect(r.x + 10, r.y + 10, 232, 90)
            draw_round_panel(surf, mini_box, fill=(12, 20, 18), border=(64, 104, 88), radius=8, width=1, shadow=False)
            if s is not None:
                sc = min((mini_box.w - 10) / max(1, s.get_width()), (mini_box.h - 8) / max(1, s.get_height()))
                tw, thh = max(1, int(s.get_width() * sc)), max(1, int(s.get_height() * sc))
                surf.blit(get_smooth_scaled(s, (tw, thh)), (mini_box.centerx - tw // 2, mini_box.centery - thh // 2))

            tx = r.x + 256
            draw_text(surf, fit_font(fm, f"Вещдок №{i + 1} · {item['title']}", 17, 820, bold=True),
                      f"Вещдок №{i + 1} · {item['title']}", (tx, r.y + 8), (255, 224, 124))
            draw_text(surf, fm.current(11, bold=True), item["stem"], (r.right - 12, r.y + 12), (168, 198, 240), anchor="topright")

            # Под каждым названием — самая важная ЦИТАТА крупно, а ниже короткое пояснение:
            draw_text_lines(surf, fit_font(fm, item["quote"], 13, 760, bold=True), item["quote"], (tx, r.y + 34), 980,
                            color=(244, 250, 255), line_height=20, max_lines=2)
            draw_text(surf, fm.current(11), f"{item['time']}  ·  {item['stem']}", (tx, r.y + 86), (156, 198, 218))

        if self.viewing_idx is not None:
            self._draw_modal(surf, self.viewing_idx)

    def _draw_modal(self, surf: pygame.Surface, idx: int) -> None:
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((6, 8, 18, 226))
        surf.blit(veil, (0, 0))
        fm = self.app.fonts
        item = EVIDENCE_ITEMS[idx]

        panel = pygame.Rect(24, 28, 1232, 664)
        draw_round_panel(surf, panel, fill=(20, 26, 42), border=(120, 212, 255), radius=18, width=3, shadow=True)
        draw_text(surf, fit_font(fm, f"ВЕЩДОК №{idx + 1}: {item['title']}", 20, 950, bold=True),
                  f"ВЕЩДОК №{idx + 1}: {item['title']}", (48, 46), (255, 226, 130))
        draw_text(surf, fm.current(13), f"Номер слота/файла в паке: {item['stem']}  ·  ← → — листать вещдоки", (48, 82), (186, 214, 248))

        # Левая зона — только оригинальный скриншот на чистом тёмном подиуме, без единой надписи поверх него!
        pic_area = pygame.Rect(44, 112, 846, 550)
        draw_round_panel(surf, pic_area, fill=(10, 14, 24), border=(66, 118, 108), radius=12, width=2, shadow=False)
        s = self._shot_map.get(item["stem"])
        if s is not None:
            sc = min(2.3, (pic_area.w - 28) / max(1, s.get_width()), (pic_area.h - 60) / max(1, s.get_height()))
            tw, thh = max(1, int(round(s.get_width() * sc))), max(1, int(round(s.get_height() * sc)))
            big = pygame.transform.scale(s, (tw, thh))
            surf.blit(big, big.get_rect(center=(pic_area.centerx, pic_area.centery - 12)))
        draw_text(surf, fm.current(13), f"Оригинальный скрин из пака: {item['stem']} ({s.get_width() if s else 0}×{s.get_height() if s else 0} px)",
                  (pic_area.centerx, pic_area.bottom - 28), (150, 200, 224), anchor="center")

        # Правая зона — точные цитаты и пояснения (отдельная колонка, текст никогда не на скрине):
        tx_panel = pygame.Rect(906, 112, 328, 550)
        draw_round_panel(surf, tx_panel, fill=(28, 36, 56), border=(110, 160, 232), radius=12, width=2, shadow=False)
        draw_text(surf, fit_font(fm, "Автор: Ведешкин Сергей", 15, tx_panel.w - 24, bold=True), "Автор: Ведешкин Сергей", (tx_panel.x + 14, tx_panel.y + 14), (255, 206, 132))
        draw_text_lines(surf, fm.current(12), item["time"], (tx_panel.x + 14, tx_panel.y + 38), tx_panel.w - 28, color=(172, 206, 238), line_height=17, max_lines=2)

        draw_text_lines(surf, fm.current(13, bold=True), "\n".join(item["lines"]), (tx_panel.x + 14, tx_panel.y + 84), tx_panel.w - 28,
                        color=(244, 248, 255), line_height=20, max_lines=12)

        lr = pygame.Rect(tx_panel.x + 12, tx_panel.bottom - 186, tx_panel.w - 24, 172)
        draw_round_panel(surf, lr, fill=(18, 28, 30), border=(110, 224, 152), radius=10, width=1, shadow=False)
        draw_text_lines(surf, fm.current(12), item["lore"], (lr.x + 10, lr.y + 10), lr.w - 20, color=(210, 248, 220), line_height=17, max_lines=9)

        draw_buttons(surf, [self.close_modal_btn], self.app)


class CinemaScene(PagedButtonsMixin, BaseScene):
    """Видео-кинотеатр на все видео пака `VIDEO_IDS` (страницы по 9: превью первого кадра, название,
    звуковые бейджи — homelander СТРОГО без звука!)."""

    name = "cinema"

    def __init__(self, app, on_back=None) -> None:
        from game.video_player import VIDEO_IDS
        super().__init__(app, title=f"Мем-кинотеатр — {len(VIDEO_IDS)} видео из пака", on_back=on_back)
        from game.video_player import VideoStream, load_video_manifest
        self.video_ids = list(VIDEO_IDS)
        self._init_pager(max(1, len(self.video_ids)), per_page=9, y=686)
        self.manifest = load_video_manifest()
        self._thumbs: dict[str, pygame.Surface | None] = {}
        for vid in self.video_ids:
            self._thumbs[vid] = self._grab_thumb(vid)
        self._card_rects: list[tuple[pygame.Rect, str]] = []
        # Клип z.mp4 в кинотеатре — ТОЛЬКО через подтверждение «ВНИМАНИЕ: ЗВУК ВЛАДА»:
        self.vlad_warn_modal = False
        self.mod_ok = Button((360, 486, 290, 54), "Я готов — включай!", self.confirm_vlad_video, style="danger", font_size=17, button_id="cin_vlad_mod_ok")
        self.mod_cancel = Button((666, 486, 286, 54), "Лучше не надо [Esc]", self.cancel_vlad_modal, style="dark", font_size=16, button_id="cin_vlad_mod_cancel")

    def _grab_thumb(self, vid: str) -> pygame.Surface | None:
        try:
            from game.video_player import load_video_manifest, VideoStream
            m = load_video_manifest()
            entry = m.get(vid)
            if not entry:
                return None
            st = VideoStream(vid, entry)
            t_probe = min(1.2, max(0.1, float(entry.get("duration", 2.0)) * 0.25))
            fr = st.frame_at(t_probe)
            out = fr.copy() if fr is not None else None
            st.close()
            return out
        except Exception:
            return None

    def open_video(self, vid_id: str) -> None:
        # z.mp4 — очень громкий клип: ни в музее, ни в кинотеатре не стартует без явного предупреждения об опасном звуке!
        if vid_id == "vlad_z":
            self.vlad_warn_modal = True
            self.app.sounds.play_synth("ui_toggle", volume=0.9)
            return
        self.app.open_video(vid_id, on_close=None, origin_scene=self)

    def confirm_vlad_video(self) -> None:
        self.vlad_warn_modal = False
        # App.open_video -> VideoOverlay сам ставит Sketchbook на паузу и включает дорожку vlad_z с loud=True!
        self.app.open_video("vlad_z", on_close=None, origin_scene=self)

    def cancel_vlad_modal(self) -> None:
        self.vlad_warn_modal = False
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        if self.vlad_warn_modal:
            handle_buttons([self.mod_ok, self.mod_cancel], self.app)
            if inp.esc_pressed():
                self.cancel_vlad_modal()
            return
        handle_buttons([self.back_btn], self.app)
        self._update_pager(inp)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for r, vid in self._card_rects:
                if r.collidepoint(mx, my):
                    self.open_video(vid)
                    break
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        from game.video_player import VIDEO_TITLES, VIDEO_NOTES
        draw_bg(surf, self.app, variant="bar")
        th = current_theme(self.app.settings)
        fm = self.app.fonts

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=(232, 140, 214), radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        _museum_header_texts(surf, self.app, f"Мем-кинотеатр: {len(self.video_ids)} видео из пака", "Музыка меню ставится на паузу", (214, 232, 255), (255, 214, 242))

        self._card_rects = []
        _start = self.page * self.per_page
        for i, vid in enumerate(self.video_ids[_start:_start + self.per_page]):
            col, row = i % 3, i // 3
            r = pygame.Rect(22 + col * 412, 82 + row * 198, 402, 188)
            self._card_rects.append((r, vid))
            is_homelander = vid == "homelander"
            is_vlad = vid == "vlad_z"
            bcol = (128, 255, 168) if is_homelander else ((255, 110, 110) if is_vlad else (236, 142, 214))
            draw_round_panel(surf, r, fill=th["panel"], border=bcol, radius=14, width=3 if (is_homelander or is_vlad) else 2, shadow=True)

            # Левая колонка карточки (ширина 116px, x=r.x+12..r.x+128): превью сверху (y+12..y+130), кнопка «▶ Смотреть» под ним (y+136..y+170):
            pv = pygame.Rect(r.x + 12, r.y + 12, 116, 118)
            pygame.draw.rect(surf, (10, 12, 20), pv, border_radius=8)
            th_s = self._thumbs.get(vid)
            if th_s is not None:
                sc = min((pv.w - 6) / th_s.get_width(), (pv.h - 6) / th_s.get_height())
                tw, thh = max(1, int(th_s.get_width() * sc)), max(1, int(th_s.get_height() * sc))
                surf.blit(get_smooth_scaled(th_s, (tw, thh)), (pv.centerx - tw // 2, pv.centery - thh // 2))
            pygame.draw.rect(surf, bcol, pv, width=1, border_radius=8)

            br = pygame.Rect(r.x + 12, r.y + 136, 116, 34)
            draw_round_panel(surf, br, fill=bcol if not is_homelander else (30, 96, 54), border=bcol, radius=8, width=1, shadow=False)
            draw_text(surf, fit_font(fm, "▶ Смотреть", 13, br.w - 10, bold=True), "▶ Смотреть", br.center, (20, 20, 34) if not is_homelander else (230, 255, 236), anchor="center")

            # Правая колонка карточки: строго x = r.x+140 .. r.right-10 (по ширине tw_max), кнопка слева сюда НЕ заходит!
            tx = r.x + 140
            tw_max = r.w - 152
            title = VIDEO_TITLES.get(vid, vid)
            draw_text_lines(surf, fm.current(12, bold=True), title, (tx, r.y + 12), tw_max,
                            color=(255, 234, 150) if not (is_vlad or is_homelander) else bcol, line_height=16, max_lines=3)

            if is_homelander:
                badge_t, badge_c = "БЕЗ ЗВУКА (ни мелодии, ничего!)", (132, 255, 170)
            elif is_vlad:
                badge_t, badge_c = "Звук приглушён", (255, 126, 126)
            else:
                badge_t, badge_c = "Со звуком (.ogg)", (164, 224, 255)
            draw_text(surf, fit_font(fm, badge_t, 12, tw_max, bold=True), badge_t, (tx, r.y + 66), badge_c)

            info = self.manifest.get(vid, {})
            dur = float(info.get("duration", 0.0))
            dur_s = f"Длительность: {format_clock(dur)} ({dur:.1f} с)"
            draw_text(surf, fit_font(fm, dur_s, 11, tw_max), dur_s, (tx, r.y + 88), (198, 212, 244))

            # Заметка о видео — в свободном правом нижнем прямоугольнике (y+110..y+178), ПРАВЕЕ кнопки «▶ Смотреть»:
            note = VIDEO_NOTES.get(vid, "Из папки видео друзей — классика чата.")
            draw_text_lines(surf, fm.current(11), note, (tx, r.y + 112), tw_max, color=(210, 220, 244), line_height=14, max_lines=4)

        self._draw_pager(surf)

        # Модалка «ВНИМАНИЕ: ЗВУК ВЛАДА» для z.mp4 в кинотеатре — поверх сетки, не пропускает клики на карточки:
        if self.vlad_warn_modal:
            veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            veil.fill((8, 6, 16, 216))
            surf.blit(veil, (0, 0))
            mr = pygame.Rect(290, 166, 700, 390)
            draw_round_panel(surf, mr, fill=(36, 16, 28), border=(255, 110, 110), radius=20, width=4, shadow=True)
            draw_text(surf, fm.get("pixeloid_bold", 28), "ВНИМАНИЕ: ЗВУК ВЛАДА", (mr.centerx, mr.y + 20), (255, 118, 118), anchor="midtop")
            draw_text_lines(
                surf, fm.current(16),
                "Из кинотеатра ты запускаешь оригинальный z.mp4 Влада (11.9 секунды).\n\n"
                "1) Музыка Sketchbook на это время ставится на паузу.\n"
                "2) Звук приглушён; исходная дорожка громкая. Проверь громкость наушников.\n\n"
                "Запускаем?",
                (mr.x + 32, mr.y + 78), mr.w - 64, color=(255, 238, 238), line_height=24, max_lines=11)
            draw_buttons(surf, [self.mod_ok, self.mod_cancel], self.app)
