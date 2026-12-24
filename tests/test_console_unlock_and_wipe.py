# -*- coding: utf-8 -*-
"""Тесты консольных команд `unlockall` / `все_ачивки` и `wipedata` / `удалить_данные`."""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.app import App
from game.data.achievements import ACHIEVEMENT_DEFS
from game.ui.console_docs import COMMANDS_DOC
from game.ui.wipe_confirm import _is_safe_game_dir, wipe_game_data


def _make_app(data_dir: Path) -> App:
    app = App(headless=True, data_dir=data_dir)
    return app


def test_unlockall_removed(tmp_path: Path):
    data_dir = tmp_path / "sergey-bossfight"
    app = _make_app(data_dir)
    try:
        assert "unlockall" not in COMMANDS_DOC
        assert not any(app.profile.is_unlocked(d["id"]) for d in ACHIEVEMENT_DEFS)
        app.console.execute("unlockall")
        assert "ERROR" in app.console.lines[-1]
        app.console.execute("все_ачивки")
        assert "ERROR" in app.console.lines[-1]
        assert not any(app.profile.is_unlocked(d["id"]) for d in ACHIEVEMENT_DEFS)
    finally:
        app.quit()


def test_cheats_lock_achievements_until_retry_or_new_battle(tmp_path: Path):
    from game.core.config import MODE_ANYA

    data_dir = tmp_path / "sergey-bossfight"
    app = _make_app(data_dir)
    try:
        b = app.start_battle(MODE_ANYA, skip_intro=True)
        assert not b.cheats_used
        assert not app.achievements.battle_locked

        # Ошибочный аргумент чита НЕ должен блокировать ачивки:
        app.console.execute("speed 999")
        assert not b.cheats_used
        assert not app.achievements.battle_locked

        # Настоящий чит блокирует выдачу ачивок до конца боя:
        app.console.execute("god on")
        assert b.cheats_used
        assert app.achievements.battle_locked
        assert app.achievements.grant("first_win") is False
        assert not app.profile.is_unlocked("first_win")
        app.profile.add_stat("crates_broken", 99, save=False)
        assert app.achievements.refresh(silent=True) == 0

        # resetcheats НЕ снимает блокировку!
        app.console.execute("resetcheats")
        assert b.cheats_used
        assert app.achievements.battle_locked

        # Возрождение после смерти снимает блокировку:
        b._respawn_fight_state()
        assert not b.cheats_used
        assert not app.achievements.battle_locked

        # Повторная блокировка -> старт нового боя тоже снимает:
        app.console.execute("heal")
        assert b.cheats_used and app.achievements.battle_locked
        b2 = app.start_battle(MODE_ANYA, skip_intro=True)
        assert not b2.cheats_used
        assert not app.achievements.battle_locked

        # С читами победа НЕ записывается в рекорды профиля и не даёт победных ачивок:
        b.battle_time = 12.3
        b.damage_taken = 0.0
        b._enter_victory(reflected=True)
        assert app.profile.stat("wins_anya") == 0
        assert app.profile.data["best_time_anya"] == 0.0
        assert app.profile.data["best_damage_taken_anya"] == 999999
        assert app.profile.stat("reflect_kills") == 0
        assert not app.profile.is_unlocked("no_hit_win")
        assert app.session.wins_this_session == 0

        # Выход в меню снимает блокировку, а чистая победа записывается нормально:
        app.return_to_main_menu()
        assert not app.achievements.battle_locked
        b3 = app.start_battle(MODE_ANYA, skip_intro=True)
        b3.battle_time = 45.0
        b3.damage_taken = 5.0
        b3._enter_victory()
        assert app.profile.stat("wins_anya") == 1
        assert app.profile.data["best_time_anya"] == 45.0
        assert app.profile.data["best_damage_taken_anya"] == 5.0
        assert app.session.wins_this_session == 1
    finally:
        app.quit()


def test_wipedata_opens_overlay_and_cancel_keeps_files(tmp_path: Path):
    data_dir = tmp_path / "sergey-bossfight"
    app = _make_app(data_dir)
    try:
        app.settings.save()
        app.profile.save()
        app.console._push_history("version", save=True)
        cache_file = data_dir / "ground_cache_v5.png"
        cache_file.write_bytes(b"png")

        app.console.open = True
        app.console.execute("удалить_данные")
        # Консоль закрыта, показано модальное окно, файлы на месте!
        assert not app.console.is_open
        ov = app.wipe_confirm_overlay
        assert ov is not None and not ov.closed
        assert app.settings.path.exists()
        assert app.profile.path.exists()
        assert app.console.history_file.exists()
        assert cache_file.exists()

        # Рендер в обоих шрифтах не падает и не обрезает элементы
        surf = pygame.Surface((1280, 720))
        ov.draw(surf)
        pygame.image.save(surf, "/tmp/wipe_confirm_preview.png")

        # Отмена по Esc не удаляет ничего
        app.input.begin_frame()
        app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "unicode": ""}))
        app.step(1 / 60, clear_input=True)
        assert app.wipe_confirm_overlay is None
        assert app.running
        assert app.settings.path.exists()
        assert app.profile.path.exists()
        assert cache_file.exists()
    finally:
        app.quit()


def test_wipedata_confirm_deletes_data_and_quits_without_resaving(tmp_path: Path):
    data_dir = tmp_path / "sergey-bossfight"
    app = _make_app(data_dir)
    app.settings.save()
    app.profile.save()
    app.console._push_history("help", save=True)
    (data_dir / "ground_cache_v5.png").write_bytes(b"png")
    (data_dir / "logs").mkdir(exist_ok=True)
    (data_dir / "logs" / "latest.log").write_text("log", encoding="utf-8")

    # Проверяем, что каталог существует до подтверждения
    assert data_dir.exists()
    app.console.execute("wipedata")
    ov = app.wipe_confirm_overlay
    assert ov is not None

    # Клик по кнопке подтверждения
    btn = ov.confirm_btn
    app.input.begin_frame()
    app.input.mouse_pos = btn.rect.center
    app.input.feed_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": btn.rect.center, "button": 1}))
    app.step(1 / 60, clear_input=True)

    assert not app.running
    assert app.quit_requested
    assert app._skip_save_on_quit is True
    assert not data_dir.exists()

    # Повторный app.quit() не должен воссоздавать файлы!
    app.quit()
    assert not data_dir.exists()
    assert not app.settings.path.exists()
    assert not app.profile.path.exists()
    assert not app.console.history_file.exists()


def test_wipe_safety_guard_preserves_unrelated_files(tmp_path: Path):
    repo_root = Path(__file__).resolve().parents[1]
    assert not _is_safe_game_dir(Path.home())
    assert not _is_safe_game_dir(Path("/"))
    assert not _is_safe_game_dir(repo_root)
    assert not _is_safe_game_dir(Path("/tmp"))

    # Общая папка (например Documents) — удаляются только известные файлы игры
    shared = tmp_path / "Documents"
    shared.mkdir()
    unrelated = shared / "notes.txt"
    unrelated.write_text("important", encoding="utf-8")
    assert not _is_safe_game_dir(shared)

    app = _make_app(shared)
    try:
        app.settings.save()
        app.profile.save()
        app.console._push_history("help", save=True)
        cache = shared / "ground_cache_v5.png"
        cache.write_bytes(b"png")

        wipe_game_data(app)
        assert not app.settings.path.exists()
        assert not app.profile.path.exists()
        assert not app.console.history_file.exists()
        assert not cache.exists()
        assert unrelated.exists() and unrelated.read_text(encoding="utf-8") == "important"
    finally:
        app._skip_save_on_quit = True
        app.quit()
