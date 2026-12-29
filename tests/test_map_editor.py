# -*- coding: utf-8 -*-
"""Секретный редактор карт: модель данных, слои, свободная расстановка, диалоги, превью."""
from __future__ import annotations

import json

import numpy as np
import pygame
import pytest

from game.core.config import ASSETS_DIR, PLAYER_MAX_HP, SPEAKER_ANYA, SPEAKER_SERGEY
from game import map_editor as me


class FakeInp:
    """Минимальная замена game.core.input_state.InputState для прямых вызовов update()."""

    def __init__(self):
        self.mouse_pos = (0, 0)
        self.wheel_y = 0
        self.key_presses: list = []
        self._down: set = set()
        self._pressed: set = set()
        self._mouse_down: set = set()
        self._mouse_pressed: set = set()

    def scancode_down(self, sc):
        return sc in self._down

    def scancode_pressed(self, sc):
        return sc in self._pressed

    def mouse_down(self, b):
        return b in self._mouse_down

    def mouse_pressed(self, b=1):
        return b in self._mouse_pressed

    def esc_pressed(self):
        return False

    def space_pressed(self):
        return pygame.KSCAN_SPACE in self._pressed

    def enter_pressed(self):
        return pygame.KSCAN_RETURN in self._pressed

    def tick(self):
        """Сбрасывает одноразовые события текущего кадра."""
        self._pressed.clear()
        self._mouse_pressed.clear()
        self.key_presses.clear()
        self.wheel_y = 0

    def type_text(self, text):
        for ch in text:
            self.key_presses.append((0, 0, ch))

    def press_key(self, key, sc=0, uni=""):
        self.key_presses.append((key, sc, uni))
        if sc:
            self._pressed.add(sc)


def _step(scene, inp, dt=1 / 60):
    scene.update(dt, inp)
    inp.tick()


def _click(scene, inp, pos, button=1):
    inp.mouse_pos = pos
    inp._mouse_pressed.add(button)
    inp._mouse_down.add(button)
    scene.update(1 / 60, inp)
    inp._mouse_pressed.clear()
    inp._mouse_down.discard(button)
    inp.tick()


@pytest.fixture
def scene(app, tmp_path, monkeypatch):
    monkeypatch.setattr(me, "MAPS_DIR", tmp_path / "maps")
    (tmp_path / "maps").mkdir()
    s = me.MapEditorScene(app)
    s.enter()
    return s


@pytest.fixture
def inp():
    return FakeInp()


# ----------------------------------------------------------------- данные
def test_tile_sheet_has_1078_tiles_and_names_are_stored(scene):
    assert len(scene.tiles) == me.N_TILES == 1078
    scene.map["tile_names"]["5"] = "Дорога"
    assert me.tile_name(scene.map, 5) == "Дорога"
    assert me.tile_name(scene.map, -1) == "пусто"


def test_normalize_v1_map_gets_layer_and_defaults():
    v1 = {"width": 10, "height": 8, "tiles": [[3] * 10 for _ in range(8)], "spawn": {"x": 2, "y": 3}}
    m = me.normalize_map(v1)
    assert m["version"] == 3
    assert len(m["layers"]) == 1 and m["layers"][0]["tiles"][0][0] == 3
    assert m["spawn_hp"] == {"mode": "keep", "value": PLAYER_MAX_HP}
    assert m["start_music"]["file"] == "" and m["triggers"] == [] and m["potions"] == []


def test_normalize_clamps_out_of_range_values():
    data = {"width": 8, "height": 8, "spawn": {"x": 99, "y": -4},
            "potions": [{"kind": "nope", "x": 50, "y": 50}],
            "triggers": [{"type": "dialog", "x": 7, "y": 7, "w": 9, "h": 9, "lines": ["старый формат"]}]}
    m = me.normalize_map(data)
    assert m["spawn"] == {"x": 7, "y": 0}
    assert m["potions"][0]["kind"] == "heart"
    t = m["triggers"][0]
    assert (t["w"], t["h"]) == (1, 1)
    assert t["lines"] == [{"name": "", "portrait": "", "text": "старый формат"}]


def test_save_and_load_roundtrip_v3(scene, tmp_path):
    scene.map["name"] = "Тест"
    scene.map["layers"].append(me.default_layer(40, 23, "Второй"))
    scene.map["layers"][1]["sprites"].append({"tile": 7, "x": 3.5, "y": 2.25, "scale": 1.5, "rot": 30, "solid": True})
    scene.map["collision"][4][4] = 1
    scene.map["potions"].append({"kind": "speed", "x": 2, "y": 2})
    scene.map["navalniy"].append({"x": 1, "y": 1, "asset": "2", "name": "Алексей Навальный"})
    scene.map["triggers"].append(me.make_trigger("dialog", 3, 3, 2, 2))
    scene.map["triggers"][0]["lines"] = [{"name": SPEAKER_SERGEY, "portrait": "x.png", "text": "А"},
                                         {"name": SPEAKER_ANYA, "portrait": "", "text": "Б"}]
    scene.map["spawn_hp"] = {"mode": "fixed", "value": 77}
    scene._do_save("roundtrip")
    raw = json.loads((tmp_path / "maps" / "roundtrip.json").read_text(encoding="utf-8"))
    assert raw["format"] == me.FORMAT_ID and raw["version"] == 3
    scene._do_load("roundtrip.json")
    m = scene.map
    assert m["name"] == "Тест"
    assert len(m["layers"]) == 2 and m["layers"][1]["sprites"][0]["solid"] is True
    assert m["collision"][4][4] == 1
    assert m["spawn_hp"] == {"mode": "fixed", "value": 77}
    assert [l["text"] for l in m["triggers"][0]["lines"]] == ["А", "Б"]


