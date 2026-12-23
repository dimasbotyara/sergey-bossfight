# -*- coding: utf-8 -*-
"""Атака «Вирус-вымогатель»: окно с таймером 30 с, максимум 1 раз за бой.
На карте с запасом: одиночные монетки по +2 и горы монет по +5; набрать нужно
VIRUS_GOAL=25 золота. Успел — 100 урона и стан Сергею + «СПАСИБО»;
не успел — файлы удалены и СМЕРТЬ игрока от вируса. Лицо — красно-чёрная
верхняя половина chill2.jpg."""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import MODE_ANYA
from game.core.utils import ARENA_SAFE_RADIUS
from game.data.codex_data import ALL_CODEX_IDS, COMMON_CODEX_IDS, CODEX_MAP
from game.game.battle import (
    BattleScene,
    VIRUS_BOSS_DAMAGE,
    VIRUS_FAIL_DURATION,
    VIRUS_GOAL,
    VIRUS_PILES,
    VIRUS_PILE_VALUE,
    VIRUS_SINGLES,
    VIRUS_SINGLE_VALUE,
    VIRUS_TIME,
    VIRUS_CHANCE,
    VIRUS_MIN_TIME,
)
from tests.helpers import capture_draw_calls


@pytest.fixture()
def fight(app):
    s = app.start_battle(MODE_ANYA, skip_intro=True)
    s.state = "fight"
    s.perf = None
    s.perfs = []
    s.battle_time = VIRUS_MIN_TIME + 30.0  # уже после порога первой минуты
    s.boss_stun = 0.0
    s._virus_count = 0
    s._virus = None
    s._virus_coins = []
    return s


def test_virus_spawns_many_coins_singles_plus2_and_piles_plus5(app, fight):
    s = fight
    assert s.trigger_attack("ransomware") is True
    assert s._virus is not None and s._virus["phase"] == "collect"
    assert s._virus["t_left"] == pytest.approx(VIRUS_TIME)
    coins = s._virus_coins
    # Монет на карте намного больше, чем нужно: одиночные +2 и горы +5.
    assert len(coins) == VIRUS_SINGLES + VIRUS_PILES
    piles = [c for c in coins if c["pile"]]
    singles = [c for c in coins if not c["pile"]]
    assert len(piles) == VIRUS_PILES and all(c["value"] == VIRUS_PILE_VALUE == 5 for c in piles)
    assert len(singles) == VIRUS_SINGLES and all(c["value"] == VIRUS_SINGLE_VALUE == 2 for c in singles)
    total_value = sum(c["value"] for c in coins)
    assert total_value == VIRUS_SINGLES * 2 + VIRUS_PILES * 5
    assert total_value >= VIRUS_GOAL * 3  # с запасом — набрать 25 можно разными маршрутами
    for c in coins:
        assert math.hypot(c["x"], c["y"]) <= ARENA_SAFE_RADIUS


def test_collecting_goal_points_damages_and_stuns_boss_then_shows_thanks(app, fight):
    s = fight
    s.trigger_attack("ransomware")
    hp_before = s.boss_hp
    # Идём по монетам, пока не наберём VIRUS_GOAL очков:
    for cn in list(s._virus_coins):
        if s._virus["phase"] != "collect":
            break
        s.player_pos = pygame.Vector2(cn["x"], cn["y"])
        s._update_virus(0.01)
    assert s._virus["phase"] == "thanks"
    assert s._virus["collected"] >= VIRUS_GOAL
    assert s._virus_coins == []
    assert s.boss_hp == pytest.approx(hp_before - VIRUS_BOSS_DAMAGE)
    assert s.boss_stun > 2.9  # стан 3.0 с
    # Окно «СПАСИБО» живёт 2 с и закрывается:
    s._update_virus(2.1)
    assert s._virus is None


def test_single_pile_gives_5_and_single_coin_gives_2(app, fight):
    s = fight
    s.trigger_attack("ransomware")
    pile = next(c for c in s._virus_coins if c["pile"])
    single = next(c for c in s._virus_coins if not c["pile"])
    s.player_pos = pygame.Vector2(single["x"], single["y"])
    s._update_virus(0.01)
    assert s._virus["collected"] == 2
    s.player_pos = pygame.Vector2(pile["x"], pile["y"])
    s._update_virus(0.01)
    assert s._virus["collected"] == 2 + 5


def test_timeout_window_then_death_from_ransomware(app, fight):
    s = fight
    s.trigger_attack("ransomware")
    hp_before = s.player_hp
    s._update_virus(VIRUS_TIME)  # время вышло, золото не набрано
    assert s._virus["phase"] == "failed"
    assert s.player_hp == hp_before  # смерть — после окна «ВРЕМЯ ВЫШЛО!»
    assert s._virus_coins == []
    s._update_virus(VIRUS_FAIL_DURATION + 0.1)
    assert s._virus is None
    assert s.state == "dead"
    assert s._death_cause == "ransomware"


