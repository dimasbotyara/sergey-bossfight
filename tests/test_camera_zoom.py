from __future__ import annotations

import pygame
import pytest

from game.core.camera import Camera
from game.core.config import MODE_ANYA
from game.core.input_state import InputState
from game.game.day1 import StoryDay1Scene
from game.game.day2 import StoryDay2Scene


def _input_with_shift(scan: int = pygame.KSCAN_LSHIFT) -> InputState:
    inp = InputState()
    inp.held_scancodes.add(scan)
    return inp


def test_camera_shift_zoom_is_smooth_and_survives_surface_setup():
    cam = Camera()
    surf = pygame.Surface((1280, 720))
    cam.setup_surface(surf)
    normal_zoom = cam.zoom
    inp = _input_with_shift()

    for _ in range(20):
        cam.update_zoom(0.05, inp)

    assert cam.zoom == pytest.approx(normal_zoom * 0.5, abs=0.01)
    cam.setup_surface(surf)
    assert cam.zoom == pytest.approx(normal_zoom * 0.5, abs=0.01)

    inp.held_scancodes.clear()
    for _ in range(20):
        cam.update_zoom(0.05, inp)
    assert cam.zoom == pytest.approx(normal_zoom, abs=0.01)


@pytest.mark.parametrize("scan", [pygame.KSCAN_LSHIFT, pygame.KSCAN_RSHIFT])
@pytest.mark.parametrize("scene_type", [StoryDay1Scene, StoryDay2Scene])
def test_shift_zoom_works_in_story_days(app, scene_type, scan):
    scene = scene_type(app)
    inp = _input_with_shift(scan)

    scene.update(0.05, inp)

    assert scene.camera.zoom_factor < 1.0
    scene.camera.setup_surface(pygame.Surface((1280, 720)))
    assert scene.camera.zoom_factor < 1.0
    scene.draw(pygame.Surface((1280, 720)))


def test_shift_zoom_works_in_normal_battle(app):
    battle = app.start_battle(MODE_ANYA, skip_intro=True)
    battle.boss_stun = 10.0
    battle.tiktok_timer = 9999.0
    battle.roulette_auto_timer = 9999.0
    inp = _input_with_shift()

    battle.update(0.05, inp)

    assert battle.camera.zoom_factor < 1.0
    battle.camera.setup_surface(app.canvas)
    assert battle.camera.zoom_factor < 1.0
    battle.draw(app.canvas)
