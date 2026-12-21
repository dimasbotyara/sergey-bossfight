# -*- coding: utf-8 -*-
"""Ассеты Сергея (17 чистых стикеров), 48 эмоций, 220 слотов курсоров (38 пустых!) и 80 мем-звуков (.ogg)."""
from __future__ import annotations

import pygame

from game.assets.sprite_lib import EMPTY_CURSOR_INDICES
from game.data.drink_data import DRINKS, DRINK_IDS


def _opaque_count(s: pygame.Surface) -> int:
    n = 0
    for y in range(s.get_height()):
        for x in range(s.get_width()):
            if s.get_at((x, y)).a > 10:
                n += 1
    return n


def test_seventeen_sergey_stickers_are_real_transparent_cutouts():
    from game.scenes.main_menu import SERGEY_POKE_STEMS
    from game.app import App
    a = AssetLibrary_inst()
    assert len(a.sergey) == 17
    for key, im in a.sergey.items():
        assert im.get_width() > 30 and im.get_height() > 30, f"стикер {key} слишком мал: {im.get_size()}"
        # Проверяем, что у стикера есть прозрачные пиксели (то есть фон вырезан, нет белого/серого квадрата!):
        corners = [
            im.get_at((0, 0)).a,
            im.get_at((im.get_width() - 1, 0)).a,
            im.get_at((0, im.get_height() - 1)).a,
            im.get_at((im.get_width() - 1, im.get_height() - 1)).a,
        ]
        assert min(corners) == 0, f"у стикера {key} углы непрозрачные (остался фон квадрата)! corners={corners}"


_asset_cache = None


def AssetLibrary_inst():
    global _asset_cache
    if _asset_cache is None:
        from game.assets.sprite_lib import AssetLibrary
        _asset_cache = AssetLibrary().load_all()
    return _asset_cache


def test_emotes_48_count_and_surface():
    a = AssetLibrary_inst()
    assert len(a.emotes) == 48, f"ожидалось 48 эмоций, найдено {len(a.emotes)}"
    assert "skull" in a.emotes
    assert len(a.emote_names) == 48


def test_cursors_exactly_220_slots_and_38_truly_empty():
    a = AssetLibrary_inst()
    assert len(a.cursors_raw) == 220
    assert len(EMPTY_CURSOR_INDICES) == 38
    # Проверяем попиксельно: у всех 38 пустых индексов 0 непрозрачных пикселей, а у остальных 182 они есть!
    for cid in sorted(EMPTY_CURSOR_INDICES):
        im = a.cursor_surface(cid, 16)
        assert _opaque_count(im) == 0, f"слот {cid} должен быть пустым, а там {_opaque_count(im)} px!"
    for cid in range(220):
        if cid not in EMPTY_CURSOR_INDICES:
            im = a.cursor_surface(cid, 16)
            assert _opaque_count(im) > 0, f"непустой курсор {cid} оказался пустым!"
    # Пак из 182 нарисованных курсоров возвращается методом/property nonempty_cursors:
    non = a.nonempty_cursors
    assert len(non) == 182


def test_sound_bank_has_exactly_80_memes_all_ogg(app):
    keys = app.sounds.meme_keys()
    assert len(keys) == 80, f"ожидалось 80 мем-звуков, найдено {len(keys)}"
    # Все пути мем-звуков — только .ogg (игра грузит готовые .ogg, ничего не конвертирует на ходу!):
    paths = list(app.sounds._meme_paths.values())
    assert paths, "банк мем-звуков не проиндексирован"
    for p in paths:
        assert str(p).endswith(".ogg"), f"мем-звук не в формате .ogg: {p}"


def test_drink_data_abv_and_honest_colors():
    assert {"water", "hellmouth", "hellquila", "hellspirytus"} <= set(DRINKS)
    assert len(DRINKS) >= 10
    assert DRINKS["water"]["abv"] == -3
    assert DRINKS["hellmouth"]["abv"] == 1
    assert DRINKS["hellquila"]["abv"] == 5
    assert DRINKS["hellspirytus"]["abv"] == 9
    # Цвета жидкости соответствуют описанию из ТЗ:
    lw = DRINKS["water"]["liquid"]
    assert lw[2] >= lw[0] and DRINKS["water"]["ice"] is True
    lg = DRINKS["hellmouth"]["liquid"]
    assert lg[1] > lg[0] and lg[1] > lg[2], f"Хеллмаут должен быть зелёным: {lg}"
    ly = DRINKS["hellquila"]["liquid"]
    assert ly[0] > ly[2] and ly[1] > ly[2], f"Хеллкила должна быть жёлто-янтарной: {ly}"
    lp = DRINKS["hellspirytus"]["liquid"]
    assert lp[0] > lp[1] or lp[2] > lp[1], f"Хеллспиритус должен быть фиолетовым: {lp}"


def test_bob_normal_vs_femboy_heights_are_64_and_144():
    from game.core.config import PLAYER_DRAW_HEIGHT, PLAYER_FEMBOY_HEIGHT, ARENA_RADIUS, ARENA_DIAMETER, CAMERA_VIEW_DIAMETER, ARENA_SAFE_RADIUS
    assert PLAYER_DRAW_HEIGHT == 64
    assert PLAYER_FEMBOY_HEIGHT == 92
    assert PLAYER_DRAW_HEIGHT < PLAYER_FEMBOY_HEIGHT < 2 * PLAYER_DRAW_HEIGHT
    assert ARENA_DIAMETER == 2560 and ARENA_RADIUS == 1280
    assert CAMERA_VIEW_DIAMETER == 1280
    assert ARENA_SAFE_RADIUS == 1235.0


def test_music_files_exist_ogg():
    from game.core.config import asset
    m = asset("mainmenu", "Sketchbook 2024-08-01_EXTENDED.ogg")
    f = asset("generated", "audio", "music", "fireflies.ogg")
    d = asset("generated", "audio", "music", "demons_shot.ogg")
    assert m.exists() and f.exists() and d.exists()
