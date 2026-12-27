# -*- coding: utf-8 -*-
"""День 1: промежуточные шаги сюжета (подбор предметов и т.п.) со стрелочкой.

Раньше цели были «крупными»: «Взять инструменты», «Вскопать грядки», «Полить растения»,
и стрелка вела сразу к грядке/тазику — хотя без инструмента в руках E там только пищит.
Теперь у каждой цели есть ПРОМЕЖУТОЧНЫЕ шаги (`StoryDay1Scene._current_task`):
сходить в сарай → взять инструмент → вскопать → взять ведро → набрать воды → полить → арена.
Стрелка и подписи ведут на конкретный предмет текущего шага.
"""
from __future__ import annotations

import pygame

from game.game.house import basin_rect, bed_rects, shed_rect
from game.ui.widgets import current_theme
from tests.helpers import capture_draw_calls, capture_rendered_texts


def _scene(app):
    from game.game.day1 import StoryDay1Scene

    d = StoryDay1Scene(app)
    app.set_scene(d)
    return d


def _tools_out_of_shed(d) -> None:
    """Эмулируем автопилот сарая: димас вынес инструменты и разложил их на земле."""
    for t in d.ground_tools:
        t["taken"] = False


def _task(d) -> dict:
    task = d._current_task()
    assert task is not None, "у активной цели должен быть текущий шаг"
    return task


# ---------------------------------------------------------------------------
# Шаг 1: сарай → шаг 2: подбор инструмента
# ---------------------------------------------------------------------------
def test_first_step_sends_the_player_to_the_shed(app):
    d = _scene(app)
    task = _task(d)
    assert d._current_goal() == "tools"
    assert task["key"] == "shed"
    assert (task["step"], task["steps"]) == (1, 2)
    shed = shed_rect()
    assert tuple(task["pos"]) == (float(shed.centerx), float(shed.bottom)), "стрелка должна вести к двери сарая"
    assert task["label"] == "Сарай"


def test_after_the_shed_the_step_is_picking_up_a_tool(app):
    d = _scene(app)
    _tools_out_of_shed(d)
    task = _task(d)
    assert d._current_goal() == "tools", "цель закрывается подбором, а не самим походом в сарай"
    assert task["key"] == "pick"
    assert (task["step"], task["steps"]) == (2, 2)
    tool_positions = {tuple(t["pos"]) for t in d.ground_tools}
    assert tuple(task["pos"]) in tool_positions, "стрелка должна указывать на инструмент на земле"
    assert task["label"] in ("Лопата", "Мотыга", "Ведро")


def test_shed_autopilot_does_not_complete_the_goal_by_itself(app):
    d = _scene(app)
    d._set_phase("shed")
    d._shed_step = 3
    d._shed_t = 1.0
    d._update_shed(0.1)
    assert d.phase == "farm"
    assert all(not t["taken"] for t in d.ground_tools), "инструменты должны лечь на землю"
    assert d._current_goal() == "tools", "цель ещё не выполнена — сначала подбери инструмент"
    assert _task(d)["key"] == "pick"


def test_picking_a_tool_completes_the_tools_goal(app):
    d = _scene(app)
    _tools_out_of_shed(d)
    shovel = next(t for t in d.ground_tools if t["id"] == "shovel")
    d.player_pos = pygame.Vector2(shovel["pos"])
    d._interact()
    assert d.held_tool == "shovel"
    assert d._current_goal() == "beds"
    assert "tools" in d.done_goals
    assert _task(d)["key"] == "dig"


# ---------------------------------------------------------------------------
# Грядки: без инструмента стрелка ведёт к инструменту
# ---------------------------------------------------------------------------
def test_empty_handed_bed_step_points_to_a_digging_tool(app):
    d = _scene(app)
    _tools_out_of_shed(d)
    d.done_goals.add("tools")
    d.goal_index = 1                      # цель «вскопать грядки»
    task = _task(d)
    assert d.held_tool is None
    assert task["key"] == "pick_tool"
    digging = {tuple(t["pos"]) for t in d.ground_tools if t["id"] in ("shovel", "hoe")}
    assert tuple(task["pos"]) in digging, "стрелка должна вести к лопате или мотыге"


