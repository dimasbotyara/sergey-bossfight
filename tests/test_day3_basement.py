# -*- coding: utf-8 -*-
"""День 3 «Подвал больницы»: доступ (после Дня 2), 15 HP с самого начала,
большая карта (ходьба 5–10 минут), зелья, диалоги, магазин Навального,
выход по лестнице и зацикленная музыка L03 + трек магазина.
"""
from __future__ import annotations

import math

import pytest
import pygame

from game.core.config import PLAYER_MAX_HP


def _day3(app, on_done=None):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app, on_done=on_done)
    app.set_scene(d)
    return d


class _FakeInp:
    """Минимальный ввод: ничего не нажато (кроме явно заданного)."""

    def __init__(self, held=(), pressed=(), mouse=(640, 360)):
        self._held = set(held)
        self._pressed = set(pressed)
        self.mouse_pos = tuple(mouse)

    def scancode_down(self, sc):
        return sc in self._held

    def scancode_pressed(self, sc):
        return sc in self._pressed

    def esc_pressed(self):
        return pygame.KSCAN_ESCAPE in self._pressed

    def space_pressed(self):
        return pygame.KSCAN_SPACE in self._pressed

    def enter_pressed(self):
        return pygame.KSCAN_RETURN in self._pressed

    def mouse_pressed(self, button=1):
        return False

    def mouse_pos_xy(self):
        return self.mouse_pos


# ---------------------------------------------------------------------------
# Доступ: день 3 открывается только после дня 2
# ---------------------------------------------------------------------------
def test_day3_locked_until_day2_done(app):
    from game.scenes.story import StoryDaySelectScene
    sel = StoryDaySelectScene(app)
    app.set_scene(sel)
    assert 3 in StoryDaySelectScene.READY_DAYS
    assert sel._unlocked() == 1
    sel._choose(3)
    assert app.scene is sel, "день 3 нельзя начать до прохождения дня 2"
    app.start_story_day(3)
    assert isinstance(app.scene, StoryDaySelectScene)


def test_day3_opens_after_day2(app):
    from game.game.day3 import StoryDay3Scene
    from game.scenes.story import StoryDaySelectScene
    app.profile.data["story"] = {"day": 3, "done": [], "completed": [1, 2]}
    sel = StoryDaySelectScene(app)
    app.set_scene(sel)
    assert sel._unlocked() >= 3
    sel._choose(3)
    assert isinstance(app.scene, StoryDay3Scene)


# ---------------------------------------------------------------------------
# Старт: 15 HP и кровь, подвал, музыка L03
# ---------------------------------------------------------------------------
def test_day3_starts_with_15_hp_and_blood(app):
    d = _day3(app)
    assert d.hp == 15.0
    assert d.map["spawn_hp"] == {"mode": "fixed", "value": 15}
    assert PLAYER_MAX_HP == 140
    app.settings.set("show_blood", False, save=False)
    assert d._blood_ratio() == pytest.approx(15.0 / PLAYER_MAX_HP)
    assert d.map["width"] >= 100 and d.map["height"] >= 100, "карта игрока 110x130 — большой подвал"


def test_day3_starts_basement_music(app):
    d = _day3(app)
    d.enter()
    assert d.basement_layer == 3
    assert d.app.music.current_track == "basement_l3"
    assert d.app.music.playing


def test_day3_has_no_menu_music(app):
    d = _day3(app)
    d.enter()
    assert d.app.music.current_track != "menu"


def test_day3_basement_music_is_looped(app, monkeypatch):
    d = _day3(app)
    calls = []

    def fake_load(track, start_offset=0.0, loops=-1):
        calls.append((track, start_offset, loops))
        return True

    monkeypatch.setattr(d.app.music, "_do_load_and_play", fake_load)
    d.app.music.start_basement_music(3, start_offset=12.5)
    assert calls == [("basement_l3", 12.5, -1)]


