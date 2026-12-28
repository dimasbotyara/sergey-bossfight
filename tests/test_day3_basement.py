# -*- coding: utf-8 -*-
"""День 3 «Подвал больницы»: доступ (после Дня 2), 20 HP с самого начала,
большая карта (ходьба 5–10 минут), зелья, диалоги, магазин Навального,
выход из подвала и музыка подвала (L01/L02/L03 + трек магазина).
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
# Старт: 20 HP, подвал, музыка L01 (дальняя часть пути)
# ---------------------------------------------------------------------------
def test_day3_starts_with_20_hp(app):
    d = _day3(app)
    assert d.hp == 20.0, "после смерти в Дне 2 димас возрождается с 20 HP"
    assert PLAYER_MAX_HP == 140
    assert d.map["width"] >= 120 and d.map["height"] >= 120, "карта должна быть огромной"


def test_day3_starts_basement_music(app):
    d = _day3(app)
    d.enter()
    assert d.basement_layer == 1
    assert d.app.music.current_track == "basement_l1"
    assert d.app.music.playing


def test_day3_has_no_menu_music(app):
    d = _day3(app)
    d.enter()
    assert d.app.music.current_track != "menu"


# ---------------------------------------------------------------------------
# Карта: зелья, монеты, диалоги, магазин, выход
# ---------------------------------------------------------------------------
def test_day3_map_content(app):
    d = _day3(app)
    m = d.map
    assert len(m["potions"]) >= 20, "редкие зелья должны быть разбросаны по комнатам"
    assert len(m["coins"]) >= 10
    assert len(m["triggers"]) >= 6, "димас должен говорить — триггеры диалогов"
    assert m.get("navalniy"), "продавец Алексей Навальный"
    assert m["navalniy"][0]["name"] == "Алексей Навальный"
    assert m.get("exit"), "выход из подвала в конце карты"
    assert m["exit"]["x"] > m["spawn"]["x"], "выход — в восточной части карты"


def test_day3_player_can_walk_the_whole_route(app):
    """Реальная коллизия игрока (радиус 12 px), а не только тайловая блокировка."""
    from collections import deque
    from game.map_editor import cell_blocked
    d = _day3(app)
    m = d.map
    w, h = m["width"], m["height"]
    start = (m["spawn"]["x"], m["spawn"]["y"])
    ex = m["exit"]
    goal = (ex["x"] + ex["w"] // 2, ex["y"] + ex["h"] // 2)
    prev = {start: None}
    q = deque([start])
    while q:
        x, y = q.popleft()
        if (x, y) == goal:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in prev \
                    and not cell_blocked(m, nx, ny, visible_only=True):
                prev[(nx, ny)] = (x, y)
                q.append((nx, ny))
    cur = goal
    while cur is not None:
        assert not d._blocked(cur[0] + 0.5, cur[1] + 0.5), f"игрок застрянет в {cur}"
        cur = prev[cur]


def test_day3_map_is_connected_and_long(app):
    """Путь от спавна до выхода должен быть длинным (минуты ходьбы)."""
    d = _day3(app)
    m = d.map
    w, h = m["width"], m["height"]
    from game.map_editor import cell_blocked
    start = (m["spawn"]["x"], m["spawn"]["y"])
    ex = m["exit"]
    goal = (ex["x"] + ex["w"] // 2, ex["y"] + ex["h"] // 2)
    from collections import deque
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        if (x, y) == goal:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen \
                    and not cell_blocked(m, nx, ny, visible_only=True):
                seen.add((nx, ny))
                q.append((nx, ny))
    assert goal in seen, "выход должен быть достижим пешком"
    # Кратчайший путь: BFS-расстояние (в тайлах) — должно быть заметно больше одной комнаты.
    dist = {start: 0}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in dist \
                    and not cell_blocked(m, nx, ny, visible_only=True):
                dist[(nx, ny)] = dist[(x, y)] + 1
                q.append((nx, ny))
    assert dist[goal] >= 400, "путь по подвалу должен занимать минуты ходьбы"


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
def test_day3_shop_music_when_near_navalniy(app):
    d = _day3(app)
    nv = d.map["navalniy"][0]
    d.px = nv["x"] + 0.5
    d.py = nv["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert d._shop_music_on
    assert d.app.music.current_track == "shop"


def test_day3_shop_opens_after_dialog(app):
    d = _day3(app)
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
# Музыка: смена слоя по близости к выходу
# ---------------------------------------------------------------------------
def test_day3_music_layers_by_distance(app):
    d = _day3(app)
    ex = d.map["exit"]
    # возле выхода → L03
    d.px = ex["x"] + 1.5
    d.py = ex["y"] + 2.5
    assert d._basement_layer_for_position() == 3
    # середина → L02
    d.px = ex["x"] - 60.5
    d.py = ex["y"] + 2.5
    assert d._basement_layer_for_position() == 2
    # дальняя часть → L01
    d.px = 10.5
    d.py = 98.5
    assert d._basement_layer_for_position() == 1


def test_day3_music_restarts_layer_on_song_end(app):
    d = _day3(app)
    d.enter()
    ex = d.map["exit"]
    d.px = ex["x"] + 1.5
    d.py = ex["y"] + 2.5
    # песня L01 «дошла до конца»
    track = d.app.music.current_track
    d.app.music.song_time = float(d.app.music.basement_durations[track]) + 1.0
    d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "basement_l3"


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