def test_bed_step_counts_dug_beds_and_points_to_the_next_one(app):
    d = _scene(app)
    _tools_out_of_shed(d)
    d.done_goals.add("tools")
    d.goal_index = 1
    d.held_tool = "shovel"
    task = _task(d)
    assert task["key"] == "dig"
    assert "0/" in task["hint"], f"в подсказке должен быть счётчик, а есть {task['hint']!r}"
    d.dug.update({0, 1})
    task = _task(d)
    assert "2/" in task["hint"]
    beds = bed_rects()
    assert tuple(task["pos"]) in {(b.centerx, b.centery) for b in beds}, "стрелка ведёт к грядке"


# ---------------------------------------------------------------------------
# Полив: ведро → тазик → грядки
# ---------------------------------------------------------------------------
def test_water_goal_goes_bucket_then_basin_then_beds(app):
    d = _scene(app)
    _tools_out_of_shed(d)
    d.done_goals.update({"tools", "beds"})
    d.goal_index = 2                       # цель «полить растения»
    d.dug.update(range(len(bed_rects())))

    d.held_tool = "hoe"                    # в руке не ведро
    task = _task(d)
    bucket = next(t for t in d.ground_tools if t["id"] == "bucket")
    assert task["key"] == "pick_bucket"
    assert (task["step"], task["steps"]) == (1, 3)
    assert tuple(task["pos"]) == tuple(bucket["pos"])

    d.held_tool = "bucket"                 # ведро в руках, но пустое
    d.water_charges = 0
    task = _task(d)
    basin = basin_rect()
    assert task["key"] == "fill"
    assert (task["step"], task["steps"]) == (2, 3)
    assert tuple(task["pos"]) == (float(basin.centerx), float(basin.centery))

    d.water_charges = 2                    # набрали воды
    task = _task(d)
    assert task["key"] == "water"
    assert (task["step"], task["steps"]) == (3, 3)
    assert tuple(task["pos"]) in {(b.centerx, b.centery) for b in bed_rects()}


def test_arena_step_keeps_the_marker(app):
    d = _scene(app)
    d.done_goals.update({"tools", "beds", "water"})
    d.goal_index = 3
    task = _task(d)
    assert task["key"] == "arena"
    assert tuple(task["pos"]) == tuple(d.arena_marker)
    d.held_tool = "shovel"
    assert "G" in _task(d)["hint"], "с предметом в руках надо подсказать положить его (G)"


# ---------------------------------------------------------------------------
# Что реально видит игрок
# ---------------------------------------------------------------------------
def test_quest_panel_shows_the_intermediate_step(app):
    d = _scene(app)
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    with capture_rendered_texts() as seen:
        d._draw_goals(surf, th, app.fonts)
    joined = " | ".join(seen)
    assert "ЗАДАНИЯ" in joined
    assert "шаг 1/2" in joined, f"в панели нет номера шага: {joined}"
    assert "Сходи в сарай" in joined, f"в панели нет текущего шага: {joined}"


def test_bottom_hint_bar_repeats_the_step_hint(app):
    d = _scene(app)
    assert d._hint_bar_text() == _task(d)["hint"], "в нижней строке должна быть подсказка текущего шага"
    # И после перехода к арене строка снова говорит про маркер:
    d.done_goals.update({"tools", "beds", "water"})
    d.goal_index = 3
    d._set_phase("arena")
    assert "арену" in (d._hint_bar_text() or "")


