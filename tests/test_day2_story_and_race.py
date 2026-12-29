# -*- coding: utf-8 -*-
"""День 2 сюжета: ведро → полив (тазик пустеет) → урожай (макс. 2 в руках) → ящики →
питбайк → гонка «ГАЗЯВА» (светофор на 5-й секунде, 3 круга, вылеты) → арена →
скриптованная смерть от усиленного Сергея (nightmare ×8 атак, реген 20/с, без читов/сдачи).
"""
from __future__ import annotations

import math

import pytest
import pygame

from game.core.config import MODE_ANYA
from game.data.story_day2 import RACE_CRASH_PHRASES, SERGEY_DAY2_DIALOGUE
from game.game.house import basin_rect, bed_rects, shed_rect


def _day2(app, on_done=None):
    from game.game.day2 import StoryDay2Scene
    d = StoryDay2Scene(app, on_done=on_done)
    app.set_scene(d)
    return d


def _door():
    shed = shed_rect()
    return pygame.Vector2(shed.centerx, shed.bottom)


def _at(d, pos) -> None:
    d.player_pos.update(float(pos.x), float(pos.y))


class _FakeInp:
    """Минимальный ввод для гонки: ничего не нажато."""

    def scancode_down(self, sc):
        return False

    def movement_vector(self, bindings):
        return pygame.Vector2(0, 0)


# ---------------------------------------------------------------------------
# Доступ: день 2 открывается только после дня 1
# ---------------------------------------------------------------------------
def test_day2_locked_until_day1_done(app):
    from game.scenes.story import StoryDaySelectScene
    sel = StoryDaySelectScene(app)
    app.set_scene(sel)
    assert 2 in StoryDaySelectScene.READY_DAYS
    assert sel._unlocked() == 1
    sel._choose(2)
    assert app.scene is sel, "день 2 нельзя начать до прохождения дня 1"
    # И напрямую через app.start_story_day — тоже нельзя (гарантия не только в UI).
    app.start_story_day(2)
    assert isinstance(app.scene, StoryDaySelectScene)


def test_day2_opens_after_day1(app):
    from game.game.day2 import StoryDay2Scene
    from game.scenes.story import StoryDaySelectScene
    app.profile.data["story"] = {"day": 2, "done": [], "completed": [1]}
    sel = StoryDaySelectScene(app)
    app.set_scene(sel)
    assert sel._unlocked() >= 2
    sel._choose(2)
    assert isinstance(app.scene, StoryDay2Scene)


# ---------------------------------------------------------------------------
# Старт дня: Сергей не виден, грядки вскопаны, тазик полон
# ---------------------------------------------------------------------------
def test_day2_start_state(app):
    d = _day2(app)
    assert d._current_goal() == "bucket"
    assert d.sergey_present is False
    assert d.basin_empty is False
    assert d.watered == set()
    assert d.harvested == set()
    assert d.held_crops == [] and d.held_tool is None
    assert len(d.dug) == len(bed_rects())
    assert len(d.ground_tools) == 1 and d.ground_tools[0]["id"] == "bucket"


def test_shed_gives_only_the_bucket(app):
    d = _day2(app)
    _at(d, _door())
    d._interact()
    assert d.phase == "shed"
    assert d._shed_inside_dur == 2.0
    for _ in range(400):
        d._update_shed(0.1)
        if d.phase != "shed":
            break
    assert d.phase == "farm"
    bucket = d._ground_bucket()
    assert bucket is not None
    assert d._current_goal() == "bucket", "цель закроется подбором ведра"
    _at(d, bucket["pos"])
    d._interact()
    assert d.held_tool == "bucket"
    assert d._current_goal() == "water"


# ---------------------------------------------------------------------------
# Полив: два набора воды — и тазик пустой (спрайты переключаются)
# ---------------------------------------------------------------------------
def _to_water_goal(d):
    d.done_goals.add("bucket")
    d.goal_index = d.goal_order.index("water")
    d.held_tool = "bucket"
    d.water_charges = 0


