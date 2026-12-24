import copy
import json

import pygame
import pytest

from game.app import App
from game.game.tutorial import TutorialScene, STAGES


def tap(app, key, sc, release_frame=False):
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=key, scancode=sc, unicode=''))
    app.step(.016)
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=key, scancode=sc))
    if release_frame:
        app.step(.016)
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
    # Порядок первого запуска: настройка звука -> выбор шрифта -> вопрос об обучении!
    assert menu.audio_setup_overlay is not None
    assert menu.font_setup_overlay is None
    assert not menu.tutorial_prompt
    menu.dismiss_audio_setup()
    assert menu.audio_setup_overlay is None
    assert menu.font_setup_overlay is not None
    assert not menu.tutorial_prompt
    menu.dismiss_font_setup()
    assert menu.font_setup_overlay is None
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
    # Audio setup was confirmed and persisted, so next launch goes straight to tutorial prompt.
    other = App(data_dir=app.data_dir, headless=True)
    assert other.scene.audio_setup_overlay is None
    assert other.scene.tutorial_prompt
    other.quit()


def test_prompt_yes_and_manual_entry_and_completion_persistence(make_app):
    app = make_app()
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_font_setup()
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
    assert STAGES[b.stage][3] == 'ui_tour'
    app.draw()
    app.input.mouse_pos = b.next_btn.rect.center
    mouse(app, 1)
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
    assert STAGES[b.stage][3] == 'shield'
    for _ in range(35):
        app.step(.1)
        if STAGES[b.stage][3] == 'blink_tap': break
    assert STAGES[b.stage][3] == 'blink_tap'
    # Быстрый тап E (без удержания) не должен засчитывать этап телепорта:
    tap(app, pygame.K_e, pygame.KSCAN_E, release_frame=True)
    assert STAGES[b.stage][3] == 'blink_tap'
    assert b.blink_cd == 0.0
    # Зажимаем E (>= 0.35 с) и отпускаем — этап засчитывается:
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, scancode=pygame.KSCAN_E, unicode=''))
    for _ in range(10):
        app.step(.05)
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_e, scancode=pygame.KSCAN_E))
    app.step(.016)
    app.input.begin_frame()
    assert STAGES[b.stage][3] == 'blink_far'
    # Этап дальности: курсор далеко + удержание E → прыжок на максимальный ренж в его сторону:
    app.input.mouse_pos = (1200, 360)
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, scancode=pygame.KSCAN_E, unicode=''))
    for _ in range(10):
        app.step(.05)
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_e, scancode=pygame.KSCAN_E))
    app.step(.016)
    app.input.begin_frame()
    assert STAGES[b.stage][3] == 'ult'
    tap(app, pygame.K_f, pygame.KSCAN_F)
    assert STAGES[b.stage][3] == 'ult_attack'
    assert b.femboy_timer == pytest.approx(15.0, abs=0.2)
    mouse(app, 1)
    assert STAGES[b.stage][3] == 'ult_attack' and 0 < b.femboy_timer <= 3.0
    app.draw()
    app.input.mouse_pos = b.next_btn.rect.center
    mouse(app, 1)
    assert STAGES[b.stage][3] == 'pickup' and b.femboy_timer > 0
    b.player_pos.update(b._target_pickup['x'], b._target_pickup['y'])
    app.step(.016)
    assert STAGES[b.stage][3] == 'health_pickup'
    before_hp = b.player_hp
    b.player_pos.update(b._target_pickup['x'], b._target_pickup['y'])
    app.step(.016)
    assert b.player_hp == before_hp + 20
    assert STAGES[b.stage][3] == 'props'
    for pr in b._props_targets:
        pr.alive = False
    app.step(.016)
    assert STAGES[b.stage][3] == 'vlad'
    hp_boss = b.boss_hp
    tap(app, pygame.K_v, pygame.KSCAN_V)
    assert b.boss_hp == hp_boss and b._vlad_active_t > 0
    assert STAGES[b.stage][3] == 'vlad'
    for _ in range(60): app.step(.1)
    assert STAGES[b.stage][3] == 'info'
    while STAGES[b.stage][3] == 'info':
        app.input.mouse_pos = b.next_btn.rect.center
        mouse(app, 1)
    from game.game.tutorial import PRACTICE_ATTACKS
    for action, (_, duration) in PRACTICE_ATTACKS.items():
        assert STAGES[b.stage][3] == action
        for _ in range(int(duration * 10) + 2): app.step(.1)
        app.draw()
        app.input.mouse_pos = b.next_btn.rect.center
        mouse(app, 1)
    assert STAGES[b.stage][3] == 'practice_video'
    app.input.mouse_pos = b.video_btn.rect.center
    mouse(app, 1)
    assert b.tiktok is not None
    b.tiktok.close('test')
    app.step(.016)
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
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == 'parry')  # Parry task cannot be completed by slash.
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


