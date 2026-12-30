# -*- coding: utf-8 -*-
"""День 3: катсцена первой встречи с Алексеем Навальным при первом входе
в магазин + глобальное правило скипа диалогов.

Скип (Esc/Tab/кнопка) больше не бросает игрока в конец диалога, если по
сценарию впереди есть выбор: он ведёт на ближайшую реплику-выбор, а выбор
игрок делает сам. Катсцена: Навальный сам идёт от лавки к димасу у входа,
здоровается («О, явился!..» + «Проходи!»), ведёт его автопилотом следом
за собой к лавке — и основной диалог первой встречи (два выбора, первый —
с ветками реплик димаса; финальный «Посмотреть ассортимент» / «Не сейчас»
решает, откроется ли витрина) идёт уже там, а не на пороге.
"""
from __future__ import annotations

import math

import pygame
import pytest

from game.data.story_day3 import (DAY3_FIRST_MEETING, SHOP_DECLINE_CHOICE,
                                  SHOP_OPEN_CHOICE)
from game.game.dialogue_system import NAVALNIY_MOOD_ASSET


class _FakeInp:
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


def _day3(app):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app)
    app.set_scene(d)
    d.dialog_ctrl.stop()
    return d


def _drive_until_dialogue(d, limit=600):
    """Крутим кадры (без ввода), пока не начнётся диалог катсцены."""
    for _ in range(limit):
        if d.dialog_ctrl.active:
            return
        d.update(0.05, _FakeInp())
    raise AssertionError("катсцена встречи не дошла до диалога")


def _finish_dialogue(d, middle=0, final=0, limit=900):
    """Прокликать активный диалог до конца, выбирая заданные варианты.

    Умеет проходить и автопилот «Проходи!» (`meet_lead`) между приветствием
    у входа и основным диалогом у лавки: кадры ходьбы просто крутятся.
    """
    for _ in range(limit):
        if not d.dialog_ctrl.active:
            if d.phase in ("meet_lead", "nav_walk"):
                d.update(0.05, _FakeInp())
                continue
            return
        ctrl = d.dialog_ctrl
        if ctrl.choice_labels:
            if SHOP_DECLINE_CHOICE in ctrl.choice_labels:
                ctrl.choose(final)
            else:
                ctrl.choose(middle)
        else:
            ctrl.visible_chars = float(ctrl.current_full_len)
            ctrl.advance()
    raise AssertionError("диалог не завершился")


def _drive_to_main_meeting(d, limit=900):
    """Довести катсцену до основного диалога у лавки (мимо приветствия и автопилота)."""
    for _ in range(limit):
        if d.dialog_ctrl.active and d.dialog_ctrl.current_line is not None \
                and "кто этот мужик" in d.dialog_ctrl.current_line.get("text", ""):
            return
        if d.dialog_ctrl.active:
            ctrl = d.dialog_ctrl
            ctrl.visible_chars = float(ctrl.current_full_len)
            ctrl.advance()
        else:
            d.update(0.05, _FakeInp())
    raise AssertionError("основной диалог у лавки не начался")


def _drive_frames(d, until, limit=800):
    for _ in range(limit):
        if until():
            return
        d.update(0.05, _FakeInp())
    raise AssertionError("ожидаемое состояние не наступило")


# ---------------------------------------------------------------------------
# Контроллер: скип к выбору, ветки, легаси-поведение без выборов
# ---------------------------------------------------------------------------
def _script_with_two_choices():
    return [
        {"who": "Алексей Навальный", "text": "раз"},
        {"who": "димас ботяра", "text": "два"},
        {"who": "димас ботяра", "text": "Погоди-ка...", "is_choice_prompt": True,
         "choices": ["Твоё лицо кажется знакомым", "Я не знаю тебя"],
         "choice_branches": [
             [{"who": "димас ботяра", "text": "Твоё лицо кажется знакомым..."}],
             [{"who": "димас ботяра", "text": "Я не знаю тебя."}],
         ]},
        {"who": "Алексей Навальный", "text": "общая ветка"},
        {"who": "димас ботяра", "text": "...", "is_choice_prompt": True,
         "choices": [SHOP_OPEN_CHOICE, SHOP_DECLINE_CHOICE]},
    ]


