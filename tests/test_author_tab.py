# -*- coding: utf-8 -*-
"""Вкладка автора «dimasbotyara / Другие мои игры»: плашка в сайдбаре, hover-анимация
краба (отдельная функция для вкладок), карточки ссылок и диалог «скопировать/открыть»."""
from __future__ import annotations

import pytest
import pygame

import game.scenes.settings_menu as sm
from game.core.input_state import InputState
from tests.helpers import capture_rendered_texts
from game.scenes.settings_menu import (
    ASMR_CARD_H,
    ASMR_CARD_Y,
    AUTHOR_BTN_H,
    AUTHOR_BTN_Y,
    AUTHOR_LINKS,
    AUTHOR_PIN_SEPARATOR_Y,
    AUTHOR_TAB_ID,
    AUTHOR_TAB_INDEX,
    GUNSLOP_CARD_GAP,
    MUSEUM_CARD_Y,
    SIDEBAR_BTN_GAP,
    SIDEBAR_RECT,
    TAB_HOVER_ANIMATIONS,
    TABS,
    TAB_NAMES,
    TabHoverAnimation,
    _crab_sprites,
    draw_tab_hover_animation,
)


def _open_author_tab(app):
    scene = app.open_section("settings")
    scene.author_btn.callback()
    assert scene.tab == AUTHOR_TAB_INDEX
    return scene


def _click(app, scene, pos) -> None:
    """Клик как в игре: кнопки читают состояние ввода приложения (app.input)."""
    app.input.mouse_pos = (int(pos[0]), int(pos[1]))
    app.input.pressed_mouse = {1}
    app.input.held_mouse = {1}
    scene.update(1.0 / 60.0, app.input)
    app.input.pressed_mouse.discard(1)
    app.input.held_mouse.discard(1)


def test_author_tab_registered_and_opens_via_plashka(app):
    assert TABS[AUTHOR_TAB_INDEX][:3] == ("dimasbotyara", "Другие мои игры", "crab")
    assert TAB_NAMES[AUTHOR_TAB_INDEX] == "dimasbotyara"
    scene = app.open_section("settings")
    # Обычных кнопок вкладок по-прежнему пять, а шестая открывается плашкой снизу:
    assert [b.id for b in scene.tab_buttons] == [f"set_tab_{i}" for i in range(5)]
    assert scene.author_btn.id == "set_author"
    assert scene.author_btn.font_size == 16  # обычный размер шрифта, как у вкладок
    # Плашка автора — третья с конца в сайдбаре, но вся нижняя группа
    # (dimasbotyara → Сбросить вкладку → Назад) пришвартована к низу сайдбара
    # с равным шагом 10 px: порядок кнопок сохраняется, а плашка автора больше
    # не «висит» посредине между «Тема» и «Сбросить вкладку».
    sidebar_btns = [*scene.tab_buttons, scene.author_btn, scene.reset_tab_btn, scene.back_btn]
    by_y = sorted(sidebar_btns, key=lambda b: b.rect.y)
    assert by_y[-3:] == [scene.author_btn, scene.reset_tab_btn, scene.back_btn]
    # Плашка автора — точно как обычная вкладка по размеру/ширине/высоте,
    # а вся нижняя группа пришвартована к низу сайдбара с равным шагом 10 px:
    # «Тема» → (отступ побольше) → «dimasbotyara» → «Сбросить вкладку» → «Назад».
    normal_tab = scene.tab_buttons[0].rect
    assert scene.author_btn.rect.size == normal_tab.size == (250, AUTHOR_BTN_H)
    assert scene.author_btn.rect.x == normal_tab.x == 30
    assert scene.author_btn.rect == pygame.Rect(30, AUTHOR_BTN_Y, 250, AUTHOR_BTN_H)
    assert scene.reset_tab_btn.rect.y - scene.author_btn.rect.bottom == SIDEBAR_BTN_GAP
    assert scene.back_btn.rect.y - scene.reset_tab_btn.rect.bottom == SIDEBAR_BTN_GAP
    assert scene.tab_buttons[-1].rect.bottom + 3 * SIDEBAR_BTN_GAP < scene.author_btn.rect.y
    assert SIDEBAR_RECT.bottom - scene.back_btn.rect.bottom == 8
    # Линия-разделитель лежит между последней вкладкой и закреплённой группой.
    assert scene.tab_buttons[-1].rect.bottom < AUTHOR_PIN_SEPARATOR_Y < scene.author_btn.rect.y
    # Вёрстка без багов: все плашки внутри сайдбара и не налезают друг на друга.
    for b in sidebar_btns:
        assert sm.SIDEBAR_RECT.contains(b.rect)
    for prev, nxt in zip(by_y, by_y[1:]):
        assert prev.rect.bottom <= nxt.rect.y

    scene = _open_author_tab(app)
    assert [b.id for b in scene.body_buttons] == [
        "author_link_telegram", "author_link_github", "author_link_site",
        "author_asmr_player",   # карточка «Mommy ASMR плеер» под ссылками (вне боя)
        "author_anime_museum",  # «Суперсекретный музей аниме девочек» под плеером
    ]
    # Вкладка автора прокручивается: просторные карточки не сжимаются под 720p.
    assert scene.scrollbar.max_scroll > 100.0
    with capture_rendered_texts() as texts:
        scene.draw(app.canvas)  # рисуется без ошибок
    # Заголовок группы плеера — «Гунслоп» (а не «MOMMY ASMR»).
    assert "Гунслоп" in texts
    assert "MOMMY ASMR" not in texts