def test_shield_stage_shoots_and_requires_a_real_block(app):
    b = app.start_tutorial()
    b.arena.props.clear()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == 'shield')
    b.player_pos.update(0, 0)
    b.boss_pos.update(270, 0)
    b.shot_timer = .1
    player_hp = b.player_hp
    app.step(.1)
    assert STAGES[b.stage][3] == 'shield'
    assert any(not p['from_player'] for p in b.projectiles)
    tap(app, pygame.K_q, pygame.KSCAN_Q)
    shield_hp = b.shield_hp
    assert STAGES[b.stage][3] == 'shield' and shield_hp > 0
    for _ in range(35):
        app.step(.1)
        if STAGES[b.stage][3] == 'blink_tap':
            break
    assert STAGES[b.stage][3] == 'blink_tap'
    assert 0 < b.shield_hp < shield_hp
    assert b.player_hp == player_hp


def test_femboy_stage_static_fifteen_until_shot_then_three_second_exit(app):
    b = app.start_tutorial()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == 'ult_attack') - 1
    b._next_stage()
    assert STAGES[b.stage][3] == 'ult_attack'
    assert b.femboy_timer == pytest.approx(15.0)
    b.femboy_timer = .05
    for _ in range(350):
        app.step(.1)
    # До первого выстрела таймер статичен: форма не заканчивается, пока игрок читает.
    assert STAGES[b.stage][3] == 'ult_attack'
    assert b.femboy_timer == pytest.approx(15.0)
    mouse(app, 1)
    # После выстрела таймер переключается на 3 с и идёт обычным отсчётом;
    # этап сам не уходит — игрок выбирает «Далее» или «Попробовать снова».
    assert STAGES[b.stage][3] == 'ult_attack' and b.stage_femboy_shots > 0
    assert 0 < b.femboy_timer <= 3.0
    for _ in range(29):
        app.step(.1)
    assert b.femboy_timer > 0
    app.step(.1)
    assert b.femboy_timer == pytest.approx(0.0, abs=1e-8)
    app.draw()
    app.input.mouse_pos = b.next_btn.rect.center
    mouse(app, 1)
    assert STAGES[b.stage][3] == 'pickup'


def test_next_button_consumes_click_even_when_held_until_release(app):
    b = app.start_tutorial()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == 'info')
    b.projectiles.clear()
    b.player_mana = b.max_player_mana  # иначе регенерация от стартовых 30 замаскирует расход клика
    mana = b.player_mana
    app.input.mouse_pos = b.next_btn.rect.center
    app.input.feed_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=app.input.mouse_pos))
    app.step(.016)
    assert STAGES[b.stage][3] == 'info'
    for _ in range(10):
        app.step(.1)
    assert not any(p['from_player'] for p in b.projectiles)
    assert b.player_mana == mana
    app.input.feed_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=app.input.mouse_pos))
    app.input.begin_frame()
    app.input.mouse_pos = (700, 300)
    app.input.feed_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=app.input.mouse_pos))
    app.step(.016)
    assert any(p['from_player'] for p in b.projectiles)


