# -*- coding: utf-8 -*-
"""Объекты одного запуска игры (не сохраняются на диск при перезапуске)."""
from __future__ import annotations

import time


class SessionState:
    """Флаги, которые живут ровно одну сессию приложения.

    Счётчики салюта и возрождений обновляются при каждой повторной попытке.
    """

    def __init__(self) -> None:
        self.saliut_played: bool = False
        self.saliut_play_count: int = 0
        self.rezero_play_count: int = 0
        self.deaths_this_session: int = 0
        self.retries_this_session: int = 0
        self.wins_this_session: int = 0
        self.battles_started_this_session: int = 0
        self.intro_seen_modes: set[str] = set()
        self.created_at = time.time()
        self.active_endings_this_session: list[str] = []
        self.vlad_ready_for_battle: bool = False   # ставится в музее после z.mp4; в бою Влад вызывается только вручную
        self.cursors_seen: set[int] = set()        # слоты 0..219, просмотренные в Музее курсоров
        self.last_intro_choice: int | None = None  # последний выбор игрока на интро (0, 1, 2)
        # Мем «я очень устал, босс» (assets/memes/ia-ochen-ustal-boss): считается ПОПЫТКА
        # внутри текущего захода из меню. Первая смерть — без мема; со второй попытки он
        # может выпасть (30%) и только ОДИН раз за заход: чтобы шанс был снова, надо
        # выйти в главное меню и нажать «Играть» (это новый заход).
        self.run_attempts: int = 1
        self.ustal_meme_played: bool = False
        # Иммунитет мема-хомяка в главном меню: `time.monotonic()`-секунды, до которых звук молчит.
        self.hamster_meme_muted_until: float = 0.0
        # Приветствие Навального «О, ты вернулся!» — один раз за запуск игры.
        self.navalniy_welcomed: bool = False

    def claim_saliut(self) -> bool:
        """Регистрирует запуск салюта на очередной повторной попытке."""
        self.saliut_played = True
        self.saliut_play_count += 1
        return True

    def mark_death(self) -> None:
        self.deaths_this_session += 1

    def mark_retry(self) -> None:
        self.retries_this_session += 1

    # ---------------------------------------------------------------- заход из меню
    def begin_run(self) -> None:
        """Новый заход из главного меню («Играть»): снова первая попытка, мемы опять доступны."""
        self.run_attempts = 1
        self.ustal_meme_played = False

    def next_attempt(self) -> int:
        """Ещё одна попытка внутри того же захода (retry после смерти, рестарт из паузы)."""
        self.run_attempts += 1
        return self.run_attempts

    def can_play_ustal_meme(self) -> bool:
        """«я очень устал, босс» — только со ВТОРОЙ попытки захода и максимум раз за заход."""
        return self.run_attempts > 1 and not self.ustal_meme_played

    def claim_ustal_meme(self) -> bool:
        """Отмечает выпадение мема. False — если он уже был в этом заходе (или рано)."""
        if not self.can_play_ustal_meme():
            return False
        self.ustal_meme_played = True
        return True
