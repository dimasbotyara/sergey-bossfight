"""Модальный выбор разрешения экрана (в том же духе, что и выбор сложности)."""
import pygame

from game.core.config import CANVAS_H, CANVAS_W
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.ui.modal_anim import draw_animated_panel, ease_out_cubic
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

MAX_SIZES = 12      # две колонки по шесть строк


class ResolutionOverlay:
    """`on_pick(None)` — «Авто по экрану», `on_pick((w, h))` — конкретный размер."""

    def __init__(self, app, options, desktop, on_pick):
        self.app = app
        self.desktop = tuple(desktop)
        self.on_pick = on_pick
        self.closed = False
        self.open_t = 0.0
        self.open_duration = 0.28
        options = list(options)
        current = self._manual_size()
        while len(options) > MAX_SIZES:                 # выбрасываем самые мелкие, но не выбранный
            options.remove(next(size for size in options if size != current))
        self.auto_button = Button((330, 176, 620, 50), '', lambda: self.choose(None),
                                  style='normal', font_size=18, button_id='resolution_auto')
        self.size_buttons = {
            size: Button((330 + (i % 2) * 320, 252 + (i // 2) * 56, 300, 44), self._label(size),
                         lambda s=size: self.choose(s), style='normal', font_size=16,
                         button_id=f'resolution_{size[0]}x{size[1]}')
            for i, size in enumerate(options)
        }
        self.footer_y = 252 + (len(options) + 1) // 2 * 56 + 8
        self.panel_rect = pygame.Rect(300, 88, 680, self.footer_y + 52 - 88)
        self.close_button = Button((842, 108, 116, 36), 'Назад', self.close,
                                   style='dark', font_size=14, button_id='resolution_close')
        self.buttons = [self.auto_button, *self.size_buttons.values(), self.close_button]

    def _manual_size(self):
        raw = self.app.settings.get('resolution', [CANVAS_W, CANVAS_H])
        return (int(raw[0]), int(raw[1]))

    def _label(self, size):
        width, height = size
        text = f'{width} × {height}'
        if size == self.desktop:
            return text + ' · твой монитор'
        if width % CANVAS_W == 0 and width * CANVAS_H == height * CANVAS_W:
            return text + ' · самый чёткий'          # холст растягивается в целое число раз
        return text

    def choose(self, size):
        self.on_pick(size)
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
        draw_text(surf, self.app.fonts.current(24, bold=True), 'Выбери разрешение', (330, 108), th['text'])
        mode = self.app.settings.get('display_mode', 'windowed')
        note = ('Сейчас режим без рамки — он всегда занимает весь монитор. Выбор сработает в остальных режимах.'
                if mode == 'borderless' else
                'Игра рисуется в 1280×720 и растягивается на всё окно.')
        draw_text_lines(surf, self.app.fonts.current(13), note, (330, 139), 500, color=th['muted'],
                        line_height=16, max_lines=2)
        div_e = ease_out_cubic(self.open_t / max(0.01, self.open_duration))
        half_w = int(310 * div_e)
        if half_w > 2:
            pygame.draw.line(surf, th['border'], (640 - half_w, 169), (640 + half_w, 169), 1)

        auto = bool(self.app.settings.get('resolution_auto', True))
        width, height = self.app.auto_resolution(mode)
        self.auto_button.text = f'Авто по экрану: {width} × {height}'
        self.auto_button.style = 'primary' if auto else 'normal'
        for size, button in self.size_buttons.items():
            button.style = 'primary' if not auto and size == self._manual_size() else 'normal'
        draw_buttons(surf, self.buttons, self.app)
        draw_text_lines(
            surf, self.app.fonts.current(13),
            f'Авто определяет монитор ({self.desktop[0]}×{self.desktop[1]}) при каждом запуске. '
            'Если растянуть окно мышкой, запомнится твой размер.',
            (330, self.footer_y), 620, color=th['text'], line_height=16, max_lines=2,
        )

    def draw(self, surf):
        draw_animated_panel(
            surf, self.panel_rect, self.open_t, self.open_duration, self._draw_body,
            veil_alpha=190, veil_color=(4, 4, 12), start_scale=0.89, slide_y=20.0, cache_key=self,
        )
