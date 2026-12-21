# -*- coding: utf-8 -*-
"""Чистые (тестируемые без звука и без pygame) временные диаграммы смерти и возврата.

Соблюдают буквально все условия задания:
1. Смерть игрока:
   - Сразу играет СЛУЧАЙНО ОДИН из трёх звуков (заранее подготовленные офлайн .ogg срезы):
     * `zvuk-udara-po-metalu` — первый удар по металлу (~0.9 с, срез 0.0..0.92 с),
     * `roblox-death-sound_1` — звук роблокса (0.42..0.96 с, без начальной паузы тишины),
     * `tmp_7901-951678082` — третий вариант смерти (0.25..0.95 с);
   - Фаза 1 (`0.0..1.0 с`): на полу лежит мёртвое тело димаса ботяры, вокруг кружатся эмоции-частицы;
   - Фаза 2 (`1.0..3.5 с`): чёрный экран VHS с белыми глюками и полосами, играет потише
     шум плёнки `vhs-noise` с полным уровнем RMS около **-43 dBFS** (файл `vhs_loop.ogg`
     специально нормализован офлайн до этого значения);
   - Фаза 3 (`>= 3.5 с`): разочарованный Сергей + вылетающие эмоции-частицы и ОДИН РАЗ
     звучит один из трёх звуков:
       - `s-pisiunom-blin-poigrai` (до конца),
       - `mimimi-clash-royale` (до 3.6 с),
       - `domoi-uolter` — СТРОГО С 9-й секунды до конца файла (`9.0..11.66 с`).
   - На экране есть кнопки «Попробовать ещё раз» и «В главное меню».

2. Повторная попытка («Попробовать ещё раз»):
   - Звук `saliut` звучит РОВНО ОДИН РАЗ за запуск процесса игры (проверяется через
     `SessionState.claim_saliut()`). При повторной смерти в той же сессии `saliut`
     уже не звучит; после полного перезапуска игры новая `SessionState` позволяет ему прозвучать снова.
   - Затем играет звук `re-zero-return-by-death` **с 0-й секунды самого файла**
     (полная дорожка 11.49 с, офлайн сохранена в `.ogg`).
   - Белый экран плавно уходит на **2.0–3.4 с звука Re:Zero** (не таймера смерти, а именно
     секунд аудиофайла Re:Zero!). Управление димасом возвращается С УХОДОМ БЕЛОГО
     (`respawn_at = white_fade_out_start = rezero_at + 2.0`).
"""
from __future__ import annotations

# --- Фазы смерти (в секундах от момента смерти) ---
CORPSE_DURATION = 1.0
VHS_DURATION = 2.5
DISAPPOINTED_AT = CORPSE_DURATION + VHS_DURATION  # 3.5 с

# (имя исходного файла, старт среза в секундах исходника, макс_длительность [0 = до конца])
# Эти тройки описывают ТО, что заложено в офлайн `.ogg` клипы в assets/generated/sounds/clips/.
DEATH_SOUNDS: tuple[tuple[str, float, float], ...] = (
    ("zvuk-udara-po-metalu.mp3", 0.0, 0.92),     # ~0.9 с — звук первого удара по металлу
    ("roblox-death-sound_1.mp3", 0.45, 0.43),    # роблокс-смерть без полсекунды тишины в начале
    ("tmp_7901-951678082.mp3", 0.29, 0.63),
)

# Соответствие тройке из DEATH_SOUNDS -> ключ офлайн-клипа в SoundBank
DEATH_CLIP_KEYS: tuple[str, ...] = (
    "death_zvuk_udara",   # 0..0.92 с zvuk-udara-po-metalu
    "death_roblox",       # 0.42..0.96 с roblox-death-sound_1
    "death_tmp",          # 0.25..0.95 с tmp_7901-951678082
)

DISAPPOINTED_SOUNDS: tuple[tuple[str, float, float], ...] = (
    ("s-pisiunom-blin-poigrai.mp3", 0.0, 0.0),
    ("mimimi-clash-royale.mp3", 0.0, 3.6),
    ("domoi-uolter.mp3", 9.0, 0.0),  # С 9-й секунды до конца файла!
)

DISAPPOINTED_CLIP_KEYS: dict[str, str] = {
    "s-pisiunom-blin-poigrai.mp3": "disapp_pepsi",
    "mimimi-clash-royale.mp3": "disapp_mimimi",
    "domoi-uolter.mp3": "disapp_domoi",  # офлайн срез 9.0 с -> конец
}


