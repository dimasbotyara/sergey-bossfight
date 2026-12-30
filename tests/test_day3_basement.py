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
    # Большинство этих тестов проверяет механику ПОСЛЕ встречи с Навальным
    # (магазин, лестница, музыка) и телепортирует игрока прямо в комнату
    # магазина — там катсцена первой встречи была бы лишним шагом на пути.
    # Сама катсцена покрыта в test_day3_first_meeting_and_dialogue_skip.py.
    d.first_meeting_done = True
    d._meeting_started = True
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
def test_day3_starts_with_15_hp(app):
    d = _day3(app)
    assert d.hp == 15.0
    assert d.map["spawn_hp"] == {"mode": "fixed", "value": 15}
    assert PLAYER_MAX_HP == 140
    assert d.map["width"] >= 100 and d.map["height"] >= 100, "карта игрока 110x130 — большой подвал"


def test_day3_blood_sprites_follow_setting_and_healing(app):
    """Кровь выключена — чистый спрайт; включена — раны по HP, лечение их убирает."""
    from game.map_editor import player_frame
    d = _day3(app)
    app.settings.set("show_blood", False, save=False)
    assert d._blood_ratio() is None, "при выключенной крови спрайт не должен быть кровавым"
    clean = player_frame(d.app, "down", False, 0.0, blood_ratio=d._blood_ratio())
    app.settings.set("show_blood", True, save=False)
    assert d._blood_ratio() == pytest.approx(15.0 / PLAYER_MAX_HP)
    hurt = player_frame(d.app, "down", False, 0.0, blood_ratio=d._blood_ratio())
    # Лечение: 15 HP (hp20-кадры) → 140 HP (обычные кадры без ран).
    d.hp = 60.0
    mid = player_frame(d.app, "down", False, 0.0, blood_ratio=d._blood_ratio())
    d.hp = float(PLAYER_MAX_HP)
    healed = player_frame(d.app, "down", False, 0.0, blood_ratio=d._blood_ratio())
    assert hurt is not mid, "кадры крови должны меняться по мере лечения"
    assert mid is not healed
    assert healed is clean or healed.get_size() == clean.get_size()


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
    # двери #445: пара на триггере музыки (вход в магазин) + дверь в туалет.
    # Лишней второй двери рядом с туалетом больше нет (раньше она «появлялась»).
    assert shop_door_cells(m) == {(86, 79), (97, 88), (98, 88)}
    assert set(d._stairs_cells) == {(95, 68), (95, 69)}
    from game.map_editor import cell_blocked
    assert not cell_blocked(m, 95, 68, visible_only=True), "верхняя клетка лестницы проходима"
    # Столкновение считается по ВСЕМ слоям: под нижней клеткой лестницы (95,69)
    # на нижнем слое стоит стена — сквозь неё проход запрещён.
    assert cell_blocked(m, 95, 69, visible_only=True), "стена под лестницей блокирует клетку"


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
    # Лестница за дверями магазина: сначала открываем их триггером музыки.
    d._reveal_shop()
    # Выход срабатывает по близости к лестнице: клетка (95,70) — под лестницей,
    # откуда игрок запускает подъём (стенка под лестницей (95,69) блокирует проход).
    route = _bfs(m, (m["spawn"]["x"], m["spawn"]["y"]), (95, 70), scene=d)
    assert route, "лестница — выход должна быть достижима реальной коллизией сцены"
    for x, y in route:
        assert not d._blocked(x + 0.5, y + 0.5)
    # Стена под лестницей теперь блокирует проход «сквозь стену».
    assert d._cell_blocked(95, 69), "стена под лестницей должна блокировать проход"
    assert d._blocked(95.5, 69.5)


def test_map_cell_blocked_checks_all_layers(app):
    """Общий cell_blocked (превью/редактор): столкновение считается не только по
    верхнему слою. Клетка (95,69): сверху лестница без столкновений, снизу —
    стена; проходить сквозь неё нельзя ни в сцене, ни по общему хелперу."""
    from game.map_editor import cell_blocked
    d = _day3(app)
    assert cell_blocked(d.map, 95, 69, visible_only=True), \
        "стена на нижнем слое под лестницей блокирует клетку"
    assert d._cell_blocked(95, 69)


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
    # Двери закрыты (имеют коллизию) до триггера музыки — на подходе музыка их открывает.
    assert d._blocked(approach[0] + 0.5, approach[1] - 0.5) is True
    d._reveal_shop()
    assert d._blocked(approach[0] + 0.5, approach[1] - 0.5) is False
    nv = m["navalniy"][0]
    route2 = _bfs(m, approach, (nv["x"], nv["y"]), scene=d)
    assert route2, "магазин должен быть достижим"
    for cell in route2:
        assert not d._blocked(cell[0] + 0.5, cell[1] + 0.5), f"игрок застрянет в {cell}"
    route3 = _bfs(m, (nv["x"], nv["y"]), (95, 70), scene=d)
    assert route3, "после магазина должен существовать путь к лестнице — выходу"
    for cell in route3:
        assert not d._blocked(cell[0] + 0.5, cell[1] + 0.5), f"игрок застрянет на пути к лестнице в {cell}"
    # Стена под лестницей блокирует проход «сквозь стену».
    assert d._blocked(95.5, 69.5)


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


def _count_color(surf: pygame.Surface, rgb: tuple[int, int, int]) -> int:
    """Сколько пикселей поверхности ровно цвета rgb (альфа не важна)."""
    target = (rgb[0], rgb[1], rgb[2])
    w, h = surf.get_size()
    return sum(1 for y in range(h) for x in range(w)
               if tuple(surf.get_at((x, y))[:3]) == target)


