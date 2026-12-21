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
- `friend-vlad/z.mp4` (ключ `"vlad_z"`) — ОЧЕНЬ ГРОМКИЙ (`loud: True`). Закодирован без снижения громкости
  и играется на громкости 1.0 при приглушённой музыке. Перед стартом показывается вежливое предупреждение.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import pygame

from game.core.config import asset
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, format_clock, wrap_text
from game.ui.widgets import fit_font
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

# Все 9 видео в порядке их показа в музее видео:
VIDEO_IDS: tuple[str, ...] = ("5", "9", "10", "14", "15", "16", "17", "homelander", "vlad_z")

VIDEO_TITLES: dict[str, str] = {
    "5": "Вставка №5 — чат улетает в космос",
    "9": "Вставка №9 — короткий мем на весь зал",
    "10": "Вставка №10 — мем на пятнадцать секунд",
    "14": "Вставка №14 — длинный реплик без тормозов",
    "15": "Вставка №15 — когда Сергей пишет «окакъ»",
    "16": "Вставка №16 — эмоции зашкаливают",
    "17": "Вставка №17 — классика вечерних чатов",
    "homelander": "Смех Хоумлендера — БЕЗ ЗВУКА (строго)",
    "vlad_z": "Влад прислал видос z.mp4 — ОЧЕНЬ ГРОМКО!!",
}

VIDEO_NOTES: dict[str, str] = {
    "homelander": "Это видео специально идёт вообще БЕЗ звука: ни дорожки, ни музыки фона!",
    "vlad_z": "ВНИМАНИЕ: видео специально очень громкое! Снизьте звук на колонках, если нужно.",
}


