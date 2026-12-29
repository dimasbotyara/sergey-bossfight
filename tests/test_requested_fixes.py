from __future__ import annotations

import json

import pygame
import pytest

from game.core.config import MODE_ANYA
from game.data.achievements import ACHIEVEMENT_MAP
from game.game.day2 import StoryDay2Scene
from game.game.death_timing import DISAPPOINTED_AT
from game.scenes.main_menu import MainMenuScene
from game.scenes.story import StoryDaySelectScene
from game.ui.widgets import fit_font
from tests.helpers import capture_rendered_texts, step


class _Input:
    def __init__(self, *scans):
        self.scans = set(scans)

    def scancode_down(self, scan):
        return scan in self.scans

    def movement_vector(self, bindings):
        return pygame.Vector2()


def _day(app):
    scene = StoryDay2Scene(app, on_done=app.story_day_completed)
    app.set_scene(scene)
    return scene


def _reset_bike(scene, *, pos=(0, 0), vel=(100, -100)):
    scene.phase = "race"
    scene.mounted = True
    scene.ejected = False
    scene.bike_heading = 0.0
    scene.bike_pos.update(*pos)
    scene.bike_vel.update(*vel)
    scene._last_trail_point = None
    scene.bike_trails.clear()


def test_mounted_day2_blocks_pickup_and_accepts_space_only_for_drift(app, monkeypatch):
    scene = _day(app)
    _reset_bike(scene)
    tool = scene.ground_tools[0]
    tool["taken"] = False
    scene.player_pos.update(tool["pos"])
    scene.held_tool = "bucket"

    scene._interact()
    scene._drop_held()
    assert not tool["taken"]
    assert scene.held_tool == "bucket"
    assert scene._prompt_state() is None

    # Не даём столкновениям мешать сравнению именно сцепления.
    monkeypatch.setattr(scene, "_collide", lambda *args, **kwargs: False)

    def lateral_with(scan=None):
        _reset_bike(scene)
        scans = () if scan is None else (scan,)
        scene._update_bike(0.1, _Input(*scans))
        return scene.bike_vel.x

    normal = lateral_with()
    assert normal < 100.0
    assert lateral_with(pygame.KSCAN_SPACE) > normal
    # Shift теперь отдаёт камеру, а не включает занос питбайка.
    for scan in (pygame.KSCAN_LSHIFT, pygame.KSCAN_RSHIFT):
        assert lateral_with(scan) == pytest.approx(normal), scan


def test_day2_ground_interactions_return_after_ejection(app):
    scene = _day(app)
    scene.phase = "race"
    scene.mounted = False
    scene.ejected = True
    scene.bike_pos.update(0, 0)
    tool = scene.ground_tools[0]
    tool["taken"] = True
    scene.player_pos.update(tool["pos"])
    scene.held_tool = "bucket"
    scene.held_crops = []

    scene._interact()
    scene._drop_held()
    assert scene.held_tool == "bucket"
    assert tool["taken"] is True
    assert scene._prompt_state() is None

    # После завершения анимации вылета димас снова может взять и положить ведро.
    scene.ejected = False
    scene.held_tool = None
    tool["taken"] = False
    scene._interact()
    assert scene.held_tool == "bucket"
    assert tool["taken"] is True
    scene._drop_held()
    assert scene.held_tool is None
    assert tool["taken"] is False


def test_day2_wheel_trails_are_continuous_and_visible(app):
    scene = _day(app)
    _reset_bike(scene, vel=(0, -100))
    scene._record_bike_trail(pygame.Vector2(0, 0), pygame.Vector2(0, -20), drift=False, speed=100)
    scene._record_bike_trail(pygame.Vector2(0, -20), pygame.Vector2(0, -40), drift=True, speed=100)
    assert len(scene.bike_trails) == 4
    assert scene.bike_trails[2]["a"].distance_to(scene.bike_trails[0]["b"]) < 0.01

    surface = pygame.Surface((1280, 720), pygame.SRCALPHA)
    scene.camera.center.update(0, -56)
    scene.camera.setup_surface(surface)
    scene._draw_bike_trails(surface, scene.camera, 1.0)
    assert any(surface.get_at((x, y)).a > 0
               for x in range(600, 681) for y in range(300, 421))


def test_day2_trail_render_culls_offscreen_segments(app, monkeypatch):
    """После финиша следы остаются, но за экраном не должны тратить кадр."""
    scene = _day(app)
    surface = pygame.Surface((1280, 720))
    scene.camera.center.update(0, 0)
    scene.camera.setup_surface(surface)
    scene.bike_trails = [
        {"a": pygame.Vector2(0, 0), "b": pygame.Vector2(20, 20), "drift": False},
        {"a": pygame.Vector2(10000, 10000), "b": pygame.Vector2(10020, 10020), "drift": False},
        {"a": pygame.Vector2(-10000, -10000), "b": pygame.Vector2(-10020, -10020), "drift": True},
    ]
    projected = []
    original = scene.camera.world_to_screen_xy

    def counted(x, y):
        projected.append((x, y))
        return original(x, y)

    monkeypatch.setattr(scene.camera, "world_to_screen_xy", counted)
    scene._draw_bike_trails(surface, scene.camera, 1.0)
    assert projected == [(0, 0), (20, 20)], "offscreen trails должны отсекаться до проекции"

    projected.clear()
    scene.bike_trails = scene.bike_trails[1:]
    scene._draw_bike_trails(surface, scene.camera, 1.0)
    assert projected == [], "если следов в кадре нет, не нужно проецировать их координаты"


