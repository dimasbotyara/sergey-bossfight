import numpy as np
import pygame
import pytest

from game.audio.sound_bank import CH_REZERO, CH_SALIUT


def test_retry_audio_real_mixer_segments(app):
    sounds = app.sounds
    assert sounds.available
    rate = pygame.mixer.get_init()[0]
    rezero_rel = sounds._clips_rel['rezero']
    original = pygame.sndarray.array(sounds._load_rel(rezero_rel))
    sounds.start_rezero_from_zero()
    rezero = sounds._chan(CH_REZERO).get_sound()
    assert rezero is not None
    actual = pygame.sndarray.array(rezero)
    expected = np.clip(original[:rate * 2].astype(np.float32) * 1.7, -32768, 32767).astype(original.dtype)
    np.testing.assert_array_equal(actual, expected)
    assert rezero.get_length() == pytest.approx(2, abs=.002)
    rel = sounds._meme_paths['saliut-eblany-batia-doma-billy-butcher-i-the-boys']
    source = pygame.sndarray.array(sounds._load_rel(rel))
    sounds.start_saliut_once()
    salute = sounds._chan(CH_SALIUT).get_sound()
    assert salute is not None
    np.testing.assert_array_equal(pygame.sndarray.array(salute), source[round(1.5 * rate):])
    assert salute.get_length() == pytest.approx((len(source) - round(1.5 * rate)) / rate, abs=.002)
    assert sounds._chan(CH_SALIUT).get_volume() > 0


def test_reflection_follows_cursor_during_spin(app, monkeypatch):
    battle = app.start_battle('famsul')
    battle.player_drunk = 80
    battle.player_pos.update(0, 0)
    battle.boss_pos.update(500, 0)
    monkeypatch.setattr(battle, 'mouse_world_pos', lambda: (500, 0))
    for t in (0, .3, .6, .9):
        battle.battle_time = t
        battle.slash_cd = 0
        projectile = battle._spawn_enemy_proj('orb', 60, 0, 0, 0)
        projectile['age'] = .5
        assert battle.do_slash()
        assert projectile['reflected']
        battle.projectiles.clear()


def test_projectiles_travel_farther(app):
    battle = app.start_battle('anya')
    p = battle._spawn_enemy_proj('orb', 0, 0, 100, 0, life=2)
    assert p['life'] == pytest.approx(3)
    battle.player_pos.update(-1000, -1000)
    battle.companion_pos.update(-1000, -1000)
    battle._update_projectiles(2.1)
    assert p in battle.projectiles


def test_trail_and_potion_transparency_on_opaque_background(app, monkeypatch):
    battle = app.start_battle('famsul')
    battle.player_drunk = 80
    battle.camera.setup_surface(app.canvas)
    battle.player_pos.update(0, 0)
    battle.time = 1
    battle._ghost_trail = [(pygame.Vector2(400, 0), 'down', .9)]
    surf = pygame.Surface((1280, 720)); surf.fill((100, 160, 90))
    battle._draw_player(surf)
    gx, gy = battle.camera.world_to_screen_xy(400, 0)
    ghost = app.assets.bob_sprite('down', True, .9)
    assert surf.get_at((gx - ghost.get_width() // 2, gy - 60))[:3] == (100, 160, 90)
    assert app.assets.potion_surf.get_at((0, 0)).a == 0