def _fill_basin(d):
    basin = basin_rect()
    _at(d, pygame.Vector2(basin.centerx, basin.centery))
    d._interact()


def _water_bed(d, i):
    bed = bed_rects()[i]
    _at(d, pygame.Vector2(bed.centerx, bed.centery))
    d._interact()


def test_basin_empties_on_second_fill_and_water_completes(app):
    d = _day2(app)
    _to_water_goal(d)
    _fill_basin(d)
    assert d.water_charges == 2 and d.basin_fills == 1 and d.basin_empty is False
    _water_bed(d, 0)
    _water_bed(d, 1)
    assert d.water_charges == 0
    _fill_basin(d)
    assert d.basin_fills == 2 and d.basin_empty is True, "второй набор опустошает тазик"
    assert d.water_charges == 2
    _water_bed(d, 2)
    _water_bed(d, 3)
    assert d._current_goal() == "harvest"
    # Третий набор невозможен: тазик пуст.
    d.water_charges = 0
    _fill_basin(d)
    assert d.water_charges == 0


# ---------------------------------------------------------------------------
# Руки: урожай и ведро одновременно — нельзя; растений можно выкинуть — нельзя
# ---------------------------------------------------------------------------
def _to_harvest_goal(d, holding_bucket=True):
    d.done_goals.update({"bucket", "water"})
    d.goal_index = d.goal_order.index("harvest")
    d.watered = set(range(len(bed_rects())))
    d.held_tool = "bucket" if holding_bucket else None
    d.held_crops = []


def _harvest_bed(d, i):
    bed = bed_rects()[i]
    _at(d, pygame.Vector2(bed.centerx, bed.centery))
    d._interact()


def test_harvest_hand_rules(app):
    d = _day2(app)
    _to_harvest_goal(d, holding_bucket=True)
    _harvest_bed(d, 0)
    assert d.harvested == set() and d.held_crops == [], "с ведром в руках урожай не собирается"

    d._drop_held()  # ведро — на землю (это можно)
    assert d.held_tool is None
    _harvest_bed(d, 0)
    assert d.held_crops == ["tomato"]
    d._drop_held()  # растения выкинуть НЕЛЬЗЯ
    assert d.held_crops == ["tomato"], "G не должен выбрасывать растения из рук"
    _harvest_bed(d, 1)
    assert len(d.held_crops) == 2
    _harvest_bed(d, 2)  # третьему взяться некуда: руки полны
    assert 2 not in d.harvested and len(d.held_crops) == 2

    # Ведро с растениями в руках не подобрать (баг «растение + предмет» невозможен).
    bucket = d._ground_bucket()
    assert bucket is not None
    _at(d, bucket["pos"])
    d._interact()
    assert d.held_tool is None and len(d.held_crops) == 2


def test_crates_deposit_without_entering_shed(app):
    d = _day2(app)
    _to_harvest_goal(d, holding_bucket=False)
    _harvest_bed(d, 0)
    _harvest_bed(d, 1)
    _at(d, _door())
    d._interact()
    assert d.phase == "farm", "в ящики складываем НЕ заходя в сарай"
    assert d.held_crops == [] and d.crates_filled == 2 and len(d.deposited_crops) == 2
    assert d._current_goal() == "harvest", "цель ящиков ещё не активна и не закрылась раньше времени"
    _harvest_bed(d, 2)
    _harvest_bed(d, 3)
    assert d._current_goal() == "crates"
    _at(d, _door())
    d._interact()
    assert d.crates_filled == 4 and d._current_goal() == "bike"


# ---------------------------------------------------------------------------
# Питбайк из сарая (3 секунды внутри) и старт гонки
# ---------------------------------------------------------------------------
def _to_bike_goal(d):
    d.done_goals.update({"bucket", "water", "harvest", "crates"})
    d.goal_index = d.goal_order.index("bike")
    d.crates_filled = 4
    d.held_tool = None
    d.held_crops = []


def _run_shed_autopilot(d):
    for _ in range(600):
        if d.phase != "shed":
            break
        d._update_shed(0.1)


