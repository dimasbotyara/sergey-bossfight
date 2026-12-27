# -*- coding: utf-8 -*-
"""Погоня за Святым Сахуром: длинная прогулка по лесу и громкая песня погони.

Что проверяем:
  * Святой ждёт ДАЛЕКО в глубине леса — до встречи ~30 секунд хода по тропе
    (~8 400 px дуги), а не «полторы секунды от входа»;
  * его полёт (`SAINT_SPEED × LAND_T`) заканчивается у конца тропы, то есть он
    летит дальше и садится почти на финише, а не в середине леса;
  * трек погони `Flow x Last Sahur` играет громче остальных треков при тех же
    настройках громкости (`MusicDirector.TRACK_GAIN["sahur"]`).
"""
from __future__ import annotations

import math

import pygame
import pytest

from game.game import forest_chase as F


# ---------------------------------------------------------------------------
# Маршрут
# ---------------------------------------------------------------------------
def test_trail_is_long_continuous_and_has_no_teleports():
    assert F._TOTAL > 18000, "тропа снова стала короткой — до Святого не дойти за ~30 секунд"
    pts = [pygame.Vector2(p) for p in F.TRAIL]
    assert len(pts) >= 45
    for a, b in zip(pts, pts[1:]):
        gap = (b - a).length()
        assert 80.0 < gap < 700.0, f"разрыв/склейка тропы между {tuple(a)} и {tuple(b)}: {gap:.0f} px"
    # Никаких срезок: тропа не проходит близко САМА К СЕБЕ. Сравниваем только точки,
    # далеко разнесённые по дуге (|Δs| > 800 px) — иначе соседние шаги одной и той же
    # линии у поворота «наезжают» друг на друга и мереют ширину самого поворота.
    assert _trail_self_clearance(min_arc=800.0) > 400.0, (
        f"тропа проходит слишком близко сама к себе: {_trail_self_clearance(min_arc=800.0):.0f} px — "
        "отсюда можно срезать петлю через лес"
    )


