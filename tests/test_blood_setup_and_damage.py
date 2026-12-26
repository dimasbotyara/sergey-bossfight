# -*- coding: utf-8 -*-
"""Кровь: настройка (по умолчанию ВЫКЛ), спрайты с ранами, брызги при уроне, первичное меню.

Правила (как их сформулировал заказчик):
  * настройка «Кровь» живёт в меню «Геймплей» и по умолчанию ВЫКЛЮЧЕНА;
  * при уроне игроку летят частицы крови, а спрайт димаса берётся из `dimas_*_hpNN.png`
    по остатку HP (hp90 — легко задет, hp10 — почти труп);
  * при первом запуске после звука и шрифта, но ДО вопроса об обучении, показывается
    отдельное окно про кровь с превью справа: выключено — обычный димас; включено —
    каждые 0.5 с следующий вариант раненого спрайта и частицы крови.
"""
from __future__ import annotations

import pygame

from game.core.config import MODE_FAMSUL
from game.core.input_state import InputState
from game.core.settings import DEFAULT_SETTINGS
from game.ui.blood_setup import BLOOD_PREVIEW_INTERVAL, BLOOD_PREVIEW_STEPS, BloodSetupOverlay


def _menu_without_setup(app):
    """Главное меню, у которого первичные окна звука/шрифта уже пройдены."""
    menu = app.scene
    if menu.audio_setup_overlay is not None:
        menu.audio_setup_overlay.confirm()
        app.step(1.0 / 60.0)
    if menu.font_setup_overlay is not None:
        menu.font_setup_overlay.skip()
        app.step(1.0 / 60.0)
    return menu


# ---------------------------------------------------------------------------
# Настройка
# ---------------------------------------------------------------------------
def test_blood_is_off_by_default_and_setup_survives_restart(app):
    assert DEFAULT_SETTINGS["show_blood"] is False
    assert app.settings.get("show_blood") is False
    assert app.settings.get("blood_setup_done") is False


def test_settings_menu_has_blood_toggle_off_by_default(app):
    scene = app.open_section("settings")
    next(b for b in scene.tab_buttons if b.id == "set_tab_2").callback()
    btn = next(b for b in scene.body_buttons if b.id == "gameplay_show_blood")
    assert app.settings.get("show_blood") is False, "по умолчанию кровь выключена"
    btn.callback()
    assert app.settings.get("show_blood") is True
    btn.callback()
    assert app.settings.get("show_blood") is False


# ---------------------------------------------------------------------------
# Спрайты с ранами
# ---------------------------------------------------------------------------
def test_blood_sprite_steps_follow_remaining_hp(app):
    a = app.assets
    assert a.bob_blood_step(1.0) is None, "при полном HP кровь не нужна"
    assert a.bob_blood_step(0.95) is None
    assert a.bob_blood_step(0.9) == 90
    assert a.bob_blood_step(0.55) == 60
    assert a.bob_blood_step(0.05) == 10
    assert a.bob_blood_step(0.0) == 10, "на нуле HP — самый окровавленный кадр"


def test_blood_sprite_differs_from_clean_and_keeps_size(app):
    a = app.assets
    clean = a.bob_sprite("down", False, 0.0)
    hurt = a.bob_sprite("down", False, 0.0, blood_ratio=0.3)
    assert hurt.get_size() == clean.get_size(), "кровавый кадр не должен менять привязку стоп"
    assert pygame.image.tostring(hurt, "RGBA") != pygame.image.tostring(clean, "RGBA")
    run_hurt = a.bob_sprite("left", True, 0.4, blood_ratio=0.1)
    assert run_hurt.get_size() == a.bob_sprite("left", True, 0.4).get_size()


# ---------------------------------------------------------------------------
# Бой: спрайт по HP + брызги при уроне
# ---------------------------------------------------------------------------
def test_battle_player_sprite_uses_blood_only_when_enabled(app):
    battle = app.start_battle(MODE_FAMSUL, skip_intro=True)
    battle.player_hp = battle.max_player_hp * 0.5
    assert battle._player_blood_ratio() is None, "кровь выключена — обычный спрайт"

    app.settings.set("show_blood", True)
    assert battle._player_blood_ratio() == 0.5


def _blood_sparks(battle) -> int:
    return sum(1 for p in battle.fx.sparks if getattr(p, "kind", "") == "blood")


