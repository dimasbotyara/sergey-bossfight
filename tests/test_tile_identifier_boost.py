# -*- coding: utf-8 -*-
"""Улучшения редактора: Ctrl+Z/Y, ряд/колонка одной клавишей, кисть карты,
автоперечитывание JSON, сброс обозначения, фильтр карты, финал на 1078/1078."""
from __future__ import annotations

import json

import pygame
import pytest

import game.tile_identifier as ti
from game.tile_identifier import GRID_COLS, GRID_STEP, TileIdentifierScene


@pytest.fixture
def ident(app, tmp_path, monkeypatch):
    path = tmp_path / "tile_definitions.json"
    monkeypatch.setattr(ti, "DEF_PATH", path)
    return TileIdentifierScene(app), path, app


def _frame(scene, inp) -> None:
    scene.update(1 / 60, inp)
    inp.clear_all()


def _key(inp, key, scancode, uni="") -> None:
    inp.feed_event(pygame.event.Event(pygame.KEYDOWN, {"key": key, "scancode": scancode, "unicode": uni}))


def _mouse_button(inp, button, down=True) -> None:
    typ = pygame.MOUSEBUTTONDOWN if down else pygame.MOUSEBUTTONUP
    inp.feed_event(pygame.event.Event(typ, {"button": button, "pos": inp.mouse_pos}))


def _grid_pos(scene, idx: int):
    gx, gy = scene._grid_origin()
    return (gx + (idx % GRID_COLS) * GRID_STEP + 5, gy + (idx // GRID_COLS) * GRID_STEP + 5)


def test_undo_redo_classify_and_name(ident):
    scene, _path, _app = ident
    scene.cursor = 0
    scene._classify(5)
    assert scene._rec(0)["type"] == "floor"

    assert scene._undo() is True
    assert not scene._is_classified(0)
    assert scene._redo() is True
    assert scene._rec(0)["type"] == "floor"

    scene._set_name("Пол")
    assert scene._name_of(0) == "Пол"
    assert scene._undo() is True
    assert scene._name_of(0) == "" and scene._rec(0)["type"] == "floor"


def test_apply_to_row_and_column(ident):
    scene, _path, _app = ident
    scene.cursor = 2 * GRID_COLS + 3  # ряд 2 (третий), колонка 3
    scene._apply_to_row(3)            # шрифт
    for idx in range(2 * GRID_COLS, 3 * GRID_COLS):
        assert scene._rec(idx)["type"] == "font", idx
    assert (scene._rec(2 * GRID_COLS - 1) or {}).get("type") is None
    assert (scene._rec(3 * GRID_COLS) or {}).get("type") is None

    scene._apply_to_column(5)         # пол — только колонка 3
    assert scene._rec(3)["type"] == "floor"
    assert scene._rec(2 * GRID_COLS + 3)["type"] == "floor"
    assert scene._rec(2 * GRID_COLS + 2)["type"] == "font"  # сосед по ряду не тронут

    assert scene._undo() is True      # откат колонки одним шагом
    assert scene._rec(2 * GRID_COLS + 3)["type"] == "font"


def test_keyboard_shift_digit_ctrlz_and_x_clear(ident):
    scene, _path, app = ident
    inp = app.input
    scene.cursor = 10
    _key(inp, pygame.K_LSHIFT, pygame.KSCAN_LSHIFT)
    _key(inp, pygame.K_2, pygame.KSCAN_2, "2")
    _frame(scene, inp)
    assert all(scene._rec(i)["type"] == "decor_solid" for i in range(GRID_COLS))
    assert scene.brush_cat == 1

    _key(inp, pygame.K_LCTRL, pygame.KSCAN_LCTRL)
    _key(inp, pygame.K_z, pygame.KSCAN_Z, "z")
    _frame(scene, inp)
    assert (scene._rec(10) or {}).get("type") is None  # ряд откатился одним Ctrl+Z

    # X сбрасывает тип, но имя сохраняет:
    scene._ensure(10)["name"] = "Дверь"
    scene._classify(0)
    _key(inp, pygame.K_x, pygame.KSCAN_X, "x")
    _frame(scene, inp)
    assert scene._rec(10)["type"] is None
    assert scene._name_of(10) == "Дверь"


def test_keypad_digit_classifies(ident):
    scene, _path, app = ident
    scene.cursor = 20
    _key(app.input, pygame.K_KP_1, pygame.KSCAN_KP_1)
    _frame(scene, app.input)
    assert scene._rec(20)["type"] == "wall"


def test_grid_brush_right_click_paint_and_shift_erase(ident):
    scene, _path, app = ident
    inp = app.input
    scene.mode = "grid"
    scene.brush_cat = 5  # пол
    inp.mouse_pos = _grid_pos(scene, 300)

    _mouse_button(inp, 3, down=True)
    _frame(scene, inp)
    _mouse_button(inp, 3, down=False)
    _frame(scene, inp)
    assert scene.mode == "grid"  # краска не уводит из карты
    assert scene._rec(300)["type"] == "floor"

    _key(inp, pygame.K_LSHIFT, pygame.KSCAN_LSHIFT)
    _mouse_button(inp, 3, down=True)
    _frame(scene, inp)
    _mouse_button(inp, 3, down=False)
    _frame(scene, inp)
    assert scene._rec(300)["type"] is None  # Shift+ПКМ стёр тип

    _key(inp, pygame.K_u, pygame.KSCAN_U, "u")
    _frame(scene, inp)
    assert scene.grid_unclassified_only is True


def test_auto_reload_external_json_edits(ident):
    scene, path, app = ident
    path.write_text(json.dumps({"tiles": {"7": {"type": "floor", "name": "Трава"}}}, ensure_ascii=False),
                    encoding="utf-8")
    scene.update(0.6, app.input)  # полсекунды — проверка внешнего файла
    app.input.clear_all()
    assert scene._name_of(7) == "Трава"

    path.write_text("{ сломано снаружи, совсем не json и длиннее прежнего......", encoding="utf-8")
    scene.update(0.6, app.input)
    app.input.clear_all()
    assert scene._name_of(7) == "Трава"  # битая внешняя правка данные не снесла


def test_completion_celebration(ident):
    scene, _path, _app = ident
    for i in range(scene.N - 1):
        scene._set_type(i, 5, overwrite_solid=True)
    scene.cursor = scene.N - 1
    scene._classify(5)
    assert scene._celebrated is True
    assert "Все 1078" in scene.message


def test_exit_summary_goes_to_console(ident):
    scene, _path, app = ident
    scene.cursor = 0
    scene._classify(0)
    app.console.lines.clear()
    scene.go_back()
    assert "Идентификатор: разобрано 1/1078" in " ".join(app.console.lines)
    assert app.console.is_open


def test_fit_text_truncates_long_text(ident):
    # Регрессия: прежняя обрезка (info[:-1] + "…") на длинном тексте зацикливалась.
    _scene, _path, app = ident
    font = app.fonts.current(15, bold=True)
    out = ti._fit_text(font, "очень длинное название тайла которое не влезает в строку", 200)
    assert out.endswith("…")
    assert font.size(out)[0] <= 200
    assert ti._fit_text(font, "короткое", 700) == "короткое"
