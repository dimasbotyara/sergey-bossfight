# -*- coding: utf-8 -*-
"""Контроллер сюжетных диалогов с печатающимся текстом, портретами, выбором ответов и частицами эмоций."""
from __future__ import annotations

import random
import re
from typing import Callable

import pygame

from game.core.config import (SPEAKER_ANYA, SPEAKER_FAMSUL, SPEAKER_NAVALNIY,
                                SPEAKER_PLAYER, SPEAKER_SAINT, SPEAKER_SERGEY)
from game.core.utils import draw_round_panel, draw_text, get_smooth_scaled

# Навальный: настроение реплики -> фото из assets/navalniy/ (1 — за решёткой,
# серьёзный; 2 — в худи, дружелюбный; 3 — клетчатая рубашка, стандартное).
# Одно фото используется и как портрет в диалоге, и как спрайт в мире Дня 3 —
# сцена выбирает его по той же карте (см. `_draw_nav_real` в day3.py).
NAVALNIY_MOOD_ASSET = {
    "soft": "2", "cheer": "2", "smug": "2",
    "serious": "1", "angry": "1",
    "default": "3",
}

# Настроения -> спрайт Сергея в стикер-карточке/вырезке и цвет имени
SERGEY_MOOD_SPRITE = {
    "smug": "chill2",
    "serious": "areyouserious",
    "angry": "shocked",
    "crazy": "tryingnottolaugh",
    "nervous": "tryingnottolaugh",
    "scared": "shocked",
    "drunk": "selfie",
    "defeat": "areyouserious",
    "default": "chill2",
}