# ----------------------------------------------------------------- камера
@pytest.mark.parametrize("c, expected", [(-50, 0), (10, 10), (9999, 100)])
def test_camera_pinned_to_map_edges(c, expected):
    assert me.clamp_cam(c, 200, 100) == expected


def test_camera_centers_small_maps():
    assert me.clamp_cam(0, 60, 100) == -20


def test_editor_camera_never_shows_past_map(scene):
    scene.resize_map(60, 50)
    scene.tile_px = 24.0
    scene.cam_ox, scene.cam_oy = 10_000, 10_000
    scene._clamp_camera()
    assert scene.cam_ox == pytest.approx(60 * 24 - me.MAP_W)
    assert scene.cam_oy == pytest.approx(50 * 24 - me.VIEW_H)
    scene.cam_ox = scene.cam_oy = -500
    scene._clamp_camera()
    assert scene.cam_ox == 0 and scene.cam_oy == 0


def test_editor_small_map_is_centered_in_view(scene):
    scene.tile_px = 24.0  # 40×23: по высоте меньше окна → центрируется
    scene.cam_ox, scene.cam_oy = 300, 300
    scene._clamp_camera()
    assert scene.cam_ox == 300 or scene.cam_ox == pytest.approx(scene.map["width"] * 24 - me.MAP_W)
    assert scene.cam_oy == pytest.approx((23 * 24 - me.VIEW_H) / 2)


def test_map_max_is_512_and_normalize_keeps_it():
    assert me.MAP_MAX == 512
    m = me.normalize_map({"width": 999, "height": 513, "tiles": [[1]], "spawn": {"x": 0, "y": 0}})
    assert (m["width"], m["height"]) == (512, 512)
    assert len(m["layers"][0]["tiles"]) == 512 and len(m["layers"][0]["tiles"][0]) == 512


def test_resize_map_up_to_512_and_size_buttons(scene):
    scene._inspector_action("map.sz:512x512")
    assert (scene.map["width"], scene.map["height"]) == (512, 512)
    assert len(scene.layers[0]["tiles"]) == 512 and len(scene.layers[0]["tiles"][0]) == 512
    scene._inspector_action("map.w:-10")
    assert scene.map["width"] == 502
    scene._inspector_action("map.h:+10")          # уже максимум — остаётся 512
    assert scene.map["height"] == 512
    scene.resize_map(9999, 1)                      # кламп в [MAP_MIN, MAP_MAX]
    assert (scene.map["width"], scene.map["height"]) == (512, me.MAP_MIN)


def test_grid_visible_at_minimum_zoom_even_without_snap(scene):
    scene.resize_map(120, 90)
    for row in scene.layers[0]["tiles"]:
        for i in range(len(row)):
            row[i] = 16
    scene.tile_px = float(me.MIN_TILE_PX)
    scene.cam_ox = scene.cam_oy = 0.0
    scene._clamp_camera()
    surf = pygame.Surface((me.CANVAS_W, me.CANVAS_H))
    scene.snap = False                             # сетка не связана с привязкой
    scene.show_grid = True
    scene.draw(surf)
    with_grid = pygame.surfarray.array3d(surf.copy())
    scene.show_grid = False
    scene.draw(surf)
    without_grid = pygame.surfarray.array3d(surf.copy())
    assert np.any(with_grid != without_grid)


def test_middle_mouse_pan_moves_by_whole_tiles(scene, inp):
    scene.resize_map(120, 90)
    scene.tile_px = 24.0
    scene.cam_ox = scene.cam_oy = 240.0
    inp.mouse_pos = (me.MAP_X + 300, me.VIEW_Y + 200)
    inp._mouse_down.add(2)                         # СКМ (в pygame средняя кнопка — 2)
    _step(scene, inp)
    assert (scene.cam_ox, scene.cam_oy) == (240.0, 240.0)
    inp.mouse_pos = (me.MAP_X + 365, me.VIEW_Y + 210)   # +65px → 3 тайла, +10px → 0 тайлов
    _step(scene, inp)
    assert scene.cam_ox == pytest.approx(240 - 3 * 24)
    assert scene.cam_oy == pytest.approx(240)
    inp.mouse_pos = (me.MAP_X + 230, me.VIEW_Y + 80)    # −70px → −3 тайла, −120px → −5 тайлов
    _step(scene, inp)
    assert scene.cam_ox == pytest.approx(240 + 3 * 24)
    assert scene.cam_oy == pytest.approx(240 + 5 * 24)
    inp._mouse_down.discard(2)
    _step(scene, inp)
    assert scene._pan_start is None


def test_scrollbars_drag_moves_camera_and_does_not_paint(scene, inp):
    scene.resize_map(200, 150)
    scene.tile_px = 24.0
    scene.cam_ox = scene.cam_oy = 0.0
    bars = scene._scrollbars()
    assert bars["x"] is not None and bars["y"] is not None
    track, thumb = bars["x"]
    cell = scene.tile_at(thumb.center)
    before = scene.layers[0]["tiles"][cell[1]][cell[0]]
    inp.mouse_pos = thumb.center
    inp._mouse_pressed.add(1)
    inp._mouse_down.add(1)
    scene.update(1 / 60, inp)
    inp._mouse_pressed.clear()
    assert scene._scroll_drag is not None and scene._scroll_drag["axis"] == "x"
    assert not scene.painting
    assert scene.layers[0]["tiles"][cell[1]][cell[0]] == before
    inp.mouse_pos = (track.right + 100, thumb.center[1])
    scene.update(1 / 60, inp)
    assert scene.cam_ox == pytest.approx(200 * 24 - me.MAP_W)
    inp._mouse_down.discard(1)
    scene.update(1 / 60, inp)
    inp.tick()
    assert scene._scroll_drag is None


