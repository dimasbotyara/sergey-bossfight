# -*- coding: utf-8 -*-
"""Плеер Mommy ASMR: плейлист, перемотка ±10с, заглушение меню и ачивка «Гунслоп».

Точечные быстрые тесты: движок (game/audio/asmr_player.py), оверлей плеера
и кнопка на вкладке автора в настройках.
"""
from __future__ import annotations

import pygame
import pytest

from game.audio.asmr_player import (
    ASMR_DIR,
    GUNSLOP_STAT_KEY,
    AsmrPlayer,
    list_asmr_tracks,
    track_display_name,
    track_duration,
)
from game.data.achievements import ACHIEVEMENT_MAP, STAT_ACHIEVEMENTS
from game.scenes.settings_menu import AUTHOR_TAB_INDEX, ASMR_CARD_Y, ASMR_CARD_H, WORK_X, WORK_W
from tests.helpers import capture_rendered_texts, click_pos, press_key, step


def _open_player(app):
    """Настройки → вкладка dimasbotyara → карточка плеера. Возвращает (scene, overlay)."""
    scene = app.open_section("settings")
    scene.author_btn.callback()
    assert scene.tab == AUTHOR_TAB_INDEX
    btn = next(b for b in scene.body_buttons if b.id == "author_asmr_player")
    scene.scrollbar.target_y = scene.scrollbar.scroll_y = scene.scrollbar.max_scroll
    scene._apply_scroll()
    click_pos(app, btn.rect.center)
    assert scene.asmr_overlay is not None
    return scene, scene.asmr_overlay


# --- Плейлист и длительности ------------------------------------------------
def test_track_list_and_display_names():
    tracks = list_asmr_tracks()
    assert len(tracks) == 26
    assert all(p.parent == ASMR_DIR and p.suffix == ".opus" for p in tracks)
    assert tracks == sorted(tracks, key=lambda p: p.stem.lower())
    for p in tracks:
        name = track_display_name(p)
        assert name and ".opus" not in name
        assert not name.endswith("]")          # хвостовой Discord-id [123…] срезан
        assert "  " not in name                # двойные пробелы схлопнуты


def test_opus_duration_parser_matches_sound():
    # Парсер гранулы Ogg не декодирует файл и совпадает с реальным Sound с точностью до ~2 с:
    tracks = list_asmr_tracks()
    for p in (tracks[0], tracks[3]):
        parsed = track_duration(p)
        real = pygame.mixer.Sound(str(p)).get_length()
        assert parsed > 0 and abs(parsed - real) < 2.0
    assert track_duration(ASMR_DIR / "нет-такого-файла.opus") == 0.0


# --- Ачивка «Гунслоп» ---------------------------------------------------------
def test_gunslop_achievement_defined(app):
    info = ACHIEVEMENT_MAP["gunslop"]
    assert info["title"] == "Гунслоп"
    assert info["desc"] == "Прослушайте 10м mommy asmr на хотя бы 1% громкости"
    assert info["secret"] is False             # НЕ секретная
    assert info["target"] == 600
    assert info["category"] == "Музыка и дропы"
    assert STAT_ACHIEVEMENTS["gunslop"] == (GUNSLOP_STAT_KEY, None)
    assert GUNSLOP_STAT_KEY in app.profile.data["stats"]
    assert not app.profile.is_unlocked("gunslop")


def test_gunslop_unlocks_at_600_seconds_total(app):
    # Время считается за ВСЕ сессии суммарно: два куска по 300 с открывают ачивку.
    app.profile.add_stat(GUNSLOP_STAT_KEY, 300)
    app.achievements.refresh(silent=False)
    assert not app.profile.is_unlocked("gunslop")
    app.profile.add_stat(GUNSLOP_STAT_KEY, 300)
    app.achievements.refresh(silent=False)
    assert app.profile.is_unlocked("gunslop")


# --- Движок: заглушение меню, перемотка, громкость -----------------------------
def test_menu_music_ducked_and_restored(app):
    step(app, 30)                              # меню-музыка играет, song_time растёт
    assert app.music.current_track == "menu" and app.music.playing
    menu_pos = app.music.song_time
    player = AsmrPlayer(app)
    player.play(0)
    assert app.music.current_track == "asmr"   # канал музыки отдан mommy — меню заглушено
    assert player._menu_backup == pytest.approx(menu_pos)
    player.update(2.0)
    player.stop()
    assert app.music.current_track == "menu" and app.music.playing
    assert app.music.song_time == pytest.approx(menu_pos, abs=0.05)  # вернулась с той же секунды


