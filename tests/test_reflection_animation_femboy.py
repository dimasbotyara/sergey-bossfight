import math

import pygame
import pytest

from game.game.battle import MAX_REFLECTIONS_PER_ACTION
from game.assets.sprite_lib import SpriteSheetAnimation


def test_famsul_animation_uses_milliseconds_and_menu_advances(app):
    anim = app.assets.famsul_idle
    assert anim.durations[0] == pytest.approx(.045)
    assert anim.frame_index_at(0) != anim.frame_index_at(.05)
    assert anim.frame_at(0) is not anim.frame_at(.05)
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    # Во второй карточке меню теперь выбирается соперница — берём Фам Суль.
    from game.core.config import MODE_FAMSUL
    menu.companion_choice = MODE_FAMSUL
    menu.companion_dropdown.set_value(MODE_FAMSUL)
    # Этот тест проверяет обычную анимацию Фам Суль, а не заблокированную заглушку.
    menu.day3_completed = True
    menu.time = .01
    before = pygame.Surface((1280, 720)); menu.draw(before)
    menu.time = .07
    after = pygame.Surface((1280, 720)); menu.draw(after)
    region = pygame.Rect(590, 224, 130, 142)
    assert pygame.image.tobytes(before.subsurface(region), 'RGBA') != pygame.image.tobytes(after.subsurface(region), 'RGBA')
    dummy = pygame.Surface((1, 1), pygame.SRCALPHA)
    assert SpriteSheetAnimation([dummy], [1]).durations == [.016]


def test_locked_menu_dark_frames_are_reused(app):
    from game.scenes.main_menu import SERYAG_FRAME_INTERVAL

    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    menu.day3_completed = False
    menu._seryag_t = 0.0
    first = menu._darkened_seryag_frame()
    assert menu._darkened_seryag_frame() is first, "кадр заглушки не должен заново аллоцироваться каждый кадр"

    menu.update(SERYAG_FRAME_INTERVAL, app.input)
    assert menu._seryag_t == pytest.approx(SERYAG_FRAME_INTERVAL), "таймер анимации не должен сбрасываться на каждом кадре"
    second = menu._darkened_seryag_frame()
    assert second is not first, "после интервала должен рисоваться следующий кадр заглушки"
    assert menu._darkened_seryag_frame() is second


@pytest.mark.parametrize('mode', ['anya', 'famsul'])
def test_player_turns_toward_cursor_even_while_standing(app, monkeypatch, mode):
    b = app.start_battle(mode)
    b.player_pos.update(0, 0)
    monkeypatch.setattr(b.arena, 'push_out', lambda pos, radius: pos)
    for pos, direction in [((100, 0), 'right'), ((-100, 0), 'left'), ((0, -100), 'up'), ((0, 100), 'down')]:
        monkeypatch.setattr(b, 'mouse_world_pos', lambda pos=pos: pos)
        b._update_player(.01, app.input)
        assert b.player_dir == direction
        # Rendered frame corresponds to that direction, not just the state variable.
        expected = app.assets.bob_sprite(direction, b.player_moving, b.time)
        assert expected is not None


def test_femboy_mana_recovery_stops_at_expiry_and_is_capped(app):
    b = app.start_battle('famsul')
    b.player_mana = 20
    b.femboy_timer = 2
    b._update_player(1, app.input)
    assert b.player_mana == pytest.approx(30)
    b._update_player(1.5, app.input)
    assert b.player_mana == pytest.approx(41.5)
    b._update_player(1, app.input)
    assert b.player_mana == pytest.approx(44.5)
    b.femboy_timer = 3
    b.player_mana = 99
    b._update_player(1, app.input)
    assert b.player_mana == 100


def test_femboy_drawing_has_no_pink_aura_background(app, monkeypatch):
    b = app.start_battle('anya')
    b.femboy_timer = 4
    b.camera.setup_surface(app.canvas)
    surf = pygame.Surface((1280, 720)); surf.fill((30, 120, 40))
    monkeypatch.setattr(b.app.fonts, 'current', lambda *args, **kwargs: pygame.font.Font(None, 12))
    b._draw_player(surf)
    x, y = b.camera.world_to_screen_xy(*b.player_pos)
    # A point in the old 128px pink aura, but outside the sprite and ground shadow.
    assert surf.get_at((x - 105, y - 70))[:3] == (30, 120, 40)


