# -*- coding: utf-8 -*-
"""После сюжетного боя димас на участке СТОИТ, а не шагает на месте.

Флаг `player_moving` оставался в том виде, в котором его застал уход в бой
(в маркер арены игрок шёл пешком). Пока идёт диалог, `update` выходит раньше,
чем пересчитывает флаг, поэтому на участке крутилась анимация ходьбы — хотя
игрок стоит.
"""
from __future__ import annotations

import pygame

from game.data.story_day1 import DAY1_GOALS


def _day1_at_arena(app):
    from game.game.day1 import StoryDay1Scene

    d = StoryDay1Scene(app)
    app.set_scene(d)
    d.done_goals = {t for t, _h in DAY1_GOALS}
    d.goal_index = len(DAY1_GOALS)
    d.held_tool = None
    d._set_phase("arena")
    d.player_pos = pygame.Vector2(d.arena_marker)
    d.camera.center = pygame.Vector2(d.player_pos)
    return d


def test_return_from_story_fight_puts_the_player_in_idle_pose(app):
    d = _day1_at_arena(app)
    d.player_moving = True                 # как будто игрок только что дошёл до арены
    d.player_dir = "up"
    d.on_story_fight_return("win")
    assert d.player_moving is False, "после боя димас продолжает анимацию ходьбы"
    assert d.player_dir == "down", "после боя димас должен спокойно стоять лицом к камере"
    assert d.dialogue.active, "сразу после победы идёт разговор"


def test_idle_pose_survives_the_frames_of_the_post_fight_dialogue(app):
    d = _day1_at_arena(app)
    d.player_moving = True
    d.on_story_fight_return("win")
    for _ in range(30):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)
        assert d.player_moving is False, "анимация ходьбы вернулась во время разговора"


def test_dialogue_always_stops_the_walking_animation(app):
    """Любой разговор — димас стоит (даже если флаг остался с прошлого кадра)."""
    d = _day1_at_arena(app)
    d.player_moving = True
    d._start_dialogue([{"speaker": "Сергей", "text": "Стоять.", "emotes": []}])
    assert d.dialogue.active
    app.step(1.0 / 60.0)
    assert d.player_moving is False


def test_phase_changes_that_take_control_away_stop_the_walk_animation(app):
    d = _day1_at_arena(app)
    for phase in ("sergey", "win", "black"):
        d.player_moving = True
        d._set_phase(phase)
        assert d.player_moving is False, f"в фазе {phase} димас продолжает шагать"
