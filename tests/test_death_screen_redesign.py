# -*- coding: utf-8 -*-
"""Регрессионные тесты обновлённого экрана смерти со статистикой попытки."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game.app import App
from game.game.battle import BattleScene
from game.game.death_timing import DISAPPOINTED_AT
from game.ui.death_screen import humanize_death_cause
from tests.helpers import capture_draw_calls, capture_rendered_texts


def test_humanize_death_cause_maps_special_and_codex():
    assert humanize_death_cause("blackout") == "Отключачка от алкоголя"
    assert humanize_death_cause("dozer") == "Дозер"
    assert humanize_death_cause("laser_sweep") == "Двойная зачистка глазами"
    assert humanize_death_cause("") == "Ярость Сергея"


def test_death_cause_is_never_left_in_english():
    """«Смерть от: Shmup» — непонятно. Все виды снарядов и ловушек переведены."""
    for src, expected in {
        "shmup": "Шутер-веер пуль",
        "orb": "Сфера маны",
        "flag": "Барабан с флагами",
        "neuro": "Нейро-орбы короля нейронки",
        "split_orb": "Разделяшки",
        "cork": "Пробка Пандемониума",
        "head": "Головокружительный спин-шот",
        "bullet": "Снаряд Сергея",
        "bomb": "Бомба с неба",
        "fire": "Фосфорный пожар",
        "gas": "Газовая атака",
        "lemon": "Кислый лимонад",
        "rocket": "Ракетная сирена",
        "tnt": "Динамитная цепочка",
    }.items():
        assert humanize_death_cause(src) == expected, src
        # Ни одного латинского слова в подписи причины смерти.
        assert not any("a" <= ch.lower() <= "z" for ch in humanize_death_cause(src)), src


def test_death_snapshot_tracks_stats_best_progress_and_resets_on_retry():
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1920, 1080),
        )
        app.settings.set("font_id", "fira_code")
        app.settings.set("difficulty", "normal")
        b = BattleScene(app, mode="famsul")
        app.set_scene(b)
        b.battle_time = 65.0
        b.boss_max_hp = 9600.0
        b.boss_hp = 4800.0
        b.boss_phase = 2
        b.damage_taken = 140.0
        b.parry_count = 5
        b.reflect_count = 3
        b.mana_spent_total = 210.0
        app.profile.add_stat("shots_fired", 25, save=False)
        app.profile.add_stat("femboy_ults", 1, save=False)

        assert b._hurt_player(999.0, source="dozer", pierce_dodge=True) is True
        snap = b._death_snapshot
        assert snap is not None
        assert snap["difficulty_name"] == "Честный «67»"
        assert snap["pct_dealt"] == 50.0
        assert snap["damage_dealt"] == 4800.0
        assert snap["is_new_best"] is True
        assert snap["best_pct"] == 50.0
        assert snap["parry_count"] == 5
        assert snap["reflect_count"] == 3
        assert snap["shots_fired"] == 25
        assert snap["ults"] == 1
        assert snap["cause_label"] == "Дозер"
        assert snap["deaths_total"] >= 1

        # Отрисовка фазы disappointed с Fira Code на Hi-DPI не падает:
        b.death_t = DISAPPOINTED_AT + 0.8
        app.draw()
        app.present()

        # После респавна счётчики попытки сброшены:
        b._respawn_fight_state()
        assert b._death_snapshot is None
        assert b.parry_count == 0
        assert b.reflect_count == 0
        assert b.battle_time == 0.0


def test_long_death_quote_renders_without_crashing(app):
    """Многострочная цитата раньше падала: `draw_text_lines` не принимал line_gap/anchor
    и получал список строк вместо текста."""
    b = BattleScene(app, mode="anya")
    app.set_scene(b)
    b._enter_death()
    b._death_quote = (
        "Это очень длинная цитата Сергея, которая точно должна перенестись "
        "на несколько строк в карточке смерти и проверить отрисовку."
    )
    b.death_t = DISAPPOINTED_AT + 0.8

    with capture_rendered_texts() as texts:
        app.draw()

    assert any("длинная цитата" in text for text in texts)


def test_draw_text_lines_supports_anchor_and_line_gap(app):
    from game.core.utils import draw_text_lines

    surf = app.canvas
    font = app.fonts.current(20, bold=True)
    with capture_draw_calls() as calls:
        draw_text_lines(
            surf,
            font,
            "one two three four five six seven eight nine ten",
            (640, 300),
            120,
            anchor="midtop",
            line_gap=8,
        )

    assert len(calls) >= 2
    assert all(pos[0] == 640 for _text, pos in calls)
    assert calls[1][1][1] - calls[0][1][1] == font.get_height() + 8


def test_best_progress_counts_only_the_selected_difficulty():
    """«Лучший прогресс» — рекорд ТОЛЬКО выбранной сложности, а не за всё время игры.

    Раньше ключ рекорда был один на режим (`best_boss_dmg_pct_famsul`), поэтому
    лёгкая попытка на «Прогулке» затирала рекорд «Кошмара», и на экране смерти
    показывался чужой рекорд. Формулировку бейджа («Лучший прогресс: …») не меняем.
    """
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1280, 720),
        )

        def die(difficulty: str, pct: float) -> dict:
            app.settings.set("difficulty", difficulty)
            b = BattleScene(app, mode="famsul")
            app.set_scene(b)
            b.boss_max_hp = 9600.0
            b.boss_hp = 9600.0 * (1.0 - pct / 100.0)
            assert b._hurt_player(999.0, source="dozer", pierce_dodge=True) is True
            return dict(b._death_snapshot)

        normal_first = die("normal", 50.0)
        assert normal_first["best_pct"] == 50.0 and normal_first["is_new_best"] is True

        # Своя сложность — свой рекорд: слабая попытка на «Прогулке» не видит рекорд 50%.
        story = die("story", 30.0)
        assert story["best_pct"] == 30.0, "на «Прогулке» показан рекорд другой сложности"
        assert story["is_new_best"] is True

        # Повторная слабая попытка на «Честном» — рекорд этой сложности на месте.
        normal_again = die("normal", 20.0)
        assert normal_again["best_pct"] == 50.0
        assert normal_again["is_new_best"] is False

        # Кошмар не наследует чужие рекорды и стартует с нуля.
        nightmare = die("nightmare", 12.5)
        assert nightmare["best_pct"] == 12.5

        stats = app.profile.data["stats"]
        assert stats["best_boss_dmg_pct_famsul_normal"] == 50.0
        assert stats["best_boss_dmg_pct_famsul_story"] == 30.0
        assert stats["best_boss_dmg_pct_famsul_nightmare"] == 12.5
        assert "best_boss_dmg_pct_famsul" not in stats, "общий на все сложности ключ больше не пишем"

        # Бейдж на экране смерти сохраняет прежнюю формулировку.
        b2 = BattleScene(app, mode="famsul")
        app.set_scene(b2)
        app.settings.set("difficulty", "normal")
        b2.boss_max_hp = 9600.0
        b2.boss_hp = 9600.0 * 0.5
        b2._hurt_player(999.0, source="dozer", pierce_dodge=True)
        b2.death_t = DISAPPOINTED_AT + 0.8
        with capture_rendered_texts() as seen:
            app.draw(app.canvas)
        assert "Лучший прогресс: 50.0%" in seen, f"бейдж рекорда пропал: {seen}"


def test_red_coin_icon_is_kenney_coins_tile_colored_coin_red():
    """Иконка красной монеты — реальный тайл №237 «coins» из kenney 1-bit pack,
    перекрашенный в обязательный COIN_RED (#e6482e), а не кружок, нарисованный кодом."""
    import json

    import pygame

    from game.core.config import COIN_RED, asset
    from game.ui.coin_reward import (
        COIN_TILE,
        _SHEET_COLS,
        _TILE_SIZE,
        _kenney_sheet,
        red_coin_icon,
    )

    defs = json.loads(asset("kenney_1-bit-pack", "tile_definitions.json").read_text(encoding="utf-8"))
    assert defs["tiles"][str(COIN_TILE)]["name"] == "coins"
    assert defs["tiles"][str(COIN_TILE)]["type"] == "icon"

    sheet = _kenney_sheet()
    assert sheet is not None
    tile = sheet.subsurface(pygame.Rect(
        (COIN_TILE % _SHEET_COLS) * _TILE_SIZE,
        (COIN_TILE // _SHEET_COLS) * _TILE_SIZE,
        _TILE_SIZE, _TILE_SIZE,
    ))
    icon = red_coin_icon(_TILE_SIZE)
    assert icon is not None and icon.get_size() == (_TILE_SIZE, _TILE_SIZE)
    # Форма/альфа в точности повторяют тайл, а все видимые пиксели — COIN_RED.
    for y in range(_TILE_SIZE):
        for x in range(_TILE_SIZE):
            r, g, b, a = icon.get_at((x, y))
            assert a == tile.get_at((x, y))[3]
            if a:
                assert (r, g, b) == COIN_RED


def test_death_screen_coin_reward_layout_has_no_overlap(app):
    """Счётчик красных монет не накладывается ни на заголовок, ни на бейджи,
    а кнопки «Попробовать ещё раз» / «В главное меню» не перекрывают карточки."""
    b = BattleScene(app, mode="anya")
    app.set_scene(b)
    b.boss_max_hp = 21600.0
    b.boss_hp = 14107.0
    b.damage_taken = 200.0
    b._hurt_player(9999.0, source="orb", pierce_dodge=True)
    b.death_t = DISAPPOINTED_AT + 1.0

    with capture_draw_calls() as calls:
        app.draw()

    by_text = dict(calls)
    title = next(t for t in by_text if t.startswith("Красные монеты: +"))
    detail = next(t for t in by_text if t.startswith("Новый прогресс:"))
    # Бейдж нижнего ряда: «НОВЫЙ РЕКОРД» (первая попытка) или «Лучший прогресс».
    pill = next(t for t in by_text if ("прогресс:" in t or "РЕКОРД:" in t) and t != detail)
    title_pos = by_text[title]
    detail_pos = by_text[detail]
    pill_pos = by_text[pill]

    title_h = app.fonts.current(16, bold=True).get_height()
    detail_h = app.fonts.current(12).get_height()
    assert title_pos[1] + title_h < detail_pos[1], "заголовок и разбивка монет накладываются"
    assert detail_pos[1] + detail_h < pill_pos[1] - 20, "разбивка монет задевает нижние бейджи"

    # Карточки заканчиваются на y=604, кнопки расположены ниже и целиком на экране.
    card_bottom = 604
    for btn in b._death_buttons:
        assert btn.rect.top >= card_bottom, f"кнопка {btn.id} перекрывает карточку"
        assert btn.rect.bottom <= 720, f"кнопка {btn.id} уходит за экран"