def test_day3_coins_are_mandatory_red(app):
    """Монетки Дня 3 и магазина — полностью #e6482e (COIN_RED), золотого
    #f4b41b не остаётся: ни на земле, ни в счётчике, ни в витрине магазина."""
    from game.core.config import COIN_RED
    from game.ui.widgets import current_theme
    assert COIN_RED == (230, 72, 46)
    d = _day3(app)
    th = current_theme(app.settings)

    # Монета на земле (иконка перекрашена) и запасной круг без иконки.
    surf = pygame.Surface((200, 200))
    d._draw_coin(surf, 100, 100, 64)
    assert _count_color(surf, COIN_RED) > 0, "монета на земле должна быть красной"
    d.tile_icons = []
    d._coin_icon_red = None
    surf2 = pygame.Surface((200, 200))
    d._draw_coin(surf2, 100, 100, 64)
    assert _count_color(surf2, COIN_RED) > 0, "запасной круг монеты — тоже красный"

    # Счётчик монет (рамка, иконка, цифра) и витрина магазина (цены).
    surf3 = pygame.Surface((1280, 720))
    d._draw_coin_counter(surf3, th)
    assert _count_color(surf3, COIN_RED) > 0
    surf4 = pygame.Surface((1280, 720))
    d._draw_shop(surf4, th)
    assert _count_color(surf4, COIN_RED) > 0, "монетные надписи магазина — красные"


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


def test_day3_navalniy_talk_distance_only_after_music_trigger(app):
    """Разговор — в пределах 5 тайлов от лавки и только после триггера музыки
    (Навальный виден); сквозь стену поговорить можно, пока играет музыка
    магазина. А сама музыка играет по всей комнате магазина, а не в круге:
    L03 возвращается, только когда игрок вышел из комнаты за двери."""
    d = _day3(app)
    d.dialog_ctrl.stop()
    nv = d.map["navalniy"][0]
    # Южнее Навального (~4.5 тайла): внутри радиуса разговора 5 с музыкой.
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 4.5
    assert not d._near_navalniy(), "до триггера музыки Навальный скрыт — дистанции нет"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert not d.dialog_ctrl.active, "до триггера музыки поговорить нельзя"
    d._reveal_shop()
    assert d._near_navalniy(), "после триггера музыки радиус разговора — 5 тайлов"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert d.dialog_ctrl.active, "по E на дистанции 5 разговор начинается"
    d.dialog_ctrl.stop()
    # Восточнее лавки (4.5 тайла, за стеной x=85): игрок внутри комнаты —
    # музыка магазина играет, поговорить сквозь стену разрешено.
    d.px, d.py = nv["x"] + 4.5, nv["y"] + 0.5
    assert d._inside_shop_room(), "позиция (86,72) — внутри комнаты магазина"
    assert d._near_navalniy()
    assert d.app.music.current_track == "shop"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert d.dialog_ctrl.active, "сквозь стену — можно, пока играет музыка магазина"
    d.dialog_ctrl.stop()
    # Музыка выключена вручную: снаружи комнаты (коридор за дверями) она сама
    # не включается, а внутри комнаты — включается, даже в 12 тайлах от лавки
    # (но разговаривать из центра зала всё равно нельзя — далеко).
    d._stop_shop_music()
    d.px, d.py = 97.5, 90.5   # коридор южнее входа, вне триггера музыки
    assert not d._inside_shop_room()
    d.update(0.016, _FakeInp())
    assert not d._shop_music_on, "снаружи комнаты музыка магазина не включается"
    d.px, d.py = 90.5, 80.5   # центр зала, ~12 тайлов от лавки
    assert not d._near_navalniy(), "из центра зала до лавки далеко — разговора нет"
    d.update(0.016, _FakeInp())
    assert d._shop_music_on, "внутри комнаты музыка магазина включается"
    assert d.app.music.current_track == "shop"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert not d.dialog_ctrl.active, "разговор — только вблизи лавки, хоть музыка и играет"


def test_day3_navalniy_dialogue_uses_all_photos(app):
    """Разным репликам Навального — разные фото из assets/navalniy: в диалоге
    (портрет по настроению) и спрайт в мире меняется в такт реплике."""
    from game.game.dialogue_system import NAVALNIY_MOOD_ASSET
    from game.map_editor import NAVALNIY_NAME, load_navalniy

    sprites = load_navalniy()
    assert all(sprites[k] is not None for k in ("1", "2", "3")), \
        "все три фото Навального из папки загружаются"

    d = _day3(app)
    lines = d._shop_dialogue_lines()
    nav = [ln for ln in lines if ln.get("name") == NAVALNIY_NAME]
    assert len(nav) >= 2, "у Навального в диалоге магазина минимум две реплики"
    moods = [ln.get("mood", "default") for ln in nav]
    assert len(set(moods)) == len(moods), "каждой реплике Навального — своё настроение"
    used_assets = {NAVALNIY_MOOD_ASSET.get(m, "3") for m in moods}
    assert used_assets == {"2", "1"}, \
        "в диалоге задействованы оба ранее неиспользуемых фото (худи и за решёткой)"

    ctrl = d.dialog_ctrl
    portraits = []
    for mood in moods:
        img, _col = ctrl._get_portrait(NAVALNIY_NAME, mood)
        assert img is not None, f"портрет для настроения {mood!r} загрузился"
        portraits.append(img)
    assert len({id(p) for p in portraits}) == len(portraits), \
        "портреты разных реплик — разные фото"

    # Спрайт в мире: на реплике Навального рисуется фото этого настроения.
    surf = pygame.Surface((1280, 720))
    nv = d.map["navalniy"][0]
    ctrl.start(
        [{"who": ln["name"], "text": ln["text"], "mood": ln.get("mood", "default")}
         for ln in lines],
        on_complete=None,
    )
    assert ctrl.current_line is not None and ctrl.current_line.get("who") == NAVALNIY_NAME
    d._draw_nav_real(surf, nv, 0, 0, 32)   # не падает на фото настроения реплики
    ctrl.stop()
    d._draw_nav_real(surf, nv, 0, 0, 32)  # и без диалога — обычный спрайт, без ошибок


def test_day3_shop_entry_no_hud_full_hp(app):
    """Прямой вход в магазин из главного меню: полное HP (без крови) и без
    HUD дня 3 — ни плашки здоровья, ни «ЗАДАНИЙ». Счётчик монет при этом
    в сцене магазина есть — как в оригинальном Дне 3."""
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(d)
    d.enter()
    assert d.hp == float(PLAYER_MAX_HP), "магазин из меню — полное здоровье"
    app.settings.set("show_blood", True, save=False)
    assert d._blood_ratio() == pytest.approx(1.0), "крови нет при полном HP"
    drawn: list[str] = []
    d._draw_hud = lambda *a: drawn.append("hud")
    d._draw_coin_counter = lambda *a: drawn.append("coins")
    d.draw(pygame.Surface((1280, 720)))
    assert drawn == ["coins"], \
        "при shop_entry нет HUD здоровья/заданий, но счётчик монет в магазине есть"


