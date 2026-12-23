# -*- coding: utf-8 -*-
"""Экранный оверлей шот-рулетки «Бар Пандемониум» поверх боя с Фам Суль.

Пока открыт оверлей, часы боя, Сергей и `music.song_time` стоят.
Гарантии правил (переработка по ТЗ пользователя):
- Все рюмки выглядят ОДИНАКОВО — одним спрайтом `assets/drink/drink.png`
  (честная прозрачность через `convert_alpha()`, пропорции картинки сохраняются).
  Никаких цветов жидкости, форм бокалов и запахов на экране больше нет.
- Сбоку (левая панель) перечислены ВСЕ ТРИ крепости (ABV), стоящие на стойке в этом
  раунде, включая дубли, — но порядок рюмок игроку не раскрывается.
- Лимита по времени НЕТ: раунд ждёт, пока игрок сам выпьет рюмку.
- Трюки и грехи открываются ОДНОЙ кнопкой «ТРЮКИ» снизу (или клавишей T): поверх
  бара поднимается экран настоящих портативных карт (Проверка/Гордыня/Зависть).
  Клик по карте играет её сразу (для «Проверки» — взводит, затем клик по рюмке).
- Трюк «Проверка»: клик по карте трюка (или клавиша Q), затем клик по рюмке —
  рюмка поджигается розовым пламенем, и над ней пишется её крепость. Карты копятся
  между наборами; баланс боя хранится на `BattleScene.check_trick_cards` и
  сгорает при смерти в бою.
- Анимация питья после выбора (фазы `phase`):
    `glass` (0.6 с: рюмка взлетает, сужается, вытягивается и пропадает)
    -> `famsul_pause` (0.4 с) -> `famsul1` -> `famsul2` (по 0.5 с каждая:
    Фам Суль по очереди берёт две оставшиеся рюмки слева направо — чтобы
    игрок не путался, что те две рюмки тоже «выпила» она, а не стоят мёртвыми
    на стойке до панели результатов)
    -> `gap` (0.4 с) -> `video` (анимация
    `drink-cheers-and-drink-but-kinda-faster` на весь экран с прозрачным фоном,
    рука игрока справа внизу; без чёрного/белого прямоугольника под ней)
    -> `wait` (0.5 с) -> `result` (панель-разоблачение: напиток, крепость,
    плавно ползущий бар трезвости; висит 2 с)
    -> `break` (только если трезвость рухнула в 0: бар трезвости буквально
    ломается на осколки; смерти здесь НЕТ — отключачка начнётся в бою, когда
    бар закроется)
    -> `result_exit` (панель плавно убирается, 0.5 с) -> `done` (ещё 0.5 с,
    сам бар уезжает вверх) -> следующий набор или закрытие.
  Игровая логика раунда применяется в момент выбора (как раньше), но ПОКАЗ
  результатов (имя/ABV/шкала трезвости) задержан ровно до фазы `result`.
- Эффекты применяются РОВНО ОДИН РАЗ — через поток событий `round.drain_events()` ->
  `battle.handle_roulette_events(...)`.
"""
from __future__ import annotations

import math
import random

import pygame

from game.assets.sprite_lib import ensure_srcalpha
from game.core.config import asset
from game.core.utils import (
    apply_alpha_cached,
    draw_bar,
    draw_round_panel,
    draw_text,
    draw_text_lines,
    get_glow_surface,
    get_smooth_scaled,
)
from game.data.drink_data import DRINKS
from game.game.sobriety import required_drinks
from game.game.roulette import (
    FAMSUL_DRUNK_MAX,
    PLAYER_DRUNK_MAX,
    SIN_CARDS,
    TRICK_CARDS,
    RouletteRound,
)
from game.ui.widgets import fit_font, Button, current_theme, draw_buttons, handle_buttons
from game.video_player import open_drink_cheers_stream

# Высота спрайта рюмки на стойке в пикселях холста (ширина считается из пропорций
# исходной картинки 1053x1493 — картинка никогда не растягивается с искажением).
DRINK_GLASS_H = 196
DRINK_SPRITE_W = 1053
DRINK_SPRITE_H = 1493


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def _ease_out(x: float) -> float:
    x = _clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def _smoothstep(x: float) -> float:
    x = _clamp01(x)
    return x * x * (3.0 - 2.0 * x)