def test_no_scrollbars_when_map_fits_view(scene):
    scene.tile_px = float(me.MIN_TILE_PX)          # 40×23 целиком в окне
    bars = scene._scrollbars()
    assert bars["x"] is None and bars["y"] is None


def test_preview_camera_pinned_at_corner(app):
    p = me.MapPreviewScene(app, me.default_map(60, 50), None)
    p.px, p.py = 0.5, 0.5
    p._snap_camera()
    assert p.cam_x == 0 and p.cam_y == 0
    p.px, p.py = 59.5, 49.5
    p._snap_camera()
    tp = p._tp()
    assert p.cam_x == pytest.approx(60 * tp - me.CANVAS_W)
    assert p.cam_y == pytest.approx(50 * tp - me.CANVAS_H)


# ----------------------------------------------------------------- слои и свободная расстановка
def test_layers_add_hide_lock_and_limit(scene, inp):
    scene._layer_action("layer.add")
    assert len(scene.layers) == 2 and scene.active_layer == 1
    scene._layer_action("layer.vis:1")
    assert scene.layers[1]["visible"] is False
    scene.tool = "pencil"
    scene.cur_tile = 9
    scene._paint_at((2, 2))
    assert scene.layers[1]["tiles"][2][2] == -1  # скрытый слой не рисуется
    scene._layer_action("layer.vis:1")
    scene._layer_action("layer.lock:1")
    scene._paint_at((2, 2))
    assert scene.layers[1]["tiles"][2][2] == -1  # закрытый слой не рисуется
    scene._layer_action("layer.lock:1")
    scene._paint_at((2, 2))
    assert scene.layers[1]["tiles"][2][2] == 9
    for _ in range(me.MAX_LAYERS):
        scene._layer_action("layer.add")
    assert len(scene.layers) == me.MAX_LAYERS


def test_free_placement_puts_sprite_at_fraction(scene):
    scene.snap = False
    scene.cur_tile = 4
    scene.tool = "pencil"
    scene._place_sprite((3.37, 5.81))
    sp = scene._active()["sprites"][-1]
    assert sp["tile"] == 4 and sp["x"] == pytest.approx(3.37) and sp["y"] == pytest.approx(5.81)
    assert scene._active()["tiles"][5][3] == -1  # тайловый слой не тронут


def test_sprite_hit_test_respects_rotation():
    sp = {"tile": 0, "x": 5.0, "y": 5.0, "scale": 2.0, "rot": 0.0, "solid": False}
    assert me._point_in_sprite(sp, 5.9, 5.9)
    assert not me._point_in_sprite(sp, 6.2, 5.0)
    sp["rot"] = 45.0
    assert not me._point_in_sprite(sp, 6.6, 5.0)  # повёрнутый квадрат уже


def test_solid_sprite_blocks_preview_player(app):
    data = me.default_map(12, 12)
    data["layers"][0]["sprites"].append({"tile": 1, "x": 6.0, "y": 6.5, "scale": 1.0, "rot": 0.0, "solid": True})
    p = me.MapPreviewScene(app, data, None)
    p.solid_boxes = me._solid_boxes(data)
    assert p._blocked(6.5, 6.5)
    assert not p._blocked(2.5, 2.5)


def test_normalize_sprite_mirror_fields():
    sp = me.normalize_sprite({"tile": 3, "x": 1, "y": 2}, 10, 10)
    assert sp["flip_x"] is False and sp["flip_y"] is False
    sp2 = me.normalize_sprite({"tile": 3, "x": 1, "y": 2, "mirror_x": True, "flip_y": True}, 10, 10)
    assert sp2["flip_x"] is True and sp2["flip_y"] is True
    m = me.default_map(10, 10)
    m["layers"][0]["sprites"] = [sp2]
    assert '"flip_x": true' in me._dump_map_text(m)


def test_orient_surface_mirrors_and_rotates():
    img = pygame.Surface((16, 16), pygame.SRCALPHA)
    img.fill((0, 0, 255, 255))
    pygame.draw.rect(img, (255, 0, 0, 255), (0, 0, 8, 16))   # левая половина красная
    flipped = me._orient_surface(img, True, False, 0)
    assert flipped.get_at((2, 8))[:3] == (0, 0, 255)
    assert flipped.get_at((13, 8))[:3] == (255, 0, 0)
    rotated = me._orient_surface(img, False, False, 90)
    assert rotated.get_at((8, 2))[:3] == (0, 0, 255)
    assert rotated.get_at((8, 13))[:3] == (255, 0, 0)
    # _draw_sprite применяет зеркало из данных спрайта
    surf = pygame.Surface((16, 16))
    sp = {"tile": 0, "x": 0.5, "y": 0.5, "scale": 1.0, "rot": 0.0, "flip_x": True, "solid": False}
    me._draw_sprite(surf, [img], sp, 16, 0, 0)
    assert surf.get_at((2, 8))[:3] == (0, 0, 255)


