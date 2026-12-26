# -*- coding: utf-8 -*-
"""Тесты стартового меню настройки громкости (до вопроса об обучении)."""
from __future__ import annotations

import json

import pygame

from game.app import App
from game.ui.audio_setup import AUDIO_ROWS


def test_audio_setup_opens_before_tutorial_prompt_and_persists(make_app):
    app = make_app()
    menu = app.scene
    ov = menu.audio_setup_overlay
    assert ov is not None
    assert not menu.tutorial_prompt
    assert not app.settings.get("audio_setup_done")

    # Пока открыта настройка звука, клики по кнопкам меню за ней заблокированы
    app.input.mouse_pos = menu.difficulty_btn.rect.center
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)
    assert menu.difficulty_overlay is None

    # Подтверждаем кнопкой «Готово — продолжить!» -> сохраняется флаг и появляется выбор шрифта
    app.input.begin_frame()
    app.input.mouse_pos = ov.done_btn.rect.center
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)
    assert menu.audio_setup_overlay is None
    assert menu.font_setup_overlay is not None
    assert not menu.tutorial_prompt
    assert app.settings.get("audio_setup_done") is True
    assert json.loads(app.settings.path.read_text(encoding="utf-8"))["audio_setup_done"] is True

    # Выбор шрифта подтверждается кнопкой «Продолжить» -> следом окно про кровь
    app.input.begin_frame()
    app.input.mouse_pos = menu.font_setup_overlay.buttons[0].rect.center
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)
    assert menu.font_setup_overlay is None
    assert menu.blood_setup_overlay is not None
    assert menu.tutorial_prompt is False, "сначала окно крови, потом обучение"
    assert app.settings.get("font_setup_done") is True
    assert json.loads(app.settings.path.read_text(encoding="utf-8"))["font_setup_done"] is True

    # Окно крови подтверждаем -> только теперь вопрос об обучении
    menu.blood_setup_overlay.confirm()
    app.step(1 / 60)
    assert menu.blood_setup_overlay is None
    assert menu.tutorial_prompt is True
    assert app.settings.get("blood_setup_done") is True

    # При повторном запуске настройка звука, шрифт и кровь больше не появляются
    other = App(data_dir=app.data_dir, headless=True)
    try:
        assert other.scene.audio_setup_overlay is None
        assert other.scene.font_setup_overlay is None
        assert other.scene.blood_setup_overlay is None
        assert other.scene.tutorial_prompt is True
    finally:
        other.quit()


def test_audio_setup_presets_sliders_and_test_buttons(make_app):
    app = make_app()
    menu = app.scene
    ov = menu.audio_setup_overlay
    assert ov is not None

    # Пресет «Тихо (40%)»
    quiet_btn = next(b for _, b in ov.preset_buttons if b.id == "audio_preset_quiet")
    app.input.mouse_pos = quiet_btn.rect.center
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)
    assert abs(app.settings.get("master_volume") - 0.4) < 1e-6

    # Пресет «Без звука»
    mute_btn = next(b for _, b in ov.preset_buttons if b.id == "audio_preset_mute")
    app.input.begin_frame()
    app.input.mouse_pos = mute_btn.rect.center
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)
    assert app.settings.get("master_volume") == 0.0

    # Перетаскивание ползунка sfx_volume до середины
    srect = ov.slider_rects["sfx_volume"]
    app.input.begin_frame()
    app.input.mouse_pos = (srect.x + srect.w // 2, srect.centery)
    app.input.pressed_mouse.add(1)
    app.input.held_mouse.add(1)
    app.step(1 / 60)
    assert ov.dragging_key == "sfx_volume"
    assert 0.45 <= app.settings.get("sfx_volume") <= 0.55

    # Отпускание завершает перетаскивание и сохраняет настройку
    app.input.begin_frame()
    app.input.held_mouse.discard(1)
    app.step(1 / 60)
    assert ov.dragging_key is None
    saved = json.loads(app.settings.path.read_text(encoding="utf-8"))
    assert 0.45 <= saved["sfx_volume"] <= 0.55

    # Кнопка «▶ Тест» срабатывает для каждой категории звука и включает подсветку
    played_synth = []
    played_meme = []
    orig_synth = app.sounds.play_synth
    orig_meme = app.sounds.play_meme
    app.sounds.play_synth = lambda key, **kw: (played_synth.append(key), orig_synth(key, **kw))[1]
    app.sounds.play_meme = lambda name, **kw: (played_meme.append((name, kw.get("category"))), orig_meme(name, **kw))[1]
    try:
        for key, _lbl, _desc, _cat in AUDIO_ROWS:
            btn = next(b for b in ov.row_buttons if b.id == f"audio_setup_{key}_test")
            btn.callback()
            assert ov.active_test_key == key
            assert ov.active_test_t > 0
        assert played_synth  # master, sfx, ui
        assert any(cat == "video" for _n, cat in played_meme)
        assert any(cat in (None, "meme") for _n, cat in played_meme)
    finally:
        app.sounds.play_synth = orig_synth
        app.sounds.play_meme = orig_meme

    # Рендер в обоих шрифтах (Pixeloid и Fira Code) проходит без ошибок
    surf = pygame.Surface((1280, 720))
    for fid in ("pixeloid", "fira_code"):
        app.settings.data["font_id"] = fid
        app.draw(surf)