def load_video_manifest() -> dict[str, dict]:
    p = asset("generated", "videos", "manifest.json")
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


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
    ) -> None:
        self.app = app
        self.vid_id = str(vid_id)
        self.mode = mode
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
        self._buttons: list[Button] = []
        self._was_music_playing = False

        # Музыку ставим на паузу на время любого видеоплеера, чтобы звук видео шёл чисто
        # (особенно важно для homelander — строго БЕЗ звука!). Запомним, что она была активна.
        md = getattr(app, "music", None)
        if md is not None:
            self._was_music_playing = bool(md.playing)
            md.pause()

        # Сразу кадр подгружаем и включаем правильный звук (или гарантированную тишину для homelander)
        if self.stream is not None:
            self.stream.frame_at(self.t)
            if self.stream.audio_rel:
                vol = 1.0 if self.stream.loud else 1.0
                app.sounds.play_video_audio(self.stream.audio_rel, loud=self.stream.loud, volume=vol)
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
        self.elapsed_real += dt
        th = current_theme(self.app.settings)
        sw, sh = self.app.canvas.get_size()

        # Клавиши управления
        if input_state.esc_pressed():
            self.close("esc")
            return True

        if self.mode == "cinema":
            if input_state.space_pressed():
                self._toggle_pause()
            if input_state.scancode_pressed(pygame.KSCAN_LEFT):
                self.seek(self.t - 3.0)
            if input_state.scancode_pressed(pygame.KSCAN_RIGHT):
                self.seek(self.t + 3.0)
        else:
            # В ТикТок-вторжении можно быстро закрыть мешающий мем клавишей Пробел (или досмотреть пару секунд)
            if self.elapsed_real >= 1.5 and (input_state.space_pressed() or input_state.mouse_pressed(3)):
                self.close("skip")
                return True

        # Считаем эффективную длительность показа: для ТикТока ограничиваем `max_duration` СТАРТА+лимит!
        # ВНИМАНИЕ: `max_duration` задаётся как лимит длительности ПРОСМОТРА от начала таймлайна (обычно 0).
        # Если задан абсолютный предел на шкале видео — используем его:
        limit = self.effective_limit_time()
        if not self.paused:
            self.t += dt
            end = self.effective_limit_time()
            if self.t >= end:
                if self.mode == "cinema" and self.vid_id in ("homelander",):
                    # Homelander короткий (2.1с) — на экране плеера после конца закрывается сам!
                    self.close("finished")
                    return True
                if self.mode == "cinema":
                    self.close("finished")
                    return True
                else:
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

    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        if self.stream is None:
            return
        th = current_theme(self.app.settings)
        sw, sh = surf.get_width(), surf.get_height()
        mx, my = self.app.input.mouse_pos

        if self.mode == "tiktok":
            # Фон боя затемняем лёгким полупрозрачным слоем — видно, что бой СТОИТ на паузе!
            veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            veil.fill((12, 8, 24, 155))
            surf.blit(veil, (0, 0))
            # Телефон ТикТок в центре — вертикальная рамка 318x548
            phone = pygame.Rect(0, 0, 324, 548)
            phone.center = (sw // 2, sh // 2 + 6)
            draw_round_panel(surf, phone, fill=(18, 18, 28), border=(244, 100, 186), radius=24, width=4, shadow=True)
            # Слева от телефона — своя аккуратная тёмная карточка (x=24..440, до телефона phone.x=478 зазор 38px!),
            # никаких надписей поверх панелей боя и никакого пересечения с бейджем звука:
            lp_tt = pygame.Rect(24, phone.y, 416, phone.h)
            draw_round_panel(surf, lp_tt, fill=(24, 18, 40), border=(244, 100, 186), radius=20, width=3, shadow=True)
            draw_text(surf, fit_font(self.app.fonts, "ТИКТОК ВРЫВАЕТСЯ В БОЙ!", 23, lp_tt.w - 32, bold=True),
                      "ТИКТОК ВРЫВАЕТСЯ В БОЙ!", (lp_tt.centerx, lp_tt.y + 26), (255, 220, 96), anchor="midtop")

            if self.stream.audio_rel is None:
                bt_s, bcol_s = "БЕЗ ЗВУКА", (120, 245, 165)
            elif self.stream.loud:
                bt_s, bcol_s = "ОЧЕНЬ ГРОМКО!", (255, 96, 110)
            else:
                bt_s, bcol_s = "СО ЗВУКОМ", (160, 216, 255)
            pill = pygame.Rect(lp_tt.centerx - 118, lp_tt.y + 78, 236, 40)
            draw_round_panel(surf, pill, fill=(34, 26, 54), border=bcol_s, radius=12, width=2, shadow=False)
            draw_text(surf, fit_font(self.app.fonts, bt_s, 18, pill.w - 20, bold=True), bt_s, pill.center, bcol_s, anchor="center")

            info_t = VIDEO_TITLES.get(self.vid_id, self.vid_id)
            draw_text_lines(surf, self.app.fonts.current(16, bold=True), info_t, (lp_tt.x + 22, lp_tt.y + 136), lp_tt.w - 44,
                            color=(255, 226, 126), line_height=24, max_lines=3)
            draw_text_lines(
                surf, self.app.fonts.current(14),
                "Часы боя, песни и дропов заморожены — бой стоит!\n\n"
                "Музыка боя поставлена на паузу. После мема бой продолжится с той же секунды трека.",
                (lp_tt.x + 22, lp_tt.y + 226), lp_tt.w - 44, color=(226, 234, 255), line_height=21, max_lines=8)
            # Стикер Сергея (узнаваемый «Ты серьёзно?» с лицом) в свободном низу карточки между текстом и подсказкой:
            st_s = self.app.assets.sergey.get("areyouserious") or self.app.assets.sergey.get("tryingnottolaugh") or self.app.assets.sergey.get("shocked")
            if st_s is not None:
                sc_st = min(92.0 / max(1, st_s.get_width()), 96.0 / max(1, st_s.get_height()))
                im_s = pygame.transform.smoothscale(st_s, (max(1, int(st_s.get_width() * sc_st)), max(1, int(st_s.get_height() * sc_st))))
                surf.blit(im_s, im_s.get_rect(midbottom=(lp_tt.centerx, lp_tt.bottom - 62)))
            draw_text(surf, fit_font(self.app.fonts, "Клик, Esc или Пробел — вернуться в бой", 13, lp_tt.w - 28), "Клик, Esc или Пробел — вернуться в бой",
                      (lp_tt.centerx, lp_tt.bottom - 40), (170, 210, 250), anchor="midtop")

            # Сам кадр видео внутри экрана телефона (сохраняем пропорции!)
            scr_rect = pygame.Rect(phone.x + 12, phone.y + 26, phone.w - 24, phone.h - 106)
            self._blit_video_frame(surf, scr_rect)

            # Боковая колонка сердечек и кнопка паузы/закрытия (как в ТикТок!)
            for i, em_name in enumerate(("eyes-hearts", "laughing", "drunk", "yay")):
                es = self.app.assets.emote_surf(em_name, 3)
                pulse = 1.0 + 0.12 * (1.0 if int((self.t * 4) + i) % 2 == 0 else 0.0)
                rr = es.get_rect(center=(phone.right + 54, phone.y + 120 + i * 78))
                surf.blit(es, rr)
            # Полоса прогресса снизу телефона
            end = max(0.01, self.effective_limit_time())
            frac = max(0.0, min(1.0, self.t / end))
            bar_r = pygame.Rect(phone.x + 18, phone.bottom - 64, phone.w - 36, 6)
            pygame.draw.rect(surf, (70, 70, 90), bar_r, border_radius=3)
            if frac > 0:
                pygame.draw.rect(surf, (255, 90, 170), (bar_r.x, bar_r.y, max(4, int(bar_r.w * frac)), bar_r.h), border_radius=3)

            self._buttons = [
                Button((phone.x + 18, phone.bottom - 50, phone.w - 36, 34), "Хватит мемов! [Esc / Пробел]", lambda: self.close("btn"), font_size=15),
            ]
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
                badge = "РЕЖИМ: ОЧЕНЬ ГРОМКИЙ ЗВУК НА МАКСИМУМ"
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
        scaled = pygame.transform.scale(fr, (dw, dh)) if abs(sc - 1.0) > 0.01 else fr
        r = scaled.get_rect(center=area.center)
        surf.blit(scaled, r)
        # Тонкая рамка вокруг собственно кадра
        pygame.draw.rect(surf, (255, 255, 255), r, width=1)
