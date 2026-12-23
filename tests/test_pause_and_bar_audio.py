# -*- coding: utf-8 -*-
"""Пауза звуков боя (SFX, мемы, гимн, голос Влада, эхо) при паузе и в баре (шот-рулетке)."""
from __future__ import annotations

import pygame

from game.audio.sound_bank import CH_HYMN, CH_VIDEO
from game.core.config import MODE_FAMSUL


class _SpyChannel:
    def __init__(self, idx: int, busy: bool = False, sound=None) -> None:
        self.idx = idx
        self._busy = busy
        self._sound = sound
        self.paused = False
        self.pause_calls = 0
        self.unpause_calls = 0
        self.stop_calls = 0

    def get_busy(self) -> bool:
        return self._busy

    def get_sound(self):
        return self._sound

    def pause(self) -> None:
        self.paused = True
        self.pause_calls += 1

    def unpause(self) -> None:
        self.paused = False
        self.unpause_calls += 1

    def stop(self) -> None:
        self._busy = False
        self.paused = False
        self.stop_calls += 1

    def play(self, snd, loops: int = 0, maxtime: int = 0) -> None:
        self._sound = snd
        self._busy = True
        self.paused = False

    def set_volume(self, vol: float) -> None:
        pass


def test_sound_bank_pause_and_resume_skips_ui_sounds_and_freezes_echo(app):
    sb = app.sounds
    ui_snd = object()
    sfx_snd = object()
    hymn_ch = _SpyChannel(CH_HYMN, busy=True, sound=object())
    video_ch = _SpyChannel(CH_VIDEO, busy=True, sound=object())
    sfx_ch = _SpyChannel(10, busy=True, sound=sfx_snd)
    ui_ch = _SpyChannel(11, busy=True, sound=ui_snd)

    orig_channels = sb._channels
    orig_available = sb.available
    orig_ui = sb._ui_sounds
    orig_echo_enabled = sb.echo_enabled
    try:
        sb.available = True
        sb._channels = {CH_HYMN: hymn_ch, CH_VIDEO: video_ch, 10: sfx_ch, 11: ui_ch}
        sb._ui_sounds = lambda: {ui_snd}
        sb.echo_enabled = True
        sb._echo_queue = [(0.1, "fire", 0.5)]

        sb.pause_battle_audio()
        # Повторный вызов идемпотентен
        sb.pause_battle_audio()

        assert sb.battle_audio_paused is True
        assert hymn_ch.paused and hymn_ch.pause_calls == 1
        assert video_ch.paused and video_ch.pause_calls == 1
        assert sfx_ch.paused and sfx_ch.pause_calls == 1
        assert not ui_ch.paused and ui_ch.pause_calls == 0

        # Эхо не тикает и не сбрасывается во время паузы
        sb.update(1.0)
        assert len(sb._echo_queue) == 1
        assert abs(sb._echo_queue[0][0] - 0.1) < 1e-6

        # Если канал (например, CH_VIDEO) перезаписан новым звуком внутри бара,
        # при выходе из паузы он НЕ должен повторно сниматься с паузы.
        sb._untrack_paused(video_ch)
        video_ch.play(object())

        sb.resume_battle_audio()
        assert sb.battle_audio_paused is False
        assert not hymn_ch.paused and hymn_ch.unpause_calls == 1
        assert not sfx_ch.paused and sfx_ch.unpause_calls == 1
        assert video_ch.unpause_calls == 0
    finally:
        sb._channels = orig_channels
        sb.available = orig_available
        sb._ui_sounds = orig_ui
        sb.echo_enabled = orig_echo_enabled
        sb._paused_channels.clear()
        sb._battle_audio_paused = False
        sb.clear_echoes()


def test_battle_pause_pauses_and_resumes_sounds(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    app.step(1 / 60)
    assert not b.paused
    assert not app.sounds.battle_audio_paused

    # Пауза по Esc
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    b.update(1 / 60, app.input)
    assert b.paused is True
    assert app.music.paused is True
    assert app.sounds.battle_audio_paused is True

    # Продолжение кнопкой «Продолжить бой»
    b._resume_from_pause()
    assert b.paused is False
    assert app.music.paused is False
    assert app.sounds.battle_audio_paused is False

    # Пауза и снятие по Esc
    app.input.begin_frame()
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    b.update(1 / 60, app.input)
    assert b.paused and app.sounds.battle_audio_paused

    app.input.begin_frame()
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    b.update(1 / 60, app.input)
    assert not b.paused and not app.sounds.battle_audio_paused


def test_bar_roulette_pauses_and_resumes_battle_sounds(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    app.step(1 / 60)
    assert not app.sounds.battle_audio_paused

    # Открываем бар (шот-рулетку): пауза должна включаться сразу в start_roulette()
    ro = b.start_roulette(by_player=True)
    assert ro is not None
    assert app.music.paused is True
    assert app.sounds.battle_audio_paused is True

    # Пока бар открыт — звуки боя остаются на паузе
    app.input.begin_frame()
    b.update(1 / 60, app.input)
    assert app.music.paused is True
    assert app.sounds.battle_audio_paused is True

    # Закрываем бар — музыка и звуки боя возвращаются
    ro.closed = True
    app.input.begin_frame()
    b.update(1 / 60, app.input)
    assert b.roulette is None
    assert app.music.paused is False
    assert app.sounds.battle_audio_paused is False


def test_leave_battle_while_paused_clears_sound_pause(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    b.update(1 / 60, app.input)
    assert app.sounds.battle_audio_paused is True

    app.return_to_main_menu()
    assert app.sounds.battle_audio_paused is False
    assert not app.music.paused


def test_tutorial_pause_pauses_and_resumes_sounds(app):
    tut = app.start_tutorial()
    assert not app.sounds.battle_audio_paused

    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    tut.update(1 / 60, app.input)
    assert tut.paused is True
    assert app.sounds.battle_audio_paused is True

    tut.resume_tutorial()
    assert tut.paused is False
    assert app.sounds.battle_audio_paused is False
