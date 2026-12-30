#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Автоматическая генерация реальных скриншотов игры для README (`docs/images/`).

Не требует ни монитора, ни X11/Wayland, ни внешних программ (`scrot`, ImageMagick `import`, `xvfb-run`):
использует встроенный headless-драйвер SDL (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`),
запускает настоящий `game.app.App` в изолированной временной папке данных (`tempfile.TemporaryDirectory`),
прогоняет детерминированные шаги игрового цикла (`app.step`, `app.draw`, `app.present`) с фиксированным seed
и сохраняет холст `app.canvas` через стандартный `pygame.image.save` в PNG 1280×720.

Сохранения игрока НЕ трогаются вообще: всё происходит во временной папке, которая удаляется в конце.
Чтобы на снимке Кодекса были видны настоящие карточки приёмов (а не только «Приём ещё не открыт (??)»),
скрипт во временном профиле помечает несколько атак как открытые через штатный метод
`profile.discover_attack(...)`. Плашки ачивок и фоновые частицы всплывающих стикеров перед текстовыми
кадрами убираются (`toasts.clear()`, `emote_sys.clear()`), чтобы текст всегда читался чисто.

Запуск из корня репозитория:
    python tools/capture_screenshots.py
    python tools/capture_screenshots.py --out docs/images --only main_menu,battle
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Безголовые драйверы SDL ДО импорта pygame и `game.app`:
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["SERGEY_BOSSFIGHT_QUIET"] = "1"

import pygame  # noqa: E402

from game.data.loadout import ensure_shop_offers, loadout_state  # noqa: E402

DT = 1.0 / 60.0
SEED = 20261221


def step_game(app, seconds: float) -> None:
    """Прогоняет игровое время детерминированными шагами 1/60 с."""
    for _ in range(max(1, int(round(seconds / DT)))):
        app.step(DT)


def clean_ui_fx(app) -> None:
    """Убирает всплывающие плашки ачивок и летящие стикеры-частицы, чтобы текст на кадре читался идеально."""
    try:
        app.toasts.clear()
    except Exception:
        pass
    try:
        app.emote_sys.clear()
    except Exception:
        pass


def reset_to_menu(app) -> None:
    """Закрывает видео и стек паузы и возвращает главное меню для чистого старта следующего снимка."""
    if app.video_overlay is not None:
        try:
            app.video_overlay.close()
        except Exception:
            pass
        app.video_overlay = None
    while app.scene_stack:
        app.scene_stack.pop()
    clean_ui_fx(app)
    app.settings.set("audio_setup_done", True)
    app.settings.set("font_setup_done", True)
    app.settings.set("blood_setup_done", True)
    app.settings.set("tutorial_completed", True)
    app.go_main_menu()
    app.console.is_open = False
    app.settings.set("difficulty", "normal")
    app.settings.set("show_fps", False)
    app.settings.set("ui_theme", "bar")
    app.settings.set("font_id", "pixeloid")
    app.refresh_window_context(force=True)


def snap(app, out_dir: Path, filename: str, *, clear_fx: bool = False, pre_draw=None) -> Path:
    """Рисует текущее состояние и сохраняет чистый холст 1280×720 в `out_dir / filename`."""
    if clear_fx:
        clean_ui_fx(app)
    try:
        app.toasts.clear()
    except Exception:
        pass
    if pre_draw is not None:
        pre_draw()
    app._shot_notice = ""  # никаких служебных плашек «скриншот сохранён» на скриншотах README
    app.refresh_window_context(force=True)
    app.draw(app.canvas)
    app.present()
    path = out_dir / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(app.canvas, str(path))
    rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
    print(f"  [OK] {filename:32s}  ({app.canvas.get_width()}×{app.canvas.get_height()})  ->  {rel}")
    return path


def build_shots() -> list[tuple[str, object]]:
    """Возвращает упорядоченный список `(имя_файла.png, функция(app, out_dir, filename))`."""
    shots: list[tuple[str, object]] = []

    # 01 — Главное меню
    def main_menu(app, out_dir, fn):
        random.seed(SEED)
        reset_to_menu(app)
        step_game(app, 1.2)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("01_main_menu.png", main_menu))

    # 02 — Настройки, вкладка «Графика»
    def settings_graphics(app, out_dir, fn):
        reset_to_menu(app)
        s = app.open_settings_overlay()
        s._make_tab_cb(3)()  # штатное переключение вкладки «Графика» (перестраивает body_buttons!)
        step_game(app, 0.4)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("02_settings_graphics.png", settings_graphics))

    # 03 — Настройки, вкладка «Тема»
    def settings_theme(app, out_dir, fn):
        reset_to_menu(app)
        s = app.open_settings_overlay()
        s._make_tab_cb(4)()  # вкладка «Тема»
        step_game(app, 0.4)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("03_settings_theme_font.png", settings_theme))

    # 04 — Интро с выбором ответа Сергею
    def intro_dialogue(app, out_dir, fn):
        random.seed(SEED + 4)
        reset_to_menu(app)
        app.start_story("anya")
        d = app.scene.dialogue
        step_game(app, 0.3)
        # Переходим к реплике выбора ответа (с вариантами ответа игрока):
        choice_idx = next((i for i, line in enumerate(d.script) if line.get("choices") or line.get("is_choice_prompt")), None)
        if choice_idx is not None:
            d.line_index = choice_idx
            d._enter_line()
            step_game(app, 0.2)
            d.advance()  # допечатывает строку целиком, но НЕ пропускает её при открытых вариантах ответа!
        else:
            d.advance()
        step_game(app, 0.35)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("04_intro_dialogue.png", intro_dialogue))

    # 05 — Кодекс атак Сергея (часть приёмов открыта в временном профиле)
    def codex_attacks(app, out_dir, fn):
        random.seed(SEED + 5)
        reset_to_menu(app)
        from game.data.codex_data import CODEX_LIST

        for entry in CODEX_LIST[:8]:
            app.profile.discover_attack(entry["id"])
        app.open_section("codex")
        step_game(app, 0.5)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("05_codex_attacks.png", codex_attacks))

    # 06 — Достижения (50 штук)
    def achievements(app, out_dir, fn):
        random.seed(SEED + 6)
        reset_to_menu(app)
        app.open_section("achievements")
        step_game(app, 0.5)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("06_achievements.png", achievements))

    # 08 — Музей курсоров (220 слотов пака)
    def museum_cursors(app, out_dir, fn):
        random.seed(SEED + 8)
        reset_to_menu(app)
        app.open_section("cursors")
        step_game(app, 0.6)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("08_museum_cursors.png", museum_cursors))

    # 09 — Обучение с Сергеем
    def tutorial(app, out_dir, fn):
        random.seed(SEED + 9)
        reset_to_menu(app)
        app.start_tutorial()
        t = app.scene
        t.stage = 3
        t.stage_time = 0.0
        t.boss_hp = t.boss_max_hp * 0.85
        step_game(app, 1.8)
        # Вписываем кадр без летящих конфетти поверх текста карточки цели:
        clean_ui_fx(app)
        step_game(app, 0.12)
        snap(app, out_dir, fn)

    shots.append(("09_tutorial.png", tutorial))

    # 10 — Бой «Сергей + Аня» на Огороде Сергея
    def battle_anya(app, out_dir, fn):
        random.seed(SEED + 11)
        reset_to_menu(app)
        b = app.start_battle("anya", skip_intro=True)
        random.seed(SEED + 12)
        b.rng.seed(SEED + 12)
        b.cheat_god = True
        step_game(app, 5.2)
        b.player_hp = b.max_player_hp * 0.82
        b.player_mana = b.max_player_mana * 0.7
        b.cheat_god = False
        snap(app, out_dir, fn)

    shots.append(("10_battle_anya_meadow.png", battle_anya))

    # 11 — Бой «Сергей + Фам Суль»: дроп песни DEMON'S-SHOT (инструментальный взрыв с басом)
    def battle_famsul_drop(app, out_dir, fn):
        random.seed(SEED + 21)
        reset_to_menu(app)
        app.settings.set("show_subtitles", True)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 22)
        b.rng.seed(SEED + 22)
        b.cheat_god = True
        step_game(app, 3.2)
        target_t = 20.5
        app.music.song_time = target_t
        b.player_drunk = 18.0
        b.player_hp = b.max_player_hp * 0.78
        b.cheat_god = False

        def set_song():
            app.music.song_time = target_t

        snap(app, out_dir, fn, pre_draw=set_song)

    shots.append(("11_battle_famsul_drop.png", battle_famsul_drop))

    # 12 — Бой «Сергей + Фам Суль»: куплет песни с EN/RU субтитрами и шкалой трезвости
    def battle_famsul_lyrics(app, out_dir, fn):
        random.seed(SEED + 23)
        reset_to_menu(app)
        app.settings.set("show_subtitles", True)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 24)
        b.rng.seed(SEED + 24)
        b.cheat_god = True
        step_game(app, 2.4)
        subs = b.subtitles
        # Ищем настоящую строку LRC песни (не дроп — в инструментале слов нет!) в интервале 2..16 секунд:
        target_t = 12.0
        for cue in subs.cues:
            mid_t = cue.start + min(0.6, max(0.15, (cue.end - cue.start) * 0.4))
            if 2.0 <= mid_t <= 16.0 and subs.active_cue(mid_t) is not None:
                target_t = mid_t
                break
        b.player_drunk = 30.0  # трезвость 70% — видно янтарную шкалу трезвости в HUD и «Хмель» бара справа!
        b.player_hp = b.max_player_hp * 0.88

        def set_song():
            app.music.song_time = target_t

        snap(app, out_dir, fn, clear_fx=True, pre_draw=set_song)

    shots.append(("12_famsul_lyrics.png", battle_famsul_lyrics))

    # 13 — Шот-рулетка Богини Пандемониума
    def shot_roulette(app, out_dir, fn):
        random.seed(SEED + 31)
        reset_to_menu(app)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 32)
        b.rng.seed(SEED + 32)
        b.cheat_god = True
        step_game(app, 0.6)
        b.player_drunk = 38.0
        r = b.start_roulette(by_player=True)
        for _ in range(35):
            if r is not None and not getattr(r, "closed", True):
                try:
                    r.update(DT, app.input)
                except Exception:
                    break
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("13_shot_roulette.png", shot_roulette))

    # 14 — TikTok-вторжение в бою (реальный кадр видео из пака)
    def tiktok_invasion(app, out_dir, fn):
        random.seed(SEED + 41)
        reset_to_menu(app)
        b = app.start_battle("anya", skip_intro=True)
        random.seed(SEED + 42)
        b.rng.seed(SEED + 42)
        b.cheat_god = True
        step_game(app, 1.0)
        random.seed(SEED + 44)
        b.trigger_tiktok(force=True)
        step_game(app, 0.9)
        snap(app, out_dir, fn)

    shots.append(("14_tiktok_invasion.png", tiktok_invasion))

    # 15 — Смерть, стадия 1: «Не встал» (лежит тушка)
    def death_corpse(app, out_dir, fn):
        random.seed(SEED + 51)
        reset_to_menu(app)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 52)
        b.rng.seed(SEED + 52)
        step_game(app, 0.8)
        b.player_hp = 0.0
        b._enter_death()
        step_game(app, 0.55)
        snap(app, out_dir, fn)

    shots.append(("15_death_corpse.png", death_corpse))

    # 16 — Смерть, стадия 2: помехи VHS (сорванная плёнка, хроматический шлейф и статика)
    def death_vhs(app, out_dir, fn):
        random.seed(SEED + 54)
        reset_to_menu(app)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 55)
        b.rng.seed(SEED + 55)
        step_game(app, 0.6)
        b.player_hp = 0.0
        b._enter_death()
        for _ in range(400):
            if b.state != "dead" or b.death_t >= 2.05:
                break
            app.step(DT)
        snap(app, out_dir, fn)

    shots.append(("16_death_vhs.png", death_vhs))

    # 17 — Смерть, стадия 3: разочарованный Сергей с фразой и кнопками
    def death_disappointed(app, out_dir, fn):
        random.seed(SEED + 57)
        reset_to_menu(app)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 58)
        b.rng.seed(SEED + 58)
        step_game(app, 0.6)
        b.player_hp = 0.0
        b._enter_death()
        # Дожидаемся входа в стадию разочарования (3.5 с), убираем всплывшие плашки достижений
        # и ждём ещё 1.3 с:
        for _ in range(500):
            if b.state != "dead" or b.death_t >= 3.55:
                break
            app.step(DT)
        clean_ui_fx(app)
        for _ in range(500):
            if b.state != "dead" or b.death_t >= 4.85:
                break
            app.step(DT)
        snap(app, out_dir, fn)

    shots.append(("17_death_disappointed.png", death_disappointed))

    # 18 — Возрождение Re:Zero (уход белого света и возвращение игрока и HUD)
    def retry_rezero(app, out_dir, fn):
        random.seed(SEED + 61)
        reset_to_menu(app)
        b = app.start_battle("famsul", skip_intro=True)
        random.seed(SEED + 62)
        b.rng.seed(SEED + 62)
        step_game(app, 0.5)
        b.player_hp = 0.0
        b._enter_death()
        step_game(app, 4.2)
        b.press_retry()
        for _ in range(300):
            if b.state != "retry" or b.retry_t >= 3.02:
                break
            app.step(DT)
        snap(app, out_dir, fn)

    shots.append(("18_retry_rezero.png", retry_rezero))

    # 19 — Победа над Сергеем
    def victory(app, out_dir, fn):
        random.seed(SEED + 71)
        reset_to_menu(app)
        b = app.start_battle("anya", skip_intro=True)
        random.seed(SEED + 72)
        b.rng.seed(SEED + 72)
        b.cheat_god = True
        step_game(app, 4.0)
        b.boss_hp = 0.0
        b._enter_victory(reflected=True)
        step_game(app, 1.8)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("19_victory.png", victory))

    # 20 — Экран выбора одной из 6 концовок
    def ending_choice(app, out_dir, fn):
        random.seed(SEED + 81)
        reset_to_menu(app)
        b = app.start_battle("famsul", skip_intro=True)
        b.boss_hp = 0.0
        b._enter_victory()
        app.open_ending_choice(source_battle=b, mode="famsul")
        step_game(app, 0.8)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("20_ending_choice.png", ending_choice))

    # 21 — Экран концовки (история из 6 концовок)
    def ending_bar(app, out_dir, fn):
        random.seed(SEED + 82)
        reset_to_menu(app)
        app.start_ending("ending_bar")
        step_game(app, 2.5)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("21_ending_bar.png", ending_bar))

    # 23 — Внутриигровая консоль (справка и автодополнение Tab)
    def console_screen(app, out_dir, fn):
        random.seed(SEED + 101)
        reset_to_menu(app)
        b = app.start_battle("anya", skip_intro=True)
        b.cheat_god = True
        step_game(app, 2.2)
        b.cheat_god = False
        c = app.console
        if not c.is_open:
            c.toggle()
        c.lines.clear()
        from game import __version__ as _ver  # версия для строки лога — всегда настоящая
        c.log(f"Консоль v{_ver} готова. Tab — автодополнение, Ctrl+R — поиск в истории, F12 — скриншот.")
        c.text = "help theme"
        c.caret = len(c.text)
        c.run_current_line()
        # Выполняем настоящую команду смены темы, чтобы она сработала и потом вернули neon или bar:
        c.text = "theme neon"
        c.caret = len(c.text)
        c.run_current_line()
        # Нажимаем Tab на `theme ` — консоль сама дополняет первый вариант и показывает список вариантов:
        c.text = "theme "
        c.caret = len(c.text)
        c._reset_completion()
        c.autocomplete()

        def draw_console_clean():
            app._shot_notice = ""
            app.draw(app.canvas)

        snap(app, out_dir, fn, pre_draw=draw_console_clean)
        if c.is_open:
            c.toggle()
        app.settings.set("ui_theme", "bar")

    shots.append(("23_console.png", console_screen))

    # 24 — Новые настройки: вкладка «Звук» (боковые вкладки, иконки и ползунки)
    def settings_sound(app, out_dir, fn):
        reset_to_menu(app)
        s = app.open_settings_overlay()
        s._make_tab_cb(0)()
        step_game(app, 0.35)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("24_settings_sound.png", settings_sound))

    # 25 — Новые настройки: вкладка «Геймплей» с открытым выпадающим списком
    def settings_gameplay_dd(app, out_dir, fn):
        reset_to_menu(app)
        s = app.open_settings_overlay()
        s._make_tab_cb(2)()
        step_game(app, 0.25)
        if s.dropdowns:
            s.dropdowns[0].open()
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("25_settings_gameplay_dropdown.png", settings_gameplay_dd))

    # 26 — Оверлей «Музеи» (доступные из главного меню разделы)
    def museums_overlay(app, out_dir, fn):
        reset_to_menu(app)
        m = app.scene
        if hasattr(m, "open_museums"):
            m.open_museums()
        elif hasattr(m, "museums_btn"):
            m.museums_btn.callback()
        step_game(app, 0.35)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("26_museums_overlay.png", museums_overlay))

    # 27 — Сюжет, День 2: старт у сарая (цель — ведро, Сергей ещё не появлялся)
    def story_day2_start(app, out_dir, fn):
        random.seed(SEED + 201)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 2, "done": [], "completed": [1]}
        app.start_story_day(2)
        d = app.scene
        from game.game.house import shed_rect

        shed = shed_rect()
        d.player_pos.update(shed.centerx + 150.0, shed.bottom + 190.0)
        step_game(app, 0.35)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("27_story_day2_start.png", story_day2_start))

    # 28 — Сюжет, День 2: урожай в руках (2 растения — предел), идём к ящикам у сарая
    def story_day2_harvest(app, out_dir, fn):
        random.seed(SEED + 202)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 2, "done": [], "completed": [1]}
        app.start_story_day(2)
        d = app.scene
        from game.game.house import bed_rects, shed_rect

        d.done_goals.update({"bucket", "water"})
        d.goal_index = d.goal_order.index("harvest")
        d.watered = set(range(len(bed_rects())))
        d.held_tool = None
        d.held_crops = []
        for i in (0, 1):
            bed = bed_rects()[i]
            d.player_pos.update(float(bed.centerx), float(bed.centery))
            d._interact()
        shed = shed_rect()
        d.player_pos.update(shed.centerx - 40.0, shed.bottom + 360.0)
        step_game(app, 0.35)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("28_story_day2_harvest.png", story_day2_harvest))

    # 29 — Сюжет, День 2: гонка на питбайке — светофор на 5-й секунде и субтитр «ГАЗЯВЫ»
    def story_day2_race(app, out_dir, fn):
        random.seed(SEED + 203)
        reset_to_menu(app)
        app.settings.set("show_subtitles", True)
        app.profile.data["story"] = {"day": 2, "done": [], "completed": [1]}
        app.start_story_day(2)
        d = app.scene

        class _FakeInp:
            def scancode_down(self, sc):
                return False

            def movement_vector(self, bindings):
                return pygame.Vector2(0, 0)

        d.done_goals.update({"bucket", "water", "harvest", "crates", "bike"})
        d.goal_index = d.goal_order.index("race")
        d.bike_available = True
        d.player_pos.update(float(d.bike_pos.x), float(d.bike_pos.y))
        d._interact()  # старт гонки: песня с 00:10.76, обратный отсчёт
        inp = _FakeInp()
        for _ in range(int(5.0 / DT)):  # обратный отсчёт до зелёного светофора
            d._update_race(DT, inp, d._bindings())
        # Зелёный загорелся — катим на восток к первому кольцу: байк в кадре,
        # светофор ещё висит (1.5 с), субтитр «ГАЗЯВЫ» идёт.
        d.bike_vel.update(430.0, 0.0)
        for _ in range(int(0.8 / DT)):
            d._update_race(DT, inp, d._bindings())
        # Прогоняем шаг через app.step: дотикает переход сцены (иначе в кадре
        # останется снимок главного меню) и ещё чуть-чуть подвигает гонку.
        step_game(app, 0.35)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("29_story_day2_race.png", story_day2_race))

    # 30 — Сюжет, День 2: усиленный Сергей ждёт на арене после финиша гонки
    def story_day2_arena(app, out_dir, fn):
        random.seed(SEED + 204)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 2, "done": [], "completed": [1]}
        app.start_story_day(2)
        d = app.scene
        d.done_goals.update({"bucket", "water", "harvest", "crates", "bike", "race"})
        d.goal_index = d.goal_order.index("arena")
        d._set_phase("arena")
        d.sergey_present = True
        d.mounted = False
        d.race_active = False
        d.player_pos.update(float(d.sergey_pos.x), float(d.sergey_pos.y) + 170.0)
        step_game(app, 0.5)  # димас подходит — диалог с Сергеем стартует сам
        if d.dialogue.active:
            d.dialogue.advance()  # допечатать первую реплику целиком
            step_game(app, 0.25)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("30_story_day2_arena_sergey.png", story_day2_arena))

    # 31 — Сюжет, День 1: финал леса — Святой Сахур усилил Сергея, и в последние
    # 2 секунды спрайт трансформируется в СИЛЬНУЮ (боевую) форму.
    def story_day1_ending(app, out_dir, fn):
        random.seed(SEED + 205)
        reset_to_menu(app)
        from game.game.forest_chase import POWER_DUR, ForestChaseScene, trail_pos

        d = ForestChaseScene(app)
        app.set_scene(d)
        d.pos = trail_pos(3000.0)
        d.saint_pos = d.pos + pygame.Vector2(70.0, -125.0)
        d.companion_pos = [d.pos + pygame.Vector2(-165, 70), d.pos + pygame.Vector2(165, 70)]
        d.phase = "power"
        d.power_t = POWER_DUR - 0.9  # последние секунды: колонна гаснет, сильная форма уже видна
        d.camera.center = pygame.Vector2(d.pos)
        d.intro_fade_t = 0.9  # без вуали входа из черноты — кадр сразу светлый
        step_game(app, 0.25)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("31_story_day1_ending.png", story_day1_ending))

    # 32 — Сюжет, День 3: возрождение в реанимации подвала (20 HP, вступительный диалог)
    def story_day3_respawn(app, out_dir, fn):
        random.seed(SEED + 206)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 3, "done": [], "completed": [1, 2]}
        app.start_story_day(3)
        d = app.scene
        sp = d.map["spawn"]
        d.px, d.py = sp["x"] + 0.5, sp["y"] + 0.5
        step_game(app, 0.45)  # триггер входа срабатывает — начинается диалог
        if d.dialog_ctrl.active:
            d.dialog_ctrl.advance()  # допечатать первую реплику целиком
            step_game(app, 0.15)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("32_story_day3_respawn.png", story_day3_respawn))

    # 33 — Сюжет, День 3: длинные коридоры подвала (змейка из реанимации в палаты)
    def story_day3_corridors(app, out_dir, fn):
        random.seed(SEED + 207)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 3, "done": [], "completed": [1, 2]}
        app.start_story_day(3)
        d = app.scene
        d.px, d.py = 30.0, 40.0
        d._snap_camera()
        step_game(app, 0.25)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("33_story_day3_corridors.png", story_day3_corridors))

    # 34 — Сюжет, День 3: лабиринт в центре подвала
    def story_day3_maze(app, out_dir, fn):
        random.seed(SEED + 208)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 3, "done": [], "completed": [1, 2]}
        app.start_story_day(3)
        d = app.scene
        d.px, d.py = 130.0, 98.0
        d._snap_camera()
        step_game(app, 0.25)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("34_story_day3_maze.png", story_day3_maze))

    # 35 — Сюжет, День 3: магазин Алексея Навального в самом конце подвала
    def story_day3_shop(app, out_dir, fn):
        random.seed(SEED + 209)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 3, "done": [], "completed": [1, 2]}
        app.start_story_day(3)
        d = app.scene
        d.coins = 60  # чтобы в магазине было видно, что покупать нечего «в ноль»
        d.px, d.py = 176.0, 99.0
        # Витрину роллим штатно: без этого на кадре были бы пустые «Куплено».
        ensure_shop_offers(loadout_state(app.profile), d.rng)
        d.phase = "shop"
        d.shop_opened = True
        d._snap_camera()
        step_game(app, 0.25)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("35_story_day3_shop.png", story_day3_shop))

    # 36 — Сюжет, День 3: выход из подвала — восточная стена магазина
    def story_day3_exit(app, out_dir, fn):
        random.seed(SEED + 210)
        reset_to_menu(app)
        app.profile.data["story"] = {"day": 3, "done": [], "completed": [1, 2]}
        app.start_story_day(3)
        d = app.scene
        d.px, d.py = 188.0, 91.0
        d._snap_camera()
        step_game(app, 0.25)
        snap(app, out_dir, fn, clear_fx=True)

    shots.append(("36_story_day3_exit.png", story_day3_exit))

    return shots


def main() -> int:
    parser = argparse.ArgumentParser(description="Генерация скриншотов игры для README (без монитора, через SDL dummy).")
    parser.add_argument("--out", type=str, default=str(ROOT / "docs" / "images"), help="Папка назначения (по умолчанию docs/images).")
    parser.add_argument("--only", type=str, default="", help="Фильтр частей имён файлов через запятую (для съёмки только нужных).")
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    only_filter = [x.strip().lower() for x in args.only.split(",") if x.strip()]

    random.seed(SEED)
    pygame.init()
    pygame.display.set_mode((1280, 720))

    from game.app import App

    all_shots = build_shots()
    selected = [(fn, fn_obj) for fn, fn_obj in all_shots if not only_filter or any(f in fn.lower() for f in only_filter)]
    print(f"Съёмка скриншотов «Сергей Боссфайт» -> {out_dir}")
    print(f"Будет снято: {len(selected)} из {len(all_shots)} (драйвер видео: {pygame.display.get_driver()})")

    with tempfile.TemporaryDirectory(prefix="sbf_shots_data_") as tmp_data:
        os.environ["SERGEY_BOSSFIGHT_DATA_DIR"] = tmp_data
        app = App(data_dir=tmp_data, headless=True, initial_scene="menu", log_boot=False)
        app.settings.set("show_fps", False)
        app.settings.set("fps_limit", 60)
        app.music.use_audio_clock = False
        saved = []
        try:
            for fname, fn_obj in selected:
                app.console.is_open = False
                app._shot_notice = ""
                try:
                    fn_obj(app, out_dir, fname)
                    saved.append(fname)
                except Exception as exc:
                    import traceback

                    print(f"  [ERR] {fname}: {type(exc).__name__}: {exc}")
                    traceback.print_exc()
        finally:
            app.quit()
            pygame.quit()

    print(f"Готово: сохранено {len(saved)} из {len(selected)} скриншотов в {out_dir}")
    return 0 if len(saved) == len(selected) else 1


if __name__ == "__main__":
    raise SystemExit(main())
