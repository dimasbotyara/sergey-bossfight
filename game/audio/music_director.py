# -*- coding: utf-8 -*-
"""Директор музыки — только готовые `.ogg` файлы через `pygame.mixer.music`.

Никаких ffmpeg, mp3-конвертаций и subprocess во время игры!

Правила по ТЗ:
- `Sketchbook 2024-08-01_EXTENDED.ogg` (`assets/mainmenu/...`) играет в главном меню,
  в настройках, в музеях/галереях и на диалогах ПЕРЕД боем, и **обрывается только при входе в бой**;
  когда игрок возвращается в главное меню, `Sketchbook` возвращается и снова играет.
- Бой «Сергей + Аня» — `fireflies_all_over_the_sky.wav`, подготовленный офлайн в
  `assets/generated/audio/music/fireflies.ogg` («Светлячки в небе», луп).
- Бой «Сергей + Фам Суль» — `DEMON'S-SHOT.mp3`, подготовленный офлайн в
  `assets/generated/audio/music/demons_shot.ogg` (126 BPM, длина 255.28 с, без cover-art).
  Поддерживает старт СРАЗУ С НУЖНОЙ СЕКУНДЫ (`start_offset` через `music.play(start=...)` — проверено,
  что SDL2_mixer делает точный Vorbis seek на эту позицию), поэтому дропы запускаются чётко по битам!
- Лес (погоня за Святым Сахуром): пока погони нет — фоном лупа `clutterfunk-verity-cryforme.mp3`
  (`forest`); погоня заменяет её треком `Flow x Last Sahur`, а после посадки Святого лесной
  фон возвращается лишь когда игрок заговорит со Святым.
- Часы песни `song_time` замораживаются во время паузы игры, ТикТок-вторжений и шот-рулетки
  (`pause()` ставит аудио на паузу и `update(dt)` перестаёт двигать `song_time`), чтобы после
  возвращения бит, субтитры и атаки дропов оставались синхронными с музыкой.
"""
from __future__ import annotations

from pathlib import Path

import pygame

from game.audio.music_timing import DEMONS_DURATION, DROP_WINDOWS, beat_pulse, in_drop
from game.core.config import MODE_ANYA, MODE_FAMSUL, asset


