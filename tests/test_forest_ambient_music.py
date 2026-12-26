# -*- coding: utf-8 -*-
"""Музыка леса: фон `clutterfunk` играет, пока нет погони, и возвращается только после разговора.

Правила (как просили):
  * на подходе к Святому Сахуру фоном идёт `assets/music/clutterfunk-verity-cryforme.mp3` (лупа);
  * Святой взлетает — его трек `Flow x Last Sahur` заменяет фон;
  * Святой сел — трек погони доигрывает до конца; когда он закончился, через
    СЕКУНДУ тишины возвращается фон леса (даже если игрок ещё не заговорил);
  * если игрок начал разговор, пока трек погони ещё играет, игра ждёт его конца
    и только через ту же секунду включает фон;
  * в лесу при входе есть плавное появление из черноты «прошёл час».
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


def _run(app, frames: int) -> None:
    for _ in range(frames):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)


def test_after_landing_flow_plays_out_then_forest_music_returns_in_a_second(make_app, monkeypatch):
    F, app, scene = _forest_scene(make_app, monkeypatch)
    scene._start_takeoff()

    # Святой сел, но трек погони ещё играет — фон НЕ включаем:
    scene.phase = "landed"
    scene.pos = pygame.Vector2(scene.saint_pos)
    scene.song_t = F.LAND_T
    _run(app, 3)
    assert scene.phase == "landed"
    assert app.music.current_track == "sahur", "трек погони должен продолжать играть"
    _run(app, 60)     # целая секунда — фон всё ещё не должен лезть поверх погони
    assert app.music.current_track == "sahur"

    # Песня погони закончилась: секунда тишины, и только потом фон леса.
    scene.song_t = F.TRACK_LEN + 0.01
    _run(app, 30)     # 0.5 с
    assert app.music.current_track != "forest", "фон включился раньше, чем через секунду"
    _run(app, 45)     # ещё 0.75 с — суммарно больше секунды
    assert app.music.current_track == "forest", "после конца погони фон леса должен вернуться"


def test_dialogue_started_during_flow_waits_for_the_track_then_forest_music(make_app, monkeypatch):
    F, app, scene = _forest_scene(make_app, monkeypatch)
    scene._start_takeoff()
    scene.phase = "landed"
    scene.song_t = F.LAND_T
    _run(app, 3)

    # Заговорили, пока трек погони ещё играет: фон ждёт конца трека, а не включается сразу.
    scene.pos = pygame.Vector2(scene.saint_pos)
    press_key(app, pygame.KSCAN_E)
    assert scene.phase == "dialogue", "разговор со Святым не начался"
    assert app.music.current_track == "sahur", "фон не должен перебивать трек погони"

    # Трек доиграл — через секунду включается фон леса, разговор при этом идёт.
    scene.song_t = F.TRACK_LEN + 0.01
    _run(app, 70)
    assert app.music.current_track == "forest", "после конца погони фон леса должен вернуться"


def test_forest_appears_from_black_not_instantly(make_app, monkeypatch):
    """Переход из дня 1 («прошёл час», экран уже чёрный) — лес проявляется плавно."""
    F, app, scene = _forest_scene(make_app, monkeypatch)
    assert scene.intro_fade_t == 0.0
    app.step(1.0 / 60.0)
    app.draw(app.canvas)
    dark = pygame.transform.average_color(app.canvas)[:3]
    assert sum(dark) / 3 < 18, f"первый кадр леса должен быть почти чёрным, а он {dark}"

    _run(app, int(F.INTRO_FADE_DUR * 60) + 5)
    bright = pygame.transform.average_color(app.canvas)[:3]
    assert sum(bright) / 3 > 24, f"лес так и не проявился из черноты: {bright}"
    assert scene.intro_fade_t >= F.INTRO_FADE_DUR


def test_if_the_player_never_talks_the_forest_music_does_not_come_back(make_app, monkeypatch):
    F, app, scene = _forest_scene(make_app, monkeypatch)
    scene._start_takeoff()
    scene.phase = "landed"
    scene.pos = pygame.Vector2(scene.saint_pos)          # рядом стоит, но E не нажимает
    scene.song_t = F.TRACK_LEN + F.LOSS_GRACE + 0.01     # песня кончилась — Святой улетает
    app.step(1.0 / 60.0)
    assert scene.phase == "gone"
    assert app.music.current_track != "forest", "Святой улетел — фон включать не нужно"