def test_stop_without_play_keeps_menu_music(app):
    step(app, 5)
    player = AsmrPlayer(app)
    player.stop()                              # плеер открыли и закрыли, не включая mommy
    assert app.music.current_track == "menu" and app.music.playing


def test_menu_music_restored_after_long_playback_past_track_length(app):
    """Меню-трек зациклен, а song_time растёт дальше длины файла (45 с).
    Возврат из mommy не должен пытаться стартовать Sketchbook с секунды
    больше длительности (иначе SDL_mixer молчит и музыка меню пропадает)."""
    step(app, 30)
    assert app.music.current_track == "menu" and app.music.playing
    dur = float(app.music.menu_duration)
    assert dur > 10.0
    app.music.song_time = dur + 17.5           # условно «второй-третий луп» меню
    player = AsmrPlayer(app)
    player.play(0)
    assert app.music.current_track == "asmr"
    player.update(2.0)
    player.stop()
    assert app.music.current_track == "menu" and app.music.playing
    assert 0.0 <= app.music.song_time < dur
    assert app.music.song_time == pytest.approx(17.5, abs=0.2)
    if pygame.mixer.get_init():
        assert pygame.mixer.music.get_busy(), "меню-музыка должна реально играть после возврата"


def test_seek_pm10_and_clamps(app):
    player = AsmrPlayer(app)
    player.play(0)
    player.update(5.0)
    player.seek_by(+10.0)
    assert player.position == pytest.approx(15.0)
    player.seek_by(-10.0)
    assert player.position == pytest.approx(5.0)
    player.seek_by(-100.0)
    assert player.position == 0.0              # не уходит в минус
    player.seek_to(player.duration + 100.0)
    assert player.position == pytest.approx(player.duration - 0.25)  # не дальше конца
    player.pause()
    assert player.paused and app.music.paused
    player.seek_to(3.0)                        # перемотка работает и на паузе
    assert player.position == pytest.approx(3.0) and player.paused
    player.resume()
    assert not player.paused


def test_listen_time_counts_only_audible_volume(app):
    player = AsmrPlayer(app)
    player.play(0)
    # Общая и музыкальная громкости игры на плеер mommy НЕ влияют:
    # при master=0/music=0, но слышимом плеере время идёт:
    app.settings.set("master_volume", 0.0)
    app.settings.set("music_volume", 0.0)
    player.set_volume(0.5)                     # 50% плеера — слышно, время идёт
    player.update(2.0)
    assert app.profile.stat(GUNSLOP_STAT_KEY) == pytest.approx(2.0)
    player.set_volume(0.0)                     # сам плеер выключен — время НЕ идёт
    player.update(3.0)
    assert app.profile.stat(GUNSLOP_STAT_KEY) == pytest.approx(2.0)
    app.settings.set("master_volume", 0.85)
    player.set_volume(0.5)
    player.pause()
    player.update(5.0)                         # на паузе время не идёт
    assert app.profile.stat(GUNSLOP_STAT_KEY) == pytest.approx(2.0)
    player.stop()
    # Прогресс переживает «перезапуск сессии» (сохранён в профиль на диске):
    from game.core.save_manager import ProfileData
    reloaded = ProfileData(path=app.profile.path, autosave=False)
    assert reloaded.stat(GUNSLOP_STAT_KEY) == pytest.approx(2.0, abs=0.01)


def test_asmr_volume_independent_of_master_volume(app):
    # Громкость mommy зависит только от своего ползунка, а не от общих настроек игры:
    player = AsmrPlayer(app)
    player.set_volume(0.4)
    for master, music in ((0.0, 0.0), (0.5, 0.62), (1.0, 1.0)):
        app.settings.set("master_volume", master)
        app.settings.set("music_volume", music)
        assert player.effective_volume() == pytest.approx(0.4)
        assert app.music.effective_music_volume("asmr") == pytest.approx(0.4)


def test_volume_setting_persists(app):
    player = AsmrPlayer(app)
    player.set_volume(0.3)
    assert app.settings.get("asmr_volume") == pytest.approx(0.3)
    assert player.effective_volume() == pytest.approx(0.3)
    from game.core.settings import SettingsManager
    reloaded = SettingsManager(path=app.settings.path, autosave=False)
    assert reloaded.get("asmr_volume") == pytest.approx(0.3)


