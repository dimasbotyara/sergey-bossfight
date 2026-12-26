# -*- coding: utf-8 -*-
"""Регрессии загрузки, изоляции сюжетного боя и синхронизации музыки."""
from __future__ import annotations

import pygame

from game.core.config import MODE_FAMSUL


class _Day1Stub:
    def __init__(self) -> None:
        self.results: list[str] = []

    def enter(self) -> None:
        pass

    def leave(self) -> None:
        pass

    def on_story_fight_return(self, result: str) -> None:
        self.results.append(result)


def test_startup_progress_presents_canvas(app, monkeypatch):
    app.headless = False
    presented = []
    monkeypatch.setattr(app, "present", lambda: presented.append(app.canvas.copy()))

    app._draw_startup_progress(0.5, "Проверка загрузки")

    assert len(presented) == 1, "прогресс загрузки должен выводиться через App.present()"


def test_story_fight_isolates_all_profile_writes_and_restores_real_services(app):
    real_profile = app.profile
    real_achievements = app.achievements
    real_profile.add_stat("damage_dealt", 7, save=True)
    before = real_profile.snapshot()
    saved_before = real_profile.path.read_bytes()
    day = _Day1Stub()

    battle = app.start_story_fight(day)
    assert app.profile is not real_profile
    assert app.achievements is not real_achievements
    assert app.profile.data is not real_profile.data

    # Все пути записи, которые использует BattleScene: обычная статистика,
    # прямой доступ к data, рекорды, ачивки, ТикТок и концовки.
    battle.damage_boss(20, quiet=True)
    battle.discover("melee_smack")
    app.profile.data["stats"]["lemon_seconds"] = 123
    app.profile.record_best_progress(MODE_FAMSUL, "normal", 50)
    app.profile.unlock("hard_win")
    app.profile.set_progress("codex_10", 10, 10)
    app.profile.record_tiktok_video("5")
    app.profile.mark_ending("story_only_ending")
    app.profile.save()
    app.achievements.grant("hard_win")
    app.achievements.refresh(silent=False)

    assert real_profile.snapshot() == before
    assert real_profile.path.read_bytes() == saved_before

    # Смерть и победа — тоже не должны записывать счётчики/рекорды.
    battle._enter_death()
    assert real_profile.snapshot() == before

    # Перезапуск сюжета берёт исходный профиль, а не накопленную копию.
    battle = app.start_story_fight(day)
    battle.boss_hp = 1
    battle.damage_boss(1, quiet=True)
    assert battle.state == "victory"
    assert real_profile.snapshot() == before
    assert real_profile.path.read_bytes() == saved_before

    app._story_fight_exit(day, "abort")
    assert app.profile is real_profile
    assert app.achievements is real_achievements
    assert real_profile.snapshot() == before
    assert day.results == ["abort"]


def test_fractional_music_offset_reaches_mixer_and_audio_clock(app, monkeypatch):
    calls = {}

    def fake_play(loops=0, start=0.0):
        calls["loops"] = loops
        calls["start"] = start

    monkeypatch.setattr(pygame.mixer.music, "play", fake_play)

    assert app.music._do_load_and_play("famsul", start_offset=0.5)
    assert calls["start"] == 0.5
    assert app.music.song_time == 0.5
    assert app.music._audio_start_offset == 0.5


def test_closing_video_preserves_an_already_paused_music(app):
    app.music.pause()
    assert app.music.paused

    overlay = app.open_video("homelander")
    overlay.close("test_done")

    assert app.music.paused, "закрытие видео не должно снимать чужую паузу музыки"