def test_bike_retrieval_takes_three_seconds_inside(app):
    d = _day2(app)
    _to_bike_goal(d)
    _at(d, _door())
    d._interact()
    assert d.phase == "shed" and d._shed_inside_dur == 3.0
    d._shed_step = 1
    d._shed_t = 2.5
    d._update_shed(0.1)
    assert d._shed_step == 1, "2.5 с мало — внутри сидим 3 секунды"
    _run_shed_autopilot(d)
    assert d.bike_available is True
    assert d._current_goal() == "race"


def test_pitbike_wheels_are_vertical_top_down_not_side_discs():
    """Питбайк рисуется строго сверху: колёса стоят ВЕРТИКАЛЬНО и видны
    ребром — узкими капсулами вдоль езды с чёрными концами шин спереди/
    сзади. Регрессия: раньше колёса были кругами со спицами и ступицей
    (вид сбоку), и байк выглядел лежащим плашмя на земле."""
    from game.game.day2 import build_pitbike_surface

    s = build_pitbike_surface()
    assert s.get_size() == (72, 112), "кадр байка не меняем — повороты/кэш сцены на него рассчитаны"

    def px(x, y):
        return s.get_at((x, y))

    # Концы шин по центральной линии (впереди переднего и позади заднего
    # крыла) — чёрная резина, а не красное крыло/пластик поверх неё.
    for y in (5, 107):
        c = px(36, y)
        assert c.a > 200 and max(c[:3]) < 70, (y, tuple(c))

    # Поперёк в ряду передней оси — УЗКАЯ шина с вилкой (раньше круг ~30px).
    row = [px(x, 18).a > 10 for x in range(s.get_width())]
    left = 36
    while left > 0 and row[left - 1]:
        left -= 1
    right = 36
    while right < s.get_width() - 1 and row[right + 1]:
        right += 1
    assert 14 <= right - left + 1 <= 22, (left, right)

    # В центрах бывших ступиц-«монет» нет светло-серых кругов со спицами.
    for y in (18, 93):
        c = px(36, y)
        assert not (c[0] > 140 and c[1] > 140 and c[2] > 140
                    and max(c[:3]) - min(c[:3]) < 25), (y, tuple(c))

    # Руль — поперечная труба, чёрные грипсы по краям.
    for x in (12, 60):
        c = px(x, 41)
        assert c.a > 200 and max(c[:3]) < 60, (x, tuple(c))
    # Подножки торчат вбок от двигателя.
    for x in (18, 54):
        c = px(x, 72)
        assert c.a > 200 and max(c[:3]) < 60, (x, tuple(c))
    # Глушитель справа — серебристая капсула вдоль езды.
    c = px(53, 92)
    assert c.a > 200 and min(c[:3]) > 150, tuple(c)
    # Бак по центру — красный.
    c = px(36, 52)
    assert c[0] > 150 and c[0] > c[1] + 80, tuple(c)


def test_race_starts_on_green_at_five_seconds(app):
    d = _day2(app)
    _to_bike_goal(d)
    d.done_goals.add("bike")
    d.goal_index = d.goal_order.index("race")
    d.bike_available = True
    _at(d, d.bike_pos)
    d._interact()
    assert d.phase == "race_countdown"
    assert app.music.current_track == "gazyava"
    assert app.music.song_time == pytest.approx(10.76, abs=0.01), "гонка начинается со строки 00:10.76"
    for _ in range(60 * 6):
        d._update_race(1.0 / 60.0, _FakeInp(), d._bindings())
        if d.phase == "race":
            break
    assert d.phase == "race"
    assert d.countdown_t >= 5.0