def test_brush_transform_placed_sprite_palette_unrotated(scene):
    scene.snap = False
    scene.tool = "pencil"
    scene.cur_tile = 4
    scene._on_button("nrot:+90")
    scene._on_button("nflip:x")
    scene._on_button("nscale:1.25")
    scene._place_sprite((3.5, 4.5))
    sp = scene._active()["sprites"][-1]
    assert sp["rot"] == pytest.approx(90) and sp["flip_x"] is True and sp["flip_y"] is False
    assert sp["scale"] == pytest.approx(1.25)
    # палитра слева НЕ поворачивается: превью тайлов всегда как есть,
    # ориентация применяется к конкретной следующей поставленной клетке
    surf = pygame.Surface((me.CANVAS_W, me.CANVAS_H))
    scene.draw(surf)
    a = pygame.surfarray.array3d(surf.copy())
    scene.new_rot = 0.0
    scene.new_flip_x = False
    scene.draw(surf)
    b = pygame.surfarray.array3d(surf.copy())
    pa = a[me.PALETTE_X:me.PALETTE_X + me.PALETTE_W, me.VIEW_Y:me.CANVAS_H]
    pb = b[me.PALETTE_X:me.PALETTE_X + me.PALETTE_W, me.VIEW_Y:me.CANVAS_H]
    assert not np.any(pa != pb)


def test_paint_cell_orientation_and_eraser(scene):
    scene.snap = True
    scene.tool = "pencil"
    scene.cur_tile = 4
    scene._on_button("nrot:+90")
    scene._on_button("nflip:x")
    scene._paint_at((2, 2))
    L = scene._active()
    assert L["tiles"][2][2] == 4
    assert me._cell_orient(L, 2, 2) == (90.0, True, False)
    assert L["tile_orient"] == {"2,2": [90.0, True, False]}
    # обычная кисть без поворота: записи ориентации нет
    scene._on_button("norient0")
    scene._paint_at((3, 2))
    assert L["tiles"][2][3] == 4 and "3,2" not in L["tile_orient"]
    # ластик стирает и ориентацию клетки
    scene.tool = "eraser"
    scene._paint_at((2, 2))
    assert L["tiles"][2][2] == -1 and "2,2" not in L["tile_orient"]


def test_rect_and_fill_apply_cell_orientation(scene):
    scene.snap = True
    scene.cur_tile = 5
    scene.new_rot = 90.0
    scene.drag = {"kind": "rect", "start": (1, 1), "cur": (2, 2)}
    scene._drag_end((0, 0))
    L = scene._active()
    assert L["tile_orient"] == {"1,1": [90.0, False, False], "2,1": [90.0, False, False],
                                "1,2": [90.0, False, False], "2,2": [90.0, False, False]}
    # заливка другим тайлом без поворота сбрасывает ориентацию области
    scene.tool = "fill"
    scene.new_rot = 0.0
    scene._flood_fill(1, 1, 6)
    assert L["tile_orient"] == {}
    # заливка повёрнутым тайлом пишет ориентацию каждой затронутой клетке
    scene.new_rot = 45.0
    scene.new_flip_y = True
    scene._flood_fill(1, 1, 5)
    assert L["tiles"][2][2] == 5
    assert me._cell_orient(L, 1, 1) == (45.0, False, True)
    assert len(L["tile_orient"]) == 4


def test_select_cell_and_rotate_it(scene):
    scene.snap = True
    scene.tool = "pencil"
    scene.cur_tile = 4
    scene._paint_at((3, 3))
    scene.tool = "select"
    sx, sy = scene.tile_to_screen(3, 3)
    scene._select_press((sx + 2, sy + 2), (3.5, 3.5), 3, 3)
    assert scene.selected == ("cell", 0, 3, 3)
    L = scene._active()
    scene._turn_cell(0, 3, 3, drot=90)
    assert me._cell_orient(L, 3, 3) == (90.0, False, False)
    scene._rotate_cell_key(90)
    assert me._cell_orient(L, 3, 3) == (180.0, False, False)
    scene._inspector_action("cell.flipx")
    assert me._cell_orient(L, 3, 3) == (180.0, True, False)
    scene._inspector_action("cell.rot0")
    assert me._cell_orient(L, 3, 3) == (0.0, False, False)
    assert L["tile_orient"] == {}


def test_tile_orient_normalize_and_dump_roundtrip():
    m = me.default_map(10, 10)
    L = m["layers"][0]
    L["tiles"][1][1] = 4
    me._set_cell_orient(L, 1, 1, 90, True, False)
    assert '"tile_orient"' in me._dump_map_text(m)
    m2 = me.normalize_map(json.loads(me._dump_map_text(m)))
    assert m2["layers"][0]["tile_orient"] == {"1,1": [90.0, True, False]}
    # старая карта без tile_orient загружается как есть
    raw = json.loads(me._dump_map_text(m))
    del raw["layers"][0]["tile_orient"]
    m3 = me.normalize_map(raw)
    assert m3["layers"][0]["tile_orient"] == {}
    # мусорные и вне карты записи отбрасываются, dict-форма читается
    raw["layers"][0]["tile_orient"] = {"99,99": [90, False, False], "x,y": [1, 2],
                                       "0,0": [0, False, False],
                                       "2,2": {"rot": 45, "mirror_x": True}}
    m4 = me.normalize_map(raw)
    assert m4["layers"][0]["tile_orient"] == {"2,2": [45.0, True, False]}