# --- Оверлей и кнопка в настройках --------------------------------------------
def test_author_tab_card_and_overlay_open_close(app):
    scene, ov = _open_player(app)
    btn = next(b for b in scene.body_buttons if b.id == "author_asmr_player")
    assert btn.base_rect == pygame.Rect(WORK_X, ASMR_CARD_Y, WORK_W, ASMR_CARD_H)
    assert scene.scrollbar.max_scroll > 0      # до карточки докручиваем вниз
    assert scene.scrollbar.scroll_y > 0
    assert btn.rect.bottom <= 696              # после прокрутки карточка целиком видна
    step(app, 20)                              # анимация открытия + кадры плеера
    with capture_rendered_texts() as texts:
        scene.draw(app.canvas)
    assert any("Mommy ASMR плеер" in t for t in texts)
    assert any("Гунслоп" in t for t in texts)
    assert any("−10 сек" in t for t in texts) and any("+10 сек" in t for t in texts)
    press_key(app, pygame.KSCAN_ESCAPE)
    step(app, 3)
    assert scene.asmr_overlay is None          # Esc закрыл плеер
    assert app.music.current_track == "menu"   # музыка меню вернулась


def test_battle_pause_has_no_player(app):
    from game.scenes.settings_menu import SettingsScene
    scene = SettingsScene(app, from_battle=True)
    scene.tab = AUTHOR_TAB_INDEX
    scene._rebuild_body()
    assert all(b.id != "author_asmr_player" for b in scene.body_buttons)


def test_overlay_list_click_seek_and_volume(app):
    scene, ov = _open_player(app)
    step(app, 20)
    # Клик по второй строке плейлиста включает именно её:
    click_pos(app, (ov.list_view.x + 120, ov.list_view.y + 46 + 10))
    step(app, 10)
    p = ov.player
    assert p.playing and p.index == 1
    assert app.music.current_track == "asmr"
    # Кнопка +10 сек:
    click_pos(app, ov.fwd10_btn.rect.center)
    step(app, 3)
    assert p.position >= 10.0
    # Громкость «+» и «−»:
    v0 = p.volume
    click_pos(app, ov.vol_plus_btn.rect.center)
    step(app, 2)
    assert p.volume == pytest.approx(min(1.0, v0 + 0.1))
    click_pos(app, ov.vol_minus_btn.rect.center)
    step(app, 2)
    assert p.volume == pytest.approx(v0)
    # Пауза кнопкой и повтор:
    click_pos(app, ov.play_btn.rect.center)
    step(app, 2)
    assert p.paused
    click_pos(app, ov.repeat_btn.rect.center)
    step(app, 2)
    assert p.repeat
    # Закрытие кнопкой «Назад» досчитывает время и возвращает меню:
    click_pos(app, ov.close_btn.rect.center)
    step(app, 3)
    assert scene.asmr_overlay is None
    assert app.music.current_track == "menu" and app.music.playing


def test_overlay_progress_bar_drag_seeks(app):
    scene, ov = _open_player(app)
    step(app, 20)
    ov.player.play(0)
    step(app, 5)
    rail = ov.progress_rail
    # Зажали ЛКМ на середине полоски — превью; отпустили — перемотка:
    app.input.mouse_pos = (rail.centerx, rail.centery)
    app.input.pressed_mouse = {1}
    app.input.held_mouse = {1}
    step(app, 1)
    assert ov._drag_seek
    app.input.pressed_mouse.discard(1)
    step(app, 2)                               # тянем
    app.input.held_mouse.discard(1)
    step(app, 2)                               # отпустили
    assert not ov._drag_seek
    assert ov.player.position == pytest.approx(ov.player.duration * 0.5, abs=1.0)


def test_menu_music_survives_leaving_settings_with_asmr_playing(app):
    """Регрессия: после прослушивания mommy и выхода из настроек музыка
    главного меню не исчезает (плеер останавливается, меню возвращается)."""
    scene, ov = _open_player(app)
    step(app, 20)
    ov.player.play(0)
    step(app, 60)                               # ~1 с прослушивания mommy
    assert app.music.current_track == "asmr"
    # Выход из настроек с открытым плеером — leave() должен вернуть музыку меню:
    scene.leave()
    assert scene.asmr_overlay is None
    assert app.music.current_track == "menu" and app.music.playing
    if pygame.mixer.get_init():
        assert pygame.mixer.music.get_busy(), "музыка меню реально играет после возврата"
