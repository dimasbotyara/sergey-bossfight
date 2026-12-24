# -*- coding: utf-8 -*-
"""Менеджер шрифтов с кэшем. По умолчанию — Pixeloid с полной кириллицей."""
from __future__ import annotations

import pygame

from .config import FONT_BOLD_FACE, FONT_FACES, FONT_OPTIONS, asset
from .pixel_font import load_font


class FontManager:
    def __init__(self, settings=None) -> None:
        self.settings = settings
        self._cache: dict[tuple[str, int], pygame.font.Font] = {}

    def _resolve_path(self, face_id: str):
        path = asset(*FONT_FACES[face_id])
        return path

    def get(self, font_id: str | None = None, size: int = 20) -> pygame.font.Font:
        """Шрифт по внутреннему id (`pixeloid`, `pixeloid_bold`, `fira_code`, `fira_code_bold`)."""
        fid = font_id or (self.settings.get("font_id", "pixeloid") if self.settings else "pixeloid")
        if fid not in FONT_FACES:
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
        """Шрифт выбранной в настройках гарнитуры; `bold=True` — её жирное начертание для заголовков."""
        fid = self.settings.get("font_id", "pixeloid") if self.settings else "pixeloid"
        if fid not in FONT_OPTIONS:
            fid = "pixeloid"
        if bold:
            fid = FONT_BOLD_FACE.get(fid, fid)
        return self.get(fid, size)

    def clear(self) -> None:
        self._cache.clear()