def test_day3_navalniy_prompt_is_always_talk(app):
    """Промпт у Навального всегда «[E] поговорить…» — и вплотную (где карт-
    триггер показывает общее «[E] взаимодействие»), и на дистанции."""
    d = _day3(app)
    d.dialog_ctrl.stop()
    d._reveal_shop()
    nv = d.map["navalniy"][0]
    # Вплотную, внутри прямоугольника карт-триггера диалога:
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert d.prompt == "[E] поговорить с Алексеем Навальным"
    # На увеличенной дистанции:
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 4.5
    d.update(0.016, _FakeInp())
    assert d.prompt == "[E] поговорить с Алексеем Навальным"


def test_day3_shop_entry_is_separated_from_day3(app):
    """Магазин из главного меню отделён от Дня 3: зона ограничена магазином,
    музыка магазина не сменяется подвальной при закрытии витрины, зелий
    Дня 3 нет (ни отрисовки, ни подбора), дальние коллизии отрезаны."""
    from game.game.day3 import SHOP_ENTRY_BOUNDS, StoryDay3Scene
    d = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(d)
    d.enter()
    assert d._shop_bounds == SHOP_ENTRY_BOUNDS
    # Границы — у настоящих стен комнаты магазина (восточная колонка x=101,
    # южный ряд y=88): раньше зона обрывалась на y=79/x=98 посреди открытого
    # пола, и там была невидимая стена.
    assert SHOP_ENTRY_BOUNDS == (76, 66, 101, 88)
    assert not d._blocked(90.5, 85.5), "южная часть комнаты магазина свободна до стены y=88"
    assert not d._blocked(100.5, 80.5), "восточная часть у стены x=101 свободна"
    # Вне зоны магазина в этом режиме ходу нет, внутри — свободно.
    assert d._blocked(50.5, 72.5), "вне зоны магазина — стена границ"
    assert d._blocked(90.5, 95.5), "за южной стеной магазина — граница зоны"
    assert not d._blocked(81.5, 72.5), "у Навального внутри магазина свободно"
    # Закрытие витрины не возвращает музыку Дня 3: магазинная играет дальше.
    d._close_shop()
    assert d._shop_music_on and d.app.music.current_track == "shop", \
        "в отделённом магазине подвальный L03 не включается"
    # Коллизии оставлены только у препятствий пересекающихся с зоной магазина.
    bx0, by0, bx1, by1 = SHOP_ENTRY_BOUNDS
    assert all(b[2] >= bx0 and b[0] <= bx1 and b[3] >= by0 and b[1] <= by1
               for b in d.solid_boxes)
    # Зелий нет: ни отрисовки…
    potion_calls: list = []
    d._draw_potion = lambda *a: potion_calls.append(a)
    d.draw(pygame.Surface((1280, 720)))
    assert potion_calls == [], "в shop_entry зелья Дня 3 не рисуются"
    # …ни подбора.
    p = d.map["potions"][0]
    d.px, d.py = p["x"] + 0.5, p["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert 0 not in d.picked_potions, "в shop_entry зелья не подбираются"


def test_day3_shop_entry_stairs_exit_does_not_complete_day(app):
    """Выход по лестнице после прямого входа в магазин ведёт в главное меню,
    но НЕ помечает день 3 пройденным (магазин доступен без дня 3)."""
    from game.game.day3 import DAY_END_DELAY, STAIR_CLIMB_DURATION, StoryDay3Scene
    from game.scenes.main_menu import MainMenuScene
    d = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(d)
    d.enter()
    d.shop_opened = True   # с Навальным уже поговорили — магазин открыт
    d._close_shop()
    d.px, d.py = 95.5, 70.25   # упёрся в лестницу снизу
    d.update(0.016, _FakeInp())
    assert d.phase == "climb"
    for _ in range(int(STAIR_CLIMB_DURATION / 0.05) + 2):
        d.update(0.05, _FakeInp())
    for _ in range(int(DAY_END_DELAY / 0.1) + 3):
        d.update(0.1, _FakeInp())
    assert isinstance(app.scene, MainMenuScene), "fade ведёт в главное меню"
    completed = (app.profile.data.get("story") or {}).get("completed") or []
    assert 3 not in completed, "прямой магазин не засчитывает прохождение дня 3"


def test_day3_stairs_leave_without_talk_only_in_shop_entry(app):
    """Уйти по лестнице без разговора с Навальным можно ТОЛЬКО в магазине
    из главного меню (shop_entry). В обычном Дне 3 такой лазейки нет:
    выход до разговора закрыт подсказкой."""
    from game.game.day3 import DAY_END_DELAY, STAIR_CLIMB_DURATION, StoryDay3Scene
    from game.scenes.main_menu import MainMenuScene

    # Обычный День 3: упёрся в лестницу без разговора — подъёма нет.
    d = _day3(app)
    d.dialog_ctrl.stop()
    d._reveal_shop()
    assert not d.shop_opened
    d.px, d.py = 95.5, 70.25
    d.update(0.016, _FakeInp())
    assert d.phase == "walk", "в обычном Дне 3 без разговора по лестнице не уйти"
    assert "Навальн" in d.prompt

    # Магазин из главного меню: спускаемся как обычно, с Навальным НЕ
    # разговариваем — и спокойно поднимаемся обратно в главное меню.
    d = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(d)
    d.enter()
    for _ in range(600):
        if d.phase != "descend":
            break
        d.update(0.03, _FakeInp())
    assert d.phase == "walk" and not d.shop_opened and not d.dialog_ctrl.active
    # Стоя в клетке под лестницей (не задевая её) подъёма ещё нет...
    d.update(0.016, _FakeInp())
    assert d.phase == "walk"
    # ...а упёршись в лестницу — сразу подъём, без всякого разговора.
    d.px, d.py = 95.5, 70.25
    d.update(0.016, _FakeInp())
    assert d.phase == "climb", "в shop_entry лестница отпускает без разговора"
    assert not d.shop_opened, "разговора с Навальным так и не было"
    for _ in range(int(STAIR_CLIMB_DURATION / 0.05) + 2):
        d.update(0.05, _FakeInp())
    for _ in range(int(DAY_END_DELAY / 0.1) + 3):
        d.update(0.1, _FakeInp())
    assert isinstance(app.scene, MainMenuScene), "fade ведёт в главное меню"
    completed = (app.profile.data.get("story") or {}).get("completed") or []
    assert 3 not in completed, "уход без разговора не засчитывает День 3"


def test_main_menu_shop_card_without_day3(app):
    """До прохождения Дня 3 магазин из главного меню закрыт со всех входов."""
    from game.game.day3 import StoryDay3Scene
    from game.scenes.main_menu import MainMenuScene
    from game.ui.museums_overlay import MuseumsOverlay
    menu = MainMenuScene(app)
    app.set_scene(menu)
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    completed = (app.profile.data.get("story") or {}).get("completed") or []
    assert 3 not in completed, "предусловие: день 3 не пройден"
    assert app.is_shop_unlocked() is False
    overlay = MuseumsOverlay(app)
    assert overlay.items[-1]["enabled"] is False, "магазин заперт до прохождения Дня 3"
    assert overlay.items[-1]["badge"] == "Пройдите День 3"
    assert "3-го дня" in overlay.items[-1]["tooltip"]
    assert overlay.buttons[-1].enabled is False and overlay.buttons[-1].callback is None
    menu.museums_overlay = overlay
    overlay.choose("shop")
    assert app.scene is menu, "choose('shop') не должен открывать магазин до Дня 3"
    assert not overlay.closed, "запертая карточка не закрывает оверлей"
    # Прямые маршруты тоже закрыты:
    assert app.start_navalniy_shop() is menu
    assert app.open_section("shop") is menu
    assert not isinstance(app.scene, StoryDay3Scene)


def test_day3_shop_doors_have_collision_until_music_trigger(app):
    """Двери на месте старого триггера музыки — настоящие закрытые двери."""
    d = _day3(app)
    doors = {(86, 79), (97, 88), (98, 88)}
    assert d._door_cells == doors
    assert d._open_door_cells == set()
    for (x, y) in doors:
        assert d._blocked(x + 0.5, y + 0.5), "закрытую дверь нельзя проходить насквозь"
    mt = next(t for t in d.map["triggers"] if t["type"] == "music")
    d.px = mt["x"] + 0.5
    d.py = mt["y"] + 1.5
    d.update(0.016, _FakeInp())
    # Триггер музыки открывает двери магазина — дальше проход свободен.
    assert d._open_door_cells == doors
    for (x, y) in doors:
        assert not d._blocked(x + 0.5, y + 0.5), "открытая дверь пропускает игрока"


def test_day3_no_extra_door_next_to_toilet(app):
    """Рядом с дверью в туалет раньше «появлялась» вторая дверь — теперь её нет."""
    from game.map_editor import top_tile
    d = _day3(app)
    m = d.map
    assert top_tile(m, 86, 79, visible_only=True) == 445, "дверь в туалет на месте"
    assert top_tile(m, 87, 79, visible_only=True) != 445, "лишней двери рядом больше нет"
    assert (87, 79) not in d._door_cells


def test_day3_exit_requires_stairs_and_shop(app):
    """Финал — подъём по лестнице (без диалога), и только после магазина."""
    from game.game.day3 import STAIR_CLIMB_DURATION
    d = _day3(app)
    d.dialog_ctrl.stop()
    d.px, d.py = 95.5, 69.5
    d.update(0.016, _FakeInp())
    assert not d.dialog_ctrl.active and d.phase == "walk", "без магазина лестница ничего не делает"
    d.shop_opened = True
    d.update(0.016, _FakeInp())
    assert d.phase == "climb", "после магазина касание лестницы запускает подъём"
    assert not d.dialog_ctrl.active, "финального диалога у лестницы больше нет"
    start_py = d.py
    for _ in range(int(STAIR_CLIMB_DURATION / 0.05) + 2):
        d.update(0.05, _FakeInp())
    assert d.py < start_py, "димас уходит вверх по лестнице"
    assert d.phase == "black"
    from game.game.day3 import FADE_DURATION
    for _ in range(int(FADE_DURATION / 0.05) + 3):
        d.update(0.05, _FakeInp())
    assert d._fade_alpha() == 255, "экран плавно гаснет"


def test_day3_climb_rises_exactly_two_tiles(app):
    """Подъём по лестнице — ровно на 2 тайла вверх от точки запуска анимации,
    а не до «верха лестницы минус 2 тайла» (раньше получалось ~4 тайла)."""
    d = _day3(app)
    d.dialog_ctrl.stop()
    d.shop_opened = True
    # Упёрся в нижнюю клетку лестницы снизу (корпус задевает клетку (95,69)).
    d.px, d.py = 95.5, 70.25
    d.update(0.016, _FakeInp())
    assert d.phase == "climb"
    assert d._climb_from == (95.5, 70.25)
    assert d._climb_to == (95.5, 68.25), "подъём ровно на 2 тайла от старта"


def test_day3_stairs_before_talk_shows_prompt(app):
    """У лестницы до разговора с Навальным выхода нет — вместо молчания
    показываем подсказку, что сначала нужно поговорить."""
    d = _day3(app)
    d.dialog_ctrl.stop()
    d._reveal_shop()   # магазин виден, но разговор ещё не состоялся
    assert not d.shop_opened
    d.px, d.py = 95.5, 70.25   # упёрся в лестницу снизу — корпус задевает клетку (95,69)
    d.update(0.016, _FakeInp())
    assert d.phase == "walk", "без разговора лестница не запускает подъём"
    assert "Навальн" in d.prompt, "у лестницы — подсказка про разговор"


def test_day3_stairs_trigger_only_on_actual_touch(app):
    """Подъём запускается, только если корпус игрока реально задевает клетку
    лестницы. Раньше срабатывал радиус 1.35 от центра клетки: подъём стартовал
    и у соседних стен слева/справа от лестницы (94,69)/(96,69), и просто при
    стоянии в клетке под лестницей."""
    # Не задевает: центр клетки под лестницей, соседние стены вплотную,
    # клетки по бокам от верхней лестницы. Отдельно — кромки соседних стен:
    # центр ещё по соседнюю сторону от колонки лестницы (x=95), и прошлая
    # версия с расширенным корпусом засчитывала касание уже от px=94.65,
    # из-за чего подъём всё равно стартовал вдоль соседней стены.
    no_touch = [
        (95.5, 70.5),    # стоит в клетке (95,70) под лестницей, но не упёрся
        (94.5, 70.25),   # упёрся в соседнюю стену слева (94,69)
        (96.5, 70.25),   # упёрся в соседнюю стену справа (96,69)
        (94.65, 70.25),  # кромка левой соседней стены: спрайт ещё не достаёт до x=95
        (94.8, 70.25),   # центр ещё в клетке (94,70), не в колонке лестницы
        (94.99, 70.25),  # центр вплотную слева от колонки лестницы
        (96.0, 70.25),   # центр ровно на границе колонок 95/96 — уже клетка (96,70)
        (96.2, 70.25),   # кромка правой соседней стены
        (94.5, 68.5),    # слева от верхней клетки лестницы
        (94.8, 68.5),    # кромка слева от верхней клетки: на саму клетку ещё не зашёл
        (96.5, 68.5),    # справа от верхней клетки лестницы
    ]
    for px, py in no_touch:
        d = _day3(app)
        d.dialog_ctrl.stop()
        d.shop_opened = True
        d.px, d.py = px, py
        assert not d._touching_stairs(), f"({px},{py}) не должен задевать лестницу"
        d.update(0.016, _FakeInp())
        assert d.phase == "walk", f"({px},{py}): без касания подъёма быть не должно"
    # Задевает: упёрся снизу в нижнюю клетку (центр в её колонке), стоит на
    # верхней клетке. Подъём всегда ведёт к центру клетки лестницы (x=95.5),
    # даже если касание началось у её края.
    touching = [
        (95.5, 70.25),   # корпус вплотную к клетке (95,69) снизу
        (95.0, 70.25),   # центр ровно у левого края колонки лестницы
        (95.9, 70.25),   # центр у правого края колонки лестницы
        (95.5, 69.5),    # внутри нижней клетки лестницы
        (95.5, 68.5),    # на верхней клетке лестницы
        (95.1, 68.5),    # внутри верхней клетки у её левого края
    ]
    for px, py in touching:
        d = _day3(app)
        d.dialog_ctrl.stop()
        d.shop_opened = True
        d.px, d.py = px, py
        assert d._touching_stairs(), f"({px},{py}) должен задевать лестницу"
        d.update(0.016, _FakeInp())
        assert d.phase == "climb", f"({px},{py}): касание должно запускать подъём"
        assert d._climb_to == (95.5, py - 2.0), \
            f"({px},{py}): подъём ведёт на центр лестницы и ровно на 2 тайла вверх"


def test_day3_climb_draws_player_over_stairs(app):
    """Во время анимации подъёма игрок рисуется поверх лестницы: обычный
    Y-ключ игрока меньше ключа клетки лестницы в стене, и без форса тайл
    перекрывал тело Димаса (видна была только голова)."""
    import game.game.day3 as day3mod
    d = _day3(app)
    d.dialog_ctrl.stop()
    d.shop_opened = True
    d.px, d.py = 95.5, 70.25
    d.update(0.016, _FakeInp())
    assert d.phase == "climb"
    d.update(0.3, _FakeInp())   # середина подъёма: тело — в клетке стены с лестницей
    d._snap_camera()

    events: list = []
    orig_tile, orig_player = day3mod._draw_tile, day3mod.draw_player

    def _tile_spy(*args, **kwargs):
        events.append(("tile", args[5], args[6], args[7]))
        return orig_tile(*args, **kwargs)

    def _player_spy(*args, **kwargs):
        events.append(("player",))
        return orig_player(*args, **kwargs)

    day3mod._draw_tile, day3mod.draw_player = _tile_spy, _player_spy
    try:
        d.draw(pygame.Surface((1280, 720)))
    finally:
        day3mod._draw_tile, day3mod.draw_player = orig_tile, orig_player

    player_at = events.index(("player",))
    for stair_event in (("tile", 95, 68, 21), ("tile", 95, 69, 70)):
        assert stair_event in events, f"тайл лестницы {stair_event} должен рисоваться"
        assert events.index(stair_event) < player_at, \
            "при подъёме игрок рисуется поверх лестницы"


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


def test_day3_shop_music_does_not_restart_after_navalniy(app):
    """После разговора с Навальным трек магазина продолжается, а не начинается заново."""
    d = _day3(app)
    d.enter()
    d.dialog_ctrl.stop()
    mt = next(t for t in d.map["triggers"] if t["type"] == "music")
    d.px, d.py = mt["x"] + 0.5, mt["y"] + 1.5
    d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "shop"
    d.app.music.song_time = 23.5          # «доиграли» до этой секунды
    shop_trig = next(i for i, t in enumerate(d.map["triggers"]) if t.get("after") == "shop")
    d._fire(shop_trig)
    assert d.app.music.song_time == pytest.approx(23.5), "музыка уже играет во время диалога"
    d.dialog_ctrl.skip_all()
    assert d.app.music.current_track == "shop"
    assert d.app.music.song_time == pytest.approx(23.5), "после диалога трек не перезапускается"


def test_day3_shop_buy_potion(app):
    # Зелий в магазине больше нет: витрина — способности/улучшения за
    # красные монеты (vital_core стоит 3000). Покупка пишет в профиль.
    from game.core.coin_rewards import red_coin_balance, set_red_coin_balance
    from game.core.save_manager import ProfileData
    from game.data.loadout import item_by_id, loadout_state
    d = _day3(app)
    price = item_by_id("vital_core")["price"]
    set_red_coin_balance(app.profile, price + 100)
    d.coins = price + 100
    d.phase = "shop"
    loadout_state(app.profile)["shop_offers"] = ["vital_core", None, None]
    assert d._buy_offer(0) is True
    assert d.coins == 100
    assert red_coin_balance(app.profile) == 100
    assert "vital_core" in ProfileData(path=app.profile.path).data["loadout"]["owned_upgrades"]


def test_day3_shop_buy_not_enough_coins(app):
    from game.core.coin_rewards import red_coin_balance, set_red_coin_balance
    from game.data.loadout import loadout_state
    d = _day3(app)
    set_red_coin_balance(app.profile, 1)
    d.coins = 1
    d.phase = "shop"
    loadout_state(app.profile)["shop_offers"] = ["femboy_heart", None, None]
    assert d._buy_offer(0) is False
    assert d.coins == 1
    assert red_coin_balance(app.profile) == 1


# ---------------------------------------------------------------------------
# Выход из подвала → день пройден
# ---------------------------------------------------------------------------
def test_day3_exit_completes_day_after_climb_and_fade(app):
    from game.game.day3 import DAY_END_DELAY, STAIR_CLIMB_DURATION
    from game.scenes.main_menu import MainMenuScene
    d = _day3(app)
    d.shop_opened = True
    d.px, d.py = 95.5, 69.5
    d.update(0.016, _FakeInp())
    assert d.phase == "climb"
    # Рисуем кадры подъёма: затемнение должно реально появляться и не падать.
    surf = pygame.Surface((1280, 720))
    for _ in range(int(STAIR_CLIMB_DURATION / 0.05) + 2):
        d.update(0.05, _FakeInp())
        d.draw(surf)
    assert d.phase == "black"
    from game.game.day3 import FADE_DURATION
    for _ in range(int(FADE_DURATION / 0.05) + 3):
        d.update(0.05, _FakeInp())
    assert d._fade_alpha() == 255
    for _ in range(int(DAY_END_DELAY / 0.1) + 3):
        d.update(0.1, _FakeInp())
    # День 3 пройден в профиле, и fade ведёт в главное меню (не на выбор дня).
    assert 3 in app.profile.data["story"]["completed"]
    assert isinstance(app.scene, MainMenuScene)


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


def test_day3_shop_music_resumes_offset_after_reopen(app):
    """После закрытия и повторного открытия магазина песня продолжается
    с сохранённой секунды, а не начинается заново."""
    d = _day3(app)
    d.enter()
    d.dialog_ctrl.stop()
    d._start_shop_music()
    assert d.app.music.current_track == "shop"
    d.app.music.song_time = float(d.app.music.shop_duration) + 7.0
    d._stop_shop_music()
    assert d.app.music.current_track == "basement_l3"
    d._start_shop_music()
    assert d.app.music.current_track == "shop"
    assert d.app.music.song_time == pytest.approx(7.0), \
        "трек магазина продолжился с той же секунды, а не с начала"


def test_day3_closing_shop_does_not_start_l03(app):
    """Закрытие витрины посреди магазина НЕ включает песню Дня 3 (L03):
    раньше `_close_shop` сразу звал `_stop_shop_music`, и L03 стартовал,
    хотя игрок стоял у Навального. L03 возвращается, только когда игрок
    сам вышел из комнаты магазина за двери."""
    d = _day3(app)
    d.enter()
    d.dialog_ctrl.stop()
    d._reveal_shop()
    assert d.app.music.current_track == "shop"
    nv = d.map["navalniy"][0]
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 3.5
    d.update(0.016, _FakeInp())
    assert d._shop_music_on and d._shop_visited
    # Поговорить (E на дистанции), пропустить диалог, закрыть магазин (Esc).
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert d.dialog_ctrl.active
    d.dialog_ctrl.skip_all()
    assert d.phase == "shop" and d.app.music.current_track == "shop"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.phase == "walk"
    assert d._shop_music_on and d.app.music.current_track == "shop", \
        "после закрытия магазина песня Дня 3 включаться не должна"
    for _ in range(5):
        d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "shop", "стоя в магазине играет магазинная песня"
    # Ушёл от Навального далеко — теперь L03 возвращается как положено.
    d.px, d.py = nv["x"] + 0.5, nv["y"] - 12.5
    d.update(0.016, _FakeInp())
    assert not d._shop_music_on
    assert d.app.music.current_track == "basement_l3"


def test_day3_shop_room_zone_covers_shop_and_stairs(app):
    """Комната магазина (музыкальная зона песни магазина): лавка, зал, подход
    к лестнице и сами двери — внутри; коридоры, туалет, северная полоса
    и спавн — снаружи. Наружу из комнаты ведут только двери — утечек
    заливки в проходимые коридоры нет."""
    d = _day3(app)
    room = d._shop_room_cells
    assert room, "комната магазина посчиталась"
    for cell in [(82, 72), (83, 73), (82, 76), (86, 72), (90, 80),
                 (95, 70), (95, 71), (97, 87), (97, 88), (98, 88), (86, 79)]:
        assert cell in room, f"клетка {cell} — внутри комнаты магазина"
    for cell in [(97, 89), (97, 90), (98, 89), (85, 79), (83, 79),
                 (82, 67), (82, 59), (76, 72), (80, 85), (5, 5), (83, 102)]:
        assert cell not in room, f"клетка {cell} — снаружи комнаты магазина"
    assert len(room) < 800, "заливка не утекла в лабиринт"
    # У каждого соседа комнаты снаружи — стена (кроме порогов дверей наружу).
    for (x, y) in room:
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) in room or (nx, ny) in d._door_cells:
                continue
            if (x, y) in d._door_cells:
                continue   # порог двери наружу — законный выход из магазина
            assert d._cell_blocked(nx, ny), \
                f"утечка комнаты в проходимую клетку {(nx, ny)}"


