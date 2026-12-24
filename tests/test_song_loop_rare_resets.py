# -*- coding: utf-8 -*-
"""Сброс лимитов редких атак (Дозер, вирус-вымогатель), когда песня идёт на новый круг."""
from __future__ import annotations

from game.audio.music_timing import DEMONS_DURATION, FIREFLIES_DURATION
from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.game.battle import DOZER_MAX_PER_BATTLE, VIRUS_MAX_PER_BATTLE


def test_famsul_song_loop_resets_dozer_and_virus_limits(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.battle_time = 90.0
    b.boss_stun = 0.0
    b._dozer_count = DOZER_MAX_PER_BATTLE
    b._virus_count = VIRUS_MAX_PER_BATTLE
    app.music.current_track = "famsul"

    # Первый круг: обе редкие атаки исчерпали лимит.
    app.music.song_time = 240.0
    b._check_song_loop_reset()
    assert not b._dozer_can_occur()
    assert not b._virus_can_occur()

    # Остаёмся в первом круге — лимиты не сбрасываются.
    app.music.song_time = DEMONS_DURATION - 0.1
    b._check_song_loop_reset()
    assert b._dozer_count == DOZER_MAX_PER_BATTLE
    assert b._virus_count == VIRUS_MAX_PER_BATTLE

    # Переходим на второй круг песни — оба лимита сбрасываются!
    app.music.song_time = DEMONS_DURATION + 0.5
    b._check_song_loop_reset()
    assert b._dozer_count == 0
    assert b._virus_count == 0
    assert b._dozer_can_occur()
    assert b._virus_can_occur()

    # Снова исчерпали во втором круге — третий круг сбрасывает ещё раз.
    b._dozer_count = DOZER_MAX_PER_BATTLE
    b._virus_count = VIRUS_MAX_PER_BATTLE
    app.music.song_time = DEMONS_DURATION * 2.0 + 0.2
    b._check_song_loop_reset()
    assert b._dozer_count == 0
    assert b._virus_count == 0


def test_anya_song_loop_resets_dozer_and_virus_limits(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.battle_time = 90.0
    b.boss_stun = 0.0
    b._dozer_count = DOZER_MAX_PER_BATTLE
    b._virus_count = VIRUS_MAX_PER_BATTLE
    app.music.current_track = "anya"

    app.music.song_time = FIREFLIES_DURATION - 0.2
    b._check_song_loop_reset()
    assert not b._dozer_can_occur()
    assert not b._virus_can_occur()

    app.music.song_time = FIREFLIES_DURATION + 0.3
    b._check_song_loop_reset()
    assert b._dozer_count == 0
    assert b._virus_count == 0
    assert b._dozer_can_occur()
    assert b._virus_can_occur()


def test_driver_clock_wrap_to_zero_resets_but_manual_seek_does_not(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.battle_time = 90.0
    b._dozer_count = DOZER_MAX_PER_BATTLE
    b._virus_count = VIRUS_MAX_PER_BATTLE
    app.music.current_track = "famsul"

    # Ручной seek назад (в середину песни) не должен сбрасывать лимиты:
    app.music.song_time = 240.0
    b._check_song_loop_reset()
    app.music.song_time = 120.0
    b._check_song_loop_reset()
    assert b._dozer_count == DOZER_MAX_PER_BATTLE
    assert b._virus_count == VIRUS_MAX_PER_BATTLE

    # Сброс часов драйвера с конца трека в 0 — это новый круг, лимиты сбрасываются:
    app.music.song_time = DEMONS_DURATION - 1.0
    b._check_song_loop_reset()
    app.music.song_time = 0.4
    b._check_song_loop_reset()
    assert b._dozer_count == 0
    assert b._virus_count == 0
