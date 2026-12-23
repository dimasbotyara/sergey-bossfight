# -*- coding: utf-8 -*-
"""Переработка напитков (ТЗ пользователя): одинаковые рюмки, крепости сбоку без порядка,
без таймера, трюк «Проверка», анимации питья (рюмка -> видео -> панель трезвости),
напитки оригинальной игры."""
from __future__ import annotations

import random

import pygame
import pytest

from game.core.config import MODE_FAMSUL, asset
from game.data.drink_data import DRINKS
from game.game.roulette import CHECK_DOUBLE_CHANCE, RouletteRound, roll_check_cards_granted
from game.scenes.roulette_overlay import RouletteOverlay
from game.video_player import DRINK_CHEERS_VIDEO_ID, load_video_manifest, open_drink_cheers_stream
from tests.helpers import capture_draw_calls, click_pos, step


def step_until(app, cond, max_steps=400, dt=0.1):
    for _ in range(max_steps):
        if cond():
            return True
        app.step(dt)
        app.draw(app.canvas)
    return cond()


def start_bar(app, player_drunk=0.0):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 999.0
    b.player_drunk = float(player_drunk)
    b.check_trick_cards = 0
    ro = b.start_roulette(by_player=True)
    assert ro is not None
    app.step(0.7)  # enter-анимация бара закончилась — клики работают
    return b, ro


