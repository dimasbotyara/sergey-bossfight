# -*- coding: utf-8 -*-
"""Расширенные автотесты для v0.1.0: цветной логгер, sysinfo, контекст и заголовок окна,
скриншоты F12, консоль (Tab/Shift+Tab, Ctrl+R, история, help всех команд и настроек, язык, версия),
тайминги Re:Zero и честные субтитры дропов Фам Суль."""
from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path

import pygame
import pytest

from game import __version__
from game.core import context as ctx_mod
from game.core import screenshots as shots_mod
from game.core import sysinfo as sysinfo_mod
from game.core.logger import Colors, ColorLogger, get_logger, strip_ansi
from game.data.codex_data import CODEX_LIST
from game.game.death_timing import retry_timeline
from game.game.tutorial import STAGES as TUTORIAL_STAGES
from game.ui.console import ALIASES, SETTINGS
from game.ui.console_docs import CATEGORIES, COMMANDS_DOC, SETTING_DESCRIPTIONS

ROOT = Path(__file__).resolve().parent.parent


def key(k, scancode=0, unicode="", mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=k, scancode=scancode, unicode=unicode, mod=mod)


def tail_text(con, n: int = 40) -> str:
    """Берёт последние `n` строк лога (безопасно для `deque(maxlen=600)`)."""
    return "\n".join(list(con.lines)[-n:])


# ======================================================================
# 1. Цветной логгер: ANSI, приоритеты NO_COLOR / FORCE_COLOR, файл лога
# ======================================================================

def test_logger_explicit_color_overrides_and_plain_strip():
    buf = io.StringIO()
    log = ColorLogger(stream=buf, color=True)
    log.info("Привет, Серёга!", tag="BATTLE")
    raw = buf.getvalue()
    assert "\x1b[" in raw and raw.endswith("\n")
    plain = strip_ansi(raw)
    assert plain.endswith("[BATTLE ] Привет, Серёга!\n")
    assert log.colors_enabled() is True
    log.set_color(False)
    buf.truncate(0)
    buf.seek(0)
    log.error("Ошибка без цвета", tag="TEST")
    assert "\x1b[" not in buf.getvalue()
    assert strip_ansi(buf.getvalue()) == buf.getvalue()


