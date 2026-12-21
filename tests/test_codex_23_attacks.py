# -*- coding: utf-8 -*-
"""Все приёмы кодекса (36): открываются ТОЛЬКО при реальном появлении в бою, не до боя."""
from __future__ import annotations

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.data.codex_data import CODEX_LIST, CODEX_MAP, ALL_CODEX_IDS
from tests.helpers import step


def test_codex_has_exactly_23_entries_with_modes():
    assert len(CODEX_LIST) == 36
    assert len(CODEX_MAP) == 36
    assert len(ALL_CODEX_IDS) == 36
    ids = [x["id"] for x in CODEX_LIST]
    assert len(set(ids)) == 36
    for e in CODEX_LIST:
        assert e["mode"] in ("both", "anya", "famsul")
        assert e["sticker"], f"у атаки {e['id']} пустой стикер Сергея"


def test_codex_does_not_open_attacks_that_never_happened(app):
    cs = app.open_section("codex")
    assert len(app.profile.data["discovered_attacks"]) == 0
    cs.draw(app.canvas)
    # Даже лазеры не открыты в профиле, если боя ещё не было:
    assert "eye_lasers" not in app.profile.data["discovered_attacks"]
    assert not app.profile.is_unlocked("codex_10")
    assert not app.profile.is_unlocked("codex_all")


def test_all_23_attacks_trigger_and_open_codex_in_their_modes(app):
    # Режим Ани: обычные + режим Ани:
    b_anya = app.start_battle(MODE_ANYA, skip_intro=True)
    b_anya.invuln_timer = 9999.0
    b_anya.tiktok_timer = 9999.0
    mode_any_ids = [e["id"] for e in CODEX_LIST if e["mode"] in ("both", "anya") and e["id"] != "companion_intercept"]
    for att_id in mode_any_ids:
        ok = b_anya.trigger_attack(att_id)
        assert ok, f"trigger_attack({att_id}) вернул False"
        # Если открылась рулетка (только famsul, но проверим безопасность) — закрываем:
        if b_anya.roulette is not None:
            b_anya.roulette.close("cleanup")
            b_anya.roulette = None
        # Сбрасываем текущую `perf`, чтобы следующая атака шла отдельным триггером, а не перебивалась проверками:
        b_anya.perf = None
        step(app, 2)
    # Перехват удара по компаньонке — честно через удар по ней:
    b_anya.try_hit_companion(source="test", damage=20.0)
    assert "companion_intercept" in app.profile.data["discovered_attacks"]

    # Режим Фам Суль: режимные приёмы Фам Суль и проверка, что рулетка появляется ТОЛЬКО здесь:
    b_fam = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b_fam.invuln_timer = 9999.0
    b_fam.tiktok_timer = 9999.0
    fam_ids = [e["id"] for e in CODEX_LIST if e["mode"] == "famsul"]
    for att_id in fam_ids:
        assert b_fam.trigger_attack(att_id)
        if b_fam.roulette is not None:
            assert att_id == "shot_roulette_drink"
            b_fam.roulette.close("cleanup_test")
            b_fam.roulette = None
            app.step(1.0 / 60.0)
        b_fam.perf = None
        step(app, 2)

    disc = set(app.profile.data["discovered_attacks"])
    assert disc == set(ALL_CODEX_IDS), f"кодекс открыт не полностью: не хватает {set(ALL_CODEX_IDS) - disc}"
    assert app.profile.is_unlocked("codex_10")
    assert app.profile.is_unlocked("codex_all"), "после открытия всех 36 приёмов должна дать ачивка codex_all"

    # И `CodexScene` теперь рисует полное количество 36/36:
    cs = app.open_section("codex")
    assert len(app.profile.data["discovered_attacks"]) == 36
    cs.draw(app.canvas)


def test_discover_rejects_unknown_attack_ids(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    n0 = len(app.profile.data["discovered_attacks"])
    assert b.discover("lazernyi_unicorn_fake") is False
    assert len(app.profile.data["discovered_attacks"]) == n0


def test_roulette_attack_opens_only_in_famsul_mode(app):
    b_a = app.start_battle(MODE_ANYA, skip_intro=True)
    b_a.invuln_timer = 999.0
    b_a.trigger_attack("shot_roulette_drink")
    assert b_a.roulette is None, "шот-рулетка не должна появляться в бою с Аней!"

    b_f = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b_f.invuln_timer = 999.0
    assert b_f.trigger_attack("shot_roulette_drink")
    assert b_f.roulette is not None, "в бою с Фам Суль атака рулетки обязана открывать оверлей рулетки!"
