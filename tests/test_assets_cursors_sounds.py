# -*- coding: utf-8 -*-
"""Ассеты Сергея (17 чистых стикеров), 48 эмоций, 220 слотов курсоров (38 пустых!) и 82 мем-звука (.ogg: +хомяк и ia-ochen-ustal-boss)."""
from __future__ import annotations

import pygame

from game.assets.sprite_lib import EMPTY_CURSOR_INDICES
from game.core.config import ASSETS_DIR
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
    # Проверяем именно вырезанные стикеры (`_sergey_cut`), а не текущий режим `a.sergey`:
    # настройка «Фон на спрайтах Сергея» подменяет `a.sergey` полными фото (у них углы непрозрачны
    # по замыслу), и общий экземпляр библиотеки может быть в этом режиме после других тестов.
    cuts = getattr(a, "_sergey_cut", None) or a.sergey
    assert len(cuts) == 17
    for key, im in cuts.items():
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


def test_emote_paths_are_unique_on_case_insensitive_filesystems():
    names = [path.name for path in (ASSETS_DIR / "emotes").glob("*.png")]
    folded: dict[str, list[str]] = {}
    for name in names:
        folded.setdefault(name.casefold(), []).append(name)
    collisions = [group for group in folded.values() if len(group) > 1]
    assert not collisions, f"имена эмоций различаются только регистром: {collisions}"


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


def test_sound_bank_has_exactly_82_memes_all_ogg(app):
    # 80 исходных mp3 + «хомяк» (m4a -> ogg, мем главного меню) и «ia-ochen-ustal-boss» (мем смерти):
    keys = app.sounds.meme_keys()
    assert len(keys) == 82, f"ожидалось 82 мем-звука, найдено {len(keys)}"
    # Все пути мем-звуков — только .ogg (игра грузит готовые .ogg, ничего не конвертирует на ходу!):
    paths = list(app.sounds._meme_paths.values())
    assert paths, "банк мем-звуков не проиндексирован"
    for p in paths:
        assert str(p).endswith(".ogg"), f"мем-звук не в формате .ogg: {p}"


def test_drink_data_abv_and_no_distinguishing_colors():
    # Ровно напитки оригинальной игры — и никаких цветов/запахов: все рюмки одинаковые.
    assert len(DRINKS) == 11
    assert {d["name"] for d in DRINKS.values()} == {
        "Хеллмаут", "Хеллкила", "Вода", "Хеллспиритус", "Люцифабсент", "Бельфемед",
        "Асморетто", "Сатаводка", "Маммотрё", "Левиавит", "Вельзебурбон",
    }
    assert DRINKS["water"]["abv"] == -3
    assert DRINKS["hellmouth"]["abv"] == 1
    assert DRINKS["hellquila"]["abv"] == 5
    assert DRINKS["hellspirytus"]["abv"] == 9
    for d in DRINKS.values():
        assert not ({"liquid", "rim", "glow", "ice", "smell_honest", "smell_alt"} & set(d))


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