# ---------------------------------------------------------------------------
# Карта: зелья, монеты, диалоги, магазин, выход
# ---------------------------------------------------------------------------
def test_day3_map_content(app):
    from game.map_editor import shop_door_cells
    d = _day3(app)
    m = d.map
    assert len(m["potions"]) >= 12, "зелья разбросаны по картам подвала"
    assert len(m["coins"]) >= 10
    dialogs = [t for t in m["triggers"] if t["type"] == "dialog"]
    assert len(dialogs) >= 3, "диалоги: вступление, середина пути, магазин"
    assert any(t.get("after") == "shop" for t in dialogs), "диалог открытия магазина"
    assert not any(t.get("after") == "exit" for t in dialogs), "старый выход у двери отключён"
    assert any(t["type"] == "music" for t in m["triggers"]), "триггер музыки — вход в магазин"
    assert m.get("navalniy"), "продавец Алексей Навальный"
    assert m["navalniy"][0]["name"] == "Алексей Навальный"
    assert m.get("exit") is None, "выход находится по близости к лестнице"
    # двери #445: пара на триггере музыки (вход в магазин) + пара у полок
    assert shop_door_cells(m) == {(86, 79), (87, 79), (97, 88), (98, 88)}
    assert set(d._stairs_cells) == {(95, 68), (95, 69)}
    from game.map_editor import cell_blocked
    assert not cell_blocked(m, 95, 68, visible_only=True)
    assert not cell_blocked(m, 95, 69, visible_only=True)


def _bfs(m, start, goal, extra=frozenset(), scene=None):
    from collections import deque
    from game.map_editor import cell_blocked
    w, h = m["width"], m["height"]
    prev = {start: None}
    q = deque([start])
    while q:
        x, y = q.popleft()
        if (x, y) == goal:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if not (0 <= nx < w and 0 <= ny < h) or (nx, ny) in prev:
                continue
            if scene is not None:
                allowed = not scene._blocked(nx + 0.5, ny + 0.5)
            else:
                allowed = (nx, ny) in extra or not cell_blocked(m, nx, ny, visible_only=True)
            if allowed:
                prev[(nx, ny)] = (x, y)
                q.append((nx, ny))
    if goal not in prev:
        return None
    path = []
    cur = goal
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    return path[::-1]


def test_day3_stairs_are_reachable_with_scene_collision(app):
    d = _day3(app)
    m = d.map
    route = _bfs(m, (m["spawn"]["x"], m["spawn"]["y"]), (95, 69), scene=d)
    assert route, "лестница — выход должна быть достижима реальной коллизией сцены"
    for x, y in route:
        assert not d._blocked(x + 0.5, y + 0.5)


def test_day3_player_can_walk_the_whole_route(app):
    """Реальная коллизия игрока (радиус 12 px), а не только тайловая блокировка."""
    d = _day3(app)
    m = d.map
    start = (m["spawn"]["x"], m["spawn"]["y"])
    mt = next(t for t in m["triggers"] if t["type"] == "music")
    approach = (mt["x"], mt["y"] + 1)   # клетка перед дверью магазина
    route = _bfs(m, start, approach)
    assert route, "путь от спавна к входу в магазин должен существовать"
    for cell in route:
        assert not d._blocked(cell[0] + 0.5, cell[1] + 0.5), f"игрок застрянет в {cell}"
    # Скрытые двери пропускают игрока; после диалога они появляются и остаются открытыми.
    d._reveal_shop()
    nv = m["navalniy"][0]
    route2 = _bfs(m, approach, (nv["x"], nv["y"]), extra=frozenset(d._door_cells))
    assert route2, "магазин должен быть достижим"
    for cell in route2:
        assert not d._blocked(cell[0] + 0.5, cell[1] + 0.5), f"игрок застрянет в {cell}"
    d._show_shop_doors()
    route3 = _bfs(m, (nv["x"], nv["y"]), (95, 69), scene=d)
    assert route3, "после магазина должен существовать путь к лестнице — выходу"
    for cell in route3:
        assert not d._blocked(cell[0] + 0.5, cell[1] + 0.5), f"игрок застрянет на пути к лестнице в {cell}"


