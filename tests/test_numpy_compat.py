# -*- coding: utf-8 -*-
"""Fallback для старых CPU: NumPy можно отключить без падения игры."""
from __future__ import annotations

import sys

import pygame
import pytest


def test_numpy_blocker_raises_import_error(monkeypatch):
    from game.core.numpy_compat import _NumpyBlocker

    blocker = _NumpyBlocker()
    with pytest.raises(ImportError):
        blocker.find_spec("numpy")
    assert blocker.find_spec("pygame") is None


def test_apply_alpha_without_numpy(monkeypatch):
    import game.core.utils as utils

    pygame.init()
    surf = pygame.Surface((4, 4), pygame.SRCALPHA)
    surf.fill((10, 20, 30, 200))
    monkeypatch.setattr(utils, "np", None)
    out = utils.apply_alpha_safe(surf, 128)
    assert out.get_size() == (4, 4)
    assert out.get_at((0, 0))[3] == 100


def test_pixel_font_falls_back_to_freetype(monkeypatch):
    import game.core.pixel_font as pf

    pygame.init()
    monkeypatch.setattr(pf, "np", None)
    path = "assets/fonts/pixeloid/PixeloidSans.ttf"
    font = pf.load_font(path, 18)
    img = font.render("АБВ", True, (255, 255, 255))
    assert img.get_width() > 0


def test_numpy_probe_can_be_skipped(monkeypatch):
    from game.core.numpy_compat import ensure_numpy_usable

    monkeypatch.setenv("SERGEY_SKIP_NUMPY_PROBE", "1")
    monkeypatch.delenv("SERGEY_NUMPY_DISABLED", raising=False)
    assert ensure_numpy_usable() is True
