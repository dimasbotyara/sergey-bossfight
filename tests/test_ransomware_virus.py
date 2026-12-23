# -*- coding: utf-8 -*-
"""Атака «Вирус-вымогатель»: окно с таймером 30 с, 25 золотых монет на арене
(одиночные и кучи), максимум 1 раз за бой. Успел — 100 урона и стан Сергею + «СПАСИБО»;
не успел — 80 урона игроку и блокировка всех навыков на 3 с. Лицо — красно-чёрная
верхняя половина chill2.jpg."""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.data.codex_data import ALL_CODEX_IDS, COMMON_CODEX_IDS, CODEX_MAP
from game.game.battle import (
    BattleScene,
    VIRUS_BOSS_DAMAGE,
    VIRUS_COINS_TOTAL,
    VIRUS_FAIL_DAMAGE,
    VIRUS_PILE_SIZE,
    VIRUS_PILES,
    VIRUS_TIME,
)
from game.core.utils import ARENA_SAFE_RADIUS
from tests.helpers import capture_draw_calls


@pytest.fixture()
def fight(app):
    s = app.start_battle(MODE_ANYA, skip_intro=True)
    s.state = "fight"
    s.perf = None
    s.perfs = []
    s.battle_time = 30.0
    s.boss_stun = 0.0
    s._virus_count = 0
    s._virus = None
    s._virus_coins = []
    s._skill_lock_t = 0.0
    return s


def test_virus_spawns_25_coins_piles_and_singles_inside_arena(app, fight):
    s = fight
    assert s.trigger_attack("ransomware") is True
    assert s._virus is not None and s._virus["phase"] == "collect"
    assert s._virus["t_left"] == pytest.approx(VIRUS_TIME)
    coins = s._virus_coins
    assert len(coins) == VIRUS_COINS_TOTAL == 25
    assert sum(1 for c in coins if c["pile"]) == VIRUS_PILES * VIRUS_PILE_SIZE
    assert sum(1 for c in coins if not c["pile"]) == 25 - VIRUS_PILES * VIRUS_PILE_SIZE
    for c in coins:
        assert math.hypot(c["x"], c["y"]) <= ARENA_SAFE_RADIUS


def test_collecting_all_coins_damages_and_stuns_boss_then_shows_thanks(app, fight):
    s = fight
    s.trigger_attack("ransomware")
    hp_before = s.boss_hp
    for cn in list(s._virus_coins):
        s.player_pos = pygame.Vector2(cn["x"], cn["y"])
        s._update_virus(0.01)
    assert s._virus["phase"] == "thanks"
    assert s._virus_coins == []
    assert s.boss_hp == pytest.approx(hp_before - VIRUS_BOSS_DAMAGE)
    assert s.boss_stun > 2.9  # стан 3.0 с
    # Окно «СПАСИБО» живёт 2 с и закрывается:
    s._update_virus(2.1)
    assert s._virus is None


def test_timeout_hurts_player_80_and_locks_all_skills_for_3s(app, fight):
    s = fight
    s.trigger_attack("ransomware")
    hp_before = s.player_hp
    s._update_virus(VIRUS_TIME)  # время вышло, ни одной монеты не собрано
    assert s._virus["phase"] == "failed"
    assert hp_before - s.player_hp == pytest.approx(VIRUS_FAIL_DAMAGE * s._preset()["damage"])
    assert s._skill_lock_t == pytest.approx(3.0)
    assert s._skills_blocked()
    # Все навыки заблокированы:
    assert s.try_blink() is False
    assert s.try_shoot_mana((100.0, 0.0)) is False
    assert s.do_slash() is False
    assert s.do_parry() is False
    assert s.try_femboy_ult() is False
    # Бар тоже недоступен (проверяем в режиме Фам Суль напрямую):
    b_fam = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b_fam.state = "fight"
    b_fam._skill_lock_t = 3.0
    assert b_fam.start_roulette(by_player=True) is None
    assert b_fam.roulette is None
    # Лок истёк — навыки снова работают:
    s._update_virus(3.05)
    assert not s._skills_blocked()
    assert s.try_blink() is True


def test_virus_at_most_once_per_battle(app, fight):
    s = fight
    assert s._virus_can_occur()
    assert s.trigger_attack("ransomware") is True
    assert s._virus_count == 1
    assert s._virus_can_occur() is False       # уже идёт
    assert s._start_virus() is False           # второй запуск не даст
    s._update_virus(VIRUS_TIME + 1.0)          # провал
    assert s._virus["phase"] == "failed"
    s._update_virus(1.3)                       # окно провала закрылось
    assert s._virus is None
    assert s._virus_can_occur() is False       # максимум 1 за бой — больше не придёт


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
    # Собрали всё — в окне большое «СПАСИБО»:
    for cn in list(s._virus_coins):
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