class RouletteOverlay:
    ENTER_DURATION = 0.65
    EXIT_DURATION = 0.5           # сам бар уезжает вверх в последней фазе `done`
    RESULT_DURATION = 2.0         # панель-разоблачение висит 2 секунды (фаза `result`)
    # --- Фазы анимации питья (см. шапку модуля) ---
    GLASS_ANIM_DURATION = 0.6     # взлёт + сужение/вытягивание + исчезновение рюмки
    GLASS_TO_VIDEO_DELAY = 0.4    # пауза после анимации рюмки, до видео
    FAMSUL_TAKE_DELAY = 0.4       # пауза после рюмки игрока: Фам Суль берёт первую оставшуюся
    FAMSUL_TAKE_DURATION = 0.5    # анимация взятия одной рюмки Фам Суль (вторая — ещё через 0.5 с)
    VIDEO_FALLBACK_DURATION = 2.2  # длительность webm-анимации, если кадр не загрузился
    AFTER_VIDEO_DELAY = 0.5       # пауза после видео, до панели результатов
    RESULT_BAR_ANIM_DURATION = 1.2  # плавная анимация бара трезвости внутри панели
    RESULT_HOLD_DURATION = RESULT_DURATION
    RESULT_EXIT_DURATION = 0.5    # панель плавно убирается
    DONE_DELAY = 0.5              # ещё 0.5 с — и сам бар уезжает, геймплей продолжается
    BREAK_ANIM_DURATION = 1.15    # бар трезвости разлетается на осколки (трезвость — 0)
    BREAK_SHARDS = 9              # на сколько кусков ломается бар

    _drink_sprite_cache: dict = {}

    def __init__(self, app, battle, on_finish=None) -> None:
        self.app = app
        self.battle = battle
        self.on_finish = on_finish
        self.rng = random.Random()
        self.drinks_required = required_drinks(battle.sobriety) if battle is not None else 1
        self.drinks_completed = 0
        carried_checks = int(getattr(battle, "check_trick_cards", 0) or 0) if battle is not None else 0
        self.round = RouletteRound(
            strong_bias=battle is not None and battle.sobriety <= 35,
            rng=self.rng,
            player_drunk=battle.player_drunk if battle is not None else 0.0,
            famsul_drunk=battle.famsul_drunk if battle is not None else 0.0,
            check_cards=carried_checks,
        )
        self.t = 0.0
        self.closed = False
        self.info_msg = ("Выбери рюмку! Слева — все три крепости на стойке (с дублями), но порядок "
                         "неизвестен. Кнопка «ТРЮКИ» откроет карты: «Проверка» покажет крепость одной рюмки.")
        self.info_timer = 6.0
        self.result_shown_t = 0.0
        self._buttons: list[Button] = []
        # Одна кнопка «ТРЮКИ» + экран карт поверх бара (по ТЗ: ряд мелких кнопок убран).
        self._tricks_open = False
        self._tricks_open_t = 0.0
        self._tricks_button_rect: pygame.Rect | None = None
        self._tricks_close_rect: pygame.Rect | None = None
        self._trick_card_rects: list[pygame.Rect] = []
        self._sin_rects: list[tuple[pygame.Rect, dict]] = []
        self._check_trick_rect: pygame.Rect | None = None
        self._hovered_trick_card: dict | None = None
        # Rect-ы карт в меню трюков известны заранее (работают и до первого draw):
        _canvas_w = 1280
        try:
            _canvas_w = int(app.canvas.get_width())
        except Exception:
            pass
        self._trick_card_rects = self._trick_card_rects_for_width(_canvas_w)
        self._tricks_close_rect = self._tricks_close_rect_for_width(_canvas_w)
        if len(self._trick_card_rects) >= 3:
            self._check_trick_rect = self._trick_card_rects[0]
            self._sin_rects = [(self._trick_card_rects[1], SIN_CARDS[0]),
                               (self._trick_card_rects[2], SIN_CARDS[1])]
        self._trick_armed = False
        # Три НЕперекрывающихся слота: ширина рамки 300, шаг между центрами 316 (зазор 16px!):
        self._card_centers = [452, 768, 1084]
        self._card_w = 300
        self._card_top = 156
        self._card_h = 314
        self._plank_y = 396
        # Hover-состояния (курсор над бокалом / картой греха / трюком):
        self._hovered_glass: int | None = None
        self._hovered_sin: dict | None = None
        self._hovered_trick: dict | None = None
        # Состояние анимации питья:
        self.phase = "idle"  # idle | glass | famsul_pause | famsul1 | famsul2 | gap | video | wait | result | break | result_exit | done
        self.phase_t = 0.0
        self._chosen_slot: int | None = None
        self._famsul_order: list[int] = []   # оставшиеся рюмки в порядке взятия Фам Суль (слева направо)
        self._sobriety_before: float | None = None
        self._sobriety_after: float | None = None
        self._display_sobriety = max(0.0, min(100.0, 100.0 - self.round.player_drunk))
        self._famsul_before: float | None = None
        self._famsul_after: float | None = None
        self._display_famsul = float(self.round.famsul_drunk)
        self._bar_shards: list[dict] = []   # осколки бара трезвости в фазе `break`
        self._break_pending = False         # осколки ещё не рождены (rect бара известен только в draw)
        self._drink_video = None
        self._video_t = 0.0
        # Спрайт рюмки подгружаем сразу (и кэшируем на класс — открытие бара в тестах частое):
        self._drink_sprite()
        self._build_buttons()

    @staticmethod
    def _trick_card_rects_for_width(canvas_w: int) -> list[pygame.Rect]:
        """Три большие портретные карты меню «ТРЮКИ»: Проверка, Гордыня, Зависть."""
        card_w, card_h, gap = 292, 428, 28
        total_w = 3 * card_w + 2 * gap
        start_x = (int(canvas_w) - total_w) // 2
        y0 = 128
        return [pygame.Rect(start_x + k * (card_w + gap), y0, card_w, card_h) for k in range(3)]

    @staticmethod
    def _tricks_close_rect_for_width(canvas_w: int) -> pygame.Rect:
        """Кнопка закрытия экрана трюков (правый верхний угол шапки меню)."""
        return pygame.Rect(int(canvas_w) - 184, 49, 144, 44)

    # ------------------------------------------------------------------
    # Спрайт рюмки: ОДИН на все напитки, с честной прозрачностью и пропорциями.
    # ------------------------------------------------------------------
    @classmethod
    def _drink_sprite(cls) -> pygame.Surface:
        bits = 32
        try:
            disp = pygame.display.get_surface()
            if disp is not None:
                bits = int(disp.get_bitsize())
        except Exception:
            bits = 32
        key = (DRINK_GLASS_H, bits)
        cached = cls._drink_sprite_cache.get(key)
        if cached is not None:
            return cached
        path = asset("drink", "drink.png")
        if path.exists():
            # convert_alpha() ОБЯЗАТЕЛЬНО: обычный convert() превращает прозрачный
            # фон в непрозрачный чёрный прямоугольник (классический pygame-баг).
            raw = ensure_srcalpha(pygame.image.load(str(path)).convert_alpha())
        else:  # запасной путь, если файл потерян: та же геометрия, розовая рюмка
            raw = pygame.Surface((DRINK_SPRITE_W, DRINK_SPRITE_H), pygame.SRCALPHA)
            pygame.draw.polygon(raw, (250, 110, 190, 255),
                                [(80, 60), (973, 60), (860, 1400), (193, 1400)])
            pygame.draw.ellipse(raw, (255, 170, 220, 255), (80, 20, 893, 110))
        target_h = DRINK_GLASS_H
        target_w = max(8, int(round(target_h * raw.get_width() / max(1, raw.get_height()))))
        scaled = pygame.transform.smoothscale(raw, (target_w, target_h))
        scaled = ensure_srcalpha(scaled)
        cls._drink_sprite_cache[key] = scaled
        return scaled

    # ------------------------------------------------------------------
    def _build_buttons(self) -> None:
        if not self.round.locked:
            ccost = self.round.change_cost()
            c_label = "Реролл — БЕСПЛАТНО [C]" if ccost == 0 else f"Реролл (+{ccost:.0f} хмеля) [C]"
            self._tricks_button_rect = pygame.Rect(470, 584, 340, 64)
            self._buttons = [
                Button((302, 484, 356, 56), c_label, self.do_change, font_size=20, button_id="roulette_change"),
                Button((814, 484, 424, 56), "LOCK IN — ПИТЬ! [Enter]", self.do_lock_in, style="primary", font_size=22, button_id="roulette_lockin"),
                Button(self._tricks_button_rect, "ТРЮКИ [T]", self.open_tricks, style="accent", font_size=24, button_id="roulette_tricks"),
            ]
        else:
            self._buttons = []
            self._tricks_button_rect = None

    def _apply_live_events(self) -> None:
        evs = self.round.drain_events()
        if evs and self.battle is not None:
            self.battle.handle_roulette_events(evs, in_overlay=True)

    def _sync_bars_to_battle(self) -> None:
        if self.battle is not None:
            self.battle.player_drunk = max(0.0, min(100.0, self.round.player_drunk))
            self.battle.famsul_drunk = max(0.0, min(FAMSUL_DRUNK_MAX, self.round.famsul_drunk))
            self.battle.check_trick_cards = int(self.round.check_cards)

    # ------------------------------------------------------------------
    # Анимация питья: запуск и фазы
    # ------------------------------------------------------------------
    def _video_duration(self) -> float:
        stream = self._drink_video
        if stream is not None:
            try:
                return max(0.05, float(stream.effective_end))
            except Exception:
                pass
        return self.VIDEO_FALLBACK_DURATION

    def total_locked_duration(self) -> float:
        """Сколько секунд от выбора рюмки до возврата к геймплею (все фазы подряд)."""
        total = (self.GLASS_ANIM_DURATION + self.FAMSUL_TAKE_DELAY + 2 * self.FAMSUL_TAKE_DURATION
                 + self.GLASS_TO_VIDEO_DELAY + self._video_duration()
                 + self.AFTER_VIDEO_DELAY + self.RESULT_HOLD_DURATION
                 + self.RESULT_EXIT_DURATION + self.DONE_DELAY)
        if self.round.player_drunk >= 100.0:
            total += self.BREAK_ANIM_DURATION   # трезвость в 0: бар ещё и разлетится на осколки
        return total

    @staticmethod
    def _glass_anim_transform(progress: float) -> tuple[float, float, float, int]:
        """(подъём px, масштаб X, масштаб Y, альфа) для фазы `glass`.

        0..0.4 — рюмка немного взлетает; 0.35..0.85 — сужается по бокам и вытягивается
        вверх; 0.8..1 — пропадает (тает), как будто игрок её взял.
        """
        p = _clamp01(progress)
        lift = 26.0 * _ease_out(p / 0.4) if p < 0.4 else 26.0 + 8.0 * _smoothstep((p - 0.4) / 0.45) + 10.0 * _smoothstep((p - 0.85) / 0.15)
        squeeze = _smoothstep((p - 0.35) / 0.5)
        scale_x = 1.0 - 0.45 * squeeze
        scale_y = 1.0 + 0.5 * squeeze
        alpha = int(round(255 * (1.0 - _smoothstep((p - 0.8) / 0.2))))
        return lift, scale_x, scale_y, max(0, min(255, alpha))

    @staticmethod
    def _famsul_glass_transform(progress: float) -> tuple[float, float, float, float, int]:
        """(подъём px, сдвиг влево px, масштаб X, масштаб Y, альфа) для фазы `famsul1`/`famsul2`.

        Рюмка взлетает и сужается как рюмка игрока, но дополнительно уезжает влево
        в сторону мини-Фам Суль на левой панели и тает в самом конце полёта.
        """
        p = _clamp01(progress)
        lift, scale_x, scale_y, alpha = RouletteOverlay._glass_anim_transform(p)
        drift_x = -120.0 * _smoothstep(p)
        return lift, drift_x, scale_x, scale_y, alpha

    def _begin_lock_animation(self) -> None:
        """Стартует цепочку анимаций питья после Lock In (логика уже применена)."""
        if self.phase != "idle" or not self.round.locked:
            return
        res = self.round.last_result or {}
        self._chosen_slot = self.round.chosen_slot
        if "player_sobriety_before" in res:
            self._sobriety_before = float(res["player_sobriety_before"])
            self._sobriety_after = float(res["player_sobriety_after"])
        else:
            self._sobriety_after = max(0.0, min(100.0, 100.0 - float(self.round.player_drunk)))
            self._sobriety_before = self._sobriety_after
        self._display_sobriety = float(self._sobriety_before)
        self._famsul_after = float(self.round.famsul_drunk)
        # «До» шкалы Фам Суль восстанавливаем обратным ходом из деталей результата:
        self._famsul_before = max(0.0, self._famsul_after - sum(float(d.get("applied", 0.0)) for d in res.get("famsul_details", [])))
        if self._famsul_before > self._famsul_after:
            self._famsul_before = self._famsul_after
        self._display_famsul = float(self._famsul_before)
        # Фам Суль заберёт оставшиеся рюмки по очереди слева направо:
        self._famsul_order = [k for k in range(len(self.round.glasses)) if k != self._chosen_slot]
        self.phase = "glass"
        self.phase_t = 0.0
        self._trick_armed = False
        self._tricks_open = False
        self._buttons = []

    def _set_phase(self, phase: str) -> None:
        self.phase = phase
        self.phase_t = 0.0
        if phase == "famsul_pause":
            self.info_msg = "Твоя рюмка ушла! Теперь Фам Суль по очереди берёт две оставшиеся."
        elif phase in ("famsul1", "famsul2"):
            _k = 0 if phase == "famsul1" else 1
            if _k < len(self._famsul_order):
                self.info_msg = f"Фам Суль берёт рюмку №{self._famsul_order[_k] + 1}..."
            self.app.sounds.play_synth("potion", volume=0.6)
        if phase == "video":
            self._video_t = 0.0
            if self._drink_video is None:
                try:
                    self._drink_video = open_drink_cheers_stream()
                except Exception:
                    self._drink_video = None
        elif phase == "result":
            # Панель разоблачения: бар стартует со старого значения и плывёт к новому.
            self._display_sobriety = float(self._sobriety_before if self._sobriety_before is not None else self._display_sobriety)
            self._display_famsul = float(self._famsul_before if self._famsul_before is not None else self._display_famsul)
        elif phase == "break":
            # Бар трезвости буквально ломается на кусочки; осколки родим в draw (там rect бара).
            self._bar_shards = []
            self._break_pending = True
            self.app.sounds.play_synth("shatter", volume=1.0)

    def _close_drink_video(self) -> None:
        stream = self._drink_video
        self._drink_video = None
        if stream is not None:
            try:
                stream.close()
            except Exception:
                pass

    def _phase_duration(self, phase: str) -> float:
        return {
            "glass": self.GLASS_ANIM_DURATION,
            "famsul_pause": self.FAMSUL_TAKE_DELAY,
            "famsul1": self.FAMSUL_TAKE_DURATION,
            "famsul2": self.FAMSUL_TAKE_DURATION,
            "gap": self.GLASS_TO_VIDEO_DELAY,
            "video": self._video_duration(),
            "wait": self.AFTER_VIDEO_DELAY,
            "result": self.RESULT_HOLD_DURATION,
            "break": self.BREAK_ANIM_DURATION,
            "result_exit": self.RESULT_EXIT_DURATION,
            "done": self.DONE_DELAY,
        }.get(phase, 0.0)

    def _sync_result_displays(self) -> None:
        p = _ease_out(self.phase_t / self.RESULT_BAR_ANIM_DURATION)
        if self._sobriety_before is not None and self._sobriety_after is not None:
            self._display_sobriety = self._sobriety_before + (self._sobriety_after - self._sobriety_before) * p
        if self._famsul_before is not None and self._famsul_after is not None:
            self._display_famsul = self._famsul_before + (self._famsul_after - self._famsul_before) * p

    def _update_locked_phase(self, dt: float) -> None:
        # Если раунд залочили напрямую (мимо do_lock_in), анимацию всё равно запускаем:
        if self.phase == "idle":
            self._begin_lock_animation()
            if self.phase == "idle":
                return
        # dt может быть большим (тесты шагают по 2-5 секунд за кадр): остаток
        # времени НЕ теряем, а переносим через все фазы по очереди.
        remaining = max(0.0, float(dt))
        for _guard in range(24):
            if remaining <= 0.0 or self.phase == "idle":
                break
            needed = self._phase_duration(self.phase)
            left_in_phase = max(0.0, needed - self.phase_t)
            if remaining < left_in_phase:
                self.phase_t += remaining
                remaining = 0.0
                if self.phase == "video":
                    self._video_t = self.phase_t
                elif self.phase == "result":
                    self._sync_result_displays()
                break
            remaining -= left_in_phase
            if self.phase == "glass":
                self._set_phase("famsul_pause")
            elif self.phase == "famsul_pause":
                self._set_phase("famsul1")
            elif self.phase == "famsul1":
                self._set_phase("famsul2")
            elif self.phase == "famsul2":
                self._set_phase("gap")
            elif self.phase == "gap":
                self._set_phase("video")
            elif self.phase == "video":
                self._close_drink_video()
                self._set_phase("wait")
            elif self.phase == "wait":
                self._set_phase("result")
            elif self.phase == "result":
                self._display_sobriety = float(self._sobriety_after if self._sobriety_after is not None else self._display_sobriety)
                self._display_famsul = float(self._famsul_after if self._famsul_after is not None else self._display_famsul)
                if self._sobriety_after is not None and self._sobriety_after <= 0.0:
                    self._set_phase("break")   # трезвость рухнула: сначала бар разлетится, потом закроемся
                else:
                    self._set_phase("result_exit")
            elif self.phase == "break":
                self._set_phase("result_exit")
            elif self.phase == "result_exit":
                self._set_phase("done")
            elif self.phase == "done":
                self._finish_current_round()
                return
            else:
                break

    def _finish_current_round(self) -> None:
        self.drinks_completed += 1
        if self.battle is not None:
            self.drinks_required = max(self.drinks_required, required_drinks(self.battle.sobriety))
        if (self.drinks_completed < self.drinks_required and self.battle is not None
                and self.battle.state == "fight" and self.battle.sobriety > 0):
            self._next_round()
        else:
            self.close("auto_done")

    def _next_round(self) -> None:
        old = self.round
        self.round = RouletteRound(rng=self.rng, player_drunk=old.player_drunk,
                                   famsul_drunk=old.famsul_drunk,
                                   strong_bias=self.battle is not None and self.battle.sobriety <= 35,
                                   check_cards=int(old.check_cards))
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
        self.phase = "idle"
        self.phase_t = 0.0
        self._chosen_slot = None
        self._famsul_order = []
        self._sobriety_before = None
        self._sobriety_after = None
        self._display_sobriety = max(0.0, min(100.0, 100.0 - self.round.player_drunk))
        self._famsul_before = None
        self._famsul_after = None
        self._display_famsul = float(self.round.famsul_drunk)
        self._trick_armed = False
        self._tricks_open = False
        self._tricks_open_t = 0.0
        self._close_drink_video()
        self._sync_bars_to_battle()
        self.info_msg = (f"Новые напитки! Выбор {self.drinks_completed + 1} из {self.drinks_required}. "
                         f"Карт «Проверка»: {self.round.check_cards}.")
        self.info_timer = 6.0
        self._build_buttons()

    # ------------------------------------------------------------------
    # Действия игрока
    # ------------------------------------------------------------------
    def do_change(self) -> None:
        if self.closed or self.round.locked:
            return
        res = self.round.change()
        if res.get("ok"):
            self._trick_armed = False  # взведение сгорает: клик не должен случайно потратить карту на новые рюмки
            self.app.sounds.play_synth("potion", volume=0.9)
            if res.get("free"):
                self.info_msg = "БЕСПЛАТНЫЙ Реролл! Содержимое рюмок заменено целиком — старые проверки сгорели, новые рюмки неизвестны!"
            else:
                self.info_msg = f"Платный Реролл: Фам Суль дунула тебе в лицо перегаром! Опьянение: {self.round.player_drunk:.0f}/100. Старые проверки сгорели!"
        else:
            self.app.sounds.play_synth("ui_error", volume=0.7)
        self.info_timer = 4.5
        self._apply_live_events()
        self._sync_bars_to_battle()
        self._build_buttons()

    def do_lock_in(self) -> None:
        if self.closed or self.round.locked:
            return
        self.round.lock_in(self.round.selected)
        self._apply_live_events()
        self._sync_bars_to_battle()
        if self.battle is not None:
            self.drinks_required = max(self.drinks_required, required_drinks(self.battle.sobriety))
        self.app.sounds.play_synth("clink", volume=0.95)
        # Запускаем анимацию питья; разоблачение напитка покажется только в фазе `result`:
        self._begin_lock_animation()
        self.info_msg = "Пьём выбранную рюмку..."
        self.info_timer = 8.0

    def toggle_check_trick(self) -> bool:
        """Взводит/снимает трюк «Проверка» (клик по карте или клавиша Q)."""
        if self.closed or self.round.locked:
            self._trick_armed = False
            return False
        if self._trick_armed:
            self._trick_armed = False
            self.info_msg = "Проверка отменена. Кликни рюмку, чтобы выпить её."
            self.info_timer = 3.0
            return False
        if self.round.check_cards <= 0:
            self.app.sounds.play_synth("ui_error", volume=0.7)
            self.info_msg = "Нет карт проверки! Они выдаются на каждый набор рюмок и копятся, если не тратить."
            self.info_timer = 4.0
            return False
        self._trick_armed = True
        self.app.sounds.play_synth("ui_toggle", volume=0.9)
        self.info_msg = "Проверка взведена! Теперь кликни рюмку — она вспыхнет розовым пламенем и покажет крепость."
        self.info_timer = 4.0
        return True

    def do_check_trick(self, slot: int) -> dict:
        """Применяет взведённый трюк «Проверка» к рюмке `slot` (пить её при этом НЕ надо)."""
        if self.closed or self.round.locked:
            return {"ok": False, "msg": "Выбор уже сделан — трюки работают только до питья"}
        res = self.round.use_check_trick(int(slot))
        if res.get("ok"):
            self._trick_armed = False
            self.round.select(int(slot))
            self.app.sounds.play_synth("potion", volume=0.9)
            cx = self._card_centers[int(slot)]
            self.app.emote_sys.emit(["judging"], cx + 92, self._card_top + 120,
                                    count=6, speed=130, up_bias=-150, life=1.4, scale=1.0, world_space=False)
            self.info_msg = f"{res['msg']} Осталось карт проверки: {res['remaining']}."
        else:
            self.app.sounds.play_synth("ui_error", volume=0.7)
            self.info_msg = res.get("msg", "Проверка не удалась")
        self.info_timer = 5.0
        self._apply_live_events()
        self._sync_bars_to_battle()
        return res

    def do_sin(self, sin_id: str) -> dict:
        if self.closed:
            return {"ok": False, "msg": "Бар уже закрыт"}
        if self.round.locked:
            self.app.sounds.play_synth("ui_error", volume=0.6)
            self.info_msg = "Выбор уже зафиксирован — карты грехов применяются до питья!"
            self.info_timer = 3.0
            return {"ok": False, "msg": self.info_msg}
        self._trick_armed = False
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
        return res

    # ------------------------------------------------------------------
    # Экран «ТРЮКИ»: одна кнопка снизу -> настоящие портретные карты поверх бара.
    # ------------------------------------------------------------------
    def open_tricks(self) -> bool:
        """Открывает экран карт трюков (кнопка «ТРЮКИ» или клавиша T)."""
        if self.closed or self.round.locked:
            return False
        if not self._tricks_open:
            self._tricks_open = True
            self._tricks_open_t = 0.0
            self.app.sounds.play_synth("ui_toggle", volume=0.9)
        return True

    def close_tricks(self) -> None:
        self._tricks_open = False
        self._tricks_open_t = 0.0

    def toggle_tricks(self) -> bool:
        if self._tricks_open:
            self.close_tricks()
            return False
        return self.open_tricks()

    def _trick_menu_cards(self) -> list[dict]:
        """Единый каталог карт экрана «ТРЮКИ»: сначала «Проверка», потом грехи."""
        cards: list[dict] = []
        trick = TRICK_CARDS[0]
        cards.append({
            "kind": "trick", "id": trick["id"], "name": trick["name"], "orig": trick.get("orig", ""),
            "color": trick["color"], "emote": trick["emote"], "desc": trick["desc"], "short": trick["short"],
        })
        for sin in SIN_CARDS:
            cards.append({
                "kind": "sin", "id": sin["id"], "name": sin["name"], "orig": sin.get("orig", ""),
                "color": sin["color"], "emote": sin["emote"], "desc": sin["desc"], "short": sin["short"],
                "num": sin["num"],
            })
        for i, card in enumerate(cards):
            card["roman"] = ("I", "II", "III")[i] if i < 3 else str(i + 1)
        return cards

    def activate_trick_card(self, card: dict) -> bool:
        """Играет карту с экрана «ТРЮКИ» кликом по ней.

        Успех закрывает экран: «Проверка» взводится (дальше клик по рюмке),
        грех применяется сразу. Неудача (нет карт / уже сыграно) экран не закрывает.
        """
        if self.closed or self.round.locked:
            return False
        if card.get("kind") == "trick":
            was_armed = self._trick_armed
            ok = self.toggle_check_trick()
            if ok or was_armed:
                self.close_tricks()
                return True
            return False
        res = self.do_sin(str(card.get("id", "")))
        if res.get("ok"):
            self.close_tricks()
            return True
        return False

    def close(self, reason: str = "done") -> None:
        if self.closed:
            return
        # Доливаем все незакрытые события раунда перед выходом:
        self._apply_live_events()
        self._sync_bars_to_battle()
        # Непотраченные карты «Проверка» остаются на боевом балансе, КРОМЕ смерти в бою:
        # (_sync_bars_to_battle выше уже мог переписать баланс — при смерти гасим его обратно в ноль.)
        if self.battle is not None:
            self.battle.check_trick_cards = 0 if reason == "player_died" else int(self.round.check_cards)
        self._close_drink_video()
        self._tricks_open = False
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
        if self.round.locked:
            self.result_shown_t += dt
        else:
            self.info_timer = max(0.0, self.info_timer - dt)
        # Пока меню движется, его кликабельные области ещё не на месте.
        if self.t < self.ENTER_DURATION and not self.round.locked:
            return False

        # Экран «ТРЮКИ» открыт: клики только по картам/закрытию, подвал бара не реагирует.
        if self._tricks_open and not self.round.locked:
            self._tricks_open_t += max(0.0, float(dt))
            cards = self._trick_menu_cards()
            if inp.scancode_pressed(pygame.KSCAN_ESCAPE) or inp.scancode_pressed(pygame.KSCAN_T):
                self.close_tricks()
                return False
            if inp.scancode_pressed(pygame.KSCAN_Q):
                self.activate_trick_card(cards[0])
                return False
            for k in range(len(SIN_CARDS)):
                sc_f = getattr(pygame, f"KSCAN_F{k + 1}", None)
                if sc_f is not None and inp.scancode_pressed(sc_f):
                    self.activate_trick_card(cards[k + 1])
                    break
            if self._tricks_open and inp.mouse_pressed(1):
                mx, my = inp.mouse_pos
                if self._tricks_close_rect is not None and self._tricks_close_rect.collidepoint(mx, my):
                    self.close_tricks()
                else:
                    played = False
                    for rect, card in zip(self._trick_card_rects, cards):
                        if rect.collidepoint(mx, my):
                            self.activate_trick_card(card)
                            played = True
                            break
                    if not played:
                        self.close_tricks()  # клик по затемнению вне карт — закрыть экран
            return False

        # Мышь и горячие клавиши: карточки бокалов (156..470) и кнопки (492+) не пересекаются!
        handle_buttons(self._buttons, self.app)
        if self.closed:
            return True

        if not self.round.locked:
            for i, sc in enumerate((pygame.KSCAN_1, pygame.KSCAN_2, pygame.KSCAN_3)):
                if inp.scancode_pressed(sc):
                    self.round.select(i)
                    if self._trick_armed:
                        self.do_check_trick(i)
                    else:
                        self.do_lock_in()
                    break
            if inp.scancode_pressed(pygame.KSCAN_LEFT):
                self.round.select((self.round.selected - 1) % 3)
            if inp.scancode_pressed(pygame.KSCAN_RIGHT):
                self.round.select((self.round.selected + 1) % 3)
            if inp.scancode_pressed(pygame.KSCAN_C):
                self.do_change()
            if inp.scancode_pressed(pygame.KSCAN_Q):
                self.toggle_check_trick()
            if inp.scancode_pressed(pygame.KSCAN_T):
                self.toggle_tricks()
            if inp.enter_pressed() or inp.space_pressed():
                self.do_lock_in()
            for k in range(len(SIN_CARDS)):
                sc_f = getattr(pygame, f"KSCAN_F{k + 1}", None)
                if sc_f is not None and inp.scancode_pressed(sc_f):
                    self.do_sin(SIN_CARDS[k]["id"])

            if not self.closed and inp.mouse_pressed(1):
                mx, my = inp.mouse_pos
                handled = False
                if not handled:
                    for i in range(3):
                        cx = self._card_centers[i]
                        card_r = pygame.Rect(cx - self._card_w // 2, self._card_top, self._card_w, self._card_h)
                        if card_r.collidepoint(mx, my):
                            self.round.select(i)
                            if self._trick_armed:
                                self.do_check_trick(i)
                            else:
                                self.do_lock_in()
                            handled = True
                            break
            if not self.closed and not self.round.locked:
                self.round.update(dt)  # таймера нет — раунд сам не лочится, просто для совместимости
                self._apply_live_events()
                self._sync_bars_to_battle()
        else:
            self._update_locked_phase(dt)

        return self.closed

    # ------------------------------------------------------------------
    def _draw_check_flames(self, surf: pygame.Surface, cx: int, top_y: int, glass_w: int) -> None:
        """Розовое пламя проверки: язычки бегут ВВЕРХ по верхнему краю рюмки и по бокам."""
        t = self.t

        def tongue(fx: float, base_y: float, height: float, width: float, sway: float) -> None:
            tip_x = fx + sway
            # Внешний язычок (насыщенный розовый):
            pygame.draw.polygon(surf, (255, 80, 180), [
                (fx - width / 2, base_y), (fx - width * 0.30, base_y - height * 0.55),
                (tip_x, base_y - height),
                (fx + width * 0.30, base_y - height * 0.55), (fx + width / 2, base_y)])
            # Средний слой:
            h2, w2 = height * 0.62, width * 0.55
            pygame.draw.polygon(surf, (255, 150, 215), [
                (fx - w2 / 2, base_y), (fx - w2 * 0.3, base_y - h2 * 0.55),
                (tip_x, base_y - h2),
                (fx + w2 * 0.3, base_y - h2 * 0.55), (fx + w2 / 2, base_y)])
            # Светлое ядро у основания:
            h3, w3 = height * 0.34, width * 0.28
            pygame.draw.polygon(surf, (255, 225, 245), [
                (fx - w3 / 2, base_y), (fx, base_y - h3), (fx + w3 / 2, base_y)])

        for i in range(7):
            fx = cx + (i - 3) * (glass_w * 0.13)
            flick = 0.78 + 0.22 * math.sin(t * 11.0 + i * 1.7) + 0.10 * math.sin(t * 23.0 + i * 3.1)
            height = 40.0 * flick + 8.0
            sway = 4.0 * math.sin(t * 7.0 + i * 2.2)
            tongue(fx, top_y + 12, height, 17.0, sway)
        for side in (-1, 1):
            fx = cx + side * glass_w * 0.44
            flick = 0.75 + 0.25 * math.sin(t * 13.0 + side * 2.0)
            tongue(fx, top_y + 52, 30.0 * flick + 6.0, 13.0, 3.0 * math.sin(t * 9.0 + side))

    def _draw_glass(self, surf: pygame.Surface, g: dict, cx: int, base_y: int, selected: bool, hovered: bool = False,
                    lift: float = 0.0, drift_x: float = 0.0, scale_x: float = 1.0, scale_y: float = 1.0, alpha: int = 255) -> None:
        """Рисует ОДИН И ТОТ ЖЕ спрайт рюмки для любого напитка (drink.png, с альфой).

        `drift_x` сдвигает саму рюмку (и ауру/пламя) влево-вправо — тень на столе
        при этом остаётся на месте слота."""
        sprite = self._drink_sprite()
        eff_cx = int(round(cx + drift_x))
        draw_base = int(round(base_y - lift))
        w = max(8, int(round(sprite.get_width() * scale_x)))
        h = max(8, int(round(sprite.get_height() * scale_y)))
        use_alpha = int(alpha)
        checked = bool(g.get("checked"))

        # Тень под рюмкой (остаётся на столе, пока рюмка взлетает):
        sh_w = max(24, int(112 * scale_x))
        sh = pygame.Surface((sh_w, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (10, 6, 18, max(0, min(160, int(135 * use_alpha / 255)))), (0, 0, sh_w, 24))
        surf.blit(sh, (cx - sh_w // 2, base_y - 7))

        # Розоватая аура выбранной/проверенной рюмки:
        if selected or hovered or checked:
            halo = get_glow_surface(78, (255, 110, 199))
            hal = apply_alpha_cached(halo, max(0, min(180, int((110 if selected else 80) * use_alpha / 255))))
            surf.blit(hal, hal.get_rect(center=(eff_cx, draw_base - h // 2)))

        if (w, h) == sprite.get_size() and use_alpha == 255:
            img = sprite
        else:
            img = get_smooth_scaled(sprite, (w, h)) if (w, h) != sprite.get_size() else sprite
            img = ensure_srcalpha(img)
            if use_alpha < 255:
                img = apply_alpha_cached(img, max(0, min(255, use_alpha)))
        surf.blit(img, (eff_cx - w // 2, draw_base - h))

        if checked:
            self._draw_check_flames(surf, eff_cx, draw_base - h, w)

    # ------------------------------------------------------------------
    def _visual_offset(self, height: int) -> int:
        if self.round.locked and self.phase == "done":
            # Сам бар плавно уезжает вверх после того, как панель результатов уже убралась:
            p = _clamp01(self.phase_t / self.DONE_DELAY)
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
            layer = getattr(self, "_anim_layer", None)
            if layer is None or layer.get_size() != surf.get_size():
                layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                self._anim_layer = layer
            else:
                layer.fill((0, 0, 0, 0))
            self._draw_content(layer)
            surf.blit(layer, (0, offset))

    def _draw_drink_video(self, surf: pygame.Surface) -> None:
        """Анимация питья на весь экран поверх бара — БЕЗ подложки-прямоугольника под кадром."""
        stream = self._drink_video
        if stream is None:
            return
        frame = stream.frame_at(self._video_t)
        if frame is None:
            return
        frame = ensure_srcalpha(frame)
        sw, sh = surf.get_width(), surf.get_height()
        sc = min(sw / max(1, frame.get_width()), sh / max(1, frame.get_height()))
        if sc < 0.999 or sc > 1.001:
            dw = max(8, int(round(frame.get_width() * sc)))
            dh = max(8, int(round(frame.get_height() * sc)))
            frame = ensure_srcalpha(pygame.transform.smoothscale(frame, (dw, dh)))
        surf.blit(frame, frame.get_rect(center=(sw // 2, sh // 2)))

    def _draw_breaking_bar(self, surf: pygame.Surface, bar_r: pygame.Rect) -> None:
        """Фаза `break`: бар трезвости буквально ломается на осколки и разлетается (трезвость — 0).

        Осколки рождаются при первом draw фазы из rect бара; полёт детерминирован
        от `phase_t`: начальный импульс вверх-в стороны + гравитация + вращение + затухание.
        """
        if self._break_pending:
            self._break_pending = False
            n = self.BREAK_SHARDS
            seg_w = bar_r.w / n
            self._bar_shards = []
            for i in range(n):
                self._bar_shards.append({
                    "x": bar_r.x + seg_w * (i + 0.5), "y": float(bar_r.centery),
                    "w": max(6.0, seg_w - 3.0), "h": float(bar_r.h),
                    "vx": self.rng.uniform(-170.0, 170.0) + (i - (n - 1) / 2.0) * 30.0,
                    "vy": self.rng.uniform(-270.0, -95.0),
                    "rot": self.rng.uniform(-170.0, 170.0), "vr": self.rng.uniform(-380.0, 380.0),
                    "fill": (110, 190, 255) if i % 3 else (170, 235, 255),
                })
        t = float(self.phase_t)
        fade = max(0.0, 1.0 - t / self.BREAK_ANIM_DURATION)
        grav = 640.0
        for sh in self._bar_shards:
            x = sh["x"] + sh["vx"] * t
            y = sh["y"] + sh["vy"] * t + 0.5 * grav * t * t
            piece = pygame.Surface((max(2, int(sh["w"])), max(2, int(sh["h"]))), pygame.SRCALPHA)
            pygame.draw.rect(piece, sh["fill"] + (int(255 * fade),), piece.get_rect(), border_radius=3)
            piece = ensure_srcalpha(pygame.transform.rotate(piece, sh["rot"] + sh["vr"] * t))
            surf.blit(piece, piece.get_rect(center=(int(x), int(y))))

    def _draw_result_panel(self, surf: pygame.Surface) -> None:
        """Панель-разоблачение фазы `result`: напиток + крепость сверху, бар трезвости ниже."""
        res = self.round.last_result or {}
        if not res:
            return
        sw = surf.get_width()
        slide = 0.0
        if self.phase == "result":
            slide = -26.0 * (1.0 - _ease_out(self.phase_t / 0.35))
        elif self.phase == "result_exit":
            slide = -30.0 * _smoothstep(self.phase_t / self.RESULT_EXIT_DURATION)
        panel = pygame.Rect(sw // 2 - 320, int(142 + slide), 640, 258)
        draw_round_panel(surf, panel, fill=(38, 20, 54), border=(255, 150, 220), radius=16, width=3, shadow=True)
        y = panel.y + 16
        draw_text(surf, self.app.fonts.current(13, bold=True), "ТЫ ВЫПИЛ:", (panel.centerx, y), (255, 150, 220), anchor="center")
        name = res.get("chosen_name") or DRINKS[res.get("chosen_drink_id", "")]["name"]
        draw_text(surf, fit_font(self.app.fonts, name, 32, panel.w - 40, bold=True), name,
                  (panel.centerx, y + 22), (255, 255, 255), anchor="center", outline=2)
        draw_text(surf, self.app.fonts.current(20, bold=True), f"Крепкость: {res.get('chosen_abv')} ABV",
                  (panel.centerx, y + 64), (255, 214, 110), anchor="center")

        before = float(self._sobriety_before if self._sobriety_before is not None else res.get("player_sobriety_before", self._display_sobriety))
        after = float(self._sobriety_after if self._sobriety_after is not None else res.get("player_sobriety_after", self._display_sobriety))
        delta = after - before
        y_bar = panel.y + 108
        draw_text(surf, self.app.fonts.current(16, bold=True), "Твоя трезвость", (panel.x + 28, y_bar), (130, 228, 255))
        dcol = (120, 255, 150) if delta > 0 else ((255, 140, 120) if delta < 0 else (220, 220, 230))
        draw_text(surf, self.app.fonts.current(16, bold=True), f"{before:.0f}% -> {after:.0f}%  ({delta:+.0f}%)",
                  (panel.right - 28, y_bar), dcol, anchor="topright")
        bar_r = pygame.Rect(panel.x + 28, y_bar + 26, panel.w - 56, 28)
        if self.phase == "break":
            self._draw_breaking_bar(surf, bar_r)
        else:
            draw_bar(surf, bar_r, self._display_sobriety / 100.0, (110, 190, 255), (24, 34, 50), border=(170, 235, 255))
        draw_text(surf, self.app.fonts.current(15, bold=True), f"Трезвость: {math.ceil(self._display_sobriety)}%",
                  (panel.centerx, y_bar + 62), (220, 246, 255), anchor="center")

        y = panel.y + 196
        if res.get("overflow"):
            draw_text(surf, self.app.fonts.current(14, bold=True), "ПЕРЕПОЛНЕНИЕ ФАМ СУЛЬ (40/40)! Сергею — урон и оглушение!",
                      (panel.centerx, y), (255, 132, 224), anchor="center")
        elif res.get("good_for_player"):
            draw_text(surf, self.app.fonts.current(14, bold=True), "Минимальная крепость на стойке — отличный выбор!",
                      (panel.centerx, y), (130, 255, 155), anchor="center")
        draw_text_lines(surf, self.app.fonts.current(12), res.get("player_effect", ""),
                        (panel.x + 28, y + 22), panel.w - 56, color=(238, 232, 255), line_height=15, max_lines=2)

    # ------------------------------------------------------------------
    def _draw_tricks_menu(self, surf: pygame.Surface) -> None:
        """Экран «ТРЮКИ»: три настоящие портретные карты в стиле карточных игр.

        Каждая карта: цветная плашка-шапка с римским номером и названием,
        художественное окно (эмоция/рюмка с пламенем), тип карты, описание,
        нижняя полоса эффекта и статус (карты в запасе / уже сыграно).
        Клик по карте играет её (`activate_trick_card`), hover — подъём и свечение.
        """
        if not self._tricks_open or self.round.locked:
            self._hovered_trick_card = None
            self._hovered_sin = None
            self._hovered_trick = None
            return
        sw, sh = surf.get_width(), surf.get_height()
        mx, my = self.app.input.mouse_pos
        rects = self._trick_card_rects_for_width(sw)
        self._trick_card_rects = rects
        self._tricks_close_rect = self._tricks_close_rect_for_width(sw)
        if len(rects) >= 3:
            self._check_trick_rect = rects[0]
            self._sin_rects = [(rects[1], SIN_CARDS[0]), (rects[2], SIN_CARDS[1])]
        cards = self._trick_menu_cards()

        # Затемнение всего бара под меню + шапка экрана:
        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((10, 5, 22, 208))
        surf.blit(veil, (0, 0))
        header = pygame.Rect(40, 34, sw - 80, 74)
        draw_round_panel(surf, header, fill=(36, 18, 54), border=(255, 150, 220), radius=14, width=3, shadow=True)
        draw_text(surf, self.app.fonts.current(28, bold=True), "ТРЮКИ", (header.x + 24, header.y + 8), (255, 214, 110))
        draw_text(surf, self.app.fonts.current(14),
                  "Клик по карте — сыграть её сразу. «Проверка» после клика ждёт клика по рюмке.",
                  (header.x + 24, header.y + 44), (236, 224, 255))
        close_r = self._tricks_close_rect
        hov_close = close_r.collidepoint(mx, my)
        draw_round_panel(surf, close_r, fill=(92, 64, 132) if hov_close else (54, 32, 74),
                         border=(255, 190, 230) if hov_close else (176, 140, 220), radius=10, width=2, shadow=hov_close)
        draw_text(surf, self.app.fonts.current(15, bold=True), "ЗАКРЫТЬ", close_r.center, (255, 244, 255), anchor="center")

        hovered_card: dict | None = None
        for idx, (card, base) in enumerate(zip(cards, rects)):
            color = tuple(int(c) for c in card["color"])
            is_check = card["kind"] == "trick"
            used = (not is_check) and str(card["id"]) in self.round.used_sins
            count = int(self.round.check_cards) if is_check else 0
            disabled = used or (is_check and count <= 0)
            hov = base.collidepoint(mx, my) and not disabled
            if hov:
                hovered_card = card
            # Появление карт лесенкой + hover-подъём (хитбокс остаётся base-rect):
            prog = _ease_out((self._tricks_open_t - idx * 0.07) / 0.28)
            dy = int(round((1.0 - prog) * 26)) - (10 if hov else 0)
            r = base.move(0, dy)
            armed = is_check and self._trick_armed
            fill = (24, 22, 34) if used else ((62, 44, 82) if hov else (36, 27, 52))
            border = (92, 88, 104) if used else color
            draw_round_panel(surf, r, fill=fill, border=border, radius=18,
                             width=4 if (hov or armed) else 3, shadow=hov or armed)
            # Внутренняя рамка в цвет карты — «рубашка» настоящей карты:
            inner = pygame.Rect(r.x + 10, r.y + 10, r.w - 20, r.h - 20)
            pygame.draw.rect(surf, tuple(int(c * 0.55) for c in color), inner, width=2, border_radius=12)
            if hov or armed:
                pygame.draw.rect(surf, (255, 255, 255), r.inflate(6, 6), width=2, border_radius=20)

            # Шапка: римский номер в медальоне + название на цветной плашке.
            banner = pygame.Rect(r.x + 12, r.y + 12, r.w - 24, 52)
            draw_round_panel(surf, banner, fill=(92, 88, 104) if used else color, radius=10, width=0, shadow=False)
            pygame.draw.circle(surf, (24, 18, 34), (r.x + 40, banner.centery), 17)
            draw_text(surf, self.app.fonts.current(14, bold=True), str(card.get("roman", idx + 1)),
                      (r.x + 40, banner.centery), (255, 244, 255), anchor="center")
            draw_text(surf, fit_font(self.app.fonts, card["name"], 22, r.w - 96, bold=True), card["name"],
                      (banner.centerx + 16, banner.centery), (24, 18, 30), anchor="center")
            if is_check:
                bx, by = r.right - 26, r.y + 26
                pygame.draw.circle(surf, (244, 242, 250), (bx, by), 15)
                draw_text(surf, self.app.fonts.current(13, bold=True), f"×{count}", (bx, by), (180, 30, 110), anchor="center")

            # Художественное окно: рюмка с розовым пламенем у «Проверки», эмоция у грехов.
            art = pygame.Rect(r.x + 18, r.y + 78, r.w - 36, 150)
            draw_round_panel(surf, art, fill=(22, 16, 36) if not used else (18, 16, 28),
                             border=(92, 88, 104) if used else color, radius=12, width=2, shadow=False)
            for corner in ((art.x + 12, art.y + 12), (art.right - 12, art.y + 12),
                           (art.x + 12, art.bottom - 12), (art.right - 12, art.bottom - 12)):
                pygame.draw.circle(surf, color if not used else (92, 88, 104), corner, 4)
            if is_check:
                sprite = self._drink_sprite()
                sprite_h = 118
                sprite_w = max(8, int(round(sprite_h * sprite.get_width() / max(1, sprite.get_height()))))
                img = ensure_srcalpha(get_smooth_scaled(sprite, (sprite_w, sprite_h)))
                top_y = art.bottom - 14 - sprite_h
                surf.blit(img, (art.centerx - sprite_w // 2, top_y))
                self._draw_check_flames(surf, art.centerx, top_y, sprite_w)
            else:
                em = self.app.assets.emote_surf(card["emote"], 3)
                if em is not None:
                    # Эмоцию — крупной в центр окна (и вверх, и вниз под ~104px по высоте):
                    sc = min(104 / max(1, em.get_height()), 220 / max(1, em.get_width()))
                    em = ensure_srcalpha(get_smooth_scaled(
                        em, (max(8, int(round(em.get_width() * sc))), max(8, int(round(em.get_height() * sc))))))
                    surf.blit(em, em.get_rect(center=art.center))
            if used:
                veil_c = pygame.Surface((art.w - 6, art.h - 6), pygame.SRCALPHA)
                veil_c.fill((18, 14, 30, 170))
                surf.blit(veil_c, (art.x + 3, art.y + 3))

            type_label = "ТРЮК · РАСХОДНИК" if is_check else "ГРЕХ · ОДИН РАЗ ЗА ВИЗИТ"
            draw_text(surf, self.app.fonts.current(12, bold=True), type_label,
                      (r.centerx, art.bottom + 12), (150, 146, 165) if used else color, anchor="center")
            draw_text_lines(surf, self.app.fonts.current(14), card["desc"],
                            (r.x + 22, art.bottom + 36), r.w - 44,
                            color=(150, 146, 165) if used else (248, 244, 255), line_height=19, max_lines=4)

            # Статус и нижняя полоса эффекта:
            if is_check:
                status = "ВЗВЕДЕНА — кликни рюмку!" if armed else f"Карт в запасе: {count}"
                status_col = (255, 160, 225) if armed else (255, 150, 220)
            elif used:
                status, status_col = "УЖЕ СЫГРАНА В ЭТОМ ВИЗИТЕ", (150, 146, 165)
            else:
                status, status_col = "ГОТОВА К СЫГРЕ", (140, 255, 170)
            draw_text(surf, self.app.fonts.current(13, bold=True), status,
                      (r.centerx, r.bottom - 84), status_col, anchor="center")
            strip = pygame.Rect(r.x + 16, r.bottom - 64, r.w - 32, 44)
            draw_round_panel(surf, strip, fill=(30, 22, 44) if not used else (24, 22, 34),
                             border=(92, 88, 104) if used else color, radius=10, width=2, shadow=False)
            draw_text_lines(surf, self.app.fonts.current(12), card["short"],
                            (strip.x + 10, strip.y + 5), strip.w - 20,
                            color=(150, 146, 165) if used else (255, 244, 255), line_height=15, max_lines=2)

            if used or (is_check and count <= 0):
                veil_c = pygame.Surface((r.w - 20, r.h - 76), pygame.SRCALPHA)
                veil_c.fill((18, 14, 30, 165))
                surf.blit(veil_c, (r.x + 10, r.y + 68))
                stamp_text = "УЖЕ БЫЛО" if used else "НЕТ КАРТ"
                stamp = pygame.Rect(r.centerx - 62, r.centery - 14, 124, 28)
                draw_round_panel(surf, stamp, fill=(54, 24, 40), border=(255, 110, 110), radius=8, width=1, shadow=False)
                draw_text(surf, self.app.fonts.current(12, bold=True), stamp_text, stamp.center, (255, 142, 142), anchor="center")

        self._hovered_trick_card = hovered_card
        self._hovered_sin = hovered_card if (hovered_card is not None and hovered_card.get("kind") == "sin") else None
        self._hovered_trick = TRICK_CARDS[0] if (hovered_card is not None and hovered_card.get("kind") == "trick") else None

        cards_bottom = rects[0].bottom if rects else 556
        _footer_text = "Клик по карте — сыграть её · Esc / T — закрыть · Q — «Проверка» без меню"
        _footer_font = self.app.fonts.current(13)
        _footer_w = _footer_font.size(_footer_text)[0] + 36
        _footer_r = pygame.Rect(sw // 2 - _footer_w // 2, cards_bottom + 10, _footer_w, 28)
        draw_round_panel(surf, _footer_r, fill=(26, 14, 40), border=(130, 90, 170), radius=9, width=1, shadow=False)
        draw_text(surf, _footer_font, _footer_text, _footer_r.center, (210, 200, 240), anchor="center")


    def _draw_counter_top(self, surf: pygame.Surface, counter_r: pygame.Rect, plank_y: int) -> None:
        """Столешница стойки: доски с вертикальным градиентом, волокнами дерева, стыками
        и сучками, верхней кромкой-бликом, нижней фаской и мягкой тенью под рюмками.
        Всё детерминировано от координат (без RNG на кадр — текстура не «дышит»)."""
        x0, x1 = counter_r.x + 12, counter_r.right - 12
        w, h = x1 - x0, 46
        pygame.draw.rect(surf, (104, 58, 36), (x0, plank_y, w, h), border_radius=7)
        bands = 6
        for i in range(bands):
            t = i / max(1, bands - 1)
            col = (int(142 - 54 * t), int(86 - 40 * t), int(54 - 26 * t))
            by = plank_y + int(i * h / bands)
            bh = int((i + 1) * h / bands) - int(i * h / bands)
            radius = 7 if i in (0, bands - 1) else 0
            pygame.draw.rect(surf, col, (x0 + 2, by, w - 4, bh), border_radius=radius)
        tex = pygame.Surface((w, h), pygame.SRCALPHA)
        plank_w = 172
        for px in range(x0 + plank_w, x1 - 8, plank_w):  # стыки досок: тень + блик рядом
            lx = px - x0
            pygame.draw.line(tex, (66, 36, 20, 200), (lx, 3), (lx, h - 4), 2)
            pygame.draw.line(tex, (176, 118, 72, 120), (lx + 3, 3), (lx + 3, h - 4), 1)
        for k in range(30):  # волны волокон дерева
            gy = 5 + (k * 37) % max(6, h - 10)
            col_k = (74, 42, 24, 130) if k % 2 else (168, 108, 64, 90)
            pts = [(wx, gy + math.sin(wx * 0.045 + k * 1.7) * 1.6) for wx in range(6, w - 6, 26)]
            if len(pts) > 1:
                pygame.draw.lines(tex, col_k, False, pts, 2)
        for k in range(4):  # сучки дерева
            kx = 60 + (k * 317 + 91) % max(80, w - 160)
            ky = 12 + (k * 13) % max(6, h - 24)
            for rr, cc in ((9, (70, 40, 22, 170)), (6, (96, 56, 32, 180)), (3, (58, 32, 18, 200))):
                pygame.draw.ellipse(tex, cc, (kx - rr, ky - rr // 2, rr * 2, rr))
        for cx in self._card_centers:  # мягкая тень под каждой рюмкой
            lx = cx - x0
            pygame.draw.ellipse(tex, (24, 12, 6, 120), (lx - 58, h - 13, 116, 10))
        surf.blit(tex, (x0, plank_y))
        pygame.draw.line(surf, (198, 140, 92), (x0 + 10, plank_y + 2), (x1 - 10, plank_y + 2), 2)
        pygame.draw.rect(surf, (58, 30, 18), (x0 + 4, plank_y + h - 7, w - 8, 5), border_radius=3)

    def _draw_content(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        sw, sh = surf.get_width(), surf.get_height()
        mx, my = self.app.input.mouse_pos

        veil = getattr(self, "_veil_cache", None)
        if veil is None or veil.get_size() != (sw, sh):
            veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            veil.fill((24, 10, 38, 222))
            self._veil_cache = veil
        surf.blit(veil, (0, 0))

        # Шапка (таймера больше НЕТ — спешить некуда):
        bar_header = pygame.Rect(16, 10, sw - 32, 70)
        draw_round_panel(surf, bar_header, fill=(44, 20, 66), border=(236, 110, 186), radius=14, width=3, shadow=True)
        draw_text(surf, self.app.fonts.current(26, bold=True), "ШОТ-РУЛЕТКА БОГИНИ ПАНДЕМОНИУМ", (bar_header.x + 22, 18), (255, 214, 110))
        draw_text(surf, self.app.fonts.current(14), f"Выбор {self.drinks_completed + 1} из {self.drinks_required} · ты пьёшь одну рюмку, Фам Суль — остальные!", (bar_header.x + 24, 52), (236, 224, 255))
        draw_text(surf, self.app.fonts.current(15, bold=True), f"Карт «Проверка»: {self.round.check_cards}", (bar_header.right - 22, 18), (255, 150, 220), anchor="topright")
        draw_text(surf, self.app.fonts.current(13), "Клик / 1–3 — пить · T — трюки · Q — проверка · C — Реролл · F1–F2 — грехи", (bar_header.right - 22, 52), (210, 200, 240), anchor="topright")

        # Левая панель: шкалы + СПИСОК КРЕПОСТЕЙ НА СТОЙКЕ (без порядка!).
        left_panel = pygame.Rect(14, 88, 248, 486)
        draw_round_panel(surf, left_panel, fill=th["panel"], border=(186, 110, 226), radius=14, width=2, shadow=True)
        disp_sobriety = self._display_sobriety if self.round.locked else max(0.0, min(100.0, 100.0 - self.round.player_drunk))
        disp_famsul = self._display_famsul if self.round.locked else float(self.round.famsul_drunk)
        y = left_panel.y + 12
        draw_text(surf, self.app.fonts.current(16, bold=True), "Шкала Фам Суль (0–40)", (left_panel.x + 14, y), (255, 172, 226))
        draw_bar(surf, (left_panel.x + 14, y + 24, left_panel.w - 28, 20), disp_famsul / FAMSUL_DRUNK_MAX, (216, 74, 196), (44, 22, 52), border=(255, 170, 240))
        draw_text(surf, self.app.fonts.current(15, bold=True), f"{disp_famsul:.1f} / 40", (left_panel.centerx, y + 34), (255, 230, 255), anchor="center", outline=2)
        draw_text_lines(surf, self.app.fonts.current(11), "Переполнение 40/40 оглушает и бьёт ТОЛЬКО Сергея!", (left_panel.x + 14, y + 70), left_panel.w - 28, color=(232, 210, 250), line_height=14, max_lines=2)

        y += 112
        pygame.draw.line(surf, (90, 68, 120), (left_panel.x + 12, y), (left_panel.right - 12, y), 2)
        y += 10
        draw_text(surf, self.app.fonts.current(17, bold=True), "Твоя трезвость", (left_panel.x + 14, y), (130, 228, 255))
        draw_bar(surf, (left_panel.x + 14, y + 24, left_panel.w - 28, 20), disp_sobriety / PLAYER_DRUNK_MAX, (110, 190, 255), (24, 34, 50), border=(170, 235, 255))
        draw_text(surf, self.app.fonts.current(15, bold=True), f"Трезвость: {math.ceil(disp_sobriety)}%", (left_panel.centerx, y + 34), (255, 255, 255), anchor="center", outline=2)
        draw_text_lines(surf, self.app.fonts.current(11), "Вода лечит и восстанавливает трезвость.", (left_panel.x + 14, y + 70), left_panel.w - 28, color=(210, 228, 246), line_height=14, max_lines=2)

        y += 112
        pygame.draw.line(surf, (90, 68, 120), (left_panel.x + 12, y), (left_panel.right - 12, y), 2)
        y += 10
        draw_text(surf, self.app.fonts.current(16, bold=True), "На стойке сейчас:", (left_panel.x + 14, y), (255, 214, 110))
        # ВСЕ ТРИ крепости с дублями: набор 1/1/5 обязан показать три строки.
        rows_y = y + 24
        for i, abv in enumerate(self.round.present_abvs()):
            row = pygame.Rect(left_panel.x + 14, rows_y + i * 28, left_panel.w - 28, 24)
            draw_round_panel(surf, row, fill=(52, 32, 66), border=(255, 170, 236), radius=7, width=1, shadow=False)
            draw_text(surf, self.app.fonts.current(14, bold=True), f"{abv} ABV", (row.centerx, row.centery), (255, 240, 255), anchor="center")
        draw_text_lines(surf, self.app.fonts.current(11), "Порядок рюмок неизвестен!",
                        (left_panel.x + 14, rows_y + len(self.round.present_abvs()) * 28 + 4), left_panel.w - 28,
                        color=(232, 210, 250), line_height=14, max_lines=2)

        # Маленькая стоящая Фам Суль внизу левой панели + эмоция состояния:
        fam_surf = self.app.assets.famsul_battle_surface(self.t)
        if fam_surf is not None:
            fs = get_smooth_scaled(fam_surf, (62, int(62 * fam_surf.get_height() / fam_surf.get_width())))
            surf.blit(fs, fs.get_rect(midbottom=(left_panel.centerx - 36, left_panel.bottom - 8)))
        em_name = "SOshocked" if disp_famsul >= 32 else ("kiss" if disp_famsul >= 20 else "drunk")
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
            danger = i in self.round.marked_danger
            if sel and not self.round.locked:
                _fill, _border, _bw = (66, 32, 72), (255, 216, 96), 3
            elif hov:
                _fill, _border, _bw = (94, 50, 110), (255, 190, 230), 3
            else:
                _fill, _border, _bw = (40, 22, 48), (108, 72, 126), 2
            if danger:
                _border, _bw = (255, 90, 90), 4
            draw_round_panel(surf, slot_box, fill=_fill, border=_border, radius=14, width=_bw, shadow=False)

        # 2) Деревянная столешница под бокалами (поверх фонов слотов, ПОД бокалами):
        plank_y = self._plank_y
        self._draw_counter_top(surf, counter_r, plank_y)

        # 3) Одинаковые рюмки (спрайт drink.png) + подписи. Никаких запахов/цветов/имён ДО питья:
        chosen = self._chosen_slot if self.round.locked else None
        if chosen is None and self.round.locked:
            chosen = self.round.chosen_slot
        for i, g in enumerate(self.round.glasses):
            cx = self._card_centers[i]
            sel = (self.round.selected == i)
            slot_box = pygame.Rect(cx - self._card_w // 2, self._card_top, self._card_w, self._card_h)

            hov_g = (self._hovered_glass == i)
            tag_col = (255, 230, 120) if sel else ((255, 200, 240) if hov_g else (220, 205, 235))
            # Рюмки Фам Суль: какая по счёту она берёт, уже ли ушла и какая — следующая:
            fam_idx = self._famsul_order.index(i) if i in self._famsul_order else -1
            fam_anim = ("famsul1" if fam_idx == 0 else "famsul2") if fam_idx >= 0 else None
            _after_famsul = ("famsul2", "gap", "video", "wait", "result", "break", "result_exit", "done")
            fam_taken = bool(fam_idx >= 0 and ((fam_idx == 0 and self.phase in _after_famsul)
                                               or (fam_idx == 1 and self.phase in _after_famsul[1:])))
            fam_gone = bool(self.round.locked and fam_taken)
            fam_next = bool((fam_idx == 0 and self.phase == "famsul_pause")
                            or (fam_idx == 1 and self.phase == "famsul1"))
            if self.round.locked and i == chosen:
                tag = "Рюмка №{} — ТВОЯ РЮМКА".format(i + 1)
            elif self.round.locked and fam_idx >= 0:
                if self.phase == fam_anim:
                    tag = f"Рюмка №{i + 1} — Фам Суль берёт!"
                    tag_col = (255, 170, 230)
                elif fam_taken:
                    tag = f"Рюмка №{i + 1} — уже у Фам Суль"
                    tag_col = (255, 170, 230)
                elif fam_next:
                    tag = f"Рюмка №{i + 1} — Фам Суль: следующая"
                else:
                    tag = f"Рюмка №{i + 1} — Фам Суль"
            elif sel and not self.round.locked:
                tag = f"Рюмка №{i + 1} — ВЫБРАНА!"
            elif hov_g:
                tag = f"Рюмка №{i + 1}  · клик — пить!"
            elif self._trick_armed:
                tag = f"Рюмка №{i + 1}  · клик — проверить!"
            else:
                tag = f"Рюмка №{i + 1}  (клик — пить)"
            # Hover-«приподнимание» бокала под курсором на 10px; выбранная взлетает в фазе `glass`:
            base_y = plank_y + 34 - (10 if hov_g else 0)
            if self.round.locked and i == chosen:
                if self.phase == "glass":
                    lift, sx, sy, alpha = self._glass_anim_transform(self.phase_t / self.GLASS_ANIM_DURATION)
                    if alpha > 0:
                        self._draw_glass(surf, g, cx, base_y, sel, hovered=False, lift=lift, scale_x=sx, scale_y=sy, alpha=alpha)
                elif self.phase == "idle":
                    self._draw_glass(surf, g, cx, base_y, sel, hovered=False)
                # После фазы `glass` рюмка уже «выпита» — её нет на стойке.
            elif self.round.locked and fam_idx >= 0:
                if self.phase == fam_anim:
                    # Фам Суль берёт именно эту рюмку: взлетает и уезжает влево к ней.
                    lift, drift_x, sx, sy, alpha = self._famsul_glass_transform(self.phase_t / self.FAMSUL_TAKE_DURATION)
                    if alpha > 0:
                        self._draw_glass(surf, g, cx, base_y, True, hovered=False, lift=lift, drift_x=drift_x, scale_x=sx, scale_y=sy, alpha=alpha)
                elif self.phase in ("glass", "famsul_pause", "idle") or (fam_idx == 1 and self.phase == "famsul1"):
                    # Ещё стоит на стойке; «следующую» подсвечиваем розовой аурой.
                    self._draw_glass(surf, g, cx, base_y, sel, hovered=fam_next)
                # Иначе Фам Суль её уже забрала — рюмки на стойке больше нет.
            else:
                self._draw_glass(surf, g, cx, base_y, sel, hovered=hov_g)

            # Тег слота — ПОСЛЕ рюмки, иначе взлетающая рюмка перекрывает свою подпись;
            # fit_font: длинные теги Фам Суль уже соседних слотов не налезают на них.
            draw_text(surf, fit_font(self.app.fonts, tag, 15, self._card_w - 14, bold=True), tag,
                      (cx, slot_box.y + 7), tag_col, anchor="center")

            # Над проверенной рюмкой — розовая плашка с крепостью (само пламя рисует _draw_glass):
            if g.get("checked") and not fam_gone:
                pill = pygame.Rect(cx - 72, slot_box.y + 30, 144, 30)
                draw_round_panel(surf, pill, fill=(92, 24, 78), border=(255, 120, 210), radius=9, width=2, shadow=True)
                draw_text(surf, self.app.fonts.current(17, bold=True), f"{g['abv']} ABV", (cx, pill.y + 5), (255, 245, 255), anchor="center")
            elif i in self.round.revealed_abv and not fam_gone:
                draw_text(surf, self.app.fonts.current(14, bold=True), f"ГОРДЫНЯ: ABV = {g['abv']}", (cx, slot_box.y + 32), (120, 255, 150), anchor="center", outline=2)
            if i in self.round.marked_danger and not fam_gone:
                draw_text(surf, self.app.fonts.current(12, bold=True), "ЗАВИСТЬ: ЗДЕСЬ САМАЯ КРЕПКАЯ!", (cx, slot_box.bottom - 26), (255, 140, 140), anchor="center", outline=2)

        # Сообщение в msg_r (или всплывающая подсказка при наведении на карту/трюк — ниже):
        draw_text_lines(surf, self.app.fonts.current(14), self.info_msg, (msg_r.x + 12, msg_r.y + 6), msg_r.w - 24, color=(255, 240, 210), line_height=18, max_lines=2)

        # Нижняя часть стойки: кнопки ДО питья (итоги — в панели-разоблачении после видео):
        if not self.round.locked:
            _hint = ("Проверка взведена — кликни рюмку, чтобы узнать её крепость!" if self._trick_armed else
                     "Клик по рюмке — выпить. Сначала открой «ТРЮКИ» и сыграй карту, потом кликни рюмку!")
            draw_text(surf, self.app.fonts.current(13), _hint,
                      (counter_r.centerx, 561), (248, 240, 255), anchor="center")

        # Внизу ОДНА кнопка «ТРЮКИ» (рисует её Button из _buttons в конце кадра):
        # ряд отдельных карт убран — карты живут на отдельном экране поверх бара.
        self._hovered_sin = None
        self._hovered_trick = None
        self._hovered_trick_card = None
        if (not self.round.locked and not self._tricks_open
                and self._tricks_button_rect is not None
                and self._tricks_button_rect.collidepoint(mx, my)):
            draw_round_panel(surf, msg_r, fill=(44, 16, 40), border=(255, 150, 220), radius=9, width=2, shadow=False)
            draw_text(surf, self.app.fonts.current(12, bold=True), "ТРЮКИ (T или клик) — открыть карты:", (msg_r.x + 10, msg_r.y + 4), (255, 150, 220))
            draw_text_lines(surf, self.app.fonts.current(12), "Проверка, Гордыня и Зависть — настоящие карты: клик по карте играет её сразу.", (msg_r.x + 10, msg_r.y + 22), msg_r.w - 20, color=(248, 244, 255), line_height=16, max_lines=2)

        # Подсказка под рядом карт (панели-всех-напитков снизу больше нет — крепости сбоку):
        hint_bar = pygame.Rect(16, 670, sw - 32, 44)
        draw_round_panel(surf, hint_bar, fill=(26, 20, 42), border=(176, 140, 220), radius=10, width=2, shadow=True)
        draw_text(surf, self.app.fonts.current(13), "Клик по рюмке — выпить · кнопка «ТРЮКИ» — карты Проверка/Гордыня/Зависть · таймера нет, думай спокойно",
                  (sw // 2, hint_bar.y + 13), (248, 240, 255), anchor="center")

        draw_buttons(surf, self._buttons, self.app)

        # Экран «ТРЮКИ» поверх бара (до питья; после Lock In меню уже закрыто):
        if self._tricks_open and not self.round.locked:
            self._draw_tricks_menu(surf)

        # Панель-разоблачение после видео + само видео поверх бара:
        if self.round.locked and self.phase in ("result", "break", "result_exit"):
            self._draw_result_panel(surf)
        if self.phase == "video":
            self._draw_drink_video(surf)