def test_virus_is_rare_and_not_in_first_minute(app, fight):
    """Вирус — редчайшая спец-атака: ролл всего 1% с каста (в 5 раз реже Дозера)
    и не раньше VIRUS_MIN_TIME секунд боя, чтобы не ломать старт встречи."""
    assert VIRUS_CHANCE == 0.01
    s = fight
    s.battle_time = VIRUS_MIN_TIME - 1.0
    assert s._virus_can_occur() is False
    s.battle_time = VIRUS_MIN_TIME
    assert s._virus_can_occur() is True


def test_virus_at_most_once_per_battle(app, fight):
    s = fight
    assert s._virus_can_occur()
    assert s.trigger_attack("ransomware") is True
    assert s._virus_count == 1
    assert s._virus_can_occur() is False       # уже идёт
    assert s._start_virus() is False           # второй запуск не даст
    # Завершаем успехом — второй раз за бой всё равно не придёт:
    for cn in list(s._virus_coins):
        if s._virus["phase"] != "collect":
            break
        s.player_pos = pygame.Vector2(cn["x"], cn["y"])
        s._update_virus(0.01)
    assert s._virus["phase"] == "thanks"
    s._update_virus(2.1)
    assert s._virus is None
    assert s._virus_can_occur() is False       # максимум 1 за бой


def test_ransomware_in_codex_not_in_random_pool_and_discovered_on_start(app, fight):
    assert "ransomware" in ALL_CODEX_IDS
    assert "ransomware" not in COMMON_CODEX_IDS  # спец-атака вне случайного пула, как Дозер
    card = CODEX_MAP["ransomware"]
    assert card["mode"] == "both"
    assert "максимум 1 раз" in card["mode_label"]
    fight.trigger_attack("ransomware")
    assert "ransomware" in app.profile.data["discovered_attacks"]


def test_virus_window_texts_and_thanks_screen(app, fight):
    s = fight
    s.trigger_attack("ransomware")
    with capture_draw_calls() as calls:
        s.draw(app.canvas)
    texts = [t for (t, (_px, _py)) in calls]
    assert "ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!" in texts
    assert any(t.startswith("ОСТАЛОСЬ:") for t in texts)
    assert any(t.startswith("ЗОЛОТО: 0 / 25") for t in texts)
    # Набрали цель — в окне большое «СПАСИБО»:
    for cn in list(s._virus_coins):
        if s._virus["phase"] != "collect":
            break
        s.player_pos = pygame.Vector2(cn["x"], cn["y"])
        s._update_virus(0.01)
    assert s._virus["phase"] == "thanks"
    with capture_draw_calls() as calls2:
        s.draw(app.canvas)
    texts2 = [t for (t, (_px, _py)) in calls2]
    assert "СПАСИБО" in texts2


def test_virus_face_is_top_half_red_black():
    # Белый верх -> красный, чёрный верх -> чёрный, полутона -> только красный канал.
    white_top = pygame.Surface((4, 4))
    white_top.fill((255, 255, 255), (0, 0, 4, 2))
    white_top.fill((0, 0, 255), (0, 2, 4, 2))
    out = BattleScene._make_virus_face(white_top)
    assert out.get_size() == (4, 2)  # только верхняя половина
    c = out.get_at((1, 1))
    assert (c.r, c.g, c.b) == (255, 0, 0)

    black_top = pygame.Surface((4, 4))
    black_top.fill((0, 0, 0), (0, 0, 4, 2))
    black_top.fill((255, 255, 255), (0, 2, 4, 2))
    out2 = BattleScene._make_virus_face(black_top)
    c2 = out2.get_at((1, 1))
    assert (c2.r, c2.g, c2.b) == (0, 0, 0)

    grey_top = pygame.Surface((2, 2))
    grey_top.fill((128, 128, 128))
    c3 = BattleScene._make_virus_face(grey_top).get_at((0, 0))
    assert c3.g == 0 and c3.b == 0 and c3.r > 100


def test_virus_face_loads_from_real_chill2_top_half(fight):
    face = fight._virus_face_surface()
    assert face is not None
    assert face.get_size() == (1124, 1280)
    # Во всех точках только красный канал (зелень и синь обнулены эффектом):
    for y in range(0, 1280, 97):
        for x in range(0, 1124, 113):
            c = face.get_at((x, y))
            assert c.g == 0 and c.b == 0
