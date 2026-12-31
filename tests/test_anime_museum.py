# -*- coding: utf-8 -*-
"""«Суперсекретный музей аниме девочек»: карта из кармана Сергея и галерея.

Проверяем главное и быстро:
  * карточка музея живёт в настройках на вкладке «dimasbotyara» с нужным текстом;
  * карта (old-map, тайл 767 kenney 1-bit) выпадает из Сергея на стане с шансом 10%;
  * подбор карты показывает иконку в HUD и открывает случайное фото из assets/гунбейт
    на любом конце боя — поражение, победа, выход в меню;
  * папку mommy-asmr музей не трогает, а состояния профиля переживают «мусор».
"""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA
from game.data import anime_museum as museum
from game.scenes.settings_menu import (
    ANIME_MUSEUM_DESC,
    ANIME_MUSEUM_TITLE,
    ASMR_CARD_H,
    ASMR_CARD_Y,
    AUTHOR_TAB_INDEX,
    GUNSLOP_CARD_GAP,
    MUSEUM_CARD_H,
    MUSEUM_CARD_Y,
    WORK_W,
    WORK_X,
    SettingsScene,
)
from game.ui.anime_museum import (
    AnimeMuseumOverlay,
    GRID_COLS,
    museum_preview,
    museum_preview_hd,
    old_map_icon,
)
from tests.helpers import capture_rendered_texts, click_pos, press_key, step


