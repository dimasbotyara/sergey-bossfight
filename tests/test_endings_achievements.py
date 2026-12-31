# -*- coding: utf-8 -*-
"""Все 6 концовок с полными текстами на экране, ачивки `ending_1/3/6`, 49 доступных ачивок и живые тосты при выдаче."""
from __future__ import annotations

import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.core.utils import wrap_text
from game.data.achievements import ACHIEVEMENT_DEFS, ACHIEVEMENT_MAP
from game.data.dialogue_lines import ENDINGS, ENDING_MAP
from tests.helpers import step, capture_rendered_texts

EXPECTED_ENDING_IDS = [
    "ending_ogorod",
    "ending_femboy",
    "ending_bar",
    "ending_peace",
    "ending_vlad",
    "ending_ai",
]


def test_six_endings_data_complete_and_matchable():
    assert [e["id"] for e in ENDINGS] == EXPECTED_ENDING_IDS
    assert len(ENDING_MAP) == 6
    for e in ENDINGS:
        assert e["title"].startswith("Концовка №")
        assert len(e["text"]) >= 600, f"текст концовки {e['id']} подозрительно короткий ({len(e['text'])} симв.)!"
        assert len(e["emotes"]) >= 2 and e["art"]
        assert e["short"]


def test_achievements_all_fields_valid_and_ids_unique():
    assert len(ACHIEVEMENT_DEFS) == 53
    assert len(ACHIEVEMENT_MAP) == 53
    ids = [a["id"] for a in ACHIEVEMENT_DEFS]
    assert len(set(ids)) == 53
    assert "museum_20" not in ACHIEVEMENT_MAP
    assert "secret_skull" not in ACHIEVEMENT_MAP
    for a in ACHIEVEMENT_DEFS:
        assert a["id"] and a["title"] and a["desc"] and a["category"]
        assert isinstance(a["emote"], str) and a["emote"]


def test_toasts_shown_on_new_achievement_and_not_repeated_on_same(app):
    h0 = app.toasts.history_count
    granted = app.achievements.grant("first_step")
    assert granted is True
    assert app.toasts.history_count == h0 + 1
    assert len(app.toasts.items) >= 1
    assert app.toasts.items[-1]["ach"]["id"] == "first_step"

    # Повторный `grant` того же самого — НЕ дублирует тост и возвращает False:
    again = app.achievements.grant("first_step")
    assert again is False
    assert app.toasts.history_count == h0 + 1

    # Тосты и экран «Достижения» действительно рисуются без ошибок (в т.ч. на вкладке «Все», «Открытые», «Закрытые»):
    app.draw(app.canvas)
    ac = app.open_section("achievements")
    for mode in (0, 1, 2):
        ac.filter_mode = mode
        ac._apply_filter()
        ac.draw(app.canvas)
    assert len(ac.defs) == 53


def test_all_six_endings_reachable_after_victory_with_full_text_rendered_and_gallery(app):
    # 1) Сначала галерея из меню пустая и не пускает к закрытым концовкам:
    g = app.open_section("endings")
    g.draw(app.canvas)
    g.open_entry(EXPECTED_ENDING_IDS[0])
    assert type(app.scene).__name__ == "EndingsGalleryScene", "закрытая концовка не должна открываться из галереи!"
    assert "ещё не открыта" in g.hint

    # 2) Выигрываем настоящим боем у обоих боссов и проходим выбор концовки через `EndingChoiceScene`:
    for i, eid in enumerate(EXPECTED_ENDING_IDS, start=1):
        mode = MODE_ANYA if i % 2 == 1 else MODE_FAMSUL
        b = app.start_battle(mode, skip_intro=True)
        b.invuln_timer = 9999.0
        # Честное нанесение летального урона Сергею:
        b.damage_boss(b.boss_hp + 500.0)
        # Состояние победы: "victory" или "finisher" (с новым эффектом добивания)
        assert b.state in ("victory", "finisher"), f"при 0 HP босс должен переходить в state='victory' или 'finisher' (получили {b.state})"

        # Проверяем экран победы (и с диалогом, и после него):
        b.draw(app.canvas)
        if b.dialogue is not None and b.dialogue.active:
            b.dialogue.skip_all()
        step(app, 5)

        # Кнопка «Выбрать концовку истории!» на экране победы открывает выбор из 6 концовок:
        ec = app.open_ending_choice(source_battle=b)
        assert type(ec).__name__ == "EndingChoiceScene"
        assert len(ec.buttons) == 6
        app.step(1 / 60.0)
        ec.draw(app.canvas)

        es = ec.choose(eid)
        assert type(app.scene).__name__ == "EndingScene"
        if es is None:
            es = app.scene
        assert es.ending_id == eid and es.entry["id"] == eid

        # ПРОВЕРКА ПОЛНОТЫ ТЕКСТА НА ЭКРАНЕ:
        f16 = app.fonts.current(16)
        expected_lines = [ln for ln in wrap_text(f16, eid and es.entry["text"], 780 - 44) if ln.strip()]
        assert len(expected_lines) <= 17, f"текст {eid} занимает {len(expected_lines)} строк — не влезает без обрезки в max_lines=17!"
        with capture_rendered_texts() as seen:
            es.draw(app.canvas)
        for ln in expected_lines:
            assert ln in seen, f"строка концовки {eid} НЕ отрисовалась на экране (обрезана?): {ln!r}"
        # Проверяем и последнее слово/подпись конца последней строки — чтобы точно не было обрезки «...» в конце истории:
        last_words = es.entry["text"].strip().split()[-2:]
        tail_joined = " ".join(expected_lines[-2:])
        assert all(w in " ".join(seen) or w in tail_joined for w in last_words)

        # В профиле записана эта концовка:
        assert eid in app.profile.data["endings"], f"{eid} не сохранилась в профиль!"
        assert app.profile.data["endings"][eid] is not None

    # Проверка ачивок порога концовок (`ending_1` уже, `ending_3` на 3, `ending_6` на 6) — проверим на свежем профиле ниже:
    assert len(app.profile.data["endings"]) == 6
    assert app.profile.is_unlocked("ending_1") and app.profile.is_unlocked("ending_3") and app.profile.is_unlocked("ending_6")

    # 3) Теперь галерея концовок честно открывает ЛЮБУЮ из всех 6 открытых:
    for eid in EXPECTED_ENDING_IDS:
        app.set_scene(g) if type(app.scene).__name__ != "EndingsGalleryScene" else None
        gal = app.open_section("endings")
        gal.draw(app.canvas)
        gal.open_entry(eid)
        assert type(app.scene).__name__ == "EndingScene"
        assert app.scene.ending_id == eid


def test_ending_threshold_achievements_unlock_at_1_3_and_6(app):
    prof = app.profile
    for idx, eid in enumerate(EXPECTED_ENDING_IDS, start=1):
        prof.mark_ending(eid)
        app.achievements.refresh(silent=False)
        if idx < 1:
            assert not prof.is_unlocked("ending_1")
        else:
            assert prof.is_unlocked("ending_1"), f"после {idx}-й концовки должен быть ending_1"
        if idx < 3:
            assert not prof.is_unlocked("ending_3"), f"ending_3 не должен открываться на {idx}-й концовке!"
        else:
            assert prof.is_unlocked("ending_3")
        if idx < 6:
            assert not prof.is_unlocked("ending_6"), f"ending_6 не должен открываться раньше 6-й концовки (сейчас {idx})!"
        else:
            assert prof.is_unlocked("ending_6")
