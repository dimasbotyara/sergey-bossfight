# -*- coding: utf-8 -*-
"""Релизный CI: билды только Windows/Linux через PyInstaller, версия 0.1.6."""
from __future__ import annotations

from pathlib import Path

from game import __version__

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
BUILD_SCRIPT = ROOT / "tools" / "build_release.py"


def test_release_workflow_builds_only_windows_and_linux_with_pyinstaller():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "windows-latest" in text
    assert "ubuntu-latest" in text
    assert "macos" not in text.lower()
    assert "pyinstaller" in text.lower()
    assert "tools/build_release.py" in text
    assert "softprops/action-gh-release" in text or "gh release" in text
    # Релизы по тегам v* и вручную; тесты гоняются перед сборкой.
    assert 'tags: ["v*"]' in text
    assert "workflow_dispatch" in text
    assert "python -m pytest -q" in text
    # Ограниченный параллельный прогон: `auto` на некоторых hosted runners
    # видел все ядра хоста, создавал слишком много pygame-воркеров и зависал.
    assert "pytest-xdist" in text and "-n 2" in text
    assert "timeout-minutes" in text
    # Ручной релиз можно продолжить после уже успешного PR-check, если длинный
    # workflow_dispatch-прогон завис на стороне hosted runner.
    assert "full_tests" in text and "Быстрая проверка релизного контура" in text
    # Windows — прямой .exe, Linux — .tar.gz с сохранением +x.
    assert "sergey-bossfight-*.exe" in text
    assert "sergey-bossfight-*.tar.gz" in text
    assert ".zip" not in text
    # Диагностика падений Windows-билда: отдельный smoke-шаг и лог артефактом.
    assert "--smoke-only" in text
    assert "build-log" in text
    assert "if: always()" in text


def test_release_build_script_bundles_assets_for_windows_or_linux():
    text = BUILD_SCRIPT.read_text(encoding="utf-8")
    assert __version__ == "0.1.6"
    # Сборка одним файлом (onefile): игрок запускает один самодостаточный exe.
    assert '"--onefile"' in text
    # Windows-билд оконный (--windowed только на win32): игра без чёрной консоли.
    assert '"--windowed"' in text
    assert '"win32"' in text
    assert "os.pathsep" in text
    assert '"assets"' in text or "'assets'" in text
    assert '"--collect-all", "pygame"' in text
    # Windows cp1252 stdout ронял финальные кириллические print после сборки.
    assert "reconfigure" in text
    assert "PYTHONUTF8" in text
    assert "windows" in text and "linux" in text
    assert "tarfile" in text and "0o755" in text
    assert ".exe" in text and ".tar.gz" in text
    assert "macos" not in text.lower() and "darwin" not in text.lower()