def test_blit_tiles_draws_cell_orientation():
    img = pygame.Surface((16, 16), pygame.SRCALPHA)
    img.fill((0, 0, 255, 255))
    pygame.draw.rect(img, (255, 0, 0, 255), (0, 0, 8, 16))   # левая половина красная
    surf = pygame.Surface((48, 48))
    surf.fill((0, 0, 0))
    me._blit_tiles(surf, [[0, 0]], [img], 16, 0, 0, pygame.Rect(0, 0, 48, 48), 2, 1,
                   orient={"0,0": [90.0, False, False]})
    # клетка (0,0) повёрнута на 90°: красная половина ушла вниз
    assert surf.get_at((8, 12))[:3] == (255, 0, 0)
    assert surf.get_at((8, 3))[:3] == (0, 0, 255)
    # соседняя клетка без ориентации рисуется как есть
    assert surf.get_at((16 + 2, 8))[:3] == (255, 0, 0)
    assert surf.get_at((16 + 13, 8))[:3] == (0, 0, 255)


def test_shop_door_cells_helper(scene):
    scene.map["navalniy"].append({"x": 20, "y": 20, "asset": "1", "name": "Алексей Навальный"})
    L = scene.layers[0]
    L["tiles"][22][25] = 445          # дверь у магазина (радиус 10 от Навального)
    L["tiles"][20][31] = 445          # далеко от Навального — не дверная клетка магазина
    L["tiles"][5][5] = 445            # двери на триггере музыки (вход в магазин)
    L["tiles"][5][6] = 445
    scene.map["triggers"] = [{"type": "music", "x": 5, "y": 5, "w": 2, "h": 1,
                              "once": False, "activate": "enter"}]
    doors = me.shop_door_cells(scene.map)
    assert doors == {(25, 22), (5, 5), (6, 5)}


def test_selected_sprite_rotate_and_mirror_actions(scene):
    scene.snap = False
    scene.cur_tile = 7
    scene._place_sprite((5.5, 5.5))
    scene._select(("sprite", 0, 0))
    sp = scene.layers[0]["sprites"][0]
    scene._sprite_action("spr.flipx")
    assert sp["flip_x"] is True
    scene._sprite_action("spr.rot:45")
    assert sp["rot"] == pytest.approx(45)
    scene._sprite_action("spr.rot:90")
    assert sp["rot"] == pytest.approx(135)
    scene._sprite_action("spr.rot0")
    assert sp["rot"] == 0.0
    scene._sprite_action("spr.flipy")
    assert sp["flip_y"] is True


def test_potion_sprites_are_real_not_circles(app):
    for kind in ("potion", "heart", "poison", "rainbow", "speed", "vlad", "teleport"):
        im = me._potion_image(app, kind, 35)
        assert im is not None and im.get_height() == 35
    surf = pygame.Surface((64, 64))
    me._draw_potion(surf, app, "heart", 32, 32, 64, t=0.0)
    arr = np.array(pygame.surfarray.pixels3d(surf)).reshape(-1, 3)
    assert len(np.unique(arr, axis=0)) > 15   # бутылка с бликами, а не плоский кружок с буквой


def test_preview_matches_game_scale_cursor_and_floaters(app):
    data = me.default_map(60, 50)
    data["potions"] = [{"kind": "heart", "x": 10, "y": 10}]
    data["coins"] = [{"x": 11, "y": 10, "value": 25}]
    data["exit"] = {"x": 55, "y": 45, "w": 3, "h": 3}
    p = me.MapPreviewScene(app, data, None)
    assert p._tp() == 64 and p.tile_px == 64.0          # масштаб настоящей игры
    assert p.debug_overlay is False                     # без отладочной подсветки — как в игре
    inp = FakeInp()
    p._snap_camera()
    sx, sy = int(p.px * 64 - p.cam_x), int(p.py * 64 - p.cam_y)
    inp.mouse_pos = (sx + 300, sy)
    p.update(1 / 60, inp)
    inp.tick()
    assert p.facing == "right"
    inp.mouse_pos = (sx, sy - 300)
    p.update(1 / 60, inp)
    inp.tick()
    assert p.facing == "up"
    # подборы — флоатерами над игроком, как в Дне 3 (без плашек «Сердце»)
    p.hp = 50.0
    p.px, p.py = 10.5, 10.5
    p.update(1 / 60, inp)
    inp.tick()
    assert p.hp == 70.0 and p.floaters and p.floaters[0][0] == "+HP"
    assert all("Сердце" not in t[0] for t in p.toasts)
    p.px, p.py = 11.5, 10.5
    p.update(1 / 60, inp)
    inp.tick()
    assert p.coins == 25 and any(f[0] == "+25" for f in p.floaters)
    # G включает отладочную подсветку; отрисовка в обоих режимах не падает
    inp2 = FakeInp()
    inp2._pressed.add(pygame.KSCAN_G)
    p.update(1 / 60, inp2)
    assert p.debug_overlay is True
    surf = pygame.Surface((me.CANVAS_W, me.CANVAS_H))
    p.draw(surf)
    p.debug_overlay = False
    p.draw(surf)


# ----------------------------------------------------------------- триггеры и диалоги
def test_trigger_defaults_and_type_change_keeps_geometry():
    t = me.make_trigger("dialog", 2, 3, 4, 5)
    assert t["activate"] == "enter" and t["once"] is False
    assert len(t["lines"]) == 2
    tt = dict(t)
    tt["type"] = "teleport"
    me._fill_trigger_defaults(tt)
    assert (tt["x"], tt["y"], tt["w"], tt["h"]) == (2, 3, 4, 5)
    assert "target" in tt


