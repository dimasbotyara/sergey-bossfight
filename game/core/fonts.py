# -*- coding: utf-8 -*-
"""Менеджер шрифтов с кэшем. По умолчанию — Pixeloid с полной кириллицей."""
from __future__ import annotations

import pygame

from .config import FONT_OPTIONS, asset
from .pixel_font import load_font


class FontManager:
    def __init__(self, settings=None) -> None:
        self.settings = settings
        self._cache: dict[tuple[str, int], pygame.font.Font] = {}

    def _resolve_path(self, font_id: str):
        if font_id == "fira_code_bold":
            bold_p = asset("fonts", "fira-code", "FiraCode-Bold.ttf")
            if bold_p.exists():
                return bold_p
            font_id = "fira_code"
        info = FONT_OPTIONS.get(font_id, FONT_OPTIONS["pixeloid"])
        return asset(*info["path"])

    def get(self, font_id: str | None = None, size: int = 20) -> pygame.font.Font:
        fid = font_id or (self.settings.get("font_id", "pixeloid") if self.settings else "pixeloid")
        if fid != "fira_code_bold" and fid not in FONT_OPTIONS:
            fid = "pixeloid"
        size = max(8, min(160, int(size)))
        key = (fid, size)
        if key in self._cache:
            return self._cache[key]
        path = self._resolve_path(fid)
        font = load_font(path, size) if path.exists() else pygame.font.Font(None, size)
        self._cache[key] = font
        return font

    def current(self, size: int = 20, bold: bool = False) -> pygame.font.Font:
        fid = self.settings.get("font_id", "pixeloid") if self.settings else "pixeloid"
        if bold and fid == "pixeloid":
            fid = "pixeloid_bold"
        elif bold and fid == "fira_code":
            fid = "fira_code_bold"
        return self.get(fid, size)

    def clear(self) -> None:
        self._cache.clear()
