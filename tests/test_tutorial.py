import copy
import json

import pygame
import pytest

from game.app import App
from game.game.tutorial import TutorialScene, STAGES


def tap(app, key, sc):
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=key, scancode=sc, unicode=''))
    app.step(.016)
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=key, scancode=sc))
    app.input.begin_frame()


def mouse(app, button):
    app.input.pressed_mouse.add(button)
    app.input.held_mouse.add(button)
    app.step(.016)
    app.input.held_mouse.discard(button)
    app.input.begin_frame()


def test_first_launch_prompt_is_modal_and_can_be_postponed(make_app):
    app = make_app()
    menu = app.scene
    assert menu.tutorial_prompt
    app.input.mouse_pos = menu.difficulty_btn.rect.center
    app.input.pressed_mouse.add(1)
    app.step(.016)
    assert menu.difficulty_overlay is None
    app.input.mouse_pos = menu.tutorial_no.rect.center
    app.input.pressed_mouse.add(1)
    app.step(.016)
    assert not menu.tutorial_prompt and not app.settings.get('tutorial_completed')
    app.go_main_menu()
    assert not app.scene.tutorial_prompt
    # Refusal does not mark a tutorial completed; it may be offered next launch.
    other = App(data_dir=app.data_dir, headless=True)
    assert other.scene.tutorial_prompt
    other.quit()


def test_prompt_yes_and_manual_entry_and_completion_persistence(make_app):
    app = make_app()
    menu = app.scene
    app.input.mouse_pos = menu.tutorial_yes.rect.center
    app.input.pressed_mouse.add(1)
    app.step(.016)
    b = app.scene
    assert isinstance(b, TutorialScene) and app.music.current_track == 'tutorial'
    b.finish_tutorial()
    assert app.scene is b and not app.settings.get('tutorial_completed')
    b.stage = len(STAGES) - 1
    b.finish_tutorial()
    assert app.settings.get('tutorial_completed') and not app.scene.tutorial_prompt
    assert json.loads(app.settings.path.read_text())['tutorial_completed'] is True
    app.scene.open_section('tutorial')
    assert isinstance(app.scene, TutorialScene)
    app.scene.exit_tutorial()
    other = App(data_dir=app.data_dir, headless=True)
    assert not other.scene.tutorial_prompt
    other.quit()


def test_training_actions_full_sequence_and_isolation(app, monkeypatch):
    real_profile = copy.deepcopy(app.profile.data)
    b = app.start_tutorial()
    b.arena.props.clear()
    assert b.cheat_god and b._hurt_player(999) is False
    assert b.companion_pos.x > 10000
    app.draw()
    app.input.held_scancodes.add(pygame.KSCAN_D)
    for _ in range(20): app.step(.05)
    app.input.clear_all()
    assert STAGES[b.stage][3] == 'dash'
    tap(app, pygame.K_SPACE, pygame.KSCAN_SPACE)
    assert STAGES[b.stage][3] == 'attack'
    monkeypatch.setattr(b, 'mouse_world_pos', lambda: tuple(b.boss_pos))
    app.input.held_mouse.add(1)
    for _ in range(30):
        app.step(.05)
        if STAGES[b.stage][3] == 'slash': break
    app.input.clear_all()
    assert STAGES[b.stage][3] == 'slash'
    # A ready projectile within arc range is reflected by the real slash.
    b.projectiles.clear()
    p = b._spawn_enemy_proj('orb', b.player_pos.x + 70, b.player_pos.y, 0, 0)
    p['age'] = .5
    monkeypatch.setattr(b, 'mouse_world_pos', lambda: (b.player_pos.x + 500, b.player_pos.y))
    mouse(app, 3)
    assert p['reflected'] and STAGES[b.stage][3] == 'parry'
    assert p in b.projectiles  # отражённый снаряд не исчезает при переходе цели
    b.projectiles.clear()
    p = b._spawn_enemy_proj('orb', b.player_pos.x + 65, b.player_pos.y, 0, 0)
    p['age'] = .5
    tap(app, pygame.K_r, pygame.KSCAN_R)
    assert p['reflected'] and STAGES[b.stage][3] == 'shield'
    tap(app, pygame.K_q, pygame.KSCAN_Q)
    assert STAGES[b.stage][3] == 'blink'
    tap(app, pygame.K_e, pygame.KSCAN_E)
    assert STAGES[b.stage][3] == 'ult'
    tap(app, pygame.K_f, pygame.KSCAN_F)
    assert STAGES[b.stage][3] == 'ult_attack'
    assert b.femboy_timer > 0
    mouse(app, 1)
    assert STAGES[b.stage][3] == 'ult_attack' and b.femboy_timer > 0
    for _ in range(12): app.step(.1)
    assert STAGES[b.stage][3] == 'pickup' and b.femboy_timer > 0
    b.player_pos.update(b._target_pickup['x'], b._target_pickup['y'])
    app.step(.016)
    assert STAGES[b.stage][3] == 'health_pickup'
    before_hp = b.player_hp
    b.player_pos.update(b._target_pickup['x'], b._target_pickup['y'])
    app.step(.016)
    assert b.player_hp == before_hp + 20
    assert STAGES[b.stage][3] == 'vlad'
    hp_boss = b.boss_hp
    tap(app, pygame.K_v, pygame.KSCAN_V)
    assert b.boss_hp == hp_boss and b._vlad_active_t > 0
    while STAGES[b.stage][3] == 'info':
        app.input.mouse_pos = b.next_btn.rect.center
        mouse(app, 1)
    assert STAGES[b.stage][3] == 'finish'
    assert app.profile.data == real_profile
    app.draw()
    b.finish_tutorial()
    assert app.settings.get('tutorial_completed')
    assert app.profile.data == real_profile


def test_pause_exit_does_not_mark_complete(app):
    b = app.start_tutorial()
    tap(app, pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
    assert b.paused and app.music.paused
    time = b.battle_time
    app.step(.5)
    assert b.battle_time == time
    app.draw()
    b.exit_tutorial()
    assert not app.settings.get('tutorial_completed')


def test_track_resolution_and_missing_file_fallback(app, tmp_path):
    music = app.music
    music.tutorial_path = tmp_path / 'Sketchbook 2024-02-07.ogg'
    assert music._track_path('tutorial') == music.menu_path
    music.tutorial_path.write_bytes(b'test')
    assert music._track_path('tutorial') == music.tutorial_path


def test_projectile_gate_wrong_action_and_boundary_pickup(app):
    b = app.start_tutorial()
    b.stage = 4  # Parry task cannot be completed by slash.
    b.player_pos.update(0, 0)
    p = b._spawn_enemy_proj('orb', 70, 0, 0, 0)
    p['age'] = .49
    assert not b._can_reflect(p)
    p['age'] = .5
    b._in_slash = True
    assert b._reflect_projectile(p)
    b._in_slash = False
    assert b.stage_reflections == 0
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == 'ult_attack')
    b.player_pos.update(1200, 0)
    b._next_stage()
    point = pygame.Vector2(b._target_pickup['x'], b._target_pickup['y'])
    assert point.length() < 1200


def test_music_restored_after_training(app):
    b = app.start_tutorial()
    assert app.music.current_track == 'tutorial'
    b.exit_tutorial()
    assert app.music.current_track == 'menu' and app.music.playing
