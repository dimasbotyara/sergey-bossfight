import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.game.death_timing import retry_timeline


def test_death_exit_does_not_pause_menu_music(app):
    battle = app.start_battle(MODE_ANYA)
    battle._enter_death()
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    app.step(1 / 60)
    assert app.scene.name == "main_menu"
    assert app.music.current_track == "menu"
    assert not app.music.paused


def test_russian_and_latin_okak(app):
    scene = app.scene
    for scans in ((pygame.KSCAN_J, pygame.KSCAN_R, pygame.KSCAN_F, pygame.KSCAN_R, pygame.KSCAN_RIGHTBRACKET),
                  (pygame.KSCAN_O, pygame.KSCAN_K, pygame.KSCAN_A, pygame.KSCAN_K, pygame.KSCAN_RIGHTBRACKET)):
        for sc in scans:
            app.input.key_presses = [(0, sc, "")]
            scene._check_okak_typing(app.input)
        assert scene.okak_banner_t > 0
        scene.okak_banner_t = 0


def test_retry_timing_and_sprites(app):
    tl = retry_timeline(True)
    assert tl["saliut_at"] == tl["rezero_at"] == 0.0
    assert tl["saliut_source_start"] == 1.5
    battle = app.start_battle(MODE_FAMSUL)
    battle._enter_death()
    battle.press_retry()
    assert battle.retry_tl["saliut_at"] == 0
    assert app.assets.potion_surf.get_at((0, 0)).a == 0
    assert all(s.get_at((0, 0)).a == 0 for s in app.assets.emotes.values())


def test_tiktok_cannot_be_skipped_before_10_seconds(app):
    battle = app.start_battle(MODE_ANYA)
    overlay = battle.trigger_tiktok(force=True)
    assert overlay.effective_limit_time() == pytest.approx(overlay.stream.effective_end)
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    overlay.update(0.1, app.input)
    assert not overlay.closed


def test_config_uses_xdg_config_not_data(monkeypatch, tmp_path):
    from game.core import config
    # XDG — Linux-ветка. На Windows приложение намеренно использует APPDATA,
    # поэтому платформа теста не должна менять проверяемый сценарий.
    monkeypatch.setattr(config.sys, "platform", "linux")
    monkeypatch.delenv("SERGEY_BOSSFIGHT_DATA_DIR", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert config.get_config_dir() == tmp_path / "sergey-bossfight"

@pytest.mark.parametrize("attack", ["crossfire", "split_fan"])
def test_new_attacks_telegraph_and_fire_three_volleys(app, attack):
    battle = app.start_battle(MODE_ANYA)
    assert battle.trigger_attack(attack)
    assert attack in app.profile.data["discovered_attacks"]
    battle._tick_performance(0.9)
    assert not battle.projectiles
    battle._tick_performance(0.11)
    first = len(battle.projectiles)
    assert first > 0
    battle._tick_performance(0.6)
    battle._tick_performance(0.6)
    assert battle.perf["bursts_done"] == 3
    assert len(battle.projectiles) == first * 3


def test_health_potion_spawns_and_heals(app):
    battle = app.start_battle(MODE_ANYA)
    assert {p["kind"] for p in battle.pickups} == {"heart", "potion"}
    battle.player_hp = 50
    battle.pickups = [{"kind": "heart", "x": battle.player_pos.x,
                       "y": battle.player_pos.y, "t": 0}]
    battle._update_pickups(0)
    assert battle.player_hp == 70
    assert app.assets.health_potion_surf.get_at((0, 0)).a == 0
    assert app.assets.health_potion_surf.get_at((13, 22)) != app.assets.potion_surf.get_at((13, 22))


def test_transparent_art_composites_without_black_backdrop(app):
    # Test actual SDL blits, not just file alpha, including scaling and rotation.
    bg = (37, 153, 82)
    for source in (app.assets.emote_surf("wink", 2), app.assets.potion_surf,
                   app.assets.health_potion_surf):
        image = pygame.transform.rotate(pygame.transform.scale(source, (80, 80)), 21)
        image.set_alpha(180)
        surface = pygame.Surface(image.get_size())
        surface.fill(bg)
        surface.blit(image, (0, 0))
        for y in range(image.get_height()):
            for x in range(image.get_width()):
                if image.get_at((x, y)).a == 0:
                    assert tuple(surface.get_at((x, y)))[:3] == bg
        assert any(tuple(surface.get_at((x, y)))[:3] != bg
                   for x in range(25, 55) for y in range(25, 55))


def test_retry_starts_both_sounds_immediately_and_returns_to_fight(app):
    battle = app.start_battle(MODE_ANYA)
    battle._enter_death()
    battle.press_retry()
    assert battle.retry_saliut_started and battle.retry_rezero_started
    assert app.session.saliut_play_count == 1
    for _ in range(220):
        app.step(1 / 60)
    assert battle.state == "fight"
    assert app.session.saliut_play_count == 1


def test_vlad_always_uses_z_for_six_seconds(app, monkeypatch):
    battle = app.start_battle(MODE_ANYA)
    calls = []
    monkeypatch.setattr(app.sounds, "play_video_audio", lambda path, **kw: calls.append((path, kw)))
    assert battle.trigger_vlad_voice(loud=False)
    assert calls and calls[0][0].endswith("vlad_z.ogg")
    assert calls[0][1]["max_ms"] == 6000
    assert "Влад" not in battle.bubbles


def test_music_audio_clock_uses_playback_position(app, monkeypatch):
    director = app.music
    director.use_audio_clock = True
    director._audio_start_offset = 72.0
    director.playing = True
    director.paused = False
    monkeypatch.setattr(pygame.mixer.music, "get_pos", lambda: 4567)
    director.update(0.016)
    assert director.song_time == pytest.approx(76.567)
    director.paused = True
    director.update(20.0)
    assert director.song_time == pytest.approx(76.567)


def test_white_and_vhs_hide_emote_layers_and_custom_cursor(app, monkeypatch):
    battle = app.start_battle(MODE_ANYA)
    calls = []
    monkeypatch.setattr(app.emote_sys, "draw", lambda *a, **k: calls.append("emote"))
    monkeypatch.setattr(app.cursor_ctrl, "draw", lambda *a, **k: calls.append("cursor"))
    battle._enter_death()
    battle.death_t = 1.5
    app.draw()
    assert not calls
    battle.press_retry()
    battle.retry_t = 1.0
    app.draw()
    assert not calls