class MusicDirector:
    def __init__(self, settings=None) -> None:
        self.settings = settings
        self.menu_path = asset("mainmenu", "Sketchbook 2024-08-01_EXTENDED.ogg")
        self.tutorial_path = asset("Sketchbook 2024-02-07.ogg")
        if not self.tutorial_path.exists():
            self.tutorial_path = asset("mainmenu", "Sketchbook 2024-02-07.ogg")
        self.anya_path = asset("generated", "audio", "music", "fireflies.ogg")
        self.famsul_path = asset("generated", "audio", "music", "demons_shot.ogg")
        self.splash_path = asset("generated", "audio", "memes", "sasha-tania-smeshnoi-zvuk.ogg")
        self.sahur_path = asset("music", "Flow-x-Last-Sahur.mp3")
        # Фоновая музыка леса (пока нет погони): играет на подходе к Святому и
        # возвращается ПОСЛЕ погони только когда игрок заговорит со Святым.
        self.forest_path = asset("music", "clutterfunk-verity-cryforme.mp3")
        self.story_calm_path = asset("music", "accelerada-x-earthbounce.mp3")
        self.story_fight_path = asset("music", "интерны-главная-тема.mp3")
        # Сюжетная музыка Дня 1 — свой трек (The-Party-Troll), чтобы не менять
        # музыку Дня 2, которая тоже использует story_calm.
        self.story_day1_path = asset("music", "The-Party-Troll.mp3")
        # Гонка на питбайке (День 2 сюжета): «ГАЗЯВА». Играемый файл — .ogg:
        # SDL_mixer НЕ декодирует AAC внутри .m4a (ошибка загрузки бэкенда),
        # поэтому рядом лежит конвертированный ГАЗЯВА.ogg (тот же звук, Vorbis),
        # а ГАЗЯВА.m4a остался в репозитории как исходник. Если ogg вдруг нет —
        # пробуем m4a (на части систем может завестись), иначе трек просто молчит,
        # но логика гонки (часы/субтитры) живёт дальше.
        _gazyava_ogg = asset("music", "ГАЗЯВА.ogg")
        self.gazyava_path = _gazyava_ogg if _gazyava_ogg.exists() else asset("music", "ГАЗЯВА.m4a")
        # Реальная длина файла нужна для субтитров после лупа: LRC заканчивается
        # раньше инструментального аутро, поэтому нельзя использовать последний таймкод.
        self.gazyava_duration = self._probe_audio_duration(self.gazyava_path, fallback=148.41)

        # --- День 3 «Подвал больницы»: L03 зациклена + трек магазина ---
        # L01/L02 остаются только как доступные ассеты; сцена Дня 3 всегда
        # использует L03 и не перезапускает её при смене локации внутри карты.
        self.basement_paths = {
            "basement_l1": asset("music", "basement", "Sketchbook 2024-02-14_L01.ogg"),
            "basement_l2": asset("music", "basement", "Sketchbook 2024-02-14_L02.ogg"),
            "basement_l3": asset("music", "basement", "Sketchbook 2024-02-14_L03.ogg"),
        }
        self.basement_durations: dict[str, float] = {
            name: self._probe_audio_duration(p, fallback=120.0)
            for name, p in self.basement_paths.items()
        }
        # Магазин Алексея Навального (День 3) — своя песня.
        self.shop_path = asset("music", "привет-с-большого-бодуна.ogg")
        self.shop_duration = self._probe_audio_duration(self.shop_path, fallback=120.0)

        # Треки добивания Сергея (ULTRA SUPER EPIC FINISHER!)
        # WAV файлы — SDL_mixer поддерживает их напрямую
        self.finisher_dark_aura_path = asset("music", "FINISH", "DARK AURA FUNK (Super Slowed).wav")
        self.finisher_montagem_path = asset("music", "FINISH", "MONTAGEM PIRANHA - Slowed.wav")
        # m4a оригиналы — fallback если wav нет
        self.finisher_dark_aura_m4a = asset("music", "FINISH", "DARK AURA FUNK (Super Slowed).m4a")
        self.finisher_montagem_m4a = asset("music", "FINISH", "MONTAGEM PIRANHA - Slowed.m4a")

        # Mommy ASMR (плеер на вкладке автора): произвольный файл из плейлиста,
        # играет в том же канале music — поэтому меню на это время заглушается.
        self.asmr_path: Path | None = None

        self.current_track: str | None = None   # 'menu' | 'anya' | 'famsul' | 'splash' | 'asmr' | None
        self.playing: bool = False
        self.paused: bool = False
        self.song_time: float = 0.0             # время внутри текущей песни (секунды файла)
        self.elapsed_playing: float = 0.0       # сколько секунд текущий трек играл суммарно без пауз
        self.loops_done: int = 0
        self.music_lock_until: float = 0.0      # не переключать меню-музыку внутри этого реального тика
        self._last_volume_applied: float = -1.0
        self.use_audio_clock = False
        self._audio_start_offset = 0.0

    @staticmethod
    def _probe_audio_duration(path: Path, fallback: float) -> float:
        """Читает длину готового аудиофайла без внешних программ."""
        if not path.exists() or not pygame.mixer.get_init():
            return float(fallback)
        try:
            duration = float(pygame.mixer.Sound(str(path)).get_length())
        except (pygame.error, OSError, ValueError):
            return float(fallback)
        return duration if duration > 0.0 else float(fallback)

    # ------------------------------------------------------------------
    def _track_path(self, track: str) -> Path:
        if track == "menu":
            return self.menu_path
        if track == "tutorial":
            return self.tutorial_path if self.tutorial_path.exists() else self.menu_path
        if track == "anya":
            return self.anya_path
        if track == "famsul":
            return self.famsul_path
        if track == "splash":
            return self.splash_path
        if track == "sahur":
            return self.sahur_path
        if track == "forest":
            return self.forest_path
        if track == "story_calm":
            return self.story_calm_path
        if track == "story_day1":
            return self.story_day1_path
        if track == "story_fight":
            return self.story_fight_path
        if track == "gazyava":
            return self.gazyava_path
        if track in self.basement_paths:
            return self.basement_paths[track]
        if track == "shop":
            return self.shop_path
        if track == "asmr":
            if self.asmr_path is None:
                raise ValueError("Трек 'asmr' запрошен без файла (start_asmr не вызывался)")
            return self.asmr_path
        if track == "finisher_dark_aura":
            # WAV (SDL_mixer поддерживает), fallback на m4a
            if self.finisher_dark_aura_path.exists():
                return self.finisher_dark_aura_path
            return self.finisher_dark_aura_m4a
        if track == "finisher_montagem":
            if self.finisher_montagem_path.exists():
                return self.finisher_montagem_path
            return self.finisher_montagem_m4a
        raise ValueError(f"Неизвестный трек MusicDirector: {track}")

    # Индивидуальное усиление треков: файлы сведены с разной громкостью,
    # поэтому громкость микшера выравниваем ПО ТРЕКУ (а не «одной цифрой на всё»).
    TRACK_GAIN: dict[str, float] = {
        # Джингл заставки на ~2.5 LUFS тише Sketchbook — выравниваем, чтобы переход в меню не «прыгал».
        "splash": 1.3,
        # «Flow x Last Sahur» — музыка погони за Святым Сахуром. Она тише боевых треков
        # по восприятию, а это главный момент сценки, поэтому играем её заметно громче
        # (ниже ограничение 1.0 — дальше громкость микшера всё равно не поднять).
        "sahur": 1.65,
    }

    def effective_music_volume(self, track: str | None = None) -> float:
        track = track or self.current_track or ""
        if track == "asmr":
            # Своя громкость плеера (ползунок в плеере): ни общая (master_volume),
            # ни музыкальная (music_volume) громкости игры на mommy не влияют:
            if self.settings is None:
                base = 0.8
            else:
                base = float(self.settings.get("asmr_volume", 0.8))
            return max(0.0, min(1.0, base))
        if self.settings is None:
            base = 0.62
        else:
            base = float(self.settings.get("master_volume", 0.85)) * float(self.settings.get("music_volume", 0.62))
        gain = self.TRACK_GAIN.get(track, 1.0)
        return max(0.0, min(1.0, base * gain))

    def _apply_volume(self) -> None:
        if not pygame.mixer.get_init():
            return
        vol = self.effective_music_volume()
        if abs(vol - self._last_volume_applied) > 0.005:
            try:
                pygame.mixer.music.set_volume(vol)
                self._last_volume_applied = vol
            except pygame.error:
                pass

    def _do_load_and_play(self, track: str, start_offset: float = 0.0, loops: int = -1) -> bool:
        path = self._track_path(track)
        start_s = max(0.0, float(start_offset))
        if not path.exists() or not pygame.mixer.get_init():
            self.current_track = track
            self.song_time = start_s
            self._audio_start_offset = start_s
            self.playing = True
            self.paused = False
            return False
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(self.effective_music_volume(track))
            self._last_volume_applied = self.effective_music_volume(track)
            # `start` поддерживается pygame с любой дробной секунды, не только с >= 1с.
            # Если старый pygame не понимает аргумент, честно начинаем с нуля и
            # не оставляем logical clock впереди фактически играющего трека.
            if start_s > 0.0:
                try:
                    pygame.mixer.music.play(loops=int(loops), start=start_s)
                except TypeError:
                    pygame.mixer.music.play(loops=int(loops))
                    start_s = 0.0
            else:
                pygame.mixer.music.play(loops=int(loops))
        except pygame.error:
            self.playing = True  # для логики игры (в dummy окружениях music иногда недоступен)
            self.paused = False
            self.current_track = track
            self.song_time = start_s
            self._audio_start_offset = start_s
            return False
        self.current_track = track
        self.song_time = start_s
        self._audio_start_offset = start_s
        self.elapsed_playing = 0.0
        self.loops_done = 0
        self.playing = True
        self.paused = False
        return True

    # ------------------------------------------------------------------
    # Публичное управление треками
    # ------------------------------------------------------------------
    def start_menu_music(self, force: bool = False, start_offset: float = 0.0) -> None:
        """Запускает `Sketchbook` в меню (не перезапускает его при меню->настройки->диалоги!).

        `start_offset` — с какой секунды вернуть трек (плеер mommy asmr возвращает
        музыку меню ровно с той секунды, на которой заглушил её).
        """
        if self.current_track == "menu" and self.playing and not force:
            if self.paused:
                self.resume()
            self._apply_volume()
            return
        self._do_load_and_play("menu", start_offset=max(0.0, float(start_offset)), loops=-1)

    def start_asmr(self, path, start_offset: float = 0.0, loops: int = 0) -> bool:
        """Mommy ASMR из плейлиста: занимает канал music (меню заглушается), один прогон.

        SDL_mixer умеет Opus и точный seek `play(start=...)` — этим пользуются
        кнопки ±10 секунд и полоска перемотки плеера.
        """
        self.asmr_path = Path(path)
        return self._do_load_and_play("asmr", start_offset=max(0.0, float(start_offset)), loops=int(loops))

    def start_splash_jingle(self) -> None:
        """Трек заставки — один раз, без лупа; меню потом само включит Sketchbook."""
        self._do_load_and_play("splash", start_offset=0.0, loops=0)

    def start_tutorial_music(self) -> None:
        """Учебный Sketchbook; если файл отсутствует, используем музыку меню."""
        self._do_load_and_play("tutorial", start_offset=0.0, loops=-1)

    def start_story_calm_music(self, restart: bool = False) -> None:
        """Спокойная музыка сюжетки (работы на участке)."""
        if not restart and self.current_track == "story_calm" and self.playing:
            return
        self._do_load_and_play("story_calm", start_offset=0.0, loops=-1)

    def start_story_day1_music(self, restart: bool = False) -> None:
        """Сюжетная музыка Дня 1 — The-Party-Troll, зацикленная."""
        if not restart and self.current_track == "story_day1" and self.playing:
            if self.paused:
                self.resume()
            self._apply_volume()
            return
        self._do_load_and_play("story_day1", start_offset=0.0, loops=-1)

    def start_story_fight_music(self, restart: bool = True) -> None:
        """Боевая музыка сюжетки."""
        if not restart and self.current_track == "story_fight" and self.playing:
            return
        self._do_load_and_play("story_fight", start_offset=0.0, loops=-1)

    # С какой секунды файла начинается гонка Дня 2 (строка на 00:10.76).
    GAZYAVA_START_OFFSET = 10.76

    def start_gazyava_music(self, start_offset: float = GAZYAVA_START_OFFSET) -> None:
        """Трек гонки на питбайке (День 2): «ГАЗЯВА» с 00:10.76, лупится,

        чтобы не оборваться посреди круга, если игрок едет долго."""
        self._do_load_and_play("gazyava", start_offset=max(0.0, float(start_offset)), loops=-1)

    def start_basement_music(self, layer: int = 3, restart: bool = True,
                             start_offset: float = 0.0) -> None:
        """Фоновая музыка подвала Дня 3 — L03, зацикленная без перезапусков.

        ``start_offset`` нужен для возврата к той же позиции после музыки
        магазина. Другие слои остаются доступны как ассеты, но сцена Дня 3
        использует только ``BASEMENT_LAYER = 3``."""
        layer = max(1, min(3, int(layer)))
        track = f"basement_l{layer}"
        if not restart and self.current_track == track and self.playing:
            return
        self._do_load_and_play(track, start_offset=max(0.0, float(start_offset)), loops=-1)

    def start_shop_music(self, start_offset: float = 0.0, restart: bool = False) -> None:
        """Песня магазина Алексея Навального (День 3) — луп, пока открыт магазин.

        `restart=False` (по умолчанию) продолжает уже играющий трек с той же
        секунды: после диалога с Навальным музыка НЕ начинается заново.
        """
        if not restart and self.current_track == "shop" and self.playing:
            if self.paused:
                self.resume()
            return
        self._do_load_and_play("shop", start_offset=max(0.0, float(start_offset)), loops=-1)

    def start_forest_music(self, restart: bool = False) -> None:
        """Фон леса (`clutterfunk`) — лупа, пока не началась погоня за Святым.

        Трек погони (`start_sahur_music`) грузится в тот же канал `pygame.mixer.music`,
        поэтому просто заменяет лесной; после посадки Святого лесной трек НЕ возвращаем
        сами — сцена включает его только когда игрок заговорит со Святым.
        """
        if not restart and self.current_track == "forest" and self.playing:
            if self.paused:
                self.resume()
            return
        self._do_load_and_play("forest", start_offset=0.0, loops=-1)

    def start_sahur_music(self, start_offset: float = 0.0, restart: bool = True) -> None:
        """Сюжетный трек «Flow x Last Sahur» (погоня за Святым Тун Тун Тун Сахуром)."""
        if not restart and self.current_track == "sahur" and self.playing:
            return
        # Трек погони играет ОДИН раз (не зациклен): если песня закончилась — Святой вас «перегнал».
        self._do_load_and_play("sahur", start_offset=float(start_offset), loops=0)

    def start_finisher_music(self, song_choice: str = "random", start_offset: float = 0.0) -> None:
        """Трек добивания Сергея — ULTRA SUPER EPIC FINISHER!

        `song_choice`:
        - "random" (по умолчанию) — случайная песня
        - "dark_aura" — DARK AURA FUNK (Super Slowed)
        - "montagem" — MONTAGEM PIRANHA - Slowed

        Тайминги дропов:
        - DARK AURA FUNK: 9.975 сек
        - MONTAGEM PIRANHA: 8.90 сек
        """
        choices = {
            "dark_aura": ("finisher_dark_aura", 9.975),
            "montagem": ("finisher_montagem", 8.90),
            "random": None,
        }

        if song_choice == "random":
            import random
            song_choice = random.choice(["dark_aura", "montagem"])

        track, drop_time = choices.get(song_choice, (None, 0.0))
        if track is None:
            # fallback на случайную
            import random as _r
            track, drop_time = choices[_r.choice(["dark_aura", "montagem"])]

        # Музыка играет с начала, тайминг дропа учитывается в логике отображения
        self._do_load_and_play(track, start_offset=max(0.0, float(start_offset)), loops=-1)
        self.finisher_drop_time = drop_time

    def start_battle_music(self, mode: str, start_offset: float = 0.0, restart: bool = True) -> None:
        """ВХОД В БОЙ: обрывает музыку меню и включает трек выбранного режима."""
        track = "anya" if mode == MODE_ANYA else "famsul"
        if not restart and self.current_track == track and self.playing:
            if self.paused:
                self.resume()
            return
        self._do_load_and_play(track, start_offset=start_offset, loops=-1)

    def start_famsul_at(self, start_seconds: float, track_kind: str = "famsul") -> None:
        """Точный запуск DEMON'S-SHOT (или другого .ogg трека) с указанной секунды файла."""
        if track_kind == "famsul":
            self._do_load_and_play("famsul", start_offset=max(0.0, float(start_seconds)), loops=-1)
        else:
            self._do_load_and_play(track_kind, start_offset=max(0.0, float(start_seconds)), loops=-1)

    def seek(self, new_song_time: float) -> None:
        """Перемотка песни Фам Суль на заданную секунду (работает и в лупе)."""
        st = max(0.0, float(new_song_time)) % DEMONS_DURATION
        t = self.current_track or "famsul"
        self._do_load_and_play(t, start_offset=st, loops=-1)

    def stop(self) -> None:
        if pygame.mixer.get_init():
            try:
                pygame.mixer.music.stop()
            except pygame.error:
                pass
        self.playing = False
        self.paused = False
        self.current_track = None

    def pause(self) -> None:
        if self.playing and not self.paused:
            if pygame.mixer.get_init():
                try:
                    pygame.mixer.music.pause()
                except pygame.error:
                    pass
            self.paused = True

    def resume(self) -> None:
        if self.playing and self.paused:
            if pygame.mixer.get_init():
                try:
                    pygame.mixer.music.unpause()
                except pygame.error:
                    pass
            self.paused = False

    def update(self, dt: float) -> None:
        self._apply_volume()
        if self.playing and not self.paused:
            pos = pygame.mixer.music.get_pos() if self.use_audio_clock and pygame.mixer.get_init() else -1
            if pos >= 0:
                new_t = self._audio_start_offset + pos / 1000.0
                # Не даём микроджиттеру аудиодрайвера откатить `song_time` назад на пару мс
                # (иначе скриптовые cue принимают откат за wrap лупа и спамят салют пробок!).
                # Настоящий сброс трека в 0 при лупе/перезапуске (> 2 с назад) пропускаем.
                if new_t >= self.song_time or (self.song_time - new_t) > 2.0:
                    self.song_time = new_t
            else:
                self.song_time += max(0.0, float(dt))
            self.elapsed_playing += max(0.0, float(dt))

    # --- Информация о дропах и битах для боёвки и тренировки ---
    def drop_window_at(self, t: float | None = None) -> dict | None:
        return in_drop(self.song_time if t is None else t)

    def song_pos_in_loop(self) -> float:
        """Позиция внутри текущего лупа (для «ГАЗЯВЫ» своя длительность)."""
        if self.current_track == "gazyava":
            duration = float(getattr(self, "gazyava_duration", 148.41) or 148.41)
            return self.song_time % duration
        return self.song_time % DEMONS_DURATION

    def current_beat_pulse(self) -> float:
        if self.current_track not in ("famsul", None):
            return 0.0
        return beat_pulse(self.song_time)