def test_normal_battle_femboy_duration_is_not_extended(app):
    b = app.start_battle('anya', skip_intro=True)
    b.femboy_timer = .05
    b._update_player(.1, app.input)
    assert b.femboy_timer == 0


def test_practice_attacks_run_real_mechanics_without_progress(app, monkeypatch):
    b = app.start_tutorial()
    b.arena.props.clear()
    b.player_pos.update(0, 0)
    b.boss_pos.update(400, 0)
    saved = copy.deepcopy(app.profile.data)
    hp = b.player_hp
    for action, expected in [('practice_laser', 'eye_lasers'),
                             ('practice_bombs', 'sky_bombs_frag'),
                             ('practice_planes', 'air_raid_hymn')]:
        b.stage = next(i for i, item in enumerate(STAGES) if item[3] == action)
        b.stage_time = 0
        b._demo_next = 0
        app.step(.1)
        if action == 'practice_laser':
            assert b.perf and b.perf['id'] == expected
        elif action == 'practice_bombs':
            assert any(h['kind'] == 'bomb' for h in b.hazards)
        else:
            assert b.planes and b._air_raid_running
        app.draw()
        for _ in range(20): app.step(.1)
        assert b.player_hp == hp and app.profile.data == saved
        b._next_stage()
        assert not b.hazards and not b.planes and b.perf is None
        assert not b._air_raid_running


def test_training_tiktok_freezes_world_and_uses_real_skip_rules(app, monkeypatch):
    import game.game.battle as battle
    monkeypatch.setattr(battle, 'TIKTOK_VIDEO_IDS', ('14',))
    b = app.start_tutorial()
    b.stage = next(i for i, item in enumerate(STAGES) if item[3] == 'practice_video')
    b.stage_time = 0
    original = copy.deepcopy(app.profile.data)
    app.input.mouse_pos = b.video_btn.rect.center
    mouse(app, 1)
    assert b.tiktok and b.tiktok.vid_id == '14' and app.music.paused
    saved_time, saved_position = b.battle_time, b.player_pos.copy()
    tap(app, pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
    assert b.tiktok and not b.paused
    app.input.held_scancodes.add(pygame.KSCAN_D)
    for _ in range(100): app.step(.1)
    app.input.held_scancodes.clear()
    assert b.tiktok and b.battle_time == saved_time and b.player_pos == saved_position
    app.draw()
    # В обучении автоматический отсчёт отключён: Esc сам по себе ничего не открывает.
    assert b.tiktok.tutorial_mode and b.tiktok.elapsed_real == 0.0
    tap(app, pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
    assert b.tiktok is not None and STAGES[b.stage][3] == 'practice_video'
    # Пропуск открывается только реакциями: 20 кликов по +0,5 с срезают все 10 с.
    rect = b.tiktok._reaction_rects(*app.canvas.get_size())[0][1]
    app.input.mouse_pos = rect.center
    for _ in range(20):
        mouse(app, 1)
    assert b.tiktok.reaction_skip_bonus >= 10.0 and b.tiktok.elapsed_real == 0.0
    tap(app, pygame.K_ESCAPE, pygame.KSCAN_ESCAPE)
    assert b.tiktok is None and STAGES[b.stage][3] == 'finish'
    assert not app.music.paused and app.profile.data == original


def test_hints_appear_after_delay_and_follow_stage(app, monkeypatch):
    from game.game import tutorial
    b = app.start_tutorial()
    drawn = []
    original = tutorial.draw_text_lines
    def capture(surf, font, text, *args, **kwargs):
        drawn.append(text)
        return original(surf, font, text, *args, **kwargs)
    monkeypatch.setattr(tutorial, 'draw_text_lines', capture)
    b.stage_time = 11.9
    app.draw()
    assert tutorial.HINTS['move'] not in drawn
    b.stage_time = 12
    app.draw()
    assert tutorial.HINTS['move'] in drawn
    b._next_stage()
    drawn.clear()
    app.draw()
    assert tutorial.HINTS['move'] not in drawn
