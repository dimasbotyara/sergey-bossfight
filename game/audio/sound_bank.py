# -*- coding: utf-8 -*-
"""Банк звуков рантайма — ТОЛЬКО готовые `.ogg` файлы через `pygame.mixer.Sound` и `Channel`.

Никаких `.mp3`, ffmpeg, subprocess или PIL в рантайме: используем готовые `.ogg`.
Два среза для возрождения кэшируются из декодированного звука через pygame/numpy.

Постоянные (зарезервированные) каналы, чтобы эффекты случайного пула НИКОГДА не перебивали
шум VHS, гимн авианалёта, звук видеоплеера, Re:Zero или салют:
- Channel(0) — `vhs-noise` (~ -43 dBFS, офлайн нормализован `vhs_loop.ogg`);
- Channel(1) — гимн демократии авианалёта `air_raid_hymn.ogg`;
- Channel(2) — звук видео (ТикТок-вторжения, проигрыватель видео и z.mp4). Стопается при закрытии видео!
- Channel(3) — стартовый звук смерти (0–1 с: один из трёх заранее срезанных клипов);
- Channel(4) — звук разочарованного Сергея после 3.5 с (`s-pisiunom`, `mimimi` до 3.6 с, `domoi` с 9 с);
- Channel(5) — Re:Zero на Retry (`rezero.ogg` с 0-й секунды файла);
- Channel(6) — салют с 1.5 секунды на каждое возрождение;
- Каналы 8..63 — пул обычных SFX и мемов (с лимитом одновременных мемов и cooldown на один звук).
"""
from __future__ import annotations

import json

import pygame
try:
    import numpy as np
except ImportError:  # старый CPU без рабочего NumPy
    np = None

from game.core.config import asset

CH_VHS = 0
CH_HYMN = 1
CH_VIDEO = 2
CH_DEATH = 3
CH_DISAPP = 4
CH_REZERO = 5
CH_SALIUT = 6
RESERVED_COUNT = 8  # каналы 0..7 зарезервированы (0..6 у нас, 7 — резерв под музыкальные сигналы)

POOL_FIRST = 8
POOL_LAST = 63  # с set_num_channels(64) доступны индексы 0..63

# Короткие звуки интерфейса из пула: клик по кнопке «В главное меню» не должен обрываться уходом из боя
UI_SYNTH_KEYS = ("ui_click", "ui_hover", "ui_back", "ui_toggle", "ui_tab", "ui_error", "achievement")

# Алиасы имён, которые вызывают диалоги и старые модули
SYNTH_ALIASES = {
    "blip_low": "voice_low",
    "blip_player": "voice_a",
    "blip_high": "voice_b",
    "ui_click": "ui_click",
    "ui_hover": "ui_hover",
    "ui_back": "ui_back",
    "ui_toggle": "ui_toggle",
    "ui_tab": "ui_tab",
    "ui_error": "ui_error",
}


