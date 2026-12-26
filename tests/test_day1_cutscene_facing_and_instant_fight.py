# -*- coding: utf-8 -*-
"""Сюжетка дня 1: катсцена «Сергей подходит к димасу» и мгновенный старт боя.

Две вещи, которые раньше портили впечатление:

1. Во время катсцены (Сергей идёт к игроку и начинается диалог) игрок мог крутить
   димаса курсором — он вертелся во все стороны, хотя по сцене смотрит на Сергея.
   Теперь в фазе `sergey` взгляд жёстко прибит ВНИЗ.
2. После диалога нужно было ещё раз идти на жёлтый маркер в центре арены, чтобы бой
   начался. Теперь договорились — и бой стартует СРАЗУ, с того же места.
   Маркер остался только для повторной попытки после поражения (фаза `arena2`).
"""
from __future__ import annotations

import pygame

from game.data.story_day1 import DAY1_GOALS


def _scene_at_arena(app):
    """Сценка дня 1, у которой огород уже пройден и игрок стоит на арене."""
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


def _run(app, frames: int) -> None:
    for _ in range(frames):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)


def _wait_cutscene(app, d, limit: int = 1200) -> None:
    """Крутим кадры, пока Сергей не дойдёт и не начнётся диалог."""
    for _ in range(limit):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)
        if d.dialogue.active:
            return
    raise AssertionError("Сергей так и не дошёл до игрока — катсцена не началась")


def _finish_dialogue(d, choice: int = 0, limit: int = 600) -> None:
    """Прокликиваем диалог до конца (в конце есть выбор ответа)."""
    for _ in range(limit):
        if not d.dialogue.active:
            return
        if d.dialogue.choice_labels:
            d.dialogue.choose(choice)
        else:
            d.dialogue.advance()
    raise AssertionError("диалог не закрылся")


# ---------------------------------------------------------------------------
# 1. В катсцене игрок смотрит только вниз
# ---------------------------------------------------------------------------
def test_player_faces_down_during_sergey_cutscene(app):
    d = _scene_at_arena(app)
    _run(app, 2)
    assert d.phase == "sergey", "игрок на арене — должна начаться катсцена Сергея"

    _wait_cutscene(app, d)
    assert d.phase == "sergey" and d.dialogue.active

    # Крутим курсором во все стороны, включая верх и бока, — взгляд не меняется.
    for mx, my in ((1240, 20), (40, 700), (640, 30), (1270, 700), (10, 10)):
        app.input.mouse_pos = (mx, my)
        _run(app, 6)
        assert d.player_dir == "down", f"в катсцене димас отвернулся: курсор {(mx, my)} → {d.player_dir}"
        assert d.player_aim.y > 0.9, "взгляд в катсцене должен быть направлен вниз"


def test_after_cutscene_cursor_turns_player_again(app):
    """Как только катсцена закончилась (бой/повтор), поворот за курсором возвращается."""
    d = _scene_at_arena(app)
    _wait_cutscene(app, d)
    _finish_dialogue(d)
    assert app.scene is not d, "после диалога день 1 больше не активная сцена — начался бой"

    # Возврат «на участок» после поражения: фаза arena2, поворот снова живой.
    app.set_scene(d)
    d.on_story_fight_return("lose")
    _run(app, 2)
    app.input.mouse_pos = (1270, 360)
    _run(app, 6)
    assert d.player_dir == "right", f"после катсцены игрок должен снова слушаться курсора, а он {d.player_dir}"


# ---------------------------------------------------------------------------
# 2. Бой начинается сразу после диалога — идти никуда не нужно
# ---------------------------------------------------------------------------
def test_dialogue_end_starts_the_battle_immediately(app):
    d = _scene_at_arena(app)
    _wait_cutscene(app, d)
    pos_at_talk = pygame.Vector2(d.player_pos)
    _finish_dialogue(d)

    from game.game.battle import BattleScene

    assert isinstance(app.scene, BattleScene), "после диалога должен сразу начаться бой"
    assert app.scene.story_mode is True
    assert app.scene.story_day1 is d
    assert pygame.Vector2(d.player_pos) == pos_at_talk, "игрок не должен никуда идти — бой стартует на месте"
    _run(app, 5)
    assert isinstance(app.scene, BattleScene), "бой не должен срываться на первом же кадре"


def test_both_dialogue_choices_lead_to_the_battle(app, make_app):
    for choice in (0, 1):
        a = app if choice == 0 else make_app(initial_scene="menu")
        d = _scene_at_arena(a)
        _wait_cutscene(a, d)
        _finish_dialogue(d, choice=choice)
        from game.game.battle import BattleScene

        assert isinstance(a.scene, BattleScene), f"вариант ответа {choice} не запустил бой"


# ---------------------------------------------------------------------------
# 3. После поражения маркер по-прежнему нужен (повторная попытка)
# ---------------------------------------------------------------------------
def test_defeat_keeps_marker_retry(app):
    d = _scene_at_arena(app)
    _wait_cutscene(app, d)
    _finish_dialogue(d)
    app.set_scene(d)
    d.on_story_fight_return("lose")
    _run(app, 3)
    assert d.phase == "arena2", "после поражения — фаза повторной попытки"
    assert d.player_pos.distance_to(d.fight_marker) > 110.0, "после поражения игрока отодвигают от маркера"

    from game.game.battle import BattleScene

    assert not isinstance(app.scene, BattleScene), "повторный бой не должен начинаться сам"
    d.player_pos = pygame.Vector2(d.fight_marker)
    d.camera.center = pygame.Vector2(d.player_pos)
    _run(app, 3)
    assert isinstance(app.scene, BattleScene), "на маркере повторный бой должен начаться"
