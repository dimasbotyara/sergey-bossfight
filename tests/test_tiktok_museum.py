# -*- coding: utf-8 -*-
"""Музей ТикТоков, магазин-заглушка и взвешенная коллекция боевых роликов."""
from __future__ import annotations

import random

import pygame

from game.core.save_manager import ProfileData
from game.video_player import (
    TIKTOK_VIDEO_IDS,
    UNSEEN_TIKTOK_WEIGHT,
    VIDEO_TITLES,
    choose_tiktok_video,
    tiktok_video_weights,
)
from tests.helpers import capture_rendered_texts, click_pos


def test_museums_grid_has_native_tiktok_icon_and_working_shop(app):
    # Магазин из меню открывается только после прохождения Дня 3 сюжета.
    app.profile.data["story"] = {"day": 4, "done": [], "completed": [1, 2, 3]}
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    assert "ТикТоки" in menu.museums_btn.text
    click_pos(app, menu.museums_btn.rect.center)
    overlay = menu.museums_overlay
    assert overlay is not None
    assert [item["key"] for item in overlay.items] == ["codex", "sergey", "endings", "cursors", "tiktok", "shop"]
    assert len({rect.y for rect in overlay.card_rects}) == 3, "шесть карточек должны заполнить сетку 2×3 без пустого места"
    for i, rect in enumerate(overlay.card_rects):
        for other in overlay.card_rects[i + 1:]:
            assert not rect.colliderect(other)
        assert overlay.panel_rect.contains(rect)

    icon = overlay._get_icon("tiktok")
    assert icon is not None and icon.get_size() == (24, 24)
    shop = overlay.buttons[-1]
    assert shop.id == "museums_shop"
    # Магазин из оверлея — тот же магазин Алексея Навального (День 3).
    assert shop.enabled is True and shop.callback is not None
    assert "двери закрыты" in shop.tooltip
    assert overlay.items[-1]["desc"], "у карточки магазина должно быть описание"
    overlay.open_t = overlay.open_duration + 1.0
    overlay.draw(app.canvas)

    # Клик по карточке уводит прямо в магазин, а не в пустую заглушку.
    from game.game.day3 import StoryDay3Scene
    click_pos(app, overlay.card_rects[-1].center)
    assert isinstance(app.scene, StoryDay3Scene), "магазин из меню открывает День 3"
    assert app.scene.shop_entry is True and app.scene.navalniy_visible


def test_profile_collection_survives_reload_and_recency_weights_grow(app):
    profile = app.profile
    assert profile.record_tiktok_video("5") is True
    assert profile.record_tiktok_video("9") is True
    assert profile.record_tiktok_video("5") is False
    assert profile.data["tiktok_show_number"] == 3
    assert profile.data["tiktok_videos_seen"] == {"5": 2, "9": 1}
    assert profile.data["tiktok_last_seen"] == {"5": 3, "9": 2}

    reloaded = ProfileData(profile.path)
    assert reloaded.data["tiktok_videos_seen"] == profile.data["tiktok_videos_seen"]
    assert reloaded.data["tiktok_last_seen"] == profile.data["tiktok_last_seen"]

    weights = tiktok_video_weights(("old", "recent", "new"), {"old": 1, "recent": 4}, 5)
    assert weights == [5, 2, UNSEEN_TIKTOK_WEIGHT]
    older_weights = tiktok_video_weights(("old", "recent", "new"), {"old": 1, "recent": 4}, 8)
    assert older_weights[0] > weights[0] and older_weights[1] > weights[1]
    assert all(weight > 0 for weight in weights), "уже показанные ролики нельзя исключать полностью"


def test_weighted_choice_keeps_seen_videos_but_favours_new_ones():
    rng = random.Random(67)
    last_seen = {"old": 1, "recent": 4}
    picked = [choose_tiktok_video(rng, ("old", "recent", "new"), last_seen, 5) for _ in range(1200)]
    assert set(picked) == {"old", "recent", "new"}
    assert picked.count("new") > picked.count("old") > picked.count("recent")


def test_real_battle_show_unlocks_video_for_museum(app):
    battle = app.start_battle("anya", skip_intro=True)
    overlay = battle.trigger_tiktok(force=True)
    assert overlay is not None and overlay.vid_id in TIKTOK_VIDEO_IDS
    assert app.profile.data["tiktok_videos_seen"][overlay.vid_id] == 1
    assert app.profile.data["tiktok_show_number"] == 1
    overlay.close("test")
    battle.tiktok = None

    museum = app.open_section("tiktok")
    assert museum._is_unlocked(overlay.vid_id)
    index = museum.video_ids.index(overlay.vid_id)
    row = index // 3
    museum.scrollbar.target_y = row * 198
    museum.scrollbar.scroll_y = row * 198
    museum.draw(app.canvas)
    rect, vid = museum._card_rects[index]
    assert vid == overlay.vid_id
    app.input.mouse_pos = rect.center
    app.input.pressed_mouse = {1}
    app.input.held_mouse = {1}
    museum.update(1 / 60, app.input)
    assert app.video_overlay is not None and app.video_overlay.vid_id == overlay.vid_id
    app.video_overlay.close("test")
    app.step(1 / 60)


def test_tiktok_museum_hides_locked_titles_and_scrolls_all_24_slots(app):
    museum = app.open_section("tiktok")
    museum.open_t = museum.open_duration + 1.0
    with capture_rendered_texts() as texts:
        museum.draw(app.canvas)
    joined = "\n".join(texts)
    assert "Ещё не собрано" in joined
    assert VIDEO_TITLES["5"] not in joined
    assert VIDEO_TITLES["tt1"] not in joined

    assert museum.scrollbar.max_scroll > 0
    shown = []
    for position in (0.0, museum.scrollbar.max_scroll):
        museum.scrollbar.target_y = position
        museum.scrollbar.scroll_y = position
        museum.draw(app.canvas)
        shown.extend(vid for _rect, vid in museum._card_rects)
    assert shown == list(TIKTOK_VIDEO_IDS) * 2

    # Колесо и зажатая ЛКМ используют тот же SmoothScrollbar, что и меню ачивок.
    museum.scrollbar.target_y = 0.0
    museum.scrollbar.scroll_y = 0.0
    app.input.wheel_y = -1
    museum.update(1 / 60, app.input)
    assert museum.scrollbar.target_y == 120.0
    app.input.wheel_y = 0
    thumb = museum.scrollbar.thumb_rect()
    app.input.mouse_pos = thumb.center
    app.input.pressed_mouse = {1}
    app.input.held_mouse = {1}
    museum.update(1 / 60, app.input)
    assert museum.scrollbar.dragging
    app.input.pressed_mouse = set()
    app.input.held_mouse = set()
    museum.update(1 / 60, app.input)
    assert not museum.scrollbar.dragging

    museum.open_video("5")
    assert app.video_overlay is None


def test_tiktok_museum_opening_uses_smooth_animation(app):
    museum = app.open_section("tiktok")
    museum.open_t = 0.06
    museum.draw(app.canvas)
    assert museum.open_t < museum.open_duration
    museum.update(0.08, app.input)
    assert 0.06 < museum.open_t < museum.open_duration
    museum.open_t = museum.open_duration + 1.0
    museum.draw(app.canvas)
    assert app.music.current_track == "menu"