def test_gazyava_subtitles_single_line_and_settings(tmp_path, app):
    from game.game.subtitles import SubtitleRenderer
    lrc = tmp_path / "ГАЗЯВА.txt"
    lrc.write_text("[00:10.76]строка гонки раз\n[00:13.00]строка гонки два\n[00:15.00]\n",
                   encoding="utf-8")
    r = SubtitleRenderer(app.fonts, app.settings, lrc, single_line=True)
    cue = r.active_cue(11.0)
    assert cue is not None and cue.en == "строка гонки раз" and cue.ru == ""
    surf = pygame.Surface((1280, 720))
    assert r.render_to(surf, 11.0) is True
    app.settings.set("show_subtitles", False)
    assert r.render_to(surf, 11.0) is False, "выключенные субтитры не рисуются и в гонке"
    app.settings.set("show_subtitles", True)


def test_gazyava_track_prefers_ogg(app):
    # SDL_mixer не декодирует AAC в .m4a — играем конвертированный ГАЗЯВА.ogg,
    # а исходный .m4a остаётся в репозитории только как мастер-копия.
    assert app.music.gazyava_path.suffix == ".ogg"
    assert app.music.gazyava_path.exists()


def test_race_laps_rings_and_finish_shows_sergey(app):
    d = _day2(app)
    _to_bike_goal(d)
    d.done_goals.add("bike")
    d.goal_index = d.goal_order.index("race")
    d.bike_available = True
    d._set_phase("race")
    d.mounted = True
    d.race_active = True
    # Проезжаем все кольца первого круга — по кругу.
    for _lap in (1, 2):
        for ring in list(d.race_rings):
            d.bike_pos.update(ring.x, ring.y)
            d._check_rings()
        assert d.race_lap == _lap + 1 and d.ring_index == 0
    # Третий круг — финиш у сарая.
    for ring in list(d.race_rings):
        d.bike_pos.update(ring.x, ring.y)
        d._check_rings()
    assert d.phase == "arena"
    assert d.sergey_present is True, "Сергей появляется только после парковки у сарая"
    assert d.mounted is False and d.race_active is False
    assert app.music.current_track == "story_calm"


def test_fast_crash_ejects_with_a_phrase(app):
    from game.game.house import house_world_rect
    d = _day2(app)
    d.bike_available = True
    _to_bike_goal(d)
    d._set_phase("race")
    d.mounted = True
    house = house_world_rect()
    d.bike_pos.update(house.left - 220.0, float(house.centery))
    d.bike_heading = math.pi / 2.0  # на восток — прямо в дом
    d.bike_vel.update(540.0, 0.0)
    inp = _FakeInp()
    for _ in range(120):
        d._update_bike(1.0 / 60.0, inp)
        if d.ejected:
            break
    assert d.ejected is True
    assert d.crash_phrase in RACE_CRASH_PHRASES
    assert d.crash_phrase_t > 0.0
    for _ in range(120):
        d._update_eject(1.0 / 60.0)
        if not d.ejected:
            break
    assert d.ejected is False


# ---------------------------------------------------------------------------
# Скриптованный бой Дня 2
# ---------------------------------------------------------------------------
class _StubDay:
    def __init__(self):
        self.results = []

    def on_story_fight_return(self, result):
        self.results.append(result)


def _day2_fight(app):
    app.settings.set("companion_choice", MODE_ANYA)
    app.settings.set("difficulty", "easy")  # сюжету сложность не указ
    stub = _StubDay()
    b = app.start_story_fight(stub, day=2)
    app.scene = b
    return b, stub


def test_day2_fight_is_nightmare_x8_with_regen(app):
    b, _stub = _day2_fight(app)
    assert b.scripted_death is True
    assert b._story_melee_only() is False
    preset = b._preset()
    assert preset["boss_hp"] == 21600
    assert preset["damage"] == pytest.approx(1.50)
    assert preset["projectile_speed"] == pytest.approx(1.32)
    assert preset["attacks"] == 8
    assert b.boss_max_hp == 21600.0
    # Ротация — настоящий бой, а не «только ближний удар».
    picks = {b._pick_next_attack() for _ in range(60)}
    assert len(picks) > 3
    # Реген 20 HP/с.
    b.boss_hp = 10000.0
    b._update_boss(0.5)
    assert 10000.0 < b.boss_hp <= 10010.01


