# -*- coding: utf-8 -*-
"""ТикТок: реакция срезает 0.5 с обязательного просмотра; лимит 1 за раунд.
Арена: полноценные деревья с верхушками и разнообразная (не solid) трава.
Ачивка «Абсолютный моральный распад» — скрытая, 10 минут чистого геймплея.
Субтитры рисуются поверх эмоций."""
from __future__ import annotations

import pytest
import pygame

from game.data.achievements import ACHIEVEMENT_DEFS, ACHIEVEMENT_MAP, STAT_ACHIEVEMENTS
from game.game.battle import BattleScene, MODE_ANYA
from game.video_player import TIKTOK_REACTIONS, TIKTOK_SKIP_AFTER, TIKTOK_REACTION_SKIP_BONUS, VideoOverlay


def test_reaction_reduces_required_watch_time_by_half_second(app):
    assert TIKTOK_REACTION_SKIP_BONUS == 0.5
    ov = VideoOverlay(app, "vlad_z", mode="tiktok")
    assert ov.skip_threshold() == pytest.approx(TIKTOK_SKIP_AFTER)
    assert not ov.can_skip()
    # Клик по каждой реакции срезает по 0.5 с (клики считаются, эмоции летят):
    sw, sh = 1280, 720
    for name, rect in ov._reaction_rects(sw, sh):
        app.input.mouse_pos = rect.center
        app.input.pressed_mouse.add(1)
        assert ov.update(0.016, app.input) in (None, False)
        app.input.pressed_mouse.discard(1)
        assert ov.reaction_counts[name] == 1
    assert ov.reaction_skip_bonus == pytest.approx(0.5 * len(TIKTOK_REACTIONS))
    assert ov.skip_threshold() == pytest.approx(TIKTOK_SKIP_AFTER - 0.5 * len(TIKTOK_REACTIONS))
    # После 4 реакций пропуск открывается на 2 секунды раньше базовых 10 с:
    ov.elapsed_real = TIKTOK_SKIP_AFTER - 0.5 * len(TIKTOK_REACTIONS) - 0.01
    assert not ov.can_skip()
    ov.elapsed_real += 0.02
    assert ov.can_skip()
    # Скидка не уходит в минус даже при спаме реакций:
    for _ in range(40):
        ov.reaction_skip_bonus = min(TIKTOK_SKIP_AFTER, ov.reaction_skip_bonus + TIKTOK_REACTION_SKIP_BONUS)
    assert ov.skip_threshold() == 0.0


def test_tiktok_at_most_once_per_round(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 999.0
    b.tiktok_timer = 0.0
    assert b.trigger_tiktok() is not None and b.tiktok is not None
    assert b.tiktok_shown_this_round is True
    b.tiktok.close("skip")
    b._tiktok_finish()   # как настоящий цикл боя: закрытый оверлей убирается в след. кадре
    # Автоматика второй раз за этот же раунд ТикТок НЕ покажет:
    b.tiktok_timer = 0.0
    assert b.trigger_tiktok() is None
    assert b.tiktok is None
    # Новая жизнь = новый раунд — лимит снова разрешён:
    b._respawn_fight_state()
    assert b.tiktok_shown_this_round is False
    assert b.trigger_tiktok() is not None


def test_full_trees_with_tops_and_varied_grass(app):
    a = app.assets
    tree, pine = a.tree_surf, a.tree_pine_surf
    assert tree is not None and pine is not None
    # Деревья высокие (не квадратный кружок 76×76) и с пикселями у самой верхушки:
    assert tree.get_width() < tree.get_height()
    assert pine.get_width() < pine.get_height()
    for surf in (tree, pine):
        bb = surf.get_bounding_rect()
        assert bb.top <= 4 and bb.height >= surf.get_height() - 8
    # На арене есть оба вида деревьев (венок + рощи):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    kinds = {id(p.surf) for p in b.arena.props if p.kind == "tree"}
    assert len(kinds) >= 2
    # Трава разнообразная: в кэше земли больше двух заметно разных оттенков зелени:
    gc = b.arena.ground_cache
    colors = set()
    for x in range(200, gc.get_width() - 200, 37):
        for y in range(200, gc.get_height() - 200, 41):
            c = gc.get_at((x, y))
            if c.a > 200:
                colors.add((c.r // 16, c.g // 16, c.b // 16))
    greens = [c for c in colors if c[1] > c[0]]
    assert len(greens) >= 4, f"трава почти solid: оттенков {len(greens)}"


def test_moral_decay_secret_achievement(app):
    info = ACHIEVEMENT_MAP["moral_decay_600"]
    assert info["secret"] is True
    assert info["title"] == "Абсолютный моральный распад"
    assert info["target"] == 600
    assert STAT_ACHIEVEMENTS["moral_decay_600"][0] == "battle_seconds"
    # 599 секунд чистого геймплея — ещё не открыто; 600-я вызывает тост:
    app.profile.data["stats"]["battle_seconds"] = 599
    assert not app.profile.is_unlocked("moral_decay_600")
    app.achievements.refresh()
    assert not app.profile.is_unlocked("moral_decay_600")
    app.profile.add_stat("battle_seconds", 1, save=False)
    app.achievements.refresh()
    assert app.profile.is_unlocked("moral_decay_600")
    assert len(ACHIEVEMENT_DEFS) == 53


def test_subtitles_drawn_above_emotes(app, monkeypatch):
    b = app.start_battle("famsul", skip_intro=True)
    b.invuln_timer = 999.0
    calls: list[str] = []
    orig_draw = app.emote_sys.draw

    def spy_draw(*args, **kwargs):
        calls.append("emote")
        return orig_draw(*args, **kwargs)

    monkeypatch.setattr(app.emote_sys, "draw", spy_draw)
    orig_subs = b.draw_subtitles_layer

    def spy_subs(surf):
        calls.append("subs")
        return orig_subs(surf)

    monkeypatch.setattr(b, "draw_subtitles_layer", spy_subs)
    b._song_pos = lambda: 2.0
    b.subtitles = app.scene.subtitles  # уже есть для famsul
    app.draw()
    # Субтитры обязаны идти ПОСЛЕ частиц эмоций (поверх них):
    assert "emote" in calls and "subs" in calls
    assert calls.index("subs") > calls.index("emote")
    assert b._last_subtitle_drawn is not None
