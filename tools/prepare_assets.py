#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОФЛАЙН подготовка аудио и видео для игры «Сергей Ведешкин — босс».

Запуск ТОЛЬКО через `.venv/bin/python tools/prepare_assets.py` (Pillow / numpy /
imageio-ffmpeg разрешены ТОЛЬКО на этапе подготовки — игра сама их не импортирует и не запускает!).

Что делает:
1. Все `.mp3` и `.m4a` из `assets/memes/` -> `assets/generated/audio/memes/<stem>.ogg`
   с нормализацией до RMS ~ -18 dBFS и soft limiter (без картинок cover-art `-vn -map 0:a:0`, libvorbis).
   Исключения (громче общего уровня / с обрезкой тишины) — таблица `MEME_SPECS` (сейчас `хомяк`).
2. Специальные срезы звуков по ТЗ смерти/победы/Re:Zero/VHS/гимна авианалёта/ракеты ->
   `assets/generated/audio/clips/*.ogg` (см. таблицу `CLIPS_SPEC` ниже). Файл `vhs_loop.ogg`
   нормализуется ровно до -43 dBFS; `rezero.ogg` идёт с 0-й секунды файла.
3. Музыка:
   - `assets/drunk-woman/DEMON'S-SHOT.mp3` -> `assets/generated/audio/music/demons_shot.ogg`
     (полная длительность 255.28 с, без cover-art, для точного `music.play(start=...)` по дропам);
   - `assets/fireflies_all_over_the_sky.wav` (37 МБ!) -> `assets/generated/audio/music/fireflies.ogg`
     (~2 МБ OGG — игра не молотит гигабайты PCM при загрузке).
   - Фоновая тема меню `Sketchbook 2024-08-01_EXTENDED.ogg` уже в формате `.ogg` — игра берёт её напрямую из `assets/mainmenu/`.
4. Синтезированные эффекты из `game.audio.synth` -> заранее отрисованные `.ogg` файлы в
   `assets/generated/audio/synth/` (чтобы в рантайме звуки грузились за миллисекунды через `Sound` на `Channel`).
5. Все 26 видео -> покадровые потоки готовых JPEG кадров (`assets/generated/videos/frames/<vid>.bin`,
   12 fps, высота 384 px и JPEG `q:v 3`; размер кадра и смещения/длины каждого кадра
   записаны в `manifest.json`)
   + аудиодорожки в `.ogg` (`assets/generated/videos/audio/<vid>.ogg`) для видео, у которых звук ЕСТЬ.
   `homelander-laugh.mp4` строго `audio: null` (в рантайме играет без звука). `friend-vlad/z.mp4`
   помечен `loud: true` и закодирован в `.ogg` БЕЗ убавления громкости — он задуман очень громким.

Оригиналы в `assets/` НЕ удаляются и НЕ перезаписываются.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import io
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Единый источник правды по голосовым фразам Сергея: ключи клипов, файлы
# `assets/sergey/*.mp3` и срезы (например «ловушка» — 5 с) живут в игре,
# а не дублируются здесь второй таблицей.
from game.game.sergey_voice import SERGEY_VOICE_SPECS  # noqa: E402

