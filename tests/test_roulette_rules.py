# -*- coding: utf-8 -*-
"""Шот-рулетка: шкалы 0..40 и 0..100, переполнение 40/40 бьёт ТОЛЬКО Сергея, все рюмки одинаковые (без запахов/цветов), слева — крепости на стойке без порядка, таймера нет."""
from __future__ import annotations

import random

import pytest

from game.core.config import MODE_FAMSUL, MODE_ANYA
from game.data.drink_data import DRINKS
from game.game.roulette import (
    FAMSUL_DRUNK_MAX,
    PLAYER_DRUNK_MAX,
    SIN_CARDS,
    SIN_MAP,
    RouletteRound,
    simulate_blind_strategy,
    visual_color_choice,
)
from tests.helpers import step, capture_rendered_texts


def test_scale_limits_are_0_40_for_famsul_and_0_100_for_player():
    assert FAMSUL_DRUNK_MAX == 40.0
    assert PLAYER_DRUNK_MAX == 100.0
    r = RouletteRound(player_drunk=999, famsul_drunk=999)
    assert r.player_drunk == 100.0 and r.famsul_drunk == 40.0
    r2 = RouletteRound(player_drunk=-50, famsul_drunk=-10)
    assert r2.player_drunk == 0.0 and r2.famsul_drunk == 0.0


def test_three_distinct_drinks_in_round_and_player_drinks_one_famsul_rest():
    rng = random.Random(7)
    for _ in range(60):
        r = RouletteRound(rng=rng)
        r.deal()
        ids = r.drink_ids()
        assert len(ids) == 3 and len(set(ids)) == 3, "на стойке должны быть 3 РАЗНЫХ напитка!"

    # Игрок выбирает Воду (ABВ -3) из фиксированного набора — пьёт ОДНУ водку? Нет: водку с -3 ABV, Фам Суль пьёт 2 оставшиеся!
    r = RouletteRound(rng=random.Random(1), fixed_ids=["water", "hellquila", "hellspirytus"])
    water_slot = r.drink_ids().index("water")
    other_indices = [i for i in range(3) if i != water_slot]
    pd0 = 30.0
    r.player_drunk = pd0
    r.select(water_slot)
    res = r.lock_in()
    assert res["chosen_drink_id"] == "water"
    assert res["player_drink_delta"] == -9
    assert r.player_drunk == pd0 - 9
    assert any(e["type"] == "player_heal" for e in r.events)
    # Фам Суль выпила 2 оставшиеся рюмки — сумма приходов ее шкалы соответствует 2 напиткам (не 1 и не 3):
    expected_sum = sum(DRINKS[r.glasses[i]["drink_id"]]["abv"] for i in other_indices)
    abvs_fam = sorted(d["abv"] for d in res["famsul_details"])
    assert len(abvs_fam) == 2
    expected_abvs = sorted(DRINKS[r.glasses[i]["drink_id"]]["abv"] for i in other_indices)
    assert abvs_fam == expected_abvs
    assert r.locked is True


def test_hellspirytus_is_9_abv_and_strongest():
    assert DRINKS["hellspirytus"]["abv"] == 9
    assert max(d["abv"] for d in DRINKS.values()) == 9
    r = RouletteRound(rng=random.Random(3), player_drunk=10.0, fixed_ids=["hellspirytus", "water", "hellmouth"])
    sp = r.drink_ids().index("hellspirytus")
    r.select(sp)
    res = r.lock_in()
    assert res["chosen_abv"] == 9 and res["player_drink_delta"] > 0
    assert r.player_drunk > 10.0, "Хеллспиритус должен сильно повышать опьянение!"


