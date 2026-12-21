# -*- coding: utf-8 -*-
"""Шот-рулетка: шкалы 0..40 и 0..100, переполнение 40/40 бьёт ТОЛЬКО Сергея, этикетки только запахи до Lock In, 50% перепутаны."""
from __future__ import annotations

import random

import pytest

from game.core.config import MODE_FAMSUL, MODE_ANYA
from game.data.drink_data import DRINKS
from game.game.roulette import (
    FAMSUL_DRUNK_MAX,
    PLAYER_DRUNK_MAX,
    SIN_CARDS,
    RouletteRound,
    simulate_smell_strategy,
    smell_only_choice,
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
    # ИГРОК получил 0 урона!
    assert b.player_hp == hp_before, f"при переполнении Фам Суль игрок получил урон! {b.player_hp} != {hp_before}"
    assert b.companion_hp == b.companion_max_hp
    # Плюс счётчик `famsul_drunk_out` и синхронизация шкал боя:
    assert app.profile.stat("famsul_drunk_out") >= 1


def test_labels_before_lock_in_are_only_smell_without_abv_or_bottle_names(app):
    from tests.helpers import capture_draw_calls
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 999.0
    ro = b.start_roulette(by_player=True)
    ro.round = RouletteRound(rng=random.Random(11), famsul_drunk=0.0, fixed_ids=["water", "hellquila", "hellspirytus"], forced_shuffled=True)
    ro.round.labels_shuffled = True
    ro._build_buttons()
    step(app, 1)

    # Координаты бумажных этикеток рюмок (plank_y=340, lab_r.y=plank_y+54=394, заголовок на y=398, текст на y=413..):
    # Проверяем КАЖДЫЙ из 3 бокалов по его колонке (cx из `ro._card_centers` = [452, 768, 1084]):
    with capture_draw_calls() as calls:
        ro.draw(app.canvas)

    all_names = [d["name"] for d in DRINKS.values()]
    for i, cx in enumerate(ro._card_centers):
        on_this_label = [t for (t, (px, py)) in calls if (cx - 145) <= px <= (cx - 100) and 393 <= py <= 468]
        label_joined = " ".join(on_this_label)
        g = ro.round.glasses[i]
        assert "ЭТИКЕТКА ЗАПАХА" in label_joined, f"на бокале {i} не показана этикетка запаха! Строки в её области: {on_this_label}"
        # Текст запаха допечатан целиком на карточке (собираем все куски `wrap_text` этого запаха и проверяем их наличие):
        from game.core.utils import wrap_text
        lab_wrapped = wrap_text(app.fonts.current(11), g["smell_text"], 258)
        for piece in lab_wrapped:
            assert piece in on_this_label, f"часть запаха {piece!r} не видна на этикетке бокала {i}! Видно: {on_this_label}"
        # Ни названия настоящего напитка, ни цифры его ABV, ни слова ABV на этикетке ДО Lock In НЕТ!
        for nm in all_names:
            assert nm not in label_joined, f"до Lock In на этикетке {i} раскрыто название напитка {nm}!"
        assert "ABV" not in label_joined, f"до Lock In на этикетке {i} раскрыт ABV! {label_joined}"

    # А ПОСЛЕ Lock In на тех же самых этикетках открываются названия напитков и ABV:
    ro.round.lock_in(0)
    ro._build_buttons()
    with capture_draw_calls() as calls2:
        ro.draw(app.canvas)
    for i, cx in enumerate(ro._card_centers):
        on_lbl = [t for (t, (px, py)) in calls2 if (cx - 145) <= px <= (cx - 100) and 393 <= py <= 468]
        j2 = " ".join(on_lbl)
        g = ro.round.glasses[i]
        assert DRINKS[g["drink_id"]]["name"] in j2, f"после Lock In на бокале {i} не показано имя напитка: {on_lbl}"
        assert f"{g['abv']} ABV" in j2, f"после Lock In на бокале {i} не показан ABV: {on_lbl}"


def test_50_percent_rounds_shuffle_only_smell_labels_and_liquid_color_is_always_honest():
    rng = random.Random(123)
    honest_count = 0
    shuffled_count = 0
    for _ in range(2000):
        r = RouletteRound(rng=rng)
        r.deal()
        is_sh = r.labels_shuffled
        if is_sh:
            shuffled_count += 1
        else:
            honest_count += 1
        labels_seen = set()
        for g in r.glasses:
            real = g["drink_id"]
            # Цвет жидкости, форма бокала и лёд — ВСЕГДА от НАСТОЯЩЕГО напитка:
            assert g["liquid"] == DRINKS[real]["liquid"]
            assert g["glass"] == DRINKS[real]["glass"]
            assert g["ice"] == bool(DRINKS[real]["ice"])
            assert g["abv"] == DRINKS[real]["abv"]
            # А этикетка запаха — соответствует `smell_label`:
            assert g["smell_text"] == DRINKS[g["smell_label"]]["smell_honest"]
            labels_seen.add(g["smell_label"])
            if is_sh:
                # При перемешивании 3 разных этикеток между 3 разными бокалами (дерangement/перестановка):
                pass
        # Все 3 этикетки запахов — перестановка 3 напитков на стойке (никаких дублей!):
        assert len(labels_seen) == 3
        # Статистически ~50% шаффлов:
    ratio = shuffled_count / (honest_count + shuffled_count)
    assert 0.45 <= ratio <= 0.55, f"доля перемешанных раундов должна быть около 50%, получили {ratio:.3f}"


def test_smell_strategy_winrate_is_between_60_and_75_and_visual_is_100():
    wr = simulate_smell_strategy(n=10000, seed=42)
    assert 0.60 <= wr <= 0.75, f"ожидался винрейт запаха ~67% (0.60..0.75), получено {wr}"

    # А смотреть на честный цвет/стакан работает 100% вручную (через min_real_slot), а Change первый бесплатный:
    rng = random.Random(99)
    for _ in range(200):
        r = RouletteRound(rng=rng)
        r.deal()
        best_by_color = r.min_real_slot()
        assert r.glasses[best_by_color]["abv"] == min(g["abv"] for g in r.glasses)
        assert r.change_cost() == 0.0 and r.free_changes_left == 1
        # Связываем пары (slot, drink_id) до и после Change — переставлены вместе с напитком!
        before_map = {g["drink_id"]: g["liquid"] for g in r.glasses}
        ch = r.change()
        assert ch["ok"] and ch["free"]
        after_map = {g["drink_id"]: g["liquid"] for g in r.glasses}
        assert before_map == after_map
        # Второй Change уже платный (+4 к опьянению игрока):
        assert r.change_cost() == 4.0
        pd0 = r.player_drunk
        ch2 = r.change()
        assert ch2["ok"] and not ch2["free"]
        assert r.player_drunk == pytest.approx(min(100.0, pd0 + 4.0), abs=1e-3)


def test_seven_sin_cards_exist_and_each_can_be_used_once_per_round():
    assert len(SIN_CARDS) == 7
    ids = [c["id"] for c in SIN_CARDS]
    assert len(set(ids)) == 7
    r = RouletteRound(rng=random.Random(2), fixed_ids=["hellspirytus", "water", "hellmouth"])
    r.select(0)
    res1 = r.use_sin("pride")
    assert res1["ok"] is True
    assert 0 in r.revealed_abv, "Гордыня должна раскрывать истинный ABV выбранной рюмки!"
    res2 = r.use_sin("pride")
    assert res2["ok"] is False, "одну и ту же карту греха нельзя сыграть дважды за раунд!"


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
