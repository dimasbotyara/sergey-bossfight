# -*- coding: utf-8 -*-
"""Профиль должен переживать повреждённые/вручную испорченные JSON-поля.

Регрессия: известные ключи с неверным типом (`stats` строкой, `achievements` списком,
`endings` строкой) раньше копировались поверх свежих данных профиля, после чего первое
обращение к статистике/ачивкам/концовкам роняло игру AttributeError'ом.
"""
from __future__ import annotations

import json

from game.core.save_manager import ProfileData


def _load(tmp_path, payload):
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return ProfileData(path=path, autosave=False)


def test_wrong_typed_containers_fall_back_to_defaults(tmp_path):
    profile = _load(tmp_path, {
        "stats": "oops",
        "achievements": [],
        "endings": "oops",
        "story": [],
        "discovered_attacks": "oops",
    })

    assert profile.stat("wins_anya") == 0.0
    assert profile.is_unlocked("missing") is False
    assert profile.mark_ending("ending_1") == 1
    assert profile.discover_attack("laser_sweep") is True
    assert profile.data["stats"] == ProfileData(path=tmp_path / "fresh.json", autosave=False).data["stats"]


def test_one_bad_achievement_does_not_erase_the_rest_of_profile(tmp_path):
    profile = _load(tmp_path, {
        "stats": {"wins_anya": 5, "damage_dealt": 123.5},
        "achievements": {
            "good": {"unlocked": True, "progress": 2, "unlocked_at": "01.01.2026 00:00"},
            "bad_progress": {"unlocked": False, "progress": "not-a-number", "unlocked_at": ""},
            "bad_infinity": {"unlocked": False, "progress": float("inf"), "unlocked_at": ""},
        },
    })

    assert profile.stat("wins_anya") == 5.0
    assert profile.stat("damage_dealt") == 123.5
    assert profile.is_unlocked("good") is True
    assert profile.progress_of("bad_progress") == 0.0
    assert profile.progress_of("bad_infinity") == 0.0


def test_bad_ending_and_tiktok_numbers_do_not_reset_profile(tmp_path):
    profile = _load(tmp_path, {
        "stats": {"wins_famsul": 3},
        "endings": {"ok": 2, "bad": float("inf")},
        "tiktok_videos_seen": {"video": float("inf"), "good": 4},
        "tiktok_last_seen": {"video": "bad", "good": 7},
        "tiktok_show_number": float("inf"),
    })

    assert profile.stat("wins_famsul") == 3.0
    assert profile.data["endings"] == {"ok": 2, "bad": 0}
    assert profile.data["tiktok_videos_seen"] == {"good": 4, "video": 0}
    assert profile.data["tiktok_last_seen"] == {"good": 7}
    assert profile.data["tiktok_show_number"] == 0