def _trail_self_clearance(min_arc: float = 800.0, step: float = 40.0) -> float:
    """Минимальная дистанция между двумя точками тропы, разнесёнными по дуге > `min_arc`."""
    samples: list[tuple[float, pygame.Vector2]] = []
    s = 0.0
    while s <= F._TOTAL:
        samples.append((s, F.trail_pos(s)))
        s += step
    skip = max(1, int(min_arc // step))
    worst = float("inf")
    for i, (_si, pi) in enumerate(samples):
        for _sj, pj in samples[i + skip:]:
            d = (pi - pj).length()
            if d < worst:
                worst = d
    return worst


def test_saint_waits_deep_in_the_forest():
    """От входа до Святого — ~30 секунд хода, а не пара шагов."""
    walk_arc = F.SAINT_START_S - F.SAINT_ENCOUNTER_DIST
    assert walk_arc > 7500.0, f"до Святого всего {walk_arc:.0f} px — это не «походить по лесу»"

    run_time = walk_arc / F.PLAYER_SPEED          # непрерывный бег по дуге
    assert 20.0 <= run_time <= 30.0, (
        f"даже бегом до Святого {run_time:.1f} с — должно быть ~25 с (≈30 с обычным ходом)"
    )
    # Петляющая тропа: в реальности игрок проходит дугу медленнее максимума,
    # поэтому «примерно 30 секунд» и получается.
    realistic = walk_arc / (F.PLAYER_SPEED * 0.82)
    assert 25.0 <= realistic <= 40.0, f"реалистичный ход до Святого: {realistic:.1f} с"


def test_saint_flies_farther_and_lands_near_the_trail_end():
    """Полёт Святого заканчивается у самого конца тропы, а не обрезается о него."""
    landing_s = F.SAINT_START_S + F.SAINT_FLIGHT
    assert landing_s <= F._TOTAL + 1e-6, "Святой упирается в конец тропы раньше посадки"
    assert F._TOTAL - landing_s < 300.0, (
        f"после посадки остаётся {F._TOTAL - landing_s:.0f} px тропы — он садится «в воздухе посреди леса»"
    )
    # И он реально улетает дальше, чем стоял: полёт длиннее 8 000 px (было ~9 460).
    assert F.SAINT_FLIGHT > 8000.0
    assert landing_s > F.SAINT_START_S + 8000.0
    # Полёт = 268 px/с за (LAND_T - TAKEOFF_T): музыка стартует на взлёте.
    assert F.SAINT_FLIGHT == pytest.approx(F.SAINT_SPEED * (F.LAND_T - F.TAKEOFF_T))


def test_player_can_reach_the_saint_by_walking_the_trail():
    """Симуляция хода по тропе: обычный игрок доходит до Святого за ~30 секунд."""
    pos = F.trail_pos(0.0).copy()
    s, t, dt = 0.0, 0.0, 1.0 / 30.0
    while s < F.SAINT_START_S - F.SAINT_ENCOUNTER_DIST and t < 120.0:
        target = F.trail_pos(min(F._TOTAL, s + 90.0))
        d = target - pos
        if d.length() > 1.0:
            pos += d.normalize() * F.PLAYER_SPEED * dt
        pos = F.clamp_to_trail(pos)
        s, _ = F.closest_s(pos)
        t += dt
    assert t < 60.0, "до Святого невозможно дойти"
    assert 18.0 <= t <= 40.0, f"до Святого {t:.1f} с хода — должно быть ~30"


def test_deep_forest_section_has_trees_and_meadow():
    """Дальний участок тропы (последние ~3 000 px, там же сидит Сахур) тоже обжит.

    Проверяем не «y < −6300», а саму тропу: раскладка леса может съезжать/масштабироваться,
    важно, что у дальнего конца вокруг есть деревья с ОБЕИХ сторон и цветы с травой.
    """
    trees = [pos for pos, _v in F._TREES]
    meadow = [it["pos"] for it in F._MEADOW]
    for off in range(0, 3001, 500):
        p = F.trail_pos(F._TOTAL - off)
        near_trees = [t for t in trees if (t - p).length() <= 420.0]
        assert len(near_trees) > 5, f"у конца тропы (s = {F._TOTAL - off:.0f}) почти нет деревьев"
        near_meadow = [m for m in meadow if (m - p).length() <= 320.0]
        assert near_meadow, f"у конца тропы (s = {F._TOTAL - off:.0f}) нет цветов и травы"


# ---------------------------------------------------------------------------
# Музыка погони
# ---------------------------------------------------------------------------
class _Settings:
    def __init__(self, master: float = 0.85, music: float = 0.62) -> None:
        self.data = {"master_volume": master, "music_volume": music}

    def get(self, key, default=None):
        return self.data.get(key, default)


def _director(master: float = 0.85, music: float = 0.62):
    from game.audio.music_director import MusicDirector
    return MusicDirector(_Settings(master, music))


@pytest.mark.parametrize("master,music", [(0.85, 0.62), (0.6, 0.4), (1.0, 0.8)])
def test_sahur_song_is_louder_than_every_other_track(master, music):
    d = _director(master, music)
    sahur = d.effective_music_volume("sahur")
    for track in ("menu", "anya", "famsul", "story_calm", "story_fight", "tutorial"):
        assert sahur > d.effective_music_volume(track) + 0.15, \
            f"песня погони не громче трека {track}"


def test_sahur_gain_is_boost_but_never_clips():
    """Усиление трека погони > 1, но итоговая громкость микшера не выходит за 1.0."""
    d = _director(1.0, 1.0)
    assert d.TRACK_GAIN["sahur"] > 1.0
    assert d.effective_music_volume("sahur") <= 1.0
    assert d.effective_music_volume("sahur") == pytest.approx(1.0)
    # Старое правило для джингла заставки не сломано:
    assert d.TRACK_GAIN["splash"] == pytest.approx(1.3)


def test_default_volume_boost_is_audible():
    """При дефолтных настройках трек погони играет заметно громче, чем раньше (0.527)."""
    d = _director()
    assert d.effective_music_volume("sahur") >= 0.8
    # И это ровно дефолтная база × усиление трека:
    assert d.effective_music_volume("sahur") == pytest.approx(min(1.0, 0.85 * 0.62 * d.TRACK_GAIN["sahur"]))


def test_math_timeline_unchanged():
    """Дропы и посадка по-прежнему привязаны к секундам песни."""
    assert F.DROP1_T == pytest.approx(7.5)
    assert F.DROP2_T == pytest.approx(22.675)
    assert F.LAND_T == pytest.approx(37.730)
    assert F.TRACK_LEN == pytest.approx(46.472)
    assert math.isclose(F.SAINT_SPEED, 268.0)
    assert math.isclose(F.PLAYER_SPEED, 330.0)


# ---------------------------------------------------------------------------
# Настоящий прогон сцены: вход -> встреча -> погоня -> посадка -> можно поговорить
# ---------------------------------------------------------------------------
def _bot_app(make_app, monkeypatch):
    """Сцена леса без запекания травы (графика в тесте не нужна — только логика)."""
    from game.game import forest_chase as FC
    monkeypatch.setattr(FC, "_load_forest_grass", lambda: pygame.Surface((8, 8)))
    app = make_app()
    scene = FC.ForestChaseScene(app)
    app.set_scene(scene)
    return app, scene


def test_end_to_end_walk_chase_landing(make_app, monkeypatch):
    """Бот идёт по тропе как игрок (8 направлений WASD) и доходит до конца сценки.

    Проверяем главное требование: до Святого надо реально топать ~30 секунд,
    а к моменту посадки Сергей оказывается рядом с ним (можно сразу поговорить,
    без бега назад).
    """
    app, scene = _bot_app(make_app, monkeypatch)
    ctrl = {"dirs": set()}
    original = app.input.action_down

    def patched(self, bindings, action):
        if action in ("left", "right", "up", "down"):
            return action in ctrl["dirs"]
        return original(bindings, action)

    app.input.action_down = patched.__get__(app.input, type(app.input))

    dt = 1.0 / 60.0
    t = 0.0
    t_encounter = None
    while t < 95.0 and scene.phase != "landed":
        s_now, _ = F.closest_s(scene.pos)
        target = F.trail_pos(min(F._TOTAL, s_now + 110.0))
        d = target - scene.pos
        dirs: set[str] = set()
        if d.x > 6:
            dirs.add("right")
        elif d.x < -6:
            dirs.add("left")
        if d.y > 6:
            dirs.add("down")
        elif d.y < -6:
            dirs.add("up")
        ctrl["dirs"] = dirs
        app.step(dt)
        t += dt
        if t_encounter is None and scene.phase != "approach":
            t_encounter = t

    assert t_encounter is not None, "Святой так и не встретился"
    assert 24.0 <= t_encounter <= 36.0, f"до Святого {t_encounter:.1f} с хода (ждали ~30)"
    assert scene.phase == "landed", f"погоня не дошла до посадки: {scene.phase}"
    dist = scene.pos.distance_to(scene.saint_pos)
    assert dist < F.SAINT_TALK_DIST, f"после посадки Сергей в {dist:.0f} px от Святого — надо бежать назад"
    # Святой сел у самого конца тропы (он реально улетел в глубь леса):
    assert F._TOTAL - scene.saint_s < 300.0


def test_sergey_transforms_strong_in_last_two_seconds_of_power(make_app, monkeypatch):
    """Финал леса: Святой Сахур усиливает Сергея — в последние 2 секунды фазы
    power слабый спрайт трансформируется в сильную (боевую) форму и остаётся
    ею в fadeout. В остальных фазах Сергей слабый."""
    app, scene = _bot_app(make_app, monkeypatch)
    assert scene._sergey_strong_now() is False  # подход — слабый
    scene.phase = "power"
    scene.power_t = 1.0
    assert scene._sergey_strong_now() is False  # усиление только началось
    scene.power_t = F.POWER_DUR - F.POWER_TRANSFORM_TAIL  # ровно за 2 секунды до конца
    assert scene._sergey_strong_now() is True
    scene.power_t = F.POWER_DUR - 0.1
    assert scene._sergey_strong_now() is True
    scene.phase = "chase"  # вне power трансформации нет, даже на тех же часах
    assert scene._sergey_strong_now() is False
    scene.phase = "fadeout"  # трансформация завершена — сильный до конца Дня 1
    assert scene._sergey_strong_now() is True
    # Отрисовка сцены в сильной форме не падает:
    scene.phase = "power"
    scene.power_t = F.POWER_DUR - 0.5
    scene.draw(pygame.Surface((1280, 720)))
