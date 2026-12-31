# -*- coding: utf-8 -*-
from __future__ import annotations

from game.audio.music_timing import DEMONS_DURATION
from game.core.config import MODE_ANYA, MODE_FAMSUL


def _quiet_battle(app, mode=MODE_FAMSUL):
    b = app.start_battle(mode, skip_intro=True)
    b.boss_attack_cd = 9999.0
    b.comp_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    return b


def test_victory_does_not_resurrect_projectiles(app):
    b = _quiet_battle(app)
    b.boss_hp = 1.0
    b.projectiles = [
        {"kind": "mana", "from_player": True, "reflected": False,
         "x": b.boss_pos.x, "y": b.boss_pos.y - 72.0, "vx": 0.0, "vy": 0.0,
         "r": 11.0, "dmg": 18.0, "life": 3.0, "spin": 0.0, "age": 1.0},
        {"kind": "mana", "from_player": True, "reflected": False,
         "x": 1000.0, "y": 1000.0, "vx": 0.0, "vy": 0.0,
         "r": 11.0, "dmg": 18.0, "life": 3.0, "spin": 0.0, "age": 1.0},
    ]
    b._update_projectiles(1.0 / 60.0)
    # Состояние победы: "victory" (старые тесты) или "finisher" (новый эффект добивания)
    assert b.state in ("victory", "finisher"), f"unexpected state after victory: {b.state}"
    assert b.projectiles == [], f"projectiles resurrected after victory: {b.projectiles}"


def test_death_does_not_resurrect_projectiles(app):
    b = _quiet_battle(app, MODE_ANYA)
    b.player_hp = 1.0
    b.invuln_timer = 0.0
    b.shield_timer = 0.0
    b.parry_timer = 0.0
    b.projectiles = [
        {"kind": "orb", "from_player": False, "reflected": False,
         "x": b.player_pos.x, "y": b.player_pos.y - 28.0, "vx": 0.0, "vy": 0.0,
         "r": 11.0, "dmg": 999.0, "life": 3.0, "spin": 0.0, "age": 1.0},
        {"kind": "orb", "from_player": False, "reflected": False,
         "x": b.player_pos.x + 100.0, "y": b.player_pos.y, "vx": 0.0, "vy": 0.0,
         "r": 11.0, "dmg": 1.0, "life": 3.0, "spin": 0.0, "age": 1.0},
    ]
    b._update_projectiles(1.0 / 60.0)
    assert b.state == "dead"
    assert b.projectiles == [], f"projectiles resurrected after death: {b.projectiles}"


def test_death_does_not_resurrect_hazards(app):
    b = _quiet_battle(app, MODE_ANYA)
    b.player_hp = 1.0
    b.invuln_timer = 0.0
    b.shield_timer = 0.0
    b.parry_timer = 0.0
    b.hazards = [
        {"kind": "countdown_slam", "x": b.player_pos.x, "y": b.player_pos.y,
         "t": 0.48, "warn_dur": 0.48, "r": 100.0, "dmg": 999.0, "exploded": False},
        {"kind": "tomato_stain", "x": 1000.0, "y": 1000.0, "t": 0.0, "dur": 10.0, "r": 20.0},
    ]
    b._update_hazards(1.0 / 60.0)
    assert b.state == "dead"
    assert b.hazards == [], f"hazards resurrected after death: {b.hazards}"


def test_drop_is_counted_again_on_next_song_loop(app):
    b = _quiet_battle(app)
    app.music.current_track = "famsul"

    app.music.song_time = 17.4
    b._check_song_loop_reset()
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 40.0
    b._check_song_loop_reset()
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 1

    app.music.song_time = DEMONS_DURATION + 17.4
    b._check_song_loop_reset()
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = DEMONS_DURATION + 40.0
    b._check_song_loop_reset()
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 2, \
        f"drop was not counted on next loop: {app.profile.stat('drops_survived')}"


def test_drop_jump_across_loop_credits_previous_window(app):
    b = _quiet_battle(app)
    app.music.current_track = "famsul"

    app.music.song_time = 17.4
    b._update_music_drops(1.0 / 60.0)
    # Прыжок сразу во второй круг: предыдущее окно уже завершено,
    # а новое окно с тем же start ещё только начинается.
    app.music.song_time = DEMONS_DURATION + 17.4
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 1

    app.music.song_time = DEMONS_DURATION + 40.0
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 2


def test_drop_driver_wrap_starts_new_window(app):
    b = _quiet_battle(app)
    app.music.current_track = "famsul"

    app.music.song_time = 17.4
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 40.0
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 1

    # Драйвер может сбросить позицию к нулю вместо увеличения song_time.
    app.music.song_time = DEMONS_DURATION - 1.0
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 0.4
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 17.4
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 40.0
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 2


def test_manual_seek_does_not_duplicate_drop_credit(app):
    b = _quiet_battle(app)
    app.music.current_track = "famsul"

    app.music.song_time = 17.4
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 40.0
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 1

    # Обычный seek назад внутри того же круга не является новым дропом.
    app.music.song_time = 17.4
    b._update_music_drops(1.0 / 60.0)
    app.music.song_time = 40.0
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.stat("drops_survived") == 1
