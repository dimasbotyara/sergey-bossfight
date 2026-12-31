# -*- coding: utf-8 -*-
"""«УЛЬТРАСУПЕР ЭПИЧНОЕ добивание Сергея» после победы: музыка, таймлайн, эффекты, осколки, меню."""
from __future__ import annotations

import pygame
import pytest

from game.audio.music_timing import FINISHER_DROP_TIMING, FINISHER_LEAD
from game.core.config import MODE_FAMSUL
from game.fx.finisher import (
    FINISHER_ZOOM,
    SHARD_COUNT,
    FinisherState,
    MENU_DELAY_AFTER_DROP,
    PRE_DROP_APPEAR_DELAY,
    PRE_DROP_DELAY,
    PRE_DROP_WHITEN_DELAY,
    INVERT_DURATION,
    SHATTER_DELAY,
)
from tests.helpers import capture_rendered_texts, click_button, step


def _win(app, song_key="dark_aura_funk"):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 9999.0
    b.finisher_song_choice = song_key
    b.damage_boss(b.boss_hp + 100.0)
    assert b.state == "victory"
    assert b.finisher is not None
    return b


def _set_finisher_time(app, b, t: float):
    """Принудительно ставит таймлайн добивания на секунду t и применяет состояние."""
    f = b.finisher
    f.elapsed = float(t)
    f.update(0.0)
    app.canvas.fill((0, 0, 0))
    app.draw(app.canvas)


def _dark_pixel_count(surf, rect, threshold=64):
    r = pygame.Rect(rect).clip(surf.get_rect())
    n = 0
    for x in range(r.left, r.right):
        for y in range(r.top, r.bottom):
            c = surf.get_at((x, y))
            if c[0] < threshold and c[1] < threshold and c[2] < threshold:
                n += 1
    return n


def _light_pixel_count(surf, rect, threshold=200):
    r = pygame.Rect(rect).clip(surf.get_rect())
    n = 0
    for x in range(r.left, r.right):
        for y in range(r.top, r.bottom):
            c = surf.get_at((x, y))
            if c[0] > threshold and c[1] > threshold and c[2] > threshold:
                n += 1
    return n


@pytest.mark.parametrize(
    "song_key,drop_time",
    [("dark_aura_funk", 9.975), ("montagem_piranha", 8.90)],
)
def test_finisher_music_starts_5s_before_drop(app, song_key, drop_time):
    assert FINISHER_DROP_TIMING[song_key] == pytest.approx(drop_time)
    b = _win(app, song_key=song_key)
    f = b.finisher
    assert f.song_key == song_key
    assert f.song_drop_time == pytest.approx(drop_time)
    assert f.start_offset == pytest.approx(drop_time - FINISHER_LEAD)
    assert f.drop_time == pytest.approx(5.0)
    expected_track = "finisher_dark_aura" if song_key == "dark_aura_funk" else "finisher_montagem"
    assert app.music.current_track == expected_track
    assert app.music.finisher_song_key == song_key
    assert app.music.finisher_drop_time_song == pytest.approx(drop_time)
    assert app.music.finisher_start_offset == pytest.approx(drop_time - FINISHER_LEAD)
    assert app.music._audio_start_offset == pytest.approx(drop_time - FINISHER_LEAD)
    assert app.music.song_time == pytest.approx(drop_time - FINISHER_LEAD)
    # Файл трека реально существует и декодируется pygame.mixer.
    path = app.music.finisher_paths[song_key]
    assert path.exists() and path.suffix == ".ogg"
    assert pygame.mixer.Sound(str(path)).get_length() > drop_time


def test_finisher_random_song_is_one_of_two(app):
    import random

    picked = set()
    for seed in range(20):
        key = app.music.start_finisher_music("random", rng=random.Random(seed))
        picked.add(key)
    assert picked <= set(FINISHER_DROP_TIMING)
    assert picked == set(FINISHER_DROP_TIMING)
    f1 = FinisherState(app.scene, song_key="random", rng=random.Random(1))
    assert f1.song_key in FINISHER_DROP_TIMING