def test_day3_shop_music_plays_until_stairs_after_closing(app):
    """Сценарий из репорта: подошёл → поговорил (E) → пропустил → закрыл (Esc) →
    пошёл к лестнице. Песня магазина играет ВСЮ дорогу по комнате (лестница —
    в той же комнате), L03 не включается, пока игрок не вышел за двери."""
    d = _day3(app)
    d.enter()
    d.dialog_ctrl.stop()
    d._reveal_shop()
    nv = d.map["navalniy"][0]
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 0.5
    d.update(0.016, _FakeInp())
    # Поговорить, пропустить диалог, закрыть магазин.
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert d.dialog_ctrl.active
    d.dialog_ctrl.skip_all()
    assert d.phase == "shop"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.phase == "walk"
    assert d.app.music.current_track == "shop"
    # Идём через зал к лестнице — всё ещё внутри комнаты магазина.
    for cell in [(83, 73), (86, 73), (90, 75), (90, 80), (93, 75), (95, 71), (95, 70)]:
        assert cell in d._shop_room_cells
        d.px, d.py = cell[0] + 0.5, cell[1] + 0.5
        d.update(0.016, _FakeInp())
        assert d.app.music.current_track == "shop", \
            f"в комнате магазина (клетка {cell}) играет песня магазина, а не L03"
    # У лестницы — тоже песня магазина (выход — в той же комнате).
    assert d.phase == "walk"
    assert d._shop_music_on and d._shop_visited