def test_dialog_modal_edits_lines_in_sequence(scene, inp):
    scene.map["triggers"].append(me.make_trigger("dialog", 1, 1, 1, 1))
    scene._select(("trig", 0))
    scene._trig_action("trig.lines")
    modal = scene.modal
    assert isinstance(modal, me._DialogModal)
    modal.lines = []
    modal._action("add")  # добавляет пустую реплику после текущей
    modal.lines = [{"name": "Сергей", "portrait": "", "text": "Один"}]
    modal.cur = 0
    modal._sync()
    modal._action("add")
    assert len(modal.lines) == 2 and modal.cur == 1
    modal.lines[1] = {"name": "Аня", "portrait": "", "text": "Два"}
    modal._sync()
    modal._action("up")  # меняем местами
    assert [l["text"] for l in modal.lines] == ["Два", "Один"]
    modal._action("done")
    assert modal.done
    scene._on_lines(0, modal.result)
    assert [l["name"] for l in scene.map["triggers"][0]["lines"]] == ["Аня", "Сергей"]


def test_dialog_empty_text_lines_are_dropped_on_done(scene):
    modal = me._DialogModal("t", [{"name": "A", "portrait": "", "text": ""},
                                  {"name": "B", "portrait": "", "text": "  Есть  "}], lambda r: None)
    modal._action("done")
    assert modal.result == [{"name": "B", "portrait": "", "text": "Есть"}]


def test_portrait_picker_lists_only_game_portraits(app):
    imgs = me.list_portrait_files()
    assert 15 <= len(imgs) <= 40, "список портретов — только реальные портреты игры, не все картинки"
    assert all((ASSETS_DIR / i).exists() for i in imgs)
    assert any(i.startswith("navalniy/") for i in imgs)
    assert not any(i.startswith("rpgiab") for i in imgs)
    # портрет игрока строится из спрайтов игры, а не из файла
    assert me.portrait_surface(app, me.PLAYER_PORTRAIT) is not None
    assert me.portrait_surface(app, imgs[0]) is not None


def test_preview_dialog_plays_lines_in_sequence(app, inp):
    data = me.default_map(12, 12)
    data["triggers"].append(me.make_trigger("dialog", 5, 5, 2, 2))
    data["triggers"][0]["lines"] = [{"name": "Сергей", "portrait": "", "text": "1"},
                                    {"name": "Аня", "portrait": "", "text": "2"}]
    p = me.MapPreviewScene(app, data, None)
    p.px, p.py = 5.5, 5.5
    _step(p, inp)                       # вход в зону → диалог (контроллер игры)
    assert p.dialog_ctrl.active and p.dialog_ctrl.line_index == 0
    for _ in range(4):                  # Space: сначала дописать текст, потом дальше
        _step(p, inp, dt=2.0)
        inp.press_key(0, pygame.KSCAN_SPACE, " ")
        _step(p, inp, dt=0.0)
        if p.dialog_ctrl.line_index == 1:
            break
    assert p.dialog_ctrl.line_index == 1
    for _ in range(4):
        _step(p, inp, dt=2.0)
        inp.press_key(0, pygame.KSCAN_SPACE, " ")
        _step(p, inp, dt=0.0)
        if not p.dialog_ctrl.active:
            break
    assert not p.dialog_ctrl.active