def _quiet_battle(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    app.scene = b
    b.boss_attack_cd = 9999.0
    b.comp_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    return b


def _give_map(b) -> None:
    """Кладёт карту прямо под ноги игрока и подбирает её боевым кодом."""
    b.anime_maps.append({"x": float(b.player_pos.x), "y": float(b.player_pos.y), "t": 0.0})
    b._update_anime_maps(0.0)
    assert b.anime_map_carried is True


# --- Галерея и предмет -------------------------------------------------------
def test_gallery_excludes_mommy_asmr_and_keeps_natural_order():
    images = museum.gallery_images()
    assert len(images) == 63
    assert all(p.parent == museum.gallery_dir() for p in images)
    assert all(p.suffix == ".webp" for p in images)
    assert "mommy-asmr" not in {p.parent.name for p in images}
    assert [p.name for p in images[:3]] == ["1.webp", "2.webp", "3.webp"]
    assert images[-1].name == "63.webp"
    assert museum.image_path("../../main.py") is None      # за пределы галереи не выйти
    assert museum.total_images() == len(images)


def test_old_map_icon_is_kenney_tile_767(app):
    icon = old_map_icon(32)
    assert icon is not None and icon.get_size() == (32, 32)
    # Рисунок настоящий (не пустой тайл): у карты есть непрозрачные пиксели.
    assert icon.get_flags() & pygame.SRCALPHA
    assert any(icon.get_at((x, y)).a > 0 for x in range(0, 32, 3) for y in range(0, 32, 3))


def test_profile_state_sanitizes_and_unlocks_unique_images(app):
    profile = app.profile
    profile.data[museum.PROFILE_KEY] = {"unlocked": ["1.webp", "", "../evil.webp", 5],
                                        "maps_found": -3, "maps_used": "мусор"}
    st = museum.state(profile)
    assert st["unlocked"] == ["1.webp"]
    assert st["maps_found"] == 0 and st["maps_used"] == 0

    opened = set()
    for _ in range(5):
        name = museum.unlock_random_image(profile, rng=__import__("random").Random(7))
        assert name is not None and museum.image_path(name) is not None
        opened.add(name)
    assert len(opened) == 5                    # повторов нет: каждая карта — новое фото
    assert set(museum.unlocked_ids(profile)) == opened | {"1.webp"}
    assert museum.state(profile)["maps_used"] == 5


def test_museum_card_sits_in_gunslop_group_below_asmr():
    """Карточка музея внутри группы «Гунслоп»: сразу под карточкой Mommy ASMR,
    а сетка галереи оставлена 3-колонной, чтобы справа было крупное HD-превью."""
    # Музей — в группе под плеером (между карточками заданный отступ группы).
    assert MUSEUM_CARD_Y == ASMR_CARD_Y + ASMR_CARD_H + GUNSLOP_CARD_GAP


def test_preview_area_is_wide_and_hd_supersampled(app):
    """Справа под выбранное фото — максимально большое превью в лучшем качества."""
    overlay = AnimeMuseumOverlay(app)
    assert GRID_COLS == 3
    assert overlay.preview_rect.w >= 560 and overlay.preview_rect.h >= 400
    # HD-превью: суперсэмплинг при уменьшении — результат той же формы, что и
    # обычное превью, но покрытый более плавным фильтром (2×-промежуточный кадр).
    path = museum.gallery_images()[0]
    plain = museum_preview(path, 200, 200)
    hd = museum_preview_hd(path, 200, 200)
    assert plain is not None and hd is not None
    assert hd.get_size() == plain.get_size()
    assert hd is museum_preview_hd(path, 200, 200)      # кэш работает


# --- Стан Сергея: выпадение карты -------------------------------------------
def test_map_drops_from_stunned_sergey_with_ten_percent_chance(app, monkeypatch):
    assert museum.DROP_CHANCE == 0.10
    b = _quiet_battle(app)

    monkeypatch.setattr(museum, "DROP_CHANCE", 0.0)
    b._apply_stun(1.2, "тест")
    assert b.anime_maps == []                  # не повезло — карманы пусты

    monkeypatch.setattr(museum, "DROP_CHANCE", 1.0)
    b._apply_stun(2.4, "тест")                 # новый, более длинный стан — новый бросок
    assert len(b.anime_maps) == 1              # повезло — карта на земле у Сергея
    assert (b.anime_maps[0]["x"], b.anime_maps[0]["y"]) == (float(b.boss_pos.x), float(b.boss_pos.y))

    b._apply_stun(2.5, "тест")                 # вторая карта за попытку не падает
    assert len(b.anime_maps) == 1

    b.story_mode = True                        # в сюжетном бою карманы не трясут
    b.anime_maps.clear()
    b._apply_stun(1.2, "тест")
    assert b.anime_maps == []


def test_pickup_shows_hud_icon_and_unlocks_on_defeat(app):
    b = _quiet_battle(app)
    _give_map(b)
    assert museum.state(app.profile)["maps_found"] == 1

    # Иконка карты видна в HUD, пока карта в кармане:
    with capture_rendered_texts() as texts:
        app.draw(app.canvas)
    assert any("карта музея аниме девочек" in t for t in texts)

    # Поражение — разблокировка всё равно срабатывает:
    b.player_hp = 1.0
    b.invuln_timer = 0.0
    b._hurt_player(999.0, source="тест")
    assert b.state == "dead"
    unlocked = museum.unlocked_ids(app.profile)
    assert len(unlocked) == 1
    assert app._pending_anime_unlock == unlocked[0]
    assert museum.image_path(unlocked[0]).is_file()
    # Карта сгорела: повторный конец боя (выход в меню) второй картинки не открывает.
    b.leave()
    assert len(museum.unlocked_ids(app.profile)) == 1


def test_unlock_works_on_victory_and_on_exit_to_menu(app):
    victorious = _quiet_battle(app)
    _give_map(victorious)
    victorious._enter_victory()
    assert victorious.state == "victory"
    assert len(museum.unlocked_ids(app.profile)) == 1

    quitting = _quiet_battle(app)
    _give_map(quitting)
    quitting.flush_anime_museum_unlock()     # leave() зовёт это же при выходе в меню
    quitting.leave()
    assert len(museum.unlocked_ids(app.profile)) == 2


# --- Карточка в настройках и оверлей ----------------------------------------
def test_museum_card_opens_gallery_from_author_tab(app):
    scene = app.open_section("settings")
    scene.author_btn.callback()
    btn = next(b for b in scene.body_buttons if b.id == "author_anime_museum")
    assert (btn.text, ANIME_MUSEUM_TITLE) == (ANIME_MUSEUM_TITLE, "Суперсекретный музей аниме девочек")
    assert ANIME_MUSEUM_DESC == "У Сергея вечно что-то выпадает из карманов"
    assert btn.base_rect == pygame.Rect(WORK_X, MUSEUM_CARD_Y, WORK_W, MUSEUM_CARD_H)
    assert scene.scrollbar.max_scroll > 0      # вкладка автора прокручивается
    assert btn.base_rect.bottom > 686          # карточка ниже видимой области
    scene.scrollbar.target_y = scene.scrollbar.scroll_y = scene.scrollbar.max_scroll
    scene._apply_scroll()

    museum.unlock_random_image(app.profile)
    click_pos(app, btn.rect.center)
    overlay = scene.anime_museum_overlay
    assert isinstance(overlay, AnimeMuseumOverlay)
    step(app, 20)
    with capture_rendered_texts() as texts:
        scene.draw(app.canvas)
    joined = " | ".join(texts)
    assert ANIME_MUSEUM_TITLE in joined
    assert ANIME_MUSEUM_DESC in joined
    assert "Открыто 1 из 63" in joined
    # Справа — крупное превью из исходника под выбранное фото (3 колонки — максимум места).
    assert overlay.preview_rect.w >= 560 and overlay.preview_rect.h >= 400
    assert overlay.expand_btn.rect.right <= overlay.preview_rect.right

    # Клик по фото (или кнопке «На весь экран») открывает полноэкранный просмотр.
    click_pos(app, overlay.expand_btn.rect.center)
    assert overlay.fullscreen is True and overlay.closed is False
    step(app, 2)                              # полноэкранный слой рисуется без ошибок
    # Первый Esc закрывает только полноэкранный просмотр, музей остаётся.
    press_key(app, pygame.KSCAN_ESCAPE)
    assert scene.anime_museum_overlay is overlay
    assert overlay.fullscreen is False and overlay.closed is False
    # Повторное открытие кликом по превью и закрытие кликом в любом месте.
    click_pos(app, overlay.preview_rect.center)
    assert overlay.fullscreen is True
    click_pos(app, (20, 20))
    assert scene.anime_museum_overlay is overlay and overlay.fullscreen is False
    # Теперь Esc закрывает уже сам музей.
    press_key(app, pygame.KSCAN_ESCAPE)
    step(app, 3)
    assert scene.anime_museum_overlay is None

    # Из боя плеера mommy нет: музей занимает его место под ссылками (без дыр в вёрстке).
    pause = SettingsScene(app, from_battle=True)
    pause.tab = AUTHOR_TAB_INDEX
    pause._rebuild_body()
    assert not any(b.id == "author_asmr_player" for b in pause.body_buttons)
    pause_btn = next(b for b in pause.body_buttons if b.id == "author_anime_museum")
    assert pause_btn.base_rect.y == ASMR_CARD_Y
    assert pause.scrollbar.max_scroll > 0
    pause.scrollbar.target_y = pause.scrollbar.scroll_y = pause.scrollbar.max_scroll
    pause._apply_scroll()
    assert pause_btn.rect.bottom <= 696         # после прокрутки карточка целиком видна
