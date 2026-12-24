# -*- coding: utf-8 -*-
"""Безопасная проверка NumPy для старых CPU.

На очень старых процессорах (например, Intel Core 2 Duo) современные
колёса NumPy могут падать с SIGILL прямо при импорте.  Поймать SIGILL в
том же процессе нельзя, поэтому проверяем импорт в дочернем процессе.
Если он не прошёл, блокируем импорт NumPy в игровом процессе: все места,
где NumPy не обязателен, уходят на чистый Python/pygame-путь.
"""
from __future__ import annotations

import os
import subprocess
import sys
from importlib.abc import MetaPathFinder


class _NumpyBlocker(MetaPathFinder):
    """Запрещает импорт NumPy после неудачной проверки."""

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "numpy" or fullname.startswith("numpy."):
            raise ImportError(
                "NumPy недоступен на этом CPU (SIGILL при импорте); "
                "игра продолжит работу без NumPy."
            )
        return None


def ensure_numpy_usable() -> bool:
    """Проверяет NumPy в отдельном процессе и при необходимости блокирует его.

    Возвращает True, если NumPy можно импортировать в основном процессе.
    Результат кэшируется в переменной окружения, чтобы не запускать пробу
    повторно (например, при перезапуске интерпретатора внутри тестов).
    """
    if os.environ.get("SERGEY_NUMPY_DISABLED") == "1":
        sys.meta_path.insert(0, _NumpyBlocker())
        return False
    if "numpy" in sys.modules:
        return True
    # Позволяет отключить пробу вручную (например, в CI без дочерних процессов).
    if os.environ.get("SERGEY_SKIP_NUMPY_PROBE") == "1":
        return True
    try:
        probe = subprocess.run(
            [sys.executable, "-c", "import numpy"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        probe = None
    if probe is not None and probe.returncode == 0:
        return True
    os.environ["SERGEY_NUMPY_DISABLED"] = "1"
    sys.meta_path.insert(0, _NumpyBlocker())
    return False
