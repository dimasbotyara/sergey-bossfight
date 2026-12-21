#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Точка входа игры «Сергей Боссфайт».

Запуск из корня репозитория:
    python main.py

Для headless-проверки в терминале без монитора:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python main.py --smoke-seconds 5
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="Сергей Боссфайт — 2D пиксельный босс-раш по мемам друзей.")
    parser.add_argument("--mode", choices=("menu", "anya", "famsul"), default="menu", help="С какого экрана начать игру.")
    parser.add_argument("--smoke-seconds", type=float, default=0.0, help="Автоматически закрыть игру через N секунд (для смоука).")
    args = parser.parse_args()

    if args.smoke_seconds > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    import pygame
    from game.app import App

    app = App(initial_scene=args.mode)
    if args.smoke_seconds > 0:
        target = args.smoke_seconds
        while app.time < target and app.running:
            app.handle_window_events()
            if app.input.quit_requested:
                break
            app.step(1.0 / 60.0)
            app.draw(app.canvas)
            app.present()
        app.quit()
    else:
        app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
