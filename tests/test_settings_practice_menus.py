# -*- coding: utf-8 -*-
"""Настройки (громкости, ребиндинг по скан-кодам, темы/шрифты/курсоры), практика дропов, победа и полный цикл меню."""
from __future__ import annotations

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from tests.helpers import step, click_button, press_key


def test_settings_from_menu_starts_on_sound_tab_and_volume_buttons_work(app):
    app.go_main_menu()
    m = app.scene
    st_btn = next(b for b in m.all_buttons if b.id == "menu_settings")
    click_button(app, st_btn)
    s = app.scene
    assert type(s).__name__ == "SettingsScene"
    assert s.tab == 0, f"настройки из меню должны открываться на вкладке «Звук» (tab=0), а сейчас tab={s.tab}"
    assert app.music.current_track == "menu", "настройки из меню должны играть Sketchbook!"
    app.step(1 / 60.0)
    s.draw(app.canvas)

    v0 = float(app.settings.get("music_volume"))
    b_minus = next(b for b in s.body_buttons if b.id == "vol_music_volume_minus")
    click_button(app, b_minus)
    assert app.settings.get("music_volume") < v0, f"громкость музыки должна уменьшаться по кнопке «−»: {app.settings.get('music_volume')} !< {v0}"

    b_plus = next(b for b in s.body_buttons if b.id == "vol_music_volume_plus")
    for _ in range(10):
        click_button(app, b_plus)
    assert app.settings.get("music_volume") <= 1.0 + 1e-6
    # Все 6 каналов громкости меняются:
    for k in ("master_volume", "sfx_volume", "meme_volume", "ui_volume", "video_volume"):
        old = float(app.settings.get(k))
        mb = next(b for b in s.body_buttons if b.id == f"vol_{k}_minus")
        click_button(app, mb)
        assert app.settings.get(k) <= old


def test_rebinding_up_by_scancode_works_on_russian_layout_and_reset(app):
    s = app.open_section("settings")
    click_button(app, next(b for b in s.tab_buttons if b.id == "set_tab_1"))
    assert s.tab == 1
    app.step(1 / 60.0)
    s.draw(app.canvas)

    b_up0 = next(b for b in s.body_buttons if b.id == "bind_up_0")
    click_button(app, b_up0)
    assert s.listening is not None and s.listening[0] == "up"

    # Ждём `listen_delay` (пропуск тика защиты от повторного чтения клика мыши):
    for _ in range(40):
        app.step(1 / 60.0)

    # В русской раскладке клавиша T даёт `event.key = 1092 ('т')` или keycode Кириллицы, но скан-код физический `KSCAN_T`!
    s.app.input.key_presses.append((ord("е"), pygame.KSCAN_T, "е"))
    app.step(1 / 60.0)
    # На случай если ребиндинг слушает `pressed_keycodes`/`pressed_scancodes` тоже:
    if s.listening is not None:
        app.input.pressed_scancodes.add(pygame.KSCAN_T)
        app.input.pressed_keycodes.add(pygame.K_t)
        app.step(1 / 60.0)
        app.input.pressed_scancodes.discard(pygame.KSCAN_T)
        app.input.pressed_keycodes.discard(pygame.K_t)

    assert s.listening is None, "клик + нажатие T должны завершить ребиндинг!"
    binds = app.settings.bindings["up"]
    assert any(int(b.get("scancode", 0)) == int(pygame.KSCAN_T) for b in binds), f"скан-код `KSCAN_T` ({pygame.KSCAN_T}) должен быть привязан к `up`: {binds}"
    assert all(b.get("kind") == "key" for b in binds)

    # Тест фактического движения в бою этим новым биндом (при зажатом физическом скан-коде, независимо от раскладки):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 99.0
    b.boss_stun = 20.0
    b.player_pos.update(0, 100)
    app.input.held_scancodes.add(pygame.KSCAN_T)
    app.input.held_keycodes.add(ord("т"))  # русская раскладка!
    y0 = b.player_pos.y
    step(app, 30, draw=False)
    app.input.held_scancodes.clear()
    app.input.held_keycodes.clear()
    assert b.player_pos.y < y0 - 20, "движение `up` должно сработать на переназначенной клавише по скан-коду!"

    # Сброс настроек управления возвращает стандарт:
    s2 = app.open_settings_overlay()
    assert s2.tab == 1
    for _ in range(5):
        app.step(1 / 60.0)
    # Открылись поверх боя — не трогаем кнопку сброса боя; закрываем и идём в настройки меню для reset:
    s2.go_back()
    s3 = app.open_section("settings")
    click_button(app, next(x for x in s3.tab_buttons if x.id == "set_tab_1"))
    reset_b = next(x for x in s3.body_buttons if x.id == "bind_reset_all")
    click_button(app, reset_b)
    assert all(int(b.get("scancode", 0)) != int(pygame.KSCAN_T) for b in app.settings.bindings["up"]), "после сброса бинда `up` на T не должно остаться!"


