# -*- coding: utf-8 -*-
"""Профиль игрока: ачивки, статистика, концовки, рекорды и открытая энциклопедия."""
from __future__ import annotations

import copy
import datetime
import json
import math
from pathlib import Path

from .coin_rewards import sanitize_coin_state
from .navalniy_barks import STATE_KEY as NAVALNIY_BARKS_KEY, sanitize_navalniy_barks
from .config import get_data_dir
from game.data.loadout import sanitize_loadout_state
from game.data.anime_museum import PROFILE_KEY as ANIME_MUSEUM_KEY, sanitize_state as sanitize_anime_museum
from game.data.codex_data import CODEX_ID_MIGRATIONS

PROFILE_FILENAME = "profile.json"

# Ключи с собственной санитизацией ниже. Если в JSON у них неверный тип, нельзя
# просто скопировать значение поверх свежих данных профиля: иначе `stats`/`achievements`/
# `endings` превращаются в строку/список и игра падает при первом же обращении.
_STRUCTURED_PROFILE_KEYS = frozenset({
    "stats",
    "achievements",
    "endings",
    "discovered_attacks",
    "story",
    "viewed_emotes",
    "viewed_evidence",
    "tiktok_videos_seen",
    "tiktok_last_seen",
    "tiktok_show_number",
    "tiktok_shop_bought",
    "coins",
    "loadout",
    NAVALNIY_BARKS_KEY,
    ANIME_MUSEUM_KEY,
})


def _safe_float(value, default: float = 0.0) -> float:
    """Число из профиля без NaN/Inf и без падения всей загрузки из-за одного поля."""
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    return number if math.isfinite(number) else float(default)


def _safe_int(value, default: int = 0) -> int:
    """Целое из профиля; обрезает дробную часть и защищается от Inf/NaN."""
    return int(_safe_float(value, float(default)))


def _default_profile() -> dict:
    return {
        "version": 1,
        # Прогресс сюжетной ветки «Дача димаса ботяры»: день, задания и пройденные дни.
        "story": {"day": 1, "done": [], "completed": []},
        # Красные монеты: баланс кошелька, оплаченный прогресс за бой (режим|сложность),
        # серия анти-фарма, собранные наземные монеты Дня 3 и последняя награда боя.
        "coins": sanitize_coin_state(None),
        # Снаряжение: купленные способности/улучшения, слоты гардероба и
        # сохранённые 3 предмета витрины магазина Навального.
        "loadout": sanitize_loadout_state(None),
        # Реплики-облачка Навального: стрики, итог последнего боя и очередь фраз.
        NAVALNIY_BARKS_KEY: sanitize_navalniy_barks(None),
        # «Суперсекретный музей аниме девочек»: открытые карты-картинки из assets/гунбейт.
        ANIME_MUSEUM_KEY: sanitize_anime_museum(None),
        "achievements": {},          # id -> {unlocked: bool, progress: float, unlocked_at: str}
        "stats": {
            "battles_started": 0,
            "wins_anya": 0,
            "wins_famsul": 0,
            "deaths": 0,
            "damage_dealt": 0,
            "damage_taken": 0,
            "shots_fired": 0,
            "melee_swings": 0,
            "potions_collected": 0,
            "crates_broken": 0,
            "femboy_ults": 0,
            "drops_survived": 0,
            "intercepts_by_sergey": 0,
            "sergey_melee_misses": 0,
            "reflect_kills": 0,
            "burgers_dodged": 0,
            "drinks_won": 0,
            "drinks_lost": 0,
            "hellspirytus_drunk": 0,
            "famsul_drunk_out": 0,
            "companion_hides": 0,
            "tiktoks_watched": 0,
            "menu_sergey_pokes": 0,
            "cursors_viewed": 0,
            "sounds_played_in_museum": 0,
            "parries_on_misses": 0,
            "perfect_roulette_streak": 0,
            "best_roulette_streak": 0,
            "max_intoxication_reached": 0,
            "battle_seconds": 0,
            "museum_distinct_sounds": 0,
            "museum_sound_names": [],
            "lemon_seconds": 0,
            "emotion_skull_clicks": 0,
            # Суммарные секунды прослушивания Mommy ASMR (ачивка «Гунслоп», все сессии):
            "mommy_asmr_seconds": 0,
        },
        "endings": {},               # id -> количество раз
        "best_time_anya": 0.0,       # лучшее (минимальное) время победы
        "best_time_famsul": 0.0,
        "best_damage_taken_anya": 999999,
        "best_damage_taken_famsul": 999999,
        "discovered_attacks": [],    # id атак, которые игрок видел в деле
        "viewed_emotes": [],
        "viewed_evidence": [],          # какие скрины «Вещдоков» игрок открыл полностью
        # Коллекция ТикТоков и история показов. `last_seen` хранит номер показа,
        # поэтому вес ролика растёт с каждым пропущенным вторжением.
        "tiktok_videos_seen": {},      # id -> сколько раз видео показали
        "tiktok_last_seen": {},        # id -> номер последнего показа
        "tiktok_show_number": 0,       # общий счётчик ТикТок-вторжений в бою
        # ТикТоки, купленные у Навального (500 монет за ролик): каждый ролик — один раз.
        "tiktok_shop_bought": [],
        "splash_seen": [],              # заставки, уже показанные в текущем круге
        "splash_last": "",              # последняя показанная (не повторяем подряд)
        # Одноразовый диалог Навального про шахматы («О, шахматы?..») показан
        # хотя бы раз: True — дальше он автоматически пропускается.
        "chess_intro_seen": False,
        # Последняя выбранная сложность шахмат (кнопки на доске; см.
        # CHESS_DIFFICULTIES в config.py). Неизвестное значение при использовании
        # нормализуется в CHESS_DEFAULT_DIFFICULTY.
        "chess_difficulty": "normal",
        "first_launch_completed": False,
    }


