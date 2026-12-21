# -*- coding: utf-8 -*-
"""Небольшие помощники для тестов (ввод, кадры, перехват всех отрисованных текстовых строк)."""
from __future__ import annotations

import contextlib

import pygame


def step(app, frames: int = 1, dt: float = 1.0 / 60.0, draw: bool = True) -> None:
    for _ in range(frames):
        app.step(dt)
        if draw:
            app.draw(app.canvas)


def click_pos(app, pos, button: int = 1) -> None:
    app.input.mouse_pos = (int(pos[0]), int(pos[1]))
    app.input.pressed_mouse = {int(button)}
    app.input.held_mouse = {int(button)}
    step(app, 1)
    app.input.pressed_mouse.discard(int(button))
    app.input.held_mouse.discard(int(button))
    app.input.begin_frame()


def click_button(app, btn) -> None:
    click_pos(app, btn.rect.center)


def press_key(app, sc: int, draw: bool = True) -> None:
    """Нажимает физическую клавишу ровно на 1 кадр (скан-код и keycode работают одинаково)."""
    app.input.pressed_scancodes.add(int(sc))
    app.input.held_scancodes.add(int(sc))
    app.input.key_presses.append((int(sc), int(sc), ""))
    step(app, 1, draw=draw)
    app.input.pressed_scancodes.discard(int(sc))
    app.input.held_scancodes.discard(int(sc))
    app.input.key_presses.clear()


def hold_scancode(app, sc: int) -> None:
    app.input.held_scancodes.add(int(sc))


def release_scancode(app, sc: int) -> None:
    app.input.held_scancodes.discard(int(sc))
    app.input.pressed_scancodes.discard(int(sc))


@contextlib.contextmanager
def capture_rendered_texts():
    """Перехватывает все вызовы отрисовки текста проекта (`game.core.utils.draw_text`) во всех модулях игры.

    Запоминает строки `text` в порядке вызовов, поэтому можно строго проверить, какие подписи/цитаты
    реально выводятся игроку на экран. (`pygame.font.Font` — C-тип и неизменяемый, поэтому перехватываем draw_text.)
    """
    import sys as _sys
    from game.core.utils import draw_text as orig_draw_text

    seen: list[str] = []
    patched_modules = []

    def spy_draw_text(surf, font, text, pos, *args, **kwargs):
        seen.append(str(text))
        return orig_draw_text(surf, font, text, pos, *args, **kwargs)

    for name, mod in list(_sys.modules.items()):
        if mod is not None and (name == "game" or name.startswith("game.")):
            if getattr(mod, "draw_text", None) is orig_draw_text:
                try:
                    setattr(mod, "draw_text", spy_draw_text)
                    patched_modules.append(mod)
                except Exception:
                    pass

    try:
        yield seen
    finally:
        for mod in patched_modules:
            try:
                setattr(mod, "draw_text", orig_draw_text)
            except Exception:
                pass


@contextlib.contextmanager
def capture_draw_calls():
    """Возвращает список `(text, (pos_x, pos_y))` всех отрисованных через `utils.draw_text` строк."""
    import sys as _sys
    from game.core.utils import draw_text as orig_draw_text

    seen: list[tuple[str, tuple]] = []
    patched_modules = []

    def spy_draw_text(surf, font, text, pos, *args, **kwargs):
        try:
            px, py = float(pos[0]), float(pos[1])
        except Exception:
            px, py = 0.0, 0.0
        seen.append((str(text), (px, py)))
        return orig_draw_text(surf, font, text, pos, *args, **kwargs)

    for name, mod in list(_sys.modules.items()):
        if mod is not None and (name == "game" or name.startswith("game.")):
            if getattr(mod, "draw_text", None) is orig_draw_text:
                try:
                    setattr(mod, "draw_text", spy_draw_text)
                    patched_modules.append(mod)
                except Exception:
                    pass
    try:
        yield seen
    finally:
        for mod in patched_modules:
            try:
                setattr(mod, "draw_text", orig_draw_text)
            except Exception:
                pass
