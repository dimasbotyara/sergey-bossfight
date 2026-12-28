# -*- coding: utf-8 -*-
"""Миграция движка с pygame на pygame-ce: зависимость в requirements.txt,
честное имя движка в sysinfo и сам факт CE под импортом `pygame`."""
from __future__ import annotations

import re
from importlib import metadata
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent


def _requirement_names() -> list[str]:
    names = []
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name = re.split(r"[<>=!~;\s\[]", line, maxsplit=1)[0]
        names.append(name.lower())
    return names


def test_requirements_install_pygame_ce_not_pygame():
    names = _requirement_names()
    assert "pygame-ce" in names
    assert "pygame" not in names


def test_running_engine_is_pygame_ce():
    # pygame-ce ставится тем же модулем `pygame`, но выставляет IS_CE=True;
    # обычного pygame после миграции в зависимостях быть не должно.
    assert bool(getattr(pygame, "IS_CE", False))  # pygame-ce выставляет IS_CE=1
    assert metadata.version("pygame-ce") == str(pygame.version.ver)


def test_sysinfo_reports_pygame_ce_engine():
    from game.core.sysinfo import collect_system_info

    info = collect_system_info(app=None)
    assert info["engine"] == "pygame-ce"
    assert info["pygame"] == str(pygame.version.ver)
    assert info["sdl"]  # версия SDL подхватилась и печатается рядом