def test_gunslop_group_has_asmr_and_museum_with_scroll(app):
    """Обе карточки («Mommy ASMR» и музей) стоят подряд в группе «Гунслоп»,
    скролл вкладки сохранён, из боя группа тоже подписана."""
    scene = _open_author_tab(app)
    assert MUSEUM_CARD_Y == ASMR_CARD_Y + ASMR_CARD_H + GUNSLOP_CARD_GAP
    asmr = next(b for b in scene.body_buttons if b.id == "author_asmr_player")
    museum = next(b for b in scene.body_buttons if b.id == "author_anime_museum")
    assert asmr.base_rect.y == ASMR_CARD_Y
    assert museum.base_rect.y == MUSEUM_CARD_Y
    assert museum.base_rect.bottom > sm.BODY_VIEW.bottom
    assert scene.scrollbar.max_scroll > 100.0
    # Обе карточки целиком видны после прокрутки до низа:
    scene.scrollbar.target_y = scene.scrollbar.scroll_y = scene.scrollbar.max_scroll
    scene._apply_scroll()
    assert sm.BODY_VIEW.contains(asmr.rect) and sm.BODY_VIEW.contains(museum.rect)

    # В паузе боя mommy нет, но музей остаётся в группе «Гунслоп»:
    pause = sm.SettingsScene(app, from_battle=True)
    pause.tab = AUTHOR_TAB_INDEX
    pause._rebuild_body()
    with capture_rendered_texts() as texts:
        pause.draw(app.canvas)
    assert "Гунслоп" in texts
    assert pause.scrollbar.max_scroll > 0


def test_author_tab_scrolls_to_bottom_cards_and_keeps_them_clickable(app):
    scene = _open_author_tab(app)
    links = [next(b for b in scene.body_buttons if b.id == f"author_link_{i}")
             for i in ("telegram", "github", "site")]
    asmr = next(b for b in scene.body_buttons if b.id == "author_asmr_player")
    museum = next(b for b in scene.body_buttons if b.id == "author_anime_museum")
    # Карточки не сжаты и не налезают друг на друга:
    assert all(b.base_rect.h >= 90 for b in links)
    assert all(a.base_rect.bottom + 8 <= b.base_rect.top for a, b in zip(links, links[1:]))
    assert links[-1].base_rect.bottom + 8 <= asmr.base_rect.top
    assert asmr.base_rect.bottom + 8 <= museum.base_rect.top
    # Нижние карточки изначально ниже видимой области — до них надо прокрутить.
    assert asmr.base_rect.bottom > sm.BODY_VIEW.bottom
    assert museum.base_rect.top > sm.BODY_VIEW.bottom

    inp = InputState()
    inp.mouse_pos = (sm.BODY_VIEW.centerx, sm.BODY_VIEW.centery)
    inp.wheel_y = -40
    scene.update(1.0 / 60.0, inp)
    for _ in range(90):
        scene.update(1.0 / 60.0, InputState())
    assert scene.scrollbar.scroll_y > 100.0
    # Прокрутили до самого низа: музей полностью виден и кликабелен там, где нарисован.
    assert scene.scrollbar.scroll_y == pytest.approx(scene.scrollbar.max_scroll, abs=1.0)
    assert asmr.rect.top >= sm.BODY_VIEW.top and asmr.rect.bottom <= sm.BODY_VIEW.bottom
    assert museum.rect.top >= sm.BODY_VIEW.top and museum.rect.bottom <= sm.BODY_VIEW.bottom
    _click(app, scene, museum.rect.center)
    assert scene.anime_museum_overlay is not None
    scene.anime_museum_overlay.close()
    scene.anime_museum_overlay = None
    scene.draw(app.canvas)