def test_skip_lands_on_first_choice_not_on_dialogue_end(app):
    from game.game.dialogue_system import DialogueController
    done = []
    ctrl = DialogueController(app)
    ctrl.start(_script_with_two_choices(), on_complete=done.append, allow_choices=True)

    assert ctrl.skip_all() is False, "скип с выбором впереди диалог не завершает"
    assert ctrl.active and done == [], "on_complete на скипе к выбору не зовётся"
    assert ctrl.current_line["is_choice_prompt"], "скип приземлил ровно на реплику выбора"
    assert ctrl.choice_labels == ["Твоё лицо кажется знакомым", "Я не знаю тебя"]
    assert ctrl.visible_chars >= ctrl.current_full_len, "текст выбора допечатан сразу"

    # Повторный скип уже на выборе — остаёмся здесь, выбор не пропускается.
    assert ctrl.skip_all() is False
    assert ctrl.active and done == []
    assert ctrl.current_line["is_choice_prompt"]


def test_choice_branch_inserts_reply_then_common_lines(app):
    from game.game.dialogue_system import DialogueController
    done = []
    ctrl = DialogueController(app)
    ctrl.start(_script_with_two_choices(), on_complete=done.append, allow_choices=True)
    ctrl.skip_all()
    ctrl.choose(1)
    assert ctrl.active and done == [], "промежуточный выбор диалог не заканчивает"
    assert ctrl.current_line["text"] == "Я не знаю тебя.", "после выбора — реплика ветки"
    # Дальше — общая реплика, потом финальный выбор.
    ctrl.visible_chars = float(ctrl.current_full_len)
    ctrl.advance()
    assert ctrl.current_line["text"] == "общая ветка"
    # Скип отсюда ведёт на финальный выбор, а не в конец.
    assert ctrl.skip_all() is False
    assert ctrl.choice_labels == [SHOP_OPEN_CHOICE, SHOP_DECLINE_CHOICE]
    ctrl.choose(0)
    assert not ctrl.active and len(done) == 1
    info = done[0]
    assert info["choice_index"] == 0 and info["choice_text"] == SHOP_OPEN_CHOICE
    assert info["skipped"] is False
    assert [c["choice_text"] for c in info["choice_history"]] == [
        "Я не знаю тебя", SHOP_OPEN_CHOICE]


def test_skip_without_choices_still_ends_dialogue(app):
    from game.game.dialogue_system import DialogueController
    done = []
    ctrl = DialogueController(app)
    ctrl.start([{"who": "Сергей", "text": "раз"}, {"who": "Сергей", "text": "два"}],
               on_complete=done.append)
    assert ctrl.skip_all() is True
    assert not ctrl.active
    assert done == [{"skipped": True}]


def test_skip_to_terminal_choice_keeps_legacy_finish(app):
    """Интро/День 1: выбор в последней реплике. Скип ведёт на него, выбор —
    завершает диалог с choice_index (прежний контракт on_complete)."""
    from game.game.dialogue_system import DialogueController
    done = []
    ctrl = DialogueController(app)
    ctrl.start([
        {"who": "Сергей", "text": "реплика"},
        {"who": "димас ботяра", "text": "...", "is_choice_prompt": True,
         "choices": ["раз", "два"]},
    ], on_complete=done.append, allow_choices=True)
    assert ctrl.skip_all() is False
    assert ctrl.active and ctrl.choice_labels == ["раз", "два"]
    ctrl.choose(1)
    assert not ctrl.active
    assert done[0]["choice_index"] == 1 and done[0]["skipped"] is False


# ---------------------------------------------------------------------------
# Данные первой встречи
# ---------------------------------------------------------------------------
def test_first_meeting_script_shape_and_choices(app):
    lines = DAY3_FIRST_MEETING
    texts = [ln["text"] for ln in lines]
    prompts = [ln for ln in lines if ln.get("is_choice_prompt")]
    assert len(prompts) == 2
    assert prompts[0]["choices"] == ["Твоё лицо кажется знакомым", "Я не знаю тебя"]
    assert prompts[1]["choices"] == [SHOP_OPEN_CHOICE, SHOP_DECLINE_CHOICE]
    assert texts[0].startswith("О, явился!")
    # Второй репликой Навальный зовёт игрока за собой вглубь магазина —
    # основной разговор идёт уже у лавки, а не на пороге (сегменты режет сцена).
    assert lines[1]["who"] == "Алексей Навальный" and texts[1] == "Проходи!"
    assert "кто этот мужик" in texts[2], "мысль димаса — уже после автопилота внутрь"
    assert any(t == "Так кто ты такой?" for t in texts)
    assert any("кэшбек" in t for t in texts)
    # Ветки первого выбора — разные реплики димаса, а после вопроса идёт
    # общая реплика Навального при любом ответе.
    branches = prompts[0]["choice_branches"]
    assert branches[0][0]["text"] != branches[1][0]["text"]
    idx = lines.index(prompts[0])
    assert lines[idx + 1]["who"] == "Алексей Навальный"
    assert "сложно не знать меня" in lines[idx + 1]["text"]
    # Все реплики Навального задействуют три фото (худи/решётка/рубашка).
    nav_moods = [ln.get("mood", "default") for ln in lines
                 if ln.get("who") == "Алексей Навальный"]
    assert {NAVALNIY_MOOD_ASSET.get(m, "3") for m in nav_moods} == {"1", "2", "3"}