def test_day2_fight_no_surrender_no_console_cheats(app):
    from game.core.config import ARENA_SAFE_RADIUS
    b, _stub = _day2_fight(app)
    b.player_pos.update(0.0, ARENA_SAFE_RADIUS + 80.0)  # зона сдачи
    b._check_surrender_zone()
    assert b.surrender_ask is False
    b._open_surrender_confirm()
    assert b.surrender_ask is False
    b._update_zone_hint(1.0)
    assert b._zone_hint_t == 0.0
    # Читы в консоли не работают совсем.
    hp0 = b.boss_hp
    app.console.execute("killboss")
    assert b.boss_hp == hp0
    app.console.execute("god on")
    assert b.cheat_god is False
    app.console.execute("bosshealth 1")
    assert b.boss_hp == hp0


def test_day2_death_grants_achievement_and_completes_day(app):
    from game.game.day2 import StoryDay2Scene
    b, stub = _day2_fight(app)
    assert b._story_exit_result() == "scripted_death"
    d = StoryDay2Scene(app)
    stub.on_story_fight_return = d.on_story_fight_return  # как настоящий выход из боя
    _ = b
    app._story_fight_exit(d, "scripted_death")
    assert app.profile.is_unlocked("day2_scripted_death")
    assert d.phase == "black"
    d._complete_day()
    assert 2 in app.profile.data["story"]["completed"]


# ---------------------------------------------------------------------------
# Диалог Дня 2 — дословно
# ---------------------------------------------------------------------------
def test_day2_dialogue_verbatim():
    texts = [(l["who"], l.get("think", False), l["text"]) for l in SERGEY_DAY2_DIALOGUE]
    assert texts[0][2] == "Серёга?"
    assert texts[1][2] == "Что с тобой стало?"
    assert "Съебал на парашу! Это теперь моя дача" in [t for _, _, t in texts]
    assert "Будешь спрошен прямо сейчас" in [t for _, _, t in texts]
    thinks = [t for _, think, t in texts if think]
    assert thinks[0] == "(да он опять хуйца соснет!)"
    assert thinks[1].startswith("(хотя, теперь он ТОЧНО выглядит")
    assert texts[-1][2].startswith("Да тебе ж пиздец!")


# ---------------------------------------------------------------------------
# Отрисовка не падает ни на одном этапе
# ---------------------------------------------------------------------------
def test_day2_draw_smoke_each_stage(app):
    d = _day2(app)
    surf = pygame.Surface((1280, 720))
    d.draw(surf)
    d.basin_empty = True
    d.draw(surf)
    _to_harvest_goal(d, holding_bucket=False)
    _harvest_bed(d, 0)
    d.draw(surf)
    _to_bike_goal(d)
    _at(d, _door())
    d._interact()
    _run_shed_autopilot(d)
    d.draw(surf)  # байк стоит у сарая, кольца на земле
    d.done_goals.add("bike")
    d.goal_index = d.goal_order.index("race")
    _at(d, d.bike_pos)
    d._interact()
    d.draw(surf)  # обратный отсчёт + светофор
    d._set_phase("race")
    d.countdown_t = 5.0
    d.mounted = True
    d.bike_vel.update(300.0, 0.0)
    d.draw(surf)  # гонка: HUD + питбайк под игроком
    d._eject_from_bike()
    d.draw(surf)  # вылет + фраза сверху
    d._finish_race()
    d.draw(surf)  # Сергей виден на арене


def test_day2_sergey_strong_form_is_battle_sticker(app):
    """Сильная форма Дня 2 — обычный боевой стикер из assets/sergey (как в бою),
    а не слабые пиксельки из assets/sergey/weak (те — только для Дня 1)."""
    from game.game.story_sprites import strong_sergey_surface

    im = strong_sergey_surface(app)
    assert im is not None
    assert im is app.assets.sergey["areyouserious"]
    assert im.get_height() > 100, "боевой силуэт ~152px против weak-кадра 56px"
    d = _day2(app)
    d._set_phase("arena")
    d.sergey_present = True
    d.draw(pygame.Surface((1280, 720)))  # арена с сильным Сергеем рисуется без падений