def test_player_damage_spawns_blood_particles_only_when_enabled(app):
    battle = app.start_battle(MODE_FAMSUL, skip_intro=True)
    battle.invuln_timer = 0.0
    battle._hurt_player(12.0, source="test")
    assert _blood_sparks(battle) == 0, "с выключенной настройкой брызг быть не должно"

    app.settings.set("show_blood", True)
    battle.invuln_timer = 0.0
    battle.parry_timer = 0.0
    assert battle._hurt_player(12.0, source="test")
    assert _blood_sparks(battle) > 0, "при включённой крови урон должен давать брызги"


def test_blood_particles_are_blood_colored_and_fall(app):
    battle = app.start_battle(MODE_FAMSUL, skip_intro=True)
    app.settings.set("show_blood", True)
    battle.fx.blood_burst(battle.player_pos.x, battle.player_pos.y - 28, count=10, speed=200)
    drops = [p for p in battle.fx.sparks if p.kind == "blood"]
    assert len(drops) == 10
    for d in drops:
        assert d.grav > 0, "капли должны падать, а не летать как искры"
        assert d.color[0] > 100 and d.color[1] < 60, f"цвет не похож на кровь: {d.color}"
    vy0 = drops[0].vy
    battle.fx.update(0.2)
    assert drops[0].vy > vy0 + 50, "гравитация не разгоняет каплю вниз"


# ---------------------------------------------------------------------------
# Первичное меню про кровь
# ---------------------------------------------------------------------------
def test_blood_setup_shows_after_font_and_before_tutorial(app):
    menu = app.scene
    menu.audio_setup_overlay.confirm()
    app.step(1.0 / 60.0)
    assert menu.font_setup_overlay is not None
    menu.font_setup_overlay.skip()
    app.step(1.0 / 60.0)

    assert isinstance(menu.blood_setup_overlay, BloodSetupOverlay), "окно крови должно идти после шрифта"
    assert menu.tutorial_prompt is False, "вопрос об обучении ещё рано"
    assert app.settings.get("show_blood") is False

    menu.blood_setup_overlay.confirm()
    app.step(1.0 / 60.0)
    assert menu.blood_setup_overlay is None
    assert app.settings.get("blood_setup_done") is True
    assert menu.tutorial_prompt is True, "после крови — вопрос об обучении"


def test_blood_setup_not_shown_again_after_confirm(app):
    menu = _menu_without_setup(app)
    menu.blood_setup_overlay.confirm()
    app.step(1.0 / 60.0)
    app.go_main_menu()
    menu2 = app.scene
    assert menu2.audio_setup_overlay is None
    assert menu2.font_setup_overlay is None
    assert menu2.blood_setup_overlay is None


def test_blood_setup_skip_leaves_blood_off(app):
    menu = _menu_without_setup(app)
    overlay = menu.blood_setup_overlay
    overlay.skip()
    app.step(1.0 / 60.0)
    assert app.settings.get("blood_setup_done") is True
    assert app.settings.get("show_blood") is False, "пропуск оставляет кровь выключенной"


def test_blood_setup_preview_cycles_variants_and_spawns_particles(app):
    overlay = BloodSetupOverlay(app)
    assert overlay.enabled is False
    assert overlay._drops == []
    overlay.update(BLOOD_PREVIEW_INTERVAL * 1.5, InputState())
    assert overlay._step_i == 0, "без крови превью не прощёлкивает варианты"

    overlay.choose(True)
    assert app.settings.get("show_blood") is True
    assert overlay._drops, "включили кровь — должны появиться частицы"
    for _ in range(3):
        overlay.update(BLOOD_PREVIEW_INTERVAL, InputState())
    assert overlay._step_i == 3 % len(BLOOD_PREVIEW_STEPS), "каждые 0.5 с — следующий вариант урона"

    overlay.choose(False)
    assert app.settings.get("show_blood") is False
    overlay._drops.clear()
    overlay.update(BLOOD_PREVIEW_INTERVAL, InputState())
    assert overlay._step_i == 0 and not overlay._drops


def test_blood_setup_draws_without_errors_when_enabled(app):
    menu = _menu_without_setup(app)
    overlay = menu.blood_setup_overlay
    overlay.choose(True)
    for _ in range(30):
        app.step(1.0 / 60.0)
    surf = pygame.Surface((1280, 720))
    app.draw(surf)
    assert not overlay.closed
