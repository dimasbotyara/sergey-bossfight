# -*- coding: utf-8 -*-
"""Подтверждение выхода из главного меню и кнопка закрытия."""
from __future__ import annotations

import pygame

from game.ui.widgets import load_rpg_icon
from tests.helpers import capture_rendered_texts, click_button, press_key


def _clean_menu(app):
    """Пропустить первичные настройки, чтобы проверять обычное главное меню."""
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    return menu


def test_esc_opens_exit_confirmation_with_yes_and_no(app):
    menu = _clean_menu(app)
    press_key(app, pygame.KSCAN_ESCAPE)

    assert menu.exit_confirm_open
    assert app.running, "Esc не должен сразу закрывать игру"
    with capture_rendered_texts() as seen:
        app.draw(app.canvas)
    assert "Выйти из игры?" in seen
    assert "Да" in seen and "Нет" in seen


def test_exit_confirmation_can_be_cancelled_and_confirmed(app):
    menu = _clean_menu(app)
    menu.open_exit_confirm()
    press_key(app, pygame.KSCAN_ESCAPE)
    assert not menu.exit_confirm_open
    assert app.running

    menu.open_exit_confirm()
    menu.confirm_exit()
    assert not menu.exit_confirm_open
    assert not app.running
    assert app.input.quit_requested


def test_close_button_uses_rpg_icon_and_opens_the_same_confirmation(app):
    menu = _clean_menu(app)
    assert menu.close_btn.icon == "delete"
    assert load_rpg_icon("delete", 28) is not None
    assert menu.close_btn.rect.right == 1252
    assert menu.difficulty_btn.rect.right < menu.close_btn.rect.left

    click_button(app, menu.close_btn)
    assert menu.exit_confirm_open
    assert app.running


def test_exit_confirmation_has_opening_animation(app):
    menu = _clean_menu(app)
    menu.open_exit_confirm()
    assert menu.exit_confirm_t == 0.0
    assert menu.exit_confirm_duration > 0.0
    app.step(0.05)
    assert 0.0 < menu.exit_confirm_t < menu.exit_confirm_duration
    app.draw(app.canvas)
    for _ in range(15):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)
    assert menu.exit_confirm_t >= menu.exit_confirm_duration
    # Повторное открытие снова запускает анимацию с начала.
    menu.cancel_exit()
    menu.open_exit_confirm()
    assert menu.exit_confirm_t == 0.0


def test_esc_closes_an_open_overlay_instead_of_opening_exit_confirmation(app):
    menu = _clean_menu(app)
    menu.toggle_difficulty()
    press_key(app, pygame.KSCAN_ESCAPE)

    assert menu.difficulty_overlay is None
    assert not menu.exit_confirm_open
