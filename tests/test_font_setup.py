# -*- coding: utf-8 -*-
"""Первый запуск: выбор шрифта (Pixeloid / Fira Code) после настройки звука и до вопроса об обучении."""
from __future__ import annotations

import json

import pygame

from game.app import App
from game.ui.font_setup import FontSetupOverlay


def _click(app, pos) -> None:
    app.input.mouse_pos = pos
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)


def _press_key(app, key: int, scancode: int, uni: str = "") -> None:
    app.input.key_presses.append((key, scancode, uni))
    app.step(1 / 60)


def test_font_setup_appears_after_audio_and_before_tutorial(make_app):
    app = make_app()
    menu = app.scene
    # Порядок первого запуска: звук -> шрифт -> обучение.
    assert menu.audio_setup_overlay is not None
    assert menu.font_setup_overlay is None
    assert not menu.tutorial_prompt

    menu.dismiss_audio_setup()
    ov = menu.font_setup_overlay
    assert isinstance(ov, FontSetupOverlay)
    assert not menu.tutorial_prompt
    assert not app.settings.get("font_setup_done")

    # Пока открыто окно выбора шрифта, меню под ним не кликается.
    _click(app, menu.difficulty_btn.rect.center)
    assert menu.difficulty_overlay is None

    # Клик по карточке Fira Code применяет шрифт сразу.
    _click(app, ov.card_rects["fira_code"].center)
    assert ov.selected == "fira_code"
    assert app.settings.get("font_id") == "fira_code"

    # «Продолжить» закрывает выбор; дальше идёт окно крови, и только потом обучение.
    _click(app, ov.buttons[0].rect.center)
    assert menu.font_setup_overlay is None
    assert menu.blood_setup_overlay is not None
    assert not menu.tutorial_prompt
    assert app.settings.get("font_setup_done") is True
    saved = json.loads(app.settings.path.read_text(encoding="utf-8"))
    assert saved["font_setup_done"] is True
    assert saved["font_id"] == "fira_code"

    menu.blood_setup_overlay.skip()
    app.step(1 / 60)
    assert menu.tutorial_prompt

    # Повторный запуск: выбора шрифта больше нет, а выбранный шрифт сохранён.
    other = App(data_dir=app.data_dir, headless=True)
    try:
        assert other.scene.font_setup_overlay is None
        assert other.scene.blood_setup_overlay is None
        assert other.scene.tutorial_prompt
        assert other.settings.get("font_id") == "fira_code"
    finally:
        other.quit()


def test_font_setup_keyboard_and_skip(make_app):
    app = make_app()
    menu = app.scene
    menu.dismiss_audio_setup()
    ov = menu.font_setup_overlay
    assert ov is not None

    # Клавиша «1» выбирает Pixeloid.
    _press_key(app, pygame.K_1, pygame.KSCAN_1, "1")
    assert ov.selected == "pixeloid"
    assert app.settings.get("font_id") == "pixeloid"

    # Клавиша «2» выбирает Fira Code.
    _press_key(app, pygame.K_2, pygame.KSCAN_2, "2")
    assert ov.selected == "fira_code"
    assert app.settings.get("font_id") == "fira_code"

    # Escape пропускает выбор: окно закрывается, следом — окно крови, потом обучение.
    _press_key(app, pygame.K_ESCAPE, pygame.KSCAN_ESCAPE, "\x1b")
    assert menu.font_setup_overlay is None
    assert app.settings.get("font_setup_done") is True
    assert menu.blood_setup_overlay is not None
    assert not menu.tutorial_prompt

    # Escape в окне крови тоже пропускает шаг (кровь остаётся выключенной).
    _press_key(app, pygame.K_ESCAPE, pygame.KSCAN_ESCAPE, "\x1b")
    assert menu.blood_setup_overlay is None
    assert app.settings.get("blood_setup_done") is True
    assert app.settings.get("show_blood") is False
    assert menu.tutorial_prompt

    other = App(data_dir=app.data_dir, headless=True)
    try:
        assert other.scene.font_setup_overlay is None
        assert other.scene.blood_setup_overlay is None
    finally:
        other.quit()


def test_font_setup_draws_both_previews(make_app):
    app = make_app()
    menu = app.scene
    menu.dismiss_audio_setup()
    ov = menu.font_setup_overlay
    assert ov is not None
    surf = pygame.Surface((1280, 720))
    for fid in ("pixeloid", "fira_code"):
        ov.choose(fid)
        ov.open_t = ov.open_duration + 1.0
        ov.draw(surf)
    # Превью кэшируется: повторная отрисовка не пересоздаёт поверхности.
    first = ov._preview_surface("fira_code")
    assert ov._preview_surface("fira_code") is first
