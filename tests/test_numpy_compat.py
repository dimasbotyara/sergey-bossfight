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
    # apply_alpha_safe уже не использует NumPy — проверяем, что фолбэк работает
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


def test_frozen_numpy_probe_relaunches_app_without_python_c(monkeypatch):
    from game.core import numpy_compat

    monkeypatch.setattr(numpy_compat.sys, "frozen", True, raising=False)
    command, env = numpy_compat._numpy_probe_command()
    assert command == [sys.executable]
    assert env is not None and env["SERGEY_NUMPY_PROBE_CHILD"] == "1"


def test_source_numpy_probe_uses_python_c(monkeypatch):
    from game.core import numpy_compat

    monkeypatch.delattr(numpy_compat.sys, "frozen", raising=False)
    command, env = numpy_compat._numpy_probe_command()
    assert command == [sys.executable, "-c", "import numpy"]
    assert env is None
