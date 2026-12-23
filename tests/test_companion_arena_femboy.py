# -*- coding: utf-8 -*-
"""Компаньонки Аня/Фам Суль (неуязвимы, прячутся за спиной Сергея), лазеры из глаз и ульта Фембой (144 против 64)."""
from __future__ import annotations

import math
import pygame
import pytest

from game.core.config import (
    MODE_ANYA,
    MODE_FAMSUL,
    ARENA_RADIUS,
    ARENA_DIAMETER,
    ARENA_SAFE_RADIUS,
    CAMERA_VIEW_DIAMETER,
    COMPANION_HIDE_DISTANCE,
    COMPANION_SAFE_DISTANCE,
    PLAYER_DRAW_HEIGHT,
    PLAYER_FEMBOY_HEIGHT,
)
from game.core.utils import clamp_to_arena


@pytest.mark.parametrize("mode,comp_name", [(MODE_ANYA, "Аня"), (MODE_FAMSUL, "Фам Суль")])
def test_companion_is_invulnerable_and_sergey_intercepts_damage(app, mode, comp_name):
    b = app.start_battle(mode, skip_intro=True)
    b.invuln_timer = 999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0 if mode == MODE_FAMSUL else b.roulette_auto_timer

    comp_hp0 = b.companion_hp
    boss_hp0 = b.boss_hp
    player_hp0 = b.player_hp

    # Клик по экранной позиции компаньонки распознаётся как попытка ткнуть в неё:
    sx, sy = b.camera.world_to_screen_xy(b.companion_pos.x, b.companion_pos.y - 70)
    assert b._mouse_hits_companion((int(sx), int(sy - 10))) is True

    res = b.try_hit_companion(source="test", damage=45.0)
    assert isinstance(res, dict)
    # 1) Компаньонка ПОЛНОСТЬЮ невредима:
    assert b.companion_hp == comp_hp0 == b.companion_max_hp
    assert b.player_hp == player_hp0
    # 2) Сергей перехватил удар НА СЕБЯ и получил урон сам:
    assert b.boss_hp < boss_hp0, f"Сергей должен получить перехваченный урон! boss_hp {b.boss_hp} vs {boss_hp0}"
    # 3) Курсор стал «запрещено» (№15 из пака):
    assert app.cursor_ctrl.current_cursor_id() == 15
    # 4) Статы, кодекс и ачивка перехвата:
    assert app.profile.is_unlocked("intercept_1")
    assert "companion_intercept" in app.profile.data["discovered_attacks"]


@pytest.mark.parametrize("mode", [MODE_ANYA, MODE_FAMSUL])
def test_companion_hides_behind_sergey_when_player_close(app, mode):
    b = app.start_battle(mode, skip_intro=True)
    b.boss_stun = 30.0   # Сергей пока не атакует, просто стоит на поляне
    b.boss_pos = pygame.Vector2(120.0, -60.0)
    # Компаньонка стоит рядом с Сергеем справа:
    b.companion_pos = pygame.Vector2(220.0, -40.0)
    # Игрок подходит совсем близко к компаньонке (< 275 px), но с дальней стороны от Сергея:
    b.player_pos = pygame.Vector2(b.companion_pos.x + 120.0, b.companion_pos.y + 20.0)

    b.companion_hiding = False
    for _ in range(120):  # 2 секунды шагаем только логику компаньонки:
        b.player_pos = pygame.Vector2(b.companion_pos.x + 110.0, b.companion_pos.y + 10.0)
        b._update_companion(1.0 / 60.0)

    assert b.companion_hiding is True, "при приближении игрока ближе 275px компаньонка обязана прятаться!"
    assert app.profile.stat("companion_hides") >= 1
    # Когда прячется — стоит рядом со спиной Сергея (вблизи boss_pos):
    assert b.companion_pos.distance_to(b.boss_pos) < 115.0

    # Гистерезис: на дистанции между 275 и 330px продолжает прятаться:
    b.player_pos = pygame.Vector2(b.companion_pos.x, b.companion_pos.y) + pygame.Vector2(300, 0)
    # Обновляем относительно босса так, чтобы игрок не попал прямо на босса:
    b.player_pos = b.companion_pos + (pygame.Vector2(1, 0)).rotate(90) * 300
    b._update_companion(1.0 / 60.0)
    assert b.companion_hiding is True

    # Ушёл далеко (> 330px безопасной зоны) — выходит из укрытия:
    b.player_pos = b.companion_pos + pygame.Vector2(650, 0)
    b.player_pos = clamp_to_arena(b.player_pos, margin=30)
    for _ in range(10):
        b._update_companion(1.0 / 60.0)
    assert b.companion_hiding is False


