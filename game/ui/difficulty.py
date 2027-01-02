"""Общий модальный выбор сложности для меню и настроек."""
import pygame

from game.core.config import DIFFICULTIES, DIFFICULTY_DESCRIPTIONS, DIFFICULTY_LABELS
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.ui.modal_anim import draw_animated_panel, ease_out_cubic
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons


class DifficultyOverlay:
    def __init__(self, app):
        self.app = app
        self.closed = False
        self.open_t = 0.0
        self.open_duration = 0.28
        self.panel_rect = pygame.Rect(260, 88, 760, 580)
        self.buttons = [Button((300, 210 + i * 88, 700, 46), DIFFICULTY_LABELS[key],
                               lambda k=key: self.choose(k), style='normal', font_size=18,
                               button_id=f'difficulty_{key}')
                        for i, key in enumerate(DIFFICULTIES)]
        self.buttons.append(Button((888, 108, 116, 36), 'Назад', self.close,
                                   style='dark', font_size=14, button_id='difficulty_close'))

    def choose(self, key):
        self.app.settings.set('difficulty', key)
        self.app.sounds.play_synth('ui_toggle', volume=0.8)
        self.closed = True

    def close(self):
        self.closed = True

    def update(self, inp, dt: float = 1.0 / 60.0):
        self.open_t = min(self.open_duration + 1.0, self.open_t + max(0.0, float(dt)))
        if inp.esc_pressed():
            self.close()
        else:
            handle_buttons(self.buttons, self.app)

    def _draw_body(self, surf):
        th = current_theme(self.app.settings)
        draw_round_panel(surf, self.panel_rect, fill=th['panel'], border=th['accent'], radius=18, width=3, shadow=True)
        draw_text(surf, self.app.fonts.current(24, bold=True), 'Выбери сложность', (300, 108), th['text'])
        draw_text_lines(
            surf, self.app.fonts.current(13),
            'Чем выше сложность, тем больше HP у Сергея, больнее урон, быстрее снаряды '
            'и больше атак разом. Множители — от «Честного 67».',
            (300, 154), 700, color=th['muted'], line_height=16, max_lines=2,
        )
        # Раскрывающийся разделитель под заголовком
        div_e = ease_out_cubic(self.open_t / max(0.01, self.open_duration))
        half_w = int(330 * div_e)
        if half_w > 2:
            pygame.draw.line(surf, th['border'], (640 - half_w, 201), (640 + half_w, 201), 1)
        for b, key in zip(self.buttons, DIFFICULTIES):
            b.style = 'primary' if key == self.app.settings.get('difficulty') else 'normal'
        draw_buttons(surf, self.buttons[:len(DIFFICULTIES)], self.app)
        for b, key in zip(self.buttons, DIFFICULTIES):
            draw_text_lines(surf, self.app.fonts.current(13), DIFFICULTY_DESCRIPTIONS[key],
                            (b.rect.x + 10, b.rect.bottom + 7), b.rect.w - 20,
                            color=th['text'], line_height=15, max_lines=2)
        draw_buttons(surf, [self.buttons[-1]], self.app)

    def draw(self, surf):
        draw_animated_panel(
            surf, self.panel_rect, self.open_t, self.open_duration, self._draw_body,
            veil_alpha=190, veil_color=(4, 4, 12), start_scale=0.89, slide_y=20.0, cache_key=self,
        )