def test_day3_l03_returns_only_after_leaving_shop_room(app):
    """L03 возвращается, только когда игрок вышел из комнаты магазина за двери;
    шаг обратно внутрь — и песня магазина продолжается."""
    d = _day3(app)
    d.enter()
    d.dialog_ctrl.stop()
    d._reveal_shop()
    d.px, d.py = 90.5, 80.5
    d.update(0.016, _FakeInp())
    assert d._shop_visited and d.app.music.current_track == "shop"
    # К дверям и наружу: порог дверей — ещё магазин, шаг в коридор — уже L03.
    d.px, d.py = 97.5, 88.5
    d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "shop", "в дверях магазина — песня магазина"
    d.px, d.py = 97.5, 89.5
    d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "basement_l3", \
        "вышел из магазина в коридор — вернулся L03"
    assert not d._shop_music_on
    d.px, d.py = 97.5, 90.5
    d.update(0.016, _FakeInp())
    assert d.app.music.current_track == "basement_l3"
    # Вернулся внутрь — песня магазина снова играет.
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    assert d._shop_music_on and d.app.music.current_track == "shop"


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


def test_story_pauses_look_identical_across_days(app):
    """Паузы Дней 1/2/3 одинаковы: те же подписи, стили, геометрия и иконки."""
    from game.game.day1 import StoryDay1Scene
    from game.game.day2 import StoryDay2Scene
    from game.ui.widgets import Button
    scenes = [StoryDay1Scene(app), StoryDay2Scene(app), _day3(app)]
    layouts = []
    for day_n, scene in enumerate(scenes, start=1):
        app.set_scene(scene)
        scene._open_pause()
        assert scene.paused
        assert [b.id for b in scene._pause_buttons] == [
            f"day{day_n}_pause_resume", f"day{day_n}_pause_restart",
            f"day{day_n}_pause_settings", f"day{day_n}_pause_menu"]
        layouts.append([
            (b.text, b.style, b.font_size, (b.rect.x, b.rect.y, b.rect.w, b.rect.h))
            for b in scene._pause_buttons])
        # Отрисовка каждой кнопки должна загрузить её иконку из пака —
        # раньше у Дней 2/3 маппинга в Button.icon_map не было вовсе.
        surf = pygame.Surface((1280, 720), pygame.SRCALPHA)
        for btn in scene._pause_buttons:
            btn.draw(surf, app)
    assert layouts[0] == layouts[1] == layouts[2], "паузы всех дней должны совпадать пиксель-в-пиксель по раскладке"
    for icon_name in ("arrow_play", "arrow_refresh", "settings_gear", "arrow_left"):
        assert Button._icons.get(icon_name) is not None, f"иконка {icon_name} не загрузилась"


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
    # Стартуем с верхней клетки лестницы и спускаемся к магазину.
    assert d.phase == "descend"
    top_cell = min(d._stairs_cells, key=lambda c: c[1])
    assert math.hypot(d.px - (top_cell[0] + 0.5), d.py - (top_cell[1] + 0.5)) < 1.0, \
        "стартовая позикция — вершина лестницы"
    # Прогнать спуск: игрок должен дойти до магазина и открыть диалог.
    # Спуск — непрерывная ходьба по пути от лестницы, БЕЗ телепорта:
    # ни на одном кадре игрок не смещается больше чем на малый шаг.
    positions = [(d.px, d.py)]
    for _ in range(600):
        if d.phase != "descend":
            break
        d.update(0.03, _FakeInp())
        positions.append((d.px, d.py))
    jumps = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(positions, positions[1:])]
    assert jumps and max(jumps) < 0.6, "по ходу спуска нет телепорта"
    # Автопилота к Навальному НЕТ: анимация спускает только по лестнице на
    # клетку под ней (95,70), дальше игрок идёт сам — диалога и разговора
    # насильно не начинается.
    assert len(d._descend_path) == 2, "автопилот — только спуск по лестнице"
    assert d.phase == "walk", "после спуска — обычная ходьба, без авто-диалога"
    assert not d.dialog_ctrl.active and not d.shop_opened, "разговор не навязывается"
    assert (round(d.px, 2), round(d.py, 2)) == (95.5, 70.5), \
        "игрок стоит на свободной клетке под лестницей и может идти сам"
    assert d._open_door_cells == set(), "дверь обратно в лабиринт закрыта"
    for (x, y) in d._door_cells:
        assert d._blocked(x + 0.5, y + 0.5)
    # Даже после диалога с Навальным двери не открываются — в больницу не вернуться.
    shop_trig = next(i for i, t in enumerate(d.map["triggers"]) if t.get("after") == "shop")
    d._fire(shop_trig)
    d.dialog_ctrl.skip_all()
    assert d._open_door_cells == set(), "из магазина нельзя выйти обратно в больницу"
    for (x, y) in d._door_cells:
        assert d._blocked(x + 0.5, y + 0.5)
    # Пока открыта витрина магазина (phase == "shop"), лестница не срабатывает.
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
    assert overlay.items[-1]["enabled"] is True, "магазин должен быть доступен из оверлея «Музеи»"
    assert overlay.buttons[-1].enabled is True