# ----------------------------------------------------------------- телепорт и HP
def _write_map(maps_dir, name, data):
    (maps_dir / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_teleport_keep_hp_carries_over(app, tmp_path, monkeypatch):
    maps = tmp_path / "maps"
    maps.mkdir()
    monkeypatch.setattr(me, "MAPS_DIR", maps)
    target = me.default_map(10, 10)
    target["spawn_hp"] = {"mode": "keep", "value": PLAYER_MAX_HP}
    _write_map(maps, "b.json", target)
    src = me.default_map(10, 10)
    src["triggers"].append({**me.make_trigger("teleport", 2, 2, 1, 1), "target": "b.json", "tx": 4, "ty": 4})
    p = me.MapPreviewScene(app, src, None)
    p.hp = 55.0
    p.px, p.py = 2.5, 2.5
    p.inside = set()
    assert p._fire(0) is True
    assert p.hp == 55.0 and (p.px, p.py) == (4.5, 4.5)


def test_teleport_full_hp_on_keep_only_when_start(app, tmp_path, monkeypatch):
    maps = tmp_path / "maps"
    maps.mkdir()
    monkeypatch.setattr(me, "MAPS_DIR", maps)
    target = me.default_map(10, 10)
    target["spawn_hp"] = {"mode": "full", "value": PLAYER_MAX_HP}
    _write_map(maps, "c.json", target)
    src = me.default_map(10, 10)
    src["triggers"].append({**me.make_trigger("teleport", 2, 2, 1, 1), "target": "c.json", "tx": 1, "ty": 1})
    p = me.MapPreviewScene(app, src, None)
    p.hp = 30.0
    p._fire(0)
    assert p.hp == PLAYER_MAX_HP


def test_fixed_spawn_hp_sets_value(app):
    data = me.default_map(10, 10)
    data["spawn_hp"] = {"mode": "fixed", "value": 40}
    p = me.MapPreviewScene(app, data, None)
    assert p.hp == 40.0


def test_start_map_without_teleport_gets_full_hp(app):
    data = me.default_map(10, 10)
    data["spawn_hp"] = {"mode": "keep", "value": PLAYER_MAX_HP}
    p = me.MapPreviewScene(app, data, None)
    assert p.hp == PLAYER_MAX_HP


# ----------------------------------------------------------------- зелья
def test_potion_pickup_applies_effect_in_preview(app, inp):
    data = me.default_map(10, 10)
    data["potions"].append({"kind": "heart", "x": 3, "y": 3})
    p = me.MapPreviewScene(app, data, None)
    p.hp = 100.0
    p.px, p.py = 3.5, 3.5
    _step(p, inp)
    assert p.hp == 120.0 and p.picked == {0}


def test_all_seven_potion_kinds_are_known():
    kinds = [k for k, *_ in me.POTION_KINDS]
    assert kinds == ["potion", "heart", "poison", "rainbow", "speed", "vlad", "teleport"]


# ----------------------------------------------------------------- навальный и спавн
def test_navalniy_marker_and_spawn_tools(scene):
    scene.tool = "navalniy"
    scene._map_press((int(scene.tile_to_screen(2, 2)[0]) + 3, int(scene.tile_to_screen(2, 2)[1]) + 3), None)
    assert scene.map["navalniy"][0]["x"] == 2
    assert scene.map["navalniy"] and scene.map["navalniy"][0]["name"] == me.NAVALNIY_NAME
    scene.tool = "spawn"
    scene._map_press((int(scene.tile_to_screen(2, 2)[0]) + 3, int(scene.tile_to_screen(2, 2)[1]) + 3), None)
    assert scene.map["spawn"] == {"x": 2, "y": 2}


def test_navalniy_assets_present():
    imgs = me.load_navalniy()
    assert set(imgs) == {"1", "2", "3"}
    assert all(v is not None for v in imgs.values())
    assert (ASSETS_DIR / "navalniy").exists()


# ----------------------------------------------------------------- размер и undo
def test_resize_keeps_content_and_trims_objects(scene):
    scene.map["layers"][0]["tiles"][5][5] = 3
    scene.map["navalniy"].append({"x": 20, "y": 20, "asset": "1", "name": "x"})
    scene.resize_map(10, 10)
    assert scene.map["width"] == 10 and scene.map["height"] == 10
    assert scene.map["layers"][0]["tiles"][5][5] == 3
    assert scene.map["navalniy"] == []
    scene.resize_map(30, 30)
    assert scene.map["layers"][0]["tiles"][5][5] == 3 and len(scene.map["collision"]) == 30


def test_undo_restores_previous_state(scene):
    scene._snapshot()
    scene.map["name"] = "changed"
    scene.undo()
    assert scene.map["name"] != "changed"


# ----------------------------------------------------------------- интеграция: клики по UI
def test_tool_button_and_trigger_drag_creates_trigger(scene, inp):
    btn = next(b for b in scene.topbuttons if b.get("tool") == "trigger")
    _click(scene, inp, btn["rect"].center)
    assert scene.tool == "trigger"
    x0, y0 = int(scene.tile_to_screen(2, 2)[0]) + 1, int(scene.tile_to_screen(2, 2)[1]) + 1
    inp.mouse_pos = (x0, y0)
    inp._mouse_pressed.add(1)
    inp._mouse_down.add(1)
    scene.update(1 / 60, inp)
    inp._mouse_pressed.clear()
    inp.mouse_pos = (x0 + 3 * 24, y0 + 2 * 24)
    scene.update(1 / 60, inp)
    inp._mouse_down.clear()
    inp.mouse_pos = (x0 + 3 * 24, y0 + 2 * 24)
    scene.update(1 / 60, inp)
    inp.tick()
    assert scene.map["triggers"], "триггер должен создаться после протяжки"
    t = scene.map["triggers"][-1]
    assert t["w"] >= 1 and t["h"] >= 1 and t["type"] == scene.trigger_type


def test_snap_toggle_and_help_do_not_crash(scene, inp):
    inp.press_key(0, pygame.KSCAN_F, "f")
    inp._pressed.add(pygame.KSCAN_F)
    scene.update(1 / 60, inp)
    inp.tick()
    assert scene.snap is False
    inp._pressed.add(pygame.KSCAN_H)
    scene.update(1 / 60, inp)
    inp.tick()
    assert scene.help_open is True


def test_draw_editor_and_preview_do_not_crash(app, scene):
    surf = pygame.Surface((me.CANVAS_W, me.CANVAS_H))
    scene.map["layers"].append(me.default_layer(40, 23, "Над"))
    scene.map["layers"][1]["above"] = True
    scene.map["layers"][1]["sprites"].append({"tile": 2, "x": 4.5, "y": 4.5, "scale": 2.0, "rot": 33.0, "solid": True})
    scene.map["triggers"].append(me.make_trigger("battle", 3, 3, 3, 3))
    scene.map["potions"].append({"kind": "vlad", "x": 1, "y": 1})
    scene.map["navalniy"].append({"x": 2, "y": 2, "asset": "3", "name": "Алексей Навальный"})
    scene.draw(surf)
    scene._draw_help(surf, me.current_theme(app.settings))
    scene.modal = me._DialogModal("t", [], lambda r: None)
    scene.draw(surf)
    p = me.MapPreviewScene(app, scene.map, scene)
    p.draw(surf)


def test_console_help_lists_mapedit_and_it_opens_editor(app):
    c = app.console
    c.execute("help")
    help_text = "\n".join(str(x) for x in c.lines)
    assert "mapedit" in help_text
    c.execute("mapedit")
    assert isinstance(app.scene, me.MapEditorScene)


def test_console_russian_alias_opens_editor(app):
    app.console.execute("редактор")
    assert isinstance(app.scene, me.MapEditorScene)


def test_eraser_area_square_and_circle(scene):
    scene.layers[0]["tiles"] = [[5] * scene.map["width"] for _ in range(scene.map["height"])]
    scene.tool = "eraser"
    scene.area["eraser"] = {"shape": "square", "size": 3}
    cells = scene._area_cells((10, 10), "eraser")
    assert len(cells) == 9
    scene.area["eraser"] = {"shape": "circle", "size": 3}
    assert len(scene._area_cells((10, 10), "eraser")) == 5   # крестик, углы не входят
    scene.area["eraser"] = {"shape": "square", "size": 1}
    scene._paint_at((4, 4))
    assert scene.layers[0]["tiles"][4][4] == -1
    assert scene.layers[0]["tiles"][4][5] == 5


def test_eraser_area_clears_tiles_and_sprites(scene):
    scene.layers[0]["tiles"] = [[7] * scene.map["width"] for _ in range(scene.map["height"])]
    scene.tool = "eraser"
    scene.area["eraser"] = {"shape": "square", "size": 5}
    scene._paint_at((10, 10))
    assert all(scene.layers[0]["tiles"][y][x] == -1 for y in range(8, 13) for x in range(8, 13))
    assert scene.layers[0]["tiles"][7][10] == 7
    scene.snap = False
    scene._active()["sprites"] = [{"tile": 1, "x": 10.2, "y": 10.2, "scale": 1, "rot": 0, "solid": False},
                                  {"tile": 1, "x": 20.5, "y": 20.5, "scale": 1, "rot": 0, "solid": False}]
    scene.area["eraser"] = {"shape": "circle", "size": 3}
    scene._erase_sprites_at((10.5, 10.5))
    assert len(scene._active()["sprites"]) == 1


def test_brush_area_size_applies_to_pencil(scene):
    scene.tool = "pencil"
    scene.cur_tile = 3
    scene.area["brush"] = {"shape": "square", "size": 2}
    scene._paint_at((5, 5))
    assert [scene.layers[0]["tiles"][y][x] for y in (5, 6) for x in (5, 6)] == [3, 3, 3, 3]


def test_wall_tool_paints_and_erases_collision_area(scene):
    scene.tool = "wall"
    scene.area["wall"] = {"shape": "square", "size": 2}
    scene.wall_mode = "paint"
    scene._paint_at((3, 3))
    assert scene.map["collision"][3][3] == 1 and scene.map["collision"][4][4] == 1
    scene.wall_mode = "erase"
    scene._paint_at((3, 3))
    assert scene.map["collision"][3][3] == 0


def test_collision_perimeter_and_clear(scene):
    scene._coll_action("coll.perim")
    m = scene.map
    assert m["collision"][0][5] == 1 and m["collision"][m["height"] - 1][5] == 1
    assert m["collision"][5][0] == 1 and m["collision"][5][m["width"] - 1] == 1
    assert m["collision"][5][5] == 0
    scene._coll_action("coll.clear")
    assert sum(sum(r) for r in m["collision"]) == 0


def test_tile_solid_blocks_preview_without_wall_cells(app):
    data = me.default_map(10, 10)
    data["tile_solid"] = {"9": True}
    data["layers"][0]["tiles"][5][5] = 9
    p = me.MapPreviewScene(app, data, None)
    assert p._blocked(5.5, 5.5)            # непроходимый тайл
    assert not p._blocked(2.5, 2.5)
    data["tile_solid"] = {}
    p2 = me.MapPreviewScene(app, data, None)
    assert not p2._blocked(5.5, 5.5)


def test_tile_solid_survives_save_load(scene, tmp_path):
    scene.map["tile_solid"] = {"12": True, "bogus": True, "99999": True}
    scene._do_save("solids")
    scene._do_load("solids.json")
    assert scene.map["tile_solid"] == {"12": True}


def test_preview_sound_and_music_stop_rules(app, inp):
    """Звук/музыка через pygame.mixer: «стоп при другом» обрывает помеченное, луп — по флагу."""
    music_rel = "mainmenu/Sketchbook 2024-08-01_EXTENDED.ogg"
    sfx_rel = "generated/audio/memes/123444.ogg"
    assert (ASSETS_DIR / music_rel).exists() and (ASSETS_DIR / sfx_rel).exists()
    data = me.default_map(12, 12)
    data["start_music"] = {"file": music_rel, "loop": True, "stop_on_other": True}
    data["triggers"] = [
        {**me.make_trigger("sound", 2, 2, 1, 1), "file": sfx_rel, "loop": True, "stop_on_other": True},
        {**me.make_trigger("sound", 4, 4, 1, 1), "file": sfx_rel, "loop": False, "stop_on_other": False},
    ]
    p = me.MapPreviewScene(app, data, None)
    p.enter()
    assert p.music is not None and p.music["file"] == music_rel
    p.px, p.py = 2.5, 2.5
    _step(p, inp)
    assert len(p.sounds) == 1 and p.sounds[0]["src"] == 0
    # новый звук гасит только звуки с флагом «стоп»: первый (помечен) должен уйти, второй — играть
    p.px, p.py = 4.5, 4.5
    _step(p, inp)
    srcs = [s["src"] for s in p.sounds]
    assert 0 not in srcs and 1 in srcs
    p.leave()
    assert p.music is None and p.sounds == []


def test_preview_music_without_stop_flag_keeps_playing_through_sound(app, inp):
    music_rel = "mainmenu/Sketchbook 2024-08-01_EXTENDED.ogg"
    sfx_rel = "generated/audio/memes/123444.ogg"
    data = me.default_map(12, 12)
    data["start_music"] = {"file": music_rel, "loop": True, "stop_on_other": False}
    data["triggers"] = [{**me.make_trigger("sound", 2, 2, 1, 1), "file": sfx_rel, "loop": False}]
    p = me.MapPreviewScene(app, data, None)
    p.enter()
    p.px, p.py = 2.5, 2.5
    _step(p, inp)
    assert p.music is not None and len(p.sounds) == 1
    p.leave()