class ProfileData:
    """Загрузка и сохранение долговременного прогресса с защитой от повреждений."""

    def __init__(self, path: Path | None = None, autosave: bool = True) -> None:
        self.path = path or (get_data_dir() / PROFILE_FILENAME)
        self.autosave = autosave
        self.data = _default_profile()
        self.listeners = []  # коллбеки об изменениях прогресса достижений
        self.load()

    def load(self) -> None:
        fresh = _default_profile()
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for k, v in raw.items():
                        if k == "stats" and isinstance(v, dict):
                            for sk, sv in v.items():
                                if isinstance(sv, int) and not isinstance(sv, bool):
                                    fresh["stats"][sk] = sv
                                elif isinstance(sv, float):
                                    fresh["stats"][sk] = _safe_float(sv)
                                elif sk == "museum_sound_names" and isinstance(sv, list):
                                    fresh["stats"][sk] = list(dict.fromkeys(str(x) for x in sv))
                        elif k == "achievements" and isinstance(v, dict):
                            for ak, av in v.items():
                                if isinstance(av, dict):
                                    fresh["achievements"][str(ak)] = {
                                        "unlocked": bool(av.get("unlocked", False)),
                                        "progress": _safe_float(av.get("progress", 0.0)),
                                        "unlocked_at": str(av.get("unlocked_at", "")),
                                    }
                        elif k == "endings" and isinstance(v, dict):
                            for ek, ev in v.items():
                                fresh["endings"][str(ek)] = (
                                    max(0, _safe_int(ev)) if isinstance(ev, (int, float)) else 0
                                )
                        elif k == "discovered_attacks" and isinstance(v, list):
                            migrated = (CODEX_ID_MIGRATIONS.get(str(x), str(x)) for x in v)
                            fresh["discovered_attacks"] = list(dict.fromkeys(migrated))
                        elif k == "story" and isinstance(v, dict):
                            done_raw = v.get("done", [])
                            completed_raw = v.get("completed", [])
                            fresh["story"] = {
                                "day": max(1, _safe_int(v.get("day", 1), 1)),
                                "done": [str(x) for x in done_raw if x] if isinstance(done_raw, list) else [],
                                "completed": [
                                    _safe_int(x)
                                    for x in completed_raw
                                    if isinstance(x, (int, float)) and not isinstance(x, bool)
                                ] if isinstance(completed_raw, list) else [],
                            }
                        elif k == "viewed_emotes" and isinstance(v, list):
                            fresh["viewed_emotes"] = list(dict.fromkeys(str(x) for x in v))
                        elif k == "viewed_evidence" and isinstance(v, list):
                            fresh["viewed_evidence"] = list(dict.fromkeys(str(x) for x in v))
                        elif k in ("tiktok_videos_seen", "tiktok_last_seen") and isinstance(v, dict):
                            fresh[k] = {
                                str(vid): max(0, _safe_int(number))
                                for vid, number in v.items()
                                if isinstance(number, (int, float)) and not isinstance(number, bool)
                            }
                        elif k == "tiktok_shop_bought" and isinstance(v, list):
                            fresh[k] = list(dict.fromkeys(str(x) for x in v if x))
                        elif k == "tiktok_show_number" and isinstance(v, (int, float)) and not isinstance(v, bool):
                            fresh[k] = max(0, _safe_int(v))
                        elif k == "coins":
                            fresh["coins"] = sanitize_coin_state(v)
                        elif k == "loadout":
                            fresh["loadout"] = sanitize_loadout_state(v)
                        elif k == NAVALNIY_BARKS_KEY:
                            fresh[NAVALNIY_BARKS_KEY] = sanitize_navalniy_barks(v)
                        elif k == ANIME_MUSEUM_KEY:
                            fresh[ANIME_MUSEUM_KEY] = sanitize_anime_museum(v)
                        elif k == "chess_intro_seen":
                            # Флаг одноразового диалога про шахматы — строго bool.
                            fresh["chess_intro_seen"] = bool(v)
                        elif k in fresh and k != "version" and k not in _STRUCTURED_PROFILE_KEYS:
                            fresh[k] = v
        except (OSError, ValueError, TypeError, OverflowError) as exc:
            print(f"[профиль] профиль повреждён или недоступен ({exc}), начинаем новый")
        self.data = fresh

    def save(self) -> bool:
        if not self.autosave:
            return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
            return True
        except OSError as exc:
            print(f"[профиль] ошибка сохранения: {exc}")
            return False

    # --- Статистика ---
    def stat(self, key: str) -> float:
        return float(self.data["stats"].get(key, 0))

    def add_stat(self, key: str, amount: float = 1.0, save: bool = False) -> float:
        st = self.data["stats"]
        st[key] = st.get(key, 0) + amount
        self.data["stats"][key] = st[key]
        if save and self.autosave:
            self.save()
        for cb in list(self.listeners):
            cb(key, st[key])
        return st[key]

    def max_stat(self, key: str, value: float, save: bool = False) -> None:
        cur = float(self.data["stats"].get(key, 0))
        if value > cur:
            self.data["stats"][key] = value
            for cb in list(self.listeners):
                cb(key, value)
        if save and self.autosave:
            self.save()

    # --- Рекорды прогресса в попытках (отдельные для КАЖДОЙ сложности) ---
    @staticmethod
    def best_progress_key(mode: str, difficulty: str) -> str:
        """Ключ рекорда «снос HP босса, %» — свой у каждой пары режим + сложность.

        Раньше ключ был только по режиму (`best_boss_dmg_pct_anya`), поэтому
        «Лучший прогресс» на экране смерти показывал рекорд за всё время игры:
        лёгкая попытка на «Прогулке» перебивала рекорд на «Кошмаре».
        """
        return f"best_boss_dmg_pct_{mode}_{difficulty}"

    def best_progress(self, mode: str, difficulty: str) -> float:
        """Лучший снос HP босса (в %) на этой сложности в этом режиме; 0.0 — рекорда нет."""
        try:
            value = self.data.get("stats", {}).get(self.best_progress_key(mode, difficulty), 0.0)
            return max(0.0, min(100.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    def record_best_progress(self, mode: str, difficulty: str, pct: float) -> bool:
        """Записать рекорд сноса HP для пары режим + сложность. True — если это новый рекорд."""
        try:
            pct = max(0.0, min(100.0, float(pct)))
        except (TypeError, ValueError):
            return False
        if pct <= 0.0 or pct <= self.best_progress(mode, difficulty) + 0.05:
            return False
        self.data.setdefault("stats", {})[self.best_progress_key(mode, difficulty)] = round(pct, 1)
        self.save()
        return True

    # --- Достижения ---
    def is_unlocked(self, ach_id: str) -> bool:
        entry = self.data["achievements"].get(ach_id)
        return bool(entry and entry.get("unlocked"))

    def unlock(self, ach_id: str) -> bool:
        entry = self.data["achievements"].setdefault(ach_id, {"unlocked": False, "progress": 0.0, "unlocked_at": ""})
        if entry.get("unlocked"):
            return False
        entry["unlocked"] = True
        entry["progress"] = max(1.0, float(entry.get("progress", 1.0)))
        entry["unlocked_at"] = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        self.save()
        return True

    def progress_of(self, ach_id: str) -> float:
        return float(self.data["achievements"].get(ach_id, {}).get("progress", 0.0))

    def set_progress(self, ach_id: str, progress: float, target: float, save: bool = True) -> bool:
        entry = self.data["achievements"].setdefault(ach_id, {"unlocked": False, "progress": 0.0, "unlocked_at": ""})
        old = entry["progress"]
        entry["progress"] = max(old, float(progress))
        changed = entry["progress"] != old
        if entry["progress"] >= target and not entry["unlocked"]:
            unlocked = self.unlock(ach_id)
            return unlocked or changed
        if changed and save:
            self.save()
        return changed

    # --- ТикТоки, атаки, концовки, рекорды ---
    def record_tiktok_video(self, video_id: str) -> bool:
        """Записывает показ боевого ролика. Возвращает True только для нового экспоната."""
        vid = str(video_id)
        counts = self.data.setdefault("tiktok_videos_seen", {})
        last_seen = self.data.setdefault("tiktok_last_seen", {})
        if not isinstance(counts, dict):
            counts = {}
            self.data["tiktok_videos_seen"] = counts
        if not isinstance(last_seen, dict):
            last_seen = {}
            self.data["tiktok_last_seen"] = last_seen
        is_new = vid not in counts
        try:
            show_number = int(self.data.get("tiktok_show_number", 0)) + 1
        except (TypeError, ValueError):
            show_number = 1
        try:
            counts[vid] = int(counts.get(vid, 0)) + 1
        except (TypeError, ValueError):
            counts[vid] = 1
        last_seen[vid] = show_number
        self.data["tiktok_show_number"] = show_number
        self.save()
        return is_new

    def tiktok_show_count(self) -> int:
        try:
            return max(0, int(self.data.get("tiktok_show_number", 0)))
        except (TypeError, ValueError):
            return 0

    def discover_attack(self, attack_id: str) -> bool:
        lst = self.data["discovered_attacks"]
        if attack_id in lst:
            return False
        lst.append(attack_id)
        self.save()
        return True

    def mark_ending(self, ending_id: str) -> int:
        d = self.data["endings"]
        d[ending_id] = int(d.get(ending_id, 0)) + 1
        self.save()
        return d[ending_id]

    def record_win(self, mode: str, elapsed: float, damage_taken: float) -> None:
        key_w = "wins_anya" if mode == "anya" else "wins_famsul"
        self.data["stats"][key_w] = self.data["stats"].get(key_w, 0) + 1
        bt_key = f"best_time_{mode}"
        dt_key = f"best_damage_taken_{mode}"
        bt = float(self.data.get(bt_key, 0.0))
        if bt <= 0 or elapsed < bt:
            self.data[bt_key] = float(elapsed)
        self.data[dt_key] = min(float(self.data.get(dt_key, 999999)), float(damage_taken))
        self.save()

    def unlocked_achievements_count(self) -> int:
        # Архивные ID остаются в профиле, но не учитываются в текущем каталоге.
        from game.data.achievements import ACHIEVEMENT_MAP
        return sum(1 for key, value in self.data["achievements"].items()
                   if key in ACHIEVEMENT_MAP and value.get("unlocked"))

    def snapshot(self) -> dict:
        return copy.deepcopy(self.data)
