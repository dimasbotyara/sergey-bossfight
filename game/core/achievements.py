# -*- coding: utf-8 -*-
"""Сервис достижений: подсчёт, разблокировка и очередь уведомлений."""
from __future__ import annotations

from typing import Callable

from game.data.achievements import ACHIEVEMENT_MAP, STAT_ACHIEVEMENTS
from .save_manager import ProfileData


class AchievementService:
    def __init__(self, profile: ProfileData, on_unlock: Callable[[dict], None] | None = None) -> None:
        self.profile = profile
        self.on_unlock = on_unlock
        self.museum_sounds_seen: set[str] = set()
        self.battle_locked: bool = False
        # подтягиваем уже открытые статистические ачивки без повторных уведомлений
        self.refresh(silent=True)

    def lock_for_battle(self) -> None:
        """Заблокировать выдачу достижений до конца текущего боя (использованы читы)."""
        self.battle_locked = True

    def unlock_battle_lock(self) -> None:
        """Снять античит-блокировку достижений (новый бой, респавн или выход в меню)."""
        self.battle_locked = False

    def total_wins(self) -> int:
        return int(self.profile.stat("wins_anya") + self.profile.stat("wins_famsul"))

    def grant(self, ach_id: str) -> bool:
        """Выдать достижение по событию (если ещё не открыто — с уведомлением)."""
        if self.battle_locked or ach_id not in ACHIEVEMENT_MAP:
            return False
        is_new = self.profile.unlock(ach_id)
        if is_new and self.on_unlock:
            self.on_unlock(ACHIEVEMENT_MAP[ach_id])
        return is_new

    def set_metric(self, ach_id: str, value: float) -> bool:
        """Установить числовой прогресс ачивки (выдаёт тост, если она открылась)."""
        if self.battle_locked:
            return False
        was_unlocked = self.profile.is_unlocked(ach_id)
        self.give_progress(ach_id, value)
        return (not was_unlocked) and self.profile.is_unlocked(ach_id)

    def give_progress(self, ach_id: str, value: float) -> None:
        """Устанавливает прогресс прогресс-ачивки и выдаёт тост при разблокировке."""
        if self.battle_locked:
            return
        info = ACHIEVEMENT_MAP.get(ach_id)
        if not info or self.profile.is_unlocked(ach_id):
            return
        target = float(info["target"])
        before_unlock = self.profile.is_unlocked(ach_id)
        self.profile.set_progress(ach_id, min(target, max(0.0, value)), target)
        if not before_unlock and self.profile.is_unlocked(ach_id) and self.on_unlock:
            self.on_unlock(info)

    def refresh(self, silent: bool = False) -> int:
        if self.battle_locked:
            return 0
        count = 0
        st = self.profile.data["stats"]
        for aid, (key, _) in STAT_ACHIEVEMENTS.items():
            if self.profile.is_unlocked(aid):
                continue
            if key == "total_wins":
                val = self.total_wins()
            elif key == "museum_distinct_sounds":
                val = st.get("museum_distinct_sounds", 0)
            else:
                val = self.profile.stat(key)
            info = ACHIEVEMENT_MAP[aid]
            target = float(info["target"])
            entry = self.profile.data["achievements"].setdefault(
                aid, {"unlocked": False, "progress": 0.0, "unlocked_at": ""}
            )
            entry["progress"] = max(float(entry["progress"]), min(target, float(val)))
            if entry["progress"] >= target:
                is_new = self.profile.unlock(aid)
                if is_new:
                    count += 1
                    if not silent and self.on_unlock:
                        self.on_unlock(info)
        # Общие/агрегированные достижения
        agg_checks = {
            "win_both": min(2, int(self.profile.stat("wins_anya") > 0) + int(self.profile.stat("wins_famsul") > 0)),
            "ending_1": len(self.profile.data["endings"]),
            "ending_3": len(self.profile.data["endings"]),
            "ending_6": len(self.profile.data["endings"]),
        }
        for aid, val in agg_checks.items():
            info = ACHIEVEMENT_MAP[aid]
            if not self.profile.is_unlocked(aid):
                entry = self.profile.data["achievements"].setdefault(
                    aid, {"unlocked": False, "progress": 0.0, "unlocked_at": ""}
                )
                entry["progress"] = max(float(entry["progress"]), float(val))
                if val >= info["target"]:
                    is_new = self.profile.unlock(aid)
                    if is_new:
                        count += 1
                        if not silent and self.on_unlock:
                            self.on_unlock(info)
        if count:
            self.profile.save()
        return count

    def note_museum_sound(self, sound_name: str) -> None:
        st = self.profile.data["stats"]
        known = st.setdefault("museum_sound_names", [])
        if sound_name not in known:
            known.append(sound_name)
        st["museum_distinct_sounds"] = len(known)
        st["sounds_played_in_museum"] = st.get("sounds_played_in_museum", 0) + 1
        self.refresh(silent=False)
        self.profile.save()
