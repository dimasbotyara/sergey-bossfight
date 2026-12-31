# -*- coding: utf-8 -*-
"""Плавный скролл вкладок настроек (как в Кодексе и Достижениях): колёсико, полоска, клики по прокрутке."""
from __future__ import annotations

import pygame

from game.core.input_state import InputState
from game.scenes.settings_menu import BODY_VIEW, SCROLL_TRACK, AUTHOR_TAB_INDEX
from game.ui.widgets import Button


def _tall_settings(app, extra_px: int = 500):
    """Открывает вкладку «Геймплей» и добавляет ниже неё кнопку — как если бы меню расширилось."""
    scene = app.open_section("settings")
    next(b for b in scene.tab_buttons if b.id == "set_tab_2").callback()
    clicked = []
    last = max(b.base_rect.bottom for b in scene.body_buttons)
    scene.body_buttons.append(Button(
        (328, last + extra_px - 60, 914, 60), "Новая настройка", lambda: clicked.append(1),
        style="normal", font_size=15, button_id="extra_setting",
    ))
    scene._remember_body_layout()
    return scene, clicked


def _wheel(scene, wheel: int) -> None:
    inp = InputState()
    inp.mouse_pos = (BODY_VIEW.centerx, BODY_VIEW.centery)
    inp.wheel_y = wheel
    scene.update(1.0 / 60.0, inp)


def _click(app, scene, pos) -> None:
    """Клик как в игре: кнопки читают состояние ввода приложения (app.input)."""
    app.input.mouse_pos = (int(pos[0]), int(pos[1]))
    app.input.pressed_mouse = {1}
    app.input.held_mouse = {1}
    scene.update(1.0 / 60.0, app.input)
    app.input.pressed_mouse.discard(1)
    app.input.held_mouse.discard(1)


def _settle(scene, frames: int = 60) -> None:
    for _ in range(frames):
        scene.update(1.0 / 60.0, InputState())


def test_settings_body_scrolls_with_wheel(app):
    scene, _ = _tall_settings(app)
    assert scene.scrollbar.max_scroll > 100.0
    before = next(b for b in scene.body_buttons if b.id == "gameplay_sub_titles").rect.y if any(
        b.id == "gameplay_sub_titles" for b in scene.body_buttons) else scene.body_buttons[0].rect.y
    _wheel(scene, -3)
    assert scene.scrollbar.target_y > 0.0
    _settle(scene)
    assert abs(scene.scrollbar.scroll_y - scene.scrollbar.target_y) < 2.0
    after = scene.body_buttons[0].rect.y
    assert after < before                      # контент уехал вверх вместе с прокруткой
    _wheel(scene, 10)                          # назад до самого верха, не уходя в минус
    _settle(scene)
    assert scene.scrollbar.scroll_y == 0.0
    assert scene.body_buttons[0].rect.y == before


def test_wheel_outside_body_does_not_scroll(app):
    scene, _ = _tall_settings(app)
    inp = InputState()
    inp.mouse_pos = (100, 300)                 # над боковым меню
    inp.wheel_y = -5
    scene.update(1.0 / 60.0, inp)
    assert scene.scrollbar.target_y == 0.0


def test_scrolled_button_is_clickable_where_it_is_drawn(app):
    scene, clicked = _tall_settings(app)
    _wheel(scene, -20)
    _settle(scene)
    extra = next(b for b in scene.body_buttons if b.id == "extra_setting")
    assert BODY_VIEW.contains(extra.rect) or extra.rect.colliderect(BODY_VIEW)
    _click(app, scene, extra.rect.center)
    assert clicked == [1]


def test_button_scrolled_above_view_is_not_clickable(app):
    scene, clicked = _tall_settings(app)
    _wheel(scene, -20)
    _settle(scene)
    _wheel(scene, 20)                          # вернули наверх: «Новая настройка» ниже области
    _settle(scene)
    extra = next(b for b in scene.body_buttons if b.id == "extra_setting")
    assert extra.rect.top > BODY_VIEW.bottom
    _click(app, scene, (BODY_VIEW.centerx, BODY_VIEW.bottom - 2))
    assert clicked == []


def test_scrollbar_visible_only_when_content_overflows(app):
    scene = app.open_section("settings")
    for i in range(5):
        next(b for b in scene.tab_buttons if b.id == f"set_tab_{i}").callback()
        if i == 3:   # «Графика»: 4 переключателя в столбик + подсказка → прокрутка нужна
            assert scene.scrollbar.max_scroll > 0, "графика должна прокручиваться"
        else:
            assert scene.scrollbar.max_scroll <= 0.5, f"вкладка {i} не должна прокручиваться сейчас"
    scene, _ = _tall_settings(app)
    assert scene.scrollbar.max_scroll > 0
    assert SCROLL_TRACK.right <= 1262          # полоска внутри панели настроек
    scene.draw(app.canvas)                     # рисуется без ошибок


def test_scrolled_body_hover_matches_visible_card_under_cursor(app):
    """После прокрутки ховер считается в координатах буфера: подсвечивается
    именно видимая под курсором карточка, а не карточка со старыми координатами."""
    scene = app.open_section("settings")
    scene.author_btn.callback()
    assert scene.tab == AUTHOR_TAB_INDEX
    scene.scrollbar.target_y = scene.scrollbar.scroll_y = scene.scrollbar.max_scroll
    scene._apply_scroll()
    assert scene.scrollbar.scroll_y > 100.0

    museum = next(b for b in scene.body_buttons if b.id == "author_anime_museum")
    asmr = next(b for b in scene.body_buttons if b.id == "author_asmr_player")
    assert BODY_VIEW.contains(museum.rect) and BODY_VIEW.contains(asmr.rect)

    region = museum.rect.inflate(6, 6).clip(app.canvas.get_rect())

    def frame_at(pos):
        app.input.mouse_pos = (int(pos[0]), int(pos[1]))
        scene.draw(app.canvas)
        return pygame.image.tostring(app.canvas.subsurface(region), "RGB")

    no_hover = frame_at((5, 5))                    # курсор вне тела вкладки
    over_museum = frame_at(museum.rect.center)     # курсор на видимой карточке музея
    over_asmr = frame_at(asmr.rect.center)
    assert over_museum != no_hover, "видимая карточка музея не подсвечивается после прокрутки"
    assert over_museum != over_asmr

    # Вспомогательная проверка координат: экранная точка внутри BODY_VIEW
    # переводится в точку буфера с прибавкой текущей прокрутки.
    app.input.mouse_pos = (BODY_VIEW.x + 50, BODY_VIEW.y + 40)
    bx, by = scene._body_mouse_pos()
    assert (bx, by) == (BODY_VIEW.x + 50, BODY_VIEW.y + 40 + int(round(scene.scrollbar.scroll_y)))
    app.input.mouse_pos = (BODY_VIEW.x - 10, BODY_VIEW.y + 40)
    assert scene._body_mouse_pos() == (-10000, -10000)
