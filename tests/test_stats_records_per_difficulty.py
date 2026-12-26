# -*- coding: utf-8 -*-
"""Меню рекордов: лучший снос HP показывается ОТДЕЛЬНО для каждой сложности.

Раньше карточка «РЕКОРДЫ ПРОГРЕССА В ПОПЫТКАХ» читала ключи `best_pct_anya` /
`best_pct_famsul`, которые никто не записывал (всегда 0.0%), а экран смерти писал
один рекорд на режим — «за всё время». Теперь общий источник обоих экранов —
`ProfileData.best_progress(mode, difficulty)`.
"""
from __future__ import annotations

from game.core.config import DIFFICULTY_LABELS, MODE_LABELS
from tests.helpers import capture_draw_calls, capture_rendered_texts


def _stats_scene(app):
    from game.scenes.codex_stats import StatsScene

    s = StatsScene(app)
    app.set_scene(s)
    s.scrollbar.scroll_y = s.scrollbar.target_y = s.scrollbar.max_scroll
    return s


def test_records_menu_lists_every_difficulty_for_both_modes(app):
    st = app.profile.data["stats"]
    st["best_boss_dmg_pct_anya_normal"] = 77.4
    st["best_boss_dmg_pct_famsul_hard"] = 10.0
    s = _stats_scene(app)
    with capture_rendered_texts() as seen:
        app.draw(app.canvas)

    assert "РЕКОРДЫ ПРОГРЕССА В ПОПЫТКАХ" in seen
    for label in MODE_LABELS.values():
        assert label in seen, f"в меню рекордов нет режима {label!r}"
    for label in DIFFICULTY_LABELS.values():
        assert label in seen, f"в меню рекордов нет сложности {label!r}"
    assert "77.4%" in seen and "10.0%" in seen, f"рекорды сложностей не показаны: {seen}"
    # Пять сложностей × два режима = 10 плиток; без рекорда — прочерк.
    assert sum(1 for t in seen if t == "—") == 8, f"прочерков должно быть 8: {seen}"


def test_records_menu_ignores_records_of_other_difficulties(app):
    """Рекорд «Кошмара» не подставляется в плитку «Прогулки»."""
    app.profile.data["stats"]["best_boss_dmg_pct_anya_nightmare"] = 42.0
    _stats_scene(app)
    with capture_rendered_texts() as seen:
        app.draw(app.canvas)
    assert "42.0%" in seen
    assert sum(1 for t in seen if t == "—") == 9, f"рекорд протёк в чужую сложность: {seen}"


def test_records_card_fits_inside_the_scroll_view(app):
    """Нижняя карточка не обрезается: подписи плиток видны внутри области прокрутки."""
    st = app.profile.data["stats"]
    st["best_boss_dmg_pct_anya_normal"] = 55.5
    s = _stats_scene(app)
    with capture_draw_calls() as calls:
        app.draw(app.canvas)

    vr = s.view_rect
    metas = [pos for text, pos in calls if text == "Кодекс открыт"]
    assert metas, "мета-плитки нижней карточки не нарисованы"
    mx, my = metas[-1]
    assert vr.top <= my <= vr.bottom - 20, f"нижняя карточка уехала за область прокрутки: y={my}"
    chip_y = max(pos[1] for text, pos in calls if text == "Кошмар")
    assert chip_y < my, "плитки сложностей должны быть выше итоговых плиток"
    assert s.scrollbar.max_scroll > 0, "карточка рекордов должна достигаться прокруткой"