def test_gazyava_subtitles_repeat_with_the_audio_loop(app):
    scene = _day(app)
    renderer = scene.race_subtitles
    duration = app.music.gazyava_duration
    assert duration > 0
    cue = renderer.cues[0]
    clock = (cue.start + cue.end) / 2
    for loop in range(3):
        active = renderer.active_cue(clock + loop * duration)
        assert active is not None
        assert active.key == cue.key
        assert renderer.render_to(pygame.Surface((1280, 720)), clock + loop * duration)


def test_day2_faces_sergey_throughout_dialogue(app):
    scene = _day(app)
    scene._set_phase("sergey")
    scene.player_pos.update(0, 300)
    scene.sergey_pos.update(0, 238)  # Сергей выше димаса: нужен спрайт up.
    scene.player_dir = "down"
    scene.player_aim.update(0, 1)
    scene.dialogue.start([{"who": "sergey", "text": "Тестовый разговор", "mood": "serious"}])

    scene.update(0.01, app.input)
    assert scene.player_dir == "up"
    assert scene.player_aim.y < 0


def test_day2_damage_is_five_times_and_scripted_death_plays_vhs_then_skips_death_screen(app):
    app.settings.set("companion_choice", MODE_ANYA)
    app.settings.set("difficulty", "nightmare")
    app.profile.data["story"] = {"day": 2, "done": [], "completed": [1]}
    scene = _day(app)
    battle = app.start_story_fight(scene, day=2)

    def hit_with_scripted(flag):
        battle.scripted_death = flag
        battle.player_hp = 140.0
        battle.invuln_timer = 0.0
        battle.shield_timer = 0.0
        battle.parry_timer = 0.0
        battle._hurt_player_from_attack(10.0, source="test")
        return 140.0 - battle.player_hp

    normal_damage = hit_with_scripted(False)
    scripted_damage = hit_with_scripted(True)
    assert scripted_damage == pytest.approx(normal_damage * 5.0)
    assert battle._preset()["player_damage_mult"] == 5.0

    battle.player_hp = 1.0
    battle.invuln_timer = 0.0
    battle._hurt_player_from_attack(10.0, source="test")

    # Смертельный удар больше не выходит мгновенно: сначала обычная фаза трупа/VHS.
    assert app.scene is battle
    assert battle.state == "dead"
    assert battle.death_t == 0.0
    assert battle._death_buttons == []
    assert battle._disapp_started is False

    # Под конец VHS экран смерти всё ещё не появляется: ни разочарованной фразы
    # Сергея, ни кнопок retry/меню.
    battle.death_t = DISAPPOINTED_AT - 0.05
    with capture_rendered_texts() as seen_vhs:
        step(app, 2)
    assert app.scene is battle
    assert battle.death_t < DISAPPOINTED_AT
    assert battle._disapp_started is False
    assert battle._death_buttons == []
    assert not any("разочарован" in text.lower() or "Попробовать ещё раз" in text for text in seen_vhs)

    # Как только VHS заканчивается, день завершается автоматически — без экрана смерти.
    step(app, 10)
    assert isinstance(app.scene, StoryDaySelectScene)
    assert 2 in app.profile.data["story"]["completed"]
    assert app.profile.is_unlocked("day2_scripted_death")
    assert battle._death_buttons == []
    assert battle._disapp_started is False

    selected = app.scene
    scene._complete_day()  # Повторный callback не должен завершать день ещё раз.
    assert app.scene is selected


def test_sergey_stun_uses_the_prepared_existing_source(app, monkeypatch):
    manifest = json.loads((app.sounds.audio_dir / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["clips"]["sergey_stun"]
    assert entry["source"] == "stun.mp3"
    assert (app.sounds.audio_dir / entry["file"]).exists()
    assert (app.sounds.audio_dir.parent.parent / "sergey" / "stun.mp3").exists()

    battle = app.start_story_fight(object(), day=2)
    played = []
    monkeypatch.setattr(app.sounds, "play_clip", lambda key, **kwargs: played.append(key))
    battle._apply_stun(1.0, "test")
    battle._apply_stun(1.0, "test")
    assert played == ["sergey_stun"]


def test_difficulty_button_keeps_readable_font_for_long_labels(app):
    menu = MainMenuScene(app)
    button = menu.difficulty_btn
    # Button.draw reserves a 28px icon, a 12px gap and 20px horizontal padding.
    max_width = button.rect.w - 28 - 12 - 20
    for difficulty in ("easy", "hard"):
        app.settings.set("difficulty", difficulty)
        menu._refresh_difficulty_label()
        font = fit_font(app.fonts, button.text, button.font_size, max_width)
        assert font.size(button.text)[0] <= max_width
        assert font.get_height() > 12, button.text


def test_day2_achievement_has_no_old_spoiler_title_and_exact_description():
    achievement = ACHIEVEMENT_MAP["day2_scripted_death"]
    assert achievement["title"] != "Смерть по сценарию"
    assert achievement["desc"] == "Погибнуть в день 2 от усиленного Сергея"