# ---------------------------------------------------------------------------
# 1) Все рюмки одинаковые: один спрайт drink.png, честная прозрачность, пропорции.
# ---------------------------------------------------------------------------
def test_drink_sprite_is_one_alpha_image_with_original_proportions(app):
    path = asset("drink", "drink.png")
    assert path.exists()
    raw = pygame.image.load(str(path)).convert_alpha()
    assert (raw.get_width(), raw.get_height()) == (1053, 1493)

    sprite = RouletteOverlay._drink_sprite()
    assert sprite.get_flags() & pygame.SRCALPHA, "спрайт обязан жить на SRCALPHA-поверхности!"
    # Пропорции исходной картинки сохранены (без искажения по осям):
    assert sprite.get_width() / sprite.get_height() == pytest.approx(1053 / 1493, abs=0.01)
    # Прозрачный фон — именно прозрачность (альфа 0), а не чёрный прямоугольник:
    assert sprite.get_at((0, 0)).a == 0
    assert sprite.get_at((sprite.get_width() - 1, 0)).a == 0
    # Центральные пиксели рюмки непрозрачны:
    assert sprite.get_at((sprite.get_width() // 2, sprite.get_height() // 2)).a >= 250  # smoothscale слегка смягчает альфу


def test_every_drink_draws_the_identical_glass(app):
    b, ro = start_bar(app)
    samples = []
    for did in sorted(DRINKS):
        surf = pygame.Surface((240, 260), pygame.SRCALPHA)
        surf.fill((10, 20, 30, 255))
        glass = {"slot": 0, "drink_id": did, "abv": DRINKS[did]["abv"],
                 "revealed": False, "checked": False}
        ro._draw_glass(surf, glass, 120, 240, selected=False)
        samples.append(surf)
    # Любой напиток рисуется ровно той же картинкой, что и остальные:
    for other in samples[1:]:
        for xy in [(120, 120), (70, 60), (170, 80), (120, 220), (40, 200), (200, 200)]:
            assert samples[0].get_at(xy) == other.get_at(xy), xy


# ---------------------------------------------------------------------------
# 2) Сбоку — какие крепости есть на стойке, но без порядка.
# ---------------------------------------------------------------------------
def test_present_abvs_and_side_panel_listing(app):
    r = RouletteRound(rng=random.Random(5), fixed_ids=["hellmouth", "lucifabsinthe", "water"])
    assert r.present_abvs() == [-3, 1, 1]  # все ТРИ крепости с дублями, отсортированы, дубль ABV=1 НЕ схлопнут

    b, ro = start_bar(app)
    ro.round = RouletteRound(rng=random.Random(5), fixed_ids=["hellmouth", "lucifabsinthe", "water"])
    ro._build_buttons()
    step(app, 1)
    with capture_draw_calls() as calls:
        ro.draw(app.canvas)
    import re
    side_abvs = [txt for (txt, (px, _py)) in calls if px < 262 and re.fullmatch(r"-?\d+ ABV", txt)]
    assert side_abvs == ["-3 ABV", "1 ABV", "1 ABV"]
    # Внутри стойки (правее левой панели и выше ряда карт) крепость отдельной рюмки НЕ написана:
    counter_texts = [txt for (txt, (px, py)) in calls if px >= 262 and py < 560]
    assert not any("ABV" in txt for txt in counter_texts), counter_texts


# ---------------------------------------------------------------------------
# 3) Таймера нет.
# ---------------------------------------------------------------------------
def test_no_round_timer_in_logic_or_overlay(app):
    b, ro = start_bar(app)
    ro.update(120.0, app.input)
    assert ro.round.locked is False
    assert ro.round.time_left == float("inf")
    ro.update(3600.0, app.input)
    assert ro.round.locked is False and not ro.closed


# ---------------------------------------------------------------------------
# 5) Трюк «Проверка»: выдача 1 (редко 2), накопление, розовое пламя + ABV, сгорание при смерти.
# ---------------------------------------------------------------------------
def test_check_cards_grant_one_or_rarely_two():
    rng = random.Random(2024)
    grants = [roll_check_cards_granted(rng) for _ in range(20000)]
    assert set(grants) <= {1, 2}
    frac2 = grants.count(2) / len(grants)
    assert 0.11 <= frac2 <= 0.19, frac2
    assert CHECK_DOUBLE_CHANCE == pytest.approx(0.15)


def test_check_trick_pure_logic_spends_and_reveals():
    r = RouletteRound(rng=random.Random(2), fixed_ids=["water", "hellquila", "hellspirytus"],
                      check_cards=0, grant_check_cards=False)
    assert r.use_check_trick(0)["ok"] is False  # карт нет — тратить нечего
    r.grant_check_cards(2)
    assert r.check_cards == 2
    res = r.use_check_trick(1)
    assert res["ok"] is True and res["remaining"] == 1
    assert r.glasses[1]["checked"] is True and r.glasses[1]["revealed"] is True
    assert res["abv"] == r.glasses[1]["abv"]
    assert any(e["type"] == "check_trick" for e in r.events)
    # Повторно ту же рюмку проверять бессмысленно — карта при этом не списывается:
    again = r.use_check_trick(1)
    assert again["ok"] is False and r.check_cards == 1
    # deal() того же набора баланс не трогает, а новый раунд уносит остаток с собой:
    before = r.check_cards
    r.deal(fixed_ids=["water", "hellmouth", "hellquila"])
    assert r.check_cards == before
    r2 = RouletteRound(rng=random.Random(3), check_cards=before, grant_check_cards=False)
    assert r2.check_cards == before


def test_check_trick_ui_click_card_then_glass_with_pink_flame(app):
    b, ro = start_bar(app)
    ro.round = RouletteRound(rng=random.Random(7), fixed_ids=["hellspirytus", "water", "hellmouth"],
                             check_cards=1, grant_check_cards=False)
    ro._sync_bars_to_battle()
    ro.draw(app.canvas)
    # Одна кнопка «ТРЮКИ» открывает экран карт; клик по карте «Проверка» взводит трюк:
    assert ro._tricks_button_rect is not None
    click_pos(app, ro._tricks_button_rect.center)
    assert ro._tricks_open is True
    assert ro._check_trick_rect is not None
    click_pos(app, ro._check_trick_rect.center)
    assert ro._tricks_open is False, "сыгранная карта закрывает экран трюков"
    assert ro._trick_armed is True
    assert ro.round.locked is False
    # Клик по рюмке — проверка, всё ещё не пьём:
    slot = ro.round.drink_ids().index("water")
    click_pos(app, (ro._card_centers[slot], ro._card_top + 120))
    assert ro.round.locked is False
    assert ro._trick_armed is False
    assert ro.round.glasses[slot]["checked"] is True
    assert ro.round.check_cards == 0
    assert b.check_trick_cards == 0
    # Над рюмкой написана её крепость:
    with capture_draw_calls() as calls:
        ro.draw(app.canvas)
    pill = [txt for (txt, (px, py)) in calls
            if txt == "-3 ABV" and abs(px - ro._card_centers[slot]) < 90 and py < 300]
    assert pill, calls
    # И пламя реально розовое:
    flame_surf = pygame.Surface((200, 120), pygame.SRCALPHA)
    ro._draw_check_flames(flame_surf, 100, 90, 120)
    pink = False
    for yy in range(0, 120, 3):
        for xx in range(0, 200, 3):
            c = flame_surf.get_at((xx, yy))
            if c.a > 100 and c.r > 200 and c.b > 140 and c.g < 200:
                pink = True
    assert pink


def test_check_cards_accumulate_across_sets_and_burn_on_death(app):
    b, ro = start_bar(app, player_drunk=35.0)  # sobriety 65 -> нужно 2 рюмки
    assert ro.drinks_required == 2
    ro.round.check_cards = 3
    ro._sync_bars_to_battle()
    ro.round.select(0)
    ro.do_lock_in()
    assert step_until(app, lambda: ro.closed or not ro.round.locked)
    assert not ro.closed and ro.drinks_completed == 1
    # Ни одной карты не потратили в первом наборе — во втором наборе их стало ещё больше:
    assert ro.round.check_cards >= 4, ro.round.check_cards
    assert b.check_trick_cards >= 4
    # Умер в бою — карты не сохраняются:
    b._enter_death()
    assert b.check_trick_cards == 0


# ---------------------------------------------------------------------------
# 6) Анимации питья: рюмка -> 0.4 с -> видео -> 0.5 с -> панель -> уход.
# ---------------------------------------------------------------------------
def test_glass_animation_transform_lifts_squeezes_stretches_and_fades():
    lift0, sx0, sy0, a0 = RouletteOverlay._glass_anim_transform(0.0)
    assert (sx0, sy0, a0) == (1.0, 1.0, 255) and lift0 == 0.0
    lift_mid, sx_mid, sy_mid, a_mid = RouletteOverlay._glass_anim_transform(0.7)
    assert lift_mid >= 20 and sx_mid < 0.8 and sy_mid > 1.2 and a_mid == 255
    lift_end, sx_end, sy_end, a_end = RouletteOverlay._glass_anim_transform(1.0)
    assert a_end == 0 and sx_end < sx_mid and sy_end > sy_mid and lift_end > lift_mid


def test_drink_video_prepared_frames_have_real_alpha():
    manifest = load_video_manifest()
    entry = manifest[DRINK_CHEERS_VIDEO_ID]
    assert entry["alpha"] is True and entry["frame_format"] == "png"
    assert entry["audio"] is None
    assert (entry["frame_w"], entry["frame_h"]) == (1280, 720)
    assert entry["count"] == 22 and entry["fps"] == 10.0
    assert entry["duration"] == pytest.approx(2.2)
    bin_path = asset("generated", "videos", entry["file"])
    assert bin_path.exists()
    assert bin_path.stat().st_size == sum(ln for (_off, ln) in entry["frames"])

    stream = open_drink_cheers_stream()
    assert stream is not None and stream.alpha
    try:
        frame = stream.frame_at(0.5)
        assert frame is not None
        assert frame.get_flags() & pygame.SRCALPHA, "кадры питья обязаны быть на SRCALPHA!"
        # Левый верхний угол прозрачен (не чёрный и не белый прямоугольник):
        assert frame.get_at((0, 0)).a == 0
        # А рука игрока справа внизу нарисована непрозрачно:
        w, h = frame.get_size()
        hand_alpha = max(frame.get_at((x, y)).a for x in range(int(w * 0.75), w, 17) for y in range(int(h * 0.5), h, 17))
        assert hand_alpha == 255
    finally:
        stream.close()


def test_full_drink_animation_timeline_reveals_only_at_result_panel(app):
    # Трезвость высокая (80%): после слабого напитка порог не пересекается и бар
    # закрывается после единственной рюмки, как в ТЗ «вернулся к геймплею».
    b, ro = start_bar(app, player_drunk=20.0)
    assert ro.drinks_required == 1
    ro.round = RouletteRound(rng=random.Random(4), player_drunk=20.0,
                             fixed_ids=["water", "hellmouth", "hellspirytus"], grant_check_cards=False)
    ro._build_buttons()
    step(app, 1)
    # Тайминги ровно как в ТЗ:
    assert ro.GLASS_TO_VIDEO_DELAY == pytest.approx(0.4)
    # Фам Суль берёт оставшиеся рюмки: пауза 0.4 с, затем по 0.5 с на каждую.
    assert ro.FAMSUL_TAKE_DELAY == pytest.approx(0.4)
    assert ro.FAMSUL_TAKE_DURATION == pytest.approx(0.5)
    assert ro.AFTER_VIDEO_DELAY == pytest.approx(0.5)
    assert ro.RESULT_HOLD_DURATION == pytest.approx(2.0)
    assert ro.RESULT_EXIT_DURATION == pytest.approx(0.5)
    assert ro.DONE_DELAY == pytest.approx(0.5)

    slot = ro.round.drink_ids().index("hellmouth")
    ro.round.select(slot)
    ro.do_lock_in()
    res = ro.round.last_result
    assert res["chosen_abv"] == 1 and res["player_sobriety_delta"] == -3.0
    # Логика применена сразу, но показ трезвости ещё заморожен на «до»:
    assert b.player_drunk == 23.0
    assert ro._display_sobriety == 80.0
    assert ro.phase == "glass"
    # Оставшиеся две рюмки Фам Суль заберёт по очереди слева направо:
    assert ro._famsul_order == [k for k in range(3) if k != slot]

    seen_phases = [ro.phase]
    snapped_video = {}
    for _step_i in range(300):
        if ro.closed:
            break
        app.step(0.1)
        app.draw(app.canvas)
        if ro.phase != seen_phases[-1]:
            seen_phases.append(ro.phase)
            if ro.phase == "video":
                snapped_video["duration"] = ro._video_duration()
                snapped_video["has_stream"] = ro._drink_video is not None
        if ro.phase == "video" and "corner" not in snapped_video:
            # Кадры видео поверх бара: в прозрачном углу виден сам бар, а не чёрный фон.
            snapped_video["corner"] = app.canvas.get_at((30, 30))
    assert seen_phases == ["glass", "famsul_pause", "famsul1", "famsul2", "gap", "video", "wait", "result", "result_exit", "done"]
    assert snapped_video["has_stream"] is True
    assert snapped_video["duration"] == pytest.approx(2.2, abs=0.05)
    corner = snapped_video["corner"]
    assert (corner.r, corner.g, corner.b) != (0, 0, 0)
    assert ro.closed and b.roulette is None


def test_result_panel_bar_animates_smoothly_from_before_to_after(app):
    b, ro = start_bar(app, player_drunk=50.0)
    ro.round = RouletteRound(rng=random.Random(4), player_drunk=50.0,
                             fixed_ids=["water", "hellmouth", "hellspirytus"], grant_check_cards=False)
    ro._build_buttons()
    step(app, 1)
    slot = ro.round.drink_ids().index("hellspirytus")
    ro.round.select(slot)
    ro.do_lock_in()
    assert step_until(app, lambda: ro.phase == "result")
    assert ro._display_sobriety == pytest.approx(50.0)
    app.step(0.6)  # половина анимации бара: значение уже ушло вниз, но ещё не дошло до 23
    assert 23.0 < ro._display_sobriety < 50.0
    # В панели разоблачены напиток, крепость и дельта трезвости:
    with capture_draw_calls() as calls:
        ro.draw(app.canvas)
    texts = [txt for (txt, (_px, _py)) in calls]
    assert "Хеллспиритус" in texts
    assert any("Крепкость: 9 ABV" == txt for txt in texts)
    assert "(-27%)" in " ".join(texts)


# ---------------------------------------------------------------------------
# 7) Напитки оригинальной игры — полный набор и id.
# ---------------------------------------------------------------------------
def test_original_game_drink_ids_exist():
    assert {"lucifabsinthe", "belphemead", "asmoretto", "satavodka",
            "mammotreau", "leviavit", "beelzebourbon"} <= set(DRINKS)
    assert DRINKS["water"]["orig"] == "Water"
    assert DRINKS["beelzebourbon"]["orig"] == "Beelzebourbon"


def test_tricks_button_opens_real_cards_and_pride_plays_once(app):
    from tests.helpers import capture_draw_calls as _cap
    b, ro = start_bar(app)
    ro.round = RouletteRound(rng=random.Random(11), fixed_ids=["hellspirytus", "water", "hellmouth"],
                             check_cards=1, grant_check_cards=False)
    water_slot = ro.round.drink_ids().index("water")
    ro.round.select(water_slot)
    ro._sync_bars_to_battle()
    ro.draw(app.canvas)
    # Подвал бара: ровно одна кнопка «ТРЮКИ», а не ряд отдельных кнопок:
    tricks_buttons = [btn for btn in ro._buttons if btn.id == "roulette_tricks"]
    assert len(tricks_buttons) == 1
    assert ro._tricks_button_rect == tricks_buttons[0].rect
    click_pos(app, ro._tricks_button_rect.center)
    assert ro._tricks_open is True
    cards = ro._trick_menu_cards()
    assert [c["id"] for c in cards] == ["check", "pride", "envy"]
    ro.draw(app.canvas)
    with _cap() as calls:
        ro.draw(app.canvas)
    texts = [txt for (txt, _pos) in calls]
    for expected in ("ТРЮКИ", "Проверка", "Гордыня", "Зависть"):
        assert expected in texts, f"на экране карт нет «{expected}»: {texts}"
    # Клик по карте «Гордыня» играет её сразу и закрывает экран:
    pride_rect = ro._sin_rects[0][0]
    assert ro._sin_rects[0][1]["id"] == "pride"
    click_pos(app, pride_rect.center)
    assert ro._tricks_open is False
    assert "pride" in ro.round.used_sins
    assert ro.round.revealed_abv == {len(ro.round.glasses) // 2}, "Гордыня раскрывает именно ЦЕНТРАЛЬНУЮ рюмку (не выбранную)"
    # Повторно та же карта в этом визите сыграна быть не может:
    click_pos(app, ro._tricks_button_rect.center)
    assert ro._tricks_open is True
    click_pos(app, pride_rect.center)
    assert ro._tricks_open is True, "уже сыгранная карта не закрывает экран и не играет повторно"
    assert ro.round.used_sins == {"pride"}
    click_pos(app, ro._tricks_close_rect.center)
    assert ro._tricks_open is False


def test_reroll_button_replaces_contents_and_wipes_checks_ui(app):
    """Кнопка «Реролл» вместо английского Change: по клику содержимое рюмок заменяется
    целиком и сведения о старом сгорают; взведённая проверка гаснет (клик по рюмке не должен
    случайно потратить карту на новое содержимое), но новую рюмку можно проверить заново."""
    b, ro = start_bar(app)
    ro.round = RouletteRound(rng=random.Random(11), fixed_ids=["hellspirytus", "water", "hellmouth"],
                             check_cards=1, grant_check_cards=False)
    ro._sync_bars_to_battle()
    ro._build_buttons()

    change_btns = [btn for btn in ro._buttons if btn.id == "roulette_change"]
    assert len(change_btns) == 1
    assert change_btns[0].text.startswith("Реролл") and "Change" not in change_btns[0].text

    # Взводим проверку, затем жмём реролл: содержимое — новый набор, взведение погашено,
    # карта при этом не потрачена (реролл баланс не трогает):
    assert ro.toggle_check_trick() is True and ro._trick_armed is True
    before_ids = set(ro.round.drink_ids())
    click_pos(app, change_btns[0].rect.center)
    assert set(ro.round.drink_ids()) != before_ids
    assert ro._trick_armed is False
    assert ro.round.check_cards == 1
    assert all(g["checked"] is False and g["revealed"] is False for g in ro.round.glasses)

    # А вот новую рюмку проверить можно: взводим заново и кликаем — карта списывается как обычно:
    ro.draw(app.canvas)
    assert ro.toggle_check_trick() is True and ro._trick_armed is True
    res = ro.do_check_trick(0)
    assert res["ok"] is True
    assert ro.round.glasses[0]["checked"] is True and ro.round.glasses[0]["revealed"] is True
    assert ro.round.check_cards == 0
    assert b.check_trick_cards == 0
