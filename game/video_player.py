# -*- coding: utf-8 -*-
"""Видеоплеер на ЗАРАНЕЕ ПОДГОТОВЛЕННЫХ кадрах и `.ogg` звуке.

В рантайме здесь НЕТ ни PIL, ни OpenCV, ни cv2, ни ffmpeg/subprocess!
Кадры читаются напрямую из бинарного потока JPEG (`assets/generated/videos/frames/<id>.bin`)
через `seek(offset)` + `read(length)` + `pygame.image.load(io.BytesIO(...), "f.jpg").convert()`.
Перекодирование и нарезка сделаны офлайн скриптом `tools/prepare_assets.py`.

Строгие правила ТЗ для каждого видео:
- 7 файлов `.ogv` (`5`, `9`, `10`, `14`, `15`, `16`, `17`) — играют СО ЗВУКОМ на постоянном
  выделенном канале `CH_VIDEO` (`Channel(2)`).
- `homelander-laugh.mp4` (ключ `"homelander"`) — СТРОГО БЕЗ ЗВУКА! В манифесте `audio` у него равен
  `None`, плеер НИКОГДА не загружает для него аудио, а на время его показа в плеере ставит музыку
  на паузу (`music.pause()`), так что Homelander смеётся в полнейшей тишине!
- `friend-vlad/z.mp4` (ключ `"vlad_z"`) — исходно громкий (`loud: True`); при проигрывании
  приглушается и учитывает настройки звука. Перед стартом показывается предупреждение.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import pygame

from game.core.config import asset
from game.core.utils import apply_alpha_safe, draw_round_panel, draw_text, format_clock
from game.ui.widgets import fit_font
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

# Все 26 видео (9 классических + 17 свежих тиктоков tt1..tt17 из assets/videos/*.mp4)
# в порядке их показа в музее видео (новые тиктоки — между «17» и homelander):
TIKTOK_REACTIONS = ("eyes-hearts", "laughing", "drunk", "yay")
TIKTOK_SKIP_AFTER = 10.0
# Скрытая механика: каждая реакция на видео срезает 0.5 с обязательного просмотра.
# В игре это НИГДЕ не объясняется — игрок лишь видит всплывающий «-0.5с» в момент клика:
TIKTOK_REACTION_SKIP_BONUS = 0.5

VIDEO_IDS: tuple[str, ...] = (
    "5", "9", "10", "14", "15", "16", "17",
    "tt1", "tt2", "tt3", "tt4", "tt5", "tt6", "tt7", "tt8", "tt9",
    "tt10", "tt11", "tt12", "tt13", "tt14", "tt15", "tt16", "tt17",
    "homelander", "vlad_z",
)
# ТикТок-вторжения в бою: `vlad_z` остаётся только в кинотеатре, а `homelander`
# (2.1 с) слишком короткий для обязательного просмотра 10 с — он тоже только в кинотеатре.
TIKTOK_VIDEO_IDS: tuple[str, ...] = tuple(vid for vid in VIDEO_IDS if vid not in ("vlad_z", "homelander"))

# Нерешённые экспонаты получают заметный, но не абсолютный приоритет: уже виденные
# ролики никогда не исключаются и с каждым пропуском становятся вероятнее.
UNSEEN_TIKTOK_WEIGHT = 12


def tiktok_video_weights(
    video_ids: tuple[str, ...] = TIKTOK_VIDEO_IDS,
    last_seen: dict[str, int] | None = None,
    show_number: int = 0,
) -> list[int]:
    """Вес каждого ролика: новые — 12, старые — 1 + число пропущенных показов."""
    seen = last_seen or {}
    weights: list[int] = []
    for vid in video_ids:
        try:
            last = int(seen.get(vid, 0))
        except (TypeError, ValueError):
            last = 0
        weights.append(UNSEEN_TIKTOK_WEIGHT if last <= 0 else max(1, 1 + int(show_number) - last))
    return weights


def choose_tiktok_video(rng, video_ids: tuple[str, ...] = TIKTOK_VIDEO_IDS,
                        last_seen: dict[str, int] | None = None, show_number: int = 0) -> str:
    """Выбирает ролик с приоритетом новых и давно не показанных видео."""
    if not video_ids:
        raise ValueError("Пул ТикТок-видео пуст")
    return rng.choices(
        tuple(video_ids),
        weights=tiktok_video_weights(video_ids, last_seen, show_number),
        k=1,
    )[0]


VIDEO_TITLES: dict[str, str] = {
    "5": "Вставка №5 — чат улетает в космос",
    "9": "Вставка №9 — короткий мем на весь зал",
    "10": "Вставка №10 — мем на пятнадцать секунд",
    "14": "Вставка №14 — длинный реплик без тормозов",
    "15": "Вставка №15 — когда Сергей пишет «окакъ»",
    "16": "Вставка №16 — эмоции зашкаливают",
    "17": "Вставка №17 — классика вечерних чатов",
    "tt1": '#AnimeSe #CapCut #fyp #benjaminnetanyahu #israel',
    "tt2": '#creatorsearchinsights #mermaidgoddesspainting подправил #fyp…',
    "tt3": '#notsatire',
    "tt4": '#лунтик #rytp #пуп #рутп #офники👿 #офник #fake #офник',
    "tt5": 'Bobby Theo von 😭🔥‼️ #xbycba #memes #triplet #fyp #foryou',
    "tt6": 'Bro said heath bar #lamesj #podcast',
    "tt7": 'Japan is turning talking Santa into electricity',
    "tt8": 'Lil bro doesn’t know…. #333 #larp #sinister #symbols #larping…',
    "tt9": 'MO HATE NO CRUELTY LOVE EVERYONE',
    "tt10": 'Same shirt btw ｜ SONG： NAVA CAIDO - Slowed by Minx #tompearl…',
    "tt11": 'nick eh 30 tribute #nickeh30 #gta #gta6 #rockstargames #edit',
    "tt12": 'ts tik tok for da BOİZZZZ ☠️🥶👌',
    "tt13": 'буква z это движуха #движуха #троекратноеура #путин',
    "tt14": 'было потненько #мопс #Roblox #семья #мем #УкрадиЯйцо #fyp…',
    "tt15": 'какой милашка💕💕#Путин #путин #Россия #цундере #милашка #мили…',
    "tt16": 'песня тамам для фанатов человечности #человечность #мем',
    "tt17": 'это ровно #марат #словопацана #настоящий #балди #эдит…',
    "homelander": "Смех Хоумлендера — БЕЗ ЗВУКА (строго)",
    "vlad_z": "Влад прислал видос z.mp4",
}

VIDEO_NOTES: dict[str, str] = {
    "homelander": "Это видео специально идёт вообще БЕЗ звука: ни дорожки, ни музыки фона!",
    "vlad_z": "Исходная дорожка громкая; в игре её звук приглушён.",
}


# Эдит после победы над Навальным в шахматах (`assets/memes/chess/edit.mp4`).
# Режим `fullscreen`: без рамок, кнопок и подсказок; пропуск — любой клавишей или кликом.
CHESS_EDIT_VIDEO_ID = "chess_edit"
FULLSCREEN_SKIP_GUARD = 0.4   # первые доли секунды не скипаем: клик, которым выиграна партия, не должен сразу пропустить эдит


def load_video_manifest() -> dict[str, dict]:
    p = asset("generated", "videos", "manifest.json")
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


# Анимация «выпил рюмку» из бара (`assets/drink/drink-cheers-and-drink-but-kinda-faster.webm`):
# заранее нарезанные PNG-кадры С ПРОЗРАЧНОСТЬЮ (рука игрока справа внизу, без фона!).
# ВНИМАНИЕ про исходник: сам .webm (VP9, alpha_mode=1) декодируется ffmpeg в yuv420p
# БЕЗ альфа-плоскости — фон там сплющен в белый, поэтому кадры честно нарезаны из
# одноимённого .gif той же анимации, где прозрачность настоящая (см. tools/prepare_assets.py).
DRINK_CHEERS_VIDEO_ID = "drink_cheers"


def open_drink_cheers_stream() -> VideoStream | None:
    """Открывает поток анимации питья из бара; None, если подготовленного файла нет."""
    entry = load_video_manifest().get(DRINK_CHEERS_VIDEO_ID)
    if not entry:
        return None
    return VideoStream(DRINK_CHEERS_VIDEO_ID, entry)


class VideoStream:
    """Читает кадры заданного видео из готового `.bin` файла по смещениям из манифеста."""

    def __init__(self, vid_id: str, entry: dict, base_dir: Path | None = None) -> None:
        self.vid_id = vid_id
        self.entry = entry
        self.base_dir = base_dir or asset("generated", "videos")
        self.fps = float(entry.get("fps", 12.0)) or 12.0
        self.frame_w = int(entry.get("frame_w", 256))
        self.frame_h = int(entry.get("frame_h", 256))
        self.offsets: list[list[int]] = list(entry.get("frames", []))
        self.count = int(entry.get("count", len(self.offsets))) or len(self.offsets)
        self.duration = float(entry.get("duration", 0.0)) or (self.count / self.fps)
        self.audio_rel = entry.get("audio")      # None для homelander! Строка 'audio/<id>.ogg' для остальных (кроме если None).
        self.has_audio = bool(self.audio_rel) and self.audio_rel is not None
        # Кадры с настоящей прозрачностью (PNG, формат "png" / флаг alpha): их НЕЛЬЗЯ
        # грузить через convert() — тот гасит альфу в непрозрачный чёрный прямоугольник.
        self.alpha = bool(entry.get("alpha")) or str(entry.get("frame_format", "")).lower() in ("png", "png_alpha", "rgba")
        self.loud = bool(entry.get("loud", False))
        self.file_path = self.base_dir / str(entry["file"])
        self._fh = open(self.file_path, "rb") if self.file_path.exists() else None
        self.last_index: int = -1
        self.last_frame: pygame.Surface | None = None
        self.closed = False

    @property
    def effective_end(self) -> float:
        if self.count <= 0:
            return self.duration
        return min(self.duration, self.count / self.fps)

    def frame_at(self, t: float) -> pygame.Surface | None:
        if self._fh is None or self.count <= 0 or self.closed:
            return self.last_frame
        t_clamped = max(0.0, min(self.effective_end - 0.001, float(t)))
        idx = max(0, min(self.count - 1, int(t_clamped * self.fps)))
        if idx != self.last_index or self.last_frame is None:
            off, ln = self.offsets[idx]
            self._fh.seek(int(off))
            data = self._fh.read(int(ln))
            if len(data) == ln and ln > 4:
                if getattr(self, "alpha", False):
                    # Прозрачный кадр: convert_alpha() СОХРАНЯЕТ альфу (SRCALPHA).
                    # Обычный convert() здесь дал бы чёрный фон вместо прозрачного!
                    surf = pygame.image.load(io.BytesIO(data), "frame.png").convert_alpha()
                else:
                    surf = pygame.image.load(io.BytesIO(data), "frame.jpg").convert()
                self.last_frame = surf
                self.last_index = idx
        return self.last_frame

    def close(self) -> None:
        if self._fh is not None and not self.closed:
            try:
                self._fh.close()
            except OSError:
                pass
        self.closed = True


class VideoOverlay:
    """Окно видеоплеера. Работает и как «кинотеатр» из меню, и как ТикТок-вторжение в бою.

    Режимы (`mode`):
      - `"cinema"` — запуск из меню «Видео» / «Влад». Музыка паузится на время просмотра;
        если `audio is None` (Homelander), в плеере полная тишина (строго без звука).
      - `"fullscreen"` — эдит на весь экран (Навальный, шахматы): чёрный холст, видео по центру
        с чёрными полями, никаких рамок/кнопок/подсказок; любая клавиша или клик — пропуск.
      - `"tiktok"` — редкое вторжение ТикТок-видео прямо посреди боя: часы босса и музыки СТОЯТ
        (об этом заботится вызывающий BattleScene), звук видео на выделенном `Channel(2)` (если видео
        со звуком). После завершения/закрытия звук канала 2 гарантированно останавливается!
    """

    def __init__(
        self,
        app,
        vid_id: str,
        mode: str = "cinema",
        on_close=None,
        max_duration: float | None = None,
        start_offset: float = 0.0,
        tutorial_mode: bool = False,
        skip_after: float = TIKTOK_SKIP_AFTER,
    ) -> None:
        self.app = app
        # Сколько секунд обязательного просмотра до пропуска (10 во вторжениях, 30 — у Навального).
        self.skip_after = float(skip_after)
        self.vid_id = str(vid_id)
        self.mode = mode
        # Только в обучении: автоматический отсчёт обязательного просмотра выключен —
        # пропуск открывается только кликами по реакциям (по 0.5 с каждый).
        self.tutorial_mode = bool(tutorial_mode)
        self.on_close = on_close
        self.manifest = load_video_manifest()
        entry = self.manifest.get(self.vid_id)
        self.valid = entry is not None
        self.stream = VideoStream(self.vid_id, entry) if entry else None
        self.t = max(0.0, float(start_offset))
        self.max_duration = max_duration
        self.paused = False
        self.elapsed_real = 0.0
        self.closed = False
        self.audio_channel_used: int = 2
        self.emote_timer = 0.0
        self.reaction_counts = {name: 0 for name in TIKTOK_REACTIONS}
        self.reaction_skip_bonus = 0.0   # суммарно срезанные реакциями секунды (по 0.5 за клик)
        # Всплывающие «-0.5с» — ТОЛЬКО в момент клика по реакции (лёгкий подъём и затухание):
        self._reaction_floaters: list[dict] = []
        self._buttons: list[Button] = []
        self._was_music_playing = False

        # Музыку ставим на паузу на время любого видеоплеера, чтобы звук видео шёл чисто
        # (особенно важно для homelander — строго БЕЗ звука!). Восстанавливаем только
        # ту паузу, которую поставили сами: чужую паузу после закрытия не снимаем.
        md = getattr(app, "music", None)
        if md is not None:
            self._was_music_playing = bool(md.playing and not md.paused)
            md.pause()

        # Сразу кадр подгружаем и включаем правильный звук (или гарантированную тишину для homelander)
        if self.stream is not None:
            self.stream.frame_at(self.t)
            if self.stream.audio_rel:
                # Громкость всегда 1.0: приглушение громких дорожек делает сам `play_video_audio` (×0.4 при loud).
                app.sounds.play_video_audio(self.stream.audio_rel, loud=self.stream.loud, volume=1.0)
            else:
                # Строго без звука: канал видео тоже обнуляем!
                app.sounds.stop_video_audio()

    def _limit_end(self) -> float:
        if self.stream is None:
            return 1.0
        base_end = self.stream.effective_end
        if self.max_duration is not None:
            return min(base_end, self.t0_limit_end())
        return base_end

    def t0_limit_end(self) -> float:
        return float(self.max_duration) if self.max_duration is not None else 999999.0

    def skip_threshold(self) -> float:
        """Сколько секунд надо реально смотреть, прежде чем откроется пропуск (реакции срезают по 0.5 с)."""
        return max(0.0, float(getattr(self, "skip_after", TIKTOK_SKIP_AFTER))
                   - float(getattr(self, "reaction_skip_bonus", 0.0)))

    def can_skip(self) -> bool:
        """Можно ли уже пропустить ТикТок (обязательное время с учётом скидки за реакции вышло)."""
        return self.mode == "tiktok" and not self.closed and self.elapsed_real >= self.skip_threshold()

    def close(self, reason: str = "closed") -> None:
        if self.closed:
            return
        self.closed = True
        # Останавливаем звук видео строго на его выделенном канале!
        self.app.sounds.stop_video_audio()
        if self.stream is not None:
            self.stream.close()

        # Возвращаем музыку (кроме случая, когда её вызвали остановить извне)
        md = getattr(self.app, "music", None)
        if md is not None and self._was_music_playing:
            md.resume()
        if self.on_close is not None:
            cb = self.on_close
            self.on_close = None
            cb(self, reason)

    def update(self, dt: float, input_state) -> bool:
        """Шаг времени. Возвращает True, когда плеер закрыт и его можно удалить из сцены."""
        if self.closed:
            return True
        # В обучении автоматический отсчёт выключен: время не идёт само,
        # пропуск открывается только реакциями (иначе игрок просто ждёт 10 с).
        if not getattr(self, "tutorial_mode", False):
            self.elapsed_real += dt
        # Всплывающие «-0.5с» живут 0.9 секунды и сами гаснут:
        if self._reaction_floaters:
            for fl in self._reaction_floaters:
                fl["t"] += dt
            self._reaction_floaters = [f for f in self._reaction_floaters if f["t"] < 0.9]
        sw, sh = self.app.canvas.get_size()

        # Клавиши управления
        if self.mode == "cinema" and input_state.esc_pressed():
            self.close("esc")
            return True

        if self.mode == "fullscreen":
            # Пропуск любой клавишей или кнопкой мыши (нигде не подсказывается).
            if self.elapsed_real >= FULLSCREEN_SKIP_GUARD and (
                    input_state.key_presses or input_state.pressed_mouse):
                self.close("skip")
                return True
            self.t += dt
            if self.t >= self.effective_limit_time():
                self.close("finished")
                return True
            return False

        if self.mode == "tiktok":
            if self.elapsed_real >= self.skip_threshold() and (input_state.esc_pressed() or input_state.space_pressed()):
                self.close("skip")
                return True
            if input_state.mouse_pressed(1):
                for name, rect in self._reaction_rects(sw, sh):
                    if rect.collidepoint(input_state.mouse_pos):
                        self.reaction_counts[name] += 1
                        # Каждая реакция молча срезает полсекунды обязательного просмотра:
                        self.reaction_skip_bonus = min(
                            float(self.skip_after), self.reaction_skip_bonus + TIKTOK_REACTION_SKIP_BONUS)
                        # Игроку об этом ничего не объясняют: лишь в момент клика всплывает «-0.5с»:
                        self._reaction_floaters.append({"x": float(rect.centerx), "y": float(rect.y - 8), "t": 0.0})
                        self.app.emote_sys.emit([name], rect.centerx, rect.centery,
                                                count=6, spread_x=18, speed=130, up_bias=-160,
                                                life=1.6, scale=1.0, world_space=False)
                        self.app.sounds.play_synth("ui_click", volume=0.6, cooldown=0.03, category="ui")
                        break
                if self.elapsed_real >= self.skip_threshold() and self._skip_rect(sw, sh).collidepoint(input_state.mouse_pos):
                    self.close("skip")
                    return True

        if self.mode == "cinema":
            if input_state.space_pressed():
                self._toggle_pause()
            if input_state.scancode_pressed(pygame.KSCAN_LEFT):
                self.seek(self.t - 3.0)
            if input_state.scancode_pressed(pygame.KSCAN_RIGHT):
                self.seek(self.t + 3.0)
        # Считаем эффективную длительность показа: для ТикТока ограничиваем `max_duration` СТАРТА+лимит!
        # ВНИМАНИЕ: `max_duration` задаётся как лимит длительности ПРОСМОТРА от начала таймлайна (обычно 0).
        # Если задан абсолютный предел на шкале видео — используем его:
        if not self.paused:
            self.t += dt
            end = self.effective_limit_time()
            if self.t >= end:
                # Homelander короткий (2.1с), остальные режимы ведут себя так же — закрываемся сами:
                self.close("finished")
                return True

        # Кнопки (строим в draw и проверяем здесь по последним rect)
        handle_buttons(self._buttons, self.app)
        if self.closed:
            return True

        # Эмоции-реакции зрителей при просмотре мемов (в координатах ЭКРАНА!)
        self.emote_timer -= dt
        if self.emote_timer <= 0.0 and self.app.emote_sys is not None:
            self.emote_timer = 0.8
            names = ["laughing", "yay", "eyes-hearts", "shocked"] if not (self.stream and self.stream.loud) else ["SOshocked", "scared", "veryscared", "dead"]
            self.app.emote_sys.emit(names, sw * 0.5, sh - 110, count=3, spread_x=220, spread_y=10,
                                   speed=80, up_bias=-110, life=2.0, scale=1.0, grav=90, world_space=False)
        return self.closed

    def effective_limit_time(self) -> float:
        if self.stream is None:
            return 1.0
        end = self.stream.effective_end
        if self.max_duration is not None:
            # max_duration — максимальная секунда шкалы, до которой крутим видео:
            end = min(end, float(self.max_duration))
        return max(0.05, end)

    def _toggle_pause(self) -> None:
        self.paused = not self.paused
        if self.paused:
            # Пауза в плеере останавливает канал видео (не тратит батарею)
            self.app.sounds.stop_video_audio()
        elif self.stream is not None and self.stream.audio_rel:
            # Перезапускает звук с текущего момента приблизительно нельзя на Sound без среза,
            # поэтому пускаем дорожку видео заново с остатка, если она короче или с начала:
            # точнее — просто продолжаем с начала звука клипа и сбрасываем кадр синхронно!
            self.t = max(0.0, self.t)
            self.app.sounds.play_video_audio(self.stream.audio_rel, loud=self.stream.loud)

    def seek(self, new_t: float) -> None:
        end = self.effective_limit_time()
        self.t = max(0.0, min(max(0.0, end - 0.05), float(new_t)))
        if self.stream is not None and self.stream.audio_rel and not self.paused:
            # Для коротких мемов при перемотке перезапускаем дорожку с начала, чтобы звук не улетал
            self.app.sounds.play_video_audio(self.stream.audio_rel, loud=self.stream.loud)
            self.t = 0.0 if new_t <= 0.0 else self.t

    def _reaction_rects(self, sw, sh):
        phone = pygame.Rect(0, 0, 324, 548)
        phone.center = (sw // 2, sh // 2 + 6)
        return [(name, pygame.Rect(phone.right + 23, phone.y + 89 + i * 78, 62, 62))
                for i, name in enumerate(TIKTOK_REACTIONS)]

    def _skip_rect(self, sw, sh):
        return pygame.Rect(sw // 2 + 205, sh // 2 + 190, 250, 46)

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        if self.stream is None:
            return
        th = current_theme(self.app.settings)
        sw, sh = surf.get_width(), surf.get_height()
        mx, my = self.app.input.mouse_pos

        if self.mode == "fullscreen":
            self._draw_fullscreen(surf, sw, sh)
            return

        if self.mode == "tiktok":
            # Фон боя затемняем лёгким полупрозрачным слоем — видно, что бой СТОИТ на паузе!
            veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            veil.fill((12, 8, 24, 155))
            surf.blit(veil, (0, 0))
            # Телефон ТикТок в центре — вертикальная рамка 318x548
            phone = pygame.Rect(0, 0, 324, 548)
            phone.center = (sw // 2, sh // 2 + 6)
            draw_round_panel(surf, phone, fill=(18, 18, 28), border=(244, 100, 186), radius=24, width=4, shadow=True)
            # Сам кадр видео внутри экрана телефона (сохраняем пропорции!)
            scr_rect = pygame.Rect(phone.x + 12, phone.y + 26, phone.w - 24, phone.h - 106)
            self._blit_video_frame(surf, scr_rect)

            # Боковая колонка сердечек и кнопка паузы/закрытия (как в ТикТок!)
            for em_name, rect in self._reaction_rects(sw, sh):
                hovered = rect.collidepoint((mx, my))
                # В обучении реакции подсвечены: именно на них надо нажимать.
                tut = bool(getattr(self, "tutorial_mode", False))
                draw_round_panel(surf, rect, fill=th["panel_hover"] if hovered else th["panel"],
                                 border=(255, 210, 90) if tut else (th["accent"] if hovered else th["border"]),
                                 radius=14, width=3 if tut else 2, shadow=False)
                es = self.app.assets.emote_surf(em_name, 2)
                surf.blit(es, es.get_rect(center=rect.center))
                draw_text(surf, self.app.fonts.current(18, bold=True), str(self.reaction_counts[em_name]),
                          (rect.right + 12, rect.centery), th["text"], anchor="midleft")
            if getattr(self, "tutorial_mode", False):
                # Прямая подсказка в интерфейсе тиктока (только обучение): время само не идёт.
                hint_rects = self._reaction_rects(sw, sh)
                if hint_rects:
                    first = hint_rects[0][1]
                    draw_text(surf, self.app.fonts.current(15, bold=True),
                              "Нажимай на реакции справа!", (first.centerx, first.y - 30),
                              (255, 220, 110), anchor="center", outline=2)
                    draw_text(surf, self.app.fonts.current(13),
                              "Каждая реакция открывает пропуск быстрее", (first.centerx, first.y - 10),
                              (255, 240, 190), anchor="center", outline=2)
            # Никаких постоянных подсказок: «-0.5с» появляется лишь всплывающим текстом
            # ровно в момент клика по реакции — и сразу угасает:
            for fl in self._reaction_floaters:
                k = fl["t"] / 0.9
                txt = self.app.fonts.current(14, bold=True).render("-0.5с", True, (140, 240, 170))
                txt = apply_alpha_safe(txt, max(0, int(255 * (1.0 - k))))
                surf.blit(txt, txt.get_rect(center=(int(fl["x"]), int(fl["y"] - 30 * k))))
            skip_rect = self._skip_rect(sw, sh)
            remaining = max(0.0, self.skip_threshold() - self.elapsed_real)
            if remaining > 0:
                label = f"Пропуск через {int(remaining + 0.999)} с"
                draw_round_panel(surf, skip_rect, fill=th["panel"], border=th["border"], radius=10, width=1, shadow=False)
                draw_text(surf, self.app.fonts.current(14), label, skip_rect.center, th["muted"], anchor="center")
            else:
                self._buttons = [Button(skip_rect, "Пропустить [Esc / Пробел]", lambda: self.close("skip"),
                                        style="primary", font_size=14, button_id="tiktok_skip")]
            # Полоса прогресса снизу телефона
            end = max(0.01, self.effective_limit_time())
            frac = max(0.0, min(1.0, self.t / end))
            bar_r = pygame.Rect(phone.x + 18, phone.bottom - 64, phone.w - 36, 6)
            pygame.draw.rect(surf, (70, 70, 90), bar_r, border_radius=3)
            if frac > 0:
                pygame.draw.rect(surf, (255, 90, 170), (bar_r.x, bar_r.y, max(4, int(bar_r.w * frac)), bar_r.h), border_radius=3)

            if remaining > 0:
                self._buttons = []
        else:
            # Режим кинотеатра
            veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            veil.fill((8, 10, 20, 215))
            surf.blit(veil, (0, 0))
            # Звуковой статус-плашка справа от плеера / над окном:
            win = pygame.Rect(60, 54, sw - 120, sh - 122)
            draw_round_panel(surf, win, fill=th["panel"], border=th["border"], radius=18, width=3, shadow=True)
            title = VIDEO_TITLES.get(self.vid_id, self.vid_id)
            draw_text(surf, fit_font(self.app.fonts, title, 22, 660, bold=True), title, (win.x + 24, win.y + 14), th["text"])

            badge = ""
            badge_col = th["accent2"]
            if self.stream.audio_rel is None:
                badge = "РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)"
                badge_col = (120, 245, 165)
            elif self.stream.loud:
                badge = "РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН"
                badge_col = (255, 110, 110)
            else:
                badge = "СО ЗВУКОМ (звук на выделенном канале видео)"
            draw_text(surf, fit_font(self.app.fonts, badge, 14, 380, bold=True), badge, (win.right - 24, win.y + 22), badge_col, anchor="topright")

            scr_rect = pygame.Rect(win.x + 24, win.y + 58, win.w - 48, win.h - 152)
            self._blit_video_frame(surf, scr_rect)

            end = max(0.01, self.effective_limit_time())
            t_show = min(self.t, end)
            draw_text(surf, self.app.fonts.current(16),
                      f"{format_clock(t_show)} / {format_clock(end)}   {'[Пауза]' if self.paused else '[Идёт показ]'}",
                      (win.x + 26, win.bottom - 86), th["text"])

            self._buttons = [
                Button((win.x + 24, win.bottom - 52, 150, 34), "Пауза [Пробел]" if not self.paused else "Играть [Пробел]", self._toggle_pause, font_size=15),
                Button((win.x + 186, win.bottom - 52, 150, 34), "В начало [<-]", lambda: self.seek(0.0), font_size=15),
                Button((win.right - 204, win.bottom - 52, 180, 34), "Закрыть [Esc]", lambda: self.close("btn"), font_size=15),
            ]

        draw_buttons(surf, self._buttons, self.app)

    def _draw_fullscreen(self, surf: pygame.Surface, sw: int, sh: int) -> None:
        """Чистый кадр: чёрный фон, видео вписано по большей стороне (поля — чёрные)."""
        surf.fill((0, 0, 0))
        self._buttons = []
        fr = self.stream.frame_at(self.t) if self.stream is not None else None
        if fr is None:
            return
        fw, fh = fr.get_width(), fr.get_height()
        sc = min(sw / max(1, fw), sh / max(1, fh))
        if abs(sc - 1.0) > 0.01:
            img = pygame.transform.smoothscale(fr, (max(1, int(round(fw * sc))), max(1, int(round(fh * sc)))))
        else:
            img = fr
        surf.blit(img, img.get_rect(center=(sw // 2, sh // 2)))

    def _blit_video_frame(self, surf: pygame.Surface, area: pygame.Rect) -> None:
        fr = self.stream.frame_at(self.t) if self.stream is not None else None
        # Тёмный фон «боковушек» под пропорции видео
        pygame.draw.rect(surf, (14, 14, 22), area, border_radius=8)
        if fr is None:
            draw_text(surf, self.app.fonts.current(20), "Кадр не найден...", area.center, (220, 220, 220), anchor="center")
            return
        sc = min(area.w / max(1, fr.get_width()), area.h / max(1, fr.get_height()))
        dw = max(8, int(round(fr.get_width() * sc)))
        dh = max(8, int(round(fr.get_height() * sc)))
        # Сглаживание важно для 12 fps-кадров: nearest-neighbour превращал каждый
        # исходный пиксель в крупный квадрат. smoothscale работает только для текущего
        # кадра и не создаёт кэша из всех кадров видео.
        scaled = pygame.transform.smoothscale(fr, (dw, dh)) if abs(sc - 1.0) > 0.01 else fr
        r = scaled.get_rect(center=area.center)
        surf.blit(scaled, r)
        # Тонкая рамка вокруг собственно кадра
        pygame.draw.rect(surf, (255, 255, 255), r, width=1)
