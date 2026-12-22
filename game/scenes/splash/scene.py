# -*- coding: utf-8 -*-
"""Сцена заставки перед главным меню: выбирает вариацию, играет трек и уходит в меню.

Порядок показа — «мешок без повторов»: сначала в случайном порядке все ещё не показанные
вариации (память хранится в профиле), потом круг начинается заново, причём только что
показанная не выпадает два раза подряд. Новые вариации автоматически попадают в очередь.
"""
from __future__ import annotations

import random

import pygame

from game.scenes.splash.art import DURATION, FADE_FROM, NickArt, progress, veil
from game.scenes.splash.chase import ChaseVariant
from game.scenes.splash.crusher import CrusherVariant
from game.scenes.splash.glitch import GlitchVariant
from game.scenes.splash.pixels import PixelsVariant
from game.scenes.splash.symmetry import SymmetryVariant
from game.scenes.splash.typewriter import TypewriterVariant
from game.scenes.splash.zoom import ZoomVariant

SPLASH_VARIANTS = {
    variant.key: variant
    for variant in (CrusherVariant, PixelsVariant, GlitchVariant, ChaseVariant,
                    ZoomVariant, TypewriterVariant, SymmetryVariant)
}
SEEN_KEY = "splash_seen"
LAST_KEY = "splash_last"


def pick_variant(profile, rng: random.Random) -> str:
    """Случайная вариация, по возможности ещё не показанная; выбор сразу сохраняется в профиле."""
    keys = list(SPLASH_VARIANTS)
    stored = profile.data.get(SEEN_KEY)
    seen = [k for k in stored if k in keys] if isinstance(stored, list) else []
    fresh = [k for k in keys if k not in seen]
    if not fresh:                                    # показали все — новый круг
        seen = []
        fresh = [k for k in keys if k != profile.data.get(LAST_KEY)] or keys
    choice = rng.choice(fresh)
    profile.data[SEEN_KEY] = seen + [choice]
    profile.data[LAST_KEY] = choice
    profile.save()
    return choice


class SplashScene:
    name = "splash"
    is_battle = False
    hide_cursor = True

    def __init__(self, app, variant: str | None = None, seed: int | None = None) -> None:
        self.app = app
        rng = random.Random(seed)
        self.variant_key = variant if variant in SPLASH_VARIANTS else pick_variant(app.profile, rng)
        nick = NickArt(app.fonts.get("pixeloid_bold", 9))
        self.variant = SPLASH_VARIANTS[self.variant_key](nick, random.Random(rng.random()), app.fonts)
        self.title = f"Заставка «{self.variant.title}»"
        self.t = 0.0
        self.finished = False
        self._started = False
        self._cues = sorted(self.variant.sound_cues())
        self._next_cue = 0

    def enter(self) -> None:
        pass                    # трек стартует с первым кадром, чтобы картинка и звук начались вместе

    def leave(self) -> None:
        if self.app.music.current_track == "splash":
            self.app.music.stop()

    @staticmethod
    def skip_requested(inp) -> bool:
        """Любая клавиша или кнопка мыши. F11 — это полный экран, а прокрутка колеса не кнопка."""
        if any(key != pygame.K_F11 for key, _scancode, _text in inp.key_presses):
            return True
        return any(button not in (4, 5) for button in inp.pressed_mouse)

    def finish(self) -> None:
        if not self.finished:
            self.finished = True
            self.app.go_main_menu()

    def _clock(self, dt: float) -> float:
        """Время от начала трека: в живой игре подстраивается под реальную позицию аудио."""
        t = self.t + min(max(0.0, float(dt)), 0.1)
        music = self.app.music
        if music.use_audio_clock and music.current_track == "splash" and pygame.mixer.get_init():
            pos = pygame.mixer.music.get_pos() / 1000.0
            drift = pos - t
            # Если звук «завис» и сильно отстал, не ждём его — иначе заставка замерла бы.
            if pos > 0.0 and drift > -0.5:
                t = pos if drift > 0.08 else t + drift * 0.15
        return max(self.t, t)

    def update(self, dt: float, inp) -> None:
        if self.finished:
            return
        if self.skip_requested(inp):
            self.finish()
            return
        if not self._started:
            self._started = True
            self.app.music.start_splash_jingle()
            return
        self.t = self._clock(dt)
        while self._next_cue < len(self._cues) and self._cues[self._next_cue][0] <= self.t:
            _at, key, volume = self._cues[self._next_cue]
            self.app.sounds.play_synth(key, volume=volume)
            self._next_cue += 1
        if self.t >= DURATION:
            self.finish()

    def draw(self, surf: pygame.Surface) -> None:
        self.variant.draw(surf, self.t)
        if not self.variant.own_ending:
            veil(surf, (0, 0, 0), 255 * progress(self.t, FADE_FROM, DURATION - 0.02))
