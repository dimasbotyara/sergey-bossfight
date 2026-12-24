import pygame
import pytest


def key(key, scancode=0, unicode=''):
    return pygame.event.Event(pygame.KEYDOWN, key=key, scancode=scancode, unicode=unicode)


def test_console_hotkey_text_input_and_game_isolation(app):
    b = app.start_battle('anya')
    app.input.feed_event(key(pygame.K_w, pygame.KSCAN_W, 'w'))
    c = app.console
    assert c.handle_event(key(pygame.K_BACKQUOTE, pygame.KSCAN_GRAVE, 'ё'))
    assert c.is_open and not app.input.held_scancodes
    c.handle_event(pygame.event.Event(pygame.TEXTINPUT, text='ё'))
    assert c.text == ''
    c.handle_event(pygame.event.Event(pygame.TEXTINPUT, text='помощь'))
    c.handle_event(key(pygame.K_RETURN))
    assert any('help / помощь' in line for line in c.lines)
    t = b.battle_time
    app.step(1)
    assert b.battle_time == t
    c.handle_event(key(pygame.K_UP))
    assert c.text == 'помощь'
    c.handle_event(key(pygame.K_ESCAPE))
    assert not c.is_open
    app.step(.1)
    assert b.battle_time > t


def test_event_loop_quit_and_inputs_are_not_leaked(app):
    app.start_battle('anya')
    pygame.event.clear()
    pygame.event.post(key(pygame.K_BACKQUOTE, pygame.KSCAN_GRAVE, '`'))
    pygame.event.post(key(pygame.K_SPACE, pygame.KSCAN_SPACE, ' '))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(50, 50)))
    app.handle_window_events()
    assert app.console.is_open and not app.input.held_scancodes and not app.input.held_mouse
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    app.handle_window_events()
    assert not app.running


def test_commands_cheats_validation_and_scope(app):
    c = app.console
    c.execute('god on')
    assert 'только во время боя' in c.lines[-1]
    b = app.start_battle('famsul')
    c.execute('бог вкл'); assert b.cheat_god
    hp = b.player_hp
    assert not b._hurt_player(50) and b.player_hp == hp
    c.execute('скорость 2.5'); assert b.cheat_speed == 2.5
    c.execute('скорость nan'); assert b.cheat_speed == 2.5
    c.execute('ноуклип да'); assert b.cheat_noclip
    c.execute('хп 42'); c.execute('боссхп 123'); c.execute('мана 20'); c.execute('трезвость 70')
    assert (b.player_hp, b.boss_hp, b.player_mana, b.sobriety) == (42, 123, 20, 70)
    c.execute('лечить'); assert b.player_hp == b.max_player_hp and b.player_mana == b.max_player_mana
    b._spawn_enemy_proj('orb', 0, 0, 0, 0)
    c.execute('снаряды'); assert not b.projectiles
    c.execute('телепорт 100 200'); assert b.player_pos == (100, 200)
    b2 = app.start_battle('anya')
    assert not b2.cheat_god and not b2.cheat_noclip and b2.cheat_speed == 1
    c.execute('трезвость 50'); assert 'Фам Суль' in c.lines[-1]


def test_settings_theme_scroll_and_language(app):
    c = app.console
    c.execute('тема neon'); assert app.settings.get('ui_theme') == 'neon'
    c.execute('переключить фпс'); assert app.settings.get('show_fps')
    c.execute('set master_volume 5'); assert app.settings.get('master_volume') == .85
    c.execute('language en'); c.execute('nonsense'); assert 'Unknown command' in c.lines[-1]
    c.toggle(); c.execute('help')
    c.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=2, x=0))
    assert c.scroll > 0
    app.draw()
    c.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-100, x=0))
    assert c.scroll == 0
    c.toggle()


def test_pause_resume_music_and_inventory(app):
    b = app.start_battle('anya')
    c = app.console
    before = app.music.paused
    c.toggle(); assert app.music.paused
    c.execute('инвентарь'); assert c.is_open and 'нет инвентаря' in c.lines[-1]
    c.execute('пауза'); assert b.paused and not c.is_open and app.music.paused
    c.toggle(); c.execute('продолжить')
    assert not b.paused and not c.is_open and app.music.paused == before


def test_alias_quit(app):
    app.console.execute('q')
    assert not app.running


def test_cheats_affect_real_movement_and_collisions(app, monkeypatch):
    b = app.start_battle('anya')
    b.player_pos.update(0, 0)
    inp = app.input
    inp.held_scancodes.add(pygame.KSCAN_D)
    calls = []
    monkeypatch.setattr(b.arena, 'push_out', lambda pos, radius: (calls.append(1) or pos))
    b._update_player(.1, inp)
    normal = b.player_pos.x
    assert calls and normal > 0
    b.player_pos.update(0, 0); calls.clear()
    b.cheat_speed = 2; b.cheat_noclip = True
    b._update_player(.1, inp)
    assert b.player_pos.x == pytest.approx(normal * 2)
    assert not calls
    app.console.execute('сбросчитов')
    assert b.cheat_speed == 1 and not b.cheat_noclip


def test_god_prevents_intoxication_death(app):
    b = app.start_battle('famsul')
    b.cheat_god = True
    b.player_drunk = 100
    b._update_player(.01, app.input)
    assert b.state == 'fight' and b.player_hp > 0
    b.cheat_god = False
    b._update_player(.01, app.input)
    assert b.state == 'fight' and b._blackout_t is not None   # отключачка: ещё ~10 секунд, не мгновенная смерть
    # Включение god во время активной отключачки полностью убирает таймер:
    b.cheat_god = True
    b._update_player(.01, app.input)
    assert b.state == 'fight' and b._blackout_t is None
    # Выключение god при трезвости 0% снова запускает таймер отключачки:
    b.cheat_god = False
    b._update_player(.01, app.input)
    assert b.state == 'fight' and b._blackout_t is not None
    b._blackout_t = 0.0
    b._update_player(.01, app.input)
    assert b.state == 'dead'


def test_help_aliases_and_inventory_error(app):
    c = app.console
    c.execute('help leave')
    assert 'quit' in c.lines[-1] and 'q' in c.lines[-1]
    c.execute('инвентарь')
    assert 'нет инвентаря' in c.lines[-1]


def test_open_settings_preserves_battle_and_back(app):
    b = app.start_battle('famsul')
    c = app.console
    c.toggle(); c.execute('открыть настройки')
    assert not c.is_open and app.scene is b and b.paused and app.scene_stack
    app._close_overlay_scene()
    assert app.scene is b and b.paused


def test_console_keeps_existing_pause(app):
    b = app.start_battle('anya')
    b.paused = True
    b._apply_world_music_freeze(True)
    c = app.console
    c.toggle(); c.toggle()
    assert b.paused and app.music.paused


def test_mute_restores_previous_volume(app):
    c = app.console
    c.execute('volume 0.37'); c.execute('mute'); c.execute('mute')
    assert app.settings.get('master_volume') == 0
    c.execute('unmute')
    assert app.settings.get('master_volume') == pytest.approx(.37)