def test_crab_sprites_and_hover_animation():
    sprites = _crab_sprites()
    assert sprites["idle"] is not None and sprites["idle"].get_size() == (11, 9)
    walk = sprites["walk"]
    assert len(walk) == 4 and all(f.get_size() == (11, 9) for f in walk)

    anim = TabHoverAnimation(sprites["idle"], walk, fps=8.0)
    assert anim.frame_at(0.0, hovered=False) is sprites["idle"]
    frames = [anim.frame_at(t, hovered=True) for t in (0.0, 0.13, 0.26, 0.39)]
    assert frames == walk  # кадры ходьбы по кругу
    # И ходьба реально отличается от покоя и между кадрами (ножки краба!):
    data = [pygame.image.tostring(f, "RGBA") for f in walk]
    idle_data = pygame.image.tostring(sprites["idle"], "RGBA")
    assert any(d != idle_data for d in data)  # ходьба не сводится к статичному кадру
    assert len(set(data)) >= 2  # и кадры между собой различаются

    # Отдельная функция hover-анимаций: ключ автора рисует краба, наведение или нет:
    surf = pygame.Surface((200, 120), pygame.SRCALPHA)
    rect = pygame.Rect(10, 10, 48, 48)
    assert draw_tab_hover_animation(surf, rect, AUTHOR_TAB_ID, hovered=False, time_s=0.0)
    assert draw_tab_hover_animation(surf, rect, AUTHOR_TAB_ID, hovered=True, time_s=0.13)

    # У обычной вкладки теперь своя КОДОВАЯ анимация (см. test_tab_code_hover_animations.py):
    # без переданной иконки она сама находит её в TABS и возвращает True.
    # А спрайтовая регистрация по-прежнему имеет приоритет над кодовой:
    assert draw_tab_hover_animation(surf, rect, "tab_0", hovered=True, time_s=0.0)
    TAB_HOVER_ANIMATIONS["tab_0"] = anim
    try:
        assert draw_tab_hover_animation(surf, rect, "tab_0", hovered=True, time_s=0.0)
    finally:
        TAB_HOVER_ANIMATIONS.pop("tab_0", None)


def test_author_links_copy_texts():
    by_id = {link["id"]: link for link in AUTHOR_LINKS}
    tg = by_id["telegram"]
    assert tg["display"] == "@dimasbotyaragames"
    assert tg["copy_text"] == "dimasbotyaragames"  # ровно юзернейм, без @ и без ссылки!
    assert tg["url"] == "https://t.me/dimasbotyaragames"
    assert by_id["github"]["copy_text"] == by_id["github"]["url"] == "https://github.com/dimasbotyara"
    assert by_id["site"]["copy_text"] == by_id["site"]["url"] == "https://dimasbotyara.github.io"


def test_link_dialog_copy_open_cancel(app, monkeypatch):
    copied: list[str] = []
    opened: list[str] = []
    monkeypatch.setattr(sm, "copy_text_to_clipboard", lambda text: copied.append(text) or True)
    monkeypatch.setattr(sm, "open_url_in_browser", lambda url: opened.append(url) or True)

    scene = _open_author_tab(app)
    tg_btn = next(b for b in scene.body_buttons if b.id == "author_link_telegram")

    # Клик по карточке открывает диалог выбора:
    _click(app, scene, tg_btn.rect.center)
    assert scene.link_dialog is not None
    assert scene.link_dialog["link"]["id"] == "telegram"
    assert [b.id for b in scene.link_dialog["buttons"]] == ["link_copy", "link_open", "link_cancel"]
    scene.draw(app.canvas)  # диалог рисуется без ошибок

    # «Скопировать» — в буфер летит голый юзернейм:
    _click(app, scene, next(b for b in scene.link_dialog["buttons"] if b.id == "link_copy").rect.center)
    assert copied == ["dimasbotyaragames"]
    assert scene.link_dialog is None

    # «Открыть» — браузеру отдаётся полная ссылка:
    tg_btn.callback()
    _click(app, scene, next(b for b in scene.link_dialog["buttons"] if b.id == "link_open").rect.center)
    assert opened == ["https://t.me/dimasbotyaragames"]
    assert scene.link_dialog is None

    # «Отмена» — ничего не копируется и не открывается:
    tg_btn.callback()
    _click(app, scene, next(b for b in scene.link_dialog["buttons"] if b.id == "link_cancel").rect.center)
    assert scene.link_dialog is None
    assert copied == ["dimasbotyaragames"] and opened == ["https://t.me/dimasbotyaragames"]

    # Клик по вуали снаружи диалога — тоже отмена:
    tg_btn.callback()
    assert scene.link_dialog is not None
    _click(app, scene, (60, 60))
    assert scene.link_dialog is None


def test_reset_on_author_tab_does_not_touch_theme(app):
    scene = _open_author_tab(app)
    before = app.settings.get("ui_theme")
    scene.reset_tab_btn.callback()
    assert app.settings.get("ui_theme") == before
    assert scene.tab == AUTHOR_TAB_INDEX
