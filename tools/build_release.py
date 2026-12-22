#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Релизная сборка «Сергей Боссфайт» через PyInstaller (только Windows и Linux).

Скрипт собирает onedir-вариант в ``dist/SergeyBossfight`` и сразу упаковывает его
в zip рядом: ``dist/sergey-bossfight-<версия>-<платформа>-<архитектура>.zip``.
Весь каталог ``assets`` вкладывается в сборку, а пути в игре уже умеют читать
ресурсы из PyInstaller ``_MEIPASS`` (см. ``game.core.config.resource_path``).

Примеры:
    pip install pyinstaller
    python tools/build_release.py --smoke-seconds 3
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import __version__ as GAME_VERSION  # noqa: E402

APP_NAME = "SergeyBossfight"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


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
    """В GitHub Actions дублируем важные строки в ::error:: — они видны в annotations API."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    safe_title = title.replace("%", "%25").replace(":", " ").replace("\r", " ").replace("\n", " ")
    for line in lines[-25:]:
        msg = line.replace("%", "%25").replace("\r", "")
        print(f"::error title={safe_title}::{msg}", flush=True)


def _run(cmd: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> None:
    print("+ " + " ".join(cmd), flush=True)
    completed = subprocess.run(
        cmd, cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace",
    )
    lines = (completed.stdout or "").splitlines()
    if lines:
        print("\n".join(lines[-120:]), flush=True)
    if completed.returncode != 0:
        keys = ("ERROR", "Error", "error", "Traceback", "Exception", "failed", "Failed",
                "FileNotFound", "OSError", "ValueError", "TypeError", "PermissionError")
        relevant = [line for line in lines if any(k in line for k in keys)] or lines[-40:]
        if relevant:
            print("\n".join(relevant[-60:]), flush=True)
        _emit_github_errors(relevant or [f"exit code {completed.returncode}"], "PyInstaller failed")
        raise SystemExit(f"Команда завершилась с кодом {completed.returncode}: {' '.join(cmd)}")


def _make_windows_icon(png_path: Path, ico_path: Path) -> Path | None:
    """Сделать .ico с PNG-в payload (современный Windows/PyInstaller это понимает)."""
    try:
        data = png_path.read_bytes()
    except OSError:
        return None
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    width_byte = height_byte = 0
    if len(data) >= 24 and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        width_byte = 0 if width >= 256 else int(width)
        height_byte = 0 if height >= 256 else int(height)
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", width_byte, height_byte, 0, 0, 1, 32, len(data), len(header) + 16)
    ico_path.write_bytes(header + entry + data)
    return ico_path


def build(version: str, smoke_seconds: float) -> Path:
    platform_label()  # не-поддерживаемая платформа падает сразу, до долгой сборки
    if not VERSION_RE.match(version):
        raise SystemExit(f"Некорректная версия релиза: {version!r} (ожидается формат 0.1.0).")
    if version != GAME_VERSION:
        raise SystemExit(
            f"Версия релиза ({version}) не совпадает с версией игры ({GAME_VERSION}). "
            "Сначала обнови game.__version__, потом собирай релиз."
        )
    if importlib.util.find_spec("PyInstaller") is None:
        raise SystemExit("PyInstaller не установлен. Поставь его: pip install pyinstaller")

    dist_dir = ROOT / "dist"
    work_dir = ROOT / "build"
    app_dir = dist_dir / APP_NAME
    artifact = dist_dir / f"sergey-bossfight-{version}-{platform_label()}-{arch_label()}.zip"

    if app_dir.exists():
        shutil.rmtree(app_dir)
    if artifact.exists():
        artifact.unlink()

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--name", APP_NAME,
        "--distpath", str(dist_dir),
        "--workpath", str(work_dir),
        "--specpath", str(work_dir),
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
        "--collect-all", "pygame",
        "--collect-submodules", "game",
    ]
    if sys.platform.startswith("win"):
        cmd.append("--windowed")
        icon_png = ROOT / "assets" / "icon" / "game_icon.png"
        if icon_png.exists():
            work_dir.mkdir(parents=True, exist_ok=True)
            ico = _make_windows_icon(icon_png, work_dir / "game_icon.ico")
            if ico is not None:
                cmd += ["--icon", str(ico)]
    cmd.append(str(ROOT / "main.py"))

    _run(cmd, cwd=ROOT)

    exe_name = f"{APP_NAME}.exe" if sys.platform.startswith("win") else APP_NAME
    exe = app_dir / exe_name
    if not exe.exists():
        raise SystemExit(f"PyInstaller не создал исполняемый файл: {exe}")

    if smoke_seconds > 0:
        env = dict(os.environ)
        env.setdefault("SDL_VIDEODRIVER", "dummy")
        env.setdefault("SDL_AUDIODRIVER", "dummy")
        env.setdefault(
            "SERGEY_BOSSFIGHT_DATA_DIR",
            tempfile.mkdtemp(prefix="sergey-bossfight-smoke-"),
        )
        print(f"+ {exe} --smoke-seconds {smoke_seconds:g}", flush=True)
        completed = subprocess.run(
            [str(exe), "--smoke-seconds", str(smoke_seconds)],
            cwd=str(app_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            timeout=180,
        )
        smoke_lines = (completed.stdout or "").splitlines()
        if smoke_lines:
            print("\n".join(smoke_lines[-120:]), flush=True)
        if completed.returncode != 0:
            _emit_github_errors(smoke_lines or [f"smoke exit code {completed.returncode}"], "Smoke test failed")
            raise SystemExit(f"Smoke-прогон собранной игры завершился с кодом {completed.returncode}.")

    with zipfile.ZipFile(artifact, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(p for p in app_dir.rglob("*") if p.is_file()):
            if path.suffix == ".pyc" or "__pycache__" in path.parts:
                continue
            zf.write(path, path.relative_to(dist_dir).as_posix())

    print(f"Готово: {app_dir} ({exe.stat().st_size / 1024 / 1024:.1f} МБ исполняемый файл)")
    print(f"Архив релиза: {artifact} ({artifact.stat().st_size / 1024 / 1024:.1f} МБ)")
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
    args = parser.parse_args()
    build(args.version, args.smoke_seconds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