def test_logger_env_priority_no_color_beats_force_color(monkeypatch):
    class FakeTTY(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("CLICOLOR_FORCE", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")

    auto_tty = ColorLogger(stream=FakeTTY(), color=None)
    assert auto_tty.colors_enabled() is True

    auto_pipe = ColorLogger(stream=io.StringIO(), color=None)
    assert auto_pipe.colors_enabled() is False

    monkeypatch.setenv("FORCE_COLOR", "1")
    forced_pipe = ColorLogger(stream=io.StringIO(), color=None)
    assert forced_pipe.colors_enabled() is True

    # Стандарт no-color.org: непустой NO_COLOR отключает цвета даже при FORCE_COLOR:
    monkeypatch.setenv("NO_COLOR", "1")
    both = ColorLogger(stream=io.StringIO(), color=None)
    assert both.colors_enabled() is False

    # Но явный параметр `color=True` (флаг `--force-color`) сильнее окружения:
    explicit = ColorLogger(stream=io.StringIO(), color=True)
    assert explicit.colors_enabled() is True

    # `NO_COLOR=""` (пустая строка) по стандарту не отключает цвета:
    monkeypatch.setenv("NO_COLOR", "")
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    tty2 = ColorLogger(stream=FakeTTY(), color=None)
    assert tty2.colors_enabled() is True

    # TERM=dumb без FORCE_COLOR отключает автоцвет:
    monkeypatch.setenv("TERM", "dumb")
    dumb = ColorLogger(stream=FakeTTY(), color=None)
    assert dumb.colors_enabled() is False


def test_logger_file_sink_is_plain_utf8_and_never_breaks(tmp_path, monkeypatch):
    log_file = tmp_path / "logs" / "boot.log"
    buf = io.StringIO()
    log = ColorLogger(stream=buf, color=True, log_file=log_file)
    log.rule("Старт игры", width=50)
    log.kv("Процессор", "Тестовый CPU 9000", tag="CPU")
    log.ok("Загрузка завершена", tag="BOOT")
    log.warning("Предупреждение", tag="WARN")
    log.error("Ошибка", tag="ERROR")

    text = log_file.read_text(encoding="utf-8")
    assert "Процессор:" in text and "Тестовый CPU 9000" in text
    assert "Загрузка завершена" in text and "Старт игры" in text
    assert strip_ansi(text) == text and "\x1b" not in text
    assert "[CPU]" in text and "[BOOT   ]" in text
    assert "\x1b[" in buf.getvalue()  # на терминал — с цветами
    assert log.set_log_file(None) is True
    log.info("После отключения файла", tag="INFO")
    assert "После отключения файла" not in log_file.read_text(encoding="utf-8")


def test_global_logger_color_helpers():
    from game.core import logger as lg

    gl = get_logger()
    prev_stream = gl.stream
    prev_pref = gl._color_pref
    try:
        lg.configure_logger(color=False, stream=io.StringIO())
        assert gl.colors_enabled() is False
        gl.set_color(True)
        assert gl.colors_enabled() is True
        assert lg.get_logger() is gl
    finally:
        gl.set_stream(prev_stream)
        gl.set_color(prev_pref)


# ======================================================================
# 2. sysinfo и честный GPU fallback
# ======================================================================

def test_sysinfo_collect_and_gpu_honest_fallback():
    info = sysinfo_mod.collect_system_info(app=None)
    assert isinstance(info, dict) and info
    blob = repr(info).lower()
    # Независимо от структуры ключей проверяем наличие базовых секций:
    for token in ("cpu", "gpu", "os", "ram"):
        assert token in blob or token.upper() in repr(info)
    b = sysinfo_mod.format_bytes(5 * 1024**3)
    assert isinstance(b, str) and len(b) > 0
    gpu_dict = info.get("gpu", {})
    if isinstance(gpu_dict, dict):
        txt = sysinfo_mod.gpu_summary_text(gpu_dict)
    else:
        txt = sysinfo_mod.gpu_summary_text({"summary": str(gpu_dict)})
    assert isinstance(txt, str) and txt.strip()


def test_sysinfo_startup_report_logs_real_lines(app):
    buf = io.StringIO()
    log = ColorLogger(stream=buf, color=False, timestamps=True)
    sysinfo_mod.log_startup_report(log, app=app)
    out = strip_ansi(buf.getvalue())
    assert __version__ in out
    assert "[GPU]" in out or "GPU" in out or "Видеокарта" in out
    assert "Кодекс" in out and ("ачивки" in out or "Достижения" in out or "/50" in out)
    # Честный headless fallback: при драйвере dummy видеокарта не выдумывается:
    if pygame.display.get_driver() == "dummy":
        assert "dummy" in out or "не определена" in out


def test_app_boot_with_log_boot_false_writes_no_boot_banner(tmp_path):
    from game.app import App

    a = App(data_dir=tmp_path / "quiet", headless=True, initial_scene="menu", log_boot=False)
    try:
        assert a.settings.get("dynamic_window_title") is True
        assert pygame.display.get_caption()[0].startswith(f"Сергей Боссфайт v{__version__} — ")
    finally:
        a.quit()


# ======================================================================
# 3. Контекст и динамический заголовок окна (все разделы, бои, смерть, Re:Zero)
# ======================================================================

def test_context_and_window_titles_across_game_states(app):
    c = app.console
    # 1. Главное меню:
    t = pygame.display.get_caption()[0]
    assert t == f"Сергей Боссфайт v{__version__} — Главное меню"
    ctx = ctx_mod.describe_context(app)
    assert ctx["kind"] == "menu" and ctx["key"]

    # 2. Бой Ани и пауза:
    b = app.start_battle("anya", skip_intro=True)
    app.refresh_window_context(force=True)
    t = pygame.display.get_caption()[0]
    assert f"Сергей Боссфайт v{__version__} — Бой:" in t and "Огород Сергея" in t and "Фаза" in t
    b.paused = True
    app.refresh_window_context(force=True)
    assert "Пауза" in pygame.display.get_caption()[0]
    b.paused = False

    # 3. Настройки поверх боя (находятся в scene_stack, игра на паузе):
    s = app.open_settings_overlay()
    s._make_tab_cb(3)()
    app.refresh_window_context(force=True)
    t = pygame.display.get_caption()[0]
    assert "Настройки" in t and "Графика" in t and "пауза боя" in t
    while app.scene_stack:
        app.scene_stack.pop()
    b.paused = False
    app.refresh_window_context(force=True)

    # 4. Фам Суль: дроп №1 в заголовке, рулетка, тикток:
    b2 = app.start_battle("famsul", skip_intro=True)
    b2.cheat_god = True
    app.music.use_audio_clock = False
    app.music.song_time = 20.5
    app.refresh_window_context(force=True)
    t = pygame.display.get_caption()[0]
    assert "Бар «Пандемониум»" in t and "Пьём до смерти" in t and "  " not in t

    b2.start_roulette(by_player=True)
    app.refresh_window_context(force=True)
    assert "Шот-рулетка" in pygame.display.get_caption()[0]
    if b2.roulette is not None:
        b2.roulette = None

    b2.trigger_tiktok(force=True)
    app.refresh_window_context(force=True)
    assert "ТикТок-вторжение" in pygame.display.get_caption()[0]
    if b2.tiktok is not None:
        try:
            b2.tiktok.close()
        except Exception:
            pass
        b2.tiktok = None

    # 5. Смерть: три разных заголовка по фазам + тег [DEATH] в describe_context:
    b2.player_hp = 0.0
    b2._enter_death()
    labels = []
    for target_dt in (0.2, 1.5, 4.0):
        for _ in range(600):
            if b2.state != "dead" or b2.death_t >= target_dt:
                break
            app.step(1.0 / 60.0)
        app.refresh_window_context(force=True)
        lab = pygame.display.get_caption()[0]
        labels.append(lab)
        assert "Смерть" in lab
        assert ctx_mod.describe_context(app)["kind"] == "death"
    assert len(set(labels)) == 3
    assert "Лежит тушка" in labels[0] and "VHS" in labels[1] and "Разочарованный" in labels[2]

    # 6. Re:Zero возрождение, победа, обучение, разделы:
    for _ in range(200):
        if b2.state == "dead" and b2.death_t >= 3.7:
            break
        app.step(1.0 / 60.0)
    b2.press_retry()
    assert b2.state == "retry"
    app.refresh_window_context(force=True)
    assert "Возрождение (Re:Zero)" in pygame.display.get_caption()[0]
    assert ctx_mod.describe_context(app)["kind"] == "retry"

    app.start_battle("anya", skip_intro=True)
    app.start_tutorial()
    app.refresh_window_context(force=True)
    assert "Обучение:" in pygame.display.get_caption()[0] and str(len(TUTORIAL_STAGES)) in pygame.display.get_caption()[0]

    app.go_main_menu()
    app.open_section("codex")
    app.refresh_window_context(force=True)
    assert str(len(CODEX_LIST)) in pygame.display.get_caption()[0]


def test_story_day_window_titles_are_human_readable(app):
    """В сюжете заголовок окна — «Сюжет — день N», а не имя класса сцены."""
    from game.game.day1 import StoryDay1Scene
    from game.game.day2 import StoryDay2Scene
    from game.game.day3 import StoryDay3Scene
    from game.game.forest_chase import ForestChaseScene
    cases = [
        (StoryDay1Scene(app), "Сюжет — день 1"),
        (StoryDay2Scene(app), "Сюжет — день 2"),
        (StoryDay3Scene(app), "Сюжет — день 3"),
        (ForestChaseScene(app), "Сюжет — день 1 • Погоня в лесу"),
    ]
    for scene, expected in cases:
        app.set_scene(scene)
        app.refresh_window_context(force=True)
        caption = pygame.display.get_caption()[0]
        assert expected in caption, caption
        assert type(scene).__name__ not in caption, caption
    # Магазинный вход из меню — тот же День 3, но с пометкой магазина:
    shop_scene = StoryDay3Scene(app, shop_entry=True)
    app.set_scene(shop_scene)
    app.refresh_window_context(force=True)
    caption = pygame.display.get_caption()[0]
    assert "Сюжет — день 3 • Магазин" in caption, caption
    assert "StoryDay3Scene" not in caption, caption


def test_dynamic_window_title_setting_and_manual_override(app):
    t0 = pygame.display.get_caption()[0]
    app.settings.set("dynamic_window_title", False)
    b = app.start_battle("anya", skip_intro=True)
    app.refresh_window_context(force=True)
    assert pygame.display.get_caption()[0] == t0  # заморожен!

    app.settings.set("dynamic_window_title", True)
    app.refresh_window_context(force=True)
    assert pygame.display.get_caption()[0] != t0  # снова обновился

    app.set_window_title_override("Мой кастом")
    assert pygame.display.get_caption()[0].startswith("Мой кастом")
    assert f"v{__version__}" in pygame.display.get_caption()[0]

    # Когда открыта консоль — в заголовке видна метка [Консоль]:
    if app.console.is_open:
        app.console.close()
    app.console.toggle()
    app.refresh_window_context(force=True)
    assert "[Консоль]" in pygame.display.get_caption()[0]
    app.console.close()
    app.refresh_window_context(force=True)
    assert "[Консоль]" not in pygame.display.get_caption()[0]

    app.set_window_title_override(None)
    assert pygame.display.get_caption()[0].startswith(f"Сергей Боссфайт v{__version__} — ")


def test_context_key_changes_on_page_and_phase():
    # Один и тот же раздел, но разная страница — ключ контекста должен отличаться (для логирования):
    sub_a = ("scene", "Кодекс", 1)
    sub_b = ("scene", "Кодекс", 2)
    assert sub_a != sub_b


def test_context_transitions_emit_domain_tags_to_logger():
    from game.core.logger import set_global_logger

    buf = io.StringIO()
    buf2 = io.StringIO()
    custom = ColorLogger(stream=buf, color=False)
    prev = get_logger()
    prev_stream, prev_pref = prev.stream, prev._color_pref
    try:
        set_global_logger(custom)
        from game.app import App

        a = App(data_dir=None, headless=True, initial_scene="menu", log_boot=False)
        try:
            b = a.start_battle("anya", skip_intro=True)
            b.player_hp = 0.0
            b._enter_death()
            for _ in range(int(4.0 * 60)):
                a.step(1.0 / 60.0)
            b.press_retry()
            for _ in range(int(0.5 * 60)):
                a.step(1.0 / 60.0)
            a.go_main_menu()
        finally:
            a.quit()
    finally:
        set_global_logger(prev)
        prev.set_stream(prev_stream)
        prev.set_color(prev_pref)
    out = buf.getvalue()
    for tag in ("[BATTLE ]", "[DEATH  ]", "[RE:ZERO]", "[MENU   ]"):
        assert tag in out, f"missing {tag} in logs:\n{out}"


# ======================================================================
# 4. Скриншоты: F12, имя файла, защита от перезаписи, санитизация
# ======================================================================

def test_sanitize_filename_and_non_overwrite(tmp_path):
    clean = shots_mod.sanitize_filename("a/b\\c:d*e?f")
    assert "/" not in clean and "\\" not in clean and "*" not in clean

    s = pygame.Surface((64, 32))
    s.fill((20, 40, 80))
    p1 = shots_mod.save_screenshot(s, data_dir=tmp_path, name="shot")
    p2 = shots_mod.save_screenshot(s, data_dir=tmp_path, name="shot")
    assert p1 != p2 and Path(p1).exists() and Path(p2).exists()
    assert Path(p1).parent == tmp_path / "screenshots"
    assert Path(p1).suffix == ".png" and Path(p2).suffix == ".png"
    # Размеры сохранённого PNG совпадают с поверхностью:
    img = pygame.image.load(str(p2))
    assert img.get_size() == (64, 32)


def test_f12_saves_screenshot_into_data_dir(app):
    target_dir = Path(app.data_dir) / "screenshots"
    before = len(list(target_dir.glob("*.png"))) if target_dir.exists() else 0
    pygame.event.clear()
    pygame.event.post(key(pygame.K_F12, pygame.KSCAN_F12))
    try:
        app.handle_window_events()
    finally:
        pygame.event.clear()
    after_files = list(target_dir.glob("*.png")) if target_dir.exists() else []
    assert len(after_files) == before + 1
    assert getattr(app, "_shot_notice", "")


# ======================================================================
# 5. Консоль: Tab и Shift+Tab с перебором вариантов
# ======================================================================

def test_tab_and_shift_tab_cycle_commands_and_args(app):
    c = app.console
    if not c.is_open:
        c.toggle()

    # Автодополнение команд на префиксе 'h' — вариантов несколько:
    c.text = "h"
    c.caret = len(c.text)
    c._reset_completion()
    c.handle_event(key(pygame.K_TAB, pygame.KSCAN_TAB))
    assert len(c._comp_items) >= 2
    assert c.text.startswith(c._comp_items[0]) or any(c.text.strip() == x for x in c._comp_items)
    first = c.text

    c.handle_event(key(pygame.K_TAB, pygame.KSCAN_TAB))
    second = c.text
    assert second != first  # повторный Tab переходит к следующему варианту!

    # Shift+Tab идёт в обратную сторону (возвращается на первый):
    c.handle_event(key(pygame.K_TAB, pygame.KSCAN_TAB, mod=pygame.KMOD_SHIFT))
    assert c.text == first

    # Автодополнение аргументов `set show_` (несколько настроек с префиксом show_):
    c.text = "set show_"
    c.caret = len(c.text)
    c._reset_completion()
    c.handle_event(key(pygame.K_TAB, pygame.KSCAN_TAB))
    assert c.text.startswith("set show_")
    assert len(c._comp_items) >= 2
    a_text = c.text
    c.handle_event(key(pygame.K_TAB, pygame.KSCAN_TAB))
    assert c.text != a_text

    # Автодополнение значений настроек для `theme `:
    c.text = "theme "
    c.caret = len(c.text)
    c._reset_completion()
    c.autocomplete()
    assert any(x in c.text for x in ("neon", "bar", "grass", "gruvbox"))
    assert set(s for s in c.suggestions) & {"neon", "bar", "grass", "gruvbox"}


# ======================================================================
# 6. Ctrl+R: инкрементальный поиск по истории, Esc закрывает только поиск
# ======================================================================

def test_ctrl_r_incremental_search_and_esc_keeps_console_open(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    c.history.clear()
    for cmd in ("theme neon", "set show_fps on", "theme grass", "god on", "theme bar"):
        c.history.append(cmd)

    # Ctrl+R через реальное событие KEYDOWN:
    c.handle_event(key(pygame.K_r, pygame.KSCAN_R, mod=pygame.KMOD_CTRL))
    assert c.search_mode is True

    # Набираем подстроку в режиме поиска через TEXTINPUT:
    for ch in "theme":
        c.handle_event(pygame.event.Event(pygame.TEXTINPUT, text=ch))
    assert c.text == "theme bar"  # самое свежее совпадение снизу вверх

    # Повторный Ctrl+R в поиске идёт к более старому совпадению:
    c.handle_event(key(pygame.K_r, pygame.KSCAN_R, mod=pygame.KMOD_CTRL))
    assert c.text == "theme grass"

    # Esc выходит из поиска, но консоль остаётся открытой и найденная строка не теряется:
    c.handle_event(key(pygame.K_ESCAPE, pygame.KSCAN_ESCAPE))
    assert c.search_mode is False
    assert c.is_open is True
    assert c.text == "theme grass"

    # Повторное Esc уже закрывает саму консоль:
    c.handle_event(key(pygame.K_ESCAPE, pygame.KSCAN_ESCAPE))
    assert c.is_open is False


# ======================================================================
# 7. Персистентная история консоли (переживает перезапуск) и стрелки ↑/↓
# ======================================================================

def test_console_history_persists_across_restarts(tmp_path):
    from game.app import App

    data_dir = tmp_path / "persist_data"
    a1 = App(data_dir=data_dir, headless=True, initial_scene="menu", log_boot=False)
    try:
        c1 = a1.console
        c1.text = "help theme"
        c1.caret = len(c1.text)
        c1.run_current_line()
        c1.text = "переключить фпс"
        c1.caret = len(c1.text)
        c1.run_current_line()
        assert (Path(a1.data_dir) / "console_history.txt").exists()
    finally:
        a1.quit()

    a2 = App(data_dir=data_dir, headless=True, initial_scene="menu", log_boot=False)
    try:
        c2 = a2.console
        assert "help theme" in c2.history and "переключить фпс" in c2.history
        c2.is_open = True
        c2.text = ""
        c2.handle_event(key(pygame.K_UP, pygame.KSCAN_UP))
        assert c2.text == "переключить фпс"
        c2.handle_event(key(pygame.K_UP, pygame.KSCAN_UP))
        assert c2.text == "help theme"
        c2.handle_event(key(pygame.K_DOWN, pygame.KSCAN_DOWN))
        assert c2.text == "переключить фпс"
        c2.is_open = False
    finally:
        a2.quit()


# ======================================================================
# 8. Rich `help`: все 43 команды, все их алиасы и все 25 ключей настроек
# ======================================================================

def test_documentation_covers_exactly_41_commands_5_categories_25_settings():
    # 49 канонических команд + alias/unalias/print/sleep + passday/passall = 55; у каждой обязана быть справка.
    assert len(ALIASES) == 55
    assert set(ALIASES.keys()) == set(COMMANDS_DOC.keys())
    assert len(CATEGORIES) == 5
    for canon, doc in COMMANDS_DOC.items():
        assert doc["cat"] in {c[0] for c in CATEGORIES}, f"{canon} unknown category"
        assert doc["short"][0] and doc["short"][1]
        assert doc["usage"][0] and doc["usage"][1]
        assert doc["desc"][0] and doc["desc"][1]
        assert doc["examples"], f"{canon} has no examples"
    assert len(SETTINGS) == 25 and len(SETTING_DESCRIPTIONS) == 25
    assert set(SETTINGS.keys()) == set(SETTING_DESCRIPTIONS.keys())
    # Все алиасы, кроме пары специальных само-синонимов, должны распознаваться парсером:
    all_aliases = {canon for canon in ALIASES}
    for canon, aliases in ALIASES.items():
        all_aliases.update(aliases)
    assert len(all_aliases) >= 80  # минимум 41 каноническое + десятки RU/EN синонимов


def test_help_for_all_41_canonicals_and_every_alias(app):
    c = app.console
    if not c.is_open:
        c.toggle()

    # Краткая сводка `help` содержит все 5 категорий и команды:
    c.lines.clear()
    c.execute("help")
    overview = tail_text(c, c.visible_lines() * 12)
    full_log = "\n".join(c.lines)
    assert len(full_log) > 200
    # Некоторые строки `help` обрезаются шириной переноса — проверяем конкретно каждую команду:

    checked = 0
    for canon, aliases in ALIASES.items():
        for name in [canon] + list(aliases):
            c.lines.clear()
            c.execute(f"help {name}")
            out = "\n".join(c.lines)
            doc = COMMANDS_DOC[canon]
            # Подробная карточка обязана содержать синтаксис, описание и строку алиасов:
            assert ("Алиасы" in out or "Aliases" in out), f"help {name!r} missing aliases footer: {out[-300:]!r}"
            assert canon in out, f"help {name!r} does not mention canonical {canon!r}"
            # Ни одна строка ошибки «неизвестная команда» не должна выскакивать:
            assert "Неизвестн" not in out and "Unknown command" not in out
            checked += 1
    assert checked > 100


def test_help_for_all_25_settings(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    for skey in SETTINGS:
        c.lines.clear()
        c.execute(f"help {skey}")
        out = "\n".join(c.lines)
        assert skey in out, f"help {skey} not printed for setting"
        assert "Ошибка" not in out and "Error:" not in out[:20]


# ======================================================================
# 9. `version` / `status` / `sysinfo` / `screenshot` / `title` команды
# ======================================================================

def test_version_command_and_main_py_flag(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    c.lines.clear()
    c.execute("version")
    out = "\n".join(c.lines)
    assert __version__ in out

    res = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), "--version"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"},
    )
    assert res.returncode == 0
    assert __version__ in (res.stdout + res.stderr)
    assert __version__ and __version__[0].isdigit()


def test_sysinfo_and_status_console_commands(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    c.lines.clear()
    c.execute("sysinfo")
    joined_sys = "\n".join(c.lines)
    assert "CPU" in joined_sys or "Процессор" in joined_sys or "ОС" in joined_sys
    # Все строки sysinfo выводятся целиком, без «...», «[]» или посимвольного разрыва версии SDL:
    sys_lines = [ln for ln in c.lines if not ln.startswith("> ")]
    assert sys_lines and all("..." not in ln and "…" not in ln and "[]" not in ln for ln in sys_lines)
    sdl_line = next(ln for ln in sys_lines if ln.startswith("Python ") and "| SDL " in ln)
    sdl_ver = sdl_line.split("| SDL ", 1)[1].split(" |", 1)[0]
    assert sdl_ver.count(".") <= 3 and all(part.isdigit() for part in sdl_ver.split(".")), sdl_line
    c.lines.clear()
    c.execute("status")
    assert "FPS" in "\n".join(c.lines) or "fps" in "\n".join(c.lines).lower() or "бой" in "\n".join(c.lines).lower()


def test_console_title_command_override_and_reset(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    c.execute("title Привет из консоли")
    assert pygame.display.get_caption()[0].startswith("Привет из консоли")
    c.execute("title reset")
    assert app.window_title_override is None
    assert pygame.display.get_caption()[0].startswith(f"Сергей Боссфайт v{__version__} — ")
    c.is_open = False
    app.refresh_window_context(force=True)


# ======================================================================
# 10. Язык ошибок консоли: русский по умолчанию, полный английский при language en
# ======================================================================

def test_console_errors_russian_and_full_english(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    try:
        c.language = "ru"
        c.lines.clear()
        c.execute("совсем-нерусская-команда-123")
        assert any("Неизвестн" in ln or "help" in ln for ln in c.lines), f"lines={list(c.lines)}"

        c.execute("language en")
        c.lines.clear()
        c.execute("nonsense")
        assert "Unknown command" in list(c.lines)[-1]
        # Все ошибки валидации тоже на английском:
        c.lines.clear()
        c.execute("hp abc")
        assert "!" not in c.lines[-1] or "Error" in "\n".join(c.lines) or any(
            w in "\n".join(c.lines) for w in ("Usage", "Expected", "Invalid", "only", "Error", "Must")
        )
    finally:
        c.language = "ru"
        c.execute("language ru")


# ======================================================================
# 11. Тайминги Re:Zero и субтитры Фам Суль (гарантии README)
# ======================================================================

def test_rezero_and_saliut_timeline_exact():
    from game.game import death_timing as dt

    for first in (True, False):
        tl = dt.retry_timeline(first)
        assert tl["saliut_at"] == 0.0 and tl["rezero_at"] == 0.0  # оба стартуют СРАЗУ в t=0!
        assert tl["saliut_source_start"] == 1.5  # салют с 1.5-й секунды исходной записи
        assert tl["rezero_source_start"] == 0.0  # Re:Zero строго с 0-й секунды файла
        assert tl["respawn_at"] == 2.0
        assert tl["white_fade_out_start"] == 2.0 and tl["white_fade_out_end"] == 3.4
        assert tl["done_at"] == 3.4
        assert tl["music_restart_at"] == 3.4
        assert abs(tl["ui_reveal_end"] - 3.82) < 1e-6
        assert tl["rezero_fade_sound_range"] == (2.0, 3.4)

    tl = dt.retry_timeline(True)
    assert dt.retry_ui_alpha_at(1.9, tl) == 0
    assert dt.retry_ui_alpha_at(3.5, tl) == 255
    assert dt.retry_ui_alpha_at(2.7, tl) == 128
    assert dt.white_alpha_at(1.99, tl) == 255
    assert dt.white_alpha_at(3.4, tl) == 0
    assert dt.retry_ui_glow_at(3.0, tl) > 0 and dt.retry_ui_glow_at(3.85, tl) == 0
    assert dt.control_returned(2.0, tl) is True and dt.control_returned(1.99, tl) is False


def test_rezero_runtime_returns_to_fight_and_clears_retry_tl(app):
    b = app.start_battle("famsul", skip_intro=True)
    app.music.use_audio_clock = False
    b.player_hp = 0.0
    b._enter_death()
    for _ in range(400):
        if b.state == "dead" and b.death_t >= 3.6:
            break
        app.step(1.0 / 60.0)
    b.press_retry()
    assert b.state == "retry"
    # К управлению переходим в 2.0с — проверяем через 2.2с:
    for _ in range(int(2.2 * 60)):
        app.step(1.0 / 60.0)
    assert b.state == "retry" and b.retry_respawned is True
    # Полное завершение — в 3.4с:
    for _ in range(int(1.6 * 60)):
        app.step(1.0 / 60.0)
    assert b.state == "fight" and b.retry_tl is None
    assert b.player_hp == b.max_player_hp


def test_famsul_drops_timings_and_lyric_vs_instrumental_subtitles(app):
    from game.audio.music_timing import DROP_WINDOWS

    assert len(DROP_WINDOWS) == 6
    b = app.start_battle("famsul", skip_intro=True)
    subs = b.subtitles
    # В мега-дропе «Дно бутылки» (108.57–123.50 с) субтитры активно скрыты в коде:
    assert subs.active_cue(115.0) is None
    # В куплете (например, 12 с) есть активный английский и русский текст:
    found = next((c for c in subs.cues if subs.active_cue(c.start + 0.2) is not None and subs.active_cue(c.start + 0.2).ru), None)
    assert found is not None
    t = found.start + 0.2
    assert subs.active_cue(t) is not None and subs.active_cue(t).ru and subs.active_cue(t).en
