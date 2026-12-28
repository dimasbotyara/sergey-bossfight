#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Точка входа игры «Сергей Боссфайт» (версия — `game.__version__`).

Запуск из корня репозитория:
    python main.py

Полезные флаги:
    python main.py --version          — показать версию игры и выйти
    python main.py --no-color         — отключить цветные ANSI-логи в терминале
    python main.py --force-color      — принудительно включить цвета (даже при перенаправлении в файл/пайп)
    python main.py --mode anya        — сразу начать с боя «Сергей + Аня» (доступно: menu, anya, famsul)
    python main.py --smoke-seconds 5  — headless-прогон на dummy SDL драйверах с автозакрытием через 5 секунд
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Проверяем NumPy ДО импорта игровых модулей: на старых CPU его импорт
# может завершиться SIGILL, который невозможно поймать в этом процессе.
from game.core.numpy_compat import ensure_numpy_usable, is_numpy_probe_child

_numpy_usable = ensure_numpy_usable()
if is_numpy_probe_child():
    # Дочерняя копия PyInstaller-приложения нужна только для безопасной проверки
    # импорта NumPy на старом CPU. Не запускаем в ней вторую игру.
    raise SystemExit(0)
if not _numpy_usable:
    print(
        "NumPy недоступен на этом процессоре; игра запущена в режиме без NumPy.",
        file=sys.stderr,
    )

from game import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Сергей Боссфайт — 2D пиксельный босс-раш по мемам друзей.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"Сергей Боссфайт v{__version__}",
    )
    parser.add_argument("--mode", choices=("menu", "anya", "famsul"), default="menu", help="С какого экрана начать игру.")
    parser.add_argument("--smoke-seconds", type=float, default=0.0, help="Автоматически закрыть игру через N секунд (для смоука).")
    parser.add_argument("--no-color", action="store_true", help="Отключить цветные ANSI-коды в консольном выводе.")
    parser.add_argument("--force-color", action="store_true", help="Принудительно включить цветной вывод (даже без терминала).")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    if args.smoke_seconds > 0:
        # Важно: выставляем dummy SDL драйверы ДО импорта pygame (для тестов и сборки скриншотов без X11/Wayland).
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    from game.core.logger import configure_logger

    color_pref = False if args.no_color else (True if args.force_color else None)
    log = configure_logger(color=color_pref)

    import pygame
    from game.app import App

    # Обычный запуск начинается с заставки; smoke-прогон идёт сразу в меню, как раньше.
    initial_scene = "splash" if args.mode == "menu" and args.smoke_seconds <= 0 else args.mode
    app = App(initial_scene=initial_scene, log_boot=True)
    try:
        if args.smoke_seconds > 0:
            target = float(args.smoke_seconds)
            while app.time < target and app.running:
                app.handle_window_events()
                if app.input.quit_requested:
                    break
                app.step(1.0 / 60.0)
                app.draw(app.canvas)
                app.present()
            log.info(f"Smoke-прогон завершён успешно ({app.time:.2f} с игрового времени).", tag="SMOKE")
        else:
            app.run()
    except KeyboardInterrupt:
        log.warning("Прервано пользователем (Ctrl+C).", tag="QUIT")
    finally:
        try:
            app.quit()
        except Exception:
            pass
        try:
            pygame.quit()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
