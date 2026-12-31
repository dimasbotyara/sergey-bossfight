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
    m.dismiss_audio_setup()
    m.dismiss_tutorial()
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

    font_dd = next((d for d in s.dropdowns if d.id == "font_dropdown"), None)
    assert font_dd is not None, "должен быть выпадающий список выбора шрифта!"
    assert len(font_dd.options) >= 2
    # Проверяем открытие/закрытие списка по Esc и отрисовку с открытым меню:
    font_dd.open()
    s.draw(app.canvas)
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    s.update(1 / 60.0, app.input)
    app.input.pressed_scancodes.clear()
    assert not font_dd.is_open, "Esc должен сначала закрыть выпадающий список, не выходя из настроек!"
    assert app.scene is s
    font_dd.select_index(len(font_dd.options) - 1)
    step(app, 5)
    s.draw(app.canvas)

    # Проверяем переключение курсоров/вспышек/субтитров на их вкладках — все отрисовываются:
    for ti in range(len(s.tab_buttons)):
        s.tab = ti
        s._rebuild_body()
        app.step(1 / 60.0)
        s.draw(app.canvas)


def test_finale_offset_near_212_sec_reaches_final_drop(app):
    bf = app.start_battle(MODE_FAMSUL, skip_intro=True, start_song_offset=212.0)
    bf.invuln_timer = 99999.0
    bf.tiktok_timer = 99999.0
    bf.roulette_auto_timer = 99999.0
    assert type(bf).__name__ == "BattleScene" and bf.mode == MODE_FAMSUL
    assert app.music.song_time == pytest.approx(212.0, abs=1.0)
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
    # Победный диалог Сергея убран — вместо него идёт добивание с музыкой.
    assert b.dialogue is None and b.finisher is not None
    b.draw(app.canvas)
    # Меню победы появляется через 5 секунд после эффекта добивания:
    b.finisher.elapsed = b.finisher.menu_at
    b._update_finisher(0.0, app.input)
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