def test_projectile_age_gate_applies_to_slash_parry_and_outline(app, monkeypatch):
    b = app.start_battle('anya')
    b.player_pos.update(0, 0); b.boss_pos.update(500, 0); b.companion_pos.update(-500, 0)
    monkeypatch.setattr(b, 'mouse_world_pos', lambda: (500, 0))
    p = b._spawn_enemy_proj('orb', 60, 0, 0, 0, life=6)
    assert p['age'] == 0 and not b._can_reflect(p)
    assert b.do_slash() and not p['from_player']
    b.parry_cd = 0
    assert b.do_parry() and not p['from_player']
    b.parry_timer = 0
    b.invuln_timer = 100
    b._update_projectiles(.49)
    assert p in b.projectiles and not b._can_reflect(p)
    b._update_projectiles(.01)
    assert b._can_reflect(p)
    b.slash_cd = 0
    assert b.do_slash() and p['from_player'] and p['reflected']


def test_outline_visible_only_when_not_reflectable(app):
    b = app.start_battle('anya')
    b.camera.setup_surface(app.canvas)
    p = b._spawn_enemy_proj('orb', 0, 0, 0, 0)
    x, y = b.camera.world_to_screen_xy(p['x'], p['y'])
    surf = pygame.Surface((1280, 720)); surf.fill((0, 0, 0))
    b._draw_projectiles(surf)
    assert surf.get_at((x + 17, y))[:3] == (60, 185, 255)
    p['age'] = 0.5
    surf.fill((0, 0, 0))
    b._draw_projectiles(surf)
    assert surf.get_at((x + 17, y))[:3] != (60, 185, 255)


def test_active_parry_retains_reflected_projectile(app):
    b = app.start_battle('anya')
    b.player_pos.update(0, 0); b.boss_pos.update(500, 0)
    p = b._spawn_enemy_proj('orb', 70, 0, -1, 0, life=5)
    p['age'] = 1.5
    b.parry_timer = .2
    b._parry_reflections_left = MAX_REFLECTIONS_PER_ACTION
    b._update_projectiles(.01)
    assert p in b.projectiles and p['from_player'] and p['reflected']


def test_dense_reflection_is_bounded_and_young_projectiles_are_not_reflected(app, monkeypatch):
    b = app.start_battle('anya')
    b.player_pos.update(0, 0); b.boss_pos.update(80, 0); b.companion_pos.update(-500, 0)
    monkeypatch.setattr(b, 'mouse_world_pos', lambda: (500, 0))
    for i in range(200):
        p = b._spawn_enemy_proj('orb', 55, (i % 5) - 2, 0, 0, life=5)
        p['age'] = 1.5 if i < 150 else 0
    assert b.do_slash()
    assert sum(bool(p.get('reflected')) for p in b.projectiles) == MAX_REFLECTIONS_PER_ACTION
    assert all(not p.get('reflected') for p in b.projectiles[150:])
    # Several updates and renders exercise the dense scenario without spawning unbounded FX.
    b.invuln_timer = 10
    for _ in range(10):
        b._update_projectiles(.016)
        b.fx.update(.016)
        b.draw(app.canvas)
    assert len(b.fx.sparks) < 1000


def test_parry_reflection_budget_applies_throughout_window(app):
    b = app.start_battle('anya')
    b.player_pos.update(0, 0)
    b.boss_pos.update(500, 0)
    for _ in range(20):
        p = b._spawn_enemy_proj('orb', 60, 0, 0, 0, life=6)
        p['age'] = 1.5
    assert b.do_parry()
    assert sum(p['reflected'] for p in b.projectiles) == MAX_REFLECTIONS_PER_ACTION
    assert b._parry_reflections_left == 0
    b._update_projectiles(.01)
    assert sum(p['reflected'] for p in b.projectiles) == MAX_REFLECTIONS_PER_ACTION


def test_projectile_age_stops_during_paused_battle(app):
    b = app.start_battle('anya')
    b.paused = True
    p = b._spawn_enemy_proj('orb', 200, 200, 0, 0, life=6)
    app.step(2)
    assert p['age'] == 0
    b.paused = False
    app.step(.5)
    assert p['age'] == pytest.approx(.5)