OUT = ROOT / "assets" / "generated"
OUT_AUDIO = OUT / "audio"
OUT_MEMES = OUT_AUDIO / "memes"
OUT_CLIPS = OUT_AUDIO / "clips"
OUT_MUSIC = OUT_AUDIO / "music"
OUT_SYNTH = OUT_AUDIO / "synth"
OUT_VIDEO = OUT / "videos"
OUT_VFRAMES = OUT_VIDEO / "frames"
OUT_VAUDIO = OUT_VIDEO / "audio"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def _run(cmd: list[str], input_bytes: bytes | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, input=input_bytes, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        tail = r.stderr.decode("utf-8", "replace")[-900:]
        raise RuntimeError(f"ffmpeg failed (code {r.returncode}):\n{' '.join(cmd[:10])}\n{tail}")
    return r


def decode_pcm_mono(path_or_bytes, sr: int = 8000, seek: float | None = None, duration: float | None = None) -> np.ndarray:
    """Возвращает mono float32 PCM в [-1, 1] среза (через точный аудиофильтр atrim)."""
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-vn"]
    is_file = not isinstance(path_or_bytes, (bytes, bytearray))
    af: list[str] = []
    if seek is not None or (duration is not None and duration > 0):
        st = float(seek or 0.0)
        en = (st + float(duration)) if (duration is not None and duration > 0) else (st + 36000.0)
        af.append(f"atrim=start={st:.5f}:end={en:.5f},asetpts=PTS-STARTPTS")
    if is_file:
        cmd += ["-i", str(path_or_bytes)]
    else:
        cmd += ["-f", "ogg", "-i", "pipe:0"]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-f", "s16le", "pipe:1"]
    r = subprocess.run(cmd, input=None if is_file else bytes(path_or_bytes), capture_output=True, timeout=180)
    if r.returncode != 0:
        return np.zeros(1, dtype=np.float32)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def rms_db(arr: np.ndarray) -> float:
    if arr.size == 0:
        return -80.0
    val = float(np.sqrt(np.mean(arr.astype(np.float64) ** 2) + 1e-12))
    return 20.0 * math.log10(max(val, 1e-6))


def encode_ogg(
    src: Path | None,
    dst: Path,
    *,
    target_db: float | None = -18.0,
    start: float = 0.0,
    duration: float = 0.0,
    fade_out: float = 0.0,
    volume: float | None = None,
    keep_volume_exact: bool = False,
    q: str = "3",
) -> dict:
    """Кодирует в `.ogg` (libvorbis, без cover art `-vn -map 0:a:0`) с срезом через `atrim`.

    Срез делается внутри `-af` (`atrim` + `asetpts=PTS-STARTPTS`) — это даёт покадрово точную
    секунду начала (например строго 9.0 с у `domoi`) без сюрпризов MP3-таймстампов.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    clip_af: list[str] = []
    if start > 0.0 or duration > 0.0:
        st = float(start)
        en = (st + float(duration)) if duration > 0.0 else (st + 36000.0)
        clip_af.append(f"atrim=start={st:.5f}:end={en:.5f},asetpts=PTS-STARTPTS")

    norm_af: list[str] = []
    if not keep_volume_exact and volume is None:
        pcm = decode_pcm_mono(src, sr=8000, seek=start if (start > 0 or duration > 0) else None, duration=duration if duration > 0 else None)
        measured_db = rms_db(pcm)
        gain_db = (target_db if target_db is not None else -18.0) - measured_db
        gain_db = max(-45.0, min(48.0, gain_db))
        norm_af.append(f"volume={gain_db:.3f}dB")
        norm_af.append("alimiter=limit=0.93:level=false:attack=3:release=60")
    elif volume is not None:
        norm_af.append(f"volume={max(0.0, float(volume)):.4f}")

    fade_af: list[str] = []
    real_dur = duration
    if real_dur <= 0.0:
        full_pcm = decode_pcm_mono(src, sr=8000)
        real_dur = max(0.05, float(full_pcm.size) / 8000.0 - float(start))
    if fade_out > 0.0:
        st = max(0.0, real_dur - fade_out)
        fade_af.append(f"afade=t=out:st={st:.3f}:d={fade_out:.3f}")

    def run_pass(gain_bonus: float) -> None:
        af_all = list(clip_af)
        if gain_bonus != 0.0:
            af_all.append(f"volume={gain_bonus:.3f}dB")
        af_all += norm_af + fade_af
        cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn", "-map", "0:a:0"]
        if af_all:
            cmd += ["-af", ",".join(af_all)]
        cmd += ["-ar", "44100", "-ac", "2", "-c:a", "libvorbis", "-q:a", q, str(dst)]
        _run(cmd)

    run_pass(0.0)
    out_pcm = decode_pcm_mono(dst, sr=8000)
    real_db = rms_db(out_pcm)
    dur = float(out_pcm.size) / 8000.0

    # Точный добивающий проход по факту готового `.ogg` (например чтобы vhs_loop был ровно -43.0 dBFS)
    if not keep_volume_exact and target_db is not None and abs(real_db - target_db) > 0.5:
        run_pass(target_db - real_db)
        out_pcm = decode_pcm_mono(dst, sr=8000)
        real_db = rms_db(out_pcm)
        dur = float(out_pcm.size) / 8000.0

    return {"rms_db": round(real_db, 2), "duration": round(dur, 3), "bytes": dst.stat().st_size}


# ---------------------------------------------------------------------------
# 1. Все мемы из assets/memes/ -> .ogg
# ---------------------------------------------------------------------------
# Мемы, которым мало общего -18 dBFS (в игре они тонут под остальными звуками).
# `target_db` — целевой RMS готового `.ogg`, `trim_silence` — срезать пустой хвост,
# чтобы клик звучал сразу и целиком (иначе тишина «разбавляет» нормализацию).
MEME_SPECS: dict[str, dict] = {
    # Хомяк (шанс-мем на клик по Сергею в главном меню) — просили сделать громче:
    # -13 dBFS вместо -18 dBFS (~+5 дБ) и без 1.3 с тишины в конце.
    "хомяк": {"target_db": -13.0, "trim_silence": True},
}


def process_memes() -> list[dict]:
    OUT_MEMES.mkdir(parents=True, exist_ok=True)
    # `.m4a` (AAC) — тоже мемы: игра грузит только готовые `.ogg`, поэтому конвертируем и их.
    files = sorted(
        [p for ext in ("*.mp3", "*.m4a") for p in (ROOT / "assets" / "memes").glob(ext)],
        key=lambda p: p.name.lower(),
    )
    print(f"[audio/memes] Нормализуем {len(files)} мемов в .ogg (~ -18 dBFS, "
          f"громче: {', '.join(sorted(MEME_SPECS)) or '—'})...")

    def work(p: Path) -> dict:
        dst = OUT_MEMES / f"{p.stem}.ogg"
        spec = MEME_SPECS.get(p.stem, {})
        src = p
        tmpdir: tempfile.TemporaryDirectory | None = None
        try:
            if spec.get("trim_silence"):
                # Срезаем тишину ДО замера громкости: иначе тихий хвост «разбавляет»
                # средний RMS и нормализация делает клип тише, чем нужно.
                tmpdir = tempfile.TemporaryDirectory(prefix="meme_trim_")
                src = Path(tmpdir.name) / f"{p.stem}.wav"
                _run([
                    FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(p),
                    "-vn", "-map", "0:a:0",
                    "-af", "silenceremove=stop_periods=-1:stop_duration=0.25:stop_threshold=-42dB",
                    "-ar", "44100", "-ac", "2", str(src),
                ])
            info = encode_ogg(src, dst, target_db=float(spec.get("target_db", -18.0)), q="3")
        finally:
            if tmpdir is not None:
                tmpdir.cleanup()
        return {"stem": p.stem, "source_name": p.name, "file": f"memes/{dst.name}", **info}

    results: list[dict] = []
    with futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(work, p): p for p in files}
        for i, fut in enumerate(futures.as_completed(futs), 1):
            info = fut.result()
            results.append(info)
            if i % 20 == 0 or i == len(files):
                print(f"  ... {i}/{len(files)} мемов готово")
    results.sort(key=lambda d: d["stem"].lower())
    return results


# ---------------------------------------------------------------------------
# 2. Специальные срезы под таймлайн смерти / Retry / геймплей
# ---------------------------------------------------------------------------
# (ключ, исходник mp3 в assets/memes или assets/sergey (glob-паттерн), старт_сек, длительность_сек (0=до конца),
#  целевой RMS dBFS (None = не нормализовать), fade_out_sec, extra_kwargs)
CLIPS_SPEC = [
    ("death_zvuk_udara", "zvuk-udara-po-metalu.mp3", 0.0, 0.92, -18.0, 0.07),
    ("death_roblox", "roblox-death-sound_1.mp3", 0.45, 0.43, -18.0, 0.04),
    ("death_tmp", "tmp_7901-951678082.mp3", 0.29, 0.63, -18.0, 0.05),
    ("disapp_pepsi", "s-pisiunom-blin-poigrai.mp3", 0.0, 0.0, -18.0, 0.0),
    ("disapp_mimimi", "mimimi-clash-royale.mp3", 0.0, 3.6, -18.0, 0.22),
    ("disapp_domoi", "domoi-uolter.mp3", 9.0, 0.0, -18.0, 0.08),  # С 9-й секунды до конца!
    ("vhs_loop", "vhs-noise.mp3", 0.0, 8.0, -43.0, 0.0),           # Ровно -43 dBFS!
    ("saliut", "saliut-eblany-batia-doma-billy-butcher-i-the-boys.mp3", 2.18, 1.24, -17.0, 0.12),
    ("rezero", "re-zero-return-by-death_aevTUGH.mp3", 0.0, 0.0, -20.0, 0.0),  # С 0-й секунды!
    ("air_raid_hymn", "zvuki-demokratii.mp3", 0.0, 0.0, -18.0, 0.2),
    ("rocket_siren", "k-vam-letit-raketa-a-train-bez-nachalo.mp3", 0.0, 0.0, -18.0, 0.08),
    # Голосовые фразы Сергея лежат отдельно от мемов в assets/sergey/*.mp3 и
    # добавляются ниже из SERGEY_VOICE_SPECS (включая sergey_stun): все целиком
    # с 0-й секунды, RMS -18 dBFS, fade-out 0.08 с; у «ловушки» срез 5.0 с в спеке.
]

CLIPS_SPEC += [
    (spec.key, spec.filename, 0.0, float(spec.max_duration or 0.0), -18.0, 0.08)
    for spec in SERGEY_VOICE_SPECS
]


def process_clips() -> dict[str, dict]:
    OUT_CLIPS.mkdir(parents=True, exist_ok=True)
    out: dict[str, dict] = {}
    for key, pat, st, dur, tdb, fo in CLIPS_SPEC:
        # Отдельные голоса боссов живут не в общем мем-паке: все sergey_*-клипы
        # (стан и голосовые фразы атак) однозначно берём из assets/sergey/,
        # а остальные клипы ищем как раньше в assets/memes/.
        source_dir = ROOT / "assets" / ("sergey" if key.startswith("sergey_") else "memes")
        found = list(source_dir.glob(pat))
        if not found:
            raise FileNotFoundError(f"Не найден исходник для клипа {key}: {pat}")
        src = found[0]
        dst = OUT_CLIPS / f"{key}.ogg"
        info = encode_ogg(src, dst, target_db=tdb, start=st, duration=dur, fade_out=fo, q="3")
        out[key] = {"file": f"clips/{key}.ogg", "source": src.name, "source_start": st, **info}
        print(f"  [clip] {key:<16} start={st:<5} dur={info['duration']:<6}s rms={info['rms_db']:<6} dBFS")
    return out


# ---------------------------------------------------------------------------
# 3. Музыка (DEMON'S-SHOT и «Светлячки в небе») -> .ogg
# ---------------------------------------------------------------------------
def process_music() -> dict:
    OUT_MUSIC.mkdir(parents=True, exist_ok=True)
    demons_src = ROOT / "assets" / "drunk-woman" / "DEMON'S-SHOT.mp3"
    demons_dst = OUT_MUSIC / "demons_shot.ogg"
    if not demons_dst.exists() or demons_dst.stat().st_size < 100_000:
        _run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(demons_src),
            "-vn", "-map", "0:a:0", "-c:a", "libvorbis", "-q:a", "4", "-ar", "44100", "-ac", "2",
            str(demons_dst),
        ], timeout=600)
    demons_pcm = decode_pcm_mono(demons_dst, sr=8000)
    demons_dur = round(demons_pcm.size / 8000.0, 3)
    print(f"  [music] demons_shot.ogg: {demons_dur} s (исходник 255.28 s), {demons_dst.stat().st_size // 1024} KB, "
          f"RMS {rms_db(demons_pcm):.1f} dBFS")

    ff_src = ROOT / "assets" / "fireflies_all_over_the_sky.wav"
    ff_dst = OUT_MUSIC / "fireflies.ogg"
    if ff_src.exists() and (not ff_dst.exists() or ff_dst.stat().st_size < 100_000):
        _run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(ff_src),
            "-vn", "-map", "0:a:0", "-c:a", "libvorbis", "-q:a", "4", "-ar", "44100",
            str(ff_dst),
        ], timeout=600)
    fireflies_dur = round(decode_pcm_mono(ff_dst, sr=8000).size / 8000.0, 2) if ff_dst.exists() else 0.0
    print(f"  [music] fireflies.ogg: {fireflies_dur} s (из 37 MB WAV -> {ff_dst.stat().st_size // 1024} KB)")

    return {
        "demons_shot": "music/demons_shot.ogg",
        "demons_shot_duration": demons_dur,
        "fireflies": "music/fireflies.ogg",
        "fireflies_duration": fireflies_dur,
        # Sketchbook уже в OGG — оригинальный файл в assets/mainmenu/ (не копируем 2.6 MB повторно):
        "menu_sketchbook_original": "assets/mainmenu/Sketchbook 2024-08-01_EXTENDED.ogg",
    }


# ---------------------------------------------------------------------------
# 4. Синтезированные звуковые эффекты -> заранее отрисованные .ogg
# ---------------------------------------------------------------------------
def _synth_table() -> dict[str, callable]:
    import synth_sources as sy

    table: dict[str, callable] = {
        "expl_frag": lambda: sy.make_explosion(11, "frag"),
        "expl_tnt": lambda: sy.make_explosion(22, "tnt"),
        "expl_cluster": lambda: sy.make_explosion(33, "cluster"),
        "expl_phosphor": lambda: sy.make_explosion(44, "phosphor"),
        "expl_mega": lambda: sy.make_explosion(55, "mega"),
        "expl_pop": lambda: sy.make_explosion(66, "pop"),
        "laser_blue": lambda: sy.make_laser_beam("blue_electric", 0.80, 1),
        "laser_pink": lambda: sy.make_laser_beam("pink", 0.90, 2),
        "ui_click": lambda: sy.make_ui("click"),
        "ui_hover": lambda: sy.make_ui("hover"),
        "ui_back": lambda: sy.make_ui("back"),
        "ui_toggle": lambda: sy.make_ui("toggle"),
        "ui_tab": lambda: sy.make_ui("tab"),
        "ui_error": lambda: sy.make_ui("error"),
        "shot_mana": lambda: sy.make_player_shot("mana", 1),
        "shot_heart": lambda: sy.make_player_shot("heart", 2),
        "slash": sy.make_slash,
        "dash": sy.make_dash,
        "hit_mana": lambda: sy.make_hit_mana(False),
        "hit_crit": lambda: sy.make_hit_mana(True),
        "clink": lambda: sy.make_glass_clink(3, False),
        "shatter": lambda: sy.make_glass_clink(4, True),
        "cork": sy.make_cork,
        "potion": sy.make_potion,
        "shield": lambda: sy.make_shield(False),
        "shield_break": lambda: sy.make_shield(True),
        "teleport": sy.make_teleport,
        "sonic_boom": sy.make_sonic_boom,
        "achievement": sy.make_achievement,
        "hurt": sy.make_hurt,
        "voice_a": lambda: sy.make_voice_blip(290.0, 0),
        "voice_b": lambda: sy.make_voice_blip(410.0, 1),
        "voice_low": lambda: sy.make_voice_blip(180.0, 2),
        "bomb_tick": lambda: sy.make_tone_blip(1350, 1150, 0.035, 0.24, "triangle"),
        "warn_beep": lambda: sy.make_tone_blip(980, 980, 0.14, 0.30, "square_soft"),
        "parry_ping": lambda: sy.make_tone_blip(1450, 2300, 0.19, 0.36, "triangle"),
        "puddle_splat": lambda: sy.make_tone_blip(420, 120, 0.18, 0.30, "triangle"),
        "intro_thud": sy.make_thud,
    }
    return table


def process_synth() -> dict[str, str]:
    OUT_SYNTH.mkdir(parents=True, exist_ok=True)
    table = _synth_table()
    sr = 44100

    def work(item: tuple[str, callable]) -> tuple[str, str]:
        key, fn = item
        arr = fn()
        pcm = np.asarray(arr, dtype=np.int16)
        dst = OUT_SYNTH / f"{key}.ogg"
        cmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "s16le", "-ar", str(sr), "-ac", "2", "-i", "pipe:0",
            "-c:a", "libvorbis", "-q:a", "4", str(dst),
        ]
        _run(cmd, input_bytes=pcm.tobytes())
        return key, f"synth/{key}.ogg"

    out: dict[str, str] = {}
    with futures.ThreadPoolExecutor(max_workers=8) as ex:
        for k, rel in ex.map(work, table.items()):
            out[k] = rel
    print(f"[audio/synth] Готово {len(out)} синтезированных эффектов в .ogg (игра больше не синтезирует PCM!).")
    return out


# ---------------------------------------------------------------------------
# 5. Видео -> JPEG кадры (.bin) + .ogg звук + manifest.json
# ---------------------------------------------------------------------------
# (id, относительный путь к видео от корня репо, должен ли быть звук, loud: не убавлять громкость)
VIDEO_SPECS = [
    ("5", "assets/videos/5.ogv", True, False),
    ("9", "assets/videos/9.ogv", True, False),
    ("10", "assets/videos/10.ogv", True, False),
    ("14", "assets/videos/14.ogv", True, False),
    ("15", "assets/videos/15.ogv", True, False),
    ("16", "assets/videos/16.ogv", True, False),
    ("17", "assets/videos/17.ogv", True, False),
    ("homelander", "assets/videos/homelander-laugh.mp4", False, False),  # СТРОГО без звука!
    ("vlad_z", "assets/friend-vlad/z.mp4", True, True),                  # Очень громкий!
    # Тиктоки из `assets/videos/*.mp4` (id tt1..tt17 по сортировке имён файлов):
    ("tt1", "assets/videos/#AnimeSe #CapCut #fyp #benjaminnetanyahu #israel  [7686901639411764493].mp4", True, False),
    ("tt2", "assets/videos/#creatorsearchinsights #mermaidgoddesspainting  подправил #fyp #школа... [7711334682582895892].mp4", True, False),
    ("tt3", "assets/videos/#notsatire  [7701418615291022622].mp4", True, False),
    ("tt4", "assets/videos/#лунтик #rytp #пуп #рутп #офники👿 #офник #fake #офник  [7697235986886987016].mp4", True, False),
    ("tt5", "assets/videos/Bobby Theo von 😭🔥‼️ #xbycba #memes #triplet #fyp #foryou  [7598255233155812638].mp4", True, False),
    ("tt6", "assets/videos/Bro said heath bar #lamesj #podcast  [7679962770338532639].mp4", True, False),
    ("tt7", "assets/videos/Japan is turning talking Santa into electricity  [7717549572226125070].mp4", True, False),
    ("tt8", "assets/videos/Lil bro doesn’t know…. #333 #larp #sinister #symbols #larping @𝖿𝗋౿౿ડო... [7690470103007169805].mp4", True, False),
    ("tt9", "assets/videos/MO HATE NO CRUELTY LOVE EVERYONE  [7695375449039424781].mp4", True, False),
    ("tt10", "assets/videos/Same shirt btw ｜ SONG： NAVA CAIDO - Slowed by Minx #tompearl #heyselc... [7698390497269746974].mp4", True, False),
    ("tt11", "assets/videos/nick eh 30 tribute #nickeh30 #gta #gta6 #rockstargames #edit  [7716448020950289694].mp4", True, False),
    ("tt12", "assets/videos/ts tik tok for da BOİZZZZ ☠️🥶👌 [7719738538987621645].mp4", True, False),
    ("tt13", "assets/videos/буква z это движуха #движуха #троекратноеура  #путин  [7710574702653181197].mp4", True, False),
    ("tt14", "assets/videos/было потненько #мопс #Roblox #семья #мем #УкрадиЯйцо #fyp #динозавры ... [7694317623886105887].mp4", True, False),
    ("tt15", "assets/videos/какой милашка💕💕#Путин #путин #Россия #цундере #милашка #мили #эдитор ... [7700595508871531790].mp4", True, False),
    ("tt16", "assets/videos/песня тамам для фанатов человечности #человечность  #мем [7686044157068021006].mp4", True, False),
    ("tt17", "assets/videos/это ровно #марат #словопацана #настоящий #балди #эдит #красавамарат #... [7688069218952072455].mp4", True, False),
]

FPS = 12.0
# Качественнее прежних 256 px / q:v 7: 384 px заметно уменьшают «лесенку» и
# мыло при растяжении, а q:v 3 убирает грубые JPEG-блоки. Частота и схема
# потоковой загрузки не меняются — в памяти по-прежнему только один кадр.
FRAME_H = 384
JPEG_QUALITY = 3

# Анимация питья из шот-рулетки: исходный .webm (VP9, в метаданных alpha_mode=1)
# при декодировании ffmpeg отдаёт yuv420p БЕЗ альфа-плоскости (проверено:
# alphaextract недоступен, декодированная альфа — сплошные 255, фон сплющен в белый).
# Кадры с ЧЕСТНОЙ прозрачностью в репозитории лежат в одноимённом .gif той же
# aseprite-анимации (22 кадра по 100 мс = те же 2.2 с / 10 fps), поэтому режем GIF
# в PNG-кадры 1280x720 (размер холста игры) и проверяем, что углы кадра прозрачны.
DRINK_CHEERS_ID = "drink_cheers"
DRINK_CHEERS_WEBM = "assets/drink/drink-cheers-and-drink-but-kinda-faster.webm"
DRINK_CHEERS_GIF = "assets/drink/drink-cheers-and-drink-but-kinda-faster.gif"
DRINK_CHEERS_FPS = 10.0
DRINK_CHEERS_SIZE = (1280, 720)


def _process_drink_cheers_video() -> tuple[str, dict]:
    from PIL import Image

    src = ROOT / DRINK_CHEERS_GIF
    if not src.exists():
        raise FileNotFoundError(f"Не найден исходник анимации питья: {src}")
    dst_bin = OUT_VFRAMES / f"{DRINK_CHEERS_ID}.bin"
    dst_bin.parent.mkdir(parents=True, exist_ok=True)
    w, h = DRINK_CHEERS_SIZE
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [
            FFMPEG, "-hide_banner", "-loglevel", "error",
            "-i", str(src),
            "-vf", f"fps={int(DRINK_CHEERS_FPS)},scale={w}:{h}:flags=lanczos",
            "-c:v", "png", str(Path(tmp) / "f%03d.png"),
        ]
        _run(cmd, timeout=300)
        frame_files = sorted(Path(tmp).glob("f*.png"))
        if not frame_files:
            raise RuntimeError("ffmpeg не нарезал кадры анимации питья")
        offsets: list[list[int]] = []
        with open(dst_bin, "wb") as fb:
            off = 0
            for fp in frame_files:
                with Image.open(fp) as im0:
                    rgba = im0.convert("RGBA")
                    if rgba.size != (w, h):
                        raise RuntimeError(f"Кадр анимации питья не {w}x{h}: {rgba.size}")
                    # Нижний правый угол в части кадров занимает рука игрока — он может быть непрозрачным.
                    # Настоящая потеря альфы = непрозрачны ВЕРХНИЕ углы и левый нижний, а также мало прозрачных пикселей.
                    corners = [rgba.getpixel((0, 0))[3], rgba.getpixel((w - 1, 0))[3],
                               rgba.getpixel((0, h - 1))[3], rgba.getpixel((w - 1, h - 1))[3]]
                    transparent_frac = rgba.getchannel("A").histogram()[0] / float(w * h)
                    if max(corners[:3]) > 0 or transparent_frac < 0.5:
                        raise RuntimeError(f"У кадра анимации питья потеряна альфа: углы {corners}, прозрачно {transparent_frac:.2f}")
                chunk = fp.read_bytes()
                fb.write(chunk)
                offsets.append([off, len(chunk)])
                off += len(chunk)
    count = len(offsets)
    duration = round(count / DRINK_CHEERS_FPS, 3) if count else 0.0
    return DRINK_CHEERS_ID, {
        "file": f"frames/{DRINK_CHEERS_ID}.bin",
        "fps": DRINK_CHEERS_FPS,
        "frame_w": w,
        "frame_h": h,
        "count": count,
        "frames": offsets,
        "audio": None,
        "duration": duration,
        "loud": False,
        "src": DRINK_CHEERS_WEBM,
        "alpha_source": DRINK_CHEERS_GIF,
        "alpha": True,
        "frame_format": "png",
    }


def _process_one_video(spec: tuple[str, str, bool, bool]) -> tuple[str, dict]:
    from PIL import Image

    vid, rel, has_audio, loud = spec
    src = ROOT / rel
    dst_bin = OUT_VFRAMES / f"{vid}.bin"
    dst_bin.parent.mkdir(parents=True, exist_ok=True)

    # Декодируем поток JPEG из image2pipe — только один проход!
    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-vf", f"fps={int(FPS)},scale=-2:{FRAME_H}:flags=lanczos",
        "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", str(JPEG_QUALITY),
        "pipe:1",
    ]
    raw = _run(cmd, timeout=900).stdout

    # Надёжный разбор JPEG-кадров по маркерам SOI (FF D8) / EOI (FF D9).
    # Внутри JPEG маркеры экранированы 0xFF00, поэтому байт FF D8/FF D9 без 00 в потоке не встречается
    # (кроме restart-маркеров FF D0..D7, которые здесь не используются при `-restart 0`).
    positions: list[tuple[int, int]] = []
    i = 0
    n = len(raw)
    while i < n - 1:
        if raw[i] == 0xFF and raw[i + 1] == 0xD8:
            start = i
            i += 2
            while i < n - 1:
                if raw[i] == 0xFF and raw[i + 1] == 0xD9:
                    positions.append((start, i + 2))
                    i += 2
                    break
                i += 1
        else:
            i += 1

    offsets: list[list[int]] = []
    fw = fh = 0
    with open(dst_bin, "wb") as fb:
        off = 0
        for (s, e) in positions:
            chunk = raw[s:e]
            fb.write(chunk)
            if len(offsets) == 0:
                with Image.open(io.BytesIO(chunk)) as im0:
                    fw, fh = im0.size
            ln = e - s
            offsets.append([off, ln])
            off += ln

    count = len(offsets)
    duration = round(count / FPS, 3) if count else 0.0

    audio_rel = None
    if has_audio:
        # Кодируем звук видео в отдельный `.ogg` на постоянный канал видеоплеера
        adst = OUT_VAUDIO / f"{vid}.ogg"
        adst.parent.mkdir(parents=True, exist_ok=True)
        acmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src), "-vn", "-map", "0:a:0",
        ]
        if not loud:
            # Обычные видео нормализуем по громкости для комфорта (остаётся в теме громкости «видео»)
            pcm = decode_pcm_mono(src, sr=8000)
            gdb = -16.0 - rms_db(pcm)
            gdb = max(-30.0, min(30.0, gdb))
            acmd += ["-af", f"volume={gdb:.2f}dB,alimiter=limit=0.94:level=false"]
        # Для loud=True (`friend-vlad/z.mp4`) НЕ добавляем фильтр громкости вообще — играет на полную!
        acmd += ["-c:a", "libvorbis", "-q:a", "4", "-ar", "44100", str(adst)]
        _run(acmd, timeout=600)
        audio_rel = f"audio/{vid}.ogg"

    return vid, {
        "file": f"frames/{vid}.bin",
        "fps": FPS,
        "frame_w": fw,
        "frame_h": fh,
        "count": count,
        "frames": offsets,
        "audio": audio_rel,
        "duration": duration,
        "loud": bool(loud),
        "src": rel,
    }


# Эдит после победы над Навальным в шахматах (`assets/memes/chess/edit.mp4`):
# показывается на весь экран (холст 1280x720), исходный 854x720 вписывается по высоте,
# боковые поля — чёрные. Кадры — JPEG в полном разрешении (15 fps, как у остальных мемов
# по размеру файла). Звук усиливаем на +4 dB с лимитером (исходник и так забит до 0 dBFS,
# поэтому запас маленький — больше без хрипа не выжать). Играет через обычный канал видео:
# громкость по-прежнему регулируется настройками.
CHESS_EDIT_ID = "chess_edit"
CHESS_EDIT_SRC = "assets/memes/chess/edit.mp4"
CHESS_EDIT_FPS = 15.0
CHESS_EDIT_QUALITY = 5
CHESS_EDIT_GAIN_DB = 4.0


def _process_chess_edit_video() -> tuple[str, dict]:
    from PIL import Image

    src = ROOT / CHESS_EDIT_SRC
    if not src.exists():
        raise FileNotFoundError(f"Не найден эдит для шахмат: {src}")
    dst_bin = OUT_VFRAMES / f"{CHESS_EDIT_ID}.bin"
    dst_bin.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-vf", f"fps={CHESS_EDIT_FPS:g}",
        "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", str(CHESS_EDIT_QUALITY),
        "pipe:1",
    ]
    raw = _run(cmd, timeout=900).stdout
    positions: list[tuple[int, int]] = []
    i = 0
    n = len(raw)
    while i < n - 1:
        if raw[i] == 0xFF and raw[i + 1] == 0xD8:
            start = i
            i += 2
            while i < n - 1:
                if raw[i] == 0xFF and raw[i + 1] == 0xD9:
                    positions.append((start, i + 2))
                    i += 2
                    break
                i += 1
        else:
            i += 1

    offsets: list[list[int]] = []
    fw = fh = 0
    with open(dst_bin, "wb") as fb:
        off = 0
        for (s, e) in positions:
            chunk = raw[s:e]
            fb.write(chunk)
            if not offsets:
                with Image.open(io.BytesIO(chunk)) as im0:
                    fw, fh = im0.size
            offsets.append([off, e - s])
            off += e - s

    count = len(offsets)
    adst = OUT_VAUDIO / f"{CHESS_EDIT_ID}.ogg"
    adst.parent.mkdir(parents=True, exist_ok=True)
    acmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src), "-vn", "-map", "0:a:0",
        "-af", f"volume={CHESS_EDIT_GAIN_DB:g}dB,alimiter=limit=0.98:attack=1:release=10:level=false",
        "-c:a", "libvorbis", "-q:a", "5", "-ar", "44100", str(adst),
    ]
    _run(acmd, timeout=600)

    return CHESS_EDIT_ID, {
        "file": f"frames/{CHESS_EDIT_ID}.bin",
        "fps": CHESS_EDIT_FPS,
        "frame_w": fw,
        "frame_h": fh,
        "count": count,
        "frames": offsets,
        "audio": f"audio/{CHESS_EDIT_ID}.ogg",
        "duration": round(count / CHESS_EDIT_FPS, 3) if count else 0.0,
        "loud": False,
        "fullscreen": True,
        "src": CHESS_EDIT_SRC,
    }


def process_videos() -> dict[str, dict]:
    OUT_VIDEO.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT_VIDEO / "manifest.json"
    manifest: dict[str, dict] = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}

    for spec in VIDEO_SPECS:
        vid = spec[0]
        bin_p = OUT_VFRAMES / f"{vid}.bin"
        # Пропускаем уже полностью готовое видео, если кадры на диске и их длины сходятся с манифестом
        if vid in manifest and bin_p.exists():
            m0 = manifest[vid]
            expected_size = sum(ln for (_, ln) in m0.get("frames", []))
            audio_ok = (m0.get("audio") is None) or (OUT_VIDEO / m0["audio"]).exists()
            if m0.get("count", 0) > 0 and bin_p.stat().st_size == expected_size and audio_ok:
                print(f"  [video {vid}] уже готово ({m0['count']} кадров, {bin_p.stat().st_size // 1024} KB) — пропуск.")
                continue
        t0 = time.time()
        _, entry = _process_one_video(spec)
        manifest[vid] = entry
        # Сохраняем манифест инкрементально после каждого видео
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        sz = (OUT_VIDEO / entry["file"]).stat().st_size // 1024
        print(f"  [video {vid}] кадров={entry['count']}, размер кадра={entry['frame_w']}x{entry['frame_h']}, "
              f"{sz} KB, audio={entry['audio']}, loud={entry['loud']} ({time.time() - t0:.1f}s)")

    # Отдельно — прозрачная анимация питья для бара (PNG-кадры, не JPEG!):
    drink_bin = OUT_VFRAMES / f"{DRINK_CHEERS_ID}.bin"
    drink_entry = manifest.get(DRINK_CHEERS_ID)
    if not (drink_entry and drink_bin.exists()
            and drink_bin.stat().st_size == sum(ln for (_, ln) in drink_entry.get("frames", []))):
        _, drink_entry = _process_drink_cheers_video()
        manifest[DRINK_CHEERS_ID] = drink_entry
        print(f"  [video {DRINK_CHEERS_ID}] кадров={drink_entry['count']}, "
              f"размер кадра={drink_entry['frame_w']}x{drink_entry['frame_h']}, альфа=True")

    chess_bin = OUT_VFRAMES / f"{CHESS_EDIT_ID}.bin"
    chess_entry = manifest.get(CHESS_EDIT_ID)
    if not (chess_entry and chess_bin.exists()
            and chess_bin.stat().st_size == sum(ln for (_, ln) in chess_entry.get("frames", []))):
        _, chess_entry = _process_chess_edit_video()
        manifest[CHESS_EDIT_ID] = chess_entry
        print(f"  [video {CHESS_EDIT_ID}] кадров={chess_entry['count']}, "
              f"размер кадра={chess_entry['frame_w']}x{chess_entry['frame_h']}, fullscreen=True")

    ordered = {spec[0]: manifest[spec[0]] for spec in VIDEO_SPECS if spec[0] in manifest}
    if DRINK_CHEERS_ID in manifest:
        ordered[DRINK_CHEERS_ID] = manifest[DRINK_CHEERS_ID]
    if CHESS_EDIT_ID in manifest:
        ordered[CHESS_EDIT_ID] = manifest[CHESS_EDIT_ID]
    manifest_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=1), encoding="utf-8")
    return ordered


def process_all_audio() -> None:
    t0 = time.time()
    OUT_AUDIO.mkdir(parents=True, exist_ok=True)
    memes = process_memes()
    print("[audio/clips] Срезы смерти, Re:Zero, салюта, VHS и гимна...")
    clips = process_clips()
    print("[audio/music] DEMON'S-SHOT и Светлячки -> .ogg...")
    music = process_music()
    synth = process_synth()
    manifest = {
        "meme_count": len(memes),
        "memes": memes,
        "clips": clips,
        "music": music,
        "synth": synth,
    }
    (OUT_AUDIO / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    total_mb = sum(p.stat().st_size for p in OUT_AUDIO.rglob("*.ogg")) / (1024 * 1024)
    print(f"[audio] Итого {total_mb:.1f} MB .ogg в {OUT_AUDIO} за {time.time() - t0:.1f}s.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Подготовка аудио и видео для боссфайта (офлайн)")
    ap.add_argument("--only", type=str, default="", help="audio, synth, video или конкретные id видео через запятую")
    args = ap.parse_args()

    only = [x.strip() for x in args.only.split(",") if x.strip()]
    if not only:
        only = ["audio", "video"]

    for part in only:
        if part == "audio":
            process_all_audio()
        elif part == "synth":
            synth = process_synth()
            mp = OUT_AUDIO / "manifest.json"
            m = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
            m["synth"] = synth
            OUT_AUDIO.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        elif part == "clips":
            clips = process_clips()
            mp = OUT_AUDIO / "manifest.json"
            m = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
            m["clips"] = clips
            OUT_AUDIO.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        elif part == "video":
            process_videos()
        elif part == "all":
            process_all_audio()
            process_videos()
        elif part == CHESS_EDIT_ID:
            mp = OUT_VIDEO / "manifest.json"
            manifest = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
            _, entry = _process_chess_edit_video()
            manifest[CHESS_EDIT_ID] = entry
            ordered = {spec[0]: manifest[spec[0]] for spec in VIDEO_SPECS if spec[0] in manifest}
            if DRINK_CHEERS_ID in manifest:
                ordered[DRINK_CHEERS_ID] = manifest[DRINK_CHEERS_ID]
            ordered[CHESS_EDIT_ID] = entry
            mp.parent.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(ordered, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  [video {CHESS_EDIT_ID}] кадров={entry['count']}, duration={entry['duration']}s")
        elif part == DRINK_CHEERS_ID:
            mp = OUT_VIDEO / "manifest.json"
            manifest = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
            _, entry = _process_drink_cheers_video()
            manifest[DRINK_CHEERS_ID] = entry
            ordered = {spec[0]: manifest[spec[0]] for spec in VIDEO_SPECS if spec[0] in manifest}
            ordered[DRINK_CHEERS_ID] = entry
            mp.parent.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(ordered, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  [video {DRINK_CHEERS_ID}] кадров={entry['count']}, duration={entry['duration']}s, альфа=True")
        else:
            # Ключи отдельных видео ("5", "9", ..., "homelander", "vlad_z")
            specs = [s for s in VIDEO_SPECS if s[0] == part]
            if not specs:
                raise SystemExit(f"Неизвестная секция --only: {part}")
            mp = OUT_VIDEO / "manifest.json"
            manifest = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
            for sp in specs:
                vid, entry = _process_one_video(sp)
                manifest[vid] = entry
            ordered = {s[0]: manifest[s[0]] for s in VIDEO_SPECS if s[0] in manifest}
            # Повторная подготовка одного ролика не должна выбрасывать отдельную
            # PNG-анимацию питья из общего манифеста.
            if DRINK_CHEERS_ID in manifest:
                ordered[DRINK_CHEERS_ID] = manifest[DRINK_CHEERS_ID]
            if CHESS_EDIT_ID in manifest:
                ordered[CHESS_EDIT_ID] = manifest[CHESS_EDIT_ID]
            mp.parent.mkdir(parents=True, exist_ok=True)
            mp.write_text(json.dumps(ordered, ensure_ascii=False, indent=1), encoding="utf-8")

    print("Готово!")


if __name__ == "__main__":
    main()