def test_overflow_40_of_40_deals_240_damage_and_stun_to_sergey_only_and_zero_to_player(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 0.0
    b.shield_hp = 0.0
    b.shield_timer = 0.0
    b.player_hp = b.max_player_hp

    # Ставим шкалу Фам Суль 35/40 и даём ей остатки: Хеллспиритус (9 ABV) и Хеллкила (5) -> точно переполнение 40/40!
    b.famsul_drunk = 35.0
    b.player_drunk = 12.0
    b.player_hp = 140.0

    ro = b.start_roulette(by_player=True)
    assert ro is not None
    ro.round = RouletteRound(
        rng=random.Random(5),
        player_drunk=12.0,
        famsul_drunk=35.0,
        fixed_ids=["hellspirytus", "hellquila", "water"],
    )
    water_slot = ro.round.drink_ids().index("water")
    ro.round.select(water_slot)  # игрок выпивает ВОДУ (-3) — не пьянеет и не пьёт спирт!

    hp_before = b.player_hp
    boss_hp_before = b.boss_hp
    ro.do_lock_in()
    step(app, 2)

    res = ro.round.last_result
    assert res is not None and res["overflow"] is True, f"переполнение должно быть True: {res}"
    assert ro.round.famsul_drunk == pytest.approx(40.0, abs=1e-3)
    assert b.famsul_drunk == pytest.approx(40.0, abs=1e-3)
    # БОСС Сергей получил ровно 240 урона (плюс возможного штрафа? Нет, `if not overflow` в RouletteRound — только 240!):
    assert b.boss_hp == pytest.approx(boss_hp_before - 240.0, abs=0.01), f"Сергей должен получить ровно 240 урона! {b.boss_hp} vs {boss_hp_before}"
    assert b.boss_stun >= 5.0, f"Сергей должен быть оглушён на несколько секунд! stun={b.boss_stun}"
    assert b._stun_source == "алкоголь", "HUD должен подписать стан как «оглушён (алкоголь)»"
    # ИГРОК получил 0 урона!
    assert b.player_hp == hp_before, f"при переполнении Фам Суль игрок получил урон! {b.player_hp} != {hp_before}"
    assert b.companion_hp == b.companion_max_hp
    # Плюс счётчик `famsul_drunk_out` и синхронизация шкал боя:
    assert app.profile.stat("famsul_drunk_out") >= 1


def test_no_names_or_per_glass_abv_before_drink_and_reveal_after_video(app):
    from tests.helpers import capture_draw_calls
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 999.0
    ro = b.start_roulette(by_player=True)
    ro.round = RouletteRound(rng=random.Random(11), famsul_drunk=0.0, fixed_ids=["water", "hellquila", "hellspirytus"])
    ro._build_buttons()
    step(app, 1)

    # ДО питья на экране нет НИ ОДНОГО названия напитка и нет этикеток запаха;
    # крепости вообще на стойке видны только списком сбоку (левая панель x<262):
    with capture_draw_calls() as calls:
        ro.draw(app.canvas)
    all_texts = [txt for (txt, (_px, _py)) in calls]
    for d in DRINKS.values():
        assert d["name"] not in all_texts, f"до питья раскрыто имя напитка {d['name']}"
    assert not any("ЭТИКЕТКА" in txt or "запах" in txt.lower() for txt in all_texts)
    side_texts = [txt for (txt, (px, _py)) in calls if px < 262]
    for abv in ro.round.present_abvs():
        assert f"{abv} ABV" in side_texts, f"сбоку должна быть крепость {abv} ABV, видно: {side_texts}"

    # ПОСЛЕ питья и видео (фаза result) панель разоблачает напиток, его крепость и дельту трезвости:
    ro.round.select(0)
    ro.do_lock_in()
    for _ in range(200):
        if ro.phase == "result":
            break
        app.step(0.1)
    assert ro.phase == "result"
    res = ro.round.last_result
    with capture_draw_calls() as calls2:
        ro.draw(app.canvas)
    texts2 = [txt for (txt, (_px, _py)) in calls2]
    assert res["chosen_name"] in texts2
    assert any(str(res["chosen_abv"]) in txt and "Крепкость" in txt for txt in texts2), texts2
    assert f"({res['player_sobriety_delta']:+.0f}%)" in " ".join(texts2)


def test_glasses_have_no_smell_or_color_fields_and_present_abvs_list_all_three_with_duplicates():
    rng = random.Random(123)
    for _ in range(500):
        r = RouletteRound(rng=rng)
        r.deal()
        assert r.labels_shuffled is False
        assert len(set(r.drink_ids())) == 3
        assert r.present_abvs() == sorted(g["abv"] for g in r.glasses) and len(r.present_abvs()) == 3
        for g in r.glasses:
            # Все рюмки одинаковые: никаких запахов, цветов жидкости, форм бокалов!
            assert set(g) == {"slot", "drink_id", "abv", "revealed", "checked"}
            assert g["abv"] == DRINKS[g["drink_id"]]["abv"]


def test_blind_guess_winrate_about_one_third_and_no_timer_limit():
    wr = simulate_blind_strategy(n=10000, seed=42)
    # Случайная рюмка: 1/3 плюс поправки на ничьи — в раунде нередко ДВЕ рюмки делят
    # минимальную крепость (например, обе по 1 ABV), и любая из них — верный выбор:
    assert 0.42 <= wr <= 0.53, f"слепой угадай с учётом ничьих ≈ 0.48, получено {wr}"

    # min_real_slot по-прежнему находит слабейшую, а первый Реролл бесплатный:
    rng = random.Random(99)
    for _ in range(200):
        r = RouletteRound(rng=rng)
        r.deal()
        best = r.min_real_slot()
        assert r.glasses[best]["abv"] == min(g["abv"] for g in r.glasses)
        assert r.change_cost() == 0.0 and r.free_changes_left == 1
        # Реролл заменяет СОДЕРЖИМОЕ целиком: новый набор гарантированно не тот же,
        # сведения о старом сгорели; баланс карт проверки реролл не трогает (ни выдачи, ни списания):
        before_ids = {g["drink_id"] for g in r.glasses}
        cards_before = r.check_cards
        ch = r.change()
        assert ch["ok"] and ch["free"] and ch["rerolled"] is True
        assert {g["drink_id"] for g in r.glasses} != before_ids
        assert all(g["checked"] is False and g["revealed"] is False for g in r.glasses)
        assert r.check_cards == cards_before
        # Второй Реролл уже платный (+4 к опьянению игрока), баланс карт опять не тронут:
        assert r.change_cost() == 4.0
        pd0 = r.player_drunk
        ch2 = r.change()
        assert ch2["ok"] and not ch2["free"]
        assert r.check_cards == cards_before
        assert r.player_drunk == pytest.approx(min(100.0, pd0 + 4.0), abs=1e-3)

    # Таймера нет: хоть час думай — раунд сам не лочится:
    r = RouletteRound(rng=random.Random(3), fixed_ids=["water", "hellmouth", "hellquila"])
    assert r.time_left == float("inf")
    assert r.update(99999.0) is False
    assert r.locked is False


def test_only_pride_and_envy_sins_remain_and_each_can_be_used_once():
    # По ТЗ пользователя Похоть/Жадность/Чревоугодие/Гнев/Леность удалены полностью.
    ids = [c["id"] for c in SIN_CARDS]
    assert ids == ["pride", "envy"]
    for removed in ("lust", "greed", "gluttony", "wrath", "sloth"):
        assert removed not in SIN_MAP
    r = RouletteRound(rng=random.Random(2), fixed_ids=["hellspirytus", "water", "hellmouth"])
    r.select(0)
    # Удалённые грехи: отказ без эффектов (нет урона Сергею, опьянения, стаканов, Change).
    famsul_before = r.famsul_drunk
    for removed in ("lust", "greed", "gluttony", "wrath", "sloth"):
        assert r.use_sin(removed)["ok"] is False, f"грех {removed} обязан отсутствовать"
    assert r.famsul_drunk == famsul_before
    assert r.free_changes_left == 1
    assert not hasattr(r, "greed_active")
    assert not any(e["type"] == "sergey_damage" for e in r.events)
    assert all(not g.get("pre_drunk") for g in r.glasses)
    # Оставшиеся работают по одному разу:
    res1 = r.use_sin("pride")
    assert res1["ok"] is True
    assert 1 in r.revealed_abv, "Гордыня должна раскрывать истинный ABV центральной рюмки!"
    assert 0 not in r.revealed_abv, "выбранная рюмка Гордыней больше не раскрывается"
    res2 = r.use_sin("pride")
    assert res2["ok"] is False, "одну и ту же карту греха нельзя сыграть дважды за визит!"
    res3 = r.use_sin("envy")
    assert res3["ok"] is True
    assert r.marked_danger == {r.drink_ids().index("hellspirytus")}, "Зависть метит самую крепкую рюмку"


def test_roulette_freezes_battle_time_and_song_time_and_keeps_famsul_music_not_sketchbook(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 999.0
    b.tiktok_timer = 999.0
    step(app, 30)
    ro = b.start_roulette(by_player=True)
    assert ro is not None and b.roulette is ro

    step(app, 20)  # 20 кадров рулетки
    bt0 = b.battle_time
    st0 = app.music.song_time
    assert app.music.current_track == "famsul", "при рулетке не должна включаться Sketchbook!"
    step(app, 60, draw=True)
    assert b.battle_time == pytest.approx(bt0, abs=1e-6), "battle_time идёт во время рулетки!"
    assert app.music.song_time == pytest.approx(st0, abs=1e-6), "song_time идёт во время рулетки!"
    assert app.music.current_track == "famsul"

    ro.close("test_done")
    b.roulette = None
    step(app, 30)
    assert b.battle_time > bt0 + 0.3, "после закрытия рулетки время боя должно снова идти!"
    assert app.music.current_track == "famsul"


def test_reroll_replaces_contents_and_wipes_old_checks():
    """Реролл (бывший Change): содержимое меняется целиком и гарантированно не повторяет
    прежний набор; сведения о старом содержимом стираются (проверки, Гордыня, метка Зависти),
    но сам трюк не запрещён — новую рюмку можно проверить заново обычной тратой карты.
    Сам реролл баланс карт не меняет: заряды выдаются за вызов бара и новые наборы, не за реролл."""
    r = RouletteRound(rng=random.Random(5), fixed_ids=["hellspirytus", "water", "hellmouth"],
                      check_cards=2, grant_check_cards=False)
    # Ставим «следы» познаний: проверка рюмки, Гордыня (центр), Зависть (метка сильнейшей):
    assert r.use_check_trick(0)["ok"] is True
    assert r.use_sin("pride")["ok"] is True
    assert r.use_sin("envy")["ok"] is True
    assert r.glasses[0]["checked"] is True and r.glasses[1]["revealed"] is True
    assert r.marked_danger and r.envy_revealed is True
    cards_before = r.check_cards

    before_ids = {g["drink_id"] for g in r.glasses}
    res = r.change()
    assert res["ok"] is True and res["free"] is True and res["rerolled"] is True
    assert {g["drink_id"] for g in r.glasses} != before_ids  # содержимое — новый набор
    assert all(g["checked"] is False and g["revealed"] is False for g in r.glasses)
    assert r.marked_danger == set() and r.envy_revealed is False
    assert r.present_abvs() == sorted(g["abv"] for g in r.glasses)
    assert r.check_cards == cards_before  # реролл заряды не выдаёт и не списывает

    # Новую рюмку можно проверить заново — карта спишется как обычно:
    checked_new = r.use_check_trick(1)
    assert checked_new["ok"] is True
    assert r.glasses[1]["checked"] is True and r.glasses[1]["revealed"] is True
    assert r.check_cards == cards_before - 1

    # Второй реролл: платный, содержимое снова новое, баланс карт опять не тронут:
    mid_ids = {g["drink_id"] for g in r.glasses}
    pd0 = r.player_drunk
    cards_mid = r.check_cards
    res2 = r.change()
    assert res2["ok"] is True and res2["free"] is False
    assert r.player_drunk == pytest.approx(min(100.0, pd0 + 4.0), abs=1e-3)
    assert {g["drink_id"] for g in r.glasses} != mid_ids
    assert r.check_cards == cards_mid