def test_finisher_victory_has_no_dialogue_and_timeline_constants(app):
    b = _win(app, song_key="dark_aura_funk")
    assert b.dialogue is None
    f = b.finisher
    assert f.drop_time == pytest.approx(5.0)
    assert f.stand_at == pytest.approx(f.drop_time - PRE_DROP_APPEAR_DELAY) == pytest.approx(4.0)
    assert f.white_at == pytest.approx(f.drop_time - PRE_DROP_WHITEN_DELAY) == pytest.approx(4.9)
    assert f.invert_end == pytest.approx(f.drop_time + INVERT_DURATION) == pytest.approx(5.2)
    assert f.shatter_at == pytest.approx(f.invert_end + SHATTER_DELAY) == pytest.approx(5.7)
    assert f.menu_at == pytest.approx(f.drop_time + MENU_DELAY_AFTER_DROP) == pytest.approx(10.0)
    assert MENU_DELAY_AFTER_DROP == 5.0
    # Финальный диалог победы не рисуется ни на одном кадре добивания:
    with capture_rendered_texts() as seen:
        step(app, 30)
    assert not any("Сергей" in t and "побежд" in t.lower() for t in seen)


def test_finisher_player_rushes_through_boss_and_camera_focuses_on_boss(app):
    b = _win(app, song_key="dark_aura_funk")
    f = b.finisher
    boss = pygame.Vector2(b.boss_pos)
    # Камера сразу отдалена и сфокусирована на Сергее.
    assert b.camera.zoom_factor == pytest.approx(FINISHER_ZOOM)
    assert b.camera.zoom < 0.6
    assert b.camera.center.distance_to(boss) < 30.0
    min_dist = 1e9
    headings = set()
    prev = pygame.Vector2(b.player_pos)
    for _ in range(230):  # до ~3.83 с — ещё мчится
        app.step(1.0 / 60.0)
        pos = pygame.Vector2(b.player_pos)
        d = pos - boss
        min_dist = min(min_dist, d.length())
        if pos.distance_to(prev) > 1.0:
            headings.add((round(d.x / max(1.0, d.length()), 1), round(d.y / max(1.0, d.length()), 1)))
        prev = pos
        assert b.camera.zoom_factor == pytest.approx(FINISHER_ZOOM)
        assert b.camera.center.distance_to(boss) < 40.0
    # Несколько раз прошёл сквозь Сергея с разных направлений:
    assert f.rush_crossings >= 4
    assert min_dist < 4.0
    assert len(headings) >= 4


def test_finisher_player_stands_left_of_boss_one_second_before_drop(app):
    b = _win(app, song_key="dark_aura_funk")
    f = b.finisher
    # За 1 секунду до дропа (4.0 с) игрок уже стоит слева от Сергея и не бежит.
    _set_finisher_time(app, b, f.stand_at + 0.02)
    assert f.player_standing is True
    assert f.phase == "stand"
    assert b.player_pos.x < b.boss_pos.x
    dx = b.player_pos.x - b.boss_pos.x
    dy = b.player_pos.y - b.boss_pos.y
    assert dx == pytest.approx(-74.0, abs=2.0)
    assert abs(dy) <= 6.0
    assert b.player_moving is False
    # До этого момента он ещё двигался.
    assert f.stand_at == pytest.approx(f.drop_time - 1.0)


def test_finisher_white_world_black_silhouettes_then_invert_0_2s_then_back(app, monkeypatch):
    b = _win(app, song_key="dark_aura_funk")
    f = b.finisher
    f.elapsed = f.white_at + 0.02
    f.update(0.0)
    assert f.bw_active and not f.invert_active
    app.canvas.fill((0, 0, 0))
    app.draw(app.canvas)
    assert app.canvas.get_at((2, 2))[:3] == (255, 255, 255)
    prect = getattr(f, "_bw_player_rect")
    brect = getattr(f, "_bw_boss_rect")
    assert _dark_pixel_count(app.canvas, prect) > 10
    assert _dark_pixel_count(app.canvas, brect) > 100

    # В момент дропа (5.0 с) мир инвертируется на 0.2 с: фон чёрный, силуэты белые.
    f.elapsed = f.drop_time + 0.05
    f.update(0.0)
    assert f.bw_active and f.invert_active
    app.canvas.fill((255, 255, 255))
    app.draw(app.canvas)
    assert app.canvas.get_at((2, 2))[:3] == (0, 0, 0)
    assert _light_pixel_count(app.canvas, prect) > 10
    assert _light_pixel_count(app.canvas, brect) > 100

    # Ровно через 0.2 с (5.2 с) — сразу назад к «белый мир, чёрные герои».
    f.elapsed = f.invert_end + 0.001
    f.update(0.0)
    assert f.bw_active and not f.invert_active
    app.canvas.fill((0, 0, 0))
    app.draw(app.canvas)
    assert app.canvas.get_at((2, 2))[:3] == (255, 255, 255)
    assert _dark_pixel_count(app.canvas, prect) > 10
    assert _dark_pixel_count(app.canvas, brect) > 100