class DialogueController:
    """Показывает сценарий реплик и отдаёт управление обратно в конце."""

    def __init__(self, app) -> None:
        self.app = app
        self.active = False
        self.script: list[dict] = []
        self.on_complete: Callable[[dict], None] | None = None
        self.line_index = 0
        self.visible_chars = 0.0
        self.current_full_len = 0
        self.emote_timer = 0.0
        self.time = 0.0
        self.rng = random.Random()
        self.choice_buttons: list[pygame.Rect] = []
        self.choice_labels: list[str] = []
        self.selected_choice: int | None = None
        self.line_started_sound_done = False
        self.can_skip_all = True
        self.allow_choices = False
        self.open_anim = 0.0
        self._skip_button_rect: pygame.Rect | None = None
        # Все сделанные выборы по ходу сценария (включая промежуточные,
        # с ветками): [{line_index, choice_index, choice_text}, ...].
        self.choice_history: list[dict] = []

    def start(
        self,
        script: list[dict],
        on_complete: Callable[[dict], None] | None = None,
        allow_skip: bool = True,
        allow_choices: bool = False,
    ) -> None:
        self.script = [self._normalize_line(line) for line in script
                       if line and line.get("text")]
        self.on_complete = on_complete
        self.can_skip_all = allow_skip
        self.allow_choices = allow_choices
        self.active = bool(self.script)
        self.line_index = 0
        self.visible_chars = 0.0
        self.time = 0.0
        self.open_anim = 0.0
        self.selected_choice = None
        self.choice_history = []
        self.choice_buttons.clear()
        self.choice_labels.clear()
        if self.active:
            self._enter_line()

    @staticmethod
    def _normalize_line(line: dict) -> dict:
        """Привести реплику к формату контроллера (who/text/...), не теряя полей.

        Сцены Дня 3 и редактор карт отдают строки в карт-формате
        (`name` вместо `who`), а ветки выбора (`choice_branches`) могут быть
        в любом из двух форматов — нормализуем рекурсивно, чтобы вставка
        ветки в сценарий при выборе не требовала ещё одной конвертации.
        """
        out = dict(line)
        if not out.get("who") and out.get("name"):
            out["who"] = out["name"]
        branches = out.get("choice_branches")
        if branches is None and out.get("branches") is not None:
            branches = out.get("branches")
        if isinstance(branches, (list, tuple)):
            normalized: list[list[dict]] = []
            for branch in branches:
                if isinstance(branch, (list, tuple)):
                    normalized.append([DialogueController._normalize_line(b)
                                       for b in branch if b and b.get("text")])
                else:
                    normalized.append([])
            out["choice_branches"] = normalized
        return out

    def stop(self) -> None:
        self.active = False
        self.script.clear()
        self.choice_buttons.clear()
        self.choice_labels.clear()

    def _is_choice_line(self, line: dict | None) -> bool:
        """Реплика с вопросами к игроку (варианты показываются после печати)."""
        return bool(self.allow_choices and line and line.get("is_choice_prompt")
                    and line.get("choices"))

    def _find_next_choice(self, start_index: int) -> int | None:
        """Индекс ближайшей реплики-выбора, начиная с `start_index`, или None."""
        for i in range(max(0, int(start_index)), len(self.script)):
            if self._is_choice_line(self.script[i]):
                return i
        return None

    def has_choice_ahead(self) -> bool:
        """Есть ли выбор в остатке сценария (или текущая реплика — выбор).

        По этому контроллер решает подпись кнопки пропуска: скип ведёт не в
        конец диалога, а на ближайший выбор (см. `skip_all`).
        """
        if self._is_choice_line(self.current_line):
            return True
        return self._find_next_choice(self.line_index + 1) is not None

    def skip_all(self) -> bool:
        """Пропуск вперёд. True — диалог завершился пропуском, False — нет.

        Если впереди по сценарию есть реплика с выбором, скип НЕ закрывает
        диалог, а прыгает на ближайший выбор (текст сразу допечатан, варианты
        уже на экране) — игрок обязан ответить сам. Если игрок и так стоит на
        выборе, скип лишь допечатывает текущую реплику. Диалог завершается
        пропуском (`{"skipped": True}`), только когда выбора впереди нет.
        """
        if not self.active:
            return False
        line = self.current_line
        if self._is_choice_line(line):
            self.visible_chars = float(self.current_full_len)
            return False
        target = self._find_next_choice(self.line_index + 1)
        if target is None:
            cb = self.on_complete
            self.stop()
            if cb:
                cb({"skipped": True})
            return True
        self.line_index = target
        self._enter_line()
        self.visible_chars = float(self.current_full_len)
        return False

    @property
    def current_line(self) -> dict | None:
        if not self.active or not self.script:
            return None
        if 0 <= self.line_index < len(self.script):
            return self.script[self.line_index]
        return None

    def _enter_line(self) -> None:
        line = self.current_line
        if line is None:
            return
        self.visible_chars = 0.0
        self.current_full_len = len(line.get("text", ""))
        self.time = 0.0
        self.emote_timer = 0.65
        self.line_started_sound_done = False
        # Сбрасываем выбор ответов для новой реплики — выбор появляется, когда реплика допечатана.
        # Выбор может стоять в любом месте сценария (не только в последней
        # реплике): после ответа диалог либо идёт дальше по общей ветке,
        # либо завершается, если следующих реплик нет.
        self.choice_labels = []
        if self._is_choice_line(line):
            self.choice_labels = list(line.get("choices", []))
        self.choice_buttons.clear()
        # Эмоции ВЫЛЕТАЮТ ЧАСТИЦАМИ из портрета говорящего сразу!
        self._spawn_dialogue_emotes(count=8, burst=True)

    def _portrait_screen_pos(self, who: str) -> tuple[float, float]:
        sh = self.app.canvas.get_height()
        # В draw() портрет каждого говорящего стоит в окне слева в центре pbox.centerx = 158
        return (158.0, float(sh - 178))

    def _spawn_dialogue_emotes(self, count: int = 5, burst: bool = False) -> None:
        line = self.current_line
        if line is None or self.app.emote_sys is None:
            return
        who = line.get("who", SPEAKER_SERGEY)
        em = line.get("emotes") or ["smileupsidedown"]
        px, py = self._portrait_screen_pos(who)
        if burst:
            # Разлетаются пучком из уголка портрета частицами по экрану!
            self.app.emote_sys.emit(
                em, px, py - 20, count=count, spread_x=26, spread_y=18,
                speed=210 if burst else 130, up_bias=-160, life=2.4, scale=1.05, grav=125.0,
            )
            for p in self.app.emote_sys.particles[-count:]:
                p.flicker = True  # рисуем поверх HUD/диалогов как экранные частицы

    def advance(self) -> None:
        if not self.active:
            return
        line = self.current_line
        if line is None:
            self.finish({})
            return
        # Если текст ещё не допечатан — допечатываем сразу и при открытых вариантах ждём выбор
        if self.visible_chars < self.current_full_len:
            self.visible_chars = float(self.current_full_len)
            if self.choice_labels:
                return
            return
        # Если на этой реплике требуется выбрать ответ — клик по пустому месту не пропускает его
        if self.choice_labels:
            return
        self.line_index += 1
        self.app.sounds.play_synth("ui_click", volume=0.7)
        if self.line_index >= len(self.script):
            self.finish({"skipped": False})
        else:
            self._enter_line()

    def choose(self, idx: int, record_choice: bool = True) -> None:
        if not self.active or not self.choice_labels:
            return
        if not (0 <= idx < len(self.choice_labels)):
            return
        text = self.choice_labels[idx]
        self.selected_choice = idx
        if record_choice:
            # По INTRO_CHOICES:
            #   0 — «Давай без понтов, Серёга. Поехали!» (боевой настрой, нейтральный)
            #   1 — «Смелый кот (громко и дерзко плюнуть в монитор).» (МАКСИМАЛЬНО дерзкий ответ!)
            #   2 — «Подождите, я сначала дочитаю сообщение про «окакъ».» (вежливый ответ!)
            is_rude = idx == 1 or "плюнуть" in text.lower()
            is_polite = idx == 2 or "про «окакъ»" in text.lower() or ("пожалуйста" in text.lower())
            if getattr(self, "suppress_achievements", False):
                is_rude = is_polite = False
            if is_rude:
                self.app.achievements.grant("rude_choice")
            elif is_polite:
                self.app.achievements.grant("polite_choice")
        self.app.sounds.play_synth("ui_toggle", volume=0.9)
        self.choice_history.append({
            "line_index": self.line_index,
            "choice_index": idx,
            "choice_text": text,
        })
        # Ветка выбранного ответа (choice_branches[idx]): вставляется сразу
        # после реплики-вопроса, дальше сценарий идёт по общим репликам.
        # Без ветки выбор просто отмечается — и либо заканчивается диалог
        # (вопрос стоял последним, прежнее поведение интро/Дня 1), либо
        # продолжается следующая реплика.
        line_now = self.current_line
        branches = line_now.get("choice_branches") if line_now else None
        branch: list[dict] = []
        if isinstance(branches, (list, tuple)) and 0 <= idx < len(branches) \
                and isinstance(branches[idx], (list, tuple)):
            branch = [dict(b) for b in branches[idx] if b and b.get("text")]
        if branch:
            at = self.line_index + 1
            self.script[at:at] = branch
        self.line_index += 1
        if self.line_index >= len(self.script):
            self.finish({
                "choice_index": idx,
                "choice_text": text,
                "skipped": False,
                "choice_history": list(self.choice_history),
                "choices": list(self.choice_history),
            })
        else:
            self._enter_line()

    def finish(self, info: dict) -> None:
        cb = self.on_complete
        self.stop()
        if cb:
            cb(info)

    def update(self, dt: float, input_state) -> None:
        if not self.active:
            return
        self.time += dt
        self.open_anim = min(1.0, self.open_anim + dt * 5.0)
        line = self.current_line
        if line is None:
            return

        # Печать символов (скорость из настроек, 0 -> мгновенно)
        speed = float(self.app.settings.get("dialogue_text_speed", 58))
        full_text = line.get("text", "")
        prev_int = int(self.visible_chars)
        if speed <= 1.0:
            self.visible_chars = float(len(full_text))
        elif self.visible_chars < len(full_text):
            self.visible_chars = min(float(len(full_text)), self.visible_chars + speed * dt)
            if int(self.visible_chars) != prev_int and int(self.visible_chars) % 3 == 0:
                self._blip_for_who(line.get("who", SPEAKER_SERGEY))
        # Когда весь текст открыт и это реплика с выбором — показываем 3 кнопки вариантов
        if int(self.visible_chars) >= len(full_text) and self.choice_labels and not self.choice_buttons:
            # строим кнопки при первом render (или прямо здесь на базе размера canvas)
            pass

        # Периодические эмоции частицами, пока висит строка диалога
        self.emote_timer -= dt
        if self.emote_timer <= 0:
            self.emote_timer = self.rng.uniform(0.8, 1.35)
            self._spawn_dialogue_emotes(count=self.rng.randint(2, 3), burst=False)

        # Управление
        if input_state.esc_pressed() and self.can_skip_all:
            # Esc в интро диалоге пропускает его целиком (в меню-паузе сам босс остаётся)
            if not getattr(self, "suppress_achievements", False):
                self.app.achievements.grant("skip_dialogue")
            self.skip_all()
            return
        if input_state.scancode_pressed(pygame.KSCAN_TAB) and self.can_skip_all:
            if not getattr(self, "suppress_achievements", False):
                self.app.achievements.grant("skip_dialogue")
            self.skip_all()
            return
        # Выбор варианта ответа клавишами 1, 2, 3 по скан-кодам (работает и в русской раскладке!)
        if self.choice_labels and self.visible_chars >= self.current_full_len:
            for idx_key, sc_const in enumerate((pygame.KSCAN_1, pygame.KSCAN_2, pygame.KSCAN_3)):
                if idx_key < len(self.choice_labels) and input_state.scancode_pressed(sc_const):
                    self.choose(idx_key)
                    return
        if input_state.space_pressed() or input_state.enter_pressed() or input_state.mouse_pressed(1):
            # Клик мышью: сначала проверяем, не нажали ли по кнопке пропуска или варианта выбора
            mx, my = input_state.mouse_pos
            sr = getattr(self, "_skip_button_rect", None)
            if self.can_skip_all and sr is not None and sr.collidepoint(mx, my) and input_state.mouse_pressed(1):
                if not getattr(self, "suppress_achievements", False):
                    self.app.achievements.grant("skip_dialogue")
                self.skip_all()
                return
            # Кнопки вариантов
            for i, r in enumerate(self.choice_buttons):
                if r.collidepoint(mx, my):
                    self.choose(i)
                    return
            self.advance()

    def _blip_for_who(self, who: str) -> None:
        snd = self.app.sounds
        if who == SPEAKER_SERGEY:
            snd.play_synth("voice_low", volume=0.85, cooldown=0.055, category="sfx")
        elif who == SPEAKER_PLAYER:
            snd.play_synth("voice_a", volume=0.8, cooldown=0.055, category="sfx")
        else:
            snd.play_synth("voice_b", volume=0.8, cooldown=0.055, category="sfx")

    # ------------------------------------------------------------------
    def _get_portrait(self, who: str, mood: str):
        """Целый узнаваемый портрет говорящего — голова/лицо НИКОГДА не обрезаются пополам."""
        assets = self.app.assets
        if who == SPEAKER_PLAYER:
            im = getattr(assets, "bob_big_portrait", None) or assets.bob_idle.get("down")
            return im, (75, 215, 255)
        if who == SPEAKER_ANYA:
            return (assets.anya_portrait or assets.anya_cut), (255, 160, 210)
        if who == SPEAKER_FAMSUL:
            anim = assets.famsul_cards.get(1) or assets.famsul_cards.get(4)
            if anim:
                fr = anim.frame_at(self.time)
                return fr, (244, 110, 186)
            return assets.famsul_sprite_frame(self.time), (244, 110, 186)
        if who == SPEAKER_SAINT:
            im = getattr(assets, "saint_portrait", None)
            if im is None:
                try:
                    from game.core.config import asset
                    p = asset("SAINT-TRIPPLE-T", "SAINT-TRIPPLE-T.png")
                    if p.exists():
                        im = pygame.image.load(str(p)).convert_alpha()
                        assets.saint_portrait = im
                except Exception:
                    im = None
            if im is not None:
                return im, (255, 246, 170)
        if who == SPEAKER_NAVALNIY:
            # Разные фото Навального по настроению реплики (см. NAVALNIY_MOOD_ASSET).
            # Портрет в рамке диалога уменьшается под рамку сам (см. `draw`),
            # поэтому широкие кадры (за решёткой) просто сожмутся — это ок.
            key = NAVALNIY_MOOD_ASSET.get(mood, "3")
            cache = getattr(assets, "navalny_portraits", None)
            if cache is None:
                cache = {}
                assets.navalny_portraits = cache
            if key not in cache:
                loaded = None
                try:
                    from game.core.config import asset as _asset
                    p = _asset("navalniy", f"{key}.png")
                    if p.exists():
                        loaded = pygame.image.load(str(p)).convert_alpha()
                except Exception:
                    loaded = None
                cache[key] = loaded
            im = cache.get(key)
            if im is not None:
                return im, (150, 230, 180)
        mood_keys = {
            "smug": "chill2", "serious": "areyouserious", "angry": "areyouserious",
            "crazy": "tryingnottolaugh", "nervous": "sybau-shutyourbitchassup",
            "scared": "shocked", "drunk": "tryingnottolaugh", "defeat": "ohhiunderstanditnow",
            "smirk": "areyouserious", "soft": "shocked", "run": "sybau-shutyourbitchassup",
            "cheer": "tryingnottolaugh", "default": "chill2",
        }
        key = mood_keys.get(mood, mood_keys["default"])
        if who == SPEAKER_SERGEY and key in assets.sergey_big and key != "chill2":
            return assets.sergey_big[key], (255, 118, 132)
        card = assets.sergey_card.get(key) or assets.sergey_card.get("chill2")
        return card, (255, 118, 132)

    _EMOTE_RE = re.compile(r"\[emote:([A-Za-z0-9_\-]+)\]")

    @staticmethod
    def _split_words(chunk: str, tokens: list) -> list:
        """Разбивает обычный кусок текста на слова и пробелы (маркеры уже вырезаны)."""
        out: list[tuple[str, str]] = []
        for part in re.split(r"(\s+)", chunk):
            if not part:
                continue
            if part.isspace():
                out.append(("space", part))
            else:
                out.append(("word", part))
        return out

    def _draw_rich_text(self, surf, font, text, pos, max_width, color=(238, 242, 255),
                        line_height=None, max_lines=None):
        """Текст с инлайн-картинками эмоций: `[emote:SOshocked]` → иконка прямо в строке."""
        lh = line_height or (font.get_height() + 6)
        x, y = float(pos[0]), float(pos[1])
        # Пока строка печатается, в конце может висеть незакрытая скобка — не показываем её:
        tail = text.rfind("[")
        if tail != -1 and "]" not in text[tail:]:
            text = text[:tail]
        emote_size = max(16, int(font.get_height() * 0.95))
        lines_used = 0
        # Токенизируем по маркерам эмоций (они рисуются иконками), остальное — слова:
        tokens: list[tuple[str, str]] = []
        pos_i = 0
        for m in self._EMOTE_RE.finditer(text):
            if m.start() > pos_i:
                tokens.extend(self._split_words(text[pos_i:m.start()], tokens))
            tokens.append(("emote", m.group(1)))
            pos_i = m.end()
        if pos_i < len(text):
            tokens.extend(self._split_words(text[pos_i:], tokens))
        i = 0
        while i < len(tokens):
            kind, val = tokens[i]
            if kind == "space":
                x += font.size(val)[0]
                i += 1
                continue
            if kind == "emote":
                w = emote_size + 3
                if x + w > pos[0] + max_width and x > pos[0]:
                    x = float(pos[0]); y += lh; lines_used += 1
                    if max_lines is not None and lines_used >= max_lines:
                        return
                img = self.app.assets.emote_surf(val, 2)
                if img is not None:
                    img = pygame.transform.smoothscale(img, (emote_size, emote_size))
                    surf.blit(img, (int(x), int(y + (lh - emote_size) * 0.5)))
                x += w
                i += 1
                continue
            # Обычное слово: переносим, если не влезает
            w = font.size(val)[0]
            if x + w > pos[0] + max_width and x > pos[0]:
                x = float(pos[0]); y += lh; lines_used += 1
                if max_lines is not None and lines_used >= max_lines:
                    return
            draw_text(surf, font, val, (x, y), color)
            x += w
            i += 1
        return lines_used * lh

    def draw(self, surf: pygame.Surface) -> None:
        if not self.active or self.current_line is None:
            return
        sw, sh = surf.get_width(), surf.get_height()
        line = self.current_line
        who = line.get("who", SPEAKER_SERGEY)
        mood = line.get("mood", "default")
        portrait, name_color = self._get_portrait(who, mood)

        # Растворяющая затемняющая подложка вокруг нижней части — фокус внимания, мир не исчезает
        shade = pygame.Surface((sw, 330), pygame.SRCALPHA)
        for i in range(330):
            alpha = int(165 * (i / 330) ** 1.5)
            pygame.draw.line(shade, (8, 10, 20, alpha), (0, i), (sw, i))
        surf.blit(shade, (0, sh - 330))

        # Главный бокс диалога
        box = pygame.Rect(40, sh - 258, sw - 80, 222)
        border_col = name_color
        draw_round_panel(surf, box, fill=(21, 25, 42), border=border_col, radius=18, width=3, shadow=True)
        # Декоративная полоса сверху в цвет говорящего
        pygame.draw.rect(surf, (*name_color, 255), (box.x + 16, box.y + 4, box.w - 32, 3), border_radius=2)

        # Портрет в рамке слева (для игрока — тоже слева в едином окне, чтобы портрет всегда на одном месте!)
        pbox = pygame.Rect(box.x + 20, box.y + 20, 196, 174)
        draw_round_panel(surf, pbox, fill=(14, 17, 29), border=border_col, radius=14, width=2, shadow=False)
        if portrait is not None:
            im = portrait
            # Вписываем портрет в рамку и увеличиваем маленькие спрайты (пиксельный димас ботяра 37x56 -> крупно по центру!):
            avail_w, avail_h = pbox.w - 20, pbox.h - 20
            sc = min(avail_w / max(1, im.get_width()), avail_h / max(1, im.get_height()))
            nw = max(1, int(round(im.get_width() * sc)))
            nh = max(1, int(round(im.get_height() * sc)))
            if (nw, nh) != im.get_size():
                if who == SPEAKER_PLAYER:
                    im = pygame.transform.scale(im, (nw, nh))
                else:
                    im = get_smooth_scaled(im, (nw, nh))
            surf.blit(im, im.get_rect(center=(pbox.centerx, pbox.centery)))

        # Имя персонажа. Мысли подписываются «(думает)» — как просил автор.
        name_font = self.app.fonts.current(24, bold=True)
        body_font = self.app.fonts.current(21)
        small_font = self.app.fonts.current(16)
        name_label = f"{who} (думает)" if line.get("think") else who
        draw_text(surf, name_font, name_label, (pbox.right + 20, box.y + 16), name_color)

        # Печатающийся текст реплики. Эмоции — картинками прямо в тексте, как эмодзи.
        shown = line.get("text", "")[:int(self.visible_chars)]
        is_choosing = bool(int(self.visible_chars) >= self.current_full_len and self.choice_labels)
        self._draw_rich_text(surf, body_font, shown, (pbox.right + 20, box.y + 52),
                             box.w - (pbox.w + 58), color=(238, 242, 255), line_height=27,
                             max_lines=2 if is_choosing else 5)

        # Если реплика открыта и есть варианты выбора — рисуем 3 кнопки вариантов внутри правой части
        self.choice_buttons.clear()
        if int(self.visible_chars) >= self.current_full_len and self.choice_labels:
            by = box.y + 112
            mx, my = self.app.input.mouse_pos
            for i, label in enumerate(self.choice_labels):
                r = pygame.Rect(pbox.right + 20, by + i * 30, box.w - (pbox.w + 56), 26)
                hover = r.collidepoint(mx, my)
                draw_round_panel(surf, r, fill=(48, 62, 96) if hover else (33, 41, 68), border=name_color if hover else (90, 105, 145), radius=7, width=2, shadow=False)
                draw_text(surf, self.app.fonts.current(15), f"[{i + 1}] {label}", (r.x + 10, r.y + 4), (255, 255, 255))
                self.choice_buttons.append(r)
        else:
            # Подсказка «продолжить»
            hint = "Клик / Пробел — дальше"
            if int(self.visible_chars) < self.current_full_len:
                hint = "Клик — показать сразу"
            cx_t, cy_t = box.right - 30, box.bottom - 24
            draw_text(surf, small_font, hint, (cx_t - 24, box.bottom - 34), (165, 196, 240), anchor="topright")
            # Мигающий треугольник направления — справа от подсказки с чистым зазором ~20px, не поверх слова «дальше»:
            if int(self.visible_chars) >= self.current_full_len and int(self.time * 3) % 2 == 0:
                pygame.draw.polygon(surf, name_color, [(cx_t - 5, cy_t - 6), (cx_t + 5, cy_t - 6), (cx_t, cy_t + 2)])

        # Кнопка пропуска прямо в нижнем левом уголке окна. Если впереди по
        # сценарию есть выбор, скип ведёт на него, а не в конец диалога —
        # подпись честно говорит об этом («Пропустить к выбору»).
        if self.can_skip_all:
            skip_label = "Пропустить к выбору [Tab]" if self.has_choice_ahead() else "Пропустить [Tab]"
            skip_font = self.app.fonts.current(14)
            sr = pygame.Rect(box.x + 12, box.bottom + 4,
                             max(244, skip_font.size(skip_label)[0] + 28), 26)
            mx, my = self.app.input.mouse_pos
            hov = sr.collidepoint(mx, my)
            draw_round_panel(surf, sr, fill=(45, 52, 80) if hov else (28, 34, 56), border=(130, 150, 195) if hov else (75, 85, 120), radius=7, width=1, shadow=False)
            draw_text(surf, skip_font, skip_label, (sr.centerx, sr.centery), (210, 220, 250), anchor="center")
            self._skip_button_rect = sr
