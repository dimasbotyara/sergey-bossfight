import copy
import pygame
import pytest

from game.data.achievements import ACHIEVEMENT_DEFS, ACHIEVEMENT_MAP
from game.game.tutorial import STAGES


def test_removed_achievements_do_not_count_or_destroy_old_progress(app):
    old = ('skip_dialogue', 'rude_choice', 'polite_choice', 'museum_20', 'secret_skull')
    for key in old:
        app.profile.data['achievements'][key] = {'unlocked': True, 'progress': 1}
    app.profile.data['achievements']['first_step'] = {'unlocked': True, 'progress': 1}
    assert not set(old) & set(ACHIEVEMENT_MAP)
    assert len(ACHIEVEMENT_DEFS) == 51
    assert app.profile.unlocked_achievements_count() == 1
    app.profile.save()
    app.profile.load()
    assert all(app.profile.is_unlocked(key) for key in old)
    app.scene.dismiss_tutorial()
    app.draw()
    scene = app.open_section('achievements')
    scene.draw(app.canvas)
    assert len(scene.defs) == 51


def test_tutorial_reflection_flies_then_hits_sergey_without_real_damage(app, monkeypatch):
    b = app.start_tutorial()
    b.arena.props.clear()
    b.stage = next(i for i, entry in enumerate(STAGES) if entry[3] == 'slash')
    b.player_pos.update(0, 0); b.boss_pos.update(380, 0)
    monkeypatch.setattr(b, 'mouse_world_pos', lambda: (500, 0))
    p = b._spawn_enemy_proj('orb', 100, 0, 0, 0)
    p['age'] = .5
    app.input.pressed_mouse.add(3)
    app.step(.016)
    assert p in b.projectiles and p['reflected'] and p['vx'] > 0
    assert STAGES[b.stage][3] == 'parry'
    start_x, hp = p['x'], b.boss_hp
    b.shot_timer = 999
    app.step(.05)
    assert p in b.projectiles and p['x'] > start_x
    for _ in range(20):
        app.step(.05)
        if p not in b.projectiles: break
    assert p not in b.projectiles and b.stage_hits > 0
    assert b.boss_hp == hp


def test_training_vlad_button_no_damage_and_health_potion(app):
    b = app.start_tutorial()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == 'pickup') - 1
    b._next_stage()
    b.player_pos.update(b._target_pickup['x'], b._target_pickup['y'])
    app.step(.016)
    assert STAGES[b.stage][3] == 'health_pickup'
    assert b._target_pickup['kind'] == 'heart'
    before = b.player_hp
    b.player_pos.update(b._target_pickup['x'], b._target_pickup['y'])
    app.step(.016)
    assert b.player_hp == before + 20
    app.step(.016)
    assert b.player_hp == before + 20
    assert STAGES[b.stage][3] == 'props'
    for pr in b._props_targets:
        pr.alive = False
    app.step(.016)
    assert STAGES[b.stage][3] == 'vlad'
    app.draw()
    hp, stun = b.boss_hp, b.boss_stun
    # Клик по плашке — это выстрел в ту же сторону, а не вызов: зовут только клавишей V.
    app.input.mouse_pos = b.vlad_badge_rect.center
    app.input.pressed_mouse.add(1); app.input.held_mouse.add(1)
    app.step(.016)
    app.input.held_mouse.discard(1)
    assert b._vlad_active_t == 0 and b._vlad_cd == 0 and STAGES[b.stage][3] == 'vlad'
    app.input.pressed_scancodes.add(pygame.KSCAN_V)
    app.step(.016)
    assert b.boss_hp == hp and b.boss_stun == stun
    assert b._vlad_active_t > 0 and b._vlad_cd > 27
    active, cooldown = b._vlad_active_t, b._vlad_cd
    app.step(.5)
    assert b._vlad_active_t < active and b._vlad_cd < cooldown
    # Этап не отпускает дальше, пока Влад не договорит (blast 5 с):
    assert STAGES[b.stage][3] == 'vlad' and b._vlad_blast_t > 0
    for _ in range(60):
        app.step(.1)
        if STAGES[b.stage][3] == 'info':
            break
    assert b._vlad_blast_t <= 0.0
    assert STAGES[b.stage][3] == 'info'


def test_femboy_sustained_shooting_and_slash_balanced(app):
    b = app.start_battle('anya')
    b.femboy_timer = 16.0
    b.player_mana = 100
    app.input.held_mouse.add(1)
    dealt = 0.0
    # Simulate the full duration, including actual mana regeneration and cooldowns.
    for _ in range(16 * 60):
        b._update_player(1 / 60, app.input)
        dealt += sum(p['dmg'] for p in b.projectiles)
        b.projectiles.clear()
    # Верхняя оценка с одновременными ударами ПКМ: 7 × 44 за 16 секунд.
    assert 1000 <= dealt + 7 * 44 <= 1250
    b.femboy_timer = 16
    b.player_pos.update(0, 0); b.boss_pos.update(90, 0); b.companion_pos.update(-900, 0)
    b.mouse_world_pos = lambda: (500, 0)
    b.slash_cd = 0
    before = b.boss_hp
    assert b.do_slash()
    assert b.boss_hp == pytest.approx(before - 44)
    assert b.slash_cd == pytest.approx(2.5)


def test_game_icon_is_reproducible_and_set_on_startup(monkeypatch, tmp_path):
    from tools.create_icon import create_icon
    from game.app import App
    from game.core.config import asset
    icon = pygame.image.load(str(asset('icon', 'game_icon.png')))
    assert icon.get_size() == (256, 256)
    assert pygame.image.tobytes(icon, 'RGBA') == pygame.image.tobytes(create_icon(), 'RGBA')
    calls = []
    original = pygame.display.set_icon
    def spy(im):
        calls.append(im.get_size())
        return original(im)
    monkeypatch.setattr(pygame.display, 'set_icon', spy)
    app = App(data_dir=tmp_path / 'icon-test', headless=True, initial_scene=None)
    try:
        assert calls == [(256, 256)]
    finally:
        app.quit()
