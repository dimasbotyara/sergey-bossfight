#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Релизная сборка «Сергей Боссфайт» через PyInstaller (только Windows и Linux).

Скрипт собирает onedir-вариант в ``dist/SergeyBossfight`` и сразу упаковывает его
Собирает игру в один самодостаточный исполняемый файл (`--onefile`,
ассеты и pygame-ce внутри; он ставится модулем `pygame`, поэтому
`--collect-all pygame` ниже собирать надо именно так):
- Windows: ``dist/sergey-bossfight-<версия>-windows-x64.exe`` (сразу готов к запуску);
- Linux:   ``dist/sergey-bossfight-<версия>-linux-x64.tar.gz`` (сохраняет флаг +x).
Весь каталог ``assets`` вкладывается в сборку, а пути в игре уже умеют читать
ресурсы из PyInstaller ``_MEIPASS`` (см. ``game.core.config.resource_path``).

Весь вывод сборки дополнительно пишется в ``dist/build-log.txt`` — в CI этот
файл загружается артефактом даже при падении, чтобы было видно точную причину.

Примеры:
    pip install pyinstaller
    python tools/build_release.py --smoke-seconds 3
    python tools/build_release.py --smoke-only --smoke-seconds 3
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import __version__ as GAME_VERSION  # noqa: E402

# Windows: stdout/stderr в пайпе часто имеют кодировку cp1252 — кириллический
# print роняет скрипт с UnicodeEncodeError УЖЕ ПОСЛЕ успешной сборки и zip.
# Принудительно переводим потоки в UTF-8 (на Linux это поведение не меняет).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="backslashreplace")  # type: ignore[attr-defined]
    except Exception:
        pass

APP_NAME = "SergeyBossfight"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")

_LOG_FH = None  # type: ignore[assignment]


def _open_log() -> None:
    """Открывает (один раз) ``dist/build-log.txt`` для диагностики сборки."""
    global _LOG_FH
    if _LOG_FH is not None:
        return
    try:
        path = ROOT / "dist" / "build-log.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        _LOG_FH = open(path, "a", encoding="utf-8")
    except OSError:
        _LOG_FH = None


def _log_line(text: str) -> None:
    """Одну строку (или блок текста) — в лог-файл сборки; никогда не падает."""
    if _LOG_FH is None:
        _open_log()
    if _LOG_FH is None:
        return
    try:
        _LOG_FH.write(text.rstrip("\n") + "\n")
        _LOG_FH.flush()
    except OSError:
        pass


def platform_label() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform.startswith("linux"):
        return "linux"
    raise SystemExit(f"Релизная сборка поддерживается только для Windows и Linux, а не {sys.platform!r}.")


def arch_label() -> str:
    machine = platform.machine().lower()
    if machine in {"amd64", "x86_64"}:
        return "x64"
    if machine in {"arm64", "aarch64"}:
        return "arm64"
    return machine or "unknown"