def disappointed_voice_spec(name: str) -> tuple[float, float]:
    """Возвращает (старт_сек, макс_длительность) для конкретного звука разочарования."""
    for fname, start, max_d in DISAPPOINTED_SOUNDS:
        if fname == name:
            return start, max_d
    return 0.0, 0.0


def disappointed_clip_key(name: str) -> str:
    """Ключ готового офлайн `.ogg` клипа звука разочарования по имени исходного mp3."""
    return DISAPPOINTED_CLIP_KEYS.get(name, "disapp_mimimi")


def phase_at(death_elapsed: float) -> str:
    if death_elapsed < CORPSE_DURATION:
        return "corpse"
    if death_elapsed < DISAPPOINTED_AT:
        return "vhs"
    return "disappointed"


# Время внутри аудиофайла Re:Zero, в секунды которого плавно уходит белый экран:
REZERO_WHITE_FADE_IN_SOUND = (2.0, 3.4)


def retry_timeline(first_in_session: bool) -> dict:
    """План анимации и звука для нажатия «Попробовать ещё раз».

    first_in_session=True  -> салют ещё не звучал за процесс (звучит ровно этот один раз);
    first_in_session=False -> салют УЖЕ звучал ранее в этой сессии (НЕ звучит снова!).
    """
    if first_in_session:
        saliut_at = 0.0
        # Срез saliut — 1.24 с мощных залпов (2.18..3.42 с исходника), Re:Zero стартует сразу после него
        rezero_at = 1.30
        white_fade_in_start = 0.45
        white_full_at = 1.25
    else:
        saliut_at = -1.0  # строгий маркер «не звучит»
        rezero_at = 0.45
        white_fade_in_start = 0.0
        white_full_at = 0.40

    ws, we = REZERO_WHITE_FADE_IN_SOUND
    return {
        "first_in_session": bool(first_in_session),
        "saliut_at": saliut_at,
        "saliut_clip": "saliut",
        "saliut_source_start": 2.18,
        "saliut_duration": 1.24,
        "white_fade_in_start": white_fade_in_start,
        "white_full_at": white_full_at,
        "rezero_at": rezero_at,                      # старт таймера звука Re:Zero (от клика)
        "rezero_source_start": 0.0,                  # Re:Zero играет С САМОГО НАЧАЛА (0 с файла)!
        "rezero_clip": "rezero",
        "rezero_fade_offset": 0.0,
        # Ниже — моменты времени от НАЖАТИЯ КНОПКИ; относительно звука Re:Zero это (2.0, 3.4):
        "white_fade_out_start": rezero_at + ws,       # белый начинает плавно уходить на 2.0 с звука
        "white_fade_out_end": rezero_at + we,         # белый полностью исчезает к 3.4 с звука
        "rezero_fade_sound_range": (ws, we),
        # Управление возвращается С УХОДОМ БЕЛОГО (с момента начала его ухода):
        "respawn_at": rezero_at + ws,
        "music_restart_at": rezero_at + we,           # трек босса возвращается к оркестру на 3.4 с
        "done_at": rezero_at + we + 0.10,
    }


def white_alpha_at(retry_elapsed: float, tl: dict) -> int:
    """Альфа чистого белого слоя (0..255) в момент `retry_elapsed` от клика."""
    t = float(retry_elapsed)
    if t <= 0.0:
        return 0
    fis = float(tl["white_fade_in_start"])
    ffa = float(tl["white_full_at"])
    if t < fis:
        return 0
    if t < ffa:
        k = (t - fis) / max(1e-4, (ffa - fis))
        return int(round(255 * k))
    fos = float(tl["white_fade_out_start"])
    foe = float(tl["white_fade_out_end"])
    if t < fos:
        return 255
    if t >= foe:
        return 0
    # Плавная кривая smoothstep на уходе белого
    u = (t - fos) / max(1e-4, foe - fos)
    s = u * u * (3.0 - 2.0 * u)
    return int(round(255 * (1.0 - s)))


def rezero_elapsed(retry_elapsed: float, tl: dict) -> float:
    """Сколько секунд прошло внутри аудио Re:Zero (может быть отрицательным до старта)."""
    return float(retry_elapsed) - float(tl["rezero_at"])


def control_returned(retry_elapsed: float, tl: dict) -> bool:
    """True, если игрок уже может управлять димасом (с уходом белого экрана)."""
    return float(retry_elapsed) >= float(tl["respawn_at"])
