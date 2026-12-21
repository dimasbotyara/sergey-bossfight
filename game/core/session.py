# -*- coding: utf-8 -*-
"""Объекты одного запуска игры (не сохраняются на диск при перезапуске)."""
from __future__ import annotations

import time


class SessionState:
    """Флаги, которые живут ровно одну сессию приложения.

    Сюда относится обязательное правило: звук saliut-eblany... при повторной
    попытке после смерти звучит РОВНО ОДИН раз за сессию. После перезапуска
    игры создаётся новый SessionState, и звук снова может прозвучать.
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
        self.vlad_ready_for_battle: bool = False   # ставится в музее Влада после z.mp4 -> раннее появление в бою
        self.cursors_seen: set[int] = set()        # слоты 0..219, просмотренные в Музее курсоров
        self.last_intro_choice: int | None = None  # последний выбор игрока на интро (0, 1, 2)

    def claim_saliut(self) -> bool:
        """Помечает, что saliut прозвучал. Возвращает True только первый раз."""
        if self.saliut_played:
            return False
        self.saliut_played = True
        self.saliut_play_count += 1
        return True

    def mark_death(self) -> None:
        self.deaths_this_session += 1

    def mark_retry(self) -> None:
        self.retries_this_session += 1