# ---------------------------------------------------------------------------
# Катсцена в сцене Дня 3
# ---------------------------------------------------------------------------
def test_first_entry_starts_walk_cutscene_and_navalniy_comes_to_player(app):
    d = _day3(app)
    d.enter()
    home = d._navalniy_home()
    # Игрок только зашёл в магазин (южные двери, далеко от лавки).
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    assert d.phase == "nav_walk", "первый вход в магазин запускает ходьбу Навального"
    assert d._meeting_started and d.navalniy_visible
    assert d._open_door_cells, "двери магазина открыты к началу катсцены"
    assert d.app.music.current_track == "shop"

    start_pos = (d.px, d.py)
    positions = []
    for _ in range(600):
        if d.dialog_ctrl.active:
            break
        d.update(0.05, _FakeInp())
        assert (d.px, d.py) == start_pos, "игрок на катсцене не управляется"
        if d._nav_pos is not None:
            positions.append(d._nav_pos)
    assert d.dialog_ctrl.active, "после ходьбы начинается диалог первой встречи"
    assert d.dialog_ctrl.current_line["text"].startswith("О, явился!")
    assert len(positions) > 10, "Навальный реально шёл, а не телепортировался"
    dists = [math.hypot(x - d.px, y - d.py) for x, y in positions]
    assert dists[0] > dists[-1], "Навальный приближался к игроку"
    from game.game.day3 import MEET_STOP_DIST
    assert dists[-1] == pytest.approx(MEET_STOP_DIST, abs=0.6), \
        "остановился в паре тайлов от димаса для разговора"
    for x, y in positions:
        assert not d._cell_blocked(int(math.floor(x)), int(math.floor(y))), \
            f"путь Навального через стену в клетку {(x, y)}"


def test_walk_cutscene_can_be_skipped_with_esc(app):
    d = _day3(app)
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    assert d.phase == "nav_walk"
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.dialog_ctrl.active, "Esc пропускает ходьбу сразу к диалогу встречи"
    assert d.dialog_ctrl.current_line["text"].startswith("О, явился!")


def test_prohodi_autopilot_leads_player_inside_shop(app):
    """После «Проходи!» игрок идёт автопилотом следом за Навальным к лавке."""
    from game.game.day3 import MEET_FOLLOW_GAP
    d = _day3(app)
    d.px, d.py = 97.5, 87.5
    player_start = (d.px, d.py)
    d.update(0.016, _FakeInp())
    assert d.phase == "nav_walk"
    _drive_until_dialogue(d)
    assert d.dialog_ctrl.current_line["text"].startswith("О, явился!")

    # Докликиваем приветствие: «О, явился!..» -> «Проходи!» -> автопилот.
    for _ in range(10):
        if d.phase == "meet_lead":
            break
        assert d.dialog_ctrl.active
        d.dialog_ctrl.visible_chars = float(d.dialog_ctrl.current_full_len)
        d.dialog_ctrl.advance()
    assert d.phase == "meet_lead", "после «Проходи!» димас идёт сам за Навальным"
    assert not d.dialog_ctrl.active

    home = d._navalniy_home()
    player_positions = []
    gaps = []
    for _ in range(600):
        if d.phase != "meet_lead":
            break
        d.update(0.05, _FakeInp())
        player_positions.append((d.px, d.py))
        nav = d._navalniy_pos()
        gaps.append(math.hypot(nav[0] - d.px, nav[1] - d.py))
    assert len(player_positions) > 10, "игрок реально шёл автопилотом, а не телепортировался"
    assert player_positions[0] != player_start
    dist_home = [math.hypot(x - home[0], y - home[1]) for x, y in player_positions]
    assert dist_home[-1] < dist_home[0] - 5.0, "игрок заметно продвинулся вглубь к лавке"
    assert max(gaps) == pytest.approx(MEET_FOLLOW_GAP, abs=0.6), \
        "игрок держался следом за Навальным на заданной дистанции"
    for x, y in player_positions:
        assert not d._cell_blocked(int(math.floor(x)), int(math.floor(y))), \
            f"автопилот провёл игрока сквозь стену в клетку {(x, y)}"
    # Основной диалог начался уже у лавки, а не на пороге у дверей.
    assert d.dialog_ctrl.active
    assert "кто этот мужик" in d.dialog_ctrl.current_line["text"]
    assert d._navalniy_pos() == home
    assert math.hypot(d.px - player_start[0], d.py - player_start[1]) > 8.0