def test_museums_shop_card_opens_navalniy_shop(app):
    """После Дня 3 нажатие на «Магазин» перебрасывает прямо к Навальному."""
    from game.game.day3 import StoryDay3Scene
    from game.scenes.main_menu import MainMenuScene
    from game.ui.museums_overlay import MuseumsOverlay
    app.profile.data["story"] = {"day": 4, "done": [], "completed": [1, 2, 3]}
    assert app.is_shop_unlocked() is True
    menu = MainMenuScene(app)
    app.set_scene(menu)
    menu.museums_overlay = MuseumsOverlay(app)
    assert menu.museums_overlay.items[-1]["enabled"] is True
    assert menu.museums_overlay.buttons[-1].enabled is True
    menu.museums_overlay.choose("shop")
    assert isinstance(app.scene, StoryDay3Scene)
    assert app.scene.shop_entry is True
    assert app.scene.navalniy_visible, "игрок попадает сразу к Навальному"
    for (x, y) in app.scene._door_cells:
        assert app.scene._blocked(x + 0.5, y + 0.5), "назад в больницу двери закрыты"


def test_open_section_shop_route(app):
    app.profile.data["story"] = {"day": 4, "done": [], "completed": [1, 2, 3]}
    scene = app.open_section("shop")
    from game.game.day3 import StoryDay3Scene
    assert isinstance(scene, StoryDay3Scene) and scene.shop_entry


