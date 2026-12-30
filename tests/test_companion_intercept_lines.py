# -*- coding: utf-8 -*-
"""Реплика Сергея при активной атаке «Галантный щит босса» (`companion_intercept`).

Регрессионный тест на исторический баг: ветка `companion_intercept` в `_tick_perfs`
всегда произносила один и тот же захардкоженный фолбэк
«Я на страже! Проверь пока мои флаги!» — режимные реплики из `PROTECT_LINES_ANYA` /
`PROTECT_LINES_FAMSUL` никогда не доходили до игрока, потому что проверка
`isinstance(lines[0], tuple)` всегда была False (в файле лежат обычные строки).
Тест фиксирует: звучит строка именно из режимного списка, с непустыми эмоциями.
"""
from __future__ import annotations

import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.data.dialogue_lines import PROTECT_LINES_ANYA, PROTECT_LINES_FAMSUL
from tests.helpers import step


@pytest.mark.parametrize(
    "mode,pool",
    [(MODE_ANYA, PROTECT_LINES_ANYA), (MODE_FAMSUL, PROTECT_LINES_FAMSUL)],
    ids=["anya", "famsul"],
)
def test_companion_intercept_attack_uses_mode_specific_lines(app, mode, pool):
    b = app.start_battle(mode, skip_intro=True)
    b.boss_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    if mode == MODE_FAMSUL:
        b.roulette_auto_timer = 9999.0
    assert b.trigger_attack("companion_intercept")
    step(app, 2)
    bub = b.bubbles.get("Сергей")
    assert bub is not None, "Сергей обязан произнести реплику защиты при перехвате"
    assert bub["text"] in pool, (
        f"ожидалась реплика из режимного списка, а не фолбэк: {bub['text']!r}"
    )
    assert bub["text"] != "Я на страже! Проверь пока мои флаги!"
    assert isinstance(bub["emotes"], list) and bub["emotes"]


@pytest.mark.parametrize(
    "mode,pool",
    [(MODE_ANYA, PROTECT_LINES_ANYA), (MODE_FAMSUL, PROTECT_LINES_FAMSUL)],
    ids=["anya", "famsul"],
)
def test_companion_intercept_lines_have_mode_flavor(app, mode, pool):
    # Прямой smoke-прогон перехвата кликом (второй путь кода) не ломается:
    b = app.start_battle(mode, skip_intro=True)
    b.boss_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    if mode == MODE_FAMSUL:
        b.roulette_auto_timer = 9999.0
    res = b.try_hit_companion(source="test", damage=30.0)
    assert res["sergey_intercepted"] is True
    bub = b.bubbles.get("Сергей")
    assert bub is not None
    assert bub["text"] in pool
