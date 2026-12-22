# -*- coding: utf-8 -*-
"""Цветной вывод в терминал без сторонних зависимостей (чистый ANSI + стандартная библиотека).

Возможности:
  * автоматическое включение ANSI-цветов для живого терминала (TTY) и отключение для пайпов/тестов;
  * поддержка `NO_COLOR` (отключить цвета) и `FORCE_COLOR` / `CLICOLOR_FORCE` (принудительно включить);
  * на Windows 10/11 автоматически включается режим консоли `ENABLE_VIRTUAL_TERMINAL_PROCESSING`
    и UTF-8 в stdout/stderr, поэтому русский текст и цвета работают в Windows Terminal, PowerShell и cmd;
  * защита от `UnicodeEncodeError`, `BrokenPipeError` и закрытых потоков: логгер никогда не роняет игру;
  * необязательное дублирование лога в текстовый файл (всегда без управляющих ANSI-кодов и в UTF-8);
  * уровни (`debug`, `info`, `ok`, `warning`, `error`) и доменные теги (`CPU`, `GPU`, `MENU`, `BATTLE`, ...).

Пример:
    from game.core.logger import get_logger
    log = get_logger()
    log.ok("Окно создано", tag="BOOT")
    log.kv("Процессор", "Intel Core i7")
"""
from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path
from typing import TextIO

_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def strip_ansi(text: str) -> str:
    """Убирает все ANSI escape-последовательности из строки."""
    return _ANSI_RE.sub("", str(text))


class Colors:
    """Основные ANSI SGR-последовательности (16-цветная палитра — максимальная совместимость)."""

    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    DIM = "\x1b[2m"
    RED = "\x1b[31m"
    GREEN = "\x1b[32m"
    YELLOW = "\x1b[33m"
    BLUE = "\x1b[34m"
    MAGENTA = "\x1b[35m"
    CYAN = "\x1b[36m"
    WHITE = "\x1b[37m"
    BRIGHT_RED = "\x1b[91m"
    BRIGHT_GREEN = "\x1b[92m"
    BRIGHT_YELLOW = "\x1b[93m"
    BRIGHT_BLUE = "\x1b[94m"
    BRIGHT_MAGENTA = "\x1b[95m"
    BRIGHT_CYAN = "\x1b[96m"
    BRIGHT_WHITE = "\x1b[97m"
    GRAY = "\x1b[90m"


# level -> (дефолтный тег, цвет тега, цвет текста)
LEVEL_STYLE: dict[str, tuple[str, str, str]] = {
    "debug": ("DEBUG", Colors.GRAY, Colors.GRAY),
    "info": ("INFO", Colors.BRIGHT_BLUE, ""),
    "ok": ("OK", Colors.BRIGHT_GREEN, ""),
    "warning": ("WARN", Colors.BRIGHT_YELLOW, Colors.BRIGHT_YELLOW),
    "error": ("ERROR", Colors.BRIGHT_RED, Colors.BRIGHT_RED),
}

LEVEL_PRIORITY: dict[str, int] = {
    "debug": 10,
    "info": 20,
    "ok": 20,
    "warning": 30,
    "error": 40,
}