def test_themes_fonts_cursor_toggle_tabs_draw_cleanly(app):
    s = app.open_section("settings")
    # Вкладка оформления (темы и шрифты — где `theme_bar` и `font_*`):
    found_tab = None
    for ti in range(len(s.tab_buttons)):
        s.tab = ti
        s._rebuild_body()
        ids = [b.id for b in s.body_buttons]
        if "theme_bar" in ids:
            found_tab = ti
            break
    assert found_tab is not None, f"кнопка темы `theme_bar` должна существовать! tabs count={len(s.tab_buttons)}"
    th_btn = next(b for b in s.body_buttons if b.id == "theme_bar")
    click_button(app, th_btn)
    assert app.settings.get("ui_theme") == "bar"
    app.step(1 / 60.0)
    s.draw(app.canvas)

    f_ids = [b for b in s.body_buttons if str(b.id).startswith("font_")]
    assert f_ids, "должны быть кнопки выбора шрифта!"
    click_button(app, f_ids[-1])
    step(app, 5)
    s.draw(app.canvas)

    # Проверяем переключение курсоров/вспышек/субтитров на их вкладках — все отрисовываются:
    for ti in range(len(s.tab_buttons)):
        s.tab = ti
        s._rebuild_body()
        app.step(1 / 60.0)
        s.draw(app.canvas)


def test_practice_menu_presets_launch_famsul_at_drop_offsets_and_skip_intro(app):
    pr = app.open_section("practice")
    assert type(pr).__name__ == "PracticeDropsScene"
    assert app.music.current_track == "menu", "экран выбора практики дропов в главном меню должен играть Sketchbook!"
    app.step(1 / 60.0)
    pr.draw(app.canvas)

    # Пресет №2 — «Дроп №1 (0:15)» со временем 15.0 с:
    lbl, sec = pr.presets[1]
    assert sec == pytest.approx(15.0)
    click_button(app, pr.preset_buttons[1])
    b = app.scene
    assert type(b).__name__ == "BattleScene"
    assert b.mode == MODE_FAMSUL and b.intro_info is not None or b.state == "fight"
    assert b.mode == MODE_FAMSUL
    assert app.music.current_track == "famsul"
    assert "demons_shot" in app.music.famsul_path.name

    step(app, 60)  # 1 секунда тренировки с 15-й секунды — песня уже на 15.5–16.5с, первый дроп с 17.3с близко!
    assert 15.0 <= app.music.song_time <= 19.0, f"song_time в практике дропа должен идти с 15-й секунды файла, сейчас {app.music.song_time}"
    assert b.battle_time < 2.5, "при практике дропа `battle_time` начинается с 0, а песня — с выбранного смещения!"

    # Догоняем наступление первого дропа (17.30 с трека DEMON'S-SHOT):
    for _ in range(150):
        if 17.35 <= app.music.song_time <= 31.5:
            break
        app.step(0.05)
    assert app.music.song_time >= 17.30 and b.boss_phase >= 1


def test_practice_ult_preset_finale_near_212_sec_reaches_final_drop(app):
    pr = app.open_section("practice")
    # Пресет последний — «Финальный рейв (3:32)» = 212.0 с (до финального дропа 218.59 с около 6.6 с песни):
    pr.launch(pr.presets[-1][1], pr.presets[-1][0])
    bf = app.scene
    bf.invuln_timer = 99999.0
    bf.tiktok_timer = 99999.0
    bf.roulette_auto_timer = 99999.0
    assert type(bf).__name__ == "BattleScene" and bf.mode == MODE_FAMSUL
    assert app.music.song_time == pytest.approx(pr.presets[-1][1], abs=1.0)
    assert not app.profile.is_unlocked("drop_finale")
    for _ in range(180):
        app.step(0.05)
        if app.profile.is_unlocked("drop_finale"):
            break
    assert app.profile.is_unlocked("drop_finale"), f"при старте с 212-й секунды финальный дроп после 218.59 должен наступить! song_time={app.music.song_time}"


def test_victory_overlay_after_dialogue_shows_stats_and_buttons(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 9999.0
    step(app, 60)
    b.damage_boss(b.boss_hp + 100)
    assert b.state == "victory"
    # Во время победного диалога рисуется золотая лента и сам диалог:
    b.draw(app.canvas)
    # Пропускаем диалог — появляется панель статистики и 3 кнопки:
    if b.dialogue is not None and b.dialogue.active:
        b.dialogue.finish({})
    b._on_victory_dialogue_done({})
    for _ in range(4):
        app.step(1 / 60.0)
    assert not (b.dialogue is not None and b.dialogue.active)
    b.draw(app.canvas)
    assert len(b._win_buttons) == 3
    # Кнопка «В главное меню» в победе возвращает в главное меню и включает Sketchbook:
    click_button(app, next(x for x in b._win_buttons if x.id == "win_menu"))
    assert type(app.scene).__name__ == "MainMenuScene"
    assert app.music.current_track == "menu"
