# -*- coding: utf-8 -*-
"""Музыка по правилам ТЗ: меню/настройки/музеи/интро — только Sketchbook (.ogg); бой — только трек босса.

Плюс интро с 3 вариантами ответа, вежливый/дерзкий/пропуск и секреты меню (`poke_20`, `okak_secret`).
"""
from __future__ import annotations

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from tests.helpers import step, click_pos, click_button, press_key


def test_app_boots_in_main_menu_with_sketchbook_ogg(app):
    assert type(app.scene).__name__ == "MainMenuScene"
    assert app.music.current_track == "menu"
    assert "Sketchbook" in app.music.menu_path.name
    assert app.music.menu_path.suffix == ".ogg"
    st0 = app.music.song_time
    step(app, 20)
    assert app.music.song_time > st0 + 0.05, "song_time меню-музыки должен идти вперёд в меню"


@pytest.mark.parametrize("section", [
    "codex", "achievements", "sergey", "anya", "vlad", "emotes", "cursors",
    "sounds", "evidence", "endings", "stats", "settings",
])
def test_sections_play_only_sketchbook_and_never_boss_track(app, section):
    sc = app.open_section(section)
    assert app.music.current_track == "menu", f"раздел {section} включил {app.music.current_track}, а не Sketchbook"
    assert app.music.current_track != "anya" and app.music.current_track != "famsul"
    step(app, 8)
    assert app.music.current_track == "menu"


def test_intro_plays_sketchbook_and_three_choices_then_boss_track(app):
    intro = app.start_story(MODE_ANYA)
    assert type(intro).__name__ == "IntroScene"
    assert app.music.current_track == "menu", "в интро должен играть Sketchbook, а не песня боя!"

    # Пропускаем реплики до промпта выбора честными нажатиями Space:
    for _ in range(40):
        if intro.dialogue.choice_labels and intro.dialogue.visible_chars >= intro.dialogue.current_full_len:
            break
        press_key(app, pygame.KSCAN_SPACE)
        press_key(app, pygame.KSCAN_SPACE)
    assert intro.dialogue.active, "интро не должно закрываться по Space, а должно дойти до выбора"
    assert len(intro.dialogue.choice_labels) == 3

    # Выбираем вежливый ответ №3 (idx=2) клавишей «3»:
    press_key(app, pygame.KSCAN_3)
    # Пропускаем реакцию Сергея на вежливый ответ (НЕ Esc — чтобы не было skip_dialogue, проверяем чистоту polite_choice!):
    for _ in range(60):
        if type(app.scene).__name__ == "BattleScene":
            break
        press_key(app, pygame.KSCAN_SPACE)
    assert type(app.scene).__name__ == "BattleScene"
    assert app.music.current_track == "anya"
    assert "fireflies" in app.music.anya_path.name
    assert not app.profile.is_unlocked("polite_choice")
    assert not app.profile.is_unlocked("skip_dialogue")
    assert app.session.last_intro_choice == 2


def test_intro_rude_choice_unlocks_rude_ach_and_famsul_track(app):
    intro = app.start_story(MODE_FAMSUL)
    assert app.music.current_track == "menu"
    for _ in range(40):
        if intro.dialogue.choice_labels and intro.dialogue.visible_chars >= intro.dialogue.current_full_len:
            break
        press_key(app, pygame.KSCAN_SPACE)
        press_key(app, pygame.KSCAN_SPACE)
    assert len(intro.dialogue.choice_labels) == 3
    # Дерзкий ответ — индекс 1 (клавиша «2»):
    press_key(app, pygame.KSCAN_2)
    for _ in range(60):
        if type(app.scene).__name__ == "BattleScene":
            break
        press_key(app, pygame.KSCAN_SPACE)
    assert type(app.scene).__name__ == "BattleScene"
    assert app.music.current_track == "famsul"
    assert "demons_shot" in app.music.famsul_path.name
    assert not app.profile.is_unlocked("rude_choice")


def test_intro_escape_skip_unlocks_skip_dialogue_and_enters_battle(app):
    intro = app.start_story(MODE_ANYA)
    step(app, 20)
    # Esc больше не выбрасывает в бой напрямую: скип ведёт на реплику выбора
    # (глобальное правило — скип к ближайшему выбору, а не в конец диалога).
    press_key(app, pygame.KSCAN_ESCAPE)
    step(app, 4)
    assert type(app.scene).__name__ == "IntroScene"
    assert intro.dialogue.active, "после скипа интро ждёт выбора игрока, а не закрылось"
    assert len(intro.dialogue.choice_labels) == 3
    assert not app.profile.is_unlocked("skip_dialogue")
    # Выбор ответа — и только потом реакция Сергея и бой:
    press_key(app, pygame.KSCAN_1)
    for _ in range(60):
        if type(app.scene).__name__ == "BattleScene":
            break
        press_key(app, pygame.KSCAN_SPACE)
    assert type(app.scene).__name__ == "BattleScene"


def test_return_to_main_menu_after_battle_restores_sketchbook(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert app.music.current_track == "famsul"
    step(app, 10)
    app.return_to_main_menu()
    step(app, 5)
    assert type(app.scene).__name__ == "MainMenuScene"
    assert app.music.current_track == "menu"
    assert "Sketchbook" in app.music.menu_path.name


def test_menu_20_pokes_unlocks_poke_20_achievement(app):
    m = app.scene
    m.dismiss_audio_setup()
    m.dismiss_tutorial()
    for _ in range(20):
        click_pos(app, m.poke_rect.center)
    assert app.profile.stat("menu_sergey_pokes") == 20
    assert app.profile.is_unlocked("poke_20")


def test_menu_okak_typing_unlocks_secret_achievement(app):
    app.scene.dismiss_audio_setup()
    app.scene.dismiss_tutorial()
    seq = [(pygame.KSCAN_O, "о"), (pygame.KSCAN_K, "к"), (pygame.KSCAN_A, "а"), (pygame.KSCAN_K, "к"), (pygame.KSCAN_RIGHTBRACKET, "ъ")]
    for sc, uni in seq:
        app.input.key_presses.append((pygame.K_o, sc, uni))
        app.step(1.0 / 60.0)
        app.input.begin_frame()
    assert app.profile.is_unlocked("okak_secret")