# ---------------------------------------------------------------------------
# Настройки из паузы Дня 3 возвращают в игру, а не в главное меню
# ---------------------------------------------------------------------------
def test_day3_pause_settings_return_to_game(app):
    from game.scenes.settings_menu import SettingsScene
    d = _day3(app)
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.paused
    d._open_settings_from_pause()
    assert isinstance(app.scene_stack[-1], SettingsScene)
    settings = app.scene_stack[-1]
    assert settings.on_back is not None, "у настроек должен быть путь назад в игру"
    settings.go_back()
    assert not app.scene_stack, "настройки закрываются, стек пуст"
    assert app.scene is d, "возвращаемся в тот же день 3, а не в главное меню"
    assert d.paused, "игра ждёт в паузе"


# ---------------------------------------------------------------------------
# Тексты и панель заданий
# ---------------------------------------------------------------------------
def test_day3_intro_and_maze_dialogues_are_short(app):
    d = _day3(app)
    intro = d.map["triggers"][0]["lines"]
    maze = d.map["triggers"][1]["lines"]
    assert [l["text"] for l in intro] == ["где я?"]
    assert [l["text"] for l in maze] == ["(лабиринт какой-то бесконечный)"]
    assert all(l.get("name") == "димас ботяра" for l in intro + maze)