def enable_windows_ansi(stream: TextIO | None = None) -> bool:
    """Включает интерпретацию ANSI-кодов в консоли Windows (Virtual Terminal Processing).

    На Linux/macOS сразу возвращает False и ничего не делает. Никогда не бросает исключений.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle_id = -12 if stream is sys.stderr else -11
        handle = kernel32.GetStdHandle(handle_id)
        if not handle or handle == -1:
            return False
        mode = ctypes.c_ulong(0)
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        enable_vt = 0x0004  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
        ok = bool(kernel32.SetConsoleMode(handle, mode.value | enable_vt))
        try:
            kernel32.SetConsoleOutputCP(65001)
        except Exception:
            pass
        return ok
    except Exception:
        return False


def _truthy_env(name: str) -> bool:
    val = os.environ.get(name)
    return val is not None and val.strip() not in ("", "0", "false", "False", "no")


class ColorLogger:
    """Лёгкий цветной логгер в поток вывода (`stdout`/`stderr`) и опционально в файл."""

    def __init__(
        self,
        stream: TextIO | None = None,
        *,
        color: bool | None = None,
        min_level: str = "debug",
        timestamps: bool = True,
        log_file: str | os.PathLike | None = None,
        tag_width: int = 7,
    ) -> None:
        self.stream: TextIO = stream if stream is not None else sys.stdout
        self._color_pref: bool | None = color
        self._color_cache: tuple | None = None
        self._color_cache_val = False
        self.min_level = min_level if min_level in LEVEL_PRIORITY else "debug"
        self.timestamps = timestamps
        self.tag_width = max(4, int(tag_width))
        self._file_path: Path | None = None
        self._broken = False
        self._prepare_stream()
        if log_file is not None:
            self.set_log_file(log_file)

    def _prepare_stream(self) -> None:
        """Для живой Windows-консоли включаем ANSI (VT100) и UTF-8."""
        try:
            is_tty = bool(self.stream.isatty())
        except Exception:
            is_tty = False
        if sys.platform == "win32" and (is_tty or self._color_pref is not False):
            enable_windows_ansi(self.stream)
        try:
            enc = (getattr(self.stream, "encoding", None) or "").lower().replace("-", "")
            if enc and enc not in ("utf8",) and hasattr(self.stream, "reconfigure"):
                if is_tty or sys.platform == "win32":
                    self.stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Настройка цветов и уровня логирования
    # ------------------------------------------------------------------
    def set_color(self, enabled: bool | None) -> None:
        """Явно включает (`True`), выключает (`False`) или ставит на автомат (`None`) цвета."""
        self._color_pref = enabled
        self._color_cache = None

    def set_stream(self, stream: TextIO, *, is_console: bool = False) -> None:
        """Меняет поток вывода (удобно для тестов через `io.StringIO`)."""
        self.stream = stream
        self._color_cache = None
        self._broken = False
        if is_console:
            self._prepare_stream()

    def set_log_file(self, path: str | os.PathLike | None) -> bool:
        """Задаёт файл для дублирования чистого текста логов (UTF-8). `None` отключает файл."""
        self._file_path = Path(path) if path is not None else None
        if self._file_path is not None:
            try:
                self._file_path.parent.mkdir(parents=True, exist_ok=True)
                with open(self._file_path, "a", encoding="utf-8"):
                    pass
                return True
            except OSError:
                self._file_path = None
                return False
        return True

    def colors_enabled(self) -> bool:
        """Определяет, нужно ли сейчас вставлять ANSI-последовательности.

        Приоритет:
          1. явный выбор через конструктор/`set_color(True/False)` (`--force-color` / `--no-color`);
          2. переменная окружения `NO_COLOR` (стандарт no-color.org);
          3. переменная окружения `FORCE_COLOR` или `CLICOLOR_FORCE` (не равные `0`);
          4. автомат: поток является терминалом (`isatty()`) и `TERM != "dumb"` (или `TERM` не задан).
        """
        if self._color_pref is True:
            return True
        if self._color_pref is False:
            return False
        try:
            no_color = os.environ.get("NO_COLOR", "") != ""
            force = _truthy_env("FORCE_COLOR") or _truthy_env("CLICOLOR_FORCE")
            key = (id(self.stream), no_color, force)
            if key == self._color_cache:
                return self._color_cache_val
            if no_color:
                val = False
            elif force:
                val = True
            else:
                try:
                    isatty = bool(self.stream.isatty())
                except Exception:
                    isatty = False
                term = os.environ.get("TERM", "")
                val = bool(isatty and term.lower() != "dumb") or (bool(isatty) and not term)
            self._color_cache = key
            self._color_cache_val = val
            return val
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Внутренний вывод
    # ------------------------------------------------------------------
    @staticmethod
    def _paint(text: str, ansi: str, colored: bool) -> str:
        if not colored or not ansi:
            return text
        return f"{ansi}{text}{Colors.RESET}"

    def _write_raw(self, out_text: str, plain_text: str) -> None:
        line = out_text if self.colors_enabled() else plain_text
        if not self._broken:
            try:
                self.stream.write(line + "\n")
                self.stream.flush()
            except UnicodeEncodeError:
                try:
                    enc = getattr(self.stream, "encoding", None) or "ascii"
                    safe = (plain_text).encode(enc, errors="replace").decode(enc, errors="replace")
                    self.stream.write(safe + "\n")
                    self.stream.flush()
                except Exception:
                    self._broken = True
            except Exception:
                # BrokenPipeError (`... | head`), закрытый поток pytest и т.п. — игра продолжает работать.
                self._broken = True
        if self._file_path is not None:
            try:
                clean = strip_ansi(plain_text)
                stamp = time.strftime("%Y-%m-%d ") if self.timestamps else ""
                with open(self._file_path, "a", encoding="utf-8") as fh:
                    fh.write(f"{stamp}{clean}\n")
            except OSError:
                # Если диск заполнился или файл стал недоступен — не падаем и больше не пытаемся писать в него.
                self._file_path = None

    # ------------------------------------------------------------------
    # Публичные методы логирования
    # ------------------------------------------------------------------
    def emit(
        self,
        message: str = "",
        *,
        level: str = "info",
        tag: str | None = None,
        tag_color: str = "",
        text_color: str = "",
        indent: str = "",
    ) -> None:
        """Выводит сообщение (многострочный текст разбивается на аккуратные строки с отступом)."""
        lvl = level if level in LEVEL_STYLE else "info"
        if LEVEL_PRIORITY.get(lvl, 20) < LEVEL_PRIORITY.get(self.min_level, 10):
            return
        def_tag, def_tag_col, def_txt_col = LEVEL_STYLE[lvl]
        tag_str = str(tag if tag is not None else def_tag)[: self.tag_width]
        t_col = tag_color or def_tag_col
        m_col = def_txt_col if text_color == "" else text_color
        colored = self.colors_enabled()

        ts_str = time.strftime("%H:%M:%S") + f".{int(time.time() * 1000) % 1000:03d}"
        ts_plain = f"[{ts_str}] " if self.timestamps else ""
        tag_plain = f"[{tag_str:<{self.tag_width}}]"
        head_plain = f"{ts_plain}{tag_plain} "

        ts_out = (self._paint(f"[{ts_str}]", Colors.GRAY, True) + " ") if colored else ts_plain
        tag_out = self._paint(tag_plain, t_col, colored) if colored else tag_plain
        head_out = f"{ts_out}{tag_out} "
        cont_pad = " " * len(head_plain)

        lines = str(message).splitlines() or [""]
        for i, ln in enumerate(lines):
            body = f"{indent}{ln}" if indent else ln
            body_out = self._paint(body, m_col, colored) if (m_col and colored) else body
            if i == 0:
                self._write_raw(f"{head_out}{body_out}", f"{head_plain}{body}")
            else:
                self._write_raw(f"{cont_pad}{body_out}", f"{cont_pad}{body}")

    def debug(self, msg: str, tag: str = "DEBUG") -> None:
        self.emit(msg, level="debug", tag=tag)

    def info(self, msg: str, tag: str = "INFO", color: str = Colors.BRIGHT_WHITE, tag_color: str = "") -> None:
        self.emit(msg, level="info", tag=tag, text_color=color, tag_color=tag_color)

    def ok(self, msg: str, tag: str = "OK") -> None:
        self.emit(msg, level="ok", tag=tag, tag_color=Colors.BRIGHT_GREEN)

    def warning(self, msg: str, tag: str = "WARN") -> None:
        self.emit(msg, level="warning", tag=tag)

    warn = warning

    def error(self, msg: str, tag: str = "ERROR") -> None:
        self.emit(msg, level="error", tag=tag)

    def rule(self, title: str = "", color: str = Colors.BRIGHT_CYAN, width: int = 80) -> None:
        """Рисует цветной разделитель секции (`════ Заголовок ════` или `===` для старых кодировок)."""
        enc = (getattr(self.stream, "encoding", None) or "utf-8").lower()
        bar = "="
        if "utf" in enc:
            bar = "═"
        try:
            bar.encode(enc)
        except (UnicodeEncodeError, LookupError):
            bar = "="
        title_part = f"{bar * 4} {title} " if title else ""
        remaining = max(4, width - len(title_part))
        line = f"{title_part}{bar * remaining}"
        self._write_raw(self._paint(line, color, True), line)

    def kv(
        self,
        key: str,
        value,
        *,
        width: int = 26,
        value_color: str = Colors.BRIGHT_WHITE,
        key_color: str = Colors.CYAN,
        tag: str = "SYS",
    ) -> None:
        """Печатает строку вида `[SYS    ] Процессор                : значение` с ровным выравниванием."""
        k = str(key)
        pad = max(2, width - len(k) + 2)  # ширина «ключа + двоеточия + отступа» после выравнивания
        v_plain = str(value)
        colored = self.colors_enabled()

        ts_str = time.strftime("%H:%M:%S") + f".{int(time.time() * 1000) % 1000:03d}"
        ts_plain = f"[{ts_str}] " if self.timestamps else ""
        tag_txt = f"[{tag[:self.tag_width]}]" if tag else ""
        head_plain = f"{ts_plain}{tag_txt + ' ' if tag else ''}"

        ts_out = (self._paint(f"[{ts_str}]", Colors.GRAY, True) + " ") if (self.timestamps and colored) else ts_plain
        tag_out = (self._paint(tag_txt, Colors.BRIGHT_CYAN, True) + " ") if (tag and colored) else (tag_txt + " " if tag else "")
        head_out = f"{ts_out}{tag_out}" if colored else head_plain

        k_out = self._paint(f"{k}:", key_color, colored) + " " * (pad - 1)
        v_out = self._paint(v_plain, value_color, colored)
        self._write_raw(f"{head_out}{k_out}{v_out}", f"{head_plain}{k}:{' ' * (pad - 1)}{v_plain}")


# Глобальный экземпляр логгера для всей игры.
_GLOBAL_LOGGER: ColorLogger | None = None


def get_logger() -> ColorLogger:
    """Возвращает глобальный логгер игры (лениво создаёт его при первом обращении)."""
    global _GLOBAL_LOGGER
    if _GLOBAL_LOGGER is None:
        _GLOBAL_LOGGER = ColorLogger()
    return _GLOBAL_LOGGER


def set_global_logger(logger: ColorLogger) -> ColorLogger:
    """Подменяет глобальный логгер (например, в тестах) и возвращает его."""
    global _GLOBAL_LOGGER
    _GLOBAL_LOGGER = logger
    return logger


def configure_logger(
    *,
    color: bool | None = None,
    log_file: str | os.PathLike | None = None,
    min_level: str | None = None,
    stream: TextIO | None = None,
) -> ColorLogger:
    """Настраивает и возвращает глобальный логгер."""
    lg = get_logger()
    if stream is not None:
        lg.set_stream(stream)
    lg.set_color(color)
    if min_level is not None:
        lg.min_level = min_level
    lg.set_log_file(log_file)
    return lg
