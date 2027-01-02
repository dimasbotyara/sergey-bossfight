# -*- coding: utf-8 -*-
"""Интерфейс боя: без дублей и «технической» информации.

Замечание игрока: HUD был перегружен — сверху одновременно висели имя режима
(«Сергей + Аня»), диаметр арены и обзор камеры, название трека, тайминг песни,
таймер до следующего дропа, а в плашке игрока — подсказка про ачивку за трату
маны. Теперь сверху только HP Сергея с фазой, снизу — HP/мана/навыки, а
«пульт» из дублирующих надписей убран.
"""
from __future__ import annotations

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.game.battle import BattleScene
from tests.helpers import capture_rendered_texts


def _battle(app, mode):
    b = app.start_battle(mode, skip_intro=True)
    b.state = "fight"
    b.boss_attack_cd = 999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    return b


@pytest.mark.parametrize("mode", [MODE_ANYA, MODE_FAMSUL])
def test_hud_has_no_duplicate_or_tech_noise(app, mode):
    b = _battle(app, mode)
    with capture_rendered_texts() as texts:
        b.draw(app.canvas)
    joined = "\n".join(texts)

    # Имя режима и технические параметры мира больше не печатаются:
    assert "Сергей + Аня" not in joined
    assert "Сергей + Фам Суль" not in joined
    assert "Диам. 2560" not in joined
    assert "Обзор 1280" not in joined
    # Тайминг песни и обратный отсчёт до дропа — тоже (они только отвлекали):
    assert "Песня:" not in joined
    assert "Дроп через" not in joined
    assert "DEMON'S-SHOT" not in joined
    # Подсказка про ачивку за трату маны в бою не нужна:
    assert "Мана потрачено" not in joined

    # А боевая информация на месте: HP Сергея, HP и мана димаса.
    assert "Сергей" in joined
    assert any(t.startswith(f"{int(b.boss_hp)} / {int(b.boss_max_hp)}") for t in texts)
    assert any(t.startswith("HP ") for t in texts)
    assert any(t.startswith("Мана ") for t in texts)


@pytest.mark.parametrize("mode", [MODE_ANYA, MODE_FAMSUL])
def test_hud_has_no_controls_hint_panel(app, mode):
    """Подсказка «[Shift] обзор · [Esc] пауза» убрана полностью (и вторая строка про рулетку/Влада)."""
    b = _battle(app, mode)
    with capture_rendered_texts() as texts:
        b.draw(app.canvas)
    assert not any("[Shift] обзор" in t for t in texts)
    assert not any("[Esc] пауза" in t for t in texts)
    assert not any("[B] шот-рулетка" in t for t in texts)


def test_boss_panel_shows_phase_as_pips_not_text(app):
    b = _battle(app, MODE_ANYA)
    with capture_rendered_texts() as texts:
        b.draw(app.canvas)
    assert not any("Фаза" in t for t in texts), "фаза показывается точками, а не текстом"
    assert b._boss_panel_rect.width > 0
    # Полоса HP — по центру экрана и не во всю ширину (панелей-«полос» слева/справа нет).
    assert abs(b._boss_panel_rect.centerx - app.canvas.get_width() // 2) <= 2


def test_famsul_hud_has_no_right_badges_or_roulette_button(app):
    """Правой верхней стопки больше нет: ни «Фам Суль N/40», ни кнопки рулетки."""
    b = _battle(app, MODE_FAMSUL)
    with capture_rendered_texts() as texts:
        b.draw(app.canvas)
    assert not any("Фам Суль" in t and "/40" in t for t in texts)
    assert b.roulette_btn_rect is None
    assert not any("Шот-рулетка [B]" in t for t in texts)


def test_anya_hud_has_no_roulette_button(app):
    """В бою с Аней правой панели нет — и «мёртвой» кнопки рулетки тоже."""
    b = _battle(app, MODE_ANYA)
    b.draw(app.canvas)
    assert b.roulette_btn_rect is None


def test_drop_badge_never_appears_even_during_drop(app, monkeypatch):
    """Плашка «ДРОП ИДЁТ — ДЕРЖИСЬ!» убрана: не появляется даже внутри дропа."""
    b = _battle(app, MODE_FAMSUL)
    from game.game import battle as B

    monkeypatch.setattr(B, "in_drop", lambda t: True)
    with capture_rendered_texts() as texts:
        b.draw(app.canvas)
    assert not any("ДРОП ИДЁТ" in t for t in texts)


def test_top_ui_zones_follow_the_compact_hud(app):
    """Уведомления/пузыри обходят новые (более компактные) панели сверху."""
    b = _battle(app, MODE_FAMSUL)
    zones = b._top_ui_rects(app.canvas)
    # Самая левая верхняя зона стала ниже прежних 112 px — правый верх занят только у Фам Суль.
    assert all(z.height <= 160 for z in zones)
    assert min(z.height for z in zones) > 0
    assert isinstance(zones, list) and zones

    b2 = _battle(app, MODE_ANYA)
    zones2 = b2._top_ui_rects(app.canvas)
    assert all(z.x < app.canvas.get_width() // 2 for z in zones2), \
        "в бою с Аней справа сверху панелей больше нет"


def test_hud_still_draws_without_errors_in_dead_state(app):
    b = _battle(app, MODE_ANYA)
    b.state = "dead"
    b.draw(app.canvas)          # экран смерти рисует свои надписи
    assert isinstance(app.canvas, pygame.Surface)
    b.state = "fight"
    b.draw(app.canvas)
