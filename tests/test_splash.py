# -*- coding: utf-8 -*-
"""Заставки перед главным меню (7 вариаций с ником) и тишина после выхода из боя."""
from __future__ import annotations

import random

import pygame
import pytest

from game.audio.sound_bank import CH_DEATH
from game.core.config import MODE_ANYA
from game.core.save_manager import ProfileData
from game.scenes.main_menu import MainMenuScene
from game.scenes.splash import SPLASH_VARIANTS, SplashScene, pick_variant
from game.scenes.splash.art import DROP, DURATION, NICK
from game.scenes.splash.symmetry import CAPTION, SymmetryVariant
from tests.helpers import click_pos, press_key, step


def _busy_channels(app) -> list[int]:
    return [i for i, ch in app.sounds._channels.items() if ch.get_busy()]


def test_seven_variants_are_registered():
    assert list(SPLASH_VARIANTS) == ["crusher", "pixels", "glitch", "chase", "zoom", "typewriter", "symmetry"]


def test_random_splash_shows_every_variant_before_repeating(app):
    rng = random.Random(5)
    first = [pick_variant(app.profile, rng) for _ in SPLASH_VARIANTS]
    assert sorted(first) == sorted(SPLASH_VARIANTS)

    # память о показанных переживает перезапуск игры
    reloaded = ProfileData(app.profile.path)
    assert reloaded.data["splash_seen"] == first

    nxt = pick_variant(app.profile, rng)
    assert nxt != first[-1], "новый круг не должен начинаться с только что показанной"
    assert app.profile.data["splash_seen"] == [nxt]


def test_splash_plays_the_song_once_then_opens_menu(make_app):
    app = make_app(initial_scene="splash")
    splash = app.scene
    assert isinstance(splash, SplashScene) and splash.variant_key in SPLASH_VARIANTS

    step(app)
    assert app.music.current_track == "splash"
    step(app, int((DURATION - 0.1) * 60), draw=False)
    assert app.scene is splash
    step(app, 12)
    assert isinstance(app.scene, MainMenuScene)
    assert app.music.current_track == "menu"
    assert app.scene.audio_setup_overlay is not None, "новичку сначала показывают настройку звука"
    assert app.scene.font_setup_overlay is None
    assert not app.scene.tutorial_prompt
    app.scene.dismiss_audio_setup()
    assert app.scene.font_setup_overlay is not None, "после настройки звука предлагают выбрать шрифт"
    assert not app.scene.tutorial_prompt
    app.scene.dismiss_font_setup()
    assert app.scene.tutorial_prompt, "новичку после выбора шрифта всё ещё предлагают обучение"


@pytest.mark.parametrize("skip", [
    lambda app: press_key(app, pygame.KSCAN_SPACE),
    lambda app: press_key(app, pygame.KSCAN_A),
    lambda app: click_pos(app, (15, 15), button=1),
    lambda app: click_pos(app, (640, 360), button=3),
])
def test_any_key_or_mouse_button_skips_to_menu(app, skip):
    app.show_splash("zoom")
    step(app, 3)
    skip(app)
    assert isinstance(app.scene, MainMenuScene)
    assert app.music.current_track == "menu"


def test_fullscreen_key_and_mouse_wheel_do_not_skip(app):
    splash = app.show_splash("pixels")
    step(app)
    app.input.key_presses.append((pygame.K_F11, pygame.KSCAN_F11, ""))
    step(app)
    app.input.pressed_mouse = {4}
    step(app)
    assert app.scene is splash


@pytest.mark.parametrize("key", list(SPLASH_VARIANTS))
def test_every_variant_draws_its_whole_timeline(app, key):
    splash = app.show_splash(key)
    assert splash.variant_key == key
    surf = pygame.Surface((1280, 720))
    frames = [i * 0.1 for i in range(int(DURATION * 10) + 1)] + [DROP - 0.01, DROP, DROP + 0.01, DURATION]
    for t in frames:
        splash.t = t
        splash.draw(surf)


def test_typewriter_thuds_once_per_letter(app, monkeypatch):
    assert app.sounds.play_synth("intro_thud") is not None, "стук должен лежать в подготовленных .ogg"
    played = []
    monkeypatch.setattr(app.sounds, "play_synth", lambda key, *a, **kw: played.append(key))
    app.show_splash("typewriter")
    step(app, int(DROP * 60), draw=False)
    assert played == ["intro_thud"] * len(NICK)


def test_symmetry_mirrors_every_200ms_and_sometimes_signs_the_nick():
    flips = [SymmetryVariant.mirrored(0.25 + 0.2 * i) for i in range(10)]
    assert flips == [i % 2 == 0 for i in range(10)] or flips == [i % 2 == 1 for i in range(10)]
    captions = [SymmetryVariant.caption(i / 100) for i in range(int(DURATION * 100))]
    assert set(captions) == {CAPTION, NICK}
    assert captions.count(CAPTION) > 4 * captions.count(NICK)
    assert SymmetryVariant.caption(DROP + 0.05) == NICK


def test_leaving_battle_silences_everything_but_the_button_click(app):
    battle = app.start_battle(MODE_ANYA, skip_intro=True)
    battle._enter_death()
    step(app, 3)
    app.sounds.play_meme(app.sounds.meme_keys()[0], cooldown=0)
    app.sounds.start_vhs_noise()
    app.sounds.start_air_raid_hymn()
    app.sounds.start_rezero_from_zero()
    app.sounds.start_saliut_once()
    click = app.sounds.play_synth("ui_click", category="ui")
    assert len(_busy_channels(app)) >= 6

    app.return_to_main_menu()

    assert [app.sounds._channels[i] for i in _busy_channels(app)] == [click]
    assert app.music.current_track == "menu"


def test_blasts_from_the_killing_frame_do_not_ring_over_death_screen(app):
    battle = app.start_battle(MODE_ANYA, skip_intro=True)
    battle._enter_death()
    late_blast = app.sounds.play_synth("expl_mega")     # вторая бомба того же залпа
    assert late_blast.get_busy()
    step(app)
    assert not late_blast.get_busy()
    assert app.sounds._channels[CH_DEATH].get_busy(), "клип смерти при этом продолжает играть"