def test_day3_quest_description_is_not_truncated(app):
    from tests.helpers import capture_rendered_texts
    from game.data.story_day3 import DAY3_GOALS
    d = _day3(app)
    d.dialog_ctrl.stop()
    surf = pygame.Surface((1280, 720))
    with capture_rendered_texts() as texts:
        d.draw(surf)
    desc = DAY3_GOALS[0][1]
    joined = " ".join(texts)
    assert "лестницы" in joined and "подвала" in joined, f"описание цели видно не целиком: {desc!r}"
    assert not any(t.endswith("подв…") or t.endswith("подв") for t in texts), "текст не должен обрываться"


# ---------------------------------------------------------------------------
# Механика слоёв: пол, иконки и декор без коллизий в ней не участвуют
# ---------------------------------------------------------------------------
def test_day3_layering_skips_floor_icons_and_non_solid_decor(app):
    from game.map_editor import _tile_types, cell_blocked
    d = _day3(app)
    m = d.map
    floor_cell = next((x, y) for y in range(m["height"]) for x in range(m["width"])
                      if not cell_blocked(m, x, y, visible_only=True)
                      and _tile_types().get(d.map["layers"][0]["tiles"][y][x]) == "floor")
    assert d._is_floor_tile(floor_cell[0], floor_cell[1], m["layers"][0]["tiles"][floor_cell[1]][floor_cell[0]])
    wall_cell = next((x, y) for y in range(m["height"]) for x in range(m["width"])
                     if cell_blocked(m, x, y, visible_only=True))
    assert not d._is_flat_tile(m, wall_cell[0], wall_cell[1], 637), "стены остаются в Y-сортировке"
    icon_cell = next((x, y) for y in range(m["height"]) for x in range(m["width"])
                     if not cell_blocked(m, x, y, visible_only=True)
                     and _tile_types().get(m["layers"][1]["tiles"][y][x]) in ("icon", "decor"))
    idx = m["layers"][1]["tiles"][icon_cell[1]][icon_cell[0]]
    assert d._is_flat_tile(m, icon_cell[0], icon_cell[1], idx), "иконки/декор без коллизии рисуются плоско"


def test_day3_player_sprite_is_pixel_nearest(app):
    """Мыла больше нет: кадр димаса масштабируется nearest-neighbor."""
    from game.map_editor import player_frame, scaled_player
    app.settings.set("show_blood", False, save=False)
    img = player_frame(app, "down", False, 0.0, blood_ratio=None)
    scaled = scaled_player(img, 64)
    w = max(1, int(img.get_width() * 64 / max(1, img.get_height())))
    expected = pygame.transform.scale(img, (w, 64))
    assert pygame.image.tobytes(scaled, "RGBA") == pygame.image.tobytes(expected, "RGBA")


def test_day2_pause_settings_also_return_to_game(app):
    """Та же ошибка была и во Дне 2 — теперь настройки из паузы возвращают в игру."""
    from game.game.day2 import StoryDay2Scene
    from game.scenes.settings_menu import SettingsScene
    d = StoryDay2Scene(app)
    app.set_scene(d)
    d.paused = True
    d._open_settings_from_pause()
    assert isinstance(app.scene_stack[-1], SettingsScene)
    app.scene_stack[-1].go_back()
    assert not app.scene_stack
    assert app.scene is d, "настройки из паузы Дня 2 не должны выбрасывать в главное меню"
    assert d.paused