class SoundBank:
    def __init__(self, settings=None, max_meme_voices: int = 6) -> None:
        self.settings = settings
        self.max_meme_voices = int(max_meme_voices)
        self.available = bool(pygame.mixer.get_init())
        if self.available:
            # 64 канала — хватит с запасом для пулемёта маны, бомб и мемов одновременно
            try:
                pygame.mixer.set_num_channels(64)
                pygame.mixer.set_reserved(RESERVED_COUNT)
            except pygame.error:
                pass

        self.audio_dir = asset("generated", "audio")
        self.videos_dir = asset("generated", "videos")
        self.manifest: dict = {}
        mp = self.audio_dir / "manifest.json"
        if mp.exists():
            self.manifest = json.loads(mp.read_text(encoding="utf-8"))

        self._segment_cache: dict[tuple, pygame.mixer.Sound] = {}
        self._raw_sound_cache: dict[str, pygame.mixer.Sound] = {}
        self._chess_voice_ch: pygame.mixer.Channel | None = None
        self._chess_move_ch: pygame.mixer.Channel | None = None
        self._sounds: dict[str, pygame.mixer.Sound] = {}      # ключ (например 'synth/ui_click' или полный путь) -> Sound
        self._meme_paths: dict[str, str] = {}
        for m in self.manifest.get("memes", []):
            self._meme_paths[m["stem"].lower()] = m["file"]

        self._synth_rel: dict[str, str] = dict(self.manifest.get("synth", {}))
        self._clips_rel: dict[str, str] = {
            k: v["file"] for k, v in self.manifest.get("clips", {}).items()
        }

        self._channels: dict[int, pygame.mixer.Channel] = {}
        if self.available:
            for i in range(0, 64):
                self._channels[i] = pygame.mixer.Channel(i)

        self._pool_cursor = POOL_FIRST
        self._cooldowns: dict[str, float] = {}   # ключ -> оставшийся cooldown в секундах
        self._active_memes: list[pygame.mixer.Channel] = []
        self._voice_chans: list[pygame.mixer.Channel] = []   # каналы фраз Сергея (тоже «мем»-тракт)
        # Выключатель мем-звуков на время добивания Сергея: пока включён,
        # `play_meme`/`play_sergey_voice` ничего не играют, а уже звучащие
        # мем-каналы останавливаются (см. `set_memes_muted`).
        self._memes_muted: bool = False
        self._sfx_chans: list[pygame.mixer.Channel] = []
        self._paused_channels: list[pygame.mixer.Channel] = []
        self._battle_audio_paused: bool = False
        self.echo_enabled = False
        self._echo_queue = []

        self.last_played_meme: str | None = None
        self.last_played_clip: str | None = None
        self.last_vhs_volume: float = 1.0
        # Заполняется при старте для отладки/тестов
        self.rezero_play_calls: int = 0
        self.saliut_play_calls: int = 0

    # ------------------------------------------------------------------
    # Внутренняя загрузка `.ogg`
    # ------------------------------------------------------------------
    def _chan(self, idx: int) -> pygame.mixer.Channel:
        idx = max(0, min(63, int(idx)))
        return self._channels[idx]

    def _load_rel(self, rel_ogg: str) -> pygame.mixer.Sound | None:
        if not self.available:
            return None
        key = str(self.audio_dir / rel_ogg)
        snd = self._sounds.get(key)
        if snd is not None:
            return snd
        p = self.audio_dir / rel_ogg
        if not p.exists():
            return None
        try:
            snd = pygame.mixer.Sound(str(p))
        except pygame.error:
            return None
        self._sounds[key] = snd
        return snd

    def preload_core(self) -> None:
        """Заранее загружает синтез-эффекты и спец-клипы, чтобы в бою не было задержек декодирования."""
        if not self.available:
            return
        for rel in self._synth_rel.values():
            self._load_rel(rel)
        for rel in self._clips_rel.values():
            self._load_rel(rel)

    def preload_sergey_voices(self) -> None:
        """Прогрев голосовых клипов Сергея (`sergey_*` в манифесте) — как прогрев шахмат в `App`.

        Короткие человеческие фразы декодируются синхронно при первом проигрывании;
        без прогрева это давало бы заметный фриз ровно в момент атаки/фразы.
        """
        if not self.available:
            return
        for key, rel in self._clips_rel.items():
            if str(key).startswith("sergey_"):
                self._load_rel(rel)

    def _category_vol(self, category: str) -> float:
        s = self.settings
        if s is None:
            return 0.85
        master = float(s.get("master_volume", 0.85))
        if category == "ui":
            return master * float(s.get("ui_volume", 0.72))
        if category == "music":
            return master * float(s.get("music_volume", 0.62))
        if category == "meme":
            return master * float(s.get("meme_volume", 0.78))
        if category == "video":
            return master * float(s.get("video_volume", 0.78))
        return master * float(s.get("sfx_volume", 0.78))

    def _pool_chan(self, is_meme: bool = False) -> pygame.mixer.Channel | None:
        if not self.available:
            return None
        # Сначала ищем свободный канал в пуле 8..63 (которые мы использовали меньше всего)
        for step in range(POOL_LAST - POOL_FIRST + 1):
            idx = POOL_FIRST + ((self._pool_cursor - POOL_FIRST + step) % (POOL_LAST - POOL_FIRST + 1))
            ch = self._chan(idx)
            if not ch.get_busy():
                self._pool_cursor = POOL_FIRST + ((idx - POOL_FIRST + 1) % (POOL_LAST - POOL_FIRST + 1))
                return ch
        # Все пуловые каналы заняты — перехватываем самый старый из нашего списка `_sfx_chans`
        # (предпочитаем не трогать каналы, поставленные на паузу).
        paused_set = set(self._paused_channels)
        busy_list = [c for c in self._sfx_chans if c.get_busy() and c not in paused_set]
        if not busy_list:
            busy_list = [c for c in self._sfx_chans if c.get_busy()]
        if busy_list:
            ch = busy_list[0]
            self._untrack_paused(ch)
            ch.stop()
            return ch
        ch = self._chan(POOL_FIRST)
        self._untrack_paused(ch)
        return ch

    def _untrack_paused(self, ch: pygame.mixer.Channel) -> None:
        if self._paused_channels and ch in self._paused_channels:
            self._paused_channels = [c for c in self._paused_channels if c is not ch]

    def _ui_sounds(self) -> set[pygame.mixer.Sound]:
        return {
            snd
            for k in UI_SYNTH_KEYS
            if k in self._synth_rel
            for snd in (self._sounds.get(str(self.audio_dir / self._synth_rel[k])),)
            if snd is not None
        }

    @property
    def battle_audio_paused(self) -> bool:
        return self._battle_audio_paused

    def pause_battle_audio(self, *, keep_video: bool = False) -> None:
        """Ставит на паузу все активные звуки боя (гимн, мемы, SFX, голос Влада и др.),
        не трогая звуки интерфейса (`UI_SYNTH_KEYS`). Повторные вызовы идемпотентны.
        При `keep_video=True` (вторжение ТикТока) канал `CH_VIDEO` продолжает играть!
        """
        if self._battle_audio_paused:
            if keep_video and self.available:
                ch_v = self._chan(CH_VIDEO)
                if ch_v in self._paused_channels:
                    ch_v.unpause()
                    self._paused_channels = [c for c in self._paused_channels if c is not ch_v]
            return
        self._battle_audio_paused = True
        if not self.available:
            return
        keep = self._ui_sounds()
        paused: list[pygame.mixer.Channel] = []
        for idx, ch in self._channels.items():
            if not ch.get_busy():
                continue
            if keep_video and idx == CH_VIDEO:
                continue
            if idx >= POOL_FIRST and ch.get_sound() in keep:
                continue
            ch.pause()
            paused.append(ch)
        self._paused_channels = paused

    def resume_battle_audio(self) -> None:
        """Снимает с паузы каналы, ранее приостановленные через `pause_battle_audio()`."""
        if not self._battle_audio_paused:
            return
        self._battle_audio_paused = False
        paused = self._paused_channels
        self._paused_channels = []
        if not self.available:
            return
        for ch in paused:
            if ch.get_busy():
                ch.unpause()

    def clear_echoes(self) -> None:
        self._echo_queue.clear()

    def update(self, dt: float) -> None:
        if not self._battle_audio_paused:
            pending = self._echo_queue
            self._echo_queue = []
            for delay, key, volume in pending:
                delay -= dt
                if delay <= 0 and self.echo_enabled:
                    self.play_synth(key, volume=volume, category="echo")
                elif delay > 0 and self.echo_enabled:
                    self._echo_queue.append((delay, key, volume))
        if self._cooldowns:
            for k in list(self._cooldowns.keys()):
                self._cooldowns[k] -= dt
                if self._cooldowns[k] <= 0.0:
                    del self._cooldowns[k]
        self._active_memes = [c for c in self._active_memes if c.get_busy()]
        self._voice_chans = [c for c in self._voice_chans if c.get_busy()]
        self._sfx_chans = [c for c in self._sfx_chans if c.get_busy()]

    # ------------------------------------------------------------------
    # Игровые звуковые эффекты (готовые синтезированные .ogg)
    # ------------------------------------------------------------------
    def play_synth(
        self,
        key: str,
        volume: float = 1.0,
        cooldown: float = 0.0,
        category: str = "sfx",
        loops: int = 0,
        channel_idx: int | None = None,
    ) -> pygame.mixer.Channel | None:
        key = SYNTH_ALIASES.get(key, key)
        if cooldown > 0.0 and self._cooldowns.get(key, 0.0) > 0.0:
            return None
        rel = self._synth_rel.get(key)
        snd = self._load_rel(rel) if rel else None
        if snd is None:
            return None
        ch = self._chan(channel_idx) if channel_idx is not None else self._pool_chan(False)
        if ch is None:
            return None
        self._untrack_paused(ch)
        vol = max(0.0, min(1.0, float(volume) * self._category_vol(category)))
        ch.set_volume(vol)
        ch.play(snd, loops=max(0, int(loops)))
        if self.echo_enabled and category == "sfx" and loops == 0 and channel_idx is None and len(self._echo_queue) < 8:
            self._echo_queue.append((0.18, key, float(volume) * 0.32))
        self._sfx_chans.append(ch)
        if cooldown > 0.0:
            self._cooldowns[key] = cooldown
        return ch

    def stop_synth_on(self, channel_idx: int) -> None:
        if self.available:
            ch = self._chan(channel_idx)
            self._untrack_paused(ch)
            ch.stop()

    # ------------------------------------------------------------------
    # Выключение мем-звуков (добивание Сергея после победы)
    # ------------------------------------------------------------------
    @property
    def memes_muted(self) -> bool:
        """Мем-звуки и фразы Сергея временно выключены (идёт финальное добивание)."""
        return self._memes_muted

    def stop_active_memes(self) -> None:
        """Остановить уже играющие мемы и фразы Сергея прямо сейчас."""
        for ch in (*self._active_memes, *self._voice_chans):
            try:
                self._untrack_paused(ch)
                ch.stop()
            except Exception:
                pass
        self._active_memes.clear()
        self._voice_chans.clear()

    def set_memes_muted(self, muted: bool) -> None:
        """Включить/выключить мем-звуки.

        При включении мьюта звучащие мемы/фразы останавливаются сразу, а новые
        `play_meme`/`play_sergey_voice` молчат до снятия мьюта (бой снимает его
        в `enter()`/`leave()` сцены, чтобы мемы снова играли в меню и новом бою).
        """
        self._memes_muted = bool(muted)
        if self._memes_muted:
            self.stop_active_memes()

    # ------------------------------------------------------------------
    # Мемы из assets/memes/*.mp3 -> подготовленные .ogg
    # ------------------------------------------------------------------
    def meme_keys(self) -> list[str]:
        """Все доступные ключи мемов (стемы исходных `.mp3`) для музея звуков."""
        return sorted(self._meme_paths.keys(), key=lambda x: x)

    def _norm_meme_stem(self, name: str) -> str:
        base = str(name).replace("\\", "/").split("/")[-1]
        if base.lower().endswith(".mp3"):
            base = base[:-4]
        elif base.lower().endswith(".ogg"):
            base = base[:-4]
        return base.lower()

    def play_meme(
        self,
        name: str,
        volume: float = 1.0,
        loops: int = 0,
        cooldown: float = 0.12,
        category: str = "meme",
        max_voices: int | None = None,
        channel_idx: int | None = None,
    ) -> pygame.mixer.Channel | None:
        if self._memes_muted:
            return None   # финальное добивание: мем-звуки выключены
        stem = self._norm_meme_stem(name)
        if cooldown > 0.0 and self._cooldowns.get("meme:" + stem, 0.0) > 0.0:
            return None
        rel = self._meme_paths.get(stem)
        if rel is None:
            # Мягкий fallback — допускаем точное совпадение регистра при опечатке
            rel = self._meme_paths.get(stem.lower())
        if rel is None:
            return None
        mv = self.max_meme_voices if max_voices is None else int(max_voices)
        if channel_idx is None:
            self._active_memes = [c for c in self._active_memes if c.get_busy()]
            if mv > 0 and len(self._active_memes) >= mv:
                # Освобождаем самый давний мем-канал, чтобы звук попаданий был важнее старых мемов
                ch = self._active_memes.pop(0)
                ch.stop()
            else:
                ch = self._pool_chan(True)
        else:
            ch = self._chan(channel_idx)
        if ch is None:
            return None
        self._untrack_paused(ch)
        snd = self._load_rel(rel)
        if snd is None:
            return None
        ch.set_volume(max(0.0, min(1.0, float(volume) * self._category_vol(category))))
        ch.play(snd, loops=max(0, int(loops)))
        if channel_idx is None:
            self._active_memes.append(ch)
        self.last_played_meme = stem
        if cooldown > 0.0:
            self._cooldowns["meme:" + stem] = cooldown
        return ch

    # ------------------------------------------------------------------
    # Специальные клипы (срезы смерти, Re:Zero, салют, VHS, гимн авианалёта)
    # ------------------------------------------------------------------
    def play_clip(
        self,
        key: str,
        volume: float = 1.0,
        loops: int = 0,
        channel_idx: int | None = None,
        respect_master: bool = True,
    ) -> pygame.mixer.Channel | None:
        rel = self._clips_rel.get(key)
        snd = self._load_rel(rel) if rel else None
        if snd is None:
            return None
        ch = self._chan(channel_idx) if channel_idx is not None else self._pool_chan(False)
        if ch is None:
            return None
        self._untrack_paused(ch)
        vol = max(0.0, min(1.0, float(volume)))
        if respect_master and self.settings is not None:
            vol *= float(self.settings.get("master_volume", 0.85))
        ch.set_volume(vol)
        ch.play(snd, loops=max(0, int(loops)))
        self.last_played_clip = key
        return ch

    # --- Готовые процедуры под конкретные механики ТЗ ---
    def play_death_hit(self, variant_index: int) -> pygame.mixer.Channel | None:
        """Сразу при смерти — ровно один звук из трёх подготовленных клипов."""
        keys = ("death_zvuk_udara", "death_roblox", "death_tmp")
        key = keys[int(variant_index) % 3]
        ch = self._chan(CH_DEATH)
        if self.available:
            ch.stop()
        return self.play_clip(key, volume=1.0, channel_idx=CH_DEATH)

    def play_disappointed(self, key: str) -> pygame.mixer.Channel | None:
        """Разочарованный Сергей на 3.5с+: `disapp_pepsi` / `disapp_mimimi` / `disapp_domoi` (уже с 9с!)."""
        ch = self._chan(CH_DISAPP)
        if self.available:
            ch.stop()
        return self.play_clip(key, volume=1.0, channel_idx=CH_DISAPP)

    def play_sergey_voice(
        self,
        key: str,
        *,
        volume: float = 1.0,
        cooldown: float = 0.0,
        channel_idx: int | None = None,
    ) -> pygame.mixer.Channel | None:
        """Голосовая фраза Сергея из подготовленных клипов (`sergey_*` в манифесте клипов).

        Исходники лежат в `assets/sergey/*.mp3`, в рантайме играют офлайн `.ogg`
        (нормализация и срез — на этапе `tools/prepare_assets.py`, как у `sergey_stun`).
        Громкость — по категории «мем» (`master * meme_volume`), как у мем-звуков боя.
        `channel_idx` — только для фразы смерти (выделенный CH_DISAPP разочарования).
        """
        if self._memes_muted:
            return None   # финальное добивание: фразы/мемы не звучат
        key = str(key)
        if cooldown > 0.0 and self._cooldowns.get("sergey:" + key, 0.0) > 0.0:
            return None
        rel = self._clips_rel.get(key)
        snd = self._load_rel(rel) if rel else None
        if snd is None:
            return None
        ch = self._chan(channel_idx) if channel_idx is not None else self._pool_chan(True)
        if ch is None:
            return None
        self._untrack_paused(ch)
        ch.set_volume(max(0.0, min(1.0, float(volume) * self._category_vol("meme"))))
        ch.play(snd)
        if channel_idx is None:
            self._sfx_chans.append(ch)
            self._voice_chans.append(ch)   # чтобы `stop_active_memes` мог остановить фразу
        self.last_played_meme = key
        self.last_played_clip = key
        if cooldown > 0.0:
            self._cooldowns["sergey:" + key] = cooldown
        return ch

    def play_sergey_disappointed(self, key: str) -> pygame.mixer.Channel | None:
        """Фраза Сергея на фазе разочарования — тот же канал CH_DISAPP, что у `play_disappointed`.

        Поэтому существующие стопы при retry (`stop_synth_on(4)`) гасят и её.
        """
        ch = self._chan(CH_DISAPP)
        if self.available:
            ch.stop()
        return self.play_sergey_voice(key, volume=1.0, channel_idx=CH_DISAPP)

    def start_vhs_noise(self) -> None:
        """Тихий шум VHS на 1.0–3.5с смерти (~ -43 dBFS файла!)."""
        if self.available:
            self._chan(CH_VHS).stop()
        # vhs_loop.ogg офлайн нормализован до -43.11 dBFS; ставим ровно volume=1.0 на его канале
        self.play_clip("vhs_loop", volume=1.0, loops=-1, channel_idx=CH_VHS, respect_master=False)
        self.last_vhs_volume = self._chan(CH_VHS).get_volume() if self.available else 1.0

    def stop_vhs_noise(self) -> None:
        if self.available:
            ch = self._chan(CH_VHS)
            self._untrack_paused(ch)
            ch.stop()

    def _audio_segment(self, rel: str, start: float = 0.0, duration: float | None = None,
                       gain: float = 1.0) -> pygame.mixer.Sound | None:
        """Создаёт и кэширует срез готового OGG без внешних программ во время игры."""
        if not self.available or not pygame.mixer.get_init():
            return None
        key = (rel, start, duration, gain)
        if key in self._segment_cache:
            return self._segment_cache[key]
        source = self._load_rel(rel)
        if source is None:
            return None
        if np is None:
            # Без NumPy отдаём исходный клип целиком: звук остаётся, только без среза/усиления.
            self._segment_cache[key] = source
            return source
        rate, _fmt, _channels = pygame.mixer.get_init()
        samples = pygame.sndarray.array(source)
        begin = max(0, int(round(start * rate)))
        end = min(len(samples), begin + int(round(duration * rate))) if duration is not None else len(samples)
        data = samples[begin:end].copy()
        if not len(data):
            return None
        if gain != 1.0:
            if np.issubdtype(data.dtype, np.integer):
                limits = np.iinfo(data.dtype)
                data = np.clip(data.astype(np.float32) * gain, limits.min, limits.max).astype(data.dtype)
            else:
                data = np.clip(data * gain, -1.0, 1.0).astype(data.dtype)
        segment = pygame.sndarray.make_sound(np.ascontiguousarray(data))
        self._segment_cache[key] = segment
        return segment

    def start_rezero_from_zero(self) -> pygame.mixer.Channel | None:
        """Первые две секунды Re:Zero, усиленные в PCM с ограничением пиков."""
        self.rezero_play_calls += 1
        rel = self._clips_rel.get("rezero")
        snd = self._audio_segment(rel, start=0.0, duration=2.0, gain=1.7) if rel else None
        if snd is None:
            return None
        ch = self._chan(CH_REZERO)
        self._untrack_paused(ch)
        ch.stop()
        vol = float(self.settings.get("master_volume", 0.85)) if self.settings else 0.85
        ch.set_volume(max(0.0, min(1.0, vol)))
        ch.play(snd)
        return ch

    def stop_rezero(self) -> None:
        if self.available:
            ch = self._chan(CH_REZERO)
            self._untrack_paused(ch)
            ch.stop()

    def start_saliut_once(self) -> pygame.mixer.Channel | None:
        """Салют с 1.5-й секунды до конца; запускается при каждом retry."""
        self.saliut_play_calls += 1
        rel = self._meme_paths.get("saliut-eblany-batia-doma-billy-butcher-i-the-boys")
        snd = self._audio_segment(rel, start=1.5) if rel else None
        if snd is None:
            return None
        ch = self._chan(CH_SALIUT)
        self._untrack_paused(ch)
        ch.stop()
        ch.set_volume(self._category_vol("meme"))
        ch.play(snd)
        return ch

    def start_air_raid_hymn(self) -> pygame.mixer.Channel | None:
        """Гимн авианалёта на своём зарезервированном канале CH_HYMN (его не сбивают мемы!)."""
        if self.available:
            ch = self._chan(CH_HYMN)
            self._untrack_paused(ch)
            ch.stop()
        return self.play_clip("air_raid_hymn", volume=1.0, loops=-1, channel_idx=CH_HYMN)

    def stop_air_raid_hymn(self) -> None:
        if self.available:
            ch = self._chan(CH_HYMN)
            self._untrack_paused(ch)
            ch.stop()

    # --- Звук видео на выделенном канале CH_VIDEO (2) ---
    def play_video_audio(self, audio_rel: str | None, loud: bool = False, volume: float = 1.0, max_ms: int = 0) -> None:
        """Ставит звук видео из `assets/generated/videos/audio/*.ogg` на CH_VIDEO.

        `audio_rel == None` (например `homelander`) -> ЗВУКА НЕТ вообще (канал гарантированно тихий!).
        Исходно громкую дорожку Влада (`loud=True`) дополнительно приглушаем; учитываются обе настройки громкости.
        """
        if self.available:
            ch_v = self._chan(CH_VIDEO)
            self._untrack_paused(ch_v)
            ch_v.stop()
        if not audio_rel:
            return
        p = self.videos_dir / audio_rel
        if not p.exists() or not self.available:
            return
        key = str(p)
        snd = self._sounds.get(key)
        if snd is None:
            try:
                snd = pygame.mixer.Sound(str(p))
                self._sounds[key] = snd
            except pygame.error:
                return
        vol = max(0.0, min(1.0, float(volume) * self._category_vol("video") * (0.4 if loud else 1.0)))
        ch = self._chan(CH_VIDEO)
        ch.set_volume(vol)
        ch.play(snd, loops=0, maxtime=max_ms)
        self._active_memes.append(ch)  # не важно для мемов, но при stop_all_video очистим

    def stop_video_audio(self) -> None:
        if self.available:
            ch_v = self._chan(CH_VIDEO)
            self._untrack_paused(ch_v)
            ch_v.stop()

    def stop_battle_audio(self) -> None:
        """Полная тишина при уходе из боя: смерть, Re:Zero, салют, VHS, гимн, видео, мемы и эхо.

        Не трогает только звуки интерфейса из пула (клик по кнопке меню, сигнал достижения).
        """
        self.clear_echoes()
        self._paused_channels.clear()
        self._battle_audio_paused = False
        if not self.available:
            return
        keep = self._ui_sounds()
        for idx, ch in self._channels.items():
            if idx >= POOL_FIRST and ch.get_busy() and ch.get_sound() in keep:
                continue
            ch.stop()
        self._active_memes.clear()
        self._voice_chans.clear()
        self._sfx_chans = [c for c in self._sfx_chans if c.get_busy()]
        self._chess_voice_ch = None
        self._chess_move_ch = None

    def stop_all_effects(self) -> None:
        """Останавливает мемы/SFX, не трогая особые (vhs/rezero стопаются при уходе со сцены)."""
        self._paused_channels.clear()
        self._battle_audio_paused = False
        if not self.available:
            return
        for idx in range(POOL_FIRST, POOL_LAST + 1):
            self._channels[idx].stop()
        self._chan(CH_HYMN).stop()
        self._chan(CH_VIDEO).stop()
        self._active_memes.clear()
        self._voice_chans.clear()
        self._sfx_chans.clear()
        self._chess_voice_ch = None
        self._chess_move_ch = None

    # ------------------------------------------------------------------
    # Сырые звуки шахматной атаки из assets/memes/chess/*.mp3
    # Без какой-либо нормализации громкости — строго оригинальный уровень
    # файла × пользовательские настройки громкости (`master * meme/sfx`).
    # ------------------------------------------------------------------
    def load_chess_sound(
        self,
        filename: str,
        *,
        max_duration: float | None = None,
        gain: float = 1.0,
    ) -> pygame.mixer.Sound | None:
        """Загружает и кэширует `.mp3` из `assets/memes/chess/` БЕЗ нормализации.

        При необходимости применяет фиксированный множитель `gain` (единый для
        переданного вызова, без подгонки RMS между разными файлами) и обрезку
        до `max_duration` секунд с мягким 15 мс fade-out от щелчка.
        """
        if not self.available or not pygame.mixer.get_init():
            return None
        gain_f = float(gain)
        cache_key = ("chess_raw", filename, max_duration, round(gain_f, 4))
        cached = self._segment_cache.get(cache_key)
        if cached is not None:
            return cached
        path = asset("memes", "chess", filename)
        if not path.exists():
            return None
        raw_key = str(path)
        source = self._raw_sound_cache.get(raw_key)
        if source is None:
            try:
                source = pygame.mixer.Sound(str(path))
            except pygame.error:
                return None
            self._raw_sound_cache[raw_key] = source
        needs_trim = max_duration is not None and source.get_length() > float(max_duration)
        needs_gain = abs(gain_f - 1.0) > 1e-4
        if not needs_trim and not needs_gain:
            self._segment_cache[cache_key] = source
            return source
        if np is None:
            # Без NumPy не режем и не усиливаем PCM, но звук проигрывается.
            self._segment_cache[cache_key] = source
            return source
        rate, _fmt, _channels = pygame.mixer.get_init()
        samples = pygame.sndarray.array(source)
        if needs_trim:
            end = min(len(samples), max(1, int(round(float(max_duration) * rate))))
            data = samples[:end].copy()
        else:
            data = samples.copy()
        if needs_gain:
            if np.issubdtype(data.dtype, np.integer):
                limits = np.iinfo(data.dtype)
                data = np.clip(data.astype(np.float32) * gain_f, limits.min, limits.max).astype(data.dtype)
            else:
                data = np.clip(data * gain_f, -1.0, 1.0).astype(data.dtype)
        if needs_trim:
            fade_len = min(len(data), max(1, int(round(0.015 * rate))))
            if fade_len > 1:
                ramp = np.linspace(1.0, 0.0, fade_len, dtype=np.float32)
                if data.ndim == 2:
                    ramp = ramp[:, None]
                if np.issubdtype(data.dtype, np.integer):
                    data[-fade_len:] = (data[-fade_len:].astype(np.float32) * ramp).astype(data.dtype)
                else:
                    data[-fade_len:] = (data[-fade_len:] * ramp).astype(data.dtype)
        processed = pygame.sndarray.make_sound(np.ascontiguousarray(data))
        self._segment_cache[cache_key] = processed
        return processed

    def play_chess_sound(
        self,
        filename: str,
        *,
        volume: float = 1.0,
        category: str = "meme",
        max_duration: float | None = None,
        gain: float = 1.0,
        is_voice: bool = False,
    ) -> pygame.mixer.Channel | None:
        """Воспроизводит звук шахматной атаки без нормализации, уважая настройки громкости."""
        if not self.available:
            return None
        snd = self.load_chess_sound(filename, max_duration=max_duration, gain=gain)
        if snd is None:
            return None
        # Каждый звук шахмат — на своём канале пула: голос и ход (и голоса разных ходов) могут звучать вместе.
        ch = self._pool_chan(is_meme=(category == "meme"))
        if ch is None:
            return None
        self._untrack_paused(ch)
        vol = max(0.0, min(1.0, float(volume) * self._category_vol(category)))
        ch.set_volume(vol)
        ch.play(snd)
        if is_voice:
            self._chess_voice_ch = ch
            self.last_played_meme = filename[:-4] if filename.lower().endswith(".mp3") else filename
        else:
            self._chess_move_ch = ch
        self._sfx_chans.append(ch)
        chans = getattr(self, "_chess_chans", None)
        if chans is None:
            chans = self._chess_chans = []
        chans.append(ch)
        if len(chans) > 32:
            del chans[:-32]
        return ch

    def stop_chess_audio(self) -> None:
        """Останавливает все активные звуки шахматной атаки (голос и звук хода)."""
        for ch in getattr(self, "_chess_chans", None) or []:
            self._untrack_paused(ch)
            if self.available:
                ch.stop()
        self._chess_chans = []
        for attr in ("_chess_voice_ch", "_chess_move_ch"):
            ch = getattr(self, attr, None)
            if ch is not None:
                self._untrack_paused(ch)
                if self.available:
                    ch.stop()
                setattr(self, attr, None)