def test_finisher_boss_shatters_after_0_5s_and_shards_tremble_in_place(app):
    b = _win(app, song_key="dark_aura_funk")
    f = b.finisher
    # До 5.7 с Сергей цел.
    _set_finisher_time(app, b, f.shatter_at - 0.02)
    assert f.shattered is False
    assert f.shards == []

    # Через 0.5 с после эффектов (5.7 с) Сергей рассыпается на стеклянные осколки.
    _set_finisher_time(app, b, f.shatter_at + 0.02)
    assert f.shattered is True
    assert len(f.shards) == SHARD_COUNT
    assert len(b.fx.sparks) == 0  # цветной мусор от взрыва убран
    brect = pygame.Rect(f._bw_boss_rect)
    assert brect.w > 0 and brect.h > 0
    count0 = _dark_pixel_count(app.canvas, brect.inflate(24, 24))
    assert count0 > 80
    # Осколки мелко трясутся: картинка в области Сергея меняется от кадра к кадру.
    region = brect.inflate(24, 24).clip(app.canvas.get_rect())
    snap0 = pygame.image.tostring(app.canvas.subsurface(region), "RGB")
    b.time += 0.07
    app.canvas.fill((0, 0, 0))
    app.draw(app.canvas)
    snap1 = pygame.image.tostring(app.canvas.subsurface(region), "RGB")
    assert snap1 != snap0

    # Осколки не улетают и не исчезают: через секунды (до меню) они на месте и лишь мелко трясутся.
    offsets0 = [tuple(sh["offset"]) for sh in f.shards]
    _set_finisher_time(app, b, f.shatter_at + 2.5)
    assert f.bw_active is True
    assert len(f.shards) == SHARD_COUNT
    assert [tuple(sh["offset"]) for sh in f.shards] == offsets0
    count1 = _dark_pixel_count(app.canvas, brect.inflate(24, 24))
    assert count1 > 80
    assert abs(count1 - count0) < max(30, count0 * 0.35)
    # За пределами окрестности Сергея осколков нет (никуда не разлетелись).
    assert _dark_pixel_count(app.canvas, pygame.Rect(0, 0, 100, 100)) == 0


def test_finisher_victory_menu_appears_5s_after_effect_and_bw_until_leave(app):
    b = _win(app, song_key="dark_aura_funk")
    f = b.finisher
    # До 10.0 с меню не появляется и кнопки не срабатывают.
    _set_finisher_time(app, b, f.menu_at - 0.05)
    assert f.menu_visible is False
    with capture_rendered_texts() as seen:
        app.draw(app.canvas)
    assert not any("ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!" in t for t in seen)
    # Клик по координатам кнопки «В главное меню» до появления меню ничего не меняет.
    app.input.mouse_pos = (987, 638)
    app.input.pressed_mouse = {1}
    app.step(1 / 60.0)
    app.input.pressed_mouse.discard(1)
    assert app.scene is b

    # Через 5 секунд после эффекта (10.0 с) появляется меню победы поверх ч/б мира.
    _set_finisher_time(app, b, f.menu_at + 0.05)
    assert f.menu_visible is True
    with capture_rendered_texts() as seen:
        app.draw(app.canvas)
    joined = " ".join(seen)
    assert "ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!" in joined
    assert "Красные монеты" in joined
    assert app.canvas.get_at((2, 2))[:3] == (255, 255, 255)  # мир всё ещё бело-чёрный
    assert _dark_pixel_count(app.canvas, pygame.Rect(f._bw_boss_rect).inflate(24, 24)) > 80
    assert len(b._win_buttons) == 3

    # Выход из меню победы («В главное меню») — эффект сбрасывается, музыка добивания не играет.
    click_button(app, next(x for x in b._win_buttons if x.id == "win_menu"))
    assert type(app.scene).__name__ == "MainMenuScene"
    assert b.finisher is None
    assert app.music.current_track == "menu"


def test_finisher_story_mode_does_not_trigger(app):
    # В сюжетных боях остаётся прежняя отдельная логика победы без добивания.
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.story_mode = True
    b.story_day1 = None
    b.damage_boss(b.boss_hp + 100.0)
    assert b.state == "victory"
    assert b.finisher is None