def test_arena_goal_says_follow_the_marker_and_enjoy_the_day(app):
    """Цель арены: «Подойти на арену на жёлтый маркер и наслаждаться спокойным днём»."""
    from game.game.day1 import StoryDay1Scene

    expected = "Подойти на арену на жёлтый маркер и наслаждаться спокойным днём"
    assert StoryDay1Scene.ARENA_GOAL_HINT == expected
    d = _scene(app)
    d.done_goals.update({"tools", "beds", "water"})
    d.goal_index = 3
    d._set_phase("arena")
    assert _task(d)["hint"] == expected, "подсказка шага арены — про маркер и спокойный день"
    assert d._hint_bar_text() == expected, "нижняя строка повторяет ту же подсказку"
    d.held_tool = "shovel"
    assert "G" in _task(d)["hint"], "с предметом в руках по-прежнему просим положить его (G)"
    # В панели заданий длинный текст виден ЦЕЛИКОМ, без многоточия:
    d.held_tool = None
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    with capture_rendered_texts() as seen:
        d._draw_goals(surf, th, app.fonts)
    joined = " ".join(seen)
    assert "наслаждаться" in joined and "днём" in joined, f"в панели нет цели целиком: {joined}"
    assert "…" not in joined, f"панель обрезала текст: {joined}"


def test_arrows_above_tools_only_for_the_current_step(app):
    """▼ над предметами: на шаге «возьми инструмент» — над всеми, на шаге «возьми ведро» — только над ведром."""
    d = _scene(app)
    _tools_out_of_shed(d)
    surf = pygame.Surface((1280, 720))

    with capture_draw_calls() as calls:
        d._draw_ground_tools(surf)
    assert sum(1 for text, _pos in calls if text == "▼") == 3, "на шаге подбора стрелки должны быть над всеми инструментами"

    d.done_goals.update({"tools", "beds"})
    d.goal_index = 2
    d.held_tool = "hoe"
    with capture_draw_calls() as calls:
        d._draw_ground_tools(surf)
    arrows = [pos for text, pos in calls if text == "▼"]
    assert len(arrows) == 1, f"на шаге «возьми ведро» лишние стрелки: {arrows}"
    bucket = next(t for t in d.ground_tools if t["id"] == "bucket")
    d.camera.center = pygame.Vector2(bucket["pos"])
    surf2 = pygame.Surface((1280, 720))
    with capture_draw_calls() as calls:
        d._draw_ground_tools(surf2)
    arrows = [pos for text, pos in calls if text == "▼"]
    bx, by = d.camera.world_to_screen_xy(bucket["pos"].x, bucket["pos"].y)
    assert len(arrows) == 1 and abs(arrows[0][0] - bx) < 2.0, "стрелка должна стоять ровно над ведром"


def test_day1_ending_keeps_weak_sergey(app, monkeypatch):
    """После боя концовка Дня 1 — Сергей остаётся СЛАБЫМ (weak): сильная форма
    появляется только в лесу от Святого Сахура, а не здесь."""
    import game.game.day1 as day1_mod

    def _boom(a, stem="areyouserious"):
        raise AssertionError("День 1 не должен рисовать сильный стикер Сергея")

    monkeypatch.setattr(day1_mod, "strong_sergey_surface", _boom, raising=False)

    class _StubSprites:
        calls = 0

        def sprite(self, direction, moving, t):
            self.calls += 1
            return pygame.Surface((28, 56), pygame.SRCALPHA)

    d = _scene(app)
    stub = _StubSprites()
    d.sergey_sprites = stub
    d.on_story_fight_return("win")  # концовка: победный диалог
    dlg = d.dialogue
    dlg.line_index = len(dlg.script) - 1
    dlg._enter_line()
    dlg.visible_chars = float(dlg.current_full_len)  # последняя реплика
    surf = pygame.Surface((1280, 720))
    d._draw_sergey(surf, d.camera, 1.0)
    d._set_phase("black")
    d._draw_sergey(surf, d.camera, 1.0)
    assert stub.calls == 2, "в концовке Дня 1 Сергей рисуется только weak-спрайтом"