def test_day3_map_is_connected_and_long(app):
    """Путь от спавна до входа в магазин длинный (минуты ходьбы)."""
    d = _day3(app)
    m = d.map
    start = (m["spawn"]["x"], m["spawn"]["y"])
    mt = next(t for t in m["triggers"] if t["type"] == "music")
    goal = (mt["x"], mt["y"] + 1)
    route = _bfs(m, start, goal)
    assert route, "вход в магазин должен быть достижим пешком"
    assert len(route) - 1 >= 400, "путь по подвалу должен занимать минуты ходьбы"


# ---------------------------------------------------------------------------
# Ходьба и зелья
# ---------------------------------------------------------------------------
def test_day3_walks_and_picks_potions(app):
    d = _day3(app)
    inp = _FakeInp()
    d.update(0.016, inp)
    d.dialog_ctrl.stop()          # вступительный диалог не мешает сбору
    # встаём ровно на клетку первого зелья
    p = d.map["potions"][0]
    d.px = p["x"] + 0.5
    d.py = p["y"] + 0.5
    d.hp = 50.0
    before = d.hp
    d.update(0.016, inp)
    assert 0 in d.picked_potions
    assert d.hp != before or p["kind"] not in ("heart", "rainbow")


def test_day3_coins_collected(app):
    d = _day3(app)
    c = d.map["coins"][0]
    d.px = c["x"] + 0.5
    d.py = c["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert d.coins >= int(c["value"])


def test_day3_collides_with_walls(app):
    d = _day3(app)
    from game.map_editor import cell_blocked
    # ищем непроходимую клетку и проверяем, что в неё не пройти
    m = d.map
    wall = None
    for y in range(m["height"]):
        for x in range(m["width"]):
            if cell_blocked(m, x, y, visible_only=True):
                wall = (x, y)
                break
        if wall:
            break
    assert wall is not None
    d.px = wall[0] + 0.5
    d.py = wall[1] + 0.5
    assert d._blocked(d.px, d.py)


# ---------------------------------------------------------------------------
# Диалоги (димас говорит)
# ---------------------------------------------------------------------------
def test_day3_dialog_triggers_fire(app):
    d = _day3(app)
    t = d.map["triggers"][0]
    d.px = t["x"] + 0.5
    d.py = t["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert d.dialog_ctrl.active, "триггер должен запустить диалог"


def test_day3_dialogue_suppresses_achievements(app):
    d = _day3(app)
    assert d.dialog_ctrl.suppress_achievements is True


# ---------------------------------------------------------------------------
# Магазин Навального
# ---------------------------------------------------------------------------
def test_day3_navalniy_hidden_until_music_trigger(app):
    d = _day3(app)
    nv = d.map["navalniy"][0]
    assert not d.navalniy_visible, "Навального не видно до триггера музыки"
    d.px = nv["x"] + 0.5
    d.py = nv["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert not d._shop_music_on, "без триггера музыки магазин ещё закрыт"
    # у двери магазина: триггер музыки срабатывает по близости
    mt = next(t for t in d.map["triggers"] if t["type"] == "music")
    d.px = mt["x"] + 0.5
    d.py = mt["y"] + 1.5
    d.update(0.016, _FakeInp())
    assert d.navalniy_visible
    assert d._shop_music_on
    assert d.app.music.current_track == "shop"
    assert "explore" in d.done_goals


def test_day3_shop_doors_appear_only_when_dialog_starts(app):
    d = _day3(app)
    doors = {(86, 79), (87, 79), (97, 88), (98, 88)}
    assert d._door_cells == doors
    assert d._hidden_door_cells == doors
    assert not d.shop_doors_visible
    for (x, y) in doors:
        assert not d._blocked(x + 0.5, y + 0.5), "скрытая дверь не должна быть невидимой стеной"
    mt = next(t for t in d.map["triggers"] if t["type"] == "music")
    d.px = mt["x"] + 0.5
    d.py = mt["y"] + 1.5
    d.update(0.016, _FakeInp())
    assert not d.shop_doors_visible, "музыкальный триггер ещё не показывает двери"
    assert d._open_door_cells == set()
    shop_trig = next(i for i, t in enumerate(d.map["triggers"]) if t.get("after") == "shop")
    assert d._fire(shop_trig) is False
    assert d.dialog_ctrl.active
    assert d.shop_doors_visible
    assert d._hidden_door_cells == set()
    assert d._open_door_cells == doors
    for (x, y) in doors:
        assert not d._blocked(x + 0.5, y + 0.5), "появившаяся дверь остаётся открытым проходом"


def test_day3_exit_requires_stairs_and_shop(app):
    d = _day3(app)
    d.dialog_ctrl.stop()
    d.px, d.py = 95.5, 69.5
    d.update(0.016, _FakeInp())
    assert not d.dialog_ctrl.active and d.phase == "walk", "без магазина лестница не завершает день"
    d.shop_opened = True
    d.update(0.016, _FakeInp())
    assert d.dialog_ctrl.active, "после магазина близость к лестнице запускает финал"
    assert all(line["who"] != "Сергей" for line in d.dialog_ctrl.script), "Сергея в финальном диалоге нет"


def test_day3_shop_opens_after_dialog(app):
    d = _day3(app)
    d._reveal_shop()   # магазин виден только после триггера музыки
    d.px = d.map["navalniy"][0]["x"] + 0.5
    d.py = d.map["navalniy"][0]["y"] + 0.5
    # диалог магазина: after == "shop"
    shop_trig = next(i for i, t in enumerate(d.map["triggers"]) if t.get("after") == "shop")
    assert d._fire(shop_trig) is False
    # доводим диалог до конца
    for _ in range(400):
        if not d.dialog_ctrl.active:
            break
        d.dialog_ctrl.skip_all()
    d._on_shop_dialogue({})
    assert d.phase == "shop"
    assert d.shop_opened
    assert "shop" in d.done_goals


def test_day3_shop_buy_potion(app):
    d = _day3(app)
    d.coins = 100
    d.phase = "shop"
    d._buy("heart")
    assert d.coins == 100 - 12
    assert d.hp > 20


def test_day3_shop_buy_not_enough_coins(app):
    d = _day3(app)
    d.coins = 1
    before = d.coins
    d._buy("rainbow")
    assert d.coins == before


# ---------------------------------------------------------------------------
# Выход из подвала → день пройден
# ---------------------------------------------------------------------------
def test_day3_exit_completes_day(app):
    done = []
    d = _day3(app, on_done=done.append)
    d._on_exit_dialogue({})
    assert d.phase == "black"
    d.black_t = 2.0
    d.update(0.016, _FakeInp())
    assert done == [3]


def test_day3_exit_marks_day_in_profile(app):
    d = _day3(app)               # без on_done → отметка идёт через app
    d._on_exit_dialogue({})
    d.black_t = 2.0
    d.update(0.016, _FakeInp())
    assert 3 in app.profile.data["story"]["completed"]


# ---------------------------------------------------------------------------
# Музыка: всегда L03, луп без перезапуска после магазина
# ---------------------------------------------------------------------------
def test_day3_music_is_always_l3(app):
    d = _day3(app)
    for x, y in ((5.5, 5.5), (50.0, 60.0), (95.5, 69.5)):
        d.px, d.py = x, y
        assert d._basement_layer_for_position() == 3


def test_day3_music_does_not_restart_l3_on_song_end(app):
    d = _day3(app)
    d.enter()
    d.dialog_ctrl.stop()
    d.inside = set(range(len(d.map["triggers"])))
    track = d.app.music.current_track
    d.app.music.song_time = float(d.app.music.basement_durations[track]) + 1.0
    d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "basement_l3"
    assert d.app.music.song_time >= float(d.app.music.basement_durations[track])


def test_day3_shop_music_resumes_l03_at_saved_offset(app):
    d = _day3(app)
    d.enter()
    duration = float(d.app.music.basement_durations["basement_l3"])
    d.app.music.song_time = duration + 7.0
    d._start_shop_music()
    assert d.app.music.current_track == "shop"
    d._stop_shop_music()
    assert d.app.music.current_track == "basement_l3"
    assert d.app.music.song_time == pytest.approx(7.0)


# ---------------------------------------------------------------------------
# Камера
# ---------------------------------------------------------------------------
def test_day3_shift_smoothly_zooms_out(app):
    d = _day3(app)
    zoom_out = _FakeInp(held=(pygame.KSCAN_LSHIFT,))
    for _ in range(30):
        d._update_zoom(0.05, zoom_out)
    assert d.camera_zoom == pytest.approx(0.5, abs=0.01)
    assert d._view_size()[0] > 2500
    # Увеличенный вьюпорт также должен нормально рисоваться.
    d.draw(pygame.Surface((1280, 720)))
    for _ in range(30):
        d._update_zoom(0.05, _FakeInp())
    assert d.camera_zoom == pytest.approx(1.0, abs=0.01)


# ---------------------------------------------------------------------------
# Пауза
# ---------------------------------------------------------------------------
def test_day3_pause_opens_and_closes(app):
    d = _day3(app)
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.paused
    assert len(d._pause_buttons) == 4
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert not d.paused


def test_day3_draws_without_crash(app):
    d = _day3(app)
    surf = pygame.Surface((1280, 720))
    d.enter()
    d.draw(surf)
    d.dialog_ctrl.active = False
    d.phase = "shop"
    d.draw(surf)
    d.paused = True
    d._pause_anim_t = 1.0
    d._open_pause()
    d.draw(surf)


# ---------------------------------------------------------------------------
# Магазин из главного меню (нужен пройденный День 3)
# ---------------------------------------------------------------------------
def test_day3_shop_entry_from_menu(app):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(d)
    d.enter()
    assert d.navalniy_visible, "в магазинном входе Навальный сразу на месте"
    assert d._shop_music_on and d.app.music.current_track == "shop"
    nv = d.map["navalniy"][0]
    assert math.hypot(d.px - nv["x"], d.py - nv["y"]) <= 3.0, "игрок телепортирован в магазин"
    assert d._open_door_cells == set(), "дверь обратно в лабиринт закрыта"
    for (x, y) in d._door_cells:
        assert d._blocked(x + 0.5, y + 0.5)
    # Выход по лестнице в магазинном режиме также отключён.
    d.shop_opened = True
    d.px, d.py = 95.5, 69.5
    assert d._check_stairs_exit() is False
    assert not d.dialog_ctrl.active


def test_main_menu_button_opens_old_museums_overlay_after_day3(app):
    from game.scenes.main_menu import MainMenuScene
    from tests.helpers import click_pos, step
    menu = MainMenuScene(app)
    app.set_scene(menu)
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    app.profile.data["story"] = {"day": 4, "done": [], "completed": [1, 2, 3]}

    click_pos(app, menu.museums_btn.rect.center)
    step(app, 3, draw=False)

    assert app.scene is menu, "кнопка «Музеи» не должна менять сцену"
    overlay = menu.museums_overlay
    assert overlay is not None, "старый оверлей с выбором разделов должен открываться всегда"
    assert not overlay.closed, "клик по кнопке не должен проходить сквозь только что открытый оверлей"
    assert overlay.items[-1]["title"] == "Магазин"
    assert overlay.items[-1]["badge"] == "Скоро"
    assert overlay.items[-1]["desc"] == ""
    assert overlay.items[-1]["enabled"] is False
    assert overlay.buttons[-1].enabled is False
