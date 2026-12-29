# -*- coding: utf-8 -*-
"""Кодовые (процедурные) hover-анимации обычных вкладок настроек: иконки
«Звук/Управление/Геймплей/Графика/Тема» при наведении пульсируют, печатают,
качаются мечами, расширяются и покачиваются — чистой математикой времени
(масштаб по осям, поворот в градусах, сдвиг в пикселях), без спрайтов."""
from __future__ import annotations

import math

import pygame

from game.scenes.settings_menu import (
    TAB_CODE_HOVER_ANIMATIONS,
    CodeTabHoverAnimation,
    _code_fx_fullscreen_expand,
    _code_fx_keyboard_type,
    _code_fx_palette_sway,
    _code_fx_sound_pulse,
    _code_fx_swords_swing,
    draw_tab_hover_animation,
)

SAMPLE_TIMES = [i * 0.05 for i in range(0, 161)]  # 0..8 секунд с шагом 0.05


def _fake_icon(size: int = 24) -> pygame.Surface:
    """Асимметричная тестовая иконка: повороты и сдвиги на ней видны попиксельно."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(surf, (255, 80, 120, 255), (2, 3, 9, 7))
    pygame.draw.circle(surf, (90, 200, 255, 255), (17, 15), 6)
    pygame.draw.line(surf, (255, 230, 120, 255), (3, 21), (21, 8), 3)
    return surf


def test_all_regular_tabs_have_code_hover_animation():
    assert set(TAB_CODE_HOVER_ANIMATIONS) == {f"tab_{i}" for i in range(5)}
    assert [a.name for a in TAB_CODE_HOVER_ANIMATIONS.values()] == [
        "sound_pulse",
        "keyboard_type",
        "swords_swing",
        "fullscreen_expand",
        "palette_sway",
    ]


def test_transforms_idle_when_not_hovered():
    """Свежие экземпляры (ни разу не наводились) — статичная иконка, identity."""
    for anim in TAB_CODE_HOVER_ANIMATIONS.values():
        anim.reset()
        for t in (0.0, 0.37, 1.23, 4.5):
            assert anim.transform_at(t, hovered=False) == (1.0, 1.0, 0.0, (0, 0))


def test_transforms_smooth_return_to_identity_after_unhover():
    """После наведения и ухода мышки иконка ПЛАВНО возвращается к identity."""
    for anim in TAB_CODE_HOVER_ANIMATIONS.values():
        anim.reset()
        # Наводимся и «держим» — трансформ уходит от identity.
        for t in (0.0, 0.1, 0.2, 0.4, 0.8):
            anim.transform_at(t, hovered=True)
        cur = anim.transform_at(0.8, hovered=True)
        assert cur != (1.0, 1.0, 0.0, (0, 0)), "наведение должно менять трансформ"
        # Убираем мышку — плавно стремимся к identity, но не скачком.
        prev = cur
        for i, t in enumerate((0.85, 0.95, 1.1, 1.4, 2.0, 4.0, 8.0)):
            nxt = anim.transform_at(t, hovered=False)
            # Не скачок: расстояние к identity уменьшается (или равно нулю).
            def _dist(tr):
                sx, sy, a, (dx, dy) = tr
                return abs(sx - 1) + abs(sy - 1) + abs(a) + abs(dx) + abs(dy)
            assert _dist(nxt) <= _dist(prev) + 1e-6, "возврат должен быть плавным (не скачком вверх)"
            prev = nxt
        # Должны сойти к identity.
        assert prev == (1.0, 1.0, 0.0, (0, 0))


def test_transforms_stay_bounded_and_keep_moving():
    for anim in TAB_CODE_HOVER_ANIMATIONS.values():
        anim.reset()
        transforms = [anim.transform_at(t, hovered=True) for t in SAMPLE_TIMES]
        for sx, sy, angle, (dx, dy) in transforms:
            assert 0.9 <= sx <= 1.35 and 0.9 <= sy <= 1.35
            assert abs(angle) <= 20.0
            assert abs(dx) <= 4 and abs(dy) <= 4
        # Эффект реально живой: трансформ не «прилип» к одному значению.
        assert len({(round(sx, 3), round(sy, 3), round(a, 2), o) for sx, sy, a, o in transforms}) > 10


def test_each_effect_has_its_own_character():
    sound = [_code_fx_sound_pulse(t) for t in SAMPLE_TIMES]
    assert max(s[0] for s in sound) > 1.20        # динамик заметно пульсирует вширь
    assert all(a == 0.0 for _sx, _sy, a, _o in sound)  # но не крутится

    keyboard = [_code_fx_keyboard_type(t) for t in SAMPLE_TIMES]
    assert max(abs(a) for _sx, _sy, a, _o in keyboard) > 4.0       # печатает с наклоном
    assert any(o != (0, 0) for _sx, _sy, _a, o in keyboard)        # и дёргается по позиции

    swords = [_code_fx_swords_swing(t) for t in SAMPLE_TIMES]
    assert max(abs(a) for _sx, _sy, a, _o in swords) > 14.0        # мечи машут туда-сюда

    graphics = [_code_fx_fullscreen_expand(t) for t in SAMPLE_TIMES]
    assert max(s[0] for s in graphics) > 1.20                      # уголки «расширяются»
    assert all(sx == sy and a == 0.0 for sx, sy, a, _o in graphics)  # равномерно, без поворота

    palette = [_code_fx_palette_sway(t) for t in SAMPLE_TIMES]
    assert max(abs(a) for _sx, _sy, a, _o in palette) > 15.0       # палитра качается маятником
    assert any(sx != sy for sx, sy, _a, _o in palette)             # и слегка «желе» по осям


def test_code_animation_draws_and_moves_pixels():
    icon = _fake_icon()
    rect = pygame.Rect(60, 40, 48, 48)

    def render(tab_key: str, hovered: bool, t: float) -> bytes:
        surf = pygame.Surface((180, 140), pygame.SRCALPHA)
        assert draw_tab_hover_animation(surf, rect, tab_key, hovered=hovered, time_s=t, icon=icon)
        return pygame.image.tostring(surf, "RGBA")

    plain = pygame.Surface((180, 140), pygame.SRCALPHA)
    plain.blit(icon, icon.get_rect(center=rect.center))
    plain_bytes = pygame.image.tostring(plain, "RGBA")

    for key in TAB_CODE_HOVER_ANIMATIONS:
        anim = TAB_CODE_HOVER_ANIMATIONS[key]
        anim.reset()
        # Вне наведения (ни разу не наводились) — ровно статичная иконка:
        assert render(key, hovered=False, t=1.234) == plain_bytes
        # При наведении картинка живая и меняется во времени:
        frames = {render(key, hovered=True, t=t) for t in (0.2, 0.55, 0.9, 1.4)}
        assert len(frames) > 1
        assert any(frame != plain_bytes for frame in frames)  # хотя бы где-то точно не покой


def test_code_animation_lookup_without_icon_and_unknown_key():
    # Без переданной иконки функция сама находит иконку вкладки в TABS:
    surf = pygame.Surface((120, 100), pygame.SRCALPHA)
    rect = pygame.Rect(10, 10, 48, 48)
    assert draw_tab_hover_animation(surf, rect, "tab_2", hovered=True, time_s=0.3)
    # А вот для незарегистрированного ключа честно возвращает False:
    assert not draw_tab_hover_animation(surf, rect, "tab_99", hovered=True, time_s=0.0, icon=_fake_icon())
    assert not draw_tab_hover_animation(surf, rect, "no_such_tab", hovered=True, time_s=0.0)


def test_custom_code_effect_can_be_registered():
    """Расширяемость: новый эффект — одна функция времени + одна строка реестра."""
    def spin(t: float):
        return (1.1, 1.1, 30.0 * math.sin(t * 3.0), (2, -1))

    anim = CodeTabHoverAnimation(spin, "spin_test")
    assert anim.transform_at(0.0, hovered=False) == (1.0, 1.0, 0.0, (0, 0))
    # Наведение: плавно идёт к цели эффекта (не скачком, но стремится к 1.1).
    for t in (0.05, 0.15, 0.35, 0.6):
        sx, sy, angle, offset = anim.transform_at(t, hovered=True)
    assert sx > 1.05 and sy > 1.05, "масштаб должен плавно вырасти к цели"
    assert abs(angle) > 10.0, "поворот должен плавно вырасти к цели"
    assert abs(offset[0] - 2) < 0.5 and abs(offset[1] + 1) < 0.5, "сдвиг стремится к цели (2, -1)"
