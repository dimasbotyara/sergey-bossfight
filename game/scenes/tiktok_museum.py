# -*- coding: utf-8 -*-
"""Музей ТикТоков: боевые экспонаты, закрытые слоты и плавное открытие."""
from __future__ import annotations

import math

import pygame

from game.core.utils import draw_round_panel, draw_text, draw_text_lines, format_clock, get_smooth_scaled
from game.scenes.codex_stats import SmoothScrollbar
from game.scenes.common import BaseScene, draw_bg
from game.scenes.museums import _museum_header_texts
from game.ui.widgets import current_theme, draw_buttons, fit_font, handle_buttons


class TikTokMuseumScene(BaseScene):
    """Коллекция боевых ТикТоков: неоткрытые ролики скрыты, открытые можно пересматривать."""

    name = "tiktok_museum"

    def __init__(self, app, on_back=None) -> None:
        from game.video_player import TIKTOK_VIDEO_IDS, load_video_manifest

        super().__init__(app, title=f"Музей ТикТоков — {len(TIKTOK_VIDEO_IDS)} боевых видео", on_back=on_back)
        self.video_ids = list(TIKTOK_VIDEO_IDS)
        self.manifest = load_video_manifest()
        self.open_t = 0.0
        self.open_duration = 0.30
        self.panel_rect = pygame.Rect(14, 8, 1252, 704)
        self.view_rect = pygame.Rect(14, 78, 1236, 600)
        self.scrollbar = SmoothScrollbar(
            self.view_rect,
            pygame.Rect(1256, 82, 12, 592),
            wheel_step=120.0,
            key_step=110.0,
        )
        rows = (len(self.video_ids) + 2) // 3
        self.scrollbar.set_content_height(rows * 198 + 4)
        self._card_rects: list[tuple[pygame.Rect, str]] = []
        self._thumbs: dict[str, pygame.Surface | None] = {
            vid: self._grab_thumb(vid) if self._is_unlocked(vid) else None
            for vid in self.video_ids
        }

    def _is_unlocked(self, vid_id: str) -> bool:
        data = self.app.profile.data
        return vid_id in data.get("tiktok_videos_seen", {}) or vid_id in data.get("tiktok_last_seen", {})

    def _play_count(self, vid_id: str) -> int:
        try:
            return max(0, int(self.app.profile.data.get("tiktok_videos_seen", {}).get(vid_id, 0)))
        except (TypeError, ValueError):
            return 0

    def _grab_thumb(self, vid: str) -> pygame.Surface | None:
        try:
            from game.video_player import VideoStream

            entry = self.manifest.get(vid)
            if not entry:
                return None
            stream = VideoStream(vid, entry)
            probe = min(1.2, max(0.1, float(entry.get("duration", 2.0)) * 0.25))
            frame = stream.frame_at(probe)
            thumb = frame.copy() if frame is not None else None
            stream.close()
            return thumb
        except Exception:
            return None

    def open_video(self, vid_id: str) -> None:
        if not self._is_unlocked(vid_id) or vid_id not in self.manifest:
            self.app.sounds.play_synth("ui_error", volume=0.45, cooldown=0.15)
            return
        self.app.open_video(vid_id, on_close=None, origin_scene=self)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.open_t = min(self.open_duration + 1.0, self.open_t + max(0.0, float(dt)))
        self.scrollbar.update(dt, inp)
        handle_buttons([self.back_btn], self.app)
        if inp.mouse_pressed(1) and self.view_rect.collidepoint(inp.mouse_pos):
            for rect, vid in self._card_rects:
                if rect.collidepoint(inp.mouse_pos) and self._is_unlocked(vid):
                    self.open_video(vid)
                    break
        if inp.esc_pressed() and self.time > 0.15:
            self.go_back()

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app, variant="bar")
        # Тот же плавный pop-in, что у выбора сложности: масштаб + подъём + ease-out.
        if self.open_t < self.open_duration:
            from game.ui.modal_anim import draw_animated_panel

            draw_animated_panel(
                surf, self.panel_rect, self.open_t, self.open_duration, self._draw_contents,
                veil_alpha=0, start_scale=0.94, slide_y=14.0, pad=0, overshoot=1.2, cache_key=self,
            )
        else:
            self._draw_contents(surf)

    def _draw_contents(self, surf: pygame.Surface) -> None:
        from game.video_player import VIDEO_TITLES

        th = current_theme(self.app.settings)
        fm = self.app.fonts
        unlocked_count = sum(self._is_unlocked(vid) for vid in self.video_ids)

        draw_round_panel(surf, (14, 8, 1252, 64), fill=th["panel"], border=(236, 122, 196), radius=12, width=2, shadow=True)
        draw_buttons(surf, [self.back_btn], self.app)
        _museum_header_texts(
            surf, self.app, f"Музей ТикТоков: {unlocked_count}/{len(self.video_ids)} собрано",
            "Новые и давние ролики выпадают чаще", (255, 214, 238), (255, 206, 232),
        )

        self._card_rects = []
        scroll_y = int(round(self.scrollbar.scroll_y))
        surf.set_clip(self.view_rect)
        try:
            for i, vid in enumerate(self.video_ids):
                col, row = i % 3, i // 3
                rect = pygame.Rect(22 + col * 412, 82 + row * 198 - scroll_y, 402, 188)
                self._card_rects.append((rect, vid))
                if rect.bottom < self.view_rect.top or rect.top > self.view_rect.bottom:
                    continue
                unlocked = self._is_unlocked(vid)
                border = (244, 100, 186) if unlocked else th["border"]
                draw_round_panel(
                    surf, rect, fill=th["panel"] if unlocked else th["bg"], border=border,
                    radius=14, width=2 if unlocked else 1, shadow=unlocked,
                )

                preview = pygame.Rect(rect.x + 12, rect.y + 12, 116, 118)
                pygame.draw.rect(surf, (10, 12, 20), preview, border_radius=8)
                if unlocked:
                    thumb = self._thumbs.get(vid)
                    if thumb is not None:
                        scale = min((preview.w - 6) / thumb.get_width(), (preview.h - 6) / thumb.get_height())
                        tw, thh = max(1, int(thumb.get_width() * scale)), max(1, int(thumb.get_height() * scale))
                        surf.blit(get_smooth_scaled(thumb, (tw, thh)), (preview.centerx - tw // 2, preview.centery - thh // 2))
                    draw_text(surf, fm.current(28, bold=True), "▶", preview.center, (255, 220, 240), anchor="center", outline=2)
                else:
                    # Незакрытый экспонат не раскрывает ни превью, ни название.
                    pygame.draw.arc(
                        surf, th["muted"], (preview.centerx - 11, preview.centery - 20, 22, 24),
                        0, math.pi, 3,
                    )
                    lock = pygame.Rect(preview.centerx - 15, preview.centery - 4, 30, 26)
                    draw_round_panel(surf, lock, fill=th["panel"], border=th["muted"], radius=5, width=2, shadow=False)
                pygame.draw.rect(surf, border, preview, width=1, border_radius=8)

                play_rect = pygame.Rect(rect.x + 12, rect.y + 136, 116, 34)
                draw_round_panel(
                    surf, play_rect, fill=(236, 122, 196) if unlocked else th["panel"], border=border,
                    radius=8, width=1, shadow=False,
                )
                play_label = "▶ Смотреть" if unlocked else "Закрыто"
                draw_text(
                    surf, fit_font(fm, play_label, 13, play_rect.w - 10, bold=True), play_label,
                    play_rect.center, (24, 20, 34) if unlocked else th["muted"], anchor="center",
                )

                tx, text_w = rect.x + 140, rect.w - 152
                if unlocked:
                    title = VIDEO_TITLES.get(vid, vid)
                    draw_text_lines(surf, fm.current(12, bold=True), title, (tx, rect.y + 12), text_w,
                                    color=(255, 224, 150), line_height=16, max_lines=3)
                    count = self._play_count(vid)
                    badge = f"Собрано · показов: {count}" if count else "Собрано в бою"
                    draw_text(surf, fit_font(fm, badge, 12, text_w, bold=True), badge, (tx, rect.y + 66), (174, 238, 184))
                    duration = float(self.manifest.get(vid, {}).get("duration", 0.0))
                    duration_text = f"Длительность: {format_clock(duration)} ({duration:.1f} с)"
                    draw_text(surf, fit_font(fm, duration_text, 11, text_w), duration_text, (tx, rect.y + 90), (198, 212, 244))
                    draw_text_lines(surf, fm.current(11), "Открывается при ТикТок-вторжении во время настоящего боя.",
                                    (tx, rect.y + 116), text_w, color=(210, 220, 244), line_height=14, max_lines=4)
                else:
                    draw_text(surf, fm.current(14, bold=True), "Ещё не собрано", (tx, rect.y + 16), th["muted"])
                    draw_text_lines(surf, fm.current(12), "Сражайся с Сергеем: новые ролики появляются чаще, но старые тоже могут вернуться.",
                                    (tx, rect.y + 52), text_w, color=th["muted"], line_height=17, max_lines=5)
                    draw_text(surf, fm.current(11), f"Слот коллекции: {i + 1}/{len(self.video_ids)}", (tx, rect.y + 150), th["muted"])
        finally:
            surf.set_clip(None)

        self.scrollbar.draw(surf, th, self.app.input.mouse_pos)