def test_companion_stands_clean_cutout_and_mode_companion_names(app):
    ba = app.start_battle(MODE_ANYA, skip_intro=True)
    bf = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert ba.companion_name == "Аня" and bf.companion_name == "Фам Суль"
    a = app.assets
    # Фам Суль в бою стоит в полный рост с бокалом — чистая вырезка ~108x136, прозрачные углы:
    fb = a.famsul_battle_surface(1.0)
    assert fb.get_width() >= 90 and fb.get_height() >= 110
    assert fb.get_at((0, 0)).a == 0


def test_lasers_come_strictly_from_sergey_sticker_eyes(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 9999.0
    b.player_pos = pygame.Vector2(220, 160)

    # Приём `eye_lasers` — стикер `lasers`, лучи из его глаз:
    assert b.trigger_attack("eye_lasers")
    assert b.boss_stem == "lasers"
    assert b.perf is not None and b.perf.get("eyes_stem") == "lasers"
    eyes_w = b.eye_world_positions("lasers")
    assert len(eyes_w) >= 2, "у стикера лазеров должно быть найдено минимум 2 глаза!"
    # Глаза — высоко на голове стикера Сергея (над центром тела босса!):
    assert all(ey < b.boss_pos.y - 80 for (ex, ey) in eyes_w), f"координаты глаз выглядят не как голова: {eyes_w}"

    # И в бой через какое-то время они встанут ровно в эти глаза (проверяем координаты `eye_world_positions`):
    a = app.assets
    im = a.sergey["lasers"]
    img_rect = im.get_rect(midbottom=(int(round(b.boss_pos.x)), int(round(b.boss_pos.y))))
    direct_eyes = a.sergey_eye_positions("lasers", img_rect)
    assert all(math.hypot(a1 - b1, a2 - b2) < 1.0 for (a1, a2), (b1, b2) in zip(eyes_w, direct_eyes))

    # Приём `laser_sweep` использует `lasers2` и его глаза:
    assert b.trigger_attack("laser_sweep")
    assert b.boss_stem == "lasers2"
    assert b.perf.get("eyes_stem") == "lasers2"


def test_round_grass_arena_geometry_and_props(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    ar = b.arena
    assert ARENA_DIAMETER == 2560 and ARENA_RADIUS == 1280
    assert CAMERA_VIEW_DIAMETER == 1280
    assert ARENA_SAFE_RADIUS < ARENA_RADIUS
    assert len(ar.props) > 20
    assert len(ar.crates_list) > 0 and len(ar.barrels_list) > 0

    # Травяной кэш — бесшовная зелёная арена размером Ø2560 (проверяем зелёный цвет среднего пикселя и отсутствие тёмной сетки):
    gc = ar.ground_cache
    assert gc is not None and gc.get_width() >= 2000
    mid_col = gc.get_at((gc.get_width() // 2, gc.get_height() // 2))
    assert mid_col.g > mid_col.r and mid_col.g > mid_col.b, f"центр арены должен быть зелёной травой, а не {mid_col}"


def test_baked_ground_is_varied_meadow_not_flat_color(app):
    # v0.1.1: запечённая земля обязана быть пёстрой живой травой (пятна тона,
    # тёмные/светлые пучки, цветочные акценты), а не одним статичным цветом.
    # Регрессия: у игроков со старым дисковым кэшем (v2) трава выглядела плоской —
    # кэш поднят до v3, а запекание усилено; этот тест стережёт контраст земли.
    from game.game.arena import GROUND_CACHE_VERSION

    assert GROUND_CACHE_VERSION >= 5
    # Сама плитка тоже обязана быть живой (регрессия 0.1.1: grass_patch была на 89%
    # одним RGB, и даже богатая запеканка поверх читалась как статичная заливка):
    tile = app.assets.grass_base
    assert tile is not None and tile.get_size() == (64, 64)
    tile_cols = {tile.get_at((x, y))[:3] for y in range(64) for x in range(64)}
    assert len(tile_cols) >= 10, f"плитка травы почти одноцветная: {len(tile_cols)} оттенков"
    tile_gs = [tile.get_at((x, y)).g for y in range(64) for x in range(64)]
    t_mean = sum(tile_gs) / len(tile_gs)
    t_var = sum((g - t_mean) ** 2 for g in tile_gs) / len(tile_gs)
    assert t_var ** 0.5 >= 12.0, f"σ зелёного плитки слишком мала: {t_var ** 0.5:.1f}"
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    gc = b.arena.ground_cache
    assert gc is not None
    cx = cy = gc.get_width() // 2
    # Композит круга: углы — заливка подложки, центр — трава. Регрессия: на SDL 2.32
    # BLEND_RGBA_MIN затирал траву внутри круга целиком (видна была только (64,108,52)):
    assert gc.get_at((5, 5))[:3] == (64, 108, 52), "угол вне круга обязан быть заливкой подложки"
    assert gc.get_at((cx, cy))[:3] != (64, 108, 52), "центр арены — заливка вместо травы (композит сломан?)"
    colors = set()
    greens = []
    flowerish = total = 0
    for y in range(40, gc.get_height() - 40, 23):
        for x in range(40, gc.get_width() - 40, 23):
            if (x - cx) ** 2 + (y - cy) ** 2 > 1200 ** 2:
                continue
            px = gc.get_at((x, y))
            total += 1
            greens.append(px.g)
            colors.add((px.r >> 4, px.g >> 4, px.b >> 4))
            if px.r > 180 and px.g > 150:
                flowerish += 1  # жёлтые/белые цветочки-акценты
    assert total > 1000, total
    # Плоская «один цвет» земля дала бы 1–3 бакета и σ≈0; у живой запеканки —
    # десятки тонов, широкий разброс зелёного и цветочные вкрапления (замер v3:
    # 36 бакетов, разброс 146, σ≈15, ~75 цветочных точек на выборке).
    assert len(colors) >= 30, f"земля слишком однообразная: всего {len(colors)} оттенков"
    assert max(greens) - min(greens) >= 70, "зелёный канал почти без разброса — земля плоская"
    mean_g = sum(greens) / len(greens)
    var_g = sum((g - mean_g) ** 2 for g in greens) / len(greens)
    assert var_g ** 0.5 >= 10.0, f"σ зелёного слишком мала: {var_g ** 0.5:.1f}"
    assert flowerish >= 10, "нет цветочных акцентов на лугу"


    # Отодвигание за пределы безопасного круга:
    outside = pygame.Vector2(ARENA_RADIUS * 1.5, 0)
    safe = clamp_to_arena(outside, margin=30)
    assert safe.length() <= ARENA_SAFE_RADIUS + 5


def test_femboy_ult_16_seconds_taller_than_bob_and_gives_achievement(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.try_femboy_ult() is True
    assert b.femboy_timer == pytest.approx(16.0, abs=0.05)
    assert b.ult_cd > 20.0
    assert app.profile.is_unlocked("femboy_first")

    # Фембой-спрайт `bob_sprite(..., femboy=True)` высотой 144px (нативный спрайт высокого аниме-фембоя):
    im_fem = app.assets.bob_sprite("right", False, 0.0, femboy=True)
    assert im_fem.get_height() == 144
    assert PLAYER_FEMBOY_HEIGHT == 92 and PLAYER_DRAW_HEIGHT == 64
    # Во время ульты боевая высота рисования — 144, после окончания — 64:
    b.femboy_timer = 0.1
    for _ in range(20):
        b.invuln_timer = 5.0
        b.update(1.0 / 60.0, app.input)
        if b.roulette is not None:
            b.roulette.close("cleanup")
            b.roulette = None
    assert b.femboy_timer == 0.0
