import random
from pathlib import Path

import pygame
import pytest

from game.audio.sound_bank import CH_VIDEO
from game.game.subtitles import SubtitleRenderer
from game.game.tutorial import STAGES
from game.video_player import VIDEO_IDS, TIKTOK_VIDEO_IDS, VideoOverlay, TIKTOK_SKIP_AFTER


@pytest.mark.parametrize('fem', [False, True])
@pytest.mark.parametrize('sobriety,spread', [(35, 14), (45, 5), (80, 0)])
def test_drunk_shooting_tracks_cursor_and_keeps_spread(app, fem, sobriety, spread):
    b = app.start_battle('famsul')
    b.player_drunk = 100 - sobriety
    b.player_pos.update(0, 0)
    b.rng = random.Random(23)
    b.femboy_timer = 4 if fem else 0
    for i in range(40):
        b.battle_time = .3 * (i % 4)  # rotation must not control shot
        b.shot_cd = 0
        b.player_mana = 100
        b.projectiles.clear()
        assert b.try_shoot_mana((-500, 0))
        p = b.projectiles[1 if fem else 0]  # centre of heart fan
        shot = pygame.Vector2(p['vx'], p['vy'])
        assert shot.x < 0
        angle = pygame.Vector2(-1, 0).angle_to(shot)
        assert abs((angle + 180) % 360 - 180) <= spread + 1e-5


def test_tutorial_femboy_appearance_and_heart_shot(app, monkeypatch):
    b = app.start_tutorial()
    b.stage = next(i for i, item in enumerate(STAGES) if item[3] == 'ult')
    calls = []
    original = app.assets.bob_sprite
    def sprite(direction, moving, t, femboy=False, blood_ratio=None):
        calls.append(femboy)
        return original(direction, moving, t, femboy=femboy, blood_ratio=blood_ratio)
    monkeypatch.setattr(app.assets, 'bob_sprite', sprite)
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, scancode=pygame.KSCAN_F, unicode='f'))
    app.step(.016)
    assert STAGES[b.stage][3] == 'ult_attack' and b.femboy_timer > 0
    assert original('down', False, 0, femboy=True).get_height() > original('down', False, 0, femboy=False).get_height()
    app.draw()
    assert True in calls
    assert b.femboy_timer > 0
    # Ability must remain available even if the player takes a long time to read.
    b.femboy_timer = .001
    app.step(.1)
    assert b.femboy_timer > 0
    b.shot_cd = 0
    assert b.try_shoot_mana((500, 0))
    assert [p['kind'] for p in b.projectiles[-3:]] == ['heart'] * 3
    # После выстрела таймер переключился на 3 с; этап уходит только по кнопке «Далее».
    assert 0 < b.femboy_timer <= 3.0
    for _ in range(12): app.step(.1)
    assert STAGES[b.stage][3] == 'ult_attack' and b.femboy_timer > 0
    app.draw()
    app.input.mouse_pos = b.next_btn.rect.center
    app.input.pressed_mouse.add(1); app.input.held_mouse.add(1)
    app.step(.016)
    app.input.held_mouse.discard(1); app.input.begin_frame()
    assert STAGES[b.stage][3] == 'pickup' and b.femboy_timer > 0


def test_tutorial_information_cards_are_explicit_and_do_not_spawn_companions(app):
    b = app.start_tutorial()
    infos = [(i, item) for i, item in enumerate(STAGES) if item[3] == 'info']
    assert any('Влад' in item[0] and '28' in item[1] and item[3] == 'vlad' for item in STAGES)
    assert any('трезвость' in item[1].lower() and 'вода' in item[1].lower() for _, item in infos)
    for i, _ in infos:
        b.stage = i
        app.draw()
        assert b.companion_pos.x > 10000
        app.input.mouse_pos = b.next_btn.rect.center
        app.input.pressed_mouse.add(1)
        app.step(.016)
        assert b.stage == i + 1


def test_video_pool_keeps_vlad_in_cinema_but_never_tiktok(app, monkeypatch):
    assert 'vlad_z' in VIDEO_IDS and 'vlad_z' not in TIKTOK_VIDEO_IDS
    assert 'homelander' in VIDEO_IDS and 'homelander' not in TIKTOK_VIDEO_IDS
    b = app.start_battle('anya')
    seen = []
    original = b.rng.choices
    def choices(pool, *args, **kwargs):
        if tuple(pool) == TIKTOK_VIDEO_IDS:
            seen.append(tuple(pool))
        return original(pool, *args, **kwargs)
    monkeypatch.setattr(b.rng, 'choices', choices)
    for _ in range(16):
        overlay = b.trigger_tiktok(force=True)
        assert overlay.stream.vid_id != 'vlad_z'
        overlay.close('test')
        b.tiktok = None
    assert len(seen) == 16


@pytest.mark.parametrize('method', ['key', 'mouse'])
def test_skip_is_available_after_ten_seconds(app, method):
    assert TIKTOK_SKIP_AFTER == 10
    overlay = VideoOverlay(app, '14', mode='tiktok')
    overlay.elapsed_real = 9.9
    def press():
        app.input.clear_all()
        if method == 'key': app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
        else:
            app.input.mouse_pos = overlay._skip_rect(*app.canvas.get_size()).center
            app.input.pressed_mouse.add(1)
    press(); overlay.update(.05, app.input)
    assert not overlay.closed
    press(); overlay.update(.06, app.input)
    assert overlay.closed


def test_vlad_quieter_and_respects_volume_with_real_mixer(app, monkeypatch):
    assert app.sounds.available
    app.settings.set('master_volume', 1)
    app.settings.set('video_volume', 1)
    sounds = app.sounds
    sounds.play_video_audio('audio/vlad_z.ogg', loud=True)
    assert sounds._chan(CH_VIDEO).get_sound() is not None
    assert sounds._chan(CH_VIDEO).get_volume() == pytest.approx(.4, abs=.02)
    b = app.start_battle('anya')
    b.trigger_vlad_voice(loud=True)
    assert sounds._chan(CH_VIDEO).get_volume() == pytest.approx(.4, abs=.02)
    app.settings.set('master_volume', 0)
    sounds.play_video_audio('audio/vlad_z.ogg', loud=True)
    assert sounds._chan(CH_VIDEO).get_volume() == 0


def test_subtitle_font_is_fira_code_and_supports_cyrillic(app, monkeypatch):
    sr = SubtitleRenderer(app.fonts, app.settings)
    from game.core.pixel_font import load_font
    loaded = []
    def recording_font(path, size):
        loaded.append(str(path))
        return load_font(path, size)
    monkeypatch.setattr('game.game.subtitles.load_font', recording_font)
    font = sr._font_for(22)
    assert loaded
    loaded_path = Path(loaded[-1])
    assert loaded_path.name == 'FiraCode-Medium.ttf' and loaded_path.parent.name == 'fira-code'
    assert all(metric is not None for metric in font.metrics('Сергей Ёж Fira Code'))
    assert sr._font_for(22) is font
    # If the asset is missing, rendering still works with the interface fallback.
    monkeypatch.setattr('game.game.subtitles.asset', lambda *args: app.data_dir / 'missing.ttf')
    sr._font_cache.clear()
    assert sr._font_for(22) is app.fonts.get('pixeloid', 22)
