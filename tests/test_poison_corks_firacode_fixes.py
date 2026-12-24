# -*- coding: utf-8 -*-
"""Регресс-тесты: яд оставляет 1 HP, джиттер часов не спамит пробки, статический Fira Code без _EDGE_LUT."""
from __future__ import annotations

import pygame

from game.core.config import FONT_OPTIONS, MODE_FAMSUL, asset
from game.game.battle import POISON_TICK_SEC, POISON_TOTAL_DMG


def _pickup_now(battle, kind: str) -> None:
    battle.pickups.append({"kind": kind, "x": battle.player_pos.x, "y": battle.player_pos.y, "t": 0.0})
    battle._update_pickups(0.0)


def _corks(battle) -> list[dict]:
    return [pr for pr in battle.projectiles if pr.get("kind") == "cork"]


def test_poison_potion_never_kills_and_clamps_at_one_hp(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.player_hp = 10.0
    _pickup_now(b, "poison")
    assert b._poison_dmg_left == POISON_TOTAL_DMG

    # 1-й тик: 10 -> 5 HP; 2-й тик: 5 -> 1 HP (не 0!); остальные тики держат на 1 HP.
    for _ in range(10):
        b._update_potion_effects(POISON_TICK_SEC)
    assert b.state == "fight"
    assert b.player_hp == 1.0
    assert b._poison_dmg_left == 0.0

    # Повторное отравление прямо при 1 HP тоже не убивает и не накручивает damage_taken.
    taken_before = b.damage_taken
    _pickup_now(b, "poison")
    for _ in range(10):
        b._update_potion_effects(POISON_TICK_SEC)
    assert b.state == "fight"
    assert b.player_hp == 1.0
    assert b.damage_taken == taken_before


def test_song_script_jitter_does_not_spam_cork_salutes(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 9999.0
    b._song_script_prev = 16.0
    b._song_script_fired.clear()
    b._song_script_loop_seen = 0

    # Имитируем многократные микро-откаты аудио-часов прямо на дропе 17.30 (триггер 16.30):
    timeline = [
        16.31, 16.29, 16.32, 16.28, 16.35,
        17.30, 17.28, 17.31, 18.50, 18.47,
        18.51, 18.48, 18.52, 20.00, 19.96,
    ]
    for ts in timeline:
        app.music.song_time = ts
        b._update_song_script(0.016)
    assert len(_corks(b)) == 3, f"ожидали ровно 3 пробки на дропе, получили {len(_corks(b))}"


def test_music_director_audio_clock_ignores_small_backward_jitter(app, monkeypatch):
    md = app.music
    md.current_track = "famsul"
    md.playing = True
    md.paused = False
    md.use_audio_clock = True
    md._audio_start_offset = 0.0
    md.song_time = 16.5

    monkeypatch.setattr(pygame.mixer, "get_init", lambda: (44100, -16, 2))
    # Небольшой откат назад (-30 мс) игнорируется:
    monkeypatch.setattr(pygame.mixer.music, "get_pos", lambda: 16470)
    md.update(0.016)
    assert md.song_time == 16.5

    # Движение вперёд принимается:
    monkeypatch.setattr(pygame.mixer.music, "get_pos", lambda: 16520)
    md.update(0.016)
    assert abs(md.song_time - 16.52) < 1e-6

    # Настоящий сброс трека в начало (> 2 с назад) принимается:
    monkeypatch.setattr(pygame.mixer.music, "get_pos", lambda: 100)
    md.update(0.016)
    assert abs(md.song_time - 0.1) < 1e-6


def test_fira_code_uses_static_medium_bold_without_edge_lut(app):
    for name in ("FiraCode-Regular.ttf", "FiraCode-Medium.ttf", "FiraCode-Bold.ttf"):
        assert asset("fonts", "fira-code", name).exists(), f"missing {name}"
    assert FONT_OPTIONS["fira_code"]["path"][-1] == "FiraCode-Medium.ttf"

    f_reg = app.fonts.get("fira_code", 18)
    assert f_reg._sharpen_edges is False
    assert all(m is not None for m in f_reg.metrics("Сергей Ёж ЩЪЫ Fira Code -> == !="))

    prev = app.settings.get("font_id")
    try:
        app.settings.data["font_id"] = "fira_code"
        f_normal = app.fonts.current(18, bold=False)
        f_bold = app.fonts.current(18, bold=True)
        assert f_normal is not f_bold
        assert f_bold._sharpen_edges is False
    finally:
        app.settings.data["font_id"] = prev
