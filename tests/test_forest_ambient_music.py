# -*- coding: utf-8 -*-
"""Музыка леса: фон `clutterfunk` играет, пока нет погони, и возвращается только после разговора.

Правила (как просили):
  * на подходе к Святому Сахуру фоном идёт `assets/music/clutterfunk-verity-cryforme.mp3` (лупа);
  * Святой взлетает — его трек `Flow x Last Sahur` заменяет фон;
  * Святой сел — фон САМ не возвращается: тишина, пока игрок не заговорит со Святым;
  * заговорили — фон включается снова (и играет через получение силы/затемнение).
"""
from __future__ import annotations

import pygame

from tests.helpers import press_key


class _Settings:
    def __init__(self, master: float = 0.85, music: float = 0.62) -> None:
        self.data = {"master_volume": master, "music_volume": music}

    def get(self, key, default=None):
        return self.data.get(key, default)


def test_forest_track_is_the_requested_file():
    from game.audio.music_director import MusicDirector

    d = MusicDirector(_Settings())
    path = d._track_path("forest")
    assert path.name == "clutterfunk-verity-cryforme.mp3", f"лесной трек — не тот файл: {path.name}"
    assert path.exists(), "файла лесной музыки нет в ассетах"


def test_start_forest_music_switches_the_track():
    from game.audio.music_director import MusicDirector

    d = MusicDirector(_Settings())
    d.start_forest_music()
    assert d.current_track == "forest" and d.playing
    # Повторный вызов не перезапускает трек с начала (не «дёргает» музыку):
    d.song_time = 12.5
    d.start_forest_music()
    assert d.song_time >= 12.5


def test_forest_music_is_quieter_than_the_chase_song():
    from game.audio.music_director import MusicDirector

    d = MusicDirector(_Settings(1.0, 1.0))
    assert d.effective_music_volume("forest") < d.effective_music_volume("sahur") + 1e-6
    assert d.effective_music_volume("forest") <= 1.0


def _forest_scene(make_app, monkeypatch):
    from game.game import forest_chase as F

    monkeypatch.setattr(F, "_load_forest_grass", lambda: pygame.Surface((8, 8)))
    app = make_app()
    scene = F.ForestChaseScene(app)
    app.set_scene(scene)
    return F, app, scene


def test_approach_plays_forest_then_chase_replaces_it(make_app, monkeypatch):
    _F, app, scene = _forest_scene(make_app, monkeypatch)
    assert app.music.current_track == "forest", "на подходе к Святому должна играть музыка леса"

    scene._start_takeoff()
    assert scene.phase == "takeoff"
    assert app.music.current_track == "sahur", "на взлёте включается трек погони"


def test_after_landing_silence_until_the_player_talks(make_app, monkeypatch):
    F, app, scene = _forest_scene(make_app, monkeypatch)
    scene._start_takeoff()

    # Святой сел: трек погони ещё доигрывает, но фон НЕ возвращаем.
    scene.phase = "landed"
    scene.song_t = F.LAND_T
    for _ in range(3):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)
    assert scene.phase == "landed"
    assert app.music.current_track != "forest", "после посадки Святого фон включился сам — так нельзя"

    # Подошли и заговорили (E) — только теперь фон возвращается.
    scene.pos = pygame.Vector2(scene.saint_pos)
    press_key(app, pygame.KSCAN_E)
    assert scene.phase == "dialogue", "разговор со Святым не начался"
    assert app.music.current_track == "forest", "после разговора фон леса должен вернуться"


def test_if_the_player_never_talks_the_forest_music_does_not_come_back(make_app, monkeypatch):
    F, app, scene = _forest_scene(make_app, monkeypatch)
    scene._start_takeoff()
    scene.phase = "landed"
    scene.pos = pygame.Vector2(scene.saint_pos)          # рядом стоит, но E не нажимает
    scene.song_t = F.TRACK_LEN + F.LOSS_GRACE + 0.01     # песня кончилась — Святой улетает
    app.step(1.0 / 60.0)
    assert scene.phase == "gone"
    assert app.music.current_track != "forest", "Святой улетел — фон включать не нужно"
