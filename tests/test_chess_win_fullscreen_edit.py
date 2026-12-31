# -*- coding: utf-8 -*-
"""Эдит «edit.mp4» на весь экран после победы над Навальным в шахматах.

Проверяем только главное: ассет подготовлен и громкий, мат открывает плеер в режиме
`fullscreen`, любая клавиша/клик пропускает (после короткой защиты), а чёрные поля
по бокам остаются чёрными (видео по центру, без рамок).
"""
from __future__ import annotations

import json

import pygame

from game.core.config import ASSETS_DIR, CANVAS_H, CANVAS_W
from game.video_player import CHESS_EDIT_VIDEO_ID, FULLSCREEN_SKIP_GUARD, VideoOverlay
from tests.test_chess_match import _drive_to_walk, _shop_entry_scene


def test_chess_edit_asset_is_prepared_fullscreen_and_loud():
    gen = ASSETS_DIR / "generated" / "videos"
    entry = json.loads((gen / "manifest.json").read_text(encoding="utf-8"))[CHESS_EDIT_VIDEO_ID]
    assert entry["fullscreen"] is True
    assert entry["loud"] is False                      # без ×0.4: громкость уже в файле
    assert (gen / entry["file"]).stat().st_size == sum(ln for _, ln in entry["frames"])
    assert (gen / entry["audio"]).exists()
    assert entry["frame_w"] <= CANVAS_W and entry["frame_h"] == CANVAS_H   # 854x720 вписывается по высоте


def test_player_win_opens_fullscreen_edit(app):
    from game.game.chess_match import FakeEngine
    d = _shop_entry_scene(app)
    _drive_to_walk(d)
    d._chess_engine = FakeEngine()
    d._open_chess()
    d._on_chess_result("win")
    ov = app.video_overlay
    assert isinstance(ov, VideoOverlay)
    assert ov.mode == "fullscreen" and ov.vid_id == CHESS_EDIT_VIDEO_ID


def test_fullscreen_skips_on_any_key_after_guard(app):
    ov = VideoOverlay(app, CHESS_EDIT_VIDEO_ID, mode="fullscreen")
    inp = app.input
    inp.key_presses.clear(); inp.pressed_mouse.clear()

    # Клик/клавиша в первые доли секунды (тот самый выигрышный клик) — не пропускают.
    inp.key_presses.append((pygame.K_x, pygame.KSCAN_X, "x"))
    assert ov.update(0.05, inp) is False
    inp.key_presses.clear()

    ov.update(FULLSCREEN_SKIP_GUARD, inp)
    inp.key_presses.append((pygame.K_x, pygame.KSCAN_X, "x"))
    assert ov.update(0.01, inp) is True
    assert ov.closed and ov.vid_id == CHESS_EDIT_VIDEO_ID
    inp.key_presses.clear()


def test_fullscreen_mouse_click_also_skips_and_no_ui_is_drawn(app):
    ov = VideoOverlay(app, CHESS_EDIT_VIDEO_ID, mode="fullscreen")
    inp = app.input
    inp.key_presses.clear(); inp.pressed_mouse.clear()
    ov.update(FULLSCREEN_SKIP_GUARD + 0.1, inp)
    assert not ov.closed

    canvas = pygame.Surface((CANVAS_W, CANVAS_H))
    ov.draw(canvas)
    assert ov._buttons == []
    # Видео по центру: поля слева и справа — чисто чёрные (пиллар-бокс 854 из 1280).
    left_margin = (CANVAS_W - ov.stream.frame_w) // 2
    assert canvas.get_at((0, CANVAS_H // 2))[:3] == (0, 0, 0)
    assert canvas.get_at((left_margin - 2, CANVAS_H // 2))[:3] == (0, 0, 0)
    assert canvas.get_at((CANVAS_W - left_margin + 2, CANVAS_H // 2))[:3] == (0, 0, 0)

    inp.pressed_mouse.add(1)
    assert ov.update(0.01, inp) is True
    inp.pressed_mouse.clear()
