# -*- coding: utf-8 -*-
"""Процедурный синтез звуков на numpy (без внешних файлов).

Зачем:
- Неутомительные, разнообразные взрывы фугасов, тротила и кассетных бомб:
  сочетание саб-ударного свипа, фильтрованного низкого шума, щелчка и редких
  отзвуков осколков, а не один и тот же громкий писк сто раз подряд.
- Звон стекла и рюмок, пробки, магия, лазеры трёх разных типов (электрический
  голубой, неоновый розовый и чистый голубой луч!), рывки, пузыри и голосовые
  «бупы» для диалогов.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np

SR = 44100


def _env(n: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    a = np.minimum(1.0, t / max(0.001, attack))
    return a * np.exp(-t / max(0.005, decay)).astype(np.float32)


def _lowpass(x: np.ndarray, win: int) -> np.ndarray:
    win = max(2, int(win))
    k = np.ones(win, dtype=np.float32) / float(win)
    return np.convolve(x, k, mode="same").astype(np.float32)


def _highpass(x: np.ndarray, win: int) -> np.ndarray:
    return x - _lowpass(x, win)


def _sweep_phase(f0: float, f1: float, n: int, curve: float = 1.0) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    freqs = f0 * ((f1 / max(1e-3, f0)) ** (t ** curve))
    dt = (max(1, n) - 1) and (1.0 / max(1, n - 1))
    dt = float(n) / SR / max(1, n)
    # простая интеграция частоты методом трапеций — устойчива и гладкая
    inst = f0 + (f1 - f0) * (t ** curve)
    phase = 2.0 * np.pi * np.cumsum(inst) / float(SR)
    return phase.astype(np.float32)


def to_stereo(arr: np.ndarray, volume: float = 1.0) -> np.ndarray:
    arr = np.asarray(arr, dtype=np.float32)
    peak = float(np.max(np.abs(arr))) if arr.size else 0.0
    if peak > 1.0:
        arr = arr / peak
    out = arr * float(volume)
    if out.ndim == 1:
        out = np.column_stack((out, out))
    return np.clip(out * 32767.0, -32768, 32767).astype(np.int16)


# ---------------------------------------------------------------------------
# Взрывы (несколько сидов и типов)
# ---------------------------------------------------------------------------
def make_explosion(seed: int = 0, kind: str = "frag", duration: float | None = None) -> np.ndarray:
    rng = np.random.default_rng(seed * 7919 + hash(kind) % 10007)
    if duration is None:
        duration = {"frag": 1.55, "tnt": 1.95, "cluster": 1.25, "phosphor": 1.8, "mega": 2.7, "pop": 0.42}.get(kind, 1.6)
    n = int(SR * duration)
    t = np.arange(n, dtype=np.float32) / SR

    # 1. Басовый удар (свип частоты вниз)
    f_start = {"frag": 95, "tnt": 75, "mega": 62, "pop": 140}.get(kind, 90) * rng.uniform(0.9, 1.12)
    f_end = 24.0 if kind != "pop" else 58.0
    phase = _sweep_phase(f_start, f_end, n, curve=0.42)
    sub = np.sin(phase) * np.exp(-t * (2.4 if kind != "pop" else 12.0)) * 0.95

    # 2. Громкий короткий щелчок разрыва
    noise = rng.standard_normal(n).astype(np.float32)
    crack = noise * np.exp(-t * (55.0 if kind != "pop" else 90.0)) * 0.75

    # 3. Тело взрыва — средне-низкий грохот (средняя оконная фильтрация)
    body = _lowpass(noise, int(SR * rng.uniform(0.0025, 0.0055))) * 4.0
    body *= np.exp(-t / (0.28 if kind != "mega" else 0.5))

    # 4. Долгий гулкий хвост (очень низкий шум)
    rumble = _lowpass(noise, int(SR * 0.016)) * 7.0
    rumble *= np.exp(-t / (duration * 0.38)) * 0.55

    mix = sub + crack * 0.55 + body * 0.55 + rumble

    # 5. Характер типа бомбы
    if kind == "cluster":
        # серия вторичных разрывов и металлический звон
        for k in range(5):
            off = rng.uniform(0.12, duration * 0.72)
            i0 = int(off * SR)
            m = min(n - i0, int(0.28 * SR))
            if m <= 20:
                continue
            tt = np.arange(m, dtype=np.float32) / SR
            burst = _lowpass(rng.standard_normal(m), 22) * 5 * np.exp(-tt * 18)
            ping = np.sin(2 * np.pi * rng.uniform(1200, 2200) * tt) * np.exp(-tt * 22) * 0.2
            mix[i0:i0 + m] += burst + ping
    elif kind == "phosphor":
        # шипящий горящий фосфор (ровный высокий фоновый шум, не пищит)
        sizzle = _highpass(noise, 14) * 0.12 * np.exp(-t / 1.1)
        mix += sizzle
    elif kind in ("tnt", "mega"):
        # отражение от стен барной арены — мягкие эхо-отскоки
        for delay, gain in ((0.19, 0.28), (0.36, 0.16)):
            d = int(delay * SR)
            mix[d:] += mix[:-d] * gain

    # Лёгкое случайное стерео-разнесение через микро-задержку каналов
    shift = int(rng.uniform(-12, 12))
    left = mix
    right = np.roll(mix, shift) * rng.uniform(0.9, 1.02)
    stereo = np.column_stack((left, right)).astype(np.float32)
    # Нормализация огибающей и мягкий лимитер tanh — никогда не хрустит и не бьёт по ушам
    stereo = stereo / (float(np.percentile(np.abs(stereo), 99.2)) + 1e-6)
    stereo = np.tanh(stereo * 1.35) * 0.86
    fade_in = min(n, int(0.004 * SR))
    stereo[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)[:, None]
    tail = int(min(n, 0.12 * SR))
    stereo[-tail:] *= np.linspace(1, 0, tail, dtype=np.float32)[:, None]
    return np.clip(stereo * 32767, -32768, 32767).astype(np.int16)


# ---------------------------------------------------------------------------
# Лазеры трёх видов (по описанию игрока!)
# ---------------------------------------------------------------------------
def make_laser_beam(style: str = "blue_electric", duration: float = 0.75, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(1000 + seed)
    n = int(SR * duration)
    t = np.arange(n, dtype=np.float32) / SR
    if style == "blue_electric":
        # электрический голубой: треск FM и искрящие импульсы
        mod = np.sin(2 * np.pi * (145 + 55 * np.sin(2 * np.pi * 21 * t)) * t)
        buzz = np.sign(mod) * 0.18 + np.sin(2 * np.pi * 290 * t + 3 * np.sin(2 * np.pi * 73 * t)) * 0.35
        arcs = (rng.random(n) > 0.994).astype(np.float32) * rng.standard_normal(n) * 0.6
        crackle = _highpass(arcs, 8) + _highpass(rng.standard_normal(n), 32) * 0.04
        sig = buzz * (0.7 + 0.3 * np.sin(2 * np.pi * 13 * t)) + crackle
    elif style == "pink":
        # розовый: мягкий тёплый неоновый гул с вибрато и высоким блеском
        vib = np.sin(2 * np.pi * 7 * t) * 4
        ph1 = 2 * np.pi * np.cumsum(260 + vib) / SR
        ph2 = 2 * np.pi * np.cumsum(390 + vib * 1.3) / SR
        sig = np.sin(ph1) * 0.42 + np.sin(ph2) * 0.25 + np.sin(ph1 * 2.0) * 0.12
    else:
        # blue_plain: «просто голубые лучи» — чистый плавный луч без электричества
        ph = 2 * np.pi * np.cumsum(196 + np.full(n, np.sin(2 * np.pi * 3.5 * t)) * 1.5) / SR
        sig = np.sin(ph) * 0.5 + np.sin(ph * 1.5) * 0.18 + np.sin(ph * 2) * 0.08
    a = np.minimum(1.0, t / 0.04)
    fade_tail = np.minimum(1.0, (duration - t) / 0.08)
    sig = sig * a * np.clip(fade_tail, 0, 1)
    return to_stereo(sig, 0.52)


# ---------------------------------------------------------------------------
# Мелкие игровые звуки
# ---------------------------------------------------------------------------
def make_tone_blip(freq0: float, freq1: float, dur: float, volume: float = 0.35, wave: str = "sine") -> np.ndarray:
    n = max(32, int(SR * dur))
    t = np.arange(n, dtype=np.float32) / SR
    ph = _sweep_phase(freq0, freq1, n, curve=0.8)
    if wave == "square_soft":
        sig = np.tanh(2.2 * (np.sin(ph) + 0.35 * np.sin(ph * 3))) * 0.6
    elif wave == "triangle":
        sig = (2 / np.pi) * np.arcsin(np.sin(ph))
    else:
        sig = np.sin(ph) + 0.18 * np.sin(ph * 2.01)
    env = np.minimum(1.0, t / 0.006) * np.exp(-t / max(0.012, dur * 0.36))
    tail = min(n, int(0.02 * SR))
    env[-tail:] *= np.linspace(1, 0, tail, dtype=np.float32)
    return to_stereo(sig * env, volume)


def make_ui(kind: str = "click") -> np.ndarray:
    if kind == "hover":
        return make_tone_blip(880, 1080, 0.04, 0.13, "sine")
    if kind == "click":
        a = make_tone_blip(620, 880, 0.09, 0.3, "triangle")
        return a
    if kind == "back":
        return make_tone_blip(540, 320, 0.12, 0.28, "triangle")
    if kind == "toggle":
        return make_tone_blip(760, 1250, 0.075, 0.25, "sine")
    if kind == "tab":
        return make_tone_blip(500, 700, 0.055, 0.2, "sine")
    if kind == "error":
        return make_tone_blip(240, 130, 0.2, 0.3, "square_soft")
    return make_tone_blip(660, 920, 0.09, 0.25)


def make_player_shot(kind: str = "mana", seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if kind == "heart":
        return make_tone_blip(rng.uniform(850, 980), rng.uniform(1250, 1450), 0.13, 0.34, "triangle")
    n = int(0.12 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = rng.uniform(760, 880)
    ph = 2 * np.pi * np.cumsum(np.linspace(f * 1.5, f * 0.48, n)) / SR
    sig = (np.sin(ph) * 0.7 + np.sin(ph * 1.5) * 0.25) * np.exp(-t * 26)
    return to_stereo(sig, 0.32)


def make_slash() -> np.ndarray:
    n = int(0.24 * SR)
    rng = np.random.default_rng(42)
    t = np.arange(n, dtype=np.float32) / SR
    whoosh = _lowpass(rng.standard_normal(n), 18) * 4.5 * np.sin(np.pi * np.minimum(1, t / 0.24)) ** 2
    ring = np.sin(2 * np.pi * np.linspace(1100, 420, n) * t) * np.exp(-t * 20) * 0.2
    return to_stereo(whoosh + ring, 0.55)


def make_dash() -> np.ndarray:
    n = int(0.21 * SR)
    rng = np.random.default_rng(99)
    t = np.arange(n, dtype=np.float32) / SR
    air = _lowpass(rng.standard_normal(n), 32) * 6 * np.exp(-((t - 0.05) / 0.045) ** 2)
    sub = np.sin(2 * np.pi * np.linspace(150, 50, n) * t) * np.exp(-t * 22) * 0.45
    return to_stereo(air + sub, 0.6)


def make_hit_mana(crit: bool = False) -> np.ndarray:
    dur = 0.14 if crit else 0.1
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    base = np.sin(2 * np.pi * np.linspace(340 if crit else 230, 95, n) * t) * np.exp(-t * 34)
    bell = np.sin(2 * np.pi * (1320 if crit else 880) * t) * np.exp(-t * 42) * 0.3
    return to_stereo(base + bell, 0.4)


def make_glass_clink(seed: int = 1, shatter: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    dur = 0.42 if not shatter else 0.7
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros(n, dtype=np.float32)
    for _ in range(6 if not shatter else 14):
        f = rng.uniform(1900, 6500)
        delay = 0.0 if not shatter else rng.uniform(0, 0.22)
        tt = np.maximum(0, t - delay)
        active = (t >= delay).astype(np.float32)
        out += np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(12, 32)) * rng.uniform(0.08, 0.2) * active
    noise = rng.standard_normal(n).astype(np.float32)
    out += _highpass(noise, 10) * 0.18 * np.exp(-t * (20 if shatter else 70))
    out = out * np.minimum(1, t / 0.002)
    return to_stereo(out, 0.55)


def make_cork() -> np.ndarray:
    n = int(0.18 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    pop = np.sin(2 * np.pi * np.linspace(320, 95, n) * t) * np.exp(-t * 38)
    air = _highpass(np.random.default_rng(7).standard_normal(n), 12) * 0.12 * np.exp(-t * 50)
    return to_stereo(pop + air, 0.6)


def make_potion() -> np.ndarray:
    sr = SR
    out = np.zeros(int(sr * 0.38), dtype=np.float32)
    for i, f in enumerate((420, 560, 710, 920)):
        i0 = int(i * 0.055 * sr)
        m = int(0.12 * sr)
        tt = np.arange(m) / sr
        s = np.sin(2 * np.pi * (f + 90 * tt) * tt) * np.exp(-tt * 30) * 0.28
        out[i0:i0 + m] += s[:max(0, min(m, len(out) - i0))]
    return to_stereo(out, 0.5)


def make_shield(breaking: bool = False) -> np.ndarray:
    n = int((0.32 if breaking else 0.45) * SR)
    t = np.arange(n, dtype=np.float32) / SR
    if breaking:
        ph = 2 * np.pi * np.linspace(880, 180, n) * t
        s = (np.sin(ph) * 0.5 + np.random.default_rng(12).standard_normal(n) * 0.15) * np.exp(-t * 12)
    else:
        ph = 2 * np.pi * np.cumsum(np.linspace(260, 640, n)) / SR
        s = (np.sin(ph) + 0.25 * np.sin(ph * 2)) * np.exp(-t * 5)
    return to_stereo(s, 0.42)


def make_teleport() -> np.ndarray:
    n = int(0.32 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ph = _sweep_phase(1600, 210, n)
    s = (np.sin(ph) * 0.55 + np.sin(ph * 1.49) * 0.2) * np.exp(-t * 11)
    return to_stereo(s, 0.45)


def make_sonic_boom() -> np.ndarray:
    # Хлопок преодоления звукового барьера — для перехвата Сергея!
    n = int(0.5 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(777)
    boom = np.sin(2 * np.pi * np.linspace(120, 28, n) * t) * np.exp(-t * 14) * 0.9
    snap = _lowpass(rng.standard_normal(n), 9) * 7 * np.exp(-t * 65)
    rush = _lowpass(rng.standard_normal(n), 60) * 4 * np.exp(-t * 8) * 0.4
    sig = np.tanh((boom + snap + rush) * 1.4) * 0.85
    return to_stereo(sig, 0.9)


def make_achievement() -> np.ndarray:
    out = np.zeros(int(SR * 0.95), dtype=np.float32)
    notes = [523.25, 659.25, 783.99, 1046.5]
    for i, f in enumerate(notes):
        i0 = int(i * 0.09 * SR)
        m = int(0.38 * SR)
        tt = np.arange(m, dtype=np.float32) / SR
        note = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 8) * 0.25
        end = min(len(out), i0 + m)
        out[i0:end] += note[:end - i0]
    return to_stereo(out, 0.6)


def make_hurt() -> np.ndarray:
    n = int(0.2 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    thump = np.sin(2 * np.pi * np.linspace(190, 55, n) * t) * np.exp(-t * 24)
    hit = _lowpass(np.random.default_rng(4).standard_normal(n), 16) * 3 * np.exp(-t * 45)
    return to_stereo(thump + hit * 0.3, 0.58)


def make_thud() -> np.ndarray:
    """Тупой стук: буква шлёпается на бумагу (заставка «Печатная машинка»)."""
    n = int(0.28 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    body = np.sin(_sweep_phase(165.0, 48.0, n, curve=0.35)) * np.exp(-t * 19)
    knock = np.sin(2 * np.pi * 210.0 * t) * np.exp(-t * 55) * 0.45
    slap = _lowpass(np.random.default_rng(12).standard_normal(n).astype(np.float32), 28) * np.exp(-t * 90) * 2.2
    sig = np.tanh(1.5 * (body + knock + slap)).astype(np.float32)
    ramp = int(0.002 * SR)
    sig[:ramp] *= np.linspace(0.0, 1.0, ramp, dtype=np.float32)
    return to_stereo(sig, 0.9)


def make_voice_blip(pitch: float = 300.0, variant: int = 0) -> np.ndarray:
    """Коротенький мультяшный буп для печатающегося диалога (очень тихий!)."""
    f = pitch * (1.0 + 0.07 * variant)
    dur = 0.036
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.25 * np.exp(-t * 50))) / SR
    sig = np.tanh(1.6 * (np.sin(ph) + 0.3 * np.sin(ph * 2))) * np.exp(-t * 55)
    return to_stereo(sig, 0.12)