def _emit_github_errors(lines: list[str], title: str) -> None:
    """В GitHub Actions дублируем важные строки в ::error:: — они видны в annotations API.

    GitHub показывает лишь первые несколько аннотаций шага, поэтому держим
    выдачу короткой: вызывающий код кладёт сводку первой строкой."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    for line in lines[-10:]:
        msg = line.replace("%", "%25").replace("\r", "").replace("\n", " ")
        print(f"::error::{msg}", flush=True)


def _run(cmd: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> None:
    print("+ " + " ".join(cmd), flush=True)
    _log_line("+ " + " ".join(cmd))
    completed = subprocess.run(
        cmd, cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace",
    )
    lines = (completed.stdout or "").splitlines()
    _log_line("\n".join(lines))
    _log_line(f"exit code: {completed.returncode}")
    if lines:
        print("\n".join(lines[-120:]), flush=True)
    if completed.returncode != 0:
        keys = ("ERROR", "Error", "error", "Traceback", "Exception", "failed", "Failed",
                "FileNotFound", "OSError", "ValueError", "TypeError", "PermissionError")
        relevant = [line for line in lines if any(k in line for k in keys)] or lines[-40:]
        if relevant:
            print("\n".join(relevant[-60:]), flush=True)
            _log_line("--- relevant lines ---\n" + "\n".join(relevant[-60:]))
        _emit_github_errors(relevant or [f"exit code {completed.returncode}"], "PyInstaller failed")
        raise SystemExit(f"Команда завершилась с кодом {completed.returncode}: {' '.join(cmd)}")


def _find_exe() -> Path:
    suffix = ".exe" if sys.platform.startswith("win") else ""
    return ROOT / "dist" / f"{APP_NAME}{suffix}"


def _run_smoke(exe: Path, smoke_seconds: float) -> None:
    """Гоняет собранный exe в headless-smoke; падает SystemExit при ненулевом коде."""
    if not exe.exists():
        raise SystemExit(f"Smoke: исполняемый файл не найден: {exe}")
    env = dict(os.environ)
    env.setdefault("SDL_VIDEODRIVER", "dummy")
    env.setdefault("SDL_AUDIODRIVER", "dummy")
    # Замороженной игре на Windows тоже нужен UTF-8 stdout (иначе кириллица в логе — UnicodeEncodeError).
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault(
        "SERGEY_BOSSFIGHT_DATA_DIR",
        tempfile.mkdtemp(prefix="sergey-bossfight-smoke-"),
    )
    print(f"+ {exe} --smoke-seconds {smoke_seconds:g}", flush=True)
    _log_line(f"SMOKE_START {exe} --smoke-seconds {smoke_seconds:g}")
    completed = subprocess.run(
        [str(exe), "--smoke-seconds", str(smoke_seconds)],
        cwd=str(exe.parent),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        timeout=180,
    )
    _log_line(f"SMOKE_EXIT_CODE {completed.returncode}")
    smoke_lines = (completed.stdout or "").splitlines()
    if smoke_lines:
        _log_line("\n".join(smoke_lines))
        print("\n".join(smoke_lines[-120:]), flush=True)
    if completed.returncode != 0:
        _emit_github_errors(smoke_lines or [f"smoke exit code {completed.returncode}"], "Smoke test failed")
        raise SystemExit(f"Smoke-прогон собранной игры завершился с кодом {completed.returncode}.")
    _log_line("SMOKE_OK")


def build(version: str, smoke_seconds: float) -> Path:
    platform_label()  # не-поддерживаемая платформа падает сразу, до долгой сборки
    _open_log()
    _log_line(f"=== build start: version={version} platform={sys.platform} ===")
    if not VERSION_RE.match(version):
        raise SystemExit(f"Некорректная версия релиза: {version!r} (ожидается формат 0.1.0).")
    if version != GAME_VERSION:
        raise SystemExit(
            f"Версия релиза ({version}) не совпадает с версией игры ({GAME_VERSION}). "
            "Сначала обнови game.__version__, потом собирай релиз."
        )
    if importlib.util.find_spec("PyInstaller") is None:
        raise SystemExit("PyInstaller не установлен. Поставь его: pip install pyinstaller")

    plat = platform_label()
    arch = arch_label()
    dist_dir = ROOT / "dist"
    work_dir = ROOT / "build"
    target_exe = _find_exe()
    if plat == "windows":
        artifact = dist_dir / f"sergey-bossfight-{version}-{plat}-{arch}.exe"
    else:
        artifact = dist_dir / f"sergey-bossfight-{version}-{plat}-{arch}.tar.gz"

    if target_exe.exists():
        target_exe.unlink()
    if artifact.exists():
        artifact.unlink()

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--noupx",
        "--name", APP_NAME,
        "--distpath", str(dist_dir),
        "--workpath", str(work_dir),
        "--specpath", str(work_dir),
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
        "--collect-all", "pygame",
        "--collect-submodules", "game",
    ]
    # Windows: оконная подсистема (--windowed) — игра открывается без чёрной консоли.
    # На Linux флага просто нет: консольного окна там и так не бывает.
    if sys.platform == "win32":
        cmd.append("--windowed")
    cmd.append(str(ROOT / "main.py"))

    _run(cmd, cwd=ROOT)
    _log_line("PYINSTALLER_OK")

    exe = _find_exe()
    if not exe.exists():
        raise SystemExit(f"PyInstaller не создал исполняемый файл: {exe}")

    if smoke_seconds > 0:
        _run_smoke(exe, smoke_seconds)

    # onefile: исполняемый файл самодостаточен (ассеты внутри него).
    # Windows — кладём голый .exe (скачал и сразу запустил без распаковки);
    # Linux — упаковываем в .tar.gz с правами 0755, чтобы не терялся бит +x.
    if plat == "windows":
        shutil.copy2(exe, artifact)
        _log_line("EXE_OK")
        print(f"Готово: {exe} ({exe.stat().st_size / 1024 / 1024:.1f} МБ, onefile)")
        print(f"Релизный exe: {artifact} ({artifact.stat().st_size / 1024 / 1024:.1f} МБ)")
    else:
        with tarfile.open(artifact, "w:gz") as tf:
            info = tf.gettarinfo(str(exe), arcname=exe.name)
            info.mode = 0o755
            with open(exe, "rb") as fh:
                tf.addfile(info, fh)
        _log_line("TARGZ_OK")
        print(f"Готово: {exe} ({exe.stat().st_size / 1024 / 1024:.1f} МБ, onefile)")
        print(f"Архив релиза: {artifact} ({artifact.stat().st_size / 1024 / 1024:.1f} МБ)")
    _log_line("BUILD_OK")
    return artifact


def main() -> int:
    parser = argparse.ArgumentParser(description="Собрать релизный PyInstaller-билд для Windows или Linux.")
    parser.add_argument("--version", default=GAME_VERSION, help=f"Версия релиза (по умолчанию версия игры: {GAME_VERSION}).")
    parser.add_argument(
        "--smoke-seconds",
        type=float,
        default=0.0,
        help="Если > 0, после сборки прогнать собранный exe headless-smoke столько секунд.",
    )
    parser.add_argument(
        "--smoke-only",
        action="store_true",
        help="Не собирать, а только прогнать smoke по уже собранному exe в dist/.",
    )
    args = parser.parse_args()
    try:
        if args.smoke_only:
            _open_log()
            seconds = args.smoke_seconds if args.smoke_seconds > 0 else 3.0
            _run_smoke(_find_exe(), seconds)
        else:
            build(args.version, args.smoke_seconds)
    except SystemExit as exc:
        # Дублируем причину в ::error:: и в лог: иначе в Actions виден только exit code 1.
        msg = str(exc.code) if isinstance(exc.code, str) else ""
        _log_line(f"BUILD_FAILED SystemExit code={exc.code!r} {msg}".strip())
        if msg:
            _emit_github_errors([f"BUILD_FAILED: {msg}"], "failed")
        elif isinstance(exc.code, int) and exc.code != 0:
            _emit_github_errors([f"BUILD_FAILED: exit code {exc.code}"], "failed")
        raise
    except Exception as exc:
        tb_text = traceback.format_exc()
        _log_line("BUILD_FAILED unhandled exception:\n" + tb_text)
        summary = f"BUILD_EXCEPTION: {type(exc).__name__}: {exc}"
        _emit_github_errors([summary, *tb_text.splitlines()[-5:]], "failed")
        print(tb_text, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