def test_lead_autopilot_can_be_skipped_with_esc(app):
    d = _day3(app)
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    _drive_until_dialogue(d)
    # Скип приветствия (выборов в нём нет) сразу запускает автопилот...
    assert d.dialog_ctrl.skip_all() is True
    assert d.phase == "meet_lead"
    # ...а Esc уже в ходьбе доводит обоих до лавки и начинает основной диалог.
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.dialog_ctrl.active
    assert "кто этот мужик" in d.dialog_ctrl.current_line["text"]
    assert d._navalniy_pos() == d._navalniy_home()
    assert math.hypot(d.px - 97.5, d.py - 87.5) > 8.0, "игрок оказался в глубине магазина"


def test_meeting_accept_opens_shop_and_returns_navalniy_home(app):
    d = _day3(app)
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    _drive_until_dialogue(d)
    # Приветствие у входа: «О, явился!..» + «Проходи!» — и только потом,
    # после автопилота к лавке, основной разговор.
    assert d.dialog_ctrl.current_line["text"].startswith("О, явился!")
    _drive_to_main_meeting(d)
    home = d._navalniy_home()
    assert d._navalniy_pos() == home, "к основному диалогу Навальный уже у лавки"
    assert math.hypot(d.px - home[0], d.py - home[1]) < 6.0, \
        "игрок автопилотом дошёл вглубь магазина, а не остался на пороге"

    # Скип в середине диалога ведёт на первый выбор, а не закрывает катсцену.
    assert d.dialog_ctrl.skip_all() is False
    assert d.dialog_ctrl.choice_labels == ["Твоё лицо кажется знакомым", "Я не знаю тебя"]

    _finish_dialogue(d, middle=1, final=0)
    assert d.first_meeting_done
    # Навальный идёт обратно к лавке — магазин откроется по прибытии домой.
    _drive_frames(d, lambda: d.phase == "shop")
    assert d.shop_opened and "shop" in d.done_goals
    assert d._nav_pos is None, "после возвращения позиция снова из метки карты"
    assert d._navalniy_pos() == d._navalniy_home()
    assert d.app.music.current_track == "shop"


def test_meeting_decline_then_repeat_talk_opens_shop(app):
    d = _day3(app)
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    _drive_until_dialogue(d)
    _finish_dialogue(d, middle=0, final=1)   # «Не сейчас»
    _drive_frames(d, lambda: d.phase == "walk" and not d.dialog_ctrl.active)
    assert d.first_meeting_done
    assert not d.shop_opened, "выбор «Не сейчас» витрину не открывает"
    assert d._nav_pos is None

    # Катсцена второй раз не запускается ни при выходе/входе.
    d.px, d.py = 97.5, 87.5
    d.update(0.016, _FakeInp())
    assert d.phase == "walk" and not d.dialog_ctrl.active

    # Обычный разговор у лавки открывает магазин, как раньше.
    nv = d.map["navalniy"][0]
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 3.5
    d.update(0.016, _FakeInp())
    d.update(0.016, _FakeInp(pressed=(pygame.KSCAN_E,)))
    assert d.dialog_ctrl.active, "повторный разговор по E начинается"
    _finish_dialogue(d)
    assert d.phase == "shop" and d.shop_opened


def test_near_counter_meeting_starts_dialogue_without_walk(app):
    """Игрок уже у лавки — идти некуда, диалог начинается в тот же кадр."""
    d = _day3(app)
    nv = d.map["navalniy"][0]
    d.px, d.py = nv["x"] + 0.5, nv["y"] + 2.5
    d.update(0.016, _FakeInp())
    assert d.dialog_ctrl.active
    assert d.dialog_ctrl.current_line["text"].startswith("О, явился!")


def test_shop_entry_from_menu_has_no_first_meeting_cutscene(app):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(d)
    d.enter()
    for _ in range(600):
        if d.phase != "descend":
            break
        d.update(0.03, _FakeInp())
    assert d.phase == "walk"
    # Игрок внутри комнаты магазина — катсцены первой встречи быть не должно.
    for _ in range(10):
        d.update(0.05, _FakeInp())
    assert d.phase == "walk" and not d.dialog_ctrl.active
    assert not d.first_meeting_done and not d._meeting_started
